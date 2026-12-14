#!/usr/bin/env python3
"""
Operator CLI for reviewing in-app beta feedback reports in lab.db and turning
confirmed technical items into sanitized GitHub issues (`gh issue create`).

All personal course-leader fields (user_id, display_name, email, username,
course_name) are stripped before any GitHub issue is created; known reporter
and course identifiers, Unicode/IDN/Punycode e-mail addresses and URL
query/fragment parts in diagnostic paths are redacted across title, body and
context.

Examples:
  venv/bin/python devserver/scripts/feedback_triage.py --list --status open
  venv/bin/python devserver/scripts/feedback_triage.py --sanitize 12
  venv/bin/python devserver/scripts/feedback_triage.py --create-issue 12 \
      --repo owner/repo --dry-run
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sqlite3
import subprocess
import sys
import unicodedata
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

_DEFAULT_DB = Path(__file__).resolve().parents[1] / "var" / "lab.db"

_HEX_DIGITS = frozenset("0123456789abcdefABCDEF")
_CJK_HANGUL_RANGES = (
    r"\u1100-\u11ff\u3040-\u30ff\u3130-\u318f\u3400-\u4dbf\u4e00-\u9fff"
    r"\ua960-\ua97f\uac00-\ud7af\ud7b0-\ud7ff\uf900-\ufaff\U00020000-\U0002fa1f"
)
_CJK_HANGUL_CHAR_RE = re.compile(rf"[{_CJK_HANGUL_RANGES}]")
_NON_CJK_WORD = rf"[^\W{_CJK_HANGUL_RANGES}]"

# Unicode- and IDN-safe e-mail matcher executed against a span-preserving
# percent-decoded and NFC-normalized projection of the input text. Separating
# non-CJK/Hangul and CJK/Hangul scripts prevents absorbing adjacent CJK/Hangul
# prose or particles while still covering CJK/Hangul local parts and IDN TLDs
# (e.g. .köln, .vermögensberater, .укр, .한국, Punycode) and excluding Retina
# asset filenames such as logo@2x.png.
_LOCAL_PART = (
    rf"(?:(?<!{_NON_CJK_WORD}){_NON_CJK_WORD}"
    rf"(?:(?:{_NON_CJK_WORD}|[.+-]){{0,128}}(?:{_NON_CJK_WORD}|[+-]))?"
    rf"|(?<![{_CJK_HANGUL_RANGES}])[{_CJK_HANGUL_RANGES}]"
    rf"(?:[{_CJK_HANGUL_RANGES}0-9._+-]{{0,128}}[{_CJK_HANGUL_RANGES}0-9_+-])?)"
)
_DOMAIN_LABEL = r"[^\W_]{1,63}(?:-+[^\W_]{1,63}){0,16}"
_TLD = (
    r"(?:"
    rf"xn--(?:[A-Za-z0-9]{{2,}}|[A-Za-z0-9]-[A-Za-z0-9]+)(?:-[A-Za-z0-9]+){{0,16}}(?!{_NON_CJK_WORD})"
    rf"|(?!xn--)[^\W\d_{_CJK_HANGUL_RANGES}]{{2,63}}(?!{_NON_CJK_WORD})"
    rf"|[{_CJK_HANGUL_RANGES}]{{2,63}}"
    r")"
)
_RETINA_ASSET_LOOKAHEAD = (
    r"(?![1-9](?:\.\d+)?x\.(?:png|jpe?g|webp|svg|gif|avif|ico)"
    r"(?![\w-]|\.\w))"
)
_EMAIL_RE = re.compile(
    _LOCAL_PART
    + r"@"
    + _RETINA_ASSET_LOOKAHEAD
    + _DOMAIN_LABEL
    + r"(?:\."
    + _DOMAIN_LABEL
    + r"){0,16}\."
    + _TLD,
    re.IGNORECASE | re.UNICODE,
)
_REPO_RE = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$")
_URL_RE = re.compile(r"https://github\.com/[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+/issues/[0-9]+")

_LEADING_PAREN_RE = re.compile(r"^(?:\s*[\(\[（【][^)\]）】]*[\)\]）】])+\s*")
_TRAILING_PAREN_RE = re.compile(r"(?:\s*[\(\[（【][^)\]）】]*[\)\]）】])+\s*$")
_QUOTE_STRIP_CHARS = "\"'«»„“”‚‘’ \t\r\n"

_TITLE_PREFIX_RE = re.compile(
    r"^(?:(?:prof\.?|jun\.-prof\.?|apl\.|dr\.?|pd|dipl\.-\w+\.?|"
    r"rer\.?|nat\.?|phil\.?|med\.?|jur\.?|iur\.?|ing\.?|habil\.?|h\.c\.|"
    r"st[rd]\.?|ostr\.?|stdir\.?|frau|herr|mr\.?|mrs\.?|ms\.?|mx\.?|"
    r"mme\.?|mlle\.?|sra?\.?|srta\.?|doç\.?|проф\.?|доц\.?)\s+)+",
    re.IGNORECASE | re.UNICODE,
)
_CJK_TITLE_SUFFIX_RE = re.compile(
    r"(?:\s*(?:선생님|교수님|강사님|원장님|조교님|박사님|교수|강사|교사|선생|관리자|원장|조교|박사|"
    r"老師|老师|教授|主任|助教|管理員|管理员|博士|講師|讲师|教師|教师|先生|女士))+$"
)
_NAME_TOKEN_RE = re.compile(r"[^\W\d_]+(?:-[^\W\d_]+)*", re.UNICODE)
_LOCAL_SPLIT_RE = re.compile(r"[._+-]+")
_HYPHEN_SPLIT_RE = re.compile(r"-+")
_CONTROL_CHAR_RE = re.compile(r"[\x00-\x1f\x7f]")

_GERMAN_ASCII_MAP = str.maketrans({
    "ä": "ae", "ö": "oe", "ü": "ue", "ß": "ss",
    "Ä": "Ae", "Ö": "Oe", "Ü": "Ue", "ẞ": "ss",
})
_GERMAN_REVERSE_RE = re.compile(r"ae|oe|ue|ss", re.IGNORECASE)
_GERMAN_REVERSE_MAP = {"ae": "ä", "oe": "ö", "ue": "ü", "ss": "ß"}
_EXTRA_ASCII_MAP = str.maketrans({
    "ß": "ss", "ẞ": "ss",
    "ı": "i", "İ": "I",
    "ł": "l", "Ł": "L",
    "ø": "o", "Ø": "O",
    "đ": "d", "Đ": "D",
    "æ": "ae", "Æ": "Ae",
    "œ": "oe", "Œ": "Oe",
})

# Generic role labels, honorifics, placeholder words, school/platform domain
# nouns and common particles that must not be redacted as standalone tokens in
# normal technical prose.
_NON_PII_TOKENS = frozenset({
    # Placeholder vocabulary
    "course", "courses", "email", "redacted", "reporter",
    # Platform, technical & UI terms
    "account", "admin", "administrator", "anmeldung", "atelier", "audio",
    "beta", "bild", "bilder", "board", "bug", "canvas", "chat", "contact",
    "datenschutz", "demo", "design", "dialog", "error", "errors", "export",
    "feedback", "flow", "github", "guest", "help", "hilfe", "idea", "idee",
    "image", "images", "info", "issue", "issues", "konto", "kontakt", "lab",
    "labor", "login", "mail", "medien", "meldung", "meldungen", "noreply",
    "office", "platform", "plattform", "privacy", "projekt", "prompt",
    "prompts", "report", "resona", "rueckmeldung", "rückmeldung", "service",
    "settings", "staff", "studio", "support", "system", "team", "test",
    "text", "ticket", "tickets", "together", "upload", "usage", "user",
    "video", "werkstatt",
    # School, academic & course generic nouns
    "bibliothek", "bildung", "class", "dekanat", "dozent", "dozentin", "edu",
    "education", "educator", "fach", "fachschaft", "gast", "gruppe", "klasse",
    "kunst", "kurs", "kurse", "kursleitung", "leader", "lehre", "lehrer",
    "lehrerin", "lehrkraft", "lehrstuhl", "leitung", "musik", "poststelle",
    "presse", "redaktion", "school", "schule", "sekretariat", "seminar",
    "teacher", "theater", "uni", "universitaet", "universität", "university",
    "verwaltung", "workshop",
    # Titles, honorifics, particles & common function words
    "apl", "auf", "aus", "bei", "das", "dem", "den", "der", "des", "die",
    "dipl", "doç", "dr", "drei", "ein", "eine", "eins", "for", "frau", "from",
    "fuer", "für", "habil", "herr", "ing", "iur", "jur", "kurz", "med",
    "mit", "mlle", "mme", "mr", "mrs", "ms", "mx", "nat", "ostr", "pd",
    "phil", "prof", "rer", "sra", "srta", "std", "stdir", "str", "the",
    "und", "van", "von", "with", "zum", "zur", "zwei",
    # Multilingual generic educator / admin role nouns & titles
    "선생님", "교수님", "강사님", "원장님", "조교님", "박사님",
    "교수", "강사", "교사", "선생", "관리자", "원장", "조교", "박사",
    "老師", "老师", "教授", "主任", "助教", "管理員", "管理员",
    "博士", "講師", "讲师", "教師", "教师", "先生", "女士",
    "учитель", "викладач", "преподавател", "вчитель", "вчителька",
    "проф", "доц",
    "professeur", "enseignant", "enseignante",
    "profesor", "profesora", "docente", "maestro", "maestra",
    "öğretmen", "ogretmen", "hoca", "hocam",
})

_CATEGORY_LABELS = {
    "bug": "Bug",
    "usage": "Usage",
    "idea": "Idea",
}
_SAFE_CONTEXT_KEYS = (
    "path",
    "view_type",
    "safety_level",
    "active_models",
    "last_run_id",
    "viewport",
    "user_agent",
    "locale",
    "timestamp",
)


def resolve_db_path(explicit: Optional[str] = None) -> Path:
    if explicit:
        return Path(explicit)
    env = os.environ.get("AI4ARTSED_DB_PATH")
    if env:
        return Path(env)
    return _DEFAULT_DB


def _connect(db_path: Path) -> sqlite3.Connection:
    con = sqlite3.connect(str(db_path))
    con.row_factory = sqlite3.Row
    return con


def list_reports(db_path: Path, status: Optional[str] = None) -> List[Dict[str, Any]]:
    with _connect(db_path) as con:
        sql = (
            "SELECT f.id, f.user_id, u.display_name AS user_display_name, "
            "       COALESCE(u.email, u.username) AS user_identifier, "
            "       f.course_id, c.name AS course_name, f.category, f.message, "
            "       f.screenshot_path, f.context_json, f.status, "
            "       f.github_issue_url, f.admin_note, f.created_at "
            "FROM feedback_reports f "
            "LEFT JOIN users u ON u.id = f.user_id "
            "LEFT JOIN courses c ON c.id = f.course_id "
        )
        params: List[Any] = []
        if status:
            sql += "WHERE f.status = ? "
            params.append(status)
        sql += "ORDER BY f.created_at DESC, f.id DESC"
        rows = con.execute(sql, params).fetchall()

    out: List[Dict[str, Any]] = []
    for row in rows:
        item = dict(row)
        try:
            ctx = json.loads(item.pop("context_json") or "{}")
            if not isinstance(ctx, dict):
                ctx = {}
        except ValueError:
            ctx = {}
        item["context"] = ctx
        item["has_screenshot"] = bool(item.pop("screenshot_path"))
        out.append(item)
    return out


def fetch_report(db_path: Path, report_id: int) -> Optional[Dict[str, Any]]:
    """Fetch a single report plus private reporter/course strings for redaction only."""
    with _connect(db_path) as con:
        row = con.execute(
            "SELECT f.id, f.user_id, f.category, f.message, f.screenshot_path, "
            "       f.context_json, f.status, f.github_issue_url, f.admin_note, "
            "       f.created_at, "
            "       u.display_name AS _reporter_display_name, "
            "       u.username AS _reporter_username, "
            "       u.email AS _reporter_email, "
            "       c.name AS _course_name "
            "FROM feedback_reports f "
            "LEFT JOIN users u ON u.id = f.user_id "
            "LEFT JOIN courses c ON c.id = f.course_id "
            "WHERE f.id = ?",
            (report_id,),
        ).fetchone()
        if row is None:
            return None

        course_names: List[str] = []
        if row["_course_name"]:
            course_names.append(str(row["_course_name"]))
        if row["user_id"] is not None:
            try:
                led_rows = con.execute(
                    "SELECT c.name FROM course_educators ce "
                    "JOIN courses c ON c.id = ce.course_id "
                    "WHERE ce.user_id = ?",
                    (row["user_id"],),
                ).fetchall()
                for led in led_rows:
                    if led["name"] and str(led["name"]) not in course_names:
                        course_names.append(str(led["name"]))
            except sqlite3.OperationalError:
                pass

    item: Dict[str, Any] = {
        "id": row["id"],
        "category": row["category"],
        "message": row["message"],
        "status": row["status"],
        "github_issue_url": row["github_issue_url"],
        "admin_note": row["admin_note"],
        "created_at": row["created_at"],
    }
    try:
        ctx = json.loads(row["context_json"] or "{}")
        if not isinstance(ctx, dict):
            ctx = {}
    except ValueError:
        ctx = {}
    item["context"] = ctx
    item["has_screenshot"] = bool(row["screenshot_path"])
    # Stored under a private key solely for redaction before public issue export.
    item["_redaction"] = {
        "display_name": row["_reporter_display_name"] or "",
        "username": row["_reporter_username"] or "",
        "email": row["_reporter_email"] or "",
        "courses": course_names,
    }
    return item


def _nfc(value: str) -> str:
    return unicodedata.normalize("NFC", value)


def _strip_path_query(path: str) -> str:
    """Remove any ?query or #fragment component from a diagnostic route path."""
    return re.split(r"[?#]", path or "", maxsplit=1)[0].strip()


