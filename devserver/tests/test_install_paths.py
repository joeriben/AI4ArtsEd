"""An installation keeps everything it downloads, builds and records below its
own folder, in folders .gitignore keeps out of the repository.

Until 2026-11-23 the stores lay in the home of whoever installed: the
Hugging Face cache in ~/.cache/huggingface, Piper and VoxCPM in ~/ai/, the
child registry in ~/.cache/ai4artsed, the stats in /var/tmp/ai4artsed, the
protocols in ~/Documents. An installation medium written from one machine
then had to be relinked into a user's folders on the next, and a second
installation on the same machine shared the first one's caches.

The layout is defined three times, because three kinds of process need it
before they read anything else: _paths.sh for every start and download
script and what they launch, and INSTALL_ENV_DEFAULTS in devserver/config.py
and gpu_service/config.py for the processes systemd starts without those
scripts. What is checked:

1. The three give the same paths, all below the installation folder.
2. Every default store of the platform is ignored by git: the stores above,
   run/, the knowledge folders, the ingest venv, the Supertonic weights, the
   password blocklist, the measured model durations, the protocols.
3. Every script that starts a Python process, and every script that names a
   store, sources _paths.sh (directly or through _lib.sh) before it does.
4. No installation script falls back on a home folder.

The configs are read in a child process with the store variables removed, so
a developer's own overrides do not decide the outcome, and so the two
modules called `config` do not meet in one interpreter.
"""
import json
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "scripts/public_export"))
import public_files as pf  # noqa: E402

# Each names a store, or overrides a default checked here.
OVERRIDES = (
    "HF_HOME", "U2NET_HOME", "TORCH_HOME", "PYTORCH_KERNEL_CACHE_PATH",
    "TRITON_CACHE_DIR", "PIPER_HOME", "VOXCPM_HOME", "HF_HUB_CACHE",
    "AI4ARTSED_KNOWLEDGE_SOURCE_ROOT", "AI4ARTSED_KNOWLEDGE_WORK_ROOT",
    "SUPERTONIC_MODEL_DIR", "LLM_CHILD_STATE_DIR", "AI4ARTSED_PASSWORD_BLOCKLIST",
    "GPU_MODEL_STATS_PATH", "GATE_MODEL_STATS_PATH", "AI_TOOLS_BASE",
)
STORE_VARIABLES = (
    "HF_HOME", "U2NET_HOME", "TORCH_HOME", "PYTORCH_KERNEL_CACHE_PATH",
    "TRITON_CACHE_DIR", "PIPER_HOME", "VOXCPM_HOME",
)


def _clean_env():
    return {k: v for k, v in os.environ.items() if k not in OVERRIDES}


def _shell_defaults():
    names = " ".join(STORE_VARIABLES)
    script = (f'source "{REPO}/_paths.sh"; '
              f'for n in {names}; do printf "%s=%s\\n" "$n" "${{!n}}"; done')
    out = subprocess.run(["bash", "-c", script], env=_clean_env(), cwd="/",
                         capture_output=True, text=True, check=True).stdout
    return dict(line.split("=", 1) for line in out.splitlines())


def _read_in_child(service_dir, code):
    """Run `code` in a fresh interpreter whose `config` is the one in
    service_dir; it prints one JSON object, which is returned."""
    prelude = f"import sys, os, json; sys.path.insert(0, {str(service_dir)!r}); "
    out = subprocess.run([sys.executable, "-c", prelude + code],
                         env=_clean_env(), cwd=str(service_dir),
                         capture_output=True, text=True)
    assert out.returncode == 0, out.stderr
    return json.loads(out.stdout.strip().splitlines()[-1])


def _config_env(service_dir):
    return _read_in_child(service_dir, (
        "import config; "
        "print(json.dumps({n: os.environ[n] for n in config.INSTALL_ENV_DEFAULTS}))"))


def _below_repo(path):
    resolved = Path(path)
    assert resolved.is_absolute(), path
    try:
        return resolved.relative_to(REPO)
    except ValueError:
        pytest.fail(f"{path} is not below the installation folder {REPO}")


def _ignored(rel):
    """True when git ignores rel or a folder above it. The parts are asked
    shortest first, so a store a machine has linked in from elsewhere is
    asked about as the link and never followed."""
    parts = Path(rel).parts
    for i in range(1, len(parts) + 1):
        prefix = "/".join(parts[:i])
        r = subprocess.run(["git", "-C", str(REPO), "check-ignore", "-q", "--", prefix])
        assert r.returncode in (0, 1), f"git check-ignore failed for {prefix}"
        if r.returncode == 0:
            return True
    return False


def test_the_shell_and_both_configs_give_the_same_store_paths():
    shell = _shell_defaults()
    devserver = _config_env(REPO / "devserver")
    gpu = _config_env(REPO / "gpu_service")
    assert set(shell) == set(STORE_VARIABLES)
    assert devserver == shell
    assert gpu == shell
    for name, path in shell.items():
        _below_repo(path)


