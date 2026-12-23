"""
The 3D window of the flow: its library, and the dialogue that changes its scene
(views/x2x_flow.vue, components/Scene3dEditor.vue, 2026-12-16).

Somebody builds a scene out of single objects: what lies on the table as a 3D
card, what the library holds, and what the model builds where the library holds
nothing of the kind. They move it by hand, or they say what is to change. This module answers the saying.

ONE CHANGE PER MESSAGE. The model is handed the scene as numbers, what was said
and changed before, and the new message, and it answers with one change, or
with none and a question. What somebody builds here they build step by step and
can take back step by step. The answer's form holds that, not a request in the
prompt: there is room for one change in it. A message that describes a whole
scene becomes a list of its objects first, which the person sees and changes
before any of them is made (scene3d_list.py).

The model writes no program. A change is one of a short list of acts with
numbers (read_change), and the browser carries it out; an object it builds is a
description out of named parts and simple solids (scene3d_parts.py). What the
model says it did reaches nobody: the surface measures the change it made and
names that.

Nothing is kept here. The scene and the conversation live in the window and end
with it; every request brings what it needs.

The model is the one set for program code (CODING_MODEL), with the fallback the
settings name for it.
"""
from __future__ import annotations

import json
import logging
import math
import re
from functools import lru_cache
from pathlib import Path
from typing import Callable, Dict, List, Optional, Tuple, TypeVar

import config
from my_app.services.scene3d_parts import GRAMMAR, Unbuildable, read_make, read_parts

logger = logging.getLogger(__name__)
T = TypeVar("T")

ROLE = "CODING_MODEL"
CATALOGUE = Path(__file__).resolve().parents[2] / "config" / "scene3d_library.json"

# How far from the middle of the floor an object may stand, in metres. A street
# with a church and a ship at its end has room (useScene3dStage.ts, FLOOR).
FLOOR = 60.0

# The sides of an object, as the person in front of the scene sees them.
SIDES = ("left", "right", "front", "behind")

# The window numbers its things and their parts: "2", "2.4". An id of any other
# shape would be words that reach the model past the intake.
ID = re.compile(r"[0-9]{1,6}(\.[0-9]{1,6})?")
# What a person drew into the library out of the favourites, numbered by the
# window for one turn, and what each kind is for the model.
OWN_ID = re.compile(r"own[0-9]{1,6}")
OWN_KINDS = {"3d": "object", "image": "picture", "video": "video"}


class BadRequest(ValueError):
    """The body of a request does not describe a scene."""


class UnreadableAnswer(ValueError):
    """The model's answer is no change this window can carry out. The message is
    handed back to the model once."""


# ── The library ─────────────────────────────────────────────────────────────

@lru_cache(maxsize=1)
def _catalogue() -> Dict[str, dict]:
    """The objects by their ids, each with what holds for all of its source:
    where it is found there (`page`), and whether it was made lighter for the
    browser (`reduced`), which CC BY asks to be said."""
    with open(CATALOGUE, encoding="utf-8") as f:
        catalogue = json.load(f)
    return {thing["id"]: {"authors": source.get("authors") or [], "license": source["license"], "turn": source.get("turn"),
                           "long": None, "parts": [], "title": None, "ground": None}
            | thing | {"source": source["name"], "reduced": "how" in thing,
                       "page": source["page"].format(id=thing["id"], asset=thing.get("asset"))}
            for thing in catalogue["things"] for source in [catalogue["sources"][thing["source"]]]}


def file_of(thing: dict) -> str:
    """The file an object opens with. Poly Haven names it by the object, Blender
    makes the others (download_scene3d_library.sh). A ground has pictures, the
    smooth floor none but its small one."""
    if thing["ground"]:
        return "color.jpg" if "tile" in thing["ground"] else "thumb.webp"
    return "model.glb" if "how" in thing else f"{thing['id']}_1k.gltf"


def folder_of(thing_id: str) -> Optional[Path]:
    """The folder of a catalogued object, None for any other name."""
    return Path(config.SCENE3D_LIBRARY_DIR) / thing_id if thing_id in _catalogue() else None


def library() -> List[dict]:
    """The catalogued objects that are installed here, folder by folder."""
    return [t for t in _catalogue().values()
            if (Path(config.SCENE3D_LIBRARY_DIR) / t["id"] / file_of(t)).is_file()]


