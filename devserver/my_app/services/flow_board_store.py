"""
The Flow board of a place or an account, kept on the server (2026-12-08).

Until 2026-12-08 the board of `views/x2x_flow.vue` lived in the tab's
sessionStorage and went with the tab, with every card, every text written on
it and its arrangement. Now it is kept here and comes back on every device the
place enters with its code, the next day as well.

WHOSE A BOARD IS. The account or the place the request acts as, held with the
moment it was made (auth_service.account_stamp; a place stands with its negated
id, auth_service.PlacePrincipal), and the course the session works in, held
with the moment that course was made (place_codes.course_stamp), or none: a
leader's or an admin's own use. Read from the scope of the request
(services/run_scope.current_owner_scope). A place keeps its board when its code
is replaced: the place keeps its id. A leader keeps one board per course and
one for their own use, as favourites are kept per course since 2026-11-22. A
request without an account keeps nothing here; the page keeps its board in the
tab, as before.

WHAT IS KEPT. The board as the page sends it (`board`, opaque here apart from
its pictures), with a revision counted up by every save, the level it answers
for (LEVEL below), and the retention stamp. A save names the revision it was
made on; another window of the same owner that saved in between makes it stale
(409), and the page then takes the board as it stands here. Every answer of
the route names the owner by a token (`owner_token`), and a save names the
token of the board it was made on: the session under a page changes with a
change of course in the header or a sign-in in another tab of the browser, and
a save for another owner is refused (409 `moved`) rather than written into
that owner's board.

PICTURES. A picture on the board is an upload (`/api/media/upload/image`,
config.UPLOADS_TMP_DIR), and that directory is emptied by every start of
ComfyUI (2_start_comfyui.sh) and, while '24h' is in force, by age. The board
therefore keeps a copy of each picture it holds, with the verdicts kept beside
it (safety_gate.upload_verdict_path), and puts a missing one back where the
upload stood when the board is read. The path the pipelines read is set here
from the upload id, never taken from the page.

LEVEL. A board answers for the least strict level any of its saves was made at
(safety_gate.looser_level): its texts, some of them written by a language
model, were checked at the level they were made at, and a session at a
stricter level that saves a board it was given, after the level of its course
was tightened or while the resolver answers the strictest level for a fault,
leaves the looser level on it. A board kept at a less strict level than the
level of the session that asks stays back (safety_gate.run_opens_at, the rule
of the favourites' restore, asked by the route), and the page starts empty. Its
save says so (`held`): where the board kept now does stay back at the level of
the saving session, the save replaces it at that level.

RETENTION. While '24h' is in force a new board is stamped
(research_retention.stamp) and the sweep deletes it with its pictures when its
time is up; the stamp stays with the board through every later save. A board
from before the switch carries no stamp and stays, as a run does. A copy of a
picture keeps the time of its upload (shutil.copy2), so an upload put back
from the board is deleted by age as the upload was.

DELETION. A board goes with the place or the account it belongs to and with
the course it was kept in: `drop_owned` and `drop_in_course` are called where
courses_routes.delete_course and admin_users_routes.delete_user remove those.
The owners and courses they take out are remembered by this process, and a
save under one of them is refused (GONE): a save already under way when the
course or the account went would otherwise write the board again, under a key
no later deletion names (favorites_store keeps `_DROPPED` for the same case).
A board's folder loses its pictures first and its record last, so a folder
that holds pictures always holds the record that names it.

TOGETHER. Since 2026-12-08 the stage of a Together conversation is kept by
the same core (`load_at`, `save_at`, `remove_at`), in the conversation's
folder (resona_journal.board_dir), unstamped: it goes with the conversation.
Flow's root, `_records`, the sweep and the drops do not reach that folder.

Location: devserver/my_app/services/flow_board_store.py
"""
from __future__ import annotations

import hashlib
import json
import logging
import os
import re
import shutil
import tempfile
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Set, Tuple

