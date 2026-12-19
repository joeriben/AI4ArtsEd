"""What a room worked out, in the form the board can lay it down.

The entities worked out are represented on the canvas beside the produced
media, if need be only as memory anchors. On Together's three-column stage
(2026-12-03), only readings actually referenced in the turn's reply are shown on
the centre table (deduplicated per work), while discarded exploratory readings
stay hidden.

Five kinds, and each one's back is written from a record that already exists:

  apparatus — a strategy kept in the repertoire (canvas_graph_library). Title,
      what it is for, the memo of this version, and the chain of steps.
  note      — something Resona wrote down for the group (remember). Its kind and
      its wording.
  document  — a work opened in the knowledge library (read_knowledge), keyed
      once per work (`doc:{doc_id}`). Title, authors, year and link from the
      library's own record, and the clean passage that was read without raw
      chunk or metadata headers. `link` is the address the card names under
      its title, the recorded `url` with a DOI written as its resolver link
      (knowledge_library.doc_card, 2026-12-08).
  page      — a page opened on the curated external sites (read_webpage). Its
      title and its link, and nothing of its body: that text belongs to whoever
      wrote it, and a card is a way back to it, not a copy of it.
  scenario  — a teaching scenario of the use reports opened in full
      (read_scenario). Its title, and on the back the scenario in the
      report's wording: setting, text, sequence, subject link; under it the
      instrument as the page names it in the conversation language, with its
      route, and as `source` the report's version and the scenario's number,
      which the board words in its own language. Whole, because no page of
      the platform shows the scenarios: the card is the one place the
      educator can read the scenario a proposal rests on (2026-11-15).

What a person brought in themselves already stands on the board as its own node
(resona.vue: a media box with no stream), and a run Resona opens is usually a
run the board is already showing. Those stay in the evidence ledger.
"""

import hashlib
import logging
import re
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)

# Safety ceiling matching knowledge_library.read(max_chars=12000). Passages,
# profiles, notes and strategy memos are preserved unclipped with their paragraph
# structure so card focus on Together can show the complete summary/passage;
# miniature shelf and stage cards apply CSS line-clamping only visually.
DETAIL_MAX_CHARS = 12000
EXCERPT_CHARS = DETAIL_MAX_CHARS
NAME_CHARS = 160
MAX_SHOWN_READINGS = 3

_CHUNK_TAG_RE = re.compile(r"\[§\s*[^\]]*?—\s*chunk\s+\d+\]\s*", re.IGNORECASE)
_SRC_TAG_RE = re.compile(r"\[\s*src\s*:\s*([^\]]+?)\s*\]", re.IGNORECASE)


def _clip(text: Any, n: int) -> str:
    s = " ".join(str(text or "").split())
    return s if len(s) <= n else s[: n - 1].rstrip() + "…"


def _clip_multiline(text: Any, n: int = DETAIL_MAX_CHARS) -> str:
    """Preserve paragraph and list breaks while bounding untrusted payload size."""
    raw = str(text or "").replace("\r\n", "\n").replace("\r", "\n")
    lines = [re.sub(r"[ \t]+$", "", ln) for ln in raw.split("\n")]
    s = re.sub(r"\n{3,}", "\n\n", "\n".join(lines)).strip()
    return s if len(s) <= n else s[: n - 1].rstrip() + "…"


def _clean_passage(raw: Any, title: Optional[str] = None) -> str:
    """Strip knowledge_library.read() metadata headers and [§ … — chunk N] tags,
    preserving paragraph and list breaks without arbitrary 700-char clipping."""
    text = str(raw or "").strip()
    if not text:
        return ""
    text = _CHUNK_TAG_RE.sub("", text)
    lines = text.splitlines()
    if "" in lines[:8]:
        first_blank = lines.index("")
        head = lines[:first_blank]
        if any(
            l.startswith(("TITLE:", "http://", "https://", "[Betreiber-Hinweis:", "[Seitenangaben:"))
            or " — " in l
            or (title and title.lower() in l.lower())
            for l in head
        ):
            lines = lines[first_blank + 1 :]
    cleaned = [
        l for l in lines
        if not l.strip().startswith("[Betreiber-Hinweis:")
        and not l.strip().startswith("[Seitenangaben:")
        and not l.strip().startswith("… (truncated at ")
    ]
    return _clip_multiline("\n".join(cleaned), DETAIL_MAX_CHARS)


def _fingerprint(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:12]


