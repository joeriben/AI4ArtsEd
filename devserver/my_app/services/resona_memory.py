"""
Resona Episodic Memory (Phase 2) — Consulting-to-Workshop bridge.

Resona is one presence across two situations (Consulting: planning with the
educator beforehand; Workshop: present with the group). This module gives her
a shared, device-keyed memory so she "knows this is the situation that was
planned for" (docs/plans/resona/PLAN.md, Phase 2).

Storage: flat JSON, one file per device_id (mirrors chat_history.json — one
file per key) under the devserver's own export tree, config.DEVSERVER_JSON_DIR
(not config.JSON_STORAGE_DIR at the repository root, where favorites.json and
the session folders live; S-055). device_id is client-supplied
(browser_id + date, see useDeviceId.ts), so it is sanitized before touching
the filesystem.

NOTES PER OWNER (2026-12-08). Since then a note is kept with the place or the
account that made it, in the course it works in (run_scope.owner_of), in
owners/<owner_key>.json, and comes back on every device the owner signs in on
(`remember_for`, `recall_for`, `load_for`); a place also reads the notes its
course's leaders made in that course. Until then a note was kept per device id
(browser id + UTC day): a conversation resumed the next day had none, and the
planning reached the workshop only where both happened on one device on one
day. The notes made in an owner's conversations are taken over from the device
files at the owner's first access (`_take_over_locked`). The device-keyed
functions stay for a turn without an account. Notes are not stamped for the
24-hour sweep (research_retention.py, "Was bleibt"); they go with their
conversation (resona_journal.discard), their course and their account
(`drop_in_course`, `drop_owned`).

Record shape: {"kind": str, "content": str, "ts": ISO-8601 str, "run_id": str|None,
"journal_id": str|None} — journal_id is what makes a record attributable, so
"new dialog" can drop this conversation's notes without touching the notes of
conversations that were explicitly kept (see forget_journal).
kind ∈ {"goal", "milestone", "tool_choice", "discarded", "canvas_solution", "note"}
— chosen AND discarded options both matter (PLAN.md: "gewählte UND verworfene Tools").

Append-only from the caller's perspective; internally bounded (oldest records
dropped past MAX_RECORDS_PER_DEVICE) so a long-lived device file cannot grow
unbounded across a school year.
"""

import json
import logging
import os
import re
import tempfile
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Optional

import config

logger = logging.getLogger(__name__)

STORAGE_DIR = config.DEVSERVER_JSON_DIR / "resona_memory"

VALID_KINDS = ("goal", "milestone", "tool_choice", "discarded", "canvas_solution", "note")

MAX_RECORDS_PER_DEVICE = 300  # bound file size; oldest dropped first
MAX_CONTENT_CHARS = 2000       # bound a single record's content length
RECALL_MAX_RESULTS = 8         # bound how many records recall() surfaces
RECALL_MAX_CHARS = 1500        # bound recall()'s total formatted output

# One lock guards all device files — memory writes are infrequent (a few per
# chat turn at most), so a single lock is simpler than per-device locking and
# avoids unbounded lock-dict growth across many devices.
_LOCK = threading.Lock()

_DEVICE_ID_SAFE = re.compile(r"[^A-Za-z0-9_-]")


def _sanitize_device_id(device_id: str) -> Optional[str]:
    """
    Turn a client-supplied device_id into a safe filename stem.

    device_id is expected to look like '<uuid-or-random>_<YYYY-MM-DD>' (see
    useDeviceId.ts), but it arrives over the network inside a JSON body, so it
    is treated as untrusted: whitelist alphanumeric/-/_ only, cap length, and
    reject empty results (no path traversal, no separators, no surprises).
    """
    if not device_id or not isinstance(device_id, str):
        return None
    cleaned = _DEVICE_ID_SAFE.sub("_", device_id.strip())[:200]
    cleaned = cleaned.strip("._")
    return cleaned or None


def _device_path(device_id: str) -> Optional[Path]:
    safe = _sanitize_device_id(device_id)
    if not safe:
        return None
    return STORAGE_DIR / f"{safe}.json"


def _load_records(device_id: str) -> List[dict]:
    path = _device_path(device_id)
    if not path or not path.exists():
        return []
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
            return data if isinstance(data, list) else []
    except Exception as e:
        logger.error(f"[RESONA-MEMORY] Failed to load {path}: {e}")
        return []


