"""GPU-free tests for secured LAN classifier-only mode in gpu_service.

Covers:
1. Fail-closed non-loopback bind guard (`validate_bind_security` and `server.main`).
2. Constant-time `X-AI4ArtsEd-Worker-Token` auth middleware across all routes.
3. Classifier-only allowlist (health + `/api/llm/*` allowed; diffusers/media/kill-foreign 403).
4. `DIFFUSERS_ENABLED=false` guard keeping `/api/diffusers/available` answering `available: false`
   while blocking `/api/diffusers/load` and `/api/diffusers/generate` with 403.
5. Local Shieldstral suppression (`LLM_ENABLED=False`) on orchestrator hosts.
6. Decoupling from local DevServer `gpu_admission` lease in `CLASSIFIER_ONLY` mode.
"""

import sys
from pathlib import Path
from unittest.mock import MagicMock

import pytest

GPU_SERVICE_DIR = str(Path(__file__).resolve().parents[1])
if GPU_SERVICE_DIR not in sys.path:
    sys.path.insert(0, GPU_SERVICE_DIR)


class _StubClassifierBackend:
    def __init__(self, score: float = 0.88):
        self.score = score
        self.calls = []
        self.unloaded = []

    def classify(self, model, instruct, query, document, images=None):
        self.calls.append((model, instruct, query, document, images))
        return self.score

    def get_available_models(self):
        return ["shieldstral:3b"]

    def get_loaded_models(self):
        return [{"alias": "shieldstral:3b", "pid": 12345, "port": 17820, "state": "ready"}]

    def unload(self, model, force=False):
        self.unloaded.append((model, force))
        return True

    def is_available(self):
        return True

    def get_engine_info(self):
        return {"backend": "llama-server", "binary": "/fake/llama-server", "build": "test"}


def test_validate_bind_security_allows_loopback_without_secret():
    import config as gpu_config

    for host in ("127.0.0.1", "localhost", "::1"):
        gpu_config.validate_bind_security(host=host, secret="")


@pytest.mark.parametrize("host", ["0.0.0.0", "192.0.2.46", "10.44.0.2", "::"])
def test_validate_bind_security_refuses_non_loopback_without_secret(host):
    import config as gpu_config

    with pytest.raises(RuntimeError, match="non-loopback"):
        gpu_config.validate_bind_security(host=host, secret="")


def test_validate_bind_security_allows_non_loopback_with_secret():
    import config as gpu_config

    gpu_config.validate_bind_security(host="192.0.2.46", secret="test-lan-worker-secret")


def test_server_main_exits_fail_closed_on_non_loopback_without_secret(monkeypatch):
    import server as gpu_server

    monkeypatch.setattr(gpu_server, "HOST", "192.0.2.46")
    monkeypatch.delenv("AI4ARTSED_WORKER_SECRET", raising=False)
    monkeypatch.delenv("GPU_SERVICE_WORKER_SECRET", raising=False)

    serve_called = []
    monkeypatch.setattr(gpu_server, "serve", lambda *a, **k: serve_called.append(True))

    with pytest.raises(SystemExit) as exc:
        gpu_server.main()
    assert exc.value.code == 2
    assert not serve_called


def test_server_main_skips_diffusers_warmup_when_classifier_only_or_diffusers_disabled(monkeypatch):
    import server as gpu_server

    monkeypatch.setattr(gpu_server, "HOST", "127.0.0.1")
    monkeypatch.setattr(gpu_server, "CLASSIFIER_ONLY", True)
    monkeypatch.setattr(gpu_server, "DIFFUSERS_ENABLED", False)
    monkeypatch.setattr(gpu_server, "LLM_ENABLED", True)

    events = []
    monkeypatch.setattr(gpu_server, "create_app", lambda: object())
    monkeypatch.setattr(gpu_server, "start_llm_engine", lambda: events.append("llm"))
    monkeypatch.setattr(gpu_server, "warm_diffusers_in_background", lambda: events.append("diffusers_warm"))
    monkeypatch.setattr(gpu_server, "serve", lambda *a, **k: events.append("serve"))

    gpu_server.main()
    assert events == ["llm", "serve"]


def test_server_main_suppresses_local_llm_when_llm_disabled(monkeypatch):
    import server as gpu_server

    monkeypatch.setattr(gpu_server, "HOST", "127.0.0.1")
    monkeypatch.setattr(gpu_server, "CLASSIFIER_ONLY", False)
    monkeypatch.setattr(gpu_server, "DIFFUSERS_ENABLED", False)
    monkeypatch.setattr(gpu_server, "LLM_ENABLED", False)

    events = []
    monkeypatch.setattr(gpu_server, "create_app", lambda: object())
    monkeypatch.setattr(gpu_server, "start_llm_engine", lambda: events.append("llm"))
    monkeypatch.setattr(gpu_server, "_install_ending", lambda fn: events.append(("ending", fn)))
    monkeypatch.setattr(gpu_server, "warm_diffusers_in_background", lambda: events.append("diffusers_warm"))
    monkeypatch.setattr(gpu_server, "serve", lambda *a, **k: events.append("serve"))

    gpu_server.main()
    assert events == [("ending", None), "serve"]


