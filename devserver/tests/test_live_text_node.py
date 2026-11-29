#!/usr/bin/env python3
"""The played text, package side: the controls a run reads before every
token (_live_controls), the temperature that replaces the built-in one, the
steering hook that takes its strengths at every call, and a whole run in
both modes on a model that writes from a script.

No card, no weights: the model is a torch module whose generate draws the
tokens it is handed, through the hooks, processors and stopping criteria the
run installs, the way transformers' sampling loop calls them.

Run: python3 -m pytest devserver/tests/test_live_text_node.py -q
"""
from __future__ import annotations

import hashlib
import json
import os
import random
import sys
import types
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from file_modules import REPO  # noqa: E402
from test_text_probes import package  # noqa: E402,F401  (the fixture: the package with ComfyUI stubbed)

PACKAGE = REPO / "comfyui_nodes" / "ai4artsed_comfyui"


@pytest.fixture
def store(package):
    live = sys.modules["ai4artsed_comfyui._live_controls"]
    live._runs.clear()
    live._pending.clear()
    live._closed.clear()
    live._touched.clear()
    return live


# ---------------------------------------------------------------------------
# The store

def test_the_store_opens_reads_writes_and_closes_a_run(store):
    opened = store.open("r1", {"temperature": 0.5, "strengths": {"t": 0.7}}, ["t", "e"])
    assert opened == {"temperature": 0.5, "tempo": 0.0, "strengths": {"t": 0.7, "e": 0.0},
                      "shares": {"t": 1.0, "e": 1.0}}
    assert store.put("r1", {"strengths": {"e": 0.2, "x": 1.0}, "tempo": 4}) == "running"
    assert store.get("r1") == {"temperature": 0.5, "tempo": 4.0, "strengths": {"t": 0.7, "e": 0.2},
                               "shares": {"t": 1.0, "e": 1.0}}
    reading = store.get("r1")
    reading["strengths"]["t"] = 9
    assert store.get("r1")["strengths"]["t"] == 0.7, "get hands out a copy"
    store.close("r1")
    assert store.put("r1", {"temperature": 1.0}) == "closed"
    with pytest.raises(KeyError):
        store.get("r1")


def test_every_value_is_clamped_and_what_is_no_number_is_left_out(store):
    store.open("r2", {}, ["t"])
    store.put("r2", {"temperature": 9, "tempo": -3, "strengths": {"t": 4}})
    assert store.get("r2") == {"temperature": 2.0, "tempo": 0.0, "strengths": {"t": 1.0},
                               "shares": {"t": 1.0}}
    store.put("r2", {"temperature": "hot", "tempo": True, "strengths": {"t": float("nan")}})
    assert store.get("r2") == {"temperature": 2.0, "tempo": 0.0, "strengths": {"t": 1.0},
                               "shares": {"t": 1.0}}


@pytest.mark.parametrize("given, kept", [(1e-40, 0.0), (1e-300, 0.0), (5e-4, 0.0),
                                          (1e-3, 1e-3), (0.0, 0.0)])
def test_a_temperature_too_small_to_divide_by_is_the_most_probable_token(store, given, kept):
    store.open("rt", {"temperature": given}, [])
    assert store.get("rt")["temperature"] == kept
    store.put("rt", {"temperature": 0.5})
    store.put("rt", {"temperature": given})
    assert store.get("rt")["temperature"] == kept


def test_a_control_moved_while_the_run_waits_is_the_one_it_starts_with(store):
    assert store.put("r3", {"temperature": 1.4}) == "pending"
    assert store.put("r3", {"strengths": {"t": 0.9}}) == "pending"
    opened = store.open("r3", {"temperature": 0.3, "strengths": {"t": 0.1, "e": 0.5}}, ["t", "e"])
    assert opened == {"temperature": 1.4, "tempo": 0.0, "strengths": {"t": 0.9, "e": 0.5},
                      "shares": {"t": 1.0, "e": 1.0}}


def test_a_run_id_is_letters_digits_and_dashes(store):
    with pytest.raises(ValueError):
        store.open("../x", {}, [])
    assert not store.valid_run_id("") and store.valid_run_id("a-B_9")


def test_pending_entries_are_bounded(store, monkeypatch):
    monkeypatch.setattr(store, "MAX_PENDING", 3)
    for i in range(6):
        store.put(f"p{i}", {"temperature": 1.0})
    assert list(store._pending) == ["p3", "p4", "p5"]


def test_a_number_too_large_for_a_float_is_left_out_and_keeps_what_waits(store):
    assert store.put("o1", {"temperature": 0.3}) == "pending"
    assert store.put("o1", {"tempo": 10 ** 400}) == "pending"
    assert store._pending["o1"][1] == {"temperature": 0.3}
    store.open("o1", {"strengths": {"t": 10 ** 400}}, ["t"])
    assert store.get("o1") == {"temperature": 0.3, "tempo": 0.0, "strengths": {"t": 0.0},
                               "shares": {"t": 1.0}}


def test_a_pace_above_zero_is_at_least_the_slowest_one(store):
    store.open("f1", {"tempo": 1e-9}, [])
    assert store.get("f1")["tempo"] == store.TEMPO_MIN_PACED
    store.put("f1", {"tempo": 0})
    assert store.get("f1")["tempo"] == 0.0


def test_a_pending_entry_keeps_a_bounded_number_of_axes(store, monkeypatch):
    monkeypatch.setattr(store, "MAX_PENDING_STRENGTHS", 2)
    for i in range(5):
        store.put("c1", {"strengths": {f"a{i}": 0.5}})
    store.put("c1", {"strengths": {"a0": 0.9}})
    assert store._pending["c1"][1]["strengths"] == {"a0": 0.9, "a1": 0.5}


def test_a_run_refused_before_it_opened_is_closed_and_an_open_one_stays(store):
    store.put("x1", {"temperature": 0.3})
    store.refuse("x1")
    assert store.put("x1", {}) == "closed"
    store.open("x2", {}, [])
    store.refuse("x2")
    assert store.put("x2", {}) == "running"


def test_a_write_from_outside_is_a_sign_of_life_and_the_schedule_is_none(store, monkeypatch):
    clock = [100.0]
    monkeypatch.setattr(store, "time", types.SimpleNamespace(monotonic=lambda: clock[0]))
    store.open("l1", {}, [])
    clock[0] = 130.0
    assert store.silent_for("l1") == 30.0
    store.put("l1", {"temperature": 0.5}, touch=False)
    assert store.silent_for("l1") == 30.0
    store.put("l1", {})
    assert store.silent_for("l1") == 0.0
    store.close("l1")
    assert store.silent_for("l1") == 0.0


# ---------------------------------------------------------------------------
# Temperature, schedule, hook, segments, pieces

def _step(probes, store, run_id, controls, schedule=()):
    store.open(run_id, controls, ["t"])
    return probes._Step(run_id, list(schedule))


def test_the_played_temperature_divides_and_zero_keeps_one_token(package, store):
    probes, torch = package
    step = _step(probes, store, "t1", {"temperature": 1.0})
    step.begin()
    scores = torch.tensor([[1.0, 3.0, -2.0]])
    proc = probes._PlayedTemperature(step)
    assert torch.equal(proc(None, scores), scores)
    store.put("t1", {"temperature": 2.0})
    step.begin()
    assert torch.allclose(proc(None, scores), scores / 2)
    store.put("t1", {"temperature": 0.0})
    step.begin()
    out = proc(None, scores)
    assert out[0, 1] == 3.0 and torch.isinf(out[0, 0]) and torch.isinf(out[0, 2])


