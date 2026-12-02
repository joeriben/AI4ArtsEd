# AI4ArtsEd DevServer - Software Versions Reference

Quick reference for all software versions and repository URLs used in AI4ArtsEd DevServer.

## Core Application

### Backend (Python/Flask)
Pinned in `requirements.txt`:
- **Python:** 3.13 (`setup.sh` creates the venv with `python3.13`; the PyTorch wheels of
  `deployment/requirements-torch.txt` are built for 3.13 only)
- **Flask:** 3.1.1
- **Flask-CORS:** 6.0.1
- **Flask-Compress:** 1.17
- **waitress:** 3.0.2 (WSGI server)
- **requests:** 2.32.4
- **aiohttp:** 3.12.13
- **weasyprint:** 65.1 (PDF export)
- **python-docx:** 1.2.0 (DOCX export)

---

### Frontend (Vue/TypeScript)
Ranges in `public/ai4artsed-frontend/package.json`; `package-lock.json` fixes the
installed versions, and `npm ci` installs exactly those.
- **Vue.js:** 3.5.22 (Composition API)
- **Vite:** 7.1.11 (Build tool)
- **TypeScript:** 5.9.0
- **Pinia:** 3.0.3 (State management)
- **Vue Router:** 4.6.3
- **Vue i18n:** 9.14.5 (Internationalization)
- **Axios:** 1.13.2 (HTTP client)
- **Vitest:** 3.2.4 (Testing)
- **Playwright:** 1.56.1 (E2E testing)

**Location:** `public/ai4artsed-frontend/`

---

## External Services

### llama.cpp / `llama-server` (Local LLM/VLM inference)

The GPU Service runs every LLM and VLM call in a supervised `llama-server` child
process (`LLM_ENGINE=child`, the default in `gpu_service/config.py`). The binary is
built from a pinned clone on the machine itself; no wheel and no package manager
provides it.

| Component | Pinned version / commit | Where it lives | How it is checked |
|-----------|-------------------------|----------------|-------------------|
| llama.cpp / `llama-server` | commit `59d8402` (2026-03-27), from `https://github.com/ggml-org/llama.cpp.git` | `<AI_TOOLS_BASE>/llama.cpp/`, binary at `build/bin/llama-server`. `AI_TOOLS_BASE` defaults to the repo root, so: `<repo>/llama.cpp/build/bin/llama-server` | `llama-server --version` prints `version: 1 (59d8402)`; `check_prerequisites.sh` runs the configured binary and compares the commit |

**Build:** CUDA, `Release`, target `llama-server`, and
`-DCMAKE_CUDA_ARCHITECTURES=120` (Blackwell — RTX PRO 6000 and RTX 5090, the two cards
the platform runs). A binary built for one architecture does not run on another. Full
commands: Phase 3.4 of
[`UBUNTU_SERVER_FRESH_INSTALL.md`](UBUNTU_SERVER_FRESH_INSTALL.md).

**Why the commit is pinned:** the spawn line uses `--jinja`, `--reasoning-format`,
`--reasoning`, `--reasoning-budget`, `-cram`, `-to`, `--no-webui`, `--fit`, `-np`,
`--no-context-shift` and `--mmproj`. All are present in `59d8402`; older checkouts
reject `--fit` and `-cram`, and `--reasoning` (the on/off switch, as against
`--reasoning-budget`, which only sizes the thinking) is newer still.

**Override:** `LLAMA_SERVER_BIN` (full path to the binary) and `AI_TOOLS_BASE` (the
tools root). Set consistently for every entry point — start scripts and systemd units
alike.

### Where the other pins live

