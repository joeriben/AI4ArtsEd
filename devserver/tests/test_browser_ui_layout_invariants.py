"""Two layout invariants of the platform, measured in a real browser.

(a) The policy panel in the header (`components/PolicyChips.vue`) stays inside
    the window and keeps its distance from the other two groups of the header,
    in every language of the platform, left to right and right to left. Until
    2026-12-02 its columns were `minmax(0, 1fr)`: they gave the header's row no
    width to hold them, the row's grid track stayed as wide as before, and the
    panel, which keeps its own width, stood past the right edge of the window.
    Measured with the queue column and the two energy cells shown (84 W at
    393 g CO2/kWh, place 1 in 12 s), at the filter levels "adult" and "kids",
    at four window sizes; at 1280 x 800 the panel is not shown at all. At
    those two levels the filter cell reads "ADULT" and "KIDS" in
    every language: the label is not translated (`test_element_structure_policy.py`,
    R6, holds it in the component).

(b) The preparing column of every instrument that has one (the first
    `section.cmp-column` of the page) runs to the foot of its work area and
    ends 12 px above the strip below it: the drawer of runs where the page
    shows one, else the favourites strip at the foot of the window. Until
    2026-12-02 two instruments ended 74 px above it, pushed up by a
    bottom margin of their own (`test_element_structure_policy.py`, R4, keeps
    the margin out of the source). Where an instrument picks its models with
    `components/ModelPicker.vue`, the six-model lineup is chosen first, so the
    column holds the longest list and the box at its foot names six models.

The page talks to a mock API only: no DevServer, no GPU service, no provider
is reached. The model rows are read from `devserver/config/local_llm_weights.json`
and the profiles from the models layer, as the routes read them. Nothing is
installed: the system Chromium (`/usr/bin/chromium-browser`) is driven by the
Playwright already in the frontend's `node_modules`, through
`browser_ui_layout_invariants.mjs`. The tests skip where either is missing.
They run against `dist/` as it is; after a change under `src/` rebuild it
(`npm run build`) or the test measures the old code.
"""

import collections
import json
import mimetypes
import os
import shutil
import signal
import subprocess
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import pytest

REPO = Path(__file__).resolve().parents[2]
FRONTEND = REPO / "public" / "ai4artsed-frontend"
DIST = FRONTEND / "dist"
CHROMIUM = Path("/usr/bin/chromium-browser")
PLAYWRIGHT = FRONTEND / "node_modules" / "playwright" / "package.json"
HELPER = Path(__file__).with_name("browser_ui_layout_invariants.mjs")
NODE = shutil.which("node")

pytestmark = pytest.mark.skipif(
    not CHROMIUM.is_file() or not PLAYWRIGHT.is_file() or NODE is None,
    reason="needs /usr/bin/chromium-browser and the frontend's node_modules/playwright (with node)",
)

sys.path.insert(0, str(REPO / "devserver"))

from my_app.routes import model_register_routes as register_routes  # noqa: E402
from my_app.services import text_presets  # noqa: E402

LOCALES = ("de", "en", "fr", "es", "tr", "uk", "bg", "ko", "ar", "he", "zh-hant")
RTL = {"ar", "he"}
LEVELS = ("adult", "kids")
# The filter cell at each of those levels, the same in every language.
FILTER_LABELS = {"adult": "ADULT", "kids": "KIDS"}
HEADER_PAGE = "/latent-lab/model-comparison"
HEADER_VIEWPORTS = ((1440, 900), (1600, 900), (1920, 1080), (2056, 1200))
# Below a window of 1440 px the panel is not shown (PolicyChips.vue, @media).
PANEL_HIDDEN_AT = (1280, 800)
WINDOW_EDGE_PX = 12
GROUP_GAP_PX = 8

INSTRUMENTS = (
    "cultural-un-known", "model-comparison", "mean-images", "language-understanding",
    "image-understanding", "bias-archaeology", "coreference-test", "voices",
    "encoder-fusion", "fusion-workbench", "dimension-explorer", "concept-algebra",
    "attention-cartography", "composable-diffusion", "system-prompts",
    "system-prompt-across-models", "tokenization", "representation-engineering",
    "audio-synth", "re-enactment", "mmaudio", "imagebind-guidance",
    "interception-across-models", "perspectives-on-a-template", "aesthetic-poles",
    "lora-sd35", "lora-explorer", "denoising-archaeology",
)
COLUMN_VIEWPORTS = ((2056, 1200), (1440, 900))
COLUMN_FOOT_PX = 12
TOLERANCE_PX = 2
# The second preset of components/ModelPicker.vue ("large"): six models.
LINEUP_CHIP = 1
LINEUP_SIZE = 6
WITH_MODEL_NOTE = {"bias-archaeology", "coreference-test"}

