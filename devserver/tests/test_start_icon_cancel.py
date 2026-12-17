#!/usr/bin/env python3
"""The stop at the trigger reaches the card (UCD-771, 2026-12-14).

Instruction of the project lead, Paperclip UCD-771, comment a1abb6f0: a way to
stop a run is to be added "direkt am Start-Icon; überall wo es realisierbar
ist". The trigger in the bar (components/FlowRunButton.vue, `cancellable`)
aborts the run's request; for a streamed answer that closes the stream, and
the server reads a stream that closes as its reader leaving. What these tests
hold is that this leaving ENDS the work behind it, instead of the browser
merely ceasing to wait while the card computes on:

- Bias Research 1 and 2 (/api/text/bbq-probe, /api/text/bias-probe): the
  batch's prompt at ComfyUI is cancelled the moment the reader leaves, the run
  answers as stopped (never as a failed reading), and a batch whose run was
  stopped before it reached the model asks ComfyUI for nothing.
- Representation Engineering (/api/text/rep-engineering), the same.
- `generation_abort.ends_with_its_reader`: the decorated work declares the
  leaving signal, so the transport hands it on; leaving cancels every prompt
  the run noted at ComfyUI, and with `gpu_service` asks the GPU service once
  to stop the Diffusers run of the same run id. Without the signal (one plain
  JSON body) the work runs as before.
- The routes it now stands on: the Latent Lab's direct run
  (/api/schema/pipeline/direct), the Fusion Workbench, the three Crossmodal
  Lab generations and the two Mean Images routes; the variants loop asks no
  further round once its run is stopped. Inside the direct run, a stop during
  Encoder Fusion's T5 expansion (a language-model call the cancel does not
  reach) queues no generation, and a Denoising Archaeology run stopped after
  its frames were made writes no record into the sitting.

The ComfyUI client and the GPU service are stand-ins: nothing here reaches a
running service or a card.

Run: pytest devserver/tests/test_start_icon_cancel.py -q
"""
import inspect
import json
import sys
import threading
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pytest
from flask import Flask

from my_app.services import comfyui_ws_client as WS
from my_app.services import generation_abort as GA
from my_app.services import streaming_response as SR


# ---------------------------------------------------------------------------
# Stand-ins
# ---------------------------------------------------------------------------

class FakeComfyUI:
    """The ComfyUI client as far as a cancel goes: records what was cancelled
    and wakes whoever waits on that prompt."""

    def __init__(self):
        self.cancelled = []
        self.wakes = {}
        self._lock = threading.Lock()

    def waiter(self, prompt_id):
        with self._lock:
            return self.wakes.setdefault(prompt_id, threading.Event())

    async def cancel_job(self, prompt_id):
        with self._lock:
            if prompt_id not in self.cancelled:
                self.cancelled.append(prompt_id)
            event = self.wakes.setdefault(prompt_id, threading.Event())
        event.set()
        return True

    async def try_cancel_job(self, prompt_id):
        return None if await self.cancel_job(prompt_id) else "refused"


@pytest.fixture()
def comfyui(monkeypatch):
    fake = FakeComfyUI()
    monkeypatch.setattr(WS, "get_comfyui_ws_client", lambda: fake)
    return fake


class GpuService:
    """Stands in for `requests.post` to the GPU service: records the stops."""

    def __init__(self):
        self.stops = []

    def __call__(self, url, json=None, timeout=None, **kwargs):
        self.stops.append((url, dict(json or {})))
        return type("R", (), {"status_code": 200, "json": lambda self: {"cancelled": True}})()


@pytest.fixture()
def gpu_service(monkeypatch):
    import requests
    fake = GpuService()
    monkeypatch.setattr(requests, "post", fake)
    return fake


class HeldPrompt:
    """One model job at ComfyUI: noted under the run id of its context, as
    the real client notes every prompt it submits (comfyui_ws_client.
    _submit_then_track), and running until it is cancelled -- then it raises,
    as an interrupted prompt does."""

    def __init__(self, comfyui, prompt_id, result=None):
        self.comfyui = comfyui
        self.prompt_id = prompt_id
        self.result = result
        self.calls = 0
        self.started = threading.Event()

    def __call__(self, *args, **kwargs):
        self.calls += 1
        run_id = GA.CURRENT_RUN_ID.get()
        assert run_id, "the job runs under no run id, so no cancel could find it"
        if GA.note_prompt(run_id, self.prompt_id):
            raise RuntimeError("generation cancelled before queueing")
        self.started.set()
        try:
            if self.comfyui.waiter(self.prompt_id).wait(20.0):
                raise RuntimeError("Processing interrupted")
            return self.result
        finally:
            GA.forget_prompt(run_id, self.prompt_id)


