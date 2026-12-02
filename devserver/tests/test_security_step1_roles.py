"""
Who may act on a LoRA training and on the dev tools (UCD-591, F1.1 and F1.4).

  1. Reading the training place stays open to every signed-in session:
     setup, estimate, card, status, listing. Freeing the card, describing,
     starting, stopping and deleting are a course leader's or an admin's
     (`require_role(Role.educator)`); a place is refused with 403, a request
     without a sign-in with 401.
  2. Deleting a project is, on top of that, the business of whoever the
     dataset's owner file or one of its register rows names as owner, of the
     leader of the course one of them names, or of an admin. A project nobody
     claims is the admin's alone. The images go, the adapter files stay.
  3. Stopping follows the same rule for the training that runs now; its owner
     is read from the owner file when it starts.
  4. The listing (`GET /api/training/loras`): an admin sees every file; any
     other session a project the register names where one of its rows is
     offered to the session, a project only its owner file names to its owner
     and its course, and unregistered stock without an owner file to everybody.
  5. The owner file is written at the start, beside the images, mode 0600.
  6. The dev tools: writing a pixel template and launching the research sweep
     need the settings session or an admin's sign-in (`require_settings_auth`,
     which answers 401 to everybody else); reading the templates stays open;
     one sweep runs at a time (409 with the pid of the running one).

The Lab DB is the suite's throwaway file (conftest.py); this module drops and
rebuilds its tables per test. The dataset and LoRA folders are throwaway
directories, the training process, the card and the checks are stubbed.

Run: venv/bin/python -m pytest devserver/tests/test_security_step1_roles.py -q
"""
import datetime as _dt
import io
import json
import os
import stat
import sys
import threading
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pytest
from flask import Flask

from lab_sign_in import open_settings, sign_in_as
from my_app.lab import models as M
from my_app.lab.db import Base, SessionLocal, engine
from my_app.routes import dev_routes
from my_app.routes import training_routes as routes
from my_app.routes.auth_routes import auth_bp
from my_app.services import lora_register as R
from my_app.services import training_service as T
from my_app.services.safety_gate import Verdict

PNG = b"\x89PNG\r\n\x1a\n" + b"\0" * 16
FORBIDDEN = {"success": False, "error": "Forbidden"}
LAUNCH = {"dataset_id": "ds_b", "prompt_early": "a lake", "prompt_full": "a lake at dusk", "seed": 7}
PATTERN = [[0] * 14 for _ in range(14)]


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


def _pass(material=None, *, level, kind=None, field=None):
    return Verdict(True, "intake", level, field)


def _pass_texts(fields, *, level):
    return Verdict(True, "intake", level)


class FakeProc:
    """A sweep process: `poll()` answers None while it runs."""

    def __init__(self, pid=4242, running=True):
        self.pid = pid
        self.running = running

    def poll(self):
        return None if self.running else 0


@pytest.fixture
def place(monkeypatch, tmp_path):
    """A training service of its own over throwaway folders, with nothing on
    the card: the routes call it in place of the module's."""
    datasets = tmp_path / "datasets"
    loras = tmp_path / "loras"
    loras.mkdir()
    monkeypatch.setattr(T, "DATASET_BASE_DIR", datasets)
    monkeypatch.setattr(T, "STAGING_DIR", datasets / ".staging")
    monkeypatch.setattr(T, "OUTPUT_DIR", loras)
    monkeypatch.setattr(T.TrainingService, "get_gpu_vram", lambda self: 96.0)
    monkeypatch.setattr(T, "check_intake", _pass)

    svc = T.TrainingService()
    svc.stopped = []
    svc.started = []

    def stop():
        svc.stopped.append(True)
        return True

    def start(name):
        svc.started.append(name)
        return True

    monkeypatch.setattr(svc, "stop_training", stop)
    monkeypatch.setattr(svc, "start_training_process", start)
    monkeypatch.setattr(svc, "stage_and_describe",
                        lambda images, token=None, *, level: {"token": "t", "running": False, "items": []})
    monkeypatch.setattr(svc, "training_setup", lambda: {"ready": True})
    monkeypatch.setattr(svc, "energy_estimate", lambda: None)
    monkeypatch.setattr(routes, "training_service", svc)
    monkeypatch.setattr(routes, "resolve_safety_level", lambda: "youth")
    monkeypatch.setattr(routes, "check_intake", _pass)
    monkeypatch.setattr(routes, "check_intake_texts", _pass_texts)
    monkeypatch.setattr(routes.subprocess, "check_output", lambda *a, **k: "98304, 1024, 97280\n")
    monkeypatch.setattr(routes.time, "sleep", lambda s: None)
    svc.datasets = datasets
    svc.loras = loras
    return svc


