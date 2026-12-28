#!/usr/bin/env python3
"""Stopping one run of the canvas (UCD-965, 2026-12-28).

A canvas run is a background job: a reader that leaves does not end it. The
stop at the start button asks POST /api/canvas/runs/<run_id>/cancel, and then

  * what the run has on the card is cancelled at ComfyUI and at the GPU
    service, and no further node starts;
  * its reader is told at once, with `cancelled` and what had finished;
  * the node it was stopped in leaves no result, no output on record and no
    error, whether its model came back empty, raised, or finished for nobody;
  * a stop before the first node, after the end, or for the second time is no
    failure and changes nothing it should not.

The executor is the real one; the engine, the recorder, ComfyUI and the GPU
service are stand-ins. Whose run may be stopped by whom is asked in
test_security_step2_isolation.py.
"""
import asyncio
import json
import sys
import threading
import time
import types
from pathlib import Path
from types import SimpleNamespace

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import my_app.services.canvas_run_service as crs
from my_app.services import canvas_executor as CE
from my_app.services import generation_abort as GA
from my_app.services.safety_gate import CHECKPOINT_BEFORE_MODEL, CHECKPOINT_RESULT, Verdict
from test_start_icon_cancel import (  # noqa: F401 - fixtures by import
    HeldPrompt, _wait_for, comfyui, gpu_service)

RUN = "run_stop_test_canvas"


# ---------------------------------------------------------------------------
# Stand-ins
# ---------------------------------------------------------------------------

class _Recorder:
    """What a CanvasRecorder is asked for here, on a real run folder."""

    def __init__(self, run_folder: Path):
        self.run_folder = run_folder
        self.run_folder.mkdir(parents=True, exist_ok=True)
        self.device_id = "test-device"
        self.metadata = {"run_id": run_folder.name, "entities": []}
        self.saved = []
        self.completed = False

    def save_entity(self, node_id=None, node_type=None, content=None, **kw):
        self.saved.append((node_id, node_type, content))

    def save_image_from_url(self, node_id=None, url=None, **kw):
        self.saved.append((node_id, "image", url))

    def _save_metadata(self):
        (self.run_folder / "metadata.json").write_text(json.dumps(self.metadata), encoding="utf-8")

    def mark_complete(self):
        self.completed = True


def _answer(text="A TEXT", success=True, error=None):
    return SimpleNamespace(success=success, error=error, model_used="stub-model", output_str=text)


class _Engine:
    """Answers each request with what `then` makes of its number (0, 1, ...)."""

    def __init__(self, then):
        self.requests = []
        self.then = then

    async def process_request(self, req):
        self.requests.append(req)
        return self.then(len(self.requests) - 1)


# in -> tr1 -> tr2 -> out: two model calls, one after the other
NODES = [
    {"id": "in", "type": "input", "promptText": "ein roter Kreis"},
    {"id": "tr1", "type": "translation", "llmModel": "local/stub"},
    {"id": "tr2", "type": "translation", "llmModel": "local/stub"},
    {"id": "out", "type": "display"},
]
WIRES = [{"sourceId": "in", "targetId": "tr1"}, {"sourceId": "tr1", "targetId": "tr2"},
         {"sourceId": "tr2", "targetId": "out"}]


@pytest.fixture(autouse=True)
def _checks_pass(monkeypatch):
    def result(text, *, level, field="text"):
        return Verdict(True, CHECKPOINT_RESULT, level, field)

    def before(texts, *, level, images=()):
        return Verdict(True, CHECKPOINT_BEFORE_MODEL, level, "prompt")

    monkeypatch.setattr(CE, "check_result_text", result)
    monkeypatch.setattr(CE, "check_before_model", before)


@pytest.fixture()
def in_a_run():
    """The context of a run that can be stopped, as the worker sets it."""
    token = GA.CURRENT_RUN_ID.set(RUN)
    yield RUN
    GA.CURRENT_RUN_ID.reset(token)
    GA.unmark(RUN)


def _executor(tmp_path, engine, nodes=NODES, wires=WIRES):
    return CE.CanvasWorkflowExecutor(nodes, wires, _Recorder(tmp_path / RUN), RUN, engine,
                                     safety_level="adult")


def _finished(events):
    return [data["node_id"] for kind, data in events if kind == "node_complete"]


# ---------------------------------------------------------------------------
# The executor
# ---------------------------------------------------------------------------

