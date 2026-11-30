#!/bin/bash
# AI4ArtsEd DevServer - Update Script
# Pulls the latest code (fast-forward only), updates the DevServer's and
# ComfyUI's dependencies, rebuilds the frontend, restarts the units and checks
# the services. Environment passed on to install_comfyui_nodes.sh:
# SKIP_RASTERIZER, CUDA_HOME, SKIP_MEDIA_LIBS, NO_CONSTRAINTS, COMFYUI_PATH.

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

echo -e "${BLUE}=== AI4ArtsEd DevServer - Update ===${NC}"
echo ""
echo "This script will:"
echo "  1. Pull the latest code from git (fast-forward only)"
echo "  2. Update the DevServer's Python dependencies"
echo "  3. Update ComfyUI's Python dependencies and the platform's nodes"
echo "  4. Rebuild the frontend"
echo "  5. Restart the systemd units that exist"
echo "  6. Check the restarted services"
echo ""

# Check for uncommitted changes
if ! git diff-index --quiet HEAD -- 2>/dev/null; then
    echo -e "${YELLOW}[⚠]${NC} You have uncommitted changes:"
    git status --short
    echo ""
    read -p "Continue anyway? (y/n): " -n 1 -r || REPLY=""
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        echo -e "${RED}[✗]${NC} Update cancelled"
        exit 1
    fi
fi

# Step 1: Git pull
echo ""
echo -e "${BLUE}[1/6]${NC} Pulling latest code..."

CURRENT_BRANCH=$(git rev-parse --abbrev-ref HEAD)
echo -e "${BLUE}[→]${NC} Current branch: $CURRENT_BRANCH"

# Fast-forward only: a branch that diverged from origin stops here instead of
# getting a merge commit nobody asked for.
if git pull --ff-only origin "$CURRENT_BRANCH"; then
    echo -e "${GREEN}[✓]${NC} Code updated"
else
    echo -e "${RED}[✗]${NC} Git pull failed (not a fast-forward, or no connection)"
    exit 1
fi

# Step 2: Update Python dependencies
echo ""
echo -e "${BLUE}[2/6]${NC} Updating the DevServer's Python dependencies..."

if [ ! -d "venv" ]; then
    echo -e "${RED}[✗]${NC} Virtual environment not found. Run setup.sh first."
    exit 1
fi

source venv/bin/activate

# Upgrade pip
pip install --upgrade pip > /dev/null 2>&1

# Update dependencies, in the order requirements.txt names: the PyTorch
# stack first, then requirements.txt, then the git packages (S-048).
if pip install -r deployment/requirements-torch.txt \
   && pip install -r requirements.txt \
   && pip install -r deployment/requirements-git.txt; then
    python scripts/validate_transformers_runtime.py
    echo -e "${GREEN}[✓]${NC} Python dependencies updated"
else
    echo -e "${RED}[✗]${NC} Failed to update Python dependencies"
    deactivate
    exit 1
fi

# Keep SpaCy NER models in sync with deployment/requirements-spacy.txt
# (no-op when the pinned wheels are already installed)
if pip install -r deployment/requirements-spacy.txt; then
    echo -e "${GREEN}[✓]${NC} SpaCy NER models up to date"
else
    echo -e "${RED}[✗]${NC} Failed to install SpaCy NER models"
    deactivate
    exit 1
fi

deactivate

# Step 3: ComfyUI's venv. The node installer installs into it under
# comfyui_nodes/ai4artsed_comfyui/constraints.txt, links the platform's nodes
# and brings the media station libraries up to their pinned commits; it is the
# command of Phase 5 of the installation guide and changes nothing that is
# already current.
echo ""
echo -e "${BLUE}[3/6]${NC} Updating ComfyUI's Python dependencies and nodes..."
"$SCRIPT_DIR/install_comfyui_nodes.sh"
echo -e "${GREEN}[✓]${NC} ComfyUI's venv and nodes up to date"