def test_a_schedule_entry_acts_from_its_token_on(package, store):
    probes, _ = package
    step = _step(probes, store, "t2", {"temperature": 0.8},
                 [{"at_token": 2, "controls": {"temperature": 0.0}}])
    seen = []
    for _ in range(4):
        step.begin()
        seen.append((step.drawing, step.current["temperature"]))
        step.drawn()
    assert seen == [(0, 0.8), (1, 0.8), (2, 0.0), (3, 0.0)]


def test_the_hook_with_a_constant_is_the_computation_steered_always_made(package):
    probes, torch = package
    torch.manual_seed(0)
    vec = torch.randn(1, 1, 8)
    for dtype in (torch.float32, torch.bfloat16):
        hidden = torch.randn(1, 5, 8).to(dtype)
        before = hidden + 1.5 * vec.to(hidden.dtype)          # the hook as it stood
        hook = probes.steering_hook(lambda: [(1.5, vec)])
        assert torch.equal(hook(None, None, hidden), before)
        out = hook(None, None, (hidden, "rest"))
        assert torch.equal(out[0], before) and out[1] == "rest"
    assert probes.steering_hook(lambda: [(0.0, vec)])(None, None, hidden) is None


def test_two_terms_add_both_directions(package):
    probes, torch = package
    a, b = torch.tensor([[[1.0, 0.0]]]), torch.tensor([[[0.0, 1.0]]])
    out = probes.steering_hook(lambda: [(2.0, a), (0.5, b)])(None, None, torch.zeros(1, 1, 2))
    assert out.tolist() == [[[2.0, 0.5]]]


@pytest.mark.parametrize("piece, closes", [
    (".", True), ('."', True), ("!", True), ("?»", True), ("…", True), (" end.)", True),
    ("\n", True), ("word\n", True), (" word", False), ("“", False), (",", False), ("", False),
])
def test_a_segment_closes_at_a_sentence_end_behind_quotes_and_at_a_line_end(package, piece, closes):
    probes, _ = package
    assert probes.closes_a_segment(piece) is closes


@pytest.mark.parametrize("before, piece, closes", [
    ("Am ", "3.", False), ("2025 fuhr ", " Dr.", False), (" Müller", " ca.", False),
    ("12,5 km", " bzw.", False), ("Gallen,", " d.", False), ("Siehe", " www.", False),
    ("Version 2", ".", False), ("Dann ist er", " da.", True), ("„Ja", ".“", True),
    ("**Wichtig", ".**", True), ("„Komm her", "!“", True), ("Er sagte", ' "Nein."', True),
])
def test_a_period_after_a_number_a_letter_or_an_abbreviation_ends_no_segment(
        package, before, piece, closes):
    probes, _ = package
    assert probes.closes_a_segment(piece, before) is closes


def test_a_think_block_the_template_opens_is_closed_empty(package):
    probes, _ = package
    assert probes._think_closed("<a>Assistant\n<think>\n") == "<a>Assistant\n<think>\n</think>\n\n"
    assert probes._think_closed("<a>Assistant\n") == "<a>Assistant\n"


def test_a_character_split_over_two_tokens_is_held_until_it_is_whole(package):
    probes, _ = package

    class _T:
        table = {1: " Ha", 2: "<half>", 3: "<rest>", 4: " da", 9: "<eos>"}

        def decode(self, ids, skip_special_tokens=True):
            text = "".join(self.table[i] for i in ids if not (skip_special_tokens and i == 9))
            return text.replace("<half><rest>", "ü").replace("<half>", "�").replace("<rest>", "�")

    detok = probes._Detok(_T())
    assert [detok.feed(i) for i in (1, 2, 3, 4, 9)] == [" Ha", "", "ü", " da", ""]


def test_a_token_that_adds_no_text_keeps_the_text_before_it_in_the_window(package):
    probes, _ = package

    class _Strip:
        """A decoder with a Strip step: the leading space of the first piece goes."""
        table = {1: " Hallo", 2: " Welt", 9: "", 4: " Haus"}

        def decode(self, ids, skip_special_tokens=True):
            return "".join(self.table[i] for i in ids).lstrip()

    detok = probes._Detok(_Strip())
    assert "".join(detok.feed(i) for i in (1, 2, 9, 4)) == "Hallo Welt Haus"


# ---------------------------------------------------------------------------
# A whole run on a model that writes from a script

EOS = 7
VOCAB = {1: " Es", 2: " war", 3: ".", 4: " Dann", 5: "!", 6: "\n",
         8: " The same long sentence goes here again.",
         10: "<think>", 11: " hm", 12: "</think>", 13: "森", 14: "林", 15: "Dann"}


class _Tok:
    eos_token_id = EOS
    pad_token_id = None

    def __init__(self):
        self.rendered = []      # the messages of every render
        self.encoded = []       # every text tokenized without special tokens

    def apply_chat_template(self, messages, add_generation_prompt=True, tokenize=False,
                            enable_thinking=True):
        assert add_generation_prompt and not tokenize and enable_thinking is False
        self.rendered.append(messages)
        return "".join(f"<{m['role']}>{m['content']}" for m in messages) + "<a>"

    def __call__(self, text, add_special_tokens=True, return_tensors=None):
        import torch
        ids = [100 + ord(c) % 50 for c in text]
        if return_tensors == "pt":
            if not add_special_tokens:
                self.encoded.append(text)
            return {"input_ids": torch.tensor([ids])}
        return types.SimpleNamespace(input_ids=ids)

    def decode(self, ids, skip_special_tokens=True):
        return "".join(VOCAB.get(int(i), "") for i in ids if not (skip_special_tokens and int(i) == EOS))


def _hf(torch, script, dim=4, layers=3, fill=None):
    from transformers import GenerationConfig

    class _HF(torch.nn.Module):
        def __init__(self):
            super().__init__()
            self.p = torch.nn.Parameter(torch.zeros(1))
            self.model = torch.nn.Module()
            self.model.layers = torch.nn.ModuleList([torch.nn.Identity() for _ in range(layers)])
            self.generation_config = GenerationConfig(temperature=0.6, top_k=20, top_p=0.95,
                                                      do_sample=True)
            self.script = list(script)
            self.calls, self.pushes, self.scored = [], [], []

        def forward(self, input_ids):
            h = fill(input_ids) if fill is not None else torch.zeros(1, input_ids.shape[1], dim)
            for layer in self.model.layers:
                h = layer(h)
            self.pushes.append(h[0, -1].clone())
            return h

        def generate(self, input_ids, attention_mask=None, generation_config=None,
                     logits_processor=None, stopping_criteria=None):
            self.calls.append(generation_config)
            ids = input_ids
            for _ in range(generation_config.max_new_tokens):
                self(ids)
                token = self.script.pop(0)
                scores = torch.zeros((1, 200))
                scores[0, token] = 5.0
                scores = logits_processor(ids, scores)
                self.scored.append(scores.clone())
                ids = torch.cat([ids, torch.tensor([[token]])], dim=1)
                done = bool(stopping_criteria(ids, scores).any())
                if token in generation_config.eos_token_id or done:
                    break
            return ids

    return _HF()


class _NoBooking:
    def __init__(self, *a, **k):
        pass

    def first_reserve(self):
        return 0

    def __call__(self, input_ids, scores, **kwargs):
        import torch
        return torch.zeros((input_ids.shape[0],), dtype=torch.bool)


