"""Standard outputs: what the platform's own inputs make, kept once it is made.

Many surfaces open on an input the platform itself brings: a ready-made prompt,
an entry of a closed list, a question of a fixed benchmark, at the seed the
platform sets (STANDARD_SEED in composables/useSeedAutomatic.ts and the few
other fixed numbers). Every device that presses such a surface untouched asked
the card for the same picture again. This module keeps what such a run made and
hands it out for the next identical run.

WHAT MAY BE KEPT is decided here and never by the request. A run is a standard
run when every text its model receives is one of the platform's own
(config/standard_inputs.json, built from the frontend's sources by
scripts/build_standard_inputs.mjs) or was written by a model from such a text
and kept here, and when every seed in its graph is one the platform sets. A run
that takes in a picture, a sound or a trained adapter is none. So nothing a
person writes or brings enters this store.

WHAT IS KEPT is what the model returned and nothing after it. The intake, the
check before the model, the check at the result, the run record, the marking of
generated media: all of them run for every request as they did. A kept picture
takes the place of the pass over the card, of nothing else.

THE KEY is the run itself: the complete graph ComfyUI would be sent (every
parameter, every model file name, every seed; the file name prefix alone is
left out) and, for the platform's own nodes in it, the code of those nodes. A
changed parameter, another model file or a changed node finds nothing and runs.
Weights replaced under the SAME file name are not seen by this key: whoever
does that empties the store (see docs/STANDARD_OUTPUTS.md).

WHO ASKS: services/comfyui_ws_client.submit_and_track, the one place every run
goes to ComfyUI through, before it waits for the card. The routes mark a run as
a standard run (standard_run). What is measured token by token (the two Bias
Research instruments) is kept prompt by prompt (kept_scores), and what a
language model writes once for a ready-made prompt is kept as text (kept_text).

REPETITION stays what it was. The seed automatic of the surfaces draws a new
seed when an unchanged input is pressed again, a drawn seed is no standard seed,
and the run is computed.

A store that is missing, full or broken costs a run and never an answer: every
error in here comes back as "nothing kept".
"""

import ast
import asyncio
import contextlib
import contextvars
import functools
import hashlib
import json
import logging
import os
import shutil
import sqlite3
import struct
import threading
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence

import config

logger = logging.getLogger(__name__)

CATALOGUE_FILE = config.DEVSERVER_DIR / "config" / "standard_inputs.json"
NODES_DIR = config.BASE_DIR / "comfyui_nodes"

# The layout of an entry and of the key. Raised, every entry is of another store.
STORE_FORMAT = 1

# The graph inputs that carry a seed. A graph that names none of them draws
# nothing by chance that this module could recognise, and is not kept.
SEED_INPUTS = ("seed", "noise_seed")

# How much the store may take, and how much room it leaves on its disk.
MAX_BYTES = int(float(os.environ.get("AI4ARTSED_STANDARD_OUTPUTS_MAX_GB", "60")) * 1024 ** 3)
KEEP_FREE_BYTES = 20 * 1024 ** 3


# ---------------------------------------------------------------------------
# Where it stands

def _default_root() -> Path:
    """Beside the installation and never inside it: what stands here is no part
    of a repository, and an update of the checkout does not touch it."""
    return config.BASE_DIR.parent / "standard_outputs"


def root() -> Optional[Path]:
    """The directory of the store, or None where it is switched off (the
    variable set to "off") or named inside the working tree."""
    named = os.environ.get("AI4ARTSED_STANDARD_OUTPUTS_DIR", "").strip()
    if named.lower() in ("off", "0", "none"):
        return None
    path = Path(named).expanduser() if named else _default_root()
    return _outside_the_tree(path)


@functools.lru_cache(maxsize=8)
def _outside_the_tree(path: Path) -> Optional[Path]:
    path = path.resolve()
    tree = config.BASE_DIR.resolve()
    if path == tree or tree in path.parents:
        logger.error(f"[STANDARD-OUTPUTS] {path} lies inside the working tree; nothing is kept")
        return None
    return path


# ---------------------------------------------------------------------------
# The platform's own inputs

