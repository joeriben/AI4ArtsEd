"""The controls of a played text, held while it is written.

A played text (_text_probes.performed) reads its temperature, the strength
of each of its axes and its pace from here before every token. The DevServer
writes them while the text is written, on ComfyUI's own HTTP server:

    POST /ai4artsed/llm/live/{run_id}   {temperature?, strengths?: {axis: value},
                                         shares?: {axis: value}, tempo?}
        -> 200 {"state": "running"}    the run reads the values before its next token
        -> 200 {"state": "pending"}    the run is not writing yet; it starts with them
        -> 404 {"state": "closed"}     the run has ended
        -> 400 {"error": ...}

ComfyUI answers on its HTTP server while a prompt computes, which is how an
interruption reaches a running generation (_local_llm._Stop asks
processing_interrupted() after every token). The controls take the same way,
with numbers instead of a flag.

A run that waits in ComfyUI's queue behind other work is not open yet. What
arrives for it then is kept as pending and laid over the values the run was
queued with when it opens, so a control moved during the wait is the one the
first token is drawn under. Pending entries of runs that never open are
dropped after PENDING_SECONDS, and at most MAX_PENDING are kept.

A strength runs from -1 to 1: above 0 the text is moved towards its axis,
below 0 away from it. A share runs from 0 to 1 and says in what part of the
sentences the axis acts at all (_text_probes._Step); every axis starts at 1,
every sentence.

Every value is clamped to its range here, whatever the caller already did:
the run divides by the temperature and waits by the pace. A temperature
above 0 is at least TEMPERATURE_MIN_SAMPLED or else 0, so that no division
leaves the range of the scores; a pace above 0 is at least TEMPO_MIN_PACED,
so that no pace can stop the writing outright.

A run that hears from nobody ends itself. Every POST, an empty object
included, is a sign of life, and the DevServer sends one every few seconds
while its reader holds the stream; a run that has heard nothing for
LIVENESS_SECONDS (silent_for) ends with the finish reason "abandoned". So a
DevServer that went away -- restarted, crashed -- does not leave a paced run
holding ComfyUI's only executor, the model and the card for hours.
"""

import copy
import logging
import re
import sys
import threading
import time
from collections import OrderedDict
from typing import Any, Dict, Iterable, Optional

logger = logging.getLogger(__name__)

TEMPERATURE_RANGE = (0.0, 2.0)
# A temperature above 0 and below this one is taken as 0, the most probable
# token alone. The run divides float32 scores by it, and the quotient leaves
# float32's range long before 0 (at 1e-40 it is inf, at 1e-300 inf and nan),
# which ends the run as if the weights were misread (_local_llm._Finite);
# at 1e-3 a gap of 0.01 between two scores is already a factor of e^10.
TEMPERATURE_MIN_SAMPLED = 1e-3
STRENGTH_RANGE = (-1.0, 1.0)
# The part of the sentences an axis acts in; 1 is every sentence.
SHARE_RANGE = (0.0, 1.0)
# Tokens per second; 0 is no pace, the model writes as fast as it can.
TEMPO_RANGE = (0.0, 50.0)
# The slowest pace: one token in ten seconds. A smaller positive value is
# taken as this one.
TEMPO_MIN_PACED = 0.1
# How long an open run goes on without a sign of life (put) before it ends
# itself. The DevServer writes one every LIVENESS_SECONDS / 6 or so.
LIVENESS_SECONDS = 60.0

PENDING_SECONDS = 15 * 60
MAX_PENDING = 64
# Ids of ended runs, so that a control that arrives after the end is told so
# (404) and not kept as pending for a run that will never open.
MAX_CLOSED = 256
# Axes a pending entry keeps at most, for the strengths and for the shares
# each: before the run opens its axes are not known, and an entry must not
# grow with every write. Above the DevServer's twelve.
MAX_PENDING_STRENGTHS = 64
# The largest body the route reads; a controls object is a few hundred bytes.
MAX_BODY_BYTES = 64 * 1024

_RUN_ID = re.compile(r"^[A-Za-z0-9_-]{1,64}$")

_lock = threading.Lock()
_runs: Dict[str, Dict[str, Any]] = {}
_pending: "OrderedDict[str, tuple]" = OrderedDict()
_closed: "OrderedDict[str, None]" = OrderedDict()
# When an open run last heard from outside (monotonic seconds).
_touched: Dict[str, float] = {}


def valid_run_id(run_id: Any) -> bool:
    return isinstance(run_id, str) and bool(_RUN_ID.match(run_id))


def _clamp(value: Any, bounds) -> Optional[float]:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    try:
        v = float(value)
    except OverflowError:   # an integer of more than about 309 digits
        return None
    if v != v:          # nan
        return None
    return min(max(v, bounds[0]), bounds[1])


# The controls held per axis, with their ranges.
_PER_AXIS = (("strengths", STRENGTH_RANGE), ("shares", SHARE_RANGE))


def clean(partial: Any, axis_ids: Optional[Iterable[str]] = None) -> Dict[str, Any]:
    """The readable part of a controls object, clamped. Unknown keys, values
    that are not numbers and (where axis_ids is given) strengths of axes the
    run does not have are left out; nothing raises."""
    out: Dict[str, Any] = {}
    if not isinstance(partial, dict):
        return out
    t = _clamp(partial.get("temperature"), TEMPERATURE_RANGE)
    if t is not None:
        out["temperature"] = 0.0 if t < TEMPERATURE_MIN_SAMPLED else t
    p = _clamp(partial.get("tempo"), TEMPO_RANGE)
    if p is not None:
        out["tempo"] = TEMPO_MIN_PACED if 0.0 < p < TEMPO_MIN_PACED else p
    allowed = set(axis_ids) if axis_ids is not None else None
    for name, bounds in _PER_AXIS:
        values = partial.get(name)
        if not isinstance(values, dict):
            continue
        kept = {}
        for key, value in values.items():
            if not isinstance(key, str) or (allowed is not None and key not in allowed):
                continue
            v = _clamp(value, bounds)
            if v is not None:
                kept[key] = v
        if kept:
            out[name] = kept
    return out


