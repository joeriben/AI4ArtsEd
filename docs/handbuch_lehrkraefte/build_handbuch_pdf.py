#!/usr/bin/env python3
"""Build ATELIER_Handbuch_fuer_Lehrkraefte.pdf deterministically from HANDBUCH.md + docs/ssot/.

Uses WeasyPrint + Python-Markdown natively on Fedora (venv/bin/python) with automatic
Playwright + Pandoc fallback on macOS, embeds `ssot_sha256:<hex>` into PDF `/Keywords`
metadata for fast `--check` verification, and enforces zero age prescriptions and the
5 % AI-Literacy ceiling across the main body and overall document.

Blatt 1 (Deckblatt) is built from `handbook_header` and `handbook_header.cover` in
docs/ssot/platform.yaml with the images under docs/handbuch_lehrkraefte/deckblatt/;
Blatt 2 carries the Inhaltsverzeichnis, Teil I starts on Blatt 3.
"""
from __future__ import annotations

import hashlib
import html
import io
import json
import re
import subprocess
import sys
from pathlib import Path

import pypdf
import yaml

HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parent.parent
SSOT_DIR = REPO_ROOT / "docs/ssot"
HANDBUCH_MD = HERE / "HANDBUCH.md"
USE_REPORTS_JSON = REPO_ROOT / "devserver/my_app/knowledge/use_reports.json"
PDF_OUT = HERE / "ATELIER_Handbuch_fuer_Lehrkraefte.pdf"

AGE_RE = re.compile(
    r"\b(?:Jahrgangsstufe\w*|Klassenstufe\w*|Altersstufe\w*|Altersgruppe\w*|"
    r"ab\s+Klasse\s*\d+|Klasse\s*\d+|ab\s+(?:etwa\s+)?\d+\s*Jahren|"
    r"\d+\s*(?:bis|[-–])\s*\d+\s*Jahre\w*|Sekundarstufe\s*[I12V]+|Primarstufe)\b",
    re.I,
)
AILIT_RE = re.compile(
    r"ai[- ]literacy|ailit|65cd27d4|(?:engage|create|manage|shape)\s*[1-7]",
    re.I,
)


def compute_handbuch_sha256() -> str:
    return hashlib.sha256(HANDBUCH_MD.read_bytes()).hexdigest()


def read_pdf_ssot_sha256(pdf_path: Path) -> str | None:
    if not pdf_path.exists() or pdf_path.stat().st_size == 0:
        return None
    try:
        reader = pypdf.PdfReader(str(pdf_path))
        kw = (reader.metadata or {}).get("/Keywords") or ""
        m = re.search(r"ssot_sha256:([0-9a-f]{64})", str(kw))
        return m.group(1) if m else None
    except Exception:
        return None


FRONT_PAGES = 2  # Blatt 1 Deckblatt, Blatt 2 Inhaltsverzeichnis
PX_PER_MM = 96.0 / 25.4
COVER_TEXT_W_MM = 176.0
COVER_FUNDING_LOGO_H_MM = 23.2
COVER_STRONG_RE = re.compile(r"\*\*(.+?)\*\*")
COVER_EM_RE = re.compile(r"(?<!\*)\*(?!\*)(.+?)(?<!\*)\*(?!\*)")
COVER_LOGO_COLUMNS = (
    # (footer logo ids, column width share, alignment)
    (("unesco_chair",), "20%", "left"),
    (("fau",), "27%", "center"),
    (("kubimeta",), "21%", "center"),
    (("ai4artsed", "ucdcae_ai_lab"), "32%", "right"),
)


def _cover_inline_html(text: str) -> str:
    """Escape text and render `code` as sans-serif <strong>, **…** as <strong>, *…* as <em>."""
    parts = CODE_SPAN_RE.split(text)
    out = []
    for i, part in enumerate(parts):
        if i % 2:
            out.append(f'<strong class="cover-code">{html.escape(part)}</strong>')
        else:
            seg = html.escape(part)
            seg = COVER_STRONG_RE.sub(r"<strong>\1</strong>", seg)
            seg = COVER_EM_RE.sub(r"<em>\1</em>", seg)
            out.append(seg)
    return "".join(out)


def _strip_badge_prefix(text: str, badge: str) -> str:
    """Drop the leading `<badge>: ` from the version notice; the badge above carries it."""
    prefix = f"{badge}: "
    return text[len(prefix):] if text.lower().startswith(prefix.lower()) else text


def _cover_img(rel_file: str, alt: str, *, width_mm: float | None = None, height_mm: float | None = None,
               cls: str = "") -> str:
    """<img> with exact mm dimensions computed from the image's pixel size."""
    from PIL import Image
    img_path = HERE / rel_file
    if not img_path.is_file() or img_path.stat().st_size == 0:
        raise FileNotFoundError(f"cover image missing or empty: {img_path}")
    with Image.open(img_path) as im:
        w_px, h_px = im.size
    if width_mm is not None:
        w_mm, h_mm = width_mm, width_mm * h_px / w_px
    else:
        w_mm, h_mm = height_mm * w_px / h_px, height_mm
    cls_attr = f' class="{cls}"' if cls else ""
    return (
        f'<img{cls_attr} src="{img_path.as_uri()}" alt="{html.escape(alt, quote=True)}" '
        f'style="width:{w_mm:.2f}mm; height:{h_mm:.2f}mm;">'
    )


