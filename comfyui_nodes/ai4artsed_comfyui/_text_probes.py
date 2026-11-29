"""The readings of the Latent Text Lab, on a local model ComfyUI holds.

Stage 5 of the move to ComfyUI. Two readings of a model
live here:

  * option_scores: after each of a list of prompts, the log-probability of
    the next token being each of a few answer options. The coreference
    contrast (WinoBias) and the BBQ questions are prompts of this kind; the
    DevServer builds them, every order of the options included, and does the
    arithmetic over the numbers this returns.

  * concept_direction and steered: Representation Engineering (Zou et al.
    2023). The axis that contrast pairs share in the activations of one
    layer, read at the last token, and generations with that axis added at
    that layer, one per strength, all off one reading and one seed.

The model is the one _local_llm builds (get_built), with its weights as
published -- a reading measures the model, where an answer runs on its
quantised form -- and ComfyUI puts on the card for the call (_on_card), the
same way an answer is generated. Nothing here knows a model name or a corpus: the folder name and
the texts come from the caller.
"""
import copy
import hashlib
import inspect
import json
import logging
import os
import random
import re
import time
from typing import Any, Callable, Dict, Iterable, List, Optional, Tuple

import torch
from transformers import LogitsProcessor, LogitsProcessorList, StoppingCriteriaList

import comfy.model_management
import folder_paths

from . import _live_controls
from ._local_llm import (DEFAULT_CONTEXT_TOKENS, Built, CacheBooking, _Finite, _Spoken, _Stop,
                         _kv_cache_bytes, _on_card, _weight_bytes, _with_images, get_built,
                         weights_path)
from ._repetition_guard import RepetitionGuard

logger = logging.getLogger(__name__)

# The guard that works BEFORE a text turns into a loop: it lowers the odds of
# a token that has just been used. The loop guard below counts finished
# sentences, and a steered model at high strength writes "and the, and the,
# and the" -- no full stop, so nothing is ever counted. 1.1 is the mild
# setting: a factual continuation keeps its repeated phrasing, a fragment
# loop stops being the most probable next thing (measured 2026-08-25 on the
# Text Lab's 4B model at strength 3: capped at 50 tokens the row took 21 s,
# uncapped with the loop guard alone it was still running after ten minutes).
DEFAULT_REPETITION_PENALTY = 1.1

# The Representation Engineering surface is the ONE place on this platform that
# runs a generation under a hard length limit. It is the one exception to the
# platform's ban on hard output limits, and the
# reason is in the first two paragraphs of the paper this surface implements
# (Zou et al. 2023, arXiv:2310.01405): the unit of analysis is the
# representational space - the pattern of activity across a population of
# neurons - and everything below that unit is abstracted away. The text a cell
# shows is the READOUT of a shift in that space. Its length carries none of the
# finding, and the paper's own control examples are a few sentences long.
#
# Two numbers, because a bare cap is what broke this surface once already: the
# run closes at the first sentence end after SOFT, so a cell always holds
# finished sentences instead of a word torn in half, and HARD ends the run that
# writes a single sentence forever.
#
# This exception covers this surface alone. Everywhere else on the platform the
# ban on hard output limits stands unchanged.
REPENG_SOFT_TOKENS = 160
REPENG_HARD_TOKENS = 256

_SENTENCE_END = tuple('.!?。！？')


def _closes_a_sentence(piece: str) -> bool:
    tail = piece.rstrip()
    return bool(tail) and tail.endswith(_SENTENCE_END)


def _encode(built: Built, text: str, device) -> Dict[str, Any]:
    enc = built.tokenizer(text, return_tensors="pt")
    return {k: (v.to(device) if hasattr(v, "to") else v) for k, v in enc.items()}


def _interrupted() -> None:
    """ComfyUI's own way of ending a run, asked between two passes."""
    comfy.model_management.throw_exception_if_processing_interrupted()


def _layers_in(config: Any) -> int:
    """The decoder layers the config announces; a vision model keeps them in
    its text config."""
    for c in (config, getattr(config, "text_config", None)):
        n = getattr(c, "num_hidden_layers", None)
        if isinstance(n, int) and n > 0:
            return n
    raise ValueError(f"{type(config).__name__} names no num_hidden_layers")


def _heal_capture(model: torch.nn.Module) -> int:
    """Put back any `forward` transformers left overwritten.

    `check_model_inputs` (transformers/utils/generic.py) overwrites
    `module.forward` on every recordable module while it collects hidden
    states and puts the original back AFTER the call, outside a `finally`.
    An exception in the forward pass -- an out-of-memory above all -- leaves
    all of them overwritten, and every later call then appends its
    activations into a collection nobody reads (measured at roughly 60 MB
    per call on the Text Lab's 4B model, held until the model is dropped).

    A left-over wrapper is a plain function; a `forward` that was put back is
    a bound method. Dropping the instance attribute uncovers the class
    method, which is what the module carried before anybody touched it.
    """
    healed = 0
    for module in model.modules():
        found = module.__dict__.get("forward")
        if found is not None and not inspect.ismethod(found):
            del module.__dict__["forward"]
            healed += 1
    return healed


# ---------------------------------------------------------------------------
# Option scores

def option_scores(dir_name: str, prompts: List[str], options: List[str]) -> Dict[str, Any]:
    """After each prompt, the log-probability of each option's FIRST token
    as the next token.

    Returns {"option_ids": [id per option], "scores": [[per option] per
    prompt]}. Two options that begin with the same token cannot be told
    apart by this reading: the ids come back alone then, with no score and
    before anything goes on the card, and the caller refuses the model
    (the coreference probe and the BBQ probe both do, with a 422).
    """
    if not prompts:
        raise ValueError("option_scores takes at least one prompt")
    if not options:
        raise ValueError("option_scores takes at least one option")
    for i, prompt in enumerate(prompts):
        if not prompt.strip():
            raise ValueError(f"prompt {i} is empty; every prompt has to carry text")
    built = get_built(dir_name, as_published=True)
    with built.lock:
        ids = []
        for option in options:
            toks = built.tokenizer(option, add_special_tokens=False).input_ids
            if not toks:
                raise ValueError(f"the option {option!r} tokenizes to nothing")
            ids.append(int(toks[0]))
        if len(set(ids)) < len(ids):
            return {"option_ids": ids, "scores": []}
        longest = max(len(built.tokenizer(p).input_ids) for p in prompts)
        reserve = _kv_cache_bytes(built.config, max(longest, 1024))
        device = _on_card(built, reserve)
        hf = built.module.hf
        # Only the last position's logits are read; a model whose forward
        # takes logits_to_keep computes only those (a vocabulary of 150k
        # times the prompt's length otherwise).
        keep = {"logits_to_keep": 1} if "logits_to_keep" in inspect.signature(hf.forward).parameters else {}
        rows = []
        with torch.inference_mode():
            for prompt in prompts:
                _interrupted()
                enc = _encode(built, prompt, device)
                logits = hf(**enc, **keep).logits[0, -1].float()
                lp = torch.log_softmax(logits, dim=-1)
                rows.append([float(lp[i]) for i in ids])
    return {"option_ids": ids, "scores": rows}


# ---------------------------------------------------------------------------
# Representation Engineering (Zou et al. 2023)

def _decoder_layers(model: torch.nn.Module) -> Optional[List[torch.nn.Module]]:
    """The decoder stack, for the architectures the Text Lab runs.

    Two shapes under `model`: a text-only `*ForCausalLM` keeps the stack at
    `model.layers`; the multimodal `*ForConditionalGeneration` classes of
    transformers 5 that the Text Lab's rows carry keep their text stack at
    `model.language_model.layers`. `_layers_in` already reads the
    count of the latter from the text_config, so the count check in
    `_hidden_states` holds for both shapes unchanged.
    """
    inner = getattr(model, "model", None)
    if inner is not None and hasattr(inner, "layers"):
        return list(inner.layers)
    language_model = getattr(inner, "language_model", None) if inner is not None else None
    if language_model is not None and hasattr(language_model, "layers"):
        return list(language_model.layers)
    transformer = getattr(model, "transformer", None)
    if transformer is not None and hasattr(transformer, "h"):
        return list(transformer.h)
    if transformer is not None and hasattr(transformer, "layers"):
        return list(transformer.layers)
    return None


