#!/usr/bin/env python3
"""Resona's reasoning effort reaches the provider, and her notes say where
they were written.

Two findings of 2026-11-20 are pinned down here.

1. A Resona turn streams (call_chat_helper_stream), and the streaming path had
   no provider_payload, so no turn could name a reasoning effort; Opus 5.5 on
   OpenRouter reasoned at the default OpenRouter applies to it. The setting
   now asks for xhigh (config.RESONA_REASONING_EFFORT).

2. The memory block called every note one "from earlier sessions". The plan
   Resona had worked out and noted in the first turn of a conversation came
   back two turns later under that header, and asked whether it had planned,
   Resona answered that the plan came from a working note of an earlier session.

Nothing here reaches a provider: the chat helper and stream_chat are stand-ins.

Run:  python3 -m pytest devserver/tests/test_resona_reasoning_effort.py -q
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pytest
from flask import Flask

import config
from my_app.routes import chat_routes


@pytest.fixture
def app_ctx():
    app = Flask(__name__)
    with app.test_request_context("/api/chat", json={}):
        yield


def _answer(content):
    return {"content": content, "thinking": None, "tool_calls": None,
            "model_used": "stand-in/one"}


def _capture(monkeypatch):
    seen = []

    def helper(**kwargs):
        seen.append(kwargs)
        yield ("token", "Gut.")
        yield ("result", _answer("Gut."))

    monkeypatch.setattr(chat_routes, "call_chat_helper_stream", helper)
    return seen


RESONA = {"message": "plant mit uns", "context": {
    "resona_mode": True, "language": "de", "device_id": "test-device"}}


@pytest.mark.usefixtures("chat_checks_pass")
def test_a_resona_turn_names_the_configured_effort(app_ctx, monkeypatch):
    monkeypatch.setattr(config, "RESONA_REASONING_EFFORT", "xhigh", raising=False)
    seen = _capture(monkeypatch)
    list(chat_routes._chat_events(dict(RESONA)))
    assert seen, "the turn made no model call"
    for call in seen:
        assert call.get("provider_payload") == {"openrouter": {"reasoning": {"effort": "xhigh"}}}


@pytest.mark.usefixtures("chat_checks_pass")
def test_an_empty_setting_sends_no_reasoning_field(app_ctx, monkeypatch):
    monkeypatch.setattr(config, "RESONA_REASONING_EFFORT", "", raising=False)
    seen = _capture(monkeypatch)
    list(chat_routes._chat_events(dict(RESONA)))
    assert seen and all(call.get("provider_payload") is None for call in seen)


@pytest.mark.usefixtures("chat_checks_pass")
def test_a_turn_outside_resona_sends_no_reasoning_field(app_ctx, monkeypatch):
    monkeypatch.setattr(config, "RESONA_REASONING_EFFORT", "xhigh", raising=False)
    seen = _capture(monkeypatch)
    list(chat_routes._chat_events({"message": "hallo", "context": {"language": "de"}}))
    assert seen and all(call.get("provider_payload") is None for call in seen)


def test_the_stream_sends_the_fields_only_to_the_provider_they_name(monkeypatch):
    sent = []

    def fake_stream_chat(provider, messages, model, temperature, max_tokens,
                         tools=None, image_b64=None, tool_choice=None, extra_payload=None):
        sent.append((provider, extra_payload))
        yield ("result", {"content": "ok", "thinking": None, "tool_calls": None})

    monkeypatch.setattr(chat_routes, "stream_chat", fake_stream_chat)
    payload = {"openrouter": {"reasoning": {"effort": "xhigh"}}}
    for model in ("openrouter/anthropic/claude-opus-5.5", "mistral/mistral-large-4-0"):
        list(chat_routes._dispatch_single_model_stream(
            model, [{"role": "user", "content": "x"}], None, None, True, None, None,
            provider_payload=payload))
    assert sent == [("openrouter", {"reasoning": {"effort": "xhigh"}}), ("mistral", None)]


def test_the_setting_is_declared_and_stands_on_xhigh():
    # Undeclared, a hand-set value is dropped at load and again at the next
    # save from the settings page, and the field silently stops being sent.
    assert config._SETTINGS_DEFAULTS["RESONA_REASONING_EFFORT"] == "xhigh"


@pytest.mark.usefixtures("chat_checks_pass")
@pytest.mark.parametrize("value", [True, 1, None, ["xhigh"]])
def test_a_value_that_is_not_text_sends_nothing_and_the_turn_answers(app_ctx, monkeypatch, value):
    monkeypatch.setattr(config, "RESONA_REASONING_EFFORT", value, raising=False)
    seen = _capture(monkeypatch)
    events = list(chat_routes._chat_events(dict(RESONA)))
    assert seen and all(call.get("provider_payload") is None for call in seen)
    assert not any(isinstance(e, dict) and e.get("type") == "error" for e in events)


@pytest.mark.usefixtures("chat_checks_pass")
def test_a_level_typed_in_capitals_goes_out_as_the_provider_names_it(app_ctx, monkeypatch):
    monkeypatch.setattr(config, "RESONA_REASONING_EFFORT", " XHigh ", raising=False)
    seen = _capture(monkeypatch)
    list(chat_routes._chat_events(dict(RESONA)))
    assert seen and all(call.get("provider_payload") == {"openrouter": {"reasoning": {"effort": "xhigh"}}}
                        for call in seen)


@pytest.mark.usefixtures("chat_checks_pass")
def test_a_comparison_sends_no_reasoning_field(app_ctx, monkeypatch):
    monkeypatch.setattr(config, "RESONA_REASONING_EFFORT", "xhigh", raising=False)
    seen = _capture(monkeypatch)
    turn = {"message": "plant mit uns", "context": dict(RESONA["context"], llm_model_compare_mode=True)}
    list(chat_routes._chat_events(turn))
    assert seen and all(call.get("provider_payload") is None for call in seen)


def test_the_streaming_helper_hands_the_fields_to_every_candidate(monkeypatch):
    def chain(messages, image_b64, model_override, role, may_leave_server=False):
        yield 0, "openrouter/anthropic/claude-opus-5.5", messages, image_b64, 2
        yield 1, "mistral/zai-glm-5-3", messages, image_b64, 2

    received = []

    def dispatch(model_string, *args, provider_payload=None, **kwargs):
        received.append((model_string, provider_payload))
        if model_string.startswith("openrouter/"):
            raise RuntimeError("503 service unavailable")
        yield ("result", {"content": "ok", "thinking": None, "tool_calls": None})

    monkeypatch.setattr(chat_routes, "_chain_attempts", chain)
    monkeypatch.setattr(chat_routes, "_dispatch_single_model_stream", dispatch)
    monkeypatch.setattr(chat_routes, "_raise_or_fall_over", lambda *a, **k: None)
    payload = {"openrouter": {"reasoning": {"effort": "xhigh"}}}
    list(chat_routes.call_chat_helper_stream([{"role": "user", "content": "x"}],
                                             provider_payload=payload))
    assert received == [("openrouter/anthropic/claude-opus-5.5", payload),
                        ("mistral/zai-glm-5-3", payload)]


# ── where a note was written ─────────────────────────────────────────────────

@pytest.fixture
def memory(tmp_path, monkeypatch):
    from my_app.services import resona_memory
    monkeypatch.setattr(resona_memory, "STORAGE_DIR", tmp_path)
    return resona_memory


def test_a_note_of_this_conversation_stands_in_its_own_section_first(memory):
    memory.remember("dev-mem", "goal", "Wellen aus Papier",
                    journal_id="dev-mem", safety_level="research")
    memory.remember("dev-mem", "goal", "Faden: Nachspielen, dann Sonden",
                    journal_id="dev-mem-g2", safety_level="research")
    digest = chat_routes._build_resona_memory_digest("dev-mem", "research", "dev-mem-g2")
    assert "earlier sessions" not in digest
    this = digest.index("Written earlier in this conversation:")
    earlier = digest.index("From earlier conversations:")
    assert this < digest.index("Faden: Nachspielen, dann Sonden") < earlier
    assert earlier < digest.index("Wellen aus Papier")


def test_a_note_without_a_journal_is_claimed_by_no_conversation(memory):
    memory.remember("dev-mem", "note", "ohne Journal", journal_id=None,
                    safety_level="research")
    memory.remember("dev-mem", "note", "Wellen aus Papier", journal_id="dev-mem",
                    safety_level="research")
    digest = chat_routes._build_resona_memory_digest("dev-mem", "research", "dev-mem")
    unrecorded = digest.index("Conversation not recorded:")
    assert digest.index("Wellen aus Papier") < unrecorded < digest.index("ohne Journal")
    assert "From earlier conversations:" not in digest


def test_without_a_journal_on_the_turn_no_note_is_placed(memory):
    memory.remember("dev-mem", "note", "Wellen aus Papier", journal_id="dev-mem",
                    safety_level="research")
    digest = chat_routes._build_resona_memory_digest("dev-mem", "research")
    assert "Conversation not recorded:" in digest
    assert "this conversation" not in digest
    assert "From earlier conversations:" not in digest


def test_the_budget_drops_earlier_conversations_before_this_one(memory):
    for i in range(16):
        memory.remember("dev-mem", "goal", f"frueheres Ziel {i:02d} " + "x" * 50,
                        journal_id="dev-mem", safety_level="research")
    plan = "Plan dieses Gespraechs: " + "y" * 120
    memory.remember("dev-mem", "canvas_solution", plan, journal_id="dev-mem-g2",
                    safety_level="research")
    digest = chat_routes._build_resona_memory_digest("dev-mem", "research", "dev-mem-g2")
    assert plan in digest
    assert len(digest) <= chat_routes.RESONA_DIGEST_MAX_CHARS + 40