# Step 4: Rebuild frontend
echo ""
echo -e "${BLUE}[4/6]${NC} Rebuilding frontend..."

cd public/ai4artsed-frontend

# Install package-lock.json as it is, and leave it unchanged
echo -e "${BLUE}[Installing]${NC} npm dependencies..."
npm ci

# Rebuild
echo -e "${BLUE}[Building]${NC} frontend bundle..."
if npm run build; then
    echo -e "${GREEN}[✓]${NC} Frontend rebuilt"
else
    echo -e "${RED}[✗]${NC} Frontend build failed"
    exit 1
fi

cd "$SCRIPT_DIR"

# Step 5: Restart the units that exist. ComfyUI's too: the platform's nodes
# are linked into custom_nodes and read at ComfyUI's start, so a ComfyUI left
# running keeps the old code (S-047). systemd orders the three by the units'
# After= lines: GPU service, ComfyUI, backend.
echo ""
echo -e "${BLUE}[5/6]${NC} Restarting services..."

UNITS=()
for unit in ai4artsed-gpu ai4artsed-comfyui ai4artsed-backend; do
    if systemctl list-unit-files "$unit.service" 2>/dev/null | grep -q "^$unit\.service"; then
        UNITS+=("$unit")
    fi
done

if [ ${#UNITS[@]} -eq 0 ]; then
    echo -e "${YELLOW}[ℹ]${NC} No ai4artsed systemd unit installed, nothing restarted."
    echo "    The start scripts are listed in README.md, section Operation."
else
    echo -e "${BLUE}[Restarting]${NC} ${UNITS[*]} (requires sudo)"
    sudo systemctl restart "${UNITS[@]}"
    echo -e "${GREEN}[✓]${NC} Restart issued"
fi

# Step 6: The restarted units have to answer within 60 s. The backend's port
# is the one its unit sets (install_systemd_services.sh: PORT, 17801 by default).
echo ""
echo -e "${BLUE}[6/6]${NC} Checking services..."

health_url() {
    case "$1" in
        ai4artsed-gpu) echo "http://127.0.0.1:17803/api/health" ;;
        ai4artsed-comfyui) echo "http://127.0.0.1:17804/system_stats" ;;
        ai4artsed-backend)
            local port
            port=$(systemctl show -p Environment --value ai4artsed-backend.service | tr ' ' '\n' | sed -n 's/^PORT=//p')
            echo "http://127.0.0.1:${port:-17801}/" ;;
    esac
}

PENDING=("${UNITS[@]}")
for i in $(seq 1 30); do
    [ ${#PENDING[@]} -eq 0 ] && break
    STILL=()
    for unit in "${PENDING[@]}"; do
        if curl -fsS --max-time 2 "$(health_url "$unit")" > /dev/null 2>&1; then
            echo -e "${GREEN}[✓]${NC} $unit answers (after $((i * 2)) s)"
        else
            STILL+=("$unit")
        fi
    done
    PENDING=("${STILL[@]}")
    [ ${#PENDING[@]} -eq 0 ] || sleep 2
done

if [ ${#PENDING[@]} -gt 0 ]; then
    echo -e "${RED}[✗]${NC} Not answering after 60 s: ${PENDING[*]}"
    echo "    Inspect with: journalctl $(printf -- '-u %s ' "${PENDING[@]}")-n 80 --no-pager"
    exit 1
fi

# Summary
echo ""
echo -e "${GREEN}[✓]${NC} Update complete!"
echo ""

# Show version info
if command -v git &> /dev/null; then
    COMMIT=$(git rev-parse --short HEAD)
    COMMIT_DATE=$(git log -1 --format=%cd --date=short)
    echo "Current version:"
    echo -e "  Commit: ${BLUE}$COMMIT${NC}"
    echo -e "  Date: ${BLUE}$COMMIT_DATE${NC}"
    echo ""
fi

echo "View logs:"
echo -e "  ${BLUE}sudo journalctl -u ai4artsed-backend -f${NC}"
echo ""
