"""Local run-artifact cleanup route on ComfyUI's HTTP server.

    POST /ai4artsed/cleanup
    {
        "outputs": [{"type": "output"|"temp", "subfolder": "...", "filename": "..."}],
        "after": float | null,
        "before": float | null,
        "inputs": ["ai4artsed_...", ...],
        "sweep_unclaimed_inputs": {
            "older_than_s": float,
            "exclude": ["ai4artsed_...", ...],
            "now": float | null
        } | null
    }
    -> 200 {
        "deleted_outputs": int,
        "deleted_inputs": int,
        "swept_inputs": int,
        "outputs_complete": bool
    }

Lets the DevServer clean up a finished, aborted, or leftover run's input, temp,
and output files over HTTP without sharing or touching the worker's filesystem.
Path traversal and symlink escapes are rejected before `lstat()`/`unlink()`.
"""

import asyncio
import logging
import os
import re
import stat
import sys
import time
from pathlib import Path
from typing import Any, Dict, Iterable, Optional, Tuple

from aiohttp import web

logger = logging.getLogger(__name__)

MAX_BODY_BYTES = 256 * 1024
MAX_ITEMS = 2048
MTIME_SLACK_S = 2.0

# Platform-uploaded input prefixes:
# - ai4artsed_<12hex>_<name>  (comfyui_ws_client.upload_image)
# - ai4artsed_read_<32hex><ext>  (media_analysis_client)
_OWN_INPUT_NAME = re.compile(r"^ai4artsed_(?:[0-9a-f]{12}_|read_[0-9a-f]{32})")


def _safe_filename(name: Any) -> Optional[str]:
    if not isinstance(name, str) or name in ("", ".", ".."):
        return None
    if "/" in name or "\\" in name or "\x00" in name:
        return None
    if Path(name).name != name:
        return None
    return name


def _contained_folder(base: Path, subfolder: Any) -> Optional[Path]:
    if not isinstance(subfolder, str) or "\x00" in subfolder:
        return None
    resolved_base = base.resolve(strict=False)
    folder = (resolved_base / subfolder).resolve(strict=False) if subfolder else resolved_base
    if folder != resolved_base and resolved_base not in folder.parents:
        return None
    return folder


def _worker_dirs(dirs: Optional[Dict[str, str]] = None) -> Dict[str, Optional[Path]]:
    if dirs is not None:
        return {
            k: (Path(v).resolve(strict=False) if v else None)
            for k, v in dirs.items()
        }
    fp = sys.modules.get("folder_paths")
    if fp is None:
        try:
            import folder_paths as fp  # type: ignore[no-redef]
        except Exception:
            fp = None
    if fp is None:
        return {"input": None, "output": None, "temp": None}
    out: Dict[str, Optional[Path]] = {}
    for key, getter in (
        ("input", "get_input_directory"),
        ("output", "get_output_directory"),
        ("temp", "get_temp_directory"),
    ):
        fn = getattr(fp, getter, None)
        try:
            raw = fn() if callable(fn) else None
        except Exception:
            raw = None
        out[key] = Path(raw).resolve(strict=False) if raw else None
    return out


def _remove_outputs(
    entries: Iterable[Any],
    roots: Dict[str, Optional[Path]],
    after: Optional[float] = None,
    before: Optional[float] = None,
) -> Tuple[int, bool]:
    deleted = 0
    complete = True
    for item in entries:
        if not isinstance(item, dict):
            complete = False
            continue
        kind = item.get("type", "output")
        if kind not in ("output", "temp"):
            complete = False
            continue
        base = roots.get(kind)
        if base is None:
            complete = False
            continue
        filename = _safe_filename(item.get("filename"))
        folder = _contained_folder(base, item.get("subfolder", ""))
        if filename is None or folder is None:
            complete = False
            continue
        target = folder / filename
        try:
            st = target.lstat()
        except FileNotFoundError:
            continue
        except OSError as e:
            logger.warning(f"[AI4ArtsEd cleanup] cannot stat {target}: {e}")
            complete = False
            continue
        if not (stat.S_ISREG(st.st_mode) or stat.S_ISLNK(st.st_mode)):
            complete = False
            continue
        if after is not None and st.st_mtime < float(after) - MTIME_SLACK_S:
            continue
        if before is not None and st.st_mtime > float(before) + MTIME_SLACK_S:
            continue
        try:
            target.unlink()
            deleted += 1
        except FileNotFoundError:
            continue
        except OSError as e:
            logger.warning(f"[AI4ArtsEd cleanup] cannot unlink {target}: {e}")
            complete = False
    return deleted, complete


