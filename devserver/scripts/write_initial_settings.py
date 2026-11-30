#!/usr/bin/env python3
"""Write devserver/user_settings.json for a new installation, once.

The settings come from user_settings.json.example (kids, DSGVO on, no external
provider, SAFETY_MODEL shieldstral:3b, UI_MODE medium); the model roles from
the local preset of the card's VRAM tier in hardware_matrix.defaults.json,
tier and merge as on the settings page (settings_routes). An existing file is
left as it is and its safety-relevant settings are named.

    ./venv/bin/python devserver/scripts/write_initial_settings.py [--print] [--tier vram_32]
"""
import argparse
import json
import sys
from pathlib import Path

DEVSERVER_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(DEVSERVER_DIR))

from my_app.routes.settings_routes import (  # noqa: E402
    SETTINGS_FILE, detect_gpu_vram, load_default_hardware_matrix)

EXAMPLE_FILE = DEVSERVER_DIR / "user_settings.json.example"
NAMED = ("DEFAULT_SAFETY_LEVEL", "DSGVO_CONFORMITY", "EXTERNAL_LLM_PROVIDER", "SAFETY_MODEL")


def settings_for(tier: str, example: dict, matrix: dict) -> dict:
    """The example, its model roles those of `tier`'s local preset (get_merged_preset)."""
    return {**example, **matrix["local_llm_presets"][tier]["models"],
            **matrix["vision_presets"][tier]}


def main(argv=None, target: Path = SETTINGS_FILE) -> int:
    parser = argparse.ArgumentParser(description="Write devserver/user_settings.json once.")
    parser.add_argument("--print", dest="show", action="store_true", help="write nothing")
    parser.add_argument("--tier", help="the VRAM tier, where nvidia-smi cannot be asked")
    args = parser.parse_args(argv)
    if target.exists() and not args.show:
        existing = json.loads(target.read_text(encoding="utf-8"))
        named = ", ".join(f"{key} = {json.dumps(existing.get(key))}" for key in NAMED)
        print(f"{target} exists already and was left as it is. It sets {named}.", file=sys.stderr)
        return 1
    matrix, error = load_default_hardware_matrix()
    tier = args.tier or detect_gpu_vram().get("vram_tier")
    if error or tier not in matrix["local_llm_presets"]:
        print(f"Nothing was written: {error or f'no local preset for tier {tier}'} "
              "(name the tier with --tier).", file=sys.stderr)
        return 1
    settings = settings_for(tier, json.loads(EXAMPLE_FILE.read_text(encoding="utf-8")), matrix)
    print(f"Tier {tier}:\n" + json.dumps(settings, indent=2, ensure_ascii=False))
    if args.show:
        return 0
    with open(target, "x", encoding="utf-8") as handle:  # "x" never overwrites
        handle.write(json.dumps(settings, indent=2, ensure_ascii=False) + "\n")
    print(f"Written: {target}. Next: ./download_llm_models.sh; "
          "./download_safety_classifier.sh once ComfyUI's venv is built (Phase 5).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