@pytest.fixture
def dev(monkeypatch, tmp_path):
    """The dev blueprint at the research level, over a template file of its
    own, with no process started: every spawn is recorded and answered with
    a FakeProc."""
    state = {"spawned": []}
    monkeypatch.setattr(dev_routes, "resolve_safety_level", lambda: "research")
    root = tmp_path / "project"
    (root / "venv" / "bin").mkdir(parents=True)
    (root / "venv" / "bin" / "python").write_text("")
    monkeypatch.setattr(dev_routes, "PROJECT_ROOT", root)
    templates = tmp_path / "pixelTemplates.json"
    templates.write_text(json.dumps({"dot": PATTERN}))
    monkeypatch.setattr(dev_routes, "PIXEL_TEMPLATES_FILE", templates)
    monkeypatch.setattr(dev_routes, "_active_sweep_proc", None)

    def spawn(*a, **k):
        proc = FakeProc(pid=5000 + len(state["spawned"]))
        state["spawned"].append(proc)
        return proc

    monkeypatch.setattr(dev_routes.subprocess, "Popen", spawn)
    state["templates"] = templates
    return state


@pytest.fixture
def app(place, dev):
    a = Flask(__name__)
    a.secret_key = "test-secret"
    a.register_blueprint(auth_bp)
    a.register_blueprint(routes.training_bp)
    a.register_blueprint(dev_routes.dev_bp)
    yield a
    SessionLocal.remove()


def _course(name="Herbstkurs") -> int:
    db = SessionLocal()
    c = M.Course(name=name)
    db.add(c)
    db.commit()
    return c.id


def _place(course_id) -> str:
    """Open the course for an hour and give it a place; return the place's code.

    A place has no account (UCD-615 Stage 1; KONZEPT_KURSVERWALTUNG
    2026-08-17: „Der Platz ist eine Nummer und ein Code"): the membership
    carries a number and a code and no `user_id`."""
    from my_app.lab.place_codes import issue_code
    db = SessionLocal()
    db.add(M.CourseDate(
        course_id=course_id,
        starts_at=_dt.datetime.now(_dt.timezone.utc) - _dt.timedelta(minutes=1),
        ends_at=_dt.datetime.now(_dt.timezone.utc) + _dt.timedelta(hours=1),
        state=M.CourseDateState.approved,
    ))
    membership = M.CourseMembership(course_id=course_id, place_number=1)
    db.add(membership)
    db.flush()
    code = issue_code(db, membership)
    db.commit()
    return code


def _user(role, username) -> int:
    db = SessionLocal()
    u = M.User(username=username, role=role, display_name=username,
               password_hash="!", is_active=True)
    db.add(u)
    db.commit()
    return u.id


def _leads(user_id: int, course_id: int) -> None:
    db = SessionLocal()
    db.add(M.CourseEducator(course_id=course_id, user_id=user_id, role_in_course=M.CourseRole.owner))
    db.commit()


def _as(app, user_id: int):
    c = app.test_client()
    with c.session_transaction() as s:
        sign_in_as(s, user_id)
    return c


def _as_participant(app, course_id: int):
    """A client signed in at a place of `course_id`, and the id the place acts
    under. UCD-615 Stage 1: the session of a place holds the place and no
    `user_id`; the id is the place's id negated (`auth_service.PlacePrincipal`),
    which names no account."""
    c = app.test_client()
    code = _place(course_id)
    r = c.post("/api/auth/participant-login", json={"code": code})
    assert r.status_code == 200, r.get_data(as_text=True)[:200]
    with c.session_transaction() as s:
        assert "user_id" not in s
        acting_id = -s["place_id"]
    assert acting_id < 0
    return c, acting_id


