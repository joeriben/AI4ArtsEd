"""
The graph of TRELLIS.2 on ComfyUI: a textured GLB from one picture.

Every node is ComfyUI's own (comfy_extras/nodes_trellis2.py,
nodes_mesh_postprocess.py, nodes_save_3d.py); the platform adds none. The order
and the numbers are those of the template ComfyUI ships for the model
(comfyui_workflow_templates, 3d_pixal3d_trellis2_image_to_model.json) with its
switch on TRELLIS.2: background removal, structure, shape in two passes,
texture, then remeshing, face reduction, unwrapping and baking. What differs
from the template is named where it stands.

The template's other model, Pixal3D (Tencent ARC Lab), is left out with its
loaders: its model card carries `extra_gated_eu_disallowed: true`.
"""

from typing import Any, Dict

# The files under <ComfyUI>/models/, as download_trellis2.sh writes them.
UNET = "trellis_2_int8_convrot.safetensors"
SHAPE_VAE = "trellis_2_shape_vae_bf16.safetensors"
TEXTURE_VAE = "trellis_2_texture_vae_bf16.safetensors"
IMAGE_ENCODER = "dino_v3_vit_l.safetensors"
BACKGROUND_REMOVER = "birefnet.safetensors"

# The node the GLB is saved by, read by trellis2_client.
SAVE_NODE_ID = "60"

DEFAULTS = {
    # Voxels along one edge of the second shape pass. The template runs 1536.
    "shape_resolution": 1024,
    # The template keeps 700,000 faces. The object travels to a browser, often
    # on a tablet, and into the 3D window beside others.
    "target_faces": 100_000,
    "texture_size": 2048,
}


def loaders() -> Dict[str, Any]:
    """The nodes that load weights. The availability check of the settings page
    reads what the graph needs from here."""
    return {
        "1": {"class_type": "UNETLoader", "inputs": {"unet_name": UNET, "weight_dtype": "default"}},
        "2": {"class_type": "VAELoader", "inputs": {"vae_name": SHAPE_VAE}},
        "3": {"class_type": "VAELoader", "inputs": {"vae_name": TEXTURE_VAE}},
        "4": {"class_type": "CLIPVisionLoader", "inputs": {"clip_name": IMAGE_ENCODER}},
        "5": {"class_type": "LoadBackgroundRemovalModel", "inputs": {"bg_removal_name": BACKGROUND_REMOVER}},
    }


def _sampler(model, positive, negative, latent, seed, steps, cfg, scheduler):
    return {"class_type": "KSampler", "inputs": {
        "model": model, "positive": positive, "negative": negative, "latent_image": latent,
        "seed": int(seed), "steps": steps, "cfg": cfg, "sampler_name": "euler",
        "scheduler": scheduler, "denoise": 1.0}}


