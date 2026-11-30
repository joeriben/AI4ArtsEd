"""
The sign-in of the scripts that call the DevServer
(devserver/scripts/devserver_sign_in.py, 2026-11-15).

Against a real HTTP server on this machine, as the scripts call it: the
script signs in from the environment and reaches a route behind the gate,
also where the server marks its cookie Secure, as production does, and the
script calls http://localhost. A POST of the script carries the session's
token against cross-site requests (UCD-591 F2.1), which the server checks as
the platform does (lab/auth_service.py, `enforce_session_csrf`). An account that has not agreed to the
conditions is told to sign in in the browser; a missing sign-in is said
before anything is sent.

The Secure flag of the session cookie (#173): an installation in an
institution's LAN is opened at http://<server address>:17801, where a browser
stores no Secure cookie. Until 2026-11-28 the flag followed the port (17801),
and no sign-in held there. It follows the connection now: Secure where the
request came over HTTPS, natively or as X-Forwarded-Proto from the trusted
proxy (waitress' own proxy handling, with the settings server.py passes), or
where SESSION_COOKIE_SECURE fixes it.

Run: python3 -m pytest devserver/tests/test_devserver_sign_in.py -q
"""
import asyncio
import os
import sys
import tempfile
import threading
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

_TMP_DB = Path(tempfile.mkdtemp(prefix="devserver_sign_in_test_")) / "lab_test.db"
os.environ["AI4ARTSED_DB_PATH"] = str(_TMP_DB)

import pytest
from flask import Flask, jsonify
from werkzeug.serving import make_server

import devserver_sign_in as DS
from my_app.lab import models as M
from my_app.lab import sign_in_gate, terms
from my_app.lab.auth_service import enforce_session_csrf, hash_password
from my_app.lab.db import Base, SessionLocal, engine
from my_app.routes.auth_routes import auth_bp
from my_app.utils.transport_security import (
    cookie_secure_override,
    install_session_cookie_security,
)


@pytest.fixture(autouse=True)
def clean(monkeypatch):
    SessionLocal.remove()
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    for name in (DS.ENV_ID, DS.ENV_PASSWORD, DS.ENV_PLACE_CODE):
        monkeypatch.delenv(name, raising=False)
    DS._sessions.clear()
    yield
    DS._sessions.clear()
    SessionLocal.remove()


def _serve(secure_cookie):
    """`secure_cookie` True or False fixes the flag; "connection" lets the
    connection decide, as the platform does since #173."""
    app = Flask(__name__)
    app.secret_key = "test-secret"
    if secure_cookie == "connection":
        install_session_cookie_security(app, environ={})
    else:
        app.config["SESSION_COOKIE_SECURE"] = secure_cookie
    app.register_blueprint(auth_bp)

    @app.route("/api/closed", methods=["GET", "POST"])
    def closed():
        return jsonify(ok=True)

    sign_in_gate.install(app)
    app.before_request(enforce_session_csrf)
    server = make_server("127.0.0.1", 0, app, threaded=True)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server, f"http://localhost:{server.server_port}"


@pytest.fixture(params=[False, True, "connection"],
                ids=["dev-cookie", "secure-cookie", "connection-cookie"])
def server(request):
    srv, url = _serve(request.param)
    yield url
    srv.shutdown()


def _account(agreed=True):
    db = SessionLocal()
    user = M.User(username="runner", role=M.Role.educator, display_name="",
                  password_hash=hash_password("secret12-of-the-test-suite"), is_active=True)
    db.add(user)
    db.commit()
    if agreed:
        terms.record(db, user, "de")
    SessionLocal.remove()


def test_without_a_sign_in_nothing_is_sent(server):
    with pytest.raises(DS.SignInError, match=DS.ENV_ID):
        DS.devserver(server)


def test_the_script_reaches_a_closed_route(server, monkeypatch):
    _account()
    monkeypatch.setenv(DS.ENV_ID, "runner")
    monkeypatch.setenv(DS.ENV_PASSWORD, "secret12-of-the-test-suite")
    session = DS.devserver(server)
    assert session.get(f"{server}/api/closed").json() == {"ok": True}
    # Every later request goes through the same sign-in.
    assert DS.devserver(server) is session
    assert session.get(f"{server}/api/closed").status_code == 200
    # A changing request carries the session's token.
    assert session.post(f"{server}/api/closed", json={}).json() == {"ok": True}
    refused = session.post(f"{server}/api/closed", json={}, headers={DS.CSRF_HEADER: ""})
    assert (refused.status_code, refused.json()) == (403, {"error": "csrf_token_invalid"})


def test_an_account_without_the_agreement_is_sent_to_the_browser(server, monkeypatch):
    _account(agreed=False)
    monkeypatch.setenv(DS.ENV_ID, "runner")
    monkeypatch.setenv(DS.ENV_PASSWORD, "secret12-of-the-test-suite")
    with pytest.raises(DS.SignInError, match="browser"):
        DS.devserver(server)


