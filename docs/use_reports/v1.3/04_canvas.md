# 04 Canvas — `/canvas`

Used 2026-11-02, 20:13–20:36 CET, UI language English, not signed in (see v1.0/00_README.md).

Revised 2026-11-21 against the surface of that day (V 1.1) and 2026-11-23 from the verified teacher handbook against `develop` commit `a5deff4f` (V 1.2). Consolidated 2026-11-28 against the approved teacher handbook and `develop` (V 1.3; changes: VERSIONSBERICHT_V1.3.md).

## 1. What I did

1. Opened `/canvas`. [2026-11-23: signing in is required; available at all safety levels with automatic server-side safety checks on Kids and Youth (`board_intake`).] Left: a MODULES palette with 14 draggable/clickable nodes in five groups (`1 · INPUT`: Input Prompt, Image Input, Random Prompt; `2 · INTERCEPTION`: Interception, Evaluation, Image Analysis, Comparison; `3 · ADAPTION`: Translation, Model Adaption; `4 · GENERATION`: Generation; `TOOLS`: Seed, Resolution, Quality, Preview). Top bar: palette toggle, Outputs toggle, validation error count (`N errors`, blocking Execute/Batch when required fields are empty), Execute, Batch, workflow Name field, New Workflow (opens the preset ring), Import (`.atcanvas` / `.json`), Export (`.atcanvas`), Favorite star. Default workspace starts with `Input Prompt` and `Media Output` (collector). Bottom: zoom controls (`−`, reset, `+`, fit) and the collapsible Outputs drawer. The Help panel opens automatically on first visit with the page's text: "This is, first, about handling AI building blocks as freely as possible: not about the software foundations, but about what the blocks carry out and how they connect into architectures of your own. And second, that work here does not run in one direction from prompt to result — queries, branches and loops are possible: a self-critical apparatus by your criteria." "Two things can be learned here: to compose complex generative sequences across different media, and to develop artistic setups for exploring generative AI freely. And that AI can be built otherwise than as a straight line from input to output, and that different models can work not only with and after one another but also against one another."
2. Smallest graph: typed `a small harbor at dusk` into `Input Prompt`, wired it directly to `Media Output`, pressed Execute. The Outputs drawer opened with one text element returning the input text itself (no media without a `Generation` node).
3. Added a `Generation` node. The modal "Select Output Model" currently lists 48 output configurations (image, video, voice, music, sound, 3D, p5.js/Tone.js code and research configurations; the two paid Gemini image models left the platform on 2026-11-04 and no entry carries a `€` mark; searchable via the top search box). Chose `Flux 3 Klein` (input ports `1` Primary/Prompt, `2` Secondary/Tags or Negative, `P` Parameters; one output port).
4. Moved the node clear of the existing direct line, deleted the old line (click + Delete), wired `Input Prompt → Generation (port 1) → Media Output`, and ran Execute → photographic harbour image in the Outputs drawer.
5. Swapped the model on `Generation` to `Stable Diffusion 3.5 Large Turbo` and ran again → painterly harbour from the same prompt.
6. [2026-11-23 code verification (`a5deff4f`): verified preset ring (`CanvasPresetOverlay.vue`, 9 `.atcanvas` presets around `Empty board`), Evaluation 3-way branching (`VERDICT: PASS/FAIL` under `commentary` and `SCORE` `< 5` fail / `>= 5` pass under `score` and `all`, with UI default aligned to `all` in `StageModule.vue:1271` and `_read_evaluation` in `canvas_executor.py`), `MAX_TOTAL_EXECUTIONS = 50` loop cap, fail-closed downstream halt on node errors, 6 Image Analysis options (`READING_FRAMES` + custom), Batch execution (1–100, Base Seed `+1`, Abort), `.atcanvas` export/import, Favorite saving with preset-name collision guard, and `OutputDrawer` back-side actions.]

Runs: 3 in the initial 2026-11-02 test; all advanced nodes, loops, presets and safety paths verified in live code `a5deff4f` on 2026-11-23.

## 2. What the controls did

