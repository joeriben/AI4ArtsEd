"""
Tests for the dates of a course (2026-11-21; lab/course_dates.py,
routes/courses_routes.py, routes/admin_course_dates_routes.py, lab/db.py
`_migrate_access_windows`).

Covers:
- A leader asks for a date; the course stays closed to its codes until the
  admin approves it, and is open during it alone. A date the admin asks for on
  a course page is a request as well (2026-11-22).
- The admin declines a request with a reason the leader reads, and takes an
  approval back; a running date taken back closes the course at once and
  ends the sessions of its places at their next request.
- Every admin route wants the admin role, and every one that changes a date
  the CSRF token; a leader reaches none of them. A decision on a date that
  changed meanwhile is 409, also where the leader withdrew it while the
  admin decided.
- An approved date replaces the approved dates of its course it overlaps,
  and the request names them to the admin; a date that only touches stays.
  The admin's own request replaces the same way once the admin approves it;
  the course page shows the admin the other courses' dates without names.
- An overlap with another course's date is shown, never refused: the leader
  sees the other courses' times without their names, the admin sees the
  course, its leader and the overlapping span.
- A leader withdraws a request and cancels an approved date not yet begun; a
  running date is ended by closing the access, which ends the open span the
  page shows, the approved dates that follow on without a break included.
- The course card's fields: open until the end of the approved dates that run
  and follow on, the running or next approved date, the requests waiting, the
  dates declined or taken back. An archived course shows none of them.
- A course holds at most course_dates.MAX_DATES_AHEAD dates ahead.
- Another leader reaches neither the dates nor the times of the course.
- Deleting a course deletes its dates.
- Autostart (2026-11-23): on by default; a date without it opens the course
  only when its leader opens it during the date, once, and carries no open
  span on; it changes until the date begins, an approval kept.
- Recurring dates (2026-11-23): requested as one series, checked as a whole,
  counted once on the gear, decided together or one by one, replacing what
  each date overlaps; withdrawn and switched together, what has begun kept.
- The dates of an older file get autostart and open as before.
- The window of an older file becomes an approved date to its end, once, and
  the column goes; a window that has ended, a value that is no moment or an
  archived course becomes nothing. A table another process made between
  this one's look and its CREATE is found at a second look.

The lab DB is redirected to a throwaway file via AI4ARTSED_DB_PATH before the
lab modules are imported (db.py binds its engine at import time).

Run: python3 -m pytest devserver/tests/test_lab_course_dates.py -q
"""
import os
import sqlite3
import subprocess
import sys
import datetime as _dt
import tempfile
from pathlib import Path

DEVSERVER = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(DEVSERVER))

_TMP_DB = Path(tempfile.mkdtemp(prefix="lab_course_dates_test_")) / "lab_test.db"
os.environ["AI4ARTSED_DB_PATH"] = str(_TMP_DB)

import pytest
from flask import Flask

from my_app.lab.db import Base, engine, SessionLocal, register_teardown
from my_app.lab import models as M
from my_app.lab.auth_service import hash_password
from my_app.lab.terms import TERMS_VERSION
from my_app.routes.auth_routes import auth_bp
from my_app.routes.admin_course_dates_routes import admin_course_dates_bp
from my_app.routes.admin_users_routes import admin_users_bp
from my_app.routes.courses_routes import courses_bp
from my_app.utils.url_ids import install_row_id_converter


@pytest.fixture(autouse=True)
def clean_schema():
    SessionLocal.remove()
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield
    SessionLocal.remove()


@pytest.fixture(autouse=True)
def favorites_store_of_its_own(tmp_path, monkeypatch):
    """Deleting a course removes the favorites of its places, from a store
    that must be a throwaway one here."""
    import config
    import my_app.services.favorites_store as favorites_store
    monkeypatch.setattr(config, "JSON_STORAGE_DIR", tmp_path)
    monkeypatch.setattr(favorites_store, "_DROPPED", set())


@pytest.fixture
def app():
    a = Flask(__name__)
    a.secret_key = "test-secret"
    install_row_id_converter(a)
    a.register_blueprint(auth_bp)
    a.register_blueprint(admin_users_bp)
    a.register_blueprint(admin_course_dates_bp)
    a.register_blueprint(courses_bp)
    # One session per request, as the server holds it (lab/__init__.py;
    # test_lab_courses.py, 2026-11-23).
    register_teardown(a)
    yield a
    SessionLocal.remove()


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
PASSWORD = "secret12-of-the-test-suite"


def _user(role, username):
    db = SessionLocal()
    u = M.User(username=username, role=role, display_name=username,
               password_hash=hash_password(PASSWORD), is_active=True)
    db.add(u)
    db.commit()
    return u.id


def _signed_in(app, username, role=M.Role.educator):
    _user(role, username)
    client = app.test_client()
    resp = client.post("/api/auth/login", json={"identifier": username, "password": PASSWORD,
                                                "accept_terms": TERMS_VERSION, "language": "en"})
    assert resp.status_code == 200
    return client


def _course(client, title):
    resp = client.post("/api/courses", json={"title": title, "safety_level": "youth"})
    assert resp.status_code == 201
    return resp.get_json()["course"]["id"]


def _now():
    return _dt.datetime.now(_dt.timezone.utc)


def _ask(client, cid, start, end):
    return client.post(f"/api/courses/{cid}/dates", json={
        "starts_at": start.isoformat(), "ends_at": end.isoformat()})


def _ask_running(client, cid, hours=2):
    """Ask for a date that runs from a minute ago. Returns its id."""
    resp = _ask(client, cid, _now() - _dt.timedelta(minutes=1), _now() + _dt.timedelta(hours=hours))
    assert resp.status_code == 201
    return resp.get_json()["date"]["id"]


def _csrf(client):
    return {"X-CSRF-Token": client.get("/api/auth/csrf").get_json()["csrf_token"]}


def _decide(admin, date_id, action, body=None):
    return admin.post(f"/api/admin/course-dates/{date_id}/{action}", json=body or {},
                      headers=_csrf(admin))


def _code(client, cid):
    resp = client.post(f"/api/courses/{cid}/places", json={"count": 1})
    assert resp.status_code == 201
    return resp.get_json()["places"][0]["code"]


def _enter(client, code):
    return client.post("/api/auth/participant-login", json={"code": code})


def _course_of(client, cid):
    return client.get(f"/api/courses/{cid}").get_json()["course"]


def _dates(client, cid):
    return client.get(f"/api/courses/{cid}/dates").get_json()


# ---------------------------------------------------------------------------
# Request and approval
# ---------------------------------------------------------------------------
def test_a_requested_date_admits_nobody_until_the_admin_approves_it(app):
    leader = _signed_in(app, "lehrkraft1")
    admin = _signed_in(app, "admin", M.Role.admin)
    cid = _course(leader, "Kunst 7b")
    code = _code(leader, cid)
    date_id = _ask_running(leader, cid)

    device = app.test_client()
    resp = _enter(device, code)
    assert resp.status_code == 403 and resp.get_json()["error"] == "access_closed"
    course = _course_of(leader, cid)
    assert course["access_open"] is False and course["requested_count"] == 1
    assert course["next_date"] is None
    assert [d["state"] for d in _dates(leader, cid)["dates"]] == ["requested"]

    listing = admin.get("/api/admin/course-dates").get_json()
    assert [r["id"] for r in listing["requests"]] == [date_id]
    request = listing["requests"][0]
    assert request["course"] == {"id": cid, "name": "Kunst 7b", "safety_level": "youth",
                                 "place_count": 1, "leaders": ["lehrkraft1"]}
    assert request["overlaps"] == [] and listing["approved"] == []

    approved = _decide(admin, date_id, "approve")
    assert approved.status_code == 200
    assert approved.get_json()["requests"] == []
    assert [d["id"] for d in approved.get_json()["approved"]] == [date_id]

    assert _enter(device, code).status_code == 200
    course = _course_of(leader, cid)
    assert course["access_open"] is True and course["requested_count"] == 0
    assert course["next_date"]["running"] is True
    assert course["open_until"] == course["next_date"]["ends_at"]
    date = _dates(leader, cid)["dates"][0]
    assert date["state"] == "approved" and date["running"] is True