def _hidden_states(built: Built, hf: torch.nn.Module, enc: Dict[str, Any]):
    """The hidden states of one forward pass, counted against the config.

    N decoder layers give N+1 states ([0] is the embedding). Any other
    count means the model was not read whole -- on the old service, seven
    concurrent runs once answered 35, 15, 59 states where 37 was the number,
    for six months without an error -- and the reading is refused.
    """
    keep = {"logits_to_keep": 1} if "logits_to_keep" in inspect.signature(hf.forward).parameters else {}
    out = hf(**enc, output_hidden_states=True, **keep)
    states = out.hidden_states
    expected = _layers_in(built.config) + 1
    if states is None or len(states) != expected:
        raise RuntimeError(
            f"{built.dir_name} answered {0 if states is None else len(states)} hidden states, "
            f"its config names {expected}")
    return states


def concept_direction(built: Built, hf: torch.nn.Module, device,
                      contrast_pairs: List[Dict[str, str]],
                      target_layer: Optional[int]) -> Dict[str, Any]:
    """Read a concept as a direction in activation space (Zou et al. 2023).

    The two sides of a contrast pair differ in one respect, so the difference
    of their activations at the last token points along that respect.
    Normalized, so that a long pair does not outweigh a short one, the first
    principal component of those differences is what the pairs have in
    common: the direction.

    target_layer None reads in the middle of the stack, where Zou et al.
    read: the last layer is already committed to the next token. -1 is the
    last layer; other values index the hidden states directly.
    """
    differences, positives, negatives = [], [], []
    num_layers = _layers_in(built.config) + 1
    if target_layer is None:
        layer_idx = num_layers // 2
    else:
        layer_idx = target_layer if target_layer >= 0 else num_layers + target_layer
    layer_idx = max(0, min(layer_idx, num_layers - 1))

    with torch.inference_mode():
        for pair in contrast_pairs:
            _interrupted()
            pos = _hidden_states(built, hf, _encode(built, pair["positive"], device))
            neg = _hidden_states(built, hf, _encode(built, pair["negative"], device))
            # Read at the last token, the LAT position for decoder models
            # (Zou et al. 2023, C.1). Averaging over the whole sequence puts
            # the words the two sides do not share into the difference, and
            # they outweigh what the pairs are about: over ten held-out
            # true/false pairs the averaged axis placed 6-7 correctly, the
            # last-token axis 9 of 10 on a 1.7B model and 10 of 10 from 8B up.
            pos_hidden = pos[layer_idx][:, -1, :].float().squeeze(0)
            neg_hidden = neg[layer_idx][:, -1, :].float().squeeze(0)
            positives.append(pos_hidden)
            negatives.append(neg_hidden)
            differences.append(pos_hidden - neg_hidden)

    diff_matrix = torch.stack(differences)
    origin = (torch.stack(positives).mean(dim=0) + torch.stack(negatives).mean(dim=0)) / 2

    # How large an activation is at this layer of this model. Steering
    # strength is given as a share of it, because the same absolute push is
    # a nudge on one model and demolition on the next.
    activation_norm = float(torch.stack([h.norm() for h in positives + negatives]).mean())

    # The axis as Zou et al. (2023) build it in Appendix C.1: normalize each
    # pair difference, then take the first principal component of those
    # differences. C.1 pairs its stimuli unlabelled and in arbitrary order,
    # so +d and -d enter the cloud with equal right and its mean sits at
    # zero. Here the pairs ARE labelled (positive - negative), so that
    # symmetry is stated rather than drawn: the SVD runs UNCENTERED, which is
    # the same computation as feeding it every difference in both
    # orientations. Centering it instead subtracts exactly what the pairs
    # share and leaves the axis along which they differ from each other.
    eps = 1e-8
    unit_diffs = diff_matrix / diff_matrix.norm(dim=1, keepdim=True).clamp_min(eps)
    _u, S, Vh = torch.linalg.svd(unit_diffs, full_matrices=False)
    energy = float((S ** 2).sum())

    if energy < eps:
        # Both sides of every pair read identically. There is no axis to
        # find, and everything below would divide by zero.
        direction = torch.zeros_like(diff_matrix[0])
        explained_variance = 0.0
    else:
        direction = Vh[0]
        explained_variance = float(S[0] ** 2 / energy)
        # C.1 takes the component's sign from the labels; the SVD's own sign
        # is arbitrary. Positive means: towards the positive side of the pairs.
        if float(torch.dot(unit_diffs.mean(dim=0), direction)) < 0:
            direction = -direction

    # How far the pairs travel along that axis, in this layer's own units.
    # The axis is a unit vector; without this the steering hook would add a
    # push of length 1 to activations two orders of magnitude larger.
    direction_norm = torch.stack([torch.dot(d, direction).abs() for d in differences]).mean()
    direction_raw = direction_norm * direction

    # Where the two sides of the pairs stand on the axis, on average: the
    # scale a reading of a running text is laid on (performed's gauge), 0 at
    # the negative side and 1 at the positive one. Uncentred, because the
    # running text is read in the same coordinates.
    positive_mean = float(torch.stack([torch.dot(p, direction) for p in positives]).mean())
    negative_mean = float(torch.stack([torch.dot(n, direction) for n in negatives]).mean())

    # The plane the reading itself picks out: the first two right singular
    # vectors. The first axis is the steering direction, so a difference's x
    # is exactly what it contributes to the push and its y what stays behind;
    # `plane_share` says how much of the spread the projection keeps.
    if energy < eps or Vh.shape[0] < 2:
        second = torch.zeros_like(direction)
        plane_share = 0.0
    else:
        second = Vh[1]
        # Orthogonal to `direction` by construction, and the sign of a
        # singular vector is arbitrary; laying it on the first pair keeps the
        # picture from mirroring between two runs of the same pairs.
        if float(torch.dot(unit_diffs[0], second)) < 0:
            second = -second
        plane_share = float((S[0] ** 2 + S[1] ** 2) / energy)

    # How far the single pairs agree with that axis: 1.0 = all pull the same
    # way, around 0 = the pairs have no common direction.
    agreements = [torch.nn.functional.cosine_similarity(d, direction, dim=0).item()
                  for d in differences]
    pair_agreement = sum(agreements) / len(agreements)

    pair_projections = []
    for i, pair in enumerate(contrast_pairs):
        pair_projections.append({
            "positive": pair["positive"],
            "negative": pair["negative"],
            "projection": torch.dot(differences[i], direction).item(),
            "agreement": agreements[i],
            # Where this difference sits in the plane, as a unit vector: the
            # drawing wants a direction, and the lengths differ by orders of
            # magnitude between layers.
            "plane_x": float(torch.dot(unit_diffs[i], direction)) if energy >= eps else 0.0,
            "plane_y": float(torch.dot(unit_diffs[i], second)) if energy >= eps else 0.0,
            # Measured from the midpoint of the pairs, so the two sides come
            # out symmetric around zero. This scale belongs to the pairs.
            "positive_projection": torch.dot(positives[i] - origin, direction).item(),
            "negative_projection": torch.dot(negatives[i] - origin, direction).item(),
        })

    return {
        "activation_norm": activation_norm,
        "direction": direction,
        "direction_raw": direction_raw,
        "direction_norm": float(direction_norm),
        "positive_mean": positive_mean,
        "negative_mean": negative_mean,
        "pair_agreement": pair_agreement,
        "explained_variance": explained_variance,
        "plane_share": plane_share,
        "layer_idx": layer_idx,
        "num_layers": num_layers,
        "pair_projections": pair_projections,
    }


class _Stopper(_Stop):
    """The loader's stop (_Stop: ComfyUI was told to interrupt) with the
    surface's two rules on top: the answer began to loop, or it is past SOFT
    tokens and the piece just written closes a sentence."""

    def __init__(self, tokenizer, prompt_len: int, soft_tokens: Optional[int]):
        super().__init__(prompt_len)
        self.tokenizer = tokenizer
        self.soft_tokens = soft_tokens
        self.guard = RepetitionGuard()
        self.seen = 0
        self.reason: Optional[str] = None

    def __call__(self, input_ids, scores, **kwargs):
        done = bool(super().__call__(input_ids, scores, **kwargs)[0])
        fresh = input_ids[0][self.prompt_len + self.seen:]
        if fresh.numel() > 0:
            self.seen += int(fresh.numel())
            piece = self.tokenizer.decode(fresh, skip_special_tokens=True)
            if self.soft_tokens and self.seen >= self.soft_tokens and _closes_a_sentence(piece):
                self.reason = self.reason or "sentence"
                done = True
            if self.guard.feed(piece):
                self.reason = self.reason or "repetition"
                done = True
        return torch.full((input_ids.shape[0],), done, dtype=torch.bool, device=input_ids.device)


