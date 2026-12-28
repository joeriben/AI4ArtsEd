"""
Whose a run is, between the seats and courses of the lab (UCD-591, F1.2).

  1. A run records the scope of the request that made it: account, its stamp,
     role, course, the course's stamp and the place (services/run_scope.py).
  2. A seat reads and changes its own runs. A second seat of the same course
     is answered 403 "Forbidden" on the run's status, media info, picture,
     restore, chat history, its files under /exports/json/, and on keeping it
     as a favourite.
  3. A favourite kept in a course is read by that course: the second seat
     gets the picture, the media info and the restore, and still may not
     write into the run. A seat of another course gets nothing.
  4. The leader of the run's course reads and writes it, the leader of
     another course does not, an admin does.
  5. A run without a scope (made before 2026-11-30) stays readable; a place
     may not write into it, a course leader may.
  6. Stopping and controlling what another seat started is refused with 403:
     the generation stop, the controls of a played text, a canvas batch's
     abort and a canvas run's status and stop, a Parrot recording, a Resona journal,
     a scene ingest job and a scene document.
  7. /exports/json/ serves no file at the root of a run folder
     (metadata.json, chat_history.json), to its creator neither; a file in
     final/ goes to the creator and not to another seat.

The Lab DB is the suite's throwaway file (conftest.py); this module drops and
rebuilds its tables per test. Every store is a throwaway directory. Delivery
is asked at "research", where a picture needs no verdict, so that a 403 here
is the scope's and not the safety check's.

Run: venv/bin/python -m pytest devserver/tests/test_security_step2_isolation.py -q
"""
import datetime as _dt
import os
import sys
from pathlib import Path
from queue import Queue

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pytest
from flask import Blueprint, Flask, jsonify, request

import config
from lab_sign_in import sign_in_as
from my_app.lab import models as M
from my_app.lab import sign_in_gate
from my_app.lab.db import Base, SessionLocal, engine
from my_app.lab.place_codes import issue_code
from my_app.routes import (
    canvas_routes,
    chat_routes,
    favorites_routes,
    latent_lab_recorder_routes,
    media_routes,
    parrot_routes,
    pipeline_routes,
    resona_routes,
    scene_routes,
    schema_pipeline_routes,
    static_routes,
    text_routes,
)
from my_app.routes.auth_routes import auth_bp
from my_app.services import (
    canvas_run_service,
    parrot_service,
    pipeline_recorder,
    resona_journal,
    run_scope,
    safety_level_resolver,
    scene_document_space,
    scene_ingest_service,
)

PNG = b"\x89PNG\r\n\x1a\n" + b"\0" * 32
DEVICE = "dev_probe"
FORBIDDEN = "Forbidden"


# ---------------------------------------------------------------------------
# a route that makes a run as a generation makes it
# ---------------------------------------------------------------------------
probe_bp = Blueprint("scope_probe", __name__, url_prefix="/api/_probe")


@probe_bp.route("/run", methods=["POST"])
def make_run():
    """A run with one picture and a chat history, recorded by the request
    that asks: LivePipelineRecorder writes the request's scope."""
    run_id = request.get_json()["run_id"]
    rec = pipeline_recorder.LivePipelineRecorder(
        run_id, "probe", "research", device_id=DEVICE,
        base_path=Path(config.JSON_STORAGE_DIR))
    _picture_into(rec)
    return jsonify({"owner_scope": rec.metadata.get("owner_scope"),
                    "date": rec.run_folder.parent.parent.name})


@probe_bp.route("/lab-run", methods=["POST"])
def make_lab_run():
    """A Latent Lab run of one sitting, recorded by the request that asks
    (LatentLabRecorder.record writes the request's scope)."""
    from my_app.services.latent_lab_recorder import LatentLabRecorder
    rec = LatentLabRecorder(session_id=request.get_json()["session_id"],
                            latent_lab_tool="denoising_archaeology", device_id=DEVICE,
                            base_path=Path(config.JSON_STORAGE_DIR))
    made = rec.record(parameters={"prompt": "a lake"}, results={}, level="research")
    return jsonify({"run_id": made["run_id"],
                    "owner_scope": made["metadata"].get("owner_scope")})


@probe_bp.route("/scope", methods=["GET"])
def scope():
    return jsonify({"owner_scope": run_scope.current_owner_scope()})


