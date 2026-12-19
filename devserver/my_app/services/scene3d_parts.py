"""
What an object of the 3D window is built of, where the library does not hold it
(services/scene3d.py, components/Scene3dEditor.vue, 2026-12-16).

The language model builds it: it describes named parts, each made of simple
solids with measures, and the browser makes the meshes from that
(lib/scene3dSolids.ts). No picture is generated on the way and no mesh guessed
from one. What comes out is an object whose parts can be named, moved and
changed one by one, and whose description goes back to the model when a message
asks for another back or a longer leg.

It is a description and no program: GRAMMAR says what may stand in it, the
readers below let through nothing else. A new solid needs a line in the one, a
branch in the other, and a branch in lib/scene3dSolids.ts.
"""
from __future__ import annotations

import math
import re
from typing import List

# How far from the middle of an object any point of it may lie, in metres.
REACH = 15.0
# The smallest measure of a solid, half a millimetre.
THIN = 0.0005
# How many solids one change may bring, copies counted: every one of them is
# drawn in a browser, on a tablet as well.
MOST = 3000
POINTS = 300

GRAINS = ("wood", "leather", "cloth", "stone")
MIRRORS = ("x", "z", "xz")
COLOUR = re.compile(r"#[0-9a-fA-F]{6}")

GRAMMAR = """A part:
{"name": "<what it is called>", "look": <look>, "solids": [<solid>, ...]}
A look:
{"color": "#rrggbb", "roughness": <0 to 1>, "metalness": <0 to 1>, "opacity": <0 to 1>, "glow": <0 to 1>, "grain": "wood" | "leather" | "cloth" | "stone"}
  only "color" is required
The solids:
{"solid": "box", "size": [<width>, <height>, <depth>], "round": <radius of the edges>}
{"solid": "cylinder", "radius": <number, or [<at the foot>, <at the top>]>, "height": <number>}
{"solid": "ball", "size": [<width>, <height>, <depth>]}
{"solid": "ring", "radius": <to the middle of the rod>, "rod": <radius of the rod>, "arc": <degrees, 360 for a whole one>}
  stands upright, a circle seen from the front; an arc begins at the right and runs counter-clockwise
{"solid": "turned", "profile": [[<radius>, <height>], ...], "curved": <true or false>}
  turned on a lathe about the upright axis: legs, vases, lampshades, bowls, knobs; heights count from "at"
{"solid": "cut", "outline": [[<x>, <y>], ...], "holes": [[[<x>, <y>], ...], ...], "depth": <number>, "round": <radius of the edges>, "curved": <true or false>}
  cut out of a board along an outline seen from the front, counted from "at"; the board reaches as far to the front as to the back
{"solid": "bent", "path": [[<x>, <y>, <z>], ...], "radius": <number, or a list of them along the path>, "closed": <true or false>}
  a rod along a smooth curve through the points, counted from "at"; with a list of radii it grows thicker and thinner
Every solid may carry:
  "at": [<x>, <y>, <z>]  where it is; for box, cylinder, ball and ring the middle of it
  "turn": [<x>, <y>, <z>]  degrees, first about the x axis, then about y, then about z, by the right-hand rule
  "look": <look>  its own, where it differs from that of the part
  "copies": [{"count": <how many in all>, "by": [<x>, <y>, <z>]}]  a row, each by this distance from the one before; {"count": <number>, "about": [<x>, <z>], "degrees": <number>}  around an upright axis through that point, each by these degrees from the one before; two entries make a row of rows
  "mirror": "x" | "z" | "xz"  once more on the other side, left and right, front and back, or both: four legs are one solid with "xz".
All solids of one answer together, copies and mirrored ones counted, are at most """ + f"{MOST}."


class Unbuildable(ValueError):
    """A description that is none of an object. The message says what is wrong
    with it, in words the model can put right."""


def _number(value, what: str, low: float, high: float) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise Unbuildable(f"{what} has to be a number")
    try:
        value = float(value)
    except OverflowError:
        value = math.inf
    if not math.isfinite(value) or not low <= value <= high:
        raise Unbuildable(f"{what} has to lie between {low:g} and {high:g}")
    return round(value, 5)