def test_a_wrong_password_is_refused(server, monkeypatch):
    _account()
    monkeypatch.setenv(DS.ENV_ID, "runner")
    monkeypatch.setenv(DS.ENV_PASSWORD, "wrong")
    with pytest.raises(DS.SignInError, match="401"):
        DS.devserver(server)


def test_the_async_session_reaches_a_closed_route(server, monkeypatch):
    pytest.importorskip("aiohttp")
    _account()
    monkeypatch.setenv(DS.ENV_ID, "runner")
    monkeypatch.setenv(DS.ENV_PASSWORD, "secret12-of-the-test-suite")

    async def run():
        async with await DS.aiohttp_session(server) as session:
            async with session.get(f"{server}/api/closed") as resp:
                read = resp.status, await resp.json()
            async with session.post(f"{server}/api/closed", json={}) as resp:
                return read, (resp.status, await resp.json())

    assert asyncio.run(run()) == ((200, {"ok": True}), (200, {"ok": True}))


# ---------------------------------------------------------------------------
# The Secure flag of the session cookie (#173)
# ---------------------------------------------------------------------------

LAN_DEVICE = "192.168.178.20"


def _cookie_app(environ=None):
    """A session app behind waitress' proxy handling, configured as server.py
    configures it for the default TRUSTED_PROXY."""
    from waitress.proxy_headers import proxy_headers_middleware
    from config import TRUSTED_PROXY
    from server import proxy_settings

    app = Flask(__name__)
    app.secret_key = "test-secret"
    install_session_cookie_security(app, environ=environ or {})

    @app.route("/touch")
    def touch():
        from flask import session
        session["n"] = 1
        return jsonify(ok=True)

    settings = proxy_settings(TRUSTED_PROXY)
    app.wsgi_app = proxy_headers_middleware(app.wsgi_app, **settings)
    return app


def _set_cookie(app, peer, base="http://server:17801", **headers):
    with app.test_client() as client:
        r = client.get("/touch", base_url=base, headers=headers,
                       environ_base={"REMOTE_ADDR": peer})
    [cookie] = r.headers.getlist("Set-Cookie")
    return cookie


def test_the_default_trusted_proxy_is_this_machine():
    from config import TRUSTED_PROXY
    from server import proxy_settings
    assert TRUSTED_PROXY == os.environ.get("TRUSTED_PROXY", "127.0.0.1")
    assert proxy_settings("127.0.0.1") == {
        "trusted_proxy": "127.0.0.1", "trusted_proxy_count": 1,
        "trusted_proxy_headers": {"x-forwarded-proto"}}
    assert proxy_settings("") == {}


def test_a_device_in_the_lan_over_http_gets_a_cookie_it_keeps():
    cookie = _set_cookie(_cookie_app(), LAN_DEVICE)
    assert "Secure" not in cookie
    assert "HttpOnly" in cookie


def test_https_at_the_proxy_on_this_machine_makes_the_cookie_secure():
    cookie = _set_cookie(_cookie_app(), "127.0.0.1", X_Forwarded_Proto="https")
    assert "Secure" in cookie


def test_a_device_cannot_claim_https_for_itself():
    # Waitress clears X-Forwarded-Proto from every peer but the trusted proxy.
    cookie = _set_cookie(_cookie_app(), LAN_DEVICE, X_Forwarded_Proto="https")
    assert "Secure" not in cookie


def test_a_tls_connection_makes_the_cookie_secure():
    cookie = _set_cookie(_cookie_app(), LAN_DEVICE, base="https://server:17801")
    assert "Secure" in cookie


def test_the_port_decides_nothing(monkeypatch):
    monkeypatch.setenv("PORT", "17801")
    assert "Secure" not in _set_cookie(_cookie_app(), LAN_DEVICE)


@pytest.mark.parametrize("value,expected", [
    ("true", True), ("TRUE", True), ("1", True), ("false", False), ("0", False),
    ("", None), (None, None),
])
def test_the_override_reads_true_false_or_nothing(value, expected):
    environ = {} if value is None else {"SESSION_COOKIE_SECURE": value}
    assert cookie_secure_override(environ) is expected


def test_a_misspelt_override_stops_the_start():
    with pytest.raises(ValueError, match="SESSION_COOKIE_SECURE"):
        cookie_secure_override({"SESSION_COOKIE_SECURE": "ture"})


def test_the_override_fixes_the_flag_either_way():
    on = _cookie_app({"SESSION_COOKIE_SECURE": "true"})
    assert "Secure" in _set_cookie(on, LAN_DEVICE)
    off = _cookie_app({"SESSION_COOKIE_SECURE": "false"})
    assert "Secure" not in _set_cookie(off, "127.0.0.1", X_Forwarded_Proto="https")
