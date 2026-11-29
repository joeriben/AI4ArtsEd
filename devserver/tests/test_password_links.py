"""
The life of a course leader's password (2026-11-20, my_app/lab/passwords.py,
routes/auth_routes.py, routes/admin_users_routes.py): the link with which the
account sets its own, the password the admin chose before that day, the
count of failed attempts, the change in "My area", and the moments a session
holds (lab/auth_service.py). The figures are those of NIST SP 800-63B-4.

What making an account answers, and a new link of the admin taking the
password, is tested in test_lab_courses.py; the rules of a new password in
test_password_policy.py.

Run: python3 -m pytest devserver/tests/test_password_links.py -q
"""
import datetime as _dt
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pytest
from flask import Flask, jsonify
from sqlalchemy import text
from werkzeug.security import generate_password_hash

from my_app.lab.db import Base, engine, SessionLocal
from my_app.lab import models as M
from my_app.lab import passwords
from my_app.lab.auth_service import hash_password
from my_app.lab.place_codes import iso_utc
from my_app.lab.terms import TERMS_VERSION
from my_app.routes.auth_routes import auth_bp
from my_app.routes.admin_users_routes import admin_users_bp
from my_app.utils.url_ids import install_row_id_converter
from lab_sign_in import open_settings

ADMIN_PASSWORD = "the admin password of the tests"
SETTINGS_PASSWORD = "a-settings-password-for-tests"  # conftest.py, `settings_key`
GOOD = "lantern orchard pebble"
SECOND = "harbour violet thimble"
THIRD = "copper meadow lantern"


@pytest.fixture(autouse=True)
def clean_schema():
    SessionLocal.remove()
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield
    SessionLocal.remove()


@pytest.fixture
def app():
    a = Flask(__name__)
    a.secret_key = "test-secret"
    install_row_id_converter(a)
    a.register_blueprint(auth_bp)
    a.register_blueprint(admin_users_bp)
    yield a
    SessionLocal.remove()


@pytest.fixture
def admin(app):
    """A client signed in as the admin."""
    _make_user(M.Role.admin, username="admin", password=ADMIN_PASSWORD)
    client = app.test_client()
    assert _login(client, "admin", ADMIN_PASSWORD).status_code == 200
    return client


@pytest.fixture
def settings_app(app, settings_key, monkeypatch):
    """The sign-in to the settings and one route behind it, with the settings
    password of `settings_key`."""
    import my_app.routes.settings_routes as settings_routes
    monkeypatch.setattr(settings_routes, "SETTINGS_PASSWORD_FILE", settings_key)
    app.add_url_rule("/settings-auth", "settings_auth", settings_routes.authenticate, methods=["POST"])
    app.add_url_rule("/settings-check", "settings_check",
                     settings_routes.require_settings_auth(lambda: jsonify(ok=True)))
    return app


def _make_user(role, email=None, username=None, password=None, must_change=False):
    db = SessionLocal()
    user = M.User(email=email, username=username, role=role, display_name="",
                  password_hash=hash_password(password) if password else "!",
                  is_active=True, password_must_change=must_change)
    db.add(user)
    db.commit()
    return user.id


def _login(client, identifier, password):
    return client.post("/api/auth/login", json={"identifier": identifier, "password": password,
                                                "accept_terms": TERMS_VERSION, "language": "en"})


def _signed_in(app, identifier, password):
    client = app.test_client()
    assert _login(client, identifier, password).status_code == 200
    return client


def _me(client):
    return client.get("/api/auth/me").get_json()


def _csrf(client):
    return {"X-CSRF-Token": client.get("/api/auth/csrf").get_json()["csrf_token"]}


def _create(admin, email):
    answer = admin.post("/api/admin/users", json={"email": email}, headers=_csrf(admin))
    assert answer.status_code == 201
    return answer.get_json()


def _state(client, token):
    return client.post("/api/auth/password-link", json={"token": token})


def _set(client, token, password):
    return client.post("/api/auth/password-link/set", json={"token": token, "password": password})


def _listed_state(admin, user_id):
    users = admin.get("/api/admin/users").get_json()["users"]
    return next(u for u in users if u["id"] == user_id)["password"]["state"]


