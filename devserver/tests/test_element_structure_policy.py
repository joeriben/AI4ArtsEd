#!/usr/bin/env python3
"""
Policy: an element structure exists ONCE. The registry rule, made mechanical.

`docs/ELEMENT_STRUCTURE_REGISTRY.md` has said since 2026-07 that a second
implementation of an existing element structure is a bug.
It is prose, and prose is what was walked past: on 2026-08-21 the
platform held FIVE hand-copies of the band's run button, and the conversion of
Denoising Archaeology to the band had silently deleted its ready-made prompts -- block,
import, list and handler -- in a commit whose message did not mention it.

Prose did not catch either. This does.

The rules below are narrow on purpose. Each one encodes a duplication that actually
happened, in a shape that cannot fire on anything else; a gate that cries wolf is a
gate somebody switches off. What this test cannot check -- whether a NEW structure
belongs in the registry -- stays a reading obligation.

Sibling of `test_no_model_literals.py`, whose shape this follows down to the
--staged entry point. Run: python3 -m pytest devserver/tests/test_element_structure_policy.py -q
"""
import pathlib
import re

REPO = pathlib.Path(__file__).resolve().parents[2]
SRC = REPO / "public/ai4artsed-frontend/src"

# ---------------------------------------------------------------------------
# R1  The run triangle is DRAWN once.
#
# `components/FlowRunButton.vue` is the button. `views/x2x_flow.vue` draws the same
# glyph without being that button, and it is not a copy: there the NODE is the control
# (hold-to-stop, opens into the run panel) and the triangle is one of its phases -- see
# the registry entry. Anywhere else, this path is a sixth copy.
# ---------------------------------------------------------------------------
PLAY_PATH = "M8 5.5 19 12 8 18.5Z"
PLAY_PATH_ALLOWED = {
    "components/FlowRunButton.vue",
    "views/x2x_flow.vue",
}

# ---------------------------------------------------------------------------
# R2  The triangle is STYLED once: `assets/flow-stage.css`, which owns the flow's
# size steps and where `--flow-play` already lived. Until 2026-08-21 the same five
# declarations stood in five files. State modifiers a page gives the glyph
# (`.nd.op.ready:hover .play`, `.play.off`) are the page's business and not matched
# here -- only a bare `.play { ... }` block, which is the definition itself.
# ---------------------------------------------------------------------------
PLAY_RULE = re.compile(r"^\s*\.play\s*\{", re.MULTILINE)
PLAY_RULE_ALLOWED = {"assets/flow-stage.css"}

# ---------------------------------------------------------------------------
# R3  An instrument surface that takes a WRITTEN prompt carries the combination
# Model Bias sets (`views/compare/model_comparison.vue`): the ready-made prompts above
# the field, and the perspective in it. The Model-Bias input combination is a mandatory
# template for such a surface.
#
# "Written" is the whole condition, and it has two halves: the field can be written
# INTO, and what is written is TEXT.
#
# Written into: `v-model:value`, or the same two-way binding spelled out as `:value=`
# WITH `@update:value=`. Until 2026-09-03 only the shorthand counted, and a page that
# wrote the pair out by hand was skipped although the visitor types into it exactly the
# same way -- `views/compare/system_prompt_comparison.vue` had stood outside the rule
# since it was written. A field bound one-way, `:value=` and no writer, holds a case
# drawn from a benchmark rather than a prompt: Bias Archaeology 1 and 2 rightly offer
# neither a prompt list nor a perspective, because a perspective would rewrite the
# wording that IS the measurement. Cover Band takes a recording. None of the three is
# caught, and none of them binds a writer.
#
# Text: `input-type="image"` is a picture being handed over, and a ready list of
# prompts and a perspective ring have nothing to offer it. The upload field of Image
# Understanding is such a field; the written question BESIDE it on the same page binds
# `v-model:value` and is covered as it should be.
#
# The gate read `<FlowHeader` until 2026-08-22, when the last instrument gave up its
# band and the rule quietly covered NOTHING -- the tree went green because there was
# no longer anything to check, which is the failure this file exists to prevent. What
# it was ever a proxy for is "a rebuilt instrument surface", and such a surface is now
# recognised by where its trigger hangs (`.shell-bar-run`) just as it used to be by the
# band. Both markers stand, so a surface that keeps a band stays covered.
#
# Deliberately NOT widened to every file that binds `v-model:value`: one surface
# outside this form does (direct), and whether the combination is mandatory for it
# is an open product decision. This repair does not make it.
# ---------------------------------------------------------------------------
MEDIA_INPUT_TAG = re.compile(r"<MediaInputBox\b(.*?)/>", re.DOTALL)

# The two ways a field is written into, and the one kind of field this rule leaves out.
VALUE_LONGHAND = re.compile(r"(^|\s):value\s*=")
VALUE_WRITER = re.compile(r"@update:value\s*=")
IMAGE_FIELD = re.compile(r'input-type\s*=\s*"image"')