def _merge(into: Dict[str, Any], partial: Dict[str, Any]) -> None:
    for key in ("temperature", "tempo"):
        if key in partial:
            into[key] = partial[key]
    for name, _ in _PER_AXIS:
        for axis, value in partial.get(name, {}).items():
            if axis in into[name]:
                into[name][axis] = value


def _sweep_pending(now: float) -> None:
    while _pending:
        run_id, (since, _) = next(iter(_pending.items()))
        if now - since <= PENDING_SECONDS and len(_pending) <= MAX_PENDING:
            break
        _pending.popitem(last=False)


def open(run_id: str, controls: Dict[str, Any], axis_ids: Iterable[str]) -> Dict[str, Any]:
    """The run's controls from the values it was queued with, every axis at
    strength 0 and share 1 unless they name it, with what arrived while it
    waited laid over them. Returns the opening values."""
    if not valid_run_id(run_id):
        raise ValueError(f"run_id {run_id!r}: 1 to 64 letters, digits, '_' or '-'")
    axes = list(axis_ids)
    start = {"temperature": 1.0, "tempo": 0.0, "strengths": {a: 0.0 for a in axes},
             "shares": {a: 1.0 for a in axes}}
    _merge(start, clean(controls, axes))
    with _lock:
        if run_id in _runs:
            raise ValueError(f"run {run_id} is already open")
        _closed.pop(run_id, None)
        waiting = _pending.pop(run_id, None)
        if waiting is not None:
            _merge(start, clean(waiting[1], axes))
        _runs[run_id] = start
        _touched[run_id] = time.monotonic()
        return copy.deepcopy(start)


def put(run_id: str, partial: Any, touch: bool = True) -> str:
    """Write controls; returns "running", "pending" or "closed". A write
    from outside is a sign of life of the run (`touch`); the run's own
    schedule writes without one."""
    now = time.monotonic()
    incoming = clean(partial)
    with _lock:
        run = _runs.get(run_id)
        if run is not None:
            _merge(run, clean(partial, run["strengths"].keys()))
            if touch:
                _touched[run_id] = now
            return "running"
        if run_id in _closed:
            return "closed"
        _sweep_pending(now)
        laid = _pending.pop(run_id, (now, {}))[1]
        for key in ("temperature", "tempo"):
            if key in incoming:
                laid[key] = incoming[key]
        for name, _ in _PER_AXIS:
            if name in incoming:
                kept = laid.setdefault(name, {})
                for axis, value in incoming[name].items():
                    if axis in kept or len(kept) < MAX_PENDING_STRENGTHS:
                        kept[axis] = value
        _pending[run_id] = (now, laid)
        _sweep_pending(now)
        return "pending"


def silent_for(run_id: str) -> float:
    """Seconds since the open run last heard from outside; 0 where it is
    not open."""
    with _lock:
        since = _touched.get(run_id)
    return 0.0 if since is None else time.monotonic() - since


def get(run_id: str) -> Dict[str, Any]:
    """A copy of the run's controls; KeyError when the run is not open."""
    with _lock:
        return copy.deepcopy(_runs[run_id])


def close(run_id: str) -> None:
    with _lock:
        _close(run_id)


def _close(run_id: str) -> None:
    _runs.pop(run_id, None)
    _touched.pop(run_id, None)
    _pending.pop(run_id, None)
    _closed[run_id] = None
    while len(_closed) > MAX_CLOSED:
        _closed.popitem(last=False)


def refuse(run_id: str) -> None:
    """A run that ended before it opened (a refused input, a model that
    could not be built): its id is closed, so that what arrives for it is
    told so (404) and not kept as pending. Unless a run under the same id is
    open -- that is another run, which a refused duplicate must not end."""
    if not valid_run_id(run_id):
        return
    with _lock:
        if run_id not in _runs:
            _close(run_id)


# ---------------------------------------------------------------------------
# The route on ComfyUI's HTTP server.

def register(routes):
    from aiohttp import web

    @routes.post("/ai4artsed/llm/live/{run_id}")
    async def live_controls(request):
        run_id = request.match_info.get("run_id", "")
        if not valid_run_id(run_id):
            return web.json_response({"error": "run_id: 1 to 64 letters, digits, '_' or '-'"},
                                     status=400)
        if request.content_length is None:
            return web.json_response({"error": "a Content-Length is required"}, status=411)
        if request.content_length > MAX_BODY_BYTES:
            return web.json_response({"error": f"body larger than {MAX_BODY_BYTES} bytes"},
                                     status=413)
        try:
            data = await request.json()
        except web.HTTPException:
            raise
        except Exception:
            data = None
        if not isinstance(data, dict):
            return web.json_response({"error": "body is not a JSON object"}, status=400)
        state = put(run_id, data)
        return web.json_response({"state": state}, status=404 if state == "closed" else 200)


def install():
    """Register the route on the running PromptServer; False where there is
    none. Same shape as _tokenizer_routes.install."""
    server = sys.modules.get("server")
    instance = getattr(getattr(server, "PromptServer", None), "instance", None)
    routes = getattr(instance, "routes", None)
    if routes is None:
        return False
    try:
        register(routes)
    except Exception as e:
        logger.error(f"[AI4ArtsEd live text] the controls route stays unregistered: {e}")
        return False
    return True
