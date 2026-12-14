#!/usr/bin/env python3
"""What a room worked out gets a card, and the card says where it came from.

The entities a room works out are represented on the canvas (not only the
produced media), if need be only as memory anchors.

Five kinds. The library passage may lie on the surface because the library holds
knowledge it has PROCESSED and never the original text; an
external page carries its link and none of its body, which is the same reason
read the other way round. A teaching scenario of the use reports comes whole,
because no page of the platform shows the scenarios (2026-11-15).

Run:  python3 -m pytest devserver/tests/test_resona_entities.py -q
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pytest
from flask import Flask

from my_app.routes import chat_routes
from my_app.services import resona_entities as re_
from my_app.services.canvas_graph_authoring import RESONA_CANVAS_CONFIGS
from my_app.services.tool_registry import get_tool_registry


# The turn is under test here, not what it checks.
pytestmark = pytest.mark.usefixtures("chat_checks_pass")

CFG = sorted(RESONA_CANVAS_CONFIGS)[0]

GRAPH = {
    "nodes": [
        {"id": "i", "type": "input", "promptText": "ein Haus"},
        {"id": "g", "type": "generation", "configId": CFG},
    ],
    "connections": [{"sourceId": "i", "targetId": "g"}],
}


@pytest.fixture
def app_ctx():
    app = Flask(__name__)
    with app.test_request_context("/api/chat", json={}):
        yield


# --- The kept strategy -------------------------------------------------------

def test_a_kept_strategy_becomes_a_card():
    """The strongest case: a strategy the group keeps is meant to outlive the
    conversation, and the board showed nothing for it at all."""
    result = get_tool_registry().execute("canvas_graph_library", {
        "action": "save",
        "title": "Verniedlichung: Zufallsmotiv durch Harmonisierungs-Linse",
        "description": "für den Einstieg",
        "application_type": "verwandlung",
        "memo": "die Linse macht aus jedem Motiv etwas Freundliches",
        "graph": GRAPH,
    })
    assert result.startswith("Kept strategy"), result
    card = re_.from_tool_call("canvas_graph_library", {}, result)
    assert card is not None
    assert card["kind"] == "apparatus"
    assert card["name"] == "Verniedlichung: Zufallsmotiv durch Harmonisierungs-Linse"
    assert card["detail"] == "die Linse macht aus jedem Motiv etwas Freundliches"
    assert any(f.startswith("cw_") and "v1" in f for f in card["facts"]), card["facts"]
    assert "verwandlung" in card["facts"]
    assert any("input" in f and "generation" in f for f in card["facts"]), card["facts"]


def test_the_strategy_is_handed_over_once():
    get_tool_registry().execute("canvas_graph_library", {
        "action": "save", "title": "Einmal", "graph": GRAPH})
    assert re_.from_tool_call("canvas_graph_library", {}, "ok") is not None
    assert re_.from_tool_call("canvas_graph_library", {}, "ok") is None


def test_listing_the_repertoire_lays_nothing_down():
    """Reading the shelf is not working something out."""
    get_tool_registry().execute("canvas_graph_library", {"action": "list"})
    assert re_.from_tool_call("canvas_graph_library", {}, "Strategies (0)") is None


# --- The note ----------------------------------------------------------------

def test_a_note_becomes_a_card():
    card = re_.from_tool_call("remember", {
        "kind": "Beobachtung",
        "content": "Die Gruppe arbeitet lieber mit Klang als mit Bild.",
    }, "noted")
    assert card["kind"] == "note"
    assert card["name"] == "Beobachtung"
    assert card["detail"] == "Die Gruppe arbeitet lieber mit Klang als mit Bild."


def test_a_note_without_words_is_no_card():
    assert re_.from_tool_call("remember", {"kind": "Beobachtung", "content": "  "}, "x") is None


# --- The library passage -----------------------------------------------------

@pytest.fixture
def a_document(monkeypatch):
    monkeypatch.setattr(re_, "_build", re_._build)  # keep the name bound for clarity
    from my_app.services import knowledge_library as kl
    monkeypatch.setattr(kl, "doc_card", lambda doc_id: {
        "doc_id": doc_id,
        "title": "AI competency framework for students",
        "authors": "UNESCO",
        "year": 2024,
        "lizenz": "CC BY-SA 3.0 IGO",
        "url": "https://unesdoc.unesco.org/ark:/48223/pf0000391105",
    } if doc_id == "unesco_ai_students" else None)


def test_a_library_passage_becomes_a_card(a_document):
    passage = "TITLE: AI competency framework\n\nDie Rahmung unterscheidet vier Stufen. " * 40
    card = re_.from_tool_call("read_knowledge",
                              {"doc_id": "unesco_ai_students"}, passage)
    assert card["kind"] == "document"
    assert card["name"] == "AI competency framework for students"
    assert card["key"] == "doc:unesco_ai_students"
    assert card["detail"], "the passage that was read stands on the back"
    assert len(card["detail"]) <= re_.EXCERPT_CHARS
    assert "UNESCO · 2024" in card["facts"]
    assert "CC BY-SA 3.0 IGO" not in card["facts"], "the licence field is the operator's record"
    assert any(f.startswith("https://unesdoc") for f in card["facts"])


def test_a_document_card_carries_the_address_under_its_title(monkeypatch):
    from my_app.services import knowledge_library as kl
    monkeypatch.setattr(kl, "doc_card", lambda doc_id: {
        "doc_id": doc_id, "title": "Curious Encounters with AI", "authors": "Yen-Ju Lin",
        "year": 2025, "url": "", "quelle": "Visual Arts Research",
        "link": "https://doi.org/10.5406/21518009.51.1.14",
    })
    card = re_.from_tool_call("read_knowledge", {"doc_id": "lin-2025"}, "Body.")
    assert card["link"] == "https://doi.org/10.5406/21518009.51.1.14"


def test_a_document_the_library_does_not_know_still_gets_its_name(a_document):
    card = re_.from_tool_call("read_knowledge", {"doc_id": "kein_dokument"}, "…")
    assert card["name"] == "kein_dokument"
    assert card["facts"] == []
    assert card["link"] == "", "sent empty, so a re-read clears an address"


def test_two_sections_of_one_document_deduplicate_to_one_work_card(a_document):
    raw = (
        "AI competency framework for students — UNESCO (2024)\n"
        "https://unesdoc.unesco.org/ark:/48223/pf0000391105\n"
        "[Betreiber-Hinweis: Referenzrahmen]\n\n"
        "[§ 2.1 Ethik — chunk 796]\n"
        "Die Rahmung unterscheidet vier Stufen kritischer Reflexion."
    )
    a = re_.from_tool_call("read_knowledge",
                           {"doc_id": "unesco_ai_students", "section": "Ethik"}, raw)
    b = re_.from_tool_call("read_knowledge",
                           {"doc_id": "unesco_ai_students", "section": "Didaktik"}, "…")
    assert a["key"] == "doc:unesco_ai_students"
    assert b["key"] == "doc:unesco_ai_students"
    assert "chunk 796" not in a["detail"]
    assert "Betreiber-Hinweis" not in a["detail"]
    assert a["detail"].startswith("Die Rahmung unterscheidet vier Stufen")


# --- The page ----------------------------------------------------------------

PAGE = (
    "PAGE: Kunst und Künstliche Intelligenz — Tagung\n"
    "URL: https://example.org/tagung\n"
    "LICENCE: all rights reserved\n\n"
    "Der ganze Text der Seite, den niemand hierher kopiert."
)


def test_a_page_becomes_a_card_of_its_link():
    card = re_.from_tool_call("read_webpage", {"url": "https://example.org/tagung"}, PAGE)
    assert card["kind"] == "page"
    assert card["name"] == "Kunst und Künstliche Intelligenz — Tagung"
    assert card["facts"] == ["https://example.org/tagung"]


def test_the_page_text_stays_on_the_page():
    """Someone else wrote it. The card is a way back to it, not a copy of it."""
    card = re_.from_tool_call("read_webpage", {"url": "https://example.org/tagung"}, PAGE)
    assert card["detail"] == ""
    assert "niemand hierher kopiert" not in str(card)


def test_a_page_read_that_says_nothing_useful_falls_back_to_the_url():
    card = re_.from_tool_call("read_webpage", {"url": "https://example.org/x"}, "")
    assert card["name"] == "https://example.org/x"


# --- Everything else ---------------------------------------------------------

# --- The teaching scenario ---------------------------------------------------

def test_an_opened_scenario_becomes_a_card_with_its_whole_wording():
    """No page of the platform shows the teaching scenarios: the card is the
    one place the educator can read the scenario a proposal rests on, so its
    back carries all of it, unclipped, one part per paragraph. The report's
    uncertainty stays off the card: it speaks in the first person of the
    report's author, whom nobody at the board can name. The instrument is
    named in the conversation's language; the source travels as data."""
    from my_app.services import platform_items as pi
    rec, scen = pi.scenario_by_id("07/S4")
    card = re_.from_tool_call("read_scenario", {"id": "07/S4"}, "what the tool said")
    assert card["kind"] == "scenario"
    assert card["key"] == "scenario:07/S4"
    assert card["name"] == scen["title"]
    parts = ("setting", "text", "sequence", "subject_link")
    for key in parts:
        assert " ".join(scen[key].split()) in card["detail"], key
    assert len(card["detail"].split("\n\n")) == sum(1 for k in parts if scen.get(k))
    assert "Sequence: " in card["detail"] and "Subject link: " in card["detail"]
    assert scen.get("uncertainty")
    assert " ".join(scen["uncertainty"].split()) not in card["detail"]
    assert "Uncertainty" not in card["detail"]
    assert len(card["detail"]) > 700
    names = (pi.item_for_route(rec["route"]) or {}).get("names") or {}
    en = names.get("en") or rec["name"]
    assert card["facts"] == [f"{en} ({rec['route']})"]
    assert card["source"] == {"version": str(pi.USE_REPORTS.get("version")),
                              "scenario": "07/S4"}
    de = re_.from_tool_call("read_scenario", {"id": "07/S4"}, "", language="de")
    assert de["facts"] == [f"{names.get('de') or en} ({rec['route']})"]


