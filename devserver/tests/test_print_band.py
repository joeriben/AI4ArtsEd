"""The band under a printed picture (2026-12-23; lab/print_band.py,
services/run_sheet.py, ARCHITECTURE PART 36, section 12): the setting of a
course leader, and what a run says about one of its media."""
import json
import sqlite3
from pathlib import Path

import pytest

from my_app.lab import models as M
from my_app.lab import print_band
from my_app.lab.db import SessionLocal
from my_app.routes import settings_routes
from my_app.services.run_sheet import sheet_of
from test_security_step2_isolation import (  # noqa: F401
    _account, _course, _forbidden, _ok, _run, _seat, app, clean_schema, storage,
)

EVERY = list(print_band.PARTS)


@pytest.mark.parametrize("parts, stored", [
    (None, "-"), ([], ""), (["date", "model"], "model,date"), (EVERY, print_band.ALL)])
def test_a_setting_is_stored_and_read(parts, stored):
    assert print_band.stored_as(parts) == stored
    assert print_band.parts_of(stored) == (None if parts is None else [p for p in EVERY if p in parts])


def test_every_part_fits_the_column():
    assert len(print_band.ALL) <= M.User.__table__.c.print_band.type.length


def test_an_older_file_gets_the_column_with_every_part(tmp_path, monkeypatch):
    from sqlalchemy import create_engine

    from my_app.lab import db as lab_db

    path = tmp_path / "old.sqlite"
    with sqlite3.connect(path) as con:
        con.executescript("CREATE TABLE users (id INTEGER PRIMARY KEY);"
                          "INSERT INTO users (id) VALUES (1);")
    monkeypatch.setattr(lab_db, "engine", create_engine(f"sqlite:///{path}"))
    lab_db._ensure_columns(lab_db._LATER_COLUMNS)
    lab_db._ensure_columns(lab_db._LATER_COLUMNS)
    with sqlite3.connect(path) as con:
        assert con.execute("SELECT print_band FROM users").fetchall() == [(print_band.ALL,)]


def _run_made(storage, run_id, entities, **record):  # noqa: F811
    """The record of a run with these entities: `(type, content, metadata)`."""
    path = next(storage.rglob(f"{run_id}/metadata.json"))
    kept = json.loads(path.read_text(encoding="utf-8"))
    kept["entities"] = []
    for number, (kind, content, about) in enumerate(entities, 1):
        name = f"{number:02d}_{kind}.{'png' if isinstance(content, bytes) else 'txt'}"
        file = path.parent / "final" / name
        file.write_bytes(content if isinstance(content, bytes) else content.encode("utf-8"))
        kept["entities"].append({"sequence": number, "type": kind, "filename": name,
                                 "timestamp": f"2026-12-23T14:0{number}:00", "metadata": about})
    kept.update(record)
    path.write_text(json.dumps(kept), encoding="utf-8")


def test_each_picture_of_a_run_says_its_own(app, storage):  # noqa: F811
    course = _course("A")
    seat, neighbour = _seat(app, course, 1), _seat(app, course, 2)
    run = "run_800_aaaaaa"
    _run(seat, run)
    _run_made(storage, run, [
        ("input", "ein Haus", {}),
        ("interception", "ein Haus, lang beschrieben", {}),
        ("generation_prompt", "a house, described at length", {}),
        ("output_image", b"1", {"config": "sd35_large", "seed": 7, "steps": 25, "cfg": 4.5}),
        ("input", "ein Baum", {}),
        ("interception", "ein Baum", {}),
        ("output_image", b"2", {"config": "flux2", "seed": -1}),
    ], safety_level="open", models_used={"stage4_output": "flux2"})
    address = f"/api/media/sheet/{run}"
    first = seat.get(f"{address}/0?type=image")
    _ok(first)
    said = first.get_json()
    assert said["original"] == "ein Haus" and said["interception"] == "ein Haus, lang beschrieben"
    assert said["prompt"] == "a house, described at length"
    assert (said["steps"], said["cfg"], said["seed"]) == (25, 4.5, 7)
    assert said["models"][0] == "sd35_large" and said["made_at"] == "2026-12-23T14:04:00"
    last = seat.get(address).get_json()
    # Its own words, no seed that names none, and an interception that left
    # the words as they were is none.
    assert last["original"] == "ein Baum" and last["interception"] == "" and last["prompt"] == ""
    assert last["seed"] is last["steps"] is last["cfg"] is None and last["models"][0] == "flux2"
    assert seat.get(f"{address}/2").status_code == 404
    assert seat.get(f"{address}?type=video").status_code == 404
    _forbidden(neighbour.get(address))


