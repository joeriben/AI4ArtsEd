"""Worker token authentication on ComfyUI's HTTP and WebSocket server.

When AI4ARTSED_WORKER_SECRET is set in the worker's environment, every HTTP
request and every /ws WebSocket upgrade must present the matching token in the
X-AI4ArtsEd-Worker-Token header (checked in constant time via
hmac.compare_digest). When AI4ARTSED_WORKER_SECRET is unset or empty, single-
machine setups behave exactly as before with no authentication overhead.

    X-AI4ArtsEd-Worker-Token: <secret>
        -> passes through to route or /ws upgrade when valid or secret unset
        -> 401 {"error": "unauthorized: valid X-AI4ArtsEd-Worker-Token required"}
"""

import hmac
import logging
import os
import sys
from typing import Callable, Optional

logger = logging.getLogger(__name__)

WORKER_SECRET_ENV = "AI4ARTSED_WORKER_SECRET"
WORKER_TOKEN_HEADER = "X-AI4ArtsEd-Worker-Token"


def configured_secret() -> str:
    """The worker secret from the environment, or '' when unset."""
    return (os.environ.get(WORKER_SECRET_ENV) or "").strip()


def valid_token(provided: Optional[str], expected: Optional[str] = None) -> bool:
    """True when no secret is configured, or when `provided` matches `expected`
    in constant time."""
    secret = configured_secret() if expected is None else (expected or "").strip()
    if not secret:
        return True
    if not isinstance(provided, str) or not provided:
        return False
    return hmac.compare_digest(provided.encode("utf-8"), secret.encode("utf-8"))


_LOOPBACK_REMOTES = frozenset({"127.0.0.1", "::1", "::ffff:127.0.0.1", "localhost"})


def _is_loopback_remote(remote: Optional[str]) -> bool:
    return (remote or "").strip().lower() in _LOOPBACK_REMOTES


def make_middleware(secret_getter: Optional[Callable[[], str]] = None):
    """Build an aiohttp middleware enforcing X-AI4ArtsEd-Worker-Token across
    all HTTP routes and /ws WebSocket upgrades, while keeping `/internal`
    loopback-restricted regardless of secret configuration."""
    from aiohttp import web

    read_secret = secret_getter or configured_secret

    @web.middleware
    async def worker_auth_middleware(request, handler):
        path = getattr(request, "path", "") or ""
        if path == "/internal" or path.startswith("/internal/"):
            if not _is_loopback_remote(getattr(request, "remote", None)):
                return web.json_response(
                    {"error": "forbidden: /internal is restricted to loopback"},
                    status=403,
                )
        secret = (read_secret() or "").strip()
        if not secret:
            return await handler(request)
        provided = request.headers.get(WORKER_TOKEN_HEADER, "")
        if not provided and path == "/ws":
            query = getattr(request, "query", None) or {}
            provided = query.get("token", "")
        if not valid_token(provided, secret):
            return web.json_response(
                {"error": f"unauthorized: valid {WORKER_TOKEN_HEADER} required"},
                status=401,
            )
        return await handler(request)

    return worker_auth_middleware


def install(app=None) -> bool:
    """Attach the worker auth middleware at the front of PromptServer's app;
    False where no PromptServer is running."""
    if app is None:
        server = sys.modules.get("server")
        instance = getattr(getattr(server, "PromptServer", None), "instance", None)
        app = getattr(instance, "app", None)
    if app is None:
        return False
    if getattr(app, "_ai4artsed_worker_auth_installed", False):
        return True
    try:
        app.middlewares.insert(0, make_middleware())
        setattr(app, "_ai4artsed_worker_auth_installed", True)
    except Exception as e:
        logger.error(f"[AI4ArtsEd worker auth] middleware stays uninstalled: {e}")
        return False
    if configured_secret():
        logger.info("[AI4ArtsEd worker auth] enforcing X-AI4ArtsEd-Worker-Token")
    return True
