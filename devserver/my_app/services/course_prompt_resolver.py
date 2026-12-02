"""
Course-aware resolution of the Stage-2 interception config (P3).

This lives in the DevServer (orchestrator) layer — the PipelineExecutor stays a
"dumb engine" and keeps receiving a ready-made ResolvedConfig via
`config_override`.

A style is addressed by a STYLE KEY string, identical backend<->frontend:

    "preset:<name>"      e.g. "preset:bauhaus"  → an immutable PRESET config
    "custom:<prompt_id>" e.g. "custom:42"       → a kept InterceptionPrompt
    "<name>"             (no prefix)            → treated as "preset:<name>"

PRESET JSON files (schemas/configs/interception/*.json) are the Originals and are
NEVER mutated by any code path. Editing a preset = SAVE AS = FORK into a new
InterceptionPrompt row (forked_from_preset set); the preset stays latent and is
always restorable.

WHO OWNS WHAT: everyone who is logged in keeps their own — a
participant's own perspective belongs to them exactly as an educator's does.
Ownership is `InterceptionPrompt.owner_id` for an account and
`InterceptionPrompt.owner_place_id` for a place (UCD-615 Stage 1: a place has
no account); exactly one of the two is set. The resolver lets an owner resolve
their own prompt anywhere, with or without an active course. What a course SHOWS
to its members stays the leader's decision (the CoursePaletteItem palette).

The resolver reads prompts and palettes from the snapshot of the lab database
(lab/runtime_state.py, UCD-615 Stage 1) and opens no connection. Where no
snapshot could be read, `runtime_state.SnapshotUnavailable` propagates as a
database error did before; the Stage-2 call site falls back to the presets.

Safety is NOT affected: kids/youth prefixes are prepended later in
instruction_selector.get_instruction(), regardless of where `context` came from —
so a kept prompt CANNOT bypass safety. Its own text is the user's material: it
passes the intake where it is written (interception_prompts_routes) and again
where a run uses it (`kept_texts`), at the run's level.
"""
from __future__ import annotations

import copy
import dataclasses
import logging
import os
from typing import Optional

from my_app.lab import runtime_state
from my_app.lab.models import (
    User,
    Role,
    PaletteSourceType,
    # style_key helpers — single source of truth (no duplicate impls):
    parse_style_key,
    make_preset_style_key,
    make_custom_style_key,
)

logger = logging.getLogger(__name__)

# Pipelines a kept prompt / fork is allowed to use (validated in the routes).
ALLOWED_PIPELINES = {"text_transformation", "text_transformation_recursive"}

# Meta tag identifying a PRESET interception style. This is the ONLY correct way
# to enumerate preset styles — there is no list_interception_configs().
INTERCEPTION_STAGE = "interception"

# Perspectives the chooser does not put on the surface. Mirrored in
# InterceptionPresetOverlay.vue (EXCLUDED_IDS); a name may only ever be in both
# or in neither, or a course could offer something no member can see.
NOT_OFFERED = {"tonejs_composer"}


def is_offerable_perspective(name: str, resolved) -> bool:
    """Whether `name` may be offered as a perspective at all.

    Three conditions, and existence is deliberately not one of the three on its
    own: the config_loader resolves EVERY stage in one flat namespace, so a bare
    existence check accepted `sd35_large` or `surrealizer` as the structure of a
    kept perspective — and Stage 2 would then execute an image pipeline with
    caller-written parameters. What may be offered is what the perspective
    chooser can actually show: an interception-stage config running one of the
    two text pipelines, minus the names the chooser hides.

    This is the ONE place that decides it. The base_config gate, the course
    palette and the preset listing all ask here.
    """
    if resolved is None:
        return False
    if (resolved.meta or {}).get("stage") != INTERCEPTION_STAGE:
        return False
    if (resolved.pipeline_name or "") not in ALLOWED_PIPELINES:
        return False
    return name not in NOT_OFFERED


def course_prompts_enabled() -> bool:
    """Whether the call sites resolve through this module.

    Default ON — the whole point of the feature is that keeping a perspective is
    reachable without setting an environment variable. `AI4ARTSED_COURSE_PROMPTS=0`
    restores the pre-P3 path exactly: `config_loader.get_config(schema_name)`.

    Note that even with it ON a preset key takes the identical path and returns
    the identical object (see `get_config`), so the switch is a kill switch for
    the custom branch, not a behavioural fork for presets.
    """
    return os.environ.get("AI4ARTSED_COURSE_PROMPTS", "1") != "0"


