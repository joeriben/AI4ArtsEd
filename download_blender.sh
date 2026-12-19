#!/bin/bash
# AI4ArtsEd DevServer - Blender
#
# Fetches Blender 4.5.9 LTS from blender.org (378 MB, GPL) into blender/ of the
# installation folder, which .gitignore keeps out of the repository. The
# platform takes this one before one of the system (devserver/config.py,
# BLENDER_PATH). It draws the preview of every 3D object, prepares the objects
# of the flow's 3D window (download_scene3d_library.sh), renders its scene and
# writes it as a Blender file.
#
# Ubuntu's own package is no substitute: the one of 26.10 (5.0.1) is built
# without OpenImageDenoise, so the pictures of the 3D window stay grainy.
#
# Idempotent: does nothing where this version is there already.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VERSION="4.5.9"
SHA256="dcdc3eca6c9825bb35a8033b689c053f3cb5a9b0cd2a61b2eac2a49436b4ad3d"
URL="https://download.blender.org/release/Blender${VERSION%.*}/blender-${VERSION}-linux-x64.tar.xz"
TARGET="$SCRIPT_DIR/blender"

# What Blender says of itself, or nothing where it does not start.
says() { "$1" --background --version 2>/dev/null | head -1 || true; }

if [[ "$(says "$TARGET/blender")" == "Blender $VERSION"* ]]; then
    echo "Blender $VERSION is there: $TARGET"
    exit 0
fi

PART="$(mktemp -d "$SCRIPT_DIR/cache.blender.XXXXXX")"
trap 'rm -rf "$PART"' EXIT
curl -fL --retry 3 --connect-timeout 30 -o "$PART/blender.tar.xz" "$URL"
echo "$SHA256  $PART/blender.tar.xz" | sha256sum --check --quiet
mkdir "$PART/blender"
tar -xJf "$PART/blender.tar.xz" -C "$PART/blender" --strip-components=1 --no-same-owner

if [[ "$(says "$PART/blender/blender")" != "Blender $VERSION"* ]]; then
    echo "Blender does not start. Libraries the system lacks:" >&2
    ldd "$PART/blender/blender" | grep "not found" >&2 || true
    exit 1
fi
rm -rf "$TARGET"
mv "$PART/blender" "$TARGET"
echo "Blender $VERSION: $TARGET"
