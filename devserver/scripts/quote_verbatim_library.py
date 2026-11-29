#!/usr/bin/env python3
"""
Set the passages of the library's condensations that repeat their source word
for word in quotation marks, in the files that are already there.

The condensation does this for every new file (knowledge_processing.
mark_verbatim, BIBLIOTHEK.md §3.6; Projektleitung, 2026-11-28: „Die werden
automatisiert in Anführungszeichen gesetzt.“). This script does the same for
the files written before: the UNESCO and research condensations in the
repository and the operator's in devserver/exports/knowledge_library. The
source of a file is its stored original in resources/knowledge_originals/
<tier>/ (knowledge_processing.stored_source_text: the raw text, the extraction
where there is one, the PDF's text layer); a passage that stands in any of
them is set. A file without a stored source stays as it is and is named.

A file is written only when it changed, and only when it still holds what the
script read; a link is left as it is and named, and so is a file whose source
cannot be read. Afterwards the script names every file it wrote that no longer
holds what it wrote, and it measures which stretches of at least
KNOWLEDGE_VERBATIM_MIN_WORDS copied words still stand outside quotation marks,
read as the marking reads them (knowledge_checks.quoted_mask), paragraph by
paragraph, headings and the references of LITERATUR left out. The search
index is rebuilt afterwards with build_knowledge_index.py.

USAGE (from the repository root):
    venv/bin/python devserver/scripts/quote_verbatim_library.py --dry-run
    venv/bin/python devserver/scripts/quote_verbatim_library.py [--tier O R F] [--doc ID ...]
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import tempfile
from pathlib import Path

DEVSERVER = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(DEVSERVER))

import config  # noqa: E402
from my_app.services import knowledge_checks as kc  # noqa: E402
from my_app.services import knowledge_processing as kp  # noqa: E402

TIERS = {
    "F": (Path(config.KNOWLEDGE_LIBRARY_DIR) / "unesco",
          Path(config.KNOWLEDGE_ORIGINALS_DIR) / "unesco"),
    "R": (Path(config.KNOWLEDGE_LIBRARY_DIR) / "research",
          Path(config.KNOWLEDGE_ORIGINALS_DIR) / "research"),
    "O": (Path(config.KNOWLEDGE_TIER_O_DIR),
          Path(config.KNOWLEDGE_ORIGINALS_DIR) / "operator"),
}


def source_sha256(md_path: Path) -> str:
    """The sha256 of the original the condensation was made from, as its
    checks record it (`<doc_id>.checks.json`, key `source`)."""
    checks = md_path.with_name(md_path.stem + ".checks.json")
    try:
        source = json.loads(checks.read_text(encoding="utf-8")).get("source") or {}
    except (OSError, ValueError):
        return ""
    return source.get("sha256", "") if isinstance(source, dict) else ""


# A line that opens a block of its own: a list item, an item counted with a
# letter or a roman number, a heading, a table row, a block quotation, a
# comment.
_BLOCK_START_RE = re.compile(r"^\s*(?:[-*+•]\s|\d{1,9}[.)]\s|\(?(?:[A-Za-z]|[ivxlcdmIVXLCDM]{1,6}"
                             r"|\d{1,3})[.)]\s|#|\||>|<!--)")


def unmarked(markdown: str, grams: set, marks: tuple) -> list:
    """The stretches of at least KNOWLEDGE_VERBATIM_MIN_WORDS words that
    stand word for word in the source (`grams`) and outside quotation marks
    (knowledge_checks.quoted_mask), in the text without front matter and
    headings and without the references of LITERATUR, the lines of one
    paragraph or list item joined, as Markdown joins them."""
    n = config.KNOWLEDGE_VERBATIM_MIN_WORDS
    joined: list = []
    section = ""
    for line in kp._body_of(markdown.replace("\r\n", "\n")).split("\n"):
        if line.startswith("## "):
            section = line[3:].strip().upper()
        if line.lstrip().startswith("#"):
            joined.append("")
        elif joined and joined[-1].strip() and line.strip() and not _BLOCK_START_RE.match(line):
            joined[-1] += " " + line.strip()
        else:
            joined.append(line if section != kp.LITERATUR_SECTION.upper()
                          or not kp._REFERENCE_RE.search(line) else "")
    found: list = []
    for line in joined:
        if not line.strip():
            continue
        quoted = kc.quoted_mask(line, marks)
        toks = list(kc._TOKEN_RE.finditer(line))
        words = [m.group().lower() for m in toks]
        _covered, runs = kc._verbatim_runs(grams, words, n)
        for _length, s, e in runs:
            stretch: list = []
            for k in list(range(s, e)) + [None]:
                if k is not None and not quoted[toks[k].start()]:
                    stretch.append(toks[k].group())
                    continue
                if len(stretch) >= n:
                    found.append(" ".join(stretch))
                stretch = []
    return found


def read_text(path: Path) -> str:
    """The file's text as it is on disk, line ends included."""
    return path.read_bytes().decode("utf-8")


