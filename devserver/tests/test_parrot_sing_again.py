#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Re-enactment: the song made again from the lyrics the chain kept.

No model is called. The check, the machine and the marking are replaced; what
is tested is what sing_again does around them: nothing is sung without kept
lyrics, nothing is sung past a refused check, a hand-pick beats the machine the
routing table chose, and every song stays beside the ones before it under its
own take number, for /sung to serve by number.
"""
import os
import sys

import pytest

from file_modules import DEVSERVER

sys.path.insert(0, str(DEVSERVER))

from my_app.services import parrot_service as ps  # noqa: E402


class _Verdict:
    checkpoint = "before_model"
    field = "lyrics"
    reason_key = "test"

    def __init__(self, passed):
        self.passed = passed

    def block(self):
        return {"blocked": True}


@pytest.fixture
def stage(tmp_path, monkeypatch):
    calls = {"check": [], "sing": [], "pass": True}

    def check(texts, *, level, originals=()):
        calls["check"].append((dict(texts), level))
        return _Verdict(calls["pass"])

    def sing(written, song_ms, config_id, lang=None, english=None):
        calls["sing"].append(config_id)
        return b"audio", "wav"

    monkeypatch.setattr(ps, "check_before_model", check)
    monkeypatch.setattr(ps, "_sing", sing)
    from my_app.services import media_marking
    monkeypatch.setattr(media_marking, "mark_for_disk",
                        lambda audio, kind, meta, name, tag: (audio, name))
    return tmp_path, calls


def keep(directory, routed="stableaudio_music"):
    ps._keep_written(str(directory),
                     {"tags": "pop", "lyrics": "la la", "styled": True},
                     12000, "de", routed)


def test_nothing_kept_nothing_sung(stage):
    directory, calls = stage
    events = list(ps.sing_again(str(directory), level="kids"))
    assert [e["status"] for e in events] == ["failed"]
    assert calls["sing"] == [] and calls["check"] == []


def test_refused_check_sings_nothing(stage):
    directory, calls = stage
    keep(directory)
    calls["pass"] = False
    events = list(ps.sing_again(str(directory), level="kids"))
    assert events[-1]["status"] == "failed" and "safety_block" in events[-1]
    assert calls["sing"] == []
    assert calls["check"] == [({"lyrics": "la la", "tags": "pop"}, "kids")]


def test_pick_beats_table_and_every_song_stays(stage):
    directory, calls = stage
    keep(directory, routed="stableaudio_music")
    (directory / "sung-1_ai_generated.mp3").write_bytes(b"first")
    takes = [e.get("take") for e in ps.sing_again(str(directory), level="youth")
             if e["status"] == "done"]
    takes += [e.get("take") for e in ps.sing_again(str(directory), "heartmula_standard", level="youth")
              if e["status"] == "done"]
    takes += [e.get("take") for e in ps.sing_again(str(directory), "not_a_machine", level="youth")
              if e["status"] == "done"]
    assert calls["sing"] == ["stableaudio_music", "heartmula_standard",
                             "stableaudio_music"]
    assert takes == [2, 3, 4]
    assert sorted(n for n in os.listdir(directory) if n.startswith("sung")) == [
        "sung-1_ai_generated.mp3", "sung-2.wav", "sung-3.wav", "sung-4.wav"]


def test_sung_path_by_take_and_newest(tmp_path):
    assert ps.sung_path(str(tmp_path)) is None
    for name in ("sung-2.wav", "sung-10_ai_generated.mp3", "sung-3.txt", "sung.wav"):
        (tmp_path / name).write_bytes(b"x")
    assert ps.sung_path(str(tmp_path), 2) == str(tmp_path / "sung-2.wav")
    assert ps.sung_path(str(tmp_path)) == str(tmp_path / "sung-10_ai_generated.mp3")
    assert ps.sung_path(str(tmp_path), 3) is None
    assert ps.sung_path(str(tmp_path / "gone")) is None


def test_kept_file_is_private(stage):
    directory, _ = stage
    keep(directory)
    assert os.stat(directory / ps.WRITTEN_FILENAME).st_mode & 0o777 == 0o600


def test_discarded_while_singing_is_an_event(stage, monkeypatch):
    directory, calls = stage
    keep(directory)
    import shutil

    def sing_then_discard(written, song_ms, config_id, lang=None, english=None):
        shutil.rmtree(directory)
        return b"audio", "wav"

    monkeypatch.setattr(ps, "_sing", sing_then_discard)
    events = list(ps.sing_again(str(directory), level="kids"))
    assert events[-1]["status"] == "failed"
    assert not directory.exists()


def test_one_song_at_a_time(stage):
    directory, calls = stage
    keep(directory)
    ps._singing.add(str(directory))
    try:
        events = list(ps.sing_again(str(directory), level="kids"))
    finally:
        ps._singing.discard(str(directory))
    assert events[-1]["status"] == "failed" and calls["sing"] == []



def test_card_oom_error_carries_real_cause_without_internal_prefixes(stage, monkeypatch):
    """Rule 18 / UCD-765 Fehler 6: wrapped ComfyUI/node OOM produces structured
    card_oom with GB numbers and zero internal stack/node prefixes."""
    directory, _ = stage
    keep(directory, routed="heartmula_standard")

    raw = (
        "Step step_1_output_music_heartmula failed: Backend error: "
        "Python chunk execution failed: ComfyUI execution error in ai4artsed_heartmula: "
        "out of memory on the card for heartmula-3b/3B: 8.4 GB needed "
        "(0.0 GB of weights to load and 8.0 GB of reserve for the run), "
        "8.4 GB free after every other model was taken off"
    )

    def sing_oom(written, song_ms, config_id, lang=None, english=None):
        ps._record_raw_station_error(raw)
        return None

    monkeypatch.setattr(ps, "_sing", sing_oom)
    events = list(ps.sing_again(str(directory), "heartmula_standard", level="youth"))
    failed = events[-1]
    assert failed["station"] == "sung"
    assert failed["status"] == "failed"
    assert failed["error_code"] == "card_oom"
    assert failed["error_params"] == {"needed": "8.4", "free": "8.4"}
    for forbidden in ("Step ", "Backend error", "ai4artsed_heartmula", "ComfyUI execution error"):
        assert forbidden not in failed["error"]


def test_nothing_kept_emits_structured_error_code(stage):
    directory, _ = stage
    events = list(ps.sing_again(str(directory), level="kids"))
    assert events[-1]["error_code"] == "no_written_song"


def test_clean_cause_strips_internal_prefixes_and_paths():
    raw = (
        "Step step_1 failed: Backend error: ComfyUI execution error in ai4artsed_local_llm: "
        "model missing at /srv/models/foo.bin"
    )
    cleaned = ps._clean_cause(raw)
    assert "Step " not in cleaned
    assert "Backend error" not in cleaned
    assert "ai4artsed_local_llm" not in cleaned
    assert "/srv/models" not in cleaned
    assert "model missing" in cleaned


def test_clean_cause_preserves_model_ids_urls_and_slashes():
    raw = (
        "Backend error: local/qwen3-vl:8b und/oder heartmula-3b/3B failed "
        "via http://127.0.0.1:17804/prompt at /srv/models/devserver/foo.py"
    )
    cleaned = ps._clean_cause(raw)
    assert "local/qwen3-vl:8b" in cleaned
    assert "und/oder" in cleaned
    assert "heartmula-3b/3B" in cleaned
    assert "http://127.0.0.1:17804/prompt" in cleaned
    assert "/srv/models" not in cleaned
