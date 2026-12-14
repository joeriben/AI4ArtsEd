"""Backend unit tests for UCD-760 / UCD-730 Rev. 2 Pflichtblock (S3, S4)."""

import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

DEVSERVER_DIR = Path(__file__).resolve().parents[1]
if str(DEVSERVER_DIR) not in sys.path:
    sys.path.insert(0, str(DEVSERVER_DIR))

from my_app.services.t5_expansion import (
    T5_EXPANSION_INSTRUCTION,
    T5_EXPANSION_INSTRUCTION_EN,
    build_t5_prompt,
    expand_t5,
    needs_english_t5_fallback,
)


def test_t5_fallback_native_languages_stay_native():
    assert not needs_english_t5_fallback("Ein Haus steht in einer Landschaft.", language="de")
    assert not needs_english_t5_fallback("A house stands in a landscape.", language="en")
    assert not needs_english_t5_fallback("Devant une gare, deux bus.", language="fr")
    assert not needs_english_t5_fallback("Delante de una estacion de tren.", language="es")


def test_t5_fallback_triggers_for_non_latin_and_turkish():
    assert needs_english_t5_fallback("Будинок стоїть серед поля.")
    assert needs_english_t5_fallback("منزل في الريف")
    assert needs_english_t5_fallback("בית בנוף כפרי")
    assert needs_english_t5_fallback("기차역 앞에서")
    assert needs_english_t5_fallback("火車站前的公車")
    assert needs_english_t5_fallback("Пред железопътна гара")
    assert needs_english_t5_fallback("Bir tren garının önünde")
    assert needs_english_t5_fallback("plain ascii prompt", language="tr")
    assert needs_english_t5_fallback("plain ascii prompt", language="zh-hant")


def test_build_t5_prompt_avoids_prepending_unk_script():
    assert build_t5_prompt("Ein Haus", "im Morgenlicht.", language="de") == "Ein Haus im Morgenlicht."
    assert (
        build_t5_prompt("Будинок на пагорбі", "A house on a hill bathed in morning light.", language="uk")
        == "A house on a hill bathed in morning light."
    )


def test_expand_t5_selects_english_instruction_for_non_latin():
    captured = {}

    class FakeResp:
        success = True
        output_str = "A house on a hill surrounded by warm dusk light."
        error = None

    class FakeEngine:
        async def process_request(self, req):
            captured["style_prompt"] = req.style_prompt
            return FakeResp()

    with patch("schemas.engine.prompt_interception_engine.PromptInterceptionEngine", return_value=FakeEngine()):
        out_uk = expand_t5("Будинок на пагорбі")
        assert out_uk == FakeResp.output_str
        assert captured["style_prompt"] == T5_EXPANSION_INSTRUCTION_EN

        out_de = expand_t5("Ein Haus am See", language="de")
        assert out_de == FakeResp.output_str
        assert captured["style_prompt"] == T5_EXPANSION_INSTRUCTION


def test_imagebind_guided_post_defaults_to_12_seconds():
    from my_app.routes import cross_aesthetic_routes as car

    seen_inputs = {}

    def fake_run_node(node_name, inputs, alias):
        seen_inputs.update(inputs)
        return (
            {
                "cosine_similarity": 0.25,
                "cosine_similarity_last_guided_step": 0.24,
                "guidance_steps_skipped": 0,
                "generation_time_ms": 1200,
                "seed": 123456789,
            },
            [],
        )

    fake_verdict = MagicMock(passed=True)
    with patch("my_app.services.media_stations.read", return_value=[]), \
         patch.object(car, "_synth_model", return_value=("sa3", "sa3_folder")), \
         patch.object(car, "_first_installed", return_value=("ib", "ib_folder")), \
         patch.object(car, "check_intake_texts", return_value=fake_verdict), \
         patch.object(car, "check_before_model", return_value=fake_verdict), \
         patch.object(car, "_run_node", side_effect=fake_run_node), \
         patch.object(car, "_sound_base64", return_value="AAAA"), \
         patch.object(car, "_watermarked", side_effect=lambda x: x):
        payload, status = car._guided_post({"image_base64": "ZmFrZQ==", "prompt": "ventilation hum"}, "adult")
        assert status == 200
        assert payload["success"] is True
        assert seen_inputs["duration_seconds"] == 12.0