def _dataset(svc, name, owner_id=None, course_id=None, owned=True) -> Path:
    """A project's dataset folder with one image, and its owner file where
    `owned`."""
    d = svc.datasets / name / "images" / "10_x"
    d.mkdir(parents=True)
    (d / "001.png").write_bytes(PNG)
    if owned:
        T.write_project_owner(name, owner_id, course_id)
    return svc.datasets / name


def _adapter(svc, file) -> Path:
    p = svc.loras / file
    p.write_bytes(b"\0" * 8)
    return p


def _listed(client):
    r = client.get("/api/training/loras")
    assert r.status_code == 200, r.get_data(as_text=True)[:200]
    return {x["file"] for x in r.get_json()["loras"]}


TRAINING_WRITES = [
    ("post", "/api/training/clear-vram", {"unload_comfyui": False, "unload_llm": False}),
    ("post", "/api/training/describe", None),
    ("get", "/api/training/describe/t", None),
    ("post", "/api/training/start", None),
    ("post", "/api/training/stop", None),
    ("post", "/api/training/delete", {"project_name": "sonne"}),
]
TRAINING_READS = [
    "/api/training/setup",
    "/api/training/energy-estimate",
    "/api/training/check-vram",
    "/api/training/status",
    "/api/training/loras",
]
DEV_WRITES = [
    ("put", "/api/dev/pixel-templates/star", {"pattern": PATTERN}),
    ("delete", "/api/dev/pixel-templates/dot", None),
    ("post", "/api/dev/research-sweep/launch", LAUNCH),
]


def _call(client, method, url, body=None):
    if method == "get":
        return client.get(url)
    if url == "/api/training/describe":
        return client.post(url, data={"images": [(io.BytesIO(PNG), "a.png")]},
                           content_type="multipart/form-data")
    if url == "/api/training/start":
        return client.post(url, data={"project_name": "sonne", "trigger_word": "sonne",
                                      "images": [(io.BytesIO(PNG), "a.png")]},
                           content_type="multipart/form-data")
    return getattr(client, method)(url, json=body if body is not None else {})


# ---------------------------------------------------------------------------
# 1) roles on the training place
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("method, url, body", TRAINING_WRITES, ids=[u for _, u, _ in TRAINING_WRITES])
def test_a_place_is_refused_every_training_write(app, place, method, url, body):
    owner = _user(M.Role.educator, "owner")
    _dataset(place, "sonne", owner_id=owner)
    place._training_status["is_training"] = True
    place._active_owner = {"owner_id": owner, "course_id": None}
    client, _ = _as_participant(app, _course())
    r = _call(client, method, url, body)
    assert r.status_code == 403
    assert place.stopped == [] and place.started == []
    assert (place.datasets / "sonne").is_dir()


@pytest.mark.parametrize("method, url, body", TRAINING_WRITES, ids=[u for _, u, _ in TRAINING_WRITES])
def test_without_a_sign_in_every_training_write_is_401(app, method, url, body):
    r = _call(app.test_client(), method, url, body)
    assert r.status_code == 401


@pytest.mark.parametrize("url", TRAINING_READS)
def test_a_place_reads_the_training_place(app, url):
    client, _ = _as_participant(app, _course())
    r = client.get(url)
    assert r.status_code == 200, r.get_data(as_text=True)[:200]


def test_a_course_leader_passes_the_role_gate(app, place):
    edu = _user(M.Role.educator, "edu")
    client = _as(app, edu)
    place._descriptions["t"] = {"running": False, "items": []}
    assert client.post("/api/training/clear-vram",
                       json={"unload_comfyui": False, "unload_llm": False}).status_code == 200
    assert _call(client, "post", "/api/training/describe").status_code == 200
    assert client.get("/api/training/describe/t").status_code == 200
    assert _call(client, "post", "/api/training/start").status_code == 200
    assert place.started == ["sonne"]


