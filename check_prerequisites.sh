#!/bin/bash
# AI4ArtsEd DevServer - Prerequisites Checker
# Verifies system requirements before installation

set -e

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Symbols
CHECK="✓"
CROSS="✗"
WARNING="⚠"

echo -e "${BLUE}=== AI4ArtsEd DevServer - Prerequisites Check ===${NC}"
echo ""

FAILED=0
WARNINGS=0

# Function to check command exists
command_exists() {
    command -v "$1" >/dev/null 2>&1
}

# Function to format size
format_size() {
    numfmt --to=iec-i --suffix=B "$1" 2>/dev/null || echo "$1"
}

# 1. Check Disk Space (on the partition that holds the installation folder,
#    below which every store lies: see _paths.sh)
echo -e "${BLUE}[1/12]${NC} Checking disk space..."
SCRIPT_DIR_FOR_DF="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REQUIRED_SPACE=$((700 * 1024 * 1024)) # ~700 GB in KB — full model inventory ≈ 616 GB plus headroom
AVAILABLE_SPACE=$(df "$SCRIPT_DIR_FOR_DF" | tail -1 | awk '{print $4}')

if [ "$AVAILABLE_SPACE" -gt "$REQUIRED_SPACE" ]; then
    echo -e "${GREEN}${CHECK}${NC} Disk space: $(format_size $((AVAILABLE_SPACE * 1024))) available (need ~700GB for full model set)"
else
    echo -e "${RED}${CROSS}${NC} Disk space: Only $(format_size $((AVAILABLE_SPACE * 1024))) available (need ~700GB for full model set)"
    FAILED=$((FAILED + 1))
fi

# 2. Check RAM
echo -e "${BLUE}[2/12]${NC} Checking RAM..."
TOTAL_RAM=$(LC_ALL=C free -g | awk '/^Mem:/ {print $2}')
if [ "$TOTAL_RAM" -ge 16 ]; then
    echo -e "${GREEN}${CHECK}${NC} RAM: ${TOTAL_RAM}GB (recommended 16GB+)"
else
    echo -e "${YELLOW}${WARNING}${NC} RAM: ${TOTAL_RAM}GB (recommended 16GB+, might struggle)"
    WARNINGS=$((WARNINGS + 1))
fi

# 3. Check GPU
echo -e "${BLUE}[3/12]${NC} Checking GPU..."
if command_exists nvidia-smi; then
    GPU_INFO=$(nvidia-smi --query-gpu=name,memory.total --format=csv,noheader 2>/dev/null | head -1)
    if [ -n "$GPU_INFO" ]; then
        echo -e "${GREEN}${CHECK}${NC} GPU: $GPU_INFO"

        # Architecture. The platform is built and run on Blackwell (sm_120):
        # llama-server is compiled with -DCMAKE_CUDA_ARCHITECTURES=120 and does
        # not run anywhere else, and the VRAM figures the GPU service budgets
        # with were measured on these cards.
        COMPUTE_CAP=$(nvidia-smi --query-gpu=compute_cap --format=csv,noheader 2>/dev/null | head -1 | tr -d ' ')
        if [ "$COMPUTE_CAP" = "12.0" ]; then
            echo -e "${GREEN}${CHECK}${NC} GPU architecture: Blackwell (compute capability $COMPUTE_CAP)"
        elif [ -n "$COMPUTE_CAP" ]; then
            echo -e "${RED}${CROSS}${NC} GPU architecture: compute capability $COMPUTE_CAP — the platform requires 12.0 (Blackwell: RTX PRO 6000 Blackwell, RTX 5090)"
            FAILED=$((FAILED + 1))
        else
            echo -e "${YELLOW}${WARNING}${NC} GPU architecture: this driver does not report compute_cap; 12.0 (Blackwell) is required"
            WARNINGS=$((WARNINGS + 1))
        fi

        # VRAM. A floor, not a recommendation: the smaller of the two supported
        # cards is the RTX 5090 with 32 GB, and every VRAM figure the GPU service
        # budgets and evicts with was measured against that card. Below it the
        # platform does not run.
        VRAM_MB=$(nvidia-smi --query-gpu=memory.total --format=csv,noheader,nounits 2>/dev/null | head -1)
        if [ -z "$VRAM_MB" ]; then
            echo -e "${YELLOW}${WARNING}${NC} VRAM: this driver does not report memory.total; 32 GB is required"
            WARNINGS=$((WARNINGS + 1))
        elif [ "$VRAM_MB" -lt 32000 ]; then
            echo -e "${RED}${CROSS}${NC} VRAM: ${VRAM_MB}MB — the platform requires a 32 GB card (RTX 5090 or larger)"
            FAILED=$((FAILED + 1))
        else
            echo -e "${GREEN}${CHECK}${NC} VRAM: ${VRAM_MB}MB"
        fi
    else
        echo -e "${RED}${CROSS}${NC} GPU: nvidia-smi failed to detect GPU"
        FAILED=$((FAILED + 1))
    fi