def _picture_into(rec):
    (rec.final_folder / "01_output_image.png").write_bytes(PNG)
    rec.metadata["entities"].append({
        "sequence": 1, "type": "output_image", "filename": "01_output_image.png",
        "timestamp": _dt.datetime.now().isoformat(), "metadata": {"format": "png"}})
    rec._save_metadata()
    (rec.run_folder / "chat_history.json").write_text(
        '[{"role": "user", "content": "Hallo"}]', encoding="utf-8")


# ---------------------------------------------------------------------------
# fixtures and helpers
# ---------------------------------------------------------------------------
@pytest.fixture(autouse=True)
def clean_schema():
    SessionLocal.remove()
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield
    SessionLocal.remove()


@pytest.fixture
def storage(tmp_path, monkeypatch):
    """Every store of the routes over throwaway directories, delivery asked
    at research."""
    root = tmp_path / "json"
    root.mkdir()
    monkeypatch.setattr(config, "JSON_STORAGE_DIR", root)
    for module in (media_routes, favorites_routes, chat_routes, latent_lab_recorder_routes):
        monkeypatch.setattr(module, "JSON_STORAGE_DIR", root)
    monkeypatch.setattr(pipeline_routes, "PIPELINE_BASE_PATH", root)
    monkeypatch.setattr(pipeline_recorder, "_active_recorders", {})

    research = lambda: "research"  # noqa: E731
    for module in (media_routes, favorites_routes, chat_routes, safety_level_resolver):
        monkeypatch.setattr(module, "resolve_safety_level", research)

    monkeypatch.setattr(parrot_service, "_STAGING_ROOT", str(tmp_path / "parrot"))
    monkeypatch.setattr(resona_journal, "STORAGE_DIR", tmp_path / "resona_journal")
    monkeypatch.setattr(scene_document_space, "SCENE_DOCUMENTS_DIR", tmp_path / "scene_documents")
    monkeypatch.setattr(scene_ingest_service, "_JOBS", {})
    monkeypatch.setattr(scene_ingest_service, "_QUEUE", Queue())
    monkeypatch.setattr(scene_ingest_service, "_ensure_worker", lambda: None)
    monkeypatch.setattr(schema_pipeline_routes, "_active_generations", {})
    monkeypatch.setattr(schema_pipeline_routes, "_cancelled_generations", {})
    yield root
    canvas_run_service._reset_registry_for_tests()


@pytest.fixture
def app(storage):
    a = Flask(__name__)
    a.secret_key = "test-secret"
    for bp in (auth_bp, probe_bp, pipeline_routes.pipeline_bp, media_routes.media_bp,
               favorites_routes.favorites_bp, chat_routes.chat_bp,
               schema_pipeline_routes.schema_bp, text_routes.text_bp,
               canvas_routes.canvas_bp, parrot_routes.parrot_bp,
               resona_routes.resona_bp, scene_routes.scene_bp,
               latent_lab_recorder_routes.latent_lab_recorder_bp,
               static_routes.static_bp):
        a.register_blueprint(bp)
    sign_in_gate.install(a)
    run_scope.install(a)
    yield a
    SessionLocal.remove()


def _course(name) -> int:
    """A course, open for the next hour."""
    db = SessionLocal()
    c = M.Course(name=name)
    db.add(c)
    db.flush()
    db.add(M.CourseDate(
        course_id=c.id,
        starts_at=_dt.datetime.now(_dt.timezone.utc) - _dt.timedelta(minutes=1),
        ends_at=_dt.datetime.now(_dt.timezone.utc) + _dt.timedelta(hours=1),
        state=M.CourseDateState.approved,
    ))
    db.commit()
    return c.id


def _seat(app, course_id: int, number: int):
    """A client signed in at place `number` of the course."""
    db = SessionLocal()
    u = M.User(role=M.Role.participant, password_hash="!")
    db.add(u)
    db.flush()
    membership = M.CourseMembership(course_id=course_id, user_id=u.id, place_number=number)
    db.add(membership)
    db.flush()
    code = issue_code(db, membership)
    db.commit()
    c = app.test_client()
    r = c.post("/api/auth/participant-login", json={"code": code})
    assert r.status_code == 200, r.get_data(as_text=True)[:200]
    return c