# The floor a scene begins with.
PLAIN = "plain_floor"


def ground_of(thing_id: str) -> Optional[dict]:
    """A ground as Blender lays it (blender_scripts/scene_in_blender.py): its
    pictures on this machine, and whose they are. None for the smooth floor."""
    thing = _catalogue().get(thing_id) if isinstance(thing_id, str) else None
    if not thing or not thing["ground"]:
        raise BadRequest("the ground is none of the library")
    if "tile" not in thing["ground"]:
        return None
    folder = folder_of(thing_id)
    pictures = {name: str(folder / f"{name}.jpg") for name in ("color", "normal", "rough")}
    if not all(Path(picture).is_file() for picture in pictures.values()):
        raise BadRequest(f"the ground {thing_id} is not installed")
    from_whom = " · ".join(filter(None, (thing["source"], ", ".join(thing["authors"]), thing["license"])))
    return {**pictures, "tile": thing["ground"]["tile"], "loose": thing["ground"]["loose"],
            "origin": f"{thing['what']}: {from_whom}" if from_whom else ""}


# ── What the window sends ───────────────────────────────────────────────────

def _finite(value) -> Optional[float]:
    """A JSON number as a float, None for anything else. An integer too large
    for a float raises in `float` and in `math.isfinite` alike."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    try:
        value = float(value)
    except OverflowError:
        return None
    return value if math.isfinite(value) else None


def _number(value, what: str) -> float:
    number = _finite(value)
    if number is None:
        raise BadRequest(f"{what} is not a number")
    return round(number, 3)


def _numbers(value, count: int, what: str) -> List[float]:
    if not isinstance(value, list) or len(value) != count:
        raise BadRequest(f"{what} is not a list of {count} numbers")
    return [_number(v, what) for v in value]


def read_text(value, what: str) -> str:
    """A text of the request. Half of a character (a browser cuts an emoji in
    two where it counts in UTF-16) has no bytes and is left out."""
    if not isinstance(value, str):
        raise BadRequest(f"{what} is not a text")
    return value.encode("utf-8", "ignore").decode("utf-8").strip()


def _id(value, what: str) -> str:
    if not isinstance(value, str) or not ID.fullmatch(value):
        raise BadRequest(f"{what} is not an id")
    return value


def _piece(raw, what: str) -> dict:
    if not isinstance(raw, dict):
        raise BadRequest(f"{what} is not an object")
    piece = {"id": _id(raw.get("id"), f"{what}.id"),
             "name": read_text(raw.get("name"), f"{what}.name"),
             "from": _numbers(raw.get("from"), 3, f"{what}.from"),
             "to": _numbers(raw.get("to"), 3, f"{what}.to")}
    own = raw.get("own")
    if own is not None:
        if not isinstance(own, dict):
            raise BadRequest(f"{what}.own is not an object")
        piece["own"] = {"from": _numbers(own.get("from"), 3, f"{what}.own.from"),
                        "to": _numbers(own.get("to"), 3, f"{what}.own.to")}
    if raw.get("built") is not None:
        try:
            piece["built"] = read_make(raw["built"], f"{what}.built")
        except Unbuildable as wrong:
            raise BadRequest(str(wrong)) from wrong
    return piece


def read_scene(raw) -> dict:
    """The scene of a request, with nothing in it but what is described here."""
    if not isinstance(raw, dict) or not isinstance(raw.get("things"), list):
        raise BadRequest("scene.things is not a list")
    things = []
    for i, thing in enumerate(raw["things"]):
        what = f"scene.things[{i}]"
        piece = _piece(thing, what)
        piece["front"] = _numbers(thing.get("front"), 2, f"{what}.front")
        if thing.get("flat") is not None:
            if thing["flat"] not in ("image", "video"):
                raise BadRequest(f"{what}.flat is neither a picture nor a video")
            piece["sheet"] = OWN_KINDS[thing["flat"]]
        parts = thing.get("parts") or []
        if not isinstance(parts, list):
            raise BadRequest(f"{what}.parts is not a list")
        if parts:
            piece["parts"] = [_piece(p, f"{what}.parts[{j}]") for j, p in enumerate(parts)]
        things.append(piece)
    viewer, light = raw.get("viewer"), raw.get("light")
    if not isinstance(viewer, dict) or not isinstance(light, dict):
        raise BadRequest("scene.viewer and scene.light are required")
    ground = raw.get("ground") or PLAIN
    if not isinstance(ground, str) or not _catalogue().get(ground, {}).get("ground"):
        raise BadRequest("scene.ground is none of the library")
    return {
        "things": things,
        "ground": ground,
        "viewer": {"right": _numbers(viewer.get("right"), 2, "scene.viewer.right"),
                   "toward": _numbers(viewer.get("toward"), 2, "scene.viewer.toward")},
        "light": {"direction": _number(light.get("direction"), "scene.light.direction"),
                  "height": _number(light.get("height"), "scene.light.height"),
                  "cloud": _number(light.get("cloud", 0), "scene.light.cloud")},
    }


def read_own_things(raw) -> List[dict]:
    """What the person put into the library: {"id", "kind", "what"}, the last
    one its name, and "kept" where it was kept out of a scene of this window."""
    if raw is None:
        return []
    if not isinstance(raw, list):
        raise BadRequest("library is not a list")
    own = []
    for i, thing in enumerate(raw):
        given = thing if isinstance(thing, dict) else {}
        own_id, kind = given.get("id"), given.get("kind")
        if not isinstance(own_id, str) or not OWN_ID.fullmatch(own_id) \
                or not isinstance(kind, str) or kind not in OWN_KINDS:
            raise BadRequest(f"library[{i}] is nothing that can be in it")
        own.append({"id": own_id, "kind": OWN_KINDS[kind],
                    "what": read_text(given.get("name"), f"library[{i}].name")}
                   | ({"kept": True} if given.get("kept") is True else {}))
    return own


def names_in(scene: dict) -> List[str]:
    """Every name a scene carries, each once. They are written by people (a
    card is called by its prompt), so they pass the intake like a message."""
    found = []
    for thing in scene["things"]:
        for piece in (thing, *thing.get("parts", [])):
            if piece["name"] and piece["name"] not in found:
                found.append(piece["name"])
    return found


WHO = {"user": "The person", "assistant": "You", "hand": "Changed by hand",
       "dialogue": "Changed after a message", "list": "Made from the list of objects"}


def read_history(raw) -> List[dict]:
    """What was said and changed before: {"who": one of WHO, "text": …}."""
    if raw is None:
        return []
    if not isinstance(raw, list):
        raise BadRequest("history is not a list")
    lines = []
    for i, line in enumerate(raw):
        if not isinstance(line, dict) or not isinstance(line.get("who"), str) or line["who"] not in WHO:
            raise BadRequest(f"history[{i}] names nobody")
        text = read_text(line.get("text"), f"history[{i}].text")
        if text:
            lines.append({"who": line["who"], "text": text})
    return lines


# ── What the model is asked ─────────────────────────────────────────────────

BUILDING = """- A new object is described in its own measure: the origin lies on the floor in the middle of it, x to the right, y up, z to its front, in metres and in the size such an object really has.
- What has a name of its own, or could be moved or changed on its own, is a part of its own: the top, the legs, each drawer, each door, each wall of a room, the shade of a lamp.
- Build an object the way it is made: what carries it, what holds it together, what it is used by. Parts that are joined touch or run into each other. Take the solid that has the form of the real thing, "turned", "cut" and "bent" where a box or a cylinder has not.
- Build what was asked for and nothing beside it. The names of objects and parts are in the language of the message."""

SYSTEM = """You change a three-dimensional scene for the person who writes to you. The scene is built step by step: a message leads to one change, or to none. You can bring in objects from a library, and you can build any other object yourself.

