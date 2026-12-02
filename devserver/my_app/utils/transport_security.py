"""Whether the session cookie is marked Secure, decided by the connection (#173).

Until 2026-11-28 the cookie was Secure exactly when the process ran on port
17801, because the one installation on that port, the research instance, was
reached through a Cloudflare tunnel over HTTPS. An installation in an
institution's own LAN runs on the same port and is opened at
http://<server address>:17801. The browser does not store a Secure cookie
over plain HTTP, so no sign-in held, and since the sign-in gate
(my_app/lab/sign_in_gate.py) every route behind it answered 401.

The cookie is now Secure where the request really arrived over HTTPS:
- the connection itself was TLS (wsgi.url_scheme https);
- or a trusted proxy on this machine said so in X-Forwarded-Proto. Waitress
  takes that header from TRUSTED_PROXY alone and clears it from every other
  peer (server.py), so a device in the network cannot claim HTTPS for itself;
- or the operator fixed it: SESSION_COOKIE_SECURE=true or =false in the
  environment overrides the per-request decision.
"""

import os
from typing import Mapping, Optional

from flask import Flask, has_request_context, request
from flask.sessions import SecureCookieSessionInterface

OVERRIDE_ENV = 'SESSION_COOKIE_SECURE'
_TRUE = {'1', 'true', 'yes', 'on'}
_FALSE = {'0', 'false', 'no', 'off'}


def cookie_secure_override(environ: Mapping[str, str] = os.environ) -> Optional[bool]:
    """The operator's fixed value for the Secure flag, or None for automatic.

    A value that is neither true nor false raises: a misspelt switch that fell
    back to automatic would leave the operator believing it was set.
    """
    raw = (environ.get(OVERRIDE_ENV) or '').strip().lower()
    if not raw:
        return None
    if raw in _TRUE:
        return True
    if raw in _FALSE:
        return False
    raise ValueError(f"{OVERRIDE_ENV}={environ.get(OVERRIDE_ENV)!r}: "
                     f"expected true or false, or leave it unset")


class ConnectionSecureSessionInterface(SecureCookieSessionInterface):
    """Flask's signed-cookie session, Secure where the request came over HTTPS.

    `SESSION_COOKIE_SECURE` in the app config is True or False where the
    operator fixed it, and None where the connection decides.
    """

    def get_cookie_secure(self, app: Flask) -> bool:
        fixed = app.config.get('SESSION_COOKIE_SECURE')
        if fixed is not None:
            return bool(fixed)
        return has_request_context() and request.is_secure


def install_session_cookie_security(app: Flask,
                                    environ: Mapping[str, str] = os.environ) -> None:
    """Set the session cookie's Secure flag by the rule above, on `app`."""
    app.config['SESSION_COOKIE_SECURE'] = cookie_secure_override(environ)
    app.session_interface = ConnectionSecureSessionInterface()


# ---------------------------------------------------------------------------
# Cloudflare Access (UCD-591 F2.2)
# ---------------------------------------------------------------------------
#
# The research instance is reached through a Cloudflare tunnel behind a
# Cloudflare Access policy. The tunnel connects from 127.0.0.1, so to this
# server a request through it looks like one from the machine itself, and a
# request that reaches the tunnel's origin by another way (a second tunnel, a
# route that bypasses the Access application, a misconfigured hostname) was
# served as if Access had admitted it. Access signs what it admitted: every
# request it lets through carries a JWT in `Cf-Access-Jwt-Assertion`, signed
# RS256 with the team's keys published at
# https://<team>.cloudflareaccess.com/cdn-cgi/access/certs.
#
# Where CF_ACCESS_TEAM_DOMAIN and CF_ACCESS_AUD are both set, every request
# carries a valid token or is the server's own (a request from 127.0.0.1 or
# ::1 with no proxy header, settings_routes.is_localhost_request), or it is
# refused with 403. Where either is unset, nothing is checked: an
# installation in an institution's LAN has no Access in front of it. Such an
# installation that is reached only through the tunnel also sets HOST=127.0.0.1
# (config.py), so no device in the network reaches the server past Access.

