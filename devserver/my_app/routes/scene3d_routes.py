"""
/api/flow/scene3d — the 3D window of the flow (services/scene3d.py, 2026-12-16).

  GET  /library               the objects of the library that are installed
  GET  /library/<id>/<file>   the files of one of them
  POST /turn                  one message of the dialogue:
                              {message, selected, scene, history, library, stream}
                              → {change, reply, model_used}
                              `selected` is a list of ids, `library` what the
                              person drew into the library of the window
  POST /split                 the objects a description names (2026-12-18):
                              {text, there, stream} → {objects, model_used}
                              (services/scene3d_list.py)
  POST /make                  one of them built: {name, what, size, text,
                              others, stream} → {parts, model_used}
  POST /keep                  the scene as the window is left, or single
                              objects of it under the star (2026-12-18):
                              form fields `mesh` (binary glTF), `still` (JPEG),
                              `names`, `device_id` → {run_id, mesh, still}
                              Here and in the next two, `own_picture=true` says
                              that a picture somebody brought in stands in it:
                              the result is marked as edited with AI
  POST /render                the scene rendered by Blender (2026-12-19): form
                              fields `mesh`, `view` (JSON: eye, light, ground,
                              exposure, size),
                              `names`, `device_id`, the stream's flag
                              → {run_id, image}
  POST /blend                 the scene as a Blender file: `mesh`, `still`,
                              `view`, `names` → the file
  POST /film                  the camera travelling through the scene, as the
                              window wrote it (2026-12-20): form fields `film`
                              (MP4 or WebM), `names`, `device_id`, the stream's
                              flag → {run_id, video}

A turn, a list and an object built write nothing: no run, no record, no conversation. What was said lives
in the window and ends with it. What the window leaves is the scene, as one 3D
model with a picture of it, in a run of its own like every 3D result: the table
lays it as a 3D card, and the favourites keep it as one. A picture rendered of it
is a run of its own too, and so is a video of the camera travelling through it.

The level is resolved here, in the view, on the request thread
(safety_level_resolver). What comes in passes the intake of the chats (names,
addresses, the lists): the message, the names in the scene and in the library,
which are the words a card on the table and a favourite carry, and every line of
the history. The model's reply and
the names it gives to what it builds pass the check of the result.

Location: devserver/my_app/routes/scene3d_routes.py
"""
from __future__ import annotations

import io
import logging
import re
import threading
from typing import Optional

from flask import Blueprint, abort, jsonify, request, send_file, send_from_directory

from my_app.services import generation_abort, safety_level_resolver, scene3d, scene3d_blender, scene3d_list
from my_app.services.safety_gate import (
    check_intake,
    check_result_image,
    check_result_text,
    check_result_video,
    remember_chat_reply,
)
from my_app.services.streaming_response import TRANSPORT_FLAGS, answered_either_way, object_body
from my_app.services.watermark_service import DIGITAL_SOURCE_TYPE_MODIFIED, unmarked_filename

logger = logging.getLogger(__name__)
scene3d_bp = Blueprint("scene3d", __name__, url_prefix="/api/flow/scene3d")


@scene3d_bp.route("/library", methods=["GET"])
def library():
    """The installed objects, each with the address it opens at and the one of
    its picture, and whether Blender is there to render the scene."""
    return jsonify({"blender": scene3d_blender.available(), "things": [
        {key: thing[key] for key in ("id", "folder", "source", "license", "authors", "title", "page", "reduced",
                                     "parts", "long", "turn", "ground")}
        | {"url": place if thing["ground"] else f"{place}/{scene3d.file_of(thing)}", "thumb": f"{place}/thumb.webp"}
        for thing in scene3d.library()
        for place in [f"/api/flow/scene3d/library/{thing['id']}"]]}), 200


@scene3d_bp.route("/library/<thing_id>/<path:filename>", methods=["GET"])
def library_file(thing_id: str, filename: str):
    """A file of a catalogued object: the model, what it refers to, the picture."""
    folder = scene3d.folder_of(thing_id)
    if folder is None:
        abort(404)
    return send_from_directory(str(folder), filename, max_age=86400)


