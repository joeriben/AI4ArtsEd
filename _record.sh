#!/bin/bash
# Terminal recording helper for AI4ArtsEd services.
# Source this from a startup script AFTER setting RECORD_SERVICE_NAME.
# When RECORD=1, all subsequent stdout/stderr is tee'd to a protocol file.
#
# Usage (in startup script):
#   RECORD_SERVICE_NAME="backend"
#   source "$SCRIPT_DIR/_record.sh"
#
# Environment:
#   RECORD=1              - Enable recording (default: ON always, RECORD=0 to disable)
#   RECORD_SERVICE_NAME   - Service name for filename (REQUIRED if RECORD=1)
#
# The protocols go to logs/protocols/ in the installation folder (the folder
# this file lies in), which .gitignore keeps out of the repository. Each
# installation records into its own folder.

_setup_recording() {
    local default="1"

    if [[ "${RECORD:-$default}" != "1" ]]; then
        return
    fi

    if [[ -z "${RECORD_SERVICE_NAME:-}" ]]; then
        echo "WARNING: RECORD=1 but RECORD_SERVICE_NAME not set. Recording disabled."
        return
    fi

    local proto_dir
    proto_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/logs/protocols"
    mkdir -p "$proto_dir"

    # Build filename: Teilprotokoll {D} {M} {YYYY} {service}.txt (unpadded day/month)
    local logfile="$proto_dir/Teilprotokoll $(date +'%-d %-m %Y') ${RECORD_SERVICE_NAME}.txt"

    # Append restart separator if file already exists and is non-empty
    if [[ -s "$logfile" ]]; then
        echo "" >> "$logfile"
        echo "=== RESTART $(date +%Y-%m-%dT%H:%M:%S) ===" >> "$logfile"
        echo "" >> "$logfile"
    fi

    # Redirect all subsequent stdout+stderr through tee (append mode)
    exec > >(tee -a "$logfile") 2>&1

    echo "[Recording to: $logfile]"
}

_setup_recording
