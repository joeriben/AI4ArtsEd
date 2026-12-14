"""Encoder Fusion's switch „Prompt für T5 erweitern" (UCD-760, 2026-12-11).

With `expand_prompt` the direct route (/api/schema/pipeline/direct) has the
interception model write an expansion of the prompt (services/t5_expansion.py),
after the intake and before the check before the model. The expansion is a
language model's text: it passes the check of the result as `t5_expansion`, the
check before the model reads prompt + expansion as `t5_prompt`, and the chunk
hands that text to T5 alone, while the CLIP side keeps the prompt
(output_image_surrealizer_comfyui.py). The answer and the record carry what T5
read.

The checks, the expander and the executor are replaced here by readers that
keep what they were given, as in test_direct_route_checks_every_text; the
store is a temporary one. The ComfyUI graph the chunk builds from the text is
asserted at the end, with the client replaced by one that keeps the graph.
"""
import asyncio
import base64
import io
from types import SimpleNamespace

import pytest

from my_app.routes import schema_pipeline_routes as R
from my_app.services import t5_expansion
from my_app.services.safety_gate import (CHECKPOINT_BEFORE_MODEL, CHECKPOINT_INTAKE,
                                         CHECKPOINT_RESULT, REASON_CONTENT,
                                         REASON_PERSONAL_DATA, REASON_SYMBOL, Verdict)

AT_THE_INTAKE = "refuse-at-the-intake"
AT_THE_RESULT = "refuse-at-the-result"
BEFORE_THE_MODEL = "refuse-before-the-model"

PROMPT = "A house stands in a landscape."
EXPANSION = "Morning light lies on the fields, and a dog sleeps by the door."
FACTORS = {"factor_a": -14.0, "factor_b": 15.0, "factor_c": 1.0, "t5_rows": "tail",
           "pooled": "clip", "clip_encoder": "both"}


@pytest.fixture
def checks(monkeypatch):
    seen = {"intake": {}, "result": [], "before_model": [], "order": []}

    def intake_one(text, *, level, kind, field):
        seen["intake"][field] = text
        seen["order"].append("intake")
        if AT_THE_INTAKE in str(text or ""):
            return Verdict(False, CHECKPOINT_INTAKE, level, field, REASON_PERSONAL_DATA,
                           "refused at the intake")
        return Verdict(True, CHECKPOINT_INTAKE, level)

    def intake(fields, *, level):
        for name, text in fields.items():
            verdict = intake_one(text, level=level, kind="text", field=name)
            if not verdict.passed:
                return verdict
        return Verdict(True, CHECKPOINT_INTAKE, level)

    def result_text(text, *, level, field="text"):
        seen["result"].append({"text": text, "level": level, "field": field})
        seen["order"].append("result")
        if AT_THE_RESULT in str(text or ""):
            return Verdict(False, CHECKPOINT_RESULT, level, field, REASON_CONTENT,
                           "refused at the result")
        return Verdict(True, CHECKPOINT_RESULT, level)

    def before_model(texts, *, level, originals=(), images=(), translation_instruction=None):
        seen["before_model"].append({"texts": dict(texts), "level": level})
        seen["order"].append("check")
        for name, text in texts.items():
            if BEFORE_THE_MODEL in str(text or ""):
                return Verdict(False, CHECKPOINT_BEFORE_MODEL, level, name, REASON_SYMBOL,
                               "refused before the model")
        return Verdict(True, CHECKPOINT_BEFORE_MODEL, level)

    monkeypatch.setattr(R, "check_intake", intake_one)
    monkeypatch.setattr(R, "check_intake_texts", intake)
    monkeypatch.setattr(R, "check_result_text", result_text)
    monkeypatch.setattr(R, "check_before_model", before_model)
    return seen


@pytest.fixture
def expander(monkeypatch, checks):
    """The expander, answering with EXPANSION unless told otherwise."""
    state = {"answer": EXPANSION, "asked": []}

    def expand_t5(prompt):
        state["asked"].append(prompt)
        checks["order"].append("expand")
        return state["answer"]

    monkeypatch.setattr(t5_expansion, "expand_t5", expand_t5)
    return state


@pytest.fixture
def storage(monkeypatch, tmp_path):
    import config
    from my_app.services import pipeline_recorder as recorder_mod
    monkeypatch.setattr(config, "JSON_STORAGE_DIR", tmp_path)
    recorder_mod._active_recorders.clear()
    return tmp_path