else
    echo -e "${RED}${CROSS}${NC} GPU: nvidia-smi not found (NVIDIA drivers not installed)"
    FAILED=$((FAILED + 1))
fi

# 4. Check CUDA Version
echo -e "${BLUE}[4/12]${NC} Checking CUDA version..."
if command_exists nvidia-smi; then
    CUDA_VERSION=$(nvidia-smi | grep "CUDA Version" | awk '{print $9}' | cut -d. -f1)
    # 13.0 is the platform's line, not a preference: the PyTorch stack is the
    # cu130 nightly (deployment/requirements-torch.txt) and llama.cpp is built
    # against the CUDA 13 toolkit. A 12.x driver runtime cannot load either.
    if [ -n "$CUDA_VERSION" ] && [ "$CUDA_VERSION" -ge 13 ]; then
        echo -e "${GREEN}${CHECK}${NC} CUDA: Version $(nvidia-smi | grep "CUDA Version" | awk '{print $9}')"
    else
        echo -e "${RED}${CROSS}${NC} CUDA: Version $CUDA_VERSION (need 13.0+ — the cu130 torch stack and the llama.cpp build)"
        FAILED=$((FAILED + 1))
    fi
fi

# 5. Check the CUDA toolkit's nvcc. It builds llama-server (guide, 3.4) and
#    Hunyuan3D's custom_rasterizer (Phase 5); the nvcc of CUDA 13.0 stops in
#    glibc's mathcalls.h on Ubuntu 26.04, 13.3 builds both. Same lookup as
#    install_comfyui_media_libs.sh: CUDA_HOME, else /usr/local/cuda-13, else
#    /usr/local/cuda; CUDACXX, where set, names the compiler of the llama.cpp build.
echo -e "${BLUE}[5/12]${NC} Checking the CUDA toolkit (nvcc)..."
NVCC_PATH=""
for CANDIDATE in "${CUDACXX:-}" "${CUDA_HOME:+$CUDA_HOME/bin/nvcc}" /usr/local/cuda-13/bin/nvcc /usr/local/cuda/bin/nvcc; do
    if [ -n "$CANDIDATE" ] && [ -x "$CANDIDATE" ]; then
        NVCC_PATH="$CANDIDATE"
        break
    fi
done
if [ -n "$NVCC_PATH" ]; then
    NVCC_RELEASE=$("$NVCC_PATH" --version 2>/dev/null | sed -n 's/.*release \([0-9]*\.[0-9]*\).*/\1/p' | head -1)
    NVCC_MAJOR=$(echo "$NVCC_RELEASE" | cut -d. -f1)
    NVCC_MINOR=$(echo "$NVCC_RELEASE" | cut -d. -f2)
    if [ -n "$NVCC_RELEASE" ] && (( NVCC_MAJOR == 13 && NVCC_MINOR >= 3 )); then
        echo -e "${GREEN}${CHECK}${NC} nvcc: release $NVCC_RELEASE ($NVCC_PATH)"
    else
        echo -e "${RED}${CROSS}${NC} nvcc: release ${NVCC_RELEASE:-unknown} at $NVCC_PATH (need CUDA toolkit 13.3 or a later 13.x; installation guide, 1.4)"
        FAILED=$((FAILED + 1))
    fi
