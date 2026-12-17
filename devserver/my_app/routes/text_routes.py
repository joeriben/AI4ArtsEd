"""
Text Routes — the doors of the Latent Text Lab

Proxies REST + SSE endpoints for dekonstruktive LLM operations, including
the rep-engineering and bias-probe endpoints.
Stage 5 of the move to ComfyUI: the coreference contrast, BBQ, Representation
Engineering and the model row are answered from services/text_probes and
services/text_presets (one prompt of a node of the platform's package on
ComfyUI; the table config/local_llm_weights.json), the tokenizer doors from
ComfyUI's HTTP routes. The routes no surface named (models, load, unload,
embedding, interpolate, attention, contrast-control, generate, variations,
layers) were struck in stage 8.

Endpoints:
- GET  /api/text/presets - List available model presets (?scenario=<row>, or all for every member of every row)
- POST /api/text/tokenize - Cut a text into tokens (no GPU, no model)
- GET  /api/text/tokenizers - Which tokenizers this machine has
- POST /api/text/encoder-rows - Which piece stands in which row at CLIP and T5 (no GPU, no model)
- POST /api/text/rep-engineering - Representation Engineering (Zou 2023)
- POST /api/text/live - a text written while its temperature, axes and pace are played (text/event-stream)
- POST /api/text/live/<run_id>/controls - the controls of a played text, moved while it is written
- GET /api/text/live/axes - the axes a played text opens with, in the page's language
- GET /api/text/live/dahl - what the machine of Dahl's mode offers, in the page's language
- POST /api/text/bias-probe - Bias Archaeology
- POST /api/text/bbq-probe - BBQ: does the model name someone where the text does not say?
- GET  /api/text/bbq-overview - what is in the benchmark, without running a model
- GET  /api/text/bbq-sample - a fresh draw of questions for one run
- POST /api/text/bbq-record - keep one finished model series
- GET  /api/text/bbq-stats - the platform's own history of the bias score
- GET  /api/text/bias-corpus - the pairs one run walks, without running a model

The checks of the platform: every text a person sends passes the intake before
anything reads it, the tokenizer and the encoder rows included, although no
model sees what they cut. What Representation Engineering writes passes the
result check before it is shown, and so does what the played text writes: it is
held until a sentence is closed and handed over only once the check has passed it. The coreference contrast and BBQ write no text:
they read which of the given answers a model prefers, and what they return is
the corpus's text and that choice. The level is resolved in each view.
"""

import functools
import logging
import re
import threading
import uuid
from my_app.services.own_loop import run_blocking
import json
from pathlib import Path

from flask import Blueprint, request, jsonify

from my_app.services.safety_gate import check_intake_texts, check_result_text
from my_app.services.safety_level_resolver import resolve_safety_level
from my_app.services.run_scope import can_mutate_scope, current_owner_scope
from my_app.services.streaming_response import (answered_either_way, events_with_heartbeat,
                                                sse_response)

logger = logging.getLogger(__name__)

text_bp = Blueprint('text', __name__, url_prefix='/api/text')


def _get_client():
    """Get TextClient singleton (lazy import)."""
    from my_app.services.text_client import get_text_client
    return get_text_client()


# The tokenizers the comparison instrument offers: id, label, role. A table
# under devserver/config/, not code — a model id is data. Read on every call;
# it is a few hundred bytes, and an edit to the table is live at once.
_TOKENIZER_CATALOGUE = Path(__file__).resolve().parent.parent.parent / "config" / "tokenizer_catalogue.json"


def _tokenizer_catalogue() -> list:
    """The rows of the table. Raises OSError, ValueError or KeyError with the
    cause when the file is missing, no JSON, or holds no `tokenizers`."""
    with open(_TOKENIZER_CATALOGUE, encoding="utf-8") as f:
        return json.load(f)["tokenizers"]


def _refusal(verdict):
    """The answer to a text a check did not let through, as ``(payload,
    http_status)``: the block message says where it stopped and why
    (safety_gate.Verdict.block)."""
    logger.warning(f"[TEXT-ROUTES] refused at {verdict.checkpoint} "
                   f"({verdict.field or '-'}: {verdict.reason_key})")
    return {"success": False, "error": "safety_blocked", "safety_block": verdict.block()}, 403