def _now():
    return _dt.datetime.now(_dt.timezone.utc)


# ---------------------------------------------------------------------------
# The link of the admin
# ---------------------------------------------------------------------------
def test_an_open_link_names_its_account_and_the_length(app, admin):
    token = _create(admin, "lea@example.org")["link"]["token"]
    answer = _state(app.test_client(), token)
    assert answer.status_code == 200
    assert answer.headers["Cache-Control"] == "no-store"
    body = answer.get_json()
    assert body["state"] == "open" and body["purpose"] == "admin"
    assert body["account"]["identifier"] == "lea@example.org"
    assert body["minimum"] == 15
    left = _dt.datetime.fromisoformat(body["at"]) - _now()
    assert _dt.timedelta(days=6, hours=23, minutes=59) < left <= _dt.timedelta(days=7)


def test_a_link_sets_the_password_once(app, admin):
    made = _create(admin, "lea@example.org")
    token, uid = made["link"]["token"], made["user"]["id"]
    anon = app.test_client()
    done = _set(anon, token, GOOD)
    assert done.status_code == 200
    assert done.get_json() == {"identifier": "lea@example.org"}
    assert _state(anon, token).get_json()["state"] == "used"
    again = _set(anon, token, SECOND)
    assert again.status_code == 410 and again.get_json()["state"] == "used"
    assert _login(app.test_client(), "lea@example.org", SECOND).status_code == 401
    leader = _signed_in(app, "lea@example.org", GOOD)
    assert _me(leader)["password"]["changed_at"] is not None
    assert _me(leader)["password"]["minimum"] == 15
    assert _listed_state(admin, uid) == "accepted"


def test_a_refused_password_leaves_the_link_open(app, admin):
    token = _create(admin, "lea@example.org")["link"]["token"]
    anon = app.test_client()
    for password, reason in (("too short", "too_short"),
                             ("lea@example.org", "context"),
                             ("correcthorsebatterystaple", "blocklisted")):
        refused = _set(anon, token, password)
        assert refused.status_code == 422, password
        assert refused.get_json()["reason"] == reason
    assert _state(anon, token).get_json()["state"] == "open"
    assert _set(anon, token, GOOD).status_code == 200


def test_an_expired_link_sets_nothing(app, admin):
    made = _create(admin, "lea@example.org")
    token, uid = made["link"]["token"], made["user"]["id"]
    db = SessionLocal()
    db.query(M.PasswordLink).one().expires_at = _now() - _dt.timedelta(minutes=1)
    db.commit()
    anon = app.test_client()
    assert _state(anon, token).get_json()["state"] == "expired"
    refused = _set(anon, token, GOOD)
    assert refused.status_code == 410 and refused.get_json()["state"] == "expired"
    assert _listed_state(admin, uid) == "link_expired"


def test_a_new_link_replaces_the_open_one(app, admin):
    made = _create(admin, "lea@example.org")
    first, uid = made["link"]["token"], made["user"]["id"]
    second = admin.post(f"/api/admin/users/{uid}/password-link", headers=_csrf(admin)).get_json()["link"]["token"]
    anon = app.test_client()
    assert _state(anon, first).get_json()["state"] == "replaced"
    refused = _set(anon, first, GOOD)
    assert refused.status_code == 410 and refused.get_json()["state"] == "replaced"
    assert _set(anon, second, GOOD).status_code == 200


def _new_link(admin, uid):
    answer = admin.post(f"/api/admin/users/{uid}/password-link", headers=_csrf(admin))
    assert answer.status_code == 200
    return answer.get_json()["link"]


def _left(link):
    return _dt.datetime.fromisoformat(link["expires_at"]) - _now()


