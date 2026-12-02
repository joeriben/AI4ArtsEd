"""
Security hardening step 3 (UCD-591, Paket B, 2026-11-30).

F1.5  Secret files are written atomically and readable by their owner alone
      (routes/settings_routes.py, `_write_secret_file`): the provider keys of
      the settings save and the AWS environment script. The AWS values are
      checked and quoted for the shell that sources the script.
F1.6  No request body beyond MAX_CONTENT_LENGTH, no picture beyond
      MAX_IMAGE_UPLOAD_BYTES (config.py), both answered 413.
F1.7  Every LLM call stops waiting after LLM_READ_TIMEOUT_S of silence, and
      one participant seat holds LLM_MAX_CONCURRENT_PER_SEAT cloud answers at
      most (services/openai_style_stream.py, `_seat_slots`).
F2.1  Every POST, PUT, PATCH and DELETE of a signed-in session carries the
      session's token against cross-site requests (lab/auth_service.py,
      `enforce_session_csrf`).
F2.3  The login budgets count the client behind the trusted proxy, by
      CF-Connecting-IP or the last X-Forwarded-For entry
      (lab/login_attempts.py, `client_address`).
F2.5  In production, what /api/ and /exports/ answer outside CACHE_STRATEGY
      is kept by nobody (`private, no-store`, my_app/__init__.py).

Run: python3 -m pytest devserver/tests/test_security_step3_paket_b.py -q
"""
import io
import json
import os
import stat
import subprocess
import sys
import threading
from pathlib import Path
from types import SimpleNamespace

import pytest

DEVSERVER = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(DEVSERVER))

import config  # noqa: E402
from lab_sign_in import TEST_CSRF_TOKEN, carry_csrf, open_settings, sign_in_admin  # noqa: E402
from my_app.lab.auth_service import CSRF_HEADER  # noqa: E402
from my_app.routes import settings_routes as sr  # noqa: E402

MB = 1024 * 1024


def _mode(path: Path) -> int:
    return stat.S_IMODE(path.stat().st_mode)


@pytest.fixture(scope="module")
def app():
    from my_app import create_app
    app = create_app()
    app.config.update(TESTING=True)
    return app


@pytest.fixture
def admin(app):
    return sign_in_admin(app.test_client())


# ---------------------------------------------------------------------------
# F1.5: secret files
# ---------------------------------------------------------------------------

def test_a_secret_file_is_written_whole_and_for_its_owner_alone(tmp_path):
    key = tmp_path / "provider.key"
    key.write_text("old")
    key.chmod(0o644)
    sr._write_secret_file(key, "sk-new")
    assert key.read_text() == "sk-new"
    assert _mode(key) == 0o600
    assert [p.name for p in tmp_path.iterdir()] == ["provider.key"]


def test_a_new_secret_file_is_never_readable_by_others(tmp_path):
    key = tmp_path / "fresh.key"
    sr._write_secret_file(key, "sk-fresh")
    assert _mode(key) == 0o600


def test_a_failed_write_leaves_neither_a_file_nor_a_temporary_one(tmp_path, monkeypatch):
    key = tmp_path / "broken.key"

    def refuse(*_args):
        raise OSError("disk full")

    monkeypatch.setattr(sr.os, "replace", refuse)
    with pytest.raises(OSError):
        sr._write_secret_file(key, "sk")
    assert list(tmp_path.iterdir()) == []


def test_the_key_files_of_this_installation_are_its_owners_alone():
    """Every key file beside the server is mode 0600 (chmod of 2026-11-30); a
    checkout without key files has nothing to check."""
    for key in DEVSERVER.glob("*.key"):
        assert _mode(key) & 0o077 == 0, f"{key.name} is readable by others"