def _numbers(value, count: int, what: str, low: float, high: float) -> List[float]:
    if not isinstance(value, list) or len(value) != count:
        raise Unbuildable(f"{what} has to be a list of {count} numbers")
    return [_number(v, what, low, high) for v in value]


def _points(value, count: int, what: str, least: int) -> List[List[float]]:
    """Points of a line, with no two neighbours in the same place: a curve
    through such a pair has no direction there."""
    if not isinstance(value, list) or len(value) > POINTS:
        raise Unbuildable(f"{what} has to be a list of at most {POINTS} points")
    points: List[List[float]] = []
    for raw in value:
        point = _numbers(raw, count, what, -REACH, REACH)
        if not points or points[-1] != point:
            points.append(point)
    if len(points) < least:
        raise Unbuildable(f"{what} needs at least {least} different points")
    return points


def _closed(value, what: str) -> List[List[float]]:
    points = _points(value, 2, what, 3)
    if points[0] == points[-1]:
        points.pop()
    if len(points) < 3:
        raise Unbuildable(f"{what} needs at least 3 different points")
    return points


def _look(raw, what: str) -> dict:
    if not isinstance(raw, dict) or not isinstance(raw.get("color"), str) \
            or not COLOUR.fullmatch(raw["color"]):
        raise Unbuildable(f'{what} needs a "color" of the form #rrggbb')
    look = {"color": raw["color"].lower()}
    for key in ("roughness", "metalness", "opacity", "glow"):
        if raw.get(key) is not None:
            look[key] = _number(raw[key], f"{what}.{key}", 0, 1)
    if raw.get("grain") in GRAINS:
        look["grain"] = raw["grain"]
    return look


def _shape(raw: dict, what: str) -> dict:
    def size(key: str) -> float:
        return _number(raw.get(key), f"{what}.{key}", THIN, 2 * REACH)

    def edges(out: dict) -> dict:
        if raw.get("round") is not None:
            out["round"] = _number(raw["round"], f"{what}.round", 0, REACH)
        return out

    def curved(out: dict, key: str = "curved") -> dict:
        if raw.get(key) is True:
            out[key] = True
        return out

    kind = raw.get("solid")
    if kind == "box":
        return edges({"solid": kind, "size": _numbers(raw.get("size"), 3, f"{what}.size", THIN, 2 * REACH)})
    if kind == "ball":
        return {"solid": kind, "size": _numbers(raw.get("size"), 3, f"{what}.size", THIN, 2 * REACH)}
    if kind == "cylinder":
        radius = raw.get("radius")
        if isinstance(radius, list):
            radius = _numbers(radius, 2, f"{what}.radius", 0, REACH)
            if not any(radius):
                raise Unbuildable(f"{what}.radius is 0 at both ends")
        else:
            radius = size("radius")
        return {"solid": kind, "radius": radius, "height": size("height")}
    if kind == "ring":
        out = {"solid": kind, "radius": size("radius"), "rod": size("rod")}
        if raw.get("arc") is not None:
            out["arc"] = _number(raw["arc"], f"{what}.arc", 1, 360)
        return out
    if kind == "turned":
        profile = _points(raw.get("profile"), 2, f"{what}.profile", 2)
        if any(radius < 0 for radius, _height in profile) or not any(radius for radius, _height in profile):
            raise Unbuildable(f"{what}.profile needs radii from 0 on")
        return curved({"solid": kind, "profile": profile})
    if kind == "cut":
        out = {"solid": kind, "outline": _closed(raw.get("outline"), f"{what}.outline"), "depth": size("depth")}
        holes = raw.get("holes") or []
        if not isinstance(holes, list) or len(holes) > POINTS:
            raise Unbuildable(f"{what}.holes has to be a list of outlines")
        if holes:
            out["holes"] = [_closed(hole, f"{what}.holes[{i}]") for i, hole in enumerate(holes)]
        return curved(edges(out))
    if kind == "bent":
        path = _points(raw.get("path"), 3, f"{what}.path", 2)
        closed = raw.get("closed") is True and len(path) > 3
        if closed and path[0] == path[-1]:
            path.pop()
        out = {"solid": kind, "path": path}
        radius = raw.get("radius")
        if isinstance(radius, list):
            if not 1 <= len(radius) <= POINTS:
                raise Unbuildable(f"{what}.radius has to be a number or a list of them")
            out["radius"] = [_number(r, f"{what}.radius", 0, REACH) for r in radius]
            if not any(out["radius"]):
                raise Unbuildable(f"{what}.radius is 0 all along")
        else:
            out["radius"] = size("radius")
        if closed:
            out["closed"] = True
        return out
    raise Unbuildable(f"{what}.solid names none of the solids: {kind!r}")