def build_cover_html(hdr: dict) -> str:
    """Blatt 1 (Deckblatt) from handbook_header + handbook_header.cover."""
    cov = hdr["cover"]
    esc = html.escape
    affiliations = "".join(f'<div class="cover-affil">{esc(a)}</div>' for a in cov["author_affiliation_lines_de"])
    notice = _strip_badge_prefix(hdr["version_notice"]["de"], cov["version_ai_badge_de"])

    w_px = COVER_TEXT_W_MM * PX_PER_MM
    h_px = 3.2 * PX_PER_MM
    cy = h_px / 2
    connector = (
        f'<svg class="cover-connector" xmlns="http://www.w3.org/2000/svg" '
        f'viewBox="0 0 {w_px:.2f} {h_px:.2f}" preserveAspectRatio="none">'
        f'<line x1="9" y1="{cy:.2f}" x2="{w_px - 9:.2f}" y2="{cy:.2f}" stroke="#3a4f90" stroke-width="1.1" '
        f'stroke-dasharray="0.1 4.2" stroke-linecap="round"/>'
        f'<circle cx="3.2" cy="{cy:.2f}" r="2.8" fill="#ab4a8d"/>'
        f'<circle cx="{w_px - 3.2:.2f}" cy="{cy:.2f}" r="2.8" fill="#3a4f90"/>'
        f"</svg>"
    )

    logos = {lg["id"]: lg for lg in cov["footer_logos"]}
    placed = 0
    logo_cells = []
    for ids, share, align in COVER_LOGO_COLUMNS:
        imgs = []
        for lid in ids:
            lg = logos[lid]
            cls = "cover-logo cover-logo-mark" if lid == "ai4artsed" else "cover-logo"
            imgs.append(_cover_img(lg["file"], lg["alt_de"], height_mm=float(lg["height_mm"]), cls=cls))
            placed += 1
        logo_cells.append(f'<td style="width:{share}; text-align:{align};">{"".join(imgs)}</td>')
    if placed != len(cov["footer_logos"]):
        raise ValueError(f"cover logo row places {placed} of {len(cov['footer_logos'])} footer logos")

    return f"""
<div class="cover-page">
  <div class="cover-head">{_cover_img(cov["poster_header_image"], cov["poster_header_alt_de"], width_mm=COVER_TEXT_W_MM)}</div>
  <div class="cover-kicker">{esc(cov["edition_kicker_de"])}</div>
  <h1 class="cover-title">{esc(cov["main_title_de"])}</h1>
  <div class="cover-doc-subtitle">{esc(cov["doc_subtitle_de"])}</div>
  <div class="poster-sticker-indigo">{esc(cov["acronym_banner_en"])}</div>
  <div class="cover-claim">{esc(cov["platform_claim_de"])}</div>
  {connector}
  <div class="cover-block cover-author">
    <div class="cover-rubric">{esc(cov["author_rubric_de"])}</div>
    <div class="cover-author-name">{esc(cov["author_name"])}</div>
    {affiliations}
  </div>
  <div class="cover-block cover-context">
    <div class="cover-rubric">{esc(cov["project_context_rubric_de"])}</div>
    <div class="cover-body">{_cover_inline_html(cov["project_context"]["de"])}</div>
  </div>
  <div class="cover-version">
    <div class="cover-version-head"><span class="cover-version-rubric">{esc(cov["version_rubric_de"])}</span><span class="cover-badge">{esc(cov["version_ai_badge_de"])}</span></div>
    <div class="cover-body">{_cover_inline_html(notice)}</div>
  </div>
  <table class="cover-funding">
    <colgroup><col style="width:111mm;"><col style="width:65mm;"></colgroup>
    <tr>
      <td class="cover-funding-text">
        <div class="cover-rubric">{esc(cov["funding_rubric_de"])}</div>
        <div class="cover-body">{_cover_inline_html(cov["funding_notice"]["de"])}</div>
      </td>
      <td class="cover-funding-logo">{_cover_img(cov["funding_logo"]["file"], cov["funding_logo"]["alt_de"], height_mm=COVER_FUNDING_LOGO_H_MM)}</td>
    </tr>
  </table>
  <table class="cover-logos-table"><tr>{"".join(logo_cells)}</tr></table>
</div>
"""


def _heat_style(a: int, b: int) -> str:
    if a == 0 and b == 0:
        return "background:#ffffff;color:#b8b4ab;"
    t = min(1.0, (a + 0.5 * b) / 14.0)
    r = round(243 - t * (243 - 42))
    g = round(246 - t * (246 - 92))
    bl = round(250 - t * (250 - 138))
    fg = "#ffffff" if t > 0.55 else "#1a2a38"
    return f"background:rgb({r},{g},{bl});color:{fg};"


