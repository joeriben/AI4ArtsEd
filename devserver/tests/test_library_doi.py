"""The DOI of a library document and the address under its title on a card
(my_app/services/library_doi.py, scripts/library_doi_backfill.py, 2026-12-08).

A DOI enters a document's `url` only where its own record carries the
document's title, year and first author; the card shows the recorded `url`."""

import importlib
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import config  # noqa: E402
from file_modules import load_index_builder, load_module, DEVSERVER  # noqa: E402
from my_app.services import library_doi as ld  # noqa: E402


# --- DOIs in a text ------------------------------------------------------------

def test_a_doi_ends_where_the_address_or_the_markup_around_it_goes_on():
    text = ("tandfonline.com/doi/full/10.1080/14703297.2024.2316716?scroll=top&x=1 "
            "„https://doi.org/10.1234/quoted“ **10.1234/bold** `10.1234/code` "
            "10.1234/frag#sec1 | 10.1234/table |")
    assert ld.dois_in(text) == ["10.1080/14703297.2024.2316716", "10.1234/quoted", "10.1234/bold",
                                "10.1234/code", "10.1234/frag", "10.1234/table"]


def test_two_dois_run_together_are_two():
    assert ld.dois_in("10.1234/a;10.1234/b,10.5678/c") == ["10.1234/a", "10.1234/b", "10.5678/c"]


def test_markdown_escapes_and_footnote_marks_are_no_part_of_a_doi():
    assert ld.dois_in(r"https://doi.org/10.1007/978-3-031-72123-6\_28¹") == ["10.1007/978-3-031-72123-6_28"]


def test_one_doi_in_two_spellings_counts_once():
    assert ld.dois_in("[10.1525/001c.10036](https://doi.org/10.1525/001C.10036) doi.org/10.1525%2F001c.10036") \
        == ["10.1525/001c.10036"]


def test_nothing_that_holds_an_address_of_a_person_leaves_as_a_doi():
    assert ld.dois_in("DOI:10.1234/abc;Kontakt:person@example.org") == []


def test_a_bracket_that_belongs_to_the_doi_stays():
    assert ld.dois_in("(see 10.1016/S0140-6736(20)30183-5)") == ["10.1016/S0140-6736(20)30183-5"]


def test_a_doi_at_the_end_of_a_file_address_is_also_tried_without_it():
    assert ld.doi_variants("10.1007/s00146-026-03095-6.pdf") == \
        ["10.1007/s00146-026-03095-6.pdf", "10.1007/s00146-026-03095-6"]


# --- The address under the title -----------------------------------------------

def test_every_spelling_of_a_doi_address_is_written_in_full():
    want = "https://doi.org/10.1093/ct/qtaf036"
    for url in ("http://dx.doi.org/10.1093/ct/qtaf036", "https://doi.org/10.1093%2Fct%2Fqtaf036",
                "https://doi.org/10.1093/ct/qtaf036?via=x", "doi:10.1093/ct/qtaf036", "10.1093/ct/qtaf036"):
        assert ld.work_link(url) == want, url


def test_a_doi_holding_angle_brackets_keeps_them():
    url = "https://doi.org/10.1002/%28SICI%291097-4571%28199806%2949%3A8%3C693%3A%3AAID-ASI4%3E3.0.CO%3B2-0"
    assert ld.doi_of_url(url) == "10.1002/(SICI)1097-4571(199806)49:8<693::AID-ASI4>3.0.CO;2-0"


def test_a_web_address_is_the_link_and_nothing_else_is():
    assert ld.work_link("https://arxiv.org/abs/2401.00001") == "https://arxiv.org/abs/2401.00001"
    assert ld.work_link("unesdoc.unesco.org/x") == ""
    assert ld.work_link(None) == ""


# --- The opening of a document ---------------------------------------------------------

def test_the_opening_ends_where_notes_or_bibliography_begin():
    for heading in ("## References", "**References**", "Notes", "Anmerkungen", "## Endnoten",
                    "Quellen- und Literaturverzeichnis", "Literatur und Quellen", "Reference list"):
        raw = f"# A Title\n\nhttps://doi.org/10.1234/own\n\n{heading}\n\n10.5678/cited\n"
        assert ld.dois_in(ld.opening(raw)) == ["10.1234/own"], heading


def test_the_opening_is_the_first_page_of_text_only():
    raw = "# T\n\n" + ("Ein Absatz. " * 400) + "\n\n10.9999/late"
    assert ld.dois_in(ld.opening(raw)) == []


