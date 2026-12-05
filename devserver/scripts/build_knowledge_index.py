#!/usr/bin/env python3
"""
Build the knowledge-library hybrid search index (SQLite FTS5/BM25 + local CPU
multilingual dense embeddings, BIBLIOTHEK.md §5).

Deterministic, idempotent rebuild (DROP + CREATE into a staging file, then
atomic os.replace) from the committed Markdown under
devserver/my_app/knowledge/library/** and Tier-O exports under
exports/knowledge_library/** into

    exports/knowledge_index.sqlite   (gitignored, rebuildable)

Schema:
    docs(doc_id PK, title, authors, year, lang, tier, sparten_json, themen_json,
         lizenz, url, status, owner_key, card_md, source_path, bereich, hinweis,
         analyzed_at, analysis_lang, analysis_model, seitenzahlen, checks, review,
         status_reason)
    chunks(chunk_id PK, doc_id, section_path, heading, context_txt, body_md,
           tokens_est)
    embeddings(vec_id PK, target_type, doc_id, chunk_id, part_idx, text_hash,
               dim, vector)
    index_meta(key PK, value)
plus FTS5 external-content virtual tables over cards (docs_fts) and WISSEN
chunks (chunks_fts; LITERATUR stays in chunks for read_knowledge(section="LITERATUR")
but is excluded from FTS5 and dense vector ranking).

Section ## GLOSSAR is recognised as a top-level boundary so it never leaks into
WISSEN or LITERATUR chunks, and is not indexed into SQLite.

Incremental embeddings: when an existing DB is present with the same embedding
model and revision, vectors for unchanged content hashes are copied directly
without loading ONNX Runtime, keeping routine restarts sub-second.

USAGE:
    python3 devserver/scripts/build_knowledge_index.py
    python3 devserver/scripts/build_knowledge_index.py --no-embeddings
    python3 devserver/scripts/build_knowledge_index.py --rebuild-embeddings
"""

from __future__ import annotations

import argparse
import json
import logging
import os
import re
import sqlite3
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

logging.basicConfig(level=logging.INFO, format="[knowledge-index] %(levelname)s %(message)s")
logger = logging.getLogger("build_knowledge_index")

# devserver/scripts/build_knowledge_index.py -> parents[1] == devserver/
DEVSERVER_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(DEVSERVER_DIR))
from config import (  # noqa: E402
    KNOWLEDGE_INDEX_DB,
    KNOWLEDGE_LIBRARY_DIR,
    KNOWLEDGE_TIER_O_DIR,
)

DEFAULT_LIBRARY = KNOWLEDGE_LIBRARY_DIR
DEFAULT_TIER_O = KNOWLEDGE_TIER_O_DIR
DEFAULT_DB = KNOWLEDGE_INDEX_DB

_CHARS_PER_TOKEN = 4
SCHEMA_VERSION = "2"


