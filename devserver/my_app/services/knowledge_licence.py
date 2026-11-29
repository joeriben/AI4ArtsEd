"""The licence of a library document: the values the operator chooses from in
the document's profile, and the reading of the source text that pre-selects one
when a document is processed without a licence.

The value is the front-matter field `lizenz`. It also decides retention
(knowledge_retention.licence_class): with a Creative Commons licence or in the
public domain the full text of the source may stay after the condensation.
Every value is a decision,
NONE included; an empty field is a document nobody has decided on, and the
index leaves it out (build_knowledge_index.load_document).

`detect_licence` reads the extracted text of the source and asks no model.

A Creative Commons statement is a creativecommons.org licence link, the
licence's long name in English or German ("Creative Commons
Attribution-NonCommercial 4.0 International", "Creative Commons Namensnennung
4.0"), its short code ("CC BY-NC-ND 4.0", "Creative Commons BY-SA 4.0") within
a sentence that speaks of a licence, or the Public Domain Mark. It does not
count when it is a credit for something the document reproduces: a picture
credit ("Foto:", "Figure 2:", "Source:", Wikimedia, Flickr) or a sentence on a
dataset, code or images released under it. A statement without a version
counts only where the document speaks of itself ("This article", "Open
Access", "Dieses Werk"). Where several statements stand together, the first
one decides the licence and a versioned form of the same licence its version.

The first and last pages are where a document states its own rights, so the
order is:

  1. a Creative Commons statement on the first or last pages;
  2. RESERVED for "All rights (are) reserved", "Alle Rechte (...) vorbehalten"
     or "under exclusive licence" on those pages;
  3. a Creative Commons statement anywhere else in which the document speaks
     of itself (journals print it before the references, which then fill the
     last pages);
  4. RESERVED for a © line with a year, the authors or a publisher on the
     first or last pages;
  5. NONE.

The operator corrects the result in the profile. A recorded value is never
detected again.
"""
from __future__ import annotations

import re
from typing import Dict, List, NamedTuple

CC_LICENCES = (
    "CC BY 4.0",
    "CC BY-SA 4.0",
    "CC BY-NC 4.0",
    "CC BY-NC-SA 4.0",
    "CC BY-ND 4.0",
    "CC BY-NC-ND 4.0",
    "CC0 1.0",
    "CC BY-SA 3.0 IGO",
)
RESERVED = "All rights reserved"
PUBLIC_DOMAIN = "Public domain"
NONE = "No license statement"

# The first and the last pages, where a document states its own licence.
HEAD_CHARS = 10000
TAIL_CHARS = 6000
# How far around a short code a word about a licence must stand.
_CONTEXT_CHARS = 160
# Statements this close to the earliest one belong to it ("... Creative
# Commons Attribution 4.0 International License (CC BY 4.0) ...").
_SAME_STATEMENT_CHARS = 400
# How far before a statement a credit or the document's word for itself counts.
_CREDIT_BEFORE_CHARS = 100
_CREDIT_AFTER_CHARS = 80
_SELF_BEFORE_CHARS = 200

# Hyphens and dashes PDF extraction leaves between the parts of a name, and
# the backslash a Markdown export puts before a hyphen. The hyphen is escaped so
# it stays a hyphen wherever it stands in a character class.
_DASHES = "\\-" + "".join(map(chr, (0x2010, 0x2011, 0x2012, 0x2013, 0x2014)))
_SEP = rf"(?:[ \t]*[{_DASHES}\\]+[ \t]*|[ \t]*,[ \t]*|[ \t]+)"
_JOIN = rf"[ \t{_DASHES}]?"

_URL_RE = re.compile(
    r"creativecommons\.\s*org/\s*(?:licen[cs]es/\s*(by(?:-\s*nc)?(?:-\s*(?:sa|nd))?)/\s*(\d\.\d)"
    r"(/\s*igo)?|publicdomain/\s*(zero|mark)/)",
    re.IGNORECASE)
_LONG_EN_RE = re.compile(
    r"Creative\s+Com-?\s*mons\s+Attribution"
    rf"((?:{_SEP}(?:Non{_JOIN}Commercial|Share{_JOIN}Alike|No{_JOIN}Derivatives"
    rf"|No{_JOIN}Derivs))*)"
    r"(?:[ \t]+International)?(?:[ \t]*(\d\.\d))?(?:[ \t]*(IGO))?",
    re.IGNORECASE)
