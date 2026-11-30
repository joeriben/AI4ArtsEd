#!/usr/bin/env bash
# AI4ArtsEd — the stores of an installation onto an installation medium, and from it into another installation.
#
#   ./transfer_models.sh list                              the stores and where they lie in this installation
#   ./transfer_models.sh fill    MEDIUM_DIR [--dry-run] [--public-repo DIR]   every store and the public repository onto the medium
#   ./transfer_models.sh restore MEDIUM_DIR [--dry-run]    copy the medium's stores into this installation
#   ./transfer_models.sh iso     MEDIUM_DIR [--dry-run]    put the Ubuntu Server ISO of Phase 1.1 onto the medium
#   ./transfer_models.sh boot    MEDIUM_DIR [--dry-run]    let the medium start the installer from that ISO (root)
#
# A store is a folder below the installation folder (the folder this script
# lies in) that .gitignore keeps out of the repository and that holds weights,
# downloaded data or a tool checkout. STORES below is the one table of them,
# and both directions read it. The medium mirrors the installation: a store
# lies at the same path below MEDIUM_DIR as below the installation folder.
# Where _paths.sh (HF_HOME, PIPER_HOME, U2NET_HOME) or AI_TOOLS_BASE puts a
# store elsewhere, it is copied from there and into there.
#
# The tool checkouts travel whole, with their .git: ComfyUI with its custom
# nodes and its model folders, heartlib with the HeartMuLa checkpoints. The
# weights arrive with the code version they were installed for. STORES.tsv
# records the commit of each checkout. The restore refuses a checkout that
# already exists at another commit, and a folder in its place that is no
# checkout; a checkout that already exists at the same commit keeps its own
# .git and receives everything else.
#
# Symbolic links are copied as links. The fill refuses a link that is absolute
# or leads out of the installation folder, because on another server it would
# point at nothing.
#
# The fill also writes the public repository (PUBLIC_URL) as one file,
# repository.bundle: its main and its tags. It is taken from this installation
# where its origin is the public repository, else from the clone of it that
# --public-repo names; the fill refuses any other repository, because an
# installation cloned from it has no commit in common with the public one and
# cannot update. The new server clones the bundle in Phase 2 and points origin
# back at PUBLIC_URL. Uncommitted changes are not in it.
#
# iso downloads the newest Ubuntu Server ISO of UBUNTU_RELEASE into ubuntu/,
# checks the signature of SHA256SUMS against Ubuntu's CD image signing key and
# the ISO against SHA256SUMS. README.md says how to write it to a USB stick.
#
# boot makes a USB stick unnecessary. It writes Ubuntu's signed boot loader
# from that ISO (shim, GRUB, MokManager) into EFI/BOOT on the EFI system
# partition of the medium's disk, and into boot/grub there a grub.cfg that
# loops back the ISO from the medium's partition and starts the installer from
# it; Secure Boot can stay on. The disk needs a GPT partition table, one EFI
# system partition (FAT) and the ISO on an ext4 partition. boot refuses the disk
# of the running system and an EFI partition that starts something else. It
# runs as root, because it mounts the EFI partition; ubuntu/efi-grub.cfg on the
# medium is a copy of the grub.cfg it wrote there.
#
# Not on the medium: *.key files, devserver/user_settings.json, the Hugging
# Face token, the venvs, the compiled kernels (cache/torch, cache/triton),
# run/, the logs and llama.cpp, and of devserver/exports and exports
# everything but the operator's knowledge library (store_only). A venv holds
# the absolute paths of the machine it was built on (interpreter, script
# headers, editable installs) and extensions compiled there; Phase 3 builds it
# on the new server. The medium needs a filesystem that holds symbolic links
# (ext4, xfs, btrfs).
#
# The operator's knowledge library (UBUNTU_SERVER_FRESH_INSTALL.md, Phase 8.6)
# travels with every fill: the condensations of the uploaded documents, the
# areas, the glossary corrections and the duplicate index of the uploads from
# devserver/exports and exports, the originals of the documents with
# resources/. The fill mirrors the condensations and the originals of the
# uploads, so a document deleted in the installation leaves the medium too.
# The restore takes the library as a whole, and only into an installation that
# holds no document of its own. Before it copies it says which; where it
# leaves the library out, it says so again at the end.
#
# Procedure: docs/installation/UBUNTU_SERVER_FRESH_INSTALL.md, Phase 4, Path C.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "$SCRIPT_DIR/_paths.sh"
BASE="$AI4ARTSED_BASE"

# Paths below the installation folder, and on the medium
STORES=(
    "llama-server-models"         # the safety classifier's GGUF files alone (store_only)
    "dlbackend/ComfyUI"           # ComfyUI checkout: custom nodes, checkpoints, encoders, VAEs, LoRAs, media stations
    "heartlib"                    # heartlib checkout, HeartMuLa checkpoints in ckpt/
    "gpu_service/weights"         # MMAudio (ComfyUI's mmaudio folder links here)
    "gpu_service/ext_weights"     # MMAudio's external weights (likewise)
    "gpu_service/.checkpoints"    # ImageBind (ComfyUI's imagebind folder links here)
    "resources"                   # BBQ, UNESCO originals, config preview originals, password blocklist
    "huggingface/hub"             # Hugging Face hub cache
    "huggingface/datasets"        # Hugging Face datasets cache (WinoBias, loaded by services/winobias_corpus.py)
    "piper/models"                # Piper voices
    "cache/u2net"                 # rembg's background remover (Hunyuan3D)
    "cache/supertonic"            # Supertonic voices
    "devserver/exports"           # the operator's knowledge library alone (store_only)
    "exports"                     # the duplicate index of its uploads alone (store_only)
)

# store_local STORE: where the store lies in this installation
store_local() {
    case "$1" in
        llama-server-models) printf '%s' "${AI_TOOLS_BASE:-$BASE}/llama-server-models" ;;
        huggingface/hub)     printf '%s' "${HF_HUB_CACHE:-$HF_HOME/hub}" ;;
        huggingface/datasets) printf '%s' "${HF_DATASETS_CACHE:-$HF_HOME/datasets}" ;;
        piper/models)        printf '%s' "${PIPER_MODEL_DIR:-$PIPER_HOME/models}" ;;
        cache/u2net)         printf '%s' "$U2NET_HOME" ;;
        *)                   printf '%s' "$BASE/$1" ;;
    esac
}

store_medium() { printf '%s' "$MEDIUM_DIR/$1"; }

is_store() {
    local s
    for s in "${STORES[@]}"; do [[ "$s" == "$1" ]] && return 0; done
    return 1
}