else
    echo -e "${RED}${CROSS}${NC} nvcc: not found (CUDACXX, CUDA_HOME, /usr/local/cuda-13/bin, /usr/local/cuda/bin; CUDA toolkit 13.3, installation guide, 1.4)"
    FAILED=$((FAILED + 1))
fi

# 6. Check Python (current platform requires 3.13 to match the cu130 nightly wheels)
echo -e "${BLUE}[6/12]${NC} Checking Python..."
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VENV_PYTHON="$SCRIPT_DIR/venv/bin/python"
# Python 3.13 is looked up where it actually lands: the project venv, python3.13
# on the PATH, and the uv-managed interpreter (older uv versions put it under
# ~/.local/share/uv/python/ without a python3.13 on the PATH, and non-login
# shells may omit ~/.local/bin). Only then does the check fall back to python3,
# which on Ubuntu 26.10 is 3.14.
is_python313() {
    [ -n "$1" ] && [ -x "$1" ] && "$1" -c 'import sys; sys.exit(0 if sys.version_info[:2] == (3, 13) else 1)' 2>/dev/null
}
PYTHON313=""
PYTHON313_SOURCE=""
if is_python313 "$VENV_PYTHON"; then
    PYTHON313="$VENV_PYTHON"; PYTHON313_SOURCE="venv"
elif command_exists python3.13 && is_python313 "$(command -v python3.13)"; then
    PYTHON313="$(command -v python3.13)"; PYTHON313_SOURCE="PATH"
elif command_exists uv; then
    UV_PYTHON=$(uv python find 3.13 2>/dev/null)
    if is_python313 "$UV_PYTHON"; then
        PYTHON313="$UV_PYTHON"; PYTHON313_SOURCE="uv"
    fi
fi
if [ -n "$PYTHON313" ]; then
    PYTHON_VERSION=$("$PYTHON313" --version 2>&1 | awk '{print $2}')
    echo -e "${GREEN}${CHECK}${NC} Python: $PYTHON_VERSION (need 3.13; $PYTHON313_SOURCE: $PYTHON313)"
elif command_exists python3; then
    PYTHON_VERSION=$(python3 --version | awk '{print $2}')
    echo -e "${RED}${CROSS}${NC} Python: $PYTHON_VERSION (need 3.13 — not found in ./venv, on the PATH or via 'uv python find 3.13'; installation guide, 1.2)"
    FAILED=$((FAILED + 1))
else
    echo -e "${RED}${CROSS}${NC} Python: python3 not found"
    FAILED=$((FAILED + 1))
fi

