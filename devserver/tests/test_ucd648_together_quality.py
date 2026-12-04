"""Regression suite for UCD-648 — Together quality & architecture fixes.

Covers all productive invariants introduced for UCD-648:
  1. Discarded external web hits (e.g. Kosuch 2026 on kubi-online) never land
     on the table merely because generic words like "Phasen" and "Modell"
     appear in the reply.
  2. Open pedagogical wh-questions containing modal "soll" survive
     `resona_question_filter`, while polar service offers ("Soll ich ...?",
     "Soll die Reihe ...?") are removed BEFORE streaming `token` frames leave
     the server (preventing TTS playback of removed sentences) and `[src:...]`
     markers never leak into streamed `token` chunks.
  3. `evidence_ledger` persists across turns of the same `journal_id`, seeds
     from persisted journal turn events after a restart, never leaks to a
     sibling journal, and is purged on `DELETE /api/resona/journal/<jid>`.
  4. `client_gone` aborts `_chat_events` without writing zombie turns into
     `resona_journal`.
  5. Planning prompt and 11-locale `resonaEntityCard.keptHere` invariants hold.
"""
from __future__ import annotations

import json
import sys
import threading
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pytest
from flask import Flask

from my_app.routes import chat_routes
from my_app.routes.resona_routes import resona_bp
from my_app.services import (
    evidence_duty,
    resona_entities,
    resona_journal,
    resona_memory,
    resona_question_filter,
)


KOSUCH_URL = (
    "https://www.kubi-online.de/artikel/"
    "ki-theorie-praxis-kunstbasierte-interventionen-phasen-prozessmodell-sozialen-arbeit"
)

KOSUCH_ENTITY = {
    "kind": "page",
    "key": f"web:{KOSUCH_URL}",
    "name": (
        "KI in Theorie und Praxis – Kunstbasierte Interventionen als "
        "Phasen- und Prozessmodell in der Sozialen Arbeit"
    ),
    "detail": "",
    "facts": [KOSUCH_URL],
}


def test_discarded_kosuch_page_never_scores_on_phasen_and_modell():
    reply = (
        "Für ein Master-Seminar empfiehlt sich ein dreiteiliges Phasen-Modell, "
        "das von der Bildkritik über eigene Versuche bis zur Auswertung reicht [own]."
    )
    assert resona_entities.reading_relevance_score(KOSUCH_ENTITY, reply) == 0
    assert resona_entities.select_shown_readings([KOSUCH_ENTITY], reply) == []


def test_explicitly_cited_webpage_still_scores_positive():
    reply = f"Der Aufsatz gliedert Interventionen in Phasen [src: {KOSUCH_URL}]."
    assert resona_entities.reading_relevance_score(KOSUCH_ENTITY, reply) == 3
    assert resona_entities.select_shown_readings([KOSUCH_ENTITY], reply) == [KOSUCH_ENTITY]


@pytest.mark.parametrize("goal_question", [
    "Worauf zielt Ihr Master-Seminar ab: welches Modulziel, welches Praxisfeld und welche Rolle soll diese Plattform darin einnehmen?",
    "Welches Bildungsziel soll das Lehr-Forschungs-Seminar im Master Kunstpädagogik verfolgen?",
    "Was soll für die Studierenden am Ende des Semesters ästhetisch und begrifflich lesbar werden?",
    "Inwiefern soll die Bildanalyse mit eigener künstlerischer Praxis verschränkt werden?",
])
def test_open_didactic_goal_questions_with_modal_soll_survive(goal_question):
    assert not resona_question_filter.is_offered_choice(goal_question)
    delivered, removed = resona_question_filter.filter_reply(
        goal_question + " Davon hängt die Phasenarchitektur ab."
    )
    assert removed == 0
    assert goal_question in delivered


@pytest.mark.parametrize("service_offer", [
    "Soll ich daraus gleich einen Ablaufplan bauen?",
    "Sollen wir mit der Bildfusion beginnen?",
    "Soll die Reihe eher analytisch-kritisch weitergehen?",
    "Vielleicht starten wir im Latent Lab: soll ich eine Vorlage anlegen?",
])
def test_service_and_polar_soll_offers_are_still_removed(service_offer):
    assert resona_question_filter.is_offered_choice(service_offer)