@pytest.mark.parametrize("method, url, body", TRAINING_WRITES, ids=[u for _, u, _ in TRAINING_WRITES])
def test_an_admin_passes_every_training_write(app, place, method, url, body):
    other = _user(M.Role.educator, "other")
    admin = _user(M.Role.admin, "admin")
    _dataset(place, "sonne", owner_id=other)
    place._descriptions["t"] = {"running": False, "items": []}
    r = _call(_as(app, admin), method, url, body)
    assert r.status_code == 200, r.get_data(as_text=True)[:200]


def test_the_settings_session_acts_as_the_admin(app, place, settings_key):
    other = _user(M.Role.educator, "other")
    _user(M.Role.admin, "admin")
    project = _dataset(place, "sonne", owner_id=other)
    client = app.test_client()
    with client.session_transaction() as s:
        open_settings(s)
    r = client.post("/api/training/delete", json={"project_name": "sonne"})
    assert r.status_code == 200, r.get_data(as_text=True)[:200]
    assert not project.exists()


# ---------------------------------------------------------------------------
# 2) delete
# ---------------------------------------------------------------------------
def test_a_leader_deletes_their_own_project_and_the_adapter_stays(app, place):
    edu = _user(M.Role.educator, "edu")
    project = _dataset(place, "sonne", owner_id=edu)
    adapter = _adapter(place, "sd35_sonne.safetensors")
    r = _as(app, edu).post("/api/training/delete", json={"project_name": "sonne"})
    assert r.status_code == 200
    assert not project.exists()
    assert adapter.exists()


def test_a_leader_is_refused_another_leaders_project(app, place):
    edu = _user(M.Role.educator, "edu")
    other = _user(M.Role.educator, "other")
    project = _dataset(place, "sonne", owner_id=other)
    r = _as(app, edu).post("/api/training/delete", json={"project_name": "sonne"})
    assert r.status_code == 403
    assert r.get_json() == FORBIDDEN
    assert project.is_dir()


def test_a_leader_deletes_a_project_of_the_course_they_lead(app, place):
    course = _course()
    edu = _user(M.Role.educator, "edu")
    _leads(edu, course)
    # A project of the course that no account owns: a place owns none
    # (UCD-615 Stage 1, `lora_register.session_scope` answers a place
    # (its course, None)). The leader acts through the course alone.
    project = _dataset(place, "sonne", owner_id=None, course_id=course)
    r = _as(app, edu).post("/api/training/delete", json={"project_name": "sonne"})
    assert r.status_code == 200
    assert not project.exists()


def test_a_leader_is_refused_a_project_of_a_course_they_do_not_lead(app, place):
    course = _course()
    edu = _user(M.Role.educator, "edu")
    other = _user(M.Role.educator, "other")
    _leads(other, course)
    project = _dataset(place, "sonne", owner_id=other, course_id=course)
    r = _as(app, edu).post("/api/training/delete", json={"project_name": "sonne"})
    assert r.status_code == 403
    assert project.is_dir()


def test_a_register_row_claims_a_project_without_an_owner_file(app, place):
    edu = _user(M.Role.educator, "edu")
    project = _dataset(place, "sonne", owned=False)
    R.register_adapter("sd35_sonne.safetensors", "sonne", "sonne", owner_id=edu, visibility="none")
    r = _as(app, edu).post("/api/training/delete", json={"project_name": "sonne"})
    assert r.status_code == 200
    assert not project.exists()


def test_a_course_row_of_an_epoch_file_claims_the_project(app, place):
    course = _course()
    edu = _user(M.Role.educator, "edu")
    _leads(edu, course)
    project = _dataset(place, "sonne", owned=False)
    R.register_adapter("sd35_sonne-000004.safetensors", "sonne", "sonne",
                       course_id=course, visibility="course")
    r = _as(app, edu).post("/api/training/delete", json={"project_name": "sonne"})
    assert r.status_code == 200
    assert not project.exists()


