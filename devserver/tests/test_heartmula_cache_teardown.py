"""HeartMuLa static KV-cache and causal-mask teardown (UCD-765).

GPU-free verification that `_heartmula.generate`:
1. Tears down backbone/decoder static KV caches and causal masks immediately
   after `pipe._forward` and BEFORE `pipe.codec.detokenize` runs.
2. Tears them down in `finally:` when `_forward` raises or is interrupted.
3. Allows consecutive runs switching `cfg_scale` (batch size 2 <-> 1) without
   `torchtune`'s `MultiHeadAttention.setup_cache` skipping or crashing.
"""
import importlib
import sys
import threading
import types
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_local_llm_finite import llm  # noqa: F401


class _FakeAttn(object):
    pass


def _make_fake_mula(torch):
    class FakeAttn(torch.nn.Module):
        def __init__(self):
            super().__init__()
            self.kv_cache = None
            self.cache_enabled = False
            self.batch_sizes_seen = []

        def setup_cache(self, batch_size):
            if self.kv_cache is not None:
                # Mirror torchtune: refuses to replace existing cache
                return
            self.kv_cache = torch.zeros((batch_size, 4, 4))
            self.cache_enabled = True
            self.batch_sizes_seen.append(batch_size)

    class FakeSub(torch.nn.Module):
        def __init__(self):
            super().__init__()
            self.attn = FakeAttn()

    class FakeMula(torch.nn.Module):
        def __init__(self):
            super().__init__()
            self.backbone = FakeSub()
            self.decoder = FakeSub()

        def setup_caches(self, bs):
            self.backbone.attn.setup_cache(bs)
            self.decoder.attn.setup_cache(bs)
            self.register_buffer("backbone_causal_mask", torch.ones((4, 4)))
            self.register_buffer("decoder_causal_mask", torch.ones((2, 2)))

        def generate_frame(self, *args, **kwargs):
            return torch.zeros((1, 8), dtype=torch.long)

    return FakeMula()


def _make_fake_pipe(torch, mula, *, fail_in_forward=False):
    events = []

    class FakeVQ:
        codebook_size = 8192

    class FakeFM:
        vq_embed = FakeVQ()

    class FakeCodec:
        flow_matching = FakeFM()

        def detokenize(self, frames):
            # Must observe torn-down KV caches & masks BEFORE detokenize runs
            events.append({
                "stage": "detokenize",
                "backbone_kv": mula.backbone.attn.kv_cache,
                "decoder_kv": mula.decoder.attn.kv_cache,
                "backbone_enabled": mula.backbone.attn.cache_enabled,
                "has_bb_mask": "backbone_causal_mask" in mula._buffers,
                "has_dec_mask": "decoder_causal_mask" in mula._buffers,
            })
            return torch.zeros((1, 4800), dtype=torch.float32)

    class FakePipe:
        def __init__(self):
            self.mula = mula
            self.codec = FakeCodec()
            self.mula_device = None
            self.codec_device = None

        def preprocess(self, data, cfg_scale=3.0):
            return {"cfg_scale": cfg_scale}

        def _forward(self, model_inputs, max_audio_length_ms=240_000,
                     temperature=1.0, topk=70, cfg_scale=3.0):
            bs = 2 if cfg_scale != 1.0 else 1
            self.mula.setup_caches(bs)
            # Mirror torchtune KVCache.update batch-size assertion
            assert self.mula.backbone.attn.kv_cache.shape[0] == bs, (
                f"batch mismatch: cache={self.mula.backbone.attn.kv_cache.shape[0]} vs {bs}"
            )
            self.mula.generate_frame()
            if fail_in_forward:
                raise RuntimeError("interrupted mid-song")
            return {"frames": torch.zeros((1, 8, 10), dtype=torch.long)}

    return FakePipe(), events


def _load_heartmula(llm):
    _, torch = llm
    mod = importlib.import_module("ai4artsed_comfyui._heartmula")
    return mod, torch