def test_a_future_date_keeps_the_course_closed_until_it_begins(app):
    leader = _signed_in(app, "lehrkraft1")
    admin = _signed_in(app, "admin", M.Role.admin)
    cid = _course(leader, "Kunst 7b")
    code = _code(leader, cid)
    start = _now() + _dt.timedelta(days=3)
    date_id = _ask(leader, cid, start, start + _dt.timedelta(hours=4)).get_json()["date"]["id"]
    assert _decide(admin, date_id, "approve").status_code == 200

    course = _course_of(leader, cid)
    assert course["access_open"] is False and course["open_until"] is None
    assert course["next_date"]["running"] is False
    assert _dt.datetime.fromisoformat(course["next_date"]["starts_at"]) == start
    assert _enter(app.test_client(), code).status_code == 403


def test_the_admin_asks_on_the_course_page_as_a_course_leader(app):
    """A date the admin asks for on a course page is a request, approved in
    the settings, tab "Scheduling" (2026-11-22)."""
    admin = _signed_in(app, "admin", M.Role.admin)
    cid = _course(admin, "Werkstatt")
    resp = _ask(admin, cid, _now() - _dt.timedelta(minutes=1), _now() + _dt.timedelta(hours=1))
    assert resp.status_code == 201
    date_id = resp.get_json()["date"]["id"]
    assert resp.get_json()["date"]["state"] == "requested"
    assert resp.get_json()["course"]["access_open"] is False
    assert [r["id"] for r in admin.get("/api/admin/course-dates").get_json()["requests"]] == [date_id]
    assert _decide(admin, date_id, "approve").status_code == 200
    assert _dates(admin, cid)["course"]["access_open"] is True


def test_a_decline_carries_its_reason_to_the_leader(app):
    leader = _signed_in(app, "lehrkraft1")
    admin = _signed_in(app, "admin", M.Role.admin)
    cid = _course(leader, "Kunst 7b")
    start = _now() + _dt.timedelta(days=1)
    date_id = _ask(leader, cid, start, start + _dt.timedelta(hours=4)).get_json()["date"]["id"]

    too_long = "x" * 501
    assert _decide(admin, date_id, "decline", {"reason": too_long}).status_code == 400
    resp = _decide(admin, date_id, "decline", {"reason": "  Am 08.12. läuft die Lehrerfortbildung.  "})
    assert resp.status_code == 200 and resp.get_json()["requests"] == []

    date = _dates(leader, cid)["dates"][0]
    assert date["state"] == "declined"
    assert date["reason"] == "Am 08.12. läuft die Lehrerfortbildung."
    # Decided once: a second decision on it finds it changed.
    assert _decide(admin, date_id, "approve").status_code == 409
    assert _decide(admin, date_id, "revoke").status_code == 409


def test_taking_back_a_running_date_closes_the_course_at_once(app):
    leader = _signed_in(app, "lehrkraft1")
    admin = _signed_in(app, "admin", M.Role.admin)
    cid = _course(leader, "Kunst 7b")
    code = _code(leader, cid)
    date_id = _ask_running(leader, cid)
    assert _decide(admin, date_id, "approve").status_code == 200
    device = app.test_client()
    assert _enter(device, code).status_code == 200
    assert device.get("/api/auth/me").get_json()["user"]["role"] == "participant"

    resp = _decide(admin, date_id, "revoke")
    assert resp.status_code == 200 and resp.get_json()["approved"] == []
    assert device.get("/api/auth/me").get_json()["user"] is None
    assert _enter(device, code).status_code == 403
    assert _dates(leader, cid)["dates"][0]["state"] == "declined"


def test_the_admin_routes_want_the_admin_and_the_token(app):
    leader = _signed_in(app, "lehrkraft1")
    admin = _signed_in(app, "admin", M.Role.admin)
    cid = _course(leader, "Kunst 7b")
    date_id = _ask_running(leader, cid)

    assert leader.get("/api/admin/course-dates").status_code == 403
    assert leader.get("/api/admin/course-dates/count").status_code == 403
    for action in ("approve", "decline", "revoke"):
        assert leader.post(f"/api/admin/course-dates/{date_id}/{action}", json={},
                           headers=_csrf(leader)).status_code == 403
        assert admin.post(f"/api/admin/course-dates/{date_id}/{action}",
                          json={}).status_code == 403
    assert app.test_client().get("/api/admin/course-dates").status_code == 401
    assert app.test_client().get("/api/admin/course-dates/count").status_code == 401
    assert _decide(admin, 2**40, "approve").status_code == 404
    assert _decide(admin, 2**63, "approve").status_code == 404
    assert _course_of(leader, cid)["access_open"] is False


def test_the_number_on_the_gear_counts_the_requests_the_listing_lists(app, monkeypatch):
    """The number of open requests (2026-11-22): what the listing lists, of a
    course not archived, not yet ended, not decided."""
    one = _signed_in(app, "lehrkraft1")
    two = _signed_in(app, "lehrkraft2")
    admin = _signed_in(app, "admin", M.Role.admin)

    def count():
        resp = admin.get("/api/admin/course-dates/count")
        assert resp.status_code == 200
        assert resp.headers["Cache-Control"] == "no-store"
        return resp.get_json()["requests"]

    assert count() == 0
    art = _course(one, "Kunst 7b")
    media = _course(two, "Medienwerkstatt")
    first = _ask_running(one, art, hours=1)
    assert _ask(two, media, _now() + _dt.timedelta(days=1),
                _now() + _dt.timedelta(days=1, hours=3)).status_code == 201
    declined = _ask(two, media, _now() + _dt.timedelta(days=2), _now() + _dt.timedelta(days=2, hours=3))
    assert declined.status_code == 201
    assert count() == 3
    assert _decide(admin, declined.get_json()["date"]["id"], "decline").status_code == 200
    assert count() == 2 == len(admin.get("/api/admin/course-dates").get_json()["requests"])
    assert _decide(admin, first, "approve").status_code == 200
    assert count() == 1
    assert two.patch(f"/api/courses/{media}", json={"archived": True}).status_code == 200
    assert count() == 0

    _ask_running(one, art, hours=1)
    assert count() == 1
    from my_app.lab import course_dates
    later = _now() + _dt.timedelta(hours=2)
    monkeypatch.setattr(course_dates, "utcnow", lambda: later)
    assert count() == 0 == len(admin.get("/api/admin/course-dates").get_json()["requests"])


def test_a_request_that_has_ended_is_no_longer_decided(app, monkeypatch):
    leader = _signed_in(app, "lehrkraft1")
    admin = _signed_in(app, "admin", M.Role.admin)
    cid = _course(leader, "Kunst 7b")
    date_id = _ask_running(leader, cid, hours=1)
    from my_app.lab import course_dates
    later = _now() + _dt.timedelta(hours=2)
    monkeypatch.setattr(course_dates, "utcnow", lambda: later)
    assert admin.get("/api/admin/course-dates").get_json()["requests"] == []
    assert _decide(admin, date_id, "approve").status_code == 409


# ---------------------------------------------------------------------------
# Overlaps
# ---------------------------------------------------------------------------
def test_an_overlap_is_shown_to_both_and_refused_by_neither(app):
    one = _signed_in(app, "lehrkraft1")
    two = _signed_in(app, "lehrkraft2")
    admin = _signed_in(app, "admin", M.Role.admin)
    art = _course(one, "Kunst 7b")
    media = _course(two, "Medienwerkstatt")
    nine = (_now() + _dt.timedelta(days=3)).replace(hour=9, minute=0, second=0, microsecond=0)
    first = _ask(one, art, nine, nine + _dt.timedelta(hours=4)).get_json()["date"]["id"]
    assert _decide(admin, first, "approve").status_code == 200

    eleven = nine + _dt.timedelta(hours=2)
    resp = _ask(two, media, eleven, eleven + _dt.timedelta(hours=4))
    assert resp.status_code == 201
    # The second leader sees the first course's time, and nothing else of it.
    busy = resp.get_json()["busy"]
    assert busy == [{"starts_at": nine.isoformat(), "ends_at": (nine + _dt.timedelta(hours=4)).isoformat(),
                     "state": "approved"}]
    # The first leader sees the second course's request the same way.
    assert [b["state"] for b in _dates(one, art)["busy"]] == ["requested"]

    request = admin.get("/api/admin/course-dates").get_json()["requests"][0]
    assert request["course"]["name"] == "Medienwerkstatt"
    assert request["overlaps"] == [{
        "course": {"id": art, "name": "Kunst 7b"},
        "leaders": ["lehrkraft1"],
        "state": "approved",
        "starts_at": nine.isoformat(),
        "ends_at": (nine + _dt.timedelta(hours=4)).isoformat(),
        "overlap_from": eleven.isoformat(),
        "overlap_to": (nine + _dt.timedelta(hours=4)).isoformat(),
    }]
    assert _decide(admin, resp.get_json()["date"]["id"], "approve").status_code == 200