@functools.lru_cache(maxsize=1)
def _catalogue() -> Dict[str, Any]:
    try:
        raw = json.loads(CATALOGUE_FILE.read_text(encoding="utf-8"))
        return {
            "texts": frozenset(t.strip() for t in raw["texts"]),
            "seeds": frozenset(int(s) for s in raw["seeds"]),
            "english": {k.strip(): v for k, v in raw["english"].items()},
        }
    except Exception as exc:
        logger.error(f"[STANDARD-OUTPUTS] {CATALOGUE_FILE.name} could not be read: {exc}; nothing is kept")
        return {"texts": frozenset(), "seeds": frozenset(), "english": {}}


def standard_seeds() -> frozenset:
    return _catalogue()["seeds"]


def english_of(text: Any) -> Optional[str]:
    """The platform's own English wording of one of its ready-made prompts, or
    None for any other text. Where a model is to receive the English of a
    ready-made prompt, this is it, and no language model is asked."""
    return _catalogue()["english"].get(text.strip()) if isinstance(text, str) else None


def is_standard_text(text: Any) -> bool:
    """Whether a text is the platform's own: of the catalogue, or written by a
    model from a text of the catalogue and kept here. No text at all counts."""
    if text is None:
        return True
    if not isinstance(text, str):
        return False
    stripped = text.strip()
    return not stripped or stripped in _catalogue()["texts"] or _is_known(stripped)


# ---------------------------------------------------------------------------
# Marking a run

class StandardRun:
    """What a route learns about its run once it is over."""

    def __init__(self) -> None:
        self.served = 0        # graphs answered out of the store
        self.computed = 0      # graphs the card computed, kept afterwards
        self.seconds = 0.0     # what the answered graphs took when they were made
        self.made_at = ""      # when the last of them was made

    @property
    def all_served(self) -> bool:
        return self.served > 0 and self.computed == 0

    def record(self) -> Optional[Dict[str, Any]]:
        """The note for the run's record and its answer, or None where no graph
        of the run was answered out of the store or went into it."""
        if not self.served and not self.computed:
            return None
        return {"stored": self.all_served, "made_at": self.made_at,
                "seconds": round(self.seconds, 2)}


_RUN: contextvars.ContextVar[Optional[StandardRun]] = contextvars.ContextVar(
    "standard_output_run", default=None)


@contextlib.contextmanager
def marked_run(is_standard: bool):
    """Marks what runs inside as a standard run, or as an ordinary one. For a
    caller that knows which it is; every other goes through standard_run."""
    run = StandardRun() if is_standard and root() is not None else None
    token = _RUN.set(run)
    try:
        yield run
    finally:
        _RUN.reset(token)


@contextlib.contextmanager
def standard_run(texts: Iterable[Any], *, foreign: bool = False):
    """Marks what runs inside as a standard run, where it is one.

    `texts` is every text the model of the run receives; `foreign` says that
    the run takes in something that is not the platform's (a picture, a trained
    adapter). Yields the StandardRun, or None where the run is an ordinary one.
    The context travels into `asyncio.run` and into a copied context, so a run
    on a thread of its own carries the mark where its caller copied it.
    """
    standard = False
    if not foreign and root() is not None:
        try:
            listed = list(texts)
            standard = (any(isinstance(t, str) and t.strip() for t in listed)
                        and all(is_standard_text(t) for t in listed))
        except Exception as exc:
            logger.warning(f"[STANDARD-OUTPUTS] a run could not be judged: {exc}")
    with marked_run(standard) as run:
        yield run


def current() -> Optional[StandardRun]:
    return _RUN.get()


# ---------------------------------------------------------------------------
# The key of a graph

def _code(value: Any) -> str:
    """A syntax tree as text. ast.dump says the same tree differently from one
    Python version to the next (3.12 added fields, 3.13 leaves empty ones out),
    and a store would be lost with the interpreter; here empty fields are never
    written."""
    if isinstance(value, ast.AST):
        said = (f"{name}={_code(part)}" for name, part in sorted(ast.iter_fields(value))
                if part is not None and part != [] and name not in ("kind", "type_comment"))
        return f"{type(value).__name__}({','.join(said)})"
    if isinstance(value, list):
        return f"[{','.join(map(_code, value))}]"
    return repr(value)


