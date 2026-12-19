"""
The list a scene of the 3D window is made from (components/Scene3dWanted.vue,
composables/useScene3dWanted.ts, 2026-12-18).

A prompt that describes a whole scene is split into the single objects it names.
The list lies open before anything is made: an object is struck out, written
anew, added, and for each one it is chosen where it comes from. Then the window
fetches or builds them one at a time and puts them together
(docs/DEVELOPMENT_DECISIONS.md, 2026-12-16, point 10).

What others found about it, and where it went:

  - Language models set coordinates wrongly, and the best of them reach less than
    60 percent on spatial edits (VibeWorlding, arXiv 2608.15265). The list names
    relations, "on" and "beside", and the window works out the places.
  - Asked for everything at once a model builds everything at once and badly, and
    asking it not to does not help (SceneAssistant, arXiv 2603.12238, appendix
    B). `make` is handed one object and its answer has room for one.
  - Later steps damage what earlier ones made (MUSE, arXiv 2606.14168). An
    object of the list is added; `make` cannot touch what stands.
  - The worst find in a library is an object of another kind in the right style
    (VibeWorlding, appendix A.2). What the library has is a proposal in the list,
    and the rule names the kind.
  - A split fills up with signs for a culture that is named (Holodeck, arXiv
    2312.09067, appendix D). The rule leaves them out, and the list is seen.

The model is the one of the dialogue (services/scene3d.py, ROLE).
"""
from __future__ import annotations

from typing import List

from my_app.services import scene3d
from my_app.services.scene3d import BUILDING, SIDES, UnreadableAnswer, BadRequest, _finite, _name, read_text
from my_app.services.scene3d_parts import GRAMMAR, Unbuildable, read_parts

# The longest and the shortest an object of the list may be, in metres: it has
# to stand on the floor the window draws.
LONGEST = 30.0
SHORTEST = 0.001
# How many of the same one entry may ask for: each is drawn in a browser.
MOST_ALIKE = 100

SPLIT = """You split a description into the single objects it is made of. Out of your list a person builds a three-dimensional scene, object by object: each comes from a library or is built new, and each can be changed, moved or left out by itself.

Answer with one JSON object and nothing around it:
{"objects": [<object>, ...]}
An object:
{"name": "<what it is called>", "what": "<what it looks like>", "size": [<width>, <height>, <depth>], "count": <how many of the same>, "library": "<id from the library>" or null}
"size" is the size such an object really has, in metres, seen from its front.
Where the description says or clearly implies where it stands, the object also carries one of these. They name an earlier object of the list by its place in it, counted from 1:
"on": <number>
  it stands or lies on top of that object
"beside": <number>, "side": "left" | "right" | "front" | "behind" | "around"
  it stands on the floor next to that object, on this side for somebody in front of the scene; "around" spreads several of the same around it with their fronts to it, such as chairs around a table
"facing": <number>
  its front is turned to that object; may stand beside "on" or "beside"

Rules:
- Go through the description from its first word to its last. Every thing, plant, animal and person it names is in the list, also where it names them in passing or in general; add nothing to decorate, to complete or to set a mood.
- One entry is one object that is made and moved by itself. What belongs to it, such as drawers, wheels, leaves or a lampshade, is said in its "what". Several of the same are one entry with a "count"; where they differ, each is an entry. People are never the same: each is an entry of its own, with a "what" and, where there are enough, a figure of the library of their own.
- An object comes after the one it stands on or beside. One that is merely in the same room or landscape as another carries no relation to it: the window finds room for it.
- The floor is there already, smooth and grey. Where the description says what the whole ground of the scene is, such as grass, a field, snow, sand, water or floorboards, the first entry is that ground: its "library" is the id of the one in the folder "ground" that comes closest, its "size" is [30, 0.01, 30], and nothing else is "on" it. There is one at most, and none where the description says nothing of it.
- What lies flat on a part of the floor and carries others, such as a carpet, a path or a pond, comes next and is at most 0.04 high.
- "what" says in one or two plain sentences which form, material, colour and state the description gives this object, and names no other object. Light, weather, camera, style and the mood of the whole are no objects.
- A wall is listed only where the description names it, each wall by itself.
- Where the description names a place, a time, a culture or a group of people, list the objects it names, and none that are to stand for them.
- Where the description names no object, or none that is not there already, the list is empty.
- "library" holds the id of an object of the same kind, where the library below has one; another colour, material or age is no hindrance. An object of another kind never takes its place, nor does one that consists of several. Otherwise it is null.
- "name" is a short noun. "name" and "what" are in the language of the description."""

MAKE = """You build one object for a three-dimensional scene that a person puts together out of single objects. Lengths are in metres. Other objects of the scene are made by themselves; build none of them.

Answer with one JSON object and nothing around it:
{"parts": [<part>, ...]}

""" + GRAMMAR + "\n" + BUILDING


