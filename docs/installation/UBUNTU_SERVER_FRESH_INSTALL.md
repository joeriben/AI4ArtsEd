# AI4ArtsEd — Fresh Install on Ubuntu 26.04 LTS Server (Headless)

**Status**: Canonical installation guide (Mai 2026; corrected 2026-11-29 after the
installation of ai4artsed03 on Ubuntu 26.10).

**Hardware**: NVIDIA Blackwell (compute capability 12.0, `sm_120`) — RTX PRO 6000
Blackwell or RTX 5090. Earlier architectures are out of the current deployment: the
platform is built, tested and run on `sm_120` only. `nvidia-smi
--query-gpu=compute_cap --format=csv,noheader` must print `12.0` before anything below
is worth starting; `./check_prerequisites.sh` checks it too.

The two supported cards differ in VRAM by a wide margin, and that difference — not the
architecture — decides which output configs fit (Phase 7).

**Audience**: A coding agent (or operator) performing the install via SSH on a freshly
installed Ubuntu 26.04 LTS Server (no desktop).

**Two paths covered**:
- **A — Fresh install**: First-time setup. Models are downloaded from HuggingFace,
  API keys are obtained from the respective providers, configuration is built from
  scratch.
- **B — Migration**: Replacing an existing production server. Models, configuration,
  API keys and the operator's knowledge library are copied from the old server via rsync (on the public research
  instance also the cloudflared credentials, see the Appendix).

Both paths share Phases 1–3, 5, 6, 8 (services). They diverge in Phase 0 (migration
only), Phase 4 (models), and Phase 7 (configuration + API keys).

Phase 4 has a third way to the models, **C — Installation medium**: a disk filled with
`./transfer_models.sh fill` on a server that has them. It also carries the ComfyUI and
heartlib checkouts the models were installed with, so on this path neither is cloned
(Phase 3.5, step 4.0), and the restore runs directly after Phase 2. It carries the
repository as a git bundle, which Phase 2 clones, and, after `./transfer_models.sh iso`,
the Ubuntu Server ISO of Phase 1.1; after `sudo ./transfer_models.sh boot`, the server
starts the installer of that ISO from the medium itself. Configuration and API keys then
follow Path A or B in Phase 7.

**Network**: the platform is a local system. It runs in the institution's own LAN and
WLAN, and the devices there open it at the server's address (Phase 8.2). No Cloudflare
account, tunnel or public hostname is part of an installation. The Cloudflare tunnel
in the Appendix belongs to the public research instance in Erlangen only. Admin access
to the server is SSH inside the same network.

---

## Architecture Overview (verify before installing)

| Component       | Port      | Process                       | Started by                                  |
|-----------------|-----------|-------------------------------|---------------------------------------------|
| DevServer       | 17801     | `devserver/server.py`         | `ai4artsed-backend.service` (systemd)       |
| GPU Service     | 17803     | `gpu_service/server.py`       | `ai4artsed-gpu.service` (systemd)           |
| ComfyUI         | 17804     | `dlbackend/ComfyUI/main.py`   | Auto-started by DevServer on first request  |
| Cloudflared     | —         | research instance only        | see Appendix; not part of an installation   |
| Frontend (Vite) | dev only  | n/a in prod                   | In prod, built `dist/` is served by backend |

**LLM inference**: the local language and image-reading models run inside ComfyUI, one
prompt of the platform's node `ai4artsed_local_llm` per call, from safetensors snapshots
under `dlbackend/ComfyUI/models/llm/` (stage 3 of the move to ComfyUI,
`MODELS_REQUIRED.md` section 1). The safety classifier `shieldstral:3b` runs in the GPU
Service instead, as a supervised `llama-server` child process (`LLM_ENGINE=child`, the
default). The binary is built from a pinned llama.cpp clone in Phase 3.4 — it is not
installed by pip. The older in-process `llama-cpp-python` engine stays selectable with
`LLM_ENGINE=inprocess` and reads the same GGUF store. Ollama is **dead code** — do not
install.

**Single-directory layout**: one repo directory holds everything. The historical
`/opt/ai4artsed/` two-directory split (dev + prod) is abolished. Production mode is
selected by environment variable (`PORT=17801`), not by a separate directory.

**Nested-tools layout** (commit `f0519bd1`, 2026-05-18): the external AI tools are
**nested inside the repo root**, the same convention as `dlbackend/ComfyUI`. They are
**not** siblings of the repo. Seven nested tool directories plus the venv live
directly under the repo root:

```
<repo root>/                      (e.g. ~/AI4ArtsEd  — the cloned git repo)
├── venv/                         Python virtual environment (gitignored)
├── dlbackend/ComfyUI/            ComfyUI backend + its models/ tree
├── heartlib/                     HeartMuLa: git clone + ckpt/ checkpoint dir
├── llama.cpp/                    llama.cpp clone + build/bin/llama-server
├── llama-server-models/          LLM/VLM GGUF files
├── MMAudio/                      MMAudio repo (video-to-audio)
├── kohya_ss_new/                 LoRA training workspace
└── triton_models/                Triton model repository
```

These seven dirs are listed in `.gitignore` so the upstream trees / large model stores
are never accidentally committed. `MMAudio`, `kohya_ss_new` and `triton_models` are
created on demand by the steps / services that use them; `heartlib`, `dlbackend`,
`llama.cpp` and `llama-server-models` are cloned/created during install. The
`llama.cpp` rule is written `/llama.cpp` without a trailing slash, so it also covers
the case where a dev box puts a symlink there instead of a clone.

**`AI_TOOLS_BASE`** is the single environment variable that locates these tools. Both
services (`devserver/config.py`, `gpu_service/config.py`) derive `_SERVER_BASE` from
their own `__file__` and **default `_AI_TOOLS_BASE` to the repo root** — so the nested
layout works with **no env var set**. Override `AI_TOOLS_BASE` only when the tools must
live elsewhere (a separate storage partition, or a dev box that deliberately keeps them
as siblings — see Phase 2). When set, it cascades to `MMAUDIO_REPO`, `KOHYA_DIR`
and the GGUF `MODEL_DIR`.

**Stores below the repo root** (since 2026-11-24): what the installation downloads,
builds and records lies below the repo root too, in folders `.gitignore` keeps out of
the repository. Nothing is written to the home folder of the user who runs the platform.
`_paths.sh` sets the defaults for every start, download and transfer script;
`INSTALL_ENV_DEFAULTS` in `devserver/config.py` and `gpu_service/config.py` sets the same
for the systemd units, which start `server.py` without those scripts;
`devserver/tests/test_install_paths.py` holds the three to one layout. A variable that is
already set keeps its value, so a store can be put on another partition.

| Below the repo root | Holds | Set elsewhere with |
|---|---|---|
| `huggingface/` | Hugging Face hub cache and the login token | `HF_HOME`, `HF_HUB_CACHE` |
| `piper/`, `voxcpm/` | Piper (venv, `models/`) and VoxCPM | `PIPER_HOME`, `VOXCPM_HOME` |
| `venvs/knowledge/` | venv of the knowledge ingest | `KNOWLEDGE_INGEST_PYTHON` |
| `knowledge_source/`, `knowledge_work/` | input and work folder of the knowledge ingest | `AI4ARTSED_KNOWLEDGE_SOURCE_ROOT`, `AI4ARTSED_KNOWLEDGE_WORK_ROOT` |
| `resources/password_blocklist.txt` | password blocklist | `AI4ARTSED_PASSWORD_BLOCKLIST` |
| `cache/u2net/`, `cache/torch/`, `cache/triton/` | rembg weights, torch.hub, compiled kernels | `U2NET_HOME`, `TORCH_HOME`, `PYTORCH_KERNEL_CACHE_PATH`, `TRITON_CACHE_DIR` |
| `cache/supertonic/<model>/` | Supertonic weights | `SUPERTONIC_MODEL_DIR` |
| `run/` | child registry `gpu-service-<port>/`, `gpu_model_stats.json`, `gate_model_stats.json` | `LLM_CHILD_STATE_DIR`, `GPU_MODEL_STATS_PATH`, `GATE_MODEL_STATS_PATH` |
| `logs/protocols/` | protocols of the start scripts (`_record.sh`) | — |

`hf auth login` writes the token to `$HF_HOME/token`. Run it in the repo root after
`source ./_paths.sh`; in a shell without it the token lands in
`~/.cache/huggingface/token`, where neither the download scripts nor the services look.

---

## Phase 0 — Prepare the Old Server (Migration only — skip for fresh install)

Run on the **existing production server** (the one being replaced):

```bash
# 1. Inventory of API key files (do NOT commit these)
ls -la ~/ai/ai4artsed_development/devserver/*.key

# 2. Snapshot user_settings.json (in case of accidental change)
cp ~/ai/ai4artsed_development/devserver/user_settings.json /tmp/user_settings.json.backup

# 3. List ComfyUI custom_nodes (for verification after migration)
ls ~/ai/ai4artsed_development/dlbackend/ComfyUI/custom_nodes/

# 4. Confirm current model directory sizes (so rsync progress is meaningful).
#    Adjust paths if the old server used the pre-f0519bd1 siblings layout
#    (~/ai/heartlib, ~/ai/llama-server-models as siblings of the repo). An old
#    server installed before 2026-11-24 keeps its hub cache in
#    ~/.cache/huggingface/hub/ instead of huggingface/hub/ below the repo.
du -sh ~/ai/ai4artsed_development/llama-server-models/ \
       ~/ai/ai4artsed_development/dlbackend/ComfyUI/models/ \
       ~/ai/ai4artsed_development/heartlib/ckpt/ \
       ~/ai/ai4artsed_development/huggingface/hub/
```

Decisions to make:
- **Server address**: the new server takes over the old one's fixed address in the
  institution's network (Phase 1.1), so the devices find the platform where they did.
  On the public research instance, the tunnel moves with it (Appendix, Path B).
- **Linux username on the new server**: matching the old server's username avoids
  rewriting absolute paths in `user_settings.json` and systemd units. Otherwise, plan
  to update absolute paths after Phase 4.

---

## Phase 1 — Ubuntu Base System