| Pinned in | Covers |
|-----------|--------|
| `requirements.txt` | Main Python dependencies (`llama-cpp-python` is not among them: it is installed by hand, only for `LLM_ENGINE=inprocess`, installation guide 3.4) |
| `deployment/requirements-torch.txt` | PyTorch nightly `cu130` stack for Python 3.13: torch `dev20260810`, torchaudio and torchvision `dev20260811`, named by URL (the file's notes say why) |
| `deployment/requirements-git.txt` | mmaudio / imagebind / pytorchvideo commits of the DevServer's venv (heartlib is not installed from it; its commit is `HEARTLIB_REF` in `install_comfyui_media_libs.sh`) |
| `comfyui_nodes/ai4artsed_comfyui/requirements.txt` | ComfyUI's venv: `transformers==5.17.0` (Hunyuan3D fails on 5.24.1; the file says why), `kernels`, `torchao`, `fla-core` |
| `torchao==0.15.0` (in `deployment/requirements-torch.txt`) | Against the torch nightly it prints that it skips its C++ extensions (pytorch/ao#2919); its Python code runs, and the notice needs no action |
| `install_comfyui_media_libs.sh` | ComfyUI's venv: the commits of heartlib, MMAudio, ImageBind, stable-audio-tools and Hunyuan3D-2 (`custom_rasterizer`), `hy3dgen==2.0.2` |
| `deployment/requirements-spacy.txt` | SpaCy NER model wheels |
| `public/ai4artsed-frontend/package-lock.json` | Frontend dependency tree |
| `dlbackend/ComfyUI/` (git checkout, pinned to v0.44.2, commit e6515b16) | ComfyUI backend + custom nodes; the installed state is whatever `git -C dlbackend/ComfyUI log -1` reports. Pinned since 2026-11-10: the local language models Qwen 3.5 and 3.8 run on ComfyUI's own implementation (`comfy/text_encoders/qwen35.py`), and the node reads their tokens along through the stop list of ComfyUI's two decode loops (`comfyui_nodes/ai4artsed_comfyui/_comfy_llm.py`, `PINNED_COMFYUI`). Before moving to another release, run `devserver/tests/test_comfy_llm_stop_watch.py` against it, then change this row and `PINNED_COMFYUI` together. Floor: v0.41.0, the first release that loads FLUX 3 (`output_image_flux3`). Since v0.38.0 ComfyUI's `requirements.txt` no longer lists `torchaudio`; install it next to it (see `UBUNTU_SERVER_FRESH_INSTALL.md`, Phase 5) |

---

## ComfyUI Custom Nodes

### 1. ai4artsed_comfyui
**Purpose:** Custom pedagogical nodes for AI4ArtsEd workflows

- **Repository:** this repository, `comfyui_nodes/ai4artsed_comfyui/` (forked on 2026-09-12 from https://github.com/joeriben/ai4artsed_comfyui_nodes, which stays a ComfyUI-only package)
- **Version:** 0.7
- **License:** EUPL-1.2
- **Author:** Prof. Dr. Benjamin Jörissen
- **Required:** Yes (core functionality)

**Nodes Provided:**
- `ai4artsed_openrouter_key` - Secure API key management
- `ai4artsed_t5_clip_fusion` - Conditioning blending
- `ai4artsed_prompt_interception` - Prompt Interception via an LLM
- `ai4artsed_switch_promptsafety` - Safety filters
- `ai4artsed_image_analysis` - Vision LLM analysis
- Additional text/random generators

**Dependencies:**
- `requests`

**Installation:** linked from this repository by `install_comfyui_nodes.sh`
(step 1/2), never cloned. API keys come from the DevServer's key directory
(`devserver/openrouter.key`); the package keeps none of its own.

---

### Other custom nodes
`install_comfyui_nodes.sh` installs no other package. The platform's LTX chunk
(`devserver/schemas/chunks/output_video_ltx.json`) uses ComfyUI's own nodes.

---

## AI Models

### Stable Diffusion 3.5 Large
- **Source:** https://huggingface.co/stabilityai/stable-diffusion-3.5-large
- **Model File:** `sd3.5_large.safetensors` (15.9GB)
- **License:** Stability AI Community License

### CLIP Text Encoders
- **clip_g.safetensors** (1.3GB)
  - Source: https://huggingface.co/stabilityai/stable-diffusion-3.5-large
- **t5xxl_fp16.safetensors** (9.8GB)
  - Source: https://huggingface.co/comfyanonymous/flux_text_encoders
  - Used by: SD3.5 (the Diffusers path loaded text_encoder_3 in float16)
- **t5xxl_enconly.safetensors** (4.6GB)
  - Source: https://huggingface.co/stabilityai/stable-diffusion-3.5-large
  - Used by: LTX-Video (the same 220 encoder tensors in F8_E4M3)

### LTX-Video
- **Source:** https://huggingface.co/Lightricks/LTX-Video
- **Model File:** `ltxv-13b-0.9.7-distilled-fp8.safetensors` (14.8GB)
- **Version:** 0.9.7 (distilled, FP8 quantized)
- **License:** Apache 2.0

---

## System Requirements

### Operating System
- **Ubuntu 26.04 LTS Server**, the target of the installation guide
- **Ubuntu 26.10**, with Python 3.13 from uv (installation guide, 1.2)

### Node.js
- **Required Version:** v20.19.0+ OR v22.12.0+ (`engines` in `package.json`); Ubuntu's
  own `nodejs` package meets it (26.04: Node 22.22, 26.10: Node 24.19)
- **npm:** the version of Ubuntu's `npm` package (26.10: npm 11.16). `package-lock.json`
  has `lockfileVersion` 3, which npm 7 and later read.

### NVIDIA Drivers and CUDA
- **Driver Version:** NVIDIA's open driver 580 or later (Blackwell and CUDA 13)
- **CUDA toolkit:** 13.3, for `nvcc` only: it compiles `llama-server` and Hunyuan3D's
  `custom_rasterizer`. PyTorch brings its own CUDA runtime (`cu130` wheels in the
  DevServer's venv).
- **GPU:** NVIDIA Blackwell, compute capability 12.0 (`sm_120`) — RTX PRO 6000
  Blackwell or RTX 5090. Earlier architectures are out of the current deployment.

---

## Build Tools

### Python Build Dependencies (Ubuntu/Debian)
```
build-essential
libcairo2-dev
libpango1.0-dev
libjpeg-dev
libgif-dev
libgirepository1.0-dev
```

---

## Version Verification Commands

```bash
# Python
python3 --version
pip list | grep -E "Flask|waitress|weasyprint"

# Node.js / Frontend
node --version
npm --version
cd public/ai4artsed-frontend && npm list vue vite pinia

# llama.cpp / llama-server (from the repo root)
llama.cpp/build/bin/llama-server --version
git -C llama.cpp rev-parse --short HEAD

# ComfyUI (from the repo root)
git -C dlbackend/ComfyUI log -1 --format="%h %cd" --date=short

# NVIDIA
nvidia-smi
nvidia-smi | grep "CUDA Version"
/usr/local/cuda-13.3/bin/nvcc --version

# Custom Nodes
ls -la dlbackend/ComfyUI/custom_nodes/
```

---

## API Services (External)

### OpenRouter
- **Website:** https://openrouter.ai
- **API Docs:** https://openrouter.ai/docs
- **Get API Key:** https://openrouter.ai/keys
- **Cost:** Pay-per-use, ~$0.001-0.01 per request

**Models Used:**
- `anthropic/claude-haiku-4.5` - Fast, cheap ($0.003/1M tokens)
- `anthropic/claude-sonnet-4.5` - High-quality ($0.03/1M tokens)
- `google/gemini-2.5-flash-lite` - Very fast, multimodal
- `mistralai/mistral-nemo` - Alternative fast model

### OpenAI (Optional)
- **Website:** https://platform.openai.com
- **Get API Key:** https://platform.openai.com/api-keys
- **Only needed for:** GPT-Image-1 or DALL-E output configs (not default)

---

## Port Usage

| Port | Service | Purpose |
|------|---------|---------|
| 17811 / 17812 | DevServer machine listener | Lease, chat-proxy and chat-model calls of the platform's own services (public port + 10, loopback only) |
| 17820–17859 | llama-server children | One process per loaded LLM/VLM alias (GPU service port + 17, 40 ports, loopback only) |
| 17803 | GPU Service | Local LLM/VLM and media inference |
| 17804 | ComfyUI | Advanced workflows |
| 17801 | Backend | Flask application (production) |
| 17802 | Backend | Flask application (development) |
| 5173 | Frontend | Vite dev server (development only) |

---

## Update Strategy

### Application Updates
```bash
cd <repo root>
./update.sh
```

`update.sh` pulls the branch itself (fast-forward only); what it does in which order is
in [UBUNTU_SERVER_FRESH_INSTALL.md](UBUNTU_SERVER_FRESH_INSTALL.md), Updating an
Installation.

---

## License Information

### AI4ArtsEd Components
- **Platform (this repository):** own license, [LICENSE.md](../../LICENSE.md)
- **ComfyUI node package (`comfyui_nodes/ai4artsed_comfyui/`):** EUPL-1.2

### Third-Party Components
- **ComfyUI:** GPL-3.0
- **llama.cpp:** MIT License
- **Vue.js:** MIT License
- **Flask:** BSD-3-Clause
- **LTX-Video:** Apache 2.0
- **Stable Diffusion 3.5:** Stability AI Community License

---

## Documentation

- **Installation Guide:** [UBUNTU_SERVER_FRESH_INSTALL.md](UBUNTU_SERVER_FRESH_INSTALL.md)
- **System Requirements:** [SYSTEM_REQUIREMENTS.md](SYSTEM_REQUIREMENTS.md)
- **Model Requirements:** [MODELS_REQUIRED.md](MODELS_REQUIRED.md)

---

**Last Updated:** 2026-11-30
**Documentation Version:** 1.0.2
