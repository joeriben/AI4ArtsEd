#!/bin/bash
# AI4ArtsEd DevServer - list of breached passwords (password rules)
#
# Every new password is compared, as a whole, with a list of passwords known
# from breaches (NIST SP 800-63B-4, 3.1.1.2; devserver/my_app/lab/password_policy.py).
# Without the list no password can be set: the set-password page and the
# change in "My area" answer that the list is missing, and the log names the
# file and this script.
#
# The list is two files of the collection "SecLists" (Daniel Miessler et al.,
# MIT licence, https://github.com/danielmiessler/SecLists), read at a fixed
# commit and checked against the blob hashes git keeps for them:
#   - 100k-most-used-passwords-NCSC.txt: the 100,000 passwords found most often
#     in the breaches of the service "Have I Been Pwned", published by the UK
#     National Cyber Security Centre in 2019 (835,538 bytes);
#   - Pwdb_top-1000000.txt: the 1,000,000 passwords found most often in a
#     compilation of about one billion breached credentials, from the project
#     "pwdb-public" (8,755,171 bytes).
# About 9.6 MB are downloaded. The rules read only the entries of 15
# characters or more.
#
# The list is downloadable material and does not belong in the repository. It
# is written to $AI4ARTSED_PASSWORD_BLOCKLIST, by default
# resources/password_blocklist.txt in the installation folder, which
# .gitignore keeps out of the repository; a target inside the working tree
# that .gitignore does not cover is refused. Run it as the user the backend
# runs as; the backend reads the file again when it changes, without a restart.
#
# Idempotent: re-running is a no-op while the file holds the same commit.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PY="${SCRIPT_DIR}/venv/bin/python"
[ -x "${PY}" ] || PY="python3"

COMMIT="1a7bb9127eca9e6ff2fc0301c597fe6e16a0cb56"
BASE="https://raw.githubusercontent.com/danielmiessler/SecLists/${COMMIT}/Passwords/Common-Credentials"
# name, size in bytes, git blob SHA-1 at COMMIT
FILES=(
    "100k-most-used-passwords-NCSC.txt 835538 38eb37702244f55fda75cab281eb2145cd7685b6"
    "Pwdb_top-1000000.txt 8755171 99665aeb16c221dfb9a258e39dd58fa37116cfdd"
)

TARGET="${AI4ARTSED_PASSWORD_BLOCKLIST:-${SCRIPT_DIR}/resources/password_blocklist.txt}"
TARGET="${TARGET/#\~/${HOME}}"
TARGET_DIR="$(dirname "${TARGET}")"
SOURCE_NOTE="${TARGET}.source"

# Checked before anything is made: the directory may not exist yet.
RESOLVED_DIR="$("${PY}" -I -c 'import os, sys; print(os.path.realpath(sys.argv[1]))' "${TARGET_DIR}")"
REPO_DIR="$(cd "${SCRIPT_DIR}" && pwd -P)"
case "${RESOLVED_DIR}/" in
    "${REPO_DIR}/"*)
        if git -C "${REPO_DIR}" rev-parse --is-inside-work-tree >/dev/null 2>&1 \
                && ! git -C "${REPO_DIR}" check-ignore -q "${RESOLVED_DIR}/$(basename "${TARGET}")"; then
            echo "Refused: ${TARGET} lies inside the working tree ${REPO_DIR} and is not ignored there." >&2
            echo "The list is downloaded material; leave AI4ARTSED_PASSWORD_BLOCKLIST unset, or point it at a path .gitignore covers or outside the repository." >&2
            exit 1
        fi
        ;;
esac
mkdir -p "${TARGET_DIR}"

if [ -s "${TARGET}" ] && [ -f "${SOURCE_NOTE}" ] && grep -qx "commit ${COMMIT}" "${SOURCE_NOTE}"; then
    echo "The list at ${TARGET} is already the one of SecLists ${COMMIT:0:12}."
    exit 0
fi

WORK="$(mktemp -d)"
trap 'rm -rf "${WORK}"' EXIT

for entry in "${FILES[@]}"; do
    read -r name size blob <<<"${entry}"
    echo "Fetching ${name} (${size} bytes) from SecLists ${COMMIT:0:12}"
    mkdir -p "${WORK}/download"
    curl --fail --location --silent --show-error --proto '=https' --tlsv1.2 \
        --output "${WORK}/download/${name}" "${BASE}/${name}"
    got_size="$(wc -c <"${WORK}/download/${name}" | tr -d ' ')"
    got_blob="$( { printf 'blob %s\0' "${got_size}"; cat "${WORK}/download/${name}"; } | sha1sum | cut -d' ' -f1)"
    if [ "${got_size}" != "${size}" ] || [ "${got_blob}" != "${blob}" ]; then
        echo "Refused: ${name} is ${got_size} bytes with blob ${got_blob}; expected ${size} bytes with blob ${blob}." >&2
        exit 1
    fi
done

"${PY}" -I - "${WORK}/download" "${TARGET}" <<'PYEOF'
import os
import sys
import tempfile
import unicodedata
from pathlib import Path

source, target = Path(sys.argv[1]), Path(sys.argv[2])
seen = set()
lines = []
for path in sorted(source.iterdir()):
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        entry = line.strip("\r")
        if entry and entry not in seen:
            seen.add(entry)
            lines.append(entry)
fd, tmp = tempfile.mkstemp(dir=target.parent, prefix=".password_blocklist.")
with os.fdopen(fd, "w", encoding="utf-8") as out:
    out.write("\n".join(lines) + "\n")
os.chmod(tmp, 0o644)
os.replace(tmp, target)
long_enough = sum(1 for e in lines if len(unicodedata.normalize("NFC", e)) >= 15)
print(f"Written: {target}")
print(f"  {len(lines)} distinct entries, {long_enough} of them 15 characters or longer")
PYEOF

{
    echo "commit ${COMMIT}"
    for entry in "${FILES[@]}"; do
        read -r name size blob <<<"${entry}"
        echo "file ${name} ${size} ${blob}"
    done
} >"${SOURCE_NOTE}"

echo
echo "Done. The password rules read it through devserver/my_app/lab/password_policy.py."
