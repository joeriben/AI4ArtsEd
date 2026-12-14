"""One holder for every model the platform's own nodes run.

Stage 6 of the move to ComfyUI: the media stations of the
GPU service -- Stable Audio 3, ImageBind, MMAudio, HeartMuLa, Hunyuan3D, the
readers of media_analysis -- run under ComfyUI's memory management, the way
the local language models have since stage 3 (_local_llm). What the stations
share is here: a torch module wrapped in a ModelPatcher, built once and
kept, put on the card per call with the room the call needs announced up
front (make_room, on_card), and taken off the card again by ComfyUI when a
diffusion model needs the room.

A model ComfyUI takes off the card is released and forgotten
(GoneWhenTakenOff): its weights are freed on the spot, the station that
built it forgets it, and the next call reads it from disk again. ComfyUI's
own way with a model it takes off the card is a copy in RAM
(ModelPatcher.unpatch_model to the offload device). For the platform's
models that filled the machine: after two days of running on 62 GB of RAM
the ComfyUI process stood at 35.5 GB resident and 51.5 GB in swap, and a
27B language model (28.7 GB of weights) was refused for RAM. The kernel's
page cache keeps the files of the models read last in whatever RAM is free
and gives them up without a
swap, so a read from disk again is a read from RAM while the RAM lasts
(measured 2026-09-21: 14 to 15 GB of weights built in 5 to 6 s).

A station keeps what it built in a Registry: `keep` models at most, the
oldest dropped first. A build that reads its weights into RAM whole says how
much (incoming_bytes) and is refused when RAM and swap together cannot hold
them: the kernel's answer to that read would be to kill ComfyUI, and every
run in the room with it. A build that reads onto the card (_local_llm) says
0.

A station also lists the folder its weights live in, under ComfyUI's models
directory (register_folder, listed_dirs, folder_path), the way models/llm is
listed: one folder per model, written by the DevServer's installer from
devserver/config/local_media_weights.json. Nothing here knows a model name;
it lists what is there and loads what it is handed.
"""
import gc
import json
import logging
import math
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
import threading
import weakref
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional

import torch

import comfy.model_management
import comfy.model_patcher
import folder_paths

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# The folders.

def register_folder(name: str) -> str:
    """The folder <models>/<name>, created and registered with ComfyUI so an
    extra_model_paths.yaml entry of the same name counts too."""
    root = os.path.join(folder_paths.models_dir, name)
    os.makedirs(root, exist_ok=True)
    folder_paths.add_model_folder_path(name, root, is_default=True)
    return root


def listed_dirs(name: str, whole: Callable[[str], bool]) -> List[str]:
    """The folder names under <models>/<name> that `whole` accepts, sorted.
    A dot-folder is a download in flight (the DevServer's installer stages
    under .incoming-<dir> and renames when whole) and is left out."""
    found: List[str] = []
    for base in folder_paths.get_folder_paths(name):
        if not os.path.isdir(base):
            continue
        for entry in sorted(os.listdir(base)):
            if entry.startswith("."):
                continue
            path = os.path.join(base, entry)
            if os.path.isdir(path) and whole(path) and entry not in found:
                found.append(entry)
    return found


def folder_path(name: str, dir_name: str, whole: Callable[[str], bool]) -> str:
    """The folder of a listed model, or an error naming what is there."""
    for base in folder_paths.get_folder_paths(name):
        path = os.path.join(base, dir_name)
        if os.path.isdir(path) and whole(path):
            return path
    raise FileNotFoundError(
        f"no whole model folder {dir_name!r} under {folder_paths.get_folder_paths(name)}; "
        f"listed: {listed_dirs(name, whole)}")


def _walk(path: str):
    """os.walk without the dot-folders: huggingface_hub stages a local_dir
    download under .cache/huggingface/ and moves each file into the folder
    when it is whole, so what a dot-folder holds is never a file of the
    model, and a download that was broken off leaves its parts there."""
    for root, dirs, files in os.walk(path):
        dirs[:] = [d for d in dirs if not d.startswith(".")]
        yield root, dirs, files