def _executor(monkeypatch, checks, succeed=False):
    """Keeps what the run hands the chunk; stops, or answers with a picture."""
    reached = {}

    async def execute_pipeline(**kwargs):
        checks["order"].append("model")
        reached["called"] = True
        reached.update(kwargs["context_override"].custom_placeholders)
        if not succeed:
            return SimpleNamespace(success=False, error="stopped here on purpose",
                                   metadata={}, final_output=None)
        from PIL import Image
        buffer = io.BytesIO()
        Image.new("RGB", (4, 4), (120, 90, 60)).save(buffer, format="PNG")
        return SimpleNamespace(
            success=True, error=None, final_output="diffusers_generated",
            metadata={"image_data": base64.b64encode(buffer.getvalue()).decode("ascii"),
                      "seed": 7, "media_type": "image", "model_used": "sd3.5"})

    monkeypatch.setattr(R, "pipeline_executor", SimpleNamespace(
        execute_pipeline=execute_pipeline,
        config_loader=SimpleNamespace(get_config=lambda name: None)))
    return reached


def _run(fields, level="adult"):
    data = {"prompt": PROMPT, "output_config": "surrealization", "seed": 7, **FACTORS}
    data.update(fields)
    return R._run_direct_workflow(data, level)


# ── The switch off ──────────────────────────────────────────────────────────

@pytest.mark.parametrize("fields", [{}, {"expand_prompt": False}])
def test_without_the_switch_no_expansion_is_written(monkeypatch, checks, expander, storage,
                                                   fields):
    reached = _executor(monkeypatch, checks)
    _run(fields)
    assert expander["asked"] == []
    assert checks["result"] == []
    [seen] = checks["before_model"]
    assert "t5_prompt" not in seen["texts"]
    assert "t5_prompt" not in reached and reached.get("called") is True


# ── The switch on ───────────────────────────────────────────────────────────

@pytest.mark.parametrize("level", ["kids", "youth", "adult"])
def test_the_expansion_is_checked_as_a_result_and_before_the_model(monkeypatch, checks,
                                                                  expander, storage, level):
    reached = _executor(monkeypatch, checks)
    _run({"expand_prompt": True}, level=level)
    assert expander["asked"] == [PROMPT]
    # the intake first, then the expander, its check, the check before the
    # model, the model
    order = [kind for i, kind in enumerate(checks["order"])
             if i == 0 or kind != checks["order"][i - 1]]
    assert order == ["intake", "expand", "result", "check", "model"]
    assert checks["result"] == [{"text": EXPANSION, "level": level, "field": "t5_expansion"}]
    [seen] = checks["before_model"]
    assert seen["texts"]["prompt"] == PROMPT
    assert seen["texts"]["t5_prompt"] == f"{PROMPT} {EXPANSION}"
    assert "t5_prompt" not in checks["intake"], "the machine's text is not the user's"
    # T5 gets prompt + expansion; the CLIP side is the prompt the run carries
    assert reached["t5_prompt"] == f"{PROMPT} {EXPANSION}"
    assert "clip_prompt" not in reached
    assert reached["factor_b"] == 15.0


def test_an_expansion_the_result_check_refuses_reaches_no_model(monkeypatch, checks, expander,
                                                               storage):
    expander["answer"] = f"A dog. {AT_THE_RESULT}"
    reached = _executor(monkeypatch, checks)
    payload, status = _run({"expand_prompt": True})
    assert status == 403, payload
    assert payload["status"] == "blocked"
    assert payload["safety_block"]["checkpoint"] == CHECKPOINT_RESULT
    assert payload["safety_block"]["field"] == "t5_expansion"
    assert payload["checks_passed"] == ["intake"]
    assert "t5_expansion" not in payload
    assert checks["before_model"] == [] and "called" not in reached


def test_an_expansion_refused_before_the_model_reaches_no_model(monkeypatch, checks, expander,
                                                               storage):
    expander["answer"] = f"A dog. {BEFORE_THE_MODEL}"
    reached = _executor(monkeypatch, checks)
    payload, status = _run({"expand_prompt": True})
    assert status == 403, payload
    assert payload["safety_block"]["checkpoint"] == CHECKPOINT_BEFORE_MODEL
    assert payload["safety_block"]["field"] == "t5_prompt"
    assert "called" not in reached