# --- Is this record the document? -----------------------------------------------------

def _csl(title, year, *families, subtitle=None):
    rec = {"title": title, "issued": {"date-parts": [[year]]},
           "author": [{"family": f} for f in families]}
    if subtitle:
        rec["subtitle"] = [subtitle]
    return rec


def test_the_record_with_the_title_year_and_first_author_is_the_document():
    rec = _csl("Curious Encounters with AI", 2025, "Lin", subtitle="A Diffractive Understanding")
    assert ld.is_this_work(rec, "Curious Encounters with AI. A Diffractive Understanding", "Yen-Ju Lin", "2025")


def test_a_chapter_stored_with_its_volume_title_is_compared_by_its_own_title():
    rec = _csl("Deeply Entangled, Never Alone", 2024, "Jörissen", "Klepacki")
    assert ld.is_this_work(rec, "Handbook on Intangible Cultural Practices — Deeply Entangled, Never Alone",
                           "Benjamin Jörissen, Leopold Klepacki", "2025")


def test_the_volume_a_chapter_stands_in_is_not_the_chapter():
    volume = _csl("Kunstlabore: Für mehr Kunst in Schulen!", 2020, "Heisig")
    assert not ld.is_this_work(volume, "Kunstlabore: Für mehr Kunst in Schulen! — KlappKLAUS zum Selbermachen",
                               "J. Heisig, I. Scharf", "")


def test_another_year_another_author_or_a_title_alone_is_not_the_document():
    rec = _csl("Medienbildung", 2009, "Jörissen")
    assert not ld.is_this_work(rec, "Medienbildung", "Benjamin Jörissen", "2022")
    assert not ld.is_this_work(_csl("Same Title", 2019, "Lin"), "Same Title", "Wu", "2019")
    assert not ld.is_this_work(_csl("Editorial", 2023), "Editorial", "", "")


def test_titles_in_other_scripts_are_compared_as_themselves():
    rec = _csl("ChatGPT를 활용한 수업", 2024, "김")
    assert not ld.is_this_work(rec, "ChatGPT와 미술교육", "김", "2024")


def test_et_al_is_no_surname():
    assert ld._first_surname("Angie Abdilla et al.") == "abdilla"
    assert ld._first_surname("Jörissen, Benjamin; Klepacki, Leopold") == "jorissen"


# --- Choosing among the named DOIs -------------------------------------------------------

def _lookup(records):
    asked = []

    def lookup(doi):
        asked.append(doi)
        return records.get(doi.lower())
    lookup.asked = asked
    return lookup


def test_of_the_named_dois_the_one_whose_record_is_the_document_is_kept():
    lookup = _lookup({"10.1234/cited": _csl("Another Work", 2020, "Other"),
                      "10.5678/own": _csl("Stochastic parrot or not", 2026, "Falegnami")})
    assert ld.choose_doi(["10.1234/cited", "10.5678/own"], "Stochastic parrot or not",
                         "Andrea Falegnami", "2026", lookup) == "10.5678/own"


def test_two_different_dois_that_both_pass_give_none():
    lookup = _lookup({"10.1/a": None, "10.1234/preprint": _csl("T Title Here", 2024, "Wu"),
                      "10.5678/article": _csl("T Title Here", 2024, "Wu")})
    assert ld.choose_doi(["10.1234/preprint", "10.5678/article"], "T Title Here", "Wu", "2024", lookup) == ""


def test_a_file_address_doi_passes_without_its_suffix():
    lookup = _lookup({"10.1007/s00146-026-03095-6": _csl("Stochastic parrot", 2026, "Falegnami")})
    assert ld.choose_doi(["10.1007/s00146-026-03095-6.pdf"], "Stochastic parrot", "Falegnami", "2026",
                         lookup) == "10.1007/s00146-026-03095-6"


def test_a_crossref_search_result_counts_only_for_a_document_with_author_and_year():
    items = [dict(_csl("Digitale Sympoiesis", 2022, "Jörissen"), DOI="10.30965/25890581-09703066")]
    assert ld.crossref_matches(items, "Digitale Sympoiesis", "Benjamin Jorissen", 2022) == \
        ["10.30965/25890581-09703066"]
    assert ld.crossref_matches(items, "Digitale Sympoiesis", "Benjamin Jorissen", "") == []
    assert ld.crossref_matches(items, "Digitale Sympoiesis", "", 2022) == []