def _settings_app(monkeypatch, tmp_path):
    """The settings blueprint on its own, its files in `tmp_path`
    (as test_settings_save_keeps_the_file.py builds it)."""
    from flask import Flask
    monkeypatch.setattr(sr, "_read_last_user_setting", lambda: {})
    monkeypatch.setattr(sr, "_write_last_user_setting", lambda record: None)
    monkeypatch.setattr(sr, "SETTINGS_FILE", tmp_path / "user_settings.json")
    monkeypatch.setattr(sr, "key_file_path", lambda name: tmp_path / f"{name}.key")
    monkeypatch.setattr(sr, "AWS_ENV_SCRIPT", tmp_path / "setup_aws_env.sh")
    app = Flask(__name__)
    app.secret_key = "test"
    app.register_blueprint(sr.settings_bp)
    client = app.test_client()
    with client.session_transaction() as s:
        open_settings(s)
    return carry_csrf(client)


def test_the_settings_save_writes_a_key_for_its_owner_alone(tmp_path, monkeypatch, settings_key):
    name, var = next((n, (sr.provider_entry(n) or {}).get("env_var"))
                     for n in sr.provider_names()
                     if (sr.provider_entry(n) or {}).get("env_var"))
    client = _settings_app(monkeypatch, tmp_path)
    response = client.post("/api/settings/", json={"UI_MODE": "youth", var: " sk-test-key "})
    assert response.status_code == 200, response.get_json()
    key = tmp_path / f"{name}.key"
    assert key.read_text() == "sk-test-key"
    assert _mode(key) == 0o600
    assert var not in json.loads((tmp_path / "user_settings.json").read_text())


def _aws_csv(access_key: str, secret: str) -> dict:
    body = "Access key ID,Secret access key\n" + f'{access_key},"{secret}"\n'
    return {"csv": (io.BytesIO(body.encode("utf-8")), "credentials.csv")}


def test_the_aws_script_is_quoted_and_for_its_owner_alone(tmp_path, monkeypatch, settings_key):
    client = _settings_app(monkeypatch, tmp_path)
    marker = tmp_path / "ran"
    secret = f"ab/c+d'$(touch {marker})`touch {marker}`;touch {marker}"
    response = client.post("/api/settings/aws-credentials",
                           data=_aws_csv("AAAA0000000000000001", secret),
                           content_type="multipart/form-data")
    assert response.status_code == 200, response.get_json()
    script = tmp_path / "setup_aws_env.sh"
    assert _mode(script) == 0o600
    assert not os.access(script, os.X_OK)
    sourced = subprocess.run(
        ["bash", "-c", f'source "{script}" >/dev/null && printf "%s\\n%s\\n%s" '
                       '"$AWS_ACCESS_KEY_ID" "$AWS_SECRET_ACCESS_KEY" "$AWS_DEFAULT_REGION"'],
        capture_output=True, text=True, check=True)
    assert sourced.stdout.split("\n") == ["AAAA0000000000000001", secret, "eu-central-1"]
    assert not marker.exists()


@pytest.mark.parametrize("access_key", ["AKIA; rm -rf ~", "akiaabcdefghijklmnop", "AKIA123", "A" * 129])
def test_an_access_key_id_of_another_shape_is_refused(tmp_path, monkeypatch, settings_key, access_key):
    client = _settings_app(monkeypatch, tmp_path)
    response = client.post("/api/settings/aws-credentials",
                           data=_aws_csv(access_key, "secret"),
                           content_type="multipart/form-data")
    assert response.status_code == 400
    assert not (tmp_path / "setup_aws_env.sh").exists()


def test_a_secret_with_a_control_character_is_refused(tmp_path, monkeypatch, settings_key):
    client = _settings_app(monkeypatch, tmp_path)
    response = client.post("/api/settings/aws-credentials",
                           data=_aws_csv("AAAA0000000000000001", "abc\nexport EVIL=1"),
                           content_type="multipart/form-data")
    assert response.status_code == 400
    assert not (tmp_path / "setup_aws_env.sh").exists()


