"""Tests for the knowledge-library glossary removal, FTS5 cleanup, and local
CPU hybrid RAG (FTS5/BM25 + dense embeddings via RRF).

Covers:
1. Glossary isolation: ## GLOSSAR stays out of chunks, chunks_fts, embeddings,
   and search() output; no glossary/glossary_fts tables exist in SQLite; Flow's
   PDF summary parser (scene_ingest_service.summary_from_markdown) remains intact.
2. LITERATUR isolation: excluded from chunks_fts and embeddings so references
   never pollute search snippets, while read(doc_id, section="LITERATUR") still
   returns the full bibliography.
3. Stopword removal in _fts_match_query (DE + EN function words like "in",
   "und", "the" do not match unrelated documents).
4. Paragraph-aware window splitting for oversized WISSEN sections with overlap.
5. Incremental embedding hash reuse on rebuild (unchanged docs trigger 0
   embedder calls).
6. Hybrid RRF fusion: cross-lingual semantic query with zero lexical overlap
   surfaces the matching English paper via dense vectors; exact lexical match
   still ranks #1; drafts stay hidden; tier filter respected; FTS5-only graceful
   degradation when embeddings are disabled or absent.
7. Embedding config JSON sanity (pinned model_id, revision, license, CPU-only).
"""

from __future__ import annotations

import importlib
import json
import sqlite3
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import config
from file_modules import load_index_builder
from my_app.services import knowledge_embeddings as ke


_EN_BIAS_DOC = """---
id: bianchi-2023-stereotypes
titel: "Text-to-Image Generation Amplifies Demographic Stereotypes"
autor: "F. Bianchi et al."
jahr: 2023
sprache: en
tier: R
sparten: [bildnerisch]
themen: [ai_ethics]
lizenz: "CC BY 4.0"
url: "https://example.org/bianchi"
status: published
---

# Text-to-Image Generation Amplifies Demographic Stereotypes

## PROFIL

Empirical study showing how diffusion models amplify demographic stereotypes in
occupational prompts.

## WISSEN

### Demographic amplification (p. 1–4)

Generated portraits of high-status professions overrepresent light-skinned male
subjects even when prompts are neutral.

<!-- quelle: Demographic amplification -->

## LITERATUR

- GhostAuthor (1999): UniqueBibliographyTokenNeverInSearch. Journal of Refs.

## GLOSSAR

- **UniqueGlossaryTrap** — distorted single-text metaphor that must never surface.
"""

_DE_UNRELATED_DOC = """---
id: de-dancebox-2020
titel: "Schulprojekt zu Musik in der Pause"
autor: "M. Beispiel"
jahr: 2020
sprache: de
tier: O
sparten: [performativ]
themen: [arts_education]
lizenz: "CC BY 4.0"
url: "https://example.org/dancebox"
status: published
---

# Schulprojekt zu Musik in der Pause

## PROFIL

Ein Projektbericht über selbstgebaute Klangboxen in der Grundschule.

## WISSEN

### Pausenhof-Klangbox (S. 5–7)

Kinder bauen in Gruppen eine kleine Kiste in der Pause für ihre Musik.

<!-- quelle: Pausenhof-Klangbox -->

## GLOSSAR

- **Dancebox** — selbstgebaute Kiste in der Größe einer Telefonzelle.
"""

_DRAFT_DOC = """---
id: secret-draft-2026
titel: "Unpublished Draft on Stereotypes"
autor: "Draft Author"
jahr: 2026
sprache: en
tier: R
sparten: [bildnerisch]
themen: [ai_ethics]
lizenz: "CC BY 4.0"
url: ""
status: draft
---

# Unpublished Draft on Stereotypes

## PROFIL

Draft discussion of stereotypes in image generators.

## WISSEN

### Draft body (p. 1)

Unpublished draft text about demographic stereotypes.
"""


