#!/usr/bin/env python3
"""A role's reasoning level after its model id reaches the provider as the
field that provider takes, and never as part of the model name (#131); the
shipped matrix names, per column, models of that column's own service (#144).

#131: the level is written after the model, separated by one space
('mistral/zai-glm-5-3 low'). It belongs to the role, not to the model: every
lookup (provider, capability, register) reads the id in front of it, and a
cloud call sends it as a request field. No hard token limit is added with it.

#144: a reset to the recommendations has to land on models the provider
carries on the configured endpoint, and a change of column must not leave a
knowledge model of another provider standing.

Nothing here reaches a provider: the shared reader and the chat helper are
stand-ins.

Run:  venv/bin/pytest devserver/tests/test_role_reasoning_effort.py -q
"""
import asyncio
import copy
import json
import sys
from pathlib import Path

DEVSERVER = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(DEVSERVER))

import pytest

from my_app.routes import chat_routes
from my_app.routes import settings_routes
from my_app.services import knowledge_processing as kp
from my_app.services.llm_providers import (
    REASONING_EFFORT_LEVELS,
    reasoning_payload,
    split_effort,
    split_provider,
    split_provider_and_effort,
)
from my_app.services.model_capabilities import canonical
from schemas.engine import prompt_interception_engine as engine_module
from schemas.engine.model_selector import ModelSelector

DEFAULTS = DEVSERVER / "hardware_matrix.defaults.json"


def _answer(content="an answer"):
    return {"content": content, "thinking": None, "tool_calls": None,
            "finish_reason": "stop"}


# ---------------------------------------------------------------------------
# 1. Reading the field
# ---------------------------------------------------------------------------

class TestSplitEffort:
    @pytest.mark.parametrize("spec,base,effort", [
        ("mistral/zai-glm-5-3 low", "mistral/zai-glm-5-3", "low"),
        ("mistral/mistral-large-4-0 high", "mistral/mistral-large-4-0", "high"),
        ("openrouter/z-ai/glm-5.3 max", "openrouter/z-ai/glm-5.3", "max"),
        ("mistral/mistral-medium-3-5 none", "mistral/mistral-medium-3-5", "none"),
        ("zai-glm-5-3 xhigh", "zai-glm-5-3", "xhigh"),
    ])
    def test_a_known_level_after_one_space_comes_off(self, spec, base, effort):
        assert split_effort(spec) == (base, effort)

    @pytest.mark.parametrize("spec", [
        "mistral/zai-glm-5-3",          # no level
        "mistral/zai-glm-5-3 fast",     # not a level
        "mistral/zai-glm-5-3 LOW",      # a level is spelled lower-case
        "two words low",                # the id in front holds a space
        "low",                          # a level alone is no id
        "",
    ])
    def test_anything_else_is_the_field_as_it_came(self, spec):
        assert split_effort(spec) == (spec, None)

    def test_the_provider_reads_the_id_in_front_of_the_level(self):
        assert split_provider_and_effort("mistral/zai-glm-5-3 low") == ("mistral", "zai-glm-5-3", "low")
        assert split_provider("mistral/zai-glm-5-3 low") == ("mistral", "zai-glm-5-3")
        assert split_provider_and_effort("local/qwen3.5:9b low") == (None, "local/qwen3.5:9b", "low")

    def test_the_model_selector_hands_out_the_name_without_the_level(self):
        sel = ModelSelector()
        assert sel.extract_model_name("mistral/zai-glm-5-3 low") == "zai-glm-5-3"
        assert sel.extract_model_name("local/qwen3.5:9b high") == "qwen3.5:9b"

    def test_the_capability_key_carries_no_level(self):
        assert canonical("mistral/zai-glm-5-3 low") == canonical("mistral/zai-glm-5-3")
        assert canonical("local/qwen3.5:9b low") == "qwen3.5:9b"


# ---------------------------------------------------------------------------
# 2. The field each provider takes
# ---------------------------------------------------------------------------

