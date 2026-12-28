"""Forschungsdaten-Aufbewahrung (my_app/services/research_retention.py).

What the approved sketch of 2026-11-22 promises for 'max. 24 h': every run is
deleted at the latest 24 hours after it began, a run kept as a favourite stays,
runs from before the switch stay, and the log carries kind and length instead
of the text. And in either setting: what a run left in ComfyUI goes once the
platform has fetched it.
"""
import asyncio
import json
import os
import shutil
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

import config
from my_app.services import research_retention as rr


@pytest.fixture
def store(tmp_path, monkeypatch):
    runs = tmp_path / "json"
    runs.mkdir()
    monkeypatch.setattr(config, "JSON_STORAGE_DIR", runs)
    thumbs = tmp_path / "thumbs"
    thumbs.mkdir()
    import my_app.services.thumbnails as thumbnails
    monkeypatch.setattr(thumbnails, "THUMBNAIL_CACHE_DIR", thumbs)
    return runs


def _set(monkeypatch, value):
    monkeypatch.setattr(config, "RESEARCH_DATA_RETENTION", value)


def _run(store: Path, day: str, run_id: str, stamped_at=None, device="dev_a") -> Path:
    """A run folder as the recorders write it, stamped at `stamped_at` (UTC)
    or unstamped."""
    folder = store / day / device / run_id
    (folder / "final").mkdir(parents=True)
    metadata = {"run_id": run_id, "entities": []}
    if stamped_at is not None:
        assert rr.stamp_run(metadata, folder, now=stamped_at)
    (folder / "metadata.json").write_text(json.dumps(metadata))
    return folder


def _favourites(store: Path, *run_ids):
    (store / "favorites.json").write_text(json.dumps(
        {"favorites": [{"run_id": r, "media_type": "image"} for r in run_ids]}))


LONG_AGO = datetime.now(timezone.utc) - timedelta(days=2)
OLD_DAY = (datetime.now() - timedelta(days=5)).strftime("%Y-%m-%d")


# --- the setting --------------------------------------------------------------

def test_permanent_stamps_nothing(monkeypatch):
    _set(monkeypatch, "permanent")
    record = {}
    assert rr.stamp(record) is False
    assert "retention" not in record


def test_24h_stamps_a_time_before_the_24_hours_are_up(monkeypatch):
    _set(monkeypatch, "24h")
    now = datetime(2026, 11, 22, 12, 0, tzinfo=timezone.utc)
    record = {}
    assert rr.stamp(record, now=now)
    due = datetime.fromisoformat(record["retention"]["delete_after"])
    assert record["retention"]["policy"] == "24h"
    # A pass starts every SWEEP_EVERY_S; the pass that finds the run due has
    # begun, and done its work, by start + 24 h.
    assert due + timedelta(seconds=2 * rr.SWEEP_EVERY_S) == now + timedelta(hours=24)


def test_an_unknown_value_deletes_nothing(monkeypatch):
    _set(monkeypatch, "forever-ish")
    record = {}
    assert rr.stamp(record) is False
    assert rr.current() == "permanent"


def test_the_settings_default_is_permanent():
    assert config._SETTINGS_DEFAULTS["RESEARCH_DATA_RETENTION"] == "permanent"


# --- runs -----------------------------------------------------------------------

def test_a_due_run_is_deleted_and_an_unstamped_one_stays(store, monkeypatch):
    _set(monkeypatch, "24h")
    due = _run(store, OLD_DAY, "run_due", stamped_at=LONG_AGO)
    old = _run(store, OLD_DAY, "run_before_the_switch")
    assert rr.sweep_runs() == 1
    assert not due.exists()
    assert old.exists()


def test_a_stamp_outlives_a_switch_back_to_permanent(store, monkeypatch):
    _set(monkeypatch, "24h")
    due = _run(store, OLD_DAY, "run_due", stamped_at=LONG_AGO)
    _set(monkeypatch, "permanent")
    assert rr.sweep_runs() == 1
    assert not due.exists()


def test_a_run_not_yet_due_stays(store, monkeypatch):
    _set(monkeypatch, "24h")
    fresh = _run(store, OLD_DAY, "run_fresh", stamped_at=datetime.now(timezone.utc))
    assert rr.sweep_runs() == 0
    assert fresh.exists()


def test_a_favourite_keeps_its_run_and_its_canvas_run(store, monkeypatch):
    _set(monkeypatch, "24h")
    kept = _run(store, OLD_DAY, "run_kept", stamped_at=LONG_AGO)
    parent = _run(store, OLD_DAY, "run_canvas", stamped_at=LONG_AGO)
    child = _run(store, OLD_DAY, "run_canvas__node3", stamped_at=LONG_AGO)
    gone = _run(store, OLD_DAY, "run_gone", stamped_at=LONG_AGO)
    _favourites(store, "run_kept", "run_canvas__node3")
    assert rr.sweep_runs() == 1
    assert kept.exists() and parent.exists() and child.exists()
    assert not gone.exists()


def test_a_star_set_between_two_deletions_keeps_its_run(store, monkeypatch):
    """The favourites are read again for every run, and the store is free
    between two of them."""
    _set(monkeypatch, "24h")
    first = _run(store, OLD_DAY, "run_a", stamped_at=LONG_AGO)
    second = _run(store, OLD_DAY, "run_b", stamped_at=LONG_AGO)
    real = rr._delete_run_folder

    def deleting(folder):
        real(folder)
        _favourites(store, "run_b" if folder.name == "run_a" else "run_a")

    monkeypatch.setattr(rr, "_delete_run_folder", deleting)
    assert rr.sweep_runs() == 1
    assert first.exists() != second.exists()


def test_a_removed_favourite_lets_its_run_go(store, monkeypatch):
    _set(monkeypatch, "24h")
    kept = _run(store, OLD_DAY, "run_kept", stamped_at=LONG_AGO)
    _favourites(store, "run_kept")
    assert rr.sweep_runs() == 0
    _favourites(store)
    assert rr.sweep_runs() == 1
    assert not kept.exists()