def _back_empty():
    return _answer("", success=False, error="Processing interrupted")


def _raises():
    raise RuntimeError("Processing interrupted")


@pytest.mark.parametrize("comes_back", [_back_empty, _raises, _answer],
                         ids=["empty", "raising", "finished for nobody"])
def test_the_node_a_run_is_stopped_in_leaves_nothing(tmp_path, in_a_run, comes_back):
    def then(n):
        if n == 1:
            GA.mark(RUN)
            return comes_back()
        return _answer()

    engine = _Engine(then)
    ex = _executor(tmp_path, engine)
    events = list(ex.execute_with_events())
    result = ex.get_result()

    assert _finished(events) == ["in", "tr1"]
    assert result["stopped"] is True and result["success"] is False
    assert "error" not in result and "errors" not in result
    assert set(result["results"]) == {"in", "tr1"}
    assert result["results"]["tr1"]["output"] == "A TEXT"
    assert result["execution_trace"] == ["in", "tr1"]
    assert [node for node, _, _ in ex.recorder.saved] == ["in", "tr1"]
    assert ex.node_errors == []


def test_no_further_node_starts(tmp_path, in_a_run):
    engine = _Engine(lambda n: _answer())
    ex = _executor(tmp_path, engine)
    events = []
    for kind, data in ex.execute_with_events():
        events.append((kind, data))
        if (kind, data["node_id"]) == ("node_complete", "tr1"):
            GA.mark(RUN)
    assert len(engine.requests) == 1
    assert [d["node_id"] for k, d in events if k == "progress"] == ["in", "tr1"]
    assert ex.get_result()["stopped"] is True


def test_a_check_the_stop_interrupts_withholds_nothing(tmp_path, in_a_run, monkeypatch):
    """The check at the result asks a model of its own. Interrupted, it gives
    no verdict, and no verdict withholds: the node would end in a safety block."""
    def interrupted(text, *, level, field="text"):
        GA.mark(RUN)
        return Verdict(False, CHECKPOINT_RESULT, level, field, reason="no verdict")

    monkeypatch.setattr(CE, "check_result_text", interrupted)
    ex = _executor(tmp_path, _Engine(lambda n: _answer()))
    list(ex.execute_with_events())
    result = ex.get_result()
    assert result["stopped"] is True
    assert set(result["results"]) == {"in"}
    assert ex.node_errors == []


def test_a_failure_of_a_run_nobody_stopped_is_still_a_failure(tmp_path, in_a_run):
    ex = _executor(tmp_path, _Engine(lambda n: _raises()))
    with pytest.raises(RuntimeError):
        list(ex.execute_with_events())

    ex = _executor(tmp_path, _Engine(lambda n: _back_empty()))
    list(ex.execute_with_events())
    result = ex.get_result()
    assert "stopped" not in result and "Processing interrupted" in result["error"]


def test_a_batch_run_does_not_ask(tmp_path):
    """The batch has no run id in its context and keeps its own abort."""
    GA.mark(RUN)
    try:
        ex = _executor(tmp_path, _Engine(lambda n: _answer()))
        list(ex.execute_with_events())
        assert ex.get_result()["success"] is True
    finally:
        GA.unmark(RUN)


PICTURE = [{"id": "in", "type": "input", "promptText": "a red circle"},
           {"id": "gen", "type": "generation", "configId": "sd35_large"},
           {"id": "all", "type": "collector"}]
PICTURE_WIRES = [{"sourceId": "in", "targetId": "gen"}, {"sourceId": "gen", "targetId": "all"}]


@pytest.mark.parametrize("answer", [
    {"success": False, "error": "Processing interrupted"},
    {"success": True, "media_output": {"url": "/api/media/image/x/0", "seed": 7}},
], ids=["interrupted", "finished for nobody"])
def test_a_picture_the_run_is_stopped_in_comes_onto_no_card(tmp_path, in_a_run, monkeypatch, answer):
    from my_app.routes import schema_pipeline_routes as R
    asked = {}

    async def stage4(**kwargs):
        asked.update(kwargs)
        GA.mark(RUN)
        return answer

    monkeypatch.setattr(R, "execute_stage4_generation_only", stage4)
    monkeypatch.setattr(CE, "run_llm_steps", lambda chunk, prompt: {})
    ex = _executor(tmp_path, _Engine(lambda n: _answer()), PICTURE, PICTURE_WIRES)
    events = list(ex.execute_with_events())
    result = ex.get_result()
    assert asked["keep_when_stopped"] is False
    assert _finished(events) == ["in"]
    assert result["stopped"] is True
    assert set(result["results"]) == {"in"} and result["card_meta"] == {}
    assert result["collector_items"] == []
    assert [node for node, _, _ in ex.recorder.saved] == ["in"]