def _account(app, role, username, leads=None):
    """A client signed in as an account of `role`, leading the course `leads`."""
    db = SessionLocal()
    u = M.User(username=username, role=role, display_name=username,
               password_hash="!", is_active=True)
    db.add(u)
    db.flush()
    if leads is not None:
        db.add(M.CourseEducator(course_id=leads, user_id=u.id,
                                role_in_course=M.CourseRole.owner))
    db.commit()
    c = app.test_client()
    with c.session_transaction() as s:
        sign_in_as(s, u.id)
    return c


def _run(client, run_id):
    r = client.post("/api/_probe/run", json={"run_id": run_id})
    assert r.status_code == 200, r.get_data(as_text=True)[:300]
    return r.get_json()


def _scope_of(client):
    return client.get("/api/_probe/scope").get_json()["owner_scope"]


def _final(made, run_id, name="01_output_image.png"):
    return f"/exports/json/{made['date']}/{DEVICE}/{run_id}/final/{name}"


def _root_file(made, run_id, name):
    return f"/exports/json/{made['date']}/{DEVICE}/{run_id}/{name}"


def _forbidden(r):
    assert r.status_code == 403, (r.status_code, r.get_data(as_text=True)[:300])
    if r.is_json:
        assert r.get_json().get("error") == FORBIDDEN, r.get_json()
    else:
        assert r.get_data(as_text=True) == FORBIDDEN


def _ok(r, status=200):
    assert r.status_code == status, (r.status_code, r.get_data(as_text=True)[:300])


def _reads(run_id, made):
    """The reading routes of a run, by name."""
    return {
        "pipeline status": ("get", f"/api/pipeline/{run_id}/status", None),
        "media info": ("get", f"/api/media/info/{run_id}", None),
        "media image": ("get", f"/api/media/image/{run_id}", None),
        "favorites restore": ("get", f"/api/favorites/{run_id}/restore", None),
        "chat history": ("get", f"/api/chat/history/{run_id}", None),
        "exports final": ("get", _final(made, run_id), None),
    }


def _call(client, method, path, body):
    return getattr(client, method)(path, json=body) if body is not None else getattr(client, method)(path)


def _context(client, run_id):
    return client.post(f"/api/schema/pipeline/run/{run_id}/context",
                       json={"comparison_context": {"note": "x"}})


def _keep(client, run_id):
    return client.post("/api/favorites", json={
        "run_id": run_id, "media_type": "image", "device_id": "browser_1"})


def _share(client, run_id):
    return client.post("/api/favorites", json={
        "run_id": run_id, "media_type": "image", "device_id": "browser_1", "shared": True})


# ---------------------------------------------------------------------------
# 1. the scope a run records
# ---------------------------------------------------------------------------
def test_a_run_records_the_seat_that_made_it(app):
    course = _course("A")
    seat1 = _seat(app, course, 1)
    made = _run(seat1, "run_100_aaaaaa")
    scope = made["owner_scope"]
    assert scope["role"] == "participant"
    assert scope["course_id"] == course
    assert scope["course_stamp"]
    assert scope["place_id"] is not None
    assert scope["user_stamp"]
    assert scope == _scope_of(seat1)


# ---------------------------------------------------------------------------
# 2. two seats of one course
# ---------------------------------------------------------------------------
def test_a_seat_does_not_reach_the_run_of_its_neighbour(app):
    course = _course("A")
    seat1, seat2 = _seat(app, course, 1), _seat(app, course, 2)
    run_id = "run_101_aaaaaa"
    made = _run(seat1, run_id)

    for name, (method, path, body) in _reads(run_id, made).items():
        r = _call(seat1, method, path, body)
        assert r.status_code == 200, (name, r.status_code, r.get_data(as_text=True)[:200])
        r = _call(seat2, method, path, body)
        assert r.status_code == 403, (name, r.status_code)
        _forbidden(r)

    _forbidden(_keep(seat2, run_id))
    _forbidden(_context(seat2, run_id))
    _ok(_context(seat1, run_id))


