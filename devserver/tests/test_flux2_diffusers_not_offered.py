"""The Canvas offers FLUX.2 [dev] once, over ComfyUI.

The variant over Diffusers never finished a picture (finding E of the
out-of-memory test of 2026-11-11, UCD-434; follow-up UCD-453) and stays out of
the window for choosing a model. It stays in the list, because a board from a
file may name it.

Run: cd devserver && python3 -m pytest tests/test_flux2_diffusers_not_offered.py -q
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from my_app.routes.canvas_routes import _load_config_summaries  # noqa: E402


def test_the_canvas_offers_flux2_over_comfyui_alone():
    rows = {row["id"]: row for row in _load_config_summaries("output")}
    assert rows["flux2"]["offered"] is True
    assert rows["flux2"]["backend"] == "comfyui"
    assert rows["flux2_diffusers"]["offered"] is False
    assert rows["flux2_diffusers"]["backend"] == "diffusers"
