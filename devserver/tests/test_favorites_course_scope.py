"""The favourites strip lists the favourites of the course chosen in the
header (project lead, 2026-11-22: „sollte ich nicht wenn ich einen meiner Workshops
anklicke nur die Favoriten dieses Workshops sehen“; services/favorites_scope.py).

A favourite records the course it was kept in, or none for the own use of its
account. One kept before 2026-11-22 records nothing: kept by a place, it
belongs to the course of the place; kept by any other account, to the own use
of that account (project lead, 2026-11-22: „eigene Nutzung meines Kontos“).

The sign-in here is the real one of the lab database (tests/lab_sign_in.py);
what a note says and what a run holds are not tested here
(test_favorites_ownership.py, test_favorites_note_intake.py).
"""
import json
import sys
from pathlib import Path

import pytest
from flask import Flask

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import config
from my_app.lab import models as M
from my_app.lab.db import SessionLocal, init_db
from my_app.lab.auth_service import PlacePrincipal, account_stamp
from my_app.lab.place_codes import course_stamp, place_stamp
from my_app.services.favorites_scope import Viewer, course_of, visible
from lab_sign_in import sign_in_as


# ── the rule itself ────────────────────────────────────────────────────────

C1 = (1, "2026-11-01T00:00:00+00:00")
C2 = (2, "2026-11-02T00:00:00+00:00")
LEADER, PLACE1, PLACE2, ADMIN, OTHER_LEADER = 10, 11, 12, 13, 14
STAMP = "s"


def _f(run_id, owner, course="unset"):
    fav = {"run_id": run_id, "owner_id": owner, "owner_stamp": STAMP, "device_id": None}
    if course != "unset":
        fav["course_id"] = course[0] if course else None
        fav["course_stamp"] = course[1] if course else None
    return fav


STORE = [
    _f("leader_c1", LEADER, C1),
    _f("leader_c2", LEADER, C2),
    _f("leader_own", LEADER, None),
    _f("leader_before", LEADER),            # kept before 2026-11-22
    _f("place1_before", PLACE1),            # kept before 2026-11-22
    _f("place1_now", PLACE1, C1),
    _f("place2_now", PLACE2, C2),
    _f("admin_c1", ADMIN, C1),
    _f("other_own", OTHER_LEADER, None),
    _f("c1_made_earlier", LEADER, (1, "2026-10-01T00:00:00+00:00")),
    {"run_id": "device_only", "owner_id": None, "owner_stamp": None, "device_id": "dev"},
    {"run_id": "ownerless", "owner_id": None, "owner_stamp": None, "device_id": None},
]
PLACES = {PLACE1: (STAMP, C1), PLACE2: (STAMP, C2)}


def _seen(viewer, mode):
    return {f["run_id"] for f in STORE if visible(f, viewer, mode)}


def _leader(course, led=None):
    return Viewer(LEADER, STAMP, "dev", "educator", course,
                  {C1, C2} if led is None else led, PLACES)


def test_mine_in_a_course_is_what_the_account_kept_there():
    assert _seen(_leader(C1), "per_user") == {"leader_c1"}
    assert _seen(_leader(C2), "per_user") == {"leader_c2"}


def test_mine_in_the_own_use_holds_what_was_kept_before_the_courses_were_recorded():
    assert _seen(_leader(None), "per_user") == {"leader_own", "leader_before", "device_only"}


def test_all_in_a_course_is_the_course_with_its_places():
    assert _seen(_leader(C1), "global") == {"leader_c1", "place1_before", "place1_now", "admin_c1"}


def test_the_checkbox_of_the_course_does_not_touch_the_favorites(world):
    """Project lead, 2026-11-22: „Favoriten zu schalten habe ich nicht autorisiert.“"""
    client, leader, c1, c2 = world
    assert SessionLocal().get(M.Course, c2.id).educator_can_view_participant_works is False
    _choose(client, leader, c2)
    assert _listed(client, "global") == {"place_before"}