- Palette (14 nodes in 5 groups) + fixed `Media Output` collector: click inserts at a fixed spot (may overlap existing lines), drag places freely. Click a line + Delete removes it; `×` removes a node.
- Validation badge (`N errors`): blocks Execute and Batch until every `Generation` has an output model, every `Interception` / `Translation` / `Random Prompt` has an LLM, every `Image Analysis` has a vision model, every `Image Input` has an image, and at least one source (`Input Prompt`, `Image Input` or standalone `Random Prompt`) plus `Media Output` exist.
- Preset ring (`New Workflow`): `Empty board` in the centre plus 9 editable `.atcanvas` presets in two kinds: `Basic forms` (4: Text → Image, Text → Video, Text → Sound, Image → Text) and `Explorations` (5: Language Model Comparison and Interception Scope/Wirkungsvergleich — each generating 4 variants plus a 5th unchanged reference image on a shared seed — Image Understanding, Model Comparison SD 1.5/SDXL/SD 3.5 Large, and Telephone with six alternating image/reading links).
- `Interception` and `Translation` (21 preset languages + custom): carry a `Feedback Input` (`FB`) port for feedback loops.
- `Evaluation`: types Fairness, Creativity, Bias, Quality, Custom; editable Evaluation Criteria; Output Type (`Commentary + Binary`, `Commentary + Score + Binary`, `All` — UI default `All` since commit `a5deff4f`); three outputs: `Pass (forward)`, `Feedback (backward)` (drawn as a red line into `FB`), and `Commentary (forward)`. Under `Commentary + Binary`, the node decides directly via `VERDICT: PASS` / `VERDICT: FAIL`; under `Commentary + Score + Binary` and `All`, it decides via the `SCORE:` line (`< 5` fail, `>= 5` pass; parsed line-by-line via `_read_evaluation`). Every workflow run terminates after at most `MAX_TOTAL_EXECUTIONS = 50` node executions; any failed node halts its downstream branch fail-closed.
- `Image Analysis`: Vision Model selector plus 6 Analysis Frameworks (`Bildungstheoretisch`, `Kunsthistorisch`, `Ethische Analyse`, `Kritische Lesart`, `Ausführliche Beschreibung`, plus `Custom` free prompt).
- `Comparison`: up to 3 text inputs, waits until all connected inputs arrive, evaluates by custom criteria.
- `Random Prompt`: 5 presets (Scenic Description, Photo Prompt with optional analogue film type, Artform Transformation, Creative Instruction, Language Suggestion), LLM, length Short (≤ 75 tokens) or Long (≤ 500 tokens); valid as standalone source.
- `Model Adaption`: No Adaption, Stable Diffusion 3.5, Flux, Video Models, Audio Models.
- `Tools`: `Seed` (Fixed, Random, Batch `+1`), `Resolution` (1024×1024, 768×1344, 1344×768, Custom 64–4096 px), `Quality` (Steps 1–150 default 25, CFG 0–30 default 5.5), `Preview` (inline observer, no outgoing port).
- `Outputs` drawer: auto-expands when results arrive; each item uses `FlowCard` + `MediaCardBack` + `MediaFullscreen` (prompt, model, AI marking, timestamp; Favorite, Download, Print, Forward to Flow and Image Analysis for images; drag-out and remove).
- `Batch`: 1–100 runs (default 3), optional `Base Seed` (`seed + index`), live progress bar and `Abort` button.
- Save/share: Export as `.atcanvas` (Import accepts `.atcanvas` and legacy `.json`); Star button saves the workflow to the course Favorites bar (requires a custom name that does not collide with any preset name).
- Safety: available at all safety levels; `board_intake()` checks all node text fields (`BOARD_TEXTS`) and uploaded/generated media automatically on Kids and Youth before running, batching or favoriting. External LLM choices remain under user GDPR responsibility.

## 3. What came out

- Direct `Input Prompt → Media Output` returns the prompt text itself; adding `Generation` yields media directly in the Outputs drawer.
- Swapping only the model on the same prompt yields visibly distinct visual aesthetics (`Flux 3 Klein` vs. `Stable Diffusion 3.5 Large Turbo`).
- On the German UI, all 15 node type labels and several preset labels currently fall back to English (`en.ts`), while toolbar, palette group headers and four exploration titles appear in German.

## 4. How long it took

Not measurable in the original 2026-11-02 run due to a shared ComfyUI replay queue.

## 5. Where a newcomer stumbles

