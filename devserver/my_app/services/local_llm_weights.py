"""The local language and image-reading models, from one table.

config/local_llm_weights.json says what a local alias IS on this installation:
the Hugging Face repository its weights come from, the folder under ComfyUI's
models/llm/ they are written to, and whether the checkpoint reads images. The
installer downloads from it, the ComfyUI client resolves an alias to that
folder with it, and the model lists of the settings page and the comparison
surfaces are read off it; since 2026-11-08 the Latent Text Lab's rows too
(the entries' 'text_rows', read by services/text_presets). Until stage 3
of the move to ComfyUI the same
knowledge stood in the GPU service's GGUF registry, MODEL_CONFIGS in
gpu_service/services/llm_backend.py, and the DevServer asked that service for
it over HTTP.

The weights themselves are loaded by ComfyUI, under its own memory management
(comfyui_nodes/ai4artsed_comfyui/_local_llm.py). This module never touches
them; it says where they are, whether they are complete, and whether the
model runs on this card (is_installed).
"""
import importlib.util
import json
import logging
import threading
import time
from functools import lru_cache
from pathlib import Path
from typing import Dict, List, Optional

import config

logger = logging.getLogger(__name__)

DEVSERVER_ROOT = config.DEVSERVER_DIR
TABLE_FILE = DEVSERVER_ROOT / "config" / "local_llm_weights.json"

# Whether a folder holds a whole snapshot is decided in the node package, once
# for both sides (comfyui_nodes/ai4artsed_comfyui/_snapshot.py, stdlib only);
# the node lists what it can load with the same function. Loaded by path: the
# package is no Python package of the DevServer's, and its other modules
# import torch and ComfyUI.
SNAPSHOT_CHECK = DEVSERVER_ROOT.parent / "comfyui_nodes" / "ai4artsed_comfyui" / "_snapshot.py"

# The table's "on_card_below" is read in the node package too, once for the
# node, the conversion script and this module (_weights_by_card.py, stdlib
# only), and loaded by path for the same reason.
WEIGHTS_BY_CARD = DEVSERVER_ROOT.parent / "comfyui_nodes" / "ai4artsed_comfyui" / "_weights_by_card.py"

# The folder under ComfyUI's models directory that holds the files in
# ComfyUI's own format ("comfy_weights"), which convert_llm_weights.sh writes
# to. The node finds a file through ComfyUI's folder "text_encoders"
# (_comfy_llm.WEIGHTS_FOLDER), which is this directory and models/clip
# (folder_paths.py); comfy_weights_file looks in both. Folders an
# extra_model_paths.yaml adds are not looked in: the platform's start script
# names none (2_start_comfyui.sh).
COMFY_WEIGHTS_SUBDIR = "text_encoders"
COMFY_WEIGHTS_SUBDIRS = (COMFY_WEIGHTS_SUBDIR, "clip")

# The folder under ComfyUI's models directory that holds every local language
# model, one sub-folder per repository. ComfyUI's node registers the same name
# with folder_paths, so the two sides list the same directory.
MODELS_SUBDIR = "llm"

# The prefix a platform id carries for a model on this machine. Stripped here,
# once; the table is keyed without it.
LOCAL_PREFIX = "local/"


@lru_cache(maxsize=1)
def _table() -> dict:
    with open(TABLE_FILE) as f:
        return json.load(f)


def models() -> Dict[str, dict]:
    """Every alias, in table order, with its entry."""
    return _table()["models"]


def register() -> dict:
    """The whole table, its head included: the order of the Text Lab's rows
    ('text_rows') and the alias its Representation Engineering surface
    starts on are read there (services/text_presets)."""
    return _table()


@lru_cache(maxsize=1)
def _snapshot():
    spec = importlib.util.spec_from_file_location("ai4artsed_snapshot", SNAPSHOT_CHECK)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@lru_cache(maxsize=1)
def _weights_by_card():
    spec = importlib.util.spec_from_file_location("ai4artsed_weights_by_card", WEIGHTS_BY_CARD)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


# What is said once in the log, not on every list: a reason a model does not
# run here, a failed reading of the card, a malformed row.
_said: set = set()


def _say_once(message: str) -> None:
    if message not in _said:
        _said.add(message)
        logger.warning(f"[LOCAL-LLM] {message}")


# The card is not resized while the server runs: a reading that succeeded is
# kept for the life of the process, one that failed for a minute, as
# services/gpu_card holds its own.
_CARD_FAILED_HOLD_S = 60.0
_card_lock = threading.Lock()
_card_reading: Optional[float] = None
_card_failed_until = 0.0