def test_the_words_stay_away_where_the_level_does_not_open_the_run(app, storage, monkeypatch):  # noqa: F811
    from my_app.routes import media_routes
    seat = _seat(app, _course("A"), 1)
    run = "run_801_aaaaaa"
    _run(seat, run)
    _run_made(storage, run, [("input", "ein Haus", {}), ("output_image", b"1", {"seed": 7})],
              safety_level="adult")
    monkeypatch.setattr(media_routes, "_entity_refusal", lambda *a: "")
    monkeypatch.setattr(media_routes, "resolve_safety_level", lambda: "kids")
    said = seat.get(f"/api/media/sheet/{run}").get_json()
    assert said["original"] == "" and said["seed"] == 7
    # A medium that is not handed out says nothing either.
    monkeypatch.setattr(media_routes, "_entity_refusal", lambda *a: "withheld")
    assert seat.get(f"/api/media/sheet/{run}").status_code == 403


def test_an_instrument_names_its_prompts_and_the_seed_it_drew():
    medium = {"type": "output_image", "filename": "01.png", "timestamp": "2026-12-23T14:00:00"}
    said = sheet_of({
        "type": "latent_lab", "latent_lab_tool": "concept_algebra", "entities": [medium],
        "parameters": {"prompt_a": "König", "prompt_b": "Mann", "prompt_c": " Frau ", "seed": -1,
                       "steps": 25, "cfg": 4.5},
        "results": {"seed": 99},
    }, medium, None)
    assert said["original"] == "König / Mann / Frau" and said["interception"] == ""
    assert (said["steps"], said["cfg"], said["seed"]) == (25, 4.5, 99)
    assert said["models"] == ["concept_algebra"]


def test_a_generation_notes_its_numbers_on_the_media_it_made(tmp_path):
    from my_app.services.pipeline_recorder import LivePipelineRecorder
    recorder = LivePipelineRecorder.__new__(LivePipelineRecorder)
    recorder.metadata = {"entities": [
        {"type": "output_image", "metadata": {"seed": 1}},
        {"type": "input", "metadata": {}},
        {"type": "output_image", "metadata": {"seed": 2}},
    ]}
    saved = []
    recorder._save_metadata = lambda: saved.append(1)
    recorder.note_numbers(1, {"steps": 25, "cfg": None, "license": "x"})
    assert [e["metadata"] for e in recorder.metadata["entities"]] == [
        {"seed": 1}, {}, {"seed": 2, "steps": 25}]
    recorder.note_numbers(1, None)
    recorder.note_numbers(3, {"steps": 25, "cfg": 4.5})
    assert saved == [1]


def test_the_export_follows_the_setting_of_the_run(app, storage):  # noqa: F811
    app.register_blueprint(settings_routes.settings_bp)
    course = _course("A")
    leader = _account(app, M.Role.educator, "leader", leads=course)
    _run(_seat(app, course, 1), "run_810_aaaaaa")
    _run(leader, "run_811_aaaaaa")
    admin = _account(app, M.Role.admin, "root")

    def set_for(name, parts):
        db = SessionLocal()
        db.query(M.User).filter_by(username=name).one().print_band = print_band.stored_as(parts)
        db.commit()

    def session(run_id):
        answer = admin.get(f"/api/settings/sessions/{run_id}")
        _ok(answer)
        return answer.get_json()

    assert session("run_810_aaaaaa")["print_band"] == EVERY
    set_for("root", None)
    set_for("leader", ["model"])
    assert session("run_810_aaaaaa")["print_band"] == session("run_811_aaaaaa")["print_band"] == ["model"]
    set_for("leader", None)
    assert session("run_810_aaaaaa")["print_band"] is None
    picture = next(e for e in session("run_810_aaaaaa")["entities"] if e["type"] == "output_image")
    assert picture["sheet"]["made_at"] and picture["sheet"]["original"] == ""
    # A course that is gone has nobody's setting left: every part.
    db = SessionLocal()
    db.delete(db.get(M.Course, course))
    db.commit()
    assert session("run_810_aaaaaa")["print_band"] == EVERY