def mesh_graph(image_name: str, seed: int, shape_resolution: int = DEFAULTS["shape_resolution"],
               target_faces: int = DEFAULTS["target_faces"],
               texture_size: int = DEFAULTS["texture_size"]) -> Dict[str, Any]:
    """The API-format graph for one mesh; `image_name` names an upload."""
    return {
        **loaders(),

        # The picture, cut to its object on black.
        "10": {"class_type": "LoadImage", "inputs": {"image": image_name}},
        "11": {"class_type": "RemoveBackground", "inputs": {"bg_removal_model": ["5", 0], "image": ["10", 0]}},
        "12": {"class_type": "ImageCropToMask", "inputs": {
            "images": ["10", 0], "masks": ["11", 0], "width": 1024, "height": 1024,
            # 1.0 for TRELLIS.2, as the node's own note says; the template's 1.1 is Pixal3D's.
            "pad_factor": 1.0, "grow_mask": 0, "background": "#000000"}},
        "13": {"class_type": "Trellis2Conditioning", "inputs": {"clip_vision_model": ["4", 0], "image": ["12", 0]}},

        # Guidance in a window of the run and rescaled, as the maker's pipeline has it.
        "14": {"class_type": "CFGOverride", "inputs": {"model": ["1", 0], "cfg": 1.0, "start_percent": 0.667, "end_percent": 1.0}},
        "15": {"class_type": "RescaleCFG", "inputs": {"model": ["14", 0], "multiplier": 0.7}},
        "16": {"class_type": "ModelSamplingSD3", "inputs": {"model": ["15", 0], "shift": 5.0}},
        "17": {"class_type": "CFGOverride", "inputs": {"model": ["1", 0], "cfg": 1.0, "start_percent": 0.769, "end_percent": 1.0}},
        "18": {"class_type": "RescaleCFG", "inputs": {"model": ["17", 0], "multiplier": 0.5}},

        # Structure: which voxels are filled.
        "20": {"class_type": "EmptyTrellis2LatentStructure", "inputs": {"batch_size": 1}},
        "21": _sampler(["16", 0], ["13", 0], ["13", 1], ["20", 0], seed, 12, 7.5, "normal"),
        "22": {"class_type": "VaeDecodeStructureTrellis2", "inputs": {"samples": ["21", 0], "vae": ["2", 0], "resolution": "32"}},

        # Shape, at 512 and then at `shape_resolution`.
        "23": {"class_type": "Trellis2ShapeStage", "inputs": {"positive": ["13", 0], "negative": ["13", 1], "voxel": ["22", 0]}},
        "24": _sampler(["18", 0], ["23", 0], ["23", 1], ["23", 2], seed, 20, 7.5, "normal"),
        "25": {"class_type": "Trellis2UpsampleStage", "inputs": {
            "positive": ["23", 0], "negative": ["23", 1], "shape_latent": ["24", 0], "vae": ["2", 0],
            "target_resolution": int(shape_resolution)}},
        "26": _sampler(["18", 0], ["25", 0], ["25", 1], ["25", 2], seed, 12, 7.5, "simple"),
        "27": {"class_type": "VaeDecodeShapeTrellis", "inputs": {"samples": ["26", 0], "vae": ["2", 0]}},

        # Texture: colour, metalness and roughness per voxel.
        "30": {"class_type": "Trellis2TextureStage", "inputs": {"positive": ["25", 0], "negative": ["25", 1], "shape_latent": ["26", 0]}},
        "31": _sampler(["1", 0], ["30", 0], ["30", 1], ["30", 2], seed, 12, 1.0, "normal"),
        "32": {"class_type": "VaeDecodeTextureTrellis", "inputs": {"samples": ["31", 0], "vae": ["3", 0], "shape_subdivides": ["27", 1]}},

        # One closed surface, fewer faces, an atlas.
        "40": {"class_type": "RemeshMesh", "inputs": {
            "mesh": ["27", 0], "resolution": 768, "sign_mode": "solid", "sign_mode.fill": 20.0, "sign_mode.qef": False,
            "band": 1.0, "project_back": 0.0, "fix_poles": False, "smooth_iters": 20,
            "drop_small_components": 0.01, "precluster_max_verts": 20_000_000}},
        "41": {"class_type": "DecimateMesh", "inputs": {"mesh": ["40", 0], "target_face_count": int(target_faces), "placement_mode": "midpoint"}},
        "42": {"class_type": "MeshSmoothNormals", "inputs": {"mesh": ["41", 0], "crease_angle": 180.0}},
        "43": {"class_type": "UnwrapMesh", "inputs": {"mesh": ["42", 0], "segmenter": "pec", "resolution": int(texture_size), "padding": 1, "weld_distance": 0.0002}},

        # The voxels' colours and the relief the reduction took, baked into pictures.
        "50": {"class_type": "BakeTextureFromVoxel", "inputs": {"mesh": ["43", 0], "voxel_colors": ["32", 0], "reference_mesh": ["27", 0], "texture_size": int(texture_size)}},
        "51": {"class_type": "BakeNormalMapFromMesh", "inputs": {"low_poly": ["43", 0], "high_poly": ["40", 0], "resolution": int(texture_size), "cage_distance": 0.05, "ignore_backfaces": True}},
        "52": {"class_type": "BakeAmbientOcclusion", "inputs": {"low_poly": ["43", 0], "high_poly": ["40", 0], "resolution": 1024, "samples": 64, "max_distance": 0.71, "strength": 1.0, "bias": 0.01}},
        "53": {"class_type": "ApplyTextureToMesh", "inputs": {"mesh": ["43", 0], "base_color": ["50", 0], "metallic": ["50", 1], "roughness": ["50", 2], "occlusion": ["52", 0], "normal_map": ["51", 0]}},
        "54": {"class_type": "MeshSmoothNormals", "inputs": {"mesh": ["53", 0], "crease_angle": 180.0}},

        # Through a file object: SaveGLB writes the whole graph into a mesh it
        # saves directly, and nothing into a file handed to it.
        "55": {"class_type": "MeshToFile3D", "inputs": {"mesh": ["54", 0]}},
        SAVE_NODE_ID: {"class_type": "SaveGLB", "inputs": {"mesh": ["55", 0], "filename_prefix": "3d/ComfyUI"}},
    }