class TestReasoningPayload:
    @pytest.mark.parametrize("provider", ["mistral", "ionos", "openai", "mammouth"])
    def test_a_chat_completions_provider_takes_reasoning_effort(self, provider):
        assert reasoning_payload(provider, "low") == {"reasoning_effort": "low"}

    def test_openrouter_takes_its_unified_reasoning_field(self):
        assert reasoning_payload("openrouter", "high") == {"reasoning": {"effort": "high"}}

    @pytest.mark.parametrize("provider", ["anthropic", "bedrock", None, "local", "no-such-service"])
    def test_a_provider_without_that_field_is_sent_none(self, provider):
        assert reasoning_payload(provider, "low") is None

    @pytest.mark.parametrize("effort", [None, "", "fast", "LOW"])
    def test_no_level_or_an_unknown_token_sends_nothing(self, effort):
        assert reasoning_payload("mistral", effort) is None

    def test_the_field_is_the_level_and_nothing_else(self):
        for level in REASONING_EFFORT_LEVELS:
            for provider in ("mistral", "openrouter"):
                fields = reasoning_payload(provider, level)
                assert "max_tokens" not in fields
                assert json.dumps(fields).count(level) == 1


# ---------------------------------------------------------------------------
# 3. The matrix as it is written
# ---------------------------------------------------------------------------

def _load_defaults():
    return json.loads(DEFAULTS.read_text(encoding="utf-8"))


class TestTheMatrixKeepsTheLevel:
    def test_a_cell_typed_with_a_level_gets_its_service_in_front(self):
        m = {"llm_presets": {"mistral": {"models": {"STAGE1_TEXT_MODEL": "mistral-large-4-0 low"}}}}
        settings_routes._prefix_cells(m)
        assert m["llm_presets"]["mistral"]["models"]["STAGE1_TEXT_MODEL"] == "mistral/mistral-large-4-0 low"

    def test_the_shipped_matrix_is_written_back_as_it_ships(self):
        shipped = _load_defaults()
        written = copy.deepcopy(shipped)
        settings_routes._prefix_cells(written)
        assert written == shipped

    def test_the_mistral_and_openrouter_columns_use_fast_non_reasoning_stage1_and_low_stage3(self):
        mistral_models = _load_defaults()["llm_presets"]["mistral"]["models"]
        assert mistral_models["STAGE1_TEXT_MODEL"] == "mistral/deepseek-v4-1-flash-1017 none"
        assert mistral_models["STAGE3_MODEL"] == "mistral/mistral-large-4-0 low"
        openrouter_models = _load_defaults()["llm_presets"]["openrouter"]["models"]
        assert openrouter_models["STAGE1_TEXT_MODEL"] == "openrouter/deepseek/deepseek-v4.1-flash-1017 none"
        assert openrouter_models["STAGE3_MODEL"] == "openrouter/mistralai/mistral-large-4-0 low"

    def test_the_mistral_preset_names_large_4_at_a_low_level_as_its_vision_delegate(self):
        preset = _load_defaults()["llm_presets"]["mistral"]
        assert preset["VISION_DELEGATE_MODEL"] == "mistral/mistral-large-4-0 low"

    def test_every_level_in_the_shipped_matrix_reaches_its_provider(self):
        """A level in front of a provider that takes no such field would be
        dropped without a word; the shipped file carries none of those."""
        for preset in _load_defaults()["llm_presets"].values():
            for value in (preset.get("models") or {}).values():
                provider, _path, effort = split_provider_and_effort(value)
                if effort:
                    assert reasoning_payload(provider, effort), value


# ---------------------------------------------------------------------------
# 4. The level reaches the provider: pipeline engine, chat helper, library
# ---------------------------------------------------------------------------

@pytest.fixture()
def offline_model_lists(monkeypatch):
    monkeypatch.setattr(engine_module.model_selector, "get_local_models", lambda: [])
    monkeypatch.setattr(engine_module.model_selector, "get_openrouter_models", lambda: [])


@pytest.fixture()
def engine_transport(monkeypatch):
    calls = []

    def fake(provider, messages, model, **kw):
        calls.append({"provider": provider, "model": model, **kw})
        return _answer()

    monkeypatch.setattr(engine_module, "call_chat", fake)
    return calls


def _run(model, parameters=None):
    engine = engine_module.PromptInterceptionEngine()
    return asyncio.run(engine.process_request(engine_module.PromptInterceptionRequest(
        input_prompt="", prebuilt_prompt="a prompt", model=model, parameters=parameters)))


