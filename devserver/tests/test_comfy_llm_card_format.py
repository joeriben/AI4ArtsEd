#!/usr/bin/env python3
"""The format of a model's file in ComfyUI's format, one for every card.

devserver/config/local_llm_weights.json names, under "comfy_weights", a
"default" format and may carry "required": true. Since UCD-613
(AI4ArtsEd-dev#177, 2026-12-01) no format depends on the card: the node
(_comfy_llm.weights_file) and the converter (convert_llm_for_comfyui.plan
and missing_defaults) read the default, and the two 27 B models carry
nvfp4 with "required": true. Such a model runs only from its default file;
the DevServer counts it as installed only with that file
(local_llm_weights.is_installed), and a model that does not run here is in
no list (the project lead, 2026-11-29: a model that is not there is neither
visible nor selectable).

  * Both 27 B rows carry nvfp4 as default, "required": true, and a file of
    both formats; every block's default names one of its files.
  * The node: the default file; a format the caller names wins; a required
    default file that is missing is an error naming the command that writes
    it, also where the file of another format lies; a missing default file
    of a row without "required" means the model runs through transformers;
    a malformed block is an error; the card is not asked.
  * The converter plans the default file, ends on a malformed default, and
    lists an installed model whose default file is missing.
  * The shipped matrix names Qwen3-VL 32B nowhere (the project lead,
    2026-09-13: obsolete), and its flat 32-GB-safe local defaults run
    IMAGE_ANALYSIS_MODEL on local/qwen3-vl:8b and local_preset on
    local/qwen3.5:4b (UCD-658, 2026-12-08).
  * The DevServer: a required model runs, and is listed, only with its
    default file, in models/text_encoders or models/clip; a model without
    "required" runs from its snapshot; a malformed row leaves the other rows
    standing; a download that would leave a model that does not run is not
    offered; the installer does not download a whole snapshot again; what a
    surface is told names no folder and no command; a model of the table
    that does not run here is refused as not installed, not as an unknown
    id, and its name is resolved as a local model in the settings.
  * The Canvas offers the installed models the table marks as reading
    images and offers, the configured reader as its default, and nothing in
    place of a list it could not read; its language-model list does not add
    a configured local model that does not run here.

Run: pytest devserver/tests/test_comfy_llm_card_format.py -q
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pytest

from file_modules import DEVSERVER, load_module
from test_comfy_llm_stop_watch import native  # noqa: F401 (fixture)

# The DevServer's own answer, taken before conftest's fixture puts a
# permissive one in its place for every test.
from my_app.services import local_llm_weights as _weights_at_import
REAL_REQUIRED_COMFY_FILE = _weights_at_import.required_comfy_file

TABLE = DEVSERVER / "config" / "local_llm_weights.json"
DEFAULTS = DEVSERVER / "hardware_matrix.defaults.json"

BLOCK = {"default": "nvfp4", "required": True,
         "files": {"mxfp8": "m.safetensors", "nvfp4": "n.safetensors"}}
OPTIONAL = {"default": "mxfp8", "files": {"mxfp8": "m.safetensors", "nvfp4": "n.safetensors"}}

MALFORMED = [
    dict(BLOCK, default=None), dict(BLOCK, default=""), dict(BLOCK, default="int4"),
    dict(BLOCK, default=["nvfp4"]), dict(BLOCK, required="yes"), dict(BLOCK, required=1),
    dict(BLOCK, required=None)]


def _blocks():
    table = json.loads(TABLE.read_text(encoding="utf-8"))
    return [(alias, row["comfy_weights"]) for alias, row in table["models"].items()
            if isinstance(row, dict) and row.get("comfy_weights")]


# ---------------------------------------------------------------------------
# The table.

@pytest.mark.parametrize("alias", ["qwen3.8:27b", "qwen3.5:27b"])
def test_the_27b_models_require_their_nvfp4_file(alias):
    block = dict(_blocks())[alias]
    assert block["default"] == "nvfp4" and block["required"] is True
    assert set(block["files"]) >= {"mxfp8", "nvfp4"}
    assert set(block) <= {"default", "required", "files"}, f"{alias}: {sorted(block)}"


def test_every_block_names_a_file_of_its_default_and_a_bool_required():
    for alias, block in _blocks():
        assert isinstance(block["default"], str) and block["default"] in block["files"], alias
        if "required" in block:
            assert type(block["required"]) is bool, alias


# ---------------------------------------------------------------------------
# The node.

def _with_files(native, monkeypatch, installed, block=BLOCK):
    monkeypatch.setattr(native, "_comfy_weights_by_dir", lambda: {"Some--Model": block})
    monkeypatch.setattr(native.folder_paths, "get_full_path",
                        lambda folder, name: f"/models/{folder}/{name}" if name in installed else None)


def _card_not_asked(native, monkeypatch):
    def asked(dev=None, torch_total_too=False):
        raise AssertionError("the card was asked")
    monkeypatch.setattr(native.comfy.model_management, "get_total_memory", asked, raising=False)


def test_weights_file_gives_the_default_file_without_asking_the_card(native, monkeypatch):
    _card_not_asked(native, monkeypatch)
    _with_files(native, monkeypatch, {"m.safetensors", "n.safetensors"})
    assert native.weights_file("Some--Model") == "/models/text_encoders/n.safetensors"


def test_a_format_the_caller_names_wins(native, monkeypatch):
    _with_files(native, monkeypatch, {"m.safetensors", "n.safetensors"})
    assert native.weights_file("Some--Model", "mxfp8") == "/models/text_encoders/m.safetensors"


def test_a_missing_required_file_is_refused_with_the_command(native, monkeypatch):
    # The file of the other format is there and does not answer in its place.
    _with_files(native, monkeypatch, {"m.safetensors"})
    with pytest.raises(FileNotFoundError, match=r"n\.safetensors \(nvfp4\).*convert_llm_weights\.sh"):
        native.weights_file("Some--Model")


def test_a_format_the_caller_names_and_that_is_missing_is_an_error(native, monkeypatch):
    _with_files(native, monkeypatch, {"n.safetensors"})
    with pytest.raises(FileNotFoundError, match="convert_llm_for_comfyui"):
        native.weights_file("Some--Model", "mxfp8")


@pytest.mark.parametrize("installed", [set(), {"n.safetensors"}])
def test_without_required_a_missing_default_file_runs_through_transformers(native, monkeypatch, installed):
    _with_files(native, monkeypatch, installed, block=OPTIONAL)
    assert native.weights_file("Some--Model") is None


@pytest.mark.parametrize("block", MALFORMED)
def test_a_malformed_block_is_an_error(native, monkeypatch, block):
    _with_files(native, monkeypatch, {"m.safetensors", "n.safetensors"}, block=block)
    with pytest.raises(ValueError, match="Some--Model"):
        native.weights_file("Some--Model")


def test_the_node_has_no_rule_by_card(native):
    assert not hasattr(native, "card_format")


# ---------------------------------------------------------------------------
# The converter.

def _converter_module():
    return load_module("convert_llm_for_comfyui_under_test",
                       DEVSERVER / "scripts" / "convert_llm_for_comfyui.py")


def test_the_converter_plans_the_default_file(tmp_path):
    converter = _converter_module()
    _, target, fmt = converter.plan("qwen3.8:27b", None, str(tmp_path))
    assert fmt == "nvfp4" and target.endswith("qwen3.8_27b_nvfp4_mtp.safetensors")
    _, target, fmt = converter.plan("qwen3.8:27b", "mxfp8", str(tmp_path))
    assert fmt == "mxfp8" and target.endswith("qwen3.8_27b_mxfp8_mtp.safetensors")


@pytest.mark.parametrize("default", [None, "", "int4"])
def test_the_converter_ends_on_a_malformed_default(default):
    with pytest.raises(SystemExit, match="default"):
        _converter_module().default_format("qwen3.8:27b", dict(BLOCK, default=default))


def test_the_converter_asks_no_card():
    converter = _converter_module()
    assert not hasattr(converter, "card_format") and not hasattr(converter, "_card_gib")


def _installed(root, alias, files=()):
    table = json.loads(TABLE.read_text(encoding="utf-8"))
    row = table["models"][alias]
    folder = root / "models" / "llm" / row["dir"]
    folder.mkdir(parents=True)
    (folder / "model-00001-of-00002.safetensors").write_bytes(b"")
    encoders = root / "models" / "text_encoders"
    encoders.mkdir(parents=True, exist_ok=True)
    for fmt in files:
        (encoders / row["comfy_weights"]["files"][fmt]).write_bytes(b"")


def test_missing_defaults_lists_an_installed_model_without_its_default_file(tmp_path):
    _installed(tmp_path, "qwen3.8:27b", files=("mxfp8",))
    assert _converter_module().missing_defaults(str(tmp_path)) == ["qwen3.8:27b"]


def test_missing_defaults_does_not_list_a_model_whose_default_file_is_written(tmp_path):
    _installed(tmp_path, "qwen3.8:27b", files=("nvfp4",))
    assert _converter_module().missing_defaults(str(tmp_path)) == []


def test_missing_defaults_is_empty_where_nothing_is_installed(tmp_path):
    assert _converter_module().missing_defaults(str(tmp_path)) == []


# ---------------------------------------------------------------------------
# The shipped matrix.

def _local_cells(matrix):
    return {**matrix["local_preset"]["models"], **matrix["vision_preset"]}


def test_the_shipped_matrix_names_qwen3_vl_32b_nowhere():
    matrix = json.loads(DEFAULTS.read_text(encoding="utf-8"))
    assert [role for role, model in _local_cells(matrix).items() if model == "local/qwen3-vl:32b"] == []


def test_the_local_column_and_vision_preset_ship_32gb_safe_models():
    matrix = json.loads(DEFAULTS.read_text(encoding="utf-8"))
    text = matrix["local_preset"]["models"]
    assert matrix["vision_preset"]["IMAGE_ANALYSIS_MODEL"] == "local/qwen3-vl:8b"
    assert set(text.values()) == {"local/qwen3.5:4b"}
    assert "local/qwen3.8:27b" not in set(_local_cells(matrix).values())


# ---------------------------------------------------------------------------
# What reads with the configured reader.

def test_the_canvas_offers_the_installed_readers_the_table_offers(monkeypatch):
    import flask
    import config
    from my_app.routes import canvas_routes
    from my_app.services import local_llm_weights
    monkeypatch.setattr(config, "IMAGE_ANALYSIS_MODEL", "local/qwen3.8:27b")
    # ministral3:14b reads images and the table does not offer it.
    monkeypatch.setattr(local_llm_weights, "installed_aliases", lambda: [
        "qwen3-vl:4b", "qwen3.8:27b", "qwen3.5:27b", "qwen3:4b", "ministral3:14b"])
    with flask.Flask(__name__).app_context():
        answer = canvas_routes.get_vision_models().get_json()
    assert [(m["id"], m["isDefault"]) for m in answer["models"]] == [
        ("local/qwen3-vl:4b", False), ("local/qwen3.8:27b", True), ("local/qwen3.5:27b", False)]
    # A node may hold every installed reader, the one the list does not offer too.
    assert answer["localHere"] == sorted([
        "local/qwen3-vl:4b", "local/qwen3.8:27b", "local/qwen3.5:27b", "local/ministral3:14b"])


def test_the_canvas_offers_nothing_in_place_of_a_list_it_could_not_read(monkeypatch):
    import flask
    from my_app.routes import canvas_routes
    from my_app.services import local_llm_weights

    def unreadable():
        raise ValueError("the table is unreadable")
    monkeypatch.setattr(local_llm_weights, "installed_aliases", unreadable)
    with flask.Flask(__name__).app_context():
        response, status = canvas_routes.get_vision_models()
    assert status == 503 and response.get_json()["models"] == []
    assert "unreadable" in response.get_json()["error"]


def test_the_canvas_adds_no_configured_local_model_that_does_not_run(monkeypatch):
    import flask
    import config
    from my_app.routes import canvas_routes
    from my_app.services import local_llm_weights
    monkeypatch.setattr(config, "STAGE2_INTERCEPTION_MODEL", "local/qwen3.8:27b")
    monkeypatch.setattr(local_llm_weights, "installed_aliases", lambda: ["qwen3:4b"])
    monkeypatch.setattr(canvas_routes, "_load_cloud_models_from_matrix", lambda: [])
    monkeypatch.setattr(local_llm_weights, "is_installed", lambda model_id: False)
    with flask.Flask(__name__).app_context():
        answer = canvas_routes.get_llm_models().get_json()
    assert [m["id"] for m in answer["models"]] == ["local/qwen3:4b"]
    assert answer["localListed"] is True and answer["localHere"] == ["local/qwen3:4b"]
    # Where it runs, it is in the list as before.
    monkeypatch.setattr(local_llm_weights, "is_installed", lambda model_id: True)
    with flask.Flask(__name__).app_context():
        listed = canvas_routes.get_llm_models().get_json()["models"]
    assert [m["id"] for m in listed if m["isDefault"]] == ["local/qwen3.8:27b"]


def test_the_canvas_says_when_its_local_half_was_not_read(monkeypatch):
    """The board holds a node's local model as missing only where the list
    was read (stores/canvas.ts): an unreadable table says nothing about what
    is installed, and the configured local default is not offered either."""
    import flask
    import config
    from my_app.routes import canvas_routes
    from my_app.services import local_llm_weights

    def unreadable():
        raise OSError("table unreadable")
    monkeypatch.setattr(config, "STAGE2_INTERCEPTION_MODEL", "local/qwen3.8:27b")
    monkeypatch.setattr(local_llm_weights, "installed_aliases", unreadable)
    monkeypatch.setattr(local_llm_weights, "is_installed", lambda model_id: True)
    monkeypatch.setattr(canvas_routes, "_load_cloud_models_from_matrix", lambda: [])
    with flask.Flask(__name__).app_context():
        answer = canvas_routes.get_llm_models().get_json()
    assert answer["localListed"] is False and answer["models"] == []
    assert answer["localHere"] is None


def test_a_node_may_hold_an_installed_model_by_its_second_name(monkeypatch):
    """A board from a file can name a model by the second name of the table's
    "aliases" block; the board takes it as installed (stores/canvas.ts)."""
    import flask
    from my_app.routes import canvas_routes
    from my_app.services import local_llm_weights
    second = local_llm_weights.register().get("aliases") or {}
    assert second, "the table names no second name to test with"
    name, first = next(iter(second.items()))
    monkeypatch.setattr(local_llm_weights, "installed_aliases", lambda: [first])
    monkeypatch.setattr(canvas_routes, "_load_cloud_models_from_matrix", lambda: [])
    with flask.Flask(__name__).app_context():
        here = canvas_routes.get_llm_models().get_json()["localHere"]
    assert here == sorted([f"local/{first}", f"local/{name}"])



# ---------------------------------------------------------------------------
# The DevServer: what runs here is what is offered.

@pytest.fixture
def installation(tmp_path, monkeypatch):
    import config
    from my_app.services import local_llm_weights
    monkeypatch.setattr(config, "COMFYUI_BASE_PATH", str(tmp_path))
    monkeypatch.setattr(local_llm_weights, "required_comfy_file", REAL_REQUIRED_COMFY_FILE)
    return tmp_path, local_llm_weights


def _snapshot(root, weights, alias):
    folder = root / "models" / "llm" / weights.dir_name(alias)
    folder.mkdir(parents=True)
    (folder / "config.json").write_text("{}")
    (folder / "model.safetensors.index.json").write_text(
        json.dumps({"weight_map": {"a": "model-00001-of-00001.safetensors"}}))
    (folder / "model-00001-of-00001.safetensors").write_bytes(b"x")


def _comfy_file(root, weights, alias, fmt):
    encoders = root / "models" / "text_encoders"
    encoders.mkdir(parents=True, exist_ok=True)
    (encoders / weights.entry(alias)["comfy_weights"]["files"][fmt]).write_bytes(b"x")


def _listed(weights):
    return {m["id"]: m for m in weights.listing()}


def test_a_required_model_runs_and_is_listed_only_with_its_default_file(installation):
    root, w = installation
    _snapshot(root, w, "qwen3.8:27b")
    assert w.snapshot_is_whole("qwen3.8:27b") and not w.is_installed("qwen3.8:27b")
    assert "qwen3.8:27b" not in w.installed_aliases()
    assert "qwen3.8:27b" not in _listed(w)
    assert "qwen3.8:27b" not in {m["id"] for m in w.chat_models() + w.vision_models()}
    assert "convert_llm_weights.sh" in w.why_not_installed("qwen3.8:27b")
    # The file of the other format does not count.
    _comfy_file(root, w, "qwen3.8:27b", "mxfp8")
    assert not w.is_installed("qwen3.8:27b")
    _comfy_file(root, w, "qwen3.8:27b", "nvfp4")
    assert w.is_installed("qwen3.8:27b") and "qwen3.8:27b" in w.installed_aliases()
    assert _listed(w)["qwen3.8:27b"]["available"] is True


@pytest.mark.parametrize("alias", ["qwen3.8:27b", "qwen3.5:27b"])
def test_both_27b_models_require_the_nvfp4_file(installation, alias):
    _, w = installation
    assert w.required_comfy_file(alias) == w.entry(alias)["comfy_weights"]["files"]["nvfp4"]


def test_a_model_without_required_runs_from_its_snapshot(installation):
    root, w = installation
    assert w.required_comfy_file("qwen3-vl:8b") is None
    assert not w.is_installed("qwen3-vl:8b")
    _snapshot(root, w, "qwen3-vl:8b")
    assert w.is_installed("qwen3-vl:8b")


def test_the_file_counts_in_every_folder_the_node_finds_it_in(installation):
    root, w = installation
    _snapshot(root, w, "qwen3.8:27b")
    clip = root / "models" / "clip"
    clip.mkdir(parents=True)
    (clip / w.entry("qwen3.8:27b")["comfy_weights"]["files"]["nvfp4"]).write_bytes(b"x")
    assert w.is_installed("qwen3.8:27b")


def test_a_malformed_row_leaves_the_other_rows_standing(installation, monkeypatch, caplog):
    root, w = installation
    _snapshot(root, w, "qwen3.8:27b")
    _snapshot(root, w, "qwen3:4b")
    row = w.entry("qwen3.8:27b")
    broken = dict(row, comfy_weights=dict(row["comfy_weights"], required="yes"))
    monkeypatch.setitem(w.models(), "qwen3.8:27b", broken)
    monkeypatch.setattr(w, "_said", set())
    assert not w.is_installed("qwen3.8:27b")
    assert "qwen3:4b" in w.installed_aliases() and "qwen3.8:27b" not in w.installed_aliases()
    assert "qwen3.8:27b" not in _listed(w) and "qwen3:4b" in _listed(w)
    assert "required" in caplog.text


def test_the_operator_is_told_both_steps_and_the_surface_neither(installation, monkeypatch, caplog):
    root, w = installation
    monkeypatch.setattr(w, "_said", set())
    why = w.why_not_installed("qwen3.8:27b")
    assert "download_llm_models.sh qwen3.8:27b" in why and "convert_llm_weights.sh" in why
    assert "Download entry" not in why
    _snapshot(root, w, "qwen3.8:27b")
    why = w.why_not_installed("qwen3.8:27b")
    assert "convert_llm_weights.sh" in why and "download_llm_models.sh" not in why
    assert not why.startswith("qwen3.8:27b: qwen3.8:27b")
    said = w.not_installed("local/qwen3.8:27b")
    assert said == "local/qwen3.8:27b is not an installed local model"
    assert str(root) not in said and ".sh" not in said
    assert "convert_llm_weights.sh" in caplog.text
    # A model without a required file: the sentence names the download script.
    assert "download_llm_models.sh qwen3-vl:8b" in w.why_not_installed("qwen3-vl:8b")
    assert "Download entry" not in w.why_not_installed("qwen3-vl:8b")


def test_the_installer_names_the_missing_file_once(installation, capsys):
    root, w = installation
    from my_app.services import local_llm_install
    _snapshot(root, w, "qwen3.8:27b")
    local_llm_install._say_conversion("qwen3.8:27b")
    line = capsys.readouterr().out
    assert line.count("qwen3.8:27b") == 1
    assert "convert_llm_weights.sh" in line


def test_a_model_of_the_table_that_does_not_run_is_refused_as_not_installed(monkeypatch):
    from my_app.routes import chat_routes
    from my_app.routes import schema_pipeline_routes as routes
    from my_app.services import local_llm_weights as w
    monkeypatch.setattr(chat_routes, "list_chat_models", lambda: ([], False, {}))
    monkeypatch.setattr(w, "is_installed", lambda model_id: False)
    monkeypatch.setattr(w, "why_not_installed", lambda model_id: "operator sentence")
    message, status, cause = routes._interception_model_refusal(
        "local/qwen3.8:27b", "any", None, safety_level="kids")
    assert (status, cause) == (409, "not_installed")
    assert "qwen3.8:27b is not an installed local model" in message
    message, status, cause = routes._interception_model_refusal(
        "local/a-model-nobody-offers:1b", "any", None, safety_level="kids")
    assert (status, cause) == (400, "unknown_model")

def test_no_route_installs_a_model():
    """The installation downloads and converts; no surface does (2026-11-29)."""
    import flask
    from my_app.routes import chat_routes
    app = flask.Flask(__name__)
    app.register_blueprint(chat_routes.chat_bp)
    rules = [r.rule for r in app.url_map.iter_rules()]
    assert rules and not any(rule.endswith("/install") for rule in rules), rules


def test_a_name_of_the_table_is_resolved_as_a_local_model(monkeypatch):
    from my_app.routes import chat_routes, settings_routes
    monkeypatch.setattr(chat_routes, "list_chat_models", lambda: ([], False, {}))
    monkeypatch.setattr(chat_routes, "_cloud_routes", lambda matrix, active=None: (
        ["somecloud"], {"qwen3.8:27b": {"somecloud": "vendor/qwen3.8-27b"}}))
    world = settings_routes._model_world()
    assert "qwen3.8:27b" in world["local"]
    assert settings_routes.resolve_role_model("local/qwen3.8:27b", world) == "local/qwen3.8:27b"
    assert settings_routes.resolve_role_model("qwen3.8:27b", world) == "qwen3.8:27b"



def test_a_model_without_its_snapshot_is_not_offered(installation):
    """No list offers a download (2026-11-29): neither the 27B with its file
    alone nor a model without a required file, until its snapshot lies."""
    root, w = installation
    _comfy_file(root, w, "qwen3.8:27b", "nvfp4")
    listed = _listed(w)
    assert "qwen3.8:27b" not in listed and "qwen3-vl:8b" not in listed
    _snapshot(root, w, "qwen3-vl:8b")
    assert _listed(w)["qwen3-vl:8b"]["available"] is True


def test_the_installer_does_not_download_a_whole_snapshot_again(installation):
    root, w = installation
    from my_app.services.local_llm_install import get_local_llm_installer
    _snapshot(root, w, "qwen3.8:27b")
    check = get_local_llm_installer().precheck("qwen3.8:27b")
    assert check["ok"] is False and "already installed" in check["reason"]


def test_nothing_reads_a_rule_by_card():
    from my_app.services import local_llm_weights
    shared = DEVSERVER.parent / "comfyui_nodes" / "ai4artsed_comfyui" / ("_weights_" + "by_card.py")
    assert not shared.exists()
    assert not hasattr(local_llm_weights, "WEIGHTS_BY_CARD")
    assert not hasattr(_converter_module(), "WEIGHTS_BY_CARD")


# ---------------------------------------------------------------------------
# A local model that is not installed here is set nowhere (2026-11-29): no
# role of the settings, no column of the model matrix, no restore of the
# user's record, no row „Default (Settings)", no node the Canvas agent writes.

MISSING = "qwen3.8:27b"


def _missing_here(monkeypatch):
    from my_app.services import local_llm_weights
    monkeypatch.setattr(local_llm_weights, "is_installed",
                        lambda model_id: local_llm_weights.resolve_alias(model_id) != MISSING)


def _settings_request(monkeypatch, tmp_path, body, previous=None):
    import flask
    from my_app.routes import settings_routes as sr
    written = tmp_path / "user_settings.json"
    monkeypatch.setattr(sr, "SETTINGS_FILE", written)
    monkeypatch.setattr(sr, "_read_settings_file", lambda: dict(previous or {}))
    # The record of the user's own setting is a file of this checkout too.
    monkeypatch.setattr(sr, "_read_last_user_setting", lambda: {})
    monkeypatch.setattr(sr, "_write_last_user_setting", lambda record: None)
    app = flask.Flask(__name__)
    with app.test_request_context(json=body):
        response = sr.save_settings.__wrapped__()
    return response, written


def test_a_role_is_not_set_to_a_local_model_that_is_not_installed(monkeypatch, tmp_path):
    import config
    _missing_here(monkeypatch)
    monkeypatch.setattr(config, "STAGE3_MODEL", "mistral/mistral-small-latest", raising=False)
    response, written = _settings_request(
        monkeypatch, tmp_path, {"STAGE3_MODEL": f"local/{MISSING}",
                                "PRESET_SWITCH_FIELDS": ["STAGE3_MODEL"]})
    body, status = response[0].get_json(), response[1]
    assert status == 409 and body["not_installed"] == {"STAGE3_MODEL": f"local/{MISSING}"}
    assert MISSING in body["error"] and ".sh" not in body["error"]
    assert not written.exists(), "a refused save wrote the settings file"


def test_a_name_typed_in_other_letters_is_refused_as_well(monkeypatch, tmp_path):
    """resolve_role_model stores the table's spelling of a local name typed in
    any letter case; the check reads it the same way."""
    import config
    _missing_here(monkeypatch)
    monkeypatch.setattr(config, "STAGE3_MODEL", "mistral/mistral-small-latest", raising=False)
    for typed in (MISSING.upper(), f"LOCAL/{MISSING.upper()}"):
        response, written = _settings_request(monkeypatch, tmp_path, {"STAGE3_MODEL": typed})
        assert response[1] == 409, typed
        assert not written.exists()


def test_a_save_of_other_fields_is_not_held_up_by_a_value_it_does_not_change(monkeypatch, tmp_path):
    """The file or config may hold such a model already (a fresh installation
    before its download); a save that leaves the field as it is goes through."""
    _missing_here(monkeypatch)
    response, written = _settings_request(
        monkeypatch, tmp_path, {"STAGE3_MODEL": f"local/{MISSING}", "UI_MODE": "kids"},
        previous={"STAGE3_MODEL": f"local/{MISSING}"})
    assert response[1] == 200 and written.exists()


def test_the_user_record_is_not_restored_onto_a_model_that_is_not_installed(monkeypatch, tmp_path):
    import flask
    import config
    from my_app.routes import settings_routes as sr
    _missing_here(monkeypatch)
    monkeypatch.setattr(config, "CHAT_HELPER_MODEL", "mistral/mistral-small-latest", raising=False)
    monkeypatch.setattr(sr, "SETTINGS_FILE", tmp_path / "user_settings.json")
    monkeypatch.setattr(sr, "_read_last_user_setting",
                        lambda: {"models": {"CHAT_HELPER_MODEL": f"local/{MISSING}"}})
    with flask.Flask(__name__).test_request_context(method="POST"):
        response, status = sr.apply_last_user_models.__wrapped__()
    assert status == 409 and response.get_json()["not_installed"] == {"CHAT_HELPER_MODEL": f"local/{MISSING}"}
    assert not (tmp_path / "user_settings.json").exists()


def test_a_restore_is_not_held_up_by_a_row_it_does_not_change(monkeypatch, tmp_path):
    """As the save: a row that already holds the recorded model stays as it is,
    and the other rows of the record are restored."""
    import flask
    import config
    from my_app.routes import settings_routes as sr
    _missing_here(monkeypatch)
    # The restore writes into config; these put it back after the test.
    for key in ("IMAGE_ANALYSIS_MODEL", "CHAT_HELPER_MODEL", "EXTERNAL_LLM_PROVIDER"):
        monkeypatch.setattr(config, key, getattr(config, key, ""), raising=False)
    written = tmp_path / "user_settings.json"
    monkeypatch.setattr(sr, "SETTINGS_FILE", written)
    monkeypatch.setattr(sr, "_read_settings_file",
                        lambda: {"IMAGE_ANALYSIS_MODEL": f"local/{MISSING}"})
    monkeypatch.setattr(sr, "_read_last_user_setting", lambda: {"models": {
        "IMAGE_ANALYSIS_MODEL": f"local/{MISSING}", "CHAT_HELPER_MODEL": "local/qwen3.5:9b"}})
    with flask.Flask(__name__).test_request_context(method="POST"):
        response = sr.apply_last_user_models.__wrapped__()
    status = response[1] if isinstance(response, tuple) else 200
    assert status == 200 and written.exists()


def test_the_page_learns_which_local_models_are_not_installed(monkeypatch):
    from my_app.routes import settings_routes as sr
    from my_app.services import local_llm_weights
    _missing_here(monkeypatch)
    ids = sr._local_not_installed_ids()
    # With 'local/' and without: a role typed bare holds the bare name.
    assert f"local/{MISSING}" in ids and MISSING in ids
    assert "local/qwen3.5:9b" not in ids and "qwen3.5:9b" not in ids
    for second, first in (local_llm_weights.register().get("aliases") or {}).items():
        assert (f"local/{second}" in ids) == (first == MISSING) == (second in ids)


def test_the_default_row_is_offered_only_where_its_chain_reaches_a_model_that_runs(monkeypatch):
    from my_app.routes import chat_routes
    from my_app.services import local_llm_weights
    _missing_here(monkeypatch)
    monkeypatch.setattr(chat_routes, "_card_tier_model", lambda role: "")
    monkeypatch.setattr(chat_routes, "get_user_setting", lambda key, default=None: f"local/{MISSING}")
    monkeypatch.setattr(chat_routes, "build_model_candidate_chain", lambda role, primary: [primary])
    assert chat_routes._default_row("CHAT_HELPER_MODEL") == (False, "")
    # Without a fallback, the Local column's model for the role stands in.
    monkeypatch.setattr(chat_routes, "_card_tier_model", lambda role: "local/qwen3.5:9b")
    assert chat_routes._default_row("CHAT_HELPER_MODEL") == (False, "local/qwen3.5:9b")
    # A fallback behind it does not carry the row: the chain ends at the missing
    # model, whose refusal is no failure the chain passes on. The fallback is
    # what a surface standing on the row moves to.
    monkeypatch.setattr(chat_routes, "build_model_candidate_chain",
                        lambda role, primary: [primary, f"local/{MISSING}", "mistral/mistral-small-latest"])
    assert chat_routes._default_row("CHAT_HELPER_MODEL") == (False, "mistral/mistral-small-latest")
    refusal = Exception(local_llm_weights.not_installed(f"local/{MISSING}"))
    assert chat_routes.is_retriable_llm_error(refusal) is False
    monkeypatch.setattr(chat_routes, "get_user_setting",
                        lambda key, default=None: "mistral/mistral-small-latest")
    monkeypatch.setattr(chat_routes, "build_model_candidate_chain",
                        lambda role, primary: [primary, f"local/{MISSING}"])
    assert chat_routes._default_row("CHAT_HELPER_MODEL") == (True, "")
    monkeypatch.setattr(chat_routes, "get_user_setting", lambda key, default=None: "local/qwen3.5:9b")
    monkeypatch.setattr(chat_routes, "build_model_candidate_chain", lambda role, primary: [primary])
    assert chat_routes._default_row("CHAT_HELPER_MODEL") == (True, "")


def test_the_local_columns_model_stands_in_only_where_it_is_installed(monkeypatch):
    from my_app.routes import chat_routes, settings_routes
    _missing_here(monkeypatch)
    named = {"CHAT_HELPER_MODEL": "local/qwen3.5:9b", "CODING_MODEL": f"local/{MISSING}"}
    monkeypatch.setattr(settings_routes, "get_merged_preset",
                        lambda provider: {"models": named} if provider == "local" else {})
    assert chat_routes._card_tier_model("CHAT_HELPER_MODEL") == "local/qwen3.5:9b"
    assert chat_routes._card_tier_model("CODING_MODEL") == ""
    assert chat_routes._card_tier_model("STAGE3_MODEL") == ""


def test_the_canvas_agent_writes_no_local_model_that_is_not_installed(monkeypatch):
    import config
    from my_app.services import canvas_graph_authoring as authoring
    _missing_here(monkeypatch)
    monkeypatch.setattr(config, "STAGE2_INTERCEPTION_MODEL", "local/qwen3.5:9b")
    monkeypatch.setattr(config, "STAGE3_MODEL", f"local/{MISSING}")
    nodes = [
        {"id": "a", "type": "interception", "llmModel": f"local/{MISSING}"},
        {"id": "b", "type": "translation"},
        {"id": "c", "type": "interception", "llmModel": "mistral/mistral-small-latest"},
    ]
    authoring._name_the_models(nodes)
    # Named by the author and not installed: the node is one without a model,
    # and takes the setting's model as one authored without it does.
    assert nodes[0]["llmModel"] == "local/qwen3.5:9b"
    # The setting names a model that is not installed: the node stays without.
    assert "llmModel" not in nodes[1]
    assert nodes[2]["llmModel"] == "mistral/mistral-small-latest"
