#!/bin/bash
# AI4ArtsEd - Systemd Services Installation
# Makes GPU service, ComfyUI, backend, and cloudflared start automatically on boot
#
# REQUIRES: sudo privileges
# RUN ONCE: After initial setup on production/remote servers
#
# Usage: sudo ./install_systemd_services.sh

set -e

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

# Check if running as root
if [ "$EUID" -ne 0 ]; then
    echo -e "${RED}[✗]${NC} This script must be run with sudo"
    echo "    Usage: sudo ./install_systemd_services.sh"
    exit 1
fi

# Get the actual user (not root)
ACTUAL_USER="${SUDO_USER:-$USER}"
if [ "$ACTUAL_USER" = "root" ]; then
    echo -e "${RED}[✗]${NC} Cannot determine actual user. Don't run as root directly."
    echo "    Usage: sudo ./install_systemd_services.sh"
    exit 1
fi

# Get script directory (should be repo root)
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DEVSERVER_DIR="$SCRIPT_DIR/devserver"
GPU_SERVICE_DIR="$SCRIPT_DIR/gpu_service"
VENV_PYTHON="$SCRIPT_DIR/venv/bin/python"

echo -e "${BLUE}=== AI4ArtsEd - Systemd Services Setup ===${NC}"
echo ""
echo "This will configure automatic startup on boot for:"
echo "  - Cloudflared tunnel (if config exists)"
echo "  - AI4ArtsEd GPU service"
echo "  - ComfyUI"
echo "  - AI4ArtsEd backend"
echo ""
echo "Installation directory: $SCRIPT_DIR"
echo "Running as user: $ACTUAL_USER"
echo ""

# Verify required services exist
if [ ! -f "$DEVSERVER_DIR/server.py" ]; then
    echo -e "${RED}[✗]${NC} server.py not found in $DEVSERVER_DIR"
    exit 1
fi

if [ ! -f "$GPU_SERVICE_DIR/server.py" ]; then
    echo -e "${RED}[✗]${NC} server.py not found in $GPU_SERVICE_DIR"
    exit 1
fi

if [ ! -x "$VENV_PYTHON" ]; then
    echo -e "${RED}[✗]${NC} Python executable not found at $VENV_PYTHON"
    exit 1
fi

# Detect port from environment or default
BACKEND_PORT="${PORT:-17801}"
echo -e "${BLUE}[Info]${NC} Backend will run on port $BACKEND_PORT"
echo ""

# ============================================
# Step 1: Cloudflared Service
# ============================================
echo -e "${BLUE}[1/6]${NC} Checking Cloudflared..."

CLOUDFLARED_CONFIG="/etc/cloudflared/config.yml"