def bytes_of_files(path: str) -> int:
    """The bytes of every file of the model, symlinks followed: what RAM
    holds when the model is read whole."""
    total = 0
    for root, _dirs, files in _walk(path):
        for f in files:
            try:
                total += os.stat(os.path.join(root, f)).st_size
            except OSError:
                continue
    return total


# ---------------------------------------------------------------------------
# The module ComfyUI manages.

class Container(torch.nn.Module):
    """The station's torch modules, as the one module ModelPatcher holds.

    ModelPatcher writes `device`, `model_lowvram` and its memory counters onto
    the module it manages, and a library's model may expose `device` as a
    read-only property or keep sub-models in plain attributes. This container
    has none of that: ComfyUI writes on the container, `.to()` moves every
    module registered in it, and module_size counts their parameters through
    it. What a station keeps beside its modules (a processor, a config, a
    pipeline object that points at the modules) goes in Held.extra.
    """

    def __init__(self, **modules: torch.nn.Module):
        super().__init__()
        for name, module in modules.items():
            self.add_module(name, module)

    def get_dtype(self):
        for p in self.parameters():
            return p.dtype
        return torch.float32


class GoneWhenTakenOff(comfy.model_patcher.ModelPatcher):
    """The ModelPatcher over a station's module: a model ComfyUI takes off
    the card is released and forgotten.

    ComfyUI takes a model off the card in LoadedModel.model_unload
    (comfy/model_management.py): a part of it where a part would do
    (partially_unload), else the whole of it (detach, which calls
    unpatch_model with the offload device), and the base class moves the
    weights to the offload device either way: RAM, or under --highvram the
    card itself, where nothing moves. Here nothing is given up in part -- a
    library's model runs whole or not at all (on_card, force_full_load), and
    a half moved to RAM is pinned there (partially_unload pins each parameter
    it moves) and moved back module by module at the next load -- and the
    whole is released: the station that built the model forgets it (forget),
    and the weights go to the meta device, which gives their memory back to
    the card inside the same call, so the room ComfyUI is freeing is free
    before it loads what it is freeing it for.

    unpatch_model with weights and a device other than the card is the one
    path a model leaves the card by; detach calls it so, from
    LoadedModel.model_unload and from partially_load when a load fails.
    partially_load with the patches unchanged calls it without weights, which
    goes to the base class and moves nothing; __del__ calls detach without
    unpatching. A load of a released model (partially_load with the patches
    changed, which a station's model never sees) is refused with the cause
    (load), where the base class would fail on the first meta tensor.
    """

    def partially_unload(self, device_to, memory_to_free=0, force_patch_weights=False):
        return 0

    def load(self, device_to=None, lowvram_model_memory=0, force_patch_weights=False, full_load=False):
        if any(p.device.type == "meta" for p in self.model.parameters()):
            raise RuntimeError(
                f"{self.model.__class__.__name__} was taken off the card by ComfyUI and released; "
                f"the station that built it reads it again on its next call")
        return super().load(device_to=device_to, lowvram_model_memory=lowvram_model_memory,
                            force_patch_weights=force_patch_weights, full_load=full_load)

    def unpatch_model(self, device_to=None, unpatch_weights=True):
        # Under --highvram and --gpu-only the offload device is the card, and
        # the base class moves the weights to where they are. A model that
        # holds tensor subclasses (torchao's quantised weights) is released
        # there too: the base class's Module.to fails on them under inference
        # mode (_release_wrapped_tensors), and the station reads it again on
        # its next call.
        leaves = device_to != self.load_device or _holds_wrapped_tensors(self.model)
        if not (unpatch_weights and device_to is not None and leaves):
            return super().unpatch_model(device_to=device_to, unpatch_weights=unpatch_weights)
        # The base class's whole unload, with the move to device_to replaced
        # by the release. Backed-up weights (a patch's originals) are not
        # restored: there is no model left to restore them into.
        self.eject_model()
        self.unpatch_hooks()
        self.unpin_all_weights()
        self.backup.clear()
        forget(self)
        _release_wrapped_tensors(self.model)
        self.model.to("meta")
        # A tensor a library keeps as a plain attribute (the computed
        # `weight` of torch.nn.utils.weight_norm, which stable_audio_tools'
        # autoencoders use) is outside Module.to; it leaves the card here too.
        for m in self.model.modules():
            for k, v in list(vars(m).items()):
                if isinstance(v, torch.Tensor) and v.device.type != "meta":
                    setattr(m, k, v.to("meta"))
        self.model.device = device_to
        self.model.model_lowvram = False
        self.model.lowvram_patch_counter = 0
        self.model.current_weight_patches_uuid = None
        self.model.model_loaded_weight_memory = 0
        self.model.model_offload_buffer_memory = 0
        for m in self.model.modules():
            if hasattr(m, "comfy_patched_weights"):
                del m.comfy_patched_weights
        self.object_patches_backup.clear()


