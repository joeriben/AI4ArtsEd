"""Forschungsdaten-Aufbewahrung: how long the platform keeps what it records.

The admin sets it in the table "Allgemeine Konfiguration" of the settings
(config.RESEARCH_DATA_RETENTION, decided on 2026-11-22):

  'permanent'  kept until it is deleted by hand on the server. The state before
               2026-11-22, and the default.
  '24h'        the platform deletes every run at the latest 24 hours after it
               began, with its thumbnails and its chat history. A run kept as a
               favourite stays until the favourite is removed or its course is
               deleted. The privacy page then says that generated content and
               its metadata are kept for at most 24 hours, so the same deadline
               holds for the other records of what a group did: Together's
               dialogs (resona_journal), the summaries of documents a group
               brought into Flow (scene_document_space), the apparatus Resona
               authored (canvas_graph_export), the Flow boards of places and
               accounts (flow_board_store), and the uploads.
               Resona's notes per device (resona_memory) stay: they connect the
               preparation with the workshop and are capped per device (the
               approved sketch, section "Was bleibt").

What decides is the setting at the START of a record, not at the sweep. A store
stamps a new record with `stamp` while '24h' is in force, and the sweep deletes
stamped records only. A run from before the switch carries no stamp and stays:
deleting it on save could not be undone, and the approved sketch keeps it. A
stamp also outlives a switch back to 'permanent': the record was made while the
privacy page promised its deletion.

The sweep starts every SWEEP_EVERY_S on a thread of its own (server.py),
counted from the start of the last pass. A stamp names a time two intervals
before the 24 hours are up, so the pass that finds a record due has begun, and
done its work, before they are. While the server is down nothing is deleted;
the pass at its start takes what fell due meanwhile. A run's date folder
carries a marker while it holds stamped runs, so the sweep reads those folders
and not the sixteen thousand runs of the permanent store.

The sweep counts on one server process per store: the favourites it spares
are held by a lock of this process (favorites_store.editing).

The uploads and the scratch of readings carry no stamp: they are deleted by
age while '24h' is in force. Before that they lived until ComfyUI's next start,
which empties them (2_start_comfyui.sh).

The recordings of the voice station (parrot_service) go the same way; their
own hour holds only when a next recording comes.

Under either setting the sweep also takes out of ComfyUI what the end of a run
could not (comfyui_ws_client.clear_leftovers).

`loggable` is what a log line may carry of a participant's text: the text while
'permanent' is in force, its kind and length while '24h' is. The journal of the
server holds more than 24 hours.
"""

from __future__ import annotations

import json
import logging
import os
import re
import shutil
import threading
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Iterable, List, Optional, Set, Tuple

import config

logger = logging.getLogger(__name__)

RETENTION_PERMANENT = "permanent"
RETENTION_24H = "24h"
RETENTION_VALUES = (RETENTION_PERMANENT, RETENTION_24H)

SWEEP_EVERY_S = 600
HOLD = timedelta(hours=24) - timedelta(seconds=2 * SWEEP_EVERY_S)

# In a date folder of the run store while it holds runs stamped for deletion.
DATE_MARKER = ".retention_24h"
_DATE_RE = re.compile(r"20\d\d-\d\d-\d\d")

_SWEEP_LOCK = threading.Lock()


# ---------------------------------------------------------------------------
# The setting
# ---------------------------------------------------------------------------

def current() -> str:
    """The retention in force. A value the settings route would not have
    saved (a hand-edited user_settings.json) deletes nothing: deletion cannot
    be undone. It is logged as the error it is."""
    value = config.RESEARCH_DATA_RETENTION
    if value in RETENTION_VALUES:
        return value
    logger.error(f"[RETENTION] RESEARCH_DATA_RETENTION={value!r} is none of {RETENTION_VALUES}; "
                 f"nothing is stamped for deletion")
    return RETENTION_PERMANENT