def test_unreadable_favourites_delete_no_run(store, monkeypatch):
    _set(monkeypatch, "24h")
    due = _run(store, OLD_DAY, "run_due", stamped_at=LONG_AGO)
    (store / "favorites.json").write_text("{ not json")
    assert rr.sweep_runs() == 0
    assert due.exists()


def test_the_deleted_run_leaves_no_cached_copy_and_no_thumbnail(store, monkeypatch):
    _set(monkeypatch, "24h")
    import my_app.services.pipeline_recorder as pr
    import my_app.services.thumbnails as thumbnails
    _run(store, OLD_DAY, "run_due", stamped_at=LONG_AGO)
    pr._active_recorders["run_due"] = object()
    cache = thumbnails.THUMBNAIL_CACHE_DIR
    mine = [cache / "run_due_0_160_b2.jpg", cache / "run_due_512_b2.jpg"]
    theirs = cache / "run_due_more_0_160_b2.jpg"
    for p in mine + [theirs]:
        p.write_bytes(b"x")
    try:
        assert rr.sweep_runs() == 1
        assert "run_due" not in pr._active_recorders
        assert not any(p.exists() for p in mine)
        assert theirs.exists()
    finally:
        pr._active_recorders.pop("run_due", None)


def test_a_star_after_the_sweep_finds_no_run(store, monkeypatch):
    """favorites_routes.add_favorite looks the run up again while it holds the
    store; that lookup must not answer from the loaded copy of a deleted run."""
    _set(monkeypatch, "24h")
    from my_app.services.pipeline_recorder import load_recorder
    _run(store, OLD_DAY, "run_due", stamped_at=LONG_AGO)
    assert load_recorder("run_due", base_path=store) is not None
    assert rr.sweep_runs() == 1
    assert load_recorder("run_due", base_path=store) is None


def test_a_run_deleted_on_disk_is_not_answered_from_the_cache(store):
    """Deleted by another process, or by the sweep between a lookup's read and
    its keeping the copy: the lookup neither answers nor builds the folder up
    again."""
    from my_app.services.pipeline_recorder import load_recorder, _active_recorders
    folder = _run(store, OLD_DAY, "run_gone")
    try:
        assert load_recorder("run_gone", base_path=store) is not None
        shutil.rmtree(folder)
        assert load_recorder("run_gone", base_path=store) is None
        assert "run_gone" not in _active_recorders
        assert not folder.exists()
    finally:
        _active_recorders.pop("run_gone", None)


def test_a_run_whose_deletion_fails_is_found_again(store, monkeypatch):
    _set(monkeypatch, "24h")
    monkeypatch.setattr(rr, "_LAST_DELETED", [])
    folder = _run(store, OLD_DAY, "run_due", stamped_at=LONG_AGO)
    (folder / "final" / "x.png").write_bytes(b"x")
    real_rmtree = shutil.rmtree

    def refused(path, *args, **kwargs):
        raise PermissionError("busy")

    monkeypatch.setattr(rr.shutil, "rmtree", refused)
    assert rr.sweep_runs() == 0
    assert (folder / "metadata.json").exists()
    monkeypatch.setattr(rr.shutil, "rmtree", real_rmtree)
    assert rr.sweep_runs() == 1
    assert not folder.exists()


def test_a_thumbnail_written_after_the_deletion_goes_with_the_next_pass(store, monkeypatch):
    _set(monkeypatch, "24h")
    monkeypatch.setattr(rr, "_LAST_DELETED", [])
    import my_app.services.thumbnails as thumbnails
    _run(store, OLD_DAY, "run_due", stamped_at=LONG_AGO)
    assert rr.sweep_runs() == 1
    late = thumbnails.THUMBNAIL_CACHE_DIR / "run_due_0_160_b2.jpg"
    late.write_bytes(b"x")
    rr.sweep_runs()
    assert not late.exists()


def test_the_marker_goes_with_the_last_stamped_run(store, monkeypatch):
    _set(monkeypatch, "24h")
    _run(store, OLD_DAY, "run_due", stamped_at=LONG_AGO)
    marker = store / OLD_DAY / rr.DATE_MARKER
    assert marker.exists()
    rr.sweep_runs()
    rr.sweep_runs()
    assert not marker.exists()


def test_a_stopped_run_goes_and_its_device_folder_with_the_day(store, monkeypatch):
    _set(monkeypatch, "24h")
    run = _run(store, OLD_DAY, "run_stopped", stamped_at=datetime.now(timezone.utc))
    beside = _run(store, OLD_DAY, "run_beside", stamped_at=LONG_AGO, device="dev_b")
    with pytest.raises(ValueError):
        rr.discard_run("run_stopped", run.parent)
    rr.discard_run("run_stopped", run)
    assert not run.exists() and run.parent.is_dir() and beside.is_dir()
    rr.sweep_runs()
    rr.sweep_runs()
    assert not (store / OLD_DAY).exists()


def test_the_sweep_reads_only_marked_days(store, monkeypatch):
    _set(monkeypatch, "24h")
    folder = _run(store, OLD_DAY, "run_due", stamped_at=LONG_AGO)
    (store / OLD_DAY / rr.DATE_MARKER).unlink()
    assert rr.sweep_runs() == 0
    assert folder.exists()


def test_the_recorders_stamp_a_new_run(store, monkeypatch):
    _set(monkeypatch, "24h")
    from my_app.services.pipeline_recorder import LivePipelineRecorder
    recorder = LivePipelineRecorder("run_new", "dada", "kids", device_id="dev_x", base_path=store)
    written = json.loads((recorder.run_folder / "metadata.json").read_text())
    assert written["retention"]["policy"] == "24h"
    assert (recorder.run_folder.parent.parent / rr.DATE_MARKER).exists()


