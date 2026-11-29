#!/usr/bin/env python3
"""Generate and verify all ATELIER documentation, runtime knowledge, i18n guides,
use reports, matrices, README overview and website export from docs/ssot/.

Usage:
  python3 devserver/scripts/build_from_ssot.py                 # build all 7 target forms (incl. PDF)
  python3 devserver/scripts/build_from_ssot.py --sync-hashes   # update sync_hashes.json and build all
  python3 devserver/scripts/build_from_ssot.py --skip-pdf      # build all text/JSON/HTML/TS targets without PDF
  python3 devserver/scripts/build_from_ssot.py --check         # side-effect-free validation & byte-equality check
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

import jsonschema
import yaml

REPO_ROOT = Path(__file__).resolve().parents[2]
SSOT_DIR = REPO_ROOT / "docs/ssot"
HANDBUCH_DIR = REPO_ROOT / "docs/handbuch_lehrkraefte"
QUELLEN_DIR = HANDBUCH_DIR / "quellen"
V13_DIR = REPO_ROOT / "docs/use_reports/v1.3"
AILIT_TSV = REPO_ROOT / "docs/ailit/learner_expectations.tsv"
KNOWLEDGE_DIR = REPO_ROOT / "devserver/my_app/knowledge"
I18N_DIR = REPO_ROOT / "public/ai4artsed-frontend/src/i18n"
ROUTER_TS = REPO_ROOT / "public/ai4artsed-frontend/src/router/index.ts"
README_MD = REPO_ROOT / "README.md"

UI_TOKEN_RE = re.compile(r"\{\{i18n:([A-Za-z0-9_.-]+)\}\}")
COUNT_TOKEN_RE = re.compile(r"\{\{count:([a-z_]+)\}\}")

AGE_DE_RE = re.compile(
    r"\b(?:Jahrgangsstufe\w*|Klassenstufe\w*|Altersstufe\w*|Altersgruppe\w*|"
    r"ab\s+Klasse\s*\d+|Klasse\s*\d+|ab\s+(?:etwa\s+)?\d+\s*Jahren|"
    r"\d+\s*(?:bis|[-–])\s*\d+\s*Jahre\w*|Sekundarstufe\s*[I12V]+|Primarstufe)\b",
    re.I,
)
AGE_EN_RE = re.compile(
    r"\b(?:ages?\s+\d+\s*[–-]\s*\d+|ages?\s+\d+\+|from\s+age\s+\d+|"
    r"grades?\s+\d+|year\s+\d+\s+pupils|key\s+stage\s+\d+|"
    r"primary\s+school\s+children|under\s+\d+\s+years)\b",
    re.I,
)

SOURCE_ORDER = [
    "00_vorspann.md",
    "01_kapitel_1_together.md",
    "02_kapitel_2_ideen_testen.md",
    "03_kapitel_3_flow.md",
    "04_latent_lab_ueberblick.md",
    "05_latent_lab_gruppe_1_stereotypes.md",
    "06_latent_lab_gruppe_2_diffusion.md",
    "07_latent_lab_gruppe_3_transformers.md",
    "08_latent_lab_gruppe_4_crossmodal.md",
    "09_latent_lab_gruppe_5_interception.md",
    "10_latent_lab_gruppe_6_lora_und_literatur.md",
    "11_kapitel_5_canvas_workflow.md",
    "12_anhang_matrizen.md",
]


def _sha16(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]


def load_ts_catalogue(path: Path, export_name: str) -> dict:
    src = path.read_text("utf-8").replace(f"export const {export_name} =", "module.exports =", 1)
    with tempfile.NamedTemporaryFile("w", suffix=".cjs", delete=False, encoding="utf-8") as f:
        f.write(src)
        tmp = f.name
    try:
        out = subprocess.run(
            ["node", "-e", f"process.stdout.write(JSON.stringify(require({json.dumps(tmp)})))"],
            capture_output=True, text=True, check=True,
        )
        return json.loads(out.stdout)
    finally:
        Path(tmp).unlink(missing_ok=True)


def lookup_dotted(obj: dict, dotted: str) -> Any:
    cur: Any = obj
    for part in dotted.split("."):
        if not isinstance(cur, dict) or part not in cur:
            raise KeyError(dotted)
        cur = cur[part]
    return cur


def load_expectations() -> dict[tuple[str, str], str]:
    table: dict[tuple[str, str], str] = {}
    with AILIT_TSV.open(encoding="utf-8") as fh:
        for row in csv.DictReader(fh, delimiter="\t"):
            comp = row["kompetenz"].strip()
            table[(comp, "Basic")] = row["basic_en"].strip()
            table[(comp, "Intermediate")] = row["intermediate_en"].strip()
            table[(comp, "Advanced")] = row["advanced_en"].strip()
    return table


def collect_bilingual_hashes(rel_name: str, node: Any, path: str = "$") -> dict[str, dict[str, str]]:
    out: dict[str, dict[str, str]] = {}
    if isinstance(node, dict):
        if set(node.keys()) == {"de", "en"} and isinstance(node["de"], str) and isinstance(node["en"], str):
            out[f"{rel_name}::{path}"] = {"de": _sha16(node["de"]), "en": _sha16(node["en"])}
            return out
        if "entry_id" in node and "de" in node and "en" in node and isinstance(node["de"], str) and isinstance(node["en"], str):
            out[f"{rel_name}::{path}[entry_id={node['entry_id']}]"] = {"de": _sha16(node["de"]), "en": _sha16(node["en"])}
            return out
        for k, v in node.items():
            out.update(collect_bilingual_hashes(rel_name, v, f"{path}.{k}"))
    elif isinstance(node, list):
        for idx, item in enumerate(node):
            out.update(collect_bilingual_hashes(rel_name, item, f"{path}[{idx}]"))
    return out


def validate_age_free(label: str, text: str, lang: str, errors: list[str]) -> None:
    if not text:
        return
    rx = AGE_DE_RE if lang == "de" else AGE_EN_RE
    m = rx.search(text)
    if m:
        errors.append(f"Unauthorized age/grade prescription in {label}: {m.group(0)!r}")


def load_and_validate_ssot(sync_hashes_write: bool = False) -> tuple[dict, list[str]]:
    errors: list[str] = []
    schema = json.loads((SSOT_DIR / "schema.json").read_text("utf-8"))
    def_map = {
        "platform": "PlatformDoc",
        "group": "GroupDoc",
        "place": "PlaceDoc",
        "scenarios": "ScenariosDoc",
        "bibliography": "BibliographyDoc",
    }

    yaml_files = sorted(SSOT_DIR.rglob("*.yaml"))
    if not yaml_files:
        return {}, [f"No YAML files found in {SSOT_DIR}"]

    computed_hashes: dict[str, dict[str, str]] = {}
    platform_doc = None
    groups: dict[int, dict] = {}
    places: dict[str, dict] = {}
    scenarios: dict[str, dict] = {}
    bib_doc = None

    for yf in yaml_files:
        rel = yf.relative_to(SSOT_DIR).as_posix()
        data = yaml.safe_load(yf.read_text("utf-8"))
        kind = data.get("schema_kind")
        if kind not in def_map:
            errors.append(f"{rel}: invalid or missing schema_kind {kind!r}")
            continue
        sub_schema = {"$schema": schema["$schema"], "$defs": schema["$defs"], "$ref": f"#/$defs/{def_map[kind]}"}
        v = jsonschema.Draft202012Validator(sub_schema)
        for err in v.iter_errors(data):
            errors.append(f"{rel} ({err.json_path}): {err.message[:220]}")
        computed_hashes.update(collect_bilingual_hashes(rel, data))

        if kind == "platform":
            platform_doc = data
        elif kind == "group":
            groups[int(data["group_index"])] = data
        elif kind == "place":
            places[data["number"]] = data
        elif kind == "scenarios":
            scenarios[data["place_number"]] = data
        elif kind == "bibliography":
            bib_doc = data

    if errors:
        return {}, errors

    assert platform_doc is not None and bib_doc is not None
    if sorted(places.keys()) != [f"{n:02d}" for n in range(1, 34)]:
        errors.append(f"Expected places 01..33, got {sorted(places.keys())}")
    if sorted(scenarios.keys()) != [f"{n:02d}" for n in range(1, 34)]:
        errors.append(f"Expected scenarios 01..33, got {sorted(scenarios.keys())}")

    # Verify or write sync_hashes.json
    sync_path = SSOT_DIR / "sync_hashes.json"
    ordered_hashes = dict(sorted(computed_hashes.items()))
    if sync_hashes_write:
        sync_path.write_text(json.dumps(ordered_hashes, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    else:
        if not sync_path.exists():
            errors.append(f"Missing {sync_path}; run build_from_ssot.py --sync-hashes")
        else:
            recorded = json.loads(sync_path.read_text("utf-8"))
            all_keys = sorted(set(recorded.keys()) | set(ordered_hashes.keys()))
            for hk in all_keys:
                if hk not in recorded:
                    errors.append(f"New bilingual field {hk} missing from sync_hashes.json (run --sync-hashes)")
                elif hk not in ordered_hashes:
                    errors.append(f"Removed bilingual field {hk} still listed in sync_hashes.json (run --sync-hashes)")
                elif recorded[hk] != ordered_hashes[hk]:
                    de_changed = recorded[hk]["de"] != ordered_hashes[hk]["de"]
                    en_changed = recorded[hk]["en"] != ordered_hashes[hk]["en"]
                    if de_changed and not en_changed:
                        errors.append(f"Bilingual sync drift at {hk}: 'de' changed while 'en' stayed unchanged (update 'en' and run --sync-hashes)")
                    elif en_changed and not de_changed:
                        errors.append(f"Bilingual sync drift at {hk}: 'en' changed while 'de' stayed unchanged (update 'de' and run --sync-hashes)")
                    else:
                        errors.append(f"Bilingual hashes updated at {hk} without running --sync-hashes")

    # Load i18n catalogues & validate UI tokens + code anchors
    en_cat = load_ts_catalogue(I18N_DIR / "en.ts", "en")
    de_cat = load_ts_catalogue(I18N_DIR / "de.ts", "de")

    router_src = ROUTER_TS.read_text("utf-8")
    literal_routes = set(re.findall(r"path:\s*'(/[^']*)'", router_src))
    has_latent_param = "path: '/latent-lab/:instrument?'" in router_src

    sys.path.insert(0, str(REPO_ROOT / "devserver/scripts"))
    import build_platform_items as bpi
    known_cat_ids = {row[0] for row in bpi.ITEMS}

    for num, pdoc in sorted(places.items()):
        anc = pdoc["code_anchors"]
        rroute = anc["router_route"]
        ok_route = rroute in literal_routes or (has_latent_param and rroute.startswith("/latent-lab/"))
        if not ok_route:
            errors.append(f"Place {num} route {rroute!r} not found in router/index.ts")
        vue_rel = REPO_ROOT / anc["vue_component"]
        if (REPO_ROOT / "public/ai4artsed-frontend/src/views").exists() and not vue_rel.exists():
            errors.append(f"Place {num} vue_component missing on disk: {anc['vue_component']}")
        if anc["catalogue_id"] and anc["catalogue_id"] not in known_cat_ids:
            errors.append(f"Place {num} catalogue_id {anc['catalogue_id']!r} not in build_platform_items.py")
        if anc["i18n_name_key"]:
            for cname, cat in (("en.ts", en_cat), ("de.ts", de_cat)):
                try:
                    val = lookup_dotted(cat, anc["i18n_name_key"])
                    if not isinstance(val, str):
                        errors.append(f"Place {num} i18n_name_key {anc['i18n_name_key']} is not a string in {cname}")
                except KeyError:
                    errors.append(f"Place {num} i18n_name_key {anc['i18n_name_key']} missing in {cname}")

    # Validate expectations & age-free across scenarios and places
    exp_table = load_expectations()
    for num, sdoc in sorted(scenarios.items()):
        for kind_k in ("direct_a", "adapted_b"):
            for m in sdoc["ailit_mapping"][kind_k]:
                key = (m["competence"], m["level"])
                if key not in exp_table:
                    errors.append(f"Scenarios {num} ({kind_k}): unknown competence/level {key}")
                validate_age_free(f"scenarios/{num} {kind_k}", m["justification_en"], "en", errors)
        for sc in sdoc["scenarios"]:
            validate_age_free(f"scenarios/{num} {sc['id']} setting_en", sc["setting_en"], "en", errors)
            validate_age_free(f"scenarios/{num} {sc['id']} raw_en", sc["raw_en"], "en", errors)
            if sc["in_handbook"] and sc["body"]:
                validate_age_free(f"scenarios/{num} {sc['id']} body.de", sc["body"]["de"], "de", errors)
                if sc.get("setting"):
                    validate_age_free(f"scenarios/{num} {sc['id']} setting.de", sc["setting"]["de"], "de", errors)

    bundle = {
        "platform": platform_doc,
        "groups": groups,
        "places": places,
        "scenarios": scenarios,
        "bibliography": bib_doc,
        "en_cat": en_cat,
        "de_cat": de_cat,
        "expectations": exp_table,
    }
    return bundle, errors


def resolve_tokens(text: str, lang: str, bundle: dict, counts: dict[str, str], errors: list[str], ctx: str) -> str:
    if not text:
        return text
    cat = bundle["de_cat"] if lang == "de" else bundle["en_cat"]

    def _ui_sub(m: re.Match) -> str:
        key = m.group(1)
        try:
            val = lookup_dotted(cat, key)
            if not isinstance(val, str):
                errors.append(f"{ctx}: i18n token {key} is not a string in {lang}.ts")
                return m.group(0)
            return val
        except KeyError:
            errors.append(f"{ctx}: missing i18n key {key} in {lang}.ts")
            return m.group(0)

    def _cnt_sub(m: re.Match) -> str:
        ck = m.group(1)
        if ck not in counts:
            errors.append(f"{ctx}: unknown count token {ck}")
            return m.group(0)
        return counts[ck]

    out = UI_TOKEN_RE.sub(_ui_sub, text)
    out = COUNT_TOKEN_RE.sub(_cnt_sub, out)
    return out


def compute_counts(bundle: dict) -> dict[str, str]:
    places = bundle["places"]
    scenarios = bundle["scenarios"]
    n_places = len(places)
    n_inst = sum(1 for p in places.values() if p["kind"] == "instrument")
    n_scen = sum(len(s["scenarios"]) for s in scenarios.values())
    n_hb_ex = sum(
        1 for s in scenarios.values() for sc in s["scenarios"]
        if sc["in_handbook"] and sc["handbook_kind"] != "paired_reference"
    )
    n_a = sum(len(s["ailit_mapping"]["direct_a"]) for s in scenarios.values())
    n_b = sum(len(s["ailit_mapping"]["adapted_b"]) for s in scenarios.values())
    n_beyond = sum(1 for s in scenarios.values() if s["ailit_mapping"].get("beyond_framework_en"))
    return {
        "places": str(n_places),
        "instruments": str(n_inst),
        "scenarios": str(n_scen),
        "handbook_examples": str(n_hb_ex),
        "direct_a": str(n_a),
        "adapted_b": str(n_b),
        "beyond_reports": str(n_beyond),
        "languages": "11",
    }


def render_bib_section(cite_keys: list[str], section_id: str, bib_by_key: dict[str, dict], bundle: dict, counts: dict, errors: list[str]) -> str:
    items = []
    for ck in cite_keys:
        entry = bib_by_key[ck]
        ann = next(u["annotation_de"] for u in entry["usages"] if u["section_id"] == section_id)
        ann_res = resolve_tokens(ann, "de", bundle, counts, errors, f"bib:{ck}:{section_id}")
        items.append(f"- **{entry['authors_year_md']}** {entry['citation_rest_md']}  \n  {ann_res}")
    return "\n".join(items)


def render_quellen_and_manifest(bundle: dict, counts: dict[str, str], errors: list[str]) -> tuple[dict[str, str], str, str]:
    platform = bundle["platform"]
    groups = bundle["groups"]
    places = bundle["places"]
    scenarios = bundle["scenarios"]
    bib_by_key = {e["cite_key"]: e for e in bundle["bibliography"]["entries"]}

    qfiles: dict[str, str] = {}

    # 00_vorspann.md
    hdr = platform["handbook_header"]
    pf = platform["pedagogical_foundation"]
    vs = platform["vorspann_sections_de"]
    wa_list = platform["work_areas"]

    p0_lines = [
        f"# {hdr['title_de']}",
        "",
        f'<p class="subtitle">{hdr["subtitle_de"]}</p>',
        f'<p class="meta">{hdr["meta_html_de"]}</p>',
        "",
        "## Teil I · Vorspann",
        "",
        "### 1. Gegenstand und Grundsätze",
        "",
        f"{resolve_tokens(pf['intro']['de'], 'de', bundle, counts, errors, 'vorspann.intro')} {resolve_tokens(vs['handbook_audience_de'], 'de', bundle, counts, errors, 'vorspann.audience')}",
        "",
        f"{resolve_tokens(pf['position']['de'], 'de', bundle, counts, errors, 'vorspann.position')} {vs['principles_lead_de']}",
        "",
    ]
    for pr in pf["principles"]:
        t_de = resolve_tokens(pr["title"]["de"], "de", bundle, counts, errors, f"vorspann.{pr['id']}.title")
        b_de = resolve_tokens(pr["body"]["de"], "de", bundle, counts, errors, f"vorspann.{pr['id']}.body")
        p0_lines.append(f"- **{t_de}:** {b_de}")
    p0_lines += ["", vs["work_areas_lead_de"], ""]
    for wa in wa_list:
        p0_lines.append(f"- **{wa['vorspann_label_de']}:** {resolve_tokens(wa['vorspann_body_de'], 'de', bundle, counts, errors, wa['id'])}")
    p0_lines += [
        "",
        resolve_tokens(pf["transitions_de"], "de", bundle, counts, errors, "vorspann.transitions"),
        "",
        pf["terminology_intro_de"],
        "",
    ]
    for ct in pf["core_terms_de"]:
        p0_lines.append(f"- **{ct['term']}** {ct['definition_de']}")
    p0_lines += [
        "",
        f"{resolve_tokens(pf['ailit_note']['de'], 'de', bundle, counts, errors, 'vorspann.ailit_note')} {vs['ailit_handbook_pointer_de']}",
        "",
        "### 2. Aufbau der Plattform",
        "",
        vs["layout_lead_de"],
        "",
    ]
    for idx_w, wa in enumerate(wa_list, 1):
        p0_lines.append(f"{idx_w}. {resolve_tokens(wa['layout_item_de'], 'de', bundle, counts, errors, wa['id'])}")
    p0_lines += ["", "### 3. Zugang, Kurse und Rahmenbedingungen", ""]
    for sub in vs["access_subsections"]:
        p0_lines += [
            f"#### {sub['heading']}",
            "",
            resolve_tokens(sub["body_md"], "de", bundle, counts, errors, f"vorspann.{sub['heading']}"),
            "",
        ]
    p0_lines += [
        "### 4. Übergreifende Funktionen",
        "",
        vs["cross_cutting_lead_de"],
        "",
    ]
    for hb in vs["header_tools_de"]:
        p0_lines.append(f"- {resolve_tokens(hb, 'de', bundle, counts, errors, 'vorspann.header_tools')}")
    p0_lines += [
        "",
        resolve_tokens(vs["help_paragraph_de"], "de", bundle, counts, errors, "vorspann.help"),
        "",
        resolve_tokens(vs["favorites_paragraph_de"], "de", bundle, counts, errors, "vorspann.favs"),
        "",
        "---",
        "",
    ]
    qfiles["00_vorspann.md"] = "\n".join(p0_lines)

    # Full-chapter places: 02 (Ch 1), 03 (Ch 2), 01 (Ch 3), 04 (Ch 5)
    chap_map = [
        ("02", "01_kapitel_1_together.md", "ch1"),
        ("03", "02_kapitel_2_ideen_testen.md", "ch2"),
        ("01", "03_kapitel_3_flow.md", "ch3"),
        ("04", "11_kapitel_5_canvas_workflow.md", "ch5"),
    ]
    for num, qfname, sec_id in chap_map:
        pdoc = places[num]
        sdoc = scenarios[num]
        blocks = [f"<!-- place:{num} route:{pdoc['route']} -->", f"## {pdoc['manifest_heading_de']}", ""]

        def _append_sec(heading: str, body: str, has_hr: bool):
            blocks.append(f"### {heading}")
            blocks.append("")
            blocks.append(resolve_tokens(body, "de", bundle, counts, errors, f"place:{num}:{heading}"))
            blocks.append("")
            if has_hr:
                blocks.extend(["---", ""])

        pc_de = pdoc["purpose_and_concept"]["de"]
        _append_sec(pc_de["heading"], pc_de["body_md"], bool(pc_de.get("has_hr", True)))

        for s in pdoc["surface_and_elements"]["de"]["sections"]:
            _append_sec(s["heading"], s["body_md"], bool(s.get("has_hr", True)))
        for s in pdoc["operation"]["de"]["sections"]:
            _append_sec(s["heading"], s["body_md"], bool(s.get("has_hr", True)))

        pit_de = pdoc["pitfalls"]["de"]
        if pit_de.get("heading"):
            pit_lines = [f"- **{it['label']}:** {it['body']}" for it in pit_de["items"]]
            _append_sec(pit_de["heading"], "\n".join(pit_lines), bool(pit_de.get("has_hr", True)))

        # Examples section
        ex_parts = []
        if sdoc.get("handbook_examples_intro_de"):
            ex_parts.append(sdoc["handbook_examples_intro_de"])
        for sc in sdoc["scenarios"]:
            if not sc["in_handbook"]:
                continue
            ex_chunk = [
                f"#### {sc['handbook_label_de']} · {sc['title']['de']}",
                "",
                f"*Rahmen: {sc['setting']['de']}*",
                "",
                sc["body"]["de"],
            ]
            if sc.get("sequence_de"):
                ex_chunk += ["", f"*Ablauf:* {sc['sequence_de']}"]
            if sc.get("subject_link_de"):
                ex_chunk += ["", f"*Fachbezug:* {sc['subject_link_de']}"]
            ex_parts.append("\n".join(ex_chunk))
        _append_sec(sdoc["handbook_examples_heading_de"], "\n\n".join(ex_parts), True)

        aes = pdoc["aesthetic_framing"]
        aes_full = f"{aes['body_md_de']}\n\n*[AI-Literacy](https://doi.org/10.1787/65cd27d4-en):* {aes['ailit_codes_de']}"
        _append_sec(aes["section_heading_de"], aes_full, bool(aes.get("has_hr_after_aes", False)))

        bib_md = render_bib_section(aes["cite_keys"], sec_id, bib_by_key, bundle, counts, errors)
        _append_sec(aes["literature_heading_de"], bib_md, bool(aes.get("has_hr_after_lit", True)))

        # Trim trailing blank line before closing comment
        while blocks and blocks[-1] == "":
            blocks.pop()
        blocks.append(f"<!-- /place:{num} -->")
        blocks.append("")
        qfiles[qfname] = "\n".join(blocks)

    # 04_latent_lab_ueberblick.md
    p05 = places["05"]
    s05 = scenarios["05"]
    sc05 = next(sc for sc in s05["scenarios"] if sc["in_handbook"])
    g00 = groups[0]
    ov_lines = [
        f"## {g00['title']['de']}",
        "",
        f"<!-- place:05 route:{p05['route']} -->",
        f"### {p05['purpose_and_concept']['de']['heading']}",
        "",
        resolve_tokens(p05["purpose_and_concept"]["de"]["body_md"], "de", bundle, counts, errors, "place:05:pc"),
        "",
        f"#### {p05['operation']['de']['sections'][0]['heading']}",
        "",
        resolve_tokens(p05["operation"]["de"]["sections"][0]["body_md"], "de", bundle, counts, errors, "place:05:op"),
        "",
        f"#### {p05['surface_and_elements']['de']['sections'][0]['heading']}",
        "",
        resolve_tokens(p05["surface_and_elements"]["de"]["sections"][0]["body_md"], "de", bundle, counts, errors, "place:05:surf"),
        "",
        f"#### {s05['handbook_examples_heading_de']}",
        "",
        f"*Rahmen: {sc05['setting']['de']}*",
        "",
        resolve_tokens(sc05["body"]["de"], "de", bundle, counts, errors, "place:05:ex"),
        "",
        "---",
        f"<!-- /place:05 -->",
        "",
    ]
    qfiles["04_latent_lab_ueberblick.md"] = "\n".join(ov_lines)

    # 05..10 Latent Lab Groups 1..6
    for g_idx in range(1, 7):
        gdoc = groups[g_idx]
        glines = [
            f"### {gdoc['section_number']} Gruppe {g_idx} · {gdoc['title']['de']}",
            "",
            resolve_tokens(gdoc["intro_de"], "de", bundle, counts, errors, f"group:{g_idx}:intro"),
            "",
        ]
        if gdoc.get("foundational_terms_de"):
            for ft in gdoc["foundational_terms_de"]:
                glines.append(f"- **{ft['term']}:** {resolve_tokens(ft['explanation_de'], 'de', bundle, counts, errors, f'group:{g_idx}:term')}")
            glines.append("")

        for pnum in gdoc["place_numbers"]:
            pdoc = places[pnum]
            sdoc = scenarios[pnum]
            glines.append(f"<!-- place:{pnum} route:{pdoc['route']} -->")
            glines.append(f"#### {pdoc['instrument_heading_de']}")
            glines.append("")
            pc_b = pdoc["purpose_and_concept"]["de"]
            op_b = pdoc["operation"]["de"]
            pit_b = pdoc["pitfalls"]["de"]
            glines.append(f"- **{pc_b['label']}:** {resolve_tokens(pc_b['text'], 'de', bundle, counts, errors, f'place:{pnum}:pc')}")
            glines.append(f"- **{op_b['label']}:** {resolve_tokens(op_b['text'], 'de', bundle, counts, errors, f'place:{pnum}:op')}")
            glines.append(f"- **{pit_b['label']}:** {resolve_tokens(pit_b['text'], 'de', bundle, counts, errors, f'place:{pnum}:pit')}")
            hb_sc = next(sc for sc in sdoc["scenarios"] if sc["in_handbook"])
            if hb_sc["handbook_kind"] != "paired_reference":
                lbl = resolve_tokens(hb_sc["handbook_label_de"], "de", bundle, counts, errors, f"place:{pnum}:exlbl")
                bdy = resolve_tokens(hb_sc["body"]["de"], "de", bundle, counts, errors, f"place:{pnum}:exbdy")
                glines.append(f"- **{lbl}:** {bdy}")
            glines.append(f"<!-- /place:{pnum} -->")
            glines.append("")

        gaes = gdoc["aesthetic_framing"]
        glines += [
            f"#### {gaes['heading_de']}",
            "",
            resolve_tokens(gaes["body_de"], "de", bundle, counts, errors, f"group:{g_idx}:aes"),
            "",
            f"*[AI-Literacy](https://doi.org/10.1787/65cd27d4-en):* {gaes['ailit_codes_de']}",
            "",
            "---",
            "",
        ]
        if gdoc.get("chapter_literature_section"):
            clit = gdoc["chapter_literature_section"]
            glines += [f"### {clit['heading_de']}", ""]
            if clit.get("intro_de"):
                glines += [resolve_tokens(clit["intro_de"], "de", bundle, counts, errors, "ch4:lit_intro"), ""]
            glines += [
                render_bib_section(clit["cite_keys"], "ch4", bib_by_key, bundle, counts, errors),
                "",
                "---",
                "",
            ]
        qfiles[gdoc["source_filename"]] = "\n".join(glines)

    # 12_anhang_matrizen.md computed directly from scenarios/*.yaml!
    apx = platform["appendix_texts_de"]
    levels = ["Basic", "Intermediate", "Advanced"]
    lvl_short = {"Basic": "B", "Intermediate": "I", "Advanced": "A"}
    comp_codes = [c["code"] for dom in platform["competence_domains_de"] for c in dom["competences"]]

    m1 = {c: {lv: [0, 0] for lv in levels} for c in comp_codes}
    for sdoc in scenarios.values():
        for e in sdoc["ailit_mapping"]["direct_a"]:
            m1[e["competence"]][e["level"]][0] += 1
        for e in sdoc["ailit_mapping"]["adapted_b"]:
            m1[e["competence"]][e["level"]][1] += 1
    beyond_cnt = sum(1 for sdoc in scenarios.values() if sdoc["ailit_mapping"].get("beyond_framework_en"))
    n_rep = len(scenarios)

    def _fmt_m1_cell(a: int, b: int) -> str:
        if a == 0 and b == 0:
            return "·"
        if a > 0 and b > 0:
            return f"**{a}** *+{b}*"
        if a > 0:
            return f"**{a}**"
        return f"*+{b}*"

    apx_lines = [
        f"## {apx['heading_de']}",
        "",
        resolve_tokens(apx["intro_md_de"], "de", bundle, counts, errors, "appendix.intro"),
        "",
        f"### {apx['matrix1_heading_de']}",
        "",
        "| Kürzel | Kompetenzbeschreibung (Arbeitsübersetzung) | Basic | Interm. | Adv. | Gesamt |",
        "|---|---|---:|---:|---:|---:|",
    ]
    for dom in platform["competence_domains_de"]:
        apx_lines.append(f"| **{dom['heading_md_de']}** | | | | | |")
        for comp in dom["competences"]:
            c = comp["code"]
            ta = sum(m1[c][lv][0] for lv in levels)
            tb = sum(m1[c][lv][1] for lv in levels)
            tot_s = f"**{ta}**" + (f" *+{tb}*" if tb else "")
            apx_lines.append(
                f"| {c} | {comp['description_de']} | {_fmt_m1_cell(*m1[c]['Basic'])} | "
                f"{_fmt_m1_cell(*m1[c]['Intermediate'])} | {_fmt_m1_cell(*m1[c]['Advanced'])} | {tot_s} |"
            )
    col_sums = []
    ga = gb = 0
    for lv in levels:
        ca = sum(m1[c][lv][0] for c in comp_codes)
        cb = sum(m1[c][lv][1] for c in comp_codes)
        ga += ca
        gb += cb
        col_sums.append(f"**{ca}** *+{cb}*")
    apx_lines += [
        f"| **Summe** | **Alle Zuordnungseinträge über {n_rep} Berichte** | {' | '.join(col_sums)} | **{ga}** *+{gb}* |",
        f"| **Darüber** | {apx['beyond_desc_de']} | | | | **{beyond_cnt}/{n_rep}** |",
        "",
        f"### {apx['matrix2_heading_de']}",
        "",
    ]
    short_heads = [c.replace("Engage ", "E").replace("Create ", "C").replace("Manage ", "M").replace("Shape ", "S") for c in comp_codes]
    apx_lines.append("| Arbeitsbereich / Instrument | " + " | ".join(short_heads) + " | Darüber |")
    apx_lines.append("|---|" + "|".join([":---:"] * (len(comp_codes) + 1)) + "|")
    order_lv = {"B": 0, "I": 1, "A": 2}
    for num in sorted(places.keys()):
        pdoc = places[num]
        sdoc = scenarios[num]
        by_c: dict[str, list[tuple[str, str]]] = {c: [] for c in comp_codes}
        for e in sdoc["ailit_mapping"]["direct_a"]:
            by_c[e["competence"]].append(("a", lvl_short[e["level"]]))
        for e in sdoc["ailit_mapping"]["adapted_b"]:
            by_c[e["competence"]].append(("b", lvl_short[e["level"]]))
        row_cells = []
        for c in comp_codes:
            items = sorted(by_c[c], key=lambda x: (order_lv[x[1]], 0 if x[0] == "a" else 1))
            if not items:
                row_cells.append("·")
            else:
                parts = []
                seen = set()
                for k, lv in items:
                    if (k, lv) in seen:
                        continue
                    seen.add((k, lv))
                    parts.append(f"**{lv}**" if k == "a" else f"*{lv}*")
                row_cells.append("".join(parts))
        row_cells.append("●" if sdoc["ailit_mapping"].get("beyond_framework_en") else "·")
        apx_lines.append(f"| {pdoc['matrix_label_de']} | " + " | ".join(row_cells) + " |")
    apx_lines += ["", apx["matrix2_legend_md_de"], ""]
    qfiles["12_anhang_matrizen.md"] = "\n".join(apx_lines)

    # Build HANDBUCH.md cleanly (stripping place comments)
    place_tag_re = re.compile(r"^<!--\s*/?place:[^>]+-->\n?", re.M)
    hb_chunks = [place_tag_re.sub("", qfiles[fn]).strip() for fn in SOURCE_ORDER]
    handbuch_md = "\n\n".join(hb_chunks) + "\n"

    # Build orte_manifest.json
    manifest_obj = {
        "version": platform["version"],
        "description": "Verbindliche Zuordnung der 33 Plattform-Orte aus docs/ssot/places/*.yaml zu den Handbuch-Quelldateien.",
        "places": [
            {
                "number": num,
                "id": places[num]["id"],
                "route": places[num]["route"],
                "source_file": places[num]["handbook_source_file"],
                "heading": places[num]["manifest_heading_de"],
            }
            for num in sorted(places.keys())
        ],
    }
    manifest_json = json.dumps(manifest_obj, ensure_ascii=False, indent=2) + "\n"
    return qfiles, handbuch_md, manifest_json


def render_use_reports_md(bundle: dict, counts: dict[str, str], errors: list[str]) -> dict[str, str]:
    places = bundle["places"]
    scenarios = bundle["scenarios"]
    exp_table = bundle["expectations"]
    out: dict[str, str] = {}

    for num in sorted(places.keys()):
        pdoc = places[num]
        sdoc = scenarios[num]
        urm = pdoc["use_report_meta"]
        fn = urm["filename"]

        lines = [
            f"# {num} {urm['h1_title_en']} — `{pdoc['route']}`",
            "",
            urm["used_line_en"],
        ]
        if urm.get("revision_note_en"):
            lines += ["", urm["revision_note_en"]]

        lines += [
            "",
            "## 1. What I did",
            "",
            resolve_tokens(pdoc["surface_and_elements"]["en_what_i_did_md"], "en", bundle, counts, errors, f"{fn}:s1"),
            "",
            "## 2. What the controls did",
            "",
            resolve_tokens(pdoc["purpose_and_concept"]["en_controls_md"], "en", bundle, counts, errors, f"{fn}:s2"),
            "",
            "## 3. What came out",
            "",
            resolve_tokens(pdoc["surface_and_elements"]["en_prompts_params_md"], "en", bundle, counts, errors, f"{fn}:s3"),
            "",
            "## 4. How long it took",
            "",
            resolve_tokens(pdoc["surface_and_elements"]["en_technical_notes_md"], "en", bundle, counts, errors, f"{fn}:s4"),
            "",
            "## 5. Where a newcomer stumbles",
            "",
        ]
        for st in pdoc["pitfalls"]["en_stumbles"]:
            lines.append(f"- {resolve_tokens(st, 'en', bundle, counts, errors, f'{fn}:s5')}")
        lines += [
            "",
            "## 6. What the help text should tell a user",
            "",
            resolve_tokens(pdoc["operation"]["en_help_guidance_md"], "en", bundle, counts, errors, f"{fn}:s6"),
            "",
            "## 7. Use possibilities, action-oriented",
            "",
        ]
        for up in pdoc["operation"]["en_use_possibilities"]:
            lines.append(f"- {resolve_tokens(up, 'en', bundle, counts, errors, f'{fn}:s7')}")
        if pdoc["operation"].get("en_use_possibilities_note"):
            lines += ["", resolve_tokens(pdoc["operation"]["en_use_possibilities_note"], "en", bundle, counts, errors, f"{fn}:s7note")]

        lines += ["", "## 8. Teaching scenarios", ""]
        if sdoc.get("section8_intro_en"):
            lines += [resolve_tokens(sdoc["section8_intro_en"], "en", bundle, counts, errors, f"{fn}:s8intro"), ""]
        for idx_s, sc in enumerate(sdoc["scenarios"]):
            if idx_s > 0:
                lines.append("")
            sep = sc.get("separator_en", "—")
            raw_b = resolve_tokens(sc["raw_en"], "en", bundle, counts, errors, f"{fn}:{sc['id']}")
            if sc.get("setting_en"):
                dot = "." if sc.get("title_trailing_dot_en") else ""
                lines.append(f"**{sc['id']} {sep} {sc['title_en']}** ({sc['setting_en']}){dot} {raw_b}")
            else:
                dot = "." if sc.get("title_trailing_dot_en") else ""
                lines.append(f"**{sc['id']} {sep} {sc['title_en']}**{dot} {raw_b}")

        am = sdoc["ailit_mapping"]
        lines += ["", f"## 9. {am['heading_en']}", "", "**(a) Direct correspondence**"]
        if am["direct_a"]:
            lines.append("")
            for m in am["direct_a"]:
                quote = exp_table[(m["competence"], m["level"])]
                just = resolve_tokens(m["justification_en"], "en", bundle, counts, errors, f"{fn}:a:{m['competence']}")
                tail = f" {just}" if just else ""
                lines.append(f'- {m["competence"]} {m["level"]} — "{quote}"{tail}')
        else:
            lines += ["", "None."]

        lines += ["", "**(b) Correspondence with documented modification**"]
        if am["adapted_b"]:
            lines.append("")
            for m in am["adapted_b"]:
                quote = exp_table[(m["competence"], m["level"])]
                just = resolve_tokens(m["justification_en"], "en", bundle, counts, errors, f"{fn}:b:{m['competence']}")
                tail = f" {just}" if just else ""
                lines.append(f'- {m["competence"]} {m["level"]} — "{quote}"{tail}')
        else:
            lines += ["", "None."]

        if am.get("has_beyond_heading"):
            lines += ["", f"**Beyond the framework**: {resolve_tokens(am['beyond_framework_en'] or '', 'en', bundle, counts, errors, f'{fn}:beyond')}"]
        if am.get("non_fits_en") is not None:
            lines += ["", f"**Non-fits**: {am['non_fits_en']}"]

        out[fn] = "\n".join(lines).rstrip() + "\n"
    return out


def render_platform_modules_json(bundle: dict, counts: dict[str, str], errors: list[str]) -> str:
    ms = bundle["platform"]["modules_shared"]
    by_id: dict[str, dict] = {}
    for um in ms["umbrella_modules"]:
        obj = dict(um)
        obj["what"] = resolve_tokens(obj.pop("what_en"), "en", bundle, counts, errors, f"module:{obj['id']}")
        by_id[obj["id"]] = obj
    for pdoc in bundle["places"].values():
        if pdoc.get("module_overview"):
            obj = dict(pdoc["module_overview"])
            obj["what"] = resolve_tokens(obj.pop("what_en"), "en", bundle, counts, errors, f"module:{obj['id']}")
            by_id[obj["id"]] = obj

    ordered_mods = []
    for mid in ms["module_order"]:
        raw = by_id[mid]
        # Preserve canonical key ordering in platform_modules.json
        clean_m: dict[str, Any] = {
            "id": raw["id"],
            "name": raw["name"],
            "route": raw["route"],
        }
        for opt_k in ("sub_places", "sub_places_from", "sub_place_notes"):
            if opt_k in raw:
                clean_m[opt_k] = raw[opt_k]
        clean_m["what"] = raw["what"]
        for opt_k in ("research_based", "research_note", "research"):
            if opt_k in raw:
                clean_m[opt_k] = raw[opt_k]
        ordered_mods.append(clean_m)

    payload = {
        "_source": ms["source_notes_en"],
        "modules": ordered_mods,
    }
    return json.dumps(payload, ensure_ascii=False, indent=2) + "\n"


def _format_ts_string(val: str) -> str:
    escaped = val.replace("\\", "\\\\").replace("'", "\\'").replace("\n", "\\n")
    return f"'{escaped}'"


def _format_ts_key(key: str) -> str:
    if re.match(r"^[A-Za-z_$][A-Za-z0-9_$]*$", key):
        return key
    return f"'{key}'"


def render_ts_with_docs(orig_ts: str, lang: str, bundle: dict, counts: dict[str, str], errors: list[str]) -> str:
    blocks_by_key: dict[str, list[dict]] = {}
    for blk in bundle["platform"]["in_app_docs_shared"]["blocks"]:
        blocks_by_key[blk["block_key"]] = blk["entries"]
    for pdoc in bundle["places"].values():
        if pdoc.get("in_app_guide"):
            ig = pdoc["in_app_guide"]
            blocks_by_key[ig["block_key"]] = ig["entries"]
    g00 = bundle["groups"][0]
    if g00.get("in_app_guide_entries"):
        blocks_by_key["guideLatentLab"] = g00["in_app_guide_entries"]

    lines = orig_ts.splitlines()
    # Locate top-level `  docs: {`
    docs_start = None
    for idx, ln in enumerate(lines):
        if re.match(r"^  docs:\s*\{", ln):
            docs_start = idx
            break
    assert docs_start is not None, f"Could not find `  docs: {{` in {lang}.ts"
    depth = 0
    docs_end = docs_start
    for j in range(docs_start, len(lines)):
        depth += lines[j].count("{") - lines[j].count("}")
        if depth == 0:
            docs_end = j
            break

    # Replace each managed subblock inside lines[docs_start:docs_end+1]
    out_docs_lines: list[str] = [lines[docs_start]]
    i = docs_start + 1
    while i < docs_end:
        ln = lines[i]
        m_sub = re.match(r"^    ([A-Za-z0-9_]+):\s*\{", ln)
        if m_sub and m_sub.group(1) in blocks_by_key:
            bkey = m_sub.group(1)
            sub_depth = 0
            sub_end = i
            for k in range(i, docs_end):
                sub_depth += lines[k].count("{") - lines[k].count("}")
                if sub_depth == 0:
                    sub_end = k
                    break
            out_docs_lines.append(f"    {bkey}: {{")
            comment_field = "comment_de" if lang == "de" else "comment_en"
            for ent in blocks_by_key[bkey]:
                for cmt in ent.get(comment_field, []):
                    out_docs_lines.append(f"      {cmt}")
                raw_val = ent[lang]
                if not ent.get("verbatim_protected"):
                    val = resolve_tokens(raw_val, lang, bundle, counts, errors, f"{lang}.ts:docs.{bkey}.{ent['entry_id']}")
                else:
                    val = raw_val
                out_docs_lines.append(f"      {_format_ts_key(ent['entry_id'])}: {_format_ts_string(val)},")
            out_docs_lines.append("    },")
            i = sub_end + 1
        else:
            out_docs_lines.append(ln)
            i += 1
    out_docs_lines.append(lines[docs_end])

    new_lines = lines[:docs_start] + out_docs_lines + lines[docs_end + 1:]
    return "\n".join(new_lines) + ("\n" if orig_ts.endswith("\n") else "")


def render_readme_md(orig_readme: str, bundle: dict, counts: dict[str, str], errors: list[str]) -> str:
    pf = bundle["platform"]["pedagogical_foundation"]
    ro = bundle["platform"]["readme_overview_en"]
    wa_list = bundle["platform"]["work_areas"]

    block_lines = [
        resolve_tokens(pf["intro"]["en"], "en", bundle, counts, errors, "readme.intro"),
        "",
        resolve_tokens(pf["position"]["en"], "en", bundle, counts, errors, "readme.position"),
        "",
        resolve_tokens(ro["funding_paragraph_md"], "en", bundle, counts, errors, "readme.funding"),
        "",
        "---",
        "",
        "## Pedagogical Architecture and Core Principles",
        "",
        "Two principles apply across every area of the platform:",
        "",
    ]
    for pr in pf["principles"]:
        t_en = resolve_tokens(pr["title"]["en"], "en", bundle, counts, errors, f"readme.{pr['id']}.title")
        b_en = resolve_tokens(pr["body"]["en"], "en", bundle, counts, errors, f"readme.{pr['id']}.body")
        block_lines.append(f"- **{t_en}:** {b_en}")
    block_lines += [
        "",
        "### Five Work Areas",
        "",
        resolve_tokens(ro["work_areas_intro_md"], "en", bundle, counts, errors, "readme.wa_intro"),
        "",
    ]
    for wa in wa_list:
        body_en = resolve_tokens(wa["readme_body_en"], "en", bundle, counts, errors, f"readme.wa.{wa['id']}")
        block_lines.append(f"- {wa['readme_label_en']}: {body_en}")
    block_lines += [
        "",
        "---",
        "",
        "## Classroom Operation, Safety Gates and Languages",
        "",
    ]
    for b_op in ro["operation_bullets_md"]:
        block_lines.append(f"- {resolve_tokens(b_op, 'en', bundle, counts, errors, 'readme.op')}")
    block_lines += [
        "",
        "---",
        "",
        "## Structured Use Reports and OECD / EU AI Literacy Mapping (Version 1.3)",
        "",
        resolve_tokens(ro["use_reports_section_template_md"], "en", bundle, counts, errors, "readme.ur"),
    ]
    generated_inner = "\n".join(block_lines)

    begin_tag = "<!-- ssot:begin:overview -->"
    end_tag = "<!-- ssot:end:overview -->"
    if begin_tag not in orig_readme or end_tag not in orig_readme:
        errors.append("README.md is missing <!-- ssot:begin:overview --> ... <!-- ssot:end:overview --> markers")
        return orig_readme
    pre, rest = orig_readme.split(begin_tag, 1)
    _, post = rest.split(end_tag, 1)
    return f"{pre}{begin_tag}\n{generated_inner}\n{end_tag}{post}"


def render_website_export_json(bundle: dict, counts: dict[str, str], ur_payload: dict, errors: list[str]) -> str:
    pf = bundle["platform"]["pedagogical_foundation"]
    inst = bundle["platform"]["institution"]

    def _res_bi(bi: dict, ctx: str) -> dict[str, str]:
        return {
            "de": resolve_tokens(bi["de"], "de", bundle, counts, errors, f"{ctx}.de"),
            "en": resolve_tokens(bi["en"], "en", bundle, counts, errors, f"{ctx}.en"),
        }

    places_out = []
    for num in sorted(bundle["places"].keys()):
        p = bundle["places"][num]
        s = bundle["scenarios"][num]
        places_out.append({
            "number": num,
            "id": p["id"],
            "kind": p["kind"],
            "area": p["area"],
            "group_id": p["group_id"],
            "route": p["route"],
            "title": _res_bi(p["title"], f"web:{num}:title"),
            "summary_short": _res_bi(p["summary_short"], f"web:{num}:sum"),
            "use_possibilities_en": [
                resolve_tokens(x, "en", bundle, counts, errors, f"web:{num}:up") for x in p["operation"]["en_use_possibilities"]
            ],
            "handbook_examples": [
                {
                    "id": sc["id"],
                    "kind": sc["handbook_kind"],
                    "title": _res_bi(sc["title"], f"web:{num}:{sc['id']}:title"),
                    "setting": _res_bi(sc["setting"], f"web:{num}:{sc['id']}:set"),
                }
                for sc in s["scenarios"] if sc["in_handbook"] and sc["handbook_kind"] != "paired_reference"
            ],
            "scenario_count": len(s["scenarios"]),
            "ailit_direct_a": [
                {
                    "competence": m["competence"],
                    "level": m["level"],
                    "justification_en": resolve_tokens(m["justification_en"], "en", bundle, counts, errors, f"web:{num}:a"),
                }
                for m in s["ailit_mapping"]["direct_a"]
            ],
            "ailit_adapted_b": [
                {
                    "competence": m["competence"],
                    "level": m["level"],
                    "justification_en": resolve_tokens(m["justification_en"], "en", bundle, counts, errors, f"web:{num}:b"),
                }
                for m in s["ailit_mapping"]["adapted_b"]
            ],
            "beyond_framework_en": resolve_tokens(s["ailit_mapping"]["beyond_framework_en"] or "", "en", bundle, counts, errors, f"web:{num}:beyond") if s["ailit_mapping"].get("beyond_framework_en") else None,
        })

    domain_totals: dict[str, dict[str, int]] = {}
    for dom in bundle["platform"]["competence_domains_de"]:
        dcode = dom["domain_code"]
        cset = {c["code"] for c in dom["competences"]}
        da = sum(
            1 for s in bundle["scenarios"].values()
            for m in s["ailit_mapping"]["direct_a"] if m["competence"] in cset
        )
        db = sum(
            1 for s in bundle["scenarios"].values()
            for m in s["ailit_mapping"]["adapted_b"] if m["competence"] in cset
        )
        domain_totals[dcode] = {"direct_a": da, "adapted_b": db}

    export_obj = {
        "schema": "atelier.website_export.v1",
        "version": bundle["platform"]["version"],
        "institution": inst,
        "counts": {k: int(v) for k, v in counts.items()},
        "pedagogical_foundation": {
            "intro": _res_bi(pf["intro"], "web:pf:intro"),
            "position": _res_bi(pf["position"], "web:pf:position"),
            "principles": [
                {
                    "id": pr["id"],
                    "title": _res_bi(pr["title"], f"web:pf:{pr['id']}:title"),
                    "body": _res_bi(pr["body"], f"web:pf:{pr['id']}:body"),
                }
                for pr in pf["principles"]
            ],
            "ailit_note": _res_bi(pf["ailit_note"], "web:pf:ailit"),
        },
        "work_areas": [
            {
                "id": wa["id"],
                "chapter": wa["chapter"],
                "route": wa["route"],
                "summary": _res_bi(wa["summary_bilingual"], f"web:wa:{wa['id']}"),
            }
            for wa in bundle["platform"]["work_areas"]
        ],
        "groups": [
            {
                "index": idx,
                "id": g["id"],
                "section_number": g["section_number"],
                "title": _res_bi(g["title"], f"web:grp:{idx}"),
                "place_numbers": g["place_numbers"],
            }
            for idx, g in sorted(bundle["groups"].items()) if idx > 0
        ],
        "places": places_out,
        "bibliography": [
            {
                "cite_key": b["cite_key"],
                "authors_year": b["authors_year_md"],
                "citation": b["citation_rest_md"],
                "url": b["url"],
            }
            for b in bundle["bibliography"]["entries"]
        ],
        "ailit_summary": {
            "use_reports_version": ur_payload.get("version", "1.3"),
            "framework": ur_payload.get("framework", {}),
            "categories": ur_payload.get("categories", {}),
            "totals": {
                "direct_a": int(counts["direct_a"]),
                "adapted_b": int(counts["adapted_b"]),
                "beyond_reports": int(counts["beyond_reports"]),
                "reports": int(counts["places"]),
                "scenarios": int(counts["scenarios"]),
            },
            "by_domain": domain_totals,
        },
    }
    return json.dumps(export_obj, ensure_ascii=False, indent=2) + "\n"


def _check_or_write(path: Path, expected: str, check_only: bool, drifts: list[str]) -> None:
    if check_only:
        if not path.exists():
            drifts.append(f"Missing derived file: {path.relative_to(REPO_ROOT)}")
            return
        actual = path.read_text("utf-8")
        if actual != expected:
            drifts.append(f"Derived file out of sync with docs/ssot/: {path.relative_to(REPO_ROOT)}")
    else:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(expected, encoding="utf-8")


def run_pipeline(check_only: bool = False, sync_hashes_write: bool = False, skip_pdf: bool = False) -> int:
    bundle, errors = load_and_validate_ssot(sync_hashes_write=sync_hashes_write)
    if errors:
        for e in errors:
            print(f"SSoT validation error: {e}", file=sys.stderr)
        return 1

    counts = compute_counts(bundle)

    # 1. Render Handbook quellen/*.md, HANDBUCH.md, orte_manifest.json
    qfiles, handbuch_md, manifest_json = render_quellen_and_manifest(bundle, counts, errors)
    # 2. Render Use Reports v1.3/*.md
    ur_files = render_use_reports_md(bundle, counts, errors)
    # 3. Render platform_modules.json
    pm_json = render_platform_modules_json(bundle, counts, errors)
    # 4. Render en.ts and de.ts docs.* blocks
    en_ts_new = render_ts_with_docs((I18N_DIR / "en.ts").read_text("utf-8"), "en", bundle, counts, errors)
    de_ts_new = render_ts_with_docs((I18N_DIR / "de.ts").read_text("utf-8"), "de", bundle, counts, errors)
    # 5. Render README.md overview section
    readme_new = render_readme_md(README_MD.read_text("utf-8"), bundle, counts, errors)

    if errors:
        for e in errors:
            print(f"SSoT render error: {e}", file=sys.stderr)
        return 1

    drifts: list[str] = []
    _check_or_write(HANDBUCH_DIR / "orte_manifest.json", manifest_json, check_only, drifts)
    for fn, content in qfiles.items():
        _check_or_write(QUELLEN_DIR / fn, content, check_only, drifts)
    _check_or_write(HANDBUCH_DIR / "HANDBUCH.md", handbuch_md, check_only, drifts)
    for fn, content in ur_files.items():
        _check_or_write(V13_DIR / fn, content, check_only, drifts)
    _check_or_write(KNOWLEDGE_DIR / "platform_modules.json", pm_json, check_only, drifts)
    _check_or_write(I18N_DIR / "en.ts", en_ts_new, check_only, drifts)
    _check_or_write(I18N_DIR / "de.ts", de_ts_new, check_only, drifts)
    _check_or_write(README_MD, readme_new, check_only, drifts)

    if check_only:
        if drifts:
            for d in drifts:
                print(d, file=sys.stderr)
            return 1

        # Verify downstream builders in check-only subprocesses (zero disk writes)
        for cmd_label, script_rel in (
            ("bau_handbuch.py --check", HANDBUCH_DIR / "bau_handbuch.py"),
            ("build_agent_reference.py --check", REPO_ROOT / "devserver/scripts/build_agent_reference.py"),
            ("build_use_reports.py --check", REPO_ROOT / "devserver/scripts/build_use_reports.py"),
        ):
            proc = subprocess.run([sys.executable, str(script_rel), "--check"], capture_output=True, text=True)
            if proc.returncode != 0:
                drifts.append(f"{cmd_label} failed: {(proc.stderr or proc.stdout).strip()}")

        if (KNOWLEDGE_DIR / "use_reports.json").exists():
            ur_payload = json.loads((KNOWLEDGE_DIR / "use_reports.json").read_text("utf-8"))
            web_json = render_website_export_json(bundle, counts, ur_payload, errors)
            _check_or_write(KNOWLEDGE_DIR / "website_export.json", web_json, True, drifts)
        else:
            drifts.append("Missing derived file: devserver/my_app/knowledge/use_reports.json")

        # Verify PDF carries matching HANDBUCH.md sha256 metadata
        if not skip_pdf:
            sys.path.insert(0, str(HANDBUCH_DIR))
            import build_handbuch_pdf as bhpdf
            expected_hb_sha = hashlib.sha256(handbuch_md.encode("utf-8")).hexdigest()
            actual_pdf_sha = bhpdf.read_pdf_ssot_sha256(HANDBUCH_DIR / "ATELIER_Handbuch_fuer_Lehrkraefte.pdf")
            if actual_pdf_sha != expected_hb_sha:
                drifts.append(
                    f"ATELIER_Handbuch_fuer_Lehrkraefte.pdf metadata sha256 ({actual_pdf_sha}) "
                    f"does not match HANDBUCH.md ({expected_hb_sha})"
                )

        if drifts:
            for d in drifts:
                print(d, file=sys.stderr)
            return 1
        print("SSoT check OK: schema, bilingual hashes, i18n tokens, code anchors and all derived artifacts match.")
        return 0

    # Write mode: run downstream deterministic builders
    subprocess.run([sys.executable, str(HANDBUCH_DIR / "bau_handbuch.py"), "--check"], check=True)
    subprocess.run([sys.executable, str(REPO_ROOT / "devserver/scripts/build_use_reports.py")], check=True)
    subprocess.run([sys.executable, str(REPO_ROOT / "devserver/scripts/build_agent_reference.py")], check=True)
    subprocess.run([sys.executable, str(REPO_ROOT / "devserver/scripts/build_platform_items.py")], check=True)

    ur_payload = json.loads((KNOWLEDGE_DIR / "use_reports.json").read_text("utf-8"))
    web_json = render_website_export_json(bundle, counts, ur_payload, errors)
    if errors:
        for e in errors:
            print(f"website_export error: {e}", file=sys.stderr)
        return 1
    (KNOWLEDGE_DIR / "website_export.json").write_text(web_json, encoding="utf-8")

    if not skip_pdf:
        subprocess.run([sys.executable, str(HANDBUCH_DIR / "build_handbuch_pdf.py")], check=True)

    print(
        f"SSoT build complete: {counts['places']} places, {counts['scenarios']} scenarios "
        f"({counts['handbook_examples']} handbook examples), {len(bundle['bibliography']['entries'])} publications."
    )
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Verify all validations and derived files without writing.")
    parser.add_argument("--sync-hashes", action="store_true", help="Update docs/ssot/sync_hashes.json for paired de/en fields.")
    parser.add_argument("--skip-pdf", action="store_true", help="Skip PDF build/check.")
    args = parser.parse_args(argv)
    if args.check and args.sync_hashes:
        print("Cannot combine --check and --sync-hashes", file=sys.stderr)
        return 2
    return run_pipeline(check_only=args.check, sync_hashes_write=args.sync_hashes, skip_pdf=args.skip_pdf)


if __name__ == "__main__":
    sys.exit(main())