### 1.1 Install Ubuntu 26.04 LTS Server

**Path C** (installation medium): `ubuntu/` on the medium holds the Server ISO with
Ubuntu's `SHA256SUMS` and its signature. After `sudo ./transfer_models.sh boot` (Phase 4,
Path C), the server starts the installer from the medium: select the medium in the boot
menu of the firmware (on many mainboards F11, F12 or F8 during the start); Secure Boot can
stay on. The installer lists the medium as a local disk to install to, and under "Use an
entire disk" it may have selected the medium in advance. Select the server's internal disk
there: installing to the medium erases it. Without `boot`, `README.md` on the medium says
how to write the ISO to a USB stick.

Install the **Server edition** (no desktop). During the installer:
- Enable OpenSSH server.
- Create a regular Linux user. **For migrations**: use the same username as on the
  old server so absolute paths in `user_settings.json` and systemd units resolve
  unchanged.
- Give the server a fixed address in the institution's network: a DHCP reservation in
  the router (preferred, the router keeps the list of addresses) or a static IP. The
  devices open the platform at this address (Phase 8.2), and SSH uses it too. An
  address the router hands out anew can change after a restart, and the devices then
  no longer find the platform at the address they have.

### 1.2 Update + system packages

```bash
sudo apt update && sudo apt upgrade -y

# Ubuntu 26.04 has no python3.13 package; the deadsnakes PPA has it for 26.04
# (resolute), with -venv and -dev. The torch wheels of 3.2 are built for 3.13.
sudo add-apt-repository -y ppa:deadsnakes/ppa
sudo apt update

sudo apt install -y \
    build-essential cmake ninja-build git rsync curl wget \
    libcairo2-dev libpango1.0-dev libjpeg-dev libgif-dev \
    libgirepository1.0-dev \
    ffmpeg blender \
    python3.13 python3.13-venv python3.13-dev python3-pip

# Headless Blender needs these even though no display is used (libpath resolution)
sudo apt install -y libxi6 libxrender1 libxfixes3
```

Verify:
```bash
python3.13 --version    # 3.13.x
blender -b --version    # runs in background mode
ffmpeg -version
```

Ubuntu 26.10 has no deadsnakes series. ai4artsed03 (26.10) took Python 3.13 from uv
(`uv python install 3.13`, CPython 3.13.18); `uv python find 3.13` prints the
interpreter to use where this guide writes `python3.13` (3.1, Phase 5, 8.5).

Ubuntu Server does not install `thermald`. If `systemctl is-active thermald`
reports `active` (desktop installs on Intel hardware do), disable it:
`sudo systemctl mask --now thermald`. What it does to the CPU is described in
SYSTEM_REQUIREMENTS.md, System Packages by OS → Fedora.

### 1.3 Node.js (for frontend build)

`public/ai4artsed-frontend/package.json` asks for Node `^20.19.0 || >=22.12.0`. Ubuntu's
own packages meet it: 26.04 has Node 22.22, 26.10 Node 24.19 (ai4artsed03).
```bash
sudo apt install -y nodejs npm
node --version    # v22.12 or later
```

### 1.4 NVIDIA driver + CUDA toolkit 13.3

**Driver requirement**: must support Blackwell (`sm_120`) and CUDA 13: NVIDIA's open
driver 580 or later (ai4artsed03: 580.178.04).

The toolkit is needed for compiling: its `nvcc` builds `llama-server` (3.4) and
Hunyuan3D's `custom_rasterizer` (Phase 5). PyTorch brings its own CUDA runtime. NVIDIA's
repository for 26.04 holds the toolkits 13.3, 13.4 and 13.5 and none before 13.3
(2026-11-29); the `nvcc` of 13.0 does not build on 26.04 anyway (3.4).

```bash
wget https://developer.download.nvidia.com/compute/cuda/repos/ubuntu2604/x86_64/cuda-keyring_1.1-1_all.deb
sudo dpkg -i cuda-keyring_1.1-1_all.deb
sudo apt update
sudo apt install -y cuda-toolkit-13-3 nvidia-open
```

On Ubuntu 26.10, Ubuntu's own multiverse has the toolkit as `cuda-toolkit-13` (13.3.1 on
ai4artsed03), without NVIDIA's repository.

`nvcc` lies in `/usr/local/cuda-13.3/bin/` and is not on the `PATH`; 3.4 names it in
`CUDACXX`, Phase 5 in `CUDA_HOME`.

Verify:
```bash
nvidia-smi                                  # shows the installed Blackwell card
/usr/local/cuda-13.3/bin/nvcc --version     # release 13.3
```

Reboot if the driver was freshly installed.

### 1.5 cuDNN

No step: the PyTorch wheels of 3.2 and Phase 5 bring cuDNN as a pip dependency
(`nvidia-cudnn-cu13`).

### 1.6 Firewall (optional but recommended)

Open SSH and the platform port to the institution's own network and nothing else.
The backend listens on all interfaces (`HOST = "0.0.0.0"` in `devserver/config.py`);
GPU service (17803), ComfyUI (17804) and the `llama-server` children stay closed.
Replace `192.168.178.0/24` with the institution's subnet (`ip -4 -br addr` shows it);
where LAN and WLAN are separate subnets, add a rule pair for each.
```bash
sudo apt install -y ufw
sudo ufw default deny incoming
sudo ufw default allow outgoing
sudo ufw allow from 192.168.178.0/24 to any port 22 proto tcp      # SSH
sudo ufw allow from 192.168.178.0/24 to any port 17801 proto tcp   # platform
sudo ufw enable
```

---

## Phase 2 — Repository + Layout

The external AI tools are **nested inside the repo root** (commit `f0519bd1`), not
placed as siblings of it. Clone the repo, then create the nested tool directories
**inside** the clone.

```bash
mkdir -p ~/ai
cd ~/ai

git clone https://github.com/<org>/ai4artsed_development.git
cd ai4artsed_development
git checkout main      # production branch

# Nested tool directories live INSIDE the repo root (same convention as
# dlbackend/ComfyUI). llama.cpp is cloned and built in Phase 3.4; heartlib is
# cloned in Phase 3.5; llama-server-models is populated in Phase 4.
# MMAudio / kohya_ss_new / triton_models are created on demand by the steps
# and services that use them.
mkdir -p ./llama-server-models
```

**Path C** (installation medium): the clone comes from `repository.bundle` on the
medium instead of the net. The medium stays mounted for the restore in Phase 4.

```bash
lsblk -f                                         # the medium's partition and label
sudo mkdir -p /mnt/medium
sudo mount -o ro /dev/sdX2 /mnt/medium
mkdir -p ~/ai
cd ~/ai
git clone /mnt/medium/ai4artsed_models/repository.bundle ai4artsed_development
cd ai4artsed_development
git remote set-url origin https://github.com/<org>/ai4artsed_development.git   # the origin README.md on the medium names
git checkout main      # production branch
```

The bundle holds the branch the filling checkout was on, `main`, and the tags; `git pull`
updates the clone from origin afterwards. `README.md` on the medium says when `main` does
not yet contain the commit the stores were filled from.

**No commits on an installation.** The checkout only receives changes: it is updated with
`git pull --ff-only origin main`, nothing is committed in it, and no tracked file is edited
by hand. A fix found while installing goes into the repository on the development machine
and arrives here with the next pull. After a local commit on `main`, every
`git pull --ff-only` that brings new commits fails; a locally changed tracked file blocks
every pull that changes the same file.

Resulting layout (repo root = `~/ai/ai4artsed_development/`):
```
~/ai/ai4artsed_development/      (this repo, main branch — also the AI_TOOLS_BASE root)
├── venv/                        (created in Phase 3.1)
├── dlbackend/ComfyUI/           (ComfyUI backend, Phase 5)
├── heartlib/                    (cloned in Phase 3.5; ckpt/ populated in Phase 4)
├── llama.cpp/                   (cloned + CUDA-built in Phase 3.4)
├── llama-server-models/         (GGUF target — populated in Phase 4)
├── MMAudio/                     (created on demand by the MMAudio install / first use)
├── kohya_ss_new/                (created on demand by LoRA-training features)
└── triton_models/               (created on demand by the Triton model store)
```

All seven tool dirs are in `.gitignore`, so cloning the repo never drags in (or
commits) the large upstream trees.

### `AI_TOOLS_BASE` — when to set it

