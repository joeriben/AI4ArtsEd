#!/bin/bash
# AI4ArtsEd - weights of the local language models in ComfyUI's own format
#
# ComfyUI implements some of the local language models itself (Qwen 3.5 and
# 3.8, comfy/text_encoders/qwen35.py). For those, the table
# devserver/config/local_llm_weights.json names, under "comfy_weights", one
# file under <ComfyUI>/models/text_encoders/ per format. This script writes
# the files from the folders download_llm_models.sh installed under
# <ComfyUI>/models/llm/. With its file a model answers on ComfyUI's own
# implementation; without it, through transformers, except where its row names
# a file for a smaller card ("on_card_below") and the card is smaller: there it
# runs from that file only, and the platform's model lists leave it out until
# the file is written.
#
# Usage:
#   ./convert_llm_weights.sh                  every installed model of the table
#                                             that has "comfy_weights" and whose
#                                             file for this card is not written yet
#   ./convert_llm_weights.sh qwen3.8:27b      the alias named, the table's format
#                                             for this card ("default", or the
#                                             format of "on_card_below" on a card
#                                             with less memory)
#   ./convert_llm_weights.sh qwen3.8:27b nvfp4   the alias named, the format named
#
# Run it after download_llm_models.sh. It writes for the installed models only;
# a model the settings are to name is downloaded first
# (./download_llm_models.sh <alias>). The 8- and 4-bit formats are computed on
# the card, under a lease of the DevServer's gate: the DevServer has to run, at
# AI4ARTSED_DEVSERVER_URL, else http://127.0.0.1:$PORT (default 17802; the
# backend unit of install_systemd_services.sh runs on 17801, so there
# PORT=17801 ./convert_llm_weights.sh), or named with --gate URL. A 27B model
# takes about a minute and a half on the card and about 30 GB of disk (mxfp8),
# 20 GB (nvfp4).
# Idempotent: a file that is there is left alone. ComfyUI lists a new file at
# its next validation; no restart.

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
COMFYUI="${COMFYUI_PATH:-${SCRIPT_DIR}/dlbackend/ComfyUI}"
PYTHON="${COMFYUI_PYTHON:-${COMFYUI}/venv/bin/python}"

if [ ! -x "$PYTHON" ]; then
    echo "No Python of ComfyUI at $PYTHON (set COMFYUI_PATH or COMFYUI_PYTHON)." >&2
    exit 1
fi

exec "$PYTHON" "$SCRIPT_DIR/devserver/scripts/convert_llm_for_comfyui.py" --comfyui "$COMFYUI" "$@"
