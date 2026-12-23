"""#178 B11: what the model check of the settings page reports.

The Latent Lab's ComfyUI chunks are Python and build their graph at run time;
the check looked for <chunk>.json, found none and reported the seven configs
available whatever ComfyUI had. And the station status was kept for 300 s
when ComfyUI had not answered at all.
"""
import asyncio
import json
from pathlib import Path

from my_app.services import media_stations
from my_app.services.model_availability_service import ModelAvailabilityService
from schemas.engine.comfyui_chunk_support import SD35_TEXT_ENCODERS

DEVSERVER = Path(__file__).resolve().parents[1]
SD35 = "OfficialStableDiffusion/sd3.5_large.safetensors"
SDXL = "OfficialStableDiffusion/sdxl_base.safetensors"


def _python_chunk_configs():
    """The Latent Lab's: a chunk whose meta names a graph of its own
    (trellis2_graph) is checked against that (test_trellis2_mesh.py)."""
    configs = {}
    for path in sorted((DEVSERVER / "schemas/configs/output").glob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        chunk = data.get("parameters", {}).get("OUTPUT_CHUNK")
        if data.get("meta", {}).get("backend_type") == "comfyui" \
                and not (DEVSERVER / f"schemas/chunks/{chunk}.json").exists() \
                and '"graph":' not in (DEVSERVER / f"schemas/chunks/{chunk}.py").read_text(encoding="utf-8"):
            configs[path.stem] = (chunk, data["parameters"].get("backbone"))
    return configs


def test_the_latent_lab_configs_need_what_their_graphs_load(monkeypatch):
    configs = _python_chunk_configs()
    assert len(configs) == 7, configs
    for chunk, backbone in configs.values():
        source = (DEVSERVER / f"schemas/chunks/{chunk}.py").read_text(encoding="utf-8")
        assert "checkpoint_loader(" in source and "triple_clip_loader(" in source, chunk

    service = ModelAvailabilityService(comfyui_base_url="http://127.0.0.1:1")

    def answer(checkpoints, clips):
        async def models(force_refresh=False):
            return {"checkpoints": checkpoints, "unets": [], "vaes": [], "clips": clips}
        monkeypatch.setattr(service, "get_comfyui_models", models)
        return {config: asyncio.run(service.check_config_availability(config)) for config in configs}

    everything = answer([SD35, SDXL], list(SD35_TEXT_ENCODERS))
    assert all(everything.values()), everything
    no_t5 = answer([SD35, SDXL], list(SD35_TEXT_ENCODERS[:2]))
    assert {c for c, ok in no_t5.items() if ok} == {"denoising_archaeology_sdxl_comfyui"}
    no_sdxl = answer([SD35], list(SD35_TEXT_ENCODERS))
    assert {c for c, ok in no_sdxl.items() if not ok} == {"denoising_archaeology_sdxl_comfyui"}
    assert not any(answer([], []).values())


def test_the_station_status_is_kept_only_when_comfyui_answered(monkeypatch):
    monkeypatch.setattr(ModelAvailabilityService, "_gpu_cache", {
        "diffusers_available": None, "heartmula_available": None,
        "timestamp": None, "ttl_seconds": 300})
    service = ModelAvailabilityService(comfyui_base_url="http://127.0.0.1:1")

    monkeypatch.setattr(media_stations, "read", lambda: None)
    status = asyncio.run(service.get_gpu_service_status())
    assert not any(status.values())
    assert ModelAvailabilityService._gpu_cache["timestamp"] is None

    monkeypatch.setattr(media_stations, "read", lambda: {})
    asyncio.run(service.get_gpu_service_status())
    assert ModelAvailabilityService._gpu_cache["timestamp"] is not None
