#!/usr/bin/env python3
"""The Canvas evaluation node takes the pass path and the fail path under every
output type.

Until 2026-11-23 "Commentary + Binary" (`commentary`) asked the model for no
decision, and every run took `fail`. Under `score` and `all` the node took the
engine's output_float as its score, the first number anywhere in the answer
(PromptInterceptionEngine._format_outputs), so a commentary that named a number
before the SCORE line decided the path with it. The node now asks for a VERDICT
line under `commentary` and reads the SCORE line itself under the others
(canvas_executor._read_evaluation).

The engine is stubbed and answers what a model would; the output_float it
carries is computed by the engine's own formatting, so the stub carries the
number the node used to read.
"""
import logging
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from my_app.services.canvas_executor import CanvasWorkflowExecutor
from schemas.engine.prompt_interception_engine import PromptInterceptionEngine

INPUT = 'ein roter Kreis'


@pytest.fixture(autouse=True)
def _results_pass(monkeypatch):
    """The check at the result lets every text pass; test_canvas_checks.py
    tests it."""
    from my_app.services import canvas_executor
    from my_app.services.safety_gate import CHECKPOINT_RESULT, Verdict

    def passes(text, *, level, field="text"):
        return Verdict(True, CHECKPOINT_RESULT, level, field)

    monkeypatch.setattr(canvas_executor, "check_result_text", passes)


class _Recorder:
    def __init__(self):
        self.saved = []

    def save_entity(self, **kw):
        self.saved.append(kw)


class _Response:
    success = True
    error = None
    model_used = "stub-model"

    def __init__(self, answer):
        self.output_str = answer
        engine = object.__new__(PromptInterceptionEngine)
        self.output_float = engine._format_outputs(answer)[1]


class _Engine:
    def __init__(self, answer):
        self.answer = answer
        self.requests = []

    async def process_request(self, req):
        self.requests.append(req)
        return _Response(self.answer)


def _evaluate(answer, **fields):
    engine = _Engine(answer)
    recorder = _Recorder()
    node = {"id": "ev", "type": "evaluation", "llmModel": "local/stub",
            "evaluationPrompt": "Is the prompt about a shape?", **fields}
    ex = CanvasWorkflowExecutor([node], [], recorder, "run_test", engine, safety_level="adult")
    returned = ex._execute_evaluation(node, "ev", INPUT)
    assert len(engine.requests) == 1
    return returned, ex.results["ev"], engine.requests[0].style_prompt


FEEDBACK = f"{INPUT}\n\nFEEDBACK: "


@pytest.mark.parametrize("answer, passes", [
    ("COMMENTARY: The prompt names 1 shape and its colour.\nVERDICT: PASS", True),
    ("COMMENTARY: The prompt names 2 colours and no shape.\nVERDICT: FAIL", False),
])
def test_commentary_decides_by_its_verdict(answer, passes):
    (text, kind, meta), result, sent = _evaluate(answer, outputType="commentary")
    assert "VERDICT: [PASS or FAIL only]" in sent
    assert "SCORE" not in sent
    assert meta == {"binary": passes, "score": None, "active_path": "pass" if passes else "fail"}
    assert result["metadata"] == meta
    commentary = answer.split("COMMENTARY: ")[1].split("\n")[0]
    assert result["outputs"]["commentary"] == commentary
    assert text == (INPUT if passes else FEEDBACK + commentary)
    assert kind == "text"


@pytest.mark.parametrize("output_type", ["score", "all", None])
@pytest.mark.parametrize("answer, score", [
    # A number in the commentary stands before the score; it decided the path
    # until 2026-11-23 (output_float 2.0 and 9.0).
    ("COMMENTARY: Of the 2 figures one is a shape.\nSCORE: 8", 8.0),
    ("COMMENTARY: It names 9 words, none of them a shape.\nSCORE: 3", 3.0),
])
def test_score_and_all_decide_by_the_score_line(output_type, answer, score):
    fields = {} if output_type is None else {"outputType": output_type}
    (text, _, meta), result, sent = _evaluate(answer, **fields)
    assert "SCORE: [Numeric score from 0 to 10 only]" in sent
    assert "VERDICT" not in sent
    assert _Response(answer).output_float != score  # what the node used to read
    passes = score >= 5.0
    assert meta == {"binary": passes, "score": score, "active_path": "pass" if passes else "fail"}
    assert result["outputs"]["commentary"] == answer.split("COMMENTARY: ")[1].split("\n")[0]
    assert text == (INPUT if passes else FEEDBACK + result["outputs"]["commentary"])


@pytest.mark.parametrize("answer, output_type, passes, score", [
    ("**COMMENTARY:** A circle is a shape.\n\n**VERDICT:** **PASS**", "commentary", True, None),
    ("Commentary first.\nVERDICT: fail.", "commentary", False, None),
    ("**COMMENTARY:** A circle is a shape.\n**SCORE:** 7/10", "all", True, 7.0),
    ("COMMENTARY: Close.\nSCORE: 4,5", "score", False, 4.5),
])
def test_the_marks_are_read_in_the_forms_models_write(answer, output_type, passes, score):
    (_, _, meta), result, _ = _evaluate(answer, outputType=output_type)
    assert meta["binary"] is passes
    assert meta["score"] == score
    assert "VERDICT" not in result["outputs"]["commentary"]
    assert "SCORE" not in result["outputs"]["commentary"]


def test_a_score_under_commentary_is_not_shown():
    (_, _, meta), _, _ = _evaluate("COMMENTARY: Fine.\nSCORE: 9\nVERDICT: FAIL",
                                   outputType="commentary")
    assert meta == {"binary": False, "score": None, "active_path": "fail"}


@pytest.mark.parametrize("answer, output_type, missing", [
    ("COMMENTARY: A circle is a shape.", "commentary", "VERDICT"),
    ("COMMENTARY: A circle is a shape.\nSCORE: 7", "commentary", "VERDICT"),
    ("COMMENTARY: A circle is a shape.\nVERDICT: PASS", "all", "SCORE"),
    ("COMMENTARY: 12 of 10.\nSCORE: 12", "score", "SCORE"),
])
def test_an_answer_without_its_line_takes_the_fail_path_and_says_so(answer, output_type, missing, caplog):
    with caplog.at_level(logging.WARNING, logger="my_app.services.canvas_executor"):
        (text, _, meta), _, _ = _evaluate(answer, outputType=output_type)
    assert meta["binary"] is False
    assert meta["active_path"] == "fail"
    assert text.startswith(FEEDBACK)
    assert f"no readable {missing}" in caplog.text
