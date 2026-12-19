"""A stop pressed while the checks run is answered while they run.

GET /pipeline/generation with enable_streaming, the stream every generating
run of the Flow goes on. Its checks -- the intake, the translation for the
model, the check before the model -- run on a thread of their own, and until
2026-12-18 the stream read the stop only once that thread had returned. On
that day a translation of 523 characters took 74 seconds; the stop pressed 21
seconds into it was answered 54 seconds later, and the surface said "stopping"
for all of them.

Six claims:

  * THE STOP IS ANSWERED BEFORE THE TRANSLATION RETURNS, with `cancelled`, and
    nothing of stage 4 is on the wire. Asserted by HOLDING the translation
    shut until the stream has ended, never by a translation chosen slow enough.

  * NOTHING IS STARTED FOR NOBODY. Once the translation returns, the check
    before the model is not asked and no generation runs; of the two halves an
    SD3.5 prompt is translated in, the second is not translated.

  * THE STOP TAKES ONLY ITS OWN RUN'S FLAG. A seat may hold several runs, a
    stop flags all of them, and the run that is answered here must not take
    the flag of a run that has not read its own yet.

  * THE STOP IS ANSWERED WITHIN THE HALF SECOND. The route reads the flag
    after every frame of the transport and asks it for one every half second.

  * A BLOCK THAT WAS FOUND IS SAID. A stop read in the same moment as the
    check's refusal does not turn the refusal into a quiet end: the run ends
    `blocked`.

  * THE SAME TEXT PRESSED AGAIN WAITS FOR THE TRANSLATION IN FLIGHT. The call
    a stopped run was in runs to its end; the next press of the same text on
    the same device waits for it and starts no second one beside it. Another
    device, and a run without one, ask for themselves, and so does the waiting
    run where the call in flight failed.

Nothing here reaches a model, a GPU or ComfyUI: every backend is a stand-in.

Run:  python3 -m pytest devserver/tests/test_stop_is_answered_while_the_checks_run.py -q
"""
import asyncio
import json
import sys
import threading
import time
import types
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pytest

from my_app.routes import schema_pipeline_routes as spr
from my_app.services.safety_gate import CHECKPOINT_BEFORE_MODEL, REASON_CONTENT, Verdict
from schemas.engine import stage_orchestrator
from test_sse_silent_windows import (GENERATION_LEVEL, Opened, _generation_data,
                                     _wire_the_generation)
from test_sse_transport_sites import event_names, event_payloads

# The tracker's own reading of the flag, taken before any test replaces it.
READS_THE_FLAG = spr._is_cancelled
# The two translations as the route has them, taken the same way.
TRANSLATES = spr._translate_for_model
TRANSLATES_A_HALF = spr._translate_encoder_text

SEAT = "stand-in-device"


class Held:
    """A translation that returns only when the test lets it."""

    def __init__(self):
        self.asked = []
        self.entered = threading.Event()
        self.release = threading.Event()
        self.returned = threading.Event()

    def hold(self, what):
        self.asked.append(what)
        if len(self.asked) > 1:
            return
        self.entered.set()
        assert self.release.wait(30.0), "the translation was never let go"
        self.returned.set()


class Wired:
    """The generation stream with a held translation, and what it reached."""

    def __init__(self, monkeypatch):
        _wire_the_generation(monkeypatch, Opened())
        self.held = Held()
        self.stop = threading.Event()
        self.checked = []
        self.generated = []

        async def translated(text, *a, **kw):
            self.held.hold("prompt")
            return text

        async def half_translated(text, label, *a, **kw):
            self.held.hold(label)
            return text

        def check_before_model(texts, *, level, **kw):
            self.checked.append(dict(texts))
            return Verdict(True, CHECKPOINT_BEFORE_MODEL, level)

        async def generated(**kw):
            self.generated.append(kw)
            return {"success": True, "run_id": kw.get("run_id"), "loras": [],
                    "media_output": {"media_type": "image", "url": "stand-in"}}

        monkeypatch.setattr(spr, "_translate_for_model", translated)
        monkeypatch.setattr(spr, "_translate_encoder_text", half_translated)
        monkeypatch.setattr(spr, "check_before_model", check_before_model)
        monkeypatch.setattr(spr, "execute_stage4_generation_only", generated)
        monkeypatch.setattr(spr, "_is_cancelled",
                            lambda device_id, run_id=None: self.stop.is_set())

    def run_and_stop_in_the_translation(self, data=None, press=None):
        """Read the stream; press stop once the translation has been entered.

        Returns (body, whether the translation had returned when the stream
        ended). A watchdog lets the translation go after twenty seconds, so a
        stream that waits for it fails at the assertion and does not hang here.
        """
        before = set(threading.enumerate())
        watchdog = threading.Timer(20.0, self.held.release.set)
        watchdog.daemon = True
        watchdog.start()
        body, pressed = "", False
        try:
            for frame in spr.execute_generation_streaming(data or _generation_data(),
                                                          GENERATION_LEVEL):
                body += frame
                if not pressed and self.held.entered.is_set():
                    pressed = True
                    (press or self.stop.set)()
            returned_first = self.held.returned.is_set()
            self.ended_at = time.monotonic()
        finally:
            watchdog.cancel()
            self.held.release.set()
        # The checks' own thread, to its end: what it starts after the
        # translation is the second claim.
        for thread in set(threading.enumerate()) - before:
            thread.join(10.0)
            assert not thread.is_alive(), "the checks did not end"
        assert pressed, "the translation was never entered"
        return body, returned_first


