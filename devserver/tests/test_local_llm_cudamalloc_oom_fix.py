#!/usr/bin/env python3
"""A quantised build leaves no dead room in the card's pool, a build that is
not as planned is refused, and the room for a build is measured as a load
can take it.

UCD-658 measured three faults that added up to an out-of-memory error on the
development machine's card (32 GB) when a second local model followed a
first one beside the GPU service's classifier:

  - ComfyUI runs under cudaMallocAsync. A 4-bit build read straight onto the
    card left the pool 49 % larger than its tensors (8 bit: 37 %): HQQ's
    working tensors and the quantised weights the layers left behind shared
    32 MiB segments, and a segment one tensor still lives in is not given
    back. _local_llm._build now reads a quantised model into RAM, lets
    transformers quantise each layer on the card and move it into RAM
    (WeightPlan.staging), trims the pool and puts the model on the card in
    one move, outside the inference mode ComfyUI runs nodes in.
  - comfy.model_management.get_free_memory counts that dead room as free,
    and free_memory, asked for the room, took nothing off. _card.room_for
    measures what the driver reports free (_usable_free_memory) and asks
    free_memory again for the dead room on top, while models outside `keep`
    are loaded and each round takes something off.
  - transformers 5 skips a tensor it cannot convert (torchao running out of
    memory among them), reads on and raises after the read without the
    cause; the build only warned when fewer linear layers were quantised
    than planned. _build now lets go of what it read and refuses by name,
    "out of memory" first when the card ran out (backend_router._is_card_fault).

No card is needed: the card is a torch.device("cuda") under the stubs of
test_local_llm_finite, and the calls that would reach it are recorded.

Run: pytest devserver/tests/test_local_llm_cudamalloc_oom_fix.py -q
"""
import contextlib
import gc
import logging
import math
import sys
import types
import weakref
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import pytest

from test_local_llm_finite import llm  # noqa: F401  (the fixture: the node module with ComfyUI stubbed)

GB = 2 ** 30
STAGING = {"model": "cpu", "lm_head": "cpu"}
TRANSFORMERS_CONVERSION_ERROR = ("We encountered some issues during automatic conversion of the weights. "
                                 "For details look at the `CONVERSION` entries of the above report!")


def _report(key, cause, kind="torch.OutOfMemoryError"):
    """A conversion entry the way transformers 5 writes it into its load report
    (core_model_loading.py log_conversion_errors): traceback, the exception's
    message, and the tensor it was destined for."""
    return ("Traceback (most recent call last):\n"
            '  File "core_model_loading.py", line 1019, in convert\n'
            f"{kind}: {cause}\n"
            f"{cause}\n"
            f"Error: TorchAoQuantize on tensors destined for {key}. Ckpt contains: 1")


class _Model:
    """What from_pretrained returns, as far as _build reads it."""

    def __init__(self, order, torch):
        self._order, self._torch = order, torch
        self.generation_config = types.SimpleNamespace(eos_token_id=0)

    def modules(self):
        return iter(())

    def eval(self):
        return self

    def to(self, device):
        self._order.append(("to", str(device), self._torch.is_inference_mode_enabled()))
        return self