def in_force() -> bool:
    """Whether new records are kept for at most 24 hours."""
    return current() == RETENTION_24H


def stamp(record: dict, now: Optional[datetime] = None) -> bool:
    """Stamp a new record for deletion while '24h' is in force. `record` is
    the dict the store is about to write; the stamp goes in under
    'retention'. Returns whether it was stamped."""
    if not in_force():
        return False
    now = now or datetime.now(timezone.utc)
    record["retention"] = {
        "policy": RETENTION_24H,
        "delete_after": (now + HOLD).isoformat(),
    }
    return True


def stamp_run(metadata: dict, run_folder: Path, now: Optional[datetime] = None) -> bool:
    """Stamp a new run, and mark its date folder for the sweep. The run folder
    is <store>/<date>/<device>/<run>. Call before the metadata is first
    written."""
    if not stamp(metadata, now):
        return False
    day = Path(run_folder).parent.parent
    if not _DATE_RE.fullmatch(day.name):
        logger.error(f"[RETENTION] {run_folder} lies in no date folder; the sweep will not find it")
        return True
    try:
        (day / DATE_MARKER).touch()
    except OSError as e:
        logger.error(f"[RETENTION] the date folder {day.name} could not be marked, "
                     f"its runs will not be deleted: {e}")
    return True


def _due(record: object, now: datetime) -> Optional[bool]:
    """None for a record without a stamp, else whether its time is up. A stamp
    that cannot be read keeps the record: deletion cannot be undone."""
    if not isinstance(record, dict):
        return None
    retention = record.get("retention")
    if not isinstance(retention, dict) or retention.get("policy") != RETENTION_24H:
        return None
    try:
        delete_after = datetime.fromisoformat(str(retention.get("delete_after")))
    except ValueError:
        logger.error(f"[RETENTION] unreadable stamp {retention!r}; the record is kept")
        return False
    if delete_after.tzinfo is None:
        delete_after = delete_after.replace(tzinfo=timezone.utc)
    return delete_after <= now


def ends_soon(record: object, now: Optional[datetime] = None) -> bool:
    """Whether a stamped record's time is up within two passes of the sweep.
    A run continued now could be deleted under the generation that writes
    into it; it is not continued."""
    now = now or datetime.now(timezone.utc)
    return bool(_due(record, now + timedelta(seconds=2 * SWEEP_EVERY_S)))


def _read_json(path: Path) -> Optional[object]:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return None
    except (OSError, ValueError) as e:
        logger.warning(f"[RETENTION] {path} could not be read: {e}")
        return None


# ---------------------------------------------------------------------------
# Log lines
# ---------------------------------------------------------------------------

def loggable(text: object, kind: str = "text", limit: Optional[int] = None) -> str:
    """What a log line may carry of a participant's text. While 'permanent' is
    in force: the text, cut at `limit` where the line cut it before. While
    '24h' is: its kind and length."""
    if text is None:
        return "None"
    if not isinstance(text, str):
        text = str(text)
    if in_force():
        return f"<{kind}, {len(text)} chars>"
    return text[:limit] if limit is not None else text


# ---------------------------------------------------------------------------
# The sweep
# ---------------------------------------------------------------------------

def _kept_run_ids() -> Set[str]:
    """The runs a favourite keeps, read while the favourites store is held. An
    output of a Canvas run, `<canvas run>__<node>`, keeps the Canvas run as
    well: its board is the workflow.json that run recorded. Raises when the
    store cannot be read, and the sweep then deletes no run."""
    from my_app.services import favorites_store
    data = favorites_store.load_favorites_strict()
    kept: Set[str] = set()
    for fav in data["favorites"]:
        run_id = fav.get("run_id") if isinstance(fav, dict) else None
        if isinstance(run_id, str) and run_id:
            kept.add(run_id)
            if "__" in run_id:
                kept.add(run_id.split("__", 1)[0])
    return kept