def _is_cjk_or_hangul_char(ch: str) -> bool:
    return bool(ch and _CJK_HANGUL_CHAR_RE.match(ch))


def _contains_cjk_or_hangul(term: str) -> bool:
    return bool(_CJK_HANGUL_CHAR_RE.search(term))


def _strip_name_affixes(value: str) -> str:
    """Strip outer quotes, parenthetical tags, academic prefixes and CJK/Hangul suffix titles."""
    cur = value.strip(_QUOTE_STRIP_CHARS)
    for _ in range(4):
        nxt = cur.strip(_QUOTE_STRIP_CHARS)
        nxt = _LEADING_PAREN_RE.sub("", nxt).strip(_QUOTE_STRIP_CHARS)
        nxt = _TRAILING_PAREN_RE.sub("", nxt).strip(_QUOTE_STRIP_CHARS)
        nxt = _TITLE_PREFIX_RE.sub("", nxt).strip(_QUOTE_STRIP_CHARS)
        nxt = _CJK_TITLE_SUFFIX_RE.sub("", nxt).strip(_QUOTE_STRIP_CHARS)
        if nxt == cur:
            break
        cur = nxt
    return cur


def _is_redactable_term(term: str, *, default_min_len: int = 3) -> bool:
    if not term:
        return False
    min_len = 2 if _contains_cjk_or_hangul(term) else default_min_len
    if len(term) < min_len:
        return False
    if term.lower() in _NON_PII_TOKENS:
        return False
    if not any(ch.isalpha() for ch in term):
        return False
    return True