def test_every_spelling_of_one_scenario_is_one_card():
    keys = {re_.from_tool_call("read_scenario", {"id": raw}, "")["key"]
            for raw in ("07/S1", "7 S1", "07-s1", " 7/1 ")}
    assert keys == {"scenario:07/S1"}


def test_a_scenario_that_is_not_there_is_no_card():
    for raw in ("07/S99", "99/S1", "nope", "", None, 7):
        assert re_.from_tool_call("read_scenario", {"id": raw}, "x") is None, raw


def test_a_tool_that_worked_nothing_out_lays_nothing_down():
    for name in ("lookup_knowledge", "search_websites", "generate_media",
                 "run_canvas_graph", "view_run", "recall"):
        assert re_.from_tool_call(name, {"query": "x"}, "some result") is None, name


def test_a_card_that_cannot_be_written_never_breaks_the_turn(monkeypatch):
    def boom(*a, **k):
        raise RuntimeError("no")
    monkeypatch.setattr(re_, "_build", boom)
    assert re_.from_tool_call("remember", {"content": "x"}, "ok") is None


# --- The way to the board ----------------------------------------------------

def _rounds(*plans):
    state = {"i": 0}

    def helper(**kwargs):
        plan = plans[min(state["i"], len(plans) - 1)]
        state["i"] += 1
        toks, end = plan
        for t in toks:
            yield ("token", t)
        yield ("result", end)

    return helper


