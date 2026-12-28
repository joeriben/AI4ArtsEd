"""
Tests for the Lab User/Course system — P1 (admin educators, courses) and the
places: a course admits devices through its places, each a number and a code,
during a date of the course that the admin approved (test_lab_course_dates.py).

Covers:
- Admin educator management is admin-gated (create/list/patch/reset/delete);
  a non-admin educator is 403 on every admin route. A place carries no
  account since UCD-615 Stage 1 (KONZEPT „Der Platz ist eine Nummer und ein
  Code“): it is managed in its course, the admin's list names none, and no
  account takes the participant role. A participant account from before that
  leads no course takes no field and may only be deleted; one that leads a
  course the admin repairs. An account the admin deletes leaves standing the
  places of its courses and the versions it wrote.
- Course CRUD + ownership gates: a foreign educator gets 403 on GET/PATCH/DELETE
  and on the places and the dates of a course they do not lead.
- Places: numbered in their course, the numbering continuing after the highest
  number; each code is in the response that makes it and, since 2026-11-22,
  in the leader's view of the course, readable where it is the code its hash
  names; a place has no account and so no email, username or display name.
- Entering with a code binds the session to the course and the place; case,
  spaces, hyphens and what a paste carries along are ignored; an unknown code
  is 401, a missing one 400, a closed course 403; two devices may share a
  code. The whole copied list of codes enters no place. A failed login logs
  neither the identifier nor the code.
- Malformed input is 400, never 500: a count that is no whole number, a code
  that is no string, a body that is no object, a moment without an offset or
  beyond the year 9999. An id beyond SQLite's INTEGER, in a path or a body,
  names no row: 404.
- Replacing every code of a course at once: the old codes and their
  sessions end, nothing is deleted (the places keep their numbers, their
  perspectives with versions and palette entries and the LoRA adapters of
  their course, the leader keeps theirs, and a device entering with a new
  code reaches the same place), the places of
  other courses keep their codes, and a code drawn meanwhile is 409 with the
  old codes still entering.
- A place session ends at its next request once its code is replaced, the
  access is closed or the date has run out, the course is archived or deleted, or the
  place is removed; an account session ends once its account is deactivated
  or has changed its role, and a participant session that holds no place
  (the course key before) or holds a place account from before UCD-615
  Stage 1 ends too. An ended session keeps the course's safety level until a sign-out, and
  a deleted course means the strictest; a settings-admin flag goes at the
  place login. A request whose check fails has no account and leaves the
  session for the next one, and /api/auth/me says `unverified` for it and
  for no ended session. A session passes to no account SQLite makes later
  under the id it signed in with. A place without a code gets its first
  one.
- A place reads its course without the list of places and manages nothing,
  whatever leader row carries its number as an account id, and it is a
  member of its own course alone.
- deletion-impact counts places; `course_works` stays in the answer as 0,
  the table of works having gone with UCD-615 Stage 1 (K14).

The whole Lab DB is redirected to a throwaway file via AI4ARTSED_DB_PATH, set
BEFORE importing the lab modules (db.py binds its engine at import time). Each
test starts from an empty schema.

Run: python3 -m pytest devserver/tests/test_lab_courses.py -q
"""
import os
import sys
import datetime as _dt
import logging
import tempfile
from pathlib import Path

# devserver/tests/test_lab_courses.py -> parents[1] == devserver/
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

# Redirect the lab DB to a throwaway file BEFORE importing the lab package.
_TMP_DB = Path(tempfile.mkdtemp(prefix="lab_courses_test_")) / "lab_test.db"
os.environ["AI4ARTSED_DB_PATH"] = str(_TMP_DB)

import pytest
from flask import Flask

from my_app.lab.db import Base, engine, SessionLocal, register_teardown
from my_app.lab import models as M
from my_app.lab.auth_service import hash_password
from my_app.lab.terms import TERMS_VERSION
from my_app.lab import place_codes as PC
from my_app.routes.auth_routes import auth_bp
from my_app.routes.admin_users_routes import admin_users_bp
from my_app.routes.courses_routes import courses_bp
from my_app.utils.url_ids import install_row_id_converter


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------
@pytest.fixture(autouse=True)
def clean_schema():
    SessionLocal.remove()
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield
    SessionLocal.remove()


@pytest.fixture(autouse=True)
def favorites_store_of_its_own(tmp_path, monkeypatch):
    """Deleting a course or an account removes its favorites
    (favorites_store.drop_owned), and the store must be a throwaway one here,
    never the installation's (config is read at call time)."""
    import config
    import my_app.services.favorites_store as favorites_store
    monkeypatch.setattr(config, "JSON_STORAGE_DIR", tmp_path)
    # What drop_owned took out stays in memory for the process; ids and stamps
    # repeat between tests.
    monkeypatch.setattr(favorites_store, "_DROPPED", set())
    return tmp_path


@pytest.fixture
def app():
    a = Flask(__name__)
    a.secret_key = "test-secret"
    install_row_id_converter(a)
    a.register_blueprint(auth_bp)
    a.register_blueprint(admin_users_bp)
    a.register_blueprint(courses_bp)
    # One session per request, as the server holds it (lab/__init__.py). The
    # suite ran its requests on one session that lived from test to end; a
    # course still alive in it kept the places it had loaded first, and the
    # tests found the new ones only while the course was freed between two
    # requests (2026-11-23).
    register_teardown(a)
    yield a
    SessionLocal.remove()


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def level(app, monkeypatch):
    """The safety level a request of a client runs under, in an installation
    set to `adult` (services/safety_level_resolver.py)."""
    import config
    from flask import jsonify
    from my_app.services.safety_level_resolver import resolve_safety_level
    app.add_url_rule("/_level", "level", lambda: jsonify(level=resolve_safety_level()))
    monkeypatch.setattr(config, "DEFAULT_SAFETY_LEVEL", "adult")
    return lambda c: c.get("/_level").get_json()["level"]


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def _make_user(role, email=None, username=None, password="secret12-of-the-test-suite", active=True, display=""):
    db = SessionLocal()
    u = M.User(
        email=email, username=username, role=role,
        display_name=display, password_hash=hash_password(password), is_active=active,
    )
    db.add(u)
    db.commit()
    return u.id


def _login(client, identifier, password="secret12-of-the-test-suite"):
    # An account with a password signs in with its agreement to the
    # conditions of use (lab/terms.py, 2026-11-15).
    return client.post("/api/auth/login", json={"identifier": identifier, "password": password,
                                                "accept_terms": TERMS_VERSION, "language": "en"})


def _make_admin():
    return _make_user(M.Role.admin, username="admin")


def _make_educator(email="edu@example.org", username=None):
    return _make_user(M.Role.educator, email=email, username=username, display="Edu")


def _create_course(client, title="Course A", safety="youth"):
    return client.post("/api/courses", json={"title": title, "safety_level": safety})


def _setup_course(client, safety="youth"):
    """An educator signed in on `client`, with one course they own. Returns its id."""
    _make_educator()
    _login(client, "edu@example.org")
    return _create_course(client, safety=safety).get_json()["course"]["id"]


def _open(client, cid, hours=24):
    """Ask, as whoever is signed in on `client`, for a date of the course that
    runs from a minute ago for `hours`, and approve it in the database as the
    admin would (routes/admin_course_dates_routes.py). Returns the answer to
    the request: 201, or the refusal of a client that may not ask."""
    now = _dt.datetime.now(_dt.timezone.utc)
    resp = client.post(f"/api/courses/{cid}/dates", json={
        "starts_at": (now - _dt.timedelta(minutes=1)).isoformat(),
        "ends_at": (now + _dt.timedelta(hours=hours)).isoformat(),
    })
    if resp.status_code == 201:
        db = SessionLocal()
        date = db.get(M.CourseDate, resp.get_json()["date"]["id"])
        date.state = M.CourseDateState.approved
        db.commit()
    return resp


def _add_places(client, cid, count=1):
    return client.post(f"/api/courses/{cid}/places", json={"count": count})


def _codes(client, cid, count=1):
    resp = _add_places(client, cid, count)
    assert resp.status_code == 201
    return [p["code"] for p in resp.get_json()["places"]]


def _enter(client, code):
    return client.post("/api/auth/participant-login", json={"code": code})


def _me(client):
    return client.get("/api/auth/me").get_json()


def _csrf(client):
    """The header with the session's token, which every request that makes
    a link carries (lab/auth_service.py, `require_csrf`)."""
    return {"X-CSRF-Token": client.get("/api/auth/csrf").get_json()["csrf_token"]}


def _create_account(client, email, display_name=None):
    """A course-leader account made by the admin signed in on `client`."""
    return client.post("/api/admin/users", json={"email": email, "display_name": display_name or email},
                       headers=_csrf(client))


def _set_with_link(client, token, password):
    return client.post("/api/auth/password-link/set", json={"token": token, "password": password})


def _account_with_password(client, email, password):
    """A course-leader account with a password it set with its link. Returns its id."""
    body = _create_account(client, email).get_json()
    assert _set_with_link(client, body["link"]["token"], password).status_code == 200
    return body["user"]["id"]


# ---------------------------------------------------------------------------
# A) Admin educator management — admin-gated
# ---------------------------------------------------------------------------
def test_admin_create_educator_answers_with_a_link_once(client):
    """The admin chooses and sees no password (2026-11-20): the account is
    made without one, and the answer carries the link that sets it."""
    _make_admin()
    _login(client, "admin")
    resp = _create_account(client, "new@edu.org", "New Edu")
    assert resp.status_code == 201
    assert resp.headers["Cache-Control"] == "no-store"
    answer = resp.get_json()
    body = answer["user"]
    assert body["role"] == "educator"
    assert body["email"] == "new@edu.org"
    assert "temp_password" not in body and "password_hash" not in body
    assert body["password"]["state"] == "link_open"
    token = answer["link"]["token"]
    assert len(token) >= 43
    # The token stands in that one answer: the list carries none.
    assert token not in str(client.get("/api/admin/users").get_json())
    assert client.post("/api/admin/users", json={"email": "x@edu.org", "temp_password": "chosen-by-the-admin"},
                       headers=_csrf(client)).status_code == 400
    # Without the token of the session no account is made.
    assert client.post("/api/admin/users", json={"email": "y@edu.org"}).status_code == 403


def test_admin_create_duplicate_email_409(client):
    _make_admin()
    _login(client, "admin")
    _create_account(client, "dup@edu.org", "A")
    resp = _create_account(client, "dup@edu.org", "B")
    assert resp.status_code == 409