def _is_redactable_composite(
    term: str, split_re: re.Pattern[str], *, default_min_len: int = 3
) -> bool:
    """Reject composite tokens whose parts are all generic/non-PII (e.g. kunst-kurs)."""
    if not _is_redactable_term(term, default_min_len=default_min_len):
        return False
    if split_re.search(term):
        parts = [p.strip() for p in split_re.split(term) if p.strip()]
        if parts and not any(_is_redactable_term(p, default_min_len=3) for p in parts):
            return False
    return True


def _fold_latin_diacritics(value: str) -> str:
    """Fold Latin diacritics to ASCII while leaving non-Latin scripts untouched."""
    mapped = value.translate(_EXTRA_ASCII_MAP)
    out: List[str] = []
    for ch in mapped:
        if ord(ch) < 128:
            out.append(ch)
            continue
        decomposed = unicodedata.normalize("NFKD", ch)
        base = "".join(c for c in decomposed if unicodedata.category(c) != "Mn")
        if base and all(("A" <= c <= "Z") or ("a" <= c <= "z") for c in base):
            out.append(base)
        else:
            out.append(ch)
    return _nfc("".join(out))


def _german_reverse_umlaut_variants(value: str) -> List[str]:
    """Generate German umlaut/ß counterparts from ASCII digraphs (ae/oe/ue/ss)."""
    matches = list(_GERMAN_REVERSE_RE.finditer(value))
    if not matches:
        return []

    def _apply(indices: Sequence[int]) -> str:
        idx_set = set(indices)
        out: List[str] = []
        pos = 0
        for i, m in enumerate(matches):
            out.append(value[pos:m.start()])
            if i in idx_set:
                repl = _GERMAN_REVERSE_MAP[m.group(0).lower()]
                if m.group(0)[0].isupper() and repl != "ß":
                    repl = repl.upper()
                out.append(repl)
            else:
                out.append(m.group(0))
            pos = m.end()
        out.append(value[pos:])
        return _nfc("".join(out))

    variants: List[str] = []
    seen = {value.lower()}

    def _push(candidate: str) -> None:
        if candidate and candidate.lower() not in seen:
            seen.add(candidate.lower())
            variants.append(candidate)

    n = len(matches)
    if n <= 4:
        for mask in range(1, 1 << n):
            chosen = [i for i in range(n) if mask & (1 << i)]
            _push(_apply(chosen))
    else:
        _push(_apply(list(range(n))))
        for digraph in ("ae", "oe", "ue", "ss"):
            chosen = [i for i, m in enumerate(matches) if m.group(0).lower() == digraph]
            if chosen:
                _push(_apply(chosen))
    return variants


