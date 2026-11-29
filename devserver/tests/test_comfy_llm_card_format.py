#!/usr/bin/env python3
"""The format of a model's file in ComfyUI's format, chosen by the card.

devserver/config/local_llm_weights.json names, under "comfy_weights", a
"default" format and may name a format for smaller cards:
"on_card_below": {"gib": N, "format": F}, read in one place for all who
apply it (comfyui_nodes/ai4artsed_comfyui/_weights_by_card.py). The node
(_comfy_llm.card_format, asked by weights_file) and the converter
(convert_llm_for_comfyui.card_format, asked by plan and missing_defaults)
answer F on a card with less than N GiB and the default from there, both
counting the card as CUDA does. On an RTX 5090 the node refused the MXFP8
file of Qwen 3.5 27B; the MXFP8 file of Qwen 3.8 27B is of the same size,
and its NVFP4 file is smaller (AI4ArtsEd-dev#177). The DevServer counts such
a model as installed only where it runs (local_llm_weights.is_installed),
and a model that does not run here is in no list (the project lead,
2026-11-29: a model that is not there is neither visible nor selectable).

  * Every "on_card_below" in the table has the shape, a positive gib and a
    format the row has a file for.
  * The node: the default without the entry, whatever the card; with it,
    the small format below the threshold and the default at and above it;
    a malformed entry is an error; a format the caller names wins; the file
    of the chosen format; a missing file of the small format below the
    threshold is an error naming the command that writes it, a missing
    default file means the model runs through transformers.
  * The converter answers what the node answers for every row of the table,
    reads the card from nvidia-smi as total less reserved, refuses a
    malformed entry, and lists an installed model whose file for this card
    is missing.
  * No tier of the shipped matrix names Qwen3-VL 32B (the project lead,
    2026-09-13: obsolete, replaced by Qwen 3.8 27B), and the 32 GB tier
    reads pictures with the model its text roles answer with.
  * The DevServer: it reads the card as the converter does, once, and
    holds a failed reading for a minute; below the threshold a model runs,
    and is listed, only with its file, in models/text_encoders or
    models/clip; from the threshold its snapshot is enough; while the card is
    unknown the snapshot decides; a malformed row leaves the other rows
    standing; a download that would leave a model that does not run is not
    offered, and the install route refuses it; the installer does not
    download a whole snapshot again; what a surface is told names no folder
    and no command; a model of the table that does not run here is refused
    as not installed, not as an unknown id, and its name is resolved as a
    local model in the settings.
  * The Canvas offers the installed models the table marks as reading
    images and offers, the configured reader as its default, and nothing in
    place of a list it could not read; its language-model list does not add
    a configured local model that does not run here.

Run: pytest devserver/tests/test_comfy_llm_card_format.py -q
"""
import json
import subprocess
import sys
import types
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pytest

from file_modules import DEVSERVER, load_module
from test_comfy_llm_stop_watch import native  # noqa: F401 (fixture)

# The DevServer's own card reading, taken before conftest's fixture puts a
# fixed card in its place for every test.
from my_app.services import local_llm_weights as _weights_at_import
REAL_CARD_GIB = _weights_at_import._card_gib

TABLE = DEVSERVER / "config" / "local_llm_weights.json"
DEFAULTS = DEVSERVER / "hardware_matrix.defaults.json"
GIB = 2 ** 30
MIB = 2 ** 20
# What ComfyUI counts on the two cards the platform runs on (Total VRAM in
# its log, in MiB): RTX 5090 32,109; RTX PRO 6000 Blackwell 97,248.
CARD_32 = 32109 * MIB
CARD_96 = 97248 * MIB

BLOCK = {"default": "mxfp8", "on_card_below": {"gib": 40, "format": "nvfp4"},
         "files": {"mxfp8": "m.safetensors", "nvfp4": "n.safetensors"}}

MALFORMED = [
    {"gib": 40}, {"gib": 40, "format": "nvfp4", "more": 1}, "nvfp4", [40, "nvfp4"],
    {"gib": 0, "format": "nvfp4"}, {"gib": -1, "format": "nvfp4"}, {"gib": True, "format": "nvfp4"},
    {"gib": "40", "format": "nvfp4"}, {"gib": float("nan"), "format": "nvfp4"},
    {"gib": float("inf"), "format": "nvfp4"}, {"gib": 40, "format": "int4"}]


