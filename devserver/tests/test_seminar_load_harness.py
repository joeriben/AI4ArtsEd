"""
A course of twenty-five places on the real server (UCD-615 Stage 0).

The DevServer runs here as it runs in a seminar: `create_app()` behind the
two Waitress listeners of server.py on 127.0.0.1, the public one with its
thread count (config.THREADS) and the machine listener with its own
(config.MACHINE_THREADS), the lab database the suite binds in conftest.py, run
folders in a temporary directory, and ComfyUI as a threaded mock on a port of
its own. Twenty-five places sign in with their codes over HTTP, and their
browsers hold chat streams open the way the chat overlay, the compare views and
the platform voice do (`POST /api/chat/stream`). The model behind those streams
is replaced by a turn that waits until the test releases it, so a stream stays
open as long as the test needs it and costs nothing else.

Four findings of the seminar are reproduced; each assertion that a later
stage of UCD-615 was to make true was marked xfail(strict=True), so the day it
held the test reported XPASS and the mark had to go. The marks of a) and b)
went with Stage 1, those of c) and d) with Stage 2 (both 2026-12-01):

  a) Stage 1: every open stream pins a connection to lab.db until it ends
     (`SessionLocal` is removed at app-context teardown, which a streamed
     response reaches only at its end); `/api/auth/csrf` answers a signed-in
     place 401 as soon as the database does not answer.
  b) Stage 1: a request while the course is closed takes `place_id` and
     `place_code` out of the place's cookie for good, so reopening the course
     does not bring the place back; `save_chat_history` truncates the file and
     writes it in place, so a reader in between finds no JSON.
  c) Stage 2: `ModelAvailabilityService.check_all_configs()` asked a ComfyUI
     that fails or sends no byte for `/object_info` once per config, because
     only a success was cached. A failure is now cached for a short window,
     and concurrent checks share one request.
  d) Stage 2: the calls this machine makes to itself (GPU gate heartbeat and
     release, `/api/chat/proxy`) queued behind the browser streams on the same
     listener threads; they now have the machine listener
     (my_app/utils/machine_listener.py). The per-seat LLM limit and the GPU
     gate's waiting queue were smaller than five runs for each of twenty-five
     places; they now hold them.

The holds are short by default (2 s); SEMINAR_HOLD_S sets them, from 1.5 up to
60 seconds, for a longer soak:

    SEMINAR_HOLD_S=30 venv/bin/python -m pytest devserver/tests/test_seminar_load_harness.py -v

Every server, socket and patched hook is taken down in a `finally`, also when
an assertion fails, so no test leaves a thread or a port behind.
"""
import asyncio
import collections
import concurrent.futures
import datetime as _dt
import json
import os
import select
import socket
import sqlite3
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest
import requests
from sqlalchemy import event

import config
from lab_sign_in import TEST_CSRF_TOKEN, sign_in_as
from my_app.lab import models as M
from my_app.lab.auth_service import CSRF_HEADER
from my_app.lab.db import Base, SessionLocal, engine
from my_app.lab.place_codes import issue_code

SEATS = 25
RUNS_PER_SEAT = 5
HOLD_S = min(max(float(os.environ.get("SEMINAR_HOLD_S", "2.0")), 1.5), 60.0)
MACHINE_ANSWER_S = 1.0
REQUEST_TIMEOUT_S = 15.0
NO_LEASE = "seminar-harness-no-such-lease"

# The calls this machine makes to its own DevServer while a seminar runs:
# the GPU gate's heartbeat and release (ComfyUI nodes, the GPU service,
# subprocesses) and the chat proxy (ComfyUI's own language-model node). Each
# one is sent as it costs least: a lease nobody holds, a proxy call without a
# message, so the time measured is the server's, not a model's.
MACHINE_CALLS = (
    ("/api/gate/lease/heartbeat", {"token": NO_LEASE}, 404),
    ("/api/gate/lease/release", {"token": NO_LEASE}, 200),
    ("/api/chat/proxy", {}, 400),
)


# ---------------------------------------------------------------------------
# ComfyUI, as the test tells it to answer
# ---------------------------------------------------------------------------