def _page_head(result: str) -> Dict[str, str]:
    """The title and link read_page prints as its first two lines.

    website_search.read_page opens every successful read with `PAGE: <title>`
    and `URL: <url>`; that is the tool's own contract with whoever reads it.
    A work from the Zotero collection adds `RECORD: <authors (year). …>`
    and `LINK: <the work's own address>`.
    """
    head = {}
    for line in str(result or "").splitlines()[:5]:
        if line.startswith("PAGE: ") and "title" not in head:
            head["title"] = line[6:].strip()
        elif line.startswith("URL: ") and "url" not in head:
            head["url"] = line[5:].strip()
        elif line.startswith("RECORD: ") and "record" not in head:
            head["record"] = line[8:].strip()
        elif line.startswith("LINK: ") and "link" not in head:
            head["link"] = line[6:].strip()
    return head


def from_tool_call(tool_name: str, tool_args: Dict[str, Any],
                   tool_result: Any,
                   language: Optional[str] = None) -> Optional[Dict[str, Any]]:
    """One card's worth of an entity this turn worked with, or None.

    Called for tool calls that did NOT return an error. Never raises: a card
    that cannot be written is a card the board does without. `language` is
    the conversation's; a scenario card names its instrument in it.
    """
    try:
        return _build(tool_name, tool_args or {}, tool_result, language)
    except Exception as e:  # noqa: BLE001 - a card must never break a turn
        logger.warning("[RESONA-ENTITY] could not write a card for %s: %s", tool_name, e)
        return None


def _build(tool_name: str, args: Dict[str, Any],
           result: Any, language: Optional[str] = None) -> Optional[Dict[str, Any]]:
    if tool_name == "canvas_graph_library":
        from my_app.services.tool_registry import take_kept_strategy
        rec = take_kept_strategy()
        if not rec:
            return None
        facts = [f"{rec['id']} · v{rec['version']}"]
        if rec.get("application_type"):
            facts.append(rec["application_type"])
        if rec.get("summary"):
            facts.append(rec["summary"])
        return {
            "kind": "apparatus",
            "key": f"strategy:{rec['id']}:v{rec['version']}",
            "name": _clip(rec.get("title"), NAME_CHARS),
            "detail": _clip_multiline(rec.get("memo") or rec.get("description"), DETAIL_MAX_CHARS),
            "facts": [_clip(f, 200) for f in facts],
        }

    if tool_name == "remember":
        content = str(args.get("content") or "").strip()
        if not content:
            return None
        kind = str(args.get("kind") or "").strip()
        # Internal memory mirror of a [[PLAN: ...]] or [[INQUIRY: ...]] block:
        # the draft itself stands on the board as a dedicated card, so emitting
        # a second note card for the identical text would duplicate it.
        if kind.lower() == "canvas_solution" and content.lower().startswith(
            ("plan ", "inquiry ", "forschungsentwurf ")
        ):
            return None
        out_note: Dict[str, Any] = {
            "kind": "note",
            "key": f"note:{kind}:{_fingerprint(content)}",
            "name": _clip(kind or content, NAME_CHARS),
            "detail": _clip_multiline(content, DETAIL_MAX_CHARS),
            "facts": [],
        }
        if kind:
            out_note["note_kind"] = kind
        return out_note

    if tool_name == "read_knowledge":
        doc_id = str(args.get("doc_id") or "").strip()
        if not doc_id:
            return None
        from my_app.services import knowledge_library as kl
        card = kl.doc_card(doc_id) or {}
        title = str(card.get("title") or doc_id)
        facts = []
        who = " · ".join(str(card[f]) for f in ("authors", "year")
                         if card.get(f))
        if who:
            facts.append(_clip(who, 240))
        quelle = str(card.get("quelle") or "").strip()
        url = str(card.get("url") or "").strip()
        if quelle:
            facts.append(_clip(quelle, 300))
        if url and url not in quelle:
            facts.append(_clip(url, 300))
        profile = _clip_multiline(card.get("card_md") or "", DETAIL_MAX_CHARS)
        # Keyed once per work (`doc:{doc_id}`): reading several sections of one
        # paper in the same turn never spawns duplicate cards on the table.
        out_doc: Dict[str, Any] = {
            "kind": "document",
            "key": f"doc:{doc_id}",
            "name": _clip(title, NAME_CHARS),
            "detail": _clean_passage(result, title=title),
            "facts": facts,
        }
        if profile:
            out_doc["profile"] = profile
        # Always sent, empty included: a re-read takes an address the library
        # no longer records off a card already on the board.
        out_doc["link"] = str(card.get("link") or "").strip()
        return out_doc

    if tool_name == "read_scenario":
        from my_app.services import platform_items as pi
        found = pi.scenario_by_id(args.get("id"))
        if not found:
            return None
        rec, scen = found
        num, sid = str(rec.get("number") or ""), str(scen.get("id") or "")
        detail = pi.scenario_card_text(scen)
        if not detail:
            return None
        version = pi.USE_REPORTS.get("version") or "unknown"
        route = str(rec.get("route") or "")
        names = (pi.item_for_route(route) or {}).get("names") or {}
        instrument = (names.get(language or "en") or names.get("en")
                      or rec.get("name") or "")
        return {
            "kind": "scenario",
            "key": f"scenario:{num}/{sid}",
            "name": _clip(scen.get("title") or f"{num}/{sid}", NAME_CHARS),
            "detail": detail,
            "facts": [_clip(f"{instrument} ({route})" if route else instrument, 200)],
            "source": {"version": str(version), "scenario": f"{num}/{sid}"},
        }

    if tool_name == "read_webpage":
        head = _page_head(str(result))
        url = head.get("url") or str(args.get("url") or "").strip()
        if not url:
            return None
        return {
            "kind": "page",
            "key": f"web:{url}",
            "name": _clip(head.get("title") or url, NAME_CHARS),
            "detail": "",
            "facts": [_clip(f, 200) for f in (url, head.get("record"), head.get("link")) if f],
        }

    return None


