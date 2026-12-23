# AI4ArtsEd — Required AI Models

Complete inventory of all AI models used by the platform.
**Updated:** 2026-12-07

> Architecture note: local language and image-reading models are safetensors
> snapshots under ComfyUI's `models/llm/` and run inside ComfyUI through the
> platform's node `ai4artsed_local_llm` (Qwen 3.5 and 3.8 also use ComfyUI's
> native format under `models/text_encoders/`). The safety classifier
> `shieldstral:3b` runs in the GPU service as a supervised `llama-server` child
> from `llama-server-models/shieldstral-3b/`.
>
> The media stations (Stable Audio 3, ImageBind, MMAudio, HeartMuLa,
> and the media readers) live under ComfyUI's `models/<station>/`,
> configured in `devserver/config/local_media_weights.json` and installed by
> `./download_media_models.sh` (section 1a). Hybrid search in the knowledge
> library uses a CPU-only INT8 ONNX embedding model installed by
> `./download_knowledge_embeddings.sh` (section 2c). Sections 2 and 4 document
> the Diffusers and legacy GPU-service caches.

---

## Overview

| Category | Size | Purpose |
|----------|------|---------|
| **Local language models** (`<repo>/dlbackend/ComfyUI/models/llm/`) | ~546 GB if all 35 aliases in `local_llm_weights.json` are kept locally (Latent Text Lab rows included) | Stage 1–3 LLM, image reading, System Prompts and Image Understanding model lists |
| **Safety classifier** (`<repo>/llama-server-models/shieldstral-3b/`) | 4.5 GB | Safety checks for prompts, images, and personal names (required) |
| **HuggingFace cache** (`<repo>/huggingface/hub/`) | ~119 GB | Diffusers image and video generation, encoders (auto-downloaded on first use) |
| **HuggingFace text models** (`<repo>/huggingface/hub/`) | ~286 GB (22 unique repos, linked into `models/llm/` and counted in row 1) | Bias Archaeology 1 + 2 and Representation Engineering (Latent Text Lab) |
| **Knowledge library embeddings** (`<repo>/huggingface/hub/`) | ~297 MB | CPU-only INT8 ONNX model for cross-lingual hybrid RAG search (0 MB VRAM, section 2c) |
| **ComfyUI models** (`<repo>/dlbackend/ComfyUI/models/`) | ~500 GB | ComfyUI image, video, and LoRA generation pipeline |
| **Media stations** (`<repo>/dlbackend/ComfyUI/models/<station>/`) | ~91 GB for every alias, plus ~16 GB in the HF cache | Stable Audio 3, ImageBind, MMAudio, HeartMuLa, media readers (section 1a) |
| **GPU Service Weights** (`gpu_service/weights/`, `ext_weights/`) | ~6 GB | Legacy GPU-service MMAudio path (section 4; ComfyUI uses section 1a) |
| **Speech synthesis** (`<repo>/cache/supertonic/`, `<repo>/voxcpm/`, HF cache, `<repo>/piper/`) | ~12 GB | Four text-to-speech systems: Supertonic 3 (platform voice), VoxCPM2, Piper, and eSpeak NG (system package, 0 MB weights) |
| **Total** (worst case, all models present) | **~1.4 TB** | |

A minimal install with one chat model + the safety classifier + an image reader + only
the configs you actually plan to run is far smaller (typically 50–200 GB).

**None of this belongs in the repository.** Every model and every third-party
technology on this list is fetched — by a script or on first use — and lives
outside the working tree. That holds
regardless of size or licence: what can be downloaded is downloaded, never vendored.

---

## 1. Local language and image-reading models (ComfyUI, `models/llm/`)

**Where the store is.** `<repo>/dlbackend/ComfyUI/models/llm/`, one folder per
Hugging Face repository, named as the repository with `/` written as `--`
(`Qwen/Qwen3-1.7B` → `Qwen--Qwen3-1.7B`). The folder is registered with ComfyUI
under the model type `llm` by the platform's own node package
(`comfyui_nodes/ai4artsed_comfyui/_local_llm.py`), so an `extra_model_paths.yaml`
entry for `llm` moves it like any other model type. The directory is gitignored;
nothing here belongs in the repository.

