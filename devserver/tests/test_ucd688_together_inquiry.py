"""Regression and integration suite for UCD-688 — Together teaching-research (inquiry) profile.

Covers:
  1. Course.together_profile CRUD, validation, default ('workshop'), and exposure
     via /api/courses, /api/auth/me, /api/auth/active-course, and /api/auth/participant-login.
  2. Server-authoritative mode resolution (_resolve_resona_situation) across all
     three course profiles (workshop, inquiry, inquiry_switchable), participant
     sessions (blocking escalation and foreign course_id forgery), educator
     sessions (active course vs. own use), and live runtime_state updates.
  3. Prompt invariants: RESONA_INQUIRY_BLOCK orientation points, non-ghostwriting,
     adaptive address, [[INQUIRY: ...]] 4-field schema, anti-overfitting
     (B8 / UCD-648), and UCD-674 Option A alignment.
  4. Delivery filter compatibility (resona_question_filter): research questions
     containing 'oder'/'or' inside [[INQUIRY: ...]] survive intact while
     offered-choice prose questions outside cards are still stripped; open
     disjunction-free inquiry questions survive untouched.
  5. Entity deduplication (remember(kind='canvas_solution', content='Inquiry ...'))
     and sharpened `discarded` note cards (`note_kind == 'discarded'`) +
     productive multi-turn Journal-Replay on a real SQLite-backed inquiry course.
"""
from __future__ import annotations

import datetime as _dt
import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

_TMP_DB = Path(tempfile.mkdtemp(prefix="ucd688_inquiry_test_")) / "lab_test.db"
os.environ["AI4ARTSED_DB_PATH"] = str(_TMP_DB)

import pytest
from flask import Flask, jsonify, request

from my_app.lab import models as M
from my_app.lab import runtime_state
from my_app.lab.auth_service import hash_password
from my_app.lab.db import Base, SessionLocal, engine
from my_app.lab.place_codes import issue_code
from my_app.lab.terms import TERMS_VERSION
from my_app.routes import chat_routes
from my_app.routes.auth_routes import auth_bp
from my_app.routes.courses_routes import courses_bp
from my_app.services import (
    evidence_duty,
    resona_entities,
    resona_journal,
    resona_memory,
    resona_question_filter,
    tool_registry,
)


@pytest.fixture(autouse=True)
def clean_schema():
    SessionLocal.remove()
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    runtime_state.reload(reason="ucd688 test reset")
    yield
    SessionLocal.remove()


@pytest.fixture
def app():
    a = Flask(__name__)
    a.secret_key = "ucd688-test-secret"
    a.register_blueprint(auth_bp)
    a.register_blueprint(courses_bp)

    @a.route("/__test__/resona_prompt", methods=["POST"])
    def _resona_prompt():
        ctx = (request.get_json(silent=True) or {}).get("context") or {}
        prompt = chat_routes.build_system_prompt(ctx, language="de")
        situation = chat_routes._resolve_resona_situation(ctx)
        return jsonify({"prompt": prompt, "situation": situation})

    yield a
    SessionLocal.remove()


@pytest.fixture
def client(app):
    return app.test_client()


def _make_user(role, email="leader@example.org", password="secret12-of-the-test-suite"):
    db = SessionLocal()
    u = M.User(
        email=email,
        role=role,
        display_name="Leader",
        password_hash=hash_password(password),
        is_active=True,
    )
    db.add(u)
    db.commit()
    return u.id


def _make_course(name="Seminar A", together_profile="workshop", safety="youth", description=""):
    db = SessionLocal()
    c = M.Course(
        name=name,
        safety_level=safety,
        description=description,
        together_profile=together_profile,
        dates=[
            M.CourseDate(
                starts_at=_dt.datetime.now(_dt.timezone.utc) - _dt.timedelta(minutes=5),
                ends_at=_dt.datetime.now(_dt.timezone.utc) + _dt.timedelta(hours=2),
                state=M.CourseDateState.approved,
            )
        ],
    )
    db.add(c)
    db.commit()
    return c.id


def _add_educator(course_id, user_id):
    db = SessionLocal()
    db.add(M.CourseEducator(course_id=course_id, user_id=user_id, role_in_course=M.CourseRole.owner))
    db.commit()


