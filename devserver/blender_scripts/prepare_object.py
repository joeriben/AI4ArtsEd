"""
Makes an object of the 3D window out of a model as its author published it
(download_scene3d_library.sh calls it once for each such object):

    blender --background --factory-startup --python-exit-code 1 \
            --python prepare_object.py -- job.json

What comes out is one binary glTF a browser opens quickly and a picture of it:
the object stands on the floor in the middle of its place, faces +z as glTF
counts, has its real measure in metres, at most `faces` triangles, and textures
that together have at most `pixels` million pixels. A figure with bones is written in the pose it is
asked for and has none afterwards.

job.json: {"model": path, "glb": path, "picture": path,
           "animation": path or absent (an FBX whose figure has the pose),
           "how": {…}} with, all optional,
  length   the longest side in metres
  height   the height in metres (one of the two, or the model's own measure)
  turn     degrees about the upright axis, so that it faces the viewer
  tip      [x, y, z] degrees, for a model that lies on its side
  faces    triangles that stay (default 60000)
  pixels   million pixels all its textures have together (default 8)
  drop     words; what has one of them in its name is left out
  keep     words; only what has one of them in its name stays
  frame    the frame of the animation the pose is taken from
  below    metres the model reaches under the floor (a root, a foundation)
  leaves   for trees and grass: a connected piece of at most this many points
           is a leaf, and leaves are thinned out whole
  apart    made coarser mesh by mesh, where small parts would otherwise be
           kept at the cost of the large ones
  cut      metres (of the finished object) taken off at its foot
  pieces   how many of the connected pieces stay, the largest first: a scan
           often has the colour chart it was measured with beside it
  hang     the tail hangs, for an animal whose bones rest with it stretched out
  matte    true: no metal, a surface that does not shine

Everything here runs on the processor. The card belongs to the admission gate,
and nothing in this file asks for it.

Location: devserver/blender_scripts/prepare_object.py
"""
import json
import math
import os
import struct
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

with open(sys.argv[sys.argv.index("--") + 1], encoding="utf-8") as f:
    JOB = json.load(f)
HOW = JOB.get("how") or {}
FACES = HOW.get("faces", 60000)
PIXELS = HOW.get("pixels", 8)

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene


def meshes():
    return [o for o in scene.objects if o.type == "MESH"]


def plain(path):
    """Models of before 2021 often say their surfaces by gloss and not by
    metal (KHR_materials_pbrSpecularGlossiness), which neither Blender nor the
    browser reads any more: they come out white or black. The colour is the
    same texture under another name, so the file is written anew with it."""
    with open(path, "rb") as f:
        whole = f.read()
    if whole[:4] != b"glTF":
        return path
    long = struct.unpack("<I", whole[12:16])[0]
    inside = json.loads(whole[20:20 + long])
    changed = False
    for material in inside.get("materials", []):
        gloss = material.get("extensions", {}).pop("KHR_materials_pbrSpecularGlossiness", None)
        if gloss is None:
            continue
        changed = True
        surface = {"metallicFactor": 0, "roughnessFactor": min(1, max(0.35, 1 - 0.6 * gloss.get("glossinessFactor", 1)))}
        if "diffuseTexture" in gloss:
            surface["baseColorTexture"] = gloss["diffuseTexture"]
        if "diffuseFactor" in gloss:
            surface["baseColorFactor"] = gloss["diffuseFactor"]
        # A metal says its colour by what it throws back, not by what it is.
        shine, body = gloss.get("specularFactor", [1, 1, 1]), gloss.get("diffuseFactor", [1, 1, 1, 1])
        shines = gloss.get("specularGlossinessTexture")
        if max(body[:3]) < 0.5 < max(shine) and (not shines or shines.get("index") == gloss.get("diffuseTexture", {}).get("index")):
            surface["baseColorFactor"] = [*shine, *body[3:]]
            surface["metallicFactor"] = 0 if shines else 0.8
        material["pbrMetallicRoughness"] = surface
    if not changed:
        return path
    for key in ("extensionsUsed", "extensionsRequired"):
        inside[key] = [e for e in inside.get(key, []) if e != "KHR_materials_pbrSpecularGlossiness"]
        if not inside[key]:
            del inside[key]
    text = json.dumps(inside).encode()
    text += b" " * (-len(text) % 4)
    rest = whole[20 + long:]
    other = JOB["glb"] + ".plain.glb"
    with open(other, "wb") as f:
        f.write(b"glTF" + struct.pack("<II", 2, 20 + len(text) + len(rest)) + struct.pack("<I", len(text)) + b"JSON" + text + rest)
    return other


