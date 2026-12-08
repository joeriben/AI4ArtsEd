"""The Flow board kept per place or account (services/flow_board_store.py,
routes/flow_board_routes.py)."""
import json
from datetime import datetime, timedelta, timezone

import pytest
from flask import Flask

import config
from my_app.services import flow_board_store as store
from my_app.services import research_retention as rr

PLACE = {"owner_id": -7, "owner_stamp": "2026-12-01T09:00:00+00:00",
         "course_id": 3, "course_stamp": "2026-11-30T08:00:00+00:00"}
OTHER_PLACE = {**PLACE, "owner_id": -8}
LEADER_IN_COURSE = {"owner_id": 2, "owner_stamp": "2026-10-01T00:00:00+00:00",
                    "course_id": 3, "course_stamp": "2026-11-30T08:00:00+00:00"}
LEADER_OWN_USE = {**LEADER_IN_COURSE, "course_id": None, "course_stamp": None}


@pytest.fixture
def dirs(tmp_path, monkeypatch):
    exports = tmp_path / "exports"
    uploads = exports / "uploads_tmp"
    uploads.mkdir(parents=True)
    monkeypatch.setattr(config, "EXPORTS_DIR", exports)
    monkeypatch.setattr(config, "UPLOADS_TMP_DIR", uploads)
    monkeypatch.setattr(config, "RESEARCH_DATA_RETENTION", rr.RETENTION_PERMANENT)
    monkeypatch.setattr(store, "_DROPPED_OWNERS", set())
    monkeypatch.setattr(store, "_DROPPED_COURSES", set())
    return exports, uploads


def _upload(uploads, upload_id, verdict_levels=("kids",)):
    (uploads / f"{upload_id}.png").write_bytes(b"\x89PNG picture " + upload_id.encode())
    (uploads / f"{upload_id}.verdict.json").write_text(json.dumps(
        {"levels": {lv: {"passed": True} for lv in verdict_levels}}))


def _board(*items):
    return {"items": list(items), "bubbles": [], "zone": {"x": 1, "y": 2, "r": 240}}


def _text(text):
    return {"id": "t1", "kind": "text", "x": 10, "y": 20, "w": 200, "h": 100, "text": text}


def _image(upload_id, path="/somewhere/else.png"):
    return {"id": "i1", "kind": "image", "x": 0, "y": 0, "w": 190, "h": 150,
            "imageId": upload_id, "src": f"/api/media/uploads/{upload_id}", "path": path}


def _board_of(owner):
    """The board as the route hands it back, pictures laid."""
    board, _revision, _level = store.load(owner)
    if board is not None:
        store.lay_pictures(owner, board)
    return board


# --- owner ------------------------------------------------------------------
def test_owner_from_scope():
    assert store.owner_of(None) is None
    assert store.owner_of({"user_id": None}) is None
    assert store.owner_of({"user_id": -7, "user_stamp": "s", "course_id": 3,
                           "course_stamp": "c", "role": "participant", "place_id": 7}) == {
        "owner_id": -7, "owner_stamp": "s", "course_id": 3, "course_stamp": "c"}
    assert store.owner_of({"user_id": 2, "user_stamp": "s", "course_id": None,
                           "course_stamp": "stale"})["course_stamp"] is None


# --- save and load ------------------------------------------------------------
def test_round_trip_and_revisions(dirs):
    assert store.load(PLACE) == (None, 0, None)
    assert store.save(PLACE, _board(_text("Sonntagmorgen")), 0, "kids") == (store.SAVED, 1)
    board, revision, level = store.load(PLACE)
    assert revision == 1 and level == "kids" and board["items"][0]["text"] == "Sonntagmorgen"
    assert board["zone"] == {"x": 1, "y": 2, "r": 240}
    # A window that saved on revision 0 is stale now; the board stays as it is.
    assert store.save(PLACE, _board(_text("old window")), 0, "kids") == (store.STALE, 1)
    assert _board_of(PLACE)["items"][0]["text"] == "Sonntagmorgen"
    assert store.save(PLACE, _board(_text("next")), 1, "kids") == (store.SAVED, 2)


