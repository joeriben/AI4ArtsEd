"""Two layout invariants of the platform, measured in a real browser.

(a) The policy panel in the header (`components/PolicyChips.vue`) stays inside
    the window and keeps its distance from the other two groups of the header,
    in every language of the platform, left to right and right to left. Until
    2026-12-02 its columns were `minmax(0, 1fr)`: they gave the header's row no
    width to hold them, the row's grid track stayed as wide as before, and the
    panel, which keeps its own width, stood past the right edge of the window.
    Measured with the queue column and the two energy cells shown (84 W at
    393 g CO2/kWh, place 1 in 12 s), at the filter levels "adult", "kids" and
    "research", at four window sizes; at 1280 x 800 the panel is not shown at
    all. At those three levels the filter cell reads "ADULTS", "KIDS" and
    "RESEARCH" in every language: the label is not translated
    (`test_element_structure_policy.py`, R6, holds it in the component).
    RESEARCH is the longest of the four labels.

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
LEVELS = ("adult", "kids", "research")
# The filter cell at each of those levels, the same in every language.
FILTER_LABELS = {"adult": "ADULTS", "kids": "KIDS", "research": "RESEARCH"}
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

    `/api/auth/me` signs in place 1 of a course, and `/api/auth/csrf` gives
    its token, as the server does for a signed-in session: a save sent as the
    page closes leaves only where the token is held already
    (services/labApi.ts, `holdCsrfToken`). The filter level is the one the
    frontend is started with. Every other `/api/` path answers 404 and is
    counted in `unmocked`, so a page that waits for one of them can be named.
    """

    def __init__(self, level, journals=None, dossiers=None):
        self.level = level
        self.journals = journals or {}
        self.dossiers = dossiers or {}
        self.rows = text_presets.scenarios()
        self.register = _register(self.rows)
        self.unmocked = collections.Counter()
        # The place the page is signed in as: the conversation it has open
        # and the stages kept with its conversations, as resona_journal.current
        # and resona_routes.journal_board_get/put keep them (2026-12-08). The
        # browser helper begins every context as a place of its own
        # (`/api/__test__/new-place`), so the stage one viewport keeps does not
        # reach the next: a save that arrives from a context already closed
        # names the place before, and is refused as `moved`.
        self.place = 0
        self.current = None
        self.stages = {}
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

            def do_PUT(self):
                self.route()

            def route(self):
                url = urlsplit(self.path)
                length = int(self.headers.get("Content-Length") or 0)
                raw_body = self.rfile.read(length) if length else b""
                if url.path.startswith("/api/"):
                    return self.api(url.path, parse_qs(url.query), raw_body)
                file = DIST / url.path.lstrip("/")
                if not file.is_file():
                    file = DIST / "index.html"
                self.send(200, file.read_bytes(), mimetypes.guess_type(file.name)[0] or "application/octet-stream")

            def api(self, path, query, raw_body=b""):
                if path == "/api/__test__/new-place":
                    with mock.lock:
                        mock.place += 1
                        mock.current = None
                        mock.stages = {}
                    return self.send(200, {})
                if path == "/api/auth/me":
                    return self.send(200, {"user": USER, "place": 1})
                if path == "/api/auth/csrf":
                    return self.send(200, {"csrf_token": "layout-test-token"})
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
                if path == "/api/speech/status":
                    return self.send(200, {
                        "available": True,
                        "reason": None,
                        "voiced_languages": ["de", "en"],
                        "unvoiced_languages": [],
                        "fallback_language": "en",
                        "voices": ["v1"],
                        "default_voice": "v1",
                        "max_chars": 4000,
                    })
                if path == "/api/resona/journal/ensure":
                    # The conversation the signed-in place has open. The
                    # pointer a browser kept before 2026-12-08 comes as `hint`
                    # and opens the journal it names here; the server resumes
                    # it only where the place has none open yet
                    # (resona_journal.current).
                    try:
                        hint = (json.loads(raw_body.decode("utf-8")) if raw_body else {}).get("hint")
                    except Exception:
                        hint = None
                    with mock.lock:
                        if hint in mock.journals:
                            mock.current = hint
                        jid = mock.current or "empty_test_journal"
                    return self.send(200, {"journal_id": jid, "event_count": len(mock.journals.get(jid, [])),
                                           "created": False})
                if path.startswith("/api/resona/library/") and path.endswith("/translate"):
                    from my_app.services import library_courtesy_translation as lct
                    doc_id = path[len("/api/resona/library/") : -len("/translate")].strip("/")
                    try:
                        req_json = json.loads(raw_body.decode("utf-8")) if raw_body else {}
                    except Exception:
                        req_json = {}
                    payload, status = lct.translate_library_dossier(
                        doc_id,
                        req_json.get("target_language") or "de",
                        safety_level="research",
                    )
                    return self.send(status, payload)
                if path.startswith("/api/resona/library/"):
                    from my_app.services import knowledge_library as kl
                    doc_id = path.rsplit("/", 1)[-1]
                    q_lang = (query.get("lang") or [None])[0]
                    dossier = kl.published_dossier(doc_id, target_lang=q_lang, safety_level="research" if q_lang else None)
                    if dossier is None:
                        dossier = mock.dossiers.get(doc_id)
                    if dossier is not None:
                        return self.send(200, dossier)
                    return self.send(404, {"error": "document not found"})
                if path.startswith("/api/resona/journal/") and path.endswith("/board"):
                    # The stage kept with a conversation: GET answers it, PUT
                    # keeps it and counts its revision up.
                    jid = path[len("/api/resona/journal/"):-len("/board")]
                    with mock.lock:
                        owner = f"stage-{mock.place}-{jid}"
                        kept = mock.stages.get(jid) or {"board": None, "revision": 0}
                        if self.command == "PUT":
                            sent = json.loads(raw_body.decode("utf-8")) if raw_body else {}
                            if sent.get("owner") != owner:
                                return self.send(409, {"error": "moved"})
                            kept = {"board": sent.get("board"), "revision": kept["revision"] + 1}
                            mock.stages[jid] = kept
                    if self.command == "PUT":
                        return self.send(200, {"revision": kept["revision"], "owner": owner})
                    return self.send(200, {"board": kept["board"], "revision": kept["revision"],
                                           "held": False, "owner": owner})
                if path.startswith("/api/resona/journal/"):
                    jid = path.rsplit("/", 1)[-1]
                    if jid in mock.journals:
                        evs = mock.journals[jid]
                        return self.send(200, {
                            "meta": {"journal_id": jid, "event_count": len(evs), "read_only": False},
                            "events": evs,
                        })
                    return self.send(200, {"meta": {"journal_id": jid, "event_count": 0, "read_only": False}, "events": []})
                if path.startswith("/api/media/image/"):
                    svg = (
                        b'<svg xmlns="http://www.w3.org/2000/svg" width="600" height="600" viewBox="0 0 600 600">'
                        b'<rect width="600" height="600" fill="#f7f4ec"/>'
                        b'<rect x="36" y="72" width="236" height="88" rx="6" fill="#ffffff" stroke="#2c333a" stroke-width="2"/>'
                        b'<rect x="328" y="72" width="236" height="88" rx="6" fill="#ffffff" stroke="#2c333a" stroke-width="2"/>'
                        b'<rect x="36" y="212" width="236" height="88" rx="6" fill="#d96b43" stroke="#2c333a" stroke-width="2"/>'
                        b'<rect x="328" y="212" width="236" height="88" rx="6" fill="#ffffff" stroke="#2c333a" stroke-width="2"/>'
                        b'</svg>'
                    )
                    return self.send(200, svg, "image/svg+xml")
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
        if open_m["table"] is not None:
            findings.append(f"{where}: empty stage rendered a framed .together-table box ({open_m['table']})")
        if not open_m["emptyCornersShown"] or not open_m["plusShown"] or not open_m["gearShown"]:
            findings.append(f"{where}: frameless corner fixtures (+ / gear) missing on empty stage")
        if open_m["splitterShown"]:
            findings.append(f"{where}: deprecated .stage-splitter rendered")
        if not open_m["write"]:
            findings.append(f"{where}: open write line (.turn-writing) missing on empty stage")
        if len(folded_m["cols"]) == 3:
            for side_idx, name in ((0, "left"), (2, "right")):
                fw = folded_m["cols"][side_idx]["width"]
                if abs(fw - 34) > TOLERANCE_PX:
                    findings.append(f"{where}: folded {name} shelf width is {_px(fw)} px (expected 34)")
    assert not findings, "\n".join(findings)


