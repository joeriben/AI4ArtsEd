"""GPU-free Phase A acceptance & concurrency/load test suite for GpuGate-ExecutorPool (UCD-637).

Exercises real `aiohttp.web` HTTP + WebSocket mock ComfyUI worker instances on
loopback ephemeral ports — never touching physical GPUs — across:
1. Worker auth (`_worker_auth.py`), VRAM budget (`_vram_budget.py`), inventory
   (`_inventory_routes.py`), and HTTP-pure cleanup (`_cleanup_routes.py`).
2. `comfyui_manager.py` `is_local` process-management guard.
3. True 2-slot parallel execution (`vram_budget_mb=44032`, shared worker token,
   wall-clock concurrency == 2) & 12-request 3-slot heterogeneous burst load.
4. Warm-model affinity, `compute_cap` ranking (`sm_120` > `sm_89`), hard
   `requires_nvfp4` constraint (`local/qwen3.8:27b`), version-pin guard, and
   `LONG_HOLD` (`lora_training`) single-slot isolation.
5. Pre-`/prompt` failover (with deferred input re-upload) vs. post-`/prompt`
   mid-run disconnect (`ComfyUINodeLostError` -> HTTP 503, zero double-run,
   node marked unhealthy, exclusive models unavailable until recovery).
6. Active-run routing (`client_for_prompt`, `binding_for_run` live-text controls)
   and device-scoped `step_now(device_id=...)` progress isolation.
7. Single-node default zero-regression contract without `executor_nodes.json`.
"""
from __future__ import annotations

import asyncio
import importlib.util
import json
import os
import threading
import time
import types
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional

import aiohttp
from aiohttp import web
import pytest


REPO_ROOT = Path(__file__).resolve().parents[2]
WORKER_PKG_DIR = REPO_ROOT / "comfyui_nodes" / "ai4artsed_comfyui"


def _ensure_worker_pkg() -> None:
    import sys
    if "ai4artsed_comfyui" not in sys.modules:
        pkg = types.ModuleType("ai4artsed_comfyui")
        pkg.__path__ = [str(WORKER_PKG_DIR)]  # type: ignore[attr-defined]
        sys.modules["ai4artsed_comfyui"] = pkg


def _load_worker_module(mod_name: str):
    import importlib
    _ensure_worker_pkg()
    return importlib.import_module(f"ai4artsed_comfyui.{mod_name}")


# ============================================================================
# In-process multi-worker HTTP + WebSocket Mock ComfyUI Server
# ============================================================================