@pytest.mark.parametrize("region", ["eu-central-1;id", "EU-CENTRAL-1", "eu\ncentral", "x"])
def test_a_region_of_another_shape_is_refused(tmp_path, monkeypatch, settings_key, region):
    client = _settings_app(monkeypatch, tmp_path)
    monkeypatch.setattr(sr, "AWS_DEFAULT_REGION", region)
    response = client.post("/api/settings/aws-credentials",
                           data=_aws_csv("AAAA0000000000000001", "secret"),
                           content_type="multipart/form-data")
    assert response.status_code == 400
    assert not (tmp_path / "setup_aws_env.sh").exists()


# ---------------------------------------------------------------------------
# F1.6: the size of a request
# ---------------------------------------------------------------------------

def test_the_limits_are_those_of_the_finding():
    if "MAX_CONTENT_LENGTH" not in os.environ:
        assert config.MAX_CONTENT_LENGTH == 512 * MB
    if "MAX_IMAGE_UPLOAD_BYTES" not in os.environ:
        assert config.MAX_IMAGE_UPLOAD_BYTES == 32 * MB


def test_the_app_carries_the_limit(app):
    assert app.config["MAX_CONTENT_LENGTH"] == config.MAX_CONTENT_LENGTH


def test_a_body_beyond_the_limit_is_refused_with_413(app, admin, monkeypatch):
    monkeypatch.setitem(app.config, "MAX_CONTENT_LENGTH", 1024)
    response = admin.post("/api/media/upload/image",
                          data={"file": (io.BytesIO(b"\x89PNG" + b"0" * 4096), "big.png")},
                          content_type="multipart/form-data")
    assert response.status_code == 413
    assert response.get_json() == {"error": "payload_too_large", "max_bytes": 1024}


def test_a_picture_beyond_its_limit_is_refused_with_413(app, admin, monkeypatch):
    from my_app.routes import media_routes
    monkeypatch.setattr(media_routes, "MAX_IMAGE_UPLOAD_BYTES", 1024)
    response = admin.post("/api/media/upload/image",
                          data={"file": (io.BytesIO(b"\x89PNG" + b"0" * 2048), "big.png")},
                          content_type="multipart/form-data")
    assert response.status_code == 413
    body = response.get_json()
    assert body["success"] is False
    assert "exceeds maximum upload size" in body["error"]


# ---------------------------------------------------------------------------
# F1.7: the time and the number of LLM calls
# ---------------------------------------------------------------------------

def test_an_llm_call_stops_waiting_after_the_read_ceiling():
    assert config.LLM_TIMEOUT == (10, config.LLM_READ_TIMEOUT_S)
    if "LLM_READ_TIMEOUT_S" not in os.environ:
        assert config.LLM_READ_TIMEOUT_S == 600
    if "LLM_MAX_CONCURRENT_PER_SEAT" not in os.environ:
        assert config.LLM_MAX_CONCURRENT_PER_SEAT == 5


@pytest.fixture
def seats(monkeypatch):
    """The stream gate with fresh slots, a read that yields at once, and the
    scope of the request set by the test."""
    from my_app.services import openai_style_stream as oss
    from my_app.services import run_scope
    monkeypatch.setattr(oss, "_cloud_stream_slots", threading.Semaphore(config.LLM_MAX_CONCURRENT))
    monkeypatch.setattr(oss, "_seat_slots", {})
    monkeypatch.setattr(oss, "LLM_SEAT_WAIT_S", 0.05)
    monkeypatch.setattr(oss, "_read_sse", lambda *a, **k: iter([("token", "x")]))
    scope = {}
    monkeypatch.setattr(run_scope, "current_owner_scope", lambda: dict(scope) or None)

    def stream(**who):
        scope.clear()
        scope.update(who)
        gen = oss._stream_sse("openrouter", "http://provider.invalid", {}, {}, None, "m", "stage2")
        assert next(gen) == ("token", "x")
        return gen

    return SimpleNamespace(oss=oss, stream=stream, scope=scope)


