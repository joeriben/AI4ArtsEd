# AI4ArtsEd — Installation on Ubuntu Server

This guide installs the platform on a server with **Ubuntu 26.04 LTS Server** or
**Ubuntu 26.10** and an NVIDIA Blackwell card (compute capability 12.0, `sm_120`: RTX PRO
6000 Blackwell or RTX 5090). Earlier architectures are not supported. Each step names its
purpose, the command and a check. The commands run over SSH as the Linux user who runs the
platform; `sudo` stands where a command needs it.

**Ways to the models** (Phase 4):

- **Path A — download**: models from Hugging Face and the other sources, configuration
  and API keys written anew (Phase 7, Path A).
- **Path B — from an old installation**: models, configuration, API keys and the
  knowledge library copied from an old installation, over the network with rsync or, where
  the old installation folder lies on the same disk, with hard links.
- **Path C — installation medium**: a disk filled with `./transfer_models.sh fill` on a
  server that has the models. It also carries the repository and, on request, the Ubuntu
  Server ISO with a boot loader. Configuration and API keys follow Path A or B in Phase 7.

**Network**: the platform runs in the institution's own LAN and WLAN. The devices there
open it at the server's address (8.2) or, with HTTPS, through Caddy on the same machine
(8.3). Admin access is SSH inside the same network. A public host name through a Cloudflare
Tunnel is optional (Appendix).

**Names used below**

| Name | Meaning |
|---|---|
| `~/ai/atelier` | the installation folder (the clone of the repository). Another name is chosen in Phase 2, before Phase 3: the venvs and the systemd units carry the absolute path. |
| `<old-install-dir>` | the installation folder of the old installation (Path B) |
| `<server address>` | the fixed address of the server in the institution's network (1.1) |
| `<subnet>` | the institution's subnet, e.g. `192.168.1.0/24` (1.5) |

---

## Overview

| Component | Port | Process | Started by |
|---|---|---|---|
| DevServer (backend, serves the frontend) | 17801 | `devserver/server.py` | `ai4artsed-backend.service` |
| DevServer machine listener (GPU leases, chat proxy of the ComfyUI nodes) | 17811, loopback | `devserver/server.py`, same process | `ai4artsed-backend.service` |
| GPU service | 17803 | `gpu_service/server.py` | `ai4artsed-gpu.service` |
| ComfyUI | 17804 | `dlbackend/ComfyUI/main.py` | `ai4artsed-comfyui.service` |
| VoxCPM2 worker | 17805 | `voxcpm_service/server.py` | the backend, on the first request (`2_start_voxcpm.sh`) |
| Safety classifier | 17820–17859, loopback | `llama-server` | the GPU service, as a supervised child process |

The local language and image-reading models run in ComfyUI from safetensors snapshots
under `dlbackend/ComfyUI/models/llm/` (`MODELS_REQUIRED.md`, section 1). The safety
classifier `shieldstral:3b` runs in the GPU service as a `llama-server` child process
(`LLM_ENGINE=child`, the default); the binary is built in 3.4.

**Installation folder.** One folder holds the repository, the external tools and every
store; `.gitignore` keeps the tools and stores out of the repository, and nothing is
written to the home folder of the user.

```
~/ai/atelier/
├── venv/                         the platform's Python venv (3.1)
├── dlbackend/ComfyUI/            ComfyUI with its own venv/ and models/ (4.0, Phase 5)
├── llama.cpp/                    llama.cpp clone, build/bin/llama-server (3.4)
├── llama-server-models/          GGUF files of the safety classifier (Phase 5)
├── heartlib/                     HeartMuLa library, only where the medium brings it (Path C)
├── huggingface/                  Hugging Face hub and datasets cache, login token
├── blender/                      Blender (4.D)
├── piper/  voxcpm/               speech output (4.D)
├── resources/                    password blocklist, BBQ, originals of the knowledge library
├── cache/                        u2net, torch, triton, supertonic
├── venvs/knowledge/              venv of the knowledge ingest (8.6)
├── knowledge_source/  knowledge_work/   input and work folder of the knowledge ingest
├── run/                          registry of the child processes, model statistics
└── logs/                         logs, protocols of the start scripts (logs/protocols/)
```

`MMAudio/`, `kohya_ss_new/` and `triton_models/` are created by the steps and services that
use them.

`_paths.sh` sets these paths for every start, download and transfer script;
`INSTALL_ENV_DEFAULTS` in `devserver/config.py` and `gpu_service/config.py` sets the same
for the systemd units. A variable that is already set keeps its value, so a store can lie on
another partition:

| Store | Variable |
|---|---|
| `huggingface/` | `HF_HOME`, `HF_HUB_CACHE` |
| `piper/`, `voxcpm/` | `PIPER_HOME`, `VOXCPM_HOME` |
| `venvs/knowledge/` | `KNOWLEDGE_INGEST_PYTHON` |
| `knowledge_source/`, `knowledge_work/` | `AI4ARTSED_KNOWLEDGE_SOURCE_ROOT`, `AI4ARTSED_KNOWLEDGE_WORK_ROOT` |
| `resources/password_blocklist.txt` | `AI4ARTSED_PASSWORD_BLOCKLIST` |
| `cache/u2net/`, `cache/torch/`, `cache/triton/` | `U2NET_HOME`, `TORCH_HOME`, `PYTORCH_KERNEL_CACHE_PATH`, `TRITON_CACHE_DIR` |
| `cache/supertonic/<model>/` | `SUPERTONIC_MODEL_DIR` |
| `run/` | `LLM_CHILD_STATE_DIR`, `GPU_MODEL_STATS_PATH`, `GATE_MODEL_STATS_PATH` |
| the tools (`llama.cpp/`, `llama-server-models/`, `MMAudio/`, …) | `AI_TOOLS_BASE` |

`AI_TOOLS_BASE` defaults to the installation folder, and no step of this guide sets it.
Where the tools lie on another partition, it is set to that folder for every entry point:
the start scripts and the systemd units. A partial setting splits the model paths.

---

## Phase 0 — Old installation (Path B only)

Purpose: know what the old installation holds before it is copied. On the old server, or
on the same machine where the old installation folder lies on the same disk:

```bash
OLD_DIR=<old-install-dir>
ls -la "$OLD_DIR"/devserver/*.key "$OLD_DIR"/devserver/user_settings.json
ls "$OLD_DIR"/dlbackend/ComfyUI/custom_nodes/
du -sh "$OLD_DIR"/llama-server-models/shieldstral-3b "$OLD_DIR"/dlbackend/ComfyUI/models \
       "$OLD_DIR"/huggingface/hub 2>/dev/null
```

Check: the key files and `user_settings.json` exist. Where `huggingface/hub` is missing, the
old installation keeps its hub cache in `~/.cache/huggingface/hub/` of its user; Path B then
copies from there.

Two settings follow the old installation:

- **Server address**: a new server takes over the old one's fixed address (1.1), so the
  devices find the platform where they did.
- **Linux user name**: the same name as on the old server keeps absolute paths in
  `user_settings.json` unchanged; otherwise 7.B rewrites them.

---

## Phase 1 — Ubuntu base system

### 1.1 Install Ubuntu Server

Purpose: a server without desktop, reachable over SSH at a fixed address.

Install the **Server edition** of Ubuntu 26.04 LTS or 26.10. In the installer:

- enable the OpenSSH server;
- create the Linux user who runs the platform (Path B: the same name as on the old
  server);
- give the server a fixed address in the institution's network: a DHCP reservation in the
  router (preferred) or a static address. The devices open the platform at this address,
  and an address the router hands out anew can change after a restart.

**Path C** (installation medium with `boot`, Phase 4): select the medium in the firmware's
boot menu (often F11, F12 or F8 during the start); Secure Boot can stay on. The installer
lists the medium as a disk to install to and may preselect it under "Use an entire disk".
Select the server's internal disk there: installing to the medium erases it. Without
`boot`, `README.md` on the medium says how to write the ISO to a USB stick.

Check, from the workstation:

```bash
ssh <user>@<server address> 'lsb_release -ds; hostname -I'
```

### 1.2 System packages and Python 3.13

Purpose: build tools, media tools and the Python 3.13 the torch wheels are built for.

**Ubuntu 26.04** (Python 3.13 from the deadsnakes PPA):

```bash
sudo apt update && sudo apt upgrade -y
sudo add-apt-repository -y ppa:deadsnakes/ppa
sudo apt update
sudo apt install -y \
    build-essential cmake ninja-build git rsync curl wget \
    libcairo2-dev libpango1.0-dev libjpeg-dev libgif-dev libgirepository1.0-dev \
    ffmpeg libxi6 libxrender1 libxfixes3 libxkbcommon0 libsm6 libgl1 libegl1 \
    espeak-ng poppler-utils \
    python3.13 python3.13-venv python3.13-dev python3-pip
```

**Ubuntu 26.10** (no `python3.13` package, no deadsnakes series; Python 3.13 from uv):

```bash
sudo apt update && sudo apt upgrade -y
sudo apt install -y \
    build-essential cmake ninja-build git rsync curl wget \
    libcairo2-dev libpango1.0-dev libjpeg-dev libgif-dev libgirepository1.0-dev \
    ffmpeg libxi6 libxrender1 libxfixes3 libxkbcommon0 libsm6 libgl1 libegl1 \
    espeak-ng poppler-utils python3-pip
curl -LsSf https://astral.sh/uv/install.sh | sh    # uv into ~/.local/bin
export PATH="$HOME/.local/bin:$PATH"               # a new login shell has it by itself
uv python install 3.13
command -v python3.13 >/dev/null || ln -sfn "$(uv python find 3.13)" "$HOME/.local/bin/python3.13"
```