def _blocks():
    table = json.loads(TABLE.read_text(encoding="utf-8"))
    return [(alias, row["comfy_weights"]) for alias, row in table["models"].items()
            if isinstance(row, dict) and row.get("comfy_weights")]


def _on_card(native, monkeypatch, size):
    monkeypatch.setattr(native.comfy.model_management, "get_total_memory",
                        lambda dev=None, torch_total_too=False: size, raising=False)


# ---------------------------------------------------------------------------
# The table.

def test_every_on_card_below_has_the_shape_a_positive_gib_and_a_file():
    found = [(alias, block) for alias, block in _blocks() if "on_card_below" in block]
    assert found, "no row of the table names a format for smaller cards"
    for alias, block in found:
        below = block["on_card_below"]
        assert set(below) == {"gib", "format"}, f"{alias}: {below!r}"
        assert isinstance(below["gib"], (int, float)) and not isinstance(below["gib"], bool) \
            and below["gib"] > 0, f"{alias}: {below!r}"
        assert below["format"] in block["files"], f"{alias}: {below!r}"
        assert below["format"] != block["default"], f"{alias}: the entry names the default"


def test_qwen38_27b_takes_nvfp4_below_40_gib():
    block = dict(_blocks())["qwen3.8:27b"]
    assert block["default"] == "mxfp8"
    assert block["on_card_below"] == {"gib": 40, "format": "nvfp4"}


# ---------------------------------------------------------------------------
# The node.

@pytest.mark.parametrize("size, expected", [
    (CARD_32, "nvfp4"), (39.99 * GIB, "nvfp4"), (40 * GIB, "mxfp8"), (CARD_96, "mxfp8")])
def test_the_node_takes_the_small_format_below_the_threshold(native, monkeypatch, size, expected):
    _on_card(native, monkeypatch, size)
    assert native.card_format("Some--Model", BLOCK) == expected


def test_without_the_entry_the_default_answers_and_the_card_is_not_asked(native, monkeypatch):
    def asked(dev=None, torch_total_too=False):
        raise AssertionError("the card was asked")
    monkeypatch.setattr(native.comfy.model_management, "get_total_memory", asked, raising=False)
    block = {"default": "bf16", "files": {"bf16": "b.safetensors"}}
    assert native.card_format("Some--Model", block) == "bf16"


@pytest.mark.parametrize("below", MALFORMED)
def test_a_malformed_entry_is_an_error(native, monkeypatch, below):
    _on_card(native, monkeypatch, CARD_32)
    block = dict(BLOCK, on_card_below=below)
    with pytest.raises(ValueError, match="on_card_below"):
        native.card_format("Some--Model", block)


def _with_files(native, monkeypatch, installed):
    monkeypatch.setattr(native, "_comfy_weights_by_dir", lambda: {"Some--Model": BLOCK})
    monkeypatch.setattr(native.folder_paths, "get_full_path",
                        lambda folder, name: f"/models/{folder}/{name}" if name in installed else None)


def test_weights_file_gives_the_file_of_the_cards_format(native, monkeypatch):
    _with_files(native, monkeypatch, {"m.safetensors", "n.safetensors"})
    _on_card(native, monkeypatch, CARD_32)
    assert native.weights_file("Some--Model") == "/models/text_encoders/n.safetensors"
    _on_card(native, monkeypatch, CARD_96)
    assert native.weights_file("Some--Model") == "/models/text_encoders/m.safetensors"


def test_a_format_the_caller_names_wins_over_the_card(native, monkeypatch):
    _with_files(native, monkeypatch, {"m.safetensors", "n.safetensors"})
    _on_card(native, monkeypatch, CARD_32)
    assert native.weights_file("Some--Model", "mxfp8") == "/models/text_encoders/m.safetensors"


def test_below_the_threshold_a_missing_small_file_is_refused_with_the_command(native, monkeypatch):
    # The file of the other format is there and does not answer in its place.
    _with_files(native, monkeypatch, {"m.safetensors"})
    _on_card(native, monkeypatch, CARD_32)
    with pytest.raises(FileNotFoundError, match=r"n\.safetensors \(nvfp4\).*convert_llm_weights\.sh"):
        native.weights_file("Some--Model")