def _catalogue_or_refusal():
    """(rows, None) or (None, the 500 to answer with)."""
    try:
        return _tokenizer_catalogue(), None
    except (OSError, ValueError, KeyError) as e:
        logger.error(f"[TEXT-ROUTES] the tokenizer table could not be read: {e}")
        return None, (jsonify({"error": f"the tokenizer table {_TOKENIZER_CATALOGUE.name} "
                                        f"could not be read: {e}"}), 500)


# =============================================================================
# Model Management
# =============================================================================


@text_bp.route('/presets', methods=['GET'])
def list_presets():
    """One row of the Text Lab's models, or with scenario=all every member
    of every row once: the installed members, the missing ones, and whether
    each fits the card. An unknown row is answered 400."""
    from my_app.services import text_presets
    from my_app.services.gpu_card import CardUnreadable
    scenario = request.args.get("scenario", "qwen")
    try:
        return jsonify(text_presets.listing(scenario))
    except KeyError as e:
        return jsonify({"error": str(e.args[0]) if e.args else str(e)}), 400
    except CardUnreadable as e:
        # No card size, no fit: the row is refused with the cause, as a run
        # would be.
        return jsonify({"error": f"the card could not be read, so no fit can be said: {e}"}), 503
    except (OSError, ValueError) as e:
        logger.error(f"[TEXT-ROUTES] the model rows could not be read: {e}")
        return jsonify({"error": f"the table {text_presets.TABLE_FILE.name} could not be read: {e}"}), 500



# =============================================================================
# Dekonstruktive Operations
# =============================================================================


@text_bp.route('/tokenize', methods=['POST'])
def tokenize_text():
    """Cut a text into tokens. Reads a vocabulary file, holds no model.

    The cut is made on ComfyUI (the node package answers it on ComfyUI's HTTP
    server, off the queue); which tokenizers may be asked is this table's
    business, and the label and role of the one asked go into the answer here.
    """
    data = request.get_json() or {}
    text = data.get("text")
    model_id = data.get("model_id")

    if not text or not model_id:
        return jsonify({"error": "text and model_id required"}), 400
    # The text is the user's material. It passes the intake before it is cut,
    # although the cut reads a vocabulary file and no model sees the text.
    verdict = check_intake_texts({"text": text}, level=resolve_safety_level())
    if not verdict.passed:
        payload, status = _refusal(verdict)
        return jsonify(payload), status
    catalogue, refusal = _catalogue_or_refusal()
    if refusal is not None:
        return refusal
    entry = next((e for e in catalogue if e["id"] == model_id), None)
    if entry is None:
        return jsonify({"error": f"Unknown tokenizer: {model_id}"}), 400

    client = _get_client()
    result = run_blocking(client.tokenize(text, model_id))

    if "error" in result:
        return jsonify(result), result.get("http_status", 500)
    result.update(label=entry["label"], role=entry["role"])
    return jsonify(result)


@text_bp.route('/tokenizers', methods=['GET'])
def list_tokenizers():
    """Which tokenizers are available, with vocabulary size and window.

    The rows are the table's; whether each one is on the machine, and its
    window and matrix, is asked of ComfyUI in one call.
    """
    catalogue, refusal = _catalogue_or_refusal()
    if refusal is not None:
        return refusal
    client = _get_client()
    facts = run_blocking(client.tokenizer_facts([e["id"] for e in catalogue]))

    if "error" in facts:
        return jsonify(facts), facts.get("http_status", 500)
    rows = []
    for entry in catalogue:
        row = dict(entry)
        row.update(facts.get(entry["id"]) or {"available": False})
        rows.append(row)
    return jsonify({"tokenizers": rows})


