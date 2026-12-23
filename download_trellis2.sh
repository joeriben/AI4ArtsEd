#!/bin/bash
# AI4ArtsEd DevServer - TRELLIS.2 Component Downloader
#
# Downloads what the output config `trellis2_image_to_3d` loads (a textured 3D
# object from one picture, devserver/my_app/services/trellis2_graph.py) into
# <ComfyUI>/models/. None of the repositories is gated.
#
#   diffusion_models/trellis_2_int8_convrot.safetensors   5.3 GB  TRELLIS.2-4B (Microsoft, MIT)
#   vae/trellis_2_shape_vae_bf16.safetensors              1.1 GB  its shape VAE
#   vae/trellis_2_texture_vae_bf16.safetensors            0.9 GB  its texture VAE
#   clip_vision/dino_v3_vit_l.safetensors                 1.2 GB  DINOv3 ViT-L (Meta, DINOv3 License)
#   background_removal/birefnet.safetensors               0.4 GB  BiRefNet (MIT)
#
# Downloading DINOv3 accepts Meta's DINOv3 License
# (https://ai.meta.com/resources/models-and-libraries/dinov3-license/): it holds
# worldwide, rules out military and weapons use, asks for the licence text with
# every copy handed on, and for a mention of DINO materials in publications.
#
# ComfyUI loads the files from version 0.44.2 on, the version this platform pins.
#
# Idempotent: safe to re-run, skips existing files. Every file that arrived is
# checked against its SHA-256; one that fails the check is deleted.

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "$SCRIPT_DIR/_lib.sh"
COMFYUI_PATH="${COMFYUI_PATH:-${SCRIPT_DIR}/dlbackend/ComfyUI}"
MODELS="${COMFYUI_PATH}/models"

echo -e "${BLUE}=== AI4ArtsEd TRELLIS.2 Component Downloader ===${NC}"
echo ""
echo "ComfyUI path:   $COMFYUI_PATH"
echo "Total download: ~9 GB"
echo ""

if [ ! -d "$COMFYUI_PATH" ]; then
    echo -e "${YELLOW}Warning:${NC} ComfyUI directory not found at $COMFYUI_PATH"
    echo "Creating it now. If you intended a different path, set COMFYUI_PATH and re-run."
    mkdir -p "$COMFYUI_PATH"
fi

DOWNLOADER="wget"
if command -v aria2c >/dev/null 2>&1; then
    echo -e "${GREEN}Using aria2c for faster downloads${NC}"
    DOWNLOADER="aria2c"
fi

# The commits the files were tried on (2026-12-20).
TRELLIS="https://huggingface.co/Comfy-Org/TRELLIS.2/resolve/430a9d09b2416687018c8fe8edced2ad4858a439"
BIREFNET="https://huggingface.co/Comfy-Org/BiRefNet/resolve/884af709e9b795d89dafbf97f29c8d6a2386f5c6"

# Each entry: <repository>|<path in the repository and under models/>|<SHA-256>
FILES=(
    "${TRELLIS}|diffusion_models/trellis_2_int8_convrot.safetensors|d01952ad137213f6a868f86b6b877026276f84af5eec23069217475a0bad3a31"
    "${TRELLIS}|vae/trellis_2_shape_vae_bf16.safetensors|de0cb4949a76c59ee5c091a995a69bcc8c51d5aeda939f0c641a50d2a72341f4"
    "${TRELLIS}|vae/trellis_2_texture_vae_bf16.safetensors|714e5ebf094a610e12a8e3b5175c18a62f37f6ea4218acb6073644456b73ab0e"
    "${TRELLIS}|clip_vision/dino_v3_vit_l.safetensors|5cb785e458de7c460579082418af81f5c62380c181599344bdc60898c63468ee"
    "${BIREFNET}|background_removal/birefnet.safetensors|9ab37426bf4de0567af6b5d21b16151357149139362e6e8992021b8ce356a154"
)

MODELS_OK=true
for entry in "${FILES[@]}"; do
    IFS='|' read -r repo path sha <<< "$entry"
    target="$MODELS/$path"
    mkdir -p "$(dirname "$target")"
    [ -f "$target" ] && had=1 || had=0
    download_file "$repo/$path" "$target" || { MODELS_OK=false; continue; }
    if [ "$had" = 0 ] && ! echo "$sha  $target" | sha256sum --check --status; then
        rm -f "$target"
        echo -e "${RED}✗${NC} SHA-256 mismatch, file deleted: $path"
        MODELS_OK=false
    fi
done

echo ""
echo "==================================="
echo -e "${BLUE}Verification:${NC}"
echo "==================================="
for entry in "${FILES[@]}"; do
    IFS='|' read -r repo path sha <<< "$entry"
    check_model "$MODELS/$path" "$path"
done
echo ""

if $MODELS_OK; then
    echo -e "${GREEN}=== Download Complete! ===${NC}"
    echo "See docs/installation/MODELS_REQUIRED.md for the full model inventory."
else
    echo -e "${RED}=== Download Failed ===${NC}"
    echo "Some TRELLIS.2 files are missing; run this script again to resume."
    exit 1
fi
