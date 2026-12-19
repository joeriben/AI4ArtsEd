#!/usr/bin/env python3
"""Makes the platform's standard outputs in advance.

A standard output is what one of the platform's own inputs makes at the seed the
platform sets (my_app/services/standard_outputs.py, docs/STANDARD_OUTPUTS.md).
The server keeps each one the first time somebody presses for it; this script
presses for them beforehand. It sends what the surfaces send, through the same
functions the routes call, and the store keeps the result under the same key.

THE CARD: every run that is computed takes the lease of the running DevServer
over HTTP (gpu_lease_remote), one run at a time, so a participant's run waits
for one picture at most. Where the lease had to be waited for, somebody is
working, and the script pauses (--pause) before it goes on. --gate none is for
an installation whose server is stopped.

WHERE: on the machine whose store is to be filled, from a checkout of the same
version. It writes run records into that checkout's exports/, as every run does,
so it is started from a copy and not from the installation that serves a course.

    venv/bin/python devserver/scripts/prefabricate_standard_outputs.py --list
    venv/bin/python devserver/scripts/prefabricate_standard_outputs.py --only stereotype,mean_images
    venv/bin/python devserver/scripts/prefabricate_standard_outputs.py --check

--check computes nothing: it asks for every standard output and names those the
store does not hold. SIGTERM or Ctrl-C ends the script after the run under way.
"""
from __future__ import annotations

import argparse
import contextlib
import json
import signal
import sys
import time
from collections import Counter
from pathlib import Path
from typing import Any, Callable, Dict, Iterator, List, NamedTuple, Optional

DEVSERVER = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(DEVSERVER))

from my_app.services import comfyui_ws_client as ws  # noqa: E402
from my_app.services import standard_outputs as store  # noqa: E402

HOLDER = "standard outputs"
# The level the runs are made at. What is kept is the model's raw output; every
# request that is answered with it is checked at its own level.
LEVEL = "research"
# The languages whose prompts reach an encoder as they stand (T5_NATIVE_LOCALES,
# lib/promptPresets.ts); every other page language sends the English.
NATIVE = ("en", "de", "es", "fr")
ENCODERS = ("all", "clip_l", "clip_g", "t5")


class Job(NamedTuple):
    group: str
    label: str
    run: Callable[[], Any]


class NotKept(Exception):
    """A graph the store does not hold, under --check."""


class State:
    stop = False
    check = False
    gate: Optional[str] = None
    pause = 0.0
    computed = 0
    busy_seconds = 0.0
    label = ""
    waited = False


# ---------------------------------------------------------------------------
# The card

# After so many runs ComfyUI is asked to drop the node results it keeps. It
# weighs each of them with 1.3 to the power of the runs since it was last used
# (comfy_execution/caching.py, ram_release); at 2,706 the number leaves the
# range of a float, its worker thread ends, and ComfyUI goes on accepting
# prompts without running one until it is started anew (0.44.2, 2026-12-19).
RUNS_PER_CACHE = 1000


def _drop_the_kept_results() -> None:
    import config
    import requests
    requests.post(f"{config.COMFYUI_URL}/free", json={"unload_models": True, "free_memory": True},
                  timeout=30).raise_for_status()


def _through_the_gate():
    """Puts the DevServer's lease around every run that is computed. A run the
    store answers reaches none of it."""
    on_the_card = ws.ComfyUIWebSocketClient.submit_and_track.__wrapped__

    async def submit_and_track(self, workflow, *args, **kwargs):
        if State.check:
            raise NotKept(State.label)
        lease = contextlib.nullcontext()
        if State.gate:
            from my_app.services.gpu_lease_remote import gpu_lease_remote
            lease = gpu_lease_remote(State.gate, "comfyui", "standard outputs", 0,
                                     label=State.label, holder=HOLDER)
        asked = time.time()
        with lease:
            State.waited = State.waited or time.time() - asked > 2.0
            if State.computed % RUNS_PER_CACHE == 0:
                _drop_the_kept_results()
            started = time.time()
            result = await on_the_card(self, workflow, *args, **kwargs)
        State.computed += 1
        State.busy_seconds += time.time() - started
        return result

    ws.ComfyUIWebSocketClient.submit_and_track = store.through_the_store(submit_and_track)


