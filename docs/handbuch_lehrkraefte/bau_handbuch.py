#!/usr/bin/env python3
"""Setzt docs/handbuch_lehrkraefte/HANDBUCH.md deterministisch aus quellen/*.md zusammen und prüft alle 33 Orts-Anker."""
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
QUELLEN = HERE / "quellen"
OUT_MD = HERE / "HANDBUCH.md"

PLACE_OPEN_RE = re.compile(r"^<!-- place:(\d\d) route:(\S+) -->\n?", re.M)
PLACE_CLOSE_RE = re.compile(r"^<!-- /place:(\d\d) -->\n?", re.M)
FIGURE_TAG_RE = re.compile(r"^<!-- (?:figure:[a-z0-9_]+|/figure) -->\n?", re.M)


def build(check_only: bool = False) -> int:
    files = sorted(QUELLEN.glob("[0-9][0-9]_*.md"))
    if not files:
        print("ERROR: keine Quelldateien in quellen/ gefunden.", file=sys.stderr)
        return 1
    combined_marked = "\n\n".join(f.read_text(encoding="utf-8").strip() for f in files) + "\n"
    opens = PLACE_OPEN_RE.findall(combined_marked)
    closes = PLACE_CLOSE_RE.findall(combined_marked)
    nums = sorted(n for n, _ in opens)
    expected = [f"{i:02d}" for i in range(1, 34)]
    if nums != expected or sorted(closes) != expected:
        print(f"ERROR: Orts-Anker unvollständig: opens={nums}, closes={sorted(closes)}", file=sys.stderr)
        return 1
    clean = PLACE_OPEN_RE.sub("", combined_marked)
    clean = PLACE_CLOSE_RE.sub("", clean)
    clean = FIGURE_TAG_RE.sub("", clean)
    clean = re.sub(r"\n{3,}", "\n\n", clean).strip() + "\n"
    if check_only:
        if not OUT_MD.exists() or OUT_MD.read_text(encoding="utf-8") != clean:
            print("ERROR: HANDBUCH.md weicht von quellen/*.md ab. Bitte bau_handbuch.py ausführen.", file=sys.stderr)
            return 1
        print(f"OK: HANDBUCH.md stimmt zeichengleich mit {len(files)} Quelldateien und 33 Orts-Ankern überein.")
        return 0
    OUT_MD.write_text(clean, encoding="utf-8")
    print(f"Wrote {OUT_MD.name} ({len(clean)} Zeichen) aus {len(files)} Quelldateien (33 Orte verifiziert).")
    return 0


if __name__ == "__main__":
    sys.exit(build(check_only="--check" in sys.argv))
