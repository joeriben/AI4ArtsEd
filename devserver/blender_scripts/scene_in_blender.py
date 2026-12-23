"""
Blender script: a scene of the flow's 3D window, as it stands there, with the
light of a real sky. Either a picture of it is rendered, or the scene is given
out as a Blender file (services/scene3d_blender.py, 2026-12-19).

    blender --background --factory-startup --python scene_in_blender.py -- job.json

job.json:
  mesh      the scene as the window exports it (binary glTF)
  eye       the camera of the window: `matrix`, its world matrix (16 numbers,
            column by column), `fov`, the upright angle in degrees, and
            `shift`, how far the picture lies beside the line of sight, with
            its height as one; since 2026-12-20 `lens`, the focal length in
            millimetres on a frame 36 millimetres along its longer side, which
            then counts in place of `fov`
  path      the camera travelling, or null: `rate`, pictures a second, and
            `frames`, each with `matrix` and `lens` as above. Only the file
            takes it, as an animation of the camera that renders as a video
  light     `direction` in degrees, 0 towards the front of the scene, and
            `height` in degrees above the floor
  clouds    the even layer of clouds over the sky, or null: `share`, how much of
            the sky lies behind it, `overhead`, the light it gives off straight
            above, `spot`, the light of the sun in the middle of the spot it makes
            behind it, and `wide`, where that has fallen to a third, in degrees
  ground    what covers the floor, or null for the smooth one: `color`, `normal`
            and `rough`, its pictures, `tile`, how many metres one covers,
            `loose`, whether it is without a pattern, and `origin`
  exposure  the number the window multiplies all light with
  size      width and height of the picture in pixels
  picture   where the picture goes (JPEG), rendered on the card, or
  file      where the Blender file goes, written on the processor

The sky is the one the window shows: it was measured here (bake_sky.py). So is
the floor, and the picture is as bright as it is there. Only where little of the
light of the sky arrives, as in a closed room, is the picture set brighter. The
window does not see that: there the light goes through walls. Nothing of the
scene is moved, smoothed or added to.

Prints `DEVICE …` with what it was rendered on.
"""
import json
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector

JOB = json.load(open(sys.argv[sys.argv.index("--") + 1], encoding="utf-8"))
# Blender counts upwards along z, the window along y.
UPRIGHT = Matrix.Rotation(math.radians(90), 4, "X")
SECONDS = 60
# What the middle of a dark picture is brought to; 0.18 is a middle grey. Dark is
# one whose middle the window's number leaves below a twentieth of that.
BRIGHT = 0.30

# The ground, as the window lays it (public/ai4artsed-frontend/src/lib/
# scene3dGround.ts, with the same numbers): what is changed here is changed there.
PATCHES = [(2.03, 0.41, 0.3), (-0.91, 1.82, 1.7), (1.22, -1.52, 4.1), (0.3, 2.74, 2.2), (2.63, 1.62, 5)]
BROAD = [(0.61, 0.23, 1), (-0.37, 0.55, 2.4), (0.18, -0.71, 0.4), (0.83, -0.42, 3.3)]
TURN, LARGER = 37, 1.37
SMALL, FIELDS = 5, 16

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
bpy.ops.import_scene.gltf(filepath=JOB["mesh"])


def named():
    """Things and parts by the names they have in the window, and what each
    comes from as a property of its own. The file carries both."""
    sources = []
    for o in scene.objects:
        for key in ("scene3d", "scene3dPart"):
            said = o.get(key)
            if said is None:
                continue
            said = said.to_dict() if hasattr(said, "to_dict") else {}
            if said.get("title"):
                o.name = said["title"][:60]
            if said.get("origin"):
                o["origin"] = said["origin"]
                sources.append(f"{said.get('title', '')}: {said['origin']}")
            del o[key]
    if JOB["ground"] and JOB["ground"]["origin"]:
        sources.append(JOB["ground"]["origin"])
    if sources:
        bpy.data.texts.new("Sources").write("\n".join(dict.fromkeys(sources)) + "\n")


def node(tree, kind, **settings):
    one = tree.nodes.new(kind)
    for name, value in settings.items():
        setattr(one, name, value)
    return one


def wire(tree, kind, *inputs, **settings):
    """A node with what goes into it, in order: a socket or a value."""
    one = node(tree, kind, **settings)
    for at, what in enumerate(inputs):
        if isinstance(what, bpy.types.NodeSocket):
            tree.links.new(what, one.inputs[at])
        elif what is not None:
            one.inputs[at].default_value = what
    return one