def test_admin_routes_require_admin(client):
    """An educator (non-admin) is 403 on every admin/users route; anon is 401."""
    _make_educator(email="edu@edu.org")
    # anonymous
    assert client.get("/api/admin/users").status_code == 401
    # educator
    _login(client, "edu@edu.org")
    assert client.get("/api/admin/users").status_code == 403
    assert client.post("/api/admin/users",
                       json={"email": "x@edu.org", "display_name": "X"}).status_code == 403


def test_admin_deactivate_and_reactivate(client):
    admin_id = _make_admin()
    _login(client, "admin")
    eid = _create_account(client, "t@edu.org", "T").get_json()["user"]["id"]
    off = client.patch(f"/api/admin/users/{eid}", json={"is_active": False}, headers=_csrf(client))
    assert off.status_code == 200 and off.get_json()["user"]["is_active"] is False
    on = client.patch(f"/api/admin/users/{eid}", json={"is_active": True}, headers=_csrf(client))
    assert on.get_json()["user"]["is_active"] is True


def test_a_new_link_takes_the_password_and_sets_a_new_one(client, app):
    """A new link takes the old password at once and ends every sign-in of
    the account; the account sets the new one with the link."""
    _make_admin()
    _login(client, "admin")
    eid = _account_with_password(client, "r@edu.org", "first-password-of-r")
    edu = app.test_client()
    assert _login(edu, "r@edu.org", "first-password-of-r").status_code == 200
    assert _me(edu)["user"]["id"] == eid
    assert client.patch(f"/api/admin/users/{eid}", json={"reset_password": True}, headers=_csrf(client)).status_code == 400
    assert client.post(f"/api/admin/users/{eid}/password-link").status_code == 403
    again = client.post(f"/api/admin/users/{eid}/password-link", headers=_csrf(client))
    assert again.status_code == 200
    assert again.get_json()["user"]["password"]["state"] == "link_open"
    assert _me(edu)["user"] is None
    assert _login(app.test_client(), "r@edu.org", "first-password-of-r").status_code == 401
    assert _set_with_link(client, again.get_json()["link"]["token"], "second-password-of-r").status_code == 200
    assert _login(app.test_client(), "r@edu.org", "second-password-of-r").status_code == 200


def test_admin_cannot_deactivate_self(client):
    _make_admin()
    _login(client, "admin")
    me = client.get("/api/auth/me").get_json()["user"]
    resp = client.patch(f"/api/admin/users/{me['id']}", json={"is_active": False}, headers=_csrf(client))
    assert resp.status_code == 400


def test_admin_leaves_a_place_to_its_course(client):
    """A place is a number and a code without an account (UCD-615 Stage 1,
    KONZEPT „Der Platz ist eine Nummer und ein Code“): the admin's list of
    accounts names none, it is managed in its course alone, and no account
    takes the participant role."""
    _make_admin()
    cid = _setup_course(client)
    _codes(client, cid)
    db = SessionLocal()
    edu = db.query(M.User).filter(M.User.role == M.Role.educator).one().id
    assert db.query(M.CourseMembership).filter(M.CourseMembership.course_id == cid).one().user_id is None
    client.post("/api/auth/logout")
    _login(client, "admin")

    listed = client.get("/api/admin/users").get_json()["users"]
    assert [u["role"] for u in listed if u["role"] == "participant"] == []
    assert client.patch(f"/api/admin/users/{edu}", json={"role": "participant"}, headers=_csrf(client)).status_code == 400

    SessionLocal.remove()
    db = SessionLocal()
    assert db.query(M.User).filter(M.User.role == M.Role.participant).count() == 0
    assert db.get(M.User, edu).role == M.Role.educator


def test_admin_deletes_an_educator_who_made_places(client):
    """The places stay with their course. They carry no account that could
    point at the one that made them (UCD-615 Stage 1)."""
    _make_admin()
    cid = _setup_course(client)
    _codes(client, cid, 2)
    db = SessionLocal()
    edu = db.query(M.User).filter(M.User.role == M.Role.educator).one().id
    client.post("/api/auth/logout")
    _login(client, "admin")
    assert client.delete(f"/api/admin/users/{edu}", headers=_csrf(client)).status_code == 200

    SessionLocal.remove()
    db = SessionLocal()
    places = db.query(M.CourseMembership).filter(M.CourseMembership.course_id == cid).all()
    assert len(places) == 2
    assert all(p.user_id is None for p in places)


def test_admin_repairs_and_removes_a_demoted_educator(client):
    """An account with the participant role that leads a course holds no
    place (lab/db.py `_PLACE_ACCOUNT`): the admin gives it its role back or
    removes it."""
    _make_admin()
    cid = _setup_course(client)
    db = SessionLocal()
    demoted = [_make_user(M.Role.participant, email=f"{n}@example.org", display=n)
               for n in ("anna", "ben")]
    for uid in demoted:
        db.add(M.CourseEducator(course_id=cid, user_id=uid, role_in_course=M.CourseRole.owner))
    db.commit()
    client.post("/api/auth/logout")
    _login(client, "admin")
    first, second = (f"/api/admin/users/{uid}" for uid in demoted)
    assert client.patch(first, json={"role": "educator"}, headers=_csrf(client)).status_code == 200
    assert client.delete(second, headers=_csrf(client)).status_code == 200

    SessionLocal.remove()
    db = SessionLocal()
    assert db.get(M.User, demoted[0]).role == M.Role.educator
    assert db.get(M.User, demoted[1]) is None


def test_admin_names_no_participant_account_that_leads_no_course(client):
    """The migration stripped such an account of its names (lab/db.py
    `_PLACE_ACCOUNT`); no field of it takes one again, nor a role."""
    _make_admin()
    uid = _make_user(M.Role.participant)
    _login(client, "admin")
    url = f"/api/admin/users/{uid}"
    for body in ({"display_name": "Anna Beispiel, 4b"}, {"reset_password": True},
                 {"role": "admin"}, {"locale": "fr"}, {"is_active": False}):
        assert client.patch(url, json=body, headers=_csrf(client)).status_code == 400, body
    SessionLocal.remove()
    u = SessionLocal().get(M.User, uid)
    assert (u.role, u.display_name, u.locale, u.is_active) == (M.Role.participant, "", "de", True)


def test_admin_deletes_an_admin_who_wrote_a_version_of_another_perspective(client):
    """An admin writes a version with every edit of somebody else's
    perspective (interception_prompts_routes); the version stays and loses
    its author."""
    _make_admin()
    other = _make_user(M.Role.admin, username="admin2")
    edu = _make_educator()
    db = SessionLocal()
    prompt = M.InterceptionPrompt(owner_id=edu, name="E", context_text="x")
    db.add(prompt)
    db.flush()
    version = M.PromptVersion(prompt_id=prompt.id, version_no=1, name="E",
                              context_text="x", created_by=other)
    db.add(version)
    db.commit()
    vid = version.id
    _login(client, "admin")
    assert client.delete(f"/api/admin/users/{other}", headers=_csrf(client)).status_code == 200
    SessionLocal.remove()
    kept = SessionLocal().get(M.PromptVersion, vid)
    assert kept is not None and kept.created_by is None


def test_admin_removes_a_participant_account_that_holds_no_place(client):
    """An account with the participant role and no course: the migration
    strips its name and numbers nothing (lab/db.py `_migrate_places`)."""
    _make_admin()
    uid = _make_user(M.Role.participant)
    _login(client, "admin")
    assert client.delete(f"/api/admin/users/{uid}", headers=_csrf(client)).status_code == 200
    SessionLocal.remove()
    assert SessionLocal().get(M.User, uid) is None


# ---------------------------------------------------------------------------
# B) Course CRUD + ownership gates
# ---------------------------------------------------------------------------
def test_create_course_makes_caller_owner(client):
    _make_educator()
    _login(client, "edu@example.org")
    resp = _create_course(client, title="My Course", safety="kids")
    assert resp.status_code == 201
    c = resp.get_json()["course"]
    assert c["name"] == "My Course"
    assert c["safety_level"] == "kids"
    assert "join_code" not in c
    assert c["place_count"] == 0
    assert c["access_open"] is False and c["open_until"] is None
    assert c["next_date"] is None and c["requested_count"] == 0
    # Owner sees it in the list.
    mine = client.get("/api/courses").get_json()["courses"]
    assert any(x["id"] == c["id"] for x in mine)


def test_create_course_invalid_safety_400(client):
    _make_educator()
    _login(client, "edu@example.org")
    resp = _create_course(client, safety="grownups")
    assert resp.status_code == 400


def test_create_course_requires_educator(client, app):
    """A place may not create a course."""
    cid = _setup_course(client)
    _open(client, cid)
    code = _codes(client, cid)[0]
    device = app.test_client()
    assert _enter(device, code).status_code == 200
    assert _create_course(device).status_code == 403


def test_foreign_educator_cannot_access_course(client):
    # Owner creates a course.
    _make_educator(email="owner@edu.org")
    _login(client, "owner@edu.org")
    cid = _create_course(client).get_json()["course"]["id"]
    _add_places(client, cid)
    client.post("/api/auth/logout")

    # A different educator must not read/patch/delete it, nor touch its places
    # or its access window.
    _make_educator(email="stranger@edu.org")
    _login(client, "stranger@edu.org")
    assert client.get(f"/api/courses/{cid}").status_code == 403
    assert client.patch(f"/api/courses/{cid}", json={"title": "hijack"}).status_code == 403
    assert _add_places(client, cid).status_code == 403
    assert client.post(f"/api/courses/{cid}/places/1/code").status_code == 403
    assert client.post(f"/api/courses/{cid}/places/codes").status_code == 403
    assert _open(client, cid).status_code == 403
    assert client.delete(f"/api/courses/{cid}/access").status_code == 403
    assert client.get(f"/api/courses/{cid}/deletion-impact").status_code == 403
    assert client.delete(f"/api/courses/{cid}", json={"confirm": True}).status_code == 403
    # And it does not appear in their course list.
    assert client.get("/api/courses").get_json()["courses"] == []


def test_owner_can_patch_course(client):
    _make_educator()
    _login(client, "edu@example.org")
    cid = _create_course(client).get_json()["course"]["id"]
    resp = client.patch(f"/api/courses/{cid}", json={"safety_level": "installation", "title": "Renamed"})
    assert resp.status_code == 200
    c = resp.get_json()["course"]
    assert c["safety_level"] == "installation" and c["name"] == "Renamed"


def test_open_is_no_level_a_course_can_take(client):
    """The level open is gone (2026-11-01): neither a new course nor a changed
    one is given it."""
    _make_educator()
    _login(client, "edu@example.org")
    assert _create_course(client, safety="open").status_code == 400
    cid = _create_course(client).get_json()["course"]["id"]
    assert client.patch(f"/api/courses/{cid}", json={"safety_level": "open"}).status_code == 400