def _add_place(course_id):
    db = SessionLocal()
    number = 1 + max(
        (m.place_number or 0 for m in db.query(M.CourseMembership).filter(
            M.CourseMembership.course_id == course_id)),
        default=0,
    )
    place = M.CourseMembership(course_id=course_id, place_number=number)
    db.add(place)
    db.flush()
    code = issue_code(db, place)
    db.commit()
    return code


def _csrf(client):
    r = client.get("/api/auth/csrf")
    assert r.status_code == 200
    return {"X-CSRF-Token": r.get_json()["csrf_token"]}


def _login_educator(client, email="leader@example.org", password="secret12-of-the-test-suite"):
    r = client.post(
        "/api/auth/login",
        json={"identifier": email, "password": password, "accept_terms": TERMS_VERSION, "language": "de"},
    )
    assert r.status_code == 200, r.get_json()
    return _csrf(client)


def _login_place(client, code):
    r = client.post("/api/auth/participant-login", json={"code": code})
    assert r.status_code == 200, r.get_json()
    return r.get_json()


def _ask_prompt(client, context):
    r = client.post("/__test__/resona_prompt", json={"context": context})
    assert r.status_code == 200
    return r.get_json()


# ---------------------------------------------------------------------------
# 1) Course CRUD, validation, and /api/auth/* propagation
# ---------------------------------------------------------------------------
def test_course_together_profile_crud_validation_and_auth_propagation(app, client):
    _make_user(M.Role.educator, email="docent@example.org")
    hdrs = _login_educator(client, "docent@example.org")

    # Default is workshop
    r = client.post("/api/courses", json={"title": "Basis-Werkstatt"}, headers=hdrs)
    assert r.status_code == 201
    c = r.get_json()["course"]
    assert c["together_profile"] == "workshop"
    cid = c["id"]

    # Invalid value rejected on create & patch
    bad_create = client.post(
        "/api/courses", json={"title": "Invalid", "together_profile": "consulting"}, headers=hdrs
    )
    assert bad_create.status_code == 400
    bad_patch = client.patch(
        f"/api/courses/{cid}", json={"together_profile": "admin_mode"}, headers=hdrs
    )
    assert bad_patch.status_code == 400

    # Switch to inquiry_switchable
    r_upd = client.patch(
        f"/api/courses/{cid}", json={"together_profile": "inquiry_switchable"}, headers=hdrs
    )
    assert r_upd.status_code == 200
    assert r_upd.get_json()["course"]["together_profile"] == "inquiry_switchable"

    # Choose active course -> /api/auth/active-course and /api/auth/me expose together_profile
    r_choose = client.post("/api/auth/active-course", json={"course_id": cid}, headers=hdrs)
    assert r_choose.status_code == 200
    assert r_choose.get_json()["course"]["together_profile"] == "inquiry_switchable"
    assert client.get("/api/auth/me").get_json()["course"]["together_profile"] == "inquiry_switchable"

    # Open course and verify participant login + /api/auth/me carry together_profile
    db = SessionLocal()
    db.add(
        M.CourseDate(
            course_id=cid,
            starts_at=_dt.datetime.now(_dt.timezone.utc) - _dt.timedelta(minutes=5),
            ends_at=_dt.datetime.now(_dt.timezone.utc) + _dt.timedelta(hours=2),
            state=M.CourseDateState.approved,
        )
    )
    db.commit()
    code = _add_place(cid)

    place_client = app.test_client()
    login_data = _login_place(place_client, code)
    assert login_data["course"]["together_profile"] == "inquiry_switchable"
    assert place_client.get("/api/auth/me").get_json()["course"]["together_profile"] == "inquiry_switchable"

    # Live course update propagates immediately via runtime_state to the place's /api/auth/me
    r_fix = client.patch(f"/api/courses/{cid}", json={"together_profile": "inquiry"}, headers=hdrs)
    assert r_fix.status_code == 200
    assert place_client.get("/api/auth/me").get_json()["course"]["together_profile"] == "inquiry"