def test_all_in_the_own_use_is_the_own_use_and_every_course_led():
    assert _seen(_leader(None), "global") == {
        "leader_own", "leader_before", "device_only",
        "leader_c1", "place1_before", "place1_now", "admin_c1",
        "leader_c2", "place2_now"}


def test_a_course_made_later_under_the_same_id_finds_nothing_of_the_one_before():
    assert "c1_made_earlier" not in _seen(_leader(C1), "global")
    assert "c1_made_earlier" not in _seen(_leader(None), "global")


def test_mine_for_a_place_is_what_it_kept():
    place = Viewer(PLACE1, STAMP, "tab", "participant", C1, {}, PLACES)
    assert _seen(place, "per_user") == {"place1_before", "place1_now"}


def test_all_for_a_place_is_its_course():
    """Project lead, 2026-11-22: „Plätze haben eine nUmschalter der die Kurs-Favs zeigt“."""
    assert _seen(Viewer(PLACE1, STAMP, "tab", "participant", C1, {}, PLACES), "global") == {
        "leader_c1", "place1_before", "place1_now", "admin_c1"}
    assert _seen(Viewer(PLACE2, STAMP, "tab", "participant", C2, {}, PLACES), "global") == {
        "leader_c2", "place2_now"}
    assert _seen(Viewer(PLACE1, STAMP, "tab", "participant", None, {}, PLACES), "global") == set()


ENDED = {"run_id": "ended_c1", "owner_id": None, "owner_stamp": None, "device_id": "tab",
         "course_id": C1[0], "course_stamp": C1[1]}


def test_a_star_from_an_ended_place_session_stays_in_its_course():
    """A tablet whose place sign-in ended keeps its stars on the device, with
    the course. The place entering again reaches them; a place of another
    course entered on the same tablet the same day does not, nor does a
    leader in the own use there."""
    def seen(viewer, mode):
        return visible(ENDED, viewer, mode)
    assert seen(Viewer(PLACE1, STAMP, "tab", "participant", C1, {}, {}), "per_user")
    assert not seen(Viewer(PLACE2, STAMP, "tab", "participant", C2, {}, {}), "global")
    assert not seen(Viewer(LEADER, STAMP, "tab", "educator", None, set(), PLACES), "global")
    # Its leader sees it under "All".
    assert seen(_leader(C1), "global")


def test_a_course_the_leader_does_not_lead_shows_nothing():
    assert _seen(_leader(C1, {C2}), "global") == set()


def test_an_account_made_under_the_id_of_a_deleted_place_is_no_place():
    places = {PLACE1: ("made later", C1), PLACE2: (STAMP, C2)}
    viewer = Viewer(LEADER, STAMP, "dev", "educator", C1, {C1: True, C2: True}, places)
    assert "place1_before" not in _seen(viewer, "global")


def test_an_admin_sees_what_a_course_leader_sees():
    """The admin's functions hold no favourites (2026-11-22): under "All" an
    admin sees the courses it leads and its own use."""
    admin_c1 = Viewer(ADMIN, STAMP, None, "admin", C1, {C1}, PLACES)
    assert _seen(admin_c1, "per_user") == {"admin_c1"}
    assert _seen(admin_c1, "global") == {"leader_c1", "place1_before", "place1_now", "admin_c1"}
    assert _seen(Viewer(ADMIN, STAMP, None, "admin", C2, {C1}, PLACES), "global") == set()
    admin = Viewer(ADMIN, STAMP, None, "admin", None, {C1}, PLACES)
    assert _seen(admin, "global") == {"leader_c1", "place1_before", "place1_now", "admin_c1"}


def test_without_an_account_a_device_sees_what_it_kept():
    device = Viewer(None, None, "dev", None, None, {}, {})
    assert _seen(device, "per_user") == _seen(device, "global") == {"device_only"}


