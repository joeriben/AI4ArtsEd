"""The safety classifier's fixed window: spawned with -c and read back (issue #178, A7/B10)."""
import os
import socket
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from services.llm_backend import MODEL_CONFIGS  # noqa: E402
from services.llm_child import ChildStartupError, ChildSupervisor, build_argv  # noqa: E402

FAKE_SERVER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fake_llama_server.py")
FIXED = {"model_path": "/nonexistent/fixed.gguf", "n_ctx": 16384, "fixed_window": True}


def test_the_classifier_alone_is_spawned_with_its_window():
    assert [a for a, c in MODEL_CONFIGS.items() if c.get("fixed_window")] == ["shieldstral:3b"]
    assert MODEL_CONFIGS["shieldstral:3b"]["n_ctx"] == 16384
    argv = build_argv(FIXED, 1, "fixed:1b", "llama-server", 60)
    assert argv[argv.index("-c") + 1] == "16384" and "--fit" in argv
    assert "-c" not in build_argv({**FIXED, "fixed_window": False}, 1, "x", "llama-server", 60)


@pytest.mark.parametrize("reported", [None, 4096])
def test_a_child_with_a_shorter_window_is_refused(tmp_path, monkeypatch, reported):
    if reported:
        monkeypatch.setenv("FAKE_LLAMA_N_CTX", str(reported))
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]
    supervisor = ChildSupervisor(binary=FAKE_SERVER, port_base=port, port_count=8,
                                 socket_timeout_s=60, stall_s=5.0, load_ceiling_s=30.0,
                                 state_dir=str(tmp_path), run_orphan_scan=False,
                                 start_reaper=False)
    try:
        if reported is None:
            assert supervisor.start("fixed:1b", FIXED, needs_vision=False).is_alive()
        else:
            with pytest.raises(ChildStartupError, match="-c 16384, and its /slots reports 4096"):
                supervisor.start("fixed:1b", FIXED, needs_vision=False)
    finally:
        supervisor.terminate_all("test")