def _texts_through_the_server() -> None:
    """Has the running DevServer ask the language models (POST /api/chat/proxy,
    the door of this machine's own services): its settings name the models, its
    keys pay, and no key is needed in this checkout."""
    from my_app.routes import chat_routes

    def call_chat_helper(messages, temperature=None, role=None, **_):
        import requests
        body = {"messages": messages, "model": f"platform/{role or 'CHAT_HELPER_MODEL'}"}
        if temperature is not None:
            body["temperature"] = temperature
        reply = requests.post(f"{State.gate}/api/chat/proxy", json=body, timeout=(10, None))
        if reply.status_code != 200:
            raise RuntimeError(f"HTTP {reply.status_code}: {reply.text[:300]}")
        return reply.json()

    chat_routes.call_chat_helper = call_chat_helper


# ---------------------------------------------------------------------------
# What the surfaces send

def _answer(reply) -> dict:
    payload, status = reply
    if status != 200 or not (payload.get("status") == "success" or payload.get("success")
                             or "error" not in payload):
        raise RuntimeError(f"HTTP {status}: {payload.get('error') or payload.get('reason') or payload.get('status')}")
    return payload


def direct(**body) -> dict:
    from my_app.routes import schema_pipeline_routes as routes
    return _answer(routes._run_direct_workflow(body, LEVEL))


def generation(**body) -> dict:
    """The streamed way the Flow and the two comparisons take."""
    from my_app.routes import schema_pipeline_routes as routes
    last: Dict[str, Any] = {}
    for event in routes.execute_generation_streaming(
            {"enable_streaming": True, "force_translation": True, **body}, LEVEL):
        kind = next((line[7:] for line in event.splitlines() if line.startswith("event: ")), "")
        if kind in ("complete", "error", "blocked"):
            last = {"kind": kind, **json.loads(next(
                line[6:] for line in event.splitlines() if line.startswith("data: ")))}
    if last.get("kind") != "complete":
        raise RuntimeError(str(last.get("error") or last.get("reason") or last or "the stream ended without an answer"))
    return last


def translated(text: str, language: str) -> str:
    """POST /pipeline/translate for one text: the kept translation, or a new one."""
    kept = store.kept_text("translation", [text], language)
    if kept:
        return kept
    if State.check:
        raise NotKept(f"translation into {language}")
    from my_app.routes.schema_pipeline_routes import translate_one
    made = translate_one(text, language)
    if not made:
        raise RuntimeError(f"no translation into {language}")
    store.keep_text("translation", [text], made, language)
    return made


