#!/usr/bin/env bash
#
# Write the public subset of this repository into another checkout as one commit.
#
#   scripts/public_export/export.sh <target-checkout> [<ref>]
#
# <target-checkout> is a git working tree (the public repository); <ref> is the
# commit to export, default HEAD. The target's tracked files are replaced by the
# public files of <ref> (scripts/public_export/exclude.txt decides which), the
# i18n work-order file is cut to its pending section, the public tree passes
# the surface checks and the installation and SSoT tests, and the result is
# committed in the target. Nothing is pushed.
set -euo pipefail

TARGET="${1:?usage: export.sh <target-checkout> [<ref>]}"
REF="${2:-HEAD}"
REPO="$(git rev-parse --show-toplevel)"
PY="$REPO/venv/bin/python"
[ -x "$PY" ] || PY="$(command -v python3)"

git -C "$TARGET" rev-parse --is-inside-work-tree >/dev/null
if [ -n "$(git -C "$TARGET" status --porcelain)" ]; then
    echo "export: the target checkout has uncommitted changes" >&2
    exit 1
fi

SHA="$(git -C "$REPO" rev-parse --short "$REF")"
TMP="$(mktemp -d "${TMPDIR:-/tmp}/public-export.XXXXXX")"
CHECK="$(mktemp -d "${TMPDIR:-/tmp}/public-export-check.XXXXXX")"
trap 'rm -rf "$TMP" "$CHECK"' EXIT

git -C "$REPO" archive --format=tar "$REF" | tar -x -C "$TMP"
"$PY" "$REPO/scripts/public_export/public_files.py" --prune "$TMP"
if [ -f "$TMP/public/ai4artsed-frontend/src/i18n/WORK_ORDERS.md" ]; then
    "$PY" "$REPO/scripts/public_export/public_files.py" --trim-work-orders \
        "$TMP/public/ai4artsed-frontend/src/i18n/WORK_ORDERS.md"
fi

# The checks that guard the public surface run on the exported tree itself:
# no person, no session, no path of one installation, and no password, key or
# token (the second also compares with this installation's key files).
(cd "$TMP" && "$PY" devserver/tests/test_public_surface_clean.py --tree "$TMP")
"$PY" "$REPO/devserver/tests/test_no_secrets_in_code.py" --tree "$TMP"

# The installation tests and the SSoT tests run on the public tree as well
# (#178 B23): test_install_paths.py failed there, and nothing reported it. They
# run on a copy, made a repository of its own because the SSoT tests ask git
# which files are tracked, so that nothing the run leaves behind reaches the
# target. A failure stops the export.
cp -a "$TMP"/. "$CHECK"/
(unset $(git rev-parse --local-env-vars)
 cd "$CHECK" && git -c init.defaultBranch=export init -q && git add -A \
    && cd devserver && PYTHONDONTWRITEBYTECODE=1 "$PY" -m pytest -q -p no:cacheprovider \
        tests/test_install_paths.py tests/test_install_scripts_are_current.py \
        tests/test_ssot_consolidation.py)

(cd "$TARGET" && git ls-files -z | xargs -0 rm -f \
    && find . -mindepth 1 -type d -empty -not -path './.git' -not -path './.git/*' -delete)
cp -a "$TMP"/. "$TARGET"/
(cd "$TARGET" && git add -A && git commit -q -m "Export of ${SHA}")
echo "export: committed the public files of ${SHA} in ${TARGET}"