def test_dates_that_only_touch_do_not_overlap_and_an_archived_course_occupies_nothing(app):
    one = _signed_in(app, "lehrkraft1")
    two = _signed_in(app, "lehrkraft2")
    admin = _signed_in(app, "admin", M.Role.admin)
    art = _course(one, "Kunst 7b")
    media = _course(two, "Medienwerkstatt")
    nine = _now() + _dt.timedelta(days=2)
    _ask(one, art, nine, nine + _dt.timedelta(hours=4))
    _ask(two, media, nine + _dt.timedelta(hours=4), nine + _dt.timedelta(hours=6))
    requests = admin.get("/api/admin/course-dates").get_json()["requests"]
    assert [r["overlaps"] for r in requests] == [[], []]

    assert one.patch(f"/api/courses/{art}", json={"archived": True}).status_code == 200
    assert _dates(two, media)["busy"] == []
    assert [r["course"]["name"] for r in admin.get("/api/admin/course-dates").get_json()["requests"]] \
        == ["Medienwerkstatt"]
    assert _ask(one, art, nine, nine + _dt.timedelta(hours=1)).status_code == 409


def test_an_approved_date_replaces_the_approved_dates_of_its_course_it_overlaps(app):
    leader = _signed_in(app, "lehrkraft1")
    admin = _signed_in(app, "admin", M.Role.admin)
    cid = _course(leader, "Kunst 7b")
    nine = (_now() + _dt.timedelta(days=3)).replace(hour=9, minute=0, second=0, microsecond=0)
    old = _ask(leader, cid, nine, nine + _dt.timedelta(hours=4)).get_json()["date"]["id"]
    assert _decide(admin, old, "approve").status_code == 200

    longer = _ask(leader, cid, nine, nine + _dt.timedelta(hours=6)).get_json()["date"]["id"]
    # Until the admin approves it, the old date holds.
    assert [(d["id"], d["state"]) for d in _dates(leader, cid)["dates"]] == \
        [(old, "approved"), (longer, "requested")]
    request = admin.get("/api/admin/course-dates").get_json()["requests"][0]
    assert request["replaces"] == [{"starts_at": nine.isoformat(),
                                    "ends_at": (nine + _dt.timedelta(hours=4)).isoformat()}]
    assert request["overlaps"] == []
    resp = _decide(admin, longer, "approve")
    assert resp.status_code == 200
    assert [a["id"] for a in resp.get_json()["approved"]] == [longer]
    assert resp.get_json()["approved"][0]["replaces"] == []

    # A date that only touches it stays beside it.
    touch = _ask(leader, cid, nine + _dt.timedelta(hours=6),
                 nine + _dt.timedelta(hours=7)).get_json()["date"]["id"]
    assert admin.get("/api/admin/course-dates").get_json()["requests"][0]["replaces"] == []
    assert _decide(admin, touch, "approve").status_code == 200
    assert [(d["id"], d["state"]) for d in _dates(leader, cid)["dates"]] == \
        [(longer, "approved"), (touch, "approved")]


def test_the_admin_approves_its_own_request_and_it_replaces_what_it_overlaps(app):
    admin = _signed_in(app, "admin", M.Role.admin)
    cid = _course(admin, "Werkstatt")
    start = _now() + _dt.timedelta(days=2)
    first = _ask(admin, cid, start, start + _dt.timedelta(hours=2)).get_json()["date"]["id"]
    assert _decide(admin, first, "approve").status_code == 200
    second = _ask(admin, cid, start + _dt.timedelta(hours=1),
                  start + _dt.timedelta(hours=3)).get_json()["date"]["id"]
    assert [(d["id"], d["state"]) for d in _dates(admin, cid)["dates"]] == \
        [(first, "approved"), (second, "requested")]
    assert _decide(admin, second, "approve").status_code == 200
    assert [(d["id"], d["state"]) for d in _dates(admin, cid)["dates"]] == [(second, "approved")]


def test_the_course_page_names_no_other_course_to_the_admin(app):
    """The other courses' names and leaders stand in the settings, tab
    "Scheduling"; the
    course page shows the admin their times, as a course leader (2026-11-22)."""
    one = _signed_in(app, "lehrkraft1")
    two = _signed_in(app, "lehrkraft2")
    admin = _signed_in(app, "admin", M.Role.admin)
    art = _course(one, "Kunst 7b")
    media = _course(two, "Medienwerkstatt")
    nine = (_now() + _dt.timedelta(days=3)).replace(hour=9, minute=0, second=0, microsecond=0)
    _ask(two, media, nine + _dt.timedelta(hours=1), nine + _dt.timedelta(hours=3))

    asked = _ask(admin, art, nine + _dt.timedelta(hours=2), nine + _dt.timedelta(hours=4))
    assert asked.status_code == 201 and asked.get_json()["date"]["state"] == "requested"
    assert asked.get_json()["busy"] == [{
        "starts_at": (nine + _dt.timedelta(hours=1)).isoformat(),
        "ends_at": (nine + _dt.timedelta(hours=3)).isoformat(),
        "state": "requested",
    }]
    request = [r for r in admin.get("/api/admin/course-dates").get_json()["requests"]
               if r["course"]["id"] == media][0]
    assert [(o["course"]["name"], o["leaders"]) for o in request["overlaps"]] == [("Kunst 7b", ["lehrkraft1"])]


def test_a_request_withdrawn_while_the_admin_decides_answers_409(app, monkeypatch):
    import my_app.routes.admin_course_dates_routes as routes
    leader = _signed_in(app, "lehrkraft1")
    admin = _signed_in(app, "admin", M.Role.admin)
    cid = _course(leader, "Kunst 7b")
    date_id = _ask_running(leader, cid)
    real = routes.current_user

    def withdrawn_meanwhile():
        with engine.begin() as con:
            con.exec_driver_sql("DELETE FROM course_dates WHERE id = ?", (date_id,))
        return real()

    monkeypatch.setattr(routes, "current_user", withdrawn_meanwhile)
    resp = _decide(admin, date_id, "approve")
    assert resp.status_code == 409
    assert resp.get_json()["requests"] == [] and resp.get_json()["approved"] == []
    assert SessionLocal().query(M.CourseDate).count() == 0


def test_an_approval_committed_meanwhile_is_replaced_by_the_next(app, monkeypatch):
    """Two requests of one course that overlap, approved in the same moment:
    the second approval reads the first from the database and replaces it."""
    import my_app.routes.admin_course_dates_routes as routes
    leader = _signed_in(app, "lehrkraft1")
    admin = _signed_in(app, "admin", M.Role.admin)
    cid = _course(leader, "Kunst 7b")
    nine = (_now() + _dt.timedelta(days=3)).replace(hour=9, minute=0, second=0, microsecond=0)
    first = _ask(leader, cid, nine, nine + _dt.timedelta(hours=4)).get_json()["date"]["id"]
    second = _ask(leader, cid, nine + _dt.timedelta(hours=2),
                  nine + _dt.timedelta(hours=6)).get_json()["date"]["id"]
    real = routes.current_user

    def first_approved_meanwhile():
        with engine.begin() as con:
            con.exec_driver_sql("UPDATE course_dates SET state = 'approved' WHERE id = ?", (first,))
        return real()

    monkeypatch.setattr(routes, "current_user", first_approved_meanwhile)
    assert _decide(admin, second, "approve").status_code == 200
    assert [(d["id"], d["state"]) for d in _dates(leader, cid)["dates"]] == [(second, "approved")]


