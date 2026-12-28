"""The signed copy through every route that hands out a medium of a run
(2026-12-23; services/ai_sign, ARCHITECTURE PART 36, section 12).

The media routes, a Latent Lab part, the files under /exports/json/ and the
sung answer of the parrot: each serves the stored file as it lies, and the copy
with the sign where the address says `?sign=<language>`. Whether an export asks
for it, and in which form, is the word of the leader of the course the run was
made in, and outside a course that of the account.
"""
import datetime as dt
import json
import sqlite3
from pathlib import Path

from my_app.lab import models as M
from my_app.lab.db import SessionLocal
from my_app.routes import latent_lab_recorder_routes, settings_routes
from my_app.services import parrot_service
from my_app.services import watermark_service as ws
from test_ai_sign import _ffmpeg, _marked, _picture, voice  # noqa: F401
from test_security_step2_isolation import (  # noqa: F401
    _account, _course, _final, _forbidden, _ok, _run, _scope_of, _seat, app, clean_schema, storage,
)


def _set(username, form):
    db = SessionLocal()
    db.query(M.User).filter_by(username=username).one().ai_sign = form
    db.commit()


def _put(storage, run_id, content, name="01_output_image.png"):
    """The run's own file, with this content."""
    path = next(storage.rglob(f"{run_id}/final/{name}"))
    path.write_bytes(content)
    return path


def test_a_picture_of_a_run_and_its_export(app, storage):  # noqa: F811
    course = _course("A")
    seat, neighbour = _seat(app, course, 1), _seat(app, course, 2)
    made = _run(seat, "run_700_aaaaaa")
    raw = _marked(_picture())
    path = _put(storage, "run_700_aaaaaa", raw)
    for address in ("/api/media/image/run_700_aaaaaa/0", _final(made, "run_700_aaaaaa")):
        assert seat.get(address).data == raw
        signed = seat.get(f"{address}?sign=de")
        _ok(signed)
        assert signed.data != raw and ws.carries_disclosure(signed.data)
        assert signed.mimetype == "image/png"
        assert signed.headers["Cache-Control"] == "no-store"
        # Whoever does not get the file does not get its signed copy either.
        _forbidden(neighbour.get(f"{address}?sign=de"))
    assert path.read_bytes() == raw


def test_a_step_of_a_latent_lab_run(app, tmp_path, monkeypatch):  # noqa: F811
    seat = _seat(app, _course("A"), 1)
    raw = _marked(_picture("JPEG"), entity="latent_lab_step")
    part = tmp_path / "002_step_01.jpg"
    part.write_bytes(raw)
    monkeypatch.setattr(latent_lab_recorder_routes, "resolve_part_path", lambda *a, **k: part)
    monkeypatch.setattr(latent_lab_recorder_routes, "resolve_safety_level", lambda: "adult")
    made = seat.post("/api/_probe/lab-run", json={"session_id": "lab_700_aaaaaa"}).get_json()
    address = f"/api/latent-lab/run/{made['run_id']}/part/0"
    assert seat.get(address).data == raw
    signed = seat.get(f"{address}?sign=de")
    _ok(signed)
    assert signed.data != raw and ws.carries_disclosure(signed.data)
    assert signed.headers["Cache-Control"] == "no-store"
    assert "Content-Disposition" not in signed.headers


def test_the_sung_answer_begins_with_the_announcement(app, tmp_path, voice):  # noqa: F811
    seat = _seat(app, _course("A"), 1)
    recording_id, directory = parrot_service.new_recording_dir()
    raw = _marked(_ffmpeg(tmp_path, "wav", "-f", "lavfi", "-i", "sine=f=220:d=1"),
                  entity="output_audio")
    Path(directory, "sung-1.wav").write_bytes(raw)
    parrot_service.write_owner(directory, _scope_of(seat))
    address = f"/api/parrot/sung/{recording_id}"
    assert seat.get(address).data == raw
    signed = seat.get(f"{address}?sign=fr")
    _ok(signed)
    assert voice == ["fr"]
    assert len(signed.data) > len(raw) * 1.5 and ws.carries_disclosure(signed.data)


