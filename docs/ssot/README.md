# Machine-Readable Single Source of Truth (`docs/ssot/`)

`docs/ssot/` is the single, schema-validated, machine-readable primary data store for all descriptive, operational, pedagogical, scenario-based and bibliographic information about ATELIER. `devserver/scripts/build_from_ssot.py` generates every downstream handbook (Markdown, PDF and editable DOCX), runtime agent knowledge file, use report, in-app documentation tab, overview matrix, `README.md` summary and website export deterministically from this directory.

## Four Typed Data Layers

1. **`platform.yaml` (Layer A · Platform Framework & Governance):**
   Educational-theoretical position, the two platform-wide principles, the five work areas, sign-in, course/seat-code/schedule governance, the four safety levels, provenance/retention rules, cross-cutting header tools, shared in-app documentation tabs (`tabs`, `welcome`, `principles`, `workshop`), umbrella module metadata, competence domain labels and `README.md` overview templates.
2. **`groups/00..06_*.yaml` and `places/01..33_*.yaml` (Layer B · Places & Groups):**
   Typed records for all 33 platform places and the six Latent Lab groups, separating `code_anchors` (`router_route`, `vue_component`, `catalogue_id`, `i18n_name_key`, `ui_refs`), `title`, `summary_short`, `purpose_and_concept`, `surface_and_elements`, `operation`, `pitfalls`, `in_app_guide`, `aesthetic_framing`, `module_overview` and `use_report_meta`.
3. **`scenarios/01..33_*.yaml` (Layer C · Teaching Scenarios & Framework Mappings):**
   All 134 teaching scenarios (`in_handbook: true` marks the 44 flagship handbook examples with paired German and English fields) plus typed mappings (`direct_a`, `adapted_b`, `beyond_framework_en`, `non_fits_en`) resolved against `docs/ailit/learner_expectations.tsv`.
4. **`bibliography.yaml` (Layer D · Primary Literature):**
   All cited primary publications recorded once with `cite_key`, bibliographic metadata, URL/DOI and section-specific annotations.

## Validation, Live UI Tokens and Paired Field Sync

- **Schema (`schema.json`):** Validated via JSON Schema Draft 2020-12 (`jsonschema`).
- **Live UI Tokens (`{{i18n:key.path}}`):** `build_from_ssot.py` resolves surface button and action labels referenced via `{{i18n:...}}` directly against `public/ai4artsed-frontend/src/i18n/de.ts` and `en.ts`. If a key is renamed without updating `docs/ssot/`, `--check` exits with an error; when a label changes in `de.ts` or `en.ts`, a rebuild updates every derived target.
- **Optional Figures (`figures` in `platform.yaml` and `places/*.yaml`):** A place may declare screenshots for the handbook. Each entry carries `id`, `file` (under `docs/handbuch_lehrkraefte/abbildungen/`, at least 2000 px wide), `placement` (`after_handbook_entry`, `after_purpose_section`, `after_surface_section`, `after_operation_section`, `after_layout_section`, `after_access_subsection` (with `section_index`), or `after_paragraph` with `section`, `section_index` and `paragraph_index`), bilingual `label`, `caption` and `alt`, and optionally the `capture` settings the screenshot was taken with. The build numbers figures per chapter in handbook order (`Abb. I.1`, …; `Abb. 1.1`, …), places them in `quellen/*.md`, `HANDBUCH.md`, the PDF and the editable DOCX, lists them per place in `website_export.json`, refuses a figure whose placement finds no target, and keeps them out of `agent_reference.md` and `place_descriptions.json`.
- **Paired Bilingual Field Hashes (`sync_hashes.json`):** `sync_hashes.json` stores 16-character SHA-256 prefixes for every `{de, en}` text pair and for every English twin (next item). If only one language changes, `build_from_ssot.py --check` reports the stale field path until its counterpart is updated and confirmed with `--sync-hashes`.
- **English Twins of the Handbook Prose (SSWO-2026-12-06-handbook-english-edition):** The German handbook fields admit an English twin beside them: a `de` object takes an `en` object (`purpose_and_concept`, `surface_and_elements`, `operation`, `pitfalls` in `places/*.yaml`), a German text field `X_de` takes `X_en`, and inside a German container (`vorspann_sections_de.access_subsections[]`, `core_terms_de[]`, `foundational_terms_de[]`) the fields `heading`, `body_md` and `term` take `heading_en`, `body_md_en`, `term_en`. A twin is optional; where present it mirrors the German field (same keys, same list lengths, same non-text values such as `has_hr` and `level`, a non-empty string for every non-empty German one), checked by `check_en_twins` in `build_from_ssot.py`. The in-app docs subtrees (`in_app_guide`, `in_app_docs_shared`) form no twins; their entries stay paired as `{de, en}` by `entry_id`.
- **9-Language In-App Documentation Queue:** `build_from_ssot.py` writes the nine managed `docs.*` subtrees directly into `en.ts` and `de.ts`; whenever an English `docs.*` value changes during a build, it automatically queues or updates a pending batch translation order (`WO-YYYY-MM-DD-ssot-docs-sync`) for the remaining nine locales (`fr`, `es`, `tr`, `ko`, `uk`, `ar`, `bg`, `he`, `zh-hant`).

## Single Build and Verification Command

```bash
# Regenerate all derived files (Handbook MD + PDF + DOCX, Quick Guide KURZANLEITUNG.md + ATELIER_Kurzanleitung.pdf, agent knowledge, platform_modules.json,
# v1.3 use reports + use_reports.json, ailit_matrix.html, de.ts/en.ts docs.*, README.md, website_export.json):
venv/bin/python devserver/scripts/build_from_ssot.py

# Update paired de/en field hashes after intentional bilingual edits and rebuild:
venv/bin/python devserver/scripts/build_from_ssot.py --sync-hashes

# Non-destructive verification (used in pre-commit and pytest):
venv/bin/python devserver/scripts/build_from_ssot.py --check
```

In the pre-commit gate and test suite, `build_from_ssot.py --check` rejects direct manual edits to generated files.

## Quick Guide (`ATELIER · Kurzanleitung`, 13 Pages A4 Landscape)

- Cover metadata and Page 2 (*Einstieg & Grundorientierung*) live under `quick_guide` in `platform.yaml`, reusing `handbook_header.cover` (logos, hero banner, grant ID, contact line, and `funding_notice`) directly.
- Pages 3–6 and 13 live under `quick_guide` on `places/{02_together,03_contesting,01_flow,05_ueberblick,04_canvas}.yaml`.
- Pages 7–12 live under `quick_guide` on `groups/01..06_*.yaml`, assembling their instrument tables automatically in `group.place_numbers` order from `quick_guide_entry` on `places/06..33_*.yaml`.
- `build_from_ssot.py` generates `docs/handbuch_lehrkraefte/KURZANLEITUNG.md` and invokes `docs/handbuch_lehrkraefte/build_kurzanleitung_pdf.py` to build `docs/handbuch_lehrkraefte/ATELIER_Kurzanleitung.pdf` with `ssot_sha256` provenance binding and `0 px` overflow verification.