def _answer(content, tool_calls=None):
    return {"content": content, "thinking": None, "tool_calls": tool_calls,
            "model_used": "stand-in/one"}


import json

KEEP_CALL = [{
    "id": "call_1", "type": "function",
    "function": {"name": "canvas_graph_library",
                 "arguments": json.dumps({"action": "save", "title": "Zwei Wege",
                                          "memo": "hat im Kurs getragen",
                                          "graph": GRAPH})},
}]


def test_the_card_goes_out_before_the_closing_sentence(app_ctx, monkeypatch):
    monkeypatch.setattr(chat_routes, "call_chat_helper_stream", _rounds(
        ([], _answer("", KEEP_CALL)),
        (["Aufbewahrt."], _answer("Aufbewahrt.")),
    ))
    evs = list(chat_routes._chat_events({
        "message": "heb das auf",
        "context": {"resona_mode": True, "language": "de", "device_id": "test-device"},
    }))
    kinds = [e["type"] for e in evs]
    assert "entity" in kinds, kinds
    assert kinds.index("entity") < kinds.index("done"), kinds
    card = [e["entity"] for e in evs if e["type"] == "entity"][0]
    assert card["name"] == "Zwei Wege"
    assert card["detail"] == "hat im Kurs getragen"
    # And again in the closing payload: the blocking mouth reads nothing else.
    assert evs[-1]["worked_entities"] == [card]