# ---------------------------------------------------------------------------
# 2) Server-authoritative mode resolution across all three profiles
# ---------------------------------------------------------------------------
def test_participant_in_workshop_course_cannot_escalate_to_inquiry_or_consulting(client):
    cid = _make_course(name="Werkstatt-Kurs", together_profile="workshop")
    other_inquiry = _make_course(name="Fremder Forschungskurs", together_profile="inquiry")
    _login_place(client, _add_place(cid))

    for attempt in ("", "inquiry", "consulting", "nachklapp"):
        res = _ask_prompt(
            client,
            {"resona_mode": True, "resona_situation": attempt, "course_id": other_inquiry},
        )
        assert res["situation"] == "workshop"
        assert "GIVEN MODE: workshop." in res["prompt"]
        assert "THE WORKSHOP SITUATION" in res["prompt"]
        assert "THE INQUIRY SITUATION" not in res["prompt"]
        assert "THE PLANNING SITUATION" not in res["prompt"]
        assert "Fremder Forschungskurs" not in res["prompt"]


def test_participant_in_fixed_inquiry_course_is_locked_to_inquiry(client):
    cid = _make_course(name="Forschungskurs Fest", together_profile="inquiry")
    _login_place(client, _add_place(cid))

    for attempt in ("", "workshop", "consulting", "nachklapp"):
        res = _ask_prompt(client, {"resona_mode": True, "resona_situation": attempt})
        assert res["situation"] == "inquiry"
        assert "GIVEN MODE: inquiry." in res["prompt"]
        assert "THE INQUIRY SITUATION" in res["prompt"]
        assert "THE WORKSHOP SITUATION" not in res["prompt"]
        assert "THE PLANNING SITUATION" not in res["prompt"]
        assert "Together profile: inquiry (fixed)." in res["prompt"]


def test_participant_in_switchable_inquiry_course_can_toggle_but_never_escalate(client):
    cid = _make_course(name="Forschungskurs Umschaltbar", together_profile="inquiry_switchable")
    _login_place(client, _add_place(cid))

    # Default when silent -> inquiry
    res_default = _ask_prompt(client, {"resona_mode": True})
    assert res_default["situation"] == "inquiry"
    assert "THE INQUIRY SITUATION" in res_default["prompt"]
    assert "Together profile: inquiry (switchable with workshop)." in res_default["prompt"]

    # Explicit switch to workshop -> allowed
    res_ws = _ask_prompt(client, {"resona_mode": True, "resona_situation": "workshop"})
    assert res_ws["situation"] == "workshop"
    assert "THE WORKSHOP SITUATION" in res_ws["prompt"]

    # Explicit switch back to inquiry -> allowed
    res_inq = _ask_prompt(client, {"resona_mode": True, "resona_situation": "inquiry"})
    assert res_inq["situation"] == "inquiry"
    assert "THE INQUIRY SITUATION" in res_inq["prompt"]

    # Attempted escalation to consulting or nachklapp -> clamped to inquiry
    for forbidden in ("consulting", "nachklapp"):
        res_clamped = _ask_prompt(client, {"resona_mode": True, "resona_situation": forbidden})
        assert res_clamped["situation"] == "inquiry"
        assert "THE PLANNING SITUATION" not in res_clamped["prompt"]


def test_educator_mirrors_active_course_profile_and_keeps_consulting_without_course(client):
    uid = _make_user(M.Role.educator, email="prof@example.org")
    cid_inq = _make_course(name="Seminar Forschung", together_profile="inquiry")
    cid_sw = _make_course(name="Seminar Hybrid", together_profile="inquiry_switchable")
    _add_educator(cid_inq, uid)
    _add_educator(cid_sw, uid)
    _login_educator(client, "prof@example.org")

    # Without active course -> consulting
    res_own = _ask_prompt(client, {"resona_mode": True})
    assert res_own["situation"] == "consulting"
    assert "THE PLANNING SITUATION" in res_own["prompt"]

    # With active fixed-inquiry course -> inquiry (and educator can debrief in nachklapp)
    res_inq = _ask_prompt(client, {"resona_mode": True, "course_id": cid_inq})
    assert res_inq["situation"] == "inquiry"
    assert "THE INQUIRY SITUATION" in res_inq["prompt"]

    res_nk = _ask_prompt(client, {"resona_mode": True, "course_id": cid_inq, "resona_situation": "nachklapp"})
    assert res_nk["situation"] == "nachklapp"
    assert "THE NACHKLAPP SITUATION" in res_nk["prompt"]

    # With switchable course -> workshop or inquiry
    res_sw_ws = _ask_prompt(client, {"resona_mode": True, "course_id": cid_sw, "resona_situation": "workshop"})
    assert res_sw_ws["situation"] == "workshop"


