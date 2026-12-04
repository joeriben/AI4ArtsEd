"""Resona's internal evidence duty (Belegpflicht).

The LLM is forced by an internal evidence duty. Prompt exhortation alone did not stop ungrounded lecturing (an
abstract cultural-appropriation caveat while Abdilla/Kite sat unopened on
the shelf), so the duty is enforced mechanically in the chat loop:

- Resona tags research-leaning sentences with internal markers:
  [src: <doc_id|url|run_id>] for a source actually OPENED this turn,
  [own] for its own reasoning.
- validate() checks every marker against the ledger of tools that really
  ran (read_knowledge / read_webpage / view_run / view_favorite) and scans
  the text for named shelf authors and discourse terms the shelf can carry.
- A failing draft goes back to the model (which still has its tools, so it
  can do the reading NOW); after MAX_EVIDENCE_CORRECTIONS the reply ships
  and the remaining violations are logged and reported.
- strip_markers() removes the notation before anyone sees the reply,
  byte-identical everywhere else.

Rules of the check (hardened after an adversarial review):
- A named shelf author requires THEIR opened doc - a marker to something
  else does not cover them; German genitive (Abdillas, Kites) and ALL-CAPS
  count as mentions.
- A discourse trigger requires that Resona LOOKED: either a scholarly
  source (doc or curated web page - a viewed run does NOT count) was
  opened this turn, or a search actually ran and came back EMPTY. The
  empty search is a full third move, recorded as ('miss', query). What is
  owed is looking, not finding: a shelf that holds nothing on the topic
  must still leave a legal way to think and to say so, or the mechanism
  forces the very fabrication it exists to prevent (two forced correction
  rounds once produced a Wagner misattribution and leaked the mechanism
  into the reply). Wording the educator themselves used in
  the latest message is exempt - echoing the group is not lecturing.
- Web markers must name the exact opened page; empty or truncated refs are
  violations, not wildcards.

Deterministic by design; the lexicon (author surnames, multi-word glossary
terms) is read from the knowledge index and cached by file mtime. What the
check cannot do: bind an opened source to the TOPIC of a sentence - that
would need semantics. The surname rule binds per-author; the discourse rule
binds per-turn. This is the deterministic floor, not a proof of relevance.
"""
from __future__ import annotations

import json
import logging
import re
import sqlite3
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Sequence, Set, Tuple

import config

logger = logging.getLogger(__name__)


def index_path() -> Path:
    """config.KNOWLEDGE_INDEX_DB at call time, the file the ingest writes (finding S-077 of the code review of 2026-10-10)."""
    return Path(config.KNOWLEDGE_INDEX_DB)


MAX_EVIDENCE_CORRECTIONS = 2
_MIN_REF_LEN = 8  # every real doc_id/run_id/url is longer; shorter = truncated

_MARKER_PAT = r"\[\s*(?:src\s*:\s*([^\]]*?)|own)\s*\]"
_MARKER_RE = re.compile(_MARKER_PAT, re.I)

# Evidential research-claim markers that require an opened scholarly source
# (or an honest empty library search) even when no individual author is named.
# Domain/topic nouns ("bias", "stereotyp", "latent space", "prompt design",
# "künstlerische forschung", etc.) are working vocabulary, NOT empirical
# literature assertions — gating conceptual nouns forced stereotypical paper
# openings on independent pedagogical reasoning (UCD-648 Rev. 4).
_PHRASES = (
    "research shows", "studies show", "state of research",
    "scholars argue", "well established",
    "studien zeigen", "studien belegen", "die forschung zeigt",
    "der forschungsstand", "forschung legt nahe", "empirisch belegt",
    "laut studien", "forschungsliteratur",
)

# Non-person tokens extracted from institutional/composite author strings that
# must never trigger author-surname violations on ordinary prose.
_SURNAME_STOPLIST = {
    "English", "Union", "Group", "Council", "Commission",
    "Committee", "Ministry", "Framework", "Working", "Protocol",
    "Oecd",
}

