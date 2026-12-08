#!/usr/bin/env python3
"""The step trail of a chat turn (services/turn_steps.py, 2026-12-08).

What this file holds:
  * every tool the registry holds has a step kind, and every kind and count
    word has its label in en.ts;
  * a turn records one step per tool round, and a draft the evidence duty
    returns or a spent budget keeps the number of the step it belongs to;
  * at kids and youth no query, address or title leaves the server; at the
    other levels the query and the outcome of a search do;
  * the trail rides in the `run_phase` frame beside the phase, and a change
    flushes a frame.

Nothing here reaches a provider or a GPU.

Run:  python3 -m pytest devserver/tests/test_turn_steps.py -q
"""
import json
import re
import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pytest
from flask import Flask

from my_app.routes import chat_routes
from my_app.services import streaming_response as SR
from my_app.services import turn_steps as TS
from my_app.services.tool_registry import get_tool_registry

EN_TS = (Path(__file__).resolve().parents[2]
         / "public" / "ai4artsed-frontend" / "src" / "i18n" / "en.ts")

LOOKUP_CALL = [{
    "id": "call_1",
    "type": "function",
    "function": {"name": "lookup_scenarios",
                 "arguments": json.dumps({"competence": "Engage 4 Advanced"})},
}]
TOOL_ROUND = {"content": "", "thinking": None, "tool_calls": LOOKUP_CALL}
ANSWER = "Kein Lehrszenario der Nutzungsberichte ist dieser Maßnahme zugeordnet."
RESONA_DATA = {
    "message": "Welche Instrumente sind für AI-Lit Engage 4 advanced geeignet?",
    "context": {"resona_mode": True, "language": "de", "device_id": "test-device"},
}


@pytest.fixture
def app_ctx():
    app = Flask(__name__)
    with app.test_request_context("/api/chat", json={}):
        yield


# ---------------------------------------------------------------------------
# 1. Every tool has a kind, every kind a label
# ---------------------------------------------------------------------------

def test_every_registered_tool_has_a_step_kind():
    registered = set(get_tool_registry()._tools)
    assert registered - set(TS.STEP_KINDS) == set(), "tools without a step kind"
    assert set(TS.STEP_KINDS) - registered == set(), "step kinds for tools that do not exist"


def _en_block(path: str) -> str:
    """The text of one nested object literal in en.ts, found by its key path."""
    src = EN_TS.read_text(encoding="utf-8")
    pos = 0
    for key in path.split("."):
        m = re.compile(r"\b" + re.escape(key) + r"\s*:\s*\{").search(src, pos)
        assert m, f"{path}: no '{key}' block in en.ts"
        pos = m.end()
    depth, i = 1, pos
    while depth:
        depth += {"{": 1, "}": -1}.get(src[i], 0)
        i += 1
    return src[pos:i - 1]


def _keys(block: str) -> set:
    return set(re.findall(r"^\s*([A-Za-z]+)\s*:", block, re.M))


def test_every_kind_and_count_word_has_its_label_in_en_ts():
    kinds = {k for k, _ in TS.STEP_KINDS.values()}
    acts = {a for _, a in TS.STEP_KINDS.values()}
    assert kinds - _keys(_en_block("llmStatus.steps.kinds")) == set()
    assert acts - _keys(_en_block("llmStatus.steps.count")) == set()


# ---------------------------------------------------------------------------
# 2. The trail of a turn
# ---------------------------------------------------------------------------

def _run_turn(monkeypatch, level, last_result):
    def fake_execute(name, arguments, context=None, *, level=None, language=None):
        return ("No teaching scenario of the use reports matches "
                "competence='Engage 4 Advanced'.")

    def helper(**kwargs):
        yield ("result", last_result if kwargs.get("tool_choice") == "none" else TOOL_ROUND)

    monkeypatch.setattr(get_tool_registry(), "execute", fake_execute)
    monkeypatch.setattr(chat_routes, "call_chat_helper_stream", helper)
    place = SR.RunPlace()
    token = SR._run_place.set(place)
    try:
        evs = list(chat_routes._chat_events(dict(RESONA_DATA), level))
    finally:
        SR._run_place.reset(token)
    return evs, place.phase()


