#!/usr/bin/env python3
"""
Tests for the seat's generation counter (my_app/routes/schema_pipeline_routes.py).

Until 2026-11-24 the tracker was a boolean gate: one stage-4 run per device,
the second press refused. The decision of that day set five parallel runs
(UCD-505), and these tests hold the count: five presses take their slots, the
sixth is refused the way the second always was, a released slot is there for
the next run at once, and a run that leaves takes only its own entry and its
own cancel flag with it.

No model is called and no Flask app is built: the tracker is module state,
guarded by its own lock, and every test goes through the functions the routes
go through.

Run: python3 -m pytest devserver/tests/test_generation_seat_pool.py -q
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pytest

from my_app.routes import schema_pipeline_routes as R


@pytest.fixture()
def seat():
    """A device id no other test uses, wiped on both sides of each test."""
    device = "seat-under-test"
    with R._generation_tracker_lock:
        R._active_generations.pop(device, None)
        R._cancelled_generations.pop(device, None)
    yield device
    with R._generation_tracker_lock:
        R._active_generations.pop(device, None)
        R._cancelled_generations.pop(device, None)


def _press(device, n):
    """The nth press of the seat, through the gate the routes go through."""
    return R._try_acquire_generation(device, f"run-{n}", "sd35_large")


def test_five_presses_of_a_seat_each_take_a_slot(seat):
    taken = [_press(seat, i) for i in range(R._MAX_GENERATIONS_PER_DEVICE)]
    assert [ok for ok, _ in taken] == [True] * R._MAX_GENERATIONS_PER_DEVICE
    assert len(R._runs_of(seat)) == R._MAX_GENERATIONS_PER_DEVICE


def test_the_press_past_the_ceiling_is_refused(seat):
    """The sixth press gets the answer the second one always got."""
    for i in range(R._MAX_GENERATIONS_PER_DEVICE):
        assert _press(seat, i)[0] is True
    assert _press(seat, R._MAX_GENERATIONS_PER_DEVICE) == (False, 0)
    # The refusal touched nothing the seat already holds.
    assert len(R._runs_of(seat)) == R._MAX_GENERATIONS_PER_DEVICE


def test_a_released_slot_is_there_for_the_next_press_at_once(seat):
    for i in range(R._MAX_GENERATIONS_PER_DEVICE):
        assert _press(seat, i)[0] is True
    R._release_generation(seat, "run-1")
    assert _press(seat, "next")[0] is True
    assert _press(seat, "one-too-many")[0] is False


def test_a_run_that_leaves_takes_only_its_own_entry_with_it(seat):
    for i in range(3):
        assert _press(seat, i)[0] is True
    R._leave_generation(seat, "run-0")
    assert set(R._runs_of(seat)) == {"run-1", "run-2"}


def test_queue_ahead_counts_the_runs_of_every_seat(seat):
    other = "another-seat-under-test"
    try:
        assert _press(other, 0)[0] is True
        ok, ahead = _press(seat, 0)
        assert ok is True and ahead == 1
        ok, ahead = _press(seat, 1)
        assert ok is True and ahead == 2
    finally:
        R._release_generation(other, "run-0")


def test_a_press_announces_beside_the_runs_a_seat_already_holds(seat):
    assert _press(seat, 0)[0] is True
    R._announce_generation(seat, "run-on-its-way", "sd35_large")
    assert R._runs_of(seat)["run-on-its-way"]["phase"] == "preparing"
    assert R._runs_of(seat)["run-0"]["phase"] == "generating"


def test_a_cancel_reaches_every_run_the_seat_holds(seat, monkeypatch):
    marked = []
    monkeypatch.setattr("my_app.services.generation_abort.mark", marked.append)
    for i in range(3):
        assert _press(seat, i)[0] is True
    # What the cancel endpoint does: flag every run of the device.
    with R._generation_tracker_lock:
        runs = R._active_generations.get(seat)
        flagged = R._cancelled_generations.setdefault(seat, set())
        from my_app.services import generation_abort
        for entry in runs.values():
            run_id = entry.get('run_id')
            flagged.add(run_id)
            generation_abort.mark(run_id)
    assert sorted(marked) == ["run-0", "run-1", "run-2"]
    for i in range(3):
        assert R._is_cancelled(seat, f"run-{i}") is True
    assert R._is_cancelled(seat, "run-somebody-else") is False
    assert R._is_cancelled(seat) is True


def test_a_released_run_takes_its_cancel_flag_with_it(seat):
    """A flag left standing for a run that is gone would be answered by the
    seat's NEXT press, which would end as cancelled without ever having been
    cancelled."""
    assert _press(seat, 0)[0] is True
    assert _press(seat, 1)[0] is True
    R._cancelled_generations[seat] = {"run-0", "run-1"}
    R._release_generation(seat, "run-1")
    assert R._is_cancelled(seat, "run-0") is True
    assert R._is_cancelled(seat, "run-1") is False
    assert R._is_cancelled(seat) is True        # a run of the seat is still flagged


def test_the_comfyui_prompt_id_lands_on_the_run_that_earned_it(seat):
    assert _press(seat, 0)[0] is True
    assert _press(seat, 1)[0] is True
    R._set_comfyui_prompt_id(seat, "run-1", "p-11")
    assert R._runs_of(seat)["run-1"]["comfyui_prompt_id"] == "p-11"
    assert "comfyui_prompt_id" not in R._runs_of(seat)["run-0"]


def test_a_heartbeat_keeps_the_seat_waiting_for_the_card_alive(seat):
    with R._generation_tracker_lock:
        entry = R._runs_of(seat).get("run-0")
    assert entry is None                       # nothing pressed, nothing to touch
    R._touch_generation(seat, "run-0")
    assert R._runs_of(seat) == {}
    R._announce_generation(seat, "run-0", "sd35_large")
    R._touch_generation(seat, "run-0")
    assert R._runs_of(seat)["run-0"]["phase"] == "preparing"
