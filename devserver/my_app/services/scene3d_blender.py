"""
Blender for the 3D window of the flow (services/scene3d.py, 2026-12-19): the
scene, as it stands there, rendered with the light of a real sky, or given out
as a Blender file. The work itself is blender_scripts/scene_in_blender.py; this
module reads what the window sends and runs Blender on this machine.

A picture is computed on the card, under the platform's lease. The file is
written on the processor and takes none.
"""
from __future__ import annotations

import json
import logging
import struct
import subprocess
import tempfile
import threading
from pathlib import Path
from typing import List, Optional

from my_app.services.blender_service import get_blender_service
from my_app.services.scene3d import BadRequest, _finite, ground_of

logger = logging.getLogger(__name__)

SCRIPT = "scene_in_blender.py"
#: The longer side of a rendered picture, in pixels.
LONGEST = 1920
#: What a render takes on the card: 5.0 GB with 69 objects of the library in the
#: scene, measured on 2026-12-19.
REQUIRED_MB = 5000
#: The focal lengths a camera of the window can have, in millimetres, with room
#: on both sides (composables/useScene3dView.ts, LENS).
LENSES = (1, 1000)
#: The most pictures a travel of the window has: a minute at 60 a second.
FRAMES = 3601


class Stopped(Exception):
    """The reader has gone."""


def available() -> bool:
    return get_blender_service().is_available()


def read_model(content: bytes) -> dict:
    """The description inside a binary glTF. A model that refers to files beside
    itself is refused: Blender would look for them on this machine."""
    try:
        magic, version, _, length, kind = struct.unpack_from("<4sIII4s", content)
        if (magic, version, kind) != (b"glTF", 2, b"JSON"):
            raise ValueError
        said = json.loads(content[20:20 + length])
        refers = [one for key in ("buffers", "images") for one in said.get(key, []) if "uri" in one]
    except (struct.error, ValueError, TypeError, AttributeError) as e:
        raise BadRequest("the mesh is no binary glTF") from e
    if refers:
        raise BadRequest("the mesh refers to files outside itself")
    return said


def origins_in(model: dict) -> List[str]:
    """Where the things of a scene come from, as the window says it of each."""
    found = []
    for node in model.get("nodes", []):
        thing = (node.get("extras") or {}).get("scene3d") if isinstance(node.get("extras"), dict) else None
        if isinstance(thing, dict) and thing.get("origin"):
            found.append(f"{thing.get('title') or ''}: {thing['origin']}")
    return list(dict.fromkeys(found))


def read_clouds(raw) -> Optional[dict]:
    """The layer of clouds over the sky, as the window counts it; None without."""
    if raw is None:
        return None
    try:
        share, wide = _finite(raw["share"]), _finite(raw["wide"])
        overhead, spot = ([_finite(n) for n in raw[key]] for key in ("overhead", "spot"))
    except (TypeError, KeyError) as e:
        raise BadRequest("the clouds cannot be read") from e
    if None in (share, wide, *overhead, *spot) or len(overhead) != 3 or len(spot) != 3 \
            or not (0 < share <= 1 and 0.1 <= wide <= 45 and all(0 <= n <= 1e7 for n in (*overhead, *spot))):
        raise BadRequest("the clouds cannot be read")
    return {"share": share, "overhead": overhead, "spot": spot, "wide": wide}


def _lens(raw) -> float:
    lens = _finite(raw)
    if lens is None or not LENSES[0] <= lens <= LENSES[1]:
        raise BadRequest("the focal length lies outside what a camera has")
    return lens


def read_path(raw) -> Optional[dict]:
    """The camera travelling, picture by picture, as the window computed it:
    so many a second, each with the world matrix of the camera and its focal
    length. None without."""
    if raw is None:
        return None
    try:
        rate, frames = raw["rate"], raw["frames"]
        if not isinstance(rate, int) or isinstance(rate, bool) or not 1 <= rate <= 60 \
                or not isinstance(frames, list) or not 2 <= len(frames) <= FRAMES:
            raise ValueError
        read = []
        for frame in frames:
            matrix = [_finite(n) for n in frame["matrix"]]
            if len(matrix) != 16 or None in matrix:
                raise ValueError
            read.append({"matrix": matrix, "lens": _lens(frame["lens"])})
    except (ValueError, TypeError, KeyError) as e:
        raise BadRequest("the travel of the camera cannot be read") from e
    return {"rate": rate, "frames": read}


