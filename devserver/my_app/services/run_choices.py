"""What a run's picture, video or sound may be set to: shape, size and length.

The model chip of the Flow (public/ai4artsed-frontend/src/views/x2x_flow.vue)
offers up to three values (project lead, 2026-12-23: „eine Liste mit Parametern
die gewählt werdne können / < 1:1 > / < 1k >“; 2026-12-24 the length of a video
or sound). Which steps a model has stands on its output config, `meta.choices`:

    ratio    {steps, default}   width to height; without a default the model
                                takes the shape of the first picture
    size     {steps, default}   '1k', '1.5k', '2k' for a picture, '480p',
                                '720p' for a video
    seconds  {steps, default, param, per_second, plus, longest, up_to}
                                sent to the chunk as `param` = seconds *
                                per_second + plus; without a default the prompt
                                decides, or the config where it names none;
                                `longest`: the sound may end earlier; `up_to`:
                                {size: the longest at this size}
    grid     the multiple width and height have to be of
    pixels   {size: {ratio: [width, height]}} where the maker names the sizes
    set      parameters the chunk is handed along with a width and height

A request names the values that were changed (`aspect_ratio`, `size`,
`seconds`), `within` holds them to the course leader's limits
(lab/output_limits.py), and `params_of` turns them into the chunk's
parameters. A run that names none is handed none and runs on the chunk's own
defaults, which is what the kept standard outputs were made with
(services/standard_outputs.py).

Location: devserver/my_app/services/run_choices.py
"""
import logging
from itertools import product
from math import ceil, floor, sqrt
from typing import Any, Dict, Mapping, Optional

from my_app.lab.output_limits import IMAGE_SIZES, VIDEO_SIZES

logger = logging.getLogger(__name__)

#: Every size is an area: the edge of the square that has it.
EDGE = {"1k": 1024, "1.5k": 1536, "2k": 2048, "480p": 640, "720p": 960}
#: The names a request carries the values under, and the one in `meta.choices`.
ASKED = {"aspect_ratio": "ratio", "size": "size", "seconds": "seconds"}


class NotOffered(ValueError):
    """The request names a value the model has no step for."""


def offered(meta: Optional[Mapping]) -> Optional[Dict[str, dict]]:
    """What the surface shows of a config's choices, or None where it has none."""
    choices = (meta or {}).get("choices")
    if not choices:
        return None
    return {
        name: {key: choices[name].get(key) for key in ("steps", "default", "longest", "up_to")
               if key in ("steps", "default") or choices[name].get(key)}
        for name in ("ratio", "size", "seconds") if name in choices
    }


def dimensions(choices: Mapping, ratio: str, size: str) -> tuple:
    """Width and height for a ratio at a size: the maker's own where the config
    names them, else the two multiples of `grid` nearest to the ratio that stay
    within the area."""
    named = choices.get("pixels")
    if named:
        return tuple(named[size][ratio])
    across, down = map(int, ratio.split(":"))
    if across < down:
        return dimensions(choices, f"{down}:{across}", size)[::-1]
    grid, area = choices["grid"], EDGE[size] ** 2
    exact = (EDGE[size] * sqrt(across / down), EDGE[size] * sqrt(down / across))
    # Rounded first: a square root that is a multiple of the grid must not
    # come out one step below it.
    steps = [{way(round(edge / grid, 6)) * grid for way in (floor, ceil)} for edge in exact]
    return min((pair for pair in product(*steps) if pair[0] * pair[1] <= area),
               key=lambda pair: abs(pair[0] / pair[1] - across / down))


def within(asked: Mapping, limits: Mapping) -> Dict[str, Any]:
    """The values a request names, by the names of `meta.choices`, as far as the
    course leader's limits go: a larger size becomes the largest allowed, and a
    length is left out where none may be chosen."""
    named = {ASKED[field]: asked[field] for field in ASKED if asked.get(field) not in (None, "")}
    for kind, steps in (("image", IMAGE_SIZES), ("video", VIDEO_SIZES)):
        if named.get("size") in steps:
            named["size"] = steps[min(steps.index(named["size"]), steps.index(limits[kind]))]
    if not limits["seconds"]:
        named.pop("seconds", None)
    if any(named.get(name) != (asked.get(field) or None) for field, name in ASKED.items()):
        logger.info("[RUN-CHOICES] %s cut to the course leader's limits: %s", dict(asked), named)
    return named


def params_of(meta: Optional[Mapping], named: Mapping) -> Dict[str, Any]:
    """The chunk's parameters for these values (`within`), {} for none.
    NotOffered for a value the config has no step for."""
    if not named:
        return {}
    choices = (meta or {}).get("choices") or {}
    for name, value in named.items():
        if value not in (choices.get(name) or {}).get("steps", ()):
            raise NotOffered(f"{name} {value!r}")
    params: Dict[str, Any] = {}
    if "ratio" in named or "size" in named:
        ratio = named.get("ratio") or choices["ratio"]["default"]
        if ratio is None:
            raise NotOffered("size without a ratio")
        params["width"], params["height"] = dimensions(
            choices, ratio, named.get("size") or choices["size"]["default"])
        params.update(choices.get("set") or {})
    if "seconds" in named:
        length = choices["seconds"]
        size = named.get("size") or (choices.get("size") or {}).get("default")
        if named["seconds"] > (length.get("up_to") or {}).get(size, named["seconds"]):
            raise NotOffered(f"{named['seconds']} seconds at {size}")
        params[length["param"]] = named["seconds"] * length.get("per_second", 1) + length.get("plus", 0)
    return params


def variant_of(named: Mapping) -> str:
    """The size and length of these values as one word: the gate times a 2k
    picture apart from a 1k one of the same model (generation_abort)."""
    return " ".join(str(named[name]) for name in ("size", "seconds") if name in named)