def test_a_window_does_not_conflict_with_itself(dirs):
    # A page that goes away while a save is under way sends its last state
    # beside it, on the same revision; the two arrive in either order.
    assert store.save(PLACE, _board(_text("a")), 0, "kids", "w1", 1) == (store.SAVED, 1)
    # Later first, then the earlier one: the later stays.
    assert store.save(PLACE, _board(_text("c")), 1, "kids", "w1", 3) == (store.SAVED, 2)
    assert store.save(PLACE, _board(_text("b")), 1, "kids", "w1", 2) == (store.SUPERSEDED, 2)
    assert _board_of(PLACE)["items"][0]["text"] == "c"
    # Earlier first, then the later one on the same old revision: taken.
    assert store.save(PLACE, _board(_text("d")), 2, "kids", "w1", 4) == (store.SAVED, 3)
    assert store.save(PLACE, _board(_text("e")), 2, "kids", "w1", 5) == (store.SAVED, 4)
    assert _board_of(PLACE)["items"][0]["text"] == "e"
    # Another window saved in between: the first window is stale again.
    assert store.save(PLACE, _board(_text("other")), 4, "kids", "w2", 1) == (store.SAVED, 5)
    assert store.save(PLACE, _board(_text("f")), 4, "kids", "w1", 6) == (store.STALE, 5)
    assert _board_of(PLACE)["items"][0]["text"] == "other"
    # A window id that is no id is no window: the revision alone decides.
    assert store.save(PLACE, _board(_text("g")), 4, "kids", "../x", 7) == (store.STALE, 5)
    assert store.save(PLACE, _board(_text("g")), 4, "kids", "w2", True) == (store.STALE, 5)


def test_each_owner_and_course_keeps_its_own(dirs):
    store.save(PLACE, _board(_text("place 7")), 0, "kids")
    store.save(OTHER_PLACE, _board(_text("place 8")), 0, "kids")
    store.save(LEADER_IN_COURSE, _board(_text("leader in course")), 0, "kids")
    store.save(LEADER_OWN_USE, _board(_text("leader own use")), 0, "kids")
    assert _board_of(PLACE)["items"][0]["text"] == "place 7"
    assert _board_of(OTHER_PLACE)["items"][0]["text"] == "place 8"
    assert _board_of(LEADER_IN_COURSE)["items"][0]["text"] == "leader in course"
    assert _board_of(LEADER_OWN_USE)["items"][0]["text"] == "leader own use"
    # A place made later under the same id is another place.
    assert store.load({**PLACE, "owner_stamp": "2026-12-05T00:00:00+00:00"}) == (None, 0, None)


def test_invalid_and_too_large(dirs, monkeypatch):
    assert store.save(PLACE, ["not", "a", "board"], 0, "kids")[0] == store.INVALID
    assert store.save(PLACE, _board(), "0", "kids")[0] == store.INVALID
    monkeypatch.setattr(store, "MAX_BOARD_BYTES", 100)
    assert store.save(PLACE, _board(_text("x" * 200)), 0, "kids")[0] == store.TOO_LARGE
    assert store.load(PLACE) == (None, 0, None)


# --- pictures -----------------------------------------------------------------
def test_pictures_outlive_the_upload_directory(dirs):
    _exports, uploads = dirs
    _upload(uploads, "abc-123")
    assert store.save(PLACE, _board(_image("abc-123")), 0, "kids")[0] == store.SAVED
    # What 2_start_comfyui.sh does to the uploads:
    for path in uploads.iterdir():
        path.unlink()
    item = _board_of(PLACE)["items"][0]
    assert item["path"] == str(uploads / "abc-123.png")
    assert (uploads / "abc-123.png").read_bytes().startswith(b"\x89PNG picture abc-123")
    assert json.loads((uploads / "abc-123.verdict.json").read_text())["levels"]["kids"]["passed"]