# Institutional acronyms and common German/English words that happen to match a
# real library surname ("Hall" = reverb in acoustics, "Klein" at sentence start,
# "Park", "Song", "Straw", "Mini", "Short", "Sauer", "UNESCO", "OECD").
# These count as scholar invocations ONLY in explicit citation context
# (year, "et al.", genitive attribution, or "nach/laut/vgl./according to").
_CONTEXT_ONLY_SURNAMES = {
    "UNESCO", "OECD", "Hall", "Klein", "Park", "Song", "Straw",
    "Mini", "Short", "Sauer", "James", "Ross", "Levi",
}

_TERM_STOPLIST = {
    "arts education", "art education", "cultural education",
    "kulturelle bildung", "aesthetic education", "ästhetische bildung",
    "artificial intelligence", "künstliche intelligenz",
    "generative ai", "generative ki", "machine learning",
    "künstlerische forschung", "artistic research",
}

_lexicon_cache: Tuple[float, Optional[Dict]] = (0.0, None)

# The names of this platform's pages are working vocabulary too: "Stereotype
# Analysis", "Stereotypen-Analyse", "Bias Research 1" name a page, and naming
# the page a proposal runs on invokes no discourse. They are taken out of the
# text before the discourse signals are matched; a signal outside a name
# ("the pictures repeat a stereotype") still counts (2026-11-15).
_page_names_cache: Optional[List[str]] = None


def _page_names() -> List[str]:
    global _page_names_cache
    if _page_names_cache is None:
        names = set()
        try:
            from my_app.services import platform_items as pi
            for item in pi.ITEMS.values():
                names.update(n for n in [item.get("name"), *(item.get("names") or {}).values()]
                             if isinstance(n, str))
            records = list((pi.USE_REPORTS.get("by_route") or {}).values())
            records += list(pi.USE_REPORTS.get("places") or [])
            for rec in records:
                names.update(n for n in [rec.get("name"), *(rec.get("aliases") or [])]
                             if isinstance(n, str))
        except Exception as e:  # noqa: BLE001 - the duty runs without them
            logger.warning("[EVIDENCE] page names unavailable: %s", e)
        _page_names_cache = sorted((n.lower() for n in names
                                    if len(n.strip()) > 3 and not n.startswith("/")),
                                   key=len, reverse=True)
    return _page_names_cache


def _without_page_names(low: str) -> str:
    for name in _page_names():
        if name in low:
            low = re.sub(r"(?<![\wà-ÿ])" + re.escape(name) + r"(?![\wà-ÿ])", " ", low)
    return low


def build_lexicon(docs: Iterable[Tuple[str, str, str]],
                  glossary: Iterable[Tuple[str, str]]) -> Dict:
    """Pure lexicon builder (injectable for tests).

    docs: (doc_id, title, authors); glossary: (term, doc_hint).
    Author fields are split on commas AND ' and '/' & ' before the
    organisation heuristic (parts of five+ words are skipped), so
    'Angie Abdilla and Suzanne Kite' yields both surnames. Min length 4
    keeps 'Kite'; three-letter surnames stay exempt (documented tradeoff).
    Terms: multi-word glossary entries only - single words ('Atelier',
    'Blick') would trip on ordinary workshop talk.
    """
    surnames: Dict[str, Set[str]] = {}
    for doc_id, _title, authors in docs:
        for comma_part in (authors or "").split(","):
            cp = comma_part.strip()
            words_cp = cp.split()
            # 'and'/'&' splits person PAIRS ('Eve Tuck and K. Wayne Yang');
            # longer phrases are organisation names ('... Protocol and ...
            # Working Group') and must stay whole so the 5-word org rule
            # can drop them - a naive split would mint 'Protocol'/'Group'.
            if words_cp and len(words_cp) <= 6 and re.search(r"\band\b|&", cp):
                subparts = re.split(r"\band\b|&", cp)
            else:
                subparts = [cp]
            for part in subparts:
                words = part.strip().split()
                if not words or len(words) >= 5:
                    continue
                surname = words[-1].strip(".()")
                if len(surname) < 4 or surname in _SURNAME_STOPLIST:
                    continue
                surnames.setdefault(surname, set()).add(doc_id)
        # Bibliographic doc_ids carry the lead author even when the authors
        # field does not (real case: abdilla-et-al-... lists only Lewis and
        # the working group). Only the unambiguous 'name-et-al-'/'name-and-'
        # shape is used - a bare first token would mint false surnames.
        lead = re.match(r"([a-zà-ÿ]{4,})-(?:et-al|and)-", doc_id or "")
        if lead:
            surnames.setdefault(lead.group(1).capitalize(), set()).add(doc_id)
    terms: Dict[str, Set[str]] = {}
    for term, doc_hint in glossary:
        t = (term or "").strip()
        if (len(t.split()) >= 2 and len(t) >= 8
                and t.lower() not in _TERM_STOPLIST):
            terms.setdefault(t.lower(), set()).add(doc_hint or "")
    return {"surnames": surnames, "terms": terms}


