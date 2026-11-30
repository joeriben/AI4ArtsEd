#!/usr/bin/env python3
"""The DevServer half of the played text: POST /api/text/live and its controls.

A local language model writes a text while the player moves its temperature,
its axes and its pace. The node that does it is built and tested
(test_live_text_node.py); what is held here is what stands between the node
and the browser: the shared stream machinery of the local LLM client, the
validation and the wording (services/text_probes.live_text), and the route
that holds every word until the result check has passed it.

Nothing here reaches ComfyUI: the event stream of the node is a stand-in, and
so is the controls route of ComfyUI.

Run: pytest devserver/tests/test_live_text_routes.py -q
"""
import functools
import json
import sys
import threading
import time
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pytest
from flask import Flask

from my_app.routes import text_routes
from my_app.services import llm_client, text_probes
from my_app.services.llm_client import LLMClient
from my_app.services.safety_gate import (CHECKPOINT_INTAKE, CHECKPOINT_RESULT, Verdict)

PASSED_INTAKE = Verdict(True, CHECKPOINT_INTAKE, "kids")
REFUSED_INTAKE = Verdict(False, CHECKPOINT_INTAKE, "kids", "prompt", "names", "a name")
PASSED = Verdict(True, CHECKPOINT_RESULT, "kids", "live_text")
REFUSED = Verdict(False, CHECKPOINT_RESULT, "kids", "live_text", "list", "a listed word")

AXES = [{"id": "tension", "word": "tense"}, {"id": "warmth", "word": "warm"}]
BODY = {"model_id": "m", "mode": "injection", "prompt": "Es war einmal", "axes": AXES,
        "controls": {"temperature": 0.9, "strengths": {"tension": 0.5}, "tempo": 12}, "seed": 7}


def tok(text, closes=False, index=0, temperature=1.0):
    return {"prompt_id": "p", "node": "1", "text": text, "closes": closes, "index": index,
            "controls": {"temperature": temperature, "strengths": {"tension": 0.5}, "tempo": 0}}


DONE = {"finish_reason": "stop", "seed": 7, "mode": "injection", "layer": None,
        "tokens": [], "axes": ["tension", "warmth"]}


def done(*tokens):
    """The node's result after these tokens: it holds every token it wrote."""
    return {**DONE, "tokens": [{k: t[k] for k in ("text", "controls", "closes", "index")}
                               for t in tokens]}


def played(*tokens):
    """A run that writes these tokens and comes to its end."""
    return [("token", t) for t in tokens] + [("done", done(*tokens))]


class FakeNode:
    """node_stream's stand-in: yields the script, then waits for the end of
    the run when asked to (the way a model that writes on does)."""

    def __init__(self, script, wait_for_end=False):
        self.script = script
        self.wait_for_end = wait_for_end
        self.calls = []
        self.ended = threading.Event()
        self.closed = threading.Event()
        self.end_called = []

    def __call__(self, class_type, inputs, event, workload=None, on_connection=None):
        self.calls.append({"class_type": class_type, "inputs": inputs, "event": event,
                           "workload": workload})
        return self._run(on_connection)

    def _run(self, on_connection):
        if on_connection is not None:
            def end_it():
                self.end_called.append(True)
                self.ended.set()
            on_connection(end_it)
        try:
            for item in self.script:
                yield item
            if self.wait_for_end:
                self.ended.wait(5)
                yield ("error", "the caller ended this connection")
        finally:
            self.closed.set()


@pytest.fixture
def wired(monkeypatch):
    monkeypatch.setattr(text_routes, "resolve_safety_level", lambda: "kids")
    monkeypatch.setattr(text_routes, "check_intake_texts", lambda fields, level: PASSED_INTAKE)
    monkeypatch.setattr(text_probes, "_dir_or_refusal", lambda model_id: ("dir--m", None))
    checked = []

    def check(text, *, level, field="text"):
        checked.append((text, level, field))
        return REFUSED if "bad" in text else PASSED
    monkeypatch.setattr(text_routes, "check_result_text", check)
    app = Flask(__name__)
    app.register_blueprint(text_routes.text_bp)
    return SimpleNamespace(app=app, checked=checked, monkeypatch=monkeypatch)


def use(wired, node):
    wired.monkeypatch.setattr(LLMClient, "node_stream", staticmethod(node))
    return node


def frames(response):
    return [json.loads(line[len("data: "):]) for line in response.get_data(as_text=True).split("\n\n")
            if line.startswith("data: ")]


def post(wired, body=BODY):
    with wired.app.test_client() as c:
        response = c.post("/api/text/live", json=body)
        response.get_data()         # the stream is read to its end, the way a browser reads it
        return response


# ---------------------------------------------------------------------------
# The route: hold and release

