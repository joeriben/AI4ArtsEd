"""The running model stands in the Latent Lab's top bar, not in a chip at the
bottom right (UCD-760, 2026-12-11).

From 2026-12-04 (e63a24917) the connection status `LlmConnectionStatus` was
mounted at the right end of the favourites strip's toggle bar and, on the start
page, in a fixed box at the bottom right of the window; the Latent Lab's bar
gave up its `.bar-place`. Package `revert_bottom_right_chip` takes the chip out
of both places, sets the strip's toggle bar back to its centred flex row, and
puts `.bar-place` with the model's profile trigger back into `.shell-bar-right`.

Source checks: the chip's absence is a fact about two files, and the bar's
presence during a run is measured by `views/__tests__/latent_lab.bar_place.spec.ts`.
"""
import re
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
SRC = REPO / "public" / "ai4artsed-frontend" / "src"


def _read(rel):
    return (SRC / rel).read_text(encoding="utf-8")


def test_app_mounts_no_connection_chip():
    text = _read("App.vue")
    assert "LlmConnectionStatus" not in text
    assert "app-home-llm-status" not in text


def test_favourites_strip_mounts_no_connection_chip_and_centres_its_toggle():
    text = _read("components/FooterGallery.vue")
    assert "LlmConnectionStatus" not in text
    assert "toggle-status" not in text
    bar = re.search(r"\n\.toggle-bar \{(.*?)\}", text, flags=re.S)
    assert bar, ".toggle-bar rule missing"
    body = bar.group(1)
    assert "display: flex;" in body and "justify-content: center;" in body
    assert "grid" not in body
    content = re.search(r"\n\.toggle-content \{(.*?)\}", text, flags=re.S)
    assert content and "grid-column" not in content.group(1)


def test_latent_lab_bar_names_the_model_at_work():
    text = _read("views/latent_lab.vue")
    right = re.search(r'<div class="shell-bar-right">(.*?)\n      </div>', text, flags=re.S)
    assert right, ".shell-bar-right is empty or missing"
    group = right.group(1)
    assert '<span v-if="runPlace" class="bar-place" :title="placeTitle">' in group
    assert 'class="wait-ring bar-place-ring"' in group
    assert '<ModelInfoTrigger v-if="runPlace" :model-key="runPlace.id" />' in group
    assert "useRunPlace()" in text
    assert not re.search(r"@keyframes", text), "the bar's ring is the canonical one; no keyframes of its own"