def kept_texts(config, *, with_context: bool = True) -> dict:
    """The texts of a saved perspective a run uses, by field, for the intake.

    A saved perspective ("custom:<id>") is the user's material. Its texts
    passed the intake where they were written; a run that uses it puts them
    through the intake again, at the run's own level, with the texts of the
    request. That reaches a text kept before the intake existed, one kept at a
    level that checks nothing, and one that reaches another member's run
    through a course palette. A text the intake has passed at a level costs no
    second call there.

    An i18n context is listed language by language, as `context_text[<lang>]`.
    With `with_context=False` the context is left out: the request replaces it
    with an edited one, which the intake reads under its own name. The task
    instruction is listed either way. Today a run that replaces the context
    drops it too, because `dataclasses.replace` copies only fields and the task
    instruction is an attribute (`_build_from_prompt`); the check does not rely
    on that. A preset is the platform's text and lists nothing.
    """
    if config is None or parse_style_key(getattr(config, "name", "") or "")[0] != "custom":
        return {}
    texts = {}
    context = getattr(config, "context", None) if with_context else None
    if isinstance(context, dict):
        texts.update({f"context_text[{lang}]": text for lang, text in context.items()})
    elif context is not None:
        texts["context_text"] = context
    task_instruction = getattr(config, "task_instruction", None)
    if task_instruction is not None:
        texts["task_instruction"] = task_instruction
    return texts


def owns_prompt(prompt, user) -> bool:
    """Whether `user` owns `prompt` (a record of the snapshot or an
    InterceptionPrompt row). An admin account passes for every prompt.

    A place (auth_service.PlacePrincipal) owns what carries its
    `owner_place_id`, an account what carries its `owner_id` (UCD-615
    Stage 1). A place's `id` is the negative of its place id and matches no
    `owner_id`; an account is never compared with `owner_place_id`. The
    resolver and the authoring routes (interception_prompts_routes) both ask
    here.
    """
    if user is None:
        return False
    from my_app.lab.auth_service import is_place
    if is_place(user):
        return prompt.owner_place_id is not None and prompt.owner_place_id == user.place_id
    role = getattr(getattr(user, "role", None), "value", getattr(user, "role", None))
    if role == Role.admin.value:
        return True
    return prompt.owner_id is not None and prompt.owner_id == user.id