def test_every_word_is_released_after_its_check_and_in_order(wired):
    node = use(wired, FakeNode(played(tok("Der"), tok(" Wa", False, 1), tok("ld", False, 2),
                                      tok(" schw", False, 3), tok("ieg", False, 4),
                                      tok(".", True, 5), tok(" Dann", False, 6))))
    r = post(wired)
    assert r.status_code == 200 and r.mimetype == "text/event-stream"
    assert r.headers["X-Accel-Buffering"] == "no"
    events = frames(r)
    assert [e["type"] for e in events] == ["run", "words", "words", "words", "words", "done"]
    assert events[0]["seed"] == 7 and len(events[0]["run_id"]) == 32
    # A word goes when the next begins (" Wa" after "Der") or when it ends in
    # a mark (" schwieg."); the last one when the run is done.
    assert [[t["text"] for t in e["tokens"]] for e in events[1:5]] == [
        ["Der"], [" Wa", "ld"], [" schw", "ieg", "."], [" Dann"]]
    assert events[1]["tokens"][0] == {"text": "Der", "index": 0, "reading": None, "at": None,
                                      "controls": {"temperature": 1.0, "strengths": {"tension": 0.5}, "tempo": 0}}
    assert events[-1] == {"type": "done", "finish_reason": "stop", "axes": ["tension", "warmth"],
                          "layer": None}
    # Each word was checked at the result at the level the request resolved,
    # before it was released, with the sentence it stands in and the one
    # before; the tail without a word end as well.
    assert wired.checked == [("Der", "kids", "live_text"),
                             ("Der Wald", "kids", "live_text"),
                             ("Der Wald schwieg.", "kids", "live_text"),
                             ("Der Wald schwieg. Dann", "kids", "live_text")]
    call = node.calls[0]
    assert call["class_type"] == "ai4artsed_llm_live_text" and call["event"] == "ai4artsed.llm.live"
    assert call["workload"] == "text:live"
    assert call["inputs"]["run_id"] == events[0]["run_id"]


def test_in_a_text_without_spaces_every_character_goes_out_as_a_word(wired):
    use(wired, FakeNode(played(tok("Der", False, 0), tok("森", False, 1), tok("林", False, 2),
                               tok("。", True, 3))))
    events = frames(post(wired))
    assert [[t["text"] for t in e["tokens"]] for e in events if e["type"] == "words"] == [
        ["Der"], ["森"], ["林"], ["。"]]


def test_the_sentence_before_stays_in_the_check_and_the_one_before_that_leaves_it(wired):
    use(wired, FakeNode(played(tok("Eins.", True, 0), tok(" Zwei.", True, 1), tok(" Drei", False, 2))))
    frames(post(wired))
    assert [c[0] for c in wired.checked] == ["Eins.", "Eins. Zwei.", " Zwei. Drei"]


def test_what_the_socket_did_not_carry_is_released_from_the_result_after_its_check(wired):
    # The socket broke off after the first token; the tracking read the
    # history, and the run wrote on. The result holds the whole text.
    whole = [tok("Der", False, 0), tok(" Wald", False, 1), tok(" schwieg", False, 2),
             tok(".", True, 3), tok(" Dann", False, 5)]
    use(wired, FakeNode([("token", whole[0]), ("done", done(*whole))]))
    events = frames(post(wired))
    assert [e["type"] for e in events] == ["run", "words", "words", "words", "words", "done"]
    assert [[t["text"] for t in e["tokens"]] for e in events[1:5]] == [
        ["Der"], [" Wald"], [" schwieg", "."], [" Dann"]]
    assert events[4]["tokens"][0]["index"] == 5
    assert wired.checked == [("Der", "kids", "live_text"),
                             ("Der Wald", "kids", "live_text"),
                             ("Der Wald schwieg.", "kids", "live_text"),
                             ("Der Wald schwieg. Dann", "kids", "live_text")]


def test_a_tail_from_the_result_is_checked_like_any_other(wired):
    whole = [tok("Fine.", True, 0), tok(" bad", False, 1), tok(" word.", True, 2)]
    use(wired, FakeNode([("token", whole[0]), ("done", done(*whole))]))
    events = frames(post(wired))
    assert [e["type"] for e in events] == ["run", "words", "blocked"]


def test_tokens_the_socket_carried_that_are_not_the_results_beginning_end_the_run(wired):
    whole = [tok("Der ", False, 0), tok("Wald.", True, 1)]
    use(wired, FakeNode([("token", tok("Ein", False, 0)), ("token", tok("baum", False, 7)),
                         ("done", done(*whole))]))
    events = frames(post(wired))
    # What was carried is kept after its check, as before any other break.
    assert [e["type"] for e in events] == ["run", "words", "error"]
    assert "not its beginning" in events[-1]["error"]
    assert wired.checked == [("Einbaum", "kids", "live_text")]