# --- The backfill ------------------------------------------------------------------------

_OP_MD = """---
id: op-chapter-2024
titel: "Handbook — Deeply Entangled"
autor: "Benjamin Jörissen"
jahr: 2024
quelle: "Springer, https://doi.org/10.1007/978-3-031-72123-6 (volume)"
hinweis: "chapter: doi 10.1007/978-3-031-72123-6_28"
tier: O
lizenz: "CC BY 4.0"
url: ""
status: published
---

## PROFIL

A profile.
"""


@pytest.fixture
def backfill(tmp_path, monkeypatch):
    tier_o = tmp_path / "knowledge_library"
    tier_o.mkdir()
    (tier_o / "op-chapter-2024.md").write_text(_OP_MD, encoding="utf-8")
    monkeypatch.setattr(config, "KNOWLEDGE_TIER_O_DIR", tier_o, raising=False)
    for attr in ("KNOWLEDGE_ORIGINALS_DIR", "KNOWLEDGE_SOURCE_ROOT", "KNOWLEDGE_WORK_ROOT"):
        monkeypatch.setattr(config, attr, tmp_path / "none", raising=False)
    import my_app.services.knowledge_library as kl
    importlib.reload(kl)
    bf = load_module("library_doi_backfill", DEVSERVER / "scripts" / "library_doi_backfill.py")
    monkeypatch.setattr(bf, "kl", kl)
    lookup = _lookup({"10.1007/978-3-031-72123-6": _csl("Handbook", 2024, "Jörissen"),
                      "10.1007/978-3-031-72123-6_28": _csl("Deeply Entangled", 2024, "Jörissen")})
    monkeypatch.setattr(bf.library_doi, "lookup_csl", lookup)
    monkeypatch.setattr(bf.library_doi.choose_doi, "__defaults__", (lookup,))
    reindexed = []
    monkeypatch.setattr(bf, "_reindex", lambda: reindexed.append(1) or 0)
    return bf, tier_o / "op-chapter-2024.md", reindexed


def test_the_backfill_writes_the_chapters_doi_and_rebuilds_the_index(backfill):
    bf, md, reindexed = backfill
    assert bf.main([]) == 0
    assert 'url: ""' in md.read_text(encoding="utf-8"), "without --write nothing is written"
    assert bf.main(["--write"]) == 0
    assert 'url: "https://doi.org/10.1007/978-3-031-72123-6_28"' in md.read_text(encoding="utf-8")
    assert reindexed == [1]


def test_one_unreadable_document_stops_no_other_and_a_failed_rebuild_is_reported(backfill, capsys):
    bf, md, reindexed = backfill
    broken = md.parent / "aa-broken.md"
    broken.write_bytes(b"\xff\xfe not utf-8")
    bf._reindex = lambda: 1
    assert bf.main(["--write"]) == 1
    out = capsys.readouterr().out
    assert "ERROR    aa-broken" in out
    assert 'url: "https://doi.org/10.1007/978-3-031-72123-6_28"' in md.read_text(encoding="utf-8")
    assert "the index was not rebuilt" in out


def _md(doc_id, title, year, quelle=""):
    return (f'---\nid: {doc_id}\ntitel: "{title}"\nautor: "Ada Lovelace"\njahr: {year}\n'
            f'quelle: "{quelle}"\ntier: O\nlizenz: "CC BY 4.0"\nurl: ""\nstatus: published\n---\n\n## PROFIL\n\nA profile.\n')


def test_a_doi_the_edition_records_is_not_given_to_its_draft(backfill, monkeypatch):
    bf, md, reindexed = backfill
    tier_o = md.parent
    (tier_o / "draft-2025.md").write_text(_md("draft-2025", "Same Work", 2025, "Review draft"), encoding="utf-8")
    (tier_o / "edition-2026.md").write_text(
        _md("edition-2026", "Same Work", 2026, "Publisher. https://doi.org/10.1234/same.2026"), encoding="utf-8")
    monkeypatch.setattr(bf.library_doi, "lookup_csl", _lookup({"10.1234/same.2026": _csl("Same Work", 2026, "Lovelace")}))
    monkeypatch.setattr(bf, "_crossref", lambda title, authors, year: ["10.1234/same.2026"] if title == "Same Work" else [])
    monkeypatch.setattr(bf.time, "sleep", lambda s: None)
    assert bf.main(["--crossref", "--write"]) == 0
    assert 'url: "https://doi.org/10.1234/same.2026"' in (tier_o / "edition-2026.md").read_text(encoding="utf-8")
    assert 'url: ""' in (tier_o / "draft-2025.md").read_text(encoding="utf-8")


