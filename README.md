# ATELIER · UCDCAE AI Lab

**AI Toolkit for Experiential Learning and Inquiry-based Educational Research**

<!-- ssot:begin:overview -->
ATELIER (*AI Toolkit for Experiential Learning and Inquiry-based Educational Research*) is the pedagogical-artistic experimentation platform of the [UNESCO Chair in Digital Culture and Arts in Education](https://www.ucdcae.fau.de/) (UCDCAE) at Friedrich-Alexander-Universität Erlangen-Nürnberg (FAU) for cultural and aesthetic media education across schools, higher education, teacher education and non-formal cultural education.

Across ATELIER, participants and educators approach generative models neither as neutral production tools nor as conversational counterparts with human understanding: in studio practice and controlled inquiry, they examine them as culturally shaped media apparatuses whose presets, statistical averages, translation losses and creative leeway become observable and open to critique on concrete material.

Developed within the research project **[AI4ArtsEd](https://kubi-meta.de/ai4artsed)** (Artificial Intelligence for Arts Education, grant `01JKT2408A`), funded by the German Federal Ministry for Education, Family Affairs, Senior Citizens, Women and Youth ([BMBFSFJ](https://www.bmfsfj.de/), originally BMBF) within the funding priority "Kulturelle Bildung in gesellschaftlichen Transformationen" ([kubi-meta](https://kubi-meta.de)). **ComeArts Across**, a subproject of [ComeArts](https://comearts.uni-due.de) in the competence network [lernen:digital](https://lernen.digital/), is responsible solely for some multimodal instruments: the cross-aesthetic audio instruments in the Crossmodal Lab of the Latent Lab. Repository paths and service units carry the technical identifier `ai4artsed`.

---

## Pedagogical Architecture and Core Principles

Two principles apply across every area of the platform:

- **Human judgement and openness of inquiry:** Participants and educators retain aim-setting, selection, interpretation and aesthetic judgement throughout, including the deliberate decision against using AI; pedagogical responsibility stays with the educators. Every generated output forms provisional working, discussion or inquiry material that can be examined, rejected, cross-read or reworked by hand.
- **Traceable procedures and transparent provenance:** Model names, queue load, measured GPU power draw on local models with estimated CO₂ figures and machine-readable AI-origin markings under Article 50 of Regulation (EU) 2024/1689 (with `_ai_generated` filename fallback where format metadata is unavailable) are transparently accessible across the platform. Depending on the work area, users trace how an output came about through visible text and computation steps, provenance records on each result, side-by-side comparison grids or logged evaluation runs.

### Five Work Areas

After sign-in, users reach the five work areas via five icons in the header. `devserver/scripts/build_from_ssot.py` generates all platform descriptions, the German teachers' handbook ([`docs/handbuch_lehrkraefte/`](docs/handbuch_lehrkraefte/)), the in-app documentation tabs, the runtime agent knowledge, the website export and the structured English use reports deterministically from the machine-readable Single Source of Truth in [`docs/ssot/`](docs/ssot/) (33 places, 28 Latent Lab instruments and 44 handbook teaching examples):

- **Together** (`/together`): A shared zoomable workspace on which educators or groups plan, accompany and review artistic-pedagogical projects across dialogue (one paragraph at a time with `‹ 1 / N ›` stepping and `Reply → Note`), structured plan cards (`Copy plan`, `Plan → Note`), world-coordinate memo cards, library evidence cards, media compositions and a pausable workshop journal.
- **Contesting / Testing ideas** (`/contesting`): A minimal dialogue workspace in which the language model, under a non-compliant system prompt, refuses bare generation commands and counters claims with questions, the platform leaves only the final paragraph of each reply on screen, and the server runs media generation only when the language model outputs an explicit generation marker.
- **Flow** (`/x2x-flow`): An open studio workspace on which only elements inside the movable active circle enter the next run (while the circle is empty, Start stays disabled and everything outside remains untouched) across six media: image, video, sound, 3D, executable code (`p5.js`, `Tone.js`) and text (media reading and comparison). When round *Interception* elements lie in the circle, a language model rewrites the prompt through artistic, critical or self-authored stances (*Your Call!*), and the platform places editable intermediate prompt elements onto the workspace and records all four prompt stages on each result element's back.
- **Latent Lab** (`/latent-lab`): An interactive architectural **Overview** map plus **28 comparative and mechanistic instruments** in six groups (*Cultural Knowledge & Stereotypes*, *Diffusion Lab*, *Transformers Lab*, *Crossmodal Lab*, *Prompt Interception Lab*, *LoRA Training*) for examining statistical defaults, tokenizers, attention maps, embedding algebra, steering vectors, cross-modal guidance and self-trained `.safetensors` LoRA adapters.
- **Canvas Workflow** (`/canvas`): A node-graph editor with 14 building blocks in five groups, nine editable workflow presets, batch series (1–100 runs) and closed feedback loops in which a selected language model in the *Evaluation* block assesses outputs against group-written criteria and the server routes rejected results back into *Interception* or *Translation* (capped at 50 block steps).

---

## Classroom Operation, Safety Gates and Languages

- **Anonymous seat codes and scheduled windows:** Course leaders create courses (`/educator`), select a safety level and generate up to 100 anonymous five-character seat codes without student accounts or personal names. The server admits seat-code sign-ins only during administrator-approved schedule windows (via *Autostart* or manual *Open access*).
- **Four server-enforced safety levels:** Administrators set each installation to *Kids*, *Youth*, *Adults* or *Research* ([LICENSE.md](LICENSE.md) § 3(e)); course leaders can only set a stricter level for a course, never a looser one. The server runs input checks for prohibited symbols (§ 86a StGB) and personal names (GDPR) locally before any external API call; on *Kids* and *Youth*, the server additionally checks prompts and generated media before display. On *Research*, the server disables all safety filters exclusively for authorised research institutions with a documented research purpose; operators must never present unfiltered outputs to minors or course participants, and any use outside research breaches the license and forfeits royalty-free use.
- **Self-contained LAN/WLAN operation:** Educational institutions can operate ATELIER entirely on an on-premise Linux GPU server (port `17801`) without external tunnel accounts; local HTTPS termination via Caddy supports microphone and clipboard APIs in the local network.
- **Eleven interface languages (including RTL):** Arabic, Bulgarian, English, French, German, Hebrew, Korean, Spanish, Traditional Chinese, Turkish and Ukrainian.

---

## Structured Use Reports and OECD / EU AI Literacy Mapping (Version 1.3)

[`docs/use_reports/v1.3/`](docs/use_reports/v1.3/) holds 33 structured English use reports generated by `devserver/scripts/build_from_ssot.py` from [`docs/ssot/`](docs/ssot/), containing 134 age-prescription-free teaching scenarios (incorporating all 44 handbook examples) and mapping ATELIER activities strictly in the direction **ATELIER → AI Literacy Framework** (OECD & European Union, 2026, https://doi.org/10.1787/65cd27d4-en, CC BY 4.0): **166 direct `(a)`** correspondences, **22 adapted `(b)`** correspondences, and **29 of 33** reports documenting artistic-pedagogical contributions *Beyond the framework* ([`ailit_matrix.html`](docs/use_reports/v1.3/ailit_matrix.html)).
<!-- ssot:end:overview -->

---

## Four-Stage Pipeline Orchestration

The DevServer processes prompts through up to four orchestrated stages under `devserver/schemas/` (chunks, pipelines, configs):

1. **Input gate** (in the input language): local § 86a StGB symbol check and local GDPR personal-name detection.
2. **Prompt Interception**: optional stance-driven rewriting via the chosen or self-authored perspective.
3. **Pre-generation gate and adaptation**: model-specific prompt adaptation, youth-safety evaluation below *Adults*, and English translation where required by the target generator.
4. **Generation and provenance recording**: execution on ComfyUI, local GPU workers or configured APIs, writing Article 50 metadata into output files (`docs/ARCHITECTURE PART 36 - Watermarking & Provenance.md`).

---

## Architecture

```
Browser: Vue 3 frontend (TypeScript, Vite, Pinia, vue-i18n)
    │ HTTP, SSE
DevServer: Flask on Waitress (devserver/), port 17801 in production, 17802 in development
    │ orchestrates the four stages, holds the GPU admission gate
    ├── ComfyUI (port 17804): the generation workflows, and the platform's own nodes
    │   (comfyui_nodes/), among them those for the local language and vision models
    ├── GPU service (port 17803, gpu_service/): Diffusers pipelines and further models
    │   outside ComfyUI, among them the safety classifier
    ├── VoxCPM worker (port 17805, voxcpm_service/): the speech model VoxCPM2
    └── external providers: OpenRouter, Anthropic, OpenAI, Mistral AI, IONOS,
        Mammouth AI, AWS Bedrock
```

The GPU admission gate in the DevServer admits the heavy operations of the processes that share the graphics card one at a time. [ARCHITECTURE PART 40](docs/ARCHITECTURE%20PART%2040%20-%20GPU-Admission-Gate.md) describes the rule and its exceptions.

---

## Installation

The platform runs on NVIDIA Blackwell GPUs (compute capability 12.0, `sm_120`): RTX 5090 or RTX PRO 6000 Blackwell. The canonical installation is a headless Ubuntu 26.04 LTS Server (Ubuntu 26.10 is covered with its variants in the same guide).

An installation is a clone of this repository, in the folder the guide uses throughout (Phase 2 of the guide, after the base system of Phase 1):

```bash
git clone https://github.com/joeriben/AI4ArtsEd.git ~/ai/atelier
```

| Document | Content |
|---|---|
| [UBUNTU_SERVER_FRESH_INSTALL.md](docs/installation/UBUNTU_SERVER_FRESH_INSTALL.md) | Installation phase by phase, as a fresh install or as a migration from an existing server |
| [SYSTEM_REQUIREMENTS.md](docs/installation/SYSTEM_REQUIREMENTS.md) | Hardware, OS, network, and storage requirements |
| [SOFTWARE_VERSIONS.md](docs/installation/SOFTWARE_VERSIONS.md) | Pinned software versions and upstream commits |
| [MODELS_REQUIRED.md](docs/installation/MODELS_REQUIRED.md) | Model files, sizes and sources |
| [COMFYUI_NODES_HELPER.md](docs/installation/COMFYUI_NODES_HELPER.md) | ComfyUI custom-node and media-library installer reference |

Helper scripts in the repository root:

| Script | Purpose |
|---|---|
| `check_prerequisites.sh` | Checks the system requirements, including the compute capability |
| `setup.sh` | Creates the venv, installs the Python dependencies, creates the exports directory, builds the frontend |
| `download_*.sh` | Download model weights, hybrid-search embeddings (`download_knowledge_embeddings.sh`), benchmark datasets and source documents, one script per group |
| `install_comfyui_nodes.sh` | Installs the ComfyUI custom nodes, the platform's own among them |
| `install_systemd_services.sh` | Installs the systemd units for the GPU service, the DevServer and cloudflared |
| `update.sh` | Pulls the latest code (fast-forward only), updates the DevServer's and ComfyUI's dependencies, rebuilds the frontend, restarts the systemd units and checks the services |

---

## Operation

In operation, the GPU service, ComfyUI and the DevServer run as systemd units (`ai4artsed-gpu`, `ai4artsed-comfyui`, `ai4artsed-backend`), written by `install_systemd_services.sh`; the backend unit switches the DevServer's own start of ComfyUI off (`COMFYUI_AUTO_START=false`). Without the units, the DevServer starts ComfyUI when a call that needs it finds it unreachable (`COMFYUI_AUTO_START` in `devserver/config.py`, `true` by default). `0_start_all.sh` starts the three units through `systemctl`; `1_stop_all.sh` stops them, together with the frontend dev server.

Starting single services by hand:

| Script | Port | Service |
|---|---|---|
| `2_start_gpu_service.sh` | 17803 | GPU service |
| `2_start_comfyui.sh` | 17804 | ComfyUI |
| `2_start_voxcpm.sh` | 17805 | VoxCPM worker |
| `3_start_backend_dev.sh` | 17802 | DevServer, development |
| `4_start_frontend_dev.sh` | 5173 | Builds the frontend, then starts the Vite dev server |
| `5_start_backend_prod.sh` | 17801 | DevServer, production; serves the built frontend |

Development: `http://localhost:5173`. Production: `http://localhost:17801`.

**Local operation.** On a single machine, once the installation is complete (the frontend is built; the models, `devserver/user_settings.json` and the safety classifier are in place: Phases 4 to 7 of the [installation guide](docs/installation/UBUNTU_SERVER_FRESH_INSTALL.md)), `5_start_backend_prod.sh` serves the platform at `http://localhost:17801`, together with the GPU service and ComfyUI (`0_start_all.sh` or the scripts above).

`update.sh` brings an installation to the latest code (section "Updating an installation" of the [installation guide](docs/installation/UBUNTU_SERVER_FRESH_INSTALL.md)).

---

## Project Structure

```
devserver/                  Flask backend (DevServer)
├── config.py               central configuration
├── config/                 tables: external providers, local model weights, backends, model register and others
├── my_app/
│   ├── routes/             API endpoints
│   ├── services/           business logic
│   └── knowledge/          platform descriptions and the reference library
├── schemas/
│   ├── chunks/             single operations
│   ├── pipelines/          sequences of chunks
│   ├── configs/            interception, pre-interception, pre-output, output and user configs
│   └── engine/             pipeline executor and stage orchestration
└── tests/                  test suite
gpu_service/                GPU service (port 17803)
comfyui_nodes/              the platform's own ComfyUI nodes
voxcpm_service/             VoxCPM worker (port 17805)
public/ai4artsed-frontend/  Vue 3 frontend
└── src/
    ├── views/              page components
    ├── components/         reusable components
    ├── stores/             Pinia state
    └── i18n/               interface languages
deployment/                 pinned requirements (PyTorch cu130, Git packages, spaCy models)
scripts/                    repository tools and git hooks
docs/                       architecture, decisions, installation
exports/                    runs and generated media (not in git)
```

---

## Development

### Documentation

- **Architecture**: `docs/ARCHITECTURE PART NN - <subject>.md`, among them [PART 01](docs/ARCHITECTURE%20PART%2001%20-%204-Stage%20Orchestration%20Flow.md) (four-stage orchestration), [PART 03](docs/ARCHITECTURE%20PART%2003%20-%20ThreeLayer-System.md) (three-layer system), [PART 24](docs/ARCHITECTURE%20PART%2024%20-%20ComfyUI-Integration.md) (ComfyUI), [PART 26](docs/ARCHITECTURE%20PART%2026%20-%20Canvas-Workflow-System.md) (Canvas), [PART 28](docs/ARCHITECTURE%20PART%2028%20-%20Latent-Lab.md) (Latent Lab), [PART 31](docs/ARCHITECTURE%20PART%2031%20-%20GPU-Service.md) (GPU service), [PART 37](docs/ARCHITECTURE%20PART%2037%20-%20t2x-Flow-Assemblage.md) (Flow), [PART 40](docs/ARCHITECTURE%20PART%2040%20-%20GPU-Admission-Gate.md) (GPU admission gate)
- **Teachers' handbook** (German, the source of what the agents Help and Together know about the platform): [docs/handbuch_lehrkraefte/](docs/handbuch_lehrkraefte/); `devserver/scripts/build_agent_reference.py` builds `devserver/my_app/knowledge/agent_reference.md` and `place_descriptions.json` from it
- **Use reports**: [docs/use_reports/v1.3/](docs/use_reports/v1.3/), 33 reports with teaching scenarios and the mapping to the AI literacy framework
- **Decisions**: [docs/DEVELOPMENT_DECISIONS.md](docs/DEVELOPMENT_DECISIONS.md)
- **Interface elements**: [docs/ELEMENT_STRUCTURE_REGISTRY.md](docs/ELEMENT_STRUCTURE_REGISTRY.md)
- **Interface copy**: [docs/COPY_RULES.md](docs/COPY_RULES.md)

### Key Principles

- **NO WORKAROUNDS**: Fix root problems, not symptoms
- **Consistency is crucial**: Follow existing patterns
- **Clean, maintainable code**: Top priority

### Running Tests

From the repository root:

```bash
# DevServer tests (devserver/pytest.ini keeps testfiles/ out of the collection)
(cd devserver && pytest)

# GPU service tests
(cd gpu_service && pytest tests)

# Frontend unit tests and type checking
(cd public/ai4artsed-frontend && npm run test:unit && npm run type-check)
```

See `docs/ARCHITECTURE PART 14 - Testing.md` for the four suites and the pre-commit gates.

---

## License

The software is source-available under the license in [LICENSE.md](LICENSE.md) (version 1.1, October 2026). The German version is legally binding.

**Permitted:**
- Downloading the software and studying the source code
- Installation and use by non-commercial educational institutions in their educational offerings
- Referencing and citing the software in academic publications, and installing and using it for non-commercial scientific purposes

**Not permitted without written permission of the author:**
- Modifying, adapting or extending the software, or creating derivative works (§3(a); permission or a Contributor License Agreement, §5)
- Redistributing, publishing or mirroring it (§3(b)); internal provision within one non-commercial educational institution is excepted

**Commercial use** requires a separate written agreement with the author (§3(c)). Every use credits the author and carries the designation "AI Lab of the UNESCO Chair in Digital Culture and Arts in Education" (§3(d)).

Requests for permissions and commercial use (LICENSE.md, §10):

Prof. Dr. Benjamin Jörissen  
UNESCO Chair in Digital Culture and Arts in Education  
Friedrich-Alexander-Universität Erlangen-Nürnberg  
Bismarckstr. 1, 91054 Erlangen  
**benjamin.joerissen@fau.de**

Third-party assets: [THIRD_PARTY_LICENSES.md](THIRD_PARTY_LICENSES.md)

---

## Research & Development

**Institution**: Friedrich-Alexander-Universität Erlangen-Nürnberg (FAU)
**Chair**: UNESCO Chair in Digital Culture and Arts in Education (UCDCAE)
**Project Lead**: Prof. Dr. Benjamin Jörissen
**Research Associate**: Vanessa Baumann

### Projects

- **[AI4ArtsEd](https://kubi-meta.de/ai4artsed)** — Artificial Intelligence for Arts Education. Explores opportunities, conditions, and limits of pedagogical use of AI in culturally diversity-sensitive settings of Culture and Arts Education.
- **ComeArts Across**, a subproject of [ComeArts](https://comearts.uni-due.de) — responsible only for the cross-aesthetic modules in the Crossmodal Lab of the Latent Lab.

### Publications

The publications that document the educational-theoretical foundations of the software are listed in the preamble of [LICENSE.md](LICENSE.md).

---

## Contributing

This is a research project with a restrictive license. Contributions are currently limited to authorized collaborators.

For questions or collaboration inquiries, please contact:
**benjamin.joerissen@fau.de**

We are glad to demonstrate ATELIER in 15 minutes, on site or online.

---

## Acknowledgments

The platform builds upon:
- [ComfyUI](https://github.com/comfyanonymous/ComfyUI): node-based workflow system
- [Diffusers](https://github.com/huggingface/diffusers): diffusion pipelines
- [Transformers](https://github.com/huggingface/transformers): the local language and vision models
- [llama.cpp](https://github.com/ggml-org/llama.cpp): the safety classifier
- Generative models for images, video, sound, music, speech and 3D, among them Stable Diffusion 3.5, Flux 2, Qwen Image Edit, Wan 2.2, LTX Video, Stable Audio 3, [HeartMuLa](https://github.com/HeartMuLa/heartlib), VoxCPM2, Supertonic 3 and Hunyuan3D-2, and in the Crossmodal Lab [MMAudio](https://github.com/hkchengrex/MMAudio) and [ImageBind](https://github.com/facebookresearch/ImageBind)
- [Vue 3](https://vuejs.org/): progressive JavaScript framework

The models the platform uses are listed with their sources in [MODELS_REQUIRED.md](docs/installation/MODELS_REQUIRED.md).

## Funding

AI4ArtsEd (grant reference 01JKT2408A, 01/2024–12/2026) is funded by the **German Federal Ministry for Education, Family Affairs, Senior Citizens, Women and Youth (BMBFSFJ)**, originally by the Federal Ministry of Education and Research (BMBF), within the funding priority "Kulturelle Bildung in gesellschaftlichen Transformationen" ([kubi-meta](https://kubi-meta.de)).

ComeArts is part of the competence network [lernen:digital](https://lernen.digital/). It is financed by the European Union (NextGenerationEU) and funded by the BMBFSFJ.

---

**Last Updated**: December 2026
**Status**: Active Development