def _card_gib() -> Optional[float]:
    """The card in GiB as the node counts it, read the way the conversion
    script reads it (_weights_by_card.card_gib: nvidia-smi, the figure
    ComfyUI's get_total_memory gives); None where no figure comes back.

    nvidia-smi and not ComfyUI's /system_stats: ComfyUI is started on demand
    and is down after every boot, and the lists that ask this would otherwise
    answer one way before its start and another after it."""
    global _card_reading, _card_failed_until
    with _card_lock:
        if _card_reading is not None:
            return _card_reading
        if time.monotonic() < _card_failed_until:
            return None
        try:
            _card_reading = _weights_by_card().card_gib()
            return _card_reading
        except RuntimeError as e:
            _card_failed_until = time.monotonic() + _CARD_FAILED_HOLD_S
            _say_once(f"The card's size is not known ({e}); a row that names a file for a "
                      f"smaller card is counted by its snapshot")
            return None


def resolve_alias(model_id: str) -> str:
    """The table's key for a platform id: 'local/' stripped, a second-name
    alias (the table's "aliases" block) mapped to the entry it names, everything
    else as it came. What comes back may still be unknown to the table; entry()
    says so."""
    name = model_id[len(LOCAL_PREFIX):] if model_id.startswith(LOCAL_PREFIX) else model_id
    return _table().get("aliases", {}).get(name, name)


def entry(model_id: str) -> Optional[dict]:
    """The table entry a platform id names, or None for a model the table does
    not know -- a cloud id, a GGUF-era name nothing offers any more."""
    return models().get(resolve_alias(model_id))


def models_root() -> Path:
    """<ComfyUI>/models/llm, from the platform's ComfyUI path."""
    from config import COMFYUI_BASE_PATH
    return Path(COMFYUI_BASE_PATH) / "models" / MODELS_SUBDIR


def weights_dir(model_id: str) -> Optional[Path]:
    """Where the alias's weights live once downloaded; None for an unknown id."""
    e = entry(model_id)
    return models_root() / e["dir"] if e else None


def dir_name(model_id: str) -> Optional[str]:
    """The folder name ComfyUI's node is given for this alias -- what the node
    lists and what the DevServer sends. None for an unknown id."""
    e = entry(model_id)
    return e["dir"] if e else None


def folder_is_whole(path) -> bool:
    """The node package's test of a whole snapshot (_snapshot.complete: the
    config, no '.incomplete' part, every shard the index names), on a folder
    by path -- the installer's staging folder before it is renamed."""
    return bool(_snapshot().complete(str(path)))


def snapshot_is_whole(model_id: str) -> bool:
    """True when the alias's snapshot is on disk and whole (folder_is_whole):
    what a download leaves, and what the installer asks."""
    d = weights_dir(model_id)
    return d is not None and folder_is_whole(d)


def comfy_weights_path(file_name: str) -> Path:
    """<ComfyUI>/models/text_encoders/<file_name>, where convert_llm_weights.sh
    writes a model's file in ComfyUI's own format."""
    from config import COMFYUI_BASE_PATH
    return Path(COMFYUI_BASE_PATH) / "models" / COMFY_WEIGHTS_SUBDIR / file_name


def comfy_weights_file(file_name: str) -> Optional[Path]:
    """Where a file in ComfyUI's own format lies, among the folders the node
    finds it in (COMFY_WEIGHTS_SUBDIRS); None where it lies in none."""
    from config import COMFYUI_BASE_PATH
    for sub in COMFY_WEIGHTS_SUBDIRS:
        path = Path(COMFYUI_BASE_PATH) / "models" / sub / file_name
        if path.is_file():
            return path
    return None


def required_comfy_file(model_id: str) -> Optional[str]:
    """The file in ComfyUI's own format without which the alias does not run
    on this card, or None where it runs from its snapshot alone.

    A name where the row's "comfy_weights" carries "on_card_below" and the
    card is below its threshold: the node refuses the model there without
    the file of that format (_comfy_llm.weights_file). Where the card's size
    is not known, None: which file the card needs is then not known either,
    and the snapshot decides. A malformed entry raises ValueError
    (_weights_by_card.rule)."""
    e = entry(model_id)
    block = (e or {}).get("comfy_weights")
    if not block:
        return None
    rule = _weights_by_card().rule(e["dir"], block)
    if rule is None:
        return None
    card = _card_gib()
    gib, small = rule
    if card is not None and card < gib:
        return block["files"][small]
    return None


def is_installed(model_id: str) -> bool:
    """True when the model runs on this installation: its snapshot is whole
    (snapshot_is_whole), and the file the card needs (required_comfy_file)
    lies where the node finds it. The lists that offer local models read
    this. A row whose "on_card_below" is malformed counts as not installed,
    with the cause in the log; the other rows stand."""
    if not snapshot_is_whole(model_id):
        return False
    try:
        needed = required_comfy_file(model_id)
    except ValueError as err:
        _say_once(f"{err}; the model counts as not installed")
        return False
    return needed is None or comfy_weights_file(needed) is not None


