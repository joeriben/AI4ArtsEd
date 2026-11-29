#!/usr/bin/env python3
"""Replace the licence the upload form used to write by itself.

Until 2026-11-28 the upload form of the knowledge library wrote
"Alle Rechte vorbehalten — nur interne Nutzung" into every Tier-O document
whose licence field was left blank. This script gives each such document the
licence its own text states (knowledge_licence.detect_licence), read from the
stored extraction resources/knowledge_originals/operator/<doc_id>.raw.md. A
document without a stored extraction gets "No license statement", to be
checked in its profile. Every other value is the operator's and stays; each
document is read again right before its write, and one whose licence changed
in the meantime is left alone.

Runs in the devserver venv, while no document of the library is being
processed (a queued reprocess carries the licence it read when it was
queued). Lists by default; writes only with --apply. The index follows at the
next backend start (the start scripts rebuild it).

USAGE
    venv/bin/python devserver/scripts/knowledge_licence_migrate.py           # list
    venv/bin/python devserver/scripts/knowledge_licence_migrate.py --apply   # write
"""
from __future__ import annotations

import argparse
import sys
from collections import Counter
from pathlib import Path
from typing import List, Tuple

DEVSERVER = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(DEVSERVER))

import config  # noqa: E402
from my_app.services import knowledge_library as kl  # noqa: E402
from my_app.services import knowledge_licence  # noqa: E402

OLD_DEFAULT = "Alle Rechte vorbehalten — nur interne Nutzung"


def planned() -> List[Tuple[str, str, str]]:
    """(doc_id, new licence, where it was read) for every Tier-O document that
    carries the old default."""
    originals = Path(config.KNOWLEDGE_ORIGINALS_DIR) / "operator"
    rows = []
    for path in sorted(Path(config.KNOWLEDGE_TIER_O_DIR).glob("*.md")):
        item = kl.get_operator_item(path.stem)
        if not item or item.get("lizenz") != OLD_DEFAULT:
            continue
        raw = originals / f"{path.stem}.raw.md"
        if raw.is_file():
            text = raw.read_text(encoding="utf-8", errors="replace")
            rows.append((path.stem, knowledge_licence.detect_licence(text), "text"))
        else:
            rows.append((path.stem, knowledge_licence.NONE, "no stored text"))
    return rows


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--apply", action="store_true", help="write the new licences")
    a = ap.parse_args()

    rows = planned()
    for doc_id, licence, source in rows:
        print(f"{doc_id}\t{licence}\t{source}")
    counts = Counter("CC" if licence.startswith("CC") else licence for _, licence, _ in rows)
    print(f"\n{len(rows)} documents carry the old default: {dict(counts)}")
    if not a.apply:
        print("Nothing written (list only; --apply writes).")
        return 0
    written, changed = 0, []
    for doc_id, licence, _ in rows:
        item = kl.get_operator_item(doc_id)
        if not item or item.get("lizenz") != OLD_DEFAULT:
            changed.append(doc_id)
            continue
        kl.set_operator_meta(doc_id, lizenz=licence)
        written += 1
    print(f"Written: {written}." + (f" Changed in the meantime, left alone: {changed}"
                                     if changed else ""))
    print("The index follows at the next backend start.")
    return 1 if changed else 0


if __name__ == "__main__":
    sys.exit(main())