REPLAY_TURN5_USER = "beantworte meine Frage."
REPLAY_TURN5_REPLY = (
    "In Ihrem Lehr-Forschungsseminar greift die Unterstützung auf diesem Arbeitstisch an drei konkreten Stellen des "
    "Prozesses ein, ohne Ihnen oder den Studierenden die fachdidaktische und ästhetische Deutung abzunehmen. Für Ihre "
    "Seminarplanung werden hier vorab oder zwischen den Sitzungen der konzeptionelle Aufbau geschärft, Sitzungsfolgen "
    "als bearbeitbare Plankarten auf die Mittelbühne gelegt und einschlägige Fachtexte aus der hinterlegten Bibliothek "
    "zu Kunstpädagogik, Wahrnehmungstheorie, Postdigitalität und algorithmischen Verzerrungen mit überprüfbaren "
    "Textauszügen im rechten Regal bereitgestellt. Zudem lassen sich direkt von diesem Tisch aus kompakte "
    "Vergleichsapparate bauen und ausführen, etwa um vor einer Seminarsitzung mit identischem Startwert zu erproben, "
    "wie verschiedene Sprach- oder Bildmodelle denselben kunstpädagogischen Begriff in Bild- oder Textausgaben übersetzen.\n\n"
    "Arbeiten die Studierenden über einen eingerichteten Kurs mit eigenen Platz-Codes selbst auf Together, wechselt die "
    "Unterstützung von der Seminarplanung in die Prozessbegleitung der Forschungsgruppen. Bei der Findung eigener "
    "Forschungsthemen bringt die Befragung vager Ausgangsbeobachtungen blinde Flecken ans Licht, stellt Bezüge zu "
    "bestehenden Studien her und schlägt überprüfbare Versuchsanordnungen vor — sei es im Latent Lab zur isolierten "
    "Untersuchung einzelner Modellschichten und Stereotype, in Canvas Workflow für mehrstufige Serienläufe oder "
    "ausdrücklich als analoge und wahrnehmungsbezogene Gegenprobe ohne Modell. Über das Werkstattjournal sowie das "
    "linke eigene Regal sichern die Gruppen ihre Fragestellungen, verworfenen Annahmen und Literaturbelege "
    "sitzungsübergreifend, sodass die Genese der Forschungsfrage nachvollziehbar bleibt.\n\n"
    "Für die Auswertung und den Übergang zum Forschungsposter lassen sich eigene künstlerische Skizzen, Fotografien "
    "aus Vermittlungssituationen oder in anderen Plattformbereichen gespeicherte Favoriten auf die Mittelbühne ziehen "
    "und dort gegen maschinelle Bildbeschreibungen und Kriterienraster lesen. Jedes erzeugte oder verglichene Artefakt "
    "trägt auf seiner Rückseite die vollständige Herkunftsspur aus Ausgangstext, Zwischenschritten, Modellprofil und "
    "Parametern, die als präziser Methoden- und Quellenbeleg direkt in das Forschungsposter eingehen kann. Die zentrale "
    "didaktische Entscheidung für Ihre Seminararchitektur liegt damit darin, ob Sie diesen Raum ausschließlich für Ihre "
    "eigene Vorbereitung nutzen oder ob die Studierenden ihre Forschungsprozesse an eigenen Kursplätzen selbst über "
    "Together protokollieren und strukturieren sollen."
)