_LONG_DE_RE = re.compile(
    r"Creative[\s-]+Com-?\s*mons[\s-]+(?:Lizenz(?:vertrag)?\s+)?\(?\s*Namensnennung"
    rf"((?:{_SEP}(?:Nicht{_JOIN}kommerziell|Weitergabe\s+unter\s+gleichen\s+Bedingungen"
    r"|Keine\s+Bearbeitungen?))*)"
    r"(?:[ \t]+International)?(?:[ \t]*(\d\.\d))?",
    re.IGNORECASE)
# Case-sensitive: "CC BY" is written in capitals; "50 cc by volume" is not one.
_SHORT_RE = re.compile(
    r"(?:\bCC|(?i:Creative\s+Com-?\s*mons)(?:\s+(?i:licen[cs]e|Lizenz))?[ \t]*\(?)"
    rf"[ \t{_DASHES}]?(BY(?:{_SEP}(?:NC|SA|ND)){{0,2}}(?![A-Za-z])|0(?!\d))"
    rf"(?:[ \t{_DASHES}]*(\d\.\d))?(?:[ \t{_DASHES}]*(IGO))?")
_PD_MARK_RE = re.compile(r"Public\s+Domain\s+Mark", re.IGNORECASE)
_CONTEXT_RE = re.compile(
    r"licen[cs]|lizenz|(?:available|distributed|published|released)\s+under"
    r"|ver[öo]ffentlicht\s+unter|open\s+access",
    re.IGNORECASE)
_CREDIT_BEFORE_RE = re.compile(
    r"\b(?:Fotos?|Photos?|Photograph|Fotografie|Abb|Abbildung|Fig|Figure|Image|Bild"
    r"|Bildnachweis|Abbildungsnachweis|Source|Quelle|Credits?|Illustration|Grafik|Cover"
    r"|Map|Karte)\b\.?[ \t]*\d*[a-z]?[ \t]*:"
    r"|Wikimedia|Flickr|Unsplash|Pixabay"
    r"|\b(?:data[ \t]?set|data|corpus|code|software|model|weights|images?|photos?|pictures?"
    r"|figures?)\s+(?:is|are|was|were)\s+(?:also\s+)?(?:released|licensed|available"
    r"|distributed|published|shared|made\s+available)",
    re.IGNORECASE)
_CREDIT_AFTER_RE = re.compile(r"via\s+Wikimedia|Wikimedia\s+Commons|Flickr", re.IGNORECASE)
_SELF_RE = re.compile(
    r"open[\s-]+access"
    r"|\bthis\s+(?:open[\s-]+access\s+)?(?:article|chapter|work|paper|book|publication|report"
    r"|study|content|document|issue|volume|edition|text|thesis|title)\b"
    r"|\bthe\s+(?:articles?|chapters?|contents?)\s+of\s+(?:this|the)\b"
    r"|\bdies(?:es|er|e)\s+(?:Werk|Beitrag|Artikel|Kapitel|Buch|Publikation"
    r"|Ver[öo]ffentlichung|Dokument|Band|Text|Ausgabe|Studie|Heft)\b"
    r"|\b(?:der|die|das)\s+(?:Artikel|Beitrag|Werk|Buch|Kapitel|Publikation|Studie)\s+"
    r"(?:steht|ist|wird|erscheint)\b",
    re.IGNORECASE)
_RESERVED_RE = re.compile(
    r"all\s+rights\s+(?:are\s+)?reserved|alle\s+rechte\b[^.\n]{0,200}?\bvorbehalten"
    r"|tous\s+droits\s+r[ée]serv[ée]s|under\s+(?:an\s+)?exclusive\s+licen[cs]e",
    re.IGNORECASE)
_COPYRIGHT_RE = re.compile(
    r"©\s*(?:(?:19|20)\d{2}\b|(?:by\s+)?the\s+authors?\b"
    r"|[A-ZÄÖÜ][\w.&/-]*(?:\s+[\w.&/-]+){0,5}?(?:,?\s+(?:19|20)\d{2}\b"
    r"|\s+(?:verlag|press|fachmedien|gmbh|publishing|publishers|university|foundation"
    r"|ltd|inc|ag|nature)\b))"
    r"|\bcopyright\s*(?:©|\(c\))?\s*(?:(?:19|20)\d{2}\b|by\b|the\s+authors?\b)",
    re.IGNORECASE)


class _Statement(NamedTuple):
    pos: int
    code: str
    precise: bool   # with a version, or CC0, or the Public Domain Mark
    own: bool       # the document speaks of itself just before it
    credit: bool    # a credit for reproduced material


def options() -> Dict[str, list]:
    """The values the profile offers: the Creative Commons licences, then the
    three without an open licence, each with the key the page labels it by."""
    return {"cc": list(CC_LICENCES),
            "other": [{"value": RESERVED, "key": "reserved"},
                      {"value": PUBLIC_DOMAIN, "key": "publicDomain"},
                      {"value": NONE, "key": "none"}]}


