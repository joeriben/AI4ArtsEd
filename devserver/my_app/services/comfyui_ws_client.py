"""
ComfyUI WebSocket Client — Direct HTTP/WebSocket pool to ComfyUI executor nodes.

Provides real-time progress tracking, denoising previews, and clean media download
via ComfyUI's HTTP API, without direct filesystem access on worker directories.
After a run, cleanup is delegated over HTTP (`POST {base_url}/ai4artsed/cleanup`)
to the exact executor node that ran the prompt (`_clear_after_run`, `clear_leftovers`).

Architecture:
    DevServer --HTTP/WebSocket--> ComfyUI Executor Pool (1..N worker nodes)
    - Per-node client pool (`get_comfyui_ws_client(node)`) + `X-AI4ArtsEd-Worker-Token`
    - ContextVar slot binding (`CURRENT_GPU_LEASE`) across upload, /prompt, /ws, /view, cleanup
    - Pre-/prompt single failover on node unreachability; mid-run failure marks node unhealthy
    - `active_runs` / `active_prompts` mapping (`run_id` / `prompt_id` -> `node_id`)
    - Scoped step progress (`device_id` / `prompt_id` / `owner_scope`)
"""

import asyncio
import contextlib
import contextvars
import functools
import inspect
import json
import logging
import re
import struct
import threading
import time
import uuid
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Awaitable, Callable, Dict, List, Optional, Set, Tuple

import aiohttp

from my_app.services.streaming_response import note_dispatch
from my_app.utils.response_reason import reason_line

logger = logging.getLogger(__name__)

WORKER_TOKEN_HEADER = "X-AI4ArtsEd-Worker-Token"

# How long the socket of a run may take to open (UCD-615 Stage 2). A socket
# not open by then is given up and the run followed by polling /history
# (submit_and_track); the prompt is submitted either way.
WS_OPEN_TIMEOUT_S = 10
# How long the socket may stay silent before ComfyUI is asked whether the
# prompt still exists (_require_known). Silence alone ends no run: ComfyUI
# sends nothing for minutes while a node holds the interpreter (the mesh
# extraction of Hunyuan3D, see _poll_until_complete). A dead connection is
# found by the ping (20 s interval, 10 s to answer) and ends in polling.
WS_IDLE_PROBE_S = 30


# The text fields of SD 3.5's encoders, per node class.
SD35_TEXT_FIELDS = {
    "AI4ArtsEdSD3TextEncode": ("clip_l", "clip_g", "t5xxl"),
    "CLIPTextEncodeSD3": ("clip_l", "clip_g", "t5xxl"),
    "AI4ArtsEdSD3Encode": ("text",),
    "AI4ArtsEdAttentionCapture": ("text",),
}

_BRACKET = re.compile(r"([()])")


def as_written(workflow: Dict[str, Any]) -> Dict[str, Any]:
    """Give SD 3.5's text encoders the prompt as it was written."""
    out = dict(workflow)
    for node_id, node in workflow.items():
        if not isinstance(node, dict):
            continue
        fields = SD35_TEXT_FIELDS.get(node.get("class_type"))
        if not fields:
            continue
        inputs = node.get("inputs")
        if not isinstance(inputs, dict):
            continue
        written = {
            f: _BRACKET.sub(r"\\\1", inputs[f])
            for f in fields
            if isinstance(inputs.get(f), str) and ("(" in inputs[f] or ")" in inputs[f])
        }
        if written:
            out[node_id] = {**node, "inputs": {**inputs, **written}}
    return out


# ---------------------------------------------------------------------------
# Data classes & HTTP-pure retention constants
# ---------------------------------------------------------------------------

ANNOUNCED_FILES = (
    ("images", "image"),
    ("audio", "audio"),
    ("genaudio", "audio"),
    ("latents", "latent"),
    ("ai4artsed_attention", "attention"),
    ("video", "video"),
    ("genvideo", "video"),
    ("gifs", "video"),
    ("3d", "mesh"),
)

INPUT_UNCLAIMED_S = 3 * 3600
LEFTOVER_AFTER_S = 600
HISTORY_SCAN_ITEMS = 2000
MTIME_SLACK_S = 2.0
PLATFORM_KEY = "ai4artsed_platform"
UPLOAD_NAME = re.compile(r"ai4artsed_[0-9a-f]{12}_")

_INPUTS_LOCK = threading.Lock()
# Keyed by (base_url, filename) -> upload timestamp
_INPUTS_UPLOADED: Dict[Tuple[str, str], float] = {}
# Keyed by hold_key -> (base_url, frozenset(filenames))
_INPUTS_HELD: Dict[str, Tuple[str, frozenset]] = {}

RUN_MARK = "ai4artsed_run"

_FILE_NODES = {
    "PreviewImage",
    "ai4artsed_audio_synth",
    "ai4artsed_heartmula",
    "ai4artsed_hunyuan3d",
    "ai4artsed_image_guided_audio",
    "ai4artsed_mmaudio",
    "ai4artsed_stable_audio",
}


def _norm_url(url: str) -> str:
    return (url or "").strip().rstrip("/")


def _session_kwargs(headers: Optional[Dict[str, str]] = None) -> Dict[str, Any]:
    """Pass `headers` to `aiohttp.ClientSession` only when non-empty so unit-test
    session doubles without header kwargs keep their exact call shape."""
    return {"headers": dict(headers)} if headers else {}


_WS_HEADER_PARAM: Optional[str] = None


def _ws_connect_kwargs(headers: Optional[Dict[str, str]] = None) -> Dict[str, Any]:
    """Header kwarg for `websockets.connect` when worker auth is enabled."""
    global _WS_HEADER_PARAM
    if not headers:
        return {}
    if _WS_HEADER_PARAM is None:
        import websockets
        try:
            params = inspect.signature(websockets.connect).parameters
            _WS_HEADER_PARAM = (
                "additional_headers" if "additional_headers" in params else "extra_headers"
            )
        except Exception:
            _WS_HEADER_PARAM = "additional_headers"
    return {_WS_HEADER_PARAM: dict(headers)}


def upload_name(filename: str) -> str:
    """The name a file goes up to ComfyUI under: `ai4artsed_<12 hex>_<name>`."""
    return f"ai4artsed_{uuid.uuid4().hex[:12]}_{Path(filename).name}"


def _writes_file(node: Any) -> bool:
    if not isinstance(node, dict) or not isinstance(node.get("inputs"), dict):
        return False
    return (isinstance(node["inputs"].get("filename_prefix"), str)
            or node.get("class_type") in _FILE_NODES)


def _mark_for_this_run(workflow: Dict[str, Any], mark: str) -> Dict[str, Any]:
    """The workflow as it is submitted: every node that writes a file
    carries `mark`, so that ComfyUI answers none of them from a run whose
    files are gone. The caller's workflow is left as it is."""
    marked = dict(workflow)
    for node_id, node in workflow.items():
        if _writes_file(node):
            marked[node_id] = {**node, "inputs": {**node["inputs"], RUN_MARK: mark}}
    return marked


def _announced(node_output: Any) -> List[dict]:
    """The files one node announced in output or temp."""
    found = []
    if isinstance(node_output, dict):
        for items in node_output.values():
            if isinstance(items, list):
                found.extend(one for one in items
                             if isinstance(one, dict) and isinstance(one.get("filename"), str)
                             and one.get("type") in ("output", "temp"))
    return found


def _learn_file_nodes(classes: Dict[str, Any], outputs: Any) -> None:
    """Add the class of every node that announced a file in this run."""
    if not isinstance(outputs, dict):
        return
    for node_id, node_output in outputs.items():
        class_type = classes.get(node_id)
        if isinstance(class_type, str) and _announced(node_output):
            _FILE_NODES.add(class_type)


def _announced_files(outputs: Any) -> List[dict]:
    """Every file a run's nodes announced in output and temp."""
    if not isinstance(outputs, dict):
        return []
    return [one for node_output in outputs.values() for one in _announced(node_output)]


def _hold_inputs(key: str, workflow: Dict[str, Any], base_url: str = "") -> None:
    """Hold the handed-over files this workflow names on `base_url` under `key`
    until `_release_held_inputs(key)`."""
    norm = _norm_url(base_url)
    with _INPUTS_LOCK:
        known: Set[str] = {
            fname for (u, fname) in _INPUTS_UPLOADED.keys() if u == norm or not norm
        }
        for held_url, held_names in _INPUTS_HELD.values():
            if held_url == norm or not norm:
                known |= held_names
        names: Set[str] = set()
        for node in workflow.values():
            node_inputs = node.get("inputs") if isinstance(node, dict) else None
            if not isinstance(node_inputs, dict):
                continue
            for value in node_inputs.values():
                if isinstance(value, str) and value in known:
                    names.add(value)
        for name in names:
            _INPUTS_UPLOADED.pop((norm, name), None)
            if not norm:
                for k in [uk for uk in _INPUTS_UPLOADED if uk[1] == name]:
                    _INPUTS_UPLOADED.pop(k, None)
        _INPUTS_HELD[key] = (norm, frozenset(names))


def _release_held_inputs(key: str) -> Tuple[str, List[str]]:
    """End the hold under `key` and return `(base_url, filenames_to_delete)`
    for files no other active workflow on that node still holds."""
    with _INPUTS_LOCK:
        entry = _INPUTS_HELD.pop(key, None)
        if not entry:
            return "", []
        norm, names = entry
        still: Set[str] = set()
        for held_url, held_names in _INPUTS_HELD.values():
            if held_url == norm:
                still |= held_names
        return norm, sorted(name for name in names if name not in still)


def _held_inputs_on(base_url: str) -> List[str]:
    norm = _norm_url(base_url)
    with _INPUTS_LOCK:
        still: Set[str] = set()
        for held_url, held_names in _INPUTS_HELD.values():
            if held_url == norm:
                still |= held_names
        return sorted(still)


def _platform_run(entry: Any) -> "Optional[tuple[Optional[float], float]]":
    """For a history entry of the platform's: `(created_s, ended_s)` or None."""
    prompt = entry.get("prompt") if isinstance(entry, dict) else None
    extra = prompt[3] if isinstance(prompt, list) and len(prompt) > 3 else None
    if not (isinstance(extra, dict) and extra.get(PLATFORM_KEY)):
        return None
    created = extra.get("create_time")
    created = created / 1000 if isinstance(created, (int, float)) else None
    stamps = []
    status = entry.get("status")
    for message in (status.get("messages") if isinstance(status, dict) else None) or []:
        if (isinstance(message, list) and len(message) > 1 and isinstance(message[1], dict)
                and isinstance(message[1].get("timestamp"), (int, float))):
            stamps.append(message[1]["timestamp"] / 1000)
    ended = max(stamps) if stamps else created
    return None if ended is None else (created, ended)