import config
# Whose a board is is asked in services/run_scope.py, where Together keeps
# its conversations under the same owner (2026-12-08). Moved there
# unchanged: the key names a board's folder, and every folder kept before
# keeps its name. `owner_of` is read here by the route and the tests.
from my_app.services.run_scope import owner_key as _key, owner_of  # noqa: F401

logger = logging.getLogger(__name__)

BOARD_FILE = "board.json"
UPLOADS = "uploads"
# The body of a save. Pictures are not in it (they are uploads, named by id); a
# board of several hundred cards with the still pictures of its sketches stays
# far below this.
MAX_BOARD_BYTES = 8 * 1024 * 1024

_UPLOAD_ID_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,127}")
_UPLOAD_EXTS = ("png", "jpg", "jpeg", "webp")
_SERVED_PREFIX = "/api/media/uploads/"

_LOCK = threading.Lock()
# The window a page writes from: a random id the page draws when it comes up.
_WINDOW_RE = re.compile(r"[A-Za-z0-9_-]{1,64}")

SAVED = "saved"
STALE = "stale"
# An earlier save of a window, arriving after a later one of the same window.
SUPERSEDED = "superseded"
# The owner or the course was deleted while the save was under way.
GONE = "gone"

# Owners (id, stamp) and courses (id, stamp) whose boards were taken out by
# this process. Asked and written under _LOCK.
_DROPPED_OWNERS: Set[Tuple[Any, Any]] = set()
_DROPPED_COURSES: Set[Tuple[Any, Any]] = set()
# Folders `remove_at` took out (Together's stage of a deleted conversation).
_DROPPED_DIRS: Set[str] = set()
TOO_LARGE = "too_large"
INVALID = "invalid"


def _root() -> Path:
    """Read at call time: the tests point config.EXPORTS_DIR elsewhere."""
    return Path(config.EXPORTS_DIR) / "flow_boards"


def _uploads_dir() -> Path:
    return Path(config.UPLOADS_TMP_DIR)


# ---------------------------------------------------------------------------
# Owner
# ---------------------------------------------------------------------------
def owner_dropped(owner: Optional[Dict[str, Any]]) -> bool:
    """Whether `owner`, or the course it is kept in, was deleted by this
    process (`drop_owned`, `drop_in_course`). Together asks it as well before
    it keeps a conversation, a note or a stage for an owner
    (resona_journal, resona_memory): the deletion of a course or an account
    calls this module's drops before Together's, so one set of marks covers
    everything kept under an owner."""
    if not owner:
        return False
    with _LOCK:
        return _owner_dropped_locked(owner)


def _owner_dropped_locked(owner: Dict[str, Any]) -> bool:
    return ((owner.get("owner_id"), owner.get("owner_stamp")) in _DROPPED_OWNERS
            or (owner.get("course_id") is not None
                and (owner.get("course_id"), owner.get("course_stamp")) in _DROPPED_COURSES))


def _board_dir(owner: Dict[str, Any]) -> Path:
    return _root() / _key(owner)


def owner_token(owner: Dict[str, Any]) -> str:
    """The owner as the page holds it: a save names the token of the board it
    was made on, and the route refuses one made for another owner."""
    return hashlib.sha256(f"flow-board-owner:{_key(owner)}".encode("utf-8")).hexdigest()[:24]


# ---------------------------------------------------------------------------
# Reading and writing one record
# ---------------------------------------------------------------------------
def _read(path: Path) -> Optional[Dict[str, Any]]:
    try:
        with open(path, "r", encoding="utf-8") as handle:
            record = json.load(handle)
    except FileNotFoundError:
        return None
    except (OSError, ValueError) as e:
        logger.error(f"[FLOW-BOARD] {path} could not be read: {e}")
        return None
    return record if isinstance(record, dict) else None


