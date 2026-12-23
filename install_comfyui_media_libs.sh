#!/bin/bash
# AI4ArtsEd - The libraries of the media stations, into ComfyUI's venv
#
# Stage 6 of the move to ComfyUI: Stable Audio 3, ImageBind,
# MMAudio and HeartMuLa run as nodes of the platform's package
# (comfyui_nodes/ai4artsed_comfyui), so their libraries have to be where ComfyUI
# runs. install_comfyui_nodes.sh calls this after it linked the package; it can
# be run on its own after a fresh ComfyUI venv.
#
#   1. comfyui_nodes/ai4artsed_comfyui/requirements-media.txt (pip, pinned, under
#      the constraints of comfyui_nodes/ai4artsed_comfyui/constraints.txt)
#   2. stable-audio-tools, heartlib, MMAudio, ImageBind (+ pytorchvideo):
#      from their git commits, --no-deps, because each pins a torch of its own
#      and would replace ComfyUI's. stable-audio-tools also declares
#      python <3.11, a stale cap (its deps run on 3.13), hence
#      --ignore-requires-python for that one.
#   3. An import of every library, which is what the package's stations check.
#
# Idempotent: pip leaves what is installed at the pinned version alone.
#
#   COMFYUI_PATH          <repo>/dlbackend/ComfyUI by default
#   HEARTLIB_DIR          a local heartlib clone to install instead of the commit
#                         (<repo>/heartlib is used when present: the installation
#                         medium of transfer_models.sh brings it)
#   NO_CONSTRAINTS=1      install without constraints.txt (a venv with another torch)

set -e

RED='\033[0;31m'
GREEN='\033[0;32m'
BLUE='\033[0;34m'
NC='\033[0m'

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
COMFYUI_PATH="${COMFYUI_PATH:-${SCRIPT_DIR}/dlbackend/ComfyUI}"
PKG="$SCRIPT_DIR/comfyui_nodes/ai4artsed_comfyui"
PY="$COMFYUI_PATH/venv/bin/python"

# The commits deployment/requirements-git.txt names for the DevServer's venv.
# heartlib at its own commit on GitHub; the clamp of the codec's token range
# that this commit lacks is in comfyui_nodes/ai4artsed_comfyui/_heartmula.py.
HEARTLIB_REF="adabcf5791926efd1a6c34b22cccd3f87d643c13"
MMAUDIO_REF="8e060ccf1f4171ca58ffed549975ea92d7b80165"
IMAGEBIND_REF="53680b02d7e37b19b124fa37bae4b6c98c38f5be"
PYTORCHVIDEO_REF="6cdc929315aab1b5674b6dcf73b16ec99147735f"
# stable-audio-tools at the commit the platform's Stable Audio 3 station ran on.
STABLE_AUDIO_TOOLS_REF="3241adba4fc2a85cf5b29d9eb68d42f40a28e820"

echo -e "${BLUE}=== AI4ArtsEd - media station libraries for ComfyUI ===${NC}"
if [ ! -x "$PY" ]; then
    echo -e "${RED}[✗]${NC} no venv at $COMFYUI_PATH/venv (create ComfyUI's venv first)"
    exit 1
fi
echo "venv: $COMFYUI_PATH/venv"

# pip installs at the versions of constraints.txt; a venv with another torch would lose it.
CONSTRAINTS=(-c "$PKG/constraints.txt")
HAVE_TORCH="$("$PY" -c 'import importlib.metadata as m; print(m.version("torch").split("+")[0])' 2>/dev/null || true)"
WANT_TORCH="$(sed -n 's/^torch==//p' "$PKG/constraints.txt")"
if [ "${NO_CONSTRAINTS:-0}" = "1" ]; then CONSTRAINTS=()
elif [ -n "$HAVE_TORCH" ] && [ "$HAVE_TORCH" != "$WANT_TORCH" ]; then
    echo -e "${RED}[✗]${NC} the venv holds torch $HAVE_TORCH, constraints.txt names $WANT_TORCH: build the venv as in the guide, Phase 5, or set NO_CONSTRAINTS=1"
    exit 1
fi

echo -e "${BLUE}[1/3]${NC} pinned packages (requirements-media.txt)"
"$PY" -m pip install "${CONSTRAINTS[@]}" -r "$PKG/requirements-media.txt"

echo -e "${BLUE}[2/3]${NC} the libraries from their commits (--no-deps)"
"$PY" -m pip install --no-deps --ignore-requires-python \
    "git+https://github.com/Stability-AI/stable-audio-tools@${STABLE_AUDIO_TOOLS_REF}#egg=stable-audio-tools"
if [ -n "$HEARTLIB_DIR" ] && [ -f "$HEARTLIB_DIR/pyproject.toml" ]; then
    "$PY" -m pip install --no-deps -e "$HEARTLIB_DIR"
elif [ -f "$SCRIPT_DIR/heartlib/pyproject.toml" ]; then
    "$PY" -m pip install --no-deps -e "$SCRIPT_DIR/heartlib"
else
    "$PY" -m pip install --no-deps "git+https://github.com/HeartMuLa/heartlib.git@${HEARTLIB_REF}#egg=heartlib"
fi
"$PY" -m pip install --no-deps "git+https://github.com/hkchengrex/MMAudio@${MMAUDIO_REF}#egg=mmaudio"
"$PY" -m pip install --no-deps "git+https://github.com/facebookresearch/pytorchvideo.git@${PYTORCHVIDEO_REF}#egg=pytorchvideo"
"$PY" -m pip install --no-deps "git+https://github.com/facebookresearch/ImageBind@${IMAGEBIND_REF}#egg=imagebind"

echo -e "${BLUE}[3/3]${NC} import check"
"$PY" - <<'PY'
import importlib
names = ["stable_audio_tools", "heartlib", "mmaudio", "imagebind", "muq", "librosa", "qwen_vl_utils"]
failed = []
for name in names:
    try:
        importlib.import_module(name)
        print(f"  ok   {name}")
    except Exception as e:
        print(f"  FAIL {name}: {e}")
        failed.append(name)
raise SystemExit(1 if failed else 0)
PY
echo -e "${GREEN}[✓]${NC} the media station libraries are in ComfyUI's venv; restart ComfyUI"