Lengths are in metres. The floor is the plane y = 0; x and z run along it, y points up. "from" and "to" are the two opposite corners [x, y, z] of the box around an object or a part. "front" is the direction on the floor, as [x, z], that an object faces. "viewer" says how the person sees the scene: "right" is the direction on the floor that lies to the right for them, "toward" the one that comes toward them, both as [x, z]. "ground" is what covers the floor, by its id in the library. An object with "sheet" is a flat picture or video on an upright sheet without depth; its "front" is the side the picture is on.

Answer with one JSON object and nothing around it:
{"change": <one of the changes below, or null>, "reply": "<text for the person, or empty>"}

The changes:
{"do": "add", "what": <id from the library>}
  a new object from the library; the window finds room for it on the floor. Where the message says where: with "on": <id> it stands on that object, with "beside": <id> and "side" next to it, with "x" and "z" alone at that point of the floor. What the folder "ground" of the library holds is no object: it covers the whole floor, in place of what covers it now, and needs no place; "plain_floor" is the smooth floor again
{"do": "build", "name": "<what it is called>", "parts": [<part>, ...]}
  a new object that you build, out of parts as described below; where it goes is said as with "add"
{"do": "alter", "id": <id>, "parts": [<part>, ...], "without": [<id of a part>, ...], "name": "<new name>"}
  changes what an object of the scene consists of, whatever it came from. The parts named are built onto it; a part that also has "instead_of": <id of a part> takes the place of that part, and one with the id of the object itself the place of everything it was; "without" names parts that go. Only "id" and one of the others are required. A stand or a foot may reach below the object: the window sets it down again at the height it stood at
{"do": "place", "id": <id>, "beside": <id>, "side": "left" | "right" | "front" | "behind"}
  stands an object on the floor next to another, on the side the person sees it; with "x" and "z" instead of "beside" at that point, the middle of its box over it
{"do": "put_on", "id": <id>, "on": <id>}
  stands an object on top of another, in the middle or, where something stands there, next to that; with "x" and "z", counted as in the scene and inside the box of what it stands on, at that point
{"do": "move", "id": <id>, "by": [<x>, <y>, <z>]}
  moves an object or a part by this distance
{"do": "turn", "id": <id>, "degrees": <number>}
  turns an object or a part about the upright axis, counter-clockwise seen from above; with "axis": [<x>, <y>, <z>] about that axis, by the right-hand rule
{"do": "size", "id": <id>, "factor": <number>}
  makes an object or a part larger or smaller; "factor" may be [<width>, <height>, <depth>], along the object's own axes
{"do": "remove", "id": <id>}
  takes an object or a part out of the scene
{"do": "list"}
  for a message that describes a room or a scene, or asks for several different objects: the window splits it into a list of single objects, which the person looks through before they are made. Several of the same object are "list" as well
{"do": "light", "direction": <-180 to 180>, "height": <0 to 90>, "cloud": <0 to 100>}
  sets the sun and the clouds; direction 0 is +z, 90 is +x; height is in degrees above the floor; cloud is how much of the light the clouds scatter: at 0 the sky is clear and shadows have sharp edges, at 50 they are soft, at 100 the sun is behind a closed layer and the light comes from everywhere. What the message does not speak of keeps the value it has in the scene
{"do": "undo"}
  takes back the last change