class MockComfyWorker:
    """Real `aiohttp.web` HTTP + `/ws` mock ComfyUI node running on its own
    background event loop thread."""

    def __init__(
        self,
        node_id: str,
        *,
        secret: str = "",
        comfyui_version: str = "0.44.2",
        compute_cap: str = "sm_120",
        device_name: str = "NVIDIA Mock GPU",
        vram_total_mb: float = 44032.0,
        vram_free_mb: float = 40960.0,
        vram_budget_mb: Optional[int] = 44032,
        inventory: Optional[Dict[str, Any]] = None,
        exec_delay_s: float = 0.12,
    ) -> None:
        self.node_id = node_id
        self.secret = secret
        self.comfyui_version = comfyui_version
        self.compute_cap = compute_cap
        self.device_name = device_name
        self.vram_total_mb = vram_total_mb
        self.vram_free_mb = vram_free_mb
        self.vram_budget_mb = vram_budget_mb
        self.exec_delay_s = exec_delay_s

        base_inv = {
            "comfyui_version": comfyui_version,
            "device_name": device_name,
            "compute_cap": compute_cap,
            "vram_total_mb": vram_total_mb,
            "vram_free_mb": vram_free_mb,
            "vram_budget_mb": vram_budget_mb,
            "checkpoints": ["sd3.5_large.safetensors"],
            "diffusion_models": ["flux2_dev.safetensors"],
            "vae": ["ae.safetensors"],
            "text_encoders": ["t5xxl_fp16.safetensors"],
            "loras": [],
            "llm": [],
            "stations": {},
            "media": [],
        }
        if inventory:
            base_inv.update(inventory)
        self.inventory = base_inv

        self.healthy_http = True
        self.fail_next_prompt_connect = False
        self.drop_mid_run = False

        self.active_now = 0
        self.max_concurrent = 0
        self._lock = threading.Lock()

        self.prompts_received: List[str] = []
        self.uploads_received: List[str] = []
        self.cleanups_received: List[dict] = []
        self.frees_received: List[dict] = []
        self.interrupted: int = 0
        self.live_controls_received: List[tuple] = []
        self.auth_failures: int = 0
        self.history: Dict[str, dict] = {}
        self.generated_files: Dict[str, bytes] = {}
        self._ws_clients: Dict[str, List[web.WebSocketResponse]] = {}

        self._loop: Optional[asyncio.AbstractEventLoop] = None
        self._thread: Optional[threading.Thread] = None
        self._runner: Optional[web.AppRunner] = None
        self.port: int = 0
        self.url: str = ""

    def _check_auth(self, request: web.Request) -> Optional[web.Response]:
        if not self.secret:
            return None
        tok = request.headers.get("X-AI4ArtsEd-Worker-Token", "")
        if not tok and request.path == "/ws":
            tok = request.query.get("token", "")
        if tok != self.secret:
            self.auth_failures += 1
            return web.json_response({"error": "unauthorized"}, status=401)
        return None

    async def _handle_system_stats(self, request: web.Request) -> web.Response:
        if not self.healthy_http:
            return web.json_response({"error": "down"}, status=503)
        denied = self._check_auth(request)
        if denied is not None:
            return denied
        return web.json_response({
            "system": {"comfyui_version": self.comfyui_version},
            "devices": [{
                "name": self.device_name,
                "type": "cuda",
                "vram_total": int(self.vram_total_mb * 1024 * 1024),
                "vram_free": int(self.vram_free_mb * 1024 * 1024),
            }],
        })

    async def _handle_inventory(self, request: web.Request) -> web.Response:
        if not self.healthy_http:
            return web.json_response({"error": "down"}, status=503)
        denied = self._check_auth(request)
        if denied is not None:
            return denied
        inv = dict(self.inventory)
        inv["comfyui_version"] = self.comfyui_version
        inv["compute_cap"] = self.compute_cap
        return web.json_response(inv)

    async def _handle_object_info(self, request: web.Request) -> web.Response:
        if not self.healthy_http:
            return web.json_response({"error": "down"}, status=503)
        denied = self._check_auth(request)
        if denied is not None:
            return denied
        return web.json_response({
            "CheckpointLoaderSimple": {
                "input": {"required": {"ckpt_name": [list(self.inventory.get("checkpoints") or [])]}}
            },
            "UNETLoader": {
                "input": {"required": {"unet_name": [list(self.inventory.get("diffusion_models") or [])]}}
            },
            "VAELoader": {
                "input": {"required": {"vae_name": [list(self.inventory.get("vae") or [])]}}
            },
            "CLIPLoader": {
                "input": {"required": {"clip_name": [list(self.inventory.get("text_encoders") or [])]}}
            },
        })

    async def _handle_upload(self, request: web.Request) -> web.Response:
        denied = self._check_auth(request)
        if denied is not None:
            return denied
        reader = await request.multipart()
        saved_name = f"upload_{uuid.uuid4().hex[:8]}.png"
        while True:
            part = await reader.next()
            if part is None:
                break
            if part.filename:
                saved_name = part.filename
            await part.read()
        self.uploads_received.append(saved_name)
        return web.json_response({"name": saved_name, "subfolder": "", "type": "input"})

    async def _handle_cleanup(self, request: web.Request) -> web.Response:
        denied = self._check_auth(request)
        if denied is not None:
            return denied
        body = await request.json()
        self.cleanups_received.append(body)
        outs = body.get("outputs") or []
        ins = body.get("inputs") or []
        for item in outs:
            if isinstance(item, dict) and item.get("filename"):
                self.generated_files.pop(str(item["filename"]), None)
        return web.json_response({
            "deleted_outputs": len(outs),
            "outputs_complete": True,
            "deleted_inputs": len(ins),
            "swept_inputs": 0,
        })

    async def _handle_view(self, request: web.Request) -> web.Response:
        if not self.healthy_http:
            return web.json_response({"error": "down"}, status=503)
        denied = self._check_auth(request)
        if denied is not None:
            return denied
        fname = request.query.get("filename", "")
        if fname in self.generated_files:
            return web.Response(body=self.generated_files[fname], content_type="image/png")
        return web.json_response({"error": "not found"}, status=404)

    async def _handle_card(self, request: web.Request) -> web.Response:
        if not self.healthy_http:
            return web.json_response({"error": "down"}, status=503)
        denied = self._check_auth(request)
        if denied is not None:
            return denied
        return web.json_response({
            "total_mb": self.vram_total_mb,
            "free_mb": self.vram_free_mb,
            "loaded_models": [],
        })

    async def _handle_ws(self, request: web.Request) -> web.StreamResponse:
        denied = self._check_auth(request)
        if denied is not None:
            return denied
        client_id = request.query.get("clientId", "default")
        ws = web.WebSocketResponse()
        await ws.prepare(request)
        self._ws_clients.setdefault(client_id, []).append(ws)
        try:
            async for _msg in ws:
                pass
        finally:
            lst = self._ws_clients.get(client_id, [])
            if ws in lst:
                lst.remove(ws)
        return ws

    async def _handle_prompt(self, request: web.Request) -> web.Response:
        denied = self._check_auth(request)
        if denied is not None:
            return denied
        if self.fail_next_prompt_connect or not self.healthy_http:
            # Close raw transport before sending any HTTP response so client
            # observes a pre-/prompt connection error cleanly.
            transport = request.transport
            if transport is not None:
                transport.abort()
            raise asyncio.CancelledError()

        data = await request.json()
        client_id = data.get("client_id", "default")
        prompt_id = f"{self.node_id}-{uuid.uuid4().hex[:8]}"
        self.prompts_received.append(prompt_id)

        asyncio.create_task(self._simulate_execution(client_id, prompt_id, data.get("prompt") or {}))
        return web.json_response({"prompt_id": prompt_id, "number": len(self.prompts_received)})

    async def _simulate_execution(self, client_id: str, prompt_id: str, workflow: dict) -> None:
        with self._lock:
            self.active_now += 1
            if self.active_now > self.max_concurrent:
                self.max_concurrent = self.active_now
        try:
            await self._broadcast(client_id, {
                "type": "executing",
                "data": {"prompt_id": prompt_id, "node": "1"},
            })
            await self._broadcast(client_id, {
                "type": "progress",
                "data": {"prompt_id": prompt_id, "node": "1", "value": 1, "max": 2},
            })
            await asyncio.sleep(self.exec_delay_s / 2.0)

            if self.drop_mid_run:
                self.healthy_http = False
                for ws in list(self._ws_clients.get(client_id, [])):
                    await ws.close()
                return

            await asyncio.sleep(self.exec_delay_s / 2.0)
            out_name = f"{self.node_id}_{prompt_id}.png"
            # Minimal valid 1x1 PNG header/payload
            self.generated_files[out_name] = (
                b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01"
                b"\x00\x00\x00\x01\x08\x02\x00\x00\x00\x90wS\xde\x00\x00"
                b"\x00\x0cIDATx\x9cc\xf8\xcf\xc0\x00\x00\x03\x01\x01\x00"
                b"\xc9\xfe\x92\xef\x00\x00\x00\x00IEND\xaeB`\x82"
            )
            outputs = {
                "9": {
                    "images": [{"filename": out_name, "subfolder": "", "type": "output"}],
                    "text": [f"ok:{self.node_id}"],
                }
            }
            self.history[prompt_id] = {
                "prompt": [1, prompt_id, workflow, {}, ["9"]],
                "outputs": outputs,
                "status": {"status_str": "success", "completed": True, "messages": []},
            }
            await self._broadcast(client_id, {
                "type": "executed",
                "data": {"prompt_id": prompt_id, "node": "9", "output": outputs["9"]},
            })
            await self._broadcast(client_id, {
                "type": "executing",
                "data": {"prompt_id": prompt_id, "node": None},
            })
        finally:
            with self._lock:
                self.active_now -= 1

    async def _broadcast(self, client_id: str, payload: dict) -> None:
        raw = json.dumps(payload)
        for ws in list(self._ws_clients.get(client_id, [])):
            if not ws.closed:
                try:
                    await ws.send_str(raw)
                except Exception:
                    pass

    async def _handle_history_one(self, request: web.Request) -> web.Response:
        if not self.healthy_http:
            return web.json_response({"error": "down"}, status=503)
        denied = self._check_auth(request)
        if denied is not None:
            return denied
        pid = request.match_info["prompt_id"]
        if pid in self.history:
            return web.json_response({pid: self.history[pid]})
        return web.json_response({})

    async def _handle_history_all(self, request: web.Request) -> web.Response:
        if not self.healthy_http:
            return web.json_response({"error": "down"}, status=503)
        denied = self._check_auth(request)
        if denied is not None:
            return denied
        return web.json_response(dict(self.history))

    async def _handle_history_post(self, request: web.Request) -> web.Response:
        denied = self._check_auth(request)
        if denied is not None:
            return denied
        body = await request.json()
        for pid in body.get("delete") or []:
            self.history.pop(pid, None)
        return web.json_response({"ok": True})

    async def _handle_queue(self, request: web.Request) -> web.Response:
        if not self.healthy_http:
            return web.json_response({"error": "down"}, status=503)
        denied = self._check_auth(request)
        if denied is not None:
            return denied
        if request.method == "POST":
            return web.json_response({"ok": True})
        return web.json_response({"queue_running": [], "queue_pending": []})

    async def _handle_interrupt(self, request: web.Request) -> web.Response:
        denied = self._check_auth(request)
        if denied is not None:
            return denied
        self.interrupted += 1
        return web.json_response({"ok": True})

    async def _handle_free(self, request: web.Request) -> web.Response:
        denied = self._check_auth(request)
        if denied is not None:
            return denied
        body = await request.json()
        self.frees_received.append(body)
        return web.json_response({"ok": True})

    async def _handle_live_controls(self, request: web.Request) -> web.Response:
        denied = self._check_auth(request)
        if denied is not None:
            return denied
        rid = request.match_info["run_id"]
        body = await request.json()
        self.live_controls_received.append((rid, body))
        return web.json_response({"ok": True})

    def start(self) -> "MockComfyWorker":
        ready = threading.Event()

        def _run() -> None:
            loop = asyncio.new_event_loop()
            self._loop = loop
            asyncio.set_event_loop(loop)
            app = web.Application()
            app.router.add_get("/system_stats", self._handle_system_stats)
            app.router.add_get("/ai4artsed/inventory", self._handle_inventory)
            app.router.add_get("/ai4artsed/card", self._handle_card)
            app.router.add_get("/object_info", self._handle_object_info)
            app.router.add_post("/upload/image", self._handle_upload)
            app.router.add_post("/ai4artsed/cleanup", self._handle_cleanup)
            app.router.add_get("/view", self._handle_view)
            app.router.add_get("/ws", self._handle_ws)
            app.router.add_post("/prompt", self._handle_prompt)
            app.router.add_get("/history", self._handle_history_all)
            app.router.add_get("/history/{prompt_id}", self._handle_history_one)
            app.router.add_post("/history", self._handle_history_post)
            app.router.add_get("/queue", self._handle_queue)
            app.router.add_post("/queue", self._handle_queue)
            app.router.add_post("/interrupt", self._handle_interrupt)
            app.router.add_post("/free", self._handle_free)
            app.router.add_post("/ai4artsed/llm/live/{run_id}", self._handle_live_controls)

            async def _boot():
                self._runner = web.AppRunner(app)
                await self._runner.setup()
                site = web.TCPSite(self._runner, "127.0.0.1", 0)
                await site.start()
                sockets = site._server.sockets
                self.port = sockets[0].getsockname()[1]
                self.url = f"http://127.0.0.1:{self.port}"
                ready.set()

            loop.run_until_complete(_boot())
            loop.run_forever()
            loop.run_until_complete(self._runner.cleanup())
            loop.close()

        self._thread = threading.Thread(target=_run, daemon=True)
        self._thread.start()
        assert ready.wait(timeout=5.0), "MockComfyWorker failed to start"
        return self

    def stop(self) -> None:
        if self._loop is not None:
            self._loop.call_soon_threadsafe(self._loop.stop)
        if self._thread is not None:
            self._thread.join(timeout=5.0)