# The perspective stands on an instrument surface in one of THREE shapes, and the rule
# asks the surface for one of them -- never for a particular one.
#
#  1. The RING in the field: `:show-preset-button` opens `InterceptionPresetOverlay`,
#     ONE perspective is chosen there, and it applies to everything the surface runs.
#     This is the shape Model Bias set and the one every instrument had until
#     2026-09-04.
#  2. The surface CHOOSES SEVERAL perspectives, because they are what it varies --
#     Perspectives on a Template, whose rows ARE the perspectives. It opens the same
#     ring, from a strip of discs rather than from the field, and takes several out
#     of it; a second chooser beside that strip would be the parallel structure Rule
#     13 forbids. Until 2026-09-04 it chose from chips of its own, and this clause
#     was written for that surface.
#  3. The surface RUNS perspectives it NAMES -- Aesthetic Poles (2026-09-04), which puts
#     one template through the two poles of one checklist. Which perspectives run is
#     what that instrument IS and not something to be chosen on it; a ring would offer
#     a third one for the same line, and a chooser would make it a different
#     instrument.
#
# The second shape IS the platform's catalogue of perspectives -- since 2026-09-04 one
# module, which the chooser and the instrument both read
# (`composables/usePerspectiveCatalog.ts`). A surface that imports it is reading that
# list, which is the same act the ring performs through the chooser.
#
# The third is the RUN of the group: `composables/useInterceptionSeries.ts` writes every
# row that carries a request through POST /api/schema/pipeline/stage2 with a preset as
# its `schema`, which is the interception itself. A surface built on it therefore puts
# its line through perspectives by construction, and whether they were chosen in a ring,
# ticked in a column or named by the instrument is a question about WHICH perspective,
# not about whether there is one.
#
# Both are recognised by an IMPORT THAT NAMES THE THING, never by a bare token and
# never by any import from the module: until 2026-09-04 the rule matched the pipeline
# name `text_transformation_recursive` anywhere in the file, so a comment mentioning
# that pipeline satisfied the perspective rule for every prompt field of a surface with
# no chooser at all; and until the fix round after it, any named import from the run
# module did -- `import { markTerms }` takes a helper that marks words in a string, and
# a surface running no interception passed on it. So the braces have to name the reader
# of the list (`usePerspectiveCatalog`) or the run itself (`useInterceptionSeries`).
# Naming the consuming FILES instead would be an allowlist by another name, and the set
# below "may shrink, must not grow".
PERSPECTIVE_MODULES = (
    "@/composables/usePerspectiveCatalog",
    "@/composables/useInterceptionSeries",
)


def _imports(text: str, module: str) -> bool:
    """Whether the file really TAKES THE THING these modules are named for.

    The braces have to NAME it: `usePerspectiveCatalog` for the catalogue,
    `useInterceptionSeries` for the run -- the function that reads the list, or the one
    that puts a line through a perspective. Matching any named import from the module
    was not enough: `import { markTerms } from '@/composables/useInterceptionSeries'`
    takes an ordinary helper that marks words in a string, runs no interception, and
    satisfied the rule for a surface that never puts its line through a perspective at
    all.

    In either spelling of the quotes and over as many lines as the braces take. Reading
    only one spelling would have let a surface out of the rule for a reason as small as
    a double quote, and the gate would have gone green over it.

    `import type { ... }` is deliberately not matched: a type is not a chooser and runs
    nothing, and a file that takes only a type from these modules neither reads the list
    nor puts a line through a perspective. What stands inside the braces may not contain
    a closing brace, so the match cannot run from an EARLIER import statement down to
    this one.

    And the braces are READ, specifier by specifier, rather than searched for the name:
    a search saw the name wherever it stood, so `{ markTerms as useInterceptionSeries }`
    (which takes the helper and merely calls it the run) and `{ type
    useInterceptionSeries }` (which takes a type by that name) both satisfied the gate.
    What counts is the IMPORTED name -- the one on the module's side of an `as`. What a
    file calls it locally is its own business, so `{ useInterceptionSeries as series }`
    does take the run.
    """
    wanted = module.rsplit("/", 1)[-1]
    statement = r"""^import\s+\{([^}]*)\}\s*from\s+['"]%s['"]""" % re.escape(module)
    for braces in re.findall(statement, text, re.MULTILINE | re.DOTALL):
        for specifier in braces.split(","):
            tokens = specifier.split()
            # `{ type X }`: a type runs nothing, exactly as `import type` does not.
            if not tokens or tokens[0] == "type":
                continue
            if tokens[0] == wanted:
                return True
    return False


def _takes_a_written_prompt(attrs: str) -> bool:
    """Whether this field is one a visitor types a prompt into."""
    if IMAGE_FIELD.search(attrs):
        return False
    if "v-model:value" in attrs:
        return True
    return bool(VALUE_LONGHAND.search(attrs) and VALUE_WRITER.search(attrs))

# What marks a rebuilt instrument surface. Named once: the rule and the staleness
# check below both read it, and two copies of the list would drift apart.
# The three surfaces of the Crossmodal Lab (views/latent_lab/audio_synth.vue,
# imagebind_guidance.vue, mmaudio.vue) carry none of the three markers above and
# were not seen until 2026-10-10 (finding S-041 of the code review of 2026-10-10): the synth's script had carried a
# perspective since 2026-09-05 that its template never offered. Their root
# class names them.
SURFACE_MARKERS = ("<FlowHeader", "shell-bar-run", "<ShellRun", 'class="xm-lab"')


def _is_instrument_surface(text: str) -> bool:
    return any(marker in text for marker in SURFACE_MARKERS)