# 7. Check SpaCy NER Models
echo -e "${BLUE}[7/12]${NC} Checking SpaCy NER models..."
if [ -f "$VENV_PYTHON" ]; then
    SPACY_MISSING=()
    for MODEL in de_core_news_lg xx_ent_wiki_sm; do
        if ! "$VENV_PYTHON" -c "import spacy; spacy.util.is_package('$MODEL') or exit(1)" 2>/dev/null; then
            SPACY_MISSING+=("$MODEL")
        fi
    done
    if [ ${#SPACY_MISSING[@]} -eq 0 ]; then
        echo -e "${GREEN}${CHECK}${NC} SpaCy: Both NER models installed"
    else
        echo -e "${RED}${CROSS}${NC} SpaCy: Missing models: ${SPACY_MISSING[*]}"
        echo -e "        Install: venv/bin/pip install -r deployment/requirements-spacy.txt"
        FAILED=$((FAILED + 1))
    fi
else
    echo -e "${YELLOW}${WARNING}${NC} SpaCy: venv not found, cannot check (run setup first)"
    WARNINGS=$((WARNINGS + 1))
fi

# 8. Check llama-server binary (engine of the safety classifier: supervised llama.cpp children)
echo -e "${BLUE}[8/12]${NC} Checking llama-server binary..."
# Same resolution as gpu_service/config.py: LLAMA_SERVER_BIN, else
# <AI_TOOLS_BASE>/llama.cpp/build/bin/llama-server, with AI_TOOLS_BASE defaulting to
# the repo root (nested-tools layout, same convention as dlbackend/ComfyUI).
AI_TOOLS_BASE_RESOLVED="${AI_TOOLS_BASE:-$SCRIPT_DIR}"
LLAMA_SERVER_PATH="${LLAMA_SERVER_BIN:-$AI_TOOLS_BASE_RESOLVED/llama.cpp/build/bin/llama-server}"
# The pinned llama.cpp commit (docs/installation/SOFTWARE_VERSIONS.md, guide 3.4).
# The spawn line passes --fit and -cram, which older checkouts reject.
LLAMA_CPP_PIN="59d8402"

if [ -x "$LLAMA_SERVER_PATH" ]; then
    LLAMA_SERVER_VERSION=$("$LLAMA_SERVER_PATH" --version 2>&1 | grep -m1 "version:" || true)
    # "version: 8559 (59d840209)": the commit is the hash in parentheses
    LLAMA_SERVER_COMMIT=$(echo "$LLAMA_SERVER_VERSION" | sed -n 's/.*(\([0-9a-f]*\)).*/\1/p')
    if [ -n "$LLAMA_SERVER_COMMIT" ] && [ "${LLAMA_SERVER_COMMIT:0:${#LLAMA_CPP_PIN}}" = "$LLAMA_CPP_PIN" ]; then
        echo -e "${GREEN}${CHECK}${NC} llama-server: ${LLAMA_SERVER_VERSION} (pinned commit $LLAMA_CPP_PIN)"
        echo -e "        Path: $LLAMA_SERVER_PATH"
    elif [ -n "$LLAMA_SERVER_VERSION" ]; then
        echo -e "${RED}${CROSS}${NC} llama-server: ${LLAMA_SERVER_VERSION} — built from ${LLAMA_SERVER_COMMIT:-an unknown commit}, the pin is $LLAMA_CPP_PIN"
        echo -e "        Path: $LLAMA_SERVER_PATH"
        echo -e "        Rebuild: git -C llama.cpp checkout $LLAMA_CPP_PIN, then Phase 3.4 of docs/installation/UBUNTU_SERVER_FRESH_INSTALL.md"
        FAILED=$((FAILED + 1))
    else
        echo -e "${RED}${CROSS}${NC} llama-server: $LLAMA_SERVER_PATH ran but printed no version line"
        FAILED=$((FAILED + 1))
    fi
else
    echo -e "${RED}${CROSS}${NC} llama-server: not found or not executable"
    echo -e "        Expected: $LLAMA_SERVER_PATH"
    echo -e "        Build it: Phase 3.4 of docs/installation/UBUNTU_SERVER_FRESH_INSTALL.md"
    echo -e "        Elsewhere: set LLAMA_SERVER_BIN (or AI_TOOLS_BASE) for every entry point"
    FAILED=$((FAILED + 1))
fi

# 9. Check Node.js
echo -e "${BLUE}[9/12]${NC} Checking Node.js..."
if command_exists node; then
    # The range of public/ai4artsed-frontend/package.json, engines: ^20.19.0 || >=22.12.0
    NODE_VERSION=$(node --version | cut -d'v' -f2)
    NODE_MAJOR=$(echo "$NODE_VERSION" | cut -d. -f1)
    NODE_MINOR=$(echo "$NODE_VERSION" | cut -d. -f2)
    if (( (NODE_MAJOR == 20 && NODE_MINOR >= 19) || (NODE_MAJOR == 22 && NODE_MINOR >= 12) || NODE_MAJOR > 22 )); then
        echo -e "${GREEN}${CHECK}${NC} Node.js: v$NODE_VERSION (need ^20.19.0 or >=22.12.0)"
    else
        echo -e "${RED}${CROSS}${NC} Node.js: v$NODE_VERSION (need ^20.19.0 or >=22.12.0)"
        FAILED=$((FAILED + 1))
    fi
else
    echo -e "${RED}${CROSS}${NC} Node.js: node not found"
    FAILED=$((FAILED + 1))
fi

# 10. Check Ports. LLM/VLM inference runs as llama-server children on loopback
#    ports 17820-17859 (GPU service port + 17, 40 ports); a busy one is skipped by
#    the supervisor, so only the fixed service ports are checked here.
echo -e "${BLUE}[10/12]${NC} Checking required ports..."
# 17801 = DevServer (prod) | 17802 = DevServer (dev) | 17803 = GPU Service | 17804 = ComfyUI
# 17811 / 17812 = the DevServer's machine listener (loopback, prod / dev; UCD-615 Stage 2)
PORTS=(17801 17803 17804)
PORTS_OK=true

for PORT in "${PORTS[@]}"; do
    # ss first: it needs no sudo, which a non-TTY shell cannot answer.
    if command_exists ss; then
        if ss -tuln 2>/dev/null | grep -qE ":${PORT}([[:space:]]|$)"; then
            echo -e "${YELLOW}${WARNING}${NC} Port $PORT is already in use"
            WARNINGS=$((WARNINGS + 1))
            PORTS_OK=false
        fi
    elif command_exists lsof; then
        if lsof -i :$PORT >/dev/null 2>&1; then
            echo -e "${YELLOW}${WARNING}${NC} Port $PORT is already in use"
            WARNINGS=$((WARNINGS + 1))
            PORTS_OK=false
        fi
    fi
done

if $PORTS_OK; then
    echo -e "${GREEN}${CHECK}${NC} Ports: 17801 (backend), 17803 (gpu service), 17804 (comfyui) are available"
fi

# 11. Check Internet Connectivity
echo -e "${BLUE}[11/12]${NC} Checking internet connectivity..."
if ping -c 1 8.8.8.8 >/dev/null 2>&1; then
    echo -e "${GREEN}${CHECK}${NC} Internet: Connected"
else
    echo -e "${RED}${CROSS}${NC} Internet: Not connected (required for downloads)"
    FAILED=$((FAILED + 1))
fi

# 12. Check System Packages
echo -e "${BLUE}[12/12]${NC} Checking required system packages..."
MISSING_PACKAGES=()

# Essential packages
PACKAGES=("git" "curl" "wget" "gcc" "make" "cmake")

for PKG in "${PACKAGES[@]}"; do
    if ! command_exists "$PKG"; then
        MISSING_PACKAGES+=("$PKG")
    fi
done

if [ ${#MISSING_PACKAGES[@]} -eq 0 ]; then
    echo -e "${GREEN}${CHECK}${NC} System packages: All essential packages installed"
else
    echo -e "${YELLOW}${WARNING}${NC} System packages: Missing: ${MISSING_PACKAGES[*]}"
    WARNINGS=$((WARNINGS + 1))
fi

# Summary
echo ""
echo "========================================"
echo -e "${BLUE}Summary:${NC}"
echo "========================================"

if [ $FAILED -eq 0 ] && [ $WARNINGS -eq 0 ]; then
    echo -e "${GREEN}${CHECK} All checks passed!${NC}"
    echo ""
    echo "Your system meets all requirements for AI4ArtsEd installation."
    echo ""
    echo "Next steps:"
    echo "  1. Follow: docs/installation/UBUNTU_SERVER_FRESH_INSTALL.md"
    echo "  2. API keys (optional, per provider): see Phase 7 of the install guide"
    echo ""
    exit 0
elif [ $FAILED -eq 0 ]; then
    echo -e "${YELLOW}${WARNING} Passed with $WARNINGS warning(s)${NC}"
    echo ""
    echo "Your system meets minimum requirements, but some issues need attention."
    echo "Installation should work, but performance might be affected."
    echo ""
    exit 0
else
    echo -e "${RED}${CROSS} Failed: $FAILED critical check(s) failed${NC}"
    if [ $WARNINGS -gt 0 ]; then
        echo -e "${YELLOW}${WARNING} Also $WARNINGS warning(s)${NC}"
    fi
    echo ""
    echo "Your system does NOT meet requirements. Please fix the issues above."
    echo ""
    echo "See: docs/installation/SYSTEM_REQUIREMENTS.md"
    echo ""
    exit 1
fi