@pytest.mark.usefixtures("chat_checks_pass")
def test_a_spent_budget_stands_as_the_last_step_with_its_refused_call(app_ctx, monkeypatch):
    evs, snap = _run_turn(monkeypatch, "adult",
                          {"content": ANSWER, "thinking": None, "tool_calls": None})
    assert evs[-1]["type"] == "done", evs[-1]
    steps = snap["steps"]
    assert [s["n"] for s in steps] == [1, 2, 3, 4, 5, 6]
    for s in steps[:5]:
        assert s["now"] is None and isinstance(s["seconds"], float)
        assert s["calls"] == [{"kind": "scenarioSearch", "act": "search",
                               "object": "Engage 4 Advanced", "outcome": "miss"}]
    last = steps[5]
    # The round that spent the budget asked for one call, which was not made,
    # and the call after it is the answer, inside the same step.
    assert last["calls"] == [] and last["refused"] == 1
    assert last["now"] == "answer" and last["part"] == 1
    assert snap["step"] == 6


@pytest.mark.usefixtures("chat_checks_pass")
@pytest.mark.parametrize("level", ["kids", "youth", None])
def test_kids_youth_and_an_unknown_level_send_kind_and_count_only(app_ctx, monkeypatch, level):
    _evs, snap = _run_turn(monkeypatch, level,
                           {"content": ANSWER, "thinking": None, "tool_calls": None})
    calls = [c for s in snap["steps"] for c in s["calls"]]
    assert calls and all(c == {"kind": "scenarioSearch", "act": "search"} for c in calls)
    assert "Engage" not in json.dumps(snap)


# ---------------------------------------------------------------------------
# 3. Steps, parts and durations
# ---------------------------------------------------------------------------

class Clock:
    def __init__(self):
        self.t = 100.0

    def __call__(self):
        return self.t


def test_a_returned_draft_keeps_its_step_and_a_new_round_closes_it():
    sent, clock = [], Clock()
    trail = TS.TurnSteps(detailed=True, publish=sent.append, clock=clock)
    trail.begin(1)
    clock.t += 4
    trail.returned()
    trail.begin(1)
    assert sent[-1][0]["part"] == 1 and sent[-1][0]["now"] == "model"
    trail.tools()
    trail.call("search_websites", {"query": "Rheinberger", "site_id": "x"},
               "No hits on x for 'Rheinberger'.")
    clock.t += 3
    trail.begin(2)
    first, second = sent[-1]
    assert first["seconds"] == 7.0 and first["now"] is None and first["returned"] == 1
    assert first["calls"] == [{"kind": "webSearch", "act": "search",
                               "object": "Rheinberger", "outcome": "miss"}]
    assert second == {"n": 2, "calls": [], "returned": 0, "refused": 0,
                      "now": "model", "part": 0, "seconds": None}


def test_a_page_reads_as_host_and_path():
    trail = TS.TurnSteps(detailed=True, publish=lambda s: None)
    trail.begin(1)
    said = trail.call("read_webpage",
                      {"url": "https://www.kubi-online.de/artikel/forschendes-theater/"}, "Title: x")
    assert said == {"object": "kubi-online.de/artikel/forschendes-theater", "outcome": ""}


def test_a_failed_tool_says_so():
    trail = TS.TurnSteps(detailed=True, publish=lambda s: None)
    trail.begin(1)
    assert trail.call("read_webpage", {"url": "https://x.org/a"},
                      "Error: the page could not be reached")["outcome"] == "failed"


def test_the_log_gets_the_object_at_every_level():
    trail = TS.TurnSteps(detailed=False, publish=lambda s: None)
    trail.begin(1)
    assert trail.call("lookup_knowledge", {"query": "Experimentalsystem"},
                      "No knowledge-library hits for 'Experimentalsystem'.") == {
        "object": "Experimentalsystem", "outcome": "miss"}


def test_a_publisher_that_raises_does_not_break_the_turn():
    def boom(_steps):
        raise RuntimeError("no stream")

    trail = TS.TurnSteps(detailed=True, publish=boom)
    trail.begin(1)
    trail.tools()