def _deterministic_embedder(calls_log: list):
    """4D synthetic multilingual embedder mapping DE/EN concepts onto axes."""
    def _fn(texts):
        calls_log.append(list(texts))
        vecs = []
        for t in texts:
            low = t.lower()
            v = np.array([0.05, 0.05, 0.05, 0.05], dtype=np.float32)
            if any(k in low for k in ("stereotyp", "bildgenerator", "diffusion", "demographic", "profession", "beruf")):
                v[0] += 1.0
            if any(k in low for k in ("dancebox", "klangbox", "musik", "pause", "kiste")):
                v[1] += 1.0
            if any(k in low for k in ("draft", "unpublished")):
                v[0] += 0.9
                v[2] += 0.5
            vecs.append(v)
        return np.vstack(vecs)
    return _fn


def test_embedding_config_json_is_valid_and_pinned():
    cfg = ke.load_embedding_config()
    assert cfg.get("model_id")
    assert cfg.get("revision")
    assert cfg.get("onnx_file")
    assert cfg.get("tokenizer_file")
    assert int(cfg.get("dimensions", 0)) > 0
    assert cfg.get("license") in ("MIT", "Apache-2.0")


def test_split_embedding_windows_handles_overlong_sections():
    long_text = "\n\n".join(f"Paragraph {i}: " + ("word " * 120) for i in range(8))
    windows = ke.split_embedding_windows(long_text, max_chars=1200, overlap_chars=150)
    assert len(windows) >= 4
    assert all(len(w) <= 1400 for w in windows)
    assert "Paragraph 0:" in windows[0]
    assert "Paragraph 7:" in windows[-1]


def test_fts_match_query_strips_german_and_english_stopwords():
    import my_app.services.knowledge_library as kl
    q1 = kl._fts_match_query("Stereotypen in Bildgeneratoren")
    assert '"in"' not in q1
    assert '"Stereotypen"' in q1 and '"Bildgeneratoren"' in q1

    q2 = kl._fts_match_query("the bias of diffusion models in education")
    assert '"the"' not in q2 and '"of"' not in q2 and '"in"' not in q2
    assert '"bias"' in q2 and '"diffusion"' in q2

    # All-stopword fallback still returns a valid FTS5 expression
    q3 = kl._fts_match_query("in und der")
    assert '"in"' in q3


