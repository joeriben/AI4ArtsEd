#!/usr/bin/env python3
"""A picture connected to a Canvas generation node reaches its model.

The board let a picture be connected to a generation node from the day it had an
Image Input node, and the executor counted the connection as a text that had not
arrived: the node waited, and the run ended as a success without it. Since
2026-12-19 the node hands its pictures to the model by the names the model's
chunk reads them by. FLUX 3 Image Klein gets the prompt its adaption writes from
the pictures, as in the Flow.

Stage 4, the adaption and the check are stubbed; under test is what each is
handed, and what a connection that does not fit says.
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import config
import my_app.routes.schema_pipeline_routes as spr
from my_app.routes.canvas_routes import _load_config_summaries
from my_app.services import canvas_executor
from my_app.services.canvas_executor import CanvasWorkflowExecutor
from my_app.services.safety_gate import CHECKPOINT_BEFORE_MODEL, Verdict
from my_app.utils import media_ref
from schemas.engine.multi_image_params import picture_inputs

CHUNK_OF = {
    "flux3_multi": "output_image_flux3_multi",
    "flux3": "output_image_flux3",
    "wan22_i2v_video": "output_video_wan22_i2v",
}


class _Recorder:
    def __init__(self):
        self.saved = []

    def save_entity(self, **kw):
        self.saved.append(kw)

    def save_image_from_url(self, **kw):
        pass


@pytest.fixture
def uploads(tmp_path, monkeypatch):
    folder = tmp_path / "uploads_tmp"
    folder.mkdir()
    for name in ("cat.png", "dog.png"):
        (folder / name).write_bytes(b"a picture")
    monkeypatch.setattr(config, "UPLOADS_TMP_DIR", folder)
    return folder


@pytest.fixture
def stages(monkeypatch, tmp_path):
    seen = {"adaption": [], "checks": [], "stage4": [], "order": [], "answer": None}

    def adaption(data, level, client_gone=None, pictures=None):
        seen["order"].append("adaption")
        seen["adaption"].append({**data, "level": level, "pictures": pictures})
        return seen["answer"] or ({"success": True, "optimized_prompt": "written from the pictures",
                                   "model": "local/writer"}, 200)

    def check(texts, *, level, originals=(), images=(), translation_instruction=None):
        seen["order"].append("check")
        seen["checks"].append({"texts": dict(texts), "images": images})
        return Verdict(True, CHECKPOINT_BEFORE_MODEL, level)

    async def stage4(**kw):
        seen["order"].append("stage4")
        seen["stage4"].append(kw)
        kind = "video" if "video" in kw["output_config"] else "image"
        return {"success": True, "model_meta": None,
                "media_output": {"media_type": kind, "url": f"/api/media/{kind}/{kw['run_id']}/0",
                                 "seed": 7 if kw["seed"] is None else kw["seed"]}}

    made = tmp_path / "made.png"
    made.write_bytes(b"a picture of this run")
    real = media_ref.resolve_media_ref
    monkeypatch.setattr(media_ref, "resolve_media_ref", lambda ref, **kw: (
        made if str(ref).startswith("/api/media/image/") else real(ref, **kw)))
    monkeypatch.setattr(canvas_executor, "check_before_model", check)
    monkeypatch.setattr(canvas_executor, "run_llm_steps", lambda chunk, prompt: {})
    monkeypatch.setattr(canvas_executor, "_output_chunk", CHUNK_OF.get)
    monkeypatch.setattr(spr, "_load_adaption_chunk",
                        lambda config_id: "adaption_image_flux3" if config_id == "flux3_multi" else None)
    monkeypatch.setattr(spr, "_run_optimize_prompt", adaption)
    monkeypatch.setattr(spr, "execute_stage4_generation_only", stage4)
    seen["made"] = str(made)
    return seen


def _picture(node_id, path):
    return {"id": node_id, "type": "image_input",
            "imageData": {"image_id": node_id, "image_path": str(path)}}


def _run(config_id, sources, *more, edges=(), level="adult"):
    nodes = [{"id": "in", "type": "input", "promptText": "make it night"},
             {"id": "gen", "type": "generation", "configId": config_id},
             {"id": "col", "type": "collector"}, *more]
    connections = [{"sourceId": s, "targetId": "gen", "label": label} for s, label in sources]
    connections += [{"sourceId": "gen", "targetId": "col"}, *edges]
    ex = CanvasWorkflowExecutor(nodes, connections, _Recorder(), "run_test", None, safety_level=level)
    list(ex.execute_with_events())
    return ex


def test_the_picture_and_the_prompt_written_from_it_reach_the_model(stages, uploads):
    ex = _run("flux3_multi", [("in", "input-1"), ("pic", "input-1")],
              _picture("pic", uploads / "cat.png"))
    cat = {"input_image1": str(uploads / "cat.png")}
    assert stages["order"] == ["adaption", "check", "stage4"]
    [asked] = stages["adaption"]
    assert (asked["input_text"], asked["output_config"], asked["pictures"], asked["level"]) == (
        "make it night", "flux3_multi", cat, "adult")
    [check] = stages["checks"]
    assert check["images"] == cat
    assert check["texts"]["prompt"] == "written from the pictures"
    [made] = stages["stage4"]
    assert made["prompt"] == "written from the pictures"
    assert made["multi_images"] == cat and made["input_image"] is None
    assert ex.get_result()["success"] is True
    # The card's back and the run's record say what the model was told.
    assert ex.card_meta["gen"]["prompt"] == "written from the pictures"
    assert [e["content"] for e in ex.recorder.saved if e["node_type"] == "model_adaption"] == [
        "written from the pictures"]


def test_the_pictures_are_numbered_as_they_were_connected(stages, uploads):
    _run("flux3_multi", [("dog", "input-2"), ("in", "input-1"), ("cat", "input-2")],
         _picture("cat", uploads / "cat.png"), _picture("dog", uploads / "dog.png"))
    assert stages["stage4"][0]["multi_images"] == {
        "input_image1": str(uploads / "dog.png"), "input_image2": str(uploads / "cat.png")}


def test_a_picture_of_this_run_is_the_next_ones_picture(stages, uploads):
    ex = _run("flux3_multi", [("in", "input-1"), ("first", "input-2")],
              {"id": "first", "type": "generation", "configId": "flux3"},
              edges=[{"sourceId": "in", "targetId": "first", "label": "input-1"}])
    first, second = stages["stage4"]
    assert first["output_config"] == "flux3" and first["multi_images"] is None
    assert second["multi_images"] == {"input_image1": stages["made"]}
    assert ex.get_result()["success"] is True


@pytest.mark.parametrize("seeds, made_with", [([42, 42, 42], [42, 43, 44]), ([42, 50, 42], [42, 50, 43])])
def test_no_step_of_a_chain_runs_on_a_seed_its_picture_was_made_with(stages, uploads, seeds, made_with):
    """The noise a picture was made from brings that picture back."""
    chain = ["first", "second", "gen"]
    _run("flux3_multi", [("in", "input-1"), ("second", "input-2")],
         {"id": "first", "type": "generation", "configId": "flux3"},
         {"id": "second", "type": "generation", "configId": "flux3_multi"},
         *({"id": f"seed_{n}", "type": "seed", "seedValue": v} for n, v in zip(chain, seeds)),
         edges=[{"sourceId": "in", "targetId": "first"}, {"sourceId": "in", "targetId": "second"},
                {"sourceId": "first", "targetId": "second"},
                *({"sourceId": f"seed_{n}", "targetId": n} for n in chain)])
    assert [kw["seed"] for kw in stages["stage4"]] == made_with


def test_a_seed_beside_an_uploaded_picture_is_the_one_that_was_set(stages, uploads):
    _run("flux3_multi", [("in", "input-1"), ("pic", "input-2"), ("seed", "params")],
         _picture("pic", uploads / "cat.png"), {"id": "seed", "type": "seed", "seedValue": 42})
    assert stages["stage4"][0]["seed"] == 42


def test_a_model_that_reads_one_picture_gets_it_with_the_text_as_wired(stages, uploads):
    _run("wan22_i2v_video", [("in", "input-1"), ("pic", "input-2")],
         _picture("pic", uploads / "cat.png"))
    assert stages["adaption"] == []
    [made] = stages["stage4"]
    assert made["input_image"] == str(uploads / "cat.png") and made["multi_images"] is None
    assert made["prompt"] == "make it night" and made["secondary_text"] is None


def test_a_text_that_comes_round_again_meets_the_same_picture(stages, uploads):
    ex = _run("flux3_multi", [("pic", "input-1"), ("in", "input-2")],
              _picture("pic", uploads / "cat.png"))
    ex._execute_generation(ex.node_map["gen"], "gen", "make it snow", "input-2", "in")
    assert [a["input_text"] for a in stages["adaption"]] == ["make it night", "make it snow"]
    assert stages["adaption"][1]["pictures"] == {"input_image1": str(uploads / "cat.png")}


@pytest.mark.parametrize("config_id, sources, says", [
    ("flux3", ["in", "pic"], "flux3 reads no picture"),
    ("flux3_multi", ["in"], "none is connected"),
    ("wan22_i2v_video", ["in", "pic", "pic2"], "at most 1 of the 2"),
    ("flux3_multi", ["pic"], "a picture is connected and no text"),
])
def test_a_connection_that_does_not_fit_says_so(stages, uploads, config_id, sources, says):
    ex = _run(config_id, [(s, "input-1") for s in sources],
              _picture("pic", uploads / "cat.png"), _picture("pic2", uploads / "dog.png"))
    assert stages["stage4"] == [] and stages["adaption"] == []
    assert says in ex.results["gen"]["error"]
    assert ex.get_result()["success"] is False


def test_a_video_is_no_picture(stages, uploads):
    ex = _run("flux3_multi", [("in", "input-1"), ("film", "input-2")],
              _picture("pic", uploads / "cat.png"),
              {"id": "film", "type": "generation", "configId": "wan22_i2v_video"},
              edges=[{"sourceId": "in", "targetId": "film"}, {"sourceId": "pic", "targetId": "film"}])
    assert "film delivers video" in ex.results["gen"]["error"]


def test_a_board_names_no_other_file_of_the_server(stages, uploads, tmp_path):
    elsewhere = tmp_path / "private.png"
    elsewhere.write_bytes(b"not uploaded")
    ex = _run("flux3_multi", [("in", "input-1"), ("pic", "input-2")], _picture("pic", elsewhere))
    assert stages["adaption"] == [] and stages["stage4"] == []
    assert "not an uploaded one" in ex.results["gen"]["error"]


def test_a_failed_adaption_ends_the_node_with_its_cause(stages, uploads):
    block = {"checkpoint": "result", "field": "optimized_prompt", "reason_key": "x", "reason": "withheld"}
    stages["answer"] = ({"success": False, "error": "withheld", "safety_block": block}, 403)
    ex = _run("flux3_multi", [("in", "input-1"), ("pic", "input-2")],
              _picture("pic", uploads / "cat.png"))
    assert stages["stage4"] == []
    assert ex.results["gen"]["error"] == "withheld"
    assert ex.get_result()["errors"][0]["safety_block"] == block


def test_the_chunks_say_which_pictures_they_read():
    assert picture_inputs("output_image_flux3_multi") == tuple(f"input_image{n}" for n in range(1, 11))
    assert picture_inputs("output_video_wan22_i2v") == ("input_image",)
    assert picture_inputs("output_3d_hunyuan3d") == ("input_image",)   # a Python chunk
    assert picture_inputs("output_image_flux3") == ()
    assert picture_inputs("no_such_chunk") == picture_inputs(None) == ()


def test_the_window_offers_one_model_for_pictures_from_pictures():
    configs = _load_config_summaries("output")
    both = [c for c in configs if c["pictures"] and c["mediaType"] == "image"]
    assert len(both) > 1   # the others stay in the list, for the boards that name them
    assert [c["id"] for c in both if c["offered"]] == ["flux3_multi"]
    assert all(c["offered"] for c in configs if not c["pictures"])