def _transliterate_variants(value: str, *, reverse_german: bool = False) -> List[str]:
    """Generate ASCII transliterations and optional reverse German umlaut variants."""
    variants: List[str] = []
    seen = {value.lower()}
    has_de_umlaut = any(ch in "äöüÄÖÜ" for ch in value)

    de_folded = _fold_latin_diacritics(value.translate(_GERMAN_ASCII_MAP))
    if de_folded and de_folded.lower() not in seen:
        seen.add(de_folded.lower())
        variants.append(de_folded)

    plain_folded = _fold_latin_diacritics(value)
    if (
        plain_folded
        and plain_folded.lower() not in seen
        and (not has_de_umlaut or len(plain_folded) >= 4)
    ):
        seen.add(plain_folded.lower())
        variants.append(plain_folded)

    if reverse_german:
        for rev in _german_reverse_umlaut_variants(value):
            if rev.lower() not in seen:
                seen.add(rev.lower())
                variants.append(rev)
    return variants


def _decode_percent_once_with_spans(
    chars: Sequence[str], spans: Sequence[Tuple[int, int]]
) -> Tuple[List[str], List[Tuple[int, int]], bool]:
    """Decode valid UTF-8 %HH byte runs while preserving exact original source spans."""
    n = len(chars)
    out_chars: List[str] = []
    out_spans: List[Tuple[int, int]] = []
    changed = False
    i = 0

    while i < n:
        if (
            chars[i] == "%"
            and i + 2 < n
            and chars[i + 1] in _HEX_DIGITS
            and chars[i + 2] in _HEX_DIGITS
        ):
            byte_vals = bytearray()
            triplet_spans: List[Tuple[int, int]] = []
            j = i
            while (
                j + 2 < n
                and chars[j] == "%"
                and chars[j + 1] in _HEX_DIGITS
                and chars[j + 2] in _HEX_DIGITS
            ):
                byte_vals.append(int(chars[j + 1] + chars[j + 2], 16))
                triplet_spans.append((spans[j][0], spans[j + 2][1]))
                j += 3

            p = 0
            m = len(byte_vals)
            while p < m:
                b0 = byte_vals[p]
                if b0 < 0x80:
                    need = 1
                elif 0xC2 <= b0 <= 0xDF:
                    need = 2
                elif 0xE0 <= b0 <= 0xEF:
                    need = 3
                elif 0xF0 <= b0 <= 0xF4:
                    need = 4
                else:
                    need = 0

                decoded_ch: Optional[str] = None
                if need and p + need <= m:
                    try:
                        decoded_ch = bytes(byte_vals[p : p + need]).decode("utf-8")
                    except UnicodeDecodeError:
                        decoded_ch = None

                if decoded_ch is not None and len(decoded_ch) == 1:
                    out_chars.append(decoded_ch)
                    out_spans.append((triplet_spans[p][0], triplet_spans[p + need - 1][1]))
                    changed = True
                    p += need
                else:
                    raw_idx = i + p * 3
                    for k in range(3):
                        out_chars.append(chars[raw_idx + k])
                        out_spans.append(spans[raw_idx + k])
                    p += 1
            i = j
        else:
            out_chars.append(chars[i])
            out_spans.append(spans[i])
            i += 1

    return out_chars, out_spans, changed