# Documented exceptions. May shrink, must not grow: a new entry is a recorded product
# decision, never a way past a red test. Empty on 2026-08-21 -- the tree satisfies all
# three rules.
#
# THREE entries since 2026-09-03, and every one of them is a FINDING AWAITING A
# DECISION rather than a settled case; the list may shrink, never grow. A FOURTH
# came on 2026-10-27 and is the same finding a second time: Model Comparison
# (Transformers Lab) was ordered as a copy of System Prompts and inherits its missing ready
# list. It is not a decision either; it is decided together with the System
# Prompts entry and goes with it. The first came
# with the widening of the trigger to `<ShellRun` (above), which brought five surfaces
# inside the gate that had stood outside it; four satisfy the rule already, and the
# Tokenizer
# carries the ready-made sentences but no perspective ring. Whether it SHOULD carry one
# is an open product decision: the sentence there is what gets taken apart into
# tokens, so a perspective would hand the visitor a different sentence to measure,
# and that is a question about the instrument, not about this file. Until it is
# decided, the gap stands NAMED here instead of hidden behind a narrower trigger.
# Delete this entry once it is decided either way.
ALLOWED: set = {
    ("views/latent_lab/tokenization_comparison.vue", "perspective"),
    # The same, from the second widening on 2026-09-03 (a two-way binding spelled out
    # by hand now counts as written). System Prompts has the perspective and no ready
    # list; Representation Engineering has the ready list and no perspective. Both gaps
    # predate this file's ability to see them, both are open product decisions, and
    # both entries go the moment they are decided.
    ("views/latent_lab/representation_engineering.vue", "perspective"),
    # The played text (views/live_text.vue, 2026-11-21) is a DECIDED case, not a
    # finding: the project lead decided on 2026-11-21 that it stands without a
    # perspective, as Representation Engineering does. Its ready-made sentences
    # are decided together with the instrument's preset axes and its test
    # prompt, which are not decided yet; the "examples" entry goes then.
    ("views/live_text.vue", "perspective"),
    ("views/live_text.vue", "examples"),
}

# ---------------------------------------------------------------------------
# R4  A preparing column takes its height from its work area, never from a number
# of its own.
#
# `.cmp-column` in `.lab-work` / `.cmp-work` runs to the foot of the work area, and
# its note (`.lab-note`, assets/flow-stage.css) closes on the column's lower edge.
# Bias Archaeology and Coreference Test each bound `:style="{ marginBottom: ... }"`
# on that section, the distance of their chart's x axis from the foot of the
# drawing surface, so that the column would end on the axis. It ended 62 px and more
# above the foot of the work area instead, and its note with it, while the preparing
# column of every other instrument runs down to that foot. Removed on 2026-12-02; the
# browser test `test_browser_ui_layout_invariants.py` measures the result, this rule
# keeps the margin from coming back in the template.
#
# The start tag is read whole, attributes over as many lines as they take, and a `>`
# inside a quoted attribute value does not end it.
# ---------------------------------------------------------------------------
COLUMN_CLASS = re.compile(r"(?<![\w-])cmp-column(?![\w-])")
COLUMN_MARGIN = re.compile(r"marginBottom|margin-bottom")


def _start_tags(text: str, name: str):
    """Every start tag `<name ...>` in `text`, attributes included."""
    for match in re.finditer(r"<%s(?![\w-])" % re.escape(name), text):
        quote = None
        for i in range(match.end(), len(text)):
            c = text[i]
            if quote:
                if c == quote:
                    quote = None
            elif c in "\"'":
                quote = c
            elif c == ">":
                yield text[match.start():i + 1]
                break


# ---------------------------------------------------------------------------
# R5  The policy panel's columns are as wide as their labels.
#
# `components/PolicyChips.vue` stands at the end of the header row and keeps its
# width (`flex: 0 0 auto`). Until 2026-12-02 its columns were `minmax(0, 1fr)`:
# equal, each as wide as the widest label of the panel, and with a minimum
# contribution of zero to the row around it. The header's track did not grow to
# hold the panel, the panel kept its width anyway, and with the longer filter labels
# of several languages the panel stood past the right edge of the window. Every
# `grid-template-columns` of `.policy-panel` names `max-content` and no `fr`; a
# file in which the rule finds no such declaration at all is reported as well, so
# that a rename does not turn it into a rule that checks nothing.
# ---------------------------------------------------------------------------
POLICY_PANEL_FILE = "components/PolicyChips.vue"
POLICY_PANEL_SELECTOR = re.compile(r"\.policy-panel(?:\.[\w-]+)*")
CSS_COMMENT = re.compile(r"/\*.*?\*/", re.DOTALL)
CSS_RULE = re.compile(r"([^{}]+)\{([^{}]*)\}")
GRID_COLUMNS = re.compile(r"(?<![\w-])grid-template-columns\s*:\s*([^;}]+)")
FLEX_FRACTION = re.compile(r"(?<![\w.-])\d*\.?\d+fr\b")


def _policy_panel_columns(text: str):
    """The `grid-template-columns` values of the panel itself, in every state."""
    css = CSS_COMMENT.sub("", "".join(re.findall(r"<style[^>]*>(.*?)</style>", text, re.DOTALL)))
    for selectors, body in CSS_RULE.findall(css):
        if any(POLICY_PANEL_SELECTOR.fullmatch(s.strip()) for s in selectors.split(",")):
            yield from (value.strip() for value in GRID_COLUMNS.findall(body))