# store_skips STORE: the folders of a store that stay off the medium, as paths
# below the store. A checkout's venv is built for the machine it lies on;
# ComfyUI's input, output, temp and user folders hold what was done with it.
store_skips() {
    case "$1" in
        dlbackend/ComfyUI) printf '%s\n' venv input output temp user ;;
        heartlib)          printf '%s\n' venv ;;
    esac
}

# store_only STORE: for a store of which only some paths travel, those paths
# below the store; nothing else of it reaches the medium or comes back from
# it. devserver/exports holds the operator's knowledge library next to
# Resona's memory and journal, the canvas runs and test material; only the
# library travels: the condensations of the uploaded documents, the areas and
# the glossary corrections (UBUNTU_SERVER_FRESH_INSTALL.md, Phase 8.6).
# exports holds the duplicate index of the uploads next to the session
# exports, the temporary uploads and the upload audit log.
# llama-server-models can hold GGUF files of earlier versions next to the
# safety classifier; the GPU service starts only the classifier from it.
store_only() {
    case "$1" in
        llama-server-models) printf '%s\n' shieldstral-3b ;;
        devserver/exports) printf '%s\n' knowledge_library json/knowledge_areas.json \
                               json/knowledge_glossary_overrides.json ;;
        exports)           printf '%s\n' knowledge_uploads/doc_hash_index.json ;;
    esac
}

# knowledge_store STORE: whether the store belongs to the operator's knowledge
# library
knowledge_store() { [[ "$1" == devserver/exports || "$1" == exports ]]; }

# library_originals STORE: the folder of a store, as a path below it, that
# holds the originals of the uploaded documents. The fill mirrors it; the
# restore leaves it out where the installation keeps its own library.
library_originals() {
    case "$1" in
        resources) printf '%s\n' knowledge_originals/operator ;;
    esac
}

# library_documents DIR: how many documents the knowledge library in DIR
# (a devserver/exports folder) holds
library_documents() {
    [[ -d "$1/knowledge_library" ]] || { echo 0; return; }
    find "$1/knowledge_library" -maxdepth 1 -name '*.md' | wc -l
}

RSYNC_EXCLUDES=(
    --exclude='__pycache__/'
    --exclude='.locks/'           # lock files of the hub cache
    --exclude='*.lock'            # lock files of huggingface-cli --local-dir
    --exclude='*.incomplete'      # aborted hub downloads
    --exclude='*.key'
)

REPO_BUNDLE="repository.bundle"
PUBLIC_URL="https://github.com/joeriben/AI4ArtsEd.git"
PUBLIC_REPO=""                # the checkout the bundle is taken from (fill)

UBUNTU_RELEASE="26.04"        # the release of docs/installation/UBUNTU_SERVER_FRESH_INSTALL.md, Phase 1.1
UBUNTU_URL="https://releases.ubuntu.com/$UBUNTU_RELEASE"
UBUNTU_KEY="843938DF228D22F7B3742BC0D94AA3F0EFE21092"   # Ubuntu CD Image Automatic Signing Key (2012)
UBUNTU_KEYSERVER="hkps://keyserver.ubuntu.com"

RED=$'\033[0;31m'; GREEN=$'\033[0;32m'; YELLOW=$'\033[1;33m'; BLUE=$'\033[0;34m'; NC=$'\033[0m'
die()  { echo "${RED}error:${NC} $*" >&2; exit 1; }
warn() { echo "${YELLOW}warning:${NC} $*" >&2; }
info() { echo "${BLUE}==>${NC} $*"; }

usage() {
    sed -n '2,8p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'
    exit "${1:-1}"
}

existing_ancestor() {
    local p="$1"
    while [[ ! -e "$p" ]]; do p="$(dirname "$p")"; done
    printf '%s' "$p"
}

human() { numfmt --to=iec --suffix=B "$1"; }

# checkout_commit DIR: the commit a checkout is at, or - for a folder that is
# no checkout of its own
checkout_commit() {
    if [[ -e "$1/.git" ]]; then git -C "$1" rev-parse HEAD
    else printf '%s' '-'; fi
}

