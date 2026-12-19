"""A public Zotero group as a searchable source (parser 'zotero_group').

The search of the Zotero web API matches titles, creators and years and joins
several words with AND, so a topic that stands only in an abstract is not
found. The group's bibliographic records are therefore read from the API into
memory and searched here, abstracts and tags included (SQLite FTS5, bm25).
Nothing is written to disk, and what a participant searches for never leaves
this server. The API reports the version of the group: an unchanged group
costs one short request per REFRESH_S, a changed one is read anew.
"""
from __future__ import annotations

import logging
import re
import sqlite3
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from typing import Any, Dict, List, Optional

import requests

logger = logging.getLogger(__name__)

HEADERS = {"Zotero-API-Version": "3", "User-Agent": "website-search"}
TIMEOUT_S = 15
PAGE_SIZE = 100          # the API's maximum
REFRESH_S = 600
RETRY_S = 60            # after a failure with nothing read yet
SNIPPET_CHARS = 300
_NOT_A_WORK = {"attachment", "note", "annotation"}

_LOCK = threading.Lock()
_GROUPS: Dict[str, Dict[str, Any]] = {}
_FAILED: Dict[str, Any] = {}


def _get(url: str, params: Dict[str, Any], version: Optional[str] = None):
    headers = dict(HEADERS)
    if version:
        headers["If-Modified-Since-Version"] = version
    resp = requests.get(url, params=params, headers=headers, timeout=TIMEOUT_S)
    resp.raise_for_status()
    return resp


def _creators(data: Dict[str, Any]) -> List[str]:
    people = data.get("creators") or []
    authors = [c for c in people if c.get("creatorType") == "author"] or people
    names = (c.get("name") or f"{c.get('firstName', '')} {c.get('lastName', '')}" for c in authors)
    return [n.strip() for n in names if n and n.strip()]


def _record(item: Dict[str, Any], base_url: str,
            collections: Dict[str, str]) -> Optional[Dict[str, Any]]:
    data = item.get("data") or {}
    title = (data.get("title") or "").strip()
    if not title or data.get("itemType") in _NOT_A_WORK:
        return None
    year = re.search(r"\b(1[5-9]|20)\d{2}\b", data.get("date") or "")
    doi = (data.get("DOI") or "").strip()
    return {
        "key": item["key"],
        "title": title,
        "url": f"{base_url}/items/{item['key']}",
        "creators": _creators(data),
        "year": year.group(0) if year else "",
        # Some imported records carry a publisher's whole contact block.
        "published_in": next((v for v in ((data.get(k) or "").strip() for k in (
            "publicationTitle", "proceedingsTitle", "bookTitle", "websiteTitle",
            "blogTitle", "repository", "institution", "publisher",
        )) if v and "@" not in v), ""),
        "link": (f"https://doi.org/{doi}" if doi and not doi.startswith("http")
                 else doi or (data.get("url") or "").strip()),
        "abstract": re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", data.get("abstractNote") or "")).strip(),
        "tags": [t["tag"] for t in data.get("tags") or [] if t.get("tag")],
        "collections": [collections[k] for k in data.get("collections") or [] if k in collections],
    }


def _read_group(source: Dict[str, Any], first: requests.Response) -> Dict[str, Any]:
    api_url, base_url = source["search_url"], source["base_url"].rstrip("/")
    total = int(first.headers.get("Total-Results") or 0)
    starts = range(PAGE_SIZE, total, PAGE_SIZE)
    with ThreadPoolExecutor(max_workers=4) as pool:
        rest = list(pool.map(
            lambda s: _get(api_url, {"limit": PAGE_SIZE, "start": s}).json(), starts))
    named = _get(re.sub(r"/items(/top)?$", "/collections", api_url), {"limit": PAGE_SIZE}).json()
    collections = {c["key"]: c["data"]["name"] for c in named}
    records = [r for page in [first.json(), *rest] for r in
               (_record(i, base_url, collections) for i in page) if r]

    con = sqlite3.connect(":memory:", check_same_thread=False)
    con.execute("CREATE VIRTUAL TABLE works USING fts5("
                "title, creators, tags, abstract, tokenize='porter unicode61 remove_diacritics 2')")
    con.executemany(
        "INSERT INTO works(rowid, title, creators, tags, abstract) VALUES (?,?,?,?,?)",
        [(n, r["title"], " ".join(r["creators"]),
          " ".join(r["tags"] + r["collections"]), r["abstract"])
         for n, r in enumerate(records)])
    return {"version": first.headers.get("Last-Modified-Version") or "",
            "records": records, "by_key": {r["key"]: r for r in records}, "index": con}