REPLAY_TURN15_USER = (
    "Ich würde sagen postdigitale Bildungstheorie, epistemische Kritik künstlerischer Forschung, in einem "
    "experientiell-explorativen Rahmen. Wenn ein Projektposter das Ziel ist muss die erste Hälfte exploirativ sein - "
    "Wahrnehujgnskrise, zB erst LLM als Basis kritische kennenlernen, dann die Logik von Bildmodellen kennenlernen, "
    "dann Biases und kulturelle Indifferenz, dann ggf. technische Grundlagen und dekonstruktive Möglichkeiten?"
)
REPLAY_TURN16_REPLY = (
    "In einer postdigitalen Bildungsperspektive entziehen sich hybride digital-materielle Gebilde nach Meyer et al. 2019 "
    "den klassischen Begriffspaaren von Werk und Prozess sowie Material und Form, sodass Digitalisierungsprozesse über "
    "ästhetische und künstlerische Praktiken selbst rekonstruiert werden müssen. Die erste Seminarhälfte mit "
    "Sprachmodellen vor den Bildmodellen zu eröffnen, folgt dabei einer klaren sachlichen Logik, denn Jörissen et al. "
    "2025 zeigen, dass generative Systeme Bedeutung als Vektor und Sinn als Skalarprodukt statistischer Nähe berechnen "
    "und die Wahrnehmungskrise gerade dort entsteht, wo das statistisch Wahrscheinliche als wahrheitsähnlich erscheint. "
    "Über das Transformers Lab lässt sich diese sprachliche Schicht unmittelbar erfahrbar machen, etwa an ungleichen "
    "Zeichenzerlegungen im Tokenizer, an verdeckten Rollenrahmungen in System Prompts und an linearen "
    "Richtungssteuerungen ohne Sachprüfung in Representation Engineering, bevor Text-zu-Bild-Systeme denselben "
    "Vektorraum visuell überdecken. Technische Grundlagen erst als vierten Block am Ende der ersten Hälfte "
    "nachzureichen, birgt dagegen die Gefahr eines abgetrennten Technik-Referats; im experientiell-explorativen Rahmen "
    "tragen sie weiter, wenn sie unmittelbar in die ersten drei Stationen eingewoben werden und stets nur jener "
    "Rechenmechanismus offengelegt wird, der die gerade beobachtete Irritation erzeugt.\n\n"
    "Beim Übergang zu den Bildmodellen verdeutlichen die Überblickskarte des Latent Lab sowie Denoising Archaeology und "
    "Attention Cartography direkt am Material, wie vorgelagerte Text-Encoder und schrittweises Entrauschen sprachliche "
    "Vektoren auf Bildkacheln abbilden. Daran schließt die Auseinandersetzung mit algorithmischen Verzerrungen und "
    "kultureller Indifferenz nahtlos an, weil die Bild-Sprach-Kopplung etwa über CLIP nach Jörissen und Baumann 2025 auf "
    "überwiegend englischsprachigen Internetkorpora beruht, das statistisch Durchschnittliche als Normalfall "
    "festschreibt und sinnliche, körperliche sowie nicht-digitalisierbare Vollzüge strukturell ausschließt. Mit der von "
    "Park 2024 ausgearbeiteten seriellen Inhaltsanalyse von Auslassungen und unmarkierten weißen Normalfällen lässt "
    "sich diese kulturelle Indifferenz über Stereotypen-Analyse, Sprachverständnis und Mean Images empirisch abtasten "
    "und gezielt gegen eigene Zeichnungen, Beobachtungsprotokolle oder Archivbilder lesen.\n\n"
    "Die dekonstruktiven Möglichkeiten bilden dann keinen nachgelagerten Zusatz, sondern das Scharnier zwischen "
    "explorativer erster und forschender zweiter Semesterhälfte, an dem Studierende nach Jalhed und Rylander 2026 die "
    "Ebene gefälliger Bildlösungen verlassen und eigenständige, diskursiv anschlussfähige künstlerische "
    "Problemstellungen entwickeln. Werden dort gezielte Modellüberdehnungen — etwa Extrapolationen in Encoder Fusion, "
    "negative Gewichtung in Composable Diffusion oder Vektorverschiebungen in Concept Algebra — im Sinne einer "
    "diffraktiven Lesart nach Lin 2025 gegen analoge oder performative Setzungen gestellt, treten genau jene Brüche und "
    "Ausschlüsse hervor, aus denen sich tragfähige Themen für die Projektposter formulieren lassen. Für den Einstieg in "
    "die erste Hälfte liegt damit die zentrale didaktische Entscheidung bei Ihnen: Entweder bauen Sie die Exploration "
    "schrittweise von der Sprach- über die Bildlogik hin zu kultureller Indifferenz und Dekonstruktion auf, was "
    "analytische Klarheit schafft, anfangs aber stärker vorstrukturiert wirkt, oder Sie setzen eine irritierende "
    "bildlich-analoge Konfrontation mit kultureller Indifferenz an den Seminarauftakt, um die Wahrnehmungskrise zunächst "
    "unmittelbar sinnlich auszulösen und die Sprach- und Bildschichten erst rückwärts aus dieser Reibung heraus "
    "aufzuschließen."
)

