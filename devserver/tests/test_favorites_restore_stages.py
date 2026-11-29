"""The restore of a favourite carries every stage of the words (#171).

A run keeps its words in stages, each as an entity of its own: `input`,
`interception`, `optimized_prompt` (the adaption, before translation),
`translation_en` and `generation_prompt` (what went to the model, LoRA trigger
words included). GET /api/favorites/<run_id>/restore handed back the first two
and the translation; a card dragged back out of the favourites therefore showed
one "Prompt" on its back where a card that fell out of the run showed the
stages apart.

Run: python3 -m pytest devserver/tests/test_favorites_restore_stages.py -q
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pytest
from flask import Flask

import config
from my_app.routes import favorites_routes
from my_app.services.pipeline_recorder import get_recorder

DEVICE = "0b6f2c1e-6a43-4c1b-9d1e-2f3a4b5c6d7e_2026-11-28"


@pytest.fixture()
def storage(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "JSON_STORAGE_DIR", tmp_path)
    monkeypatch.setattr(favorites_routes, "JSON_STORAGE_DIR", tmp_path)
    monkeypatch.setattr(favorites_routes, "resolve_safety_level", lambda: "kids")
    (tmp_path / "favorites.json").write_text(
        json.dumps({"version": "1.0", "mode": "global", "favorites": []}), encoding="utf-8")
    return tmp_path


@pytest.fixture()
def client(storage):
    app = Flask(__name__)
    app.register_blueprint(favorites_routes.favorites_bp)
    return app.test_client()


def _run(storage, run_id, entities):
    recorder = get_recorder(run_id=run_id, config_name="sd35_large", safety_level="kids",
                            device_id=DEVICE, base_path=storage)
    for kind, text in entities:
        recorder.save_entity(kind, text)
    return recorder


def test_every_stage_comes_back(client, storage):
    _run(storage, "run_stages", [
        ("input", "ein Fuchs aus Licht"),
        ("interception", "Ein Fuchs, gesehen als Lichtspur einer Langzeitbelichtung"),
        ("optimized_prompt", "long exposure light trail shaped like a fox"),
        ("translation_en", "long exposure light trail shaped like a fox, night"),
        ("generation_prompt", "cooked film, long exposure light trail shaped like a fox, night"),
    ])
    r = client.get("/api/favorites/run_stages/restore")
    assert r.status_code == 200, r.get_json()
    d = r.get_json()
    assert d["input_text"] == "ein Fuchs aus Licht"
    assert d["transformed_text"] == "Ein Fuchs, gesehen als Lichtspur einer Langzeitbelichtung"
    assert d["optimized_prompt"] == "long exposure light trail shaped like a fox"
    assert d["translation_en"] == "long exposure light trail shaped like a fox, night"
    assert d["generation_prompt"] == "cooked film, long exposure light trail shaped like a fox, night"


def test_an_older_run_without_the_later_stages_keeps_its_fields(client, storage):
    _run(storage, "run_old", [("input", "ein Haus"), ("interception", "a house")])
    d = client.get("/api/favorites/run_old/restore").get_json()
    assert d["input_text"] == "ein Haus"
    assert d["transformed_text"] == "a house"
    assert "optimized_prompt" not in d
    assert "generation_prompt" not in d
    # The fields that stood there before #171 are all still there.
    for key in ("run_id", "schema", "timestamp", "current_state", "expected_outputs",
                "user_id", "media_outputs", "target_view"):
        assert key in d


def test_the_t5_half_is_not_taken_for_the_generation_prompt(client, storage):
    # `generation_prompt_t5` is a separate entity; the lookup matches the type
    # exactly and must not answer with the T5 half when it comes first.
    _run(storage, "run_t5", [
        ("input", "ein Baum"),
        ("generation_prompt_t5", "a long T5 description of a tree"),
        ("generation_prompt", "a tree"),
    ])
    d = client.get("/api/favorites/run_t5/restore").get_json()
    assert d["generation_prompt"] == "a tree"