def test_a_row_of_a_longer_name_claims_nothing(app, place):
    """`sd35_sonne_2` is another project than `sonne`, `sd35_sonne-4` no epoch."""
    edu = _user(M.Role.educator, "edu")
    project = _dataset(place, "sonne", owned=False)
    for f in ("sd35_sonne_2.safetensors", "sd35_sonne-4.safetensors", "sd35_sonnen-000004.safetensors"):
        R.register_adapter(f, f, "sonne", owner_id=edu, visibility="none")
    r = _as(app, edu).post("/api/training/delete", json={"project_name": "sonne"})
    assert r.status_code == 403
    assert project.is_dir()
    # The register takes .safetensors names alone; the match refuses the rest too.
    assert not R.belongs_to_project("sd35_sonne.ckpt", "sonne")
    assert not R.belongs_to_project("sd35_sonne.safetensors", None)
    assert R.belongs_to_project("sd35_sonne-000010.safetensors", "sonne")


def test_an_unclaimed_legacy_project_is_the_admins_alone(app, place):
    edu = _user(M.Role.educator, "edu")
    admin = _user(M.Role.admin, "admin")
    project = _dataset(place, "sonne", owned=False)
    r = _as(app, edu).post("/api/training/delete", json={"project_name": "sonne"})
    assert r.status_code == 403
    assert r.get_json() == FORBIDDEN
    assert project.is_dir()
    assert _as(app, admin).post("/api/training/delete", json={"project_name": "sonne"}).status_code == 200
    assert not project.exists()


def test_an_unreadable_owner_file_grants_nothing(app, place):
    edu = _user(M.Role.educator, "edu")
    project = _dataset(place, "sonne", owned=False)
    (project / T.OWNER_FILE).write_text("not json")
    r = _as(app, edu).post("/api/training/delete", json={"project_name": "sonne"})
    assert r.status_code == 403
    assert project.is_dir()


def test_the_raw_name_reaches_the_owner_of_the_safe_name(app, place):
    edu = _user(M.Role.educator, "edu")
    project = _dataset(place, "MeineSonne", owner_id=edu)
    r = _as(app, edu).post("/api/training/delete", json={"project_name": "Meine Sonne"})
    assert r.status_code == 200
    assert not project.exists()


def test_the_images_of_the_running_training_stay(app, place):
    """The status holds the safe name; a raw name with a space used to miss it."""
    edu = _user(M.Role.educator, "edu")
    project = _dataset(place, "MeineSonne", owner_id=edu)
    place._training_status.update(is_training=True, project_name="MeineSonne")
    r = _as(app, edu).post("/api/training/delete", json={"project_name": "Meine Sonne"})
    assert r.status_code == 400
    assert project.is_dir()


def test_a_name_with_nothing_left_is_refused_before_any_check(app, place):
    edu = _user(M.Role.educator, "edu")
    r = _as(app, edu).post("/api/training/delete", json={"project_name": "***"})
    assert r.status_code == 400


# ---------------------------------------------------------------------------
# 3) stop
# ---------------------------------------------------------------------------
def _running(place, owner_id, course_id=None):
    place._training_status.update(is_training=True, project_name="sonne")
    place._active_owner = (None if owner_id is None and course_id is None
                           else {"owner_id": owner_id, "course_id": course_id})


def test_the_owner_stops_their_training(app, place):
    edu = _user(M.Role.educator, "edu")
    _running(place, edu)
    r = _as(app, edu).post("/api/training/stop")
    assert r.status_code == 200
    assert place.stopped == [True]


def test_another_leader_is_refused_the_stop(app, place):
    edu = _user(M.Role.educator, "edu")
    other = _user(M.Role.educator, "other")
    _running(place, other)
    r = _as(app, edu).post("/api/training/stop")
    assert r.status_code == 403
    assert r.get_json() == FORBIDDEN
    assert place.stopped == []


def test_the_course_leader_stops_a_training_of_the_course(app, place):
    course = _course()
    edu = _user(M.Role.educator, "edu")
    _leads(edu, course)
    # A run of the course without an owning account, as a place leaves none
    # (UCD-615 Stage 1): the leader stops it through the course.
    _running(place, None, course)
    assert _as(app, edu).post("/api/training/stop").status_code == 200
    assert place.stopped == [True]