HEADER_TIMEOUT_S = 240
COLUMNS_TIMEOUT_S = 420

USER = {"id": 7, "username": None, "display_name": "Platz 1", "role": "participant"}
QUEUE = {"gate_reachable": True, "queue_length": 0, "me": None, "active": None,
         "beyond_promise": False, "expected_wait_for_a_new_press_s": 12}
ENERGY = {"available": True, "power_draw_watts": 84, "power_limit_watts": 600, "co2_per_kwh_grams": 393}


def _listing(rows, scenario):
    """/api/text/presets for one row, or for all of them, as `text_presets.listing`
    shapes it, with every member installed and fitting the card."""
    members = text_presets._all_members(rows) if scenario == text_presets.ALL else rows[scenario]
    presets = {key: {**member, "installed": True, "dir": text_presets.folder_of(member["id"]),
                     "fits_bf16": True, "suggested_quant": "bf16", "held_back": None}
               for key, member in members.items()}
    answer = {"presets": presets, "missing": {}, "scenario": scenario,
              "available_scenarios": list(rows), "total_vram_gb": 96.0}
    if scenario == text_presets.ALL:
        alias = text_presets.local_llm_weights.register().get(text_presets.DEFAULT_KEY)
        start = text_presets.member_of(alias) if alias else None
        answer["default"] = start["id"] if start else None
        answer["default_key"] = text_presets.folder_of(start["id"]) if start else None
    return answer


def _register(rows):
    """/api/models/register in the shape `get_register` answers, with no configured models.

    The models layer names most of the Text Lab's models by their variant
    (`olmo3:7b`) and not by the repository the presets answer with
    (`allenai/Olmo-3-7B-Instruct`), so on the platform the box at the foot of
    the column leaves them out. The weights table holds the pair for each of
    them; the mock adds it, so the box is measured with every model of the
    lineup in it.
    """
    reg = register_routes.load_register()
    families = reg.get("families") if isinstance(reg.get("families"), dict) else {}
    profiles = register_routes.neutral_profiles(register_routes.load_profiles())
    for members in rows.values():
        for member in members.values():
            if member["alias"] in profiles["variants"]:
                profiles["aliases"].setdefault(member["id"], member["alias"])
    return {
        "models": reg.get("models") or {},
        "lineups": reg.get("interception_lineups") or {},
        "families": {name: f.get("order") or [] for name, f in families.items() if isinstance(f, dict)},
        "profiles": profiles,
        "configured": {"together": "", "contesting": "", "coding": "", "help": ""},
    }


