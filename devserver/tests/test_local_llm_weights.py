#!/usr/bin/env python3
"""The table of local language models, and what reads it.

config/local_llm_weights.json says what a local alias IS: the Hugging Face
repository, the folder under ComfyUI's models/llm/, whether the checkpoint
reads images. Stage 3 of the move to ComfyUI: the DevServer
resolves an alias to that folder for the ComfyUI node (services/llm_client),
the installer downloads from it, and the model lists are read off it. This
file holds the table to its shape, the register to the table, and the reader
to what the routes expect of it.

Run: pytest devserver/tests/test_local_llm_weights.py -q
"""

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pytest

from file_modules import DEVSERVER

REPO = DEVSERVER.parent
TABLE = DEVSERVER / "config" / "local_llm_weights.json"
REGISTER = DEVSERVER / "hardware_matrix.defaults.json"
SNAPSHOT_CHECK = REPO / "comfyui_nodes" / "ai4artsed_comfyui" / "_snapshot.py"

_ALIAS = re.compile(r"^[\w.-]+:(\d+(\.\d+)?b|latest)$|^[a-z0-9-]+$")


def _table():
    return json.loads(TABLE.read_text(encoding="utf-8"))


def test_every_entry_carries_what_the_readers_read():
    table = _table()
    models = table["models"]
    assert models, "the table names no model"
    dirs = set()
    for alias, e in models.items():
        assert _ALIAS.match(alias), f"{alias}: not spelled like a local alias"
        assert "/" in e["repo"] and e["repo"].count("/") == 1, f"{alias}: repo is not owner/name"
        assert e["dir"] == e["repo"].replace("/", "--"), (
            f"{alias}: dir is not the repo with '/' written as '--' -- the node lists that folder")
        assert e["dir"] not in dirs, f"{alias}: two aliases share the folder {e['dir']}"
        dirs.add(e["dir"])
        assert e.get("display_name"), f"{alias}: no display_name"
        assert isinstance(e.get("chat_capable"), bool), f"{alias}: chat_capable is not a bool"
        assert isinstance(e.get("vision"), bool), f"{alias}: vision is not a bool"
        assert isinstance(e.get("offered", True), bool), f"{alias}: offered is not a bool"
        assert isinstance(e.get("size_gb"), (int, float)) and e["size_gb"] > 0, f"{alias}: no size_gb"
        for key in ("ignore", "requires"):
            if key in e:
                assert isinstance(e[key], list) and all(isinstance(x, str) for x in e[key]), f"{alias}: {key}"
    for second, first in table.get("aliases", {}).items():
        assert first in models, f"alias {second} -> {first}, which the table does not hold"
        assert second not in models, f"alias {second} is also an entry"


def test_the_register_names_only_models_the_table_holds():
    """A preset naming a local model the table does not know is a picker
    offering something nothing can install or run."""
    from my_app.services import local_llm_weights as w
    register = json.loads(REGISTER.read_text(encoding="utf-8"))
    unknown = []

    def walk(x, path):
        if isinstance(x, dict):
            for k, v in x.items():
                walk(v, f"{path}/{k}")
        elif isinstance(x, list):
            for v in x:
                walk(v, path)
        elif isinstance(x, str) and x.startswith(w.LOCAL_PREFIX):
            if w.entry(x) is None:
                unknown.append(f"{path}: {x}")

    walk(register, "")
    assert not unknown, "The shipped register names local models the table does not hold:\n  " + "\n  ".join(unknown)


def test_the_local_defaults_are_in_the_table():
    """What config.py names as a local default has to be installable
    (stage 3 of the move to ComfyUI). The safety classifier is
    not checked here: its weights belong to the GPU service and stand outside
    this table (my_app/services/safety_classifier.py)."""
    import config
    from my_app.services import local_llm_weights as w
    for key in ("KNOWLEDGE_QUERY_TRANSLATION_MODEL", "CAPTION_VLM_MODEL",
                "CAPTION_CLEANUP_MODEL"):
        value = getattr(config, key, "")
        if value:
            assert w.entry(value) is not None, f"config.{key} = {value!r} is not in the table"


def test_the_looks_model_is_in_the_table():
    """The look at images runs on a model no role names
    (llm_service.view_vlm_model), and download_llm_models.sh finds it only
    through this table (local_llm_install._role_models), which skips a name
    the table lacks without a word. Pinned on what the look runs where
    user_settings.json names no other model for it."""
    from unittest import mock
    from my_app.services import local_llm_weights as w
    from my_app.services.llm_service import llm_service
    with mock.patch("pathlib.Path.exists", return_value=False):
        model = llm_service.view_vlm_model()
    assert w.entry(model) is not None, f"the look's model {model!r} is not in the table"


def test_the_installer_leaves_the_safety_model_out(monkeypatch):
    """SAFETY_MODEL names the classifier, which the GPU service runs from its
    own store. Where the setting still names a guard the table holds,
    download_llm_models.sh fetched that gated model into ComfyUI, where no
    check reads it. An alias another role names as well is still listed."""
    from my_app.routes import chat_routes
    from my_app.routes.settings_routes import DSGVO_REVIEWED_FIELDS
    from my_app.services import local_llm_install as inst
    from my_app.services import local_llm_weights as w
    from my_app.services.llm_service import llm_service
    alias = next(iter(w.models()))
    other = next(f for f in DSGVO_REVIEWED_FIELDS if f != "SAFETY_MODEL")
    # On the class: undoing a patch of the shared instance would leave the
    # bound method behind as an instance attribute.
    monkeypatch.setattr(type(llm_service), "view_vlm_model", lambda self: "")
    for fields, expected in ((("SAFETY_MODEL",), []), (("SAFETY_MODEL", other), [alias])):
        monkeypatch.setattr(chat_routes, "get_user_setting",
                            lambda key, default=None, f=fields: alias if key in f else "")
        assert inst._role_models() == expected, fields


