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
