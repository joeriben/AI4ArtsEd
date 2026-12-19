"""
Blender script: the sky the 3D window of the flow shows, and the light of its
sun, measured in Blender once for a row of heights of the sun. The window draws
and lights its scene with them (public/ai4artsed-frontend/src/lib/scene3dSky.ts),
and scene_in_blender.py renders under the sky they were taken from: what is
rendered has the sky and the light that were there before.

    blender --background --factory-startup --python bake_sky.py -- scene3dSky.json

Run again only where the sky of scene_in_blender.py (`air`) changes. It computes
on the processor.

What is written:
  heights   of the sun above the floor, in degrees
  sun       for each, the light of the sun alone on a surface that faces it
            (irradiance, red, green, blue)
  down      for each, the light of the sky alone on the floor
  across    how many points the sky has from towards the sun (0 degrees) to away
            from it (180)
  up        and from the horizon to straight above; they stand closer towards
            the horizon: the nth lies at 90 * (n / (up - 1)) ** 2 degrees
  sky       the radiance in each, as half floats (little endian, base64): red,
            green, blue, then across, then up, then the next height
"""
import base64
import json
import math
import os
import sys
import tempfile

import bpy
import numpy as np

HEIGHTS = [0, 1, 2, 4, 7, 11, 16, 23, 32, 45, 60, 90]
ACROSS, UP = 48, 32
PLACE = tempfile.mkdtemp()

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.use_denoising = False
scene.render.image_settings.file_format = "OPEN_EXR"
scene.render.image_settings.color_depth = "32"
scene.world = bpy.data.worlds.new("Sky")
scene.world.use_nodes = True
tree = scene.world.node_tree
sky = tree.nodes.new("ShaderNodeTexSky")
sky.sky_type = "NISHITA" if "NISHITA" in sky.bl_rna.properties["sky_type"].enum_items else "MULTIPLE_SCATTERING"
sky.ozone_density = 2
for dust in ("dust_density", "aerosol_density"):
    if hasattr(sky, dust):
        setattr(sky, dust, 0.3)
# The sun stands towards +y, which is the middle of a panorama taken towards it.
sky.sun_rotation = 0
tree.links.new(sky.outputs[0], tree.nodes["Background"].inputs[0])


def camera(kind, **settings):
    data = bpy.data.cameras.new(kind)
    data.type = kind
    for name, value in settings.items():
        setattr(data, name, value)
    o = bpy.data.objects.new(kind, data)
    scene.collection.objects.link(o)
    return o


around = camera("PANO", panorama_type="EQUIRECTANGULAR")
around.rotation_euler = (math.radians(90), 0, 0)
ahead = camera("ORTHO", ortho_scale=0.2)
mesh = bpy.data.meshes.new("Sheet")
mesh.from_pydata([(-1, -1, 0), (1, -1, 0), (1, 1, 0), (-1, 1, 0)], [], [(0, 1, 2, 3)])
white = bpy.data.materials.new("White")
white.use_nodes = True
white.node_tree.nodes.clear()
diffuse, out = (white.node_tree.nodes.new(kind) for kind in ("ShaderNodeBsdfDiffuse", "ShaderNodeOutputMaterial"))
diffuse.inputs["Color"].default_value = (1, 1, 1, 1)
white.node_tree.links.new(diffuse.outputs[0], out.inputs[0])
mesh.materials.append(white)
sheet = bpy.data.objects.new("Sheet", mesh)
scene.collection.objects.link(sheet)


def taken(eye, wide, high, samples):
    scene.camera, scene.cycles.samples = eye, samples
    scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = wide, high, 100
    scene.render.filepath = os.path.join(PLACE, "one.exr")
    bpy.ops.render.render(write_still=True)
    picture = bpy.data.images.load(scene.render.filepath)
    points = np.array(picture.pixels[:], dtype=np.float64).reshape(high, wide, 4)[:, :, :3]
    bpy.data.images.remove(picture)
    return points  # the lowest row first


suns, downs, skies = [], [], []
for height in HEIGHTS:
    sky.sun_elevation = math.radians(height)
    sky.sun_disc, sheet.hide_render = False, True
    wide, high = 720, 360
    whole = taken(around, wide, high, 4)
    # The half from towards the sun to away from it; the other one is the same.
    right = whole[:, wide // 2:]
    up = np.radians((np.arange(high) + 0.5) / high * 180 - 90)
    over = up > 0
    weight = (np.sin(up) * np.cos(up))[over, None, None] * math.radians(180 / high) * math.radians(360 / wide)
    downs.append((2 * right[over] * weight).sum((0, 1)))
    at_up = 90 * (np.arange(UP) / (UP - 1)) ** 2
    at_across = 180 * np.arange(ACROSS) / (ACROSS - 1)
    rows = np.clip((at_up + 90) / 180 * high - 0.5, high // 2, high - 1)
    columns = np.clip(at_across / 360 * wide - 0.5, 0, wide // 2 - 1)
    low, left = np.floor(rows).astype(int), np.floor(columns).astype(int)
    above, beside = np.minimum(low + 1, high - 1), np.minimum(left + 1, wide // 2 - 1)
    r, c = (rows - low)[:, None, None], (columns - left)[None, :, None]
    skies.append((right[low][:, left] * (1 - c) + right[low][:, beside] * c) * (1 - r)
                 + (right[above][:, left] * (1 - c) + right[above][:, beside] * c) * r)
    # A white sheet that faces the sun, with the sun and without it.
    sheet.hide_render = False
    sheet.rotation_euler = (math.radians(height - 90), 0, 0)
    way = np.array([0, math.cos(math.radians(height)), math.sin(math.radians(height))])
    ahead.location, ahead.rotation_euler = tuple(way), (math.radians(90 - height), 0, math.radians(180))
    without = taken(ahead, 24, 24, 512).mean((0, 1))
    sky.sun_disc = True
    suns.append(np.maximum(0, math.pi * (taken(ahead, 24, 24, 512).mean((0, 1)) - without)))

said = lambda rows: [[float(f"{n:.4g}") for n in row] for row in rows]
with open(sys.argv[sys.argv.index("--") + 1], "w", encoding="utf-8") as f:
    json.dump({"heights": HEIGHTS, "sun": said(suns), "down": said(downs), "across": ACROSS, "up": UP,
               "sky": base64.b64encode(np.array(skies).astype("<f2").tobytes()).decode()}, f)
for height, sun, down in zip(HEIGHTS, suns, downs):
    print("SKY", height, np.round(sun, 3), np.round(down, 3), flush=True)
