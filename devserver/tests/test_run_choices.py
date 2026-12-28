"""What the model chip of the Flow offers and what a run is handed for it
(2026-12-24; services/run_choices.py, lab/output_limits.py)."""
import json
import sqlite3
from pathlib import Path

import pytest

from my_app.lab import models as M
from my_app.lab import output_limits
from my_app.routes import schema_pipeline_routes as R
from my_app.services import run_choices
from my_app.services.generation_abort import (
    CURRENT_OUTPUT_CONFIG, CURRENT_RUN_VARIANT, current_workload,
)
from my_app.services.safety_gate import (CHECKPOINT_BEFORE_MODEL, CHECKPOINT_INTAKE, Verdict)
from test_song_path_gate import _client, _events, _parameters_at_the_router, _Recorder

SCHEMAS = Path(__file__).resolve().parents[1] / "schemas"
FREE = {"image": "2k", "video": "720p", "seconds": True}


def _config(name):
    return json.loads((SCHEMAS / "configs" / "output" / f"{name}.json").read_text(encoding="utf-8"))


OFFERING = {path.stem: _config(path.stem) for path in sorted((SCHEMAS / "configs" / "output").glob("*.json"))
            if "choices" in _config(path.stem)["meta"]}


def _chunk(config):
    path = SCHEMAS / "chunks" / f"{config['parameters']['OUTPUT_CHUNK']}.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None


def _params(name, **asked):
    return run_choices.params_of(OFFERING[name]["meta"], run_choices.within(asked, FREE))


def test_the_models_that_offer_a_choice():
    assert set(OFFERING) == {
        "sd35_large", "sd35_large_turbo", "commoncanvas_xl_c", "flux2", "flux3", "flux3_multi",
        "wan22_t2v_video_fast", "wan22_i2v_video", "ltx_video", "stableaudio_open", "heartmula_standard"}


@pytest.mark.parametrize("name", OFFERING)
def test_the_default_step_is_what_the_model_does_unasked(name):
    """The surface sends nothing for a default, and the chunk then makes this."""
    choices, chunk = OFFERING[name]["meta"]["choices"], _chunk(OFFERING[name])
    for choice in ("ratio", "size", "seconds"):
        step = (choices.get(choice) or {}).get("default")
        assert step is None or step in choices[choice]["steps"]
    if chunk is None:
        length = choices["seconds"]
        if length["default"] is not None:
            assert OFFERING[name]["parameters"][length["param"]] == length["default"] * length["per_second"]
        return
    mapped = chunk["input_mappings"]
    if choices["ratio"]["default"] is not None:
        assert run_choices.dimensions(choices, choices["ratio"]["default"], choices["size"]["default"]) == (
            mapped["width"]["default"], mapped["height"]["default"])
    if "seconds" in choices:
        length = choices["seconds"]
        assert length["per_second"] == mapped["fps"]["default"]
        assert _params(name, seconds=length["default"]) == {length["param"]: mapped[length["param"]]["default"]}


@pytest.mark.parametrize("name", [n for n in OFFERING if "ratio" in OFFERING[n]["meta"]["choices"]])
def test_every_shape_and_size_reaches_the_workflow(name):
    choices, chunk = OFFERING[name]["meta"]["choices"], _chunk(OFFERING[name])
    grid = choices.get("grid", 16)
    for size in choices["size"]["steps"]:
        for ratio in choices["ratio"]["steps"]:
            params = _params(name, aspect_ratio=ratio, size=size)
            width, height = params["width"], params["height"]
            across, down = map(int, ratio.split(":"))
            assert width % grid == height % grid == 0
            assert width * height <= run_choices.EDGE[size] ** 2
            assert width / height == pytest.approx(across / down, rel=0.04), (ratio, size, width, height)
            assert run_choices.dimensions(choices, f"{down}:{across}", size) == (height, width)
            assert set(params) <= set(chunk["input_mappings"])


def test_the_shapes():
    def dims(name, ratio, size):
        return run_choices.dimensions(OFFERING[name]["meta"]["choices"], ratio, size)
    assert [dims("sd35_large", r, "1k") for r in ("21:9", "16:9", "3:2", "4:3", "1:1", "9:21")] == [
        (1536, 640), (1344, 768), (1216, 832), (1152, 896), (1024, 1024), (640, 1536)]
    assert [dims("flux2", "16:9", s) for s in ("1k", "1.5k", "2k")] == [
        (1360, 768), (2048, 1152), (2720, 1536)]
    assert dims("wan22_t2v_video_fast", "9:16", "720p") == (720, 1280)
    assert dims("ltx_video", "16:9", "720p") == (1280, 704)


