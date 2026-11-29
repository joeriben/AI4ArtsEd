"""Every passage of a condensation that repeats its source word for word stands
in quotation marks (BIBLIOTHEK.md §3.6; Projektleitung, 2026-11-28: „Die werden
automatisiert in Anführungszeichen gesetzt.“)."""

import json
import re
import sys
import unicodedata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from my_app.services import knowledge_checks as kc
from my_app.services import knowledge_processing as kp
from my_app.services.knowledge_extract import from_markdown

SOURCE = ("Die Lernenden beschreiben zuerst die Materialien und ihre Eigenschaften "
          "ausführlich in kleinen Gruppen. Danach entwerfen sie gemeinsam eine Skulptur "
          "aus gefundenen Dingen des Alltags. Phase eins dauert neunzig Minuten im Raum.")
RUN = "beschreiben zuerst die Materialien und ihre Eigenschaften ausführlich"
GRAMS = kc.verbatim_grams(SOURCE, 7)
EN_SOURCE = ("Culture and arts education should be brought forward as a public good. "
             "Direct bias for gender neutral words is measured as the mean of the cosine. "
             "The teachers work with the students on the projects of the school year.")
EN = kc.verbatim_grams(EN_SOURCE, 7)
# The glossary line as the index and the curation read it.
GLOSS_RE = re.compile(r"^-\s+\*\*(.+?)\*\*\s+—\s+(.*?)(?:\s+_\(→\s*(.*?)\s*\)_)?\s*$")


def _q(text, lang="de", grams=GRAMS, **kw):
    return kc.quote_verbatim_text(grams, text, 7, kc.quote_marks(lang), **kw)


def _en(text, **kw):
    return _q(text, "en", EN, **kw)


def test_a_copied_run_is_set_in_quotation_marks_of_the_language():
    line = f"Die Gruppe soll {RUN}, so der Bericht (S. 4)."
    out, n = _q(line)
    assert n == 1
    assert out == f"Die Gruppe soll „{RUN}“, so der Bericht (S. 4)."
    assert _q(line, "en")[0] == f"Die Gruppe soll “{RUN}”, so der Bericht (S. 4)."
    assert _q(line, "fr")[0] == f"Die Gruppe soll «\u00a0{RUN}\u00a0», so der Bericht (S. 4)."
    assert kc.unmarked_verbatim(SOURCE, out, 7) == []


def test_a_run_shorter_than_seven_words_and_an_own_sentence_stay():
    for line in ("Sie beschreiben zuerst die Materialien genau.",
                 "Die Einheit verbindet Wahrnehmung und Gestaltung."):
        assert _q(line) == (line, 0)


def test_a_quotation_in_any_marks_is_not_set_twice():
    for quoted in (f"„{RUN}“", f"“{RUN}”", f"“{RUN}“", f"\"{RUN}\"", f"«{RUN}»", f"»{RUN}«",
                   f"‚{RUN}‘", f"‘{RUN}’", f"'{RUN}'", f"‹{RUN}›", f"&quot;{RUN}&quot;"):
        line = f"Der Bericht verlangt: {quoted}."
        assert _q(line) == (line, 0), quoted
    # A quotation over a line break of the paragraph counts as well.
    split = "Der Bericht verlangt: „beschreiben zuerst die Materialien\nund ihre Eigenschaften ausführlich“."
    assert _q(split) == (split, 0)