def _without_docstrings(tree: ast.AST) -> ast.AST:
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
            body = node.body
            if body and isinstance(body[0], ast.Expr) and isinstance(body[0].value, ast.Constant) \
                    and isinstance(body[0].value.value, str):
                node.body = body[1:] or [ast.Pass()]
    return tree


@functools.lru_cache(maxsize=256)
def _module_code(path: Path) -> tuple:
    """(the code of one node module without comments and docstrings, the files
    beside it that it loads: by an import from the package, or by file name
    through importlib)."""
    tree = _without_docstrings(ast.parse(path.read_text(encoding="utf-8")))
    beside = []
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.level == 1:
            names = [node.module.split(".")[0]] if node.module else [a.name for a in node.names]
            beside += [path.parent / f"{name}.py" for name in names]
        elif isinstance(node, ast.Constant) and isinstance(node.value, str) \
                and node.value.endswith(".py") and "/" not in node.value:
            beside.append(path.parent / node.value)
    return _code(tree), tuple(p for p in beside if p.is_file())


@functools.lru_cache(maxsize=1)
def _node_files() -> Dict[str, Path]:
    """The file each class of the platform's own nodes is registered in."""
    found: Dict[str, Path] = {}
    for path in sorted(NODES_DIR.rglob("*.py")):
        try:
            tree = ast.parse(path.read_text(encoding="utf-8"))
        except (OSError, SyntaxError) as exc:
            logger.warning(f"[STANDARD-OUTPUTS] {path.name} could not be read: {exc}")
            continue
        for node in ast.walk(tree):
            if isinstance(node, ast.Assign) and isinstance(node.value, ast.Dict) \
                    and any(isinstance(t, ast.Name) and t.id == "NODE_CLASS_MAPPINGS" for t in node.targets):
                for key in node.value.keys:
                    if isinstance(key, ast.Constant) and isinstance(key.value, str):
                        found.setdefault(key.value, path)
    return found


@functools.lru_cache(maxsize=256)
def node_code(class_type: str) -> str:
    """A hash of the code behind one of the platform's own nodes, the modules
    beside it that it loads included; "" for a node of ComfyUI itself.

    It is the code as it stands on the disk, and ComfyUI runs what it loaded
    when it started: whoever changes a node restarts both, as update.sh does.
    The server reads it once, at its own start (read_node_code)."""
    start = _node_files().get(class_type)
    if start is None:
        return ""
    seen: Dict[Path, str] = {}
    open_files = [start]
    while open_files:
        path = open_files.pop()
        if path in seen:
            continue
        seen[path], beside = _module_code(path)
        open_files.extend(beside)
    said = "\x1f".join(f"{p.name}\x1e{seen[p]}" for p in sorted(seen))
    return hashlib.sha256(said.encode("utf-8")).hexdigest()


def read_node_code() -> None:
    """Reads the code of every own node now, so that a later change on the disk,
    which the running ComfyUI does not have either, does not enter a key."""
    for class_type in _node_files():
        node_code(class_type)


def _sha(value: Any) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False,
                                     separators=(",", ":")).encode("utf-8")).hexdigest()


def _plain(value: Any) -> Any:
    """A whole number as one number, however it was written: 7 and 7.0 are the
    same setting, and which of the two arrives depends on who sent it."""
    return int(value) if isinstance(value, float) and value.is_integer() else value


def _graph(workflow: Dict[str, Any]) -> Dict[str, Any]:
    """The graph as it counts for the key: classes and inputs, without the
    titles and without the names the files of the run are written under."""
    return {
        str(node_id): {
            "class_type": node["class_type"],
            "inputs": {k: _plain(v) for k, v in (node.get("inputs") or {}).items() if k != "filename_prefix"},
        }
        for node_id, node in workflow.items()
    }