def why_not_installed(model_id: str) -> str:
    """What the operator does about a model is_installed refuses: the
    sentence for the log and the command line. A surface gets not_installed,
    which names no folder and no command."""
    if entry(model_id) is None:
        return f"{model_id} is not in the table of local models ({TABLE_FILE})"
    alias = resolve_alias(model_id)
    try:
        needed = required_comfy_file(model_id)
    except ValueError as err:
        return f"{err}; the row is corrected in {TABLE_FILE}"
    whole = snapshot_is_whole(model_id)
    file_missing = needed is not None and comfy_weights_file(needed) is None
    if whole and not file_missing:
        return f"{model_id} runs on this installation"
    if not file_missing:
        return (f"{model_id}: no whole snapshot under {weights_dir(model_id)} "
                f"(./download_llm_models.sh {alias} writes it)")
    target = comfy_weights_path(needed)
    if whole:
        return (f"{model_id} runs on this card only from {target}, which is not written "
                f"(./convert_llm_weights.sh writes it)")
    return (f"{model_id} runs on this card only from {target}, which ./convert_llm_weights.sh "
            f"writes from the snapshot under {weights_dir(model_id)}; neither is there "
            f"(./download_llm_models.sh {alias} first)")


def not_installed(model_id: str) -> str:
    """The sentence a caller raises where a local model does not run here.

    It names the model and nothing an operator types or a server path: the
    surfaces show an error's text to whoever ran the model, children among
    them. What the operator does about it goes to the log, once per model
    and cause (why_not_installed)."""
    _say_once(why_not_installed(model_id))
    return f"{model_id} is not an installed local model"


def installed_aliases() -> List[str]:
    """The aliases that run on this installation (is_installed), in table
    order: what the role pickers of the settings page offer, which carry no
    availability flag of their own."""
    return [alias for alias in models() if is_installed(alias)]


def installed_dir_names() -> List[str]:
    """The folder names under models/llm of the aliases that run on this
    installation (is_installed), in table order."""
    return [e["dir"] for alias, e in models().items() if is_installed(alias)]


def alias_of_dir(dir_name_: str) -> Optional[str]:
    """The alias whose weights folder this is; None for a folder the table
    does not know (somebody copied a model in by hand)."""
    for alias, e in models().items():
        if e["dir"] == dir_name_:
            return alias
    return None


def _listing(alias: str, e: dict) -> dict:
    """One model as the lists of the comparison surfaces carry it.

    The shape is the one the GPU service's chat-models and vlm-models lists
    answered with (id, display_name, available, backend), so the routes that
    read them (chat_routes.list_chat_models, chat_vlm_models) and the
    composables behind them keep reading what they read.
    'backend' keeps the value "llm" the language-model station answered with:
    the Image Understanding surface preselects the models of that station
    (vlm_analysis_comparison.vue) and tells them apart from the readers of the
    media-analysis station by this word, which names the kind of station, and
    the station is ComfyUI now.
    """
    return {
        "id": alias,
        "display_name": e.get("display_name", alias),
        "available": True,
        "backend": "llm",
        "chat_capable": bool(e.get("chat_capable")),
        "vision": bool(e.get("vision")),
        "gated": bool(e.get("gated")),
        "offered": e.get("offered", True) is not False,
        "repo": e["repo"],
    }


def listing() -> List[dict]:
    """The aliases of the table that are installed here (is_installed), in
    table order. A model that is not is in no list: no surface installs a
    model, the installation does (download_llm_models.sh,
    convert_llm_weights.sh)."""
    return [_listing(alias, e) for alias, e in models().items() if is_installed(alias)]


def _alias_any_case(model_id: str) -> Optional[str]:
    """The table's alias a platform id names, read in any letter case, the
    'local/' in front included: the way settings_routes.resolve_role_model
    reads a name typed into a role field before it stores the table's own
    spelling. None for a name the table does not know."""
    folded = model_id.casefold()
    name = folded[len(LOCAL_PREFIX):] if folded.startswith(LOCAL_PREFIX) else folded
    for second, first in (_table().get("aliases") or {}).items():
        if second.casefold() == name:
            return first
    return next((alias for alias in models() if alias.casefold() == name), None)


def names_one_not_installed(model_id: str) -> bool:
    """Whether a platform id names a local model of the table that is not
    installed here (is_installed): a value no role of the settings, no
    column of the model matrix and no Canvas node may take on. The letter
    case of a typed name does not matter (_alias_any_case). An id the table
    does not know -- a cloud model, a model another station serves -- is
    none of this module's, and False."""
    if not model_id:
        return False
    alias = _alias_any_case(model_id)
    return alias is not None and not is_installed(alias)


def chat_models() -> List[dict]:
    """The models the platform offers on its comparison surfaces."""
    return [m for m in listing() if m["chat_capable"] and m["offered"]]


def vision_models() -> List[dict]:
    """The models that read images."""
    return [m for m in listing() if m["vision"]]
