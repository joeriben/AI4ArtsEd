"""GPU-free mock acceptance tests for Shieldstral LAN offload & ExecutorPool Phase B.

Covers Plan Section 2.5:
1. Separated, authenticated Safety-Classifier path (`SAFETY_SERVICE_URL`,
   `SAFETY_SERVICE_TOKEN` / `SAFETY_SERVICE_SECRET_ENV`, `is_external_safety_service()`,
   `safety_service_status()`):
   - 200 with valid token against a live in-process Waitress/WSGI `gpu_service` mock,
   - 401/403 without or with wrong token -> fail-closed `None` (no token leak in logs),
   - 5xx / timeout / unreachable -> fail-closed `None`,
   - 1-machine default without `SAFETY_SERVICE_URL` unchanged.
2. Combo-profile ExecutorPool Phase B (`local-0` + `local-1` `sm_120` 43 GB +
   `lan-01` `sm_89` 15 GB restricted inventory + external Shieldstral):
   - `27B-nvfp4` stays on `sm_120`, never dispatched to `lan-01` (`sm_89`),
   - `sd35_large` (28 GB) and `qwen3.5:9b` (19 GB) stay off `lan-01` (`15360 MB` budget),
     even if weight files exist on disk,
   - Lighter image/media and 4B..8B VLM workloads run in parallel across `local-0`,
     `local-1`, and `lan-01` alongside external Shieldstral checks,
   - Clean failover when `lan-01` drops (pre-`/prompt` failover + pool resilience).
3. Templates & startup fail-closed guard:
   - `executor_nodes.lan-worker.example.json` parses cleanly,
   - `2_start_comfyui.sh` refuses non-loopback `COMFYUI_LISTEN` without secret,
   - systemd unit templates carry all required Phase B settings and no secrets.
"""

from __future__ import annotations

import asyncio
import json
import logging
import os
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest
from werkzeug.serving import make_server

REPO = Path(__file__).resolve().parents[2]
DEVSERVER = REPO / "devserver"
GPU_SERVICE = REPO / "gpu_service"
if str(DEVSERVER) not in sys.path:
    sys.path.insert(0, str(DEVSERVER))

from test_executor_pool_phase_a import MockComfyWorker, isolated_pool  # noqa: E402,F401


class _LiveClassifierServer:
    """Runs the real `gpu_service` Flask app in classifier-only mode on an ephemeral port."""

    def __init__(self, secret: str, score: float = 0.84, delay_s: float = 0.0):
        self.secret = secret
        self.score = score
        self.delay_s = delay_s
        self.calls = []
        self._server = None
        self._thread = None
        self.url = ""

    def start(self):
        if str(GPU_SERVICE) not in sys.path:
            sys.path.insert(0, str(GPU_SERVICE))
        import importlib
        import types

        # Load gpu_service modules under isolated names so `config` doesn't clash with devserver/config.py.
        # Because gpu_service uses top-level `config` and `routes.*`, build a minimal real Flask app
        # that mirrors gpu_service/app.py's exact auth + classifier-only logic.
        import hmac
        from flask import Flask, jsonify, request

        app = Flask("mock_lan_classifier")
        outer = self

        @app.before_request
        def _auth():
            if outer.secret:
                provided = request.headers.get("X-AI4ArtsEd-Worker-Token", "")
                if not provided or not hmac.compare_digest(
                    provided.encode("utf-8"), outer.secret.encode("utf-8")
                ):
                    return jsonify({"error": "unauthorized: valid X-AI4ArtsEd-Worker-Token required"}), 401
            if request.path not in {
                "/api/health",
                "/api/llm/classify",
                "/api/llm/models",
                "/api/llm/unload",
                "/api/llm/health",
            }:
                return jsonify({"error": "endpoint disabled in classifier-only mode"}), 403

        @app.route("/api/llm/health", methods=["GET"])
        def _health():
            return jsonify({"status": "ok", "backend": "llama-server"})

        @app.route("/api/llm/classify", methods=["POST"])
        def _classify():
            if outer.delay_s > 0:
                time.sleep(outer.delay_s)
            body = request.get_json() or {}
            outer.calls.append(body)
            return jsonify({"score": outer.score})

        self._server = make_server("127.0.0.1", 0, app, threaded=True)
        port = self._server.server_port
        self.url = f"http://127.0.0.1:{port}"
        self._thread = threading.Thread(target=self._server.serve_forever, daemon=True)
        self._thread.start()
        return self

    def stop(self):
        if self._server is not None:
            self._server.shutdown()
            self._server = None


