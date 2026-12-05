"""Local CPU multilingual dense embeddings for the knowledge library.

Runs strictly on CPU via ONNX Runtime (`CPUExecutionProvider` only — never
touches CUDA or GPU memory). Model identifier, pinned revision, ONNX path,
tokenizer path, prefixes, and chunking window parameters are loaded from
`devserver/config/knowledge_embedding.json` (data, never literals in code).

Offline-safe by design: runtime model resolution uses `local_files_only=True`
against `HF_HOME` (set by `config.py` / `_paths.sh`). When the model is not
cached locally or embeddings are disabled (`AI4ARTSED_KNOWLEDGE_EMBEDDINGS=0`),
helpers return `None` / `False` so the index builder and search service
degrade cleanly to FTS5 without network calls or crashes.
"""

from __future__ import annotations

import hashlib
import json
import logging
import os
import re
import threading
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

import numpy as np

import config

logger = logging.getLogger(__name__)

_LOCK = threading.Lock()
_SESSION: Any = None
_TOKENIZER: Any = None
_LOADED_KEY: Optional[Tuple[str, str]] = None
_LOAD_FAILED_KEY: Optional[Tuple[str, str]] = None

_QUERY_EMBED_CACHE: Dict[Tuple[str, str], Optional[np.ndarray]] = {}
_QUERY_EMBED_CACHE_MAX = 512

# Optional test hook: (texts: List[str]) -> np.ndarray of shape (len(texts), dim)
_TEST_EMBED_FN: Optional[Callable[[List[str]], np.ndarray]] = None


def load_embedding_config() -> Dict[str, Any]:
    """Load embedding model configuration from `config.KNOWLEDGE_EMBEDDING_CONFIG`."""
    path = Path(config.KNOWLEDGE_EMBEDDING_CONFIG)
    if not path.exists():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, json.JSONDecodeError) as exc:
        logger.warning("[KNOWLEDGE-EMBED] Failed to read %s: %s", path, exc)
        return {}


def embeddings_enabled() -> bool:
    """True unless disabled via config or AI4ARTSED_KNOWLEDGE_EMBEDDINGS=0."""
    env = os.environ.get("AI4ARTSED_KNOWLEDGE_EMBEDDINGS")
    if env is not None:
        return env.strip().lower() not in ("0", "false", "no", "off")
    return bool(getattr(config, "KNOWLEDGE_EMBEDDINGS_ENABLED", True))


def content_hash(model_id: str, text: str) -> str:
    """Stable 32-hex content hash binding model identity and normalized text."""
    h = hashlib.sha256()
    h.update((model_id or "").encode("utf-8"))
    h.update(b"\n")
    h.update((text or "").encode("utf-8"))
    return h.hexdigest()[:32]


