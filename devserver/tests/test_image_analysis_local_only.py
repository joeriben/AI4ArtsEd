"""IMAGE_ANALYSIS_MODEL is strictly local on every settings/matrix write path (UCD-658).

Uploaded user images never leave this machine. The settings save route
(POST /api/settings/), the matrix save route (POST /api/settings/hardware-matrix),
and the user-setting restore route (POST /api/settings/apply-last-user-models)
must all reject external providers or cloud model names for IMAGE_ANALYSIS_MODEL
(and for vision_preset / local_preset cells) before writing any settings or
API key files.

Run: pytest devserver/tests/test_image_analysis_local_only.py -q
"""
import json
import sys
from pathlib import Path

import pytest

DEVSERVER = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(DEVSERVER))

from my_app.routes import settings_routes as sr  # noqa: E402


WORLD = {
    "local": ["qwen3-vl:8b", "qwen3-vl:4b", "qwen3.5:4b"],
    "order": ["openrouter", "mistral"],
    "routes": {
        "glm-5.3": {"openrouter": "z-ai/glm-5.3", "mistral": "zai-glm-5-3"},
        "gemini-4-neon": {"openrouter": "google/gemini-4-neon"},
        "mistral-large-4-0": {"mistral": "mistral-large-4-0", "openrouter": "mistralai/mistral-large-4-0"},
        "mistral-large-3": {"mammouth": "mistral-large-3"},
    },
}


def _app(monkeypatch, tmp_path):
    from flask import Flask

    settings_file = tmp_path / "user_settings.json"
    settings_file.write_text(json.dumps({
        "IMAGE_ANALYSIS_MODEL": "local/qwen3-vl:8b",
        "EXTERNAL_LLM_PROVIDER": "openrouter",
    }), encoding="utf-8")
    matrix_file = tmp_path / "hardware_matrix.json"
    matrix_file.write_text(json.dumps({
        "vision_preset": {"IMAGE_ANALYSIS_MODEL": "local/qwen3-vl:8b"},
        "local_preset": {"label": "Local", "models": {"STAGE1_TEXT_MODEL": "local/qwen3.5:4b"}},
        "llm_presets": {"openrouter": {"label": "OpenRouter", "models": {"STAGE1_TEXT_MODEL": "openrouter/google/gemini-4-neon"}}},
    }), encoding="utf-8")

    monkeypatch.setattr(sr, "SETTINGS_FILE", settings_file)
    monkeypatch.setattr(sr, "MATRIX_FILE", matrix_file)
    monkeypatch.setattr(sr, "_model_world", lambda active=None: WORLD)
    monkeypatch.setattr(sr, "_read_last_user_setting", lambda: {})
    monkeypatch.setattr(sr, "_write_last_user_setting", lambda record: None)
    monkeypatch.setattr(sr, "_not_installed_here", lambda values: {})

    app = Flask(__name__)
    app.secret_key = "test"
    app.register_blueprint(sr.settings_bp)
    return app, settings_file, matrix_file


def _operator(app):
    from lab_sign_in import open_settings
    client = app.test_client()
    with client.session_transaction() as sess:
        open_settings(sess)
    return client


@pytest.mark.parametrize("bad_model", [
    "openrouter/google/gemini-4-neon",
    "mistral/mistral-large-4-0",
    "google/gemini-4-neon",
    "openrouter/google/gemini-4-neon low",
    "glm-5.3",
    "gemini-4-neon",
    "mistral-large-3",
    "local/openrouter/google/gemini-4-neon",
    "local/google/gemini-4-neon",
    "local/",
    "local/glm-5.3",
])
def test_save_settings_refuses_external_image_analysis_model_without_writing_files(
        tmp_path, monkeypatch, settings_key, bad_model):
    app, settings_file, _ = _app(monkeypatch, tmp_path)
    before = settings_file.read_text(encoding="utf-8")
    key_writes = []
    monkeypatch.setattr(sr, "_write_secret_file", lambda path, content: key_writes.append((path, content)))

    resp = _operator(app).post("/api/settings/", json={
        "IMAGE_ANALYSIS_MODEL": bad_model,
        "OPENROUTER_API_KEY": "test-key-value-must-not-be-written",
        "PRESET_SWITCH_FIELDS": ["IMAGE_ANALYSIS_MODEL"],
    })
    assert resp.status_code == 400, resp.get_json()
    body = resp.get_json()
    assert body["success"] is False
    assert "IMAGE_ANALYSIS_MODEL" in body["local_only"]
    assert settings_file.read_text(encoding="utf-8") == before
    assert key_writes == [], "refused save must not write API key files"


@pytest.mark.parametrize("good_model", [
    "local/qwen3-vl:8b",
    "qwen3-vl:8b",
    "local/qwen3-vl:4b",
    "",
])
def test_save_settings_allows_local_or_empty_image_analysis_model(
        tmp_path, monkeypatch, settings_key, good_model):
    app, settings_file, _ = _app(monkeypatch, tmp_path)
    resp = _operator(app).post("/api/settings/", json={
        "IMAGE_ANALYSIS_MODEL": good_model,
    })
    assert resp.status_code == 200, resp.get_json()
    saved = json.loads(settings_file.read_text(encoding="utf-8"))
    assert saved["IMAGE_ANALYSIS_MODEL"] == good_model