# ---------------------------------------------------------------------------
# 3) Prompt invariants, anti-overfitting (B8/UCD-648), and UCD-674 Option A
# ---------------------------------------------------------------------------
def test_inquiry_prompt_is_domain_open_non_overfitted_and_structured():
    block = chat_routes.RESONA_INQUIRY_BLOCK
    tail = chat_routes.RESONA_TAIL

    assert block.startswith("THE INQUIRY SITUATION")
    for point in ("Beginning:", "Object:", "State of research:", "Surprise:",
                  "Research question:", "Literature:", "Writing:"):
        assert f"- {point}" in block
    assert "[[INQUIRY: Title]]" in block
    assert "Ausgangsbeobachtung:" in block
    assert "Zentrale Forschungsfrage:" in block
    assert "Untersuchungsanlage:" in block
    assert "Zielformat:" in block
    assert "[[/INQUIRY]]" in block
    assert "remember(kind='discarded'" in block
    assert "never assume a fixed group size such as a tandem without signal" in block
    assert "in consulting, inquiry, and nachklapp modes, 1 to 3 clear paragraphs" in tail

    # A loose idea is a sufficient beginning; no material, finished question or
    # request for sources is a condition for orientation or for literature.
    assert "a loose thematic idea, an early question from the field or from the course" in block
    assert "consulting library or web sources only when" not in block

    # After two rounds of test dialogues (2026-12-18): the readings of an object
    # follow from the matter, a question asks for a fact only the participants
    # have, and one wording is given when one is asked for.
    assert "a work, a practice, a technical process, or an attribution" not in block
    assert "the first orientation ends without a question" in block
    assert "Together asks when it lacks a fact that only the participants have" in block
    assert "Asked for one wording to take over, give the one that fits" in block
    assert "say so where the first such work is named in a conversation" in block
    assert "well researched" in block and "analogous cases" in block
    # Both holdings are named, and an empty search is no statement on research.
    assert "lookup_knowledge" in block and "'project-zotero'" in block
    assert "an empty search leaves open what exists elsewhere" in block
    assert "Bring in one work, at most two per reply" in block
    assert "only record and abstract are known" in block
    # Together itself never acts pedagogically, in any mode.
    assert "Together itself never acts pedagogically" in chat_routes.RESONA_CORE_PROMPT

    # Anti-overfitting & UCD-674 Option A boundaries (no hardcoded seminar / ABR / Dispositiv labels)
    for forbidden in (
        "MA Kunstpädagogik",
        "Masterstudierende der Kunstpädagogik",
        "Lehrforschungsseminar",
        "Doppelstunde",
        "Jörissen",
        "Colombo",
        "Art-Based Research",
        "Dispositiv",
    ):
        assert forbidden not in block, f"Unexpected hardcoded term in RESONA_INQUIRY_BLOCK: {forbidden}"


# ---------------------------------------------------------------------------
# 4) Question-filter compatibility with [[INQUIRY: ...]] and Step-1 prompts
# ---------------------------------------------------------------------------
def test_question_filter_preserves_inquiry_card_question_with_oder_while_cutting_prose_choice():
    reply = (
        "Die Beobachtung am Bildvergleich zeigt eine systematische Glättung der Textur [own].\n\n"
        "[[INQUIRY: Texturglättung im Modellvergleich]]\n"
        "Ausgangsbeobachtung: Drei Serien aus den Kurs-Favoriten ersetzen raue Materialspuren durch gleichförmige Oberflächen.\n"
        "Zentrale Forschungsfrage: Unter welchen Prompt-Bedingungen bleiben analoge oder brüchige Bildspuren im Diffusionsprozess erhalten?\n"
        "Untersuchungsanlage: Kontrollierter Bild-Text-Abgleich über zwei Modelle bei konstantem Seed und Gegenprobe mit eigener Zeichnung.\n"
        "Zielformat: Kommentierte Bildtafel mit Methodenreflexion.\n"
        "[[/INQUIRY]]\n\n"
        "Möchtet ihr zuerst die Bildtafel oder lieber ein Poster anlegen?"
    )
    delivered, removed = resona_question_filter.filter_reply(reply)
    assert removed == 1
    assert "Möchtet ihr zuerst" not in delivered
    assert "[[INQUIRY: Texturglättung im Modellvergleich]]" in delivered
    assert "analoge oder brüchige Bildspuren" in delivered
    assert "[[/INQUIRY]]" in delivered