def test_the_path_is_never_the_pages(dirs):
    _exports, uploads = dirs
    _upload(uploads, "abc")
    store.save(PLACE, _board(_image("abc", path="/etc/passwd")), 0, "kids")
    record = json.loads(next((config.EXPORTS_DIR / "flow_boards").glob("*/board.json")).read_text())
    assert "path" not in record["board"]["items"][0]
    assert _board_of(PLACE)["items"][0]["path"] == str(uploads / "abc.png")


def test_a_picture_gone_everywhere_gets_no_path(dirs):
    store.save(PLACE, _board(_image("never-uploaded")), 0, "kids")
    item = _board_of(PLACE)["items"][0]
    assert "path" not in item


def test_a_picture_taken_off_the_board_loses_its_copy(dirs):
    _exports, uploads = dirs
    _upload(uploads, "keep")
    _upload(uploads, "drop")
    second = {**_image("drop"), "id": "i2"}
    store.save(PLACE, _board(_image("keep"), second), 0, "kids")
    kept = next((config.EXPORTS_DIR / "flow_boards").glob("*/uploads"))
    assert {p.name for p in kept.iterdir()} == {
        "keep.png", "keep.verdict.json", "drop.png", "drop.verdict.json"}
    store.save(PLACE, _board(_image("keep")), 1, "kids")
    assert {p.name for p in kept.iterdir()} == {"keep.png", "keep.verdict.json"}


def test_an_id_that_is_no_upload_id_is_not_followed(dirs):
    store.save(PLACE, _board(_image("../../lab")), 0, "kids")
    assert not list((config.EXPORTS_DIR / "flow_boards").glob("*/uploads"))


# --- retention ----------------------------------------------------------------
def test_permanent_keeps_without_a_stamp(dirs):
    store.save(PLACE, _board(_text("x")), 0, "kids")
    assert store.sweep(datetime.now(timezone.utc) + timedelta(days=400)) == 0
    assert _board_of(PLACE) is not None


def test_24h_stamps_once_and_the_sweep_deletes(dirs, monkeypatch):
    _exports, uploads = dirs
    monkeypatch.setattr(config, "RESEARCH_DATA_RETENTION", rr.RETENTION_24H)
    _upload(uploads, "pic")
    store.save(PLACE, _board(_image("pic")), 0, "kids")
    path = next((config.EXPORTS_DIR / "flow_boards").glob("*/board.json"))
    first = json.loads(path.read_text())["retention"]
    store.save(PLACE, _board(_image("pic")), 1, "kids")
    assert json.loads(path.read_text())["retention"] == first
    # A stamp outlives a switch back to permanent.
    monkeypatch.setattr(config, "RESEARCH_DATA_RETENTION", rr.RETENTION_PERMANENT)
    assert store.sweep(datetime.now(timezone.utc)) == 0
    assert store.sweep(datetime.now(timezone.utc) + timedelta(hours=24)) == 1
    assert not path.parent.exists()
    assert store.load(PLACE) == (None, 0, None)


def test_a_board_from_before_the_switch_stays_unstamped(dirs, monkeypatch):
    store.save(PLACE, _board(_text("x")), 0, "kids")
    monkeypatch.setattr(config, "RESEARCH_DATA_RETENTION", rr.RETENTION_24H)
    store.save(PLACE, _board(_text("y")), 1, "kids")
    path = next((config.EXPORTS_DIR / "flow_boards").glob("*/board.json"))
    assert "retention" not in json.loads(path.read_text())
    assert store.sweep(datetime.now(timezone.utc) + timedelta(days=3)) == 0