def _holds_wrapped_tensors(module: torch.nn.Module) -> bool:
    from torch.utils._python_dispatch import is_traceable_wrapper_subclass
    return any(is_traceable_wrapper_subclass(t)
               for t in list(module.parameters()) + list(module.buffers()))


def _release_wrapped_tensors(module: torch.nn.Module) -> None:
    """Every parameter and buffer held as a tensor subclass (torchao's
    quantised weights, _local_llm._weight_plan) replaced by an empty one on
    meta of the shape and dtype it reports. Module.to cannot move such a
    tensor under inference mode, in which ComfyUI runs every prompt
    (execution.py): torch asks the tensor for _has_compatible_shallow_copy_type
    before it swaps it (nn/modules/module.py _apply), which torchao's 8-bit
    tensor does not implement, and torchao's 4-bit tensor refuses to take a
    storage on another device. The replaced tensor was the module's own
    reference; its memory goes with it."""
    from torch.utils._python_dispatch import is_traceable_wrapper_subclass
    for m in module.modules():
        for name, p in list(m._parameters.items()):
            if p is not None and is_traceable_wrapper_subclass(p):
                m._parameters[name] = torch.nn.Parameter(
                    torch.empty(p.shape, dtype=p.dtype, device="meta"), requires_grad=False)
        for name, b in list(m._buffers.items()):
            if b is not None and is_traceable_wrapper_subclass(b):
                m._buffers[name] = torch.empty(b.shape, dtype=b.dtype, device="meta")


def wrap(module: torch.nn.Module, size: int = 0) -> Any:
    """The ModelPatcher over a module: loaded to the card ComfyUI runs on,
    gone when ComfyUI takes it off (GoneWhenTakenOff). `size`, when given,
    is what the module weighs and what ComfyUI counts for it
    (ModelPatcher.model_size); left at 0, ComfyUI counts it itself from the
    shape and dtype of every tensor in the state dict."""
    return GoneWhenTakenOff(
        module,
        load_device=comfy.model_management.get_torch_device(),
        offload_device=comfy.model_management.unet_offload_device(),
        size=size,
    )


def announce_on_card(patcher: Any) -> None:
    """A model a station read onto the card itself, announced to ComfyUI.

    load_models_gpu is the one call that registers a model with ComfyUI's
    accounting (current_loaded_models), and it loads what the patcher's
    counters say is not loaded yet. The counters are written here the way
    ModelPatcher.load writes them after a full load, so the registration
    moves nothing and asks the card for nothing beyond the inference margin,
    and from then on ComfyUI takes the model off the card like any other.
    """
    module = patcher.model
    module.device = patcher.load_device
    module.model_lowvram = False
    module.lowvram_patch_counter = 0
    module.model_loaded_weight_memory = patcher.model_size()
    module.model_offload_buffer_memory = 0
    module.current_weight_patches_uuid = patcher.patches_uuid
    comfy.model_management.load_models_gpu([patcher], force_full_load=True)


def module_bytes(module: torch.nn.Module) -> int:
    """The bytes of a module's parameters and buffers, what it weighs on
    either device (_tensor_bytes)."""
    return sum(_tensor_bytes(t) for t in list(module.parameters()) + list(module.buffers()))


