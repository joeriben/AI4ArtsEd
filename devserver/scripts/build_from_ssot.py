#!/usr/bin/env python3
"""Generate and verify all ATELIER documentation, runtime knowledge, i18n guides,
use reports, matrices, README overview and website export from docs/ssot/.

Also renders the teachers' handbook as PDF and as editable DOCX, and queues a
9-language work order in `src/i18n/WORK_ORDERS.md` whenever English `docs.*`
entries in `en.ts` change.

The models layer (docs/ssot/models.yaml: technical roles, place roles, model families
with their variants, aliases) is validated, cross-checked against every model key in
devserver/config/{model_register,local_llm_weights,local_media_weights}.json and the
output configs, and flattened into devserver/my_app/knowledge/model_profiles.json.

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
from datetime import date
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
MODEL_CONFIG_DIR = REPO_ROOT / "devserver/config"
OUTPUT_CONFIG_DIR = REPO_ROOT / "devserver/schemas/configs/output"
# Model inventories whose every key must resolve to a variant of docs/ssot/models.yaml
# (directly or through its aliases). Output configs contribute their file stem.
LOCAL_LLM_TABLE = "local_llm_weights.json"
MODEL_KEY_INVENTORIES = ("model_register.json", LOCAL_LLM_TABLE, "local_media_weights.json")

UI_TOKEN_RE = re.compile(r"\{\{i18n:([A-Za-z0-9_.-]+)\}\}")
COUNT_TOKEN_RE = re.compile(r"\{\{count:([a-z_]+)\}\}")
SSOT_UI_JSON = REPO_ROOT / "public/ai4artsed-frontend/src/generated/ssot_places_ui.json"
#: The figures of the quick guide as the app shows them (HelpGuide.vue).
GUIDE_FIGURE_DIR = REPO_ROOT / "public/ai4artsed-frontend/src/assets/quick-guide"
GUIDE_FIGURE_WIDTH = 2000

ICON_TOKEN_RE = re.compile(r"\{\{icon:([a-z0-9_]+)\}\}")
KNOWN_ICON_KEYS = frozenset({
    "home", "nav_together", "nav_challenge", "nav_flow", "nav_lab", "nav_canvas",
    "help_mask", "settings_gear", "voice", "bg_swatch",
    "plus_green", "plus", "perspective_yellow", "lora_purple",
    "medium_image", "medium_video", "medium_sound", "medium_object3d", "medium_code", "medium_text",
    "play_triangle", "stop_ring", "star", "share", "download", "print", "analyze",
    "keep_left", "close_x", "col_fold", "pencil", "copy", "paste", "translate", "clear",
})

FIGURE_MIN_WIDTH_PX = 2000
FIGURE_DASH_RE = re.compile(r"—| – ")
FIGURE_NUM_PLACEHOLDER = "@@FIGNUM:{}@@"
FIGURE_NUM_PLACEHOLDER_RE = re.compile(r"@@FIGNUM:([a-z0-9_]+)@@")
PLACE_TAG_RE = re.compile(r"^<!--\s*/?place:[^>]+-->\n?", re.M)
FIGURE_TAG_RE = re.compile(r"^<!--\s*(?:figure:[a-z0-9_]+|/figure)\s*-->\n?", re.M)
SECTION_PLACEMENT_KIND = {
    "purpose_and_concept": "after_purpose_section",
    "surface_and_elements": "after_surface_section",
    "operation": "after_operation_section",
}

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


# English twins of the German handbook prose (SSWO-2026-12-06-handbook-english-edition): a `de`
# object takes an `en` object of the same shape, a German text field `X_de` takes `X_en`, and the
# unsuffixed text fields of a German container (`heading`, `body_md`, `term`) take `X_en` beside them.
# The in-app docs subtrees keep their own path into src/i18n and are not paired here.
EN_TWIN_PLAIN = ("heading", "body_md", "term")
IN_APP_KEYS = ("in_app_guide", "in_app_docs_shared")


def _canon(value: Any) -> str:
    return value if isinstance(value, str) else json.dumps(value, ensure_ascii=False, sort_keys=True)


def _en_twins(node: dict, path: str):
    """Yield (pair path, German value, English value) for the English twins held by one mapping."""
    if "de" in node and "en" in node and not (isinstance(node["de"], str) and isinstance(node["en"], str)):
        yield path, node["de"], node["en"]
    if any(f".{k}" in path for k in IN_APP_KEYS):
        return
    for k, v in node.items():
        if not isinstance(k, str):
            continue
        if k.endswith("_de") and f"{k[:-3]}_en" in node:
            yield f"{path}.{k}|{k[:-3]}_en", v, node[f"{k[:-3]}_en"]
        elif k in EN_TWIN_PLAIN and f"{k}_en" in node:
            yield f"{path}.{k}|{k}_en", v, node[f"{k}_en"]


def _same_shape(de_val: Any, en_val: Any, where: str, errors: list[str]) -> None:
    if isinstance(de_val, dict):
        if not isinstance(en_val, dict) or set(de_val) != set(en_val):
            got = sorted(en_val) if isinstance(en_val, dict) else type(en_val).__name__
            errors.append(f"{where}: English twin has keys {got}, German {sorted(de_val)}")
            return
        for k in de_val:
            _same_shape(de_val[k], en_val[k], f"{where}.{k}", errors)
    elif isinstance(de_val, list):
        if not isinstance(en_val, list) or len(en_val) != len(de_val):
            got = len(en_val) if isinstance(en_val, list) else type(en_val).__name__
            errors.append(f"{where}: English twin has {got} items, German {len(de_val)}")
            return
        for idx, (a, b) in enumerate(zip(de_val, en_val)):
            _same_shape(a, b, f"{where}[{idx}]", errors)
    elif isinstance(de_val, str):
        if not isinstance(en_val, str) or (de_val.strip() and not en_val.strip()):
            errors.append(f"{where}: English twin must be a non-empty string")
    elif de_val != en_val:
        errors.append(f"{where}: English twin carries {en_val!r} where German carries {de_val!r}")


def check_en_twins(rel_name: str, node: Any, errors: list[str], path: str = "$") -> None:
    """An English twin mirrors its German field: same keys, same list lengths, same non-text values."""
    if isinstance(node, dict):
        for pair_path, de_val, en_val in _en_twins(node, path):
            _same_shape(de_val, en_val, f"{rel_name} ({pair_path})", errors)
        for k, v in node.items():
            check_en_twins(rel_name, v, errors, f"{path}.{k}")
    elif isinstance(node, list):
        for idx, item in enumerate(node):
            check_en_twins(rel_name, item, errors, f"{path}[{idx}]")


def collect_bilingual_hashes(rel_name: str, node: Any, path: str = "$") -> dict[str, dict[str, str]]:
    out: dict[str, dict[str, str]] = {}
    if isinstance(node, dict):
        if set(node.keys()) == {"de", "en"} and isinstance(node["de"], str) and isinstance(node["en"], str):
            out[f"{rel_name}::{path}"] = {"de": _sha16(node["de"]), "en": _sha16(node["en"])}
            return out
        if "entry_id" in node and "de" in node and "en" in node and isinstance(node["de"], str) and isinstance(node["en"], str):
            out[f"{rel_name}::{path}[entry_id={node['entry_id']}]"] = {"de": _sha16(node["de"]), "en": _sha16(node["en"])}
            return out
        for pair_path, de_val, en_val in _en_twins(node, path):
            out[f"{rel_name}::{pair_path}"] = {"de": _sha16(_canon(de_val)), "en": _sha16(_canon(en_val))}
        structured_pair = "de" in node and "en" in node
        for k, v in node.items():
            if structured_pair and k in ("de", "en"):
                continue  # hashed whole above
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


def check_figure_completeness(places: dict[str, dict], errors: list[str]) -> None:
    """Every place in docs/ssot/places/ declares at least one handbook figure
    (UCD-593: 33 of 33 places illustrated). Runs in build and --check mode."""
    for num, pdoc in sorted(places.items()):
        if len(pdoc.get("figures") or []) < 1:
            errors.append(f"Place {num} declares no figure (every place needs at least one handbook figure)")


def _iter_bilingual(node: Any, path: str = "$"):
    """Yield (path, {de, en}) for every paired text field below node."""
    if isinstance(node, dict):
        if set(node.keys()) == {"de", "en"} and isinstance(node["de"], str) and isinstance(node["en"], str):
            yield path, node
            return
        for k, v in node.items():
            yield from _iter_bilingual(v, f"{path}.{k}")
    elif isinstance(node, list):
        for idx, item in enumerate(node):
            yield from _iter_bilingual(item, f"{path}[{idx}]")


def model_variant_index(models: dict) -> dict[str, str]:
    """variant key -> family id, in file order."""
    index: dict[str, str] = {}
    for fam_id, fam in models["families"].items():
        for vkey in fam["variants"]:
            index[vkey] = fam_id
    return index


def check_models_doc(models: dict, errors: list[str]) -> None:
    """Referential integrity, age phrases and thought-dashes in docs/ssot/models.yaml."""
    rel = "models.yaml"
    index: dict[str, str] = {}
    for fam_id, fam in models["families"].items():
        for vkey in fam["variants"]:
            if vkey in index:
                errors.append(f"{rel}: variant {vkey!r} declared in families {index[vkey]!r} and {fam_id!r}")
            index[vkey] = fam_id
    roles = set(models["roles"])
    for place, slots in models["place_roles"].items():
        for slot, role in slots.items():
            if role not in roles:
                errors.append(f"{rel}: place_roles.{place}.{slot} names unknown role {role!r}")
    for alias, target in models["aliases"].items():
        if alias in index:
            errors.append(f"{rel}: alias {alias!r} shadows a variant of family {index[alias]!r}")
        if not target.startswith("@") and target not in index:
            errors.append(f"{rel}: alias {alias!r} points to unknown variant {target!r}")
    for path, text in _iter_bilingual(models):
        for lang in ("de", "en"):
            validate_age_free(f"{rel} {path}.{lang}", text[lang], lang, errors)
        m_dash = FIGURE_DASH_RE.search(text["de"])
        if m_dash:
            errors.append(f"{rel} {path}.de contains a thought-dash {m_dash.group(0)!r}")


def model_inventory_keys() -> dict[str, list[str]]:
    """Every model key the platform configuration names, by the file naming it."""
    out: dict[str, list[str]] = {}
    for fn in MODEL_KEY_INVENTORIES:
        path = MODEL_CONFIG_DIR / fn
        data = json.loads(path.read_text("utf-8"))
        out[path.relative_to(REPO_ROOT).as_posix()] = list((data.get("models") or {}).keys())
    out[OUTPUT_CONFIG_DIR.relative_to(REPO_ROOT).as_posix() + "/*.json"] = sorted(
        p.stem for p in OUTPUT_CONFIG_DIR.glob("*.json")
    )
    return out


def check_model_inventory_coverage(models: dict, errors: list[str]) -> None:
    """Every configured model key resolves to a models.yaml variant, directly or via aliases."""
    index = model_variant_index(models)
    aliases = models["aliases"]
    for source, keys in model_inventory_keys().items():
        for key in keys:
            if key not in index and key not in aliases:
                errors.append(f"{source}: model key {key!r} resolves to no variant or alias in docs/ssot/models.yaml")
    # The Latent Text Lab names a local model by its repository (text_presets._member),
    # and a surface draws the button to a profile only where the name it holds resolves.
    weights = MODEL_CONFIG_DIR / LOCAL_LLM_TABLE
    source = weights.relative_to(REPO_ROOT).as_posix()
    for key, entry in json.loads(weights.read_text("utf-8"))["models"].items():
        want = key if key in index else aliases.get(key)
        if aliases.get(entry["repo"]) != want:
            errors.append(f"{source}: repository {entry['repo']!r} of {key!r} is no alias of "
                          f"{want!r} in docs/ssot/models.yaml")


def render_model_profiles_json(models: dict) -> str:
    """devserver/my_app/knowledge/model_profiles.json: the models layer flattened for O(1) lookup.

    `variants` maps each variant key to its fields plus `family_id`; a family lists its
    variant keys in file order instead of repeating their fields."""
    families: dict[str, dict] = {}
    variants: dict[str, dict] = {}
    for fam_id, fam in models["families"].items():
        fam_out = {k: v for k, v in fam.items() if k != "variants"}
        fam_out["variants"] = list(fam["variants"].keys())
        families[fam_id] = fam_out
        for vkey, vfields in fam["variants"].items():
            variants[vkey] = {**vfields, "family_id": fam_id}
    payload = {
        "version": models["version"],
        "roles": models["roles"],
        "place_roles": models["place_roles"],
        "families": families,
        "variants": variants,
        "aliases": models["aliases"],
    }
    return json.dumps(payload, ensure_ascii=False, indent=2) + "\n"


def cover_image_files(platform_doc: dict) -> list[tuple[str, str]]:
    """(label, path relative to docs/handbuch_lehrkraefte/) for every cover image of Blatt 1."""
    cov = platform_doc["handbook_header"]["cover"]
    files = [(f"header_logos[{lg['id']}]", lg["file"]) for lg in cov["header_logos"]]
    files += [
        ("lab_banner_image", cov["lab_banner_image"]),
        ("hero_block_image", cov["hero_block_image"]),
        ("funding_logo", cov["funding_logo"]["file"]),
    ]
    return files


_COVER_STRONG_RE = re.compile(r"\*\*(.+?)\*\*")
_COVER_EM_RE = re.compile(r"(?<!\*)\*(?!\*)(.+?)(?<!\*)\*(?!\*)")


def cover_inline_html(text: str) -> str:
    """HTML-escape plain text and convert inline `**…**` to <strong> and `*…*` to <em>."""
    import html as _html
    out = _html.escape(text, quote=False)
    out = _COVER_STRONG_RE.sub(r"<strong>\1</strong>", out)
    out = _COVER_EM_RE.sub(r"<em>\1</em>", out)
    return out


def cover_vorspann_lines(cov: dict, bundle: dict, counts: dict[str, str], errors: list[str]) -> list[str]:
    """Two single-line HTML paragraphs (project context, funding) for 00_vorspann.md."""
    import html as _html
    ctx = cover_inline_html(resolve_tokens(cov["project_context"]["de"], "de", bundle, counts, errors, "cover.project_context"))
    fnd = cover_inline_html(resolve_tokens(cov["funding_notice"]["de"], "de", bundle, counts, errors, "cover.funding_notice"))
    esc = lambda t: _html.escape(t, quote=False)  # noqa: E731
    return [
        f'<p class="cover-context">{ctx}</p>',
        f'<p class="cover-funding">{esc(cov["funding_line_de"])} {esc(cov["grant_id"])} · {fnd}</p>',
    ]


def load_and_validate_ssot(sync_hashes_write: bool = False) -> tuple[dict, list[str]]:
    errors: list[str] = []
    schema = json.loads((SSOT_DIR / "schema.json").read_text("utf-8"))
    def_map = {
        "platform": "PlatformDoc",
        "group": "GroupDoc",
        "place": "PlaceDoc",
        "scenarios": "ScenariosDoc",
        "bibliography": "BibliographyDoc",
        "models": "ModelsDoc",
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
    models_doc = None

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
        check_en_twins(rel, data, errors)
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
        elif kind == "models":
            models_doc = data

    if errors:
        return {}, errors

    assert platform_doc is not None and bib_doc is not None
    if models_doc is None:
        errors.append("Missing docs/ssot/models.yaml (schema_kind: models)")
    else:
        check_models_doc(models_doc, errors)
        check_model_inventory_coverage(models_doc, errors)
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

    # Validate optional figures (screenshots under docs/handbuch_lehrkraefte/abbildungen/)
    # (front-matter figures in platform.yaml vorspann_sections_de.figures, then per place)
    from PIL import Image
    seen_fig_ids: dict[str, str] = {}
    fig_owners: list[tuple[str, list[dict]]] = [
        ("Front matter", platform_doc["vorspann_sections_de"].get("figures") or []),
    ] + [(f"Place {num}", pdoc.get("figures") or []) for num, pdoc in sorted(places.items())]
    check_figure_completeness(places, errors)
    for owner, figs in fig_owners:
        for fig in figs:
            fid = fig["id"]
            if fid in seen_fig_ids:
                errors.append(f"{owner} figure id {fid!r} already declared by {seen_fig_ids[fid]}")
            seen_fig_ids[fid] = owner
            img_path = HANDBUCH_DIR / fig["file"]
            if not img_path.is_file():
                errors.append(f"{owner} figure {fid}: file missing under docs/handbuch_lehrkraefte/: {fig['file']}")
            elif img_path.stat().st_size == 0:
                errors.append(f"{owner} figure {fid}: file is empty under docs/handbuch_lehrkraefte/: {fig['file']}")
            else:
                with Image.open(img_path) as im:
                    width = im.size[0]
                if width < FIGURE_MIN_WIDTH_PX:
                    errors.append(f"{owner} figure {fid}: {fig['file']} is {width} px wide (minimum {FIGURE_MIN_WIDTH_PX})")
            for field in ("label", "caption", "alt"):
                for lang in ("de", "en"):
                    validate_age_free(f"{owner.lower()} figure {fid} {field}.{lang}", fig[field][lang], lang, errors)
                m_dash = FIGURE_DASH_RE.search(fig[field]["de"])
                if m_dash:
                    errors.append(f"{owner} figure {fid} {field}.de contains a thought-dash {m_dash.group(0)!r}")

    # Validate cover images (Blatt 1) under docs/handbuch_lehrkraefte/deckblatt/
    for label, rel_file in cover_image_files(platform_doc):
        img_path = HANDBUCH_DIR / rel_file
        if not img_path.is_file():
            errors.append(f"Cover image {label}: file missing under docs/handbuch_lehrkraefte/: {rel_file}")
        elif img_path.stat().st_size == 0:
            errors.append(f"Cover image {label}: file is empty under docs/handbuch_lehrkraefte/: {rel_file}")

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
        "models": models_doc,
        "en_cat": en_cat,
        "de_cat": de_cat,
        "expectations": exp_table,
    }
    errors.extend(check_bibliography_usages(bundle))
    return bundle, errors


def resolve_tokens(
    text: str,
    lang: str,
    bundle: dict,
    counts: dict[str, str],
    errors: list[str],
    ctx: str,
    *,
    strip_icons: bool = True,
) -> str:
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

    for m_ic in ICON_TOKEN_RE.finditer(text):
        ik = m_ic.group(1)
        if ik not in KNOWN_ICON_KEYS:
            errors.append(f"{ctx}: unknown icon token {{{{icon:{ik}}}}}")

    out = UI_TOKEN_RE.sub(_ui_sub, text)
    out = COUNT_TOKEN_RE.sub(_cnt_sub, out)
    if strip_icons and "{{" in out:
        out = re.sub(r"\s*\{\{icon:[a-z0-9_]+\}\}", "", out)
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


AILIT_BOX_OPEN = "<!-- ailit-box -->"
AILIT_BOX_CLOSE = "<!-- /ailit-box -->"
AILIT_DOI_LABEL = "*[AI-Literacy](https://doi.org/10.1787/65cd27d4-en):*"


def ailit_box(paragraph: str, ctx: str, errors: list[str]) -> str:
    """Wrap one AI-Literacy paragraph in the box markers the PDF and DOCX builders render as a box."""
    if "\n" in paragraph:
        errors.append(f"{ctx}: AI-Literacy box paragraph must be a single line")
    return f"{AILIT_BOX_OPEN}\n> {paragraph}\n{AILIT_BOX_CLOSE}"


def render_bib_section(cite_keys: list[str], section_id: str, bib_by_key: dict[str, dict], bundle: dict, counts: dict, errors: list[str]) -> str:
    items = []
    for ck in cite_keys:
        entry = bib_by_key[ck]
        ann = next(u["annotation_de"] for u in entry["usages"] if u["section_id"] == section_id)
        ann_res = resolve_tokens(ann, "de", bundle, counts, errors, f"bib:{ck}:{section_id}")
        items.append(f"- **{entry['authors_year_md']}** {entry['citation_rest_md']}  \n  {ann_res}")
    return "\n".join(items)


# Citation integrity: chapters 1, 2, 3 and 5 carry their literature in the
# aesthetic framing of one place; chapter 4 in the group with a
# chapter_literature_section.
CHAPTER_PLACES = {"ch1": "02", "ch2": "03", "ch3": "01", "ch5": "04"}
CITATION_RE = re.compile(
    r"\b([A-ZÄÖÜ][A-Za-zÄÖÜäöüßéñćø\-]+(?:\s+et\s+al\.|\s+&\s+[A-ZÄÖÜ][A-Za-zÄÖÜäöüßéñćø\-]+"
    r"|\s+[A-ZÄÖÜ][A-Za-zÄÖÜäöüßéñćø\-]+)?),?\s*\(?((?:19|20)\d{2})\b"
)
# Model and system names followed by a version or year are no author citations. The
# name may sit in the same phrase before the match ("SD 3.5 Large (2024)", "eSpeak NG (1995)").
CITATION_NON_AUTHOR_RE = re.compile(r"\b(?:Opus|Diffusion|SD|SDXL|Flux|Supertonic|VoxCPM2|Piper|eSpeak|VITS)\b")
CITATION_PHRASE_HEAD_RE = re.compile(r"[^\n(),;:*]*$")
# Cited in the prose with a direct DOI link instead of a literature entry.
CITATION_DOI_LINKED = {("OECD & EU", "2026")}
BIB_SURNAME_YEAR_RE = re.compile(r"^(?P<surname>[^,(\[]+?)\s*[,(\[].*?\((?P<year>(?:19|20)\d{2})\)")


def chapter_literature(bundle: dict) -> dict[str, tuple[str, list[str]]]:
    """section_id -> (literature heading, cite_keys) for every handbook chapter with a literature section."""
    out = {}
    for sec_id, num in CHAPTER_PLACES.items():
        aes = bundle["places"][num]["aesthetic_framing"]
        out[sec_id] = (aes["literature_heading_de"], list(aes["cite_keys"]))
    for gdoc in bundle["groups"].values():
        clit = gdoc.get("chapter_literature_section")
        if clit:
            out["ch4"] = (clit["heading_de"], list(clit["cite_keys"]))
    return dict(sorted(out.items()))


def check_bibliography_usages(bundle: dict) -> list[str]:
    """Every (section_id, cite_key) usage in bibliography.yaml is listed in that chapter's
    cite_keys, and every chapter cite_key carries a usage for its section."""
    errs = []
    entries = bundle["bibliography"]["entries"]
    known = {e["cite_key"] for e in entries}
    declared = {(u["section_id"], e["cite_key"]) for e in entries for u in e["usages"]}
    referenced = set()
    for sec_id, (_heading, keys) in chapter_literature(bundle).items():
        for ck in keys:
            if ck not in known:
                errs.append(f"{sec_id}: cite_key {ck!r} has no bibliography entry")
            if (sec_id, ck) in referenced:
                errs.append(f"{sec_id}: cite_key {ck!r} listed twice")
            referenced.add((sec_id, ck))
    for sec_id, ck in sorted(declared - referenced):
        errs.append(f"bibliography.yaml: usage {sec_id} of {ck!r} is not in that chapter's cite_keys")
    for sec_id, ck in sorted(referenced - declared):
        if ck in known:
            errs.append(f"{sec_id}: cite_key {ck!r} has no usage for section {sec_id} in bibliography.yaml")
    return errs


def _chapter_prose(handbuch_md: str, sec_id: str, lit_heading: str) -> str | None:
    """Rendered prose of one chapter, from its '## Kapitel N' heading up to its literature heading."""
    lines = handbuch_md.split("\n")
    start = next((i for i, ln in enumerate(lines) if ln.startswith(f"## Kapitel {sec_id[2:]} ")), None)
    if start is None:
        return None
    end = next((i for i in range(start + 1, len(lines)) if lines[i] == f"### {lit_heading}"), None)
    if end is None:
        return None
    return "\n".join(lines[start:end])


def check_chapter_citations(bundle: dict, handbuch_md: str) -> list[str]:
    """Every author-year citation in a chapter's prose resolves to an entry of that chapter's literature list."""
    errs = []
    by_key = {e["cite_key"]: e for e in bundle["bibliography"]["entries"]}
    for sec_id, (lit_heading, keys) in chapter_literature(bundle).items():
        prose = _chapter_prose(handbuch_md, sec_id, lit_heading)
        if prose is None:
            errs.append(f"{sec_id}: chapter heading or literature heading {lit_heading!r} not found in HANDBUCH.md")
            continue
        names: set[tuple[str, str]] = set()
        for ck in keys:
            m = BIB_SURNAME_YEAR_RE.match(by_key[ck]["authors_year_md"]) if ck in by_key else None
            if not m:
                continue
            surname = m.group("surname").strip()
            names.add((surname, m.group("year")))
            names.add((surname.split()[-1], m.group("year")))
        for m in CITATION_RE.finditer(prose):
            who, year = m.group(1), m.group(2)
            head = CITATION_PHRASE_HEAD_RE.search(prose[max(0, m.start() - 80):m.start()]).group(0)
            if CITATION_NON_AUTHOR_RE.search(head + who) or (who, year) in CITATION_DOI_LINKED:
                continue
            lead = re.split(r"\s+et\s+al\.|\s+&\s+", who)[0].strip()
            if (lead, year) not in names:
                errs.append(f"{sec_id}: citation {m.group(0)!r} does not resolve to that chapter's literature list")
    return errs


def _figure_block(fig: dict, ctx: str, bundle: dict, counts: dict[str, str], errors: list[str]) -> str:
    """Markdown block of one figure. The number is a placeholder resolved per chapter
    once all handbook sources are rendered (see _number_figures)."""
    alt = resolve_tokens(fig["alt"]["de"], "de", bundle, counts, errors, f"{ctx}:alt")
    label = resolve_tokens(fig["label"]["de"], "de", bundle, counts, errors, f"{ctx}:label")
    caption = resolve_tokens(fig["caption"]["de"], "de", bundle, counts, errors, f"{ctx}:caption")
    return "\n".join([
        f"<!-- figure:{fig['id']} -->",
        f"![{alt}]({fig['file']})",
        "",
        f"**Abb. {FIGURE_NUM_PLACEHOLDER.format(fig['id'])} · {label}:** *{caption}*",
        "<!-- /figure -->",
    ])


class _FigurePlacer:
    """Puts the figures one place declares into that place's handbook text and
    records every block it emits, so that finish() can refuse a figure whose
    placement found no target or was emitted twice."""

    def __init__(self, pdoc: dict, bundle: dict, counts: dict[str, str], errors: list[str]):
        self.num = pdoc["number"]
        self.figs = pdoc.get("figures") or []
        self.bundle = bundle
        self.counts = counts
        self.errors = errors
        self.rendered: list[str] = []

    def _block(self, fig: dict) -> str:
        self.rendered.append(fig["id"])
        return _figure_block(fig, f"place:{self.num}:figure:{fig['id']}", self.bundle, self.counts, self.errors)

    def _paragraph_figs(self, section: str, index: int) -> list[dict]:
        return [
            f for f in self.figs
            if f["placement"]["kind"] == "after_paragraph"
            and f["placement"].get("section") == section
            and f["placement"].get("section_index", 0) == index
        ]

    def _section_end_figs(self, section: str, index: int) -> list[dict]:
        return [
            f for f in self.figs
            if f["placement"]["kind"] == SECTION_PLACEMENT_KIND[section]
            and f["placement"].get("section_index", 0) == index
        ]

    def section_body(self, section: str, index: int, body: str) -> str:
        """A section body (paragraphs separated by blank lines) with its
        after_paragraph figures inserted and its after_<section>_section
        figures appended."""
        para_figs = self._paragraph_figs(section, index)
        if para_figs:
            paras = body.split("\n\n")
            inserts: dict[int, list[str]] = {}
            for f in para_figs:
                pi = f["placement"].get("paragraph_index", 0)
                if pi >= len(paras):
                    self.errors.append(
                        f"Place {self.num} figure {f['id']}: paragraph_index {pi} out of range "
                        f"({len(paras)} paragraphs in {section}[{index}])"
                    )
                    continue
                inserts.setdefault(pi, []).append(self._block(f))
            out: list[str] = []
            for i, para in enumerate(paras):
                out.append(para)
                out.extend(inserts.get(i, []))
            body = "\n\n".join(out)
        for f in self._section_end_figs(section, index):
            body = f"{body}\n\n{self._block(f)}"
        return body

    def after_bullet(self, section: str, text: str) -> list[str]:
        """Lines to place after an instrument bullet. A bullet is the whole
        section of an instrument; a figure inside it would break the list item,
        so after_paragraph only addresses its last paragraph."""
        blocks: list[str] = []
        n_paras = len(text.split("\n\n"))
        for f in self._paragraph_figs(section, 0):
            pi = f["placement"].get("paragraph_index", 0)
            if pi != n_paras - 1:
                self.errors.append(
                    f"Place {self.num} figure {f['id']}: an instrument bullet takes figures only after "
                    f"its last paragraph (paragraph_index {n_paras - 1}), got {pi}"
                )
                continue
            blocks.append(self._block(f))
        blocks += [self._block(f) for f in self._section_end_figs(section, 0)]
        lines: list[str] = []
        for b in blocks:
            lines += ["", b]
        if lines:
            lines.append("")
        return lines

    def close_entry(self, lines: list[str]) -> None:
        """Append the after_handbook_entry figures to a place's lines, before a
        trailing horizontal rule."""
        blocks = [self._block(f) for f in self.figs if f["placement"]["kind"] == "after_handbook_entry"]
        if not blocks:
            return
        while lines and lines[-1] == "":
            lines.pop()
        has_hr = bool(lines) and lines[-1] == "---"
        if has_hr:
            lines.pop()
            while lines and lines[-1] == "":
                lines.pop()
        for b in blocks:
            lines += ["", b]
        if has_hr:
            lines += ["", "---"]

    def finish(self) -> None:
        for f in self.figs:
            n = self.rendered.count(f["id"])
            if n != 1:
                self.errors.append(
                    f"Place {self.num} figure {f['id']} rendered {n} times "
                    f"(placement {f['placement']} has no single target in this place's handbook text)"
                )


def _number_figures(qfiles: dict[str, str], platform: dict, places: dict[str, dict],
                    errors: list[str]) -> dict[str, str]:
    """Number the figures per chapter in handbook order (Abb. <chapter>.<seq>) and
    write the numbers into the sources. Front-matter figures (Teil I · Einleitung)
    carry the chapter prefix "I", place figures their chapter number.
    Returns figure id -> "<chapter>.<seq>"."""
    chapter_of: dict[str, str] = {
        f["id"]: "I" for f in platform["vorspann_sections_de"].get("figures") or []
    }
    chapter_of.update({
        f["id"]: str(int(pdoc["chapter_number"]))
        for pdoc in places.values() for f in pdoc.get("figures") or []
    })
    seq: dict[str, int] = {}
    numbers: dict[str, str] = {}

    def _sub(m: re.Match) -> str:
        fid = m.group(1)
        ch = chapter_of[fid]
        seq[ch] = seq.get(ch, 0) + 1
        numbers[fid] = f"{ch}.{seq[ch]}"
        return numbers[fid]

    for fn in SOURCE_ORDER:
        qfiles[fn] = FIGURE_NUM_PLACEHOLDER_RE.sub(_sub, qfiles[fn])
    for fid in sorted(set(chapter_of) - set(numbers)):
        errors.append(f"Figure {fid} is not in the handbook text")
    return numbers


def render_quellen_and_manifest(bundle: dict, counts: dict[str, str], errors: list[str]) -> tuple[dict[str, str], str, str, dict[str, str]]:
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
        *cover_vorspann_lines(hdr["cover"], bundle, counts, errors),
        f'<p class="meta">{hdr["meta_html_de"]}</p>',
        "",
        "## Teil I · Einleitung",
        "",
        f"### {vs['section1_heading_de']}",
        "",
        resolve_tokens(pf['intro']['de'], 'de', bundle, counts, errors, 'vorspann.intro'),
        "",
        resolve_tokens(pf['complexity']['de'], 'de', bundle, counts, errors, 'vorspann.complexity'),
        "",
        resolve_tokens(pf['position']['de'], 'de', bundle, counts, errors, 'vorspann.position'),
        "",
        vs["work_areas_lead_de"],
        "",
    ]
    for wa in wa_list:
        p0_lines.append(f"- **{wa['vorspann_label_de']}:** {resolve_tokens(wa['vorspann_body_de'], 'de', bundle, counts, errors, wa['id'])}")
    p0_lines += [
        "",
        resolve_tokens(pf["transitions_de"], "de", bundle, counts, errors, "vorspann.transitions"),
        "",
        f"**{pf['terminology_heading_de']}**",
        "",
        pf["terminology_intro_de"],
        "",
    ]
    for ct in pf["core_terms_de"]:
        p0_lines.append(f"- **{ct['term']}** {ct['definition_de']}")
    p0_lines += [
        "",
        "### 2. Aufbau der Plattform",
        "",
        vs["layout_lead_de"],
        "",
    ]
    vs_figs = vs.get("figures") or []
    vs_figs_emitted: list[str] = []

    def _vorspann_figures(kind: str, section_index: int | None = None) -> list[str]:
        out: list[str] = []
        for fig in vs_figs:
            pl = fig["placement"]
            if pl["kind"] != kind or (section_index is not None and pl.get("section_index") != section_index):
                continue
            out += [_figure_block(fig, f"vorspann:figure:{fig['id']}", bundle, counts, errors), ""]
            vs_figs_emitted.append(fig["id"])
        return out

    for idx_w, wa in enumerate(wa_list, 1):
        p0_lines.append(f"{idx_w}. {resolve_tokens(wa['layout_item_de'], 'de', bundle, counts, errors, wa['id'])}")
    p0_lines.append("")
    p0_lines += _vorspann_figures("after_layout_section")
    p0_lines += ["### 3. Zugang, Kurse und Rahmenbedingungen", ""]
    for sub_idx, sub in enumerate(vs["access_subsections"]):
        p0_lines += [
            f"#### {sub['heading']}",
            "",
            resolve_tokens(sub["body_md"], "de", bundle, counts, errors, f"vorspann.{sub['heading']}"),
            "",
        ]
        p0_lines += _vorspann_figures("after_access_subsection", sub_idx)
    p0_lines += [
        "### 4. Übergreifende Funktionen",
        "",
        vs["cross_cutting_lead_de"],
        "",
    ]
    for hb in vs["header_tools_de"]:
        p0_lines.append(f"- {resolve_tokens(hb, 'de', bundle, counts, errors, 'vorspann.header_tools')}")
    p0_lines.append("")
    p0_lines += _vorspann_figures("after_cross_cutting_tools")
    p0_lines += [
        resolve_tokens(vs["help_paragraph_de"], "de", bundle, counts, errors, "vorspann.help"),
        "",
        resolve_tokens(vs["favorites_paragraph_de"], "de", bundle, counts, errors, "vorspann.favs"),
        "",
    ]
    p0_lines += _vorspann_figures("after_cross_cutting_section")
    if vs.get("provenance_subsection"):
        ps = vs["provenance_subsection"]
        p0_lines += [
            f"{'#' * ps['level']} {ps['heading']}",
            "",
            resolve_tokens(ps["body_md"], "de", bundle, counts, errors, f"vorspann.{ps['heading']}"),
            "",
        ]
    p0_lines += [
        "---",
        "",
    ]
    qfiles["00_vorspann.md"] = "\n".join(p0_lines)
    for fig in vs_figs:
        n_emitted = vs_figs_emitted.count(fig["id"])
        if n_emitted != 1:
            errors.append(
                f"Front matter figure {fig['id']} (placement {fig['placement']}) rendered {n_emitted} times, expected once"
            )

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

        placer = _FigurePlacer(pdoc, bundle, counts, errors)
        pc_de = pdoc["purpose_and_concept"]["de"]
        _append_sec(pc_de["heading"], placer.section_body("purpose_and_concept", 0, pc_de["body_md"]),
                    bool(pc_de.get("has_hr", True)))

        for s_idx, s in enumerate(pdoc["surface_and_elements"]["de"]["sections"]):
            _append_sec(s["heading"], placer.section_body("surface_and_elements", s_idx, s["body_md"]),
                        bool(s.get("has_hr", True)))
        for s_idx, s in enumerate(pdoc["operation"]["de"]["sections"]):
            _append_sec(s["heading"], placer.section_body("operation", s_idx, s["body_md"]),
                        bool(s.get("has_hr", True)))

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
        aes_ailit = ailit_box(f"{AILIT_DOI_LABEL} {aes['ailit_codes_de']}", f"place:{num}:ailit", errors)
        aes_full = f"{aes['body_md_de']}\n\n{aes_ailit}"
        _append_sec(aes["section_heading_de"], aes_full, bool(aes.get("has_hr_after_aes", False)))

        bib_md = render_bib_section(aes["cite_keys"], sec_id, bib_by_key, bundle, counts, errors)
        _append_sec(aes["literature_heading_de"], bib_md, bool(aes.get("has_hr_after_lit", True)))

        placer.close_entry(blocks)
        placer.finish()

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
    placer05 = _FigurePlacer(p05, bundle, counts, errors)
    ov_lines = [
        f"## {g00['title']['de']}",
        "",
        f"<!-- place:05 route:{p05['route']} -->",
        f"### {p05['purpose_and_concept']['de']['heading']}",
        "",
        resolve_tokens(placer05.section_body("purpose_and_concept", 0, p05["purpose_and_concept"]["de"]["body_md"]),
                       "de", bundle, counts, errors, "place:05:pc"),
        "",
        f"#### {p05['operation']['de']['sections'][0]['heading']}",
        "",
        resolve_tokens(placer05.section_body("operation", 0, p05["operation"]["de"]["sections"][0]["body_md"]),
                       "de", bundle, counts, errors, "place:05:op"),
        "",
        f"#### {p05['surface_and_elements']['de']['sections'][0]['heading']}",
        "",
        resolve_tokens(placer05.section_body("surface_and_elements", 0, p05["surface_and_elements"]["de"]["sections"][0]["body_md"]),
                       "de", bundle, counts, errors, "place:05:surf"),
        "",
        f"#### {s05['handbook_examples_heading_de']}",
        "",
        f"*Rahmen: {sc05['setting']['de']}*",
        "",
        resolve_tokens(sc05["body"]["de"], "de", bundle, counts, errors, "place:05:ex"),
        "",
        "---",
    ]
    placer05.close_entry(ov_lines)
    placer05.finish()
    ov_lines += [f"<!-- /place:05 -->", ""]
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
            placer = _FigurePlacer(pdoc, bundle, counts, errors)
            glines.append(f"- **{pc_b['label']}:** {resolve_tokens(pc_b['text'], 'de', bundle, counts, errors, f'place:{pnum}:pc')}")
            glines.extend(placer.after_bullet("purpose_and_concept", pc_b["text"]))
            glines.append(f"- **{op_b['label']}:** {resolve_tokens(op_b['text'], 'de', bundle, counts, errors, f'place:{pnum}:op')}")
            glines.extend(placer.after_bullet("operation", op_b["text"]))
            if pit_b.get("text"):
                glines.append(f"- **{pit_b['label']}:** {resolve_tokens(pit_b['text'], 'de', bundle, counts, errors, f'place:{pnum}:pit')}")
            hb_sc = next(sc for sc in sdoc["scenarios"] if sc["in_handbook"])
            if hb_sc["handbook_kind"] != "paired_reference":
                lbl = resolve_tokens(hb_sc["handbook_label_de"], "de", bundle, counts, errors, f"place:{pnum}:exlbl")
                bdy = resolve_tokens(hb_sc["body"]["de"], "de", bundle, counts, errors, f"place:{pnum}:exbdy")
                glines.append(f"- **{lbl}:** {bdy}")
            placer.close_entry(glines)
            placer.finish()
            glines.append(f"<!-- /place:{pnum} -->")
            glines.append("")

        gaes = gdoc["aesthetic_framing"]
        glines += [
            f"#### {gaes['heading_de']}",
            "",
            resolve_tokens(gaes["body_de"], "de", bundle, counts, errors, f"group:{g_idx}:aes"),
            "",
            ailit_box(f"{AILIT_DOI_LABEL} {gaes['ailit_codes_de']}", f"group:{g_idx}:ailit", errors),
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

    figure_numbers = _number_figures(qfiles, platform, places, errors)

    # Build HANDBUCH.md cleanly (stripping place and figure comments), as bau_handbuch.py does
    hb_chunks = [FIGURE_TAG_RE.sub("", PLACE_TAG_RE.sub("", qfiles[fn])).strip() for fn in SOURCE_ORDER]
    handbuch_md = re.sub(r"\n{3,}", "\n\n", "\n\n".join(hb_chunks)) + "\n"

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
    return qfiles, handbuch_md, manifest_json, figure_numbers




def _format_de_date(iso_date: str) -> str:
    m = re.match(r"^(\d{4})-(\d{2})-(\d{2})$", iso_date.strip())
    return f"{m.group(3)}.{m.group(2)}.{m.group(1)}" if m else iso_date.strip()


def render_kurzanleitung_md(bundle: dict, counts: dict[str, str], errors: list[str]) -> str:
    """Deterministically generate docs/handbuch_lehrkraefte/KURZANLEITUNG.md from docs/ssot/."""
    from PIL import Image

    platform = bundle["platform"]
    qg_cfg = platform.get("quick_guide")
    if not qg_cfg:
        errors.append("platform.yaml: missing quick_guide block required to render KURZANLEITUNG.md")
        return ""

    date_de = _format_de_date(platform["version"])
    cov = platform["handbook_header"]["cover"]
    funding_notice = resolve_tokens(cov["funding_notice"]["de"], "de", bundle, counts, errors, "kurzanleitung:funding_notice")

    places_by_num = {str(p["number"]).zfill(2): p for p in bundle["places"].values()}
    groups = sorted(
        (g for g in bundle["groups"].values() if g.get("group_index", 0) >= 1),
        key=lambda g: g["group_index"],
    )

    def _check_fig(fig_rel: str, ctx: str) -> None:
        img = HANDBUCH_DIR / fig_rel
        if not img.is_file() or img.stat().st_size == 0:
            errors.append(f"{ctx}: quick_guide figure missing or empty: {fig_rel}")
            return
        with Image.open(img) as im:
            if im.size[0] < 2000:
                errors.append(f"{ctx}: quick_guide figure {fig_rel} is {im.size[0]} px wide (< 2000 px)")

    lines: list[str] = [
        f"# {qg_cfg['doc_title']['de']} (13 Seiten A4 quer)",
        "",
        f"**Stand:** {date_de} (`ATELIER 2.0.0-alpha.2`) · **Bezugswerk:** *ATELIER · Handbuch für Lehrkräfte* (V. 1.0 · {date_de})  ",
        "**Quelle:** Deterministisch generiert aus `docs/ssot/` durch `devserver/scripts/build_from_ssot.py`.",
        "",
        "---",
        "",
        "## Seite 1 · Deckblatt",
        "",
        f"- **Dokumenttitel:** `{qg_cfg['title']['de']}`",
        f"- **Stand:** `Stand {date_de} · ATELIER 2.0.0-alpha.2`",
        f"- **Bezugswerk:** `Handbuch für Lehrkräfte (V. 1.0 · {date_de})`",
        "- **Inhalt:**",
    ]
    for e in qg_cfg["toc_entries"]:
        lines.append(
            f"  - `{e['chapter_key']}` · **{e['title']['de']}** · *{e['subtitle']['de']}* · `{e['page_label']['de']}`"
        )

    def _append_page(page_num: int, title_de: str, qg: dict, ctx: str, extra_project: str | None = None, instruments: list[tuple[str, str, str]] | None = None) -> None:
        _check_fig(qg["figure_file"], ctx)
        lines.extend([
            "",
            "---",
            "",
            f"## Seite {page_num} · {title_de}",
            "",
            f"**Kicker:** {qg['kicker_top']['de']} · {qg['kicker_sub']['de']}  ",
            f"**Untertitel:** {resolve_tokens(qg['subtitle']['de'], 'de', bundle, counts, errors, f'{ctx}.subtitle')}  ",
            f"**Navigation:** {resolve_tokens(qg['navigation']['de'], 'de', bundle, counts, errors, f'{ctx}.navigation')}",
            "",
            "### Einleitung",
            "",
            resolve_tokens(qg["intro"]["de"], "de", bundle, counts, errors, f"{ctx}.intro"),
            "",
            "### Abbildung",
            "",
            f"![{qg['figure_alt']['de']}]({qg['figure_file']})",
            f"*{resolve_tokens(qg['figure_caption']['de'], 'de', bundle, counts, errors, f'{ctx}.caption')}*",
        ])
        if extra_project:
            lines.extend([
                "",
                "### Projekt & Förderung",
                "",
                resolve_tokens(extra_project, "de", bundle, counts, errors, f"{ctx}.project_context"),
                "",
                funding_notice,
            ])
        lines.extend(["", "### Bedienung", ""])
        for idx, st in enumerate(qg["steps"], 1):
            lab = resolve_tokens(st["label"]["de"], "de", bundle, counts, errors, f"{ctx}.step{idx}.label")
            txt = resolve_tokens(st["text"]["de"], "de", bundle, counts, errors, f"{ctx}.step{idx}.text")
            lines.append(f"{idx}. **{lab}:** {txt}")
        if instruments is not None:
            lines.extend(["", f"### Instrumente ({len(instruments)})", ""])
            for nm, med, desc in instruments:
                lines.append(f"- **{nm}** *({med})*: {desc}")
        resolve_tokens(qg["navigation"]["en"], "en", bundle, counts, errors, f"{ctx}.navigation.en")
        for idx_en, st_en in enumerate(qg["steps"], 1):
            resolve_tokens(st_en["text"]["en"], "en", bundle, counts, errors, f"{ctx}.step{idx_en}.text.en")
        resolve_tokens(qg["further_reading"]["en"], "en", bundle, counts, errors, f"{ctx}.further_reading.en")
        fr = resolve_tokens(qg["further_reading"]["de"], "de", bundle, counts, errors, f"{ctx}.further_reading")
        lines.extend([
            "",
            "### Vertiefung",
            "",
            f"*Handbuch* (V. 1.0, {date_de}), {fr}",
        ])

    ep = qg_cfg["entry_page"]
    _append_page(2, ep["display_title"]["de"], ep, "platform.yaml:quick_guide.entry_page", extra_project=ep["project_context"]["de"])

    for pnum in ("02", "03", "01", "05"):
        pl = places_by_num[pnum]
        qg = pl.get("quick_guide")
        if not qg:
            errors.append(f"places/{pnum}: missing quick_guide block")
            continue
        _append_page(qg["page_number"], qg["display_title"]["de"], qg, f"places/{pl['id']}:quick_guide")

    for g in groups:
        qg = g.get("quick_guide")
        if not qg:
            errors.append(f"groups/{g['id']}: missing quick_guide block")
            continue
        insts: list[tuple[str, str, str]] = []
        for pn in g["place_numbers"]:
            pl = places_by_num[str(pn).zfill(2)]
            ent = pl.get("quick_guide_entry")
            if not ent:
                errors.append(f"places/{pl['id']}: missing quick_guide_entry block")
                continue
            nm = (ent.get("display_name") or pl["title"])["de"]
            med = ent["modality"]["de"]
            desc = resolve_tokens(ent["summary"]["de"], "de", bundle, counts, errors, f"places/{pl['id']}:quick_guide_entry")
            insts.append((nm, med, desc))
        _append_page(qg["page_number"], f"Latent Lab · {g['title']['de']}", qg, f"groups/{g['id']}:quick_guide", instruments=insts)

    pl04 = places_by_num["04"]
    qg04 = pl04.get("quick_guide")
    if not qg04:
        errors.append("places/04_canvas: missing quick_guide block")
    else:
        _append_page(qg04["page_number"], qg04["display_title"]["de"], qg04, "places/canvas:quick_guide")

    return "\n".join(lines).rstrip() + "\n"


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


def docs_blocks_by_key(bundle: dict) -> dict[str, list[dict]]:
    """The SSoT-managed `docs.*` sub-blocks of en.ts/de.ts, block key -> entries."""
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
    blocks_by_key.update(model_docs_blocks(bundle["models"]))
    return blocks_by_key


def model_variant_note_key(variant_key: str) -> str:
    """The `docs.modelVariants` key of a variant's note: a bare TS identifier.

    A variant key is a model identifier ('qwen3:4b'); written quoted into a
    locale file it would be a model literal (test_no_model_literals.py), so the
    note key replaces every character outside [A-Za-z0-9_] by '_'."""
    return re.sub(r"[^A-Za-z0-9_]", "_", variant_key) + "_note"


def model_docs_blocks(models: dict) -> dict[str, list[dict]]:
    """The user-facing prose of docs/ssot/models.yaml as three managed `docs.*` blocks.

    The register route (GET /api/models/register) carries only language-neutral
    facts and keys; the frontend reads every sentence through vue-i18n from
    these blocks, so the nine other UI languages translate them like any other
    `docs.*` entry. Entries are `literal`: plain data, no token resolution, and
    vue-i18n message syntax escaped on render."""

    def entry(entry_id: str, text: dict) -> dict:
        return {"entry_id": entry_id, "en": text["en"], "de": text["de"], "literal": True}

    roles = [
        entry(f"{role_id}_{suffix}", role[field])
        for role_id, role in models["roles"].items()
        for suffix, field in (("name", "label"), ("process", "what_happens"), ("differences", "what_differs"))
    ]
    families: list[dict] = []
    variants: list[dict] = []
    for fam_id, fam in models["families"].items():
        for suffix, text in (
            ("name", fam["title"]),
            ("architecture", fam["architecture_short"]),
            ("purpose", fam["maker_purpose"]),
            ("effects", fam["documented_effects"]),
            ("sources", fam["training_and_consent"]["sources_short"]),
        ):
            families.append(entry(f"{fam_id}_{suffix}", text))
        for vkey, vfields in fam["variants"].items():
            if vfields.get("variant_note"):
                variants.append(entry(model_variant_note_key(vkey), vfields["variant_note"]))
    return {"modelRoles": roles, "modelFamilies": families, "modelVariants": variants}


VUE_I18N_SPECIAL_RE = re.compile(r"[{}@|$]")


def _escape_vue_i18n(val: str) -> str:
    """Plain text as a vue-i18n message: each syntax character as a literal interpolation."""
    return VUE_I18N_SPECIAL_RE.sub(lambda m: "{'" + m.group(0) + "'}", val)


def render_ts_with_docs(orig_ts: str, lang: str, bundle: dict, counts: dict[str, str], errors: list[str]) -> str:
    blocks_by_key = docs_blocks_by_key(bundle)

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

    comment_field = "comment_de" if lang == "de" else "comment_en"

    def render_block(bkey: str) -> list[str]:
        out = [f"    {bkey}: {{"]
        for ent in blocks_by_key[bkey]:
            for cmt in ent.get(comment_field, []):
                out.append(f"      {cmt}")
            raw_val = ent[lang]
            if ent.get("literal"):
                val = _escape_vue_i18n(raw_val)
            elif not ent.get("verbatim_protected"):
                val = resolve_tokens(raw_val, lang, bundle, counts, errors, f"{lang}.ts:docs.{bkey}.{ent['entry_id']}")
            else:
                val = raw_val
            out.append(f"      {_format_ts_key(ent['entry_id'])}: {_format_ts_string(val)},")
        out.append("    },")
        return out

    # Replace each managed subblock inside lines[docs_start:docs_end+1]
    out_docs_lines: list[str] = [lines[docs_start]]
    rendered: set[str] = set()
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
            out_docs_lines.extend(render_block(bkey))
            rendered.add(bkey)
            i = sub_end + 1
        else:
            out_docs_lines.append(ln)
            i += 1
    # A managed block the locale file does not hold yet is appended at the end of `docs`.
    missing = [bkey for bkey in blocks_by_key if bkey not in rendered]
    if missing:
        last = len(out_docs_lines) - 1
        if not out_docs_lines[last].rstrip().endswith((",", "{")):
            out_docs_lines[last] = out_docs_lines[last].rstrip() + ","
        for bkey in missing:
            out_docs_lines.extend(render_block(bkey))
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


def render_ssot_places_ui_json(bundle: dict, counts: dict[str, str], errors: list[str]) -> str:
    """The pages of the quick guide as the app shows them (components/help/HelpGuide.vue)."""
    platform = bundle["platform"]
    qg_cfg = platform["quick_guide"]
    places_by_num = {str(p["number"]).zfill(2): p for p in bundle["places"].values()}

    def _bi_keep_icons(bi: dict, ctx: str) -> dict[str, str]:
        return {
            "de": resolve_tokens(bi["de"], "de", bundle, counts, errors, f"{ctx}.de", strip_icons=False),
            "en": resolve_tokens(bi["en"], "en", bundle, counts, errors, f"{ctx}.en", strip_icons=False),
        }

    def _bi_plain(bi: dict, ctx: str) -> dict[str, str]:
        return {
            "de": resolve_tokens(bi["de"], "de", bundle, counts, errors, f"{ctx}.de", strip_icons=True),
            "en": resolve_tokens(bi["en"], "en", bundle, counts, errors, f"{ctx}.en", strip_icons=True),
        }

    def _figure(qg: dict, ctx: str) -> dict:
        source = HANDBUCH_DIR / qg["figure_file"]
        return {
            "file": f"{source.stem}.webp",
            # Of the source: a new screenshot makes this manifest differ, and
            # with it `--check` fails until the figure is written again.
            "source": qg["figure_file"],
            "source_sha": hashlib.sha256(source.read_bytes()).hexdigest()[:16],
            "alt": _bi_plain(qg["figure_alt"], f"{ctx}.figure_alt"),
            "caption": _bi_keep_icons(qg["figure_caption"], f"{ctx}.figure_caption"),
        }

    def _qg_payload(qg: dict, ctx: str) -> dict:
        return {
            "chapter_key": str(qg["chapter_key"]),
            "kicker_top": _bi_plain(qg["kicker_top"], f"{ctx}.kicker_top"),
            "kicker_sub": _bi_plain(qg["kicker_sub"], f"{ctx}.kicker_sub"),
            "figure": _figure(qg, ctx),
            "title": _bi_keep_icons(qg.get("display_title") or qg.get("title"), f"{ctx}.title")
            if (qg.get("display_title") or qg.get("title")) else None,
            "subtitle": _bi_keep_icons(qg["subtitle"], f"{ctx}.subtitle"),
            "navigation": _bi_keep_icons(qg["navigation"], f"{ctx}.navigation"),
            "intro": _bi_keep_icons(qg["intro"], f"{ctx}.intro"),
            "steps": [
                {
                    "label": _bi_keep_icons(st["label"], f"{ctx}.step{i}.label"),
                    "text": _bi_keep_icons(st["text"], f"{ctx}.step{i}.text"),
                }
                for i, st in enumerate(qg["steps"], 1)
            ],
            "further_reading": _bi_keep_icons(qg["further_reading"], f"{ctx}.fr"),
        }

    ep_payload = _qg_payload(qg_cfg["entry_page"], "ui:entry")
    ep_payload["route"] = "/"
    ep_payload["project_context"] = _bi_keep_icons(qg_cfg["entry_page"]["project_context"], "ui:entry.project")
    ep_payload["funding_notice"] = _bi_keep_icons(
        platform["handbook_header"]["cover"]["funding_notice"], "ui:entry.funding")

    alias_map = {
        "02": [],
        "03": ["/contesting"],
        "01": ["/flow"],
        "05": ["/latent-lab/overview", "/latent-lab/intro", "/direct"],
        "04": [],
    }
    work_area_nums = ("02", "03", "01", "05", "04")
    work_areas_out = []
    for pnum in work_area_nums:
        pl = places_by_num[pnum]
        qg = pl["quick_guide"]
        item = _qg_payload(qg, f"ui:wa:{pnum}")
        item.update({
            "number": pnum,
            "id": pl["id"],
            "area": pl["area"],
            "chapter": pl["chapter_number"],
            "route": "/latent-lab" if pnum == "05" else pl["route"],
            "aliases": alias_map.get(pnum, []),
            "summary_short": _bi_plain(pl["summary_short"], f"ui:wa:{pnum}:sum"),
        })
        work_areas_out.append(item)

    groups_out = []
    instruments_out = []
    for idx in sorted(k for k in bundle["groups"] if k >= 1):
        g = bundle["groups"][idx]
        qg = g["quick_guide"]
        g_item = _qg_payload(qg, f"ui:grp:{idx}")
        g_item["title"] = _bi_plain(g["title"], f"ui:grp:{idx}:title")
        g_item.update({
            "index": idx,
            "id": g["id"],
            "section_number": g["section_number"],
            "place_numbers": [str(pn).zfill(2) for pn in g["place_numbers"]],
        })
        groups_out.append(g_item)

        for pn in g["place_numbers"]:
            pnum = str(pn).zfill(2)
            pl = places_by_num[pnum]
            ent = pl["quick_guide_entry"]
            disp = ent.get("display_name") or pl["title"]
            instruments_out.append({
                "number": pnum,
                "id": pl["id"],
                "group_index": idx,
                "group_id": g["id"],
                "route": pl["route"],
                "title": _bi_plain(disp, f"ui:inst:{pnum}:title"),
                "modality": _bi_keep_icons(ent["modality"], f"ui:inst:{pnum}:mod"),
                "summary": _bi_keep_icons(ent["summary"], f"ui:inst:{pnum}:sum"),
                "summary_short": _bi_plain(pl["summary_short"], f"ui:inst:{pnum}:short"),
            })

    payload = {
        "schema": "atelier.ssot_places_ui.v1",
        "version": platform["version"],
        "register": [
            {"chapter_key": str(e["chapter_key"]), "title": _bi_plain(e["title"], f"ui:toc:{e['chapter_key']}")}
            for e in qg_cfg["toc_entries"]
        ],
        "entry": ep_payload,
        "work_areas": work_areas_out,
        "groups": groups_out,
        "instruments": instruments_out,
    }
    return json.dumps(payload, ensure_ascii=False, indent=2) + "\n"


def _guide_figures(manifest_json: str) -> list[dict]:
    manifest = json.loads(manifest_json)
    return [page["figure"] for page in [manifest["entry"], *manifest["work_areas"], *manifest["groups"]]]


def sync_guide_figures(manifest_json: str, check_only: bool, drifts: list[str]) -> None:
    """The quick guide's figures as WebP next to the frontend's sources.

    Runs before the manifest is written: a figure is encoded again where the
    source's hash differs from the one in the manifest on disk.
    """
    kept: dict[str, str] = {}
    if SSOT_UI_JSON.exists():
        before = json.loads(SSOT_UI_JSON.read_text("utf-8"))
        for page in [before["entry"], *before["work_areas"], *before["groups"]]:
            if "figure" in page:
                kept[page["figure"]["file"]] = page["figure"]["source_sha"]
    figures = _guide_figures(manifest_json)
    names = {fig["file"] for fig in figures}
    if len(names) != len(figures):
        raise ValueError("two figures of the quick guide share a file name")
    for fig in figures:
        target = GUIDE_FIGURE_DIR / fig["file"]
        if target.exists() and kept.get(fig["file"]) == fig["source_sha"]:
            continue
        if check_only:
            drifts.append(f"Quick-guide figure not in step with {fig['source']}: {target.relative_to(REPO_ROOT)}")
            continue
        from PIL import Image
        GUIDE_FIGURE_DIR.mkdir(parents=True, exist_ok=True)
        with Image.open(HANDBUCH_DIR / fig["source"]) as im:
            rgb = im.convert("RGB")
            if rgb.width > GUIDE_FIGURE_WIDTH:
                height = round(rgb.height * GUIDE_FIGURE_WIDTH / rgb.width)
                rgb = rgb.resize((GUIDE_FIGURE_WIDTH, height), Image.Resampling.LANCZOS)
            rgb.save(target, "WEBP", quality=82, method=6)


def render_website_export_json(bundle: dict, counts: dict[str, str], ur_payload: dict,
                                figure_numbers: dict[str, str], errors: list[str]) -> str:
    pf = bundle["platform"]["pedagogical_foundation"]
    inst = bundle["platform"]["institution"]
    hdr = bundle["platform"]["handbook_header"]
    cov = hdr["cover"]

    def _res_bi(bi: dict, ctx: str) -> dict[str, str]:
        return {
            "de": resolve_tokens(bi["de"], "de", bundle, counts, errors, f"{ctx}.de"),
            "en": resolve_tokens(bi["en"], "en", bundle, counts, errors, f"{ctx}.en"),
        }

    def _figure_out(fig: dict, ctx: str) -> dict:
        return {
            "id": fig["id"],
            "file": fig["file"],
            "number": figure_numbers[fig["id"]],
            "label": _res_bi(fig["label"], f"{ctx}:{fig['id']}:label"),
            "caption": _res_bi(fig["caption"], f"{ctx}:{fig['id']}:caption"),
            "alt": _res_bi(fig["alt"], f"{ctx}:{fig['id']}:alt"),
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
            "figures": [_figure_out(fig, f"web:{num}") for fig in p.get("figures") or []],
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
        **({"version_notice": _res_bi(hdr["version_notice"], "web:hdr:vn")} if hdr.get("version_notice") else {}),
        "automated_notice": _res_bi(cov["automated_notice"], "web:hdr:auto"),
        "project_context": _res_bi(cov["project_context"], "web:hdr:ctx"),
        "funding_notice": _res_bi(cov["funding_notice"], "web:hdr:fnd"),
        "counts": {k: int(v) for k, v in counts.items()},
        "pedagogical_foundation": {
            "intro": _res_bi(pf["intro"], "web:pf:intro"),
            "complexity": _res_bi(pf["complexity"], "web:pf:complexity"),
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
        "front_matter_figures": [
            _figure_out(fig, "web:vorspann")
            for fig in bundle["platform"]["vorspann_sections_de"].get("figures") or []
        ],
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


# --- 9-language work order for changed English `docs.*` entries --------------------

DOCS_WO_HEADER_FMT = '### {wo_id}: in-app documentation (`docs.*`) updated from `docs/ssot/`'
DOCS_WO_INTRO = "Generated automatically by `devserver/scripts/build_from_ssot.py` after English `docs.*` entries changed in `src/i18n/en.ts` (`de.ts` was updated simultaneously from `docs/ssot/`; `de` is not part of this order). Translate the listed keys from `en.ts`, preserving `{'|'}` literals and Rule 17 label grammar."
DOCS_WO_ROW_RE = re.compile(r"^\| `docs\.([A-Za-z0-9_]+)` \| (.*) \|\s*$")
DOCS_WO_ITEM_RE = re.compile(r"`([^`]+)` \((NEW|CHANGED|REMOVED)\)")
TS_IDENT_RE = re.compile(r"[A-Za-z_$][A-Za-z0-9_$]*")
_TS_ESCAPES = {"n": "\n", "t": "\t", "r": "\r", "\\": "\\", "'": "'", '"': '"', "`": "`"}


def _scan_ts_string(text: str, i: int) -> tuple[str, int]:
    """Parse a quoted TS string literal starting at text[i]; return (value, index after closing quote)."""
    quote = text[i]
    out: list[str] = []
    j = i + 1
    n = len(text)
    while j < n:
        ch = text[j]
        if ch == "\\":
            if j + 1 >= n:
                break
            nxt = text[j + 1]
            if nxt == "\n":
                j += 2  # line continuation
                continue
            out.append(_TS_ESCAPES.get(nxt, nxt))
            j += 2
            continue
        if ch == quote:
            return "".join(out), j + 1
        out.append(ch)
        j += 1
    raise ValueError(f"Unterminated TS string literal at offset {i}")


def _skip_ts_trivia(text: str, i: int) -> int:
    n = len(text)
    while i < n:
        if text[i].isspace() or text[i] == ",":
            i += 1
        elif text.startswith("//", i):
            nl = text.find("\n", i)
            i = n if nl == -1 else nl + 1
        elif text.startswith("/*", i):
            end = text.find("*/", i + 2)
            i = n if end == -1 else end + 2
        else:
            break
    return i


def _matching_brace(text: str, open_idx: int) -> int:
    """Index of the `}` matching the `{` at open_idx, skipping strings and comments."""
    depth = 0
    i = open_idx
    n = len(text)
    while i < n:
        ch = text[i]
        if ch in "'\"`":
            _, i = _scan_ts_string(text, i)
            continue
        if text.startswith("//", i):
            nl = text.find("\n", i)
            i = n if nl == -1 else nl + 1
            continue
        if text.startswith("/*", i):
            end = text.find("*/", i + 2)
            i = n if end == -1 else end + 2
            continue
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return i
        i += 1
    raise ValueError(f"Unbalanced brace at offset {open_idx}")


def _parse_managed_docs_map(ts_text: str, managed_keys: set[str]) -> dict[str, dict[str, str]]:
    """Read the flat string entries of the managed `docs.<block>` objects of a locale file."""
    m_docs = re.search(r"^  docs:\s*\{", ts_text, re.M)
    if not m_docs:
        return {}
    docs_open = m_docs.end() - 1
    docs_close = _matching_brace(ts_text, docs_open)
    docs_body = ts_text[docs_open:docs_close + 1]
    result: dict[str, dict[str, str]] = {}
    for m_blk in re.finditer(r"^    ([A-Za-z0-9_]+):\s*\{", docs_body, re.M):
        bkey = m_blk.group(1)
        if bkey not in managed_keys:
            continue
        blk_open = m_blk.end() - 1
        blk_close = _matching_brace(docs_body, blk_open)
        entries: dict[str, str] = {}
        i = blk_open + 1
        while True:
            i = _skip_ts_trivia(docs_body, i)
            if i >= blk_close:
                break
            if docs_body[i] in "'\"":
                key, i = _scan_ts_string(docs_body, i)
            else:
                m_key = TS_IDENT_RE.match(docs_body, i)
                if not m_key:
                    raise ValueError(f"Unexpected token in docs.{bkey} at offset {i}")
                key, i = m_key.group(0), m_key.end()
            i = _skip_ts_trivia(docs_body, i)
            if docs_body[i] != ":":
                raise ValueError(f"Expected ':' after docs.{bkey}.{key}")
            i = _skip_ts_trivia(docs_body, i + 1)
            if docs_body[i] not in "'\"`":
                raise ValueError(f"docs.{bkey}.{key} is not a string literal")
            val, i = _scan_ts_string(docs_body, i)
            entries[key] = val
        result[bkey] = entries
    return result


def diff_managed_docs_entries(old_ts: str, new_ts: str, managed_keys: set[str]) -> dict[str, list[tuple[str, str]]]:
    """Per managed block: [(key, NEW|CHANGED|REMOVED)] for every English entry that differs."""
    old_map = _parse_managed_docs_map(old_ts, managed_keys)
    new_map = _parse_managed_docs_map(new_ts, managed_keys)
    changes: dict[str, list[tuple[str, str]]] = {}
    block_order = list(new_map) + [b for b in old_map if b not in new_map]
    for bkey in block_order:
        old_entries = old_map.get(bkey, {})
        new_entries = new_map.get(bkey, {})
        items: list[tuple[str, str]] = []
        for key, val in new_entries.items():
            if key not in old_entries:
                items.append((key, "NEW"))
            elif old_entries[key] != val:
                items.append((key, "CHANGED"))
        for key in old_entries:
            if key not in new_entries:
                items.append((key, "REMOVED"))
        if items:
            changes[bkey] = items
    return changes


def _render_docs_wo_block(wo_id: str, changes_by_block: dict[str, list[tuple[str, str]]]) -> str:
    rows = [
        f"| `docs.{bkey}` | " + ", ".join(f"`{key}` ({status})" for key, status in items) + " |"
        for bkey, items in changes_by_block.items()
        if items
    ]
    return (
        DOCS_WO_HEADER_FMT.format(wo_id=wo_id) + "\n\n"
        + DOCS_WO_INTRO + "\n\n"
        + "| Block | Keys |\n|---|---|\n"
        + "\n".join(rows) + "\n"
        + "\nAffected: fr, es, tr, ko, uk, ar, bg, he, zh-hant.\n"
    )


def _merge_docs_changes(existing: dict[str, list[tuple[str, str]]],
                        incoming: dict[str, list[tuple[str, str]]]) -> dict[str, list[tuple[str, str]]]:
    merged: dict[str, dict[str, str]] = {b: dict(items) for b, items in existing.items()}
    for bkey, items in incoming.items():
        blk = merged.setdefault(bkey, {})
        for key, status in items:
            old = blk.get(key)
            if old == "NEW" and status == "CHANGED":
                continue
            if old == "NEW" and status == "REMOVED":
                del blk[key]
                continue
            blk[key] = status
    return {b: list(entries.items()) for b, entries in merged.items() if entries}


def emit_docs_work_order(work_orders_path: Path, changes_by_block: dict[str, list[tuple[str, str]]],
                         date_str: str | None = None) -> bool:
    """Queue (or extend) today's `WO-<day>-ssot-docs-sync` in the Pending section.

    Returns True when the file was changed.
    """
    if not any(changes_by_block.values()):
        return False
    day = date_str or date.today().isoformat()
    wo_id = f"WO-{day}-ssot-docs-sync"
    text = work_orders_path.read_text("utf-8")
    split_at = text.find("\n## Completed")
    if split_at == -1:
        raise ValueError(f"{work_orders_path} has no '## Completed' section")
    pending, rest = text[:split_at], text[split_at:]

    heading = f"### {wo_id}:"
    m_head = re.search(rf"^{re.escape(heading)}", pending, re.M)
    if m_head:
        m_next = re.compile(r"^#{2,3} ", re.M).search(pending, m_head.end())
        blk_end = m_next.start() if m_next else len(pending)
        old_block = pending[m_head.start():blk_end]
        existing: dict[str, list[tuple[str, str]]] = {}
        for line in old_block.splitlines():
            m_row = DOCS_WO_ROW_RE.match(line)
            if m_row:
                existing.setdefault(m_row.group(1), []).extend(DOCS_WO_ITEM_RE.findall(m_row.group(2)))
        merged = _merge_docs_changes(existing, changes_by_block)
        head, tail = pending[:m_head.start()], pending[blk_end:]
        if merged:
            new_pending = head + _render_docs_wo_block(wo_id, merged) + ("\n" + tail if tail else "")
        else:
            new_pending = (head + tail).rstrip("\n") + "\n"
    else:
        block = _render_docs_wo_block(wo_id, {b: items for b, items in changes_by_block.items() if items})
        new_pending = pending.rstrip("\n") + "\n\n" + block

    new_text = new_pending + rest
    if new_text == text:
        return False
    work_orders_path.write_text(new_text, encoding="utf-8")
    return True


def _check_or_write(path: Path, expected: str, check_only: bool, drifts: list[str]) -> None:
    if check_only:
        if not path.exists():
            drifts.append(f"Missing derived file: {path.relative_to(REPO_ROOT)}")
            return
        actual = path.read_text("utf-8")
        if actual != expected:
            drifts.append(f"Derived file out of sync with docs/ssot/: {path.relative_to(REPO_ROOT)}")
    else:
        if path.exists() and path.read_text("utf-8") == expected:
            return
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
    qfiles, handbuch_md, manifest_json, figure_numbers = render_quellen_and_manifest(bundle, counts, errors)
    errors.extend(check_chapter_citations(bundle, handbuch_md))
    # 1b. Render Kurzanleitung KURZANLEITUNG.md
    kurzanleitung_md = render_kurzanleitung_md(bundle, counts, errors)
    # 2. Render Use Reports v1.3/*.md
    ur_files = render_use_reports_md(bundle, counts, errors)
    # 3. Render platform_modules.json
    pm_json = render_platform_modules_json(bundle, counts, errors)
    # 4. Render en.ts and de.ts docs.* blocks
    en_ts_old = (I18N_DIR / "en.ts").read_text("utf-8")
    en_ts_new = render_ts_with_docs(en_ts_old, "en", bundle, counts, errors)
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
    _check_or_write(HANDBUCH_DIR / "KURZANLEITUNG.md", kurzanleitung_md, check_only, drifts)
    for fn, content in ur_files.items():
        _check_or_write(V13_DIR / fn, content, check_only, drifts)
    _check_or_write(KNOWLEDGE_DIR / "platform_modules.json", pm_json, check_only, drifts)
    ui_json = render_ssot_places_ui_json(bundle, counts, errors)
    sync_guide_figures(ui_json, check_only, drifts)
    _check_or_write(SSOT_UI_JSON, ui_json, check_only, drifts)
    _check_or_write(KNOWLEDGE_DIR / "model_profiles.json", render_model_profiles_json(bundle["models"]), check_only, drifts)
    en_docs_changes = diff_managed_docs_entries(en_ts_old, en_ts_new, set(docs_blocks_by_key(bundle)))
    _check_or_write(I18N_DIR / "en.ts", en_ts_new, check_only, drifts)
    if not check_only and en_docs_changes:
        if emit_docs_work_order(I18N_DIR / "WORK_ORDERS.md", en_docs_changes):
            print(f"Queued i18n work order for changed docs.* entries in {I18N_DIR / 'WORK_ORDERS.md'}")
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
            web_json = render_website_export_json(bundle, counts, ur_payload, figure_numbers, errors)
            _check_or_write(KNOWLEDGE_DIR / "website_export.json", web_json, True, drifts)
        else:
            drifts.append("Missing derived file: devserver/my_app/knowledge/use_reports.json")

        sys.path.insert(0, str(HANDBUCH_DIR))
        expected_hb_sha = hashlib.sha256(handbuch_md.encode("utf-8")).hexdigest()

        # Verify DOCX carries matching HANDBUCH.md sha256 metadata and all figures
        import build_handbuch_docx as bhdocx
        docx_name = "ATELIER_Handbuch_fuer_Lehrkraefte.docx"
        actual_docx_sha, meta_figs, media_count, meta_cover_media = bhdocx.read_docx_provenance(HANDBUCH_DIR / docx_name)
        if actual_docx_sha != expected_hb_sha:
            drifts.append(
                f"{docx_name} metadata sha256 ({actual_docx_sha}) does not match HANDBUCH.md ({expected_hb_sha})"
            )
        n_cover = len(cover_image_files(bundle["platform"]))
        if not (meta_figs == len(figure_numbers) and meta_cover_media == n_cover
                and media_count == meta_figs + meta_cover_media):
            drifts.append(
                f"{docx_name} images out of sync: word/media={media_count}, metadata figures={meta_figs} "
                f"cover_media={meta_cover_media}, handbook figures={len(figure_numbers)}, cover images={n_cover}"
            )

        # Verify PDF carries matching HANDBUCH.md sha256 metadata
        if not skip_pdf:
            import build_handbuch_pdf as bhpdf
            actual_pdf_sha = bhpdf.read_pdf_ssot_sha256(HANDBUCH_DIR / "ATELIER_Handbuch_fuer_Lehrkraefte.pdf")
            if actual_pdf_sha != expected_hb_sha:
                drifts.append(
                    f"ATELIER_Handbuch_fuer_Lehrkraefte.pdf metadata sha256 ({actual_pdf_sha}) "
                    f"does not match HANDBUCH.md ({expected_hb_sha})"
                )
            import build_kurzanleitung_pdf as bkpdf
            expected_ka_sha = hashlib.sha256(kurzanleitung_md.encode("utf-8")).hexdigest()
            actual_ka_sha = bkpdf.read_pdf_ssot_sha256(HANDBUCH_DIR / "ATELIER_Kurzanleitung.pdf")
            if actual_ka_sha != expected_ka_sha:
                drifts.append(
                    f"ATELIER_Kurzanleitung.pdf metadata sha256 ({actual_ka_sha}) "
                    f"does not match KURZANLEITUNG.md ({expected_ka_sha})"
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
    web_json = render_website_export_json(bundle, counts, ur_payload, figure_numbers, errors)
    if errors:
        for e in errors:
            print(f"website_export error: {e}", file=sys.stderr)
        return 1
    (KNOWLEDGE_DIR / "website_export.json").write_text(web_json, encoding="utf-8")

    subprocess.run([sys.executable, str(HANDBUCH_DIR / "build_handbuch_docx.py")], check=True)

    if not skip_pdf:
        subprocess.run([sys.executable, str(HANDBUCH_DIR / "build_handbuch_pdf.py")], check=True)
        subprocess.run([sys.executable, str(HANDBUCH_DIR / "build_kurzanleitung_pdf.py")], check=True)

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