def _default_store_paths():
    """Every store the platform reads or writes by default, as a path."""
    paths = dict(_shell_defaults())
    paths.update(_read_in_child(REPO / "devserver", (
        "import config; "
        "from my_app.services import gpu_model_stats as g; "
        "from my_app.lab import password_policy as p; "
        "print(json.dumps({"
        "'RUN_DIR': str(config.RUN_DIR), "
        "'KNOWLEDGE_SOURCE_ROOT': str(config.KNOWLEDGE_SOURCE_ROOT), "
        "'KNOWLEDGE_WORK_ROOT': str(config.KNOWLEDGE_WORK_ROOT), "
        "'KNOWLEDGE_INGEST_VENV': str(config.KNOWLEDGE_INGEST_VENV), "
        "'SUPERTONIC_MODEL_DIR': str(config.SUPERTONIC_MODEL_DIR), "
        "'PIPER_BIN': config.PIPER_BIN, "
        "'PIPER_MODEL_DIR': config.PIPER_MODEL_DIR, "
        "'gate_model_stats': g._DEFAULT_PATH, "
        "'gate_model_stats_seed': g._SEED_PATH, "
        "'password_blocklist': str(p.blocklist_path())}))")))
    paths.update({f"gpu_service {k}": v for k, v in _read_in_child(REPO / "gpu_service", (
        "import config; "
        "from services import gpu_model_stats as g; "
        "print(json.dumps({"
        "'RUN_DIR': str(config.RUN_DIR), "
        "'LLM_CHILD_STATE_DIR': config.LLM_CHILD_STATE_DIR, "
        "'gpu_model_stats': g._DEFAULT_PATH}))")).items()})
    # Every root script that records protocols (_record.sh; the start scripts source
    # it where it is there) writes them below its own folder.
    for script in sorted(REPO.glob("*.sh")):
        text = script.read_text(encoding="utf-8")
        if "proto_dir=" not in text:
            continue
        m = re.search(r'proto_dir="\$\(cd "\$\(dirname "\$\{BASH_SOURCE\[0\]\}"\)" && pwd\)/([^"]+)"',
                      text)
        assert m, f"{script.name} no longer writes its protocols below its own folder"
        paths[f"protocols ({script.name})"] = str(REPO / m.group(1))
    return paths


def test_the_protocol_recorder_is_part_of_the_installation():
    """The start scripts source _record.sh where it is there; without it nothing
    writes logs/protocols/, where the VoxCPM worker's output goes. Run on the
    exported tree, this checks the export."""
    assert (REPO / "_record.sh").is_file()


def test_every_default_store_lies_below_the_installation_and_is_ignored_by_git():
    not_ignored = {}
    for name, path in _default_store_paths().items():
        rel = _below_repo(path)
        if not _ignored(rel):
            not_ignored[name] = str(rel)
    assert not not_ignored, f"stores git would take into the repository: {not_ignored}"


def test_the_blender_of_the_installation_goes_before_the_one_of_the_system():
    """download_blender.sh writes to blender/, which git ignores; where it is
    there, the platform runs it."""
    script = (REPO / "download_blender.sh").read_text(encoding="utf-8")
    assert 'TARGET="$SCRIPT_DIR/blender"' in script
    assert _ignored("blender") and not _ignored("devserver/blender_scripts")
    path = _read_in_child(REPO / "devserver", "import config; print(json.dumps(config.BLENDER_PATH))") \
        if "BLENDER_PATH" not in os.environ else None
    own = REPO / "blender" / "blender"
    assert path in (None, str(own) if own.is_file() else "/usr/bin/blender")


def test_what_an_installation_writes_beside_the_code_is_ignored_and_the_shipped_matrix_is_not():
    """#178 B2/B14: the model matrix the Settings page writes, a database put
    beside the code (AI4ARTSED_DB_PATH) with its journal files and a settings
    backup stay out of the repository; the shipped matrix stays in it. A
    tracked file is never reported as ignored, so this also says
    hardware_matrix.json is no longer tracked."""
    for rel in ("devserver/hardware_matrix.json", "devserver/lab.db", "devserver/lab.db-wal",
                "devserver/var/lab.db", "devserver/user_settings.json.bak-1"):
        assert _ignored(rel), rel
    assert not _ignored("devserver/hardware_matrix.defaults.json")
    assert (REPO / "devserver" / "hardware_matrix.defaults.json").is_file()


# The scripts an installation receives: the root scripts of the public
# repository (scripts/public_export/exclude.txt keeps the development tools out).
ROOT_SCRIPTS = sorted(p.name for p in REPO.glob("*.sh") if pf.is_public(p.name))
SOURCES_PATHS = re.compile(r'^\s*(?:source|\.)\s+\S.*/(_paths|_lib)\.sh\b', re.M)
NAMES_A_STORE = re.compile(r"\$\{?(" + "|".join(STORE_VARIABLES) + r")\b")
STARTS_PYTHON = re.compile(r"\bpython3?\b|\bexec\b")