def _write_json(path: Path, data) -> None:
    """Whole or not at all (a temporary file, then os.replace): a crash in the
    middle leaves the file as it was. Raises where it could not be written."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=f".{path.name}.", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        os.replace(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def _save_records(device_id: str, records: List[dict]) -> None:
    path = _device_path(device_id)
    if not path:
        return
    try:
        _write_json(path, records)
    except Exception as e:
        logger.error(f"[RESONA-MEMORY] Failed to save {path}: {e}")


def _make_record(kind: str, content: str, run_id: Optional[str],
                 journal_id: Optional[str], safety_level: Optional[str]):
    """(record, None), or (None, the error string for the model)."""
    kind = (kind or "").strip().lower()
    if kind not in VALID_KINDS:
        return None, f"Error: '{kind}' is not a valid kind. Use one of: {', '.join(VALID_KINDS)}"

    content = (content or "").strip()
    if not content:
        return None, "Error: content is required to remember something."
    if len(content) > MAX_CONTENT_CHARS:
        content = content[:MAX_CONTENT_CHARS]

    return {
        "kind": kind,
        "content": content,
        "ts": datetime.now(timezone.utc).isoformat(),
        "run_id": run_id,
        # Always present from this version on, None included: forget_journal
        # tells "made outside any journal" (key present, None) from "written
        # before records were stamped" (key absent) by presence, not by value.
        "journal_id": journal_id if isinstance(journal_id, str) and journal_id else None,
        "safety_level": safety_level,
    }, None


def remember(device_id: str, kind: str, content: str, run_id: Optional[str] = None,
             journal_id: Optional[str] = None, safety_level: Optional[str] = None) -> str:
    """
    Append one memory record for this device. Returns a short confirmation or
    error string suitable for returning directly to the LLM as a tool result.

    device_id, run_id and journal_id come from the backend request context,
    never from the model's tool arguments (see chat_routes.py's tool-call loop,
    which binds them via the registry's execute(..., context=...) parameter).

    journal_id is None only when there is no journal at all (a failed ensure).
    Pausing the journal does NOT strip it — the pause stops the recording, not
    the knowledge of where a note was made. A record with no journal belongs to
    no conversation and is therefore never dropped by forget_journal; see there.

    safety_level is the level of the turn the note was written in. A device can
    move into a course at a stricter level; the note then goes back to the
    model only where its level opens (`opens_at`).
    """
    safe_device = _sanitize_device_id(device_id) if device_id else None
    if not safe_device:
        return "Error: no valid device context — cannot remember without a device_id."

    record, error = _make_record(kind, content, run_id, journal_id, safety_level)
    if error:
        return error
    kind, content = record["kind"], record["content"]

    with _LOCK:
        records = _load_records(device_id)
        records.append(record)
        if len(records) > MAX_RECORDS_PER_DEVICE:
            records = records[-MAX_RECORDS_PER_DEVICE:]
        _save_records(device_id, records)

    logger.info(f"[RESONA-MEMORY] Remembered kind={kind} for device={safe_device} ({len(content)} chars)")
    return f"Remembered ({kind})."


def opens_at(record: dict, level) -> bool:
    """Whether a note goes back to a model answering at `level`: at kids and
    youth only a note written at the same level or a stricter one, and none
    written before notes carried a level (safety_gate.run_opens_at)."""
    from my_app.services.safety_gate import run_opens_at
    return run_opens_at(record.get("safety_level"), level)


def recall(device_id: str, query: str, level=None) -> str:
    """
    Case-insensitive substring match over content + kind, most recent first.
    Returns a compact formatted string for the LLM, bounded in count and length.
    Empty query or no hits -> an honest "nothing found" string (never invented).
    Only notes that open at `level` are searched (`opens_at`); None counts as
    the strictest level.
    """
    safe_device = _sanitize_device_id(device_id) if device_id else None
    if not safe_device:
        return "No memory available (no device context)."
    return _recall_in(_load_records(device_id), query, level)


def _recall_in(records: List[dict], query: str, level) -> str:
    """`recall` over `records` (oldest first)."""
    query = (query or "").strip()
    if not query:
        return "No memory found (empty query)."

    from my_app.services.safety_gate import normalise_level
    level = normalise_level(level)
    records = [r for r in records if opens_at(r, level)]
    if not records:
        return "No memory found for this group yet."

    needle = query.lower()
    matches = [
        r for r in records
        if needle in (r.get("content", "") or "").lower()
        or needle in (r.get("kind", "") or "").lower()
    ]
    if not matches:
        return f"No memory found matching '{query}'."

    # Most recent first
    matches = list(reversed(matches))[:RECALL_MAX_RESULTS]

    lines = []
    total = 0
    for r in matches:
        date = (r.get("ts") or "")[:10]  # YYYY-MM-DD
        line = f"- [{r.get('kind', 'note')}, {date}] {r.get('content', '')}"
        if total + len(line) > RECALL_MAX_CHARS:
            break
        lines.append(line)
        total += len(line)

    if not lines:
        return f"No memory found matching '{query}'."
    return "\n".join(lines)


def load_all(device_id: str) -> List[dict]:
    """Return all records for a device, oldest first (as stored). Used to compose
    the system-prompt digest (chat_routes.build_system_prompt, resona_mode branch)."""
    return _load_records(device_id)


def forget_journal(device_id: str, journal_id: str, include_unstamped: bool = False) -> int:
    """
    Drop this device's records that were made in the given journal — the memory
    half of "new dialog" (resona_routes.journal_delete). Returns how many went.

    Exact, not wholesale, and the exactness is the point. new_journal() mints
    <base>-g2, -g3 … for the SAME device, and a journal carried across days
    collects one device_id per day, so several conversations share one memory
    file. Dropping the file would take the notes of conversations that "new
    conversation" explicitly keeps — the opposite of what either button says.

    Two kinds of record are deliberately NOT touched:
      - journal_id None (key present): made with no journal at all (a failed
        ensure), so no conversation may claim it. Note that a PAUSED journal
        still stamps its records, and they do go with it.
      - journal_id of any other journal: not ours to drop.

    include_unstamped covers records written before records carried a journal
    at all (key absent). Only the journal's OWN device gets that treatment
    (resona_routes.journal_delete), because a journal's meta device_ids list is
    client-supplied and must not become a lever on a stranger's memory. It is
    self-limiting: no new unstamped records are ever written.
    """
    safe_device = _sanitize_device_id(device_id) if device_id else None
    safe_journal = journal_id.strip() if isinstance(journal_id, str) else ""
    if not safe_device or not safe_journal:
        return 0

    with _LOCK:
        records = _load_records(device_id)
        if not records:
            return 0

        def is_ours(rec: dict) -> bool:
            if not isinstance(rec, dict):
                return False
            if "journal_id" not in rec:
                return include_unstamped
            return rec.get("journal_id") == safe_journal

        keep = [r for r in records if not is_ours(r)]
        dropped = len(records) - len(keep)
        if dropped == 0:
            return 0
        if keep:
            _save_records(device_id, keep)
            # _save_records logs and swallows; the caller is about to delete a
            # journal on the strength of this, so a silent no-write must not
            # pass for a purge.
            if len(_load_records(device_id)) != len(keep):
                raise RuntimeError(f"memory purge did not persist for device={safe_device}")
        else:
            path = _device_path(device_id)
            if path and path.exists():
                path.unlink()  # let it raise: the caller must not report success

    logger.info(
        f"[RESONA-MEMORY] Forgot {dropped} record(s) of journal={safe_journal} "
        f"for device={safe_device}"
    )
    return dropped


# ---------------------------------------------------------------------------
# Notes per owner (2026-12-08)
# ---------------------------------------------------------------------------
def _owners_dir() -> Path:
    return STORAGE_DIR / "owners"


def _owner_path(owner: dict) -> Path:
    from my_app.services.run_scope import owner_key
    return _owners_dir() / f"{owner_key(owner)}.json"


def _read_owner_file(path: Path) -> Optional[dict]:
    """The owner file, or None where there is none. Raises (OSError,
    ValueError) where it is there and cannot be read: such a file is not
    taken for an absent one, which would take the notes over a second time
    and write over it."""
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
    except FileNotFoundError:
        return None
    if not isinstance(data, dict) or not isinstance(data.get("records"), list):
        raise ValueError(f"{path} is not a notes file")
    return data


def _load_list(path: Path) -> List[dict]:
    """A device file's records, [] where it cannot be read."""
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError) as e:
        logger.error(f"[RESONA-MEMORY] Failed to load {path}: {e}")
        return []
    return data if isinstance(data, list) else []