def test_what_was_kept_without_an_account_and_a_device_is_listed_to_nobody():
    admin = Viewer(ADMIN, STAMP, None, "admin", None, set(), PLACES)
    assert "ownerless" not in _seen(admin, "global")
    assert "ownerless" not in _seen(_leader(None), "global")


def test_a_favourite_kept_before_the_courses_were_recorded():
    assert course_of(_f("x", PLACE1), PLACES) == C1
    assert course_of(_f("x", LEADER), PLACES) is None
    assert course_of(_f("x", PLACE1, None), PLACES) is None


# ── through the route, with the lab database ──────────────────────────────

class _Run:
    metadata = {}


@pytest.fixture()
def world(tmp_path, monkeypatch):
    init_db()
    db = SessionLocal()
    leader = M.User(username="scope-leader", role=M.Role.educator, password_hash="!", is_active=True)
    other = M.User(username="scope-other", role=M.Role.educator, password_hash="!", is_active=True)
    db.add_all([leader, other])
    db.flush()
    c1 = M.Course(name="Klasse 7b", safety_level="youth")
    c2 = M.Course(name="Kunst-AG", safety_level="youth", educator_can_view_participant_works=False)
    db.add_all([c1, c2])
    db.flush()
    db.add_all([M.CourseEducator(course_id=c1.id, user_id=leader.id, role_in_course=M.CourseRole.owner),
                M.CourseEducator(course_id=c2.id, user_id=leader.id, role_in_course=M.CourseRole.owner)])
    # A place is a number and a code without an account (UCD-615 Stage 1,
    # KONZEPT „Der Platz ist eine Nummer und ein Code“): its favourites are
    # kept under the place's id negated and the moment it was made.
    place = M.CourseMembership(course_id=c2.id, place_number=1)
    db.add(place)
    db.commit()

    monkeypatch.setattr(config, "JSON_STORAGE_DIR", tmp_path)
    (tmp_path / "favorites.json").write_text(json.dumps({"version": "1.0", "mode": "global", "favorites": [
        {"run_id": "leader_before", "owner_id": leader.id, "owner_stamp": account_stamp(leader),
         "device_id": None, "media_type": "audio"},
        {"run_id": "place_before", "owner_id": -place.id, "owner_stamp": place_stamp(place),
         "device_id": None, "media_type": "audio"},
        {"run_id": "other_c1", "owner_id": other.id, "owner_stamp": account_stamp(other),
         "device_id": None, "media_type": "audio", "course_id": c1.id, "course_stamp": course_stamp(c1)},
    ]}), encoding="utf-8")

    import my_app.routes.favorites_routes as favorites_routes
    monkeypatch.setattr(favorites_routes, "resolve_safety_level", lambda: "adult")
    monkeypatch.setattr(favorites_routes, "load_recorder", lambda run_id, base_path=None: _Run())
    monkeypatch.setattr(favorites_routes, "_keeps_media", lambda recorder, media_type: True)
    monkeypatch.setattr(favorites_routes, "_listable", lambda fav, recorder, level: True)
    monkeypatch.setattr(favorites_routes, "_picture_fields", lambda run_id, recorder, level: {})

    app = Flask(__name__)
    app.config["SECRET_KEY"] = "test"
    app.register_blueprint(favorites_routes.favorites_bp)
    client = app.test_client()
    yield client, leader, c1, c2
    for row in (place, leader, other, c1, c2):
        db.delete(db.merge(row))
    db.commit()


def _choose(client, user, course):
    with client.session_transaction() as s:
        sign_in_as(s, user.id)
        if course is None:
            s.pop("course_id", None)
            s.pop("course_stamp", None)
        else:
            s["course_id"] = course.id
            s["course_stamp"] = course_stamp(course)