`espeak-ng` provides rule-based speech synthesis in Compare → Voices (`espeak_backend.py`);
`poppler-utils` provides `pdftotext` for the knowledge-library PDF ingest
(`knowledge_extract.py`). The `lib…` packages from `libxi6` to `libegl1` are what Blender needs to
start without a screen; Blender itself comes in 4.D. A command passed to `ssh` and a script piped into `bash -s` run
without `~/.local/bin` on the `PATH`; there the `export` line goes first.

Check:

```bash
python3.13 --version    # Python 3.13.x
ffmpeg -version | head -1
espeak-ng --version
pdftotext -v 2>&1 | head -1
```

Ubuntu Server does not install `thermald`. Where `systemctl is-active thermald` answers
`active`, disable it: `sudo systemctl mask --now thermald` (`SYSTEM_REQUIREMENTS.md` says
why).

### 1.3 Node.js

Purpose: the frontend build (Phase 6). `public/ai4artsed-frontend/package.json` asks for
Node `^20.19.0 || >=22.12.0`; Ubuntu's own package meets it (26.04: Node 22, 26.10: Node 24).

```bash
sudo apt install -y nodejs npm
```

Check: `node --version` prints v22.12 or later.

### 1.4 NVIDIA driver and CUDA toolkit 13.3

Purpose: the driver runs the card; the toolkit's `nvcc` builds `llama-server` (3.4) and
Hunyuan3D's `custom_rasterizer` (Phase 5). PyTorch brings its own CUDA runtime and cuDNN.
The driver is NVIDIA's open driver, version 580 or later.

