#!/bin/bash
# AI4ArtsEd DevServer - Setup Script
# Creates venv, exports directory, builds frontend, prepares for configuration

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Get script directory (repo root)
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

echo -e "${BLUE}=== AI4ArtsEd DevServer - Setup ===${NC}"
echo ""
echo "This script will:"
echo "  1. Create Python virtual environment (python3.13)"
echo "  2. Install Python dependencies, in the order requirements.txt names"
echo "  3. Create exports directories"
echo "  4. Build frontend production bundle"
echo ""
echo "Installation directory: $SCRIPT_DIR"
echo ""

# Check Python version: 3.13, the one the pinned torch wheels are built for
# (requirements.txt, check_prerequisites.sh).
echo -e "${BLUE}[Checking]${NC} Python version..."
if ! command -v python3.13 &> /dev/null; then
    echo -e "${RED}[✗]${NC} python3.13 not found. The platform needs Python 3.13 (see check_prerequisites.sh)."
    exit 1
fi
echo -e "${GREEN}[✓]${NC} $(python3.13 --version) found"

# Check Node.js version
echo -e "${BLUE}[Checking]${NC} Node.js version..."
if ! command -v node &> /dev/null; then
    echo -e "${RED}[✗]${NC} Node.js not found. Please install Node.js ^20.19.0 or >=22.12.0 first."
    exit 1
fi

# The range of public/ai4artsed-frontend/package.json, engines: ^20.19.0 || >=22.12.0
NODE_VERSION=$(node --version | cut -d 'v' -f 2)
NODE_MAJOR=$(echo "$NODE_VERSION" | cut -d '.' -f 1)
NODE_MINOR=$(echo "$NODE_VERSION" | cut -d '.' -f 2)
if ! (( (NODE_MAJOR == 20 && NODE_MINOR >= 19) || (NODE_MAJOR == 22 && NODE_MINOR >= 12) || NODE_MAJOR > 22 )); then
    echo -e "${RED}[✗]${NC} Node.js v$NODE_VERSION found. Node.js ^20.19.0 or >=22.12.0 required."
    exit 1
fi

echo -e "${GREEN}[✓]${NC} Node.js $(node --version) found"

# Step 1: Create Python virtual environment
echo ""
echo -e "${BLUE}[1/4]${NC} Creating Python virtual environment..."

if [ -d "venv" ]; then
    echo -e "${YELLOW}[⚠]${NC} Virtual environment already exists"
    # Kept unless the answer is y; no answer (end of input) keeps it too.
    read -p "Recreate it? (y/N): " -n 1 -r || REPLY=""
    echo
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        rm -rf venv
        python3.13 -m venv venv
        echo -e "${GREEN}[✓]${NC} Virtual environment recreated"
    else
        echo -e "${BLUE}[→]${NC} Keeping existing venv"
    fi
else
    python3.13 -m venv venv
    echo -e "${GREEN}[✓]${NC} Virtual environment created"
fi

# Activate venv and install dependencies
echo -e "${BLUE}[Installing]${NC} Python dependencies..."
source venv/bin/activate

# Upgrade pip
pip install --upgrade pip > /dev/null 2>&1

# Install dependencies, in the order requirements.txt names: the PyTorch
# stack first (its pinned wheels), then requirements.txt, then the git
# packages. Until 2026-10-10 this installed requirements.txt alone (S-048).
if [ ! -f "requirements.txt" ]; then
    echo -e "${RED}[✗]${NC} requirements.txt not found!"
    exit 1
fi
pip install -r deployment/requirements-torch.txt
pip install -r requirements.txt
pip install -r deployment/requirements-git.txt
python scripts/validate_transformers_runtime.py
echo -e "${GREEN}[✓]${NC} Python dependencies installed"

# SpaCy NER models for the Stage-1 DSGVO check (pinned wheels).
# The devserver refuses to start when they are missing (devserver/my_app/__init__.py).
echo -e "${BLUE}[Installing]${NC} SpaCy NER models (DSGVO check)..."
pip install -r deployment/requirements-spacy.txt
echo -e "${GREEN}[✓]${NC} SpaCy NER models installed"

deactivate

# Step 2: Create exports directories
echo ""
echo -e "${BLUE}[2/4]${NC} Creating exports directories..."

mkdir -p exports/json
echo -e "${GREEN}[✓]${NC} Exports directories created"

# Step 3: Build frontend
echo ""
echo -e "${BLUE}[3/4]${NC} Building frontend production bundle..."

if [ ! -d "public/ai4artsed-frontend" ]; then
    echo -e "${RED}[✗]${NC} Frontend directory not found!"
    exit 1
fi

cd public/ai4artsed-frontend

# Install npm dependencies: npm ci installs package-lock.json as it is and
# leaves it unchanged (the installation guide runs the same command).
echo -e "${BLUE}[Installing]${NC} npm dependencies (this may take a few minutes)..."
npm ci

# Build production bundle
echo -e "${BLUE}[Building]${NC} frontend bundle..."
npm run build

if [ -f "dist/index.html" ]; then
    echo -e "${GREEN}[✓]${NC} Frontend built successfully"
else
    echo -e "${RED}[✗]${NC} Frontend build failed!"
    exit 1
fi

cd "$SCRIPT_DIR"

# Step 4: Configuration reminder
echo ""
echo -e "${BLUE}[4/4]${NC} Configuration needed:"
echo ""
echo -e "${YELLOW}Next steps:${NC}"
echo ""
echo -e "  1. ${BLUE}Install ComfyUI and the platform's nodes${NC} (ComfyUI under dlbackend/ComfyUI):"
echo -e "     ${BLUE}./install_comfyui_nodes.sh${NC}  (or COMFYUI_PATH=/path/to/ComfyUI ./install_comfyui_nodes.sh)"
echo -e "     then the models: ${BLUE}./download_models.sh${NC}"
echo -e "     and the safety classifier the safety checks ask: ${BLUE}./download_safety_classifier.sh${NC}"
echo "     (docs/installation/UBUNTU_SERVER_FRESH_INSTALL.md, Phase 5)"
echo ""
echo -e "  2. Settings: ${BLUE}./venv/bin/python devserver/scripts/write_initial_settings.py${NC} writes"
echo "     devserver/user_settings.json; the Settings page changes it once the server runs"
echo "     (UI mode, safety level, models)."
echo "     PORT: 17802 by default (devserver/config.py); 5_start_backend_prod.sh exports 17801."
echo "     No password is built in. After the first start of the backend:"
echo -e "     ${BLUE}./venv/bin/python devserver/scripts/set_admin_account.py${NC}  (as the user the backend runs as)"
echo "     sets the admin account and the settings password."
echo ""
echo "  3. Provider keys: one key file per provider under devserver/, named in"
echo -e "     ${BLUE}devserver/config/llm_providers.json${NC} (key_file), or the env_var it names."
echo ""
echo -e "  4. See ${BLUE}docs/installation/UBUNTU_SERVER_FRESH_INSTALL.md${NC} for the whole path"
# The versioned git hooks (scripts/git-hooks): among them the gates that keep
# passwords, keys and tokens out of commits, their messages and pushes.
if git -C "$SCRIPT_DIR" rev-parse --git-dir >/dev/null 2>&1; then
    "$SCRIPT_DIR/scripts/install-hooks.sh"
fi

echo ""
echo -e "${GREEN}[✓]${NC} Setup complete!"
echo ""
echo "To start the server:"
echo -e "  ${BLUE}cd devserver${NC}"
echo -e "  ${BLUE}source ../venv/bin/activate${NC}"
echo -e "  ${BLUE}python3 server.py${NC}"
echo ""