def test_a_request_approved_and_begun_meanwhile_is_not_withdrawn(app, monkeypatch):
    from my_app.lab import course_dates
    leader = _signed_in(app, "lehrkraft1")
    _signed_in(app, "admin", M.Role.admin)
    cid = _course(leader, "Kunst 7b")
    date_id = _ask_running(leader, cid)
    real = course_dates.utcnow

    def approved_meanwhile():
        with engine.begin() as con:
            con.exec_driver_sql("UPDATE course_dates SET state = 'approved' WHERE id = ?", (date_id,))
        return real()

    monkeypatch.setattr(course_dates, "utcnow", approved_meanwhile)
    resp = leader.delete(f"/api/courses/{cid}/dates/{date_id}")
    assert resp.status_code == 409
    monkeypatch.setattr(course_dates, "utcnow", real)
    assert [(d["id"], d["state"], d["running"]) for d in _dates(leader, cid)["dates"]] == \
        [(date_id, "approved", True)]


def test_closing_the_access_while_an_approval_replaces_the_running_date_answers_409(app, monkeypatch):
    from my_app.lab import course_dates
    leader = _signed_in(app, "lehrkraft1")
    admin = _signed_in(app, "admin", M.Role.admin)
    cid = _course(leader, "Kunst 7b")
    date_id = _ask_running(leader, cid)
    assert _decide(admin, date_id, "approve").status_code == 200
    real = course_dates.open_span

    def replaced_meanwhile(course, now=None):
        span = real(course, now)
        with engine.begin() as con:
            con.exec_driver_sql("DELETE FROM course_dates WHERE id = ?", (date_id,))
        return span

    monkeypatch.setattr(course_dates, "open_span", replaced_meanwhile)
    resp = leader.delete(f"/api/courses/{cid}/access")
    assert resp.status_code == 409 and resp.get_json()["dates"] == []


# ---------------------------------------------------------------------------
# What the leader changes
# ---------------------------------------------------------------------------
def test_a_leader_withdraws_a_request_and_cancels_a_date_not_yet_begun(app):
    leader = _signed_in(app, "lehrkraft1")
    admin = _signed_in(app, "admin", M.Role.admin)
    cid = _course(leader, "Kunst 7b")
    start = _now() + _dt.timedelta(days=1)
    asked = _ask(leader, cid, start, start + _dt.timedelta(hours=2)).get_json()["date"]["id"]
    later = _ask(leader, cid, start + _dt.timedelta(days=7),
                 start + _dt.timedelta(days=7, hours=2)).get_json()["date"]["id"]
    assert _decide(admin, later, "approve").status_code == 200
    declined = _ask(leader, cid, start + _dt.timedelta(days=14),
                    start + _dt.timedelta(days=14, hours=2)).get_json()["date"]["id"]
    assert _decide(admin, declined, "decline").status_code == 200
    running = _ask_running(leader, cid)
    assert _decide(admin, running, "approve").status_code == 200

    assert leader.delete(f"/api/courses/{cid}/dates/{asked}").status_code == 200
    assert leader.delete(f"/api/courses/{cid}/dates/{later}").status_code == 200
    assert leader.delete(f"/api/courses/{cid}/dates/{declined}").status_code == 409
    assert leader.delete(f"/api/courses/{cid}/dates/{running}").status_code == 409
    assert leader.delete(f"/api/courses/{cid}/dates/{2**40}").status_code == 404
    assert [d["id"] for d in _dates(leader, cid)["dates"]] == [running, declined]


def test_closing_the_access_ends_the_open_span_the_page_shows(app):
    from my_app.lab.place_codes import access_open
    leader = _signed_in(app, "lehrkraft1")
    admin = _signed_in(app, "admin", M.Role.admin)
    cid = _course(leader, "Kunst 7b")
    code = _code(leader, cid)
    running = _ask_running(leader, cid, hours=1)
    end = _dt.datetime.fromisoformat(_dates(leader, cid)["dates"][0]["ends_at"])
    follow = _ask(leader, cid, end, end + _dt.timedelta(hours=2)).get_json()["date"]["id"]
    start = _now() + _dt.timedelta(days=2)
    ahead = _ask(leader, cid, start, start + _dt.timedelta(hours=2)).get_json()["date"]["id"]
    for date_id in (running, follow, ahead):
        assert _decide(admin, date_id, "approve").status_code == 200
    waiting = _ask(leader, cid, _now() + _dt.timedelta(hours=4),
                   _now() + _dt.timedelta(hours=5)).get_json()["date"]["id"]
    assert _dt.datetime.fromisoformat(_course_of(leader, cid)["open_until"]) == end + _dt.timedelta(hours=2)
    device = app.test_client()
    assert _enter(device, code).status_code == 200

    closed = leader.delete(f"/api/courses/{cid}/access")
    assert closed.status_code == 200
    course = closed.get_json()["course"]
    assert course["access_open"] is False and course["open_until"] is None
    # The date that ran keeps its time, closed, and can be opened again
    # within it (2026-12-02); the date that followed on without a break went
    # with it; a request waits as it did, and the date two days ahead stands.
    assert [d["id"] for d in closed.get_json()["dates"]] == [running, waiting, ahead]
    row = closed.get_json()["dates"][0]
    assert row["running"] is False and row["startable"] is True and row["ended_early_at"]
    assert device.get("/api/auth/me").get_json()["user"] is None
    assert _enter(device, code).status_code == 403
    db = SessionLocal()
    assert access_open(db.get(M.Course, cid), now=end + _dt.timedelta(minutes=1)) is False
    assert access_open(db.get(M.Course, cid), now=start + _dt.timedelta(minutes=1)) is True


def test_closing_the_access_at_the_moment_a_date_begins_deletes_it(app, monkeypatch):
    from my_app.lab import course_dates
    leader = _signed_in(app, "lehrkraft1")
    admin = _signed_in(app, "admin", M.Role.admin)
    cid = _course(leader, "Kunst 7b")
    start = (_now() + _dt.timedelta(hours=1)).replace(microsecond=0)
    date_id = _ask(leader, cid, start, start + _dt.timedelta(hours=2)).get_json()["date"]["id"]
    assert _decide(admin, date_id, "approve").status_code == 200
    monkeypatch.setattr(course_dates, "utcnow", lambda: start)
    closed = leader.delete(f"/api/courses/{cid}/access")
    assert closed.status_code == 200 and closed.get_json()["dates"] == []


def test_the_course_is_open_until_the_end_of_the_dates_that_follow_on(app):
    leader = _signed_in(app, "lehrkraft1")
    admin = _signed_in(app, "admin", M.Role.admin)
    cid = _course(leader, "Kunst 7b")
    first = _ask_running(leader, cid, hours=1)
    end = _dt.datetime.fromisoformat(_dates(leader, cid)["dates"][0]["ends_at"])
    follow = _ask(leader, cid, end, end + _dt.timedelta(hours=2)).get_json()["date"]["id"]
    gap = _ask(leader, cid, end + _dt.timedelta(hours=3),
               end + _dt.timedelta(hours=4)).get_json()["date"]["id"]
    for date_id in (first, follow, gap):
        assert _decide(admin, date_id, "approve").status_code == 200
    course = _course_of(leader, cid)
    assert _dt.datetime.fromisoformat(course["open_until"]) == end + _dt.timedelta(hours=2)
    assert course["next_date"]["ends_at"] == end.isoformat()


def test_the_card_counts_the_dates_declined_or_taken_back(app):
    leader = _signed_in(app, "lehrkraft1")
    admin = _signed_in(app, "admin", M.Role.admin)
    cid = _course(leader, "Kunst 7b")
    start = _now() + _dt.timedelta(days=1)
    declined = _ask(leader, cid, start, start + _dt.timedelta(hours=1)).get_json()["date"]["id"]
    revoked = _ask(leader, cid, start + _dt.timedelta(days=1),
                   start + _dt.timedelta(days=1, hours=1)).get_json()["date"]["id"]
    assert _decide(admin, declined, "decline", {"reason": "Fortbildung"}).status_code == 200
    assert _decide(admin, revoked, "approve").status_code == 200
    assert _decide(admin, revoked, "revoke").status_code == 200
    course = _course_of(leader, cid)
    assert course["declined_count"] == 2 and course["requested_count"] == 0
    assert course["next_date"] is None


