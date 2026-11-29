"""The multi-image configs take their pictures as input_image1..N, as many as
their chunk names, and the run record says which ones went in (#174).

Flow's run of 2026-11-28 laid five pictures on the board before Qwen 2511
Multi. Three went to the model as input_image1..3; the reading named all five
in the prompt, and the adaption wrote "fuse these five images". The record of
that run said only `had_input_image: true`. What holds now:
- each chunk's limit is the input_imageN it maps: qwen_2511_multi three,
  flux3_multi ten (and its adaption chunk ten);
- a run that carries more than that is refused by the router, before any graph
  is built, with the limit in the error;
- every picture within the limit reaches its LoadImage node, and a picture
  that cannot be handed to ComfyUI ends the run with its cause;
- the recorder keeps the pictures a generation took in, input by input.

No ComfyUI is asked: the WS client and the ComfyUI manager are stand-ins.

Run: python3 -m pytest devserver/tests/test_multi_image_limits.py -q
"""

import asyncio
import json
import sys
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pytest

from schemas.engine.multi_image_params import (
    MULTI_IMAGE_KEYS,
    images_past_the_limit,
    input_pictures_record,
    multi_image_inputs,
)

ROOT = Path(__file__).resolve().parent.parent
CHUNKS = ROOT / "schemas" / "chunks"
LIMITS = {
    "output_image_qwen_2511_multi": 3,
    "output_image_flux3_multi": 10,
    "adaption_image_flux3_upsampler": 10,
}


def _mappings(name):
    return json.loads((CHUNKS / f"{name}.json").read_text(encoding="utf-8"))["input_mappings"]


def _carried(count):
    return {f"input_image{n}": f"/tmp/{n}.png" for n in range(1, count + 1)}


@pytest.mark.parametrize("name,limit", LIMITS.items())
def test_the_limit_is_the_inputs_the_chunk_maps(name, limit):
    assert multi_image_inputs(_mappings(name)) == MULTI_IMAGE_KEYS[:limit]
    meta = json.loads((CHUNKS / f"{name}.json").read_text(encoding="utf-8")).get("meta") or {}
    if "max_images" in meta:
        assert meta["max_images"] == limit


@pytest.mark.parametrize("name,limit", LIMITS.items())
def test_up_to_the_limit_nothing_is_past_it(name, limit):
    for count in range(1, limit + 1):
        assert images_past_the_limit(_mappings(name), _carried(count)) == []


def test_a_fourth_and_fifth_picture_are_past_qwen_multi():
    assert images_past_the_limit(_mappings("output_image_qwen_2511_multi"), _carried(5)) == [
        "input_image4", "input_image5"]


def test_a_chunk_without_multi_image_inputs_has_no_limit_to_hold():
    assert images_past_the_limit({"prompt": {}, "input_image": {}}, _carried(3)) == []


def test_the_record_names_every_picture_in_input_order():
    assert input_pictures_record(None, {"input_image2": "b.png", "input_image1": "a.png"}) == [
        {"key": "input_image1", "ref": "a.png"},
        {"key": "input_image2", "ref": "b.png"},
    ]
    assert input_pictures_record("/api/media/image/run_1", None) == [
        {"key": "input_image", "ref": "/api/media/image/run_1"}]
    assert input_pictures_record(None, {}) == []


def test_the_recorder_keeps_the_pictures(tmp_path):
    from my_app.services.pipeline_recorder import (
        INPUT_PICTURES_KEY, get_recorder, load_recorder)
    recorder = get_recorder(run_id="run_pictures", config_name="qwen_2511_multi",
                            safety_level="kids", device_id="dev_2026-11-28", base_path=tmp_path)
    recorder.record_input_image(True)
    recorder.record_input_pictures(input_pictures_record(None, _carried(3)))
    # A later generation of the run without pictures leaves the list standing.
    recorder.record_input_pictures(input_pictures_record(None, None))
    kept = load_recorder("run_pictures", base_path=tmp_path).metadata
    assert kept["had_input_image"] is True
    assert [p["key"] for p in kept[INPUT_PICTURES_KEY]] == [
        "input_image1", "input_image2", "input_image3"]
    assert kept[INPUT_PICTURES_KEY][2]["ref"] == "/tmp/3.png"


@pytest.fixture
def router(monkeypatch, tmp_path):
    """The BackendRouter with a stand-in ComfyUI: it takes uploads, and the
    graph is kept at its last step before the submission, where the second
    availability check answers no."""
    from my_app.services import comfyui_ws_client, legacy_workflow_service
    from schemas.engine.backend_router import BackendRouter
    kept, uploaded = [], []
    replace = legacy_workflow_service.replace_llm_models

    def keep(workflow):
        kept.append(workflow)
        return replace(workflow)

    answers = iter([True])

    async def available():
        return next(answers, False)

    refuse = set()

    class Client:
        async def upload_image(self, data, name):
            if name in refuse:
                raise ConnectionError("upload refused")
            uploaded.append(name)
            return f"up_{name}"

    monkeypatch.setattr(legacy_workflow_service, "replace_llm_models", keep)
    monkeypatch.setattr(comfyui_ws_client, "get_comfyui_ws_client", lambda: Client())
    made = BackendRouter()
    monkeypatch.setattr(made, "comfyui_manager",
                        SimpleNamespace(ensure_comfyui_available=available))

    def pictures(count):
        out = {}
        for n in range(1, count + 1):
            f = tmp_path / f"pic{n}.png"
            f.write_bytes(b"\x89PNG\r\n\x1a\n")
            out[f"input_image{n}"] = str(f)
        return out

    def run(chunk, parameters):
        return asyncio.run(made._process_legacy_workflow(
            made._load_output_chunk(chunk), "a house", {"seed": 1, **parameters}))

    return SimpleNamespace(run=run, kept=kept, uploaded=uploaded, pictures=pictures,
                           refuse=refuse)


def test_qwen_multi_refuses_a_fourth_picture(router):
    response = router.run("output_image_qwen_2511_multi", router.pictures(4))
    assert not response.success
    assert "at most 3" in response.error and "carried 4" in response.error
    assert router.kept == [] and router.uploaded == [], "a graph was built"


def test_flux3_multi_takes_all_ten_pictures(router):
    # Ten is the most a request carries (MAX_MULTI_IMAGES) and the most this
    # chunk maps: every one of them is uploaded.
    response = router.run("output_image_flux3_multi", router.pictures(10))
    assert response.error == "ComfyUI not available"
    assert len(router.uploaded) == 10


@pytest.mark.parametrize("chunk,count,nodes", [
    ("output_image_qwen_2511_multi", 3, {1: "78", 2: "120", 3: "121"}),
    ("output_image_flux3_multi", 5, {n: str(100 + n) for n in range(1, 6)}),
])
def test_every_picture_reaches_its_load_node(router, chunk, count, nodes):
    response = router.run(chunk, router.pictures(count))
    assert response.error == "ComfyUI not available"
    [graph] = router.kept
    for n, node in nodes.items():
        assert graph[node]["inputs"]["image"] == f"up_pic{n}.png"


def test_a_picture_that_cannot_be_uploaded_ends_the_run(router):
    router.refuse.add("pic2.png")
    response = router.run("output_image_qwen_2511_multi", router.pictures(3))
    assert not response.success
    assert "input_image2" in response.error and "upload refused" in response.error
    assert router.kept == []


def test_a_picture_that_is_not_on_disk_ends_the_run(router):
    response = router.run("output_image_flux3_multi",
                          {"input_image1": "/nonexistent/where/is/it.png"})
    assert not response.success
    assert "input_image1" in response.error
    assert router.kept == []
