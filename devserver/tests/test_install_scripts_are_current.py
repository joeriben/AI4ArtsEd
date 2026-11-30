"""The installers and the update script describe the installation that exists.

Read as text, because the scripts talk to systemd, pip and the network; what
is checked is what they would do.

- S-022  install_comfyui_nodes.sh installs into ComfyUI's venv or not at all;
  the fallback into the DevServer's venv installed transformers 5 into an
  environment pinned to 4.57 and broke it.
- S-047  update.sh restarts ComfyUI with the two services and waits for it:
  the platform's nodes are read at ComfyUI's start.
- #178 B4  one update script for everything: fast-forward pull, both venvs,
  the lock file, the three units, the healthcheck.
- S-048  setup.sh and update.sh install in the order requirements.txt names
  and carry no SwarmUI; the venv is python3.13.
- S-058  the pilot scripts take address and key from the provider table.
- #178 B19  setup.sh installs the frontend's lock file as it is (npm ci, the
  guide's command), and the lock file names what package.json names, since
  npm ci stops where the two disagree. It keeps an existing venv when no
  answer comes, and checks the Node range package.json names.
"""
import json
import os
import re
import subprocess
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]


def _text(rel):
    return (REPO / rel).read_text(encoding="utf-8")


def test_the_node_installer_never_falls_back_to_the_devserver_venv(tmp_path):
    text = _text("install_comfyui_nodes.sh")
    assert "$SCRIPT_DIR/venv" not in text
    assert "using system Python" not in text
    # Run it against a ComfyUI that has no venv: it stops before anything is
    # installed, and says what is missing.
    comfy = tmp_path / "ComfyUI"
    (comfy / "custom_nodes").mkdir(parents=True)
    result = subprocess.run(["bash", str(REPO / "install_comfyui_nodes.sh")],
                            env=dict(os.environ, COMFYUI_PATH=str(comfy)),
                            capture_output=True, text=True, cwd=tmp_path)
    assert result.returncode == 1
    assert "no venv at" in result.stdout + result.stderr


def test_one_update_script_for_everything():
    """update.sh pulls fast-forward only, updates the DevServer's venv and,
    through the node installer of Phase 5, ComfyUI's, installs the lock file,
    restarts the three units where they exist and waits for them. The ComfyUI
    unit is restarted only where it exists: unconditional, the restart failed
    the update (second review of 2026-10-10)."""
    text = _text("update.sh")
    lines = [line.strip() for line in text.splitlines()]
    assert [line for line in lines if "git pull" in line and not line.startswith("#")] \
        == ['if git pull --ff-only origin "$CURRENT_BRANCH"; then']
    assert [line for line in lines if line.startswith("npm ")] == ["npm ci"]
    order = [text.index(step) for step in (
        "git pull --ff-only", "-r requirements.txt", '"$SCRIPT_DIR/install_comfyui_nodes.sh"\n',
        "npm ci\n", "if npm run build; then", 'sudo systemctl restart "${UNITS[@]}"')]
    assert order == sorted(order)
    assert "for unit in ai4artsed-gpu ai4artsed-comfyui ai4artsed-backend; do" in lines
    assert 'if systemctl list-unit-files "$unit.service" 2>/dev/null | grep -q "^$unit\\.service"; then' in lines
    assert 'ai4artsed-comfyui) echo "http://127.0.0.1:17804/system_stats" ;;' in lines
    assert subprocess.run(["bash", "-n", str(REPO / "update.sh")]).returncode == 0
    assert "npm install" not in _text("public/ai4artsed-frontend/README.md")


def test_setup_keeps_the_venv_without_an_answer_and_checks_the_node_of_package_json():
    setup = _text("setup.sh")
    ask = next(line.strip() for line in setup.splitlines() if "Recreate it?" in line)
    kept = subprocess.run(["bash", "-c", f"set -e; {ask}; echo \"[$REPLY]\""],
                          input="", capture_output=True, text=True)
    assert kept.returncode == 0 and kept.stdout.endswith("[]\n")
    engines = json.loads(_text("public/ai4artsed-frontend/package.json"))["engines"]["node"]
    condition = re.search(r"\(\( (\(NODE_MAJOR.*?) \)\)", setup).group(1)
    for rel in ("setup.sh", "check_prerequisites.sh"):
        assert f"engines: {engines}" in _text(rel) and condition in _text(rel), rel
    assert engines == "^20.19.0 || >=22.12.0"
    for version, meets in (("20.18.1", False), ("20.19.0", True), ("21.7.3", False),
                           ("22.11.0", False), ("22.12.0", True), ("24.19.0", True)):
        major, minor, _ = version.split(".")
        run = subprocess.run(["bash", "-c", f"NODE_MAJOR={major}; NODE_MINOR={minor}; (( {condition} ))"])
        assert (run.returncode == 0) is meets, version