def test_an_archived_course_shows_no_running_date_and_no_request(app):
    leader = _signed_in(app, "lehrkraft1")
    admin = _signed_in(app, "admin", M.Role.admin)
    cid = _course(leader, "Kunst 7b")
    running = _ask_running(leader, cid)
    assert _decide(admin, running, "approve").status_code == 200
    start = _now() + _dt.timedelta(days=1)
    _ask(leader, cid, start, start + _dt.timedelta(hours=1))
    declined = _ask(leader, cid, start + _dt.timedelta(days=1),
                    start + _dt.timedelta(days=1, hours=1)).get_json()["date"]["id"]
    assert _decide(admin, declined, "decline").status_code == 200

    assert leader.patch(f"/api/courses/{cid}", json={"archived": True}).status_code == 200
    course = _course_of(leader, cid)
    assert course["access_open"] is False and course["open_until"] is None
    assert course["next_date"] is None
    assert course["requested_count"] == 0 and course["declined_count"] == 0
    assert [d["running"] for d in _dates(leader, cid)["dates"]] == [False, False, False]
    assert admin.get("/api/admin/course-dates").get_json() == {"requests": [], "approved": []}


def test_a_course_holds_at_most_its_number_of_dates_ahead(app):
    from my_app.lab import course_dates
    leader = _signed_in(app, "lehrkraft1")
    cid = _course(leader, "Kunst 7b")
    db = SessionLocal()
    first = _now() + _dt.timedelta(days=1)
    for i in range(course_dates.MAX_DATES_AHEAD):
        db.add(M.CourseDate(course_id=cid, starts_at=first + _dt.timedelta(days=i),
                            ends_at=first + _dt.timedelta(days=i, hours=1),
                            state=M.CourseDateState.requested, requested_at=_now()))
    # A date that has ended counts no longer.
    db.add(M.CourseDate(course_id=cid, starts_at=_now() - _dt.timedelta(days=2),
                        ends_at=_now() - _dt.timedelta(days=1), state=M.CourseDateState.approved))
    db.commit()
    SessionLocal.remove()
    later = first + _dt.timedelta(days=course_dates.MAX_DATES_AHEAD)
    assert _ask(leader, cid, later, later + _dt.timedelta(hours=1)).status_code == 409
    one = _dates(leader, cid)["dates"][0]["id"]
    assert leader.delete(f"/api/courses/{cid}/dates/{one}").status_code == 200
    assert _ask(leader, cid, later, later + _dt.timedelta(hours=1)).status_code == 201


def test_another_leader_reaches_neither_the_dates_nor_the_access(app):
    owner = _signed_in(app, "lehrkraft1")
    stranger = _signed_in(app, "lehrkraft2")
    cid = _course(owner, "Kunst 7b")
    date_id = _ask_running(owner, cid)
    assert stranger.get(f"/api/courses/{cid}/dates").status_code == 403
    assert _ask(stranger, cid, _now(), _now() + _dt.timedelta(hours=1)).status_code == 403
    assert stranger.delete(f"/api/courses/{cid}/dates/{date_id}").status_code == 403
    assert stranger.delete(f"/api/courses/{cid}/access").status_code == 403
    # A date of one course is not reached through another.
    other = _course(stranger, "Medienwerkstatt")
    assert stranger.delete(f"/api/courses/{other}/dates/{date_id}").status_code == 404


def test_deleting_a_course_deletes_its_dates(app):
    leader = _signed_in(app, "lehrkraft1")
    cid = _course(leader, "Kunst 7b")
    _ask_running(leader, cid)
    assert leader.delete(f"/api/courses/{cid}", json={"confirm": True}).status_code == 200
    assert SessionLocal().query(M.CourseDate).count() == 0


# ---------------------------------------------------------------------------
# Autostart (2026-11-23)
# ---------------------------------------------------------------------------
def _row(client, cid, date_id):
    return next(d for d in _dates(client, cid)["dates"] if d["id"] == date_id)


def test_a_date_without_autostart_opens_the_course_only_when_its_leader_opens_it(app):
    leader = _signed_in(app, "lehrkraft1")
    admin = _signed_in(app, "admin", M.Role.admin)
    cid = _course(leader, "Kunst 7b")
    code = _code(leader, cid)
    resp = leader.post(f"/api/courses/{cid}/dates", json={
        "starts_at": (_now() - _dt.timedelta(minutes=1)).isoformat(),
        "ends_at": (_now() + _dt.timedelta(hours=2)).isoformat(), "autostart": False})
    assert resp.status_code == 201
    date_id = resp.get_json()["date"]["id"]
    assert resp.get_json()["date"]["autostart"] is False
    assert _decide(admin, date_id, "approve").status_code == 200

    course = _course_of(leader, cid)
    assert course["access_open"] is False and course["open_until"] is None
    assert course["next_date"]["running"] is False and course["next_date"]["startable"] is True
    row = _row(leader, cid, date_id)
    assert (row["running"], row["startable"], row["started_at"]) == (False, True, None)
    resp = _enter(app.test_client(), code)
    assert resp.status_code == 403 and resp.get_json()["error"] == "access_closed"

    assert leader.post(f"/api/courses/{cid}/dates/{date_id}/start").status_code == 200
    course = _course_of(leader, cid)
    assert course["access_open"] is True and course["next_date"]["running"] is True
    row = _row(leader, cid, date_id)
    assert (row["running"], row["startable"]) == (True, False) and row["started_at"]
    assert _enter(app.test_client(), code).status_code == 200
    # Opened once; a second click finds nothing to open.
    assert leader.post(f"/api/courses/{cid}/dates/{date_id}/start").status_code == 409

    assert leader.delete(f"/api/courses/{cid}/access").status_code == 200
    assert _course_of(leader, cid)["access_open"] is False
    # Closed, the date keeps its time and waits for its leader again
    # (2026-12-02).
    row = _row(leader, cid, date_id)
    assert (row["running"], row["startable"]) == (False, True) and row["ended_early_at"]


def test_a_date_opens_only_in_its_time_and_once_approved(app):
    leader = _signed_in(app, "lehrkraft1")
    admin = _signed_in(app, "admin", M.Role.admin)
    other = _signed_in(app, "lehrkraft2")
    cid = _course(leader, "Kunst 7b")
    ahead = leader.post(f"/api/courses/{cid}/dates", json={
        "starts_at": (_now() + _dt.timedelta(hours=4)).isoformat(),
        "ends_at": (_now() + _dt.timedelta(hours=5)).isoformat(), "autostart": False}).get_json()["date"]["id"]
    waiting = leader.post(f"/api/courses/{cid}/dates", json={
        "starts_at": (_now() - _dt.timedelta(minutes=1)).isoformat(),
        "ends_at": (_now() + _dt.timedelta(minutes=30)).isoformat(), "autostart": False}).get_json()["date"]["id"]
    assert _decide(admin, ahead, "approve").status_code == 200
    started = _ask_running(leader, cid, hours=3)
    assert _decide(admin, started, "approve").status_code == 200
    assert leader.post(f"/api/courses/{cid}/dates/{ahead}/start").status_code == 409
    assert leader.post(f"/api/courses/{cid}/dates/{waiting}/start").status_code == 409
    # Autostart on: the date opens by itself, and there is nothing to click.
    assert leader.post(f"/api/courses/{cid}/dates/{started}/start").status_code == 409
    assert other.post(f"/api/courses/{cid}/dates/{started}/start").status_code == 403
    assert leader.post(f"/api/courses/{cid}/dates/{2**62}/start").status_code == 404


def test_autostart_is_the_default_and_changes_until_the_date_begins(app):
    leader = _signed_in(app, "lehrkraft1")
    admin = _signed_in(app, "admin", M.Role.admin)
    cid = _course(leader, "Kunst 7b")
    resp = _ask(leader, cid, _now() + _dt.timedelta(days=1), _now() + _dt.timedelta(days=1, hours=2))
    date_id = resp.get_json()["date"]["id"]
    assert resp.get_json()["date"]["autostart"] is True

    assert leader.patch(f"/api/courses/{cid}/dates/{date_id}", json={"autostart": False}).status_code == 200
    assert _row(leader, cid, date_id)["autostart"] is False
    assert _decide(admin, date_id, "approve").status_code == 200
    # An approved date keeps its approval when its autostart changes.
    assert leader.patch(f"/api/courses/{cid}/dates/{date_id}", json={"autostart": True}).status_code == 200
    row = _row(leader, cid, date_id)
    assert (row["state"], row["autostart"]) == ("approved", True)

    assert leader.patch(f"/api/courses/{cid}/dates/{date_id}", json={"autostart": "no"}).status_code == 400
    assert leader.patch(f"/api/courses/{cid}/dates/{date_id}", json={}).status_code == 400
    assert leader.post(f"/api/courses/{cid}/dates", json={
        "starts_at": (_now() + _dt.timedelta(days=2)).isoformat(),
        "ends_at": (_now() + _dt.timedelta(days=2, hours=1)).isoformat(), "autostart": 1}).status_code == 400
    assert leader.patch(f"/api/courses/{cid}/dates/{2**62}", json={"autostart": False}).status_code == 404

    # A date that has begun keeps its autostart: it is opened or ended.
    running = _ask_running(leader, cid)
    assert leader.patch(f"/api/courses/{cid}/dates/{running}", json={"autostart": False}).status_code == 409