def _streamed(run, level: str, label: str):
    data, refusal = object_body(silent=True)
    if refusal:
        payload, http_status = refusal
        return jsonify(payload), http_status
    return answered_either_way(data, run, data, level, label=label)


@scene3d_bp.route("/turn", methods=["POST"])
def turn():
    return _streamed(_run_turn, safety_level_resolver.resolve_safety_level(), "SCENE3D-TURN")


@scene3d_bp.route("/split", methods=["POST"])
def split():
    return _streamed(_run_split, safety_level_resolver.resolve_safety_level(), "SCENE3D-SPLIT")


@scene3d_bp.route("/make", methods=["POST"])
def make():
    return _streamed(_run_make, safety_level_resolver.resolve_safety_level(), "SCENE3D-MAKE")


def _asked(ask, label: str, client_gone: Optional[threading.Event]):
    """What the model answered, and None; or None and the answer that ends the
    request. Nothing is saved on the way, so the question stops where its reader
    has gone: a local model's prompt ends at ComfyUI with it
    (generation_abort.ended_when_its_reader_leaves)."""
    if client_gone is not None and client_gone.is_set():
        return None, generation_abort.stopped_answer()
    run = None
    try:
        with generation_abort.ended_when_its_reader_leaves(
                client_gone, kind="scene3d", label=label) as run:
            answer = ask()
    except Exception as e:  # noqa: BLE001 - said to whoever asked, with its cause
        if run is not None and run.ended:
            return None, generation_abort.stopped_answer()
        logger.error("[SCENE3D] no answer (%s): %s", label, e)
        return None, ({"error": str(e)}, 502)
    return (None, generation_abort.stopped_answer()) if run.ended else (answer, None)


def _refused(check, *texts: str):
    """The answer to a request with a text the intake refuses, None where all
    pass. One that is empty is not asked about."""
    for text in filter(None, texts):
        verdict = check(text)
        if not verdict.passed:
            return _stopped(verdict)
    return None


def _run_split(data: dict, level: str, client_gone: Optional[threading.Event] = None):
    """A description, split into its objects. What the model wrote is checked as
    one text: each entry stands beside the others it was written with."""
    try:
        text = scene3d.read_text(data.get("text"), "text")
        there = data.get("there") or []
        if not text:
            raise scene3d.BadRequest("text is empty")
        if not isinstance(there, list):
            raise scene3d.BadRequest("there is not a list")
        there = [name for i, one in enumerate(there) if (name := scene3d.read_text(one, f"there[{i}]"))]
    except scene3d.BadRequest as wrong:
        return {"error": str(wrong)}, 400
    refusal = _refused(lambda one: check_intake(one, level=level, kind="chat", field="text"), text) \
        or _refused(lambda one: check_intake(one, level=level, kind="chat", field="there"), *there)
    if refusal:
        return refusal
    answer, ends = _asked(lambda: scene3d_list.split(text, there, level=level, client_gone=client_gone),
                          "SCENE3D-SPLIT", client_gone)
    if ends:
        return ends
    verdict = check_result_text(scene3d_list.texts_of(answer["objects"]), level=level, field="reply")
    return _stopped(verdict) if not verdict.passed else (answer, 200)


def _run_make(data: dict, level: str, client_gone: Optional[threading.Event] = None):
    """One object of the list, built. Its name and what it looks like may have
    been written by the person."""
    try:
        wanted = scene3d_list.read_wanted(data)
    except scene3d.BadRequest as wrong:
        return {"error": str(wrong)}, 400
    refusal = _refused(lambda one: check_intake(one, level=level, kind="chat", field="text"),
                       wanted["name"], wanted["what"], wanted["text"], *wanted["others"])
    if refusal:
        return refusal
    answer, ends = _asked(lambda: scene3d_list.make(wanted, level=level, client_gone=client_gone),
                          "SCENE3D-MAKE", client_gone)
    if ends:
        return ends
    for name in dict.fromkeys(part["name"] for part in answer["parts"]):
        verdict = check_result_text(name, level=level, field="reply")
        if not verdict.passed:
            return _stopped(verdict)
    return answer, 200