def _wire(probes, torch, monkeypatch, hf, tok):
    built = types.SimpleNamespace(
        dir_name="Some--Model", tokenizer=tok, processor=None, vision=False,
        config=types.SimpleNamespace(num_hidden_layers=3, hidden_size=4),
        module=types.SimpleNamespace(hf=hf), eos_ids=(EOS,), lock=__import__("threading").Lock())
    def get_built(dir_name, *, as_published):
        assert as_published, "the played text reads the weights as published"
        return built
    monkeypatch.setattr(probes, "get_built", get_built)
    monkeypatch.setattr(probes, "_on_card", lambda b, r: torch.device("cpu"))
    monkeypatch.setattr(probes, "_kv_cache_bytes", lambda c, n: 0)
    monkeypatch.setattr(probes, "CacheBooking", _NoBooking)
    # Kept directions under the stub's user directory, named by the pairs and
    # the layer alone: the weights of a model folder are their own test.
    user = sys.modules["folder_paths"].get_user_directory()

    def direction_path(dir_name, pairs, layer):
        key = json.dumps([dir_name, layer, [[p["positive"], p["negative"]] for p in pairs]])
        return os.path.join(user, "directions", hashlib.sha256(key.encode()).hexdigest() + ".pt")

    monkeypatch.setattr(probes, "_direction_path", direction_path)
    return built


AXES = [{"id": "t", "word": "Spannung"}, {"id": "e", "word": "Emotion"}]


def test_injection_writes_the_line_anew_at_the_next_word_once_a_value_moved(
        package, store, monkeypatch):
    """The value moves after "."; " Dann", the next word, was drawn under
    the old line and is taken back, and the next generation draws it again
    under the new one. The script holds it twice for that reason."""
    probes, torch = package
    tok = _Tok()
    hf = _hf(torch, [1, 2, 3, 4, 4, EOS])
    _wire(probes, torch, monkeypatch, hf, tok)

    def on_token(token):
        if token["text"] == ".":
            store.put("inj", {"strengths": {"t": 1.0}})

    out = probes.performed(
        "Some--Model", "injection", "Schreibe den Text weiter.", "Am Anfang", AXES,
        {"temperature": 0.5, "strengths": {"t": 0.7, "e": 0.2}}, "inj", 5,
        on_token=on_token, schedule=[{"at_token": 1, "controls": {"temperature": 0.0}}],
        line_item="{word}: {value} von 10.", context_tokens=4096)

    systems = [m[0]["content"] for m in tok.rendered]
    assert systems == ["Schreibe den Text weiter.\n\nSpannung: 7 von 10. Emotion: 2 von 10.",
                       "Schreibe den Text weiter.\n\nSpannung: 10 von 10. Emotion: 2 von 10."]
    # The text so far, without the word taken back, and the new line at the
    # place it holds from; the first line stood at the start.
    assert tok.encoded[0].endswith("<a>[Spannung: 7 von 10. Emotion: 2 von 10.]")
    assert tok.encoded[1].endswith("<a> Es war. [Spannung: 10 von 10. Emotion: 2 von 10.]")
    assert [t["text"] for t in out["tokens"]] == [" Es", " war", ".", " Dann"]
    assert [t["closes"] for t in out["tokens"]] == [False, False, True, False]
    assert [t["index"] for t in out["tokens"]] == [0, 1, 2, 3]
    assert [t["controls"]["temperature"] for t in out["tokens"]] == [0.5, 0.0, 0.0, 0.0]
    assert [t["controls"]["strengths"]["t"] for t in out["tokens"]] == [0.7, 0.7, 0.7, 1.0]
    assert out["finish_reason"] == "stop" and out["seed"] == 5 and len(hf.calls) == 2
    # The first token drawn at 0.5, the second at temperature 0: one token left.
    assert hf.scored[0][0, 1].item() == 10.0
    assert torch.isinf(hf.scored[1][0, 0]) and hf.scored[1][0, 2].item() == 5.0
    for config in hf.calls:
        assert (config.temperature, config.top_k, config.top_p, config.do_sample) == (1.0, 0, 1.0, True)
        assert config.cache_implementation == "dynamic" and config.eos_token_id == [EOS]
    assert hf.calls[0].max_new_tokens == 4096 - len(tok.encoded[0])
    assert store.put("inj", {}) == "closed" and not hf._forward_pre_hooks


def test_in_a_text_without_spaces_every_character_is_a_word_boundary(package, store, monkeypatch):
    """Chinese: no piece begins with white space. The value moves after
    "森"; "林" was drawn under the old line and is taken back."""
    probes, torch = package
    tok = _Tok()
    hf = _hf(torch, [1, 13, 14, 14, EOS])
    _wire(probes, torch, monkeypatch, hf, tok)

    def on_token(token):
        if token["text"] == "森":
            store.put("cjk", {"strengths": {"t": 1.0}})

    out = probes.performed(
        "Some--Model", "injection", "Schreibe den Text weiter.", "Am Anfang", AXES,
        {"temperature": 0.5, "strengths": {"t": 0.7, "e": 0.2}}, "cjk", 5,
        on_token=on_token, line_item="{word}: {value} von 10.", context_tokens=4096)

    assert [t["text"] for t in out["tokens"]] == [" Es", "森", "林"]
    assert [t["controls"]["strengths"]["t"] for t in out["tokens"]] == [0.7, 0.7, 1.0]
    assert len(hf.calls) == 2 and tok.encoded[1].endswith("<a> Es森 [Spannung: 10 von 10. Emotion: 2 von 10.]")


class _ByteTok(_Tok):
    """A vocabulary that spells "森" in two tokens, the way byte-level
    vocabularies spell many Han characters."""

    TABLE = {1: " Es", 2: " war", 20: "<b1>", 21: "<b2>"}

    def decode(self, ids, skip_special_tokens=True):
        s = "".join(self.TABLE.get(int(i), "") for i in ids
                    if not (skip_special_tokens and int(i) == EOS))
        return s.replace("<b1><b2>", "森").replace("<b1>", "\ufffd").replace("<b2>", "\ufffd")


def test_a_character_spelled_in_two_tokens_is_no_word_boundary(package, store, monkeypatch):
    """The value moves after " Es". The token that completes "森" is no
    boundary: taking it back alone would leave the first half of the
    character in the stream. The line is written anew at " war"."""
    probes, torch = package
    tok = _ByteTok()
    hf = _hf(torch, [1, 20, 21, 2, 2, EOS])
    _wire(probes, torch, monkeypatch, hf, tok)

    def on_token(token):
        if token["text"] == " Es":
            store.put("han", {"strengths": {"t": 1.0}})

    out = probes.performed("Some--Model", "injection", "I", "p", AXES,
                           {"strengths": {"t": 0.7}}, "han", 1, on_token=on_token,
                           line_item="{word}: {value} von 10.", context_tokens=4096)
    assert [t["text"] for t in out["tokens"]] == [" Es", "森", " war"]
    assert [t["index"] for t in out["tokens"]] == [0, 1, 3]
    assert [t["controls"]["strengths"]["t"] for t in out["tokens"]] == [0.7, 0.7, 1.0]
    assert len(hf.calls) == 2 and tok.encoded[1].endswith("<a> Es森 [Spannung: 10 von 10. Emotion: 0 von 10.]")


