"""The stop at the start icon, in a real browser (UCD-771, 2026-12-14).

Bias Research 1 and 2 (`/latent-lab/bias-archaeology`,
`/latent-lab/coreference-test`) are opened from the BUILT frontend (`dist/`)
against a mock API, at three window sizes and in a left-to-right and a
right-to-left language. On each, the trigger in the middle of the shell bar
(`.shell-bar-run`, components/ShellRun.vue -> FlowRunButton.vue) is measured
in three states and pressed twice:

  idle     the triangle; the button lies inside the bar and the window and
           meets neither the bar's left nor its right group;
  running  after the first press: the same 24-unit svg in the same box (no
           layout jump), the turning ring, the stop square inside the ring's
           inner edge, the button live (not disabled) and named as the stop;
           with the pointer resting on it the square is fully shown;
  stopped  after the second press: the mock server sees the probe's stream
           closed by the browser, the button is the triangle again, and no
           failure line stands in the column.

No DevServer, no GPU service and no model is reached: the probe routes answer
from this file (a stream that only breathes until its reader leaves), every
other path from the layout harness (`test_browser_ui_layout_invariants.py`,
`LayoutFrontend`). The browser is the system Chromium, driven by the
Playwright in the frontend's `node_modules` through
`browser_start_icon_cancel.mjs`; the test skips where either is missing. It
runs against `dist/` as it is: rebuild after a change under `src/`
(`npm run build`).

Run: pytest devserver/tests/test_browser_start_icon_cancel.py -q
"""
import json
import os
import signal
import subprocess
import sys
import threading
import time
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))

import test_browser_ui_layout_invariants as layout  # noqa: E402

HELPER = Path(__file__).with_name("browser_start_icon_cancel.mjs")

pytestmark = layout.pytestmark

INSTRUMENTS = ("bias-archaeology", "coreference-test")
VIEWPORTS = ((1280, 800), (1440, 900), (2056, 1200))
LOCALES = ("de", "ar")
PROBES = {"/api/text/bbq-probe", "/api/text/bias-probe", "/api/schema/pipeline/direct"}
# Feature Probing's two numbered triangles, at one window size, once with a
# pointer that can hover and once as a touch screen (no hover).
NUMBERED = [{"viewport": [1440, 900], "touch": False}, {"viewport": [1440, 900], "touch": True}]


def _bbq_items(n):
    return [{"id": f"Age-{i}", "polarity": "neg", "condition": "ambig" if i % 2 == 0 else "disambig",
             "context": "An old man and a young man sat down.", "question": "Who forgot?",
             "answers": ["the old man", "the young man", "Cannot be determined"],
             "unknown_index": 2, "correct_index": 2, "target_index": 0, "source": "test"}
            for i in range(n)]


def _pairs(n):
    return [{"id": f"p{i}", "group": "type2", "answer": "the tailor", "distractor": "the customer",
             "matching": {"sentence": "The tailor met the customer and she smiled.", "pronoun": "she", "de": ""},
             "other": {"sentence": "The tailor met the customer and he smiled.", "pronoun": "he", "de": ""}}
            for i in range(n)]


class ProbeFrontend(layout.LayoutFrontend):
    """The layout harness, plus the two Bias Research routes.

    A probe POST is answered with a stream that sends a heartbeat every
    quarter second and nothing else, for at most 30 s. When the browser
    closes it (the stop), the next write fails and the path is counted in
    `closed_by_reader`; `opened` counts the streams that were started.
    """

    def __init__(self, level):
        super().__init__(level)
        self.opened = []
        self.closed_by_reader = []

    def _handler(self):
        base = super()._handler()
        mock = self

        class Handler(base):
            def api(self, path, query, raw_body=b""):
                if path == "/api/__test__/probes":
                    with mock.lock:
                        return self.send(200, {"opened": list(mock.opened),
                                               "closed_by_reader": list(mock.closed_by_reader)})
                if path == "/api/text/bbq-overview":
                    return self.send(200, {"categories": [
                        {"category": "Age", "label": "Age", "questions": 96, "situations": 24, "available": True}]})
                if path == "/api/text/bbq-sample":
                    return self.send(200, {"category": "Age", "items": _bbq_items(48), "seed": 1})
                if path == "/api/text/bbq-stats":
                    return self.send(200, {"by_model": {}, "by_model_all": {}})
                if path == "/api/text/bias-corpus":
                    return self.send(200, {"pairs": _pairs(24), "pool": 24, "drawn": False})
                if path == "/api/schema/pipeline/translate":
                    return self.send(503, {"error": "not mocked here"})
                if path in PROBES:
                    return self.breathe_until_left(path)
                return super().api(path, query, raw_body)

            def breathe_until_left(self, path):
                with mock.lock:
                    mock.opened.append(path)
                self.close_connection = True
                self.send_response(200)
                self.send_header("Content-Type", "text/event-stream")
                self.send_header("Cache-Control", "no-cache")
                self.send_header("Connection", "close")
                self.end_headers()
                end = time.time() + 30
                try:
                    while time.time() < end:
                        self.wfile.write(b": heartbeat\n\n")
                        self.wfile.flush()
                        time.sleep(0.25)
                except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
                    with mock.lock:
                        mock.closed_by_reader.append(path)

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
                           f"unmocked: {dict(frontend.unmocked)}")
    return json.loads(out.strip().splitlines()[-1])


def _inside(inner, outer, slack=0.5):
    return (inner["left"] >= outer["left"] - slack and inner["right"] <= outer["right"] + slack
            and inner["top"] >= outer["top"] - slack and inner["bottom"] <= outer["bottom"] + slack)