SCENARIO_CALL = [{
    "id": "call_s", "type": "function",
    "function": {"name": "read_scenario", "arguments": json.dumps({"id": "07/S1"})},
}]


def test_a_scenario_referenced_on_together_lays_its_card(app_ctx, monkeypatch):
    reply = "Dazu passt Szenario 07/S1 in der Stereotypen-Analyse."
    monkeypatch.setattr(chat_routes, "call_chat_helper_stream", _rounds(
        ([], _answer("", SCENARIO_CALL)),
        ([reply], _answer(reply)),
    ))
    evs = list(chat_routes._chat_events({
        "message": "welches Szenario passt?",
        "context": {"resona_mode": True, "language": "de", "device_id": "test-device"},
    }))
    cards = [e["entity"] for e in evs if e["type"] == "entity"]
    assert [c["key"] for c in cards] == ["scenario:07/S1"], cards
    assert evs[-1]["worked_entities"] == cards


def test_discarded_readings_stay_hidden_on_together(app_ctx, monkeypatch):
    reply = "Hier genuegt zunaechst eine offene Materialsammlung an den Gruppentischen."
    monkeypatch.setattr(chat_routes, "call_chat_helper_stream", _rounds(
        ([], _answer("", SCENARIO_CALL)),
        ([reply], _answer(reply)),
    ))
    evs = list(chat_routes._chat_events({
        "message": "wie starten wir offen?",
        "context": {"resona_mode": True, "language": "de", "device_id": "test-device"},
    }))
    assert not [e for e in evs if e["type"] == "entity"]
    assert evs[-1]["worked_entities"] == []


def test_help_reads_the_same_scenario_and_lays_nothing_down(app_ctx, monkeypatch):
    """Help reads the scenarios too, and has no board: no card, and no
    sentence telling the model there is one."""
    seen = {}

    def execute_spy(name, args, **kw):
        out = real_execute(name, args, **kw)
        seen[name] = out
        return out

    registry = get_tool_registry()
    real_execute = registry.execute
    monkeypatch.setattr(registry, "execute", execute_spy)
    monkeypatch.setattr(chat_routes, "call_chat_helper_stream", _rounds(
        ([], _answer("", SCENARIO_CALL)),
        (["Gelesen."], _answer("Gelesen.")),
    ))
    evs = list(chat_routes._chat_events({
        "message": "welches Szenario passt?",
        "context": {"language": "de"},
    }))
    assert "read_scenario" in seen, list(seen)
    assert "on the board" not in seen["read_scenario"]
    assert not [e for e in evs if e["type"] == "entity"]
    assert not evs[-1].get("worked_entities")


def test_library_passage_over_700_chars_and_paragraph_breaks_stay_unclipped(a_document):
    long_sec = (
        "TITLE: AI competency framework\n\n"
        "First paragraph explaining artistic problems beyond 700 characters: " + ("conceptual challenge " * 25).strip()
        + "\n\nSecond paragraph with *italic* terms and graded approaches (mastering, exploring, ignoring, exposing, problematising)."
    )
    card = re_.from_tool_call("read_knowledge", {"doc_id": "unesco_ai_students"}, long_sec)
    assert len(card["detail"]) > 700
    assert "\n\nSecond paragraph" in card["detail"]
    assert card["detail"].endswith("problematising).")