def test_a_passage_that_holds_a_quotation_is_set_whole():
    src = ("Unedited image generated from the prompt 'a house at a lake'. Included for "
           "reference of subsequent ablations. In the paper the authors write that culture "
           "and arts education should be brought forward. The study calls this the default "
           "mode of the model and shows it in all tests.")
    grams = kc.verbatim_grams(src, 7)
    line = ("*Fig. 10 (p. 16):* Unedited image generated from the prompt 'a house at a lake'. "
            "Included for reference of subsequent ablations. — A photo.")
    head = kp._FIGURE_HEAD_RE.match(line).end()
    out, n = kc.quote_verbatim_text(grams, line, 7, kc.quote_marks("en"), keep=head)
    assert n == 1 and out == ("*Fig. 10 (p. 16):* “Unedited image generated from the prompt "
                              "'a house at a lake'. Included for reference of subsequent "
                              "ablations”. — A photo.")
    # A quotation at the edge of a run goes into it with the words the run
    # copies in front of it, in the inner marks.
    few = "The authors write “that culture and arts education should be brought forward”."
    once, n = kc.quote_verbatim_text(grams, few, 7, kc.quote_marks("en"))
    assert n == 1 and once == ("“The authors write ‘that culture and arts education should be "
                               "brought forward’”.")
    assert kc.quote_verbatim_text(grams, once, 7, kc.quote_marks("en")) == (once, 0)
    # The same marks inside: set once, inner marks, and a second pass sets none.
    nested = "The study calls this the “default mode” of the model and shows it in all tests."
    once, n = kc.quote_verbatim_text(grams, nested, 7, kc.quote_marks("en"))
    assert n == 1 and once == ("“The study calls this the ‘default mode’ of the model and "
                               "shows it in all tests”.")
    assert kc.quote_verbatim_text(grams, once, 7, kc.quote_marks("en")) == (once, 0)
    # A quotation the run enters stays out of it.
    entered = ("“As we read it, in the paper the authors write” that culture and arts education "
               "should be brought forward.")
    out, n = kc.quote_verbatim_text(grams, entered, 7, kc.quote_marks("en"))
    assert out == ("“As we read it, in the paper the authors write” “that culture and arts education "
                   "should be brought forward”.")


def test_a_second_pass_sets_none_even_beside_a_stray_mark():
    for lang, text in (("de", f"Sie sollen {RUN}."),
                       ("en", f"Ein „ steht allein, und sie sollen {RUN}."),
                       ("fr", f"Ein » steht allein, und sie sollen {RUN}."),
                       ("de", f"Ein “ steht allein, und sie sollen {RUN}.")):
        once, n = _q(text, lang)
        assert n == 1, (lang, text, once)
        assert _q(once, lang) == (once, 0), (lang, once)


def test_list_markers_stay_in_front_of_the_quotation():
    for prefix in ("- ", "1. ", "  * ", "• "):
        out, n = _q(f"{prefix}Die Lernenden {RUN}.")
        assert n == 1 and out.startswith(prefix + "„Die Lernenden"), out


def test_a_run_across_table_cells_is_quoted_cell_by_cell():
    line = "| Die Lernenden beschreiben zuerst | die Materialien und ihre Eigenschaften |"
    out, n = _q(line, table=True)
    assert n == 2
    assert out == ("| „Die Lernenden beschreiben zuerst“ | "
                   "„die Materialien und ihre Eigenschaften“ |")
    # Outside a table a bar is text, as in a formula.
    formula = "Die Lernenden | beschreiben zuerst die Materialien und ihre Eigenschaften."
    assert _q(formula)[0] == "„Die Lernenden | beschreiben zuerst die Materialien und ihre Eigenschaften“."


def test_code_links_images_comments_and_tags_get_no_quotation_mark():
    for text in (f"`{RUN}`", f"``Die Lernenden {RUN}``", f"<!-- quelle: Die Lernenden {RUN} -->",
                 f"![Die Lernenden {RUN}](bild.png)", f"<https://example.org/{RUN.replace(' ', '-')}>"):
        assert _q(text) == (text, 0), text
    link = f"Die Lernenden [{RUN}](https://example.org/a-b) heute."
    out, _n = _q(link)
    assert "](https://example.org/a-b)" in out and out.startswith("Die Lernenden [„beschreiben")
    ref = f"Die Lernenden [{RUN}][quelle] heute."
    assert "][quelle]" in _q(ref)[0]
    tag = f"Die Lernenden <span class=\"x\">{RUN}</span> heute."
    out, _n = _q(tag)
    assert '<span class="x">' in out and "</span>" in out


def test_a_page_reference_takes_no_quotation_mark():
    src = "Institutionalization of arts education ecosystems 7 Culture and arts education should be brought forward"
    grams = kc.verbatim_grams(src, 7)
    line = ("**Institutionalization of arts education ecosystems (p. 7).** Culture and arts "
            "education should be brought forward.")
    out, _n = _q(line, "en", grams)
    assert "(p. 7)" in out and "“7" not in out
    assert "“Culture and arts education should be brought forward”." in out