@pytest.fixture
def card(llm, tmp_path, monkeypatch):
    """_build on a CUDA card, every call that would reach it recorded in
    `order`. `plan` stands in for _weight_plan when set; `answer` is what
    from_pretrained returns (the loading info, or a callable)."""
    mod, torch = llm
    mm = sys.modules["comfy.model_management"]
    from transformers import AutoModelForCausalLM, AutoTokenizer
    order = []
    state = types.SimpleNamespace(order=order, mod=mod, torch=torch, plan=None, used=None,
                                  answer=None, quantised=None, kwargs=None,
                                  config=types.SimpleNamespace(model_type="q", attn_logit_softcapping=None))
    monkeypatch.setattr(mm, "get_torch_device", lambda: torch.device("cuda"))
    monkeypatch.setattr(mm, "load_models_gpu", lambda models, **kw: order.append(("announce",)))
    monkeypatch.setattr(mm, "soft_empty_cache", lambda *a, **k: order.append(("soft_empty_cache",)))
    real_collect = gc.collect
    monkeypatch.setattr(gc, "collect", lambda *a, **k: (order.append(("gc",)), real_collect(*a, **k))[1])
    monkeypatch.setattr(torch.cuda, "synchronize", lambda device=None: order.append(("synchronize", str(device))))
    for name in ("memory_allocated", "max_memory_allocated", "memory_reserved"):
        monkeypatch.setattr(torch.cuda, name, lambda device=None: 0)
    monkeypatch.setattr(torch.cuda, "reset_peak_memory_stats", lambda device=None: None)
    monkeypatch.setattr(mod._card, "room_for", lambda to_load, reserve, name, keep=None:
                        order.append(("room_for", to_load, reserve)))
    state.real_ram_for = mod._card.ram_for
    monkeypatch.setattr(mod._card, "ram_for", lambda incoming, key: order.append(("ram_for", incoming)))
    real_release = mod._card._release_wrapped_tensors
    monkeypatch.setattr(mod._card, "_release_wrapped_tensors",
                        lambda m: (order.append(("release",)), real_release(m))[1])
    monkeypatch.setattr(mod, "weights_path", lambda d: str(tmp_path))
    monkeypatch.setattr(mod, "_missing_requirements", lambda p: [])
    monkeypatch.setattr(mod, "_weight_bytes", lambda p: 7 * GB)
    monkeypatch.setattr(mod, "_read_config", lambda p: state.config)
    real_plan = mod._weight_plan

    def plan(*args):
        state.used = state.plan if state.plan is not None else real_plan(*args)
        return state.used

    monkeypatch.setattr(mod, "_weight_plan", plan)
    monkeypatch.setattr(mod, "_quantised_linears",
                        lambda hf: state.used.quantised if state.quantised is None else state.quantised)

    def from_pretrained(path, **kw):
        order.append(("from_pretrained", kw.get("device_map"), kw.get("output_loading_info"),
                      torch.is_inference_mode_enabled()))
        state.kwargs = kw
        if callable(state.answer):
            return state.answer()
        return _Model(order, torch), dict(state.answer or {})

    monkeypatch.setattr(AutoModelForCausalLM, "from_pretrained", staticmethod(from_pretrained))
    monkeypatch.setattr(AutoTokenizer, "from_pretrained",
                        staticmethod(lambda path: types.SimpleNamespace(eos_token_id=0, decode=lambda ids: "")))
    return state


def _quantised_plan(mod, quantised=5):
    return mod.WeightPlan("int4", object(), 6 * GB, 1 * GB, quantised, dict(STAGING))


def _steps(order):
    return [step[0] for step in order]


# ---------------------------------------------------------------------------
# The staged read.

def test_a_quantised_build_is_read_into_ram_trimmed_and_moved_onto_the_card_in_one(card):
    """The order of a quantised build on a CUDA card: room, the RAM check,
    the read with every top-level module on the CPU outside inference mode,
    the pool trimmed (collection, the card's queue drained, the cache
    emptied), the one move onto the card outside inference mode, the
    announcement."""
    mod, torch = card.mod, card.torch
    card.plan = _quantised_plan(mod)
    with torch.inference_mode():
        built = mod._build("Some--Model", as_published=False)
    assert _steps(card.order) == ["room_for", "ram_for", "from_pretrained", "gc", "synchronize",
                                  "soft_empty_cache", "to", "announce"]
    assert card.order[0] == ("room_for", 6 * GB, 1 * GB)
    assert card.order[1] == ("ram_for", 6 * GB)               # the quantised weights stand in RAM
    assert card.order[2] == ("from_pretrained", STAGING, True, False)
    assert card.kwargs["quantization_config"] is card.plan.quantization_config
    assert card.order[4] == ("synchronize", "cuda")
    assert card.order[6] == ("to", "cuda", False)              # outside inference mode
    assert built.weights == "int4"
    assert isinstance(built.patcher, mod._card.GoneWhenTakenOff)