@pytest.fixture
def isolated_pool(monkeypatch):
    """Install a clean GpuGate + WS client pool backed by given node dicts and
    tear down cleanly afterwards."""
    import config
    from my_app.services import gpu_gate as gg
    from my_app.services import comfyui_ws_client as cws
    from my_app.services.model_availability_service import clear_availability_caches

    workers: List[MockComfyWorker] = []
    gates: List[gg.GpuGate] = []

    def _configure(nodes: List[dict], *, secret_env_name: str = "UCD637_TEST_WORKER_SECRET", secret_val: str = ""):
        if secret_val:
            monkeypatch.setenv(secret_env_name, secret_val)
        else:
            monkeypatch.delenv(secret_env_name, raising=False)
        node_cfgs = [
            config.ExecutorNodeConfig(
                id=n["id"],
                url=n["url"],
                is_local=bool(n.get("is_local", False)),
                vram_budget_mb=n.get("vram_budget_mb"),
                worker_secret_env=n.get("worker_secret_env") or n.get("secret_env") or None,
            )
            for n in nodes
        ]
        json_entries = [
            {
                "id": c.id,
                "url": c.url,
                "is_local": c.is_local,
                "vram_budget_mb": c.vram_budget_mb,
                "worker_secret_env": c.worker_secret_env,
            }
            for c in node_cfgs
        ]
        monkeypatch.setenv(
            "EXECUTOR_NODES_JSON",
            json.dumps({"pinned_comfyui_version": "0.44.2", "nodes": json_entries}),
        )
        monkeypatch.setattr(config, "COMFYUI_PINNED_VERSION", "0.44.2")
        if node_cfgs:
            monkeypatch.setattr(config, "COMFYUI_URL", node_cfgs[0].url)
        cws.reset_comfyui_ws_clients()
        clear_availability_caches()
        gate = gg.GpuGate(nodes=node_cfgs, pinned_version="0.44.2", enable_health_poller=False)
        gate._explicit_pool = True
        monkeypatch.setattr(gg, "_gate", gate)
        gates.append(gate)
        gate.poll_pool_once(force_inventory=True)
        return gate

    def _spawn(**kwargs) -> MockComfyWorker:
        w = MockComfyWorker(**kwargs).start()
        workers.append(w)
        return w

    yield _spawn, _configure

    for g in gates:
        g.close()
    cws.reset_comfyui_ws_clients()
    clear_availability_caches()
    for w in workers:
        w.stop()


# ============================================================================
# 1. Worker Package Unit Tests (Auth, VRAM Budget, Inventory, Cleanup)
# ============================================================================

