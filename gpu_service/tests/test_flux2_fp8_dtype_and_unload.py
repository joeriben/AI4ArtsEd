"""FLUX.2 in fp8 names its compute dtype, and an unload returns the memory.

Finding E of the out-of-memory test of 2026-11-11 had two halves.

The first image on FLUX.2 [dev] ended with "float != c10::BFloat16" at the
transformer's context embedder. The fp8 branch of the loader, which is the
default, loaded the text encoder without a compute dtype; it computed in
float32 and handed its embeddings to a transformer computing in bf16. The
bf16 branch named the dtype on both.

After the unload the book had lost the entry while the megabytes stayed on
the card. A pipeline with offload hooks holds itself in reference cycles;
`torch.cuda.empty_cache()` returns only memory no tensor holds any more, and
nothing ran the collection before it.

No model, no card: the loader's `from_pretrained` calls are recorded by
stand-ins, and the unloaded "pipeline" is an object in a cycle whose death a
weak reference observes.
"""

import asyncio
import gc
import os
import sys
import types
import weakref

import pytest

GPU_SERVICE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if GPU_SERVICE_DIR not in sys.path:
    sys.path.insert(0, GPU_SERVICE_DIR)

import torch  # noqa: E402

import config  # noqa: E402
from services.diffusers_backend import DiffusersImageGenerator  # noqa: E402

MODEL = "black-forest-labs/FLUX.2-dev"


class _Recorder:
    """A class whose from_pretrained notes what it was asked for."""

    def __init__(self, name, calls):
        self.name = name
        self.calls = calls

    def from_pretrained(self, model_id, **kwargs):
        self.calls.append((self.name, kwargs))
        return types.SimpleNamespace(loaded=self.name)


class _Pipe:
    def __init__(self, **parts):
        self.parts = parts
        self.offloaded = False

    def enable_model_cpu_offload(self):
        self.offloaded = True


@pytest.fixture
def loader_calls(monkeypatch):
    calls = []
    diffusers = types.ModuleType("diffusers")
    diffusers.Flux2Pipeline = _Pipe
    for name in ("Flux2Transformer2DModel", "AutoencoderKLFlux2",
                 "FlowMatchEulerDiscreteScheduler"):
        setattr(diffusers, name, _Recorder(name, calls))
    diffusers.TorchAoConfig = lambda inner: ("diffusers-quant", inner)
    transformers = types.ModuleType("transformers")
    for name in ("AutoModelForImageTextToText", "PixtralProcessor"):
        setattr(transformers, name, _Recorder(name, calls))
    transformers.TorchAoConfig = lambda inner: ("transformers-quant", inner)
    torchao = types.ModuleType("torchao")
    quantization = types.ModuleType("torchao.quantization")
    quantization.Float8WeightOnlyConfig = lambda: "fp8"
    quantization.Int8WeightOnlyConfig = lambda version=None: f"int8-v{version}"
    torchao.quantization = quantization
    monkeypatch.setitem(sys.modules, "diffusers", diffusers)
    monkeypatch.setitem(sys.modules, "transformers", transformers)
    monkeypatch.setitem(sys.modules, "torchao", torchao)
    monkeypatch.setitem(sys.modules, "torchao.quantization", quantization)
    return calls


def _load(monkeypatch, quantize):
    monkeypatch.setattr(config, "DIFFUSERS_FLUX2_QUANTIZE", quantize)
    backend = DiffusersImageGenerator()
    return backend._load_flux2_pipeline(MODEL, {})


@pytest.mark.parametrize("quantize", ["fp8", "bf16"])
def test_transformer_and_text_encoder_compute_in_the_same_named_dtype(
        monkeypatch, loader_calls, quantize):
    pipe = _load(monkeypatch, quantize)
    by_name = {name: kwargs for name, kwargs in loader_calls}
    assert by_name["Flux2Transformer2DModel"]["torch_dtype"] is torch.bfloat16
    assert by_name["AutoModelForImageTextToText"]["torch_dtype"] is torch.bfloat16
    assert by_name["AutoencoderKLFlux2"]["torch_dtype"] is torch.bfloat16
    assert pipe.offloaded


def test_fp8_still_quantizes_both_models(monkeypatch, loader_calls):
    _load(monkeypatch, "fp8")
    by_name = {name: kwargs for name, kwargs in loader_calls}
    assert by_name["Flux2Transformer2DModel"]["quantization_config"] == (
        "diffusers-quant", "fp8")
    assert by_name["AutoModelForImageTextToText"]["quantization_config"] == (
        "transformers-quant", "int8-v2")


class _CyclicPipeline:
    """Holds itself the way a pipeline with offload hooks does."""

    def __init__(self):
        self.hook = types.SimpleNamespace(pipeline=self)


def test_unload_collects_a_pipeline_that_holds_itself(monkeypatch):
    # unload_model synchronizes the card when there is one, and that opens a
    # CUDA context; this test stays off the card.
    monkeypatch.setattr(torch.cuda, "is_available", lambda: False)
    backend = DiffusersImageGenerator()
    pipe = _CyclicPipeline()
    gone = weakref.ref(pipe)
    backend._pipelines[MODEL] = pipe
    backend._current_model = MODEL
    backend._model_vram_mb[MODEL] = 33000
    del pipe
    was_enabled = gc.isenabled()
    gc.disable()        # no collection the unload did not run itself
    try:
        assert asyncio.run(backend.unload_model(MODEL)) is True
        assert gone() is None
    finally:
        if was_enabled:
            gc.enable()
    assert MODEL not in backend._pipelines
    assert MODEL not in backend._model_vram_mb
    assert backend._current_model is None