@pytest.mark.parametrize("open_q", [
    "Welche konkrete Beobachtung aus den Kurs-Favoriten bildet den Ausgangspunkt dieser Fragestellung?",
    "Welches Störmoment in den eigenen Artefakten löst das Untersuchungsinteresse aus?",
    "What concrete observation from the material on the table anchors this inquiry?",
])
def test_disjunction_free_inquiry_step1_questions_survive_filter(open_q):
    assert not resona_question_filter.is_offered_choice(open_q)
    delivered, removed = resona_question_filter.filter_reply(open_q)
    assert removed == 0
    assert delivered == open_q


# ---------------------------------------------------------------------------
# 5) Entities deduplication, discarded sharpening, and productive Journal-Replay
# ---------------------------------------------------------------------------
def test_inquiry_canvas_solution_mirror_deduplicates_and_discarded_carries_note_kind():
    mirror_en = resona_entities._build(
        "remember",
        {"kind": "canvas_solution", "content": 'Inquiry "Textur" - observation: ...; question: ...'},
        "saved",
        language="de",
    )
    mirror_de = resona_entities._build(
        "remember",
        {"kind": "canvas_solution", "content": 'Forschungsentwurf "Textur" - ...'},
        "saved",
        language="de",
    )
    discarded = resona_entities._build(
        "remember",
        {
            "kind": "discarded",
            "content": "Rejected: Automatisches Exposé-Ausformulieren — Reason: Eigene begriffliche Positionierung bleibt Aufgabe der Forschenden.",
        },
        "saved",
        language="de",
    )
    assert mirror_en is None
    assert mirror_de is None
    assert discarded is not None
    assert discarded["kind"] == "note"
    assert discarded["note_kind"] == "discarded"
    assert discarded["key"].startswith("note:discarded:")

    # Tool registry schema explicitly demands both rejected option and reason
    reg = tool_registry.get_tool_registry()
    remember_tool = next(
        t for t in reg.get_openai_format(scope="resona") if t["function"]["name"] == "remember"
    )
    kind_desc = remember_tool["function"]["parameters"]["properties"]["kind"]["description"]
    assert "BOTH the rejected suggestion AND the substantive" in kind_desc