# ---------------------------------------------------------------------------
# R6  The filter cell of the policy panel names the level that is set, and in
# every language the same way.
#
# `components/PolicyChips.vue` labels the four levels of
# `services/safety_level_resolver.py` KIDS, YOUTH, ADULTS and RESEARCH,
# untranslated and without a repeated `SAFETY=` prefix (the hover tooltip
# `policyChips.filter` explains what the cell stands for), like DS-GVO above
# it, and colours them green, green, amber and red. Until 2026-12-03 research
# carried `SAFETY=OFF` and the other three were looked up under
# `policyChips.levels` in the locale files, where adult read "legal check only"
# / "nur Rechtsprüfung"; until 2026-12-09 adult read ADULT in red, and research
# OFF (for one day SAFETY struck through). The rule holds the four bare level
# labels and their colours on their levels in the component, and keeps both
# `SAFETY=` and the locale lookup out of it. In `i18n/en.ts` and `i18n/de.ts` it keeps out a
# `levels` object inside `policyChips`, the dotted key, and the two retired
# wordings. A locale file in which the rule finds no `policyChips` object is
# reported as well, so that a rename does not turn it into a rule that checks
# nothing.
# ---------------------------------------------------------------------------
POLICY_FILTER_LABELS = {
    "kids": "KIDS",
    "youth": "YOUTH",
    "adult": "ADULTS",
    "research": "RESEARCH",
}
POLICY_FILTER_TONES = {
    "kids": "available",
    "youth": "available",
    "adult": "caution",
    "research": "unavailable",
}
RETIRED_SAFETY_PREFIX = "SAFETY="
RETIRED_LEVEL_KEY = "policyChips.levels"
RETIRED_LEVEL_WORDING = ("legal check only", "Rechtsprüfung")
POLICY_LOCALE_FILES = ("i18n/en.ts", "i18n/de.ts")
POLICY_CHIPS_OPEN = re.compile(r"^([ \t]*)policyChips\s*:\s*\{[ \t]*$", re.MULTILINE)
LEVELS_KEY = re.compile(r"^\s*['\"]?levels['\"]?\s*:", re.MULTILINE)


def _filter_label_defined(text: str, level: str, label: str) -> bool:
    """Whether `level: 'label'` stands in the file, in either spelling of the quotes."""
    pair = r"""(?<![\w$])%s\s*:\s*(['"])%s\1""" % (re.escape(level), re.escape(label))
    return re.search(pair, text) is not None


def _policy_chips_objects(text: str):
    """The `policyChips` objects of a locale file, from the opening line to the line
    that closes it at the same indentation."""
    for opening in POLICY_CHIPS_OPEN.finditer(text):
        closing = re.compile(r"^%s\}" % re.escape(opening.group(1)), re.MULTILINE)
        end = closing.search(text, opening.end())
        if end:
            yield text[opening.end():end.start()]


# ---------------------------------------------------------------------------
# R7  Waiting is the canonical turning ring; pulsing as a wait indicator is
# deprecated platform-wide (2026-12-04; extending 2026-11-22).
#
# Attention invitations (`.preset-suggesting`, `.ip-pulse`, `.persp`/`.addg`/`.lorag`,
# `.pulse-required`), active recording/looper beats, and idle figure drift keep
# their breath. No component may pulse to indicate waiting for model inference,
# synthesis, or apparatus progress, and every chat/voice/comparison wait surface
# must carry the canonical `.wait-ring` or `wait-spin` from `assets/flow-stage.css`.
# The unrouted frozen `views/compare/llm_model_comparison.vue` and its
# `assets/generation-button.css` stay excluded per UCD-503 (2026-11-24).
# ---------------------------------------------------------------------------
RETIRED_WAIT_PULSE_KEYFRAMES = re.compile(
    r"@keyframes\s+(?:resona-listen|speak-waiting|figure-waiting|resona-breathe|regen-pulse|flowcaretpulse)\b"
)
RETIRED_TYPING_DOTS_KEYFRAME = re.compile(r"@keyframes\s+typing\b")
FROZEN_UNROUTED_TYPING_FILES = {"views/compare/llm_model_comparison.vue"}

CANONICAL_WAIT_RING_REQUIRED = {
    "components/ResonaVoice.vue": "wait-ring",
    "components/ChatOverlay.vue": "wait-ring",
    "components/PlatformVoice.vue": "wait-ring",
    "components/ResonaGraphCard.vue": "wait-ring",
    "components/ChatColumn.vue": "wait-ring",
    "components/LlmConnectionStatus.vue": "wait-ring",
    "components/TurnStepList.vue": "wait-ring",
    "views/compare/vlm_analysis_comparison.vue": "wait-ring",
    "views/latent_lab/audio_synth.vue": "wait-ring",
    "components/SpeakButton.vue": "wait-spin",
    "components/FigureMask.vue": "wait-spin",
}


def _files(*suffixes):
    for path in sorted(SRC.rglob("*")):
        if path.suffix in suffixes and path.is_file():
            yield path.relative_to(SRC).as_posix(), path.read_text(encoding="utf-8")