def test_a_refusal_in_the_middle_sends_blocked_and_ends_the_run(wired):
    node = use(wired, FakeNode([("token", tok("Fine.", True, 0)), ("token", tok(" bad", False, 1)),
                                ("token", tok(" word.", True, 2)), ("token", tok(" never", True, 3)),
                                ], wait_for_end=True))
    events = frames(post(wired))
    assert [e["type"] for e in events] == ["run", "words", "blocked"]
    assert events[2]["safety_block"] == REFUSED.block()
    assert node.end_called == [True], "the run is ended at ComfyUI"
    assert node.closed.wait(5)
    assert all("never" not in c[0] for c in wired.checked), "nothing after the refusal is read"


def test_a_tail_without_a_word_end_is_checked_before_done(wired):
    use(wired, FakeNode(played(tok("a"), tok(" ba", False, 1), tok("d", False, 2)), wait_for_end=False))
    events = frames(post(wired))
    assert [e["type"] for e in events] == ["run", "words", "blocked"]
    assert wired.checked == [("a", "kids", "live_text"), ("a bad", "kids", "live_text")]


def test_what_was_written_before_a_break_is_kept_and_the_cause_said(wired):
    use(wired, FakeNode([("token", tok("Half.", True)), ("token", tok(" And")),
                         ("error", "ComfyUI execution error: gone")]))
    events = frames(post(wired))
    assert [e["type"] for e in events] == ["run", "words", "words", "error"]
    assert events[-1]["error"] == "ComfyUI execution error: gone"


def test_a_failure_of_the_stream_itself_is_the_last_event(wired):
    def broken(*a, **kw):
        raise RuntimeError("the pool is gone")
    use(wired, broken)
    events = frames(post(wired))
    assert [e["type"] for e in events] == ["run", "error"]
    assert "the pool is gone" in events[-1]["error"]


# ---------------------------------------------------------------------------
# The reader that leaves

def test_a_reader_that_leaves_ends_the_run_at_comfyui():
    ended = threading.Event()
    run_end = text_routes._RunEnd()
    run_end.connected(ended.set)
    gate = threading.Event()

    def writing():
        yield ("token", tok("One.", True))
        gate.wait(5)
        yield ("error", "the caller ended this connection")

    original = text_routes.check_result_text
    text_routes.check_result_text = lambda text, *, level, field="text": PASSED
    try:
        stream = text_routes._stream_live_text(
            functools.partial(text_routes._live_events, {"seed": 1, "events": writing()}, run_end,
                              "kids", "r1"), "r1")
        out = []
        while True:
            frame = next(stream)
            if frame.startswith("data: "):
                out.append(json.loads(frame[6:]))
            if len(out) == 2:
                break
        assert [e["type"] for e in out] == ["run", "words"]
        stream.close()
        assert ended.wait(5), "the watcher ends the run although the loop waits inside the model"
    finally:
        text_routes.check_result_text = original
        gate.set()


def test_while_the_reader_holds_the_stream_comfyui_hears_a_sign_of_life(monkeypatch):
    from my_app.services import text_client
    monkeypatch.setattr(text_probes, "LIVE_SIGN_OF_LIFE_SECONDS", 0.01)
    comfy = FakeComfy({"state": "running"})
    monkeypatch.setattr(text_client.TextClient, "_comfyui",
                        lambda self, m, p, d=None: comfy(m, p, d))
    monkeypatch.setattr(text_routes, "check_result_text",
                        lambda text, *, level, field="text": PASSED)
    run_end = text_routes._RunEnd()
    run_end.connected(lambda: None)
    gate = threading.Event()

    def writing():
        gate.wait(5)
        yield ("done", DONE)

    stream = text_routes._stream_live_text(
        functools.partial(text_routes._live_events, {"seed": 1, "events": writing()}, run_end,
                          "kids", "r2"), "r2")
    try:
        while not next(stream).startswith("data: "):
            pass
        deadline = time.monotonic() + 5
        while len(comfy.calls) < 2 and time.monotonic() < deadline:
            time.sleep(0.01)
        assert comfy.calls[:2] == [("POST", "/ai4artsed/llm/live/r2", {})] * 2
    finally:
        gate.set()
        stream.close()


def test_a_reader_that_left_before_the_prompt_was_taken_ends_it_when_it_is():
    ended = []
    run_end = text_routes._RunEnd()
    assert run_end.end() is False
    run_end.connected(lambda: ended.append(1))
    assert ended == [1]
    run_end.connected(lambda: ended.append(2))
    assert ended == [1], "at most once"


def test_a_run_that_came_to_its_end_has_nothing_left_to_end():
    ended = []
    run_end = text_routes._RunEnd()
    run_end.connected(lambda: ended.append(1))
    run_end.settle()
    assert run_end.end() is False and ended == []


# ---------------------------------------------------------------------------
# Refusals before any stream

