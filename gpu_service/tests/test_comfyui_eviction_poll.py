"""GPU-free unit tests for VRAMCoordinator._try_comfyui_eviction NVML polling (UCD-765 B2/B8)."""
import os
import sys
import types
import urllib.request

GPU_SERVICE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if GPU_SERVICE_DIR not in sys.path:
    sys.path.insert(0, GPU_SERVICE_DIR)

from services.vram_coordinator import VRAMCoordinator  # noqa: E402


class _FakeResp:
    status = 200

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


class _FakeSocket:
    def settimeout(self, _t):
        pass

    def connect_ex(self, _addr):
        return 0

    def close(self):
        pass


def test_eviction_waits_for_target_free_mb_instead_of_breaking_at_100mb(monkeypatch):
    coord = VRAMCoordinator.__new__(VRAMCoordinator)
    coord._last_comfyui_attempt = 0.0
    coord._last_comfyui_freed_mb = 0.0
    coord._last_comfyui_note = ""

    fake_admission = types.SimpleNamespace(
        get_status=lambda: {"active": {"kind": "llm-load", "plant_wide_lease": True}},
        forget_resident=lambda _reason: None,
    )
    import services.gpu_admission as ga
    monkeypatch.setattr(ga, "get_gpu_admission", lambda: fake_admission)

    import socket
    monkeypatch.setattr(socket, "socket", lambda *a, **kw: _FakeSocket())
    monkeypatch.setattr(urllib.request, "urlopen", lambda req, timeout=2: _FakeResp())
    import services.vram_coordinator as vc
    monkeypatch.setattr(vc.time, "sleep", lambda _s: None)

    # Initial reading 2000 MB -> first poll +200 MB (old code broke here!) ->
    # second poll +5000 MB -> third poll +18000 MB (meets target 9500 MB).
    readings = iter([2000.0, 2200.0, 7000.0, 20000.0, 20000.0])
    monkeypatch.setattr(coord, "get_free_vram_mb", lambda use_cache=False: next(readings))

    asked, freed = coord._try_comfyui_eviction(target_free_mb=9500.0)
    assert asked is True
    assert freed == 18000.0
