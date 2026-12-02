"""The model comparison in a real browser under seminar conditions (UCD-615 Stage 0).

Two findings of the seminar of 2026-11 are reproduced here in Chromium, on the
built frontend (`public/ai4artsed-frontend/dist`). Each test was a strict
xfail that failed on the code of Stage 0 for the reason it names; the stage
that fixes the finding removes the marker. (b) lost it with Stage 2
(2026-12-01), (a) with Stage 3 (2026-12-02).

(a) A picture that does not arrive at the first attempt never arrives.
    `MediaOutputBox` fetches once after the `<img>` fails; when that fetch,
    too, answers 503 (here after 1.2 s, with `Retry-After: 1`), the card shows
    "This picture did not arrive: HTTP 503: …" for good, although the third
    attempt would get the picture. Measured on 2026-12-01: every card holds
    40 px while the fetch runs and 59 px with the failure line afterwards, so
    the card does not collapse in this layout; it does not recover.
    Since Stage 3 the card loads a picture that answered 503 again, at most
    twice more, after the wait the server names in `Retry-After` (held to
    250..3000 ms), and says meanwhile in a line that it loads it.

(b) Leaving the comparison leaves its generation streams open (S13).
    `useGenerationStream` does not close its EventSource on unmount, by
    design (comment in `onUnmounted`: closing would reach the backend as a
    client disconnect and stop the run). Three models, three streams: after a
    router navigation away from the instrument the server still holds all
    three. The selection of models cannot change during a run (`ChipSelect`
    carries `:disabled="isGenerating"`), so the unmount is the one path left.
    Since Stage 2 the comparison views pass a signal to
    `executeWithStreaming` and abort it on unmount and when a model leaves the
    selection; the default for every other caller is unchanged.

The page talks to a mock API only: no DevServer, no ComfyUI, no GPU service,
no provider is reached. Nothing is installed: the system Chromium
(`/usr/bin/chromium-browser`) is driven by the Playwright already in the
frontend's `node_modules`, through `browser_seminar_resilience.mjs`. The tests
skip where either is missing. They run against `dist/` as it is; after a
change under `src/` rebuild it (`npm run build`) or the test measures the old
code.
"""

import collections
import json
import mimetypes
import os
import shutil
import signal
import struct
import subprocess
import threading
import time
import zlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
FRONTEND = REPO / "public" / "ai4artsed-frontend"
DIST = FRONTEND / "dist"
CHROMIUM = Path("/usr/bin/chromium-browser")
PLAYWRIGHT = FRONTEND / "node_modules" / "playwright" / "package.json"
HELPER = Path(__file__).with_name("browser_seminar_resilience.mjs")
NODE = shutil.which("node")
HELPER_TIMEOUT_S = 60
CARD_COLLAPSED_PX = 4

pytestmark = pytest.mark.skipif(
    not CHROMIUM.is_file() or not PLAYWRIGHT.is_file() or NODE is None,
    reason="needs /usr/bin/chromium-browser and the frontend's node_modules/playwright (with node)",
)

USER = {"id": 7, "username": None, "display_name": "Platz 1", "role": "participant"}


def _png(width=64, height=48):
    raw = b"".join(b"\x00" + b"\x80\x40\x20" * width for _ in range(height))

    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)

    return (b"\x89PNG\r\n\x1a\n"
            + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(raw))
            + chunk(b"IEND", b""))


PNG = _png()