**Ubuntu 26.04** (NVIDIA's repository):

```bash
wget https://developer.download.nvidia.com/compute/cuda/repos/ubuntu2604/x86_64/cuda-keyring_1.1-1_all.deb
sudo dpkg -i cuda-keyring_1.1-1_all.deb
sudo apt update
sudo apt install -y cuda-toolkit-13-3 nvidia-open
```

**Ubuntu 26.10** (Ubuntu's own archive: `cuda-toolkit-13` in multiverse, 13.3.1, and
Ubuntu's prebuilt open driver packages without DKMS):

```bash
sudo apt install -y cuda-toolkit-13
ubuntu-drivers list     # only where nvidia-smi does not answer yet
```

`ubuntu-drivers list` names the driver packages for the card; install the open driver
(`-open`) of version 580 or later with `sudo apt install -y`. On Ubuntu 26.10, the verified
package set is `nvidia-driver-580-open` (e.g. `580.196.07-0ubuntu0.26.10.1`) with the
prebuilt kernel module package `linux-modules-nvidia-580-open-generic-hwe-26.04` alongside
the `linux-generic-hwe-26.04` kernel (no DKMS build step).

Reboot after a new driver: `sudo reboot`.

Check:

```bash
nvidia-smi --query-gpu=name,memory.total,driver_version,compute_cap --format=csv,noheader
# the card, its memory, driver 580 or later, compute capability 12.0
/usr/local/cuda-13.3/bin/nvcc --version | tail -2    # release 13.3
/usr/local/cuda-13/bin/nvcc --version | tail -2      # the same release; Phase 5 takes this link
```

`nvcc` is not on the `PATH`; 3.4 names it in `CUDACXX`. The `nvcc` of CUDA 13.0 does not
build on glibc 2.43 (Ubuntu 26.04 and later); 13.2 and 13.3 do.

**Kernel and driver outside the automatic updates.** Purpose: the card stays usable between
two reboots. Ubuntu Server installs updates once a day by itself (`unattended-upgrades`), the
NVIDIA driver among them, and does not reboot. The loaded kernel module then keeps the old
version while the libraries carry the new one, and every process that opens the card fails
until the next reboot (`nvidia-smi`: "Failed to initialize NVML: Driver/library version
mismatch"). The kernel goes into the same exclusion: with Ubuntu's own driver packages the
module package (`linux-modules-nvidia-580-open-generic-hwe-…`) does not depend on the
kernel's version, so a kernel installed on its own boots without an NVIDIA module.

```bash
printf '%s\n' 'Unattended-Upgrade::Package-Blacklist {' '    "linux-";' '    "nvidia-";' \
    '    "libnvidia-";' '    "xserver-xorg-video-nvidia-";' '};' \
    | sudo tee /etc/apt/apt.conf.d/51unattended-upgrades-gpu
```

Check: `apt-config dump | grep Package-Blacklist` names `linux-`, `nvidia-`, `libnvidia-` and
`xserver-xorg-video-nvidia-`. Kernel and driver are then updated by hand ("Updating an
installation").

### 1.5 Firewall

Purpose: SSH and the platform open to the institution's network only. GPU service, ComfyUI,
the VoxCPM2 worker and the classifier's child processes stay closed. `ip -4 -br addr` shows
the subnet; where LAN and WLAN are separate subnets, add a pair of rules for each.

```bash
sudo apt install -y ufw
sudo ufw default deny incoming
sudo ufw default allow outgoing
sudo ufw allow from <subnet> to any port 22 proto tcp      # SSH
sudo ufw allow from <subnet> to any port 17801 proto tcp   # platform (8.3 replaces it with 443)
sudo ufw enable
```

Check: `sudo ufw status` lists the two rules and nothing else open.

---

## Phase 2 — Repository

Purpose: the installation folder as a clone of the public repository
`https://github.com/joeriben/AI4ArtsEd`, branch `main`.

```bash
mkdir -p ~/ai && cd ~/ai
git clone https://github.com/joeriben/AI4ArtsEd.git atelier
cd atelier
mkdir -p llama-server-models
```

**Path C**: the clone comes from `repository.bundle` on the medium. Mount the medium and
read which repository the bundle is of:

```bash
lsblk -f                                         # the medium's partition and label
sudo mkdir -p /mnt/medium
sudo mount -o ro /dev/sdX2 /mnt/medium
sed -n 's/^# origin: //p' /mnt/medium/ai4artsed_models/STORES.tsv
```

Where that prints `https://github.com/joeriben/AI4ArtsEd.git`, clone from the bundle:

```bash
mkdir -p ~/ai && cd ~/ai
git clone /mnt/medium/ai4artsed_models/repository.bundle atelier
cd atelier
git remote set-url origin https://github.com/joeriben/AI4ArtsEd.git
git checkout main
mkdir -p llama-server-models
```

Where it prints another address or nothing, clone from the net (first block) and take only
the stores from the medium (Phase 4, Path C). A bundle of another repository has no commit
in common with the public one, and every later `git pull --ff-only` fails in it. The medium
stays mounted for Phase 4.

Check:

```bash
git -C ~/ai/atelier remote get-url origin    # https://github.com/joeriben/AI4ArtsEd.git
git -C ~/ai/atelier status --short --branch  # ## main...origin/main, nothing else
```

**The checkout only receives changes.** It is updated with `./update.sh` (section
"Updating"); nothing is committed in it and no tracked file is edited by hand. A local
commit on `main` makes every later `git pull --ff-only` fail, and a locally changed tracked
file blocks every pull that changes the same file. Settings, keys and models lie in files
and folders `.gitignore` keeps out of the repository.

---

## Phase 3 — Python venv and llama-server

### 3.1 venv

Purpose: the platform's Python environment in `venv/`.

```bash
cd ~/ai/atelier
python3.13 -m venv venv
./venv/bin/python -m pip install --upgrade pip
```

Check: `./venv/bin/python --version` prints Python 3.13.x.

### 3.2 PyTorch

Purpose: the PyTorch nightly for CUDA 13.0 that the platform is pinned to. It is installed
first, from this file only; its notes say why the wheels are named by URL.

```bash
./venv/bin/python -m pip install -r deployment/requirements-torch.txt
```

Check:

```bash
./venv/bin/python -c "
import torch
assert 'cu130' in torch.__version__, torch.__version__
assert torch.cuda.is_available()
print(torch.__version__, torch.cuda.get_device_name(0))"
```

### 3.3 Packages of the DevServer and the GPU service

Purpose: everything else the two services import.

```bash
./venv/bin/python -m pip install -r requirements.txt
./venv/bin/python -m pip install -r deployment/requirements-git.txt     # MMAudio, ImageBind, PyTorchVideo, sox
./venv/bin/python -m pip install -r deployment/requirements-spacy.txt   # NER models of the name check
```

Check:

```bash
./venv/bin/python -c "
import torch, flask, diffusers, transformers, spacy, mmaudio, imagebind
spacy.load('de_core_news_lg'); spacy.load('xx_ent_wiki_sm')
print('venv OK', torch.__version__)"
```

### 3.4 llama-server (engine of the safety classifier)

Purpose: the binary the GPU service starts the safety classifier with. It is built on this
machine with CUDA for `sm_120`; no package provides it, and a binary built for another
architecture does not run here. Without it, every check that asks the classifier (prompts,
images, person names) gives no verdict and blocks the run.

The commit is pinned to `59d8402` (`SOFTWARE_VERSIONS.md`): the GPU service starts the child
with `--fit`, `-cram` and other options an older checkout rejects.

```bash
cd ~/ai/atelier
git clone https://github.com/ggml-org/llama.cpp.git llama.cpp
git -C llama.cpp checkout 59d8402
CUDACXX=/usr/local/cuda-13.3/bin/nvcc cmake -S llama.cpp -B llama.cpp/build \
    -DCMAKE_BUILD_TYPE=Release -DGGML_CUDA=ON -DCMAKE_CUDA_ARCHITECTURES=120
cmake --build llama.cpp/build --target llama-server -j "$(nproc)"
```

On **Ubuntu 26.10** (OpenSSL 4.0) the pinned commit stops in its bundled cpp-httplib
(`const X509_NAME`); add `-DCMAKE_CXX_FLAGS=-fpermissive` to the `cmake -S` line there.

Check:

```bash
llama.cpp/build/bin/llama-server --version    # version: <n> (59d8402…)
```

The GPU service finds the binary at `<AI_TOOLS_BASE>/llama.cpp/build/bin/llama-server`
(`LLAMA_SERVER_BIN` names another one). The child processes listen on loopback from
`GPU_SERVICE_PORT + 17` upwards, 40 ports (17820–17859); their registry lies in
`run/gpu-service-17803/`.

### 3.5 Check of the prerequisites

Purpose: one look at everything Phases 1 to 3 set up.

```bash
./check_prerequisites.sh
```

Check: the script ends without an error. It checks, among other things, the compute
capability 12.0, Python 3.13, the `nvcc` of 13.3 and the commit of `llama-server`.

---

## Phase 4 — Models

Purpose: the model weights in the stores of the installation folder. One path is chosen;
4.D follows on every path. `MODELS_REQUIRED.md` lists every checkpoint with its source.
With every model of Path A the stores take about 585 GB: 4.5 GB for the safety
classifier, about 450 GB below `dlbackend/ComfyUI/models/`, about 130 GB in
`huggingface/`. The modules of 4.D add to that (the Latent Text Lab alone up to 286 GB).

### 4.0 ComfyUI (Paths A and B)

Purpose: ComfyUI's checkout at its pinned release, before any model lands in its
`models/` folder (`git clone` refuses a folder that already holds files). Path C skips
this step: the medium carries the checkout.

```bash
mkdir -p ~/ai/atelier/dlbackend
cd ~/ai/atelier/dlbackend
git clone https://github.com/comfyanonymous/ComfyUI.git
git -C ComfyUI checkout v0.44.2
```

Check: `git -C ComfyUI describe --tags` prints `v0.44.2` (`SOFTWARE_VERSIONS.md`).

### 4.A Path A — download

**4.A.1 Image and video models (about 134 GB).** Stable Diffusion 3.5 Large and Large
Turbo are gated on Hugging Face, and `download_models.sh` stops at the first of them
without a token. Signed in on huggingface.co, accept the licence on both pages and create
an access token of the type "Read" (Settings → Access Tokens):

- https://huggingface.co/stabilityai/stable-diffusion-3.5-large
- https://huggingface.co/stabilityai/stable-diffusion-3.5-large-turbo

```bash
cd ~/ai/atelier
source ./_paths.sh              # HF_HOME=<installation folder>/huggingface
./venv/bin/hf auth login        # writes the token to $HF_HOME/token
./download_models.sh
```

The script downloads SD 3.5 Large, SD 3.5 Large Turbo, SDXL Base, CLIP-L, CLIP-G, T5-XXL,
LTX-Video and the Wan 2.2 14B video stack (text-to-video and image-to-video, four LightX2V
LoRAs, the umt5 text encoder, `wan_2.1_vae`). It skips files that are there, so a second run
resumes. The download scripts send the token from `$HF_HOME/token`, or from `HF_TOKEN` where
that is set (`_lib.sh`). Flux 2 comes from `./download_flux2.sh` (about 85 GB), FLUX 3 Image
Klein from `./download_flux3.sh` (about 20 GB, gated; `MODELS_REQUIRED.md`, section 5). The
Flow makes pictures from pictures with it (`flux3_multi`), and Qwen 3.8 27B writes the
prompts for that: `./download_llm_models.sh qwen3.8:27b`, then Phase 8.7.

Check: a second `./download_models.sh` downloads nothing.

**4.A.2 Local language and image-reading models.** Which models are needed follows from
the model roles of `devserver/user_settings.json`. The first command writes that file
with the local preset (7.A.1 says what it reads and writes); the second downloads every model a role of it names, and the image-reading model
`qwen3-vl:4b` (or the one `RESONA_VIEW_VLM_MODEL` names):

```bash
cd ~/ai/atelier
./venv/bin/python devserver/scripts/write_initial_settings.py \
    && ./download_llm_models.sh
```

Where `user_settings.json` exists already, the first command leaves it and says so; run
`./download_llm_models.sh` on its own then. A single model is installed by its alias,
e.g. `./download_llm_models.sh qwen3-vl:8b`. The table of aliases is
`devserver/config/local_llm_weights.json`. The files ComfyUI runs Qwen 3.5 and 3.8 from
are written in 8.7, once the services run. The safety classifier is not in this table;
Phase 5 makes its files.

Check: `ls dlbackend/ComfyUI/models/llm/` lists one folder per installed model.

**4.A.3 Media stations (about 105 GB, plus about 16 GB in the Hugging Face cache).**
Stable Audio 3, ImageBind, MMAudio, HeartMuLa, Hunyuan3D 2 and the media readers run as
ComfyUI nodes from `dlbackend/ComfyUI/models/<station>/`. The three Stable Audio 3
repositories are gated; with the account of 4.A.1, accept the licence on each page:

- https://huggingface.co/stabilityai/stable-audio-3-medium
- https://huggingface.co/stabilityai/stable-audio-3-small-music
- https://huggingface.co/stabilityai/stable-audio-3-small-sfx

```bash
cd ~/ai/atelier
./download_media_models.sh                 # every station
./download_media_models.sh heartmula-3b    # or single aliases, or one station (media_reading)
```

The table is `devserver/config/local_media_weights.json` (`MODELS_REQUIRED.md`,
section 1a).

Check: a second `./download_media_models.sh` downloads nothing.

**4.A.4 On first use.** Smaller Diffusers checkpoints of the GPU service and utility
models load into `huggingface/hub/` the first time a run needs them; that first run takes
longer.

### 4.B Path B — from an old installation

Purpose: the stores, the configuration and the knowledge library of the old installation
in the new installation folder. The list of stores is the one `transfer_models.sh` fills
a medium from (Path C). Of `llama-server-models/` only the safety classifier comes over:
the platform runs no other GGUF.

**Over the network**, run on the new server:

```bash
OLD=<user>@<old server address>
OLD_DIR=<old-install-dir>                # absolute path on the old server
NEW=~/ai/atelier
STORES="llama-server-models/shieldstral-3b dlbackend/ComfyUI/models
        gpu_service/weights gpu_service/ext_weights gpu_service/.checkpoints
        resources huggingface/hub huggingface/datasets piper/models
        cache/u2net cache/supertonic devserver/exports/knowledge_library"
for s in $STORES; do
    if ssh "$OLD" test -d "$OLD_DIR/$s"; then
        mkdir -p "$NEW/$s"
        rsync -a --info=progress2 "$OLD:$OLD_DIR/$s/" "$NEW/$s/"
    else
        echo "not on the old server: $s"
    fi
done

# custom nodes of other authors; the platform's own package is linked in Phase 5
rsync -a --exclude='__pycache__' --exclude='.git' --exclude='ai4artsed_comfyui' \
    "$OLD:$OLD_DIR/dlbackend/ComfyUI/custom_nodes/" "$NEW/dlbackend/ComfyUI/custom_nodes/"

# settings and key files
rsync -a "$OLD:$OLD_DIR/devserver/user_settings.json" "$NEW/devserver/"
rsync -a "$OLD:$OLD_DIR/devserver/"'*.key' "$NEW/devserver/"
chmod 600 "$NEW"/devserver/*.key

# areas and duplicate index of the knowledge library
for f in devserver/exports/json/knowledge_areas.json \
         exports/knowledge_uploads/doc_hash_index.json; do
    if ssh "$OLD" test -f "$OLD_DIR/$f"; then
        mkdir -p "$NEW/$(dirname "$f")"
        rsync -a "$OLD:$OLD_DIR/$f" "$NEW/$f"
    fi
done
```

An old installation that keeps its hub cache in `~/.cache/huggingface/hub/` of its user,
or `llama-server-models/` beside its installation folder, is copied from there into the
same target.

**On the same disk** (Phase 0: the old installation folder lies on this machine): the
same stores as hard links. They take no further space, and the old installation keeps
its files. Both folders belong to the same Linux user, and `OLD_DIR` is an absolute path.

```bash
OLD_DIR=<old-install-dir>
NEW=~/ai/atelier
stat -c '%d %n' "$OLD_DIR" "$NEW"        # the same number twice: the same filesystem
STORES="llama-server-models/shieldstral-3b dlbackend/ComfyUI/models
        gpu_service/weights gpu_service/ext_weights gpu_service/.checkpoints
        resources huggingface/hub huggingface/datasets piper/models
        cache/u2net cache/supertonic devserver/exports/knowledge_library"
for s in $STORES; do
    if [ -d "$OLD_DIR/$s" ]; then
        mkdir -p "$NEW/$s"
        rsync -a --link-dest="$OLD_DIR/$s/" "$OLD_DIR/$s/" "$NEW/$s/"
    else
        echo "not in the old installation: $s"
    fi
done
rsync -a --exclude='__pycache__' --exclude='.git' --exclude='ai4artsed_comfyui' \
    "$OLD_DIR/dlbackend/ComfyUI/custom_nodes/" "$NEW/dlbackend/ComfyUI/custom_nodes/"
cp -p "$OLD_DIR"/devserver/user_settings.json "$OLD_DIR"/devserver/*.key "$NEW/devserver/"
chmod 600 "$NEW"/devserver/*.key
for f in devserver/exports/json/knowledge_areas.json \
         exports/knowledge_uploads/doc_hash_index.json; do
    if [ -f "$OLD_DIR/$f" ]; then
        mkdir -p "$NEW/$(dirname "$f")"
        cp -p "$OLD_DIR/$f" "$NEW/$f"
    fi
done
```

Deleting the old installation folder later leaves the new one's files in place. Both
installations use the same ports and the same systemd units; 8.1 says how the new one
takes them over.

Check, on either way:

```bash
du -sh "$NEW"/llama-server-models/shieldstral-3b "$NEW"/dlbackend/ComfyUI/models "$NEW"/huggingface/hub
find "$NEW/dlbackend/ComfyUI/models" -xtype l              # prints nothing
find "$NEW/dlbackend/ComfyUI/models" -lname "$OLD_DIR/*"   # same disk: prints nothing
```

A link that the first `find` prints points into a store not copied yet (on older
installations often `heartlib/ckpt/`); copy that store the same way. A link the second
`find` prints still points into the old folder and breaks when that folder goes; replace
it with a relative link inside the new folder.

### 4.C Path C — installation medium

Purpose: the stores from a medium instead of the network. The medium mirrors an
installation folder: each store lies at the same path below the medium's
`ai4artsed_models/` as below the installation folder, and `transfer_models.sh` holds the
one list of stores (`STORES`) that both directions read.

On the medium: the safety classifier's GGUFs; the ComfyUI checkout with custom nodes and
model folders (without `venv`, `input`, `output`, `temp`, `user`); the heartlib checkout
(without `venv`); the GPU service's MMAudio and ImageBind weights; `resources/`; the
operator's knowledge library; the Hugging Face hub and datasets caches; the Piper voices;
the rembg and Supertonic weights; the repository as `repository.bundle`; after `iso`, the
Ubuntu Server ISO. Not on the medium: key files, `user_settings.json`, the Hugging Face
token, venvs, `run/`, `llama.cpp/`. A venv holds the absolute paths and the compiled
extensions of the machine it was built on; Phases 3 and 5 build the venvs anew.

**Preparing a disk.** The medium needs ext4, which holds symbolic links. For `boot` it
also needs a GPT partition table with an EFI system partition. This erases the disk;
`lsblk` shows its device, here `/dev/sdX`:

```bash
sudo parted -s /dev/sdX -- mklabel gpt \
    mkpart EFI fat32 1MiB 201MiB set 1 esp on \
    mkpart <label> ext4 201MiB 100%
sudo mkfs.vfat -F 32 -s 1 -n EFI /dev/sdX1    # -s 1: FAT32 needs that many clusters at 200 MiB
sudo mkfs.ext4 -L <label> /dev/sdX2
```

**Filling it, on the server that has the models** (`MEDIUM` is the folder on the mounted
medium):

```bash
cd ~/ai/atelier
MEDIUM=/run/media/$USER/<label>/ai4artsed_models
./transfer_models.sh list                      # where each store lies here
./transfer_models.sh fill "$MEDIUM" --dry-run
./transfer_models.sh fill "$MEDIUM"
./transfer_models.sh iso "$MEDIUM"             # Ubuntu Server ISO, about 3 GB download
./transfer_models.sh boot "$MEDIUM" --dry-run
sudo ./transfer_models.sh boot "$MEDIUM"       # the medium starts the installer (1.1)
```

- `fill` copies only what is missing on a second run, and stops with a symbolic link in
  a store that is absolute or leads out of the installation folder (replace it with a
  relative link and fill again). It writes `STORES.tsv` (every store with its path and,
  for a checkout, its commit; the Python and CUDA versions of the two venvs),
  `repository.bundle`, `README.md` and `fill.log`. The bundle holds commits only and is
  the public repository: from this checkout where its origin is
  `https://github.com/joeriben/AI4ArtsEd.git`, else from the clone `--public-repo DIR`
  names, which has to be on `main`. A fill that stops leaves `STORES.tsv` at
  `state: incomplete`, and the restore refuses such a medium.
- The medium carries the knowledge library of the server it is filled on; `fill` says
  how many documents it copies.
- `iso` takes the newest point release of Ubuntu 26.04 Server and checks it against the
  signed `SHA256SUMS`.
- `boot` copies Ubuntu's signed boot loader from that ISO to the medium's EFI partition
  and writes a `grub.cfg` that starts the installer from the ISO; Secure Boot can stay
  on. It refuses the disk of the running system.

**Restoring it, on the new server**, directly after Phase 2, as the platform user (not
with sudo):

```bash
cd ~/ai/atelier
./transfer_models.sh restore /mnt/medium/ai4artsed_models --dry-run
./transfer_models.sh restore /mnt/medium/ai4artsed_models
```

Each store goes to its path below the installation folder, or where `_paths.sh` puts it
when `HF_HOME`, `HF_HUB_CACHE`, `PIPER_HOME`, `U2NET_HOME` or `AI_TOOLS_BASE` is set. The
restore stops before copying when `dlbackend/ComfyUI` or `heartlib` exists as a checkout
at another commit than the medium's, and warns when the medium was filled at another
platform commit than this checkout's. It copies the knowledge library only into an
installation that holds no document yet, and says which it does.

Check: the restore ends by listing every link that points at nothing; the list is empty.
The log is `logs/transfer_models_restore.log`. Phase 3 follows; 4.0 is skipped.

### 4.D Modules with their own download (every path)

Purpose: the weights and data of single instruments and output configs, which none of the
paths above brings complete. Each script skips what is present, so on Paths B and C it
fetches only what is missing; `download_piper.sh` and `download_voxcpm.sh` also build the
venvs of Piper and VoxCPM2, which no path copies.

| Script | For | Target | Size |
|---|---|---|---|
| `./download_piper.sh` | speech output `piper_standard`, 15 voices for the platform languages | `piper/` (venv and voices) | |
| `./download_voxcpm.sh` | speech output VoxCPM2; the backend starts its worker (port 17805) | `voxcpm/` (venv), weights in `huggingface/` | |
| `./download_bbq.sh` | Bias Archaeology: BBQ, 58,492 questions, CC BY 4.0 | `resources/bbq/` | |
| `./download_blender.sh` | Blender 4.5.9 LTS from blender.org: the previews of 3D objects, the objects of the 3D window of Flow, its "Render" and "Save as Blender file". The platform takes this one before one of the system; `BLENDER_PATH` names another. The package of Ubuntu 26.10 (5.0.1) is built without OpenImageDenoise and leaves the rendered pictures grainy | `blender/` | 1.2 GB (378 MB fetched) |
| `./download_scene3d_library.sh` (after `./download_blender.sh`) | the library of the 3D window of Flow ("Edit by hand"): 658 objects from Poly Haven (CC0), Objaverse/Sketchfab (CC BY 4.0, CC0) and Microsoft Rocketbox (MIT), and 21 grounds such as grass, sand and paving from Poly Haven and ambientCG (CC0). Blender prepares 346 of them, in about half an hour; without Blender they are left out, as are the two buttons of the window that render the scene and save it as a Blender file. Without the library the window opens with the cards from the table alone, on a smooth floor; run again, it fetches only what is missing. The first picture Blender renders on a new machine takes about three minutes, the following ones seconds | `cache/scene3d_library/` | 1.5 GB (6.8 GB are fetched and deleted again) |
| `./download_winobias.sh` | Coreference Test: WinoBias; the kids level uses `devserver/config/winobias_curated.json` and needs no download | `huggingface/` (datasets) | |
| `./download_knowledge.sh` | originals of the UNESCO area of the knowledge library; titles that come back as HTML are saved by hand | `resources/knowledge_originals/unesco/` | |
| `./download_knowledge_embeddings.sh` | CPU-only multilingual INT8 ONNX embedding model for hybrid knowledge-library search (`devserver/config/knowledge_embedding.json`, 0 MB VRAM) | `huggingface/` | about 297 MB |
| `./download_textlab_models.sh` | Latent Text Lab, the models of the two bias instruments; `SCENARIOS=qwen`, `mixed` or `history` downloads one scenario | `huggingface/`, linked into `dlbackend/ComfyUI/models/llm/` | qwen about 58, mixed about 190, history about 82, all about 286 GB |
| `./download_qwen.sh` | image editing `qwen_img2img`; `QWEN_WITH_2511=true` adds `qwen_2511_multi` | `dlbackend/ComfyUI/models/` | |
| `./download_commoncanvas.sh` | `commoncanvas_xl_c` (ComfyUI) and `commoncanvas_xl_c_diffusers` (GPU service) | `dlbackend/ComfyUI/models/checkpoints/`, `huggingface/` | |

Local image, video and audio readers run inside ComfyUI and are installed through
`./download_llm_models.sh` (4.A.2, e.g. `qwen3-vl:8b`) and
`./download_media_models.sh media_reading` (4.A.3); no separate GPU-service media-reader
download is required.

Without its files, an output config is missing from the platform's model lists. The
diffusers variant of CommonCanvas is the exception: it downloads its repository the first
time it loads, inside the GPU slot, and holds the card for that time.

Check, once the platform runs (Phase 9): signed in, `/api/models/availability?force_refresh=true`
lists the configs as available (9.4).

---

## Phase 5 — ComfyUI venv, nodes and safety classifier

### 5.1 ComfyUI's venv

Purpose: ComfyUI's own Python environment in `dlbackend/ComfyUI/venv`, apart from the
platform's venv. `torchaudio` is named because ComfyUI's `requirements.txt` no longer
lists it while the media stations import it; `constraints.txt` pins torch 2.15.0,
torchvision 0.29.2 and torchaudio 2.11.1, whatever PyPI holds on the day.

```bash
cd ~/ai/atelier/dlbackend/ComfyUI
python3.13 -m venv venv
./venv/bin/python -m pip install \
    -c ~/ai/atelier/comfyui_nodes/ai4artsed_comfyui/constraints.txt \
    -r requirements.txt torchaudio
```

Check: `./venv/bin/python -c "import torch, torchaudio; print(torch.__version__, torch.cuda.is_available())"`
prints 2.15.0 (with its CUDA suffix) and `True`.

### 5.2 The platform's nodes and the media libraries

Purpose: the platform's node package linked into ComfyUI, its Python requirements, and
the libraries of the media stations (`install_comfyui_media_libs.sh`: stable-audio-tools,
heartlib, MMAudio, ImageBind, hy3dgen and Hunyuan3D's CUDA extension `custom_rasterizer`).

```bash
~/ai/atelier/install_comfyui_nodes.sh
```

The extension is built with the `nvcc` of `CUDA_HOME` (`/usr/local/cuda-13`, the link of
1.4, else `/usr/local/cuda`; without either the script stops before installing anything,
and `SKIP_RASTERIZER=1` leaves the extension out). For the build it clones Hunyuan3D-2 at
its pinned commit, so this step needs network access on every path. heartlib is installed
from its pinned commit, or from `heartlib/` where the medium brought it.

Check:

```bash
ls -la ~/ai/atelier/dlbackend/ComfyUI/custom_nodes/
# ai4artsed_comfyui -> …/comfyui_nodes/ai4artsed_comfyui (a link)
~/ai/atelier/dlbackend/ComfyUI/venv/bin/python -m pip show transformers kernels | grep -E '^(Name|Version)'
# transformers 5.17.0, kernels 0.16.x
```

The script ends with an import check of every library (`ok` per line). Hunyuan3D needs
transformers 5.17.0; another version ends every Hunyuan3D run with "Error(s) in loading
state_dict for SingleImageEncoder". The package's language-model nodes call the DevServer
(`POST /api/chat/proxy` on `AI4ARTSED_DEVSERVER_URL`, else `http://127.0.0.1:$PORT`); the
ComfyUI unit of 8.1 sets `PORT`.

**Harmless messages.** Three messages of the installation and the first start need no
step:

- in ComfyUI's venv, the pip resolver warns that `hy3dgen` requires `fastapi`, `gradio`
  and `uvicorn`: the package is installed with `--no-deps`, and the platform's nodes use
  none of the three;
- torchao 0.15.0 in the platform's venv says it skips its C++ extensions because they do
  not match the torch nightly (pytorch/ao#2919); the services run without them;
- the backend says ComfyUI's input directory does not exist: ComfyUI creates `input/`,
  `output/`, `temp/` and `user/` at its first start.

### 5.3 Safety classifier

Purpose: the two files of `shieldstral:3b` in `llama-server-models/shieldstral-3b/`.
Without them every check that asks the classifier blocks the run. On Paths B and C, where
the old installation or the medium held both, the script only reads them back, as below,
and stops on a file that fails.

```bash
cd ~/ai/atelier
./download_safety_classifier.sh
```

It downloads `mistralai/Shieldstral-1.0-3B` at its pinned revision (about 8 GB, not
gated), converts it on the CPU with the converter of the llama.cpp clone of 3.4, writes
the chat template `gpu_service/data/shieldstral-3b.chat_template.jinja` into the model
file and reads both files back. It runs in ComfyUI's venv because the model's tokenizer
needs transformers 5.

Check:

```bash
ls -l llama-server-models/shieldstral-3b/
# Shieldstral-1.0-3B-Q8_0.gguf (3.7 GB), mmproj-F16.gguf (0.8 GB)
```

---

## Phase 6 — Frontend

Purpose: the built frontend in `dist/`, which the backend serves.

```bash
cd ~/ai/atelier/public/ai4artsed-frontend
npm ci                  # installs package-lock.json as it is
npm run type-check
npm run build
```

Check: `ls dist/index.html`.

---

## Phase 7 — Configuration and API keys

The backend reads two kinds of files: `devserver/user_settings.json` (model roles, safety
level, language; editable on the settings page once the backend runs) and one
`devserver/<provider>.key` per external provider. API keys stand only in `*.key` files,
never in a JSON file; `.gitignore` keeps both out of the repository.

### 7.A Paths A and C

**7.A.1 `user_settings.json`.** Purpose: the settings file the backend needs to start
(without it the backend stops with "FATAL: user_settings.json not found"). 4.A.2 has
written it. Where it has not (Path C, or Path A without 4.A.2):

```bash
cd ~/ai/atelier
./venv/bin/python devserver/scripts/write_initial_settings.py \
    && ./download_llm_models.sh
```

The script writes the file from two tracked files: from `devserver/user_settings.json.example` the safety level `kids`,
`DSGVO_CONFORMITY` `true`, no external provider and the safety classifier; from
`devserver/hardware_matrix.defaults.json` the model roles of its one local preset
(`local_preset`, `local/qwen3.5:4b` in every role) and its vision preset
(`vision_preset`, `local/qwen3-vl:8b`). Every role then names a local model, and none needs a key. `--print`
shows what the script would write. It never changes an existing file.

Check: `ls -l devserver/user_settings.json`. The backend stops at its start when one of
the four stage roles is empty and, at every safety level but `research`, when
`SAFETY_MODEL` is empty.

**7.A.2 API keys (optional).** Purpose: external providers for roles that are to name
one. Without a key, every role has to name a local model.

| Provider | Key file | Region, GDPR | Sign-up |
|---|---|---|---|
| Mistral | `devserver/mistral.key` | EU, compliant | https://console.mistral.ai/ |
| IONOS | `devserver/ionos.key` | EU, compliant | https://cloud.ionos.com/ |
| Mammouth | `devserver/mammouth.key` | EU, compliant | https://mammouth.ai/ |
| OpenAI | `devserver/openai.key` | US | https://platform.openai.com/ |
| Anthropic | `devserver/anthropic.key` | US | https://console.anthropic.com/ |
| OpenRouter | `devserver/openrouter.key` | US; the platform calls the EU host | https://eu.openrouter.ai/ |

Each file holds the key on one line (lines starting with `#` are ignored):

```bash
cd ~/ai/atelier/devserver
(umask 077; echo "<key>" > mistral.key)    # mode 600 from the first byte
```

For an installation that has to be GDPR compliant, Mistral (and Mammouth or IONOS) are
the providers to configure. **AWS Bedrock** (`bedrock`, the seventh provider in
`devserver/config/llm_providers.json`) uses no `.key` file and is optional: install
`boto3` first (`~/ai/atelier/venv/bin/python -m pip install boto3`; `requirements.txt`
leaves `boto3` commented out). The backend calls `bedrock-runtime` in hardcoded
`eu-central-1` via the standard AWS SDK credential chain (`AWS_ACCESS_KEY_ID` and
`AWS_SECRET_ACCESS_KEY` via a systemd drop-in in 8.1 or `devserver/setup_aws_env.sh`
when using the manual start scripts, `~/.aws/credentials`, or an IAM role).

Check: `ls -l devserver/*.key` shows `-rw-------` for every file.

**7.A.3 Admin account.** A new installation has an admin account without a password and
no settings password; 8.5 sets both.

### 7.B Path B

Purpose: check the copied configuration. `user_settings.json`, the key files and
`settings_password.key` came over in 4.B; the lab database (`devserver/var/lab.db`) did
not, and 8.5 sets the admin account anew.

```bash
cd ~/ai/atelier
ls -la devserver/*.key devserver/user_settings.json     # every key -rw-------
./venv/bin/python devserver/scripts/write_initial_settings.py
```

The script leaves the existing file as it is and names its safety level, its
`DSGVO_CONFORMITY`, its external provider and its `SAFETY_MODEL`. An older file may set
the safety level `research` (no filtering), `DSGVO_CONFORMITY` `false`, or another
`SAFETY_MODEL` than `shieldstral:3b`, the one model the GPU service runs as classifier;
with another name every check that asks the classifier blocks the run. These settings are
changed on the settings page once 8.5 has set its password (`SAFETY_MODEL` in the section
"Local Safety Model"). A copied `settings_password.key` that holds a password earlier
versions built into the code is refused, and 8.5 sets a new one.

Where the old Linux user had another name, rewrite the absolute paths in the file:

```bash
sed -i 's#/home/<old user>/#/home/<new user>/#g' devserver/user_settings.json
```

Where `user_settings.json` did not come over, write it as in 7.A.1.

---

## Phase 8 — Services and access

### 8.1 systemd units

Purpose: the three services start with the machine and restart after a failure.

Where an old installation runs on the same machine (4.B, same disk), stop it first; the
units below have the same names and take over from it:

```bash
sudo systemctl stop ai4artsed-backend ai4artsed-comfyui ai4artsed-gpu
```

```bash
cd ~/ai/atelier
sudo ./install_systemd_services.sh
```

The script writes and enables, each running as the user who called `sudo`:

- `ai4artsed-gpu.service` (port 17803);
- `ai4artsed-comfyui.service` (port 17804), after the GPU service;
- `ai4artsed-backend.service` (port 17801, and its machine listener on `127.0.0.1:17811`),
  after both; it builds the search index of the knowledge library before every start (8.6);
- `/etc/sudoers.d/ai4artsed-comfyui`, which allows the service user
  `sudo -n /usr/bin/systemctl restart ai4artsed-comfyui.service` and nothing else: the GPU
  service restarts ComfyUI with it when it loses ComfyUI's VRAM report.

The backend unit sets `COMFYUI_AUTO_START=false`, so systemd alone starts ComfyUI. The GPU
and ComfyUI units carry `AI4ARTSED_MACHINE_URL=http://127.0.0.1:17811`: GPU leases and the
nodes' chat proxy go to the backend's machine listener, whose threads no browser stream
holds. All three units set `LimitNOFILE=65536`. The
script writes `cloudflared.service` only where `/etc/cloudflared/config.yml` exists
(Appendix). Settings of the units that do not come from the script (8.3, Appendix) go
into drop-in files below `/etc/systemd/system/<unit>.d/`, which a second run of the
script leaves in place.

Check: `systemctl is-enabled ai4artsed-gpu ai4artsed-comfyui ai4artsed-backend` prints
`enabled` three times.

### 8.2 Access in the institution's network

Purpose: the devices in the institution's LAN and WLAN open the platform at

```
http://<server address>:17801
```

The firewall rules of 1.5 let this port through from the institution's subnet only. A
guest WLAN that isolates its clients does not reach the server. The session cookie is
marked `Secure` only for a request that came over HTTPS
(`devserver/my_app/utils/transport_security.py`); over this address it is not, and
signing in holds. Microphone, camera and clipboard work only in a secure context, which
`http://<server address>` is not; for recording, the camera and copying, 8.3 sets up
HTTPS.

### 8.3 HTTPS through Caddy (standard for a shared WLAN)

Purpose: HTTPS for every device, and the backend reachable only through the proxy. The
platform's server (waitress) terminates no TLS. Caddy on the same machine does, forwards
to `127.0.0.1:17801` and reports the scheme in `X-Forwarded-Proto`; the backend believes
that header only from `TRUSTED_PROXY` (default `127.0.0.1`, `devserver/config.py`).

```bash
sudo apt install -y caddy
```

`/etc/caddy/Caddyfile`, one of the two:

- with a certificate of the institution for a host name in its DNS, which the devices
  trust already (key and certificate `root:caddy`, mode `0640`):
  ```
  ai4artsed.example.org {
      tls /etc/caddy/certs/ai4artsed.crt /etc/caddy/certs/ai4artsed.key
      reverse_proxy 127.0.0.1:17801
  }
  ```
- with Caddy's own CA, where there is no certificate and no host name:
  ```
  https://<server address> {
      tls internal
      reverse_proxy 127.0.0.1:17801
  }
  ```
  Caddy writes its root certificate at its first start to
  `/var/lib/caddy/.local/share/caddy/pki/authorities/local/root.crt`. Every device that
  opens the platform needs it as a trusted root (through the institution's device
  management, or by hand); otherwise the browser warns and refuses the secure context.

```bash
sudo systemctl reload caddy
```

The backend then listens on the loopback address only (`HOST` in `devserver/config.py`),
and the firewall lets port 443 through instead of 17801:

```bash
sudo mkdir -p /etc/systemd/system/ai4artsed-backend.service.d
printf '[Service]\nEnvironment=HOST=127.0.0.1\n' \
  | sudo tee /etc/systemd/system/ai4artsed-backend.service.d/host.conf
sudo systemctl daemon-reload
sudo ufw allow from <subnet> to any port 443 proto tcp
sudo ufw delete allow from <subnet> to any port 17801 proto tcp
```

(Before 8.4 the services are not running yet; where they are, `sudo systemctl restart
ai4artsed-backend` applies the drop-in.)

Check, once the backend runs: `ss -tlnp | grep 17801` shows `127.0.0.1:17801`, and the
devices open `https://<host name or address>`.

Behind Caddy the backend sees every device as the server itself (127.0.0.1): the routes
reserved for the server's own services (the chat proxy of the ComfyUI nodes, the GPU
lease) then answer every device in the network without a sign-in, and the failed
sign-ins of all devices count against one shared limit.

`SESSION_COOKIE_SECURE=true` or `=false` in the backend's environment fixes the cookie
flag for every request; an installation needs neither, and any other value stops the
start.

### 8.4 Start the services

```bash
sudo systemctl start ai4artsed-gpu ai4artsed-comfyui ai4artsed-backend
```

Check: `systemctl is-active ai4artsed-gpu ai4artsed-comfyui ai4artsed-backend` prints
`active` three times; `journalctl -u ai4artsed-backend -n 50` shows the start. Until
8.5 the admin account has no password, and every `/api/` route behind the sign-in
answers `sign_in_required`.

### 8.5 Admin account and settings password

Purpose: the admin's password and the settings password. Every new password is checked
against a list of passwords known from breaches; without the list no password can be
set. Run as the platform user:

```bash
cd ~/ai/atelier
./download_password_blocklist.sh                           # about 9.6 MB into resources/
./venv/bin/python devserver/scripts/set_admin_account.py
```

The script asks for the admin's user name, email address and password, and on request
sets the settings password to the same password (stored as a hash in
`devserver/settings_password.key`). It prints the path of the lab database it changes;
where the service sets `AI4ARTSED_DB_PATH` or `AI4ARTSED_PASSWORD_BLOCKLIST`, run the
commands with the same values. The same command changes both passwords later.

Check: sign in on the tab "Course leader" with that user name or email address (9.2).

Course-leader accounts are made on the settings page (the gear in the header), tab
"Member management": the admin enters an email address and copies an invitation text
with a link (valid 7 days for an account that never had a password, 24 hours otherwise);
the course leader sets their own password with it. The tab "Scheduling" next to it holds
the date requests of the courses.

### 8.6 Knowledge library

Purpose: the documents the knowledge library advises from, and the search index over
them. The repository brings the condensations of the UNESCO publications
(`devserver/my_app/knowledge/library/unesco/`, the area "UNESCO — value alignment") and
of the research literature (`devserver/my_app/knowledge/library/research/`). The
documents uploaded on the settings page, tab "Knowledge Library", belong to the
installation: `devserver/exports/knowledge_library/`, the areas in
`devserver/exports/json/knowledge_areas.json`, the originals in
`resources/knowledge_originals/`, the duplicate index in
`exports/knowledge_uploads/doc_hash_index.json`. Paths B and C brought them; a new
installation starts without.

To enable cross-lingual hybrid search (FTS5 + local CPU-only dense embeddings, 0 MB VRAM),
fetch the pinned INT8 ONNX model from `devserver/config/knowledge_embedding.json` once
(about 297 MB into `huggingface/`):

```bash
cd ~/ai/atelier
./download_knowledge_embeddings.sh
```

The index `devserver/exports/knowledge_index.sqlite` is built incrementally by the backend
unit before every start, by every upload or curation edit, and by the button "Reindex" in
the tab (unchanged windows reuse cached vectors by content hash; without the embedding
model, search degrades cleanly to FTS5). By hand:

```bash
cd ~/ai/atelier
./venv/bin/python devserver/scripts/build_knowledge_index.py
# [knowledge-index] INFO Index built at …/knowledge_index.sqlite: N docs, …
```

An upload converts PDF and DOCX files in a venv of its own, so that Docling and its torch
stay out of the platform's venv:

```bash
cd ~/ai/atelier
python3.13 -m venv venvs/knowledge
venvs/knowledge/bin/pip install -r devserver/scripts/requirements_knowledge.txt
```

Check: `ls venvs/knowledge/bin/python`. Without this venv an upload ends with
"Docling-venv fehlt" in the job log; the documents already in the library are not
affected.

### 8.7 Local language models in ComfyUI's format

Purpose: the files ComfyUI runs Qwen 3.5 and 3.8 from
(`dlbackend/ComfyUI/models/text_encoders/`). `./convert_llm_weights.sh` writes them from
the folders of 4.A.2 and computes the 8- and 4-bit formats on the card under a lease of
the backend's GPU gate, which it finds on `PORT`:

```bash
cd ~/ai/atelier
PORT=17801 ./convert_llm_weights.sh
```

For every installed model it writes the file of the table's default format, and ends
with "nothing to write" when none is missing. On every card, Qwen 3.8 27B and Qwen 3.5
27B run only from their 4-bit files (`nvfp4`, `"required": true`); until one is
written, the platform's model lists leave that model out. Run the script again after
every `./download_llm_models.sh`.

Check, where the settings name one of the two, and for `flux3_multi` in every case the
first file:

```bash
ls -l dlbackend/ComfyUI/models/text_encoders/qwen3.8_27b_nvfp4_mtp.safetensors \
      dlbackend/ComfyUI/models/text_encoders/qwen3.5_27b_nvfp4_mtp.safetensors
```

---

## Phase 9 — Checks

### 9.1 The services answer

```bash
curl -s http://localhost:17801/api/models/availability   # {"error":"sign_in_required"}, HTTP 401
curl -s http://localhost:17803/api/health
curl -s http://localhost:17803/api/llm/models             # "available" names shieldstral:3b
curl -s http://localhost:17804/system_stats
```

### 9.2 First sign-in in the browser

Purpose: the admin account agrees to the conditions of use, which the sign-in page shows
at the first sign-in; the scripted checks below are refused before that.

Open the platform on a device in the network (8.2, or the HTTPS address of 8.3). Before
the devices trust Caddy's certificate, an SSH tunnel from a workstation in the subnet
reaches the backend directly: `ssh -L 17801:localhost:17801 <user>@<server address>`,
then `http://localhost:17801` on the workstation.
Sign in on the tab "Course leader" with the account of 8.5, then:

- run a text pipeline at the safety level "Kids" with a short prompt;
- generate an image with `sd35_large`;
- generate music with HeartMuLa;
- settings (the gear), tab "Knowledge Library": the area "UNESCO — value alignment" lists
  its documents; after Path B or C every area of the old installation lists as many as
  there.

### 9.3 Smoke test: Prompt Interception and image reading (required)

Purpose: the two operations every workshop uses, run from the command line with the
admin account: a Prompt Interception (Stage 1 and 2, with the configured language model)
and the reading of an uploaded image (the image-reading model and the image check).

```bash
cd ~/ai/atelier/devserver/scripts
read -rsp "Admin password: " AI4ARTSED_SIGN_IN_PASSWORD; echo
export AI4ARTSED_SIGN_IN_PASSWORD AI4ARTSED_SIGN_IN_ID=admin   # the user name of 8.5
../../venv/bin/python - <<'PY'
import json
from devserver_sign_in import devserver

base = "http://localhost:17801"
s = devserver(base)

r = s.get(f"{base}/api/schema/pipeline/interception",
          params={"schema": "analog_photography_1870s",
                  "input_text": "Ein Haus am See im Winter",
                  "enable_streaming": "true"},
          stream=True, timeout=(10, 900))
event = None
for line in r.iter_lines(decode_unicode=True):
    if line.startswith("event: "):
        event = line[7:]
    elif line.startswith("data: ") and event in ("complete", "error", "blocked"):
        data = json.loads(line[6:])
        print("interception:", event, str(data.get("final_text", data))[:300])
        break

img = "../../public/ai4artsed-frontend/public/config-previews/analog_photography_1870s.jpg"
with open(img, "rb") as f:
    up = s.post(f"{base}/api/media/upload/image", files={"file": f}, timeout=(10, 120)).json()
assert "image_path" in up, up
r = s.post(f"{base}/api/media/analyze/image", json={"image_path": up["image_path"]},
           timeout=(10, 900))
print("image reading:", r.status_code, str(r.json().get("analysis", r.text))[:300])
PY
```

Check: the output holds `interception: complete` followed by the intercepted prompt, and
`image reading: 200` followed by a description of the image. The first run loads the
models and can take several minutes. `blocked`, `error` or another status names the
cause; the backend's journal (`journalctl -u ai4artsed-backend -n 100`) has the rest.

The tests in `devserver/tests` are part of development, not of an installation, and the
platform's venv holds no pytest. Running them on a server requires
`./venv/bin/python -m pip install pytest` first.

### 9.4 Generation models

Purpose: one generation per output config, from the command line.

```bash
cd ~/ai/atelier
./venv/bin/python -m devserver.scripts.probe_workshop_models \
    --models sd35_large,heartmula --report "$HOME/probe_workshop_models.json"
```

The probe signs in with the variables of 9.3, sends each config through
`/api/schema/pipeline/generation` and writes its report to the file `--report` names,
outside the checkout. It runs no Prompt Interception and does not cover Hunyuan3D. The
availability answer is cached: one asked before ComfyUI was up lists the ComfyUI stations
as unavailable until `/api/models/availability?force_refresh=true` is asked, signed in,
or the cache runs out.

### 9.5 Acceptance check

Purpose: the server exposes what it should and nothing else, and its secrets are readable
by the platform user only.

```bash
cd ~/ai/atelier
ss -tlnp | grep -E ':(443|17801|17803|17804|17805|178[1-5][0-9])\b'
sudo ufw status verbose
stat -c '%a %U %n' devserver/*.key devserver/var/lab.db*
```

Expected:

- 17803, 17804, 17805, the DevServer's machine listener (17811 in production, 17812 in development) and the classifier's ports 17820–17859, as far as they run, listen on `127.0.0.1` only;
  17801 listens on `127.0.0.1` behind Caddy (8.3) and on `0.0.0.0` without it;
- `ufw` denies incoming by default and allows only SSH and either 443 or 17801, from the
  institution's subnet;
- every key file and `lab.db` with its `lab.db-wal` and `lab.db-shm`, as far as they exist,
  show `600` and the platform user. `set_admin_account.py` (8.5) sets the three database
  files to `600`; `chmod 600 devserver/var/lab.db*` corrects them later, `chmod 600 <file>`
  a key file.

Record the output of the three commands with the date of the acceptance.

### 9.6 The old installation (Path B)

Once 9.2 and 9.3 pass, the old server's services are stopped and kept for a few days:

```bash
ssh <user>@<old server address> \
    "sudo systemctl disable --now ai4artsed-backend ai4artsed-comfyui ai4artsed-gpu"
```

The old installation's model folders are kept until the new server has run at least one
full workshop. On the same disk, 8.1 has already taken the units over; the old folder
stays as it is.

---

## Updating an installation

Purpose: bring an installation to the current code of its branch. Run as the platform
user:

```bash
cd ~/ai/atelier
./update.sh
```

Where the checkout holds uncommitted changes, the script lists them and asks before it
goes on. Then:

1. `git pull --ff-only`: a branch that diverged from `origin` stops here;
2. the platform's venv: `deployment/requirements-torch.txt`, `requirements.txt`,
   `deployment/requirements-git.txt`, the spaCy models;
3. ComfyUI's venv and the platform's nodes: `./install_comfyui_nodes.sh` (5.2), with
   `SKIP_RASTERIZER`, `CUDA_HOME`, `SKIP_MEDIA_LIBS`, `NO_CONSTRAINTS` and `COMFYUI_PATH`
   passed on;
4. the frontend: `npm ci`, `npm run build`;
5. a restart of the units that exist (asks for the sudo password);
6. a check that GPU service, ComfyUI and backend answer within 60 seconds; a unit that
   does not is named with the `journalctl` command for its log.

Check: the script ends without `[✗]`, and 9.1 and 9.3 pass.

`update.sh` leaves alone what is not part of the checkout's packages. Where the release
notes or `docs/installation/SOFTWARE_VERSIONS.md` name a change there, the step of this
guide is run again:

| Changed | Step |
|---|---|
| the llama.cpp commit | 3.4 |
| ComfyUI's version | 4.0, then 5.1 and 5.2 |
| models, new or other | 4.A, 4.D |
| the local language models | 4.A.2, then 8.7 |
| the safety classifier | 5.3 |
| `devserver/scripts/requirements_knowledge.txt` | 8.6 |
| the units of `install_systemd_services.sh` | 8.1 |

Kernel and NVIDIA driver are excluded from Ubuntu's automatic updates (1.4). They are updated
by hand, and the reboot stops the platform for its duration:

```bash
sudo apt update && sudo apt upgrade
sudo reboot
```

Check: after the reboot, the `nvidia-smi` line of 1.4 and 9.1.

---

## Phase 10 — Changing the GPU

Purpose: the server moves to another card of the same generation (RTX 5090 to
RTX PRO 6000 Blackwell). Both are `sm_120`; torch, ComfyUI's venv and `llama-server` stay
as they are.

```bash
sudo systemctl stop ai4artsed-backend ai4artsed-comfyui ai4artsed-gpu
sudo shutdown -h now
# change the card, start the server
nvidia-smi                        # the new card, its memory, driver 580 or later
sudo systemctl start ai4artsed-gpu ai4artsed-comfyui ai4artsed-backend
```

Check: Phase 9 again. The output configs with the largest models (Flux 2, Wan 2.2) run
on the 96 GB card; on the 32 GB card they end with an out-of-memory error.

---

## Appendix — Public host name through a Cloudflare Tunnel (optional)

Purpose: the platform under a host name on the internet, without an open port on the
server. An installation used only in the institution's network needs none of this (8.2,
8.3). The appendix assumes a Cloudflare account with a zone for the host name.

cloudflared runs as the platform user, never as root, and holds the credentials of the
web tunnel only. SSH, where it is reached through Cloudflare at all, runs over a tunnel
of its own with its own credentials.

**New tunnel**

```bash
curl -L https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-amd64.deb \
    -o /tmp/cloudflared.deb
sudo dpkg -i /tmp/cloudflared.deb
ls -l /usr/local/bin/cloudflared                 # the path the unit of 8.1 runs

cloudflared tunnel login                          # prints a URL; open it, choose the zone
cloudflared tunnel create <name>-web              # prints the tunnel's UUID
cloudflared tunnel route dns <name>-web <host name>

sudo mkdir -p /etc/cloudflared
sudo install -o "$USER" -g "$USER" -m 0600 ~/.cloudflared/<UUID>.json /etc/cloudflared/
sudo tee /etc/cloudflared/config.yml > /dev/null <<CFG
tunnel: <UUID>
credentials-file: /etc/cloudflared/<UUID>.json
ingress:
  - hostname: <host name>
    service: http://localhost:17801
  - service: http_status:404
CFG
sudo chown "$USER:$USER" /etc/cloudflared/config.yml
sudo chmod 0600 /etc/cloudflared/config.yml
```

Where `ls` finds no `/usr/local/bin/cloudflared`, `command -v cloudflared` names the path
the package used, and a drop-in sets it for the unit:
`sudo systemctl edit cloudflared`, with `[Service]`, an empty `ExecStart=` and
`ExecStart=<path> --config /etc/cloudflared/config.yml tunnel run`.

**Tunnel of an old server**

Stop it on the old server first; two servers running the same tunnel share its traffic.

```bash
ssh <user>@<old server address> "sudo systemctl disable --now cloudflared"
sudo mkdir -p /etc/cloudflared
sudo rsync -a <user>@<old server address>:/etc/cloudflared/ /etc/cloudflared/
sudo cat /etc/cloudflared/config.yml             # tunnel UUID and credentials-file
```

Where `credentials-file` names a path below `/root/`, the file goes to `/etc/cloudflared/`
with `sudo install -o "$USER" -g "$USER" -m 0600 …` as above, and the line in
`config.yml` names the new path. Then `config.yml` and the credentials file belong to
the platform user with mode `0600`. The DNS entry stays as it is.

**Both**

```bash
cd ~/ai/atelier
sudo ./install_systemd_services.sh               # writes cloudflared.service, User=<platform user>
sudo systemctl start cloudflared
```

The script checks that the platform user can read the credentials file and that it does
not lie below `/root/`, and says what to change where it does. It writes
`cloudflared.service` only where none exists. Check: `systemctl cat cloudflared | grep
User=` names the platform user. A unit without that line runs as root (one from
`cloudflared service install`, or from an older installation on the same machine); it is
removed and the script run again:

```bash
sudo systemctl disable --now cloudflared
sudo rm /etc/systemd/system/cloudflared.service
sudo systemctl daemon-reload
sudo ./install_systemd_services.sh
sudo systemctl start cloudflared
```

The backend then listens on the loopback address only, so that the network reaches it
through the tunnel and nowhere else; the drop-in is the one of 8.3:

```bash
sudo mkdir -p /etc/systemd/system/ai4artsed-backend.service.d
printf '[Service]\nEnvironment=HOST=127.0.0.1\n' \
  | sudo tee /etc/systemd/system/ai4artsed-backend.service.d/host.conf
sudo systemctl daemon-reload
sudo systemctl restart ai4artsed-backend
```

cloudflared connects from `127.0.0.1` and sends `X-Forwarded-Proto: https`; the session
cookie is `Secure`.

**Cloudflare Access in front of the host name**

Where an Access application protects the host name, the backend checks Access's signed
token on every request; it does so when both variables are set:

```bash
sudo tee /etc/systemd/system/ai4artsed-backend.service.d/cf-access.conf > /dev/null <<CFG
[Service]
Environment=CF_ACCESS_TEAM_DOMAIN=<team>.cloudflareaccess.com
Environment=CF_ACCESS_AUD=<the application's audience tag>
CFG
sudo chmod 0600 /etc/systemd/system/ai4artsed-backend.service.d/cf-access.conf
sudo systemctl daemon-reload
sudo systemctl restart ai4artsed-backend
```

The generated sketches load two libraries without the Access cookie. The Access
application therefore needs a policy with the action "Bypass" for exactly these two
paths of the host name:

- `/vendor/p5-1.7.0.min.js`
- `/vendor/Tone-14.8.49.js`

The backend lets these two through without a token, for GET and HEAD only.

Check: `systemctl is-active cloudflared` prints `active`; the host name opens the
platform from outside, through the Access sign-in where there is one; 9.5 shows 17801 on
`127.0.0.1`; `stat -c '%a %U %n' /etc/cloudflared/*` shows `600` and the platform user.

---

## Troubleshooting

| Symptom | Cause | Fix |
|---|---|---|
| `CUDA error: no kernel image` | torch or an extension built for another architecture | `TORCH_CUDA_ARCH_LIST="12.0"`, build again (3.2, 5.2) |
| `CUDA error: no kernel image` from a `llama-server` child | `llama-server` built for another architecture | build with `-DCMAKE_CUDA_ARCHITECTURES=120` (3.4) |
| `libc10.so not found` on import | a CUDA extension imported before torch | `import torch` first |
| `ModuleNotFoundError: heartlib` in ComfyUI | installed with its dependencies, which replaced torch | `./install_comfyui_media_libs.sh` (installs it with `--no-deps`, 5.2) |
| Every run is blocked: "The safety check could not be completed because of a technical fault." | the safety classifier gave no verdict; the backend's log names the cause in a line `[SAFETY-CLASSIFIER] … -- no verdict`: its files are missing, `SAFETY_MODEL` names another model than `shieldstral:3b`, the GPU service is not running, or `llama-server` is not built | `./download_safety_classifier.sh` (5.3); `curl -s http://localhost:17803/api/llm/models` names `shieldstral:3b` under `available` (9.1); `SAFETY_MODEL` on the settings page, section "Local Safety Model" |
| GPU service: "llama-server not found" | not built, or `AI_TOOLS_BASE` / `LLAMA_SERVER_BIN` point elsewhere | build (3.4); `./check_prerequisites.sh` prints the path it looked at |
| `llama-server: error: invalid argument: --fit` (or `-cram`) | llama.cpp older than the pin | `git -C llama.cpp checkout 59d8402`, build again (3.4) |
| Backend cannot reach the GPU service | GPU service not up | `systemctl status ai4artsed-gpu`, `journalctl -u ai4artsed-gpu -n 100` |
| ComfyUI does not start | no venv in `dlbackend/ComfyUI/` | 5.1 |
| A local language model fails with "Cannot connect to host 127.0.0.1:17804" | ComfyUI not running | `sudo systemctl start ai4artsed-comfyui` (8.4) |
| Hunyuan3D: "Error(s) in loading state_dict for SingleImageEncoder" | transformers other than 5.17.0 in ComfyUI's venv | `./install_comfyui_nodes.sh`, `sudo systemctl restart ai4artsed-comfyui` (5.2) |
| "Model path not found" for HeartMuLa, a GGUF or MMAudio | the stores lie beside the checkout, or `AI_TOOLS_BASE` names an old folder | the stores inside `~/ai/atelier` (Overview), or `AI_TOOLS_BASE` the same for every unit |
| An output config is missing from the media picker | its model file is not in ComfyUI | `MODELS_REQUIRED.md`, section 5; `/api/models/availability?force_refresh=true`, signed in |
| Devices do not reach `http://<server address>:17801` | address changed, ufw rule for another subnet, or a guest WLAN that isolates its clients | fixed address (1.1), subnet in the ufw rules (1.5), device in the server's network |
| Devices do not reach the platform behind Caddy | ufw does not let 443 through, or the device does not trust Caddy's root certificate | 8.3 |
| The page loads, signing in does not hold | `SESSION_COOKIE_SECURE=true` in the backend's environment over plain HTTP | remove the setting; the connection decides (8.3) |
| Microphone, camera or copying do nothing | page opened over plain HTTP | HTTPS through Caddy (8.3) |
| `set_admin_account.py`: no password can be set | the list of breached passwords is missing | `./download_password_blocklist.sh` (8.5) |
| Smoke test: `409` with `terms_required` | the account has not agreed to the conditions of use | sign in once in the browser (9.2) |
| Knowledge library: upload ends with "Docling-venv fehlt" | no ingest venv | 8.6 |
| Qwen 3.8 27B or Qwen 3.5 27B missing from the model lists | its 4-bit file is not written | `PORT=17801 ./convert_llm_weights.sh` (8.7) |
| Out of memory with Flux 2 or Wan 2.2 | the 32 GB card | these configs on the 96 GB card (Phase 10) |
| `cuda.is_available()` is `False` after changing the card | driver and card do not match | driver 580 or later (1.4) |
| `nvidia-smi`: "Failed to initialize NVML: Driver/library version mismatch"; GPU service or ComfyUI cannot open the card | the driver was updated without a reboot | `sudo reboot`; kernel and driver outside the automatic updates (1.4) |
| cloudflared: the tunnel's traffic goes elsewhere | the old server still runs the tunnel | stop it there (Appendix) |
| `cloudflared.service` fails at the start; `journalctl -u cloudflared` names the credentials file | the file belongs to root or lies below `/root/` | Appendix, `sudo install -o … -m 0600` |

---

## Sources

| File | Authoritative for |
|---|---|
| `deployment/requirements-torch.txt` | PyTorch of the platform's venv |
| `deployment/requirements-git.txt` | MMAudio, ImageBind, pytorchvideo in the platform's venv |
| `requirements.txt` | the platform's Python packages |
| `deployment/requirements-spacy.txt` | the spaCy models |
| `comfyui_nodes/ai4artsed_comfyui/requirements.txt`, `constraints.txt` | ComfyUI's venv: torch, transformers 5.17.0, kernels, torchao |
| `install_comfyui_media_libs.sh` | ComfyUI's venv: heartlib, MMAudio, ImageBind, hy3dgen, custom_rasterizer |
| `devserver/config/local_llm_weights.json` | local language and image-reading models, ComfyUI's formats per card |
| `devserver/config/local_media_weights.json` | model files of the media stations |
| `devserver/config/knowledge_embedding.json` | pinned CPU-only INT8 ONNX embedding model for hybrid knowledge-library search |
| `transfer_models.sh` | the stores of an installation (`STORES.tsv`) |
| `install_systemd_services.sh` | the systemd units and the sudoers entry |
| `update.sh` | the update |
| `devserver/config.py` | backend defaults: `PORT`, `HOST`, `TRUSTED_PROXY`, `AI_TOOLS_BASE` |
| `gpu_service/config.py` | GPU service defaults, model paths |
| `docs/ARCHITECTURE_REQUIREMENTS.md` | folder layout, model folders |
| `docs/installation/SYSTEM_REQUIREMENTS.md` | hardware |
| `docs/installation/SOFTWARE_VERSIONS.md` | pinned versions |
| `docs/installation/MODELS_REQUIRED.md` | the model files per station |
