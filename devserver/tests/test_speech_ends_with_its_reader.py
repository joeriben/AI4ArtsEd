#!/usr/bin/env python3
"""A voice that is stopped stops speaking (UCD-965, 2026-12-28).

Instruction of the project lead, Paperclip UCD-771, comment a1abb6f0: a run is
to be stoppable "direkt am Start-Icon; überall wo es realisierbar ist". The
Voices surface could not: /api/speech answered with one WAV and never learned
that its reader had gone. What stands here:

- the answer every other caller gets (useSpeech.ts, ai_persona.vue, the speak
  buttons) is the one it was, header for header;
- with "enable_streaming" the same utterance travels in the last frame of a
  stream, with the same checks, the same refusals and the same marking;
- a stream that closes ends the synthesis, in each of the four synthesisers,
  before it began and in the middle of it, and a stop that comes after the end
  touches nothing;
- the stop is the reader's own connection. No route takes a name for it, so
  one reader cannot end another's utterance.

No synthesiser, no worker and no card is reached: the four are stand-ins, or
the platform's own code around stand-ins.

Run: pytest devserver/tests/test_speech_ends_with_its_reader.py -q
"""
import asyncio
import base64
import contextlib
import importlib.util
import json
import sys
import threading
import time
import types
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import my_app.routes.speech_routes as routes
import my_app.services.watermark_service as watermark
from my_app.services import generation_abort as GA
from my_app.services import stoppable_process
from my_app.services import streaming_response as SR
from schemas.engine import pipeline_executor as PE
from test_speech_checks import (AT_THE_INTAKE, BEFORE_THE_MODEL, SPEECH,  # noqa: F401
                                client, ran)
from test_start_icon_cancel import _wait_for

REPO = Path(__file__).resolve().parents[2]
SENTENCE = {"text": "Ein Haus am See.", "language": "de"}


@pytest.fixture
def marked(monkeypatch, ran):  # noqa: F811
    """The marking, recorded; the mark itself is a suffix the tests can see."""
    calls = []

    def mark(audio, entity_type, metadata=None):
        calls.append((audio, entity_type, metadata))
        return audio + b"+marked"

    monkeypatch.setattr(watermark, "watermark_media_bytes", mark)
    return calls


def _last_frame(response):
    body = response.get_data(as_text=True)
    frames = [f for f in body.split("\n\n") if "event: complete" in f]
    assert len(frames) == 1, body
    data = next(line for line in frames[0].splitlines() if line.startswith("data: "))
    return json.loads(data[len("data: "):])


# ---------------------------------------------------------------------------
# The answer every other caller gets
# ---------------------------------------------------------------------------

def test_the_plain_answer_is_the_one_it_was(client, ran, marked):  # noqa: F811
    res = client.post(SPEECH, json=SENTENCE)
    assert res.status_code == 200
    assert res.data == b"RIFF+marked"
    assert [(k, v) for k, v in res.headers] == [
        # The stand-in's mark is not the platform's, and the name says so.
        ("Content-Disposition", 'inline; filename="speech_ai_generated.wav"'),
        ("Content-Length", "11"),
        ("Cache-Control", "no-store"),
        ("X-Speech-Seed", "7"),
        ("X-Speech-Voice", "even"),
        ("X-Speech-F0", "110.0"),
        ("X-Speech-Language", "de"),
        ("Access-Control-Expose-Headers",
         "X-Speech-Seed, X-Speech-Voice, X-Speech-F0, X-Speech-Language"),
        ("Content-Type", "audio/wav"),
    ]


@pytest.mark.parametrize("body,status", [
    ({"text": ""}, 400),
    ({"text": "x" * 4001}, 413),
    ({"text": "a", "system": "nobody"}, 400),
    ({"text": f"a {AT_THE_INTAKE}", "language": "de"}, 403),
    ({"text": f"a {BEFORE_THE_MODEL}", "language": "de"}, 403),
])
def test_a_refusal_says_the_same_on_both_ways(client, ran, body, status):  # noqa: F811
    plain = client.post(SPEECH, json=body)
    assert plain.status_code == status
    streamed = client.post(SPEECH, json={**body, "enable_streaming": True})
    if streamed.mimetype == "text/event-stream":
        frame = _last_frame(streamed)
        assert (frame["http_status"], frame["body"]) == (status, plain.get_json())
    else:  # refused before the run: one plain body, which the client reads too
        assert (streamed.status_code, streamed.get_json()) == (status, plain.get_json())


