"""devserver/scripts/write_initial_settings.py: the settings file of a new installation."""
import json
import sys
from pathlib import Path

import pytest

DEVSERVER = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(DEVSERVER / "scripts"))

import write_initial_settings as W  # noqa: E402

EXAMPLE = json.loads(W.EXAMPLE_FILE.read_text(encoding="utf-8"))
MATRIX = W.load_default_hardware_matrix()[0]
STAGE_ROLES = ("STAGE1_TEXT_MODEL", "STAGE2_INTERCEPTION_MODEL",
               "STAGE2_OPTIMIZATION_MODEL", "STAGE3_MODEL")


def test_the_example_ships_the_decided_settings():
    assert EXAMPLE["DEFAULT_SAFETY_LEVEL"] == "kids" and EXAMPLE["DSGVO_CONFORMITY"] is True
    assert EXAMPLE["EXTERNAL_LLM_PROVIDER"] == "none" and EXAMPLE["SAFETY_MODEL"] == "shieldstral:3b"
    assert EXAMPLE["UI_MODE"] == "medium"
    assert W.settings_for("vram_32", EXAMPLE, MATRIX) == EXAMPLE


@pytest.mark.parametrize("tier", sorted(MATRIX["local_llm_presets"]))
def test_every_tier_keeps_the_settings_and_names_local_roles(tier):
    settings = W.settings_for(tier, EXAMPLE, MATRIX)
    for key in ("DEFAULT_SAFETY_LEVEL", "DSGVO_CONFORMITY", "EXTERNAL_LLM_PROVIDER",
                "SAFETY_MODEL", "UI_MODE"):
        assert settings[key] == EXAMPLE[key]
    for key in STAGE_ROLES:
        assert settings[key].startswith("local/"), (tier, key)


def test_written_once_and_an_existing_file_is_left_alone(tmp_path, capsys):
    target = tmp_path / "user_settings.json"
    assert W.main(["--tier", "vram_24", "--print"], target) == 0 and not target.exists()
    assert W.main(["--tier", "vram_24"], target) == 0
    written = target.read_bytes()
    assert json.loads(written) == W.settings_for("vram_24", EXAMPLE, MATRIX)
    assert W.main(["--tier", "vram_96"], target) == 1
    assert target.read_bytes() == written
    assert 'DEFAULT_SAFETY_LEVEL = "kids"' in capsys.readouterr().err


def test_an_unknown_tier_writes_nothing(tmp_path):
    target = tmp_path / "user_settings.json"
    assert W.main(["--tier", "vram_7"], target) == 1 and not target.exists()
