"""TRELLIS.2 on ComfyUI: the graph, the client, the chunk and the checks before the run."""
import asyncio
import base64
import re
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "devserver"))

from my_app.services import comfyui_ws_client as ws  # noqa: E402
from my_app.services import trellis2_graph as graph  # noqa: E402
from my_app.services.gpu_gate import ExecutorSlot  # noqa: E402
from my_app.services.gpu_lease_client import BackendGenerationError  # noqa: E402
from my_app.services.model_availability_service import ModelAvailabilityService  # noqa: E402

FILES = {graph.UNET, graph.SHAPE_VAE, graph.TEXTURE_VAE, graph.IMAGE_ENCODER, graph.BACKGROUND_REMOVER}
# GET /object_info as ComfyUI v0.44.2 answers it: the last node is of its newer schema.
OBJECT_INFO = {
    "UNETLoader": {"input": {"required": {"unet_name": [[graph.UNET], {}]}}},
    "VAELoader": {"input": {"required": {"vae_name": [[graph.SHAPE_VAE, graph.TEXTURE_VAE], {}]}}},
    "CLIPVisionLoader": {"input": {"required": {"clip_name": [[graph.IMAGE_ENCODER], {}]}}},
    "LoadBackgroundRemovalModel": {"input": {"required": {
        "bg_removal_name": ["COMBO", {"options": [graph.BACKGROUND_REMOVER]}]}}},
}
INVENTORY = {"diffusion_models": [graph.UNET], "vae": [graph.SHAPE_VAE, graph.TEXTURE_VAE],
             "clip_vision": [graph.IMAGE_ENCODER], "background_removal": [graph.BACKGROUND_REMOVER]}


def test_every_link_of_the_graph_leads_to_a_node():
    nodes = graph.mesh_graph("object.png", 42)
    links = [v[0] for n in nodes.values() for v in n["inputs"].values()
             if isinstance(v, list) and len(v) == 2 and isinstance(v[0], str)]
    assert links and set(links) <= set(nodes)
    assert nodes[graph.SAVE_NODE_ID]["class_type"] == "SaveGLB"


def test_the_script_downloads_what_the_graph_loads():
    script = (REPO / "download_trellis2.sh").read_text(encoding="utf-8")
    listed = re.findall(r'"\$\{\w+\}\|([^|]+)\|[0-9a-f]{64}"', script)
    assert {Path(f).name for f in listed} == FILES and len(listed) == len(FILES)


def test_the_gate_finds_every_file_in_the_inventory_of_a_worker():
    needed, _loras = ws._workflow_requirements(graph.mesh_graph("object.png", 42))
    assert set(needed) == FILES
    slot = ExecutorSlot(0, SimpleNamespace(id="local-0", url="http://127.0.0.1:1"))
    slot.set_inventory(INVENTORY)
    assert [f for f in needed if not slot.inventory_contains_weight(f)] == []
    slot.set_inventory({**INVENTORY, "clip_vision": []})
    assert [f for f in needed if not slot.inventory_contains_weight(f)] == [graph.IMAGE_ENCODER]


@pytest.mark.parametrize("left_out", [None, *OBJECT_INFO])
def test_the_config_is_available_when_every_file_is_there(monkeypatch, left_out):
    info = {node: spec for node, spec in OBJECT_INFO.items() if node != left_out}
    service = ModelAvailabilityService(comfyui_base_url="http://127.0.0.1:1")

    async def models(*_a, **_k):
        return service._extract_models_from_object_info(info)

    monkeypatch.setattr(service, "get_comfyui_models", models)
    assert asyncio.run(service.check_config_availability("trellis2_image_to_3d")) is (left_out is None)


def test_a_worker_that_answers_its_inventory_alone_counts_the_same():
    seen = ModelAvailabilityService._extract_models_from_inventory(INVENTORY)
    assert seen == {"checkpoints": [], "clips": [], **{
        k: v for k, v in ModelAvailabilityService._extract_models_from_object_info(OBJECT_INFO).items()
        if k not in ("checkpoints", "clips")}}


class _Worker:
    """The ws client of one run: keeps what it was handed, answers with `files`."""

    def __init__(self, files):
        self.files, self.uploads, self.graph = files, [], None

    async def upload_file(self, data, name, keep_name=False):
        self.uploads.append((data, name, keep_name))

    async def submit_and_track(self, workflow, timeout, before_submit):
        assert timeout is None and self.uploads == []
        await before_submit()
        self.graph = workflow
        return SimpleNamespace(prompt_id="p", media_files=self.files, model_used=graph.UNET)


@pytest.fixture
def worker(monkeypatch):
    import my_app.services.comfyui_manager as manager

    async def up():
        return True

    monkeypatch.setattr(manager, "get_comfyui_manager", lambda: SimpleNamespace(ensure_comfyui_available=up))
    made = _Worker([SimpleNamespace(media_type="mesh", data=b"glb")])
    monkeypatch.setattr(ws, "get_comfyui_ws_client", lambda *a, **k: made)
    return made


def test_the_picture_goes_up_under_the_lease_and_the_mesh_comes_back(worker):
    from my_app.services.trellis2_client import generate_mesh
    assert asyncio.run(generate_mesh(b"png", 7)) == (b"glb", graph.UNET)
    [(data, name, keep_name)] = worker.uploads
    assert data == b"png" and keep_name is True
    assert worker.graph["10"]["inputs"]["image"] == name


def test_a_run_without_a_mesh_raises(worker):
    from my_app.services.trellis2_client import generate_mesh
    worker.files = []
    with pytest.raises(BackendGenerationError, match="without a mesh"):
        asyncio.run(generate_mesh(b"png", 7))


def test_the_chunk_hands_on_mesh_preview_seed_and_model(worker, monkeypatch, tmp_path):
    import importlib.util
    import my_app.services.blender_service as blender
    asked = {}

    async def render_mesh(**kwargs):
        asked.update(kwargs)
        Path(kwargs["output_path"]).write_bytes(b"preview")
        return True

    async def is_available():
        return True

    monkeypatch.setattr(blender, "get_blender_service",
                        lambda: SimpleNamespace(render_mesh=render_mesh, is_available=is_available))
    picture = tmp_path / "chair.png"
    picture.write_bytes(b"png")
    spec = importlib.util.spec_from_file_location("c", REPO / "devserver/schemas/chunks/output_3d_trellis2.py")
    chunk = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(chunk)
    made = asyncio.run(chunk.execute(input_image=str(picture), seed_override=7))
    assert made["content_marker"] == "mesh_generated" and made["media_type"] == "3d"
    assert base64.b64decode(made["mesh_data"]) == b"glb"
    assert base64.b64decode(made["image_data"]) == b"preview"
    assert made["seed"] == 7 and made["model_used"] == graph.UNET
    assert asked["camera_azimuth"] == -55.0

    with pytest.raises(ValueError, match="requires an input image"):
        asyncio.run(chunk.execute(seed_override=7))