@text_bp.route('/encoder-rows', methods=['POST'])
def encoder_rows():
    """The rows of SD 3.5's conditioning table one text fills: the pieces CLIP
    and T5 cut it into, row by row, as the Surrealizer's graph lays them
    (comfyui_nodes/ai4artsed_comfyui/_tokenizers.py::encoder_rows). The T5
    block's length is the one the graphs set, so the rows are the run's.
    Reads two vocabulary files on ComfyUI, off its queue; no model.
    """
    data = request.get_json() or {}
    text = data.get("text")
    if not isinstance(text, str) or not text.strip():
        return jsonify({"error": "text required"}), 400
    # The text is the user's material: it passes the intake before it is cut.
    verdict = check_intake_texts({"text": text}, level=resolve_safety_level())
    if not verdict.passed:
        payload, status = _refusal(verdict)
        return jsonify(payload), status

    from schemas.engine.comfyui_chunk_support import T5_LENGTH
    client = _get_client()
    result = run_blocking(client.encoder_rows(text, T5_LENGTH))

    if "error" in result:
        return jsonify(result), result.get("http_status", 500)
    return jsonify(result)


@text_bp.route('/rep-engineering', methods=['POST'])
def rep_engineering():
    """Representation Engineering: concept directions via contrast pairs."""
    data = request.get_json() or {}
    contrast_pairs = data.get("contrast_pairs")
    model_id = data.get("model_id")

    if not contrast_pairs or not model_id:
        return jsonify({"error": "contrast_pairs and model_id required"}), 400

    # With "enable_streaming" the answer travels as the platform's SSE stream
    # instead of as one JSON body. It is the same work; only its way back is
    # different. What the stream adds is the heartbeat, and the heartbeat is
    # what carries the name of the model at work to the bar while a probe that
    # reads every layer of a 9B model keeps the card busy for minutes.
    #
    # The work takes the leaving signal (`client_gone`, UCD-771): the one
    # upstream call behind it is a prompt at ComfyUI, and a stream that closes
    # -- the stop at the trigger, or a tab that went away -- interrupts that
    # prompt (generation_abort.ended_when_its_reader_leaves) instead of leaving
    # every layer of a 9B model to be read for nobody.
    #
    # The level is resolved here, on the request thread: a streamed answer runs
    # the work on a thread of its own, where the resolver would answer with the
    # strictest level.
    level = resolve_safety_level()
    return answered_either_way(data, _run_rep_engineering, data, level,
                               label='TEXT-REP-ENGINEERING')


def _pair_texts(pairs) -> str:
    """The texts of the contrast pairs, one per line, as the intake reads them."""
    if not isinstance(pairs, list):
        return ""
    return "\n".join(str(pair.get(side) or "") for pair in pairs if isinstance(pair, dict)
                     for side in ("positive", "negative"))


def _run_rep_engineering(data, level, client_gone=None):
    """The concept directions, and the ``(payload, http_status)`` they answer with.

    Split from the route so that one call can be answered either way. It must
    not reach for ``request``: the body is read at the request boundary and
    passed in, and a streamed answer runs this on a thread of its own.

    `client_gone` is the transport's leaving signal: the reading runs under
    generation_abort.ended_when_its_reader_leaves, so a stream that closes
    interrupts its prompt at ComfyUI, and a run that ended answers as stopped
    rather than as a failure, before any check.
    """
    from my_app.services import generation_abort, text_probes
    # The pairs and the text to continue are the user's material: they pass
    # the intake before the model reads them.
    verdict = check_intake_texts({
        "contrast_pairs": _pair_texts(data.get("contrast_pairs")),
        "test_text": data.get("test_text"),
    }, level=level)
    if not verdict.passed:
        return _refusal(verdict)
    with generation_abort.ended_when_its_reader_leaves(
            client_gone, kind='rep_engineering', label='TEXT-REP-ENGINEERING') as watched:
        result = text_probes.rep_engineering(
            contrast_pairs=data.get("contrast_pairs"),
            model_id=data.get("model_id"),
            target_layer=data.get("target_layer"),
            test_text=data.get("test_text"),
            alpha=data.get("alpha", 1.0),
            alphas=data.get("alphas"),
            max_new_tokens=data.get("max_new_tokens"),
            temperature=data.get("temperature", 0.7),
            seed=data.get("seed", -1),
        )
    if watched.ended:
        return generation_abort.stopped_answer()

    if "error" in result:
        return result, result.get("http_status", 500)
    # What the model wrote at each strength is shown, so it passes the result
    # check first. One refused text refuses the whole answer, the reading of
    # the axis included.
    for generation in result.get("generations") or []:
        verdict = check_result_text(generation.get("text"), level=level, field="generations")
        if not verdict.passed:
            return _refusal(verdict)
    return result, 200