def bring_in(path):
    before = set(bpy.data.objects)
    if path.lower().endswith(".fbx"):
        bpy.ops.import_scene.fbx(filepath=path, use_image_search=True)
    else:
        file = plain(path)
        bpy.ops.import_scene.gltf(filepath=file)
        if file != path:
            os.remove(file)
    return [o for o in bpy.data.objects if o not in before]


# ── The pose ────────────────────────────────────────────────────────────────

def take_pose(path, armature, frame):
    """The bones of one figure, turned as those of another at a frame. The
    figures of a set share the names and the axes of their bones, neither their
    height nor the pose they rest in: each bone takes over how the other one is
    turned in space and keeps the place its own parent gives it."""
    def called_as(bone):
        # "Bip01 L Hand" of the one is "Bip02 L Hand" of the other.
        return bone.name.split(" ", 1)[-1]

    came = bring_in(path)
    known = {called_as(b) for b in armature.pose.bones}
    other = next(o for o in came if o.type == "ARMATURE" and any(called_as(b) in known for b in o.pose.bones))
    scene.frame_set(frame)
    bpy.context.view_layer.update()
    turned = {called_as(b): (other.matrix_world @ b.matrix).to_3x3().normalized() for b in other.pose.bones}
    if armature.animation_data:
        armature.animation_data_clear()
    back = armature.matrix_world.to_3x3().normalized().inverted()

    def follow(bone):
        if called_as(bone) in turned:
            bone.matrix = Matrix.Translation(bone.head) @ (back @ turned[called_as(bone)]).to_4x4()
            bpy.context.view_layer.update()
        for child in bone.children:
            follow(child)

    for bone in armature.pose.bones:
        if bone.parent is None:
            follow(bone)
    for one in came:
        bpy.data.objects.remove(one)


def hang_tail(armature):
    """The bones of a tail, turned so that they point down and a little back."""
    tail = [b for b in armature.pose.bones if "tail" in b.name.lower() and "nub" not in b.name.lower()]
    for bone in tail:
        here = armature.matrix_world @ bone.matrix
        way = (armature.matrix_world @ bone.tail) - (armature.matrix_world @ bone.head)
        if way.length < 1e-6:
            continue
        back = Vector((way.x, way.y, 0))
        back = back.normalized() if back.length > 1e-6 else Vector((0, 1, 0))
        want = (back * 0.3 + Vector((0, 0, -1))).normalized()
        turn = way.normalized().rotation_difference(want).to_matrix().to_4x4()
        place = Matrix.Translation(here.translation)
        bone.matrix = armature.matrix_world.inverted() @ place @ turn @ place.inverted() @ here
        bpy.context.view_layer.update()


def freeze():
    """Every mesh as it is seen at the frame: bones, shape keys and modifiers
    worked in, nothing left that moves."""
    seen = bpy.context.evaluated_depsgraph_get()
    for o in meshes():
        shown = bpy.data.meshes.new_from_object(o.evaluated_get(seen), preserve_all_data_layers=True, depsgraph=seen)
        place = o.matrix_world.copy()
        still = bpy.data.objects.new(o.name, shown)
        scene.collection.objects.link(still)
        still.matrix_world = place
        bpy.data.objects.remove(o)


# ── What an FBX says too little about ───────────────────────────────────────

