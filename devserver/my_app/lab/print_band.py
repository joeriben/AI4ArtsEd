"""What the band under a printed picture says, as a course leader has it set.

The print sheet (public/ai4artsed-frontend/src/lib/printMedia.ts) and the PDF
export carry a band below the picture (project lead, 2026-12-23: „Konfigurierbar
wäre super“). `User.print_band` holds which parts of the record stand on it, as
their names joined by commas, or `OFF` for a sheet with the picture alone. It
holds as the visible AI sign does (`Snapshot.ai_sign`): for the account's own use
and for the courses it leads.

Location: devserver/my_app/lab/print_band.py
"""
from typing import Iterable, List, Optional

#: The parts, in the order the settings name them.
PARTS = ("original", "interception", "model", "numbers", "date")
#: Every part, which is what a new account starts with.
ALL = ",".join(PARTS)
#: No band at all; an empty value is a band without a part of the record.
OFF = "-"


def parts_of(stored: Optional[str]) -> Optional[List[str]]:
    """The parts a stored value names, or None where the band is off."""
    if stored is None:
        return list(PARTS)
    if stored == OFF:
        return None
    named = stored.split(",")
    return [part for part in PARTS if part in named]


def stored_as(parts: Optional[Iterable[str]]) -> str:
    """The value that stores these parts; None switches the band off."""
    if parts is None:
        return OFF
    wanted = set(parts)
    return ",".join(part for part in PARTS if part in wanted)
