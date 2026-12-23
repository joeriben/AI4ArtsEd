"""
Output Chunk: TRELLIS.2 (Image-to-3D Mesh)

A textured GLB from one picture. Two steps:
  1. ComfyUI runs TRELLIS.2 (services/trellis2_graph.py) and hands back the GLB
  2. Blender renders a preview PNG of it (services/blender_service.py)

Input (from pipeline parameters):
    - input_image / image_base64: the picture (from a previous generation or upload)
    - seed: Seed for reproducibility

Output:
    - dict with mesh_data (base64 GLB) + image_data (base64 PNG preview)
"""

import logging

from my_app.services.trellis2_graph import DEFAULTS as GRAPH_DEFAULTS

logger = logging.getLogger(__name__)

# Chunk metadata
CHUNK_META = {
    "optimization_instruction": "This config converts an existing image into a 3D model. The input image should show a clear object with minimal background. No text optimization needed — the image IS the input.",
    "name": "output_3d_trellis2",
    "media_type": "3d",
    "output_format": "glb",
    "secondary_format": "png",
    "model_id": "microsoft/TRELLIS.2-4B",
    # Eleven runs on the RTX PRO 6000, 2026-12-20: 25 to 77 s, 12 of them at
    # the first run for the weights; the highest reading of the card 20.8 GB
    # (an object of many thin parts), ten of the eleven under 15.2 GB.
    "estimated_duration_seconds": "25-80",
    "requires_gpu": True,
    "gpu_vram_mb": 21000,
    "img2img": True,
    # The module under my_app/services whose loaders() name what the graph
    # loads, for the model check (services/model_availability_service.py).
    "graph": "trellis2_graph",
}

# Defaults
DEFAULTS = {
    "seed": "random",
    **GRAPH_DEFAULTS,
    # The preview: the object from its front, a little from the right and above.
    # A GLB faces +Z, which Blender imports as -Y.
    "camera_elevation": 20.0,
    "camera_azimuth": -55.0,
    "render_resolution": 1024,
}