# ---------------------------------------------------------------------------
# The same utterance in the last frame of a stream
# ---------------------------------------------------------------------------

def test_the_streamed_answer_carries_the_same_utterance(client, ran, marked):  # noqa: F811
    res = client.post(SPEECH, json={**SENTENCE, "enable_streaming": True})
    assert res.mimetype == "text/event-stream"
    frame = _last_frame(res)
    assert frame["http_status"] == 200
    assert base64.b64decode(frame["body"].pop("audio_base64")) == b"RIFF+marked"
    assert frame["body"] == {"success": True, "mime": "audio/wav",
                             "filename": "speech_ai_generated.wav", "seed": 7, "voice": "even", "f0_hz": 110.0, "language": "de"}


def test_both_ways_pass_the_same_checks_and_the_same_marking(client, ran, marked):  # noqa: F811
    client.post(SPEECH, json=SENTENCE)
    plain, plain_marks = list(ran), list(marked)
    ran.clear(), marked.clear()
    client.post(SPEECH, json={**SENTENCE, "enable_streaming": True}).get_data()
    assert ran == plain and [r[0] for r in plain] == ["intake", "before_model", "speak"]
    assert marked == plain_marks and len(marked) == 1


# ---------------------------------------------------------------------------
# The stop, through the route
# ---------------------------------------------------------------------------

class HeldVoice:
    """A synthesiser at work until its run is stopped, asking as the backends
    ask (generation_abort.end_if_stopped)."""

    def __init__(self):
        self.started = threading.Semaphore(0)
        self.ended = []
        self.release = threading.Event()

    async def execute_pipeline(self, config_name, input_text, safety_level, **_):
        self.started.release()
        end = time.time() + 20
        while time.time() < end and not self.release.is_set():
            try:
                GA.end_if_stopped()
            except GA.RunStopped:
                self.ended.append(input_text)
                raise
            await asyncio.sleep(0.01)
        return types.SimpleNamespace(success=True, metadata={
            "audio_data": base64.b64encode(b"RIFF").decode(), "seed": 7, "voice": "even",
            "f0_hz": 110.0})


@pytest.fixture
def held(monkeypatch, ran):  # noqa: F811
    voice = HeldVoice()
    monkeypatch.setattr(PE, "executor", voice)
    return voice


def _stream(client, body):  # noqa: F811
    return client.post(SPEECH, json={**body, "enable_streaming": True}, buffered=False)


def test_a_stream_that_closes_ends_the_synthesis(client, held, marked, caplog):  # noqa: F811
    res = _stream(client, SENTENCE)
    frames = iter(res.response)
    next(frames)
    assert held.started.acquire(timeout=10), "the synthesiser was never asked"
    with caplog.at_level("INFO"):
        res.response.close()
        assert _wait_for(lambda: held.ended == ["Ein Haus am See."]), "the synthesis ran on"
        assert _wait_for(lambda: "nothing is answered" in caplog.text
                         or "its work ended with it" in caplog.text)
    assert marked == [], "a sound nobody hears was marked"
    assert not [r for r in caplog.records if r.levelname in ("WARNING", "ERROR")], \
        [r.getMessage() for r in caplog.records]