def test_worker_auth_middleware_enforces_token_and_loopback_internal(monkeypatch):
    worker_auth = _load_worker_module("_worker_auth")

    async def _ok_handler(request):
        return web.json_response({"ok": True})

    async def _run():
        # Secret enabled: missing/wrong token -> 401; right header -> 200; /ws?token= -> 200;
        # /internal from non-loopback -> 403 even with valid token.
        monkeypatch.setenv("AI4ARTSED_WORKER_SECRET", "s3cr3t-token-99")
        mw = worker_auth.make_middleware()

        class _Req:
            def __init__(self, path, headers=None, query=None, remote="127.0.0.1"):
                self.path = path
                self.headers = headers or {}
                self.query = query or {}
                self.remote = remote

        r_missing = await mw(_Req("/system_stats"), _ok_handler)
        assert r_missing.status == 401

        r_wrong = await mw(_Req("/prompt", headers={"X-AI4ArtsEd-Worker-Token": "wrong"}), _ok_handler)
        assert r_wrong.status == 401

        r_valid = await mw(_Req("/prompt", headers={"X-AI4ArtsEd-Worker-Token": "s3cr3t-token-99"}), _ok_handler)
        assert r_valid.status == 200

        r_ws_query = await mw(_Req("/ws", query={"token": "s3cr3t-token-99"}), _ok_handler)
        assert r_ws_query.status == 200

        r_ws_bad = await mw(_Req("/ws", query={"token": "nope"}), _ok_handler)
        assert r_ws_bad.status == 401

        r_internal_remote = await mw(
            _Req("/internal/logs", headers={"X-AI4ArtsEd-Worker-Token": "s3cr3t-token-99"}, remote="198.51.100.42"),
            _ok_handler,
        )
        assert r_internal_remote.status == 403

        r_internal_local = await mw(
            _Req("/internal/logs", headers={"X-AI4ArtsEd-Worker-Token": "s3cr3t-token-99"}, remote="127.0.0.1"),
            _ok_handler,
        )
        assert r_internal_local.status == 200

        # Secret unset: regular routes open, /internal still loopback-only
        monkeypatch.delenv("AI4ARTSED_WORKER_SECRET", raising=False)
        mw_open = worker_auth.make_middleware()
        assert (await mw_open(_Req("/system_stats", remote="198.51.100.42"), _ok_handler)).status == 200
        assert (await mw_open(_Req("/internal/logs", remote="198.51.100.42"), _ok_handler)).status == 403

    asyncio.run(_run())


def test_worker_vram_budget_caps_fraction_total_and_free_memory():
    vram_budget = _load_worker_module("_vram_budget")
    fractions_called = []

    fake_dev = types.SimpleNamespace(type="cuda", index=0)
    fake_cuda = types.SimpleNamespace(
        is_available=lambda: True,
        memory_stats=lambda dev=None: {"active_bytes.all.current": 10 * 1024**3},
        set_per_process_memory_fraction=lambda frac, dev=0: fractions_called.append((round(frac, 6), dev)),
    )
    fake_torch = types.SimpleNamespace(cuda=fake_cuda)

    # Physical GPU has 96 GiB total and 80 GiB free; budget is 43 GiB (44032 MiB).
    fake_mm = types.SimpleNamespace(
        get_torch_device=lambda: fake_dev,
        get_total_memory=lambda dev=None, torch_total_too=False: (
            (96 * 1024**3, 96 * 1024**3) if torch_total_too else 96 * 1024**3
        ),
        get_free_memory=lambda dev=None, torch_free_too=False: (
            (80 * 1024**3, 80 * 1024**3) if torch_free_too else 80 * 1024**3
        ),
    )

    budget_bytes = vram_budget.apply_to_model_management(fake_mm, 44032.0, torch_mod=fake_torch)
    try:
        expected_bytes = 44032 * 1024 * 1024  # 43 GiB
        assert budget_bytes == expected_bytes
        assert len(fractions_called) == 1
        assert abs(fractions_called[0][0] - (expected_bytes / (96 * 1024**3))) < 1e-5
        assert fake_mm.get_total_memory() == expected_bytes
        assert fake_mm.get_total_memory(torch_total_too=True) == (expected_bytes, expected_bytes)
        # Free = min(physical 80 GiB, 43 GiB budget - 10 GiB active = 33 GiB)
        assert fake_mm.get_free_memory() == 33 * 1024**3
        assert fake_mm.get_free_memory(torch_free_too=True) == (33 * 1024**3, 33 * 1024**3)
    finally:
        vram_budget.apply_to_model_management(fake_mm, None, torch_mod=fake_torch)


def test_worker_inventory_and_cleanup_routes_end_to_end(tmp_path, monkeypatch):
    inv_mod = _load_worker_module("_inventory_routes")
    clean_mod = _load_worker_module("_cleanup_routes")

    models_dir = tmp_path / "models"
    llm_ok = models_dir / "llm" / "Qwen3-8B"
    llm_ok.mkdir(parents=True)
    (llm_ok / "config.json").write_text("{}", encoding="utf-8")
    (llm_ok / "model.safetensors").write_bytes(b"weights")

    llm_incomplete = models_dir / "llm" / "Broken-LLM"
    llm_incomplete.mkdir(parents=True)
    (llm_incomplete / "config.json").write_text("{}", encoding="utf-8")
    (llm_incomplete / "part.incomplete").write_bytes(b"partial")

    fake_fp = types.SimpleNamespace(
        models_dir=str(models_dir),
        get_filename_list=lambda folder: {
            "checkpoints": ["sd3.5_large.safetensors"],
            "diffusion_models": ["flux2_dev.safetensors"],
            "vae": ["ae.safetensors"],
            "text_encoders": ["qwen_3_8_27b_nvfp4.safetensors"],
            "loras": ["style_a.safetensors"],
        }.get(folder, []),
    )
    monkeypatch.setattr(inv_mod._card_routes, "card", lambda: {
        "total_mb": 44032.0,
        "free_mb": 41000.0,
        "loaded_models": [{"model": "sd3.5_large.safetensors", "vram_mb": 8192}],
    })
    monkeypatch.setattr(inv_mod, "_device_facts", lambda: {
        "device_name": "NVIDIA RTX PRO 6000 Blackwell",
        "compute_cap": "sm_120",
    })
    monkeypatch.setattr(inv_mod, "_comfyui_version", lambda: "0.44.2")
    monkeypatch.setattr(inv_mod._station_routes, "stations", lambda: {
        "heartmula": {"library": True, "installed": ["HeartMuLa-oss-3B"]},
    })
    monkeypatch.setattr(inv_mod._vram_budget, "active_budget_mb", lambda: 44032.0)

    snap = inv_mod.inventory(folder_paths_mod=fake_fp)
    assert snap["comfyui_version"] == "0.44.2"
    assert snap["compute_cap"] == "sm_120"
    assert snap["llm"] == ["Qwen3-8B"]
    assert snap["media"] == ["heartmula:HeartMuLa-oss-3B"]
    assert "qwen_3_8_27b_nvfp4.safetensors" in snap["text_encoders"]
    assert snap["resident_models"] == ["sd3.5_large.safetensors"]

    # Cleanup traversal guard + deletion
    for d in ("input", "output", "temp"):
        (tmp_path / d).mkdir()
    (tmp_path / "keep_outside.txt").write_text("secret", encoding="utf-8")
    (tmp_path / "output" / "gen.png").write_bytes(b"img")
    (tmp_path / "input" / "ai4artsed_001122334455_in.png").write_bytes(b"in")

    res = clean_mod.cleanup(
        {
            "outputs": [
                {"type": "output", "subfolder": "", "filename": "gen.png"},
                {"type": "output", "subfolder": "", "filename": "../keep_outside.txt"},
            ],
            "inputs": ["ai4artsed_001122334455_in.png", "../keep_outside.txt"],
        },
        dirs={d: str(tmp_path / d) for d in ("input", "output", "temp")},
    )
    assert res["deleted_outputs"] == 1
    assert res["outputs_complete"] is False  # traversal entry rejected
    assert res["deleted_inputs"] == 1
    assert not (tmp_path / "output" / "gen.png").exists()
    assert not (tmp_path / "input" / "ai4artsed_001122334455_in.png").exists()
    assert (tmp_path / "keep_outside.txt").exists()