def test_the_intake_refuses_before_any_stream(wired):
    seen = []
    wired.monkeypatch.setattr(text_routes, "check_intake_texts",
                              lambda fields, level: seen.append(dict(fields)) or REFUSED_INTAKE)
    node = use(wired, FakeNode([("done", DONE)]))
    r = post(wired, {**BODY, "mode": "vector", "axes": [{"id": "tension", "word": "tense"}]})
    assert r.status_code == 403 and r.mimetype == "application/json"
    body = r.get_json()
    assert body["error"] == "safety_blocked" and body["safety_block"]["field"] == "prompt"
    assert node.calls == []
    assert seen[0] == {"prompt": BODY["prompt"], "axes": "tense"}


def test_pairs_a_request_brings_are_neither_read_nor_sent(wired):
    seen = []
    wired.monkeypatch.setattr(text_routes, "check_intake_texts",
                              lambda fields, level: seen.append(dict(fields)) or PASSED_INTAKE)
    node = use(wired, FakeNode([("done", DONE)]))
    post(wired, {**BODY, "mode": "vector", "language": "en", "controls": {},
                 "axes": [{"id": "t", "word": "tense", "contrast_pairs": [{"positive": "p", "negative": "n"}]}]})
    assert "contrast_pairs" not in seen[0]
    sent = json.loads(node.calls[0]["inputs"]["axes"])
    assert all("p" != pair["positive"] for pair in sent[0]["contrast_pairs"])


@pytest.mark.parametrize("change,status", [
    ({"model_id": None}, 400),
    ({"mode": "wavetable"}, 400),
    ({"prompt": "  "}, 400),
    ({"axes": "tense"}, 400),
    ({"axes": [{"id": "Bad Id", "word": "x"}]}, 400),
    ({"axes": [{"id": "a", "word": "x"}, {"id": "a", "word": "y"}]}, 400),
    ({"axes": [{"id": "a", "word": " "}]}, 400),
    ({"axes": [{"id": f"a{i}", "word": "w"} for i in range(13)]}, 400),
    ({"axes": [{"id": "a", "word": "x", "preset": "nonexistent"}]}, 400),
    ({"controls": {"temperature": "hot"}}, 400),
    ({"controls": {"tempo": 10 ** 400}}, 400),
    ({"controls": {"strengths": {"nonexistent": 0.5}}}, 400),
    ({"controls": {"shares": {"nonexistent": 0.5}}}, 400),
    ({"axes": [{"id": "a", "stop": "nonexistent"}]}, 400),
    ({"prompt": "", "preselection": {"primary": "erotic", "theme": "seafaring", "style": "classical"}}, 400),
    ({"preselection": {"primary": "historical", "theme": "seafaring", "style": "classical"}}, 400),
    ({"prompt": "", "preselection": {"primary": "historical", "theme": "racial_problem",
                                     "style": "classical"}}, 400),
    ({"prompt": "", "preselection": {"primary": "historical", "theme": "seafaring", "style": "racy"}}, 400),
    ({"prompt": "", "preselection": {"primary": "historical", "theme": "seafaring", "style": "classical",
                                     "chapters": 16}}, 400),
    ({"prompt": "", "preselection": {"primary": "historical", "theme": "seafaring", "style": "classical",
                                     "characters": {"men": -1}}}, 400),
    ({"prompt": "", "preselection": {"primary": "historical", "theme": "seafaring", "style": "classical",
                                     "colour": "red"}}, 400),
    ({"controls": [1]}, 400),
    ({"seed": -5}, 400),
    ({"seed": "x"}, 400),
])
def test_a_shape_or_a_number_that_cannot_be_read_is_refused_as_json(wired, change, status):
    node = use(wired, FakeNode([("done", DONE)]))
    r = post(wired, {**BODY, **change})
    assert r.status_code == status and r.mimetype == "application/json"
    assert r.get_json()["error"]
    assert node.calls == []


def test_a_model_the_rows_do_not_have_is_refused_before_anything_runs(wired):
    wired.monkeypatch.undo()
    wired.monkeypatch.setattr(text_routes, "resolve_safety_level", lambda: "kids")
    wired.monkeypatch.setattr(text_routes, "check_intake_texts", lambda fields, level: PASSED_INTAKE)
    node = use(wired, FakeNode([("done", DONE)]))
    r = post(wired, {**BODY, "model_id": "nobody/none-7b"})
    assert r.status_code == 400 and "no row of the Text Lab" in r.get_json()["error"]
    assert node.calls == []


def test_no_axes_at_all_is_a_run(wired):
    node = use(wired, FakeNode(played(tok("x.", True))))
    r = post(wired, {**BODY, "axes": [], "controls": {}})
    assert r.status_code == 200
    assert json.loads(node.calls[0]["inputs"]["axes"]) == []


# ---------------------------------------------------------------------------
# What reaches the node