def test_teardown_runs_before_detokenize_and_allows_cfg_switches(llm, monkeypatch):
    hm, torch = _load_heartmula(llm)
    card = hm._card
    mula = _make_fake_mula(torch)
    pipe, events = _make_fake_pipe(torch, mula)
    held = types.SimpleNamespace(
        key="heartmula-3b/3B",
        lock=threading.Lock(),
        extra={"pipe": pipe},
        weight_bytes=0,
    )
    monkeypatch.setattr(hm, "get_built", lambda d, v: held)
    monkeypatch.setattr(card, "on_card", lambda h, r, k: torch.device("cpu"))
    monkeypatch.setattr(card, "interrupted", lambda: None)

    for cfg in (3.0, 1.0, 3.0):
        out = hm.generate("heartmula-3b", "la la", "pop", cfg_scale=cfg)
        assert out["sample_rate"] == 48000

    assert len(events) == 3
    for ev in events:
        assert ev["backbone_kv"] is None
        assert ev["decoder_kv"] is None
        assert ev["backbone_enabled"] is False
        assert ev["has_bb_mask"] is False
        assert ev["has_dec_mask"] is False
    # Prove fresh batch-size caches were built cleanly for cfg 3.0 -> 1.0 -> 3.0
    assert mula.backbone.attn.batch_sizes_seen == [2, 1, 2]
    assert mula.decoder.attn.batch_sizes_seen == [2, 1, 2]


def test_teardown_runs_in_finally_on_error_or_interrupt(llm, monkeypatch):
    hm, torch = _load_heartmula(llm)
    card = hm._card
    mula = _make_fake_mula(torch)
    pipe, _ = _make_fake_pipe(torch, mula, fail_in_forward=True)
    held = types.SimpleNamespace(
        key="heartmula-3b/3B",
        lock=threading.Lock(),
        extra={"pipe": pipe},
        weight_bytes=0,
    )
    monkeypatch.setattr(hm, "get_built", lambda d, v: held)
    monkeypatch.setattr(card, "on_card", lambda h, r, k: torch.device("cpu"))
    monkeypatch.setattr(card, "interrupted", lambda: None)

    with pytest.raises(RuntimeError, match="interrupted mid-song"):
        hm.generate("heartmula-3b", "la la", "pop", cfg_scale=3.0)

    assert mula.backbone.attn.kv_cache is None
    assert mula.decoder.attn.kv_cache is None
    assert mula.backbone.attn.cache_enabled is False
    assert "backbone_causal_mask" not in mula._buffers
    assert "decoder_causal_mask" not in mula._buffers


def test_teardown_runs_even_if_generate_frame_patch_was_removed(llm, monkeypatch):
    hm, torch = _load_heartmula(llm)
    card = hm._card
    mula = _make_fake_mula(torch)
    pipe, _ = _make_fake_pipe(torch, mula, fail_in_forward=True)
    orig_forward = pipe._forward

    def forward_that_deletes_patch(*args, **kwargs):
        mula.__dict__.pop("generate_frame", None)
        return orig_forward(*args, **kwargs)

    pipe._forward = forward_that_deletes_patch
    held = types.SimpleNamespace(
        key="heartmula-3b/3B",
        lock=threading.Lock(),
        extra={"pipe": pipe},
        weight_bytes=0,
    )
    monkeypatch.setattr(hm, "get_built", lambda d, v: held)
    monkeypatch.setattr(card, "on_card", lambda h, r, k: torch.device("cpu"))
    monkeypatch.setattr(card, "interrupted", lambda: None)

    with pytest.raises(RuntimeError, match="interrupted mid-song"):
        hm.generate("heartmula-3b", "la la", "pop", cfg_scale=3.0)

    assert mula.backbone.attn.kv_cache is None
    assert mula.decoder.attn.kv_cache is None
    assert "backbone_causal_mask" not in mula._buffers
