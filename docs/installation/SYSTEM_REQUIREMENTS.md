# AI4ArtsEd — System Requirements

Hardware, operating system, network, and storage reference for the platform.
For the step-by-step installation procedure, see
[`UBUNTU_SERVER_FRESH_INSTALL.md`](UBUNTU_SERVER_FRESH_INSTALL.md). For pinned
software and package versions, see
[`SOFTWARE_VERSIONS.md`](SOFTWARE_VERSIONS.md).

The platform runs from a single repository directory (`~/ai/atelier` in the
guide). All external tools (`dlbackend/ComfyUI`, `llama.cpp`,
`llama-server-models`, `heartlib`, `MMAudio`, `kohya_ss_new`, `triton_models`),
model caches (`huggingface`, `piper`, `voxcpm`, `cache`, `resources`), and the
Python virtual environment (`venv`) live inside that root.

## Table of Contents

1. [Hardware Requirements](#hardware-requirements)
2. [Operating System](#operating-system)
3. [System Packages and CPU Thermal Throttling](#system-packages-and-cpu-thermal-throttling)
4. [NVIDIA Driver and CUDA Toolkit](#nvidia-driver-and-cuda-toolkit)
5. [Node.js Requirements](#nodejs-requirements)
6. [Network Requirements](#network-requirements)
7. [Disk Space Breakdown](#disk-space-breakdown)
8. [Verification Commands](#verification-commands)
9. [Troubleshooting System Requirements](#troubleshooting-system-requirements)

---

## Hardware Requirements

### Minimum and Recommended

| Component | Minimum | Recommended |
|-----------|---------|-------------|
| **CPU** | 8 cores | 16+ cores |
| **RAM** | 16 GB | 32 GB+ |
| **GPU** | NVIDIA RTX 5090 (32 GB, Blackwell `sm_120`) | NVIDIA RTX PRO 6000 Blackwell (96 GB, `sm_120`) |
| **Disk** | 700 GiB+ (~750 GB) free (SSD): required by `check_prerequisites.sh` (full Path A occupies ~600 GB) | 1 TB+ free (NVMe SSD): Path A plus Latent Text Lab (up to 286 GB) and exports |
| **Network** | 100 Mbps | 1 Gbps |

### GPU Requirements

**An NVIDIA Blackwell GPU is required** — there is no CPU-only mode for media
or local language-model inference.

**Supported GPUs:** NVIDIA Blackwell, compute capability 12.0 (`sm_120`) only.
`nvidia-smi --query-gpu=compute_cap --format=csv,noheader` must print `12.0`:

- **NVIDIA RTX PRO 6000 Blackwell** (96 GB VRAM) — runs every output config, including the largest Flux 2 and Wan 2.2 paths
- **NVIDIA RTX 5090** (32 GB VRAM) — supported; the largest Flux 2 and Wan 2.2 paths require the 96 GB card

Earlier NVIDIA architectures (Ada, Ampere, Turing, and older) are outside the
current deployment: `llama-server` is compiled for `sm_120`, and the VRAM
budgets in the GPU service are measured on these cards.

**Not supported:**
- AMD GPUs (no ROCm support)
- Intel Arc GPUs
- Apple Silicon (no Metal support)
- Integrated graphics

**Driver and CUDA:** NVIDIA's open kernel driver version 580 or later (CUDA 13
capable). The platform's PyTorch stack uses `cu130` nightly wheels, and
`llama-server` plus Hunyuan3D's `custom_rasterizer` are compiled with `nvcc`
from CUDA Toolkit 13.3
([`UBUNTU_SERVER_FRESH_INSTALL.md`](UBUNTU_SERVER_FRESH_INSTALL.md), Phase 1.4).

---

## Operating System

### Supported Distributions

| Distribution | Version | Installation |
|--------------|---------|--------------|
| **Ubuntu Server** | 26.04 LTS | [`UBUNTU_SERVER_FRESH_INSTALL.md`](UBUNTU_SERVER_FRESH_INSTALL.md) (Python 3.13 via deadsnakes PPA, NVIDIA repository) |
| **Ubuntu** | 26.10 | Same guide with the 26.10 variants (Python 3.13 via `uv`, Ubuntu archive open driver and `cuda-toolkit-13`) |

Other Linux distributions have no tested installation guide.

### Not Supported

- Windows (WSL2 not tested)
- macOS
- Ubuntu releases older than 26.04

---

## System Packages and CPU Thermal Throttling

### Ubuntu Packages and Python 3.13

All required Ubuntu packages — build tools, Cairo/Pango libraries for WeasyPrint,
`ffmpeg`, the libraries Blender starts with, `espeak-ng` (rule-based speech synthesis in Compare →
Voices), `poppler-utils` (`pdftotext` for knowledge-library PDF ingest),
Python 3.13 (deadsnakes PPA on 26.04, `uv` on 26.10), and Node.js — are
installed in
[`UBUNTU_SERVER_FRESH_INSTALL.md`](UBUNTU_SERVER_FRESH_INSTALL.md), Phases 1.2
and 1.3.

The PyTorch nightly wheels for CUDA 13.0 (`deployment/requirements-torch.txt`)
are built for **Python 3.13** only; `check_prerequisites.sh` accepts 3.13 only.

### Disable `thermald` on Intel Systems (Required Where Active)

Ubuntu Server does not install Intel's thermal daemon `thermald` by default,
but Intel desktops and workstations running Linux often enable it with
`--adaptive`. In adaptive mode, `thermald` follows the mainboard firmware's
ACPI INT3400 / DPTF thermal table (often tuned for laptops) rather than the
desktop CPU's own specification.

Measured on an Intel Core Ultra 9 285K development system (2026-09-17): once
the CPU package reached ~65 °C, `thermald` engaged `intel-rapl-mmio` with a
0.125 W power limit, clamping every core to 400 MHz for ~4 s every ~8 s under
sustained load. CPU-bound speech synthesis slowed from 0.8 s to 4–5 s per
sentence, and check-chain image description slowed from 2–6 s to 17–44 s per
image. With `thermald` masked, 40 of 40 sentences finished in 0.78 s with zero
power-limit writes.

If `systemctl is-active thermald` returns `active`, mask the unit:

```bash
sudo systemctl mask --now thermald
```

Use `mask` rather than `disable`: `thermald` is D-Bus-activated (`Type=dbus`),
so a disabled unit still starts when a client queries the bus. `thermald` acts
on CPU power controls only; the CPU's silicon thermal protection (TjMax) and
the kernel's critical trip point remain active, and NVIDIA GPU thermal/power
limits live in GPU firmware and driver.

Verification:

```bash
systemctl is-enabled thermald   # masked
systemctl is-active thermald    # inactive
# Under load, /sys/devices/system/cpu/cpu0/cpufreq/scaling_cur_freq never drops to 400000
```

---

## NVIDIA Driver and CUDA Toolkit

NVIDIA's open driver (580 or later) and CUDA Toolkit 13.3 are installed in
[`UBUNTU_SERVER_FRESH_INSTALL.md`](UBUNTU_SERVER_FRESH_INSTALL.md), Phase 1.4:

- **Ubuntu 26.04 LTS:** `nvidia-open` and `cuda-toolkit-13-3` from NVIDIA's Ubuntu 26.04 CUDA repository.
- **Ubuntu 26.10:** `cuda-toolkit-13` (13.3.1 in multiverse) and Ubuntu's prebuilt open driver packages without DKMS (`nvidia-driver-580-open` with `linux-modules-nvidia-580-open-generic-hwe-26.04` alongside kernel `linux-generic-hwe-26.04`).

Exclude `linux-`, `nvidia-`, `libnvidia-`, and `xserver-xorg-video-nvidia-`
from Ubuntu's `unattended-upgrades` via
`/etc/apt/apt.conf.d/51unattended-upgrades-gpu`
([`UBUNTU_SERVER_FRESH_INSTALL.md`](UBUNTU_SERVER_FRESH_INSTALL.md), Phase 1.4)
so an automatic driver upgrade without a reboot cannot break NVML and running
GPU services.

### Verify Driver and CUDA Version

```bash
nvidia-smi --query-gpu=name,memory.total,driver_version,compute_cap --format=csv,noheader
nvidia-smi | grep "CUDA Version"
/usr/local/cuda-13.3/bin/nvcc --version | tail -2
```

**Expected:** open driver 580 or later (e.g. `580.196.07`), compute capability
`12.0`, CUDA Version `13.0` or higher, and `nvcc` release `13.3`.

**Official Guide:** https://ubuntu.com/server/docs/nvidia-drivers-installation

---

## Node.js Requirements

- **Node.js:** `^20.19.0 || >=22.12.0` (`engines.node` in `public/ai4artsed-frontend/package.json`). Ubuntu's own `nodejs` package satisfies this (Ubuntu 26.04: Node 22; Ubuntu 26.10: Node 24).
- **npm:** 7 or later (`package-lock.json` uses `lockfileVersion` 3); Ubuntu's `npm` package satisfies this.
- **Frontend stack and pinned versions:** Vue 3, Vite, TypeScript, Pinia, Vue Router, and Vue i18n (11 interface languages). Exact locked versions are listed in [`SOFTWARE_VERSIONS.md`](SOFTWARE_VERSIONS.md).

Install on Ubuntu
([`UBUNTU_SERVER_FRESH_INSTALL.md`](UBUNTU_SERVER_FRESH_INSTALL.md), Phase 1.3):

```bash
sudo apt install -y nodejs npm
node --version    # v22.12 or later
```

---

## Network Requirements

### Ports Used

| Port | Service | Purpose | External Access |
|------|---------|---------|-----------------|
| **17801** | Backend (DevServer) | Flask application, serves frontend (production) | Institution's LAN/WLAN (or localhost behind Caddy on 443) |
| **17811 / 17812** | DevServer machine listener (prod / dev) | GPU leases and chat proxy for platform services | No (loopback only) |
| **17803** | GPU Service | Safety classifier host, Diffusers pipelines, GPU monitoring | No (loopback only) |
| **17804** | ComfyUI | Image, video, audio, 3D, and local LLM/VLM workflows | No (loopback only) |
| **17805** | VoxCPM2 worker | Speech synthesis worker (started on demand) | No (loopback only) |
| **17820–17859** | `llama-server` children | Supervised child processes (`shieldstral:3b`) | No (loopback only) |
| **17802** | Backend (DevServer) | Flask application (development) | No (dev only) |
| **5173** | Frontend | Vite dev server (development) | No (dev only) |

### Firewall Configuration

**Production (institution's own network):** Open SSH and the platform port
only to the institution's subnet, with a fixed server IP (DHCP reservation or
static IP). Replace `<subnet>` with the institution's subnet:

```bash
sudo ufw allow from <subnet> to any port 22 proto tcp      # SSH
sudo ufw allow from <subnet> to any port 17801 proto tcp   # platform (Phase 8.3 replaces with 443)
```

Devices open `http://<server address>:17801` and sign-in holds over plain HTTP
on the local network. Microphone, camera, and clipboard APIs require a secure
context (HTTPS), terminated by Caddy on the same host
([`UBUNTU_SERVER_FRESH_INSTALL.md`](UBUNTU_SERVER_FRESH_INSTALL.md), Phase 8.3).
Optional internet access via Cloudflare Tunnel is documented in the guide's
Appendix.

### Internet Requirements

- **During installation (Path A):** ~600 GB for the full Path A model set (up to ~900 GB including all Latent Text Lab models; `check_prerequisites.sh` requires 700 GiB free headroom before downloads); 100 Mbps recommended. For offline or bandwidth-limited deployments, use Path B (rsync from an existing server) or Path C (installation medium via `transfer_models.sh`).
- **During operation:** Optional. Required only when using external cloud LLM providers (`devserver/config/llm_providers.json`) or fetching additional models. Fully local operation requires no internet access once models are installed.

---

## Disk Space Breakdown

### Installation Space Requirements

| Component | Typical Size | Notes |
|-----------|-------------|-------|
| **Base installation** | ~15–20 GB | OS packages, platform venv, ComfyUI venv, `llama.cpp` build, frontend build |
| **Safety classifier** (`llama-server-models/shieldstral-3b/`) | ~4.5 GB | `Shieldstral-1.0-3B-Q8_0.gguf` + `mmproj-F16.gguf` (required) |
| **ComfyUI core image/video models** (`dlbackend/ComfyUI/models/`) | ~134 GB core, up to ~450 GB full | `download_models.sh` (~134 GB: ~70 GB core + ~64 GB Wan 2.2 14B), `download_flux2.sh` (~85 GB), `download_flux3.sh` (~20 GB), plus optional checkpoints |
| **Local language models** (`dlbackend/ComfyUI/models/llm/` + `text_encoders/`) | ~50–100 GB typical, up to ~546 GB all 35 aliases | Single local preset (`qwen3.5:4b` + BF16 file + `qwen3-vl:8b` + `qwen3-vl:4b`) is ~45 GB |
| **Media stations** (`dlbackend/ComfyUI/models/<station>/`) | ~105 GB + ~16 GB HF cache | Stable Audio 3, ImageBind, MMAudio, HeartMuLa, Hunyuan3D 2, media readers |
| **Hugging Face cache** (`huggingface/`) | ~130 GB full Path A | Diffusers/utility caches plus ~297 MB INT8 ONNX knowledge-library embeddings |
| **Speech synthesis** (`piper/`, `voxcpm/`, `cache/supertonic/`) | ~12 GB | Piper venv + 15 voices (~1.4 GB), VoxCPM2 venv + weights (~10.6 GB), Supertonic 3 (~0.4 GB) |
| **Latent Text Lab (optional, Phase 4.D)** | up to ~286 GB | 22 unique repos via `download_textlab_models.sh` (linked into `models/llm/`) |
| **Working overhead & exports** | ~40 GB+ | Package caches, temporary files, user exports, knowledge uploads |

A full Path A installation occupies ~600 GB on disk, and `./check_prerequisites.sh`
enforces at least **700 GiB (~750 GB) free** before downloads; plan **1 TB+ NVMe SSD**
when adding the Latent Text Lab and workshop exports. A minimal local install (safety
classifier, one chat model, one image reader, selected output configs) fits in
~100–200 GB. See [`MODELS_REQUIRED.md`](MODELS_REQUIRED.md) for the complete
inventory.

### Directory Layout and Filesystem

All stores reside inside the installation root (`~/ai/atelier` in the guide):

```
<repo root>/
├── venv/                         platform Python 3.13 venv
├── dlbackend/ComfyUI/            ComfyUI checkout, own venv/, and models/
├── llama.cpp/                    llama.cpp checkout and build/bin/llama-server
├── llama-server-models/          safety classifier GGUF files
├── huggingface/                  HF_HOME / HF_HUB_CACHE / datasets cache
├── piper/  voxcpm/               speech synthesis venvs and weights
├── resources/                    password blocklist, BBQ, knowledge originals
├── cache/                        u2net, torch, triton, supertonic
├── venvs/knowledge/              isolated Docling ingest venv
├── heartlib/  MMAudio/  kohya_ss_new/  triton_models/   tool workspaces
└── run/  logs/                   process state and logs
```

- **Filesystem:** `ext4`, `xfs`, or `btrfs` (must support symbolic links; avoid NTFS/FAT32).
- **Storage speed:** NVMe SSD strongly recommended for model loading.

---

## Verification Commands

### Check All Requirements

```bash
# OS version
grep PRETTY_NAME /etc/os-release

# Disk space
df -h / | tail -1

# RAM (locale-independent)
LC_ALL=C free -h | grep Mem

# CPU cores
nproc

# GPU, driver, compute capability, and CUDA version
nvidia-smi --query-gpu=name,memory.total,driver_version,compute_cap --format=csv,noheader
nvidia-smi | grep "CUDA Version"
/usr/local/cuda-13.3/bin/nvcc --version | tail -2

# Python 3.13 (Ubuntu 26.10 ships Python 3.14 as python3; after Phase 1.2, ensure
# ~/.local/bin is on PATH or run "$(uv python find 3.13)" --version)
python3.13 --version

# Node.js, npm, Git, media/text system tools
node --version
npm --version
git --version
espeak-ng --version
pdftotext -v 2>&1 | head -1

# Check platform ports are free before first start
ss -tuln | grep -E ':(17801|17803|17804|17805)\b' || echo "All ports available"
```

### Expected Output Summary

```
OS:     Ubuntu 26.04 LTS (or Ubuntu 26.10)
Disk:   700G+ available (enforced by check_prerequisites.sh; 1T+ recommended)
RAM:    32Gi total
CPU:    16 cores
GPU:    NVIDIA RTX 5090 (32607 MiB) or RTX PRO 6000 Blackwell (97887 MiB), compute_cap 12.0
Driver: 580+ (open), CUDA 13.0+, nvcc 13.3
Python: 3.13.x
Node:   v22.12+ (Ubuntu 26.04: v22.x; Ubuntu 26.10: v24.x)
npm:    10+
Git:    2.43+
Ports:  All available
```

---

## Troubleshooting System Requirements

### Python 3.13 Not Available

- **Ubuntu 26.04 LTS:** install via the deadsnakes PPA (`UBUNTU_SERVER_FRESH_INSTALL.md`, Phase 1.2).
- **Ubuntu 26.10:** install via `uv python install 3.13` (`UBUNTU_SERVER_FRESH_INSTALL.md`, Phase 1.2).

### NVIDIA Driver Issues

- **Check loaded kernel modules:**
  ```bash
  lsmod | grep nvidia
  ```
- **Check Secure Boot status** (if enabled, unsigned modules fail to load; Ubuntu's prebuilt `linux-modules-nvidia-580-open-*` packages are signed by Canonical and do not use DKMS):
  ```bash
  mokutil --sb-state
  ```
- **NVML driver/library version mismatch (`Failed to initialize NVML: Driver/library version mismatch`):** the driver packages were updated without rebooting. Reboot the server (`sudo reboot`) and configure `/etc/apt/apt.conf.d/51unattended-upgrades-gpu` as described in [`UBUNTU_SERVER_FRESH_INSTALL.md`](UBUNTU_SERVER_FRESH_INSTALL.md), Phase 1.4.

### Port Conflicts

Find which process listens on a port:

```bash
sudo ss -tlnp 'sport = :17801'
```

---

## Next Steps

Proceed to [`UBUNTU_SERVER_FRESH_INSTALL.md`](UBUNTU_SERVER_FRESH_INSTALL.md)
for the complete installation procedure.

---

## References

- Ubuntu NVIDIA Drivers: https://ubuntu.com/server/docs/nvidia-drivers-installation
- Node.js: https://nodejs.org/
- Python: https://www.python.org/downloads/
