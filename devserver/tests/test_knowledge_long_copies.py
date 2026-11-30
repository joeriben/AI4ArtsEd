"""A condensation repeats its source in no long passage without a statement it
supports (BIBLIOTHEK.md §3.6; Projektleitung, 2026-11-29: „Verarbeitung kürzt
lange Prosa-Läufe ohne Belegfunktion oder setzt sie in eigene Worte, bevor eine
Verdichtung ins Repo geht“)."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import config
from my_app.services import knowledge_checks as kc
from my_app.services import knowledge_processing as kp
from my_app.services.knowledge_extract import Block

LONG = config.KNOWLEDGE_VERBATIM_LONG_WORDS
MIN = config.KNOWLEDGE_VERBATIM_MIN_WORDS

CAPTION = ("Concept sliders repair common distortions in generated images. The repair "
           "slider lets the model produce pictures that look more realistic and less "
           "distorted than the pictures the unchanged model produces for the same prompt.")
ONE_SENTENCE = ("Left the interface of the design platform for children with every step "
                "of the workflow and every element an app needs that recognises bears and "
                "cats and warns about bears with sound and picture and text on a phone")
DEFINITION = ("an emergency exists when a State Party finds itself unable to overcome on "
              "its own any circumstance due to calamity, natural disaster, armed conflict, "
              "serious epidemic or any other natural or human event that has severe "
              "consequences for the heritage")
NOTE = ("Leopold Example is a professor and academic director at the institute of pedagogy "
        "of an example university and studied pedagogy and theatre studies and history "
        "before he began to teach there")
SOURCE = "\n\n".join([CAPTION, ONE_SENTENCE, DEFINITION, NOTE,
                      "The study compares 40 occupations in 3 models."])
GRAMS = kc.verbatim_grams(SOURCE, MIN)


def _words(text):
    return len(kc._TOKEN_RE.findall(text))


# ----------------------------------------------------------------- cut_copy

def test_a_short_text_stays_as_it_is():
    short = "Concept sliders repair common distortions in generated images."
    assert kp.cut_copy(short, LONG) == short


def test_a_long_caption_is_cut_at_its_last_sentence_end_within_the_limit():
    assert kp.cut_copy(CAPTION, LONG) == \
        "Concept sliders repair common distortions in generated images. […]"


def test_one_long_sentence_is_cut_after_the_last_word_within_the_limit():
    cut = kp.cut_copy(ONE_SENTENCE, LONG)
    assert cut.endswith(" […]")
    assert _words(cut) == LONG - 1
    assert ONE_SENTENCE.startswith(cut[:-len(" […]")])


def test_the_period_of_an_abbreviation_ends_no_sentence():
    text = ("The panels follow Smith et al. They show the same prompt under nine settings "
            "of the slider and every picture carries the value of the setting below it in "
            "small print for the reader")
    cut = kp.cut_copy(text, LONG)
    assert not cut.startswith("The panels follow Smith et al. […]")
    assert _words(cut) == LONG - 1


def test_a_sentence_end_needs_seven_words_before_it():
    text = "Overview. " + ONE_SENTENCE
    assert not kp.cut_copy(text, LONG).startswith("Overview. […]")


def test_a_quotation_the_cut_leaves_open_is_closed():
    quoted = "“" + ONE_SENTENCE + "”."
    cut = kp.cut_copy(quoted, LONG)
    assert cut.endswith("” […]")
    assert cut.count("“") == cut.count("”") == 1


def test_no_cut_inside_a_number_a_unit_or_a_compound():
    lead = " ".join(f"w{i}" for i in range(22))
    assert kp.cut_copy(f"{lead} at 7.5 and 0.85 on the validation split of the data", 25) == \
        f"{lead} at […]"
    assert kp.cut_copy(f"{lead} reach 50% of the images in the validation split", 25) == \
        f"{lead} reach 50% […]"
    assert kp.cut_copy(f"{lead} with country-specific prompts for every one of them", 25) == \
        f"{lead} with […]"


def test_a_bracket_the_cut_would_leave_open_goes_with_what_follows_it():
    lead = " ".join(f"w{i}" for i in range(20))
    cut = kp.cut_copy(f"{lead} before (left; right after the change of the layer and the "
                      "erasure of the concept)", 25)
    assert cut == f"{lead} before […]"


def test_an_abbreviation_before_a_number_ends_no_sentence():
    text = ("Die Verteilung der Antworten nach Altersgruppen ist wie in Anh. 3 dargestellt "
            "und unterscheidet sich deutlich von der Verteilung der Antworten in der ersten "
            "Befragung der Gruppe")
    assert "Anh. […]" not in kp.cut_copy(text, 25)


def test_an_inner_quotation_the_cut_leaves_open_is_closed_too():
    text = ("“The teacher said ‘we look at how the machine answers when we ask it for a "
            "picture of a family and then we ask why it answers this way’ and the class "
            "agreed”")
    assert kp.cut_copy(text, 25).endswith("’” […]")


def test_what_is_cut_holds_no_long_passage_any_more():
    for text in (CAPTION, ONE_SENTENCE, NOTE):
        assert kp.long_copies(text, GRAMS, MIN, LONG)
        assert not kp.long_copies(kp.cut_copy(text, LONG), GRAMS, MIN, LONG)


# ----------------------------------------------------- what the code carries over

def _figure(caption):
    return Block(kind="figure", text="", page=6, seq=3, figure_no="3", caption=caption,
                 describe=True)


def test_a_figure_stands_with_the_opening_of_a_long_caption_and_its_description():
    line = kp.figure_line(_figure("Figure 3: " + CAPTION), "en", "Four panels of faces.")
    assert line == ("*Fig. 3 (p. 6):* Concept sliders repair common distortions in "
                    "generated images. […] — Four panels of faces.")


def test_a_short_caption_stands_whole():
    assert kp.figure_line(_figure("Figure 3: Four faces."), "en", "Panels.") == \
        "*Fig. 3 (p. 6):* Four faces. — Panels."


def test_literatur_keeps_a_reference_and_cuts_other_text():
    reference = ("Example, A., Sample, B., Person, C., Author, D., Writer, E., Scholar, F., "
                 "Reader, G., and Critic, H. (2023). A very long title of a paper about the "
                 "evaluation of image models in education. Journal of Examples 4(2).")
    sec = kp.BibliographySection("References", 9, 9, [reference, NOTE])
    md = kp.assemble_markdown({"id": "x", "titel": "T"}, "P", [], literatur=[sec], lang="en")
    assert f"- {reference}" in md
    assert f"- {NOTE}" not in md
    assert f"- {kp.cut_copy(NOTE, LONG)}" in md


def test_the_half_of_a_reference_and_a_list_of_authors_are_reference_data():
    # the extraction splits a reference at a page break; its year stands in the other half
    half = ("Federico Example, Pratyusha Sample, Esin Person, Faisal Author, Myra Writer, "
            "Debora Scholar, Tatsunori Reader, Dan Critic, James Editor, and Aylin Printer. "
            "Easily accessible text-to-image generation amplifies demographic stereotypes "
            "at large scale. In")
    in_press = ("Example, A., Sample, B., Person, C., Author, D., Writer, E., and Scholar, F. "
                "(in press). Pictures of professions in generative image models and what a "
                "school class can learn from them. Journal of Examples.")
    assert kp._bibliography_entry(half) == half
    assert kp._bibliography_entry(in_press) == in_press
    assert kp._bibliography_entry(NOTE) == kp.cut_copy(NOTE, LONG)
    grams = kc.verbatim_grams(half, MIN)
    md = f"## LITERATUR\n\n- {half}\n"
    assert kp.cut_long_copies(md, half, MIN, LONG) == (md, 0)
    assert kp.long_copies(half, grams, MIN, LONG)


def test_a_note_on_an_author_that_opens_with_the_name_is_no_reference():
    note = ("Alex Example is a Professor and Academic Director at an institute of pedagogy "
            "and has worked for many years on aesthetic education, on the theory of school "
            "and on the history of teaching in the arts and in music.")
    assert not kp._reads_as_reference(note)
    assert kp._bibliography_entry(note) == kp.cut_copy(note, LONG)
    authors = "Example A, Sample B, Person C, de Author D, van Writer E, and Scholar F"
    assert kp._reads_as_reference(authors)


FILE = f"""---
id: x
analysis_lang: en
---

