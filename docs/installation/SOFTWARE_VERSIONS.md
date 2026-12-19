# AI4ArtsEd — Software Versions Reference

Reference for pinned software versions, upstream commits, and where each pin
lives. For the installation procedure, see
[`UBUNTU_SERVER_FRESH_INSTALL.md`](UBUNTU_SERVER_FRESH_INSTALL.md).

## Core Application

### Backend (Python / Flask)

Pinned in `requirements.txt` (installed into `<repo>/venv/` on Python 3.13):

- **Python:** 3.13 (`setup.sh` creates `venv/` with `python3.13`; the PyTorch `cu130` nightly wheels in `deployment/requirements-torch.txt` are built for 3.13 only)
- **Flask:** 3.1.1
- **Flask-CORS:** 6.0.1
- **Flask-Compress:** 1.17
- **waitress:** 3.0.2 (WSGI server)
- **requests:** 2.32.4
- **aiohttp:** 3.12.13
- **diffusers:** 0.37.1
- **transformers:** 4.57.6
- **huggingface_hub:** 0.36.1
- **spacy:** 3.8.11 (NER models in `deployment/requirements-spacy.txt`: `de_core_news_lg` 3.8.0, `xx_ent_wiki_sm` 3.8.0)
- **weasyprint:** 65.1 (PDF export)
- **python-docx:** 1.2.0 (DOCX export)

### Frontend (Vue / TypeScript)

Ranges are declared in `public/ai4artsed-frontend/package.json`; exact installed
versions are pinned in `public/ai4artsed-frontend/package-lock.json` and
installed verbatim by `npm ci`:

- **Vue.js:** 3.5.22 (Composition API)
- **Vite:** 7.1.12 (range `^7.1.11`)
- **TypeScript:** 5.9.3 (range `~5.9.0`)
- **vue-tsc:** 3.1.3 (range `^3.1.1`)
- **Pinia:** 3.0.3
- **Vue Router:** 4.6.3
- **Vue i18n:** 9.14.5 (11 interface languages)
- **Axios:** 1.13.2
- **Vitest:** 3.2.4
- **Playwright (`@playwright/test`):** 1.56.1
- **ESLint:** 9.39.1 (range `^9.37.0`)

**Location:** `public/ai4artsed-frontend/`

---

## External Services and Pinned Repositories

### llama.cpp / `llama-server` (Safety Classifier Engine)

The GPU service runs the safety classifier (`shieldstral:3b`) in a supervised
`llama-server` child process (`LLM_ENGINE=child`, the default in
`gpu_service/config.py`). The binary is built from a pinned clone on the host;
no wheel or OS package provides it.

| Component | Pinned version / commit | Where it lives | How it is checked |
|-----------|-------------------------|----------------|-------------------|
| llama.cpp / `llama-server` | commit `59d8402` (2026-03-27), from `https://github.com/ggml-org/llama.cpp.git` | `<AI_TOOLS_BASE>/llama.cpp/`, binary at `build/bin/llama-server`. `AI_TOOLS_BASE` defaults to the repo root, so: `<repo>/llama.cpp/build/bin/llama-server` | `llama-server --version` prints `version: <n> (59d8402…)`; `check_prerequisites.sh` runs the configured binary and compares the commit |

**Build:** CUDA, `Release`, target `llama-server`, and
`-DCMAKE_CUDA_ARCHITECTURES=120` (Blackwell — RTX PRO 6000 and RTX 5090). A
binary built for another architecture does not run on Blackwell. Full commands:
Phase 3.4 of [`UBUNTU_SERVER_FRESH_INSTALL.md`](UBUNTU_SERVER_FRESH_INSTALL.md).

**Why the commit is pinned:** the spawn command uses `--jinja`,
`--reasoning-format`, `--reasoning`, `--reasoning-budget`, `-cram`, `-to`,
`--no-webui`, `--fit`, `-np`, `--no-context-shift`, and `--mmproj`. Older
checkouts reject `--fit`, `-cram`, or `--reasoning`.

**Override:** `LLAMA_SERVER_BIN` (full path to the binary) and `AI_TOOLS_BASE`
(the tools root). Set consistently across start scripts and systemd units.

### Blender

- **Version:** 4.5.9 LTS, the build of blender.org, fetched and checked by `download_blender.sh` (pinned by version and SHA-256)
- **License:** GPL; a program of its own, started as a process (`devserver/my_app/services/blender_service.py`, `scene3d_blender.py`)
- **Where it lives:** `<repo>/blender/`; without it the platform takes `/usr/bin/blender`; `BLENDER_PATH` names another
- **Used for:** previews of 3D objects, the library of the flow's 3D window (`download_scene3d_library.sh`), rendering its scene and saving it as a Blender file

### Where Every Pin Lives