CF_ACCESS_TEAM_ENV = 'CF_ACCESS_TEAM_DOMAIN'
CF_ACCESS_AUD_ENV = 'CF_ACCESS_AUD'
CF_ACCESS_HEADER = 'Cf-Access-Jwt-Assertion'
CF_ACCESS_REFUSAL = 'cf_access_jwt_invalid'
# How long the team's keys are kept before they are fetched again. Cloudflare
# rotates them every six weeks and publishes the next key ahead of its use.
JWKS_TTL_SECONDS = 3600
# A token naming a key the cache does not hold makes the keys be fetched again
# once, then not again within this many seconds: a stream of tokens with
# invented key ids does not become a stream of requests to Cloudflare.
JWKS_FORCED_REFRESH_INTERVAL = 60
# The fetch of the keys: 3 s to connect and 3 s between bytes of the answer
# (requests). A request that finds another's fetch under way waits for it at
# most JWKS_FLIGHT_WAIT_SECONDS, and is refused after that.
JWKS_FETCH_TIMEOUT = 3
JWKS_FLIGHT_WAIT_SECONDS = 2 * JWKS_FETCH_TIMEOUT + 1
# Tolerance for the clocks of this machine and Cloudflare's.
CLOCK_SKEW_SECONDS = 30
# The two open-source sketch libraries (UCD-591 F1.9), read without a token.
# A generated sketch runs in a srcdoc frame with sandbox="allow-scripts": its
# origin is the opaque "null", so the browser sends no SameSite=Lax cookie
# with the frame's script loads, and with no CF_Authorization cookie no
# Access token arrives. Exact paths, GET and HEAD only; nothing else under
# /vendor/ and no other method passes.
CF_ACCESS_EXEMPT_PATHS = frozenset({
    '/vendor/p5-1.7.0.min.js',
    '/vendor/Tone-14.8.49.js',
})
CF_ACCESS_EXEMPT_METHODS = frozenset({'GET', 'HEAD'})


class CloudflareAccessError(Exception):
    """A token that does not admit the request. The message names why, for the
    log; the answer to the client is the one refusal."""


def cf_access_settings(environ: Mapping[str, str] = os.environ) -> Optional[tuple]:
    """(team domain, audience tag) where both are set, None where the check is off.

    The team domain is taken with or without scheme and trailing slash:
    `ai4artsed.cloudflareaccess.com` and `https://ai4artsed.cloudflareaccess.com/`
    name the same team.
    """
    team = (environ.get(CF_ACCESS_TEAM_ENV) or '').strip()
    aud = (environ.get(CF_ACCESS_AUD_ENV) or '').strip()
    if not team or not aud:
        return None
    for scheme in ('https://', 'http://'):
        if team.lower().startswith(scheme):
            team = team[len(scheme):]
    return team.rstrip('/'), aud


def _b64url_decode(part: str) -> bytes:
    import base64
    return base64.urlsafe_b64decode(part + '=' * (-len(part) % 4))


def _b64url_int(part: str) -> int:
    return int.from_bytes(_b64url_decode(part), 'big')


class _KeyFetch:
    """One fetch of a team's keys under way, and its outcome."""

    def __init__(self):
        import threading
        self.done = threading.Event()
        self.error: Optional[Exception] = None


