"""The local language and image-reading models, run by ComfyUI.

Stage 3 of the move to ComfyUI: every local model of the
platform lives on the card under ComfyUI's memory management, the way ComfyUI
holds a checkpoint or a text encoder. A model here is a transformers module
wrapped in a ModelPatcher, read from its safetensors onto the card (_build:
straight for the weights as published, through RAM for a quantised build)
and announced to ComfyUI as loaded; ComfyUI takes other models off
the card to make room for it, and takes THIS one off again when a diffusion
model needs the room -- and then it is released, read again on the next call
(_card.GoneWhenTakenOff). The room for the read is asked of ComfyUI before
it (_card.room_for) and the model is announced to ComfyUI right after
(_card.announce_on_card): llama-server sized its own window from what was
free at start and took further buffers on demand, which is what this
replaces.

A model this module builds for use -- an answer, a picture read -- holds
the linear layers of its language model in 4 or 8 bit, quantised as they
are read (_weight_plan), the way llama.cpp and Ollama hold a model; the
model's row in the table can name the bits (_comfy_llm.bits_for_use). A
reading that measures the model (the Text Lab) or speaks a verdict (the
video check) asks for the weights as published (get_built, as_published);
the two are two builds. A checkpoint its maker quantised (an FP8
repository) is read as it is for both. A model whose ComfyUI file is
installed answers on ComfyUI's own implementation (_comfy_llm) and is not
built here. Until 2026-11-21 every build read the weights as published, in
BF16 for every repository but the makers' FP8 ones.

What a call needs beyond the weights is booked with the load, as its
memory_required: the key/value cache of the prompt and of a first step of
the answer, the working memory of the pass over the prompt, and the
activations of the vision tower when a picture is attached. As the answer
grows, its cache is booked a step at a time (CacheBooking). ComfyUI frees
for each booking before the tokens it covers, so a generation does not run
into a card another model still holds.

The weights are safetensors snapshots under <ComfyUI>/models/llm/<repo dir>/,
one folder per repository, written by the DevServer's installer from
devserver/config/local_llm_weights.json. This module knows no model name: it
lists the folders that are there and loads the one it is handed.

Two entry points share everything here: the node (ai4artsed_local_llm.py),
which the DevServer queues one prompt at a time, and the LLM nodes of a
workflow built in ComfyUI, whose role resolved to a local model -- those run
inside an executing prompt and cannot queue behind themselves, so they call
generate() in place.
"""
import contextlib
import gc
import json
import logging
import os
import struct
import threading
import traceback
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Set, Tuple

import torch
from transformers import LogitsProcessor, StoppingCriteria

import comfy.model_management
import folder_paths

from . import _card
from ._repetition_guard import RepetitionGuard
from ._snapshot import complete

logger = logging.getLogger(__name__)

# The folder under ComfyUI's models directory. The DevServer writes into the
# same name (my_app/services/local_llm_weights.py, MODELS_SUBDIR).
FOLDER_NAME = "llm"

# How many models stay built between calls. A built model is a model on the
# card: it is read from disk onto the card (_build), and when ComfyUI takes
# it off the card for a diffusion model it is gone, read again on the next
# call (_card.GoneWhenTakenOff). This bounds how many the station itself
# keeps there; ComfyUI takes them off sooner when it needs the room. Four,
# because a platform run touches at most three local models in a row -- the
# check model, the interception model and the image reader -- and the image
# reader is also the video reader, whose check of a video reads the weights
# as published, a second build of the same model (get_built).
KEEP_BUILT = 4

# Reserved beside the weights when a picture is attached: what the vision
# tower allocates while it encodes. 1024 MB was measured for the llama.cpp
# encoder at the 2048 px the platform hands over (gpu_service, 2026-09-02);
# the transformers towers keep their patches in higher precision, so twice
# that is announced. An estimate on the safe side costs nothing when the room
# is there and an eviction when it is not; a short one costs the generation.
VISION_RESERVE_BYTES = 2048 * 1024 * 1024

# The context window a call may use when the caller names none: prompt and
# answer together, 64k. The answer ends with finish_reason "length" when it
# reaches the window -- said, never cut in silence. A caller with a longer
# prompt names a wider window (context_tokens). This is the one ceiling of
# the platform's rule (no cap below ~64k), the window and not a cap on the
# answer within it. The card is booked for what a run fills of the window,
# not for the window (CacheBooking).
DEFAULT_CONTEXT_TOKENS = 65536

# The key/value cache is booked on the card in steps of this many positions:
# the prompt and one step before the first token, one step more each time
# the sequence reaches what is booked (CacheBooking). Until 2026-11-16 the
# cache of the whole window was booked before the first token: for Qwen 1.5
# 7B, whose 32 key/value heads in 32 layers keep 0.5 MiB per position, 32 GiB
# beside its weights, for a chat that fills a few thousand positions.
CACHE_STEP_TOKENS = 4096

# The weights of a model built for use are quantised as transformers
# reads them onto the card (_weight_plan): the linear layers of the language
# model, which carry nearly all of its parameters, in 4 bit, in groups of
# INT4_GROUP_SIZE weights with a scale and a zero point of their own, chosen
# by HQQ (torchao's tinygemm format; five bits per weight with the scales);
# those of a language model whose linear layers hold fewer than
# INT8_BELOW_LINEAR_PARAMS parameters in 8 bit,
# one scale per row. The embedding, the output layer, a vision or audio tower
# and its projector keep the checkpoint's precision. The GPU service ran
# the local models it held as GGUF files under llama.cpp until 2026-09-13,
# those up to 4 B parameters in Q8_0, the larger ones and the image readers
# in Q4_K_M; from the move to ComfyUI until 2026-11-21 every model was read
# in BF16, Qwen 1.5 7B with 14.4 GiB of weights on the card. A row of the
# table can name the bits instead ("bits_for_use", _comfy_llm.bits_for_use):
# the rows of the image readers Qwen 3 VL 2B, 4B and 8B name 4; llama.cpp
# held them in Q4_K_M.
#
# Measured on the CPU on 2026-11-21, on single layers of Qwen3 4B, Qwen 1.5
# 7B, Qwen3 8B and Llama 3.2 3B, the distance of the quantised weight from
# the published one relative to its norm: 7.6 to 7.8 % in 4 bit in groups of
# 32 (8.8 to 9.2 % in groups of 64, 9.8 to 10.4 % in groups of 128), 1.0 to
# 1.2 % in 8 bit.
INT4_GROUP_SIZE = 32
INT8_BELOW_LINEAR_PARAMS = 5_000_000_000

# The event a running generation publishes on ComfyUI's websocket, one per
# piece of text, to the client that queued the prompt. The DevServer's client
# reads it (my_app/services/comfyui_ws_client.py, on_event).
TOKEN_EVENT = "ai4artsed.llm.token"


def token_publisher(node_id: Optional[str]) -> Callable[[str], None]:
    """What publishes a piece of an answer on the websocket (TOKEN_EVENT)
    while the node `node_id` writes it: to the client of the prompt that is
    executing now."""
    # The prompt and the client the way ComfyUI's own progress hook learns
    # them (main.py, hijack_progress): the executing context first, the
    # server's record of the last prompt behind it.
    from comfy_execution.utils import get_executing_context
    from server import PromptServer
    server = PromptServer.instance
    context = get_executing_context()
    prompt_id = context.prompt_id if context is not None else server.last_prompt_id
    client_id = server.client_id

    def publish(piece: str) -> None:
        server.send_sync(TOKEN_EVENT,
                         {"prompt_id": prompt_id, "node": node_id, "text": piece},
                         client_id)

    return publish


def models_root() -> str:
    return os.path.join(folder_paths.models_dir, FOLDER_NAME)


def _register_folder() -> None:
    root = models_root()
    os.makedirs(root, exist_ok=True)
    folder_paths.add_model_folder_path(FOLDER_NAME, root, is_default=True)


_register_folder()


def installed_dirs() -> List[str]:
    """The folder names under models/llm that hold a whole snapshot, sorted.

    Whole is _snapshot.complete: config.json there, no huggingface_hub
    '.incomplete' part left, every shard the index names in place. Every
    registered path of the folder is searched, so an extra_model_paths.yaml
    entry for 'llm' counts too.
    """
    found = []
    for base in folder_paths.get_folder_paths(FOLDER_NAME):
        if not os.path.isdir(base):
            continue
        for name in sorted(os.listdir(base)):
            # A dot-folder is a download in flight (the DevServer's installer
            # stages under .incoming-<dir> and renames when whole).
            if name.startswith("."):
                continue
            if complete(os.path.join(base, name)) and name not in found:
                found.append(name)
    return found