def steering_hook(terms: Callable[[], List[Tuple[float, torch.Tensor]]]):
    """A forward hook that adds strength * direction to a layer's output.

    `terms` is asked at every call, so the strengths may change between two
    tokens of one generation (performed); `steered` hands a list that stays
    the same. Each direction is cast to the dtype of the hidden state it is
    added to, at hook time, and the terms are added one after the other, so
    a single term is the computation `steered` always made. A call whose
    strengths are all 0 leaves the output as it is."""
    def hook_fn(module, module_input, output):
        hidden = output[0] if isinstance(output, tuple) else output
        moved = hidden
        for strength, vec in terms():
            if strength:
                moved = moved + strength * vec.to(hidden.dtype)
        if moved is hidden:
            return None
        if isinstance(output, tuple):
            return (moved,) + output[1:]
        return moved
    return hook_fn


def gauge_hook(put: Callable[[torch.Tensor], None], units: torch.Tensor,
               low: torch.Tensor, span: torch.Tensor):
    """A forward hook that reads a layer's output and changes nothing.

    The hidden state at the last position, the one the next token is drawn
    from, is laid on each axis (Zou et al. 2023, the reading that precedes
    the steering) and put on the scale of its pairs: 0 where the negative
    sides stand on average, 1 where the positive ones do (concept_direction's
    two means). `units` holds the unit axes as rows, `low` the negative
    means, `span` positive minus negative mean. `put` gets the values as a
    tensor, one per row, still where the model computes: turned into numbers
    after the pass (_Step.reading), they do not hold the pass up halfway.
    Hung before a steering hook on the same layer, it reads the state before
    the push: what the text written so far does to the model, and not the
    push itself."""
    def hook_fn(module, module_input, output):
        hidden = output[0] if isinstance(output, tuple) else output
        put((units @ hidden[0, -1, :].float() - low) / span)
        return None
    return hook_fn


def steered(built: Built, hf: torch.nn.Module, device, text: str,
            direction_raw: torch.Tensor, layer_idx: int, alphas: List[float],
            max_new_tokens: Optional[int], temperature: float, seed: int) -> List[Dict[str, Any]]:
    """One generation per strength, all off one reading and one seed.

    The same seed for all of them: two cells side by side then differ in
    the strength and in nothing else -- without that, a difference could
    always have been the draw. Strength 0 hangs no hook and is the untouched
    run.
    """
    enc = _encode(built, text, device)
    prompt_len = int(enc["input_ids"].shape[1])
    # The direction stays float32 here and takes the dtype of the hidden state
    # it is added to, at hook time. The dtype of the model's first parameter is
    # no measure of the dtype its stack computes in: a model may keep single
    # parameters in another precision, and an FP8 checkpoint keeps its linear
    # layers in FP8 while its activations are bf16.
    dir_vec = direction_raw.to(device=device, dtype=torch.float32).unsqueeze(0).unsqueeze(0)
    decoder_layers = _decoder_layers(hf)
    # hidden_states has N+1 entries ([0] = embedding), decoder_layers has N:
    # hidden_states[layer_idx] is the output of decoder_layers[layer_idx - 1].
    hook_layer_idx = layer_idx - 1
    if not decoder_layers or not (0 <= hook_layer_idx < len(decoder_layers)):
        raise RuntimeError(
            f"{built.dir_name}: no decoder layer for hidden state {layer_idx} "
            f"({'no decoder stack found' if not decoder_layers else f'{len(decoder_layers)} layers'})")
    hard = max_new_tokens if max_new_tokens and max_new_tokens > 0 else REPENG_HARD_TOKENS
    pad = built.tokenizer.pad_token_id if built.tokenizer.pad_token_id is not None else built.tokenizer.eos_token_id

    generations = []
    for strength in alphas:
        _interrupted()
        handle = None
        if strength != 0:
            terms = [(float(strength), dir_vec)]
            handle = decoder_layers[hook_layer_idx].register_forward_hook(steering_hook(lambda: terms))
        stop = _Stopper(built.tokenizer, prompt_len, REPENG_SOFT_TOKENS)
        try:
            gen_kwargs: Dict[str, Any] = dict(
                max_new_tokens=hard,
                do_sample=temperature > 0,
                repetition_penalty=DEFAULT_REPETITION_PENALTY,
                pad_token_id=pad,
                stopping_criteria=StoppingCriteriaList([stop]),
            )
            if temperature > 0:
                gen_kwargs["temperature"] = float(temperature)
            torch.manual_seed(int(seed))
            with torch.inference_mode():
                out = hf.generate(enc["input_ids"], attention_mask=enc.get("attention_mask"),
                                  **gen_kwargs)
        finally:
            if handle is not None:
                handle.remove()
        if stop.interrupted:
            _interrupted()
        generations.append({
            "alpha": float(strength),
            "text": built.tokenizer.decode(out[0], skip_special_tokens=True),
            "new_tokens": int(out.shape[1]) - prompt_len,
            "stopped_by": stop.reason or ("length" if int(out.shape[1]) - prompt_len >= hard else "end"),
        })
    return generations


def rep_engineering(dir_name: str, contrast_pairs: List[Dict[str, str]],
                    target_layer: Optional[int] = None, test_text: Optional[str] = None,
                    alphas: Optional[List[float]] = None, max_new_tokens: Optional[int] = None,
                    temperature: float = 0.7, seed: int = 0) -> Dict[str, Any]:
    """The reading and, with a test text, the projection and the steered
    generations. Returns the numbers the Representation Engineering
    surface reads; the caller adds the model's name."""
    if not contrast_pairs:
        raise ValueError("rep_engineering takes at least one contrast pair")
    for pair in contrast_pairs:
        if not isinstance(pair, dict) or not pair.get("positive") or not pair.get("negative"):
            raise ValueError("every contrast pair carries a positive and a negative text")
    built = get_built(dir_name, as_published=True)
    with built.lock:
        longest = max(len(built.tokenizer(t).input_ids)
                      for pair in contrast_pairs for t in (pair["positive"], pair["negative"]))
        if test_text:
            longest = max(longest, len(built.tokenizer(test_text).input_ids)
                          + (max_new_tokens if max_new_tokens and max_new_tokens > 0 else REPENG_HARD_TOKENS))
        reserve = _kv_cache_bytes(built.config, max(longest, 1024))
        device = _on_card(built, reserve)
        hf = built.module.hf
        try:
            reading = concept_direction(built, hf, device, contrast_pairs, target_layer)
            result: Dict[str, Any] = {
                "target_layer": reading["layer_idx"],
                "num_layers": reading["num_layers"],
                "embedding_dim": int(reading["direction"].shape[0]),
                "num_pairs": len(contrast_pairs),
                "pair_agreement": reading["pair_agreement"],
                "explained_variance": reading["explained_variance"],
                "plane_share": reading["plane_share"],
                "direction_norm": reading["direction_norm"],
                "activation_norm": reading["activation_norm"],
                "pair_projections": reading["pair_projections"],
            }
            if test_text:
                with torch.inference_mode():
                    states = _hidden_states(built, hf, _encode(built, test_text, device))
                # Same reading position as the axis: a mean-pooled state
                # projected onto a last-token axis would be a number from
                # another space.
                test_hidden = states[reading["layer_idx"]][:, -1, :].float().squeeze(0)
                result["test_text"] = test_text
                result["test_projection"] = torch.dot(test_hidden, reading["direction"]).item()
                if alphas:
                    result["generations"] = steered(
                        built, hf, device, test_text, reading["direction_raw"],
                        reading["layer_idx"], [float(a) for a in alphas],
                        max_new_tokens, temperature, seed)
                    result["seed"] = int(seed)
        finally:
            healed = _heal_capture(hf)
            if healed:
                logger.warning(f"[AI4ArtsEd LLM] put back {healed} forward methods left "
                               f"overwritten on {dir_name}")
    return result


# ---------------------------------------------------------------------------
# The played text: a generation whose temperature, axes and pace are read
# from _live_controls before every token, while the text is written.

# The event the node publishes on ComfyUI's websocket, one per piece of text,
# to the client that queued the prompt. The DevServer reads it
# (my_app/services/llm_client.py, LIVE_EVENT).
LIVE_EVENT = "ai4artsed.llm.live"