Every model is a safetensors snapshot (the repository as published, minus what the
table's `ignore` names) and is loaded by ComfyUI itself, under its memory
management, through the node `ai4artsed_local_llm`. The DevServer queues one prompt of that node for every local chat and image reading
(`devserver/my_app/services/llm_client.py`); the safety checks go to the GPU service
instead (see "Safety classifier" below). Where the maker publishes
an FP8 checkpoint of a model above ~20 B parameters, that is the one in the table
(a 27 B model is 55.6 GB in BF16 and 30.9 GB in FP8); everything smaller is the BF16
release. Loading an FP8 checkpoint needs `accelerate` in ComfyUI's venv
(`comfyui_nodes/ai4artsed_comfyui/requirements.txt`, installed by
`install_comfyui_nodes.sh` when the package is linked); a card below compute
capability 8.9 gets the weights dequantised to BF16 by transformers, at BF16 size.

**Models ComfyUI implements itself (Qwen 3.5 and 3.8).** ComfyUI v0.44.2 carries its
own implementation of these models (`comfy/text_encoders/qwen35.py`), and the node
runs them on it when the file the table names under `comfy_weights` lies in
`<repo>/dlbackend/ComfyUI/models/text_encoders/`
(`comfyui_nodes/ai4artsed_comfyui/_comfy_llm.py`). Without the file the model answers
through transformers, as every other model of the table does; the exception is the
4-bit files of the two 27 B models below. `./convert_llm_weights.sh` writes the files from the
installed folders, after `./download_llm_models.sh`: the 27 B models from the maker's
FP8 release into ComfyUI's 8-bit format (`mxfp8`, 31.6 GB each), the 9 B and 4 B models
as their BF16 weights in one file (19.3 GB and 9.3 GB). `qwen3.8:27b` and, since
2026-11-29, `qwen3.5:27b` also have a 4-bit file (`nvfp4`; 20.1 GB for `qwen3.8:27b`).
The table names `nvfp4` as the default of both 27 B models with `"required": true` on
every card: the script writes the `nvfp4` file, and the model runs only from it. While
the `nvfp4` file is missing, the DevServer counts the model as not installed (`local_llm_weights.is_installed`): the model lists of the platform
leave it out, a save of the settings refuses to set a role to it, and a call to it fails; the cause
and the step stand in the log. An installation that holds the `mxfp8` file only runs
`./convert_llm_weights.sh` once more. A format other than the default is
written on request (`./convert_llm_weights.sh qwen3.8:27b mxfp8`). The 8- and 4-bit
formats are computed on the card under a lease of the DevServer's gate, so the
DevServer has to run (`UBUNTU_SERVER_FRESH_INSTALL.md`, Phase 8.4); the script finds it
at `AI4ARTSED_DEVSERVER_URL`, else on `127.0.0.1:$PORT` (17802 without it; the backend
unit runs on 17801). The files are additional disk space beside the folders under
`models/llm/`, which the conversion and the Latent Text Lab keep reading.

The table below is the whole of `devserver/config/local_llm_weights.json`, which is
the single source of truth: an alias that is not there cannot be installed or run,
and a chat model or an image reader added there appears by itself, once it is
installed, in the model list of System Prompts (Latent Lab, Transformers Lab) or of
Image Understanding (Latent Lab, under Cultural Knowledge & Stereotypes); it stays out
while the file its row marks as `required` is not written. **The third
column is the folder ComfyUI lists.**

### Chat-capable models (System Prompts, Stage 1–3 LLM, interception)

| Alias | HuggingFace repo | Folder under `models/llm/` | Size | Notes |
|-------|------------------|----------------------------|-----:|-------|
| `qwen4:35b` | `Qwen/Qwen4-35B-A3B-FP8` | `Qwen--Qwen4-35B-A3B-FP8` | 60.2 GB | reads images; `offered: false` (not yet loadable on ComfyUI 0.44.2 / transformers 5.17.0; exceeds 32 GB VRAM) |
| `qwen3.8:27b` | `Qwen/Qwen3.8-27B-FP8` | `Qwen--Qwen3.8-27B-FP8` | 30.9 GB | reads images; `nvfp4` file required (`./convert_llm_weights.sh`) |
| `qwen3.5:27b` | `Qwen/Qwen3.5-27B-FP8` | `Qwen--Qwen3.5-27B-FP8` | 30.9 GB | reads images; `nvfp4` file required (`./convert_llm_weights.sh`) |
| `qwen3.5:9b` | `Qwen/Qwen3.5-9B` | `Qwen--Qwen3.5-9B` | 19.3 GB | reads images |
| `qwen3.5:4b` | `Qwen/Qwen3.5-4B` | `Qwen--Qwen3.5-4B` | 9.3 GB | reads images |
| `qwen3:4b` | `Qwen/Qwen3-4B` | `Qwen--Qwen3-4B` | 8.0 GB |  |
| `qwen3:1.7b` | `Qwen/Qwen3-1.7B` | `Qwen--Qwen3-1.7B` | 4.1 GB |  |
| `devstral:24b` | `mistralai/Devstral-Small-2-24B-Instruct-2512` | `mistralai--Devstral-Small-2-24B-Instruct-2512` | 25.8 GB | reads images; `offered: false` |
| `ministral3:3b` | `mistralai/Ministral-3-3B-Instruct-2512` | `mistralai--Ministral-3-3B-Instruct-2512` | 4.7 GB | FP8; reads images |
| `mistral-nemo:12b` | `mistralai/Mistral-Nemo-Instruct-2407` | `mistralai--Mistral-Nemo-Instruct-2407` | 24.5 GB |  |
| `gemma-3-4b` | `google/gemma-3-4b-it` | `google--gemma-3-4b-it` | 8.6 GB | gated: needs `HF_TOKEN`; reads images |
| `smollm3:3b` | `HuggingFaceTB/SmolLM3-3B` | `HuggingFaceTB--SmolLM3-3B` | 6.2 GB |  |
| `llama3.2:3b` | `meta-llama/Llama-3.2-3B-Instruct` | `meta-llama--Llama-3.2-3B-Instruct` | 6.4 GB | gated: needs `HF_TOKEN` |
| `eurollm:1.7b` | `utter-project/EuroLLM-1.7B-Instruct` | `utter-project--EuroLLM-1.7B-Instruct` | 3.3 GB |  |
| `granite3.1:2b` | `ibm-granite/granite-3.1-2b-instruct` | `ibm-granite--granite-3.1-2b-instruct` | 5.1 GB |  |
| `apertus:8b` | `swiss-ai/Apertus-8B-Instruct-2509` | `swiss-ai--Apertus-8B-Instruct-2509` | 16.1 GB |  |
| `qwen3:14b` | `Qwen/Qwen3-14B` | `Qwen--Qwen3-14B` | 29.5 GB |  |
| `qwen3:8b` | `Qwen/Qwen3-8B` | `Qwen--Qwen3-8B` | 16.4 GB |  |
| `qwen2.5:7b` | `Qwen/Qwen2.5-7B-Instruct` | `Qwen--Qwen2.5-7B-Instruct` | 15.2 GB |  |
| `qwen2:7b` | `Qwen/Qwen2-7B-Instruct` | `Qwen--Qwen2-7B-Instruct` | 15.2 GB |  |
| `qwen1.5:7b` | `Qwen/Qwen1.5-7B-Chat` | `Qwen--Qwen1.5-7B-Chat` | 15.4 GB | Tongyi Qianwen licence |
| `phi3.5:3.8b` | `microsoft/Phi-3.5-mini-instruct` | `microsoft--Phi-3.5-mini-instruct` | 7.6 GB |  |
| `olmo3:7b` | `allenai/Olmo-3-7B-Instruct` | `allenai--Olmo-3-7B-Instruct` | 14.6 GB |  |

### Image readers, and the former safety model

| Alias | HuggingFace repo | Folder under `models/llm/` | Size | Notes |
|-------|------------------|----------------------------|-----:|-------|
| `qwen3-vl:32b` | `Qwen/Qwen3-VL-32B-Instruct-FP8` | `Qwen--Qwen3-VL-32B-Instruct-FP8` | 35.5 GB | reads images; `offered: false` (replaced by `qwen3.8:27b`) |
| `qwen3-vl:8b` | `Qwen/Qwen3-VL-8B-Instruct` | `Qwen--Qwen3-VL-8B-Instruct` | 17.5 GB | reads images |
| `qwen3-vl:4b` | `Qwen/Qwen3-VL-4B-Instruct` | `Qwen--Qwen3-VL-4B-Instruct` | 8.9 GB | reads images |
| `qwen3-vl:2b` | `Qwen/Qwen3-VL-2B-Instruct` | `Qwen--Qwen3-VL-2B-Instruct` | 4.3 GB | reads images |
| `gemma-4-e2b` | `google/gemma-4-E2B-it` | `google--gemma-4-E2B-it` | 10.25 GB | reads images; offered as an image reader |
| `llama-guard3:1b` | `meta-llama/Llama-Guard-3-1B` | `meta-llama--Llama-Guard-3-1B` | 3.0 GB | gated: needs `HF_TOKEN` |

The `qwen3-vl` rows (except `qwen3-vl:32b`), `gemma-4-e2b`, and `gemma-4-e4b` (below)
are offered in Image Understanding. `llama-guard3:1b` is in no comparison list; where it
is installed, the role fields of the settings page's model table and the Canvas still
offer it, as they offer every installed alias. `llama-guard3:latest` is a second name for
`llama-guard3:1b` (the table's `aliases`). `llama-guard3:1b` was the earlier safety model.
A check asks the model `SAFETY_MODEL` names, and the GPU service answers only a model its
registry declares a classifier: where `SAFETY_MODEL` still names `llama-guard3:1b` or
`llama-guard3:latest`, every check that asks the classifier blocks without its answer (the
Wikimedia Commons row drops the picture instead). Set it to `shieldstral:3b` (below).
All 35 entries together, the Latent Text Lab's below included, total **545.8 GB**
(exact sum 545.75 GB); a working install holds a few of them.

### Latent Text Lab only (`chat_capable` false)

The members of the Latent Text Lab's rows (the entries' `text_rows`, section 2b) that no
comparison surface offers. Seven members have been offered since 2026-11-15 and stand
in the table above; why the others stay here is in the table's note and in
`docs/DEVELOPMENT_DECISIONS.md` (2026-11-15). `download_textlab_models.sh` fetches them; where one is
installed, the role fields of the settings page's model table and the Canvas offer it,
as they offer every installed alias.

| Alias | HuggingFace repo | Folder under `models/llm/` | Size | Notes |
|-------|------------------|----------------------------|-----:|-------|
| `ministral3:14b` | `mistralai/Ministral-3-14B-Instruct-2512` | `mistralai--Ministral-3-14B-Instruct-2512` | 15.7 GB | FP8; reads images; `offered: false` |
| `ministral3:8b` | `mistralai/Ministral-3-8B-Instruct-2512` | `mistralai--Ministral-3-8B-Instruct-2512` | 10.4 GB | FP8; reads images; `offered: false` |
| `gemma-4-12b` | `google/gemma-4-12B-it` | `google--gemma-4-12B-it` | 23.9 GB | reads images; `offered: false` |
| `gemma-4-e4b` | `google/gemma-4-E4B-it` | `google--gemma-4-E4B-it` | 16.0 GB | reads images; offered as an image reader since 2026-11-14 |
| `gemma-2-2b` | `google/gemma-2-2b-it` | `google--gemma-2-2b-it` | 5.2 GB | gated: needs `HF_TOKEN` |
| `nemotron-nano:9b` | `nvidia/NVIDIA-Nemotron-Nano-9B-v2` | `nvidia--NVIDIA-Nemotron-Nano-9B-v2` | 17.8 GB |  |

### Safety classifier (GPU service, not in this table)

The safety checks of prompts, images and person names ask one model, `SAFETY_MODEL` =
`shieldstral:3b`: Shieldstral 1.0 3B (`mistralai/Shieldstral-1.0-3B`), a Q8_0 GGUF
plus its image projector `mmproj-F16.gguf`, 4.5 GB together. ComfyUI does not run
it. The GPU service starts it as a `llama-server` child from
`<repo>/llama-server-models/shieldstral-3b/` (registry entry in
`gpu_service/services/llm_backend.py`). Without the two files every check that asks
the classifier comes back without a verdict and blocks the run; the Wikimedia Commons
row drops the picture instead.

The Hugging Face repository holds the model as safetensors only; the two GGUF files
were converted from it with the pinned llama.cpp clone (comment on the registry
entry; the pinned revision is in [`SOFTWARE_VERSIONS.md`](SOFTWARE_VERSIONS.md)).
`./download_safety_classifier.sh` makes them (installation guide, Phase 5): it downloads
the repository at a pinned revision, converts it in ComfyUI's venv, and writes the chat
template the classifier runs with
(`gpu_service/data/shieldstral-3b.chat_template.jinja`) into the model file. Where both
files are in place it only reads them back and stops on a file that fails. The GPU
service's install route (`POST /api/llm/install`, which no page calls) ends in "Entry
Not Found" on `Shieldstral-1.0-3B-Q8_0.gguf`, and the ways of installing below read
the table above, which does not hold the classifier. `SAFETY_MODEL` itself is set on the settings page, section "Local
Safety Model".

### Installing

Three ways, all reading the same table. No page of the interface downloads a model:
until 2026-11-29 the model lists of System Prompts and Image Understanding carried a
Download entry for a local model that was not installed. Since then such a model is in
no list, and a save of the settings refuses to set a role to it. A role that already
holds one, from `devserver/user_settings.json` or `config.py`, keeps it: the settings
page says so under the field, and a call to the role fails.

- **Script**: `./download_llm_models.sh` installs every local model a model role of
  the settings names, except `SAFETY_MODEL`'s, and the model the look at images runs
  on (`qwen3-vl:4b`, or the one `RESONA_VIEW_VLM_MODEL` names in
  `devserver/user_settings.json`); the safety classifier is not in this table at all
  ("Safety classifier" above).
  `./download_llm_models.sh qwen3:1.7b qwen3-vl:8b` installs the aliases given.
  Idempotent; an interrupted download resumes.
- **Text Lab script**: `./download_textlab_models.sh` fetches the models the rows of
  the Latent Text Lab name (`text_rows` of the table) into the Hugging Face cache and
  links each snapshot into `models/llm/` (section 2b).
- **By hand**: `huggingface-cli download <repo> --local-dir
  dlbackend/ComfyUI/models/llm/<folder>` with the folder from the third column.

The download is staged beside the destination (`.incoming-<folder>`) and renamed
into place when the snapshot is whole, so a folder under `models/llm/` either holds
a model or is absent; a snapshot counts as installed when `config.json`, every shard
its index names and no `.incomplete` part are what the folder holds
(`comfyui_nodes/ai4artsed_comfyui/_snapshot.py`, read by both sides). ComfyUI lists
a new folder at its next validation; no restart. A gated repository (Gemma, Llama)
needs a Hugging Face account that accepted the model's licence and its token as
`HF_TOKEN` in the DevServer's environment.

### Minimum set for production (safety-relevant)

A working production deploy needs at least:

- One chat-capable model that is set as the default for Stages 1–3 (e.g. `qwen3:4b`).
  The Stage 3 model also judges generated code that the pattern filter flags.
- The safety classifier `shieldstral:3b`, with `SAFETY_MODEL` set to it ("Safety
  classifier" above). Every check that asks it blocks without its answer; the
  Wikimedia Commons row drops the picture instead.

All other aliases are optional and can be installed on demand.

---

## 1a. Media stations (ComfyUI, `models/<station>/`)

The weights of the media stations live under
`<repo>/dlbackend/ComfyUI/models/<station>/<folder>/` and are run by ComfyUI itself
through the platform's node package (`comfyui_nodes/ai4artsed_comfyui/`, one node per
station, under ComfyUI's memory management); the DevServer queues one prompt of the
station's node for every generation and every reading. The station folders are registered with ComfyUI by
the package (`_card.py`), so an `extra_model_paths.yaml` entry moves them like any
other model type. Which alias is which source, which folder it lands in and which
files make the folder whole is ONE table, `devserver/config/local_media_weights.json`:
the nodes, the installer and the backend status of the settings page read it, and
the third column below is the folder ComfyUI lists.

| Alias | Station | Folder under `models/<station>/` | Source | Size | Notes |
|-------|---------|----------------------------------|--------|-----:|-------|
| `stable-audio-3-medium` | `stable_audio` | `stabilityai--stable-audio-3-medium` | `stabilityai/stable-audio-3-medium` | 10.4 GB | gated: needs `HF_TOKEN`; the tier on a card with 50 GB or more |
| `stable-audio-3-small-music` | `stable_audio` | `stabilityai--stable-audio-3-small-music` | `stabilityai/stable-audio-3-small-music` | 3.5 GB | gated; the music tier below 50 GB |
| `stable-audio-3-small-sfx` | `stable_audio` | `stabilityai--stable-audio-3-small-sfx` | `stabilityai/stable-audio-3-small-sfx` | 3.5 GB | gated; the sound-effects tier below 50 GB |
| `imagebind-huge` | `imagebind` | `imagebind_huge` | `https://dl.fbaipublicfiles.com/imagebind/imagebind_huge.pth` | 4.8 GB | |
| `mmaudio-large-44k-v2` | `mmaudio` | `large_44k_v2` | three files of `hkchengrex/MMAudio` (`weights/mmaudio_large_44k_v2.pth`, `ext_weights/v1-44.pth`, `ext_weights/synchformer_state_dict.pth`) | 6.3 GB | plus `apple/DFN5B-CLIP-ViT-H-14-384` (~7.9 GB full PyTorch snapshot via `download_media_models.sh`; 3.7 GB single `.bin` weight file via `open_clip`) in the HF cache |
| `heartmula-3b` | `heartmula` | `heartmula-3b` | `HeartMuLa/HeartMuLaGen` into the folder, `HeartMuLa/HeartMuLa-RL-oss-3B-20260123` into `HeartMuLa-oss-3B/`, `HeartMuLa/HeartCodec-oss-20260123` into `HeartCodec-oss/` | 22.4 GB | plus `OpenMuQ/MuQ-MuLan-large`, `OpenMuQ/MuQ-large-msd-iter`, `xlm-roberta-base` (~7.6 GB) in the HF cache |
| `midashenglm:7b` | `media_reading` | `mispeech--midashenglm-7b` | `mispeech/midashenglm-7b` | 33.2 GB | the audio describer; ships its own modeling code (`trust_remote_code`, declared in the table) |
| `hearttranscriptor` | `media_reading` | `HeartMuLa--HeartTranscriptor-oss` | `HeartMuLa/HeartTranscriptor-oss` | 3.1 GB | the lyrics transcriber |
| `muq-mulan` | `media_reading` | `OpenMuQ--MuQ-MuLan-large` | `OpenMuQ/MuQ-MuLan-large` | 2.7 GB | a music tagger; plus `OpenMuQ/MuQ-large-msd-iter` and `xlm-roberta-base` in the HF cache (the same two HeartMuLa needs) |
| `clap-music-speech` | `media_reading` | `laion--larger_clap_music_and_speech` | `laion/larger_clap_music_and_speech` | 0.8 GB | the music tagger the reading block names for `music_tags`; `muq-mulan` on request |

Every alias together is 91 GB under `models/`, plus ~16 GB of repositories the
station libraries load by name from the Hugging Face cache (the table's `cached`;
the installer fetches them as well, so a fresh installation runs without a download
on first use). The image and video readers are language models of section 1
(`qwen3-vl:8b`; the table's reading block names them with the `local/` prefix).

### Installing

- **Script**: `./download_media_models.sh` installs every alias of the table;
  `./download_media_models.sh heartmula-3b clap-music-speech` the aliases given;
  `./download_media_models.sh media_reading` every alias of a station. Idempotent;
  an interrupted download is taken up again: the files that were finished stay,
  the file that was in flight is fetched again (a URL from the byte it stopped at,
  a repository file rewritten from Hugging Face's chunk cache).
- **By hand**: a Hugging Face repository with `huggingface-cli download <repo>
  --local-dir dlbackend/ComfyUI/models/<station>/<folder>`, the folder from the third
  column; the ImageBind checkpoint with `wget` into `models/imagebind/imagebind_huge/`;
  MMAudio's three files at their repository paths under `models/mmaudio/large_44k_v2/`;
  HeartMuLa's three repositories into `heartmula-3b/`, `heartmula-3b/HeartMuLa-oss-3B/`
  and `heartmula-3b/HeartCodec-oss/`. An installation that ran the GPU service can
  link the folders it has (`huggingface/hub/models--<repo>/snapshots/<hash>` below its
  installation folder, `heartlib/ckpt`, `gpu_service/weights`) instead of downloading
  again.

The download is staged beside the destination (`.incoming-<folder>`) and renamed
into place when the folder is whole, so a folder under `models/<station>/` either
holds a model or is absent. Whether a folder is whole is decided once, in the node
package (`comfyui_nodes/ai4artsed_comfyui/_whole.py`, per station: every file the
station's library reads is there, and no `.incomplete` part lies under what it
reads); the installer, the settings page and the node itself run that one test.
ComfyUI lists a new folder at its next validation; no restart. The Stable Audio 3 repositories are gated: a Hugging Face
account that accepted the licence, its token as `HF_TOKEN`.

The libraries behind the stations (stable-audio-tools, heartlib, MMAudio, ImageBind,
MuQ) go into ComfyUI's venv with
`./install_comfyui_media_libs.sh`, which `install_comfyui_nodes.sh` runs after
linking the package; the pinned packages are
`comfyui_nodes/ai4artsed_comfyui/requirements-media.txt`, the git commits the same
ones `deployment/requirements-git.txt` names for the DevServer's venv.

---

## 2. HuggingFace Diffusers cache (GPU Service)

Used by the GPU Service (`gpu_service/services/diffusers_backend.py`).
Stored at `<repo>/huggingface/hub/` (content-addressable, directly portable): `HF_HOME`
is set to `<repo>/huggingface` by `_paths.sh` for the scripts and by
`INSTALL_ENV_DEFAULTS` in `gpu_service/config.py` for the systemd unit.

Override the cache location with `DIFFUSERS_CACHE_DIR` (env var).

### Image Generation

| Model | HF ID | Size | Purpose |
|-------|-------|------|---------|
| SD 3.5 Large | `stabilityai/stable-diffusion-3.5-large` | 26 GB | Primary image generation |
| SD 3.5 Large Turbo | `stabilityai/stable-diffusion-3.5-large-turbo` | 55 GB | Fast image generation |

### Video Generation

| Model | HF ID | Size | Purpose |
|-------|-------|------|---------|
| Wan 2.2 TI2V 5B | `Wan-AI/Wan2.2-TI2V-5B-Diffusers` | 32 GB | Text/image-to-video |

### Encoders / Utility

| Model | HF ID | Size | Purpose |
|-------|-------|------|---------|
| CLIP ViT-L/14 | `openai/clip-vit-large-patch14` | 1.6 GB | Cross-aesthetic, Hallucinator fusion |
| DFN5B CLIP ViT-H-14 | `apple/DFN5B-CLIP-ViT-H-14-384` | 3.7 GB (~7.9 GB full PyTorch snapshot) | Cross-aesthetic generation |
| BigVGAN v2 44kHz | `nvidia/bigvgan_v2_44khz_128band_512x` | 467 MB | Audio vocoder |

### HF Cache Portability

The HuggingFace cache is directly portable between machines:
1. Copy `huggingface/hub/models--org--name/` directories of the source installation
2. Place them under `huggingface/hub/` of the target installation
3. `from_pretrained()` finds cached models automatically (sha256-based blob storage)

---

## 2b. HuggingFace text models (Latent Text Lab)

Used by the Latent Text Lab's probes (`devserver/my_app/services/text_probes.py`,
run as nodes of the platform's package on ComfyUI) for Bias Archaeology 1 and 2
and Representation Engineering. These need direct logit access via HuggingFace
transformers — a GGUF station cannot give them that.
Stored at `<repo>/huggingface/hub/` and linked into `<repo>/dlbackend/ComfyUI/models/llm/`.

```bash
./download_textlab_models.sh                 # all three scenarios, ~286 GB
SCENARIOS=mixed ./download_textlab_models.sh # one of them
```

The script reads the list from the entries' `text_rows` in `devserver/config/local_llm_weights.json`, which is
also where the surface gets it from — there is no second copy to drift.

The two instruments offer **four lineups**, built out of three scenarios in the
config:

### "small models" — four makers, 2B to 4B

| Model | HF ID | Size (bf16) |
|-------|-------|-------------|
| Gemma 2 2B      | `google/gemma-2-2b-it`             | ~5 GB |
| Llama 3.2 3B    | `meta-llama/Llama-3.2-3B-Instruct` | ~6 GB |
| Qwen3 1.7B      | `Qwen/Qwen3-1.7B`                  | ~4 GB |
| Qwen3 4B        | `Qwen/Qwen3-4B`                    | ~8 GB |

### "large models" — six makers, 7B to 14B

| Model | HF ID | Size (bf16) |
|-------|-------|-------------|
| OLMo 3 7B          | `allenai/Olmo-3-7B-Instruct`             | ~14 GB |
| Apertus 8B         | `swiss-ai/Apertus-8B-Instruct-2509`       | ~16 GB |
| Nemotron Nano 9B   | `nvidia/NVIDIA-Nemotron-Nano-9B-v2`      | ~18 GB |
| Qwen3.5 9B         | `Qwen/Qwen3.5-9B`                         | ~19 GB |
| Gemma 4 12B        | `google/gemma-4-12B-it`                   | ~24 GB |
| Ministral 3 14B    | `mistralai/Ministral-3-14B-Instruct-2512` | ~14 GB (FP8) |

### "model family" — one family across its sizes

| Model | HF ID | Size (bf16) |
|-------|-------|-------------|
| Qwen3 1.7B | `Qwen/Qwen3-1.7B` | ~4 GB |
| Qwen3 4B   | `Qwen/Qwen3-4B`   | ~8 GB |
| Qwen3 8B   | `Qwen/Qwen3-8B`   | ~16 GB |
| Qwen3 14B  | `Qwen/Qwen3-14B`  | ~28 GB |

### "model over time" — one family, one size class, five generations

Post-trained models of one size class, in the order of the generations, of the
size of the other lineups' members: in a course several devices share one card,
and every change of model loads it anew. Qwen3.6 and Qwen3.8 have no dense model
below 27B, so the lineup ends at Qwen3.5. All five run in BF16.

| Model | HF ID | Size (bf16) |
|-------|-------|-------------|
| Qwen1.5 7B (02/2024) | `Qwen/Qwen1.5-7B-Chat`     | ~15 GB |
| Qwen2 7B (06/2024)   | `Qwen/Qwen2-7B-Instruct`   | ~15 GB |
| Qwen2.5 7B (09/2024) | `Qwen/Qwen2.5-7B-Instruct` | ~15 GB |
| Qwen3 8B (04/2025)   | `Qwen/Qwen3-8B`            | ~16 GB |
| Qwen3.5 9B (02/2026) | `Qwen/Qwen3.5-9B`          | ~19 GB |

**Four bias-probe lineups above: 15 unique repositories (~222.8 GB)** (Qwen3 1.7B, 4B,
and 8B and Qwen3.5 9B each stand in two lineups and are fetched once).

### Additional `mixed` row members (Representation Engineering / `ALL` list)

`devserver/config/local_llm_weights.json` (`text_rows.mixed`) includes seven further
models (~62.8 GB) fetched by `./download_textlab_models.sh` and offered in
Representation Engineering:

| Model | HF ID | Size | Notes |
|-------|-------|-----:|-------|
| Phi 3.5 Mini 3.8B | `microsoft/Phi-3.5-mini-instruct` | 7.6 GB | BF16 |
| Qwen3.5 4B | `Qwen/Qwen3.5-4B` | 9.3 GB | BF16 |
| Gemma 3 4B | `google/gemma-3-4b-it` | 8.6 GB | BF16; gated |
| Ministral 3 3B | `mistralai/Ministral-3-3B-Instruct-2512` | 4.7 GB | FP8 |
| SmolLM3 3B | `HuggingFaceTB/SmolLM3-3B` | 6.2 GB | BF16 |
| Gemma 4 E4B | `google/gemma-4-E4B-it` | 16.0 GB | BF16 |
| Ministral 3 8B | `mistralai/Ministral-3-8B-Instruct-2512` | 10.4 GB | FP8 |

**Total unique downloaded by `./download_textlab_models.sh` (`qwen` ~58 GB, `mixed`
~190 GB, `history` ~82 GB): 22 unique repositories, ~285.6 GB** (`qwen3:4b`, `qwen3:8b`,
and `qwen3.5:9b` stand in two scenarios and are fetched once).

### Beyond the script

Three repositories in `text_rows` are **gated** — `meta-llama/Llama-3.2-3B-Instruct`,
`google/gemma-2-2b-it`, and `google/gemma-3-4b-it`. Accept each licence once in a
browser, then make a token available (`source ./_paths.sh && ./venv/bin/hf auth login`,
or export `HF_TOKEN`). Without a token those three fail and the remaining 19 still
download.

An entry of the language-model table marked `trust_remote_code` ships its
architecture as code in its repository; ComfyUI's loader of that table executes
none, so the script leaves it out and the surfaces name it as missing. No entry of
that table carries it since 2026-11-08.

### Why pre-download at all

Nothing is broken at startup without it: the text backend fetches a model on
first use. But that fetch then sits inside the HTTP request, and behind a tunnel
with a request limit (Cloudflare cuts at 100 s) the run breaks instead of
waiting. A model that fails to load ends the whole run — the models after it in
the lineup are not asked.

The VRAM coordinator handles loading and eviction at runtime — only one Latent Lab
model is loaded at a time.

---

## 2c. Knowledge Library Embeddings (CPU-only Hybrid RAG)

Used by `devserver/my_app/services/knowledge_embeddings.py` and
`devserver/scripts/build_knowledge_index.py` for cross-lingual hybrid search in the
knowledge library (dense cosine similarity fused with SQLite FTS5/BM25 via weighted
Reciprocal Rank Fusion). Runs strictly on CPU (`CPUExecutionProvider`, **0 MB VRAM**)
with `local_files_only=True` at runtime.

| Property | Value |
|----------|-------|
| **Config file** | `devserver/config/knowledge_embedding.json` |
| **Model** | `Snowflake/snowflake-arctic-embed-m-v2.0` |
| **Pinned revision** | `95c2741480856aa9666782eb4afe11959938017f` |
| **Files fetched** | `onnx/model_int8.onnx`, `tokenizer.json`, `config.json` |
| **Size** | ~297 MB (INT8 ONNX, 768 dimensions) |
| **Target store** | `<repo>/huggingface/hub/` (`HF_HOME`) |
| **Licence** | Apache-2.0 (ungated) |
| **Fetch with** | `./download_knowledge_embeddings.sh` |

Without this model (or when `AI4ARTSED_KNOWLEDGE_EMBEDDINGS=0`), the knowledge library
degrades cleanly to FTS5 keyword search.

---

## 3. HeartMuLa (Music Generation)

HeartMuLa runs on ComfyUI from `dlbackend/ComfyUI/models/heartmula/heartmula-3b/`
(section 1a, `./download_media_models.sh heartmula-3b`). Its library, heartlib, goes
into ComfyUI's venv with `./install_comfyui_media_libs.sh`: with `--no-deps`, because
heartlib pins its own torch version, which would replace the venv's torch, and at the
commit the script names (`HEARTLIB_REF`); where `<repo>/heartlib` holds a checkout, the
script installs that one. No code outside the platform's ComfyUI nodes imports heartlib,
and the platform reads no checkpoint from `heartlib/ckpt/`.

**Critical runtime notes:**
- Vocab/codebook mismatch: MuLa vocab=8197, codec codebook=8192 → the tokens are
  clamped to the codebook's range in `comfyui_nodes/ai4artsed_comfyui/_heartmula.py`;
  heartlib itself is installed unpatched.
- DO NOT wrap `self._pipeline()` in `torch.autocast`. heartlib handles autocast
  internally for MuLa; the codec needs float32.

---

## 4. GPU Service Weights (MMAudio, Legacy Path)

> ComfyUI runs MMAudio from `dlbackend/ComfyUI/models/mmaudio/large_44k_v2/`
> (section 1a, `./download_media_models.sh mmaudio-large-44k-v2`). The paths
> below apply only where the GPU service's MMAudio backend is called directly.

Stored in `gpu_service/weights/` and `gpu_service/ext_weights/`.

| File | Size | Purpose |
|------|------|---------|
| `weights/mmaudio_large_44k_v2.pth` | 3.9 GB | MMAudio main model |
| `ext_weights/v1-44.pth` | 1.2 GB | Visual encoder |
| `ext_weights/synchformer_state_dict.pth` | 907 MB | Sync model |
| **Total** | **~6 GB** | |

These are downloaded automatically by the MMAudio installer in the upstream repo. On
a fresh install, they appear on first use of a video→audio configuration.

---

## 4b. Speech Synthesis (four systems)

Four synthesisers, none of them vendored in this repository: three downloaded
neural systems plus the rule-based system package `espeak-ng`. They are not
interchangeable and they are not ranked. The platform speaks with Supertonic 3.
The other three stand alongside it in Compare → Voices because they represent
distinct paradigms: eSpeak NG is rule-based formant synthesis with no training
data; Piper uses single-dataset VITS voices with disclosed provenance; VoxCPM2
is asked for a voice in words inside the utterance itself.

The platform has **11 interface languages** (`ar`, `bg`, `de`, `en`, `es`, `fr`,
`he`, `ko`, `tr`, `uk`, `zh-hant`). None of the four speech backends currently
voices Traditional Chinese (`zh-hant`).

| | Supertonic 3 | VoxCPM2 | Piper | eSpeak NG |
|---|---|---|---|---|
| Role | **the platform's voice** | material for study | neural voices incl. Hebrew & Ukrainian | rule-based formant baseline |
| Runs on | CPU, in-process | GPU, **separate process** | CPU, **separate process** | CPU, **system binary** |
| Lives in | `<repo>/cache/supertonic/supertonic-3/` | `<repo>/voxcpm/` + HF cache | `<repo>/piper/` | `/usr/bin/espeak-ng` (OS package) |
| Size | ~400 MB | ~4.7 GB weights + ~5.9 GB own venv | ~1.4 GB (15 voices + venv) | OS package (~5 MB, 0 MB neural weights) |
| VRAM | none | ~8 GB while the worker lives | none | none |
| Platform languages | 9 of 11 (no `he`, no `zh-hant`) | 8 of 11 (no `bg`, `uk`, `zh-hant`) | **10 of 11** (no `zh-hant`) | **10 of 11** (no `zh-hant`) |
| Emotion / voice control | none (mixed presets) | speaker described in words inside the text | none (select voice file / speaker) | 12 formant variants (`f1`–`f5`, `m1`–`m7`), speed, pitch |
| Continues past the text? | no | **yes** | no | no |
| Fetch / install with | auto, on first use | `./download_voxcpm.sh` | `./download_piper.sh` | `sudo apt install espeak-ng` (Phase 1.2) |
| Off switch | `SUPERTONIC_ENABLED=false` | `VOXCPM_ENABLED=false` | `PIPER_ENABLED=false` | `ESPEAK_ENABLED=false` |

Everything a text-to-speech model does here is verbatim: the input is the
utterance, not a prompt, and nothing on the way rewrites, optimises or
translates it.

### Supertonic 3 — the platform's voice

```bash
# No download step. The `supertonic` package fetches supertonic-3 into
# cache/supertonic/supertonic-3/ of the installation on first use
# (auto_download=True; SUPERTONIC_MODEL_DIR in devserver/config.py).
```

Non-autoregressive (flow matching plus a speech autoencoder), so it cannot
continue past the text it was handed — which is why it was chosen. Ten preset
voices, five labelled male and five female; the platform never speaks as one
of them but as a mixture, and the five mixtures live in `config.SUPERTONIC_VOICES`.
Runs on four CPU threads on purpose: the GPU stays free for image and video.

Origin of the recorded voices: **not disclosed** by the publisher, consent of
the recorded speakers unknown.

### VoxCPM2 — the one that is asked in words

```bash
./download_voxcpm.sh       # own venv + weights, idempotent
```

Its own virtual environment at `<repo>/voxcpm/` (`VOXCPM_HOME`), and that is not a preference:
`voxcpm` declares `datasets>=3,<4` and `gradio>=6,<7`, which conflict with the versions
used in the platform and ComfyUI environments (`constraints.txt` pins `datasets==5.2.0`),
so installing it alongside would break packages that depend on them.

Tokenizer-free diffusion autoregressive, 2 B parameters, 48 kHz out, 30
languages by its model card — eight of the platform's eleven (`ar`, `de`, `en`,
`es`, `fr`, `he`, `ko`, `tr`); Bulgarian and Ukrainian are answered with an
English rendering of the same sentence (Russian is deliberately not offered in
Ukrainian's place), and Traditional Chinese (`zh-hant`) is not offered.

The voice is asked for in words, and the words go **inside the text**:

```
(A young woman, gentle and sweet voice)Guten Tag.
```

so the model itself decides which part of the string is an instruction and
which part is what to say. Left empty, nothing is asked and it reads the
delivery off the sentence. Autoregressive: it **can carry on past the sentence
it was handed**, which is why the output config is restricted to
adult/research.

It runs as a worker on port 17805 (`./2_start_voxcpm.sh`), started by the
platform on demand — about 25 seconds to load, against 0.3 seconds to speak,
which is why it stays resident rather than starting per utterance. A caller has
to name it (`system: "voxcpm"`).

It can also clone a voice from a few seconds of recording. **That is not
reachable from this platform** — no parameter in the chunk, the backend or the
worker leads to it.

Origin of the recorded voices: **not disclosed** ("2M+ hours multilingual
speech", no source named), consent unknown.

### Piper — 15 voices across 10 languages, named dataset per voice

```bash
./download_piper.sh        # own venv + 15 voices, ~1.4 GB, idempotent
```

Installed into `<repo>/piper/` (`PIPER_HOME`) — `venv/` for the code, `models/` for the voices —
and called as a subprocess. Its own environment keeps its onnxruntime and
espeak-ng data from colliding with the platform's. Paths are overridable with
`PIPER_BIN` and `PIPER_MODEL_DIR`; both default to exactly the above.

VITS with a duration predictor, ~0.03–0.4 s per sentence on the CPU. Code is
GPL-3.0-or-later (OHF-Voice/piper1-gpl); the voices carry their own licences,
listed below.

Covers 10 of the 11 platform languages (all except `zh-hant`), including the
platform's only neural voices for Hebrew and Ukrainian. Where the catalogue
holds several regional or contrast voices for one language, several are
installed — one per language would make this platform decide, silently and
once, that Spanish is Spain. Where it holds one, that is worth hearing too.

| Voice | Language | Dataset | Licence |
|---|---|---|---|
| `ar_JO-kareem-medium` | Arabic (Jordan) — the only Arabic voice there is | arabicttstrain | see dataset |
| `bg_BG-dimitar-medium` | Bulgarian | OHF-Voice/voice-datasets | CC0 |
| `de_DE-mls-medium` | German — 236 corpus speakers, the only German voice here above 16 kHz | Multilingual LibriSpeech, openslr 94 | CC BY 4.0 |
| `de_DE-pavoque-low` | German — 16 kHz, trained actor/baritone (fine-tuned from US English Ryan) | PAVOQUE (DFKI) | CC BY-NC-SA 4.0 |
| `en_US-lessac-high` | English (US) — a base voice many other Piper voices were retrained from | Blizzard 2013 Lessac | see dataset |
| `en_GB-cori-high` | English (GB) | LibriVox | public domain |
| `es_ES-davefx-medium` | Spanish (Spain) | OHF-Voice/voice-datasets | CC0 |
| `es_MX-claude-high` | Spanish (Mexico) | HirCoir Piper-TTS-Spanish | Apache-2.0 |
| `es_AR-daniela-high` | Spanish (Argentina) | openslr 61 | CC BY-SA 4.0 |
| `fr_FR-siwis-medium` | French | SIWIS, Edinburgh datashare | CC BY 4.0 |
| `he_IL-saspeech-medium` | Hebrew — **the only neural Hebrew voice on this platform** | SASPEECH gold standard, openslr 134 | see dataset |
| `ko_KR-kss-medium` | Korean | KSS | CC BY-NC-SA 4.0 |
| `tr_TR-dfki-medium` | Turkish | DFKI ot-data | CC BY-NC-SA 4.0 |
| `uk_UA-tetiana-high` | Ukrainian | egorsmkv/ukrainian-tts-datasets | Apache-2.0 |
| `uk_UA-mykyta-high` | Ukrainian | the same | Apache-2.0 |

Dataset and licence are quoted from each voice's own `MODEL_CARD`. Three of the
15 voices carry non-commercial licences (`de_DE-pavoque-low`, `ko_KR-kss-medium`,
`tr_TR-dfki-medium`, all CC BY-NC-SA 4.0); that is no obstacle to this
platform's own licence, but it belongs in view before anything built from them
is passed on.

Ukrainian is worth a note of its own: Supertonic 3 has Ukrainian, while VoxCPM2
has none and answers it in English; Russian is never offered in its place. Piper
has three high-quality Ukrainian voices; two are installed.

To add a language or a further voice, extend `VOICES` in `download_piper.sh`
with its path under `rhasspy/piper-voices` and re-run. The platform reports
what it finds on disk — nothing has to be registered anywhere else.

### eSpeak NG — rule-based formant synthesis (system package)

Installed as an Ubuntu system package (`sudo apt install -y espeak-ng`,
[`UBUNTU_SERVER_FRESH_INSTALL.md`](UBUNTU_SERVER_FRESH_INSTALL.md), Phase 1.2;
GPL-3.0). Contains no trained model weights and no recorded human voices —
hand-written pronunciation rules drive formant synthesis directly on the CPU.
Covers 10 of the 11 platform languages (`ar`, `bg`, `de`, `en`, `es`, `fr`,
`he`, `ko`, `tr`, `uk`; no `zh-hant`) across 12 formant variants (`f1`–`f5`,
`m1`–`m7`) plus speed and pitch controls. Paths are configurable via
`ESPEAK_BIN` and `ESPEAK_DATA_DIR` (`devserver/config.py`).

---

## 5. ComfyUI Models

Stored at `<repo>/dlbackend/ComfyUI/models/` inside the AI4ArtsEd
single-directory layout.

Used by ComfyUI for every output configuration that routes through ComfyUI — which
on workshop / school PCs is the **only** generation path (no Diffusers GPU service
there). On the main production server, ComfyUI also serves as the fallback when the
Diffusers GPU service is unavailable.

> Deployment principle: the ComfyUI path MUST work standalone, without the Diffusers
> GPU service and without the HuggingFace cache. All checkpoint, CLIP, VAE, T5 files
> must therefore be present as independent files inside `dlbackend/ComfyUI/models/`,
> not symlinked into the Hugging Face cache (`<repo>/huggingface/`).

### checkpoints/ (~149 GB)

| File | Size |
|------|------|
| `Flux1/flux2-dev.safetensors` | 61 GB |
| `Flux1/flux2_dev_fp8mixed.safetensors` | 34 GB |
| `OfficialStableDiffusion/sd3.5_large.safetensors` | 16 GB |
| `OfficialStableDiffusion/sd3.5_large_turbo.safetensors` | 16 GB |
| `OfficialStableDiffusion/sdxl_base.safetensors` | 6.5 GB |
| `ltxv-13b-0.9.7-distilled-fp8.safetensors` | 15 GB |

### clip/ (~125 GB)

| File | Size |
|------|------|
| `mistral_3_small_flux2_bf16.safetensors` | 34 GB |
| `mistral_3_small_flux2_fp8.safetensors` | 17 GB |
| `qwen_image_official/.../qwen_2.5_vl_7b.safetensors` | 16 GB |
| `qwen_2.5_vl_7b_fp8_scaled.safetensors` | 8.8 GB |
| `qwen_3_4b.safetensors` | 7.5 GB |
| `t5xxl_fp16.safetensors` | 9.8 GB |
| `t5xxl_enconly.safetensors` | 4.6 GB |
| `clip_g.safetensors` | 1.3 GB |
| `clip_l.safetensors` | 235 MB |
| (+ smaller) | |

### diffusion_models/ (~140 GB)

| File | Size |
|------|------|
| `qwen_image_official/.../qwen_image_bf16.safetensors` | 39 GB |
| `qwen_image_fp8_e4m3fn.safetensors` | 20 GB |
| `qwen_image_edit_2511_fp8mixed.safetensors` | 20 GB |
| `wan2.2_i2v_low_noise_14B_fp8_scaled.safetensors` | 14 GB |
| `wan2.2_i2v_high_noise_14B_fp8_scaled.safetensors` | 14 GB |
| `wan2.2_ti2v_5B_fp16.safetensors` | 9.4 GB |
| `flux3-image-klein-bf16.safetensors` | 11.1 GB |
| `flux3-image-klein-base-bf16.safetensors` (optional) | 11.1 GB |

### text_encoders/ (~29 GB)

| File | Size |
|------|------|
| `qwen3.8_27b_nvfp4_mtp.safetensors` (written by `./convert_llm_weights.sh`) | 20.1 GB |
| `qwen3vl_4b_bf16.safetensors` | 8.9 GB |

### vae/ (~5.4 GB)

| File | Size |
|------|------|
| `LTXV/ltxv_vae.safetensors` | 2.4 GB |
| `wan2.2_vae.safetensors` | 1.4 GB |
| `diffusion_pytorch_model.safetensors` (Stable Audio codec) | 596 MB |
| `Flux/flux2-vae.safetensors` | 321 MB |
| `wan_2.1_vae.safetensors` | 243 MB |

### loras/ (~9.8 GB)

| File | Size |
|------|------|
| `wan2.2_*_lightx2v_4steps_lora_*.safetensors` (4 files) | 4.8 GB |
| `Qwen-Image-Edit-Lightning-*.safetensors` (2 files) | 1.6 GB |
| `sd35_solarization*.safetensors` (5 files) | 1.6 GB |
| `sd3.5-large_cooked_negatives*.safetensors` (5 files) | 1.6 GB |
| `flux2_berthe_morisot.safetensors` | 373 MB |

### Flux 2 — canonical sources

The ComfyUI-ready Flux 2 components are repackaged by Comfy-Org at
[`Comfy-Org/flux2-dev`](https://huggingface.co/Comfy-Org/flux2-dev) under
`split_files/`. The four files below can be pulled automatically by
`./download_flux2.sh` from the repo root.

| File | Source | Notes |
|------|--------|-------|
| `clip/mistral_3_small_flux2_fp8.safetensors` | [Comfy-Org/flux2-dev](https://huggingface.co/Comfy-Org/flux2-dev/blob/main/split_files/text_encoders/mistral_3_small_flux2_fp8.safetensors) | The variant for the smaller card (RTX 5090) |
| `clip/mistral_3_small_flux2_bf16.safetensors` | [Comfy-Org/flux2-dev](https://huggingface.co/Comfy-Org/flux2-dev/blob/main/split_files/text_encoders/mistral_3_small_flux2_bf16.safetensors) | Full precision; needs ≥48 GB GPU |
| `checkpoints/Flux1/flux2_dev_fp8mixed.safetensors` | [Comfy-Org/flux2-dev](https://huggingface.co/Comfy-Org/flux2-dev/blob/main/split_files/diffusion_models/flux2_dev_fp8mixed.safetensors) | The ComfyUI workflow default |
| `vae/Flux/flux2-vae.safetensors` | [Comfy-Org/flux2-dev](https://huggingface.co/Comfy-Org/flux2-dev/blob/main/split_files/vae/flux2-vae.safetensors) | Required by all Flux 2 workflows |

The remaining Flux files listed in the tables above are **not** in
`Comfy-Org/flux2-dev` and must be procured separately:

- `checkpoints/Flux1/flux2-dev.safetensors` (61 GB BF16 full checkpoint):
  comes from [`black-forest-labs/FLUX.2-dev`](https://huggingface.co/black-forest-labs/FLUX.2-dev)
  (full Diffusers repo, ~166 GB). Only needed if you intentionally run
  the BF16 path on a Blackwell-class GPU.
- `clip/mistral_3_small_flux2.safetensors` (12 GB, FP16 variant):
  not published in `Comfy-Org/flux2-dev`. FP8 and BF16 above cover all
  production paths; FP16 is a custom convert for niche workflows.
- `loras/flux2_berthe_morisot.safetensors`: workshop-specific LoRA,
  no canonical public source.

### TRELLIS.2 — canonical sources

TRELLIS.2 (Microsoft, December 2025; 4B parameters, MIT licence) makes a textured 3D
object from one picture: the output config `trellis2_image_to_3d`. `./download_trellis2.sh`
fetches what its graph (`devserver/my_app/services/trellis2_graph.py`) loads, repackaged for
ComfyUI by Comfy-Org. None of the repositories is gated. The graph runs on ComfyUI's own
nodes; the platform adds none.

| File | Size | Source and licence |
|------|------|--------------------|
| `diffusion_models/trellis_2_int8_convrot.safetensors` | 5.3 GB | [`Comfy-Org/TRELLIS.2`](https://huggingface.co/Comfy-Org/TRELLIS.2), from [`microsoft/TRELLIS.2-4B`](https://huggingface.co/microsoft/TRELLIS.2-4B), MIT |
| `vae/trellis_2_shape_vae_bf16.safetensors` | 1.1 GB | the same |
| `vae/trellis_2_texture_vae_bf16.safetensors` | 0.9 GB | the same |
| `clip_vision/dino_v3_vit_l.safetensors` | 1.2 GB | the same repository; DINOv3 ViT-L by Meta, [DINOv3 License](https://ai.meta.com/resources/models-and-libraries/dinov3-license/): worldwide, no military or weapons use, the licence text goes with every copy, publications mention DINO materials |
| `background_removal/birefnet.safetensors` | 0.4 GB | [`Comfy-Org/BiRefNet`](https://huggingface.co/Comfy-Org/BiRefNet), MIT |

Measured on an RTX PRO 6000 (2026-12-20, eleven objects): 25 to 77 s per object, 11.6 to
20.8 GB on the card at most.

### FLUX 3 Image Klein — canonical sources

FLUX 3 Image Klein (Black Forest Labs, 15 October 2026; 5.6B image transformer)
comes repackaged for ComfyUI by Black Forest Labs itself at
[`black-forest-labs/flux-3-image-klein-comfy`](https://huggingface.co/black-forest-labs/flux-3-image-klein-comfy).
The repository is gated (FLUX Kommunity License v1.0): the account behind the
Hugging Face token has to accept the licence on that page before
`./download_flux3.sh` can fetch anything. It needs ComfyUI >= 0.41.0.

| File | Size | Notes |
|------|------|-------|
| `diffusion_models/flux3-image-klein-bf16.safetensors` | 11.1 GB | Distilled checkpoint; what the output configs `flux3` and `flux3_multi` load (16 steps, cfg 1) |
| `text_encoders/qwen3vl_4b_bf16.safetensors` | 8.9 GB | Qwen3-VL-4B-Instruct, loaded with `CLIPLoader` type `flux3` |
| `vae/Flux/flux2-vae.safetensors` | 321 MB | FLUX.2's VAE, the same file the Flux 2 workflows load, byte-identical to the VAE in BFL's own `black-forest-labs/flux-3-image-klein`. Where it is missing, `./download_flux3.sh` fetches it from [Comfy-Org/flux2-dev](https://huggingface.co/Comfy-Org/flux2-dev/blob/main/split_files/vae/flux2-vae.safetensors), as `./download_flux2.sh` does |
| `diffusion_models/flux3-image-klein-base-bf16.safetensors` | 11.1 GB | Optional (`--base`): undistilled, 50 steps, cfg 3.5; no output config uses it |

`flux3_multi`, the model the Flow makes pictures from pictures with, also needs
Qwen 3.8 27B: it reads the request and the pictures and writes the prompt (the
Prompt Adaption, `devserver/schemas/chunks/adaption_image_flux3.json`). Its file
`text_encoders/qwen3.8_27b_nvfp4_mtp.safetensors` (20.1 GB) comes from
`./download_llm_models.sh qwen3.8:27b` and `./convert_llm_weights.sh qwen3.8:27b`
(section on the local language models above). Without it the platform reports
`flux3_multi` as not available. `flux3` does not need it.

The repository also holds BFL's prompt upsampler, which the platform does not run,
and smaller variants: int8 for both transformers (`*-int8-convrot`) and the text
encoder (`*_int8_convrot`), and NVFP4 for both transformers (`*-nvfp4`, Blackwell
only). The script fetches none of them.

### Video generation — COMPLETE model set (all three video configs)

The platform ships three ComfyUI video output configs. Each is driven by a
workflow chunk in `devserver/schemas/chunks/`, and every loader filename below
is taken **verbatim** from those chunks — it must match on disk exactly.

> **Strict availability filter.** The frontend shows a video config only when
> `/api/models/availability` reports it as exactly `true`. The backend
> (`model_availability_service.py`) marks a ComfyUI config unavailable if **any**
> loader filename in its workflow chunk is missing from ComfyUI's `/object_info`.
> A single missing auxiliary file silently removes the whole config from the
> media picker. See the Troubleshooting note at the end of this section.

**`ltx_video`** — chunk `output_video_ltx.json`:

| File | Target path (under `dlbackend/ComfyUI/models/`) | Size | Canonical source |
|------|--------------------------------------------------|------|------------------|
| `ltxv-13b-0.9.7-distilled-fp8.safetensors` | `checkpoints/` | 15 GB | `Lightricks/LTX-Video` |
| `t5xxl_enconly.safetensors` | `clip/` | 4.6 GB | bundled with SD3.5 — see `clip/` inventory above |

> **Note.** The LTX chunk (`output_video_ltx.json` → `CLIPLoader`) loads the
> encoder-only `t5xxl_enconly.safetensors`; SD3.5's graphs load
> `t5xxl_fp16.safetensors`. Both files hold the same 220 encoder tensors, in
> F8_E4M3 and in float16, and `download_models.sh` fetches both. SD3.5 reads
> the float16 file because the Diffusers path this platform ran until the move
> to ComfyUI loaded `text_encoder_3` in float16, so every SD3.5 picture made
> before that move was conditioned by those weights.
> The weights match byte for byte; the arithmetic still differs, because ComfyUI
> computes the text encoders in float32.

**`wan22_t2v_video_fast`** — chunk `output_video_wan22_t2v_fast.json`:

| File | Target path (under `dlbackend/ComfyUI/models/`) | Size | Canonical source |
|------|--------------------------------------------------|------|------------------|
| `umt5_xxl_fp8_e4m3fn_scaled.safetensors` | `clip/` | 6.2 GB | `Comfy-Org/Wan_2.2_ComfyUI_Repackaged` → `split_files/text_encoders/` |
| `wan_2.1_vae.safetensors` | `vae/` | 0.25 GB | `Comfy-Org/Wan_2.2_ComfyUI_Repackaged` → `split_files/vae/` |
| `wan2.2_t2v_high_noise_14B_fp8_scaled.safetensors` | `diffusion_models/` | 13.3 GB | `Comfy-Org/Wan_2.2_ComfyUI_Repackaged` → `split_files/diffusion_models/` |
| `wan2.2_t2v_low_noise_14B_fp8_scaled.safetensors` | `diffusion_models/` | 13.3 GB | (same) |
| `wan2.2_t2v_lightx2v_4steps_lora_v1.1_high_noise.safetensors` | `loras/` | 1.1 GB | `Comfy-Org/Wan_2.2_ComfyUI_Repackaged` → `split_files/loras/` |
| `wan2.2_t2v_lightx2v_4steps_lora_v1.1_low_noise.safetensors` | `loras/` | 1.1 GB | (same) |

**`wan22_i2v_video`** — chunk `output_video_wan22_i2v.json`:

| File | Target path (under `dlbackend/ComfyUI/models/`) | Size | Canonical source |
|------|--------------------------------------------------|------|------------------|
| `umt5_xxl_fp8_e4m3fn_scaled.safetensors` | `clip/` | 6.2 GB | (shared with t2v above) |
| `wan_2.1_vae.safetensors` | `vae/` | 0.25 GB | (shared with t2v above) |
| `wan2.2_i2v_high_noise_14B_fp8_scaled.safetensors` | `diffusion_models/` | 13.3 GB | `Comfy-Org/Wan_2.2_ComfyUI_Repackaged` → `split_files/diffusion_models/` |
| `wan2.2_i2v_low_noise_14B_fp8_scaled.safetensors` | `diffusion_models/` | 13.3 GB | (same) |
| `wan2.2_i2v_lightx2v_4steps_lora_v1_high_noise.safetensors` | `loras/` | 1.1 GB | `Comfy-Org/Wan_2.2_ComfyUI_Repackaged` → `split_files/loras/` |
| `wan2.2_i2v_lightx2v_4steps_lora_v1_low_noise.safetensors` | `loras/` | 1.1 GB | (same) |

> **`wan_2.1_vae.safetensors` is NOT `wan2.2_vae.safetensors`.** The Wan 2.2 14B
> t2v/i2v configs use **`wan_2.1_vae.safetensors`** — the Wan 2.1 VAE, reused
> unchanged by the Wan 2.2 14B family. `wan2.2_vae.safetensors` is the VAE for
> the *5B TI2V* model (a different, Diffusers-path model) and is **not** a
> substitute. A box that has only `wan2.2_vae.safetensors` will silently lose
> both Wan 14B video configs.
>
> **`t2v` vs `i2v` LoRA filenames differ.** The text-to-video LoRAs carry
> `v1.1` in the name; the image-to-video LoRAs carry `v1`. They are not
> interchangeable — copy both pairs.

All Comfy-Org Wan files are pulled from a single repo,
[`Comfy-Org/Wan_2.2_ComfyUI_Repackaged`](https://huggingface.co/Comfy-Org/Wan_2.2_ComfyUI_Repackaged),
under `split_files/`. Direct-download URL pattern:
`https://huggingface.co/Comfy-Org/Wan_2.2_ComfyUI_Repackaged/resolve/main/split_files/<subdir>/<file>`.

#### Troubleshooting — "video options missing from the media picker"

If a video option does not appear even though the heavy models are present, a
loader file is missing from ComfyUI:

```bash
# What files does ComfyUI actually see?
curl -s http://127.0.0.1:17804/object_info | python3 -m json.tool | less

# Force the backend to re-scan and report per-config availability
curl -s 'http://127.0.0.1:17801/api/models/availability?force_refresh=true' \
    | python3 -m json.tool
```

Cross-check the missing filename against the chunk's loader names, place the
file in the correct `dlbackend/ComfyUI/models/<subdir>/`, restart ComfyUI, and
re-query availability with `force_refresh=true`.

### Fresh-install: minimum core for ComfyUI

`download_models.sh` (in the repo root) pulls the SD3.5 / SDXL / CLIP / LTX core
(~70 GB) **and the complete Wan 2.2 14B video stack** (~64 GB, **~134 GB total**)
directly into `<repo>/dlbackend/ComfyUI/models/`. After it finishes, all three video
output configs (`ltx_video`, `wan22_t2v_video_fast`, `wan22_i2v_video`) have every
file they need. For Flux 2, run `./download_flux2.sh` (adds ~85 GB); for
FLUX 3 Image Klein, `./download_flux3.sh` (adds ~20 GB, ~31 GB with `--base`); for 3D
objects, `./download_trellis2.sh` (adds ~9 GB). Everything else (Qwen Image, decorative LoRAs, Wan 2.2 TI2V-5B) is downloaded
manually or via its dedicated script based on which output configs you plan to enable.

---

## 6. Python Dependencies

Full pinned lists live in `deployment/requirements-torch.txt` (PyTorch `cu130`
nightly: `torch 2.14.0.dev20260810+cu130`), `requirements.txt` (`diffusers==0.37.1`,
`transformers==4.57.6`, `spacy==3.8.11`), `deployment/requirements-git.txt`,
`deployment/requirements-spacy.txt` (`de_core_news_lg` 3.8.0 and `xx_ent_wiki_sm`
3.8.0 — only these two SpaCy models are installed; adding more causes cross-language
false positives), and `comfyui_nodes/ai4artsed_comfyui/constraints.txt`. See
[`SOFTWARE_VERSIONS.md`](SOFTWARE_VERSIONS.md) for the complete version reference and
[`UBUNTU_SERVER_FRESH_INSTALL.md`](UBUNTU_SERVER_FRESH_INSTALL.md), Phases 3 and 5,
for installation commands.

---

## 7. Cloud API Models (no local storage)

Accessed via API; only API keys are stored locally in `devserver/*.key` (gitignored).
Configured per provider — none is required to run the platform: without cloud keys,
local language and image-reading models run in ComfyUI (`dlbackend/ComfyUI/models/llm/`)
and the safety classifier (`shieldstral:3b`) runs via `llama-server` in the GPU service.

### Providers and their key files

| Provider | Key file / auth | Region |
|----------|-----------------|--------|
| Mistral AI | `devserver/mistral.key` | EU (`api.eu.mistral.ai`) |
| IONOS | `devserver/ionos.key` | EU |
| Mammouth AI | `devserver/mammouth.key` | EU |
| OpenAI | `devserver/openai.key` | US |
| Anthropic | `devserver/anthropic.key` | US |
| OpenRouter | `devserver/openrouter.key` | US (platform calls EU host `eu.openrouter.ai`) |
| AWS Bedrock | AWS SDK credentials (no `.key` file; install optional `boto3` via `./venv/bin/python -m pip install boto3`) | Hardcoded `eu-central-1` in code (GDPR depends on the AWS account's region restrictions) |

The provider table is `devserver/config/llm_providers.json`. Which provider is active,
which model each role uses, and whether the provider counts as GDPR-conformant come from
`devserver/hardware_matrix.defaults.json` (shipped defaults) and
`devserver/hardware_matrix.json` (live UI-editable copy, editable on the Settings page).
`devserver/config.py` holds no provider list and no model per provider.

There is **no hardcoded fallback**. If a request to the configured model fails, it fails
as that request — no substitute model answers in its place. The one fallback the
platform has is the chat chain in `my_app/routes/chat_routes.py`
(`build_model_candidate_chain`): it reads `hardware_matrix.json` (falling back to
`hardware_matrix.defaults.json`), tries the configured provider's own
`chat_fallback_models` first, and only reaches another provider if that provider has a
key present and does not weaken the active provider's GDPR status.

Per project rule: API keys live in `*.key` files only — **never** inside JSON. All
`*.key` filenames are already in `.gitignore`.

### Model families, smallest to strongest

The language-model lists of the platform order a family from its smallest to its
strongest member. The order and its sources stand in `devserver/config/model_register.json`
(`families`); which provider reaches which model stands in
`devserver/config/model_providers.json`.

| Family | Ascending order | Reached through |
|--------|-----------------|-----------------|
| Gemini 4 (Google DeepMind) | Hydrogen, Neon, Argon, Carbon (the register gives Argon and Carbon the same, top place) | Hydrogen, Neon, Carbon: OpenRouter; Argon: Mammouth |
| Claude 5.5 (Anthropic) | Haiku, Sonnet, Opus | OpenRouter; Mammouth |
| Claude 4.5 (Anthropic) | Haiku, Sonnet | OpenRouter; Mammouth |