def test_systemd_owns_comfyui_and_the_gpu_service_may_restart_it():
    """#178 B3: the installer writes a ComfyUI unit, the backend unit leaves
    ComfyUI to it, and the sudoers rule permits exactly the command the GPU
    service runs when its VRAM sensor is lost."""
    text = _text("install_systemd_services.sh")
    assert "cat > /etc/systemd/system/ai4artsed-comfyui.service" in text
    assert "ExecStart=/usr/bin/bash $SCRIPT_DIR/2_start_comfyui.sh" in text
    assert "Environment=COMFYUI_AUTO_START=false" in text
    assert "NOPASSWD: /usr/bin/systemctl restart ai4artsed-comfyui.service" in text
    assert '"sudo", "-n", "/usr/bin/systemctl", "restart", COMFYUI_SYSTEMD_UNIT' \
        in _text("gpu_service/services/vram_coordinator.py")
    assert '"COMFYUI_SYSTEMD_UNIT", "ai4artsed-comfyui.service"' in _text("gpu_service/config.py")
    assert subprocess.run(["bash", "-n", str(REPO / "install_systemd_services.sh")]).returncode == 0
    # The start script ends the listener on its port only, never the backend's
    # connection to it.
    start = _text("2_start_comfyui.sh")
    assert start.count("lsof -ti:${COMFYUI_PORT}") == start.count("lsof -ti:${COMFYUI_PORT} -sTCP:LISTEN") == 2


def test_the_setup_scripts_install_in_the_order_requirements_names():
    for rel in ("setup.sh", "update.sh"):
        text = _text(rel)
        assert "SwarmUI" not in text and "SWARMUI" not in text, rel
        assert "api_keys.json" not in text, rel
        torch = text.index("deployment/requirements-torch.txt")
        base = text.index("-r requirements.txt")
        git = text.index("deployment/requirements-git.txt")
        spacy = text.index("deployment/requirements-spacy.txt")
        assert torch < base < git < spacy, rel
    assert "python3.13 -m venv" in _text("setup.sh")
    assert not (REPO / "setup_venv.sh").exists()
    assert not (REPO / "docs/installation/comfyui_custom_nodes_requirements.txt").exists()


def test_setup_installs_the_lock_file_as_it_is():
    lines = [line.strip() for line in _text("setup.sh").splitlines()]
    # the npm commands of the script, and the folder they run in
    assert [line for line in lines if line.startswith("npm ")] == ["npm ci", "npm run build"]
    assert lines.index("cd public/ai4artsed-frontend") < lines.index("npm ci")


def test_the_lock_file_names_what_package_json_names():
    frontend = REPO / "public" / "ai4artsed-frontend"
    package = json.loads((frontend / "package.json").read_text(encoding="utf-8"))
    root = json.loads((frontend / "package-lock.json").read_text(encoding="utf-8"))["packages"][""]
    for group in ("dependencies", "devDependencies", "optionalDependencies", "peerDependencies"):
        assert root.get(group, {}) == package.get(group, {}), group


def test_setup_prints_its_colours_as_colours():
    """A plain echo prints the colour variables of setup.sh as backslash text."""
    plain = [line for line in _text("setup.sh").splitlines()
             if re.match(r'\s*echo "', line) and re.search(r"\$\{(RED|GREEN|YELLOW|BLUE|NC)\}", line)]
    assert not plain


def test_the_pilot_scripts_take_their_credentials_from_the_table():
    for rel in ("devserver/scripts/h7_pilot_runner.py",
                "devserver/scripts/substance_pilot_runner.py",
                "devserver/scripts/abc_form_comparison.py"):
        text = _text(rel)
        assert "mammouth.key" not in text, rel
        assert "api.mammouth.ai" not in text, rel
        assert 'credentials("mammouth")' in text, rel
    assert "openrouter/" not in _text("devserver/scripts/h7_pilot_runner.py")
