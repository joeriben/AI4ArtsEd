#!/usr/bin/env bash
#
# Write the public subset of this repository into another checkout as one commit.
#
#   scripts/public_export/export.sh <target-checkout> [<ref>]
#
# <target-checkout> is a git working tree (the public repository); <ref> is the
# commit to export, default HEAD. The target's tracked files are replaced by the
# public files of <ref> (scripts/public_export/exclude.txt decides which), the
# i18n work-order file is cut to its pending section, and the result is
# committed in the target. Nothing is pushed.
#
# Every check runs before the target is touched, and a failed check leaves the
# target as it was: the public tree passes the surface checks; a copy of it
# passes the installation, SSoT and element-structure tests, builds its
# frontend, and passes both browser tests against that build. The browser tests
# need /usr/bin/chromium-browser, node, npm and the Playwright package in this
# checkout's public/ai4artsed-frontend/node_modules; without any one of them the
# export does not start.
set -euo pipefail

TARGET="${1:?usage: export.sh <target-checkout> [<ref>]}"
REF="${2:-HEAD}"
REPO="$(git rev-parse --show-toplevel)"
PY="$REPO/venv/bin/python"
[ -x "$PY" ] || PY="$(command -v python3)"
MODULES="$REPO/public/ai4artsed-frontend/node_modules"

# Both browser tests skip where Chromium, node or Playwright is missing, and a
# skipped test reports no failure. The export therefore refuses to start.
missing() {
    echo "export: $1 is missing; the browser tests cannot run without it" >&2
    exit 1
}
[ -x /usr/bin/chromium-browser ] || missing "/usr/bin/chromium-browser"
command -v node >/dev/null || missing "node (on PATH)"
command -v npm >/dev/null || missing "npm (on PATH)"
[ -f "$MODULES/playwright/package.json" ] \
    || missing "Playwright in public/ai4artsed-frontend/node_modules (npm install there)"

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
# token (the second also compares with this installation's key files). The
# first imports public_files.py from the public tree, so it writes no bytecode:
# a __pycache__ written there would be copied into the target.
(cd "$TMP" && PYTHONDONTWRITEBYTECODE=1 "$PY" devserver/tests/test_public_surface_clean.py --tree "$TMP")
"$PY" "$REPO/devserver/tests/test_no_secrets_in_code.py" --tree "$TMP"

# The installation tests, the SSoT tests and the element-structure policy run
# on the public tree as well (#178 B23): test_install_paths.py failed there, and
# nothing reported it. They run on a copy, made a repository of its own because
# the SSoT tests ask git which files are tracked, so that nothing the run leaves
# behind reaches the target. A failure stops the export.
cp -a "$TMP"/. "$CHECK"/
(unset $(git rev-parse --local-env-vars)
 cd "$CHECK" && git -c init.defaultBranch=export init -q && git add -A \
    && cd devserver && PYTHONDONTWRITEBYTECODE=1 "$PY" -m pytest -q -p no:cacheprovider \
        tests/test_install_paths.py tests/test_install_scripts_are_current.py \
        tests/test_ssot_consolidation.py tests/test_element_structure_policy.py)

# The browser tests measure the built frontend, so the copy builds its own and
# both tests run against that build. The copy gets a node_modules directory of
# its own, with a link to each installed package, and no link to the directory
# itself: the type check (vue-tsc --build) keeps its build info in
# node_modules/.tmp and reports a project up to date when no source file is
# newer than that info, and git archive dates every file at its commit. With
# one shared directory the copy's check and the checkout's next check each
# reported "up to date" over a type error they never checked.
mkdir "$CHECK/public/ai4artsed-frontend/node_modules"
ln -s "$MODULES"/* "$MODULES/.bin" "$CHECK/public/ai4artsed-frontend/node_modules"/
(cd "$CHECK/public/ai4artsed-frontend" && npm run build)
(unset $(git rev-parse --local-env-vars)
 cd "$CHECK/devserver" && PYTHONDONTWRITEBYTECODE=1 "$PY" -m pytest -q -p no:cacheprovider \
     tests/test_browser_ui_layout_invariants.py tests/test_browser_seminar_resilience.py)

# Build products stay in the copy: no node_modules, dist or __pycache__ reaches
# the target.
LEAK="$(find "$TMP" \( -name node_modules -o -name __pycache__ \
    -o -path "$TMP/public/ai4artsed-frontend/dist" \) -print -quit)"
if [ -n "$LEAK" ]; then
    echo "export: the public tree holds a build product: ${LEAK#"$TMP"/}" >&2
    exit 1
fi

(cd "$TARGET" && git ls-files -z | xargs -0 rm -f \
    && find . -mindepth 1 -type d -empty -not -path './.git' -not -path './.git/*' -delete)
cp -a "$TMP"/. "$TARGET"/
(cd "$TARGET" && git add -A && git commit -q -m "Export of ${SHA}")
echo "export: committed the public files of ${SHA} in ${TARGET}"