def test_a_prompt_the_intake_refuses_reaches_no_expander(monkeypatch, checks, expander, storage):
    reached = _executor(monkeypatch, checks)
    payload, status = _run({"expand_prompt": True, "prompt": f"a house {AT_THE_INTAKE}"})
    assert status == 403, payload
    assert expander["asked"] == []
    assert "called" not in reached


@pytest.mark.parametrize("answer", [None, ""])
def test_an_expansion_that_fails_ends_the_run(monkeypatch, checks, expander, storage, answer):
    """Fail-closed: a run on the bare prompt would look like the one asked for."""
    expander["answer"] = answer
    reached = _executor(monkeypatch, checks)
    payload, status = _run({"expand_prompt": True})
    assert status == 502, payload
    assert "T5 expansion" in payload["error"]
    assert checks["result"] == [] and checks["before_model"] == []
    assert "called" not in reached


def test_the_answer_and_the_record_carry_what_t5_read(monkeypatch, checks, expander, storage):
    _executor(monkeypatch, checks, succeed=True)
    payload, status = _run({"expand_prompt": True})
    assert status == 200, payload
    assert payload["status"] == "success"
    assert payload["t5_expansion"] == f"{PROMPT} {EXPANSION}"
    from my_app.services import pipeline_recorder as recorder_mod
    recorder = recorder_mod.load_recorder(payload["run_id"], base_path=storage)
    state = recorder.metadata["current_state"]
    assert state["expand_prompt"] is True
    assert state["t5_prompt"] == f"{PROMPT} {EXPANSION}"
    assert state["factor_b"] == 15.0


def test_a_run_without_the_switch_answers_without_an_expansion(monkeypatch, checks, expander,
                                                              storage):
    _executor(monkeypatch, checks, succeed=True)
    payload, status = _run({"expand_prompt": False})
    assert status == 200, payload
    assert "t5_expansion" not in payload
    from my_app.services import pipeline_recorder as recorder_mod
    recorder = recorder_mod.load_recorder(payload["run_id"], base_path=storage)
    state = recorder.metadata["current_state"]
    assert state["expand_prompt"] is False
    assert "t5_prompt" not in state


# ── The chunk: prompt + expansion reach T5 alone ────────────────────────────

def test_the_chunk_hands_the_expansion_to_t5_and_the_prompt_to_clip(monkeypatch):
    from file_modules import DEVSERVER, load_module
    chunk = load_module("surrealizer_comfyui_t5x",
                        DEVSERVER / "schemas" / "chunks" / "output_image_surrealizer_comfyui.py")
    kept = {}

    class Client:
        async def submit_and_track(self, workflow, timeout=None):
            kept["workflow"] = workflow
            return SimpleNamespace(model_used="sd3.5", outputs_metadata={})

    async def resolve_checkpoint(model_id, tag):
        return "OfficialStableDiffusion/sd3.5_large.safetensors", Client()

    async def model_id():
        return "stabilityai/stable-diffusion-3.5-large"

    from schemas.engine import comfyui_chunk_support
    from my_app.services import latent_lab_model
    monkeypatch.setattr(comfyui_chunk_support, "resolve_checkpoint", resolve_checkpoint)
    monkeypatch.setattr(comfyui_chunk_support, "final_image", lambda result, node: "aW1n")
    monkeypatch.setattr(latent_lab_model, "get_latent_lab_model_id", model_id)

    t5_text = f"{PROMPT} {EXPANSION}"
    answer = asyncio.run(chunk.execute(prompt=PROMPT, t5_prompt=t5_text, seed=7,
                                       factor_a=-14.0, factor_b=15.0, factor_c=1.0,
                                       t5_rows="tail", pooled="clip", clip_encoder="both"))
    graph = kept["workflow"]
    assert graph["10"]["inputs"]["text"] == PROMPT
    assert graph["11"]["inputs"]["text"] == t5_text
    node = graph[chunk.FUSION_NODE_ID]
    assert node["class_type"] == "AI4ArtsEdSD3ThreeFactors"
    assert node["inputs"]["parts"] == ["10", 0]
    assert node["inputs"]["t5_side"] == ["11", 0]
    assert "t5_side" not in graph["15"]["inputs"]
    assert answer["parameters"]["clip_prompt"] == PROMPT
    assert answer["parameters"]["t5_prompt"] == t5_text
    assert answer["parameters"]["fusion_strategy"] == "three_factor"