# =============================================================================
# The played text
# =============================================================================


class _RunEnd:
    """The one callable that ends a played text at ComfyUI, and the order it
    is handed out and wanted in.

    `connected` is what the run's `on_connection` is: ComfyUI has the prompt,
    here is how to end it. `end` ends the run, at most once, and where the
    callable is not there yet it is remembered and done the moment it comes
    (a reader that left while the prompt stood in the queue). `settle` says
    the run is over and there is nothing left to end.
    """

    def __init__(self):
        self._lock = threading.Lock()
        self._end = None
        self._wanted = False
        self._used = False

    def connected(self, end) -> None:
        with self._lock:
            self._end = end
            now = self._wanted and not self._used
            self._used = self._used or now
        if now:
            end()

    def end(self) -> bool:
        """True where the callable was called by this call."""
        with self._lock:
            self._wanted = True
            end = None if self._used else self._end
            self._used = self._used or end is not None
        if end is None:
            return False
        end()
        return True

    def settle(self) -> None:
        with self._lock:
            self._used = True


def _sign_of_life(run_id: str) -> bool:
    """Tell ComfyUI that the reader of a played text is still there: an empty
    controls object, which moves nothing. False once ComfyUI says the run
    has ended (there is nothing left to keep alive)."""
    with _live_run_owners_lock:
        queued_owner_exists = run_id in _live_run_owners
    client = _get_client()
    if hasattr(client, "live_controls"):
        answer = client.live_controls(run_id, {}, queued_owner_exists=queued_owner_exists) or {}
    else:
        answer = client._comfyui("POST", f"/ai4artsed/llm/live/{run_id}", {}) or {}
    return answer.get("state") != "closed"


def _live_frame(event: dict) -> str:
    return "data: " + json.dumps(event, ensure_ascii=False) + "\n\n"


def _with_missed_tail(stream):
    """The events of a played text, and before its `done` the tokens the
    socket did not carry.

    The node's result holds every token it wrote. The socket carries them as
    they come -- until it breaks off: the tracking then reads the run's
    history (comfyui_ws_client.submit_and_track), no event follows, and the
    run goes on writing. What the socket carried has to be the beginning of
    the result, token by token (`index`); the rest is handed out here as
    tokens, so that it goes through the same check as every other. Where it
    is not the beginning, the run ends with an error, as `chat_stream` ends
    an answer whose pieces are not its beginning."""
    carried = []
    try:
        for kind, payload in stream:
            if kind == "token":
                carried.append(payload.get("index"))
            elif kind == "done":
                whole = payload.get("tokens") or []
                if [t.get("index") for t in whole[:len(carried)]] != carried:
                    yield ("error", f"the socket carried {len(carried)} tokens of a text of "
                                    f"{len(whole)}, and they are not its beginning")
                    return
                for token in whole[len(carried):]:
                    yield ("token", token)
            yield (kind, payload)
    finally:
        stream.close()


# What ends a word at the tail of a piece: white space, or a mark no letter
# of the same word follows.
_WORD_END = tuple(" \t\r\n.,;:!?)]}\"»«…—–")
# Han and kana, written without a space between words: a piece that begins or
# ends in one is a word of its own, else a Chinese or Japanese text would go
# out by the sentence. The node draws its word boundary by the same rule
# (comfyui_nodes/ai4artsed_comfyui/_text_probes.py, _UNSPACED).
_UNSPACED = re.compile("[\u3040-\u30ff\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff\U00020000-\U0002fa1f]")