def read_view(text: Optional[str]) -> dict:
    """The camera, the sun, the clouds, the ground, how bright the window makes
    the picture, and its shape."""
    try:
        raw = json.loads(text or "")
        eye, light = raw["eye"], raw["light"]
        numbers = [_finite(n) for n in (*eye["matrix"], eye["fov"], eye["shift"],
                                        light["direction"], light["height"], raw["exposure"], *raw["size"])]
        ground = raw["ground"]
        clouds = read_clouds(raw.get("clouds"))
        lens = _lens(eye["lens"]) if eye.get("lens") is not None else None
        path = read_path(raw.get("path"))
    except (ValueError, TypeError, KeyError) as e:
        raise BadRequest("the view cannot be read") from e
    if len(numbers) != 23 or None in numbers:
        raise BadRequest("the view cannot be read")
    *matrix, fov, shift, direction, height, exposure, wide, high = numbers
    if not (1 <= fov <= 120 and abs(shift) <= 5 and 0 <= height <= 90 and 1e-3 <= exposure <= 100
            and 0.1 <= wide / (high or 1e9) <= 10):
        raise BadRequest("the view lies outside what a camera sees")
    share = LONGEST / max(wide, high)
    return {"eye": {"matrix": matrix, "fov": fov, "shift": shift, **({"lens": lens} if lens else {})},
            "light": {"direction": direction, "height": height}, "clouds": clouds, "path": path,
            "exposure": exposure, "ground": ground_of(ground),
            "size": [2 * round(side * share / 2) for side in (wide, high)]}


def picture(model: bytes, view: dict, client_gone: Optional[threading.Event] = None) -> bytes:
    """The scene rendered, as a JPEG."""
    from my_app.services.gpu_lease_client import gpu_lease_sync
    with gpu_lease_sync(kind="blender", model_id="blender", required_mb=REQUIRED_MB, label="3D scene"):
        if client_gone is not None and client_gone.is_set():
            raise Stopped  # while it stood in the queue: the turn goes back unused
        return _run(model, view, "picture", "scene.jpg", client_gone)


def file(model: bytes, view: dict) -> bytes:
    """The scene as a Blender file, with its textures inside."""
    return _run(model, view, "file", "scene.blend")


def _run(model: bytes, view: dict, wanted: str, name: str,
         client_gone: Optional[threading.Event] = None) -> bytes:
    service = get_blender_service()
    with tempfile.TemporaryDirectory(prefix="scene3d-") as place:
        place = Path(place)
        (place / "scene.glb").write_bytes(model)
        job = {**view, "mesh": str(place / "scene.glb"), wanted: str(place / name)}
        (place / "job.json").write_text(json.dumps(job), encoding="utf-8")
        with open(place / "log.txt", "w+", encoding="utf-8", errors="replace") as log:
            process = subprocess.Popen(
                [service.blender_path, "--background", "--factory-startup", "--python-exit-code", "1",
                 "--python", str(service.scripts_path / SCRIPT), "--", str(place / "job.json")],
                stdout=log, stderr=subprocess.STDOUT, cwd=place)
            try:
                while process.poll() is None:
                    if client_gone is None:
                        process.wait()
                    elif client_gone.wait(0.25):
                        raise Stopped
            finally:
                if process.poll() is None:
                    process.kill()
                    process.wait()
            log.seek(0)
            said = [line.strip() for line in log if line.strip()]
        made = place / name
        if process.returncode or not made.is_file():
            logger.error("[SCENE3D] Blender failed (exit %s):\n%s", process.returncode, "\n".join(said[-20:]))
            raise RuntimeError(f"Blender: {_cause(said)}")
        return made.read_bytes()


def _cause(said: List[str]) -> str:
    """The line of Blender's output that names what went wrong."""
    return next((line for line in reversed(said) if "Error" in line and "script failed" not in line),
                said[-1] if said else "no answer")
