"""The DOI of a library document, and the address under its title on a card.

A document card on Together names, under the title, the address at which the
reader can open the work in a browser (2026-12-08): the address the library
records in the front matter's `url`, a DOI written out in full as its resolver
link (https://doi.org/…), as Crossref asks a DOI to be displayed.

A DOI enters `url` only where it is shown to be this work's: the upload
(knowledge_ingest_service.build_front_matter) and the one-time backfill
(scripts/library_doi_backfill.py) collect the DOIs the record and the document
name (the operator's note, the source line, the opening of the text, and in
the backfill the first page of the PDF and a Crossref search), ask doi.org for
each one's own record, and keep the one whose title is the document's title,
with the year at most one off and the first author among its authors. A source
line can name the DOI of the volume a chapter stands in, an opening page can
cite another work, a search can find a preprint of the same title: none of
those carries this document's title, year and author at once. Where two
different DOIs pass, none is kept.
"""

from __future__ import annotations

import json
import re
import unicodedata
import urllib.request
from typing import Any, Callable, Dict, Iterable, List, Optional
from urllib.parse import quote, unquote, urlsplit

DOI_RESOLVER = "https://doi.org/"
# A client name without any address of a person (the platform has no contact
# to give).
USER_AGENT = "ai4artsed-library-doi/1.0"
# How many named DOIs one document has checked at most.
MAX_CANDIDATES = 8

# Prefix 10.<registrant>, a slash, a suffix up to the next blank, quote mark,
# or character that ends a DOI in running text: the query and fragment of an
# address, markdown emphasis and code marks, a table rule.
_DOI_RE = re.compile(r"\b(10\.\d{4,9}/[^\s\"'<>?#|`*\u201c\u201d\u201e\u00ab\u00bb\u2018\u2019]+)",
                     re.IGNORECASE)
# Two DOIs run together with a separator, `10.1/a;10.2/b`.
_DOI_SPLIT_RE = re.compile(r"[;,](?=10\.\d{4,9}/)")
# What a file address adds to a DOI that ends a path.
_FILE_SUFFIX_RE = re.compile(r"(?:\.pdf|\.html?|/full|/abstract|/pdf|/epdf)$", re.IGNORECASE)
_SUPERSCRIPTS = str.maketrans("", "", "\u00b9\u00b2\u00b3\u2070\u2074\u2075\u2076\u2077\u2078\u2079")
_DOI_URL_RE = re.compile(r"^https?://(?:dx\.)?doi\.org/(.+)$", re.IGNORECASE)
_DOI_PATH_RE = re.compile(r"^10\.\d{4,9}/\S+$")
_BARE_DOI_RE = re.compile(r"^(?:doi:\s*)?(10\.\d{4,9}/\S+)$", re.IGNORECASE)
_WEB_RE = re.compile(r"^https?://\S+$", re.IGNORECASE)
# Where a document's own notes or bibliography begin, its opening has ended.
_BACK_MATTER_HEADING_RE = re.compile(
    r"^\s*(?:#+\s*)?(?:\*\*|__)?\s*(?:\d+[.)]?\s*)?"
    r"(?:references?(?: list)?|bibliography|works cited|notes|endnotes|footnotes|"
    r"literatur(?:verzeichnis)?|literatur und quellen|"
    r"quellen(?:verzeichnis)?|quellen- und literaturverzeichnis|"
    r"anmerkungen|endnoten|fu(?:ß|ss)noten|bibliografie|bibliographie|"
    r"références|bibliographie)\s*:?\s*(?:\*\*|__)?\s*$",
    re.IGNORECASE,
)
OPENING_CHARS = 3000

_CLOSERS = {")": "(", "]": "[", "}": "{"}


def _trim(doi: str) -> str:
    """Drop the sentence punctuation a DOI picks up at the end of a line, and a
    closing bracket that has no opening one inside the DOI."""
    d = doi
    while d:
        last = d[-1]
        if last in ".,;:!?’”":
            d = d[:-1]
            continue
        if last in _CLOSERS and d.count(_CLOSERS[last]) < d.count(last):
            d = d[:-1]
            continue
        break
    return d