def test_a_direction_that_cannot_be_kept_is_used_and_leaves_nothing_behind(
        package, store, monkeypatch, tmp_path):
    """torch.save says a file it cannot write with a RuntimeError."""
    probes, torch = package
    monkeypatch.setattr(probes, "concept_direction", lambda *a: {
        "layer_idx": 1, "direction_raw": torch.tensor([1.0, 0.0]), "pair_agreement": 0.5,
        "explained_variance": 0.4, "direction_norm": 1.0, "activation_norm": 10.0,
        "positive_mean": 1.0, "negative_mean": 0.0})
    monkeypatch.setattr(probes, "_direction_path", lambda *a: str(tmp_path / "d" / "x.pt"))

    def save(obj, path):
        open(path, "wb").write(b"half")
        raise RuntimeError("open file failed with strerror: Permission denied")

    monkeypatch.setattr(probes.torch, "save", save)
    kept = probes.axis_direction(None, None, None, "Some--Model",
                                 [{"positive": "a", "negative": "b"}], None)
    assert kept["layer_idx"] == 1 and kept["direction_raw"].tolist() == [1.0, 0.0]
    assert list((tmp_path / "d").iterdir()) == []


def test_preparing_puts_back_what_a_broken_reading_left_overwritten(package, store, monkeypatch):
    probes, torch = package
    hf = _hf(torch, [])
    _wire(probes, torch, monkeypatch, hf, _Tok())

    def reading(built, hf_, device, pairs, layer):
        hf_.model.layers[0].forward = lambda *a, **k: None     # what transformers leaves behind
        raise torch.cuda.OutOfMemoryError("out of memory")

    monkeypatch.setattr(probes, "concept_direction", reading)
    with pytest.raises(torch.cuda.OutOfMemoryError):
        probes.prepare_axes("Some--Model", [{"id": "t", "word": "Spannung",
                                             "contrast_pairs": [{"positive": "t", "negative": "n"}]}])
    assert "forward" not in hf.model.layers[0].__dict__


def test_a_line_end_first_after_the_line_does_not_leave_the_next_word_to_be_taken_back(
        package, store, monkeypatch):
    """The slider moves at every token. After the redraw the model begins
    with a line end alone; the word after it is the first word of the call
    and stays, so the text goes on."""
    probes, torch = package
    tok = _Tok()
    hf = _hf(torch, [1, 4, 6, 4, EOS])
    _wire(probes, torch, monkeypatch, hf, tok)
    flip = [0.7]

    def on_token(token):
        flip[0] = 1.0 if flip[0] == 0.7 else 0.7
        store.put("nl", {"strengths": {"t": flip[0]}})

    out = probes.performed("Some--Model", "injection", "I", "p", AXES,
                           {"strengths": {"t": 0.7}}, "nl", 1, on_token=on_token,
                           line_item="{word}: {value} von 10.", context_tokens=4096)
    assert [t["text"] for t in out["tokens"]] == [" Es", "\n", " Dann"]
    assert len(hf.calls) == 2 and out["finish_reason"] == "stop"


def test_a_bracket_in_a_typed_word_does_not_close_the_line_in_the_text(package, store, monkeypatch):
    probes, torch = package
    tok = _Tok()
    hf = _hf(torch, [1, EOS])
    _wire(probes, torch, monkeypatch, hf, tok)
    probes.performed("Some--Model", "injection", "I", "p", [{"id": "w", "word": "Wut] Ich"}],
                     {"strengths": {"w": 0.7}}, "br", 1, line_item="{word}: {value} von 10.",
                     context_tokens=4096)
    assert tok.rendered[0][0]["content"] == "I\n\nWut] Ich: 7 von 10."
    assert tok.encoded[0].endswith("<a>[Wut) Ich: 7 von 10.]")


def test_a_move_that_leaves_the_line_as_it_is_draws_on(package, store, monkeypatch):
    probes, torch = package
    tok = _Tok()
    hf = _hf(torch, [1, 2, 3, 4, EOS])
    _wire(probes, torch, monkeypatch, hf, tok)

    def on_token(token):
        if token["text"] == ".":
            store.put("same", {"strengths": {"t": 0.72}})      # 7 of 10 either way

    out = probes.performed("Some--Model", "injection", "I", "p", AXES,
                           {"strengths": {"t": 0.7}}, "same", 1, on_token=on_token,
                           context_tokens=4096)
    assert len(hf.calls) == 1 and len(tok.rendered) == 1
    assert [t["text"] for t in out["tokens"]] == [" Es", " war", ".", " Dann"]


def test_a_slider_that_keeps_moving_still_lets_the_text_go_on(package, store, monkeypatch):
    """Every word moves the value: every generation keeps its first word,
    which was drawn under the line as it stood when the generation began."""
    probes, torch = package
    tok = _Tok()
    hf = _hf(torch, [1, 4, 4, 2, 2, 3, EOS])
    _wire(probes, torch, monkeypatch, hf, tok)
    moved = [0.0]

    def on_token(token):
        moved[0] = min(1.0, moved[0] + 0.1)
        store.put("drag", {"strengths": {"t": moved[0]}})

    out = probes.performed("Some--Model", "injection", "I", "p", AXES, {}, "drag", 1,
                           on_token=on_token, context_tokens=4096)
    assert [t["text"] for t in out["tokens"]] == [" Es", " Dann", " war", "."]
    assert [t["index"] for t in out["tokens"]] == [0, 1, 2, 3]
    # "." is no new word: it stays under the line of " war", whatever moved since.
    assert [t["controls"]["strengths"]["t"] for t in out["tokens"]] == [0.0, 0.1, 0.2, 0.2]
    assert len(hf.calls) == 3 and len(tok.rendered) == 3 and out["finish_reason"] == "stop"


def test_the_repetition_guard_watches_the_whole_text_over_the_segments(package, store, monkeypatch):
    probes, torch = package
    hf = _hf(torch, [8] * 12)
    _wire(probes, torch, monkeypatch, hf, _Tok())
    out = probes.performed("Some--Model", "injection", "", "Anfang", [], {}, "rep", 1,
                           context_tokens=4096)
    assert out["finish_reason"] == "repetition" and len(hf.calls) < 12