class TestThePipelineEngine:
    def test_a_mistral_role_sends_its_level_and_asks_for_the_bare_model(
            self, offline_model_lists, engine_transport):
        response = _run("mistral/zai-glm-5-3 low")
        assert response.success
        call = engine_transport[0]
        assert call["provider"] == "mistral"
        assert call["model"] == "zai-glm-5-3"
        assert call["extra_payload"] == {"reasoning_effort": "low"}
        assert call.get("max_tokens") is None

    def test_openrouter_is_sent_its_own_field(self, offline_model_lists, engine_transport):
        _run("openrouter/z-ai/glm-5.3 high")
        assert engine_transport[0]["model"] == "z-ai/glm-5.3"
        assert engine_transport[0]["extra_payload"] == {"reasoning": {"effort": "high"}}

    def test_a_role_without_a_level_sends_no_field(self, offline_model_lists, engine_transport):
        _run("mistral/zai-glm-5-3")
        assert engine_transport[0]["extra_payload"] is None

    def test_a_config_that_switched_thinking_off_keeps_its_field(
            self, offline_model_lists, engine_transport):
        """IONOS declares what 'thinking off' means for it; a config that asks
        for that is sent it, whatever level the role carries."""
        _run("ionos/openai/gpt-oss-120b high", parameters={"enable_thinking": False})
        assert engine_transport[0]["model"] == "openai/gpt-oss-120b"
        assert engine_transport[0]["extra_payload"] == {"reasoning_effort": "low"}

    def test_call_cloud_forwards_the_level_it_is_handed(self, engine_transport):
        engine = engine_module.PromptInterceptionEngine()
        asyncio.run(engine._call_cloud("mammouth", "a prompt", "glm-5.3", False, effort="medium"))
        assert engine_transport[0]["extra_payload"] == {"reasoning_effort": "medium"}
        asyncio.run(engine._call_cloud("anthropic", "a prompt", "claude-sonnet-5", False, effort="medium"))
        assert engine_transport[1]["extra_payload"] is None


@pytest.fixture()
def chat_transport(monkeypatch):
    calls = []

    def fake(provider, messages, model, **kw):
        calls.append({"provider": provider, "model": model, **kw})
        return _answer()

    monkeypatch.setattr(chat_routes, "call_chat", fake)
    return calls


class TestTheChatHelper:
    def test_the_blocking_dispatcher_sends_the_candidates_level(self, chat_transport):
        chat_routes._dispatch_single_model(
            "mistral/zai-glm-5-3 low", [{"role": "user", "content": "hallo"}],
            0.7, None, True, None, None)
        call = chat_transport[0]
        assert call["provider"] == "mistral"
        assert call["model"] == "zai-glm-5-3"
        assert call["extra_payload"] == {"reasoning_effort": "low"}
        assert call["max_tokens"] is None

    def test_the_candidates_level_lies_over_the_callers_fields(self, chat_transport):
        """Resona's configured effort reaches OpenRouter as the caller's field;
        a level written after the role's own model wins over it."""
        caller = {"openrouter": {"reasoning": {"effort": "xhigh"}, "session_id": "s"}}
        chat_routes._dispatch_single_model(
            "openrouter/google/gemini-4-neon low", [{"role": "user", "content": "hallo"}],
            0.7, None, True, None, None, provider_payload=caller)
        assert chat_transport[0]["model"] == "google/gemini-4-neon"
        assert chat_transport[0]["extra_payload"] == {"reasoning": {"effort": "low"}, "session_id": "s"}
        # The caller's own mapping is not changed underneath it.
        assert caller == {"openrouter": {"reasoning": {"effort": "xhigh"}, "session_id": "s"}}

    def test_a_candidate_without_a_level_is_sent_the_callers_fields(self, chat_transport):
        caller = {"openrouter": {"reasoning": {"effort": "xhigh"}}}
        chat_routes._dispatch_single_model(
            "openrouter/google/gemini-4-neon", [{"role": "user", "content": "hallo"}],
            0.7, None, True, None, None, provider_payload=caller)
        assert chat_transport[0]["extra_payload"] == {"reasoning": {"effort": "xhigh"}}

    def test_the_streaming_dispatcher_sends_the_candidates_level(self, monkeypatch):
        seen = []

        def fake_stream(provider, messages, model, temperature, max_tokens, **kw):
            seen.append({"provider": provider, "model": model, "max_tokens": max_tokens, **kw})
            yield ("result", _answer())

        monkeypatch.setattr(chat_routes, "stream_chat", fake_stream)
        list(chat_routes._dispatch_single_model_stream(
            "mistral/mistral-large-4-0 high", [{"role": "user", "content": "x"}], 0.7,
            None, True, None, None))
        assert seen[0]["model"] == "mistral-large-4-0"
        assert seen[0]["extra_payload"] == {"reasoning_effort": "high"}
        assert seen[0]["max_tokens"] is None

    def test_a_local_model_is_asked_for_without_the_level(self, monkeypatch):
        seen = []

        def fake_local(messages, model, temperature, max_tokens, **kw):
            seen.append(model)
            return _answer()

        monkeypatch.setattr(chat_routes, "_call_local_llm_chat", fake_local)
        chat_routes._dispatch_single_model(
            "local/qwen3.5:9b low", [{"role": "user", "content": "x"}],
            0.7, None, True, None, None)
        assert seen == ["qwen3.5:9b"]