def _tensor_bytes(t: torch.Tensor) -> int:
    """The bytes a tensor holds. A quantised weight is a tensor subclass
    (torchao) that reports the shape and dtype of the weight it replaces and
    holds its data in tensors inside it; those are counted."""
    from torch.utils._python_dispatch import is_traceable_wrapper_subclass
    if is_traceable_wrapper_subclass(t):
        names, _ctx = t.__tensor_flatten__()
        return sum(_tensor_bytes(inner) for inner in (getattr(t, n) for n in names)
                   if inner is not None)
    return t.numel() * t.element_size()


@dataclass
class Held:
    """A built model of a station: the patcher over its container, and what
    the station keeps beside it."""
    key: str
    patcher: Any
    module: torch.nn.Module
    weight_bytes: int = 0
    extra: Dict[str, Any] = field(default_factory=dict)
    lock: threading.Lock = field(default_factory=threading.Lock)


# ---------------------------------------------------------------------------
# The registries.

_registries: List["Registry"] = []
_build_lock = threading.RLock()
_use_counter = 0

# The models ComfyUI took off the card since a station last asked for one:
# forgotten by their registry inside free_memory's walk (forget), let go of
# by the next get() (_let_go), outside it. What waits here holds no weights
# (they went to the meta device); a language model's tokenizer, processor
# and config stay with it until then.
_taken_off: List[Any] = []


def _drop_held(name: str, key: str, held: Any, why: str) -> None:
    """Forget a built model. Its weights leave the card with the last
    reference: ComfyUI holds only a weak reference to it (LoadedModel),
    and cleanup_models_gc collects what a cycle keeps. A reference that
    survives -- a thread still in a generation, a traceback held somewhere
    -- keeps the weights where they are, and that is said in the log rather
    than counted as freed."""
    logger.info(f"[AI4ArtsEd {name}] Dropping {key} "
                f"({getattr(held, 'weight_bytes', 0) / 2**30:.1f} GB): {why}")
    alive = weakref.ref(held.module)
    del held
    gc.collect()
    comfy.model_management.cleanup_models_gc()
    if alive() is not None:
        logger.warning(f"[AI4ArtsEd {name}] {key} is still referenced after being dropped; "
                       f"its weights stay where they are until that reference goes")


def ram_for(incoming_bytes: int, key: str) -> None:
    """Refuse, with the three numbers, a read of `incoming_bytes` into RAM
    that RAM and swap together cannot hold: the kernel's answer to that read
    would be to kill ComfyUI, and every run in the room with it. Asked by
    Registry.get for a build that reads its weights into RAM whole, and by
    _local_llm._build for a quantised build, which holds its weights in RAM
    until they go onto the card together."""
    import psutil
    available = int(psutil.virtual_memory().available)
    swap_free = int(psutil.swap_memory().free)
    if available + swap_free < incoming_bytes:
        raise RuntimeError(
            f"{key} weighs {incoming_bytes / 2**30:.1f} GB read into RAM, and "
            f"{available / 2**30:.1f} GB of RAM and {swap_free / 2**30:.1f} GB of swap "
            f"are free: the read cannot complete")