class LayoutFrontend:
    """The built frontend with the API its header and instruments read on load, mocked.

    `/api/auth/me` signs in place 1 of a course; the filter level is the one
    the frontend is started with. Every other `/api/` path answers 404 and is
    counted in `unmocked`, so a page that waits for one of them can be named.
    """

    def __init__(self, level):
        self.level = level
        self.rows = text_presets.scenarios()
        self.register = _register(self.rows)
        self.unmocked = collections.Counter()
        self.lock = threading.Lock()
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), self._handler())
        self.server.daemon_threads = True
        self.url = f"http://127.0.0.1:{self.server.server_address[1]}"
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)

    def __enter__(self):
        self.thread.start()
        return self

    def __exit__(self, *exc):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=5)

    def _handler(self):
        mock = self

        class Handler(BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"

            def log_message(self, *args):
                pass

            def send(self, status, body, ctype="application/json"):
                if not isinstance(body, bytes):
                    body = json.dumps(body).encode()
                self.send_response(status)
                self.send_header("Content-Type", ctype)
                self.send_header("Cache-Control", "no-store")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def do_GET(self):
                self.route()

            def do_POST(self):
                self.route()

            def route(self):
                url = urlsplit(self.path)
                length = int(self.headers.get("Content-Length") or 0)
                if length:
                    self.rfile.read(length)
                if url.path.startswith("/api/"):
                    return self.api(url.path, parse_qs(url.query))
                file = DIST / url.path.lstrip("/")
                if not file.is_file():
                    file = DIST / "index.html"
                self.send(200, file.read_bytes(), mimetypes.guess_type(file.name)[0] or "application/octet-stream")

            def api(self, path, query):
                if path == "/api/auth/me":
                    return self.send(200, {"user": USER, "place": 1})
                if path == "/api/settings/safety-level":
                    return self.send(200, {"safety_level": mock.level})
                if path == "/api/settings/dsgvo-setting":
                    return self.send(200, {"state": "conform"})
                if path == "/api/settings/gpu-realtime":
                    return self.send(200, ENERGY)
                if path == "/api/schema/pipeline/queue-forecast":
                    return self.send(200, QUEUE)
                if path == "/api/models/register":
                    return self.send(200, mock.register)
                scenario = (query.get("scenario") or [""])[0]
                if path == "/api/text/presets" and (scenario in mock.rows or scenario == text_presets.ALL):
                    return self.send(200, _listing(mock.rows, scenario))
                with mock.lock:
                    mock.unmocked[path] += 1
                return self.send(404, {"error": "not mocked"})

        return Handler


def _drive(frontend, scenario, spec, timeout_s):
    """Run the helper against `frontend` and return its measurement.

    A failure of the procedure (exit status, timeout, no JSON) raises
    RuntimeError, never AssertionError: an AssertionError is a finding about
    the page, a RuntimeError a measurement that did not take place.
    """
    if not (DIST / "index.html").is_file():
        raise RuntimeError(f"{DIST}/index.html is missing: build the frontend first (npm run build)")
    spec = {**spec, "deadlineMs": (timeout_s - 20) * 1000}
    proc = subprocess.Popen(
        [NODE, str(HELPER), str(FRONTEND), frontend.url, scenario, str(CHROMIUM), json.dumps(spec)],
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


def _px(value):
    return f"{value:.1f}"


def _header_findings(m):
    """What is wrong with one measurement of the header, as sentences."""
    where = f"{m['locale']} {m['viewport'][0]}x{m['viewport'][1]}"
    width = m["innerWidth"]
    panel, left, selector, nav = m["panel"], m["left"], m["selector"], m["nav"]
    found = []
    if panel["left"] < WINDOW_EDGE_PX or panel["right"] > width - WINDOW_EDGE_PX:
        found.append(f"{where}: the panel stands at {_px(panel['left'])}..{_px(panel['right'])} "
                     f"in a window of {width} px, less than {WINDOW_EDGE_PX} px from its edge")
    if m["scrollWidth"] > width:
        found.append(f"{where}: the page is {m['scrollWidth']} px wide in a window of {width} px")
    if m["locale"] in RTL:
        gaps = (left["left"] - selector["right"], selector["left"] - nav["right"])
    else:
        gaps = (selector["left"] - left["right"], nav["left"] - selector["right"])
    for name, gap in zip(("left group to mode selector", "mode selector to right group"), gaps):
        if gap < GROUP_GAP_PX:
            found.append(f"{where}: {name} {_px(gap)} px (least {GROUP_GAP_PX})")
    return found


def test_header_policy_panel_stays_inside_viewport_without_overlap_across_all_locales():
    spec = {"locales": list(LOCALES), "path": HEADER_PAGE,
            "viewports": [list(v) for v in HEADER_VIEWPORTS], "hiddenAt": list(PANEL_HIDDEN_AT)}
    runs = {}
    for level in LEVELS:
        with LayoutFrontend(level) as frontend:
            runs[level] = _drive(frontend, "header", spec, HEADER_TIMEOUT_S)["measurements"]

    filter_labels = collections.defaultdict(set)
    findings = []
    for level, measurements in runs.items():
        seen = {(m["locale"], tuple(m["viewport"])) for m in measurements}
        expected = {(loc, vp) for loc in LOCALES for vp in (*HEADER_VIEWPORTS, PANEL_HIDDEN_AT)}
        if seen != expected:
            raise RuntimeError(f"{level}: not every locale and window was measured: missing {sorted(expected - seen)}")
        for m in measurements:
            if m["lang"] != m["locale"] or m["dir"] != ("rtl" if m["locale"] in RTL else "ltr"):
                raise RuntimeError(f"{level} {m['locale']}: the page is in {m['lang']} and runs {m['dir']}")
            panel = m["panel"]
            if tuple(m["viewport"]) == PANEL_HIDDEN_AT:
                if panel["shown"]:
                    findings.append(f"{level} {m['locale']} 1280x800: the panel is shown")
                continue
            if not panel["shown"] or panel["cells"] != 6:
                raise RuntimeError(f"{level} {m['locale']} {m['viewport']}: the panel shows "
                                   f"{panel['cells']} cells, not the six of queue, energy and policy")
            filter_labels[m["locale"]].add(panel["texts"][-1])
            if panel["texts"][-1] != FILTER_LABELS[level]:
                findings.append(f"{level} {m['locale']} {m['viewport'][0]}x{m['viewport'][1]}: "
                                f"the filter cell reads {panel['texts'][-1]!r}, "
                                f"not {FILTER_LABELS[level]!r}")
            findings += [f"{level} {f}" for f in _header_findings(m)]
    same = [loc for loc, labels in filter_labels.items() if len(labels) != len(LEVELS)]
    if same:
        raise RuntimeError(f"the filter cell did not follow the level in {same}: {dict(filter_labels)}")
    assert not findings, "\n".join(findings)


def test_instrument_preparing_columns_fill_work_area_height():
    spec = {"instruments": list(INSTRUMENTS), "viewports": [list(v) for v in COLUMN_VIEWPORTS],
            "locale": "de", "lineupChip": LINEUP_CHIP, "lineupSize": LINEUP_SIZE}
    with LayoutFrontend("adult") as frontend:
        measurements = _drive(frontend, "columns", spec, COLUMNS_TIMEOUT_S)["measurements"]

    seen = {(m["slug"], tuple(m["viewport"])) for m in measurements}
    expected = {(slug, vp) for slug in INSTRUMENTS for vp in COLUMN_VIEWPORTS}
    if seen != expected:
        raise RuntimeError(f"not every instrument and window was measured: missing {sorted(expected - seen)}")
    findings = []
    for m in measurements:
        where = f"{m['slug']} {m['viewport'][0]}x{m['viewport'][1]}"
        if m["slug"] in WITH_MODEL_NOTE and m["noteModels"] != LINEUP_SIZE:
            raise RuntimeError(f"{where}: the box at the foot of the column names {m['noteModels']} "
                               f"models, not the {LINEUP_SIZE} of the lineup")
        strip = m["drawer"] or m["footer"]
        if strip is None:
            raise RuntimeError(f"{where}: neither a drawer of runs nor the favourites strip is on the page")
        gap = strip["top"] - m["column"]["bottom"]
        if abs(gap - COLUMN_FOOT_PX) > TOLERANCE_PX:
            below = "the drawer of runs" if m["drawer"] else "the favourites strip"
            findings.append(f"{where}: the column ends at {_px(m['column']['bottom'])}, "
                            f"{_px(gap)} px above {below} at {_px(strip['top'])} (expected {COLUMN_FOOT_PX})")
    assert not findings, "\n".join(findings)


def test_together_three_canonical_columns_and_folded_shelves():
    viewports = ((2056, 1200), (1300, 1000), (1440, 900), (1280, 800))
    spec = {"viewports": [list(v) for v in viewports], "locale": "de"}
    with LayoutFrontend("adult") as frontend:
        measurements = _drive(frontend, "together", spec, 120)["measurements"]

    findings = []
    for m in measurements:
        where = f"together {m['viewport'][0]}x{m['viewport'][1]}"
        open_m = m["open"]
        folded_m = m["folded"]
        if len(open_m["cols"]) != 3:
            findings.append(f"{where}: expected 3 canonical section.cmp-column columns, got {len(open_m['cols'])}")
            continue
        footer = open_m["footer"]
        if footer is None:
            raise RuntimeError(f"{where}: favourites strip missing")
        for idx, col in enumerate(open_m["cols"]):
            gap = footer["top"] - col["bottom"]
            if abs(gap - COLUMN_FOOT_PX) > TOLERANCE_PX:
                findings.append(f"{where} col[{idx}]: bottom gap to footer is {_px(gap)} px (expected {COLUMN_FOOT_PX})")
        for idx in (0, 1):
            cgap = open_m["cols"][idx + 1]["left"] - open_m["cols"][idx]["right"]
            if abs(cgap - 16) > TOLERANCE_PX:
                findings.append(f"{where}: gap between col[{idx}] and col[{idx + 1}] is {_px(cgap)} px (expected 16)")
        if open_m["table"] and open_m["speech"]:
            delta = abs(open_m["speech"]["left"] - open_m["table"]["left"])
            if delta > 4:
                findings.append(f"{where}: speech-zone left edge offset by {_px(delta)} px from table")
            if abs(open_m["table"]["height"] - 46) > TOLERANCE_PX:
                findings.append(f"{where}: empty stage-shell height is {_px(open_m['table']['height'])} px (expected 46)")
        if len(folded_m["cols"]) == 3:
            for side_idx, name in ((0, "left"), (2, "right")):
                fw = folded_m["cols"][side_idx]["width"]
                if abs(fw - 34) > TOLERANCE_PX:
                    findings.append(f"{where}: folded {name} shelf width is {_px(fw)} px (expected 34)")
    assert not findings, "\n".join(findings)