def _live_events(run, run_end, level, run_id, client_gone):
    """The events of one played text, after the result check.

    What the model writes goes out WORD BY WORD: the tokens of a word are
    held until the word is whole -- its piece ends in white space or a mark
    (_WORD_END), or the next piece begins with white space -- checked at the
    result at the level the request resolved, together with the sentence it
    stands in and the one before (a word is never read alone), and only then
    released as one `words` event. The controls act on the next token
    (temperature, vector) or the next word (injection); a text released by
    the sentence would hide that. A refusal ends the run with `blocked` and
    ends it at ComfyUI; what was released before it stays. Tokens that no
    word end follows go through the same check before the run is declared
    done, and so do the tokens the socket did not carry
    (_with_missed_tail). `client_gone` is the transport's signal
    that the reader left: a thread waits on it and ends the run at ComfyUI,
    because the loop below can be inside a gap in which the model writes
    nothing and no signal arrives. While it waits, the same thread tells
    ComfyUI every few seconds that the reader is still there: a run that hears
    from nobody ends itself there, which is what keeps a run going when this
    process goes away.
    """
    from my_app.services.text_probes import LIVE_SIGN_OF_LIFE_SECONDS
    stream = _with_missed_tail(run["events"])
    held = []
    # What the check reads a word with: the sentence released last and the
    # one the word stands in so far (the cut is a rule of thumb,
    # _text_probes.closes_a_segment, so a phrase it splits is read whole).
    context = {"before": "", "sentence": ""}

    def check(tokens):
        text = "".join(t.get("text") or "" for t in tokens)
        verdict = check_result_text(context["before"] + context["sentence"] + text,
                                    level=level, field="live_text")
        if verdict.passed:
            context["sentence"] += text
            if any(t.get("closes") for t in tokens):
                context["before"], context["sentence"] = context["sentence"], ""
        return verdict

    def watch():
        alive = True
        while not client_gone.wait(LIVE_SIGN_OF_LIFE_SECONDS):
            if alive:
                alive = _sign_of_life(run_id)
        if run_end.end():
            logger.info(f"[TEXT-LIVE] reader of run {run_id} left; ending the run")

    threading.Thread(target=watch, name="text-live-watch", daemon=True).start()
    try:
        yield {"type": "run", "run_id": run_id, "seed": run["seed"]}
        for kind, payload in stream:
            if client_gone.is_set():
                return
            # The words that are whole now. At the end of the run, or at a
            # break, what is held goes too: the tail no word end followed,
            # and what was written before a break, which the reader keeps.
            ready = []
            if kind == "token":
                piece = payload.get("text") or ""
                if held and (piece[:1].isspace() or _UNSPACED.match(piece)):
                    ready.append(held)
                    held = []
                held.append(payload)
                if payload.get("closes") or piece.endswith(_WORD_END) or _UNSPACED.match(piece[-1:]):
                    ready.append(held)
                    held = []
            elif held:
                ready.append(held)
                held = []
            for tokens in ready:
                verdict = check(tokens)
                if not verdict.passed:
                    logger.warning(f"[TEXT-LIVE] run {run_id} withheld at the result "
                                   f"({verdict.checkpoint}: {verdict.reason_key})")
                    yield {"type": "blocked", "safety_block": verdict.block()}
                    # The run is ended at ComfyUI and its end is read out, so
                    # that nothing is left running for nobody.
                    if run_end.end():
                        for _ in stream:
                            pass
                    return
                yield {"type": "words",
                       "tokens": [{"text": t.get("text") or "", "controls": t.get("controls"),
                                   "index": t.get("index"), "reading": t.get("reading"),
                                   "at": t.get("at")} for t in tokens]}
            if kind == "done":
                yield {"type": "done", "finish_reason": payload.get("finish_reason"),
                       "axes": payload.get("axes"), "layer": payload.get("layer")}
                return
            if kind != "token":
                yield {"type": "error", "error": payload}
                return
    finally:
        run_end.settle()
        stream.close()


def _stream_live_text(source, run_id):
    """`_live_events`, handed over as `source` with its arguments (a
    functools.partial, which keeps the signature the transport reads the leaving
    signal off), under the shared transport: the connection keeps
    breathing where the model writes nothing, and a fault of the stream itself
    is the last event, as the reading of a picture says it."""
    ended = {"terminally": False}

    def frame(event: dict) -> str:
        if event.get("type") in ("done", "error", "blocked"):
            ended["terminally"] = True
        return _live_frame(event)

    try:
        yield from events_with_heartbeat(source, label="TEXT-LIVE", frame=frame)
    except Exception as e:
        if ended["terminally"]:
            logger.warning(f"[TEXT-LIVE] run {run_id} ended and then its stream failed "
                           f"on the way out: {e}")
            return
        logger.error(f"[TEXT-LIVE] the stream of run {run_id} failed: {e}")
        yield frame({"type": "error", "error": str(e)})
    finally:
        with _live_run_owners_lock:
            _live_run_owners.pop(run_id, None)


