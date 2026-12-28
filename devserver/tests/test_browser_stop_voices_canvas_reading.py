"""The stop on the three surfaces that had none that reached the work, in a
real browser (UCD-965, 2026-12-28): Voices, a single Canvas run and Image
Understanding with the media table's reader.

Each is opened from the BUILT frontend (`dist/`) against a mock API, in a
left-to-right and a right-to-left language, and its trigger is pressed twice:
the run, and the stop. What the page is asked for:

  Voices     The utterance is asked for as a stream. The stop on one column
             closes that column's stream and no other; the column shows
             neither a refusal nor a player. A run that is left alone ends
             with its player in the column.
  Canvas     While a single run is out, a progress window covers the page.
             The trigger lies ABOVE it, where it stood, and is what a click
             there meets. The stop posts to the run's own cancel route, with
             the session's CSRF token; what had finished is shown, and no
             error.
  Image      The reading is asked for with `stream`. The stop closes the
  Under-     stream of the reader that writes; the finished paragraph stays,
  standing   the readers after it are not asked, and no failure is shown.

No DevServer, no GPU service, no ComfyUI and no model is reached: every path
answers from this file or from the layout harness
(`test_browser_ui_layout_invariants.py`, `LayoutFrontend`). The browser is the
system Chromium, driven by the Playwright in the frontend's `node_modules`
through `browser_stop_voices_canvas_reading.mjs`; the test skips where either
is missing. It runs against `dist/` as it is: rebuild after a change under
`src/` (`npm run build`).

Run: pytest devserver/tests/test_browser_stop_voices_canvas_reading.py -q
"""
import base64
import io
import json
import os
import signal
import subprocess
import sys
import threading
import time
import wave
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))

import test_browser_ui_layout_invariants as layout  # noqa: E402

HELPER = Path(__file__).with_name("browser_stop_voices_canvas_reading.mjs")

pytestmark = layout.pytestmark

LOCALES = ("de", "ar")
VIEWPORT = (1440, 900)
RUN_ID = "run_1766900000000_stoptest"
PARAGRAPH = "A house stands at the edge of a field.\n\n"
TRANSLATED = "a red circle on white ground"
READERS = ("local/ministral3:3b", "local/gemma-4-e4b", "local/qwen3.5:4b")
SYSTEMS = {
    "espeak": {"enabled": True, "engine": {"version": "1.52.0", "sample_rate": 22050, "variants": ["f1", "m1"]}},
    "piper": {"enabled": True, "voices": [{"key": "de_DE-stand-in-low", "language": "de", "region": "DE",
                                           "dataset": "stand-in", "quality": "low", "speakers": []}]},
    "supertonic": {"enabled": True},
    "voxcpm": {"enabled": True},
}
BOARD = {
    "id": "w", "name": "Stop", "type": "canvas_workflow",
    "nodes": [
        {"id": "in", "type": "input", "x": 60, "y": 60, "promptText": "ein roter Kreis"},
        {"id": "tr", "type": "translation", "x": 420, "y": 60, "llmModel": "local/stub"},
        {"id": "seen", "type": "display", "x": 780, "y": 420},
        {"id": "tr2", "type": "translation", "x": 780, "y": 60, "llmModel": "local/stub"},
        {"id": "all", "type": "collector", "x": 1140, "y": 60},
    ],
    "connections": [{"sourceId": "in", "targetId": "tr"}, {"sourceId": "tr", "targetId": "seen"},
                    {"sourceId": "tr", "targetId": "tr2"},
                    {"sourceId": "tr2", "targetId": "all"}],
}
FINISHED = {
    "results": {"in": {"type": "input", "output": "ein roter Kreis", "error": None},
                "tr": {"type": "translation", "output": TRANSLATED, "error": None},
                "seen": {"type": "display", "output": TRANSLATED, "error": None}},
    "collectorOutput": [], "cardMeta": {}, "executionOrder": ["in", "tr", "seen"], "run_id": RUN_ID,
}