def _copies(raw, what: str) -> List[dict]:
    rows = raw if isinstance(raw, list) else [raw]
    if len(rows) > 3:
        raise Unbuildable(f"{what} has to be a list of at most three rows")
    read = []
    for i, row in enumerate(rows):
        where = f"{what}[{i}]"
        if not isinstance(row, dict):
            raise Unbuildable(f"{where} has to be an object")
        count = int(_number(row.get("count"), f"{where}.count", 1, MOST))
        if row.get("by") is not None:
            read.append({"count": count, "by": _numbers(row["by"], 3, f"{where}.by", -REACH, REACH)})
        else:
            about = row.get("about")
            read.append({"count": count,
                         "about": [0.0, 0.0] if about is None
                         else _numbers(about, 2, f"{where}.about", -REACH, REACH),
                         "degrees": _number(row.get("degrees"), f"{where}.degrees", -360, 360)})
    return read


def _solid(raw, what: str) -> dict:
    if not isinstance(raw, dict):
        raise Unbuildable(f"{what} has to be an object")
    out = _shape(raw, what)
    if raw.get("at") is not None:
        out["at"] = _numbers(raw["at"], 3, f"{what}.at", -REACH, REACH)
    if raw.get("turn") is not None:
        out["turn"] = _numbers(raw["turn"], 3, f"{what}.turn", -360, 360)
    if raw.get("look") is not None:
        out["look"] = _look(raw["look"], f"{what}.look")
    if raw.get("copies"):
        out["copies"] = _copies(raw["copies"], f"{what}.copies")
    if raw.get("mirror") is not None:
        if raw["mirror"] not in MIRRORS:
            raise Unbuildable(f'{what}.mirror has to be one of {", ".join(MIRRORS)}')
        out["mirror"] = raw["mirror"]
    return out


def how_many(solids: List[dict]) -> int:
    """The solids of a part, copies and mirrored ones counted."""
    total = 0
    for solid in solids:
        one = 1
        for row in solid.get("copies", []):
            one *= row["count"]
        total += one * {"x": 2, "z": 2, "xz": 4}.get(solid.get("mirror"), 1)
    return total


def read_make(raw, what: str) -> dict:
    """What a part is made of: {"look", "solids"}, and nothing else of it."""
    if not isinstance(raw, dict):
        raise Unbuildable(f"{what} has to be an object")
    solids = raw.get("solids")
    if not isinstance(solids, list) or not solids:
        raise Unbuildable(f'{what} needs a list of "solids"')
    if len(solids) > MOST:
        raise Unbuildable(f"{what} has more than {MOST} solids")
    return {"look": _look(raw.get("look"), f"{what}.look"),
            "solids": [_solid(solid, f"{what}.solids[{i}]") for i, solid in enumerate(solids)]}


def read_parts(raw, name_of) -> List[dict]:
    """The parts a change brings. `name_of` reads a name, as every text of an
    answer is read (services/scene3d.py)."""
    if not isinstance(raw, list) or not raw:
        raise Unbuildable('"parts" has to be a list with at least one part')
    if len(raw) > MOST:
        raise Unbuildable(f'"parts" has more than {MOST} parts')
    parts = []
    for i, part in enumerate(raw):
        what = f"parts[{i}]"
        made = read_make(part, what)
        parts.append({"name": name_of(part.get("name"), f"{what}.name"), **made})
    total = sum(how_many(part["solids"]) for part in parts)
    if total > MOST:
        raise Unbuildable(f"the parts come to {total} solids, copies counted, and {MOST} are the most")
    return parts