def _listed(client, mode):
    r = client.get(f"/api/favorites?device_id=dev&view_mode={mode}")
    assert r.status_code == 200, r.get_json()
    return {f["run_id"] for f in r.get_json()["favorites"]}


def test_a_star_records_the_course_and_the_strip_follows_the_choice(world):
    client, leader, c1, c2 = world
    _choose(client, leader, c1)
    r = client.post("/api/favorites", json={"run_id": "kept_in_c1", "media_type": "audio", "device_id": "dev"})
    assert r.status_code == 201
    entry = next(f for f in json.loads((Path(config.JSON_STORAGE_DIR) / "favorites.json").read_text())["favorites"]
                 if f["run_id"] == "kept_in_c1")
    assert (entry["course_id"], entry["course_stamp"]) == (c1.id, course_stamp(c1))
    assert "course_id" not in r.get_json()["favorite"] or r.get_json()["favorite"]["course_id"] == c1.id

    assert _listed(client, "per_user") == {"kept_in_c1"}
    assert _listed(client, "global") == {"kept_in_c1", "other_c1"}

    _choose(client, leader, c2)
    assert _listed(client, "per_user") == set()
    assert _listed(client, "global") == {"place_before"}

    _choose(client, leader, None)
    assert _listed(client, "per_user") == {"leader_before"}
    assert _listed(client, "global") == {"leader_before", "kept_in_c1", "other_c1", "place_before"}


def test_the_strip_reads_the_courses_an_admin_leads(world):
    """An admin sees what a course leader sees (2026-11-22): the courses it
    leads, read with the request, and its own use, and no course it does
    not lead."""
    client, leader, c1, c2 = world
    db = SessionLocal()
    db.get(M.User, leader.id).role = M.Role.admin
    db.query(M.CourseEducator).filter(M.CourseEducator.course_id == c2.id).delete()
    db.commit()
    _choose(client, leader, None)
    assert _listed(client, "global") == {"leader_before", "other_c1"}
    _choose(client, leader, c2)
    assert _listed(client, "global") == set()


def test_a_place_sees_its_course_under_all(world, monkeypatch):
    client, leader, c1, c2 = world
    _choose(client, leader, c2)
    assert client.post("/api/favorites", json={"run_id": "kept_in_c2", "media_type": "audio",
                                               "device_id": "dev"}).status_code == 201
    db = SessionLocal()
    place = PlacePrincipal.of(db.query(M.CourseMembership)
                              .filter(M.CourseMembership.course_id == c2.id).one())
    import my_app.routes.favorites_routes as favorites_routes
    import my_app.lab.auth_service as auth_service
    monkeypatch.setattr(favorites_routes, "current_user", lambda: place)
    monkeypatch.setattr(auth_service, "current_user", lambda: place)
    monkeypatch.setattr(auth_service, "current_course_id", lambda: c2.id)
    assert _listed(client, "per_user") == {"place_before"}
    assert _listed(client, "global") == {"place_before", "kept_in_c2"}


def test_a_star_on_a_run_kept_in_another_course_moves_it_here(world):
    client, leader, c1, c2 = world
    _choose(client, leader, c1)
    assert client.post("/api/favorites", json={"run_id": "r", "media_type": "audio",
                                               "device_id": "dev"}).status_code == 201
    _choose(client, leader, c2)
    r = client.post("/api/favorites", json={"run_id": "r", "media_type": "audio", "device_id": "dev"})
    assert r.status_code == 201 and r.get_json()["favorite"]["may_change"] is True
    assert _listed(client, "per_user") == {"r"}
    _choose(client, leader, c1)
    assert _listed(client, "per_user") == set()
    # Starred again where it is kept, it is a favourite already.
    _choose(client, leader, c2)
    assert client.post("/api/favorites", json={"run_id": "r", "media_type": "audio",
                                               "device_id": "dev"}).status_code == 409