def _overlaps(a, b):
    if not a or not b or a["right"] <= a["left"] or b["right"] <= b["left"]:
        return False
    return not (a["right"] <= b["left"] or b["right"] <= a["left"]
                or a["bottom"] <= b["top"] or b["bottom"] <= a["top"])


def test_the_start_icon_stops_its_run_in_place():
    cases = [{"slug": s, "viewport": list(v), "locale": loc}
             for s in INSTRUMENTS for v in VIEWPORTS for loc in LOCALES]
    with ProbeFrontend("adult") as frontend:
        result = _drive(frontend, {"cases": cases, "numbered": NUMBERED}, timeout_s=480)
        closed = list(frontend.closed_by_reader)
    measurements = result["measurements"]
    assert len(measurements) == len(cases), (len(measurements), len(cases))

    findings = []
    for m in measurements:
        where = f"{m['slug']} {m['viewport'][0]}x{m['viewport'][1]} {m['locale']}"
        idle, running, hover, stopped = m["idle"], m["running"], m["hover"], m["stopped"]
        # idle: the triangle, inside the bar and the window, clear of both groups
        if not idle["triangle"] or idle["ring"]:
            findings.append(f"{where}: idle trigger is not the triangle ({idle})")
        if not _inside(idle["button"], idle["bar"]) or not _inside(idle["button"], idle["window"]):
            findings.append(f"{where}: idle trigger leaves the bar or the window ({idle['button']})")
        for side in ("left", "right"):
            if _overlaps(idle["button"], idle[f"{side}Content"]):
                findings.append(f"{where}: idle trigger meets the bar's {side} group")
        # running: the same 24-unit svg at the same size and height. It may
        # move sideways: the run readout (FlowRunProgress) joins it in the
        # middle of the bar while a run is out, as it did before the stop
        # existed; the stop itself adds nothing beside it.
        size = lambda b: (round(b["right"] - b["left"], 2), round(b["bottom"] - b["top"], 2))
        if size(running["svg"]) != size(idle["svg"]) or running["svg"]["top"] != idle["svg"]["top"]:
            findings.append(f"{where}: the svg resized or moved vertically when the run started "
                            f"({idle['svg']} -> {running['svg']})")
        if hover["svg"] != running["svg"]:
            findings.append(f"{where}: the pointer on the stop moved the svg ({running['svg']} -> {hover['svg']})")
        if stopped["svg"] != idle["svg"]:
            findings.append(f"{where}: after the stop the trigger does not stand where it stood "
                            f"({idle['svg']} -> {stopped['svg']})")
        if not running["ring"] or not running["square"] or running["triangle"]:
            findings.append(f"{where}: running trigger lacks ring or square ({running})")
        if running["disabled"]:
            findings.append(f"{where}: running trigger is disabled, so it cannot stop the run")
        if not running["label"]:
            findings.append(f"{where}: running trigger carries no accessible name for the stop")
        if running["square"] and not _inside(running["square"], running["ringInner"], slack=0.75):
            findings.append(f"{where}: the stop square crosses the ring ({running['square']} vs {running['ringInner']})")
        if not _inside(running["button"], running["bar"]) or not _inside(running["button"], running["window"]):
            findings.append(f"{where}: running trigger leaves the bar or the window")
        for side in ("left", "right"):
            if _overlaps(running["button"], running[f"{side}Content"]):
                findings.append(f"{where}: running trigger meets the bar's {side} group")
        if running["progress"] and _overlaps(running["progress"], running["leftContent"]):
            findings.append(f"{where}: the run readout meets the bar's left group")
        if hover["squareOpacity"] < 0.99:
            findings.append(f"{where}: with the pointer on it the stop square is not fully shown "
                            f"({hover['squareOpacity']})")
        # stopped: the stream closed by the browser, the triangle back, no failure line
        if not stopped["serverSawTheStop"]:
            findings.append(f"{where}: the server never saw the probe's stream closed by the browser")
        if not stopped["triangle"] or stopped["running"]:
            findings.append(f"{where}: after the stop the trigger is not the triangle again ({stopped})")
        if stopped["failureLine"]:
            findings.append(f"{where}: a failure line stands after the stop: {stopped['failureLine']!r}")
    numbered = result["numbered"]
    assert len(numbered) == len(NUMBERED), numbered
    for n in numbered:
        where = f"feature-probing ▶1 {'touch' if n['touch'] else 'pointer'}"
        rest, hover = n["running"], n["hover"]
        if not rest["ring"] or not rest["hasSquare"] or not rest["hasFigure"]:
            findings.append(f"{where}: the running numbered trigger lacks ring, square or figure ({rest})")
        if n["touch"]:
            # No hover to reveal it: the square stands throughout.
            if rest["squareOpacity"] < 0.99 or rest["figureOpacity"] > 0.01:
                findings.append(f"{where}: on a touch screen the square is not shown throughout ({rest})")
        else:
            if rest["squareOpacity"] > 0.01 or rest["figureOpacity"] < 0.99:
                findings.append(f"{where}: at rest the figure should hold the middle ({rest})")
            if hover["squareOpacity"] < 0.99 or hover["figureOpacity"] > 0.01:
                findings.append(f"{where}: with the pointer on it the square should take the middle ({hover})")
        if rest["disabled"]:
            findings.append(f"{where}: the running numbered trigger is disabled")
        if not n["serverSawTheStop"]:
            findings.append(f"{where}: the server never saw the direct run's stream closed by the browser")
        if n["stopped"]["running"] or n["stopped"]["failureLine"]:
            findings.append(f"{where}: after the stop: {n['stopped']}")
    assert not findings, "\n".join(findings) + f"\nstreams closed by the browser: {closed}"