def clothe(folder):
    """The figures and animals of a set come as FBX with their textures beside
    them: <what>_<part>_color, …_normal. The materials are made new out of
    them, each with the texture that shares the most words with its name."""
    there = sorted(os.listdir(folder))
    colours = [n for n in there if "_color" in n.lower()]

    def load(name, what="sRGB"):
        image = bpy.data.images.load(os.path.join(folder, name), check_existing=True)
        image.colorspace_settings.name = what
        return image

    def words(name):
        return set(name.lower().replace("-", "_").split("_"))

    for material in {s.material for o in meshes() for s in o.material_slots if s.material}:
        name = max(colours, key=lambda n: len(words(n.lower().split("_color")[0]) & words(material.name)))
        material.use_nodes = True
        tree = material.node_tree
        tree.nodes.clear()
        surface = tree.nodes.new("ShaderNodeBsdfPrincipled")
        out = tree.nodes.new("ShaderNodeOutputMaterial")
        tree.links.new(surface.outputs[0], out.inputs[0])
        surface.inputs["Roughness"].default_value = 0.8
        node = tree.nodes.new("ShaderNodeTexImage")
        node.image = load(name)
        tree.links.new(node.outputs["Color"], surface.inputs["Base Color"])
        if "opacity" in name.lower():
            tree.links.new(node.outputs["Alpha"], surface.inputs["Alpha"])
            continue
        bumps = name.lower().replace("_color", "_normal")
        bumps = next((n for n in there if n.lower() == bumps), None)
        if bumps:
            node = tree.nodes.new("ShaderNodeTexImage")
            node.image = load(bumps, "Non-Color")
            way = tree.nodes.new("ShaderNodeNormalMap")
            tree.links.new(node.outputs["Color"], way.inputs["Color"])
            tree.links.new(way.outputs["Normal"], surface.inputs["Normal"])


# ── Measure and place ───────────────────────────────────────────────────────

def corners():
    """The box around what is seen, from the points themselves: the box of a
    turned object is larger than the object."""
    low, high = Vector((math.inf,) * 3), Vector((-math.inf,) * 3)
    for o in meshes():
        for v in o.data.vertices:
            p = o.matrix_world @ v.co
            for i in range(3):
                low[i], high[i] = min(low[i], p[i]), max(high[i], p[i])
    return low, high


def everywhere(change):
    for o in meshes():
        o.data.transform(change @ o.matrix_world)
        if (change @ o.matrix_world).determinant() < 0:
            o.data.flip_normals()
        o.matrix_world = Matrix.Identity(4)


def triangles():
    return sum(len(p.vertices) - 2 for o in meshes() for p in o.data.polygons)


# ── Fewer triangles, smaller textures ───────────────────────────────────────