def test_a_training_nobody_owns_is_stopped_by_the_admin_alone(app, place):
    edu = _user(M.Role.educator, "edu")
    admin = _user(M.Role.admin, "admin")
    _running(place, None)
    assert _as(app, edu).post("/api/training/stop").status_code == 403
    assert place.stopped == []
    assert _as(app, admin).post("/api/training/stop").status_code == 200
    assert place.stopped == [True]


def test_with_no_training_running_a_leader_may_stop(app, place):
    edu = _user(M.Role.educator, "edu")
    assert place.active_training_owner() is None
    assert _as(app, edu).post("/api/training/stop").status_code == 200


def test_the_start_reads_the_owner_of_the_run(place, monkeypatch):
    """`start_training_process` notes the owner file's ids for the stop, and
    they stay out of the status every session reads."""
    project = _dataset(place, "sonne", owner_id=7, course_id=3)
    (project / "train_config.toml").write_text("")

    class Halt(Exception):
        pass

    def halt():
        raise Halt()

    monkeypatch.setattr(place, "_get_vram_status", halt)
    real = T.TrainingService.start_training_process.__get__(place)
    with pytest.raises(Halt):
        real("sonne")
    assert place._active_owner == {"owner_id": 7, "course_id": 3}
    place._training_status["is_training"] = True
    assert place.active_training_owner() == {"owner_id": 7, "course_id": 3}
    monkeypatch.setattr(place, "_get_vram_status", lambda: {})
    assert "owner_id" not in json.dumps(place.get_status())


# ---------------------------------------------------------------------------
# 4) listing
# ---------------------------------------------------------------------------
@pytest.fixture
def stock(app, place):
    """Adapters of every kind of claim, and the sessions that ask for them."""
    course = _course()
    other_course = _course("Winterkurs")
    edu = _user(M.Role.educator, "edu")
    stranger = _user(M.Role.educator, "stranger")
    admin = _user(M.Role.admin, "admin")
    participant_client, participant = _as_participant(app, course)

    files = {
        "platform": "sd35_preset.safetensors",
        "course": "sd35_kurs.safetensors",
        "course_epoch": "sd35_kurs-000004.safetensors",
        "other_course": "sd35_winter.safetensors",
        "strangers": "sd35_fremd.safetensors",
        "strangers_epoch": "sd35_fremd-000002.safetensors",
        "owned_course_file": "sd35_kursdatei.safetensors",
        "owned_stranger_file": "sd35_fremddatei.safetensors",
        "legacy": "sd35_alt.safetensors",
    }
    for f in files.values():
        _adapter(place, f)
    R.register_adapter(files["platform"], "preset", "preset", visibility="platform")
    R.register_adapter(files["course"], "kurs", "kurs", course_id=course, visibility="course")
    R.register_adapter(files["other_course"], "winter", "winter",
                       course_id=other_course, visibility="course")
    # No adapter of the place: a place owns none (UCD-615 Stage 1), the
    # register refuses the id it acts under (test_a_place_sees_what_is_offered_to_it).
    R.register_adapter(files["strangers"], "fremd", "fremd", owner_id=stranger, visibility="none")
    # Only the owner file names these two (a training outside the register).
    _dataset(place, "kursdatei", owner_id=edu, course_id=course)
    _dataset(place, "fremddatei", owner_id=stranger, course_id=None)
    # `alt` has neither: stock from before the owner file.
    return dict(files=files, course=course, edu=edu, stranger=stranger, admin=admin,
                participant=participant, participant_client=participant_client)


def test_a_place_sees_what_is_offered_to_it(app, stock, place):
    """What the platform, its course and the unclaimed stock offer. Until
    UCD-615 Stage 1 a place also saw a private adapter of its own; a place
    has no account now (KONZEPT_KURSVERWALTUNG 2026-08-17: „Der Platz ist
    eine Nummer und ein Code") and owns no adapter: the register refuses the
    id it acts under as an owner."""
    f = stock["files"]
    assert _listed(stock["participant_client"]) == {
        f["platform"], f["course"], f["course_epoch"],
        f["owned_course_file"], f["legacy"],
    }
    _adapter(place, "sd35_meins.safetensors")
    with pytest.raises(ValueError):
        R.register_adapter("sd35_meins.safetensors", "meins", "meins",
                           owner_id=stock["participant"], visibility="none")