def test_the_node_is_given_the_validated_request_and_the_wording(wired):
    node = use(wired, FakeNode([("done", DONE)]))
    post(wired, {**BODY, "language": "de", "controls": {"temperature": 7, "tempo": -3,
                                                         "strengths": {"tension": 2}}, "seed": -1})
    i = node.calls[0]["inputs"]
    assert i["llm_name"] == "dir--m" and i["mode"] == "injection" and i["prompt"] == BODY["prompt"]
    assert i["instruction"] == text_probes.LIVE_TEXT_WORDING["de"]["instruction"]
    assert "Steuerzeile" in i["instruction"], "the system turn says what the line is"
    assert i["line_item"] == "{word}: {value} von 10."
    assert json.loads(i["controls"]) == {"temperature": 2.0, "tempo": 0.0, "strengths": {"tension": 1.0}}
    assert json.loads(i["axes"]) == AXES and i["schedule"] == "[]" and i["target_layer"] == ""
    assert isinstance(i["seed"], int) and 0 <= i["seed"] < 2 ** 32, "-1 is drawn"

    post(wired, {**BODY, "language": "fr"})
    j = node.calls[1]["inputs"]
    assert j["instruction"] == text_probes.LIVE_TEXT_WORDING["en"]["instruction"]
    assert j["line_item"] == "{word}: {value} of 10." and j["seed"] == 7

    # Where no line stands, the system turn says nothing of one.
    post(wired, {**BODY, "language": "de", "axes": [], "controls": {}})
    post(wired, {**BODY, "language": "de", "mode": "vector", "controls": {}})
    assert [c["inputs"]["instruction"] for c in node.calls[2:]] == ["Schreibe den Text weiter."] * 2


def test_the_vector_mode_gives_a_preset_its_pairs_and_a_word_its_carriers(wired):
    node = use(wired, FakeNode([("done", DONE)]))
    post(wired, {**BODY, "mode": "vector", "controls": {}, "language": "de",
                 "axes": [{"id": "a1", "word": "Spannung", "preset": "spannung"},
                          {"id": "a2", "word": "tension"},
                          {"id": "a3", "word": " Wut "},
                          {"id": "a4", "word": "Wut", "preset": "spannung"}]})
    sent = json.loads(node.calls[0]["inputs"]["axes"])
    spannung = next(p for p in text_probes.LIVE_TEXT_PRESETS if p["id"] == "spannung")
    assert sent[0] == {"id": "a1", "word": "Spannung", "contrast_pairs": spannung["contrast_pairs"]}
    assert sent[1]["contrast_pairs"] == spannung["contrast_pairs"], "the preset's word in English, any case"
    carriers = text_probes.LIVE_WORD_CARRIERS["de"]
    assert sent[2]["word"] == "Wut"
    assert sent[2]["contrast_pairs"] == [{"positive": pos.replace("{w}", "Wut"), "negative": neg}
                                         for pos, neg in carriers]
    assert sent[3]["contrast_pairs"] == sent[2]["contrast_pairs"], "the word decides, not the id"
    # The injection mode sends the words alone.
    post(wired, {**BODY, "controls": {}, "axes": [{"id": "a1", "word": "Spannung", "preset": "spannung"}]})
    assert json.loads(node.calls[1]["inputs"]["axes"]) == [{"id": "a1", "word": "Spannung"}]


def test_the_preset_axes_are_said_in_the_pages_language(wired):
    with wired.app.test_client() as c:
        de = c.get("/api/text/live/axes?language=de").get_json()["axes"]
        en = c.get("/api/text/live/axes?language=en").get_json()["axes"]
        fr = c.get("/api/text/live/axes?language=fr").get_json()["axes"]
    assert de == [{"id": "spannung", "word": "Spannung"}, {"id": "emotion", "word": "Emotion"}]
    assert en == fr == [{"id": "spannung", "word": "Tension"}, {"id": "emotion", "word": "Emotion"}]


def test_every_preset_pair_differs_and_the_carriers_hold_the_word_once():
    for preset in text_probes.LIVE_TEXT_PRESETS:
        assert set(preset["words"]) == {"de", "en"} and preset["contrast_pairs"]
        for pair in preset["contrast_pairs"]:
            assert pair["positive"].strip() and pair["negative"].strip()
            assert pair["positive"] != pair["negative"]
    for carriers in text_probes.LIVE_WORD_CARRIERS.values():
        for pos, neg in carriers:
            assert pos.count("{w}") == 1 and "{w}" not in neg


# ---------------------------------------------------------------------------
# The controls

class FakeComfy:
    def __init__(self, answer):
        self.answer = answer
        self.calls = []

    def __call__(self, method, path, data=None):
        self.calls.append((method, path, data))
        return self.answer