def coloured():
    """Colours that lie on the points and not in a picture, put to use where
    the importer has left them aside."""
    for o in meshes():
        if not o.data.color_attributes:
            continue
        for slot in o.material_slots:
            tree = slot.material and slot.material.node_tree
            node = tree and next((n for n in tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
            if node and not node.inputs["Base Color"].is_linked:
                colour = tree.nodes.new("ShaderNodeVertexColor")
                colour.layer_name = o.data.color_attributes[0].name
                tree.links.new(colour.outputs["Color"], node.inputs["Base Color"])


def together():
    """All meshes as one, so that a browser draws the object in as many strokes
    as it has materials. A mesh that has no colours of its own becomes white
    where another has some."""
    all_of_them = meshes()
    colours = {a.name: (a.data_type, a.domain) for o in all_of_them for a in o.data.color_attributes}
    for o in all_of_them:
        for name, kind in colours.items():
            if name not in o.data.color_attributes:
                new = o.data.color_attributes.new(name, *kind)
                new.data.foreach_set("color", np.ones(len(new.data) * 4, dtype=np.float32))
        # A texture is laid by the first map of each mesh, whatever it is called.
        if o.data.uv_layers:
            o.data.uv_layers[0].name = "UVMap"
    one = all_of_them[0]
    if len(all_of_them) > 1:
        with bpy.context.temp_override(object=one, active_object=one, selected_objects=all_of_them,
                                       selected_editable_objects=all_of_them):
            bpy.ops.object.join()
    return one


def weld(o):
    """A file for a browser has each point several times, once for every seam
    of the texture. Made coarser like that, the surface tears open along them."""
    with bpy.context.temp_override(object=o, active_object=o, selected_objects=[o]):
        if o.data.has_custom_normals:
            bpy.ops.mesh.customdata_custom_splitnormals_clear()
    b = bmesh.new()
    b.from_mesh(o.data)
    bmesh.ops.remove_doubles(b, verts=b.verts, dist=max(o.dimensions) * 1e-5)
    b.to_mesh(o.data)
    b.free()


def smooth(o):
    o.data.polygons.foreach_set("use_smooth", np.ones(len(o.data.polygons), dtype=bool))
    if hasattr(o.data, "set_sharp_from_angle"):
        o.data.set_sharp_from_angle(angle=math.radians(50))
    else:
        o.data.use_auto_smooth, o.data.auto_smooth_angle = True, math.radians(50)
    o.data.update()


def islands(o):
    """For every point the number of the connected piece it belongs to."""
    edges = np.empty(len(o.data.edges) * 2, dtype=np.int64)
    o.data.edges.foreach_get("vertices", edges)
    edges = edges.reshape(-1, 2)
    label = np.arange(len(o.data.vertices))
    while True:
        low = np.minimum(label[edges[:, 0]], label[edges[:, 1]])
        new = label.copy()
        np.minimum.at(new, edges[:, 0], low)
        np.minimum.at(new, edges[:, 1], low)
        new = new[new]
        if np.array_equal(new, label):
            return np.unique(label, return_inverse=True)[1]
        label = new


def leave(o, stays):
    """Only the points that stay, with the faces between them."""
    b = bmesh.new()
    b.from_mesh(o.data)
    b.verts.ensure_lookup_table()
    bmesh.ops.delete(b, geom=[b.verts[i] for i in np.flatnonzero(~stays)], context="VERTS")
    b.to_mesh(o.data)
    b.free()


def largest(o, count):
    piece = islands(o)
    place = np.empty(len(o.data.vertices) * 3, dtype=np.float32)
    o.data.vertices.foreach_get("co", place)
    place = place.reshape(-1, 3)
    low, high = np.full((piece.max() + 1, 3), np.inf), np.full((piece.max() + 1, 3), -np.inf)
    np.minimum.at(low, piece, place)
    np.maximum.at(high, piece, place)
    leave(o, np.isin(piece, np.argsort(np.linalg.norm(high - low, axis=1))[::-1][:count]))


def coarser(o, share):
    if share >= 1:
        return
    less = o.modifiers.new("less", "DECIMATE")
    less.ratio = share
    less.use_collapse_triangulate = True
    with bpy.context.temp_override(object=o, active_object=o, selected_objects=[o]):
        bpy.ops.object.modifier_apply(modifier=less.name)


def weight(o):
    return sum(len(p.vertices) - 2 for p in o.data.polygons)


def thin_tree(o, most):
    """A tree is a trunk and thousands of loose leaves. An edge of a leaf cannot
    be taken out without the leaf, so whole leaves go, and those that stay grow
    until they cover as much as all did. Wood is made coarser by itself."""
    piece = islands(o)
    size = np.bincount(piece)
    leaf = size[piece] <= HOW["leaves"]
    if leaf.all() or not leaf.any():
        return coarser(o, most / weight(o))
    wood = o.copy()
    wood.data = o.data.copy()
    scene.collection.objects.link(wood)
    leave(wood, ~leaf)
    leave(o, leaf)
    share = min(1, max(0.7 * most, most - weight(wood)) / weight(o))
    piece = islands(o)
    size = np.bincount(piece)
    place = np.empty(len(piece) * 3, dtype=np.float64)
    o.data.vertices.foreach_get("co", place)
    place = place.reshape(-1, 3)
    middle = np.stack([np.bincount(piece, place[:, i]) / size for i in range(3)], axis=1)[piece]
    o.data.vertices.foreach_set("co", (middle + (place - middle) * min(4, share ** -0.5)).ravel())
    leave(o, np.random.default_rng(1).random(len(size))[piece] < share)
    coarser(wood, (most - weight(o)) / weight(wood))
    together()


def thin(most):
    have = triangles()
    if have <= most:
        return
    for o in meshes():
        weld(o)
        if HOW.get("leaves"):
            thin_tree(o, most)
        else:
            coarser(o, most / have)
    for o in meshes():
        smooth(o)


def glaze():
    """Glass as something one looks through, not as something that bends light:
    a browser draws the whole scene once more for each such thing."""
    for material in bpy.data.materials:
        node = material.node_tree and next((n for n in material.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        through = node and (node.inputs.get("Transmission Weight") or node.inputs.get("Transmission"))
        if not through or not (through.is_linked or through.default_value > 0.05):
            continue
        for link in list(through.links):
            material.node_tree.links.remove(link)
        through.default_value = 0
        if not node.inputs["Alpha"].is_linked:
            node.inputs["Alpha"].default_value = min(node.inputs["Alpha"].default_value, 0.3)
            material.blend_method = "BLEND"


def shrink(budget):
    """All the textures of an object together have at most this many million
    pixels: what shows the colour gets the larger part, and no side is longer
    than 2048. Twenty materials with large textures each would weigh on a
    tablet like twenty objects."""
    colours, others = set(), set()
    for material in {s.material for o in meshes() for s in o.material_slots if s.material and s.material.node_tree}:
        for node in material.node_tree.nodes:
            if node.type != "TEX_IMAGE" or not node.image or not node.outputs[0].is_linked and not node.outputs[1].is_linked:
                continue
            shown = any(link.to_socket.name in ("Base Color", "Color", "A", "B", "Color1", "Color2", "Emission Color")
                        and link.to_node.type != "NORMAL_MAP" for link in node.outputs[0].links)
            (colours if shown else others).add(node.image)
    others -= colours

    def fitted(image, side):
        longest = max(*image.size, 1)
        by = min(1, side / longest)
        return max(1, round(image.size[0] * by)), max(1, round(image.size[1] * by))

    for side in (2048, 1024, 512, 256):
        plan = [(i, fitted(i, side)) for i in colours] + [(i, fitted(i, side / 2)) for i in others]
        if sum(w * h for _, (w, h) in plan) <= budget * 2 ** 20:
            break
    for image, (wide, high) in plan:
        if (wide, high) != tuple(image.size):
            image.scale(wide, high)


def soften():
    for material in bpy.data.materials:
        node = material.node_tree and next((n for n in material.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if not node:
            continue
        for name, value in (("Metallic", 0.0), ("Roughness", 0.85)):
            for link in list(node.inputs[name].links):
                material.node_tree.links.remove(link)
            node.inputs[name].default_value = value


# ── The picture ─────────────────────────────────────────────────────────────

def photograph(path, side=256):
    """As the library shows it: from the front, a little from the right and
    from above, in even light on nothing."""
    low, high = corners()
    middle, reach = (low + high) / 2, max((high - low).length / 2, 1e-4)
    camera = bpy.data.objects.new("camera", bpy.data.cameras.new("camera"))
    scene.collection.objects.link(camera)
    scene.camera = camera
    camera.data.type = "ORTHO"
    way = Vector((math.sin(math.radians(28)), -math.cos(math.radians(28)), 0.34)).normalized()
    camera.location = middle + way * reach * 6
    camera.rotation_euler = (-way).to_track_quat("-Z", "Y").to_euler()
    camera.data.clip_start, camera.data.clip_end = reach / 100, reach * 20
    bpy.context.view_layer.update()
    back = camera.matrix_world.inverted()
    seen = [back @ Vector((x, y, z)) for x in (low.x, high.x) for y in (low.y, high.y) for z in (low.z, high.z)]
    camera.data.ortho_scale = 1.04 * max(
        max(p.x for p in seen) - min(p.x for p in seen), max(p.y for p in seen) - min(p.y for p in seen))
    for degrees, height, strength in ((-35, 45, 3.2), (70, 20, 1.1)):
        sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
        sun.data.energy, sun.data.angle = strength, 0.3
        sun.rotation_euler = (math.radians(90 - height), 0, math.radians(degrees))
        scene.collection.objects.link(sun)
    world = bpy.data.worlds.new("world")
    scene.world = world
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[0].default_value = (0.9, 0.95, 1, 1)
    world.node_tree.nodes["Background"].inputs[1].default_value = 0.75
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 48
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 4
    scene.cycles.transparent_max_bounces = 24
    scene.view_settings.view_transform = "Standard"
    scene.render.film_transparent = True
    scene.render.resolution_x = scene.render.resolution_y = side
    scene.render.image_settings.file_format = "WEBP"
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.image_settings.quality = 85
    scene.render.filepath = path
    scene.render.use_file_extension = False
    bpy.ops.render.render(write_still=True)


# ── One after the other ─────────────────────────────────────────────────────

came = bring_in(JOB["model"])
armature = next((o for o in came if o.type == "ARMATURE"), None)
if JOB["model"].lower().endswith(".fbx"):
    clothe(os.path.dirname(JOB["model"]))
if JOB.get("animation") and armature:
    take_pose(JOB["animation"], armature, int(HOW.get("frame", 1)))
elif "frame" in HOW:
    scene.frame_set(int(HOW["frame"]))
if HOW.get("hang") and armature:
    hang_tail(armature)
bpy.context.view_layer.update()

words = [w.lower() for w in HOW.get("drop", [])]
only = [w.lower() for w in HOW.get("keep", [])]


def called(o):
    """By its own name, by those it hangs under and by what it is made of."""
    names, up = [], o
    while up:
        names.append(up.name)
        up = up.parent
    return " ".join(names + [s.material.name for s in o.material_slots if s.material]).lower()


# The importer draws a bone as a ball; the ball is no part of the model.
balls = {b.custom_shape for o in scene.objects if o.type == "ARMATURE" for b in o.pose.bones if b.custom_shape}
for o in list(meshes()):
    names = called(o)
    if o in balls or o.hide_render or any(w in names for w in words) or (only and not any(w in names for w in only)):
        bpy.data.objects.remove(o)
if not meshes():
    raise SystemExit("nothing is left of the model")
freeze()
for o in [o for o in scene.objects if o.type != "MESH"]:
    bpy.data.objects.remove(o)

everywhere(Matrix.Identity(4))
coloured()
if HOW.get("apart"):
    thin(FACES)
object_itself = together()
if HOW.get("pieces"):
    weld(object_itself)
    smooth(object_itself)
    largest(object_itself, HOW["pieces"])
tip = HOW.get("tip") or (0, 0, 0)
everywhere(Matrix.Rotation(math.radians(HOW.get("turn", 0)), 4, "Z")
           @ Matrix.Rotation(math.radians(tip[2]), 4, "Z") @ Matrix.Rotation(math.radians(tip[1]), 4, "Y")
           @ Matrix.Rotation(math.radians(tip[0]), 4, "X"))
low, high = corners()
size = high - low
by = HOW["height"] / size.z if "height" in HOW else HOW["length"] / max(size) if "length" in HOW else 1
everywhere(Matrix.Scale(by, 4) @ Matrix.Translation(-Vector(((low.x + high.x) / 2, (low.y + high.y) / 2, low.z))))
if HOW.get("cut"):
    for o in meshes():
        b = bmesh.new()
        b.from_mesh(o.data)
        bmesh.ops.bisect_plane(b, geom=b.verts[:] + b.edges[:] + b.faces[:], plane_co=(0, 0, HOW["cut"]),
                               plane_no=(0, 0, 1), clear_inner=True)
        b.to_mesh(o.data)
        b.free()
    low, high = corners()
    everywhere(Matrix.Translation(-Vector(((low.x + high.x) / 2, (low.y + high.y) / 2, low.z))))
everywhere(Matrix.Translation((0, 0, -HOW.get("below", 0))))
thin(FACES)
glaze()
shrink(PIXELS)
if HOW.get("matte"):
    soften()

object_itself.name = "object"
bpy.context.view_layer.update()
bpy.ops.export_scene.gltf(
    filepath=JOB["glb"], export_format="GLB", export_image_format="JPEG", export_jpeg_quality=85,
    export_animations=False, export_skins=False, export_morph=False, export_cameras=False, export_lights=False,
    export_apply=True, export_yup=True)
low, high = corners()
photograph(JOB["picture"])
size = high - low
print("PREPARED " + json.dumps({
    "size": [round(size.x, 3), round(size.y, 3), round(size.z, 3)], "triangles": triangles(),
    "materials": len({s.material for o in meshes() for s in o.material_slots}), "bytes": os.path.getsize(JOB["glb"])}))