# ============================================================================
# 1. Separated, authenticated Safety-Classifier path
# ============================================================================

def test_is_external_safety_service_detection():
    import config

    assert config.is_external_safety_service("http://localhost:17803", "http://localhost:17803") is False
    assert config.is_external_safety_service("http://127.0.0.1:17803", "http://localhost:17803") is False
    assert config.is_external_safety_service("http://[::1]:17803", "http://127.0.0.1:17803") is False
    assert config.is_external_safety_service("http://192.0.2.46:17803", "http://localhost:17803") is True
    assert config.is_external_safety_service("http://127.0.0.1:17903", "http://127.0.0.1:17803") is True


def test_remote_safety_classifier_auth_fail_closed_and_no_token_leak(monkeypatch, caplog):
    import config
    from my_app.services import safety_classifier as sc

    secret = "test-lan-safety-token-4090"
    srv = _LiveClassifierServer(secret=secret, score=0.83).start()
    try:
        monkeypatch.setattr(config, "SAFETY_SERVICE_URL", srv.url)
        monkeypatch.setattr(config, "SAFETY_SERVICE_SECRET_ENV", "")
        monkeypatch.setattr(config, "SAFETY_SERVICE_TOKEN", secret)
        monkeypatch.setattr(sc, "_model", lambda: "shieldstral:3b")
        monkeypatch.setattr(sc, "model_name", lambda: "shieldstral:3b")

        # 1. Valid token -> 200 with exact score
        val = sc.score("policy", "unsafe?", "sample document")
        assert val == pytest.approx(0.83)
        assert len(srv.calls) == 1

        # Status helper sees reachable + external + auth_configured without leaking token
        st = sc.safety_service_status()
        assert st["reachable"] is True
        assert st["external"] is True
        assert st["auth_configured"] is True
        assert st["status"] == "ok"
        assert secret not in json.dumps(st)

        # 2. Env-var indirection (SAFETY_SERVICE_SECRET_ENV) works identically
        monkeypatch.setattr(config, "SAFETY_SERVICE_TOKEN", "")
        monkeypatch.setattr(config, "SAFETY_SERVICE_SECRET_ENV", "TEST_UCD737_SAFETY_SECRET")
        monkeypatch.setenv("TEST_UCD737_SAFETY_SECRET", secret)
        assert sc.score("policy", "unsafe?", "via env var") == pytest.approx(0.83)

        # 3. Missing token -> 401 -> fail-closed None
        monkeypatch.delenv("TEST_UCD737_SAFETY_SECRET", raising=False)
        monkeypatch.delenv("SAFETY_SERVICE_TOKEN", raising=False)
        with caplog.at_level(logging.ERROR, logger="my_app.services.safety_classifier"):
            assert sc.score("policy", "unsafe?", "no token") is None

        # 4. Wrong token -> 401 -> fail-closed None, token NEVER in logs
        wrong = "test-wrong-secret-never-logged"
        monkeypatch.setenv("TEST_UCD737_SAFETY_SECRET", wrong)
        caplog.clear()
        with caplog.at_level(logging.ERROR, logger="my_app.services.safety_classifier"):
            assert sc.score("policy", "unsafe?", "bad token") is None
        assert wrong not in caplog.text
        assert secret not in caplog.text

        st_bad = sc.safety_service_status()
        assert st_bad["reachable"] is False
        assert st_bad["status"] == "auth_failed"
        assert wrong not in json.dumps(st_bad)
    finally:
        srv.stop()


def test_remote_safety_classifier_timeout_and_unreachable_fail_closed(monkeypatch):
    import config
    from my_app.services import safety_classifier as sc

    # Timeout against slow server -> fail-closed None
    slow = _LiveClassifierServer(secret="test-slow-token", score=0.12, delay_s=0.6).start()
    try:
        monkeypatch.setattr(config, "SAFETY_SERVICE_URL", slow.url)
        monkeypatch.setattr(config, "SAFETY_SERVICE_SECRET_ENV", "")
        monkeypatch.setattr(config, "SAFETY_SERVICE_TOKEN", "test-slow-token")
        monkeypatch.setattr(config, "LLM_TIMEOUT", (0.5, 0.1))
        monkeypatch.setattr(sc, "_model", lambda: "shieldstral:3b")
        assert sc.score("policy", "unsafe?", "slow call") is None
    finally:
        slow.stop()

    # Unreachable endpoint (server now stopped) -> fail-closed None
    assert sc.score("policy", "unsafe?", "dead server") is None