In "move", "turn", "size" and "remove" the "id" may be a list of ids, where the message means them together.

Rules:
- Do what the message says, to the object it names. Everything else in the scene stays as it is. Straighten, align, spread out, decorate or correct nothing that nobody asked for.
- One message, one change. Where a message asks for more than one object, that change is "list".
- "This", "that one" and "here" mean what is selected.
- Where the message leaves open which object, which part or where, and neither the scene nor what was said before settles it, change nothing and ask one short question.
- Where only the amount, the size or the make is open, take an ordinary one for this object.
- The window works out distances, heights and free room for "beside", "put_on", "add" and "build". Use them where the message names a relation, and coordinates only where it needs them.
- The library is a list of folders, and in each a line for every object: its id, what it is, and its width x depth x height in metres.
- The library comes first: where it holds what the message asks for, take it from there. Where it holds nothing of that kind, or the message asks for a particular one that the library does not have, build it. Nothing of another kind takes its place, and nobody is told that something is missing.
- The whole floor is one ground of the library. An area that is only a part of it, such as a path, a pond or a carpet, is an object, and is built flat.
- What stands after the library the person put into it; "what" is then the words it was made from, and its longest side is one metre. One with "kept" comes out of such a scene, in the size it had there. A "picture" or a "video" shows a thing and is none: take it where the message asks for that picture or video.
- Where the message makes something out of an object of the scene, or adds to it, use "alter" on that object and keep what is there.
- A question about the scene is answered in the reply, with no change.
- After a change the reply is empty. The window itself names what was changed.
- The reply is in the language of the message, one or two plain sentences: no praise, no opinion about the scene, no suggestion nobody asked for. It names objects by their names, never by their ids.