# run_rsync STORE SRC DST [EXCLUDE...]: rsync with the shared options, the
# store's skips and the given further excludes (paths below the store); exit
# code 24 (files vanished on the source while it ran) is a warning, every
# other non-zero code an error
run_rsync() {
    local store="$1" src="$2" dst="$3" rc=0 skip
    shift 3
    local -a skips only excludes=()
    local p q
    mapfile -t skips < <(store_skips "$store")
    for skip in "${skips[@]}" "$@"; do excludes+=(--exclude="/$skip"); done
    mapfile -t only < <(store_only "$store")
    if (( ${#only[@]} )); then
        for p in "${only[@]}"; do
            q="$p"
            while [[ "$q" == */* ]]; do q="${q%/*}"; excludes+=(--include="/$q/"); done
            excludes+=(--include="/$p" --include="/$p/***")
        done
        excludes+=(--exclude='*')
        # The fill mirrors these paths, so a document deleted in the
        # installation leaves the medium too; where the first of them is
        # missing in the installation, the medium keeps what it holds. The
        # restore keeps a folder that is a link in the installation a link.
        case "$DIRECTION" in
            fill)    [[ -e "$src/${only[0]}" ]] && excludes+=(--delete) ;;
            restore) excludes+=(--keep-dirlinks) ;;
        esac
    fi
    # The running progress line only on a terminal; written into a file it
    # is one carriage return per update, the totals are what a log needs.
    local progress=--info=stats2
    [[ -t 1 ]] && progress=--info=progress2
    rsync -a --mkpath --human-readable "$progress" \
        "${RSYNC_EXCLUDES[@]}" "${excludes[@]}" "${DRY[@]}" "${LOG[@]}" "$src/" "$dst/" || rc=$?
    case "$rc" in
        0)  ;;
        24) warn "files vanished on the source during the copy (rsync exit code 24)" ;;
        *)  die "rsync failed with exit code $rc" ;;
    esac
    # The originals of the uploaded documents are mirrored as well.
    if [[ "$DIRECTION" == fill ]]; then
        while IFS= read -r p; do
            [[ -n "$p" && -d "$src/$p" ]] || continue
            rc=0
            rsync -a --delete --mkpath "${RSYNC_EXCLUDES[@]}" "${DRY[@]}" "${LOG[@]}" \
                "$src/$p/" "$dst/$p/" || rc=$?
            case "$rc" in
                0|24) ;;
                *)    die "rsync failed with exit code $rc while mirroring $p" ;;
            esac
        done < <(library_originals "$store")
    fi
}

# store_bytes STORE DIR: the size of what is copied from DIR, the store's
# skips left out
store_bytes() {
    local store="$1" dir="$2" bytes skip p
    local -a only
    mapfile -t only < <(store_only "$store")
    if (( ${#only[@]} )); then
        bytes=0
        for p in "${only[@]}"; do
            [[ -e "$dir/$p" ]] && bytes=$(( bytes + $(du -sbD "$dir/$p" | cut -f1) ))
        done
        printf '%s' "$bytes"
        return
    fi
    bytes="$(du -sbD "$dir" | cut -f1)"
    while IFS= read -r skip; do
        [[ -n "$skip" && -e "$dir/$skip" ]] || continue
        bytes=$(( bytes - $(du -sb "$dir/$skip" | cut -f1) ))
    done < <(store_skips "$store")
    printf '%s' "$bytes"
}

# check_space: store SPACE_STORE[i] is copied from SPACE_SRC[i] to
# SPACE_DST[i]. Sums the sizes per destination filesystem and compares them
# with its free space. Every file counts as new, so a destination that already
# holds part of it passes with room to spare or fails although it would fit.
check_space() {
    local -A need=() avail=()
    local i src dst fs free bytes short=0
    info "Measuring the stores"
    for i in "${!SPACE_SRC[@]}"; do
        src="${SPACE_SRC[$i]}"; dst="${SPACE_DST[$i]}"
        bytes="$(store_bytes "${SPACE_STORE[$i]}" "$src")"
        read -r fs free < <(df -B1 --output=target,avail "$(existing_ancestor "$dst")" | tail -n1)
        need[$fs]=$(( ${need[$fs]:-0} + bytes ))
        avail[$fs]=$free
        printf '   %8s  %s\n' "$(human "$bytes")" "$src"
    done
    for fs in "${!need[@]}"; do
        printf '   needed on %s: %s, free: %s\n' "$fs" "$(human "${need[$fs]}")" "$(human "${avail[$fs]}")"
        (( need[$fs] <= avail[$fs] )) || short=1
    done
    if (( short )); then
        if (( ${#DRY[@]} )); then warn "not enough free space for a real run"
        else die "not enough free space"; fi
    fi
}

# --- list ---------------------------------------------------------------------

cmd_list() {
    local s p r c
    for s in "${STORES[@]}"; do
        p="$(store_local "$s")"
        if [[ -d "$p" ]]; then
            r="$(readlink -f "$p")"
            printf '%s%-26s%s %s' "$GREEN" "$s" "$NC" "$p"
            [[ "$r" != "$p" ]] && printf '  (resolves to %s)' "$r"
            c="$(checkout_commit "$p")"
            [[ "$c" != "-" ]] && printf '  (checkout at %s)' "${c:0:12}"
            [[ -n "$(store_only "$s")" ]] && printf '  (only %s)' "$(store_only "$s" | paste -sd' ')"
            printf '\n'
        else
            printf '%s%-26s%s %s  (not in this installation)\n' "$YELLOW" "$s" "$NC" "$p"
        fi
    done
}

# --- fill ---------------------------------------------------------------------

FILL_STORES=()

# foreign_links STORE: prints every link in the store (its skips left out)
# that is absolute or leads out of the installation folder. The target is
# resolved against the place the link has in the installation, not against
# the place a linked-in store lies on this machine.
foreign_links() {
    local store="$1" p
    local -a only
    mapfile -t only < <(store_only "$store")
    if (( ${#only[@]} )); then
        for p in "${only[@]}"; do
            [[ -d "$(store_local "$store")/$p" ]] || continue
            foreign_links_below "$store/$p" "$(store_local "$store")/$p"
        done
        return
    fi
    foreign_links_below "$store" "$(store_local "$store")" $(store_skips "$store")
}

# foreign_links_below LOGICAL LOCAL [SKIP...]: the walk of foreign_links over
# one folder; LOGICAL is its path below the installation folder
foreign_links_below() {
    python3 -I - "$@" <<'PY'
import os, sys
store, local, skips = sys.argv[1], sys.argv[2], set(sys.argv[3:])
for root, dirs, files in os.walk(local):
    if root == local:
        dirs[:] = [d for d in dirs if d not in skips]
    dirs[:] = [d for d in dirs if d not in ("__pycache__", ".locks")]
    here = os.path.normpath(os.path.join(store, os.path.relpath(root, local)))
    for name in dirs + files:
        path = os.path.join(root, name)
        if not os.path.islink(path):
            continue
        target = os.readlink(path)
        where = os.path.join(here, name)
        if os.path.isabs(target):
            print(f"{where} -> {target}  (absolute)")
            continue
        lands = os.path.normpath(os.path.join(here, target))
        if lands == ".." or lands.startswith("../"):
            print(f"{where} -> {target}  (leads out of the installation)")
PY
}

# only_links STORE: the paths of a store_only store, and the folders above
# them, that are links. rsync would carry such a link in place of what it
# points at, and a linked folder would leave its files off the medium.
only_links() {
    local store="$1" dir p q part
    local -a parts
    dir="$(store_local "$store")"
    while IFS= read -r p; do
        [[ -n "$p" ]] || continue
        q=""
        IFS=/ read -ra parts <<< "$p"
        for part in "${parts[@]}"; do
            q="${q:+$q/}$part"
            [[ -L "$dir/$q" ]] && printf '%s/%s -> %s\n' "$store" "$q" "$(readlink "$dir/$q")"
        done
    done < <(store_only "$store")
    return 0
}

# venv_versions VENV: the Python version of a venv and the CUDA version its
# torch was built for, each "unknown" where the venv or torch is missing
venv_versions() {
    "$1/bin/python" -I -c '
import platform
try:
    import torch
    cuda = torch.version.cuda or "none"
except Exception:
    cuda = "unknown"
print(platform.python_version(), cuda)' 2>/dev/null || echo "unknown unknown"
}

# check_public_repo: the checkout the bundle is taken from, the one
# --public-repo names or else this installation, has the public repository as
# origin and is on main
check_public_repo() {
    local origin branch
    PUBLIC_REPO="${PUBLIC_REPO:-$BASE}"
    git -C "$PUBLIC_REPO" rev-parse --git-dir >/dev/null 2>&1 || die "$PUBLIC_REPO is not a git checkout"
    origin="$(git -C "$PUBLIC_REPO" remote get-url origin 2>/dev/null || true)"
    [[ "${origin%.git}" == "${PUBLIC_URL%.git}" ]] \
        || die "the medium carries the public repository $PUBLIC_URL; the origin of $PUBLIC_REPO is ${origin:-not set}. Name a clone of the public repository with --public-repo DIR"
    branch="$(git -C "$PUBLIC_REPO" symbolic-ref -q --short HEAD || true)"
    [[ "$branch" == main ]] || die "$PUBLIC_REPO is on ${branch:-a detached HEAD}; the medium carries main"
}

write_stores_tsv() {   # $1: incomplete | complete
    local s src size=unknown venv comfy
    local -a dirs=()
    if [[ "$1" == complete ]]; then
        for s in "${FILL_STORES[@]}"; do dirs+=("$(store_medium "$s")"); done
        size="$(du -shc "${dirs[@]}" | tail -n1 | cut -f1)"
    fi
    read -r -a venv <<<"$(venv_versions "$BASE/venv")"
    read -r -a comfy <<<"$(venv_versions "$(store_local dlbackend/ComfyUI)/venv")"
    {
        printf '# AI4ArtsEd installation medium, written by transfer_models.sh fill\n'
        printf '# state: %s\n' "$1"
        printf '# date: %s\n' "$(date -Iseconds)"
        printf '# host: %s\n' "$(hostname)"
        printf '# commit: %s\n' "$(git -C "$PUBLIC_REPO" rev-parse HEAD 2>/dev/null || echo unknown)"
        printf '# origin: %s\n' "$PUBLIC_URL"
        printf '# python: %s (venv), %s (ComfyUI venv)\n' "${venv[0]}" "${comfy[0]}"
        printf '# cuda: %s (torch of venv), %s (torch of ComfyUI venv)\n' "${venv[1]}" "${comfy[1]}"
        printf '# size: %s\n' "$size"
        printf '# store\tpath on the filling machine\tresolved path on the filling machine\tcommit of the checkout\n'
        for s in "${FILL_STORES[@]}"; do
            src="$(store_local "$s")"
            printf '%s\t%s\t%s\t%s\n' "$s" "$src" "$(readlink -f "$src")" "$(checkout_commit "$src")"
        done
    } > "$MEDIUM_DIR/STORES.tsv"
}

# write_bundle: the public repository as one file on the medium, with HEAD
# (main) and the tags
write_bundle() {
    local dirty
    dirty="$(git -C "$PUBLIC_REPO" status --porcelain --untracked-files=no | wc -l)"
    (( dirty == 0 )) || warn "$dirty tracked files in $PUBLIC_REPO have uncommitted changes; the bundle holds the commits only"
    info "Repository: $REPO_BUNDLE ($PUBLIC_URL from $PUBLIC_REPO: main, tags)"
    (( ${#DRY[@]} )) && return
    git -C "$PUBLIC_REPO" bundle create -q "$MEDIUM_DIR/$REPO_BUNDLE.part" HEAD main --tags
    git -C "$PUBLIC_REPO" bundle verify -q "$MEDIUM_DIR/$REPO_BUNDLE.part" >/dev/null 2>&1 \
        || die "$MEDIUM_DIR/$REPO_BUNDLE.part does not verify"
    mv -f "$MEDIUM_DIR/$REPO_BUNDLE.part" "$MEDIUM_DIR/$REPO_BUNDLE"
}

# tsv_field NAME: a header field of the medium's STORES.tsv
tsv_field() { sed -n "s/^# $1: //p" "$MEDIUM_DIR/STORES.tsv" 2>/dev/null || true; }

# newest_iso: the newest Ubuntu Server ISO in the medium's ubuntu/ folder
newest_iso() {
    local f
    for f in "$MEDIUM_DIR"/ubuntu/ubuntu-*-live-server-amd64.iso; do
        [[ -f "$f" ]] || continue
        basename "$f"
    done | sort -V | tail -n1
}

# base_git ARGS: git in the installation folder; boot runs as root, and git
# refuses a checkout another user owns unless it is named safe
base_git() { git -c safe.directory="$BASE" -C "$BASE" "$@"; }

# write_readme: README.md on the medium, describing what is on it, in the
# order of the installation
write_readme() {
    local iso boot_iso commit origin heads mount="<mount point of this medium>/$(basename "$MEDIUM_DIR")"
    iso="$(newest_iso)"
    boot_iso="$(sed -n 's|^set iso_path=.*/||p' "$MEDIUM_DIR/ubuntu/efi-grub.cfg" 2>/dev/null || true)"
    commit="$(tsv_field commit)"
    origin="$(tsv_field origin)"
    {
        cat <<EOF
# AI4ArtsEd installation medium

Written by \`transfer_models.sh\`. The procedure is \`docs/installation/UBUNTU_SERVER_FRESH_INSTALL.md\`
in the repository below. Not on this medium: API key files, \`devserver/user_settings.json\`, the
Hugging Face token, the venvs and llama.cpp. Of \`devserver/exports\` and \`exports\` it carries
the knowledge library of the server it was filled on alone (Phase 8.6 of the procedure).
EOF
        if [[ -n "$boot_iso" ]]; then
            cat <<EOF

## Ubuntu installer from this medium (Phase 1.1)

The EFI partition of this disk holds the boot loader of \`ubuntu/$boot_iso\` (Ubuntu's signed
shim and GRUB) and a GRUB configuration that starts the installer from that ISO on this
disk; \`ubuntu/efi-grub.cfg\` is a copy of it. The server starts from this disk through the
boot menu of its firmware (on many mainboards F11, F12 or F8 during the start); Secure Boot
can stay on. The GRUB menu starts "Try or Install Ubuntu Server" after 30 seconds.

The installer lists this disk as a local disk to install to, and under "Use an entire disk"
it may have selected this disk in advance. Select the server's internal disk there:
installing to this disk erases the medium.
EOF
        fi
        if [[ -n "$iso" ]]; then
            cat <<EOF

## Ubuntu boot stick (Phase 1.1)

\`ubuntu/$iso\` is from $UBUNTU_URL. Its signature \`ubuntu/SHA256SUMS.gpg\` was
checked against Ubuntu's CD image signing key $UBUNTU_KEY, the ISO against
\`ubuntu/SHA256SUMS\`. Checking the copy on this medium again:

    cd ubuntu && sha256sum -c --ignore-missing SHA256SUMS

Writing the ISO erases the USB stick; it needs 4 GB or more.

- Linux: \`lsblk\` shows the stick's device (for instance \`/dev/sdc\`; not this medium), then

      sudo dd if=ubuntu/$iso of=/dev/sdX bs=4M conv=fsync status=progress

  With a desktop, GNOME Disks does the same: select the stick, menu "Restore Disk Image…".
- Windows and macOS: balenaEtcher (https://etcher.balena.io), on Windows also Rufus
  (https://rufus.ie): select the ISO, select the stick, start.

The server starts from the stick through the boot menu of its firmware (on many mainboards F11,
F12 or F8 during the start).
EOF
        fi
        if [[ -f "$MEDIUM_DIR/$REPO_BUNDLE" ]]; then
            heads="$(base_git bundle list-heads "$MEDIUM_DIR/$REPO_BUNDLE" \
                | sed -n 's|^\([0-9a-f]\{12\}\)[0-9a-f]* refs/heads/\(.*\)$|\2 at \1|p' | paste -sd ',' | sed 's/,/, /g')"
            cat <<EOF

## Repository (Phase 2)

\`$REPO_BUNDLE\` holds $heads, and the tags. Its origin is
$origin.

    git clone $mount/$REPO_BUNDLE atelier
    cd atelier
    git remote set-url origin $origin
    git checkout main

\`git pull\` then updates the checkout from origin.
EOF
        fi
        if [[ "$(tsv_field state)" == complete ]]; then
            cat <<EOF

## Stores (Phase 4, Path C)

Filled on $(tsv_field date | cut -c1-10) on $(tsv_field host), $(tsv_field size), with the repository at commit ${commit:0:12}.
The folders mirror an installation folder: every store lies here at the path it has below the
installation folder. \`STORES.tsv\` lists the stores, their paths on the machine that filled the
medium, the commit of the ComfyUI and heartlib checkouts, and the Python version of its two
venvs and the CUDA version their torch was built for.

In the installation folder, directly after Phase 2, before Phase 3:

    ./transfer_models.sh restore $mount
EOF
        fi
    } > "$MEDIUM_DIR/README.md"
}

cmd_fill() {
    local s src fstype real_medium bad
    DIRECTION=fill
    check_public_repo
    fstype="$(stat -f -c %T "$(existing_ancestor "$MEDIUM_DIR")")"
    case "$fstype" in
        ext2/ext3|xfs|btrfs|f2fs|zfs|tmpfs) ;;
        *) die "$MEDIUM_DIR is on a '$fstype' filesystem, which does not hold symbolic links; format the medium as ext4" ;;
    esac

    for s in "${STORES[@]}"; do
        src="$(store_local "$s")"
        if [[ -d "$src" ]]; then FILL_STORES+=("$s")
        else warn "store $s is not in this installation ($src) and stays off the medium"; fi
    done
    info "Knowledge library: $(library_documents "$(store_local devserver/exports)") documents go onto the medium"
    (( ${#FILL_STORES[@]} )) || die "no store found in this installation"

    real_medium="$(readlink -f "$(existing_ancestor "$MEDIUM_DIR")")"
    local -a roots=("$BASE")
    for s in "${FILL_STORES[@]}"; do roots+=("$(store_local "$s")"); done
    for src in "${roots[@]}"; do
        src="$(readlink -f "$src")"
        case "$real_medium/" in "$src/"*) die "the medium directory $MEDIUM_DIR lies inside $src" ;; esac
    done

    info "Checking the links in the stores"
    bad=""
    for s in "${FILL_STORES[@]}"; do bad+="$(foreign_links "$s")"$'\n'; done
    bad="$(printf '%s' "$bad" | sed '/^$/d')"
    if [[ -n "$bad" ]]; then
        printf '%s\n' "$bad" | sed 's/^/   /' >&2
        die "these links would point at nothing on another server; replace each with a relative link whose path stays inside the installation folder"
    fi
    bad="$(for s in "${FILL_STORES[@]}"; do only_links "$s"; done | sort -u)"
    if [[ -n "$bad" ]]; then
        printf '%s\n' "$bad" | sed 's/^/   /' >&2
        die "these paths of the knowledge library are links, and the medium would carry the link in place of what it points at; replace each with the folder or file it points at"
    fi

    SPACE_STORE=(); SPACE_SRC=(); SPACE_DST=()
    for s in "${FILL_STORES[@]}"; do
        SPACE_STORE+=("$s"); SPACE_SRC+=("$(store_local "$s")"); SPACE_DST+=("$MEDIUM_DIR")
    done
    check_space

    LOG=()
    if (( ! ${#DRY[@]} )); then
        mkdir -p "$MEDIUM_DIR"
        write_stores_tsv incomplete
        LOG=(--log-file="$MEDIUM_DIR/fill.log")
    fi

    local n=0
    for s in "${FILL_STORES[@]}"; do
        n=$((n + 1))
        info "[$n/${#FILL_STORES[@]}] $s"
        echo "   $(store_local "$s")/  ->  $(store_medium "$s")/"
        run_rsync "$s" "$(store_local "$s")" "$(store_medium "$s")"
    done

    write_bundle

    if (( ${#DRY[@]} )); then
        info "Dry run: nothing was written."
        return
    fi
    write_stores_tsv complete
    write_readme
    info "Medium filled: $MEDIUM_DIR"
    echo "   STORES.tsv and README.md describe it; the restore is Phase 4, Path C, of"
    echo "   docs/installation/UBUNTU_SERVER_FRESH_INSTALL.md."
}

# --- iso ----------------------------------------------------------------------

# iso_matches FILE SUM: whether FILE has the SHA-256 sum SUM
iso_matches() { [[ "$(sha256sum "$1" | cut -d' ' -f1)" == "$2" ]]; }

# The gpg home of cmd_iso, a temporary folder. gpg starts its own agent and
# dirmngr there; iso_cleanup stops them and removes the folder.
ISO_GNUPG=""
iso_cleanup() {
    [[ -n "$ISO_GNUPG" ]] || return 0
    gpgconf --homedir "$ISO_GNUPG" --kill all 2>/dev/null || true
    rm -rf -- "$ISO_GNUPG"
}

cmd_iso() {
    local dir="$MEDIUM_DIR/ubuntu" gnupg iso sum status t
    for t in curl gpg gpgconf sha256sum; do command -v "$t" >/dev/null || die "$t is not installed"; done
    info "Ubuntu Server $UBUNTU_RELEASE from $UBUNTU_URL"
    ISO_GNUPG="$(mktemp -d)"
    trap iso_cleanup EXIT
    gnupg="$ISO_GNUPG"
    curl -fsSL --retry 3 -o "$gnupg/SHA256SUMS" "$UBUNTU_URL/SHA256SUMS"
    curl -fsSL --retry 3 -o "$gnupg/SHA256SUMS.gpg" "$UBUNTU_URL/SHA256SUMS.gpg"
    gpg --homedir "$gnupg" --batch --quiet --keyserver "$UBUNTU_KEYSERVER" --recv-keys "$UBUNTU_KEY" 2>/dev/null \
        || die "Ubuntu's signing key $UBUNTU_KEY could not be fetched from $UBUNTU_KEYSERVER"
    # gpg exits non-zero when SHA256SUMS.gpg also carries a signature by a key
    # that was not fetched; what counts is the valid signature by UBUNTU_KEY
    status="$(gpg --homedir "$gnupg" --batch --status-fd 1 --verify "$gnupg/SHA256SUMS.gpg" "$gnupg/SHA256SUMS" 2>/dev/null || true)"
    grep -q "^\[GNUPG:\] VALIDSIG $UBUNTU_KEY " <<<"$status" \
        || die "the signature of SHA256SUMS does not verify against $UBUNTU_KEY"
    iso="$(sed -n 's/^[0-9a-f]\{64\} \*\(ubuntu-[0-9.]*-live-server-amd64\.iso\)$/\1/p' "$gnupg/SHA256SUMS" | sort -V | tail -n1)"
    [[ -n "$iso" ]] || die "SHA256SUMS lists no live-server ISO"
    sum="$(awk -v f="*$iso" '$2 == f {print $1}' "$gnupg/SHA256SUMS")"
    echo "   $iso  ->  $dir/"
    if (( ${#DRY[@]} )); then
        info "Dry run: nothing was written."
        return
    fi

    mkdir -p "$dir"
    if [[ -f "$dir/$iso" ]] && iso_matches "$dir/$iso" "$sum"; then
        info "$iso is on the medium and matches SHA256SUMS"
    else
        if [[ ! -f "$dir/$iso.part" ]] || ! iso_matches "$dir/$iso.part" "$sum"; then
            curl -fL -C - --retry 3 -o "$dir/$iso.part" "$UBUNTU_URL/$iso"
            iso_matches "$dir/$iso.part" "$sum" \
                || die "$dir/$iso.part does not match SHA256SUMS; delete it and run iso again"
        fi
        mv -f "$dir/$iso.part" "$dir/$iso"
    fi
    cp "$gnupg/SHA256SUMS" "$gnupg/SHA256SUMS.gpg" "$dir/"
    write_readme
    info "Ubuntu Server ISO on the medium: $dir/$iso"
    echo "   README.md says how to write it to a USB stick."
}

# --- boot ---------------------------------------------------------------------

ESP_TYPE="c12a7328-f81f-11d2-ba4b-00a0c93ec93b"   # GPT partition type of an EFI system partition
BOOT_MARK="# Written by transfer_models.sh boot."
BOOT_FILES=(bootx64.efi grubx64.efi mmx64.efi)     # shim, GRUB and MokManager in the ISO's EFI/boot

# boot_grub_cfg UUID ISO_PATH: the grub.cfg in boot/grub on the EFI partition.
# Ubuntu's signed GRUB finds no /.disk/info there, takes boot/grub on the
# partition it started from as its prefix and reads the grub.cfg in it. A
# grub.cfg next to GRUB in EFI/BOOT it reaches only through $cmdpath, which
# stayed empty in a Secure Boot test with OVMF and the medium as USB disk.
# This one loops back the ISO from the partition with UUID and reads the ISO's
# loopback.cfg, which passes iso_path on to the installer.
boot_grub_cfg() {
    cat <<EOF
$BOOT_MARK
# It starts the Ubuntu Server installer from the ISO on the partition with UUID $1.
search --no-floppy --fs-uuid --set=medium $1
set iso_path=$2
export iso_path
set timeout=30
loopback loop (\$medium)\$iso_path
set root=(loop)
source /boot/grub/loopback.cfg
menuentry 'Boot from next volume' {
    exit 1
}
menuentry 'UEFI Firmware Settings' {
    fwsetup
}
EOF
}

# system_disks: the disks that hold /, /boot and /boot/efi of the running system
system_disks() {
    local m src
    for m in / /boot /boot/efi; do
        src="$(findmnt -n -v -o SOURCE "$m" 2>/dev/null)" || continue
        [[ "$src" == /dev/* ]] || continue
        lsblk -lnspo NAME,TYPE "$src" | awk '$2 == "disk" {print $1}'
    done | sort -u
}

# The mount points of cmd_boot: the ISO, and the EFI partition where cmd_boot
# mounted it itself. boot_cleanup unmounts them and removes the empty folders.
BOOT_ISO_MNT=""; BOOT_ESP_MNT=""; BOOT_ESP_OURS=0
boot_cleanup() {
    if [[ -n "$BOOT_ISO_MNT" ]]; then
        umount "$BOOT_ISO_MNT" 2>/dev/null || true
        rmdir "$BOOT_ISO_MNT" 2>/dev/null || true
    fi
    if (( BOOT_ESP_OURS )); then
        umount "$BOOT_ESP_MNT" 2>/dev/null || true
        rmdir "$BOOT_ESP_MNT" 2>/dev/null || true
    fi
}

cmd_boot() {
    local iso iso_file dev fstype target fsroot rel iso_path disk uuid esp esp_dir cfg_dir sum need free have f t
    local -a esps
    for t in findmnt lsblk mount umount sha256sum cmp; do command -v "$t" >/dev/null || die "$t is not installed"; done
    iso="$(newest_iso)"
    [[ -n "$iso" ]] || die "no Ubuntu Server ISO in $MEDIUM_DIR/ubuntu; run iso first"
    iso_file="$MEDIUM_DIR/ubuntu/$iso"

    # The partition the ISO lies on, and the ISO's path on it
    dev="$(findmnt -n -v -o SOURCE -T "$iso_file")"
    fstype="$(findmnt -n -o FSTYPE -T "$iso_file")"
    target="$(findmnt -n -o TARGET -T "$iso_file")"
    fsroot="$(findmnt -n -o FSROOT -T "$iso_file")"
    case "$fstype" in
        ext2|ext3|ext4) ;;
        *) die "$iso lies on $fstype; boot needs it on ext4" ;;
    esac
    [[ "$(lsblk -dno TYPE "$dev" 2>/dev/null)" == part ]] \
        || die "$dev is no partition of a disk; boot needs the ISO on a partition of the medium's disk"
    disk="/dev/$(lsblk -dno PKNAME "$dev")"
    [[ "$(lsblk -dno PTTYPE "$disk")" == gpt ]] || die "$disk has no GPT partition table"
    uuid="$(lsblk -dno UUID "$dev")"
    [[ -n "$uuid" ]] || die "$dev has no filesystem UUID"
    rel="${iso_file#"$target"}"
    [[ "$rel" == /* ]] || rel="/$rel"
    iso_path="${fsroot%/}$rel"
    [[ "$iso_path" =~ ^[A-Za-z0-9._/+-]+$ ]] \
        || die "the ISO's path on $dev, $iso_path, holds characters GRUB and the kernel command line do not take"
    if system_disks | grep -qxF "$disk"; then
        die "$disk holds / or /boot of this system; boot writes to the disk of a medium only"
    fi

    # The EFI system partition next to it
    mapfile -t esps < <(lsblk -lnpo NAME,PARTTYPE "$disk" | awk -v t="$ESP_TYPE" '$2 == t {print $1}')
    (( ${#esps[@]} == 1 )) \
        || die "$disk has ${#esps[@]} EFI system partitions; boot needs exactly one (FAT, GPT type EFI System)"
    esp="${esps[0]}"
    [[ "$(lsblk -dno FSTYPE "$esp")" == vfat ]] || die "$esp, the EFI system partition, holds no FAT filesystem"

    info "Ubuntu Server installer from the medium"
    echo "   ISO:            $iso_file"
    echo "   on:             $dev (UUID $uuid) as $iso_path"
    echo "   EFI partition:  $esp, EFI/BOOT: shim (as BOOTX64.EFI), GRUB, MokManager from the ISO; boot/grub/grub.cfg:"
    boot_grub_cfg "$uuid" "$iso_path" | sed 's/^/      /'
    if (( ${#DRY[@]} )); then
        info "Dry run: nothing was written."
        return
    fi
    (( EUID == 0 )) || die "boot mounts the EFI partition; run it as root (sudo)"

    sum="$(awk -v f="*$iso" '$2 == f {print $1}' "$MEDIUM_DIR/ubuntu/SHA256SUMS" 2>/dev/null || true)"
    [[ -n "$sum" ]] || die "ubuntu/SHA256SUMS on the medium does not list $iso; run iso again"
    info "Checking $iso against SHA256SUMS"
    iso_matches "$iso_file" "$sum" || die "$iso_file does not match SHA256SUMS; run iso again"

    trap boot_cleanup EXIT
    BOOT_ISO_MNT="$(mktemp -d)"
    mount -o loop,ro "$iso_file" "$BOOT_ISO_MNT"
    for f in "${BOOT_FILES[@]}"; do
        [[ -f "$BOOT_ISO_MNT/EFI/boot/$f" ]] || die "$iso holds no EFI/boot/$f"
    done

    BOOT_ESP_MNT="$(findmnt -n -o TARGET -S "$esp" | head -n1)"
    if [[ -z "$BOOT_ESP_MNT" ]]; then
        BOOT_ESP_MNT="$(mktemp -d)"; BOOT_ESP_OURS=1
        mount -t vfat "$esp" "$BOOT_ESP_MNT"
    fi
    # FAT ignores the case of names: EFI/BOOT also finds EFI/boot
    esp_dir="$BOOT_ESP_MNT/EFI/BOOT"
    cfg_dir="$BOOT_ESP_MNT/boot/grub"
    if [[ -d "$esp_dir" ]]; then
        while IFS= read -r f; do
            case " ${BOOT_FILES[*]} " in
                *" ${f,,} "*) ;;
                *) die "EFI/BOOT on $esp holds $f, which boot does not write; this disk starts something else" ;;
            esac
        done < <(find "$esp_dir" -mindepth 1 -maxdepth 1 -printf '%f\n')
    fi
    if [[ -d "$cfg_dir" ]]; then
        while IFS= read -r f; do
            [[ "${f,,}" == grub.cfg ]] \
                || die "boot/grub on $esp holds $f, which boot does not write; this disk starts something else"
        done < <(find "$cfg_dir" -mindepth 1 -maxdepth 1 -printf '%f\n')
    fi
    if [[ -e "$esp_dir/bootx64.efi" || -e "$cfg_dir/grub.cfg" ]] \
        && [[ "$(head -n1 "$cfg_dir/grub.cfg" 2>/dev/null)" != "$BOOT_MARK" ]]; then
        die "the EFI partition $esp holds a boot loader boot did not write; this disk starts something else"
    fi
    need="$(du -cb "${BOOT_FILES[@]/#/$BOOT_ISO_MNT/EFI/boot/}" | tail -n1 | cut -f1)"
    free="$(df -B1 --output=avail "$BOOT_ESP_MNT" | tail -n1)"
    have=0
    [[ -d "$esp_dir" ]] && have="$(du -sb "$esp_dir" | cut -f1)"
    (( need + 65536 <= free + have )) \
        || die "$esp has $(human "$free") free; the boot loader needs $(human "$need")"

    info "Writing EFI/BOOT and boot/grub on $esp"
    mkdir -p "$esp_dir" "$cfg_dir"
    cp "$BOOT_ISO_MNT/EFI/boot/bootx64.efi" "$esp_dir/BOOTX64.EFI"
    cp "$BOOT_ISO_MNT/EFI/boot/grubx64.efi" "$BOOT_ISO_MNT/EFI/boot/mmx64.efi" "$esp_dir/"
    boot_grub_cfg "$uuid" "$iso_path" > "$cfg_dir/grub.cfg"
    sync
    # Read back from the partition, not from the page cache, where the
    # partition can be mounted afresh
    if (( BOOT_ESP_OURS )); then
        umount "$BOOT_ESP_MNT"
        mount -t vfat -o ro "$esp" "$BOOT_ESP_MNT"
    fi
    for f in "${BOOT_FILES[@]}"; do
        cmp -s "$BOOT_ISO_MNT/EFI/boot/$f" "$esp_dir/$f" || die "EFI/BOOT/$f on $esp differs from the ISO's after writing"
    done
    cmp -s <(boot_grub_cfg "$uuid" "$iso_path") "$cfg_dir/grub.cfg" || die "boot/grub/grub.cfg on $esp differs after writing"
    ls -l "$esp_dir" "$cfg_dir" | sed 's/^/   /'

    boot_grub_cfg "$uuid" "$iso_path" > "$MEDIUM_DIR/ubuntu/efi-grub.cfg"
    write_readme
    chown --reference="$MEDIUM_DIR" "$MEDIUM_DIR/ubuntu/efi-grub.cfg" "$MEDIUM_DIR/README.md"
    info "The medium starts the Ubuntu Server installer from $iso"
    echo "   README.md on the medium says how; ubuntu/efi-grub.cfg is a copy of boot/grub/grub.cfg there."
}

# --- restore ------------------------------------------------------------------

R_STORES=(); R_COMMITS=(); R_IN_PLACE=()

cmd_restore() {
    local tsv="$MEDIUM_DIR/STORES.tsv" s logical real commit here medium_commit dangling i
    local library_on_medium=0 library_left=0 here_docs medium_docs library_note
    local -a extra
    DIRECTION=restore
    (( EUID != 0 )) || die "run the restore as the user who runs the platform, not as root"
    [[ -f "$tsv" ]] || die "$tsv not found; $MEDIUM_DIR is not a medium filled by transfer_models.sh fill"
    grep -qx '# state: complete' "$tsv" || die "the fill of this medium did not finish ($tsv); fill it again"
    git -C "$BASE" rev-parse --git-dir >/dev/null 2>&1 || die "$BASE is not a git checkout"

    medium_commit="$(sed -n 's/^# commit: //p' "$tsv")"

    # The operator's knowledge library comes over as a whole, and only into an
    # installation that holds no document of its own: the medium's areas and
    # duplicate index belong to the medium's documents.
    here_docs="$(library_documents "$(store_local devserver/exports)")"

    while IFS=$'\t' read -r s logical real commit; do
        [[ -z "$s" || "$s" == \#* ]] && continue
        is_store "$s" || die "store '$s' on the medium is not a store of this checkout; the medium was filled at platform commit ${medium_commit:0:12}, restore from a checkout that contains it"
        [[ -d "$(store_medium "$s")" ]] || die "store $s is listed in STORES.tsv but missing on the medium"
        if knowledge_store "$s"; then
            library_on_medium=1
            if (( here_docs > 0 )); then library_left=1; continue; fi
        fi
        R_STORES+=("$s"); R_COMMITS+=("${commit:--}"); R_IN_PLACE+=(0)
    done < "$tsv"
    (( ${#R_STORES[@]} )) || die "STORES.tsv lists no store"

    medium_docs="$(library_documents "$(store_medium devserver/exports)")"
    if (( ! library_on_medium )); then
        library_note="the medium carries none; Phase 4, Path B, steps 7 and 8, copy it from the old server"
        warn "Knowledge library: $library_note"
    elif (( library_left )); then
        library_note="this installation holds $here_docs documents of its own; its library stays as it is, and the $medium_docs documents on the medium are not copied"
        warn "Knowledge library: $library_note"
    else
        info "Knowledge library: $medium_docs documents come from the medium"
    fi

    here="$(git -C "$BASE" rev-parse HEAD)"
    if [[ "$here" != "$medium_commit"* ]]; then
        warn "the medium was filled at platform commit $medium_commit, this installation is at ${here:0:12}"
    fi

    # A checkout that already exists has to be the one the weights came with,
    # and it keeps its own .git.
    for i in "${!R_STORES[@]}"; do
        commit="${R_COMMITS[$i]}"
        [[ "$commit" == "-" ]] && continue
        s="${R_STORES[$i]}"; real="$(store_local "$s")"
        [[ -e "$real" ]] || continue
        if [[ -e "$real/.git" ]]; then
            here="$(git -C "$real" rev-parse HEAD)"
            [[ "$here" == "$commit" ]] \
                || die "$real is a checkout at ${here:0:12}; the medium carries $s at ${commit:0:12}"
            R_IN_PLACE[$i]=1
        elif [[ -n "$(ls -A "$real")" ]]; then
            die "$real exists and is not a checkout; the medium carries $s as one"
        fi
    done

    SPACE_STORE=(); SPACE_SRC=(); SPACE_DST=()
    for s in "${R_STORES[@]}"; do
        SPACE_STORE+=("$s"); SPACE_SRC+=("$(store_medium "$s")"); SPACE_DST+=("$(store_local "$s")")
    done
    check_space

    LOG=()
    if (( ! ${#DRY[@]} )); then
        mkdir -p "$BASE/logs"
        LOG=(--log-file="$BASE/logs/transfer_models_restore.log")
    fi

    for i in "${!R_STORES[@]}"; do
        s="${R_STORES[$i]}"
        info "[$((i + 1))/${#R_STORES[@]}] $s"
        echo "   $(store_medium "$s")/  ->  $(store_local "$s")/"
        extra=()
        (( library_left )) && mapfile -t extra < <(library_originals "$s")
        if (( R_IN_PLACE[i] )); then
            run_rsync "$s" "$(store_medium "$s")" "$(store_local "$s")" .git "${extra[@]}"
        else
            run_rsync "$s" "$(store_medium "$s")" "$(store_local "$s")" "${extra[@]}"
        fi
    done

    if (( ${#DRY[@]} )); then
        info "Dry run: nothing was written."
        return
    fi

    dangling="$(for s in "${R_STORES[@]}"; do find "$(store_local "$s")/" -xtype l; done)"
    if [[ -n "$dangling" ]]; then
        warn "links that point at nothing:"
        printf '%s\n' "$dangling" | sed 's/^/   /'
    fi

    info "Restored from $MEDIUM_DIR"
    echo "   Next: Phase 3 of docs/installation/UBUNTU_SERVER_FRESH_INSTALL.md; step 4.0 is skipped."
    echo "   Not on the medium: devserver/user_settings.json and devserver/*.key (Phase 7)."
    if (( ! library_on_medium || library_left )); then
        warn "Knowledge library: $library_note"
    fi
}

# --- main ---------------------------------------------------------------------

CMD="${1:-}"
[[ $# -gt 0 ]] && shift
DRY=(); LOG=(); MEDIUM_DIR=""; DIRECTION=""
while (( $# )); do
    case "$1" in
        --dry-run)  DRY=(--dry-run) ;;
        --public-repo)
                    [[ "$CMD" == fill && -n "${2:-}" ]] || die "--public-repo DIR belongs to fill"
                    PUBLIC_REPO="$(realpath -m "$2")"; shift ;;
        -h|--help)  usage 0 ;;
        -*)         die "unknown option: $1" ;;
        *)          [[ -z "$MEDIUM_DIR" ]] || die "name one medium directory"
                    MEDIUM_DIR="$1" ;;
    esac
    shift
done

case "$CMD" in
    list)
        cmd_list ;;
    fill|restore)
        [[ -n "$MEDIUM_DIR" ]] || usage
        command -v rsync >/dev/null || die "rsync is not installed"
        MEDIUM_DIR="$(realpath -m "$MEDIUM_DIR")"
        "cmd_$CMD" ;;
    iso)
        [[ -n "$MEDIUM_DIR" ]] || usage
        MEDIUM_DIR="$(realpath -m "$MEDIUM_DIR")"
        cmd_iso ;;
    boot)
        [[ -n "$MEDIUM_DIR" ]] || usage
        MEDIUM_DIR="$(realpath -m "$MEDIUM_DIR")"
        cmd_boot ;;
    -h|--help)
        usage 0 ;;
    *)
        usage ;;
esac