def _owner_records_locked(owner: dict, place_id) -> List[dict]:
    """Caller holds _LOCK. The owner's notes, oldest first; at the owner's
    first access since 2026-12-08 they are taken over from the device files
    (`_take_over_locked`)."""
    path = _owner_path(owner)
    data = _read_owner_file(path)
    if data is None:
        data = _take_over_locked(owner, place_id, path)
    return [r for r in data["records"] if isinstance(r, dict)]


def _take_over_locked(owner: dict, place_id, path: Path) -> dict:
    """Caller holds _LOCK. The notes made in the owner's conversations
    (resona_journal.journals_of), taken over from the device files that kept
    them until 2026-12-08: from every device file, the records stamped with
    one of those conversations; a record of another conversation or of none
    stays where it is. Every file is searched, not only the devices a
    conversation lists: a note made while the journal was paused names its
    conversation without the device being listed there. The owner file is
    written and read back before anything leaves a device file; a file
    written empty marks the owner as taken over. Lock order: this module's,
    then the journal's."""
    from my_app.services import resona_journal
    journals = set(resona_journal.journals_of(owner, place_id))
    taken: List[dict] = []
    sources = []
    if journals and STORAGE_DIR.is_dir():
        for device_file in sorted(STORAGE_DIR.glob("*.json")):
            records = _load_list(device_file)
            mine = [r for r in records if isinstance(r, dict) and r.get("journal_id") in journals]
            if mine:
                taken.extend(mine)
                sources.append((device_file, records))
    # The digest takes the latest notes by their place in the list.
    taken.sort(key=lambda r: str(r.get("ts") or ""))
    data = {"version": 1, "owner": owner, "records": taken}
    _write_json(path, data)
    if _read_owner_file(path) != data:
        raise OSError(f"{path} does not read back as written")
    for device_file, records in sources:
        rest = [r for r in records
                if not (isinstance(r, dict) and r.get("journal_id") in journals)]
        try:
            if rest:
                _write_json(device_file, rest)
            else:
                device_file.unlink()
        except OSError as e:
            # The notes stand in the owner file; a copy left here goes with
            # its conversation (`forget_journal_everywhere`).
            logger.error(f"[RESONA-MEMORY] {device_file} kept notes it handed over: {e}")
    if taken:
        logger.info(f"[RESONA-MEMORY] {len(taken)} note(s) of {len(journals)} conversation(s) "
                    f"taken over from {len(sources)} device file(s)")
    return data