def air(tree):
    """The sky, with the sun where the window has it."""
    of = node(tree, "ShaderNodeTexSky")
    of.sky_type = "NISHITA" if "NISHITA" in of.bl_rna.properties["sky_type"].enum_items else "MULTIPLE_SCATTERING"
    of.sun_elevation = math.radians(JOB["light"]["height"])
    of.sun_rotation = math.radians(180 - JOB["light"]["direction"])
    of.ozone_density = 2
    for dust in ("dust_density", "aerosol_density"):  # the name since Blender 5
        if hasattr(of, dust):
            setattr(of, dust, 0.3)
    return of


LOW = 0.06
# The spot of the sun behind clouds is seen no lighter than this, as in the
# window (lib/scene3dSky.ts, GLOW). What it gives as light stays.
GLOW = 3


def behind_clouds(tree, clear, height):
    """The colour of the sky with the clouds over it: at the horizon they give off
    a third of the light they give off straight above."""
    clouds = JOB["clouds"]
    if not clouds:
        return clear
    rises = wire(tree, "ShaderNodeMapRange", height, 0, 1, 1 / 3, 1).outputs[0]
    layer = node(tree, "ShaderNodeVectorMath", operation="SCALE")
    layer.inputs[0].default_value = clouds["overhead"]
    tree.links.new(rises, layer.inputs["Scale"])
    rest = node(tree, "ShaderNodeVectorMath", operation="SCALE")
    tree.links.new(clear, rest.inputs[0])
    rest.inputs["Scale"].default_value = 1 - clouds["share"]
    return wire(tree, "ShaderNodeVectorMath", rest.outputs[0], layer.outputs[0], operation="ADD").outputs[0]


def sun_behind_clouds(tree, direction, colour, least=1):
    """The same with the spot the sun makes behind the clouds, or with less of it."""
    clouds = JOB["clouds"]
    around, up = math.radians(JOB["light"]["direction"]), math.radians(JOB["light"]["height"])
    sun = (math.sin(around) * math.cos(up), -math.cos(around) * math.cos(up), math.sin(up))
    off = wire(tree, "ShaderNodeVectorMath", direction, sun, operation="DISTANCE").outputs["Value"]
    far = wire(tree, "ShaderNodeMath", off, math.radians(clouds["wide"]), operation="DIVIDE")
    square = wire(tree, "ShaderNodeMath", far.outputs[0], far.outputs[0], operation="MULTIPLY")
    falls = wire(tree, "ShaderNodeMath", square.outputs[0], -1, operation="MULTIPLY")
    spot = node(tree, "ShaderNodeVectorMath", operation="SCALE")
    spot.inputs[0].default_value = [least * one for one in clouds["spot"]]
    tree.links.new(wire(tree, "ShaderNodeMath", falls.outputs[0], operation="EXPONENT").outputs[0], spot.inputs["Scale"])
    return wire(tree, "ShaderNodeVectorMath", colour, spot.outputs[0], operation="ADD").outputs[0]


def distance(tree, direction):
    """The colour of the sky in a direction, and in the last degrees above the
    horizon and below it the one a little higher up: there the air turns dark
    and green. Returned with the height of the direction."""
    apart = wire(tree, "ShaderNodeSeparateXYZ", direction)
    raised = wire(tree, "ShaderNodeCombineXYZ", apart.outputs["X"], apart.outputs["Y"],
                  wire(tree, "ShaderNodeMath", apart.outputs["Z"], LOW, operation="MAXIMUM").outputs[0])
    of = air(tree)
    of.sun_disc = False
    tree.links.new(raised.outputs[0], of.inputs["Vector"])
    within = wire(tree, "ShaderNodeSeparateXYZ", wire(tree, "ShaderNodeVectorMath", raised.outputs[0],
                                                      operation="NORMALIZE").outputs[0])
    return behind_clouds(tree, of.outputs["Color"], within.outputs["Z"]), apart.outputs["Z"]