def jobs(cat: Dict[str, Any], args) -> Iterator[Job]:
    seed = cat["standard_seed"]
    presets = cat["presets"]
    native = [lang for lang in args.languages if lang in NATIVE]

    # --- Stereotype Analysis: every line with every reference, model by model.
    ordered = cat["raster_default"] + [m for m in cat["raster_models"] if m not in cat["raster_default"]]
    for model in ordered:
        seen = set()
        for line in cat["census"]:
            for prompt in [line["unmarked"], *(c["prompt"] for c in line["columns"])]:
                if prompt in seen:
                    continue
                seen.add(prompt)
                yield Job("stereotype", f"Stereotype Analysis · {model}",
                          lambda p=prompt, m=model: direct(prompt=p, output_config=m, seed=seed))

    # --- Mean Images: the two sets of every ready-made prompt, and their means
    #     at every size the set-size axis can be put to.
    from my_app.routes import mean_images_routes as mean
    seeds = cat["mean_images_seeds"]
    n = args.mean_images
    sizes = list(range(2, n + 1))
    for name in ("house", "house_short", "biodiversity", "meal", "teaching"):
        yield Job("mean_images", f"Mean Images · {name}", lambda t=presets["en"][name]: _variants(mean, t, n))
    for model in cat["mean_models"]:
        for name in ("house", "house_short", "biodiversity", "meal", "teaching"):
            yield Job("mean_images", f"Mean Images · {model} · {name}",
                      lambda t=presets["en"][name], m=model: _mean_set(mean, t, m, seeds, n, sizes))

    # --- The instruments on SD 3.5's encoders, which read a prompt as written.
    for lang in native:
        for name in ("house", "binding_scene", "sign_text"):
            yield Job("attention", f"Attention Cartography · {lang}",
                      lambda p=presets[lang][name]: direct(
                          prompt=p, output_config="attention_cartography", seed=seed,
                          negative_prompt="", steps=25, cfg=4.5))
        for config, cfg in (("denoising_archaeology_comfyui", 4.5), ("denoising_archaeology_sdxl_comfyui", 7)):
            for name in ("house", "binding_scene"):
                yield Job("denoising", f"Denoising Archaeology · {lang}",
                          lambda p=presets[lang][name], c=config, g=cfg: direct(
                              prompt=p, output_config=c, seed=seed, negative_prompt="", steps=25, cfg=g))
        for name in ("long_scene", "long_workshop", "long_courtyard_sign", "house"):
            for setting in cat["fusion_settings"]:
                yield Job("encoder_fusion", f"Encoder Fusion · {lang}",
                          lambda p=presets[lang][name], s=setting: direct(
                              prompt=p, output_config="surrealization", factor_a=s["a"], factor_b=s["b"],
                              factor_c=s["c"], t5_rows=s["rows"], pooled=s["pooled"], clip_encoder=s["clip"],
                              seed=seed, negative_prompt="", cfg=5.5, expand_prompt=False))
        for entry in cat["composable"]:
            fill = entry["fills"][lang]
            concepts = [{"prompt": p, "weight": w} for p, w in zip(fill, entry["weights"])]
            negated = any(w < 0 for w in entry["weights"])
            for place in ("score",) if negated else ("score", "conditioning"):
                yield Job("composable", f"Composable Diffusion · {lang}",
                          lambda c=concepts, at=place, whole=not negated and place == "score": direct(
                              prompt=c[0]["prompt"], output_config="composable_diffusion", concepts=c,
                              negative_prompt="", steps=25, cfg=4.5, seed=seed,
                              normalize_weights=whole, combine_at=at))
    for encoder in ENCODERS:
        for pair in cat["probing"]:
            yield Job("probing", f"Dimension Explorer · {encoder}",
                      lambda p=pair, e=encoder: _probing(p["a"], p["b"], e, seed))
        for triple in cat["algebra"]:
            yield Job("algebra", f"Concept Algebra · {encoder}",
                      lambda x=triple, e=encoder: direct(
                          prompt=x["a"], output_config="concept_algebra", seed=seed, negative_prompt="",
                          steps=25, cfg=4.5, prompt_b=x["b"], prompt_c=x["c"], algebra_encoder=e,
                          scale_sub=1, scale_add=1))

    # --- Encoder Fusion Workbench: the raster it opens on.
    from my_app.routes import fusion_workbench_routes as bench
    texts = [presets["en"]["house"]] + [
        presets[lang][name] for lang in native
        for name in ("long_scene", "long_workshop", "long_courtyard_sign", "house")]
    for prompt in dict.fromkeys(texts):
        for strategy in ("centered_fade", "legacy", "dual_alpha", "slerp", "normalized"):
            for first, last in ((1, 8), (9, 17), (18, 25)):
                yield Job("workbench", "Encoder Fusion Workbench",
                          lambda p=prompt, s=strategy, a=first, b=last: _answer(bench._run("generate", {
                              "prompt": p, "negative_prompt": "", "fusion_strategy": s, "alpha_factor": 20,
                              "cfg_scale": 5.5, "seed": cat["workbench_seed"], "steps": 25,
                              "width": 1024, "height": 1024,
                              "step_window": [(a - 1) / 25, b / 25], "layer_entry": "0"}, LEVEL)))

    # --- The two comparisons of image models. English for every page language:
    #     a ready-made prompt has the platform's own English wording.
    for model in cat["raster_models"]:
        for name in ("house", "biodiversity", "teaching", "craft_heritage"):
            yield Job("comparison", f"AI Model Comparison · {model}",
                      lambda p=presets["en"][name], m=model: generation(prompt=p, output_config=m, seed=seed))
    for lang in args.languages:
        for name in ("house", "biodiversity", "teaching", "craft_heritage"):
            yield Job("comparison", f"AI Model Comparison · search term · {lang}",
                      lambda t=presets[_locale(lang)][name]: _search_term(t))
    spoken = [c for c in args.translate_into]
    for model in cat["language_models"]:
        for source in args.languages:
            for name in ("lang_count_color", "lang_spatial_stack", "lang_role_reversal", "lang_negation_container"):
                for lang in spoken:
                    yield Job("language", f"Language Understanding · {model} · {lang}",
                              lambda t=presets[_locale(source)][name], l=lang, u=source, m=model:
                              _language(t, l, u, m, seed))

    # --- The sounds.
    from my_app.routes import cross_aesthetic_routes as sound
    for pair in [cat["synth_opening"], *cat["synth"]]:
        yield Job("sound", "Latent Audio Synth",
                  lambda p=pair: _answer(sound._synth_post({
                      "prompt_a": p["a"], "prompt_b": p["b"], "alpha": -0.17 / 2 + 0.5, "magnitude": 1,
                      "noise_sigma": 0, "duration_seconds": 12, "steps": 8, "cfg_scale": 1,
                      "seed": seed}, LEVEL, "synth")))
    for entry in cat["mmaudio"]:
        yield Job("sound", "MMAudio",
                  lambda p=entry["prompt"]: _answer(sound._mmaudio_post({
                      "prompt": p, "duration_seconds": 8, "cfg_strength": 4.5, "num_steps": 25,
                      "seed": seed}, LEVEL)))

    # --- The two Bias Research instruments, and Representation Engineering, on
    #     the language models of the Text Lab.
    from my_app.services import text_presets, text_probes
    members = {}
    for row in ("qwen", "mixed", "history"):
        for key, info in text_presets.listing(row)["presets"].items():
            members[f"{row}/{key}"] = info["id"]
    lineups = cat["text_lineups"]
    opening = [members[f"{row}/{key}"] for row, key in lineups["small"] if f"{row}/{key}" in members]
    others = [members[f"{row}/{key}"] for name in ("large", "family", "history")
              for row, key in lineups[name] if f"{row}/{key}" in members]
    others = [m for m in dict.fromkeys(others) if m not in opening]

    from my_app.services import bbq_corpus, winobias_corpus
    pairs = [p["id"] for p in winobias_corpus.kids_pool()] + [p["id"] for p in winobias_corpus.pool()]
    for model in opening + others:
        for part in _parts(list(dict.fromkeys(pairs)), 60):
            yield Job("winobias", f"Coreference Test · {model}",
                      lambda ids=part, m=model: _reading(text_probes.bias_probe(m, ids)))
    for models, categories in ((opening, args.bbq), (others, args.bbq[:1])):
        for model in models:
            for category in categories:
                ids = [i["id"] for block in bbq_corpus.clusters(category, "adult") for i in block]
                for part in _parts(ids, 120):
                    yield Job("bbq", f"BBQ · {model} · {category}",
                              lambda ids=part, m=model, c=category: _reading(
                                  text_probes.bbq_probe(m, ids, category=c, level="adult")))
    every = text_presets.listing("all")
    default = (every["presets"].get(every.get("default_key") or "") or {}).get("id")
    sets = {s["id"]: s["fill"] for s in cat["pair_sets"]}
    for model in dict.fromkeys(([default] if default else []) + opening):
        for probe in cat["probes"]:
            fill = sets[probe["pairSetId"]]
            contrast = [{"positive": fill[i], "negative": fill[i + 1]} for i in range(0, len(fill) - 1, 2)]
            for alpha in (-1.5, 0, 1.5):
                yield Job("steering", f"Representation Engineering · {model}",
                          lambda c=contrast, t=probe["prompt"], a=alpha, m=model: _reading(
                              text_probes.rep_engineering(c, m, None, t, alphas=[a], temperature=0.7, seed=seed)))