def _protected_days() -> Set[str]:
    """Today's and yesterday's date folder: runs are begun there, and a marker
    removed there could miss a run being stamped that moment."""
    today = datetime.now()
    return {today.strftime("%Y-%m-%d"), (today - timedelta(days=1)).strftime("%Y-%m-%d")}


def _due_runs(store: Path, now: datetime) -> List[Tuple[str, Path]]:
    """The stamped runs whose time is up, as (run_id, run folder). A marker
    whose folder holds no stamped run any more is removed."""
    due: List[Tuple[str, Path]] = []
    protected = _protected_days()
    for marker in sorted(store.glob(f"20??-??-??/{DATE_MARKER}")):
        day = marker.parent
        stamped = 0
        for meta_path in day.glob("*/*/metadata.json"):
            record = _read_json(meta_path)
            if record is None and meta_path.exists():
                stamped += 1  # unreadable: kept, and the marker with it
                continue
            verdict = _due(record, now)
            if verdict is None:
                continue
            stamped += 1
            if verdict:
                due.append((str(record.get("run_id") or meta_path.parent.name), meta_path.parent))
        if stamped == 0 and day.name not in protected:
            try:
                marker.unlink()
            except FileNotFoundError:
                pass
            except OSError as e:
                logger.warning(f"[RETENTION] marker of {day.name} could not be removed: {e}")
            for left in (*day.iterdir(), day):  # devices whose runs were all stopped
                try:
                    left.rmdir()  # only when nothing else is left in it
                except OSError:
                    pass
    return due


def _forget_cached(run_id: str) -> None:
    """The loaded copies of a deleted run, which would otherwise answer for it
    for the life of the process: its recorder, and the events of a finished
    Canvas run (canvas_run_service._JOBS, read by the events and status
    routes)."""
    from my_app.services import pipeline_recorder
    pipeline_recorder._active_recorders.pop(run_id, None)
    try:
        from my_app.services.canvas_recorder import cleanup_canvas_recorder
        cleanup_canvas_recorder(run_id)
    except Exception as e:
        logger.warning(f"[RETENTION] the Canvas recorder of {run_id} could not be dropped: {e}")
    try:
        from my_app.services import canvas_run_service
        with canvas_run_service._JOBS_COND:
            job = canvas_run_service._JOBS.get(run_id)
            if job is not None and job.get("state") not in ("starting", "running"):
                del canvas_run_service._JOBS[run_id]
    except Exception as e:
        logger.warning(f"[RETENTION] the Canvas events of {run_id} could not be dropped: {e}")


def _delete_run_folder(folder: Path) -> None:
    """Everything in the run folder, its metadata last: a deletion that fails
    half-way leaves the metadata, by which the next pass finds the run again."""
    for _ in range(3):
        rest = [entry for entry in folder.iterdir() if entry.name != "metadata.json"]
        if not rest:
            break
        for entry in rest:
            if entry.is_dir() and not entry.is_symlink():
                shutil.rmtree(entry)
            else:
                entry.unlink(missing_ok=True)
    else:
        raise OSError(f"{folder} is still being written into")
    (folder / "metadata.json").unlink(missing_ok=True)
    folder.rmdir()


def discard_run(run_id: str, folder: Path) -> None:
    """A run that was stopped goes at once, whatever the retention says: its
    folder, its loaded copies and its miniatures. Only for a run nobody was
    shown, so that no favourite can hold it (pipeline_recorder.take_back). The
    folder of the device stays, since its next run may begin at this moment;
    `_due_runs` clears it with the day."""
    if folder.name != run_id:
        raise ValueError(f"{folder} is not the folder of the run {run_id!r}")
    try:
        _delete_run_folder(folder)
    except FileNotFoundError:
        pass
    finally:
        _forget_cached(run_id)
    _drop_thumbnails([run_id])