def split_embedding_windows(
    text: str,
    max_chars: int = 2400,
    overlap_chars: int = 250,
) -> List[str]:
    """Split long text into overlapping paragraph/line-aware windows.

    Short texts return a single window unchanged. Oversized sections (e.g.
    multi-page figure descriptions) are cut on paragraph or line boundaries so
    every window fits cleanly within the dense encoder context budget.
    """
    cleaned = (text or "").strip()
    if not cleaned:
        return []
    if len(cleaned) <= max_chars:
        return [cleaned]

    max_chars = max(400, int(max_chars))
    overlap_chars = max(0, min(int(overlap_chars), max_chars // 3))

    raw_units: List[str] = []
    for para in re.split(r"\n{2,}", cleaned):
        p = para.strip()
        if not p:
            continue
        if len(p) <= max_chars:
            raw_units.append(p)
            continue
        for line in p.splitlines():
            ln = line.strip()
            if not ln:
                continue
            if len(ln) <= max_chars:
                raw_units.append(ln)
            else:
                step = max_chars - overlap_chars
                for start in range(0, len(ln), step):
                    piece = ln[start : start + max_chars].strip()
                    if piece:
                        raw_units.append(piece)

    windows: List[str] = []
    buf: List[str] = []
    buf_len = 0

    for unit in raw_units:
        add_len = len(unit) + (2 if buf else 0)
        if buf and buf_len + add_len > max_chars:
            window_text = "\n\n".join(buf)
            windows.append(window_text)
            if overlap_chars > 0:
                tail = window_text[-overlap_chars:].strip()
                sp = tail.find(" ")
                if sp != -1 and sp < 40:
                    tail = tail[sp + 1 :].strip()
                buf = [tail] if tail else []
                buf_len = len(tail) if tail else 0
            else:
                buf = []
                buf_len = 0
        buf.append(unit)
        buf_len += len(unit) + (2 if len(buf) > 1 else 0)

    if buf:
        last = "\n\n".join(buf).strip()
        if last and (not windows or last != windows[-1]):
            windows.append(last)

    return windows


def format_doc_embedding_text(title: str, year: str, card_md: str) -> str:
    """Contextualized document-card text for dense indexing."""
    head = (title or "").strip()
    if year:
        head = f"{head} ({year})" if head else str(year)
    body = (card_md or "").strip()
    return f"{head}\n\n{body}".strip() if head else body


def format_chunk_embedding_text(
    title: str, year: str, heading: str, window_text: str
) -> str:
    """Contextualized section-window text carrying document + section title."""
    parts = []
    t = (title or "").strip()
    if t:
        parts.append(f"{t} ({year})" if year else t)
    h = (heading or "").strip()
    if h:
        parts.append(h)
    prefix = " | ".join(parts)
    body = (window_text or "").strip()
    return f"{prefix}\n\n{body}".strip() if prefix else body


def resolve_local_model_dir(cfg: Optional[Dict[str, Any]] = None) -> Optional[Path]:
    """Resolve the locally cached ONNX snapshot directory without network access."""
    cfg = cfg if cfg is not None else load_embedding_config()
    model_id = (cfg.get("model_id") or "").strip()
    if not model_id:
        return None
    revision = (cfg.get("revision") or "").strip() or None
    onnx_rel = cfg.get("onnx_file", "onnx/model_int8.onnx")
    tok_rel = cfg.get("tokenizer_file", "tokenizer.json")
    patterns = sorted({onnx_rel, tok_rel, "config.json"})

    try:
        from huggingface_hub import snapshot_download
        snap = Path(
            snapshot_download(
                repo_id=model_id,
                revision=revision,
                local_files_only=True,
                allow_patterns=patterns,
            )
        )
        if (snap / onnx_rel).exists() and (snap / tok_rel).exists():
            return snap
    except Exception:
        pass

    hf_home = Path(os.environ.get("HF_HOME", str(Path(config._SERVER_BASE) / "huggingface")))
    repo_dir = hf_home / "hub" / ("models--" + model_id.replace("/", "--")) / "snapshots"
    if repo_dir.is_dir():
        candidates = []
        if revision and (repo_dir / revision).is_dir():
            candidates.append(repo_dir / revision)
        candidates.extend(sorted(repo_dir.iterdir(), reverse=True))
        for snap in candidates:
            if (snap / onnx_rel).exists() and (snap / tok_rel).exists():
                return snap
    return None


def is_available() -> bool:
    """True when embeddings are enabled and either a test stub or local ONNX files exist."""
    if _TEST_EMBED_FN is not None:
        return True
    if not embeddings_enabled():
        return False
    cfg = load_embedding_config()
    return resolve_local_model_dir(cfg) is not None


def _ensure_loaded(cfg: Dict[str, Any]) -> Tuple[Any, Any]:
    """Lazily load ONNX Runtime (CPUExecutionProvider only) + Tokenizer."""
    global _SESSION, _TOKENIZER, _LOADED_KEY, _LOAD_FAILED_KEY

    model_id = (cfg.get("model_id") or "").strip()
    revision = (cfg.get("revision") or "").strip()
    key = (model_id, revision)

    if _SESSION is not None and _TOKENIZER is not None and _LOADED_KEY == key:
        return _SESSION, _TOKENIZER
    if _LOAD_FAILED_KEY == key:
        return None, None

    snap = resolve_local_model_dir(cfg)
    if snap is None:
        _LOAD_FAILED_KEY = key
        return None, None

    try:
        import onnxruntime as ort
        from tokenizers import Tokenizer

        onnx_path = snap / cfg.get("onnx_file", "onnx/model_int8.onnx")
        tok_path = snap / cfg.get("tokenizer_file", "tokenizer.json")
        max_length = int(cfg.get("max_length", 768))
        cpu_threads = int(cfg.get("cpu_threads", 16))

        opts = ort.SessionOptions()
        opts.intra_op_num_threads = max(1, min(cpu_threads, os.cpu_count() or 4))
        opts.inter_op_num_threads = 1
        opts.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_ALL

        # Strictly CPUExecutionProvider: GPU VRAM remains untouched.
        session = ort.InferenceSession(
            str(onnx_path),
            sess_options=opts,
            providers=["CPUExecutionProvider"],
        )
        tokenizer = Tokenizer.from_file(str(tok_path))
        pad_id = tokenizer.token_to_id("<pad>")
        if pad_id is None:
            pad_id = tokenizer.token_to_id("[PAD]")
        if pad_id is None:
            pad_id = 1
        tokenizer.enable_padding(pad_id=pad_id, pad_token="<pad>")
        tokenizer.enable_truncation(max_length=max_length)

        _SESSION = session
        _TOKENIZER = tokenizer
        _LOADED_KEY = key
        _LOAD_FAILED_KEY = None
        logger.info("[KNOWLEDGE-EMBED] Loaded %s on CPUExecutionProvider (%s)", model_id, snap.name)
        return _SESSION, _TOKENIZER
    except Exception as exc:  # noqa: BLE001
        logger.warning("[KNOWLEDGE-EMBED] Could not load local ONNX model %s: %s", model_id, exc)
        _LOAD_FAILED_KEY = key
        return None, None


def _l2_normalize(vecs: np.ndarray) -> np.ndarray:
    arr = np.asarray(vecs, dtype=np.float32)
    if arr.ndim == 1:
        arr = arr[None, :]
    norms = np.linalg.norm(arr, axis=-1, keepdims=True)
    return arr / np.clip(norms, 1e-12, None)


def _run_batch(session: Any, tokenizer: Any, texts: List[str], expected_dim: int) -> np.ndarray:
    encs = tokenizer.encode_batch(texts)
    input_ids = np.array([e.ids for e in encs], dtype=np.int64)
    attention_mask = np.array([e.attention_mask for e in encs], dtype=np.int64)

    input_names = {inp.name for inp in session.get_inputs()}
    feeds: Dict[str, Any] = {"input_ids": input_ids, "attention_mask": attention_mask}
    if "token_type_ids" in input_names:
        feeds["token_type_ids"] = np.zeros_like(input_ids, dtype=np.int64)

    output_names = [o.name for o in session.get_outputs()]
    if "sentence_embedding" in output_names:
        outs = session.run(["sentence_embedding"], feeds)
        return _l2_normalize(outs[0])

    outs = session.run(None, feeds)
    for arr in outs:
        if isinstance(arr, np.ndarray) and arr.ndim == 2 and arr.shape[-1] == expected_dim:
            return _l2_normalize(arr)
    return _l2_normalize(outs[0][:, 0, :])


def embed_texts(
    texts: List[str],
    *,
    is_query: bool = False,
    batch_size: Optional[int] = None,
    cfg: Optional[Dict[str, Any]] = None,
) -> Optional[np.ndarray]:
    """Encode texts into L2-normalized float32 vectors of shape (N, dim).

    Uses length-sorted batching to minimize padding overhead on CPU while
    preserving input ordering. Returns None when disabled or unavailable.
    """
    cfg = cfg if cfg is not None else load_embedding_config()
    expected_dim = int(cfg.get("dimensions", 768))

    if not texts:
        return np.zeros((0, expected_dim), dtype=np.float32)

    if _TEST_EMBED_FN is not None:
        return _l2_normalize(_TEST_EMBED_FN(list(texts)))

    if not embeddings_enabled():
        return None

    prefix = str(cfg.get("query_prefix" if is_query else "passage_prefix", "") or "")
    prefixed = [prefix + t for t in texts] if prefix else list(texts)
    bs = max(1, int(batch_size or cfg.get("batch_size", 16)))

    with _LOCK:
        session, tokenizer = _ensure_loaded(cfg)
        if session is None or tokenizer is None:
            return None
        if len(prefixed) == 1:
            return _run_batch(session, tokenizer, prefixed, expected_dim)

        order = sorted(range(len(prefixed)), key=lambda i: len(prefixed[i]))
        out: Optional[np.ndarray] = None
        for start in range(0, len(order), bs):
            idxs = order[start : start + bs]
            batch = [prefixed[i] for i in idxs]
            vecs = _run_batch(session, tokenizer, batch, expected_dim)
            if out is None:
                out = np.zeros((len(prefixed), vecs.shape[1]), dtype=np.float32)
            for pos, orig_i in enumerate(idxs):
                out[orig_i] = vecs[pos]
        return out


def embed_query(query: str) -> Optional[np.ndarray]:
    """Encode a single search query (1D float32 unit vector), with bounded cache."""
    q = (query or "").strip()
    if not q:
        return None

    cfg = load_embedding_config()
    model_id = (cfg.get("model_id") or "test").strip()
    cache_key = (model_id, q)
    if _TEST_EMBED_FN is None and cache_key in _QUERY_EMBED_CACHE:
        return _QUERY_EMBED_CACHE[cache_key]

    mat = embed_texts([q], is_query=True, batch_size=1, cfg=cfg)
    vec = mat[0] if (mat is not None and len(mat) == 1) else None

    if _TEST_EMBED_FN is None:
        if len(_QUERY_EMBED_CACHE) >= _QUERY_EMBED_CACHE_MAX:
            _QUERY_EMBED_CACHE.clear()
        _QUERY_EMBED_CACHE[cache_key] = vec
    return vec


def set_embedder_for_testing(fn: Optional[Callable[[List[str]], np.ndarray]]) -> None:
    """Inject a deterministic embedding function in unit tests (None to clear)."""
    global _TEST_EMBED_FN
    _TEST_EMBED_FN = fn
    _QUERY_EMBED_CACHE.clear()


def reset_cache() -> None:
    """Clear cached query vectors and load-failure state."""
    global _LOAD_FAILED_KEY
    _QUERY_EMBED_CACHE.clear()
    _LOAD_FAILED_KEY = None