def test_one_seat_holds_its_slots_and_another_seat_still_gets_one(seats):
    cap = config.LLM_MAX_CONCURRENT_PER_SEAT
    held = [seats.stream(role="participant", place_id=1, user_id=11) for _ in range(cap)]
    with pytest.raises(seats.oss.SeatBusy):
        seats.stream(role="participant", place_id=1, user_id=11)
    other = seats.stream(role="participant", place_id=2, user_id=12)
    other.close()
    held.pop().close()
    seats.stream(role="participant", place_id=1, user_id=11).close()
    for gen in held:
        gen.close()


def test_a_course_leader_and_the_platform_take_no_seat(seats):
    cap = config.LLM_MAX_CONCURRENT_PER_SEAT
    held = [seats.stream(role="educator", user_id=5) for _ in range(cap + 1)]
    held += [seats.stream() for _ in range(2)]
    assert seats.oss._seat_slots == {}
    for gen in held:
        gen.close()


# ---------------------------------------------------------------------------
# F2.1: the session's token on every changing request
# ---------------------------------------------------------------------------

CHANGING_REQUESTS = [
    ("/api/settings/", {"json": {}}),
    ("/api/settings/aws-credentials", {"data": {}, "content_type": "multipart/form-data"}),
    ("/api/courses", {"json": {}}),
    ("/api/knowledge/upload", {"data": {}, "content_type": "multipart/form-data"}),
    ("/api/loras/register", {"json": {}}),
    ("/api/interception-prompts", {"json": {}}),
    ("/api/favorites", {"json": {}}),
]


@pytest.mark.parametrize("path,kwargs", CHANGING_REQUESTS, ids=[p for p, _ in CHANGING_REQUESTS])
def test_a_changing_request_without_the_token_is_refused(admin, path, kwargs):
    response = admin.post(path, headers={CSRF_HEADER: ""}, **kwargs)
    assert response.status_code == 403
    assert response.get_json() == {"error": "csrf_token_invalid"}


@pytest.mark.parametrize("path,kwargs", CHANGING_REQUESTS, ids=[p for p, _ in CHANGING_REQUESTS])
def test_a_changing_request_with_a_wrong_token_is_refused(admin, path, kwargs):
    response = admin.post(path, headers={CSRF_HEADER: TEST_CSRF_TOKEN + "x"}, **kwargs)
    assert response.status_code == 403
    assert response.get_json() == {"error": "csrf_token_invalid"}


@pytest.mark.parametrize("path,kwargs", CHANGING_REQUESTS, ids=[p for p, _ in CHANGING_REQUESTS])
def test_a_changing_request_with_the_token_reaches_its_route(admin, path, kwargs):
    response = admin.post(path, **kwargs)
    assert (response.get_json(silent=True) or {}).get("error") != "csrf_token_invalid"
    assert response.status_code not in (401, 403, 500), response.get_json(silent=True)


def test_every_changing_method_is_checked_and_reading_is_not(admin):
    for method in ("put", "patch", "delete"):
        response = getattr(admin, method)("/api/favorites/run_x", headers={CSRF_HEADER: ""})
        if response.status_code != 405:
            assert response.get_json() == {"error": "csrf_token_invalid"}, method
    assert admin.get("/api/favorites", headers={CSRF_HEADER: ""}).status_code != 403


def test_a_session_without_a_token_is_refused(app):
    """A session signed in before the token existed holds none, and nothing
    matches it until the page asks /api/auth/csrf."""
    client = sign_in_admin(app.test_client())
    with client.session_transaction() as s:
        s.pop("csrf_token", None)
    response = client.post("/api/favorites", json={})
    assert response.get_json() == {"error": "csrf_token_invalid"}
    token = client.get("/api/auth/csrf").get_json()["csrf_token"]
    response = client.post("/api/favorites", json={}, headers={CSRF_HEADER: token})
    assert (response.get_json(silent=True) or {}).get("error") != "csrf_token_invalid"


