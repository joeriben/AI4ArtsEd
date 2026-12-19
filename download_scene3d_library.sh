#!/bin/bash
# AI4ArtsEd DevServer - the objects of the flow's 3D window
#
# Fetches what devserver/config/scene3d_library.json names: 658 objects and 21
# grounds, 1.5 GB once they are there. Without them the window opens with what
# lies on the table alone, on a smooth floor.
#
# The grounds are pictures of grass, sand, paving and the like, from Poly Haven
# and ambientCG (both CC0); the water and the smooth floor are the platform's own.
# 312 come from Poly Haven (CC0) as the browser opens them, glTF with 1k
# textures. The other 346 are too heavy for a browser at their source (Sketchfab
# models under CC BY 4.0 and CC0 out of the Objaverse collection, people and
# animals of Microsoft Rocketbox under MIT, trees and rocks of Poly Haven):
# Blender makes each ready on this machine, on the processor, as the catalogue
# says (devserver/blender_scripts/prepare_object.py), and draws its small
# picture. For that the raw models are fetched one after another and deleted
# again, 6.6 GB altogether. It takes about half an hour. Blender is needed for
# it: the one of download_blender.sh, else the system's (4.0 or later);
# BLENDER_PATH names another. Without one those 346 are left out.
#
# Target: cache/scene3d_library/ (gitignored), or SCENE3D_LIBRARY_DIR.
#
# Idempotent: an object that is there is kept, one that was interrupted is
# fetched again, and one whose making changed in the catalogue is made anew.
# Pass --force to refetch all.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
TARGET="${SCENE3D_LIBRARY_DIR:-${SCRIPT_DIR}/cache/scene3d_library}"
if [ -z "${BLENDER_PATH:-}" ] && [ -x "$SCRIPT_DIR/blender/blender" ]; then
    export BLENDER_PATH="$SCRIPT_DIR/blender/blender"
fi

python3 - "$SCRIPT_DIR/devserver/config" "$TARGET" "${1:-}" <<'PY'
import hashlib
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.parse
import urllib.request
import zipfile
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

config, target, force = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3] == "--force"
catalogue = json.loads((config / "scene3d_library.json").read_text(encoding="utf-8"))
PICTURE, MODEL, MADE = "thumb.webp", "model.glb", "made.json"
WORKSHOP = config.parent / "blender_scripts" / "prepare_object.py"
BLENDER = shutil.which(os.environ.get("BLENDER_PATH", "blender"))


def fetch(url, tries=4):
    request = urllib.request.Request(url, headers={"User-Agent": "scene3d-library-download"})
    for left in reversed(range(tries)):
        try:
            with urllib.request.urlopen(request, timeout=120) as answer:
                return answer.read()
        except OSError:
            if not left:
                raise
            time.sleep(3 * (tries - left))


def keep(folder, path, content):
    """Writes a file of an object, whole or not at all."""
    place = (folder / path).resolve()
    if not place.is_relative_to(folder):
        raise ValueError(f"unexpected file {path}")
    place.parent.mkdir(parents=True, exist_ok=True)
    half = place.with_name(place.name + ".part")
    half.write_bytes(content)
    os.replace(half, place)
    return len(content)


def drawn(thing):
    """The picture the platform drew itself: Poly Haven's of a row of plants
    shows them too small."""
    picture = config / "scene3d_thumbs" / f"{thing['id']}.webp"
    return picture.read_bytes() if picture.is_file() else None


def poly_haven(name, folder):
    """The glTF of Poly Haven and what belongs to it, the glTF last."""
    entry = json.loads(fetch(f"https://api.polyhaven.com/files/{name}"))["gltf"]["1k"]["gltf"]
    got = 0
    for path, what in (*entry["include"].items(), (f"{name}_1k.gltf", entry)):
        if not what["url"].startswith("https://dl.polyhaven.org/"):
            raise ValueError(f"unexpected address {what['url']}")
        content = fetch(what["url"])
        if hashlib.md5(content).hexdigest() != what["md5"]:
            raise ValueError(f"{path} arrived damaged")
        got += keep(folder, path, content)
    return got


def from_poly_haven(thing, folder):
    name = thing["id"]
    return keep(folder, PICTURE, drawn(thing) or fetch(
        f"https://cdn.polyhaven.com/asset_img/thumbs/{name}.png?width=128&height=128&format=webp")) + poly_haven(name, folder)