def test_the_stop_is_answered_before_the_translation_returns(monkeypatch):
    wired = Wired(monkeypatch)
    body, returned_first = wired.run_and_stop_in_the_translation()

    assert not returned_first, "the stream waited for the translation"
    assert event_names(body) == ["connected", "stage3_start", "cancelled"]
    assert event_payloads(body)[-1]["stage"] == "pre_generation"


def test_nothing_is_checked_or_generated_once_the_translation_returns(monkeypatch):
    wired = Wired(monkeypatch)
    wired.run_and_stop_in_the_translation()

    assert wired.held.returned.is_set()
    assert wired.checked == []
    assert wired.generated == []


def test_the_second_half_of_a_two_part_prompt_is_not_translated(monkeypatch):
    wired = Wired(monkeypatch)
    data = dict(_generation_data(),
                prompt=json.dumps({"clip": "ein stuhl", "t5": "ein stuhl im raum"}))
    wired.run_and_stop_in_the_translation(data)

    assert wired.held.asked == ["caption"]
    assert wired.checked == []


def test_a_run_that_was_not_stopped_still_reaches_the_generation(monkeypatch):
    """The path the reading of the flag had to leave alone."""
    wired = Wired(monkeypatch)
    wired.held.release.set()
    body = "".join(spr.execute_generation_streaming(_generation_data(), GENERATION_LEVEL))

    assert "cancelled" not in event_names(body)
    assert event_names(body)[:4] == ["connected", "stage3_start", "stage3_complete",
                                     "stage4_start"]
    assert len(wired.checked) == 1 and len(wired.generated) == 1


@pytest.fixture
def seat():
    """The tracker's own entries for one seat, taken away again afterwards."""
    yield SEAT
    with spr._generation_tracker_lock:
        spr._active_generations.pop(SEAT, None)
        spr._cancelled_generations.pop(SEAT, None)


def test_the_stop_takes_only_its_own_runs_flag(monkeypatch, seat):
    wired = Wired(monkeypatch)

    def announced(device_id, run_id, output_config):
        with spr._generation_tracker_lock:
            spr._active_generations.setdefault(device_id, {})[run_id] = {
                "run_id": run_id, "ts": 0.0, "output_config": output_config,
                "phase": "preparing"}

    monkeypatch.setattr(spr, "generate_run_id", lambda: "run_in_the_checks")
    monkeypatch.setattr(spr, "_announce_generation", announced)
    monkeypatch.setattr(spr, "_is_cancelled", READS_THE_FLAG)
    with spr._generation_tracker_lock:
        spr._active_generations.setdefault(seat, {})["run_at_the_card"] = {
            "run_id": "run_at_the_card", "ts": 0.0, "output_config": "stand_in_config",
            "phase": "generating"}

    def stop_on_the_seat():
        # What the cancel route writes: every run the seat holds is flagged.
        with spr._generation_tracker_lock:
            spr._cancelled_generations[seat] = {"run_in_the_checks", "run_at_the_card"}

    body, returned_first = wired.run_and_stop_in_the_translation(press=stop_on_the_seat)

    assert not returned_first
    assert event_names(body)[-1] == "cancelled"
    assert "run_in_the_checks" not in spr._runs_of(seat)
    assert not READS_THE_FLAG(seat, "run_in_the_checks")
    assert READS_THE_FLAG(seat, "run_at_the_card")


def test_the_stop_is_answered_within_the_half_second(monkeypatch):
    """Pressed from outside the stream, as a person presses it. The route reads
    the flag at its next frame, and that frame is half a second away."""
    wired = Wired(monkeypatch)
    pressed = []

    def press_from_outside():
        def press():
            pressed.append(time.monotonic())
            wired.stop.set()
        threading.Timer(0.05, press).start()

    wired.run_and_stop_in_the_translation(press=press_from_outside)

    assert wired.ended_at - pressed[0] < 1.2, \
        "the stop waited for a frame of the transport's slower default"