@pytest.fixture()
def recorded(tmp_path, monkeypatch):
    """Stage 4 with the real recorder: each pass writes its prompt and a
    picture, as a generation has when the check of the result begins. `then`
    says how a pass ends, by its number."""
    import config
    from my_app.routes import schema_pipeline_routes as R
    from my_app.services import pipeline_recorder as PR
    monkeypatch.setattr(config, "JSON_STORAGE_DIR", tmp_path / "json", raising=False)
    monkeypatch.setattr(CE, "run_llm_steps", lambda chunk, prompt: {})
    state = SimpleNamespace(then=lambda n: None, passes=0, storage=tmp_path / "json", PR=PR)

    async def stage4(*, run_id, device_id, safety_level, output_config, prompt, **kw):
        recorder = PR.get_recorder(run_id, config_name=output_config, safety_level=safety_level,
                                   device_id=device_id, base_path=state.storage)
        recorder.record_input_image(bool(kw.get("input_image")))
        recorder.save_entity("generation_prompt", prompt)
        recorder.save_entity("output_image", b"\xff\xd8\xff" + bytes(16), metadata={"format": "jpg"})
        state.passes += 1
        ends = state.then(state.passes - 1)
        return ends or {"success": True, "media_output": {"url": f"/api/media/image/{run_id}/0", "seed": 7}}

    monkeypatch.setattr(R, "execute_stage4_generation_only", stage4)
    yield state
    for run_id in [r for r in PR._active_recorders if r.startswith(RUN)]:
        PR._active_recorders.pop(run_id)


def _stopped_here(n=0):
    GA.mark(RUN)
    return {"success": False, "error": "the run was stopped"}


def _files(storage):
    return sorted(p.name for p in storage.rglob("*") if p.is_file())


def test_a_stopped_picture_leaves_no_folder_no_prompt_and_no_file(tmp_path, in_a_run, recorded):
    """At kids and youth the picture lies on the disk before its check: a stop
    in the check left it there without a verdict (UCD-966, finding 1)."""
    recorded.then = _stopped_here
    ex = _executor(tmp_path, _Engine(lambda n: _answer()), PICTURE, PICTURE_WIRES)
    list(ex.execute_with_events())
    assert ex.get_result()["stopped"] is True and recorded.passes == 1
    assert not list(recorded.storage.rglob(f"{RUN}__gen")) and _files(recorded.storage) == []
    assert f"{RUN}__gen" not in recorded.PR._active_recorders


def test_what_an_earlier_round_of_a_loop_finished_stays(tmp_path, in_a_run, recorded):
    ex = _executor(tmp_path, _Engine(lambda n: _answer()), PICTURE, PICTURE_WIRES)
    node = PICTURE[1]
    first = ex._execute_generation(node, "gen", "a red circle", "text")
    assert first[1] == "image" and len(_files(recorded.storage)) == 3
    held = {p: p.read_bytes() for p in recorded.storage.rglob("*") if p.is_file()}

    def _with_a_picture_going_in(n):
        recorder = recorded.PR._active_recorders[f"{RUN}__gen"]
        recorder.record_input_image(True)
        assert recorder.metadata["had_input_image"] is True
        return _stopped_here()

    recorded.then = _with_a_picture_going_in
    with pytest.raises(GA.RunStopped):
        ex._execute_generation(node, "gen", "a red circle", "text")
    # The record too reads as before: the picture that stays took none in.
    assert {p: p.read_bytes() for p in recorded.storage.rglob("*") if p.is_file()} == held