def test_resolution_and_listing_shape(monkeypatch):
    from my_app.services import local_llm_weights as w
    # The shape, not this machine's disk: every row counts as installed.
    monkeypatch.setattr(w, "is_installed", lambda alias: True)
    alias = next(iter(w.models()))
    e = w.models()[alias]
    assert w.resolve_alias(f"{w.LOCAL_PREFIX}{alias}") == alias
    assert w.dir_name(alias) == e["dir"]
    assert w.dir_name(f"{w.LOCAL_PREFIX}{alias}") == e["dir"]
    assert w.entry("nothing/of/this") is None and w.dir_name("nothing:1b") is None
    for second, first in w._table().get("aliases", {}).items():
        assert w.resolve_alias(second) == first
    row = w.listing()[0]
    # The shape chat_routes.list_chat_models and chat_vlm_models read.
    for key in ("id", "display_name", "available", "backend"):
        assert key in row, f"listing lacks {key}"
    assert row["backend"] == "llm", "vlm_analysis_comparison.vue preselects models whose backend is 'llm'"
    assert row["available"] is True
    assert all(m["chat_capable"] for m in w.chat_models())
    assert all(m["vision"] for m in w.vision_models())
    # A model made for writing code is not offered as a language model, and
    # stays in the table and among the readers an image read is routed by
    # (the list of readers leaves it out: test_the_list_of_readers_...).
    assert "devstral:24b" in {m["id"] for m in w.listing()}
    assert "devstral:24b" not in {m["id"] for m in w.chat_models()}
    assert "devstral:24b" in {m["id"] for m in w.vision_models()}
    assert not next(m for m in w.listing() if m["id"] == "devstral:24b")["offered"]


def test_a_model_that_is_not_installed_is_in_no_list(monkeypatch):
    """No surface installs a model (2026-11-29): a row that is not installed
    here stands in none of the lists, neither as a model nor as an entry to
    download it, and its name is one no setting may take on."""
    from my_app.services import local_llm_weights as w
    missing = "qwen3-vl:8b"
    monkeypatch.setattr(w, "is_installed", lambda alias: w.resolve_alias(alias) != missing)
    for listed in (w.listing(), w.chat_models(), w.vision_models()):
        assert missing not in {m["id"] for m in listed}
        assert all("installable" not in m and "approx_download_mb" not in m for m in listed)
    assert w.names_one_not_installed(f"{w.LOCAL_PREFIX}{missing}")
    assert w.names_one_not_installed(missing)
    assert not w.names_one_not_installed("local/qwen3.5:9b")
    # Ids the table does not know are none of its business: a cloud model,
    # the safety classifier the GPU service serves.
    assert not w.names_one_not_installed("mistral/mistral-large-latest")
    assert not w.names_one_not_installed("local/shieldstral:3b")
    assert not w.names_one_not_installed("")


def test_the_list_of_readers_leaves_out_what_the_table_does_not_offer(monkeypatch):
    from flask import Flask
    from my_app.services import local_llm_weights as w
    from my_app.routes import chat_routes
    from my_app.services import llm_backend

    monkeypatch.setattr(w, "is_installed", lambda alias: True)

    class Backend:
        def vlm_models(self):
            return [m for m in w.listing() if m["vision"]]

    monkeypatch.setattr(llm_backend, "get_llm_backend", lambda: Backend())
    with Flask(__name__).app_context():
        ids = {m["id"] for m in chat_routes.chat_vlm_models().get_json()["models"]}
    assert "local/devstral:24b" not in ids
    assert "local/qwen3-vl:8b" in ids


def test_installed_means_a_whole_snapshot(tmp_path, monkeypatch):
    """config.json alone is not a model; a shard the index names has to be
    there, and no part may still be in flight. The same function decides on
    both sides (the node's _snapshot.py)."""
    from my_app.services import local_llm_weights as w
    assert w.SNAPSHOT_CHECK == SNAPSHOT_CHECK and SNAPSHOT_CHECK.exists()
    monkeypatch.setattr(w, "models_root", lambda: tmp_path)
    alias = next(iter(w.models()))
    d = tmp_path / w.dir_name(alias)
    d.mkdir()
    assert not w.is_installed(alias)
    (d / "config.json").write_text("{}")
    assert not w.is_installed(alias), "a config without weights counted as installed"
    (d / "model.safetensors.index.json").write_text(json.dumps(
        {"weight_map": {"a": "model-00001-of-00002.safetensors", "b": "model-00002-of-00002.safetensors"}}))
    (d / "model-00001-of-00002.safetensors").write_bytes(b"x")
    assert not w.is_installed(alias), "a missing shard counted as installed"
    (d / "model-00002-of-00002.safetensors").write_bytes(b"x")
    assert w.is_installed(alias)
    cache = d / ".cache" / "huggingface" / "download"
    cache.mkdir(parents=True)
    (cache / "model-00002-of-00002.safetensors.incomplete").write_bytes(b"")
    assert not w.is_installed(alias), "a part in flight counted as installed"
    (cache / "model-00002-of-00002.safetensors.incomplete").unlink()
    assert w.installed_aliases() == [alias]
    assert w.installed_dir_names() == [w.dir_name(alias)]
    assert w.alias_of_dir(w.dir_name(alias)) == alias
    # A single-file snapshot has no index; any safetensors file is the model.
    other = [a for a in w.models() if a != alias][0]
    d2 = tmp_path / w.dir_name(other)
    d2.mkdir()
    (d2 / "config.json").write_text("{}")
    assert not w.is_installed(other)
    (d2 / "model.safetensors").write_bytes(b"x")
    assert w.is_installed(other)