def test_a_star_into_a_course_deleted_meanwhile_is_refused(world, monkeypatch):
    client, leader, c1, c2 = world
    _choose(client, leader, c1)
    import my_app.routes.favorites_routes as favorites_routes
    monkeypatch.setattr(favorites_routes, "course_stands", lambda course: False)
    r = client.post("/api/favorites", json={"run_id": "late", "media_type": "audio", "device_id": "dev"})
    assert r.status_code == 409


def test_the_strip_says_when_the_courses_cannot_be_read(world, monkeypatch):
    client, leader, c1, c2 = world
    _choose(client, leader, c1)
    import my_app.routes.favorites_routes as favorites_routes

    def broken(*a, **k):
        raise RuntimeError("database locked")
    monkeypatch.setattr(favorites_routes, "request_viewer", broken)
    assert client.get("/api/favorites?device_id=dev&view_mode=global").status_code == 503
    assert client.post("/api/favorites", json={"run_id": "x", "media_type": "audio",
                                               "device_id": "dev"}).status_code == 503


# ── Together's two tools ───────────────────────────────────────────────────

def test_together_sees_only_the_favourites_the_request_sees(tmp_path, monkeypatch):
    from my_app.services.tool_registry import get_tool_registry
    monkeypatch.setattr(config, "JSON_STORAGE_DIR", tmp_path)
    (tmp_path / "favorites.json").write_text(json.dumps({"favorites": [
        {"run_id": "seen", "media_type": "audio", "user_note": "unser Lied"},
        {"run_id": "other_course", "media_type": "audio", "user_note": "fremd"},
    ]}), encoding="utf-8")
    reg = get_tool_registry()
    listed = reg.execute("lookup_shared_favorites", {}, level="adult",
                         context={"favorite_run_ids": ["seen"]})
    assert "run_id=seen" in listed and "other_course" not in listed and "fremd" not in listed
    refused = reg.execute("view_favorite", {"run_id": "other_course"}, level="adult",
                          context={"favorite_run_ids": ["seen"]})
    assert refused.startswith("Error: 'other_course' is not among")


def test_together_says_when_the_favourites_could_not_be_read(tmp_path, monkeypatch):
    from my_app.services.tool_registry import get_tool_registry
    monkeypatch.setattr(config, "JSON_STORAGE_DIR", tmp_path)
    (tmp_path / "favorites.json").write_text(json.dumps({"favorites": [
        {"run_id": "seen", "media_type": "audio"}]}), encoding="utf-8")
    reg = get_tool_registry()
    for ctx in ({"favorite_run_ids": None}, None):
        said = reg.execute("lookup_shared_favorites", {}, level="adult", context=ctx)
        assert said == "Error: the favorites this conversation sees could not be read."
        said = reg.execute("view_favorite", {"run_id": "seen"}, level="adult", context=ctx)
        assert said == "Error: the favorites this conversation sees could not be read."


def test_a_new_course_lets_its_leader_see_the_works_of_its_places():
    assert M.Course.__table__.c.educator_can_view_participant_works.default.arg is True


def test_deleting_a_course_takes_the_favourites_kept_in_it(tmp_path, monkeypatch):
    from my_app.services.favorites_store import drop_in_course, load_favorites
    monkeypatch.setattr(config, "JSON_STORAGE_DIR", tmp_path)
    (tmp_path / "favorites.json").write_text(json.dumps({"favorites": [
        {"run_id": "in_c1", "owner_id": 1, "course_id": 1, "course_stamp": "a"},
        {"run_id": "in_c1_before", "owner_id": 1, "course_id": 1, "course_stamp": "b"},
        {"run_id": "own", "owner_id": 1, "course_id": None, "course_stamp": None},
        {"run_id": "unrecorded", "owner_id": 1},
    ]}), encoding="utf-8")
    assert drop_in_course(1, "a") == 1
    assert [f["run_id"] for f in load_favorites()["favorites"]] == ["in_c1_before", "own", "unrecorded"]