def test_merge_reading_combines_distinct_sections_without_dropping_second(a_document):
    a = re_.from_tool_call("read_knowledge", {"doc_id": "unesco_ai_students"}, "Abschnitt A zur Theorie.")
    b = re_.from_tool_call("read_knowledge", {"doc_id": "unesco_ai_students"}, "Abschnitt B zur Methodik.")
    merged = re_.merge_reading(a, b)
    assert "Abschnitt A zur Theorie." in merged["detail"]
    assert "Abschnitt B zur Methodik." in merged["detail"]


def test_published_library_dossier_route_returns_full_summary_and_hides_operator_fields():
    from my_app.routes.resona_routes import resona_bp
    from my_app.services import knowledge_library as kl
    app = Flask(__name__)
    app.register_blueprint(resona_bp)
    client = app.test_client()

    assert client.get("/api/resona/library/nonexistent-doc-9999").status_code == 404
    assert client.get("/api/resona/library/..%2Fsecret").status_code == 404

    doc_id = "jalhed-and-rylander-2026-world-3-revisited-artistic-research-in-the-age-of-de"
    if kl.doc_card(doc_id) is not None:
        resp = client.get(f"/api/resona/library/{doc_id}")
        assert resp.status_code == 200
        body = resp.get_json()
        assert body["doc_id"] == doc_id
        assert len(body["profile"]) > 1500
        assert len(body["sections"]) >= 7
        assert any("exposing and problematising" in s["body"] for s in body["sections"])
        assert all(s["heading"].upper() != "LITERATUR" for s in body["sections"])
        assert len(body["glossary"]) >= 10
        assert "doi.org/10.1057" in body["quelle"]
        assert body["summary_lang"] == "en"
        for forbidden in ("lizenz", "hinweis", "owner_key", "source_path", "checks", "review", "status_reason"):
            assert forbidden not in body


