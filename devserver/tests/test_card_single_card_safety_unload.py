"""Single-card <= 40 GiB on-demand safety classifier unload in `_card.room_for` (UCD-765).

GPU-free verification of single-card safety unload policy (`unload_32gb_on_demand`):
- Cards <= 40 GiB (RTX 5090 32 GB) with local loopback safety service politely
  POST `/api/llm/unload` (`force: false`) when ComfyUI eviction alone cannot fit
  a workload, then re-measure VRAM.
- Multi-user cards > 40 GiB (ai4artsed03 96 GB) NEVER unload the safety classifier
  (`c518a633` preserved).
- External `SAFETY_SERVICE_URL` (ai4artsed01) NEVER triggers a local unload.
- HTTP 409 (active safety check in progress) is respected cleanly.
- Outside a live ComfyUI `PromptServer.instance`, no HTTP call is ever made.
"""
import io
import json
import sys
import types
import urllib.error
import urllib.request
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_local_llm_finite import llm  # noqa: F401


class _FakeResp:
    def __init__(self, body: dict, status: int = 200):
        self.status = status
        self._data = json.dumps(body).encode("utf-8")

    def read(self):
        return self._data

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


def _setup_card(llm, monkeypatch, *, total_gib: int, free_before_gib: float,
                free_after_gib: float, live_server: bool = True,
                safety_url: str = "", response=None):
    _, torch = llm
    card = sys.modules["ai4artsed_comfyui._card"]
    mm = sys.modules["comfy.model_management"]

    state = {"unloaded": False, "requests": []}

    def current_free():
        gib = free_after_gib if state["unloaded"] else free_before_gib
        return int(gib * (2 ** 30))

    monkeypatch.setattr(mm, "get_torch_device", lambda: torch.device("cuda"))
    monkeypatch.setattr(mm, "get_free_memory", lambda dev: current_free())
    monkeypatch.setattr(mm, "get_total_memory", lambda dev: total_gib * (2 ** 30), raising=False)
    monkeypatch.setattr(mm, "current_loaded_models", [])
    monkeypatch.setattr(torch.cuda, "is_available", lambda: True)
    monkeypatch.setattr(torch.cuda, "mem_get_info", lambda dev: (current_free(), total_gib * (2 ** 30)))

    if live_server:
        fake_server = types.SimpleNamespace(PromptServer=types.SimpleNamespace(instance=object()))
        monkeypatch.setitem(sys.modules, "server", fake_server)
    else:
        monkeypatch.delitem(sys.modules, "server", raising=False)

    monkeypatch.setenv("GPU_SERVICE_URL", "http://127.0.0.1:17803")
    if safety_url:
        monkeypatch.setenv("SAFETY_SERVICE_URL", safety_url)
    else:
        monkeypatch.delenv("SAFETY_SERVICE_URL", raising=False)
    monkeypatch.delenv("AI4ARTSED_SINGLE_CARD_SAFETY_UNLOAD", raising=False)

    def fake_urlopen(req, timeout=5.0):
        payload = json.loads(req.data.decode("utf-8"))
        state["requests"].append((req.full_url, payload, dict(req.header_items())))
        if callable(response):
            return response(state)
        state["unloaded"] = True
        return _FakeResp({"success": True, "model": "shieldstral:3b", "force": False})

    monkeypatch.setattr(urllib.request, "urlopen", fake_urlopen)
    return card, state


def test_32gb_card_unloads_idle_shieldstral_and_admits_job(llm, monkeypatch):
    card, state = _setup_card(llm, monkeypatch, total_gib=32, free_before_gib=23.1, free_after_gib=30.0)
    card.room_for(14 * 2**30, 8 * 2**30, "heartmula-3b/3B")
    assert len(state["requests"]) == 1
    url, payload, _ = state["requests"][0]
    assert url == "http://127.0.0.1:17803/api/llm/unload"
    assert payload == {"model": "shieldstral:3b", "force": False}


def test_96gb_card_preserves_c518a633_and_never_unloads(llm, monkeypatch):
    card, state = _setup_card(llm, monkeypatch, total_gib=96, free_before_gib=20.0, free_after_gib=27.0)
    with pytest.raises(RuntimeError, match="out of memory on the card"):
        card.room_for(14 * 2**30, 8 * 2**30, "heartmula-3b/3B")
    assert state["requests"] == []


def test_external_safety_service_never_triggers_local_unload(llm, monkeypatch):
    card, state = _setup_card(
        llm, monkeypatch, total_gib=32, free_before_gib=20.0, free_after_gib=27.0,
        safety_url="http://192.168.178.46:17803",
    )
    with pytest.raises(RuntimeError, match="out of memory on the card"):
        card.room_for(14 * 2**30, 8 * 2**30, "heartmula-3b/3B")
    assert state["requests"] == []


def test_active_safety_check_409_is_respected(llm, monkeypatch):
    def busy_409(_state):
        raise urllib.error.HTTPError(
            "http://127.0.0.1:17803/api/llm/unload", 409, "Conflict", {}, io.BytesIO(b"busy")
        )

    card, state = _setup_card(
        llm, monkeypatch, total_gib=32, free_before_gib=20.0, free_after_gib=27.0,
        response=busy_409,
    )
    with pytest.raises(RuntimeError, match="out of memory on the card"):
        card.room_for(14 * 2**30, 8 * 2**30, "heartmula-3b/3B")
    assert len(state["requests"]) == 1
    assert state["requests"][0][1]["force"] is False


def test_unit_test_without_live_prompt_server_makes_no_http_call(llm, monkeypatch):
    card, state = _setup_card(
        llm, monkeypatch, total_gib=32, free_before_gib=20.0, free_after_gib=27.0,
        live_server=False,
    )
    with pytest.raises(RuntimeError, match="out of memory on the card"):
        card.room_for(14 * 2**30, 8 * 2**30, "heartmula-3b/3B")
    assert state["requests"] == []


def test_unload_success_false_payload_is_rejected(llm, monkeypatch):
    def refused_payload(_state):
        return _FakeResp({"success": False, "model": "shieldstral:3b", "force": False})

    card, state = _setup_card(
        llm, monkeypatch, total_gib=32, free_before_gib=20.0, free_after_gib=27.0,
        response=refused_payload,
    )
    with pytest.raises(RuntimeError, match="out of memory on the card"):
        card.room_for(14 * 2**30, 8 * 2**30, "heartmula-3b/3B")
    assert len(state["requests"]) == 1
