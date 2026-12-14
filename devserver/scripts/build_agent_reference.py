#!/usr/bin/env python3
"""Build the agents' platform knowledge from the teachers' handbook.

Since 2026-11-28 (single-source-of-truth consolidation 05cdac12) the
approved teachers' handbook in docs/handbuch_lehrkraefte/ is the one source of
what the platform's surfaces are and how they are operated. This script reads
its sources (quellen/*.md, the order and the place anchors that bau_handbuch.py
also uses, and orte_manifest.json) and writes, deterministically:

  devserver/my_app/knowledge/agent_reference.md
      The knowledge base the lookup_reference tool reads (tool_registry.py).
      One section per part of the handbook, each opened by
      `<!-- section:<id> -->` and a `## <title>` line. Teaching examples and
      reading lists stay out: the teaching scenarios reach the agents from the
      use reports (lookup_scenarios, read_scenario), the literature from the
      knowledge library. The last section (model_roles_and_families) is not
      read from the handbook: it lists the technical roles and model families
      of docs/ssot/models.yaml, rendered from their fields alone.

  devserver/my_app/knowledge/place_descriptions.json
      One entry per place of orte_manifest.json (01-33, with route): what the
      place is for, how its surface is laid out, how it is operated and where
      a newcomer stumbles. Teaching examples, reading lists and the
      "Ästhetische Bildung und Bezugsrahmen" passages stay out. platform_items
      puts this text into the live place context of Help and Together.

It also validates devserver/my_app/knowledge/platform_modules.json, whose
`what` texts are written by hand against the handbook: the schema and the ten
module ids stay, every route exists in the router, no age indication stands in
it, the facts of the handbook listed in MODULE_FACTS are there and the stale
claims in MODULE_STALE are not. Its `_source` list is rewritten from
MODULE_SOURCE.

Usage:
  python3 devserver/scripts/build_agent_reference.py           # write
  python3 devserver/scripts/build_agent_reference.py --check   # fail on drift

--check exits 1 when a written file would change or a validation fails; it
writes nothing.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path
from typing import Dict, List, Optional, Tuple

REPO = Path(__file__).resolve().parents[2]
HANDBOOK = REPO / "docs" / "handbuch_lehrkraefte"
SOURCES = HANDBOOK / "quellen"
MANIFEST = HANDBOOK / "orte_manifest.json"
KNOWLEDGE = REPO / "devserver" / "my_app" / "knowledge"
AGENT_REFERENCE = KNOWLEDGE / "agent_reference.md"
PLACE_DESCRIPTIONS = KNOWLEDGE / "place_descriptions.json"
PLATFORM_MODULES = KNOWLEDGE / "platform_modules.json"
ROUTER = REPO / "public" / "ai4artsed-frontend" / "src" / "router" / "index.ts"
USE_REPORTS = KNOWLEDGE / "use_reports.json"
# The models layer of the Single Source of Truth. Its section in agent_reference.md is
# rendered from the YAML fields alone (role labels and procedures, family titles,
# makers, modalities, licences), not read from the handbook.
MODELS_SOURCE = "docs/ssot/models.yaml"
MODELS_YAML = REPO / MODELS_SOURCE

# Headings whose whole subtree stays out of both outputs.
EXCLUDED_ALWAYS = re.compile(
    r"^(?:[\d.]+\s+)?(?:Unterrichtsbeispiele|Beispiele für den Unterricht|Beispiel \d+\b|"
    r"Einstiegsbeispiel\b|Weiterführende Literatur)"
)
# Headings that stay out of the place descriptions only.
EXCLUDED_FROM_PLACES = re.compile(r"^(?:[\d.]+\s+)?Ästhetische Bildung und Bezugsrahmen")
# The teaching-example bullet of a Latent Lab instrument.
EXAMPLE_BULLET = re.compile(r"^- \*\*(?:Gemeinsames )?Unterrichtsbeispiel\b")
INSTRUMENT_BULLET = re.compile(
    r"^- \*\*((?:Worum es geht|Gegenstand und Verfahren|Wichtige Bedienung|Typischer Stolperstein)(?: \([^*]*?\))?):\*\*\s*")
HEADING = re.compile(r"^(#{1,6})\s+(.*\S)\s*$")
PLACE_OPEN = re.compile(r"^<!--\s*place:(\d{2})\s+route:(\S+)\s*-->\s*$")
PLACE_CLOSE = re.compile(r"^<!--\s*/place:(\d{2})\s*-->\s*$")
RULE = re.compile(r"^-{3,}\s*$")
FIGURE_OPEN = re.compile(r"^<!--\s*figure:[a-z0-9_]+\s*-->\s*$")
FIGURE_CLOSE = re.compile(r"^<!--\s*/figure\s*-->\s*$")
AILIT_BOX_OPEN = re.compile(r"^<!--\s*ailit-box\s*-->\s*$")
AILIT_BOX_CLOSE = re.compile(r"^<!--\s*/ailit-box\s*-->\s*$")

# The sections of agent_reference.md: (id, title, source file, heading that
# opens it or None for the whole file, level-or-deeper heading that ends it).
# Ids are the enum of lookup_reference; keep them stable.
SECTIONS: List[Tuple[str, str, str, Optional[str]]] = [
    ("platform_overview", "What ATELIER is about", "00_vorspann.md", "### 1. Warum diese Plattform? – Grundideen und Kernmodule von ATELIER"),
    ("platform_structure", "Structure of the platform: the five work areas", "00_vorspann.md", "### 2. Aufbau der Plattform"),
    ("access_and_courses", "Login, courses, seats and dates", "00_vorspann.md", "#### Anmeldung"),
    ("safety_levels", "Safety levels and pedagogical supervision", "00_vorspann.md", "#### Sicherheitsstufen und pädagogische Begleitung"),
    ("data_retention", "Data retention and AI marking", "00_vorspann.md", "#### Datenaufbewahrung und KI-Kennzeichnung"),
    ("cross_cutting_functions", "Functions across the platform (header, help, favourites, models)", "00_vorspann.md", "### 4. Übergreifende Funktionen"),
    ("together", "Together", "01_kapitel_1_together.md", None),
    ("contesting", "Ideen testen (Contesting)", "02_kapitel_2_ideen_testen.md", None),
    ("flow", "Flow", "03_kapitel_3_flow.md", None),
    ("latent_lab_overview", "Latent Lab: purpose, shared operation and the Overview map", "04_latent_lab_ueberblick.md", None),
    ("latent_lab_cultural_knowledge", "Latent Lab group 1: Cultural Knowledge & Stereotypes", "05_latent_lab_gruppe_1_stereotypes.md", None),
    ("latent_lab_diffusion", "Latent Lab group 2: Diffusion Lab", "06_latent_lab_gruppe_2_diffusion.md", None),
    ("latent_lab_transformers", "Latent Lab group 3: Transformers Lab", "07_latent_lab_gruppe_3_transformers.md", None),
    ("latent_lab_crossmodal", "Latent Lab group 4: Crossmodal Lab", "08_latent_lab_gruppe_4_crossmodal.md", None),
    ("latent_lab_prompt_interception", "Latent Lab group 5: Prompt Interception Lab", "09_latent_lab_gruppe_5_interception.md", None),
    ("latent_lab_lora", "Latent Lab group 6: LoRA Training", "10_latent_lab_gruppe_6_lora_und_literatur.md", None),
    ("canvas_workflow", "Canvas Workflow", "11_kapitel_5_canvas_workflow.md", None),
    ("ailit_matrices", "Overview matrices for the AI literacy framework", "12_anhang_matrizen.md", None),
    ("model_roles_and_families", "Technical roles and model families", MODELS_SOURCE, None),
]

# --- platform_modules.json -------------------------------------------------

MODULE_IDS = ["start", "flow", "cover-band", "compare", "canvas", "latent-lab",
              "flow-logic", "accompaniment", "contesting", "training"]
MODULE_KEYS = {"id", "name", "route", "what", "sub_places", "sub_places_from",
               "sub_place_notes", "research_based", "research_note", "research"}

MODULE_SOURCE = [
    "Routes: public/ai4artsed-frontend/src/router/index.ts",
    "Names: DokumentationModal.vue tab labels (tooltipEn), in header-button order",
    "Places inside a module: sub_places holds what the catalogue does not carry (stages of a run, pages without a catalogue item); sub_places_from names the catalogue parents in devserver/my_app/knowledge/platform_items.json whose items stand inside the module, in catalogue order, named in the conversation language with the English label in brackets where it differs; an item that is itself a parent there (a group of the Latent Lab column) gets a line of its own with the pages inside it, so a module lists its top parent only; sub_place_notes adds a note to one of those items by id.",
    "What each one is: generated deterministically from the machine-readable Single Source of Truth in docs/ssot/ by devserver/scripts/build_from_ssot.py and verified by devserver/scripts/build_agent_reference.py.",
    "Research grounding: KLAERUNG_eingriffsorte_und_einordnung_2026-06-28 (Teil II, nearest neighbours by locus of intervention) and LITERATUR_prior_und_bias_2026-07-03 (prompt-conditioned measurement). doc_ids resolve against devserver/my_app/knowledge/library/research/.",
    "Flow Logic (/latent-lab/overview): the three procedures and where the instruments reach in, checked against gpu_service/services/diffusers_backend.py, stable_audio_backend.py, text_backend.py, devserver/my_app/services/parrot_service.py and training_service.py.",
]

# Facts of the handbook every module text has to carry (case-insensitive).
MODULE_FACTS: Dict[str, List[str]] = {
    "flow": ["active zone", "empty", "no run starts", "green plus"],
    "accompaniment": ["paragraph", "reply → note", "plan → note", "upload", "text",
                      "coordinates", "flippable by long press", "journal"],
    "contesting": ["paragraph at a time", "refuse bare generation commands"],
    "latent-lab": ["overview", "thematic instrument groups"],
    "canvas": ["14 building blocks", "media output", "50 block steps", "all four safety levels"],
}
# Claims the handbook of 2026-11-28 contradicts.
MODULE_STALE: List[str] = [
    "empty zone reads the whole table",
    "upload or camera",
    "camera",
    "advanced mode",
    "trashy_interface_reference",
    "entire current reply",
    "lift out",
    "active circle",
    "aktivkreis",
    "ladekranz",
    "local image model",
    "local image generator",
]
AGE = re.compile(
    r"\b(?:ages?\s+\d|\d+\s*(?:-|–|to|bis)\s*\d+\s*(?:years|jahre)|\d+\s*(?:\+|plus)?\s*(?:years? old|-year-old|jährig|jahre alt)|"
    r"ab\s+\d+\s+jahren|grades?\s+\d|klassen?(?:stufe)?\s+\d|jahrgangsstufe)",
    re.IGNORECASE,
)


# ---------------------------------------------------------------------------
# Reading the handbook
# ---------------------------------------------------------------------------

def _read(name: str) -> List[str]:
    return (SOURCES / name).read_text(encoding="utf-8").splitlines()


def _strip_heading(text: str) -> str:
    """'3.2 Aufbau der Arbeitsfläche …' -> 'Aufbau der Arbeitsfläche …';
    '1. Encoder Fusion' -> 'Encoder Fusion'."""
    return re.sub(r"^(?:[\d.]+\s+|Kapitel \d+ · )", "", text).strip()


def _filter(lines: List[str], places: bool) -> List[str]:
    """Drop excluded heading subtrees, teaching-example bullets with their
    continuation lines, figure blocks, place anchors and horizontal rules.
    AI-Literacy box markers are dropped and the box paragraph loses its
    blockquote prefix, so the reference keeps a plain paragraph."""
    out: List[str] = []
    skip_level: Optional[int] = None
    in_example = False
    in_figure = False
    in_ailit = False
    for line in lines:
        if AILIT_BOX_OPEN.match(line):
            in_ailit = True
            continue
        if AILIT_BOX_CLOSE.match(line):
            in_ailit = False
            continue
        if in_ailit and line.startswith("> "):
            line = line[2:]
        if in_figure:
            if FIGURE_CLOSE.match(line):
                in_figure = False
            continue
        if FIGURE_OPEN.match(line):
            in_figure = True
            continue
        h = HEADING.match(line)
        if h:
            level = len(h.group(1))
            if skip_level is not None and level > skip_level:
                continue
            skip_level = None
            in_example = False
            title = h.group(2)
            if EXCLUDED_ALWAYS.match(title) or (places and EXCLUDED_FROM_PLACES.match(title)):
                skip_level = level
                continue
            out.append(line)
            continue
        if skip_level is not None:
            continue
        if EXAMPLE_BULLET.match(line):
            in_example = True
            continue
        if in_example:
            if line.startswith((" ", "\t")):
                continue
            in_example = False
        if PLACE_OPEN.match(line) or PLACE_CLOSE.match(line) or RULE.match(line):
            continue
        out.append(line)
    if in_figure:
        raise SystemExit("unclosed <!-- figure:... --> block in a handbook source")
    if in_ailit:
        raise SystemExit("unclosed <!-- ailit-box --> block in a handbook source")
    return _tidy(out)


def _tidy(lines: List[str]) -> List[str]:
    """Collapse runs of blank lines, trim blank lines at both ends."""
    out: List[str] = []
    for line in lines:
        line = line.rstrip()
        if not line and (not out or not out[-1]):
            continue
        out.append(line)
    while out and not out[-1]:
        out.pop()
    return out


def _slice(lines: List[str], opener: Optional[str]) -> List[str]:
    """The lines from `opener` to the next heading of the same or a higher
    level; the whole file when opener is None."""
    if opener is None:
        return lines
    level = len(opener.split(" ", 1)[0])
    start = None
    for i, line in enumerate(lines):
        if start is None:
            if line.strip() == opener:
                start = i
            continue
        h = HEADING.match(line)
        if h and len(h.group(1)) <= level:
            # "Anmeldung" opens the access section and runs on through
            # "Kurse, Plätze und Termine", which is a sibling: the access
            # section takes both.
            if opener == "#### Anmeldung" and h.group(2).startswith("Kurse, Plätze und Termine"):
                continue
            return lines[start:i]
    if start is None:
        raise SystemExit(f"heading not found in the handbook: {opener!r}")
    return lines[start:]


def _cell(text: str) -> str:
    return " ".join(str(text).split()).replace("|", "\\|")


def _model_section_lines() -> List[str]:
    """The technical roles (German label and procedure) and the model families
    (German title, maker, modality, licence), straight from docs/ssot/models.yaml."""
    import yaml
    models = yaml.safe_load(MODELS_YAML.read_text(encoding="utf-8"))
    lines = [f"### Technical roles ({len(models['roles'])})", ""]
    for rid, role in models["roles"].items():
        lines.append(f"- **{_cell(role['label']['de'])}** (`{rid}`): {_cell(role['what_happens']['de'])}")
    lines += ["", f"### Model families ({len(models['families'])})", "",
              "| family_id | title | maker | modality | license |", "|---|---|---|---|---|"]
    for fid, fam in models["families"].items():
        lines.append(f"| `{fid}` | {_cell(fam['title']['de'])} | {_cell(fam['maker'])} | "
                     f"{_cell(fam['modality'])} | {_cell(fam['training_and_consent']['license'])} |")
    return lines


def build_reference() -> str:
    head = [
        "# ATELIER platform knowledge for the agents",
        "",
        "<!-- Generated by devserver/scripts/build_agent_reference.py from the approved",
        "     teachers' handbook docs/handbuch_lehrkraefte/quellen/*.md. Do not edit by hand:",
        "     change the handbook and rebuild. -->",
        "",
        "The handbook is written in German for teachers. Answer in the language of the",
        "conversation and name controls the way the visitor's screen names them.",
        "Teaching examples and reading lists are not part of this file: teaching scenarios",
        "come from the use reports (lookup_scenarios, read_scenario), literature from the",
        "knowledge library.",
    ]
    parts = ["\n".join(head)]
    for sid, title, source, opener in SECTIONS:
        if source == MODELS_SOURCE:
            parts.append(f"<!-- section:{sid} -->\n## {title}\n\n*Source: {source}*\n\n"
                         + "\n".join(_model_section_lines()))
            continue
        body = _filter(_slice(_read(source), opener), places=False)
        if not body:
            raise SystemExit(f"section {sid} came out empty")
        parts.append(f"<!-- section:{sid} -->\n## {title}\n\n*Source: quellen/{source}*\n\n"
                     + "\n".join(body))
    return "\n\n".join(parts) + "\n"


# ---------------------------------------------------------------------------
# Place descriptions
# ---------------------------------------------------------------------------

def _group_of(lines: List[str], start: int) -> str:
    """The Latent Lab group heading ('Gruppe 2: Diffusion Lab') above line
    `start`, or ''."""
    for line in reversed(lines[:start]):
        h = HEADING.match(line)
        if h and len(h.group(1)) == 3:
            m = re.match(r"^[\d.]+\s+Gruppe \d+\s*[·:]\s*(.+)$", h.group(2))
            return m.group(1).strip() if m else ""
    return ""


def _place_sections(body: List[str]) -> List[dict]:
    """A place's text split into sections. A Latent Lab instrument consists
    of the three bullets 'Worum es geht', 'Wichtige Bedienung', 'Typischer
    Stolperstein' (with their continuation lines); a chapter of its ### and
    #### subsections."""
    sections: List[dict] = []
    if any(INSTRUMENT_BULLET.match(line) for line in body):
        current = None
        for line in body:
            m = INSTRUMENT_BULLET.match(line)
            if m:
                current = {"heading": m.group(1), "lines": [line[m.end():]]}
                sections.append(current)
            elif current is not None and line.startswith((" ", "\t")):
                current["lines"].append(line.strip())
            elif HEADING.match(line):
                current = None
            elif line.strip() and current is not None:
                current["lines"].append(line)
                current = None
    else:
        current = None
        for line in body:
            h = HEADING.match(line)
            if h:
                if len(h.group(1)) <= 2:
                    current = None
                    continue
                current = {"heading": _strip_heading(h.group(2)), "lines": []}
                sections.append(current)
            elif current is not None:
                current["lines"].append(line)
            elif line.strip():
                current = {"heading": "", "lines": [line]}
                sections.append(current)
    out = []
    for s in sections:
        text = "\n".join(_tidy(s["lines"])).strip()
        if text:
            out.append({"heading": s["heading"], "text": text})
    return out