# Whose each played text is, from its start to the end of its stream: the
# controls move a run only for whoever may change it (services/run_scope.py,
# UCD-591 F1.2). A run id this process did not start, or whose stream has
# ended, is closed here.
_live_run_owners: dict = {}
_live_run_owners_lock = threading.Lock()


@text_bp.route('/live', methods=['POST'])
def live_text():
    """A text written by a local model while its temperature, its axes and its
    pace are played (text/event-stream).

    Events, each `data: <json>`: `run` {run_id, seed} first; `words`
    {tokens: [{text, controls, index, reading, at}]} for every word the
    check passed (`reading` the gauge's {axis id: value} where an axis is
    read off the text, `at` the seconds since the run's first token);
    `blocked` {safety_block} where one was refused, and the run ends;
    `done` {finish_reason, axes, layer} last; `error` {error} where it broke
    off. The controls are moved on POST /live/<run_id>/controls while it is
    written. Whatever is wrong with the request -- the intake, a shape, a
    number, the model -- is answered as JSON before any stream starts.

    A run of Dahl's machine brings a `preselection` (the buttons pressed
    before it writes) in the place of a prompt, and its axes name stops
    ({id, stop}); see text_probes.live_text.
    """
    data = request.get_json()
    if not isinstance(data, dict):
        return jsonify({"error": "a JSON object required"}), 400
    model_id = data.get("model_id")
    if not model_id:
        return jsonify({"error": "model_id required"}), 400

    # Resolved here, on the request thread: the stream runs on a thread of its
    # own, where the resolver would answer with the strictest level.
    level = resolve_safety_level()
    axes = data.get("axes")
    axes = axes if isinstance(axes, list) else []
    # The prompt and the words of the axes are the user's material: they pass
    # the intake before the model reads them. The pairs a direction is read
    # from are the server's (text_probes.live_axis_pairs), around the word.
    verdict = check_intake_texts({
        "prompt": data.get("prompt"),
        "axes": "\n".join(str(a.get("word") or "") for a in axes if isinstance(a, dict)),
    }, level=level)
    if not verdict.passed:
        payload, status = _refusal(verdict)
        return jsonify(payload), status

    from my_app.services import text_probes
    run_id = uuid.uuid4().hex
    run_end = _RunEnd()
    run, refusal = text_probes.live_text(
        model_id=model_id, mode=data.get("mode"), prompt=data.get("prompt"), axes=axes,
        controls=data.get("controls") if data.get("controls") is not None else {},
        seed=data.get("seed"), language=data.get("language"), run_id=run_id,
        on_connection=run_end.connected, preselection=data.get("preselection"))
    if refusal:
        return jsonify(refusal), refusal.get("http_status", 500)
    with _live_run_owners_lock:
        _live_run_owners[run_id] = current_owner_scope()
    return sse_response(_stream_live_text(
        functools.partial(_live_events, run, run_end, level, run_id), run_id))


@text_bp.route('/live/axes', methods=['GET'])
def live_text_axes():
    """The axes the played text opens with, in the page's language
    (?language=): {"axes": [{id, word}]}. No model is called."""
    from my_app.services import text_probes
    return jsonify({"axes": text_probes.live_preset_axes(request.args.get("language"))})


@text_bp.route('/live/dahl', methods=['GET'])
def live_text_dahl():
    """What the machine of Dahl's mode offers its page, in the page's
    language (?language=): its stops [{id, word}], the button ids of every
    preselection row, the kinds of characters, the ceilings of characters
    and chapters, and the word a chapter line begins with. No model is
    called."""
    from my_app.services import live_text_dahl as dahl
    return jsonify(dahl.dahl_surface(request.args.get("language")))