def weights_path(dir_name: str) -> str:
    """The folder of a listed model, or an error naming what is there."""
    for base in folder_paths.get_folder_paths(FOLDER_NAME):
        d = os.path.join(base, dir_name)
        if os.path.isfile(os.path.join(d, "config.json")):
            return d
    raise FileNotFoundError(
        f"no model folder {dir_name!r} under {folder_paths.get_folder_paths(FOLDER_NAME)}; "
        f"installed: {installed_dirs()}")


# ---------------------------------------------------------------------------
# The module ComfyUI manages.

class TransformersModule(torch.nn.Module):
    """The transformers model, as the module ModelPatcher holds.

    ModelPatcher writes `device`, `model_lowvram` and its memory counters onto
    the module it manages, and a transformers model exposes `device` as a
    read-only property. This container has none of that: ComfyUI writes on the
    container, `.to()` moves the model inside it, and module_size counts the
    model's parameters through it.
    """

    def __init__(self, hf: torch.nn.Module):
        super().__init__()
        self.hf = hf

    def get_dtype(self):
        return self.hf.dtype


@dataclass
class Built:
    dir_name: str
    path: str
    patcher: Any
    module: TransformersModule
    processor: Any                      # AutoProcessor for a model with a vision tower
    tokenizer: Any
    config: Any
    vision: bool
    eos_ids: Tuple[int, ...] = ()       # the tokens a generation stops at (_stop_ids)
    eos_texts: Tuple[str, ...] = ()
    weight_bytes: int = 0               # what the weights take on the card
    weights: str = ""                   # how they are held there (WeightPlan.label)
    lock: threading.Lock = field(default_factory=threading.Lock)


# The built models, KEEP_BUILT at most, held the way every station of the
# package holds its models (_card.Registry).
_registry = _card.Registry("LLM", KEEP_BUILT)


def _kv_cache_bytes(config: Any, tokens: int) -> int:
    """The key/value cache of `tokens` positions, from the model's config.

    Two floats per position per head per layer, in the cache's dtype (bf16,
    two bytes, whichever precision the weights have). A model that mixes
    layers lists them under layer_types: a sliding-window layer keeps at
    most its window of positions (transformers' DynamicSlidingWindowLayer),
    and a layer of any other kind (linear attention) keeps a state that does
    not grow with the sequence and is left out. The text part of a
    vision-language config carries the numbers.
    """
    text = getattr(config, "text_config", None) or config
    n = int(getattr(text, "num_hidden_layers", 0) or 0)
    layer_types = list(getattr(text, "layer_types", None) or ["full_attention"] * n)
    # A config whose layers differ from one another (Gemma 4: 256-wide heads on
    # the sliding layers, 512-wide on the full ones) carries the numbers per
    # layer, and transformers refuses to answer the global attribute at all
    # (AmbiguousGlobalPerLayerAttributeError). Every layer is therefore read
    # on its own. transformers 5.17 gives every config a per_layer_config; on
    # a homogeneous one each layer's entry is the config itself, so the sum is
    # what the global numbers gave. The fallback to the config covers a
    # transformers without the attribute.
    per_layer = getattr(text, "per_layer_config", None)
    total = 0
    for i, kind in enumerate(layer_types):
        c = per_layer[i] if per_layer is not None else text
        if kind == "full_attention":
            positions = int(tokens)
        elif kind == "sliding_attention":
            window = getattr(c, "sliding_window", None) or getattr(text, "sliding_window", None)
            positions = min(int(tokens), int(window)) if window else int(tokens)
        else:
            continue
        total += _kv_width(c) * positions
    return 2 * total * 2


def _kv_width(c: Any) -> int:
    """Key/value heads times head width, for one layer's config."""
    kv_heads = int(getattr(c, "num_key_value_heads", None)
                   or getattr(c, "num_attention_heads", 0) or 0)
    head_dim = getattr(c, "head_dim", None)
    if not head_dim:
        heads = int(getattr(c, "num_attention_heads", 0) or 0)
        hidden = int(getattr(c, "hidden_size", 0) or 0)
        head_dim = hidden // heads if heads else 0
    return kv_heads * int(head_dim)


def _missing_requirements(path: str) -> List[str]:
    """Packages the checkpoint's loader needs that this venv lacks, by name.

    Checked before transformers is asked, so a missing package is reported as
    that rather than as whatever transformers raises three imports deep.
    """
    import importlib.util
    missing = []
    with open(os.path.join(path, "config.json")) as f:
        cfg = json.load(f)
    if (cfg.get("quantization_config") or {}).get("quant_method") == "fp8":
        if importlib.util.find_spec("accelerate") is None:
            missing.append("accelerate")
    # Mistral ships its own tokenizer file; a repository that also ships
    # tokenizer.json is read by transformers' own backend, and only one that
    # ships tekken.json alone needs mistral-common.
    if (os.path.isfile(os.path.join(path, "tekken.json"))
            and not os.path.isfile(os.path.join(path, "tokenizer.json"))):
        if importlib.util.find_spec("mistral_common") is None:
            missing.append("mistral-common")
    return missing


def _read_config(path: str):
    """The checkpoint's config, with an FP8 quantization block transformers
    can read. A checkpoint quantised for vLLM names the layers kept in full
    precision under 'ignored_layers'; transformers 5 knows only
    'modules_to_not_convert' and, handed the other key, would convert those
    layers (a vision tower's blocks, saved in bf16 without scales) to FP8
    with empty scales and answer nonsense on every picture. The key is
    renamed on the config object, which from_pretrained takes as it is.

    An entry of that list that names nothing in the checkpoint, is the
    beginning of module names that are there, and begins only quantised
    modules is dropped as well (_false_prefixes). Qwen ships the
    dense Qwen3.8-27B-FP8 with the exclusion list of an MoE sibling,
    `layers.N.mlp.gate` for every layer, and transformers matches an entry as
    an unanchored prefix (quantizers/quantizers_utils.py should_convert_module,
    `re.match(key, name)`): `mlp.gate` excluded `mlp.gate_proj`, which then
    stayed a bf16 Linear over FP8 bytes, its scales were reported UNEXPECTED
    for all 64 layers, and the model answered "革革革革" (Nebenbefund 113;
    measured 2026-09-21 under transformers 5.17.0 as before under 5.2.0).
    The check reads the checkpoint's tensor names; transformers matches the
    entries against the model's module names, after
    _normalize_modules_to_not_convert has passed them through the model's
    conversion mapping (quantizers/quantizer_finegrained_fp8.py), and for
    the checkpoints measured the two namings agree."""
    from transformers import AutoConfig
    config = AutoConfig.from_pretrained(path)
    qc = getattr(config, "quantization_config", None)
    if isinstance(qc, dict):
        if "ignored_layers" in qc and "modules_to_not_convert" not in qc:
            qc["modules_to_not_convert"] = list(qc.pop("ignored_layers"))
        if qc.get("modules_to_not_convert"):
            false = _false_prefixes(qc["modules_to_not_convert"], _tensor_names(path))
            if false:
                qc["modules_to_not_convert"] = [m for m in qc["modules_to_not_convert"] if m not in false]
                logger.info(f"[AI4ArtsEd LLM] {os.path.basename(path)}: {len(false)} entries of "
                            f"modules_to_not_convert name nothing in the checkpoint and are the "
                            f"beginning of names that are there; dropped (e.g. {sorted(false)[0]})")
    elif qc is not None:
        logger.warning(f"[AI4ArtsEd LLM] {os.path.basename(path)}: quantization_config is a "
                       f"{type(qc).__name__}; the renaming and the exclusion-list check read a dict "
                       f"and leave it as it is")
    return config


def _tensor_names(path: str) -> List[str]:
    """Every tensor name the snapshot's safetensors carry: the index's map
    where there is one and names something, else the header of each
    safetensors file at the root. A file whose header cannot be read (a
    git-lfs pointer, a part of a download, a file of another format under
    the suffix) is named in the log and left out: the list is a hint for
    _false_prefixes, and the names of a file left out are unknown to that
    check."""
    index = os.path.join(path, "model.safetensors.index.json")
    if os.path.isfile(index):
        with open(index) as f:
            names = list(json.load(f).get("weight_map", {}))
        if names:
            return names
    names = []
    for f in sorted(os.listdir(path)):
        if not f.endswith(".safetensors"):
            continue
        file = os.path.join(path, f)
        try:
            with open(file, "rb") as fh:
                n = struct.unpack("<Q", fh.read(8))[0]
                if n > 2**30:
                    raise ValueError(f"header length {n}: not a safetensors file")
                header = json.loads(fh.read(n))
        except (OSError, ValueError, struct.error) as e:
            logger.warning(f"[AI4ArtsEd LLM] {file}: header not read ({e}); its tensor names "
                           f"are unknown to the exclusion-list check")
            continue
        names.extend(k for k in header if k != "__metadata__")
    return names


