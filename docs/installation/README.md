# AI4ArtsEd — Installation Documentation

This directory holds installation and configuration docs. **For an installation,
start here:**

## 👉 Installation Guide

**[UBUNTU_SERVER_FRESH_INSTALL.md](UBUNTU_SERVER_FRESH_INSTALL.md)** — the one
installation guide, for Ubuntu 26.04 LTS Server (headless) and Ubuntu 26.10. It runs
from Phase 0 (preparing an old server) to Phase 10 (fitting another Blackwell card),
covers the three ways to the models (download, rsync from an old server, installation
medium of `transfer_models.sh`), access in the institution's own LAN and WLAN
(Phase 8.2, HTTPS through Caddy in 8.3) and the update (`./update.sh`). The platform
runs on Blackwell (`sm_120`) only.

---

## Supporting Documents

| Document | Purpose |
|----------|---------|
| [SYSTEM_REQUIREMENTS.md](SYSTEM_REQUIREMENTS.md) | Hardware, supported Ubuntu versions, disk space |
| [SOFTWARE_VERSIONS.md](SOFTWARE_VERSIONS.md) | Pinned versions (Python 3.13, PyTorch cu130, CUDA toolkit 13.3, Node) |
| [MODELS_REQUIRED.md](MODELS_REQUIRED.md) | Inventory of model files (sizes, sources, folders) |
| [COMFYUI_NODES_HELPER.md](COMFYUI_NODES_HELPER.md) | ComfyUI custom_nodes reference |

## Requirement Files the Guide Installs

| File | Purpose |
|------|---------|
| `deployment/requirements-torch.txt` | PyTorch nightly pins (cu130, same-date constraint) |
| `requirements.txt` | the DevServer's and the GPU service's packages |
| `deployment/requirements-git.txt` | MMAudio, ImageBind and pytorchvideo at fixed commits, sox |
| `deployment/requirements-spacy.txt` | NER model URLs (DSGVO/GDPR) |