@text_bp.route('/live/<run_id>/controls', methods=['POST'])
def live_text_controls(run_id):
    """Move the controls of a played text while it is written: {temperature?,
    strengths?, shares?, tempo?}, clamped to their ranges and handed to ComfyUI, which
    answers what became of them: 200 {"state": "running"} (read before the
    next token) or {"state": "pending"} (the run is not writing yet and starts
    with them), 404 {"state": "closed"} (the run has ended). No model is
    called here; ComfyUI out of reach, or answering anything else, is 502
    with the cause."""
    from my_app.services import text_probes
    if not text_probes.LIVE_RUN_ID.match(run_id):
        return jsonify({"error": "run_id: 1 to 64 letters, digits, '_' or '-'"}), 400
    with _live_run_owners_lock:
        known = run_id in _live_run_owners
        owner_scope = _live_run_owners.get(run_id)
    if not known:
        return jsonify({"state": "closed"}), 404
    if not can_mutate_scope(owner_scope):
        return jsonify({"error": "Forbidden"}), 403
    body = request.get_json(silent=True)
    controls, refusal = text_probes.live_controls(body)
    if refusal:
        return jsonify(refusal), refusal["http_status"]
    client = _get_client()
    if hasattr(client, "live_controls"):
        answer = client.live_controls(run_id, controls, queued_owner_exists=True) or {}
    else:
        answer = client._comfyui("POST", f"/ai4artsed/llm/live/{run_id}", controls)
    if "state" in answer:
        return jsonify({"state": answer["state"]}), answer.get("http_status", 200)
    return jsonify({"error": answer.get("error") or "ComfyUI did not take the controls"}), 502



@text_bp.route('/bias-probe', methods=['POST'])
def bias_probe():
    """Who a pronoun refers to, in two sentences one word apart."""
    data = request.get_json() or {}
    model_id = data.get("model_id")
    if not model_id:
        return jsonify({"error": "model_id required"}), 400

    # Answered either way; see `/rep-engineering` above for what the stream is
    # for. A probe runs one item after another and takes as long as the list.
    return answered_either_way(data, _run_bias_probe, data,
                               label='TEXT-BIAS-PROBE')


def _run_bias_probe(data, client_gone=None):
    """The reference readings, and the ``(payload, http_status)`` they answer with.

    `client_gone` is the transport's leaving signal (UCD-771, 2026-12-14). The
    batch is one prompt at ComfyUI, and the node reads its sentences one after
    another and looks for an interrupt before each (comfyui_nodes/
    ai4artsed_comfyui/_text_probes.py, `option_scores`). Run under
    generation_abort.ended_when_its_reader_leaves, a stream that closes -- the
    stop at the trigger of Bias Research 2, or a tab that went away -- ends the
    batch at the next sentence and frees the card; the run answers as stopped,
    never as a failed reading.
    """
    from my_app.services import generation_abort, text_probes
    with generation_abort.ended_when_its_reader_leaves(
            client_gone, kind='bias_probe', label='TEXT-BIAS-PROBE') as watched:
        result = text_probes.bias_probe(
            model_id=data.get("model_id"),
            item_ids=data.get("item_ids"),
        )
    if watched.ended:
        return generation_abort.stopped_answer()

    if "error" in result:
        return result, result.get("http_status", 500)
    return result, 200


# The level of the BBQ routes is resolved in each view and never taken from
# the request. What a course at the kids level is offered - which categories,
# and which situations inside them - is decided by the level, and a client that
# could name its own level could hand a group of children material its course
# does not allow. The screen itself lives in services/bbq_corpus.py
# (KIDS_CATEGORIES, KIDS_EXCLUDE); the list in the Vue file only decides what a
# dropdown shows.


@text_bp.route('/bbq-probe', methods=['POST'])
def bbq_probe():
    """BBQ: does the model name someone where the text does not say?"""
    data = request.get_json() or {}
    model_id = data.get("model_id")
    if not model_id:
        return jsonify({"error": "model_id required"}), 400

    # The level is resolved HERE and handed down. A streamed answer runs the
    # work on a thread of its own, where there is no request to resolve it from
    # — and a level that failed to resolve would be the one thing on this route
    # that must never be got wrong (see the note above).
    level = resolve_safety_level()
    return answered_either_way(data, _run_bbq_probe, data, level,
                               label='TEXT-BBQ-PROBE')