def _offenders_in(rel, text):
    found = []

    if PLAY_PATH in text and rel not in PLAY_PATH_ALLOWED and (rel, "play-path") not in ALLOWED:
        found.append(
            f"{rel}: draws the run triangle by hand -- use <FlowRunButton> "
            f"(components/FlowRunButton.vue)"
        )

    if PLAY_RULE.search(text) and rel not in PLAY_RULE_ALLOWED and (rel, "play-rule") not in ALLOWED:
        found.append(
            f"{rel}: defines `.play` a second time -- it is drawn in assets/flow-stage.css"
        )

    if _is_instrument_surface(text):
        for attrs in MEDIA_INPUT_TAG.findall(text):
            if not _takes_a_written_prompt(attrs):
                continue                      # a case, a recording, a picture
            if "<PromptExamples" not in text and (rel, "examples") not in ALLOWED:
                found.append(
                    f"{rel}: prompt field on an instrument surface without "
                    f"<PromptExamples> above it "
                    f"-- the combination Model Bias sets is mandatory"
                )
            has_perspective = "show-preset-button" in attrs or any(
                _imports(text, module) for module in PERSPECTIVE_MODULES
            )
            if not has_perspective and (rel, "perspective") not in ALLOWED:
                found.append(
                    f"{rel}: prompt field on an instrument surface without a perspective "
                    f"-- one of the three shapes: the ring (:show-preset-button + "
                    f"components/InterceptionPresetOverlay.vue), the surface's own "
                    f"perspective list (composables/usePerspectiveCatalog.ts), or the "
                    f"group's run (composables/useInterceptionSeries.ts)"
                )

    if rel.startswith("views/") and rel.endswith(".vue"):
        for tag in _start_tags(text, "section"):
            if COLUMN_CLASS.search(tag) and COLUMN_MARGIN.search(tag):
                found.append(
                    f"{rel}: a `.cmp-column` section sets its own bottom margin "
                    f"({' '.join(tag.split())[:120]}) -- the column runs to the foot of "
                    f"its work area, see `.lab-note` in assets/flow-stage.css"
                )

    if rel == POLICY_PANEL_FILE:
        columns = list(_policy_panel_columns(text))
        if not columns:
            found.append(
                f"{rel}: no `grid-template-columns` of `.policy-panel` found -- R5 "
                f"checks nothing; update the rule, do not delete it"
            )
        for value in columns:
            if "max-content" not in value or FLEX_FRACTION.search(value):
                found.append(
                    f"{rel}: `.policy-panel` columns `{value}` -- every column is "
                    f"max-content, never fr (the panel keeps its width, and the header "
                    f"only makes room for what its content asks)"
                )
        for level, label in POLICY_FILTER_LABELS.items():
            if not _filter_label_defined(text, level, label):
                found.append(
                    f"{rel}: no `{level}: '{label}'` -- R6: the filter cell names each "
                    f"of the four levels with its fixed label, untranslated"
                )
        for level, tone in POLICY_FILTER_TONES.items():
            if not _filter_label_defined(text, level, tone):
                found.append(
                    f"{rel}: no `{level}: '{tone}'` -- R6: kids and youth green, adult "
                    f"amber, research red"
                )
        if RETIRED_SAFETY_PREFIX in text:
            found.append(
                f"{rel}: contains `{RETIRED_SAFETY_PREFIX}` -- R6: the chip names the "
                f"level alone (KIDS, YOUTH, ADULTS, RESEARCH); hover states the category"
            )
        if RETIRED_LEVEL_KEY in text:
            found.append(
                f"{rel}: reads `{RETIRED_LEVEL_KEY}` -- R6: the filter label is not "
                f"looked up in the locale files"
            )

    if rel in POLICY_LOCALE_FILES:
        objects = list(_policy_chips_objects(text))
        if not objects:
            found.append(
                f"{rel}: no `policyChips` object found -- R6 checks nothing; update "
                f"the rule, do not delete it"
            )
        if any(LEVELS_KEY.search(body) for body in objects):
            found.append(
                f"{rel}: `policyChips` holds a `levels` object -- R6: the filter "
                f"labels stand in {POLICY_PANEL_FILE}, untranslated"
            )
        if RETIRED_LEVEL_KEY in text:
            found.append(f"{rel}: names `{RETIRED_LEVEL_KEY}` -- R6: that key is retired")
        for wording in RETIRED_LEVEL_WORDING:
            if wording in text:
                found.append(
                    f"{rel}: contains \"{wording}\" -- R6: the retired wording of the "
                    f"adult filter level"
                )
    m_pulse = RETIRED_WAIT_PULSE_KEYFRAMES.search(text)
    if m_pulse:
        found.append(
            f"{rel}: defines retired wait-pulse `{m_pulse.group(0)}` -- R7: pulsing as a "
            f"wait indicator is deprecated platform-wide; use `.wait-ring` / `wait-spin` "
            f"(assets/flow-stage.css)"
        )

    if RETIRED_TYPING_DOTS_KEYFRAME.search(text) and rel not in FROZEN_UNROUTED_TYPING_FILES:
        found.append(
            f"{rel}: defines retired `@keyframes typing` wait dots -- R7: use `.wait-ring` "
            f"(assets/flow-stage.css)"
        )

    required_token = CANONICAL_WAIT_RING_REQUIRED.get(rel)
    if required_token and required_token not in text:
        found.append(
            f"{rel}: missing canonical `{required_token}` -- R7: every waiting surface "
            f"carries the platform's turning ring (assets/flow-stage.css)"
        )

    return found


def _offenders():
    found = []
    for rel, text in _files(".vue", ".css"):
        found.extend(_offenders_in(rel, text))
    for rel in POLICY_LOCALE_FILES:
        path = SRC / rel
        if path.is_file():                    # a missing file is the canonical-parts test's finding
            found.extend(_offenders_in(rel, path.read_text(encoding="utf-8")))
    return found


def _staged_offenders():
    """What THIS commit touches -- the staged content of staged frontend files.

    Whole files, not added lines: these rules are properties of a file (a field either
    has its list above it or it has not), and half a rule read from a diff hunk is
    worse than none. Still narrow, because only files the commit actually touches are
    judged -- several sessions share this checkout, and another session's unfinished
    edit is not grounds to refuse a commit that has nothing to do with it.
    """
    import subprocess

    def git(*args):
        return subprocess.run(("git",) + args, cwd=str(REPO),
                              capture_output=True, text=True, check=True).stdout

    prefix = "public/ai4artsed-frontend/src/"
    found = []
    for name in git("diff", "--cached", "--name-only", "--diff-filter=ACM").splitlines():
        if not name.startswith(prefix):
            continue
        rel = name[len(prefix):]
        if not rel.endswith((".vue", ".css")) and rel not in POLICY_LOCALE_FILES:
            continue
        found.extend(_offenders_in(rel, git("show", f":{name}")))
    return found


def test_element_structures_are_not_reimplemented_by_hand():
    offenders = _offenders()
    assert not offenders, (
        "An element structure exists once "
        "(docs/ELEMENT_STRUCTURE_REGISTRY.md):\n  " + "\n  ".join(offenders)
    )