def test_an_invitation_lasts_seven_days_until_the_account_had_a_password(app, admin):
    """2026-11-21: the invitation of an account that never had a password is
    valid 7 days; once it had one, a new invitation is valid 24 hours (NIST
    SP 800-63B-4, 4.2.1.2), also after such a link expired unused."""
    made = _create(admin, "lea@example.org")
    uid = made["user"]["id"]
    assert made["link"]["first"] is True
    assert _dt.timedelta(days=6, hours=23) < _left(made["link"]) <= _dt.timedelta(days=7)
    again = _new_link(admin, uid)
    assert again["first"] is True
    assert _dt.timedelta(days=6, hours=23) < _left(again) <= _dt.timedelta(days=7)
    assert _set(app.test_client(), again["token"], GOOD).status_code == 200
    renewal = _new_link(admin, uid)
    assert renewal["first"] is False
    assert _dt.timedelta(hours=23, minutes=59) < _left(renewal) <= _dt.timedelta(hours=24)
    db = SessionLocal()
    passwords.find_link(db, renewal["token"]).expires_at = _now() - _dt.timedelta(minutes=1)
    db.commit()
    assert _listed_state(admin, uid) == "link_expired"
    later = _new_link(admin, uid)
    assert later["first"] is False and _left(later) <= _dt.timedelta(hours=24)


def test_a_chosen_or_locked_password_counts_as_a_password(admin):
    """A password the admin chose before 2026-11-20, and one taken after too
    many failed attempts: the account had a password, the invitation lasts
    24 hours."""
    chosen = _make_user(M.Role.educator, email="old@example.org", password="chosen by the admin",
                        must_change=True)
    link = _new_link(admin, chosen)
    assert link["first"] is False and _left(link) <= _dt.timedelta(hours=24)
    locked = _make_user(M.Role.educator, email="locked@example.org", password=GOOD)
    db = SessionLocal()
    passwords.take_password(db, db.get(M.User, locked), "password_disabled")
    db.commit()
    assert _listed_state(admin, locked) == "disabled"
    link = _new_link(admin, locked)
    assert link["first"] is False and _left(link) <= _dt.timedelta(hours=24)


def test_the_settings_password_binds_no_password_of_the_account(admin):
    made = _create(admin, "lea@example.org")
    uid = made["user"]["id"]
    db = SessionLocal()
    user = db.get(M.User, uid)
    passwords.record(db, user, "settings_password_set_by_command")
    passwords.record(db, user, "settings_password_disabled")
    db.commit()
    link = _new_link(admin, uid)
    assert link["first"] is True
    assert _dt.timedelta(days=6, hours=23) < _left(link) <= _dt.timedelta(days=7)


def test_the_list_names_an_accepted_invitation_until_the_password_changes(app, admin):
    made = _create(admin, "lea@example.org")
    uid = made["user"]["id"]
    assert _listed_state(admin, uid) == "link_open"
    assert _set(app.test_client(), made["link"]["token"], GOOD).status_code == 200
    assert _listed_state(admin, uid) == "accepted"
    leader = _signed_in(app, "lea@example.org", GOOD)
    assert leader.post("/api/auth/password", json={"current": GOOD, "new": SECOND},
                       headers=_csrf(leader)).status_code == 200
    assert _listed_state(admin, uid) == "set"


def test_deactivating_an_account_ends_its_link(app, admin):
    """Switched off and on again, the account needs a new link."""
    made = _create(admin, "lea@example.org")
    token, uid = made["link"]["token"], made["user"]["id"]
    url = f"/api/admin/users/{uid}"
    assert admin.patch(url, json={"is_active": False}, headers=_csrf(admin)).status_code == 200
    anon = app.test_client()
    assert _state(anon, token).get_json()["state"] == "replaced"
    assert admin.patch(url, json={"is_active": True}, headers=_csrf(admin)).status_code == 200
    refused = _set(anon, token, GOOD)
    assert refused.status_code == 410 and refused.get_json()["state"] == "replaced"


def test_a_link_of_a_course_leader_sets_no_admin_password(app, admin):
    made = _create(admin, "lea@example.org")
    token, uid = made["link"]["token"], made["user"]["id"]
    assert admin.patch(f"/api/admin/users/{uid}", json={"role": "admin"},
                       headers=_csrf(admin)).status_code == 200
    refused = _set(app.test_client(), token, GOOD)
    assert refused.status_code == 410 and refused.get_json()["state"] == "replaced"