def _is_hangul_jamo_continuation(prev_ch: str, ch: str) -> bool:
    po = ord(prev_ch)
    co = ord(ch)
    if 0x1160 <= co <= 0x11A7 and 0x1100 <= po <= 0x115F:
        return True
    if 0x11A8 <= co <= 0x11FF and (
        0x1160 <= po <= 0x11A7
        or (0xAC00 <= po <= 0xD7A3 and (po - 0xAC00) % 28 == 0)
    ):
        return True
    return False


def _nfc_with_spans(
    chars: Sequence[str], spans: Sequence[Tuple[int, int]]
) -> Tuple[str, List[Tuple[int, int]]]:
    """Normalize characters to NFC while preserving exact source spans."""
    n = len(chars)
    out_chars: List[str] = []
    out_spans: List[Tuple[int, int]] = []
    i = 0
    while i < n:
        j = i + 1
        while j < n and (
            unicodedata.combining(chars[j]) != 0
            or _is_hangul_jamo_continuation(chars[j - 1], chars[j])
        ):
            j += 1
        if j == i + 1:
            norm = unicodedata.normalize("NFC", chars[i])
            for c in norm:
                out_chars.append(c)
                out_spans.append(spans[i])
        else:
            chunk = "".join(chars[i:j])
            norm = unicodedata.normalize("NFC", chunk)
            if norm == chunk:
                for k in range(i, j):
                    out_chars.append(chars[k])
                    out_spans.append(spans[k])
            else:
                merged_span = (spans[i][0], spans[j - 1][1])
                for c in norm:
                    out_chars.append(c)
                    out_spans.append(merged_span)
        i = j
    return "".join(out_chars), out_spans


def _project_for_matching(raw: str) -> Tuple[str, List[Tuple[int, int]]]:
    """Build a percent-decoded (up to 2 passes), NFC-normalized view mapped to `raw`."""
    if "%" not in raw:
        return raw, [(i, i + 1) for i in range(len(raw))]
    chars = list(raw)
    spans = [(i, i + 1) for i in range(len(raw))]
    for _ in range(2):
        chars, spans, changed = _decode_percent_once_with_spans(chars, spans)
        if not changed or "%" not in chars:
            break
    return _nfc_with_spans(chars, spans)


def _build_term_pattern(
    term: str, *, flexible_space: bool = False
) -> re.Pattern[str]:
    if flexible_space:
        parts = [re.escape(part) for part in term.split()]
        body = r"(?:\s|\+)+".join(parts)
    else:
        body = re.escape(term)
    prefix = (
        rf"(?<!{_NON_CJK_WORD})"
        if (term and (term[0].isalnum() or term[0] == "_") and not _is_cjk_or_hangul_char(term[0]))
        else ""
    )
    suffix = (
        rf"(?!{_NON_CJK_WORD})"
        if (term and (term[-1].isalnum() or term[-1] == "_") and not _is_cjk_or_hangul_char(term[-1]))
        else ""
    )
    return re.compile(prefix + body + suffix, re.IGNORECASE | re.UNICODE)