def test_vector_adds_every_axis_at_one_layer_with_the_strength_of_each_token(package, store, monkeypatch):
    probes, torch = package
    tok = _Tok()
    hf = _hf(torch, [1, 2, 3, 4, EOS])
    _wire(probes, torch, monkeypatch, hf, tok)
    directions = {"t": torch.tensor([1.0, 0.0, 0.0, 0.0]), "e": torch.tensor([0.0, 1.0, 0.0, 0.0])}
    layers_asked = []

    def reading(built, hf_, device, pairs, layer):
        layers_asked.append(layer)
        return {"layer_idx": 2, "direction_raw": directions[pairs[0]["positive"]],
                "pair_agreement": 1.0, "explained_variance": 1.0, "direction_norm": 1.0,
                "activation_norm": 10.0,
        "positive_mean": 1.0, "negative_mean": 0.0}

    monkeypatch.setattr(probes, "concept_direction", reading)
    axes = [{"id": "t", "word": "Spannung", "scale": 2.0,
             "contrast_pairs": [{"positive": "t", "negative": "n"}]},
            {"id": "e", "word": "Emotion", "contrast_pairs": [{"positive": "e", "negative": "n"}]}]

    def on_token(token):
        if token["index"] == 0:
            store.put("vec", {"strengths": {"e": 1.0}})

    out = probes.performed("Some--Model", "vector", "Schreibe den Text weiter.", "Am Anfang", axes,
                           {"temperature": 1.0, "strengths": {"t": 0.5}}, "vec", 3,
                           on_token=on_token, context_tokens=4096)
    assert layers_asked == [None, None], "every axis asks for the same layer"
    assert len(hf.calls) == 1, "one generation, segments or not"
    top = probes.VECTOR_SCALE_DEFAULT
    assert [p.tolist() for p in hf.pushes[:3]] == [[1.0, 0.0, 0.0, 0.0], [1.0, top, 0.0, 0.0],
                                                   [1.0, top, 0.0, 0.0]]
    assert [t["controls"]["strengths"] for t in out["tokens"]][:2] == [{"t": 0.5, "e": 0.0},
                                                                       {"t": 0.5, "e": 1.0}]
    assert [a["scale"] for a in out["axes"]] == [2.0, probes.VECTOR_SCALE_DEFAULT]
    assert out["layer"] == 2 and out["finish_reason"] == "stop"
    assert not hf.model.layers[1]._forward_hooks and not hf._forward_pre_hooks

    # The directions are kept: a second run on the same model reads none.
    hf2 = _hf(torch, [1, EOS])
    _wire(probes, torch, monkeypatch, hf2, _Tok())
    again = probes.performed("Some--Model", "vector", "I", "p", axes, {}, "vec2", 3,
                             context_tokens=4096)
    assert layers_asked == [None, None] and again["layer"] == 2
    assert [a["pair_agreement"] for a in again["axes"]] == [1.0, 1.0]


def test_a_kept_direction_is_named_by_the_weights_the_layer_and_the_pairs(package, tmp_path, monkeypatch):
    probes, _ = package
    folder = tmp_path / "model"
    folder.mkdir()
    (folder / "config.json").write_text("{}")
    (folder / "model.safetensors").write_bytes(b"x" * 10)
    monkeypatch.setattr(probes, "weights_path", lambda d: str(folder))
    pairs = [{"positive": "a", "negative": "b"}]
    first = probes._direction_path("M", pairs, None)
    assert first == probes._direction_path("M", [dict(pairs[0])], None)
    assert first.startswith(str(tmp_path / "user"))
    assert first != probes._direction_path("M", pairs, 3)
    assert first != probes._direction_path("M", [{"positive": "a", "negative": "c"}], None)
    assert first != probes._direction_path("N", pairs, None)
    (folder / "model.safetensors").write_bytes(b"x" * 11)
    assert first != probes._direction_path("M", pairs, None), "new weights are read anew"


def test_preparing_reads_what_is_not_kept_and_loads_no_model_for_what_is(package, store, monkeypatch):
    probes, torch = package
    hf = _hf(torch, [])
    _wire(probes, torch, monkeypatch, hf, _Tok())
    asked = []

    def reading(built, hf_, device, pairs, layer):
        asked.append(pairs[0]["positive"])
        return {"layer_idx": 2, "direction_raw": torch.tensor([1.0, 0.0, 0.0, 0.0]),
                "pair_agreement": 0.5, "explained_variance": 0.4, "direction_norm": 1.0,
                "activation_norm": 10.0,
        "positive_mean": 1.0, "negative_mean": 0.0}

    monkeypatch.setattr(probes, "concept_direction", reading)
    axes = [{"id": "t", "word": "Spannung", "contrast_pairs": [{"positive": "t", "negative": "n"}]},
            {"id": "e", "word": "Emotion", "contrast_pairs": [{"positive": "e", "negative": "n"}]}]
    first = probes.prepare_axes("Some--Model", axes)
    assert asked == ["t", "e"]
    assert [(a["id"], a["kept"], a["layer"], a["pair_agreement"]) for a in first["axes"]] == \
        [("t", False, 2, 0.5), ("e", False, 2, 0.5)]
    monkeypatch.setattr(probes, "get_built", lambda d, **k: pytest.fail("a model loaded for kept directions"))
    second = probes.prepare_axes("Some--Model", axes)
    assert asked == ["t", "e"] and [a["kept"] for a in second["axes"]] == [True, True]
    with pytest.raises(ValueError):
        probes.prepare_axes("Some--Model", [{"id": "x", "word": "X"}])


def test_a_token_that_adds_no_text_takes_no_index_and_no_controls_from_the_next(
        package, store, monkeypatch):
    """Vector mode without axes: a run of temperature and pace alone."""
    probes, torch = package
    hf = _hf(torch, [1, 9, 2, 3, EOS])          # 9 decodes to nothing, like a special token
    _wire(probes, torch, monkeypatch, hf, _Tok())
    out = probes.performed("Some--Model", "vector", "", "Am Anfang", [], {}, "sp", 1,
                           schedule=[{"at_token": 2, "controls": {"temperature": 1.7}}],
                           context_tokens=4096)
    assert [(t["text"], t["index"], t["controls"]["temperature"]) for t in out["tokens"]] == \
        [(" Es", 0, 1.0), (" war", 2, 1.7), (".", 3, 1.7)]
    assert out["layer"] is None and out["axes"] == [] and out["finish_reason"] == "stop"
    assert not hf._forward_pre_hooks and not any(l._forward_hooks for l in hf.model.layers)


def test_a_think_block_the_model_opens_is_held_back(package, store, monkeypatch):
    probes, torch = package
    hf = _hf(torch, [10, 11, 12, 1, 3, EOS])
    _wire(probes, torch, monkeypatch, hf, _Tok())
    out = probes.performed("Some--Model", "vector", "", "p", [], {}, "th", 1, context_tokens=4096)
    assert [(t["text"], t["index"], t["closes"]) for t in out["tokens"]] == [(" Es", 3, False),
                                                                             (".", 4, True)]


class _SpecialTagTok(_Tok):
    """A vocabulary whose think tags are special tokens (Gemma 4: <|channel>
    and <channel|>), which a decode that skips special tokens drops."""
    TAGS = {13: "<|channel>", 16: "<channel|>"}
    TEXT = {14: "thought\n", 15: " I plan"}

    def decode(self, ids, skip_special_tokens=True):
        out = ""
        for i in ids:
            i = int(i)
            if i in self.TAGS:
                out += "" if skip_special_tokens else self.TAGS[i]
            else:
                out += self.TEXT.get(i) or VOCAB.get(i, "") if not (skip_special_tokens and i == EOS) else ""
        return out

    def get_added_vocab(self):
        return {tag: i for i, tag in self.TAGS.items()}


@pytest.mark.parametrize("mode", ["vector", "injection"])
def test_a_think_block_in_special_tags_is_held_back(package, store, monkeypatch, mode):
    probes, torch = package
    hf = _hf(torch, [13, 14, 15, 16, 1, 3, EOS])
    tok = _SpecialTagTok()
    _wire(probes, torch, monkeypatch, hf, tok)
    out = probes.performed("Some--Model", mode, "", "p", [], {}, "gm", 1, context_tokens=4096)
    assert [(t["text"], t["index"]) for t in out["tokens"]] == [(" Es", 4), (".", 5)]
    assert "thought" not in "".join(t["text"] for t in out["tokens"])


def test_the_run_is_bounded_by_the_window_the_model_was_trained_on(package, store, monkeypatch):
    probes, torch = package
    hf = _hf(torch, [1, 2, 3, EOS])
    built = _wire(probes, torch, monkeypatch, hf, _Tok())
    built.config.max_position_embeddings = len("<user>p<a>") + 2
    out = probes.performed("Some--Model", "vector", "", "p", [], {}, "win", 1)
    assert hf.calls[0].max_new_tokens == 2
    assert [t["text"] for t in out["tokens"]] == [" Es", " war"] and out["finish_reason"] == "length"