def test_one_readers_stop_leaves_the_others_utterance_alone(held, marked):
    """Two readers at once, each with the leaving signal of its own stream."""
    watched = GA.ends_with_its_reader(kind="speech", label="SPEECH")(routes._utterance_in_a_frame)
    gone, answers, threads = {}, {}, []
    for text in ("Die erste.", "Die zweite."):
        gone[text] = threading.Event()
        asked = dict(text=text, language="de", voice="", safety_level="youth", system="supertonic")
        threads.append(threading.Thread(target=lambda t=text, a=asked: answers.setdefault(
            t, watched(a, client_gone=gone[t])), daemon=True))
        threads[-1].start()
    assert held.started.acquire(timeout=10) and held.started.acquire(timeout=10)
    gone["Die erste."].set()
    assert _wait_for(lambda: held.ended == ["Die erste."])
    time.sleep(0.6)  # past the watcher's next look
    assert held.ended == ["Die erste."]
    held.release.set()
    for thread in threads:
        thread.join(10)
    assert answers["Die erste."] == GA.stopped_answer()
    assert answers["Die zweite."][1] == 200


def test_no_route_takes_a_name_to_stop_an_utterance_by():
    """The connection is the stop. A route that took an id would need an owner."""
    source = Path(routes.__file__).read_text(encoding="utf-8")
    assert "cancel" not in source.lower()


def test_a_run_stopped_before_it_began_asks_nobody(ran):  # noqa: F811
    gone = threading.Event()
    gone.set()
    asked = dict(text="Ein Haus.", language="de", voice="", safety_level="youth",
                 system="supertonic")
    watched = GA.ends_with_its_reader(kind="speech", label="SPEECH")(routes._utterance_in_a_frame)
    assert watched(asked, client_gone=gone) == GA.stopped_answer()
    assert ran == [], "a stopped run still reached a check or a voice"


def test_a_check_broken_off_by_the_stop_is_no_refusal(ran, monkeypatch, caplog):  # noqa: F811
    """The gate withholds what it could not check. For a run that was stopped
    that is no verdict, and nothing is written down as one."""
    left = threading.Event()

    def broken_off(fields, *, level):
        left.set()
        assert _wait_for(GA.current_run_aborted, 5.0)
        return routes.check_before_model({"text": BEFORE_THE_MODEL}, level=level)

    monkeypatch.setattr(routes, "check_intake_texts", broken_off)
    asked = dict(text="Ein Haus.", language="de", voice="", safety_level="youth",
                 system="supertonic")
    watched = GA.ends_with_its_reader(kind="speech", label="SPEECH")(routes._utterance_in_a_frame)
    with caplog.at_level("INFO"):
        assert watched(asked, client_gone=left) == GA.stopped_answer()
    assert "refused" not in caplog.text
    assert "speak" not in [r[0] for r in ran]


def test_a_stop_after_the_end_touches_nothing(client, ran, marked):  # noqa: F811
    res = _stream(client, SENTENCE)
    body = "".join(f.decode() if isinstance(f, bytes) else f for f in res.response)
    assert '"http_status":200' in body
    res.response.close()
    again = client.post(SPEECH, json={**SENTENCE, "enable_streaming": True})
    assert _last_frame(again)["http_status"] == 200


# ---------------------------------------------------------------------------
# The four synthesisers
# ---------------------------------------------------------------------------

@contextlib.contextmanager
def _a_run(run_id):
    token = GA.CURRENT_RUN_ID.set(run_id)
    try:
        yield run_id
    finally:
        GA.CURRENT_RUN_ID.reset(token)
        GA.unmark(run_id)


