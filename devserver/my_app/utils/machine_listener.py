"""
The machine listener: a second Waitress listener of this process, on 127.0.0.1
only, for the calls the platform's own services make to it (UCD-615 Stage 2,
S7/S9).

The GPU service, the voice service and the ComfyUI nodes call this server with
no session: they lease the card (`/api/gate/lease/acquire|heartbeat|release`)
and reach the language models through the chat proxy (`/api/chat/proxy`,
`/api/chat/models`). Until Stage 2 those calls queued on the public listener
behind the browsers' streams. In the seminar of 2026-11 every thread of that
listener was parked on a stream, a lease heartbeat waited past its grace, and
the gate collected a lease whose run was still on the card.

This listener has a thread pool of its own and serves those routes alone
(`sign_in_gate.MACHINE_ENDPOINTS`) plus `/health`; every other path is
answered 404 before the app sees it. It runs on a daemon thread of the SAME
process as the public listener, because the GPU gate and the usage tracker
live in this process's memory (Rule 5): a second process would hold a gate of
its own. The routes keep answering on the public port too, from this machine,
so a service started with the old URL still reaches them.

Port: config.MACHINE_PORT (the public port + config.MACHINE_PORT_OFFSET, 17811
in production, 17812 in development). Callers resolve it with
`AI4ARTSED_MACHINE_URL` first (install_systemd_services.sh writes it into the
GPU and ComfyUI units, comfyui_manager passes it to the ComfyUI it starts).

Location: devserver/my_app/utils/machine_listener.py
"""
from __future__ import annotations

import json
import logging
import os
import threading
from typing import Callable, Iterable, Optional

from werkzeug.exceptions import HTTPException

logger = logging.getLogger(__name__)

MACHINE_HOST = "127.0.0.1"
HEALTH_PATH = "/health"
# Waitress's channel timeout on the public listener (server.py); a lease
# acquire waits in the gate's queue for minutes, and this listener must not cut
# it earlier than the public one would.
CHANNEL_TIMEOUT_S = 600


def _json(start_response: Callable, status: str, body: dict) -> Iterable[bytes]:
    data = json.dumps(body).encode("utf-8")
    start_response(status, [
        ("Content-Type", "application/json"),
        ("Content-Length", str(len(data))),
        ("Cache-Control", "no-store"),
    ])
    return [data]


class MachineOnly:
    """The app, as far as the machine listener serves it: the routes in
    `sign_in_gate.MACHINE_ENDPOINTS` and `/health`, nothing else.

    The route is matched against the app's own URL map, so a machine route
    that moves to another path moves here with it, and a path that is not one
    of them never reaches a view, a before_request hook or the lab database.
    The sign-in gate still runs for what passes (`from_this_machine` holds:
    the listener is bound to 127.0.0.1).
    """

    def __init__(self, app, endpoints: Optional[Iterable[str]] = None):
        if endpoints is None:
            from my_app.lab.sign_in_gate import MACHINE_ENDPOINTS
            endpoints = MACHINE_ENDPOINTS
        self.app = app
        self.endpoints = frozenset(endpoints)

    def serves(self, environ) -> bool:
        adapter = self.app.url_map.bind_to_environ(environ)
        try:
            endpoint, _ = adapter.match(method=environ.get("REQUEST_METHOD", "GET"))
        except HTTPException:  # NotFound, MethodNotAllowed, RequestRedirect
            return False
        return endpoint in self.endpoints

    def __call__(self, environ, start_response):
        if environ.get("PATH_INFO") == HEALTH_PATH:
            return _json(start_response, "200 OK", {"status": "ok", "listener": "machine"})
        if not self.serves(environ):
            return _json(start_response, "404 NOT FOUND", {"error": "not_found"})
        return self.app(environ, start_response)


def public_port() -> int:
    """The port of the public listener: PORT from the environment (production
    exports 17801), else config.PORT, as server.py reads it."""
    import config
    return int(os.environ.get("PORT", str(config.PORT)))


def child_environment(base: Optional[dict] = None) -> dict:
    """The environment of a service this process starts (ComfyUI, the voice
    worker): where the DevServer answers, and where its machine listener does.
    A value the environment already carries is kept."""
    import config
    env = dict(os.environ if base is None else base)
    env.setdefault("AI4ARTSED_DEVSERVER_URL", f"http://127.0.0.1:{public_port()}")
    env.setdefault("AI4ARTSED_MACHINE_URL", f"http://{MACHINE_HOST}:{config.MACHINE_PORT}")
    return env


class MachineListener:
    """A running machine listener: its port, its URL, and the way to stop it."""

    def __init__(self, server, thread: threading.Thread):
        self.server = server
        self.thread = thread
        self.port = server.effective_port
        self.url = f"http://{MACHINE_HOST}:{self.port}"

    def stop(self, timeout: float = 10) -> None:
        """Close every channel and the listener on the loop's own thread (the
        trigger is Waitress's way into it), then end the worker threads."""
        from waitress import wasyncore
        server = self.server
        server.trigger.pull_trigger(lambda: wasyncore.close_all(server._map, ignore_all=True))
        self.thread.join(timeout=timeout)
        server.task_dispatcher.shutdown(cancel_pending=True, timeout=timeout)


def start_machine_listener(app, port: Optional[int] = None,
                           threads: Optional[int] = None) -> MachineListener:
    """Start the machine listener for `app` on a daemon thread of this process.

    `port` defaults to config.MACHINE_PORT (0 takes a free one), `threads` to
    config.MACHINE_THREADS. Raises where the port cannot be bound; server.py
    says so and keeps the public listener.
    """
    import config
    from waitress.server import create_server

    server = create_server(
        MachineOnly(app),
        host=MACHINE_HOST,
        port=config.MACHINE_PORT if port is None else port,
        threads=threads or config.MACHINE_THREADS,
        url_scheme="http",
        channel_timeout=CHANNEL_TIMEOUT_S,
        ident=None,
    )
    thread = threading.Thread(target=server.run, name="machine-listener", daemon=True)
    thread.start()
    listener = MachineListener(server, thread)
    logger.info("[MACHINE-LISTENER] serving the machine routes on %s with %d threads",
                listener.url, server.adj.threads)
    return listener
