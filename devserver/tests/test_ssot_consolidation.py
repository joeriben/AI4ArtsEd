"""Machine-readable Single Source of Truth (docs/ssot/) and generated targets.

docs/ssot/ holds the schema-validated YAML source across four layers (platform,
groups/places, scenarios, bibliography). devserver/scripts/build_from_ssot.py
deterministically generates the teachers' handbook (Markdown and PDF), runtime
agent knowledge (agent_reference.md, place_descriptions.json,
platform_modules.json), V 1.3 use reports and matrices, active in-app
documentation tabs in en.ts and de.ts, README overview and website_export.json.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from pathlib import Path

import pypdf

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


def _use_reports():
    return json.loads(USE_REPORTS.read_text(encoding="utf-8"))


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
    assert len(web["bibliography"]) == 50
    assert web["ailit_summary"]["totals"]["direct_a"] == 166
    assert web["ailit_summary"]["totals"]["adapted_b"] == 22

    expected_sha = hashlib.sha256(HANDBUCH_MD.read_bytes()).hexdigest()
    reader = pypdf.PdfReader(str(HANDBUCH_PDF))
    kw = str((reader.metadata or {}).get("/Keywords") or "")
    assert f"ssot_sha256:{expected_sha}" in kw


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