@pytest.mark.parametrize("aim", ["gen/../../..", "gen/../../dev_other/run_other", "gen/x"])
def test_a_node_id_reaches_no_folder_but_its_own(tmp_path, in_a_run, recorded, aim):
    """The browser names the node, and the name ends the run's folder."""
    other = recorded.storage / "2026-01-01" / "dev_other" / "run_other"
    other.mkdir(parents=True)
    (other / "metadata.json").write_text("{}")
    recorded.then = _stopped_here
    node = {**PICTURE[1], "id": aim}
    ex = _executor(tmp_path, _Engine(lambda n: _answer()), [PICTURE[0], node],
                   [{"sourceId": "in", "targetId": aim}])
    list(ex.execute_with_events())
    assert recorded.passes == 0
    assert (other / "metadata.json").read_text() == "{}" and _files(recorded.storage) == ["metadata.json"]


@pytest.mark.parametrize("device", ["../../outside", "a/b", "..", "/tmp/outside"])
def test_a_device_id_is_one_folder_of_the_store(tmp_path, device):
    """The browser names the device too."""
    from my_app.services.canvas_recorder import CanvasRecorder
    from my_app.services.pipeline_recorder import LivePipelineRecorder
    store = tmp_path / "a" / "json"
    store.mkdir(parents=True)
    with pytest.raises(ValueError):
        CanvasRecorder("run_1_canvas", {"nodes": [], "connections": []}, device_id=device, base_path=store)
    with pytest.raises(ValueError):
        LivePipelineRecorder("run_1", "dada", "kids", device_id=device, base_path=store)
    assert [p for p in tmp_path.rglob("*")] == [tmp_path / "a", store]


def test_a_picture_that_failed_keeps_its_record(tmp_path, in_a_run, recorded):
    recorded.then = lambda n: {"success": False, "error": "no memory"}
    ex = _executor(tmp_path, _Engine(lambda n: _answer()), PICTURE, PICTURE_WIRES)
    list(ex.execute_with_events())
    assert "stopped" not in ex.get_result()
    assert len(_files(recorded.storage)) == 3


@pytest.mark.parametrize("keep, kept", [(False, False), (True, True)])
def test_stage_4_keeps_a_picture_of_a_stopped_run_only_where_it_is_asked_to(
        tmp_path, in_a_run, monkeypatch, keep, kept):
    """A cloud model is not interrupted; its picture arrives after the stop."""
    from my_app.routes import schema_pipeline_routes as R
    stored = []

    async def execute_pipeline(**kwargs):
        GA.mark(RUN)
        return SimpleNamespace(success=True, error=None, final_output="a picture",
                               metadata={"seed": 7})

    async def save(*, recorder, **kw):
        stored.append(kw["output_value"])
        recorder.metadata["entities"].append({"type": "output_image"})
        return True

    monkeypatch.setattr(R, "pipeline_executor", SimpleNamespace(
        execute_pipeline=execute_pipeline,
        config_loader=SimpleNamespace(get_config=lambda name: None)))
    monkeypatch.setattr(R, "_save_api_media_output", save)
    monkeypatch.setattr(R, "_generator_fields", lambda *a: {"generator_substituted": False})

    class Recorder(_Recorder):
        def save_entity(self, *a, **kw):
            pass

        def record_input_image(self, *a):
            pass

        def record_input_pictures(self, *a):
            pass

        def note_numbers(self, *a):
            pass

        def output_entities(self, *a):
            return []

    answer = asyncio.run(R.execute_stage4_generation_only(
        prompt="a red circle", output_config="stub_config", safety_level="adult",
        run_id=f"{RUN}__gen", recorder=Recorder(tmp_path / RUN), keep_when_stopped=keep))
    assert bool(stored) is kept
    assert answer["success"] is kept, answer


# ---------------------------------------------------------------------------
# The job
# ---------------------------------------------------------------------------

@pytest.fixture()
def job(tmp_path, monkeypatch):
    """start_run with the real executor; `job.engine` is set by the test."""
    import config
    storage = tmp_path / "json"
    storage.mkdir(parents=True)
    monkeypatch.setattr(config, "JSON_STORAGE_DIR", storage, raising=False)
    state = SimpleNamespace(engine=None, recorders={}, storage=storage, make=None)

    def recorder(run_id, workflow=None, device_id=None, **kw):
        state.recorders[run_id] = _Recorder(storage / "2026-12-28" / "test-device" / run_id)
        return state.recorders[run_id]

    monkeypatch.setattr(crs, "get_canvas_recorder", recorder)
    monkeypatch.setattr(crs, "cleanup_canvas_recorder", lambda run_id: None)
    module = types.ModuleType("schemas.engine.prompt_interception_engine")
    module.PromptInterceptionEngine = lambda: (state.make or (lambda: state.engine))()
    monkeypatch.setitem(sys.modules, "schemas.engine.prompt_interception_engine", module)
    crs._reset_registry_for_tests()
    yield state
    crs._reset_registry_for_tests()