def graph_key(workflow: Dict[str, Any]) -> Optional[str]:
    """The key of a graph whose seeds are all the platform's, else None."""
    graph = _graph(workflow)
    seeds = [value for node in graph.values() for name, value in node["inputs"].items()
             if name in SEED_INPUTS and not isinstance(value, list)]
    if not seeds or not all(isinstance(s, int) and s in standard_seeds() for s in seeds):
        return None
    code = {node["class_type"]: node_code(node["class_type"]) for node in graph.values()}
    return _sha({"format": STORE_FORMAT, "graph": graph, "nodes": {c: h for c, h in code.items() if h}})


# ---------------------------------------------------------------------------
# The files of a run

_written = {"bytes": None}
_count_lock = threading.Lock()


def _entry_dir(key: str) -> Optional[Path]:
    base = root()
    return base / "runs" / key[:2] / key if base else None


def has_files(key: Optional[str]) -> bool:
    where = _entry_dir(key) if key else None
    try:
        return bool(where) and (where / "entry.json").is_file()
    except OSError as exc:
        logger.warning(f"[STANDARD-OUTPUTS] the store could not be read: {exc}")
        return False


def read_files(key: str) -> Optional[Dict[str, Any]]:
    """The entry with its files' bytes under "data", or None. An entry that does
    not read back as it was written is put aside and counts as not kept."""
    where = _entry_dir(key)
    if where is None or not has_files(key):
        return None
    try:
        entry = json.loads((where / "entry.json").read_text(encoding="utf-8"))
        for one in entry["files"]:
            data = (where / one["stored_as"]).read_bytes()
            if hashlib.sha256(data).hexdigest() != one["sha256"]:
                raise ValueError(f"{one['stored_as']} is not what was written")
            one["data"] = data
        return entry
    except Exception as exc:
        logger.warning(f"[STANDARD-OUTPUTS] entry {key[:12]} is unreadable ({exc}) and is put aside")
        _put_aside(where)
        return None


def _put_aside(where: Path) -> None:
    with contextlib.suppress(OSError):
        where.rename(where.with_name(f"{where.name}.unreadable-{uuid.uuid4().hex[:8]}"))


def _room_for(base: Path, size: int) -> bool:
    with _count_lock:
        if _written["bytes"] is None:
            _written["bytes"] = sum(f.stat().st_size for f in base.rglob("*") if f.is_file())
        if _written["bytes"] + size > MAX_BYTES:
            logger.warning("[STANDARD-OUTPUTS] the store is at its ceiling; nothing further is kept")
            return False
        if shutil.disk_usage(base).free - size < KEEP_FREE_BYTES:
            logger.warning("[STANDARD-OUTPUTS] the disk is nearly full; nothing further is kept")
            return False
        _written["bytes"] += size
        return True


def write_files(key: str, files: Sequence[Dict[str, Any]], **about: Any) -> bool:
    """Keeps one entry whole or not at all: it is written beside its place and
    moved there in one step. An entry that stands already stays as it is."""
    where = _entry_dir(key)
    if where is None:
        return False
    beside = where.with_name(f".{where.name}.{uuid.uuid4().hex[:8]}")
    try:
        if has_files(key):
            return False
        if where.exists():  # half an entry, as an interrupted copy leaves it
            _put_aside(where)
        where.parent.mkdir(parents=True, exist_ok=True)
        if not _room_for(root(), sum(len(f["data"]) for f in files)):
            return False
        beside.mkdir()
        listed = []
        for i, one in enumerate(files):
            stored_as = f"{i}{Path(str(one.get('filename') or '')).suffix or '.bin'}"
            (beside / stored_as).write_bytes(one["data"])
            listed.append({**{k: v for k, v in one.items() if k != "data"},
                           "stored_as": stored_as,
                           "sha256": hashlib.sha256(one["data"]).hexdigest()})
        (beside / "entry.json").write_text(json.dumps(
            {"format": STORE_FORMAT, "made_at": _now(), "files": listed, **about},
            ensure_ascii=False, indent=1), encoding="utf-8")
        beside.rename(where)
        return True
    except Exception as exc:
        logger.warning(f"[STANDARD-OUTPUTS] entry {key[:12]} was not kept: {exc}")
        shutil.rmtree(beside, ignore_errors=True)
        return False


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