def test_supertonic_leaves_between_two_flow_steps(monkeypatch):
    np = pytest.importorskip("numpy")
    from my_app.services import supertonic_backend as SB

    steps = []

    class Estimator:
        def run(self, *_):
            steps.append(1)
            if len(steps) == 3:
                GA.mark("speech_s")
            return [0]

        def get_inputs(self):
            return "inputs"

    class Tts:
        sample_rate = 44100

        def __init__(self):
            self.model = types.SimpleNamespace(vector_est_ort=Estimator())

        def synthesize(self, total_steps=8, **_):
            for _ in range(total_steps):
                self.model.vector_est_ort.run(None, {})
            return np.zeros((1, 4410), dtype=np.float32), None

    tts = Tts()
    SB._ask_before_every_flow_step(tts)
    assert tts.model.vector_est_ort.get_inputs() == "inputs", "the session is still itself"
    backend = SB.SupertonicBackend()
    backend._tts = tts
    monkeypatch.setattr(backend, "_style", lambda *_: object())
    monkeypatch.setattr(backend, "_f0_median", lambda *_: 200.0)
    monkeypatch.setattr(backend, "_to_wav", lambda *_: b"RIFF")

    with _a_run("speech_s"), pytest.raises(GA.RunStopped):
        asyncio.run(backend.synthesize("Ein Haus.", "de", "even", steps=8))
    assert len(steps) == 3, "the synthesis went on after the stop"
    assert not SB._synth_lock.locked(), "a stopped utterance kept the next one waiting"

    # A run that was stopped while it waited for its turn never begins.
    steps.clear()
    with _a_run("speech_t"):
        GA.mark("speech_t")
        with pytest.raises(GA.RunStopped):
            asyncio.run(backend.synthesize("Ein Haus.", "de", "even", steps=8))
    assert steps == []

    # And outside a stopped run nothing changed.
    wav, seed, *_ = asyncio.run(backend.synthesize("Ein Haus.", "de", "even", seed=5, steps=8))
    assert (wav, seed, len(steps)) == (b"RIFF", 5, 8)


@pytest.mark.parametrize("module,cls", [("piper_backend", "piper"), ("espeak_backend", "espeak")])
def test_the_two_programs_run_through_the_stoppable_call(module, cls):
    source = (REPO / "devserver" / "my_app" / "services" / f"{module}.py").read_text(encoding="utf-8")
    body = source[source.index("async def synthesize"):]
    assert 'run_unless_stopped(command, text.encode("utf-8"))' in body
    assert "subprocess.run(" not in body


def test_a_program_is_killed_with_its_run(monkeypatch):
    started = []
    real = stoppable_process.subprocess.Popen

    def popen(*args, **kwargs):
        started.append(real(*args, **kwargs))
        return started[-1]

    monkeypatch.setattr(stoppable_process.subprocess, "Popen", popen)
    with _a_run("speech_p"):
        threading.Timer(0.3, GA.mark, args=("speech_p",)).start()
        before = time.time()
        with pytest.raises(GA.RunStopped):
            stoppable_process.run_unless_stopped([sys.executable, "-c", "import time; time.sleep(30)"], b"x")
        assert time.time() - before < 5
        assert started[0].poll() is not None, "the program outlived its run"
        # Stopped already: no further program is started.
        with pytest.raises(GA.RunStopped):
            stoppable_process.run_unless_stopped([sys.executable, "-c", "pass"], b"")
    assert len(started) == 1


def test_a_program_nobody_stops_answers_as_before():
    """Longer than one look at the run, with more input and output than a pipe
    holds: everything arrives, as with subprocess.run."""
    given = b"abc" * 100_000
    code = ("import sys, time; d = sys.stdin.buffer.read(); time.sleep(0.6); "
            "sys.stdout.buffer.write(d); sys.stderr.write('said'); sys.exit(3)")
    done = stoppable_process.run_unless_stopped([sys.executable, "-c", code], given)
    assert (done.returncode, done.stdout, done.stderr) == (3, given, b"said")


# --- VoxCPM2: the platform's side ------------------------------------------

class _Worker:
    """A VoxCPM2 worker as the platform meets it: /speak answers when the
    utterance is over, /cancel ends it, unless the worker is an old one."""

    def __init__(self, knows_the_stop=True):
        self.asked, self.stops, self.stopped = [], [], threading.Event()
        self.speaking = threading.Event()
        worker = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *_):
                pass

            def _answer(self, status, payload):
                raw = json.dumps(payload).encode()
                self.send_response(status)
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)

            def do_GET(self):  # noqa: N802
                self._answer(200, {"loaded": True, "model": "m"})

            def do_POST(self):  # noqa: N802
                body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                if self.path == "/cancel":
                    if not knows_the_stop:
                        self._answer(404, {"error": "not found"})
                        return
                    worker.stops.append(body)
                    worker.stopped.set()
                    self._answer(200, {"cancelled": True})
                    return
                worker.asked.append(body)
                worker.speaking.set()
                worker.stopped.wait(20 if knows_the_stop else 1.5)
                self._answer(499, {"error": "the run was stopped"})

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.url = "http://127.0.0.1:%d" % self.server.server_address[1]
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def close(self):
        self.stopped.set()
        self.server.shutdown()
        self.server.server_close()


