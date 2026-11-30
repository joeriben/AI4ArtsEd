"""
A test client signed in as the admin, for the tests that build the whole app
(`create_app`). Every route of the app but the start page and the sign-in
needs a sign-in since 2026-11-15 (my_app/lab/sign_in_gate.py), and the machine
the server runs on is no admin any more (routes/settings_routes.py,
`_settings_admitted`).

The session is the one the sign-in page leaves (routes/auth_routes.py,
`login`): the account, its stamp, its role, the moments of its sign-in and of
its password (lab/auth_service.py, `stamp_sign_in`) and the version of the
conditions of use it agreed to. What the sign-in itself checks is tested in
test_sign_in_gate.py.

`open_settings` writes into a session what the settings password leaves
there; the test takes the `settings_key` fixture (conftest.py), without which
no settings password is set and the session holds nothing.

Every POST, PUT, PATCH and DELETE of a signed-in session carries the session's
token against cross-site requests since UCD-591 F2.1 (2026-11-30,
lab/auth_service.py, `enforce_session_csrf`). The three helpers write
TEST_CSRF_TOKEN into the session; `sign_in_admin` makes its client send it
with every request (`carry_csrf`), and a test that signs in with `sign_in_as`
or `open_settings` alone calls `carry_csrf` for its client. A request that is
to go without the token overrides the header (`headers={CSRF_HEADER: ""}`).
"""
import datetime as _dt

from my_app.lab import models as M
from my_app.lab.auth_service import (
    CSRF_HEADER, CSRF_KEY, account_stamp, credential_stamp, settings_stamp,
)
from my_app.lab.place_codes import iso_utc
from my_app.lab.db import SessionLocal
from my_app.lab.terms import SESSION_KEY, TERMS_VERSION

TEST_CSRF_TOKEN = "csrf-token-of-the-test-suite"


def carry_csrf(client):
    """Make `client` send TEST_CSRF_TOKEN in CSRF_HEADER with every request.
    Returns the client."""
    client.environ_base["HTTP_" + CSRF_HEADER.upper().replace("-", "_")] = TEST_CSRF_TOKEN
    return client


def sign_in_admin(client):
    """Sign `client` in as an active admin of the lab database, made where it
    holds none. Returns the client."""
    db = SessionLocal()
    admin = (
        db.query(M.User)
        .filter(M.User.role == M.Role.admin, M.User.is_active.is_(True))
        .order_by(M.User.id)
        .first()
    )
    if admin is None:
        admin = M.User(username="test-admin", role=M.Role.admin, password_hash="!", is_active=True)
        db.add(admin)
        db.commit()
    with client.session_transaction() as s:
        s["user_id"] = admin.id
        s["user_stamp"] = account_stamp(admin)
        s["role"] = admin.role.value
        s["credential_stamp"] = credential_stamp(admin)
        s["auth_at"] = iso_utc(_dt.datetime.now(_dt.timezone.utc))
        s[SESSION_KEY] = TERMS_VERSION
        s[CSRF_KEY] = TEST_CSRF_TOKEN
    return carry_csrf(client)


def sign_in_as(s, user_id: int) -> None:
    """Write into the session `s` (from `client.session_transaction()`) what
    the sign-in page leaves there for the account `user_id`."""
    user = SessionLocal().get(M.User, user_id)
    s["user_id"] = user.id
    s["user_stamp"] = account_stamp(user)
    s["role"] = user.role.value
    s["credential_stamp"] = credential_stamp(user)
    s["auth_at"] = iso_utc(_dt.datetime.now(_dt.timezone.utc))
    s[SESSION_KEY] = TERMS_VERSION
    s[CSRF_KEY] = TEST_CSRF_TOKEN


def open_settings(s) -> None:
    """Mark the session `s` (from `client.session_transaction()`) as opened
    with the settings password of the `settings_key` fixture."""
    s["settings_authenticated"] = True
    s["settings_stamp"] = settings_stamp()
    s["settings_auth_at"] = iso_utc(_dt.datetime.now(_dt.timezone.utc))
    s[CSRF_KEY] = TEST_CSRF_TOKEN