def _run_turn(data: dict, level: str, client_gone: Optional[threading.Event] = None):
    """One turn, and the ``(payload, http_status)`` it answers with."""
    try:
        message = scene3d.read_text(data.get("message"), "message")
        if not message:
            raise scene3d.BadRequest("message is empty")
        scene = scene3d.read_scene(data.get("scene"))
        history = scene3d.read_history(data.get("history"))
        own = scene3d.read_own_things(data.get("library"))
    except scene3d.BadRequest as wrong:
        return {"error": str(wrong)}, 400
    selected = data.get("selected") or []
    known = {piece["id"] for thing in scene["things"] for piece in (thing, *thing.get("parts", []))}
    if not isinstance(selected, list) or not all(isinstance(s, str) and s in known for s in selected):
        return {"error": "selected names nothing in the scene"}, 400

    # A name the model gave to what it built comes back here with every turn. It
    # passed the check of the result below, and the intake knows such a text.
    refusal = _refused(lambda one: check_intake(one, level=level, kind="chat", field="message"), message) \
        or _refused(lambda one: check_intake(one, level=level, kind="chat", field="scene"), *scene3d.names_in(scene))
    if refusal:
        return refusal
    # A line the intake refuses is left out, as in the chats: the window still
    # shows it, and a conversation does not end on it.
    passed = []
    for line in history:
        if check_intake(line["text"], level=level, kind="chat", field="history").passed:
            passed.append(line)
        else:
            logger.warning("[SCENE3D] a line of the history was refused at the intake "
                           "and is left out")
    # So is what lies in the library under a refused name: nobody spoke of it.
    own = [thing for thing in own
           if check_intake(thing["what"], level=level, kind="chat", field="library").passed]
    answer, ends = _asked(lambda: scene3d.answer(message, selected, scene, passed, own, level=level,
                                                 client_gone=client_gone), "SCENE3D-TURN", client_gone)
    if ends:
        return ends
    # Each by itself: that is how the names come back with the next turn.
    for text in (answer["reply"], *scene3d.names_given(answer["change"])):
        verdict = check_result_text(text, level=level, field="reply")
        if not verdict.passed:
            return _stopped(verdict)
    if answer["reply"]:
        remember_chat_reply(answer["reply"], level=level)
    return answer, 200


_DEVICE_ID = re.compile(r"[A-Za-z0-9_-]{1,128}")


def _sent(**files: bytes):
    """The files of a form, each beginning as it has to."""
    contents = []
    for name, begins in files.items():
        file = request.files.get(name)
        content = file.read() if file else b""
        if not content.startswith(begins):
            raise scene3d.BadRequest(f"{name} is missing or of another kind")
        contents.append(content)
    return contents


def _names_and_device():
    device_id = request.form.get("device_id") or None
    if device_id is not None and not _DEVICE_ID.fullmatch(device_id):
        raise scene3d.BadRequest("device_id malformed")
    return " ".join((request.form.get("names") or "").split()), device_id


def _made_of() -> dict:
    """What the marking of a result says beyond "generated": a scene somebody's
    own picture stands in is an edited one, as the window says it."""
    if request.form.get("own_picture") != "true":
        return {}
    return {"digital_source_type": DIGITAL_SOURCE_TYPE_MODIFIED}


def _run_of(names: str, device_id: Optional[str], level: str):
    """A run of the window, with the names of what stands in the scene as its
    words."""
    from config import JSON_STORAGE_DIR
    from my_app.services.pipeline_recorder import LivePipelineRecorder, generate_run_id

    recorder = LivePipelineRecorder(
        run_id=generate_run_id(suffix="scene3d"), config_name=KEPT_CONFIG, safety_level=level,
        device_id=device_id, base_path=JSON_STORAGE_DIR,
    )
    if names:
        recorder.save_entity("input", names)
    return recorder