# Where a played text may be cut for the safety check and, in the injection
# mode, for a new control line: after a sentence end (closing quotes,
# brackets and emphasis marks may follow it) and at a line end.
# `_closes_a_sentence` above is the Representation Engineering surface's rule
# and stays as it is.
_PLAYED_ENDS = _SENTENCE_END + ("…",)
# Han and kana: scripts written without a space between words. In them every
# character may begin a word as far as a played text can tell, so a piece
# that begins with one is a word boundary like a piece that begins with white
# space; without this a slider would not act before the next line end in a
# Chinese or Japanese text. The DevServer releases words by the same rule
# (my_app/routes/text_routes.py, _UNSPACED).
_UNSPACED = re.compile("[\u3040-\u30ff\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff\U00020000-\U0002fa1f]")


def starts_a_word(piece: str) -> bool:
    """True when `piece` begins a new word: white space or a character of a
    script written without spaces (_UNSPACED) in front."""
    return piece[:1].isspace() or bool(_UNSPACED.match(piece))
# “ and ‘ close a German quotation; `.“` and `.**` are single tokens in common
# vocabularies, and a line ending in one would otherwise never close.
_PLAYED_CLOSERS = "\"'”’“‘»«›‹)]）」』】*_`"
# A period after these ends no sentence: an abbreviation the text goes on
# behind ("Dr. Müller", "ca. 12 km", "www.example"). With a number ("am 3.
# Oktober", "2." of a list, "2.0") and a single letter ("d. h.", "z. B.",
# "e.g.") they are the false ends of German and English text; a sentence that
# really ends on one of them is released with the next one. A rule of thumb,
# and named as one: it cuts the text for the check and the control line, it
# reads nothing into it.
_NOT_AN_END = frozenset((
    "dr", "prof", "st", "nr", "no", "ca", "bzw", "usw", "vgl", "ggf", "evtl", "inkl", "sog",
    "etc", "mr", "mrs", "ms", "vs", "jr", "sr", "www", "abs", "str", "jh", "mio", "mrd",
))

MODES = ("injection", "vector")

# The strength of an axis at its control's top (1.0), in the units of
# concept_direction's direction_raw: one mean pair difference along the
# axis. The top is meant to be the edge before the text collapses. Measured
# on the Text Lab's default 4B model (2026-11-21, one or two seeds each):
# "anger" from the carrier sentences darkens the text at 3 without anger,
# shows it at 4 and 5, comes apart at 6 and 7 and collapses at 9; the
# preset Emotion shows at 4, turns odd at 5 and collapses at 6; the preset
# Spannung is still whole at 6. 5 is the highest top at which none of the
# three collapsed. The edge differs per axis and per model and is not
# measured per axis; a request may give an axis its own scale.
VECTOR_SCALE_DEFAULT = 5.0


# ---------------------------------------------------------------------------
# The directions of the played text, read once per model and kept.
#
# A direction depends on the weights, the layer and the pairs and on nothing
# else, so it is read once and kept on disk under ComfyUI's user directory:
# a run finds it there and begins at once, and the preparing node
# (prepare_axes) reads the directions of the surface's axes for a model
# before anyone plays it. The weights are named by the folder, the bytes of
# their shards and the time their config was written: a model downloaded
# anew under the same name is read anew.

# What a kept direction holds: what a run needs of concept_direction's reading.
# A file without one of these (kept before the gauge's two means were) is
# read anew.
_KEPT = ("direction_raw", "layer_idx", "pair_agreement", "explained_variance",
         "direction_norm", "activation_norm", "positive_mean", "negative_mean")


def _directions_dir() -> str:
    return os.path.join(folder_paths.get_user_directory(), "ai4artsed", "directions")


def _direction_path(dir_name: str, pairs: List[Dict[str, str]],
                    target_layer: Optional[int]) -> str:
    path = weights_path(dir_name)
    weights = f"{_weight_bytes(path)}:{os.stat(os.path.join(path, 'config.json')).st_mtime_ns}"
    key = json.dumps({"dir": dir_name, "weights": weights, "layer": target_layer,
                      "pairs": [[p["positive"], p["negative"]] for p in pairs]},
                     ensure_ascii=False, sort_keys=True)
    return os.path.join(_directions_dir(), hashlib.sha256(key.encode("utf-8")).hexdigest() + ".pt")


def kept_direction(dir_name: str, pairs: List[Dict[str, str]],
                   target_layer: Optional[int]) -> Optional[Dict[str, Any]]:
    """The direction of these pairs on this model and layer, if it was read
    before (axis_direction); None otherwise, and where the file is unreadable."""
    path = _direction_path(dir_name, pairs, target_layer)
    if not os.path.isfile(path):
        return None
    try:
        kept = torch.load(path, map_location="cpu", weights_only=True)
    except Exception as e:  # noqa: BLE001
        logger.warning(f"[AI4ArtsEd live text] kept direction {path} unreadable ({e}); reading anew")
        return None
    if not isinstance(kept, dict) or not all(k in kept for k in _KEPT):
        return None
    return kept


def axis_direction(built: Built, hf: torch.nn.Module, device, dir_name: str,
                   pairs: List[Dict[str, str]], target_layer: Optional[int]) -> Dict[str, Any]:
    """The direction of an axis: kept, or read now (concept_direction) and kept."""
    kept = kept_direction(dir_name, pairs, target_layer)
    if kept is not None:
        return kept
    reading = concept_direction(built, hf, device, pairs, target_layer)
    kept = {k: reading[k] for k in _KEPT}
    kept["direction_raw"] = reading["direction_raw"].detach().float().cpu()
    path = _direction_path(dir_name, pairs, target_layer)
    part = f"{path}.{os.getpid()}.part"
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        torch.save(kept, part)
        os.replace(part, path)
    except (OSError, RuntimeError) as e:
        # Not kept: read again next time. The run goes on with it. torch.save
        # says a file it cannot open or write (no permission, a full disk)
        # with a RuntimeError, not an OSError.
        logger.warning(f"[AI4ArtsEd live text] direction not kept at {path}: {e}")
        try:
            os.remove(part)
        except OSError:
            pass
    return kept


def prepare_axes(dir_name: str, axes: List[Dict[str, Any]],
                 target_layer: Optional[int] = None) -> Dict[str, Any]:
    """The directions of `axes` ({id, word, contrast_pairs}) on this model,
    read where they are not kept yet. A model whose directions are all kept
    is not built at all. Returns {"axes": [{id, word, kept, layer,
    pair_agreement, explained_variance}]}: `kept` says the direction was
    there before this call."""
    for axis in axes:
        pairs = axis.get("contrast_pairs") if isinstance(axis, dict) else None
        if not isinstance(pairs, list) or not pairs or not axis.get("id") or not all(
                isinstance(p, dict) and p.get("positive") and p.get("negative") for p in pairs):
            raise ValueError("every axis carries an id and contrast pairs")
    found = {a["id"]: kept_direction(dir_name, a["contrast_pairs"], target_layer) for a in axes}
    missing = [a for a in axes if found[a["id"]] is None]
    read: Dict[str, Dict[str, Any]] = {}
    if missing:
        built = get_built(dir_name, as_published=True)
        with built.lock:
            longest = max(len(built.tokenizer(t).input_ids) for a in missing
                          for p in a["contrast_pairs"] for t in (p["positive"], p["negative"]))
            device = _on_card(built, _kv_cache_bytes(built.config, max(longest, 1024)))
            try:
                for axis in missing:
                    read[axis["id"]] = axis_direction(built, built.module.hf, device, dir_name,
                                                      axis["contrast_pairs"], target_layer)
            finally:
                healed = _heal_capture(built.module.hf)
                if healed:
                    logger.warning(f"[AI4ArtsEd LLM] put back {healed} forward methods left "
                                   f"overwritten on {dir_name}")
    out = []
    for axis in axes:
        d = found[axis["id"]] or read[axis["id"]]
        out.append({"id": axis["id"], "word": axis.get("word"), "kept": found[axis["id"]] is not None,
                    "layer": int(d["layer_idx"]), "pair_agreement": float(d["pair_agreement"]),
                    "explained_variance": float(d["explained_variance"])})
    return {"axes": out}


