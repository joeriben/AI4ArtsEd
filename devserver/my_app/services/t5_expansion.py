"""T5 prompt expansion — shared helper (Surrealizer / Fusion Workbench).

CLIP receives the short literal prompt; T5 receives a richer, longer text whose
512-token tail carries content CLIP cannot. This runs the Stage-2 interception
model with a fixed instruction to produce that enrichment.

Returns the expansion text only (the ~200 added words). Callers build the T5
prompt as ``prompt + " " + expansion``. Fail-open: returns None on any failure,
so callers fall back to the plain prompt.
"""

import asyncio
import logging
from typing import Optional

logger = logging.getLogger(__name__)

# UI languages whose scripts or Turkish diacritics cause heavy <unk> loss in
# ComfyUI's T5-v1.1-XXL SentencePiece vocabulary (which covers en/de/fr/ro).
T5_ENGLISH_FALLBACK_LANGUAGES = frozenset({
    "ar", "he", "ko", "zh-hant", "zhHant", "uk", "bg", "tr",
})
_T5_UNK_TURKISH_CHARS = frozenset("ğĞŞıİ")

T5_EXPANSION_INSTRUCTION = (
    "Expand this prompt into a rich narrative paragraph (~200 words). "
    "Add: mood, atmosphere, sensory details, emotional depth, spatial context, associations. "
    "Do NOT repeat the original prompt — only add new content that enriches and deepens it. "
    "Write in the same language as the input. Output ONLY the expansion text, nothing else."
)

T5_EXPANSION_INSTRUCTION_EN = (
    "First faithfully translate the input prompt into clear English, then expand it into "
    "a rich narrative paragraph (~200 words) in English. "
    "Add: mood, atmosphere, sensory details, emotional depth, spatial context, associations. "
    "Write exclusively in plain English (standard ASCII punctuation, no non-Latin script) "
    "so T5-XXL encodes zero unknown tokens. "
    "Output ONLY the English translation followed directly by the expansion text, nothing else."
)


def needs_english_t5_fallback(prompt: str, language: str = "") -> bool:
    """Return True when ``prompt`` (or ``language``) would produce T5-XXL <unk> tokens."""
    lang = (language or "").strip()
    if lang in T5_ENGLISH_FALLBACK_LANGUAGES or lang.lower() in {"ar", "he", "ko", "zh-hant", "zhhant", "uk", "bg", "tr"}:
        return True
    for ch in prompt or "":
        if ch in _T5_UNK_TURKISH_CHARS:
            return True
        if ch.isalpha() and ord(ch) > 0x024F:
            return True
    return False


def build_t5_prompt(prompt: str, expansion: str, language: str = "") -> str:
    """Combine ``prompt`` and ``expansion`` for T5 without prepending <unk> script."""
    p = (prompt or "").strip()
    e = (expansion or "").strip()
    if not e:
        return p
    if needs_english_t5_fallback(p, language=language):
        return e
    return f"{p} {e}".strip()


def expand_t5(prompt: str, language: str = "") -> Optional[str]:
    """Return the ~200-word T5 expansion for ``prompt``, or None on failure.

    For inputs in scripts/languages that T5-v1.1-XXL turns into <unk> tokens
    (ar, he, ko, zh-hant, uk, bg, tr or any non-Latin script), expands in
    English including the English translation of the prompt (UCD-760 S4).
    """
    prompt = (prompt or "").strip()
    if not prompt:
        return None
    instruction = (
        T5_EXPANSION_INSTRUCTION_EN
        if needs_english_t5_fallback(prompt, language=language)
        else T5_EXPANSION_INSTRUCTION
    )
    try:
        from schemas.engine.prompt_interception_engine import (
            PromptInterceptionEngine,
            PromptInterceptionRequest,
        )
        import config

        engine = PromptInterceptionEngine()
        pi_request = PromptInterceptionRequest(
            input_prompt=prompt,
            input_context="",
            style_prompt=instruction,
            task_instruction="",
            model=config.STAGE2_INTERCEPTION_MODEL,
            debug=False,
        )
        pi_response = asyncio.run(engine.process_request(pi_request))
        if pi_response.success and pi_response.output_str:
            return pi_response.output_str.strip()
        logger.warning(f"[t5_expansion] failed: {pi_response.error}")
        return None
    except Exception as e:
        logger.warning(f"[t5_expansion] error (fail-open): {e}")
        return None