def _code_lines(text):
    """The lines of a script with its comment lines blanked, so the line
    numbers stay those of the file."""
    return [("" if line.lstrip().startswith("#") else line) for line in text.splitlines()]


def _first(pattern, lines):
    for i, line in enumerate(lines):
        if pattern.search(line):
            return i
    return None


def test_lib_sources_the_paths():
    match = SOURCES_PATHS.search((REPO / "_lib.sh").read_text(encoding="utf-8"))
    assert match and match.group(1) == "_paths"


@pytest.mark.parametrize("name", [n for n in ROOT_SCRIPTS if n not in ("_paths.sh", "_lib.sh")])
def test_a_script_that_names_a_store_sources_the_paths_first(name):
    lines = _code_lines((REPO / name).read_text(encoding="utf-8"))
    first_use = _first(NAMES_A_STORE, lines)
    if first_use is None:
        return
    source = _first(SOURCES_PATHS, lines)
    assert source is not None, f"{name} names a store and does not source _paths.sh"
    assert source < first_use, (
        f"{name}:{first_use + 1} names a store before _paths.sh is sourced "
        f"(line {source + 1})")


# The scripts that start a service's Python process. ComfyUI is no platform
# code and reads no config.py: its HF_HOME, TORCH_HOME and TRITON_CACHE_DIR
# come from the shell that starts it.
SERVICE_STARTERS = sorted(n for n in ROOT_SCRIPTS if re.match(r"[235]_start_", n))


def test_the_service_starters_are_the_expected_ones():
    assert SERVICE_STARTERS == [
        "2_start_comfyui.sh", "2_start_gpu_service.sh", "2_start_voxcpm.sh",
        "3_start_backend_dev.sh", "5_start_backend_prod.sh",
    ]


@pytest.mark.parametrize("name", SERVICE_STARTERS)
def test_a_service_starter_sources_the_paths_before_it_starts(name):
    lines = _code_lines((REPO / name).read_text(encoding="utf-8"))
    source = _first(SOURCES_PATHS, lines)
    start = _first(STARTS_PYTHON, lines)
    assert source is not None, f"{name} does not source _paths.sh"
    assert start is None or source < start, (
        f"{name}:{start + 1} starts a process before _paths.sh is sourced")


HOME = re.compile(r"\$\{?HOME\b|(^|[\s\"'=:(])~/")

# Lines that name the home folder for a reason other than putting a store there.
HOME_EXCEPTIONS = {
    # The operator may write --target ~/somewhere; the shell does not expand a
    # tilde inside an option value, so the script does.
    ("download_password_blocklist.sh", 'TARGET="${TARGET/#\\~/${HOME}}"'),
}


@pytest.mark.parametrize("name", ROOT_SCRIPTS)
def test_no_installation_script_falls_back_on_a_home_folder(name):
    found = []
    for i, line in enumerate(_code_lines((REPO / name).read_text(encoding="utf-8"))):
        if HOME.search(line) and (name, line.strip()) not in HOME_EXCEPTIONS:
            found.append(f"{name}:{i + 1}: {line.strip()}")
    assert not found, "\n".join(found)


# An installation runs in the institution's own LAN and is opened at
# http://<server address>:17801 (#173). What makes the session cookie Secure is
# the connection (my_app/utils/transport_security.py), never the port, and no
# service starter fixes it for every installation: a starter that exported
# SESSION_COOKIE_SECURE=true would stop every sign-in over plain HTTP again.
PORT_TEST = re.compile(r"""PORT['"]?\)?\s*==\s*['"]?1780[12]""")


def test_no_platform_code_reads_the_connection_off_the_port():
    found = []
    for path in sorted((REPO / "devserver" / "my_app").rglob("*.py")):
        for i, line in enumerate(path.read_text(encoding="utf-8").splitlines()):
            if PORT_TEST.search(line):
                found.append(f"{path.relative_to(REPO)}:{i + 1}: {line.strip()}")
    assert not found, "\n".join(found)


@pytest.mark.parametrize("name", SERVICE_STARTERS)
def test_no_service_starter_fixes_the_cookie_flag(name):
    lines = _code_lines((REPO / name).read_text(encoding="utf-8"))
    assert not [l for l in lines if "SESSION_COOKIE_SECURE" in l], name


def test_the_server_believes_x_forwarded_proto_from_one_peer_only():
    server = (REPO / "devserver" / "server.py").read_text(encoding="utf-8")
    assert "**proxy_settings(TRUSTED_PROXY)" in server
    assert "trusted_proxy='*'" not in server and 'trusted_proxy="*"' not in server