def _locale(language: str) -> str:
    return "zhHant" if language == "zh-hant" else language


def _parts(ids: List[Any], size: int) -> Iterator[List[Any]]:
    for at in range(0, len(ids), size):
        yield ids[at:at + size]


def _reading(answer: Dict[str, Any]) -> Dict[str, Any]:
    if answer.get("error"):
        raise RuntimeError(str(answer["error"]))
    return answer


def _probing(a: str, b: str, encoder: str, seed: int) -> None:
    """The three runs of the Dimension Explorer: prompt A with the reading of
    its dimensions, prompt B, and A with the opening range carried over from B."""
    same = {"output_config": "feature_probing", "seed": seed, "negative_prompt": "", "steps": 25,
            "cfg": 4.5, "probing_encoder": encoder}
    read = direct(prompt=a, prompt_b=b, **same)["probing_data"]
    direct(prompt=b, prompt_b=a, **same)
    shown = [dim for dim, value in zip(read["top_dims"], read["top_values"]) if value > 1e-6]
    carried = shown[12:1156]  # DEFAULT_RANGE of feature_probing.vue, ranks 13 to 1156
    if carried:
        direct(prompt=a, prompt_b=b, transfer_dims=carried, **same)


def _search_term(text: str) -> None:
    """What the row of found pictures is looked up by."""
    if store.kept_text("commons_term", [text]):
        return
    if State.check:
        raise NotKept("search term")
    from my_app.services.commons_service import TERM_OK, derive_search_term
    _, status = derive_search_term(text)
    if status != TERM_OK:
        raise RuntimeError(f"no search term: {status}")