def _group(source: Dict[str, Any]) -> Dict[str, Any]:
    """The group as of the last check; a group once read outlives an outage."""
    api_url = source["search_url"]
    held = _GROUPS.get(api_url)
    if held and time.monotonic() - held["checked"] < REFRESH_S:
        return held
    failed = _FAILED.get(api_url)
    if failed and not held and time.monotonic() - failed[0] < RETRY_S:
        raise failed[1]
    try:
        first = _get(api_url, {"limit": PAGE_SIZE, "start": 0}, (held or {}).get("version"))
        group = held if first.status_code == 304 else _read_group(source, first)
    except requests.RequestException as e:
        if not held:
            _FAILED[api_url] = (time.monotonic(), e)
            raise
        logger.warning("[ZOTERO] group not refreshed, the last reading stands: %s", e)
        group = held
    group["checked"] = time.monotonic()
    _GROUPS[api_url] = group
    return group


def search(source: Dict[str, Any], query: str, limit: int) -> List[Dict[str, str]]:
    """Ranked hits in the item shape of the website parsers."""
    from my_app.services.knowledge_library import _fts_match_query
    with _LOCK:
        group = _group(source)
        rows = group["index"].execute(
            "SELECT rowid FROM works WHERE works MATCH ? "
            "ORDER BY bm25(works, 4.0, 1.0, 2.0, 1.0) LIMIT ?",
            (_fts_match_query(query), limit)).fetchall()
    return [{
        "title": r["title"],
        "url": r["url"],
        "author": ", ".join(r["creators"][:3]) + (" et al." if len(r["creators"]) > 3 else ""),
        "year": r["year"],
        "snippet": r["abstract"][:SNIPPET_CHARS],
    } for r in (group["records"][n] for (n,) in rows)]


def _key(url: str) -> str:
    """A work's key; the web library shows one work under several addresses."""
    m = re.search(r"/items/([A-Z0-9]{8})(?:/|$)", url)
    return m.group(1) if m else ""


def creators_read(url: str) -> List[str]:
    """Who wrote the work behind an opened address, from the groups already read."""
    return [name for g in list(_GROUPS.values()) if _key(url) in g["by_key"]
            for name in g["by_key"][_key(url)]["creators"]]


def read(source: Dict[str, Any], url: str) -> Optional[str]:
    """One record as text, headed like a page read; None if the group has no such work."""
    with _LOCK:
        r = _group(source)["by_key"].get(_key(url))
    if r is None:
        return None
    byline = ", ".join(r["creators"]) + (f" ({r['year']})" if r["year"] else "")
    return "\n".join(line for line in (
        f"PAGE: {r['title']}",
        f"URL: {url}",
        "RECORD: " + ". ".join(x for x in (byline.strip(), r["published_in"]) if x),
        f"LINK: {r['link']}" if r["link"] else "",
        f"LICENSE: {source['license_note']}" if source.get("license_note") else "",
        f"Collections: {', '.join(r['collections'])}" if r["collections"] else "",
        f"Abstract: {r['abstract']}" if r["abstract"] else "The record carries no abstract.",
        "This is the bibliographic record. The text of the work itself is not part of it.",
    ) if line)
