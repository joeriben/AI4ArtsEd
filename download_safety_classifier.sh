#!/bin/bash
# AI4ArtsEd - Safety Classifier Weights
#
# Makes the two files of the GPU service's entry "shieldstral:3b" (llm_backend.py)
# in <tools>/llama-server-models/shieldstral-3b/, <tools> being AI_TOOLS_BASE or
# the installation folder: mistralai/Shieldstral-1.0-3B (not gated) at the pinned
# revision, converted by the converter of the llama.cpp clone (installation guide,
# 3.4) in ComfyUI's venv (Phase 5), on the CPU. The model file carries the chat
# template gpu_service/data/shieldstral-3b.chat_template.jinja. About 8 GB
# download. Where both files exist, it only reads them back and stops on a file
# that fails.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "$SCRIPT_DIR/_paths.sh"   # the installation's store paths (HF_HOME, ...)

HF_REPO="mistralai/Shieldstral-1.0-3B"
HF_REVISION="003ec7e2b0bab5f0e6307edbaf186fa5822b76f5"
TOOLS_BASE="${AI_TOOLS_BASE:-$SCRIPT_DIR}"
PYTHON="${COMFYUI_PATH:-$SCRIPT_DIR/dlbackend/ComfyUI}/venv/bin/python"
LLAMA_SERVER_BIN="${LLAMA_SERVER_BIN:-$TOOLS_BASE/llama.cpp/build/bin/llama-server}"
LLAMA_CPP="$(dirname "$(dirname "$(dirname "$LLAMA_SERVER_BIN")")")"
CONVERTER="$LLAMA_CPP/convert_hf_to_gguf.py"
TEMPLATE="$SCRIPT_DIR/gpu_service/data/shieldstral-3b.chat_template.jinja"
TARGET_DIR="$TOOLS_BASE/llama-server-models/shieldstral-3b"
MODEL_FILE="$TARGET_DIR/Shieldstral-1.0-3B-Q8_0.gguf"
MMPROJ_FILE="$TARGET_DIR/mmproj-F16.gguf"
SOURCE_DIR="$TARGET_DIR/.source"

# Reads both files back with llama.cpp's reader: each holds tensors, and the
# model file carries the chat template.
check_files() {
    "$PYTHON" - "$LLAMA_CPP/gguf-py" "$TEMPLATE" "$1" "$2" <<'PY'
import sys
sys.path.insert(0, sys.argv[1])
from gguf import GGUFReader
model, mmproj = GGUFReader(sys.argv[3]), GGUFReader(sys.argv[4])
if not (model.tensors and mmproj.tensors):
    sys.exit("a file holds no tensors")
if model.fields["tokenizer.chat_template"].contents() != open(sys.argv[2], encoding="utf-8").read():
    sys.exit("the model file carries another chat template")
PY
}

[ -x "$PYTHON" ] || { echo "ComfyUI's venv is missing ($PYTHON): installation guide, Phase 5." >&2; exit 1; }
[ -f "$CONVERTER" ] || { echo "llama.cpp's converter is missing ($CONVERTER): installation guide, 3.4." >&2; exit 1; }
if [ -f "$MODEL_FILE" ] && [ -f "$MMPROJ_FILE" ]; then
    check_files "$MODEL_FILE" "$MMPROJ_FILE" || {
        echo "The files in $TARGET_DIR fail the check above. Without them the script converts the classifier anew." >&2
        exit 1
    }
    echo "The safety classifier is installed: $TARGET_DIR"
    exit 0
fi

echo "[1/3] Downloading $HF_REPO at $HF_REVISION ..."
mkdir -p "$SOURCE_DIR"
HF_HUB_DISABLE_XET=1 "$PYTHON" - "$HF_REPO" "$HF_REVISION" "$SOURCE_DIR" <<'PY'
import sys
from huggingface_hub import snapshot_download
snapshot_download(repo_id=sys.argv[1], revision=sys.argv[2], local_dir=sys.argv[3],
                  ignore_patterns=["consolidated.safetensors", "params.json"])
PY
cp "$TEMPLATE" "$SOURCE_DIR/chat_template.jinja"

# CUDA_VISIBLE_DEVICES="" keeps the conversion off the card.
echo "[2/3] Converting the model (Q8_0) ..."
env -u NO_LOCAL_GGUF CUDA_VISIBLE_DEVICES="" "$PYTHON" "$CONVERTER" "$SOURCE_DIR" \
    --outtype q8_0 --outfile "$MODEL_FILE.part"
echo "[3/3] Converting the image projector (F16) ..."
env -u NO_LOCAL_GGUF CUDA_VISIBLE_DEVICES="" "$PYTHON" "$CONVERTER" "$SOURCE_DIR" \
    --mmproj --outtype f16 --outfile "$MMPROJ_FILE.part"

check_files "$MODEL_FILE.part" "$MMPROJ_FILE.part"
mv "$MODEL_FILE.part" "$MODEL_FILE" && mv "$MMPROJ_FILE.part" "$MMPROJ_FILE"
rm -rf "$SOURCE_DIR"
echo "The safety classifier is installed: $TARGET_DIR"