# Title

## PROFIL

The study compares 40 occupations in 3 models.

## WISSEN

### Results (p. 2)

The convention says that “{DEFINITION}” (p. 2).

### Figures (p. 6)

*Fig. 3 (p. 6):* “{CAPTION}” — Four panels of faces; a sign reads “{ONE_SENTENCE}”.

*Fig. 4 (p. 7):* — {ONE_SENTENCE}

<!-- quelle: Results (p. 2) -->

## LITERATUR

- Example, A. (2023). {NOTE}
- “{NOTE}”.

## GLOSSAR

- **Emergency** — “{DEFINITION}”.
"""


def test_a_file_written_before_gets_its_captions_and_other_literatur_text_cut():
    out, n = kp.cut_long_copies(FILE, SOURCE, MIN, LONG)
    assert n == 2
    assert ("*Fig. 3 (p. 6):* “Concept sliders repair common distortions in generated "
            "images.” […] — Four panels of faces; a sign reads “" + ONE_SENTENCE + "”.") in out
    # a line without a caption, a reference, the summary and the glossary stay
    assert f"*Fig. 4 (p. 7):* — {ONE_SENTENCE}" in out
    assert f"- Example, A. (2023). {NOTE}" in out
    assert f"The convention says that “{DEFINITION}” (p. 2)." in out
    assert f"- **Emergency** — “{DEFINITION}”." in out
    assert "- “" + kp.cut_copy(NOTE, LONG)[:-len(" […]")] + "” […]" in out
    assert kp.cut_long_copies(out, SOURCE, MIN, LONG) == (out, 0)


def test_a_line_of_a_figure_list_without_a_label_is_no_caption():
    md = ("## WISSEN\n\n### Figures (p. 6)\n\n*Fig. 3 (p. 6):* Poster. — A poster.\n"
          f"It reads “{ONE_SENTENCE}” in the lower half.\n")
    assert kp.cut_long_copies(md, SOURCE, MIN, LONG) == (md, 0)


def test_a_quotation_that_runs_from_the_caption_into_the_description_is_closed_at_the_cut():
    md = ("## WISSEN\n\n### Figures (p. 6)\n\n"
          f"*Fig. 3 (p. 6):* “{CAPTION} — This” is a chart.\n")
    out, n = kp.cut_long_copies(md, SOURCE, MIN, LONG)
    assert n == 1
    assert ("*Fig. 3 (p. 6):* “Concept sliders repair common distortions in generated "
            "images.” […] — This is a chart.") in out


def test_a_caption_in_words_of_its_own_is_not_cut():
    own = " ".join(f"word{i}" for i in range(40))
    md = FILE.replace(f"“{CAPTION}”", own)
    out, _n = kp.cut_long_copies(md, SOURCE, MIN, LONG)
    assert own in out


# ------------------------------------------------- what the summary model wrote

class Model:
    """Answers every request with `answer` and keeps the requests."""

    def __init__(self, answer):
        self.answer, self.calls = answer, []

    def __call__(self, system, user, _max_tokens):
        self.calls.append((system, user))
        return self.answer(user) if callable(self.answer) else self.answer


SHORT_QUOTE = ("The convention speaks of an emergency where a State Party cannot overcome "
               "a calamity “on its own” (p. 2).")


def test_a_block_with_a_long_quotation_goes_to_the_model_alone_and_is_replaced():
    model = Model(SHORT_QUOTE)
    out, notes = kp.revise_long_quotations(FILE, GRAMS, "en", model)
    # two blocks hold the definition: the paragraph and the glossary line
    assert len(model.calls) == 2
    paragraph = [u for _s, u in model.calls if "The convention says that" in u][0]
    assert "40 occupations" not in paragraph and "Concept sliders" not in paragraph
    assert f"- {DEFINITION}" in paragraph
    assert "in ENGLISH" in paragraph
    assert SHORT_QUOTE in out
    assert f"The convention says that “{DEFINITION}”" not in out
    assert any(n.startswith("long quotation (") and n.endswith("revised") for n in notes)


def test_the_term_of_a_glossary_line_stays_and_is_named_to_the_model():
    model = Model("the state in which a State Party cannot overcome a calamity alone.")
    out, _notes = kp.revise_long_quotations(FILE, GRAMS, "en", model)
    assert "- **Emergency** — the state in which a State Party cannot overcome a calamity alone." in out
    glossary = [u for _s, u in model.calls if "stands under the label" in u]
    assert len(glossary) == 1 and "**Emergency** —" in glossary[0]
    assert "\n\n“" + DEFINITION in glossary[0]      # the passage starts after the term


def test_figure_lists_tables_and_literatur_are_not_sent():
    model = Model(SHORT_QUOTE)
    kp.revise_long_quotations(FILE, GRAMS, "en", model)
    for _system, user in model.calls:
        assert "Concept sliders" not in user and "Leopold Example" not in user
        assert "a sign reads" not in user


def test_no_long_passage_no_call():
    model = Model("x")
    text = "The study compares 40 occupations in 3 models and finds differences."
    assert kp.revise_long_quotations(text, GRAMS, "en", model) == (text, [])
    assert not model.calls


def _refused(answer):
    block = f"The convention says that “{DEFINITION}” (p. 2), in 3 of 40 cases."
    out, notes = kp.revise_long_quotations(block, GRAMS, "en", Model(answer))
    assert out == block
    assert len(notes) == 1 and "left as it is" in notes[0]
    return notes[0]


def test_an_answer_that_is_no_shorter_in_long_passages_is_refused():
    assert "long passages hold" in _refused(
        f"The convention says that “{DEFINITION}” (p. 2), in 3 of 40 cases.")


def test_an_answer_that_loses_a_number_is_refused():
    assert "numbers lost" in _refused(
        "The convention speaks of an emergency where a State Party cannot overcome a "
        "calamity on its own (p. 2), in some cases.")


def test_an_answer_that_brings_a_number_the_block_did_not_have_is_refused():
    assert "numbers the passage did not have: 1982" in _refused(
        "The convention of 1982 speaks of an emergency where a State Party cannot "
        "overcome a calamity on its own (p. 2), in 3 of 40 cases.")


def test_an_answer_that_quotes_what_the_document_does_not_say_is_refused():
    assert "not in the passage" in _refused(
        "The convention speaks of “a calamity no party overcomes alone” (p. 2), in 3 of "
        "40 cases.")


def test_an_empty_answer_and_an_answer_in_several_blocks_are_refused():
    assert "empty answer" in _refused("")
    assert "not one line" in _refused("Here is the passage.\n\nThe convention (p. 2), 3 of 40.")
    assert "not one line" in _refused(
        "Here is the revised passage:\nThe convention speaks of an emergency where a "
        "State Party cannot overcome a calamity on its own (p. 2), in 3 of 40 cases.")


def test_an_answer_that_drops_the_rest_of_the_block_is_refused():
    block = ("The committee met in 3 sessions and heard 40 delegations before it turned to "
             "the text and to the cases the delegations had brought with them from the "
             f"regions. It says that “{DEFINITION}”.")
    out, notes = kp.revise_long_quotations(block, GRAMS, "en",
                                           Model("3 sessions, 40 delegations, one definition of an emergency."))
    assert out == block and "words left" in notes[0]


def test_a_quotation_cut_with_an_omission_mark_is_accepted():
    answer = ("The convention says that an emergency exists “when a State Party finds "
              "itself unable to overcome on its own any circumstance due to calamity […] "
              "or any other natural or human event” (p. 2), in 3 of 40 cases.")
    block = f"The convention says that “{DEFINITION}” (p. 2), in 3 of 40 cases."
    out, notes = kp.revise_long_quotations(block, GRAMS, "en", Model(answer))
    assert out == answer and notes[0].endswith("revised")


def test_a_list_item_keeps_its_marker():
    block = f"- {DEFINITION}"
    model = Model("the case that a State Party cannot overcome a calamity alone.")
    out, _notes = kp.revise_long_quotations(block, GRAMS, "en", model)
    assert out == "- the case that a State Party cannot overcome a calamity alone."
    assert "\n\n" + DEFINITION + "\n\n---" in model.calls[0][1]


def test_a_phrase_that_comes_back_as_a_sentence_of_its_own_is_refused():
    # an item that continues the sentence in front of it, a definition under its term
    block = f"- {DEFINITION}"
    model = Model("The convention calls it an emergency when a State Party cannot "
                  "overcome a calamity alone.")
    out, notes = kp.revise_long_quotations(block, GRAMS, "en", model)
    assert out == block and "a phrase has become a sentence" in notes[0]


def test_windows_line_ends_stay():
    block = f"Intro line.\r\n\r\nThe convention says that “{DEFINITION}” (p. 2).\r\n"
    out, _notes = kp.revise_long_quotations(block, GRAMS, "en", Model(SHORT_QUOTE))
    assert out == f"Intro line.\r\n\r\n{SHORT_QUOTE}\r\n"


def test_a_run_in_label_keeps_the_space_behind_it():
    block = f"**Definition (p. 2):** “{DEFINITION}”."
    model = Model("the case that a State Party cannot overcome a calamity alone.")
    out, _notes = kp.revise_long_quotations(block, GRAMS, "en", model)
    assert out == ("**Definition (p. 2):** the case that a State Party cannot overcome a "
                   "calamity alone.")
    assert "under the label **Definition (p. 2):**," in model.calls[0][1]


def test_a_long_passage_cut_in_two_by_an_omission_mark_is_refused():
    assert "copied words still stand" in _refused(
        "The convention says that “" + DEFINITION.replace("calamity, ", "[…] ")
        + "” (p. 2), in 3 of 40 cases.")


def test_a_page_reference_that_goes_is_refused_though_its_number_stands_elsewhere():
    block = f"The convention says that “{DEFINITION}” (p. 2), in 2 of 40 cases."
    out, notes = kp.revise_long_quotations(block, GRAMS, "en", Model(
        "The convention describes an emergency as a calamity a State Party cannot "
        "overcome alone, in 2 of 40 cases."))
    assert out == block and "numbers lost: 2" in notes[0]


def test_a_sentence_without_a_long_passage_stays_word_for_word():
    block = ("The committee met in 3 sessions and heard 40 delegations. It says that "
             f"“{DEFINITION}”.")
    kept = ("The committee met in 3 sessions and heard 40 delegations. It speaks of an "
            "emergency where a State Party cannot overcome a calamity alone.")
    assert kp.revise_long_quotations(block, GRAMS, "en", Model(kept))[0] == kept
    changed = ("The committee met in 3 long sessions with 40 delegations. It speaks of an "
               "emergency where a State Party cannot overcome a calamity alone.")
    out, notes = kp.revise_long_quotations(block, GRAMS, "en", Model(changed))
    assert out == block and "a sentence without a long passage has changed" in notes[0]


def test_a_quotation_takes_its_words_from_the_block_in_their_order():
    assert "not in the passage" in _refused(
        "The convention says that “an emergency […] never exists” (p. 2), in 3 of 40 cases.")
    assert "not in the passage" in _refused(
        "The convention says that “any other natural or human event […] an emergency "
        "exists” (p. 2), in 3 of 40 cases.")


def test_an_answer_as_a_list_or_with_bold_left_open_is_refused():
    assert "another kind of block" in _refused(
        "- The convention speaks of an emergency where a State Party cannot overcome a "
        "calamity on its own (p. 2), in 3 of 40 cases.")
    assert "left open" in _refused(
        "The convention speaks of an **emergency where a State Party cannot overcome a "
        "calamity on its own (p. 2), in 3 of 40 cases.")


def test_an_answer_in_another_language_is_refused():
    notfall = ("ein Notfall liegt vor, wenn ein Vertragsstaat nicht in der Lage ist, aus "
               "eigener Kraft die Folgen eines Unglücks, einer Naturkatastrophe, eines "
               "bewaffneten Konflikts, einer schweren Epidemie oder eines anderen Ereignisses "
               "zu bewältigen, das schwere Folgen für das Erbe hat")
    block = f"Das Übereinkommen hält fest: „{notfall}“ (S. 2), in 3 von 40 Fällen."
    out, notes = kp.revise_long_quotations(block, kc.verbatim_grams(notfall, MIN), "de", Model(
        "The convention speaks of an emergency where a State Party cannot cope with a "
        "calamity that is too large for it and for the people who live there (S. 2), in 3 "
        "of 40 cases."))
    assert out == block and "another language" in notes[0]


def test_a_code_fence_around_a_units_answer_comes_off_before_the_step():
    answer = f"```markdown\n### Results (p. 2)\n\nThe convention says that “{DEFINITION}” (p. 2).\n```"
    out, notes = kp._revise_answer(answer, GRAMS, "en", Model(SHORT_QUOTE))
    assert out == f"### Results (p. 2)\n\n{SHORT_QUOTE}" and notes[0].endswith("revised")


def test_a_refused_block_is_remembered_and_not_asked_for_again():
    block = f"The convention says that “{DEFINITION}” (p. 2), in 3 of 40 cases."
    model, refused = Model(block), set()
    kp.revise_long_quotations(block, GRAMS, "en", model, refused=refused)
    assert len(model.calls) == 1 and len(refused) == 1
    out, notes = kp.revise_long_quotations(block, GRAMS, "en", model, refused=refused)
    assert (out, notes) == (block, []) and len(model.calls) == 1


def test_once_the_run_is_cancelled_no_block_is_asked_for():
    model = Model(SHORT_QUOTE)
    out, notes = kp.revise_long_quotations(FILE, GRAMS, "en", model, stop=lambda: True)
    assert (out, notes) == (FILE, []) and not model.calls


def test_the_same_line_in_two_sections_keeps_each_ones_own_label():
    line = f"- **Emergency** — “{DEFINITION}”."
    md = f"## WISSEN\n\n### Terms (p. 2)\n\n{line}\n\n## GLOSSAR\n\n{line}\n"
    model = Model(lambda user: "the case that a State Party cannot overcome a calamity alone."
                  if "**Emergency** —," in user else "— the case that a State Party cannot "
                  "overcome a calamity alone.")
    out, _notes = kp.revise_long_quotations(md, GRAMS, "en", model)
    assert out.count("- **Emergency** — the case that a State Party cannot overcome a "
                     "calamity alone.") == 2