def _false_prefixes(entries: List[str], tensor_names: List[str]) -> Set[str]:
    """The entries of an exclusion list that name no module and no tensor of
    the checkpoint, are the beginning of module names that are there
    (`mlp.gate` before `mlp.gate_proj`), and begin only modules the
    checkpoint quantised (a weight scale saved beside the weight):
    transformers matches such an entry as a prefix and would keep those
    modules out of the conversion their bytes need. An entry that names a
    module or a subtree (with or without a trailing dot), a tensor, a suffix
    or a regex is left alone; so is a stem that begins a module saved
    without a scale (`in_proj` before an `in_proj_qkvz` in bf16), which the
    list is keeping out of the conversion on purpose."""
    modules: Set[str] = set()
    for name in tensor_names:
        parts = name.split(".")
        for i in range(1, len(parts)):
            modules.add(".".join(parts[:i]))
    tensors = set(tensor_names)
    scaled = {name.rsplit(".", 1)[0] for name in tensor_names
              if name.endswith((".weight_scale_inv", ".weight_scale"))}
    out: Set[str] = set()
    for entry in entries:
        core = entry.rstrip(".")
        if not core or core in modules or core in tensors:
            continue
        begun = [m for m in modules if m.startswith(core) and m[len(core)] != "."]
        if begun and all(m in scaled for m in begun):
            out.add(entry)
    return out


def _softcapped(config) -> bool:
    """Whether the config, or the text config inside a vision model's, caps
    its attention logits (attn_logit_softcapping)."""
    for c in (config, getattr(config, "text_config", None)):
        if getattr(c, "attn_logit_softcapping", None) is not None:
            return True
    return False


@dataclass
class WeightPlan:
    """How one build holds its weights on the card (_weight_plan)."""
    label: str                          # "as published", "int4" or "int8", for the log
    quantization_config: Any            # transformers' TorchAoConfig; None reads the weights as published
    card_bytes: int                     # what the weights take on the card
    working_bytes: int = 0              # beside them while they are read: the quantisation of one layer
    quantised: int = 0                  # the linear layers quantised
    staging: Dict[str, str] = field(default_factory=dict)   # a quantised read: every top-level module in RAM (_build)