def test_a_date_without_autostart_carries_no_open_span_on(app):
    leader = _signed_in(app, "lehrkraft1")
    admin = _signed_in(app, "admin", M.Role.admin)
    cid = _course(leader, "Kunst 7b")
    end = _now() + _dt.timedelta(hours=1)
    running = _ask(leader, cid, _now() - _dt.timedelta(minutes=1), end).get_json()["date"]["id"]
    follows = leader.post(f"/api/courses/{cid}/dates", json={
        "starts_at": end.isoformat(), "ends_at": (end + _dt.timedelta(hours=1)).isoformat(),
        "autostart": False}).get_json()["date"]["id"]
    assert _decide(admin, running, "approve").status_code == 200
    assert _decide(admin, follows, "approve").status_code == 200
    course = _course_of(leader, cid)
    assert _dt.datetime.fromisoformat(course["open_until"]) == end
    # Ending the access leaves the date that waits for its leader, and the
    # date that ran, closed in its time.
    assert leader.delete(f"/api/courses/{cid}/access").status_code == 200
    assert [d["id"] for d in _dates(leader, cid)["dates"]] == [running, follows]


# ---------------------------------------------------------------------------
# Opening now (UCD-615 Stage 3, 2026-12-02)
# ---------------------------------------------------------------------------
def test_a_date_closed_during_its_time_opens_again_with_a_click(app):
    leader = _signed_in(app, "lehrkraft1")
    admin = _signed_in(app, "admin", M.Role.admin)
    cid = _course(leader, "Kunst 7b")
    code = _code(leader, cid)
    date_id = _ask_running(leader, cid, hours=1)
    assert _decide(admin, date_id, "approve").status_code == 200
    device = app.test_client()
    assert _enter(device, code).status_code == 200

    for opening in (lambda: leader.post(f"/api/courses/{cid}/dates/{date_id}/start"),
                    lambda: leader.post(f"/api/courses/{cid}/access", json={"date_id": date_id})):
        assert leader.delete(f"/api/courses/{cid}/access").status_code == 200
        me = device.get("/api/auth/me").get_json()
        assert me["user"] is None and me["course_closed"] is True
        assert _enter(app.test_client(), code).status_code == 403

        opened = opening()
        assert opened.status_code == 200
        course = opened.get_json()["course"]
        assert course["access_open"] is True
        assert course["open_until"] == _row(leader, cid, date_id)["ends_at"]
        row = _row(leader, cid, date_id)
        assert (row["running"], row["startable"], row["ended_early_at"]) == (True, False, None)
        # The device holds its place again without its code.
        me = device.get("/api/auth/me").get_json()
        assert me["user"] is not None and "course_closed" not in me

    # A date that runs opens nothing; another course's date is not found.
    assert leader.post(f"/api/courses/{cid}/access", json={"date_id": date_id}).status_code == 409
    other = _course(leader, "Kunst 8a")
    assert leader.post(f"/api/courses/{other}/access", json={"date_id": date_id}).status_code == 404
    assert leader.post(f"/api/courses/{cid}/access", json={"date_id": 2**40}).status_code == 404
    assert leader.post(f"/api/courses/{cid}/access", json={"date_id": "1"}).status_code == 400
    assert leader.post(f"/api/courses/{cid}/access", json={"date_id": True}).status_code == 400


def test_open_access_without_a_date_opens_the_date_in_its_time(app):
    leader = _signed_in(app, "lehrkraft1")
    admin = _signed_in(app, "admin", M.Role.admin)
    cid = _course(leader, "Kunst 7b")
    resp = leader.post(f"/api/courses/{cid}/dates", json={
        "starts_at": (_now() - _dt.timedelta(minutes=1)).isoformat(),
        "ends_at": (_now() + _dt.timedelta(hours=2)).isoformat(), "autostart": False})
    date_id = resp.get_json()["date"]["id"]
    assert _decide(admin, date_id, "approve").status_code == 200
    assert _course_of(leader, cid)["access_open"] is False

    # A date without autostart that waits for its leader.
    opened = leader.post(f"/api/courses/{cid}/access")
    assert opened.status_code == 200 and opened.get_json()["course"]["access_open"] is True
    assert _row(leader, cid, date_id)["started_at"]
    # A course that is open answers as it stands.
    again = leader.post(f"/api/courses/{cid}/access")
    assert again.status_code == 200 and again.get_json()["course"]["access_open"] is True

    # A date its leader closed.
    assert leader.delete(f"/api/courses/{cid}/access").status_code == 200
    opened = leader.post(f"/api/courses/{cid}/access")
    assert opened.status_code == 200 and opened.get_json()["course"]["access_open"] is True
    assert [d["id"] for d in opened.get_json()["dates"]] == [date_id]


def test_a_leader_without_a_date_in_its_time_asks_for_one(app):
    leader = _signed_in(app, "lehrkraft1")
    admin = _signed_in(app, "admin", M.Role.admin)
    cid = _course(leader, "Kunst 7b")
    start = _now() + _dt.timedelta(hours=1)
    ahead = _ask(leader, cid, start, start + _dt.timedelta(hours=1)).get_json()["date"]["id"]
    assert _decide(admin, ahead, "approve").status_code == 200
    _ask_running(leader, cid)  # a request the admin has not answered opens nothing

    refused = leader.post(f"/api/courses/{cid}/access")
    assert refused.status_code == 409
    assert refused.get_json()["course"]["access_open"] is False
    assert len(refused.get_json()["dates"]) == 2
    assert SessionLocal().query(M.CourseDate).count() == 2

    other = _signed_in(app, "lehrkraft2")
    assert other.post(f"/api/courses/{cid}/access").status_code == 403
    assert app.test_client().post(f"/api/courses/{cid}/access").status_code == 401


def test_the_admins_open_access_makes_a_date_of_two_hours(app):
    from my_app.lab import course_dates
    leader = _signed_in(app, "lehrkraft1")
    admin = _signed_in(app, "admin", M.Role.admin)
    cid = _course(leader, "Kunst 7b")
    code = _code(leader, cid)
    before = _now()

    opened = admin.post(f"/api/courses/{cid}/access")
    assert opened.status_code == 201
    date = opened.get_json()["date"]
    starts = _dt.datetime.fromisoformat(date["starts_at"])
    ends = _dt.datetime.fromisoformat(date["ends_at"])
    assert before <= starts <= _now()
    assert ends - starts == course_dates.OPEN_NOW_SPAN
    assert date["state"] == "approved" and date["autostart"] is True
    assert date["started_at"] == date["starts_at"] and date["running"] is True
    assert opened.get_json()["course"]["access_open"] is True
    row = SessionLocal().get(M.CourseDate, date["id"])
    assert row.decided_by == row.requested_by and row.decided_at is not None
    assert _enter(app.test_client(), code).status_code == 200

    # A second click finds the course open and makes no second date.
    again = admin.post(f"/api/courses/{cid}/access")
    assert again.status_code == 200
    assert [d["id"] for d in again.get_json()["dates"]] == [date["id"]]

    # Closed, the admin's click opens the same date again.
    assert admin.delete(f"/api/courses/{cid}/access").status_code == 200
    reopened = admin.post(f"/api/courses/{cid}/access")
    assert reopened.status_code == 200
    assert [d["id"] for d in reopened.get_json()["dates"]] == [date["id"]]
    assert reopened.get_json()["course"]["access_open"] is True