def ground(thing, folder):
    """The three pictures of a ground, its colour last."""
    source, asset = catalogue["sources"][thing["source"]], thing.get("asset")
    names = {"color": "Diffuse", "normal": "nor_gl", "rough": "Rough"}
    if "tile" not in thing["ground"]:
        return keep(folder, PICTURE, drawn(thing))
    if thing["source"] == "window":
        pictures = {name: (config / "scene3d_grounds" / thing["id"] / f"{name}.jpg").read_bytes() for name in names}
    elif "files" in source:
        packed = fetch(source["files"].format(asset=asset))
        if hashlib.sha256(packed).hexdigest() != thing["sha256"]:
            raise ValueError("the pictures arrived damaged")
        with zipfile.ZipFile(io.BytesIO(packed)) as box:
            pictures = {name: box.read(f"{asset}_1K-JPG_{called}.jpg")
                        for name, called in (("color", "Color"), ("normal", "NormalGL"), ("rough", "Roughness"))}
    else:
        entry, pictures = json.loads(fetch(f"https://api.polyhaven.com/files/{asset}")), {}
        for name, called in names.items():
            what = entry[called]["1k"]["jpg"]
            if not what["url"].startswith("https://dl.polyhaven.org/"):
                raise ValueError(f"unexpected address {what['url']}")
            pictures[name] = fetch(what["url"])
            if hashlib.md5(pictures[name]).hexdigest() != what["md5"]:
                raise ValueError(f"{name} arrived damaged")
    return keep(folder, PICTURE, drawn(thing)) + sum(keep(folder, f"{name}.jpg", pictures[name]) for name in reversed(names))


def raw(thing, folder):
    """Fetches what an object is made of: its model, and the figure in the pose
    it is to stand in, None where it comes with its own."""
    source = catalogue["sources"][thing["source"]]
    if "files" not in source:
        got = poly_haven(thing["asset"], folder)
        return folder / f"{thing['asset']}_1k.gltf", None, got
    if isinstance(thing["from"], str):
        content = fetch(source["files"] + thing["from"])
        if hashlib.sha256(content).hexdigest() != thing["sha256"]:
            raise ValueError("the model arrived damaged")
        return folder / "raw.glb", None, keep(folder, "raw.glb", content)
    got = sum(keep(folder, Path(file).name, fetch(source["files"] + urllib.parse.quote(f"{thing['asset']}/{file}")))
              for file in thing["from"])
    if "pose" not in thing:
        return folder / Path(thing["from"][0]).name, None, got
    got += keep(folder, "pose/pose.fbx", fetch(source["files"] + urllib.parse.quote(f"Animations/{thing['pose']}")))
    return folder / Path(thing["from"][0]).name, folder / "pose" / "pose.fbx", got


def made(thing):
    """What an object was made of and how, to tell whether it still holds."""
    return json.dumps({key: thing.get(key) for key in ("asset", "from", "sha256", "pose", "how")}, sort_keys=True)


def prepared(thing, folder):
    """An object too heavy for a browser, made ready by Blender."""
    target.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=target, prefix=".raw-") as place:
        place = Path(place).resolve()
        model, pose, got = raw(thing, place)
        out = place / "out"
        out.mkdir()
        job = {"model": str(model), "glb": str(out / MODEL), "picture": str(out / PICTURE), "how": thing["how"]}
        if pose:
            job["animation"] = str(pose)
        (place / "job.json").write_text(json.dumps(job), encoding="utf-8")
        run = subprocess.run(
            ["nice", "-n", "19", BLENDER, "--background", "--factory-startup", "-t", "4", "--python-exit-code", "1",
             "--python", str(WORKSHOP), "--", str(place / "job.json")], capture_output=True, text=True, cwd=place)
        if run.returncode or not (out / MODEL).is_file() or not (out / PICTURE).is_file():
            said = [line for line in (run.stdout + run.stderr).splitlines() if line.strip()]
            raise RuntimeError("Blender: " + " / ".join(said[-3:]))
        for name in (PICTURE, MODEL):
            keep(folder, name, (out / name).read_bytes())
        keep(folder, MADE, made(thing).encode())
    return got


def bring(thing):
    """The model comes last: the platform offers an object once it is there."""
    folder = (target / thing["id"]).resolve()
    if "ground" in thing:
        there = (folder / ("color.jpg" if "tile" in thing["ground"] else PICTURE)).is_file()
        return 0 if there and not force else ground(thing, folder)
    ready = "how" in thing
    there = (folder / (MODEL if ready else f"{thing['id']}_1k.gltf")).is_file() and (folder / PICTURE).is_file()
    if there and ready:
        there = (folder / MADE).is_file() and (folder / MADE).read_text(encoding="utf-8") == made(thing)
    if there and not force:
        return 0
    return (prepared if ready else from_poly_haven)(thing, folder)


things, total, missing = catalogue["things"], 0, []
if not BLENDER:
    things = [thing for thing in things if "how" not in thing]
    print(f"Blender is not installed: {len(catalogue['things']) - len(things)} objects that need it are left out.")
for left in target.glob(".raw-*"):  # of a run that was interrupted
    shutil.rmtree(left, ignore_errors=True)
with ThreadPoolExecutor(4) as pool:
    running = {pool.submit(bring, thing): thing["id"] for thing in things}
    for done, one in enumerate(as_completed(running), 1):
        try:
            total += one.result()
        except Exception as e:
            missing.append(f"{running[one]}: {e}")
        if done % 25 == 0 or done == len(things):
            print(f"  {done} of {len(things)} objects, {total / 1e6:.0f} MB fetched", flush=True)
if missing:
    sys.exit("Not fetched, run the script again:\n  " + "\n  ".join(missing))
print(f"Objects of the 3D window in {target}")
PY