@pytest.fixture
def lease(monkeypatch):
    """The card's turn, recorded: when it was taken and when given back."""
    from my_app.services import gpu_lease_client
    turns = []

    @contextlib.asynccontextmanager
    async def gpu_lease(*_, **__):
        turns.append("taken")
        try:
            yield "token"
        finally:
            turns.append("back")

    monkeypatch.setattr(gpu_lease_client, "gpu_lease", gpu_lease)
    return turns


def _voxcpm(url):
    from my_app.services.voxcpm_backend import VoxCPMBackend
    backend = VoxCPMBackend()
    backend.base_url = url
    return backend


def test_voxcpm_is_told_whose_utterance_to_end(lease):
    worker = _Worker()
    try:
        with _a_run("speech_v"):
            def stop():
                assert worker.speaking.wait(10)
                GA.mark("speech_v")
            threading.Thread(target=stop, daemon=True).start()
            with pytest.raises(GA.RunStopped):
                asyncio.run(_voxcpm(worker.url).synthesize("Ein Haus.", "de"))
        assert worker.asked[0]["run_label"] == "speech_v"
        assert worker.stops == [{"run_label": "speech_v"}], "asked once, for this run"
        assert lease == ["taken", "back"]
    finally:
        worker.close()


def test_a_worker_that_takes_no_stop_keeps_the_card_until_it_has_spoken(lease, caplog):
    """The lease covers the card for as long as the worker uses it. A worker
    from before the stop speaks on; giving its turn back early would hand the
    card to the next run while it is still in use."""
    worker = _Worker(knows_the_stop=False)
    try:
        with _a_run("speech_w"):
            def stop():
                assert worker.speaking.wait(10)
                GA.mark("speech_w")
            threading.Thread(target=stop, daemon=True).start()
            before = time.time()
            with pytest.raises(GA.RunStopped):
                asyncio.run(_voxcpm(worker.url).synthesize("Ein Haus.", "de"))
            assert time.time() - before > 1.2
        assert lease == ["taken", "back"]
        assert "takes no stop" in caplog.text
    finally:
        worker.close()


def test_voxcpm_stopped_in_the_queue_never_speaks(lease):
    worker = _Worker()
    try:
        with _a_run("speech_q"):
            GA.mark("speech_q")
            with pytest.raises(GA.RunStopped):
                asyncio.run(_voxcpm(worker.url).synthesize("Ein Haus.", "de"))
        assert worker.asked == [] and lease == ["taken", "back"]
    finally:
        worker.close()


def test_voxcpm_stops_waiting_for_a_worker_that_still_loads(monkeypatch):
    backend = _voxcpm("http://127.0.0.1:9")
    backend._health_interval = 0.01
    monkeypatch.setattr(backend, "_health", lambda: {"loaded": False, "error": "", "gate": "held"})
    with _a_run("speech_l"):
        threading.Timer(0.2, GA.mark, args=("speech_l",)).start()
        with pytest.raises(GA.RunStopped):
            backend._wait_for_ready(time.time())


# --- VoxCPM2: the worker's side --------------------------------------------