def test_a_copy_keeps_the_time_of_its_upload(dirs):
    import os
    _exports, uploads = dirs
    _upload(uploads, "old")
    then = datetime.now(timezone.utc).timestamp() - 20 * 3600
    for name in ("old.png", "old.verdict.json"):
        os.utime(uploads / name, (then, then))
    store.save(PLACE, _board(_image("old")), 0, "kids")
    for name in ("old.png", "old.verdict.json"):
        (uploads / name).unlink()
    _board_of(PLACE)
    assert abs((uploads / "old.png").stat().st_mtime - then) < 2
    assert abs((uploads / "old.verdict.json").stat().st_mtime - then) < 2


def test_the_retention_sweep_takes_the_boards(dirs, monkeypatch):
    monkeypatch.setattr(config, "RESEARCH_DATA_RETENTION", rr.RETENTION_24H)
    store.save(PLACE, _board(_text("x")), 0, "kids")
    assert rr.sweep_boards(datetime.now(timezone.utc) + timedelta(hours=24)) == 1


# --- deletion -----------------------------------------------------------------
def test_drop_owned_and_drop_in_course(dirs):
    store.save(PLACE, _board(_text("a")), 0, "kids")
    store.save(OTHER_PLACE, _board(_text("b")), 0, "kids")
    store.save(LEADER_IN_COURSE, _board(_text("c")), 0, "kids")
    store.save(LEADER_OWN_USE, _board(_text("d")), 0, "kids")
    assert store.drop_owned([(PLACE["owner_id"], PLACE["owner_stamp"])]) == 1
    assert store.load(PLACE) == (None, 0, None)
    assert store.drop_in_course(3, LEADER_IN_COURSE["course_stamp"]) == 2
    assert store.load(OTHER_PLACE) == (None, 0, None)
    assert store.load(LEADER_IN_COURSE) == (None, 0, None)
    assert _board_of(LEADER_OWN_USE)["items"][0]["text"] == "d"


def test_a_save_after_the_deletion_does_not_write_the_board_again(dirs):
    # A save that was under way when the course or the account went.
    store.drop_owned([(PLACE["owner_id"], PLACE["owner_stamp"])])
    assert store.save(PLACE, _board(_text("late")), 0, "kids") == (store.GONE, 0)
    store.drop_in_course(3, LEADER_IN_COURSE["course_stamp"])
    assert store.save(LEADER_IN_COURSE, _board(_text("late")), 0, "kids") == (store.GONE, 0)
    assert store.save(OTHER_PLACE, _board(_text("late")), 0, "kids") == (store.GONE, 0)
    assert not list((config.EXPORTS_DIR / "flow_boards").glob("*/board.json"))
    # Own use and another course are not touched.
    assert store.save(LEADER_OWN_USE, _board(_text("d")), 0, "kids") == (store.SAVED, 1)
    other_course = {**LEADER_IN_COURSE, "course_id": 4}
    assert store.save(other_course, _board(_text("e")), 0, "kids") == (store.SAVED, 1)


def test_a_folder_loses_its_pictures_before_its_record(dirs, monkeypatch):
    _exports, uploads = dirs
    _upload(uploads, "pic")
    store.save(PLACE, _board(_image("pic")), 0, "kids")
    board_dir = next((config.EXPORTS_DIR / "flow_boards").glob("*/board.json")).parent
    removed = []
    real_rmtree = store.shutil.rmtree

    def failing_rmtree(path, *args, **kwargs):
        removed.append(path)
        if path == board_dir:
            raise OSError("disk")
        return real_rmtree(path, *args, **kwargs)
    monkeypatch.setattr(store.shutil, "rmtree", failing_rmtree)
    assert store.drop_owned([(PLACE["owner_id"], PLACE["owner_stamp"])]) == -1
    assert removed[0] == board_dir / "uploads"
    assert not (board_dir / "uploads").exists() and not (board_dir / "board.json").exists()