def controls(wired, comfy, run_id="abc123", body=None):
    from my_app.services import text_client
    from my_app.routes import text_routes
    wired.monkeypatch.setattr(text_client.TextClient, "_comfyui",
                              lambda self, m, p, d=None: comfy(m, p, d))
    # A run this process started, without an owner (no one is signed in here);
    # a run id it never started is closed before ComfyUI is asked (UCD-591 F1.2).
    wired.monkeypatch.setitem(text_routes._live_run_owners, run_id, None)
    with wired.app.test_client() as c:
        return c.post(f"/api/text/live/{run_id}/controls", json=body if body is not None else {})


def test_the_controls_are_clamped_and_forwarded_and_the_state_passes_through(wired):
    comfy = FakeComfy({"state": "running"})
    r = controls(wired, comfy, body={"temperature": 9, "tempo": 99,
                                     "strengths": {"tension": -3, "warmth": 0.3},
                                     "shares": {"tension": 1.5, "warmth": -0.2}})
    assert r.status_code == 200 and r.get_json() == {"state": "running"}
    assert comfy.calls == [("POST", "/ai4artsed/llm/live/abc123",
                            {"temperature": 2.0, "tempo": 50.0, "strengths": {"tension": -1.0, "warmth": 0.3},
                             "shares": {"tension": 1.0, "warmth": 0.0}})]
    r = controls(wired, FakeComfy({"state": "pending"}), body={"tempo": 0})
    assert r.status_code == 200 and r.get_json() == {"state": "pending"}


def test_a_run_that_has_ended_answers_404_closed(wired):
    r = controls(wired, FakeComfy({"state": "closed", "http_status": 404}), body={"tempo": 3})
    assert r.status_code == 404 and r.get_json() == {"state": "closed"}


def test_comfyui_out_of_reach_is_502_with_the_cause(wired):
    r = controls(wired, FakeComfy({"error": "Nothing answers where ComfyUI should be", "http_status": 503}),
                 body={"tempo": 3})
    assert r.status_code == 502 and "Nothing answers" in r.get_json()["error"]


@pytest.mark.parametrize("run_id,body", [("bad id!", {}), ("x" * 65, {}), ("ok", {"tempo": "fast"}),
                                         ("ok", {"strengths": {"Bad Id": 1}}), ("ok", {"temperature": True}),
                                         ("ok", {"shares": {"Bad Id": 1}}), ("ok", {"shares": [0.5]}),
                                         ("ok", {"shares": {"tension": "half"}}),
                                         ("ok", {"tempo": 10 ** 400})])
def test_a_run_id_or_value_that_cannot_be_read_is_refused_without_a_call(wired, run_id, body):
    comfy = FakeComfy({"state": "running"})
    r = controls(wired, comfy, run_id=run_id, body=body)
    assert r.status_code in (400, 404) and comfy.calls == []


def test_comfyuis_own_state_answer_is_no_failure_for_the_client(monkeypatch):
    """TextClient._comfyui hands a {"state"} body of a non-2xx answer on with
    its status, where it used to turn every such answer into an error."""
    import requests
    from my_app.services import text_client

    class Resp:
        status_code = 404
        ok = False

        def json(self):
            return {"state": "closed"}
    monkeypatch.setattr(requests, "post", lambda url, json=None, timeout=None: Resp())
    client = text_client.TextClient()
    assert client._comfyui("POST", "/ai4artsed/llm/live/x", {}) == {"state": "closed", "http_status": 404}


# ---------------------------------------------------------------------------
# The shared stream machinery of the local LLM client

def _result(**ui):
    outputs = {llm_client.NODE_ID: {k: [v] for k, v in ui.items()}}
    return SimpleNamespace(prompt_id="p1", media_files=[], execution_time=0.1, outputs_metadata=outputs)


def test_node_stream_hands_on_the_events_then_the_nodes_result(monkeypatch):
    seen = {}

    def fake_track(workflow, on_progress=None, on_event=None):
        seen["workflow"] = workflow
        on_progress(SimpleNamespace(event_type="submitted", prompt_id="p1"))
        on_event("ai4artsed.llm.live", {"text": "a", "closes": False, "index": 0})
        on_event("ai4artsed.llm.token", {"text": "other node's event"})
        on_event("ai4artsed.llm.live", {"text": "b.", "closes": True, "index": 1})
        return _result(result=json.dumps(DONE))

    monkeypatch.setattr(LLMClient, "_track", staticmethod(fake_track))
    ended = []
    items = list(LLMClient.node_stream("ai4artsed_llm_live_text", {"prompt": "x"}, "ai4artsed.llm.live",
                                       workload="text:live", on_connection=ended.append))
    assert [k for k, _ in items] == ["token", "token", "done"]
    assert items[0][1]["text"] == "a" and items[1][1]["closes"] is True
    assert items[2] == ("done", DONE)
    assert seen["workflow"] == {llm_client.NODE_ID: {"class_type": "ai4artsed_llm_live_text",
                                                     "inputs": {"prompt": "x"}}}
    assert len(ended) == 1 and callable(ended[0])