def dois_in(text: Any) -> List[str]:
    """Every distinct DOI in `text`, in order of appearance. DOIs are
    case-insensitive, so two spellings of one DOI count once."""
    # A footnote mark is no part of a DOI, and NFKC would fold `¹` into `1`.
    s = unicodedata.normalize("NFKC", str(text or "").translate(_SUPERSCRIPTS))
    # A markdown link `[10.x/y](https://doi.org/10.x/y)` is two mentions of
    # one DOI; split it where the label ends. Markdown escapes `_` as `\_`, and
    # an address may carry the slash encoded.
    s = s.replace("](", " ").replace("\\_", "_")
    s = re.sub(r"%2F", "/", s, flags=re.IGNORECASE)
    seen: Dict[str, str] = {}
    for m in _DOI_RE.finditer(s):
        for part in _DOI_SPLIT_RE.split(m.group(1)):
            d = _trim(part)
            # Nothing that looks like an e-mail address leaves as a DOI.
            if "/" not in d or d.endswith("/") or "@" in d:
                continue
            seen.setdefault(d.lower(), d)
    return list(seen.values())


def doi_variants(doi: str) -> List[str]:
    """A DOI found at the end of a file address, and the same without what
    the address adds (`.pdf`, `/full`); doi.org decides which one exists."""
    bare = _FILE_SUFFIX_RE.sub("", doi)
    return [doi] if bare == doi or not _DOI_PATH_RE.match(bare) else [doi, bare]


def doi_of_url(url: Any) -> str:
    """The DOI of a doi.org address, the whole of its path; "" for any other
    address. Taken whole because a DOI may hold characters (`<`, `>`, `#`)
    that a DOI found in running text is cut at."""
    u = str(url or "").strip()
    m = _DOI_URL_RE.match(u)
    if not m:
        return ""
    # The query and fragment belong to the address, not to the DOI; a DOI that
    # holds `?` or `#` has them encoded in its address.
    path = urlsplit(u).path
    d = unquote(path.lstrip("/")).strip()
    return d if _DOI_PATH_RE.match(d) else ""


def doi_url(doi: str) -> str:
    """The resolver link of a DOI, written out in full."""
    return DOI_RESOLVER + quote(doi.strip(), safe="/:;()[]._-~+,=!$*'")


def work_link(url: Any) -> str:
    """The address under the title of a document card: the recorded `url`, a
    doi.org address of any spelling written as https://doi.org/<DOI>; "" when
    the record holds no web address."""
    d = doi_of_url(url)
    if d:
        return doi_url(d)
    u = str(url or "").strip()
    bare = _BARE_DOI_RE.match(u)
    if bare:
        return doi_url(bare.group(1))
    return u if _WEB_RE.match(u) else ""


def opening(raw_md: str, chars: int = OPENING_CHARS) -> str:
    """The opening of an extracted document, where a publisher prints the
    work's DOI: its first `chars` characters of text, ending early where the
    document's notes or bibliography begin."""
    kept: List[str] = []
    size = 0
    for line in str(raw_md or "").splitlines():
        if not line.strip():
            continue
        if _BACK_MATTER_HEADING_RE.match(line):
            break
        kept.append(line)
        size += len(line) + 1
        if size >= chars:
            break
    return "\n".join(kept)[:chars]


def _norm(s: Any) -> str:
    """Lower case without accents and punctuation; letters of every script
    kept, so a Korean or Ukrainian title is compared as itself."""
    s = unicodedata.normalize("NFKD", str(s or ""))
    s = "".join(c for c in s if not unicodedata.combining(c)).casefold()
    return re.sub(r"[\W_]+", " ", s).strip()


_ET_AL_RE = re.compile(r"\s*(?:\bet al\.?|\bu\. ?a\.|\bet\.? ?al\.?)\s*$", re.IGNORECASE)


def first_author(authors: Any) -> str:
    """The first name in an author line, as written, without "et al."."""
    first = re.split(r"[;,]| and | und | & ", str(authors or ""), maxsplit=1)[0]
    return _ET_AL_RE.sub("", first).strip()


def _first_surname(authors: Any) -> str:
    """The surname of the first author: the word before the comma of
    "Lastname, Firstname", else the last word."""
    line = _ET_AL_RE.sub("", str(authors or "").strip())
    m = re.match(r"^([^,;]+),\s*([^,;]+?)(?:;|$)", line)
    if m and " " not in m.group(1).strip():
        return _norm(m.group(1))
    parts = _norm(first_author(line)).split()
    return parts[-1] if parts else ""


def _year_of(value: Any) -> Optional[int]:
    m = re.search(r"\b(1[5-9]\d{2}|20\d{2})\b", str(value or ""))
    return int(m.group(1)) if m else None


