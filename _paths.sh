#!/bin/bash
# Where an installation keeps what it downloads, builds and records: in folders
# below the installation folder (the folder this file lies in), which
# .gitignore keeps out of the repository. Nothing lands in a user's home.
#
# Every start, download and transfer script sources this file. A variable that
# is already set keeps its value, so a store can still be put elsewhere (on a
# second partition, for instance).
#
# Processes started without these scripts (the systemd units of
# install_systemd_services.sh run server.py directly) get the same defaults
# from INSTALL_ENV_DEFAULTS in devserver/config.py and gpu_service/config.py.
# devserver/tests/test_install_paths.py holds the three to one layout.

AI4ARTSED_BASE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# Read by the libraries themselves, in this process and every process it starts
export HF_HOME="${HF_HOME:-$AI4ARTSED_BASE/huggingface}"                    # Hugging Face hub cache and token
export U2NET_HOME="${U2NET_HOME:-$AI4ARTSED_BASE/cache/u2net}"              # rembg's background remover (Hunyuan3D)
export TORCH_HOME="${TORCH_HOME:-$AI4ARTSED_BASE/cache/torch}"              # torch.hub downloads
export PYTORCH_KERNEL_CACHE_PATH="${PYTORCH_KERNEL_CACHE_PATH:-$AI4ARTSED_BASE/cache/torch/kernels}"  # CUDA kernels torch compiles
export TRITON_CACHE_DIR="${TRITON_CACHE_DIR:-$AI4ARTSED_BASE/cache/triton}" # kernels Triton compiles

# Environments of their own, each with its venv and (Piper) its voices
export PIPER_HOME="${PIPER_HOME:-$AI4ARTSED_BASE/piper}"
export VOXCPM_HOME="${VOXCPM_HOME:-$AI4ARTSED_BASE/voxcpm}"
