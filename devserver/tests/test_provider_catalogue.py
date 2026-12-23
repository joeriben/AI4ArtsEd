"""The live model lists of the settings (services/provider_catalogue.py): the
paths as each provider publishes them, asked with the key held here."""
import sys
from pathlib import Path

import pytest

DEVSERVER = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(DEVSERVER))

from my_app.services import provider_catalogue as pc  # noqa: E402


class Answer:
    def __init__(self, data=None, status=200):
        self.data, self.status_code, self.ok = data, status, status < 400

    def json(self):
        return self.data


@pytest.fixture
def asked(monkeypatch):
    """Every request that goes out, and the answers it gets."""
    calls = []
    answers = {"next": Answer({"data": []}), "key": "k-1", "calls": calls}
    entries = {
        "openrouter": {"key_file": "o.key", "dialect": "chat_completions"},
        "anthropic": {"key_file": "a.key", "dialect": "messages"},
        "bedrock": {"dialect": "bedrock"},
    }
    urls = {"openrouter": "https://openrouter.test/api/v1/chat/completions",
            "anthropic": "https://anthropic.test/v1/messages"}
    monkeypatch.setattr(pc, "provider", entries.get)
    monkeypatch.setattr(pc, "credentials", lambda name, quiet=False: (urls.get(name, ""), answers["key"]))
    monkeypatch.setattr(pc, "_catalogues", {})

    def get(url, headers=None, timeout=None):
        calls.append((url, headers, timeout))
        return answers["next"]
    monkeypatch.setattr(pc.requests, "get", get)
    return answers


def test_an_entry_is_the_path_as_published(asked):
    asked["next"] = Answer({"data": [
        {"id": "anthropic/claude-opus-5.5", "architecture": {"output_modalities": ["text"]}},
        {"id": "some/painter", "architecture": {"output_modalities": ["image"]}},
        {"id": "mistral-embed", "capabilities": {"completion_chat": False}},
        {"id": "plain"}, {"id": "plain"}, {"id": ""}, {"name": "no id"},
    ]})
    models, reason = pc.catalogue("openrouter")
    assert reason == ""
    assert models == [{"id": "anthropic/claude-opus-5.5", "text": True}, {"id": "some/painter", "text": False},
                      {"id": "mistral-embed", "text": False}, {"id": "plain", "text": True}]
    url, headers, timeout = asked["calls"][0]
    assert url == "https://openrouter.test/api/v1/models"
    assert headers == {"Authorization": "Bearer k-1"}
    assert timeout == (pc.CONNECT_TIMEOUT, None)


def test_anthropics_list_is_asked_whole(asked):
    pc.catalogue("anthropic")
    url, headers, _ = asked["calls"][0]
    assert url == "https://anthropic.test/v1/models?limit=1000"
    assert headers["x-api-key"] == "k-1"


def test_a_list_is_kept_for_its_key_and_a_failure_is_not(asked):
    asked["next"] = Answer(status=503)
    assert pc.catalogue("openrouter") == (None, "catalogue answered HTTP 503")
    asked["next"] = Answer({"data": [{"id": "a/b"}]})
    assert pc.catalogue("openrouter")[0] == [{"id": "a/b", "text": True}]
    pc.catalogue("openrouter")
    assert len(asked["calls"]) == 2
    asked["key"] = "k-2"
    pc.catalogue("openrouter")
    assert len(asked["calls"]) == 3


def test_a_list_read_while_the_key_changed_is_not_kept(asked, monkeypatch):
    def get(*args, **kwargs):
        asked["key"] = "k-2"
        return Answer({"data": [{"id": "a/b"}]})
    monkeypatch.setattr(pc.requests, "get", get)
    assert pc.catalogue("openrouter")[0] == [{"id": "a/b", "text": True}]
    assert pc._catalogues == {}


def test_the_reason_never_quotes_the_key(asked, monkeypatch):
    """requests names the header it refuses, and the header holds the key."""
    monkeypatch.undo()
    monkeypatch.setattr(pc, "provider", lambda name: {"key_file": "o.key"})
    monkeypatch.setattr(pc, "credentials", lambda name, quiet=False: ("https://openrouter.test/chat/completions", "sk-se\ncret"))
    models, reason = pc.fetch("openrouter")
    assert models is None and "se" not in reason.replace("stored", "").replace("request", "") and "cret" not in reason


def test_a_catalogue_of_another_shape_keeps_its_entries(asked):
    asked["next"] = Answer({"data": [{"id": "a/b", "architecture": "text"}]})
    assert pc.catalogue("openrouter")[0] == [{"id": "a/b", "text": True}]


def test_without_a_key_or_a_catalogue_nothing_is_asked(asked):
    asked["key"] = ""
    assert pc.catalogue("openrouter") == (None, "no credential on this machine")
    assert pc.catalogue("bedrock")[0] is None
    assert asked["calls"] == []


# --- the settings routes over it ------------------------------------------------

from test_image_analysis_local_only import _app, _operator  # noqa: E402


def test_the_route_hands_out_the_list_or_the_reason(monkeypatch, tmp_path, settings_key):
    app, _, _ = _app(monkeypatch, tmp_path)
    monkeypatch.setattr(pc, "catalogue", lambda name: ([{"id": "a/b", "text": True}], "")
                        if name == "openrouter" else (None, "catalogue answered HTTP 401"))
    client = _operator(app)
    assert client.get("/api/settings/provider-models/openrouter").get_json() == {"models": [{"id": "a/b", "text": True}]}
    refused = client.get("/api/settings/provider-models/mistral")
    assert (refused.status_code, refused.get_json()["error"]) == (502, "catalogue answered HTTP 401")
    assert client.get("/api/settings/provider-models/nobody").status_code == 404
    assert app.test_client().get("/api/settings/provider-models/openrouter").status_code == 401


def test_a_route_the_page_names_is_stored_as_it_is(monkeypatch, tmp_path, settings_key):
    """Picked under Mistral's heading, stored as Mistral's: 'mistral/...' is
    the id already, and the marker itself is not a setting."""
    import json
    app, settings_file, _ = _app(monkeypatch, tmp_path)
    resp = _operator(app).post("/api/settings/", json={
        "STAGE3_MODEL": "mistral/zai-glm-5-3 low", "CODING_MODEL": "z-ai/glm-5.3",
        "ROUTED_FIELDS": ["STAGE3_MODEL"], "EXTERNAL_LLM_PROVIDER": "openrouter"})
    assert resp.status_code == 200, resp.get_json()
    assert resp.get_json()["resolved"] == {"CODING_MODEL": "openrouter/z-ai/glm-5.3"}
    saved = json.loads(settings_file.read_text(encoding="utf-8"))
    assert saved["STAGE3_MODEL"] == "mistral/zai-glm-5-3 low"
    assert "ROUTED_FIELDS" not in saved


def test_a_marker_of_another_shape_is_no_marker(monkeypatch, tmp_path, settings_key):
    app, _, _ = _app(monkeypatch, tmp_path)
    resp = _operator(app).post("/api/settings/", json={
        "CODING_MODEL": "z-ai/glm-5.3", "ROUTED_FIELDS": 5, "PRESET_SWITCH_FIELDS": "CODING_MODEL",
        "EXTERNAL_LLM_PROVIDER": "openrouter"})
    assert resp.status_code == 200, resp.get_json()
    assert resp.get_json()["resolved"] == {"CODING_MODEL": "openrouter/z-ai/glm-5.3"}