def _recorded(picture: bytes, names: str, device_id: Optional[str], level: str, **metadata):
    """A run with a picture that passed the check of the result, and None; or
    None and the answer that refuses it, or that ends a stopped run."""
    recorder = _run_of(names, device_id, level)
    run_id = recorder.run_id
    shown = recorder.save_entity("output_image", picture,
                                 metadata={"config": KEPT_CONFIG, "format": "jpg", **metadata})
    verdict = check_result_image(recorder.final_folder / shown, level=level,
                                 recorder=recorder, entity=recorder.sequence_number)
    if generation_abort.current_run_aborted():
        recorder.take_back()
        return None, generation_abort.stopped_answer()
    if not verdict.passed:
        logger.warning("[SCENE3D] the picture of a scene was refused; nothing kept (%s)", run_id)
        return None, _stopped(verdict)
    return recorder, None


@scene3d_bp.route("/keep", methods=["POST"])
def keep():
    """The scene the window leaves, kept as a run: the picture of it
    (`output_image`) and the model (`output_3d`), as a 3D result is kept, and
    the names of what stands in it as the words of the run. The names pass the
    intake, the picture the check of the result; the model goes out as clear as
    its picture (pipeline_recorder.entity_cleared_for_delivery). A picture that
    is refused leaves no model behind it."""
    try:
        model, picture = _sent(mesh=GLTF, still=JPEG)
        names, device_id = _names_and_device()
    except scene3d.BadRequest as wrong:
        return jsonify({"error": str(wrong)}), 400
    level = safety_level_resolver.resolve_safety_level()
    refusal = _refused(lambda one: check_intake(one, level=level, kind="chat", field="names"), names)
    if refusal:
        return jsonify(refusal[0]), refusal[1]
    made_of = _made_of()
    recorder, refusal = _recorded(picture, names, device_id, level, **made_of)
    if refusal:
        return jsonify(refusal[0]), refusal[1]
    recorder.save_entity("output_3d", model, metadata={
        "config": KEPT_CONFIG, "format": "glb", "size_bytes": len(model), **made_of,
    })
    recorder.mark_complete()
    logger.info("[SCENE3D] kept a scene as %s (%d bytes)", recorder.run_id, len(model))
    return jsonify({"run_id": recorder.run_id, "mesh": f"/api/media/3d/{recorder.run_id}",
                    "still": f"/api/media/image/{recorder.run_id}/0"}), 201


@scene3d_bp.route("/render", methods=["POST"])
def render():
    """The scene rendered by Blender, kept as a run with its picture. It waits
    for the card, so the answer can travel as a stream."""
    try:
        model, = _sent(mesh=GLTF)
        names, device_id = _names_and_device()
        view = scene3d_blender.read_view(request.form.get("view"))
        origins = scene3d_blender.origins_in(scene3d_blender.read_model(model))
        if view["ground"] and view["ground"]["origin"]:
            origins.append(view["ground"]["origin"])
        data = {"model": model, "origins": origins, "view": view, "names": names, "device_id": device_id,
                "made_of": _made_of()}
    except scene3d.BadRequest as wrong:
        return jsonify({"error": str(wrong)}), 400
    asked = {flag: request.form.get(flag) == "true" for flag in TRANSPORT_FLAGS}
    return answered_either_way(asked, _run_render, data, safety_level_resolver.resolve_safety_level(),
                               label="SCENE3D-RENDER")


def _run_render(data: dict, level: str, client_gone: Optional[threading.Event] = None):
    """Blender ends with its reader, and so do the checks before and after it."""
    with generation_abort.ended_when_its_reader_leaves(client_gone, kind="scene3d", label="SCENE3D-RENDER"):
        refusal = _refused(lambda one: check_intake(one, level=level, kind="chat", field="names"), data["names"])
        if generation_abort.current_run_aborted():
            return generation_abort.stopped_answer()
        if refusal:
            return refusal
        try:
            picture = scene3d_blender.picture(data["model"], data["view"], client_gone)
        except scene3d_blender.Stopped:
            return generation_abort.stopped_answer()
        except Exception as e:  # noqa: BLE001 - said to whoever asked, with its cause
            logger.error("[SCENE3D] not rendered: %s", e)
            return {"error": str(e)}, 502
        # Who made what stands in the picture stays with it.
        recorder, refusal = _recorded(picture, data["names"], data["device_id"], level,
                                      renderer="Blender", origins=data["origins"], **data["made_of"])
        if refusal:
            return refusal
        recorder.mark_complete()
        return {"run_id": recorder.run_id, "image": f"/api/media/image/{recorder.run_id}/0"}, 200