# ---------------------------------------------------------------------------
# C) Places
# ---------------------------------------------------------------------------
def test_places_are_numbered_and_the_course_shows_their_codes(client):
    cid = _setup_course(client)
    made = _add_places(client, cid, 3)
    assert made.status_code == 201
    places = made.get_json()["places"]
    assert [p["number"] for p in places] == [1, 2, 3]
    codes = [p["code"] for p in places]
    assert len(set(codes)) == 3
    for code in codes:
        assert len(code) == PC.CODE_LENGTH == 5
        assert set(code) <= set(PC._ALPHABET)
    assert made.get_json()["course"]["place_count"] == 3

    # The leader's view of the course lists the places with their codes.
    course = client.get(f"/api/courses/{cid}").get_json()["course"]
    assert [p["number"] for p in course["places"]] == [1, 2, 3]
    assert [p["code"] for p in course["places"]] == codes
    assert all(p["has_code"] for p in course["places"])
    assert all(p["code_issued_at"].endswith("+00:00") for p in course["places"])

    # More places continue the numbering.
    more = _add_places(client, cid, 2).get_json()["places"]
    assert [p["number"] for p in more] == [4, 5]


def test_a_place_carries_no_name(client):
    """A place is a number and a code, without an account that could carry a
    name (UCD-615 Stage 1, KONZEPT „Der Platz ist eine Nummer und ein Code“)."""
    cid = _setup_course(client)
    codes = _codes(client, cid, 2)
    db = SessionLocal()
    rows = db.query(M.CourseMembership).filter(M.CourseMembership.course_id == cid).all()
    assert len(rows) == 2
    assert db.query(M.User).filter(M.User.role == M.Role.participant).count() == 0
    for m in rows:
        assert m.user_id is None and m.user is None
        # The code is kept readable, and as the hash the login looks up.
        assert m.code == codes[m.place_number - 1]
        assert m.code_hash == PC.hash_code(codes[m.place_number - 1])


def test_place_count_is_bounded(client):
    cid = _setup_course(client)
    url = f"/api/courses/{cid}/places"
    for body in ({}, {"count": 0}, {"count": 101}, {"count": "x"},
                 {"count": True}, {"count": 2.9}, {"count": "1_0"}, {"count": " 3 "}, [1]):
        assert client.post(url, json=body).status_code == 400
    too_large = client.post(url, data='{"count": 1e400}', content_type="application/json")
    assert too_large.status_code == 400
    assert _add_places(client, cid, 100).status_code == 201


# ---------------------------------------------------------------------------
# D) Entering with a code
# ---------------------------------------------------------------------------
def test_code_login_binds_course_and_place(client, app):
    cid = _setup_course(client)
    _open(client, cid)
    codes = _codes(client, cid, 2)
    device = app.test_client()
    resp = _enter(device, codes[1])
    assert resp.status_code == 200
    body = resp.get_json()
    assert body["user"]["role"] == "participant"
    assert body["course"]["id"] == cid
    assert body["place"] == 2
    # Session carries course_id (the exclusivity axis) and the place.
    me = _me(device)
    assert me["user"]["role"] == "participant"
    assert me["course_id"] == cid and me["place"] == 2


def test_code_login_ignores_case_spaces_and_hyphens(client, app):
    cid = _setup_course(client)
    _open(client, cid)
    code = _codes(client, cid)[0]
    typed = f" {code[:2].lower()} -{code[2:].lower()} "
    assert _enter(app.test_client(), typed).status_code == 200


def test_code_login_ignores_what_a_paste_carries(client, app):
    """Full-width letters, a soft hyphen, a zero-width space, an en dash."""
    cid = _setup_course(client)
    _open(client, cid)
    code = _codes(client, cid)[0]
    wide = "".join(chr(ord(c) + 0xFEE0) for c in code)
    for typed in (wide, f"{code[:2]}­{code[2:]}", f"{code[:3]}​{code[3:]}",
                  f"{code[:2]}–{code[2:]}"):
        assert _enter(app.test_client(), typed).status_code == 200, repr(typed)


def test_code_login_takes_the_code_from_a_copied_line(client, app):
    """A line of the "Copy" text in two languages, and the marks a message
    carries around a code: a full stop, quotes, brackets, a minus sign, a
    line break."""
    cid = _setup_course(client)
    _open(client, cid)
    code = _codes(client, cid)[0]
    for typed in (f"Place 3: {code}", f"Platz 3: {code}", f"{code}.", f"\u201e{code}\u201c",
                  f"({code})", f"{code[:3]}\u2212{code[3:]}", f"{code}\r\n"):
        assert _enter(app.test_client(), typed).status_code == 200, repr(typed)


def test_a_pasted_list_of_codes_enters_no_place(client, app):
    """The whole "Copy" text, one line per place, and a line with two colons:
    either would enter the place its last code names."""
    cid = _setup_course(client)
    _open(client, cid)
    codes = _codes(client, cid, 3)
    listed = "\n".join(f"Place {i}: {c}" for i, c in enumerate(codes, 1))
    for typed in (listed, f"Place 1: {codes[0]}, Place 2: {codes[1]}", f"{codes[0]}\n{codes[1]}"):
        assert _enter(app.test_client(), typed).status_code == 401, repr(typed)
    r = _enter(app.test_client(), f"\n Place 2: {codes[1]} \n")
    assert r.status_code == 200 and r.get_json()["place"] == 2


def test_code_login_rejects_unknown_and_missing_codes(client, app):
    cid = _setup_course(client)
    _open(client, cid)
    code = _codes(client, cid)[0]
    device = app.test_client()
    assert _enter(device, "").status_code == 400
    assert device.post("/api/auth/participant-login", json={}).status_code == 400
    wrong = next(c for c in ("AAAAA", "CCCCC") if c != code)
    resp = _enter(device, wrong)
    assert resp.status_code == 401
    assert resp.get_json()["error"] == "invalid_code"
    assert _enter(device, code + "A").status_code == 401
    assert _me(device)["user"] is None
    # A code that is no string, and a body that is no object.
    for body in ({"code": 12345}, {"code": True}, {"code": ["A"]}, [1], "abc", 5):
        assert device.post("/api/auth/participant-login", json=body).status_code == 400


def test_closed_course_turns_a_right_code_away(client, app):
    cid = _setup_course(client)
    code = _codes(client, cid)[0]  # the window was never opened
    device = app.test_client()
    resp = _enter(device, code)
    assert resp.status_code == 403
    assert resp.get_json()["error"] == "access_closed"
    assert _open(client, cid).status_code == 201
    assert _enter(device, code).status_code == 200


def test_two_devices_share_a_code(client, app):
    cid = _setup_course(client)
    _open(client, cid)
    code = _codes(client, cid)[0]
    a, b = app.test_client(), app.test_client()
    assert _enter(a, code).status_code == 200
    assert _enter(b, code).status_code == 200
    assert _me(a)["place"] == _me(b)["place"] == 1


def test_password_login_refuses_a_participant_account(client):
    """A place enters with its code alone. An account with the participant
    role and a password would otherwise get a session bound to no course."""
    _make_user(M.Role.participant, username="kid1")
    assert _login(client, "kid1").status_code == 401
    assert _me(client)["user"] is None


def test_a_failed_login_names_nobody(client, caplog):
    """The field of the password login also receives a code typed into the
    wrong tab, and a password typed into the wrong field."""
    _make_educator()
    with caplog.at_level(logging.INFO):
        assert _login(client, "edu@example.org", "K7M3Q").status_code == 401
        assert _login(client, "Q7M3K", "secret12-of-the-test-suite").status_code == 401
        assert _enter(client, "M3Q7K").status_code == 401
    assert "failed login" in caplog.text
    for typed in ("edu@example.org", "K7M3Q", "Q7M3K", "M3Q7K"):
        assert typed not in caplog.text


# ---------------------------------------------------------------------------
# E) When a place session ends
# ---------------------------------------------------------------------------
def test_replaced_code_ends_the_old_session_and_keeps_the_place(client, app):
    cid = _setup_course(client)
    _open(client, cid)
    old = _codes(client, cid)[0]
    device = app.test_client()
    entered = _enter(device, old).get_json()

    resp = client.post(f"/api/courses/{cid}/places/1/code")
    assert resp.status_code == 201
    place = resp.get_json()["place"]
    new = place["code"]
    assert place["number"] == 1 and new != old

    assert _me(device)["user"] is None            # the old session ended
    assert _enter(device, old).status_code == 401
    again = _enter(device, new).get_json()
    assert again["user"]["id"] == entered["user"]["id"]   # the same place


def test_replacing_the_code_of_an_unknown_place_is_404(client):
    cid = _setup_course(client)
    assert client.post(f"/api/courses/{cid}/places/1/code").status_code == 404
    assert client.post(f"/api/courses/{cid}/places/{2**63}/code").status_code == 404


def test_a_place_without_a_code_gets_one_and_enters(client, app):
    """A roster entry the migration turned into a place has a number and no
    code (lab/db.py `_migrate_places`)."""
    cid = _setup_course(client)
    _open(client, cid)
    db = SessionLocal()
    db.add(M.CourseMembership(course_id=cid, place_number=1))
    db.commit()
    listed = client.get(f"/api/courses/{cid}").get_json()["course"]["places"]
    assert listed == [{"number": 1, "code": None, "has_code": False, "code_issued_at": None}]

    code = client.post(f"/api/courses/{cid}/places/1/code").get_json()["place"]["code"]
    device = app.test_client()
    assert _enter(device, code).status_code == 200
    assert _me(device)["place"] == 1


def test_the_course_shows_a_replaced_code_in_place_of_the_old_one(client):
    cid = _setup_course(client)
    old = _codes(client, cid, 2)
    new = client.post(f"/api/courses/{cid}/places/2/code").get_json()["place"]["code"]
    listed = client.get(f"/api/courses/{cid}").get_json()["course"]["places"]
    assert [p["code"] for p in listed] == [old[0], new]
    issued = client.post(f"/api/courses/{cid}/places/codes").get_json()["places"]
    listed = client.get(f"/api/courses/{cid}").get_json()["course"]["places"]
    # The answer lists each place as the course does.
    assert issued == listed