def test_a_run_that_names_nothing_is_handed_nothing():
    assert _params("flux2") == _params("flux2", aspect_ratio=None, size="", seconds=None) == {}


@pytest.mark.parametrize("name, asked", [
    ("wan22_t2v_video_fast", {"aspect_ratio": "1:1"}), ("sd35_large", {"size": "2k"}),
    ("flux2", {"seconds": 10}), ("ltx_video", {"seconds": 20}),
    ("wan22_t2v_video_fast", {"size": "720p", "seconds": 20}), ("flux3_multi", {"size": "1k"}),
    ("flux2", {"aspect_ratio": "5:1"}), ("flux2", {"size": ["2k"]})])
def test_a_value_the_model_has_no_step_for_is_refused(name, asked):
    with pytest.raises(run_choices.NotOffered):
        _params(name, **asked)


def test_the_course_leaders_limits_hold():
    asked = {"aspect_ratio": "16:9", "size": "2k", "seconds": 10}
    assert run_choices.within(asked, {"image": "1.5k", "video": "480p", "seconds": True}) == {
        "ratio": "16:9", "size": "1.5k", "seconds": 10}
    assert run_choices.within({"size": "720p", "seconds": 5}, output_limits.DEFAULT) == {"size": "480p"}
    assert run_choices.within({"size": "1k"}, output_limits.DEFAULT) == {"size": "1k"}


def test_what_the_surface_is_told():
    assert run_choices.offered(OFFERING["heartmula_standard"]["meta"]) == {
        "seconds": {"steps": [30, 60, 120, 240], "default": 60, "longest": True}}
    assert run_choices.offered(OFFERING["flux3_multi"]["meta"])["ratio"]["default"] is None
    assert run_choices.offered({}) is run_choices.offered(None) is None


def test_the_gate_times_a_size_apart():
    from my_app.services.gpu_gate import estimate_workload_vram_mb
    config, variant = CURRENT_OUTPUT_CONFIG.set("flux2"), CURRENT_RUN_VARIANT.set(
        run_choices.variant_of({"ratio": "1:1", "size": "2k"}))
    try:
        assert current_workload() == "flux2 @ 2k"
        assert estimate_workload_vram_mb(workload=current_workload()) == estimate_workload_vram_mb(workload="flux2")
        CURRENT_OUTPUT_CONFIG.set("")
        assert current_workload() == ""
    finally:
        CURRENT_RUN_VARIANT.reset(variant)
        CURRENT_OUTPUT_CONFIG.reset(config)


@pytest.mark.parametrize("limits, stored", [
    (output_limits.DEFAULT, output_limits.DEFAULT_STORED),
    ({"image": "1k", "video": "720p", "seconds": True}, "1k,720p,seconds")])
def test_a_setting_is_stored_and_read(limits, stored):
    assert output_limits.is_limits(limits)
    assert output_limits.stored_as(limits) == stored
    assert output_limits.limits_of(stored) == limits
    assert output_limits.limits_of(None) == output_limits.DEFAULT


def test_every_setting_fits_the_column():
    longest = max(output_limits.stored_as({"image": i, "video": v, "seconds": True})
                  for i in output_limits.IMAGE_SIZES for v in output_limits.VIDEO_SIZES)
    assert len(longest) <= M.User.__table__.c.output_limits.type.length


def test_an_older_file_gets_the_column(tmp_path, monkeypatch):
    from sqlalchemy import create_engine

    from my_app.lab import db as lab_db

    path = tmp_path / "old.sqlite"
    with sqlite3.connect(path) as con:
        con.executescript("CREATE TABLE users (id INTEGER PRIMARY KEY);"
                          "INSERT INTO users (id) VALUES (1);")
    monkeypatch.setattr(lab_db, "engine", create_engine(f"sqlite:///{path}"))
    lab_db._ensure_columns(lab_db._LATER_COLUMNS)
    with sqlite3.connect(path) as con:
        assert con.execute("SELECT output_limits FROM users").fetchall() == [(output_limits.DEFAULT_STORED,)]


# --- From the request to the chunk ---------------------------------------------