Building:
""" + GRAMMAR + "\n" + BUILDING + """
- Where a new object is to fit something in the scene, it has the size that fits.
- "alter" counts in the object's own measure too. "own" in the scene is the box of an object or a part in that measure, before it was moved, turned and sized in the scene, and "built" is what a part was made of. A part that takes the place of another is moved, turned and sized as that one was.
- What other things stand in or on, such as walls or a carpet, is given its point with "x" and "z". A wall between the person and the scene hides the scene."""


def lines_of(shelf: List[dict]):
    folder = None
    for thing in shelf:
        if thing["folder"] != folder:
            folder = thing["folder"]
            yield f"[{folder}]"
        size = "covers the whole floor" if thing.get("ground") else " x ".join(f"{side:g}" for side in thing["size"])
        yield f"{thing['id']} | {thing['what']} | {size}"


def request_for(message: str, selected: List[str], scene: dict, history: List[dict],
                shelf: List[dict], own: List[dict]) -> str:
    """The one user message of a turn. The conversation stands in it as a
    transcript: what a hand changed in between belongs to it, and no chat
    dialect has a role for that. The library comes first: it is the long part
    and the same in every turn, and what stays the same at the beginning a
    model need not read anew."""
    said = "\n".join(f"{WHO[line['who']]}: {line['text']}" for line in history)
    return "\n\n".join((
        "The library:\n" + ("\n".join(lines_of(shelf)) or "(empty)"),
        "Put into it by the person:\n" + json.dumps(own, ensure_ascii=False),
        "The scene now:\n" + json.dumps(scene, ensure_ascii=False),
        "What was said and changed so far:\n" + (said or "(nothing)"),
        "Selected: " + (json.dumps(selected) if selected else "nothing"),
        "The new message:\n" + message,
    ))


# ── What the model answers ──────────────────────────────────────────────────

def _given(raw: dict, key: str, low: float, high: float) -> float:
    value = _finite(raw.get(key))
    if value is None:
        raise UnreadableAnswer(f'"{key}" has to be a number')
    if not low <= value <= high:
        raise UnreadableAnswer(f'"{key}" has to lie between {low:g} and {high:g}')
    return value


def _given_three(raw: dict, key: str, low: float, high: float) -> List[float]:
    values = raw.get(key)
    if not isinstance(values, list) or len(values) != 3:
        raise UnreadableAnswer(f'"{key}" has to be a list of three numbers')
    return [_given({key: v}, key, low, high) for v in values]


def read_change(raw, scene: dict, offered: List[dict]) -> Optional[dict]:
    """One change as the window carries it out, or None for none. Every id in it
    is one of this scene, every number in range."""
    if raw is None:
        return None
    if not isinstance(raw, dict):
        raise UnreadableAnswer('"change" has to be an object or null')
    try:
        return _read_change(raw, scene, offered)
    except Unbuildable as wrong:
        raise UnreadableAnswer(str(wrong)) from wrong


def _name(value, what: str) -> str:
    """A name the model gives: a text, with something in it."""
    if not isinstance(value, str) or not value.strip():
        raise Unbuildable(f"{what} has to be a name")
    return value.encode("utf-8", "ignore").decode("utf-8").strip()


def _read_change(raw: dict, scene: dict, offered: List[dict]) -> dict:
    whole = {t["id"] for t in scene["things"]}
    every = whole | {p["id"] for t in scene["things"] for p in t.get("parts", [])}

    def named(key: str, among: set, kind: str) -> str:
        return named_one(raw.get(key), key, among, kind)

    def named_one(value, key: str, among: set, kind: str) -> str:
        value = str(value) if isinstance(value, int) and not isinstance(value, bool) else value
        if not isinstance(value, str) or value not in among:
            raise UnreadableAnswer(f'"{key}" has to be the id of {kind} of the scene')
        return value

    def some(kind: str) -> object:
        """One id, or several where they are meant together."""
        if not isinstance(raw.get("id"), list):
            return named("id", every, kind)
        ids = [named_one(value, "id", every, kind) for value in raw["id"]]
        if not ids:
            raise UnreadableAnswer('"id" names nothing')
        # A part goes with its object: named beside it, it would go twice.
        ids = [i for n, i in enumerate(ids) if i not in ids[:n] and i.split(".")[0] not in set(ids) - {i}]
        return ids if len(ids) > 1 else ids[0]

    def beside(out: dict) -> dict:
        if raw.get("beside") is not None:
            out["beside"] = named("beside", whole - {out.get("id")}, "another object")
            out["side"] = raw.get("side") or "right"
            if out["side"] not in SIDES:
                raise UnreadableAnswer(f'"side" has to be one of {", ".join(SIDES)}')
        return out

    def point(out: dict) -> dict:
        if raw.get("x") is not None or raw.get("z") is not None:
            out["x"] = _given(raw, "x", -FLOOR, FLOOR)
            out["z"] = _given(raw, "z", -FLOOR, FLOOR)
            if "on" in out:
                under = next(t for t in scene["things"] if t["id"] == out["on"])
                for key, axis in (("x", 0), ("z", 2)):
                    low, high = under["from"][axis], under["to"][axis]
                    if not low <= out[key] <= high:
                        raise UnreadableAnswer(f'"{key}" lies beside the object it is to stand on, '
                                               f'which reaches from {low:g} to {high:g}')
        return out

    def where(out: dict) -> dict:
        """Where a new object goes; nothing of it where that is left open."""
        if raw.get("on") is not None:
            out["on"] = named("on", whole, "an object")
        elif raw.get("beside") is not None:
            return beside(out)
        return point(out)

    do = raw.get("do")
    if do in ("undo", "list"):
        return {"do": do}
    if do == "light":
        return {"do": "light", "direction": _given(raw, "direction", -180, 180),
                "height": _given(raw, "height", 0, 90),
                "cloud": _given(raw, "cloud", 0, 100) if raw.get("cloud") is not None else scene["light"]["cloud"]}
    if do == "add":
        if not any(t["id"] == raw.get("what") for t in offered):
            raise UnreadableAnswer('"what" has to be an id of the library')
        if any(t["id"] == raw["what"] and t.get("ground") for t in offered):
            return {"do": "add", "what": raw["what"]}
        return where({"do": "add", "what": raw["what"]})
    if do == "build":
        return where({"do": "build", "name": _name(raw.get("name"), '"name"'),
                      "parts": read_parts(raw.get("parts"), _name)})
    if do == "alter":
        out = {"do": "alter", "id": named("id", whole, "an object")}
        thing = next(t for t in scene["things"] if t["id"] == out["id"])
        own = {p["id"] for p in thing.get("parts", [])}
        if raw.get("parts"):
            out["parts"] = read_parts(raw["parts"], _name)
            for part, given in zip(out["parts"], raw["parts"]):
                if given.get("instead_of") is not None:
                    part["instead_of"] = named_one(given["instead_of"], "instead_of",
                                                   own | {out["id"]}, f"a part of object {out['id']}")
        if raw.get("without"):
            if not isinstance(raw["without"], list):
                raise UnreadableAnswer('"without" has to be a list')
            out["without"] = [named_one(i, "without", own, f"a part of object {out['id']}")
                              for i in raw["without"]]
        if raw.get("name") is not None:
            out["name"] = _name(raw["name"], '"name"')
        if len(out) == 2:
            raise UnreadableAnswer('"alter" needs "parts", "without" or "name"')
        return out
    if do == "place":
        out = beside({"do": "place", "id": named("id", whole, "an object")})
        if "beside" not in out and "x" not in point(out):
            raise UnreadableAnswer('"place" needs "beside", or "x" and "z"')
        return out
    if do == "put_on":
        out = {"do": "put_on", "id": named("id", whole, "an object"),
               "on": named("on", whole, "an object")}
        if out["id"] == out["on"]:
            raise UnreadableAnswer("an object cannot stand on itself")
        return point(out)
    if do == "move":
        return {"do": "move", "id": some("an object or a part"),
                "by": _given_three(raw, "by", -2 * FLOOR, 2 * FLOOR)}
    if do == "turn":
        out = {"do": "turn", "id": some("an object or a part"),
               "degrees": _given(raw, "degrees", -360, 360)}
        if raw.get("axis") is not None:
            out["axis"] = _given_three(raw, "axis", -1000, 1000)
            if not any(out["axis"]):
                raise UnreadableAnswer('"axis" has to point somewhere')
        return out
    if do == "size":
        out = {"do": "size", "id": some("an object or a part")}
        factor = raw.get("factor")
        out["factor"] = (_given_three(raw, "factor", 0.02, 50) if isinstance(factor, list)
                         else [_given(raw, "factor", 0.02, 50)] * 3)
        return out
    if do == "remove":
        return {"do": "remove", "id": some("an object or a part")}
    raise UnreadableAnswer(f'"do" names no change: {do!r}')


def names_given(change: Optional[dict]) -> List[str]:
    """The names a change brings into the scene. The model wrote them, and the
    window shows them."""
    if not change:
        return []
    given = [change.get("name")] if change["do"] in ("build", "alter") else []
    given += [part["name"] for part in change.get("parts", [])]
    return [name for n, name in enumerate(given) if name and name not in given[:n]]


def read_answer(answer: dict, scene: dict, offered: List[dict]) -> Tuple[Optional[dict], str]:
    """The change and the reply a model's answer carries."""
    # A change that stands beside "reply" in place of inside "change": read as
    # no change, its reply would tell of something that never happened.
    if "change" not in answer and "do" in answer:
        raise UnreadableAnswer('the change has to stand in "change"')
    reply = answer.get("reply")
    if reply is not None and not isinstance(reply, str):
        raise UnreadableAnswer('"reply" has to be a text')
    change = read_change(answer.get("change"), scene, offered)
    reply = (reply or "").strip()
    if change is None and not reply:
        raise UnreadableAnswer("without a change the reply has to say something")
    return change, reply