def test_a_link_left_open_on_a_deactivated_account_sets_nothing(app, admin):
    """A link opened before 2026-11-20's closing of links, or by hand."""
    made = _create(admin, "lea@example.org")
    token, uid = made["link"]["token"], made["user"]["id"]
    db = SessionLocal()
    db.get(M.User, uid).is_active = False
    db.commit()
    anon = app.test_client()
    assert _state(anon, token).get_json() == {"state": "inactive", "at": None, "purpose": "admin"}
    refused = _set(anon, token, GOOD)
    assert refused.status_code == 410 and refused.get_json()["state"] == "inactive"


def test_changing_an_account_needs_the_token_of_the_session(admin):
    uid = _create(admin, "lea@example.org")["user"]["id"]
    url = f"/api/admin/users/{uid}"
    for answer in (admin.patch(url, json={"display_name": "Lea"}), admin.delete(url)):
        assert answer.status_code == 403 and answer.get_json()["error"] == "csrf_token_invalid"


def test_no_token_names_no_link(app, admin):
    _create(admin, "lea@example.org")
    anon = app.test_client()
    for body in ({}, {"token": None}, {"token": 42}, {"token": ""}, {"token": "x" * 129},
                 {"token": "not-a-token"}, ["not", "an", "object"]):
        assert anon.post("/api/auth/password-link", json=body).status_code == 404, body
    assert anon.post("/api/auth/password-link", data="nonsense").status_code == 404
    assert _set(anon, "not-a-token", GOOD).status_code == 404
    assert anon.post("/api/auth/password-link/set", json={"token": "not-a-token"}).status_code == 400


def test_without_the_list_no_password_is_set_and_the_link_stays_open(app, admin, tmp_path, monkeypatch):
    token = _create(admin, "lea@example.org")["link"]["token"]
    anon = app.test_client()
    monkeypatch.setenv("AI4ARTSED_PASSWORD_BLOCKLIST", str(tmp_path / "missing.txt"))
    refused = _set(anon, token, GOOD)
    assert refused.status_code == 503
    assert refused.get_json()["error"] == "password_blocklist_missing"
    monkeypatch.undo()
    assert os.environ["AI4ARTSED_PASSWORD_BLOCKLIST"].endswith("password_blocklist.txt")
    assert _state(anon, token).get_json()["state"] == "open"


def test_of_two_requests_with_one_link_one_sets_the_password(admin):
    token = _create(admin, "lea@example.org")["link"]["token"]
    db = SessionLocal()
    link = passwords.find_link(db, token)
    assert passwords.claim_link(db, link) is True
    db.commit()
    assert passwords.claim_link(db, link) is False


# ---------------------------------------------------------------------------
# A password the admin chose before 2026-11-20
# ---------------------------------------------------------------------------
def test_a_password_the_admin_chose_signs_in_only_to_a_link(app, admin):
    uid = _make_user(M.Role.educator, email="old@example.org", password="chosen by the admin",
                     must_change=True)
    assert _listed_state(admin, uid) == "chosen"
    device = app.test_client()
    assert _login(device, "old@example.org", "a wrong password").status_code == 401
    answer = _login(device, "old@example.org", "chosen by the admin")
    assert answer.status_code == 409
    assert answer.headers["Cache-Control"] == "no-store"
    assert answer.get_json()["error"] == "password_change_required"
    token = answer.get_json()["token"]
    assert _me(device)["user"] is None

    state = _state(device, token).get_json()
    assert state["state"] == "open" and state["purpose"] == "sign_in"
    assert _dt.datetime.fromisoformat(state["at"]) - _now() <= _dt.timedelta(minutes=10)

    assert _set(device, token, GOOD).status_code == 200
    assert _login(app.test_client(), "old@example.org", "chosen by the admin").status_code == 401
    assert _login(device, "old@example.org", GOOD).status_code == 200
    assert _me(device)["user"]["id"] == uid
    assert _listed_state(admin, uid) == "set"


