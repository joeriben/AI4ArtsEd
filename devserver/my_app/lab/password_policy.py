"""
The rules a new password meets, on every way one is set: the link with which a
course leader sets theirs (routes/auth_routes.py, `set_password_with_link`),
the change in the course leader area (`change_password`), and
scripts/set_admin_account.py for the admin account and the settings password.

They are the rules of NIST SP 800-63B-4 (August 2025), section 3.1.1.2, for a
password that signs in on its own, the only kind of password this platform
has:

- at least MIN_LENGTH (15) characters, each Unicode code point one character,
  counted after NFC normalisation (`normalize`), the form in which the
  password is also hashed and verified (lab/auth_service.py); at most
  MAX_LENGTH, where the norm asks to permit at least 64;
- every character is accepted, the space included, and there is no rule on
  the kinds of characters a password has to mix;
- the whole password, never a part of it, is compared against a blocklist:
  the passwords of the downloaded list (BLOCKLIST, from breaches), the
  words of the context (the address, its local part, the user name, the
  display name, the names of the platform) with digits or signs appended, a
  password that repeats one character or one group of up to four, and the
  three passwords earlier versions built into the code
  (auth_service.PUBLISHED_PASSWORD_DIGESTS);
- a refusal names its reason (`Refusal.code`), and the page that asked puts
  it into words.

The list is downloadable material and does not belong in the repository
(download_password_blocklist.sh writes it to resources/ in the installation
folder, which .gitignore keeps out of the repository). Where it
cannot be read, no password is set: `refusal` raises BlocklistUnavailable,
and the routes answer 503 with the file named in the log. Nothing else
stops: a sign-in and the settings password are admitted as before, without
leading to a new password that could not be set (routes/auth_routes.py,
`_needs_new_password`), and the backend names the missing list at its start
(lab/__init__.py). Its entries shorter
than MIN_LENGTH are dropped when it is read, since no password of that length
is set anyway; they are compared case-insensitively.

Location: devserver/my_app/lab/password_policy.py
"""
from __future__ import annotations

import logging
import os
import threading
import unicodedata
from dataclasses import dataclass
from pathlib import Path
from typing import FrozenSet, Iterable, Optional, Tuple

from config import BASE_DIR

logger = logging.getLogger(__name__)

MIN_LENGTH = 15
MAX_LENGTH = 1024

BLOCKLIST_ENV = "AI4ARTSED_PASSWORD_BLOCKLIST"
INSTALL_COMMAND = "./download_password_blocklist.sh"

# The names under which the platform appears; a password made of one of them
# is a word of the context (NIST SP 800-63B-4, 3.1.1.2: "the name of the
# service").
PLATFORM_NAMES = ("ai4artsed", "atelier", "ucdcae ai lab", "ucdcae")

# A context word shorter than this is not compared: a password of 15
# characters that folds to a two-letter display name does not exist, and a
# short word would only match by accident after the digits are taken off.
_SHORTEST_CONTEXT_WORD = 4


class BlocklistUnavailable(RuntimeError):
    """The list of passwords from breaches cannot be read. Its message names
    the file and the reason."""


@dataclass(frozen=True)
class Refusal:
    """Why a password is not set. `code` is one of: too_short, too_long,
    published, repetitive, context, blocklisted. `length` is the length the
    rules counted."""
    code: str
    length: int

    def as_answer(self) -> dict:
        return {
            "error": "password_refused",
            "reason": self.code,
            "length": self.length,
            "minimum": MIN_LENGTH,
            "maximum": MAX_LENGTH,
        }


def normalize(password: str) -> str:
    """The password as it is counted, hashed and verified: NFC, the
    normalisation for stabilised strings the norm names."""
    return unicodedata.normalize("NFC", password)


def blocklist_path() -> Path:
    configured = os.environ.get(BLOCKLIST_ENV, "").strip()
    if configured:
        return Path(configured).expanduser()
    return BASE_DIR / "resources" / "password_blocklist.txt"


_lock = threading.Lock()
_cached: Optional[Tuple[Tuple[str, int, int], FrozenSet[str]]] = None


def _blocklist() -> FrozenSet[str]:
    """The entries of the list, read again when the file changes."""
    global _cached
    path = blocklist_path()
    try:
        st = path.stat()
    except OSError as e:
        raise BlocklistUnavailable(f"{path}: {e.strerror or e}; install it with {INSTALL_COMMAND}") from e
    key = (str(path), st.st_mtime_ns, st.st_size)
    with _lock:
        if _cached is not None and _cached[0] == key:
            return _cached[1]
        try:
            text = path.read_text(encoding="utf-8", errors="replace")
        except OSError as e:
            raise BlocklistUnavailable(f"{path}: {e.strerror or e}; install it with {INSTALL_COMMAND}") from e
        if not text.strip():
            raise BlocklistUnavailable(f"{path}: the file is empty; install it with {INSTALL_COMMAND}")
        entries = frozenset(
            normalize(line).casefold()
            for line in text.splitlines()
            if len(normalize(line)) >= MIN_LENGTH
        )
        _cached = (key, entries)
        logger.info("[PASSWORD] blocklist %s read: %d entries of %d characters or more",
                    path, len(entries), MIN_LENGTH)
        return entries


def blocklist_problem() -> Optional[str]:
    """Why the list cannot be read, or None when it can."""
    try:
        _blocklist()
    except BlocklistUnavailable as e:
        return str(e)
    return None


def _folded(text: str) -> str:
    """Letters and digits alone, in one case: the form in which a context
    word and a password are compared."""
    return "".join(ch for ch in unicodedata.normalize("NFKC", text).casefold() if ch.isalnum())


def _repetitive(password: str) -> bool:
    """One character, or one group of up to four, repeated."""
    n = len(password)
    for unit in range(1, 5):
        if n % unit == 0 and n // unit > 1 and password == password[:unit] * (n // unit):
            return True
    return False


def _context_match(password: str, words: Iterable[str]) -> bool:
    """Whether the password is a word of the context, as it stands or with
    digits or signs appended (folding takes the signs off)."""
    folded = _folded(password)
    stem = folded.rstrip("0123456789")
    for word in words:
        w = _folded(word or "")
        if len(w) < _SHORTEST_CONTEXT_WORD:
            continue
        if folded == w or stem == w:
            return True
    return False


def context_of(email: Optional[str] = None, username: Optional[str] = None,
               display_name: Optional[str] = None) -> Tuple[str, ...]:
    """The words of an account's context: its address and the part before
    the @, its user name, its display name."""
    words = []
    if email:
        words.append(email)
        words.append(email.split("@", 1)[0])
    if username:
        words.append(username)
    if display_name:
        words.append(display_name)
    return tuple(words)


def refusal(password: str, context: Iterable[str] = ()) -> Optional[Refusal]:
    """Why `password` may not be set, or None when it may. Raises
    BlocklistUnavailable when the list cannot be read; a password refused
    for its length is refused without it."""
    from .auth_service import is_published_password

    pw = normalize(password)
    n = len(pw)
    if n < MIN_LENGTH:
        return Refusal("too_short", n)
    if n > MAX_LENGTH:
        return Refusal("too_long", n)
    if is_published_password(password) or is_published_password(pw):
        return Refusal("published", n)
    if _repetitive(pw):
        return Refusal("repetitive", n)
    if _context_match(pw, (*context, *PLATFORM_NAMES)):
        return Refusal("context", n)
    if pw.casefold() in _blocklist():
        return Refusal("blocklisted", n)
    return None