@pytest.mark.parametrize("as_published, maker", [(True, None), (False, {"quant_method": "fp8"})])
def test_the_weights_as_published_still_go_straight_onto_the_card(card, as_published, maker):
    """As published, and a checkpoint its maker quantised (FP8, which
    _weight_plan reads as it is), keep the direct read: the card in the
    device map, inside inference mode, no RAM check, no trim and no move
    between the read and the announcement."""
    mod, torch = card.mod, card.torch
    if maker is not None:
        card.config = types.SimpleNamespace(model_type="q", attn_logit_softcapping=None,
                                            quantization_config=maker)
    with torch.inference_mode():
        built = mod._build("Some--Model", as_published=as_published)
    assert _steps(card.order) == ["room_for", "from_pretrained", "announce"]
    assert card.order[0] == ("room_for", 7 * GB, 0)
    assert card.order[1] == ("from_pretrained", {"": "cuda"}, True, True)
    assert "quantization_config" not in card.kwargs
    assert built.weights == "as published"


def test_the_plan_names_every_top_level_module_to_the_cpu_for_a_quantised_read(llm):
    """The staging map of a quantised plan has more than one entry, each the
    CPU: transformers quantises on the card and keeps the result in RAM
    only then (quantizers/quantizer_torchao.py validate_environment). The
    weights as published have none."""
    mod, torch = llm
    pytest.importorskip("torchao")
    from transformers import Qwen2Config
    config = Qwen2Config(vocab_size=512, hidden_size=256, intermediate_size=512, num_hidden_layers=2,
                         num_attention_heads=4, num_key_value_heads=2, max_position_embeddings=256)
    quantised = mod._weight_plan(config, False, 0, as_published=False)
    published = mod._weight_plan(config, False, 0, as_published=True)
    assert quantised.staging == STAGING
    assert published.staging == {}


def test_a_quantised_build_is_refused_when_ram_cannot_hold_its_weights(card, monkeypatch):
    """The quantised weights stand in RAM until they go onto the card: RAM
    and swap that cannot hold plan.card_bytes refuse the build before the
    read (_card.ram_for)."""
    mod = card.mod
    psutil = pytest.importorskip("psutil")
    monkeypatch.setattr(mod._card, "ram_for", card.real_ram_for)
    monkeypatch.setattr(psutil, "virtual_memory", lambda: types.SimpleNamespace(available=2 * GB))
    monkeypatch.setattr(psutil, "swap_memory", lambda: types.SimpleNamespace(free=1 * GB))
    card.plan = _quantised_plan(mod)
    with pytest.raises(RuntimeError) as e:
        mod._build("Some--Model", as_published=False)
    assert "Some--Model weighs 6.0 GB read into RAM" in str(e.value)
    assert "2.0 GB of RAM and 1.0 GB of swap are free" in str(e.value)
    assert "from_pretrained" not in _steps(card.order)


# ---------------------------------------------------------------------------
# The refusal of a build that is not as planned.

def test_a_build_with_fewer_quantised_layers_than_planned_is_refused_and_let_go(card):
    mod, torch = card.mod, card.torch
    card.plan = _quantised_plan(mod, quantised=5)
    card.quantised = 3
    read = []

    def answer():
        model = _Model(card.order, torch)
        read.append(weakref.ref(model))
        return model, {}

    card.answer = answer
    with torch.inference_mode(), pytest.raises(RuntimeError) as e:
        mod._build("Some--Model", as_published=False)
    message = str(e.value)
    assert "Some--Model was not read as planned" in message
    assert "3 of the 5 linear layers planned for int4 are quantised" in message
    assert "out of memory" not in message
    assert _steps(card.order) == ["room_for", "ram_for", "from_pretrained", "release", "gc",
                                  "synchronize", "soft_empty_cache"]
    assert read[0]() is None                                  # the build holds nothing of the read


