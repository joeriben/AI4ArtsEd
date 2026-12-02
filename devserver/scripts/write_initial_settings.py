#!/usr/bin/env python3
"""Write devserver/user_settings.json for a new installation, once.

The settings come from user_settings.json.example (kids, DSGVO on, no external
provider, SAFETY_MODEL shieldstral:3b, UI_MODE medium); the model roles from
the local preset and the vision preset in hardware_matrix.defaults.json, merged
as on the settings page (settings_routes; one local preset for every card since
UCD-613, #177). An existing file is left as it is and its safety-relevant
settings are named.

    ./venv/bin/python devserver/scripts/write_initial_settings.py [--print]
"""
import argparse
import json
import sys
from pathlib import Path

DEVSERVER_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(DEVSERVER_DIR))

from my_app.routes.settings_routes import (  # noqa: E402
    SETTINGS_FILE, load_default_hardware_matrix)

EXAMPLE_FILE = DEVSERVER_DIR / "user_settings.json.example"
NAMED = ("DEFAULT_SAFETY_LEVEL", "DSGVO_CONFORMITY", "EXTERNAL_LLM_PROVIDER", "SAFETY_MODEL")


def settings_for(example: dict, matrix: dict) -> dict:
    """The example, its model roles those of the local preset (get_merged_preset)."""
    return {**example, **matrix["local_preset"]["models"], **matrix["vision_preset"]}


def main(argv=None, target: Path = SETTINGS_FILE) -> int:
    parser = argparse.ArgumentParser(description="Write devserver/user_settings.json once.")
    parser.add_argument("--print", dest="show", action="store_true", help="write nothing")
    args = parser.parse_args(argv)
    if target.exists() and not args.show:
        existing = json.loads(target.read_text(encoding="utf-8"))
        named = ", ".join(f"{key} = {json.dumps(existing.get(key))}" for key in NAMED)
        print(f"{target} exists already and was left as it is. It sets {named}.", file=sys.stderr)
        return 1
    matrix, error = load_default_hardware_matrix()
    if not error and not (isinstance(matrix.get("local_preset"), dict)
                          and isinstance(matrix.get("vision_preset"), dict)):
        error = "no local_preset or vision_preset in the shipped matrix"
    if error:
        print(f"Nothing was written: {error}.", file=sys.stderr)
        return 1
    settings = settings_for(json.loads(EXAMPLE_FILE.read_text(encoding="utf-8")), matrix)
    print(json.dumps(settings, indent=2, ensure_ascii=False))
    if args.show:
        return 0
    with open(target, "x", encoding="utf-8") as handle:  # "x" never overwrites
        handle.write(json.dumps(settings, indent=2, ensure_ascii=False) + "\n")
    print(f"Written: {target}. Next: ./download_llm_models.sh; "
          "./download_safety_classifier.sh once ComfyUI's venv is built (Phase 5).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