def test_a_doi_chosen_for_two_documents_is_written_for_neither(backfill, monkeypatch, capsys):
    bf, md, reindexed = backfill
    tier_o = md.parent
    for doc_id, year in (("one-2025", 2025), ("two-2026", 2026)):
        (tier_o / f"{doc_id}.md").write_text(_md(doc_id, "Same Work", year), encoding="utf-8")
    monkeypatch.setattr(bf.library_doi, "lookup_csl", _lookup({"10.1234/same.2026": _csl("Same Work", 2026, "Lovelace")}))
    monkeypatch.setattr(bf, "_crossref", lambda title, authors, year: ["10.1234/same.2026"] if title == "Same Work" else [])
    monkeypatch.setattr(bf.time, "sleep", lambda s: None)
    bf.main(["--crossref", "--write"])
    for doc_id in ("one-2025", "two-2026"):
        assert 'url: ""' in (tier_o / f"{doc_id}.md").read_text(encoding="utf-8")
    assert "written for none" in capsys.readouterr().out


# --- The upload records the DOI --------------------------------------------------------

@pytest.fixture
def front_matter():
    from my_app.services import knowledge_ingest_service as kis

    def build(raw_md, records, identify=True, **spec):
        base = {"doc_id": "x-2026", "title": "Stochastic parrot", "autor": "Andrea Falegnami",
                "year": "2026", "lang": "en", "lizenz": "CC BY 4.0"}
        base.update(spec)
        lookup = _lookup(records)
        fm = kis.build_front_matter(base, raw_md, identify=identify, doi_lookup=lookup)
        return fm, lookup.asked
    return build


_OWN = {"10.1007/s00146-026-03095-6": _csl("Stochastic parrot", 2026, "Falegnami")}


def test_the_upload_records_the_doi_whose_record_is_the_document(front_matter):
    fm, _ = front_matter("# Stochastic parrot\n\nhttps://doi.org/10.1007/s00146-026-03095-6\n", _OWN)
    assert fm["url"] == "https://doi.org/10.1007/s00146-026-03095-6"


def test_a_doi_the_opening_cites_is_not_recorded(front_matter):
    fm, _ = front_matter("# Stochastic parrot\n\nAs shown (doi:10.1080/10494820.2024.2322462).\n", _OWN)
    assert fm["url"] == ""


def test_a_recorded_address_stays_and_a_dry_run_asks_nobody(front_matter):
    fm, asked = front_matter("# T\n\n10.1007/s00146-026-03095-6\n", _OWN, url="https://example.org/t")
    assert fm["url"] == "https://example.org/t" and asked == []
    fm, asked = front_matter("# T\n\n10.1007/s00146-026-03095-6\n", _OWN, identify=False)
    assert fm["url"] == "" and asked == []


# --- The card's record --------------------------------------------------------------

_DOC = """---
id: lin-mini-2025
titel: "Curious Encounters"
autor: "Yen-Ju Lin"
jahr: 2025
quelle: "Visual Arts Research 51(1)"
sprache: en
tier: F
sparten: [bildnerisch]
themen: [arts_education]
lizenz: "CC BY 4.0"
url: "http://dx.doi.org/10.5406/21518009.51.1.14"
status: published
---

## PROFIL

A profile.

## WISSEN

### Body

Some body text.
"""


@pytest.fixture
def one_doc_index(tmp_path, monkeypatch):
    lib = tmp_path / "library" / "unesco"
    lib.mkdir(parents=True)
    (lib / "lin-mini-2025.md").write_text(_DOC, encoding="utf-8")
    b = load_index_builder()
    db = tmp_path / "knowledge_index.sqlite"
    b.build(db, b.scan_library(tmp_path / "library", None), with_embeddings=False)
    import my_app.services.knowledge_library as kl
    importlib.reload(kl)
    monkeypatch.setattr(config, "KNOWLEDGE_INDEX_DB", db, raising=False)
    return kl


def test_the_card_and_the_opened_card_carry_the_recorded_address(one_doc_index):
    kl = one_doc_index
    want = "https://doi.org/10.5406/21518009.51.1.14"
    assert kl.doc_card("lin-mini-2025")["link"] == want
    assert kl.published_dossier("lin-mini-2025")["link"] == want