def _report_routes() -> dict:
    """number -> route of the use reports (knowledge/use_reports.json). Help
    joins a place description to its use report by route
    (platform_items.use_report_block), so the two have to name the same
    address. A route that merely matches `/latent-lab/:instrument?` is not
    enough: on 2026-11-28 seven anchors named addresses the Latent Lab does
    not have (`/latent-lab/coref-bias` for `/latent-lab/coreference-test`)."""
    data = json.loads(USE_REPORTS.read_text(encoding="utf-8"))
    return {str(r["number"]).lstrip("0"): r["route"] for r in data.get("instruments") or []}


def build_places() -> dict:
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    report_routes = _report_routes()
    places = []
    for entry in manifest["places"]:
        number, route = entry["number"], entry["route"]
        expected = report_routes.get(str(number).lstrip("0"))
        if expected != route:
            raise SystemExit(f"place {number}: route {route} != use report route {expected}")
        source = entry["source_file"]
        lines = (HANDBOOK / source).read_text(encoding="utf-8").splitlines()
        start = end = None
        for i, line in enumerate(lines):
            m = PLACE_OPEN.match(line)
            if m and m.group(1) == number:
                if m.group(2) != route:
                    raise SystemExit(f"place {number}: anchor route {m.group(2)} != manifest {route}")
                start = i
            m = PLACE_CLOSE.match(line)
            if m and m.group(1) == number and start is not None:
                end = i
                break
        if start is None or end is None:
            raise SystemExit(f"place {number} ({route}): anchor not found in {source}")
        body = _filter(lines[start + 1:end], places=True)
        sections = _place_sections(body)
        if not sections:
            raise SystemExit(f"place {number} ({route}): description came out empty")
        title = _strip_heading(re.sub(r"\s*\*\(.*?\)\*\s*$", "", entry["heading"]))
        text = "\n\n".join((f"{s['heading']}:\n{s['text']}" if s["heading"] else s["text"])
                           for s in sections)
        places.append({
            "number": number,
            "route": route,
            "title": title,
            "heading": entry["heading"],
            "group": _group_of(lines, start),
            "source_file": source,
            "sections": sections,
            "text": text,
        })
    return {
        "_source": (
            "Generated by devserver/scripts/build_agent_reference.py from the approved "
            "teachers' handbook (docs/handbuch_lehrkraefte/quellen/*.md, places from "
            "orte_manifest.json). Teaching examples, reading lists and the passages on "
            "aesthetic education are left out. Do not edit by hand."
        ),
        "handbook_version": manifest.get("version"),
        "language": "de",
        "places": places,
    }