def load_lexicon() -> Dict:
    """Index-backed lexicon, cached by mtime; empty on any failure."""
    global _lexicon_cache
    try:
        mtime = index_path().stat().st_mtime
    except OSError:
        return {"surnames": {}, "terms": {}}
    if _lexicon_cache[0] == mtime and _lexicon_cache[1] is not None:
        return _lexicon_cache[1]
    try:
        db = sqlite3.connect(str(index_path()))
        docs = db.execute("SELECT doc_id, title, authors FROM docs").fetchall()
        glossary: List[Tuple[str, str]] = []
        for term, refs in db.execute("SELECT term, doc_refs_json FROM glossary"):
            hint = ""
            try:
                refs_list = json.loads(refs or "[]")
                if refs_list:
                    hint = str(refs_list[0])
            except Exception:
                hint = ""
            glossary.append((term, hint))
        db.close()
        lex = build_lexicon(docs, glossary)
    except Exception as e:  # noqa: BLE001 - a broken index must not break chat
        logger.warning("[EVIDENCE] lexicon load failed: %s", e)
        return {"surnames": {}, "terms": {}}
    _lexicon_cache = (mtime, lex)
    return lex


def _word_hit(surname: str, text: str) -> bool:
    """Word-boundary mention of a surname, incl. German genitive (Abdillas,
    Kites) and ALL-CAPS; lowercase forms ('a kite') stay exempt.
    Ambiguous everyday nouns/acronyms (_CONTEXT_ONLY_SURNAMES such as 'Hall',
    'Klein', 'Park', 'UNESCO', 'OECD') require explicit citation context."""
    base = r"(?:" + re.escape(surname) + "|" + re.escape(surname.upper()) + r")"
    if surname in _CONTEXT_ONLY_SURNAMES:
        poss = r"(?<![\wÀ-ɏ])" + base + r"(?:'s|s)(?=\s+[A-ZÄÖÜa-zäöüß])"
        post = (r"(?<![\wÀ-ɏ])" + base
                + r"(?:\s+(?:et\s+al\.|u\.\s*a\.|and\s+[A-Z]|&\s+[A-Z])|\s*\(?\b(?:19|20)\d{2}\b)")
        pre = r"(?i:\b(?:nach|laut|vgl\.|bei|zufolge|see|according\s+to|following)\s+)" + base + r"(?![\wÀ-ɏ-])"
        return (re.search(poss, text) is not None
                or re.search(post, text) is not None
                or re.search(pre, text) is not None)
    pat = r"(?<![\wÀ-ɏ-])" + base + r"(?:'s|s|n)?(?![\wÀ-ɏ-])"
    return re.search(pat, text) is not None


def _term_hit(term: str, low: str) -> bool:
    """Word-boundary match for a glossary term on lowercased text - plain
    substring would fire on 'smart education tools' for 'art education'."""
    pat = r"(?<![\wà-ÿ])" + re.escape(term) + r"(?![\wà-ÿ])"
    return re.search(pat, low) is not None


