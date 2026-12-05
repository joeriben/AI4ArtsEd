#!/bin/bash
# AI4ArtsEd - Knowledge Library Local CPU Embedding Model Downloader
#
# Fetches the pinned INT8 ONNX weights and tokenizer configured in
# devserver/config/knowledge_embedding.json into HF_HOME (below the
# installation folder, via _paths.sh). Idempotent: already-cached files
# are verified without re-downloading. Runs on CPU only (0 VRAM).

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "$SCRIPT_DIR/_paths.sh"

PY="$SCRIPT_DIR/venv/bin/python"
if [ ! -x "$PY" ]; then
    PY="$(command -v python3)"
fi

"$PY" - "$SCRIPT_DIR/devserver/config/knowledge_embedding.json" <<'PYEOF'
import json
import sys
from pathlib import Path
from huggingface_hub import snapshot_download

cfg = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
model_id = cfg["model_id"]
revision = cfg.get("revision") or None
patterns = sorted({cfg["onnx_file"], cfg["tokenizer_file"], "config.json"})

print(f"Ensuring local ONNX embedding model {model_id} ({cfg['onnx_file']}, revision={revision or 'latest'})...")
local_dir = snapshot_download(
    repo_id=model_id,
    revision=revision,
    allow_patterns=patterns,
)
onnx_path = Path(local_dir) / cfg["onnx_file"]
tok_path = Path(local_dir) / cfg["tokenizer_file"]
if not onnx_path.exists() or not tok_path.exists():
    raise SystemExit(f"Expected ONNX artifacts missing in {local_dir}")
print(f"Ready: {local_dir}")
PYEOF