def sky():
    world = bpy.data.worlds.new("Sky")
    world.use_nodes = True
    tree = world.node_tree
    direction = node(tree, "ShaderNodeTexCoord").outputs["Generated"]
    far, height = distance(tree, direction)
    # What gives the light is the whole of the sky, with the sun in it.
    low = wire(tree, "ShaderNodeMath", height, LOW, operation="LESS_THAN")
    seen = wire(tree, "ShaderNodeMath", 1 if JOB["clouds"] else low.outputs[0],
                node(tree, "ShaderNodeLightPath").outputs["Is Camera Ray"], operation="MULTIPLY")
    whole = air(tree)
    all_round = whole.outputs["Color"]
    if JOB["clouds"]:
        whole.sun_disc = False
        all_round = sun_behind_clouds(tree, direction, behind_clouds(tree, all_round, height))
        far = sun_behind_clouds(tree, direction, far,
                                min(1, GLOW / (JOB["exposure"] * max(*JOB["clouds"]["spot"], 1e-9))))
        # Fine enough for the spot where the clouds are thin.
        world.cycles.sampling_method, world.cycles.sample_map_resolution = "MANUAL", 2048
    near = wire(tree, "ShaderNodeBackground", all_round)
    both = wire(tree, "ShaderNodeMixShader", seen.outputs[0], near.outputs[0],
                wire(tree, "ShaderNodeBackground", far).outputs[0])
    tree.links.new(both.outputs[0], tree.nodes["World Output"].inputs["Surface"])
    scene.world = world


def glow():
    """What gives off light of its own is as bright as a white sheet in the
    window, whatever the hour. Here it is light among the light of the sky."""
    for material in bpy.data.materials:
        for one in material.node_tree.nodes if material.use_nodes else ():
            if one.type == "BSDF_PRINCIPLED":
                one.inputs["Emission Strength"].default_value /= JOB["exposure"]


def swell(tree, place, waves, scale=1):
    """The mean of some long waves over the floor, from -1 to 1."""
    total = 0
    for across, up, begins in waves:
        along = wire(tree, "ShaderNodeVectorMath", place, (across * scale, up * scale, 0), operation="DOT_PRODUCT")
        at = wire(tree, "ShaderNodeMath", along.outputs["Value"], begins, operation="ADD")
        one = wire(tree, "ShaderNodeMath", at.outputs[0], operation="SINE")
        total = wire(tree, "ShaderNodeMath", one.outputs[0], total, operation="ADD").outputs[0]
    return wire(tree, "ShaderNodeMath", total, 1 / len(waves), operation="MULTIPLY").outputs[0]


def even(image):
    """Takes out of a picture what is lighter, darker or of another colour over a
    whole stretch of it. Where the picture lies beside itself many times, that
    would show from afar as a weave."""
    side = image.size[0]
    points = np.empty(side * side * 4, dtype=np.float32)
    image.pixels.foreach_get(points)
    points = points.reshape(side, side, 4)
    shade = points[:, :, :3]
    light = np.where(shade <= 0.04045, shade / 12.92, ((shade + 0.055) / 1.055) ** 2.4)
    field = side // FIELDS
    means = light.reshape(FIELDS, field, FIELDS, field, 3).mean((1, 3))
    # Between the middles of the fields, over the edge into the next picture.
    along = (np.arange(side) + 0.5) / field - 0.5
    first = np.floor(along).astype(int)
    share = (along - first)[:, None, None]
    down = means[first % FIELDS] * (1 - share) + means[(first + 1) % FIELDS] * share
    across = down.transpose(1, 0, 2)
    here = (across[first % FIELDS] * (1 - share) + across[(first + 1) % FIELDS] * share).transpose(1, 0, 2)
    light = np.clip(light * means.mean((0, 1)) / np.maximum(here, 1e-6), 0, 1)
    points[:, :, :3] = np.where(light <= 0.0031308, light * 12.92, 1.055 * light ** (1 / 2.4) - 0.055)
    image.pixels.foreach_set(points.ravel())
    image.update()
    image.pack()