def _drop_thumbnails(run_ids: Iterable[str]) -> int:
    """Every cached miniature of these runs: thumbnails.cached_thumbnail names
    them `<run>_<index>` or `<run>`, then size and build."""
    from my_app.services.thumbnails import THUMBNAIL_CACHE_DIR
    stems = {re.sub(r"[^A-Za-z0-9_.-]", "_", r) for r in run_ids}
    if not stems:
        return 0
    rest = re.compile(r"(?:_\d+)?_\d+_b\d+\.jpg")
    dropped = 0
    try:
        entries = list(os.scandir(THUMBNAIL_CACHE_DIR))
    except FileNotFoundError:
        return 0
    except OSError as e:
        logger.warning(f"[RETENTION] the thumbnail cache could not be read: {e}")
        return 0
    for entry in entries:
        name = entry.name
        for stem in stems:
            if name.startswith(stem + "_") and rest.fullmatch(name[len(stem):]):
                try:
                    os.unlink(entry.path)
                    dropped += 1
                except FileNotFoundError:
                    pass
                except OSError as e:
                    logger.warning(f"[RETENTION] thumbnail {name} could not be deleted: {e}")
                break
    return dropped


# The runs deleted by the last pass. Their thumbnails are dropped again by the
# next one: a miniature being built from a run while it was deleted is written
# after the first drop.
_LAST_DELETED: List[str] = []


def sweep_runs(store: Optional[Path] = None, now: Optional[datetime] = None) -> int:
    """Delete the stamped runs whose time is up and that no favourite keeps.
    For each run the favourites store is held from reading it to the run's
    deletion, so a star set meanwhile waits and then finds its run gone
    (favorites_routes.add_favorite); between two runs it is free. Returns the
    number of runs deleted."""
    global _LAST_DELETED
    from my_app.services import favorites_store
    store = Path(store or config.JSON_STORAGE_DIR)
    now = now or datetime.now(timezone.utc)
    before, _LAST_DELETED = _LAST_DELETED, []
    if before:
        _drop_thumbnails(before)
    due = _due_runs(store, now)
    if not due:
        return 0
    deleted: List[str] = []
    for run_id, folder in due:
        with favorites_store.editing():
            try:
                kept = _kept_run_ids()
            except Exception as e:
                logger.error(f"[RETENTION] the favourites could not be read, no further run "
                             f"is deleted: {e}")
                break
            if run_id in kept:
                continue
            try:
                _delete_run_folder(folder)
            except FileNotFoundError:
                pass
            except OSError as e:
                logger.error(f"[RETENTION] run {run_id} could not be deleted completely: {e}")
                _forget_cached(run_id)
                continue
            _forget_cached(run_id)
        deleted.append(run_id)
        try:
            folder.parent.rmdir()  # the device folder, when this was its last run
        except OSError:
            pass
    _drop_thumbnails(deleted)
    _LAST_DELETED = deleted
    if deleted:
        logger.info(f"[RETENTION] {len(deleted)} run(s) deleted, 24 hours after they began")
    return len(deleted)


def sweep_journals(now: Optional[datetime] = None) -> int:
    """Delete the stamped Together dialogs whose time is up, each with the
    document space of its session (as resona_routes.journal_delete does)."""
    from my_app.services import resona_journal, scene_document_space
    now = now or datetime.now(timezone.utc)
    deleted = 0
    for meta_path in sorted(Path(resona_journal.STORAGE_DIR).glob("*.meta.json")):
        meta = _read_json(meta_path)
        if not _due(meta, now):
            continue
        journal_id = str(meta.get("journal_id") or meta_path.name[: -len(".meta.json")])
        try:
            scene_document_space.delete_journal_space(journal_id)
            if resona_journal.delete(journal_id):
                deleted += 1
        except OSError as e:
            logger.error(f"[RETENTION] dialog {journal_id} could not be deleted: {e}")
    if deleted:
        logger.info(f"[RETENTION] {deleted} Together dialog(s) deleted, 24 hours after they began")
    return deleted