@pytest.mark.parametrize("installed", [set(), {"n.safetensors"}])
def test_from_the_threshold_a_missing_default_file_runs_through_transformers(native, monkeypatch, installed):
    _with_files(native, monkeypatch, installed)
    _on_card(native, monkeypatch, CARD_96)
    assert native.weights_file("Some--Model") is None


# ---------------------------------------------------------------------------
# The converter.

def _converter_module():
    return load_module("convert_llm_for_comfyui_under_test",
                       DEVSERVER / "scripts" / "convert_llm_for_comfyui.py")


def _converter(monkeypatch, gib):
    module = _converter_module()
    monkeypatch.setattr(module, "_card_gib", lambda: gib)
    return module


def _nvidia_smi(monkeypatch, stdout):
    seen = {}

    def run(cmd, **kwargs):
        seen["cmd"] = cmd
        return types.SimpleNamespace(stdout=stdout)
    monkeypatch.setattr(subprocess, "run", run)
    return seen


@pytest.mark.parametrize("size", [CARD_32, CARD_96])
def test_the_converter_answers_what_the_node_answers(native, monkeypatch, size):
    _on_card(native, monkeypatch, size)
    converter = _converter(monkeypatch, size / GIB)
    for alias, block in _blocks():
        assert converter.card_format(alias, block) == native.card_format(alias, block), alias


@pytest.mark.parametrize("smi, torch_mib, expected", [
    ("32607, 498\n", 32109, "nvfp4"),   # RTX 5090, both figures as read on 2026-11-28
    ("40960, 498\n", 40462, "nvfp4"),   # nominally 40 GiB, below it as CUDA counts it
    ("41458, 498\n", 40960, "mxfp8"),   # 40 GiB as CUDA counts it
])
def test_node_and_converter_read_their_own_figures_and_agree(native, monkeypatch, smi, torch_mib, expected):
    _on_card(native, monkeypatch, torch_mib * MIB)
    _nvidia_smi(monkeypatch, smi)
    converter = _converter_module()
    assert converter._card_gib() == pytest.approx(torch_mib / 1024)
    assert converter.card_format("qwen3.8:27b", BLOCK) == native.card_format("Some--Model", BLOCK) == expected


@pytest.mark.parametrize("gib, expected", [(39.99, "nvfp4"), (40.0, "mxfp8")])
def test_the_converter_takes_the_small_format_below_the_threshold(monkeypatch, gib, expected):
    assert _converter(monkeypatch, gib).card_format("qwen3.8:27b", BLOCK) == expected


@pytest.mark.parametrize("below", MALFORMED)
def test_the_converter_ends_on_a_malformed_entry(monkeypatch, below):
    converter = _converter(monkeypatch, 31.4)
    with pytest.raises(SystemExit, match="on_card_below"):
        converter.card_format("qwen3.8:27b", dict(BLOCK, on_card_below=below))


def test_the_converter_plans_the_file_of_the_cards_format(monkeypatch, tmp_path):
    converter = _converter(monkeypatch, 31.4)
    _, target, fmt = converter.plan("qwen3.8:27b", None, str(tmp_path))
    assert fmt == "nvfp4" and target.endswith("qwen3.8_27b_nvfp4_mtp.safetensors")
    _, target, fmt = converter.plan("qwen3.8:27b", "mxfp8", str(tmp_path))
    assert fmt == "mxfp8" and target.endswith("qwen3.8_27b_mxfp8_mtp.safetensors")
    converter = _converter(monkeypatch, 95.0)
    _, target, fmt = converter.plan("qwen3.8:27b", None, str(tmp_path))
    assert fmt == "mxfp8"


def test_the_converter_reads_the_first_card_as_total_less_reserved(monkeypatch):
    seen = _nvidia_smi(monkeypatch, "32607, 498\n97887, 639\n")
    assert _converter_module()._card_gib() == pytest.approx((32607 - 498) / 1024)
    assert seen["cmd"][0] == "nvidia-smi" and "--query-gpu=memory.total,memory.reserved" in seen["cmd"]


@pytest.mark.parametrize("failure", [
    FileNotFoundError("nvidia-smi"), subprocess.CalledProcessError(9, ["nvidia-smi"])])
def test_the_converter_ends_when_nvidia_smi_gives_no_size(monkeypatch, failure):
    def run(cmd, **kwargs):
        raise failure
    monkeypatch.setattr(subprocess, "run", run)
    with pytest.raises(SystemExit, match="nvidia-smi"):
        _converter_module()._card_gib()