def _code(parts: set, version: str, igo: bool) -> str:
    """'CC BY-NC-SA 4.0' from the parts in any order."""
    name = "-".join(p for p in ("BY", "NC", "SA", "ND") if p in parts)
    return f"CC {name}" + (f" {version}" if version else "") + (" IGO" if igo else "")


def _parts(mods: str, words) -> set:
    """The parts a long name adds to BY: words for NC, SA and ND."""
    m = re.sub(rf"[\s,{_DASHES}\\]", "", (mods or "").lower())
    return {"BY"} | {part for part, word in zip(("NC", "SA", "ND"), words) if word in m}


_EN_WORDS = ("noncommercial", "sharealike", "noderiv")
_DE_WORDS = ("nichtkommerziell", "weitergabeuntergleichenbedingungen", "keinebearbeitung")


def _found(text: str) -> List[tuple]:
    """(position, code, precise) of every statement the patterns find."""
    found = []
    for m in _URL_RE.finditer(text):
        if m.group(4):
            found.append((m.start(), "CC0 1.0" if m.group(4).lower() == "zero" else PUBLIC_DOMAIN,
                          True))
        else:
            parts = set(re.sub(r"\s", "", m.group(1)).upper().split("-"))
            found.append((m.start(), _code(parts, m.group(2), bool(m.group(3))), True))
    for m in _LONG_EN_RE.finditer(text):
        found.append((m.start(), _code(_parts(m.group(1), _EN_WORDS), m.group(2) or "",
                                       bool(m.group(3))), bool(m.group(2))))
    for m in _LONG_DE_RE.finditer(text):
        found.append((m.start(), _code(_parts(m.group(1), _DE_WORDS), m.group(2) or "", False),
                      bool(m.group(2))))
    for m in _SHORT_RE.finditer(text):
        around = text[max(0, m.start() - _CONTEXT_CHARS): m.end() + _CONTEXT_CHARS]
        if not _CONTEXT_RE.search(around):
            continue
        if m.group(1) == "0":
            found.append((m.start(), "CC0 1.0", True))
        else:
            parts = set(re.findall(r"BY|NC|SA|ND", m.group(1)))
            found.append((m.start(), _code(parts, m.group(2) or "", bool(m.group(3))),
                          bool(m.group(2))))
    for m in _PD_MARK_RE.finditer(text):
        found.append((m.start(), PUBLIC_DOMAIN, True))
    return found


def _statements(text: str) -> List[_Statement]:
    out = []
    for pos, code, precise in _found(text):
        own = _SELF_RE.search(text[max(0, pos - _SELF_BEFORE_CHARS): pos]) is not None
        near = text[max(0, pos - _CREDIT_BEFORE_CHARS): pos]
        credits = list(_CREDIT_BEFORE_RE.finditer(near))
        # A credit, unless the document speaks of itself after it ("Cover:
        # X. This book is licensed under ...").
        credit = bool(credits) and not _SELF_RE.search(near[credits[-1].end():])
        if _CREDIT_AFTER_RE.search(text[pos: pos + _CREDIT_AFTER_CHARS]):
            credit = True
        out.append(_Statement(pos, code, precise, own, credit))
    return sorted(out)


def _name(code: str) -> str:
    return re.sub(r"\s+\d\.\d.*$", "", code)


def _earliest(statements: List[_Statement]) -> str:
    first = statements[0]
    same = [s for s in statements
            if s.pos - first.pos < _SAME_STATEMENT_CHARS and _name(s.code) == _name(first.code)]
    # Of one statement, the form that carries a version is the precise one.
    precise = [s for s in same if s.precise]
    return (precise or same)[0].code


def detect_licence(text: str) -> str:
    """The licence the extracted text of a source states, or RESERVED, or NONE."""
    text = text or ""
    n = len(text)
    stated = [s for s in _statements(text) if not s.credit and (s.precise or s.own)]
    on_pages = [s for s in stated if s.pos < HEAD_CHARS or s.pos >= n - TAIL_CHARS]
    if on_pages:
        return _earliest(on_pages)
    pages = [text] if n <= HEAD_CHARS + TAIL_CHARS else [text[:HEAD_CHARS], text[-TAIL_CHARS:]]
    if any(_RESERVED_RE.search(page) for page in pages):
        return RESERVED
    own = [s for s in stated if s.own]
    if own:
        return _earliest(own)
    if any(_COPYRIGHT_RE.search(page) for page in pages):
        return RESERVED
    return NONE