def answer(message: str, selected: List[str], scene: dict, history: List[dict],
           own: List[dict], *, level: str, client_gone=None) -> dict:
    """One turn: {"change", "reply", "model_used"}. Raises what `asked` raises."""
    shelf = library()
    offered = own + shelf
    (change, reply), model_used = asked(
        SYSTEM, request_for(message, selected, scene, history, shelf, own),
        lambda raw: read_answer(raw, scene, offered), level=level, client_gone=client_gone)
    return {"change": change, "reply": reply, "model_used": model_used}


def asked(system: str, request: str, read: Callable[[dict], T], *, level: str, client_gone=None) -> Tuple[T, str]:
    """What `read` makes of the model's answer, which is one JSON object, and the
    model that gave it. Raises what the model call raises, and UnreadableAnswer
    where a second answer could not be read either: an answer that cannot be
    read goes back to the model once, with what is wrong with it."""
    from my_app.routes.chat_routes import call_chat_helper, level_instruction, reasoning_only
    from my_app.services.knowledge_processing import _extract_json_object

    def read_one(content: str) -> T:
        given = _extract_json_object(content)
        if not isinstance(given, dict):
            raise UnreadableAnswer("the answer has to be one JSON object")
        try:
            return read(given)
        except Unbuildable as wrong:
            raise UnreadableAnswer(str(wrong)) from wrong

    instruction = level_instruction(level)
    messages = [
        {"role": "system", "content": system + (f"\n\n{instruction}" if instruction else "")},
        {"role": "user", "content": request},
    ]
    result = call_chat_helper(messages, role=ROLE)
    content = "" if reasoning_only(result) else (result.get("content") or "")
    try:
        found = read_one(content)
    except UnreadableAnswer as fault:
        if client_gone is not None and client_gone.is_set():
            raise
        logger.warning("[SCENE3D] %s answered unreadably (%s) and is asked again",
                       result.get("model_used"), fault)
        messages += [
            {"role": "assistant", "content": content or "{}"},
            {"role": "user", "content": f"This answer cannot be carried out: {fault}. "
                                        f"Answer again, in the form described."},
        ]
        result = call_chat_helper(messages, role=ROLE)
        found = read_one("" if reasoning_only(result) else (result.get("content") or ""))
    return found, result.get("model_used", "")