Both services default `_AI_TOOLS_BASE` to the **repo root** (`_SERVER_BASE`,
derived from each service's own `__file__`). With the nested layout above, the
install needs **no `AI_TOOLS_BASE` env var at all** — every downstream path
(`MMAUDIO_REPO`, `KOHYA_DIR`, `LLAMA_SERVER_BIN`, GGUF `MODEL_DIR`) resolves under
the repo automatically.

Set `AI_TOOLS_BASE` explicitly **only** when the tools must live outside the repo:

- **External storage partition** — models on a separate disk:
  `export AI_TOOLS_BASE=/mnt/models` and create the six tool dirs under that path
  instead of inside the repo.
- **Dev box keeping tools as siblings** — a developer machine that intentionally
  shares one tool tree across several repo checkouts. There, point `AI_TOOLS_BASE`
  at the shared parent, e.g. add to the dev start step (the dev-only Phase-4
  / `4_start_*` start scripts):
  `export AI_TOOLS_BASE=~/ai` so `heartlib`, `llama-server-models`, etc. are
  found one level above the repo. This is the only supported reason to revive the
  old "siblings of the repo" arrangement.

If `AI_TOOLS_BASE` is set, it must be exported **consistently** for every entry
point (manual start scripts AND systemd units) — a partial override silently
splits model paths. The current `install_systemd_services.sh` deliberately writes
**no** `Environment=AI_TOOLS_BASE` line, so the units inherit the repo-root
default; keep it that way unless you are deploying the external-partition variant.

---

## Phase 3 — Python venv + Dependencies

### 3.1 Create venv

```bash
cd ~/ai/ai4artsed_development
python3.13 -m venv venv

# Always use direct python path — pyenv may interfere with venv/bin/pip
./venv/bin/python -m pip install --upgrade pip
```

### 3.2 PyTorch nightly cu130 stack (must be first)

```bash
./venv/bin/python -m pip install -r deployment/requirements-torch.txt
```

**Critical**: install the torch stack from this file only. It names three nightly
wheels for Python 3.13 by URL: torch `2.14.0.dev20260810+cu130`, torchaudio and
torchvision from `dev20260811`, the closest builds of one generation the index offered
on 2026-10-09; the notes in the file say why the URLs and the two dates.

Verify:
```bash
./venv/bin/python -c "
import torch
assert 'cu130' in torch.__version__, f'Wrong CUDA variant: {torch.__version__}'
assert torch.cuda.is_available()
print(f'OK: {torch.__version__} on {torch.cuda.get_device_name(0)}')
"
```

### 3.3 Main requirements

```bash
./venv/bin/python -m pip install -r requirements.txt
```

Expected: ~200 packages, several minutes. Watch for build failures on `pymeshlab`,
`opencv-python` (missing system libs — should not happen given Phase 1.2).

`llama-cpp-python==0.3.19` has no wheel on PyPI; pip builds it from source, for the CPU
(3.4 says why that is enough). On Ubuntu 26.10 (OpenSSL 4.0) that build stops in
llama.cpp's vendored cpp-httplib (`const X509_NAME`); ai4artsed03 ran this step as
`CMAKE_ARGS="-DCMAKE_CXX_FLAGS=-fpermissive" ./venv/bin/python -m pip install -r requirements.txt`
(2026-11-26). Ubuntu 26.04 has OpenSSL 3.5.

### 3.4 llama.cpp / `llama-server` CUDA build (CRITICAL — the engine of the safety classifier)

The GPU Service runs the safety classifier `shieldstral:3b` in a supervised
`llama-server` child process (`LLM_ENGINE=child`, the default in
`gpu_service/config.py`); every other local language and image-reading model runs in
ComfyUI (Phase 4, 4.A.2). The binary comes from a llama.cpp clone built with CUDA on
this machine; no wheel and no package manager provides it. Without it, every check that
asks the classifier (prompts, images, person names) comes back without a verdict and
blocks the run.

**Upgrading an existing server**: this step is new. A machine installed before the
child engine has no `llama-server` at all, so the build has to happen there *before*
the code that defaults to `LLM_ENGINE=child` is deployed — and it has to happen on that
machine, because the binary is architecture-specific and cannot be copied from a box
that was built for another card.

**Pinned commit: `59d8402` (2026-03-27)** — recorded in
[`SOFTWARE_VERSIONS.md`](SOFTWARE_VERSIONS.md). The pin is load-bearing: the spawn line
passes `--jinja`, `--reasoning-format`, `--reasoning`, `--reasoning-budget`, `-cram`,
`-to`, `--no-webui`, `--fit`, `-np`, `--no-context-shift` and `--mmproj`, and an older
checkout rejects `--fit` and `-cram`.

Clone into the repo root (nested-tools layout, Phase 2 — `llama.cpp/` is gitignored):

```bash
git clone https://github.com/ggml-org/llama.cpp.git ~/ai/ai4artsed_development/llama.cpp
```

```bash
git -C ~/ai/ai4artsed_development/llama.cpp checkout 59d8402
```

Configure the build. `CMAKE_CUDA_ARCHITECTURES=120` is Blackwell, which is what the
platform runs. A binary built for one architecture does not run on another, so it
cannot be copied from a box that was built for a different card:

```bash
CUDACXX=/usr/local/cuda-13.3/bin/nvcc cmake -S ~/ai/ai4artsed_development/llama.cpp -B ~/ai/ai4artsed_development/llama.cpp/build -DCMAKE_BUILD_TYPE=Release -DGGML_CUDA=ON -DCMAKE_CUDA_ARCHITECTURES=120
```

```bash
cmake --build ~/ai/ai4artsed_development/llama.cpp/build --target llama-server -j "$(nproc)"
```

`CUDACXX` names the `nvcc` of 1.4, which is not on the `PATH`. On Ubuntu 26.04 (glibc
2.43) the `nvcc` of CUDA 13.0 stops in glibc's `mathcalls.h` with "exception
specification is incompatible with that of previous function \"rsqrt\"", and so does the
build of Hunyuan3D's `custom_rasterizer` (Phase 5, `install_comfyui_media_libs.sh`). The
`nvcc` of CUDA 13.2 builds both (seen on 2026-11-15), and so does that of 13.3
(ai4artsed03, Ubuntu 26.10, 2026-11-26).

On Ubuntu 26.10 (OpenSSL 4.0) the pinned commit stops in its vendored cpp-httplib
(`const X509_NAME`); ai4artsed03 added `-DCMAKE_CXX_FLAGS=-fpermissive` to the configure
line (2026-11-26). Ubuntu 26.04 has OpenSSL 3.5.

Verify — this is also what `check_prerequisites.sh` probes:

```bash
~/ai/ai4artsed_development/llama.cpp/build/bin/llama-server --version
```

Expected for the pinned commit: the hash `59d8402` in parentheses. The number before it
depends on the clone (ai4artsed03: `version: 8559 (59d840209)`).

**Where the binary is looked up**: `LLAMA_SERVER_BIN` defaults to
`<AI_TOOLS_BASE>/llama.cpp/build/bin/llama-server`, and `AI_TOOLS_BASE` defaults to the
repo root (Phase 2) — the path built above. Build elsewhere only together with the
external-partition variant, and then set `LLAMA_SERVER_BIN` to the binary. A dev box
that shares one llama.cpp tree across checkouts puts a symlink at the repo root
instead of a clone (this is what the Fedora dev box does):

```bash
ln -s <AI_TOOLS_BASE>/llama.cpp ~/ai/ai4artsed_development/llama.cpp
```

**Runtime paths that follow from this** (defaults are correct — listed so they are not
a surprise later): the children listen on loopback from `GPU_SERVICE_PORT + 7` upwards,
40 ports — 17810–17849 for the default 17803. The child registry `llm_children.json`
is written to `LLM_CHILD_STATE_DIR`, default `run/gpu-service-<port>/` below the repo
root, which `.gitignore` keeps out of the repository; it records PIDs and model paths of
this machine. Set to a relative path, `LLM_CHILD_STATE_DIR` keeps the GPU service from
starting the LLM engine.

**The `llama-cpp-python` leftover**: `requirements.txt` still pins
`llama-cpp-python==0.3.19`, installed by 3.3. It is needed **only** for the older
in-process engine (`LLM_ENGINE=inprocess`); whether the dependency is dropped is an open
decision. For `LLM_ENGINE=child` the CPU-only build from 3.3 is harmless and this step
can be skipped. If you intend to run or fall back to `inprocess`, force a CUDA build,
which replaces it:

```bash
./venv/bin/python -m pip uninstall -y llama-cpp-python
```

```bash
CMAKE_ARGS="-DGGML_CUDA=on" ./venv/bin/python -m pip install --no-binary llama-cpp-python llama-cpp-python==0.3.19
```

Verify `libggml-cuda.so` was built:
```bash
ls venv/lib/python3.13/site-packages/llama_cpp/lib/libggml-cuda.so
```

### 3.5 Git-based editable installs (heartlib, mmaudio, imagebind)

> Since stage 6 of the move to ComfyUI the media stations run on ComfyUI, so the same libraries have to be in
> ComfyUI's venv as well: `./install_comfyui_media_libs.sh` puts them there (pinned
> packages, the git commits below, Hunyuan3D's `custom_rasterizer`), and
> `install_comfyui_nodes.sh` runs it after linking the package. What follows fills
> the DevServer's venv, which the GPU service imports until stage 8.

`requirements-git.txt` installs MMAudio and ImageBind, which the GPU service imports,
PyTorchVideo, which ImageBind needs, and `sox`. heartlib is not in it: the package pins
its own torch, which would replace the nightly, so it goes in without its dependencies,
and pip takes no `--no-deps` on a line of a requirements file. No code of the DevServer
or the GPU service imports heartlib since stage 6. The clone at `<repo>/heartlib` is
what `install_comfyui_media_libs.sh` installs into ComfyUI's venv (Phase 5) when it is
there; without it, the script installs the pinned commit from GitHub.

> **Path C** (installation medium): the restore (Phase 4, Path C, run after Phase 2) has
> already put `heartlib/` in place, as the checkout of the machine that filled the medium, with its `.git`. Skip the
> `git clone` and the `git checkout` of step 1 and run the rest. The checkout on the
> development machine is not at the commit pinned below: on 2026-11-24 it stood at
> `ef0c33b`, a local commit on top of `adabcf5` that clamps the codec's token indices
> (`heartcodec/models/flow_matching.py`), and carried an uncommitted change in
> `pipelines/music_generation.py` that writes the WAV with `soundfile` instead of
> `torchaudio.save`. A medium filled there carries this state, and
> `install_comfyui_media_libs.sh` installs it into ComfyUI's venv, because it installs an
> existing `<repo>/heartlib` instead of the pin.

```bash
# 1. Clone heartlib INSIDE the repo root (nested-tools layout, Phase 2), at the
#    commit install_comfyui_media_libs.sh pins (HEARTLIB_REF); Phase 5 installs
#    this clone into ComfyUI's venv.
cd ~/ai/ai4artsed_development
git clone https://github.com/HeartMuLa/heartlib.git ./heartlib
git -C ./heartlib checkout adabcf5791926efd1a6c34b22cccd3f87d643c13

# 2. The git installs of the DevServer's venv (MMAudio, ImageBind, PyTorchVideo, sox)
./venv/bin/python -m pip install -r deployment/requirements-git.txt
```

> If you deploy the external-partition or dev-box variant (Phase 2,
> `AI_TOOLS_BASE` set), clone `heartlib` into `$AI_TOOLS_BASE/heartlib` instead of
> `./heartlib`, and pass that path to `install_comfyui_media_libs.sh` as `HEARTLIB_DIR`.

Until 2026-11-29 `requirements-git.txt` carried heartlib with `--no-deps` on its line;
pip rejected the whole file ("no such option: --no-deps"), and none of its packages was
installed. An installation set up before that date runs step 2 again.

### 3.6 custom_rasterizer (Hunyuan3D-2 CUDA extension)

No step in this venv. Hunyuan3D runs in ComfyUI since stage 6, and no code of the
DevServer or the GPU service imports `hy3dgen` or `custom_rasterizer`.
`install_comfyui_media_libs.sh` builds `custom_rasterizer` into ComfyUI's venv in
Phase 5, at the Hunyuan3D-2 commit it pins (`HUNYUAN3D_REF`), with
`--no-build-isolation` (its `setup.py` imports torch), `TORCH_CUDA_ARCH_LIST=12.0` and
the `nvcc` that `CUDA_HOME` names.

### 3.7 SpaCy NER models

```bash
./venv/bin/python -m pip install -r deployment/requirements-spacy.txt
```

### 3.8 Phase 3 verification

```bash
./venv/bin/python -c "
import torch
print(f'PyTorch: {torch.__version__} / CUDA: {torch.cuda.is_available()}')
print(f'GPU: {torch.cuda.get_device_name(0)}')

import flask, diffusers, transformers, spacy
import mmaudio, imagebind
print('Core + GPU backends: OK')

from llama_cpp import Llama
print('llama-cpp-python: OK')

spacy.load('de_core_news_lg')
spacy.load('xx_ent_wiki_sm')
print('SpaCy NER: OK')

print('=== Phase 3 complete ===')
"
```

---

## Phase 4 — Model Acquisition

Choose **Path A** (fresh install, download from HuggingFace), **Path B** (migration,
rsync from old server) or **Path C** (copy from an installation medium). Same target
directories in all three.

Required directories (the nested-tools layout from Phase 2 — all under the repo
root, here `~/ai/ai4artsed_development/`):
```
~/ai/ai4artsed_development/llama-server-models/            # GGUF of the safety classifier
~/ai/ai4artsed_development/dlbackend/ComfyUI/models/       # diffusion checkpoints, CLIP, VAE, llm/, media stations
~/ai/ai4artsed_development/heartlib/ckpt/                  # HeartMuLa music checkpoint
~/ai/ai4artsed_development/huggingface/hub/                # Hugging Face hub cache (HF_HOME, _paths.sh)
```

Approximate disk usage when fully populated: ~16 GB (GGUFs) + ~450 GB (ComfyUI) +
~21 GB (HeartMuLa) + ~129 GB (HF cache) ≈ **~616 GB**.

### 4.0 ComfyUI source (Path A and B)

Path A and B write into `dlbackend/ComfyUI/models/`, and `git clone` refuses a
directory that already holds files. Clone ComfyUI before any model lands there; its
venv follows in Phase 5. Path C skips this step: the medium carries the ComfyUI checkout
with its models and custom nodes.

```bash
mkdir -p ~/ai/ai4artsed_development/dlbackend
cd ~/ai/ai4artsed_development/dlbackend
git clone https://github.com/comfyanonymous/ComfyUI.git
git -C ComfyUI checkout v0.44.2      # the pinned release (SOFTWARE_VERSIONS.md, PINNED_COMFYUI)
```

### Path A — Fresh download (first-time install)

The canonical inventory of every checkpoint and its HuggingFace source is
[`MODELS_REQUIRED.md`](MODELS_REQUIRED.md). The summary below is the install order.

**4.A.1 ComfyUI core + video checkpoints (~110 GB)**

```bash
cd ~/ai/ai4artsed_development
./download_models.sh
```

Downloads SD3.5 Large, CLIP-G / T5-XXL, LTX-Video **and the complete Wan 2.2 14B
video stack** (both t2v + i2v UNET pairs, the 4 LightX2V LoRAs, the umt5 text
encoder, and `wan_2.1_vae.safetensors`) into
`dlbackend/ComfyUI/models/{checkpoints,clip,diffusion_models,vae,loras}/`. The script
is idempotent — re-running skips files that already exist. After it finishes, all
three video output configs (`ltx_video`, `wan22_t2v_video_fast`, `wan22_i2v_video`)
have every file they need.

> If a video option later goes missing from the media picker, a loader file is
> absent from ComfyUI — see the "video options missing" troubleshooting note in
> Section 5 of `MODELS_REQUIRED.md` (diagnose via
> `/api/models/availability?force_refresh=true`).

For Flux 2, run `./download_flux2.sh` (~70 GB); for FLUX 3 Image Klein,
`./download_flux3.sh` (~39 GB; the licence has to be accepted first, see
Section 5 of `MODELS_REQUIRED.md`). For the full ComfyUI inventory
(Qwen Image, Wan 2.2 TI2V-5B, Hunyuan3D, etc.) see Section 5 of
`MODELS_REQUIRED.md`.

**4.A.2 Local language and image-reading models, and the safety classifier**

The local models are safetensors snapshots under `dlbackend/ComfyUI/models/llm/`. The
table is `devserver/config/local_llm_weights.json`; the inventory and the minimum set
for production are in `MODELS_REQUIRED.md` section 1. Which models are needed depends
on the model roles of `user_settings.json` (Phase 7):

```bash
cd ~/ai/ai4artsed_development
./download_llm_models.sh                        # after Phase 7: every model a role names
./download_llm_models.sh qwen3:4b qwen3-vl:4b   # or the aliases named
```

For Qwen 3.5 and 3.8, `./convert_llm_weights.sh` writes the files ComfyUI runs them
from; the 8- and 4-bit formats are computed under a lease of the DevServer's gate, so
it runs in Phase 8.6, once the services are up (`MODELS_REQUIRED.md` section 1). The
preset "Local (32 GB VRAM)" of the Model Matrix tab in Settings (`hardware_matrix.json`,
`vram_32`) runs its text roles and the image reading on Qwen 3.8 27B; for it, download
the model here:

```bash
./download_llm_models.sh qwen3.8:27b
```

The safety classifier `shieldstral:3b` is not in that table, and no script installs it:
copy `llama-server-models/shieldstral-3b/` (a Q8_0 GGUF and `mmproj-F16.gguf`, 4.5 GB)
from an installation that has it (`MODELS_REQUIRED.md`, "Safety classifier"). Without
it every check that asks the classifier blocks the run.

**4.A.3 HeartMuLa music generation** — *skip if music generation disabled*

Since stage 6 the platform runs HeartMuLa on ComfyUI from
`dlbackend/ComfyUI/models/heartmula/heartmula-3b/`, which 4.A.4 fills
(`./download_media_models.sh heartmula-3b` installs it alone; `MODELS_REQUIRED.md`
section 1a). Nothing reads `heartlib/ckpt/` on a fresh install.

To skip music generation entirely, disable music output configs in
`user_settings.json` after first boot.

**4.A.4 The media stations (~105 GB, plus ~16 GB in the HF cache)**

Stable Audio 3, ImageBind, MMAudio, Hunyuan3D 2 and the media readers run on
ComfyUI since stage 6, from `dlbackend/ComfyUI/models/<station>/`:

```bash
cd ~/ai/ai4artsed_development
./download_media_models.sh                 # every alias of the table
./download_media_models.sh media_reading   # or one station, or aliases by name
```

The table is `devserver/config/local_media_weights.json`, the inventory
`MODELS_REQUIRED.md` section 1a. The Stable Audio 3 repositories are gated
(`HF_TOKEN`). ComfyUI lists a new folder at its next validation; no restart.

**4.A.5 Auto-downloaded on first use**

Smaller Diffusers checkpoints of the GPU service and most SpaCy / transformers
utility models stream to `huggingface/hub/` below the repo root on first use. No manual step
required — but the first request that touches each model will be slow.

### Path B — Migration via rsync (replacing an existing server)

Run **on the new server**, pulling from the old. Replace `OLD_HOST` with the LAN
hostname or IP of the old server, and `OLD_USER` with its Linux username:

```bash
OLD=OLD_USER@OLD_HOST
# Adjust if the old server used a different repo path than ~/ai/ai4artsed_development.
# The nested-tools layout means llama-server-models/ and heartlib/ live INSIDE the repo.
REPO=~/ai/ai4artsed_development
OLD_REPO='~/ai/ai4artsed_development'

# 1. LLM GGUFs (~16 GB) — nested under the repo
mkdir -p "$REPO/llama-server-models"
rsync -avz --progress \
    "$OLD":"$OLD_REPO/llama-server-models/" \
    "$REPO/llama-server-models/"

# 2. ComfyUI checkpoints (~450 GB — the longest leg)
mkdir -p "$REPO/dlbackend/ComfyUI/models"
rsync -avz --progress --exclude='__pycache__' \
    "$OLD":"$OLD_REPO/dlbackend/ComfyUI/models/" \
    "$REPO/dlbackend/ComfyUI/models/"

# 3. HeartMuLa checkpoints (~21 GB) — nested under the repo
mkdir -p "$REPO/heartlib/ckpt"
rsync -avz --progress \
    "$OLD":"$OLD_REPO/heartlib/ckpt/" \
    "$REPO/heartlib/ckpt/"

# 4. HuggingFace cache (~129 GB — content-addressable, preserve exactly).
#    Below the repo since 2026-11-24 (huggingface/hub, _paths.sh). An old server
#    installed before that keeps it in ~/.cache/huggingface/hub/: pull from there.
mkdir -p "$REPO/huggingface/hub"
rsync -avz --progress \
    "$OLD":"$OLD_REPO/huggingface/hub/" \
    "$REPO/huggingface/hub/"

# 5. ComfyUI custom_nodes
#    ai4artsed_comfyui stays behind: on the old server it is a clone with a
#    key file of its own; the installer links this repository's fork (Phase 5).
rsync -avz --progress --exclude='__pycache__' --exclude='.git' \
    --exclude='ai4artsed_comfyui' \
    "$OLD":"$OLD_REPO/dlbackend/ComfyUI/custom_nodes/" \
    "$REPO/dlbackend/ComfyUI/custom_nodes/"

# 6. user_settings.json + API key files (tiny, sensitive)
rsync -avz \
    "$OLD":"$OLD_REPO/devserver/user_settings.json" \
    "$REPO/devserver/"
rsync -avz \
    "$OLD":"$OLD_REPO/devserver/"'*.key' \
    "$REPO/devserver/"

# 7. resources/: the originals of the knowledge library, BBQ, the password
#    blocklist, the originals of the config previews
rsync -avz --progress \
    "$OLD":"$OLD_REPO/resources/" \
    "$REPO/resources/"

# 8. The operator's knowledge library (Phase 8.5): the condensations of the
#    uploaded documents, the areas, the glossary corrections, the duplicate
#    index of the uploads. Git keeps them out of the repository; the rest of
#    devserver/exports/json and of exports/ stays behind.
mkdir -p "$REPO/devserver/exports/knowledge_library" "$REPO/devserver/exports/json"
rsync -avz \
    "$OLD":"$OLD_REPO/devserver/exports/knowledge_library/" \
    "$REPO/devserver/exports/knowledge_library/"
rsync -avz --include='knowledge_*.json' --exclude='*' \
    "$OLD":"$OLD_REPO/devserver/exports/json/" \
    "$REPO/devserver/exports/json/"
mkdir -p "$REPO/exports/knowledge_uploads"
ssh "$OLD" test -f "$OLD_REPO/exports/knowledge_uploads/doc_hash_index.json" && rsync -avz \
    "$OLD":"$OLD_REPO/exports/knowledge_uploads/doc_hash_index.json" \
    "$REPO/exports/knowledge_uploads/"
```

> If the old server still used the pre-`f0519bd1` siblings layout
> (`~/ai/heartlib`, `~/ai/llama-server-models` as siblings of the repo), point the
> `$OLD_REPO/...` source paths in steps 1 and 3 at `~/ai/heartlib` and
> `~/ai/llama-server-models` for that pull only — the **target** paths stay nested
> under `$REPO`.

Verify sizes after migration:
```bash
du -sh "$REPO/llama-server-models" \
       "$REPO/dlbackend/ComfyUI/models" \
       "$REPO/heartlib/ckpt" \
       "$REPO/huggingface/hub"
```

### Path C — Installation medium (no download)

The medium mirrors an installation folder: each store lies at the same path below the
medium directory as below the repo root. `transfer_models.sh` holds the one table of the
stores (`STORES`) and both directions read it. On the medium: the GGUFs; the ComfyUI
checkout with its `.git`, custom nodes and model folders, without `venv`, `input`,
`output`, `temp` and `user`; the heartlib checkout with its `.git` and `ckpt/`, without
`venv`; the GPU service's MMAudio and ImageBind weights; `resources/` with the password
blocklist and the originals of the knowledge library; the operator's knowledge library
from `devserver/exports` and `exports` (Phase 8.5); the Hugging Face hub cache; the Hugging Face datasets cache (WinoBias); the
Piper voices; the rembg and Supertonic weights; the repository as `repository.bundle`
(Phase 2); after `./transfer_models.sh iso`, the Ubuntu Server ISO in `ubuntu/` (Phase 1.1).
The models arrive with the code versions they were installed for. No `*.key` file, no
`user_settings.json`, no Hugging Face token, no venv, no compiled kernel, no `run/` and
no llama.cpp is on the medium. A venv holds the absolute paths of the machine it was
built on and extensions compiled there; Phases 3 and 5 build the venvs on the new server.
The medium needs a filesystem that holds symbolic links (ext4); the stores of the
development machine measured 1.4 TB on 2026-11-23. For `boot`, its disk also needs a GPT
partition table with one EFI system partition next to the ext4 partition. A new disk is
prepared like this (it erases the disk; `lsblk` shows its device, here `/dev/sdX`):

```bash
sudo parted -s /dev/sdX -- mklabel gpt \
    mkpart EFI fat32 1MiB 201MiB set 1 esp on \
    mkpart <label> ext4 201MiB 100%
sudo mkfs.vfat -F 32 -s 1 -n EFI /dev/sdX1    # -s 1: FAT32 needs that many clusters at 200 MiB
sudo mkfs.ext4 -L <label> /dev/sdX2
```

**On the server that has the models:**

```bash
cd ~/ai/ai4artsed_development
./transfer_models.sh list                                      # where each store lies here
./transfer_models.sh fill /run/media/$USER/<label>/ai4artsed_models --dry-run
./transfer_models.sh fill /run/media/$USER/<label>/ai4artsed_models
./transfer_models.sh iso  /run/media/$USER/<label>/ai4artsed_models   # Ubuntu Server ISO, about 3 GB download
./transfer_models.sh boot /run/media/$USER/<label>/ai4artsed_models --dry-run
sudo ./transfer_models.sh boot /run/media/$USER/<label>/ai4artsed_models  # the medium starts the installer
```

The medium carries the knowledge library of the server it is filled on: the condensations
of the documents uploaded there, their areas and their originals. A document deleted on
that server is deleted from the medium too at the next `fill`. `fill` says at the start how
many documents go onto the medium.

`iso` takes the newest point release of Ubuntu 26.04 Server, checks the signature of
`SHA256SUMS` against Ubuntu's CD image signing key and the ISO against `SHA256SUMS`, and
writes the boot-stick instructions into `README.md`.

`boot` makes the USB stick unnecessary. It copies Ubuntu's signed boot loader from that ISO
(shim as `BOOTX64.EFI`, GRUB, MokManager; about 4 MB) into `EFI/BOOT` on the medium's EFI
system partition, and writes a `grub.cfg` into `boot/grub` there that loops back the ISO
from the ext4 partition and starts the installer from it; Secure Boot can stay on. It
refuses the disk of the running system and an EFI partition that holds a boot loader it did
not write, and reads back what it wrote. `README.md` on the medium says how the server
starts from it; `ubuntu/efi-grub.cfg` there is a copy of the `grub.cfg`. It runs as root
because it mounts the EFI partition.

The fill refuses a symbolic link in a store that is absolute or leads out of the
installation folder, because on another server it would point at nothing: replace each
with a relative link whose path stays inside the installation folder, and fill again. The
fill writes `STORES.tsv` (each store, its path on this machine and, for a checkout, its
commit), `repository.bundle`, `README.md` and `fill.log` next to the stores. The bundle
holds commits only: what is uncommitted in this checkout stays behind, and the fill warns
about it. A fill that stops leaves
`STORES.tsv` at `state: incomplete`, and the restore refuses such a medium; a second fill
copies only what is missing.

**On the new server**, directly after Phase 2 (the repository is cloned), before Phase 3:

```bash
lsblk -f                                         # unless Phase 2 mounted the medium already
sudo mkdir -p /mnt/medium
sudo mount -o ro /dev/sdX2 /mnt/medium
cd ~/ai/ai4artsed_development
./transfer_models.sh restore /mnt/medium/ai4artsed_models --dry-run
./transfer_models.sh restore /mnt/medium/ai4artsed_models
```

Run the restore as the user who runs the platform, not with sudo. Each store goes to its
path below the repo root, or where `_paths.sh` puts it when `HF_HOME`, `HF_HUB_CACHE`,
`PIPER_HOME`, `U2NET_HOME` or `AI_TOOLS_BASE` is set. The restore stops before it copies
anything when `dlbackend/ComfyUI` or `heartlib` already exists as a checkout at another
commit than the medium's, or as a folder that is no checkout; a checkout at the medium's
commit keeps its own `.git` and receives everything else. It warns when the medium was
filled at another platform commit than this checkout's. ComfyUI's model folders hold
relative links into the hub cache, into `heartlib/ckpt` and into `gpu_service/`; at the
end the restore lists every link that points at nothing, which happens when a variable
puts one of these stores elsewhere. The log is `logs/transfer_models_restore.log`.

Phase 3 follows; 3.5 finds `heartlib/` in place and skips its clone. Step 4.0 is
skipped; Phase 5 builds ComfyUI's venv in the restored checkout.

The restore copies the knowledge library from the medium when the installation holds no
document of its own, which is the case directly after Phase 2. An installation that holds
documents keeps its library, and the medium's is not copied. Before it copies, the restore
says which of the two it does; where it leaves the library out, it says so again at the
end. A medium filled before 2026-11-28
carries no knowledge library; Path B, steps 7 and 8, then copy it from the old server.
Phase 8.5 says what the backend makes of it. Configuration and API keys are not on the medium: Phase 7, Path A, or copy
`devserver/user_settings.json` and `devserver/*.key` from the old server over the LAN
(Path B, step 6).

---

## Phase 5 — ComfyUI Setup

ComfyUI has its **own venv** at `dlbackend/ComfyUI/venv` (separate from the main
project venv). The source was cloned in step 4.0 or restored from the medium (Path C),
the models placed in Phase 4:

```bash
ls ~/ai/ai4artsed_development/dlbackend/ComfyUI/main.py
cd ~/ai/ai4artsed_development/dlbackend/ComfyUI
python3.13 -m venv venv
./venv/bin/python -m pip install -r requirements.txt torchaudio
```

`torchaudio` is named here because ComfyUI's own `requirements.txt` dropped it with
v0.38.0, while code in this venv still imports it: Stable Audio 3 (through
`stable_audio_tools`), HeartMuLa and its transcriptor (through `heartlib`),
ImageBind, and the image-guided sound of the Crossmodal Lab (`_stable_audio.py`).
From 2.11.0 on, torchaudio's wheels declare no torch version, and on PyPI
torchaudio stands at 2.11.0 while torch stands at 2.14.1 (2026-10-18). On ai4artsed03
this command installed torch 2.15.0+cu132 and torchaudio 2.11.1+cu132 (2026-11-26);
Stable Audio, HeartMuLa, Wan 2.2 and Hunyuan3D ran on that pair there. The ComfyUI venv on the
development machine holds torch 2.12.0 and torchaudio 2.11.0 from the same
nightly (dev20260225, cu130); Stable Audio 3, HeartMuLa and the image-guided
sound of the Crossmodal Lab (with ImageBind) ran on it on 2026-10-18, the
transcriptor was not run. How torch and torchaudio drift apart on the nightly
index is recorded in `DEPLOYMENT_REPORT_2026-05-17.md`, F14a.

Custom nodes: the foreign packages came with Phase 4 (Path B step 5, or inside the
checkout on the medium, Path C); the own nodes are linked by the installer, which also installs missing Python
dependencies:
```bash
CUDA_HOME=/usr/local/cuda-13.3 ~/ai/ai4artsed_development/install_comfyui_nodes.sh
ls -la ~/ai/ai4artsed_development/dlbackend/ComfyUI/custom_nodes/
# expected: ai4artsed_comfyui -> .../comfyui_nodes/ai4artsed_comfyui (a link),
#           ComfyUI-LTXVideo, websocket_image_save.py, ...
```

`CUDA_HOME` names the toolkit of 1.4: the installer runs `install_comfyui_media_libs.sh`,
which builds Hunyuan3D's `custom_rasterizer` with that `nvcc` and otherwise looks in
`/usr/local/cuda-13.0`, which 1.4 does not install.

The installer also installs the package's own `requirements.txt`
(`comfyui_nodes/ai4artsed_comfyui/requirements.txt`). It pins transformers to 5.17.0:
on 5.24.1 every Hunyuan3D run ends with "Error(s) in loading state_dict for
SingleImageEncoder" (ai4artsed03, 2026-11-26 to 2026-11-29). Verify:

```bash
cd ~/ai/ai4artsed_development/dlbackend/ComfyUI
./venv/bin/python -m pip show transformers kernels | grep -E '^(Name|Version)'
# transformers 5.17.0, kernels 0.16.x
```

The own node package keeps no key file of its own. Its LLM nodes call the DevServer
(`POST /api/chat/proxy` on `AI4ARTSED_DEVSERVER_URL`, else `http://127.0.0.1:$PORT`,
17802 by default; a ComfyUI outside the DevServer's environment needs one of the two
variables set), and its key node reads the DevServer's key file
(`devserver/openrouter.key`).

---

## Phase 6 — Frontend Build

```bash
cd ~/ai/ai4artsed_development/public/ai4artsed-frontend
npm ci                     # installs package-lock.json as it is, leaves it unchanged
npm run type-check         # vue-tsc — must pass before build
npm run build              # produces dist/
ls dist/index.html         # verify
```

The backend serves `dist/` in production mode (no separate frontend server needed).

---

## Phase 7 — Configuration & API Keys

Two configuration artefacts are required:

1. **`devserver/user_settings.json`** — model assignments, default safety level, language,
   admin metadata. Editable from the in-app Settings UI once the backend runs.
2. **`devserver/*.key` files** — one file per API provider. Per the project's absolute
   rule, API keys live in `*.key` files only, **never** inside JSON. All `*.key`
   filenames are already in `.gitignore`.

### Path A — Fresh install (build configuration from scratch)

**7.A.1 Seed `user_settings.json`**

The backend does not start without `devserver/user_settings.json`; it stops with
"FATAL: user_settings.json not found" (`devserver/my_app/__init__.py`). Copy the example:

```bash
cp ~/ai/ai4artsed_development/devserver/user_settings.json.example \
   ~/ai/ai4artsed_development/devserver/user_settings.json
```

The example sets `DEFAULT_SAFETY_LEVEL` to `research` and `DSGVO_CONFORMITY` to
`false`, and its text roles name models on OpenRouter; the defaults in
`devserver/config.py` (`_SETTINGS_DEFAULTS`) are `kids` and `true`. Check the safety
level, DSGVO and the model roles in the Settings UI (admin password protected, step 8.4)
before the platform is used with children.

**7.A.2 Obtain API keys (each user must register independently)**

The platform supports six external LLM/cloud providers plus a local-only LLM path.
All providers are optional. Without a key, every model role in `user_settings.json`
has to name a local model (Phase 4, 4.A.2); a role that names a provider without a key
fails. Add keys only for the providers you want to use:

| Provider     | Key file                       | Region | DSGVO/GDPR | Sign-up URL                       |
|--------------|--------------------------------|--------|------------|-----------------------------------|
| Mistral      | `devserver/mistral.key`        | EU     | Compliant  | https://console.mistral.ai/       |
| IONOS        | `devserver/ionos.key`          | EU     | Compliant  | https://cloud.ionos.com/          |
| Mammouth     | `devserver/mammouth.key`       | EU     | Compliant  | https://mammouth.ai/              |
| OpenAI       | `devserver/openai.key`         | US     | Not        | https://platform.openai.com/      |
| Anthropic    | `devserver/anthropic.key`      | US     | Not        | https://console.anthropic.com/    |
| OpenRouter   | `devserver/openrouter.key`     | US     | Not        | https://eu.openrouter.ai/ (the platform reaches the EU host; the key's workspace permits no other) |

Each `*.key` file contains the raw API key on a single line (comment lines starting
with `#` are tolerated):

```bash
cd ~/ai/ai4artsed_development/devserver
echo "sk-..." > mistral.key
chmod 600 mistral.key                     # restrict read access
```

Recommended baseline for an educational deployment with DSGVO/GDPR concerns: configure
Mistral (and optionally Mammouth + IONOS) only. US-region providers can be added later
through the Settings UI if a workshop has explicit consent.

**7.A.3 Admin account and settings password**

No password is built into the code. A new installation has an admin account without a
password and no settings password. Both are set after the first start of the backend,
in step 8.4.

### Path B — Migration (configuration was rsync'd in Phase 4)

`user_settings.json`, all `*.key` files and `settings_password.key` were copied in
Phase 4 step 6. The lab database (`devserver/var/lab.db`) was not: the new backend
creates an admin account without a password at its first start, set in step 8.4. A
copied `settings_password.key` may still hold one of the passwords that earlier versions
built into the code; the backend refuses those, and step 8.4 sets a new one. Verify:

```bash
ls -la ~/ai/ai4artsed_development/devserver/*.key
ls -la ~/ai/ai4artsed_development/devserver/user_settings.json
```

If absolute paths inside `user_settings.json` reference the old server's username,
update them now:

```bash
# Example: rewrite /home/old_user → /home/new_user
sed -i 's#/home/OLD_USER/#/home/NEW_USER/#g' \
    ~/ai/ai4artsed_development/devserver/user_settings.json
```

### 7.1 GPU-specific config

If `gpu_service/config.py` hardcodes VRAM expectations that exceed the currently
installed GPU (typical case: a profile inherited from the RTX PRO 6000 box, now running
on the much smaller RTX 5090), lower the limits before starting services:

```bash
grep -n "VRAM\|GB\|96" ~/ai/ai4artsed_development/gpu_service/config.py | head -20
```

Likely candidates: `VRAM_RESERVE_MB`, max-VRAM caps in output_configs. On a later card
upgrade (RTX 5090 → RTX PRO 6000, Phase 10), revert the change.

### 7.2 Output configs that won't fit on the smaller card

Image/video configs that demand more VRAM than the installed card has (e.g. Flux 2 BF16
~55 GB, Wan 2.1 BF16 ~39 GB) may OOM on an RTX 5090. Either:
- Disable those configs temporarily (set `enabled: false` in the output_config JSON), or
- Defer testing those configs until the larger card is installed (Phase 10).

SD 3.5 Large is not on that list: `diffusers_backend.py` compares the estimated peak
against the physical card before loading and switches to `enable_model_cpu_offload()`
when it does not fit (`_load_model_locked`, "exceeds GPU capacity — loading with CPU
offload"). SD 3.5 Large, and every smaller config, runs on the RTX 5090 unchanged.

---

## Phase 8 — systemd + Network Access

### 8.1 Install services

```bash
cd ~/ai/ai4artsed_development
sudo ./install_systemd_services.sh
```

This creates:
- `ai4artsed-gpu.service` (port 17803)
- `ai4artsed-backend.service` (port 17801)

The script also writes `cloudflared.service` when `/etc/cloudflared/config.yml`
exists. On an installation in an institution that file does not exist, and the step
is skipped; it concerns the research instance only (Appendix).

**Note**: ComfyUI is **not** installed as a systemd service. The DevServer starts it on
demand (`COMFYUI_AUTO_START` in `devserver/config.py`, `ensure_comfyui_available` in
`devserver/my_app/services/comfyui_manager.py`), among others when the model
availability is asked. A call to a local language or image-reading model does not start
it: while ComfyUI is down, it fails with "Cannot connect to host 127.0.0.1:17804"
(ai4artsed03, 2026-11-26).

### 8.2 Access in the institution's network

The devices in the institution's LAN and WLAN open the platform at the server's fixed
address (Phase 1.1) on port 17801:

```
http://<server address>:17801
```

The firewall rules of Phase 1.6 let this port through from the institution's subnet
only. Phone, tablet and laptop have to be in the same network as the server; a guest
WLAN that isolates its clients does not reach it.

Signing in holds over this address (issue #173). The session cookie is marked
`Secure` only where the request really came over HTTPS
(`devserver/my_app/utils/transport_security.py`): over `http://<server address>:17801`
it is not, and the browser keeps it. The port decides nothing.

Microphone, camera and clipboard are available only to a page in a secure context,
and `http://<server address>` is none. For recording, the camera and copying, set up
HTTPS as in 8.2a.

### 8.2a HTTPS in the institution's network (Caddy)

Waitress, the server of the platform, terminates no TLS. HTTPS ends at the reverse
proxy Caddy on the same machine, which forwards to `127.0.0.1:17801` and reports the
scheme in `X-Forwarded-Proto`. The backend believes that header only from
`TRUSTED_PROXY` (default `127.0.0.1`, `devserver/config.py`); waitress removes it from
every other peer, so a device in the network cannot claim HTTPS for itself. A request
that came through Caddy then sets the session cookie `Secure`.

```bash
sudo apt install -y caddy
```

Two ways to the certificate:

- **The institution's certificate** (its IT issues one for a host name in its own
  DNS, e.g. `ai4artsed.schule.example`). The devices already trust the issuing CA.
  ```
  # /etc/caddy/Caddyfile
  ai4artsed.schule.example {
      tls /etc/caddy/certs/ai4artsed.crt /etc/caddy/certs/ai4artsed.key
      reverse_proxy 127.0.0.1:17801
  }
  ```
  Key and certificate belong to `root:caddy`, mode `0640`.
- **Caddy's own local CA**, where there is no institution certificate and no host name:
  ```
  # /etc/caddy/Caddyfile
  https://192.168.178.10 {
      tls internal
      reverse_proxy 127.0.0.1:17801
  }
  ```
  Caddy creates a root certificate on first start at
  `/var/lib/caddy/.local/share/caddy/pki/authorities/local/root.crt`. It has to be
  installed as a trusted root on every device that opens the platform (the MDM of
  the institution, or by hand); without it, the browser warns and refuses the secure
  context.

```bash
sudo systemctl reload caddy
```

The devices then open `https://<host name or address>`. In the firewall of Phase 1.6,
replace the rule for port 17801 with one for port 443, so that the platform is no longer
reachable around Caddy over plain HTTP:
```bash
sudo ufw allow from 192.168.178.0/24 to any port 443 proto tcp     # platform via Caddy
sudo ufw delete allow from 192.168.178.0/24 to any port 17801 proto tcp
```

`SESSION_COOKIE_SECURE=true` or `=false` in the environment of
`ai4artsed-backend.service` fixes the flag for every request and overrides the
decision by connection. An installation needs neither. A value other than true or
false stops the start.

### 8.3 Start services

```bash
sudo systemctl start ai4artsed-gpu
sudo systemctl start ai4artsed-backend

sudo systemctl status ai4artsed-gpu ai4artsed-backend
```

**The server is not usable yet.** A fresh installation has an admin account without a
password, so the sign-in on the tab "Course leader" and every `/api/` route behind it
answer `sign_in_required` until step 8.4 has run.

### 8.4 Set the admin account and the settings password (required before first use)

The backend has created the lab database with an admin account without a password.
Every new password is compared with a list of passwords known from breaches; without
the list no password can be set. Run from the repository root, as the user the backend
runs as:

```bash
cd ~/ai/ai4artsed_development
./download_password_blocklist.sh
./venv/bin/python devserver/scripts/set_admin_account.py
```

The list (about 9.6 MB) goes to `resources/password_blocklist.txt` below the repo root;
where the service sets `AI4ARTSED_PASSWORD_BLOCKLIST`, run the script with the same
value. On Path C the medium has brought the list in `resources/`.

It sets the user name, the email address and the password of the admin account, and on
request the settings password to the same password. The settings password is stored as
a hash in `devserver/settings_password.key`; it is **not** a third-party API key. It
prints the path of the lab database it changes; where the service sets
`AI4ARTSED_DB_PATH`, run it with the same value. The same command changes both later.
Sign in on the tab "Course leader" with that user name or email address. The passwords
that earlier versions built into the code are refused there.

Course-leader accounts are made in the settings (the gear in the header), tab
"Member management", with an email address. The admin chooses and sees no
password: the tab copies an invitation text with a link, valid for 7 days for
an account that never had a password and 24 hours otherwise, which the admin
sends on; with it the course leader sets their own password. A new invitation
takes the old password at once. The tab "Scheduling" next to it holds the date
requests of the courses; the gear shows how many wait.

### 8.5 Knowledge library

Resona advises from the knowledge library. It holds condensations of documents (a
profile, sections with page references, a glossary), never their full text. They come
from two places:

- **The repository** brings the condensations of the UNESCO publications
  (`devserver/my_app/knowledge/library/unesco/`, the fixed area "UNESCO — value
  alignment") and of the research literature the instruments rest on
  (`devserver/my_app/knowledge/library/research/`).
- **The operator's installation** holds the condensations of the documents uploaded in
  the settings (the gear in the header), tab "Knowledge Library": one `<doc_id>.md` and
  one `<doc_id>.checks.json` each in `devserver/exports/knowledge_library/`. Next to them
  lie the areas with their notes (`devserver/exports/json/knowledge_areas.json`), the
  glossary corrections where any were made
  (`devserver/exports/json/knowledge_glossary_overrides.json`), the originals the
  condensations were made from (`resources/knowledge_originals/`) and the duplicate
  index of the uploads (`exports/knowledge_uploads/doc_hash_index.json`). Git keeps all
  of it out of the repository. On Path B steps 7 and 8 of Phase 4 pull it from the old
  server; on Path C the medium carries it. A fresh install starts without it.

The tab finds the documents through a search index,
`devserver/exports/knowledge_index.sqlite`, built from the condensations in the
repository and in the installation and from the glossary corrections. The backend unit of
Phase 8.1 builds it before every start, and so do `3_start_backend_dev.sh` and
`5_start_backend_prod.sh`. Editing a document, an upload that finishes and the button
"Reindex" in the tab rebuild it too; creating, renaming or deleting an area does not.
A build that fails leaves the index that was there and names the cause in the journal
of the backend unit or in the output of the start script. Without the index every area
shows no document, the UNESCO area included. By hand, from the repository root:

```bash
./venv/bin/python devserver/scripts/build_knowledge_index.py
# [knowledge-index] INFO Index built at .../knowledge_index.sqlite: N docs, ...
```

Whether the backend unit has the step:

```bash
systemctl cat ai4artsed-backend | grep build_knowledge_index
```

Without it the index is built only by hand or from the tab. A drop-in adds the step and
leaves the unit as it is. Running `install_systemd_services.sh` again would rewrite the
backend and GPU units, lose what was changed in them by hand (`AI_TOOLS_BASE`,
`SESSION_COOKIE_SECURE`) and, under sudo, set the port to 17801:

```bash
sudo mkdir -p /etc/systemd/system/ai4artsed-backend.service.d
printf '[Service]\nExecStartPre=-%s %s\n' \
    "$HOME/ai/ai4artsed_development/venv/bin/python" \
    "$HOME/ai/ai4artsed_development/devserver/scripts/build_knowledge_index.py" \
  | sudo tee /etc/systemd/system/ai4artsed-backend.service.d/knowledge-index.conf
sudo systemctl daemon-reload
sudo systemctl restart ai4artsed-backend
```

An upload runs `devserver/scripts/knowledge_ingest.py` in a venv of its own; for a PDF or
DOCX it converts with Docling. Neither Docling nor the torch it pulls in enters the
platform's venv:

```bash
cd ~/ai/ai4artsed_development
python3.13 -m venv venvs/knowledge
venvs/knowledge/bin/pip install -r devserver/scripts/requirements_knowledge.txt
```

Without this venv an upload ends with "Docling-venv fehlt" in the job log; the documents
already in the library are not affected.

### 8.6 Local language models in ComfyUI's format

ComfyUI runs Qwen 3.5 and 3.8 on its own implementation from one file per model under
`dlbackend/ComfyUI/models/text_encoders/`, which `./convert_llm_weights.sh` writes from
the folders of Phase 4.A.2 (`MODELS_REQUIRED.md` section 1). On a card with less than
40 GiB, Qwen 3.8 27B runs only from its 4-bit file: until it is written, the model lists
of the platform leave the model out, and a role that names it fails. The script computes
the 8- and 4-bit formats on the card under a lease of the DevServer's gate, so it runs
now. It finds the gate on `PORT`, and the backend unit runs on 17801 (8.1):

```bash
cd ~/ai/ai4artsed_development
PORT=17801 ./convert_llm_weights.sh
```

For every model installed in Phase 4.A.2 it writes the file of the format the table
names for this card, where that file is not there yet, and ends with "nothing to write"
when none is missing. A model that is not installed gets no file: download it first
(4.A.2). Run the script again after every `./download_llm_models.sh`.

---

## Phase 9 — Smoke Tests (Headless)

### 9.1 Local (CLI, via SSH)

```bash
# Backend live: without a sign-in every /api/ route answers
# {"error":"sign_in_required"} (HTTP 401), the expected answer here
curl http://localhost:17801/api/models/availability | head

# GPU service live (/system_stats is ComfyUI's route)
curl http://localhost:17803/api/health

# ComfyUI: the backend starts it on the first signed-in availability request
# (8.1); allow 30–60 s for the first start
curl http://localhost:17804/system_stats
```

The pipeline check from the command line, with the admin account of step 8.4. The
script signs in itself and reads the credentials from the environment
(`devserver/scripts/devserver_sign_in.py`):

```bash
cd ~/ai/ai4artsed_development
read -rsp "Admin password: " AI4ARTSED_SIGN_IN_PASSWORD; echo
export AI4ARTSED_SIGN_IN_PASSWORD AI4ARTSED_SIGN_IN_ID=admin   # the user name of 8.4
./venv/bin/python -m devserver.scripts.probe_workshop_models --models sd35_large,heartmula
git checkout -- devserver/scripts/probe_workshop_models.report.json   # the probe rewrites this tracked file
```

On a card with less than 40 GiB whose settings name Qwen 3.8 27B, its 4-bit file of
Phase 8.6 is there:

```bash
ls -l dlbackend/ComfyUI/models/text_encoders/qwen3.8_27b_nvfp4_mtp.safetensors
```

The probe sends each config through `/api/schema/pipeline/generation`. It runs no
Prompt Interception and does not cover Hunyuan3D, whose dependency Phase 5 checks.
The availability answer is cached: one asked before ComfyUI was up lists the ComfyUI
stations (HeartMuLa, Stable Audio, Hunyuan3D) as unavailable until
`/api/models/availability?force_refresh=true` or the cache runs out.

### 9.2 Remote (Browser on a device in the network)

Open the platform, sign in on the tab "Course leader" with the admin account of
step 8.4, then:
- Run a simple text pipeline (kids safety level, trivial prompt) → verify Stages 1–3
- Run an image pipeline using `sd35_large` config → verify Stage 4 + VLM safety
- Run a music pipeline (HeartMuLa) → verify a ComfyUI media station
- Settings (the gear), tab "Knowledge Library" → the area "UNESCO — value alignment"
  lists its documents; after Path B or C every area of the old server lists as many as
  there

**Option A — at the server's address in the institution's network** (Phase 8.2):
`http://<server address>:17801` on a device in the same LAN or WLAN, or
`https://<host name or address>` where Caddy is set up (Phase 8.2a). Recording, the
camera and copying need the HTTPS address.

**Option B — via SSH tunnel**, from a workstation outside the platform's subnet:
```bash
# On the workstation:
ssh -L 17801:localhost:17801 USER@<server address>
# Then browse to http://localhost:17801 on the workstation
```

### 9.3 Decommission the old server (Migration only — skip for fresh install)

Once Phase 9.2 succeeds on the new server:
```bash
ssh OLD "sudo systemctl disable --now ai4artsed-backend ai4artsed-gpu"
```
Leave the old server intact for a few days in case rollback is needed. Do not delete
its model directories until you have confirmed the new server through at least one
full workshop or equivalent stress test.

---

## Phase 10 — GPU Swap (Optional — only if upgrading the GPU later)

Skip this phase entirely if the GPU installed during Phase 1 is the one you intend to
keep. Applies to installations that started on the smaller Blackwell card (RTX 5090)
and later upgrade to the larger one (RTX PRO 6000 Blackwell).

Only proceed after Phase 9 is green on the current GPU.

```bash
# 1. Stop everything cleanly
sudo systemctl stop ai4artsed-backend ai4artsed-gpu

# 2. Power off, swap GPU, power on
sudo shutdown -h now
# (physical swap)

# 3. After boot:
nvidia-smi   # confirm "NVIDIA RTX PRO 6000 Blackwell" with 96 GB

# 4. Restore VRAM-aggressive config (reverse of 7.1)
#    Re-enable output_configs that were disabled in 7.2

# 5. Restart services
sudo systemctl start ai4artsed-gpu ai4artsed-backend

# 6. Repeat Phase 9 smoke tests, including the heavy configs (Flux 2, Wan 2.1)
```

**No Python rebuild required**: both cards are `sm_120`, and PyTorch nightly cu130
supports it. Within Blackwell the swap is a driver-level change only, and `llama-server`
does not have to be rebuilt either — a binary built with
`-DCMAKE_CUDA_ARCHITECTURES=120` runs on both.

---

## Appendix — Public Hostname via Cloudflare Tunnel (Research Instance Only)

This appendix concerns the public research instance in Erlangen (`lab.ai4artsed.org`)
and no other installation. An installation in an institution is reached in its own
network (Phase 8.2) and has no Cloudflare account, tunnel, public hostname or
`cloudflared.service`. Do not set up a tunnel for an institution's server, and not for
SSH to it either: SSH runs inside the same network (Phase 1.1, 1.6).

For background on cloudflared itself, Cloudflare's official docs are the canonical
reference.

**Path A — Fresh tunnel**

```bash
# 1. Install cloudflared
curl -L https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-amd64.deb \
    -o /tmp/cloudflared.deb
sudo dpkg -i /tmp/cloudflared.deb

# 2. Authenticate (opens a Cloudflare browser flow — copy the URL, open it on your
#    workstation, log in to your Cloudflare account, select the target zone)
cloudflared tunnel login

# 3. Create a named tunnel
cloudflared tunnel create ai4artsed-prod

# 4. Route DNS to the tunnel (replace example.org with your zone)
cloudflared tunnel route dns ai4artsed-prod ai4artsed.example.org

# 5. Write /etc/cloudflared/config.yml
sudo tee /etc/cloudflared/config.yml > /dev/null <<EOF
tunnel: <TUNNEL_UUID_FROM_STEP_3>
credentials-file: /root/.cloudflared/<TUNNEL_UUID>.json

ingress:
  - hostname: ai4artsed.example.org
    service: http://localhost:17801
  - service: http_status:404
EOF

# 6. Move credentials so root (systemd's cloudflared user) can read them
sudo mkdir -p /root/.cloudflared
sudo mv ~/.cloudflared/<TUNNEL_UUID>.json /root/.cloudflared/
sudo chown -R root:root /etc/cloudflared /root/.cloudflared
```

**Path B — Migrate the existing tunnel from an old server**

Before starting cloudflared on the new server, **stop it on the old server**
(otherwise dual-binding to the same tunnel-id will conflict):

```bash
ssh OLD "sudo systemctl disable --now cloudflared"
```

Copy credentials and config:
```bash
sudo mkdir -p /etc/cloudflared
sudo rsync -av OLD:/etc/cloudflared/ /etc/cloudflared/
sudo rsync -av OLD:~/.cloudflared/ ~/.cloudflared/   # may not exist on all setups
sudo chown -R root:root /etc/cloudflared
sudo cat /etc/cloudflared/config.yml   # verify tunnel UUID + credentials path
```

DNS is unchanged because the tunnel-id is unchanged; the public hostname keeps working.

cloudflared connects to `localhost:17801` from `127.0.0.1`, the default `TRUSTED_PROXY`,
and reports `X-Forwarded-Proto: https`. The session cookie is therefore `Secure` on
the research instance, as it was when the flag still followed the port (issue #173).

**Either path: re-run the systemd installer so it writes `cloudflared.service`, then
start it**:
```bash
sudo ./install_systemd_services.sh
sudo systemctl start cloudflared
sudo systemctl status cloudflared
```

---

## Troubleshooting Reference

| Symptom                                  | Cause                                    | Fix                                              |
|------------------------------------------|------------------------------------------|--------------------------------------------------|
| `CUDA error: no kernel image`            | torch built for wrong arch               | Set `TORCH_CUDA_ARCH_LIST="12.0"`, rebuild       |
| `libc10.so not found` on import          | torch not imported before CUDA ext       | `import torch` first in test scripts             |
| `ModuleNotFoundError: heartlib`          | Installed with deps; torch conflicts     | Reinstall with `--no-deps`                       |
| GPU service refuses the LLM engine, "llama-server not found" | Binary not built, or `AI_TOOLS_BASE`/`LLAMA_SERVER_BIN` points elsewhere | Build per Phase 3.4; `./check_prerequisites.sh` prints the path it probed |
| `llama-server: error: invalid argument: --fit` (or `-cram`) | llama.cpp checkout older than the pin | `git -C llama.cpp checkout 59d8402`, rebuild (Phase 3.4) |
| `CUDA error: no kernel image` from a child | `llama-server` built for another architecture | Rebuild with `-DCMAKE_CUDA_ARCHITECTURES=120` (Phase 3.4) |
| llama-cpp-python falls back to CPU (`LLM_ENGINE=inprocess` only) | Prebuilt wheel without CUDA | Rebuild per Phase 3.4 with `CMAKE_ARGS`          |
| Backend can't reach GPU service          | gpu service not yet up                   | `systemctl status ai4artsed-gpu`, check journal  |
| ComfyUI fails to start                   | venv missing inside `dlbackend/ComfyUI/` | Recreate per Phase 5                             |
| Hunyuan3D: "Error(s) in loading state_dict for SingleImageEncoder" | transformers other than 5.17.0 in ComfyUI's venv | `dlbackend/ComfyUI/venv/bin/python -m pip install -r comfyui_nodes/ai4artsed_comfyui/requirements.txt`, restart ComfyUI (Phase 5) |
| A local language model fails with "Cannot connect to host 127.0.0.1:17804" | ComfyUI not running; such a call does not start it | Start ComfyUI (8.1, 9.1) |
| `pip install -r deployment/requirements-git.txt`: "no such option: --no-deps" | The file from before 2026-11-29 | `git pull`, then Phase 3.5 step 2 |
| Devices in the network do not reach `http://<server address>:17801` | Address changed (no reservation), ufw rule for another subnet, or a guest WLAN isolating its clients | Fixed address (Phase 1.1), subnet in the ufw rules (Phase 1.6), device in the server's network |
| Page loads in the network, signing in does not hold | `SESSION_COOKIE_SECURE=true` in the service's environment over plain HTTP (issue #173) | Remove the override; the connection decides (Phase 8.2) |
| Microphone, camera or copying do nothing | Page opened over plain HTTP, no secure context | HTTPS through Caddy (Phase 8.2a) |
| Cloudflared "tunnel already running" (research instance only) | Old server still running tunnel | Stop old server's cloudflared first |
| OOM on Flux/Wan on the RTX 5090          | VRAM too tight for big configs          | Disable those configs (Phase 7.2) until swap     |
| `import torch` works but `cuda.is_available()=False` after GPU swap | Driver/CUDA mismatch | Reinstall the NVIDIA driver, 580 or later (1.4)  |
| "Model path not found" for HeartMuLa / GGUFs / MMAudio | Tools cloned as siblings, not nested; or stale `AI_TOOLS_BASE` | Nest the six tool dirs inside the repo root (Phase 2), OR set `AI_TOOLS_BASE` consistently for all entry points |
| Video option missing from media picker  | Loader file absent from ComfyUI (strict availability filter) | See Section 5 troubleshooting in `MODELS_REQUIRED.md`; diagnose via `/api/models/availability?force_refresh=true` |

---

## Source-of-Truth References

| File                                                  | Authoritative for                       |
|-------------------------------------------------------|------------------------------------------|
| `deployment/AGENT_INSTALL_INSTRUCTIONS.md`            | Phase-by-phase Python install (Phases 1–6 there ≈ 3.2–3.7 here) |
| `deployment/requirements-torch.txt`                   | PyTorch nightly pins                     |
| `deployment/requirements-git.txt`                     | mmaudio / imagebind / pytorchvideo commits of this venv |
| `comfyui_nodes/ai4artsed_comfyui/requirements.txt`    | ComfyUI's venv: transformers 5.17.0, kernels, torchao, fla-core |
| `install_comfyui_media_libs.sh`                       | ComfyUI's venv: heartlib, MMAudio, ImageBind, hy3dgen, custom_rasterizer |
| `devserver/config/local_llm_weights.json`             | Local language and image-reading models  |
| `deployment/requirements-spacy.txt`                   | NER model URLs                           |
| `requirements.txt`                                    | Main Python deps                         |
| `install_systemd_services.sh`                         | systemd unit definitions                 |
| `devserver/config.py`                                 | DevServer defaults (PORT, ComfyUI auto-start) |
| `gpu_service/config.py`                               | GPU service limits, model paths          |
| `docs/ARCHITECTURE_REQUIREMENTS.md`                   | Disk layout, model directory conventions |
| `docs/installation/SYSTEM_REQUIREMENTS.md`            | Hardware spec (current)                  |
| `docs/installation/SOFTWARE_VERSIONS.md`              | Pinned versions (current)                |