def test_a_readable_code_its_hash_does_not_name_is_not_shown(client, app):
    """Code from before 2026-11-22, run on the file since, replaced the code
    and left the old readable one; the course page shows no code that enters
    nothing, and the next start recovers the right one
    (test_lab_place_codes_readable.py)."""
    cid = _setup_course(client)
    _open(client, cid)
    codes = _codes(client, cid, 2)
    db = SessionLocal()
    m = db.query(M.CourseMembership).filter(
        M.CourseMembership.course_id == cid, M.CourseMembership.place_number == 2).one()
    m.code_hash = PC.hash_code("KMNPQ" if codes[1] != "KMNPQ" else "PQRTU")
    db.commit()
    listed = client.get(f"/api/courses/{cid}").get_json()["course"]["places"]
    assert listed[0]["code"] == codes[0]
    assert listed[1]["code"] is None and listed[1]["has_code"] is True
    assert _enter(app.test_client(), codes[1]).status_code == 401


def test_a_place_reads_no_code_of_its_course(client, app):
    cid = _setup_course(client)
    _open(client, cid)
    codes = _codes(client, cid, 3)
    device = app.test_client()
    assert _enter(device, codes[0]).status_code == 200
    raw = device.get(f"/api/courses/{cid}").get_data(as_text=True)
    assert not any(f'"{code}"' in raw for code in codes)


def test_a_code_taken_meanwhile_is_409(client, monkeypatch):
    """Two requests that draw the same code in the same moment: the unique
    index on the hash turns the second away."""
    from sqlalchemy.exc import IntegrityError
    from my_app.routes import courses_routes as CR
    cid = _setup_course(client)
    _codes(client, cid)

    def taken(_db, _place):
        raise IntegrityError("UPDATE course_memberships", {}, Exception("UNIQUE constraint failed"))
    monkeypatch.setattr(CR, "issue_code", taken)
    assert client.post(f"/api/courses/{cid}/places/1/code").status_code == 409
    assert client.get(f"/api/courses/{cid}").get_json()["course"]["places"][0]["has_code"]


def _perspective(owner_id=None, name="kept", place=None):
    """A perspective kept by the account `owner_id` or by the place `place`
    (`owner_place_id`, UCD-615 Stage 1)."""
    db = SessionLocal()
    p = M.InterceptionPrompt(owner_id=owner_id, owner_place_id=place, name=name, context_text="x")
    db.add(p)
    db.commit()
    return p.id


def _place(cid, number):
    """The id of place `number` of the course `cid`."""
    return SessionLocal().query(M.CourseMembership).filter_by(
        course_id=cid, place_number=number).one().id


def test_replacing_all_codes_ends_every_session_and_keeps_what_the_places_saved(client, app):
    """Every place gets a new code at once and the sessions of the old codes
    end. Replacing the codes deletes nothing (2026-11-14): a place keeps its
    number and what it saved, and a device that enters with the new code
    reaches the same place; the leader's own perspectives and the window
    stay. A place keeps its perspectives itself, without an account (UCD-615
    Stage 1, KONZEPT „Der Platz ist eine Nummer und ein Code“); an adapter
    trained at a place belongs to its course; drafts and works went with
    their tables."""
    cid = _setup_course(client)
    _open(client, cid)
    old = _codes(client, cid, 3)
    device = app.test_client()
    entered = _enter(device, old[0]).get_json()
    seats = [_place(cid, n) for n in (1, 2, 3)]
    kept = _perspective(place=seats[0])
    plain = _perspective(name="no version, no palette entry", place=seats[2])
    db = SessionLocal()
    db.add(M.PromptVersion(prompt_id=kept, version_no=1, name="kept", context_text="x"))
    db.add(M.CoursePaletteItem(course_id=cid, source_type=M.PaletteSourceType.custom,
                               prompt_id=kept))
    db.add(M.LoraAdapter(file="place-2.safetensors", name="place 2", course_id=cid))
    leader = db.query(M.User).filter_by(email="edu@example.org").one().id
    db.commit()
    own = _perspective(leader, "the leader's")

    resp = client.post(f"/api/courses/{cid}/places/codes")
    assert resp.status_code == 201
    issued = resp.get_json()["places"]
    assert [p["number"] for p in issued] == [1, 2, 3]
    assert not {p["code"] for p in issued} & set(old)

    assert _me(device)["user"] is None              # the old session ended
    for code in old:
        assert _enter(app.test_client(), code).status_code == 401
    SessionLocal.remove()
    db = SessionLocal()
    assert db.get(M.InterceptionPrompt, kept).owner_place_id == seats[0]
    assert db.get(M.InterceptionPrompt, plain).owner_place_id == seats[2]
    assert db.get(M.InterceptionPrompt, own) is not None
    assert db.query(M.PromptVersion).filter_by(prompt_id=kept).count() == 1
    assert db.query(M.CoursePaletteItem).filter_by(course_id=cid).count() == 1
    assert db.query(M.LoraAdapter).filter_by(course_id=cid).count() == 1
    assert [_place(cid, n) for n in (1, 2, 3)] == seats
    again = _enter(device, issued[0]["code"]).get_json()
    assert again["user"]["id"] == entered["user"]["id"]  # the same place
    course = client.get(f"/api/courses/{cid}").get_json()["course"]
    assert course["access_open"] and len(course["places"]) == 3


def test_replacing_all_codes_leaves_other_courses_alone(client, app):
    cid = _setup_course(client)
    other = _create_course(client, title="Course B").get_json()["course"]["id"]
    _open(client, cid)
    _open(client, other)
    _codes(client, cid)
    theirs = _codes(client, other)[0]

    assert client.post(f"/api/courses/{cid}/places/codes").status_code == 201
    assert _enter(app.test_client(), theirs).status_code == 200


def test_replacing_all_codes_of_a_course_without_places_issues_none(client):
    cid = _setup_course(client)
    resp = client.post(f"/api/courses/{cid}/places/codes")
    assert resp.status_code == 201
    assert resp.get_json()["places"] == []


def test_all_codes_taken_meanwhile_is_409_and_the_old_codes_still_enter(client, app, monkeypatch):
    """Place 1 has its new code when place 2 meets a code another request took
    in the same moment: nothing of it stands, and the old codes still enter."""
    from sqlalchemy.exc import IntegrityError
    from my_app.routes import courses_routes as CR
    cid = _setup_course(client)
    _open(client, cid)
    old = _codes(client, cid, 2)
    issue = CR.issue_code

    def taken(db, place):
        if place.place_number == 1:
            return issue(db, place)
        raise IntegrityError("UPDATE course_memberships", {}, Exception("UNIQUE constraint failed"))
    monkeypatch.setattr(CR, "issue_code", taken)
    assert client.post(f"/api/courses/{cid}/places/codes").status_code == 409
    SessionLocal.remove()
    for code in old:
        assert _enter(app.test_client(), code).status_code == 200


def test_closing_access_ends_sessions_and_reopening_admits_the_same_codes(client, app):
    cid = _setup_course(client)
    _open(client, cid)
    code = _codes(client, cid)[0]
    device = app.test_client()
    assert _enter(device, code).status_code == 200

    closed = client.delete(f"/api/courses/{cid}/access")
    assert closed.status_code == 200
    assert closed.get_json()["course"]["access_open"] is False
    # The session waits for the course (UCD-615 Stage 3): /me says so.
    me = _me(device)
    assert me["user"] is None and me["course_closed"] is True
    assert _enter(device, code).status_code == 403

    # "Open access" opens the closed date again within its time, and the
    # device's session holds its place again without the code.
    assert client.post(f"/api/courses/{cid}/access").status_code == 200
    me = _me(device)
    assert me["user"] is not None and me["place"] == 1 and "course_closed" not in me
    assert _enter(device, code).status_code == 200

    # A date of its own opens it as well.
    assert client.delete(f"/api/courses/{cid}/access").status_code == 200
    _open(client, cid)
    assert _enter(device, code).status_code == 200


def test_window_running_out_ends_sessions(client, app, monkeypatch):
    cid = _setup_course(client)
    _open(client, cid, hours=1)
    code = _codes(client, cid)[0]
    device = app.test_client()
    assert _enter(device, code).status_code == 200

    # Fast-forward the place module's clock past the window.
    later = PC._utcnow() + _dt.timedelta(hours=2)
    monkeypatch.setattr(PC, "_utcnow", lambda: later)
    assert _me(device)["user"] is None
    resp = _enter(device, code)
    assert resp.status_code == 403
    assert resp.get_json()["error"] == "access_closed"


def test_archiving_ends_sessions(client, app):
    cid = _setup_course(client)
    _open(client, cid)
    code = _codes(client, cid)[0]
    device = app.test_client()
    assert _enter(device, code).status_code == 200
    assert client.patch(f"/api/courses/{cid}", json={"archived": True}).status_code == 200
    assert _me(device)["user"] is None
    assert _enter(device, code).status_code == 403


def test_a_participant_session_without_a_place_ends(client, app):
    """A session of the course key before the places holds no place."""
    cid = _setup_course(client)
    _open(client, cid)
    _codes(client, cid)
    device = app.test_client()
    with device.session_transaction() as s:
        s["role"], s["course_id"] = "participant", cid
    assert _me(device)["user"] is None
    assert device.get(f"/api/courses/{cid}").status_code == 401


def test_a_session_passes_to_no_account_made_under_its_id(client, app):
    """SQLite gives the id of the newest account, once it is deleted, to the
    next account made. The browser still signed in as the deleted educator
    reaches neither the new account nor, once that is an admin, the admin
    routes; the new account signs in as itself."""
    _make_admin()
    _login(client, "admin")
    first = _account_with_password(client, "first@example.org", "first-password-123")
    old = app.test_client()
    assert _login(old, "first@example.org", "first-password-123").status_code == 200
    assert client.delete(f"/api/admin/users/{first}", headers=_csrf(client)).status_code == 200
    second = _account_with_password(client, "second@example.org", "second-password-123")
    assert second == first
    assert client.patch(f"/api/admin/users/{second}", json={"role": "admin"}, headers=_csrf(client)).status_code == 200
    assert _me(old)["user"] is None
    assert old.get("/api/admin/users").status_code in (401, 403)
    new = app.test_client()
    assert _login(new, "second@example.org", "second-password-123").status_code == 200
    assert new.get("/api/admin/users").status_code == 200


def test_a_session_signed_in_before_the_account_stamp_keeps_its_account(client):
    _make_educator()
    _login(client, "edu@example.org")
    with client.session_transaction() as s:
        del s["user_stamp"]
    assert _me(client)["user"]["identifier"] == "edu@example.org"
    with client.session_transaction() as s:
        assert "user_stamp" in s
    assert _me(client)["user"]["identifier"] == "edu@example.org"