def _collect_redaction_rules(
    report: Dict[str, Any],
) -> Tuple[List[Tuple[re.Pattern[str], str]], List[Tuple[re.Pattern[str], str]]]:
    """Build (email_rules, entity_rules) from private/known reporter & course fields."""
    private = report.get("_redaction") if isinstance(report.get("_redaction"), dict) else {}

    emails: List[str] = []
    display_names: List[str] = []
    usernames: List[str] = []
    courses: List[str] = []

    def _add(target: List[str], val: Any) -> None:
        if isinstance(val, str):
            norm = re.sub(r"\s+", " ", _CONTROL_CHAR_RE.sub("", _nfc(val))).strip()
            if norm and norm not in target:
                target.append(norm)

    def _add_identity_field(target: List[str], val: Any) -> None:
        if not isinstance(val, str):
            return
        norm = re.sub(r"\s+", " ", _CONTROL_CHAR_RE.sub("", _nfc(val))).strip()
        if not norm:
            return
        if "@" in norm:
            embedded = list(_EMAIL_RE.finditer(norm))
            if embedded:
                for m in embedded:
                    _add(emails, m.group(0))
                remainder = re.sub(
                    r"<\s*" + _EMAIL_RE.pattern + r"\s*>",
                    " ",
                    norm,
                    flags=_EMAIL_RE.flags,
                )
                remainder = _EMAIL_RE.sub(" ", remainder)
                remainder = re.sub(r'[<>\"\'«»„“”‚‘’,;]+', " ", remainder)
                remainder = re.sub(r"\(\s*\)|\[\s*\]", " ", remainder)
                remainder = re.sub(r"\s+", " ", remainder).strip()
                if remainder:
                    _add(target, remainder)
                return
            _add(emails, norm.strip('<>()[]"\' '))
            return
        _add(target, norm)

    _add_identity_field(display_names, private.get("email"))
    _add_identity_field(display_names, report.get("email"))
    _add_identity_field(display_names, report.get("user_email"))
    _add_identity_field(usernames, report.get("user_identifier"))

    _add_identity_field(display_names, private.get("display_name"))
    _add_identity_field(display_names, report.get("user_display_name"))
    _add_identity_field(display_names, report.get("display_name"))

    _add_identity_field(usernames, private.get("username"))
    _add_identity_field(usernames, report.get("username"))
    _add_identity_field(usernames, report.get("user_username"))

    raw_courses = private.get("courses")
    if isinstance(raw_courses, Iterable) and not isinstance(raw_courses, (str, bytes)):
        for c in raw_courses:
            _add(courses, c)
    _add(courses, report.get("course_name"))

    email_terms: List[str] = []
    for em in emails:
        email_terms.append(em)
        local = em.split("@", 1)[0].strip()
        if _is_redactable_composite(local, _LOCAL_SPLIT_RE, default_min_len=4):
            _add(usernames, local)
        if _LOCAL_SPLIT_RE.search(local):
            for part in _LOCAL_SPLIT_RE.split(local):
                if _is_redactable_term(part, default_min_len=4):
                    _add(usernames, part)

    email_terms.sort(key=len, reverse=True)
    email_rules = [(_build_term_pattern(term), "[redacted-email]") for term in email_terms]

    entity_specs: List[Tuple[str, str, bool]] = []
    seen_specs: set[Tuple[str, str, bool]] = set()

    def _push_entity(term: str, placeholder: str, *, flexible_space: bool = False) -> None:
        key = (term.lower(), placeholder, flexible_space)
        if key not in seen_specs:
            seen_specs.add(key)
            entity_specs.append((term, placeholder, flexible_space))

    def _push_term_with_variants(
        term: str,
        placeholder: str,
        *,
        flexible_space: bool = False,
        default_min_len: int = 3,
        reverse_german: bool = False,
    ) -> None:
        if not _is_redactable_term(term, default_min_len=default_min_len):
            return
        _push_entity(term, placeholder, flexible_space=flexible_space)
        for variant in _transliterate_variants(term, reverse_german=reverse_german):
            if _is_redactable_term(variant, default_min_len=default_min_len):
                _push_entity(variant, placeholder, flexible_space=flexible_space and (" " in variant))

    def _push_cjk_compact_variants(value: str, placeholder: str) -> None:
        if " " not in value:
            return
        ws_parts = [p for p in value.split() if p]
        while ws_parts and ws_parts[0].lower() in _NON_PII_TOKENS:
            ws_parts.pop(0)
        while ws_parts and ws_parts[-1].lower() in _NON_PII_TOKENS:
            ws_parts.pop()
        if (
            len(ws_parts) >= 2
            and all(_is_cjk_or_hangul_char(ch) for part in ws_parts for ch in part)
            and all(part.lower() not in _NON_PII_TOKENS for part in ws_parts)
        ):
            _push_term_with_variants("".join(ws_parts), placeholder)
            _push_term_with_variants(" ".join(ws_parts), placeholder, flexible_space=True)

    for name in display_names:
        if _is_redactable_composite(name, _LOCAL_SPLIT_RE, default_min_len=3):
            _push_term_with_variants(
                name, "[redacted-reporter]", flexible_space=" " in name, reverse_german=True
            )

        stripped = _strip_name_affixes(name)
        if (
            stripped
            and stripped != name
            and _is_redactable_composite(stripped, _LOCAL_SPLIT_RE, default_min_len=3)
        ):
            _push_term_with_variants(
                stripped,
                "[redacted-reporter]",
                flexible_space=" " in stripped,
                reverse_german=True,
            )

        base_name = stripped or name
        _push_cjk_compact_variants(base_name, "[redacted-reporter]")

        for tok in _NAME_TOKEN_RE.findall(base_name):
            if "-" in tok:
                if _is_redactable_composite(tok, _HYPHEN_SPLIT_RE, default_min_len=3):
                    _push_term_with_variants(tok, "[redacted-reporter]", reverse_german=True)
                for part in tok.split("-"):
                    _push_term_with_variants(part, "[redacted-reporter]", reverse_german=True)
            else:
                _push_term_with_variants(tok, "[redacted-reporter]", reverse_german=True)
                tok_stripped = _CJK_TITLE_SUFFIX_RE.sub("", tok).strip()
                if tok_stripped and tok_stripped != tok:
                    _push_term_with_variants(tok_stripped, "[redacted-reporter]")

    for uname in usernames:
        if _is_redactable_composite(uname, _LOCAL_SPLIT_RE, default_min_len=3):
            _push_term_with_variants(
                uname, "[redacted-reporter]", flexible_space=" " in uname, reverse_german=True
            )
        uname_stripped = _strip_name_affixes(uname)
        if (
            uname_stripped
            and uname_stripped != uname
            and _is_redactable_composite(uname_stripped, _LOCAL_SPLIT_RE, default_min_len=3)
        ):
            _push_term_with_variants(
                uname_stripped,
                "[redacted-reporter]",
                flexible_space=" " in uname_stripped,
                reverse_german=True,
            )
        uname_base = uname_stripped or uname
        _push_cjk_compact_variants(uname_base, "[redacted-reporter]")
        if _LOCAL_SPLIT_RE.search(uname_base) or " " in uname_base:
            for part in re.split(r"[\s._+-]+", uname_base):
                _push_term_with_variants(
                    part, "[redacted-reporter]", default_min_len=4, reverse_german=True
                )

    for course in courses:
        _push_term_with_variants(
            course, "[redacted-course]", flexible_space=" " in course, reverse_german=True
        )
        _push_cjk_compact_variants(course, "[redacted-course]")

    entity_specs.sort(key=lambda spec: len(spec[0]), reverse=True)
    entity_rules = [
        (_build_term_pattern(term, flexible_space=flex), placeholder)
        for term, placeholder, flex in entity_specs
    ]
    return email_rules, entity_rules