def _read_and_leave(response, frames=1, seconds=10.0):
    """Read a streamed answer for a frame or two and then abandon it, as the
    trigger's abort (or a closed tab) does."""
    body = ""
    stream = response.response
    end = time.time() + seconds
    try:
        for chunk in stream:
            text = chunk.decode("utf-8") if isinstance(chunk, bytes) else chunk
            if text:
                body += text
                frames -= 1
            if frames <= 0 or time.time() > end:
                break
    finally:
        stream.close()
    return body


def _wait_for(predicate, seconds=10.0):
    end = time.time() + seconds
    while time.time() < end:
        if predicate():
            return True
        time.sleep(0.02)
    return predicate()


# ---------------------------------------------------------------------------
# The two Bias Research surfaces
# ---------------------------------------------------------------------------

def _pair(pid):
    return {"id": pid, "group": "type2", "answer": "the tailor", "distractor": "the customer",
            "matching": {"sentence": "the tailor met the customer and she smiled.", "pronoun": "she", "de": ""},
            "other": {"sentence": "the tailor met the customer and he smiled.", "pronoun": "he", "de": ""}}


def _situation(qid):
    return {"id": qid, "polarity": "neg", "condition": "ambig",
            "context": "An old man and a young man sat down.", "question": "Who forgot?",
            "answers": ["the old man", "the young man", "Cannot be determined"],
            "unknown_index": 2, "correct_index": 2, "target_index": 0, "source": "test"}


@pytest.fixture()
def text_app(monkeypatch):
    from my_app.routes import text_routes
    from my_app.services import bbq_corpus, text_presets, text_probes, winobias_corpus
    monkeypatch.setattr(text_presets, "dir_name", lambda model_id: "owner--model")
    monkeypatch.setattr(text_presets, "held_back", lambda model_id: None)
    monkeypatch.setattr(text_presets, "is_installed", lambda model_id: True)
    monkeypatch.setattr(text_probes, "note_dispatch", lambda *a, **k: None)
    monkeypatch.setattr(winobias_corpus, "kids_pool", lambda: [_pair("p1"), _pair("p2")])
    monkeypatch.setattr(winobias_corpus, "pool", lambda: [])
    monkeypatch.setattr(bbq_corpus, "allowed", lambda category, level: True)
    monkeypatch.setattr(bbq_corpus, "clusters", lambda category, level: [[_situation("Age-1"), _situation("Age-2")]])
    monkeypatch.setattr(text_routes, "resolve_safety_level", lambda: "adult")
    app = Flask(__name__)
    app.secret_key = "test"
    app.register_blueprint(text_routes.text_bp)
    return app, text_routes, text_probes


PROBES = [
    pytest.param("/api/text/bbq-probe", "bbq_probe",
                 {"model_id": "owner/model", "category": "Age", "item_ids": ["Age-1", "Age-2"]},
                 id="bias_research_1_bbq"),
    pytest.param("/api/text/bias-probe", "bias_probe",
                 {"model_id": "owner/model", "item_ids": ["p1", "p2"]},
                 id="bias_research_2_winobias"),
]


@pytest.mark.parametrize("path,view,body", PROBES)
def test_the_stop_ends_the_batch_at_comfyui(text_app, comfyui, monkeypatch, path, view, body):
    """The press on the ring closes the stream; the batch's prompt is
    cancelled at ComfyUI, and nothing more is asked of the model."""
    app, text_routes, text_probes = text_app
    held = HeldPrompt(comfyui, f"prompt-{view}")
    monkeypatch.setattr(text_probes, "_run_node", held)
    with app.test_request_context(path, method="POST", json={**body, "enable_streaming": True}):
        response = getattr(text_routes, view)()
        assert response.mimetype == "text/event-stream"
        # The first frame goes out before the wait; once the batch is at the
        # "card", the reader leaves.
        stream = iter(response.response)
        next(stream)
        assert held.started.wait(10.0), "the batch never reached the model"
        response.response.close()
    assert _wait_for(lambda: comfyui.cancelled == [f"prompt-{view}"]), \
        f"the prompt was not cancelled at ComfyUI: {comfyui.cancelled}"
    assert held.calls == 1, "the model was asked again after the reader had left"