def test_a_quotation_never_crosses_a_bracket_or_an_emphasis():
    out, n = _en("**Direct bias** for gender neutral words is measured as the mean of the cosine.")
    assert out == "“**Direct bias** for gender neutral words is measured as the mean of the cosine”."
    out, _n = _en("Direct bias for (gender neutral words is measured as the mean of the cosine.")
    assert out.count("(") == 1 and "“(" not in out and re.search(r"“[^”(]*\(", out) is None
    out, _n = _en("The paper says: Direct **bias for gender neutral words** is measured as the mean of the cosine.")
    # Every quotation holds an even number of emphasis marks.
    for q in re.findall(r"“([^”]*)”", out):
        assert q.count("**") % 2 == 0, out
    # A part of one or two words stays without marks.
    out, _n = _en("Direct (bias for gender neutral words is measured as the mean of the cosine.")
    assert out == "Direct (“bias for gender neutral words is measured as the mean of the cosine”."
    out, _n = _en("Direct bias for gender ~~neutral words is~~ measured as the mean of the cosine.")
    for q in re.findall(r"“([^”]*)”", out):
        assert q.count("~~") % 2 == 0, out


def test_compounds_possessives_numbers_letters_and_combining_marks():
    out, _n = _en("AI-culture and arts education should be brought forward as a public good.")
    assert out.startswith("AI-culture “and arts education")
    out, _n = _en("Here the teachers’ work with the students on the projects of the school year.")
    assert out == "Here “the teachers’ work with the students on the projects of the school year”."
    out, _n = _en("We read that the teachers work with the students on the projects’ outcomes.")
    assert out == "We read that “the teachers work with the students on the” projects’ outcomes."
    out, _n = _en("Some teachers’ notes: the teachers work with the students on the projects.")
    assert "“the teachers work with the students on the projects”" in out
    nums = kc.verbatim_grams("Table 1 2 3 4 5 6 7 8 9", 7)
    assert kc.quote_verbatim_text(nums, "Werte 1 2 3 4 5 6 7 8.", 7, kc.quote_marks("de")) == \
        ("Werte 1 2 3 4 5 6 7 8.", 0)
    decomposed = unicodedata.normalize("NFD", "Die Lernenden beschreiben zuerst die Materialien und ihre Eigenschaften ausführlich")
    src = kc.verbatim_grams(decomposed, 7)
    out, n = kc.quote_verbatim_text(src, f"Sie: {decomposed}.", 7, kc.quote_marks("de"))
    assert n == 1 and out == f"Sie: „{decomposed}“."


def test_a_reference_and_an_identifier_get_no_quotation_mark():
    src = ("Dazu Meder 2000; Sesink 2008; Marotzki und Jörissen 2008 sowie u.a. Bosse et al. 2019 "
           "und Hagener und Hediger 2015. Publiziert als ISBN 978-92-3-100709-5 2024. Wie "
           "Erwachsene (Pietraß 2006) oder Kinder Medien nutzen, zeigt die Studie.")
    grams = kc.verbatim_grams(src, 7)
    for text in ("Vgl. (Meder 2000; Sesink 2008; Marotzki und Jörissen 2008) hier.",
                 "Siehe u.a. Bosse et al. 2019 und Hagener und Hediger 2015.",
                 "Erschienen (ISBN 978-92-3-100709-5 2024)."):
        assert kc.quote_verbatim_text(grams, text, 7, kc.quote_marks("de")) == (text, 0), text
    out, n = kc.quote_verbatim_text(grams, "Wie Erwachsene (Pietraß 2006) oder Kinder Medien nutzen, ist offen.",
                                    7, kc.quote_marks("de"))
    assert out == "„Wie Erwachsene (Pietraß 2006) oder Kinder Medien nutzen“, ist offen."
    names = kc.verbatim_grams("Held at the University of California, Santa Barbara and UNESCO "
                              "Creative Cities Network in 2020 together.", 7)
    text = "Am Ort (University of California, Santa Barbara and UNESCO Creative Cities Network) war es."
    assert kc.quote_verbatim_text(names, text, 7, kc.quote_marks("de")) == (text, 0)
    refs = kc.verbatim_grams("as shown (Falegnami et al. 2024b; Tomassi et al. 2025a) and the "
                             "Committee shall publish a List of Intangible Cultural Heritage in Need.", 7)
    text = "Belegt (Falegnami et al. 2024b; Tomassi et al. 2025a) ist das."
    assert kc.quote_verbatim_text(refs, text, 7, kc.quote_marks("de")) == (text, 0)
    # One word with a small letter makes the part a passage of the source.
    assert kc.quote_verbatim_text(refs, "Sie soll publish a List of Intangible Cultural Heritage.", 7,
                                  kc.quote_marks("de")) == \
        ("Sie soll „publish a List of Intangible Cultural Heritage“.", 1)
    # A percent sign stays with its number inside the quotation.
    pct = kc.verbatim_grams("it reduces the classification accuracy by 34% in the test", 7)
    assert kc.quote_verbatim_text(pct, "It reduces the classification accuracy by 34% overall.", 7,
                                  kc.quote_marks("en")) == \
        ("“It reduces the classification accuracy by 34%” overall.", 1)
    # A web address in the text is no passage.
    url = kc.verbatim_grams("Read it at https://medium.com/data-science/visual-ai-trained-on-my-memories "
                            "today.", 7)
    for text in ("Online: https://medium.com/data-science/visual-ai-trained-on-my-memories.",
                 "Online: „https://medium.com/data-science/visual-ai-trained-on-my-memories“."):
        assert kc.quote_verbatim_text(url, text, 7, kc.quote_marks("de")) == (text, 0), text
    # A German single quotation closed by a straight mark is a quotation.
    mixed = "Von der Vorzeichnung zur ‚wirklich' wirkenden Bildwelt der Kinder im Raum."
    src = kc.verbatim_grams("Von der Vorzeichnung zur wirklich wirkenden Bildwelt der Kinder im Raum", 7)
    assert kc.quote_verbatim_text(src, mixed, 7, kc.quote_marks("de"))[0] == \
        "„Von der Vorzeichnung zur ‚wirklich' wirkenden Bildwelt der Kinder im Raum“."