def _ceil(n: int, m: int) -> int:
    return -(-int(n) // m) * m


def _weight_plan(config: Any, vision: bool, file_bytes: int, as_published: bool,
                 bits: Optional[int] = None) -> WeightPlan:
    """How the build holds the weights, planned on the model's skeleton.

    As published: what the checkpoint holds, the bytes of its files; so is a
    checkpoint the maker quantised (an FP8 repository), which carries its own
    quantization_config. Otherwise the model is built on the meta device,
    which allocates nothing, and every linear layer of its language model
    (get_decoder) is planned in the bits the model's row in the table names
    (bits, from _comfy_llm.bits_for_use); where it names none, in 4 bit, or
    in 8 bit when those layers hold fewer than INT8_BELOW_LINEAR_PARAMS
    parameters; a layer whose input
    width is not a multiple of INT4_GROUP_SIZE stays as it is under 4 bit,
    as torchao leaves it. Every other linear layer -- the output layer, the
    vision and audio towers, their projectors -- is named to transformers as
    a module not to convert, each name escaped and closed at a dot or at its
    end: transformers matches the entries as regular expressions from the
    start of a name, and an open `mlp.gate` would also keep `mlp.gate_proj`.
    The bytes on the card are counted per layer from the formats: the 4-bit
    weight is packed from its rows padded to a multiple of 8 and its columns
    to a multiple of 1024 (int4_tile_packed_to_4d_tensor.py from_hp), half a
    byte each, with a BF16 scale and zero point per group; the 8-bit weight
    is a byte each with a BF16 scale and an int64 zero point per row;
    everything else counts as the BF16 skeleton holds it.

    The scales come from HQQ in 4 bit and from version 1 of torchao's 8-bit
    weight. Version 2 (Int8Tensor), and the min-max choice tinygemm makes
    for 4 bit, take the smallest step BF16 can tell from 1, 2^-7, as the
    floor of the scale (quant_primitives.py, eps = finfo(input.dtype).eps).
    In 8 bit the floor binds on every row whose largest weight lies below
    about 1 (127 steps of 2^-7); the rows measured have their largest weight
    between 0.05 and 0.1. Measured on the same layers as INT4_GROUP_SIZE: 10 to 19 % distance
    in 8 bit with version 2, 11 to 19 % in 4 bit with min-max.

    working_bytes is what the read of the largest layer takes beside the
    weights, per weight, counted from torchao's steps on a CUDA card. In 4
    bit, 28 bytes of the padded layer: the BF16 read and its padded copy, 4;
    HQQ's float32 copy, 4; the float16 tensors of its loop and the
    temporaries of _shrink_lp_op, up to 20 at once
    (quant_primitives.py _choose_qparams_and_quantize_affine_hqq,
    optimize_weights_proximal_legacy). In 8 bit, 8 bytes: the BF16 read and
    two BF16 temporaries of the rounding (_quantize_affine_no_dtype_cast),
    6, and the int8 result.
    """
    if as_published or getattr(config, "quantization_config", None) is not None:
        return WeightPlan("as published", None, file_bytes)
    import copy
    import re
    from transformers import AutoModelForCausalLM, AutoModelForImageTextToText, TorchAoConfig

    cls = AutoModelForImageTextToText if vision else AutoModelForCausalLM
    with torch.device("meta"):
        skeleton = cls.from_config(copy.deepcopy(config), dtype=torch.bfloat16)
    decoder = skeleton.get_decoder()
    if decoder is None or (vision and decoder is skeleton):
        raise RuntimeError(
            f"{type(skeleton).__name__} names no language model apart from its other parts "
            f"(get_decoder); its linear layers cannot be planned for quantisation")
    inside = None if decoder is skeleton else {id(m) for m in decoder.modules()}
    output = skeleton.get_output_embeddings()
    linears = [(n, m) for n, m in skeleton.named_modules() if isinstance(m, torch.nn.Linear)]

    def language(m: torch.nn.Module) -> bool:
        return m is not output and (inside is None or id(m) in inside)

    if bits is None:
        int4 = sum(m.weight.numel() for _, m in linears if language(m)) >= INT8_BELOW_LINEAR_PARAMS
    else:
        int4 = bits == 4
    chosen = {n for n, m in linears
              if language(m) and (not int4 or m.in_features % INT4_GROUP_SIZE == 0)}
    card = largest = 0
    planned = set()
    for n, m in linears:
        if n not in chosen:
            continue
        rows, cols = m.weight.shape
        if int4:
            rows, cols = _ceil(rows, 8), _ceil(cols, 1024)
            card += rows * cols // 2 + (cols // INT4_GROUP_SIZE) * rows * 2 * 2
        else:
            card += rows * cols + rows * (2 + 8)
        largest = max(largest, rows * cols)
        planned.add(id(m.weight))
    seen = set()
    for t in list(skeleton.parameters()) + list(skeleton.buffers()):
        if id(t) not in planned and id(t) not in seen:
            seen.add(id(t))
            card += t.numel() * t.element_size()
    keep = [re.escape(n) + r"(?=\.|$)" for n, _ in linears if n not in chosen]
    if int4:
        from torchao.quantization import Int4WeightOnlyConfig
        from torchao.quantization.quantize_.workflows import Int4ChooseQParamsAlgorithm, Int4PackingFormat
        quant = Int4WeightOnlyConfig(group_size=INT4_GROUP_SIZE,
                                     int4_packing_format=Int4PackingFormat.TILE_PACKED_TO_4D,
                                     int4_choose_qparams_algorithm=Int4ChooseQParamsAlgorithm.HQQ,
                                     set_inductor_config=False)
        working = largest * 28
    else:
        from torchao.quantization import Int8WeightOnlyConfig
        quant = Int8WeightOnlyConfig(version=1, set_inductor_config=False)
        working = largest * 8
    # set_inductor_config=False: torchao would otherwise set torch._inductor's
    # options for the whole ComfyUI process.
    return WeightPlan("int4" if int4 else "int8",
                      TorchAoConfig(quant_type=quant, modules_to_not_convert=keep),
                      card, working, len(chosen),
                      {name: "cpu" for name, _ in skeleton.named_children()})


def _quantised_linears(hf: torch.nn.Module) -> int:
    """The linear layers whose weight torchao replaced by its quantised form."""
    from torch.utils._python_dispatch import is_traceable_wrapper_subclass
    return sum(1 for m in hf.modules()
               if isinstance(m, torch.nn.Linear) and is_traceable_wrapper_subclass(m.weight))


class _LoadReport(logging.Handler):
    """What transformers logs while it reads a model (_load_report)."""

    def __init__(self):
        super().__init__(logging.WARNING)
        self.messages: List[str] = []

    def emit(self, record: logging.LogRecord) -> None:
        self.messages.append(record.getMessage())


@contextlib.contextmanager
def _load_report():
    """The warnings transformers logs during a read, as text. transformers
    5 catches an exception raised while it converts a tensor -- torchao
    running out of memory on the card among them --, writes it into its
    load report, skips the tensor and reads on (core_model_loading.py
    log_conversion_errors, SkipParameters); after the read it logs the
    report as a warning and raises a RuntimeError that names none of the
    errors (utils/loading_report.py log_state_dict_report), and the loading
    info from_pretrained returns leaves them out (LoadStateDictInfo.to_dict).
    The report is the one place the cause stands.

    A transformers logger set above WARNING (TRANSFORMERS_VERBOSITY=error)
    keeps its warnings from the report: its level is held down to WARNING
    for the read and restored to what the library carried after it."""
    handler = _LoadReport()
    library = logging.getLogger("transformers")
    level = library.level
    quiet = library.getEffectiveLevel() > logging.WARNING
    if quiet:
        library.setLevel(logging.WARNING)
    library.addHandler(handler)
    try:
        yield handler.messages
    finally:
        library.removeHandler(handler)
        if quiet:
            library.setLevel(level)


def _conversion_errors(texts: List[str]) -> List[str]:
    """The tensors a load report names as not converted, each with its
    cause: the line above "Error: <op> on tensors destined for <key>. ..."
    is the exception's message (core_model_loading.py log_conversion_errors)."""
    found = []
    for text in texts:
        lines = [line.strip() for line in str(text).splitlines()]
        for i, line in enumerate(lines):
            if line.startswith("Error:") and " destined for " in line:
                key = line.split(" destined for ", 1)[1].split(". Ckpt contains", 1)[0]
                cause = next((before for before in reversed(lines[:i]) if before), "")
                found.append(f"{key}: {cause}" if cause else key)
    return found


def _ran_out(texts: List[str]) -> bool:
    """Whether the card ran out of memory, in the words of CUDA's allocator
    ("CUDA out of memory. Tried to allocate ...")."""
    return any("out of memory" in str(text).lower() for text in texts)


def _not_as_planned(dir_name: str, plan: "WeightPlan", quantised: Optional[int],
                    errors: List[str], oom: bool) -> str:
    """The refusal of a build whose weights are not held as planned. It
    opens with the words the DevServer's router reads a card fault by
    (backend_router._is_card_fault: "out of memory") when the card ran out
    during the read, as _card._no_room does, so that the run is answered as
    a full card and not retried on a fallback chunk."""
    head = (f"out of memory on the card while {dir_name} was read" if oom
            else f"{dir_name} was not read as planned")
    if quantised is None:
        held = f"{plan.quantised} linear layers were planned for {plan.label}"
    else:
        held = f"{quantised} of the {plan.quantised} linear layers planned for {plan.label} are quantised"
    said = ""
    if errors:
        shown = "; ".join(errors[:3]) + (f"; and {len(errors) - 3} more" if len(errors) > 3 else "")
        said = f"; transformers could not convert {len(errors)} tensors: {shown}"
    return f"{head}: {held}{said}. The build is refused and what it read is let go"


def _trim_the_pool(device: torch.device) -> None:
    """Give the card back what nothing holds any more: a collection for what
    a cycle keeps (a traceback's frames, a model's references to itself),
    the card's queue drained, and the allocator's cache emptied
    (soft_empty_cache), which under cudaMallocAsync trims the pool to the
    segments live tensors still occupy."""
    gc.collect()
    if device.type == "cuda":
        torch.cuda.synchronize(device)
    comfy.model_management.soft_empty_cache()


def _pool(device: torch.device) -> str:
    """The card's pool as the log names it: what the allocator holds, and
    what tensors occupy of it."""
    return (f"{torch.cuda.memory_reserved(device) / 2**30:.2f} GB reserved for "
            f"{torch.cuda.memory_allocated(device) / 2**30:.2f} GB of tensors")


def _build(dir_name: str, as_published: bool, bits: Optional[int] = None) -> Built:
    """Read the snapshot onto the card and wrap it for ComfyUI.

    The processor and the tokenizer are read before the weights, so a
    build that fails there has taken nothing off the card and read
    nothing onto it. The room is made first (_card.room_for: what ComfyUI
    can take off the card leaves it, and the build is refused by name
    when the card still lacks the room). Weights read as published go
    straight onto the card,
    one tensor at a time (device_map; core_model_loading.py
    _materialize_copy slices a tensor out of the safetensors file and moves
    it, so what RAM holds at any moment is the few tensors in transit, a
    pool of four workers, and the file's pages stay in the kernel's cache
    for the next read; modeling_utils.py caching_allocator_warmup reserves
    the model's bytes on the card before the read, and
    quantizers/quantizer_finegrained_fp8.py keeps FP8 weights as FP8 on a
    card of compute capability 8.9 or more, below that it dequantises them
    to bf16, twice the bytes).

    Unless the weights are asked for as published, transformers hands each
    tensor the plan quantises to torchao as it is read (integrations/
    torchao.py TorchAoQuantize), so the model is never on the card whole in
    BF16 (_weight_plan) -- and on a CUDA card it is read into RAM, not onto
    the card. Under cudaMallocAsync, the allocator ComfyUI selects, the
    quantisation of a layer allocates its working tensors (HQQ's, 1.2 to
    2.3 GB at a time) between the quantised weights the layers before it
    left behind (24 to 43 MB) and the norms (10 KB), and a 32 MiB segment of
    the pool that keeps one of those is not given back by empty_cache:
    UCD-658 measured the pool after a 4-bit build read onto the card 49 %
    larger than its tensors, after an 8-bit build 37 %, and ComfyUI counts
    that dead room as free (_card._usable_free_memory). So the read names
    every top-level module to the CPU (WeightPlan.staging), and transformers
    quantises each layer on the card and moves the result into RAM
    (TorchAoQuantize._quantize with offload_to_cpu, which
    quantizers/quantizer_torchao.py validate_environment sets for a device
    map of more than one entry with the CPU among them). After the read no
    weight of the model is on the card; the pool is trimmed
    (_trim_the_pool), and the model goes onto the card in one move, its
    tensors placed one after another. UCD-658 measured the dead room after
    such a build at 0.6 % (18 MB). The quantised weights stand in RAM until
    that move, plan.card_bytes, which RAM and swap have to hold
    (_card.ram_for). The read and the move run outside inference mode:
    ComfyUI runs every node inside it, and there Module.to cannot move a
    torchao tensor from one device to another (_card._release_wrapped_tensors;
    checked on torch 2.12 with torchao 0.15 for the 4-bit and the 8-bit
    tensor). The model's tensors are then ordinary tensors, which inference
    mode reads and _card.GoneWhenTakenOff releases under it.

    A build that does not hold its weights as planned is refused by name
    (_not_as_planned), after what it read is let go (_trim_the_pool), with
    "out of memory" first when the card ran out: transformers 5 skips a
    tensor it cannot convert, reads on, and raises after the read without
    the cause (_load_report), and a read that ends without an error but
    quantised other linear layers than planned holds more or less than was
    made room for -- the count checked only where the build quantises on
    the fly, for a checkpoint its maker quantised (plan.quantization_config
    is None) may hold torchao's wrapper subclasses where the plan planned
    none and is read as it is. Everything between the read and the
    announcement runs under one release guard: until ComfyUI is told of
    them the weights sit on the card unregistered and would stay pinned on
    a held error (ComfyUI collects only what it knows of), so a build that
    fails in between lets go of what it read before its error is raised
    on, and after the announcement nothing fails before the model is
    returned. Then the model is announced to ComfyUI as loaded
    (_card.announce_on_card), with what its weights take on the card counted
    from the tensors that hold them (_card.module_bytes): ComfyUI's own count
    reads each tensor's shape and dtype, and a quantised weight reports
    those of the BF16 weight it replaces. So ComfyUI takes it off the card
    like any other when a diffusion model needs the room, and counts what
    that frees.

    bits: what the model's row in the table names for a build for use
    (get_built reads it); None decides by size (_weight_plan)."""
    from transformers import AutoModelForCausalLM, AutoModelForImageTextToText, AutoProcessor, AutoTokenizer

    path = weights_path(dir_name)
    missing = _missing_requirements(path)
    if missing:
        raise RuntimeError(
            f"{dir_name} needs {', '.join(missing)} in ComfyUI's venv "
            f"(pip install {' '.join(missing)})")

    config = _read_config(path)
    vision = getattr(config, "vision_config", None) is not None
    file_bytes = _weight_bytes(path)
    plan = _weight_plan(config, vision, file_bytes, as_published, bits)
    device = comfy.model_management.get_torch_device()
    cuda = device.type == "cuda"
    staged = cuda and plan.quantization_config is not None
    logger.info(f"[AI4ArtsEd LLM] Building {dir_name} ({config.model_type}, vision={vision}, "
                f"{file_bytes / 2**30:.1f} GB on disk; weights {plan.label}, "
                f"{plan.card_bytes / 2**30:.1f} GB on the card) from {path} onto {device}")
    # Read before the weights: a build that fails here has taken nothing
    # off the card and read nothing onto it.
    if vision:
        processor = AutoProcessor.from_pretrained(path)
        tokenizer = processor.tokenizer
    else:
        processor = None
        tokenizer = AutoTokenizer.from_pretrained(path)
    _card.room_for(plan.card_bytes, plan.working_bytes, dir_name)

    load_kwargs = dict(config=config, dtype=torch.bfloat16, device_map={"": str(device)},
                       output_loading_info=True)
    if plan.quantization_config is not None:
        load_kwargs["quantization_config"] = plan.quantization_config
    if staged:
        if len(plan.staging) < 2:
            raise RuntimeError(
                f"{dir_name} names fewer than two top-level modules ({', '.join(plan.staging)}): "
                f"transformers keeps what it quantises on the card in RAM only under a device map "
                f"of more than one entry")
        _card.ram_for(plan.card_bytes, dir_name)
        load_kwargs["device_map"] = dict(plan.staging)
    if cuda:
        before = torch.cuda.memory_allocated(device)
        torch.cuda.reset_peak_memory_stats(device)
    if _softcapped(config):
        # transformers picks its sdpa attention where none is asked for, and
        # that one (integrations/sdpa_attention.py) takes no softcap: a model
        # whose config caps its attention logits would run without the cap
        # it was trained with. The eager attention applies it; the GPU
        # service's text backend ran every model of the Text Lab eager.
        load_kwargs["attn_implementation"] = "eager"
    cls = AutoModelForImageTextToText if vision else AutoModelForCausalLM
    # torchao quantises on torch's current accelerator (integrations/
    # torchao.py TorchAoQuantize._quantize,
    # torch.accelerator.current_accelerator()) and its int4 tile-packed
    # format asks the capability of that device without an index
    # (Int4TilePackedTo4dTensor.from_hp): a read onto a CUDA card runs
    # under ComfyUI's own device context, which sets torch's current
    # device to the card and restores it after
    # (comfy.model_management.cuda_device_context). Where ComfyUI, or a
    # test stub, has none, the read runs as before.
    context = (comfy.model_management.cuda_device_context(device)
               if cuda and hasattr(comfy.model_management, "cuda_device_context")
               else contextlib.nullcontext())
    with _load_report() as report:
        try:
            if staged:
                with context, torch.inference_mode(False), torch.no_grad():
                    hf, loading_info = cls.from_pretrained(path, **load_kwargs)
            else:
                with context:
                    hf, loading_info = cls.from_pretrained(path, **load_kwargs)
        except Exception as e:
            # The model transformers read lives on in the frames of the
            # traceback; cleared, the collection gives its tensors back.
            traceback.clear_frames(e.__traceback__)
            _trim_the_pool(device)
            errors = _conversion_errors(report)
            if not (errors or _ran_out(report)):
                raise
            raise RuntimeError(_not_as_planned(dir_name, plan, None, errors, _ran_out(report))) from e
    try:
        recorded = dict(loading_info.get("conversion_errors") or {})
        quantised = _quantised_linears(hf)
        # The layer count is checked where the build quantises on the fly:
        # a checkpoint its maker quantised (plan.quantization_config is
        # None) may hold torchao's wrapper subclasses where the plan
        # planned none, and is read as it is.
        if recorded or (plan.quantization_config is not None and quantised != plan.quantised):
            texts = report + [str(v) for v in recorded.values()]
            errors = _conversion_errors(texts) or sorted(recorded)
            raise RuntimeError(_not_as_planned(dir_name, plan, quantised, errors, _ran_out(texts)))

        read = ""
        if staged:
            peak = torch.cuda.max_memory_allocated(device) - before
            _trim_the_pool(device)
            trimmed = _pool(device)
            with torch.inference_mode(False), torch.no_grad():
                hf.to(device)
            read = (f"; read into RAM and quantised on the card one layer at a time, "
                    f"{peak / 2**30:.2f} GB on the card at the peak of the read "
                    f"({plan.working_bytes / 2**30:.2f} GB were reserved beside the weights); "
                    f"the card's pool: {trimmed} after the read, {_pool(device)} with the weights on it")
        elif cuda:
            read = (f"; the read took {(torch.cuda.max_memory_allocated(device) - before) / 2**30:.2f} GB "
                    f"at its peak, {plan.working_bytes / 2**30:.2f} GB were reserved beside the weights")
        hf.eval()
        module = TransformersModule(hf)
        card_bytes = _card.module_bytes(module)
        logger.info(f"[AI4ArtsEd LLM] Built {dir_name}: weights {plan.label}, "
                    f"{card_bytes / 2**30:.2f} GB on the card, {quantised} linear layers quantised{read}")
        eos_ids = _stop_ids(getattr(hf.generation_config, "eos_token_id", None), tokenizer.eos_token_id)
        eos_texts = tuple(tokenizer.decode([i]) for i in eos_ids)
        patcher = _card.wrap(module, size=card_bytes)
        _card.announce_on_card(patcher)
    except Exception as e:
        # The weights sit on the card unregistered until the announcement;
        # a build that fails in between gives them back -- the frames of the
        # traceback cleared (what they hold of the read is collected while
        # the caller holds the error), the wrapped tensors released, the
        # pool trimmed -- before its error is raised on.
        traceback.clear_frames(e.__traceback__)
        _card._release_wrapped_tensors(hf)
        del hf
        _trim_the_pool(device)
        raise
    return Built(dir_name=dir_name, path=path, patcher=patcher, module=module,
                 processor=processor, tokenizer=tokenizer, config=config,
                 vision=vision, eos_ids=eos_ids, eos_texts=eos_texts, weight_bytes=card_bytes,
                 weights=plan.label)


def _stop_ids(generation_eos: Any, tokenizer_eos: Optional[int]) -> Tuple[int, ...]:
    """The tokens a generation stops at: what the generation config names,
    and the tokenizer's own end-of-turn token beside it.

    A checkpoint without a generation_config.json (Qwen 3.5 4B and 9B) gets
    one derived from its config.json, and that names <|endoftext|> alone;
    the model ends its turn with <|im_end|>, which the tokenizer names as
    its eos token and nothing stopped at. Measured 16.09.2026 with the 9B on
    the chat route: the answer carried the tag ("... Grün.<|im_end|>\\n") and
    the model wrote on until <|endoftext|>. The union is handed to generate as its
    eos_token_id, and the same ids, decoded, are what the answer is stripped
    of (_strip_eos)."""
    ids = generation_eos
    if ids is None:
        ids = []
    elif isinstance(ids, int):
        ids = [ids]
    out = [int(i) for i in ids if i is not None]
    if tokenizer_eos is not None and int(tokenizer_eos) not in out:
        out.append(int(tokenizer_eos))
    return tuple(out)


def _weight_bytes(path: str) -> int:
    """The bytes of the safetensors files the snapshot loads: the shards its
    index names, wherever the index puts them, else the files at its root --
    the same set _snapshot.complete requires."""
    index = os.path.join(path, "model.safetensors.index.json")
    if os.path.isfile(index):
        with open(index) as f:
            shards = set(json.load(f).get("weight_map", {}).values())
        return sum(os.path.getsize(os.path.join(path, s)) for s in shards)
    return sum(os.path.getsize(os.path.join(path, f)) for f in os.listdir(path)
               if f.endswith(".safetensors"))



def get_built(dir_name: str, *, as_published: bool) -> Built:
    """The built model, built on first use (_build) and gone when ComfyUI
    takes it off the card. Before a build, the oldest built models are
    dropped while KEEP_BUILT already stand (_card.Registry). The registry
    is told of no read into RAM (its last argument, 0): a build of the
    weights as published reads nothing into RAM whole, and a quantised
    build, which holds its weights in RAM until they go onto the card,
    asks _card.ram_for itself once its plan names the bytes (_build).

    as_published: the weights as the checkpoint holds them, for a reading
    that measures the model or speaks a verdict; otherwise quantised for use
    (_weight_plan). Every caller says which. The two are two builds under
    two keys, the quantised one named `<dir>|quantised`, or `<dir>|4 bit`
    and `<dir>|8 bit` where the model's row in the table names the bits
    (_comfy_llm.bits_for_use). The row is asked on every call for use, so
    that a row changed while ComfyUI runs takes effect at the next call, as
    a changed "comfy_weights" does. A checkpoint its maker quantised is read
    as it is either way and is one build, under `<dir>`
    (_quantised_by_its_maker)."""
    published = as_published or _quantised_by_its_maker(dir_name)
    bits = None
    if not published:
        from . import _comfy_llm
        bits = _comfy_llm.bits_for_use(dir_name)
    if published:
        key = dir_name
    elif bits is None:
        key = f"{dir_name}|quantised"
    else:
        key = f"{dir_name}|{bits} bit"
    return _registry.get(key, lambda _key: _build(dir_name, published, bits), 0)


def _quantised_by_its_maker(dir_name: str) -> bool:
    """Whether the checkpoint's config carries a quantization_config (an FP8
    repository), which _weight_plan reads as it is."""
    with open(os.path.join(weights_path(dir_name), "config.json"), encoding="utf-8") as f:
        return "quantization_config" in json.load(f)


# ---------------------------------------------------------------------------
# One generation.

def _pil_images(images: Optional[List[Any]]) -> List[Any]:
    """PIL images from what a caller hands over: PIL images as they are, base64
    strings decoded, ComfyUI IMAGE tensors (B,H,W,C in 0..1) split per item."""
    import base64
    import io
    from PIL import Image

    out = []
    for img in images or []:
        if isinstance(img, Image.Image):
            out.append(img.convert("RGB"))
        elif isinstance(img, str):
            raw = base64.b64decode(img.split(",", 1)[1] if img.startswith("data:") else img)
            out.append(Image.open(io.BytesIO(raw)).convert("RGB"))
        elif isinstance(img, torch.Tensor):
            t = img if img.dim() == 4 else img.unsqueeze(0)
            for one in t:
                arr = (one.detach().cpu().clamp(0, 1).numpy() * 255).round().astype("uint8")
                out.append(Image.fromarray(arr).convert("RGB"))
        else:
            raise TypeError(f"image of type {type(img).__name__} cannot be read")
    return out


def _with_images(messages: List[dict], pils: List[Any]) -> List[dict]:
    """The messages in the form apply_chat_template reads, the pictures placed
    in the first user turn ahead of its text -- the placement the platform's
    callers were written against (gpu_service llm_backend, _build_messages_with_images)."""
    out = []
    placed = not pils
    for m in messages:
        role = m.get("role", "user")
        content = m.get("content", "")
        if isinstance(content, str):
            parts = [{"type": "text", "text": content}]
        else:
            parts = list(content)
        if role == "user" and not placed:
            parts = [{"type": "image", "image": p} for p in pils] + parts
            placed = True
        out.append({"role": role, "content": parts})
    if not placed:
        out.append({"role": "user", "content": [{"type": "image", "image": p} for p in pils]})
    return out


class _Stop(StoppingCriteria):
    """A stopping criterion transformers asks after every token: the
    repetition guard fired, or ComfyUI was told to interrupt."""

    def __init__(self, prompt_len: int):
        super().__init__()
        self.prompt_len = prompt_len
        self.generated = 0
        self.repetition = threading.Event()
        self.interrupted = False

    def __call__(self, input_ids, scores, **kwargs):
        self.generated = int(input_ids.shape[1]) - self.prompt_len
        if comfy.model_management.processing_interrupted():
            self.interrupted = True
        done = self.interrupted or self.repetition.is_set()
        return torch.full((input_ids.shape[0],), done, dtype=torch.bool, device=input_ids.device)


class CacheBooking(StoppingCriteria):
    """The card booked for the key/value cache as the generation fills it.

    The caller books the prompt, the first CACHE_STEP_TOKENS and the pass
    over the prompt with the weights (first_reserve). transformers asks
    this criterion after every token; when the sequence reaches what is
    booked, one step more is asked of ComfyUI the way the first was
    (_card.room_for, the model's own load kept): other models are taken
    off the card for it. When the card has no room for the step after
    every other model left, the run ends at the next token with the card's
    sentence ("out of memory on the card ...") and the number of tokens
    the answer had; the token the refusal came at may have ended the
    answer, which then stands whole. The criterion never returns True.
    No booking reaches past `window`, the positions the run may fill.

    This holds for a cache that grows with the sequence. The callers ask
    for one (cache_implementation="dynamic"): a static cache is allocated
    for the whole window at the first token, past the booking.

    `held` is what was put on the card (a Built, or a station's holder; its
    patcher is the load kept). `offset` is what the sequence the criterion
    is handed leaves out of the positions in the cache: 0 where generate
    hands back the prompt with the answer, the prompt where it hands back
    the answer alone (MiDashengLM, _media_reading.describe_audio)."""

    def __init__(self, held: Any, config: Any, prompt_len: int, window: int, name: str,
                 offset: int = 0):
        super().__init__()
        self.held, self.config, self.name, self.offset = held, config, name, int(offset)
        self.prompt_len, self.window = int(prompt_len), int(window)
        self.booked = min(self.prompt_len + CACHE_STEP_TOKENS, self.window)
        self.refused: Optional[BaseException] = None

    def first_reserve(self) -> int:
        """The cache of the prompt and the first step, and the working
        memory of the pass over the prompt, for the load. The latter is the
        figure measured for ComfyUI's own implementation
        (_comfy_llm.PREFILL_BYTES_PER_TOKEN_AND_WIDTH); transformers' pass
        was not measured. A picture's tokens are prompt tokens here."""
        from ._comfy_llm import PREFILL_BYTES_PER_TOKEN_AND_WIDTH
        text = getattr(self.config, "text_config", None) or self.config
        width = int(getattr(text, "hidden_size", 0) or 0)
        return (_kv_cache_bytes(self.config, self.booked)
                + self.prompt_len * width * PREFILL_BYTES_PER_TOKEN_AND_WIDTH)

    def __call__(self, input_ids, scores, **kwargs):
        positions = self.offset + int(input_ids.shape[1])
        if self.refused is not None:
            raise RuntimeError(f"{self.refused}; the answer broke off after "
                               f"{positions - self.prompt_len} tokens") from self.refused
        if self.booked <= positions < self.window:
            further = min(self.booked + CACHE_STEP_TOKENS, self.window)
            step = _kv_cache_bytes(self.config, further) - _kv_cache_bytes(self.config, self.booked)
            mm = comfy.model_management
            ours = [lm for lm in mm.current_loaded_models if lm.model is self.held.patcher]
            try:
                _card.room_for(0, step, self.name, keep=ours)
            except RuntimeError as refusal:
                self.refused = refusal
            else:
                self.booked = further
        return torch.zeros((input_ids.shape[0],), dtype=torch.bool, device=input_ids.device)


class _Finite(LogitsProcessor):
    """Ends the run before a token is taken from scores none can be taken from.

    On 15.09.2026 the 27B FP8 image reader, built by transformers 5.2.0 with
    all 64 gate_proj scales left UNEXPECTED by the loader (Nebenbefund 113),
    answered a picture with scores torch.multinomial refused: its check on
    the device asserted, and after a device-side assert every later CUDA
    call throws. ComfyUI caught the Python exception; three seconds later
    the poisoned context threw in C++ where nothing catches, and the process
    ended -- 2 min 48 s under its core dump until the unit was back, every
    run through ComfyUI with it. The check here reads the scores on the
    host (one small sync per token, next to the two the sampling loop
    already makes) and ends the run in Python, with the cause in the
    sentence. Any other device-side assert still ends the process the same
    way; this covers the one that happened.

    What multinomial refuses is a nan, a +inf, or a row without a finite
    value. A -inf among finite scores is how transformers' own processors
    mask a token (no-repeat n-grams, minimum length, suppressed tokens --
    switched on by a model's generation_config.json and run ahead of this
    one), and softmax turns it into a plain zero, so it passes. A mis-read
    model whose garbage stays finite passes as well; whether a model was
    read whole is a question for the load report.
    """

    def __init__(self, dir_name: str, prompt_len: int):
        self.dir_name = dir_name
        self.prompt_len = prompt_len

    def __call__(self, input_ids, scores):
        bad = (torch.isnan(scores).any() | torch.isposinf(scores).any()
               | (~torch.isfinite(scores).any(dim=-1)).any())
        if bool(bad):
            generated = int(input_ids.shape[1]) - self.prompt_len
            raise RuntimeError(
                f"{self.dir_name} produced scores no token can be taken from (nan, +inf, or a row "
                f"without a finite value) after {generated} generated tokens; the run ends before "
                f"one is taken. Look for a LOAD REPORT for {self.dir_name} in ComfyUI's log first: "
                f"the loader prints one only when it left checkpoint keys UNEXPECTED or MISSING, "
                f"and those weights were not loaded")
        return scores


class _Presence(LogitsProcessor):
    """The presence penalty of a maker's sampling set (_comfy_llm.
    maker_sampling) on the transformers way, which has none of its own: a
    token the answer has written at least once loses `penalty` from its
    score, as ComfyUI applies it (comfy/text_encoders/llama.py,
    apply_penalty). The prompt's tokens are not counted; ComfyUI's mask
    starts empty as well."""

    def __init__(self, prompt_len: int, penalty: float):
        self.prompt_len = prompt_len
        self.penalty = penalty

    def __call__(self, input_ids, scores):
        written = input_ids[:, self.prompt_len:]
        if written.shape[1] == 0:
            return scores
        seen = torch.zeros_like(scores, dtype=torch.bool)
        seen.scatter_(1, written.to(scores.device), True)
        return torch.where(seen, scores - self.penalty, scores)


class _Spoken:
    """The pieces of an answer outside its think block, for the stream.

    A reasoning model thinks between <think> and </think>; both are added
    tokens and reach a piece whole. What stands between them is held back,
    what stands outside is handed on as it comes, so a reader following the
    stream sees the answer and never the tags. Whether the block is already
    open when the first piece arrives is the caller's to say: the chat
    templates of Qwen 3.5 and 3.8 end the prompt with the opener, so the
    model's own text begins inside the block and carries only the closer.
    The whole answer is partitioned the same way at the end (generate).
    What the last piece held back stands in `held`, for the repetition
    guard, which counts the block apart from the answer.

    Gemma 4 marks its block with other tags: it opens it itself with
    <|channel>, the channel's name ('thought') on the same line, and closes
    it with <channel|>; both are added tokens too. Its template never opens
    the block in the prompt, so only the first pair is ever read off a
    prompt's tail (`opened`). Inside the text both pairs are walked, and a
    block ends at the closer of the opener that began it.
    """
    OPEN, CLOSE = "<think>", "</think>"
    PAIRS = ((OPEN, CLOSE), ("<|channel>", "<channel|>"))

    def __init__(self, in_think: bool = False):
        self.in_think = in_think
        self.close = self.CLOSE
        self.held = ""

    def feed(self, piece: str) -> str:
        out = ""
        self.held = ""
        while piece:
            if self.in_think:
                head, tag, piece = piece.partition(self.close)
                self.held += head
                if not tag:
                    return out
                self.in_think = False
            else:
                head, close, piece = _open(piece)
                out += head
                if close is None:
                    return out
                self.in_think, self.close = True, close
        return out


# The name Gemma 4 gives its thinking channel, on the opener's line. It names
# the block and is no part of what was thought.
_GEMMA_CHANNEL = "thought\n"


def _open(text: str) -> Tuple[str, Optional[str], str]:
    """`text` cut at its earliest opener of either pair: what stands before
    it, the closer that ends the block it opens (None where no opener stands
    in it), and what follows the opener."""
    found = [(text.find(o), o, c) for o, c in _Spoken.PAIRS if o in text]
    if not found:
        return text, None, ""
    at, opener, close = min(found)
    return text[:at], close, text[at + len(opener):]


def _partition(text: str, opened: bool) -> Tuple[str, Optional[str]]:
    """The whole answer, cut the way _Spoken cuts the stream: what stands
    outside the think block is the content, what stands inside is the
    thinking, and `opened` says whether the block was open before the first
    character. The same walk as _Spoken.feed, so the stream and the content
    agree by construction: text a model writes before its own opener is
    content on both sides, a block the template opened and the model never
    closed is thinking on both sides, and a closer without an opener is
    ordinary text on both sides."""
    spoken, thought = "", ""
    in_think, close, rest = opened, _Spoken.CLOSE, text
    while rest:
        if in_think:
            head, tag, rest = rest.partition(close)
            thought += head if close == _Spoken.CLOSE else head.removeprefix(_GEMMA_CHANNEL)
            if not tag:
                break
            in_think = False
        else:
            head, close, rest = _open(rest)
            spoken += head
            if close is None:
                break
            in_think = True
    return spoken.strip(), (thought.strip() or None)


def _strip_eos(text: str, eos_texts: Tuple[str, ...]) -> str:
    changed = True
    while changed:
        changed = False
        for e in eos_texts:
            if e and text.endswith(e):
                text = text[:-len(e)]
                changed = True
    return text



def _on_card(built: Built, reserve: int) -> torch.device:
    """Room made and the weights put on the card: the two calls every
    forward pass on a built model makes first (generate, and the readings
    of the Text Lab in _text_probes). Returns the device the model is on.
    force_full_load, in _card.on_card: a transformers model runs whole or
    not at all -- it casts nothing per layer the way comfy.ops modules do,
    so a partial load would leave half of it on the CPU and the forward
    pass would fail on the first tensor that crossed."""
    return _card.on_card(built, reserve, built.dir_name)


def generate(dir_name: str,
             messages: Optional[List[dict]] = None,
             images: Optional[List[Any]] = None,
             prompt: Optional[str] = None,
             temperature: float = 0.7,
             repetition_penalty: Optional[float] = None,
             seed: Optional[int] = None,
             context_tokens: int = DEFAULT_CONTEXT_TOKENS,
             on_token: Optional[Callable[[str], None]] = None,
             enable_thinking: bool = True,
             weights_format: Optional[str] = None) -> Dict[str, Any]:
    """One answer of a local model, on the card under ComfyUI's management.

    Returns {"content", "thinking", "finish_reason", "prompt_tokens",
    "completion_tokens", "once"}. finish_reason is "stop" when the model came
    to its own end, "length" when the answer reached the context window,
    "repetition" when it began to loop and was stopped for it. What the model
    wrote up to that point stands in "content"; "once" then holds the answer
    outside the think block with what repeated in it standing in it once
    (RepetitionGuard.once), for a caller that takes a stopped answer. It is ""
    for an answer the guard did not stop, and for a raw prompt, whose text is
    never cut into answer and block. When ComfyUI is told to interrupt, the generation stops
    at the next token and this raises the executor's own interruption, which
    it reports as execution_interrupted.

    The <think> block of a reasoning model is cut off into "thinking" the way
    the platform has always done it: everything before a closing tag is the
    model thinking to itself, and a block that never closed is thinking too --
    the generation ended inside it, and what is left as the answer is what
    stood before the opener, usually nothing. A chat template that ends the
    prompt with the opener (Qwen 3.5, 3.8) opens the block before the model
    writes a token; that is read off the prompt, so an answer that ends
    inside the block comes back as thinking and an empty answer, never as
    the reasoning in the answer's place.

    `enable_thinking` goes to the chat template. With False, a template that
    has the switch (of the installed models: Qwen 3, 3.5, 3.8, SmolLM3) ends
    the prompt with an empty, closed block -- Qwen 3.5 and 3.8 write the
    opener there otherwise -- and the tail of the prompt says the block is
    closed, so nothing of the answer is cut off. Two of them change the
    system text with it as well (Qwen 3.8's reasoning-effort preamble,
    SmolLM3's /think and /no_think). A template without the switch (the
    Qwen3-VL Instruct models, Qwen 2.5) ignores it. A raw prompt has no
    template.

    The pieces of the answer go to on_token as they are written; a think
    block is held back from the stream (_Spoken) and comes back as "thinking".

    `messages` is a conversation and goes through the model's chat template;
    `prompt` is raw text and goes to the model as it is, the completion the
    platform's safety check and its translations were written against. One
    of the two, never both. A raw completion is handed back whole: no chat
    template opened a think block, so none is cut off.

    A model whose row in the weights table names a file in ComfyUI's format
    ("comfy_weights"), with that file installed, answers on ComfyUI's own
    implementation of it (_comfy_llm); every other model answers through
    transformers, below. The call and the answer are the same on both ways.
    `weights_format` picks one of the formats the table names for the model
    (the 8-bit file beside the 4-bit one); without it the table's "default"
    answers (_comfy_llm.weights_file).

    A model whose row carries its maker's sampling ("sampling",
    _comfy_llm.maker_sampling) samples a chat with the think block with it
    on either way; `temperature` and `repetition_penalty` are then not
    used, and the log says so. A chat without the think block, a raw prompt
    and a call at temperature 0 keep them.
    """
    from transformers import LogitsProcessorList, StoppingCriteriaList, TextIteratorStreamer

    if (messages is None) == (prompt is None):
        raise ValueError("generate takes either messages or prompt")
    for m in messages or []:
        content = m.get("content") if isinstance(m, dict) else None
        if isinstance(content, list):
            foreign = [p.get("type") for p in content if isinstance(p, dict) and p.get("type") != "text"]
            if foreign:
                # A picture inside a message (an image_url part, the OpenAI
                # form) would be read by the processor on its own, past the
                # reserve announced below and past the check that the model
                # reads pictures at all. Pictures travel in `images`.
                raise ValueError(f"a message carries {foreign} parts; pictures travel in images=, "
                                 f"messages carry text")
    pils = _pil_images(images)
    if pils:
        # Whether the model reads pictures is in its config, read before
        # any weight is: a check that built a text model (minutes, up to two
        # other built models dropped for it) to refuse the picture afterwards
        # would have spent all of that on a question the config answers.
        if prompt is not None:
            # A picture is placed in the text by the chat template; raw
            # text carries no place for one.
            raise ValueError("a raw prompt takes no pictures; use messages")
        if getattr(_read_config(weights_path(dir_name)), "vision_config", None) is None:
            raise ValueError(f"{dir_name} reads no pictures, and {len(pils)} were attached")
    from . import _comfy_llm
    # The maker's sampling for a chat with the think block, where the
    # model's row in the table carries it: it replaces the caller's
    # temperature and repetition penalty. A chat without the block, a raw
    # prompt and a call at temperature 0 (greedy, no draw) keep the caller's.
    maker = None
    if prompt is None and enable_thinking and temperature > 0:
        maker = _comfy_llm.maker_sampling(dir_name)
    if maker is not None:
        sent = "none" if repetition_penalty is None else f"{float(repetition_penalty):g}"
        logger.info(f"[AI4ArtsEd LLM] {dir_name} samples with its maker's set for the thinking mode ("
                    + ", ".join(f"{key} {value:g}" for key, value in maker.items())
                    + f"); the caller sent temperature {float(temperature):g}, "
                    f"repetition penalty {sent}")
        temperature, repetition_penalty = maker["temperature"], maker["repetition_penalty"]
    comfy_file = _comfy_llm.weights_file(dir_name, weights_format)
    if comfy_file is not None:
        return _comfy_llm.generate(dir_name, comfy_file, messages, pils, prompt,
                                   temperature, repetition_penalty, seed,
                                   int(context_tokens), on_token, bool(enable_thinking), maker)
    built = get_built(dir_name, as_published=False)

    # Held for the length of the call: two generations on the same module
    # would interleave in its cache. ComfyUI runs one prompt at a time, so the
    # lock only ever waits for an in-place call from a workflow node.
    with built.lock:
        if prompt is not None:
            if built.vision:
                inputs = built.processor(text=[prompt], images=pils or None, return_tensors="pt")
            else:
                inputs = built.tokenizer(prompt, return_tensors="pt")
        elif built.vision:
            inputs = built.processor.apply_chat_template(
                _with_images(messages, pils), add_generation_prompt=True,
                tokenize=True, return_dict=True, return_tensors="pt",
                enable_thinking=bool(enable_thinking))
        else:
            inputs = built.tokenizer.apply_chat_template(
                messages, add_generation_prompt=True,
                tokenize=True, return_dict=True, return_tensors="pt",
                enable_thinking=bool(enable_thinking))
        prompt_len = int(inputs["input_ids"].shape[1])
        if prompt_len >= context_tokens:
            raise ValueError(
                f"the prompt is {prompt_len} tokens and the context window {context_tokens}; "
                f"nothing is left for the answer")
        # Whether the template left the model inside an open think block:
        # the tail of the prompt as the model reads it. With thinking
        # switched off, the tail is the closer of the empty block the
        # template wrote, and the block counts as closed. Raw text is the
        # caller's own and is partitioned nowhere.
        tail = built.tokenizer.decode(inputs["input_ids"][0, -8:].tolist())
        opened = prompt is None and tail.rstrip().endswith(_Spoken.OPEN)

        booking = CacheBooking(built, built.config, prompt_len, int(context_tokens), dir_name)
        reserve = booking.first_reserve()
        if pils:
            reserve += VISION_RESERVE_BYTES
        device = _on_card(built, reserve)
        inputs = {k: (v.to(device) if hasattr(v, "to") else v) for k, v in inputs.items()}

        if seed is not None:
            torch.manual_seed(int(seed))

        streamer = TextIteratorStreamer(built.tokenizer, skip_prompt=True,
                                        skip_special_tokens=False)
        stop = _Stop(prompt_len)
        max_new = int(context_tokens) - prompt_len
        gen_kwargs: Dict[str, Any] = dict(
            max_new_tokens=max_new,
            streamer=streamer,
            stopping_criteria=StoppingCriteriaList([stop, booking]),
            # The cache that grows with the sequence, which the booking
            # follows; a checkpoint's generation_config may name a static
            # one, allocated for the whole window at the first token.
            cache_implementation="dynamic",
            logits_processor=LogitsProcessorList(
                [_Finite(dir_name, prompt_len)]
                + ([_Presence(prompt_len, maker["presence_penalty"])]
                   if maker is not None and maker["presence_penalty"] else [])),
            do_sample=temperature > 0,
            pad_token_id=built.tokenizer.pad_token_id if built.tokenizer.pad_token_id is not None
            else built.tokenizer.eos_token_id,
            # Said explicitly: the generation config alone misses the
            # end-of-turn token of a checkpoint that ships none (_stop_ids).
            eos_token_id=list(built.eos_ids),
        )
        if temperature > 0:
            gen_kwargs["temperature"] = float(temperature)
        if repetition_penalty is not None:
            gen_kwargs["repetition_penalty"] = float(repetition_penalty)
        if maker is not None:
            gen_kwargs.update(top_k=int(maker["top_k"]), top_p=maker["top_p"])
            if maker["min_p"] > 0:
                # transformers adds its min-p filter for any value it is
                # given, 0 included, and 0 filters nothing.
                gen_kwargs["min_p"] = maker["min_p"]

        failure: List[BaseException] = []

        def run():
            try:
                with torch.inference_mode():
                    built.module.hf.generate(**inputs, **gen_kwargs)
            except BaseException as e:      # handed to the reading thread below
                failure.append(e)
                streamer.end()

        worker = threading.Thread(target=run, name=f"ai4artsed-llm-{dir_name}", daemon=True)
        worker.start()

        guard = RepetitionGuard()
        spoken = _Spoken(in_think=opened)
        pieces: List[str] = []
        # The answer up to the piece that made the guard fire, for `once`:
        # what the streamer still delivers after the stop is not part of it.
        answered: List[str] = []
        for piece in streamer:
            if not piece:
                continue
            pieces.append(piece)
            # The answer outside its think block, and in spoken.held what the
            # block took of this piece; a raw completion has no block.
            answer = spoken.feed(piece) if prompt is None else piece
            if on_token is not None:
                # The stream carries the answer outside its think block, and
                # never the end-of-turn token, which the streamer decodes as
                # text (skip_special_tokens=False keeps the think tags, and
                # with them everything else that is special).
                shown = answer
                for eos in built.eos_texts:
                    if eos:
                        shown = shown.replace(eos, "")
                if shown:
                    on_token(shown)
            if not stop.repetition.is_set():
                answered.append(answer)
                if guard.feed_split(piece, answer, spoken.held):
                    stop.repetition.set()
                    logger.info(f"[AI4ArtsEd LLM] {dir_name} repeated {guard.describe()} and was stopped")
        worker.join()
        if failure:
            raise failure[0]

    if stop.interrupted:
        # ComfyUI's own way of ending a run: the flag is cleared and the
        # executor reports execution_interrupted for this prompt.
        comfy.model_management.throw_exception_if_processing_interrupted()

    text = _strip_eos("".join(pieces), built.eos_texts).strip()
    if stop.repetition.is_set():
        finish = "repetition"
    elif stop.generated >= max_new:
        finish = "length"
    else:
        finish = "stop"

    thinking = None
    if prompt is None:
        text, thinking = _partition(text, opened)

    return {
        "content": text,
        "thinking": thinking,
        "finish_reason": finish,
        "prompt_tokens": prompt_len,
        "completion_tokens": stop.generated,
        "once": guard.once(_strip_eos("".join(answered), built.eos_texts)) if prompt is None else "",
    }
