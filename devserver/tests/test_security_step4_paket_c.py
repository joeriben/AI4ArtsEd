"""
Security hardening step 4 (UCD-591, Paket C, 2026-11-30).

F1.3  The address the server listens on comes from HOST (config.py); an
      installation reached only through the tunnel sets HOST=127.0.0.1.
F2.2  Behind Cloudflare Access, every request carries an Access token the
      server checks itself (utils/transport_security.py,
      `verify_cloudflare_access_jwt`): RS256 against the team's keys, issuer,
      audience, expiry. Off where CF_ACCESS_TEAM_DOMAIN or CF_ACCESS_AUD is
      unset; the server's own requests from this machine pass.
F1.9  The libraries of a generated sketch (p5.js, Tone.js) are served by this
      server from /vendor/, readable from the sandboxed frame's opaque origin.
F1.10 The fusion directives capdir= and mu= name a path on the GPU host and
      are refused unless AI4ARTSED_ALLOW_FS_PATHS=1; every torch.load of the
      PCA axes and of mu reads tensors only (weights_only=True).
4b    The readers that resolve a run on someone's behalf ask whether this
      request may read it (services/run_scope.py, `can_read_run_in_context`).

Run: ./venv/bin/pytest devserver/tests/test_security_step4_paket_c.py -q
"""
import ast
import base64
import hashlib
import importlib.util
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

import pytest
from Cryptodome.Hash import SHA256
from Cryptodome.PublicKey import RSA
from Cryptodome.Signature import pkcs1_15
from flask import Flask

DEVSERVER = Path(__file__).resolve().parents[1]
REPO = DEVSERVER.parent
sys.path.insert(0, str(DEVSERVER))

from my_app.utils import transport_security as ts  # noqa: E402

FRONTEND = REPO / "public" / "ai4artsed-frontend"
GPU_SERVICES = REPO / "gpu_service" / "services"


# ---------------------------------------------------------------------------
# F1.3: HOST
# ---------------------------------------------------------------------------

def _host_of_config(host):
    env = {k: v for k, v in os.environ.items() if k != "HOST"}
    if host is not None:
        env["HOST"] = host
    result = subprocess.run(
        [sys.executable, "-c", "import config; print(config.HOST)"],
        cwd=DEVSERVER, env=env, capture_output=True, text=True, timeout=60,
    )
    assert result.returncode == 0, result.stderr
    return result.stdout.strip().splitlines()[-1]


def test_the_listening_address_comes_from_host():
    assert _host_of_config("127.0.0.1") == "127.0.0.1"


def test_without_host_the_server_listens_on_every_interface():
    assert _host_of_config(None) == "0.0.0.0"


# ---------------------------------------------------------------------------
# F2.2: the Cloudflare Access token
# ---------------------------------------------------------------------------

TEAM = "probe-team.cloudflareaccess.com"
AUD = "a1b2c3d4e5f60718293a4b5c6d7e8f90a1b2c3d4e5f60718293a4b5c6d7e8f9"
KID = "probe-key-1"
THROUGH_THE_TUNNEL = {"CF-Ray": "8a1b2c3d4e5f6a7b-FRA", "CF-Connecting-IP": "203.0.113.9"}