def test_a_run_over_a_soft_line_break_is_one_quotation():
    text = "Die Lernenden beschreiben zuerst die Materialien\nund ihre Eigenschaften ausführlich."
    out, n = _q(text)
    assert n == 1 and out == "„Die Lernenden beschreiben zuerst die Materialien\nund ihre Eigenschaften ausführlich“."


_DOC = """---
id: x
titel: "Die Lernenden beschreiben zuerst die Materialien und ihre Eigenschaften ausführlich"
analysis_lang: de
---

# Die Lernenden beschreiben zuerst die Materialien und ihre Eigenschaften ausführlich

## PROFIL

Die Lernenden beschreiben zuerst die Materialien und ihre Eigenschaften ausführlich.

## WISSEN

### Ablauf (S. 1)

Danach entwerfen sie gemeinsam eine Skulptur
aus gefundenen Dingen des Alltags.

  ### Danach entwerfen sie gemeinsam eine Skulptur aus gefundenen Dingen

Danach entwerfen sie gemeinsam eine Skulptur aus gefundenen Dingen des Alltags
==============================================================================

> Danach entwerfen sie gemeinsam eine Skulptur aus gefundenen Dingen des Alltags.

```
Danach entwerfen sie gemeinsam eine Skulptur aus gefundenen Dingen des Alltags.
```

~~~
Danach entwerfen sie gemeinsam eine Skulptur aus gefundenen Dingen des Alltags.
~~~

```inline``` Danach entwerfen sie gemeinsam eine Skulptur aus gefundenen Dingen des Alltags.

    Danach entwerfen sie gemeinsam eine Skulptur aus gefundenen Dingen des Alltags.

<!-- quelle: Die Lernenden beschreiben zuerst
die Materialien und ihre Eigenschaften (S. 1) -->

### Abbildungen (S. 2)

- *Abb. 1 (S. 2):* Danach entwerfen sie gemeinsam eine Skulptur aus gefundenen Dingen

## LITERATUR ##

- Müller, A. (2019): Danach entwerfen sie gemeinsam eine Skulptur aus gefundenen Dingen des Alltags.
- Danach entwerfen sie gemeinsam eine Skulptur aus gefundenen Dingen des Alltags.

## GLOSSAR

- **Phase eins dauert neunzig Minuten im Raum** — Phase eins dauert neunzig Minuten im Raum, sagt der Bericht. _(→ Phase eins dauert neunzig Minuten im Raum)_
"""