GENERATION = "/api/schema/pipeline/generation"
DEVICE = "test-choices"


@pytest.fixture
def ask(monkeypatch):
    """A run of the Flow with the checks as stand-ins that pass, the real stage 4,
    and what the chunk is handed; `ask.limits` is the course leader's setting."""
    from my_app.lab import runtime_state
    R.init_schema_engine()

    async def translate(text, pipeline_executor, **kw):
        return text

    monkeypatch.setattr(R, "check_intake_texts",
                        lambda fields, *, level: Verdict(True, CHECKPOINT_INTAKE, level))
    monkeypatch.setattr(R, "check_before_model",
                        lambda texts, *, level, **kw: Verdict(True, CHECKPOINT_BEFORE_MODEL, level))
    monkeypatch.setattr(R, "_translate_for_model", translate)
    monkeypatch.setattr(R, "get_recorder", lambda **kw: _Recorder())
    monkeypatch.setattr(R, "resolve_safety_level", lambda: "youth")
    handed = _parameters_at_the_router(monkeypatch)
    client = _client()

    class Snapshot:
        def output_limits(self, account_id, course_id):
            return ask.limits

        def __getattr__(self, name):
            return getattr(real, name)

    real = runtime_state.current()
    monkeypatch.setattr(runtime_state, "current", Snapshot)

    def ask(output_config, **query):
        handed.clear()
        response = client.get(GENERATION, query_string={
            "prompt": "a house in a landscape", "output_config": output_config, "device_id": DEVICE,
            "enable_streaming": "true", **query})
        response.get_data()
        return response, [dict(p) for p in handed]

    ask.limits = dict(FREE)
    yield ask
    R._active_generations.pop(DEVICE, None)


@pytest.mark.parametrize("config, query, reaches", [
    ("flux2", {"aspect_ratio": "16:9", "size": "2k"}, {"width": 2720, "height": 1536}),
    ("flux2", {"size": "1.5k"}, {"width": 1536, "height": 1536}),
    ("wan22_t2v_video_fast", {"seconds": 5}, {"frames": 81}),
    ("wan22_t2v_video_fast", {"seconds": 20}, {"frames": 321, "timeout": None}),
    ("ltx_video", {"aspect_ratio": "9:16", "size": "720p", "seconds": 10},
     {"width": 704, "height": 1280, "frames": 241}),
    ("stableaudio_open", {"seconds": 20}, {"chosen_seconds": 20}),
    ("heartmula_standard", {"seconds": 120, "secondary_text": "folk"}, {"max_audio_length_ms": 120000}),
])
def test_a_chosen_value_reaches_the_chunk(ask, config, query, reaches):
    response, handed = ask(config, **query)
    assert len(handed) == 1, _events(response)
    assert {k: handed[0].get(k) for k in reaches} == reaches


def test_a_run_without_a_choice_is_handed_no_size(ask):
    _response, handed = ask("flux2")
    assert len(handed) == 1 and not {"width", "height", "timeout"} & set(handed[0])


def test_the_limits_are_kept_by_the_server(ask):
    """A window that still shows more than the course leader allows by now."""
    ask.limits = dict(output_limits.DEFAULT)
    _response, handed = ask("wan22_t2v_video_fast", aspect_ratio="9:16", size="720p", seconds=5)
    assert (handed[0]["width"], handed[0]["height"]) == (480, 832) and "frames" not in handed[0]


def test_a_value_without_a_step_is_refused(ask):
    response, handed = ask("wan22_t2v_video_fast", aspect_ratio="21:9")
    assert response.status_code == 400 and not handed
    assert "wan22_t2v_video_fast" in response.get_json()["error"]


def test_the_chosen_ratio_is_in_the_workflow_of_flux3_multi():
    from schemas.engine.backend_router import BackendRouter
    chunk = _chunk(OFFERING["flux3_multi"])

    def made(params):
        workflow, _seed = BackendRouter._apply_input_mappings(
            None, json.loads(json.dumps(chunk["workflow"])), chunk["input_mappings"], {"prompt": "x", **params})
        return workflow

    assert made({})["3"]["inputs"]["latent_image"] == ["201", 2]
    workflow = made(_params("flux3_multi", aspect_ratio="16:9"))
    assert workflow["3"]["inputs"]["latent_image"] == ["210", 0]
    assert workflow["210"]["inputs"] == {"width": 1360, "height": 768, "batch_size": 1}