def validate(reply: str, ledger: Sequence[Tuple[str, str]],
             lexicon: Optional[Dict] = None, user_text: str = "") -> List[str]:
    """Deterministic evidence check; returns violations (empty = passes).

    ledger: (kind, ref) for every source-opening tool that actually ran
    this turn - kind in {'doc', 'web', 'run'}, plus ('miss', query) for a
    search that ran and returned nothing. user_text: the latest user
    message; discourse wording the group itself used is exempt (echoing is
    not lecturing) - named authors are never exempt.
    """
    text = reply or ""
    if not text.strip():
        return []
    lex = lexicon if lexicon is not None else load_lexicon()
    docs_opened = {v for k, v in ledger if k == "doc"}
    webs_opened = {v.rstrip("/") for k, v in ledger if k == "web"}
    runs_opened = {v for k, v in ledger if k == "run"}
    searched_empty = {v for k, v in ledger if k == "miss"}
    # Scholarly ground: docs and curated pages carry a discourse; a viewed
    # run does not - seeing the group's image licenses no lecture. A search
    # that actually ran and came back empty grounds it too: that is the
    # honest report that the shelf holds nothing here. Without it the check
    # has no third move - [own] never covers a discourse and an unsuccessful
    # lookup leaves no trace - so a thin shelf leaves only a question or a
    # wrong citation. It does NOT relax the surname rule: missing on one
    # query never licenses invoking a shelf author unopened.
    scholarly_opened = bool(docs_opened or webs_opened or searched_empty)

    violations: List[str] = []
    for m in _MARKER_RE.finditer(text):
        ref = m.group(1)
        if ref is None:
            continue  # [own]
        ref = ref.strip()
        if len(ref) < _MIN_REF_LEN:
            violations.append(
                f"[src: {ref or ' '}] is empty or truncated - a marker names "
                "the exact doc_id, url, or run_id you opened, or it is [own]."
            )
            continue
        ok = (ref in docs_opened or ref in runs_opened
              or ref.rstrip("/") in webs_opened)
        if not ok:
            violations.append(
                f"[src: {ref}] is not backed by anything opened in this "
                "dialogue - open it (read_knowledge / read_webpage / view_run) "
                "or formulate independent reasoning on [own] without naming unopened works."
            )

    stripped = _MARKER_RE.sub(" ", text)

    for surname in sorted(lex.get("surnames", {})):
        if not _word_hit(surname, stripped):
            continue
        doc_ids = lex["surnames"][surname]
        if doc_ids & docs_opened:
            continue
        hint = ", ".join(sorted(doc_ids)[:2])
        violations.append(
            f"You invoke {surname} without having opened their text in this "
            f"dialogue - read_knowledge first (shelf: {hint}), or argue the "
            "point independently on [own] without naming unopened authors."
        )

    if not scholarly_opened:
        low = _without_page_names(stripped.lower())
        user_low = (user_text or "").lower()
        # Only explicit empirical/research-state assertions (_PHRASES) require
        # an opened source or empty search; conceptual/glossary nouns stand freely on [own].
        triggers = [p for p in _PHRASES if p in low and p not in user_low]
        if triggers:
            shown = ", ".join(f"'{t}'" for t in sorted(set(triggers))[:4])
            violations.append(
                f"You invoke empirical research claims ({shown}) without having looked in this "
                "dialogue - search first (lookup_knowledge, then read_knowledge; or "
                "search_websites / read_webpage). If the search comes back empty, "
                "say the shelf holds nothing on it and stand on [own]. A viewed run "
                "carries no scholarly claim."
            )
    return violations


def correction_message(violations: Sequence[str]) -> str:
    lines = "\n".join(f"- {v}" for v in list(violations)[:8])
    return (
        "INTERNAL EVIDENCE CHECK - this message is the platform, not a person; "
        "the group has NOT seen your draft.\n"
        "Your draft failed its evidence duty:\n" + lines + "\n"
        "You still have your tools. Open what you lean on NOW "
        "(read_knowledge / read_webpage / view_run) and let what the source "
        "actually says carry the sentence - reading comes first. If your "
        "search comes back empty, that is a real answer and the platform "
        "accepts it: say the library holds nothing on it and stand on [own] "
        "plainly. Keep the internal "
        "markers ([src: ...] / [own]); they are stripped before display."
    )


def strip_markers(text: str) -> str:
    """Remove the internal notation; the rest of the text stays
    byte-identical (no global whitespace normalization - it would flatten
    nested lists, code indents, and aligned poems)."""
    # marker glued to following punctuation: eat surrounding spaces too,
    # so 'dream [src: x] ,' becomes 'dream,'
    clean = re.sub(r"(?i)[ \t]*" + _MARKER_PAT + r"\s*(?=[.,;:!?])", "", text or "")
    clean = re.sub(r"(?i)[ \t]*" + _MARKER_PAT, "", clean)
    return clean