@pytest.mark.parametrize("stdout", ["", "32607\n", "N/A, N/A\n"])
def test_the_converter_ends_when_nvidia_smi_says_something_else(monkeypatch, stdout):
    _nvidia_smi(monkeypatch, stdout)
    with pytest.raises(SystemExit, match="nvidia-smi"):
        _converter_module()._card_gib()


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


def test_missing_defaults_lists_an_installed_model_without_the_file_for_this_card(monkeypatch, tmp_path):
    _installed(tmp_path, "qwen3.8:27b", files=("mxfp8",))
    assert _converter(monkeypatch, 31.4).missing_defaults(str(tmp_path)) == ["qwen3.8:27b"]
    assert _converter(monkeypatch, 95.0).missing_defaults(str(tmp_path)) == []


def test_missing_defaults_does_not_list_a_model_whose_file_for_this_card_is_written(monkeypatch, tmp_path):
    _installed(tmp_path, "qwen3.8:27b", files=("nvfp4",))
    assert _converter(monkeypatch, 31.4).missing_defaults(str(tmp_path)) == []


def test_missing_defaults_asks_no_card_where_nothing_is_installed(monkeypatch, tmp_path):
    module = _converter_module()

    def asked():
        raise AssertionError("the card was asked")
    monkeypatch.setattr(module, "_card_gib", asked)
    assert module.missing_defaults(str(tmp_path)) == []


# ---------------------------------------------------------------------------
# The shipped matrix.

def test_no_tier_of_the_shipped_matrix_names_qwen3_vl_32b():
    matrix = json.loads(DEFAULTS.read_text(encoding="utf-8"))
    named = [(group, tier, role) for group in ("vision_presets", "local_llm_presets")
             for tier, cell in matrix[group].items()
             for role, model in (cell.get("models", cell)).items()
             if model == "local/qwen3-vl:32b"]
    assert named == []


def test_the_32_gb_tier_reads_pictures_with_its_text_model():
    matrix = json.loads(DEFAULTS.read_text(encoding="utf-8"))
    text = matrix["local_llm_presets"]["vram_32"]["models"]
    assert matrix["vision_presets"]["vram_32"]["IMAGE_ANALYSIS_MODEL"] == text["STAGE2_INTERCEPTION_MODEL"] \
        == "local/qwen3.8:27b"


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
        listed = canvas_routes.get_vision_models().get_json()["models"]
    assert [(m["id"], m["isDefault"]) for m in listed] == [
        ("local/qwen3-vl:4b", False), ("local/qwen3.8:27b", True), ("local/qwen3.5:27b", False)]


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
    monkeypatch.setattr(canvas_routes.ModelSelector, "get_local_models", lambda self: ["qwen3:4b"])
    monkeypatch.setattr(canvas_routes, "_load_cloud_models_from_matrix", lambda: [])
    monkeypatch.setattr(local_llm_weights, "is_installed", lambda model_id: False)
    with flask.Flask(__name__).app_context():
        listed = canvas_routes.get_llm_models().get_json()["models"]
    assert [m["id"] for m in listed] == ["local/qwen3:4b"]
    # Where it runs, it is in the list as before.
    monkeypatch.setattr(local_llm_weights, "is_installed", lambda model_id: True)
    with flask.Flask(__name__).app_context():
        listed = canvas_routes.get_llm_models().get_json()["models"]
    assert [m["id"] for m in listed if m["isDefault"]] == ["local/qwen3.8:27b"]


# ---------------------------------------------------------------------------
# The DevServer: what runs here is what is offered.

@pytest.fixture
def installation(tmp_path, monkeypatch):
    import config
    from my_app.services import local_llm_weights
    monkeypatch.setattr(config, "COMFYUI_BASE_PATH", str(tmp_path))
    return tmp_path, local_llm_weights


def _card(monkeypatch, weights, gib):
    monkeypatch.setattr(weights, "_card_gib", lambda: gib)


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