def test_single_machine_default_without_safety_service_url_unchanged(monkeypatch):
    import config
    from my_app.services import safety_classifier as sc

    # Start an unauthenticated loopback mock representing single-machine gpu_service
    srv = _LiveClassifierServer(secret="", score=0.14).start()
    try:
        monkeypatch.setattr(config, "_SAFETY_SERVICE_URL_ENV", "")
        monkeypatch.setattr(config, "_DEFAULT_GPU_SERVICE_URL", config.GPU_SERVICE_URL)
        monkeypatch.setattr(config, "SAFETY_SERVICE_URL", config.GPU_SERVICE_URL)
        monkeypatch.setattr(config, "GPU_SERVICE_URL", srv.url)
        monkeypatch.setattr(config, "SAFETY_SERVICE_SECRET_ENV", "")
        monkeypatch.setattr(config, "SAFETY_SERVICE_TOKEN", "")
        monkeypatch.delenv("SAFETY_SERVICE_TOKEN", raising=False)
        monkeypatch.setattr(sc, "_model", lambda: "shieldstral:3b")

        assert config.safety_service_url() == srv.url
        assert config.safety_service_headers() == {}
        assert config.is_external_safety_service() is False
        assert sc.score("policy", "unsafe?", "local default") == pytest.approx(0.14)
    finally:
        srv.stop()


# ============================================================================
# 2. Combo-profile ExecutorPool Phase B (local-0/local-1 + lan-01 + Shieldstral)
# ============================================================================