def _silence():
    out = io.BytesIO()
    with wave.open(out, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(16000)
        w.writeframes(b"\0\0" * 1600)
    return base64.b64encode(out.getvalue()).decode()


class StopFrontend(layout.LayoutFrontend):
    """The layout harness, plus what the three surfaces ask for.

    `log` holds, in order, what the surfaces asked and what they closed:
    ("asked", name, body) and ("closed", name)."""

    def __init__(self, level):
        super().__init__(level)
        self.log = []
        self.stopped = threading.Event()

    def note(self, *entry):
        with self.lock:
            self.log.append(list(entry))

    def _handler(self):
        base = super()._handler()
        mock = self

        class Handler(base):
            def api(self, path, query, raw_body=b""):
                if path == "/api/__test__/log":
                    with mock.lock:
                        return self.send(200, list(mock.log))
                if path == "/api/__test__/reset":
                    with mock.lock:
                        mock.log.clear()
                        mock.stopped.clear()
                    return self.send(200, {})
                body = {}
                if raw_body[:1] == b"{":
                    body = json.loads(raw_body.decode("utf-8"))

                # Voices
                if path == "/api/speech/status":
                    return self.send(200, {"available": True, "reason": None, "voiced_languages": ["de", "en"],
                                           "unvoiced_languages": [], "fallback_language": "en", "voices": ["F3"],
                                           "default_voice": "F3", "max_chars": 4000, "systems": SYSTEMS})
                if path == "/api/speech":
                    system = body.get("system") or "supertonic"
                    mock.note("asked", f"speech:{system}", body)
                    if system == "espeak":
                        return self.stream(f"speech:{system}", [self.answer(200, {
                            "audio_base64": _silence(), "mime": "audio/wav", "voice": "de + f1",
                            "language": "de", "f0_hz": 120.0})])
                    return self.stream(f"speech:{system}", [], hold=True)

                # Image Understanding
                if path == "/api/chat/vlm-models":
                    return self.send(200, {"models": [{"id": r, "label": r.split("/")[1], "available": True,
                                                       "backend": "media_analysis"} for r in READERS]})
                if path == "/api/schema/compare/analysis-prompt":
                    return self.send(200, {"prompt": "Describe the picture."})
                if path == "/api/media/upload/image":
                    return self.send(200, {"success": True, "image_id": "a", "image_path": "/srv/uploads/a.png",
                                           "filename": "a.png", "original_size": [8, 8], "resized_size": [8, 8],
                                           "file_size_bytes": 90})
                if path == "/api/schema/pipeline/safety/quick":
                    return self.stream("safety", [self.answer(200, {"safe": True})])
                if path == "/api/schema/compare/analyze-image":
                    mock.note("asked", f"reading:{body.get('model')}", body)
                    return self.stream(f"reading:{body.get('model')}",
                                       ["data: " + json.dumps({"type": "token", "text": PARAGRAPH}) + "\n\n"],
                                       hold=True)

                # Canvas
                if path == "/api/canvas/llm-models":
                    return self.send(200, {"models": [{"id": "local/stub", "name": "stub"}]})
                if path in ("/api/canvas/vision-models", "/api/canvas/output-configs", "/api/canvas/presets"):
                    return self.send(200, {"models": [], "configs": [], "presets": []})
                if path == "/api/canvas/translation":
                    return self.send(200, {"status": "success", "instruction": "Translate.", "language": "en"})
                if path == "/api/canvas/execute-stream":
                    mock.note("asked", "canvas", {"nodes": len(body.get("nodes") or [])})
                    return self.canvas_run()
                if path == f"/api/canvas/runs/{RUN_ID}/cancel":
                    mock.note("cancel", self.command, self.headers.get("X-CSRF-Token") or "")
                    mock.stopped.set()
                    return self.send(200, {"run_id": RUN_ID, "state": "cancelled"})
                return super().api(path, query, raw_body)

            @staticmethod
            def answer(status, body):
                return "event: complete\ndata: " + json.dumps({"http_status": status, "body": body}) + "\n\n"

            def open_stream(self):
                self.close_connection = True
                self.send_response(200)
                self.send_header("Content-Type", "text/event-stream")
                self.send_header("Cache-Control", "no-cache")
                self.send_header("Connection", "close")
                self.end_headers()

            def say(self, text):
                self.wfile.write(text.encode("utf-8"))
                self.wfile.flush()

            def stream(self, name, frames, hold=False):
                """`frames`, and with `hold` a heartbeat every quarter second
                behind them until the browser closes the stream, for 30 s at
                the most."""
                self.open_stream()
                end = time.time() + 30
                try:
                    self.say(": heartbeat\n\n")
                    for frame in frames:
                        self.say(frame)
                    while hold and time.time() < end:
                        self.say(": heartbeat\n\n")
                        time.sleep(0.25)
                except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
                    mock.note("closed", name)

            def canvas_run(self):
                """A run as the server streams it: its id, then the second
                translation at work until the run is cancelled."""
                def event(kind, data, index=None):
                    head = "" if index is None else f"id: {index}\n"
                    return f"{head}event: {kind}\ndata: {json.dumps(data)}\n\n"

                self.open_stream()
                end = time.time() + 30
                try:
                    self.say(event("run_started", {"run_id": RUN_ID}))
                    self.say(event("started", {"total_nodes": 5}, 0))
                    self.say(event("progress", {"node_id": "tr2", "node_type": "translation",
                                                "status": "executing", "message": "..."}, 1))
                    while not mock.stopped.is_set() and time.time() < end:
                        self.say(": heartbeat\n\n")
                        time.sleep(0.1)
                    if mock.stopped.is_set():
                        self.say(event("cancelled", FINISHED, 2))
                except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
                    mock.note("closed", "canvas")

        return Handler


def _drive(frontend, spec, timeout_s):
    if not (layout.DIST / "index.html").is_file():
        raise RuntimeError(f"{layout.DIST}/index.html is missing: build the frontend first (npm run build)")
    spec = {**spec, "deadlineMs": (timeout_s - 20) * 1000}
    proc = subprocess.Popen(
        [layout.NODE, str(HELPER), str(layout.FRONTEND), frontend.url, str(layout.CHROMIUM), json.dumps(spec)],
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, start_new_session=True,
    )
    try:
        out, err = proc.communicate(timeout=timeout_s)
    except subprocess.TimeoutExpired:
        os.killpg(proc.pid, signal.SIGKILL)
        proc.communicate()
        raise RuntimeError(f"the browser helper did not finish within {timeout_s} s")
    if proc.returncode != 0:
        raise RuntimeError(f"the browser helper failed ({proc.returncode}): {err.strip()[-2000:]}; "
                           f"unmocked: {dict(frontend.unmocked)}; log: {frontend.log}")
    return json.loads(out.strip().splitlines()[-1])


@pytest.fixture(scope="module")
def measured(tmp_path_factory):
    folder = tmp_path_factory.mktemp("stop")
    board = folder / "stop.atcanvas"
    board.write_text(json.dumps(BOARD), encoding="utf-8")
    picture = folder / "a.png"
    from PIL import Image
    Image.new("RGB", (8, 8), (200, 180, 160)).save(picture)
    with StopFrontend("adult") as frontend:
        return _drive(frontend, {"viewport": list(VIEWPORT), "locales": list(LOCALES),
                                 "board": str(board), "picture": str(picture),
                                 "shots": os.environ.get("STOP_SHOTS_DIR", "")}, timeout_s=240)


def _asked(log, name):
    return [entry for entry in log if entry[0] == "asked" and entry[1] == name]


@pytest.mark.parametrize("locale", LOCALES)
def test_voices_a_column_stops_its_own_utterance(measured, locale):
    m = measured["voices"][locale]
    (first,) = _asked(m["log"], "speech:supertonic")
    assert first[2]["enable_streaming"] is True, "the utterance is not asked for as a stream"
    assert m["runningBoth"] == {"supertonic": True, "voxcpm": True}
    # One stop, one stream closed; the neighbour speaks on.
    assert m["afterTheStop"]["closed"] == ["speech:supertonic"]
    assert m["afterTheStop"]["running"] == {"supertonic": False, "voxcpm": True}
    assert m["afterTheStop"]["warnings"] == m["idle"]["warnings"], "the stop left a line in a column"
    assert m["afterTheStop"]["players"] == 0
    # A run nobody stops ends with its player.
    assert m["spoken"]["players"] == 1
    assert m["spoken"]["label"] == "de + f1"


@pytest.mark.parametrize("locale", LOCALES)
def test_canvas_the_trigger_stands_above_the_progress_window_and_stops_the_run(measured, locale):
    m = measured["canvas"][locale]
    assert m["idle"]["cancellable"] is False
    assert m["running"]["overlay"] is True
    assert m["running"]["cancellable"] is True and m["running"]["disabled"] is False
    assert m["running"]["atItsPlace"] is True, "a click on the trigger meets something else"
    assert m["running"]["box"] == m["idle"]["box"], "the trigger moved when the run began"
    (cancel,) = [entry for entry in m["log"] if entry[0] == "cancel"]
    assert cancel[1] == "POST" and cancel[2] == "layout-test-token"
    assert m["stopped"]["overlay"] is False
    assert m["stopped"]["running"] is False and m["stopped"]["ready"] is True
    assert TRANSLATED in m["stopped"]["text"], "what had finished is not shown"
    assert m["stopped"]["errors"] == []
    assert m["stopped"]["box"] == m["idle"]["box"]


@pytest.mark.parametrize("locale", LOCALES)
def test_image_understanding_the_stop_ends_the_reading_that_is_out(measured, locale):
    m = measured["reading"][locale]
    asked = [entry for entry in m["log"] if entry[0] == "asked" and entry[1].startswith("reading:")]
    assert len(asked) == 1, "a reader was asked after the stop"
    assert asked[0][2]["stream"] is True
    assert [entry[1] for entry in m["log"] if entry[0] == "closed"] == [asked[0][1]]
    assert m["stopped"]["running"] is False and m["stopped"]["ready"] is True
    assert m["stopped"]["readings"] == [PARAGRAPH.strip()]
    assert m["stopped"]["errors"] == []
    assert len(m["stopped"]["notes"]) == 1, "the interrupted reading says it was stopped, once"
