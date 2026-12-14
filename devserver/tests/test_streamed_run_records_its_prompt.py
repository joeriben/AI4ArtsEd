"""A streamed generation keeps the prompt its page sent.

Contesting, Together and the two image comparisons send the prompt alone, with
no input_text. Until 2026-12-12 their runs kept only the translation and the
text the model received, so the favourites and the back of a kept card showed
no prompt for them. Where no input_text arrives, the stream now records the
prompt as it was sent under its own name, `sent_prompt`. Not as `input`: the
Help and Together's favourites read `input` as the words of the people at the
page, and on Contesting and Together a model wrote the prompt, on the language
comparison a translation did. A run that sends its input keeps it as before and
gets no `sent_prompt`.

Nothing here reaches a model, a GPU or ComfyUI: every backend is a stand-in, the
wiring of test_sse_silent_windows.

Run: python3 -m pytest devserver/tests/test_streamed_run_records_its_prompt.py -q
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from my_app.routes import schema_pipeline_routes as spr
from test_sse_silent_windows import Opened, StubRecorder, _generation_data, _wire_the_generation


class Idle:
    """The station has nothing to say: no encoders read, no progress."""
    status_code = 503

    def json(self):
        return {}


class Card:
    def post(self, *a, **kw):
        return Idle()

    def get(self, *a, **kw):
        return Idle()


class KeepingRecorder(StubRecorder):
    def __init__(self):
        self.kept = []

    def save_entity(self, entity_type, content, *a, **kw):
        self.kept.append((entity_type, content))


def record_of(monkeypatch, data):
    """What the stream wrote into the run, and the input_text it handed to
    Stage 4 (which records that one as `input`)."""
    recorder = KeepingRecorder()
    handed = {}

    async def generated(**kw):
        handed.update(kw)
        return {"success": True, "run_id": kw.get("run_id"), "loras": [],
                "media_output": {"media_type": "image", "url": "stand-in"}}

    _wire_the_generation(monkeypatch, Opened())
    monkeypatch.setattr(spr, "get_recorder", lambda **kw: recorder)
    monkeypatch.setattr(spr, "requests", Card())
    monkeypatch.setattr(spr, "execute_stage4_generation_only", generated)
    monkeypatch.setattr(spr, "_pictures_of_run", lambda *a, **kw: ([], None))
    "".join(spr.execute_generation_streaming(data, "adult"))
    return recorder.kept, handed["input_text"]


def test_a_run_sent_the_prompt_alone_keeps_it_as_sent_prompt(monkeypatch):
    kept, input_text = record_of(monkeypatch, _generation_data())
    assert ("sent_prompt", "ein satz") in kept
    assert input_text == ""


def test_a_run_that_sends_its_input_keeps_it_and_no_sent_prompt(monkeypatch):
    data = {**_generation_data(), "input_text": "was jemand schrieb"}
    kept, input_text = record_of(monkeypatch, data)
    assert input_text == "was jemand schrieb"
    assert not [kind for kind, _ in kept if kind == "sent_prompt"]