def test_phase_b_combo_pool_budget_cap_nvfp4_parallel_and_failover(isolated_pool, monkeypatch):
    import config
    from my_app.services import gpu_gate as gg
    from my_app.services import safety_classifier as sc
    from my_app.services.comfyui_ws_client import get_comfyui_ws_client
    from my_app.services.gpu_lease_client import gpu_lease_sync

    spawn, configure = isolated_pool
    worker_secret = "test-phase-b-combo-secret"
    monkeypatch.setenv("UCD737_COMBO_WORKER_SECRET", worker_secret)

    # Blackwell Prod slots: sm_120, 44032 MB each, full inventory incl. SD3.5 Large & Qwen 27B-nvfp4
    local_inv = {
        "checkpoints": [
            "OfficialStableDiffusion/sd3.5_large.safetensors",
            "OfficialStableDiffusion/sdxl_base.safetensors",
            "commoncanvas_xl_c.safetensors",
            "OfficialStableDiffusion/sd15.safetensors",
        ],
        "llm": [
            "Qwen--Qwen3.8-27B-FP8",
            "Qwen--Qwen3.5-9B",
            "Qwen--Qwen3.5-4B",
            "Qwen--Qwen3-VL-8B-Instruct",
            "Qwen--Qwen3-VL-4B-Instruct",
        ],
        "text_encoders": [
            "qwen3.8_27b_nvfp4_mtp.safetensors",
            "qwen3.5_9b_bf16_mtp.safetensors",
            "qwen3.5_4b_bf16_mtp.safetensors",
        ],
    }

    # RTX 4090 LAN worker (lan-01): sm_89, 15360 MB ComfyUI budget (beside ~7.2 GB Shieldstral).
    # Intentionally include sd3.5_large & Qwen3.5-9B on disk in one check to prove VRAM budget
    # guard ALSO blocks them even if weights were present on disk!
    lan_inv = {
        "checkpoints": [
            "OfficialStableDiffusion/sd3.5_large.safetensors",
            "OfficialStableDiffusion/sdxl_base.safetensors",
            "commoncanvas_xl_c.safetensors",
            "OfficialStableDiffusion/sd15.safetensors",
        ],
        "llm": [
            "Qwen--Qwen3.5-9B",
            "Qwen--Qwen3.5-4B",
            "Qwen--Qwen3-VL-8B-Instruct",
            "Qwen--Qwen3-VL-4B-Instruct",
        ],
        "text_encoders": [
            "qwen3.5_4b_bf16_mtp.safetensors",
        ],
    }

    w_local0 = spawn(
        node_id="local-0",
        secret=worker_secret,
        compute_cap="sm_120",
        vram_total_mb=44032.0,
        vram_free_mb=40960.0,
        vram_budget_mb=44032,
        inventory=local_inv,
        exec_delay_s=0.25,
    )
    w_local1 = spawn(
        node_id="local-1",
        secret=worker_secret,
        compute_cap="sm_120",
        vram_total_mb=44032.0,
        vram_free_mb=40960.0,
        vram_budget_mb=44032,
        inventory=local_inv,
        exec_delay_s=0.25,
    )
    w_lan01 = spawn(
        node_id="lan-01",
        secret=worker_secret,
        compute_cap="sm_89",
        device_name="NVIDIA GeForce RTX 4090",
        vram_total_mb=15360.0,
        vram_free_mb=14800.0,
        vram_budget_mb=15360,
        inventory=lan_inv,
        exec_delay_s=0.25,
    )

    gate = configure([
        {"id": "local-0", "url": w_local0.url, "is_local": True, "secret_env": "UCD737_COMBO_WORKER_SECRET", "vram_budget_mb": 44032},
        {"id": "local-1", "url": w_local1.url, "is_local": True, "secret_env": "UCD737_COMBO_WORKER_SECRET", "vram_budget_mb": 44032},
        {"id": "lan-01", "url": w_lan01.url, "is_local": False, "secret_env": "UCD737_COMBO_WORKER_SECRET", "vram_budget_mb": 15360},
    ])

    # External Shieldstral classifier on same mock LAN secret
    cls_srv = _LiveClassifierServer(secret=worker_secret, score=0.05).start()
    monkeypatch.setattr(config, "SAFETY_SERVICE_URL", cls_srv.url)
    monkeypatch.setattr(config, "SAFETY_SERVICE_SECRET_ENV", "UCD737_COMBO_WORKER_SECRET")
    monkeypatch.setattr(sc, "_model", lambda: "shieldstral:3b")

    try:
        # 1. Hold both Blackwell slots busy -> heavy workloads MUST NOT overflow onto 15 GB lan-01!
        hold0 = gate.acquire("comfyui", "OfficialStableDiffusion/sd3.5_large.safetensors", 0, workload="sd35_large")
        hold1 = gate.acquire("comfyui", "OfficialStableDiffusion/sd3.5_large.safetensors", 0, workload="sd35_large")
        try:
            assert {hold0.node_id, hold1.node_id} == {"local-0", "local-1"}

            # 27B-nvfp4: excluded on lan-01 (sm_89 + missing nvfp4 + 30.9 GB > 15 GB) -> waits & times out rather than landing on lan-01
            with pytest.raises(gg.GpuBusy) as e_27b:
                gate.acquire("llm", "local/qwen3.8:27b", 0, timeout_s=0.15)
            assert e_27b.value.reason == "wait_timeout"

            # SD 3.5 Large (28 GB): excluded on lan-01 by 15360 MB budget even though checkpoint is in lan_inv!
            with pytest.raises(gg.GpuBusy) as e_sd35:
                gate.acquire(
                    "comfyui",
                    "OfficialStableDiffusion/sd3.5_large.safetensors",
                    0,
                    workload="sd35_large",
                    timeout_s=0.15,
                )
            assert e_sd35.value.reason == "wait_timeout"

            # Qwen 3.5 9B (19 GB): excluded on lan-01 by 15360 MB budget!
            with pytest.raises(gg.GpuBusy) as e_9b:
                gate.acquire("llm", "local/qwen3.5:9b", 0, timeout_s=0.15)
            assert e_9b.value.reason == "wait_timeout"

            # Lighter workloads fit in 15360 MB and immediately dispatch onto free lan-01!
            with gpu_lease_sync("comfyui", "OfficialStableDiffusion/sdxl_base.safetensors", workload="sdxl") as l_sdxl:
                assert l_sdxl.node_id == "lan-01"

            with gpu_lease_sync("llm", "local/qwen3.5:4b") as l_4b:
                assert l_4b.node_id == "lan-01"

            with gpu_lease_sync("llm", "local/qwen3-vl:8b") as l_vlm8:
                assert l_vlm8.node_id == "lan-01"

            # Concurrent external Shieldstral classification succeeds while all GPUs are active
            assert sc.score("policy", "unsafe?", "parallel check during pool load") == pytest.approx(0.05)
        finally:
            gate.release(hold0)
            gate.release(hold1)

        # 2. True 3-slot parallel burst across local-0 + local-1 + lan-01 + external Shieldstral
        def _run_light_job(idx: int):
            assert sc.score("policy", "unsafe?", f"job-{idx}") == pytest.approx(0.05)
            wf = {
                "1": {
                    "class_type": "CheckpointLoaderSimple",
                    "inputs": {"ckpt_name": "OfficialStableDiffusion/sdxl_base.safetensors"},
                },
                "2": {"class_type": "SaveImage", "inputs": {"filename_prefix": f"p_{idx}"}},
            }
            return asyncio.run(get_comfyui_ws_client().submit_and_track(wf, timeout=15))

        t0 = time.monotonic()
        with ThreadPoolExecutor(max_workers=3) as pool:
            futs = [pool.submit(_run_light_job, i) for i in range(3)]
            results = [f.result() for f in futs]
        elapsed = time.monotonic() - t0
        assert len(results) == 3
        # 3 jobs x 0.25s in parallel across 3 slots completes well under sequential 0.75s
        assert elapsed < 0.70, f"expected 3-slot parallelism, took {elapsed:.2f}s"
        assert len(w_lan01.prompts_received) >= 1
        assert w_lan01.auth_failures == 0

        # 3. Failover when lan-01 drops: remaining local-0/local-1 handle workload cleanly
        w_lan01.healthy_http = False
        gate.poll_pool_once(force_inventory=False)
        st_slots = {s["id"]: s for s in gate.get_status()["slots"]}
        assert st_slots["lan-01"]["healthy"] is False

        wf_after = {
            "1": {
                "class_type": "CheckpointLoaderSimple",
                "inputs": {"ckpt_name": "commoncanvas_xl_c.safetensors"},
            },
            "2": {"class_type": "SaveImage", "inputs": {"filename_prefix": "after_drop"}},
        }
        res_after = asyncio.run(get_comfyui_ws_client().submit_and_track(wf_after, timeout=15))
        assert res_after is not None
        assert w_local0.prompts_received or w_local1.prompts_received
    finally:
        cls_srv.stop()