class _TeamKeys:
    """The RSA keys of one Access team, by key id, fetched from its certs
    endpoint and kept for JWKS_TTL_SECONDS.

    The fetch runs outside the lock (UCD-615 Stage 2). Under it, every request
    waited for one fetch of up to JWKS_FETCH_TIMEOUT, and with the endpoint
    unreachable the requests fetched one after another, each holding all
    others. Now one request per team fetches, the keys are swapped in under the
    lock, and the requests that arrive meanwhile wait for that fetch and take
    its outcome; a request whose key the cache holds does not wait at all."""

    def __init__(self):
        import threading
        self._lock = threading.Lock()
        self._keys: dict = {}
        self._fetched_at: dict = {}
        self._forced_at: dict = {}
        self._fetches: dict = {}

    def clear(self) -> None:
        with self._lock:
            self._keys.clear()
            self._fetched_at.clear()
            self._forced_at.clear()
            self._fetches.clear()

    def _fetch(self, team: str) -> dict:
        import requests
        url = f"https://{team}/cdn-cgi/access/certs"
        response = requests.get(url, timeout=JWKS_FETCH_TIMEOUT)
        response.raise_for_status()
        keys = {}
        for jwk in response.json().get('keys') or []:
            if jwk.get('kty') != 'RSA' or not jwk.get('kid'):
                continue
            if jwk.get('use') not in (None, 'sig') or jwk.get('alg') not in (None, 'RS256'):
                continue
            keys[jwk['kid']] = (_b64url_int(jwk['n']), _b64url_int(jwk['e']))
        if not keys:
            raise CloudflareAccessError(f"no RS256 signing key at {url}")
        return keys

    def key(self, team: str, kid: str, now: float):
        """(n, e) of the key `kid`, or raise CloudflareAccessError."""
        with self._lock:
            fetch, mine = self._fetch_to_await(team, kid, now)
        if fetch is not None:
            if mine:
                self._run_fetch(team, fetch, now)
            elif not fetch.done.wait(JWKS_FLIGHT_WAIT_SECONDS):
                raise CloudflareAccessError(
                    f"team keys unavailable: the fetch under way took over "
                    f"{JWKS_FLIGHT_WAIT_SECONDS}s")
            if fetch.error is not None:
                # No keys, no admission: an unreachable endpoint refuses every
                # token rather than passing them unchecked.
                raise CloudflareAccessError(str(fetch.error)) from fetch.error
        with self._lock:
            found = self._keys.get(team, {}).get(kid)
        if found is None:
            raise CloudflareAccessError(f"unknown key id {kid!r}")
        return found

    def _fetch_to_await(self, team: str, kid: str, now: float):
        """Under the lock: the fetch this request waits for, and whether it is
        this request's to run; (None, False) where the cache answers."""
        fresh = now - self._fetched_at.get(team, float('-inf')) < JWKS_TTL_SECONDS
        if fresh and kid in self._keys.get(team, {}):
            return None, False
        fetch = self._fetches.get(team)
        if fetch is not None:
            return fetch, False
        if fresh:
            if now - self._forced_at.get(team, float('-inf')) < JWKS_FORCED_REFRESH_INTERVAL:
                return None, False
            self._forced_at[team] = now
        fetch = _KeyFetch()
        self._fetches[team] = fetch
        return fetch, True

    def _run_fetch(self, team: str, fetch: _KeyFetch, now: float) -> None:
        """Fetch outside the lock, swap the keys in under it, and release the
        requests waiting for this fetch."""
        keys = None
        try:
            keys = self._fetch(team)
        except CloudflareAccessError as exc:
            fetch.error = exc
        except Exception as exc:
            fetch.error = CloudflareAccessError(f"team keys unavailable: {exc}")
        finally:
            with self._lock:
                if keys is not None:
                    self._keys[team] = keys
                    self._fetched_at[team] = now
                elif fetch.error is None:  # interrupted by a BaseException
                    fetch.error = CloudflareAccessError("team keys unavailable: fetch interrupted")
                if self._fetches.get(team) is fetch:
                    del self._fetches[team]
            fetch.done.set()


_team_keys = _TeamKeys()