async def _fetch_history(
    base_url: str,
    headers: Optional[Dict[str, str]] = None,
) -> Optional[Dict[str, Any]]:
    """The newest HISTORY_SCAN_ITEMS entries, or None where ComfyUI does not answer."""
    try:
        async with aiohttp.ClientSession(**_session_kwargs(headers)) as session:
            async with session.get(f"{base_url}/history",
                                   params={"max_items": str(HISTORY_SCAN_ITEMS)},
                                   timeout=aiohttp.ClientTimeout(total=60)) as response:
                if response.status != 200:
                    logger.warning(f"[COMFYUI-WS] The history could not be read: {response.status}")
                    return None
                return await response.json()
    except aiohttp.ClientConnectionError:
        return None


async def _delete_history(
    base_url: str,
    prompt_ids: List[str],
    headers: Optional[Dict[str, str]] = None,
) -> None:
    async with aiohttp.ClientSession(**_session_kwargs(headers)) as session:
        async with session.post(f"{base_url}/history", json={"delete": prompt_ids},
                                timeout=aiohttp.ClientTimeout(total=60)) as response:
            if response.status != 200:
                logger.warning(f"[COMFYUI-WS] ComfyUI kept {len(prompt_ids)} history "
                               f"entr(y/ies): {response.status}")


async def _post_worker_cleanup(
    base_url: str,
    payload: Dict[str, Any],
    headers: Optional[Dict[str, str]] = None,
    timeout_s: float = 30.0,
) -> Optional[Dict[str, Any]]:
    """Send an HTTP-pure cleanup command to `POST {base_url}/ai4artsed/cleanup`."""
    try:
        async with aiohttp.ClientSession(**_session_kwargs(headers)) as session:
            async with session.post(
                f"{base_url}/ai4artsed/cleanup",
                json=payload,
                timeout=aiohttp.ClientTimeout(total=timeout_s),
            ) as response:
                if response.status != 200:
                    logger.warning(
                        f"[COMFYUI-WS] Worker cleanup at {base_url} answered HTTP {response.status}"
                    )
                    return None
                body = await response.json()
                return body if isinstance(body, dict) else None
    except aiohttp.ClientConnectionError:
        return None
    except Exception as e:
        logger.warning(f"[COMFYUI-WS] Worker cleanup at {base_url} failed: {e!r}")
        return None


async def _clear_node_leftovers(client: "ComfyUIWebSocketClient", now: float) -> int:
    """HTTP-pure sweep of unclaimed inputs and leftover history/output files on one node."""
    removed = 0
    norm = _norm_url(client.base_url)
    headers = client._http_headers()
    held = _held_inputs_on(norm)
    with _INPUTS_LOCK:
        for (u, fname), since in list(_INPUTS_UPLOADED.items()):
            if u == norm and now - since >= INPUT_UNCLAIMED_S:
                _INPUTS_UPLOADED.pop((u, fname), None)

    sweep_res = await _post_worker_cleanup(
        client.base_url,
        {
            "sweep_unclaimed_inputs": {
                "older_than_s": INPUT_UNCLAIMED_S,
                "exclude": held,
                "now": now,
            }
        },
        headers=headers,
    )
    if isinstance(sweep_res, dict):
        removed += int(sweep_res.get("swept_inputs") or 0)

    try:
        fh_kw = {"headers": headers} if headers else {}
        history = await _fetch_history(client.base_url, **fh_kw)
        if not isinstance(history, dict):
            return removed
        done: List[str] = []
        for prompt_id, entry in history.items():
            run = _platform_run(entry)
            if run is None or now - run[1] < LEFTOVER_AFTER_S:
                continue
            announced = _announced_files(entry.get("outputs"))
            if not announced:
                done.append(prompt_id)
                continue
            clean_payload: Dict[str, Any] = {"outputs": announced, "before": run[1]}
            if run[0] is not None:
                clean_payload["after"] = run[0]
            res = await _post_worker_cleanup(client.base_url, clean_payload, headers=headers)
            if isinstance(res, dict):
                removed += int(res.get("deleted_outputs") or 0)
                if res.get("outputs_complete") is True:
                    done.append(prompt_id)
        if done:
            await _delete_history(client.base_url, done, **fh_kw)
            logger.info(f"[COMFYUI-WS] {len(done)} earlier prompt(s) taken out of {client.node_id}, "
                        f"{removed} file(s) deleted")
    except Exception as e:
        logger.warning(f"[COMFYUI-WS] What earlier runs left in {client.base_url} could not be cleared: {e!r}")
    return removed


async def _clear_history(now: float) -> int:
    clients = get_all_comfyui_ws_clients()
    total = 0
    for client in clients:
        total += await _clear_node_leftovers(client, now)
    return total


def clear_leftovers(now: Optional[float] = None) -> int:
    """Periodic HTTP-pure sweep across all configured ComfyUI executor nodes.
    Synchronous; called from `research_retention.sweep`'s background thread."""
    now = time.time() if now is None else now
    return asyncio.run(_clear_history(now))


@dataclass
class MediaFile:
    """A single media file downloaded from ComfyUI."""
    data: bytes
    filename: str
    media_type: str  # the second column of ANNOUNCED_FILES
    subfolder: str = ""
    node_id: str = ""
    meta: dict = field(default_factory=dict)


@dataclass
class ProgressEvent:
    """Progress update from ComfyUI WebSocket."""
    overall_percent: float  # 0.0 – 1.0
    current_percent: float  # step progress within current node
    nodes_done: int
    total_nodes: int
    current_node: Optional[str] = None
    preview_base64: Optional[str] = None  # denoising preview (JPEG base64)
    step: int = 0
    max_steps: int = 0
    phase: Optional[str] = None


def node_phase(node: Optional[dict]) -> Optional[str]:
    """What a workflow node does in a generation, read from its class."""
    if not isinstance(node, dict):
        return None
    class_type = str(node.get("class_type") or "")
    inputs = node.get("inputs") if isinstance(node.get("inputs"), dict) else {}
    if class_type in ("KSampler", "KSamplerAdvanced") or class_type.startswith("SamplerCustom"):
        return "denoise"
    if class_type.startswith("VAEDecode"):
        return "decode"
    if class_type.startswith("VAEEncode") or class_type == "WanImageToVideo":
        return "encode_image"
    if "TextEncode" in class_type:
        return "encode_images" if any(k.startswith("image") for k in inputs) else "encode"
    if "Loader" in class_type:
        return "load"
    if class_type.startswith("Save"):
        return "save"
    return None


def run_step(node: Optional[dict], value: int, maximum: int) -> tuple:
    """The step a sampler node reports, counted over the whole schedule."""
    if isinstance(node, dict) and node.get("class_type") == "KSamplerAdvanced":
        inputs = node.get("inputs") or {}
        start, steps = inputs.get("start_at_step"), inputs.get("steps")
        if isinstance(start, int) and isinstance(steps, int) and steps > 0:
            return min(start + value, steps), steps
    return value, maximum


# ---------------------------------------------------------------------------
# Scoped step progress (`prompt_id` / `device_id` / `owner_scope` + fallback)
# ---------------------------------------------------------------------------

_step_lock = threading.Lock()
_step = {"step": 0, "total_steps": 0, "active": False, "prompt_id": None}
_steps_by_prompt: Dict[str, Dict[str, Any]] = {}
_STEP_TTL_S = 1800.0


def _sweep_steps_locked(now: float) -> None:
    stale = [
        pid for pid, entry in _steps_by_prompt.items()
        if not entry.get("active") and now - float(entry.get("updated_at") or 0.0) > _STEP_TTL_S
    ]
    for pid in stale:
        _steps_by_prompt.pop(pid, None)


def _current_step_meta() -> Tuple[Optional[str], Optional[Dict[str, Any]], Optional[str]]:
    device_id = None
    run_id = None
    owner_scope = None
    with contextlib.suppress(Exception):
        from my_app.services.generation_abort import CURRENT_DEVICE_ID, CURRENT_RUN_ID
        device_id = CURRENT_DEVICE_ID.get()
        run_id = CURRENT_RUN_ID.get()
    with contextlib.suppress(Exception):
        from my_app.services.run_scope import current_owner_scope
        owner_scope = current_owner_scope()
    return device_id, owner_scope, run_id


def begin_step(
    prompt_id: str,
    *,
    device_id: Optional[str] = None,
    owner_scope: Optional[Dict[str, Any]] = None,
) -> None:
    """Mark `prompt_id` active at step 0/0, scoped to its caller (`device_id` / `owner_scope`)."""
    ctx_dev, ctx_scope, ctx_run = _current_step_meta()
    dev = device_id if device_id is not None else ctx_dev
    scope = owner_scope if owner_scope is not None else ctx_scope
    now = time.time()
    with _step_lock:
        _sweep_steps_locked(now)
        _step.update(step=0, total_steps=0, active=True, prompt_id=prompt_id)
        _steps_by_prompt[prompt_id] = {
            "step": 0,
            "total_steps": 0,
            "active": True,
            "prompt_id": prompt_id,
            "device_id": dev,
            "owner_scope": dict(scope) if isinstance(scope, dict) else None,
            "run_id": ctx_run,
            "started_at": now,
            "updated_at": now,
        }


def note_step(prompt_id: str, step: int, total_steps: int) -> None:
    now = time.time()
    with _step_lock:
        _step.update(step=int(step), total_steps=int(total_steps), active=True,
                     prompt_id=prompt_id)
        entry = _steps_by_prompt.get(prompt_id)
        if entry is None:
            ctx_dev, ctx_scope, ctx_run = _current_step_meta()
            _steps_by_prompt[prompt_id] = {
                "step": int(step),
                "total_steps": int(total_steps),
                "active": True,
                "prompt_id": prompt_id,
                "device_id": ctx_dev,
                "owner_scope": dict(ctx_scope) if isinstance(ctx_scope, dict) else None,
                "run_id": ctx_run,
                "started_at": now,
                "updated_at": now,
            }
        else:
            entry["step"] = int(step)
            entry["total_steps"] = int(total_steps)
            entry["active"] = True
            entry["updated_at"] = now


def end_step(prompt_id: str) -> None:
    """Mark `prompt_id`'s step progress finished without disturbing concurrent prompts."""
    now = time.time()
    with _step_lock:
        if _step["prompt_id"] == prompt_id:
            _step["active"] = False
        entry = _steps_by_prompt.get(prompt_id)
        if entry is not None:
            entry["active"] = False
            entry["updated_at"] = now


def _scope_matches(entry_scope: Optional[Dict[str, Any]], query_scope: Optional[Dict[str, Any]]) -> bool:
    if not isinstance(entry_scope, dict) or not isinstance(query_scope, dict):
        return False
    return (
        entry_scope.get("user_id") == query_scope.get("user_id")
        and entry_scope.get("place_id") == query_scope.get("place_id")
    )


