"""What the record of a run says about one medium it made, for a sheet of paper.

The band of the print sheet and of the PDF export names the words, the model,
the numbers and the time (public/ai4artsed-frontend/src/lib/printBand.ts). They
are read here from the run itself, so that every surface that prints says the
same about the same picture, and what a run does not record stays off the sheet.

Location: devserver/my_app/services/run_sheet.py
"""
from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List, Optional

#: The stages of the words, as a run records them before what it makes of them.
_WORDS = ("input", "sent_prompt", "interception", "generation_prompt")


def _number(*candidates: Any) -> Any:
    """The first of `candidates` that is a number."""
    for value in candidates:
        if isinstance(value, (int, float)) and not isinstance(value, bool):
            return value
    return None


def _seed(*candidates: Any) -> Optional[int]:
    """The first seed; -1 stands in a field that has one drawn and is none."""
    for value in candidates:
        if isinstance(value, int) and not isinstance(value, bool) and value >= 0:
            return value
    return None


def _read(folder: Optional[Path], entity: Dict[str, Any]) -> str:
    try:
        return (Path(folder) / str(entity["filename"])).read_text(encoding="utf-8").strip()
    except (OSError, KeyError, TypeError, ValueError):
        return ""


def _words_before(entities: List[Any], medium: Dict[str, Any], folder: Optional[Path]) -> Dict[str, str]:
    """The words this medium was made from. A run a seat goes on with holds
    several generations one after the other: the words of each stand between
    the medium before it and its own."""
    from my_app.utils.media_ref import is_media_entity

    words: Dict[str, str] = {}
    at = next((i for i, e in enumerate(entities) if e is medium), len(entities))
    for entity in reversed(entities[:at]):
        if not isinstance(entity, dict):
            continue
        kind = entity.get("type")
        if is_media_entity(kind):
            if words:
                break
            continue
        if kind in _WORDS and kind not in words:
            text = _read(folder, entity)
            if text:
                words[kind] = text
    return words


def _asked(parameters: Dict[str, Any]) -> str:
    """The prompts an instrument ran with, joined as the platform joins them
    (`labPrompt`, src/composables/useMaterialIntake.ts)."""
    said: List[str] = []
    for key in ("prompt", "prompt_a", "prompt_b", "prompt_c", "concepts", "text"):
        value = parameters.get(key)
        for one in value if isinstance(value, list) else [value]:
            if isinstance(one, dict):
                one = one.get("text") or one.get("prompt")
            if isinstance(one, str) and one.strip():
                said.append(one.strip())
    return " / ".join(said)


def sheet_of(
    metadata: Dict[str, Any],
    entity: Dict[str, Any],
    folder: Optional[Path],
    *,
    words: bool = True,
) -> Dict[str, Any]:
    """The facts for the band under `entity`, one of the media of the run.

    `models` are the ids the run names its model by, the nearest first: the
    page knows the model's own name for them (`useModelRegister`). `original`
    is what was written, `interception` what Prompt Interception made of it,
    `prompt` the text the model received. `words=False` leaves all three out,
    where the reader's level does not open the run.
    """
    own = entity.get("metadata") if isinstance(entity.get("metadata"), dict) else {}
    sheet: Dict[str, Any] = {
        "made_at": entity.get("timestamp") or metadata.get("timestamp") or None,
    }
    if metadata.get("type") == "latent_lab":
        from my_app.services.latent_lab_recorder import _disclosed, recovered_run_data

        parameters, results = recovered_run_data(metadata, folder)
        models = [own.get("config"), own.get("model"), parameters.get("output_config"),
                  parameters.get("model"), parameters.get("model_name"),
                  metadata.get("latent_lab_tool")]
        sheet["seed"] = _seed(own.get("seed"), _disclosed(parameters, results).get("seed"))
        sheet["steps"] = _number(own.get("steps"), results.get("steps"), parameters.get("steps"))
        sheet["cfg"] = _number(own.get("cfg"), parameters.get("cfg"), parameters.get("cfg_scale"))
        said = {"input": _asked(parameters)} if words else {}
    else:
        models = [own.get("config"), own.get("model"),
                  (metadata.get("models_used") or {}).get("stage4_output"),
                  metadata.get("config_name")]
        sheet["seed"] = _seed(own.get("seed"))
        sheet["steps"] = _number(own.get("steps"))
        sheet["cfg"] = _number(own.get("cfg"))
        said = _words_before(metadata.get("entities") or [], entity, folder) if words else {}
    sheet["models"] = list(dict.fromkeys(m for m in models if isinstance(m, str) and m))
    sheet["original"] = said.get("input") or said.get("sent_prompt") or ""
    sheet["prompt"] = said.get("generation_prompt") or ""
    written = said.get("interception") or ""
    sheet["interception"] = "" if written == sheet["original"] else written
    return sheet