def test_the_recorders_stamp_nothing_under_permanent(store, monkeypatch):
    _set(monkeypatch, "permanent")
    from my_app.services.pipeline_recorder import LivePipelineRecorder
    recorder = LivePipelineRecorder("run_new", "dada", "kids", device_id="dev_x", base_path=store)
    written = json.loads((recorder.run_folder / "metadata.json").read_text())
    assert "retention" not in written
    assert not (recorder.run_folder.parent.parent / rr.DATE_MARKER).exists()


# --- dialogs, document summaries, apparatus, uploads ---------------------------------

def test_a_due_dialog_goes_with_its_documents(tmp_path, monkeypatch):
    from my_app.services import resona_journal, scene_document_space
    monkeypatch.setattr(resona_journal, "STORAGE_DIR", tmp_path / "journal")
    monkeypatch.setattr(scene_document_space, "SCENE_DOCUMENTS_DIR", tmp_path / "docs")
    _set(monkeypatch, "24h")
    resona_journal.ensure("dev-due")
    _set(monkeypatch, "permanent")
    resona_journal.ensure("dev-old")
    meta_path = tmp_path / "journal" / "dev-due.meta.json"
    meta = json.loads(meta_path.read_text())
    meta["retention"]["delete_after"] = LONG_AGO.isoformat()
    meta_path.write_text(json.dumps(meta))
    (tmp_path / "docs" / "dev-due" / "doc1").mkdir(parents=True)
    assert rr.sweep_journals() == 1
    assert not resona_journal.journal_exists("dev-due")
    assert resona_journal.journal_exists("dev-old")
    assert not (tmp_path / "docs" / "dev-due").exists()


def test_a_summary_taken_into_a_new_session_follows_the_setting_of_now(tmp_path, monkeypatch):
    """A summary stored under '24h' and found again by a session begun under
    'permanent' is that session's own copy, and does not carry the old
    deadline."""
    from my_app.services import scene_document_space, scene_ingest_service as ingest
    monkeypatch.setattr(scene_document_space, "SCENE_DOCUMENTS_DIR", tmp_path / "docs")
    found_meta = {"safety_level": "kids",
                  "retention": {"policy": "24h", "delete_after": LONG_AGO.isoformat()}}
    summary = {"profile": {}, "sections": [], "glossary": []}
    monkeypatch.setattr(ingest.space, "find_summary",
                        lambda *a, **k: (dict(found_meta), summary))
    monkeypatch.setattr(ingest, "_check_summary", lambda s, level: (s, 0))
    _set(monkeypatch, "permanent")
    raw_hash = "ab" * 32
    ingest.take_summary("j2", raw_hash, title="T", lang="de", safety_level="kids")
    doc = tmp_path / "docs" / "j2" / scene_document_space.doc_id_for(raw_hash) / "document.json"
    assert "retention" not in json.loads(doc.read_text())


def test_a_document_that_cannot_be_deleted_stops_no_other(tmp_path, monkeypatch):
    from my_app.services import scene_document_space
    monkeypatch.setattr(scene_document_space, "SCENE_DOCUMENTS_DIR", tmp_path / "docs")
    _set(monkeypatch, "24h")
    for doc_id in ("d1", "d2"):
        scene_document_space.store_document("j1", doc_id, summary={}, meta={"x": 1})
        doc = tmp_path / "docs" / "j1" / doc_id / "document.json"
        meta = json.loads(doc.read_text())
        meta["retention"]["delete_after"] = LONG_AGO.isoformat()
        doc.write_text(json.dumps(meta))
    real = scene_document_space.delete_document

    def failing(journal_id, doc_id):
        if doc_id == "d1":
            raise PermissionError(13, "denied")
        return real(journal_id, doc_id)

    monkeypatch.setattr(scene_document_space, "delete_document", failing)
    assert rr.sweep_documents() == 1
    assert (tmp_path / "docs" / "j1" / "d1").exists()
    assert not (tmp_path / "docs" / "j1" / "d2").exists()


def test_a_due_document_summary_goes(tmp_path, monkeypatch):
    from my_app.services import scene_document_space
    monkeypatch.setattr(scene_document_space, "SCENE_DOCUMENTS_DIR", tmp_path / "docs")
    _set(monkeypatch, "24h")
    scene_document_space.store_document("j1", "d1", summary={}, meta={"x": 1})
    doc = tmp_path / "docs" / "j1" / "d1" / "document.json"
    meta = json.loads(doc.read_text())
    meta["retention"]["delete_after"] = LONG_AGO.isoformat()
    doc.write_text(json.dumps(meta))
    assert rr.sweep_documents() == 1
    assert not doc.parent.exists()


def test_due_apparatus_records_go(tmp_path, monkeypatch):
    from my_app.services import canvas_graph_export as cge
    monkeypatch.setattr(cge, "EXPORT_DIR", tmp_path / "runs")
    monkeypatch.setattr(cge, "REJECTED_DIR", tmp_path / "runs" / "rejected")
    _set(monkeypatch, "24h")
    path = cge.record_rejected("Titel", {"nodes": []}, "refused")
    body = json.loads(path.read_text())
    body["retention"]["delete_after"] = LONG_AGO.isoformat()
    path.write_text(json.dumps(body))
    accepted = tmp_path / "runs" / "a.json"
    accepted.write_text(json.dumps({"resona": {"retention": body["retention"]}}))
    kept = tmp_path / "runs" / "old.json"
    kept.write_text(json.dumps({"resona": {}}))
    assert rr.sweep_apparatus() == 2
    assert not path.exists() and not accepted.exists() and kept.exists()


def test_a_recording_of_the_voice_station_goes_by_age_while_24h_is_set(tmp_path, monkeypatch):
    from my_app.services import parrot_service
    root = tmp_path / "parrot"
    monkeypatch.setattr(parrot_service, "_STAGING_ROOT", str(root))
    monkeypatch.setattr(config, "UPLOADS_TMP_DIR", tmp_path / "uploads")
    monkeypatch.setattr(config, "ANALYSIS_TMP_DIR", tmp_path / "analysis")
    recording = root / "rec1" / "recording.wav"
    recording.parent.mkdir(parents=True)
    recording.write_bytes(b"x")
    old = time.time() - rr.HOLD.total_seconds() - 1
    os.utime(recording, (old, old))
    _set(monkeypatch, "permanent")
    assert rr.sweep_scratch() == 0
    _set(monkeypatch, "24h")
    assert rr.sweep_scratch() == 1
    assert not recording.exists()


