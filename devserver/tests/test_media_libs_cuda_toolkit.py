"""install_comfyui_media_libs.sh: constraints, torch check, CUDA toolkit (#178, B7/B15)."""
import os
import subprocess
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
SCRIPT = REPO / "install_comfyui_media_libs.sh"
CONSTRAINTS = REPO / "comfyui_nodes" / "ai4artsed_comfyui" / "constraints.txt"


def _run(tmp_path, torch="2.15.0", toolkit=True, **env):
    """The script against a stand-in venv python that logs its calls and reports `torch`."""
    py = tmp_path / "venv" / "bin" / "python"
    py.parent.mkdir(parents=True)
    py.write_text(f'#!/bin/bash\necho "$*" >> "{tmp_path}/calls"\n'
                  f'case "$*" in *importlib.metadata*) echo {torch};; esac\n')
    nvcc = tmp_path / "toolkit" / "bin" / "nvcc"
    nvcc.parent.mkdir(parents=True)
    nvcc.write_text("#!/bin/sh\n")
    for f in [py] + [nvcc] * toolkit:
        f.chmod(0o755)
    run = subprocess.run(["bash", str(SCRIPT)], capture_output=True, text=True, env={
        **os.environ, "COMFYUI_PATH": str(tmp_path), "CUDA_HOME": str(nvcc.parents[1]), **env})
    return run, (tmp_path / "calls").read_text()


def test_pip_installs_under_the_constraints_unless_no_constraints(tmp_path):
    run, calls = _run(tmp_path / "a")
    assert run.returncode == 0 and f"pip install -c {CONSTRAINTS} -r" in calls
    run, calls = _run(tmp_path / "b", torch="2.12.0", NO_CONSTRAINTS="1")
    assert run.returncode == 0 and "pip install -r" in calls and "-c " + str(CONSTRAINTS) not in calls


@pytest.mark.parametrize("kw, says", [({"torch": "2.12.0"}, "torch 2.12.0"), pytest.param(
    {"toolkit": False}, "SKIP_RASTERIZER=1", marks=pytest.mark.skipif(
        os.access("/usr/local/cuda/bin/nvcc", os.X_OK), reason="/usr/local/cuda holds an nvcc"))])
def test_another_torch_or_no_nvcc_stops_the_script_before_pip(tmp_path, kw, says):
    run, calls = _run(tmp_path, **kw)
    assert run.returncode == 1 and says in run.stdout and "pip" not in calls


def test_skip_rasterizer_needs_no_toolkit_and_leaves_the_import_check_without_it(tmp_path):
    run, _ = _run(tmp_path, toolkit=False, SKIP_RASTERIZER="1")
    assert run.returncode == 0 and "skipped (SKIP_RASTERIZER=1)" in run.stdout
    assert 'if os.environ.get("SKIP_RASTERIZER") == "1":\n    names.remove("custom_rasterizer")' \
        in SCRIPT.read_text(encoding="utf-8")