# ============================================================================
# 2. Remote `is_local == False` Process-Management Guard (`comfyui_manager.py`)
# ============================================================================

def test_comfyui_manager_never_touches_os_processes_when_only_remote_nodes_exist(monkeypatch):
    import subprocess
    from my_app.services import gpu_gate as gg
    from my_app.services.comfyui_manager import ComfyUIManager

    prev_gate = getattr(gg, "_gate", None)
    monkeypatch.setattr(gg, "_gate", None)
    popen_calls = []
    kill_calls = []
    monkeypatch.setattr(subprocess, "Popen", lambda *a, **kw: popen_calls.append((a, kw)))
    monkeypatch.setattr(os, "killpg", lambda *a, **kw: kill_calls.append((a, kw)))
    monkeypatch.setenv(
        "EXECUTOR_NODES_JSON",
        json.dumps({
            "pinned_comfyui_version": "0.44.2",
            "nodes": [{"id": "remote-0", "url": "http://127.0.0.1:9", "is_local": False, "vram_budget_mb": None}],
        }),
    )

    try:
        mgr = ComfyUIManager()
        assert mgr.local_nodes() == []
        assert asyncio.run(mgr.ensure_comfyui_available()) is False
        assert asyncio.run(mgr.ensure_comfyui_available("remote-0")) is False
        assert asyncio.run(mgr._start_comfyui(mgr._configured_nodes()[0])) is False
        assert popen_calls == []
        assert kill_calls == []
    finally:
        created = getattr(gg, "_gate", None)
        if created is not None and created is not prev_gate:
            created.close()


# ============================================================================
# 3. True 2-Slot Parallelism + 3-Slot 12-Request Heterogeneous Burst Load
# ============================================================================

def test_two_slot_pool_executes_two_comfyui_workflows_truly_in_parallel(isolated_pool):
    from my_app.services.gpu_lease_client import gpu_lease_sync
    from my_app.services.comfyui_ws_client import get_comfyui_ws_client

    spawn, configure = isolated_pool
    secret = "shared-worker-secret-2slot"
    w0 = spawn(node_id="local-0", secret=secret, exec_delay_s=0.30, vram_budget_mb=44032)
    w1 = spawn(node_id="local-1", secret=secret, exec_delay_s=0.30, vram_budget_mb=44032)

    gate = configure(
        [
            {"id": "local-0", "url": w0.url, "is_local": True, "secret_env": "UCD637_TEST_WORKER_SECRET", "vram_budget_mb": 44032},
            {"id": "local-1", "url": w1.url, "is_local": True, "secret_env": "UCD637_TEST_WORKER_SECRET", "vram_budget_mb": 44032},
        ],
        secret_val=secret,
    )
    assert len(gate.slots()) == 2
    assert all(s.healthy for s in gate.slots())

    barrier = threading.Barrier(2, timeout=5.0)
    entered_both = threading.Event()
    active_leases = 0
    lk = threading.Lock()
    results = []

    def _worker_run(idx: int):
        nonlocal active_leases
        wf = {
            "1": {"class_type": "CheckpointLoaderSimple", "inputs": {"ckpt_name": "sd3.5_large.safetensors"}},
            "9": {"class_type": "SaveImage", "inputs": {"filename_prefix": f"job_{idx}"}},
        }
        with gpu_lease_sync("comfyui", "sd3.5_large.safetensors") as slot_lease:
            with lk:
                active_leases += 1
                if active_leases == 2:
                    entered_both.set()
            barrier.wait()  # Proves BOTH slots hold active GPU leases simultaneously!
            res = asyncio.run(get_comfyui_ws_client().submit_and_track(wf))
            results.append((slot_lease.node_id, bool(res.prompt_id and res.media_files)))
            with lk:
                active_leases -= 1

    t0 = time.monotonic()
    threads = [threading.Thread(target=_worker_run, args=(i,)) for i in range(2)]
    for t in threads:
        t.start()
    for t in threads:
        t.join(timeout=10.0)
    elapsed = time.monotonic() - t0

    assert entered_both.is_set(), "Expected both executor slots active simultaneously"
    assert sorted(nid for nid, _ in results) == ["local-0", "local-1"]
    assert all(ok for _, ok in results)
    assert len(w0.prompts_received) == 1
    assert len(w1.prompts_received) == 1
    assert w0.auth_failures == 0 and w1.auth_failures == 0
    # Cleanup posted over HTTP to each respective worker
    assert len(w0.cleanups_received) >= 1
    assert len(w1.cleanups_received) >= 1
    assert elapsed < 3.0