def test_a_block_found_when_the_stop_is_read_is_said_as_the_block(monkeypatch):
    """The stop is pressed as the check's own frame goes out, with its refusal
    already found: the route reads the flag after that very frame."""
    wired = Wired(monkeypatch)
    wired.held.release.set()
    with_heartbeat = spr.events_with_heartbeat
    read_as_set = []

    def refuses(texts, *, level, **kw):
        return Verdict(False, CHECKPOINT_BEFORE_MODEL, level, "prompt", REASON_CONTENT,
                       "refused")

    def and_the_stop_is_pressed_at_the_checks_own_frame(*a, **kw):
        for frame in with_heartbeat(*a, **kw):
            if not frame.startswith(":"):
                wired.stop.set()
            yield frame

    def reads_the_flag(device_id, run_id=None):
        read_as_set.append(wired.stop.is_set())
        return wired.stop.is_set()

    monkeypatch.setattr(spr, "check_before_model", refuses)
    monkeypatch.setattr(spr, "events_with_heartbeat",
                        and_the_stop_is_pressed_at_the_checks_own_frame)
    monkeypatch.setattr(spr, "_is_cancelled", reads_the_flag)
    body = "".join(spr.execute_generation_streaming(_generation_data(), GENERATION_LEVEL))

    assert True in read_as_set, "the stop was never read while the checks' frames went out"
    assert event_names(body) == ["connected", "stage3_start", "blocked"]
    assert wired.generated == []


# ---------------------------------------------------------------------------
# The translation a stopped run leaves in flight
# ---------------------------------------------------------------------------

TEXT = "eine rote kugel"


class HeldExecutor:
    """A pipeline executor whose first translation returns when the test lets
    it. Every later one returns at once."""

    def __init__(self, first_answer="EN::first"):
        self.asked = []
        self.first_answer = first_answer
        self.entered = threading.Event()
        self.release = threading.Event()

    async def execute_pipeline(self, config_name, text, context_override=None):
        self.asked.append(text)
        if len(self.asked) > 1:
            return types.SimpleNamespace(success=True, final_output=f"EN::{text}")
        self.entered.set()
        await asyncio.to_thread(self.release.wait, 30.0)
        return types.SimpleNamespace(success=bool(self.first_answer),
                                     final_output=self.first_answer)


@pytest.fixture
def translations():
    """No kept translation before and after, and none left in flight."""
    def forgotten():
        with stage_orchestrator._translation_cache_lock:
            stage_orchestrator._translation_cache.clear()

    forgotten()
    yield
    forgotten()
    assert spr._translations_in_flight == {}


def _asks(answers, translate):
    def work():
        answers.append(asyncio.run(translate()))

    thread = threading.Thread(target=work, daemon=True)
    thread.start()
    return thread


def _for_the_model(executor, device):
    return lambda: TRANSLATES(TEXT, executor, device_id=device)


def _still_waits(thread, seconds=0.4) -> bool:
    thread.join(seconds)
    return thread.is_alive()


def _to_their_end(*threads):
    for thread in threads:
        thread.join(10.0)
        assert not thread.is_alive(), "a translation did not end"


def test_the_same_text_pressed_again_waits_for_the_translation_in_flight(translations):
    executor, answers = HeldExecutor(), []
    first = _asks(answers, _for_the_model(executor, SEAT))
    assert executor.entered.wait(10.0)
    second = _asks(answers, _for_the_model(executor, SEAT))

    assert _still_waits(second), "the second press did not wait for the first"
    assert executor.asked == [TEXT], "a second translation was started beside the first"
    executor.release.set()
    _to_their_end(first, second)

    assert answers == ["EN::first", "EN::first"]
    assert executor.asked == [TEXT]


def test_a_half_of_a_two_part_prompt_waits_the_same_way(translations):
    executor, answers = HeldExecutor(), []

    def half():
        return TRANSLATES_A_HALF(TEXT, "caption", executor, device_id=SEAT)

    first = _asks(answers, half)
    assert executor.entered.wait(10.0)
    second = _asks(answers, half)

    assert _still_waits(second), "the second press did not wait for the first"
    executor.release.set()
    _to_their_end(first, second)

    assert answers == ["EN::first", "EN::first"]
    assert executor.asked == [TEXT]


def test_another_device_and_a_run_without_one_ask_for_themselves(translations):
    executor, answers = HeldExecutor(), []
    first = _asks(answers, _for_the_model(executor, SEAT))
    assert executor.entered.wait(10.0)

    for device in ("another-device", None):
        _to_their_end(_asks(answers, _for_the_model(executor, device)))

    assert answers == [f"EN::{TEXT}", f"EN::{TEXT}"]
    executor.release.set()
    _to_their_end(first)
    assert executor.asked == [TEXT, TEXT, TEXT]


def test_a_waiting_run_asks_for_itself_where_the_translation_in_flight_failed(translations):
    executor, answers = HeldExecutor(first_answer=""), []
    first = _asks(answers, _for_the_model(executor, SEAT))
    assert executor.entered.wait(10.0)
    second = _asks(answers, _for_the_model(executor, SEAT))

    assert _still_waits(second)
    executor.release.set()
    _to_their_end(first, second)

    assert sorted(answers, key=str) == sorted([None, f"EN::{TEXT}"], key=str)
    assert executor.asked == [TEXT, TEXT]