def test_an_axis_of_scale_zero_adds_nothing(package, store, monkeypatch):
    probes, torch = package
    hf = _hf(torch, [1, 2, EOS])
    _wire(probes, torch, monkeypatch, hf, _Tok())
    monkeypatch.setattr(probes, "concept_direction", lambda *a: {
        "layer_idx": 2, "direction_raw": torch.tensor([1.0, 0.0, 0.0, 0.0]), "pair_agreement": 1.0,
        "explained_variance": 1.0, "direction_norm": 1.0, "activation_norm": 10.0,
        "positive_mean": 1.0, "negative_mean": 0.0})
    axes = [{"id": "t", "word": "S", "scale": 0,
             "contrast_pairs": [{"positive": "t", "negative": "n"}]}]
    out = probes.performed("Some--Model", "vector", "", "p", axes, {"strengths": {"t": 1.0}}, "s0", 1,
                           context_tokens=4096)
    assert out["axes"][0]["scale"] == 0.0
    assert all(p.abs().sum().item() == 0 for p in hf.pushes)


def test_a_run_that_hears_from_nobody_ends_itself(package, store, monkeypatch):
    probes, torch = package
    hf = _hf(torch, [1, 2, 3, 4, 2, 3, EOS])
    _wire(probes, torch, monkeypatch, hf, _Tok())
    clock = [0.0]
    monkeypatch.setattr(store, "time", types.SimpleNamespace(monotonic=lambda: clock[0]))

    def on_token(token):
        clock[0] += 40.0            # nobody writes; every token takes forty seconds

    out = probes.performed("Some--Model", "vector", "", "p", [], {}, "ab", 1, on_token=on_token,
                           context_tokens=4096)
    assert out["finish_reason"] == "abandoned"
    assert [t["text"] for t in out["tokens"]] == [" Es", " war", "."]
    assert store.put("ab", {}) == "closed"


def test_a_bad_run_id_is_refused_before_the_model(package, store, monkeypatch):
    probes, _ = package
    monkeypatch.setattr(probes, "get_built", lambda d, **k: pytest.fail("built before the refusal"))
    with pytest.raises(ValueError, match="run_id"):
        probes.performed("Some--Model", "injection", "", "p", [], {}, "", 1)


def test_a_run_that_fails_before_it_opens_leaves_its_id_closed(package, store, monkeypatch):
    probes, _ = package
    assert store.put("pre", {"temperature": 0.4}) == "pending"

    def no_room(dir_name, **k):
        raise RuntimeError("no room on the card")

    monkeypatch.setattr(probes, "get_built", no_room)
    with pytest.raises(RuntimeError):
        probes.performed("Some--Model", "injection", "", "p", [], {}, "pre", 1)
    assert store.put("pre", {}) == "closed"


def test_a_second_run_under_an_open_id_leaves_the_first_one_alone(package, store, monkeypatch):
    probes, torch = package
    _wire(probes, torch, monkeypatch, _hf(torch, [EOS]), _Tok())
    store.open("dup", {}, [])
    with pytest.raises(ValueError, match="already open"):
        probes.performed("Some--Model", "injection", "", "p", [], {}, "dup", 1)
    assert store.put("dup", {}) == "running"


def test_vector_refuses_an_axis_without_pairs_before_the_model(package, store, monkeypatch):
    probes, _ = package
    monkeypatch.setattr(probes, "get_built", lambda d, **k: pytest.fail("built before the refusal"))
    with pytest.raises(ValueError, match="no contrast pairs"):
        probes.performed("Some--Model", "vector", "", "p", AXES, {}, "v2", 1)


def test_the_node_is_registered_with_the_event_the_devserver_reads():
    init = (PACKAGE / "__init__.py").read_text(encoding="utf-8")
    assert '"ai4artsed_llm_live_text": ai4artsed_llm_live_text' in init
    assert "_live_controls.install()" in init
    probes = (PACKAGE / "_text_probes.py").read_text(encoding="utf-8")
    assert 'LIVE_EVENT = "ai4artsed.llm.live"' in probes


# ---------------------------------------------------------------------------
# Strengths below 0, shares per sentence, the gauge

def test_a_strength_runs_from_minus_one_and_a_share_from_zero_to_one(store):
    opened = store.open("b1", {"strengths": {"t": -0.4}, "shares": {"t": 0.3}}, ["t", "e"])
    assert opened == {"temperature": 1.0, "tempo": 0.0, "strengths": {"t": -0.4, "e": 0.0},
                      "shares": {"t": 0.3, "e": 1.0}}
    store.put("b1", {"strengths": {"t": -7, "e": 2}, "shares": {"t": -1, "e": 5, "x": 0.5}})
    assert store.get("b1")["strengths"] == {"t": -1.0, "e": 1.0}
    assert store.get("b1")["shares"] == {"t": 0.0, "e": 1.0}
    store.put("b1", {"shares": {"t": "half", "e": float("nan")}})
    assert store.get("b1")["shares"] == {"t": 0.0, "e": 1.0}


def test_a_share_moved_while_the_run_waits_is_the_one_it_starts_with(store, monkeypatch):
    monkeypatch.setattr(store, "MAX_PENDING_STRENGTHS", 2)
    assert store.put("b2", {"shares": {"t": 0.2}, "strengths": {"t": -0.3}}) == "pending"
    for i in range(4):
        store.put("b2", {"shares": {f"a{i}": 0.5}})
    assert store._pending["b2"][1]["shares"] == {"t": 0.2, "a0": 0.5}
    opened = store.open("b2", {"shares": {"t": 0.9}}, ["t"])
    assert opened["shares"] == {"t": 0.2} and opened["strengths"] == {"t": -0.3}


def _draws(seed, segments, axes=("t",)):
    """The numbers _Step draws for its axes, segment by segment."""
    r = random.Random(seed)
    return [{a: r.random() for a in axes} for _ in range(segments)]


def test_a_share_lets_an_axis_act_in_the_sentences_whose_number_is_below_it(package, store):
    probes, _ = package
    store.open("g1", {"strengths": {"t": 0.8}, "shares": {"t": 0.5}}, ["t"])
    step = probes._Step("g1", [], ["t"], 11)
    draws = _draws(11, 6)
    seen = []
    for _ in draws:
        step.begin()
        seen.append(step.current["strengths"]["t"])
        step.segment_closed()
    assert seen == [0.8 if d["t"] < 0.5 else 0.0 for d in draws]
    assert set(seen) == {0.0, 0.8}


def test_the_sentences_an_axis_acts_in_follow_the_seed(package):
    probes, _ = package
    a, b, c = (probes._Step("x", [], ["t", "e"], s) for s in (5, 5, 6))
    for _ in range(3):
        assert a.gates == b.gates != c.gates
        for step in (a, b, c):
            step.segment_closed()


def test_share_one_is_every_sentence_and_share_zero_none_at_once(package, store):
    probes, _ = package
    store.open("g2", {"strengths": {"t": -0.6}}, ["t"])
    step = probes._Step("g2", [], ["t"], 3)
    step.begin()
    assert step.current["strengths"] == {"t": -0.6}
    store.put("g2", {"shares": {"t": 0.0}})
    step.begin()
    assert step.current["strengths"] == {"t": 0.0}
    store.put("g2", {"shares": {"t": 1.0}})
    step.begin()
    assert step.current["strengths"] == {"t": -0.6} and step.current["shares"] == {"t": 1.0}