def test_courtesy_translation_persists_in_library_and_reuses_without_second_inference(monkeypatch, tmp_path):
    import re as _re
    import config
    import my_app.routes.chat_routes as chat_routes
    from my_app.routes.resona_routes import resona_bp
    from my_app.services import knowledge_library as kl
    from my_app.services import library_courtesy_translation as lct
    from my_app.services import safety_gate

    tier_o = tmp_path / "knowledge_library"
    tier_o.mkdir(parents=True, exist_ok=True)
    monkeypatch.setattr(config, "KNOWLEDGE_TIER_O_DIR", tier_o, raising=False)
    monkeypatch.setattr("my_app.routes.resona_routes.resolve_safety_level", lambda: "research")

    synthetic_dossier = {
        "doc_id": "synthetic-paper-2026",
        "title": "Artistic Research and Generative Systems",
        "authors": "A. Author, B. Researcher",
        "year": "2026",
        "quelle": "Journal of Aesthetic Inquiry, https://doi.org/10.1000/jai.2026.1",
        "url": "https://doi.org/10.1000/jai.2026.1",
        "summary_lang": "en",
        "profile": "- Position paper distinguishing *artistic problems* from automated outputs.",
        "sections": [
            {
                "heading": "1. Conceptual Framing (p. 3)",
                "body": "The authors examine how studio experiments expose model assumptions.",
            },
            {
                "heading": "2. Workshop Observations (pp. 7-9)",
                "body": "Groups compare unexpected visual drifts across three iterations.",
            },
        ],
        "glossary": [
            {"term": "Artistic problem", "definition": "An open inquiry negotiated through *material* practice."},
        ],
    }

    orig_published = kl.published_dossier

    def fake_published(doc_id, target_lang=None, *, safety_level=None):
        if doc_id != "synthetic-paper-2026":
            return orig_published(doc_id, target_lang=target_lang, safety_level=safety_level)
        out = dict(synthetic_dossier)
        src_hash = lct.dossier_source_hash(out)
        out["available_translations"] = lct.available_dossier_translations(doc_id, src_hash)
        if target_lang:
            cached = lct.read_cached_dossier_translation(doc_id, target_lang, src_hash, safety_level=safety_level)
            if cached is not None:
                out["courtesy_translation"] = cached
        return out

    monkeypatch.setattr(kl, "published_dossier", fake_published)

    llm_calls = []

    def fake_helper(messages, **kwargs):
        llm_calls.append(kwargs.get("role"))
        user_txt = messages[-1]["content"]
        blocks = _re.findall(r"<<<SEG_(\d+)>>>\s*(.*?)\s*<<</SEG_\1>>>", user_txt, flags=_re.DOTALL)
        if blocks:
            return {
                "content": "\n\n".join(
                    f"<<<SEG_{idx}>>>\n[DE] {body.strip()}\n<<</SEG_{idx}>>>"
                    for idx, body in blocks
                )
            }
        return {"content": f"[DE] {user_txt.strip()}"}

    monkeypatch.setattr(chat_routes, "call_chat_helper", fake_helper)

    app = Flask(__name__)
    app.register_blueprint(resona_bp)
    client = app.test_client()

    # Reject unknown language and unknown document cleanly
    assert client.post("/api/resona/library/synthetic-paper-2026/translate", json={"target_language": "xx-invalid"}).status_code == 400
    assert client.post("/api/resona/library/unknown-doc-999/translate", json={"target_language": "de"}).status_code == 404

    # 1st translation runs inference and writes to library store
    r1 = client.post("/api/resona/library/synthetic-paper-2026/translate", json={"target_language": "de"})
    assert r1.status_code == 200
    b1 = r1.get_json()
    assert b1["status"] == "success"
    assert b1["from_library"] is False
    assert b1["translation"]["title"].startswith("[DE] Artistic Research")
    assert b1["translation"]["sections"][1]["body"].startswith("[DE] Groups compare")
    assert b1["translation"]["glossary"][0]["definition"].startswith("[DE] An open inquiry")
    first_call_count = len(llm_calls)
    assert first_call_count >= 1
    assert all(r == "STAGE1_TEXT_MODEL" for r in llm_calls)
    stored_file = tier_o / "translations" / "synthetic-paper-2026.de.json"
    assert stored_file.is_file()

    # 2nd POST and GET ?lang=de serve straight from the library with 0 new LLM calls
    r2 = client.post("/api/resona/library/synthetic-paper-2026/translate", json={"target_language": "de"})
    assert r2.status_code == 200
    assert r2.get_json()["from_library"] is True
    assert len(llm_calls) == first_call_count

    g1 = client.get("/api/resona/library/synthetic-paper-2026?lang=de")
    assert g1.status_code == 200
    gb = g1.get_json()
    assert gb["available_translations"] == ["de"]
    assert gb["courtesy_translation"]["profile"].startswith("[DE] - Position paper")
    assert len(llm_calls) == first_call_count

    # Source-hash change invalidates stale translation automatically
    synthetic_dossier["profile"] = "- Updated profile after operator revision."
    g_stale = client.get("/api/resona/library/synthetic-paper-2026?lang=de").get_json()
    assert "courtesy_translation" not in g_stale
    r3 = client.post("/api/resona/library/synthetic-paper-2026/translate", json={"target_language": "de"})
    assert r3.status_code == 200
    assert r3.get_json()["from_library"] is False
    assert "[DE] - Updated profile" in r3.get_json()["translation"]["profile"]

    # Safety-gate block prevents disk persistence for a blocked target language
    def blocked_check(text, *, level, field="text"):
        class _Blocked:
            passed = False
            reason = "withheld by test"
            def block(self):
                return {"checkpoint": "result", "field": field, "reason_key": "content", "reason": "withheld"}
        return _Blocked()

    monkeypatch.setattr(lct, "check_result_text", blocked_check)
    r_blk = client.post("/api/resona/library/synthetic-paper-2026/translate", json={"target_language": "fr"})
    assert r_blk.status_code == 403
    assert not (tier_o / "translations" / "synthetic-paper-2026.fr.json").exists()

    # Deleting operator item cleans up stored translations
    assert lct.delete_dossier_translations("synthetic-paper-2026") == 1
    assert not stored_file.exists()

    # Scenario translation also persists and skips second inference
    monkeypatch.setattr(lct, "check_result_text", safety_gate.check_result_text)
    calls_before_scen = len(llm_calls)
    rs1 = client.post("/api/resona/scenario/translate", json={"scenario": "02/S1", "target_language": "de"})
    assert rs1.status_code == 200
    assert rs1.get_json()["from_library"] is False
    calls_after_scen = len(llm_calls)
    assert calls_after_scen > calls_before_scen
    rs2 = client.post("/api/resona/scenario/translate", json={"scenario": "02/S1", "target_language": "de"})
    assert rs2.status_code == 200
    assert rs2.get_json()["from_library"] is True
    assert len(llm_calls) == calls_after_scen