def test_a_seat_does_not_reach_the_latent_lab_run_of_its_neighbour(app):
    course = _course("A")
    seat1, seat2 = _seat(app, course, 1), _seat(app, course, 2)
    r = seat1.post("/api/_probe/lab-run", json={"session_id": "lab_110_aaaaaa"})
    _ok(r)
    made = r.get_json()
    assert made["owner_scope"] == _scope_of(seat1)
    run_id = made["run_id"]

    _ok(seat1.get(f"/api/latent-lab/run/{run_id}"))
    _forbidden(seat2.get(f"/api/latent-lab/run/{run_id}"))
    _forbidden(seat2.get(f"/api/latent-lab/run/{run_id}/part/0"))
    _forbidden(seat2.post(f"/api/latent-lab/run/{run_id}/output/0", json={}))

    listing = f"/api/latent-lab/session/lab_110_aaaaaa/runs?device_id={DEVICE}"
    r = seat1.get(listing)
    _ok(r)
    assert [run["run_id"] for run in r.get_json()["runs"]] == [run_id]
    r = seat2.get(listing)
    _ok(r)
    assert r.get_json()["runs"] == []


# ---------------------------------------------------------------------------
# 3. a favourite kept in a course
# ---------------------------------------------------------------------------
def test_a_favourite_kept_unshared_in_the_course_stays_with_its_seat(app):
    """Default `shared=False` (commit 30c5e5d0c): a privately kept favourite
    is readable by its own seat and forbidden for both neighbours and other courses."""
    course_a, course_b = _course("A"), _course("B")
    seat1, seat2 = _seat(app, course_a, 1), _seat(app, course_a, 2)
    seat3 = _seat(app, course_b, 1)
    run_id = "run_102_unshared"
    _run(seat1, run_id)
    _ok(_keep(seat1, run_id), 201)

    for path in (f"/api/media/image/{run_id}", f"/api/media/info/{run_id}",
                 f"/api/favorites/{run_id}/restore"):
        _ok(seat1.get(path))
        _forbidden(seat2.get(path))
        _forbidden(seat3.get(path))


def test_a_favourite_kept_in_the_course_is_read_by_the_course_only(app):
    """Explicitly shared (`shared=True`): readable by seats of the same course,
    forbidden for other courses and never writable by neighbours."""
    course_a, course_b = _course("A"), _course("B")
    seat1, seat2 = _seat(app, course_a, 1), _seat(app, course_a, 2)
    seat3 = _seat(app, course_b, 1)
    run_id = "run_102_aaaaaa"
    _run(seat1, run_id)
    _ok(_share(seat1, run_id), 201)

    for path in (f"/api/media/image/{run_id}", f"/api/media/info/{run_id}",
                 f"/api/favorites/{run_id}/restore"):
        _ok(seat2.get(path))
        _forbidden(seat3.get(path))
    _forbidden(_context(seat2, run_id))
    _forbidden(_context(seat3, run_id))
    _forbidden(seat3.get(f"/api/pipeline/{run_id}/status"))


# ---------------------------------------------------------------------------
# 4. leaders and admins
# ---------------------------------------------------------------------------
def test_the_leader_of_the_course_reads_it_and_the_leader_of_another_does_not(app):
    course_a, course_b = _course("A"), _course("B")
    seat1 = _seat(app, course_a, 1)
    run_id = "run_103_aaaaaa"
    made = _run(seat1, run_id)
    leader_a = _account(app, M.Role.educator, "lead-a", leads=course_a)
    leader_b = _account(app, M.Role.educator, "lead-b", leads=course_b)
    admin = _account(app, M.Role.admin, "admin")

    for name, (method, path, body) in _reads(run_id, made).items():
        for who, client, status in (("leader A", leader_a, 200), ("leader B", leader_b, 403),
                                    ("admin", admin, 200)):
            r = _call(client, method, path, body)
            assert r.status_code == status, (name, who, r.status_code, r.get_data(as_text=True)[:200])
    _ok(_context(leader_a, run_id))
    _forbidden(_context(leader_b, run_id))
    _ok(_context(admin, run_id))