def sweep_documents(now: Optional[datetime] = None) -> int:
    """Delete the stamped document summaries whose time is up."""
    from my_app.services import scene_document_space
    now = now or datetime.now(timezone.utc)
    deleted = 0
    for doc_json in sorted(Path(scene_document_space.SCENE_DOCUMENTS_DIR).glob("*/*/document.json")):
        if _due(_read_json(doc_json), now):
            doc_dir = doc_json.parent
            try:
                if scene_document_space.delete_document(doc_dir.parent.name, doc_dir.name):
                    deleted += 1
            except OSError as e:
                logger.error(f"[RETENTION] document {doc_dir.name} could not be deleted: {e}")
    return deleted


def sweep_boards(now: Optional[datetime] = None) -> int:
    """Delete the stamped Flow boards whose time is up, with their pictures."""
    from my_app.services import flow_board_store
    return flow_board_store.sweep(now)


def sweep_apparatus(now: Optional[datetime] = None) -> int:
    """Delete the stamped apparatus records whose time is up. An accepted one
    carries the stamp in its provenance, a refused one at the top."""
    from my_app.services import canvas_graph_export
    now = now or datetime.now(timezone.utc)
    deleted = 0
    for directory in (canvas_graph_export.EXPORT_DIR, canvas_graph_export.REJECTED_DIR):
        for path in sorted(Path(directory).glob("*.json")):
            body = _read_json(path)
            if not isinstance(body, dict):
                continue
            record = body.get("resona") if isinstance(body.get("resona"), dict) else body
            if _due(record, now):
                try:
                    path.unlink()
                    deleted += 1
                except FileNotFoundError:
                    pass
                except OSError as e:
                    logger.error(f"[RETENTION] {path.name} could not be deleted: {e}")
    return deleted


def sweep_scratch(now: Optional[float] = None) -> int:
    """While '24h' is in force: the uploads, the scratch of readings and the
    voice station's recordings older than the hold. They carry no stamp of
    their own."""
    if not in_force():
        return 0
    from my_app.services import parrot_service
    cutoff = (now if now is not None else time.time()) - HOLD.total_seconds()
    deleted = 0
    for directory in (Path(config.UPLOADS_TMP_DIR), Path(config.ANALYSIS_TMP_DIR),
                      Path(parrot_service.staging_root())):
        if not directory.exists():
            continue
        for path in directory.rglob("*"):
            try:
                if path.is_file() and path.stat().st_mtime < cutoff:
                    path.unlink()
                    deleted += 1
            except FileNotFoundError:
                pass
            except OSError as e:
                logger.warning(f"[RETENTION] {path} could not be deleted: {e}")
    return deleted


def sweep_comfyui() -> int:
    """Under either setting: what the end of a run left in ComfyUI."""
    from my_app.services.comfyui_ws_client import clear_leftovers
    return clear_leftovers()


def sweep() -> None:
    """One pass over every store. A store that fails is logged and the others
    are swept all the same."""
    with _SWEEP_LOCK:
        for name, step in (("runs", sweep_runs), ("dialogs", sweep_journals),
                           ("document summaries", sweep_documents),
                           ("apparatus records", sweep_apparatus),
                           ("Flow boards", sweep_boards),
                           ("uploads", sweep_scratch),
                           ("ComfyUI leftovers", sweep_comfyui)):
            try:
                step()
            except Exception:
                logger.exception(f"[RETENTION] the sweep of the {name} failed")


def sweep_in_background() -> threading.Thread:
    """`sweep` now and every SWEEP_EVERY_S counted from the start of the last
    pass, on a daemon thread."""
    def loop():
        while True:
            began = time.monotonic()
            sweep()
            time.sleep(max(0.0, SWEEP_EVERY_S - (time.monotonic() - began)))

    thread = threading.Thread(target=loop, name="research-retention-sweep", daemon=True)
    thread.start()
    return thread
