"""What each step of a chat turn did, for the card on the footer's status chip.

A step is one round of the tool loop in `routes/chat_routes.py::_chat_events`:
the model call that opens it and the tools that call asked for. A step can
hold more than one model call: a draft the evidence duty returns, and the last
call after the tool budget is spent, keep the number of the step they belong
to, as the footer (`components/LlmConnectionStatus.vue`) shows it.

The footer's status chip names the running step's number; the card that
opens on it (`components/TurnStepList.vue` in `LlmConnectionStatus.vue`) lists
every step: what it searched, opened or started, and how long it took.

The trail travels inside the `run_phase` frame (`streaming_response.note_steps`),
which goes out on every heartbeat, so a page that missed a frame has the whole
trail back within one beat.

At kids and youth no query, address or title leaves the server: a call
carries its kind alone, and the surface counts. That is the approved sketch,
and it follows the decision of 2026-11-14 that withholds the model's
reasoning at these levels (`_chat_events`).
"""
from __future__ import annotations

import copy
import logging
import time
import unicodedata
from typing import Any, Callable, Dict, List, Optional
from urllib.parse import unquote, urlsplit

logger = logging.getLogger(__name__)

# Tool name -> (kind, act). `kind` is the label key
# (`llmStatus.steps.kinds.<kind>` in en.ts). `act` is the count word where a
# call carries no object (`llmStatus.steps.count.<act>`), and it says how the
# object reads: a query or a question stands in quotation marks ('search',
# 'ask'), a name or an address does not ('read', 'view', 'start', 'write',
# 'request'). A generation is 'request': the tool queues it, and the page
# starts it once the answer is through.
# Every tool the registry holds has an entry; tests/test_turn_steps.py counts
# them against the registry and against en.ts.
STEP_KINDS: Dict[str, tuple] = {
    "lookup_knowledge": ("library", "search"),
    "read_knowledge": ("document", "read"),
    "lookup_research": ("research", "search"),
    "read_research": ("document", "read"),
    "search_websites": ("webSearch", "search"),
    "read_webpage": ("page", "read"),
    "lookup_scenarios": ("scenarioSearch", "search"),
    "read_scenario": ("scenario", "read"),
    "lookup_reference": ("handbook", "read"),
    "lookup_place": ("place", "read"),
    "lookup_model": ("modelProfile", "search"),
    "lookup_interception": ("perspective", "read"),
    "lookup_shared_favorites": ("favorites", "search"),
    "view_favorite": ("favorite", "view"),
    "view_run": ("run", "view"),
    "view_upload": ("upload", "view"),
    "look_at_image": ("imageAnalysis", "ask"),
    "recall": ("notes", "search"),
    "remember": ("note", "write"),
    "generate_media": ("generation", "request"),
    "compose_media": ("composition", "start"),
    "run_canvas_graph": ("apparatus", "start"),
    "canvas_graph_library": ("apparatusLibrary", "search"),
}

# How much of one object travels. The surface shortens further; this bounds
# what a beat carries, since the trail goes out every two seconds.
OBJECT_CHARS = 160

# How many calls of one step carry their object. A model can ask for any
# number of tools in one round; past this the calls are counted, so a beat
# stays small however many there were. The log line keeps every object.
OBJECTS_PER_STEP = 12

# The argument that names what a call looked for, per tool, in order of
# preference. A tool missing here carries no object and is counted. The
# handbook's section ids are shelf marks (tool_registry, lookup_reference), not
# names a reader knows, so lookup_reference is counted.
_QUERY_ARGS: Dict[str, tuple] = {
    "lookup_knowledge": ("query",),
    "lookup_research": ("query",),
    "search_websites": ("query",),
    "lookup_scenarios": ("query", "competence", "subject", "instrument",
                         "form", "duration"),
    "lookup_place": ("place",),
    "lookup_model": ("query",),
    "lookup_shared_favorites": ("query",),
    "look_at_image": ("question",),
    "recall": ("query",),
    "run_canvas_graph": ("title",),
    "canvas_graph_library": ("query", "title"),
}

# The two fixed prefixes the search paths answer an empty search with; the
# evidence ledger in `_chat_events` reads the same two.
_NO_HITS_PREFIXES = ("No knowledge-library hits", "No hits on ")


def _clip(text: str) -> str:
    # Format characters (bidi overrides, zero-width marks) would reorder or
    # hide what the row shows; they carry nothing a reader needs.
    text = "".join(ch for ch in str(text) if unicodedata.category(ch) != "Cf")
    text = " ".join(text.split())
    return text if len(text) <= OBJECT_CHARS else text[:OBJECT_CHARS - 1] + "…"