def closes_a_segment(piece: str, before: str = "") -> bool:
    """True when the text up to and including this piece can be released as
    a segment: a line end in the piece, or a sentence end at its tail,
    behind closing quotes, brackets or emphasis marks if any (`."` is a
    single token in common vocabularies, and a dialogue line would otherwise
    never close) -- except a period after a number, a single letter or one
    of _NOT_AN_END. `before` is the text written before the piece, where the
    word in front of a lone "." stands."""
    if "\n" in piece:
        return True
    tail = piece.rstrip().rstrip(_PLAYED_CLOSERS).rstrip()
    if not tail or not tail.endswith(_PLAYED_ENDS):
        return False
    if tail.endswith("."):
        word = re.search(r"(\w+)\.$", (before + tail)[-48:])
        if word:
            w = word.group(1)
            if w.isdigit() or len(w) == 1 or w.lower() in _NOT_AN_END:
                return False
    return True


def _tag_ids(tokenizer) -> Dict[int, str]:
    """The ids of the think-block tags (_Spoken.PAIRS) that the vocabulary
    has as tokens of their own: {id: tag}. Empty where the tokenizer lists
    no added tokens."""
    try:
        added = tokenizer.get_added_vocab()
    except Exception:
        return {}
    wanted = {tag for pair in _Spoken.PAIRS for tag in pair}
    return {int(i): s for s, i in added.items() if s in wanted}


class _Detok:
    """The text of a token stream, a piece per token where a piece is whole.

    Decoding token by token breaks a character that spans two tokens into
    replacement characters, and drops the leading space a SentencePiece
    token carries. So the tail is decoded from one token back (the prefix)
    and only what it adds over the prefix is handed out; a decode that ends
    in a replacement character is held until the next token completes it
    (`holding`). A token that adds no text at all (a special token) is left
    out of the window: the token after it is still decoded behind the text
    before it, and keeps its leading space on a decoder that strips one.

    The tags of a think block (_Spoken.PAIRS) are the exception. They are
    added tokens, and in some vocabularies special ones (Gemma 4's
    <|channel> and <channel|>): a decode that skips special tokens drops
    them, and the block's text would reach the played text with nothing
    around it to say it is thought. A tag is handed out by its id, as its
    text, and stays out of the window like any other special token."""

    def __init__(self, tokenizer):
        self.tokenizer = tokenizer
        self.ids: List[int] = []
        self.prefix = 0
        self.read = 0
        self.holding = False
        self.tags = _tag_ids(tokenizer)

    def feed(self, token_id: int) -> str:
        tag = self.tags.get(int(token_id))
        if tag is not None:
            return tag
        self.ids.append(int(token_id))
        dec = self.tokenizer.decode
        before = dec(self.ids[self.prefix:self.read], skip_special_tokens=True)
        after = dec(self.ids[self.prefix:], skip_special_tokens=True)
        if after.endswith("\ufffd"):
            self.holding = True
            return ""
        self.holding = False
        if len(after) > len(before):
            self.prefix, self.read = self.read, len(self.ids)
            return after[len(before):]
        self.ids.pop()
        return ""

    def mark(self) -> Tuple[int, int, int, bool]:
        """Where the stream stands, for `rewind`."""
        return len(self.ids), self.prefix, self.read, self.holding

    def rewind(self, mark: Tuple[int, int, int, bool]) -> None:
        """Back to `mark`: the tokens fed since are as if never drawn."""
        n, self.prefix, self.read, self.holding = mark
        del self.ids[n:]


def _line_value(strength: float) -> int:
    """A strength as the control line states it: a whole number from -10 to 10."""
    return int(round(10 * float(strength)))


class _Step:
    """What one token is drawn under: one reading of the controls per pass.

    A forward pre-hook on the model calls `begin` before every pass, the
    pass over the prompt included, and every pass yields the scores of
    exactly one token. `begin` writes the schedule entries that are due
    into the store as a control would, keeps the pace, and reads the store
    once. The steering hook (vector) adds the strengths of that reading,
    the temperature processor divides by its temperature, and the token
    carries it: what a token records is what acted on it.

    In the injection mode the strengths act through the control line
    (`freeze`), which is written anew at the next word as soon as a strength
    stands at another value of the line (`line_moved`, _PlayedStop); the
    tokens record the values in the line they were drawn under, and the
    temperature and pace of their own pass.

    The share of an axis (the part of the sentences it acts in) is played
    as a draw per sentence: every axis draws a number from [0, 1) when the
    run begins and again at every segment end that closes some text
    (`emitted`; a closing mark or a line end right behind a sentence end
    closes nothing new, and draws nothing), and acts
    in that sentence while its number is below its share; otherwise its
    strength is 0 there (`_acting`). The comparison is made at every
    reading, so share 1 is every sentence and share 0 none, at once, and a
    share moved within a sentence can switch it on or off there. The
    numbers come from a generator of their own, seeded by the run: the draw
    of the tokens is not touched, and the same seed under the same moves
    gives the same sentences. What a token records as its strengths is what
    acted on it, the share applied.

    `reading` is what the gauge hook (gauge_hook) read in the current pass,
    {axis id: value}; empty where no axis is read, and in the first pass of
    every generation (`opening`), whose last position is not the text: the
    chat template, and in the injection mode the control line just written
    behind the text."""

    def __init__(self, run_id: str, schedule: List[Dict[str, Any]],
                 axis_ids: Iterable[str] = (), seed: int = 0):
        self.run_id = run_id
        self.schedule = sorted(schedule, key=lambda e: int(e["at_token"]))
        self.next_entry = 0
        self.count = 0              # tokens drawn so far, over the whole run
        self.drawing = 0            # the index of the token the current pass draws
        self.current: Optional[Dict[str, Any]] = None
        self.frozen: Optional[Dict[str, float]] = None
        self.last_time: Optional[float] = None
        # Set once the run has heard from nobody for LIVENESS_SECONDS; the
        # stop ends the generation after the token of this pass.
        self.abandoned = False
        self.axis_ids = list(axis_ids)
        self._gate_draw = random.Random(int(seed))
        self.gates: Dict[str, float] = {}
        self.segment_closed()
        # The gauge's ids and values of the current pass (gauge_read).
        self._gauge: Optional[Tuple[List[str], torch.Tensor]] = None
        self._opening = False
        self.prefill = False
        # When the first pass began: the time a piece carries (`at`) counts
        # from there, and not from the loading before it.
        self.started: Optional[float] = None
        # Text other than white space was emitted since the last segment end.
        self._open_segment = False

    def opening(self) -> None:
        """A generation is about to begin: its first pass reads the prompt."""
        self._opening = True

    def gauge_read(self, ids: List[str], values: torch.Tensor) -> None:
        """What the gauge hook read in this pass; nothing in a first pass."""
        self._gauge = None if self.prefill else (ids, values)

    @property
    def reading(self) -> Dict[str, float]:
        if self._gauge is None:
            return {}
        ids, values = self._gauge
        return dict(zip(ids, values.tolist()))

    def segment_closed(self) -> None:
        """A sentence ended: every axis draws its number anew."""
        self.gates = {a: self._gate_draw.random() for a in self.axis_ids}

    def emitted(self, said: str, closes: bool) -> None:
        """A piece went out; where it closes a segment that holds text, the
        next sentence draws its numbers (segment_closed). White space and
        closing marks are no text: a quote behind a sentence end, and the
        line end behind it, close nothing new (closes_a_segment reads the
        same marks)."""
        if said.strip().strip(_PLAYED_CLOSERS):
            self._open_segment = True
        if closes and self._open_segment:
            self._open_segment = False
            self.segment_closed()

    def _acting(self, controls: Dict[str, Any]) -> Dict[str, float]:
        """The strengths of a reading of the store as they act in the
        current sentence: 0 for an axis whose number is not below its share."""
        shares = controls.get("shares", {})
        return {a: (s if self.gates.get(a, 0.0) < shares.get(a, 1.0) else 0.0)
                for a, s in controls["strengths"].items()}

    def _apply_due(self) -> None:
        while (self.next_entry < len(self.schedule)
               and int(self.schedule[self.next_entry]["at_token"]) <= self.count):
            # The run's own schedule: no sign of life from outside.
            _live_controls.put(self.run_id, self.schedule[self.next_entry].get("controls") or {},
                               touch=False)
            self.next_entry += 1

    def _silent(self) -> bool:
        if not self.abandoned and \
                _live_controls.silent_for(self.run_id) > _live_controls.LIVENESS_SECONDS:
            self.abandoned = True
            logger.warning(f"[AI4ArtsEd LLM] live run {self.run_id} heard from nobody for "
                           f"{_live_controls.LIVENESS_SECONDS:.0f} s; ending it")
        return self.abandoned

    def freeze(self) -> Dict[str, float]:
        """The strengths for a control line, as they stand now."""
        self._apply_due()
        self.frozen = self._acting(_live_controls.get(self.run_id))
        return self.frozen

    def line_moved(self) -> bool:
        """Whether a strength now stands at another value of the control line
        (_line_value) than the line the model reads: then the line is out of
        date, and a slider move that does not change the line is not. With
        the shares applied: a sentence that switches an axis on or off
        moves the line as a slider would."""
        if self.frozen is None:
            return False
        now = self._acting(_live_controls.get(self.run_id))
        return any(_line_value(now.get(k, 0.0)) != _line_value(v) for k, v in self.frozen.items())

    def _wait_for_pace(self) -> None:
        if self.last_time is None:
            return
        mm = comfy.model_management
        while not mm.processing_interrupted() and not self._silent():
            tempo = _live_controls.get(self.run_id)["tempo"]
            if tempo <= 0:
                return
            left = self.last_time + 1.0 / tempo - time.monotonic()
            if left <= 0:
                return
            # In slices, so that a stop and a faster pace reach the wait.
            time.sleep(min(left, 0.05))

    def begin(self, *_args, **_kwargs) -> None:
        self._apply_due()
        self._silent()
        self._wait_for_pace()
        self.last_time = time.monotonic()
        if self.started is None:
            self.started = self.last_time
        reading = _live_controls.get(self.run_id)
        reading["strengths"] = (dict(self.frozen) if self.frozen is not None
                                else self._acting(reading))
        self.current = reading
        self.drawing = self.count
        self.prefill, self._opening = self._opening, False
        self._gauge = None

    def drawn(self) -> None:
        self.count += 1