def _status_file(job, run_id):
    return json.loads((job.recorders[run_id].run_folder / "status.json").read_text())


def _events_on_disk(job, run_id):
    lines = (job.recorders[run_id].run_folder / "events.jsonl").read_text().splitlines()
    return [json.loads(line) for line in lines]


def _worker_of(run_id):
    return next((t for t in threading.enumerate() if t.name == f"canvas-run-{run_id}"), None)


def _worker_gone(run_id):
    return _wait_for(lambda: _worker_of(run_id) is None)


def test_the_stop_reaches_the_card_and_the_reader(job, comfyui, gpu_service):
    held = HeldPrompt(comfyui, "prompt_canvas")

    def then(n):
        return _answer() if n == 0 else held()

    job.engine = _Engine(then)
    run_id = crs.start_run(NODES, WIRES)
    events = []
    reader = threading.Thread(target=lambda: events.extend(crs.iter_events(run_id)), daemon=True)
    reader.start()
    assert held.started.wait(5.0)
    assert GA.prompts_of(run_id) == ["prompt_canvas"], "the prompt is not noted under the run"

    status = crs.cancel_run(run_id)
    assert status["state"] == "cancelled" and status["error"] is None
    reader.join(5.0)
    assert not reader.is_alive()
    assert _worker_gone(run_id)

    assert comfyui.cancelled == ["prompt_canvas"]
    assert [body for url, body in gpu_service.stops if url.endswith("/api/diffusers/cancel")] \
        == [{"run_label": run_id}]
    assert held.calls == 1

    last = events[-1]
    assert last["type"] == "cancelled"
    assert last["data"]["executionOrder"] == ["in", "tr1"]
    assert set(last["data"]["results"]) == {"in", "tr1"}
    assert last["data"]["run_id"] == run_id
    assert "message" not in last["data"] and "errors" not in last["data"]
    on_disk = _events_on_disk(job, run_id)
    assert [e["_i"] for e in on_disk] == list(range(len(on_disk)))
    assert on_disk[-1]["type"] == "cancelled"
    assert _status_file(job, run_id)["state"] == "cancelled"
    assert _status_file(job, run_id)["error"] is None
    assert job.recorders[run_id].completed is False
    assert crs.mark_orphans_interrupted(base_path=job.storage) == 0


def test_the_reader_is_told_before_the_work_lets_go(job, comfyui, gpu_service):
    """A cloud model is not interrupted. The surface ends at once all the same,
    and what the model wrote afterwards comes back to nobody."""
    working, let_go = threading.Event(), threading.Event()

    def then(n):
        working.set()
        assert let_go.wait(10.0)
        return _answer("TOO LATE")

    job.engine = _Engine(then)
    run_id = crs.start_run(NODES, WIRES)
    assert working.wait(5.0)
    crs.cancel_run(run_id)
    events = list(crs.iter_events(run_id))
    assert events[-1]["type"] == "cancelled"
    assert _worker_of(run_id) is not None, "the stand-in was to be still at work here"
    let_go.set()
    assert _worker_gone(run_id)
    assert crs.get_status(run_id)["n_events"] == len(events)
    assert _events_on_disk(job, run_id)[-1]["type"] == "cancelled"
    assert "TOO LATE" not in json.dumps(_events_on_disk(job, run_id))
    assert all(content != "TOO LATE" for _, _, content in job.recorders[run_id].saved)
    assert len(job.engine.requests) == 1


def test_a_stop_before_the_first_node_starts_none(job, comfyui, gpu_service):
    making, made = threading.Event(), threading.Event()
    engine = _Engine(lambda n: _answer())

    def make():
        making.set()
        assert made.wait(10.0)
        return engine

    job.make = make
    run_id = crs.start_run(NODES, WIRES)
    assert making.wait(5.0)
    assert crs.cancel_run(run_id)["state"] == "cancelled"
    made.set()
    assert _worker_gone(run_id)
    assert engine.requests == []
    events = _events_on_disk(job, run_id)
    assert [e["type"] for e in events] == ["cancelled"]
    assert events[0]["data"]["results"] == {}
    assert crs.get_status(run_id)["state"] == "cancelled"
    assert _status_file(job, run_id)["state"] == "cancelled", "the worker wrote 'running' over it"