# ---------------------------------------------------------------------------
# 5. a run from before the scope
# ---------------------------------------------------------------------------
def test_a_run_without_a_scope_is_read_by_a_place_and_written_by_a_leader(app, storage):
    course = _course("A")
    seat = _seat(app, course, 1)
    leader = _account(app, M.Role.educator, "lead-a", leads=course)
    run_id = "run_104_aaaaaa"
    rec = pipeline_recorder.LivePipelineRecorder(
        run_id, "probe", "research", device_id=DEVICE, base_path=storage)
    _picture_into(rec)
    assert "owner_scope" not in rec.metadata

    _ok(seat.get(f"/api/pipeline/{run_id}/status"))
    _ok(seat.get(f"/api/media/image/{run_id}"))
    _forbidden(_context(seat, run_id))
    _ok(_context(leader, run_id))


# ---------------------------------------------------------------------------
# 6. stopping and controlling what another seat started
# ---------------------------------------------------------------------------
def test_a_seat_does_not_stop_the_generation_of_its_neighbour(app, monkeypatch):
    course = _course("A")
    seat1, seat2 = _seat(app, course, 1), _seat(app, course, 2)
    stopped = []
    monkeypatch.setattr(schema_pipeline_routes, "_cancel_comfyui_for",
                        lambda device_id, only=None: stopped.append(("comfyui", only)))
    monkeypatch.setattr(schema_pipeline_routes, "_cancel_diffusers_for",
                        lambda device_id, only=None: stopped.append(("diffusers", only)))
    from my_app.services import generation_abort
    monkeypatch.setattr(generation_abort, "mark", lambda run_id: stopped.append(("mark", run_id)))
    schema_pipeline_routes._active_generations["shared-tablet"] = {
        "run_105_aaaaaa": {"run_id": "run_105_aaaaaa", "ts": 0.0, "output_config": "sd35_large",
                           "phase": "preparing", "owner_scope": _scope_of(seat1)}}

    r = seat2.post("/api/schema/pipeline/generation-cancel", json={"device_id": "shared-tablet"})
    assert r.status_code == 403
    assert r.get_json() == {"cancelled": False, "error": FORBIDDEN}
    assert stopped == []
    assert schema_pipeline_routes._cancelled_generations == {}

    r = seat1.post("/api/schema/pipeline/generation-cancel", json={"device_id": "shared-tablet"})
    _ok(r)
    assert r.get_json() == {"cancelled": True}
    assert ("mark", "run_105_aaaaaa") in stopped


class _NoComfyUI:
    """Stands in for the text client: a control that got through would reach
    ComfyUI, and this test reaches no service."""

    def __init__(self):
        self.calls = []

    def _comfyui(self, method, path, body):
        self.calls.append((method, path, body))
        return {"state": "running"}


def test_a_seat_does_not_move_the_controls_of_a_text_its_neighbour_plays(app, monkeypatch):
    course = _course("A")
    seat1, seat2 = _seat(app, course, 1), _seat(app, course, 2)
    client = _NoComfyUI()
    monkeypatch.setattr(text_routes, "_get_client", lambda: client)
    monkeypatch.setitem(text_routes._live_run_owners, "live_106", _scope_of(seat1))
    _forbidden(seat2.post("/api/text/live/live_106/controls", json={"temperature": 0.5}))
    assert client.calls == []
    _ok(seat1.post("/api/text/live/live_106/controls", json={"temperature": 0.5}))
    assert len(client.calls) == 1


def test_a_seat_does_not_abort_the_canvas_batch_of_its_neighbour(app):
    course = _course("A")
    seat1, seat2 = _seat(app, course, 1), _seat(app, course, 2)
    batch_id = "batch_107"
    canvas_routes.BATCH_ABORT_FLAGS[batch_id] = False
    canvas_routes.BATCH_ABORT_OWNERS[batch_id] = _scope_of(seat1)
    try:
        r = seat2.post("/api/canvas/abort-batch", json={"batch_id": batch_id})
        assert r.status_code == 403
        assert r.get_json() == {"success": False, "error": FORBIDDEN}
        assert canvas_routes.BATCH_ABORT_FLAGS[batch_id] is False
        _ok(seat1.post("/api/canvas/abort-batch", json={"batch_id": batch_id}))
        assert canvas_routes.BATCH_ABORT_FLAGS[batch_id] is True
    finally:
        canvas_routes._forget_batch(batch_id)