def _b64(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _int_b64(value: int) -> str:
    return _b64(value.to_bytes((value.bit_length() + 7) // 8, "big"))


def _jwks(*pairs):
    return {"keys": [{"kty": "RSA", "kid": kid, "alg": "RS256", "use": "sig",
                      "n": _int_b64(key.n), "e": _int_b64(key.e)} for kid, key in pairs]}


def _mint(key, claims, kid=KID, alg="RS256"):
    header = _b64(json.dumps({"alg": alg, "kid": kid, "typ": "JWT"}).encode())
    payload = _b64(json.dumps(claims).encode())
    signature = pkcs1_15.new(key).sign(SHA256.new(f"{header}.{payload}".encode("ascii")))
    return f"{header}.{payload}.{_b64(signature)}"


def _claims(**overrides):
    now = int(time.time())
    claims = {"iss": f"https://{TEAM}", "aud": [AUD], "sub": "probe-user",
              "email": "probe@example.org", "iat": now, "nbf": now - 5, "exp": now + 600}
    claims.update(overrides)
    return claims


@pytest.fixture(scope="module")
def rsa_key():
    return RSA.generate(2048)


@pytest.fixture(scope="module")
def other_key():
    return RSA.generate(2048)


class _Certs:
    """The team's certs endpoint: answers the JWKS it holds and counts asks."""

    def __init__(self, jwks):
        self.jwks = jwks
        self.urls = []
        self.fail = False

    def get(self, url, timeout=None):
        self.urls.append(url)
        if self.fail:
            raise ConnectionError("unreachable")
        jwks = self.jwks

        class _Response:
            def raise_for_status(self):
                return None

            def json(self):
                return jwks
        return _Response()


@pytest.fixture
def certs(monkeypatch, rsa_key):
    import requests
    certs = _Certs(_jwks((KID, rsa_key)))
    monkeypatch.setattr(requests, "get", certs.get)
    ts._team_keys.clear()
    yield certs
    ts._team_keys.clear()


ACCESS_ON = {ts.CF_ACCESS_TEAM_ENV: TEAM, ts.CF_ACCESS_AUD_ENV: AUD}


def _probe_app(environ):
    app = Flask(__name__)
    ts.install_cloudflare_access(app, environ=environ)

    @app.route("/probe")
    def probe():
        return "admitted"
    return app


def _get(environ, headers=None, remote_addr="127.0.0.1"):
    client = _probe_app(environ).test_client()
    return client.get("/probe", headers=headers or {}, environ_base={"REMOTE_ADDR": remote_addr})


def _refused(response):
    return response.status_code == 403 and response.get_json() == {"error": ts.CF_ACCESS_REFUSAL}


def test_a_valid_token_is_admitted(certs, rsa_key):
    token = _mint(rsa_key, _claims())
    response = _get(ACCESS_ON, {**THROUGH_THE_TUNNEL, ts.CF_ACCESS_HEADER: token})
    assert response.status_code == 200
    assert response.get_data(as_text=True) == "admitted"
    assert certs.urls == [f"https://{TEAM}/cdn-cgi/access/certs"]


def test_a_token_with_a_single_audience_string_is_admitted(certs, rsa_key):
    token = _mint(rsa_key, _claims(aud=AUD))
    assert _get(ACCESS_ON, {**THROUGH_THE_TUNNEL, ts.CF_ACCESS_HEADER: token}).status_code == 200


def test_an_expired_token_is_refused(certs, rsa_key):
    now = int(time.time())
    token = _mint(rsa_key, _claims(iat=now - 7200, nbf=now - 7200, exp=now - 3600))
    assert _refused(_get(ACCESS_ON, {**THROUGH_THE_TUNNEL, ts.CF_ACCESS_HEADER: token}))


def test_a_token_for_another_application_is_refused(certs, rsa_key):
    token = _mint(rsa_key, _claims(aud=["another-application-aud"]))
    assert _refused(_get(ACCESS_ON, {**THROUGH_THE_TUNNEL, ts.CF_ACCESS_HEADER: token}))


def test_a_token_of_another_team_is_refused(certs, rsa_key):
    token = _mint(rsa_key, _claims(iss="https://other-team.cloudflareaccess.com"))
    assert _refused(_get(ACCESS_ON, {**THROUGH_THE_TUNNEL, ts.CF_ACCESS_HEADER: token}))


def test_a_token_not_yet_valid_is_refused(certs, rsa_key):
    now = int(time.time())
    token = _mint(rsa_key, _claims(nbf=now + 3600, exp=now + 7200))
    assert _refused(_get(ACCESS_ON, {**THROUGH_THE_TUNNEL, ts.CF_ACCESS_HEADER: token}))


def test_a_token_without_expiry_is_refused(certs, rsa_key):
    claims = _claims()
    del claims["exp"]
    assert _refused(_get(ACCESS_ON, {**THROUGH_THE_TUNNEL, ts.CF_ACCESS_HEADER: _mint(rsa_key, claims)}))


def test_a_tampered_token_is_refused(certs, rsa_key):
    header, _payload, signature = _mint(rsa_key, _claims()).split(".")
    forged = _b64(json.dumps(_claims(email="someone-else@example.org")).encode())
    assert _refused(_get(ACCESS_ON, {**THROUGH_THE_TUNNEL,
                                     ts.CF_ACCESS_HEADER: f"{header}.{forged}.{signature}"}))
    flipped = signature[:-2] + ("AA" if not signature.endswith("AA") else "BB")
    assert _refused(_get(ACCESS_ON, {**THROUGH_THE_TUNNEL,
                                     ts.CF_ACCESS_HEADER: f"{header}.{_payload}.{flipped}"}))


def test_a_token_signed_by_another_key_is_refused(certs, other_key):
    assert _refused(_get(ACCESS_ON, {**THROUGH_THE_TUNNEL,
                                     ts.CF_ACCESS_HEADER: _mint(other_key, _claims())}))


@pytest.mark.parametrize("alg", ["none", "HS256"])
def test_the_algorithm_is_not_the_tokens_to_choose(certs, rsa_key, alg):
    header = _b64(json.dumps({"alg": alg, "kid": KID}).encode())
    payload = _b64(json.dumps(_claims()).encode())
    for token in (f"{header}.{payload}.", f"{header}.{payload}.{_b64(b'x' * 32)}"):
        assert _refused(_get(ACCESS_ON, {**THROUGH_THE_TUNNEL, ts.CF_ACCESS_HEADER: token}))


def test_a_request_through_the_tunnel_without_a_token_is_refused(certs):
    assert _refused(_get(ACCESS_ON, {"CF-Ray": THROUGH_THE_TUNNEL["CF-Ray"]}))
    assert _refused(_get(ACCESS_ON, THROUGH_THE_TUNNEL))
    assert certs.urls == []


def test_a_request_from_the_network_without_a_token_is_refused(certs):
    assert _refused(_get(ACCESS_ON, remote_addr="192.168.178.40"))


def test_the_servers_own_request_passes(certs):
    assert _get(ACCESS_ON).status_code == 200
    assert _get(ACCESS_ON, remote_addr="::1").status_code == 200
    assert certs.urls == []


@pytest.mark.parametrize("environ", [
    {ts.CF_ACCESS_TEAM_ENV: TEAM},
    {ts.CF_ACCESS_AUD_ENV: AUD},
    {ts.CF_ACCESS_TEAM_ENV: TEAM, ts.CF_ACCESS_AUD_ENV: "  "},
    {},
])
def test_without_team_and_audience_nothing_is_checked(certs, environ):
    assert _get(environ, THROUGH_THE_TUNNEL).status_code == 200
    assert _get(environ, remote_addr="192.168.178.40").status_code == 200
    assert certs.urls == []


def test_the_team_is_taken_with_or_without_scheme():
    assert ts.cf_access_settings({ts.CF_ACCESS_TEAM_ENV: f"https://{TEAM}/",
                                  ts.CF_ACCESS_AUD_ENV: AUD}) == (TEAM, AUD)


def test_unreachable_keys_refuse_every_token(certs, rsa_key):
    certs.fail = True
    assert _refused(_get(ACCESS_ON, {**THROUGH_THE_TUNNEL, ts.CF_ACCESS_HEADER: _mint(rsa_key, _claims())}))


def test_the_keys_are_kept_and_fetched_again_once_for_a_new_key(certs, rsa_key, other_key):
    headers = {**THROUGH_THE_TUNNEL, ts.CF_ACCESS_HEADER: _mint(rsa_key, _claims())}
    assert _get(ACCESS_ON, headers).status_code == 200
    assert _get(ACCESS_ON, headers).status_code == 200
    assert len(certs.urls) == 1

    # Cloudflare rotates: the next key appears at the endpoint.
    certs.jwks = _jwks((KID, rsa_key), ("probe-key-2", other_key))
    rotated = {**THROUGH_THE_TUNNEL,
               ts.CF_ACCESS_HEADER: _mint(other_key, _claims(), kid="probe-key-2")}
    assert _get(ACCESS_ON, rotated).status_code == 200
    assert len(certs.urls) == 2

    # Invented key ids do not turn into a stream of fetches: the rotation
    # above took the one forced fetch of this JWKS_FORCED_REFRESH_INTERVAL.
    for n in range(5):
        invented = {**THROUGH_THE_TUNNEL,
                    ts.CF_ACCESS_HEADER: _mint(other_key, _claims(), kid=f"invented-{n}")}
        assert _refused(_get(ACCESS_ON, invented))
    assert len(certs.urls) == 2


def test_one_fetch_of_the_keys_answers_every_request_that_waits_for_it(certs, rsa_key):
    """UCD-615 Stage 2: the keys are fetched outside the lock, once per team,
    and the requests arriving meanwhile take that fetch's outcome; with the
    keys in the cache, a request does not wait for a fetch under way."""
    import threading
    from concurrent.futures import ThreadPoolExecutor

    release = threading.Event()
    answer = certs.get

    def slow_get(url, timeout=None):
        assert timeout == ts.JWKS_FETCH_TIMEOUT
        release.wait(5)
        return answer(url, timeout=timeout)

    import requests
    original = requests.get
    requests.get = slow_get
    try:
        now = time.time()
        with ThreadPoolExecutor(max_workers=8) as pool:
            waiting = [pool.submit(ts._team_keys.key, TEAM, KID, now) for _ in range(8)]
            time.sleep(0.3)
            assert not any(f.done() for f in waiting)
            release.set()
            assert len({f.result(timeout=5) for f in waiting}) == 1
        assert len(certs.urls) == 1

        # An invented key id forces a fetch; held, it holds no request whose
        # key the cache has.
        release.clear()
        outcome = []

        def invented():
            try:
                ts._team_keys.key(TEAM, "invented", now)
            except ts.CloudflareAccessError as exc:
                outcome.append(str(exc))

        forced = threading.Thread(target=invented, daemon=True)
        forced.start()
        time.sleep(0.2)
        t0 = time.monotonic()
        ts._team_keys.key(TEAM, KID, now)
        assert time.monotonic() - t0 < 0.1
        release.set()
        forced.join(timeout=5)
        assert outcome == ["unknown key id 'invented'"]
        assert len(certs.urls) == 2
    finally:
        requests.get = original
        release.set()


def test_an_unreachable_endpoint_is_asked_once_by_the_requests_waiting_for_it(certs, rsa_key):
    import threading
    from concurrent.futures import ThreadPoolExecutor
    import requests

    release = threading.Event()
    answer = certs.get

    def slow_failing_get(url, timeout=None):
        release.wait(5)
        return answer(url, timeout=timeout)

    certs.fail = True
    original = requests.get
    requests.get = slow_failing_get
    try:
        now = time.time()
        with ThreadPoolExecutor(max_workers=8) as pool:
            waiting = [pool.submit(ts._team_keys.key, TEAM, KID, now) for _ in range(8)]
            time.sleep(0.3)
            release.set()
            for f in waiting:
                with pytest.raises(ts.CloudflareAccessError, match="team keys unavailable"):
                    f.result(timeout=5)
        assert len(certs.urls) == 1
    finally:
        requests.get = original
        release.set()


@pytest.fixture(scope="module")
def full_app():
    from my_app import create_app
    app = create_app()
    app.config.update(TESTING=True)
    return app


def test_the_app_checks_the_token_before_the_sign_in(full_app, certs, rsa_key, monkeypatch):
    monkeypatch.setenv(ts.CF_ACCESS_TEAM_ENV, TEAM)
    monkeypatch.setenv(ts.CF_ACCESS_AUD_ENV, AUD)
    client = full_app.test_client()

    refused = client.post("/api/favorites", json={}, headers=THROUGH_THE_TUNNEL)
    assert _refused(refused)

    admitted = client.post("/api/favorites", json={},
                           headers={**THROUGH_THE_TUNNEL, ts.CF_ACCESS_HEADER: _mint(rsa_key, _claims())})
    assert admitted.status_code == 401
    assert admitted.get_json() == {"error": "sign_in_required"}


def test_the_app_checks_nothing_without_the_settings(full_app, monkeypatch):
    monkeypatch.delenv(ts.CF_ACCESS_TEAM_ENV, raising=False)
    monkeypatch.delenv(ts.CF_ACCESS_AUD_ENV, raising=False)
    response = full_app.test_client().post("/api/favorites", json={}, headers=THROUGH_THE_TUNNEL)
    assert response.status_code == 401
    assert response.get_json() == {"error": "sign_in_required"}


# ---------------------------------------------------------------------------
# F1.9: the sketch libraries, served from /vendor/
# ---------------------------------------------------------------------------

VENDOR = {
    "p5-1.7.0.min.js": "bb7f8f14b9ce2e2344ff5cd6c06f2e105eb99541ecbfec77139e2886d9c0b9ba",
    "Tone-14.8.49.js": "1261cdd3331d826237e7b0b954b5ed7d2381c8df4331d2018acea8c7a64a9a7b",
}


@pytest.fixture(scope="module")
def vendor_client():
    """serve_spa over the frontend's public/ folder, which the build copies
    into dist/ unchanged: the files the frames load, served as in production."""
    from my_app.routes.static_routes import static_bp
    app = Flask(__name__, static_folder=str(FRONTEND / "public"), static_url_path="/__unused")
    app.register_blueprint(static_bp)
    return app.test_client()


@pytest.mark.parametrize("name", sorted(VENDOR))
def test_a_sketch_library_is_served_as_script_for_the_sandboxed_frame(vendor_client, name):
    response = vendor_client.get(f"/vendor/{name}")
    assert response.status_code == 200
    assert response.mimetype == "application/javascript"
    assert response.headers["Cross-Origin-Resource-Policy"] == "cross-origin"
    assert "immutable" in response.headers["Cache-Control"]
    assert hashlib.sha256(response.get_data()).hexdigest() == VENDOR[name]


def test_an_unknown_vendor_file_is_not_answered_with_the_app(vendor_client):
    assert vendor_client.get("/vendor/jquery.js").status_code == 404


@pytest.fixture
def vendor_client_behind_access():
    """The vendor files as above, with the Access check in front: what the
    sandboxed frame meets through the tunnel."""
    from my_app.routes.static_routes import static_bp
    app = Flask(__name__, static_folder=str(FRONTEND / "public"), static_url_path="/__unused")
    ts.install_cloudflare_access(app, environ=ACCESS_ON)
    app.register_blueprint(static_bp)
    return app.test_client()


def test_the_exempt_paths_are_exactly_the_sketch_libraries():
    assert ts.CF_ACCESS_EXEMPT_PATHS == {f"/vendor/{name}" for name in VENDOR}


@pytest.mark.parametrize("name", sorted(VENDOR))
def test_the_sandboxed_frame_loads_a_sketch_library_without_a_token(
        vendor_client_behind_access, certs, name):
    # The frame's opaque origin sends no SameSite=Lax cookie, so no token.
    tunnel = {"headers": THROUGH_THE_TUNNEL, "environ_base": {"REMOTE_ADDR": "127.0.0.1"}}
    response = vendor_client_behind_access.get(f"/vendor/{name}", **tunnel)
    assert response.status_code == 200
    assert hashlib.sha256(response.get_data()).hexdigest() == VENDOR[name]
    assert vendor_client_behind_access.head(f"/vendor/{name}", **tunnel).status_code == 200
    assert certs.urls == []


def test_only_reading_the_two_libraries_passes_without_a_token(vendor_client_behind_access, certs):
    client = vendor_client_behind_access
    tunnel = {"headers": THROUGH_THE_TUNNEL, "environ_base": {"REMOTE_ADDR": "127.0.0.1"}}
    name = sorted(VENDOR)[0]
    for method in ("post", "put", "delete", "patch", "options"):
        assert _refused(getattr(client, method)(f"/vendor/{name}", **tunnel)), method
    for path in ("/vendor/jquery.js", f"/vendor/{name}/", f"/vendor/../vendor/{name}",
                 f"/VENDOR/{name}", "/vendor/", "/", "/api/favorites"):
        assert _refused(client.get(path, **tunnel)), path
    assert certs.urls == []


def test_the_frames_name_exactly_the_served_files():
    source = (FRONTEND / "src" / "lib" / "sketchFrame.ts").read_text(encoding="utf-8")
    named = set(re.findall(r"'/vendor/([^']+)'", source))
    assert named == set(VENDOR)
    for name, digest in VENDOR.items():
        data = (FRONTEND / "public" / "vendor" / name).read_bytes()
        assert hashlib.sha256(data).hexdigest() == digest


def test_no_frame_loads_a_library_from_a_cdn():
    for rel in ("src/lib/sketchFrame.ts", "src/components/CodeSandbox.vue"):
        assert "cdnjs" not in (FRONTEND / rel).read_text(encoding="utf-8"), rel


# ---------------------------------------------------------------------------
# F1.10: paths on the GPU host, and what torch.load may unpickle
# ---------------------------------------------------------------------------

@pytest.fixture(scope="module")
def fusion_directives():
    """Loaded from its file: the GPU service's `services` package is not on
    this process's path, and the module needs nothing of it."""
    spec = importlib.util.spec_from_file_location(
        "gpu_fusion_directives_probe", GPU_SERVICES / "fusion_directives.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.mark.parametrize("opts", [{"capdir": "/tmp/x"}, {"mu": "/tmp/mu.pt"},
                                  {"capdir": "/tmp/x", "mu": "/tmp/mu.pt", "cap": "1,2"}])
@pytest.mark.parametrize("environ", [{}, {"AI4ARTSED_ALLOW_FS_PATHS": "0"},
                                     {"AI4ARTSED_ALLOW_FS_PATHS": "true"},
                                     {"AI4ARTSED_ALLOW_FS_PATHS": ""}])
def test_a_path_directive_is_refused_by_default(fusion_directives, opts, environ):
    refused = fusion_directives.refused_fs_path_directive(opts, environ)
    assert refused is not None
    assert "AI4ARTSED_ALLOW_FS_PATHS=1" in refused
    for name in ("capdir", "mu"):
        assert (name in refused) == (name in opts)


def test_the_operator_switches_the_path_directives_on(fusion_directives):
    on = {"AI4ARTSED_ALLOW_FS_PATHS": "1"}
    assert fusion_directives.refused_fs_path_directive({"capdir": "/tmp/x", "mu": "/tmp/mu.pt"}, on) is None


def test_the_other_directives_need_no_switch(fusion_directives):
    assert fusion_directives.refused_fs_path_directive({"cap": "1,2", "path": "sphere", "t5len": "77"}, {}) is None


def _function(tree, name):
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name == name:
            return node
    raise AssertionError(f"{name} not found")


def _calls(node, dotted):
    found = []
    for sub in ast.walk(node):
        if isinstance(sub, ast.Call) and ast.unparse(sub.func) == dotted:
            found.append(sub)
    return found


def test_the_fusion_refuses_before_it_creates_the_directory():
    tree = ast.parse((GPU_SERVICES / "diffusers_backend.py").read_text(encoding="utf-8"))
    fusion = _function(tree, "generate_image_with_fusion")
    refusals = _calls(fusion, "refused_fs_path_directive")
    makedirs = [c for c in _calls(fusion, "_os.makedirs") if ast.unparse(c.args[0]) == "cap_dir"]
    assert len(refusals) == 1 and len(makedirs) == 1
    assert refusals[0].lineno < makedirs[0].lineno


@pytest.mark.parametrize("rel", [
    "gpu_service/services/diffusers_backend.py",
    "gpu_service/services/cross_aesthetic_backend.py",
    "comfyui_nodes/ai4artsed_comfyui/_audio_synth.py",
])
def test_every_torch_load_reads_tensors_only(rel):
    tree = ast.parse((REPO / rel).read_text(encoding="utf-8"))
    loads = _calls(tree, "torch.load")
    assert loads, rel
    for call in loads:
        flags = {kw.arg: kw.value for kw in call.keywords}
        assert "weights_only" in flags, f"{rel}:{call.lineno}"
        assert isinstance(flags["weights_only"], ast.Constant) and flags["weights_only"].value is True, \
            f"{rel}:{call.lineno}"


# ---------------------------------------------------------------------------
# 4b: the readers ask whether this request may read the run
# ---------------------------------------------------------------------------

RUN = "run_probe_step4__other_seat"


class _Recorder:
    def __init__(self, final_folder):
        self.final_folder = final_folder
        self.metadata = {
            "owner_scope": {"probe": "another seat"},
            "entities": [{"type": "output_image", "filename": "01_output_image.png", "sequence": 1}],
        }


@pytest.fixture
def foreign_run(tmp_path, monkeypatch):
    from PIL import Image
    import config
    storage = tmp_path / "storage"
    monkeypatch.setattr(config, "JSON_STORAGE_DIR", str(storage))
    # Where a run keeps its outputs: a path into it names the run.
    final = storage / "2026-11-30" / "probe_device" / RUN / "final"
    final.mkdir(parents=True)
    Image.new("RGB", (8, 8), (10, 120, 200)).save(final / "01_output_image.png", format="PNG")
    import my_app.services.pipeline_recorder as pr
    from my_app.services import run_scope
    monkeypatch.setattr(pr, "load_recorder",
                        lambda run_id, base_path=None: _Recorder(final) if run_id == RUN else None)
    asked = []

    def can_read_run(run_id, metadata):
        asked.append(run_id)
        return run_id != RUN
    monkeypatch.setattr(run_scope, "can_read_run", can_read_run)
    return final, asked


def test_a_reference_to_another_seats_run_is_refused_in_a_request(foreign_run):
    from my_app.utils.media_ref import MediaRefError, resolve_media_ref
    final, asked = foreign_run
    with Flask(__name__).test_request_context("/"):
        for ref in (f"/api/media/image/{RUN}/0", RUN, str(final / "01_output_image.png")):
            with pytest.raises(MediaRefError, match="not readable"):
                resolve_media_ref(ref, level="adult")
    assert asked and set(asked) == {RUN}


def test_work_outside_a_request_still_resolves_its_run(foreign_run):
    from my_app.utils.media_ref import resolve_media_ref
    final, asked = foreign_run
    assert resolve_media_ref(f"/api/media/image/{RUN}/0", level="adult") == final / "01_output_image.png"
    assert asked == []


def test_the_chat_tool_does_not_open_another_seats_run(foreign_run):
    from my_app.services.tool_registry import get_tool_registry
    with Flask(__name__).test_request_context("/"):
        answer = get_tool_registry().execute("view_run", {"run_id": RUN}, level="adult")
    text = answer if isinstance(answer, str) else json.dumps(answer, default=str)
    assert "belongs to another seat or course" in text
