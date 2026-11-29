"""The licence a library document's text states, read without a model
(knowledge_licence.detect_licence), and the values the profile offers.
Every text here is synthetic; the statements copy the publishers' usual
wording."""
import pytest

from my_app.services import knowledge_licence as kl

FILLER = "lorem ipsum dolor sit amet " * 40  # ~1000 characters


def _middle(statement: str) -> str:
    """A text whose statement stands beyond the first and the last pages."""
    pages = FILLER * ((kl.HEAD_CHARS // len(FILLER)) + 2)
    return pages + statement + pages


@pytest.mark.parametrize("text, expected", [
    # Springer
    ("Open Access This chapter is licensed under the terms of the Creative Commons Attribution "
     "4.0 International License (http://creativecommons.org/licenses/by/4.0/), which permits use, "
     "sharing, adaptation, distribution and reproduction in any medium or format, as long as you "
     "give appropriate credit to the original author(s) and the source. The images or other third "
     "party material in this chapter are included in the chapter's Creative Commons license.",
     "CC BY 4.0"),
    # Taylor & Francis
    ("This is an Open Access article distributed under the terms of the Creative Commons "
     "Attribution-NonCommercial-NoDerivatives License (http://creativecommons.org/licenses/"
     "by-nc-nd/4.0/), which permits non-commercial re-use.", "CC BY-NC-ND 4.0"),
    # UNESCO
    ("This publication is available in Open Access under the Attribution-ShareAlike 3.0 IGO "
     "(CC-BY-SA 3.0 IGO) license (http://creativecommons.org/licenses/by-sa/3.0/igo/).",
     "CC BY-SA 3.0 IGO"),
    # OECD
    ("This work is made available under the Creative Commons Attribution 4.0 International "
     "licence (CC BY 4.0).", "CC BY 4.0"),
    # MDPI
    ("Copyright: © 2023 by the authors. Licensee MDPI, Basel, Switzerland. This article is an open "
     "access article distributed under the terms and conditions of the Creative Commons "
     "Attribution (CC BY) license (https://creativecommons.org/licenses/by/4.0/).", "CC BY 4.0"),
    # German long names
    ("Dieses Werk ist lizenziert unter einer Creative Commons Namensnennung - "
     "Weitergabe unter gleichen Bedingungen 4.0 International Lizenz.", "CC BY-SA 4.0"),
    ("Dieses Werk steht unter der Creative Commons Lizenz Namensnennung – Nicht kommerziell – "
     "Keine Bearbeitungen 4.0.", "CC BY-NC-ND 4.0"),
    # ACM
    ("This work is licensed under a Creative Commons Attribution International 4.0 License.",
     "CC BY 4.0"),
    ("Open Access This article is distributed under CC-BY-NC-SA 4.0.", "CC BY-NC-SA 4.0"),
    ("This article is licensed under CC BY–NC–ND 4.0.", "CC BY-NC-ND 4.0"),
    ("This article is licensed under CC BY\\-NC\\-ND 4.0.", "CC BY-NC-ND 4.0"),
    ("This report is licensed under Creative Commons BY-SA 4.0.", "CC BY-SA 4.0"),
    ("This report carries a Creative Commons licence (BY-NC 4.0).", "CC BY-NC 4.0"),
    ("The dataset is released under a CC0 1.0 licence for this paper.", kl.NONE),
    ("This text is dedicated to the public domain: https://creativecommons.org/publicdomain/zero/1.0/",
     "CC0 1.0"),
    ("This work is marked with Public Domain Mark 1.0.", kl.PUBLIC_DOMAIN),
    # Breaks from PDF extraction
    ("This article is licensed under http://creativecommons. org/licenses/by-nc/4.0/", "CC BY-NC 4.0"),
    ("This article is licensed under http://creativecommons.org/licenses/by-nc-\nnd/4.0/",
     "CC BY-NC-ND 4.0"),
    ("Open Access This article is licensed under a Creative Com-\nmons Attribution 4.0 "
     "International License.", "CC BY 4.0"),
])
def test_statements_of_the_document(text, expected):
    assert kl.detect_licence(FILLER + text + FILLER) == expected


@pytest.mark.parametrize("credit", [
    "Abb. 1: Foto: Jane Doe, Wikimedia Commons, Lizenz: CC BY-SA 4.0",
    "Photo by Jane Doe, CC BY-SA 4.0 <https://creativecommons.org/licenses/by-sa/4.0>, "
    "via Wikimedia Commons",
    "Figure 2: Source: Wikimedia Commons (Creative Commons Attribution-Share Alike 3.0 Unported)",
    "The LAION-5B dataset is released under a CC BY 4.0 licence.",
    "Open educational resources are usually released under Creative Commons Attribution licences.",
    "Photo: Jane Doe, CC BY-SA 2.0",
])
def test_credits_and_topic_sentences_are_no_statement_of_the_document(credit):
    assert kl.detect_licence(FILLER + credit + FILLER) == kl.NONE
    assert kl.detect_licence("Alle Rechte vorbehalten.\n" + credit + FILLER) == kl.RESERVED


def test_the_earliest_statement_wins():
    text = ("This report is licensed under CC BY-NC-ND 4.0. " + FILLER
            + "Its summary is also available under the CC BY 4.0 licence.")
    assert kl.detect_licence(text) == "CC BY-NC-ND 4.0"


def test_of_one_statement_the_versioned_form_counts():
    text = "This article is licensed under a Creative Commons Attribution License (CC BY 4.0)."
    assert kl.detect_licence(text) == "CC BY 4.0"


def test_a_neighbouring_statement_lends_no_version():
    text = ("This article is licensed under a Creative Commons Attribution License (CC BY). "
            "Figure 2 is reproduced from Y under CC BY-NC-SA 4.0 licence.")
    assert kl.detect_licence(text) == "CC BY"


def test_a_version_does_not_come_from_the_next_line():
    text = "This article is licensed under CC BY-SA\n3.2 Methoden"
    assert kl.detect_licence(text) == "CC BY-SA"


def test_lower_case_is_no_code():
    assert kl.detect_licence("Add 50 cc by volume; license terms below.") == kl.NONE


def test_a_word_that_begins_with_by_is_no_code():
    assert kl.detect_licence("The CC BYPASS licence terms apply.") == kl.NONE


@pytest.mark.parametrize("notice", [
    "All rights reserved.",
    "All rights are reserved by the Publisher.",
    "Alle Rechte vorbehalten.",
    "Alle Rechte, insbesondere das Recht der Vervielfältigung, vorbehalten.",
    "© The Author(s), under exclusive licence to Example Nature 2024",
    "© 2020 Example Fachmedien Wiesbaden",
    "© Example Nature Switzerland AG 2020",
    "© OECD 2019",
    "Copyright © 2019 Example University Press",
])
def test_rights_notices_on_the_first_pages(notice):
    assert kl.detect_licence(notice + "\n" + FILLER) == kl.RESERVED


def test_a_reference_to_a_book_on_copyright_is_no_notice():
    text = _middle("") + "Goldstein, P. (2019). Copyright Law. Oxford University Press."
    assert kl.detect_licence(text) == kl.NONE


def test_a_rights_notice_on_the_last_pages():
    assert kl.detect_licence(_middle("") + "All rights reserved.") == kl.RESERVED


def test_a_rights_notice_in_the_middle_does_not_count():
    assert kl.detect_licence(_middle("All rights reserved.")) == kl.NONE


def test_a_reserved_book_with_a_licensed_figure_stays_reserved():
    text = "All rights reserved.\n" + _middle("Figure 3, licensed under CC BY 4.0.")
    assert kl.detect_licence(text) == kl.RESERVED


def test_a_journal_licence_before_the_references_beats_a_copyright_line():
    text = ("© 2026 The Authors\n" + _middle(
        "Open Access This article is licensed under a Creative Commons Attribution 4.0 "
        "International License."))
    assert kl.detect_licence(text) == "CC BY 4.0"


def test_a_licence_in_the_middle_that_is_not_the_documents_does_not_beat_a_copyright_line():
    text = "© 2023 IEEE\n" + _middle("The images were published under CC BY 4.0 licence terms.")
    assert kl.detect_licence(text) == kl.RESERVED


def test_a_licence_on_the_first_pages_beats_a_rights_notice():
    text = ("This publication is available under CC BY-SA 4.0. "
            "Photographs: all rights reserved.\n" + FILLER)
    assert kl.detect_licence(text) == "CC BY-SA 4.0"


@pytest.mark.parametrize("text", ["", None, FILLER])
def test_nothing_stated(text):
    assert kl.detect_licence(text) == kl.NONE


def test_options_offer_every_detected_canonical_value():
    opts = kl.options()
    assert opts["cc"] == list(kl.CC_LICENCES)
    assert opts["other"] == [{"value": kl.RESERVED, "key": "reserved"},
                             {"value": kl.PUBLIC_DOMAIN, "key": "publicDomain"},
                             {"value": kl.NONE, "key": "none"}]
    for url, code in (("by", "CC BY 4.0"), ("by-sa", "CC BY-SA 4.0"), ("by-nc", "CC BY-NC 4.0"),
                      ("by-nc-sa", "CC BY-NC-SA 4.0"), ("by-nd", "CC BY-ND 4.0"),
                      ("by-nc-nd", "CC BY-NC-ND 4.0")):
        found = kl.detect_licence(f"https://creativecommons.org/licenses/{url}/4.0/")
        assert found == code and found in opts["cc"]


def test_every_detected_value_is_a_decision():
    """The index leaves out a document with an empty licence field, so a
    detection never answers with an empty one."""
    for text in ("", FILLER, "All rights reserved.", "This article is licensed under CC BY 4.0."):
        assert kl.detect_licence(text)


def test_ingest_reads_the_licence_only_where_none_is_recorded():
    from my_app.services.knowledge_ingest_service import build_front_matter
    text = "This report is licensed under CC BY 4.0.\n" + FILLER
    spec = {"doc_id": "x", "title": "T", "autor": "A", "year": "2020", "lang": "en"}
    assert build_front_matter(spec, text, identify=False)["lizenz"] == "CC BY 4.0"
    # A recorded value stands, NONE included.
    for recorded in (kl.RESERVED, kl.NONE):
        assert build_front_matter({**spec, "lizenz": recorded}, text,
                                  identify=False)["lizenz"] == recorded