def read_list(raw, offered: List[dict]) -> List[dict]:
    """The objects of an answer, each with nothing in it but what is described in
    SPLIT. A relation names an earlier one, so there is an order to make them in.
    None at all is an answer: asked again, the model would make some up."""
    if not isinstance(raw, dict) or not isinstance(raw.get("objects"), list):
        raise UnreadableAnswer('the answer has to be {"objects": [...]}')
    ids = {thing["id"] for thing in offered}
    grounds = {thing["id"] for thing in offered if thing.get("ground")}
    ground = None
    wanted = []
    for n, given in enumerate(raw["objects"], 1):
        if not isinstance(given, dict):
            raise UnreadableAnswer(f"object {n} has to be an object")
        try:
            one = {"name": _name(given.get("name"), f'"name" of object {n}')}
        except Unbuildable as wrong:
            raise UnreadableAnswer(str(wrong)) from wrong
        what = given.get("what")
        one["what"] = what.encode("utf-8", "ignore").decode("utf-8").strip() if isinstance(what, str) else ""
        size = given.get("size")
        sides = [_finite(side) for side in size] if isinstance(size, list) else []
        if len(sides) != 3 or not all(side is not None and 0 <= side <= LONGEST for side in sides) \
                or max(sides) < SHORTEST:
            raise UnreadableAnswer(f'"size" of object {n} has to be three numbers in metres, up to {LONGEST:g}')
        one["size"] = [round(max(side, SHORTEST), 3) for side in sides]
        count = given.get("count", 1)
        count = 1 if count is None else _finite(count)
        if count is None or count != int(count) or not 1 <= count <= MOST_ALIKE:
            raise UnreadableAnswer(f'"count" of object {n} has to be a whole number from 1 to {MOST_ALIKE}')
        one["count"] = int(count)
        # A find that is not in the library is none: the object is built.
        one["library"] = given.get("library") if given.get("library") in ids else None
        if one["library"] in grounds:
            # The floor is one ground. A second one is an area on it, and built.
            if ground:
                one["library"] = None
            else:
                ground, one["count"] = n, 1
        for key in ("on", "beside", "facing"):
            if given.get(key) is None:
                continue
            other = _finite(given[key])
            if other is None or other != int(other) or not 1 <= other < n:
                raise UnreadableAnswer(f'"{key}" of object {n} has to be the number of an earlier object')
            # Everything stands on the ground, and the ground on nothing.
            if ground not in (n, int(other)):
                one[key] = int(other)
        if "on" in one:
            one.pop("beside", None)
        if "beside" in one:
            one["side"] = given.get("side") or "right"
            if one["side"] not in (*SIDES, "around"):
                raise UnreadableAnswer(f'"side" of object {n} has to be one of {", ".join((*SIDES, "around"))}')
        wanted.append(one)
    return wanted


def texts_of(wanted: List[dict]) -> str:
    """What the model wrote into a list, as one text for the check of the result."""
    return "\n".join(f"{one['name']}: {one['what']}" if one["what"] else one["name"] for one in wanted)


def split(text: str, there: List[str], *, level: str, client_gone=None) -> dict:
    """The objects a description names: {"objects", "model_used"}. `there` is what
    stands in the scene already."""
    shelf = scene3d.library()
    asked = "\n\n".join((
        "The library, in folders, with id, what it is, and width x depth x height in metres:\n"
        + ("\n".join(scene3d.lines_of(shelf)) or "(empty)"),
        *(["In the scene already, and not to be listed again:\n" + "\n".join(there)] if there else []),
        "The description:\n" + text,
    ))
    objects, model_used = scene3d.asked(SPLIT, asked, lambda raw: read_list(raw, shelf), level=level,
                                        client_gone=client_gone)
    return {"objects": objects, "model_used": model_used}


def read_wanted(data: dict) -> dict:
    """The one object of a request to `make`, and what it is for."""
    name = read_text(data.get("name"), "name")
    if not name:
        raise BadRequest("name is empty")
    size = data.get("size")
    sides = [_finite(side) for side in size] if isinstance(size, list) else []
    if len(sides) != 3 or not all(side is not None and 0 < side <= LONGEST for side in sides):
        raise BadRequest("size is no list of three lengths")
    others = data.get("others") or []
    if not isinstance(others, list):
        raise BadRequest("others is not a list")
    return {"name": name, "what": read_text(data.get("what") or "", "what"),
            "size": [round(side, 3) for side in sides],
            "text": read_text(data.get("text") or "", "text"),
            "others": [read_text(other, f"others[{i}]") for i, other in enumerate(others)]}


def make(wanted: dict, *, level: str, client_gone=None) -> dict:
    """Builds the one object: {"parts", "model_used"}."""
    width, height, depth = wanted["size"]
    asked = "\n\n".join(filter(None, (
        "The scene it is for:\n" + wanted["text"] if wanted["text"] else "",
        "The other objects of the scene:\n" + "\n".join(wanted["others"]) if wanted["others"] else "",
        f"Build this one object:\n{wanted['name']}\n{wanted['what']}".rstrip()
        + f"\nAbout {width:g} wide, {height:g} high and {depth:g} deep.",
    )))

    def read(raw) -> List[dict]:
        if not isinstance(raw, dict):
            raise UnreadableAnswer('the answer has to be {"parts": [...]}')
        return read_parts(raw.get("parts"), _name)

    parts, model_used = scene3d.asked(MAKE, asked, read, level=level, client_gone=client_gone)
    return {"parts": parts, "model_used": model_used}