def _address(url: str) -> str:
    """Host and path, the way the sketch shows a page: no scheme, no `www.`.

    Query, fragment and any login part stay behind: they can carry a token or
    an address, and the page is named by where it is.
    """
    s = str(url).strip()
    if "://" not in s:
        s = "http://" + s
    try:
        parts = urlsplit(s)
        host = (parts.hostname or "").lower()
        port = parts.port
    except ValueError:
        return ""
    if host.startswith("www."):
        host = host[4:]
    if port:
        host = f"{host}:{port}"
    return (host + unquote(parts.path)).rstrip("/")


def _doc_title(doc_id: str) -> str:
    from my_app.services import knowledge_library as kl
    card = kl.doc_card(doc_id) or {}
    return str(card.get("title") or doc_id)


def _scenario_title(raw: Any) -> str:
    from my_app.services import platform_items as pi
    found = pi.scenario_by_id(raw)
    if not found:
        return str(raw or "")
    _rec, scen = found
    return str(scen.get("title") or raw or "")


# What the apparatus library does with a call depends on its `action`.
_LIBRARY_ACTS = {"list": "search", "get": "read", "save": "write",
                 "revise": "write", "feedback": "write"}


def call_kind(tool_name: str, args: Dict[str, Any]) -> tuple:
    """Kind and act of one call."""
    # A tool without an entry would stand under its own name; the test that
    # counts STEP_KINDS against the registry keeps that from shipping.
    kind, act = STEP_KINDS.get(tool_name, (tool_name, "read"))
    if tool_name == "canvas_graph_library":
        act = _LIBRARY_ACTS.get(str(args.get("action") or ""), act)
    return kind, act


def _args_object(tool_name: str, args: Dict[str, Any]) -> str:
    """The object a call names in its own arguments, without a lookup."""
    if tool_name == "read_webpage":
        url = str(args.get("url") or "").strip()
        return _clip(_address(url)) if url else ""
    for name in _QUERY_ARGS.get(tool_name, ()):
        value = args.get(name)
        if isinstance(value, str) and value.strip():
            return _clip(value)
    return ""


def call_object(tool_name: str, args: Dict[str, Any],
                entity: Optional[Dict[str, Any]] = None,
                failed: bool = False) -> str:
    """What one call looked for or opened, as the surface names it; '' for none.

    `entity` is the board card `resona_entities.from_tool_call` already built
    for this call, where there is one: its name is the title a reader knows,
    and asking for it a second time would repeat a lookup (and, for the
    apparatus library, take the kept strategy a second time).

    A read that `failed` is named by the id it was given, without a lookup:
    the tool refused it (read_research opens the research section only), and
    a title from the library would say what the tool did not.
    """
    args = args or {}
    if tool_name in ("read_knowledge", "read_research"):
        if entity and entity.get("name"):
            return _clip(entity["name"])
        doc_id = str(args.get("doc_id") or "").strip()
        if not doc_id:
            return ""
        return _clip(doc_id if failed else _doc_title(doc_id))
    if tool_name == "read_scenario":
        if entity and entity.get("name"):
            return _clip(entity["name"])
        raw = args.get("id")
        return _clip((raw or "") if failed else _scenario_title(raw))
    return _args_object(tool_name, args)


def call_outcome(tool_name: str, result: Any) -> str:
    """'failed' for a tool that answered with an error, 'miss' for a search
    that ran and came back empty, '' otherwise."""
    text = str(result).lstrip()
    if text.startswith("Error"):
        return "failed"
    if tool_name in ("lookup_knowledge", "search_websites", "lookup_research"):
        if text.startswith(_NO_HITS_PREFIXES):
            return "miss"
    if tool_name == "lookup_scenarios":
        from my_app.services.tool_registry import SCENARIO_NULL_PREFIX
        if text.startswith(SCENARIO_NULL_PREFIX):
            return "miss"
    return ""