def test_drain_stream_sentences_strips_markers_and_drops_service_tail_before_tts():
    chunks = [
        "Worauf zielt Ihr Seminar ab, und welche Rolle soll das Labor ",
        "darin spielen [own]? ",
        "Davon hängt ab, ob einzelne Instrumente untersucht werden [src: doc-1]. ",
        "Soll ich daraus sofort vier Sitzungen formulieren?",
    ]
    buf = ""
    emitted = []
    removed = 0
    for ch in chunks:
        buf += ch
        ready, buf, rem = resona_question_filter.drain_stream_sentences(
            buf, strip_fn=evidence_duty.strip_markers, flush=False
        )
        removed += rem
        if ready:
            emitted.append(ready)
    tail, buf, rem = resona_question_filter.drain_stream_sentences(
        buf, strip_fn=evidence_duty.strip_markers, flush=True
    )
    removed += rem
    if tail:
        emitted.append(tail)

    streamed_text = "".join(emitted)
    assert "Worauf zielt Ihr Seminar ab" in streamed_text
    assert "Davon hängt ab" in streamed_text
    assert "[own]" not in streamed_text
    assert "[src:" not in streamed_text
    assert "Soll ich" not in streamed_text
    assert removed == 1


def test_journal_ledger_persists_across_turns_restarts_and_clears_on_delete(
    tmp_path, monkeypatch
):
    monkeypatch.setattr(resona_memory, "STORAGE_DIR", tmp_path / "resona_memory")
    monkeypatch.setattr(resona_journal, "STORAGE_DIR", tmp_path / "resona_journal")
    monkeypatch.setattr(evidence_duty, "LEDGER_STORAGE_DIR", tmp_path / "resona_ledger")

    device = "cccccccc-1111-2222-3333-444444444444_2026-12-04"
    jid = resona_journal.ensure(device)["journal_id"]
    sibling = resona_journal.new_journal(device)["journal_id"]
    evidence_duty.clear_journal_ledger(jid)
    evidence_duty.clear_journal_ledger(sibling)

    # Record opened doc and webpage in Turn 1 of jid
    evidence_duty.record_journal_ledger(
        jid,
        [
            ("doc", "kite-and-wormsley-2020-invitation"),
            ("web", "https://www.explore-vc.org/en/objects"),
        ],
    )
    lex = evidence_duty.build_lexicon(
        [("kite-and-wormsley-2020-invitation", "Invitation", "Suzanne Kite, Alisha Wormsley")],
        [],
    )

    # Turn 2 in same journal validates Kite without re-opening
    ledger_turn2 = evidence_duty.get_journal_ledger(jid)
    assert evidence_duty.validate(
        "Kite entwickelt Protokolle aus Beziehungen heraus [src: kite-and-wormsley-2020-invitation].",
        ledger_turn2,
        lexicon=lex,
    ) == []

    # Sibling journal does NOT inherit jid's opened sources
    assert len(evidence_duty.validate(
        "Kite entwickelt Protokolle [src: kite-and-wormsley-2020-invitation].",
        evidence_duty.get_journal_ledger(sibling),
        lexicon=lex,
    )) >= 1

    # Simulate service restart: wipe in-RAM dict, verify disk reload
    evidence_duty._JOURNAL_LEDGERS.clear()
    reloaded = evidence_duty.get_journal_ledger(jid)
    assert ("doc", "kite-and-wormsley-2020-invitation") in reloaded
    assert ("web", "https://www.explore-vc.org/en/objects") in reloaded

    # Deleting the journal clears both RAM and disk ledger
    app = Flask(__name__)
    app.register_blueprint(resona_bp)
    res = app.test_client().delete(f"/api/resona/journal/{jid}")
    assert res.status_code == 200
    assert evidence_duty.get_journal_ledger(jid) == []
    assert not (tmp_path / "resona_ledger" / f"{jid}.json").exists()


def test_client_gone_aborts_turn_without_writing_zombie_journal(tmp_path, monkeypatch):
    monkeypatch.setattr(resona_journal, "STORAGE_DIR", tmp_path / "resona_journal")
    monkeypatch.setattr(resona_memory, "STORAGE_DIR", tmp_path / "resona_memory")
    monkeypatch.setattr(evidence_duty, "LEDGER_STORAGE_DIR", tmp_path / "resona_ledger")
    monkeypatch.setattr(chat_routes, "can_read_run", lambda *_a, **_k: True)
    monkeypatch.setattr(chat_routes, "can_mutate_scope", lambda *_a, **_k: True)
    monkeypatch.setattr(chat_routes, "remember_chat_reply", lambda *_a, **_k: None)

    from my_app.services import safety_gate
    monkeypatch.setattr(
        safety_gate,
        "check_intake",
        lambda *_a, **_k: type("V", (), {"passed": True})(),
    )

    device = "dddddddd-1111-2222-3333-444444444444_2026-12-04"
    jid = resona_journal.ensure(device)["journal_id"]
    gone = threading.Event()

    def disconnecting_stream(**_kwargs):
        yield ("token", "Erster Satz vor Abbruch. ")
        gone.set()
        yield ("result", {"content": "Erster Satz vor Abbruch.", "thinking": None, "tool_calls": None})

    monkeypatch.setattr(chat_routes, "call_chat_helper_stream", disconnecting_stream)

    app = Flask(__name__)
    with app.test_request_context("/api/chat/stream", method="POST"):
        evs = list(
            chat_routes._chat_events(
                {
                    "message": "Was wäre ein Aufbau?",
                    "context": {
                        "resona_mode": True,
                        "resona_situation": "consulting",
                        "language": "de",
                        "device_id": device,
                        "journal_id": jid,
                    },
                },
                level="research",
                client_gone=gone,
            )
        )

    assert not any(e.get("type") == "done" for e in evs)
    recorded = resona_journal.read_events(jid)["events"]
    assert [e for e in recorded if e.get("type") == "dialog"] == []
    assert len(recorded) == 1  # only ensure()'s initial 'created' lifecycle event