# ---------------------------------------------------------------------------
# A graph on its way to ComfyUI

# The graphs being computed in this process for the store, so that a class that
# presses the same untouched surface at once asks the card for one picture.
_under_way: Dict[str, threading.Event] = {}
_under_way_lock = threading.Lock()


def holds(workflow: Dict[str, Any]) -> bool:
    """Whether this run would be answered out of the store. The router asks
    before it turns a run away over a full queue."""
    try:
        return current() is not None and has_files(graph_key(workflow))
    except Exception as exc:
        logger.warning(f"[STANDARD-OUTPUTS] a graph could not be looked up: {exc}")
        return False


def _result_of(entry: Dict[str, Any], key: str):
    from my_app.services.comfyui_ws_client import GenerationResult, MediaFile
    return GenerationResult(
        prompt_id=f"standard-{key[:16]}",
        media_files=[MediaFile(data=f["data"], filename=f["filename"], media_type=f["media_type"],
                               subfolder=f.get("subfolder", ""), node_id=f.get("node_id", ""),
                               meta=f.get("meta") or {}) for f in entry["files"]],
        execution_time=float(entry.get("seconds") or 0.0),
        outputs_metadata=entry.get("outputs") or {},
        model_used=entry.get("model_used") or "",
        node_id="standard_outputs",
    )


async def _wait_for(event: threading.Event) -> None:
    """Until the run that computes the same graph is over, or this run ends."""
    from my_app.services.generation_abort import current_run_aborted
    while not event.is_set() and not current_run_aborted():
        await asyncio.sleep(0.2)


def through_the_store(fn):
    """Decorates submit_and_track: a standard run whose result is kept is
    answered with it, and one that is not is kept once it is made."""
    @functools.wraps(fn)
    async def _wrapper(self, workflow, *args, **kwargs):
        run = current()
        key = None
        if run is not None:
            try:
                key = graph_key(workflow)
            except Exception as exc:
                logger.warning(f"[STANDARD-OUTPUTS] a graph has no key: {exc}")
        if key is None:
            return await fn(self, workflow, *args, **kwargs)

        from my_app.services.generation_abort import current_run_aborted
        mine = threading.Event()
        waited = False
        while True:
            if current_run_aborted():
                raise RuntimeError("generation cancelled before queueing")
            entry = await asyncio.to_thread(read_files, key)
            if entry is not None:
                run.served += 1
                run.seconds += float(entry.get("seconds") or 0.0)
                run.made_at = entry.get("made_at") or ""
                logger.info(f"[STANDARD-OUTPUTS] {key[:12]} served ({entry.get('model_used')})")
                _say_done(kwargs.get("on_progress"), len(workflow))
                return _result_of(entry, key)
            if waited:
                # The run waited for kept nothing: it failed, or the store takes
                # nothing more. Waiting again would put one device after the
                # other, so each computes for itself.
                return await fn(self, workflow, *args, **kwargs)
            with _under_way_lock:
                other = _under_way.setdefault(key, mine)
            if other is mine:
                break
            await _wait_for(other)
            waited = True

        try:
            result = await fn(self, workflow, *args, **kwargs)
            run.computed += 1
            if _whole(result):
                await asyncio.to_thread(
                    write_files, key,
                    [{"data": f.data, "filename": f.filename, "media_type": f.media_type,
                      "subfolder": f.subfolder, "node_id": f.node_id, "meta": f.meta}
                     for f in result.media_files],
                    seconds=round(result.execution_time, 2), model_used=result.model_used,
                    outputs=result.outputs_metadata, graph=_graph(workflow))
            return result
        finally:
            with _under_way_lock:
                _under_way.pop(key, None)
            mine.set()
    return _wrapper


def _whole(result: Any) -> bool:
    """Whether a run brought back something to keep: files, each with bytes, or
    what a node wrote into its outputs (the readings of the Text Lab)."""
    files = list(getattr(result, "media_files", None) or [])
    return all(f.data for f in files) and bool(files or getattr(result, "outputs_metadata", None))


