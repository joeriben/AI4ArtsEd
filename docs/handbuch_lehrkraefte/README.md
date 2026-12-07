# ATELIER · Handbuch für Lehrkräfte (`docs/handbuch_lehrkraefte/`)

**Stand:** 30. November 2026 (deterministisch generiert aus `docs/ssot/`)

Dieses Verzeichnis enthält die deutsche Buch-, Druck- und Bearbeitungsausgabe des Lehrkräfte-Handbuchs zu ATELIER. Primärquelle aller Inhalte, Unterrichtsbeispiele, Abbildungsangaben, Literaturverweise und Übersichtsmatrizen ist die maschinenlesbare Informationsstruktur unter [`docs/ssot/`](../ssot/).

## Dateien

- `quellen/00_vorspann.md` bis `quellen/12_anhang_matrizen.md`: aus `docs/ssot/` generierte Kapiteldateien mit Orts-Ankern (`<!-- place:NN route:... -->`).
- `orte_manifest.json`: aus `docs/ssot/places/*.yaml` generierte Zuordnung aller 33 Plattform-Orte.
- `abbildungen/`: 25 hochauflösende Live-Aufnahmen der Plattformoberfläche (`Abb. I.1` bis `Abb. 5.2`), eingebunden über `docs/ssot/platform.yaml` und `docs/ssot/places/*.yaml`.
- `HANDBUCH.md`: konsolidierte Gesamtfassung (geprüft über `bau_handbuch.py --check`).
- `build_handbuch_pdf.py` und `ATELIER_Handbuch_fuer_Lehrkraefte.pdf`: versioniertes PDF-Bauskript und gesetztes A4-Handbuch mit Prüfsumme `ssot_sha256` in den PDF-Metadaten.
- `build_handbuch_neusatz.py` und `ATELIER_Handbuch_fuer_Lehrkraefte_Neusatz.pdf`: Neusatz im A4-Querformat aus `HANDBUCH.md` und `docs/ssot/platform.yaml` mit Prüfsumme `ssot_sha256` in den PDF-Metadaten; nicht Teil von `build_from_ssot.py`, Aufruf `python3 docs/handbuch_lehrkraefte/build_handbuch_neusatz.py --handbook-dir docs/handbuch_lehrkraefte --platform docs/ssot/platform.yaml --out docs/handbuch_lehrkraefte/ATELIER_Handbuch_fuer_Lehrkraefte_Neusatz.pdf --passes 7`.
- `fonts/`: Schriften des Neusatzes, unverändert aus `google/fonts` mit Lizenztext: Literata, Fira Sans, JetBrains Mono (SIL Open Font License 1.1, ohne reservierten Schriftnamen).
- `build_handbuch_docx.py` und `ATELIER_Handbuch_fuer_Lehrkraefte.docx`: versioniertes DOCX-Bauskript (`python-docx`) und bearbeitbare Gesamtfassung inklusive eingebetteter Abbildungen, Inhaltsverzeichnis, Übersichtsmatrizen und `ssot_sha256`-Metadatenbindung.

## Neubau und Prüfung

Alle Dateien dieses Verzeichnisses werden ausschließlich über `venv/bin/python devserver/scripts/build_from_ssot.py` neu erzeugt und über `venv/bin/python devserver/scripts/build_from_ssot.py --check` auf Abweichungsfreiheit geprüft.
