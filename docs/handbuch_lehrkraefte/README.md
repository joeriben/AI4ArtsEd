# ATELIER · Handbuch für Lehrkräfte (`docs/handbuch_lehrkraefte/`)

**Stand:** 29. November 2026 (deterministisch generiert aus `docs/ssot/`)

Dieses Verzeichnis enthält die deutsche Buch- und Druckausgabe des Lehrkräfte-Handbuchs zu ATELIER. Primärquelle aller Inhalte, Unterrichtsbeispiele, Literaturangaben und Übersichtsmatrizen ist die maschinenlesbare Informationsstruktur unter [`docs/ssot/`](../ssot/).

## Dateien

- `quellen/00_vorspann.md` bis `quellen/12_anhang_matrizen.md`: aus `docs/ssot/` generierte Kapiteldateien mit Orts-Ankern (`<!-- place:NN route:... -->`).
- `orte_manifest.json`: aus `docs/ssot/places/*.yaml` generierte Zuordnung aller 33 Plattform-Orte.
- `HANDBUCH.md`: konsolidierte Gesamtfassung (geprüft über `bau_handbuch.py --check`).
- `build_handbuch_pdf.py` und `ATELIER_Handbuch_fuer_Lehrkraefte.pdf`: versioniertes PDF-Bauskript und gesetztes A4-Handbuch mit Prüfsumme `ssot_sha256` in den PDF-Metadaten.

## Neubau und Prüfung

Alle Dateien dieses Verzeichnisses werden ausschließlich über `venv/bin/python devserver/scripts/build_from_ssot.py` neu erzeugt und über `venv/bin/python devserver/scripts/build_from_ssot.py --check` auf Abweichungsfreiheit geprüft.
