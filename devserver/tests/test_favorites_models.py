"""A 3D model can be kept like a picture, and its plate shows the picture the run
made of it (routes/favorites_routes.py, stores/favorites.ts, 2026-12-17)."""
import json

import pytest
from flask import Flask

import config
from my_app.routes import favorites_routes
from my_app.services.pipeline_recorder import get_recorder

DEVICE = "0b6f2c1e-6a43-4c1b-9d1e-2f3a4b5c6d7e_2026-12-17"


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "JSON_STORAGE_DIR", tmp_path)
    monkeypatch.setattr(favorites_routes, "JSON_STORAGE_DIR", tmp_path)
    (tmp_path / "favorites.json").write_text(
        json.dumps({"version": "1.0", "mode": "global", "favorites": []}), encoding="utf-8")
    app = Flask(__name__)
    app.register_blueprint(favorites_routes.favorites_bp)
    return app.test_client()


def _run(tmp_path, run_id, *kinds):
    recorder = get_recorder(run_id=run_id, config_name="hunyuan3d_text_to_3d", safety_level="adult",
                            device_id=DEVICE, base_path=tmp_path)
    recorder.save_entity("input", "a stool")
    for kind in kinds:
        recorder.save_entity(kind, b"x")


@pytest.mark.parametrize("level, shown", [("adult", True), ("kids", False)])
def test_the_plate_shows_the_picture_of_the_model(client, tmp_path, monkeypatch, level, shown):
    """At kids a picture without a verdict is handed to nobody, on a plate neither."""
    monkeypatch.setattr(favorites_routes, "resolve_safety_level", lambda: level)
    monkeypatch.setattr(favorites_routes, "_restorable", lambda recorder, at: True)
    _run(tmp_path, "run_stool", "output_image", "output_3d")
    kept = client.post("/api/favorites", json={"run_id": "run_stool", "media_type": "3d", "device_id": DEVICE})
    assert kept.status_code == 201, kept.get_json()
    listed = client.get(f"/api/favorites?device_id={DEVICE}").get_json()["favorites"]
    assert [f["exists"] for f in listed] == [True]
    for entry in (kept.get_json()["favorite"], listed[0]):
        assert entry["thumbnail_url"] == "/api/media/3d/run_stool"
        assert ("preview_url" in entry) is shown
        if shown:
            assert entry["preview_url"].startswith("/api/media/image/run_stool/0/thumb?v=")


def test_a_run_without_a_model_is_not_kept_as_one(client, tmp_path, monkeypatch):
    monkeypatch.setattr(favorites_routes, "resolve_safety_level", lambda: "adult")
    _run(tmp_path, "run_picture", "output_image")
    refused = client.post("/api/favorites", json={"run_id": "run_picture", "media_type": "3d", "device_id": DEVICE})
    assert refused.status_code == 400 or refused.status_code == 409 or refused.status_code == 422
