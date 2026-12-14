"""
Give Tier-O library documents without an address the DOI of the work.

A document card on Together names, under its title, the address the library
records for the work (library_doi.work_link, 2026-12-08). Of the 108
published documents on 2026-12-08, 48 recorded none. Since that day the
upload records the work's DOI where it can show it to be the work's
(knowledge_ingest_service.build_front_matter); this script does the same once
for the documents that came in before.

For each Tier-O document whose front matter has an empty `url`, it collects
the DOIs that are named for it:

  1. in the operator's note (`hinweis`) and the source line (`quelle`);
  2. in the opening of the stored extraction (`<doc_id>.raw.md`) and on the
     first page of the stored PDF original (read with pypdfium2 where it is
     importable, else with poppler's pdftotext where it is installed);
  3. with --crossref: in the Crossref search results whose title, year and
     first author are the document's. This sends the title, year and first
     author of each such document to api.crossref.org.

It then asks doi.org for each DOI's own record (sending the DOI and nothing
else) and keeps the one whose title, year and first author are the
document's (library_doi.choose_doi). Where none passes, or two different ones
do, nothing is written.

A DOI that another document records for itself (in its `url`, `quelle` or
`hinweis`) is not taken from an opening or a Crossref search for this one: a
review draft and its published edition share title and authors a year apart,
and the DOI belongs to the edition (on 2026-12-08 the OECD draft of May 2025
was otherwise given the DOI of the 2026 edition). A DOI chosen for two
documents in one run is written for neither.

With --write the DOI's resolver link is written into
`url` (knowledge_library.set_operator_meta; the body stays untouched) and the
index is rebuilt once at the end. Without --write nothing is written.

USAGE (on the installation, from the repository root, in the devserver venv):
    python3 devserver/scripts/library_doi_backfill.py --crossref
    python3 devserver/scripts/library_doi_backfill.py --crossref --write
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple

_DEVSERVER_DIR = Path(__file__).resolve().parents[1]
if str(_DEVSERVER_DIR) not in sys.path:
    sys.path.insert(0, str(_DEVSERVER_DIR))

import config  # noqa: E402
from my_app.services import knowledge_library as kl  # noqa: E402
from my_app.services import library_doi  # noqa: E402

CROSSREF_API = "https://api.crossref.org/works"


def _originals(doc_id: str) -> List[Path]:
    """The stored extraction and PDF of a Tier-O document, where present."""
    found: List[Path] = []
    roots = [Path(config.KNOWLEDGE_ORIGINALS_DIR) / "operator",
             Path(config.KNOWLEDGE_SOURCE_ROOT) / "operator",
             Path(config.KNOWLEDGE_WORK_ROOT)]
    for root in roots:
        if not root.is_dir():
            continue
        for name in (f"{doc_id}.raw.md", f"{doc_id}.pdf"):
            direct = root / name
            if direct.is_file():
                found.append(direct)
                continue
            found.extend(p for p in root.glob(f"**/{name}") if p.is_file())
    return found


def _opening_text(path: Path) -> str:
    if path.suffix == ".md":
        return library_doi.opening(path.read_text(encoding="utf-8"))
    try:
        import pypdfium2 as pdfium  # type: ignore
    except ImportError:
        # The devserver venv has no PDF library; poppler's pdftotext reads the
        # first page where it is installed.
        tool = shutil.which("pdftotext")
        if not tool:
            return ""
        done = subprocess.run([tool, "-f", "1", "-l", "1", "-enc", "UTF-8", str(path), "-"],
                              capture_output=True, text=True)
        return done.stdout if done.returncode == 0 else ""
    doc = pdfium.PdfDocument(str(path))
    try:
        if len(doc) == 0:
            return ""
        return doc[0].get_textpage().get_text_range()
    finally:
        doc.close()


def _crossref(title: str, authors: str, year: str) -> List[str]:
    first = library_doi.first_author(authors)
    params = {"query.bibliographic": f"{title} {year}".strip(), "rows": 5,
              "select": "DOI,title,subtitle,author,issued,type"}
    if first:
        params["query.author"] = first
    req = urllib.request.Request(
        CROSSREF_API + "?" + urllib.parse.urlencode(params),
        headers={"User-Agent": library_doi.USER_AGENT})
    with urllib.request.urlopen(req, timeout=60) as resp:
        items = json.load(resp)["message"]["items"]
    return library_doi.crossref_matches(items, title, authors, year)


def _reindex() -> int:
    cmd = [str(config.KNOWLEDGE_INDEX_PYTHON), str(config.KNOWLEDGE_INDEX_SCRIPT),
           "--db", str(config.KNOWLEDGE_INDEX_DB),
           "--library", str(config.KNOWLEDGE_LIBRARY_DIR),
           "--tier-o", str(config.KNOWLEDGE_TIER_O_DIR)]
    return subprocess.run(cmd, env=os.environ.copy()).returncode


def _claims(tier_o: Path) -> Dict[str, Set[str]]:
    """The DOIs each document records for itself (url, quelle, hinweis)."""
    out: Dict[str, Set[str]] = {}
    for md_path in sorted(tier_o.glob("*.md")):
        try:
            fm = kl._admin_parse_front_matter(md_path.read_text(encoding="utf-8"))
        except Exception:  # noqa: BLE001 - reported where the document itself is read
            continue
        doc_id = str(fm.get("id") or md_path.stem)
        for field in ("url", "quelle", "hinweis"):
            for doi in library_doi.dois_in(str(fm.get(field) or "")):
                out.setdefault(doi.lower(), set()).add(doc_id)
    return out


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--crossref", action="store_true",
                    help="also search Crossref (sends title, year, first author)")
    ap.add_argument("--write", action="store_true",
                    help="write the DOI into url and rebuild the index")
    ap.add_argument("--doc", help="only this doc_id")
    args = ap.parse_args(argv)

    tier_o = Path(config.KNOWLEDGE_TIER_O_DIR)
    claims = _claims(tier_o)
    chosen: Dict[str, str] = {}
    for md_path in sorted(tier_o.glob("*.md")):
        try:
            got = _one(md_path, args, claims)
        except Exception as e:  # noqa: BLE001 - one unreadable document stops no other
            print(f"ERROR    {md_path.stem}: {type(e).__name__}: {e}")
            continue
        if got:
            chosen[got[0]] = got[1]
    by_doi: Dict[str, List[str]] = {}
    for doc_id, doi in chosen.items():
        by_doi.setdefault(doi.lower(), []).append(doc_id)
    written = 0
    for doc_id, doi in chosen.items():
        others = [d for d in by_doi[doi.lower()] if d != doc_id]
        if others:
            print(f"shared   {doc_id}: {doi} was also chosen for {', '.join(others)}; written for none")
            continue
        if not args.write:
            continue
        try:
            if kl.set_operator_meta(doc_id, url=library_doi.doi_url(doi)):
                written += 1
        except Exception as e:  # noqa: BLE001
            print(f"ERROR    {doc_id}: {type(e).__name__}: {e}")
    if args.write and written:
        print(f"{written} written; rebuilding the index")
        try:
            rc = _reindex()
        except Exception as e:  # noqa: BLE001
            print(f"the index was not rebuilt ({e}); rebuild it before the cards show the addresses")
            return 1
        if rc != 0:
            print("the index was not rebuilt; rebuild it before the cards show the addresses")
        return rc
    return 0


def _one(md_path: Path, args: argparse.Namespace,
         claims: Dict[str, Set[str]]) -> Optional[Tuple[str, str]]:
    """The document's id and the DOI chosen for it, or None."""
    fm = kl._admin_parse_front_matter(md_path.read_text(encoding="utf-8"))
    doc_id = str(fm.get("id") or md_path.stem)
    if args.doc and doc_id != args.doc:
        return None
    if str(fm.get("url") or "").strip():
        return None
    title = str(fm.get("titel") or "")
    authors = str(fm.get("autor") or "")
    year = str(fm.get("jahr") or "")
    own: List[str] = []
    for field in ("hinweis", "quelle"):
        own += library_doi.dois_in(fm.get(field, ""))
    found: List[str] = []
    for orig in _originals(doc_id):
        found += library_doi.dois_in(_opening_text(orig))
    if args.crossref:
        try:
            found += _crossref(title, authors, year)
        except Exception as e:  # noqa: BLE001 - one search failing skips one source
            print(f"  crossref failed for {doc_id}: {e}")
        time.sleep(0.5)
    mine = {d.lower() for d in own}
    elsewhere = {d for d in found if d.lower() not in mine and claims.get(d.lower(), set()) - {doc_id}}
    if elsewhere:
        print(f"  {doc_id}: left out, recorded by another document: {', '.join(sorted(elsewhere))}")
    named = own + [d for d in found if d not in elsewhere]
    doi = library_doi.choose_doi(named, title, authors, year, library_doi.lookup_csl)
    if not doi:
        print(f"none     {doc_id}  (named: {len(set(d.lower() for d in named))})")
        return None
    print(f"DOI      {doc_id}: {doi}")
    return doc_id, doi


if __name__ == "__main__":
    sys.exit(main())