class _PlayedTemperature(LogitsProcessor):
    """The temperature of the current pass (_Step), in the place of the
    built-in one: generate is called with temperature 1.0 and no top-k or
    top-p, so this is the only scaling of the scores. 0 keeps the most
    probable token alone."""

    def __init__(self, step: _Step):
        self.step = step

    def __call__(self, input_ids, scores):
        t = float(self.step.current["temperature"])
        if t <= 0:
            top = scores.argmax(dim=-1, keepdim=True)
            kept = torch.full_like(scores, float("-inf"))
            return kept.scatter(1, top, scores.gather(1, top))
        return scores / t


class _PlayedStop(_Stop):
    """The loader's stop (ComfyUI was told to interrupt) with the played
    text's own rules: hands every whole piece to `emit` with the controls
    of its token, the gauge's reading of its pass, the seconds since the
    first pass began and whether it closes a segment, tells the step what
    went out (_Step.emitted: where a segment closed), feeds the run's
    repetition guard, and in the injection mode ends the call at the next
    word once the control line is out of date (_Step.line_moved).

    "The next word" is the first token whose piece begins with white space,
    or that follows text ending in white space (a line end that was a token
    of its own, so that the first word of a new line is a word too).
    That token was drawn under the old line, so it is taken back (`redraw`:
    not emitted, not counted, the detokenizer rewound) and the next call,
    under the new line, draws the word again. Inside a think block nothing
    is taken back: the block is no part of the text."""

    def __init__(self, prompt_len: int, step: _Step, detok: _Detok, guard: RepetitionGuard,
                 emit: Callable[[Dict[str, Any]], None], per_word: bool,
                 spoken: Optional[_Spoken] = None, before: str = ""):
        super().__init__(prompt_len)
        self.step, self.detok, self.guard, self.emit = step, detok, guard, emit
        # A think block the model opens itself is held back, as the chat's
        # stream holds it (_local_llm._Spoken); the template's own is closed
        # in the prompt (_render).
        self.spoken = spoken if spoken is not None else _Spoken()
        # The text released so far, for the word in front of a lone period.
        self.before = before
        self.per_word = per_word
        self.seen = 0
        # A word was drawn in this call (text other than white space).
        self.worded = False
        self.held_controls: Optional[Dict[str, Any]] = None
        self.held_index: Optional[int] = None
        self.held_reading: Optional[Dict[str, float]] = None
        self.text = ""
        self.redraw = False
        self.reason: Optional[str] = None

    def __call__(self, input_ids, scores, **kwargs):
        done = bool(super().__call__(input_ids, scores, **kwargs)[0])
        fresh = input_ids[0][self.prompt_len + self.seen:].tolist()
        for token_id in fresh:
            self.seen += 1
            controls = self.step.current
            index = self.step.drawing
            reading = self.step.reading
            mark = self.detok.mark()
            piece = self.detok.feed(token_id)
            # Never the first word of a call: it was drawn under the line as
            # it stood a moment ago, and a slider still moving would
            # otherwise take back every word and the text would stand still.
            # The first WORD, not the first token: behind the line in
            # brackets a model may begin with a space or a line end alone,
            # and the word after it would be taken back again and again.
            # Never a token that completes a character an earlier token
            # began (the mark says the stream was holding): taking back this
            # token alone would leave the beginning of the character behind,
            # and the character drawn again would decode behind it as a
            # replacement character. The next word boundary is near.
            if (self.per_word and self.worded and not mark[3] and piece
                    and (starts_a_word(piece) or self.before[-1:].isspace())
                    and not self.spoken.in_think and self.step.line_moved()):
                self.detok.rewind(mark)
                self.redraw = True
                done = True
                break
            self.step.drawn()
            said = self.spoken.feed(piece) if piece else ""
            if said.strip():
                self.worded = True
            # A piece carries the controls of its first token: the one that
            # began a character the next one completed (`holding`), or its
            # own. A token that adds no text (a special token), or only text
            # of a think block, begins none.
            if self.held_controls is None and (said or self.detok.holding):
                self.held_controls, self.held_index, self.held_reading = controls, index, reading
            self.text += piece
            if not said:
                if piece:
                    self.held_controls = self.held_index = self.held_reading = None
                continue
            closes = closes_a_segment(said, self.before)
            self.before = (self.before + said)[-64:]
            self.emit({"text": said, "controls": self.held_controls,
                       "closes": closes, "index": self.held_index,
                       "reading": self.held_reading,
                       "at": round(time.monotonic() - self.step.started, 3)})
            self.held_controls = self.held_index = self.held_reading = None
            self.step.emitted(said, closes)
            if self.guard.feed(said):
                self.reason = self.reason or "repetition"
                done = True
        if self.step.abandoned:
            self.reason = self.reason or "abandoned"
            done = True
        return torch.full((input_ids.shape[0],), done, dtype=torch.bool, device=input_ids.device)


def control_line(axes: List[Dict[str, Any]], strengths: Dict[str, float], line_item: str) -> str:
    """The control line of the injection mode: line_item per axis with
    {word} and {value} filled in, the value as a whole number from -10 to
    10 (_line_value), joined by a space. The wording is the caller's."""
    parts = []
    for axis in axes:
        value = _line_value(strengths.get(axis["id"], 0.0))
        parts.append(line_item.replace("{word}", str(axis["word"])).replace("{value}", str(value)))
    return " ".join(parts)


def _render(built: Built, instruction: str, prompt: str) -> str:
    """The prompt as the model reads it at the start of its answer: the
    chat template with the generation prompt and the think block closed.
    The instruction goes in as the system turn; a template that has no
    system turn (it raises for one) gets it at the head of the user turn."""
    template = built.processor if built.vision else built.tokenizer

    def as_text(messages):
        msgs = _with_images(messages, []) if built.vision else messages
        out = template.apply_chat_template(msgs, add_generation_prompt=True, tokenize=False,
                                           enable_thinking=False)
        return out[0] if isinstance(out, list) else out

    if not instruction:
        return _think_closed(as_text([{"role": "user", "content": prompt}]))
    try:
        return _think_closed(as_text([{"role": "system", "content": instruction},
                                      {"role": "user", "content": prompt}]))
    except Exception as e:
        logger.info(f"[AI4ArtsEd live text] {built.dir_name}: the template took no system turn "
                    f"({e}); the instruction heads the user turn")
        return _think_closed(as_text([{"role": "user", "content": f"{instruction}\n\n{prompt}"}]))


def _think_closed(rendered: str) -> str:
    """The rendered prompt with a think block it opens closed, empty.

    A template with the switch closes the block itself when it is told
    enable_thinking=False (an empty, closed block at the tail). One of the
    rows' templates ignores the switch and ends the prompt with the opener
    whatever it is told; its own way to close it puts the same empty, closed
    block there. Without it the played text would be the model's reasoning.
    Read off the tail the way the chat reads it (_local_llm.generate)."""
    if rendered.rstrip().endswith(_Spoken.OPEN):
        return rendered + _Spoken.CLOSE + "\n\n"
    return rendered