def test_burst_load_12_concurrent_requests_across_3_heterogeneous_slots_with_deferred_uploads(isolated_pool):
    from my_app.services.gpu_lease_client import gpu_lease_sync
    from my_app.services.comfyui_ws_client import get_comfyui_ws_client, upload_name

    spawn, configure = isolated_pool
    secret = "burst-secret"
    workers = [
        spawn(node_id="node-0", secret=secret, compute_cap="sm_120", exec_delay_s=0.06),
        spawn(node_id="node-1", secret=secret, compute_cap="sm_120", exec_delay_s=0.06),
        spawn(node_id="node-2", secret=secret, compute_cap="sm_89", exec_delay_s=0.06),
    ]
    configure(
        [
            {"id": w.node_id, "url": w.url, "is_local": i < 2, "secret_env": "UCD637_TEST_WORKER_SECRET", "vram_budget_mb": 44032}
            for i, w in enumerate(workers)
        ],
        secret_val=secret,
    )

    outcomes: List[tuple] = []
    errors: List[BaseException] = []
    out_lock = threading.Lock()

    def _one_job(i: int):
        try:
            wf = {
                "1": {"class_type": "LoadImage", "inputs": {"image": "placeholder.png"}},
                "2": {"class_type": "UNETLoader", "inputs": {"unet_name": "flux2_dev.safetensors"}},
            }
            raw_name = f"burst_{i}.png"
            uploaded_names: List[str] = []

            async def _run():
                ws = get_comfyui_ws_client()

                async def _before_submit():
                    stored = await get_comfyui_ws_client().upload_file(b"img-bytes", raw_name)
                    uploaded_names.append(stored)
                    wf["1"]["inputs"]["image"] = stored

                return await ws.submit_and_track(wf, before_submit=_before_submit)

            with gpu_lease_sync("comfyui", "flux2_dev.safetensors") as lease:
                res = asyncio.run(_run())
                with out_lock:
                    outcomes.append((i, lease.node_id, uploaded_names[-1], res.outputs_metadata["9"]["text"][0]))
        except BaseException as e:
            with out_lock:
                errors.append(e)

    threads = [threading.Thread(target=_one_job, args=(i,)) for i in range(12)]
    for t in threads:
        t.start()
    for t in threads:
        t.join(timeout=20.0)

    assert errors == []
    assert len(outcomes) == 12
    by_id = {w.node_id: w for w in workers}
    total_prompts = sum(len(w.prompts_received) for w in workers)
    assert total_prompts == 12
    # Every run's output came from its leased worker AND its uploaded input landed on THAT worker!
    for _i, nid, uname, txt in outcomes:
        assert txt == f"ok:{nid}"
        assert uname in by_id[nid].uploads_received


# ============================================================================
# 4. Affinity, compute_cap, requires_nvfp4, Version Pin & LONG_HOLD
# ============================================================================

def test_scheduler_warm_affinity_compute_cap_nvfp4_version_pin_and_long_hold(isolated_pool):
    from my_app.services.gpu_gate import GpuBusy
    from my_app.services.gpu_lease_client import gpu_lease_sync

    spawn, configure = isolated_pool
    w_sm89 = spawn(
        node_id="ada-89",
        compute_cap="sm_89",
        inventory={
            "checkpoints": ["sd3.5_large.safetensors"],
            "llm": ["Qwen--Qwen3.8-27B-FP8", "Qwen--Qwen3-8B"],
            "text_encoders": ["qwen3.8_27b_nvfp4_mtp.safetensors"],
        },
    )
    w_sm120 = spawn(
        node_id="blackwell-120",
        compute_cap="sm_120",
        inventory={
            "checkpoints": ["sd3.5_large.safetensors"],
            "llm": ["Qwen--Qwen3.8-27B-FP8", "Qwen--Qwen3-8B"],
            "text_encoders": ["qwen3.8_27b_nvfp4_mtp.safetensors"],
        },
    )
    w_badver = spawn(
        node_id="wrong-ver",
        comfyui_version="0.43.0",
        compute_cap="sm_120",
    )

    gate = configure([
        {"id": "ada-89", "url": w_sm89.url, "is_local": False, "secret_env": "", "vram_budget_mb": None},
        {"id": "blackwell-120", "url": w_sm120.url, "is_local": True, "secret_env": "", "vram_budget_mb": 44032},
        {"id": "wrong-ver", "url": w_badver.url, "is_local": False, "secret_env": "", "vram_budget_mb": None},
    ])

    # 1. Version mismatch node is excluded
    st = {s["id"]: s for s in gate.get_status()["slots"]}
    assert st["wrong-ver"]["version_ok"] is False

    # 2. Cold tie-breaker prefers sm_120 over sm_89
    with gpu_lease_sync("comfyui", "sd3.5_large.safetensors") as l1:
        assert l1.node_id == "blackwell-120"

    # 3. Warm-model affinity: mark Qwen3-8B warm on ada-89 (sm_89) -> next Qwen3-8B prefers warm ada-89 over cold blackwell-120!
    with gpu_lease_sync("llm", "local/qwen3:8b", preferred_node_id="ada-89") as l_seed:
        assert l_seed.node_id == "ada-89"
    with gpu_lease_sync("llm", "local/qwen3:8b") as l_warm:
        assert l_warm.node_id == "ada-89"

    # 4. Hard `requires_nvfp4` constraint: `local/qwen3.8:27b` ONLY runs on sm_120!
    with gpu_lease_sync("llm", "local/qwen3.8:27b") as l_fp4:
        assert l_fp4.node_id == "blackwell-120"

    # 5. LONG_HOLD (`lora_training`) occupies one slot while the remaining slot stays usable!
    hold_lease = gate.acquire("lora_training", "sd3.5_large.safetensors", required_mb=0)
    try:
        assert hold_lease.node_id == "blackwell-120"
        with gpu_lease_sync("comfyui", "sd3.5_large.safetensors") as l_other:
            assert l_other.node_id == "ada-89"
    finally:
        gate.release(hold_lease)

    gate.mark_node_unhealthy("blackwell-120", "simulated outage")
    with pytest.raises(GpuBusy):
        gate.acquire("llm", "local/qwen3.8:27b", required_mb=0)


# ============================================================================
# 5. Pre-/prompt Failover vs. Post-/prompt Mid-Run Disconnect + Availability
# ============================================================================