class Registry:
    """The built models of one station, `keep` at most.

    get() returns the built model, built on first use by `build(key)`. Before
    a build, this station's oldest models are dropped while `keep` already
    stand. A build that reads its weights into RAM whole says how much
    (incoming_bytes) and is refused, with the three numbers, when RAM and
    swap together cannot hold them: the kernel's answer to that read would
    be to kill ComfyUI, and every run in the room with it. A build that
    reads onto the card says 0. A model _local_llm builds is on the card
    from the build; the other stations build in RAM and put the model on the
    card at the first call (on_card). Either way, what ComfyUI takes off the
    card is forgotten (forget) and built again on the next call.
    """

    def __init__(self, name: str, keep: int):
        self.name = name
        self.keep = keep
        self._held: Dict[str, Any] = {}
        self._stamp: Dict[str, int] = {}
        _registries.append(self)

    def keys(self) -> List[str]:
        return list(self._held)

    def peek(self, key: str) -> Optional[Any]:
        return self._held.get(key)

    def _oldest(self) -> Optional[str]:
        if not self._held:
            return None
        return min(self._stamp, key=self._stamp.get)

    def _touch(self, key: str) -> None:
        global _use_counter
        _use_counter += 1
        self._stamp[key] = _use_counter

    def drop(self, key: str, why: str) -> None:
        with _build_lock:
            self._stamp.pop(key, None)
            # No name for the model in this frame: a local would hold it
            # through _drop_held's collection, and the weights with it.
            _drop_held(self.name, key, self._held.pop(key), why)


    def forget_key(self, key: str, why: str) -> None:
        """Forget a built model without collecting anything: its weights are
        released where this is called from (GoneWhenTakenOff), and its last
        reference goes at the next get() (_taken_off, see forget)."""
        with _build_lock:
            held = self._held.pop(key, None)
            self._stamp.pop(key, None)
            if held is not None:
                _taken_off.append(held)
                logger.info(f"[AI4ArtsEd {self.name}] Forgetting {key} "
                            f"({getattr(held, 'weight_bytes', 0) / 2**30:.1f} GB): {why}")

    def get(self, key: str, build: Callable[[str], Any], incoming_bytes: int) -> Any:
        with _build_lock:
            _let_go()
            if key in self._held:
                self._touch(key)
                return self._held[key]
            while len(self._held) >= self.keep:
                self.drop(self._oldest(), f"{self.keep} stay built at most, {key} is next")
            if incoming_bytes > 0:
                ram_for(incoming_bytes, key)
            held = build(key)
            self._held[key] = held
            self._touch(key)
            return held


def _let_go() -> None:
    """The last reference to the models ComfyUI took off the card goes here,
    outside free_memory's walk (_taken_off, see forget)."""
    del _taken_off[:]


def forget(patcher: Any) -> None:
    """The station that built the model over `patcher` forgets it; the next
    call builds it again. Called by the patcher as ComfyUI takes the model
    off the card (GoneWhenTakenOff.unpatch_model), inside
    comfy.model_management.free_memory's walk over current_loaded_models by
    index. Nothing here collects garbage, and the forgotten model waits in
    _taken_off until the next get(): the walk reads the patcher after
    model_unload returns (current_loaded_models[i].model.model, a weak
    reference) and pops the entry by index after its loop, so a patcher
    whose last reference went here would be None there, and a module dying
    here would fire cleanup_models under the walk, which pops the entry and
    shifts the indices the walk still uses; a collection here could do the
    same for a model dropped earlier. A patcher no station holds is nobody's
    to forget."""
    for registry in _registries:
        for key, held in list(registry._held.items()):
            if held.patcher is patcher:
                registry.forget_key(key, "taken off the card by ComfyUI; read again on the next call")


# ---------------------------------------------------------------------------
# The card.

def _no_room(name: str, needed: int, to_load: int, reserve: int, free: int) -> str:
    """The refusal, opening with the words the DevServer's router reads a
    card fault by (backend_router._is_card_fault: "out of memory"), so that a
    run refused for room is answered as such and not retried on a fallback
    chunk."""
    return (f"out of memory on the card for {name}: {needed / 2**30:.1f} GB needed "
            f"({to_load / 2**30:.1f} GB of weights to load and {reserve / 2**30:.1f} GB of "
            f"reserve for the run), {free / 2**30:.1f} GB free "
            f"after every other model was taken off")


def make_room(held: Any, reserve: int, name: str) -> None:
    """Free the card for this model and its reserve, or refuse by name.

    load_models_gpu frees what it can and then loads; it never says no. A
    model that has no room after everything else left the card is half
    moved when the allocator fails, the executor unloads every model to
    recover, and the error names none of the numbers. So the freeing is
    asked for here first, with this model's own loaded part kept, and the
    load is refused when the card still lacks the room -- before any weight
    moves.
    """
    mm = comfy.model_management
    to_load = held.patcher.model_size() - held.patcher.loaded_size()
    ours = [lm for lm in mm.current_loaded_models if lm.model is held.patcher]
    room_for(to_load, reserve, name, keep=ours)