def test_mark_verbatim_sets_the_text_and_leaves_the_structure():
    out, n = kp.mark_verbatim(_DOC, SOURCE, "de", 7)
    for kept in ('titel: "Die Lernenden beschreiben zuerst',
                 "# Die Lernenden beschreiben zuerst die Materialien",
                 "  ### Danach entwerfen sie gemeinsam",
                 "\nDanach entwerfen sie gemeinsam eine Skulptur aus gefundenen Dingen des Alltags\n====",
                 "> Danach entwerfen sie gemeinsam eine Skulptur aus gefundenen Dingen des Alltags.",
                 "```\nDanach entwerfen sie gemeinsam eine Skulptur aus gefundenen Dingen des Alltags.\n```",
                 "~~~\nDanach entwerfen sie gemeinsam eine Skulptur aus gefundenen Dingen des Alltags.\n~~~",
                 "    Danach entwerfen sie gemeinsam eine Skulptur aus gefundenen Dingen des Alltags.",
                 "<!-- quelle: Die Lernenden beschreiben zuerst\ndie Materialien",
                 "## LITERATUR ##\n\n- Müller, A. (2019): Danach entwerfen sie gemeinsam eine Skulptur aus "
                 "gefundenen Dingen des Alltags."):
        assert kept in out, kept
    # Text in LITERATUR that is no reference is set.
    assert "\n- „Danach entwerfen sie gemeinsam eine Skulptur aus gefundenen Dingen des Alltags“.\n" in out
    assert "„Die Lernenden beschreiben zuerst die Materialien und ihre Eigenschaften ausführlich“." in out
    assert "„Danach entwerfen sie gemeinsam eine Skulptur\naus gefundenen Dingen des Alltags“." in out
    assert "```inline``` „Danach entwerfen sie gemeinsam" in out
    assert "- *Abb. 1 (S. 2):* „Danach entwerfen sie gemeinsam eine Skulptur aus gefundenen Dingen“" in out
    gloss = [ln for ln in out.split("\n") if ln.startswith("- **Phase")][0]
    assert gloss == ("- **Phase eins dauert neunzig Minuten im Raum** — „Phase eins dauert neunzig "
                     "Minuten im Raum“, sagt der Bericht. _(→ Phase eins dauert neunzig Minuten im Raum)_")
    m = GLOSS_RE.match(gloss)
    assert m.group(1) == "Phase eins dauert neunzig Minuten im Raum"
    assert m.group(3) == "Phase eins dauert neunzig Minuten im Raum"
    assert n == 6
    assert len(out.split("\n")) == len(_DOC.split("\n"))
    assert kp.mark_verbatim(out, SOURCE, "de", 7) == (out, 0)


def test_an_item_counted_with_a_letter_is_read_on_its_own():
    src = "f. eins zwei drei vier fünf g. sechs sieben acht neun"
    doc = "## WISSEN\n\nf. eins zwei drei vier fünf\ng. sechs sieben acht neun\n"
    assert kp.mark_verbatim(doc, src, "de", 7) == (doc, 0)
    src = "ii. Explore the feasibility of establishing centres at regional or global level"
    out, n = kc.quote_verbatim_text(kc.verbatim_grams(src, 7),
                                    "ii. Explore the feasibility of establishing centres at regional level.",
                                    7, kc.quote_marks("en"))
    assert out == "ii. “Explore the feasibility of establishing centres at regional” level."


def test_mark_verbatim_without_a_source_changes_nothing():
    assert kp.mark_verbatim(_DOC, "", "de", 7) == (_DOC, 0)


def test_the_glossary_of_an_english_file_keeps_every_term():
    doc = ("## GLOSSAR\n\n- **Direct bias** — Direct bias for gender neutral words is measured "
           "as the mean of the cosine.\n- **“Public good”** — Culture and arts education should "
           "be brought forward as a public good.\n")
    out, n = kp.mark_verbatim(doc, EN_SOURCE, "en", 7)
    assert n == 2
    before = [GLOSS_RE.match(ln).group(1) for ln in doc.split("\n") if ln.startswith("- ")]
    after = [GLOSS_RE.match(ln).group(1) for ln in out.split("\n") if ln.startswith("- ")]
    assert before == after