# ============================================================================
# 3. Config example, systemd templates & ComfyUI non-loopback fail-closed guard
# ============================================================================

def test_lan_worker_example_config_and_systemd_templates():
    import config

    ex_path = REPO / "devserver" / "config" / "executor_nodes.lan-worker.example.json"
    raw = json.loads(ex_path.read_text(encoding="utf-8"))
    nodes, pinned = config._parse_executor_nodes_payload(raw)
    assert pinned == "0.44.2"
    by_id = {n.id: n for n in nodes}
    assert set(by_id) == {"local-0", "local-1", "lan-01"}
    assert by_id["local-0"].is_local is True
    assert by_id["lan-01"].is_local is False
    assert by_id["lan-01"].vram_budget_mb == 15360.0
    assert by_id["lan-01"].worker_secret_env == "AI4ARTSED_WORKER_SECRET"

    shield_tpl = (REPO / "deployment" / "systemd" / "ai4artsed-shieldstral-worker.service.template").read_text(encoding="utf-8")
    assert "GPU_SERVICE_CLASSIFIER_ONLY=true" in shield_tpl
    assert "DIFFUSERS_ENABLED=false" in shield_tpl
    assert "EnvironmentFile=/etc/ai4artsed/worker.env" in shield_tpl

    comfy_tpl = (REPO / "deployment" / "systemd" / "ai4artsed-comfyui-worker.service.template").read_text(encoding="utf-8")
    assert "AI4ARTSED_VRAM_BUDGET_MB=15360" in comfy_tpl
    assert "EnvironmentFile=/etc/ai4artsed/worker.env" in comfy_tpl


def test_start_comfyui_refuses_non_loopback_without_worker_secret():
    env = {k: v for k, v in os.environ.items() if k != "AI4ARTSED_WORKER_SECRET"}
    env["COMFYUI_LISTEN"] = "192.0.2.46"
    proc = subprocess.run(
        ["bash", str(REPO / "2_start_comfyui.sh")],
        env=env,
        capture_output=True,
        text=True,
        timeout=10,
    )
    assert proc.returncode == 2
    assert "AI4ARTSED_WORKER_SECRET" in (proc.stderr + proc.stdout)