def test_planning_prompt_rev4_non_overfitted_and_kept_here_locales_clean():
    p = chat_routes.RESONA_PLANNING_BLOCK
    c = chat_routes.RESONA_CORE_PROMPT
    t = chat_routes.RESONA_TAIL
    s = chat_routes.SELF_REFERENCE_BLOCK
    assert "Levels of participant activity:" in p
    assert "Relation to the apparatus and non-digital practice:" in p
    assert "NON-PERSONHOOD AND SYSTEM BOUNDARY" in s
    for banned_echo in ("MA Kunstpädagogik", "Lehrforschungsseminar", "Doppelstunde", "Jörissen", "Colombo", "two or three coherent"):
        assert banned_echo not in p
        assert banned_echo not in c
        assert banned_echo not in t

    i18n_dir = Path(__file__).resolve().parents[2] / "public" / "ai4artsed-frontend" / "src" / "i18n"
    locale_files = sorted(f for f in i18n_dir.glob("*.ts") if f.name != "index.ts")
    assert len(locale_files) == 11
    for lf in locale_files:
        content = lf.read_text(encoding="utf-8")
        assert "Der Beleg ist, was diese Karte behält." not in content, lf.name
        assert "The reference is what this card keeps." not in content, lf.name


def test_canvas_solution_plan_mirror_does_not_create_duplicate_note_card():
    """remember(kind='canvas_solution', content='Plan ...') backs a [[PLAN:]] card and must not duplicate it as a NOTIZ card."""
    plan_mirror = resona_entities._build(
        "remember",
        {"kind": "canvas_solution", "content": 'Plan "MA Seminar (12 Wochen)" - purpose: Kritik; steps: 1. Einstieg'},
        "saved",
        language="de",
    )
    apparatus_note = resona_entities._build(
        "remember",
        {"kind": "canvas_solution", "content": "Overhead rig with binder clips worked well"},
        "saved",
        language="de",
    )
    goal_note = resona_entities._build(
        "remember",
        {"kind": "goal", "content": "MA Kunstpädagogik Seminar über 12 Semesterwochen"},
        "saved",
        language="de",
    )
    assert plan_mirror is None
    assert apparatus_note is not None and apparatus_note["kind"] == "note"
    assert goal_note is not None and goal_note["key"].startswith("note:goal:")



def test_concurrent_get_tool_registry_never_returns_empty_tools(monkeypatch):
    """Concurrent cold-boot calls to get_tool_registry() must wait for registration."""
    import concurrent.futures
    from my_app.services import tool_registry as tr_mod

    monkeypatch.setattr(tr_mod, "_registry", None)
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as ex:
        results = list(ex.map(lambda _: len(tr_mod.get_tool_registry().get_openai_format(scope="resona")), range(6)))
    assert all(n >= 15 for n in results), results


def test_openai_stream_finish_reason_error_raises_instead_of_leaking_thinking(monkeypatch):
    """OpenRouter finish_reason='error' mid-reasoning must raise a connection error, never return thinking as answer."""
    from my_app.services import openai_style_stream as oss_mod

    class FakeResp:
        status_code = 200
        headers = {"Content-Type": "text/event-stream; charset=utf-8"}
        encoding = "utf-8"

        def iter_lines(self, decode_unicode=True):
            yield 'data: {"choices":[{"delta":{"reasoning":"**Analyzing** I am thinking..."}}]}'
            yield 'data: {"choices":[{"delta":{},"finish_reason":"error"}]}'
            yield "data: [DONE]"

        def close(self):
            pass

    monkeypatch.setattr(oss_mod.requests, "post", lambda *a, **k: FakeResp())
    monkeypatch.setitem(oss_mod._OPENAI_STYLE_PROVIDERS, "openrouter", lambda: ("https://example.invalid/v1/chat/completions", "k"))
    with pytest.raises(Exception, match="finish_reason='error'"):
        oss_mod.call_openai_style("openrouter", [{"role": "user", "content": "hi"}], "google/gemini-4-carbon")