def test_the_export_follows_the_leader_of_the_course(app, storage):  # noqa: F811
    app.register_blueprint(settings_routes.settings_bp)
    shows, shows_not = _course("A"), _course("B")
    leader = _account(app, M.Role.educator, "leader", leads=shows)
    _account(app, M.Role.educator, "other", leads=shows_not)
    _set("leader", "chip")
    _run(_seat(app, shows, 1), "run_701_aaaaaa")
    _run(_seat(app, shows_not, 1), "run_702_aaaaaa")
    _run(_seat(app, shows, 2), "run_703_aaaaaa")
    record = next(storage.rglob("run_703_aaaaaa/metadata.json"))
    kept = json.loads(record.read_text(encoding="utf-8"))
    del kept["owner_scope"]
    record.write_text(json.dumps(kept), encoding="utf-8")
    _run(leader, "run_704_aaaaaa")
    admin = _account(app, M.Role.admin, "root")
    _set("root", "band")

    def says(run_id):
        answer = admin.get(f"/api/settings/sessions/{run_id}")
        _ok(answer)
        return answer.get_json()["ai_sign"]

    assert says("run_701_aaaaaa") == "chip"
    assert says("run_702_aaaaaa") is None
    # The leader's own use, a run of nobody's, and one whose course is gone.
    assert says("run_704_aaaaaa") == "chip"
    assert says("run_703_aaaaaa") is None
    _set("leader", "band")
    assert says("run_701_aaaaaa") == says("run_704_aaaaaa") == "band"
    db = SessionLocal()
    db.delete(db.get(M.Course, shows))
    db.commit()
    assert says("run_701_aaaaaa") is None
    # The account's id, given to somebody who came later.
    db.query(M.User).filter_by(username="leader").one().created_at = dt.datetime(2030, 1, 1)
    db.commit()
    assert says("run_704_aaaaaa") is None


def test_the_switch_of_a_course_goes_to_its_leader(tmp_path, monkeypatch):
    """For some hours of 2026-12-23 the course had it: its leader gets it, as
    the band, and nobody else; a second start changes nothing."""
    from sqlalchemy import create_engine

    from my_app.lab import db as lab_db

    path = tmp_path / "old.sqlite"
    with sqlite3.connect(path) as con:
        con.executescript("""
            CREATE TABLE users (id INTEGER PRIMARY KEY, username VARCHAR(120));
            CREATE TABLE courses (id INTEGER PRIMARY KEY, name VARCHAR(255) NOT NULL,
                                  ai_sign BOOLEAN NOT NULL DEFAULT 0);
            CREATE TABLE course_educators (id INTEGER PRIMARY KEY, course_id INTEGER, user_id INTEGER);
            INSERT INTO users VALUES (1, 'leads'), (2, 'leads_another'), (3, 'root');
            INSERT INTO courses VALUES (1, 'A', 0), (2, 'B', 1), (3, 'C', 0);
            INSERT INTO course_educators VALUES (1, 1, 1), (2, 2, 1), (3, 3, 2);
        """)
    monkeypatch.setattr(lab_db, "engine", create_engine(f"sqlite:///{path}"))

    def kept():
        with sqlite3.connect(path) as con:
            assert [r[1] for r in con.execute("PRAGMA table_info(courses)")] == ["id", "name"]
            return con.execute("SELECT id, ai_sign FROM users ORDER BY id").fetchall()

    lab_db._ai_sign_to_accounts()
    assert kept() == [(1, "band"), (2, ""), (3, "")]
    with sqlite3.connect(path) as con:
        con.execute("UPDATE users SET ai_sign = '' WHERE id = 1")
    lab_db._ai_sign_to_accounts()
    assert kept() == [(1, ""), (2, ""), (3, "")]