def test_pre_prompt_connection_failure_fails_over_once_and_reuploads_input(isolated_pool):
    from my_app.services.comfyui_ws_client import get_comfyui_ws_client, upload_name

    spawn, configure = isolated_pool
    w0 = spawn(node_id="node-0", compute_cap="sm_120")
    w1 = spawn(node_id="node-1", compute_cap="sm_89")
    gate = configure([
        {"id": "node-0", "url": w0.url, "is_local": True, "secret_env": "", "vram_budget_mb": None},
        {"id": "node-1", "url": w1.url, "is_local": False, "secret_env": "", "vram_budget_mb": None},
    ])

    # node-0 (higher compute_cap, chosen first) aborts connection on POST /prompt!
    w0.fail_next_prompt_connect = True
    wf = {
        "1": {"class_type": "LoadImage", "inputs": {"image": "init.png"}},
        "2": {"class_type": "CheckpointLoaderSimple", "inputs": {"ckpt_name": "sd3.5_large.safetensors"}},
    }
    attempts_uploaded: List[str] = []

    async def _run():
        ws = get_comfyui_ws_client()

        async def _before_submit():
            stored = await get_comfyui_ws_client().upload_file(b"payload", "failover.png")
            attempts_uploaded.append(stored)
            wf["1"]["inputs"]["image"] = stored

        return await ws.submit_and_track(wf, before_submit=_before_submit)

    res = asyncio.run(_run())
    assert res.prompt_id.startswith("node-1-")
    assert res.outputs_metadata["9"]["text"] == ["ok:node-1"]
    assert w0.prompts_received == []
    assert len(w1.prompts_received) == 1
    assert len(attempts_uploaded) == 2
    # Input was uploaded initially to node-0 AND re-uploaded automatically to node-1 on failover!
    assert attempts_uploaded[0] in w0.uploads_received
    assert attempts_uploaded[1] in w1.uploads_received
    # node-0 was marked unhealthy until the next health recovery probe
    slots_by_id = {s.id: s for s in gate.slots()}
    assert slots_by_id["node-0"].healthy is False


def test_mid_run_disconnect_raises_503_without_double_run_and_updates_availability(isolated_pool):
    from my_app.services.comfyui_ws_client import ComfyUINodeLostError, get_comfyui_ws_client
    from my_app.services.llm_client import node_failure_status
    from my_app.services import local_llm_weights, local_media_weights
    from my_app.services.model_availability_service import ModelAvailabilityService

    spawn, configure = isolated_pool
    # Pick real entries from local_llm_weights & local_media_weights so `is_installed` exercises real catalog rows!
    llm_alias = next(iter(local_llm_weights.models().keys()))
    llm_row = local_llm_weights.entry(llm_alias)
    llm_needed = local_llm_weights.required_comfy_file(llm_alias)

    media_alias = next(iter(local_media_weights.models().keys()))
    media_row = local_media_weights.entry(media_alias)

    w0 = spawn(
        node_id="node-0",
        compute_cap="sm_120",
        inventory={
            "checkpoints": ["exclusive_node0.safetensors", "sd3.5_large.safetensors"],
            "llm": [llm_row["dir"]],
            "text_encoders": [llm_needed] if llm_needed else ["t5xxl_fp16.safetensors"],
            "stations": {media_row["station"]: {"library": True, "installed": [media_row["dir"]]}},
            "media": [f"{media_row['station']}:{media_row['dir']}"],
        },
    )
    w1 = spawn(
        node_id="node-1",
        compute_cap="sm_89",
        inventory={
            "checkpoints": ["sd3.5_large.safetensors"],
            "llm": [],
            "text_encoders": ["t5xxl_fp16.safetensors"],
            "stations": {media_row["station"]: {"library": False, "installed": []}},
            "media": [],
        },
    )
    gate = configure([
        {"id": "node-0", "url": w0.url, "is_local": True, "secret_env": "", "vram_budget_mb": None},
        {"id": "node-1", "url": w1.url, "is_local": False, "secret_env": "", "vram_budget_mb": None},
    ])

    # Before failure: exclusive models on node-0 ARE available across all 3 availability surfaces!
    svc = ModelAvailabilityService()
    assert "exclusive_node0.safetensors" in asyncio.run(svc.get_comfyui_models(force_refresh=True))["checkpoints"]
    assert local_llm_weights.is_installed(llm_alias) is True
    assert local_media_weights.is_installed(media_alias) is True

    # Inject mid-run crash on node-0 AFTER /prompt succeeds
    w0.drop_mid_run = True
    wf = {"1": {"class_type": "CheckpointLoaderSimple", "inputs": {"ckpt_name": "sd3.5_large.safetensors"}}}

    with pytest.raises(ComfyUINodeLostError) as exc_info:
        asyncio.run(get_comfyui_ws_client().submit_and_track(wf))

    assert node_failure_status(exc_info.value) in (502, 503)
    # Zero double execution: node-0 received 1 prompt, node-1 received ZERO!
    assert len(w0.prompts_received) == 1
    assert len(w1.prompts_received) == 0

    # Immediately after mid-run drop: node-0 is unhealthy and its exclusive models are UNAVAILABLE!
    assert "exclusive_node0.safetensors" not in asyncio.run(svc.get_comfyui_models())["checkpoints"]
    assert "sd3.5_large.safetensors" in asyncio.run(svc.get_comfyui_models())["checkpoints"]  # still on node-1!
    assert local_llm_weights.is_installed(llm_alias) is False
    assert local_media_weights.is_installed(media_alias) is False

    # Recovery: node-0 comes back healthy -> next poll restores availability!
    w0.drop_mid_run = False
    w0.healthy_http = True
    gate.poll_pool_once(force_inventory=True)
    assert "exclusive_node0.safetensors" in asyncio.run(svc.get_comfyui_models())["checkpoints"]
    assert local_llm_weights.is_installed(llm_alias) is True
    assert local_media_weights.is_installed(media_alias) is True


# ============================================================================
# 6. Side Routes (Active-Run Cancel, Live-Text Controls, Scoped step_now)
# ============================================================================