def covered(tree, surface, ground):
    """The ground somebody chose. A loose one, such as grass, lies there twice,
    turned and in another size, in patches: no eye finds the tile in it again.
    One with a pattern lies once. Both are a little lighter and darker from
    place to place."""
    place = node(tree, "ShaderNodeNewGeometry").outputs["Position"]
    if ground["loose"] and ground["tile"] < SMALL:
        even(bpy.data.images.load(ground["color"], check_existing=True))

    def lie(turn, size):
        at = wire(tree, "ShaderNodeMapping", place, None, (0, 0, math.radians(turn)), (1 / size,) * 3)
        found = {}
        for what in ("color", "rough", "normal"):
            one = node(tree, "ShaderNodeTexImage")
            one.image = bpy.data.images.load(ground[what], check_existing=True)
            if what != "color":
                one.image.colorspace_settings.name = "Non-Color"
            tree.links.new(at.outputs[0], one.inputs[0])
            found[what] = one.outputs[0]
        # What the picture says of the slope, turned back with the picture.
        slope = wire(tree, "ShaderNodeVectorMath", found["normal"], (2, 2, 2), (-1, -1, -1), operation="MULTIPLY_ADD")
        found["normal"] = wire(tree, "ShaderNodeVectorRotate", slope.outputs[0], None, (0, 0, 1),
                               math.radians(-turn)).outputs[0]
        return found

    lies = lie(0, ground["tile"])
    if ground["loose"]:
        share = wire(tree, "ShaderNodeMapRange", swell(tree, place, PATCHES, 1 / ground["tile"]), -0.12, 0.12,
                     interpolation_type="SMOOTHSTEP").outputs[0]
        other = lie(TURN, ground["tile"] * LARGER)
        for what in lies:
            mixed = node(tree, "ShaderNodeMix", data_type="VECTOR")
            tree.links.new(share, mixed.inputs[0])
            tree.links.new(lies[what], mixed.inputs[4])
            tree.links.new(other[what], mixed.inputs[5])
            lies[what] = mixed.outputs[1]
    tone = wire(tree, "ShaderNodeMath", swell(tree, place, BROAD), 0.15, 1, operation="MULTIPLY_ADD")
    tint = node(tree, "ShaderNodeVectorMath", operation="SCALE")
    tree.links.new(lies["color"], tint.inputs[0])
    tree.links.new(tone.outputs[0], tint.inputs["Scale"])
    tree.links.new(tint.outputs[0], surface.inputs["Base Color"])
    tree.links.new(lies["rough"], surface.inputs["Roughness"])
    tree.links.new(wire(tree, "ShaderNodeVectorMath", lies["normal"], operation="NORMALIZE").outputs[0],
                   surface.inputs["Normal"])


def floor():
    """The floor of the window. Far behind the things it goes over into the sky
    above the horizon."""
    corners = [o.matrix_world @ Vector(c) for o in scene.objects if o.type == "MESH" for c in o.bound_box]
    reach = max([10, *(max(abs(c.x), abs(c.y)) for c in corners)])
    far = 1000 * reach
    mesh = bpy.data.meshes.new("Floor")
    mesh.from_pydata([(-far, -far, 0), (far, -far, 0), (far, far, 0), (-far, far, 0)], [], [(0, 1, 2, 3)])
    material = bpy.data.materials.new("Floor")
    material.use_nodes = True
    tree = material.node_tree
    surface = tree.nodes["Principled BSDF"]
    if JOB["ground"]:
        covered(tree, surface, JOB["ground"])
    else:
        surface.inputs["Base Color"].default_value = (0.184, 0.174, 0.159, 1)  # #77746f
        surface.inputs["Roughness"].default_value = 0.95
    onward = wire(tree, "ShaderNodeVectorMath", node(tree, "ShaderNodeNewGeometry").outputs["Incoming"], (-1, -1, -1),
                  operation="MULTIPLY")
    path = node(tree, "ShaderNodeLightPath")
    share = wire(tree, "ShaderNodeMapRange", path.outputs["Ray Length"], 2 * reach, 20 * reach,
                 interpolation_type="SMOOTHSTEP")
    seen = wire(tree, "ShaderNodeMath", share.outputs["Result"], path.outputs["Is Camera Ray"], operation="MULTIPLY")
    both = wire(tree, "ShaderNodeMixShader", seen.outputs[0], surface.outputs[0],
                wire(tree, "ShaderNodeEmission", distance(tree, onward.outputs[0])[0]).outputs[0])
    tree.links.new(both.outputs[0], tree.nodes["Material Output"].inputs["Surface"])
    mesh.materials.append(material)
    scene.collection.objects.link(bpy.data.objects.new("Floor", mesh))


def eye():
    camera = bpy.data.cameras.new("View")
    if JOB["eye"].get("lens"):
        # As the window counts it, along the longer side of the picture.
        camera.sensor_fit, camera.sensor_width, camera.lens = "AUTO", 36, JOB["eye"]["lens"]
    else:
        camera.sensor_fit = "VERTICAL"
        camera.angle_y = math.radians(JOB["eye"]["fov"])
    camera.shift_x = JOB["eye"]["shift"]
    camera.clip_start, camera.clip_end = 0.005, 10000
    o = bpy.data.objects.new("View", camera)
    flat = JOB["eye"]["matrix"]
    o.matrix_world = UPRIGHT @ Matrix([flat[i::4] for i in range(4)])
    scene.collection.objects.link(o)
    scene.camera = o
    if JOB.get("path"):
        travel(o, camera, JOB["path"])