def test_the_two_hours_end_where_the_next_approved_date_begins(app):
    leader = _signed_in(app, "lehrkraft1")
    admin = _signed_in(app, "admin", M.Role.admin)
    cid = _course(leader, "Kunst 7b")
    start = (_now() + _dt.timedelta(minutes=45)).replace(microsecond=0)
    ahead = _ask(leader, cid, start, start + _dt.timedelta(hours=2)).get_json()["date"]["id"]
    assert _decide(admin, ahead, "approve").status_code == 200

    opened = admin.post(f"/api/courses/{cid}/access")
    assert opened.status_code == 201
    assert _dt.datetime.fromisoformat(opened.get_json()["date"]["ends_at"]) == start
    # The two touch and run on as one; the date ahead stands.
    course = opened.get_json()["course"]
    assert _dt.datetime.fromisoformat(course["open_until"]) == start + _dt.timedelta(hours=2)
    assert ahead in [d["id"] for d in opened.get_json()["dates"]]


def test_an_archived_course_is_not_opened(app):
    leader = _signed_in(app, "lehrkraft1")
    admin = _signed_in(app, "admin", M.Role.admin)
    cid = _course(leader, "Kunst 7b")
    assert leader.patch(f"/api/courses/{cid}", json={"archived": True}).status_code == 200
    assert admin.post(f"/api/courses/{cid}/access").status_code == 409
    assert SessionLocal().query(M.CourseDate).count() == 0


# ---------------------------------------------------------------------------
# Recurring dates (2026-11-23)
# ---------------------------------------------------------------------------
def _days(*offsets, hours=2):
    """Dates at this moment of the days `offsets` from now, `hours` long."""
    return [{"starts_at": (_now() + _dt.timedelta(days=n)).isoformat(),
             "ends_at": (_now() + _dt.timedelta(days=n, hours=hours)).isoformat()} for n in offsets]


def _series(client, cid, dates, **extra):
    return client.post(f"/api/courses/{cid}/dates/series", json={"dates": dates, **extra})


def _series_decide(admin, series_id, action, body=None):
    return admin.post(f"/api/admin/course-dates/series/{series_id}/{action}", json=body or {},
                      headers=_csrf(admin))


def _count(admin):
    return admin.get("/api/admin/course-dates/count").get_json()["requests"]


def test_a_series_is_one_request_on_the_gear_and_is_decided_together(app):
    leader = _signed_in(app, "lehrkraft1")
    admin = _signed_in(app, "admin", M.Role.admin)
    cid = _course(leader, "Kunst 7b")
    resp = _series(leader, cid, _days(3, 1, 2), autostart=False)
    assert resp.status_code == 201
    series_id = resp.get_json()["series_id"]
    dates = resp.get_json()["dates"]
    assert len(dates) == 3 and {d["series_id"] for d in dates} == {series_id}
    assert all(d["state"] == "requested" and d["autostart"] is False for d in dates)
    assert dates == sorted(dates, key=lambda d: d["starts_at"])
    assert _count(admin) == 1
    listing = admin.get("/api/admin/course-dates").get_json()
    assert [r["series_id"] for r in listing["requests"]] == [series_id] * 3

    assert _ask(leader, cid, _now() + _dt.timedelta(days=9), _now() + _dt.timedelta(days=9, hours=1)).status_code == 201
    assert _count(admin) == 2
    # One date of the series declined alone; the rest still waits as one.
    assert _decide(admin, dates[1]["id"], "decline", {"reason": "Raum belegt"}).status_code == 200
    assert _count(admin) == 2

    resp = _series_decide(admin, series_id, "approve")
    assert resp.status_code == 200
    assert _count(admin) == 1 == len({r["series_id"] or r["id"] for r in resp.get_json()["requests"]})
    states = {d["id"]: d["state"] for d in _dates(leader, cid)["dates"] if d["series_id"] == series_id}
    assert states == {dates[0]["id"]: "approved", dates[1]["id"]: "declined", dates[2]["id"]: "approved"}
    course = _course_of(leader, cid)
    assert course["requested_count"] == 1 and course["declined_count"] == 1

    assert _series_decide(admin, series_id, "approve").status_code == 409
    assert _series_decide(admin, "0" * 32, "approve").status_code == 404


def test_a_declined_series_carries_its_reason_and_the_routes_want_the_admin(app):
    leader = _signed_in(app, "lehrkraft1")
    admin = _signed_in(app, "admin", M.Role.admin)
    cid = _course(leader, "Kunst 7b")
    series_id = _series(leader, cid, _days(1, 2)).get_json()["series_id"]

    assert leader.post(f"/api/admin/course-dates/series/{series_id}/approve", json={},
                       headers=_csrf(leader)).status_code == 403
    assert admin.post(f"/api/admin/course-dates/series/{series_id}/approve", json={}).status_code == 403
    assert _series_decide(admin, series_id, "decline", {"reason": "x" * 501}).status_code == 400

    assert _series_decide(admin, series_id, "decline", {"reason": " Raum belegt "}).status_code == 200
    rows = _dates(leader, cid)["dates"]
    assert [(d["state"], d["reason"]) for d in rows] == [("declined", "Raum belegt")] * 2
    assert _count(admin) == 0


def test_an_approved_series_replaces_what_its_dates_overlap(app):
    leader = _signed_in(app, "lehrkraft1")
    admin = _signed_in(app, "admin", M.Role.admin)
    cid = _course(leader, "Kunst 7b")
    old = _ask(leader, cid, _now() + _dt.timedelta(days=1, minutes=30),
               _now() + _dt.timedelta(days=1, hours=1)).get_json()["date"]["id"]
    assert _decide(admin, old, "approve").status_code == 200
    series_id = _series(leader, cid, _days(1, 2)).get_json()["series_id"]
    listing = admin.get("/api/admin/course-dates").get_json()
    assert [len(r["replaces"]) for r in listing["requests"]] == [1, 0]
    assert _series_decide(admin, series_id, "approve").status_code == 200
    rows = _dates(leader, cid)["dates"]
    assert [d["series_id"] for d in rows] == [series_id, series_id]


def test_a_series_is_checked_as_a_whole(app):
    leader = _signed_in(app, "lehrkraft1")
    cid = _course(leader, "Kunst 7b")
    assert _series(leader, cid, []).status_code == 400
    assert _series(leader, cid, "tomorrow").status_code == 400
    assert _series(leader, cid, [*_days(1), "x"]).status_code == 400
    assert _series(leader, cid, _days(1) + [{"starts_at": "2026-12-01T09:00"}]).status_code == 400
    # Two dates of one series overlap.
    assert _series(leader, cid, _days(1, 1)).status_code == 400
    assert _series(leader, cid, _days(1, -2)).status_code == 400
    assert _series(leader, cid, _days(1), autostart="yes").status_code == 400
    flipped = [{"starts_at": d["ends_at"], "ends_at": d["starts_at"]} for d in _days(1)]
    assert _series(leader, cid, flipped).status_code == 400
    assert _dates(leader, cid)["dates"] == []

    from my_app.lab import course_dates
    full = course_dates.MAX_DATES_AHEAD
    assert _series(leader, cid, _days(*range(1, full + 2), hours=1)).status_code == 400
    assert _ask(leader, cid, _now() + _dt.timedelta(hours=1), _now() + _dt.timedelta(hours=2)).status_code == 201
    assert _series(leader, cid, _days(*range(1, full + 1), hours=1)).status_code == 409
    assert _series(leader, cid, _days(*range(1, full), hours=1)).status_code == 201
    assert len(_dates(leader, cid)["dates"]) == full

    archived = _course(leader, "Archiv")
    assert leader.patch(f"/api/courses/{archived}", json={"archived": True}).status_code == 200
    assert _series(leader, archived, _days(1)).status_code == 409


def test_a_leader_withdraws_a_series_and_switches_its_autostart(app):
    leader = _signed_in(app, "lehrkraft1")
    admin = _signed_in(app, "admin", M.Role.admin)
    other = _signed_in(app, "lehrkraft2")
    cid = _course(leader, "Kunst 7b")
    dates = [{"starts_at": (_now() - _dt.timedelta(minutes=1)).isoformat(),
              "ends_at": (_now() + _dt.timedelta(hours=1)).isoformat()}, *_days(1, 2)]
    series_id = _series(leader, cid, dates).get_json()["series_id"]
    assert _series_decide(admin, series_id, "approve").status_code == 200
    assert _course_of(leader, cid)["access_open"] is True

    url = f"/api/courses/{cid}/dates/series/{series_id}"
    assert other.patch(url, json={"autostart": False}).status_code == 403
    assert leader.patch(url, json={"autostart": False}).status_code == 200
    # The running date keeps its autostart, and the course stays open.
    assert [d["autostart"] for d in _dates(leader, cid)["dates"]] == [True, False, False]
    assert _course_of(leader, cid)["access_open"] is True

    assert other.delete(url).status_code == 403
    assert leader.delete(url).status_code == 200
    rows = _dates(leader, cid)["dates"]
    assert len(rows) == 1 and rows[0]["running"] is True
    # What is left has begun: nothing of the series can be withdrawn.
    assert leader.delete(url).status_code == 409
    assert leader.patch(url, json={"autostart": True}).status_code == 409
    assert leader.delete(f"/api/courses/{cid}/dates/series/{'0' * 32}").status_code == 404


