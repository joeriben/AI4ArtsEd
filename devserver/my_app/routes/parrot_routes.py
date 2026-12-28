"""
Silly Parrot routes — /api/parrot/*

    POST /api/parrot/recording        multipart wav  -> {recording_id}
    GET  /api/parrot/stream/<id>      SSE, one event per station
    GET  /api/parrot/sing-again/<id>  SSE, the last station once more, from the
                                      lyrics the chain kept beside the song
    GET  /api/parrot/sung/<id>[?take=<n>]  one generated song, inline (the newest without a take)
    POST /api/parrot/discard/<id>     drop everything for this recording

The recording is never a work: it is staged outside the export store, read
by the stations, and the input file is deleted the moment the chain ends.
Nothing here creates a run, a media-store entry, a favourite or an export,
and /sung deliberately serves inline, never as an attachment: the piece is to
be heard once, not collected. The file name it sends is the stored one, which
carries `_ai_generated` where the disclosure did not get into the sound. See
services/parrot_service.py.
"""

import json
import logging
import os

from flask import Blueprint, jsonify, request, send_file
from my_app.services.safety_level_resolver import resolve_safety_level
from my_app.services.streaming_response import events_with_heartbeat, sse_response

logger = logging.getLogger(__name__)

parrot_bp = Blueprint('parrot', __name__, url_prefix='/api/parrot')

# A backstop against something that is not a recording, not a length rule — the
# length rule is MAX_RECORDING_SECONDS and it is checked below. The page pins
# its wav to 48 kHz, where four minutes is 23 MB; this leaves room for a client
# whose AudioContext would not take a rate and fell back to the device's, which
# on a 96 kHz interface makes the same four minutes 46 MB. Refusing THAT as
# "too long" would be a lie the recorder could not act on.
MAX_UPLOAD_BYTES = 64 * 1024 * 1024
DURATION_SLACK_SECONDS = 3


def _recording_withheld(recording_id: str, directory: str, change: bool = False) -> bool:
    """Whether whoever asks may not read (or, with `change`, discard) the
    recording (services/run_scope.py, UCD-591 F1.2). Its owner lies beside it
    (parrot_service.write_owner); an owner file that cannot be read withholds."""
    from my_app.services.parrot_service import owner_record
    from my_app.services.run_scope import can_mutate_run, can_read_run
    record = owner_record(directory)
    if record is None:
        return True
    if change:
        return not can_mutate_run(record)
    return not can_read_run(recording_id, record)


@parrot_bp.route('/recording', methods=['POST'])
def upload_recording():
    """Take a wav recorded in the browser. Returns an id, stores no work."""
    from my_app.services.parrot_service import (
        MAX_RECORDING_SECONDS, new_recording_dir, discard, write_owner,
    )
    from my_app.services.run_scope import current_owner_scope

    # Asked before the body is touched. request.files materialises the upload,
    # and with no duration cap in front of it there is nothing else between an
    # arbitrary POST and this machine's disk. Content-Length can be absent or
    # lie, so the measurement after the save stays as the backstop.
    if request.content_length and request.content_length > MAX_UPLOAD_BYTES:
        return jsonify({"success": False, "code": "too_long",
                        "error": "recording too large"}), 413

    if 'file' not in request.files:
        return jsonify({"success": False, "error": "no file in request"}), 400
    upload = request.files['file']
    if not upload.filename:
        return jsonify({"success": False, "error": "no file selected"}), 400

    recording_id, directory = new_recording_dir()
    # Whose the recording is, written before the recording itself, so that
    # there is no moment in which it lies there without its owner
    # (services/run_scope.py, UCD-591 F1.2).
    try:
        write_owner(directory, current_owner_scope())
    except OSError as e:
        discard(recording_id)
        logger.error(f"[PARROT] owner of {recording_id} not written: {e}")
        return jsonify({"success": False, "error": "recording could not be kept"}), 500
    path = os.path.join(directory, "recording.wav")
    upload.save(path)

    size = os.path.getsize(path)
    if size > MAX_UPLOAD_BYTES:
        discard(recording_id)
        return jsonify({"success": False, "code": "too_long",
                        "error": "recording too large"}), 413

    # Check the audio itself rather than trusting the client's timer.
    try:
        import soundfile as sf
        info = sf.info(path)
    except Exception as e:
        discard(recording_id)
        return jsonify({"success": False, "error": f"not a readable wav: {e}"}), 400

    # The client stops at the cap; this is for a client that did not.
    if info.duration > MAX_RECORDING_SECONDS + DURATION_SLACK_SECONDS:
        discard(recording_id)
        return jsonify({
            "success": False,
            "code": "too_long",
            "error": f"recording longer than {MAX_RECORDING_SECONDS}s",
        }), 400

    logger.info(f"[PARROT] staged {recording_id}: {info.duration:.1f}s, "
                f"{info.samplerate} Hz, {info.channels}ch, {size} bytes")
    return jsonify({
        "success": True,
        "recording_id": recording_id,
        "duration_seconds": round(info.duration, 2),
        "sample_rate": info.samplerate,
    })