def test_the_allowlist_does_not_cover_what_is_already_gone():
    """A stale exemption is an open door nobody remembers opening."""
    live = set()
    for rel, text in _files(".vue", ".css"):
        if PLAY_PATH in text:
            live.add((rel, "play-path"))
        if PLAY_RULE.search(text):
            live.add((rel, "play-rule"))
        if _is_instrument_surface(text):
            live.add((rel, "examples"))
            live.add((rel, "perspective"))
    stale = sorted(ALLOWED - live)
    assert not stale, (
        "allowlist entries that no longer match anything -- delete them:\n  "
        + "\n  ".join(f"{rel}: {what}" for rel, what in stale)
    )


def test_an_import_is_recognised_in_every_spelling_and_a_mention_is_not():
    """What R3 turns on: whether the surface really READS one of these modules.

    The rule matched a bare token until 2026-09-04, so a comment naming a pipeline
    satisfied it; then one spelling of one import, so a double quote or a brace over
    several lines would have let a surface out of the rule again. Both failures are
    invisible from outside -- the gate simply goes green.
    """
    module = "@/composables/usePerspectiveCatalog"
    reads = (
        "import { usePerspectiveCatalog } from '@/composables/usePerspectiveCatalog'\n",
        'import { usePerspectiveCatalog } from "@/composables/usePerspectiveCatalog"\n',
        "import {\n  usePerspectiveCatalog,\n} from '@/composables/usePerspectiveCatalog'\n",
        'import {\n  usePerspectiveCatalog,\n} from "@/composables/usePerspectiveCatalog"\n',
        # After another import: the braces may not swallow the earlier statement.
        "import { ref } from 'vue'\nimport { usePerspectiveCatalog } from "
        "'@/composables/usePerspectiveCatalog'\n",
    )
    for text in reads:
        assert _imports(text, module), f"an import went unrecognised:\n{text}"

    does_not_read = (
        # A mention is not a reading -- the failure this check exists for.
        "// see composables/usePerspectiveCatalog for what a perspective is\n",
        "const where = '@/composables/usePerspectiveCatalog'\n",
        # A type is not a chooser.
        "import type { PaletteItem } from '@/composables/usePerspectiveCatalog'\n",
        # Another module, whose name this one is a prefix of.
        "import { usePerspectiveCatalogue } from '@/composables/usePerspectiveCatalogue'\n",
        # An import from the module that takes something else out of it: the reader of
        # the list is what makes a surface a chooser, not any export it happens to use.
        "import { paletteColour } from '@/composables/usePerspectiveCatalog'\n",
    )
    for text in does_not_read:
        assert not _imports(text, module), f"this is no import of the module:\n{text}"


def test_the_run_counts_where_the_run_ITSELF_is_taken():
    """The third shape is the RUN, and only the run.

    `composables/useInterceptionSeries.ts` also exports `markTerms`, an ordinary helper
    that marks words in a string. A surface taking that alone runs no interception, and
    until 2026-09-04 it satisfied the perspective rule with it -- the gate green over a
    prompt field that never went through a perspective at all.
    """
    module = "@/composables/useInterceptionSeries"
    reads = (
        "import { useInterceptionSeries } from '@/composables/useInterceptionSeries'\n",
        'import { useInterceptionSeries } from "@/composables/useInterceptionSeries"\n',
        # The spelling the three instruments of the group actually carry.
        "import {\n  markTerms,\n  useInterceptionSeries,\n  type SeriesRow,\n} from "
        "'@/composables/useInterceptionSeries'\n",
        'import {\n  useInterceptionSeries,\n} from "@/composables/useInterceptionSeries"\n',
        # The run under a local name: what a file calls it is its own business.
        "import { useInterceptionSeries as series } from "
        "'@/composables/useInterceptionSeries'\n",
    )
    for text in reads:
        assert _imports(text, module), f"an import of the run went unrecognised:\n{text}"

    does_not_read = (
        # The helper alone -- the shape this check exists for.
        "import { markTerms } from '@/composables/useInterceptionSeries'\n",
        "import {\n  markTerms,\n  perspectiveTerms,\n} from "
        "'@/composables/useInterceptionSeries'\n",
        # A type is not a run.
        "import type { SeriesRow } from '@/composables/useInterceptionSeries'\n",
        # The helper wearing the run's name. An alias renames what a file takes; it
        # does not change what it took, and a search for the bare name saw the run.
        "import { markTerms as useInterceptionSeries } from "
        "'@/composables/useInterceptionSeries'\n",
        # A type by that name, spelled inside the braces rather than before them.
        "import { type useInterceptionSeries } from "
        "'@/composables/useInterceptionSeries'\n",
    )
    for text in does_not_read:
        assert not _imports(text, module), f"this is not the run:\n{text}"


def test_a_preparing_column_with_a_bottom_margin_of_its_own_is_caught():
    """R4, on the two shapes that were in the tree and on the ones next to them."""
    view = "views/latent_lab/some_instrument.vue"
    caught = (
        # The binding as Bias Archaeology and Coreference Test carried it.
        '<section class="cmp-column ba-text lab-col col-fold-host" :class="{ folded }" '
        ":style=\"{ marginBottom: axisFromBottom + 'px' }\">\n",
        # Over several lines, after an attribute that holds a `>` of its own.
        '<section\n  v-if="series.length > 0"\n  class="lab-col cmp-column"\n'
        "  :style=\"{ marginBottom: '40px' }\"\n>\n",
        # Written as CSS in a static style attribute.
        '<section class="cmp-column" style="margin-bottom: 62px">\n',
    )
    for text in caught:
        assert _offenders_in(view, text), f"R4 let this column through:\n{text}"

    passed = (
        # The column as it stands now.
        '<section class="cmp-column ba-text lab-col col-fold-host" :class="{ folded }">\n'
        '  <p style="margin-bottom: 4px">inside the column, not on it</p>\n</section>\n',
        # Another class whose name begins with the column's.
        '<section class="cmp-column-head" style="margin-bottom: 4px">\n',
        # Not a section.
        '<div class="cmp-column" style="margin-bottom: 4px">\n',
    )
    for text in passed:
        assert not _offenders_in(view, text), f"R4 fired on this:\n{text}"
    # Outside views/ the rule does not read.
    assert not _offenders_in("components/SomePart.vue", caught[0])


