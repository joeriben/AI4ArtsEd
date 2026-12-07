# AI4ArtsEd — Installation Documentation

This directory holds the platform's installation and reference documentation.
**For any installation or migration, follow the single procedure below.** The
supporting documents are lookup tables only; they define no alternative
installation paths.

## Installation Guide

**[UBUNTU_SERVER_FRESH_INSTALL.md](UBUNTU_SERVER_FRESH_INSTALL.md)** — the one
step-by-step installation guide, for Ubuntu 26.04 LTS Server (headless) and
Ubuntu 26.10. It runs from Phase 0 (preparing an old server) to Phase 10 (fitting
another Blackwell card), covers the three ways to the models (download, rsync
from an old server, installation medium via `transfer_models.sh`), access in the
institution's own LAN and WLAN (Phase 8.2, HTTPS through Caddy in 8.3), and
updates (`./update.sh`). The platform runs on NVIDIA Blackwell (`sm_120`) only.

---

## Supporting References

| Document | Purpose |
|----------|---------|
| [SYSTEM_REQUIREMENTS.md](SYSTEM_REQUIREMENTS.md) | Hardware, supported Ubuntu releases, network ports, disk space, and `thermald` note |
| [SOFTWARE_VERSIONS.md](SOFTWARE_VERSIONS.md) | Pinned software versions, ComfyUI / `llama.cpp` commits, and where each pin lives |
| [MODELS_REQUIRED.md](MODELS_REQUIRED.md) | Complete inventory of model files, sizes, sources, and target folders |
| [COMFYUI_NODES_HELPER.md](COMFYUI_NODES_HELPER.md) | Reference for `install_comfyui_nodes.sh` and `install_comfyui_media_libs.sh` |

## Requirement and Pin Files the Guide Installs

| File | Purpose |
|------|---------|
| `deployment/requirements-torch.txt` | PyTorch nightly pins (`cu130`, Python 3.13, same-date constraint) |
| `requirements.txt` | DevServer and GPU service Python packages |
| `deployment/requirements-git.txt` | MMAudio, ImageBind, and PyTorchVideo at fixed commits, plus `sox` |
| `deployment/requirements-spacy.txt` | SpaCy NER model wheels (GDPR personal-name check) |
| `comfyui_nodes/ai4artsed_comfyui/constraints.txt` | ComfyUI venv package constraints (`torch 2.15.0`, `transformers 5.17.0`, media libraries) |
| `devserver/config/knowledge_embedding.json` | Pinned CPU-only INT8 ONNX embedding model for hybrid knowledge-library search |