def test_the_public_requests_need_no_token(app):
    client = app.test_client()
    response = client.post("/api/auth/login", json={"identifier": "", "password": ""})
    assert response.status_code == 400
    signed_in = sign_in_admin(app.test_client())
    response = signed_in.post("/api/auth/logout", headers={CSRF_HEADER: ""})
    assert response.status_code == 200


def test_a_request_without_a_sign_in_meets_the_gate_first(app):
    response = app.test_client().post("/api/favorites", json={})
    assert response.status_code == 401
    assert response.get_json() == {"error": "sign_in_required"}


def test_the_place_login_gives_the_session_a_token(monkeypatch):
    """UCD-615 Stage 1: a place has no account (KONZEPT_KURSVERWALTUNG
    2026-08-17: „Der Platz ist eine Nummer und ein Code"), so `login_place`
    takes the place and its course, and the session holds the place and no
    `user_id`. The token is there from the start, as before."""
    from flask import Flask, session
    from my_app.lab import auth_service, place_codes
    monkeypatch.setattr(place_codes, "code_stamp", lambda place: "code")
    monkeypatch.setattr(place_codes, "course_stamp", lambda course: "course")
    app = Flask(__name__)
    app.secret_key = "test"
    place = SimpleNamespace(id=3, place_number=1, course_id=4)
    course = SimpleNamespace(id=4)
    with app.test_request_context("/"):
        auth_service.login_place(place, course)
        assert isinstance(session.get(auth_service.CSRF_KEY), str)
        assert len(session[auth_service.CSRF_KEY]) >= 32
        assert session["place_id"] == 3 and session["course_id"] == 4
        assert "user_id" not in session


# ---------------------------------------------------------------------------
# F2.3: the address a login budget is kept for
# ---------------------------------------------------------------------------

def _request(peer, **headers):
    return SimpleNamespace(remote_addr=peer, headers=headers)


@pytest.fixture
def trusted_loopback(monkeypatch):
    monkeypatch.setattr(config, "TRUSTED_PROXY", "127.0.0.1")


def test_the_client_behind_the_proxy_is_counted(trusted_loopback):
    from my_app.lab.login_attempts import client_address
    assert client_address(_request("127.0.0.1", **{"CF-Connecting-IP": "203.0.113.5"})) == "203.0.113.5"
    assert client_address(_request("127.0.0.1", **{"X-Forwarded-For": "203.0.113.6"})) == "203.0.113.6"
    assert client_address(_request("::1", **{"X-Forwarded-For": "203.0.113.7"})) == "203.0.113.7"


def test_cloudflare_comes_before_x_forwarded_for(trusted_loopback):
    from my_app.lab.login_attempts import client_address
    req = _request("127.0.0.1", **{"CF-Connecting-IP": "203.0.113.5",
                                   "X-Forwarded-For": "198.51.100.1"})
    assert client_address(req) == "203.0.113.5"


def test_only_the_last_forwarded_entry_counts(trusted_loopback):
    """Every entry before the proxy's own is the client's to write."""
    from my_app.lab.login_attempts import client_address
    req = _request("127.0.0.1", **{"X-Forwarded-For": "198.51.100.99, junk, 203.0.113.8"})
    assert client_address(req) == "203.0.113.8"
    req = _request("127.0.0.1", **{"X-Forwarded-For": "198.51.100.99, 203.0.113.8, junk"})
    assert client_address(req) == "203.0.113.8"


def test_the_headers_of_another_peer_are_ignored(trusted_loopback):
    from my_app.lab.login_attempts import client_address
    req = _request("192.0.2.9", **{"CF-Connecting-IP": "203.0.113.5",
                                   "X-Forwarded-For": "203.0.113.6"})
    assert client_address(req) == "192.0.2.9"