if [ -f "$CLOUDFLARED_CONFIG" ]; then
    echo -e "${GREEN}[✓]${NC} Cloudflared config found: $CLOUDFLARED_CONFIG"

    # Preflight (UCD-591 F2.4): the unit below runs cloudflared as
    # $ACTUAL_USER, not as root. A tunnel credentials file under /root/, or
    # one that user cannot read, leaves the tunnel down at boot. The installer
    # does not move or re-own secrets; it says what to do.
    CF_CREDENTIALS_FILE=$(sed -n 's/^[[:space:]]*credentials-file:[[:space:]]*//p' "$CLOUDFLARED_CONFIG" \
        | head -n 1 | sed -e 's/[[:space:]]*#.*$//' -e 's/^["'\'']//' -e 's/["'\'']$//')
    if [ -n "$CF_CREDENTIALS_FILE" ]; then
        CF_CREDENTIALS_PROBLEM=""
        case "$CF_CREDENTIALS_FILE" in
            /root/*) CF_CREDENTIALS_PROBLEM="lies under /root/" ;;
        esac
        if [ -z "$CF_CREDENTIALS_PROBLEM" ] && ! sudo -u "$ACTUAL_USER" test -r "$CF_CREDENTIALS_FILE"; then
            CF_CREDENTIALS_PROBLEM="is not readable by $ACTUAL_USER"
        fi
        if [ -n "$CF_CREDENTIALS_PROBLEM" ]; then
            echo -e "${YELLOW}[⚠]${NC} Tunnel credentials file $CF_CREDENTIALS_FILE $CF_CREDENTIALS_PROBLEM."
            echo "    cloudflared runs as $ACTUAL_USER (User=$ACTUAL_USER) and will not start the tunnel."
            echo "    Recommended: keep the credentials file in /etc/cloudflared/, readable by that user only:"
            echo "      sudo install -o $ACTUAL_USER -g $ACTUAL_USER -m 0600 <credentials>.json /etc/cloudflared/"
            echo "      (or: sudo chown $ACTUAL_USER:$ACTUAL_USER <file> && sudo chmod 0600 <file>)"
            echo "    and point credentials-file: in $CLOUDFLARED_CONFIG at it."
            echo "    Run the web tunnel and an SSH tunnel as separate tunnels with separate"
            echo "    credentials, so the web service's user never holds the SSH tunnel's secret."
        else
            echo -e "${GREEN}[✓]${NC} Tunnel credentials readable by $ACTUAL_USER: $CF_CREDENTIALS_FILE"
        fi
    else
        echo -e "${YELLOW}[⚠]${NC} No credentials-file: in $CLOUDFLARED_CONFIG; cloudflared will look in its default places."
    fi

    # Check if service file exists
    if [ -f "/etc/systemd/system/cloudflared.service" ]; then
        echo -e "${BLUE}[→]${NC} Cloudflared service already exists"
    else
        echo -e "${BLUE}[Creating]${NC} Cloudflared systemd service..."

        cat > /etc/systemd/system/cloudflared.service << EOF
[Unit]
Description=Cloudflared Tunnel
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
User=$ACTUAL_USER
ExecStart=/usr/local/bin/cloudflared --config $CLOUDFLARED_CONFIG tunnel run
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
EOF
        echo -e "${GREEN}[✓]${NC} Cloudflared service created"
    fi

    # Enable cloudflared
    systemctl daemon-reload
    systemctl enable cloudflared
    echo -e "${GREEN}[✓]${NC} Cloudflared enabled for boot"

    CLOUDFLARED_ENABLED=true
else
    echo -e "${YELLOW}[⚠]${NC} No cloudflared config at $CLOUDFLARED_CONFIG"
    echo "    Skipping cloudflared setup. Configure manually if needed."
    CLOUDFLARED_ENABLED=false
fi

# ============================================
# Step 2: GPU Service
# ============================================
echo ""
echo -e "${BLUE}[2/6]${NC} Creating AI4ArtsEd GPU service..."

cat > /etc/systemd/system/ai4artsed-gpu.service << EOF
[Unit]
Description=AI4ArtsEd GPU Service
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
User=$ACTUAL_USER
WorkingDirectory=$GPU_SERVICE_DIR
Environment=GPU_SERVICE_PORT=17803
# The card's turn is handed out by the backend's gate (devserver/my_app/services/gpu_gate.py).
# This service asks for it on the backend's machine listener, a loopback port of
# the backend's own with threads no browser stream can hold (UCD-615 Stage 2,
# devserver/my_app/utils/machine_listener.py); PORT stays as the fallback.
Environment=PORT=$BACKEND_PORT
Environment=AI4ARTSED_MACHINE_URL=http://127.0.0.1:$((BACKEND_PORT + 10))
Environment=PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
Environment=HOME=/home/$ACTUAL_USER
Environment=PATH=$SCRIPT_DIR/venv/bin:/usr/local/bin:/usr/bin:/bin
ExecStart=$VENV_PYTHON $GPU_SERVICE_DIR/server.py
Restart=on-failure
RestartSec=15
TimeoutStartSec=300
# One descriptor per connection, model file and llama-server pipe; systemd's
# default soft limit of 1024 leaves a seminar too little room (UCD-615 Stage 2).
LimitNOFILE=65536

# The llama-server children of this service live in its cgroup. KillMode=mixed
# sends the stop signal to the service alone, so its own shutdown ends each
# child in order — the card released, the state file written — instead of
# systemd signalling the whole group at once and leaving the coordinator's
# bookkeeping to guess.
#
# This works only while the process systemd signals IS the Python process: a
# wrapper script must hand its place over with exec (2_start_gpu_service.sh
# does), or SIGTERM reaches a shell that knows nothing about the children.
KillMode=mixed
# Explicit because the shutdown sweep is written against it: children are ended
# all at once, bounded at 20 s in total. The distro default is whatever the
# machine says, and this path must not depend on that.
TimeoutStopSec=45
# An overrun means the sweep itself is stuck — 20 s of work given 45 s of room —
# and the state that explains it lives in the process. So systemd sends SIGABRT
# rather than SIGKILL: the service dumps core (coredumpctl debug ai4artsed-gpu
# has the stack of whatever was holding on) and only then, after
# TimeoutAbortSec, does the group get SIGKILL. The children go with it either
# way; what this buys is the report.
TimeoutStopFailureMode=abort
StandardOutput=journal
StandardError=journal

[Install]
WantedBy=multi-user.target
EOF

echo -e "${GREEN}[✓]${NC} GPU service created"

systemctl daemon-reload
systemctl enable ai4artsed-gpu
echo -e "${GREEN}[✓]${NC} GPU service enabled for boot"

# ============================================
# Step 3: ComfyUI
# ============================================
# systemd is ComfyUI's one owner: the backend unit below switches the backend's
# own start of ComfyUI off (COMFYUI_AUTO_START=false), and the GPU service
# restarts this unit when its VRAM sensor is lost (step 5).
echo ""
echo -e "${BLUE}[3/6]${NC} Creating ComfyUI service..."

cat > /etc/systemd/system/ai4artsed-comfyui.service << EOF
[Unit]
Description=AI4ArtsEd ComfyUI (port 17804)
After=network-online.target ai4artsed-gpu.service
Wants=network-online.target ai4artsed-gpu.service

[Service]
Type=simple
User=$ACTUAL_USER
WorkingDirectory=$SCRIPT_DIR
Environment=HOME=/home/$ACTUAL_USER
# The journal records the output; no protocol file beside it (_record.sh).
Environment=RECORD=0
# The platform's nodes reach the backend's chat proxy on its machine listener
# (comfyui_nodes/ai4artsed_comfyui/_devserver.py; UCD-615 Stage 2); PORT stays as the fallback.
Environment=PORT=$BACKEND_PORT
Environment=AI4ARTSED_MACHINE_URL=http://127.0.0.1:$((BACKEND_PORT + 10))
ExecStart=/usr/bin/bash $SCRIPT_DIR/2_start_comfyui.sh
Restart=always
RestartSec=15
TimeoutStartSec=300
LimitNOFILE=65536
StandardOutput=journal
StandardError=journal

[Install]
WantedBy=multi-user.target
EOF

echo -e "${GREEN}[✓]${NC} ComfyUI service created"

systemctl daemon-reload
systemctl enable ai4artsed-comfyui
echo -e "${GREEN}[✓]${NC} ComfyUI enabled for boot"

# ============================================
# Step 4: Backend Service
# ============================================
echo ""
echo -e "${BLUE}[4/6]${NC} Creating AI4ArtsEd backend service..."

# Determine dependencies
if [ "$CLOUDFLARED_ENABLED" = true ]; then
    AFTER_DEPS="After=network-online.target ai4artsed-gpu.service ai4artsed-comfyui.service cloudflared.service"
    WANTS_DEPS="Wants=network-online.target ai4artsed-gpu.service ai4artsed-comfyui.service cloudflared.service"
else
    AFTER_DEPS="After=network-online.target ai4artsed-gpu.service ai4artsed-comfyui.service"
    WANTS_DEPS="Wants=network-online.target ai4artsed-gpu.service ai4artsed-comfyui.service"
fi

cat > /etc/systemd/system/ai4artsed-backend.service << EOF
[Unit]
Description=AI4ArtsEd Backend Server
$AFTER_DEPS
$WANTS_DEPS

[Service]
Type=simple
User=$ACTUAL_USER
WorkingDirectory=$DEVSERVER_DIR
Environment=PORT=$BACKEND_PORT
# The second, loopback-only listener for GPU leases and the chat proxy of the
# GPU and ComfyUI units above (UCD-615 Stage 2; config.MACHINE_PORT).
Environment=MACHINE_PORT=$((BACKEND_PORT + 10))
# ComfyUI is the unit's above, not the backend's to start.
Environment=COMFYUI_AUTO_START=false
Environment=DISABLE_API_CACHE=false
Environment=HOME=/home/$ACTUAL_USER
Environment=PATH=$SCRIPT_DIR/venv/bin:/usr/local/bin:/usr/bin:/bin
# The search index of the knowledge library is built from the library files
# before every start; it takes under a second. The leading - lets the backend
# start when the build fails; the journal then names the cause.
ExecStartPre=-$VENV_PYTHON $DEVSERVER_DIR/scripts/build_knowledge_index.py
ExecStart=$VENV_PYTHON $DEVSERVER_DIR/server.py
Restart=always
RestartSec=5
# Up to CONNECTION_LIMIT (300) open connections on the public listener plus the
# machine listener's, each a descriptor; systemd's default soft limit of 1024
# is too close (UCD-615 Stage 2).
LimitNOFILE=65536

# Give time for cleanup on stop
TimeoutStopSec=10

[Install]
WantedBy=multi-user.target
EOF

echo -e "${GREEN}[✓]${NC} Backend service created"

# Enable backend
systemctl daemon-reload
systemctl enable ai4artsed-backend
echo -e "${GREEN}[✓]${NC} Backend enabled for boot"

# ============================================
# Step 5: ComfyUI restart by the GPU service
# ============================================
# When the GPU service loses its VRAM sensor it restarts ComfyUI to take the
# memory back, as sudo -n, which asks for no password and fails without this
# rule (gpu_service/services/vram_coordinator.py). The rule permits that one
# command and nothing else.
echo ""
echo -e "${BLUE}[5/6]${NC} Permitting the GPU service to restart ComfyUI..."

SUDOERS_FILE="/etc/sudoers.d/ai4artsed-comfyui"
SUDOERS_TMP="$(mktemp)"
echo "$ACTUAL_USER ALL=(root) NOPASSWD: /usr/bin/systemctl restart ai4artsed-comfyui.service" > "$SUDOERS_TMP"
if visudo -cqf "$SUDOERS_TMP"; then
    install -o root -g root -m 0440 "$SUDOERS_TMP" "$SUDOERS_FILE"
    echo -e "${GREEN}[✓]${NC} $SUDOERS_FILE written"
else
    echo -e "${RED}[✗]${NC} The sudoers rule did not pass visudo; $SUDOERS_FILE not written"
fi
rm -f "$SUDOERS_TMP"

# ============================================
# Step 6: Summary
# ============================================
echo ""
echo -e "${BLUE}[6/6]${NC} Installation complete!"
echo ""
echo -e "${GREEN}=== Summary ===${NC}"
echo ""

if [ "$CLOUDFLARED_ENABLED" = true ]; then
    echo "  Cloudflared:  enabled (starts on boot)"
    echo "                sudo systemctl start cloudflared"
    echo "                sudo systemctl status cloudflared"
else
    echo "  Cloudflared:  not configured"
fi

echo ""
echo "  GPU Service:  enabled (starts on boot, port 17803)"
echo "                sudo systemctl start ai4artsed-gpu"
echo "                sudo systemctl status ai4artsed-gpu"
echo ""
echo "  ComfyUI:      enabled (starts on boot, port 17804)"
echo "                sudo systemctl start ai4artsed-comfyui"
echo "                sudo systemctl status ai4artsed-comfyui"
echo ""
echo "  Backend:      enabled (starts on boot, port $BACKEND_PORT)"
echo "                sudo systemctl start ai4artsed-backend"
echo "                sudo systemctl status ai4artsed-backend"
echo ""
echo -e "${YELLOW}Commands:${NC}"
echo "  Start now:    sudo systemctl start ai4artsed-backend"
echo "  Stop:         sudo systemctl stop ai4artsed-backend"
echo "  Logs:         sudo journalctl -u ai4artsed-backend -f"
echo "  Disable:      sudo systemctl disable ai4artsed-backend"
echo ""
echo -e "${GREEN}[✓]${NC} Server will now start automatically after reboot!"
echo ""