def test_a_leader_sees_their_own_and_what_the_platform_offers(app, stock):
    f = stock["files"]
    assert _listed(_as(app, stock["edu"])) == {
        f["platform"], f["owned_course_file"], f["legacy"],
    }


def test_the_stranger_sees_their_own_private_adapters(app, stock):
    f = stock["files"]
    assert _listed(_as(app, stock["stranger"])) == {
        f["platform"], f["strangers"], f["strangers_epoch"], f["owned_stranger_file"], f["legacy"],
    }


def test_the_admin_sees_every_file(app, stock):
    assert _listed(_as(app, stock["admin"])) == set(stock["files"].values())


# ---------------------------------------------------------------------------
# 5) owner file
# ---------------------------------------------------------------------------
def test_the_owner_file_is_written_mode_0600(place):
    T.write_project_owner("sonne", 5, 9)
    path = place.datasets / "sonne" / T.OWNER_FILE
    assert stat.S_IMODE(path.stat().st_mode) == 0o600
    assert json.loads(path.read_text()) == {"owner_id": 5, "course_id": 9}
    assert T.read_project_owner("sonne") == {"owner_id": 5, "course_id": 9}


def test_a_rewritten_owner_file_is_set_back_to_0600(place):
    T.write_project_owner("sonne", 5, None)
    path = place.datasets / "sonne" / T.OWNER_FILE
    os.chmod(path, 0o644)
    T.write_project_owner("sonne", 6, None)
    assert stat.S_IMODE(path.stat().st_mode) == 0o600
    assert T.read_project_owner("sonne") == {"owner_id": 6, "course_id": None}


def test_reading_an_owner_file(place):
    assert T.read_project_owner("sonne") is None
    assert T.read_project_owner("***") is None
    (place.datasets / "sonne").mkdir(parents=True)
    path = place.datasets / "sonne" / T.OWNER_FILE
    path.write_text("[1, 2]")
    assert T.read_project_owner("sonne") == {"owner_id": None, "course_id": None}
    path.write_text(json.dumps({"owner_id": True, "course_id": "4"}))
    assert T.read_project_owner("sonne") == {"owner_id": None, "course_id": 4}


def test_a_start_writes_the_owner_file_with_the_course(app, place):
    course = _course()
    edu = _user(M.Role.educator, "edu")
    _leads(edu, course)
    r = _as(app, edu).post(
        "/api/training/start",
        data={"project_name": "sonne", "trigger_word": "sonne", "course_id": str(course),
              "images": [(io.BytesIO(PNG), "a.png")]},
        content_type="multipart/form-data")
    assert r.status_code == 200, r.get_data(as_text=True)[:300]
    path = place.datasets / "sonne" / T.OWNER_FILE
    assert stat.S_IMODE(path.stat().st_mode) == 0o600
    assert T.read_project_owner("sonne") == {"owner_id": edu, "course_id": course}


def test_a_start_outside_a_course_names_its_starter(app, place):
    edu = _user(M.Role.educator, "edu")
    r = _call(_as(app, edu), "post", "/api/training/start")
    assert r.status_code == 200, r.get_data(as_text=True)[:300]
    assert T.read_project_owner("sonne") == {"owner_id": edu, "course_id": None}
    # No register row: the owner file is all that says whose images these are.
    assert R.register_rows() == []


def test_a_start_by_a_leader_of_another_course_does_not_claim_it(app, place):
    course = _course()
    edu = _user(M.Role.educator, "edu")
    r = _as(app, edu).post(
        "/api/training/start",
        data={"project_name": "sonne", "trigger_word": "sonne", "course_id": str(course),
              "images": [(io.BytesIO(PNG), "a.png")]},
        content_type="multipart/form-data")
    assert r.status_code == 200
    assert T.read_project_owner("sonne") == {"owner_id": edu, "course_id": None}