def _remove_inputs(names: Iterable[Any], input_root: Optional[Path]) -> int:
    if input_root is None:
        return 0
    deleted = 0
    for raw in names:
        filename = _safe_filename(raw)
        if filename is None:
            continue
        target = input_root / filename
        try:
            st = target.lstat()
            if not (stat.S_ISREG(st.st_mode) or stat.S_ISLNK(st.st_mode)):
                continue
            target.unlink()
            deleted += 1
        except FileNotFoundError:
            continue
        except OSError as e:
            logger.warning(f"[AI4ArtsEd cleanup] cannot unlink input {target}: {e}")
    return deleted


def _sweep_inputs(spec: Dict[str, Any], input_root: Optional[Path]) -> int:
    if input_root is None or not input_root.is_dir():
        return 0
    older_than = spec.get("older_than_s")
    if isinstance(older_than, bool) or not isinstance(older_than, (int, float)) or older_than < 0:
        return 0
    now_ts = spec.get("now")
    if isinstance(now_ts, bool) or not isinstance(now_ts, (int, float)):
        now_ts = time.time()
    cutoff = float(now_ts) - float(older_than)
    raw_exclude = spec.get("exclude") or []
    exclude = {x for x in raw_exclude if isinstance(x, str)} if isinstance(raw_exclude, list) else set()
    swept = 0
    try:
        entries = list(os.scandir(input_root))
    except OSError:
        return 0
    for entry in entries:
        if entry.name in exclude or not _OWN_INPUT_NAME.match(entry.name):
            continue
        try:
            st = entry.stat(follow_symlinks=False)
            if not (stat.S_ISREG(st.st_mode) or stat.S_ISLNK(st.st_mode)):
                continue
            if st.st_mtime >= cutoff:
                continue
            os.unlink(entry.path)
            swept += 1
        except FileNotFoundError:
            continue
        except OSError as e:
            logger.warning(f"[AI4ArtsEd cleanup] cannot sweep input {entry.path}: {e}")
    return swept


def cleanup(payload: Dict[str, Any], dirs: Optional[Dict[str, str]] = None) -> Dict[str, Any]:
    """Execute the requested cleanup locally on this worker."""
    roots = _worker_dirs(dirs)
    outputs = payload.get("outputs") or []
    inputs = payload.get("inputs") or []
    sweep_spec = payload.get("sweep_unclaimed_inputs")

    after_raw = payload.get("after")
    before_raw = payload.get("before")
    after = float(after_raw) if isinstance(after_raw, (int, float)) and not isinstance(after_raw, bool) else None
    before = float(before_raw) if isinstance(before_raw, (int, float)) and not isinstance(before_raw, bool) else None

    deleted_outputs = 0
    outputs_complete = True
    if isinstance(outputs, list) and outputs:
        deleted_outputs, outputs_complete = _remove_outputs(
            outputs[:MAX_ITEMS], roots, after=after, before=before
        )
    elif outputs:
        outputs_complete = False

    deleted_inputs = 0
    if isinstance(inputs, list) and inputs:
        deleted_inputs = _remove_inputs(inputs[:MAX_ITEMS], roots.get("input"))

    swept_inputs = 0
    if isinstance(sweep_spec, dict):
        swept_inputs = _sweep_inputs(sweep_spec, roots.get("input"))

    return {
        "deleted_outputs": deleted_outputs,
        "deleted_inputs": deleted_inputs,
        "swept_inputs": swept_inputs,
        "outputs_complete": outputs_complete,
    }


def register(routes):
    @routes.post("/ai4artsed/cleanup")
    async def run_cleanup(request):
        if request.content_length is not None and request.content_length > MAX_BODY_BYTES:
            return web.json_response(
                {"error": f"body larger than {MAX_BODY_BYTES} bytes"}, status=413
            )
        try:
            data = await request.json()
        except web.HTTPException:
            raise
        except Exception:
            data = None
        if not isinstance(data, dict):
            return web.json_response({"error": "body is not a JSON object"}, status=400)
        for list_key in ("outputs", "inputs"):
            val = data.get(list_key)
            if val is not None and (not isinstance(val, list) or len(val) > MAX_ITEMS):
                return web.json_response(
                    {"error": f"{list_key} must be a list of at most {MAX_ITEMS} items"},
                    status=400,
                )
        loop = asyncio.get_running_loop()
        try:
            result = await loop.run_in_executor(None, cleanup, data)
        except Exception as e:
            logger.error(f"[AI4ArtsEd cleanup] failed: {e}")
            return web.json_response({"error": str(e)}, status=500)
        return web.json_response(result)


def install() -> bool:
    """Register POST /ai4artsed/cleanup on PromptServer; False where none runs."""
    server = sys.modules.get("server")
    instance = getattr(getattr(server, "PromptServer", None), "instance", None)
    routes = getattr(instance, "routes", None)
    if routes is None:
        return False
    try:
        register(routes)
    except Exception as e:
        logger.error(f"[AI4ArtsEd cleanup] the route stays unregistered: {e}")
        return False
    return True