def test_classifier_only_app_enforces_token_and_route_allowlist(monkeypatch):
    import app as gpu_app
    import routes.llm_routes as llm_routes

    stub = _StubClassifierBackend(score=0.91)
    monkeypatch.setattr(llm_routes, "_engine", lambda: (stub, None))

    secret = "test-classifier-token-4090"
    flask_app = gpu_app.create_app(classifier_only=True, worker_secret_getter=lambda: secret)
    client = flask_app.test_client()

    # Unauthenticated requests fail with 401 across ALL routes (no route oracle)
    for method, path in (
        ("GET", "/api/health"),
        ("GET", "/api/llm/health"),
        ("GET", "/api/llm/models"),
        ("POST", "/api/llm/classify"),
        ("POST", "/api/diffusers/generate"),
        ("POST", "/api/health/kill-foreign"),
    ):
        resp = client.open(path, method=method, json={})
        assert resp.status_code == 401, (method, path, resp.status_code)

    # Wrong token also yields 401
    bad_hdr = {"X-AI4ArtsEd-Worker-Token": "wrong-test-token"}
    assert client.get("/api/llm/health", headers=bad_hdr).status_code == 401

    good_hdr = {"X-AI4ArtsEd-Worker-Token": secret}

    # Allowed classifier + health routes succeed with valid token
    r_health = client.get("/api/llm/health", headers=good_hdr)
    assert r_health.status_code == 200
    assert r_health.get_json()["status"] == "ok"

    r_models = client.get("/api/llm/models", headers=good_hdr)
    assert r_models.status_code == 200
    assert "shieldstral:3b" in r_models.get_json()["available"]

    r_cls = client.post(
        "/api/llm/classify",
        headers=good_hdr,
        json={"model": "shieldstral:3b", "instruct": "policy", "query": "unsafe?", "document": "hello"},
    )
    assert r_cls.status_code == 200
    assert r_cls.get_json()["score"] == pytest.approx(0.91)

    r_unload = client.post("/api/llm/unload", headers=good_hdr, json={"model": "shieldstral:3b"})
    assert r_unload.status_code == 200
    assert stub.unloaded == [("shieldstral:3b", False)]

    # Media, diffusers, and kill-foreign endpoints are rejected with 403
    for method, path in (
        ("GET", "/api/diffusers/available"),
        ("POST", "/api/diffusers/load"),
        ("POST", "/api/diffusers/generate"),
        ("POST", "/api/cross_aesthetic/synth"),
        ("POST", "/api/mmaudio/generate"),
        ("POST", "/api/health/kill-foreign"),
    ):
        resp = client.open(path, method=method, headers=good_hdr, json={})
        assert resp.status_code == 403, (method, path, resp.status_code)


def test_diffusers_disabled_keeps_available_false_and_blocks_load_generate(monkeypatch):
    import app as gpu_app
    import config as gpu_config

    monkeypatch.setattr(gpu_config, "CLASSIFIER_ONLY", False)
    monkeypatch.setattr(gpu_config, "DIFFUSERS_ENABLED", False)
    monkeypatch.setattr(gpu_config, "LLM_ENABLED", True)

    flask_app = gpu_app.create_app(classifier_only=False, worker_secret_getter=lambda: "")
    client = flask_app.test_client()

    # /api/diffusers/available stays 200 {"available": False} for clean ComfyUI fallback
    r_avail = client.get("/api/diffusers/available")
    assert r_avail.status_code == 200
    assert r_avail.get_json()["available"] is False
    assert r_avail.get_json()["reason"] == "disabled"

    # Direct load/generate are refused with 403
    assert client.post("/api/diffusers/load", json={"model_id": "x"}).status_code == 403
    assert client.post("/api/diffusers/generate", json={"prompt": "x"}).status_code == 403


def test_local_llm_suppressed_refuses_classify_on_orchestrator(monkeypatch):
    import app as gpu_app
    import config as gpu_config

    monkeypatch.setattr(gpu_config, "CLASSIFIER_ONLY", False)
    monkeypatch.setattr(gpu_config, "LLM_ENABLED", False)

    flask_app = gpu_app.create_app(classifier_only=False, worker_secret_getter=lambda: "")
    client = flask_app.test_client()

    resp = client.post(
        "/api/llm/classify",
        json={"model": "shieldstral:3b", "instruct": "p", "query": "q", "document": "d"},
    )
    assert resp.status_code == 403
    assert "disabled" in resp.get_json()["error"].lower()


def test_classifier_only_skips_gpu_admission_upstream_lease(monkeypatch, tmp_path):
    import config as gpu_config
    import services.llm_child_backend as lcb

    model_file = tmp_path / "model.gguf"
    model_file.write_bytes(b"gguf")

    monkeypatch.setattr(gpu_config, "CLASSIFIER_ONLY", True)
    monkeypatch.setitem(
        lcb.MODEL_CONFIGS,
        "test-classifier:1b",
        {
            "model_path": str(model_file),
            "n_ctx": 4096,
            "estimated_vram_mb": 4096,
            "classifier": True,
        },
    )

    fake_sup = MagicMock()
    fake_sup.get.return_value = None
    fake_sup.binary = "/fake/llama-server"

    backend = lcb.LLMBackend(supervisor=fake_sup, coordinator=MagicMock(), register=False)
    monkeypatch.setattr(backend, "is_available", lambda: True)
    monkeypatch.setattr(lcb, "resolve_window", lambda alias: None)

    gated_calls = []
    monkeypatch.setattr(
        backend,
        "_load_gated",
        lambda alias, cfg, needs_vision, est: gated_calls.append((alias, needs_vision, est)),
    )

    admission_called = []
    import services.gpu_admission as ga
    monkeypatch.setattr(ga, "get_gpu_admission", lambda: admission_called.append(True))

    backend._load("test-classifier:1b")
    assert len(gated_calls) == 1
    assert not admission_called, "CLASSIFIER_ONLY must not couple to local gpu_admission"
