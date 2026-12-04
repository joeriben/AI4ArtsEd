"""evidence_duty: Resona's internal Belegpflicht - lexicon, validator, stripping.
Updated for UCD-648 Rev. 4: citation-intent & empirical-claim validation without
983-glossary-noun or thematic-word forced library loops."""
from my_app.services import evidence_duty as ED


DOCS = [
    ("kite-and-wormsley-2020-invitation", "An Invitation ...", "Kite, Alisha B. Wormsley"),
    ("abdilla-et-al-2020-indigenous-protocol", "Indigenous Protocol and AI",
     "Jason Edward Lewis, Indigenous Protocol and Artificial Intelligence Working Group"),
    ("unesco-guidance-2023", "Guidance", "UNESCO"),
    ("tuck-yang-2012", "Decolonization is not a metaphor", "Eve Tuck and K. Wayne Yang"),
    ("hall-2024-sound", "Sound Study", "Hall"),
    ("english-2023-pedagogy", "Pedagogy", "English, European Union"),
]
GLOSSARY = [
    ("Indigenous protocol", "abdilla-et-al-2020-indigenous-protocol"),
    ("Decolonizing Arts Education", "morsch-2021-decolonizing"),
    ("art theory", "doc-art-theory"),
    ("Arts Education", "unesco-framework"),
    ("Blick", "meyer-2019"),
    ("AI + X", "unesco-cft"),
]
LEX = ED.build_lexicon(DOCS, GLOSSARY)


def test_lexicon_surnames_terms_and_stoplist():
    assert "Kite" in LEX["surnames"]
    assert "Wormsley" in LEX["surnames"]
    assert "Lewis" in LEX["surnames"]
    assert "UNESCO" in LEX["surnames"]
    assert "Tuck" in LEX["surnames"] and "Yang" in LEX["surnames"]
    assert "Abdilla" in LEX["surnames"]
    assert "Group" not in LEX["surnames"]
    # Extraction artifacts ('English', 'Union') are excluded from surnames
    assert "English" not in LEX["surnames"]
    assert "Union" not in LEX["surnames"]
    assert "arts education" not in LEX["terms"]
    assert "blick" not in LEX["terms"]
    assert "ai + x" not in LEX["terms"]


def test_unbacked_empty_and_truncated_src_markers():
    v = ED.validate("The paper says X. [src: some-doc]", ledger=[], lexicon=LEX)
    assert len(v) == 1 and "not backed by anything opened" in v[0]
    v = ED.validate("Claim. [src: ]", ledger=[("web", "https://x.example/page")], lexicon=LEX)
    assert len(v) == 1 and "empty or truncated" in v[0]
    v = ED.validate("Claim. [src: h]", ledger=[("web", "https://x.example/page")], lexicon=LEX)
    assert len(v) == 1 and "empty or truncated" in v[0]


def test_web_refs_need_the_exact_opened_page():
    ledger = [("web", "https://www.explore-vc.org")]
    v = ED.validate("Seen. [src: https://www.explore-vc.org/anything/i/invent]", ledger=ledger, lexicon=LEX)
    assert len(v) == 1 and "not backed" in v[0]
    v = ED.validate("Seen. [src: https://www.explore-vc.org/]", ledger=ledger, lexicon=LEX)
    assert v == []


def test_backed_doc_marker_passes():
    ledger = [("doc", "kite-and-wormsley-2020-invitation")]
    v = ED.validate("Kite and Wormsley invite artists to dream. [src: kite-and-wormsley-2020-invitation]", ledger=ledger, lexicon=LEX)
    assert v == []


def test_named_scholar_without_reading_is_violation():
    v = ED.validate("As Kite argues, protocols matter.", ledger=[], lexicon=LEX)
    assert any("Kite" in x and "read_knowledge" in x for x in v)
    assert any("kite-and-wormsley-2020-invitation" in x for x in v)


