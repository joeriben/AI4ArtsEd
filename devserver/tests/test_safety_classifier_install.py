"""download_safety_classifier.sh: the files, revision and template it is held to."""
import hashlib
import os
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
SCRIPT_FILE = REPO / "download_safety_classifier.sh"
SCRIPT = SCRIPT_FILE.read_text(encoding="utf-8")
BACKEND = (REPO / "gpu_service" / "services" / "llm_backend.py").read_text(encoding="utf-8")
TEMPLATE = REPO / "gpu_service" / "data" / "shieldstral-3b.chat_template.jinja"
MODEL, MMPROJ = "Shieldstral-1.0-3B-Q8_0.gguf", "mmproj-F16.gguf"
# llama-server prompts the classifier through this text: it changes only after a measurement.
TEMPLATE_SHA256 = "2ad3bb6c1e292dc8f13151b066262189531ced1483e0beabf0f1821de9541d1f"
# Stands in for llama.cpp's gguf-py: a file's text is its tensors and its chat template.
FAKE_READER = '''
class _Field:
    def __init__(self, text): self.text = text
    def contents(self): return self.text
class GGUFReader:
    def __init__(self, path):
        text = open(path, encoding="utf-8").read()
        self.tensors = [text] if text else []
        self.fields = {"tokenizer.chat_template": _Field(text)}
'''


def test_script_makes_the_files_the_registry_names():
    entry = BACKEND.split('"shieldstral:3b": {')[1].split("},")[0]
    for name in (MODEL, MMPROJ):
        assert f'"shieldstral-3b", "{name}"' in entry and f'/{name}"' in SCRIPT


def test_revision_template_and_conversion_are_pinned():
    assert 'HF_REPO="mistralai/Shieldstral-1.0-3B"' in SCRIPT
    assert 'HF_REVISION="003ec7e2b0bab5f0e6307edbaf186fa5822b76f5"' in SCRIPT
    assert hashlib.sha256(TEMPLATE.read_bytes()).hexdigest() == TEMPLATE_SHA256
    assert 'cp "$TEMPLATE" "$SOURCE_DIR/chat_template.jinja"' in SCRIPT
    assert "--outtype q8_0" in SCRIPT and "--mmproj --outtype f16" in SCRIPT
    assert "GGUFReader" in SCRIPT and "tokenizer.chat_template" in SCRIPT


def test_existing_files_are_read_back_and_a_missing_venv_stops_the_download(tmp_path):
    env = {**os.environ, "AI_TOOLS_BASE": str(tmp_path), "COMFYUI_PATH": str(tmp_path / "comfy")}
    env.pop("LLAMA_SERVER_BIN", None)
    target = tmp_path / "llama-server-models" / "shieldstral-3b"

    def run():
        return subprocess.run(["bash", str(SCRIPT_FILE)], capture_output=True, text=True, env=env)

    result = run()
    assert result.returncode == 1 and "venv is missing" in result.stderr
    assert not (target / ".source").exists()
    (tmp_path / "comfy" / "venv" / "bin").mkdir(parents=True)
    (tmp_path / "comfy" / "venv" / "bin" / "python").symlink_to(sys.executable)
    (tmp_path / "llama.cpp" / "gguf-py" / "gguf").mkdir(parents=True)
    (tmp_path / "llama.cpp" / "gguf-py" / "gguf" / "__init__.py").write_text(FAKE_READER)
    (tmp_path / "llama.cpp" / "convert_hf_to_gguf.py").touch()
    target.mkdir(parents=True)
    (target / MMPROJ).write_text("projector")
    (target / MODEL).write_text("another template")
    result = run()
    assert result.returncode == 1 and "another chat template" in result.stderr
    assert (target / MODEL).exists() and not (target / ".source").exists()
    (target / MODEL).write_text(TEMPLATE.read_text(encoding="utf-8"))
    result = run()
    assert result.returncode == 0 and "installed" in result.stdout