# ---------------------------------------------------------------------------
# 6) dev tools
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("method, url, body", DEV_WRITES, ids=[u for _, u, _ in DEV_WRITES])
def test_a_place_is_refused_the_dev_writes(app, dev, method, url, body):
    client, _ = _as_participant(app, _course())
    r = getattr(client, method)(url, json=body)
    assert r.status_code == 401
    assert dev["spawned"] == []
    assert json.loads(dev["templates"].read_text()) == {"dot": PATTERN}


@pytest.mark.parametrize("method, url, body", DEV_WRITES, ids=[u for _, u, _ in DEV_WRITES])
def test_a_leader_without_the_settings_session_is_refused_the_dev_writes(app, dev, method, url, body):
    client = _as(app, _user(M.Role.educator, "edu"))
    assert getattr(client, method)(url, json=body).status_code == 401
    assert dev["spawned"] == []


@pytest.mark.parametrize("method, url, body", DEV_WRITES, ids=[u for _, u, _ in DEV_WRITES])
def test_without_a_sign_in_the_dev_writes_are_401(app, dev, method, url, body):
    assert getattr(app.test_client(), method)(url, json=body).status_code == 401


def test_the_pixel_templates_stay_readable_to_a_place(app):
    client, _ = _as_participant(app, _course())
    r = client.get("/api/dev/pixel-templates")
    assert r.status_code == 200
    assert "dot" in r.get_json()


def test_the_settings_session_writes_the_templates(app, dev, settings_key):
    client = app.test_client()
    with client.session_transaction() as s:
        open_settings(s)
    assert client.put("/api/dev/pixel-templates/star", json={"pattern": PATTERN}).status_code == 200
    assert client.delete("/api/dev/pixel-templates/dot").status_code == 200
    assert set(json.loads(dev["templates"].read_text())) == {"star"}


def test_an_admin_launches_one_sweep_at_a_time(app, dev):
    client = _as(app, _user(M.Role.admin, "admin"))
    assert client.post("/api/dev/research-sweep/launch", json=LAUNCH).status_code == 200
    assert len(dev["spawned"]) == 1
    r = client.post("/api/dev/research-sweep/launch", json=LAUNCH)
    assert r.status_code == 409
    assert r.get_json() == {"error": "sweep_already_running", "pid": dev["spawned"][0].pid}
    assert len(dev["spawned"]) == 1
    # Once it has ended, the next one starts.
    dev["spawned"][0].running = False
    assert client.post("/api/dev/research-sweep/launch", json=LAUNCH).status_code == 200
    assert len(dev["spawned"]) == 2


def test_a_sweep_the_process_did_not_start_here_is_not_tracked(app, dev, monkeypatch):
    monkeypatch.setattr(dev_routes, "_active_sweep_proc", FakeProc(pid=77, running=True))
    client = _as(app, _user(M.Role.admin, "admin"))
    r = client.post("/api/dev/research-sweep/launch", json=LAUNCH)
    assert r.status_code == 409
    assert r.get_json()["pid"] == 77


def test_two_launches_at_once_start_one_sweep(app, dev, monkeypatch):
    """The check and the spawn are one step under the lock: two clicks that
    arrive together do not both see an idle card."""
    admin = _user(M.Role.admin, "admin")
    clients = [_as(app, admin), _as(app, admin)]
    spawn = dev_routes.subprocess.Popen
    gate = threading.Event()

    def slow_spawn(*a, **k):
        gate.wait(0.3)
        return spawn(*a, **k)

    monkeypatch.setattr(dev_routes.subprocess, "Popen", slow_spawn)
    barrier = threading.Barrier(2)
    codes = []

    def launch(c):
        barrier.wait()
        codes.append(c.post("/api/dev/research-sweep/launch", json=LAUNCH).status_code)
        SessionLocal.remove()

    threads = [threading.Thread(target=launch, args=(c,)) for c in clients]
    for t in threads:
        t.start()
    for t in threads:
        t.join(10)
    assert sorted(codes) == [200, 409]
    assert len(dev["spawned"]) == 1