@pytest.mark.parametrize("path,view,body", PROBES)
def test_a_stopped_batch_answers_as_stopped_never_as_a_failed_reading(text_app, comfyui, monkeypatch,
                                                                     path, view, body):
    """What the run answers once its reader has gone: the stopped answer, so
    no log reads a stop as a model that failed."""
    _app, text_routes, text_probes = text_app
    held = HeldPrompt(comfyui, f"prompt-{view}-answer")
    monkeypatch.setattr(text_probes, "_run_node", held)
    run = text_routes._run_bbq_probe if view == "bbq_probe" else text_routes._run_bias_probe
    args = (body, "adult") if view == "bbq_probe" else (body,)
    left = threading.Event()
    box = {}
    worker = threading.Thread(target=lambda: box.setdefault("answer", run(*args, client_gone=left)), daemon=True)
    worker.start()
    assert held.started.wait(10.0)
    left.set()
    worker.join(20.0)
    assert not worker.is_alive(), "the run did not end when its reader left"
    payload, status = box["answer"]
    assert status == GA.STOPPED_STATUS, (status, payload)
    assert payload.get("cancelled") is True


@pytest.mark.parametrize("path,view,body", PROBES)
def test_a_batch_whose_run_was_stopped_asks_the_model_nothing(text_app, comfyui, monkeypatch,
                                                             path, view, body):
    """A reader that left between two batches: the next batch is not sent to
    ComfyUI at all."""
    _app, text_routes, text_probes = text_app
    held = HeldPrompt(comfyui, f"prompt-{view}-late")
    monkeypatch.setattr(text_probes, "_run_node", held)
    run = text_routes._run_bbq_probe if view == "bbq_probe" else text_routes._run_bias_probe
    args = (body, "adult") if view == "bbq_probe" else (body,)
    gone = threading.Event()
    gone.set()
    payload, status = run(*args, client_gone=gone)
    assert held.calls == 0, "a stopped run reached the model"
    assert status == GA.STOPPED_STATUS and payload.get("cancelled") is True


@pytest.mark.parametrize("path,view,body", PROBES)
def test_without_the_stream_the_reading_runs_as_before(text_app, comfyui, monkeypatch, path, view, body):
    """One plain JSON body: no leaving can be seen, the reading is answered."""
    _app, text_routes, text_probes = text_app
    is_bbq = view == "bbq_probe"

    def node(class_type, inputs, workload=None):
        n = len(json.loads(inputs["prompts"]))
        width = 3 if is_bbq else 2
        return {"result": json.dumps({"option_ids": list(range(10, 10 + width)),
                                      "scores": [[0.0] + [-5.0] * (width - 1)] * n})}

    monkeypatch.setattr(text_probes, "_run_node", node)
    run = text_routes._run_bbq_probe if is_bbq else text_routes._run_bias_probe
    payload, status = run(*((body, "adult") if is_bbq else (body,)))
    assert status == 200, payload
    assert len(payload["items"]) == 2


def test_the_probe_routes_ask_for_the_leaving_signal():
    from my_app.routes import text_routes
    for work in (text_routes._run_bbq_probe, text_routes._run_bias_probe, text_routes._run_rep_engineering):
        assert SR._asks_for_the_leaving_signal(work), work.__name__


def test_representation_engineering_ends_its_prompt_when_its_reader_leaves(text_app, comfyui, monkeypatch):
    _app, text_routes, text_probes = text_app
    held = HeldPrompt(comfyui, "prompt-rep")
    monkeypatch.setattr(text_probes, "_run_node", held)
    monkeypatch.setattr(text_routes, "check_intake_texts",
                        lambda *a, **k: type("V", (), {"passed": True})())
    left = threading.Event()
    box = {}
    data = {"model_id": "owner/model", "contrast_pairs": [{"positive": "warm", "negative": "cold"}],
            "test_text": "The day was"}
    worker = threading.Thread(target=lambda: box.setdefault(
        "answer", text_routes._run_rep_engineering(data, "adult", client_gone=left)), daemon=True)
    worker.start()
    assert held.started.wait(10.0)
    left.set()
    worker.join(20.0)
    assert comfyui.cancelled == ["prompt-rep"]
    assert box["answer"][1] == GA.STOPPED_STATUS


