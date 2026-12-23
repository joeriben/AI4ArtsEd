"""Node inventory route on ComfyUI's HTTP server.

    GET /ai4artsed/inventory -> {
        "comfyui_version": str,
        "package_hash": str,
        "compute_cap": str,
        "device_name": str,
        "vram_total_mb": float,
        "vram_free_mb": float,
        "vram_budget_mb": float | None,
        "resident_models": [str, ...],
        "loaded_models": [{model, vram_mb, size_mb, in_use}, ...],
        "checkpoints": [str, ...],
        "diffusion_models": [str, ...],
        "vae": [str, ...],
        "text_encoders": [str, ...],
        "clip_vision": [str, ...],
        "background_removal": [str, ...],
        "loras": [str, ...],
        "llm": [str, ...],
        "stations": {station: {"library": bool, "installed": [str, ...], ...}},
        "media": [str, ...],
    }

Used by the DevServer's multi-slot GpuGate (15 s inventory cache) and by
ModelAvailabilityService so orchestrator dispatch and UI availability depend on
the pool's live worker inventories rather than local filesystem assumptions.
"""

import asyncio
import hashlib
import logging
import os
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

from aiohttp import web

from . import _card_routes, _snapshot, _station_routes, _vram_budget

logger = logging.getLogger(__name__)

_PACKAGE_DIR = Path(__file__).resolve().parent
_cached_package_hash: Optional[str] = None


def package_hash(force: bool = False) -> str:
    """Deterministic 12-hex SHA-256 over the Python files of ai4artsed_comfyui."""
    global _cached_package_hash
    if _cached_package_hash is not None and not force:
        return _cached_package_hash
    digest = hashlib.sha256()
    for py_file in sorted(_PACKAGE_DIR.glob("*.py")):
        digest.update(py_file.name.encode("utf-8"))
        digest.update(b"\0")
        digest.update(py_file.read_bytes())
        digest.update(b"\0")
    _cached_package_hash = digest.hexdigest()[:12]
    return _cached_package_hash


def _comfyui_version() -> str:
    mod = sys.modules.get("comfyui_version")
    if mod is None:
        try:
            import comfyui_version as mod  # type: ignore[no-redef]
        except Exception:
            return ""
    return str(getattr(mod, "__version__", "") or "")


def _device_facts() -> Dict[str, str]:
    """Return {'compute_cap': 'sm_120'|'sm_89'|'cpu', 'device_name': str}."""
    try:
        import comfy.model_management as mm
        import torch

        dev = mm.get_torch_device()
        dev_type = getattr(dev, "type", "cpu")
        if dev_type == "cuda" and torch.cuda.is_available():
            idx = dev.index if dev.index is not None else torch.cuda.current_device()
            major, minor = torch.cuda.get_device_capability(idx)
            name = str(torch.cuda.get_device_name(idx) or "")
            return {"compute_cap": f"sm_{major}{minor}", "device_name": name}
        name = str(mm.get_torch_device_name(dev) or dev_type)
        return {"compute_cap": str(dev_type), "device_name": name}
    except Exception:
        return {"compute_cap": "cpu", "device_name": "cpu"}


def _folder_list(folder_paths_mod: Any, category: str) -> List[str]:
    if folder_paths_mod is None:
        return []
    try:
        items = folder_paths_mod.get_filename_list(category) or []
        return sorted({str(x).replace("\\", "/") for x in items if x})
    except Exception:
        return []


def _installed_llms(folder_paths_mod: Any) -> List[str]:
    """Directory names under models/llm whose snapshot is whole (_snapshot.complete)."""
    if folder_paths_mod is None:
        return []
    roots: List[str] = []
    try:
        roots.extend(folder_paths_mod.get_folder_paths("llm") or [])
    except Exception:
        pass
    models_dir = getattr(folder_paths_mod, "models_dir", None)
    if models_dir:
        fallback = os.path.join(str(models_dir), "llm")
        if fallback not in roots:
            roots.append(fallback)
    found = set()
    for root in roots:
        if not root or not os.path.isdir(root):
            continue
        try:
            entries = os.listdir(root)
        except OSError:
            continue
        for entry in entries:
            if entry.startswith("."):
                continue
            path = os.path.join(root, entry)
            if os.path.isdir(path) and _snapshot.complete(path):
                found.add(entry)
    return sorted(found)


def inventory(folder_paths_mod: Any = None) -> Dict[str, Any]:
    """Collect the complete worker inventory snapshot."""
    if folder_paths_mod is None:
        folder_paths_mod = sys.modules.get("folder_paths")
        if folder_paths_mod is None:
            try:
                import folder_paths as folder_paths_mod  # type: ignore[no-redef]
            except Exception:
                folder_paths_mod = None

    card_data = _card_routes.card()
    loaded_models = list(card_data.get("loaded_models") or [])
    resident_models = [str(m["model"]) for m in loaded_models if m.get("model")]

    dev = _device_facts()
    station_map = _station_routes.stations()
    media_flat: List[str] = []
    for station_name, info in sorted(station_map.items()):
        if not info.get("library"):
            continue
        for directory in info.get("installed") or []:
            media_flat.append(f"{station_name}:{directory}")

    return {
        "comfyui_version": _comfyui_version(),
        "package_hash": package_hash(),
        "compute_cap": dev["compute_cap"],
        "device_name": dev["device_name"],
        "vram_total_mb": float(card_data.get("total_mb") or 0.0),
        "vram_free_mb": float(card_data.get("free_mb") or 0.0),
        "vram_budget_mb": _vram_budget.active_budget_mb(),
        "resident_models": resident_models,
        "loaded_models": loaded_models,
        "checkpoints": _folder_list(folder_paths_mod, "checkpoints"),
        "diffusion_models": _folder_list(folder_paths_mod, "diffusion_models"),
        "vae": _folder_list(folder_paths_mod, "vae"),
        "text_encoders": sorted(
            set(_folder_list(folder_paths_mod, "text_encoders"))
            | set(_folder_list(folder_paths_mod, "clip"))
        ),
        "clip_vision": _folder_list(folder_paths_mod, "clip_vision"),
        "background_removal": _folder_list(folder_paths_mod, "background_removal"),
        "loras": _folder_list(folder_paths_mod, "loras"),
        "llm": _installed_llms(folder_paths_mod),
        "stations": station_map,
        "media": media_flat,
    }


def register(routes):
    @routes.get("/ai4artsed/inventory")
    async def read_inventory(request):
        loop = asyncio.get_running_loop()
        try:
            data = await loop.run_in_executor(None, inventory)
        except Exception as e:
            logger.error(f"[AI4ArtsEd inventory] failed: {e}")
            return web.json_response({"error": str(e)}, status=500)
        return web.json_response(data)


def install() -> bool:
    """Register GET /ai4artsed/inventory on PromptServer; False where none runs."""
    server = sys.modules.get("server")
    instance = getattr(getattr(server, "PromptServer", None), "instance", None)
    routes = getattr(instance, "routes", None)
    if routes is None:
        return False
    try:
        register(routes)
    except Exception as e:
        logger.error(f"[AI4ArtsEd inventory] the route stays unregistered: {e}")
        return False
    return True