def test_a_session_that_holds_a_place_account_without_its_place_ends(client, app):
    """A role claim from before a demotion, or the account of a place from
    before UCD-615 Stage 1 (lab/db.py `_accountless_places` deletes them at
    the start): the session holds an account with the participant role
    without having entered a place."""
    cid = _setup_course(client)
    _open(client, cid)
    _codes(client, cid)
    uid = _make_user(M.Role.participant)
    device = app.test_client()
    with device.session_transaction() as s:
        s["user_id"], s["role"] = uid, "educator"
    assert _me(device)["user"] is None
    assert device.get(f"/api/courses/{cid}").status_code == 401


def test_a_removed_place_ends_the_session(client, app):
    """A place carries no account to deactivate (UCD-615 Stage 1); its
    removal ends the sessions that entered it, and those of the other places
    hold."""
    cid = _setup_course(client)
    _open(client, cid)
    first, second = _codes(client, cid, 2)
    a, b = app.test_client(), app.test_client()
    _enter(a, first)
    _enter(b, second)
    db = SessionLocal()
    db.query(M.CourseMembership).filter(
        M.CourseMembership.course_id == cid, M.CourseMembership.place_number == 1
    ).one().status = M.MembershipStatus.removed
    db.commit()
    assert _me(a)["user"] is None
    assert _me(b)["place"] == 2


def test_deleting_the_course_ends_the_session_under_the_strictest_level(client, app, level):
    """The session keeps a course that no longer exists, and a course the
    resolver cannot find means the strictest level."""
    cid = _setup_course(client, safety="youth")
    _open(client, cid)
    code = _codes(client, cid)[0]
    device = app.test_client()
    assert _enter(device, code).status_code == 200
    assert level(device) == "youth"
    assert client.delete(f"/api/courses/{cid}", json={"confirm": True}).status_code == 200
    assert _me(device)["user"] is None
    assert level(device) == "kids"


def test_a_course_made_under_a_deleted_course_id_is_not_the_session_course(client, app, level):
    """SQLite gives the id of the newest course, once deleted, to the next
    course made. The ended session of a device of the deleted course stays
    under the strictest level."""
    cid = _setup_course(client, safety="kids")
    _open(client, cid)
    code = _codes(client, cid)[0]
    device = app.test_client()
    assert _enter(device, code).status_code == 200
    assert client.delete(f"/api/courses/{cid}", json={"confirm": True}).status_code == 200
    assert _me(device)["user"] is None
    made = _create_course(client, title="Course B", safety="installation").get_json()["course"]
    assert made["id"] == cid
    assert level(device) == "kids"


def test_a_role_change_ends_the_session(client, app):
    """A place has no account whose role could change (UCD-615 Stage 1); an
    account signed in as a course leader and demoted to the participant
    role since holds no place, and its session ends."""
    _make_educator()
    device = app.test_client()
    assert _login(device, "edu@example.org").status_code == 200
    db = SessionLocal()
    db.query(M.User).filter_by(email="edu@example.org").one().role = M.Role.participant
    db.commit()
    assert _me(device)["user"] is None
    assert _create_course(device).status_code == 401


def test_an_ended_session_keeps_the_course_level(client, app, level):
    """The device of a place stays under its course's safety level once the
    place session has ended, and falls to the installation's at a sign-out."""
    cid = _setup_course(client, safety="kids")
    _open(client, cid)
    code = _codes(client, cid)[0]
    device = app.test_client()
    assert _enter(device, code).status_code == 200
    assert level(device) == "kids"

    assert client.delete(f"/api/courses/{cid}/access").status_code == 200
    assert _me(device)["user"] is None
    assert level(device) == "kids"

    device.post("/api/auth/logout")
    assert level(device) == "adult"


def test_an_end_inside_a_streamed_response_reaches_the_cookie(client, app):
    """A streamed response writes its cookie before its body. The check runs
    before the view, so a session that ends in a stream stays ended once its
    place is back. A closed course ends no session since UCD-615 Stage 1
    (the device is back at its place once the course opens again); the
    removal of the place does."""
    from flask import Response, stream_with_context
    from my_app.lab.auth_service import current_user

    def stream():
        def body():
            yield str(getattr(current_user(), "id", None))
        return Response(stream_with_context(body()))
    app.add_url_rule("/api/_stream", "stream", stream)

    cid = _setup_course(client)
    _open(client, cid)
    code = _codes(client, cid)[0]
    device = app.test_client()
    assert _enter(device, code).status_code == 200

    def place_status(status):
        db = SessionLocal()
        db.query(M.CourseMembership).filter_by(course_id=cid, place_number=1).one().status = status
        db.commit()
    place_status(M.MembershipStatus.removed)
    assert device.get("/api/_stream").get_data(as_text=True) == "None"
    place_status(M.MembershipStatus.active)
    assert _me(device)["user"] is None


def test_a_place_login_drops_the_settings_flag(client, app):
    """A browser signed in to the settings enters a place: once the place
    session ends, it reaches no admin account. The settings password alone
    signs nobody in since 2026-11-15 (lab/sign_in_gate.py, `signed_in_user`);
    the flag still goes with the place login."""
    _make_admin()
    cid = _setup_course(client)
    _open(client, cid)
    code = _codes(client, cid)[0]
    device = app.test_client()
    with device.session_transaction() as s:
        s["settings_authenticated"] = True
    assert _me(device)["user"] is None
    assert _enter(device, code).status_code == 200
    with device.session_transaction() as s:
        assert "settings_authenticated" not in s
    client.delete(f"/api/courses/{cid}/access")
    assert _me(device)["user"] is None


def test_a_session_that_cannot_be_checked_has_no_account(client, app, level, monkeypatch):
    """Where the database refuses the check, the request has no account and
    runs under the course's level, and the session stays for the next
    request to check."""
    from my_app.lab import auth_service as AS
    cid = _setup_course(client, safety="kids")
    _open(client, cid)
    code = _codes(client, cid)[0]
    device = app.test_client()
    assert _enter(device, code).status_code == 200

    def refused():
        raise RuntimeError("database is locked")
    real = AS._place_verdict
    monkeypatch.setattr(AS, "_place_verdict", refused)
    assert _me(device)["user"] is None
    assert device.get(f"/api/courses/{cid}").status_code == 401
    assert level(device) == "kids"

    monkeypatch.setattr(AS, "_place_verdict", real)
    me = _me(device)
    assert me["user"]["role"] == "participant" and me["place"] == 1


def test_me_tells_an_unchecked_session_from_an_ended_one(client, app, monkeypatch):
    """A device asking whether its sign-in holds reads `unverified` where the
    database refused the check, and a plain signed-out answer once the code
    is replaced, the account is gone, or there was no session."""
    from my_app.lab import auth_service as AS
    cid = _setup_course(client)
    _open(client, cid)
    code = _codes(client, cid)[0]
    device = app.test_client()
    assert _enter(device, code).status_code == 200
    assert "unverified" not in _me(device)

    def refused():
        raise RuntimeError("database is locked")
    real = AS._place_verdict
    monkeypatch.setattr(AS, "_place_verdict", refused)
    me = _me(device)
    assert me["user"] is None and me["unverified"] is True

    monkeypatch.setattr(AS, "_place_verdict", real)
    assert _me(device)["place"] == 1
    assert client.post(f"/api/courses/{cid}/places/1/code").status_code == 201
    me = _me(device)
    assert me["user"] is None and "unverified" not in me

    gone = app.test_client()
    with gone.session_transaction() as s:
        s["user_id"], s["role"] = 9999, "educator"
    me = _me(gone)
    assert me["user"] is None and "unverified" not in me
    assert "unverified" not in _me(app.test_client())


def test_educator_login_drops_the_place_binding(client, app):
    cid = _setup_course(client)
    _open(client, cid)
    code = _codes(client, cid)[0]
    device = app.test_client()
    assert _enter(device, code).status_code == 200
    assert _login(device, "edu@example.org").status_code == 200
    me = _me(device)
    assert me["user"]["role"] == "educator"
    assert me["course_id"] is None and me["place"] is None


def test_educator_login_does_not_set_course_id(client):
    """An educator login must NOT auto-pin course_id (Entscheid 1)."""
    _make_educator()
    _login(client, "edu@example.org")
    me = _me(client)
    assert me["user"]["role"] == "educator"
    assert me["course_id"] is None and me["place"] is None


# ---------------------------------------------------------------------------
# F) What a place reads, and what it cannot do
# ---------------------------------------------------------------------------
def test_a_place_reads_its_course_without_the_places(client, app):
    cid = _setup_course(client)
    _open(client, cid)
    code = _codes(client, cid, 2)[0]
    device = app.test_client()
    _enter(device, code)
    course = device.get(f"/api/courses/{cid}").get_json()["course"]
    assert course["id"] == cid and "places" not in course
    assert [c["id"] for c in device.get("/api/courses").get_json()["courses"]] == [cid]


def test_a_place_manages_nothing(client, app):
    cid = _setup_course(client)
    _open(client, cid)
    code = _codes(client, cid)[0]
    device = app.test_client()
    _enter(device, code)
    assert _add_places(device, cid).status_code == 403
    assert device.post(f"/api/courses/{cid}/places/1/code").status_code == 403
    assert device.post(f"/api/courses/{cid}/places/codes").status_code == 403
    assert _open(device, cid).status_code == 403
    assert device.delete(f"/api/courses/{cid}/access").status_code == 403
    assert device.patch(f"/api/courses/{cid}", json={"title": "x"}).status_code == 403


def test_a_place_leads_no_course(client, app):
    """A place acts under its id negated (UCD-615 Stage 1, `PlacePrincipal`,
    KONZEPT „Der Platz ist eine Nummer und ein Code“): the leader's row of
    the account that carries the place's id as its own leads nothing for
    the place."""
    cid = _setup_course(client)
    _open(client, cid)
    code = _codes(client, cid)[0]
    device = app.test_client()
    place_id = -_enter(device, code).get_json()["user"]["id"]
    db = SessionLocal()
    assert db.query(M.CourseEducator).filter_by(course_id=cid, user_id=place_id).count() == 1
    assert _add_places(device, cid).status_code == 403
    assert device.post(f"/api/courses/{cid}/places/1/code").status_code == 403
    assert device.post(f"/api/courses/{cid}/places/codes").status_code == 403
    assert _open(device, cid).status_code == 403
    assert device.patch(f"/api/courses/{cid}", json={"title": "x"}).status_code == 403
    assert device.get(f"/api/courses/{cid}/deletion-impact").status_code == 403
    assert "places" not in device.get(f"/api/courses/{cid}").get_json()["course"]