class CoursePromptResolver:
    def __init__(self, config_loader=None):
        # Injected for testability; defaults to the global singleton at runtime.
        self._config_loader = config_loader

    @property
    def config_loader(self):
        if self._config_loader is None:
            from schemas.engine.config_loader import config_loader as _cl
            self._config_loader = _cl
        return self._config_loader

    # -- public API ---------------------------------------------------------
    def get_config(self, style_key: str, course_id: Optional[int] = None,
                   user: Optional[User] = None):
        """Return a ResolvedConfig for `style_key`, honouring the active course.

        - "preset:<name>" / bare → config_loader.get_config(name), unchanged and
          returning the very same object today's call site would have got.
        - "custom:<id>"          → the kept InterceptionPrompt, after authz:
          its owner always; anyone else only while it sits enabled AND published
          in the palette of the course they are in.

        The prompt and the palette are read from the snapshot of the lab
        database (UCD-615 Stage 1); no connection is opened. Raises
        `runtime_state.SnapshotUnavailable` where no snapshot could be read.
        """
        source_type, value = parse_style_key(style_key)

        if source_type == "preset":
            resolved = self.config_loader.get_config(value)
            if resolved is None:
                logger.warning("[COURSE-PROMPT] Unknown preset '%s'", value)
            return resolved

        # source_type == "custom"
        try:
            prompt_id = int(value)
        except (TypeError, ValueError):
            logger.warning("[COURSE-PROMPT] Malformed custom style_key '%s'", style_key)
            return None

        snap = runtime_state.current()
        prompt = snap.prompts.get(prompt_id)
        if prompt is None:
            logger.warning("[COURSE-PROMPT] custom:%s not found", prompt_id)
            return None

        if owns_prompt(prompt, user):
            # Your own perspective is yours to run, published or not, course or
            # no course. This is what "wer angemeldet ist behaelt sein eigenes"
            # means at the resolver.
            return self._build_from_prompt(prompt)

        # Somebody else's prompt is only reachable through a course palette, by
        # a member or a leader of that course, and only while the owner has
        # published it. A session its place no longer admits keeps its course
        # for the safety level alone (auth_service._check_place_session).
        if not course_id:
            logger.warning(
                "[COURSE-PROMPT] custom:%s requested without course context", prompt_id
            )
            return None
        from my_app.lab.auth_service import has_course_access
        if user is None or not has_course_access(user, course_id):
            logger.warning(
                "[COURSE-PROMPT] custom:%s requested outside a session of course %s (denied)",
                prompt_id, course_id,
            )
            return None
        if not self._custom_in_palette(course_id, prompt_id, snap=snap):
            logger.warning(
                "[COURSE-PROMPT] custom:%s not in palette of course %s (denied)",
                prompt_id, course_id,
            )
            return None
        if not prompt.is_published:
            logger.warning("[COURSE-PROMPT] custom:%s not published (denied)", prompt_id)
            return None

        return self._build_from_prompt(prompt)

    def list_preset_styles(self) -> list[dict]:
        """All immutable PRESET interception styles, addressable as preset:<name>."""
        out: list[dict] = []
        for name in self.config_loader.list_configs():
            resolved = self.config_loader.get_config(name)
            if not resolved:
                continue
            if not is_offerable_perspective(name, resolved):
                continue
            out.append({
                "style_key": make_preset_style_key(name),
                "name": name,
                "display_name": resolved.display_name,
                "source_type": "preset",
            })
        return out

    def list_course_palette(self, course_id: Optional[int]) -> list[dict]:
        """The curated palette of a course: its enabled CoursePaletteItem rows,
        by position.

        With no course_id → empty (the caller falls back to list_preset_styles()
        for the presets-only case). Read from the snapshot of the lab database
        (UCD-615 Stage 1); no connection is opened.
        """
        if not course_id:
            return []

        snap = runtime_state.current()
        out: list[dict] = []
        for item in snap.enabled_palette(course_id):
            if _source_is_preset(item):
                name = item.preset_name
                resolved = self.config_loader.get_config(name) if name else None
                out.append({
                    "style_key": make_preset_style_key(name or ""),
                    "label": item.label or name,
                    "source_type": "preset",
                    "display_name": resolved.display_name if resolved else None,
                })
            else:  # custom
                prompt = snap.prompts.get(item.prompt_id) if item.prompt_id else None
                # Skip dangling OR unpublished customs from the members' palette
                # (defence in depth: the palette write already requires published,
                # but a prompt can be unpublished again afterwards).
                if prompt is None or not prompt.is_published:
                    continue
                out.append({
                    "style_key": make_custom_style_key(prompt.id),
                    "label": item.label or prompt.name,
                    "source_type": "custom",
                    "forked_from_preset": prompt.forked_from_preset,
                })
        return out

    # -- internals ----------------------------------------------------------
    def _custom_in_palette(self, course_id: int, prompt_id: int, *, snap=None) -> bool:
        """True if this prompt is included (enabled) in the course palette.
        Read from the snapshot of the lab database (UCD-615 Stage 1)."""
        snap = snap if snap is not None else runtime_state.current()
        return any(item.prompt_id == prompt_id for item in snap.enabled_palette(course_id))

    def _build_from_prompt(self, prompt):
        """Build a ResolvedConfig from a kept prompt (a record of the snapshot
        or an InterceptionPrompt row), inheriting pipeline/chunks from its
        structural base preset and overriding only
        context/parameters/task_instruction.

        `context_text` and `parameters` are copied: a record of the snapshot
        is shared by every request, and the run may change what it is handed
        (UCD-615 Stage 1).
        """
        # The structural base is the preset it forks from, or an explicit
        # base_config (for prompts written from scratch). For a fresh fork
        # base_config == forked_from_preset.
        base_name = prompt.base_config or prompt.forked_from_preset
        base = self.config_loader.get_config(base_name) if base_name else None

        if base is None:
            logger.warning(
                "[COURSE-PROMPT] No base config '%s' for custom:%s; cannot resolve",
                base_name, prompt.id,
            )
            return None

        merged_params = copy.deepcopy({**(base.parameters or {}), **(prompt.parameters or {})})

        # ResolvedConfig is a plain (non-slots) dataclass → replace() is safe and
        # leaves the loader's cached object untouched.
        resolved = dataclasses.replace(
            base,
            name=make_custom_style_key(prompt.id),
            # str OR {de,en,...}; resolve_context_language handles both
            context=copy.deepcopy(prompt.context_text),
            parameters=merged_params,
        )

        # chunk_builder._get_task_instruction() reads this via getattr(...).
        if prompt.task_instruction:
            setattr(resolved, "task_instruction", prompt.task_instruction)

        logger.info(
            "[COURSE-PROMPT] Resolved custom:%s (base preset '%s')",
            prompt.id, base_name,
        )
        return resolved


def _source_is_preset(item) -> bool:
    """The Enum column comes back as PaletteSourceType, in a row and in a
    record of the snapshot, but a row built by hand (tests, raw SQL) can carry
    the plain string. Read both."""
    st = item.source_type
    if isinstance(st, PaletteSourceType):
        return st == PaletteSourceType.preset
    return st == PaletteSourceType.preset.value


# Module-level singleton, mirroring the existing `config_loader` / `pipeline_executor`.
course_prompt_resolver = CoursePromptResolver()
