"""
Resona Werkstatt-Journal (Phase R1/J1) — append-only event log per group.

One chronological, append-only event log per group/device that will (across
J1-J4) unify dialog turns, memory records, and media events into a single
"Werkstattbuch" (workshop journal) — pedagogical point: documentation as a
medium of insight, not proof.

J1 scope was journal lifecycle (ensure/read) + dialog persistence + journal
meta-events. J2/J3 added media provenance (media_intent at
decision time, media_result reported back by the frontend, reverse lookup
via find_media_provenance) and the memory dual-write mirror. The full
event-type enum is part of the schema since J1 (spec addendum D1);
self_activation stays schema-only until Eigenaktivitaet Stufe 1 (R3).

Storage: JSONL, one file per journal_id (mirrors resona_memory.py's one file
per device_id, but append-only lines instead of array-rewrite — journals grow
faster than the 300-record memory cap, so a crash-tolerant append beats a
full read-modify-write per event). Same storage root as resona_memory.py: the
devserver's own export tree, config.DEVSERVER_JSON_DIR (finding S-055 of the code review of 2026-10-10).

WHOSE A CONVERSATION IS (2026-12-08). A journal records the scope it was made
under (owner_scope, since 2026-11-30), and a place or an account finds the
conversation it has open through that owner (run_scope.owner_of), on every
device it signs in on (`current`, one pointer per owner under owners/). Until
2026-12-08 the conversation was found by the device id the browser makes
(browser id + UTC day, useDeviceId.ts), a protection of shared classroom iPads
from July 2026 that the mandatory sign-in (2026-11-15) took over; a
conversation went on only in the browser that had it open, and only that day.
The stage and shelves of a conversation are kept beside it, in
boards/<journal_id>/ (`board_dir`). A journal's id is still made from the
device id of the device that opened it, with a generation suffix that is not
handed out again (`_fresh_id`).

Envelope (one JSONL line per event):
    {"v": 1, "seq": int, "ts": ISO-8601 UTC str, "type": str,
     "device_id": str, "payload": {...}}

device_id and journal_id are client-supplied (arrive over the network inside
a JSON body), so both are treated as untrusted: sanitized before touching the
filesystem (identical whitelist regex to resona_memory.py).
"""

import hashlib
import json
import logging
import os
import re
import tempfile
import threading
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import config

logger = logging.getLogger(__name__)

# devserver/my_app/services/resona_journal.py -> parents[2] == devserver/
STORAGE_DIR = config.DEVSERVER_JSON_DIR / "resona_journal"

# Full type enum per spec addendum D1 (self_activation included from J1, even
# though nothing writes it yet — the schema is forward-compatible on day one).
VALID_EVENT_TYPES = (
    "dialog",
    "memory",
    "media_intent",
    "media_result",
    "journal",
    "self_activation",
)

# Event types writable via this module's public API. self_activation is
# deliberately excluded until Eigenaktivitaet Stufe 1 (R3) builds its writer.
_WRITABLE_TYPES = ("dialog", "journal", "memory", "media_intent", "media_result")

VALID_DIALOG_ROLES = ("user", "assistant")
VALID_JOURNAL_ACTIONS = ("created", "resumed", "labeled", "exported", "cleared")
VALID_MEDIA_RESULT_STATUS = ("completed", "blocked", "error", "cancelled")

MAX_EVENTS_PER_JOURNAL = 5000  # cap; past this the journal goes read-only
                                # (a Werkstattbuch does not cut off its front —
                                # no oldest-dropped truncation, unlike resona_memory)
MAX_DIALOG_CHARS = 12000       # dialog payload content cap (holds multi-paragraph turns + [[PLAN:]] blocks intact)
MAX_OTHER_CHARS = 2000         # non-dialog payload string field cap
READ_LIMIT_MAX = 500           # hard clamp for read_events(limit=...)
READ_LIMIT_DEFAULT = 200

# One lock guards all journal files — writes are infrequent (a couple of
# events per chat turn), so a single lock is simpler than per-journal locking
# and avoids unbounded lock-dict growth across many journals (resona_memory.py
# precedent).
_LOCK = threading.Lock()

_JOURNAL_ID_SAFE = re.compile(r"[^A-Za-z0-9_-]")


def _sanitize_journal_id(raw: Optional[str]) -> Optional[str]:
    """
    Turn a client-supplied device_id/journal_id into a safe filename stem.

    Identical whitelist policy to resona_memory._sanitize_device_id: expected
    shape is '<uuid-or-random>_<YYYY-MM-DD>' (useDeviceId.ts), but it arrives
    inside a JSON body and is treated as untrusted — whitelist alphanumeric/
    -/_ only, cap length, reject empty results (no path traversal, no
    separators, no surprises).
    """
    if not raw or not isinstance(raw, str):
        return None
    cleaned = _JOURNAL_ID_SAFE.sub("_", raw.strip())[:200]
    cleaned = cleaned.strip("._")
    return cleaned or None


def _events_path(journal_id: str) -> Path:
    return STORAGE_DIR / f"{journal_id}.jsonl"


def _meta_path(journal_id: str) -> Path:
    return STORAGE_DIR / f"{journal_id}.meta.json"