def test_a_place_is_a_member_of_its_own_course_alone(client, app):
    cid = _setup_course(client)
    other = _create_course(client, title="Course B").get_json()["course"]["id"]
    _open(client, cid)
    code = _codes(client, cid)[0]
    device = app.test_client()
    assert _enter(device, code).status_code == 200
    # The other course has a place with the same number.
    _codes(client, other)
    assert device.get(f"/api/courses/{other}").status_code == 403
    assert device.get(f"/api/courses/{other}/palette").status_code == 403
    assert device.get(f"/api/courses/{cid}").status_code == 200
    assert [c["id"] for c in device.get("/api/courses").get_json()["courses"]] == [cid]


def test_a_membership_without_a_place_grants_nothing(client, app):
    """An educator who joined another's course with its join code, before
    the places, reads nothing of it and lists nothing."""
    cid = _setup_course(client)
    other = _make_educator(email="other@example.org")
    db = SessionLocal()
    db.add(M.CourseMembership(course_id=cid, user_id=other))
    db.commit()
    stranger = app.test_client()
    _login(stranger, "other@example.org")
    assert stranger.get(f"/api/courses/{cid}").status_code == 403
    assert stranger.get(f"/api/courses/{cid}/palette").status_code == 403
    assert stranger.get("/api/courses").get_json()["courses"] == []


def test_a_course_id_beyond_any_row_is_404(client):
    """For a leader and for the admin, on the routes of the places."""
    _make_admin()
    _setup_course(client)
    big = 2**63
    calls = (("post", f"/api/courses/{big}/places"), ("post", f"/api/courses/{big}/places/1/code"),
             ("post", f"/api/courses/{big}/places/codes"),
             ("get", f"/api/courses/{big}/dates"), ("post", f"/api/courses/{big}/dates"),
             ("delete", f"/api/courses/{big}/dates/1"), ("delete", f"/api/courses/{big}/access"),
             ("get", f"/api/courses/{big}"), ("delete", f"/api/courses/{big}"))
    for who in ("edu@example.org", "admin"):
        client.post("/api/auth/logout")
        _login(client, who)
        for method, path in calls:
            assert getattr(client, method)(path, json={}).status_code == 404, (who, method, path)


def test_an_id_beyond_sqlite_integer_names_no_row_on_any_path(client):
    """my_app/utils/url_ids.py: beyond 2**63 - 1 a path answers 404."""
    _make_admin()
    cid = _setup_course(client)
    big = 2**63
    assert client.patch(f"/api/courses/{cid}/palette/{big}", json={"enabled": False}).status_code == 404
    assert client.delete(f"/api/courses/{cid}/palette/{big}").status_code == 404
    assert client.post(f"/api/courses/{cid}/places/{big}/code").status_code == 404
    client.post("/api/auth/logout")
    _login(client, "admin")
    assert client.patch(f"/api/admin/users/{big}", json={"locale": "de"}).status_code == 404
    assert client.delete(f"/api/admin/users/{big}").status_code == 404


def test_the_app_bounds_its_integers_before_the_first_blueprint():
    """create_app() installs the converter before any rule takes one."""
    source = (Path(__file__).resolve().parents[1] / "my_app" / "__init__.py").read_text()
    installed = source.index("install_row_id_converter(app)")
    assert installed < source.index("app.register_blueprint(")


def test_a_date_wants_two_moments_with_offsets_and_an_end_ahead(client):
    cid = _setup_course(client)
    url = f"/api/courses/{cid}/dates"
    now = _dt.datetime.now(_dt.timezone.utc)
    start = (now + _dt.timedelta(hours=1)).isoformat()
    end = (now + _dt.timedelta(hours=3)).isoformat()
    assert client.post(url, json={}).status_code == 400
    assert client.post(url, json={"starts_at": start}).status_code == 400
    assert client.post(url, json={"starts_at": "tomorrow", "ends_at": end}).status_code == 400
    # The end lies after the beginning, and ahead.
    assert client.post(url, json={"starts_at": end, "ends_at": start}).status_code == 400
    assert client.post(url, json={"starts_at": start, "ends_at": start}).status_code == 400
    past = (now - _dt.timedelta(minutes=1)).isoformat()
    assert client.post(url, json={"starts_at": (now - _dt.timedelta(hours=2)).isoformat(),
                                  "ends_at": past}).status_code == 400
    # A moment without an offset names a different moment in every zone.
    naive = (_dt.datetime.now() + _dt.timedelta(hours=3)).isoformat()
    assert client.post(url, json={"starts_at": start, "ends_at": naive}).status_code == 400
    assert client.post(url, json={"starts_at": start, "ends_at": "2031-01-01"}).status_code == 400
    assert client.post(url, json={"starts_at": start,
                                  "ends_at": "9999-12-31T23:30:00-01:00"}).status_code == 400
    assert client.post(url, json=[1]).status_code == 400
    assert client.get(url).get_json()["dates"] == []

    # A moment in another zone is kept as the same moment, in UTC.
    zone = _dt.timezone(_dt.timedelta(hours=2))
    begins = _dt.datetime.now(zone) + _dt.timedelta(hours=1)
    ends = begins + _dt.timedelta(hours=2)
    resp = client.post(url, json={"starts_at": begins.isoformat(), "ends_at": ends.isoformat()})
    assert resp.status_code == 201
    date = resp.get_json()["date"]
    assert date["state"] == "requested" and date["running"] is False
    for key, moment in (("starts_at", begins), ("ends_at", ends)):
        stored = _dt.datetime.fromisoformat(date[key])
        assert stored.utcoffset() == _dt.timedelta(0) and stored == moment
    course = resp.get_json()["course"]
    assert course["access_open"] is False and course["requested_count"] == 1


def test_the_roster_and_the_course_key_are_gone(client):
    cid = _setup_course(client)
    assert client.post(f"/api/courses/{cid}/members", json={"username": "x"}).status_code == 404
    assert client.post(f"/api/courses/{cid}/access-key", json={}).status_code == 404
    assert client.post("/api/courses/join", json={"join_code": "ABCDEF"}).status_code == 404


# ---------------------------------------------------------------------------
# deletion-impact
# ---------------------------------------------------------------------------
def test_deletion_impact_counts_places(client):
    """The table of works was never written and went with UCD-615 Stage 1
    (K14); the preview still names `course_works`, as 0, for the course page
    that reads it."""
    cid = _setup_course(client)
    _codes(client, cid, 3)

    impact = client.get(f"/api/courses/{cid}/deletion-impact").get_json()["impact"]
    assert impact["places"] == 3
    assert impact["course_works"] == 0

    # A removed membership keeps its number (lab/db.py) and is no place: the
    # preview counts the same places the course card does.
    db = SessionLocal()
    removed = db.query(M.CourseMembership).filter(
        M.CourseMembership.course_id == cid,
        M.CourseMembership.place_number.isnot(None)).first()
    removed.status = M.MembershipStatus.removed
    db.commit()
    impact = client.get(f"/api/courses/{cid}/deletion-impact").get_json()["impact"]
    assert impact["places"] == 2


def test_delete_course_without_confirm_returns_409_with_impact(client):
    cid = _setup_course(client)
    _codes(client, cid)
    resp = client.delete(f"/api/courses/{cid}", json={})
    assert resp.status_code == 409
    assert resp.get_json()["impact"]["places"] == 1


def test_delete_course_confirmed_removes_its_places(client):
    """The places go with their course. They carry no account (UCD-615
    Stage 1, KONZEPT „Der Platz ist eine Nummer und ein Code“), so the
    answer names none removed."""
    cid = _setup_course(client)
    _codes(client, cid, 2)
    resp = client.delete(f"/api/courses/{cid}", json={"confirm": True})
    assert resp.status_code == 200
    assert resp.get_json()["deleted"]["participant_accounts_removed"] == 0
    db = SessionLocal()
    assert db.query(M.CourseMembership).filter_by(course_id=cid).count() == 0
    assert db.query(M.User).filter(M.User.role == M.Role.participant).count() == 0


# ---------------------------------------------------------------------------
# G) The course a leader works in (2026-11-14): chosen in the sign-in field
#    of the header, or none, the account's own use ("Eigene Nutzung")
# ---------------------------------------------------------------------------
def _choose(client, cid):
    return client.post("/api/auth/active-course", json={"course_id": cid})


def test_a_leader_works_in_own_use_until_choosing(client, level):
    _setup_course(client, safety="kids")
    me = _me(client)
    assert me["course_id"] is None and me["course"] is None
    assert level(client) == "adult"


def test_a_chosen_course_holds_its_own_level(client, level):
    # A course entered without its stamp would run at the strictest level,
    # kids; youth shows that the course chosen is the course entered.
    cid = _setup_course(client, safety="youth")
    resp = _choose(client, cid)
    assert resp.status_code == 200
    assert resp.get_json()["course"] == {"id": cid, "name": "Course A", "together_profile": "workshop"}
    assert _me(client)["course"] == {"id": cid, "name": "Course A", "together_profile": "workshop"}
    assert level(client) == "youth"


def test_a_leader_sets_the_visible_ai_sign_for_own_use_and_every_course(client, app):
    """Off in a new account; the places of the account's courses are told the
    same form, those of another leader's course none."""
    cid = _setup_course(client)
    _open(client, cid)
    device = app.test_client()
    code = _codes(client, cid)[0]
    assert _enter(device, code).get_json()["ai_sign"] is None
    assert _me(client)["ai_sign"] is None and _me(client)["own_ai_sign"] is None

    def choose(who, form):
        return who.post("/api/auth/ai-sign", json={"form": form}, headers=_csrf(who))

    for wrong in ("huge", True, 1, "", ["chip"]):
        assert choose(client, wrong).status_code == 400
    assert client.post("/api/auth/ai-sign", json={}, headers=_csrf(client)).status_code == 400
    for form in ("chip", "band"):
        told = choose(client, form)
        assert told.status_code == 200 and told.get_json()["ai_sign"] == form
        assert _me(device)["ai_sign"] == form and "own_ai_sign" not in _me(device)
        assert _choose(client, cid).get_json()["ai_sign"] == form
        assert _choose(client, None).get_json()["ai_sign"] == form
    assert _enter(app.test_client(), code).get_json()["ai_sign"] == "band"
    assert _login(app.test_client(), "edu@example.org").get_json()["ai_sign"] == "band"

    # A place chooses none, and nobody without a sign-in.
    assert choose(device, "chip").status_code == 403
    assert app.test_client().post("/api/auth/ai-sign", json={"form": "chip"}).status_code in (401, 403)
    assert _me(device)["ai_sign"] == "band"

    # An admin at work in this course sees its form, and beside it their own.
    _make_admin()
    admin = app.test_client()
    _login(admin, "admin")
    seen = _choose(admin, cid).get_json()
    assert seen["ai_sign"] == "band" and seen["own_ai_sign"] is None

    assert choose(client, None).get_json()["ai_sign"] is None
    assert _me(device)["ai_sign"] is None