def test_the_passwords_the_admin_chose_are_marked_once():
    """The column comes to an older file with the marks: a course leader with
    a password, and nobody else."""
    from my_app.lab.db import _mark_chosen_passwords
    leader = _make_user(M.Role.educator, email="a@example.org", password=GOOD)
    without = _make_user(M.Role.educator, email="b@example.org")
    admin = _make_user(M.Role.admin, username="admin", password=ADMIN_PASSWORD)
    demoted = _make_user(M.Role.participant, username="demoted", password=GOOD)
    SessionLocal.remove()
    with engine.begin() as con:
        con.execute(text("ALTER TABLE users DROP COLUMN password_must_change"))
    _mark_chosen_passwords()
    flags = {u.id: u.password_must_change for u in SessionLocal().query(M.User)}
    assert flags == {leader: True, without: False, admin: False, demoted: False}

    db = SessionLocal()
    db.get(M.User, leader).password_must_change = False
    db.commit()
    SessionLocal.remove()
    _mark_chosen_passwords()
    assert SessionLocal().get(M.User, leader).password_must_change is False


def test_the_column_comes_only_with_its_marks():
    """Where the marking fails, the column is not added either, and the next
    start adds both."""
    from my_app.lab.db import _mark_chosen_passwords
    leader = _make_user(M.Role.educator, email="a@example.org", password=GOOD)
    SessionLocal.remove()
    with engine.begin() as con:
        con.execute(text("ALTER TABLE users DROP COLUMN password_must_change"))
        con.execute(text("CREATE TRIGGER refuse BEFORE UPDATE ON users "
                         "BEGIN SELECT RAISE(ABORT, 'refused for the test'); END"))
    _mark_chosen_passwords()
    with engine.connect() as con:
        columns = {r[1] for r in con.execute(text("PRAGMA table_info(users)"))}
    assert "password_must_change" not in columns
    with engine.begin() as con:
        con.execute(text("DROP TRIGGER refuse"))
    _mark_chosen_passwords()
    assert SessionLocal().get(M.User, leader).password_must_change is True


# ---------------------------------------------------------------------------
# Failed attempts
# ---------------------------------------------------------------------------
def test_failed_attempts_in_a_row_take_the_password(app, admin, monkeypatch):
    monkeypatch.setattr(passwords, "MAX_FAILED_ATTEMPTS", 3)
    uid = _make_user(M.Role.educator, email="f@example.org", password=GOOD)
    for _ in range(2):
        assert _login(app.test_client(), "f@example.org", "a wrong password").status_code == 401
    # A right password sets the count back.
    leader = _signed_in(app, "f@example.org", GOOD)
    for _ in range(3):
        assert _login(app.test_client(), "f@example.org", "a wrong password").status_code == 401
    assert _login(app.test_client(), "f@example.org", GOOD).status_code == 401
    assert _me(leader)["user"] is None
    assert _listed_state(admin, uid) == "disabled"

    again = admin.post(f"/api/admin/users/{uid}/password-link", headers=_csrf(admin))
    assert again.get_json()["user"]["password"]["state"] == "link_open"
    assert _set(app.test_client(), again.get_json()["link"]["token"], SECOND).status_code == 200
    assert _login(app.test_client(), "f@example.org", SECOND).status_code == 200


def test_an_address_that_spent_its_attempts_waits(app):
    _make_user(M.Role.educator, email="g@example.org", password=GOOD)
    device = app.test_client()
    for _ in range(5):
        assert _login(device, "nobody@example.org", "a wrong password").status_code == 401
    for _ in range(5):
        assert _login(device, "g@example.org", "a wrong password").status_code == 401
    refused = _login(device, "g@example.org", GOOD)
    assert refused.status_code == 429
    assert refused.get_json()["error"] == "too_many_attempts"
    assert int(refused.headers["Retry-After"]) > 0


def test_from_the_tenth_failure_the_account_waits(app, monkeypatch):
    """The address budget aside, the account itself waits: from any number of
    addresses, the hundredth failure takes days."""
    from my_app.lab import login_attempts
    monkeypatch.setitem(login_attempts._SIZES, login_attempts.PASSWORD_LOGINS, (1000, 60.0))
    uid = _make_user(M.Role.educator, email="w@example.org", password=GOOD)
    for _ in range(passwords.WAITS_FROM):
        assert _login(app.test_client(), "w@example.org", "a wrong password").status_code == 401
    waiting = _login(app.test_client(), "w@example.org", GOOD)
    assert waiting.status_code == 429
    assert 0 < int(waiting.headers["Retry-After"]) <= passwords.FIRST_WAIT
    # Unchecked and uncounted.
    assert SessionLocal().get(M.User, uid).failed_password_attempts == passwords.WAITS_FROM
    db = SessionLocal()
    db.get(M.User, uid).failed_password_at = _now() - _dt.timedelta(seconds=passwords.FIRST_WAIT + 1)
    db.commit()
    assert _login(app.test_client(), "w@example.org", GOOD).status_code == 200
    SessionLocal.remove()
    assert SessionLocal().get(M.User, uid).failed_password_at is None


