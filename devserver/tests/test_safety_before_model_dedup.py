"""The check before the model asks once per text and level.

safety_gate.check_before_model remembers a pass under a key made of the text,
its distinct original, and, where there is none, the wording the check's own
translation is made under. A second check of the same text at the same level or
a looser one asks nothing; a stricter level asks again. A block and a fault are
never remembered.

safety_gate.check_english_before_model checks an English prompt the server
wrote without translating it, and remembers the pass so that the image runs
that carry it find it released. The variants route of Mean Images releases its
English sentence and every variant this way, so that the image loop asks no
model for them.

The translation for the check and the judgement are stubbed with counters;
nothing here asks a model.

Run: venv/bin/python -m pytest devserver/tests/test_safety_before_model_dedup.py -q
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pytest
from flask import Flask

import my_app.routes.chat_routes as chat_routes
import my_app.routes.mean_images_routes as routes
import my_app.routes.schema_pipeline_routes as schema_routes
from my_app.services import safety_gate as gate
from schemas.engine import stage_orchestrator

REFUSE = "refuse-this"
REFUSE_BEFORE_MODEL = "refuse-before-model"
FAULT = "fault-this"


# ── Stand-ins ───────────────────────────────────────────────────────────────

class Counted:
    """The translation for the check and the judgement, counted.

    A version that carries REFUSE is refused wherever it is judged, one that
    carries REFUSE_BEFORE_MODEL only at the check before the model, and one
    that carries FAULT gets no answer."""

    def __init__(self):
        self.translations = []
        self.judged = []

    def translate(self, text, instruction=None):
        self.translations.append((text, instruction))
        return f"EN: {text}"

    def judge(self, versions, *, level, medium, checkpoint, field):
        self.judged.append((tuple(versions), level, medium, checkpoint, field))
        joined = " ".join(versions)
        if FAULT in joined:
            return gate._unavailable(checkpoint, level, field, "no answer")
        if REFUSE in joined or (REFUSE_BEFORE_MODEL in joined
                                and checkpoint == gate.CHECKPOINT_BEFORE_MODEL):
            return gate._blocked(checkpoint, level, field, gate.REASON_CONTENT, "refused")
        return gate._passed(checkpoint, level, field)

    def reset(self):
        self.translations.clear()
        self.judged.clear()


@pytest.fixture(autouse=True)
def fresh_memory():
    gate._RELEASED.clear()
    with gate._TRANSLATIONS_LOCK:
        gate._TRANSLATIONS.clear()
    yield
    gate._RELEASED.clear()


@pytest.fixture
def counted(monkeypatch):
    stub = Counted()
    monkeypatch.setattr(gate, "_translate_for_check", stub.translate)
    monkeypatch.setattr(gate, "_judge", stub.judge)
    return stub


@pytest.fixture
def no_name_recognition(monkeypatch):
    """The name recogniser of the intake; any call to it is recorded."""
    calls = []

    def fake(text):
        calls.append(text)
        return False, [], True

    monkeypatch.setattr(stage_orchestrator, "fast_dsgvo_check", fake)
    return calls


# ── a) the same prompt is asked about once ──────────────────────────────────

class TestRepeatedCheck:
    def test_same_prompt_same_level_asks_once(self, counted):
        for _ in range(3):
            assert gate.check_before_model({"prompt": "ein Haus"}, level="youth").passed
        assert len(counted.translations) == 1
        assert len(counted.judged) == 1

    def test_a_looser_level_is_answered_by_a_stricter_pass(self, counted):
        assert gate.check_before_model({"prompt": "ein Haus"}, level="kids").passed
        assert gate.check_before_model({"prompt": "ein Haus"}, level="youth").passed
        assert gate.check_before_model({"prompt": "ein Haus"}, level="adult").passed
        assert len(counted.translations) == 1
        assert len(counted.judged) == 1

    def test_surrounding_whitespace_is_the_same_prompt(self, counted):
        assert gate.check_before_model({"prompt": "ein Haus"}, level="youth").passed
        assert gate.check_before_model({"prompt": "  ein Haus \n"}, level="youth").passed
        assert len(counted.judged) == 1

    def test_a_translation_beside_its_original_is_asked_once_and_not_translated(self, counted):
        for _ in range(2):
            assert gate.check_before_model({"prompt": "a house"}, level="youth",
                                           originals={"prompt": "ein Haus"}).passed
        assert counted.translations == []
        assert len(counted.judged) == 1
        assert counted.judged[0][0] == ("ein Haus", "a house")

    def test_each_field_is_remembered_on_its_own(self, counted):
        texts = {"prompt": "ein Haus", "negative_prompt": "Nebel"}
        assert gate.check_before_model(texts, level="youth").passed
        assert gate.check_before_model(texts, level="youth").passed
        assert len(counted.judged) == 2
        assert gate.check_before_model({"prompt": "Nebel"}, level="youth").passed
        assert len(counted.judged) == 2

    def test_research_asks_nothing_and_remembers_nothing(self, counted):
        assert gate.check_before_model({"prompt": "ein Haus"}, level="research").passed
        assert counted.judged == [] and counted.translations == []
        assert gate.check_before_model({"prompt": "ein Haus"}, level="adult").passed
        assert len(counted.judged) == 1


# ── b) a stricter level asks again ──────────────────────────────────────────

class TestEscalation:
    def test_kids_after_adult_is_judged_again(self, counted):
        assert gate.check_before_model({"prompt": "ein Haus"}, level="adult").passed
        assert gate.check_before_model({"prompt": "ein Haus"}, level="kids").passed
        assert [j[1] for j in counted.judged] == ["adult", "kids"]

    def test_youth_after_adult_is_judged_again_and_then_answers_for_adult(self, counted):
        assert gate.check_before_model({"prompt": "ein Haus"}, level="adult").passed
        assert gate.check_before_model({"prompt": "ein Haus"}, level="youth").passed
        assert gate.check_before_model({"prompt": "ein Haus"}, level="adult").passed
        assert gate.check_before_model({"prompt": "ein Haus"}, level="youth").passed
        assert [j[1] for j in counted.judged] == ["adult", "youth"]

    def test_an_english_pass_at_adult_does_not_answer_for_kids(self, counted):
        assert gate.check_english_before_model("a house", level="adult").passed
        assert gate.check_before_model({"prompt": "a house"}, level="kids").passed
        assert [j[1] for j in counted.judged] == ["adult", "kids"]


# ── c) a block and a fault are not remembered ───────────────────────────────

class TestNothingButPassesIsRemembered:
    def test_a_block_is_judged_again(self, counted):
        for _ in range(2):
            verdict = gate.check_before_model({"prompt": f"ein {REFUSE}"}, level="youth")
            assert not verdict.passed
            assert verdict.reason_key == gate.REASON_CONTENT
        assert len(counted.judged) == 2
        assert gate._RELEASED._items == {}

    def test_a_fault_is_judged_again(self, counted):
        for _ in range(2):
            verdict = gate.check_before_model({"prompt": f"ein {FAULT}"}, level="youth")
            assert not verdict.passed
            assert verdict.reason_key == gate.REASON_UNAVAILABLE
        assert len(counted.judged) == 2
        assert gate._RELEASED._items == {}

    def test_a_failed_translation_is_not_remembered(self, counted, monkeypatch):
        monkeypatch.setattr(gate, "_translate_for_check", lambda text, instruction=None: None)
        for _ in range(2):
            verdict = gate.check_before_model({"prompt": "ein Haus"}, level="youth")
            assert verdict.reason_key == gate.REASON_UNAVAILABLE
        assert counted.judged == []
        assert gate._RELEASED._items == {}

    def test_a_block_of_a_later_field_keeps_the_earlier_pass_only(self, counted):
        texts = {"prompt": "ein Haus", "negative_prompt": f"ein {REFUSE}"}
        assert not gate.check_before_model(texts, level="youth").passed
        assert not gate.check_before_model(texts, level="youth").passed
        assert [j[4] for j in counted.judged] == ["prompt", "negative_prompt", "negative_prompt"]

    def test_check_english_before_model_does_not_remember_a_block_or_fault(self, counted):
        for text in (f"a {REFUSE}", f"a {FAULT}"):
            assert not gate.check_english_before_model(text, level="youth").passed
            assert not gate.check_english_before_model(text, level="youth").passed
        assert len(counted.judged) == 4
        assert gate._RELEASED._items == {}


# ── d) the key carries the instruction and the original ─────────────────────

class TestKey:
    def test_a_different_instruction_is_a_different_key(self, counted):
        assert gate.check_before_model({"prompt": "ein Haus"}, level="youth",
                                       translation_instruction="plain").passed
        assert gate.check_before_model({"prompt": "ein Haus"}, level="youth",
                                       translation_instruction="poetic").passed
        assert gate.check_before_model({"prompt": "ein Haus"}, level="youth").passed
        assert len(counted.judged) == 3
        assert gate.check_before_model({"prompt": "ein Haus"}, level="youth",
                                       translation_instruction=" plain ").passed
        assert len(counted.judged) == 3

    def test_a_different_original_is_a_different_key(self, counted):
        assert gate.check_before_model({"prompt": "a house"}, level="youth",
                                       originals={"prompt": "ein Haus"}).passed
        assert gate.check_before_model({"prompt": "a house"}, level="youth",
                                       originals={"prompt": "une maison"}).passed
        assert len(counted.judged) == 2

    def test_a_translation_beside_its_original_does_not_release_it_alone(self, counted):
        assert gate.check_before_model({"prompt": "a house"}, level="youth",
                                       originals={"prompt": "ein Haus"}).passed
        assert gate.check_before_model({"prompt": "a house"}, level="youth").passed
        assert len(counted.judged) == 2

    def test_the_instruction_does_not_enter_the_key_beside_an_original(self):
        one = gate._before_model_key("a house", "ein Haus", "plain")
        two = gate._before_model_key("a house", "ein Haus", "poetic")
        assert one == two

    def test_an_original_equal_to_the_text_is_no_original(self):
        assert (gate._before_model_key("a house", " a house ", None)
                == gate._before_model_key("a house", None, None)
                == gate._before_model_key("a house", "", None))

    def test_the_key_names_its_kind(self):
        assert gate._before_model_key("a house", None, None)[0] == "before_model"


# ── check_english_before_model ──────────────────────────────────────────────

class TestEnglishBeforeModel:
    def test_research_and_empty_text_pass_without_asking(self, counted):
        assert gate.check_english_before_model("a house", level="research").passed
        assert gate.check_english_before_model("   ", level="kids").passed
        assert counted.judged == [] and counted.translations == []

    def test_it_translates_nothing_and_judges_the_text_as_it_stands(self, counted):
        verdict = gate.check_english_before_model("  a house ", level="youth", field="variants")
        assert verdict.passed
        assert verdict.checkpoint == gate.CHECKPOINT_BEFORE_MODEL
        assert counted.translations == []
        assert counted.judged == [(("a house",), "youth", "prompt",
                                   gate.CHECKPOINT_BEFORE_MODEL, "variants")]

    def test_beside_an_original_both_versions_are_judged(self, counted):
        assert gate.check_english_before_model("a house", level="youth",
                                               original="ein Haus").passed
        assert counted.judged[0][0] == ("ein Haus", "a house")

    def test_a_pass_releases_the_text_alone_and_beside_its_original(self, counted):
        assert gate.check_english_before_model("a house", level="youth",
                                               original="ein Haus").passed
        counted.reset()
        assert gate.check_before_model({"prompt": "a house"}, level="youth").passed
        assert gate.check_before_model({"prompt": "a house"}, level="youth",
                                       originals={"prompt": "ein Haus"}).passed
        assert gate.check_english_before_model("a house", level="youth",
                                               original="ein Haus").passed
        assert gate.check_english_before_model("a house", level="youth").passed
        assert counted.judged == [] and counted.translations == []

    def test_the_english_release_holds_under_any_instruction(self, counted):
        assert gate.check_english_before_model("a house", level="youth").passed
        counted.reset()
        assert gate.check_before_model({"prompt": "a house"}, level="youth",
                                       translation_instruction="plain").passed
        assert counted.judged == [] and counted.translations == []

    def test_it_does_not_release_the_text_as_a_result(self, counted):
        assert gate.check_english_before_model("a house", level="youth").passed
        assert not gate._RELEASED.knows(gate._text_key("result", "a house"), "youth")


# ── e) Mean Images releases its sentence and its variants ───────────────────

PROMPT = "eine Strasse im Regen"
VARIANTS = ["a rainy street at night", "a wet road in the rain", "rain falling on a lane"]


@pytest.fixture
def mean_images(monkeypatch, counted):
    """The translation and the chat call of the variants route, stubbed."""
    state = {"variants": VARIANTS}

    def translate(text, lang="en"):
        return "a street in the rain"

    def chat(messages, **kwargs):
        import json
        return {"content": json.dumps(state["variants"])}

    monkeypatch.setattr(schema_routes, "translate_one", translate)
    monkeypatch.setattr(chat_routes, "call_chat_helper", chat)
    return state


@pytest.fixture
def client():
    app = Flask(__name__)
    app.register_blueprint(routes.mean_images_bp)
    return app.test_client()


def _image_loop(texts, translation, level):
    """What the image runs of a set check: the intake of the prompt they carry,
    and the check before the model, the sentence also beside the prompt it
    translates."""
    for text in texts:
        assert gate.check_intake_texts({"prompt": text}, level=level).passed
        assert gate.check_before_model({"prompt": text}, level=level).passed
    assert gate.check_before_model({"prompt": translation}, level=level,
                                   originals={"prompt": PROMPT}).passed


class TestMeanImagesPreRelease:
    @pytest.mark.parametrize("level", ["kids", "youth", "adult"])
    def test_the_image_loop_asks_nothing(self, counted, mean_images, no_name_recognition,
                                         level):
        payload, status = routes._run_variants({"prompt": PROMPT, "n": 4}, level)
        assert status == 200, payload
        assert payload["variants"][1:] == VARIANTS
        translation = payload["translation_en"]

        counted.reset()
        no_name_recognition.clear()
        _image_loop(payload["variants"], translation, level)
        assert counted.translations == []
        assert counted.judged == []
        assert no_name_recognition == []

    def test_a_translation_handed_back_is_released_as_well(self, counted, mean_images,
                                                           no_name_recognition):
        given = "a street in the rain, handed back"
        payload, status = routes._run_variants(
            {"prompt": PROMPT, "n": 4, "translation_en": given}, "youth")
        assert status == 200, payload
        assert payload["translation_en"] == given

        counted.reset()
        no_name_recognition.clear()
        _image_loop(payload["variants"], given, "youth")
        assert counted.translations == []
        assert counted.judged == []
        assert no_name_recognition == []

    def test_a_looser_image_loop_asks_nothing_either(self, counted, mean_images,
                                                     no_name_recognition):
        payload, status = routes._run_variants({"prompt": PROMPT, "n": 4}, "kids")
        assert status == 200, payload
        counted.reset()
        _image_loop(payload["variants"], payload["translation_en"], "adult")
        assert counted.judged == [] and counted.translations == []

    def test_a_stricter_image_loop_asks_again(self, counted, mean_images, no_name_recognition):
        payload, status = routes._run_variants({"prompt": PROMPT, "n": 4}, "adult")
        assert status == 200, payload
        counted.reset()
        assert gate.check_before_model({"prompt": VARIANTS[0]}, level="kids").passed
        assert len(counted.judged) == 1

    def test_a_variant_refused_before_the_model_refuses_the_set(self, counted, mean_images,
                                                                no_name_recognition):
        mean_images["variants"] = [VARIANTS[0], f"a {REFUSE_BEFORE_MODEL} street"]
        payload, status = routes._run_variants({"prompt": PROMPT, "n": 3}, "youth")
        assert status == 403
        assert payload["error"] == "safety_blocked"
        assert payload["safety_block"]["checkpoint"] == gate.CHECKPOINT_BEFORE_MODEL
        assert payload["safety_block"]["field"] == "variants"
        assert "variants" not in payload
        refused = f"a {REFUSE_BEFORE_MODEL} street"
        assert not gate._RELEASED.knows(gate._text_key("before_model_en", refused), "youth")

    def test_a_refused_set_answers_403_through_the_route(self, client, counted, mean_images,
                                                         no_name_recognition, monkeypatch):
        import my_app.services.safety_level_resolver as resolver
        monkeypatch.setattr(resolver, "resolve_safety_level", lambda: "youth")
        mean_images["variants"] = [f"a {REFUSE_BEFORE_MODEL} street", VARIANTS[1]]
        res = client.post("/api/latent-lab/mean-images/variants",
                          json={"prompt": PROMPT, "n": 3})
        assert res.status_code == 403
        assert res.get_json()["error"] == "safety_blocked"

    def test_a_refused_translation_stops_before_the_variants(self, counted, mean_images,
                                                             no_name_recognition, monkeypatch):
        monkeypatch.setattr(schema_routes, "translate_one",
                            lambda text, lang="en": f"a {REFUSE_BEFORE_MODEL} street")
        payload, status = routes._run_variants({"prompt": PROMPT, "n": 4}, "youth")
        assert status == 403
        assert payload["safety_block"]["field"] == "translation_en"
        assert [j[4] for j in counted.judged] == ["translation_en", "translation_en"]