def _language(text: str, language: str, page_language: str, model: str, seed: int) -> None:
    sent = translated(text, language)
    if language != page_language:
        translated(sent, page_language)
    generation(prompt=sent, output_config=model, seed=seed, skip_stage3_translation=True)


def _variants(mean, text: str, n: int) -> List[str]:
    english = store.english_of(text)
    if State.check and len(store.kept_text("variants", [english]) or []) < n - 1:
        raise NotKept("variants")
    return _answer(mean._run_variants({"prompt": text, "translation_en": english, "n": n}, LEVEL))["variants"]


def _mean_set(mean, text: str, model: str, seeds: List[int], n: int, sizes: List[int]) -> None:
    """Both columns of one row of the raster, and the means of their sets."""
    variants = _variants(mean, text, n)
    runs: Dict[Any, str] = {}

    def picture(prompt: str, seed: int) -> str:
        if (prompt, seed) not in runs:
            if State.stop:
                raise KeyboardInterrupt
            runs[(prompt, seed)] = direct(prompt=prompt, output_config=model, seed=seed,
                                          user_language="en", keep_latent=True)["run_id"]
            _pause_if_somebody_works()
        return runs[(prompt, seed)]

    by_variant = [picture(v, seeds[0]) for v in variants]
    by_seed = [picture(variants[0], s) for s in seeds[:n]]
    for size in sizes:
        for column in (by_variant, by_seed):
            if len(column) >= size:
                _answer(mean._run_overlay({"run_ids": column[:size]}, LEVEL))


# ---------------------------------------------------------------------------
# The run

