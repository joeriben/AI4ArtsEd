"""Machine-readable Single Source of Truth (docs/ssot/) and generated targets.

docs/ssot/ holds the schema-validated YAML source across four layers (platform,
groups/places, scenarios, bibliography). devserver/scripts/build_from_ssot.py
deterministically generates the teachers' handbook (Markdown and PDF), runtime
agent knowledge (agent_reference.md, place_descriptions.json,
platform_modules.json), V 1.3 use reports and matrices, active in-app
documentation tabs in en.ts and de.ts, README overview and website_export.json.

The tests run in the public tree as well (scripts/public_export/export.sh).
Two facts they check stand only in this repository: the export leaves out
docs/ailit/unterstuetzung.tsv, an input of build_use_reports.py, and
docs/archive/. In the public tree those two checks are skipped (#178 B22).
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import pypdf
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from file_modules import REPO  # noqa: E402

sys.path.insert(0, str(REPO / "scripts/public_export"))
import public_files as pf  # noqa: E402

KNOWLEDGE = REPO / "devserver/my_app/knowledge"
USE_REPORTS = KNOWLEDGE / "use_reports.json"
PLACE_DESCRIPTIONS = KNOWLEDGE / "place_descriptions.json"
WEBSITE_EXPORT = KNOWLEDGE / "website_export.json"
HANDBUCH_MD = REPO / "docs/handbuch_lehrkraefte/HANDBUCH.md"
HANDBUCH_PDF = REPO / "docs/handbuch_lehrkraefte/ATELIER_Handbuch_fuer_Lehrkraefte.pdf"
HANDBUCH_DOCX = REPO / "docs/handbuch_lehrkraefte/ATELIER_Handbuch_fuer_Lehrkraefte.docx"
SSOT_DIR = REPO / "docs/ssot"
APP = REPO / "devserver/my_app"

TRASHY_FILES = ("trashy_interface_reference.txt", "trashy_bedienungsanleitung.txt")

EXCLUDED = [
    "docs/ailit/unterstuetzung.tsv",
    "docs/ailit/ZWECK_JE_TEIL.md",
    "docs/ailit/matrix.html",
    "docs/ailit/README.md",
    "docs/AI_LITERACY_FEATURES.md",
    "docs/CANVAS_ARCHITECTURE_PLAN.md",
    "docs/LOOM_CONCEPT.md",
    "docs/RESEARCH_MODE_SPECIFICATION.md",
    "docs/WORK_ORDERS_ARCHIVE.md",
    "docs/SEITENTEXTE_PLAN.md",
    "docs/SPRACHEN.md",
    "docs/MODEL_LICENSES_AUDIT.md",
    "docs/VRAM_MANAGEMENT.md",
    "docs/SAFETY_FILTER_FP_FN_RATES.md",
    "docs/LORA_USER_ISOLATION.md",
    "public/ai4artsed-frontend/src/i18n/WORK_ORDERS.md",
    "docs/ssot/WORK_ORDERS.md",
    "docs/installation/LOCAL_LLM_VRAM_REQUIREMENTS.md",
    "docs/installation/UBUNTU_UPDATE_EXISTING.md",
    "docs/installation/COMFYUI_SAGEATTENTION_BLACKWELL.md",
    "docs/installation/QWEN_IMAGE_EDIT_2511_SETUP.md",
    "docs/installation/HEARTMULA_SETUP.md",
    "docs/installation/ACESTEP15_SETUP.md",
    "docs/installation/HUNYUAN3D_MV_TURBO_SETUP.md",
    "docs/installation/WAN22_LIGHTX2V_LORA_SETUP.md",
]
EXCLUDED_DIRS = [
    "docs/archive/",
    "docs/use_reports/v1.0/",
    "docs/use_reports/v1.1/",
    "docs/use_reports/v1.2/",
]
PUBLIC_DIRS = ["docs/ssot/", "docs/handbuch_lehrkraefte/", "docs/use_reports/v1.3/"]
PUBLIC_TREE = pf.is_public_tree(REPO)


def _use_reports():
    return json.loads(USE_REPORTS.read_text(encoding="utf-8"))


@pytest.mark.skipif(PUBLIC_TREE, reason="the export leaves out docs/ailit/unterstuetzung.tsv, "
                                        "an input of build_use_reports.py")
def test_ssot_master_build_check_passes():
    result = subprocess.run(
        [sys.executable, str(REPO / "devserver/scripts/build_from_ssot.py"), "--check"],
        cwd=REPO, capture_output=True, text=True,
    )
    assert result.returncode == 0, result.stdout + result.stderr


def test_ssot_layers_and_sync_hashes_complete():
    assert (SSOT_DIR / "schema.json").exists()
    assert (SSOT_DIR / "platform.yaml").exists()
    assert (SSOT_DIR / "bibliography.yaml").exists()
    assert len(list((SSOT_DIR / "groups").glob("*.yaml"))) == 7
    assert len(list((SSOT_DIR / "places").glob("*.yaml"))) == 33
    assert len(list((SSOT_DIR / "scenarios").glob("*.yaml"))) == 33
    sync = json.loads((SSOT_DIR / "sync_hashes.json").read_text(encoding="utf-8"))
    assert len(sync) >= 350


def test_website_export_and_pdf_provenance():
    web = json.loads(WEBSITE_EXPORT.read_text(encoding="utf-8"))
    assert web["schema"] == "atelier.website_export.v1"
    assert web["counts"]["places"] == 33
    assert web["counts"]["instruments"] == 28
    assert web["counts"]["scenarios"] == 134
    assert web["counts"]["handbook_examples"] == 44
    assert len(web["places"]) == 33
    assert len(web["bibliography"]) == 57
    assert web["ailit_summary"]["totals"]["direct_a"] == 166
    assert web["ailit_summary"]["totals"]["adapted_b"] == 22

    expected_sha = hashlib.sha256(HANDBUCH_MD.read_bytes()).hexdigest()
    reader = pypdf.PdfReader(str(HANDBUCH_PDF))
    kw = str((reader.metadata or {}).get("/Keywords") or "")
    assert f"ssot_sha256:{expected_sha}" in kw


def test_handbook_docx_provenance_and_figures():
    import zipfile
    import docx

    assert HANDBUCH_DOCX.exists()
    result = subprocess.run(
        [sys.executable, str(REPO / "docs/handbuch_lehrkraefte/build_handbuch_docx.py"), "--check"],
        cwd=REPO, capture_output=True, text=True,
    )
    assert result.returncode == 0, result.stdout + result.stderr

    expected_sha = hashlib.sha256(HANDBUCH_MD.read_bytes()).hexdigest()
    doc = docx.Document(str(HANDBUCH_DOCX))
    assert f"ssot_sha256:{expected_sha}" in (doc.core_properties.keywords or "")
    # 61 inline handbook figures + 3 inline cover graphics = 64 inline shapes; 3 page-anchored cover graphics
    assert len(doc.inline_shapes) == 64
    assert len(doc._element.xpath(".//*[local-name()='anchor']")) == 3
    # ZERO layout tables: solely the two statistical AI-Literacy annex matrices, and zero drawings inside tables
    assert len(doc.tables) == 2
    assert len(doc._element.xpath(".//*[local-name()='tbl']//*[local-name()='drawing']")) == 0
    assert "cover_media:6" in (doc.core_properties.keywords or "")
    assert "figures:61" in (doc.core_properties.keywords or "")

    # Standard fonts only (no Calibri/Cambria) and no Microsoft blue heading colors
    with zipfile.ZipFile(HANDBUCH_DOCX) as zf:
        for xml_name in ("word/document.xml", "word/styles.xml", "word/theme/theme1.xml"):
            if xml_name in zf.namelist():
                xml_txt = zf.read(xml_name).decode("utf-8")
                for bad_font in ("Calibri", "Cambria", "Aptos"):
                    assert bad_font not in xml_txt, f"Forbidden MS font {bad_font} found in {xml_name}"
                assert "1E3A5F" not in xml_txt, f"Blue heading/table color 1E3A5F found in {xml_name}"

    cover_text = "\n".join(p.text for p in doc.paragraphs[:10])
    assert "Handbuch für Lehrkräfte" in cover_text
    assert "Dieses Handbuch wurde automatisiert erstellt" in cover_text
    assert "01JKT2408A" in cover_text
    assert "ucdcae@fau.de" in cover_text


def test_handbook_designcraft_matches_ssot():
    """The native DesignCraft layout package embeds all 62 assets and matches HANDBUCH.md sha256."""
    dc_script = REPO / "docs/handbuch_lehrkraefte/build_handbuch_designcraft.py"
    dc_file = REPO / "docs/handbuch_lehrkraefte/ATELIER_Handbuch_fuer_Lehrkraefte.designcraft"
    assert dc_file.is_file() and dc_file.stat().st_size > 0
    result = subprocess.run(
        [sys.executable, str(dc_script), "--check"],
        cwd=REPO, capture_output=True, text=True,
    )
    assert result.returncode == 0, result.stdout + result.stderr


def test_handbook_cover_on_page_one_toc_on_page_two():
    """Blatt 1 carries the cover from platform.yaml handbook_header.cover, Blatt 2 the
    table of contents, Blatt 3 opens Teil I. Every cover image exists and is non-empty."""
    import yaml

    platform = yaml.safe_load((SSOT_DIR / "platform.yaml").read_text(encoding="utf-8"))
    cov = platform["handbook_header"]["cover"]
    files = (
        [lg["file"] for lg in cov["header_logos"]]
        + [cov["lab_banner_image"], cov["hero_block_image"], cov["funding_logo"]["file"]]
    )
    assert len(files) == 6
    for rel in files:
        img = REPO / "docs/handbuch_lehrkraefte" / rel
        assert img.is_file() and img.stat().st_size > 0, f"cover image {rel} missing or empty"

    pages = pypdf.PdfReader(str(HANDBUCH_PDF)).pages
    p1 = pages[0].extract_text()
    for needle in ("Handbuch für Lehrkräfte", "Dieses Handbuch wurde automatisiert erstellt", "01JKT2408A"):
        assert needle in p1, f"{needle!r} not on PDF page 1"
    assert "inhaltsverzeichnis" in pages[1].extract_text().lower()
    assert "Teil I · Einleitung" in pages[2].extract_text()


def test_docs_work_order_queue_on_en_docs_change(tmp_path):
    sys.path.insert(0, str(REPO / "devserver/scripts"))
    import build_from_ssot as bfs

    managed = {"tabs", "welcome"}
    old_ts = (
        "export default {\n"
        "  docs: {\n"
        "    tabs: {\n"
        "      // comment line\n"
        "      intro: 'Intro',\n"
        "      quoted: 'It\\'s a \\\\ path\\nnext',\n"
        "      gone: 'Gone',\n"
        "    },\n"
        "    welcome: {\n"
        "      title: 'Welcome',\n"
        "    },\n"
        "    other: {\n"
        "      untouched: 'Old',\n"
        "    },\n"
        "  },\n"
        "}\n"
    )
    parsed = bfs._parse_managed_docs_map(old_ts, managed)
    assert set(parsed) == managed
    assert parsed["tabs"]["quoted"] == "It's a \\ path\nnext"

    new_ts = (
        old_ts.replace("intro: 'Intro'", "intro: 'Introduction'")
        .replace("      gone: 'Gone',\n", "      added: 'Added',\n")
        .replace("untouched: 'Old'", "untouched: 'New'")
    )
    changes = bfs.diff_managed_docs_entries(old_ts, new_ts, managed)
    assert changes == {"tabs": [("intro", "CHANGED"), ("added", "NEW"), ("gone", "REMOVED")]}
    assert bfs.diff_managed_docs_entries(old_ts, old_ts, managed) == {}

    wo = tmp_path / "WORK_ORDERS.md"
    original = "# i18n Translation Work Orders\n\n## Pending\n\n### WO-2026-11-01-X: other\n\n- x\n\n## Completed\n\n- done\n"
    wo.write_text(original, encoding="utf-8")

    assert bfs.emit_docs_work_order(wo, {}, date_str="2026-11-30") is False
    assert wo.read_text(encoding="utf-8") == original

    assert bfs.emit_docs_work_order(wo, changes, date_str="2026-11-30") is True
    text = wo.read_text(encoding="utf-8")
    heading = "### WO-2026-11-30-ssot-docs-sync:"
    assert text.count(heading) == 1
    assert text.index("### WO-2026-11-01-X") < text.index(heading) < text.index("\n## Completed")
    assert "| `docs.tabs` | `intro` (CHANGED), `added` (NEW), `gone` (REMOVED) |" in text
    assert "Affected: fr, es, tr, ko, uk, ar, bg, he, zh-hant." in text

    # Same day, second run: a second block joins, NEW+CHANGED stays NEW, NEW+REMOVED cancels.
    second = {
        "tabs": [("added", "CHANGED"), ("intro", "CHANGED")],
        "welcome": [("title", "CHANGED"), ("fresh", "NEW")],
    }
    assert bfs.emit_docs_work_order(wo, second, date_str="2026-11-30") is True
    text = wo.read_text(encoding="utf-8")
    assert text.count(heading) == 1
    assert "| `docs.tabs` | `intro` (CHANGED), `added` (NEW), `gone` (REMOVED) |" in text
    assert "| `docs.welcome` | `title` (CHANGED), `fresh` (NEW) |" in text
    assert text.index(heading) < text.index("\n## Completed")
    assert text.endswith("## Completed\n\n- done\n")

    assert bfs.emit_docs_work_order(wo, {"welcome": [("fresh", "REMOVED")]}, date_str="2026-11-30") is True
    text = wo.read_text(encoding="utf-8")
    assert "| `docs.welcome` | `title` (CHANGED) |" in text
    assert "`fresh`" not in text

    # Cancelling every entry of the day removes the block again.
    wo.write_text(original, encoding="utf-8")
    assert bfs.emit_docs_work_order(wo, {"welcome": [("fresh", "NEW")]}, date_str="2026-11-30") is True
    assert bfs.emit_docs_work_order(wo, {"welcome": [("fresh", "REMOVED")]}, date_str="2026-11-30") is True
    assert wo.read_text(encoding="utf-8") == original

def test_handbook_check_passes():
    result = subprocess.run(
        [sys.executable, str(REPO / "docs/handbuch_lehrkraefte/bau_handbuch.py"), "--check"],
        cwd=REPO, capture_output=True, text=True,
    )
    assert result.returncode == 0, result.stdout + result.stderr


def test_agent_reference_is_current():
    result = subprocess.run(
        [sys.executable, str(REPO / "devserver/scripts/build_agent_reference.py"), "--check"],
        cwd=REPO, capture_output=True, text=True,
    )
    assert result.returncode == 0, result.stdout + result.stderr


def test_use_reports_are_v1_3_without_ages():
    data = _use_reports()
    assert data["version"] == "1.3"
    scenarios = [s for ins in data["instruments"] for s in ins["scenarios"]]
    assert len(data["instruments"]) == 33
    assert scenarios, "no scenarios parsed"
    with_age = [(s["id"], s["grades"]) for s in scenarios if s.get("grades")]
    assert with_age == [], with_age


def test_every_report_route_has_a_place_description():
    routes = {ins["route"] for ins in _use_reports()["instruments"]}
    assert len(routes) == 33
    descriptions = json.loads(PLACE_DESCRIPTIONS.read_text(encoding="utf-8"))
    entries = descriptions["places"] if isinstance(descriptions, dict) and "places" in descriptions else descriptions
    described = {e["route"] for e in (entries.values() if isinstance(entries, dict) else entries)}
    assert routes == described, (routes - described, described - routes)

    sys.path.insert(0, str(REPO / "devserver"))
    from my_app.services.platform_items import place_description_for_route

    missing = [r for r in sorted(routes) if not (place_description_for_route(r) or {}).get("text")]
    assert missing == []


def test_app_reads_agent_reference_and_no_trashy_manual():
    offenders = []
    for path in APP.rglob("*.py"):
        for no, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if line.strip().startswith("#"):
                continue
            if any(name in line for name in TRASHY_FILES):
                offenders.append(f"{path.relative_to(REPO)}:{no}")
    assert offenders == []
    for name in TRASHY_FILES:
        assert not (REPO / "devserver" / name).exists()
        if not PUBLIC_TREE:  # the export leaves out docs/archive/
            assert (REPO / "docs/archive/legacy_manuals" / name).exists()
    registry = (APP / "services/tool_registry.py").read_text(encoding="utf-8")
    assert '"agent_reference.md"' in registry


def test_public_export_carries_handbook_and_v1_3_and_leaves_superseded_out():
    public = set(pf.public_files(REPO))
    assert [p for p in EXCLUDED if p in public] == []
    assert [p for p in public if p.startswith(tuple(EXCLUDED_DIRS))] == []
    for prefix in PUBLIC_DIRS:
        assert any(p.startswith(prefix) for p in public), prefix


def test_no_wrong_chair_address():
    result = subprocess.run(
        ["git", "grep", "-n", "-E", "Bismarck" ".*1" "a"], cwd=REPO, capture_output=True, text=True,
    )
    assert result.returncode == 1, result.stdout


def test_ssot_figures_are_in_the_handbook_and_not_in_agent_knowledge():
    """Every figure the front matter (platform.yaml) or a place declares exists under
    docs/handbuch_lehrkraefte/, is at least 2000 px wide, stands in HANDBUCH.md, and
    stays out of the agent knowledge. The version notice heads HANDBUCH.md and page 1
    of the PDF."""
    import yaml
    from PIL import Image

    handbook_dir = REPO / "docs/handbuch_lehrkraefte"
    handbuch = HANDBUCH_MD.read_text(encoding="utf-8")
    agent_reference = (KNOWLEDGE / "agent_reference.md").read_text(encoding="utf-8")
    place_descriptions = PLACE_DESCRIPTIONS.read_text(encoding="utf-8")

    platform = yaml.safe_load((SSOT_DIR / "platform.yaml").read_text(encoding="utf-8"))
    figures = [("platform.yaml", fig) for fig in platform["vorspann_sections_de"].get("figures") or []]
    place_paths = sorted((SSOT_DIR / "places").glob("*.yaml"))
    assert len(place_paths) == 33, f"{len(place_paths)} place files, expected 33"
    for path in place_paths:
        doc = yaml.safe_load(path.read_text(encoding="utf-8"))
        place_figs = doc.get("figures") or []
        assert len(place_figs) >= 1, f"{path.name} declares no figure"
        figures += [(path.name, fig) for fig in place_figs]
    assert len(figures) == 61, f"{len(figures)} figures declared in platform.yaml and places/*.yaml, expected 61"

    assert "Versionshinweis:" in handbuch
    assert "dieses handbuch wurde automatisiert erstellt" in pypdf.PdfReader(str(HANDBUCH_PDF)).pages[0].extract_text().lower()

    for name, fig in figures:
        img = handbook_dir / fig["file"]
        assert img.is_file(), f"{name}: {fig['file']} missing"
        assert img.stat().st_size > 0, f"{name}: {fig['file']} is empty"
        with Image.open(img) as im:
            assert im.size[0] >= 2000, f"{name}: {fig['file']} is {im.size[0]} px wide"
        assert f"]({fig['file']})" in handbuch, f"{name}: {fig['id']} not in HANDBUCH.md"
        for label, text in (("agent_reference.md", agent_reference), ("place_descriptions.json", place_descriptions)):
            assert fig["file"] not in text, f"{name}: {fig['file']} leaked into {label}"
            assert fig["caption"]["de"] not in text, f"{name}: caption of {fig['id']} leaked into {label}"


def test_ailit_boxes_and_bibliography_integrity():
    """Every AI-Literacy note of the handbook stands in its own box (chapters 1, 2,
    3 and 5, Latent Lab groups 1 to 6; Teil I.1 carries no AI-Literacy box); the agent knowledge keeps them as plain paragraphs.
    bibliography.yaml usages and the chapters' cite_keys match pair for pair, and every
    author-year citation in a chapter's prose resolves to that chapter's literature list."""
    sys.path.insert(0, str(REPO / "devserver/scripts"))
    import build_from_ssot as bfs

    quellen = REPO / "docs/handbuch_lehrkraefte/quellen"
    handbuch = HANDBUCH_MD.read_text(encoding="utf-8")
    assert handbuch.count("<!-- ailit-box -->") == 10
    assert handbuch.count("<!-- /ailit-box -->") == 10
    assert "<!-- ailit-box -->\n> *[AI-Literacy](https://doi.org/10.1787/65cd27d4-en):*" in handbuch
    agent_reference = (KNOWLEDGE / "agent_reference.md").read_text(encoding="utf-8")
    assert "ailit-box" not in agent_reference

    ch1 = (quellen / "01_kapitel_1_together.md").read_text(encoding="utf-8")
    ch2 = (quellen / "02_kapitel_2_ideen_testen.md").read_text(encoding="utf-8")
    group3 = (quellen / "07_latent_lab_gruppe_3_transformers.md").read_text(encoding="utf-8")
    group6 = (quellen / "10_latent_lab_gruppe_6_lora_und_literatur.md").read_text(encoding="utf-8")
    assert "Rimsky" not in ch2
    assert "Sharma" in ch2
    assert "Rimsky" in group3 and "Rimsky" in group6
    assert "Park" not in ch1
    assert "Rohrbach" in ch1
    ch4_literature = group6.split("### 4.8 Weiterführende Literatur", 1)[1]
    assert "Kim, J., Kong, J., & Son, J. (2021)" in ch4_literature

    bundle, errors = bfs.load_and_validate_ssot()
    assert not errors, errors
    assert bfs.check_bibliography_usages(bundle) == []
    assert bfs.check_chapter_citations(bundle, handbuch) == []
    assert len(bfs.chapter_literature(bundle)["ch4"][1]) == 42
def test_handbook_detail_plates_use_white_paper_ground():
    """All 14 composite detail plates (*_detail_*.png) must sit on pure white paper
    (#FFFFFF) rather than a dark #0e121a mounting plate or blue #80baff text headers."""
    import numpy as np
    from PIL import Image

    abb_dir = REPO / "docs/handbuch_lehrkraefte/abbildungen"
    details = sorted(abb_dir.glob("*_detail_*.png"))
    assert len(details) == 14, f"Expected 14 detail plates, found {len(details)}"
    for p in details:
        with Image.open(p) as im:
            a = np.array(im.convert("RGB"))
        for cy, cx in ((2, 2), (2, a.shape[1] - 3), (a.shape[0] - 3, 2), (a.shape[0] - 3, a.shape[1] - 3)):
            assert tuple(int(v) for v in a[cy, cx]) == (255, 255, 255), (
                f"{p.name}: outer corner ({cx},{cy}) is {tuple(int(v) for v in a[cy, cx])}, expected pure white"
            )
        old_dark_bg = ((a[:, :, 0] == 14) & (a[:, :, 1] == 18) & (a[:, :, 2] == 26)).mean()
        assert old_dark_bg < 0.005, f"{p.name}: contains {old_dark_bg*100:.2f}% legacy #0e121a mounting background"
        blue_hdr = (
            (np.abs(a[:, :, 0].astype(int) - 128) <= 2)
            & (np.abs(a[:, :, 1].astype(int) - 186) <= 2)
            & (np.abs(a[:, :, 2].astype(int) - 255) <= 2)
        ).sum()
        assert int(blue_hdr) < 250, f"{p.name}: contains {int(blue_hdr)} legacy #80baff blue header pixels"
def test_handbook_annex_matrices_on_two_clean_pages():
    """The annex must keep Matrix 1 (A.1) completely on the penultimate page and
    Matrix 2 (A.2, all 33 instruments) completely on the final page without splitting."""
    dc_pdf = REPO / "docs/handbuch_lehrkraefte/ATELIER_Handbuch_fuer_Lehrkraefte_DesignCraft.pdf"
    for pdf_path in (HANDBUCH_PDF, dc_pdf):
        assert pdf_path.is_file(), f"Missing {pdf_path.name}"
        pages = pypdf.PdfReader(str(pdf_path)).pages
        p_m1 = pages[-2].extract_text() or ""
        p_m2 = pages[-1].extract_text() or ""
        assert "A.1 Matrix 1" in p_m1, f"{pdf_path.name}: A.1 Matrix 1 missing on penultimate page"
        assert "29/33" in p_m1, f"{pdf_path.name}: Matrix 1 summary (29/33) missing on penultimate page"
        assert "A.2 Matrix 2" not in p_m1, f"{pdf_path.name}: A.2 Matrix 2 leaked onto penultimate page"
        assert "A.2 Matrix 2" in p_m2, f"{pdf_path.name}: A.2 Matrix 2 missing on final page"
        assert "01 Flow" in p_m2 and "33 LoRA Explorer" in p_m2, (
            f"{pdf_path.name}: Matrix 2 is split across pages (01 Flow .. 33 LoRA Explorer must fit on final page)"
        )
        assert "Lesehinweis" in p_m2, f"{pdf_path.name}: Matrix 2 Lesehinweis missing on final page"
def test_handbook_neusatz_pdf_matches_ssot():
    """The A4 landscape edition (Neusatz) and its build script sit beside HANDBUCH.md
    and carry the matching ssot_sha256 provenance digest."""
    neusatz_pdf = REPO / "docs/handbuch_lehrkraefte/ATELIER_Handbuch_fuer_Lehrkraefte_Neusatz.pdf"
    neusatz_py = REPO / "docs/handbuch_lehrkraefte/build_handbuch_neusatz.py"
    assert neusatz_pdf.is_file() and neusatz_pdf.stat().st_size > 0
    assert neusatz_py.is_file() and neusatz_py.stat().st_size > 0
    expected_sha = hashlib.sha256(HANDBUCH_MD.read_bytes()).hexdigest()
    reader = pypdf.PdfReader(str(neusatz_pdf))
    kw = str((reader.metadata or {}).get("/Keywords") or "")
    assert f"ssot_sha256:{expected_sha}" in kw, f"Neusatz PDF sha mismatch: {kw} != {expected_sha}"
    assert len(reader.pages) == 159
    # The build script ships its typefaces: every face it declares exists under fonts/ with its licence.
    spec = importlib.util.spec_from_file_location("build_handbuch_neusatz", neusatz_py)
    neusatz = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(neusatz)
    for *_face, src, _loc in neusatz.FONT_FACES:
        font = neusatz.FONT_DIR / src
        assert font.is_file(), f"Neusatz font missing: {font}"
        assert (font.parent / "OFL.txt").is_file(), f"Neusatz font licence missing beside {font}"


def _validate_against_schema(data: dict, def_name: str) -> list[str]:
    import jsonschema

    schema =json.loads((SSOT_DIR / "schema.json").read_text("utf-8"))
    sub = {"$schema": schema["$schema"], "$defs": schema["$defs"], "$ref": f"#/$defs/{def_name}"}
    return [e.message for e in jsonschema.Draft202012Validator(sub).iter_errors(data)]


def test_schema_admits_english_twins_of_handbook_prose():
    """SSWO-2026-12-06-handbook-english-edition: the English twins validate, unknown keys still fail."""
    import copy

    import yaml

    place = yaml.safe_load((SSOT_DIR / "places/01_flow.yaml").read_text("utf-8"))
    for sec in ("purpose_and_concept", "operation", "pitfalls"):
        place[sec]["en"] = copy.deepcopy(place[sec]["de"])
    place["manifest_heading_en"] = "Flow"
    assert _validate_against_schema(place, "PlaceDoc") == []

    platform = yaml.safe_load((SSOT_DIR / "platform.yaml").read_text("utf-8"))
    vs = platform["vorspann_sections_de"]
    vs["help_paragraph_en"] = "Help"
    vs["header_tools_en"] = list(vs["header_tools_de"])
    vs["access_subsections"][0]["heading_en"] = "Sign-in"
    vs["access_subsections"][0]["body_md_en"] = "Body"
    platform["pedagogical_foundation"]["core_terms_de"][0]["term_en"] = "Prompt Interception"
    platform["appendix_texts_de"]["heading_en"] = "Appendix"
    assert _validate_against_schema(platform, "PlatformDoc") == []

    vs["help_paragraph_fr"] = "Aide"
    assert _validate_against_schema(platform, "PlatformDoc"), "additionalProperties must still refuse other keys"


def test_english_twins_mirror_german_and_are_hashed():
    sys.path.insert(0, str(REPO / "devserver/scripts"))
    import build_from_ssot as bfs

    de = {"heading": "Zweck", "sections": [{"heading": "A", "has_hr": True, "body_md": "Text"}]}
    good = {
        "purpose_and_concept": {"de": de, "en": {"heading": "Purpose", "sections": [{"heading": "A", "has_hr": True, "body_md": "Text"}]}},
        "help_paragraph_de": "Hilfe", "help_paragraph_en": "Help",
        "header_tools_de": ["a", "b"], "header_tools_en": ["A", "B"],
        "access_subsections": [{"level": 4, "heading": "Anmeldung", "heading_en": "Sign-in", "body_md": "x", "body_md_en": "y"}],
    }
    errors: list[str] = []
    bfs.check_en_twins("t.yaml", good, errors)
    assert errors == []
    hashes = bfs.collect_bilingual_hashes("t.yaml", good)
    assert {"t.yaml::$.purpose_and_concept", "t.yaml::$.help_paragraph_de|help_paragraph_en",
            "t.yaml::$.header_tools_de|header_tools_en",
            "t.yaml::$.access_subsections[0].heading|heading_en"} <= set(hashes)

    bad = {
        "purpose_and_concept": {"de": de, "en": {"heading": "Purpose", "sections": [{"heading": "A", "has_hr": False, "body_md": ""}]}},
        "header_tools_de": ["a", "b"], "header_tools_en": ["A"],
    }
    errors = []
    bfs.check_en_twins("t.yaml", bad, errors)
    assert any("has_hr" in e for e in errors)
    assert any("body_md" in e and "non-empty" in e for e in errors)
    assert any("header_tools" in e and "1 items" in e for e in errors)

    in_app = {"in_app_guide": {"entries": [{"comment_de": ["x"], "comment_en": ["y"]}]}}
    assert not [k for k in bfs.collect_bilingual_hashes("t.yaml", in_app) if "|" in k]


def test_ssot_terminology_and_anti_implicature_invariants():
    """SSoT terminology and anti-implicature invariants: Aktivzone (never Aktivkreis),
    Ladekreis (never Ladekranz), no lokal on image models, no positivist nachweisbar."""
    import re
    import yaml

    forbidden = [
        ("Aktivkreis (DE)", re.compile(r"aktivkreis", re.I)),
        ("active circle (EN)", re.compile(r"active[\s-]+circle", re.I)),
        ("Ladekranz (DE)", re.compile(r"ladekranz", re.I)),
        ("loading ring (EN)", re.compile(r"loading\s+(?:ring|wreath|crown)", re.I)),
        ("rundes Dreieck", re.compile(r"rund\w*\s+(?:start-)?dreieck", re.I)),
        ("lokal + Bildmodell (DE)", re.compile(r"lokal\w*\s+(?:betriebene\s+|hochauflösende\w*\s+)?(?:bildmodel|bildgenerator|bildläuf)", re.I)),
        ("local + image model (EN)", re.compile(r"\blocal\s+(?:high-resolution\s+)?image\s+(?:model|generator|run)", re.I)),
        ("nachweisbar (DE)", re.compile(r"nachweisbar", re.I)),
        ("personenfrei (DE)", re.compile(r"personenfrei", re.I)),
        ("person-free (EN)", re.compile(r"person-free", re.I)),
        ("ästhetische Bildsprachen (DE)", re.compile(r"ästhetisch\w*\s+bildsprach", re.I)),
        ("legacy BMBF parenthetical", re.compile(r"Bewilligung ursprünglich durch das Bundesministerium|originally granted by the Federal Ministry|originally BMBF", re.I)),
        ("legacy Re-enactment copyright/personality claim", re.compile(r"Persönlichkeits- und Urheberrecht|Stimmschutz- und Urheberrecht|personality rights and copyright|voice-protection and copyright", re.I)),
    ]
    hits = []
    for fp in sorted(SSOT_DIR.rglob("*.yaml")):
        data = yaml.safe_load(fp.read_text(encoding="utf-8"))
        def walk(o, kp=""):
            if isinstance(o, dict):
                for k, v in o.items():
                    if k in ("id", "file"):
                        continue
                    walk(v, f"{kp}.{k}")
            elif isinstance(o, list):
                for i, x in enumerate(o):
                    walk(x, f"{kp}[{i}]")
            elif isinstance(o, str):
                for lbl, rx in forbidden:
                    if rx.search(o):
                        hits.append(f"{fp.relative_to(REPO)}{kp}: {lbl}")
        walk(data)
    assert not hits, "Forbidden SSoT terminology/implicature found: " + "; ".join(hits)


def test_kurzanleitung_matches_ssot():
    """ATELIER Kurzanleitung (KURZANLEITUNG.md and 13-page A4 landscape PDF) is generated
    directly from docs/ssot/ with matching ssot_sha256 provenance and zero forbidden terms."""
    ka_md = REPO / "docs/handbuch_lehrkraefte/KURZANLEITUNG.md"
    ka_pdf = REPO / "docs/handbuch_lehrkraefte/ATELIER_Kurzanleitung.pdf"
    ka_py = REPO / "docs/handbuch_lehrkraefte/build_kurzanleitung_pdf.py"
    assert ka_md.is_file() and ka_md.stat().st_size > 0
    assert ka_pdf.is_file() and ka_pdf.stat().st_size > 0
    assert ka_py.is_file() and ka_py.stat().st_size > 0

    result = subprocess.run(
        [sys.executable, str(ka_py), "--check"],
        cwd=REPO, capture_output=True, text=True,
    )
    assert result.returncode == 0, result.stdout + result.stderr

    expected_sha = hashlib.sha256(ka_md.read_bytes()).hexdigest()
    reader = pypdf.PdfReader(str(ka_pdf))
    assert len(reader.pages) == 13, f"Expected 13 Kurzanleitung pages, got {len(reader.pages)}"
    kw = str((reader.metadata or {}).get("/Keywords") or "")
    assert f"ssot_sha256:{expected_sha}" in kw, f"Kurzanleitung PDF sha mismatch: {kw} != {expected_sha}"
    mb = reader.pages[0].mediabox
    assert abs(float(mb.width) - 841.89) < 2.0 and abs(float(mb.height) - 595.28) < 2.0

    full_txt = "\n".join((p.extract_text() or "") for p in reader.pages)
    for bad in (
        "Kurz-Überblick", "neben dem Laptop", "Was dieser Bereich soll",
        "Grundlegende Bedienweise", "Aktivkreis", "Ladekranz",
        "personenfrei", "Seed", "Cosine-Similarity", "Baukasten", "Lernende",
    ):
        assert bad not in full_txt, f"Forbidden string {bad!r} found in ATELIER_Kurzanleitung.pdf"
    assert "Kurzanleitung" in (reader.pages[0].extract_text() or "")
    assert "Latent Lab: Überblick" in (reader.pages[5].extract_text() or "")
    assert "fair-culture-bezogenen" in (reader.pages[9].extract_text() or "")