def test_uploads_go_by_age_only_while_24h_is_set(tmp_path, monkeypatch):
    uploads = tmp_path / "uploads"
    uploads.mkdir()
    monkeypatch.setattr(config, "UPLOADS_TMP_DIR", uploads)
    monkeypatch.setattr(config, "ANALYSIS_TMP_DIR", tmp_path / "analysis")
    from my_app.services import parrot_service
    monkeypatch.setattr(parrot_service, "_STAGING_ROOT", str(tmp_path / "parrot"))
    old = uploads / "u1.png"
    new = uploads / "u2.png"
    old.write_bytes(b"x")
    new.write_bytes(b"x")
    two_days = time.time() - 2 * 86400
    os.utime(old, (two_days, two_days))
    _set(monkeypatch, "permanent")
    assert rr.sweep_scratch() == 0
    _set(monkeypatch, "24h")
    assert rr.sweep_scratch() == 1
    assert not old.exists() and new.exists()


# --- the log ----------------------------------------------------------------------

def test_loggable_keeps_the_line_under_permanent(monkeypatch):
    _set(monkeypatch, "permanent")
    assert rr.loggable("Ein Hund im Park", "prompt", 7) == "Ein Hun"
    assert rr.loggable("Ein Hund im Park", "prompt") == "Ein Hund im Park"
    assert rr.loggable(None, "prompt") == "None"


def test_loggable_writes_kind_and_length_under_24h(monkeypatch):
    _set(monkeypatch, "24h")
    assert rr.loggable("Ein Hund im Park", "prompt", 7) == "<prompt, 16 chars>"


# --- ComfyUI (HTTP-pure client <-> worker /ai4artsed/cleanup) ----------------------

def _load_worker_cleanup():
    import importlib.util
    mod_path = (
        Path(__file__).resolve().parents[2]
        / "comfyui_nodes"
        / "ai4artsed_comfyui"
        / "_cleanup_routes.py"
    )
    spec = importlib.util.spec_from_file_location("_test_cleanup_routes", mod_path)
    mod = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture
def comfy(tmp_path, monkeypatch):
    for kind in ("input", "output", "temp"):
        (tmp_path / kind).mkdir()
    monkeypatch.setattr(config, "COMFYUI_BASE_PATH", str(tmp_path))
    from my_app.services import comfyui_ws_client as c
    worker_cleanup = _load_worker_cleanup()
    dirs = {kind: str(tmp_path / kind) for kind in ("input", "output", "temp")}

    async def fake_post_worker_cleanup(base_url, payload, headers=None, timeout_s=30.0):
        return worker_cleanup.cleanup(payload, dirs=dirs)

    monkeypatch.setattr(c, "_post_worker_cleanup", fake_post_worker_cleanup)
    monkeypatch.setattr(c, "_INPUTS_UPLOADED", {})
    monkeypatch.setattr(c, "_INPUTS_HELD", {})
    monkeypatch.setattr(c, "_FILE_NODES", set(c._FILE_NODES))
    c.reset_comfyui_ws_clients()
    return tmp_path


@pytest.fixture
def history(monkeypatch):
    """ComfyUI's history as the client asks it: entries by prompt id, and the
    ids it was told to forget."""
    from my_app.services import comfyui_ws_client as c
    entries, forgotten = {}, []

    async def get_history(self, prompt_id):
        return entries.get(prompt_id)

    async def forget_prompt(self, prompt_id):
        forgotten.append(prompt_id)

    monkeypatch.setattr(c.ComfyUIWebSocketClient, "get_history", get_history)
    monkeypatch.setattr(c.ComfyUIWebSocketClient, "forget_prompt", forget_prompt)
    return entries, forgotten


def _result(name):
    return {"9": {"images": [{"filename": name, "subfolder": "", "type": "output"}]}}


def test_results_are_deleted_in_output_and_temp(comfy):
    from my_app.services import comfyui_ws_client as c
    worker_cleanup = _load_worker_cleanup()
    dirs = {kind: str(comfy / kind) for kind in ("input", "output", "temp")}
    (comfy / "output" / "sub").mkdir()
    (comfy / "output" / "sub" / "a.png").write_bytes(b"x")
    (comfy / "temp" / "p.png").write_bytes(b"x")
    outputs = {"9": {"images": [{"filename": "a.png", "subfolder": "sub", "type": "output"},
                                 {"filename": "p.png", "subfolder": "", "type": "temp"}],
                     "text": ["an answer"]}}
    res = worker_cleanup.cleanup({"outputs": c._announced_files(outputs)}, dirs=dirs)
    assert (res["deleted_outputs"], res["outputs_complete"]) == (2, True)
    assert not (comfy / "output" / "sub" / "a.png").exists()
    assert not (comfy / "temp" / "p.png").exists()


def test_a_name_leading_out_of_the_directory_is_left(comfy):
    from my_app.services import comfyui_ws_client as c
    worker_cleanup = _load_worker_cleanup()
    dirs = {kind: str(comfy / kind) for kind in ("input", "output", "temp")}
    (comfy / "secret.txt").write_bytes(b"x")
    outputs = {"9": {"images": [{"filename": "../secret.txt", "subfolder": "", "type": "output"}]}}
    res = worker_cleanup.cleanup({"outputs": c._announced_files(outputs)}, dirs=dirs)
    assert (res["deleted_outputs"], res["outputs_complete"]) == (0, False)
    assert (comfy / "secret.txt").exists()


