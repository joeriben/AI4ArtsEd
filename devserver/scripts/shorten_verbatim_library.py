#!/usr/bin/env python3
"""
Take the long passages that repeat the source word for word out of the
library's condensations that are already there.

The condensation does this for every new file (BIBLIOTHEK.md §3.6;
Projektleitung, 2026-11-29: „Verarbeitung kürzt lange Prosa-Läufe ohne
Belegfunktion oder setzt sie in eigene Worte, bevor eine Verdichtung ins Repo
geht“). This script does the same for the files written before: the UNESCO
and research condensations in the repository and the operator's in
devserver/exports/knowledge_library. A long passage has
KNOWLEDGE_VERBATIM_LONG_WORDS words or more and stands in the source as one
piece.

  1. In code (knowledge_processing.cut_long_copies): the caption of a figure
     and a block of LITERATUR that is no reference stand with their opening
     and the omission mark.
  2. With the condensing model (knowledge_processing.revise_long_quotations,
     role KNOWLEDGE_PROCESSING_MODEL): every other block that holds a long
     passage is given to the model on its own, which restates the passage or
     cuts it to a quotation that carries a statement of the block. `--no-model`
     leaves this step out.
  3. The quotation marks are set again (knowledge_processing.mark_verbatim).

A file is written only when it changed, and only when it still holds what the
script read (quote_verbatim_library.write_if_unchanged); a link is left as it
is and named, and so is a file whose source cannot be read. Afterwards the
script counts the long passages that still stand, by where they stand. The
search index is rebuilt afterwards with build_knowledge_index.py.

`--dry-run` counts what the code would cut and what would go to the model; it
asks no model and writes nothing. Every other call writes. `--show N` prints
up to N changed blocks per file, before and after, whole: the model's
revisions are read by a person before the files are used.

USAGE (from the repository root):
    venv/bin/python devserver/scripts/shorten_verbatim_library.py --dry-run
    venv/bin/python devserver/scripts/shorten_verbatim_library.py --doc ID --show 99
    venv/bin/python devserver/scripts/shorten_verbatim_library.py [--tier O R F] --show 99
"""

from __future__ import annotations

import argparse
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import quote_verbatim_library as qvl  # noqa: E402  (puts devserver on the path)
import config  # noqa: E402
from my_app.services import knowledge_checks as kc  # noqa: E402
from my_app.services import knowledge_processing as kp  # noqa: E402

MIN = config.KNOWLEDGE_VERBATIM_MIN_WORDS
LONG = config.KNOWLEDGE_VERBATIM_LONG_WORDS