def _write(path: Path, record: Dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=f".{path.name}.", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(record, handle, ensure_ascii=False)
        os.replace(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


# ---------------------------------------------------------------------------
# Pictures
# ---------------------------------------------------------------------------
def _upload_id(item: dict) -> Optional[str]:
    """The upload a picture card shows: its `imageId`, or the id in its served
    address. Nothing else names an upload; a path the page sends is not read."""
    for raw in (item.get("imageId"),
                item.get("src")[len(_SERVED_PREFIX):]
                if isinstance(item.get("src"), str) and item["src"].startswith(_SERVED_PREFIX)
                else None):
        if isinstance(raw, str) and _UPLOAD_ID_RE.fullmatch(raw):
            return raw
    return None


def _image_items(board: Any) -> List[dict]:
    items = board.get("items") if isinstance(board, dict) else None
    if not isinstance(items, list):
        return []
    return [i for i in items if isinstance(i, dict) and i.get("kind") == "image"]


def _upload_file(directory: Path, upload_id: str) -> Optional[Path]:
    for ext in _UPLOAD_EXTS:
        candidate = directory / f"{upload_id}.{ext}"
        if candidate.is_file():
            return candidate
    return None


def _verdict_name(upload_id: str) -> str:
    # The name safety_gate.upload_verdict_path gives it.
    return f"{upload_id}.verdict.json"


def _keep_pictures(board_dir: Path, board: dict) -> None:
    """Copy every picture the board holds, with its verdicts, into the board's
    own folder, and remove the copies of pictures it no longer holds. A
    picture already copied is copied again only for its verdicts, which grow
    with every level that asks."""
    kept = board_dir / UPLOADS
    uploads = _uploads_dir()
    wanted: Set[str] = set()
    for item in _image_items(board):
        upload_id = _upload_id(item)
        if upload_id is None:
            continue
        wanted.add(upload_id)
        source = _upload_file(uploads, upload_id)
        if source is None:
            continue
        try:
            kept.mkdir(parents=True, exist_ok=True)
            target = kept / source.name
            if not target.exists():
                shutil.copy2(source, target)
            verdict = uploads / _verdict_name(upload_id)
            if verdict.is_file():
                shutil.copy2(verdict, kept / verdict.name)
        except OSError as e:
            logger.error(f"[FLOW-BOARD] picture {upload_id} could not be kept with the board: {e}")
    if not kept.is_dir():
        return
    for path in kept.iterdir():
        name = path.name
        upload_id = name[:-len(".verdict.json")] if name.endswith(".verdict.json") \
            else name.rpartition(".")[0]
        if upload_id not in wanted:
            try:
                path.unlink()
            except OSError as e:
                logger.warning(f"[FLOW-BOARD] {path} could not be removed: {e}")


def _lay_pictures(board_dir: Path, board: dict) -> None:
    """Put back, where the upload stood, every picture of the board that is
    gone from there, with its verdicts, and set each picture's path to the
    upload. A picture neither place holds gets no path: the page marks it and
    no run reads it."""
    kept = board_dir / UPLOADS
    uploads = _uploads_dir()
    for item in _image_items(board):
        item.pop("path", None)
        upload_id = _upload_id(item)
        if upload_id is None:
            continue
        present = _upload_file(uploads, upload_id)
        if present is None:
            copy = _upload_file(kept, upload_id)
            if copy is None:
                logger.info(f"[FLOW-BOARD] picture {upload_id} is gone from the uploads "
                            f"and from the board's copies")
                continue
            try:
                uploads.mkdir(parents=True, exist_ok=True)
                shutil.copy2(copy, uploads / copy.name)
                verdict = kept / _verdict_name(upload_id)
                if verdict.is_file() and not (uploads / verdict.name).exists():
                    shutil.copy2(verdict, uploads / verdict.name)
            except OSError as e:
                logger.error(f"[FLOW-BOARD] picture {upload_id} could not be put back: {e}")
                continue
            present = uploads / copy.name
        item["imageId"] = upload_id
        item["path"] = str(present)


# ---------------------------------------------------------------------------
# The two operations of the route
# ---------------------------------------------------------------------------
def load(owner: Dict[str, Any]) -> Tuple[Optional[dict], int, Optional[str]]:
    """The board kept under `owner`, its revision and the level of the
    session that saved it; (None, 0, None) where none is kept. Whether the
    board opens at the level of whoever asks is the route's question."""
    return load_at(_board_dir(owner))


def load_at(board_dir: Path) -> Tuple[Optional[dict], int, Optional[str]]:
    """`load` for the board kept in `board_dir`. Together keeps the stage of a
    conversation in the conversation's folder (resona_journal.board_dir)."""
    with _LOCK:
        record = _read(board_dir / BOARD_FILE)
    if record is None:
        return None, 0, None
    board = record.get("board")
    return (board if isinstance(board, dict) else None,
            int(record.get("revision") or 0), record.get("level"))


def lay_pictures(owner: Dict[str, Any], board: dict) -> None:
    """Before a board goes back to its page: its pictures gone from the
    uploads are put back, and each picture's path is set (`_lay_pictures`)."""
    with _LOCK:
        _lay_pictures(_board_dir(owner), board)


def save(owner: Dict[str, Any], board: Any, base_revision: Any,
         level: str, window: Any = None, seq: Any = None,
         held: bool = False) -> Tuple[str, int]:
    """Keep `board` under `owner` where `base_revision` is the revision kept
    now. Returns (SAVED, new revision), (STALE, revision kept now),
    (SUPERSEDED, revision kept now), (GONE, 0), (TOO_LARGE, 0) or (INVALID, 0).

    `window` and `seq` name the page that writes and the count of its saves.
    A window does not conflict with its own saves: where the board kept now
    is its own, a later save of it is taken on an older revision, and an
    earlier one that arrives after it is refused (SUPERSEDED). A page that
    goes away sends its last state while a save is still under way, and the
    two may arrive in either order.

    `level` is the level of the session that saves. The board keeps the least
    strict of it and the level kept so far; only where the page says it was
    given nothing (`held`) and the board kept now does stay back at `level`,
    the board is kept at `level` alone."""
    return save_at(_board_dir(owner), owner, board, base_revision, level, window, seq, held)


def save_at(board_dir: Path, owner: Dict[str, Any], board: Any, base_revision: Any,
            level: str, window: Any = None, seq: Any = None, held: bool = False,
            stamped: bool = True) -> Tuple[str, int]:
    """`save` into `board_dir`, for a board kept under `owner`. A folder
    `remove_at` took out is not written again (GONE). `stamped`: whether a new
    board is stamped for the retention sweep. Together's stage is not: it
    goes with its conversation (resona_journal.delete)."""
    from my_app.services import research_retention
    from my_app.services.safety_gate import looser_level, run_opens_at
    if not isinstance(board, dict) or not isinstance(base_revision, int) or base_revision < 0:
        return INVALID, 0
    body = json.dumps(board, ensure_ascii=False)
    if len(body.encode("utf-8")) > MAX_BOARD_BYTES:
        return TOO_LARGE, 0
    for item in _image_items(board):
        item.pop("path", None)
    writer = ({"window": window, "seq": seq}
              if isinstance(window, str) and _WINDOW_RE.fullmatch(window)
              and isinstance(seq, int) and not isinstance(seq, bool) and seq >= 0
              else None)
    with _LOCK:
        if str(board_dir) in _DROPPED_DIRS or _owner_dropped_locked(owner):
            return GONE, 0
        previous = _read(board_dir / BOARD_FILE) or {}
        current = int(previous.get("revision") or 0)
        kept = previous.get("writer") if isinstance(previous.get("writer"), dict) else {}
        own = writer is not None and kept.get("window") == writer["window"]
        if own and isinstance(kept.get("seq"), int) and writer["seq"] <= kept["seq"]:
            return SUPERSEDED, current
        if base_revision != current and not own:
            return STALE, current
        if not previous or (held and not run_opens_at(previous.get("level"), level)):
            kept_level = level
        else:
            kept_level = looser_level(previous.get("level"), level)
        record: Dict[str, Any] = {
            "version": 1,
            "owner": owner,
            "revision": current + 1,
            "level": kept_level,
            "updated_at": datetime.now(timezone.utc).isoformat(),
            "board": board,
        }
        if writer is not None:
            record["writer"] = writer
        if isinstance(previous.get("retention"), dict):
            record["retention"] = previous["retention"]
        elif not previous and stamped:
            research_retention.stamp(record)
        _write(board_dir / BOARD_FILE, record)
        _keep_pictures(board_dir, board)
        return SAVED, current + 1


# ---------------------------------------------------------------------------
# Deletion
# ---------------------------------------------------------------------------
def _records() -> Iterable[Tuple[Path, Dict[str, Any]]]:
    root = _root()
    if not root.is_dir():
        return []
    found = []
    for board_json in sorted(root.glob(f"*/{BOARD_FILE}")):
        record = _read(board_json)
        if record is not None:
            found.append((board_json.parent, record))
    return found


def _remove_board(board_dir: Path) -> None:
    """The pictures first, the record last: a folder that keeps pictures
    after a failure keeps the record that names it, and the next deletion
    finds it."""
    pictures = board_dir / UPLOADS
    if pictures.exists():
        shutil.rmtree(pictures)
    (board_dir / BOARD_FILE).unlink(missing_ok=True)
    shutil.rmtree(board_dir)


def remove_at(board_dir: Path) -> bool:
    """Remove the board kept in `board_dir` and refuse every later save into
    that folder (GONE): a save under way when its conversation was deleted
    would write it again. True where a board was there. Raises OSError where
    it could not be removed."""
    with _LOCK:
        _DROPPED_DIRS.add(str(board_dir))
        if not board_dir.exists():
            return False
        _remove_board(board_dir)
        return True


def _drop(selected, mark=None) -> int:
    """Remove every board whose record `selected` picks; `mark` runs first,
    under the same lock. -1 where one could not be removed; nothing is
    raised, the deletion that called this has succeeded by then."""
    removed = 0
    failed = False
    with _LOCK:
        if mark is not None:
            mark()
        for board_dir, record in _records():
            if not selected(record):
                continue
            try:
                _remove_board(board_dir)
                removed += 1
            except OSError as e:
                failed = True
                logger.error(f"[FLOW-BOARD] {board_dir} could not be removed: {e}")
    return -1 if failed else removed


def drop_owned(owners) -> int:
    """Remove the boards kept under the given accounts or places, each named
    by its id and the moment it was made, as favorites_store.drop_owned names
    them."""
    names = {(owner_id, stamp) for owner_id, stamp in owners}
    if not names:
        return 0

    def selected(record):
        owner = record.get("owner") or {}
        return (owner.get("owner_id"), owner.get("owner_stamp")) in names
    return _drop(selected, mark=lambda: _DROPPED_OWNERS.update(names))


def drop_in_course(course_id: int, course_stamp) -> int:
    """Remove the boards kept in a deleted course, by whichever account."""
    def selected(record):
        owner = record.get("owner") or {}
        return owner.get("course_id") == course_id and owner.get("course_stamp") == course_stamp
    return _drop(selected, mark=lambda: _DROPPED_COURSES.add((course_id, course_stamp)))


def sweep(now: Optional[datetime] = None) -> int:
    """Delete the boards stamped while '24h' was in force whose time is up."""
    from my_app.services import research_retention
    now = now or datetime.now(timezone.utc)
    return max(0, _drop(lambda record: bool(research_retention._due(record, now))))