@pytest.mark.parametrize("payload,expected_key", [
    (
        {
            "vision_preset": {"IMAGE_ANALYSIS_MODEL": "openrouter/google/gemini-4-neon"},
            "local_preset": {"label": "Local", "models": {"STAGE1_TEXT_MODEL": "local/qwen3.5:4b"}},
            "llm_presets": {},
        },
        "vision_preset.IMAGE_ANALYSIS_MODEL",
    ),
    (
        {
            "vision_preset": {"IMAGE_ANALYSIS_MODEL": "google/gemini-4-neon"},
            "local_preset": {"label": "Local", "models": {"STAGE1_TEXT_MODEL": "local/qwen3.5:4b"}},
            "llm_presets": {},
        },
        "vision_preset.IMAGE_ANALYSIS_MODEL",
    ),
    (
        {
            "vision_preset": {"IMAGE_ANALYSIS_MODEL": "glm-5.3"},
            "local_preset": {"label": "Local", "models": {"STAGE1_TEXT_MODEL": "local/qwen3.5:4b"}},
            "llm_presets": {},
        },
        "vision_preset.IMAGE_ANALYSIS_MODEL",
    ),
    (
        {
            "vision_preset": {"IMAGE_ANALYSIS_MODEL": "local/openrouter/google/gemini-4-neon"},
            "local_preset": {"label": "Local", "models": {"STAGE1_TEXT_MODEL": "local/qwen3.5:4b"}},
            "llm_presets": {},
        },
        "vision_preset.IMAGE_ANALYSIS_MODEL",
    ),
    (
        {
            "vision_preset": {"IMAGE_ANALYSIS_MODEL": "local/qwen3-vl:8b"},
            "local_preset": {"label": "Local", "models": {"STAGE1_TEXT_MODEL": "openrouter/google/gemini-4-neon"}},
            "llm_presets": {},
        },
        "local_preset.STAGE1_TEXT_MODEL",
    ),
    (
        {
            "vision_preset": {"IMAGE_ANALYSIS_MODEL": "local/qwen3-vl:8b"},
            "local_preset": {"label": "Local", "models": {"STAGE1_TEXT_MODEL": "local/qwen3.5:4b"}},
            "llm_presets": {
                "openrouter": {
                    "label": "OpenRouter",
                    "models": {"IMAGE_ANALYSIS_MODEL": "openrouter/google/gemini-4-neon"},
                }
            },
        },
        "llm_presets.openrouter.IMAGE_ANALYSIS_MODEL",
    ),
])
def test_save_matrix_refuses_external_vision_or_local_cells(
        tmp_path, monkeypatch, settings_key, payload, expected_key):
    app, _, matrix_file = _app(monkeypatch, tmp_path)
    before = matrix_file.read_text(encoding="utf-8")
    resp = _operator(app).post("/api/settings/hardware-matrix", json=payload)
    assert resp.status_code == 400, resp.get_json()
    body = resp.get_json()
    assert body["success"] is False
    assert expected_key in body["local_only"]
    assert matrix_file.read_text(encoding="utf-8") == before


def test_save_matrix_accepts_local_vision_and_local_preset_and_prefixes_them(
        tmp_path, monkeypatch, settings_key):
    app, _, matrix_file = _app(monkeypatch, tmp_path)
    resp = _operator(app).post("/api/settings/hardware-matrix", json={
        "vision_preset": {"IMAGE_ANALYSIS_MODEL": "qwen3-vl:8b"},
        "local_preset": {"label": "Local", "models": {"STAGE1_TEXT_MODEL": "qwen3.5:4b"}},
        "llm_presets": {},
    })
    assert resp.status_code == 200, resp.get_json()
    saved = json.loads(matrix_file.read_text(encoding="utf-8"))
    assert saved["vision_preset"]["IMAGE_ANALYSIS_MODEL"] == "local/qwen3-vl:8b"
    assert saved["local_preset"]["models"]["STAGE1_TEXT_MODEL"] == "local/qwen3.5:4b"


def test_apply_last_user_models_refuses_external_image_analysis_model(
        tmp_path, monkeypatch, settings_key):
    app, settings_file, _ = _app(monkeypatch, tmp_path)
    before = settings_file.read_text(encoding="utf-8")
    monkeypatch.setattr(sr, "_read_last_user_setting", lambda: {
        "EXTERNAL_LLM_PROVIDER": "openrouter",
        "models": {"IMAGE_ANALYSIS_MODEL": "openrouter/google/gemini-4-neon"},
    })
    resp = _operator(app).post("/api/settings/apply-last-user-models")
    assert resp.status_code == 400, resp.get_json()
    assert "IMAGE_ANALYSIS_MODEL" in resp.get_json()["local_only"]
    assert settings_file.read_text(encoding="utf-8") == before


def test_llm_models_endpoint_reports_vision_flag(tmp_path, monkeypatch, settings_key):
    from my_app.services import local_llm_weights
    app, _, _ = _app(monkeypatch, tmp_path)
    monkeypatch.setattr(local_llm_weights, "installed_aliases", lambda: ["qwen3-vl:8b", "qwen3:14b"])
    resp = _operator(app).get("/api/settings/llm-models")
    assert resp.status_code == 200
    by_name = {m["name"]: m for m in resp.get_json()["models"]}
    assert by_name["qwen3-vl:8b"]["vision"] is True
    assert by_name["qwen3:14b"]["vision"] is False