REPLAY_TURN18_STEPS = [
    "Sprachmodelle und Wahrnehmungskrise (Sitzungen 1–2) — Ausgangspunkt ist die Erfahrung, wie Sprachmodelle Bedeutung statistisch berechnen und Wahrscheinlichkeit als Plausibilität ausgeben; im Transformers Lab werden Zeichenzerlegung im Tokenizer, verdeckte Rahmungen in System Prompts und lineare Richtungssteuerungen in Representation Engineering unmittelbar gegen eigene Begriffsskizzen und Alltagssprache geprüft.",
    "Bildlogik und Rechenbahn (Sitzungen 3–4) — Darauf baut der Übergang von sprachlichen Vektoren zu Bildkacheln auf; über die Überblickskarte des Latent Lab, Denoising Archaeology und Attention Cartography verfolgen die Gruppen den Weg vom Text-Encoder über das Entrauschen bis zur Bildfläche und zeichnen eigene Weiterführungen auf ausgedruckte Zwischenschritte als analoge Gegenprobe.",
    "Biases und kulturelle Indifferenz (Sitzungen 5–6) — Mit geschärftem Blick auf die zugrundeliegende Bild-Sprach-Kopplung untersuchen die Gruppen in Stereotypen-Analyse, Sprachverständnis und Mean Images systematisch Auslassungen und statistische Normalfälle und konfrontieren diese Serien mit eigenen Fotografien, Archivbildern und Beobachtungsprotokollen.",
    "Scharnier: Dekonstruktion und Themenfindung (Sitzung 7) — Als Übergang in die zweite Semesterhälfte überdehnen die Gruppen gezielt Modellgrenzen über Encoder Fusion, Composable Diffusion oder Concept Algebra gegen eigene analoge oder performative Setzungen, markieren produktive Brüche und verdichten daraus eine tragfähige Forschungsfrage samt vorläufigem Untersuchungsaufbau.",
    "Eigenständige Forschung, Gegenproben und Rückkopplung (Sitzungen 8–11) — Die Gruppen setzen ihr gewähltes Forschungsdesign in Canvas Workflow, im Latent Lab oder in einem analog-digitalen Vermittlungsversuch um, sichern sämtliche verworfene Varianten samt Parametern und nutzen die Zwischenkritik in Sitzung 10 als verbindliche Rückkopplungsschleife zum Nachschärfen von Fragestellung oder Gegenprobe.",
    "Verdichtung, Projektposter und Kolloquium (Sitzungen 12–14) — Die dokumentierten Vergleichsreihen, analogen Gegenproben und Methodenbelege werden zu einer argumentativen Posterstruktur montiert, im kollegialen Lektorat auf Trennschärfe zwischen Beobachtung und Deutung geprüft und im abschließenden Kolloquium diskutiert.",
]
REPLAY_TURN18_PURPOSE = (
    "Lineare und an der Forschungsphase rückgekoppelte Ablaufstruktur für ein Masterseminar Kunstpädagogik in "
    "Forschungsgruppen von zwei bis drei Studierenden, in dem eigene nicht-digitale Wahrnehmungssetzungen durchgehend "
    "gegen kontrollierte Modell-Experimente gelesen werden."
)
REPLAY_TURN18_USER = "Gib mir diese Idee als Flussdiagramm."
REPLAY_TURN18_REPLY = (
    "Für die Arbeitsfläche wird ein schematischer Flussdiagramm-Entwurf erzeugt, der den Bogen von der explorativen "
    "ersten Hälfte über das dekonstruktive Scharnier bis zum Projektposter als visuelles Arbeitsbild sichtbar macht — "
    "zugleich als vorläufiger Entwurf, dessen erzeugte Schrift und Pfeilführung sich unmittelbar auf Lesbarkeit und "
    "mögliche Auslassungen prüfen lassen. Da ein Bildmodell keine bearbeitbare Strukturdatei ausgibt, liegt derselbe "
    "Fluss daneben als kopier- und überarbeitbare Ablaufkarte vor, die die technische Schicht bewusst in die einzelnen "
    "Explorationsstationen einwebt und die analoge Praxis als durchgehende Gegenebene mitführt.\n\n"
    "[[PLAN: Ablaufstruktur: Explorative erste Hälfte zum Projektposter (14 × 90 Min.)]]\n"
    f"Zweck: {REPLAY_TURN18_PURPOSE}\n"
    + "\n".join(f"{i + 1}. {s}" for i, s in enumerate(REPLAY_TURN18_STEPS))
    + "\n[[/PLAN]]\n\n"
    "Entscheidend für die weitere Ausarbeitung ist nun, ob der gezeichnete Übergang zwischen Sitzung eins und sieben "
    "als streng lineare Abfolge von der Sprache zum Bild stehen bleiben soll oder ob bereits zu Beginn eine kurze "
    "analog-bildliche Konfrontation vor die Sprachmodelle geschaltet wird, um die Wahrnehmungskrise zunächst "
    "unmittelbar sinnlich erfahrbar zu machen."
)