def remember_for(owner: dict, kind: str, content: str, run_id: Optional[str] = None,
                 journal_id: Optional[str] = None, safety_level: Optional[str] = None,
                 place_id=None) -> str:
    """`remember` for an owner: the note is kept with the place or the
    account and the conversation it was made in, and comes back on every
    device the owner signs in on. `owner` and `place_id` come from the
    session (chat_routes, the tool context's `notes_owner`), never from the
    model's arguments."""
    from my_app.services import flow_board_store
    record, error = _make_record(kind, content, run_id, journal_id, safety_level)
    if error:
        return error
    with _LOCK:
        if flow_board_store.owner_dropped(owner):
            return "Error: nothing is kept here any more."
        try:
            records = _owner_records_locked(owner, place_id)
            records.append(record)
            if len(records) > MAX_RECORDS_PER_DEVICE:
                records = records[-MAX_RECORDS_PER_DEVICE:]
            _write_json(_owner_path(owner), {"version": 1, "owner": owner, "records": records})
        except Exception:
            logger.exception("[RESONA-MEMORY] a note could not be kept")
            return "Error: the note could not be kept."
    logger.info(f"[RESONA-MEMORY] Remembered kind={record['kind']} for an owner "
                f"({len(record['content'])} chars)")
    return f"Remembered ({record['kind']})."


def _planned_locked(owner: dict) -> List[dict]:
    """Caller holds _LOCK. The notes of the accounts working in `owner`'s
    course (its leaders, an admin in it), made there."""
    found: List[dict] = []
    directory = _owners_dir()
    if not directory.is_dir():
        return found
    for path in sorted(directory.glob("*.json")):
        try:
            data = _read_owner_file(path)
        except (OSError, ValueError) as e:
            logger.error(f"[RESONA-MEMORY] {path} could not be read: {e}")
            continue
        other = (data or {}).get("owner")
        if (isinstance(other, dict) and isinstance(other.get("owner_id"), int)
                and other["owner_id"] > 0
                and other.get("course_id") == owner.get("course_id")
                and other.get("course_stamp") == owner.get("course_stamp")):
            found.extend(r for r in data["records"] if isinstance(r, dict))
    return found