def build_annex_html(platform_doc: dict, places_by_num: dict[str, dict], scenarios_by_num: dict[str, dict]) -> str:
    n_reports = len(scenarios_by_num)
    n_scens = sum(len(s["scenarios"]) for s in scenarios_by_num.values())
    n_hb = sum(
        1 for s in scenarios_by_num.values() for sc in s["scenarios"]
        if sc["in_handbook"] and sc["handbook_kind"] != "paired_reference"
    )
    counts_n = {
        "places": str(n_reports),
        "scenarios": str(n_scens),
        "handbook_examples": str(n_hb),
    }
    apx = platform_doc["appendix_texts_de"]
    intro_html = apx["intro_pdf_html_de"]
    for k, v in counts_n.items():
        intro_html = intro_html.replace(f"{{{{count:{k}}}}}", v)

    levels = ["Basic", "Intermediate", "Advanced"]
    lvl_letter = {"Basic": "B", "Intermediate": "I", "Advanced": "A"}
    comp_codes = [c["code"] for dom in platform_doc["competence_domains_de"] for c in dom["competences"]]

    m1 = {c: {lv: [0, 0] for lv in levels} for c in comp_codes}
    for sdoc in scenarios_by_num.values():
        for e in sdoc["ailit_mapping"]["direct_a"]:
            m1[e["competence"]][e["level"]][0] += 1
        for e in sdoc["ailit_mapping"]["adapted_b"]:
            m1[e["competence"]][e["level"]][1] += 1
    beyond_cnt = sum(1 for sdoc in scenarios_by_num.values() if sdoc["ailit_mapping"].get("beyond_framework_en"))

    m1_rows = []
    for dom in platform_doc["competence_domains_de"]:
        m1_rows.append(f'<tr class="dom-row"><td colspan="6">{html.escape(dom["heading_pdf_de"])}</td></tr>')
        for comp in dom["competences"]:
            code = comp["code"]
            desc = comp["description_de"]
            cells = []
            tot_a = tot_b = 0
            for lv in levels:
                a, b = m1[code][lv]
                tot_a += a
                tot_b += b
                st = _heat_style(a, b)
                if a == 0 and b == 0:
                    txt = "·"
                elif a > 0 and b > 0:
                    txt = f'<strong>{a}</strong> <span class="b-sup">+{b}</span>'
                elif a > 0:
                    txt = f"<strong>{a}</strong>"
                else:
                    txt = f'<span class="b-only">+{b}</span>'
                cells.append(f'<td class="m1-cell" style="{st}">{txt}</td>')
            tot_txt = f"<strong>{tot_a}</strong>" + (f' <span class="b-tot">+{tot_b}</span>' if tot_b else "")
            m1_rows.append(
                f"<tr>"
                f'<td class="m1-code">{html.escape(code)}</td>'
                f'<td class="m1-desc">{html.escape(desc)}</td>'
                f'{"".join(cells)}'
                f'<td class="m1-tot">{tot_txt}</td>'
                f"</tr>"
            )

    col_tot = []
    grand_a = grand_b = 0
    for lv in levels:
        ca = sum(m1[c][lv][0] for c in comp_codes)
        cb = sum(m1[c][lv][1] for c in comp_codes)
        grand_a += ca
        grand_b += cb
        col_tot.append(f'<td class="m1-sum"><strong>{ca}</strong> <span class="b-tot">+{cb}</span></td>')
    m1_rows.append(
        f'<tr class="sum-row"><td colspan="2">Summe aller Zuordnungseinträge über {n_reports} Berichte</td>'
        f'{"".join(col_tot)}<td class="m1-sum"><strong>{grand_a}</strong> <span class="b-tot">+{grand_b}</span></td></tr>'
    )
    m1_rows.append(f'<tr class="dom-row"><td colspan="6">{html.escape(apx["beyond_domain_pdf_de"])}</td></tr>')
    m1_rows.append(
        f'<tr class="beyond-row"><td class="m1-code">Darüber</td>'
        f'<td class="m1-desc">{html.escape(apx["beyond_desc_de"])}</td>'
        f'<td colspan="3" class="m1-beyond-note">{beyond_cnt} von {n_reports} Nutzungsberichten dokumentieren Beiträge jenseits des Rahmens</td>'
        f'<td class="m1-tot"><strong>{beyond_cnt}/{n_reports}</strong></td></tr>'
    )

    head_cols = []
    for c in comp_codes:
        short = c.replace("Engage ", "E").replace("Create ", "C").replace("Manage ", "M").replace("Shape ", "S")
        head_cols.append(f'<th class="rot"><div class="rot-box"><span>{short} · {c}</span></div></th>')
    head_cols.append('<th class="rot"><div class="rot-box"><span>Darüber</span></div></th>')

    m2_rows = []
    for num in sorted(places_by_num.keys()):
        label = places_by_num[num]["matrix_label_de"]
        sdoc = scenarios_by_num[num]
        by_c: dict[str, list[tuple[str, str]]] = {c: [] for c in comp_codes}
        for e in sdoc["ailit_mapping"]["direct_a"]:
            by_c[e["competence"]].append(("a", lvl_letter[e["level"]]))
        for e in sdoc["ailit_mapping"]["adapted_b"]:
            by_c[e["competence"]].append(("b", lvl_letter[e["level"]]))
        order_lv = {"B": 0, "I": 1, "A": 2}
        tds = []
        for c in comp_codes:
            items = sorted(by_c[c], key=lambda x: (order_lv[x[1]], 0 if x[0] == "a" else 1))
            if not items:
                tds.append('<td class="m2-empty">·</td>')
            else:
                has_a = any(k == "a" for k, _ in items)
                bg = "#eaf1f7" if has_a else "#fbf2ea"
                parts = []
                seen = set()
                for k, lv in items:
                    if (k, lv) in seen:
                        continue
                    seen.add((k, lv))
                    if k == "a":
                        parts.append(f'<span class="st-a">{lv}</span>')
                    else:
                        has_same_a = ("a", lv) in seen
                        parts.append(f'<span class="st-b">{"/" + lv.lower() if has_same_a else lv}</span>')
                tds.append(f'<td class="m2-hit" style="background:{bg};">{"".join(parts)}</td>')
        if sdoc["ailit_mapping"].get("beyond_framework_en"):
            tds.append('<td class="m2-beyond">•</td>')
        else:
            tds.append('<td class="m2-empty">·</td>')
        m2_rows.append(f'<tr><td class="m2-place">{html.escape(label)}</td>{"".join(tds)}</tr>')

    return f"""
<div class="annex-page-1">
  <h2 id="sec-anhang">{html.escape(apx["heading_de"])}</h2>
  <p class="annex-intro">{intro_html}</p>
  <h3 id="sec-anhang-m1" class="annex-h3">{html.escape(apx["matrix1_heading_de"])}</h3>
  <table class="m1-table">
    <thead>
      <tr>
        <th style="width:12%;">Kürzel</th>
        <th style="width:46%;">Kompetenzbeschreibung (Arbeitsübersetzung)</th>
        <th style="width:10%;text-align:center;">Basic</th>
        <th style="width:11%;text-align:center;">Interm.</th>
        <th style="width:10%;text-align:center;">Adv.</th>
        <th style="width:11%;text-align:center;">Gesamt</th>
      </tr>
    </thead>
    <tbody>
      {''.join(m1_rows)}
    </tbody>
  </table>
</div>
<div class="annex-page-2">
  <h3 id="sec-anhang-m2" class="annex-h3" style="margin-top:0;">{html.escape(apx["matrix2_heading_de"])}</h3>
  <table class="m2-table">
    <thead>
      <tr>
        <th class="m2-place-th">Arbeitsbereich / Instrument</th>
        {''.join(head_cols)}
      </tr>
    </thead>
    <tbody>
      {''.join(m2_rows)}
    </tbody>
  </table>
  <p class="m2-legend">{apx["matrix2_legend_pdf_html_de"]}</p>
</div>
"""