def _meta_year(meta: Dict[str, Any]) -> Optional[int]:
    for key in ("issued", "published-print", "published-online", "published"):
        parts = ((meta.get(key) or {}).get("date-parts") or [[None]])[0]
        if parts and isinstance(parts[0], int):
            return parts[0]
    return None


def _meta_titles(meta: Dict[str, Any]) -> List[str]:
    def as_list(v: Any) -> List[str]:
        if isinstance(v, list):
            return [str(x) for x in v if x]
        return [str(v)] if v else []
    titles = as_list(meta.get("title"))
    subtitles = as_list(meta.get("subtitle"))
    out = list(titles)
    if titles and subtitles:
        out.append(f"{titles[0]} {subtitles[0]}")
    return out


def _meta_surnames(meta: Dict[str, Any]) -> List[str]:
    names: List[str] = []
    for a in meta.get("author") or []:
        if not isinstance(a, dict):
            continue
        for key in ("family", "literal", "name"):
            if a.get(key):
                names.append(_norm(a[key]))
                break
    return names


def is_this_work(meta: Optional[Dict[str, Any]], title: Any, authors: Any,
                 year: Any, *, require_author_and_year: bool = False) -> bool:
    """Whether a DOI's own record (`meta`, CSL JSON as doi.org gives it, or a
    Crossref work) is this document: the same title, with or without its
    subtitle, compared without case, accents and punctuation; the year at most
    one off; the first author's surname among the record's authors. Year and
    author are compared where both sides give one, and at least one of them
    must be; with `require_author_and_year` the document must give both."""
    if not meta:
        return False
    # A chapter of a volume is stored as "Volume — Chapter"
    # (knowledge_ingest_service); its own record carries the chapter's title.
    wanted = {_norm(title)}
    if " \u2014 " in str(title or ""):
        wanted.add(_norm(str(title).rsplit(" \u2014 ", 1)[1]))
    wanted.discard("")
    if not wanted or not wanted & {_norm(t) for t in _meta_titles(meta)}:
        return False
    want_year, surname = _year_of(year), _first_surname(authors)
    if require_author_and_year and (want_year is None or not surname):
        return False
    got_year = _meta_year(meta)
    if want_year is not None and got_year is not None and abs(got_year - want_year) > 1:
        return False
    if require_author_and_year and got_year is None:
        return False
    names = _meta_surnames(meta)
    if surname and names and not any(surname == n or surname in n.split() for n in names):
        return False
    if require_author_and_year and not names:
        return False
    # A title alone ("Editorial", "Vorwort") names many works.
    year_compared = want_year is not None and got_year is not None
    author_compared = bool(surname and names)
    return year_compared or author_compared


Lookup = Callable[[str], Optional[Dict[str, Any]]]


def lookup_csl(doi: str) -> Optional[Dict[str, Any]]:
    """A DOI's own record from doi.org (CSL JSON, for Crossref and DataCite
    DOIs alike); None when it cannot be had. Sends nothing but the DOI."""
    req = urllib.request.Request(
        doi_url(doi),
        headers={"Accept": "application/vnd.citationstyles.csl+json",
                 "User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            data = json.load(resp)
    except Exception:  # noqa: BLE001 - an unreachable record proves nothing
        return None
    return data if isinstance(data, dict) else None


def choose_doi(candidates: Iterable[str], title: Any, authors: Any, year: Any,
               lookup: Lookup = lookup_csl) -> str:
    """Of the DOIs named for a document, the one whose own record is this
    work (is_this_work); "" when none is, or when two different ones are."""
    seen: Dict[str, str] = {}
    for d in candidates:
        if d:
            seen.setdefault(d.lower(), d)
    passed: Dict[str, str] = {}
    for key, d in list(seen.items())[:MAX_CANDIDATES]:
        for v in doi_variants(d):
            if is_this_work(lookup(v), title, authors, year):
                passed.setdefault(v.lower(), v)
                break
    return next(iter(passed.values())) if len(passed) == 1 else ""


def crossref_matches(items: Iterable[Dict[str, Any]], title: Any, authors: Any,
                     year: Any) -> List[str]:
    """The DOIs of the Crossref search results that are this work, for a
    document that gives title, year and first author (a search on a title
    alone finds a review or an editorial of the same name)."""
    out: List[str] = []
    for it in items or []:
        if is_this_work(it, title, authors, year, require_author_and_year=True):
            found = dois_in(it.get("DOI", ""))
            if len(found) == 1 and found[0] not in out:
                out.append(found[0])
    return out