# ---------------------------------------------------------------------------
# platform_modules.json
# ---------------------------------------------------------------------------

def _route_matchers() -> List[re.Pattern]:
    """Every declared router path as a pattern a concrete address matches:
    `:name?` swallows its segment and the slash before it, `:name` requires
    one (the same reading as test_resona_platform_modules._matcher)."""
    text = ROUTER.read_text(encoding="utf-8")
    out = []
    for path in sorted(set(re.findall(r"path:\s*'([^']+)'", text))):
        if not path.startswith("/"):
            continue
        pattern = ""
        for seg in path.split("/")[1:]:
            if seg.startswith(":"):
                pattern += "(?:/[^/]+)?" if seg.endswith("?") else "/[^/]+"
            else:
                pattern += "/" + re.escape(seg)
        out.append(re.compile("^" + (pattern or "/") + "$"))
    return out


def validate_modules(data: dict) -> List[str]:
    errors: List[str] = []
    if set(data) != {"_source", "modules"}:
        errors.append(f"top-level keys {sorted(data)} != ['_source', 'modules']")
    modules = data.get("modules") or []
    ids = [m.get("id") for m in modules]
    if ids != MODULE_IDS:
        errors.append(f"module ids {ids} != {MODULE_IDS}")
    matchers = _route_matchers()
    for m in modules:
        mid = m.get("id")
        extra = set(m) - MODULE_KEYS
        if extra:
            errors.append(f"{mid}: unknown keys {sorted(extra)}")
        for key in ("name", "route", "what"):
            if not isinstance(m.get(key), str) or not m[key].strip():
                errors.append(f"{mid}: {key} missing")
        if not any(p.match(m.get("route") or "") for p in matchers):
            errors.append(f"{mid}: route {m.get('route')} not in the router")
        blob = json.dumps(m, ensure_ascii=False)
        low = blob.lower()
        for fact in MODULE_FACTS.get(mid, []):
            if fact.lower() not in (m.get("what") or "").lower():
                errors.append(f"{mid}: the handbook's fact {fact!r} is missing from `what`")
        for stale in MODULE_STALE:
            if stale in low:
                errors.append(f"{mid}: stale claim {stale!r}")
        hit = AGE.search(blob)
        if hit:
            errors.append(f"{mid}: age indication {hit.group(0)!r}")
    return errors