def test_productive_inquiry_turn_journal_replay_persists_card_and_discarded_reason(
    app, tmp_path, monkeypatch
):
    """Multi-turn replay on a real SQLite inquiry course place session:
      Turn 1 executes remember(kind='discarded', ...) + emits [[INQUIRY: ...]],
      persisting both in resona_journal and exposing the discarded reason in Turn 2's prompt.
    """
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

    cid = _make_course(name="Lehr-Forschung Studio", together_profile="inquiry")
    code = _add_place(cid)
    device = "eeeeeeee-1111-2222-3333-444444444444_2026-12-07"
    jid = resona_journal.ensure(device)["journal_id"]

    turn1_reply = (
        "Der abgelehnte Vergleich über bloße Stil-Prompts bleibt im Werkstattjournal vermerkt [own]. "
        "Der geklärte Forschungsentwurf liegt als eigene Karte auf der Bühne [own].\n\n"
        "[[INQUIRY: Apparat-Rekonstruktion an Kurs-Favoriten]]\n"
        "Ausgangsbeobachtung: Drei geteilte Kurs-Favoriten zeigen identische Bildkompositionen trotz widersprüchlicher Textvorgaben.\n"
        "Zentrale Forschungsfrage: Welche semantischen oder kompositorischen Muster stabilisiert das Modell gegen abweichende Vorgaben?\n"
        "Untersuchungsanlage: Systematische Variation einzelner Begriffselemente bei konstantem Seed und Abgleich mit eigenen Skizzen.\n"
        "Zielformat: Kommentiertes Forschungsportfolio.\n"
        "[[/INQUIRY]]"
    )

    call_count = {"n": 0}
    captured_prompts = []

    def fake_stream(*args, **kwargs):
        msgs = kwargs.get("messages") or (args[0] if args else [])
        sys_msg = next((m.get("content", "") for m in msgs if isinstance(m, dict) and m.get("role") == "system"), "")
        captured_prompts.append(sys_msg)
        call_count["n"] += 1
        if call_count["n"] == 1:
            yield (
                "result",
                {
                    "content": "",
                    "thinking": None,
                    "tool_calls": [
                        {
                            "id": "tc_disc_1",
                            "type": "function",
                            "function": {
                                "name": "remember",
                                "arguments": (
                                    '{"kind": "discarded", '
                                    '"content": "Verworfen: Reiner Stil-Prompt-Vergleich — '
                                    'Grund: Verdeckt die zugrundeliegende Bild-Text-Kopplung."}'
                                ),
                            },
                        },
                        {
                            "id": "tc_inq_1",
                            "type": "function",
                            "function": {
                                "name": "remember",
                                "arguments": (
                                    '{"kind": "canvas_solution", '
                                    '"content": "Inquiry \\"Apparat-Rekonstruktion\\" - observation: Drei Favoriten"}'
                                ),
                            },
                        },
                    ],
                },
            )
            return
        yield ("token", "Der geklärte Forschungsentwurf liegt auf der Bühne. ")
        yield ("result", {"content": turn1_reply, "thinking": None, "tool_calls": None})

    monkeypatch.setattr(chat_routes, "call_chat_helper_stream", fake_stream)

    with app.test_client() as c:
        _login_place(c, code)
        with c.session_transaction() as sess:
            sess_copy = dict(sess)
        with app.test_request_context("/api/chat/stream", method="POST"):
            from flask import session as flask_session
            flask_session.update(sess_copy)
            evs = list(
                chat_routes._chat_events(
                    {
                        "message": "Wir haben drei Kurs-Favoriten auf der Bühne und verwerfen den reinen Stil-Vergleich.",
                        "context": {
                            "resona_mode": True,
                            "language": "de",
                            "device_id": device,
                            "journal_id": jid,
                        },
                    },
                    level="youth",
                )
            )

        done_ev = next(e for e in evs if e.get("type") == "done")
        assert "[[INQUIRY: Apparat-Rekonstruktion an Kurs-Favoriten]]" in done_ev["reply"]
        assert "semantischen oder kompositorischen Muster" in done_ev["reply"]

        # Worked entities include the discarded note card (with note_kind='discarded'), NOT a duplicate Inquiry note card
        worked = done_ev.get("worked_entities") or []
        discarded_cards = [w for w in worked if w.get("kind") == "note" and w.get("note_kind") == "discarded"]
        assert len(discarded_cards) == 1
        assert "Reiner Stil-Prompt-Vergleich" in discarded_cards[0]["detail"]
        assert not any("Apparat-Rekonstruktion" in (w.get("detail") or "") for w in worked)

        # Turn 1 system prompt actually ran in inquiry mode
        assert "GIVEN MODE: inquiry." in captured_prompts[0]
        assert "THE INQUIRY SITUATION" in captured_prompts[0]

        # Journal persisted both the memory(discarded) event and the full [[INQUIRY:...]] dialog turn
        events = resona_journal.read_events(jid)["events"]
        mem_events = [e for e in events if e.get("type") == "memory"]
        assert any(
            e["payload"].get("kind") == "discarded"
            and "Bild-Text-Kopplung" in e["payload"].get("content", "")
            for e in mem_events
        )
        dialog_assistant = [
            e for e in events if e.get("type") == "dialog" and e["payload"].get("role") == "assistant"
        ]
        assert len(dialog_assistant) == 1
        assert "[[INQUIRY: Apparat-Rekonstruktion an Kurs-Favoriten]]" in dialog_assistant[0]["payload"]["content"]

        # Turn 2 system prompt injects the discarded option + reason via memory digest
        with app.test_request_context("/api/chat/stream", method="POST"):
            from flask import session as flask_session
            flask_session.update(sess_copy)
            # As a turn's context reaches it: with whose notes the turn reads.
            turn2_prompt = chat_routes.build_system_prompt(
                chat_routes._with_notes_owner(
                    {"resona_mode": True, "device_id": device, "journal_id": jid}),
                language="de",
                level="youth",
            )
        assert "Options discarded (with reasons)" in turn2_prompt
        assert "Reiner Stil-Prompt-Vergleich" in turn2_prompt
        assert "Bild-Text-Kopplung" in turn2_prompt