def test_german_genitive_and_allcaps_count_as_mentions():
    v = ED.validate("In Abdillas Protokollen steckt viel. [own]", ledger=[], lexicon=LEX)
    assert any("Abdilla" in x for x in v)
    v = ED.validate("Kites Arbeit zeigt das. [own]", ledger=[], lexicon=LEX)
    assert any("Kite" in x for x in v)
    v = ED.validate("UNESCOs Rahmen sagt dazu etwas. [own]", ledger=[], lexicon=LEX)
    assert any("UNESCO" in x for x in v)
    v = ED.validate("KITE hat dazu gearbeitet.", ledger=[], lexicon=LEX)
    assert any("Kite" in x for x in v)


def test_context_only_surnames_do_not_misfire_on_ordinary_words():
    # 'Hall' = acoustic reverb in German; 'UNESCO-Lehrstuhl' = compound; 'in English' = language
    assert ED.validate("Im Raum entsteht ein starker Hall bei der Aufnahme. [own]", ledger=[], lexicon=LEX) == []
    assert ED.validate("Ein UNESCO-Lehrstuhl begleitet das Projekt. [own]", ledger=[], lexicon=LEX) == []
    assert ED.validate("The prompt is translated into English before generation. [own]", ledger=[], lexicon=LEX) == []
    # Explicit citation form ('Hall 2024', 'nach Hall') still triggers
    assert any("Hall" in x for x in ED.validate("Nach Hall 2024 verändert sich der Klangraum. [own]", ledger=[], lexicon=LEX))


def test_conceptual_and_thematic_vocabulary_stands_freely_on_own():
    """Domain terms ('bias', 'stereotyp', 'art theory', 'latent space') are
    working vocabulary and must NOT force library loops when argued on [own]."""
    assert ED.validate("Algorithmic bias and visual stereotypes can be examined through controlled variation. [own]", ledger=[], lexicon=LEX) == []
    assert ED.validate("Art theory and aesthetic practice stand in productive tension here. [own]", ledger=[], lexicon=LEX) == []


def test_empirical_research_assertions_still_require_opened_source():
    v = ED.validate("Studien zeigen eindeutig, dass dieses Vorgehen überlegen ist. [own]", ledger=[], lexicon=LEX)
    assert len(v) == 1 and "studien zeigen" in v[0]
    v2 = ED.validate("Scholars argue that this effect is universal. [own]", ledger=[], lexicon=LEX)
    assert len(v2) == 1 and "scholars argue" in v2[0]
    # Backed by opened doc or honest empty search -> passes
    assert ED.validate("Studien zeigen diesen Effekt [src: unesco-guidance-2023].", ledger=[("doc", "unesco-guidance-2023")], lexicon=LEX) == []
    assert ED.validate("Der Forschungsstand hierzu ist dünn. [own]", ledger=[("miss", "spezialthema")], lexicon=LEX) == []


def test_a_viewed_run_does_not_license_empirical_research_claims():
    v = ED.validate("Das Bild ist sichtbar [src: run_4711]. Studien belegen diesen Bias-Effekt.", ledger=[("run", "run_4711")], lexicon=LEX)
    assert len(v) == 1


def test_strip_markers_is_local_and_preserves_formatting():
    raw = ("Kite invites artists to dream [src: kite-and-wormsley-2020-invitation] , "
           "and this starts small [own] .")
    clean = ED.strip_markers(raw)
    assert "[src:" not in clean and "[own]" not in clean
    assert "dream," in clean and "small." in clean


def test_correction_message_offers_the_escape_validate_actually_honours():
    msg = ED.correction_message(["- x"])
    assert "NOT seen your draft" in msg
    assert "comes back empty" in msg and "[own]" in msg


def test_prompt_carries_the_duty_and_question_rule():
    from my_app.routes.chat_routes import RESONA_CORE_PROMPT, RESONA_PLANNING_BLOCK
    assert "INTERNAL EVIDENCE DUTY" in RESONA_CORE_PROMPT
    assert "[own]" in RESONA_CORE_PROMPT
    assert RESONA_PLANNING_BLOCK.startswith("THE PLANNING SITUATION (CONSULTING MODE)")
    assert "at the opening of a turn (never closes one)" in RESONA_PLANNING_BLOCK
    assert "Shall I" in RESONA_CORE_PROMPT