def test_a_sentence_that_switches_an_axis_off_moves_the_control_line(package, store):
    probes, _ = package
    draws = _draws(1, 2)
    assert draws[0]["t"] < 0.5 <= draws[1]["t"]
    store.open("g3", {"strengths": {"t": 0.7}, "shares": {"t": 0.5}}, ["t"])
    step = probes._Step("g3", [], ["t"], 1)
    assert step.freeze() == {"t": 0.7} and not step.line_moved()
    step.segment_closed()
    assert step.line_moved() and step.freeze() == {"t": 0.0}


def test_injection_states_a_value_below_zero_and_writes_the_line_anew_where_a_sentence_switches_an_axis_off(
        package, store, monkeypatch):
    """Seed 1: Spannung acts in the first sentence and not in the second, so
    the word after "." is drawn again under a line that says 0."""
    probes, torch = package
    draws = _draws(1, 2, ("t", "e"))
    assert draws[0]["t"] < 0.5 <= draws[1]["t"]
    tok = _Tok()
    hf = _hf(torch, [1, 2, 3, 4, 4, EOS])
    _wire(probes, torch, monkeypatch, hf, tok)
    out = probes.performed(
        "Some--Model", "injection", "Schreibe den Text weiter.", "Am Anfang", AXES,
        {"strengths": {"t": -0.7, "e": 0.2}, "shares": {"t": 0.5}}, "neg", 1,
        line_item="{word}: {value} von 10.", context_tokens=4096)
    systems = [m[0]["content"] for m in tok.rendered]
    assert systems == ["Schreibe den Text weiter.\n\nSpannung: -7 von 10. Emotion: 2 von 10.",
                       "Schreibe den Text weiter.\n\nSpannung: 0 von 10. Emotion: 2 von 10."]
    assert [t["text"] for t in out["tokens"]] == [" Es", " war", ".", " Dann"]
    assert [t["controls"]["strengths"]["t"] for t in out["tokens"]] == [-0.7, -0.7, -0.7, 0.0]
    assert [t["reading"] for t in out["tokens"]] == [{}] * 4
    assert out["axes"] == [] and out["layer"] is None


def _length_on_axis_0(torch):
    """A hidden state whose first component is the length of the input, so
    that every pass stands somewhere else on the axis (1, 0, 0, 0)."""
    def fill(input_ids):
        h = torch.zeros(1, input_ids.shape[1], 4)
        h[0, -1, 0] = float(input_ids.shape[1])
        return h
    return fill


def _gauge_reading(torch, monkeypatch, probes, means, layer_idx=2):
    directions = {"t": torch.tensor([2.0, 0.0, 0.0, 0.0]), "e": torch.tensor([0.0, 1.0, 0.0, 0.0])}

    def reading(built, hf_, device, pairs, layer):
        aid = pairs[0]["positive"]
        return {"layer_idx": layer_idx, "direction_raw": directions[aid], "pair_agreement": 1.0,
                "explained_variance": 1.0, "direction_norm": float(directions[aid].norm()),
                "activation_norm": 10.0, "positive_mean": means[aid][0],
                "negative_mean": means[aid][1]}

    monkeypatch.setattr(probes, "concept_direction", reading)


def test_the_gauge_reads_the_state_before_the_push_on_the_scale_of_the_pairs(package, store, monkeypatch):
    probes, torch = package
    tok = _Tok()
    hf = _hf(torch, [1, 2, 3, EOS], fill=_length_on_axis_0(torch))
    _wire(probes, torch, monkeypatch, hf, tok)
    # t: the negative sides stand at 1, the positive ones at 3; e: both at 0.
    _gauge_reading(torch, monkeypatch, probes, {"t": (3.0, 1.0), "e": (0.0, 0.0)})
    axes = [{"id": "t", "word": "Leidenschaft", "scale": 2.0,
             "contrast_pairs": [{"positive": "t", "negative": "n"}]},
            {"id": "e", "word": "Emotion", "contrast_pairs": [{"positive": "e", "negative": "n"}]}]
    out = probes.performed("Some--Model", "vector", "", "p", axes,
                           {"strengths": {"t": -0.5, "e": 1.0}, "shares": {"e": 0.0}}, "gv", 3,
                           context_tokens=4096)
    n = len(tok.encoded[0])
    # The push, -0.5 * 2 * (2, 0, 0, 0), on a state of the input's length;
    # Emotion acts in no sentence.
    assert [p.tolist() for p in hf.pushes[:3]] == [[n + i - 2.0, 0.0, 0.0, 0.0] for i in range(3)]
    # The reading of the same pass, before the push: (length - 1) / (3 - 1);
    # none in the first pass, whose last position is the prompt's.
    assert [t["reading"] for t in out["tokens"]] == [{}] + [{"t": (n + i - 1.0) / 2} for i in (1, 2)]
    assert [t["controls"]["strengths"] for t in out["tokens"]] == [{"t": -0.5, "e": 0.0}] * 3
    assert [(a["id"], a["gauge"]) for a in out["axes"]] == [("t", True), ("e", False)]
    at = [t["at"] for t in out["tokens"]]
    assert at == sorted(at) and at[0] >= 0
    assert not any(layer._forward_hooks for layer in hf.model.layers) and not hf._forward_pre_hooks


def test_the_injection_mode_reads_an_axis_that_carries_pairs_and_pushes_nothing(
        package, store, monkeypatch):
    probes, torch = package
    tok = _Tok()
    hf = _hf(torch, [1, 2, 3, EOS], fill=_length_on_axis_0(torch))
    _wire(probes, torch, monkeypatch, hf, tok)
    _gauge_reading(torch, monkeypatch, probes, {"t": (3.0, 1.0)})
    axes = [{"id": "t", "word": "Leidenschaft", "contrast_pairs": [{"positive": "t", "negative": "n"}]},
            {"id": "e", "word": "Emotion"}]
    out = probes.performed("Some--Model", "injection", "I", "p", axes, {"strengths": {"t": 1.0}}, "gi", 3,
                           context_tokens=4096)
    n = len(tok.encoded[0])
    assert [p.tolist() for p in hf.pushes[:3]] == [[n + i, 0.0, 0.0, 0.0] for i in range(3)]
    assert [t["reading"] for t in out["tokens"]] == [{}] + [{"t": (n + i - 1.0) / 2} for i in (1, 2)]
    assert out["layer"] == 2
    assert [(a["id"], a["scale"], a["gauge"]) for a in out["axes"]] == [("t", None, True)]
    assert not any(layer._forward_hooks for layer in hf.model.layers)


def test_an_axis_with_a_broken_pair_is_refused_before_the_model_in_both_modes(package, store, monkeypatch):
    probes, _ = package
    monkeypatch.setattr(probes, "get_built", lambda d, **k: pytest.fail("built before the refusal"))
    for mode in probes.MODES:
        with pytest.raises(ValueError, match="positive"):
            probes.performed("Some--Model", mode, "", "p",
                             [{"id": "t", "word": "S", "contrast_pairs": [{"positive": "a"}]}],
                             {}, f"bp-{mode}", 1)