def decode_cf_access_jwt(token: str, team: str, aud: str, now: Optional[float] = None) -> dict:
    """The claims of `token` once its signature, issuer, audience and time
    window hold; CloudflareAccessError otherwise."""
    import json
    import time
    try:
        from Cryptodome.Hash import SHA256
        from Cryptodome.PublicKey import RSA
        from Cryptodome.Signature import pkcs1_15
    except ImportError as exc:  # pragma: no cover - a broken installation
        raise CloudflareAccessError(f"pycryptodomex missing: {exc}") from exc

    now = time.time() if now is None else now
    parts = (token or '').split('.')
    if len(parts) != 3 or not all(parts):
        raise CloudflareAccessError("not a signed JWT")
    try:
        header = json.loads(_b64url_decode(parts[0]))
        claims = json.loads(_b64url_decode(parts[1]))
        signature = _b64url_decode(parts[2])
    except Exception as exc:
        raise CloudflareAccessError(f"unreadable token: {exc}") from exc
    if not isinstance(header, dict) or not isinstance(claims, dict):
        raise CloudflareAccessError("unreadable token")
    # The algorithm is fixed here, not taken from the token: `none` or HS256
    # with the public key as secret would otherwise pass.
    if header.get('alg') != 'RS256':
        raise CloudflareAccessError(f"algorithm {header.get('alg')!r}")
    kid = header.get('kid')
    if not isinstance(kid, str) or not kid:
        raise CloudflareAccessError("no key id")

    n, e = _team_keys.key(team, kid, now)
    signed = f"{parts[0]}.{parts[1]}".encode('ascii')
    try:
        pkcs1_15.new(RSA.construct((n, e))).verify(SHA256.new(signed), signature)
    except (ValueError, TypeError) as exc:
        raise CloudflareAccessError("signature does not verify") from exc

    if claims.get('iss') != f"https://{team}":
        raise CloudflareAccessError(f"issuer {claims.get('iss')!r}")
    audiences = claims.get('aud')
    if isinstance(audiences, str):
        audiences = [audiences]
    if not isinstance(audiences, list) or aud not in audiences:
        raise CloudflareAccessError("audience does not match")
    exp = claims.get('exp')
    if not isinstance(exp, (int, float)) or isinstance(exp, bool):
        raise CloudflareAccessError("no expiry")
    if now >= exp + CLOCK_SKEW_SECONDS:
        raise CloudflareAccessError("expired")
    nbf = claims.get('nbf')
    if nbf is not None:
        if not isinstance(nbf, (int, float)) or isinstance(nbf, bool):
            raise CloudflareAccessError("unreadable nbf")
        if now < nbf - CLOCK_SKEW_SECONDS:
            raise CloudflareAccessError("not yet valid")
    return claims


def verify_cloudflare_access_jwt(req=None, environ: Mapping[str, str] = os.environ):
    """None where the request is admitted, the 403 answer where it is not.

    Admitted: the check is off (see cf_access_settings), or the request is the
    server's own, or it reads one of the sketch libraries
    (CF_ACCESS_EXEMPT_PATHS), or it carries a token decode_cf_access_jwt
    accepts.
    """
    import logging
    from flask import jsonify

    settings = cf_access_settings(environ)
    if settings is None:
        return None
    req = request if req is None else req
    if req.method in CF_ACCESS_EXEMPT_METHODS and req.path in CF_ACCESS_EXEMPT_PATHS:
        return None
    from my_app.routes.settings_routes import is_localhost_request
    if is_localhost_request():
        return None
    team, aud = settings
    token = req.headers.get(CF_ACCESS_HEADER)
    try:
        if not token:
            raise CloudflareAccessError("no token")
        decode_cf_access_jwt(token, team, aud)
    except CloudflareAccessError as exc:
        logging.getLogger(__name__).warning(
            "[CF-ACCESS] refused %s %s: %s", req.method, req.path, exc)
        return jsonify({'error': CF_ACCESS_REFUSAL}), 403
    return None


def install_cloudflare_access(app: Flask, environ: Mapping[str, str] = os.environ) -> None:
    """Check every request of `app` by verify_cloudflare_access_jwt. The
    settings are read per request, so the check follows the environment the
    process runs in."""
    def _cloudflare_access():
        return verify_cloudflare_access_jwt(request, environ)
    app.before_request(_cloudflare_access)