def test_oversized_dossier_sections_split_across_batches_and_reassemble_exact(monkeypatch):
    """Oversized dossier sections (> 3500 chars via paragraphs, single-newline figure
    lists, or long prose lines) are split into bounded work items so parallel cloud
    workers share the load, then reassembled with exact separators."""
    import config
    from my_app.routes import chat_routes
    from my_app.services import library_courtesy_translation as lct

    para_section = "\n\n".join(
        f"Paragraph {i}: " + ("artistic inquiry and mediatic reflection " * 28).strip()
        for i in range(1, 7)
    )
    bullet_section = "\n".join(
        f"- **Figure {i} (p. {i}):** " + ("diagrammatic layout of workshop stations " * 14).strip()
        for i in range(1, 18)
    )
    long_line_section = ". ".join(
        f"Sentence {i} examines critical subjectivation in digital studios"
        for i in range(1, 90)
    ) + "."

    assert len(para_section) > lct.SPLIT_SEGMENT_CHARS
    assert len(bullet_section) > lct.SPLIT_SEGMENT_CHARS and "\n\n" not in bullet_section
    assert len(long_line_section) > lct.SPLIT_SEGMENT_CHARS and "\n" not in long_line_section

    for raw in (para_section, bullet_section, long_line_section):
        pieces = lct._split_oversized_segment(raw, lct.SPLIT_SEGMENT_CHARS)
        assert len(pieces) >= 2
        assert all(len(chunk) <= lct.SPLIT_SEGMENT_CHARS for chunk, _ in pieces)
        assert "".join(chunk + sep for chunk, sep in pieces) == raw

    monkeypatch.setattr(config, "STAGE1_TEXT_MODEL", "mistral/deepseek-v4-1-flash-1017 none")
    batch_sizes: list[int] = []

    def fake_helper(messages, **kwargs):
        user_txt = messages[-1]["content"]
        blocks = list(lct._SEG_BLOCK_RE.finditer(user_txt))
        batch_sizes.append(len(user_txt))
        if blocks:
            return {
                "content": "\n\n".join(
                    f"<<<SEG_{m.group(1)}>>>\n{m.group(2).strip().replace('Paragraph', 'Absatz').replace('Figure', 'Abbildung').replace('Sentence', 'Satz')}\n<<</SEG_{m.group(1)}>>>"
                    for m in blocks
                )
            }
        return {"content": user_txt.strip().replace("Paragraph", "Absatz").replace("Figure", "Abbildung").replace("Sentence", "Satz")}

    monkeypatch.setattr(chat_routes, "call_chat_helper", fake_helper)
    out = lct._translate_segments(["Short Heading", para_section, bullet_section, long_line_section], "de")
    assert len(batch_sizes) >= 4
    assert all(sz <= lct.MAX_BATCH_CHARS + 512 for sz in batch_sizes)
    assert out[0] == "Short Heading"
    assert out[1].count("\n\n") == para_section.count("\n\n")
    assert "Absatz 1:" in out[1] and "Absatz 6:" in out[1]
    assert out[2].count("\n") == bullet_section.count("\n")
    assert "- **Abbildung 1 (p. 1):**" in out[2] and "- **Abbildung 17 (p. 17):**" in out[2]
    assert "Satz 1 examines" in out[3] and "Satz 89 examines" in out[3]