def test_a_seat_does_not_read_the_canvas_run_of_its_neighbour(app):
    course = _course("A")
    seat1, seat2 = _seat(app, course, 1), _seat(app, course, 2)
    run_id = "run_108_aaaaaa"
    canvas_run_service._JOBS[run_id] = {
        "state": "running", "events": [], "n_events": 0, "recorder": None,
        "run_folder": "", "owner_scope": _scope_of(seat1), "error": None,
        "started_at": _dt.datetime.now().isoformat(), "finished_at": None}
    _forbidden(seat2.get(f"/api/canvas/runs/{run_id}/status"))
    _ok(seat1.get(f"/api/canvas/runs/{run_id}/status"))


def _canvas_job(run_id, scope):
    canvas_run_service._JOBS[run_id] = {
        "state": "running", "events": [], "n_events": 0, "recorder": None,
        "run_folder": "", "owner_scope": scope, "error": None,
        "started_at": _dt.datetime.now().isoformat(), "finished_at": None}


def test_a_canvas_run_is_stopped_by_its_seat_its_leader_and_an_admin_only(app, monkeypatch):
    """The stop at the canvas's start button (UCD-965): the question every
    change of a run asks. Refused, it marks nothing and ends nothing."""
    from my_app.services import generation_abort
    monkeypatch.setattr(canvas_run_service, "_append_event_file", lambda *a: None)
    monkeypatch.setattr(canvas_run_service, "_write_status_file", lambda *a, **k: None)
    course, other = _course("A"), _course("B")
    seat1, seat2, stranger = _seat(app, course, 1), _seat(app, course, 2), _seat(app, other, 1)
    leader = _account(app, M.Role.educator, "lead-a", leads=course)
    other_leader = _account(app, M.Role.educator, "lead-b", leads=other)
    admin = _account(app, M.Role.admin, "admin")
    path = "/api/canvas/runs/{}/cancel".format

    run_id = "run_109_aaaaaa"
    _canvas_job(run_id, _scope_of(seat1))
    for client in (seat2, stranger, other_leader):
        _forbidden(client.post(path(run_id)))
    assert app.test_client().post(path(run_id)).status_code == 401
    assert canvas_run_service.get_status(run_id)["state"] == "running"
    assert generation_abort.is_aborted(run_id) is False

    r = seat1.post(path(run_id))
    _ok(r)
    assert r.get_json()["state"] == "cancelled"
    assert generation_abort.is_aborted(run_id) is True

    for number, client in ((110, leader), (111, admin)):
        _canvas_job(f"run_{number}_aaaaaa", _scope_of(seat1))
        r = client.post(path(f"run_{number}_aaaaaa"))
        _ok(r)
        assert r.get_json()["state"] == "cancelled"

    # A run without an owner on record: a place may not, as with every change.
    _canvas_job("run_112_aaaaaa", None)
    _forbidden(seat1.post(path("run_112_aaaaaa")))
    _ok(leader.post(path("run_112_aaaaaa")))

    _ok(seat1.post(path("run_nowhere_aaaaaa")), 404)
    assert seat1.post(path("run_a.b")).status_code == 400


def test_who_may_open_a_kept_canvas_run_may_not_stop_it(app, monkeypatch):
    course = _course("A")
    seat1, seat2 = _seat(app, course, 1), _seat(app, course, 2)
    run_id = "run_113_aaaaaa"
    _run(seat1, run_id)
    _ok(_share(seat1, run_id), 201)
    _canvas_job(run_id, _scope_of(seat1))
    _ok(seat2.get(f"/api/canvas/runs/{run_id}/status"))
    _forbidden(seat2.post(f"/api/canvas/runs/{run_id}/cancel"))
    assert canvas_run_service.get_status(run_id)["state"] == "running"


def test_a_seat_does_not_reach_the_parrot_recording_of_its_neighbour(app, monkeypatch):
    course = _course("A")
    seat1, seat2 = _seat(app, course, 1), _seat(app, course, 2)
    # A stream that got through would run the stations against ComfyUI; this
    # test reaches no service.
    chains = []
    monkeypatch.setattr(parrot_service, "run_chain",
                        lambda *a, **k: chains.append(a) or iter(()))
    recording_id, directory = parrot_service.new_recording_dir()
    for name in ("recording.wav", "sung-1.wav"):
        Path(directory, name).write_bytes(b"RIFF0000WAVE")
    parrot_service.write_owner(directory, _scope_of(seat1))
    assert os.stat(Path(directory, parrot_service.OWNER_FILENAME)).st_mode & 0o777 == 0o600

    _forbidden(seat2.get(f"/api/parrot/stream/{recording_id}"))
    _forbidden(seat2.get(f"/api/parrot/sung/{recording_id}"))
    _forbidden(seat2.post(f"/api/parrot/discard/{recording_id}"))
    assert os.path.isdir(directory)
    assert chains == []

    _ok(seat1.get(f"/api/parrot/sung/{recording_id}"))
    _ok(seat1.post(f"/api/parrot/discard/{recording_id}"))
    assert not os.path.isdir(directory)