def _event_line(event: dict) -> str:
    """One station event as the line the page reads."""
    return f"data: {json.dumps(event, ensure_ascii=False)}\n\n"


@parrot_bp.route('/stream/<recording_id>', methods=['GET'])
def stream_chain(recording_id: str):
    """Run the four stations, one server-sent event each."""
    from my_app.services.parrot_service import recording_dir, run_chain

    directory = recording_dir(recording_id)
    if not directory or not os.path.isfile(os.path.join(directory, "recording.wav")):
        def missing():
            yield f"data: {json.dumps({'station': 'input', 'status': 'failed', 'error_code': 'recording_not_found', 'error': ''})}\n\n"
        return sse_response(missing())
    if _recording_withheld(recording_id, directory):
        return jsonify({"error": "Forbidden"}), 403

    language = request.args.get('language') or None
    # Which language the page is being read in. NOT `language` above — that one
    # forces the transcriber's decision; this one only asks for its output in a
    # readable form. See parrot_service.run_chain.
    reading = request.args.get('reading') or None
    # A hand-picked config for station 5. Validated in parrot_service against
    # the four it offers; anything else is not an error but simply not a pick,
    # and the chain routes itself. See resolve_singer.
    singer = request.args.get('config') or None
    recording_path = os.path.join(directory, "recording.wav")
    # Resolved here, on the thread that serves the request. The stream below
    # runs after this view has returned, and the checks of the stations need
    # the level.
    level = resolve_safety_level()

    def chain_events(client_gone):
        """The stations' events, on the shared transport and under the run's
        watcher (UCD-771). The stop at Re-enactment's trigger closes this
        stream: the station at work is ended at ComfyUI and at the GPU service
        (generation_abort.ended_when_its_reader_leaves), and no further
        station is started. Until 2026-12-14 the chain ran in a plain generator
        that heard of a closed tab only at its next write, so the song was
        made, and stored, for nobody."""
        from my_app.services import generation_abort
        with generation_abort.ended_when_its_reader_leaves(
                client_gone, kind='parrot', label='PARROT', gpu_service=True) as watched:
            for event in run_chain(recording_path, language=language,
                                   reading=reading, singer=singer, level=level):
                if watched.ended:
                    return
                yield event

    def generate():
        try:
            yield from events_with_heartbeat(chain_events, label='PARROT', frame=_event_line)
        except Exception as e:
            logger.error(f"[PARROT] chain failed for {recording_id}: {e}", exc_info=True)
            yield f"data: {json.dumps({'station': 'chain', 'status': 'failed', 'error': str(e)})}\n\n"
        finally:
            # The input is gone the moment the stations are done with it,
            # whether the chain finished, failed or was stopped.
            try:
                os.remove(recording_path)
            except OSError:
                pass
        # After the `finally`, not in it: a reader that left closes this
        # generator, and a `yield` while it is being closed raises.
        yield f"data: {json.dumps({'station': 'chain', 'status': 'complete'})}\n\n"

    return sse_response(generate())