def test_a_link_is_removed_and_not_what_it_points_to(comfy):
    from my_app.services import comfyui_ws_client as c
    worker_cleanup = _load_worker_cleanup()
    dirs = {kind: str(comfy / kind) for kind in ("input", "output", "temp")}
    (comfy / "output" / "kept.png").write_bytes(b"x")
    (comfy / "output" / "link.png").symlink_to(comfy / "output" / "kept.png")
    res = worker_cleanup.cleanup({"outputs": c._announced_files(_result("link.png"))}, dirs=dirs)
    assert (res["deleted_outputs"], res["outputs_complete"]) == (1, True)
    assert not (comfy / "output" / "link.png").is_symlink()
    assert (comfy / "output" / "kept.png").exists()


def test_client_performs_no_direct_filesystem_access_and_keeps_entry_when_worker_cleanup_unreachable(comfy, history, monkeypatch):
    """HTTP-pure contract: when the worker's `/ai4artsed/cleanup` endpoint is
    unreachable, the client touches no local directory and keeps the history
    entry so `clear_leftovers` retries once the worker answers."""
    from my_app.services import comfyui_ws_client as c
    entries, forgotten = history
    (comfy / "output" / "r.png").write_bytes(b"x")

    async def unreachable(base_url, payload, headers=None, timeout_s=30.0):
        return None

    monkeypatch.setattr(c, "_post_worker_cleanup", unreachable)
    client = c.ComfyUIWebSocketClient("http://comfy.test")
    asyncio.run(client._clear_after_run({"prompt_id": "p-net", "outputs": _result("r.png")}))
    assert (comfy / "output" / "r.png").exists()
    assert forgotten == []


def test_a_result_older_than_the_run_is_not_deleted_by_worker_cleanup(comfy):
    """A file older than `after - MTIME_SLACK_S` is not deleted by the worker."""
    from my_app.services import comfyui_ws_client as c
    worker_cleanup = _load_worker_cleanup()
    dirs = {kind: str(comfy / kind) for kind in ("input", "output", "temp")}
    path = comfy / "output" / "r.png"
    path.write_bytes(b"x")
    old = time.time() - 100
    os.utime(path, (old, old))
    res = worker_cleanup.cleanup(
        {"outputs": c._announced_files(_result("r.png")), "after": time.time()},
        dirs=dirs,
    )
    assert res["deleted_outputs"] == 0
    assert res["outputs_complete"] is True
    assert path.exists()


def test_an_upload_records_node_scoped_input_tracking(comfy, monkeypatch):
    from my_app.services import comfyui_ws_client as c
    stored = []

    class _Response:
        status = 200

        async def json(self):
            return {"name": stored[0], "subfolder": "", "type": "input"}

        async def __aenter__(self):
            return self

        async def __aexit__(self, *a):
            return False

    class _Session:
        def __init__(self, *a, **kw):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *a):
            return False

        def post(self, url, **kw):
            (_u, name) = next(iter(c._INPUTS_UPLOADED))
            (comfy / "input" / name).write_bytes(b"x")
            stored.append(name)
            return _Response()

    monkeypatch.setattr(c.aiohttp, "ClientSession", _Session)
    name = asyncio.run(c.ComfyUIWebSocketClient("http://comfy.test").upload_file(b"x", "pic.png"))
    assert name == stored[0]
    assert ("http://comfy.test", name) in c._INPUTS_UPLOADED


def test_the_sweep_clears_leftovers_over_worker_http(comfy, monkeypatch):
    """After a restart of the DevServer alone, nothing of this process has
    run yet; the leftovers of the runs before it go via `/ai4artsed/cleanup`."""
    from my_app.services import comfyui_ws_client as c
    now = time.time()
    path = comfy / "output" / "left.png"
    path.write_bytes(b"x")
    written = now - 3601
    os.utime(path, (written, written))
    history = {"p-left": _entry(True, 3600, _result("left.png"), now)}
    deleted = []

    async def fetch(base_url):
        return history

    async def delete(base_url, ids):
        deleted.extend(ids)

    monkeypatch.setattr(c, "_fetch_history", fetch)
    monkeypatch.setattr(c, "_delete_history", delete)
    assert c.clear_leftovers(now=now) == 1
    assert not path.exists()
    assert deleted == ["p-left"]


def test_an_input_that_cannot_be_read_stops_not_the_others(comfy, monkeypatch):
    from my_app.services import comfyui_ws_client as c
    worker_cleanup = _load_worker_cleanup()
    now = time.time()
    late = comfy / "input" / c.upload_name("late.png")
    late.write_bytes(b"x")
    old = now - c.INPUT_UNCLAIMED_S - 1
    os.utime(late, (old, old))
    real_scandir = os.scandir

    class _Unreadable:
        name = c.upload_name("locked.png")
        path = str(comfy / "input" / name)

        def stat(self, follow_symlinks=True):
            raise PermissionError(13, "denied")

    monkeypatch.setattr(worker_cleanup.os, "scandir", lambda path: [_Unreadable(), *real_scandir(path)])
    res = worker_cleanup.cleanup(
        {"sweep_unclaimed_inputs": {"older_than_s": c.INPUT_UNCLAIMED_S, "exclude": [], "now": now}},
        dirs={"input": str(comfy / "input")},
    )
    assert res["swept_inputs"] == 1
    assert not late.exists()


def test_only_the_client_takes_a_prompt_out_of_the_history():
    """A caller's own deletion after submit_and_track would forget an entry
    whose files are still there, where no sweep finds them again."""
    root = Path(__file__).resolve().parents[1]
    callers = []
    for folder in ("my_app", "schemas"):
        for path in (root / folder).rglob("*.py"):
            text = path.read_text(encoding="utf-8")
            if ".forget_prompt(" in text.replace("generation_abort.forget_prompt(", ""):
                callers.append(path.name)
    assert callers == ["comfyui_ws_client.py"]