- Wiring `Input Prompt → Media Output` without `Generation` returns text, not media.
- A node added by click can land over an existing line and silently block wiring until dragged clear.
- In an image-evaluation loop (`Generation → Image Analysis → Evaluation`), `Evaluation` passes only the **text description** forward on `Pass`; to collect the generated images in the Outputs drawer, `Generation` must also be wired directly to `Media Output`.
- Missing required selections lock `Execute` and `Batch` behind the red `N errors` badge.
- The Outputs drawer slides up over the lower canvas after each run and can be collapsed via the top-left Outputs toggle; use `Preview` nodes to watch intermediate steps inline.
- Mixed English/German labels on the German surface require a brief orientation to the palette.

## 6. What the help text should tell a user

The Help panel states the two core aims (building custom AI architectures and non-linear queries, branches and self-critical loops). It should add practical handling: start from the preset ring (`New Workflow`, 9 templates around `Empty board`) or wire at least a source, `Generation` and `Media Output`; drag click-added nodes clear of existing lines before wiring and remove lines with click + Delete; for feedback loops wire `Generation` directly to `Media Output` (so images are collected) as well as to `Image Analysis → Evaluation`, and connect red `Feedback (backward)` to the `FB` input of `Interception` or `Translation` (loops cap at 50 node steps); use `Batch` (1–100 runs with optional Base Seed) for serial studies; export as `.atcanvas` or star with a custom name into Favorites; safety checks run automatically on Kids and Youth.

## 7. Use possibilities, action-oriented