def test_analysis_lang_and_stored_source(tmp_path):
    assert kp.analysis_lang_of("---\nid: x\nanalysis_lang: \"fr\"\n---\n\n# T\n") == "fr"
    assert kp.analysis_lang_of("# T\n\nanalysis_lang: de\n") == kp.DEFAULT_ANALYSIS_LANG
    (tmp_path / "doc.raw.md").write_text("Theory &amp; practice of the arts in school education today.",
                                         encoding="utf-8")
    text = kp.stored_source_text(tmp_path, "doc")
    assert "Theory & practice of the arts" in text
    assert kp.stored_source_text(tmp_path, "other") == ""


def test_an_operator_card_is_saved_with_its_quotation_marks(tmp_path, monkeypatch):
    import config
    from my_app.services import knowledge_library as kl
    lib = tmp_path / "lib"
    originals = tmp_path / "originals" / "operator"
    lib.mkdir()
    originals.mkdir(parents=True)
    md = lib / "doc-1.md"
    md.write_text("---\nid: doc-1\nanalysis_lang: de\n---\n\n# T\n\n## PROFIL\n\nalt\n\n## WISSEN\n\nText.\n",
                  encoding="utf-8")
    (originals / "doc-1.raw.md").write_text(SOURCE, encoding="utf-8")
    monkeypatch.setattr(config, "KNOWLEDGE_TIER_O_DIR", str(lib), raising=False)
    monkeypatch.setattr(config, "KNOWLEDGE_ORIGINALS_DIR", str(tmp_path / "originals"), raising=False)
    monkeypatch.setattr(kl, "_assert_tier_o", lambda path: None)
    assert kl.set_operator_card("doc-1", f"Die Gruppe soll {RUN}.")
    text = md.read_text(encoding="utf-8")
    assert f"## PROFIL\n\nDie Gruppe soll „{RUN}“.\n\n## WISSEN\n\nText." in text


_GATE_MD = """## Ablauf

Die Einheit umfasst 6–8 Doppelstunden zu je 90 Minuten im Kunstraum der Schule.
"""
_COPIED = "Die Einheit umfasst 6–8 Doppelstunden zu je 90 Minuten im Kunstraum der Schule"


def _stub(system, user, max_tokens=None):
    if "REFUTE" in system:
        return json.dumps({"omissions": [], "distortions": [], "additions": []})
    if system.startswith("You classify"):
        return json.dumps({"type": "practice_report", "language": "de", "reason": "x"})
    if "PROFILE" in system:
        return "Praxisbericht zu einer Unterrichtseinheit."
    return f"## Ablauf\n\n{_COPIED}."


def test_process_document_writes_the_copied_passage_in_quotation_marks():
    fm = {"id": "quote-doc", "titel": "Quote-Test", "sprache": "de"}
    res = kp.process_document(from_markdown(_GATE_MD), fm, llm=_stub, hold="")
    assert f"„{_COPIED}“." in res.markdown
    assert "Praxisbericht zu einer Unterrichtseinheit." in res.markdown
    # The marks change no word the verbatim share counts.
    shares = [r["value"] for r in res.check_report["results"] if r["name"] == "verbatim_share"]
    assert shares and shares[0] > 0.2


def test_a_second_pass_leaves_a_quotation_with_one_inside_as_it_is():
    src = ("Es stützt sich auf Angaben von Angela Merl und Nicola Bramkamp. Die Art meets "
           "Science-Initiative SAVE THE WORLD entwickelte sich. Das Beschließen von Maßnahmen, "
           "die auf die Erhaltung, Sicherung und Erhöhung der Vielfalt kultureller "
           "Ausdrucksformen abzielen; schützen bedeutet, derartige Maßnahmen zu beschließen.")
    grams = kc.verbatim_grams(src, 7)
    for text in ("Es stützt sich auf Angaben von Angela Merl und Nicola Bramkamp. Die „Art meets "
                 "Science\"-Initiative SAVE THE WORLD entwickelte sich.",
                 "Das Beschließen von Maßnahmen, die auf die Erhaltung, Sicherung und Erhöhung der "
                 "Vielfalt kultureller Ausdrucksformen abzielen; „schützen\" bedeutet, derartige "
                 "Maßnahmen zu beschließen."):
        once, n = kc.quote_verbatim_text(grams, text, 7, kc.quote_marks("de"))
        assert n == 1 and once.count("„") == 1 and once.count("‚") == 1, once
        assert kc.quote_verbatim_text(grams, once, 7, kc.quote_marks("de")) == (once, 0)
        doc = "## WISSEN\n\n" + once + "\n"
        assert kp.mark_verbatim(doc, src, "de", 7) == (doc, 0)
    assert once == ("„Das Beschließen von Maßnahmen, die auf die Erhaltung, Sicherung und Erhöhung "
                    "der Vielfalt kultureller Ausdrucksformen abzielen; ‚schützen‘ bedeutet, "
                    "derartige Maßnahmen zu beschließen“.")


