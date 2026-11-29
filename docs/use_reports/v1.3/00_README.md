# Use reports of the 33 platform places — Version 1.3 (Single Source of Truth consolidation, 2026-11-28)

This directory holds **Version 1.3** (`docs/use_reports/v1.3/`) of the 33 structured English use reports covering the four main workspaces (`01_flow.md` to `04_canvas.md`), the Latent Lab overview (`05_ueberblick.md`) and all 28 Latent Lab instruments (`06_modell_vergleich.md` to `33_lora_explorer.md`).

## Relationship to the canonical German teacher handbook (`docs/handbuch_lehrkraefte/`)

Under the Single-Source-of-Truth consolidation approved for the consolidated release on 2026-11-28 (decision `05cdac12` and translation directive `aa874769`, authored and independently audited on `google/gemini-4-carbon`):
1. The modular German teacher handbook in `docs/handbuch_lehrkraefte/` is the primary authored description of all 33 places, platform principles, course/privacy rules and 44 classroom examples.
2. `docs/use_reports/v1.3/` is its consolidated English structured counterpart for `devserver/scripts/build_use_reports.py` (`VERSION = '1.3'`), feeding `devserver/my_app/knowledge/use_reports.json` and `docs/use_reports/v1.3/ailit_matrix.html`:
   - All **44 approved classroom examples** from the handbook (16 in workspaces `01`–`04` and 28 across Latent Lab `05`–`33`, including the reflexive experiential closing sentences added on 2026-11-24) stand in Section 8 in clear English under stable `S`-identifiers, replacing their earlier precursors without duplication.
   - All remaining verified scenarios (`134` total across the 33 reports) and all **166 direct `(a)`** and **22 adapted `(b)`** AI-Literacy mappings together with both overview matrices remain intact and reproducible (`0` parser warnings, `0` age or grade-level prescriptions).
   - Sections 2, 5, 6 and 7 incorporate the platform decisions through 2026-11-28 (whole turn in Together, `a1eed6cd` flippable world-coordinate memos, Help boundary and ephemeral Contesting Help, /five concurrent runs per signed-in seat or account and spinning ring trigger, *Gemini 4* tier order, `#171` favorite stage restoration and `#174` multi-image reference passing).
   - Historical session logs from 2026-11-02 in Sections 1, 3 and 4 remain preserved as empirical archival records in the `.md` files, while `platform_items.py` serves Help and Together the current place description from `docs/handbuch_lehrkraefte/` rather than historical run transcripts.

Earlier directories `v1.0/`, `v1.1/` and `v1.2/` remain untouched as historical records.
