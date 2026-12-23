"""
TRELLIS.2 client — the graph of services/trellis2_graph.py, run by ComfyUI.

The picture goes up to the worker that holds the run, once its slot is taken;
the GLB comes back as the file SaveGLB announces under "3d"
(comfyui_ws_client.ANNOUNCED_FILES). The lease, the history entry and the files
are the ws client's work, as for a picture.
"""

import logging

from my_app.services.gpu_lease_client import BackendGenerationError
from my_app.services.trellis2_graph import DEFAULTS, mesh_graph

logger = logging.getLogger(__name__)


async def generate_mesh(image: bytes, seed: int,
                        shape_resolution: int = DEFAULTS["shape_resolution"],
                        target_faces: int = DEFAULTS["target_faces"],
                        texture_size: int = DEFAULTS["texture_size"]) -> tuple:
    """(GLB bytes, the model the run loaded). A run that ended without a mesh raises."""
    from my_app.services.comfyui_manager import get_comfyui_manager
    from my_app.services.comfyui_ws_client import get_comfyui_ws_client, upload_name

    # Where ComfyUI stays down, the submit says so.
    await get_comfyui_manager().ensure_comfyui_available()
    client = get_comfyui_ws_client()
    name = upload_name("object.png")

    async def put_picture() -> None:
        await client.upload_file(image, name, keep_name=True)

    result = await client.submit_and_track(
        mesh_graph(name, seed, shape_resolution, target_faces, texture_size),
        timeout=None, before_submit=put_picture)
    mesh = next((f for f in result.media_files or [] if f.media_type == "mesh"), None)
    if mesh is None:
        raise BackendGenerationError(f"the run {result.prompt_id} ended without a mesh")
    logger.info(f"[TRELLIS2-CLIENT] mesh of {len(mesh.data)} bytes (seed {seed})")
    return mesh.data, result.model_used