class MockComfyUI:
    """ComfyUI on a port of its own, answering every request in one of three
    ways: `ok` (200 with an empty node list), `error` (HTTP 500), or `silent`
    (the connection is accepted and the request read, no byte goes back, and
    the connection is dropped after `silent_s`). `calls` counts the requests
    by path."""

    def __init__(self, mode="ok", silent_s=0.1):
        self.mode = mode
        self.silent_s = silent_s
        self.calls = collections.Counter()
        self._lock = threading.Lock()
        self._stop = threading.Event()
        mock = self

        class Handler(BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"

            def log_message(self, *_args):
                pass

            def do_GET(self):
                mock._answer(self)

            do_POST = do_GET

        self._server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self._server.daemon_threads = True
        self.url = f"http://127.0.0.1:{self._server.server_address[1]}"
        self._thread = threading.Thread(target=self._server.serve_forever,
                                        kwargs={"poll_interval": 0.05},
                                        name="mock-comfyui", daemon=True)

    def _answer(self, handler):
        with self._lock:
            self.calls[handler.path.split("?", 1)[0]] += 1
        if self.mode == "silent":
            self._stop.wait(self.silent_s)
            handler.close_connection = True
            return
        status = 500 if self.mode == "error" else 200
        body = b'{"error": "mock ComfyUI"}' if status == 500 else b"{}"
        handler.send_response(status)
        handler.send_header("Content-Type", "application/json")
        handler.send_header("Content-Length", str(len(body)))
        handler.end_headers()
        handler.wfile.write(body)

    def __enter__(self):
        self._thread.start()
        return self

    def __exit__(self, *_exc):
        self._stop.set()
        self._server.shutdown()
        self._server.server_close()
        self._thread.join(timeout=5)


# ---------------------------------------------------------------------------
# The server
# ---------------------------------------------------------------------------

class LiveServer:
    """`app` behind the two listeners of server.py, each on an ephemeral port
    of 127.0.0.1: the public one with the thread count (or `threads`),
    connection limit and channel timeout of server.py, and the machine
    listener (my_app/utils/machine_listener.py) with its own threads.
    `url` is the public listener, `machine_url` the machine listener."""

    def __init__(self, app, threads=None):
        from waitress.server import create_server
        from my_app.utils.machine_listener import start_machine_listener
        self.threads = threads or config.THREADS
        self._server = create_server(app, host="127.0.0.1", port=0,
                                     threads=self.threads,
                                     connection_limit=config.CONNECTION_LIMIT,
                                     channel_timeout=600, ident=None, url_scheme="http")
        self.port = self._server.effective_port
        self.url = f"http://127.0.0.1:{self.port}"
        self._thread = threading.Thread(target=self._server.run,
                                        name="seminar-waitress", daemon=True)
        self._thread.start()
        try:
            self.machine = start_machine_listener(app, port=0)
        except BaseException:
            self._stop_public()
            raise
        self.machine_url = self.machine.url

    def _stop_public(self):
        """Close every channel and the listener on the loop's own thread (the
        trigger is Waitress's way into it), then end the worker threads."""
        from waitress import wasyncore
        server = self._server
        server.trigger.pull_trigger(lambda: wasyncore.close_all(server._map, ignore_all=True))
        self._thread.join(timeout=10)
        server.task_dispatcher.shutdown(cancel_pending=True, timeout=10)

    def stop(self):
        try:
            self._stop_public()
        finally:
            self.machine.stop()
        assert not self._thread.is_alive(), "the Waitress loop did not end"
        assert not self.machine.thread.is_alive(), "the machine listener's loop did not end"


@pytest.fixture(scope="module")
def app():
    """The whole app, once for the module. The sweep of ComfyUI's history that
    create_app starts would reach the ComfyUI of this machine; it stays off."""
    with pytest.MonkeyPatch.context() as mp:
        from my_app.services import llm_client
        mp.setattr(llm_client, "forget_left_prompts_in_background", lambda: None)
        from my_app import create_app
        yield create_app()


@pytest.fixture(autouse=True)
def clean_schema():
    SessionLocal.remove()
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield
    SessionLocal.remove()


@pytest.fixture
def live(app):
    server = LiveServer(app)
    try:
        yield server
    finally:
        server.stop()


# The public listener of the test that holds every one of its threads has this
# many, so that holding all of them takes 16 streams instead of config.THREADS.
# The machine listener keeps its own count (config.MACHINE_THREADS).
NARROW_THREADS = 16


@pytest.fixture
def narrow_live(app):
    server = LiveServer(app, threads=NARROW_THREADS)
    try:
        yield server
    finally:
        server.stop()


@pytest.fixture
def sensorless_gate(monkeypatch):
    """A GPU gate without a card behind it, in place of the one the routes
    would build against this machine's driver."""
    from my_app.routes import gpu_gate_routes
    from my_app.services.gpu_gate import GpuGate

    class NoCard:
        configured = False
        why = "seminar harness: no card"

        def free_mb(self):
            return None

        def name(self):
            return "no card"

        def read(self):
            return None

    gate = GpuGate(sensor=NoCard())
    monkeypatch.setattr(gpu_gate_routes, "get_gpu_gate", lambda: gate)
    return gate


# ---------------------------------------------------------------------------
# The course and its places
# ---------------------------------------------------------------------------

def _now():
    return _dt.datetime.now(_dt.timezone.utc)


def open_course(seats=SEATS):
    """A course with an approved date running now, its leader, and `seats`
    places with their codes. Returns (course_id, leader_id, codes)."""
    db = SessionLocal()
    try:
        course = M.Course(name="seminar")
        db.add(course)
        db.flush()
        db.add(M.CourseDate(course_id=course.id, starts_at=_now() - _dt.timedelta(minutes=1),
                            ends_at=_now() + _dt.timedelta(hours=1),
                            state=M.CourseDateState.approved))
        leader = M.User(username="seminar-leader", display_name="seminar-leader",
                        role=M.Role.educator, password_hash="!", is_active=True)
        db.add(leader)
        db.flush()
        db.add(M.CourseEducator(course_id=course.id, user_id=leader.id,
                                role_in_course=M.CourseRole.owner))
        codes = []
        for number in range(1, seats + 1):
            # A place has no account (UCD-615 Stage 1).
            place = M.CourseMembership(course_id=course.id, place_number=number)
            db.add(place)
            db.flush()
            codes.append(issue_code(db, place))
        db.commit()
        return course.id, leader.id, codes
    finally:
        SessionLocal.remove()


def reopen_course(course_id):
    """A new approved date running now, as the admin's approval leaves it."""
    db = SessionLocal()
    try:
        db.add(M.CourseDate(course_id=course_id, starts_at=_now() - _dt.timedelta(minutes=1),
                            ends_at=_now() + _dt.timedelta(hours=1),
                            state=M.CourseDateState.approved))
        db.commit()
    finally:
        SessionLocal.remove()


class Seat:
    """One browser at one place: signed in with its code over HTTP, holding
    the token against cross-site requests that `/api/auth/csrf` gave it."""

    def __init__(self, base, code):
        self.base = base
        self.http = requests.Session()
        r = self.http.post(f"{base}/api/auth/participant-login", json={"code": code},
                           timeout=REQUEST_TIMEOUT_S)
        assert r.status_code == 200, (r.status_code, r.text[:300])
        r = self.http.get(f"{base}/api/auth/csrf", timeout=REQUEST_TIMEOUT_S)
        assert r.status_code == 200, (r.status_code, r.text[:300])
        self.csrf = r.json()["csrf_token"]

    def cookie_header(self):
        return "; ".join(f"{c.name}={c.value}" for c in self.http.cookies)

    def get(self, path):
        return self.http.get(f"{self.base}{path}", timeout=REQUEST_TIMEOUT_S)

    def close(self):
        self.http.close()


def seat_everyone(live, codes):
    with ThreadPoolExecutor(max_workers=len(codes)) as pool:
        return list(pool.map(lambda code: Seat(live.url, code), codes))


def on_every_seat(seats, fn):
    with ThreadPoolExecutor(max_workers=len(seats)) as pool:
        return list(pool.map(fn, seats))


def leader_session(app, base, leader_id):
    """The course leader's browser: the session the sign-in page leaves,
    signed with the app's key and carried as its cookie."""
    session = {}
    try:
        sign_in_as(session, leader_id)
    finally:
        SessionLocal.remove()
    http = requests.Session()
    http.cookies.set(app.config.get("SESSION_COOKIE_NAME", "session"),
                     app.session_interface.get_signing_serializer(app).dumps(session))
    http.headers[CSRF_HEADER] = TEST_CSRF_TOKEN
    return http


def cookie_of(app, seat):
    """What a place's session cookie holds, read with the app's key."""
    name = app.config.get("SESSION_COOKIE_NAME", "session")
    value = seat.http.cookies.get(name)
    if value is None:
        return {}
    return app.session_interface.get_signing_serializer(app).loads(value)


# ---------------------------------------------------------------------------
# Streams the browsers hold open
# ---------------------------------------------------------------------------

@contextmanager
def parked_streams(live, seats, count, monkeypatch):
    """`count` chat streams of the places' browsers, open at once (the places
    taken in turn), each holding one listener thread until the block ends.
    Yields the moment the last of them had its first frame."""
    from my_app.routes import chat_routes
    release = threading.Event()

    def parked_turn(data, level=None):
        yield {"type": "status", "status": "parked by the seminar harness"}
        release.wait(HOLD_S + 60)
        yield {"type": "done", "reply": ""}

    monkeypatch.setattr(chat_routes, "_chat_events", parked_turn)
    socks = []
    try:
        body = json.dumps({"message": "seminar harness"}).encode()
        for n in range(count):
            seat = seats[n % len(seats)]
            s = socket.create_connection(("127.0.0.1", live.port), timeout=REQUEST_TIMEOUT_S)
            socks.append(s)
            s.sendall((
                "POST /api/chat/stream HTTP/1.1\r\n"
                f"Host: 127.0.0.1:{live.port}\r\n"
                "Content-Type: application/json\r\n"
                "Accept: text/event-stream\r\n"
                "Connection: close\r\n"
                f"{CSRF_HEADER}: {seat.csrf}\r\n"
                f"Cookie: {seat.cookie_header()}\r\n"
                f"Content-Length: {len(body)}\r\n\r\n").encode() + body)
        first = _first_bytes(socks, time.monotonic() + REQUEST_TIMEOUT_S)
        silent = [i for i, s in enumerate(socks) if s not in first]
        assert not silent, f"{len(silent)} of {count} streams sent nothing in {REQUEST_TIMEOUT_S} s"
        refused = [first[s][:120] for s in socks if not first[s].startswith(b"HTTP/1.1 200")]
        assert not refused, f"{len(refused)} of {count} streams refused: {refused[:3]}"
        yield time.monotonic()
    finally:
        release.set()
        _drain(socks, time.monotonic() + 10)
        for s in socks:
            s.close()


def _first_bytes(socks, deadline):
    pending, got = set(socks), {}
    while pending and time.monotonic() < deadline:
        ready, _, _ = select.select(list(pending), [], [], 0.1)
        for s in ready:
            got[s] = s.recv(65536)
            pending.discard(s)
    return got


def _drain(socks, deadline):
    """Read every stream to its end (Connection: close ends it with EOF)."""
    open_ = {s for s in socks if s.fileno() != -1}
    while open_ and time.monotonic() < deadline:
        ready, _, _ = select.select(list(open_), [], [], 0.1)
        for s in ready:
            try:
                if not s.recv(65536):
                    open_.discard(s)
            except OSError:
                open_.discard(s)


# ---------------------------------------------------------------------------
# The lab database, seen from outside
# ---------------------------------------------------------------------------

def lab_db_handles():
    """How many file descriptors of this process point at lab.db."""
    target = os.path.realpath(engine.url.database)
    count = 0
    for fd in os.listdir("/proc/self/fd"):
        try:
            if os.readlink(f"/proc/self/fd/{fd}") == target:
                count += 1
        except OSError:
            pass
    return count


@contextmanager
def lab_db_failing(cause):
    """Every new connection to lab.db fails with `cause`, as SQLite reports
    it when the process has run out of file handles ("unable to open database
    file") or a writer holds the file past the busy timeout ("database is
    locked")."""
    def refuse(*_args):
        raise sqlite3.OperationalError(cause)

    event.listen(engine, "do_connect", refuse)
    try:
        yield
    finally:
        event.remove(engine, "do_connect", refuse)


needs_proc = pytest.mark.skipif(not os.path.isdir("/proc/self/fd"),
                                reason="needs /proc/self/fd to see the process's file handles")


# ===========================================================================
# a) The lab database while streams are open (Stage 1)
# ===========================================================================

@needs_proc
def test_open_streams_pin_no_lab_db_handle(live, monkeypatch):
    _course_id, _leader, codes = open_course()
    seats = seat_everyone(live, codes)
    try:
        before = lab_db_handles()
        samples = []
        with parked_streams(live, seats, SEATS, monkeypatch) as opened:
            while time.monotonic() - opened < HOLD_S:
                samples.append(lab_db_handles())
                time.sleep(0.25)
        pinned = max(samples) - before
        assert pinned == 0, (f"{pinned} lab.db handles held while {SEATS} streams were open "
                             f"(before: {before}, samples: {samples})")
    finally:
        for seat in seats:
            seat.close()


@needs_proc
def test_streams_give_their_lab_db_handles_back_when_they_end(live, monkeypatch):
    _course_id, _leader, codes = open_course()
    seats = seat_everyone(live, codes)
    try:
        before = lab_db_handles()
        with parked_streams(live, seats, SEATS, monkeypatch):
            pass
        deadline = time.monotonic() + 5
        while lab_db_handles() > before and time.monotonic() < deadline:
            time.sleep(0.05)
        assert lab_db_handles() <= before
    finally:
        for seat in seats:
            seat.close()


@pytest.mark.parametrize("cause", ["unable to open database file", "database is locked"])
def test_me_answers_no_500_while_the_lab_db_fails(live, monkeypatch, cause):
    _course_id, _leader, codes = open_course()
    seats = seat_everyone(live, codes)
    try:
        with parked_streams(live, seats, SEATS, monkeypatch), lab_db_failing(cause):
            statuses = on_every_seat(seats, lambda s: s.get("/api/auth/me").status_code)
        assert 500 not in statuses, statuses
    finally:
        for seat in seats:
            seat.close()


@pytest.mark.parametrize("cause", ["unable to open database file", "database is locked"])
def test_csrf_answers_no_401_to_a_signed_in_place_while_the_lab_db_fails(live, monkeypatch, cause):
    _course_id, _leader, codes = open_course()
    seats = seat_everyone(live, codes)
    try:
        with parked_streams(live, seats, SEATS, monkeypatch), lab_db_failing(cause):
            answers = on_every_seat(seats, lambda s: s.get("/api/auth/csrf"))
        refused = [(r.status_code, r.text[:80]) for r in answers if r.status_code == 401]
        assert not refused, f"{len(refused)} of {SEATS} places refused: {refused[:2]}"
    finally:
        for seat in seats:
            seat.close()


# ===========================================================================
# b) Closing and reopening a course; the chat history (Stage 1)
# ===========================================================================

def test_a_place_returns_when_its_course_is_reopened(app, live):
    course_id, leader_id, codes = open_course()
    seats = seat_everyone(live, codes)
    leader = leader_session(app, live.url, leader_id)
    try:
        r = leader.delete(f"{live.url}/api/courses/{course_id}/access", timeout=REQUEST_TIMEOUT_S)
        assert r.status_code == 200, (r.status_code, r.text[:300])

        # Every browser asks once while the course is closed, as the page does.
        on_every_seat(seats, lambda s: s.get("/api/auth/me"))
        kept = [cookie_of(app, s) for s in seats]

        reopen_course(course_id)
        back = on_every_seat(seats, lambda s: s.get("/api/auth/me").json())

        wiped = [n for n, c in enumerate(kept, 1) if "place_id" not in c or "place_code" not in c]
        gone = [n for n, b in enumerate(back, 1) if not b.get("user")]
        assert not wiped and not gone, (
            f"place keys taken out of {len(wiped)} of {SEATS} cookies while closed; "
            f"{len(gone)} of {SEATS} places signed out after the reopening")
    finally:
        leader.close()
        for seat in seats:
            seat.close()


def _messages(seat, count):
    return [{"role": "user" if i % 2 == 0 else "assistant",
             "content": f"place {seat}, message {i}: " + "Bildbeschreibung · " * 60}
            for i in range(count)]


class _HeldMessage(dict):
    """A message whose writing waits for the test. json.dump asks a dict for
    its items() as it writes it, so the writer stands still in the middle of
    the save while the test reads the file."""

    def __init__(self, reached, go, **message):
        super().__init__(**message)
        self._reached, self._go = reached, go

    def items(self):
        self._reached.set()
        self._go.wait(10)
        return super().items()


def test_the_chat_history_is_json_at_every_moment_of_concurrent_saves(tmp_path, monkeypatch):
    from my_app.routes import chat_routes
    from my_app.services import pipeline_recorder
    monkeypatch.setattr(chat_routes, "JSON_STORAGE_DIR", tmp_path)
    monkeypatch.setattr(pipeline_recorder, "_active_recorders", {})
    run_id = "run_seminar_chat_history"
    recorder = pipeline_recorder.get_recorder(run_id, config_name="seminar_chat",
                                              safety_level="kids", base_path=tmp_path)
    path = recorder.run_folder / "chat_history.json"
    chat_routes.save_chat_history(run_id, _messages(0, 1))
    assert json.loads(path.read_bytes()) == _messages(0, 1)

    torn = []
    stop_reading = threading.Event()

    def reader():
        while not stop_reading.is_set():
            data = path.read_bytes()
            try:
                json.loads(data)
            except ValueError:
                torn.append(len(data))

    # Twenty-five places save at once, each a history of a different length.
    histories = [_messages(seat, seat + 1) for seat in range(SEATS)]
    start = threading.Barrier(SEATS)

    def save(history):
        start.wait()
        chat_routes.save_chat_history(run_id, history)

    watcher = threading.Thread(target=reader, daemon=True)
    watcher.start()
    try:
        with ThreadPoolExecutor(max_workers=SEATS) as pool:
            list(pool.map(save, histories))
    finally:
        stop_reading.set()
        watcher.join(timeout=5)
    try:
        final = json.loads(path.read_bytes())
    except ValueError:
        final = None

    # One save held in the middle of its write: what does a reader find?
    reached, go = threading.Event(), threading.Event()
    held = _messages(99, 2)[:1] + [_HeldMessage(reached, go, role="assistant", content="held")]
    writer = threading.Thread(target=chat_routes.save_chat_history, args=(run_id, held), daemon=True)
    writer.start()
    try:
        middle = None
        if reached.wait(5):
            data = path.read_bytes()
            try:
                json.loads(data)
                middle = "json"
            except ValueError:
                middle = f"{len(data)} bytes, no JSON"
    finally:
        go.set()
        writer.join(timeout=5)

    assert not torn and final in histories and middle in (None, "json"), (
        f"torn reads during the concurrent saves: {len(torn)}; "
        f"file after them: {'JSON of one save' if final in histories else final!r:.80}; "
        f"file in the middle of a save: {middle}")


# ===========================================================================
# c) /object_info against a failing or silent ComfyUI (Stage 2)
# ===========================================================================

@pytest.fixture
def availability(monkeypatch):
    """The availability check with empty caches, pointed at whichever mock
    the test sets as config.COMFYUI_URL; no provider account is asked and no
    ComfyUI is started."""
    from my_app.services import provider_account
    from my_app.services.comfyui_manager import get_comfyui_manager
    from my_app.services.model_availability_service import ModelAvailabilityService as S
    monkeypatch.setattr(S, "_cache", dict(S._cache, comfyui_models=None, timestamp=None,
                                          last_reachable=False, failed_at=None, failure=None))
    monkeypatch.setattr(S, "_gpu_cache", {k: None for k in S._gpu_cache} | {"ttl_seconds": 300})
    monkeypatch.setattr(provider_account, "usable", lambda _name: True)
    monkeypatch.setattr(get_comfyui_manager(), "_auto_start_enabled", False)

    def two_checks(comfyui):
        monkeypatch.setattr(config, "COMFYUI_URL", comfyui.url)
        for _ in range(2):
            asyncio.run(S().check_all_configs())
        return comfyui.calls["/object_info"]

    return two_checks


def test_a_healthy_comfyui_is_asked_for_object_info_once_per_window(availability):
    with MockComfyUI("ok") as comfyui:
        assert availability(comfyui) == 1


# Requests one ask puts to the mock. aiohttp sends an idempotent request once
# more when the server drops the connection without an answer (aiohttp 3.12,
# client.py `retry_persistent_connection`; RFC 9112 section 9.3.1.1), so one
# ask of a `silent` ComfyUI arrives as two requests, and a second ask as four.
REQUESTS_PER_ASK = {"error": 1, "silent": 2}


@pytest.mark.parametrize("mode", ["error", "silent"])
def test_a_failing_comfyui_is_asked_for_object_info_once_per_window(availability, mode):
    with MockComfyUI(mode) as comfyui:
        asked = availability(comfyui)
    assert asked <= REQUESTS_PER_ASK[mode], (
        f"two availability checks sent a ComfyUI in mode {mode!r} {asked} requests; "
        f"one ask is {REQUESTS_PER_ASK[mode]}")


# ===========================================================================
# d) The listener threads, the seat limit and the GPU queue (Stage 2)
# ===========================================================================

def _machine_calls(base):
    """Each machine call once, sent from this machine without a session.
    Returns [(path, status, seconds)]."""
    def call(spec):
        path, body, _expected = spec
        t0 = time.monotonic()
        r = requests.post(f"{base}{path}", json=body, timeout=HOLD_S + 30)
        return path, r.status_code, time.monotonic() - t0

    with ThreadPoolExecutor(max_workers=len(MACHINE_CALLS)) as pool:
        return list(pool.map(call, MACHINE_CALLS))


def test_machine_calls_answer_at_once_while_listener_threads_remain(live, monkeypatch, sensorless_gate):
    """The public listener still serves the machine routes, for a service that
    was started with the old URL; with threads to spare it answers at once."""
    _course_id, _leader, codes = open_course()
    seats = seat_everyone(live, codes)
    spare = len(MACHINE_CALLS) + 2
    try:
        with parked_streams(live, seats, live.threads - spare, monkeypatch):
            answers = _machine_calls(live.url)
        assert [(p, s) for p, s, _ in answers] == [(p, s) for p, _, s in MACHINE_CALLS]
        slow = [(p, round(t, 2)) for p, _, t in answers if t >= MACHINE_ANSWER_S]
        assert not slow, slow
    finally:
        for seat in seats:
            seat.close()


def test_machine_calls_answer_at_once_while_streams_hold_every_listener_thread(narrow_live, monkeypatch,
                                                                                sensorless_gate):
    live = narrow_live
    _course_id, _leader, codes = open_course()
    seats = seat_everyone(live, codes)
    caller = ThreadPoolExecutor(max_workers=2)
    try:
        with parked_streams(live, seats, live.threads, monkeypatch):
            # The calls go out while every thread of the public listener holds a
            # stream: to the machine listener, and the same calls to the public
            # one as the control. The streams end HOLD_S later, and every call
            # is timed until answered.
            machine = caller.submit(_machine_calls, live.machine_url)
            public = caller.submit(_machine_calls, live.url)
            concurrent.futures.wait([machine, public], timeout=HOLD_S)
        answers = machine.result(timeout=HOLD_S + 30)
        control = public.result(timeout=HOLD_S + 30)
        assert [(p, s) for p, s, _ in answers] == [(p, s) for p, _, s in MACHINE_CALLS]
        slow = [(p, round(t, 2)) for p, _, t in answers if t >= MACHINE_ANSWER_S]
        assert not slow, (f"with {live.threads} streams open, machine calls waited: {slow}")
        # The public listener was in fact full: its calls waited for the streams.
        prompt = [(p, round(t, 2)) for p, _, t in control if t < MACHINE_ANSWER_S]
        assert not prompt, f"the public listener had a free thread: {prompt}"
    finally:
        caller.shutdown(wait=True, cancel_futures=True)
        for seat in seats:
            seat.close()


def test_the_machine_listener_serves_the_machine_routes_alone(live):
    """Every other path is answered 404 before the app sees it; /health is the
    listener's own."""
    health = requests.get(f"{live.machine_url}/health", timeout=REQUEST_TIMEOUT_S)
    assert health.status_code == 200
    assert health.json() == {"status": "ok", "listener": "machine"}
    for path in ("/api/auth/me", "/api/auth/csrf", "/api/schema/pipeline/stage2", "/"):
        r = requests.get(f"{live.machine_url}{path}", timeout=REQUEST_TIMEOUT_S)
        assert r.status_code == 404, (path, r.status_code)


def test_a_seat_may_run_five_language_model_calls_at_once():
    from my_app.services import openai_style_stream
    assert config.LLM_MAX_CONCURRENT_PER_SEAT >= RUNS_PER_SEAT
    assert openai_style_stream.LLM_MAX_CONCURRENT_PER_SEAT >= RUNS_PER_SEAT


def test_the_gpu_gate_queues_five_runs_for_each_of_twenty_five_places(sensorless_gate):
    assert config.GPU_ADMISSION_MAX_WAITERS >= SEATS * RUNS_PER_SEAT
    assert sensorless_gate._max_waiters >= SEATS * RUNS_PER_SEAT