def _est_tokens(text: str) -> int:
    return max(1, len(text) // _CHARS_PER_TOKEN)


# ---------------------------------------------------------------------------
# Markdown parsing (mirror of knowledge_processing.assemble_markdown)
# ---------------------------------------------------------------------------

_FM_RE = re.compile(r"^---\s*\n(.*?)\n---\s*\n", re.DOTALL)
_HEADING_RE = re.compile(r"^(#{1,6})\s+(.*\S)\s*$")
_HTML_COMMENT_RE = re.compile(r"<!--.*?-->", re.DOTALL)


def _parse_front_matter(md: str) -> Tuple[Dict[str, Any], str]:
    """Parse the simple YAML subset knowledge_ingest.py emits."""
    m = _FM_RE.match(md)
    if not m:
        return {}, md
    block = m.group(1)
    fm: Dict[str, Any] = {}
    for line in block.splitlines():
        line = line.rstrip()
        if not line or ":" not in line:
            continue
        key, _, raw = line.partition(":")
        key = key.strip()
        raw = raw.strip()
        if raw.startswith("[") and raw.endswith("]"):
            inner = raw[1:-1].strip()
            items: List[str] = []
            if inner:
                for part in _split_list(inner):
                    items.append(_unquote(part.strip()))
            fm[key] = items
        else:
            fm[key] = _unquote(raw)
    return fm, md[m.end():]


def _split_list(inner: str) -> List[str]:
    """Split a `a, "b, c", d` list honoring JSON-quoted items."""
    out, buf, in_str, esc = [], [], False, False
    for ch in inner:
        if esc:
            buf.append(ch); esc = False; continue
        if ch == "\\" and in_str:
            buf.append(ch); esc = True; continue
        if ch == '"':
            in_str = not in_str; buf.append(ch); continue
        if ch == "," and not in_str:
            out.append("".join(buf)); buf = []; continue
        buf.append(ch)
    if buf:
        out.append("".join(buf))
    return out


def _unquote(s: str) -> str:
    s = s.strip()
    if len(s) >= 2 and s[0] == '"' and s[-1] == '"':
        try:
            return json.loads(s)
        except json.JSONDecodeError:
            return s[1:-1]
    return s


# Keep GLOSSAR as a top-section boundary so its lines never bleed into WISSEN
# or LITERATUR chunks; the GLOSSAR body itself is not indexed.
_TOP_SECTION_KEYS = {"PROFIL", "WISSEN", "LITERATUR", "GLOSSAR"}


def _split_top_sections(md: str) -> Dict[str, str]:
    sections: Dict[str, str] = {}
    cur_key: Optional[str] = None
    cur: List[str] = []
    for line in md.splitlines():
        m = _HEADING_RE.match(line)
        if m and len(m.group(1)) == 2 and m.group(2).strip().upper() in _TOP_SECTION_KEYS:
            if cur_key is not None:
                sections[cur_key] = "\n".join(cur).strip()
            cur_key = m.group(2).strip().upper()
            cur = []
        elif cur_key is not None:
            cur.append(line)
    if cur_key is not None:
        sections[cur_key] = "\n".join(cur).strip()
    return sections


def _strip_html_comments(text: str) -> str:
    """Remove HTML comments (the WISSEN quelle-anchors) from indexed text."""
    return _HTML_COMMENT_RE.sub("", text)


def _parse_wissen_chunks(wissen_md: str) -> List[Dict[str, Any]]:
    chunks: List[Dict[str, Any]] = []
    heading = "WISSEN"
    buf: List[str] = []

    def _flush():
        body = _strip_html_comments("\n".join(buf)).strip()
        if body:
            chunks.append({
                "section_path": heading,
                "heading": heading,
                "context_txt": "",
                "body_md": body,
                "tokens_est": _est_tokens(body),
            })
        buf.clear()

    for line in wissen_md.splitlines():
        hm = _HEADING_RE.match(line)
        if hm and len(hm.group(1)) == 3:
            _flush()
            heading = hm.group(2).strip()
        else:
            buf.append(line)
    _flush()
    return chunks


# ---------------------------------------------------------------------------
# Document loading
# ---------------------------------------------------------------------------

def load_document(md_path: Path, owner_key: Optional[str] = None) -> Optional[Dict[str, Any]]:
    md = md_path.read_text(encoding="utf-8")
    fm, rest = _parse_front_matter(md)
    doc_id = fm.get("id") or md_path.stem
    if not fm.get("lizenz"):
        logger.warning("SKIP %s: no 'lizenz' in front-matter (policy).", md_path.name)
        return None

    sections = _split_top_sections(rest)
    card_md = _strip_html_comments(sections.get("PROFIL", "")).strip()
    chunks = _parse_wissen_chunks(sections.get("WISSEN", ""))
    # Keep LITERATUR in chunks for explicit read_knowledge(doc_id, section="LITERATUR");
    # build() excludes it from chunks_fts and dense embeddings.
    literatur = _strip_html_comments(sections.get("LITERATUR", "")).strip()
    if literatur:
        chunks.append({
            "section_path": "LITERATUR",
            "heading": "LITERATUR",
            "context_txt": "",
            "body_md": literatur,
            "tokens_est": _est_tokens(literatur),
        })

    return {
        "doc_id": doc_id,
        "title": fm.get("titel", doc_id),
        "authors": fm.get("autor", ""),
        "year": fm.get("jahr", ""),
        "lang": fm.get("sprache", ""),
        "tier": fm.get("tier", ""),
        "sparten": fm.get("sparten", []) if isinstance(fm.get("sparten"), list) else [],
        "themen": fm.get("themen", []) if isinstance(fm.get("themen"), list) else [],
        "lizenz": fm.get("lizenz", ""),
        "url": fm.get("url", ""),
        "status": fm.get("status", "published"),
        "owner_key": owner_key,
        "bereich": fm.get("bereich", ""),
        "hinweis": fm.get("hinweis", ""),
        "analyzed_at": fm.get("analyzed_at", ""),
        "analysis_lang": fm.get("analysis_lang", ""),
        "analysis_model": fm.get("analysis_model", ""),
        "seitenzahlen": fm.get("seitenzahlen", ""),
        "checks": fm.get("checks", ""),
        "review": fm.get("review", ""),
        "status_reason": fm.get("status_reason", ""),
        "card_md": card_md,
        "source_path": str(md_path),
        "chunks": chunks,
    }


def scan_library(library_dir: Path, tier_o_dir: Optional[Path]) -> List[Dict[str, Any]]:
    docs: List[Dict[str, Any]] = []
    if library_dir.exists():
        for md_path in sorted(library_dir.rglob("*.md")):
            if md_path.name.upper() in ("ATTRIBUTION.MD",):
                continue
            if md_path.name.endswith(".raw.md"):
                continue
            d = load_document(md_path)
            if d:
                docs.append(d)
    else:
        logger.warning("Library dir not found: %s", library_dir)
    if tier_o_dir and tier_o_dir.exists():
        for md_path in sorted(tier_o_dir.rglob("*.md")):
            if md_path.name.endswith(".raw.md"):
                continue
            d = load_document(md_path)
            if d:
                docs.append(d)
    return docs


# ---------------------------------------------------------------------------
# SQLite schema + population
# ---------------------------------------------------------------------------

SCHEMA = """
DROP TABLE IF EXISTS docs;
DROP TABLE IF EXISTS chunks;
DROP TABLE IF EXISTS glossary;
DROP TABLE IF EXISTS docs_fts;
DROP TABLE IF EXISTS chunks_fts;
DROP TABLE IF EXISTS glossary_fts;
DROP TABLE IF EXISTS embeddings;
DROP TABLE IF EXISTS index_meta;

CREATE TABLE index_meta (
    key   TEXT PRIMARY KEY,
    value TEXT
);

CREATE TABLE docs (
    doc_id         TEXT PRIMARY KEY,
    title          TEXT,
    authors        TEXT,
    year           TEXT,
    lang           TEXT,
    tier           TEXT,
    sparten_json   TEXT,
    themen_json    TEXT,
    lizenz         TEXT,
    url            TEXT,
    status         TEXT,
    owner_key      TEXT,
    card_md        TEXT,
    source_path    TEXT,
    bereich        TEXT,
    hinweis        TEXT,
    analyzed_at    TEXT,
    analysis_lang  TEXT,
    analysis_model TEXT,
    seitenzahlen   TEXT,
    checks         TEXT,
    review         TEXT,
    status_reason  TEXT
);

CREATE TABLE chunks (
    chunk_id     INTEGER PRIMARY KEY,
    doc_id       TEXT NOT NULL,
    section_path TEXT,
    heading      TEXT,
    context_txt  TEXT,
    body_md      TEXT,
    tokens_est   INTEGER
);
CREATE INDEX idx_chunks_doc ON chunks(doc_id);

CREATE TABLE embeddings (
    vec_id      INTEGER PRIMARY KEY,
    target_type TEXT NOT NULL,
    doc_id      TEXT NOT NULL,
    chunk_id    INTEGER,
    part_idx    INTEGER DEFAULT 0,
    text_hash   TEXT NOT NULL,
    dim         INTEGER NOT NULL,
    vector      BLOB NOT NULL
);
CREATE INDEX idx_embeddings_doc ON embeddings(doc_id);
CREATE INDEX idx_embeddings_hash ON embeddings(text_hash);

-- FTS5 external-content tables. chunks_fts is populated strictly for
-- non-LITERATUR chunks so bibliography lists never pollute search snippets.
CREATE VIRTUAL TABLE docs_fts USING fts5(
    card_md, title,
    content='docs', content_rowid='rowid', tokenize='porter unicode61'
);
CREATE VIRTUAL TABLE chunks_fts USING fts5(
    heading, context_txt, body_md,
    content='chunks', content_rowid='chunk_id', tokenize='porter unicode61'
);
"""


def _load_prior_embedding_cache(
    db_path: Path, model_id: str, revision: str
) -> Dict[str, Tuple[int, bytes]]:
    """Read reusable (dim, vector_blob) entries from an existing index DB."""
    if not db_path.exists():
        return {}
    con = None
    try:
        con = sqlite3.connect(f"file:{db_path.as_posix()}?mode=ro", uri=True)
        tables = {r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        if "index_meta" not in tables or "embeddings" not in tables:
            return {}
        meta = dict(con.execute("SELECT key, value FROM index_meta").fetchall())
        if meta.get("embedding_model") != model_id or meta.get("embedding_revision", "") != revision:
            return {}
        cache: Dict[str, Tuple[int, bytes]] = {}
        for h, dim, blob in con.execute("SELECT text_hash, dim, vector FROM embeddings"):
            if h and blob and dim:
                cache[h] = (int(dim), bytes(blob))
        return cache
    except sqlite3.Error as exc:
        logger.debug("Prior embedding cache skipped: %s", exc)
        return {}
    finally:
        if con is not None:
            con.close()


def _build_embeddings(
    con: sqlite3.Connection,
    docs: List[Dict[str, Any]],
    chunk_id_map: List[Tuple[int, Dict[str, Any], Dict[str, Any]]],
    db_path: Path,
    *,
    rebuild_embeddings: bool = False,
) -> Dict[str, Any]:
    """Compute (or incrementally reuse) local CPU dense embeddings for cards & WISSEN."""
    from my_app.services import knowledge_embeddings as ke

    if not ke.is_available():
        return {"embeddings": 0, "reused": 0, "computed": 0, "model": "", "revision": "", "dim": 0}

    cfg = ke.load_embedding_config()
    model_id = (cfg.get("model_id") or "local-embedding").strip()
    revision = (cfg.get("revision") or "").strip()
    win_chars = int(cfg.get("window_chars", 2000))
    win_overlap = int(cfg.get("window_overlap_chars", 250))

    prior = {} if rebuild_embeddings else _load_prior_embedding_cache(db_path, model_id, revision)

    units: List[Dict[str, Any]] = []
    # 1. Document profile cards
    for d in docs:
        card = (d.get("card_md") or "").strip()
        if not card:
            continue
        for idx, win in enumerate(ke.split_embedding_windows(card, win_chars, win_overlap)):
            txt = ke.format_doc_embedding_text(d.get("title", ""), str(d.get("year", "")), win)
            units.append({
                "target_type": "doc",
                "doc_id": d["doc_id"],
                "chunk_id": None,
                "part_idx": idx,
                "text": txt,
                "text_hash": ke.content_hash(model_id, txt),
            })

    # 2. WISSEN chunks (never LITERATUR)
    for cid, d, ch in chunk_id_map:
        if ch.get("section_path") == "LITERATUR":
            continue
        body = (ch.get("body_md") or "").strip()
        if not body:
            continue
        heading = ch.get("heading") or ch.get("section_path") or ""
        for idx, win in enumerate(ke.split_embedding_windows(body, win_chars, win_overlap)):
            txt = ke.format_chunk_embedding_text(
                d.get("title", ""), str(d.get("year", "")), heading, win
            )
            units.append({
                "target_type": "chunk",
                "doc_id": d["doc_id"],
                "chunk_id": cid,
                "part_idx": idx,
                "text": txt,
                "text_hash": ke.content_hash(model_id, txt),
            })

    missing_indices: List[int] = []
    missing_texts: List[str] = []
    vectors: List[Optional[Tuple[int, bytes]]] = [None] * len(units)
    reused = 0

    for i, u in enumerate(units):
        hit = prior.get(u["text_hash"])
        if hit is not None:
            vectors[i] = hit
            reused += 1
        else:
            missing_indices.append(i)
            missing_texts.append(u["text"])

    computed = 0
    dim_used = 0
    if missing_texts:
        mat = ke.embed_texts(missing_texts, cfg=cfg)
        if mat is None or len(mat) != len(missing_texts):
            logger.warning("Embedding computation unavailable; building FTS5-only index.")
            return {"embeddings": 0, "reused": 0, "computed": 0, "model": "", "revision": "", "dim": 0}
        dim_used = int(mat.shape[1]) if mat.ndim == 2 else 0
        for pos, vec in zip(missing_indices, mat):
            vectors[pos] = (dim_used, vec.astype("float32", copy=False).tobytes())
        computed = len(missing_texts)

    rows = []
    vec_id = 0
    for u, pair in zip(units, vectors):
        if pair is None:
            continue
        dim, blob = pair
        dim_used = dim_used or dim
        vec_id += 1
        rows.append((
            vec_id,
            u["target_type"],
            u["doc_id"],
            u["chunk_id"],
            u["part_idx"],
            u["text_hash"],
            dim,
            blob,
        ))

    con.executemany(
        "INSERT INTO embeddings (vec_id,target_type,doc_id,chunk_id,part_idx,text_hash,dim,vector) "
        "VALUES (?,?,?,?,?,?,?,?)",
        rows,
    )
    return {
        "embeddings": len(rows),
        "reused": reused,
        "computed": computed,
        "model": model_id,
        "revision": revision,
        "dim": dim_used,
    }


def build(
    db_path: Path,
    docs: List[Dict[str, Any]],
    *,
    with_embeddings: Optional[bool] = None,
    rebuild_embeddings: bool = False,
) -> Dict[str, int]:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    building = db_path.with_name(db_path.name + ".building")
    building.unlink(missing_ok=True)

    con = sqlite3.connect(str(building))
    try:
        con.executescript(SCHEMA)

        for d in docs:
            con.execute(
                "INSERT INTO docs (doc_id,title,authors,year,lang,tier,sparten_json,"
                "themen_json,lizenz,url,status,owner_key,card_md,source_path,bereich,hinweis,"
                "analyzed_at,analysis_lang,analysis_model,seitenzahlen,checks,review,status_reason) "
                "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (
                    d["doc_id"], d["title"], d["authors"], str(d["year"]), d["lang"],
                    d["tier"], json.dumps(d["sparten"], ensure_ascii=False),
                    json.dumps(d["themen"], ensure_ascii=False), d["lizenz"], d["url"],
                    d["status"], d["owner_key"], d["card_md"], d["source_path"],
                    d.get("bereich", ""), d.get("hinweis", ""),
                    d.get("analyzed_at", ""), d.get("analysis_lang", ""),
                    d.get("analysis_model", ""), d.get("seitenzahlen", ""),
                    d.get("checks", ""), d.get("review", ""),
                    d.get("status_reason", ""),
                ),
            )

        chunk_id = 0
        chunk_rows: List[Tuple] = []
        chunk_id_map: List[Tuple[int, Dict[str, Any], Dict[str, Any]]] = []
        for d in docs:
            for ch in d["chunks"]:
                chunk_id += 1
                chunk_rows.append((
                    chunk_id, d["doc_id"], ch["section_path"], ch["heading"],
                    ch["context_txt"], ch["body_md"], ch["tokens_est"],
                ))
                chunk_id_map.append((chunk_id, d, ch))
        con.executemany(
            "INSERT INTO chunks (chunk_id,doc_id,section_path,heading,context_txt,"
            "body_md,tokens_est) VALUES (?,?,?,?,?,?,?)",
            chunk_rows,
        )

        # Populate FTS5 tables (chunks_fts excludes LITERATUR so bibliography
        # reference lists never surface as search snippets or skew BM25).
        con.execute(
            "INSERT INTO docs_fts(rowid, card_md, title) "
            "SELECT rowid, card_md, title FROM docs"
        )
        con.execute(
            "INSERT INTO chunks_fts(rowid, heading, context_txt, body_md) "
            "SELECT chunk_id, heading, context_txt, body_md FROM chunks "
            "WHERE section_path != 'LITERATUR'"
        )

        # Optional dense CPU embeddings (on by default when enabled + cached).
        emb_stats = {"embeddings": 0, "reused": 0, "computed": 0, "model": "", "revision": "", "dim": 0}
        if with_embeddings is not False:
            try:
                emb_stats = _build_embeddings(
                    con, docs, chunk_id_map, db_path, rebuild_embeddings=rebuild_embeddings
                )
            except Exception as exc:  # noqa: BLE001
                logger.warning("Embedding step skipped (degraded to FTS5): %s", exc)

        meta_rows = [
            ("schema_version", SCHEMA_VERSION),
            ("embedding_model", str(emb_stats["model"])),
            ("embedding_revision", str(emb_stats["revision"])),
            ("embedding_dim", str(emb_stats["dim"])),
            ("embedding_count", str(emb_stats["embeddings"])),
        ]
        con.executemany("INSERT INTO index_meta (key, value) VALUES (?, ?)", meta_rows)

        con.commit()
        counts = {
            "docs": len(docs),
            "chunks": chunk_id,
            "embeddings": emb_stats["embeddings"],
            "embeddings_reused": emb_stats["reused"],
            "embeddings_computed": emb_stats["computed"],
        }
    except BaseException:
        con.close()
        building.unlink(missing_ok=True)
        raise
    con.close()
    os.replace(building, db_path)
    return counts


def main(argv: Optional[List[str]] = None) -> int:
    p = argparse.ArgumentParser(description="Build the knowledge-library hybrid search index.")
    p.add_argument("--db", default=str(DEFAULT_DB), help="Output SQLite path")
    p.add_argument("--library", default=str(DEFAULT_LIBRARY), help="Tier-F library dir")
    p.add_argument("--tier-o", default=str(DEFAULT_TIER_O), help="Tier-O exports dir (indexed if present)")
    p.add_argument("--no-embeddings", action="store_true", help="Build FTS5 index without dense vectors")
    p.add_argument("--rebuild-embeddings", action="store_true", help="Ignore prior embedding cache and recompute all vectors")
    args = p.parse_args(argv)

    docs = scan_library(Path(args.library), Path(args.tier_o))
    if not docs:
        logger.warning("No documents found — building an empty index.")
    counts = build(
        Path(args.db),
        docs,
        with_embeddings=False if args.no_embeddings else None,
        rebuild_embeddings=bool(args.rebuild_embeddings),
    )
    logger.info(
        "Index built at %s: %d docs, %d chunks, %d embeddings (%d reused, %d computed).",
        args.db, counts["docs"], counts["chunks"], counts["embeddings"],
        counts["embeddings_reused"], counts["embeddings_computed"],
    )
    print(json.dumps(counts))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