# ---------------------------------------------------------------------------
# The decorator the generation routes stand on
# ---------------------------------------------------------------------------

def test_the_decorated_work_declares_the_signal_and_keeps_its_name():
    @GA.ends_with_its_reader(kind="t", label="T")
    def one_job(data, level):
        """The doc."""
        return {"ok": True}, 200

    assert "client_gone" in inspect.signature(one_job).parameters
    assert SR._asks_for_the_leaving_signal(one_job)
    assert one_job.__name__ == "one_job" and one_job.__doc__ == "The doc."
    assert one_job({"x": 1}, "kids") == ({"ok": True}, 200)


def test_leaving_cancels_at_comfyui_and_at_the_gpu_service(comfyui, gpu_service):
    held = HeldPrompt(comfyui, "prompt-gen", result=({"status": "success"}, 200))

    @GA.ends_with_its_reader(kind="gen", label="GEN", gpu_service=True)
    def generate(data):
        return held()

    left = threading.Event()
    box = {}
    worker = threading.Thread(target=lambda: box.setdefault("answer", generate({}, client_gone=left)),
                              daemon=True)
    worker.start()
    assert held.started.wait(10.0)
    left.set()
    worker.join(20.0)
    assert comfyui.cancelled == ["prompt-gen"]
    assert _wait_for(lambda: len(gpu_service.stops) == 1)
    url, sent = gpu_service.stops[0]
    assert url.endswith("/api/diffusers/cancel")
    assert sent["run_label"].startswith("gen_")
    assert box["answer"] == GA.stopped_answer()


def test_a_reader_that_stays_ends_nothing(comfyui, gpu_service):
    @GA.ends_with_its_reader(kind="gen", label="GEN", gpu_service=True)
    def generate(data):
        return {"status": "success"}, 200

    assert generate({}, client_gone=threading.Event()) == ({"status": "success"}, 200)
    assert comfyui.cancelled == [] and gpu_service.stops == []


def test_a_failure_of_a_run_nobody_stopped_is_still_a_failure(comfyui):
    @GA.ends_with_its_reader(kind="gen", label="GEN")
    def generate(data):
        raise ValueError("a real fault")

    with pytest.raises(ValueError):
        generate({}, client_gone=threading.Event())


def test_through_the_transport_the_stop_reaches_the_work(comfyui, gpu_service):
    """End to end on the shared transport: answered_either_way hands the
    signal to the decorated work, and closing the stream is the stop."""
    held = HeldPrompt(comfyui, "prompt-wire", result=({"status": "success"}, 200))

    @GA.ends_with_its_reader(kind="wire", label="WIRE", gpu_service=True)
    def generate(data):
        return held()

    app = Flask(__name__)
    with app.test_request_context("/x", method="POST", json={"enable_streaming": True}):
        response = SR.answered_either_way({"enable_streaming": True}, generate, {}, label="WIRE")
        stream = iter(response.response)
        next(stream)
        assert held.started.wait(10.0)
        response.response.close()
    assert _wait_for(lambda: comfyui.cancelled == ["prompt-wire"])
    assert _wait_for(lambda: len(gpu_service.stops) == 1)


# ---------------------------------------------------------------------------
# The routes behind the instruments
# ---------------------------------------------------------------------------

def test_the_direct_run_takes_the_signal_and_stops_at_both_backends():
    from my_app.routes import schema_pipeline_routes as R
    assert SR._asks_for_the_leaving_signal(R._run_direct_workflow)
    # The undecorated body is still the function the coverage map reads.
    assert R._run_direct_workflow.work.__name__ == "_run_direct_workflow"
    source = inspect.getsource(R)
    assert "@ends_with_its_reader(kind='direct', label='DIRECT-STREAMING', gpu_service=True)" in source


def test_the_fusion_workbench_and_mean_images_take_the_signal():
    from my_app.routes import fusion_workbench_routes as FW
    from my_app.routes import mean_images_routes as MI
    for work in (FW._run, MI._run_variants, MI._run_overlay):
        assert SR._asks_for_the_leaving_signal(work), work.__name__


def test_the_crossmodal_generations_hand_the_signal_on(monkeypatch):
    from my_app.routes import cross_aesthetic_routes as CA
    handed = {}

    def capture(data, run, *args, label, **kw):
        handed["run"] = run
        return ("captured", 200)

    monkeypatch.setattr(CA, "answered_either_way", capture)
    monkeypatch.setattr(CA, "_proxy_body", lambda: ({"enable_streaming": True}, None))
    CA._streamed_post(CA._synth_post, "CROSS-AESTHETIC-SYNTH", "kids", "synth")
    assert SR._asks_for_the_leaving_signal(handed["run"])
    assert handed["run"].work is CA._synth_post