def test_a_direction_kept_without_the_gauge_means_is_read_anew(package, store, monkeypatch):
    probes, torch = package
    _wire(probes, torch, monkeypatch, _hf(torch, []), _Tok())
    pairs = [{"positive": "keep", "negative": "n"}]
    path = probes._direction_path("Some--Model", pairs, None)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    before = {"direction_raw": torch.ones(4), "layer_idx": 2, "pair_agreement": 0.5,
              "explained_variance": 0.5, "direction_norm": 1.0, "activation_norm": 1.0}
    torch.save(before, path)
    assert probes.kept_direction("Some--Model", pairs, None) is None
    torch.save({**before, "positive_mean": 1.0, "negative_mean": 0.0}, path)
    assert probes.kept_direction("Some--Model", pairs, None)["positive_mean"] == 1.0


def test_a_word_after_a_line_end_of_its_own_is_the_next_word(package, store, monkeypatch):
    """The value moves at the line end; "Dann" begins with no space, but the
    text before it ends in one, so it is taken back and drawn again under
    the new line."""
    probes, torch = package
    tok = _Tok()
    hf = _hf(torch, [1, 2, 6, 15, 15, EOS])
    _wire(probes, torch, monkeypatch, hf, tok)

    def on_token(token):
        if token["text"] == "\n":
            store.put("nl", {"strengths": {"t": 1.0}})

    out = probes.performed(
        "Some--Model", "injection", "I", "p", AXES, {"strengths": {"t": 0.7, "e": 0.2}}, "nl", 5,
        on_token=on_token, line_item="{word}: {value} von 10.", context_tokens=4096)
    assert [m[0]["content"] for m in tok.rendered] == ["I\n\nSpannung: 7 von 10. Emotion: 2 von 10.",
                                                       "I\n\nSpannung: 10 von 10. Emotion: 2 von 10."]
    assert [t["text"] for t in out["tokens"]] == [" Es", " war", "\n", "Dann"]
    assert [t["controls"]["strengths"]["t"] for t in out["tokens"]] == [0.7, 0.7, 0.7, 1.0]


def test_a_line_end_behind_a_sentence_end_draws_no_new_sentence(package, store, monkeypatch):
    """Seed 1, share 0.5: Spannung acts in the first sentence, not in the
    second, and would again in a third. "." closes the first; the line end
    behind it closes nothing that holds text, so the line is written anew
    once, to 0, and stays there."""
    probes, torch = package
    draws = _draws(1, 3, ("t", "e"))
    assert draws[0]["t"] < 0.5 <= draws[1]["t"] and draws[2]["t"] < 0.5
    tok = _Tok()
    hf = _hf(torch, [1, 3, 6, 6, 15, 1, EOS])
    _wire(probes, torch, monkeypatch, hf, tok)
    out = probes.performed(
        "Some--Model", "injection", "I", "p", AXES,
        {"strengths": {"t": 0.7, "e": 0.2}, "shares": {"t": 0.5}}, "nl2", 1,
        line_item="{word}: {value} von 10.", context_tokens=4096)
    assert [m[0]["content"] for m in tok.rendered] == ["I\n\nSpannung: 7 von 10. Emotion: 2 von 10.",
                                                       "I\n\nSpannung: 0 von 10. Emotion: 2 von 10."]
    assert [t["text"] for t in out["tokens"]] == [" Es", ".", "\n", "Dann", " Es"]
    assert [t["controls"]["strengths"]["t"] for t in out["tokens"]] == [0.7, 0.7, 0.0, 0.0, 0.0]


@pytest.mark.parametrize("means, layer_idx", [({"t": (1.0, 3.0)}, 2), ({"t": (3.0, 1.0)}, 3)])
def test_no_gauge_where_the_pairs_stand_backwards_or_in_the_last_hidden_state(
        package, store, monkeypatch, means, layer_idx):
    """Positive sides behind the negative ones along the direction, or the
    hidden state transformers hands out after the final norm: the axis is
    steered and not read."""
    probes, torch = package
    tok = _Tok()
    hf = _hf(torch, [1, 2, EOS], fill=_length_on_axis_0(torch))
    _wire(probes, torch, monkeypatch, hf, tok)
    _gauge_reading(torch, monkeypatch, probes, means, layer_idx)
    axes = [{"id": "t", "word": "S", "scale": 2.0, "contrast_pairs": [{"positive": "t", "negative": "n"}]}]
    out = probes.performed("Some--Model", "vector", "", "p", axes, {"strengths": {"t": 0.5}}, "ng", 3,
                           context_tokens=4096)
    n = len(tok.encoded[0])
    assert [p.tolist() for p in hf.pushes[:2]] == [[n + i + 2.0, 0.0, 0.0, 0.0] for i in range(2)]
    assert [t["reading"] for t in out["tokens"]] == [{}, {}]
    assert [(a["id"], a["gauge"]) for a in out["axes"]] == [("t", False)]
    assert out["layer"] == layer_idx


def test_a_gauge_that_cannot_be_read_leaves_the_injection_mode_writing_and_stops_the_vector_mode(
        package, store, monkeypatch):
    probes, torch = package

    def broken(built, hf_, device, pairs, layer):
        raise RuntimeError("no reading")

    axes = [{"id": "t", "word": "S", "contrast_pairs": [{"positive": "t", "negative": "n"}]}]
    tok = _Tok()
    hf = _hf(torch, [1, 2, EOS])
    _wire(probes, torch, monkeypatch, hf, tok)
    monkeypatch.setattr(probes, "concept_direction", broken)
    out = probes.performed("Some--Model", "injection", "I", "p", axes, {"strengths": {"t": 0.4}}, "gf", 3,
                           line_item="{word}: {value}", context_tokens=4096)
    assert [t["text"] for t in out["tokens"]] == [" Es", " war"]
    assert [t["reading"] for t in out["tokens"]] == [{}, {}]
    assert out["axes"] == [] and out["layer"] is None and out["finish_reason"] == "stop"
    assert not any(layer._forward_hooks for layer in hf.model.layers) and not hf._forward_pre_hooks
    with pytest.raises(RuntimeError, match="no reading"):
        probes.performed("Some--Model", "vector", "", "p", axes, {"strengths": {"t": 0.4}}, "gf2", 3,
                         context_tokens=4096)
    assert not any(layer._forward_hooks for layer in hf.model.layers) and not hf._forward_pre_hooks


def test_the_first_pass_of_a_generation_reads_nothing_and_the_clock_starts_at_the_first_pass(
        package, store):
    probes, torch = package
    store.open("fp", {}, ["t"])
    step = probes._Step("fp", [], ["t"], 1)
    assert step.started is None and step.reading == {}
    step.opening()
    step.begin()
    step.gauge_read(["t"], torch.tensor([0.25]))
    assert step.reading == {} and step.started is not None
    step.begin()
    step.gauge_read(["t"], torch.tensor([0.25]))
    assert step.reading == {"t": 0.25}
    step.begin()
    assert step.reading == {}


def test_a_closing_quote_and_a_line_end_behind_a_sentence_end_draw_no_new_sentence(package):
    probes, _ = package
    draws = _draws(4, 3, ("t",))
    step = probes._Step("q", [], ["t"], 4)
    before = ""
    for piece in (" Es", ".", "\u201d", "\n"):
        step.emitted(piece, probes.closes_a_segment(piece, before))
        before += piece
    assert step.gates == draws[1]
    for piece in (" Dann", ".", "\u201c"):
        step.emitted(piece, probes.closes_a_segment(piece, before))
        before += piece
    assert step.gates == draws[2]