def test_node_stream_runs_under_its_workload_and_says_a_broken_run(monkeypatch):
    from my_app.services.generation_abort import CURRENT_OUTPUT_CONFIG
    keys = []

    def failing(workflow, on_progress=None, on_event=None):
        keys.append(CURRENT_OUTPUT_CONFIG.get())
        on_event("ai4artsed.llm.live", {"text": "par"})
        raise RuntimeError("ComfyUI execution error: gone")

    monkeypatch.setattr(LLMClient, "_track", staticmethod(failing))
    items = list(LLMClient.node_stream("ai4artsed_llm_live_text", {}, "ai4artsed.llm.live",
                                       workload="text:live"))
    assert keys == ["text:live"]
    assert items[0][0] == "token" and items[1][0] == "error" and "gone" in items[1][1]


def test_node_stream_without_the_nodes_answer_is_an_error(monkeypatch):
    monkeypatch.setattr(LLMClient, "_track", staticmethod(
        lambda workflow, on_progress=None, on_event=None: SimpleNamespace(
            prompt_id="p2", outputs_metadata={})))
    items = list(LLMClient.node_stream("ai4artsed_llm_live_text", {}, "ai4artsed.llm.live"))
    assert len(items) == 1 and items[0][0] == "error" and "without the node's answer" in items[0][1]


def test_a_reader_of_node_stream_that_leaves_ends_the_run(monkeypatch):
    cancelled = []
    monkeypatch.setattr(llm_client, "_cancel_at_comfyui", cancelled.append)
    gate = threading.Event()

    def writing(workflow, on_progress=None, on_event=None):
        on_progress(SimpleNamespace(event_type="submitted", prompt_id="p5"))
        on_event("ai4artsed.llm.live", {"text": "one"})
        gate.wait(5)
        raise RuntimeError("ComfyUI execution interrupted: p5")

    monkeypatch.setattr(LLMClient, "_track", staticmethod(writing))
    stream = LLMClient.node_stream("ai4artsed_llm_live_text", {}, "ai4artsed.llm.live")
    assert next(stream)[0] == "token"
    stream.close()
    deadline = time.time() + 5
    while time.time() < deadline and cancelled != ["p5"]:
        time.sleep(0.02)
    assert cancelled == ["p5"]
    gate.set()


def test_the_history_sweep_covers_the_played_text_too():
    text = Path(llm_client.__file__).read_text(encoding="utf-8")
    assert "LIVE_TEXT_NODE" in text
    assert text_probes.LIVE_TEXT_NODE == "ai4artsed_llm_live_text"
    assert text_probes.LIVE_TEXT_WORKLOAD == "text:live"


def test_the_wording_is_one_constant_with_both_languages():
    assert set(text_probes.LIVE_TEXT_WORDING) == {"de", "en"}
    for entry in text_probes.LIVE_TEXT_WORDING.values():
        assert set(entry) == {"instruction", "plain", "line_item"}
        assert "{word}" in entry["line_item"] and "{value}" in entry["line_item"]


# ---------------------------------------------------------------------------
# Dahl's machine: the preselection, the stops, the gauge

PRESELECTION = {"primary": "historical", "theme": "seafaring", "style": "whimsical",
                "characters": {"men": 6, "women": 4, "children": 1}, "chapters": 15,
                "obscure_word": True}


def test_the_buttons_pressed_before_the_run_are_its_prompt(wired):
    node = use(wired, FakeNode([("done", DONE)]))
    r = post(wired, {**BODY, "prompt": "", "language": "de", "preselection": PRESELECTION})
    assert r.status_code == 200
    assert node.calls[0]["inputs"]["prompt"] == (
        "Schreibe einen historischen Roman über die Seefahrt, im verspielten Stil. "
        "Darin kommen 6 Männer, 4 Frauen und 1 Kind vor. Er hat 15 Kapitel, und jedes beginnt "
        "mit einer eigenen Zeile „Kapitel“ und seiner Nummer. "
        "Verwende im Text mindestens ein langes, obskures Wort.")
    post(wired, {**BODY, "prompt": None, "language": "en",
                 "preselection": {**PRESELECTION, "characters": {"women": 1}, "chapters": 1,
                                  "obscure_word": False}})
    assert node.calls[1]["inputs"]["prompt"] == (
        "Write a historical novel about seafaring, in a whimsical style. Its characters are "
        "1 woman. It has one chapter, and it begins with a line of its own, \"Chapter 1\".")


def test_the_left_out_buttons_are_in_no_row():
    from my_app.services import live_text_dahl
    pressed = {b for row in live_text_dahl.DAHL_ROWS.values() for b in row}
    assert not pressed & {"erotic", "racy", "racial_problem"}