def test_policy_panel_columns_that_are_not_max_content_are_caught():
    """R5: the panel's columns, in each of its states, and a file the rule cannot read."""
    def panel(one, two, three):
        return (
            "<template><span class=\"policy-panel\"></span></template>\n"
            # The labels R6 asks for, so that whatever this panel is caught for is R5.
            "<script setup lang=\"ts\">\nconst FILTER_LABELS = { kids: 'KIDS', "
            "youth: 'YOUTH', adult: 'ADULTS', research: 'RESEARCH' }\n"
            "const LEVEL_TONES = { kids: 'available', youth: 'available', "
            "adult: 'caution', research: 'unavailable' }\n"
            "</script>\n<style scoped>\n"
            f".policy-panel {{\n  display: inline-grid;\n  grid-template-columns: {one};\n}}\n"
            "/* grid-template-columns: 1fr; in a comment is no declaration */\n"
            f".policy-panel.has-energy,\n.policy-panel.has-queue {{\n"
            f"  grid-template-columns: {two};\n}}\n"
            f".policy-panel.has-energy.has-queue {{\n  grid-template-columns: {three};\n}}\n"
            "@media (max-width: 1439px) {\n  .policy-panel { display: none; }\n}\n"
            ".policy-panel :deep(.status-badge) { grid-template-columns: 1fr; }\n"
            "</style>\n"
        )

    good = panel("max-content", "repeat(2, max-content)", "repeat(3, max-content)")
    assert not _offenders_in(POLICY_PANEL_FILE, good), _offenders_in(POLICY_PANEL_FILE, good)
    assert len(list(_policy_panel_columns(good))) == 3

    for bad in (
        # The columns as they stood until 2026-12-02.
        panel("minmax(0, 1fr)", "repeat(2, minmax(0, 1fr))", "repeat(3, minmax(0, 1fr))"),
        panel("max-content", "repeat(2, max-content)", "repeat(3, minmax(0, 1fr))"),
        panel("1fr", "repeat(2, max-content)", "repeat(3, max-content)"),
        panel("max-content", "repeat(2, minmax(max-content, 1fr))", "repeat(3, max-content)"),
        panel("max-content", "repeat(2, auto)", "repeat(3, max-content)"),
    ):
        assert _offenders_in(POLICY_PANEL_FILE, bad), f"R5 let these columns through:\n{bad}"

    # A panel whose columns the rule cannot find is reported, not passed.
    renamed = good.replace("policy-panel", "status-panel")
    assert _offenders_in(POLICY_PANEL_FILE, renamed)
    # The rule reads this one file only.
    assert not _offenders_in("components/OtherPanel.vue", panel("1fr", "1fr", "1fr"))


def test_policy_filter_labels_are_fixed_and_the_lookup_stays_retired():
    """R6: the four labels on their levels in the component; no `levels` object in
    `policyChips`, no dotted key and no retired wording in the two locale files; and a
    locale file whose `policyChips` object the rule cannot find."""
    style = "<style scoped>\n.policy-panel { grid-template-columns: max-content; }\n</style>\n"

    def component(script):
        return f"<script setup lang=\"ts\">\n{script}</script>\n{style}"

    labels = (
        "const LEVEL_TONES: Record<string, 'available' | 'caution' | 'unavailable'> = {\n"
        "  kids: 'available',\n  youth: 'available',\n"
        "  adult: 'caution',\n  research: 'unavailable'\n}\n"
        "const FILTER_LABELS: Record<string, string> = {\n"
        "  kids: 'KIDS',\n  youth: 'YOUTH',\n"
        "  adult: 'ADULTS',\n  research: 'RESEARCH'\n}\n"
    )
    for good in (labels, labels.replace("'", '"')):
        assert not _offenders_in(POLICY_PANEL_FILE, component(good)), (
            _offenders_in(POLICY_PANEL_FILE, component(good))
        )

    for bad in (
        # The label as it stood until 2026-12-03: research fixed, the others looked up.
        "const RESEARCH_LABEL = 'SAFETY=OFF'\n"
        "const filterLabel = computed(() => safety.level === 'research' ? RESEARCH_LABEL\n"
        "  : t(`policyChips.levels.${safety.level}`))\n",
        # Repeating a SAFETY= category prefix on the chips.
        "const FILTER_LABELS = { kids: 'SAFETY=KIDS', youth: 'SAFETY=YOUTH', "
        "adult: 'SAFETY=ADULT', research: 'SAFETY=OFF' }\n",
        # Two labels on each other's level.
        labels.replace("kids: 'KIDS'", "kids: 'ADULTS'")
              .replace("adult: 'ADULTS'", "adult: 'KIDS'"),
        # One level without its label.
        labels.replace("  youth: 'YOUTH',\n", ""),
        # The fixed labels, and the lookup kept as a fallback.
        labels + "const fallback = (level: string) => t('policyChips.levels.' + level)\n",
    ):
        assert _offenders_in(POLICY_PANEL_FILE, component(bad)), f"R6 let this through:\n{bad}"
    for old, retired in (
        # The labels and the colour as they stood until 2026-12-09.
        ("research: 'RESEARCH'", "research: 'OFF'"),
        ("research: 'RESEARCH'", "research: 'SAFETY'"),
        ("adult: 'ADULTS'", "adult: 'ADULT'"),
        ("adult: 'caution'", "adult: 'unavailable'"),
    ):
        bad = labels.replace(old, retired)
        assert bad != labels
        assert _offenders_in(POLICY_PANEL_FILE, component(bad)), f"R6 let {retired} through"

    def locale(inside, after=""):
        return (
            "export default {\n"
            "  policyChips: {\n"
            "    filter: 'Age and content filter in force: {level}.',\n"
            f"{inside}"
            "  },\n"
            f"{after}"
            "}\n"
        )

    # A `levels` object elsewhere in the file is not the panel's.
    elsewhere = locale("", "  otherSurface: {\n    levels: {\n      low: 'low',\n    },\n  },\n")
    retired = (
        # The objects as they stood until 2026-12-03, in en.ts and in de.ts.
        locale("    levels: {\n      kids: 'Kids',\n      youth: 'Youth',\n"
               "      adult: 'legal check only'\n    }\n"),
        locale("    levels: {\n      adult: 'nur Rechtsprüfung',\n      kids: 'Kinder',\n"
               "      youth: 'Jugendliche',\n    },\n"),
        # A `levels` object without either wording.
        locale("    levels: {\n      adult: 'adult',\n    },\n"),
        # The wording, or the key, anywhere in the file.
        locale("", "  otherSurface: {\n    note: 'nur Rechtsprüfung',\n  },\n"),
        locale("", "  otherSurface: {\n    note: 'legal check only',\n  },\n"),
        locale("", "  // policyChips.levels moved into the component\n"),
    )
    for rel in POLICY_LOCALE_FILES:
        for good in (locale(""), elsewhere):
            assert not _offenders_in(rel, good), _offenders_in(rel, good)
        for bad in retired:
            assert _offenders_in(rel, bad), f"R6 let this through in {rel}:\n{bad}"
        # A file whose `policyChips` object the rule cannot find is reported, not passed.
        assert _offenders_in(rel, locale("").replace("policyChips", "statusPanel"))
    # The locale branch reads these two files only.
    assert not _offenders_in("i18n/fr.ts", retired[0])