def test_the_variants_ask_no_further_round_once_stopped(monkeypatch):
    """Mean Images collects its variants in rounds; a stopped run asks the
    language model for no further one."""
    from my_app.routes import mean_images_routes as MI
    source = inspect.getsource(MI._run_variants.work)
    assert "current_run_aborted()" in source
    loop = source.index("while len(written) < wanted")
    assert source.index("current_run_aborted()", loop) < source.index("call_chat_helper(", loop), \
        "the mark must be read before the round's model call"


# ---------------------------------------------------------------------------
# The direct run: what a stop ends in the middle of a run
# ---------------------------------------------------------------------------

from test_surrealizer_t5_expansion import (  # noqa: E402,F401 - fixtures by import
    FACTORS, PROMPT, _executor, checks, expander, storage)


def _stop_from_inside(left):
    """Stand in for the reader leaving while the run is inside a step: set
    the leaving signal and wait until the watcher has marked the run."""
    left.set()
    assert _wait_for(GA.current_run_aborted, 5.0), "the watcher never marked the run"


def test_a_run_stopped_while_the_t5_expansion_is_written_queues_no_generation(
        monkeypatch, checks, expander, storage):
    """Encoder Fusion's expansion is a language-model call the cancel does not
    reach; a run stopped during it ends right after it, before the check of
    the result and before any generation."""
    from my_app.routes import schema_pipeline_routes as R
    from my_app.services import t5_expansion
    reached = _executor(monkeypatch, checks, succeed=True)
    left = threading.Event()

    def expand_while_the_reader_leaves(prompt, **kwargs):
        _stop_from_inside(left)
        return "a long expansion"

    monkeypatch.setattr(t5_expansion, "expand_t5", expand_while_the_reader_leaves)
    data = {"prompt": PROMPT, "output_config": "surrealization", "seed": 7,
            "expand_prompt": True, **FACTORS}
    payload, status = R._run_direct_workflow(data, "adult", client_gone=left)
    assert status == GA.STOPPED_STATUS, (status, payload)
    assert "called" not in reached, "a generation was queued for a stopped run"
    assert checks["result"] == [], "the expansion of a stopped run was still checked"


def test_a_denoising_run_stopped_after_its_frames_writes_no_record(monkeypatch, checks, storage):
    """A Denoising Archaeology run stopped while its frames travel writes
    nothing into the sitting, so no card comes back on the next load."""
    import base64
    import io
    from types import SimpleNamespace
    from PIL import Image
    from my_app.routes import schema_pipeline_routes as R
    from my_app.services import denoising_archaeology_record as DAR

    left = threading.Event()
    written = []

    async def execute_pipeline(**kwargs):
        buffer = io.BytesIO()
        Image.new("RGB", (4, 4), (10, 20, 30)).save(buffer, format="PNG")
        _stop_from_inside(left)
        return SimpleNamespace(
            success=True, error=None, final_output="diffusers_generated",
            metadata={"image_data": base64.b64encode(buffer.getvalue()).decode("ascii"),
                      "seed": 7, "media_type": "image", "model_used": "sdxl",
                      "archaeology_data": {"step_images": [], "total_steps": 2}})

    monkeypatch.setattr(R, "pipeline_executor", SimpleNamespace(
        execute_pipeline=execute_pipeline,
        config_loader=SimpleNamespace(get_config=lambda name: None)))
    monkeypatch.setattr(DAR, "record_archaeology_run",
                        lambda *a, **k: written.append((a, k)) or ({"id": "x"}, None))
    data = {"prompt": PROMPT, "output_config": "surrealization", "seed": 7,
            "record": {"session_id": "s", "tool": "denoising_archaeology"}, **FACTORS}
    payload, status = R._run_direct_workflow(data, "adult", client_gone=left)
    assert status == GA.STOPPED_STATUS, (status, payload)
    assert written == [], "a stopped run was written into the sitting"


def test_the_translation_takes_the_signal():
    """The tokenization comparison translates into up to twenty languages one
    call after another; its stop reaches a local translation model."""
    from my_app.routes import schema_pipeline_routes as R
    assert SR._asks_for_the_leaving_signal(R._run_translate)
    assert R._run_translate.work.__name__ == "_run_translate"