def test_below_the_threshold_a_model_runs_and_is_listed_only_with_its_file(installation, monkeypatch):
    root, w = installation
    _card(monkeypatch, w, 31.4)
    _snapshot(root, w, "qwen3.8:27b")
    assert w.snapshot_is_whole("qwen3.8:27b") and not w.is_installed("qwen3.8:27b")
    assert "qwen3.8:27b" not in w.installed_aliases()
    assert "qwen3.8:27b" not in _listed(w)
    assert "qwen3.8:27b" not in {m["id"] for m in w.chat_models() + w.vision_models()}
    assert "convert_llm_weights.sh" in w.why_not_installed("qwen3.8:27b")
    # The file of the larger format does not count on this card.
    _comfy_file(root, w, "qwen3.8:27b", "mxfp8")
    assert not w.is_installed("qwen3.8:27b")
    _comfy_file(root, w, "qwen3.8:27b", "nvfp4")
    assert w.is_installed("qwen3.8:27b") and "qwen3.8:27b" in w.installed_aliases()
    assert _listed(w)["qwen3.8:27b"]["available"] is True


def test_from_the_threshold_the_snapshot_is_enough(installation, monkeypatch):
    root, w = installation
    _card(monkeypatch, w, 94.97)
    _snapshot(root, w, "qwen3.8:27b")
    assert w.required_comfy_file("qwen3.8:27b") is None
    assert w.is_installed("qwen3.8:27b") and _listed(w)["qwen3.8:27b"]["available"] is True


def test_while_the_card_is_unknown_the_snapshot_decides(installation, monkeypatch):
    root, w = installation
    _card(monkeypatch, w, None)
    assert w.required_comfy_file("qwen3.8:27b") is None
    assert not w.is_installed("qwen3.8:27b")
    _snapshot(root, w, "qwen3.8:27b")
    assert w.is_installed("qwen3.8:27b")


def test_at_the_threshold_the_snapshot_is_enough(installation, monkeypatch):
    root, w = installation
    _card(monkeypatch, w, 40.0)
    _snapshot(root, w, "qwen3.8:27b")
    assert w.is_installed("qwen3.8:27b")
    _card(monkeypatch, w, 39.99)
    assert not w.is_installed("qwen3.8:27b")


def test_the_file_counts_in_every_folder_the_node_finds_it_in(installation, monkeypatch):
    root, w = installation
    _card(monkeypatch, w, 31.4)
    _snapshot(root, w, "qwen3.8:27b")
    clip = root / "models" / "clip"
    clip.mkdir(parents=True)
    (clip / w.entry("qwen3.8:27b")["comfy_weights"]["files"]["nvfp4"]).write_bytes(b"x")
    assert w.is_installed("qwen3.8:27b")


def test_a_malformed_row_leaves_the_other_rows_standing(installation, monkeypatch, caplog):
    root, w = installation
    _card(monkeypatch, w, 31.4)
    _snapshot(root, w, "qwen3.8:27b")
    _snapshot(root, w, "qwen3:4b")
    row = w.entry("qwen3.8:27b")
    broken = dict(row, comfy_weights=dict(row["comfy_weights"], on_card_below={"gib": 40}))
    monkeypatch.setitem(w.models(), "qwen3.8:27b", broken)
    monkeypatch.setattr(w, "_said", set())
    assert not w.is_installed("qwen3.8:27b")
    assert "qwen3:4b" in w.installed_aliases() and "qwen3.8:27b" not in w.installed_aliases()
    assert "qwen3.8:27b" not in _listed(w) and "qwen3:4b" in _listed(w)
    assert "on_card_below" in caplog.text


def test_the_operator_is_told_both_steps_and_the_surface_neither(installation, monkeypatch, caplog):
    root, w = installation
    _card(monkeypatch, w, 31.4)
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
    # A model the card needs no file for keeps its Download entry in the sentence.
    assert "Download entry" in w.why_not_installed("qwen3-vl:8b")


def test_the_installer_names_the_missing_file_once(installation, monkeypatch, capsys):
    root, w = installation
    from my_app.services import local_llm_install
    _card(monkeypatch, w, 31.4)
    _snapshot(root, w, "qwen3.8:27b")
    local_llm_install._say_conversion("qwen3.8:27b")
    line = capsys.readouterr().out
    assert line.count("qwen3.8:27b") == 1
    assert "convert_llm_weights.sh" in line