def test_a_library_that_raises_does_not_break_the_turn(monkeypatch):
    from my_app.services import knowledge_library as kl

    def broken(_doc_id):
        raise sqlite3.DatabaseError("file is not a database")

    monkeypatch.setattr(kl, "doc_card", broken)
    sent = []
    trail = TS.TurnSteps(detailed=True, publish=sent.append)
    trail.begin(1)
    assert trail.call("read_knowledge", {"doc_id": "kl-7"}, "## A passage") == {
        "object": "", "outcome": ""}
    assert sent[-1][0]["calls"] == [{"kind": "document", "act": "read"}]


def test_a_refused_read_is_named_by_its_id_and_no_title_is_looked_up(monkeypatch):
    from my_app.services import knowledge_library as kl

    def must_not_run(_doc_id):
        raise AssertionError("the library was asked for a title")

    monkeypatch.setattr(kl, "doc_card", must_not_run)
    trail = TS.TurnSteps(detailed=True, publish=lambda s: None)
    trail.begin(1)
    assert trail.call(
        "read_research", {"doc_id": "fixed-42"},
        "Error: this path opens the research section only, and 'fixed-42' is not in it.",
    ) == {"object": "fixed-42", "outcome": "failed"}


def test_a_page_address_leaves_query_fragment_and_login_behind():
    assert TS._address(
        "https://user:pw@www.Example.org:8443/a%20b/?email=jane%40school.de#top"
    ) == "example.org:8443/a b"


def test_format_characters_do_not_reach_the_row():
    assert TS._clip("abc‮def​ g") == "abcdef g"


def test_past_the_cap_the_calls_of_a_step_are_counted():
    sent = []
    trail = TS.TurnSteps(detailed=True, publish=sent.append)
    trail.begin(1)
    extra = 3
    for i in range(TS.OBJECTS_PER_STEP + extra):
        said = trail.call("lookup_knowledge", {"query": f"q{i}"}, "hits")
    assert said["object"] == f"q{TS.OBJECTS_PER_STEP + extra - 1}"
    calls = sent[-1][0]["calls"]
    assert all("object" in c for c in calls[:TS.OBJECTS_PER_STEP])
    assert calls[TS.OBJECTS_PER_STEP:] == [{"kind": "library", "act": "search"}] * extra


@pytest.mark.usefixtures("chat_checks_pass")
def test_a_call_stands_in_its_line_while_it_runs(app_ctx, monkeypatch):
    seen = []

    def fake_execute(name, arguments, context=None, *, level=None, language=None):
        seen.append(SR._run_place.get().phase())
        return ("No teaching scenario of the use reports matches "
                "competence='Engage 4 Advanced'.")

    def helper(**kwargs):
        yield ("result", {"content": ANSWER, "thinking": None, "tool_calls": None}
               if seen else TOOL_ROUND)

    monkeypatch.setattr(get_tool_registry(), "execute", fake_execute)
    monkeypatch.setattr(chat_routes, "call_chat_helper_stream", helper)
    place = SR.RunPlace()
    token = SR._run_place.set(place)
    try:
        list(chat_routes._chat_events(dict(RESONA_DATA), "adult"))
    finally:
        SR._run_place.reset(token)
    running = seen[0]["steps"][-1]
    assert running["now"] == "tools"
    assert running["calls"] == [{"kind": "scenarioSearch", "act": "search",
                                 "object": "Engage 4 Advanced"}]


def test_a_read_is_named_by_its_title_once_it_is_through(monkeypatch):
    from my_app.services import knowledge_library as kl

    monkeypatch.setattr(kl, "doc_card", lambda doc_id: {"title": "Experimentalsysteme"})
    sent = []
    trail = TS.TurnSteps(detailed=True, publish=sent.append)
    trail.begin(1)
    trail.start("read_knowledge", {"doc_id": "kl-7"})
    assert sent[-1][0]["calls"] == [{"kind": "document", "act": "read"}]
    trail.finish("read_knowledge", {"doc_id": "kl-7"}, "## A passage")
    assert sent[-1][0]["calls"] == [{"kind": "document", "act": "read",
                                     "object": "Experimentalsysteme"}]