def _pick_latest_entry(entries: List[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    if not entries:
        return None
    active = [e for e in entries if e.get("active")]
    pool = active if active else entries
    return max(pool, key=lambda e: float(e.get("updated_at") or 0.0))


def step_now(
    *,
    device_id: Optional[str] = None,
    prompt_id: Optional[str] = None,
    owner_scope: Optional[Dict[str, Any]] = None,
) -> dict:
    """Return `{step, total_steps, active}` scoped to `prompt_id`, `device_id`,
    or `owner_scope`, falling back to global `_step` for unscoped callers."""
    with _step_lock:
        _sweep_steps_locked(time.time())
        if prompt_id:
            entry = _steps_by_prompt.get(prompt_id)
            if entry is not None:
                return {k: entry[k] for k in ("step", "total_steps", "active")}
            return {"step": 0, "total_steps": 0, "active": False}

        if device_id:
            matched = [e for e in _steps_by_prompt.values() if e.get("device_id") == device_id]
            picked = _pick_latest_entry(matched)
            if picked is not None:
                return {k: picked[k] for k in ("step", "total_steps", "active")}
            if owner_scope is not None:
                scoped = [
                    e for e in _steps_by_prompt.values()
                    if _scope_matches(e.get("owner_scope"), owner_scope)
                ]
                picked = _pick_latest_entry(scoped)
                if picked is not None:
                    return {k: picked[k] for k in ("step", "total_steps", "active")}
            return {"step": 0, "total_steps": 0, "active": False}

        if owner_scope is not None:
            scoped = [
                e for e in _steps_by_prompt.values()
                if _scope_matches(e.get("owner_scope"), owner_scope)
            ]
            picked = _pick_latest_entry(scoped)
            if picked is not None:
                return {k: picked[k] for k in ("step", "total_steps", "active")}
            return {"step": 0, "total_steps": 0, "active": False}

        return {k: _step[k] for k in ("step", "total_steps", "active")}


# ---------------------------------------------------------------------------
# Active run / prompt -> executor node registry
# ---------------------------------------------------------------------------

@dataclass
class _NodeBinding:
    node_id: str
    node_url: str
    worker_token: str = ""
    updated_at: float = field(default_factory=time.time)


_routes_lock = threading.Lock()
_active_runs: Dict[str, _NodeBinding] = {}
_active_prompts: Dict[str, _NodeBinding] = {}
_recent_prompts: Dict[str, _NodeBinding] = {}
_pending_live_controls: Dict[str, Dict[str, Any]] = {}
_RECENT_PROMPT_TTL_S = 600.0
_ACTIVE_RUN_TTL_S = 7200.0


def _sweep_bindings_locked(now: float) -> None:
    for pid in [k for k, b in _recent_prompts.items() if now - b.updated_at > _RECENT_PROMPT_TTL_S]:
        _recent_prompts.pop(pid, None)
    for rid in [k for k, b in _active_runs.items() if now - b.updated_at > _ACTIVE_RUN_TTL_S]:
        _active_runs.pop(rid, None)
        _pending_live_controls.pop(rid, None)


def note_active_run(
    run_id: Optional[str],
    node_id: str,
    node_url: str,
    worker_token: str = "",
) -> Optional[Dict[str, Any]]:
    """Bind `run_id -> (node_id, node_url)` and return any queued live-text controls."""
    if not run_id:
        return None
    now = time.time()
    with _routes_lock:
        _sweep_bindings_locked(now)
        _active_runs[run_id] = _NodeBinding(
            node_id=str(node_id or "local-0"),
            node_url=_norm_url(node_url),
            worker_token=str(worker_token or ""),
            updated_at=now,
        )
        return _pending_live_controls.pop(run_id, None)


def forget_active_run(run_id: Optional[str]) -> None:
    if not run_id:
        return
    with _routes_lock:
        _active_runs.pop(run_id, None)
        _pending_live_controls.pop(run_id, None)


def note_active_prompt(
    prompt_id: Optional[str],
    node_id: str,
    node_url: str,
    worker_token: str = "",
) -> None:
    if not prompt_id:
        return
    now = time.time()
    binding = _NodeBinding(
        node_id=str(node_id or "local-0"),
        node_url=_norm_url(node_url),
        worker_token=str(worker_token or ""),
        updated_at=now,
    )
    with _routes_lock:
        _sweep_bindings_locked(now)
        _active_prompts[prompt_id] = binding
        _recent_prompts[prompt_id] = binding


def forget_active_prompt(prompt_id: Optional[str]) -> None:
    if not prompt_id:
        return
    now = time.time()
    with _routes_lock:
        existing = _active_prompts.pop(prompt_id, None)
        if existing is not None:
            existing.updated_at = now
            _recent_prompts[prompt_id] = existing


def stash_pending_live_controls(run_id: str, controls: Dict[str, Any]) -> None:
    """Stash slider controls sent while a live-text run is still queued for a slot."""
    if not run_id or not isinstance(controls, dict):
        return
    with _routes_lock:
        merged = dict(_pending_live_controls.get(run_id) or {})
        merged.update(controls)
        _pending_live_controls[run_id] = merged


def node_for_run(run_id: Optional[str]) -> Optional[str]:
    if not run_id:
        return None
    with _routes_lock:
        b = _active_runs.get(run_id)
        return b.node_id if b is not None else None


def binding_for_run(run_id: Optional[str]) -> Optional[Tuple[str, str, Dict[str, str]]]:
    """Return `(node_id, node_url, worker_headers)` for an active `run_id`, or None."""
    if not run_id:
        return None
    with _routes_lock:
        b = _active_runs.get(run_id)
        if b is None:
            return None
        hdrs = {WORKER_TOKEN_HEADER: b.worker_token} if b.worker_token else worker_headers_for(b.node_url)
        return b.node_id, b.node_url, hdrs


def node_for_prompt(prompt_id: Optional[str]) -> Optional[str]:
    if not prompt_id:
        return None
    with _routes_lock:
        b = _active_prompts.get(prompt_id) or _recent_prompts.get(prompt_id)
        return b.node_id if b is not None else None


def active_runs_snapshot() -> Dict[str, str]:
    """Snapshot mapping active `run_id` and `prompt_id` keys to `node_id`."""
    with _routes_lock:
        out = {rid: b.node_id for rid, b in _active_runs.items()}
        for pid, b in _active_prompts.items():
            out[pid] = b.node_id
        return out


@dataclass
class GenerationResult:
    """Result of a workflow submission and tracking."""
    prompt_id: str
    media_files: list  # List[MediaFile]
    execution_time: float
    outputs_metadata: dict = field(default_factory=dict)
    model_used: str = ""
    node_id: str = ""


@dataclass
class SubmittedEvent:
    """The first thing on_progress hears: ComfyUI has the prompt, under this id."""
    prompt_id: str
    event_type: str = "submitted"
    overall_percent: float = 0.0
    preview_base64: str = ""
    current_node: str = ""
    node_id: str = ""


# ---------------------------------------------------------------------------
# Workflow model & requirement inspection
# ---------------------------------------------------------------------------

_CHECKPOINT_FIELDS = (
    "ckpt_name", "unet_name", "model_name", "vae_name",
    "clip_name", "lora_name", "llm_name",
)
_LOADER_HINTS = ("checkpointloader", "unetloader", "diffusionmodelloader",
                 "imageonlycheckpointloader", "ai4artsed_local_llm")


def _checkpoint_of(workflow) -> str:
    """The heaviest thing this workflow loads, as its name."""
    best = None
    for _node_id, cls, _field, name in _named_models(workflow):
        if any(h in cls for h in _LOADER_HINTS):
            return name
        if best is None:
            best = name
    return best or "comfyui"


def models_in_workflow(workflow) -> str:
    """The models this workflow generates with, as one name."""
    names, named = [], set()
    for node_id, cls, field_name, name in _named_models(workflow):
        if node_id in named or not (
                any(h in cls for h in _LOADER_HINTS)
                or (cls.startswith("ai4artsed_") and field_name in ("model_name", "llm_name"))):
            continue
        named.add(node_id)
        if name not in names:
            names.append(name)
    return " + ".join(names)


def _named_models(workflow):
    """`(node_id, class_lower, field_name, name)` for every model input in `workflow`."""
    if not isinstance(workflow, dict):
        return
    for node_id in sorted(workflow.keys(), key=str):
        node = workflow.get(node_id)
        if not isinstance(node, dict) or not isinstance(node.get("inputs"), dict):
            continue
        cls = str(node.get("class_type", "")).lower()
        for f in _CHECKPOINT_FIELDS:
            v = node["inputs"].get(f)
            if isinstance(v, str) and v:
                yield node_id, cls, f, _model_name(cls, f, v)


def _workflow_requirements(workflow) -> Tuple[List[str], List[str]]:
    """Extract `(required_weights, required_loras)` from a ComfyUI workflow dict."""
    weights: List[str] = []
    loras: List[str] = []
    if not isinstance(workflow, dict):
        return weights, loras
    for _node_id, _cls, field_name, name in _named_models(workflow):
        if field_name == "lora_name":
            if name not in loras:
                loras.append(name)
        elif name not in weights:
            weights.append(name)
    for node in workflow.values():
        if not isinstance(node, dict) or not isinstance(node.get("inputs"), dict):
            continue
        if node.get("class_type") == "TripleCLIPLoader":
            for k in ("clip_name1", "clip_name2", "clip_name3"):
                val = node["inputs"].get(k)
                if isinstance(val, str) and val and val not in weights:
                    weights.append(val)
    return weights, loras


def _live_run_id_of(workflow) -> Optional[str]:
    """Return `inputs['run_id']` when `workflow` runs `ai4artsed_llm_live_text`."""
    if not isinstance(workflow, dict):
        return None
    for node in workflow.values():
        if not isinstance(node, dict):
            continue
        if node.get("class_type") == "ai4artsed_llm_live_text":
            inputs = node.get("inputs")
            if isinstance(inputs, dict) and isinstance(inputs.get("run_id"), str) and inputs["run_id"]:
                return inputs["run_id"]
    return None


def _model_name(cls: str, field_name: str, value: str) -> str:
    if field_name == "llm_name":
        return _local_model_id(value)
    if field_name == "model_name" and cls == "ai4artsed_media_reading":
        return _reader_id(value)
    if field_name == "model_name" and cls.startswith("ai4artsed_"):
        return _local_media_id(value)
    return value


def _local_model_id(dir_name: str) -> str:
    from my_app.services import local_llm_weights
    alias = local_llm_weights.alias_of_dir(dir_name)
    return f"{local_llm_weights.LOCAL_PREFIX}{alias}" if alias else dir_name


def _local_media_id(dir_name: str) -> str:
    from my_app.services import local_media_weights
    return local_media_weights.alias_of_folder(dir_name) or dir_name


def _reader_id(dir_name: str) -> str:
    from my_app.services import local_llm_weights
    alias = local_llm_weights.alias_of_dir(dir_name)
    if alias:
        return f"{local_llm_weights.LOCAL_PREFIX}{alias}"
    return _local_media_id(dir_name)


def _holds_node(entry: dict, class_type: str) -> bool:
    item = entry.get("prompt") if isinstance(entry, dict) else None
    workflow = item[2] if isinstance(item, list) and len(item) > 2 else None
    if not isinstance(workflow, dict):
        return False
    return any(isinstance(node, dict) and node.get("class_type") == class_type
               for node in workflow.values())


# ---------------------------------------------------------------------------
# Errors & Failover orchestration
# ---------------------------------------------------------------------------

class ComfyUISubmitError(RuntimeError):
    """ComfyUI refused a workflow, or could not be reached to submit one."""

    def __init__(self, status: int, detail: str):
        self.status = int(status)
        self.detail = detail or ""
        if not self.status:
            what = "ComfyUI could not be reached (no answer)"
        elif self.status == 200:
            what = "ComfyUI answered without starting the workflow (HTTP 200)"
        else:
            what = f"ComfyUI refused the workflow (HTTP {self.status})"
        super().__init__(f"{what}: {self.detail}")


class ComfyUIUploadError(RuntimeError):
    """ComfyUI refused a file for its input directory, or could not be reached with it."""

    def __init__(self, status: int, detail: str):
        self.status = int(status)
        self.detail = detail or ""
        if not self.status:
            what = "ComfyUI could not be reached for the upload (no answer)"
        else:
            what = f"ComfyUI refused the upload (HTTP {self.status})"
        super().__init__(f"{what}: {self.detail}")


class ComfyUINodeLostError(RuntimeError):
    """Assigned ComfyUI worker became unreachable or died mid-execution."""

    def __init__(self, message: str, *, status: int = 503, node_id: str = ""):
        self.status = int(status)
        self.node_id = str(node_id or "")
        super().__init__(message)


class _PrePromptFailover(Exception):
    def __init__(self, cause: BaseException):
        self.cause = cause
        super().__init__(str(cause))


_SUBMIT_STATE: contextvars.ContextVar[Optional[Dict[str, Any]]] = contextvars.ContextVar(
    "ai4artsed_comfyui_submit_state", default=None
)


def _is_node_level_failure(exc: BaseException) -> bool:
    if isinstance(exc, (ComfyUISubmitError, ComfyUIUploadError)):
        return exc.status == 0 or exc.status >= 500
    if isinstance(exc, ComfyUINodeLostError):
        return True
    return False


def _pool_has_alternative_node(failed_node_id: str) -> bool:
    try:
        from my_app.services.gpu_gate import get_gpu_gate
        gate = get_gpu_gate()
        slots = getattr(gate, "_slots", None) or ()
        return any(getattr(s, "id", None) != failed_node_id for s in slots)
    except Exception:
        return False


async def _flush_pending_live_controls(
    run_id: str,
    node_url: str,
    headers: Dict[str, str],
    controls: Dict[str, Any],
) -> None:
    """Best-effort delivery of slider controls queued while waiting for a slot."""
    for delay in (0.05, 0.25, 0.75):
        await asyncio.sleep(delay)
        try:
            async with aiohttp.ClientSession(**_session_kwargs(headers)) as session:
                async with session.post(
                    f"{node_url}/ai4artsed/llm/live/{run_id}",
                    json=controls,
                    timeout=aiohttp.ClientTimeout(total=5),
                ) as resp:
                    if resp.status == 200:
                        return
        except Exception:
            return


def _through_the_standard_store(fn):
    """services/standard_outputs.through_the_store, bound here: that module
    imports the result classes of this one."""
    from my_app.services.standard_outputs import through_the_store
    return through_the_store(fn)


def _with_gpu_lease(fn):
    """Acquire an ExecutorPool slot lease, bind `CURRENT_GPU_LEASE` to the assigned
    worker client, support a single transparent pre-`/prompt` failover onto another
    healthy slot, and mark nodes unhealthy immediately on mid-execution loss."""
    @functools.wraps(fn)
    async def _wrapper(self, *args, **kwargs):
        from my_app.services.gpu_lease_client import (
            CURRENT_GPU_LEASE,
            gpu_lease,
            report_node_failure,
        )
        from my_app.services.generation_abort import (
            CURRENT_OUTPUT_CONFIG,
            CURRENT_RUN_ID,
            current_run_aborted,
        )

        if current_run_aborted():
            raise RuntimeError("generation cancelled before queueing")

        workflow = args[0] if args else kwargs.get("workflow")
        model_id = _checkpoint_of(workflow)
        req_weights, req_loras = _workflow_requirements(workflow)
        live_run_id = _live_run_id_of(workflow)

        # Re-entrant call inside an already-held lease: reuse the bound slot.
        existing_lease = CURRENT_GPU_LEASE.get()
        if existing_lease is not None:
            target = self if self._pinned else get_comfyui_ws_client(existing_lease)
            return await fn(target, *args, **kwargs)

        run_id = CURRENT_RUN_ID.get() or ""
        workload = CURRENT_OUTPUT_CONFIG.get() or ""
        excluded_nodes: List[str] = []

        lease_kwargs: Dict[str, Any] = {
            "label": run_id,
            "workload": workload,
        }
        try:
            sig = inspect.signature(gpu_lease)
            accepts_var_kw = any(
                p.kind == inspect.Parameter.VAR_KEYWORD for p in sig.parameters.values()
            )
            if accepts_var_kw or "required_weights" in sig.parameters:
                if req_weights:
                    lease_kwargs["required_weights"] = req_weights
                if req_loras:
                    lease_kwargs["required_loras"] = req_loras
        except Exception:
            accepts_var_kw = False

        for attempt in (0, 1):
            attempt_kw = dict(lease_kwargs)
            if excluded_nodes:
                attempt_kw["exclude_node_ids"] = list(excluded_nodes)
            submit_state = {"prompt_accepted": False}
            state_tok = _SUBMIT_STATE.set(submit_state)
            try:
                async with gpu_lease("comfyui", model_id, 0, **attempt_kw) as lease:
                    if current_run_aborted():
                        raise RuntimeError("generation cancelled while waiting for the GPU")

                    if lease is not None and not self._pinned:
                        target_client = get_comfyui_ws_client(lease)
                    else:
                        target_client = self

                    bound_node_id = getattr(lease, "node_id", None) or target_client.node_id
                    bound_node_url = getattr(lease, "node_url", None) or target_client.base_url
                    bound_token = getattr(lease, "worker_token", "") or target_client._worker_token

                    if run_id:
                        note_active_run(run_id, bound_node_id, bound_node_url, bound_token)
                    pending_ctrl = None
                    if live_run_id:
                        pending_ctrl = note_active_run(
                            live_run_id, bound_node_id, bound_node_url, bound_token
                        )
                        if pending_ctrl:
                            asyncio.create_task(
                                _flush_pending_live_controls(
                                    live_run_id,
                                    bound_node_url,
                                    target_client._http_headers(),
                                    pending_ctrl,
                                )
                            )

                    try:
                        result = await fn(target_client, *args, **kwargs)
                    except BaseException as exc:
                        if lease is not None and _is_node_level_failure(exc):
                            report_node_failure(bound_node_id, str(exc))
                            if (
                                attempt == 0
                                and not submit_state["prompt_accepted"]
                                and not self._pinned
                                and _pool_has_alternative_node(bound_node_id)
                            ):
                                excluded_nodes.append(bound_node_id)
                                logger.warning(
                                    f"[COMFYUI-WS] Node {bound_node_id} failed before /prompt "
                                    f"acceptance ({exc}); re-dispatching once onto another healthy slot"
                                )
                                raise _PrePromptFailover(exc) from exc
                        raise
                    finally:
                        if run_id:
                            forget_active_run(run_id)
                        if live_run_id:
                            forget_active_run(live_run_id)

                    if current_run_aborted():
                        raise RuntimeError("generation cancelled while rendering")
                    return result
            except _PrePromptFailover:
                continue
            finally:
                _SUBMIT_STATE.reset(state_tok)

        raise RuntimeError("unreachable failover loop termination")

    return _wrapper


_REASON_CHARS = 300
_DETAIL_CHARS = 160
_NODES_SHOWN = 5
_ERRORS_SHOWN = 3


def _read_comfyui_refusal(body: str) -> str:
    """ComfyUI's refusal, as one line naming the node and what is wrong with it."""
    text = (body or "").strip()
    if not text:
        return "empty answer"
    try:
        data = json.loads(text)
    except Exception:
        return reason_line(text, _REASON_CHARS)
    if not isinstance(data, dict):
        return reason_line(text, _REASON_CHARS) or "no reason given"

    node_lines = []
    node_errors = data.get("node_errors")
    if isinstance(node_errors, dict):
        shown = 0
        for node_id, entry in node_errors.items():
            if not isinstance(entry, dict):
                continue
            if shown >= _NODES_SHOWN:
                node_lines.append(f"and {len(node_errors) - shown} more")
                break
            shown += 1
            klass = str(entry.get("class_type") or f"node {node_id}")
            for one in (entry.get("errors") or [])[:_ERRORS_SHOWN]:
                if not isinstance(one, dict):
                    continue
                said = reason_line(one.get("message") or one.get("type") or "",
                                   _DETAIL_CHARS)
                extra = reason_line(one.get("details") or "", _DETAIL_CHARS)
                if said or extra:
                    node_lines.append(
                        f"{klass}: {said}{f' ({extra})' if extra else ''}")

    parts = []
    err = data.get("error")
    if isinstance(err, dict):
        head = reason_line(err.get("message") or err.get("type") or "",
                           _REASON_CHARS)
        if head:
            parts.append(head)
        detail = reason_line(err.get("details") or "", _DETAIL_CHARS)
        if detail and not node_lines and detail != head:
            parts.append(detail)
    elif err:
        parts.append(reason_line(err, _REASON_CHARS))
    parts.extend(node_lines)

    return (reason_line(" \u2014 ".join(p for p in parts if p), _REASON_CHARS)
            or reason_line(text, _REASON_CHARS)
            or "no reason given")


class ComfyUIWebSocketClient:
    """HTTP-pure WebSocket + HTTP client bound to a ComfyUI executor node (or router)."""

    def __init__(
        self,
        base_url: Optional[str] = None,
        ws_url: Optional[str] = None,
        *,
        node_id: str = "local-0",
        worker_token: str = "",
        pinned: Optional[bool] = None,
    ):
        explicit_url = base_url is not None
        if base_url is None:
            from config import COMFYUI_URL
            base_url = COMFYUI_URL
        base_url = _norm_url(base_url)
        if ws_url is None:
            ws_url = base_url.replace("http://", "ws://").replace("https://", "wss://")

        self._default_base_url = base_url
        self._default_ws_url = ws_url
        self.node_id = str(node_id or "local-0")
        self._worker_token = str(worker_token or "")
        self._pinned = explicit_url if pinned is None else bool(pinned)
        self.client_id = str(uuid.uuid4())

        logger.info(
            f"[COMFYUI-WS] Initialized client: node={self.node_id}, HTTP={base_url}, "
            f"WS={ws_url}, pinned={self._pinned}, client_id={self.client_id[:8]}..."
        )

    @property
    def base_url(self) -> str:
        if not self._pinned:
            from my_app.services.gpu_lease_client import CURRENT_GPU_LEASE
            lease = CURRENT_GPU_LEASE.get()
            if lease is not None and getattr(lease, "node_url", None):
                return _norm_url(lease.node_url)
            _nid, healthy_url, _hdrs = select_healthy_comfyui_target()
            if healthy_url:
                return _norm_url(healthy_url)
        return self._default_base_url

    @base_url.setter
    def base_url(self, value: str) -> None:
        self._default_base_url = _norm_url(value)

    @property
    def ws_url(self) -> str:
        if not self._pinned:
            b = self.base_url
            return b.replace("http://", "ws://").replace("https://", "wss://")
        return self._default_ws_url

    @ws_url.setter
    def ws_url(self, value: str) -> None:
        self._default_ws_url = (value or "").strip().rstrip("/")

    def _http_headers(self) -> Dict[str, str]:
        if self._worker_token:
            return {WORKER_TOKEN_HEADER: self._worker_token}
        return worker_headers_for(self.base_url)

    def _session_kwargs(self) -> Dict[str, Any]:
        return _session_kwargs(self._http_headers())

    def _active_lease_client(self) -> Optional["ComfyUIWebSocketClient"]:
        if self._pinned:
            return None
        from my_app.services.gpu_lease_client import CURRENT_GPU_LEASE
        lease = CURRENT_GPU_LEASE.get()
        if lease is None:
            return None
        return get_comfyui_ws_client(lease)

    # ------------------------------------------------------------------
    # Core: Submit workflow and track via WebSocket
    # ------------------------------------------------------------------

    @_through_the_standard_store
    @_with_gpu_lease
    async def submit_and_track(
        self,
        workflow: Dict[str, Any],
        timeout: Optional[int] = 480,
        on_progress: Optional[Callable[[ProgressEvent], None]] = None,
        on_event: Optional[Callable[[str, dict], None]] = None,
        before_submit: Optional[Callable[[], Awaitable[None]]] = None,
    ) -> GenerationResult:
        """Submit a workflow to the bound ComfyUI worker and track execution.

        A standard run whose result is kept (services/standard_outputs.py) is
        answered with it before the card is asked for."""
        start_time = time.time()
        request_client_id = str(uuid.uuid4())

        import websockets
        ws_url = f"{self.ws_url}/ws?clientId={request_client_id}"
        ws_connection = websockets.connect(
            ws_url,
            max_size=100 * 1024 * 1024,
            open_timeout=WS_OPEN_TIMEOUT_S,
            ping_interval=20,
            ping_timeout=10,
            close_timeout=5,
            **_ws_connect_kwargs(self._http_headers()),
        )
        try:
            ws = await ws_connection.__aenter__()
        except Exception as e:
            logger.warning(f"[COMFYUI-WS] WebSocket connection failed ({self.node_id}): {e!r}. "
                           f"Falling back to history polling.")
            ws = None
        trace: Dict[str, Any] = {}
        try:
            return await self._submit_then_track(
                workflow, request_client_id, ws, total_nodes=len(workflow),
                timeout=timeout, on_progress=on_progress, on_event=on_event,
                start_time=start_time, before_submit=before_submit, trace=trace)
        finally:
            try:
                if ws is not None:
                    await ws_connection.__aexit__(None, None, None)
            finally:
                await self._clear_after_run(trace)

    async def _clear_after_run(self, trace: Dict[str, Any]) -> None:
        """HTTP-pure post-run cleanup on the assigned worker via `/ai4artsed/cleanup`.
        Deletes announced output/temp files, forgets the prompt from `/history` once
        outputs are gone, and releases/deletes handed-over input files in `finally`."""
        removed = 0
        prompt_id = trace.get("prompt_id")
        headers = self._http_headers()
        try:
            outputs = trace.get("outputs")
            if prompt_id and not outputs:
                entry = await self.get_history(prompt_id)
                outputs = (entry.get("outputs") or {}) if isinstance(entry, dict) else None
            if isinstance(outputs, dict):
                _learn_file_nodes(trace.get("classes") or {}, outputs)
                announced = _announced_files(outputs)
                if not announced:
                    complete = True
                else:
                    payload: Dict[str, Any] = {"outputs": announced}
                    if trace.get("submitted_at") is not None:
                        payload["after"] = trace["submitted_at"]
                    res = await _post_worker_cleanup(self.base_url, payload, headers=headers)
                    if isinstance(res, dict):
                        removed += int(res.get("deleted_outputs") or 0)
                        complete = bool(res.get("outputs_complete"))
                    else:
                        complete = False
                if prompt_id and complete:
                    await self.forget_prompt(prompt_id)
        except Exception as e:
            logger.warning(f"[COMFYUI-WS] What the run {prompt_id} left in ComfyUI "
                           f"could not be cleared: {e!r}")
        finally:
            if prompt_id:
                forget_active_prompt(prompt_id)
            if "hold" in trace:
                _target_url, to_delete = _release_held_inputs(trace["hold"])
                if to_delete:
                    with contextlib.suppress(Exception, asyncio.CancelledError):
                        res = await asyncio.shield(
                            _post_worker_cleanup(
                                _target_url or self.base_url,
                                {"inputs": to_delete},
                                headers=headers,
                            )
                        )
                        if isinstance(res, dict):
                            removed += int(res.get("deleted_inputs") or 0)
            if removed:
                logger.info(f"[COMFYUI-WS] {removed} file(s) of {prompt_id} deleted on {self.node_id}")

    async def _submit_then_track(self, workflow, request_client_id, ws, total_nodes, timeout,
                                 on_progress, on_event, start_time, before_submit=None,
                                 trace=None):
        """submit_and_track, from the submission on, with the socket open."""
        if trace is None:
            trace = {}
        if before_submit is not None:
            await before_submit()
        trace["hold"] = uuid.uuid4().hex
        trace["classes"] = {node_id: node.get("class_type") for node_id, node in workflow.items()
                            if isinstance(node, dict)}
        _hold_inputs(trace["hold"], workflow, base_url=self.base_url)

        trace["submitted_at"] = time.time()
        prompt_id = await self._submit_workflow(
            _mark_for_this_run(workflow, trace["hold"]), request_client_id)
        trace["prompt_id"] = prompt_id

        submit_state = _SUBMIT_STATE.get()
        if isinstance(submit_state, dict):
            submit_state["prompt_accepted"] = True

        note_active_prompt(prompt_id, self.node_id, self.base_url, self._worker_token)
        logger.info(f"[COMFYUI-WS] Workflow submitted on {self.node_id}: {prompt_id}")

        if on_progress:
            try:
                on_progress(SubmittedEvent(prompt_id=prompt_id, node_id=self.node_id))
            except Exception as e:
                logger.warning(f"[COMFYUI-WS] on_progress refused the submitted event "
                               f"for {prompt_id}: {e!r}")

        from my_app.services import generation_abort
        noted_run = generation_abort.CURRENT_RUN_ID.get()

        try:
            begin_step(prompt_id)
            if generation_abort.note_prompt(noted_run, prompt_id):
                logger.info(f"[COMFYUI-WS] Run {noted_run} was cancelled before {prompt_id} "
                            f"could be named; interrupting it on {self.node_id}")
                await self.cancel_job(prompt_id)
            if ws is None:
                raise ConnectionError("no websocket")
            await self._track_execution(
                ws=ws,
                prompt_id=prompt_id,
                total_nodes=total_nodes,
                timeout=timeout,
                on_progress=on_progress,
                start_time=start_time,
                on_event=on_event,
                nodes=workflow,
            )
        except TimeoutError:
            await self.cancel_job(prompt_id)
            raise
        except RuntimeError:
            raise
        except Exception as e:
            logger.warning(f"[COMFYUI-WS] WebSocket tracking failed ({self.node_id}): {e}. "
                           f"Falling back to history polling.")
            await self._poll_until_complete(prompt_id, timeout=timeout, start_time=start_time)
        finally:
            end_step(prompt_id)
            generation_abort.forget_prompt(noted_run, prompt_id)

        execution_time = time.time() - start_time
        media_files, outputs_metadata = await self._download_outputs(prompt_id)
        trace["outputs"] = outputs_metadata

        logger.info(
            f"[COMFYUI-WS] Generation complete on {self.node_id}: "
            f"{len(media_files)} file(s) in {execution_time:.1f}s"
        )

        return GenerationResult(
            prompt_id=prompt_id,
            media_files=media_files,
            execution_time=execution_time,
            outputs_metadata=outputs_metadata,
            model_used=models_in_workflow(workflow),
            node_id=self.node_id,
        )

    # ------------------------------------------------------------------
    # HTTP: Workflow submission
    # ------------------------------------------------------------------

    async def _submit_workflow(self, workflow: Dict[str, Any],
                               client_id: Optional[str] = None) -> str:
        """POST workflow to ComfyUI /prompt endpoint, or raise with the cause."""
        payload = {
            "prompt": as_written(workflow),
            "client_id": client_id or str(uuid.uuid4()),
            "extra_data": {PLATFORM_KEY: True},
        }

        note_dispatch(_checkpoint_of(workflow), local=True)

        try:
            async with aiohttp.ClientSession(**self._session_kwargs()) as session:
                async with session.post(
                    f"{self.base_url}/prompt",
                    json=payload,
                    timeout=aiohttp.ClientTimeout(sock_connect=10, sock_read=120),
                ) as response:
                    error_text = await response.text()
                    if response.status == 200:
                        try:
                            result = json.loads(error_text)
                        except Exception:
                            result = None
                        prompt_id = (result or {}).get("prompt_id") if isinstance(result, dict) else None
                        if not prompt_id:
                            logger.error(
                                f"[COMFYUI-WS] 200 without a prompt_id: {error_text[:4000]}")
                            raise ComfyUISubmitError(
                                200,
                                f"no prompt_id in the answer \u2014 {_read_comfyui_refusal(error_text)}")
                        return prompt_id
                    detail = _read_comfyui_refusal(error_text)
                    logger.error(
                        f"[COMFYUI-WS] Submit refused ({self.node_id}): {response.status} — {detail}")
                    logger.error(
                        f"[COMFYUI-WS] ComfyUI said, in full: {error_text[:4000]}")
                    raise ComfyUISubmitError(response.status, detail)
        except ComfyUISubmitError:
            note_dispatch(None, local=True)
            raise
        except Exception as e:
            note_dispatch(None, local=True)
            logger.error(f"[COMFYUI-WS] Submit error ({self.node_id}): {e}")
            raise ComfyUISubmitError(0, f"{type(e).__name__}: {e}") from e

    # ------------------------------------------------------------------
    # WebSocket: Execution tracking
    # ------------------------------------------------------------------

    async def _track_execution(
        self,
        ws,
        prompt_id: str,
        total_nodes: int,
        timeout: Optional[int],
        on_progress: Optional[Callable],
        start_time: float,
        on_event: Optional[Callable[[str, dict], None]] = None,
        nodes: Optional[Dict[str, Any]] = None,
    ):
        if await self._check_already_completed(prompt_id):
            if on_progress:
                on_progress(ProgressEvent(
                    overall_percent=1.0,
                    current_percent=1.0,
                    nodes_done=total_nodes,
                    total_nodes=total_nodes,
                ))
            return

        nodes_done = 0
        current_step = 0
        max_steps = 1
        current_phase: Optional[str] = None
        shown_step, shown_total = 0, 0
        workflow_nodes = nodes if isinstance(nodes, dict) else {}
        our_execution_started = False

        while True:
            elapsed = time.time() - start_time
            if timeout is not None and elapsed > timeout:
                raise TimeoutError(f"Execution timeout after {timeout}s")

            try:
                wait = WS_IDLE_PROBE_S if timeout is None else min(WS_IDLE_PROBE_S, timeout - elapsed)
                raw = await asyncio.wait_for(ws.recv(), timeout=wait)
            except asyncio.TimeoutError:
                await self._require_known(prompt_id)
                continue

            if isinstance(raw, bytes):
                preview_b64 = self._parse_binary_preview(raw)
                if preview_b64 and on_progress:
                    step_progress = current_step / max_steps if max_steps > 0 else 0
                    overall = (nodes_done + step_progress) / total_nodes if total_nodes > 0 else 0
                    on_progress(ProgressEvent(
                        overall_percent=min(overall, 0.99),
                        current_percent=step_progress,
                        nodes_done=nodes_done,
                        total_nodes=total_nodes,
                        preview_base64=preview_b64,
                        step=shown_step,
                        max_steps=shown_total,
                        phase=current_phase,
                    ))
                continue

            try:
                msg = json.loads(raw)
            except json.JSONDecodeError:
                continue

            msg_type = msg.get("type")
            data = msg.get("data", {})

            if msg_type == "status":
                await self._require_known(prompt_id)
                continue

            event_prompt_id = data.get("prompt_id")
            if event_prompt_id == prompt_id:
                if not our_execution_started:
                    our_execution_started = True
                    logger.info(f"[COMFYUI-WS] Tracking execution on {self.node_id}: "
                                f"{prompt_id} (first event: {msg_type})")
            elif event_prompt_id and event_prompt_id != prompt_id:
                continue

            if msg_type == "execution_start":
                continue

            if not our_execution_started:
                continue

            if msg_type == "executing":
                node = data.get("node")
                if node is None:
                    logger.info(f"[COMFYUI-WS] Execution finished on {self.node_id}: {prompt_id}")
                    if on_progress:
                        on_progress(ProgressEvent(
                            overall_percent=1.0,
                            current_percent=1.0,
                            nodes_done=total_nodes,
                            total_nodes=total_nodes,
                        ))
                    return
                else:
                    nodes_done += 1
                    current_step = 0
                    max_steps = 1
                    executing = workflow_nodes.get(node)
                    current_phase = node_phase(executing)
                    shown_step, shown_total = (run_step(executing, 0, 0)
                                               if current_phase == "denoise" else (0, 0))
                    if on_progress:
                        overall = nodes_done / total_nodes if total_nodes > 0 else 0
                        on_progress(ProgressEvent(
                            overall_percent=min(overall, 0.99),
                            current_percent=0.0,
                            nodes_done=nodes_done,
                            total_nodes=total_nodes,
                            current_node=node,
                            step=shown_step,
                            max_steps=shown_total,
                            phase=current_phase,
                        ))

            elif msg_type == "execution_cached":
                cached_nodes = data.get("nodes", [])
                nodes_done += len(cached_nodes)
                logger.debug(f"[COMFYUI-WS] {len(cached_nodes)} nodes cached")

            elif msg_type == "progress":
                current_step = data.get("value", 0)
                max_steps = data.get("max", 1)
                note_step(prompt_id, current_step, max_steps)
                stepping = workflow_nodes.get(data.get("node"))
                if stepping is not None:
                    current_phase = node_phase(stepping)
                shown_step, shown_total = run_step(stepping, current_step, max_steps)
                if on_progress:
                    step_progress = current_step / max_steps if max_steps > 0 else 0
                    overall = (nodes_done + step_progress) / total_nodes if total_nodes > 0 else 0
                    on_progress(ProgressEvent(
                        overall_percent=min(overall, 0.99),
                        current_percent=step_progress,
                        nodes_done=nodes_done,
                        total_nodes=total_nodes,
                        step=shown_step,
                        max_steps=shown_total,
                        phase=current_phase,
                    ))

            elif msg_type == "execution_error":
                error_msg = data.get("exception_message", "Unknown error")
                node_type = data.get("node_type", "unknown")
                logger.error(f"[COMFYUI-WS] Execution error in {node_type}: {error_msg}")
                raise RuntimeError(f"ComfyUI execution error in {node_type}: {error_msg}")

            elif msg_type == "execution_interrupted":
                logger.info(f"[COMFYUI-WS] Execution interrupted: {prompt_id}")
                raise RuntimeError(f"ComfyUI execution interrupted: {prompt_id}")

            elif msg_type == "executed":
                pass

            elif isinstance(msg_type, str) and msg_type.startswith("ai4artsed."):
                if on_event is not None:
                    on_event(msg_type, data)

    async def _check_already_completed(self, prompt_id: str) -> bool:
        try:
            async with aiohttp.ClientSession(**self._session_kwargs()) as session:
                async with session.get(
                    f"{self.base_url}/history/{prompt_id}",
                    timeout=aiohttp.ClientTimeout(total=5),
                ) as response:
                    if response.status == 200:
                        history = await response.json()
                        if history and prompt_id in history:
                            entry = history[prompt_id]
                            status_str = entry.get("status", {}).get("status_str", "")
                            if status_str == "error":
                                msgs = entry.get("status", {}).get("messages", [])
                                error_msg = "Unknown error"
                                for msg in msgs:
                                    if isinstance(msg, list) and msg[0] == "execution_error":
                                        error_msg = msg[1].get("exception_message", error_msg)
                                raise RuntimeError(f"ComfyUI execution error: {error_msg}")
                            if entry.get("outputs"):
                                logger.info("[COMFYUI-WS] Execution already completed (pre-WS)")
                                return True
        except RuntimeError:
            raise
        except Exception:
            pass
        return False

    async def _require_known(self, prompt_id: str) -> None:
        """Raise unless ComfyUI still has `prompt_id` queued, running, or in history."""
        try:
            async with aiohttp.ClientSession(**self._session_kwargs()) as session:
                async with session.get(f"{self.base_url}/queue",
                                       timeout=aiohttp.ClientTimeout(total=15)) as response:
                    if response.status >= 500:
                        raise ComfyUINodeLostError(
                            f"ComfyUI at {self.base_url} answered HTTP {response.status} on /queue "
                            f"while prompt {prompt_id} was tracked",
                            status=502,
                            node_id=self.node_id,
                        )
                    queue = await response.json() if response.status == 200 else {}
                for item in list(queue.get("queue_running", [])) + list(queue.get("queue_pending", [])):
                    if isinstance(item, list) and len(item) > 1 and item[1] == prompt_id:
                        return
                async with session.get(f"{self.base_url}/history/{prompt_id}",
                                       timeout=aiohttp.ClientTimeout(total=15)) as response:
                    if response.status >= 500:
                        raise ComfyUINodeLostError(
                            f"ComfyUI at {self.base_url} answered HTTP {response.status} on /history "
                            f"while prompt {prompt_id} was tracked",
                            status=502,
                            node_id=self.node_id,
                        )
                    history = await response.json() if response.status == 200 else {}
                if history and prompt_id in history:
                    return
        except ComfyUINodeLostError:
            raise
        except asyncio.TimeoutError:
            logger.warning(f"[COMFYUI-WS] ComfyUI did not answer whether prompt {prompt_id} "
                           f"still exists; asked again on the next message")
            return
        except aiohttp.ClientConnectionError as e:
            raise ComfyUINodeLostError(
                f"ComfyUI at {self.base_url} refused the connection while "
                f"prompt {prompt_id} was tracked ({e}); a prompt survives no "
                f"restart of ComfyUI",
                status=503,
                node_id=self.node_id,
            ) from e
        raise RuntimeError(f"prompt {prompt_id} is neither queued nor running nor in ComfyUI's "
                           f"history: deleted from the queue, or ComfyUI restarted and lost it")

    async def forget_prompts_of(self, class_type: str) -> int:
        try:
            async with aiohttp.ClientSession(**self._session_kwargs()) as session:
                async with session.get(f"{self.base_url}/history",
                                       timeout=aiohttp.ClientTimeout(total=60)) as response:
                    history = await response.json() if response.status == 200 else {}
                ids = [pid for pid, entry in history.items() if _holds_node(entry, class_type)]
                if ids:
                    await session.post(f"{self.base_url}/history", json={"delete": ids},
                                       timeout=aiohttp.ClientTimeout(total=60))
                return len(ids)
        except aiohttp.ClientConnectionError:
            return 0

    async def forget_prompt(self, prompt_id: str) -> None:
        try:
            async with aiohttp.ClientSession(**self._session_kwargs()) as session:
                await session.post(
                    f"{self.base_url}/history",
                    json={"delete": [prompt_id]},
                    timeout=aiohttp.ClientTimeout(total=5),
                )
        except Exception as e:
            logger.warning(f"[COMFYUI-WS] History entry {prompt_id} could not be deleted: {e!r}")

    # ------------------------------------------------------------------
    # Fallback: History polling (when WebSocket fails)
    # ------------------------------------------------------------------

    async def _poll_until_complete(
        self,
        prompt_id: str,
        timeout: Optional[int] = 480,
        poll_interval: float = 2.0,
        start_time: Optional[float] = None,
    ) -> Optional[Dict[str, Any]]:
        if start_time is None:
            start_time = time.time()

        while True:
            elapsed = time.time() - start_time
            if timeout is not None and elapsed > timeout:
                raise TimeoutError(f"Polling timeout after {timeout}s for {prompt_id}")

            try:
                async with aiohttp.ClientSession(**self._session_kwargs()) as session:
                    async with session.get(
                        f"{self.base_url}/history/{prompt_id}",
                        timeout=aiohttp.ClientTimeout(total=15),
                    ) as response:
                        if response.status == 200:
                            history = await response.json()
                            if history and prompt_id in history:
                                entry = history[prompt_id]
                                status = entry.get("status", {}).get("status_str", "")
                                if status == "error":
                                    raise RuntimeError(f"ComfyUI workflow error: {entry.get('status')}")
                                outputs = entry.get("outputs", {})
                                if outputs:
                                    logger.info(f"[COMFYUI-WS] Poll: completed after {elapsed:.1f}s")
                                    return entry
                            else:
                                await self._require_known(prompt_id)
                        elif response.status >= 500:
                            await self._require_known(prompt_id)
            except RuntimeError:
                raise
            except Exception as e:
                logger.debug(f"[COMFYUI-WS] Poll error: {e!r}")
                await self._require_known(prompt_id)

            await asyncio.sleep(poll_interval)

    # ------------------------------------------------------------------
    # Binary preview parsing
    # ------------------------------------------------------------------

    @staticmethod
    def _parse_binary_preview(data: bytes) -> Optional[str]:
        import base64

        if len(data) < 8:
            return None
        try:
            event_type = struct.unpack(">I", data[:4])[0]
        except struct.error:
            return None
        if event_type not in (1, 2):
            return None
        image_data = data[8:]
        if len(image_data) < 100:
            return None
        return base64.b64encode(image_data).decode("ascii")

    # ------------------------------------------------------------------
    # HTTP: Download outputs after completion
    # ------------------------------------------------------------------

    async def _download_outputs(self, prompt_id: str) -> tuple:
        media_files = []
        outputs_metadata = {}

        try:
            async with aiohttp.ClientSession(**self._session_kwargs()) as session:
                async with session.get(
                    f"{self.base_url}/history/{prompt_id}",
                    timeout=aiohttp.ClientTimeout(total=15),
                ) as response:
                    if response.status >= 500:
                        raise ComfyUINodeLostError(
                            f"ComfyUI at {self.base_url} answered HTTP {response.status} "
                            f"while fetching history of {prompt_id}",
                            status=502,
                            node_id=self.node_id,
                        )
                    if response.status != 200:
                        logger.error(f"[COMFYUI-WS] History fetch failed: {response.status}")
                        return media_files, outputs_metadata

                    history = await response.json()
        except ComfyUINodeLostError:
            raise
        except aiohttp.ClientConnectionError as e:
            raise ComfyUINodeLostError(
                f"ComfyUI at {self.base_url} refused the connection while "
                f"fetching outputs of {prompt_id} ({e})",
                status=503,
                node_id=self.node_id,
            ) from e
        except Exception as e:
            logger.error(f"[COMFYUI-WS] History fetch error: {e}")
            return media_files, outputs_metadata

        if prompt_id not in history:
            logger.error(f"[COMFYUI-WS] prompt_id {prompt_id} not in history")
            return media_files, outputs_metadata

        entry = history[prompt_id]
        outputs = entry.get("outputs", {})
        return await self._announced_files(outputs), outputs

    async def _announced_files(self, outputs: dict) -> List[MediaFile]:
        media_files: List[MediaFile] = []
        async with aiohttp.ClientSession(**self._session_kwargs()) as session:
            for node_id, node_output in outputs.items():
                for key, media_type in ANNOUNCED_FILES:
                    for one in node_output.get(key, []):
                        try:
                            file_data = await self._view(
                                session, one["filename"],
                                one.get("subfolder", ""), one.get("type", "output")
                            )
                        except aiohttp.ClientConnectionError as exc:
                            raise ComfyUINodeLostError(
                                f"ComfyUI announced {one['filename']} at node {node_id} "
                                f"and fetching it failed: {exc}",
                                status=503,
                                node_id=self.node_id,
                            ) from exc
                        except ComfyUINodeLostError as exc:
                            raise ComfyUINodeLostError(
                                f"ComfyUI announced {one['filename']} at node {node_id} "
                                f"and fetching it failed: {exc}",
                                status=exc.status,
                                node_id=self.node_id,
                            ) from exc
                        except Exception as exc:
                            raise RuntimeError(
                                f"ComfyUI announced {one['filename']} at node {node_id} "
                                f"and fetching it failed: {exc}"
                            ) from exc
                        media_files.append(MediaFile(
                            data=file_data,
                            filename=one["filename"],
                            media_type=media_type,
                            subfolder=one.get("subfolder", ""),
                            node_id=node_id,
                            meta=one.get("meta") or {},
                        ))
        return media_files

    async def _view(
        self, session: aiohttp.ClientSession,
        filename: str, subfolder: str, type_name: str,
    ) -> bytes:
        params = {
            "filename": filename,
            "subfolder": subfolder,
            "type": type_name,
        }
        async with session.get(
            f"{self.base_url}/view",
            params=params,
            timeout=aiohttp.ClientTimeout(total=60),
        ) as response:
            if response.status >= 500:
                raise ComfyUINodeLostError(
                    f"/view answered HTTP {response.status} for {filename}",
                    status=502,
                    node_id=self.node_id,
                )
            if response.status != 200:
                raise RuntimeError(f"/view answered HTTP {response.status} for {filename}")
            data = await response.read()
            logger.debug(f"[COMFYUI-WS] Downloaded {filename}: {len(data)} bytes")
            return data

    async def _download_view(
        self, session: aiohttp.ClientSession,
        filename: str, subfolder: str, type_name: str,
    ) -> Optional[bytes]:
        try:
            return await self._view(session, filename, subfolder, type_name)
        except Exception as e:
            logger.error(f"[COMFYUI-WS] Download error {filename}: {e}")
            return None

    # ------------------------------------------------------------------
    # Input upload (HTTP-pure)
    # ------------------------------------------------------------------

    async def upload_file(self, data: bytes, filename: str, *, keep_name: bool = False) -> str:
        """Upload `data` to the bound worker's `/upload/image` endpoint."""
        delegated = self._active_lease_client()
        if delegated is not None and delegated is not self:
            return await delegated.upload_file(data, filename, keep_name=keep_name)

        target_url = self.base_url
        name = filename if keep_name else upload_name(filename)
        form = aiohttp.FormData()
        form.add_field(
            "image", data,
            filename=name,
            content_type="image/png",
        )
        form.add_field("overwrite", "true")
        with _INPUTS_LOCK:
            _INPUTS_UPLOADED[(target_url, name)] = time.time()
        try:
            async with aiohttp.ClientSession(**self._session_kwargs()) as session:
                async with session.post(
                    f"{target_url}/upload/image",
                    data=form,
                    timeout=aiohttp.ClientTimeout(total=30),
                ) as response:
                    if response.status == 413:
                        raise ComfyUIUploadError(
                            413, f"the file {filename} ({len(data) / 2**20:.0f} MB) is larger than "
                                 f"ComfyUI's upload limit (--max-upload-size)")
                    if response.status != 200:
                        body = (await response.text())[:_DETAIL_CHARS]
                        raise ComfyUIUploadError(response.status, body)
                    result = await response.json()
        except ComfyUIUploadError:
            raise
        except Exception as e:
            raise ComfyUIUploadError(0, f"{type(e).__name__}: {e}") from e
        uploaded_name = result.get("name", name)
        if uploaded_name != name:
            with _INPUTS_LOCK:
                _INPUTS_UPLOADED[(target_url, uploaded_name)] = _INPUTS_UPLOADED.pop(
                    (target_url, name), time.time()
                )
        logger.info(f"[COMFYUI-WS] Uploaded {uploaded_name} to {self.node_id}")
        return uploaded_name

    async def upload_image(self, image_data: bytes, filename: str) -> Optional[str]:
        try:
            return await self.upload_file(image_data, filename)
        except ComfyUIUploadError as e:
            logger.error(f"[COMFYUI-WS] Upload failed: {e}")
            return None

    async def delete_uploaded_input(self, filename: str) -> bool:
        """Delete an uploaded input file over HTTP `/ai4artsed/cleanup` when a caller
        aborts before ever submitting a workflow."""
        if not filename:
            return False
        delegated = self._active_lease_client()
        if delegated is not None and delegated is not self:
            return await delegated.delete_uploaded_input(filename)
        target_url = self.base_url
        with _INPUTS_LOCK:
            _INPUTS_UPLOADED.pop((target_url, filename), None)
        res = await _post_worker_cleanup(
            target_url, {"inputs": [filename]}, headers=self._http_headers()
        )
        return bool(isinstance(res, dict) and int(res.get("deleted_inputs") or 0) > 0)

    # ------------------------------------------------------------------
    # Utility & Cancellation methods (prompt_id-routed when unpinned)
    # ------------------------------------------------------------------

    async def health_check(self) -> bool:
        try:
            async with aiohttp.ClientSession(**self._session_kwargs()) as session:
                async with session.get(
                    f"{self.base_url}/system_stats",
                    timeout=aiohttp.ClientTimeout(total=5),
                ) as response:
                    return response.status == 200
        except Exception:
            return False

    async def get_queue_status(self) -> Dict[str, Any]:
        try:
            async with aiohttp.ClientSession(**self._session_kwargs()) as session:
                async with session.get(
                    f"{self.base_url}/queue",
                    timeout=aiohttp.ClientTimeout(total=10),
                ) as response:
                    if response.status == 200:
                        data = await response.json()
                        queue_running = len(data.get("queue_running", []))
                        queue_pending = len(data.get("queue_pending", []))
                        return {
                            "queue_running": queue_running,
                            "queue_pending": queue_pending,
                            "total": queue_running + queue_pending,
                        }
        except Exception as e:
            logger.debug(f"[COMFYUI-WS] Queue status unavailable: {e}")
        return {"queue_running": 0, "queue_pending": 0, "total": 0}

    async def get_history(self, prompt_id: str) -> Optional[Dict[str, Any]]:
        if not self._pinned:
            routed = client_for_prompt(prompt_id, fallback=False)
            if routed is not None and routed is not self:
                return await routed.get_history(prompt_id)
        try:
            async with aiohttp.ClientSession(**self._session_kwargs()) as session:
                async with session.get(
                    f"{self.base_url}/history/{prompt_id}",
                    timeout=aiohttp.ClientTimeout(total=15),
                ) as response:
                    if response.status == 200:
                        history = await response.json()
                        if prompt_id in history:
                            return history[prompt_id]
        except Exception as e:
            logger.error(f"[COMFYUI-WS] History error: {e}")
        return None

    async def cancel_job(self, prompt_id: str) -> bool:
        if not self._pinned:
            routed = client_for_prompt(prompt_id, fallback=False)
            if routed is not None and routed is not self:
                return await routed.cancel_job(prompt_id)
        cause = await self.try_cancel_job(prompt_id)
        if cause:
            logger.warning(f"[COMFYUI-WS] Cancel of {prompt_id} on {self.node_id} not taken: {cause}")
            return False
        logger.info(f"[COMFYUI-WS] Cancelled job on {self.node_id}: {prompt_id}")
        return True

    async def try_cancel_job(self, prompt_id: str) -> Optional[str]:
        if not self._pinned:
            routed = client_for_prompt(prompt_id, fallback=False)
            if routed is not None and routed is not self:
                return await routed.try_cancel_job(prompt_id)
        failed = []
        async with aiohttp.ClientSession(**self._session_kwargs()) as session:
            for path, body in (("queue", {"delete": [prompt_id]}),
                               ("interrupt", {"prompt_id": prompt_id})):
                try:
                    async with session.post(
                        f"{self.base_url}/{path}",
                        json=body,
                        timeout=aiohttp.ClientTimeout(total=5),
                    ) as response:
                        if response.status >= 400:
                            failed.append(f"/{path}: HTTP {response.status}")
                except Exception as e:
                    failed.append(f"/{path}: {e!r}")
        return "; ".join(failed) or None

    # ------------------------------------------------------------------
    # Legacy compatibility helpers
    # ------------------------------------------------------------------

    async def wait_for_completion(
        self,
        prompt_id: str,
        timeout: int = 300,
        poll_interval: float = 2.0,
    ) -> Optional[Dict[str, Any]]:
        if not self._pinned:
            routed = client_for_prompt(prompt_id, fallback=False)
            if routed is not None and routed is not self:
                return await routed.wait_for_completion(prompt_id, timeout=timeout, poll_interval=poll_interval)
        start_time = time.time()
        while True:
            elapsed = time.time() - start_time
            if elapsed > timeout:
                logger.error(f"[COMFYUI-WS] Timeout ({timeout}s) waiting for {prompt_id}")
                return None

            entry = await self.get_history(prompt_id)
            if entry:
                outputs = entry.get("outputs", {})
                if outputs:
                    logger.info(f"[COMFYUI-WS] Completed after {elapsed:.1f}s")
                    return entry
                status = entry.get("status", {}).get("status_str", "")
                if status == "error":
                    logger.error(f"[COMFYUI-WS] Workflow failed: {entry.get('status')}")
                    return None

            await asyncio.sleep(poll_interval)

    async def get_generated_images(self, history_entry: Dict[str, Any]) -> List[Dict[str, Any]]:
        images = []
        for node_id, node_output in history_entry.get("outputs", {}).items():
            for img in node_output.get("images", []):
                images.append({
                    "filename": img.get("filename"),
                    "subfolder": img.get("subfolder", ""),
                    "type": img.get("type", "output"),
                    "node_id": node_id,
                })
        return images

    async def get_generated_audio(self, history_entry: Dict[str, Any]) -> List[str]:
        audio_files = []
        for node_output in history_entry.get("outputs", {}).values():
            for key in ("audio", "genaudio"):
                for aud in node_output.get(key, []):
                    filename = aud.get("filename")
                    if filename:
                        subfolder = aud.get("subfolder", "")
                        audio_files.append(f"{subfolder}/{filename}" if subfolder else filename)
        return audio_files

    async def get_generated_video(self, history_entry: Dict[str, Any]) -> List[str]:
        video_files = []
        for node_output in history_entry.get("outputs", {}).values():
            for key in ("video", "genvideo", "gifs"):
                for vid in node_output.get(key, []):
                    filename = vid.get("filename")
                    if filename:
                        subfolder = vid.get("subfolder", "")
                        video_files.append(f"{subfolder}/{filename}" if subfolder else filename)
        return video_files

    async def get_image(
        self, filename: str, subfolder: str = "", folder_type: str = "output"
    ) -> Optional[bytes]:
        delegated = self._active_lease_client()
        if delegated is not None and delegated is not self:
            return await delegated.get_image(filename, subfolder=subfolder, folder_type=folder_type)
        async with aiohttp.ClientSession(**self._session_kwargs()) as session:
            return await self._download_view(session, filename, subfolder, folder_type)


# ---------------------------------------------------------------------------
# Client Pool & Target Resolution
# ---------------------------------------------------------------------------

_pool_lock = threading.Lock()
_client_pool: Dict[Tuple[str, str, str], ComfyUIWebSocketClient] = {}
_router_client: Optional[ComfyUIWebSocketClient] = None


def _configured_nodes() -> list:
    try:
        import config
        nodes = getattr(config, "EXECUTOR_NODES", None)
        if nodes:
            return list(nodes)
    except Exception:
        pass
    return []


def _resolve_node_spec(node: Any) -> Tuple[str, str, str]:
    """Resolve `node` (`ExecutorNode`, `SlotLease`, `dict`, `node_id` str, or URL str)
    into `(node_id, base_url, worker_token)`."""
    import os as _os
    import config

    nodes = _configured_nodes()

    def _token_from_cfg(cfg_node: Any) -> str:
        tok_fn = getattr(cfg_node, "worker_token", None)
        if callable(tok_fn):
            return str(tok_fn() or "")
        env_name = getattr(cfg_node, "worker_secret_env", None) or (
            cfg_node.get("worker_secret_env") if isinstance(cfg_node, dict) else None
        )
        if env_name:
            return str(_os.environ.get(str(env_name), "") or "").strip()
        return ""

    if isinstance(node, dict):
        nid = str(node.get("node_id") or node.get("id") or "local-0")
        url = _norm_url(str(node.get("node_url") or node.get("url") or config.COMFYUI_URL))
        tok = str(node.get("worker_token") or _token_from_cfg(node) or "")
        if not tok:
            for c in nodes:
                if getattr(c, "id", None) == nid or _norm_url(getattr(c, "url", "")) == url:
                    tok = _token_from_cfg(c)
                    break
        return nid, url, tok

    # SlotLease or ExecutorNode object
    if hasattr(node, "node_url") or hasattr(node, "url"):
        nid = str(getattr(node, "node_id", None) or getattr(node, "id", None) or "local-0")
        url = _norm_url(str(getattr(node, "node_url", None) or getattr(node, "url", None) or config.COMFYUI_URL))
        tok_attr = getattr(node, "worker_token", "")
        tok = str(tok_attr() if callable(tok_attr) else (tok_attr or ""))
        if not tok:
            for c in nodes:
                if getattr(c, "id", None) == nid or _norm_url(getattr(c, "url", "")) == url:
                    tok = _token_from_cfg(c)
                    break
        return nid, url, tok

    if isinstance(node, str):
        raw = node.strip()
        if raw.startswith("http://") or raw.startswith("https://"):
            norm = _norm_url(raw)
            for c in nodes:
                if _norm_url(getattr(c, "url", "")) == norm:
                    return str(c.id), norm, _token_from_cfg(c)
            # Also check live gate slots (for dynamically configured mock pools in tests)
            with contextlib.suppress(Exception):
                from my_app.services.gpu_gate import get_gpu_gate
                for s in getattr(get_gpu_gate(), "_slots", ()) or ():
                    if _norm_url(getattr(s, "url", "")) == norm:
                        st = getattr(s, "worker_token", "")
                        return str(s.id), norm, str(st() if callable(st) else (st or ""))
            return "custom", norm, ""
        # Treat string as node_id
        for c in nodes:
            if getattr(c, "id", None) == raw:
                return str(c.id), _norm_url(c.url), _token_from_cfg(c)
        with contextlib.suppress(Exception):
            from my_app.services.gpu_gate import get_gpu_gate
            for s in getattr(get_gpu_gate(), "_slots", ()) or ():
                if getattr(s, "id", None) == raw:
                    st = getattr(s, "worker_token", "")
                    return str(s.id), _norm_url(s.url), str(st() if callable(st) else (st or ""))

    if nodes:
        first = nodes[0]
        return str(first.id), _norm_url(first.url), _token_from_cfg(first)
    return "local-0", _norm_url(config.COMFYUI_URL), ""


def worker_headers_for(node_or_url: Any = None) -> Dict[str, str]:
    """Return `{'X-AI4ArtsEd-Worker-Token': ...}` for `node_or_url` if configured, else `{}`."""
    if node_or_url is None:
        from my_app.services.gpu_lease_client import CURRENT_GPU_LEASE
        lease = CURRENT_GPU_LEASE.get()
        if lease is not None:
            _nid, _url, tok = _resolve_node_spec(lease)
            return {WORKER_TOKEN_HEADER: tok} if tok else {}
    _nid, _url, tok = _resolve_node_spec(node_or_url)
    return {WORKER_TOKEN_HEADER: tok} if tok else {}


def select_healthy_comfyui_target(
    *,
    model_id: Optional[str] = None,
    encoder: Optional[str] = None,
) -> Tuple[str, str, Dict[str, str]]:
    """Select `(node_id, base_url, worker_headers)` for off-queue reads (tokenizers,
    token-count, object_info), preferring `local-0` among healthy nodes with the
    snapshot/encoder installed and falling back cleanly to `config.COMFYUI_URL`."""
    with contextlib.suppress(Exception):
        from my_app.services.gpu_gate import get_gpu_gate
        picked = get_gpu_gate().select_healthy_node(model_id=model_id, encoder=encoder)
        if picked is not None:
            return picked
    import config
    nid, url, tok = _resolve_node_spec(config.COMFYUI_URL)
    return nid, url, ({WORKER_TOKEN_HEADER: tok} if tok else {})


def _pooled_client(node_id: str, base_url: str, worker_token: str) -> ComfyUIWebSocketClient:
    key = (node_id, _norm_url(base_url), worker_token)
    with _pool_lock:
        client = _client_pool.get(key)
        if client is None:
            client = ComfyUIWebSocketClient(
                base_url=key[1],
                node_id=node_id,
                worker_token=worker_token,
                pinned=True,
            )
            _client_pool[key] = client
        return client


def get_comfyui_ws_client(node: Any = None) -> ComfyUIWebSocketClient:
    """Return a pooled `ComfyUIWebSocketClient` for `node` (or the current
    `CURRENT_GPU_LEASE` when active, else the ContextVar-aware router client)."""
    global _router_client
    if node is not None:
        nid, url, tok = _resolve_node_spec(node)
        return _pooled_client(nid, url, tok)

    from my_app.services.gpu_lease_client import CURRENT_GPU_LEASE
    lease = CURRENT_GPU_LEASE.get()
    if lease is not None and getattr(lease, "node_url", None):
        nid, url, tok = _resolve_node_spec(lease)
        return _pooled_client(nid, url, tok)

    import config
    default_url = _norm_url(config.COMFYUI_URL)
    with _pool_lock:
        if _router_client is None or _router_client._default_base_url != default_url:
            nid, _u, tok = _resolve_node_spec(default_url)
            _router_client = ComfyUIWebSocketClient(
                base_url=default_url,
                node_id=nid,
                worker_token=tok,
                pinned=False,
            )
        return _router_client


def get_all_comfyui_ws_clients() -> List[ComfyUIWebSocketClient]:
    """Return pooled pinned clients for every configured executor node."""
    nodes = _configured_nodes()
    if not nodes:
        import config
        return [get_comfyui_ws_client(config.COMFYUI_URL)]
    out: List[ComfyUIWebSocketClient] = []
    seen: Set[str] = set()
    for n in nodes:
        nid, url, tok = _resolve_node_spec(n)
        if url not in seen:
            seen.add(url)
            out.append(_pooled_client(nid, url, tok))
    return out


def client_for_prompt(
    prompt_id: Optional[str],
    *,
    fallback: bool = True,
) -> Optional[ComfyUIWebSocketClient]:
    """Return the pooled pinned client for the worker holding `prompt_id`."""
    if prompt_id:
        with _routes_lock:
            b = _active_prompts.get(prompt_id) or _recent_prompts.get(prompt_id)
        if b is not None:
            return _pooled_client(b.node_id, b.node_url, b.worker_token)
    return get_comfyui_ws_client() if fallback else None


def client_for_run(
    run_id: Optional[str],
    *,
    fallback: bool = True,
) -> Optional[ComfyUIWebSocketClient]:
    """Return the pooled pinned client for the worker assigned to `run_id`."""
    if run_id:
        with _routes_lock:
            b = _active_runs.get(run_id)
        if b is not None:
            return _pooled_client(b.node_id, b.node_url, b.worker_token)
    return get_comfyui_ws_client() if fallback else None


def reset_comfyui_ws_clients() -> None:
    """Clear pooled ComfyUI clients and transient bindings (test helper)."""
    global _router_client
    with _pool_lock:
        _client_pool.clear()
        _router_client = None
    with _routes_lock:
        _active_runs.clear()
        _active_prompts.clear()
        _recent_prompts.clear()
        _pending_live_controls.clear()