FIGURE_MD_RE = re.compile(
    r"^!\[(?P<alt>[^\]\n]*)\]\((?P<file>abbildungen/[A-Za-z0-9_.-]+)\)\n\n"
    r"\*\*Abb\. (?P<ch>[IVX]+|\d+)\.(?P<seq>\d+) · (?P<label>[^\n]+?):\*\* \*(?P<caption>[^\n]+)\*(?=\n|$)",
    re.M,
)
CODE_SPAN_RE = re.compile(r"`([^`\n]+)`")
AILIT_BOX_MD_RE = re.compile(r"<!-- ailit-box -->\n>\s*(?P<body>[^\n]+)\n<!-- /ailit-box -->")
AILIT_BOX_COUNT = 11  # Vorspann, chapters 1, 2, 3 and 5, Latent Lab groups 1 to 6


def _inline_code_html(text: str) -> str:
    """Escape a caption for HTML and render its backtick spans as <code>."""
    parts = CODE_SPAN_RE.split(text)
    return "".join(
        f"<code>{html.escape(part)}</code>" if i % 2 else html.escape(part)
        for i, part in enumerate(parts)
    )


def figures_to_html(md_body: str) -> str:
    """Turn the figure blocks of HANDBUCH.md (image line plus 'Abb. X.Y' caption
    line) into <figure> elements whose image points at the file next to this script."""

    def _sub(m: re.Match) -> str:
        img_path = HERE / m.group("file")
        if not img_path.is_file():
            raise FileNotFoundError(f"figure image missing: {img_path}")
        number = f"{m.group('ch')}.{m.group('seq')}"
        return (
            f'<figure id="fig-{m.group("ch")}-{m.group("seq")}" class="hb-fig">'
            f'<img src="{img_path.as_uri()}" alt="{html.escape(m.group("alt"), quote=True)}">'
            f"<figcaption><strong>Abb. {number} · {_inline_code_html(m.group('label'))}:</strong> "
            f"{_inline_code_html(m.group('caption'))}</figcaption></figure>"
        )

    return FIGURE_MD_RE.sub(_sub, md_body)


def ailit_boxes_to_html(md_body: str) -> str:
    """Turn every AI-Literacy box of HANDBUCH.md into a styled <div class="ailit-box">."""

    def _sub(m: re.Match) -> str:
        inner = markdown_to_html_body(m.group("body")).strip()
        assert inner.startswith("<p>") and inner.endswith("</p>"), f"AI-Literacy box is not one paragraph: {inner[:80]}"
        return f'<div class="ailit-box">{inner}</div>'

    out, count = AILIT_BOX_MD_RE.subn(_sub, md_body)
    assert count == AILIT_BOX_COUNT, f"expected {AILIT_BOX_COUNT} AI-Literacy boxes, found {count}"
    assert "<!-- ailit-box -->" not in out, "AI-Literacy box marker left unrendered"
    return out


def markdown_to_html_body(md_body: str) -> str:
    try:
        import markdown as py_md
        return py_md.markdown(md_body, extensions=["extra", "sane_lists"])
    except ImportError:
        proc = subprocess.run(
            ["pandoc", "-f", "markdown-smart", "-t", "html5", "--no-highlight"],
            input=md_body, text=True, capture_output=True, check=True,
        )
        return proc.stdout