async def execute(
    TEXT_1: str = None,
    TEXT_2: str = None,
    PREVIOUS_OUTPUT: str = None,
    input_image: str = None,
    seed: str = None,
    seed_override: int = None,
    OUTPUT_CHUNK: str = None,
    _chunk_name: str = None,
    # 3D-specific parameters
    shape_resolution: int = None,
    target_faces: int = None,
    texture_size: int = None,
    # Blender render parameters
    camera_elevation: float = None,
    camera_azimuth: float = None,
    render_resolution: int = None,
    **kwargs
) -> dict:
    """
    Execute TRELLIS.2 mesh generation + Blender preview render.

    Returns a dict with:
    - content_marker: 'mesh_generated'
    - mesh_data: base64-encoded GLB bytes
    - image_data: base64-encoded PNG preview (if Blender available)
    - media_type: '3d'
    """
    from my_app.services.blender_service import get_blender_service
    from my_app.services.trellis2_client import generate_mesh
    import random
    import base64
    import tempfile
    from pathlib import Path

    # --- Get image input ---
    # input_image arrives as a server file path (e.g., /uploads/xxx.png)
    # We need to read it and convert to base64 below
    input_image_path = input_image or None
    image_b64 = kwargs.get('image_base64') or None

    if not image_b64 and input_image_path:
        # Read image file from server path and encode as base64
        import os
        from pathlib import Path

        # Resolve relative paths against the devserver working directory
        if input_image_path.startswith('/uploads/'):
            full_path = Path(os.environ.get('DEVSERVER_ROOT', '.')) / input_image_path.lstrip('/')
        else:
            full_path = Path(input_image_path)

        if full_path.exists():
            with open(full_path, 'rb') as f:
                image_b64 = base64.b64encode(f.read()).decode('utf-8')
            logger.info(f"[CHUNK:trellis2] Read image from {full_path}: {len(image_b64)//1024}KB base64")
        else:
            logger.warning(f"[CHUNK:trellis2] Image path not found: {full_path}")

    # Fallback: PREVIOUS_OUTPUT might be base64 image data
    if not image_b64 and PREVIOUS_OUTPUT:
        if PREVIOUS_OUTPUT.startswith('data:image/'):
            image_b64 = PREVIOUS_OUTPUT.split(',', 1)[1] if ',' in PREVIOUS_OUTPUT else PREVIOUS_OUTPUT
        elif len(PREVIOUS_OUTPUT) > 1000 and not PREVIOUS_OUTPUT.startswith('{'):
            image_b64 = PREVIOUS_OUTPUT

    if not image_b64:
        raise ValueError(
            "No image provided for 3D generation. TRELLIS.2 requires an input image. "
            f"input_image={input_image_path}, PREVIOUS_OUTPUT={'set' if PREVIOUS_OUTPUT else 'empty'}"
        )

    # Seed handling
    actual_seed = seed_override if seed_override is not None else seed
    if actual_seed is None or actual_seed == "random" or actual_seed == -1:
        actual_seed = random.randint(0, 2**32 - 1)
        logger.info(f"[CHUNK:trellis2] Generated random seed: {actual_seed}")
    else:
        actual_seed = int(actual_seed)

    shape = int(shape_resolution) if shape_resolution is not None else DEFAULTS["shape_resolution"]
    faces = int(target_faces) if target_faces is not None else DEFAULTS["target_faces"]
    texture = int(texture_size) if texture_size is not None else DEFAULTS["texture_size"]

    # --- Step 1: the mesh, on ComfyUI ---
    logger.info(f"[CHUNK:trellis2] Generating mesh: image={len(image_b64)//1024}KB, seed={actual_seed}")

    glb_bytes, model_used = await generate_mesh(
        base64.b64decode(image_b64), actual_seed,
        shape_resolution=shape, target_faces=faces, texture_size=texture)

    logger.info(f"[CHUNK:trellis2] Mesh generated: {len(glb_bytes)} bytes")

    # --- Step 2: Blender preview render (optional, fail-safe) ---
    image_data_b64 = None
    blender = get_blender_service()

    if blender.is_available():
        try:
            # Write GLB to temp file
            with tempfile.NamedTemporaryFile(suffix='.glb', delete=False) as tmp_glb:
                tmp_glb.write(glb_bytes)
                tmp_glb_path = tmp_glb.name

            tmp_png_path = tmp_glb_path.replace('.glb', '.png')

            cam_elev = float(camera_elevation) if camera_elevation is not None else DEFAULTS["camera_elevation"]
            cam_azim = float(camera_azimuth) if camera_azimuth is not None else DEFAULTS["camera_azimuth"]
            render_res = int(render_resolution) if render_resolution is not None else DEFAULTS["render_resolution"]

            success = await blender.render_mesh(
                glb_path=tmp_glb_path,
                output_path=tmp_png_path,
                camera_elevation=cam_elev,
                camera_azimuth=cam_azim,
                resolution=render_res,
            )

            if success and Path(tmp_png_path).exists():
                with open(tmp_png_path, 'rb') as f:
                    image_data_b64 = base64.b64encode(f.read()).decode('utf-8')
                logger.info(f"[CHUNK:trellis2] Blender preview rendered successfully")

            # Cleanup temp files
            Path(tmp_glb_path).unlink(missing_ok=True)
            Path(tmp_png_path).unlink(missing_ok=True)

        except Exception as e:
            logger.warning(f"[CHUNK:trellis2] Blender render failed (non-fatal): {e}")
    else:
        logger.info("[CHUNK:trellis2] Blender not available, skipping preview render")

    # --- Return structured dict ---
    result = {
        "content_marker": "mesh_generated",
        "chunk_name": "output_3d_trellis2",
        "media_type": "3d",
        "backend": "comfyui",
        "model_used": model_used,
        "seed": actual_seed,
        "mesh_data": base64.b64encode(glb_bytes).decode('utf-8'),
        "mesh_format": "glb",
        "parameters": {
            "input_image": input_image_path or "(base64)",
            "shape_resolution": shape,
            "target_faces": faces,
            "texture_size": texture,
        },
    }

    if image_data_b64:
        result["image_data"] = image_data_b64

    return result