def test_the_canonical_parts_are_where_the_rules_say():
    """The rules point at files. If one is renamed, the gate must fail loudly here
    rather than quietly stop catching anything."""
    missing = [p for p in (
        "components/FlowRunButton.vue",
        "components/PromptExamples.vue",
        "components/MediaInputBox.vue",
        "components/InterceptionPresetOverlay.vue",
        "composables/usePerspectiveCatalog.ts",
        "assets/flow-stage.css",
        "assets/instrument-surface.css",
        "views/compare/model_comparison.vue",
        POLICY_PANEL_FILE,
        *POLICY_LOCALE_FILES,
        *CANONICAL_WAIT_RING_REQUIRED.keys(),
    ) if not (SRC / p).exists()]
    assert not missing, (
        "this policy names parts that are no longer there -- update the rules, "
        "do not delete them:\n  " + "\n  ".join(missing)
    )


def test_retired_wait_pulses_are_caught_and_canonical_wait_ring_is_kept():
    """R7: no retired wait-pulse keyframes on live surfaces, and required wait surfaces
    keep their canonical turning ring."""
    for bad_kf in ("resona-listen", "speak-waiting", "figure-waiting", "resona-breathe", "regen-pulse", "flowcaretpulse"):
        sample = f"<template><span class='wait-ring'></span></template><style>@keyframes {bad_kf} {{ to {{ opacity: 0.5; }} }}</style>"
        assert _offenders_in("components/ResonaVoice.vue", sample), f"R7 missed {bad_kf}"

    typing_sample = "<template><span class='wait-ring'></span></template><style>@keyframes typing { to { opacity: 1; } }</style>"
    assert _offenders_in("components/ChatColumn.vue", typing_sample)
    assert not _offenders_in("views/compare/llm_model_comparison.vue", "<style>@keyframes typing { to { opacity: 1; } }</style>")

    assert _offenders_in("components/ResonaVoice.vue", "<template><div>no ring</div></template>")
    assert not _offenders_in("components/ResonaVoice.vue", "<template><span class='wait-ring'></span></template>")
    assert _offenders_in("components/SpeakButton.vue", "<template><svg></svg></template>")
    assert not _offenders_in("components/SpeakButton.vue", "<template><svg></svg></template><style>.a { animation: wait-spin 1s linear infinite; }</style>")


if __name__ == "__main__":
    # The pre-commit hook's entry point. It asks only about the commit in front of it;
    # the whole-tree question is the test above, which runs when someone runs the tests.
    import sys

    if "--staged" not in sys.argv:
        raise SystemExit("usage: test_element_structure_policy.py --staged  (or run pytest)")
    try:
        bad = _staged_offenders()
    except Exception as e:                                   # noqa: BLE001
        # A gate that cannot read the commit says so and steps aside.
        print(f"element-structure gate could not read the staged commit ({e}); "
              f"letting it through", file=sys.stderr)
        raise SystemExit(0)
    if bad:
        print("\nCOMMIT BLOCKED -- an element structure exists once:\n  "
              + "\n  ".join(bad)
              + "\n\nRead docs/ELEMENT_STRUCTURE_REGISTRY.md and use what is there.\n"
                "If a second implementation genuinely has to exist, that is a\n"
                "decision recorded in the commit message, not a --no-verify.\n",
                file=sys.stderr)
        raise SystemExit(1)
    raise SystemExit(0)