def merge_reading(existing: Dict[str, Any], incoming: Dict[str, Any]) -> Dict[str, Any]:
    """Merge a second section read of the same work into one entity record."""
    ex_d = str(existing.get("detail") or "").strip()
    in_d = str(incoming.get("detail") or "").strip()
    if not in_d or in_d == "…" or in_d in ex_d:
        return existing
    if not ex_d or ex_d == "…":
        return {**existing, "detail": in_d}
    return {**existing, "detail": _clip_multiline(f"{ex_d}\n\n{in_d}", DETAIL_MAX_CHARS)}


def _author_tokens(facts: List[str]) -> List[str]:
    if not facts:
        return []
    head = facts[0].split("·")[0].strip()
    if not head or head.startswith("http"):
        return []
    parts = re.split(r"[,&/;]|\band\b|\bund\b|\bet\s+al\.?", head, flags=re.IGNORECASE)
    tokens: List[str] = []
    for p in parts:
        words = [w.strip(".()'") for w in p.strip().split() if len(w.strip(".()'")) >= 3]
        if words:
            tokens.append(words[-1].lower())
    return tokens


def reading_relevance_score(entity: Dict[str, Any], raw_reply: str) -> int:
    """Positive score iff `raw_reply` (before marker stripping) actually uses `entity`.

    0 means the opened source/scenario/page was discarded in the final reply and
    must stay hidden rather than cluttering the table.
    """
    reply = (raw_reply or "").strip()
    if not reply:
        return 0
    low = reply.lower()
    src_refs = [m.strip().lower() for m in _SRC_TAG_RE.findall(reply)]
    key = str(entity.get("key") or "")
    kind = str(entity.get("kind") or "")
    name = str(entity.get("name") or "").strip()
    facts = entity.get("facts") or []

    # 1. Explicit [src: ...] citation marker
    if key.startswith("doc:"):
        doc_id = key[4:].lower()
        if doc_id and any(doc_id in ref for ref in src_refs):
            return 3
    elif key.startswith("web:"):
        url = key[4:].lower().rstrip("/")
        if url and (any(url in ref or ref in url for ref in src_refs if len(ref) >= 8) or url in low):
            return 3
    elif key.startswith("scenario:"):
        sid = key[9:].lower()
        if sid and (any(sid in ref for ref in src_refs) or sid in low):
            return 3

    # 2. Author surname mention (including German genitive -s) for documents
    if kind == "document":
        for surname in _author_tokens(facts):
            if re.search(r"(?<![\wÀ-ÿ])" + re.escape(surname) + r"s?(?![\wÀ-ÿ])", low):
                return 2

    # 3. Full work/scenario title mention (never loose single-word overlap,
    #    which falsely placed discarded social-work articles like Kosuch 2026
    #    on the table merely because the reply contained "Phasen" and "Modell").
    min_title_len = 6 if kind == "scenario" else 12
    if name and len(name) >= min_title_len and name.lower() in low:
        return 2
    if kind == "scenario" and facts:
        inst = facts[0].split("(")[0].strip().lower()
        if len(inst) >= 4 and inst in low:
            return 2

    return 0


def select_shown_readings(
    candidates: List[Dict[str, Any]],
    raw_reply: str,
    max_shown: int = MAX_SHOWN_READINGS,
) -> List[Dict[str, Any]]:
    """Keep only opened readings referenced in `raw_reply`, capped at `max_shown`."""
    scored = []
    for idx, ent in enumerate(candidates):
        sc = reading_relevance_score(ent, raw_reply)
        if sc > 0:
            scored.append((sc, idx, ent))
    scored.sort(key=lambda item: (-item[0], item[1]))
    chosen = sorted(scored[:max_shown], key=lambda item: item[1])
    return [ent for _, _, ent in chosen]