def test_conversion_errors_in_the_loading_info_refuse_the_build_out_of_memory_first(card):
    """Where transformers returns its conversion errors in the loading info,
    a torchao run out of memory among them refuses the build with "out of
    memory" first, the tensor and its cause named."""
    mod, torch = card.mod, card.torch
    card.plan = _quantised_plan(mod)
    key = "model.layers.3.mlp.down_proj.weight"
    card.answer = {"conversion_errors": {key: _report(key, "CUDA out of memory. Tried to allocate 2.00 GiB")}}
    with torch.inference_mode(), pytest.raises(RuntimeError) as e:
        mod._build("Some--Model", as_published=False)
    message = str(e.value)
    assert message.startswith("out of memory on the card while Some--Model was read")
    assert "5 of the 5 linear layers planned for int4 are quantised" in message
    assert f"{key}: CUDA out of memory. Tried to allocate 2.00 GiB" in message
    assert "announce" not in _steps(card.order) and "to" not in _steps(card.order)
    assert _steps(card.order)[-4:] == ["release", "gc", "synchronize", "soft_empty_cache"]


def test_the_report_of_transformers_5_turns_its_bare_error_into_out_of_memory(card):
    """transformers 5.17 logs the conversion errors in its load report and
    raises a RuntimeError that names none of them. The build reads the
    report, lets go of what the read held (the traceback's frames cleared,
    collected, the pool trimmed) and refuses with "out of memory" first,
    which the DevServer's router reads as a card fault."""
    mod, torch = card.mod, card.torch
    card.plan = _quantised_plan(mod)
    key = "model.layers.0.mlp.gate_proj.weight"
    held = []

    def answer():
        weights = _Model(card.order, torch)                   # what the read holds when it raises
        held.append(weakref.ref(weights))
        logging.getLogger("transformers.modeling_utils").warning(
            "LOAD REPORT\n" + _report(key, "CUDA out of memory. Tried to allocate 2.00 GiB"))
        raise RuntimeError(TRANSFORMERS_CONVERSION_ERROR)

    card.answer = answer
    with torch.inference_mode(), pytest.raises(RuntimeError) as e:
        mod._build("Some--Model", as_published=False)
    message = str(e.value)
    assert message.startswith("out of memory on the card while Some--Model was read")
    assert "5 linear layers were planned for int4" in message
    assert f"transformers could not convert 1 tensors: {key}: CUDA out of memory" in message
    assert str(e.value.__cause__) == TRANSFORMERS_CONVERSION_ERROR
    assert held[0]() is None                                  # let go while the error is still held
    assert _steps(card.order)[-3:] == ["gc", "synchronize", "soft_empty_cache"]


def test_the_devservers_router_reads_the_refusal_for_lack_of_memory_as_a_card_fault(llm):
    """backend_router._is_card_fault answers a full card with "wait", not
    with a fallback chunk on the same card."""
    mod, torch = llm
    pytest.importorskip("flask")                               # the router's package imports the app
    from schemas.engine.backend_router import BackendRouter
    plan = _quantised_plan(mod)
    ran_out = mod._not_as_planned("Some--Model", plan, None, ["k: CUDA out of memory"], True)
    fewer = mod._not_as_planned("Some--Model", plan, 3, [], False)
    assert BackendRouter._is_card_fault(ran_out)
    assert not BackendRouter._is_card_fault(fewer)


def test_a_conversion_error_without_the_card_running_out_is_refused_without_out_of_memory(card):
    mod, torch = card.mod, card.torch
    card.plan = _quantised_plan(mod)
    key = "model.layers.1.self_attn.q_proj.weight"

    def answer():
        logging.getLogger("transformers.modeling_utils").warning(
            "LOAD REPORT\n" + _report(key, "shape mismatch", kind="ValueError"))
        raise RuntimeError(TRANSFORMERS_CONVERSION_ERROR)

    card.answer = answer
    with torch.inference_mode(), pytest.raises(RuntimeError) as e:
        mod._build("Some--Model", as_published=False)
    assert str(e.value).startswith("Some--Model was not read as planned")
    assert "out of memory" not in str(e.value)
    assert f"{key}: shape mismatch" in str(e.value)