- Start from the `Text → Image` basic form or a three-node chain and swap only the generation model or seed.
- Build a self-critical feedback loop: `Input Prompt → Interception → Generation → Image Analysis → Evaluation` (with `Generation → Media Output` so images are collected, `Pass` and `Commentary` to `Media Output`, and red `Feedback` back to `Interception`'s `FB` port, feeding the image reading plus critique into the next iteration).
- Pit two models against each other (or open the `Telephone` preset): Model A generates an image, `Image Analysis` reads it critically, `Interception` sharpens the reading, Model B generates from it, then swap roles.
- Feed two or three `Interception` outputs into `Comparison` with explicit criteria to inspect what the comparing language model favours and why.
- Use `Random Prompt` + `Seed (Batch +1)` + `Batch` (1–100) to produce controlled serial corpora for comparative visual studies.

## 8. Teaching scenarios

**S1 — A picture judged and sent back** (formal, art or ethics, 2 × 90 min). After a short entry via `Text → Image`, small groups build `Input Prompt → Interception → Generation → Image Analysis → Evaluation`, wiring `Generation` directly to `Media Output` so every generated image appears in the Outputs drawer, writing a criterion in their own words for what the image must **not** show (postcard cliché, occupational stereotype, uniform faces), wiring `Pass` and `Commentary` to `Media Output` and red `Feedback (backward)` to `Interception`'s `FB` port. In the Outputs drawer they inspect the image reading, the evaluation judgement and commentary, how the reading plus feedback reshaped the next run, and how the images changed; in a second round they tighten their criterion and compare both runs. Because the group must formulate its exclusion criterion in words and tighten it wherever the loop misjudges an image, aesthetic and ethical judgement stays with the group rather than with the Evaluation module. Sequence: 20 min basic chain entry; 30 min criterion and loop wiring; 40 min first loop and reading; 40 min second criterion; 50 min group presentations (initial prompt, reading, judgement, revised image). Subject link: artistic research, criteria formation, iteration, critique of clichés and machine judgements. Uncertainty: loop execution verified against `canvas_executor.py` (`a5deff4f`, `MAX_TOTAL_EXECUTIONS = 50`, `VERDICT` / `SCORE >= 5`) on 2026-11-23.

**S2 — Models against one another** (formal, art or ethics, 90 min). Pairs build two parallel chains or start from the `Telephone` preset: Model A generates an image from a prompt, `Image Analysis` reads it under the *Critical reading* frame, `Interception` sharpens the reading and Model B generates a new image from it; then pairs reverse both models and compare both visual/textual chains side by side, separating what the reading accurately saw from what it invented. Along the open chain, pairs trace step by step how the model-specific weightings and omissions of two systems compound at every handoff between image and text. Sequence: 15 min build; 30 min both runs; 30 min side-by-side comparison; 15 min plenary on translation shifts and model attributions. Subject link: medium translation, model differences, separating observation and interpretation.

**S3 — A self-critical apparatus** (non-formal, art-research workshop, 2 days). Participants design an apparatus where the whole rule-driven setup — not just one output — is the work: `Random Prompt` as standalone source feeding an `Interception → Generation → Image Analysis → Evaluation` loop (with `Generation → Media Output`), using self-authored aesthetic criteria. After test runs they refine criteria and interception, export the workflow as `.atcanvas`, and exhibit the full trace of selected runs (starting text, readings, judgements and generated images) on Day 2. Sequence: Day 1 design apparatus, test runs, sharpen criteria and export; Day 2 deeper runs, curation of traces and presentation. Subject link: artistic research, apparatus and criteria as artistic decisions, process documentation.

**S4 — Serial image and media inquiry via Batch** (formal, art or media studies, 2 × 90 min). Guided by an explicit research question, groups wire `Random Prompt` or `Input Prompt` + `Seed (Batch +1)` + `Generation` + `Media Output`, run a controlled `Batch` series (e.g. 12–20 runs with reproducible Base Seed), download the corpus and analyse recurring visual patterns, framings, postures and omissions using serial-iconographic image analysis (Pilarczyk & Mietzner 2005) and comparative digital image studies (Manovich 2017). Sequence: 30 min question and setup; 45 min batch generation and export; 65 min serial corpus analysis in groups; 40 min plenary findings. Subject link: inquiry-based learning, serial image analysis, empirical critique of generative patterns and omissions.

## 9. AI-Lit mapping (built from S1–S4)

**(a) Direct correspondence**

- Shape 2 Basic — "Learners define criteria for whether an AI system has accomplished a task." S1 and S3: groups write explicit pass/fail criteria in their own words into the Evaluation node.
- Create 3 Intermediate — "Learners refine their work through iterative exchanges with AI, comparing those outputs to their own ideas to determine what serves their goals." S1 and S3: each round of the loop is read against the group's aim and the criterion or interception is refined accordingly.
- Manage 3 Intermediate — "Learners break a problem into component parts and consider ways AI might help with specific steps." S1–S4: learners assemble a modular architecture step by step, assigning specific roles to distinct models and nodes.
- Engage 6 Intermediate — "Learners explain how biased data or design choices (e.g. stereotyped content, misclassification, unequal recommendations) can lead AI systems to generate unfair or skewed outcomes for certain groups." S1 and S4: stereotypes and visual defaults are tested via explicit criteria (S1) and serial Batch corpora (S4), revealing how models reproduce skewed patterns.
- Engage 2 Intermediate — "Learners accurately describe how a specific AI tool carries out a task in order to address commonly-held misconceptions about how AI works." S1 and S2: unpacking a generative pipeline into explicit nodes (interception, generation, vision reading, evaluation) exposes what each step actually does and where shifts enter.
- Create 2 Intermediate — "Learners experiment with AI tools (e.g., text, image or music generators) to develop diverse ideas and produce varied outputs." S2: two models run against each other on the other's interpreted pictures.
- Manage 4 Intermediate — "Learners compare AI outputs to desired results and know when to redirect AI systems or improve outputs themselves." S1 and S3: learners inspect the apparatus's own redirects and intervene by rewriting criteria or interceptions themselves.
- Engage 3 Advanced — "Learners assess AI-generated outputs and justify decisions to accept, revise or reject them." S1 and S3: learners compare their own aesthetic judgement with the Evaluation node's pass/fail reasoning and justify where they overrule or refine the machine's verdict.
- Manage 4 Basic — "Learners recognise that they should make decisions about AI use that support accountability, learning and fairness." S1 and S4: placing evaluative and critical checks explicitly into the workflow supports accountable and reflective use.

**(b) Correspondence with documented modification**

- Shape 2 Advanced — "Learners design their own evaluation criteria for an AI system, compare performance across different inputs and users and use it to propose improvements." Modification: S3 and S4 design criteria and compare performance across varied inputs (`Random Prompt` / `Batch`) and loop rounds rather than across user demographics, revising the running apparatus directly.

**Beyond the framework**: whereas the framework's Shape 2 classroom examples have learners fill out static model cards, S1 and S3 let learners build a live, self-evaluating apparatus in which one model's reading and judgement re-enter another model's loop — exposing both the possibilities and the inherent limits and biases of model-on-model evaluation (cf. Luccioni et al. 2023; Cho et al. 2023) alongside serial visual analysis (Pilarczyk & Mietzner 2005; Manovich 2017).

**Non-fits**: Engage 1, 4, 5, 7, Manage 1, 2, Shape 1, 3, 4, Create 1, 4. (Engage 4 is not covered by Canvas Workflow or by reports 05–33.)