def test_hybrid_build_incremental_cache_and_cross_lingual_retrieval(tmp_path, monkeypatch):
    lib = tmp_path / "library" / "research"
    lib.mkdir(parents=True)
    (lib / "bianchi-2023-stereotypes.md").write_text(_EN_BIAS_DOC, encoding="utf-8")
    (lib / "de-dancebox-2020.md").write_text(_DE_UNRELATED_DOC, encoding="utf-8")
    (lib / "secret-draft-2026.md").write_text(_DRAFT_DOC, encoding="utf-8")

    db_path = tmp_path / "knowledge_index.sqlite"
    calls = []
    ke.set_embedder_for_testing(_deterministic_embedder(calls))
    try:
        b = load_index_builder()
        docs = b.scan_library(tmp_path / "library", None)

        # 1. Cold build computes all embeddings (cards + WISSEN only; NO LITERATUR, NO GLOSSAR)
        c1 = b.build(db_path, docs, with_embeddings=True)
        assert c1["docs"] == 3
        assert c1["embeddings"] > 0
        assert c1["embeddings_computed"] == c1["embeddings"]
        assert c1["embeddings_reused"] == 0
        assert len(calls) == 1

        # Verify SQLite schema & isolation invariants
        con = sqlite3.connect(db_path)
        tables = {r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        assert "glossary" not in tables
        assert "glossary_fts" not in tables
        assert "embeddings" in tables
        assert "index_meta" in tables

        # LITERATUR is NOT in chunks_fts and NOT in embeddings
        lit_hits = con.execute(
            "SELECT rowid FROM chunks_fts WHERE chunks_fts MATCH ?", ('"UniqueBibliographyTokenNeverInSearch"',)
        ).fetchall()
        assert lit_hits == []
        lit_chunk_ids = {
            r[0] for r in con.execute("SELECT chunk_id FROM chunks WHERE section_path='LITERATUR'")
        }
        assert len(lit_chunk_ids) == 1
        emb_chunk_ids = {
            r[0] for r in con.execute("SELECT chunk_id FROM embeddings WHERE chunk_id IS NOT NULL")
        }
        assert not (lit_chunk_ids & emb_chunk_ids)

        # GLOSSAR did NOT leak into chunks or chunks_fts
        gloss_hits = con.execute(
            "SELECT rowid FROM chunks_fts WHERE chunks_fts MATCH ?", ('"UniqueGlossaryTrap"',)
        ).fetchall()
        assert gloss_hits == []
        con.close()

        # 2. Warm incremental rebuild with unchanged docs reuses 100% of vectors (0 embed calls)
        calls.clear()
        c2 = b.build(db_path, docs, with_embeddings=True)
        assert c2["embeddings"] == c1["embeddings"]
        assert c2["embeddings_reused"] == c1["embeddings"]
        assert c2["embeddings_computed"] == 0
        assert len(calls) == 0

        # 3. Runtime hybrid search: German query with 0 lexical overlap finds English paper via dense vectors
        import my_app.services.knowledge_library as kl
        importlib.reload(kl)
        monkeypatch.setattr(config, "KNOWLEDGE_INDEX_DB", db_path, raising=False)
        kl._VEC_CACHE = None

        res = kl.search("Stereotypen in Bildgeneratoren", limit=5)
        assert "bianchi-2023-stereotypes" in res
        assert "secret-draft-2026" not in res
        assert "GLOSSARY:" not in res
        assert "UniqueGlossaryTrap" not in res
        assert "UniqueBibliographyTokenNeverInSearch" not in res
        # Bianchi must outrank Dancebox (which previously matched on "in")
        assert res.index("bianchi-2023-stereotypes") < res.find("de-dancebox-2020") if "de-dancebox-2020" in res else True

        # Tier filter works on hybrid search
        res_r = kl.search("Stereotypen in Bildgeneratoren", tier="R", limit=5)
        assert "bianchi-2023-stereotypes" in res_r
        assert "de-dancebox-2020" not in res_r

        # read_knowledge(section="LITERATUR") still returns the full bibliography!
        lit_text = kl.read("bianchi-2023-stereotypes", section="LITERATUR")
        assert "UniqueBibliographyTokenNeverInSearch" in lit_text
    finally:
        ke.set_embedder_for_testing(None)


def test_graceful_fts5_degradation_when_embeddings_disabled(tmp_path, monkeypatch):
    lib = tmp_path / "library" / "research"
    lib.mkdir(parents=True)
    (lib / "bianchi-2023-stereotypes.md").write_text(_EN_BIAS_DOC, encoding="utf-8")
    db_path = tmp_path / "fts_only.sqlite"

    monkeypatch.setenv("AI4ARTSED_KNOWLEDGE_EMBEDDINGS", "0")
    ke.set_embedder_for_testing(None)
    b = load_index_builder()
    docs = b.scan_library(tmp_path / "library", None)
    counts = b.build(db_path, docs)
    assert counts["embeddings"] == 0

    import my_app.services.knowledge_library as kl
    importlib.reload(kl)
    monkeypatch.setattr(config, "KNOWLEDGE_INDEX_DB", db_path, raising=False)
    kl._VEC_CACHE = None

    res = kl.search("demographic stereotypes", limit=5)
    assert "bianchi-2023-stereotypes" in res
    assert "GLOSSARY:" not in res


def test_flow_pdf_summary_glossary_parser_remains_intact():
    """Flow PDF document cards still parse ## GLOSSAR via scene_ingest_service."""
    from my_app.services.scene_ingest_service import summary_from_markdown
    summary = summary_from_markdown(_DE_UNRELATED_DOC)
    assert summary["profile"]
    assert len(summary["sections"]) == 1
    assert summary["glossary"] == [
        {"term": "Dancebox", "definition": "selbstgebaute Kiste in der Größe einer Telefonzelle."}
    ]