class SeminarFrontend:
    """The built frontend with the API the model comparison needs, mocked.

    `/api/auth/me` signs a participant in, the Stage 2 gate and the Commons
    lookup answer at once, and every generation names a picture of its own.
    mode "image":  a picture answers 503 at once, then 503 after 1.2 s with
                   `Retry-After: 1`, then 200 image/png.
    mode "orphan": a generation stream stays open with a heartbeat every
                   0.25 s; `/__harness/streams` counts the streams the server
                   holds, and a stream counts as closed at the first write the
                   socket refuses.
    """

    def __init__(self, mode):
        self.mode = mode
        self.lock = threading.Lock()
        self.stop = threading.Event()
        self.picture_hits = collections.Counter()
        self.runs = 0
        self.open_streams = 0
        self.opened_streams = 0
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), self._handler())
        self.server.daemon_threads = True
        self.url = f"http://127.0.0.1:{self.server.server_address[1]}"
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)

    def __enter__(self):
        self.thread.start()
        return self

    def __exit__(self, *exc):
        self.stop.set()
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=5)

    def _handler(self):
        mock = self

        class Handler(BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"

            def log_message(self, *args):
                pass

            def send(self, status, body, ctype="application/json", extra=()):
                if not isinstance(body, bytes):
                    body = json.dumps(body).encode()
                self.send_response(status)
                self.send_header("Content-Type", ctype)
                self.send_header("Cache-Control", "no-store")
                for key, value in extra:
                    self.send_header(key, value)
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def open_sse(self):
                self.send_response(200)
                self.send_header("Content-Type", "text/event-stream")
                self.send_header("Cache-Control", "no-cache")
                self.send_header("Connection", "close")
                self.end_headers()
                self.close_connection = True

            def frame(self, event, data):
                self.wfile.write(f"event: {event}\ndata: {json.dumps(data)}\n\n".encode())
                self.wfile.flush()

            def do_GET(self):
                self.route()

            def do_POST(self):
                self.route()

            def route(self):
                path = self.path.split("?", 1)[0]
                length = int(self.headers.get("Content-Length") or 0)
                body = self.rfile.read(length) if length else b""
                if path == "/__harness/streams":
                    with mock.lock:
                        return self.send(200, {"open": mock.open_streams, "opened": mock.opened_streams})
                if path.startswith("/api/"):
                    return self.api(path, body)
                file = DIST / path.lstrip("/")
                if not file.is_file():
                    file = DIST / "index.html"
                self.send(200, file.read_bytes(), mimetypes.guess_type(file.name)[0] or "application/octet-stream")

            def api(self, path, body):
                if path == "/api/auth/me":
                    return self.send(200, {"user": USER, "terms_accepted": True})
                if path == "/api/schema/pipeline/stage2":
                    text = json.loads(body or b"{}").get("input_text", "")
                    self.open_sse()
                    return self.frame("complete", {"http_status": 200,
                                                   "body": {"success": True, "interception_result": text}})
                if path == "/api/commons/lookup":
                    self.open_sse()
                    return self.frame("complete", {"http_status": 200,
                                                   "body": {"state": "nothing_found", "images": []}})
                if path == "/api/schema/pipeline/generation":
                    return self.generation()
                if path.startswith("/api/media/image/"):
                    return self.picture(path)
                return self.send(404, {"error": "not mocked"})

            def generation(self):
                with mock.lock:
                    mock.runs += 1
                    run = f"run_{mock.runs}"
                self.open_sse()
                self.frame("connected", {})
                if mock.mode == "image":
                    return self.frame("complete", {"run_id": run, "media_output": {
                        "url": f"/api/media/image/{run}", "media_type": "image"}})
                with mock.lock:
                    mock.open_streams += 1
                    mock.opened_streams += 1
                try:
                    while not mock.stop.is_set():
                        self.wfile.write(b": heartbeat\n\n")
                        self.wfile.flush()
                        mock.stop.wait(0.25)
                except OSError:
                    pass
                finally:
                    with mock.lock:
                        mock.open_streams -= 1

            def picture(self, path):
                with mock.lock:
                    mock.picture_hits[path] += 1
                    hit = mock.picture_hits[path]
                if hit == 1:
                    return self.send(503, {"error": "busy"})
                if hit == 2:
                    time.sleep(1.2)
                    return self.send(503, {"error": "busy"}, extra=[("Retry-After", "1")])
                return self.send(200, PNG, "image/png")

        return Handler


def _drive(frontend, scenario):
    """Run the helper against `frontend` and return its measurement.

    A failure of the procedure (exit status, timeout, no JSON) raises
    RuntimeError, never AssertionError: an AssertionError is a finding about
    the page, a RuntimeError a measurement that did not take place.
    """
    if not (DIST / "index.html").is_file():
        raise RuntimeError(f"{DIST}/index.html is missing: build the frontend first (npm run build)")
    proc = subprocess.Popen(
        [NODE, str(HELPER), str(FRONTEND), frontend.url, scenario, str(CHROMIUM)],
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, start_new_session=True,
    )
    try:
        out, err = proc.communicate(timeout=HELPER_TIMEOUT_S)
    except subprocess.TimeoutExpired:
        os.killpg(proc.pid, signal.SIGKILL)
        proc.communicate()
        raise RuntimeError(f"the browser helper did not finish within {HELPER_TIMEOUT_S} s")
    if proc.returncode != 0:
        raise RuntimeError(f"the browser helper failed ({proc.returncode}): {err.strip()[-2000:]}")
    return json.loads(out.strip().splitlines()[-1])


def test_a_picture_that_answers_503_twice_arrives_at_the_third_attempt():
    with SeminarFrontend("image") as frontend:
        samples = _drive(frontend, "image")["samples"]
        hits = dict(frontend.picture_hits)

    measured = [cards for _, cards in samples if cards]
    if not measured or len(measured[-1]) != 3 or len(hits) != 3:
        raise RuntimeError(f"the comparison did not put three pictures on the page: {samples[-1:]}, hits {hits}")

    heights = [h for cards in measured for h, _, _ in cards if h is not None]
    assert min(heights) > CARD_COLLAPSED_PX, f"a card collapsed to {min(heights)} px"
    last = measured[-1]
    assert all(w and w > 0 and failure is None for _, w, failure in last), (
        f"after {samples[-1][0]} ms the cards still show {last} "
        f"(height, naturalWidth, failure line); picture requests per card {sorted(hits.values())}"
    )


def test_leaving_the_comparison_closes_its_generation_streams():
    with SeminarFrontend("orphan") as frontend:
        result = _drive(frontend, "orphan")

    if result["path"] != "/impressum" or result["before"]["opened"] != 3:
        raise RuntimeError(f"the comparison was not left with three streams open: {result}")
    if result["control"]["open"] != 0:
        raise RuntimeError(f"the mock server does not see a closed stream even after a page unload: {result}")
    assert result["after"]["open"] == 0, (
        f"{result['after']['open']} of 3 generation streams still open "
        f"{result['timeline'][-1][0]} ms after the comparison unmounted (timeline {result['timeline']})"
    )