# ---------------------------------------------------------------------------
# The access window of an older file
# ---------------------------------------------------------------------------
_START = r"""
import sys
sys.path.insert(0, sys.argv[1])
from my_app.lab.db import init_db, SessionLocal
from my_app.lab import models as M
from my_app.lab.place_codes import access_open
init_db()
db = SessionLocal()
print("open:" + ",".join(str(c.id) for c in db.query(M.Course).order_by(M.Course.id) if access_open(c)))
print("started")
"""

_TABLES = r"""
import sys
sys.path.insert(0, sys.argv[1])
from my_app.lab.db import Base, engine
from my_app.lab import models  # noqa: F401
Base.metadata.create_all(bind=engine)
print("started")
"""


_NEW_COURSE = r"""
import sys
sys.path.insert(0, sys.argv[1])
from my_app.lab.db import init_db, SessionLocal
from my_app.lab import models as M
init_db()
db = SessionLocal()
db.add(M.Course(id=6, name="made since", safety_level="youth"))
db.commit()
print("started")
"""


def _run(script: str, db_path: Path) -> str:
    env = dict(os.environ, AI4ARTSED_DB_PATH=str(db_path))
    out = subprocess.run([sys.executable, "-c", script, str(DEVSERVER)],
                         env=env, capture_output=True, text=True, timeout=120)
    assert out.returncode == 0, out.stderr
    assert out.stdout.strip().endswith("started"), out.stdout + out.stderr
    return out.stdout


def _sql(moment: _dt.datetime) -> str:
    return moment.astimezone(_dt.timezone.utc).replace(tzinfo=None).strftime("%Y-%m-%d %H:%M:%S.%f")


def test_an_open_window_becomes_an_approved_date_to_its_end(tmp_path):
    """A file of 2026-11-20: the courses have `access_until`, and there is no
    table of dates."""
    path = tmp_path / "lab_old.db"
    _run(_TABLES, path)
    end = _now() + _dt.timedelta(hours=3)
    con = sqlite3.connect(path)
    con.executescript("DROP TABLE course_dates; ALTER TABLE courses ADD COLUMN access_until DATETIME;")
    rows = (
        (1, "open", 0, _sql(end)),
        (2, "ended", 0, _sql(_now() - _dt.timedelta(hours=1))),
        (3, "archived", 1, _sql(end)),
        (4, "never", 0, None),
        (5, "garbage", 0, "garbage"),
        # A moment past the last one Python can express in UTC.
        (7, "far", 0, "9999-12-31 23:00:00-05:00"),
    )
    for cid, name, archived, until in rows:
        con.execute(
            "INSERT INTO courses (id, name, description, safety_level, "
            "educator_can_view_participant_works, archived, created_at, access_until) "
            "VALUES (?, ?, '', 'youth', 0, ?, ?, ?)",
            (cid, name, archived, _sql(_now() - _dt.timedelta(days=1)), until))
    con.commit()
    con.close()

    assert "open:1\n" in _run(_START, path)
    con = sqlite3.connect(path)
    try:
        # The windows stay as they stood, for code from before 2026-11-21.
        windows = con.execute("SELECT id, access_until FROM courses ORDER BY id").fetchall()
        dates = con.execute("SELECT course_id, state, ends_at FROM course_dates").fetchall()
    finally:
        con.close()
    assert windows == [(cid, until) for cid, _name, _archived, until in rows]
    assert len(dates) == 1
    course_id, state, ends_at = dates[0]
    assert (course_id, state) == (1, "approved")
    assert _dt.datetime.fromisoformat(ends_at).replace(tzinfo=_dt.timezone.utc) == end

    # The model no longer maps the column; a course made through it leaves the
    # column empty, so the older code finds it closed.
    _run(_NEW_COURSE, path)
    con = sqlite3.connect(path)
    try:
        assert con.execute("SELECT access_until FROM courses WHERE id = 6").fetchone() == (None,)
    finally:
        con.close()

    # A second start makes no second date, though the window still stands.
    assert "open:1\n" in _run(_START, path)
    con = sqlite3.connect(path)
    try:
        assert con.execute("SELECT count(*) FROM course_dates").fetchone()[0] == 1
        # The leader ends the access; the window that still stands does not
        # open the course again at the next start.
        con.execute("DELETE FROM course_dates")
        con.commit()
    finally:
        con.close()
    assert "open:\n" in _run(_START, path)


def test_a_file_without_a_window_records_the_step_and_makes_nothing(tmp_path):
    """A new file, or one whose column the first form of the step dropped. A
    window the older code writes afterwards becomes no date."""
    path = tmp_path / "lab_new.db"
    _run(_START, path)
    con = sqlite3.connect(path)
    try:
        assert con.execute("SELECT name FROM lab_steps").fetchall() == [("access_windows_to_dates",)]
        con.execute("ALTER TABLE courses ADD COLUMN access_until DATETIME")
        con.execute(
            "INSERT INTO courses (id, name, description, safety_level, "
            "educator_can_view_participant_works, archived, created_at, access_until) "
            "VALUES (1, 'later', '', 'youth', 0, 0, ?, ?)",
            (_sql(_now()), _sql(_now() + _dt.timedelta(hours=3))))
        con.commit()
    finally:
        con.close()
    assert "open:\n" in _run(_START, path)
    con = sqlite3.connect(path)
    try:
        assert con.execute("SELECT count(*) FROM course_dates").fetchone()[0] == 0
    finally:
        con.close()


def test_a_table_another_process_made_meanwhile_is_found_at_a_second_look(monkeypatch):
    from sqlalchemy.exc import OperationalError
    from my_app.lab import db as lab_db
    looks = []

    def create_all(bind):
        looks.append(bind)
        if len(looks) == 1:
            raise OperationalError("CREATE TABLE course_dates", {},
                                   Exception("table course_dates already exists"))

    monkeypatch.setattr(lab_db.Base.metadata, "create_all", create_all)
    lab_db._create_tables()
    assert len(looks) == 2

    def broken(bind):
        raise OperationalError("CREATE TABLE course_dates", {}, Exception("disk I/O error"))

    monkeypatch.setattr(lab_db.Base.metadata, "create_all", broken)
    with pytest.raises(OperationalError):
        lab_db._create_tables()


def test_the_dates_of_an_older_file_start_by_themselves(tmp_path):
    """A file of 2026-11-22: the table of dates has no autostart, no
    started_at and no series_id. Its approved dates open their course at
    their start, as they did."""
    path = tmp_path / "lab_old_dates.db"
    _run(_TABLES, path)
    con = sqlite3.connect(path)
    con.executescript("ALTER TABLE course_dates DROP COLUMN series_id;"
                      "ALTER TABLE course_dates DROP COLUMN started_at;"
                      "ALTER TABLE course_dates DROP COLUMN autostart;")
    con.execute(
        "INSERT INTO courses (id, name, description, safety_level, "
        "educator_can_view_participant_works, archived, created_at) "
        "VALUES (1, 'open', '', 'youth', 0, 0, ?)", (_sql(_now()),))
    con.execute(
        "INSERT INTO course_dates (course_id, starts_at, ends_at, state, requested_at, reason) "
        "VALUES (1, ?, ?, 'approved', ?, '')",
        (_sql(_now() - _dt.timedelta(minutes=5)), _sql(_now() + _dt.timedelta(hours=1)), _sql(_now())))
    con.commit()
    con.close()

    assert "open:1\n" in _run(_START, path)
    con = sqlite3.connect(path)
    try:
        assert con.execute("SELECT autostart, started_at, series_id FROM course_dates").fetchall() == [
            (1, None, None)]
    finally:
        con.close()