def write_if_unchanged(path: Path, before: str, after: str) -> bool:
    """Write `after` to `path` only if the file still holds `before`."""
    if read_text(path) != before:
        return False
    fd, tmp = tempfile.mkstemp(dir=str(path.parent), prefix=f".{path.name}.", suffix=".tmp")
    try:
        with os.fdopen(fd, "wb") as fh:
            fh.write(after.encode("utf-8"))
            fh.flush()
            os.fsync(fh.fileno())
        os.chmod(tmp, path.stat().st_mode & 0o777)
        if read_text(path) != before:
            os.unlink(tmp)
            return False
        os.replace(tmp, path)
    except BaseException:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise
    return True


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--tier", nargs="+", choices=sorted(TIERS), default=sorted(TIERS))
    ap.add_argument("--doc", nargs="+", default=[], help="only these doc_ids")
    ap.add_argument("--dry-run", action="store_true", help="count, write nothing")
    ap.add_argument("--show", type=int, default=0,
                    help="print up to N changed lines and N remaining runs per file")
    a = ap.parse_args()

    total_files = total_changed = total_quoted = 0
    no_source, unreadable, links, refused, left, written = [], [], [], [], [], []
    for tier in a.tier:
        lib, originals = TIERS[tier]
        if not lib.is_dir():
            print(f"[{tier}] {lib}: no such folder")
            continue
        for path in sorted(lib.glob("*.md")):
            doc_id = path.stem
            if a.doc and doc_id not in a.doc:
                continue
            total_files += 1
            if path.is_symlink():
                links.append(f"{tier} {doc_id}")
                continue
            try:
                before = read_text(path)
                source = kp.stored_source_text(originals, doc_id, source_sha256(path))
                if not source.strip():
                    no_source.append(f"{tier} {doc_id}")
                    continue
                lang = kp.analysis_lang_of(before)
                after, n = kp.mark_verbatim(before, source, lang,
                                            config.KNOWLEDGE_VERBATIM_MIN_WORDS)
                rest = unmarked(after, kc.verbatim_grams(source, config.KNOWLEDGE_VERBATIM_MIN_WORDS),
                                kc.quote_marks(lang))
            except (OSError, UnicodeDecodeError) as e:
                unreadable.append(f"{tier} {doc_id}: {e}")
                continue
            if rest:
                left.append(f"{tier} {doc_id}: {len(rest)}")
                for run in rest[:a.show]:
                    print(f"    [{tier}] {doc_id} remains: {run[:160]}")
            if not n:
                continue
            total_quoted += n
            print(f"[{tier}] {doc_id}: {n} quotation(s)")
            if a.show:
                shown = 0
                for old, new in zip(before.split("\n"), after.split("\n")):
                    if old != new and shown < a.show:
                        print(f"    - {old}\n    + {new}")
                        shown += 1
            if a.dry_run:
                total_changed += 1
            elif write_if_unchanged(path, before, after):
                total_changed += 1
                written.append((tier, path, after))
            else:
                refused.append(f"{tier} {doc_id}")

    overwritten = []
    for t, p, text in written:
        try:
            if read_text(p) != text:
                overwritten.append(f"{t} {p.stem}")
        except (OSError, UnicodeDecodeError):
            overwritten.append(f"{t} {p.stem}")
    verb = "would change" if a.dry_run else "changed"
    print(f"\n{total_files} files read, {verb} {total_changed}, "
          f"{total_quoted} quotation(s) set")
    for label, items in (("no stored source, left as it is", no_source),
                         ("file or source unreadable, left as it is", unreadable),
                         ("a link, left as it is", links),
                         ("changed on disk while the script ran, not written", refused),
                         ("written, then changed on disk by someone else; run again", overwritten),
                         ("stretches of copied words still outside quotation marks", left)):
        if items:
            print(f"{label}: {len(items)}")
            for it in items:
                print(f"    {it}")
    if not a.dry_run and total_changed:
        print("Rebuild the search index: venv/bin/python devserver/scripts/build_knowledge_index.py")
    return 1 if (refused or overwritten or unreadable) else 0


if __name__ == "__main__":
    sys.exit(main())