def test_any_other_error_of_the_read_passes_unchanged_after_the_card_is_given_back(card):
    """CUDA's own out-of-memory error, raised by the read itself, keeps its
    type and its words; what the read held is let go first."""
    mod, torch = card.mod, card.torch
    card.plan = _quantised_plan(mod)
    raised = torch.OutOfMemoryError("CUDA out of memory. Tried to allocate 20.00 GiB")

    def answer():
        raise raised

    card.answer = answer
    with torch.inference_mode(), pytest.raises(torch.OutOfMemoryError) as e:
        mod._build("Some--Model", as_published=False)
    assert e.value is raised
    assert _steps(card.order)[-3:] == ["gc", "synchronize", "soft_empty_cache"]


# ---------------------------------------------------------------------------
# The room, as a load can take it.

class _Patcher:
    def __init__(self, size):
        self.size = size

    def loaded_size(self):
        return self.size


class _Loaded:
    """A model in comfy.model_management.current_loaded_models."""

    def __init__(self, device, size):
        self.model = _Patcher(size)
        self.device = device

    def is_dead(self):
        return False


@pytest.fixture
def pool(llm, monkeypatch):
    """A CUDA card whose allocator holds `dead` bytes it cannot hand out, and
    ComfyUI's accounting of it: get_free_memory counts the dead room as free
    (comfy/model_management.py), free_memory takes models off in turn until
    that count reaches what it is asked for."""
    mod, torch = llm
    card = sys.modules["ai4artsed_comfyui._card"]
    mm = sys.modules["comfy.model_management"]
    device = torch.device("cuda")
    state = types.SimpleNamespace(card=card, device=device, cuda_free=6 * GB, dead=5 * GB,
                                  asked=[], loaded=[], unload=True)
    monkeypatch.setattr(mm, "get_torch_device", lambda: device)
    monkeypatch.setattr(mm, "current_loaded_models", state.loaded)
    monkeypatch.setattr(torch.cuda, "is_available", lambda: True)
    monkeypatch.setattr(torch.cuda, "mem_get_info", lambda dev=None: (state.cuda_free, 32 * GB))
    monkeypatch.setattr(mm, "get_free_memory", lambda dev=None, torch_free_too=False: state.cuda_free + state.dead)

    def free_memory(memory_required, dev, keep_loaded=()):
        state.asked.append(memory_required)
        for lm in list(state.loaded):
            if lm in keep_loaded or memory_required - mm.get_free_memory(dev) <= 0 or not state.unload:
                continue
            state.loaded.remove(lm)
            state.cuda_free += lm.model.size

    monkeypatch.setattr(mm, "free_memory", free_memory)
    return state


def _needed(to_load):
    return math.ceil(to_load * 1.1)                          # the stubs reserve nothing beside it


def test_the_room_counts_what_the_driver_reports_free_on_a_cuda_card(pool, monkeypatch):
    card, torch = pool.card, sys.modules["torch"]
    assert card._usable_free_memory(pool.device) == 6 * GB    # not ComfyUI's 11 GB
    assert card._usable_free_memory(torch.device("cpu")) == 11 * GB
    monkeypatch.setattr(torch.cuda, "is_available", lambda: False)
    assert card._usable_free_memory(pool.device) == 11 * GB