def test_a_leader_sets_the_band_of_the_print_sheet(client, app):
    """Every part in a new account; the places of the account's courses are
    told the same, and choose nothing themselves."""
    from my_app.lab.print_band import PARTS
    cid = _setup_course(client)
    _open(client, cid)
    device = app.test_client()
    code = _codes(client, cid)[0]
    assert _enter(device, code).get_json()["print_band"] == list(PARTS)
    assert _me(client)["print_band"] == _me(client)["own_print_band"] == list(PARTS)

    def choose(who, parts):
        return who.post("/api/auth/print-band", json={"parts": parts}, headers=_csrf(who))

    for wrong in ("model", True, {"model": 1}, ["huge"], [["model"]], [1]):
        assert choose(client, wrong).status_code == 400, wrong
    assert client.post("/api/auth/print-band", json={}, headers=_csrf(client)).status_code == 400
    for parts in (["date", "model"], [], None, ["original"]):
        told = choose(client, parts)
        kept = None if parts is None else [p for p in PARTS if p in parts]
        assert told.status_code == 200 and told.get_json()["print_band"] == kept
        assert _me(device)["print_band"] == kept and "own_print_band" not in _me(device)
        assert _choose(client, cid).get_json()["print_band"] == kept
        assert _choose(client, None).get_json()["print_band"] == kept
    assert _login(app.test_client(), "edu@example.org").get_json()["print_band"] == ["original"]

    assert choose(device, None).status_code == 403
    assert app.test_client().post("/api/auth/print-band", json={"parts": None}).status_code in (401, 403)

    _make_admin()
    admin = app.test_client()
    _login(admin, "admin")
    seen = _choose(admin, cid).get_json()
    assert seen["print_band"] == ["original"] and seen["own_print_band"] == list(PARTS)


def test_a_leader_sets_how_far_the_model_chip_goes(client, app):
    """The largest picture and video, and whether a length may be chosen: told
    to the places of the account's courses, which choose nothing themselves."""
    from my_app.lab.output_limits import DEFAULT
    cid = _setup_course(client)
    _open(client, cid)
    device = app.test_client()
    code = _codes(client, cid)[0]
    assert _enter(device, code).get_json()["output_limits"] == DEFAULT
    assert _me(client)["output_limits"] == _me(client)["own_output_limits"] == DEFAULT

    def choose(who, limits):
        return who.post("/api/auth/output-limits", json={"limits": limits}, headers=_csrf(who))

    for wrong in (None, "1k", {}, {"image": "1k"}, {**DEFAULT, "image": "4k"}, {**DEFAULT, "video": "1k"},
                  {**DEFAULT, "seconds": 1}, {**DEFAULT, "image": ["1k"]}, {**DEFAULT, "more": True}):
        assert choose(client, wrong).status_code == 400, wrong
    assert client.post("/api/auth/output-limits", json={}, headers=_csrf(client)).status_code == 400
    chosen = {"image": "1.5k", "video": "720p", "seconds": True}
    told = choose(client, chosen)
    assert told.status_code == 200 and told.get_json()["output_limits"] == chosen
    assert _me(device)["output_limits"] == chosen and "own_output_limits" not in _me(device)
    assert _choose(client, cid).get_json()["output_limits"] == chosen
    assert _login(app.test_client(), "edu@example.org").get_json()["output_limits"] == chosen

    assert choose(device, DEFAULT).status_code == 403
    assert app.test_client().post("/api/auth/output-limits",
                                  json={"limits": DEFAULT}).status_code in (401, 403)

    _make_admin()
    admin = app.test_client()
    _login(admin, "admin")
    seen = _choose(admin, cid).get_json()
    assert seen["output_limits"] == chosen and seen["own_output_limits"] == DEFAULT


def test_a_leader_returns_to_own_use(client, level):
    cid = _setup_course(client, safety="youth")
    _choose(client, cid)
    resp = _choose(client, None)
    assert resp.status_code == 200
    assert resp.get_json()["course_id"] is None
    assert resp.get_json()["course"] is None
    assert level(client) == "adult"


def test_a_leader_cannot_choose_a_course_led_by_another(client):
    cid = _setup_course(client)
    _make_educator(email="other@example.org")
    _login(client, "other@example.org")
    assert _choose(client, cid).status_code == 403
    assert _me(client)["course_id"] is None


def test_an_admin_chooses_any_course(client, app):
    cid = _setup_course(client)
    _make_admin()
    admin = app.test_client()
    _login(admin, "admin")
    assert _choose(admin, cid).status_code == 200
    assert _me(admin)["course_id"] == cid


def test_an_admin_lists_the_courses_they_lead(client, app):
    """The course list is the course overview's: an admin finds there the
    courses they lead, and another leader's course stays out (2026-11-22)."""
    other = _setup_course(client)
    _make_admin()
    admin = app.test_client()
    _login(admin, "admin")
    own = _create_course(admin, title="Own").get_json()["course"]["id"]
    assert [c["id"] for c in admin.get("/api/courses").get_json()["courses"]] == [own]
    assert [c["id"] for c in client.get("/api/courses").get_json()["courses"]] == [other]


def test_the_choice_takes_a_course_id_or_null(client):
    cid = _setup_course(client)
    assert client.post("/api/auth/active-course", json={}).status_code == 400
    assert client.post("/api/auth/active-course", data="x",
                       content_type="text/plain").status_code == 400
    for bad in (True, "1", 1.5, [cid]):
        assert _choose(client, bad).status_code == 400, bad
    for impossible in (0, -1, 2**63, 2**80):
        assert _choose(client, impossible).status_code == 404, impossible
    # An id the leader leads no course under is refused whether or not a
    # course has it: the answer tells nobody which ids exist.
    assert _choose(client, cid + 1).status_code == 403
    assert _me(client)["course_id"] is None


def test_an_admin_learns_that_no_course_has_an_id(client, app):
    cid = _setup_course(client)
    _make_admin()
    admin = app.test_client()
    _login(admin, "admin")
    assert _choose(admin, cid + 1).status_code == 404


def test_a_database_that_refuses_ends_no_request(client, app, monkeypatch):
    # The check of a chosen course runs before every request of the API; where
    # the database refuses it, the request is served and the choice stays.
    from my_app.lab import auth_service
    app.add_url_rule("/api/_ping", "ping", lambda: "ok")
    cid = _setup_course(client)
    assert _choose(client, cid).status_code == 200

    def refuse(*args, **kwargs):
        raise RuntimeError("database is locked")

    monkeypatch.setattr(auth_service, "current_user", refuse)
    assert client.get("/api/_ping").status_code == 200
    monkeypatch.undo()
    assert _me(client)["course_id"] == cid


def test_choosing_needs_a_sign_in(client):
    assert _choose(client, None).status_code == 401


def test_a_place_cannot_choose(client, app):
    cid = _setup_course(client)
    _open(client, cid)
    code = _codes(client, cid)[0]
    device = app.test_client()
    assert _enter(device, code).status_code == 200
    assert _choose(device, None).status_code == 403
    assert _choose(device, cid).status_code == 403
    assert _me(device)["course"] == {"id": cid, "name": "Course A", "together_profile": "workshop"}


def test_the_choice_ends_when_the_account_no_longer_leads(client, app):
    """An admin passes every course; made an educator, the account keeps no
    choice of a course it does not lead."""
    cid = _setup_course(client)
    _make_admin()
    former = _make_user(M.Role.admin, username="former")
    former_client = app.test_client()
    _login(former_client, "former")
    assert _choose(former_client, cid).status_code == 200
    admin = app.test_client()
    _login(admin, "admin")
    assert admin.patch(f"/api/admin/users/{former}", json={"role": "educator"},
                       headers=_csrf(admin)).status_code == 200
    me = _me(former_client)
    assert me["course_id"] is None and me["course"] is None


def test_the_choice_ends_with_its_course(client, app, level):
    cid = _setup_course(client, safety="youth")
    _make_admin()
    admin = app.test_client()
    _login(admin, "admin")
    assert _choose(admin, cid).status_code == 200
    # SQLite gives the id of a deleted course to the next course made
    # (`courses.id` has no AUTOINCREMENT); the admin, who passes every
    # course, would find itself in the new one without the stamp.
    db = SessionLocal()
    made = db.get(M.Course, cid).created_at
    db.delete(db.get(M.Course, cid))
    db.commit()
    again = M.Course(name="Course B", safety_level="kids",
                     created_at=made + _dt.timedelta(minutes=1))
    db.add(again)
    db.commit()
    assert again.id == cid
    me = _me(admin)
    assert me["course_id"] is None and me["course"] is None
    assert level(admin) == "adult"


# ---------------------------------------------------------------------------
# H) Favorites follow the account of a place (2026-11-14): kept under every
#    code the place is given, kept on the device while its sign-in has ended,
#    and gone with the account
# ---------------------------------------------------------------------------
class _Run:
    """A run as the favorites routes read it, with nothing in it."""
    metadata = {}


@pytest.fixture
def favorites(app, monkeypatch, favorites_store_of_its_own):
    """The favorites routes on this app. Every run exists and keeps its piece;
    what a run holds is not what this section tests."""
    import my_app.routes.favorites_routes as FR
    monkeypatch.setattr(FR, "load_recorder", lambda run_id, base_path=None: _Run())
    monkeypatch.setattr(FR, "_keeps_media", lambda recorder, media_type: True)
    monkeypatch.setattr(FR, "_listable", lambda fav, recorder, level: True)
    app.register_blueprint(FR.favorites_bp)
    return favorites_store_of_its_own


TABLET = "tablet-07_2026-11-14"


def _star(client, run_id, device_id=TABLET):
    return client.post("/api/favorites",
                       json={"run_id": run_id, "media_type": "audio", "device_id": device_id})


def _mine(client, device_id=TABLET):
    r = client.get(f"/api/favorites?device_id={device_id}&view_mode=per_user")
    assert r.status_code == 200
    return [f["run_id"] for f in r.get_json()["favorites"]]


def _stored(store):
    import json as _json
    return {f["run_id"]: f for f in
            _json.loads((store / "favorites.json").read_text(encoding="utf-8"))["favorites"]}