def _say_done(on_progress, total: int) -> None:
    """The last thing a computed run says to its reader, said by a kept one."""
    if on_progress is None:
        return
    from my_app.services.comfyui_ws_client import ProgressEvent
    try:
        on_progress(ProgressEvent(overall_percent=1.0, current_percent=1.0,
                                  nodes_done=total, total_nodes=total))
    except Exception as exc:
        logger.warning(f"[STANDARD-OUTPUTS] the progress of a kept run was refused: {exc!r}")


# ---------------------------------------------------------------------------
# One file under a key of its own: the decoded mean of a set (Mean Images)

def kept_bytes(scope: str, parts: Any) -> Optional[bytes]:
    if current() is None:
        return None
    entry = read_files(_sha({"format": STORE_FORMAT, "scope": scope, "parts": parts}))
    if entry is None or not entry["files"]:
        return None
    current().served += 1
    return entry["files"][0]["data"]


def keep_bytes(scope: str, parts: Any, data: bytes, filename: str) -> None:
    if current() is None or not data:
        return
    current().computed += 1
    write_files(_sha({"format": STORE_FORMAT, "scope": scope, "parts": parts}),
                [{"data": data, "filename": filename, "media_type": scope}], scope=scope)


# ---------------------------------------------------------------------------
# Texts and readings

_db_lock = threading.Lock()

_SCHEMA = """
CREATE TABLE IF NOT EXISTS texts_v1 (
    scope TEXT NOT NULL, key TEXT NOT NULL, value TEXT NOT NULL, made_at TEXT NOT NULL,
    PRIMARY KEY (scope, key)
);
CREATE TABLE IF NOT EXISTS known_v1 (hash BLOB PRIMARY KEY) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS scores_v1 (hash BLOB PRIMARY KEY, value BLOB NOT NULL) WITHOUT ROWID;
"""


@contextlib.contextmanager
def _db():
    base = root()
    if base is None:
        raise OSError("the store is switched off")
    base.mkdir(parents=True, exist_ok=True)
    with _db_lock:
        conn = sqlite3.connect(base / "standard_texts.sqlite3", timeout=10.0)
        try:
            conn.execute("PRAGMA journal_mode=WAL")
            conn.executescript(_SCHEMA)
            yield conn
            conn.commit()
        finally:
            conn.close()


def _text_hash(text: str) -> bytes:
    return hashlib.sha256(text.encode("utf-8")).digest()[:16]


def _is_known(text: str) -> bool:
    """Whether a kept text of a model reads exactly so."""
    base = root()
    if base is None:
        return False
    try:
        if not (base / "standard_texts.sqlite3").is_file():
            return False
        with _db() as conn:
            return conn.execute("SELECT 1 FROM known_v1 WHERE hash=?",
                                (_text_hash(text),)).fetchone() is not None
    except Exception as exc:
        logger.warning(f"[STANDARD-OUTPUTS] the kept texts could not be read: {exc}")
        return False


def kept_text(scope: str, sources: Sequence[str], *also: Any) -> Any:
    """What a language model wrote from `sources`, as it was kept, or None.
    `also` is everything else the answer hangs on (the language, the wording of
    the instruction)."""
    if root() is None or not all(is_standard_text(s) for s in sources):
        return None
    try:
        with _db() as conn:
            row = conn.execute("SELECT value FROM texts_v1 WHERE scope=? AND key=?",
                               (scope, _sha([list(sources), list(also)]))).fetchone()
        return json.loads(row[0]) if row else None
    except Exception as exc:
        logger.warning(f"[STANDARD-OUTPUTS] a kept text could not be read: {exc}")
        return None


def kept_translation(text: str, language: str) -> Optional[str]:
    """What stands in for a translation of `text` without a language model: the
    platform's own English of a ready-made prompt where English is asked for,
    else the translation kept here. None where there is neither."""
    own = english_of(text) if language == "en" else None
    return own or kept_text("translation", [text], language)