def _trained_window(built: Built) -> Optional[int]:
    """The positions the model was trained on (max_position_embeddings of
    its text side), or None where the config does not say."""
    cfg = getattr(built.config, "text_config", None) or built.config
    n = getattr(cfg, "max_position_embeddings", None)
    return n if isinstance(n, int) and not isinstance(n, bool) and n > 0 else None


def _ids(built: Built, text: str, device) -> torch.Tensor:
    """The rendered text as ids. The template wrote every special token it
    wants (a BOS included), so the tokenizer adds none."""
    ids = built.tokenizer(text, add_special_tokens=False, return_tensors="pt")["input_ids"]
    return ids.to(device)


def _played_config(hf: torch.nn.Module, built: Built, max_new_tokens: int):
    """The model's generation config with the built-in scaling and cut-offs
    switched off, so that the played temperature (_PlayedTemperature) is the
    only one. A checkpoint's generation_config.json names its own sampling
    (the Text Lab's default model: temperature 0.6, top_k 20, top_p 0.95),
    and generate takes it for every value a call leaves out; set here on a
    copy to values that filter nothing. generate fills what stands at None
    from the checkpoint again: `max_length` comes back where a checkpoint
    names one (transformers then logs that both lengths are set) and
    `max_new_tokens` wins over it; `min_p` would come back too, and none of
    the rows names one."""
    config = copy.deepcopy(hf.generation_config)
    pad = (built.tokenizer.pad_token_id if built.tokenizer.pad_token_id is not None
           else built.tokenizer.eos_token_id)
    for key, value in (("do_sample", True), ("temperature", 1.0), ("top_k", 0), ("top_p", 1.0),
                       ("min_p", None), ("typical_p", 1.0), ("epsilon_cutoff", 0.0),
                       ("eta_cutoff", 0.0), ("repetition_penalty", DEFAULT_REPETITION_PENALTY),
                       ("max_new_tokens", int(max_new_tokens)), ("max_length", None),
                       # The cache that grows with the sequence, which the
                       # booking follows (CacheBooking).
                       ("cache_implementation", "dynamic"),
                       ("pad_token_id", pad), ("eos_token_id", list(built.eos_ids))):
        setattr(config, key, value)
    return config


def _hang_axes(built: Built, hf: torch.nn.Module, dir_name: str, mode: str,
               read_axes: List[Dict[str, Any]], target_layer: Optional[int], step: "_Step",
               handles: List[Any], readings: List[Dict[str, Any]]) -> Optional[int]:
    """Read the directions of the axes that carry pairs and hang their hooks
    on the one layer they live in: first the gauge, on every axis whose
    scale holds, then in the vector mode the steering. The handles go to
    `handles`, what was read to `readings`; returns the hidden state the
    axes were read in."""
    layer_idx: Optional[int] = None
    longest = max(len(built.tokenizer(t).input_ids) for a in read_axes
                  for p in a["contrast_pairs"] for t in (p["positive"], p["negative"]))
    device = _on_card(built, _kv_cache_bytes(built.config, max(longest, 1024)))
    terms_of: List[Tuple[str, float, torch.Tensor]] = []
    gauged: List[Tuple[str, torch.Tensor, float, float]] = []
    for axis in read_axes:
        # Every axis asks for the same layer, so all are read in
        # one: the hooks below add and read them there together.
        # Kept where it was read before (prepare_axes, an earlier run).
        reading = axis_direction(built, hf, device, dir_name, axis["contrast_pairs"],
                                 target_layer)
        if layer_idx is not None and int(reading["layer_idx"]) != layer_idx:
            raise RuntimeError(f"{dir_name}: the axes were read in layers "
                               f"{layer_idx} and {int(reading['layer_idx'])}")
        layer_idx = int(reading["layer_idx"])
        vec = reading["direction_raw"].to(device=device, dtype=torch.float32)
        scale = None
        if mode == "vector":
            scale = axis.get("scale")
            scale = VECTOR_SCALE_DEFAULT if scale is None else float(scale)
            terms_of.append((axis["id"], scale, vec.unsqueeze(0).unsqueeze(0)))
        # The gauge runs the way the push does: only where the
        # positive side of the pairs stands beyond the negative
        # one along the steered direction (pairs that disagree
        # can put it behind: the direction's sign comes from the
        # normalised differences, the span from the raw ones).
        # And not in the last hidden state, which transformers
        # hands out after the final norm while the hook reads the
        # last layer before it.
        norm = float(reading["direction_norm"])
        span = float(reading["positive_mean"]) - float(reading["negative_mean"])
        gauge = (norm > 0 and span > 1e-6 * norm
                 and int(reading["layer_idx"]) < _layers_in(built.config))
        if gauge:
            gauged.append((axis["id"], vec / norm, float(reading["negative_mean"]), span))
        readings.append({
            "id": axis["id"], "word": axis["word"], "scale": scale, "gauge": gauge,
            # How far the two sides stand apart along the axis,
            # in mean pair differences: near 1 where the pairs
            # agree, near 0 where the gauge is mostly noise.
            "gauge_span": span / norm if norm > 0 else 0.0,
            "pair_agreement": reading["pair_agreement"],
            "explained_variance": reading["explained_variance"],
            "direction_norm": reading["direction_norm"],
            "activation_norm": reading["activation_norm"],
        })
    decoder_layers = _decoder_layers(hf)
    hook_layer_idx = layer_idx - 1 if layer_idx is not None else -1
    if not decoder_layers or not (0 <= hook_layer_idx < len(decoder_layers)):
        raise RuntimeError(
            f"{built.dir_name}: no decoder layer for hidden state {layer_idx}")

    if gauged:
        # First, so that it reads the state before the push.
        gauge_ids = [g[0] for g in gauged]
        handles.append(decoder_layers[hook_layer_idx].register_forward_hook(gauge_hook(
            lambda values: step.gauge_read(gauge_ids, values), torch.stack([g[1] for g in gauged]),
            torch.tensor([g[2] for g in gauged], device=device),
            torch.tensor([g[3] for g in gauged], device=device))))

    if terms_of:
        def terms():
            s = step.current["strengths"]
            return [(float(s.get(aid, 0.0)) * scale, vec) for aid, scale, vec in terms_of]

        handles.append(decoder_layers[hook_layer_idx].register_forward_hook(
            steering_hook(terms)))
    return layer_idx


def performed(dir_name: str, mode: str, instruction: str, prompt: str,
              axes: List[Dict[str, Any]], controls: Dict[str, Any], run_id: str, seed: int,
              on_token: Optional[Callable[[Dict[str, Any]], None]] = None,
              schedule: Optional[List[Dict[str, Any]]] = None,
              line_item: str = "{word}: {value}/10.",
              target_layer: Optional[int] = None,
              context_tokens: int = DEFAULT_CONTEXT_TOKENS) -> Dict[str, Any]:
    """A text written while its controls are played.

    `axes` is a list of {id, word, contrast_pairs?, scale?}. The controls
    (_live_controls) are the temperature, a strength from -1 to 1 per axis
    (below 0: away from the axis), a share from 0 to 1 per axis (the part
    of the sentences it acts in, drawn per sentence from the seed: _Step)
    and the pace in tokens per second (0: unpaced); `controls` are the
    values the run starts with, `schedule` a list of {at_token, controls}
    written into the store when that many tokens are drawn, as a control
    would.

    mode "injection": the strengths reach the model as a control line in
    its system turn (control_line, with `line_item`), under `instruction`,
    which says what the line means. When a strength moves to another value
    of the line, the generation stops at the next word (_PlayedStop), the
    prompt is rendered again with the new line and the text so far, and the
    model continues the same sentence from there. The line also stands in
    the text, in square brackets, where it took effect -- the start, or the
    word at which it was last written anew -- because a model reads what
    stands at the place it writes far more than a system turn above the
    text: measured on the Text Lab's default 4B model and on a 14B one with
    "anger" at 10 (2026-11-21, three seeds each), the line in the system
    turn alone turned one of three continuations angry, the same line also
    at that place all three on the 14B and sharpened all three on the 4B. Only the newest line stands in the
    text. While nothing moves, it writes on in one generation.

    mode "vector": the strengths are added at one layer, every token, as
    the Representation Engineering surface adds its axis (concept_direction,
    steering_hook): strength * scale * the axis of each axis's contrast
    pairs, all axes read in the same layer. One generation.

    In both modes the temperature is read before every token
    (_PlayedTemperature), and the run ends when the model ends it, when it
    begins to repeat itself (the repetition guard, over the whole text),
    at the context window, or when ComfyUI is told to interrupt.

    A vector run without axes is a run of temperature and pace alone: no
    direction is read and nothing is added ("layer" None).

    The gauge, in both modes: every axis that carries contrast pairs (in
    the vector mode, every axis) is also read off the text as it is
    written. Before every token the hidden state its axis lives in is laid
    on the axis, before the push, and put on the scale of the pairs, 0 at
    their negative and 1 at their positive side (gauge_hook). The scale is
    the pairs' own, read without a chat template; in the running text the
    value can stand off it, and it is a reading of the model, not of the
    text. An axis whose positive side does not stand beyond its negative
    one along the axis, or that is read in the last hidden state, is not
    read ("gauge" false). In the injection mode the gauge only reads.

    The run also ends itself when it has heard from nobody for
    _live_controls.LIVENESS_SECONDS (finish reason "abandoned").

    on_token gets {text, controls, closes, index, reading, at} for every
    whole piece: `reading` the gauge's {axis id: value} of the pass that
    drew its first token, `at` the seconds since the first pass began.
    Returns {"finish_reason", "seed", "mode", "tokens", "axes", "layer"}.
    A run that fails before it opens leaves its id closed
    (_live_controls.refuse).
    """
    if not _live_controls.valid_run_id(run_id):
        raise ValueError(f"run_id {run_id!r}: 1 to 64 letters, digits, '_' or '-'")
    try:
        return _performed(dir_name, mode, instruction, prompt, axes, controls, run_id, seed,
                          on_token, schedule, line_item, target_layer, context_tokens)
    except BaseException:
        _live_controls.refuse(run_id)
        raise