def _has_latin_combining_trailer(proj_text: str, end: int) -> bool:
    return end < len(proj_text) and (0x0300 <= ord(proj_text[end]) <= 0x036F)


def redact_text(
    text: str,
    *,
    email_rules: Optional[Sequence[Tuple[re.Pattern[str], str]]] = None,
    entity_rules: Optional[Sequence[Tuple[re.Pattern[str], str]]] = None,
) -> str:
    """Redact e-mail addresses and known reporter/course strings before public export."""
    raw = _nfc(text or "")
    if not raw:
        return ""

    proj_text, proj_spans = _project_for_matching(raw)
    claimed: List[Tuple[int, int, str]] = []

    def _claim(pattern: re.Pattern[str], placeholder: str) -> None:
        for m in pattern.finditer(proj_text):
            m_start, m_end = m.start(), m.end()
            if m_start >= m_end:
                continue
            if _has_latin_combining_trailer(proj_text, m_end):
                continue
            raw_start = proj_spans[m_start][0]
            raw_end = proj_spans[m_end - 1][1]
            if any(
                not (raw_end <= c_start or raw_start >= c_end)
                for c_start, c_end, _ in claimed
            ):
                continue
            claimed.append((raw_start, raw_end, placeholder))

    # Match full Unicode/IDN e-mail addresses first so shorter known e-mail rules
    # cannot truncate longer subdomain addresses (e.g. info@stadt.de.archiv.koeln).
    if "@" in proj_text:
        _claim(_EMAIL_RE, "[redacted-email]")
    for pattern, placeholder in email_rules or ():
        _claim(pattern, placeholder)
    for pattern, placeholder in entity_rules or ():
        _claim(pattern, placeholder)

    if not claimed:
        return raw.strip()

    claimed.sort(key=lambda item: item[0])
    out: List[str] = []
    pos = 0
    for start, end, placeholder in claimed:
        out.append(raw[pos:start])
        out.append(placeholder)
        pos = end
    out.append(raw[pos:])
    return "".join(out).strip()


def build_sanitized_issue(
    report: Dict[str, Any],
    *,
    title_override: Optional[str] = None,
) -> Tuple[str, str]:
    """Build a sanitized (title, body) pair containing zero personal reporter data."""
    email_rules, entity_rules = _collect_redaction_rules(report)
    category = str(report.get("category") or "bug").lower()
    cat_label = _CATEGORY_LABELS.get(category, category.capitalize())
    cleaned_message = redact_text(
        str(report.get("message") or ""),
        email_rules=email_rules,
        entity_rules=entity_rules,
    )
    first_line = next((ln.strip() for ln in cleaned_message.splitlines() if ln.strip()), "")
    if title_override:
        title = redact_text(
            title_override,
            email_rules=email_rules,
            entity_rules=entity_rules,
        )[:140]
    else:
        snippet = first_line[:90] + ("…" if len(first_line) > 90 else "")
        title = f"[{cat_label}] {snippet}" if snippet else f"[{cat_label}] In-app report #{report['id']}"

    ctx = report.get("context") if isinstance(report.get("context"), dict) else {}
    ctx_lines: List[str] = []
    for key in _SAFE_CONTEXT_KEYS:
        val = ctx.get(key)
        if val is None or val == "" or val == []:
            continue
        if isinstance(val, list):
            rendered = ", ".join(
                redact_text(str(v), email_rules=email_rules, entity_rules=entity_rules)
                for v in val
            )
        else:
            raw_val = _strip_path_query(str(val)) if key == "path" else str(val)
            if not raw_val:
                continue
            rendered = redact_text(raw_val, email_rules=email_rules, entity_rules=entity_rules)
        if rendered:
            ctx_lines.append(f"- **{key}:** `{rendered}`")

    lines = [
        f"Sanitized transfer from in-app feedback report `#{report['id']}` (no personal reporter data).",
        "",
        "## Report",
        "",
        f"- **Category:** `{category}`",
        f"- **Reported at:** `{report.get('created_at') or ''}`",
        f"- **Screenshot attached (server-local):** `{'yes' if report.get('has_screenshot') else 'no'}`",
        "",
        cleaned_message,
    ]
    if ctx_lines:
        lines.extend(["", "## Diagnostic Context", "", *ctx_lines])
    body = "\n".join(lines).strip() + "\n"
    return title, body