def test_models_are_taken_off_for_the_dead_room_and_the_kept_one_stays(pool):
    """ComfyUI counts 11 GB free where 6 GB can be taken: asked for 8.8 GB,
    free_memory takes nothing off. room_for asks again for the dead room on
    top and gets the first model off; the kept model stays."""
    a, b, kept = (_Loaded(pool.device, s) for s in (4 * GB, 3 * GB, 8 * GB))
    pool.loaded.extend([a, b, kept])
    pool.card.room_for(8 * GB, 0, "Some--Model", keep=[kept])
    assert pool.asked == [_needed(8 * GB), _needed(8 * GB) + 5 * GB]
    assert pool.loaded == [b, kept]
    assert pool.cuda_free == 10 * GB


def test_the_second_asking_stops_when_free_memory_takes_nothing_off(pool):
    """A free_memory that takes nothing off ends the asking after one
    round; the refusal names the room the card has, not ComfyUI's count."""
    a, kept = _Loaded(pool.device, 4 * GB), _Loaded(pool.device, 8 * GB)
    pool.loaded.extend([a, kept])
    pool.unload = False
    with pytest.raises(RuntimeError) as e:
        pool.card.room_for(8 * GB, 0, "Some--Model", keep=[kept])
    assert pool.asked == [_needed(8 * GB), _needed(8 * GB) + 5 * GB]
    assert "out of memory on the card for Some--Model" in str(e.value)
    assert "6.0 GB free after every other model was taken off" in str(e.value)
    assert pool.loaded == [a, kept]


def test_nothing_is_asked_again_when_only_kept_models_are_loaded(pool):
    kept = _Loaded(pool.device, 8 * GB)
    pool.loaded.append(kept)
    with pytest.raises(RuntimeError) as e:
        pool.card.room_for(8 * GB, 0, "Some--Model", keep=[kept])
    assert pool.asked == [_needed(8 * GB)]
    assert "6.0 GB free" in str(e.value)
    assert pool.loaded == [kept]


def test_a_card_too_small_after_every_model_left_is_refused_with_what_it_has(pool):
    pool.cuda_free = 2 * GB
    a, b, kept = (_Loaded(pool.device, s) for s in (1 * GB, 1 * GB, 8 * GB))
    pool.loaded.extend([a, b, kept])
    with pytest.raises(RuntimeError) as e:
        pool.card.room_for(8 * GB, 0, "Some--Model", keep=[kept])
    assert pool.loaded == [kept]
    assert "4.0 GB free after every other model was taken off" in str(e.value)


# ---------------------------------------------------------------------------
# The hardening of the build window (UCD-751 A4 / UCD-752).

def test_a_build_whose_tokenizer_cannot_be_read_fails_before_the_card_is_touched(card, monkeypatch):
    """M1: the tokenizer is read before the weights and before the room is
    made, so a build that fails there has taken nothing off the card and
    read nothing onto it, and its error passes unchanged."""
    mod, torch = card.mod, card.torch
    from transformers import AutoTokenizer

    def refuse(path):
        raise ValueError("no tokenizer in the snapshot")

    monkeypatch.setattr(AutoTokenizer, "from_pretrained", staticmethod(refuse))
    with torch.inference_mode(), pytest.raises(ValueError) as e:
        mod._build("Some--Model", as_published=True)
    assert "no tokenizer in the snapshot" in str(e.value)
    assert card.order == []


def test_a_vision_build_whose_processor_cannot_be_read_fails_before_the_card(card, monkeypatch):
    """M1: a model with a vision tower reads its processor before its
    weights; a build that fails there touches nothing on the card."""
    mod, torch = card.mod, card.torch
    from transformers import AutoProcessor

    card.config = types.SimpleNamespace(model_type="q", attn_logit_softcapping=None,
                                        vision_config=object())

    def refuse(path):
        raise ValueError("no processor in the snapshot")

    monkeypatch.setattr(AutoProcessor, "from_pretrained", staticmethod(refuse))
    with torch.inference_mode(), pytest.raises(ValueError) as e:
        mod._build("Some--Model", as_published=True)
    assert "no processor in the snapshot" in str(e.value)
    assert card.order == []