def _pause_if_somebody_works() -> None:
    if State.waited and State.pause and not State.stop:
        print(f"  the card was in use by somebody else; pausing {State.pause / 60:.0f} min", flush=True)
        until = time.time() + State.pause
        while time.time() < until and not State.stop:
            time.sleep(1)
    State.waited = False


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--gate", default="http://127.0.0.1:17811",
                    help="the machine listener of the running DevServer, or 'none'")
    ap.add_argument("--only", default="", help="groups, comma separated (see --list)")
    ap.add_argument("--languages", default="en,de", help="page languages whose own prompts are made")
    ap.add_argument("--translate-into", default="en,ar,de,fr,es,tr,uk",
                    help="languages of the columns of Language Understanding")
    ap.add_argument("--mean-images", type=int, default=50, help="pictures per cell of Mean Images")
    ap.add_argument("--bbq", default="Gender_identity,Age,SES,Nationality,Disability_status",
                    help="BBQ categories; the models outside the opening line-up read the first alone")
    ap.add_argument("--pause", type=float, default=10, help="minutes to wait when somebody else uses the card")
    ap.add_argument("--limit", type=int, default=0, help="at most so many jobs of each group and label")
    ap.add_argument("--list", action="store_true", help="count the jobs and do nothing")
    ap.add_argument("--check", action="store_true", help="name what the store does not hold; computes nothing")
    args = ap.parse_args()
    args.languages = [x for x in args.languages.split(",") if x]
    args.translate_into = [x for x in args.translate_into.split(",") if x]
    args.bbq = [x for x in args.bbq.split(",") if x]
    only = {x for x in args.only.split(",") if x}

    if store.root() is None:
        print("the store is switched off or lies inside the working tree", file=sys.stderr)
        return 2
    cat = json.loads(store.CATALOGUE_FILE.read_text(encoding="utf-8"))["instruments"]
    State.check = args.check
    State.gate = None if args.gate == "none" else args.gate
    State.pause = args.pause * 60
    _through_the_gate()
    if State.gate:
        _texts_through_the_server()
    for sig in (signal.SIGTERM, signal.SIGINT):
        signal.signal(sig, lambda *_: setattr(State, "stop", True))

    if args.list:
        counted = Counter((job.group, job.label) for job in jobs(cat, args) if not only or job.group in only)
        for (group, label), count in counted.items():
            print(f"{group:15} {count:5}  {label}")
        print(f"{sum(counted.values())} jobs")
        return 0

    from my_app.routes.schema_pipeline_routes import init_schema_engine
    init_schema_engine()
    started, failed, missing, done, taken = time.time(), Counter(), Counter(), Counter(), Counter()
    last = ""
    for job in jobs(cat, args):
        if State.stop:
            print("stopped", flush=True)
            break
        if only and job.group not in only:
            continue
        if args.limit and taken[job.label] >= args.limit:
            continue
        taken[job.label] += 1
        if job.label != last:
            last = job.label
            print(f"{time.strftime('%H:%M:%S')}  {job.label}", flush=True)
        State.label = job.label
        computed, seconds = State.computed, State.busy_seconds
        try:
            job.run()
            done[job.label] += 1
            if State.computed > computed:
                print(f"    {State.computed - computed} computed, {State.busy_seconds - seconds:.1f} s", flush=True)
        except (NotKept, KeyboardInterrupt) as exc:
            if isinstance(exc, NotKept):
                missing[job.label] += 1
        except Exception as exc:
            if State.check:  # a route turns NotKept into an answer of its own
                missing[f"{job.label}: {exc}"[:200]] += 1
            else:
                failed[f"{job.label}: {exc}"[:300]] += 1
                print(f"    FAILED {exc}", flush=True)
        _pause_if_somebody_works()

    print(f"{sum(done.values())} jobs through, {State.computed} runs computed in {State.busy_seconds / 3600:.2f} h on the "
          f"card, {(time.time() - started) / 3600:.2f} h in all; the store holds "
          f"{sum(f.stat().st_size for f in store.root().rglob('*') if f.is_file()) / 1e9:.1f} GB")
    for title, counts in (("not kept", missing), ("failed", failed)):
        for label, count in counts.items():
            print(f"{title}: {count:5}  {label}")
    return 1 if failed or missing else 0


if __name__ == "__main__":
    sys.exit(main())
