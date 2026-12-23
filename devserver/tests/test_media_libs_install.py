"""install_comfyui_media_libs.sh: constraints and torch check (#178, B7/B15)."""
import os
import subprocess
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
SCRIPT = REPO / "install_comfyui_media_libs.sh"
CONSTRAINTS = REPO / "comfyui_nodes" / "ai4artsed_comfyui" / "constraints.txt"


def _run(tmp_path, torch="2.15.0", **env):
    """The script against a stand-in venv python that logs its calls and reports `torch`."""
    py = tmp_path / "venv" / "bin" / "python"
    py.parent.mkdir(parents=True)
    py.write_text(f'#!/bin/bash\necho "$*" >> "{tmp_path}/calls"\n'
                  f'case "$*" in *importlib.metadata*) echo {torch};; esac\n')
    py.chmod(0o755)
    run = subprocess.run(["bash", str(SCRIPT)], capture_output=True, text=True, env={
        **os.environ, "COMFYUI_PATH": str(tmp_path), **env})
    return run, (tmp_path / "calls").read_text()


def test_pip_installs_under_the_constraints_unless_no_constraints(tmp_path):
    run, calls = _run(tmp_path / "a")
    assert run.returncode == 0 and f"pip install -c {CONSTRAINTS} -r" in calls
    run, calls = _run(tmp_path / "b", torch="2.12.0", NO_CONSTRAINTS="1")
    assert run.returncode == 0 and "pip install -r" in calls and "-c " + str(CONSTRAINTS) not in calls


def test_another_torch_stops_the_script_before_pip(tmp_path):
    run, calls = _run(tmp_path, torch="2.12.0")
    assert run.returncode == 1 and "torch 2.12.0" in run.stdout and "pip" not in calls