@pytest.fixture
def worker():
    torch = pytest.importorskip("torch")
    pytest.importorskip("soundfile")
    spec = importlib.util.spec_from_file_location("voxcpm_worker_stop", REPO / "voxcpm_service" / "server.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    class Model:
        """The library as far as the worker calls it: one projection per step."""

        def __init__(self):
            self.lm_to_dit_proj = torch.nn.Linear(1, 1)
            self.steps, self.at_work = 0, threading.Event()
            self.length = 10

        @staticmethod
        def text_tokenizer(text):
            return text.split()

        def generate_with_prompt_cache(self, **_):
            with torch.inference_mode():
                for _ in range(self.length):
                    self.lm_to_dit_proj(torch.zeros(1))
                    self.steps += 1
                    self.at_work.set()
                    if self.length > 10:
                        time.sleep(0.005)
            return torch.zeros(1, 480), None, torch.zeros(1, 1)

        @staticmethod
        def merge_prompt_cache(_cache, text, feat):
            return {"prompt_text": text, "audio_feat": feat}

    model = Model()
    module._ask_before_every_step(model)
    module._model = types.SimpleNamespace(tts_model=model)
    module._sample_rate, module._max_length = 48000, 4096
    server = ThreadingHTTPServer(("127.0.0.1", 0), module.Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield module, model, "http://127.0.0.1:%d" % server.server_address[1]
    server.shutdown()
    server.server_close()


def test_the_worker_leaves_the_model_at_its_next_step(worker):
    import requests
    _module, model, url = worker
    model.length = 4000  # 20 s of steps
    box = {}
    speaking = threading.Thread(target=lambda: box.setdefault("r", requests.post(
        f"{url}/speak", json={"text": "Ein Haus.", "run_label": "speech_a"}, timeout=30)))
    speaking.start()
    assert model.at_work.wait(10)
    assert requests.post(f"{url}/cancel", json={"run_label": "speech_b"}, timeout=5).status_code == 200
    time.sleep(0.2)
    assert speaking.is_alive(), "another run's stop ended this utterance"
    assert requests.post(f"{url}/cancel", json={"run_label": "speech_a"}, timeout=5).status_code == 200
    speaking.join(5)
    assert not speaking.is_alive(), "the worker spoke on"
    assert box["r"].status_code == 499 and model.steps < 4000

    # The next utterance is spoken whole.
    model.length, model.steps = 10, 0
    after = requests.post(f"{url}/speak", json={"text": "Ein Haus.", "run_label": "speech_c"}, timeout=30)
    assert after.status_code == 200 and after.content[:4] == b"RIFF" and model.steps == 10


def test_a_stop_before_the_utterance_and_a_caller_without_a_label(worker):
    import requests
    _module, model, url = worker
    requests.post(f"{url}/cancel", json={"run_label": "speech_d"}, timeout=5)
    assert requests.post(f"{url}/speak", json={"text": "Ein Haus.", "run_label": "speech_d"},
                         timeout=30).status_code == 499
    assert model.steps == 0
    assert requests.post(f"{url}/cancel", json={}, timeout=5).status_code == 400
    assert requests.post(f"{url}/speak", json={"text": "Ein Haus."}, timeout=30).status_code == 200


# ---------------------------------------------------------------------------
# A busy or failing voice is still said as one
# ---------------------------------------------------------------------------

def test_a_failure_of_a_run_nobody_stopped_is_still_a_failure(client, ran, monkeypatch):  # noqa: F811
    class Broken:
        async def execute_pipeline(self, *_, **__):
            return types.SimpleNamespace(success=False, error="Python chunk execution failed: no voice")

    monkeypatch.setattr(PE, "executor", Broken())
    plain = client.post(SPEECH, json=SENTENCE)
    frame = _last_frame(client.post(SPEECH, json={**SENTENCE, "enable_streaming": True}))
    assert (plain.status_code, plain.get_json()) == (503, {"success": False, "error": "no voice"})
    assert (frame["http_status"], frame["body"]) == (503, plain.get_json())


def test_the_streamed_work_takes_the_leaving_signal(monkeypatch, client):  # noqa: F811
    handed = {}

    def capture(data, run, *args, label, **_):
        handed.update(run=run, label=label)
        return "captured", 200

    monkeypatch.setattr(routes, "answered_either_way", capture)
    monkeypatch.setattr(routes, "resolve_safety_level", lambda: "youth")
    client.post(SPEECH, json={**SENTENCE, "enable_streaming": True})
    assert SR._asks_for_the_leaving_signal(handed["run"])
    assert handed["run"].work is routes._utterance_in_a_frame
