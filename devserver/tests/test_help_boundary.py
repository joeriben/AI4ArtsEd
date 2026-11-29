#!/usr/bin/env python3
"""Help explains and orients; it never acts on the page. And it speaks about
the page somebody stands on.

Three things are held here:

- The two Help prompts (without a session, and with one) carry the same
  boundary: the role, the rule for a work input typed into Help instead of the
  page, and the tone. The session prompt fills its placeholders and keeps the
  tool sections.
- Help without a session gets the GIVEN VOICE note. `context` is None there,
  and `_build_voice_context` raised on it, which the caller caught: the note
  was lost without a trace.
- A page that reports only its route ("[Kontext: Aktive Seite = /latent-lab/
  mmaudio]", what the frontend sends when no view context stands) brings the
  same catalogue text and use report as the view that sets its context. Before,
  only the five places without a catalogue item were joined by route.

Nothing here reaches a provider: the chat helper is a stand-in that records
the system prompt it was handed.

Run:  ../venv/bin/python -m pytest tests/test_help_boundary.py -q
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pytest
from flask import Flask

import config
from my_app.routes import chat_routes
from my_app.routes.chat_routes import (
    GENERAL_SYSTEM_PROMPT,
    SESSION_SYSTEM_PROMPT_TEMPLATE,
    ITEM_FOR_VIEW,
    _build_voice_context,
    _item_block_for,
    _use_report_block_for,
    build_system_prompt,
)
from my_app.services import pipeline_recorder
from my_app.services import platform_items as _pi
from my_app.services.tool_registry import get_tool_registry


# The turn is under test in the last section, not what it checks.
pytestmark = pytest.mark.usefixtures("chat_checks_pass")


SECTIONS = (
    "ROLE AND BOUNDARY (HELP ONLY — NO PAGE ACTIONS):",
    "MISDIRECTED WORK INPUTS:",
    "TONE AND FORM:",
    "PLATFORM KNOWLEDGE:",
    "INTERCEPTION KNOWLEDGE:",
    "RESEARCH KNOWLEDGE:",
    "PLACES, SCENARIOS AND MEASURES:",
)

TOOLS = ("lookup_reference", "lookup_interception", "lookup_research",
         "read_research", "lookup_place", "lookup_scenarios", "read_scenario")

SESSION = {"media_type": "image", "config_name": "sd35_large",
           "safety_level": "youth", "input_text": "ein Haus am Meer",
           "interception_text": "a house by the sea", "current_stage": "4"}

CLOSING = ("Beziehe dich zuerst auf DIESE Seite und beschreibe keine andere Seite "
           "so, als wäre sie die aktuelle.")


def _section(prompt: str, head: str) -> str:
    """The text of one section, up to the next one."""
    start = prompt.index(head)
    later = [prompt.index(h) for h in SECTIONS if h in prompt and prompt.index(h) > start]
    return prompt[start:min(later)] if later else prompt[start:]


def _session_prompt() -> str:
    return SESSION_SYSTEM_PROMPT_TEMPLATE.format(**SESSION)


# ---------------------------------------------------------------------------
# The two prompts
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("prompt", [GENERAL_SYSTEM_PROMPT, _session_prompt()],
                         ids=["general", "session"])
def test_both_prompts_carry_the_sections_in_order(prompt):
    positions = [prompt.index(h) for h in SECTIONS]
    assert positions == sorted(positions)


@pytest.mark.parametrize("prompt", [GENERAL_SYSTEM_PROMPT, _session_prompt()],
                         ids=["general", "session"])
def test_both_prompts_name_the_tools_and_the_tools_exist(prompt):
    registered = set(get_tool_registry().list_names())
    for name in TOOLS:
        assert name in prompt, name
        assert name in registered, name


def test_the_misdirected_input_rule_is_the_same_in_both():
    head = "MISDIRECTED WORK INPUTS:"
    assert _section(GENERAL_SYSTEM_PROMPT, head) == _section(_session_prompt(), head)
    assert "2–3 short sentences total" in _section(GENERAL_SYSTEM_PROMPT, head)


def test_the_boundary_is_the_same_in_both():
    """The first two bullets are the boundary; the third names the tasks, and
    those differ with a session."""
    head = "ROLE AND BOUNDARY (HELP ONLY — NO PAGE ACTIONS):"
    general = _section(GENERAL_SYSTEM_PROMPT, head).splitlines()
    session = _section(_session_prompt(), head).splitlines()
    assert general[:3] == session[:3]
    assert "never performs actions on the page" in general[1]
    assert "does NOT resist or push back" in general[2]


def test_the_session_prompt_fills_every_placeholder():
    prompt = _session_prompt()
    for value in SESSION.values():
        assert value in prompt
    assert "{" not in prompt and "}" not in prompt


def test_the_session_prompt_keeps_its_tool_sections():
    """The tool sections of the session prompt end with the conversation
    language, as before UCD-502."""
    prompt = _session_prompt()
    assert prompt.rstrip().endswith("Say it in the language you were addressed in.")


@pytest.mark.parametrize("context", [None, SESSION], ids=["general", "session"])
def test_no_retired_name_in_either_prompt(context):
    prompt = build_system_prompt(context, language="de")
    for name in ("Trashy", "Träshy", "Persona"):
        assert name not in prompt, name


# ---------------------------------------------------------------------------
# The voice note
# ---------------------------------------------------------------------------

def test_voice_note_without_a_session():
    note = _build_voice_context(None, None)
    assert note.startswith("GIVEN VOICE")


def test_help_without_a_session_carries_the_voice_note():
    assert "GIVEN VOICE" in build_system_prompt(None, language="de")


# ---------------------------------------------------------------------------
# A page reporting its route alone
# ---------------------------------------------------------------------------

ROUTED = sorted({(view, _pi.get(item_id)["route"])
                 for view, item_id in ITEM_FOR_VIEW.items()
                 if _pi.get(item_id) and _pi.get(item_id).get("route")})


def test_every_mapped_view_has_a_route():
    assert len(ROUTED) == len(ITEM_FOR_VIEW)


@pytest.mark.parametrize("view,route", ROUTED, ids=[v for v, _ in ROUTED])
def test_route_alone_brings_what_the_view_brings(view, route):
    by_view = f"Aktive Ansicht: {view}\n"
    by_route = f"[Kontext: Aktive Seite = {route}]"
    item_block = _item_block_for(by_route, "de")
    report = _use_report_block_for(by_route, "de")
    assert f"Route: {route}" in item_block
    assert report.startswith("Use report V ")
    assert item_block == _item_block_for(by_view, "de")
    assert report == _use_report_block_for(by_view, "de")


def test_an_unknown_route_brings_nothing():
    ctx = "[Kontext: Aktive Seite = /latent-lab/no-such-instrument]"
    assert _item_block_for(ctx, "de") == ""
    assert _use_report_block_for(ctx, "de") == ""


# ---------------------------------------------------------------------------
# The closing sentence of the page block
# ---------------------------------------------------------------------------

@pytest.fixture
def app_ctx():
    app = Flask(__name__)
    with app.test_request_context("/api/chat", json={}):
        yield


def _system_prompt_for(monkeypatch, draft_context: str) -> str:
    captured = {}

    def helper(**kwargs):
        captured["messages"] = kwargs["messages"]
        yield ("result", {"content": "gut", "thinking": None, "tool_calls": None,
                          "model_used": "stand-in/one"})

    monkeypatch.setattr(chat_routes, "call_chat_helper_stream", helper)
    list(chat_routes._chat_events({
        "message": "Wo gebe ich das ein?",
        "draft_context": draft_context,
        "context": {"language": "de"},
    }))
    return next(m["content"] for m in captured["messages"] if m["role"] == "system")


@pytest.mark.parametrize("draft_context", [
    "Aktive Ansicht: crossmodal_lab.mmaudio\n",
    "[Kontext: Aktive Seite = /latent-lab/mmaudio]",
], ids=["view", "route"])
def test_the_page_block_closes_with_this_page_first(app_ctx, monkeypatch, draft_context):
    prompt = _system_prompt_for(monkeypatch, draft_context)
    assert CLOSING in prompt
    assert ("Wenn eine Person etwas tun möchte, das diese Seite nicht bietet, sag "
            "das kurz und nenne bei Bedarf den passenden Bereich der Plattform.") in prompt
    assert "Use report V " in prompt


# ---------------------------------------------------------------------------
# view_run hands a run's texts over whole
# ---------------------------------------------------------------------------
#
# A rewritten prompt and its English translation run to ~2,300 characters
# (measured 2026-11-24 on run_1795538053249_10fc61 and run_1795536702018_324664).
# view_run cut every text at 700, so Help read a third of the prompt it was
# asked about. A text now passes whole up to 6,000 characters, and a text the
# run recorded twice (the generation prompt is mostly its translation letter for
# letter) is named the second time instead of read out again.

@pytest.fixture
def run_storage(monkeypatch, tmp_path):
    monkeypatch.setattr(config, "JSON_STORAGE_DIR", tmp_path)
    pipeline_recorder._active_recorders.clear()
    yield tmp_path
    pipeline_recorder._active_recorders.clear()


def _long(length: int, end: str) -> str:
    """A text of `length` characters whose end is recognisable."""
    return ("Ein Haus am See im Nebel. " * (length // 26 + 1))[: length - len(end)] + end


def _view(run_id: str) -> str:
    return get_tool_registry().execute("view_run", {"run_id": run_id}, level="adult", context=None)


def _single_run(storage, run_id, entities):
    recorder = pipeline_recorder.get_recorder(run_id, config_name="bauhaus", safety_level="kids",
                                device_id="dev", base_path=storage)
    for etype, text in entities:
        recorder.save_entity(etype, text)


def test_view_run_hands_a_single_runs_long_texts_over_whole(run_storage):
    interception = _long(2500, "ENDE DER INTERCEPTION")
    translation = _long(2500, "END OF TRANSLATION")
    _single_run(run_storage, "run_long_single", [
        ("translation_en", translation), ("input", "Ein Haus am See"),
        ("interception", interception), ("generation_prompt", translation),
    ])
    result = _view("run_long_single")
    assert f"- interception: {interception}\n" in result
    assert f"- translation_en: {translation}\n" in result
    assert "…" not in result


def test_view_run_names_a_repeated_text_instead_of_reading_it_twice(run_storage):
    translation = _long(2500, "END OF TRANSLATION")
    _single_run(run_storage, "run_dup_single", [
        ("translation_en", translation), ("input", "Ein Haus am See"),
        ("interception", "Ein Haus am See, gesehen"), ("generation_prompt", translation),
    ])
    result = _view("run_dup_single")
    assert result.count(translation) == 1
    assert "- generation_prompt: (same text as translation_en)" in result
    # The order the run recorded stays the order it is read in.
    labels = [line.split(":", 1)[0] for line in result.splitlines() if line.startswith("- ")]
    assert labels == ["- translation_en", "- input", "- interception", "- generation_prompt"]


def test_view_run_names_an_interception_that_repeats_the_input(run_storage):
    _single_run(run_storage, "run_dup_input", [
        ("input", "Ein Haus am See"), ("interception", "Ein Haus am See"),
    ])
    result = _view("run_dup_input")
    assert "- input: Ein Haus am See" in result
    assert "- interception: (same text as input)" in result


def test_view_run_cuts_a_text_only_above_6000_characters(run_storage):
    at_limit = _long(6000, "LAST CHARACTERS")
    beyond = _long(6500, "BEYOND THE LIMIT")
    _single_run(run_storage, "run_limit_single", [("input", at_limit), ("interception", beyond)])
    result = _view("run_limit_single")
    assert f"- input: {at_limit}\n" in result
    assert "BEYOND THE LIMIT" not in result
    assert f"- interception: {beyond[:5999].rstrip()}…" in result


def _canvas_run(storage, run_id, results, order):
    run_dir = storage / "2026-11-24" / "dev" / run_id
    run_dir.mkdir(parents=True)
    (run_dir / "events.jsonl").write_text(
        json.dumps({"type": "complete", "data": {"results": results}}) + "\n", encoding="utf-8")
    (run_dir / "metadata.json").write_text(json.dumps({"safety_level": "kids"}), encoding="utf-8")
    (run_dir / "workflow.json").write_text(
        json.dumps({"nodes": [{"id": nid} for nid in order]}), encoding="utf-8")


def test_view_run_hands_a_canvas_runs_long_texts_over_whole(run_storage):
    interception = _long(2500, "ENDE DER INTERCEPTION")
    translation = _long(2500, "END OF TRANSLATION")
    comparison = _long(2500, "END OF COMPARISON")
    _canvas_run(run_storage, "run_long_canvas", {
        "ic1": {"type": "interception", "output": interception},
        "tr1": {"type": "translation", "output": translation},
        "cmp1": {"type": "comparison_evaluator", "output": comparison},
    }, ["ic1", "tr1", "cmp1"])
    result = _view("run_long_canvas")
    assert f"- ic1 (interception): {interception}\n" in result
    assert f"- tr1 (translation): {translation}\n" in result
    assert result.endswith(f"- cmp1 (comparison_evaluator): {comparison}")


def test_view_run_cuts_a_canvas_text_only_above_6000_characters(run_storage):
    beyond = _long(6500, "BEYOND THE LIMIT")
    _canvas_run(run_storage, "run_limit_canvas", {
        "ic1": {"type": "interception", "output": beyond},
    }, ["ic1"])
    result = _view("run_limit_canvas")
    assert "BEYOND THE LIMIT" not in result
    assert result.endswith(f"- ic1 (interception): {beyond[:5999].rstrip()}…")