def test_a_run_that_joins_two_passages_of_the_source_is_set_as_two():
    src = ("Strengthen existing or establish new long-term and transformative mechanisms for "
           "systematic, comprehensive, collaborative and interdisciplinary research on the arts.")
    grams = kc.verbatim_grams(src, 7)
    text = ("Strengthen existing or establish new long-term mechanisms for systematic, "
            "comprehensive, collaborative and interdisciplinary research.")
    out, n = kc.quote_verbatim_text(grams, text, 7, kc.quote_marks("en"))
    assert n == 2 and out == ("“Strengthen existing or establish new long-term” “mechanisms for "
                              "systematic, comprehensive, collaborative and interdisciplinary "
                              "research”."), out
    for piece in re.findall(r"“([^”]*)”", out):
        assert " ".join(kc._tokens(piece)) in " ".join(kc._tokens(src))


def test_copied_words_next_to_a_quotation_are_set_with_it():
    src = "In her view they are not search engines but answer engines, built to reply."
    grams = kc.verbatim_grams(src, 7)
    text = 'In short, they are not search engines but "answer engines".'
    assert kc.quote_verbatim_text(grams, text, 7, kc.quote_marks("en")) == \
        ("In short, “they are not search engines but ‘answer engines’”.", 1)


def test_a_gender_star_is_part_of_the_word():
    src = "Das Programm bildete Künstler*innen und Kulturschaffende in BNE weiter."
    grams = kc.verbatim_grams(src, 7)
    assert kc.quote_verbatim_text(grams, src, 7, kc.quote_marks("de")) == \
        ("„Das Programm bildete Künstler*innen und Kulturschaffende in BNE weiter“.", 1)


def test_a_run_in_label_in_bold_stays_as_a_heading():
    src = ("2.2 Safe and responsible use. Teachers are expected to model the safe and "
           "responsible use of AI tools in class.")
    doc = ("## WISSEN\n\n**2.2 Safe and responsible use.** Teachers are expected to model the safe "
           "and responsible use of AI tools in class.\n")
    out, n = kp.mark_verbatim(doc, src, "en", 7)
    assert n == 1 and out == ("## WISSEN\n\n**2.2 Safe and responsible use.** “Teachers are expected "
                              "to model the safe and responsible use of AI tools in class”.\n")
    doc = "## WISSEN\n\n- **Processing** (paras. 165–166): Teachers are expected to model the safe and responsible use.\n"
    assert kp.mark_verbatim(doc, src, "en", 7)[0].startswith("## WISSEN\n\n- **Processing** (paras. 165–166): “")


def test_a_quoted_question_keeps_its_question_mark():
    src = "What should we abandon? What needs to be creatively invented afresh? We ask it."
    grams = kc.verbatim_grams(src, 7)
    assert kc.quote_verbatim_text(grams, "They ask: What should we abandon? What needs to be "
                                  "creatively invented afresh?", 7, kc.quote_marks("en")) == \
        ("They ask: “What should we abandon? What needs to be creatively invented afresh?”", 1)
    # A question mark the source does not have after those words stays outside.
    src2 = "the teachers work with the students on the projects of the school year."
    assert kc.quote_verbatim_text(kc.verbatim_grams(src2, 7), "Do the teachers work with the "
                                  "students on the projects of the school year?", 7,
                                  kc.quote_marks("en"))[0].endswith("school year”?")