| Pinned in | Covers |
|-----------|--------|
| `requirements.txt` | Main Python dependencies of the DevServer and GPU service (`diffusers==0.37.1`, `transformers==4.57.6`, `spacy==3.8.11`, etc.) |
| `deployment/requirements-torch.txt` | PyTorch nightly `cu130` stack for Python 3.13: `torch` `2.14.0.dev20260810+cu130`, `torchaudio` `2.11.0.dev20260811+cu130`, `torchvision` `0.29.0.dev20260811+cu130` (named by URL), and `torchao==0.15.0` (skips C++ extensions against the nightly — pytorch/ao#2919 — Python path runs cleanly) |
| `deployment/requirements-git.txt` | `sox==1.5.0` plus MMAudio, ImageBind, and PyTorchVideo at fixed commits for the platform venv (`heartlib` is installed into ComfyUI's venv by `install_comfyui_media_libs.sh` at `HEARTLIB_REF`) |
| `deployment/requirements-spacy.txt` | SpaCy NER model wheels (`de_core_news_lg` 3.8.0, `xx_ent_wiki_sm` 3.8.0) |
| `comfyui_nodes/ai4artsed_comfyui/constraints.txt` | Full pip constraints for ComfyUI's venv (`torch==2.15.0`, `torchvision==0.29.2`, `torchaudio==2.11.1`, `transformers==5.17.0`, `accelerate==1.16.0`, etc.) |
| `comfyui_nodes/ai4artsed_comfyui/requirements.txt` | Direct requirements of the platform's ComfyUI nodes (`transformers==5.17.0`, `kernels`, `torchao`, `fla-core`; Hunyuan3D fails on `transformers` 5.24.1) |
| `install_comfyui_media_libs.sh` | ComfyUI's venv: pinned commits of `heartlib`, MMAudio, ImageBind, `stable-audio-tools`, and Hunyuan3D-2 (`custom_rasterizer`), plus `hy3dgen==2.0.2` |
| `download_blender.sh` | Blender 4.5.9 LTS (version and SHA-256) |
| `devserver/config/knowledge_embedding.json` | Local CPU-only INT8 ONNX embedding model for hybrid knowledge-library search (`Snowflake/snowflake-arctic-embed-m-v2.0`, revision `95c2741480856aa9666782eb4afe11959938017f`) |
| `public/ai4artsed-frontend/package-lock.json` | Exact frontend dependency tree (`npm ci`) |
| `dlbackend/ComfyUI/` (git checkout, pinned to v0.44.2, commit e6515b16) | ComfyUI backend + custom nodes; the installed state is whatever `git -C dlbackend/ComfyUI log -1` reports. Pinned since 2026-11-10: the local language models Qwen 3.5 and 3.8 run on ComfyUI's own implementation (`comfy/text_encoders/qwen35.py`), and the node reads their tokens along through the stop list of ComfyUI's two decode loops (`comfyui_nodes/ai4artsed_comfyui/_comfy_llm.py`, `PINNED_COMFYUI`). Before moving to another release, run `devserver/tests/test_comfy_llm_stop_watch.py` against it, then change this row and `PINNED_COMFYUI` together. Floor: v0.41.0, the first release that loads FLUX 3 (`output_image_flux3`). Since v0.38.0 ComfyUI's `requirements.txt` no longer lists `torchaudio`; install it next to it (see `UBUNTU_SERVER_FRESH_INSTALL.md`, Phase 5) |

---

## ComfyUI Custom Nodes

### `ai4artsed_comfyui`

- **Source:** this repository, `comfyui_nodes/ai4artsed_comfyui/`
- **License:** EUPL-1.2
- **Required:** Yes (local LLM/VLM, media stations, Prompt Interception, fusion, and safety nodes)
- **Installation:** linked into `dlbackend/ComfyUI/custom_nodes/` by `./install_comfyui_nodes.sh` (never cloned separately). No third-party custom node repositories are installed; the LTX video workflow uses ComfyUI's built-in nodes. See [`COMFYUI_NODES_HELPER.md`](COMFYUI_NODES_HELPER.md).

---

## AI Models and External Cloud Providers

- **Local models and checkpoints:** see [`MODELS_REQUIRED.md`](MODELS_REQUIRED.md) (single source of truth for ComfyUI checkpoints, local LLM/VLM snapshots, media stations, speech synthesis, Latent Text Lab, safety classifier, and hybrid-search embeddings).
- **External cloud LLM providers:** configured in `devserver/config/llm_providers.json` (7 providers: Mistral AI EU, IONOS, Mammouth AI, OpenRouter EU, Anthropic, OpenAI, AWS Bedrock) with default role presets in `devserver/hardware_matrix.defaults.json`. API key setup and GDPR notes: [`UBUNTU_SERVER_FRESH_INSTALL.md`](UBUNTU_SERVER_FRESH_INSTALL.md), Phase 7.A.2, and [`MODELS_REQUIRED.md`](MODELS_REQUIRED.md), Section 7.

---

## System Runtime Summary

- **OS:** Ubuntu 26.04 LTS Server or Ubuntu 26.10
- **Node.js:** `^20.19.0 || >=22.12.0` (`nodejs` and `npm` from Ubuntu; 26.04 ships Node 22, 26.10 ships Node 24)
- **GPU / Driver / CUDA:** NVIDIA Blackwell (`sm_120`), open driver 580+, CUDA Toolkit 13.3 (`nvcc` for `llama-server` and `custom_rasterizer`; PyTorch brings its own `cu130` runtime)
- **System packages:** build tools, Cairo/Pango dev headers, `ffmpeg`, the libraries Blender starts with, `espeak-ng`, `poppler-utils` — full list in [`UBUNTU_SERVER_FRESH_INSTALL.md`](UBUNTU_SERVER_FRESH_INSTALL.md), Phase 1.2, and [`SYSTEM_REQUIREMENTS.md`](SYSTEM_REQUIREMENTS.md)

---

## Version Verification Commands

Run from the repository root (`~/ai/atelier`):

```bash
# Platform Python venv
./venv/bin/python --version
./venv/bin/python -m pip list | grep -E "^(Flask|waitress|weasyprint|diffusers|transformers|spacy|torch)\b"

# ComfyUI Python venv
./dlbackend/ComfyUI/venv/bin/python -m pip show torch torchaudio transformers kernels | grep -E "^(Name|Version)"

# Node.js / Frontend
node --version
npm --version
(cd public/ai4artsed-frontend && npm list --depth=0 vue vite typescript pinia)

# llama.cpp / llama-server
llama.cpp/build/bin/llama-server --version
git -C llama.cpp rev-parse --short HEAD

# ComfyUI
git -C dlbackend/ComfyUI describe --tags --always
git -C dlbackend/ComfyUI log -1 --format="%h %cd" --date=short

# NVIDIA & CUDA toolkit
nvidia-smi --query-gpu=name,driver_version,compute_cap --format=csv,noheader
/usr/local/cuda-13.3/bin/nvcc --version | tail -2

# Custom nodes link
ls -la dlbackend/ComfyUI/custom_nodes/
```

---

## Port Usage

| Port | Service | Purpose |
|------|---------|---------|
| 17801 | Backend (DevServer) | Flask application (production) |
| 17811 / 17812 | DevServer machine listener | GPU leases and chat proxy for platform services (public port + 10, loopback only) |
| 17803 | GPU Service | Safety classifier host, Diffusers pipelines, GPU monitoring (loopback only) |
| 17804 | ComfyUI | Generation workflows, local LLM/VLM, media stations (loopback only) |
| 17805 | VoxCPM2 worker | Speech synthesis worker, started on demand (loopback only) |
| 17820–17859 | `llama-server` children | Supervised child processes (`shieldstral:3b`, loopback only) |
| 17802 | Backend (DevServer) | Flask application (development) |
| 5173 | Frontend | Vite dev server (development only) |

---

## Update Strategy

```bash
cd ~/ai/atelier
./update.sh
```

`update.sh` runs a fast-forward pull, updates both Python environments and the
frontend lockfile build, restarts existing systemd units, and verifies health.
Full details and manual update triggers (including manual kernel and NVIDIA
driver updates): [`UBUNTU_SERVER_FRESH_INSTALL.md`](UBUNTU_SERVER_FRESH_INSTALL.md),
"Updating an installation".

---

## License Information

### AI4ArtsEd Components
- **Platform (this repository):** [LICENSE.md](../../LICENSE.md)
- **ComfyUI node package (`comfyui_nodes/ai4artsed_comfyui/`):** EUPL-1.2

### Third-Party Components
- **ComfyUI:** GPL-3.0
- **llama.cpp:** MIT
- **Vue.js:** MIT
- **Flask:** BSD-3-Clause
- **Third-party assets and models:** [THIRD_PARTY_LICENSES.md](../../THIRD_PARTY_LICENSES.md)

---

## Documentation

- **Installation Guide:** [UBUNTU_SERVER_FRESH_INSTALL.md](UBUNTU_SERVER_FRESH_INSTALL.md)
- **System Requirements:** [SYSTEM_REQUIREMENTS.md](SYSTEM_REQUIREMENTS.md)
- **Model Requirements:** [MODELS_REQUIRED.md](MODELS_REQUIRED.md)
- **ComfyUI Nodes Helper:** [COMFYUI_NODES_HELPER.md](COMFYUI_NODES_HELPER.md)

---

**Last Updated:** 2026-12-07