@scene3d_bp.route("/blend", methods=["POST"])
def blend():
    """The scene as a Blender file, which has no place for the marking: its name
    says it. Nothing of it is kept here. Its names and
    the picture of it pass what those of a kept scene pass."""
    try:
        model, picture = _sent(mesh=GLTF, still=JPEG)
        names, _ = _names_and_device()
        scene3d_blender.read_model(model)
        view = scene3d_blender.read_view(request.form.get("view"))
    except scene3d.BadRequest as wrong:
        return jsonify({"error": str(wrong)}), 400
    level = safety_level_resolver.resolve_safety_level()
    refusal = _refused(lambda one: check_intake(one, level=level, kind="chat", field="names"), names)
    if refusal:
        return jsonify(refusal[0]), refusal[1]
    verdict = check_result_image(picture, level=level)
    if not verdict.passed:
        payload, status = _stopped(verdict)
        return jsonify(payload), status
    try:
        made = scene3d_blender.file(model, view)
    except Exception as e:  # noqa: BLE001 - said to whoever asked, with its cause
        logger.error("[SCENE3D] no Blender file: %s", e)
        return jsonify({"error": str(e)}), 502
    return send_file(io.BytesIO(made), mimetype="application/x-blender", as_attachment=True,
                     download_name=unmarked_filename("scene.blend"))


@scene3d_bp.route("/film", methods=["POST"])
def film():
    """The camera travelling through the scene, as the window wrote it, kept
    as a run with the video (`output_video`), as a generated video is kept. The
    names pass the intake and the video the check of the result, frames and
    motion. That check takes the card, so the answer can travel as a stream."""
    try:
        file = request.files.get("film")
        content = file.read() if file else b""
        kind = "mp4" if content[4:8] == b"ftyp" else "webm" if content.startswith(WEBM) else None
        if not kind:
            raise scene3d.BadRequest("film is missing or of another kind")
        names, device_id = _names_and_device()
    except scene3d.BadRequest as wrong:
        return jsonify({"error": str(wrong)}), 400
    asked = {flag: request.form.get(flag) == "true" for flag in TRANSPORT_FLAGS}
    data = {"film": content, "kind": kind, "names": names, "device_id": device_id, "made_of": _made_of()}
    return answered_either_way(asked, _run_film, data, safety_level_resolver.resolve_safety_level(),
                               label="SCENE3D-FILM")


@generation_abort.ends_with_its_reader(kind="scene3d", label="SCENE3D-FILM")
def _run_film(data: dict, level: str):
    refusal = _refused(lambda one: check_intake(one, level=level, kind="chat", field="names"), data["names"])
    if refusal:
        return refusal
    recorder = _run_of(data["names"], data["device_id"], level)
    shown = recorder.save_entity("output_video", data["film"], metadata={
        "config": KEPT_CONFIG, "format": data["kind"], "size_bytes": len(data["film"]), **data["made_of"],
    })
    verdict = check_result_video(recorder.final_folder / shown, level=level,
                                 recorder=recorder, entity=recorder.sequence_number)
    if generation_abort.current_run_aborted():
        recorder.take_back()
        return generation_abort.stopped_answer()
    if not verdict.passed:
        logger.warning("[SCENE3D] the video of a scene was refused; nothing kept (%s)", recorder.run_id)
        return _stopped(verdict)
    recorder.mark_complete()
    logger.info("[SCENE3D] kept a video of a scene as %s (%d bytes)", recorder.run_id, len(data["film"]))
    return {"run_id": recorder.run_id, "video": f"/api/media/video/{recorder.run_id}/0"}, 200


GLTF, JPEG = b"glTF", b"\xff\xd8\xff"
#: The beginning of a WebM file (EBML); an MP4 says `ftyp` after its first four bytes.
WEBM = b"\x1a\x45\xdf\xa3"
#: What a kept scene's run is made by, as `config_name` and on its entities.
KEPT_CONFIG = "scene3d"


def _stopped(verdict):
    return {"error": "safety_blocked", "safety_block": verdict.block()}, 403