def test_an_input_goes_when_the_last_run_naming_it_ends(comfy, history):
    from my_app.services import comfyui_ws_client as c
    (comfy / "input" / "pic.png").write_bytes(b"x")
    c._INPUTS_UPLOADED[("http://comfy.test", "pic.png")] = time.time()
    workflow = {"1": {"class_type": "LoadImage", "inputs": {"image": "pic.png"}}}
    c._hold_inputs("run-a", workflow, base_url="http://comfy.test")
    c._hold_inputs("run-b", workflow, base_url="http://comfy.test")
    assert ("http://comfy.test", "pic.png") not in c._INPUTS_UPLOADED
    client = c.ComfyUIWebSocketClient("http://comfy.test")
    asyncio.run(client._clear_after_run({"hold": "run-a", "outputs": {}}))
    assert (comfy / "input" / "pic.png").exists()
    asyncio.run(client._clear_after_run({"hold": "run-b", "outputs": {}}))
    assert not (comfy / "input" / "pic.png").exists()


def test_an_upload_no_run_holds_goes_with_the_sweep(comfy, monkeypatch):
    """By what ComfyUI holds, so that a restart of the DevServer loses none:
    the platform's names, older than INPUT_UNCLAIMED_S, not held by a run."""
    from my_app.services import comfyui_ws_client as c

    async def no_history(base_url):
        return {}

    monkeypatch.setattr(c, "_fetch_history", no_history)
    now = time.time()
    old = now - c.INPUT_UNCLAIMED_S - 1
    late, fresh, held = (c.upload_name(n) for n in ("late.png", "fresh.png", "held.png"))
    downloaded = "ai4artsed_run_1795380553023_e4d92c.png"
    for name, mtime in ((late, old), (fresh, now), ("someone_else.png", old),
                        (held, old), (downloaded, old)):
        path = comfy / "input" / name
        path.write_bytes(b"x")
        os.utime(path, (mtime, mtime))
    primary_url = c.get_all_comfyui_ws_clients()[0].base_url
    c._INPUTS_HELD["run-a"] = (primary_url, frozenset({held}))
    assert c.clear_leftovers(now=now) == 1
    assert not (comfy / "input" / late).exists()
    for name in (fresh, "someone_else.png", held, downloaded):
        assert (comfy / "input" / name).exists(), name


def test_every_upload_name_is_one_the_sweep_knows():
    from my_app.services import comfyui_ws_client as c
    for filename in ("pic.png", "mean.npy", "/some/where/rec.wav"):
        name = c.upload_name(filename)
        assert c.UPLOAD_NAME.match(name), name
        assert name.endswith("_" + Path(filename).name)
    assert c.upload_name("a.png") != c.upload_name("a.png")


def _entry(platform, ended_s_ago, outputs=None, now=None):
    now = time.time() if now is None else now
    extra = {"client_id": "x", "create_time": int((now - ended_s_ago - 5) * 1000)}
    if platform:
        extra["ai4artsed_platform"] = True
    return {"prompt": [1, "id", {}, extra, []],
            "status": {"status_str": "success", "completed": True,
                       "messages": [["execution_success",
                                     {"timestamp": int((now - ended_s_ago) * 1000)}]]},
            "outputs": outputs or {}}


def test_a_prompt_the_platform_left_goes_with_the_sweep(comfy, monkeypatch):
    """A run that timed out, lost its answer, or ran through a restart of the
    DevServer: its entry and its files go once it ended LEFTOVER_AFTER_S ago.
    A prompt of someone else's, and one that has just ended, stay."""
    from my_app.services import comfyui_ws_client as c
    now = time.time()
    for name, ended_s_ago in (("left.png", c.LEFTOVER_AFTER_S + 1), ("fresh.png", 5),
                              ("theirs.png", 3600)):
        path = comfy / "output" / name
        path.write_bytes(b"x")
        written = now - ended_s_ago - 1
        os.utime(path, (written, written))
    history = {
        "p-left": _entry(True, c.LEFTOVER_AFTER_S + 1, _result("left.png"), now),
        "p-fresh": _entry(True, 5, _result("fresh.png"), now),
        "p-theirs": _entry(False, 3600, _result("theirs.png"), now),
    }
    deleted = []

    async def fetch(base_url):
        return history

    async def delete(base_url, ids):
        deleted.extend(ids)

    monkeypatch.setattr(c, "_fetch_history", fetch)
    monkeypatch.setattr(c, "_delete_history", delete)
    assert c.clear_leftovers(now=now) == 1
    assert deleted == ["p-left"]
    assert not (comfy / "output" / "left.png").exists()
    assert (comfy / "output" / "fresh.png").exists()
    assert (comfy / "output" / "theirs.png").exists()


def test_a_name_given_again_since_the_run_is_left_to_its_new_file(comfy, monkeypatch):
    """ComfyUI counts names on from what lies in the directory, so the name
    of a deleted result comes again. An entry that outlived its files (a
    restart between the deletion and the forgetting) must not take the new
    file with it; the entry itself goes."""
    from my_app.services import comfyui_ws_client as c
    now = time.time()
    (comfy / "output" / "ComfyUI_00001_.png").write_bytes(b"x")  # written now
    history = {"p-old": _entry(True, 3600, _result("ComfyUI_00001_.png"), now)}
    deleted = []

    async def fetch(base_url):
        return history

    async def delete(base_url, ids):
        deleted.extend(ids)

    monkeypatch.setattr(c, "_fetch_history", fetch)
    monkeypatch.setattr(c, "_delete_history", delete)
    assert c.clear_leftovers(now=now) == 0
    assert (comfy / "output" / "ComfyUI_00001_.png").exists()
    assert deleted == ["p-old"]


def test_an_entry_whose_file_stays_is_kept_for_the_next_pass(comfy, monkeypatch):
    from my_app.services import comfyui_ws_client as c
    now = time.time()
    (comfy / "output" / "r.png").mkdir()  # cannot be unlinked
    written = now - 3601
    os.utime(comfy / "output" / "r.png", (written, written))
    history = {"p-stuck": _entry(True, 3600, _result("r.png"), now)}
    deleted = []

    async def fetch(base_url):
        return history

    async def delete(base_url, ids):
        deleted.extend(ids)

    monkeypatch.setattr(c, "_fetch_history", fetch)
    monkeypatch.setattr(c, "_delete_history", delete)
    c.clear_leftovers(now=now)
    assert deleted == []