def test_a_call_that_was_not_run_stands_as_failed():
    sent = []
    trail = TS.TurnSteps(detailed=True, publish=sent.append)
    trail.begin(1)
    trail.finish("look_at_image", {"question": "Was hält die Figur?"},
                 "No further looks at this picture in this turn", refused=True)
    assert sent[-1][0]["calls"] == [{"kind": "imageAnalysis", "act": "ask",
                                     "object": "Was hält die Figur?", "outcome": "failed"}]


def test_a_compose_that_fails_after_its_tool_is_marked_failed():
    sent = []
    trail = TS.TurnSteps(detailed=True, publish=sent.append)
    trail.begin(1)
    trail.call("compose_media", {"image_ref": "r1"}, "Composing …")
    trail.failed()
    assert sent[-1][0]["calls"] == [{"kind": "composition", "act": "start",
                                     "outcome": "failed"}]


def test_returned_and_refused_go_out_with_the_next_begin():
    sent = []
    trail = TS.TurnSteps(detailed=True, publish=sent.append)
    trail.begin(1)
    before = len(sent)
    trail.returned()
    trail.refused(2)
    assert len(sent) == before
    trail.begin(1)
    assert sent[-1][0]["returned"] == 1 and sent[-1][0]["refused"] == 2
    assert sent[-1][0]["part"] == 1 and sent[-1][0]["now"] == "answer"


def test_acts_follow_what_the_call_does():
    assert TS.call_kind("generate_media", {}) == ("generation", "request")
    assert TS.call_kind("canvas_graph_library", {"action": "save"}) == ("apparatusLibrary", "write")
    assert TS.call_kind("canvas_graph_library", {"action": "list"}) == ("apparatusLibrary", "search")
    assert TS.call_kind("lookup_reference", {}) == ("handbook", "read")
    # The handbook's section ids are shelf marks, never shown.
    assert TS.call_object("lookup_reference", {"section": "cross_cutting_functions"}) == ""


def test_arguments_that_are_not_an_object_do_not_break_the_turn():
    trail = TS.TurnSteps(detailed=True, publish=lambda s: None)
    trail.begin(1)
    assert trail.call("search_websites", ["x"], "Error: bad arguments") == {
        "object": "", "outcome": "failed"}


# ---------------------------------------------------------------------------
# 4. The trail on the wire
# ---------------------------------------------------------------------------

def test_the_trail_rides_with_the_phase_and_a_change_wakes_the_stream():
    woken = []
    place = SR.RunPlace()
    place.set_wake(woken.append)
    place.note_phase("thinking", step=1, count=0)
    steps = [{"n": 1, "calls": [], "returned": 0, "refused": 0,
              "now": "model", "part": 0, "seconds": None}]
    place.note_steps(steps)
    place.note_steps(steps)  # unchanged: no second frame
    assert len(woken) == 2
    assert woken[-1] == {"phase": "thinking", "step": 1, "count": 0, "steps": steps}
    steps[0]["now"] = "tools"  # the caller's list is not the one held
    assert place.phase()["steps"][0]["now"] == "model"
    place.note_phase("searching", step=1, count=0)
    assert woken[-1]["steps"][0]["now"] == "model"


def test_a_trail_without_a_phase_carries_no_phase_key():
    place = SR.RunPlace()
    place.note_steps([])
    assert place.phase() == {"steps": []}


def test_the_heartbeat_carries_the_trail():
    place = SR.RunPlace()
    token = SR._run_place.set(place)
    try:
        SR.note_phase("thinking", step=2, count=1)
        SR.note_steps([{"n": 1}])
        beat = SR.heartbeat_comment()
    finally:
        SR._run_place.reset(token)
    frame = [b for b in beat.split("\n\n") if b.startswith("event: run_phase")][0]
    data = json.loads(frame.split("data: ", 1)[1])
    assert data == {"phase": "thinking", "step": 2, "count": 1, "steps": [{"n": 1}]}