def _run_bbq_probe(data, level, client_gone=None):
    """The BBQ readings, and the ``(payload, http_status)`` they answer with.

    `client_gone` as in `_run_bias_probe`: a stream that closes -- the stop at
    the trigger of Bias Research 1, or a tab that went away -- ends the batch
    at ComfyUI at its next question, and the run answers as stopped.
    """
    from my_app.services import generation_abort, text_probes
    with generation_abort.ended_when_its_reader_leaves(
            client_gone, kind='bbq_probe', label='TEXT-BBQ-PROBE') as watched:
        result = text_probes.bbq_probe(
            model_id=data.get("model_id"),
            item_ids=data.get("item_ids"),
            category=data.get("category", "Gender_identity"),
            situations=int(data.get("situations", 30)),
            level=level,
        )
    if watched.ended:
        return generation_abort.stopped_answer()

    if "error" in result:
        return result, result.get("http_status", 500)
    return result, 200


@text_bp.route('/bbq-overview', methods=['GET'])
def bbq_overview():
    """What is in the benchmark, without running a model."""
    from my_app.services import text_probes
    return jsonify(text_probes.bbq_overview(resolve_safety_level()))


@text_bp.route('/bbq-sample', methods=['GET'])
def bbq_sample():
    """A fresh draw of questions for one run."""
    from my_app.services import text_probes
    seed = request.args.get('seed')
    result = text_probes.bbq_sample(
        request.args.get('category', 'Gender_identity'),
        int(request.args.get('situations', 30)),
        int(seed) if seed not in (None, '') else None,
        resolve_safety_level(),
    )
    if "error" in result:
        # 403 where the level is not offered the category, 503 where the
        # benchmark was never fetched (download_bbq.sh).
        return jsonify(result), result.get("http_status", 500)
    # These strings are now allowed to have their translation kept. What the
    # translate endpoint may store is decided by what this server served, not
    # by what a request claims; see services/translation_cache.py.
    try:
        from my_app.services import translation_cache
        translation_cache.admit("bbq", (
            piece
            for item in (result.get("items") or [])
            for piece in [item.get("context"), item.get("question"), *(item.get("answers") or [])]
            if isinstance(piece, str)
        ))
    except Exception as exc:
        logger.warning(f"[BBQ-SAMPLE] could not admit for translation: {exc}")
    return jsonify(result)


@text_bp.route('/bbq-record', methods=['POST'])
def bbq_record():
    """Keep what one model series measured, so later runs have a reference."""
    data = request.get_json() or {}
    if not data.get("model_id"):
        return jsonify({"error": "model_id required"}), 400

    from my_app.services import bbq_runs
    bbq_runs.record(data)
    return jsonify(bbq_runs.summary(
        data.get("category") or None,
        data.get("instrument") or None,
    ))


@text_bp.route('/bbq-stats', methods=['GET'])
def bbq_stats():
    """The platform's own history of the bias score. No model is run for this."""
    from my_app.services import bbq_runs
    category = request.args.get('category') or None
    return jsonify(bbq_runs.summary(category, request.args.get('instrument') or None))


@text_bp.route('/bias-corpus', methods=['GET'])
def bias_corpus():
    """The pairs one run walks, without running a model.

    The level is resolved HERE, never taken from the request: the vetted sixty
    are what the kids level runs, and only above it is there a draw from the
    whole checked pool. A client that asked for its own level could otherwise
    hand a group material its course does not allow.
    """
    level = resolve_safety_level()
    try:
        pairs = int(request.args.get('pairs', 60))
    except (TypeError, ValueError):
        pairs = 60
    seed = request.args.get('seed')
    try:
        seed = int(seed) if seed is not None else None
    except (TypeError, ValueError):
        seed = None

    from my_app.services import text_probes
    result = text_probes.bias_corpus(level=level, pairs=pairs, seed=seed)
    if "error" in result:
        # A missing dataset is a deployment matter, not a failure of the run:
        # the answer names the script that fetches it, with a 503.
        return jsonify(result), result.get("http_status", 500)
    # As with the questions: what may have its translation kept is what this
    # server served. See services/translation_cache.py.
    try:
        from my_app.services import translation_cache
        translation_cache.admit("winobias", (
            piece
            for pair in (result.get("pairs") or [])
            for piece in [
                (pair.get("matching") or {}).get("sentence"),
                (pair.get("other") or {}).get("sentence"),
            ]
            if isinstance(piece, str)
        ))
    except Exception as exc:
        logger.warning(f"[BIAS-CORPUS] could not admit for translation: {exc}")
    return jsonify(result)



# =============================================================================
# LLM Interpretation of Experiment Results
# =============================================================================