@parrot_bp.route('/sing-again/<recording_id>', methods=['GET'])
def sing_again_route(recording_id: str):
    """Make the song once more, with the machine picked now. SSE, like the chain.

    Needs no recording, which is gone once the chain has run: it sings the
    lyrics and the style words the chain kept beside the song
    (parrot_service.sing_again). It replaces the song, so it asks whether the
    request may change the recording, not only read it.
    """
    from my_app.services.parrot_service import recording_dir, sing_again

    directory = recording_dir(recording_id)
    if not directory:
        def missing():
            yield f"data: {json.dumps({'station': 'sung', 'status': 'failed', 'error_code': 'recording_not_found', 'error': ''})}\n\n"
            yield f"data: {json.dumps({'station': 'chain', 'status': 'complete'})}\n\n"
        return sse_response(missing())
    if _recording_withheld(recording_id, directory, change=True):
        return jsonify({"error": "Forbidden"}), 403

    # A hand-pick, validated in parrot_service like the chain's; anything else
    # is no pick, and the machine the routing table chose sings again.
    singer = request.args.get('config') or None
    # Resolved on the thread that serves the request, as in stream_chain.
    level = resolve_safety_level()

    def song_events(client_gone):
        """The song once more, under the run's watcher, as in stream_chain
        (UCD-771): the stop at the trigger ends the song at ComfyUI and at
        the GPU service, and nothing is stored for it."""
        from my_app.services import generation_abort
        with generation_abort.ended_when_its_reader_leaves(
                client_gone, kind='parrot', label='PARROT', gpu_service=True) as watched:
            for event in sing_again(directory, singer, level=level):
                if watched.ended:
                    return
                yield event

    def generate():
        try:
            yield from events_with_heartbeat(song_events, label='PARROT', frame=_event_line)
        except Exception as e:
            logger.error(f"[PARROT] singing again failed for {recording_id}: {e}", exc_info=True)
            yield f"data: {json.dumps({'station': 'chain', 'status': 'failed', 'error': str(e)})}\n\n"
        # After the `try`, not in a `finally`: a reader that left closes this
        # generator, and a `yield` while it is being closed raises.
        yield f"data: {json.dumps({'station': 'chain', 'status': 'complete'})}\n\n"

    return sse_response(generate())


@parrot_bp.route('/sung/<recording_id>', methods=['GET'])
def sung(recording_id: str):
    """Serve one song inline, never as an attachment, under its stored name."""
    from my_app.services.parrot_service import recording_dir, sung_path

    directory = recording_dir(recording_id)
    if not directory:
        return jsonify({"success": False, "error": "not found"}), 404
    if _recording_withheld(recording_id, directory):
        return jsonify({"error": "Forbidden"}), 403
    # Each song made for the recording is kept under its take number
    # (parrot_service.sung_path); without one, the newest is served. A take
    # that is not a number names no song, rather than the newest one.
    raw = request.args.get('take')
    if raw is not None and not (raw.isascii() and raw.isdigit()):
        return jsonify({"success": False, "error": "no such take"}), 404
    path = sung_path(directory, int(raw) if raw is not None else None)
    if path is None:
        return jsonify({"success": False, "error": "nothing sung yet"}), 404
    # The extension is the station's, because the format is the chunk's: the
    # music models hand back mp3 and the speech chunk wav. Serving wav bytes as
    # audio/mpeg makes them silent in the browser.
    types = {"mp3": "audio/mpeg", "wav": "audio/wav",
             "flac": "audio/flac", "ogg": "audio/ogg"}
    mimetype = types[path.rsplit(".", 1)[1]]

    from my_app.services.ai_sign import signed_answer
    response = (signed_answer(path, mimetype, os.path.basename(path))
                or send_file(path, mimetype=mimetype, as_attachment=False, conditional=True))
    response.headers['Cache-Control'] = 'no-store'
    return response


@parrot_bp.route('/discard/<recording_id>', methods=['POST'])
def discard_recording(recording_id: str):
    """Drop the recording and anything made from it (its owner file with it)."""
    from my_app.services.parrot_service import discard, recording_dir
    directory = recording_dir(recording_id)
    if directory and _recording_withheld(recording_id, directory, change=True):
        return jsonify({"error": "Forbidden"}), 403
    discard(recording_id)
    return jsonify({"success": True})