def test_every_prompt_of_the_platform_carries_its_key(monkeypatch):
    from my_app.services import comfyui_ws_client as c
    seen = {}

    class _Response:
        status = 200

        async def text(self):
            return '{"prompt_id": "abc"}'

        async def __aenter__(self):
            return self

        async def __aexit__(self, *a):
            return False

    class _Session:
        def __init__(self, *a, **kw):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *a):
            return False

        def post(self, url, **kw):
            seen.update(kw)
            return _Response()

    monkeypatch.setattr(c.aiohttp, "ClientSession", _Session)
    client = c.ComfyUIWebSocketClient(base_url="http://127.0.0.1:1")
    assert asyncio.run(client._submit_workflow({"1": {"class_type": "X"}})) == "abc"
    assert seen["json"]["extra_data"] == {c.PLATFORM_KEY: True}


def test_every_node_that_writes_a_file_carries_the_runs_mark(comfy):
    """ComfyUI would answer an identical node from its cache, announcing the
    file of an earlier run that is deleted by now."""
    from my_app.services import comfyui_ws_client as c
    workflow = {
        "1": {"class_type": "CheckpointLoaderSimple", "inputs": {"ckpt_name": "m.safetensors"}},
        "2": {"class_type": "SaveImage", "inputs": {"filename_prefix": "ComfyUI", "images": ["1", 0]}},
        "3": {"class_type": "ai4artsed_stable_audio", "inputs": {"prompt": "rain"}},
        "4": {"class_type": "ai4artsed_local_llm", "inputs": {"prompt": "hi"}},
    }
    marked = c._mark_for_this_run(workflow, "m1")
    assert marked["2"]["inputs"][c.RUN_MARK] == "m1"
    assert marked["3"]["inputs"][c.RUN_MARK] == "m1"
    assert c.RUN_MARK not in marked["1"]["inputs"]
    assert c.RUN_MARK not in marked["4"]["inputs"]
    assert c.RUN_MARK not in workflow["2"]["inputs"]


def test_a_class_seen_announcing_a_file_is_marked_from_then_on(comfy):
    from my_app.services import comfyui_ws_client as c
    node = {"class_type": "SomeNewSaver", "inputs": {}}
    assert not c._writes_file(node)
    c._learn_file_nodes({"7": "SomeNewSaver"}, {"7": {"audio": [
        {"filename": "a.flac", "subfolder": "", "type": "output"}]}})
    assert c._writes_file(node)


def test_every_platform_node_that_announces_a_file_is_marked():
    from my_app.services import comfyui_ws_client as c
    package = Path(__file__).resolve().parents[2] / "comfyui_nodes" / "ai4artsed_comfyui"
    nodes = sorted(package.glob("ai4artsed_*.py"))
    assert nodes
    for path in nodes:
        text = path.read_text(encoding="utf-8")
        if "announce(" in text and "filename_prefix" not in text:
            assert path.stem in c._FILE_NODES, path.name


def test_the_end_of_a_run_asks_again_where_no_result_was_read(comfy, history):
    from my_app.services import comfyui_ws_client as c
    entries, forgotten = history
    (comfy / "output" / "r.png").write_bytes(b"x")
    entries["p2"] = {"outputs": _result("r.png")}
    trace = {"prompt_id": "p2", "outputs": {}}
    asyncio.run(c.ComfyUIWebSocketClient("http://comfy.test")._clear_after_run(trace))
    assert not (comfy / "output" / "r.png").exists()
    assert forgotten == ["p2"]


def test_the_entry_of_a_run_stays_where_its_files_are_not_all_gone(comfy, history):
    """Forgotten, an entry would leave its files where no sweep finds them."""
    from my_app.services import comfyui_ws_client as c
    entries, forgotten = history
    client = c.ComfyUIWebSocketClient("http://comfy.test")
    # the history does not answer, or the prompt is not in it yet
    asyncio.run(client._clear_after_run({"prompt_id": "p5", "outputs": {}}))
    # a result that cannot be deleted
    (comfy / "output" / "d.png").mkdir()
    asyncio.run(client._clear_after_run({"prompt_id": "p6", "outputs": _result("d.png"),
                                          "submitted_at": time.time() - 5}))
    assert forgotten == []
    entries["p7"] = {"outputs": {"9": {"text": ["an answer"]}}}
    asyncio.run(client._clear_after_run({"prompt_id": "p7", "outputs": {}}))
    assert forgotten == ["p7"]


def test_the_end_of_a_run_leaves_a_file_older_than_the_run(comfy, history):
    """A result ComfyUI announced from its cache under a name another file
    has taken since."""
    from my_app.services import comfyui_ws_client as c
    entries, forgotten = history
    path = comfy / "output" / "ComfyUI_00001_.png"
    path.write_bytes(b"x")
    old = time.time() - 100
    os.utime(path, (old, old))
    trace = {"prompt_id": "p8", "outputs": _result("ComfyUI_00001_.png"),
             "submitted_at": time.time() - 5}
    asyncio.run(c.ComfyUIWebSocketClient("http://comfy.test")._clear_after_run(trace))
    assert path.exists()
    assert forgotten == ["p8"]


def test_the_end_of_a_run_cleans_outputs_over_worker_http(comfy, history):
    from my_app.services import comfyui_ws_client as c
    entries, forgotten = history
    (comfy / "output" / "new.png").write_bytes(b"x")
    trace = {"prompt_id": "p9", "outputs": _result("new.png"), "submitted_at": time.time() - 5}
    asyncio.run(c.ComfyUIWebSocketClient("http://comfy.test")._clear_after_run(trace))
    assert not (comfy / "output" / "new.png").exists()
    assert forgotten == ["p9"]