@pytest.mark.parametrize("mode", ["injection", "vector"])
def test_a_stop_carries_its_word_and_its_pairs_in_the_pages_language_in_both_modes(wired, mode):
    from my_app.services import live_text_dahl
    node = use(wired, FakeNode([("done", DONE)]))
    post(wired, {**BODY, "mode": mode, "language": "de",
                 "axes": [{"id": "s1", "stop": "passion"}, {"id": "w1", "word": "Nebel"}],
                 "controls": {"strengths": {"s1": -0.4}, "shares": {"s1": 0.3}}})
    sent = json.loads(node.calls[0]["inputs"]["axes"])
    passion = live_text_dahl.dahl_stop("passion")
    assert sent[0] == {"id": "s1", "word": "Leidenschaft",
                       "contrast_pairs": passion["contrast_pairs"]["de"]}
    assert ("contrast_pairs" in sent[1]) == (mode == "vector"), "a typed word as before"
    assert json.loads(node.calls[0]["inputs"]["controls"]) == {"strengths": {"s1": -0.4},
                                                               "shares": {"s1": 0.3}}
    post(wired, {**BODY, "mode": mode, "language": "fr", "axes": [{"id": "s1", "stop": "passion"}],
                 "controls": {}})
    assert json.loads(node.calls[1]["inputs"]["axes"])[0]["word"] == "Passion"


def test_every_stop_has_sixteen_minimal_pairs_per_language_ending_where_they_are_read():
    from my_app.services import live_text_dahl
    ids = [s["id"] for s in live_text_dahl.DAHL_STOPS]
    assert ids == ["tension", "surprise", "humour", "pathos", "mystery", "power", "profundity",
                   "passion"]
    for stop in live_text_dahl.DAHL_STOPS:
        assert set(stop["words"]) == set(stop["contrast_pairs"]) == {"de", "en"}
        for pairs in stop["contrast_pairs"].values():
            assert len(pairs) == 16
            for pair in pairs:
                assert pair["positive"] != pair["negative"]
                assert pair["positive"].endswith(".") and pair["negative"].endswith(".")


def test_a_word_carries_the_gauge_and_the_time_of_its_tokens(wired):
    first = {"text": "Es", "closes": False, "index": 0, "reading": {"s1": 0.25}, "at": 1.5,
             "controls": {"temperature": 1.0, "strengths": {"s1": 0.5}, "tempo": 0}}
    second = {**first, "text": " war.", "closes": True, "index": 1, "reading": {"s1": 0.5}, "at": 1.75}
    use(wired, FakeNode([("token", {"prompt_id": "p", "node": "1", **first}),
                         ("token", {"prompt_id": "p", "node": "1", **second}),
                         ("done", {**DONE, "tokens": [first, second]})]))
    words = [f for f in frames(post(wired)) if f["type"] == "words"]
    assert [[(t["text"], t["reading"], t["at"]) for t in w["tokens"]] for w in words] == \
        [[("Es", {"s1": 0.25}, 1.5)], [(" war.", {"s1": 0.5}, 1.75)]]


def test_preparing_reads_the_stops_in_both_languages(wired, monkeypatch):
    from my_app.services import live_text_dahl
    calls = []
    monkeypatch.setattr(text_probes, "_run_node",
                        lambda c, inputs, w: calls.append(inputs) or {"result": '{"axes": []}'})
    out, refusal = text_probes.prepare_live_axes("m")
    assert refusal is None and out == {"axes": []}
    axes = json.loads(calls[0]["axes"])
    stops = {(a["id"], a["word"]) for a in axes if a["id"].startswith("dahl-")}
    assert len(stops) == 2 * len(live_text_dahl.DAHL_STOPS)
    assert ("dahl-passion-de", "Leidenschaft") in stops and ("dahl-passion-en", "Passion") in stops


def test_the_page_reads_what_the_machine_offers_in_its_language(wired):
    from my_app.services import live_text_dahl
    with wired.app.test_client() as c:
        de = c.get("/api/text/live/dahl?language=de").get_json()
        fr = c.get("/api/text/live/dahl?language=fr").get_json()
    assert [s["id"] for s in de["stops"]] == [s["id"] for s in live_text_dahl.DAHL_STOPS]
    assert de["stops"][-1] == {"id": "passion", "word": "Leidenschaft"}
    assert fr["stops"][-1] == {"id": "passion", "word": "Passion"}
    assert de["rows"] == {row: list(b) for row, b in live_text_dahl.DAHL_ROWS.items()}
    assert de["characters"] == ["men", "women", "children"]
    assert (de["max_characters"], de["max_chapters"]) == (12, 15)
    assert (de["chapter_word"], fr["chapter_word"]) == ("Kapitel", "Chapter")
    # The word the page counts is the word the prompt asks for.
    for lang, word in (("de", "Kapitel"), ("en", "Chapter")):
        prompt = live_text_dahl.dahl_prompt({**PRESELECTION, "chapters": 2}, lang)
        assert word in prompt
