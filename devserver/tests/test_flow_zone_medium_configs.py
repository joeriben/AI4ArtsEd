#!/usr/bin/env python3
"""What the Flow page reads off a perspective to settle the medium.

Since 2026-11-22 the Flow page settles the medium before the press from
what lies in its ring, before the written words are read: `mediumFromZone` in
public/ai4artsed-frontend/src/composables/useMaterialRouting.ts. It reads two
fields the configs route sends (`/pipeline_configs_with_properties`):

  * `properties` containing `technical_imaging`, the category Photography &
    Media: the perspective writes a photograph, and the run makes a picture;
  * `media_preferences.default_output` equal to "code": the perspective writes
    the plan of a sketch, and the run makes code. The code medium opens on
    p5js_code, the first code config the page lists.

These tests hold the configs to what that rule assumes.

Run: python3 -m pytest devserver/tests/test_flow_zone_medium_configs.py -q
"""
import ast
import json
from pathlib import Path

DEVSERVER = Path(__file__).resolve().parents[1]
INTERCEPTION = DEVSERVER / "schemas" / "configs" / "interception"


def _configs():
    for f in sorted(INTERCEPTION.glob("*.json")):
        yield f.stem, json.loads(f.read_text(encoding="utf-8"))


def _default_output(c):
    return (c.get("media_preferences") or {}).get("default_output")


def _not_offered():
    """`NOT_OFFERED` of course_prompt_resolver, read without importing the app."""
    tree = ast.parse((DEVSERVER / "my_app" / "services" / "course_prompt_resolver.py").read_text())
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(
            isinstance(t, ast.Name) and t.id == "NOT_OFFERED" for t in node.targets
        ):
            return ast.literal_eval(node.value)
    raise AssertionError("NOT_OFFERED not found")


def test_the_photography_perspectives_carry_technical_imaging_and_make_pictures():
    photo = {cid: c for cid, c in _configs() if "technical_imaging" in (c.get("properties") or [])}
    assert {"analog_photography_1970s", "digital_photography"} <= set(photo)
    for cid, c in photo.items():
        assert _default_output(c) == "image", cid


def test_every_offered_code_perspective_writes_for_p5js():
    code = {cid: c for cid, c in _configs() if _default_output(c) == "code"}
    assert {"p5js_generative", "p5js_simplifier"} <= set(code)
    not_offered = _not_offered()
    for cid, c in code.items():
        assert (c.get("meta") or {}).get("target_framework") == "p5js" or cid in not_offered, cid