def remaining(markdown: str, grams: set) -> list:
    """The long passages a condensation still holds, each with where it
    stands: a figure's caption, a figure's description, LITERATUR, the text."""
    found: list = []

    def look(text: str, block) -> None:
        if block.figure:
            rest = text[block.keep:]
            sep = -1 if rest.lstrip().startswith("—") else rest.find(" — ")
            parts = [("figure caption", rest[:sep]), ("figure description", rest[sep:])] \
                if sep >= 0 else [("figure description" if rest.lstrip().startswith("—")
                                   else "figure caption", rest)]
        elif block.section == kp.LITERATUR_SECTION.upper():
            parts = [("LITERATUR", text)]
        else:
            parts = [("text", text[block.keep:])]
        for where, part in parts:
            found.extend((where, c) for c in kp.long_copies(part, grams, MIN, LONG))
        return None

    kp._each_block(markdown.replace("\r\n", "\n"), look)
    return found


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--tier", nargs="+", choices=sorted(qvl.TIERS), default=sorted(qvl.TIERS))
    ap.add_argument("--doc", nargs="+", default=[], help="only these doc_ids")
    ap.add_argument("--dry-run", action="store_true",
                    help="count, write nothing, ask no model")
    ap.add_argument("--no-model", action="store_true",
                    help="only the cuts made in code; no call to the condensing model")
    ap.add_argument("--workers", type=int, default=4, help="model calls side by side")
    ap.add_argument("--show", type=int, default=0,
                    help="print up to N changed lines and N remaining passages per file")
    a = ap.parse_args()

    llm = None
    if not (a.no_model or a.dry_run):
        from my_app import reload_user_settings
        reload_user_settings()     # the model role and its reasoning effort, as the server has them
        llm = kp.default_llm_fn(
            reasoning_effort=str(getattr(config, "KNOWLEDGE_REASONING_EFFORT", "") or ""))
    total_files = total_changed = total_cut = total_revised = total_left = total_quoted = 0
    no_source, unreadable, links, refused, written = [], [], [], [], []
    still: Counter = Counter()
    for tier in a.tier:
        lib, originals = qvl.TIERS[tier]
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
                before = qvl.read_text(path)
                source = kp.stored_source_text(originals, doc_id, qvl.source_sha256(path))
                if not source.strip():
                    no_source.append(f"{tier} {doc_id}")
                    continue
                lang = kp.analysis_lang_of(before)
                grams = kc.verbatim_grams(source, MIN)
                after, n_cut = kp.cut_long_copies(before, source, MIN, LONG)
                notes: list = []
                if llm is not None:
                    after, notes = kp.revise_long_quotations(after, grams, lang, llm,
                                                             workers=max(1, a.workers))
                n_quoted = 0
                if after != before:
                    after, n_quoted = kp.mark_verbatim(after, source, lang, MIN)
                rest = remaining(after, grams)
            except (OSError, UnicodeDecodeError) as e:
                unreadable.append(f"{tier} {doc_id}: {e}")
                continue
            n_revised = sum(1 for n in notes if n.endswith("revised"))
            n_left = len(notes) - n_revised
            still.update((tier, where) for where, _c in rest)
            total_cut += n_cut
            total_revised += n_revised
            total_left += n_left
            total_quoted += n_quoted
            if n_cut or notes or (a.show and rest):
                print(f"[{tier}] {doc_id}: {n_cut} cut, {n_revised} revised, "
                      f"{n_left} left as it is, {len(rest)} long passage(s) remain")
            for note in notes[:a.show] if a.show else []:
                if not note.endswith("revised"):
                    print(f"    {note[:300]}")
            if a.show:
                shown = 0
                old_lines, new_lines = before.split("\n"), after.split("\n")
                gone = [l for l in old_lines if l not in set(new_lines)]
                come = [l for l in new_lines if l not in set(old_lines)]
                for old, new in zip(gone, come):
                    if shown < a.show:
                        print(f"    - {old}\n    + {new}")
                        shown += 1
                for where, copy in rest[:a.show]:
                    print(f"    remains ({where}): {copy[:200]}")
            if after == before:
                continue
            if a.dry_run:
                total_changed += 1
            elif qvl.write_if_unchanged(path, before, after):
                total_changed += 1
                written.append((tier, path, after))
            else:
                refused.append(f"{tier} {doc_id}")

    overwritten = []
    for t, p, text in written:
        try:
            if qvl.read_text(p) != text:
                overwritten.append(f"{t} {p.stem}")
        except (OSError, UnicodeDecodeError):
            overwritten.append(f"{t} {p.stem}")
    verb = "would change" if a.dry_run else "changed"
    print(f"\n{total_files} files read, {verb} {total_changed}: {total_cut} cut in code, "
          f"{total_revised} block(s) revised by the model, {total_left} left as they were, "
          f"{total_quoted} quotation mark pair(s) set")
    if still:
        print("long passages that still stand:")
        for (tier, where), n in sorted(still.items()):
            print(f"    {tier} {where}: {n}")
    for label, items in (("no stored source, left as it is", no_source),
                         ("file or source unreadable, left as it is", unreadable),
                         ("a link, left as it is", links),
                         ("changed on disk while the script ran, not written", refused),
                         ("written, then changed on disk by someone else; run again",
                          overwritten)):
        if items:
            print(f"{label}: {len(items)}")
            for it in items:
                print(f"    {it}")
    if not a.dry_run and total_changed:
        print("Rebuild the search index: venv/bin/python devserver/scripts/build_knowledge_index.py")
    return 1 if (refused or overwritten or unreadable) else 0


if __name__ == "__main__":
    sys.exit(main())