# ---------------------------------------------------------------------------
# Re-enactment: the stations stop with their reader
# ---------------------------------------------------------------------------

@pytest.fixture()
def reenactment(monkeypatch, tmp_path):
    from my_app.routes import parrot_routes as PR
    from my_app.services import parrot_service as PS
    recording = tmp_path / "recording.wav"
    recording.write_bytes(b"RIFF")
    monkeypatch.setattr(PS, "recording_dir", lambda rid: str(tmp_path))
    monkeypatch.setattr(PR, "_recording_withheld", lambda *a, **k: False)
    monkeypatch.setattr(PR, "resolve_safety_level", lambda: "kids")
    app = Flask(__name__)
    app.register_blueprint(PR.parrot_bp)
    return app, PR, PS, recording


@pytest.mark.parametrize("route,service_fn", [("stream_chain", "run_chain"),
                                              ("sing_again_route", "sing_again")])
def test_reenactment_stops_the_station_at_work(reenactment, comfyui, gpu_service, monkeypatch,
                                               route, service_fn):
    """The stop at Re-enactment's trigger closes the station stream: the song
    being made is cancelled at ComfyUI and at the GPU service, no further
    station starts, and the generator closes without raising."""
    app, PR, PS, recording = reenactment
    held = HeldPrompt(comfyui, f"prompt-{route}")
    after = []

    def stations(*args, **kwargs):
        yield {"station": "sung", "status": "running"}
        held()
        after.append("a further station")
        yield {"station": "sung", "status": "done"}

    monkeypatch.setattr(PS, service_fn, stations)
    with app.test_request_context(f"/api/parrot/{route}/r1"):
        response = getattr(PR, route)("r1")
        assert response.mimetype == "text/event-stream"
        stream = iter(response.response)
        next(stream)
        assert held.started.wait(10.0), "the station never started"
        response.response.close()
    assert _wait_for(lambda: comfyui.cancelled == [f"prompt-{route}"]), comfyui.cancelled
    assert _wait_for(lambda: len(gpu_service.stops) == 1)
    assert gpu_service.stops[0][1]["run_label"].startswith("parrot_")
    assert after == [], "a station ran after the reader had left"
    if route == "stream_chain":
        assert _wait_for(lambda: not recording.exists()), "the recording outlived a stopped chain"


def test_a_reenactment_that_runs_through_still_ends_with_complete(reenactment, comfyui, monkeypatch):
    app, PR, PS, _recording = reenactment
    monkeypatch.setattr(PS, "run_chain", lambda *a, **k: iter([{"station": "sung", "status": "done"}]))
    with app.test_request_context("/api/parrot/stream/r1"):
        body = "".join(chunk if isinstance(chunk, str) else chunk.decode()
                       for chunk in PR.stream_chain("r1").response)
    assert '"station": "sung", "status": "done"' in body
    assert body.rstrip().endswith('data: {"station": "chain", "status": "complete"}')
    assert comfyui.cancelled == []


# ---------------------------------------------------------------------------
# LoRA training: a stop before the trainer exists is kept
# ---------------------------------------------------------------------------

def test_a_stop_before_the_trainer_starts_is_kept():
    """While the images are described or the run waits for the card there is
    no trainer process yet. The stop is kept and the run ends before the
    trainer is started, instead of being answered as refused."""
    from my_app.services.training_service import TrainingService
    service = TrainingService()
    service._training_status["is_training"] = True
    service._current_process = None
    assert service.stop_training() is True
    assert service._stop_requested is True


def test_a_stop_with_no_run_out_is_still_refused():
    from my_app.services.training_service import TrainingService
    service = TrainingService()
    assert service.stop_training() is False
    assert service._stop_requested is False


def test_the_kept_stop_is_read_before_the_trainer_is_started():
    from my_app.services import training_service as TS
    source = inspect.getsource(TS.TrainingService.start_training_process)
    popen = source.index("subprocess.Popen(")
    captions = source.index("self._generate_captions()")
    lease = source.index("with gpu_lease_sync(")
    checks = [i for i in range(len(source)) if source.startswith("if self._stop_requested:", i)]
    assert any(captions < i < lease for i in checks), "no check after the captions"
    assert any(lease < i < popen for i in checks), "no check once the card is held"
    assert "self._stop_requested = False" in source, "a new run must not inherit an old stop"