def test_a_stop_after_the_end_changes_nothing(job, comfyui, gpu_service):
    job.engine = _Engine(lambda n: _answer())
    run_id = crs.start_run(NODES, WIRES)
    assert list(crs.iter_events(run_id))[-1]["type"] == "complete"
    assert _worker_gone(run_id)
    before = _events_on_disk(job, run_id)
    assert crs.cancel_run(run_id)["state"] == "complete"
    assert GA.is_aborted(run_id) is False
    assert _events_on_disk(job, run_id) == before
    assert gpu_service.stops == [] and comfyui.cancelled == []


def test_a_second_stop_is_one_stop(job, comfyui, gpu_service):
    held = HeldPrompt(comfyui, "prompt_twice")
    job.engine = _Engine(lambda n: held())
    run_id = crs.start_run(NODES, WIRES)
    assert held.started.wait(5.0)
    states = []
    threads = [threading.Thread(target=lambda: states.append(crs.cancel_run(run_id)["state"]))
               for _ in range(4)]
    for t in threads:
        t.start()
    for t in threads:
        t.join(5.0)
    assert states == ["cancelled"] * 4
    assert _worker_gone(run_id)
    assert [e["type"] for e in _events_on_disk(job, run_id)].count("cancelled") == 1


def test_events_of_worker_and_stop_never_share_an_index(job, comfyui, gpu_service):
    """The worker publishes while the stop does: one index each, none after the end."""
    for _ in range(20):
        job.engine = _Engine(lambda n: _answer())
        run_id = crs.start_run(NODES, WIRES)
        crs.cancel_run(run_id)
        assert _worker_gone(run_id)
        events = _events_on_disk(job, run_id)
        assert [e["_i"] for e in events] == list(range(len(events)))
        assert sum(e["type"] in crs.TERMINAL_EVENTS for e in events) == 1
        assert events[-1]["type"] in crs.TERMINAL_EVENTS
        assert _status_file(job, run_id)["state"] == events[-1]["type"]


def test_a_node_still_waiting_for_its_inputs_is_no_result(job, comfyui, gpu_service):
    nodes = [{"id": "in", "type": "input", "promptText": "ein Kreis"},
             {"id": "tr", "type": "translation", "llmModel": "local/stub"},
             {"id": "cmp", "type": "comparison_evaluator", "comparisonLlmModel": "local/stub"}]
    wires = [{"sourceId": "in", "targetId": "cmp", "label": "input-1"},
             {"sourceId": "in", "targetId": "tr"},
             {"sourceId": "tr", "targetId": "cmp", "label": "input-2"}]
    held = HeldPrompt(comfyui, "prompt_waiting")
    job.engine = _Engine(lambda n: held())
    run_id = crs.start_run(nodes, wires)
    assert held.started.wait(5.0)
    crs.cancel_run(run_id)
    assert _worker_gone(run_id)
    assert set(_events_on_disk(job, run_id)[-1]["data"]["results"]) == {"in"}


# ---------------------------------------------------------------------------
# Who reads the record of a stopped run
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("results, says", [
    ({}, "was stopped before any of its nodes had finished"),
    ({"tr": {"type": "translation", "output": "a red circle", "error": None}},
     "The run was stopped before its end"),
])
def test_together_does_not_take_a_stopped_run_for_one_still_rendering(
        tmp_path, monkeypatch, results, says):
    import config
    from my_app.services.tool_registry import get_tool_registry
    monkeypatch.setattr(config, "JSON_STORAGE_DIR", tmp_path)
    folder = tmp_path / "2026-12-28" / "dev" / RUN
    folder.mkdir(parents=True)
    (folder / "metadata.json").write_text(json.dumps({"safety_level": "adult"}))
    (folder / "workflow.json").write_text(json.dumps({"nodes": [{"id": "tr"}]}))
    (folder / "events.jsonl").write_text(json.dumps(
        {"_i": 0, "type": "cancelled", "data": {"results": results}}) + "\n")
    said = get_tool_registry().execute("view_run", {"run_id": RUN}, level="adult")
    assert says in said
    assert "still be rendering" not in said and "FAILED" not in said


if __name__ == "__main__":
    sys.exit(pytest.main([__file__, "-v"]))