def test_active_run_routing_for_cancel_live_controls_and_device_scoped_progress(isolated_pool):
    from my_app.services import comfyui_ws_client as cws
    from my_app.services import generation_abort, text_client

    spawn, configure = isolated_pool
    secret = "route-secret"
    w0 = spawn(node_id="node-0", secret=secret, exec_delay_s=0.05)
    w1 = spawn(node_id="node-1", secret=secret, exec_delay_s=0.05)
    configure(
        [
            {"id": "node-0", "url": w0.url, "is_local": True, "secret_env": "UCD637_TEST_WORKER_SECRET", "vram_budget_mb": None},
            {"id": "node-1", "url": w1.url, "is_local": False, "secret_env": "UCD637_TEST_WORKER_SECRET", "vram_budget_mb": None},
        ],
        secret_val=secret,
    )

    # Register two concurrent active runs on separate nodes & devices
    cws.note_active_run("run-live-1", "node-1", w1.url, secret)
    cws.note_active_prompt("pid-on-1", "node-1", w1.url, secret)
    cws.begin_step("pid-on-1", device_id="dev-B")
    cws.note_step("pid-on-1", 14, 30)

    cws.note_active_run("run-live-0", "node-0", w0.url, secret)
    cws.note_active_prompt("pid-on-0", "node-0", w0.url, secret)
    cws.begin_step("pid-on-0", device_id="dev-A")
    cws.note_step("pid-on-0", 3, 20)
    try:
        # 1. Scoped step_now isolates each device's concurrent progress
        s_a = cws.step_now(device_id="dev-A")
        s_b = cws.step_now(device_id="dev-B")
        assert s_a == {"step": 3, "total_steps": 20, "active": True}
        assert s_b == {"step": 14, "total_steps": 30, "active": True}
        assert cws.step_now(device_id="dev-other") == {"step": 0, "total_steps": 0, "active": False}

        # 2. Live-text controls for run-live-1 hit ONLY w1 (never w0!)
        res_lc = text_client.get_text_client().live_controls("run-live-1", {"tempo": 12})
        assert res_lc == {"ok": True}
        assert w0.live_controls_received == []
        assert w1.live_controls_received == [("run-live-1", {"tempo": 12})]

        # 3. Cancel for pid-on-1 hits ONLY w1's /interrupt (never w0!)
        asyncio.run(cws.client_for_prompt("pid-on-1").cancel_job("pid-on-1"))
        assert w0.interrupted == 0
        assert w1.interrupted == 1
        _ = generation_abort
    finally:
        cws.forget_active_run("run-live-0")
        cws.forget_active_run("run-live-1")
        cws.forget_active_prompt("pid-on-0")
        cws.forget_active_prompt("pid-on-1")
        cws.end_step("pid-on-0")
        cws.end_step("pid-on-1")


# ============================================================================
# 7. Single-Node Default Zero-Regression Contract
# ============================================================================

def test_default_single_node_config_without_executor_nodes_json_has_zero_regression(tmp_path, monkeypatch):
    import config

    monkeypatch.delenv("EXECUTOR_NODES_JSON", raising=False)
    monkeypatch.setenv("EXECUTOR_NODES_PATH", str(tmp_path / "nonexistent_executor_nodes.json"))
    monkeypatch.setattr(config, "COMFYUI_PORT", "17804")

    nodes, pinned, explicit = config.load_executor_nodes_with_meta()
    assert explicit is False
    assert pinned == "0.44.2"
    assert len(nodes) == 1
    assert nodes[0].to_public_dict() == {
        "id": "local-0",
        "url": "http://127.0.0.1:17804",
        "is_local": True,
        "vram_budget_mb": None,
        "worker_secret_env": None,
        "auth_configured": False,
    }


def test_model_availability_per_node_colocation_and_pool_free_comfyui(isolated_pool):
    from my_app.services.model_availability_service import ModelAvailabilityService
    from my_app.services import local_llm_weights
    from my_app.services.gpu_gate import free_comfyui

    spawn, configure = isolated_pool
    secret = "coloc-secret"
    # Node 0 (`sm_89`): has UNET A, CLIP X, and Qwen 3.8 27B files (but sm_89 cannot run nvfp4!)
    w0 = spawn(
        node_id="ada-node",
        secret=secret,
        compute_cap="sm_89",
        inventory={
            "checkpoints": [],
            "diffusion_models": ["split_unet_A.safetensors", "coloc_unet.safetensors"],
            "vae": ["shared_vae.safetensors"],
            "text_encoders": ["split_clip_X.safetensors", "coloc_clip.safetensors", "qwen3.8_27b_nvfp4_mtp.safetensors"],
            "llm": ["Qwen--Qwen3.8-27B-FP8"],
        },
    )
    # Node 1 (`sm_120`): has CLIP Y (missing UNET A) and NO Qwen 3.8 27B
    w1 = spawn(
        node_id="blackwell-node",
        secret=secret,
        compute_cap="sm_120",
        inventory={
            "checkpoints": [],
            "diffusion_models": [],
            "vae": ["shared_vae.safetensors"],
            "text_encoders": ["split_clip_Y.safetensors"],
            "llm": [],
        },
    )
    configure(
        [
            {"id": "ada-node", "url": w0.url, "is_local": False, "secret_env": "UCD637_TEST_WORKER_SECRET", "vram_budget_mb": None},
            {"id": "blackwell-node", "url": w1.url, "is_local": True, "secret_env": "UCD637_TEST_WORKER_SECRET", "vram_budget_mb": 44032},
        ],
        secret_val=secret,
    )

    svc = ModelAvailabilityService()
    avail = asyncio.run(svc.get_comfyui_models(force_refresh=True))

    # 1. Split weights across two nodes (UNET A on node-0, CLIP Y on node-1) -> NOT satisfied!
    assert svc._requirements_satisfied(
        "split_cfg",
        [
            {"loader_type": "unet", "model_name": "split_unet_A.safetensors"},
            {"loader_type": "clip", "model_name": "split_clip_Y.safetensors"},
        ],
        avail,
    ) is False

    # 2. Co-located weights on node-0 -> satisfied!
    assert svc._requirements_satisfied(
        "coloc_cfg",
        [
            {"loader_type": "unet", "model_name": "coloc_unet.safetensors"},
            {"loader_type": "clip", "model_name": "coloc_clip.safetensors"},
        ],
        avail,
    ) is True

    # 3. NVFP4 model present ONLY on sm_89 -> NOT satisfied for either workflow or local_llm_weights!
    assert svc._requirements_satisfied(
        "nvfp4_on_ada_only",
        [{"loader_type": "clip", "model_name": "qwen3.8_27b_nvfp4_mtp.safetensors"}],
        avail,
    ) is False
    assert local_llm_weights.is_installed("qwen3.8:27b") is False

    # 4. Pool-wide free_comfyui() unloads every healthy worker in the pool with worker auth headers!
    free_comfyui("phase-a-test", free_memory=True, wait_s=0.0)
    assert len(w0.frees_received) == 1
    assert len(w1.frees_received) == 1
    assert w0.auth_failures == 0 and w1.auth_failures == 0