def _usable_free_memory(device: Any) -> int:
    """What a load can still take on the card: ComfyUI's free figure, on a
    CUDA card no more than what the driver reports free.

    ComfyUI counts what its allocator holds reserved and not in use as free
    (comfy/model_management.py get_free_memory: the driver's free bytes plus
    reserved minus active). Under cudaMallocAsync, the allocator ComfyUI
    selects, part of that is dead room: a segment of the pool (32 MiB) in
    which one tensor still lives is not given back by empty_cache, and a
    tensor larger than the free part of such a segment cannot be placed in
    it. After a 4-bit build read straight onto the card, UCD-658 measured
    the pool 49 % (1.46 GB) larger than the tensors in it, all of it counted
    as free. What the driver reports free (torch.cuda.mem_get_info) is what
    a new tensor can take; after soft_empty_cache it is the smaller figure.
    """
    free = comfy.model_management.get_free_memory(device)
    if getattr(device, "type", None) == "cuda" and torch.cuda.is_available():
        free = min(free, int(torch.cuda.mem_get_info(device)[0]))
    return free


def _evictable_bytes(device: Any, keep: List[Any]) -> int:
    """What the models ComfyUI could still take off this card hold on it:
    those free_memory walks over (on this device, not kept, not dead)."""
    total = 0
    for lm in comfy.model_management.current_loaded_models:
        patcher = lm.model
        if patcher is None or lm.device != device or lm in keep or lm.is_dead():
            continue
        total += patcher.loaded_size()
    return total


# 40 GiB marks the boundary between 32 GB single-card installations (e.g. RTX 5090,
# Profile C) and >= 48/96 GB multi-user cards (UCD-765, project decision 2026-12-13).
SINGLE_CARD_SAFETY_UNLOAD_THRESHOLD_BYTES = 40 * 1024 ** 3
_LOOPBACK_HOSTS = frozenset({"127.0.0.1", "localhost", "::1"})


def _is_live_comfyui_process() -> bool:
    """True only inside a running ComfyUI server (never in isolated unit tests)."""
    server = sys.modules.get("server")
    return getattr(getattr(server, "PromptServer", None), "instance", None) is not None


def _local_safety_unload_url() -> Optional[str]:
    """Return loopback `/api/llm/unload` URL if the safety classifier shares this host.

    Returns None when SAFETY_SERVICE_URL points to a dedicated external host
    (e.g. ai4artsed01 in production), where unloading would free nothing locally.
    """
    safety_url = (os.environ.get("SAFETY_SERVICE_URL") or "").strip()
    gpu_url = (os.environ.get("GPU_SERVICE_URL") or "http://127.0.0.1:17803").strip()
    target = safety_url or gpu_url
    parsed = urllib.parse.urlparse(target)
    host = (parsed.hostname or "").lower()
    if host not in _LOOPBACK_HOSTS:
        return None
    return f"{target.rstrip('/')}/api/llm/unload"