def test_apostrophes_and_inch_marks_open_no_quotation():
    for text in ("In the '90s the teachers work with the students on the projects of the school "
                 "year, and the students' results improved.",
                 "In the ‘90s the teachers work with the students on the projects of the school "
                 "year, and the students’ results improved.",
                 'A 24" screen; the teachers work with the students on the projects of the school '
                 'year, called "projects".'):
        out, n = kc.quote_verbatim_text(EN, text, 7, kc.quote_marks("en"))
        assert n == 1 and "“the teachers work with the students on the projects of the school year”" in out, out


def test_an_escaped_backtick_opens_no_code():
    text = "Use \\` here and `the teachers work with the students on the projects` ok."
    assert kc.quote_verbatim_text(EN, text, 7, kc.quote_marks("en")) == (text, 0)


def test_underscore_emphasis_is_read_as_emphasis():
    out, n = kc.quote_verbatim_text(EN, "We read: _the teachers work with the students on the "
                                    "projects of the school year_.", 7, kc.quote_marks("en"))
    assert n == 1 and out == ("We read: “_the teachers work with the students on the projects of "
                              "the school year_”."), out


def test_blocks_are_split_as_commonmark_splits_them():
    src = EN_SOURCE
    for doc in ("## WISSEN\n\n- teachers work with the students on\n---\nthe projects of the school year here.\n",
                "## WISSEN\n\n### Teil\n    The teachers work with the students on the projects of the school year.\n",
                "## WISSEN\n\n- item\n\n      The teachers work with the students on the projects of the school year.\n",
                "## WISSEN\n\n> A remark.\nThe teachers work with the students on the projects of the school year.\n",
                "## WISSEN\n\n* * *\n    The teachers work with the students on the projects of the school year.\n"):
        assert kp.mark_verbatim(doc, src, "en", 7) == (doc, 0), doc
    # Text of a list item indented less than code stays text.
    doc = "## WISSEN\n\n- item\n\n  The teachers work with the students on the projects of the school year.\n"
    assert kp.mark_verbatim(doc, src, "en", 7)[1] == 1


def test_line_ends_and_a_byte_order_mark_are_kept():
    doc = ("\ufeff---\r\nanalysis_lang: de\r\n---\r\n\r\n## WISSEN\r\n\r\nSie sollen "
           + RUN + ".\r\n")
    assert kp.analysis_lang_of(doc) == "de"
    out, n = kp.mark_verbatim(doc, SOURCE, kp.analysis_lang_of(doc), 7)
    assert n == 1 and out == doc.replace(RUN, "„" + RUN + "“")


def test_a_glossary_written_otherwise_keeps_its_terms():
    for doc in ("## Glossar\n\n- **Die Lernenden beschreiben zuerst die Materialien** — beschreiben "
                "zuerst die Materialien und ihre Eigenschaften ausführlich in kleinen Gruppen.\n",
                "## GLOSSAR\n\n  - **Die Lernenden beschreiben zuerst die Materialien** — beschreiben "
                "zuerst die Materialien und ihre Eigenschaften ausführlich in kleinen Gruppen.\n"):
        out, n = kp.mark_verbatim(doc, SOURCE, "de", 7)
        assert n == 1 and "**Die Lernenden beschreiben zuerst die Materialien** — „beschreiben" in out, out


def test_a_ligature_of_the_text_layer_is_read_as_its_letters():
    src = "In 2016 the platform banned political ﬁ gures while other political ﬁgures were not blocked."
    grams = kc.verbatim_grams(src, 7)
    out, n = kc.quote_verbatim_text(grams, "Then the platform banned political figures while other "
                                    "political figures were not blocked at all.", 7, kc.quote_marks("en"))
    assert out == ("Then “the platform banned political figures while other political figures "
                   "were not blocked” at all."), out


def test_an_unreadable_original_leaves_the_other_parts(tmp_path, monkeypatch):
    (tmp_path / "doc.raw.md").write_bytes("Die Lernenden beschreiben zuerst die Materialien \xff".encode("latin-1"))
    (tmp_path / "doc.pdf").write_bytes(b"%PDF-1.4 not a pdf")
    (tmp_path / "doc.blocks.json").write_text("{not json", encoding="utf-8")
    text = kp.stored_source_text(tmp_path, "doc")
    assert "Die Lernenden beschreiben zuerst die Materialien" in text
    import shutil
    monkeypatch.setattr(shutil, "which", lambda name: "/nonexistent/pdftotext")
    assert "Die Lernenden beschreiben" in kp.stored_source_text(tmp_path, "doc")