def test_the_waits_double_up_to_an_hour():
    now = _now()
    assert passwords.wait_after(passwords.WAITS_FROM - 1, now, now) == 0
    assert passwords.wait_after(passwords.WAITS_FROM, now, now) == 30
    assert passwords.wait_after(passwords.WAITS_FROM + 1, now, now) == 60
    assert passwords.wait_after(passwords.WAITS_FROM + 6, now, now) == 1920
    assert passwords.wait_after(passwords.WAITS_FROM + 7, now, now) == 3600
    assert passwords.wait_after(99, now, now) == 3600
    assert passwords.wait_after(passwords.WAITS_FROM, now - _dt.timedelta(seconds=20), now) == 10


def test_a_password_the_rules_refuse_by_now_signs_in_only_to_a_link(app):
    """A password from before 2026-11-20, shorter than 15 characters, or one
    the list holds by now."""
    for email, password in (("short@example.org", "twelve chars"),
                            ("listed@example.org", "correcthorsebatterystaple")):
        _make_user(M.Role.educator, email=email, password=password)
        answer = _login(app.test_client(), email, password)
        assert answer.status_code == 409, email
        assert answer.get_json()["error"] == "password_change_required"


def test_without_the_list_a_sign_in_leads_to_no_link(app, tmp_path, monkeypatch):
    """No new password could be set (503 at the link): the sign-in is
    admitted as before."""
    monkeypatch.setenv("AI4ARTSED_PASSWORD_BLOCKLIST", str(tmp_path / "missing.txt"))
    _make_user(M.Role.educator, email="old@example.org", password="chosen by the admin",
               must_change=True)
    _make_user(M.Role.educator, email="short@example.org", password="twelve chars")
    assert _login(app.test_client(), "old@example.org", "chosen by the admin").status_code == 200
    assert _login(app.test_client(), "short@example.org", "twelve chars").status_code == 200


def test_place_codes_in_the_field_of_the_course_leaders_cost_nothing(app):
    from my_app.lab.place_codes import has_code_form
    assert has_code_form("Q7M3K")
    _make_user(M.Role.educator, email="g@example.org", password=GOOD)
    device = app.test_client()
    for _ in range(20):
        assert _login(device, "Q7M3K", "anything").status_code == 401
    assert _login(device, "g@example.org", GOOD).status_code == 200


def test_an_older_hash_is_hashed_anew_at_the_sign_in(app):
    uid = _make_user(M.Role.educator, email="old-hash@example.org")
    db = SessionLocal()
    db.get(M.User, uid).password_hash = generate_password_hash(GOOD, method="pbkdf2:sha256:600000")
    db.commit()
    assert _login(app.test_client(), "old-hash@example.org", GOOD).status_code == 200
    SessionLocal.remove()
    stored = SessionLocal().get(M.User, uid).password_hash
    assert stored.startswith("pbkdf2:sha256:1000000$")
    assert _login(app.test_client(), "old-hash@example.org", GOOD).status_code == 200


def test_tokens_no_link_carries_cost_the_address_attempts(app, admin):
    token = _create(admin, "lea@example.org")["link"]["token"]
    guesser = app.test_client()
    for _ in range(10):
        assert _state(guesser, "a-guessed-token").status_code == 404
    assert _state(guesser, token).status_code == 429
    assert _set(guesser, token, GOOD).status_code == 429


def test_a_sign_in_makes_the_token_of_the_session(app):
    _make_user(M.Role.educator, email="t@example.org", password=GOOD)
    device = _signed_in(app, "t@example.org", GOOD)
    with device.session_transaction() as s:
        made = s["csrf_token"]
    assert len(made) >= 43
    assert _csrf(device)["X-CSRF-Token"] == made