def travel(o, camera, path):
    """The camera goes the way the window computed, one key for each picture,
    so that nothing is smoothed in between that the window did not show."""
    bpy.context.preferences.edit.keyframe_new_interpolation_type = "LINEAR"
    o.rotation_mode = "QUATERNION"
    before = None
    for number, frame in enumerate(path["frames"], start=1):
        flat = frame["matrix"]
        o.matrix_world = UPRIGHT @ Matrix([flat[i::4] for i in range(4)])
        turn = o.rotation_quaternion.copy()
        # The same turn, the short way from the one before.
        if before is not None and turn.dot(before) < 0:
            turn.negate()
            o.rotation_quaternion = turn
        before = turn
        o.keyframe_insert("location", frame=number)
        o.keyframe_insert("rotation_quaternion", frame=number)
        camera.lens = frame["lens"]
        camera.keyframe_insert("lens", frame=number)
    scene.render.fps, scene.render.fps_base = path["rate"], 1
    scene.frame_start, scene.frame_end = 1, len(path["frames"])
    scene.frame_set(1)


def as_film():
    """What Render Animation writes: an MP4 beside the file."""
    render = scene.render
    render.image_settings.file_format = "FFMPEG"
    render.ffmpeg.format, render.ffmpeg.codec = "MPEG4", "H264"
    render.ffmpeg.constant_rate_factor, render.ffmpeg.ffmpeg_preset = "HIGH", "GOOD"
    render.filepath = "//scene_"


def device():
    """The card, where Blender finds one it can compute on, else the processor.
    Only the picture takes it: that run alone holds the lease of the card."""
    if not JOB.get("picture"):
        return "CPU"
    preferences = bpy.context.preferences.addons["cycles"].preferences
    for kind in ("OPTIX", "CUDA", "HIP", "METAL", "ONEAPI"):
        try:
            preferences.compute_device_type = kind
        except TypeError:
            continue
        preferences.get_devices()
        cards = [d for d in preferences.devices if d.type == kind]
        if cards:
            for d in preferences.devices:
                d.use = d.type == kind
            scene.cycles.device = "GPU"
            return f"{kind} {cards[0].name}"
    scene.cycles.device = "CPU"
    return "CPU"


def set_up():
    render, cycles = scene.render, scene.cycles
    render.engine = "CYCLES"
    render.resolution_x, render.resolution_y = JOB["size"]
    render.resolution_percentage = 100
    cycles.samples = 256
    cycles.use_adaptive_sampling, cycles.adaptive_threshold = True, 0.02
    cycles.use_denoising = True
    cycles.time_limit = SECONDS
    cycles.max_bounces, cycles.transparent_max_bounces = 8, 24
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"


def meter():
    """How bright the picture becomes: as in the window, or, where a picture of
    96 points across says that it would be dark, with its middle at BRIGHT."""
    render, cycles = scene.render, scene.cycles
    was = render.resolution_x, render.resolution_y, cycles.samples, render.image_settings.file_format
    share = 96 / max(was[:2])
    render.resolution_x, render.resolution_y = (max(16, round(side * share)) for side in was[:2])
    cycles.samples = 32
    render.image_settings.file_format = "OPEN_EXR"
    render.filepath = os.path.join(os.path.dirname(JOB["mesh"]), "meter.exr")
    bpy.ops.render.render(write_still=True)
    picture = bpy.data.images.load(render.filepath)
    points = np.array(picture.pixels[:], dtype=np.float64).reshape(-1, 4)[:, :3]
    bpy.data.images.remove(picture)
    os.remove(render.filepath)
    render.resolution_x, render.resolution_y, cycles.samples, render.image_settings.file_format = was
    light = points @ (0.2126, 0.7152, 0.0722)
    # The sun itself and what glitters are left out.
    middle = math.exp(np.log(np.clip(light, 1e-6, np.percentile(light, 98))).mean())
    dark = middle * JOB["exposure"] < BRIGHT / 20
    scene.view_settings.exposure = max(-10, min(10, math.log2(BRIGHT / middle if dark else JOB["exposure"])))


named()
glow()
sky()
floor()
eye()
set_up()
print("DEVICE", device(), flush=True)
meter()
if JOB.get("picture"):
    settings = scene.render.image_settings
    settings.file_format, settings.quality = "JPEG", 92
    scene.render.filepath = JOB["picture"]
    bpy.ops.render.render(write_still=True)
if JOB.get("file"):
    if JOB.get("path"):
        as_film()
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=JOB["file"], compress=True, copy=True)
