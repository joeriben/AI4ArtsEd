"""How far the Flow's model chip goes, as a course leader has it set.

The project lead, 2026-12-23: the resolution „mit Begrenzung im
Kursleiter-Menü“; 2026-12-24: „Bei Sound/Video kann man - sofern im
Kursleitermenü gewählt - auch Zeit einstellmbar machen“. `User.output_limits`
holds the largest size of a picture, the largest of a video, and `seconds`
where the length of a video or sound may be chosen, joined by commas. It holds
as the visible AI sign does (`Snapshot.ai_sign`): for the account's own use and
for the courses it leads. What a model offers within it:
services/run_choices.py.

Location: devserver/my_app/lab/output_limits.py
"""
from typing import Any, Dict, Mapping, Optional

#: The sizes, from the smallest up.
IMAGE_SIZES = ("1k", "1.5k", "2k")
VIDEO_SIZES = ("480p", "720p")
SECONDS = "seconds"
#: What a new account starts with.
DEFAULT: Mapping[str, Any] = {"image": "2k", "video": "480p", "seconds": False}


def limits_of(stored: Optional[str]) -> Dict[str, Any]:
    """The limits a stored value names."""
    named = (stored or DEFAULT_STORED).split(",")
    return {
        "image": next((s for s in IMAGE_SIZES if s in named), DEFAULT["image"]),
        "video": next((s for s in VIDEO_SIZES if s in named), DEFAULT["video"]),
        "seconds": SECONDS in named,
    }


def is_limits(value: Any) -> bool:
    """Whether a request's body names all three limits, and nothing else."""
    return (isinstance(value, dict) and set(value) == set(DEFAULT)
            and value["image"] in IMAGE_SIZES and value["video"] in VIDEO_SIZES
            and isinstance(value["seconds"], bool))


def stored_as(limits: Mapping[str, Any]) -> str:
    """The value that stores these limits."""
    return ",".join([limits["image"], limits["video"]] + ([SECONDS] if limits["seconds"] else []))


DEFAULT_STORED = stored_as(DEFAULT)