def _try_unload_local_safety_classifier(device: Any, name: str, needed: int, free: int) -> bool:
    """On single-card hosts <= 40 GiB, politely ask the local GPU service to
    unload an idle safety classifier (`force: false`) before refusing for VRAM.

    Preserves c518a633 on multi-user cards > 40 GiB and on dedicated safety
    hosts (ai4artsed01); active safety checks return HTTP 409 and are never
    interrupted. Reload from the Linux RAM page cache takes ~2-3 s (UCD-765).
    """
    if os.environ.get("AI4ARTSED_SINGLE_CARD_SAFETY_UNLOAD", "true").strip().lower() in ("0", "false", "no"):
        return False
    if not _is_live_comfyui_process():
        return False
    if getattr(device, "type", None) != "cuda" or not torch.cuda.is_available():
        return False
    mm = comfy.model_management
    total_fn = getattr(mm, "get_total_memory", None)
    if total_fn is None:
        return False
    try:
        total_bytes = int(total_fn(device))
    except Exception:
        return False
    if total_bytes <= 0 or total_bytes > SINGLE_CARD_SAFETY_UNLOAD_THRESHOLD_BYTES:
        return False
    url = _local_safety_unload_url()
    if not url:
        return False
    model_id = (os.environ.get("SAFETY_MODEL") or "shieldstral:3b").strip() or "shieldstral:3b"
    body = json.dumps({"model": model_id, "force": False}).encode("utf-8")
    headers = {"Content-Type": "application/json"}
    secret = (
        os.environ.get("GPU_SERVICE_WORKER_SECRET")
        or os.environ.get("AI4ARTSED_WORKER_SECRET")
        or ""
    ).strip()
    if secret:
        headers["X-AI4ArtsEd-Worker-Token"] = secret
    req = urllib.request.Request(url, data=body, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=5.0) as resp:
            status = getattr(resp, "status", 200)
            raw = resp.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as e:
        if e.code == 409:
            logger.info(
                "[AI4ArtsEd card] %s: local safety model %s was not unloaded "
                "(HTTP 409: busy or not loaded); continuing",
                name, model_id,
            )
        else:
            logger.debug(
                "[AI4ArtsEd card] %s: local safety unload returned HTTP %s",
                name, e.code,
            )
        return False
    except (urllib.error.URLError, OSError, TimeoutError) as e:
        logger.debug("[AI4ArtsEd card] %s: local safety unload unreachable: %s", name, e)
        return False
    if status != 200:
        return False
    try:
        payload = json.loads(raw) if raw else {}
    except ValueError:
        payload = {}
    if payload.get("success") is False or (
        payload.get("success") is None
        and payload.get("unloaded") is False
        and not payload.get("freed_mb")
    ):
        return False
    logger.info(
        "[AI4ArtsEd card] %s: unloaded idle local safety model %s on <=40 GiB card "
        "(%.1f GB needed, %.1f GB free before unload)",
        name, model_id, needed / 2**30, free / 2**30,
    )
    gc.collect()
    mm.soft_empty_cache()
    return True


def room_for(to_load: int, reserve: int, name: str, keep: Optional[List[Any]] = None) -> None:
    """Free the card for `to_load` bytes of weights and `reserve` beside
    them, with the loaded models in `keep` kept, or refuse by name
    (_no_room). make_room asks for the part of a built model that is not on
    the card yet; a station that reads weights onto the card itself asks
    for all of them before the read (_local_llm._build).

    The room is measured as a load can take it (_usable_free_memory), after
    soft_empty_cache. free_memory frees until ComfyUI's own figure reaches
    what it is asked for (memory_required - get_free_memory), and that
    figure counts the dead room of the allocator's pool as free: asked for
    `needed`, it takes nothing off while the dead room makes up the
    difference. So when the card still lacks the room after a collection,
    free_memory is asked again for `needed` plus the dead room, as long as
    models outside `keep` are loaded and each round takes something off."""
    mm = comfy.model_management
    device = mm.get_torch_device()
    keep = keep or []
    # ceil: load_models_gpu asks free_memory for to_load * 1.1 as a float,
    # and a floor here could leave it a fraction of a byte short, for which
    # it would take another station's whole model off.
    needed = math.ceil(to_load * 1.1) + max(mm.minimum_inference_memory(),
                                            reserve + mm.extra_reserved_memory())
    mm.free_memory(needed, device, keep_loaded=keep)
    mm.soft_empty_cache()
    free = _usable_free_memory(device)
    if free < needed:
        # What a build that failed on the card left behind sits in the
        # frames of its traceback, and ComfyUI's execute binds that
        # traceback in one of those frames (execution.py, `typ, _, tb =
        # sys.exc_info()`): a cycle, freed by a collection alone. ComfyUI
        # collects on its own only when a loaded model is dead
        # (cleanup_models_gc), which such a build never registered.
        gc.collect()
        mm.soft_empty_cache()
        free = _usable_free_memory(device)
    while free < needed:
        evictable = _evictable_bytes(device, keep)
        if evictable == 0:
            break
        counted = mm.get_free_memory(device)
        dead = max(0, counted - free)
        logger.info(f"[AI4ArtsEd card] {name}: {free / 2**30:.1f} GB can be taken on the card and "
                    f"{needed / 2**30:.1f} GB are needed; ComfyUI counts {counted / 2**30:.1f} GB "
                    f"free, {dead / 2**30:.1f} GB of it room its allocator holds and cannot hand "
                    f"out, so free_memory is asked for that room too")
        mm.free_memory(needed + dead, device, keep_loaded=keep)
        gc.collect()
        mm.soft_empty_cache()
        free = _usable_free_memory(device)
        if _evictable_bytes(device, keep) >= evictable:
            # free_memory took nothing off: asking again would end the same way.
            break

    if free < needed and _try_unload_local_safety_classifier(device, name, needed, free):
        free = _usable_free_memory(device)

    if free < needed:
        raise RuntimeError(_no_room(name, needed, to_load, reserve, free))