def test_a_place_finds_its_favorites_under_its_new_code(client, app, favorites):
    cid = _setup_course(client)
    _open(client, cid)
    code = _codes(client, cid)[0]
    device = app.test_client()
    assert _enter(device, code).status_code == 200
    assert _star(device, "run_place").status_code == 201
    # A place keeps under its own number, negative so that no account id
    # meets it (UCD-615 Stage 1, KONZEPT „Der Platz ist eine Nummer und ein Code“).
    assert _stored(favorites)["run_place"]["owner_id"] == -_place(cid, 1)

    new = client.post(f"/api/courses/{cid}/places/codes").get_json()["places"][0]["code"]
    # The sign-in has ended: the device asks as a device, and the place's
    # favorite is not its own.
    assert _mine(device) == []
    assert _enter(device, new).status_code == 200
    assert _mine(device, "another-tablet_2026-11-21") == ["run_place"]


def test_a_device_whose_sign_in_has_ended_keeps_on_the_device(client, app, favorites):
    """While the course is closed the device keeps as a device without an
    account. Once the access is open again the place enters with its code and
    reaches from that device, the same day, what it kept in between."""
    cid = _setup_course(client)
    _open(client, cid)
    code = _codes(client, cid)[0]
    device = app.test_client()
    assert _enter(device, code).status_code == 200
    assert client.delete(f"/api/courses/{cid}/access").status_code == 200
    assert _star(device, "run_after").status_code == 201
    kept = _stored(favorites)["run_after"]
    assert kept["owner_id"] is None and kept["device_id"] == TABLET
    assert _mine(device) == ["run_after"]

    assert _open(client, cid).status_code == 201
    assert _enter(device, code).status_code == 200
    assert _me(device)["user"]["role"] == "participant"
    assert _mine(device) == ["run_after"]
    assert _mine(device, "another-tablet_2026-11-21") == []
    again = _star(device, "run_after")
    assert again.status_code == 409 and again.get_json()["error"] == "Favorite already exists"
    assert device.delete(f"/api/favorites/run_after?device_id={TABLET}").status_code == 200


def test_a_leader_keeps_what_the_browser_starred_before_signing_in(app, favorites):
    _make_educator()
    browser = app.test_client()
    assert _star(browser, "run_before").status_code == 201
    assert _login(browser, "edu@example.org").status_code == 200
    assert _mine(browser) == ["run_before"]
    assert _mine(browser, "another-browser_2026-11-14") == []
    assert browser.delete(f"/api/favorites/run_before?device_id={TABLET}").status_code == 200


def test_an_unchecked_place_session_changes_no_favorite(client, app, favorites, monkeypatch):
    """Where the database refuses the check of a place session, the
    favourites answer 503 and the store stays as it was."""
    from my_app.lab import auth_service as AS
    cid = _setup_course(client)
    _open(client, cid)
    code = _codes(client, cid)[0]
    device = app.test_client()
    assert _enter(device, code).status_code == 200
    assert _star(device, "run_place").status_code == 201
    before = (favorites / "favorites.json").read_text(encoding="utf-8")

    def refused():
        raise RuntimeError("database is locked")
    monkeypatch.setattr(AS, "_place_verdict", refused)
    assert device.get(f"/api/favorites?device_id={TABLET}&view_mode=per_user").status_code == 503
    assert _star(device, "run_other").status_code == 503
    assert device.delete(f"/api/favorites/run_place?device_id={TABLET}").status_code == 503
    assert device.patch("/api/favorites/run_place",
                        json={"user_note": "x", "device_id": TABLET}).status_code == 503
    assert (favorites / "favorites.json").read_text(encoding="utf-8") == before


def test_the_settings_sign_in_keeps_under_the_admin_account(app, favorites, settings_key):
    """Signed out, the browser keeps as a device again: the settings sign-in
    outlived the sign-out, and the browser kept as the admin."""
    from lab_sign_in import open_settings
    admin = _make_admin()
    browser = app.test_client()
    with browser.session_transaction() as s:
        open_settings(s)
    assert _star(browser, "run_settings").status_code == 201
    kept = _stored(favorites)["run_settings"]
    assert kept["owner_id"] == admin and kept["device_id"] is None

    assert browser.post("/api/auth/logout").status_code == 200
    assert _me(browser)["user"] is None
    assert _mine(browser) == []
    assert _star(browser, "run_signed_out").status_code == 201
    kept = _stored(favorites)["run_signed_out"]
    assert kept["owner_id"] is None and kept["device_id"] == TABLET


def test_a_star_asked_while_its_course_is_deleted_is_kept_by_the_device(client, app, favorites, monkeypatch):
    """A place stars while its course is being deleted. The deletion takes
    the places' favourites before the star is written; the star is not kept
    under the account that went, and the device keeps it."""
    import threading
    import my_app.routes.favorites_routes as FR
    cid = _setup_course(client)
    _open(client, cid)
    code = _codes(client, cid)[0]
    device = app.test_client()
    assert _enter(device, code).status_code == 200

    deleted = []

    def deleted_meanwhile(run_id, base_path=None):
        # Once, while the star is out; the listing after it reads the run too.
        if deleted:
            return _Run()
        deleted.append(run_id)
        # The deletion is a request of its own, on a thread of its own as the
        # server runs it: on this thread it would share the star's `g`.
        answers = []
        worker = threading.Thread(target=lambda: answers.append(
            client.delete(f"/api/courses/{cid}", json={"confirm": True}).status_code))
        worker.start()
        worker.join()
        assert answers == [200]
        return _Run()
    monkeypatch.setattr(FR, "load_recorder", deleted_meanwhile)
    assert _star(device, "run_late").status_code == 201
    late = _stored(favorites)["run_late"]
    assert (late["owner_id"], late["owner_stamp"], late["device_id"]) == (None, None, TABLET)
    assert _mine(device) == ["run_late"]


def test_deleting_a_course_deletes_the_favorites_of_its_places(client, app, favorites):
    cid = _setup_course(client)
    _open(client, cid)
    code = _codes(client, cid)[0]
    device = app.test_client()
    assert _enter(device, code).status_code == 200
    assert _star(device, "run_place").status_code == 201
    assert _star(client, "run_leader").status_code == 201
    assert _star(app.test_client(), "run_device", "browser-3_2026-11-14").status_code == 201

    assert client.delete(f"/api/courses/{cid}", json={"confirm": True}).status_code == 200
    assert set(_stored(favorites)) == {"run_leader", "run_device"}


def test_deleting_an_account_deletes_its_favorites(client, app, favorites):
    _make_educator()
    _login(client, "edu@example.org")
    assert _star(client, "run_edu").status_code == 201
    _make_admin()
    admin = app.test_client()
    _login(admin, "admin")
    assert _star(admin, "run_admin").status_code == 201
    edu = SessionLocal().query(M.User).filter_by(email="edu@example.org").one().id
    assert admin.delete(f"/api/admin/users/{edu}", headers=_csrf(admin)).status_code == 200
    assert set(_stored(favorites)) == {"run_admin"}


def test_a_deletion_holds_the_favorites_from_its_commit_until_they_are_out(client, app, favorites, monkeypatch):
    """No star is written between the commit that deletes an account and the
    removal of its favourites: written there, it was kept under the account
    and taken out with it, and the device that sent it kept nothing."""
    import my_app.routes.courses_routes as CR
    import my_app.routes.admin_users_routes as AR
    import my_app.services.favorites_store as FS
    from sqlalchemy.orm import Session
    seen = []
    real_commit = Session.commit

    def commit(self):
        seen.append(("commit", FS._EDITING._is_owned()))
        return real_commit(self)

    def recorded(real):
        def drop(owners):
            seen.append(("drop", FS._EDITING._is_owned()))
            return real(owners)
        return drop

    monkeypatch.setattr(Session, "commit", commit)
    monkeypatch.setattr(CR, "drop_owned", recorded(CR.drop_owned))
    monkeypatch.setattr(AR, "drop_owned", recorded(AR.drop_owned))

    cid = _setup_course(client)
    _open(client, cid)
    seen.clear()
    assert client.delete(f"/api/courses/{cid}", json={"confirm": True}).status_code == 200
    assert seen[-2:] == [("commit", True), ("drop", True)]

    _make_admin()
    admin = app.test_client()
    _login(admin, "admin")
    edu = SessionLocal().query(M.User).filter_by(email="edu@example.org").one().id
    seen.clear()
    assert admin.delete(f"/api/admin/users/{edu}", headers=_csrf(admin)).status_code == 200
    assert seen[-2:] == [("commit", True), ("drop", True)]


def test_an_account_made_under_the_id_of_a_deleted_one_reaches_none_of_its_favorites(
        app, favorites, monkeypatch):
    """SQLite gives the id of a deleted account to the next account made.
    Where the favourites of the deleted one stayed in the store, the new one
    neither finds them nor removes them."""
    import my_app.routes.admin_users_routes as AU
    monkeypatch.setattr(AU, "drop_owned", lambda owners: -1)
    _make_admin()
    admin = app.test_client()
    _login(admin, "admin")
    old = _make_educator()
    edu = app.test_client()
    _login(edu, "edu@example.org")
    assert _star(edu, "run_edu").status_code == 201
    assert admin.delete(f"/api/admin/users/{old}", headers=_csrf(admin)).status_code == 200
    assert "run_edu" in _stored(favorites)

    assert _make_educator(email="new@example.org") == old
    fresh = app.test_client()
    assert _login(fresh, "new@example.org").status_code == 200
    assert _mine(fresh) == []
    assert fresh.delete(f"/api/favorites/run_edu?device_id={TABLET}").status_code == 403


def test_a_co_leader_row_from_before_grants_nothing_and_goes_at_start(client, monkeypatch):
    """lab/db.py `_drop_co_leaders`, run by `init_db`: the platform has had no
    co-leaders since 2026-11-21. A row that kept the role passes no course
    gate, and the start deletes it; the owner stays."""
    from sqlalchemy import text
    from my_app.lab import db as lab_db
    from my_app.lab.auth_service import is_course_educator
    cid = _setup_course(client)
    other = _make_educator(email="other@example.org")
    with engine.begin() as con:
        con.execute(text("INSERT INTO course_educators (course_id, user_id, role_in_course) "
                         "VALUES (:c, :u, 'co_leader')"), {"c": cid, "u": other})
    SessionLocal.remove()
    assert not is_course_educator(SessionLocal().get(M.User, other), cid)
    for step in ("_ensure_columns", "_mark_chosen_passwords", "_ensure_indexes",
                 "_drop_columns", "_ensure_course_levels", "_migrate_places"):
        monkeypatch.setattr(lab_db, step, lambda *a: None)
    lab_db.init_db()
    SessionLocal.remove()
    rows = SessionLocal().query(M.CourseEducator).filter(M.CourseEducator.course_id == cid).all()
    assert [(r.role_in_course, r.user_id == other) for r in rows] == [(M.CourseRole.owner, False)]