# --- the route ----------------------------------------------------------------
@pytest.fixture
def client(dirs, monkeypatch):
    from my_app.routes import flow_board_routes
    scope = {"user_id": -7, "user_stamp": PLACE["owner_stamp"], "role": "participant",
             "course_id": 3, "course_stamp": PLACE["course_stamp"], "place_id": 7}
    holder = {"scope": scope}
    monkeypatch.setattr(flow_board_routes, "current_owner_scope", lambda: holder["scope"])
    import my_app.services.safety_level_resolver as resolver
    monkeypatch.setattr(resolver, "resolve_safety_level", lambda: "kids")
    app = Flask(__name__)
    app.register_blueprint(flow_board_routes.flow_board_bp)
    return app.test_client(), holder


def test_route(client):
    http, holder = client
    token = store.owner_token(PLACE)
    assert http.get("/api/flow/board").get_json() == {
        "board": None, "revision": 0, "held": False, "owner": token}
    r = http.put("/api/flow/board", json={"board": _board(_text("hi")), "revision": 0,
                                          "owner": token})
    assert r.status_code == 200 and r.get_json() == {"revision": 1, "owner": token}
    assert http.get("/api/flow/board").get_json()["board"]["items"][0]["text"] == "hi"
    r = http.put("/api/flow/board", json={"board": _board(), "revision": 0, "owner": token})
    assert r.status_code == 409 and r.get_json() == {"error": "stale", "revision": 1}
    r = http.put("/api/flow/board", json={"board": _board(_text("w")), "revision": 1,
                                          "owner": token, "window": "w1", "seq": 2})
    assert r.status_code == 200 and r.get_json() == {"revision": 2, "owner": token}
    r = http.put("/api/flow/board", json={"board": _board(), "revision": 1,
                                          "owner": token, "window": "w1", "seq": 1})
    assert r.status_code == 409 and r.get_json() == {"error": "superseded", "revision": 2}
    assert http.get("/api/flow/board").get_json()["board"]["items"][0]["text"] == "w"
    store.drop_owned([(PLACE["owner_id"], PLACE["owner_stamp"])])
    r = http.put("/api/flow/board", json={"board": _board(_text("late")), "revision": 2,
                                          "owner": token})
    assert r.status_code == 410 and r.get_json() == {"error": "gone"}
    store._DROPPED_OWNERS.clear()
    assert http.put("/api/flow/board", json={"board": 5, "revision": 2,
                                             "owner": token}).status_code == 400
    assert http.put("/api/flow/board", data="nope").status_code == 400
    holder["scope"] = None
    assert http.get("/api/flow/board").status_code == 401
    assert http.put("/api/flow/board", json={"board": _board(), "revision": 2,
                                             "owner": token}).status_code == 401


def test_a_save_made_for_another_owner_is_refused(client):
    """A leader changes course in the header while Flow is open: the page's
    next save names the course it was made in, and is refused rather than
    written into the course chosen now."""
    http, holder = client
    holder["scope"] = {"user_id": 2, "user_stamp": LEADER_IN_COURSE["owner_stamp"],
                       "role": "educator", "course_id": 3,
                       "course_stamp": LEADER_IN_COURSE["course_stamp"]}
    in_course = http.get("/api/flow/board").get_json()["owner"]
    r = http.put("/api/flow/board", json={"board": _board(_text("course 3")), "revision": 0,
                                          "owner": in_course, "window": "w1", "seq": 1})
    assert r.status_code == 200
    holder["scope"] = {**holder["scope"], "course_id": None, "course_stamp": None}
    r = http.put("/api/flow/board", json={"board": _board(_text("course 3")), "revision": 1,
                                          "owner": in_course, "window": "w1", "seq": 2})
    assert r.status_code == 409 and r.get_json() == {"error": "moved"}
    assert _board_of(LEADER_OWN_USE) is None
    own_use = http.get("/api/flow/board").get_json()["owner"]
    assert own_use != in_course
    # Back in the course, the same window's save on that course's board: it
    # was that board's last writer, and the owner is what refuses it, not the
    # revision.
    holder["scope"] = {**holder["scope"], "course_id": 3,
                       "course_stamp": LEADER_IN_COURSE["course_stamp"]}
    r = http.put("/api/flow/board", json={"board": _board(_text("own use")), "revision": 0,
                                          "owner": own_use, "window": "w1", "seq": 3})
    assert r.status_code == 409 and r.get_json() == {"error": "moved"}
    assert _board_of(LEADER_IN_COURSE)["items"][0]["text"] == "course 3"
    assert http.put("/api/flow/board", json={"board": _board(),
                                             "revision": 1}).status_code == 409