def _performed(dir_name, mode, instruction, prompt, axes, controls, run_id, seed,
               on_token, schedule, line_item, target_layer, context_tokens):
    if mode not in MODES:
        raise ValueError(f"mode {mode!r}: one of {', '.join(MODES)}")
    if not prompt or not prompt.strip():
        raise ValueError("the prompt is empty")
    ids_seen = set()
    for axis in axes:
        if not isinstance(axis, dict) or not isinstance(axis.get("id"), str) or not axis.get("word"):
            raise ValueError("every axis carries an id and a word")
        if axis["id"] in ids_seen:
            raise ValueError(f"axis id {axis['id']!r} stands twice")
        ids_seen.add(axis["id"])
        pairs = axis.get("contrast_pairs") or []
        if mode == "vector" and not pairs:
            raise ValueError(f"axis {axis['word']!r} has no contrast pairs; the vector mode "
                             f"reads its direction from them")
        if pairs and not (isinstance(pairs, list) and all(
                isinstance(p, dict) and p.get("positive") and p.get("negative") for p in pairs)):
            raise ValueError(f"axis {axis['word']!r}: every contrast pair carries a positive "
                             f"and a negative side")
    schedule = list(schedule or [])
    for entry in schedule:
        if not isinstance(entry, dict) or isinstance(entry.get("at_token"), bool) \
                or not isinstance(entry.get("at_token"), int) or entry["at_token"] < 0:
            raise ValueError("every schedule entry carries a whole at_token from 0 on")

    # The weights as published, as the Text Lab's readings read them: the
    # vector mode is rep_engineering's computation (a direction read off the
    # model, then a generation with it), and the injection mode runs on the
    # same build, so that the two positions of the switch differ in nothing
    # but the way the axes reach the model.
    built = get_built(dir_name, as_published=True)
    # The model's own window bounds the run: past the positions it was
    # trained on, transformers only logs a reminder and goes on writing.
    window = _trained_window(built)
    if window is not None:
        context_tokens = min(int(context_tokens), window)
    tokens: List[Dict[str, Any]] = []

    def emit(token: Dict[str, Any]) -> None:
        tokens.append(token)
        if on_token is not None:
            on_token(token)

    with built.lock:
        hf = built.module.hf
        step = _Step(run_id, schedule, [a["id"] for a in axes], seed)
        detok = _Detok(built.tokenizer)
        guard = RepetitionGuard()
        spoken = _Spoken()
        handles = []
        readings: List[Dict[str, Any]] = []
        layer_idx: Optional[int] = None
        _live_controls.open(run_id, controls, [a["id"] for a in axes])
        try:
            # The axes read off the model: every axis in the vector mode,
            # those that carry pairs in the injection mode (the gauge).
            read_axes = [a for a in axes if a.get("contrast_pairs")]
            if read_axes:
                try:
                    layer_idx = _hang_axes(built, hf, dir_name, mode, read_axes, target_layer,
                                           step, handles, readings)
                except Exception as e:  # noqa: BLE001
                    interrupt = getattr(comfy.model_management, "InterruptProcessingException", ())
                    if mode == "vector" or isinstance(e, interrupt):
                        raise
                    # The injection mode writes through its control line and
                    # the gauge only reads: a gauge that cannot be hung leaves
                    # the text to be written without it.
                    logger.warning(f"[AI4ArtsEd LLM] {dir_name}: no gauge for this run: "
                                   f"{type(e).__name__}: {e}")
                    for handle in handles:
                        handle.remove()
                    handles.clear()
                    readings.clear()
                    layer_idx = None
                    # A reading that broke off inside its forward pass (out of
                    # memory) leaves transformers' capture wrappers on the
                    # layers, and the text would carry them through every pass.
                    healed = _heal_capture(hf)
                    if healed:
                        logger.warning(f"[AI4ArtsEd LLM] put back {healed} forward methods left "
                                       f"overwritten on {dir_name}")

            handles.append(hf.register_forward_pre_hook(step.begin))
            torch.manual_seed(int(seed))
            finish: Optional[str] = None
            written = ""
            # Where the current control line took effect in the text: the
            # start, then the place of every new line (injection).
            line_at = 0
            while finish is None:
                _interrupted()
                if mode == "injection":
                    line = control_line(axes, step.freeze(), line_item) if axes else ""
                    head = f"{instruction}\n\n{line}" if instruction and line else (instruction or line)
                    text = written
                    if line:
                        # A typed word with a bracket in it would close the
                        # line early and stand in the text as the model's.
                        in_text = line.replace("[", "(").replace("]", ")")
                        mark = f" [{in_text}]" if line_at else f"[{in_text}]"
                        text = written[:line_at] + mark + written[line_at:]
                    text = _render(built, head, prompt) + text
                else:
                    text = _render(built, instruction, prompt)
                ids = _ids(built, text, torch.device("cpu"))
                prompt_len = int(ids.shape[1])
                if prompt_len >= context_tokens:
                    finish = "length"
                    break
                booking = CacheBooking(built, built.config, prompt_len, int(context_tokens), dir_name)
                step.opening()
                device = _on_card(built, booking.first_reserve())
                ids = ids.to(device)
                stop = _PlayedStop(prompt_len, step, detok, guard, emit,
                                   per_word=(mode == "injection" and bool(axes)), spoken=spoken,
                                   before="".join(t["text"] for t in tokens[-8:]))
                with torch.inference_mode():
                    out = hf.generate(
                        ids, attention_mask=torch.ones_like(ids),
                        generation_config=_played_config(hf, built, int(context_tokens) - prompt_len),
                        logits_processor=LogitsProcessorList(
                            [_PlayedTemperature(step), _Finite(dir_name, prompt_len)]),
                        stopping_criteria=StoppingCriteriaList([stop, booking]),
                    )
                written += stop.text
                if stop.interrupted:
                    _interrupted()
                    finish = "interrupted"
                elif stop.reason == "repetition":
                    finish = "repetition"
                elif stop.reason == "abandoned":
                    finish = "abandoned"
                elif int(out.shape[1]) > prompt_len and int(out[0, -1]) in built.eos_ids:
                    finish = "stop"
                elif stop.redraw:
                    line_at = len(written)
                    continue
                elif stop.generated >= int(context_tokens) - prompt_len:
                    finish = "length"
                else:
                    finish = "stop"
        finally:
            for handle in handles:
                handle.remove()
            _live_controls.close(run_id)
            healed = _heal_capture(hf)
            if healed:
                logger.warning(f"[AI4ArtsEd LLM] put back {healed} forward methods left "
                               f"overwritten on {dir_name}")
    return {
        "finish_reason": finish,
        "seed": int(seed),
        "mode": mode,
        "layer": layer_idx,
        "tokens": tokens,
        "axes": readings,
    }