# ---------------------------------------------------------------------------
# Changing one's own password
# ---------------------------------------------------------------------------
def test_a_course_leader_changes_their_own_password(app):
    uid = _make_user(M.Role.educator, email="h@example.org", password=GOOD)
    leader = _signed_in(app, "h@example.org", GOOD)
    elsewhere = _signed_in(app, "h@example.org", GOOD)
    url = "/api/auth/password"

    without = leader.post(url, json={"current": GOOD, "new": SECOND})
    assert without.status_code == 403 and without.get_json()["error"] == "csrf_token_invalid"
    header = _csrf(leader)
    wrong = leader.post(url, json={"current": "a wrong password", "new": SECOND}, headers=header)
    assert wrong.status_code == 403 and wrong.get_json()["error"] == "current_password_wrong"
    assert SessionLocal().get(M.User, uid).failed_password_attempts == 1
    short = leader.post(url, json={"current": GOOD, "new": "short"}, headers=header)
    assert short.status_code == 422 and short.get_json()["reason"] == "too_short"

    assert leader.post(url, json={"current": GOOD, "new": SECOND}, headers=header).status_code == 200
    SessionLocal.remove()
    assert SessionLocal().get(M.User, uid).failed_password_attempts == 0
    assert _me(leader)["user"]["id"] == uid
    assert _me(elsewhere)["user"] is None
    assert _login(app.test_client(), "h@example.org", GOOD).status_code == 401
    assert _login(app.test_client(), "h@example.org", SECOND).status_code == 200
    # The session that made the change keeps its token.
    assert leader.post(url, json={"current": SECOND, "new": THIRD}, headers=header).status_code == 200


def test_only_a_course_leader_changes_a_password_there(app, admin, settings_key):
    url = "/api/auth/password"
    refused = admin.post(url, json={"current": ADMIN_PASSWORD, "new": SECOND}, headers=_csrf(admin))
    assert refused.status_code == 403 and refused.get_json()["error"] == "Forbidden"

    settings = app.test_client()
    with settings.session_transaction() as s:
        open_settings(s)
    # The settings password alone is no sign-in (lab/sign_in_gate.py).
    refused = settings.post(url, json={"current": SETTINGS_PASSWORD, "new": SECOND},
                            headers=_csrf(settings))
    assert refused.status_code == 401

    assert app.test_client().post(url, json={"current": GOOD, "new": SECOND}).status_code == 403


def test_a_new_sign_in_gets_a_new_token(app, admin):
    first = _csrf(admin)
    assert _login(admin, "admin", ADMIN_PASSWORD).status_code == 200
    assert _csrf(admin) != first
    made = admin.post("/api/admin/users", json={"email": "t@example.org"}, headers=first)
    assert made.status_code == 403 and made.get_json()["error"] == "csrf_token_invalid"


# ---------------------------------------------------------------------------
# The moments a session holds
# ---------------------------------------------------------------------------
def test_a_session_ends_thirty_days_after_its_sign_in(app):
    _make_user(M.Role.educator, email="s@example.org", password=GOOD)
    leader = _signed_in(app, "s@example.org", GOOD)
    with leader.session_transaction() as s:
        s["auth_at"] = iso_utc(_now() - _dt.timedelta(days=29))
    assert _me(leader)["user"] is not None
    with leader.session_transaction() as s:
        s["auth_at"] = iso_utc(_now() - _dt.timedelta(days=30, minutes=1))
    assert _me(leader)["user"] is None

    later = _signed_in(app, "s@example.org", GOOD)
    with later.session_transaction() as s:
        s["auth_at"] = iso_utc(_now() + _dt.timedelta(days=1))
    assert _me(later)["user"] is None


def test_a_session_from_before_the_change_ends_once(app):
    _make_user(M.Role.educator, email="s@example.org", password=GOOD)
    leader = _signed_in(app, "s@example.org", GOOD)
    with leader.session_transaction() as s:
        del s["credential_stamp"]
        del s["auth_at"]
    assert _me(leader)["user"] is None
    assert _login(leader, "s@example.org", GOOD).status_code == 200
    assert _me(leader)["user"] is not None