def test_a_failure_between_the_read_and_the_announcement_lets_the_weights_go(card):
    """M1: between the read and the announcement the weights sit on the
    card unregistered; a build that fails there lets them go -- the
    wrapped tensors released, the pool trimmed -- and nothing of the read
    survives the traceback while the caller holds the error."""
    mod, torch = card.mod, card.torch
    card.plan = _quantised_plan(mod)
    held = []

    class _Failing(_Model):
        def eval(self):
            raise RuntimeError("eval failed")

    def answer():
        model = _Failing(card.order, torch)
        held.append(weakref.ref(model))
        return model, {}

    card.answer = answer
    with torch.inference_mode(), pytest.raises(RuntimeError) as e:
        mod._build("Some--Model", as_published=False)
    assert "eval failed" in str(e.value)
    assert held[0]() is None                                  # the traceback holds nothing of it
    steps = _steps(card.order)
    assert "announce" not in steps
    assert steps[-4:] == ["release", "gc", "synchronize", "soft_empty_cache"]


def test_a_failure_of_the_eos_decode_lets_the_weights_go_before_the_announcement(card, monkeypatch):
    """M1: the stop tokens are decoded before the model is announced, so a
    tokenizer that fails there refuses the build with its weights let go
    and nothing announced to ComfyUI."""
    mod, torch = card.mod, card.torch
    from transformers import AutoTokenizer

    def decode(ids):
        raise RuntimeError("decode failed")

    monkeypatch.setattr(AutoTokenizer, "from_pretrained",
                        staticmethod(lambda path: types.SimpleNamespace(eos_token_id=0, decode=decode)))
    card.plan = _quantised_plan(mod)
    with torch.inference_mode(), pytest.raises(RuntimeError) as e:
        mod._build("Some--Model", as_published=False)
    assert "decode failed" in str(e.value)
    steps = _steps(card.order)
    assert "announce" not in steps
    assert steps[-4:] == ["release", "gc", "synchronize", "soft_empty_cache"]


def test_the_read_runs_under_the_cards_own_device_context(card, monkeypatch):
    """H1a: on a CUDA card the read runs under ComfyUI's own device context
    (cuda_device_context), which sets torch's current device to the card
    for torchao's quantisation and restores it after the read."""
    mod, torch = card.mod, card.torch
    mm = sys.modules["comfy.model_management"]

    @contextlib.contextmanager
    def cuda_device_context(device):
        card.order.append(("ctx", str(device)))
        yield
        card.order.append(("ctx_exit",))

    monkeypatch.setattr(mm, "cuda_device_context", cuda_device_context, raising=False)
    card.plan = _quantised_plan(mod)
    with torch.inference_mode():
        mod._build("Some--Model", as_published=False)
    assert _steps(card.order) == ["room_for", "ram_for", "ctx", "from_pretrained", "ctx_exit",
                                  "gc", "synchronize", "soft_empty_cache", "to", "announce"]
    assert card.order[2] == ("ctx", "cuda")


def test_a_read_on_the_cpu_takes_no_device_context(card, monkeypatch):
    """H1a: only a CUDA card needs the device context; on the CPU the read
    runs without one. Where ComfyUI, or a test stub, has no
    cuda_device_context, the read runs as before (every other test here
    reads without it)."""
    mod, torch = card.mod, card.torch
    mm = sys.modules["comfy.model_management"]
    monkeypatch.setattr(mm, "get_torch_device", lambda: torch.device("cpu"))
    monkeypatch.setattr(mm, "cuda_device_context", raising=False,
                        value=lambda device: pytest.fail("no device context on the CPU"))
    with torch.inference_mode():
        built = mod._build("Some--Model", as_published=True)
    assert built.weights == "as published"
    assert _steps(card.order) == ["room_for", "from_pretrained", "announce"]