def test_the_inputs_are_let_go_when_the_clearing_is_cancelled(comfy, monkeypatch):
    from my_app.services import comfyui_ws_client as c
    (comfy / "input" / "ai4artsed_pic.png").write_bytes(b"x")
    c._INPUTS_HELD["run-a"] = ("http://comfy.test", frozenset({"ai4artsed_pic.png"}))

    async def cancelled(self, prompt_id):
        raise asyncio.CancelledError()

    monkeypatch.setattr(c.ComfyUIWebSocketClient, "get_history", cancelled)
    trace = {"prompt_id": "p4", "hold": "run-a"}
    with pytest.raises(asyncio.CancelledError):
        asyncio.run(c.ComfyUIWebSocketClient("http://comfy.test")._clear_after_run(trace))
    assert "run-a" not in c._INPUTS_HELD
    assert not (comfy / "input" / "ai4artsed_pic.png").exists()


def test_an_input_nobody_registered_is_left(comfy, history):
    from my_app.services import comfyui_ws_client as c
    (comfy / "input" / "foreign.png").write_bytes(b"x")
    c._hold_inputs("run-a", {"1": {"inputs": {"image": "foreign.png"}}}, base_url="http://comfy.test")
    asyncio.run(c.ComfyUIWebSocketClient("http://comfy.test")._clear_after_run({"hold": "run-a", "outputs": {}}))
    assert (comfy / "input" / "foreign.png").exists()


def test_the_end_of_a_run_is_cleared_when_closing_the_socket_is_cancelled(monkeypatch):
    import websockets
    from my_app.services import comfyui_ws_client as c
    cleared = []

    class _Connection:
        async def __aenter__(self):
            return object()

        async def __aexit__(self, *a):
            raise asyncio.CancelledError()

    async def submit_then_track(self, *a, trace=None, **kw):
        trace["hold"] = "run-x"
        return "result"

    async def clear_after_run(self, trace):
        cleared.append(dict(trace))

    monkeypatch.setattr(websockets, "connect", lambda *a, **kw: _Connection())
    monkeypatch.setattr(c.ComfyUIWebSocketClient, "_submit_then_track", submit_then_track)
    monkeypatch.setattr(c.ComfyUIWebSocketClient, "_clear_after_run", clear_after_run)
    client = c.ComfyUIWebSocketClient("http://comfy.test")
    with pytest.raises(asyncio.CancelledError):
        asyncio.run(client.submit_and_track({"1": {"class_type": "X", "inputs": {}}}))
    assert cleared == [{"hold": "run-x"}]


def test_an_unreadable_input_directory_does_not_stop_the_history_sweep(comfy, monkeypatch):
    from my_app.services import comfyui_ws_client as c
    worker_cleanup = _load_worker_cleanup()
    now = time.time()
    (comfy / "output" / "left.png").write_bytes(b"x")
    written = now - 3601
    os.utime(comfy / "output" / "left.png", (written, written))
    history = {"p-left": _entry(True, 3600, _result("left.png"), now)}
    deleted = []

    def unreadable(path):
        raise PermissionError(13, "denied")

    async def fetch(base_url):
        return history

    async def delete(base_url, ids):
        deleted.extend(ids)

    monkeypatch.setattr(worker_cleanup.os, "scandir", unreadable)
    monkeypatch.setattr(c, "_fetch_history", fetch)
    monkeypatch.setattr(c, "_delete_history", delete)
    assert c.clear_leftovers(now=now) == 1
    assert not (comfy / "output" / "left.png").exists()
    assert deleted == ["p-left"]


def test_a_dialog_that_cannot_be_deleted_stops_no_other(tmp_path, monkeypatch):
    from my_app.services import resona_journal, scene_document_space
    monkeypatch.setattr(resona_journal, "STORAGE_DIR", tmp_path / "journal")
    monkeypatch.setattr(scene_document_space, "SCENE_DOCUMENTS_DIR", tmp_path / "docs")
    _set(monkeypatch, "24h")
    for journal_id in ("dev-a", "dev-b"):
        resona_journal.ensure(journal_id)
        meta_path = tmp_path / "journal" / f"{journal_id}.meta.json"
        meta = json.loads(meta_path.read_text())
        meta["retention"]["delete_after"] = LONG_AGO.isoformat()
        meta_path.write_text(json.dumps(meta))
    real = scene_document_space.delete_journal_space

    def failing(journal_id):
        if journal_id == "dev-a":
            raise FileNotFoundError("gone meanwhile")
        return real(journal_id)

    monkeypatch.setattr(scene_document_space, "delete_journal_space", failing)
    assert rr.sweep_journals() == 1
    assert resona_journal.journal_exists("dev-a")
    assert not resona_journal.journal_exists("dev-b")


def test_a_run_whose_time_is_nearly_up_is_not_continued(monkeypatch):
    """A generation continuing it could find its folder deleted under it."""
    _set(monkeypatch, "24h")
    now = datetime.now(timezone.utc)
    nearly = {}
    rr.stamp(nearly, now - rr.HOLD + timedelta(seconds=rr.SWEEP_EVERY_S))
    assert rr.ends_soon(nearly, now)
    fresh = {}
    rr.stamp(fresh, now)
    assert not rr.ends_soon(fresh, now)
    assert not rr.ends_soon({}, now)


def test_both_generation_routes_ask_before_continuing_a_run():
    routes = (Path(__file__).resolve().parents[1] / "my_app" / "routes"
              / "schema_pipeline_routes.py").read_text(encoding="utf-8")
    # The same condition also refuses a run the asker may not write into
    # (services/run_scope.py, UCD-591 F1.2).
    assert routes.count("if (has_output or ends_soon(existing_recorder.metadata)\n") == 2
    assert routes.count("if has_output:") == 0


# --- the settings route ---------------------------------------------------------------

def test_the_public_route_names_the_retention(monkeypatch):
    from flask import Flask
    from my_app.routes.settings_routes import settings_bp
    app = Flask(__name__)
    app.register_blueprint(settings_bp)
    _set(monkeypatch, "24h")
    prefix = settings_bp.url_prefix or ""
    answer = app.test_client().get(f"{prefix}/research-retention")
    assert answer.status_code == 200
    assert answer.get_json() == {"retention": "24h"}