def build_pdf() -> dict:
    platform_doc = yaml.safe_load((SSOT_DIR / "platform.yaml").read_text("utf-8"))
    places_by_num = {}
    for pf in sorted((SSOT_DIR / "places").glob("*.yaml")):
        pdata = yaml.safe_load(pf.read_text("utf-8"))
        places_by_num[pdata["number"]] = pdata
    scenarios_by_num = {}
    for sf in sorted((SSOT_DIR / "scenarios").glob("*.yaml")):
        sdata = yaml.safe_load(sf.read_text("utf-8"))
        scenarios_by_num[sdata["place_number"]] = sdata

    full_md = HANDBUCH_MD.read_text("utf-8")
    hb_sha = compute_handbuch_sha256()

    main_md = full_md.split("\n## Anhang · Übersichtsmatrizen")[0]
    first_h2 = main_md.find("\n## Teil I")
    body_md = main_md[first_h2 + 1:]

    raw_html = markdown_to_html_body(ailit_boxes_to_html(figures_to_html(body_md)))

    toc_entries: list[tuple[str, str, str]] = []
    sec_idx = 0

    def add_id(match: re.Match) -> str:
        nonlocal sec_idx
        tag = match.group(1)
        inner = match.group(2)
        clean = re.sub(r"<[^>]+>", "", inner)
        clean = html.unescape(clean).strip()
        sec_idx += 1
        sid = f"sec-{sec_idx:02d}"
        toc_entries.append((tag, sid, clean))
        return f'<{tag} id="{sid}">{inner}</{tag}>'

    body_with_ids = re.sub(r"<(h[23])>(.*?)</\1>", add_id, raw_html, flags=re.S)
    apx = platform_doc["appendix_texts_de"]
    toc_entries.append(("h2", "sec-anhang", apx["heading_de"]))
    toc_entries.append(("h3", "sec-anhang-m1", apx["matrix1_heading_de"]))
    toc_entries.append(("h3", "sec-anhang-m2", apx["matrix2_heading_de"]))

    annex_html = build_annex_html(platform_doc, places_by_num, scenarios_by_num)
    hdr = platform_doc["handbook_header"]
    cover_html = build_cover_html(hdr)

    toc_rows = []
    for tag, sid, title in toc_entries:
        cls = "toc-h2" if tag == "h2" else "toc-h3"
        toc_rows.append(
            f'<div class="toc-row {cls}">'
            f'<a class="toc-link" href="#{sid}">'
            f'<span class="toc-title">{html.escape(title)}</span>'
            f'<span class="toc-dots"></span>'
            f'<span class="toc-page" data-target="{sid}"></span>'
            f"</a></div>"
        )
    toc_block = (
        '<div class="toc-box">'
        '<div class="toc-heading">Inhaltsverzeichnis</div>'
        + "\n".join(toc_rows)
        + "</div>"
    )

    css = f"""
@page {{
  size: A4;
  margin: 19mm 17mm 19mm 17mm;
  @top-left {{
    content: "{hdr['running_header_left_de']}";
    font-family: "Inter", "Liberation Sans", "Helvetica Neue", Arial, sans-serif;
    font-size: 6.8pt;
    color: #64748b;
    vertical-align: bottom;
    padding-bottom: 3mm;
    white-space: nowrap;
  }}
  @top-right {{
    content: "{hdr['running_header_right_de']}";
    font-family: "Inter", "Liberation Sans", "Helvetica Neue", Arial, sans-serif;
    font-size: 6.8pt;
    color: #64748b;
    vertical-align: bottom;
    padding-bottom: 3mm;
    white-space: nowrap;
  }}
  @bottom-left {{
    content: "{hdr['running_footer_left_de']}";
    font-family: "Inter", "Liberation Sans", "Helvetica Neue", Arial, sans-serif;
    font-size: 7.2pt;
    color: #64748b;
    vertical-align: top;
    padding-top: 2.5mm;
  }}
  @bottom-right {{
    content: "Seite " counter(page) " von " counter(pages);
    font-family: "Inter", "Liberation Sans", "Helvetica Neue", Arial, sans-serif;
    font-size: 7.2pt;
    color: #475569;
    vertical-align: top;
    padding-top: 2.5mm;
  }}
}}
@page :first {{
  margin: 15mm 17mm 15mm 17mm;
  @top-left {{ content: normal; }}
  @top-right {{ content: normal; }}
  @bottom-left {{ content: normal; }}
  @bottom-right {{ content: normal; }}
}}
body {{
  font-family: Georgia, "Liberation Serif", "Times New Roman", serif;
  font-size: 9.7pt;
  line-height: 1.44;
  color: #1e293b;
  margin: 0;
}}
h1, h2, h3, h4, .toc-box, .cover-page {{
  font-family: "Helvetica Neue", Helvetica, "Liberation Sans", Arial, sans-serif;
}}

/* Blatt 1 · Deckblatt: block flow and fixed-width tables only, no flex columns */
.cover-page {{
  display: block;
  width: 176mm;
  background: #ffffff;
  font-family: "Inter", "Liberation Sans", "Helvetica Neue", Arial, sans-serif;
  line-height: 1.2;
  color: #334155;
  page-break-after: always;
  break-after: page;
}}
.cover-page p, .cover-page div {{ text-align: left; hyphens: manual; }}
.cover-head {{
  display: block;
  width: 176mm;
  padding-bottom: 3.2mm;
  border-bottom: 0.6pt solid #dbe3f0;
  margin-bottom: 8mm;
}}
.cover-head img {{ display: block; }}
.cover-kicker {{
  font-size: 7.5pt;
  font-weight: 700;
  letter-spacing: 0.10em;
  color: #ab4a8d;
  margin-bottom: 2.5mm;
}}
h1.cover-title {{
  font-family: "Inter Display", "Inter", "Liberation Sans", sans-serif;
  font-weight: 300;
  font-size: 39pt;
  line-height: 1.0;
  color: #3a4f90;
  margin: 0;
  letter-spacing: -0.01em;
  bookmark-level: none;
}}
.cover-doc-subtitle {{
  font-size: 17.5pt;
  font-weight: 700;
  color: #0f172a;
  line-height: 1.15;
  margin: 2pt 0 4.5mm 0;
}}
.poster-sticker-indigo {{
  display: inline-block;
  background: #3a4f90;
  color: #ffffff;
  font-weight: 700;
  font-size: 8.7pt;
  border-radius: 999pt;
  padding: 3pt 9.5pt;
  margin-bottom: 3.8mm;
}}
.cover-claim {{
  font-size: 9.8pt;
  line-height: 1.42;
  color: #334155;
}}
svg.cover-connector {{
  display: block;
  width: 176mm;
  height: 3.2mm;
  margin: 6mm 0;
}}
.cover-block {{ padding: 1mm 0 1mm 3.8mm; }}
.cover-block.cover-author {{ border-left: 2.6pt solid #3a4f90; margin-bottom: 6mm; }}
.cover-block.cover-context {{ border-left: 2.6pt solid #64748b; margin-bottom: 6.5mm; }}
.cover-rubric {{
  font-size: 6.9pt;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.10em;
  color: #3a4f90;
  margin-bottom: 1.2mm;
}}
.cover-context .cover-rubric {{ color: #475569; }}
.cover-author-name {{
  font-family: "Inter", "Liberation Sans", sans-serif;
  font-size: 12.2pt;
  font-weight: 700;
  color: #0f172a;
  margin-bottom: 0.8mm;
}}
.cover-affil {{ font-size: 8.4pt; line-height: 1.3; color: #334155; }}
.cover-body {{ font-size: 8.05pt; line-height: 1.42; color: #334155; }}
.cover-body strong {{ color: #0f172a; }}
.cover-body strong.cover-code {{ font-family: "Inter", "Liberation Sans", sans-serif; padding: 0; }}
.cover-version {{
  background: #fcf8fb;
  border: 0.6pt solid #e5cde0;
  border-left: 2.6pt solid #ab4a8d;
  border-radius: 2.5pt;
  padding: 3.4mm 4mm;
  margin-bottom: 6.5mm;
}}
.cover-version-head {{ margin-bottom: 1.8mm; }}
.cover-version-rubric {{
  font-size: 7.2pt;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.08em;
  color: #8b3571;
  margin-right: 2.2mm;
}}
.cover-badge {{
  display: inline-block;
  background: #ab4a8d;
  color: #ffffff;
  font-size: 6.6pt;
  font-weight: 700;
  letter-spacing: 0.06em;
  border-radius: 999pt;
  padding: 1.6pt 6.5pt;
}}
table.cover-funding {{
  width: 176mm;
  table-layout: fixed;
  border-collapse: collapse;
  background: #f8fafd;
  border: 0.6pt solid #dbe3f0;
  border-left: 2.6pt solid #3a4f90;
  margin-bottom: 7.5mm;
}}
td.cover-funding-text {{ padding: 3.4mm 4mm; vertical-align: middle; }}
td.cover-funding-logo {{
  background: #ffffff;
  text-align: right;
  vertical-align: middle;
  padding: 2.4mm 3.5mm;
  border-left: 0.6pt solid #dbe3f0;
}}
td.cover-funding-logo img {{ display: inline-block; }}
table.cover-logos-table {{
  width: 176mm;
  table-layout: fixed;
  border-collapse: collapse;
  border-top: 0.6pt solid #dbe3f0;
}}
table.cover-logos-table td {{ padding: 4.2mm 0 0 0; vertical-align: middle; line-height: 1; }}
img.cover-logo {{ display: inline-block; vertical-align: middle; }}
img.cover-logo-mark {{ border-radius: 2pt; border: 0.4pt solid #cbd5e1; margin-right: 2.2mm; }}

/* Blatt 2 · Inhaltsverzeichnis */
.toc-box {{
  background: #f8fafc;
  border: 0.6pt solid #cbd5e1;
  border-left: 2.6pt solid #3a4f90;
  border-radius: 3pt;
  padding: 5.5pt 9pt 6.5pt 9pt;
  margin: 0;
  page-break-after: always;
  break-after: page;
}}
.toc-heading {{
  font-size: 8.6pt;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.05em;
  color: #334155;
  margin: 0 0 3pt 0;
  border-bottom: 0.5pt solid #cbd5e1;
  padding-bottom: 2pt;
}}
.toc-row {{ line-height: 1.33; margin: 0.4pt 0; }}
.toc-row.toc-h2 {{
  font-weight: 700;
  font-size: 8.1pt;
  margin-top: 2.0pt;
  color: #0f172a;
}}
.toc-row.toc-h3 {{
  font-weight: 400;
  font-size: 7.5pt;
  padding-left: 8pt;
  color: #334155;
}}
.toc-link {{
  display: flex;
  align-items: baseline;
  text-decoration: none;
  color: inherit;
}}
.toc-title {{ white-space: nowrap; padding-top: 0.5pt; }}
.toc-dots {{
  flex: 1 1 auto;
  border-bottom: 0.5pt dotted #94a3b8;
  margin: 0 4pt;
  min-width: 10pt;
}}
.toc-page {{
  font-variant-numeric: tabular-nums;
  font-weight: 600;
  color: #1e293b;
  white-space: nowrap;
}}
a.toc-link::after {{
  content: target-counter(attr(href), page);
  font-variant-numeric: tabular-nums;
  font-weight: 600;
  color: #1e293b;
  white-space: nowrap;
}}
h2 {{
  font-size: 13.5pt;
  font-weight: 700;
  color: #0f172a;
  margin: 15pt 0 5.5pt 0;
  padding-bottom: 2.5pt;
  border-bottom: 1.1pt solid #1e293b;
  page-break-after: avoid;
  break-after: avoid;
  bookmark-level: 1;
}}
h2:not(:first-of-type) {{
  page-break-before: always;
  break-before: page;
  margin-top: 0;
}}
h3 {{
  font-size: 10.9pt;
  font-weight: 700;
  color: #1e293b;
  margin: 11.5pt 0 4pt 0;
  page-break-after: avoid;
  break-after: avoid;
  bookmark-level: 2;
}}
h4 {{
  font-size: 9.8pt;
  font-weight: 700;
  color: #0f172a;
  margin: 9pt 0 2.5pt 0;
  page-break-after: avoid;
  break-after: avoid;
  bookmark-level: none;
}}
h4 + p {{ break-after: avoid; page-break-after: avoid; }}
p {{
  margin: 0 0 5.5pt 0;
  text-align: justify;
  hyphens: auto;
  orphans: 3;
  widows: 3;
}}
ul, ol {{ margin: 2pt 0 6.5pt 0; padding-left: 15pt; }}
li {{ margin: 0 0 3.2pt 0; text-align: justify; hyphens: auto; }}
blockquote {{
  margin: 5pt 0 7pt 0;
  padding: 4.5pt 8.5pt;
  background: #f1f5f9;
  border-left: 2.5pt solid #334155;
  font-style: italic;
  color: #1e293b;
  page-break-inside: avoid;
  break-inside: avoid;
}}
blockquote p {{ margin: 0; }}
div.ailit-box {{
  background: #f8fafc;
  border: 0.6pt solid #cbd5e1;
  border-left: 2.4pt solid #475569;
  border-radius: 2pt;
  padding: 1.8mm 3mm;
  margin: 2.2mm 0 2.6mm 0;
  page-break-inside: avoid;
  break-inside: avoid;
}}
div.ailit-box p {{ margin: 0; font-size: 8.4pt; line-height: 1.38; color: #334155; text-align: left; }}
code {{
  font-family: "SFMono-Regular", Menlo, Consolas, "Liberation Mono", monospace;
  font-size: 8.3pt;
  background: #f1f5f9;
  padding: 0.4pt 2.5pt;
  border-radius: 2pt;
  color: #0f172a;
}}
hr {{ display: none; }}
a {{ color: #1d4ed8; text-decoration: none; }}
figure.hb-fig {{
  margin: 7pt 0 9pt 0;
  padding: 5pt 6pt 5.5pt 6pt;
  background: #f8fafc;
  border: 0.6pt solid #cbd5e1;
  border-radius: 3pt;
  page-break-inside: avoid;
  break-inside: avoid;
}}
figure.hb-fig img {{
  display: block;
  width: auto;
  max-width: 100%;
  max-height: 124mm;
  margin: 0 auto 4.5pt auto;
  border: 0.4pt solid #334155;
  border-radius: 2pt;
}}
figure.hb-fig figcaption {{
  font-family: "Helvetica Neue", Helvetica, "Liberation Sans", Arial, sans-serif;
  font-size: 8.0pt;
  line-height: 1.35;
  color: #334155;
  text-align: left;
}}
figure.hb-fig figcaption strong {{ color: #0f172a; }}
figure.hb-fig figcaption code {{ white-space: nowrap; padding: 0; background: transparent; font-size: 7.7pt; color: #0f172a; }}

.annex-page-1 {{ page-break-before: always; break-before: page; }}
.annex-page-1 h2 {{
  page-break-before: avoid !important;
  break-before: avoid !important;
  margin-top: 0;
  margin-bottom: 3pt;
  font-size: 12.2pt;
}}
.annex-intro {{
  font-family: "Helvetica Neue", Helvetica, Arial, sans-serif;
  font-size: 7.2pt;
  line-height: 1.3;
  color: #334155;
  margin: 0 0 4pt 0;
  text-align: left;
}}
.annex-h3 {{
  font-size: 9.2pt;
  margin: 3pt 0 3pt 0;
  color: #0f172a;
}}
.m1-table {{
  width: 100%;
  border-collapse: collapse;
  font-family: "Helvetica Neue", Helvetica, Arial, sans-serif;
  font-size: 7.0pt;
  line-height: 1.18;
}}
.m1-table th {{
  background: #1e293b;
  color: #ffffff;
  font-weight: 700;
  padding: 2.4pt 3.5pt;
  border: 0.4pt solid #cbd5e1;
  text-align: left;
}}
.m1-table td {{
  padding: 1.9pt 3.5pt;
  border: 0.4pt solid #cbd5e1;
}}
.m1-table tr.dom-row td {{
  background: #e2e8f0;
  color: #0f172a;
  font-weight: 700;
  font-size: 6.6pt;
  letter-spacing: 0.05em;
  padding: 1.8pt 3.5pt;
}}
.m1-code {{ font-weight: 700; color: #0f172a; white-space: nowrap; }}
.m1-desc {{ color: #1e293b; }}
.m1-cell {{ text-align: center; font-variant-numeric: tabular-nums; white-space: nowrap; }}
.m1-tot {{ text-align: center; background: #f8fafc; font-variant-numeric: tabular-nums; white-space: nowrap; }}
.m1-sum {{ text-align: center; background: #f1f5f9; font-variant-numeric: tabular-nums; }}
.sum-row td {{ background: #f1f5f9; font-weight: 600; border-top: 1pt solid #64748b; }}
.beyond-row td {{ background: #fdf6ef; }}
.m1-beyond-note {{ color: #7c4a1d; font-style: italic; text-align: center; }}
.b-sup {{ font-size: 6.1pt; font-style: italic; opacity: 0.92; }}
.b-only {{ font-style: italic; color: #9a4e1c; font-weight: 600; }}
.b-tot {{ font-size: 6.2pt; font-style: italic; color: #9a4e1c; }}

.annex-page-2 {{ page-break-before: always; break-before: page; }}
.m2-table {{
  width: 97.2%;
  table-layout: fixed;
  border-collapse: collapse;
  font-family: "Helvetica Neue", Helvetica, Arial, sans-serif;
  font-size: 5.9pt;
  line-height: 1.08;
}}
.m2-table th, .m2-table td {{ border: 0.35pt solid #cbd5e1; }}
.m2-place-th {{
  width: 28%;
  background: #1e293b;
  color: #ffffff;
  text-align: left;
  padding: 3pt 3.5pt;
  vertical-align: bottom;
  font-size: 6.7pt;
}}
th.rot {{
  height: 68pt;
  width: 3.6%;
  background: #f8fafc;
  vertical-align: bottom;
  padding: 0;
  overflow: hidden;
}}
th.rot > .rot-box {{
  width: 8pt;
  height: 64pt;
  margin: 0 auto;
  position: relative;
}}
th.rot > .rot-box > span {{
  position: absolute;
  bottom: 3pt;
  left: 6.5pt;
  width: 60pt;
  transform-origin: bottom left;
  transform: rotate(-90deg);
  white-space: nowrap;
  font-size: 5.7pt;
  font-weight: 700;
  color: #1e293b;
}}
.m2-place {{
  padding: 1.5pt 3pt;
  font-weight: 600;
  color: #0f172a;
  white-space: nowrap;
  overflow: hidden;
  background: #ffffff;
}}
.m2-empty {{ text-align: center; color: #cbd5e1; padding: 1.5pt 0; }}
.m2-hit {{ text-align: center; padding: 1.5pt 0; white-space: nowrap; letter-spacing: -0.02em; }}
.st-a {{ font-weight: 700; color: #1e4d78; }}
.st-b {{ font-style: italic; font-weight: 600; color: #9a4e1c; }}
.m2-beyond {{ text-align: center; background: #fdf3e8; color: #b8622a; font-weight: 700; font-size: 8pt; line-height: 0.9; }}
.m2-legend {{
  font-family: "Helvetica Neue", Helvetica, Arial, sans-serif;
  font-size: 6.7pt;
  line-height: 1.28;
  color: #334155;
  margin: 3.5pt 0 0 0;
  text-align: left;
}}
"""

    full_html = f"""<!DOCTYPE html>
<html lang="de">
<head>
<meta charset="utf-8">
<meta name="keywords" content="ssot_sha256:{hb_sha}">
<title>{html.escape(hdr['title_de'])}</title>
<style>{css}</style>
</head>
<body>
{cover_html}
{toc_block}
{body_with_ids}
{annex_html}
</body>
</html>
"""

    try:
        import weasyprint
        pdf_bytes = weasyprint.HTML(string=full_html).write_pdf()
        PDF_OUT.write_bytes(pdf_bytes)
    except (ImportError, OSError):
        # Fallback for macOS local environments without WeasyPrint C libraries:
        # Two-pass Playwright render + pypdf metadata injection
        from playwright.sync_api import sync_playwright
        tmp_html = HERE / ".tmp_handbuch_render.html"
        # Strip CSS target-counter rule so pass-2 explicit numbers are not doubled
        pw_html = full_html.replace("content: target-counter(attr(href), page);", "content: none;")
        tmp_html.write_text(pw_html, encoding="utf-8")
        footer_tpl = (
            '<div style="width:100%; font-family: Inter, \'Liberation Sans\', Arial, sans-serif; font-size:7.2pt; '
            'color:#64748b; padding:0 17mm; display:flex; justify-content:space-between; '
            'border-top:0.4pt solid #cbd5e1; padding-top:1.5mm;">'
            f'<span>{html.escape(hdr["running_footer_left_de"])}</span>'
            '<span>Seite <span class="pageNumber"></span> von <span class="totalPages"></span></span>'
            '</div>'
        )
        header_tpl = (
            '<div style="width:100%; font-family: Inter, \'Liberation Sans\', Arial, sans-serif; font-size:6.8pt; '
            'color:#64748b; padding:0 17mm; display:flex; justify-content:space-between; '
            'border-bottom:0.4pt solid #cbd5e1; padding-bottom:1.5mm;">'
            f'<span>{html.escape(hdr["running_header_left_de"])}</span>'
            f'<span>{html.escape(hdr["running_header_right_de"])}</span>'
            '</div>'
        )
        try:
            with sync_playwright() as p:
                browser = p.chromium.launch()
                page = browser.new_page()
                page.goto(f"file://{tmp_html}", wait_until="networkidle")
                pass1_bytes = page.pdf(
                    format="A4", print_background=True, display_header_footer=True,
                    header_template=header_tpl, footer_template=footer_tpl,
                    margin={"top": "19mm", "bottom": "19mm", "left": "17mm", "right": "17mm"},
                )
                r1 = pypdf.PdfReader(io.BytesIO(pass1_bytes))
                # Resolve target page numbers by text search
                id_to_page: dict[str, int] = {}
                for _, sid, title in toc_entries:
                    needle = title[:36]
                    found_pg = FRONT_PAGES + 1
                    for pno in range(FRONT_PAGES, len(r1.pages)):
                        if needle in (r1.pages[pno].extract_text() or ""):
                            found_pg = pno + 1
                            break
                    id_to_page[sid] = found_pg
                pass2_html = pw_html
                for sid, pno in id_to_page.items():
                    pass2_html = pass2_html.replace(
                        f'<span class="toc-page" data-target="{sid}"></span>',
                        f'<span class="toc-page" data-target="{sid}">{pno}</span>',
                    )
                tmp_html.write_text(pass2_html, encoding="utf-8")
                page.goto(f"file://{tmp_html}", wait_until="networkidle")
                raw_pdf = page.pdf(
                    format="A4", print_background=True, display_header_footer=True,
                    header_template=header_tpl, footer_template=footer_tpl,
                    margin={"top": "19mm", "bottom": "19mm", "left": "17mm", "right": "17mm"},
                )
                browser.close()
            reader = pypdf.PdfReader(io.BytesIO(raw_pdf))
            writer = pypdf.PdfWriter()
            writer.append(reader)
            writer.add_metadata({"/Title": hdr["title_de"], "/Keywords": f"ssot_sha256:{hb_sha}"})
            with PDF_OUT.open("wb") as fout:
                writer.write(fout)
        finally:
            tmp_html.unlink(missing_ok=True)

    # Verify generated PDF via pypdf
    reader = pypdf.PdfReader(str(PDF_OUT))
    n_pages = len(reader.pages)
    assert read_pdf_ssot_sha256(PDF_OUT) == hb_sha, "PDF ssot_sha256 metadata mismatch"

    main_words = 0
    main_ailit = 0
    all_words = 0
    all_ailit = 0
    max_main_pct = 0.0
    for idx, pg in enumerate(reader.pages, 1):
        txt = pg.extract_text() or ""
        assert not AGE_RE.search(txt), f"Unauthorized age statement on PDF page {idx}"
        words = re.findall(r"\S+", txt)
        wc = len(words)
        hits = sum(len(m.group(0).split()) for m in AILIT_RE.finditer(txt))
        pct = (hits / wc * 100.0) if wc else 0.0
        all_words += wc
        all_ailit += hits
        # Main body: after Deckblatt and Inhaltsverzeichnis, before the two annex matrix pages
        if FRONT_PAGES < idx <= n_pages - 2:
            main_words += wc
            main_ailit += hits
            max_main_pct = max(max_main_pct, pct)
            assert pct < 5.0, f"AI-Literacy ceiling exceeded on main page {idx}: {pct:.2f}%"

    total_pct = (all_ailit / all_words * 100.0) if all_words else 0.0
    assert total_pct < 5.0, f"AI-Literacy ceiling exceeded overall: {total_pct:.2f}%"
    return {
        "pages": n_pages,
        "words": all_words,
        "main_ailit_pct": round(main_ailit / main_words * 100.0, 2) if main_words else 0.0,
        "max_main_page_pct": round(max_main_pct, 2),
        "total_ailit_pct": round(total_pct, 2),
        "ssot_sha256": hb_sha,
    }


def main() -> int:
    stats = build_pdf()
    print(
        f"wrote {PDF_OUT} ({stats['pages']} pages, {stats['words']} words, "
        f"AI-Lit main={stats['main_ailit_pct']}%, max_page={stats['max_main_page_pct']}%, "
        f"total={stats['total_ailit_pct']}%)"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
