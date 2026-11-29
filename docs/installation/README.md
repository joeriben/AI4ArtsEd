# AI4ArtsEd — Installation Documentation

This directory holds installation and configuration docs. **For a fresh install,
start here:**

## 👉 Primary Guide

**[UBUNTU_SERVER_FRESH_INSTALL.md](UBUNTU_SERVER_FRESH_INSTALL.md)** — Canonical
fresh-install procedure for an Ubuntu 26.04 LTS Server (headless). Covers Phase 0
(prep on old server) through Phase 10 (fitting the Blackwell card), including
model transfer (rsync from the old server, or an installation medium filled and
restored by `transfer_models.sh`) and access in the institution's own LAN and WLAN
(Phase 8.2); the Cloudflare tunnel of the public research instance is an appendix and
no part of an installation. The platform runs on
Blackwell (`sm_120`) alone — the 4090 phases are how an old box gets there, not a
second supported target.

---

## Supporting Documents (current)

| Document | Purpose |
|----------|---------|
| [SYSTEM_REQUIREMENTS.md](SYSTEM_REQUIREMENTS.md) | Hardware spec, OS compatibility, system packages |
| [SOFTWARE_VERSIONS.md](SOFTWARE_VERSIONS.md) | Pinned versions (Python 3.13, CUDA 13, Node 20) |
| [MODELS_REQUIRED.md](MODELS_REQUIRED.md) | Inventory of model files (sizes + sources) |
| [COMFYUI_NODES_HELPER.md](COMFYUI_NODES_HELPER.md) | ComfyUI custom_nodes reference |

## Authoritative under `/deployment/`

| File | Purpose |
|------|---------|
| [`deployment/AGENT_INSTALL_INSTRUCTIONS.md`](../../deployment/AGENT_INSTALL_INSTRUCTIONS.md) | Phase-by-phase Python install (Coding Agent oriented) |
| [`deployment/INSTALL_GUIDE.md`](../../deployment/INSTALL_GUIDE.md) | System packages + PyTorch nightly stack |
| `deployment/requirements-torch.txt` | PyTorch nightly pins (cu130, same-date constraint) |
| `deployment/requirements-git.txt` | heartlib / mmaudio / imagebind commits |
| `deployment/requirements-spacy.txt` | NER model URLs (DSGVO/GDPR) |

## Future Architecture Plan

**[CURRENT_DEPLOYMENT_PLAN.md](CURRENT_DEPLOYMENT_PLAN.md)** (2026-04-21, not yet
implemented) — Multi-tier installer with hardware profiles B/C/E and workspace
separation. Read this before changing installer scripts.