def on_card(held: Any, reserve: int, name: str) -> torch.device:
    """Room made and the weights put on the card: the two calls every
    forward pass on a built model makes first. Returns the device the model
    is on."""
    make_room(held, reserve, name)
    # The one call that puts weights on the card. force_full_load: a
    # library's model runs whole or not at all -- it casts nothing per layer
    # the way comfy.ops modules do, so a partial load would leave half of it
    # on the CPU and the forward pass would fail on the first tensor that
    # crossed.
    comfy.model_management.load_models_gpu([held.patcher], memory_required=reserve,
                                           force_full_load=True)
    return held.patcher.load_device


def on_card_together(helds: List[Any], reserve: int, name: str) -> torch.device:
    """Two or more built models on the card in one load: the room for all
    of them is made first, with every one of them kept, so that loading the
    second cannot take the first off again."""
    mm = comfy.model_management
    to_load = sum(h.patcher.model_size() - h.patcher.loaded_size() for h in helds)
    ours = [lm for lm in mm.current_loaded_models if any(lm.model is h.patcher for h in helds)]
    room_for(to_load, reserve, name, keep=ours)
    mm.load_models_gpu([h.patcher for h in helds], memory_required=reserve, force_full_load=True)
    return helds[0].patcher.load_device


def autograd_ready(*modules: torch.nn.Module) -> None:
    """Weights a gradient can pass through.

    ComfyUI runs every node under torch.inference_mode(). A tensor made
    there is an inference tensor, and a parameter that took one through
    `.data` (Module.to does that) keeps no version counter: autograd
    refuses to save it for backward, and a view of it outside inference
    mode fails. The stations build and move their models inside node
    calls, so a station that differentiates through a model (the guided
    Stable Audio sampling) calls this after on_card, inside
    torch.inference_mode(False): every parameter and buffer is rebuilt as
    a new tensor object from a clone made in normal mode, on the device
    it already sits on. is_inference() does not tell the two apart
    (checked on torch 2.12: it answers False after a `.data` assignment
    while the view still fails), so all of them are rebuilt, each call.
    The gradient wanted is the latent's: the parameters are rebuilt with
    requires_grad=False, so a backward through the model allocates no
    weight-sized .grad on the card.
    """
    if torch.is_inference_mode_enabled():
        raise RuntimeError("autograd_ready is called inside torch.inference_mode(False)")
    with torch.no_grad():
        for module in modules:
            for mod in module.modules():
                for name, p in list(mod.named_parameters(recurse=False)):
                    mod._parameters[name] = torch.nn.Parameter(p.detach().clone(), requires_grad=False)
                for name, b in list(mod.named_buffers(recurse=False)):
                    mod._buffers[name] = b.detach().clone()


def interrupted() -> None:
    """Raise ComfyUI's interrupt where a station loops over steps, so a
    cancelled run stops between steps instead of at its end."""
    comfy.model_management.throw_exception_if_processing_interrupted()