def test_a_checkpoint_published_quantised_is_read_as_it_is(card):
    """H1b: a checkpoint its maker quantised holds torchao's wrapper
    subclasses where the plan planned none; read as published it passes,
    for the layer count is the build's own to check only where the build
    quantises on the fly."""
    mod, torch = card.mod, card.torch
    card.plan = mod.WeightPlan("as published", None, 7 * GB)
    card.quantised = 4
    with torch.inference_mode():
        built = mod._build("Some--Model", as_published=True)
    assert built.weights == "as published"
    assert _steps(card.order) == ["room_for", "from_pretrained", "announce"]


def test_an_on_the_fly_quantised_build_with_more_layers_than_planned_is_refused(card):
    """H1b: a build that quantises on the fly is refused whenever its count
    does not match the plan -- more layers than planned hold more on the
    card than room was made for, fewer hold less."""
    mod, torch = card.mod, card.torch
    card.plan = _quantised_plan(mod, quantised=5)
    card.quantised = 7
    with torch.inference_mode(), pytest.raises(RuntimeError) as e:
        mod._build("Some--Model", as_published=False)
    assert "Some--Model was not read as planned" in str(e.value)
    assert "7 of the 5 linear layers planned for int4 are quantised" in str(e.value)
    assert "announce" not in _steps(card.order)


def test_the_load_report_takes_warnings_a_library_above_warning_would_keep(llm):
    """H2: TRANSFORMERS_VERBOSITY=error sets the library's logger above
    WARNING; the report holds its level down to WARNING for the read and
    restores it exactly after."""
    mod, torch = llm
    library = logging.getLogger("transformers")
    before = library.level
    library.setLevel(logging.ERROR)
    try:
        with mod._load_report() as messages:
            logging.getLogger("transformers.modeling_utils").warning("the card ran out")
        assert messages == ["the card ran out"]
        assert library.level == logging.ERROR
    finally:
        library.setLevel(before)


def test_the_load_report_restores_the_level_when_the_read_raises(llm):
    mod, torch = llm
    library = logging.getLogger("transformers")
    before = library.level
    library.setLevel(logging.ERROR)
    try:
        with pytest.raises(RuntimeError):
            with mod._load_report():
                raise RuntimeError("the read failed")
        assert library.level == logging.ERROR
    finally:
        library.setLevel(before)


def test_the_load_report_leaves_a_library_at_or_below_warning_alone(llm):
    mod, torch = llm
    library = logging.getLogger("transformers")
    before = library.level
    library.setLevel(logging.WARNING)
    try:
        with mod._load_report() as messages:
            logging.getLogger("transformers.modeling_utils").warning("the card ran out")
        assert messages == ["the card ran out"]
        assert library.level == logging.WARNING
    finally:
        library.setLevel(before)


def test_a_quiet_transformers_logger_still_names_the_cause_of_the_refused_read(card):
    """H2: with the library's logger at ERROR the report still names the
    tensor that could not be converted, and the refusal opens with the
    words the DevServer's router reads a card fault by."""
    mod, torch = card.mod, card.torch
    library = logging.getLogger("transformers")
    before = library.level
    library.setLevel(logging.ERROR)
    try:
        card.plan = _quantised_plan(mod)
        key = "model.layers.0.mlp.down_proj.weight"
        held = []

        def answer():
            weights = _Model(card.order, torch)
            held.append(weakref.ref(weights))
            logging.getLogger("transformers.modeling_utils").warning(
                "LOAD REPORT\n" + _report(key, "CUDA out of memory. Tried to allocate 2.00 GiB"))
            raise RuntimeError(TRANSFORMERS_CONVERSION_ERROR)

        card.answer = answer
        with torch.inference_mode(), pytest.raises(RuntimeError) as e:
            mod._build("Some--Model", as_published=False)
        message = str(e.value)
        assert message.startswith("out of memory on the card while Some--Model was read")
        assert f"{key}: CUDA out of memory. Tried to allocate 2.00 GiB" in message
        assert held[0]() is None
        assert library.level == logging.ERROR
    finally:
        library.setLevel(before)