# ---------------------------------------------------------------------------
# The settings password
# ---------------------------------------------------------------------------
def test_the_settings_password_counts_its_own_failures(settings_app, settings_key, monkeypatch):
    """An authenticator of its own: its failures leave the admin account's
    password alone, a right admin password sets none of them back, and a
    disabled settings password opens nothing until a new one is written."""
    monkeypatch.setattr(passwords, "MAX_FAILED_ATTEMPTS", 3)
    monkeypatch.setattr(passwords, "WAITS_FROM", 100)
    aid = _make_user(M.Role.admin, username="admin", password=ADMIN_PASSWORD)
    device = settings_app.test_client()
    open_before = settings_app.test_client()
    assert open_before.post("/settings-auth", json={"password": SETTINGS_PASSWORD}).status_code == 200
    for _ in range(2):
        assert device.post("/settings-auth", json={"password": "a wrong password"}).status_code == 403
    assert _login(settings_app.test_client(), "admin", ADMIN_PASSWORD).status_code == 200
    assert device.post("/settings-auth", json={"password": "a wrong password"}).status_code == 403
    refused = device.post("/settings-auth", json={"password": SETTINGS_PASSWORD})
    assert refused.status_code == 403
    assert refused.get_json()["error"] == "settings_password_disabled"
    assert open_before.get("/settings-check").status_code == 401
    assert _login(settings_app.test_client(), "admin", ADMIN_PASSWORD).status_code == 200
    assert SessionLocal().get(M.User, aid).failed_password_attempts == 0

    # The same password written again is the same stamp: still disabled.
    settings_key.write_text(settings_key.read_text())
    assert device.post("/settings-auth", json={"password": SETTINGS_PASSWORD}).status_code == 403
    # scripts/set_admin_account.py writes a new one.
    settings_key.write_text(generate_password_hash(SECOND, method="pbkdf2:sha256"))
    assert device.post("/settings-auth", json={"password": SECOND}).status_code == 200


def test_without_the_list_the_settings_password_is_admitted(settings_app, settings_key,
                                                           tmp_path, monkeypatch):
    _make_user(M.Role.admin, username="admin", password=ADMIN_PASSWORD)
    monkeypatch.setenv("AI4ARTSED_PASSWORD_BLOCKLIST", str(tmp_path / "missing.txt"))
    settings_key.write_text(generate_password_hash("twelve chars", method="pbkdf2:sha256"))
    assert settings_app.test_client().post("/settings-auth",
                                           json={"password": "twelve chars"}).status_code == 200


def test_a_settings_password_the_rules_refuse_opens_nothing(settings_app, settings_key):
    _make_user(M.Role.admin, username="admin", password=ADMIN_PASSWORD)
    device = settings_app.test_client()
    for short in ("twelve chars", "correcthorsebatterystaple"):
        settings_key.write_text(generate_password_hash(short, method="pbkdf2:sha256"))
        refused = device.post("/settings-auth", json={"password": short})
        assert refused.status_code == 403
        assert refused.get_json()["error"] == "settings_password_outdated"
    assert device.get("/settings-check").status_code == 401


def test_a_settings_session_ends_with_a_new_settings_password(settings_app, settings_key):
    _make_user(M.Role.admin, username="admin", password=ADMIN_PASSWORD)
    device = settings_app.test_client()
    assert device.post("/settings-auth", json={"password": SETTINGS_PASSWORD}).status_code == 200
    assert device.get("/settings-check").status_code == 200
    settings_key.write_text(generate_password_hash("another settings password", method="pbkdf2:sha256"))
    assert device.get("/settings-check").status_code == 401
    with device.session_transaction() as s:
        assert "settings_authenticated" not in s


def test_a_settings_session_ends_thirty_days_after_the_password(settings_app):
    _make_user(M.Role.admin, username="admin", password=ADMIN_PASSWORD)
    device = settings_app.test_client()
    assert device.post("/settings-auth", json={"password": SETTINGS_PASSWORD}).status_code == 200
    with device.session_transaction() as s:
        s["settings_auth_at"] = iso_utc(_now() - _dt.timedelta(days=30, minutes=1))
    assert device.get("/settings-check").status_code == 401
