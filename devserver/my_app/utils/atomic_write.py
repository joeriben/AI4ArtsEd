"""Whole-file writes that a reader never finds half done (UCD-615 Stage 1).

`open(path, 'w')` empties the file before the first byte of the new content is
written, and `json.dump` then writes it piece by piece: a reader in between
finds an empty or a cut-off file. In the seminar of 2026-11 that was
`chat_history.json` under 25 places saving at once.

Here the content is written into a temporary file beside the target (same
directory, so the rename stays on one file system), flushed and fsynced, given
the target's mode, and put in place with `os.replace`. A reader finds the old
file or the new one. A target that is a link is written where the link points.
A file that exists keeps its mode; a new one gets `new_file_mode`, 0o644 unless
the caller asks for less (0o600 for settings and secrets). The temporary name
is `.<name>.<random>.tmp`, kept out of the repository by `*.tmp` in .gitignore,
and removed again whenever the write fails.

Writers of one path take a lock of that path for the write and the rename, so
saves land in the order they reach the lock. JSON is serialised BEFORE the
lock is taken: a writer slow in producing its content keeps nobody waiting
and leaves the file on disk as it was.
"""
from __future__ import annotations

import json
import os
import stat
import tempfile
import threading
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Dict, Iterator, List, Union

PathLike = Union[str, os.PathLike]

# Real path -> [lock, writers holding or waiting for it]. An entry leaves with
# its last writer, so one lock per chat history does not pile up for the life
# of the process.
_LOCKS_GUARD = threading.Lock()
_LOCKS: Dict[str, List[Any]] = {}


@contextmanager
def _path_lock(key: str) -> Iterator[None]:
    with _LOCKS_GUARD:
        entry = _LOCKS.setdefault(key, [threading.Lock(), 0])
        entry[1] += 1
    try:
        with entry[0]:
            yield
    finally:
        with _LOCKS_GUARD:
            entry[1] -= 1
            if not entry[1]:
                del _LOCKS[key]


def atomic_write_text(path: PathLike, text: str, *, new_file_mode: int = 0o644) -> None:
    """Replace the file at `path` with `text` (UTF-8) in one step.

    The directory must exist. Raises what the write raised, after the
    temporary file is removed; the target is then untouched.
    """
    data = text.encode("utf-8")
    target = Path(os.path.realpath(path))
    with _path_lock(str(target)):
        try:
            mode = stat.S_IMODE(target.stat().st_mode)
        except FileNotFoundError:
            mode = new_file_mode
        fd, tmp = tempfile.mkstemp(dir=target.parent, prefix=f".{target.name}.", suffix=".tmp")
        try:
            with os.fdopen(fd, "wb") as handle:
                os.fchmod(handle.fileno(), mode)
                handle.write(data)
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(tmp, target)
        except BaseException:
            try:
                os.unlink(tmp)
            except OSError:
                pass
            raise


def atomic_write_json(path: PathLike, obj: Any, *, new_file_mode: int = 0o644,
                      **dumps_kwargs: Any) -> None:
    """`json.dumps(obj, **dumps_kwargs)`, written by atomic_write_text."""
    atomic_write_text(path, json.dumps(obj, **dumps_kwargs), new_file_mode=new_file_mode)