def load_for(owner: Optional[dict], place_id=None) -> List[dict]:
    """The notes an owner's turns read (the digest in chat_routes,
    `recall_for`), oldest first: the owner's own, and for a place in a
    course, the notes the accounts of that course (its leaders) made there.
    That is the bridge from the planning with the educator to the workshop
    this module was made for (top of this file). [] where nothing can be
    read."""
    if not owner:
        return []
    try:
        with _LOCK:
            records = list(_owner_records_locked(owner, place_id))
            if (owner.get("owner_id") or 0) < 0 and owner.get("course_id") is not None:
                records.extend(_planned_locked(owner))
    except Exception:
        logger.exception("[RESONA-MEMORY] the notes could not be read")
        return []
    records.sort(key=lambda r: str(r.get("ts") or ""))
    return records


def recall_for(owner: Optional[dict], query: str, level=None, place_id=None) -> str:
    """`recall` over the notes an owner's turns read (`load_for`)."""
    if not owner:
        return "No memory available (no place or account)."
    return _recall_in(load_for(owner, place_id), query, level)


def forget_journal_everywhere(journal_id: str) -> int:
    """Drop the notes made in one conversation from every owner file and
    every device file (resona_journal.discard): an owner's notes since
    2026-12-08, and a copy a take-over could not remove from a device file.
    Only records stamped with the conversation. Raises where a file that
    holds such notes could not be rewritten, so the conversation stays; a
    file that cannot be read is passed over (its notes cannot come back
    either)."""
    safe = journal_id.strip() if isinstance(journal_id, str) else ""
    if not safe:
        return 0
    dropped = 0
    with _LOCK:
        files = []
        if _owners_dir().is_dir():
            files.extend((True, p) for p in sorted(_owners_dir().glob("*.json")))
        if STORAGE_DIR.is_dir():
            files.extend((False, p) for p in sorted(STORAGE_DIR.glob("*.json")))
        for is_owner_file, path in files:
            if is_owner_file:
                try:
                    data = _read_owner_file(path)
                except (OSError, ValueError) as e:
                    logger.error(f"[RESONA-MEMORY] {path} could not be read: {e}")
                    continue
                if data is None:
                    continue
                records = data["records"]
            else:
                records = _load_list(path)
            keep = [r for r in records
                    if not (isinstance(r, dict) and r.get("journal_id") == safe)]
            if len(keep) == len(records):
                continue
            dropped += len(records) - len(keep)
            if is_owner_file:
                data["records"] = keep
                _write_json(path, data)
            elif keep:
                _write_json(path, keep)
            else:
                path.unlink()
    if dropped:
        logger.info(f"[RESONA-MEMORY] Forgot {dropped} record(s) of journal={safe}")
    return dropped


def drop_owned(owners) -> int:
    """Delete the notes of the given accounts or places, each named by its id
    and the moment it was made, in every course. Called by the deletion of an
    account and of a course, after their conversations
    (resona_journal.drop_owned). -1 where a file could not be removed."""
    names = {(owner_id, stamp) for owner_id, stamp in owners}
    if not names:
        return 0
    return _drop(lambda owner: (owner.get("owner_id"), owner.get("owner_stamp")) in names)


def drop_in_course(course_id: int, course_stamp) -> int:
    """Delete the notes kept in a deleted course, by whichever account or
    place."""
    return _drop(lambda owner: owner.get("course_id") == course_id
                 and owner.get("course_stamp") == course_stamp)


def _drop(selected) -> int:
    removed = 0
    failed = False
    with _LOCK:
        directory = _owners_dir()
        if not directory.is_dir():
            return 0
        for path in sorted(directory.glob("*.json")):
            try:
                with open(path, "r", encoding="utf-8") as f:
                    owner = (json.load(f) or {}).get("owner")
                if isinstance(owner, dict) and selected(owner):
                    path.unlink()
                    removed += 1
            except (OSError, ValueError, AttributeError) as e:
                failed = True
                logger.error(f"[RESONA-MEMORY] {path} could not be removed: {e}")
    return -1 if failed else removed