def test_a_board_saved_at_a_looser_level_stays_back(client, monkeypatch):
    http, _holder = client
    import my_app.services.safety_level_resolver as resolver
    token = store.owner_token(PLACE)
    store.save(PLACE, _board(_text("written at youth")), 0, "youth")
    assert http.get("/api/flow/board").get_json() == {
        "board": None, "revision": 1, "held": True, "owner": token}
    monkeypatch.setattr(resolver, "resolve_safety_level", lambda: "youth")
    assert http.get("/api/flow/board").get_json()["board"] is not None
    # The stricter session, given nothing, says so, and its save replaces the
    # board at its own level.
    monkeypatch.setattr(resolver, "resolve_safety_level", lambda: "kids")
    r = http.put("/api/flow/board", json={"board": _board(_text("written at kids")),
                                          "revision": 1, "owner": token, "held": True})
    assert r.get_json() == {"revision": 2, "owner": token}
    assert http.get("/api/flow/board").get_json()["board"]["items"][0]["text"] == "written at kids"


def test_a_stricter_session_leaves_the_looser_level_on_a_board_it_was_given(dirs):
    """The course is tightened from youth to kids while a page holds the
    board it was given at youth: its save keeps the board at youth, and a kids
    session elsewhere is not handed it. The same holds for a resolver that
    answers the strictest level for a fault."""
    assert store.save(PLACE, _board(_text("at youth")), 0, "youth") == (store.SAVED, 1)
    assert store.save(PLACE, _board(_text("moved at kids")), 1, "kids") == (store.SAVED, 2)
    assert store.load(PLACE)[2] == "youth"
    # Claiming to have been given nothing changes nothing where the board kept
    # now opens at the saving level.
    assert store.save(PLACE, _board(_text("youth again")), 2, "youth", held=True)[0] == store.SAVED
    assert store.load(PLACE)[2] == "youth"
    # A looser save is kept at the looser level.
    assert store.save(PLACE, _board(_text("adult")), 3, "adult")[0] == store.SAVED
    assert store.load(PLACE)[2] == "adult"
    # Given nothing at kids (the board stays back there): kept at kids.
    assert store.save(PLACE, _board(_text("fresh")), 4, "kids", held=True)[0] == store.SAVED
    assert store.load(PLACE)[2] == "kids"


def test_a_stricter_board_opens_at_a_looser_level(client, monkeypatch):
    http, _holder = client
    import my_app.services.safety_level_resolver as resolver
    store.save(PLACE, _board(_text("written at kids")), 0, "kids")
    for level in ("youth", "adult", "research"):
        monkeypatch.setattr(resolver, "resolve_safety_level", lambda level=level: level)
        assert http.get("/api/flow/board").get_json()["board"] is not None


def test_the_route_lays_the_pictures(client, dirs):
    http, _holder = client
    _exports, uploads = dirs
    _upload(uploads, "routed")
    store.save(PLACE, _board(_image("routed")), 0, "kids")
    for path in uploads.iterdir():
        path.unlink()
    item = http.get("/api/flow/board").get_json()["board"]["items"][0]
    assert item["path"] == str(uploads / "routed.png") and (uploads / "routed.png").exists()