def _load_meta(journal_id: str) -> Optional[dict]:
    path = _meta_path(journal_id)
    if not path.exists():
        return None
    try:
        with open(path, "r", encoding="utf-8") as f:
            meta = json.load(f)
            return meta if isinstance(meta, dict) else None
    except Exception as e:
        logger.error(f"[RESONA-JOURNAL] Failed to load meta {path}: {e}")
        return None


def _write_json(path: Path, data) -> None:
    """Whole or not at all: a reader never meets half a file (the routes read
    a meta without the lock)."""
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


def _save_meta(journal_id: str, meta: dict) -> None:
    path = _meta_path(journal_id)
    try:
        _write_json(path, meta)
    except Exception as e:
        logger.error(f"[RESONA-JOURNAL] Failed to save meta {path}: {e}")


def _append_line(journal_id: str, line_obj: dict) -> None:
    path = _events_path(journal_id)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(line_obj, ensure_ascii=False))
        f.write("\n")


def _read_all_lines(journal_id: str) -> List[dict]:
    path = _events_path(journal_id)
    if not path.exists():
        return []
    events: List[dict] = []
    try:
        with open(path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    events.append(json.loads(line))
                except json.JSONDecodeError as e:
                    logger.error(f"[RESONA-JOURNAL] Skipping corrupt line in {path}: {e}")
    except Exception as e:
        logger.error(f"[RESONA-JOURNAL] Failed to read {path}: {e}")
    return events


def _truncate(value: str, limit: int) -> str:
    if not isinstance(value, str):
        return value
    return value[:limit] if len(value) > limit else value


def _level(value) -> Optional[str]:
    """A safety level as the resolver names it, or None for anything else."""
    from my_app.services.safety_gate import SAFETY_LEVELS_STRICTEST_FIRST
    if isinstance(value, str) and value.strip().lower() in SAFETY_LEVELS_STRICTEST_FIRST:
        return value.strip().lower()
    return None


def _with_level(normalized: dict, payload: dict) -> dict:
    """The level of the turn that wrote a dialog line, a memory note or a media
    intent goes with it (see events_at)."""
    level = _level(payload.get("safety_level"))
    if level is not None:
        normalized["safety_level"] = level
    return normalized


_LEVELLED_TYPES = ("dialog", "memory", "media_intent")


def events_at(events: list, level) -> list:
    """The events of a journal that may go to whoever reads at `level`.

    A dialog line, a memory note and a media intent hold text a chat model or
    a person wrote at the level of their turn, which they carry since
    2026-11-14. A device can move into a course at a stricter level and keep
    its journal; at kids and youth only the events of the same level or a
    stricter one go on, and none written before events carried a level
    (safety_gate.run_opens_at). A media result goes with its intent where both
    are read together. The other events hold no such text.
    """
    from my_app.services.safety_gate import normalise_level, run_opens_at
    level = normalise_level(level)
    out, hidden = [], set()
    for evt in events:
        payload = evt.get("payload") or {}
        etype = evt.get("type")
        if etype in _LEVELLED_TYPES and not run_opens_at(payload.get("safety_level"), level):
            if etype == "media_intent" and payload.get("intent_id"):
                hidden.add(payload["intent_id"])
            continue
        if etype == "media_result" and payload.get("intent_id") in hidden:
            continue
        out.append(evt)
    return out


def _validate_payload(event_type: str, payload: dict) -> Tuple[Optional[dict], Optional[str]]:
    """
    Validate + normalize (truncate) a payload for a given event type.
    Returns (normalized_payload, None) on success, or (None, error_message).
    Only validates the payload shapes J1 actually writes/accepts on the
    public append_event() path; other enum members are schema-only in J1.
    """
    if not isinstance(payload, dict):
        return None, "payload must be an object"

    if event_type == "dialog":
        role = (payload.get("role") or "").strip().lower()
        if role not in VALID_DIALOG_ROLES:
            return None, f"'{role}' is not a valid dialog role. Use one of: {', '.join(VALID_DIALOG_ROLES)}"
        content = payload.get("content")
        if not isinstance(content, str) or not content.strip():
            return None, "dialog payload requires non-empty content"
        lang = payload.get("lang")
        normalized = {
            "role": role,
            "content": _truncate(content, MAX_DIALOG_CHARS),
            "lang": lang if isinstance(lang, str) else None,
        }
        model = payload.get("model")
        if isinstance(model, str) and model.strip():
            # Optional provenance: which LLM actually produced an assistant turn.
            normalized["model"] = _truncate(model, 200)
        return _with_level(normalized, payload), None

    if event_type == "journal":
        action = (payload.get("action") or "").strip().lower()
        if action not in VALID_JOURNAL_ACTIONS:
            return None, f"'{action}' is not a valid journal action. Use one of: {', '.join(VALID_JOURNAL_ACTIONS)}"
        label = payload.get("label")
        normalized = {
            "action": action,
            "label": _truncate(label, MAX_OTHER_CHARS) if isinstance(label, str) else None,
        }
        return normalized, None

    if event_type == "memory":
        # J3 dual-write mirror of an accepted resona_memory record. kind is
        # already enforced by resona_memory.VALID_KINDS at the tool boundary;
        # here we only require non-empty strings (no cross-module import).
        kind = (payload.get("kind") or "").strip()
        if not kind:
            return None, "memory payload requires kind"
        content = payload.get("content")
        if not isinstance(content, str) or not content.strip():
            return None, "memory payload requires non-empty content"
        return _with_level({
            "kind": _truncate(kind, 64),
            "content": _truncate(content, MAX_OTHER_CHARS),
        }, payload), None

    if event_type == "media_intent":
        intent_id = (payload.get("intent_id") or "").strip()
        config_id = (payload.get("config_id") or "").strip()
        prompt = payload.get("prompt")
        if not intent_id:
            return None, "media_intent payload requires intent_id"
        if not config_id:
            return None, "media_intent payload requires config_id"
        if not isinstance(prompt, str) or not prompt.strip():
            return None, "media_intent payload requires non-empty prompt"
        motivation = payload.get("motivation")
        normalized = {
            "intent_id": _truncate(intent_id, 64),
            "config_id": _truncate(config_id, 128),
            "prompt": _truncate(prompt, MAX_OTHER_CHARS),
            "motivation": _truncate(motivation, MAX_OTHER_CHARS)
            if isinstance(motivation, str) and motivation.strip() else None,
        }
        dialog_ref = payload.get("dialog_ref")
        if isinstance(dialog_ref, int) and not isinstance(dialog_ref, bool) and dialog_ref > 0:
            normalized["dialog_ref"] = dialog_ref
        return _with_level(normalized, payload), None

    if event_type == "media_result":
        intent_id = (payload.get("intent_id") or "").strip()
        status = (payload.get("status") or "").strip().lower()
        if not intent_id:
            return None, "media_result payload requires intent_id"
        if status not in VALID_MEDIA_RESULT_STATUS:
            return None, (f"'{status}' is not a valid media_result status. "
                          f"Use one of: {', '.join(VALID_MEDIA_RESULT_STATUS)}")
        run_id = payload.get("run_id")
        media_type = payload.get("media_type")
        media_url = payload.get("media_url")
        seed = payload.get("seed")
        return {
            "intent_id": _truncate(intent_id, 64),
            "run_id": _truncate(run_id, 128) if isinstance(run_id, str) and run_id.strip() else None,
            "status": status,
            "media_type": _truncate(media_type, 32) if isinstance(media_type, str) and media_type.strip() else None,
            "media_url": _truncate(media_url, 512) if isinstance(media_url, str) and media_url.strip() else None,
            "seed": seed if isinstance(seed, int) and not isinstance(seed, bool) else None,
        }, None

    # self_activation: schema-complete since J1 (spec addendum D1), but its
    # writer ships with Eigenaktivitaet Stufe 1 (R3) — reject until then.
    return None, f"event type '{event_type}' has no payload contract yet"


def journal_exists(journal_id: str) -> bool:
    safe = _sanitize_journal_id(journal_id)
    if not safe:
        return False
    return _meta_path(safe).exists()


def owner_scope(journal_id: str) -> Optional[dict]:
    """The scope the journal was made under (services/run_scope.py, UCD-591
    F1.2), or None: no such journal, or one made before 2026-11-30 or without
    an account."""
    safe = _sanitize_journal_id(journal_id)
    if not safe:
        return None
    from my_app.services.run_scope import owner_scope_of
    return owner_scope_of(_load_meta(safe))


def _claim_owner_scope(meta: dict, owner_scope: Optional[dict]) -> None:
    """Record whose the journal is, where the meta does not say so yet: the
    scope given, else the scope of the request writing now. A recorded scope
    is never replaced."""
    from my_app.services.run_scope import current_owner_scope, owner_scope_of
    if owner_scope_of(meta) is not None:
        return
    scope = owner_scope_of({"owner_scope": owner_scope}) or current_owner_scope()
    if scope:
        meta["owner_scope"] = dict(scope)


def ensure(device_id: str, owner_scope: Optional[dict] = None) -> Optional[dict]:
    """
    Ensure a journal exists for this device_id's journal_id, creating it (and
    writing a journal/created event) if it does not yet exist. Idempotent:
    a second call for an existing journal returns created=False and writes
    nothing.

    `owner_scope` is the scope a new journal is recorded under (services/run_scope.py).
    The route asks `current` since 2026-12-08; this names a journal after the
    device id alone, as every journal was named before.

    Returns the meta dict (plus a "created" bool) or None if device_id fails
    sanitization.
    """
    safe = _sanitize_journal_id(device_id)
    if not safe:
        return None

    with _LOCK:
        meta = _load_meta(safe)
        if meta is not None:
            # Idempotent: existing journal, no event, no meta churn.
            result = dict(meta)
            result["created"] = False
            return result

        now = datetime.now(timezone.utc).isoformat()
        meta = {
            "journal_id": safe,
            "created_ts": now,
            "label": None,
            "schema_version": 1,
            "device_ids": [device_id],
            "event_count": 0,
            "last_ts": None,
            "read_only": False,
        }
        _claim_owner_scope(meta, owner_scope)
        # A dialog begun while the Forschungsdaten-Aufbewahrung is '24h' is
        # stamped for deletion (research_retention).
        from my_app.services.research_retention import stamp
        stamp(meta)
        _write_events_locked(safe, meta, device_id, [("journal", {"action": "created", "label": None})])
        result = dict(meta)
        result["created"] = True
        return result


def device_ids(journal_id: str) -> List[str]:
    """
    The devices that wrote to this journal (meta['device_ids'], populated from
    creation onward). The delete path reads this BEFORE delete() to reach the
    matching Memory-Digest files. Empty list if the journal is unknown.
    """
    safe = _sanitize_journal_id(journal_id)
    if not safe:
        return []
    meta = _load_meta(safe)
    if not meta:
        return []
    return [d for d in (meta.get("device_ids") or []) if isinstance(d, str) and d]


_GENERATION_SUFFIX = re.compile(r"-g\d+$")


def owning_device(journal_id: str) -> Optional[str]:
    """
    The device this journal was created by, read off the journal_id itself:
    ensure() names the first journal after the sanitized device_id, and
    `_fresh_id` appends '-g<n>' to that same base (before 2026-12-08 '-g2',
    '-g3', …).

    Derived, not looked up, on purpose. meta['device_ids'] is a client-supplied
    list any caller can append to (see _write_events_locked), so it may not
    decide which stranger's memory file a delete is allowed to sweep. This can.
    """
    safe = _sanitize_journal_id(journal_id)
    if not safe:
        return None
    return _GENERATION_SUFFIX.sub("", safe) or None


def has_other_generations(journal_id: str) -> bool:
    """
    Does this device have another journal besides this one — i.e. did anyone
    ever press "new conversation" here? True if a sibling <base> / <base>-gN
    meta file exists that is not this journal. Call BEFORE delete(), while this
    journal's own meta is still on disk.

    This is what decides whether records written before records carried a
    journal at all may be dropped along with this conversation: with no sibling,
    they can only have been made here; with a sibling, they may belong to the
    conversation that "new conversation" promised to keep, and keeping a stale
    note is the lesser wrong.
    """
    safe = _sanitize_journal_id(journal_id)
    base = owning_device(journal_id)
    if not safe or not base or not STORAGE_DIR.exists():
        return False
    suffix = ".meta.json"
    for path in STORAGE_DIR.glob(f"{base}*{suffix}"):
        stem = path.name[: -len(suffix)]
        if stem == safe:
            continue
        rest = stem[len(base):]
        if rest == "" or _GENERATION_SUFFIX.fullmatch(rest):
            return True
    return False


def delete(journal_id: str) -> bool:
    """
    Remove a journal's .jsonl + .meta.json, its stage and shelves (its board
    folder, 2026-12-08) and the pointer of the owner whose open conversation it
    was. Media run folders are a separate store and are NOT touched
    (PLAN_DATENHALTUNG §5 / E5 — favorites reference run_ids). The notes are
    cleared by `discard`, which calls this last, because a journal whose
    memory survives is a deletion in name only; the 24-hour sweep calls this
    alone and leaves the notes (research_retention.py). Returns True if at
    least one file was removed, False if the id is unsanitizable or no files
    existed.
    """
    safe = _sanitize_journal_id(journal_id)
    if not safe:
        return False
    from my_app.services import flow_board_store
    from my_app.services.run_scope import owner_of
    with _LOCK:
        meta = _load_meta(safe)
        removed = False
        for path in (_events_path(safe), _meta_path(safe)):
            try:
                if path.exists():
                    path.unlink()
                    removed = True
            except Exception as e:
                logger.error(f"[RESONA-JOURNAL] Failed to delete {path}: {e}")
        # The stage goes with the conversation, and a save of it still under
        # way is refused (flow_board_store.remove_at).
        try:
            flow_board_store.remove_at(_board_dir(safe))
        except OSError as e:
            logger.error(f"[RESONA-JOURNAL] the stage of {safe} could not be removed: {e}")
        # The owner whose open conversation this was begins a new one on its
        # next visit; an older conversation is not reopened in its place.
        owner = owner_of((meta or {}).get("owner_scope"))
        if owner is not None:
            try:
                pointer = _read_pointer(owner)
                if pointer is not None and pointer.get("active") == safe:
                    _write_pointer(owner, None)
            except OSError as e:
                logger.error(f"[RESONA-JOURNAL] the pointer to {safe} could not be cleared: {e}")
        return removed


def discard(journal_id: str) -> Tuple[bool, int]:
    """
    Everything kept of one conversation, deleted: its notes wherever they lie
    (the owner's notes, and the device files that kept them before 2026-12-08,
    resona_memory), the count of sentences cut from its last reply and its
    evidence ledger, its document space, then its files, its stage and the
    pointer to it (`delete`). The conversation's DELETE
    (resona_routes.journal_delete) and the deletion of a course or an account
    (`drop_owned`, `drop_in_course`) call it. Until 2026-12-08 this stood in
    the route alone, and a deleted course left its conversations behind.

    Order matters: the notes go first, the conversation only if that
    succeeded. Of the two, a conversation deleted while its notes quietly
    stayed is the failure this exists to prevent: the group would be told the
    dialog was dropped and then meet it again in Resona's next sentence.
    Returns (whether its files were removed, how many notes went); raises
    where the notes could not be removed, and the conversation then stays.
    """
    from my_app.services import resona_memory, resona_question_filter
    safe = _sanitize_journal_id(journal_id)
    if not safe:
        return False, 0
    # Every device that wrote here may hold notes of this conversation in its
    # file from before 2026-12-08 (a journal carried across days collects one
    # device id per day). Notes from before notes carried a conversation at
    # all are claimable only when nothing else could claim them: the
    # journal's OWN device (derived from the id, never from the client-fed
    # meta list) and no sibling conversation on that device.
    owner_device = owning_device(safe)
    devices = list(device_ids(safe))
    if owner_device and owner_device not in devices:
        devices.append(owner_device)
    unstamped_owner = owner_device if (owner_device and not has_other_generations(safe)) else None
    forgotten = 0
    for device_id in devices:
        forgotten += resona_memory.forget_journal(
            device_id, safe, include_unstamped=(device_id == unstamped_owner))
    forgotten += resona_memory.forget_journal_everywhere(safe)

    # The count of sentences cut from the last reply and the dialog's
    # in-memory evidence ledger belong to that conversation alone.
    try:
        for device_id in devices:
            resona_question_filter.clear_notice(device_id)
        from my_app.services import evidence_duty
        evidence_duty.clear_journal_ledger(safe)
    except Exception:
        logger.warning("[RESONA-JOURNAL] clearing dialog state failed", exc_info=True)

    # UCD-132: the journal's session document space (the summaries of
    # documents the group brought in), best-effort (a missing space is not an
    # error).
    try:
        from my_app.services import scene_document_space
        scene_document_space.delete_journal_space(safe)
    except Exception:
        logger.warning("[RESONA-JOURNAL] scene document space cleanup failed", exc_info=True)

    return delete(safe), forgotten


class OwnerGone(Exception):
    """The owner, or the course it is kept in, was deleted meanwhile
    (flow_board_store.owner_dropped): nothing is kept for it any more."""


# ---------------------------------------------------------------------------
# The conversation an owner has open (2026-12-08)
# ---------------------------------------------------------------------------
def _owners_dir() -> Path:
    return STORAGE_DIR / "owners"


def _pointer_path(owner: dict) -> Path:
    from my_app.services.run_scope import owner_key
    return _owners_dir() / f"{owner_key(owner)}.json"


def _read_pointer(owner: dict) -> Optional[dict]:
    path = _pointer_path(owner)
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
    except FileNotFoundError:
        return None
    except (OSError, ValueError) as e:
        logger.error(f"[RESONA-JOURNAL] pointer {path} could not be read: {e}")
        return None
    return data if isinstance(data, dict) else None


def _write_pointer(owner: dict, journal_id: Optional[str]) -> None:
    """Caller holds _LOCK. `journal_id` None: the owner has no conversation
    open, and its next visit begins one."""
    _write_json(_pointer_path(owner), {
        "owner": owner,
        "active": journal_id,
        "updated_at": datetime.now(timezone.utc).isoformat(),
    })


def _metas_locked() -> List[Tuple[str, dict]]:
    """Caller holds _LOCK. (journal_id, meta) of every journal."""
    if not STORAGE_DIR.is_dir():
        return []
    suffix = ".meta.json"
    found = []
    for path in sorted(STORAGE_DIR.glob(f"*{suffix}")):
        journal_id = path.name[: -len(suffix)]
        meta = _load_meta(journal_id)
        if meta is not None:
            found.append((journal_id, meta))
    return found


def _usable_locked(journal_id, owner: dict, place_id) -> Optional[Tuple[str, dict]]:
    """Caller holds _LOCK. The journal, where it is there, is the owner's and
    is not about to be deleted by the retention sweep."""
    from my_app.services import research_retention
    from my_app.services.run_scope import same_owner
    safe = _sanitize_journal_id(journal_id) if isinstance(journal_id, str) else None
    if not safe:
        return None
    meta = _load_meta(safe)
    if meta is None or not same_owner(meta.get("owner_scope"), owner, place_id):
        return None
    if research_retention.ends_soon(meta):
        return None
    return safe, meta


def _latest_locked(owner: dict, place_id) -> Optional[Tuple[str, dict]]:
    """Caller holds _LOCK. The owner's conversation with the latest activity;
    one with more than its opening event goes before one opened and left
    empty, whatever their times."""
    from my_app.services import research_retention
    from my_app.services.run_scope import same_owner
    best, best_rank = None, None
    for journal_id, meta in _metas_locked():
        if not same_owner(meta.get("owner_scope"), owner, place_id):
            continue
        if research_retention.ends_soon(meta):
            continue
        rank = (int(meta.get("event_count") or 0) > 1,
                str(meta.get("last_ts") or meta.get("created_ts") or ""))
        if best_rank is None or rank > best_rank:
            best, best_rank = (journal_id, meta), rank
    return best


def current(owner: dict, device_id: str, owner_scope: Optional[dict] = None,
            place_id=None, hint: Optional[str] = None) -> Optional[dict]:
    """
    The conversation `owner` has open, from whichever device it asks
    (2026-12-08): a place finds its conversation on every device it enters
    with its code, the next day as well.

    The owner's pointer names the conversation. Where that conversation is
    still there, still the owner's and not about to be deleted by the
    retention sweep, it is answered. A pointer that names none (the
    conversation was deleted) or one gone meanwhile makes a new conversation;
    an older one is not reopened in its place.

    Without a pointer, at the first visit of an owner since 2026-12-08: the
    conversation the device had open (`hint`, the id the page kept until
    then), where it is the owner's; else the owner's conversation with the
    latest activity (`_latest_locked`). Conversations recorded without an
    owner (before 2026-11-30, or without an account) are not found.

    `owner_scope` is the scope a new conversation is recorded under;
    `place_id` finds a place's conversations recorded before 2026-12-01
    (run_scope.same_owner). One locked operation: two devices of one owner
    that ask at the same moment get one conversation.

    Returns the meta (with "created") or None where device_id fails
    sanitization or there is no owner; raises OwnerGone where the owner was
    deleted meanwhile.
    """
    base = _sanitize_journal_id(device_id)
    if not base or not owner:
        return None
    from my_app.services import flow_board_store
    with _LOCK:
        if flow_board_store.owner_dropped(owner):
            raise OwnerGone()
        pointer = _read_pointer(owner)
        if pointer is not None:
            active = pointer.get("active")
            found = _usable_locked(active, owner, place_id) if active else None
        else:
            found = (_usable_locked(hint, owner, place_id) if hint else None) \
                or _latest_locked(owner, place_id)
        if found is not None:
            journal_id, meta = found
            if pointer is None or pointer.get("active") != journal_id:
                _write_pointer(owner, journal_id)
            result = dict(meta)
            result["journal_id"] = journal_id
            result["created"] = False
            return result
        meta = _create_locked(base, device_id, owner_scope)
        _write_pointer(owner, meta["journal_id"])
        result = dict(meta)
        result["created"] = True
        return result


def journals_of(owner: dict, place_id=None) -> List[str]:
    """The ids of every conversation kept for `owner` (run_scope.same_owner),
    those about to be swept included. resona_memory takes an owner's notes
    over by them."""
    from my_app.services.run_scope import same_owner
    with _LOCK:
        return [journal_id for journal_id, meta in _metas_locked()
                if same_owner(meta.get("owner_scope"), owner, place_id)]


def meta_of(journal_id: str) -> Optional[dict]:
    """The meta of a journal, or None."""
    safe = _sanitize_journal_id(journal_id)
    return _load_meta(safe) if safe else None


def _board_dir(safe: str) -> Path:
    return STORAGE_DIR / "boards" / safe


def board_dir(journal_id: str) -> Optional[Path]:
    """The folder a conversation's stage and shelves are kept in
    (flow_board_store.load_at / save_at, 2026-12-08), or None for an id that
    fails sanitization."""
    safe = _sanitize_journal_id(journal_id)
    return _board_dir(safe) if safe else None


def board_token(journal_id: str, meta: dict) -> str:
    """The conversation as the page holds it: a save of the stage names the
    token of the conversation it was made on."""
    named = f"resona-board:{journal_id}:{meta.get('created_ts')}"
    return hashlib.sha256(named.encode("utf-8")).hexdigest()[:24]


def drop_owned(owners) -> int:
    """Delete the conversations of the given accounts or places, each named
    by its id and the moment it was made (as flow_board_store.drop_owned
    names them), each with everything kept of it (`discard`), and their
    pointers. Called by the deletion of an account and of a course, after
    flow_board_store's drops, which mark the owner (`OwnerGone`).
    Conversations recorded without an owner cannot be attributed and stay."""
    names = {(owner_id, stamp) for owner_id, stamp in owners}
    if not names:
        return 0
    return _drop(lambda owner: (owner.get("owner_id"), owner.get("owner_stamp")) in names)


def drop_in_course(course_id: int, course_stamp) -> int:
    """Delete the conversations kept in a deleted course, by whichever
    account or place (`drop_owned`)."""
    return _drop(lambda owner: owner.get("course_id") == course_id
                 and owner.get("course_stamp") == course_stamp)


def _drop(selected) -> int:
    """-1 where something could not be removed; nothing is raised, the
    deletion that called this has succeeded by then."""
    from my_app.services.run_scope import owner_of
    failed = False
    with _LOCK:
        chosen = []
        for journal_id, meta in _metas_locked():
            owner = owner_of(meta.get("owner_scope"))
            if owner is not None and selected(owner):
                chosen.append(journal_id)
        if _owners_dir().is_dir():
            for path in sorted(_owners_dir().glob("*.json")):
                try:
                    with open(path, "r", encoding="utf-8") as f:
                        owner = (json.load(f) or {}).get("owner")
                    if isinstance(owner, dict) and selected(owner):
                        path.unlink()
                except (OSError, ValueError, AttributeError) as e:
                    failed = True
                    logger.error(f"[RESONA-JOURNAL] pointer {path} could not be removed: {e}")
    removed = 0
    for journal_id in chosen:
        try:
            if discard(journal_id)[0]:
                removed += 1
        except Exception:
            failed = True
            logger.exception(f"[RESONA-JOURNAL] conversation {journal_id} could not be deleted")
    return -1 if failed else removed


def new_journal(device_id: str, owner_scope: Optional[dict] = None,
                owner: Optional[dict] = None) -> Optional[dict]:
    """
    Mint a FRESH empty journal ("Neues Gespraech") without touching any
    existing one; the old journal stays on disk as the record. Its id is the
    sanitized device_id with a generation suffix not handed out before
    (`_fresh_id`). `owner_scope` as in ensure(). With `owner`, the new journal
    becomes the conversation that owner has open (`current`). Returns the
    meta dict (created=True) or None if device_id fails sanitization; raises
    OwnerGone where the owner was deleted meanwhile.
    """
    base = _sanitize_journal_id(device_id)
    if not base:
        return None
    from my_app.services import flow_board_store
    with _LOCK:
        if owner is not None and flow_board_store.owner_dropped(owner):
            raise OwnerGone()
        meta = _create_locked(base, device_id, owner_scope)
        if owner is not None:
            _write_pointer(owner, meta["journal_id"])
        result = dict(meta)
        result["created"] = True
        return result


# The last generation number handed out by this process (`_fresh_id`).
_LAST_GENERATION = 0


def _fresh_id(base: str) -> str:
    """Caller holds _LOCK. '<base>-g<n>', n the milliseconds of now, above
    every number this process handed out before, and free of a journal and a
    stage. An id is not handed out again once its conversation is deleted
    (short of the clock being set back across a restart), so nothing kept for
    a deleted conversation (its stage, a page that still holds it) meets the
    next one under its name. Until 2026-12-08 the first free slot '-g2',
    '-g3', … was taken, and a conversation deleted and begun again got the
    deleted one's id."""
    global _LAST_GENERATION
    base = base[:180]
    n = max(int(time.time() * 1000), _LAST_GENERATION + 1)
    while (_meta_path(f"{base}-g{n}").exists() or _events_path(f"{base}-g{n}").exists()
           or _board_dir(f"{base}-g{n}").exists()):
        n += 1
    _LAST_GENERATION = n
    return f"{base}-g{n}"


def _create_locked(base: str, device_id: str, owner_scope: Optional[dict]) -> dict:
    """Caller holds _LOCK. A new journal under a fresh id, with its
    journal/created event."""
    journal_id = _fresh_id(base)
    meta = {
        "journal_id": journal_id,
        "created_ts": datetime.now(timezone.utc).isoformat(),
        "label": None,
        "schema_version": 1,
        "device_ids": [device_id],
        "event_count": 0,
        "last_ts": None,
        "read_only": False,
    }
    _claim_owner_scope(meta, owner_scope)
    # A dialog begun while the Forschungsdaten-Aufbewahrung is '24h' is
    # stamped for deletion (research_retention).
    from my_app.services.research_retention import stamp
    stamp(meta)
    _write_events_locked(journal_id, meta, device_id, [("journal", {"action": "created", "label": None})])
    return meta


def _write_events_locked(journal_id: str, meta: dict, device_id: str, type_payload_pairs: List[Tuple[str, dict]]) -> List[Optional[int]]:
    """
    Caller must hold _LOCK. Validates + appends each (type, payload) pair as
    one JSONL line, advancing seq monotonically; updates + persists meta once
    for the whole batch. If the journal is already read_only (at cap), no
    lines are written and every returned seq is None.

    Mutates `meta` in place (event_count/last_ts/device_ids/read_only) and
    persists it via _save_meta before returning. Whose the journal is was
    recorded when it was made (ensure, new_journal) and is not changed here.
    """
    seqs: List[Optional[int]] = []

    if meta.get("read_only"):
        return [None for _ in type_payload_pairs]

    if device_id and device_id not in meta.get("device_ids", []):
        meta.setdefault("device_ids", []).append(device_id)

    next_seq = meta.get("event_count", 0) + 1
    for event_type, payload in type_payload_pairs:
        if meta.get("read_only"):
            seqs.append(None)
            continue
        if event_type not in VALID_EVENT_TYPES:
            seqs.append(None)
            continue
        normalized_payload, err = _validate_payload(event_type, payload)
        if err:
            seqs.append(None)
            continue

        ts = datetime.now(timezone.utc).isoformat()
        line_obj = {
            "v": 1,
            "seq": next_seq,
            "ts": ts,
            "type": event_type,
            "device_id": device_id,
            "payload": normalized_payload,
        }
        _append_line(journal_id, line_obj)
        seqs.append(next_seq)
        meta["event_count"] = next_seq
        meta["last_ts"] = ts
        next_seq += 1

        if meta["event_count"] >= MAX_EVENTS_PER_JOURNAL:
            meta["read_only"] = True

    _save_meta(journal_id, meta)
    return seqs


def append_event(journal_id: str, event_type: str, payload: dict, device_id: str) -> Optional[int]:
    """
    Append a single event. Returns the assigned seq, or None if: journal_id
    fails sanitization, the journal does not exist, the event type/payload is
    invalid, or the journal is already read-only (at the event cap).
    """
    safe = _sanitize_journal_id(journal_id)
    if not safe:
        return None
    if event_type not in _WRITABLE_TYPES:
        # Schema-complete (D1) but not writable via this entry point (yet).
        return None

    with _LOCK:
        meta = _load_meta(safe)
        if meta is None:
            return None
        seqs = _write_events_locked(safe, meta, device_id, [(event_type, payload)])
        return seqs[0] if seqs else None


def append_dialog_batch(journal_id: str, turns: List[Tuple[str, str]], device_id: str, lang: Optional[str] = None, assistant_model: Optional[str] = None, media_intents: Optional[List[dict]] = None, safety_level: Optional[str] = None) -> List[Optional[int]]:
    """
    Append multiple dialog turns as one atomic batch under a single lock
    acquisition (used by chat_routes.py to write the user+assistant turn of
    one chat round in one go). turns: list of (role, content) tuples.

    assistant_model: if set, assistant turns get an additional payload field
    "model" recording the LLM that actually produced the reply (post-fallback).
    User turns never carry it.

    media_intents (J2): list of {intent_id, config_id, prompt, motivation}
    dicts — the generate_media decisions of this chat round. They are written
    in the same lock acquisition, directly after the dialog turns, each with
    dialog_ref pointing at the assistant turn's seq (the round stays
    contiguous in the journal).

    Returns the list of assigned seqs for the DIALOG turns in order (None
    entries for any turn that failed validation — e.g. bad role or empty
    content — the rest of the batch still proceeds).

    safety_level: the level of the chat round; every dialog turn and media
    intent of the batch carries it (events_at).
    """
    safe = _sanitize_journal_id(journal_id)
    if not safe:
        return [None for _ in turns]

    pairs = []
    for role, content in turns:
        payload = {"role": role, "content": content, "lang": lang,
                   "safety_level": safety_level}
        if role == "assistant" and assistant_model:
            payload["model"] = assistant_model
        pairs.append(("dialog", payload))

    with _LOCK:
        meta = _load_meta(safe)
        if meta is None:
            return [None for _ in turns]
        seqs = _write_events_locked(safe, meta, device_id, pairs)
        if media_intents:
            assistant_seq = None
            for (role, _content), seq in zip(turns, seqs):
                if role == "assistant" and seq is not None:
                    assistant_seq = seq
            intent_pairs = []
            for mi in media_intents:
                intent_payload = {
                    "intent_id": (mi or {}).get("intent_id"),
                    "config_id": (mi or {}).get("config_id"),
                    "prompt": (mi or {}).get("prompt"),
                    "motivation": (mi or {}).get("motivation"),
                    "safety_level": safety_level,
                }
                if assistant_seq is not None:
                    intent_payload["dialog_ref"] = assistant_seq
                intent_pairs.append(("media_intent", intent_payload))
            _write_events_locked(safe, meta, device_id, intent_pairs)
        return seqs


_RUN_ID_SAFE = re.compile(r"[A-Za-z0-9_\-]{1,128}")


def find_media_provenance(run_id: str) -> Optional[Dict]:
    """
    Reverse lookup ("Rueckseite" of an artifact): find the media_result event
    carrying this run_id across all journals, plus its media_intent (matched
    by intent_id within the same journal). Returns
    {"journal_id": str, "result": event, "intent": event|None} or None.

    Scans newest journals first (run_ids are globally unique, first hit wins).
    Reads without the lock: files are append-only JSONL and _read_all_lines
    skips torn/corrupt lines.
    """
    if not isinstance(run_id, str) or not _RUN_ID_SAFE.fullmatch(run_id):
        return None
    if not STORAGE_DIR.exists():
        return None
    try:
        files = sorted(STORAGE_DIR.glob("*.jsonl"), key=lambda f: f.stat().st_mtime, reverse=True)
    except OSError:
        return None
    for f in files:
        events = _read_all_lines(f.stem)
        result_ev = None
        for ev in events:
            if ev.get("type") == "media_result" and (ev.get("payload") or {}).get("run_id") == run_id:
                result_ev = ev
                break
        if result_ev is None:
            continue
        intent_ev = None
        intent_id = (result_ev.get("payload") or {}).get("intent_id")
        if intent_id:
            for ev in events:
                if ev.get("type") == "media_intent" and (ev.get("payload") or {}).get("intent_id") == intent_id:
                    intent_ev = ev
                    break
        return {"journal_id": f.stem, "result": result_ev, "intent": intent_ev}
    return None


def read_events(journal_id: str, offset: int = 0, limit: int = READ_LIMIT_DEFAULT) -> Optional[Dict]:
    """
    Return {"events": [...], "meta": {...}} for this journal, events in
    chronological (stored) order, sliced by [offset:offset+limit]. limit is
    hard-clamped to READ_LIMIT_MAX. Returns None if the journal does not
    exist (or journal_id fails sanitization) — callers use this to 404.
    """
    safe = _sanitize_journal_id(journal_id)
    if not safe:
        return None

    meta = _load_meta(safe)
    if meta is None:
        return None

    offset = max(0, offset or 0)
    limit = max(0, min(limit or READ_LIMIT_DEFAULT, READ_LIMIT_MAX))

    all_events = _read_all_lines(safe)
    sliced = all_events[offset:offset + limit]
    return {"events": sliced, "meta": meta}