class TurnSteps:
    """The trail of one turn, published on every change.

    One entry per step: `n` (the footer's number), `calls` (kind, act, and at
    the detailed levels object and outcome), `returned` (drafts the evidence
    duty sent back), `refused` (tool calls not made because the budget was
    spent), `now` (what the running step is doing: 'model', 'tools', 'answer',
    or None once it is finished), `part` (which model call within the step)
    and `seconds` (its duration, once finished).
    """

    def __init__(self, *, detailed: bool,
                 publish: Callable[[Optional[list]], None],
                 clock: Callable[[], float] = time.monotonic):
        self._detailed = detailed
        self._publish = publish
        self._clock = clock
        self._steps: List[Dict[str, Any]] = []
        self._started = 0.0
        # The call `start` named and `finish` has not closed, and the one
        # `finish` closed last, each with whether it carries its object.
        self._open: Optional[tuple] = None
        self._last: Optional[tuple] = None

    @property
    def detailed(self) -> bool:
        return self._detailed

    def _current(self) -> Optional[Dict[str, Any]]:
        return self._steps[-1] if self._steps else None

    def _send(self) -> None:
        try:
            self._publish(copy.deepcopy(self._steps))
        except Exception as e:  # noqa: BLE001 - the trail must never break a turn
            logger.warning("[CHAT] The step trail could not be published: %s", e)

    def begin(self, n: int) -> None:
        """A model call of step `n` starts."""
        now = self._clock()
        cur = self._current()
        if cur is not None and cur["n"] == n:
            # A second call inside the same step: after a returned draft, or
            # the last call once the tool budget is spent.
            cur["part"] += 1
            cur["now"] = "answer" if cur["refused"] else "model"
        else:
            if cur is not None:
                cur["now"] = None
                cur["seconds"] = round(max(0.0, now - self._started), 1)
            self._steps.append({"n": int(n), "calls": [], "returned": 0,
                                "refused": 0, "now": "model", "part": 0,
                                "seconds": None})
            self._started = now
        self._send()

    def tools(self) -> None:
        """The running step's model call asked for tools; they run now."""
        cur = self._current()
        if cur is not None and cur["now"] != "tools":
            cur["now"] = "tools"
            self._send()

    def start(self, tool_name: str, args: Dict[str, Any]) -> None:
        """A tool of the running step starts: its line names it while it runs.

        Only what the call's own arguments say goes out now (a query, an
        address). A title the library holds is added by `finish`, once the
        read is through.
        """
        self._open = None
        cur = self._current()
        if cur is None:
            return
        args = args if isinstance(args, dict) else {}
        kind, act = call_kind(tool_name, args)
        entry: Dict[str, str] = {"kind": kind, "act": act}
        detailed = self._detailed and len(cur["calls"]) < OBJECTS_PER_STEP
        if detailed:
            try:
                obj = _args_object(tool_name, args)
            except Exception as e:  # noqa: BLE001 - the trail must never break a turn
                logger.warning("[CHAT] The object of %s could not be named: %s", tool_name, e)
                obj = ""
            if obj:
                entry["object"] = obj
        cur["calls"].append(entry)
        self._open = (entry, detailed)
        self._send()

    def finish(self, tool_name: str, args: Dict[str, Any], result: Any,
               entity: Optional[Dict[str, Any]] = None, *,
               refused: bool = False) -> Dict[str, str]:
        """The tool `start` named has returned, or was not run (`refused`).

        Returns its object and outcome at every level, for the server's log
        line beside it; only the detailed levels send them to the surface.
        """
        args = args if isinstance(args, dict) else {}
        if self._open is None:
            self.start(tool_name, args)
        opened, self._open = self._open, None
        # Naming the call reads the library; whatever that raises stays here,
        # since the turn's tool result has not reached the model yet.
        if refused:
            outcome = "failed"
        else:
            try:
                outcome = call_outcome(tool_name, result)
            except Exception as e:  # noqa: BLE001 - the trail must never break a turn
                logger.warning("[CHAT] The outcome of %s could not be read: %s", tool_name, e)
                outcome = ""
        try:
            obj = call_object(tool_name, args, entity, failed=outcome == "failed")
        except Exception as e:  # noqa: BLE001 - the trail must never break a turn
            logger.warning("[CHAT] The object of %s could not be named: %s", tool_name, e)
            obj = ""
        if opened is not None:
            entry, detailed = opened
            if detailed:
                if obj:
                    entry["object"] = obj
                if outcome:
                    entry["outcome"] = outcome
            self._last = opened
            self._send()
        return {"object": obj, "outcome": outcome}

    def call(self, tool_name: str, args: Dict[str, Any], result: Any,
             entity: Optional[Dict[str, Any]] = None) -> Dict[str, str]:
        """`start` and `finish` in one."""
        self.start(tool_name, args)
        return self.finish(tool_name, args, result, entity)

    def failed(self) -> None:
        """The call `finish` closed last failed after all: its tool answered
        with success, and what had to follow it here (the compose, the
        apparatus handed over) did not happen."""
        if self._last is None:
            return
        entry, detailed = self._last
        if detailed and entry.get("outcome") != "failed":
            entry["outcome"] = "failed"
            self._send()

    def returned(self) -> None:
        """The evidence duty sent the running step's draft back.

        Sent with the `begin` that follows at once, so the step's line and the
        clock of its next call change in one frame.
        """
        cur = self._current()
        if cur is not None:
            cur["returned"] += 1

    def refused(self, count: int) -> None:
        """The budget is spent: the running step's `count` tool calls are not
        made. Sent with the `begin` that follows, as `returned` is."""
        cur = self._current()
        if cur is not None and count > 0:
            cur["refused"] += int(count)