def build_modules() -> Tuple[str, List[str]]:
    data = json.loads(PLATFORM_MODULES.read_text(encoding="utf-8"))
    data["_source"] = list(MODULE_SOURCE)
    errors = validate_modules(data)
    return json.dumps(data, indent=2, ensure_ascii=False) + "\n", errors


# ---------------------------------------------------------------------------

def _write(path: Path, content: str) -> None:
    """Write only when the content changed; refuse when the file changed
    between the read at start and this write (several sessions share the
    checkout)."""
    current = path.read_text(encoding="utf-8") if path.exists() else None
    if current == content:
        return
    stamp = path.stat().st_mtime_ns if path.exists() else None
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(content, encoding="utf-8")
    now = path.stat().st_mtime_ns if path.exists() else None
    if now != stamp:
        tmp.unlink()
        raise SystemExit(f"{path} changed during the build; nothing written")
    os.replace(tmp, path)
    print(f"wrote {path.relative_to(REPO)}")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n", 1)[0])
    ap.add_argument("--check", action="store_true",
                    help="fail when a file would change or a validation fails; write nothing")
    args = ap.parse_args()

    reference = build_reference()
    places = json.dumps(build_places(), indent=2, ensure_ascii=False) + "\n"
    modules, errors = build_modules()
    outputs = [(AGENT_REFERENCE, reference), (PLACE_DESCRIPTIONS, places), (PLATFORM_MODULES, modules)]

    for e in errors:
        print(f"ERROR platform_modules.json: {e}", file=sys.stderr)
    if args.check:
        stale = [p for p, c in outputs
                 if not p.exists() or p.read_text(encoding="utf-8") != c]
        for p in stale:
            print(f"DRIFT: {p.relative_to(REPO)} differs from the handbook build", file=sys.stderr)
        if errors or stale:
            return 1
        n = len(json.loads(places)["places"])
        print(f"OK: agent_reference.md ({len(SECTIONS)} sections), place_descriptions.json "
              f"({n} places) and platform_modules.json ({len(MODULE_IDS)} modules) match the handbook.")
        return 0
    if errors:
        return 1
    for path, content in outputs:
        _write(path, content)
    return 0


if __name__ == "__main__":
    sys.exit(main())