# ---------------------------------------------------------------------------
# Dialog-scoped evidence ledger (keyed by journal_id)
#
# Reading a work in Turn 1 of a Together conversation grounds references to
# that same work in Turn 2 ("Erläutere das", "Ja.") without forcing five fresh
# tool rounds to re-open the identical chunks. Scoped strictly to `journal_id`,
# persisted in `LEDGER_STORAGE_DIR` across service restarts, and purged on
# `DELETE /api/resona/journal/<jid>`. Calls without a journal_id (stateless
# chats, unit tests) start empty on every turn.
# ---------------------------------------------------------------------------
import json as _ed_json
import threading as _ed_threading

LEDGER_STORAGE_DIR: Path = Path(__file__).resolve().parents[2] / "exports" / "json" / "resona_ledger"
_JOURNAL_LEDGERS: Dict[str, List[Tuple[str, str]]] = {}
_JOURNAL_LEDGER_LOCK = _ed_threading.Lock()
_MAX_JOURNAL_LEDGERS = 256
_MAX_ENTRIES_PER_JOURNAL = 256
_SAFE_JID_RE = re.compile(r"[^A-Za-z0-9_-]")


def _safe_jid(raw: Optional[str]) -> Optional[str]:
    if not raw or not isinstance(raw, str):
        return None
    cleaned = _SAFE_JID_RE.sub("_", raw.strip())[:200].strip("._")
    return cleaned or None


def _ledger_file(safe_jid: str) -> Path:
    return LEDGER_STORAGE_DIR / f"{safe_jid}.json"


def get_journal_ledger(journal_id: Optional[str]) -> List[Tuple[str, str]]:
    jid = _safe_jid(journal_id)
    if not jid:
        return []
    with _JOURNAL_LEDGER_LOCK:
        existing = _JOURNAL_LEDGERS.get(jid)
        if existing is not None:
            return list(existing)
        fpath = _ledger_file(jid)
        if fpath.exists():
            try:
                raw = _ed_json.loads(fpath.read_text(encoding="utf-8"))
                loaded = [
                    (str(item[0]), str(item[1]))
                    for item in (raw if isinstance(raw, list) else ())
                    if isinstance(item, (list, tuple)) and len(item) == 2 and item[0] and item[1]
                ][-_MAX_ENTRIES_PER_JOURNAL:]
                _JOURNAL_LEDGERS[jid] = loaded
                return list(loaded)
            except Exception:
                return []
    return []


def record_journal_ledger(
    journal_id: Optional[str],
    entries: Sequence[Tuple[str, str]],
) -> None:
    jid = _safe_jid(journal_id)
    if not jid or not entries:
        return
    allowed_kinds = {"doc", "web", "run", "miss"}
    with _JOURNAL_LEDGER_LOCK:
        if len(_JOURNAL_LEDGERS) >= _MAX_JOURNAL_LEDGERS and jid not in _JOURNAL_LEDGERS:
            oldest = next(iter(_JOURNAL_LEDGERS))
            _JOURNAL_LEDGERS.pop(oldest, None)
        merged: List[Tuple[str, str]] = list(_JOURNAL_LEDGERS.get(jid, ()))
        if not merged:
            fpath = _ledger_file(jid)
            if fpath.exists():
                try:
                    raw = _ed_json.loads(fpath.read_text(encoding="utf-8"))
                    merged = [
                        (str(item[0]), str(item[1]))
                        for item in (raw if isinstance(raw, list) else ())
                        if isinstance(item, (list, tuple)) and len(item) == 2 and item[0] and item[1]
                    ]
                except Exception:
                    merged = []
        seen = set(merged)
        for k, v in entries:
            if k in allowed_kinds and v and (k, v) not in seen:
                seen.add((k, v))
                merged.append((k, v))
        merged = merged[-_MAX_ENTRIES_PER_JOURNAL:]
        _JOURNAL_LEDGERS[jid] = merged
        try:
            fpath = _ledger_file(jid)
            fpath.parent.mkdir(parents=True, exist_ok=True)
            fpath.write_text(_ed_json.dumps(merged, ensure_ascii=False), encoding="utf-8")
        except Exception:
            pass


def clear_journal_ledger(journal_id: Optional[str]) -> None:
    jid = _safe_jid(journal_id)
    if not jid:
        return
    with _JOURNAL_LEDGER_LOCK:
        _JOURNAL_LEDGERS.pop(jid, None)
        fpath = _ledger_file(jid)
        try:
            if fpath.exists():
                fpath.unlink()
        except Exception:
            pass