def _dialog_events(user_text, assistant_text):
    return [
        {"v": 1, "seq": 1, "type": "journal", "payload": {"action": "created", "label": None}},
        {"v": 1, "seq": 2, "type": "dialog", "payload": {"role": "user", "content": user_text, "lang": "de"}},
        {"v": 1, "seq": 3, "type": "dialog", "payload": {"role": "assistant", "content": assistant_text, "lang": "de"}},
    ]


def test_together_real_journal_replay_across_four_viewports():
    viewports = ((1280, 800), (1300, 1000), (1440, 900), (2056, 1200))
    journals = {
        "replay_turn5": _dialog_events(REPLAY_TURN5_USER, REPLAY_TURN5_REPLY),
        "replay_turn15": _dialog_events(REPLAY_TURN15_USER, REPLAY_TURN16_REPLY),
        "replay_turn18": _dialog_events(REPLAY_TURN18_USER, REPLAY_TURN18_REPLY),
    }
    turn18_board = {
        "placements": {
            "gen-flow-18": {"zone": "center", "origin": "agent", "turn": 6},
            "plan-0": {"zone": "center", "origin": "agent", "turn": 6},
            "entity-kept-1": {"zone": "user", "origin": "agent", "turn": 1},
            "entity-ag-1": {"zone": "agent", "origin": "agent", "turn": 1},
            "entity-ag-2": {"zone": "agent", "origin": "agent", "turn": 6},
        },
        "keptOrder": ["entity-kept-1"],
        "turnCounter": 6,
        "userShelfFolded": False,
        "agentShelfFolded": False,
        "media": [{
            "id": "gen-flow-18",
            "brought": False,
            "outputUrl": "/api/media/image/run_replay_18/0",
            "mediaType": "image",
            "runId": "run_replay_18",
            "error": False,
            "isFavorited": False,
            "intentId": "mi_replay_18",
            "motivation": "Visuelle Skizze des Seminarablaufs",
            "prompt": "Schematisches Flussdiagramm",
            "configId": "diagram",
            "createdAt": 1700000000000,
        }],
        "compositions": [],
        "graphs": [],
        "entities": [
            {
                "id": "entity-kept-1",
                "key": "doc:wahrnehmung_2025",
                "kind": "document",
                "name": "Doppelte Wahrnehmungskrise und ästhetische Bildung",
                "detail": "Ästhetische Praxis als kritische Rekonstruktion.",
                "facts": ["Jörissen et al. · 2025"],
            },
            {
                "id": "entity-ag-1",
                "key": "doc:jalhed-and-rylander-2026-world-3-revisited-artistic-research-in-the-age-of-de",
                "kind": "document",
                "name": "World 3 revisited: artistic research in the age of (de)generative AI",
                "detail": (
                    "The authors stress the distinction between artistic *solutions* (artworks) and artistic "
                    "*problems*, drawing on Edgar Wind: problems are not anchored in empirical situations and "
                    "are usually recognised only after the fact, through \"speculative reflection\" rather than "
                    "\"abstract reconstruction.\" An *artform* is redefined as a conceptual challenge — "
                    "idea-specific rather than media-specific — that can be verbalised, discussed, and criticised "
                    "objectively. Because dominant materialist and new materialist ontologies in artistic research "
                    "cannot accommodate media-transcendent problems, the authors turn to Popper. They also note "
                    "artists' graded approaches to technology (mastering, exploring, ignoring,…"
                ),
                "facts": ["Hedvig Jalhed, Mattias Rylander · 2026"],
            },
            {
                "id": "entity-ag-2",
                "key": "doc:meyer_2019",
                "kind": "document",
                "name": "PIAER: Post-Internet Arts Education Research",
                "detail": "Postdigitale Theoriebildung.",
                "facts": ["Meyer et al. · 2019"],
            },
        ],
        "memos": [],
        "plans": [{
            "id": "plan-0",
            "type": "plan",
            "title": "Ablaufstruktur: Explorative erste Hälfte zum Projektposter (14 × 90 Min.)",
            "purpose": REPLAY_TURN18_PURPOSE,
            "steps": REPLAY_TURN18_STEPS,
            "extra": [],
            "createdAt": 1700000000000,
        }],
        "intents": ["mi_replay_18"],
    }
    cases = [
        {"id": "turn5", "browserId": "replay5", "journalId": "replay_turn5", "board": None,
         "checkUserExpand": False, "checkHeldPlan": False, "tailNeedle": "strukturieren sollen."},
        {"id": "turn15_16", "browserId": "replay15", "journalId": "replay_turn15", "board": None,
         "checkUserExpand": True, "checkHeldPlan": False, "tailNeedle": "aufzuschließen."},
        {"id": "turn18", "browserId": "replay18", "journalId": "replay_turn18", "board": turn18_board,
         "checkUserExpand": False, "checkHeldPlan": True, "tailNeedle": "erfahrbar zu machen."},
    ]
    spec = {"viewports": [list(v) for v in viewports], "locale": "de", "cases": cases}
    dossiers = {
        "jalhed-and-rylander-2026-world-3-revisited-artistic-research-in-the-age-of-de": {
            "doc_id": "jalhed-and-rylander-2026-world-3-revisited-artistic-research-in-the-age-of-de",
            "title": "World 3 revisited: artistic research in the age of (de)generative AI",
            "authors": "Hedvig Jalhed, Mattias Rylander",
            "year": "2026",
            "quelle": "Humanities and Social Sciences Communications (Springer Nature), https://doi.org/10.1057/s41599-026-08964-5",
            "url": "",
            "profile": (
                "- Open-access scholarly article addressing debates on AI and art, distinguishing "
                "artistic *solutions* (artworks) from artistic *problems* and framing an *artform* "
                "as an idea-specific conceptual challenge capable of critical discussion."
            ),
            "sections": [
                {
                    "heading": "Starting Points: Artistic Problems vs. Solutions (p. 2)",
                    "body": (
                        "The authors contrast artistic *solutions* with artistic *problems* and "
                        "propose shifting attention from artefact output to conceptual inquiry."
                    ),
                },
                {
                    "heading": "The Four Sequential Criteria (pp. 5-6)",
                    "body": (
                        "Four sequential criteria trace how artistic research operates by "
                        "exposing and problematising assumptions rather than merely replicating outputs."
                    ),
                },
            ],
            "glossary": [],
        }
    }
    with LayoutFrontend("adult", journals=journals, dossiers=dossiers) as frontend:
        measurements = _drive(frontend, "together_replay", spec, 180)["measurements"]

    tail_by_case = {c["id"]: c["tailNeedle"] for c in cases}
    findings = []
    for m in measurements:
        cid = m["caseId"]
        vp = m["viewport"]
        where = f"replay {cid} {vp[0]}x{vp[1]}"
        init = m["initial"]
        bot = m["atBottom"]

        if init["splitterCount"] != 0:
            findings.append(f"{where}: deprecated .stage-splitter present")
        if init["exchangeGridCount"] != 0 or init["roleTagCount"] != 0:
            findings.append(f"{where}: legacy two-column .exchange-grid or .turn-role-tag present")
        if not init["turn"] or init["turn"]["width"] > 690:
            findings.append(f"{where}: reading sheet width exceeds 68ch measure ({init['turn']})")
        if not init["write"] or init["write"]["bottom"] > vp[1] or init["write"]["top"] < 0:
            findings.append(f"{where}: open write line not immediately visible in viewport ({init['write']})")
        if not init["liftBtn"] or init["liftBtn"]["bottom"] > vp[1] or init["liftBtn"]["top"] < 0:
            findings.append(f"{where}: header lift button not immediately visible in viewport ({init['liftBtn']})")
        if m["afterFocus"]["centerScrollTop"] != 0:
            findings.append(f"{where}: focusCompose shifted centerColumn.scrollTop to {m['afterFocus']['centerScrollTop']}")

        # Final pedagogical question must be 100% unclipped inside .sheet-scroller at scrollTopMax
        tail = tail_by_case[cid]
        if not bot["lastSentText"].endswith(tail):
            findings.append(f"{where}: last sentence {bot['lastSentText']!r} does not end with {tail!r}")
        if not bot["lastSentRect"] or not bot["scroller"]:
            findings.append(f"{where}: missing lastSentRect or scroller at bottom")
        else:
            if bot["lastSentRect"]["bottom"] > bot["scroller"]["bottom"] + 2:
                findings.append(
                    f"{where}: final sentence clipped below scroller ({bot['lastSentRect']['bottom']} > {bot['scroller']['bottom']})"
                )
            if bot["lastSentRect"]["bottom"] > bot["write"]["top"] + 2:
                findings.append(f"{where}: final sentence overlaps bottom write line")

        if cid in ("turn5", "turn15_16") and init["table"] is not None:
            findings.append(f"{where}: solo turn rendered a framed .together-table box")

        if cid == "turn15_16":
            if not init["userWords"] or init["userWords"]["height"] > 80:
                findings.append(f"{where}: 429-char user question was not clamped to <=3 lines ({init['userWords']})")
            if m["userExpandedHeight"] is not None and init["userWords"] and vp[0] <= 1440:
                if m["userExpandedHeight"] <= init["userWords"]["height"]:
                    findings.append(f"{where}: clicking 429-char user question did not expand its height")

        if cid == "turn18":
            if not init["table"] or not init["deck"]:
                findings.append(f"{where}: Turn 18 stage missing")
            else:
                if init["deck"]["scrollHeight"] > init["deck"]["clientHeight"] + 2:
                    findings.append(
                        f"{where}: Turn 18 stage-deck scrolled ({init['deck']['scrollHeight']} > {init['deck']['clientHeight']})"
                    )
                if init["planStepCount"] != 6 or not init["planStepsVisibleInDeck"]:
                    findings.append(
                        f"{where}: not all 6 phase heads visible in show size (count={init['planStepCount']}, visible={init['planStepsVisibleInDeck']})"
                    )
            held = m["held"]
            if not held or not held["openHeld"]["heldShown"] or held["openHeld"]["fullStepCount"] != 6 or held["openHeld"]["phaseHeadCount"] != 6:
                findings.append(f"{where}: clicking plan card did not open full-text 6-phase held view ({held})")
            elif not held["openHeld"]["writeShown"] or held["openHeld"]["writeRect"]["bottom"] > vp[1]:
                findings.append(f"{where}: bottom write line disappeared while holding plan card ({held['openHeld']})")
            elif vp[0] >= 2000 and held["openHeld"]["heldRect"]["width"] < 840:
                findings.append(f"{where}: focused plan card did not use wide space ({held['openHeld']['heldRect']})")
            if held and (held["afterEscape"]["heldCount"] != 0 or held["afterEscape"]["stagePlanCount"] != 1):
                findings.append(f"{where}: Escape did not return plan card to stage ({held['afterEscape']})")
            if held and (held["afterBackdropClick"]["heldCount"] != 0 or held["afterBackdropClick"]["stagePlanCount"] != 1):
                findings.append(f"{where}: backdrop click did not return plan card to stage ({held['afterBackdropClick']})")
            lib_focus = held.get("libraryFocus") if held else None
            if not lib_focus or not lib_focus["shown"]:
                findings.append(f"{where}: clicking Agent-Regal library row did not open focused library card ({lib_focus})")
            else:
                if not lib_focus["hasUnclippedEnd"] or not lib_focus["hasCriteria"] or lib_focus["hasRawAsterisk"]:
                    findings.append(f"{where}: focused library card still abbreviated or unformatted ({lib_focus})")
                if lib_focus["heldRect"]["bottom"] > lib_focus["writeRect"]["top"] + 2:
                    findings.append(f"{where}: focused library card overflowed bottom write line ({lib_focus})")
                if lib_focus["afterCloseHeldCount"] != 0 or lib_focus["afterCloseAgentCount"] != 2:
                    findings.append(f"{where}: closing library focus via × disturbed Agent-Regal items ({lib_focus})")
            reload_chk = held.get("reloadCheck") if held else None
            if not reload_chk:
                findings.append(f"{where}: missing reloadCheck measurement")
            else:
                imm = reload_chk["afterImmediateReload"]
                bare = reload_chk["afterReloadWithoutCopy"]
                if imm["userShelfCount"] != 2 or imm["agentShelfCount"] != 1 or imm["stagePlanCount"] != 1:
                    findings.append(f"{where}: immediate page reload lost shelf or stage items ({imm})")
                if bare["userShelfCount"] != 2 or bare["agentShelfCount"] != 1 or bare["stagePlanCount"] != 1:
                    findings.append(
                        f"{where}: a page reload with nothing kept on the device lost shelf or stage items ({bare})")

    assert not findings, "\n".join(findings)