def test_a_seat_does_not_reach_the_resona_journal_of_its_neighbour(app):
    course = _course("A")
    seat1, seat2 = _seat(app, course, 1), _seat(app, course, 2)
    r = seat1.post("/api/resona/journal/new", json={"device_id": "browser1_2026-11-30"})
    _ok(r)
    journal_id = r.get_json()["journal_id"]
    assert resona_journal.owner_scope(journal_id) == _scope_of(seat1)

    _forbidden(seat2.get(f"/api/resona/journal/{journal_id}"))
    _forbidden(seat2.post(f"/api/resona/journal/{journal_id}/media",
                          json={"intent_id": "i1", "status": "completed"}))
    _forbidden(seat2.delete(f"/api/resona/journal/{journal_id}"))
    assert resona_journal.journal_exists(journal_id)

    r = seat1.get(f"/api/resona/journal/{journal_id}")
    _ok(r)
    assert "owner_scope" not in r.get_data(as_text=True)


def test_a_seat_does_not_reach_the_scene_documents_and_jobs_of_its_neighbour(app, tmp_path):
    course = _course("A")
    seat1, seat2 = _seat(app, course, 1), _seat(app, course, 2)
    scope1 = _scope_of(seat1)
    scene_document_space.store_document(
        "sess-1", "doc-aaa",
        summary={"profile": "P", "sections": [], "glossary": []},
        meta={"doc_id": "doc-aaa", "title": "T", "safety_level": "kids", "owner_scope": scope1})
    job_id = scene_ingest_service.enqueue_scene_ingest(
        journal_id="sess-1", title="T", staged_pdf=tmp_path / "x.pdf", raw_hash="f" * 64,
        doc_id="doc-fff", lang="de", safety_level="kids", owner_scope=scope1)

    r = seat2.get("/api/scene/documents?journal_id=sess-1")
    _ok(r)
    assert r.get_json()["documents"] == []
    _forbidden(seat2.get("/api/scene/documents/doc-aaa?journal_id=sess-1"))
    _forbidden(seat2.delete("/api/scene/documents/doc-aaa?journal_id=sess-1"))
    _forbidden(seat2.get(f"/api/scene/jobs/{job_id}"))
    _forbidden(seat2.post(f"/api/scene/jobs/{job_id}/cancel"))
    assert scene_ingest_service.get_job(job_id)["state"] == "queued"

    r = seat1.get("/api/scene/documents?journal_id=sess-1")
    assert [d["doc_id"] for d in r.get_json()["documents"]] == ["doc-aaa"]
    assert "owner_scope" not in r.get_data(as_text=True)
    _ok(seat1.get("/api/scene/documents/doc-aaa?journal_id=sess-1"))
    _ok(seat1.post(f"/api/scene/jobs/{job_id}/cancel"))
    _ok(seat1.delete("/api/scene/documents/doc-aaa?journal_id=sess-1"))


# ---------------------------------------------------------------------------
# 7. the files of a run under /exports/json/
# ---------------------------------------------------------------------------
def test_exports_serve_no_file_at_the_root_of_a_run(app):
    course = _course("A")
    seat1, seat2 = _seat(app, course, 1), _seat(app, course, 2)
    run_id = "run_109_aaaaaa"
    made = _run(seat1, run_id)

    for name in ("metadata.json", "chat_history.json"):
        r = seat1.get(_root_file(made, run_id, name))
        assert r.status_code == 403, (name, r.status_code)
    r = seat1.get(_final(made, run_id))
    _ok(r)
    assert r.data == PNG
    _forbidden(seat2.get(_final(made, run_id)))