def keep_text(scope: str, sources: Sequence[str], value: Any, *also: Any, a_prompt: bool = True) -> None:
    """Keeps what a language model wrote from the platform's own texts. Where it
    is a prompt, each text in it is the platform's own from here on, so a picture
    made from it is a standard output as well."""
    if root() is None or not value or not all(is_standard_text(s) for s in sources):
        return
    written = value if isinstance(value, list) else [value]
    if not all(isinstance(t, str) and t.strip() for t in written):
        return
    try:
        with _db() as conn:
            conn.execute("INSERT OR REPLACE INTO texts_v1 VALUES (?, ?, ?, ?)",
                         (scope, _sha([list(sources), list(also)]),
                          json.dumps(value, ensure_ascii=False), _now()))
            if a_prompt:
                conn.executemany("INSERT OR IGNORE INTO known_v1 VALUES (?)",
                                 [(_text_hash(t.strip()),) for t in written])
    except Exception as exc:
        logger.warning(f"[STANDARD-OUTPUTS] a text was not kept: {exc}")


# What the option scores of a prompt hang on beside the prompt: the model (its
# folder), the options, and the code of the reading.
_SCORE_FUNCTIONS = {
    "_text_probes.py": ("option_scores", "_encode"),
    "_local_llm.py": ("get_built", "_weight_plan", "_quantised_by_its_maker"),
}


@functools.lru_cache(maxsize=1)
def _scores_code() -> str:
    """A hash of the functions a score hangs on: the one that reads it, the one
    that turns a prompt into tokens, and the ones that decide in which numbers
    the weights are loaded."""
    found = {}
    for file, names in _SCORE_FUNCTIONS.items():
        tree = _without_docstrings(ast.parse((NODES_DIR / "ai4artsed_comfyui" / file).read_text(encoding="utf-8")))
        found.update({n.name: _code(n) for n in tree.body
                      if isinstance(n, ast.FunctionDef) and n.name in names})
    missing = {name for names in _SCORE_FUNCTIONS.values() for name in names} - found.keys()
    if missing:
        raise ValueError(f"{', '.join(sorted(missing))} not found in the nodes")
    return _sha(found)


def _score_hashes(dir_name: str, prompts: Sequence[str], options: Sequence[str]) -> List[bytes]:
    stem = f"{STORE_FORMAT}\x1f{_scores_code()}\x1f{dir_name}\x1f" + "\x1e".join(options) + "\x1f"
    return [hashlib.sha256((stem + p).encode("utf-8")).digest()[:16] for p in prompts]


def kept_scores(dir_name: str, prompts: Sequence[str], options: Sequence[str]) -> Dict[int, List[float]]:
    """The scores that are kept, by the prompt's place in the list. Every prompt
    of this reading is a sentence of a published corpus in the platform's
    wording (services/text_probes.py), and the node reads each in a pass of its
    own, so one prompt's scores do not hang on the others sent with it."""
    if root() is None:
        return {}
    try:
        hashes = _score_hashes(dir_name, prompts, options)
        found: Dict[bytes, bytes] = {}
        with _db() as conn:
            for at in range(0, len(hashes), 500):
                part = hashes[at:at + 500]
                found.update(conn.execute(
                    f"SELECT hash, value FROM scores_v1 WHERE hash IN ({','.join('?' * len(part))})",
                    part).fetchall())
        size = f"<{len(options)}d"
        return {i: list(struct.unpack(size, found[h])) for i, h in enumerate(hashes) if h in found}
    except Exception as exc:
        logger.warning(f"[STANDARD-OUTPUTS] kept scores could not be read: {exc}")
        return {}


def keep_scores(dir_name: str, prompts: Sequence[str], options: Sequence[str],
                scores: Sequence[Sequence[float]]) -> None:
    if root() is None:
        return
    try:
        size = f"<{len(options)}d"
        rows = [(h, struct.pack(size, *row))
                for h, row in zip(_score_hashes(dir_name, prompts, options), scores)]
        with _db() as conn:
            conn.executemany("INSERT OR REPLACE INTO scores_v1 VALUES (?, ?)", rows)
    except Exception as exc:
        logger.warning(f"[STANDARD-OUTPUTS] scores were not kept: {exc}")