def test_an_empty_trusted_proxy_trusts_nobody(monkeypatch):
    from my_app.lab.login_attempts import client_address
    monkeypatch.setattr(config, "TRUSTED_PROXY", "")
    assert client_address(_request("127.0.0.1", **{"X-Forwarded-For": "203.0.113.6"})) == "127.0.0.1"


def test_a_named_proxy_is_trusted_and_loopback_then_is_not(monkeypatch):
    from my_app.lab.login_attempts import client_address
    monkeypatch.setattr(config, "TRUSTED_PROXY", "10.0.0.2")
    assert client_address(_request("10.0.0.2", **{"X-Forwarded-For": "203.0.113.6"})) == "203.0.113.6"
    assert client_address(_request("127.0.0.1", **{"X-Forwarded-For": "203.0.113.6"})) == "127.0.0.1"


def test_ten_wrong_passwords_of_one_client_do_not_lock_another(app, trusted_loopback):
    from my_app.lab.login_attempts import PASSWORD_CAPACITY
    client = app.test_client()
    body = {"identifier": "nobody-of-the-step3-suite@example.org",
            "password": "a-wrong-password-of-the-suite"}

    def login(address, before="198.51.100.77"):
        return client.post("/api/auth/login", json=body,
                           headers={"X-Forwarded-For": f"{before}, {address}"})

    for i in range(PASSWORD_CAPACITY):
        # The client writes what it likes before the proxy's own entry.
        assert login("203.0.113.101", before=f"198.51.100.{i}").status_code == 401
    refused = login("203.0.113.101")
    assert refused.status_code == 429
    assert refused.get_json()["error"] == "too_many_attempts"
    assert login("203.0.113.102").status_code == 401


# ---------------------------------------------------------------------------
# F2.5: what production lets a cache keep
# ---------------------------------------------------------------------------

@pytest.fixture
def production(monkeypatch):
    import my_app
    monkeypatch.setattr(my_app, "DISABLE_API_CACHE", False)


@pytest.fixture
def picture(tmp_path):
    from PIL import Image
    png = tmp_path / "picture.png"
    Image.new("RGB", (8, 8), (10, 120, 200)).save(png)
    jpg = tmp_path / "thumb.jpg"
    Image.new("RGB", (4, 4), (10, 120, 200)).save(jpg)
    return png, jpg


def test_a_picture_of_a_run_is_kept_by_nobody(app, admin, production, picture, monkeypatch):
    from my_app.routes import media_routes
    png, _ = picture
    monkeypatch.setattr(media_routes, "_resolve_image",
                        lambda run_id, index, level: ((str(png), "png", 0), None))
    response = admin.get("/api/media/image/run_step3")
    assert response.status_code == 200
    assert response.headers["Cache-Control"] == "private, no-store"


def test_a_miniature_keeps_its_own_header(app, admin, production, picture, monkeypatch):
    from my_app.routes import media_routes
    png, jpg = picture
    monkeypatch.setattr(media_routes, "_resolve_image",
                        lambda run_id, index, level: ((str(png), "png", 0), None))
    monkeypatch.setattr(media_routes, "cached_thumbnail", lambda *a, **k: jpg)
    response = admin.get("/api/media/image/run_step3/0/thumb")
    assert response.status_code == 200
    assert response.headers["Cache-Control"] == "private, max-age=31536000, immutable"


def test_the_strategy_routes_keep_their_five_minutes(app, admin, production):
    response = admin.get("/pipeline_configs_with_properties")
    assert response.status_code == 200
    assert response.headers["Cache-Control"] == "private, max-age=300"


def test_a_refusal_is_kept_by_nobody(app, production):
    response = app.test_client().get("/api/favorites")
    assert response.status_code == 401
    assert response.headers["Cache-Control"] == "private, no-store"


def test_a_route_that_says_no_store_keeps_its_wording(app, admin, production):
    response = admin.get("/api/auth/csrf")
    assert response.status_code == 200
    assert response.headers["Cache-Control"] == "no-store"