def create_github_issue(
    db_path: Path,
    report_id: int,
    repo: str,
    *,
    title_override: Optional[str] = None,
    labels: Optional[List[str]] = None,
    dry_run: bool = False,
) -> Dict[str, Any]:
    if not _REPO_RE.match(repo):
        raise ValueError(f"invalid GitHub repository slug: {repo!r}")
    report = fetch_report(db_path, report_id)
    if report is None:
        raise LookupError(f"feedback report #{report_id} not found")

    title, body = build_sanitized_issue(report, title_override=title_override)
    cmd = [
        "gh",
        "issue",
        "create",
        f"--repo={repo}",
        f"--title={title}",
        f"--body={body}",
    ]
    for label in labels or []:
        cleaned_label = label.strip()
        if cleaned_label:
            cmd.append(f"--label={cleaned_label}")

    if dry_run:
        return {"dry_run": True, "repo": repo, "title": title, "body": body, "command": cmd}

    proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if proc.returncode != 0:
        raise RuntimeError(
            f"gh issue create failed (exit {proc.returncode}): {(proc.stderr or proc.stdout).strip()}"
        )
    match = _URL_RE.search(proc.stdout or "")
    if not match:
        raise RuntimeError(f"could not parse GitHub issue URL from gh output: {proc.stdout!r}")
    issue_url = match.group(0)

    with _connect(db_path) as con:
        con.execute(
            "UPDATE feedback_reports SET github_issue_url = ?, status = 'issue_created' WHERE id = ?",
            (issue_url, report_id),
        )
        con.commit()

    return {"dry_run": False, "repo": repo, "report_id": report_id, "github_issue_url": issue_url}


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Triage ATELIER in-app feedback reports.")
    parser.add_argument("--db", help="Path to lab.db (defaults to AI4ARTSED_DB_PATH or devserver/var/lab.db)")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--list", action="store_true", help="List reports from lab.db")
    group.add_argument("--sanitize", type=int, metavar="ID", help="Print sanitized issue preview for report ID")
    group.add_argument("--create-issue", type=int, metavar="ID", help="Create sanitized GitHub issue for report ID")
    parser.add_argument("--status", choices=["open", "triaged", "issue_created", "resolved"], help="Filter --list by status")
    parser.add_argument("--json", action="store_true", dest="as_json", help="Emit JSON output")
    parser.add_argument("--repo", help="Target GitHub repository (owner/name) for --create-issue")
    parser.add_argument("--title", help="Optional override for the GitHub issue title")
    parser.add_argument("--label", action="append", default=[], help="Optional GitHub label (repeatable)")
    parser.add_argument("--dry-run", action="store_true", help="Print sanitized issue payload without calling gh")
    args = parser.parse_args(argv)

    db_path = resolve_db_path(args.db)
    if args.list:
        reports = list_reports(db_path, status=args.status)
        if args.as_json:
            print(json.dumps({"reports": reports}, ensure_ascii=False, indent=2))
        else:
            if not reports:
                print("No feedback reports found.")
            for r in reports:
                first = (r["message"].splitlines()[0] if r["message"] else "")[:80]
                print(
                    f"#{r['id']} [{r['status']}] ({r['category']}) {r['created_at']} "
                    f"| {r.get('user_identifier') or '-'} | {first}"
                )
        return 0

    if args.sanitize is not None:
        report = fetch_report(db_path, args.sanitize)
        if report is None:
            print(f"Report #{args.sanitize} not found.", file=sys.stderr)
            return 1
        title, body = build_sanitized_issue(report, title_override=args.title)
        if args.as_json:
            print(json.dumps({"title": title, "body": body}, ensure_ascii=False, indent=2))
        else:
            print(f"TITLE: {title}\n\n{body}")
        return 0

    if not args.repo:
        parser.error("--create-issue requires --repo owner/name")
    result = create_github_issue(
        db_path,
        args.create_issue,
        args.repo,
        title_override=args.title,
        labels=args.label,
        dry_run=args.dry_run,
    )
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