def test_the_devserver_reads_the_card_once_and_holds_a_failure(monkeypatch):
    from my_app.services import local_llm_weights as w
    monkeypatch.setattr(w, "_card_gib", REAL_CARD_GIB)
    monkeypatch.setattr(w, "_card_reading", None)
    monkeypatch.setattr(w, "_card_failed_until", 0.0)
    monkeypatch.setattr(w, "_said", set())
    asked = []

    def unreadable():
        asked.append("x")
        raise RuntimeError("nvidia-smi gave no memory size of the card (FileNotFoundError)")
    monkeypatch.setattr(w, "_weights_by_card", lambda: types.SimpleNamespace(card_gib=unreadable))
    assert w._card_gib() is None and w._card_gib() is None and len(asked) == 1
    monkeypatch.setattr(w, "_card_failed_until", 0.0)

    def readable():
        asked.append("y")
        return 31.36
    monkeypatch.setattr(w, "_weights_by_card", lambda: types.SimpleNamespace(card_gib=readable))
    assert w._card_gib() == 31.36 and w._card_gib() == 31.36 and asked == ["x", "y"]


def test_the_devserver_and_the_converter_read_one_figure(monkeypatch):
    from my_app.services import local_llm_weights as w
    monkeypatch.setattr(w, "_card_gib", REAL_CARD_GIB)
    monkeypatch.setattr(w, "_card_reading", None)
    monkeypatch.setattr(w, "_card_failed_until", 0.0)
    _nvidia_smi(monkeypatch, "32607, 498\n")
    assert w._card_gib() == _converter_module()._card_gib() == pytest.approx((32607 - 498) / 1024)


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


def test_the_install_route_refuses_a_download_that_would_not_run(installation, monkeypatch):
    import flask
    root, w = installation
    from my_app.routes import chat_routes
    from my_app.services import local_llm_install
    _card(monkeypatch, w, 31.4)

    def no_download(self, alias):
        raise AssertionError("the route started a download")
        yield
    monkeypatch.setattr(local_llm_install.LocalLLMInstaller, "install", no_download)
    app = flask.Flask(__name__)
    with app.test_request_context(json={"alias": "local/qwen3.8:27b"}):
        body = "".join(c.decode() if isinstance(c, bytes) else c
                       for c in chat_routes.chat_install().response)
    event = json.loads(body.split("data: ", 1)[1])
    assert event["type"] == "error" and "download alone" in event["message"]
    assert str(root) not in event["message"] and ".sh" not in event["message"]


def test_a_name_of_the_table_is_resolved_as_a_local_model(monkeypatch):
    from my_app.routes import chat_routes, settings_routes
    monkeypatch.setattr(chat_routes, "list_chat_models", lambda: ([], False, {}))
    monkeypatch.setattr(chat_routes, "_cloud_routes", lambda matrix, active=None: (
        ["somecloud"], {"qwen3.8:27b": {"somecloud": "vendor/qwen3.8-27b"}}))
    world = settings_routes._model_world()
    assert "qwen3.8:27b" in world["local"]
    assert settings_routes.resolve_role_model("local/qwen3.8:27b", world) == "local/qwen3.8:27b"
    assert settings_routes.resolve_role_model("qwen3.8:27b", world) == "qwen3.8:27b"


def test_a_download_that_would_not_run_is_not_offered(installation, monkeypatch):
    root, w = installation
    _card(monkeypatch, w, 31.4)
    listed = _listed(w)
    assert "qwen3.8:27b" not in listed
    # A model the card needs no file for stays offered for download.
    assert listed["qwen3-vl:8b"]["available"] is False and listed["qwen3-vl:8b"]["installable"] is True
    _comfy_file(root, w, "qwen3.8:27b", "nvfp4")
    row = _listed(w)["qwen3.8:27b"]
    assert row["available"] is False and row["installable"] is True


def test_the_installer_does_not_download_a_whole_snapshot_again(installation, monkeypatch):
    root, w = installation
    from my_app.services.local_llm_install import get_local_llm_installer
    _card(monkeypatch, w, 31.4)
    _snapshot(root, w, "qwen3.8:27b")
    check = get_local_llm_installer().precheck("qwen3.8:27b")
    assert check["ok"] is False and "already installed" in check["reason"]


def test_node_converter_and_devserver_read_one_rule(native):
    from my_app.services import local_llm_weights
    shared = DEVSERVER.parent / "comfyui_nodes" / "ai4artsed_comfyui" / "_weights_by_card.py"
    assert local_llm_weights.WEIGHTS_BY_CARD == shared
    assert Path(_converter_module().WEIGHTS_BY_CARD).resolve() == shared.resolve()
    assert Path(native._weights_by_card.__file__).resolve() == shared.resolve()