class TestTheKnowledgeLibrary:
    def test_a_pinned_mistral_model_with_a_level_is_sent_that_level(self, chat_transport):
        """zai-glm-5-3 is not in MISTRAL_REASONING_EFFORTS, so the library's
        own mapping names no Mistral field; the level after the pinned id
        reaches Mistral through the candidate's own fields all the same."""
        llm = kp.default_llm_fn(model="mistral/zai-glm-5-3 low")
        assert llm("system", "user") == "an answer"
        call = chat_transport[0]
        assert call["provider"] == "mistral"
        assert call["model"] == "zai-glm-5-3"
        assert call["extra_payload"] == {"reasoning_effort": "low"}
        assert call["max_tokens"] is None

    def test_the_pinned_level_wins_over_the_argument(self, monkeypatch):
        seen = []

        def helper(**kwargs):
            seen.append(kwargs)
            return {"content": "ok", "thinking": None, "tool_calls": None,
                    "model_used": kwargs.get("model_override")}

        monkeypatch.setattr(chat_routes, "call_chat_helper", helper)
        llm = kp.default_llm_fn(model="openrouter/google/gemini-4-neon low", reasoning_effort="high")
        llm("system", "user")
        assert seen[0]["provider_payload"]["openrouter"] == {"reasoning": {"effort": "low"}}
        assert seen[0]["model_override"] == "openrouter/google/gemini-4-neon low"

    def test_a_large_4_level_is_still_checked_against_what_the_model_takes(self):
        with pytest.raises(ValueError):
            kp.default_llm_fn(model="mistral/mistral-large-4-0 max")


# ---------------------------------------------------------------------------
# 5. #144: each column names models of its own service
# ---------------------------------------------------------------------------

class TestEveryColumnStaysWithItsService:
    def test_the_openrouter_column_is_recorded_compliant_and_carries_no_alias(self):
        col = _load_defaults()["llm_presets"]["openrouter"]
        assert col["DSGVO_CONFORMITY"] is True
        for role, value in col["models"].items():
            assert "~" not in value, (role, value)
            assert "qwen3-coder-plus" not in value, (role, value)
            assert value.startswith("openrouter/"), (role, value)

    def test_no_cell_anywhere_is_an_alias(self):
        d = _load_defaults()
        columns = [("llm_presets", name, preset) for name, preset in d["llm_presets"].items()]
        columns.append(("local_preset", "local", d["local_preset"]))
        for section, name, preset in columns:
            for role, value in (preset.get("models") or {}).items():
                assert "~" not in value, (section, name, role, value)

    def test_every_cloud_column_with_models_names_its_own_knowledge_model(self):
        for name, preset in _load_defaults()["llm_presets"].items():
            models = preset.get("models") or {}
            if not models:
                continue   # AWS Bedrock names no model; the page empties the roles
            value = models.get("KNOWLEDGE_PROCESSING_MODEL")
            assert value, f"{name} names no knowledge model"
            assert split_provider(split_effort(value)[0])[0] == name, (name, value)

    def test_the_local_column_names_a_local_knowledge_model(self):
        preset = _load_defaults()["local_preset"]
        value = (preset.get("models") or {}).get("KNOWLEDGE_PROCESSING_MODEL")
        assert value and value.startswith("local/"), value
