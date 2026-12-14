#!/usr/bin/env python3
"""Deterministic A4-landscape PDF builder for ATELIER · Kurzanleitung (13 pages).

Reads exclusively from docs/ssot/ (platform.yaml, groups/01..06_*.yaml, places/*.yaml),
docs/handbuch_lehrkraefte/KURZANLEITUNG.md (for ssot_sha256 provenance binding), and
the repository-tracked fonts/, deckblatt/ and abbildungen/ assets.

Layout geometry, cover structure and typefaces (Literata, Fira Sans, JetBrains Mono)
match docs/handbuch_lehrkraefte/build_handbuch_neusatz.py (297 x 210 mm, A4 landscape,
0 layout tables, pure white paper ground).
"""
from __future__ import annotations

import argparse
import hashlib
import html
import json
import re
import sys
import tempfile
from pathlib import Path

import pypdf
import yaml
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer
from PIL import Image

HANDBUCH_DIR = Path(__file__).resolve().parent
REPO_ROOT = HANDBUCH_DIR.parents[1]
SSOT_DIR = REPO_ROOT / "docs/ssot"
FONT_DIR = HANDBUCH_DIR / "fonts"
KURZANLEITUNG_MD = HANDBUCH_DIR / "KURZANLEITUNG.md"
PDF_OUT = HANDBUCH_DIR / "ATELIER_Kurzanleitung.pdf"

# ---------------------------------------------------------------- geometry (identical to build_handbuch_neusatz.py)
PAGE_W, PAGE_H = 297.0, 210.0
M_OUT = 17.0
MCOL = 54.0
GUT = 7.0
TOP, BOTTOM = 23.0, 17.0
CONTENT_L = M_OUT + MCOL + GUT            # 78.0 mm
CONTENT_W = PAGE_W - CONTENT_L - M_OUT    # 202.0 mm
FULL_W = PAGE_W - 2 * M_OUT               # 263.0 mm
COL_W = (CONTENT_W - GUT) / 2             # 97.5 mm
CONTENT_H = PAGE_H - TOP - BOTTOM         # 170.0 mm

INK, INK2, RULE = "#1A1C20", "#4A505B", "#DADDE3"

CHAPTERS = {
    "I": dict(base="#F57C00", dark="#B34700", t10="#FEF2E6", t30="#FCD8B3"),
    "1": dict(base="#667EEA", dark="#3D4FC4", t10="#F0F2FD", t30="#D1D8F9"),
    "2": dict(base="#E91E63", dark="#C2185B", t10="#FDE8EF", t30="#F8BCD0"),
    "3": dict(base="#7C4DFF", dark="#5B34D6", t10="#F2EDFF", t30="#D8CAFF"),
    "4": dict(base="#00BCD4", dark="#00707E", t10="#E6F8FB", t30="#B3EBF2"),
    "5": dict(base="#4CAF50", dark="#2E7D32", t10="#EDF7EE", t30="#C9E7CA"),
}
ORDER = ["I", "1", "2", "3", "4", "5"]
SLOT_H = CONTENT_H / len(ORDER)

_LIT, _LIT_I = "Literata/Literata[opsz,wght].ttf", "Literata/Literata-Italic[opsz,wght].ttf"
_JBM, _JBM_I = "JetBrainsMono/JetBrainsMono[wght].ttf", "JetBrainsMono/JetBrainsMono-Italic[wght].ttf"
FONT_FACES = [
    ("HbSerifText", 400, "normal", "Literata-Text-Regular", _LIT, {"opsz": 10, "wght": 400}),
    ("HbSerifText", 600, "normal", "Literata-Text-SemiBold", _LIT, {"opsz": 10, "wght": 600}),
    ("HbSerifText", 400, "italic", "Literata-Text-Italic", _LIT_I, {"opsz": 10, "wght": 400}),
    ("HbSerifDisplay", 400, "normal", "Literata-Display-Regular", _LIT, {"opsz": 36, "wght": 400}),
    ("HbSerifDisplay", 400, "italic", "Literata-Display-Italic", _LIT_I, {"opsz": 36, "wght": 400}),
    ("HbSans", 400, "normal", "FiraSans-Regular", "FiraSans/FiraSans-Regular.ttf", None),
    ("HbSans", 600, "normal", "FiraSans-SemiBold", "FiraSans/FiraSans-SemiBold.ttf", None),
    ("HbSans", 700, "normal", "FiraSans-Bold", "FiraSans/FiraSans-Bold.ttf", None),
    ("HbSans", 400, "italic", "FiraSans-Italic", "FiraSans/FiraSans-Italic.ttf", None),
    ("HbMono", 400, "normal", "JetBrainsMono-Regular", _JBM, {"wght": 400}),
    ("HbMono", 600, "normal", "JetBrainsMono-SemiBold", _JBM, {"wght": 600}),
    ("HbMono", 400, "italic", "JetBrainsMono-Italic", _JBM_I, {"wght": 400}),
]

FORBIDDEN_IN_KURZANLEITUNG = [
    "Kurz-Überblick",
    "neben dem Laptop",
    "Was dieser Bereich soll",
    "Was dieser Abschnitt soll",
    "Grundlegende Bedienweise",
    "Die Instrumente dieses Abschnitts",
    "Maschinenraum",
    "Aktivkreis",
    "Ladekranz",
    "rundes Start-Dreieck",
    "personenfrei",
    "ästhetische Bildsprachen",
    "Seed",
    "Cosine-Similarity",
    "Baukasten",
    "Lernende",
    "offenliegen",
    "BMBF)",
    ";",
]

CODE_RE = re.compile(r"`([^`]+)`")
BOLD_RE = re.compile(r"\*\*(.+?)\*\*")
ITAL_RE = re.compile(r"(?<![\*\w])\*(?=\S)(.+?)(?<=\S)\*(?![\*\w])")


def format_de_date(iso_date: str) -> str:
    m = re.match(r"^(\d{4})-(\d{2})-(\d{2})$", iso_date.strip())
    return f"{m.group(3)}.{m.group(2)}.{m.group(1)}" if m else iso_date.strip()


def read_pdf_ssot_sha256(pdf_path: Path) -> str | None:
    if not pdf_path.is_file():
        return None
    reader = pypdf.PdfReader(str(pdf_path))
    kw = str((reader.metadata or {}).get("/Keywords") or "")
    m = re.search(r"ssot_sha256:([0-9a-f]{64})", kw)
    return m.group(1) if m else None


def prepare_fonts(font_dir: Path, work: Path) -> dict[str, Path]:
    out = work / "fonts"
    out.mkdir(parents=True, exist_ok=True)
    paths: dict[str, Path] = {}
    for _fam, _w, _st, name, src, loc in FONT_FACES:
        if loc is None:
            paths[name] = font_dir / src
            continue
        dst = out / f"{name}.ttf"
        if not dst.exists():
            instancer.instantiateVariableFont(TTFont(font_dir / src), loc).save(dst)
        paths[name] = dst
    return paths


def esc(s: str) -> str:
    return html.escape(s, quote=True)


def inline(s: str) -> str:
    codes: list[str] = []

    def _code(m: re.Match) -> str:
        codes.append(m.group(1))
        return f"\x00{len(codes) - 1}\x00"

    s = CODE_RE.sub(_code, s)
    s = html.escape(s, quote=False)
    s = BOLD_RE.sub(r"<b>\1</b>", s)
    s = ITAL_RE.sub(r"<em>\1</em>", s)
    s = re.sub(r"\x00(\d+)\x00", lambda m: f"<code>{html.escape(codes[int(m.group(1))], quote=False)}</code>", s)
    return s


def plain_md(s: str) -> str:
    s = re.sub(r"\*\*([^*]+)\*\*", r"\1", s)
    s = re.sub(r"\*([^*]+)\*", r"\1", s)
    s = re.sub(r"`([^`]+)`", r"\1", s)
    return s


def img_size(path: Path) -> tuple[int, int]:
    with Image.open(path) as im:
        return im.size


def make_tab_svg(key: str, work: Path) -> Path:
    i = ORDER.index(key)
    y = TOP + i * SLOT_H
    c = CHAPTERS[key]
    rect = (
        f'<rect x="{PAGE_W - 9}" y="{y:.2f}" width="9" height="{SLOT_H - 1:.2f}" fill="{c["dark"]}"/>'
        f'<text x="{PAGE_W - 4.5}" y="{y + SLOT_H / 2 + 1.5:.2f}" font-family="Fira Sans" font-weight="700" '
        f'font-size="4.2" fill="#FFFFFF" text-anchor="middle">{key}</text>'
    )
    rule = f'<line x1="{M_OUT}" y1="16.8" x2="{PAGE_W - M_OUT}" y2="16.8" stroke="{RULE}" stroke-width="0.25"/>'
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{PAGE_W}mm" height="{PAGE_H}mm" '
        f'viewBox="0 0 {PAGE_W} {PAGE_H}">{rule}{rect}</svg>'
    )
    p = work / f"bg_{key}.svg"
    p.write_text(svg, "utf-8")
    return p


def cover_tabs_html() -> str:
    out = ""
    for i, k in enumerate(ORDER):
        y = TOP + i * SLOT_H
        out += (
            f'<div class="ctab" style="top:{y:.2f}mm;height:{SLOT_H - 1:.2f}mm;'
            f'background:{CHAPTERS[k]["dark"]};line-height:{SLOT_H - 1:.2f}mm">{k}</div>'
        )
    return out


def steps_html(steps: list[dict], compact: bool = False) -> str:
    cls = "step compact" if compact else "step"
    out = []
    for idx, st in enumerate(steps, 1):
        out.append(
            f'<div class="{cls}">'
            f'<div class="sh"><span class="mk">{idx}</span><span class="sl">{inline(st["label"]["de"])}</span></div>'
            f'<p>{inline(st["text"]["de"])}</p></div>'
        )
    return "".join(out)


def build_cover_html(platform: dict, handbook_dir: Path) -> str:
    cov = platform["handbook_header"]["cover"]
    qg = platform["quick_guide"]
    date_de = format_de_date(platform["version"])

    hero = handbook_dir / cov["hero_block_image"]
    hw, hh_ = img_size(hero)
    hero_h = PAGE_W * hh_ / hw
    lab = handbook_dir / cov["lab_banner_image"]
    logos = []
    for lg in cov["header_logos"]:
        p = handbook_dir / lg["file"]
        logos.append(f'<img src="{esc(str(p))}" alt="{esc(lg["alt_de"])}" style="height:{float(lg["height_mm"]) * 0.55:.1f}mm">')
    fl = cov["funding_logo"]
    logos.append(f'<img src="{esc(str(handbook_dir / fl["file"]))}" alt="{esc(fl.get("alt_de", "BMBFSFJ"))}" style="height:{float(fl["height_mm"]) * 0.8:.1f}mm">')

    reg = ""
    for e in qg["toc_entries"]:
        key = e["chapter_key"]
        c = CHAPTERS[key]
        reg += (
            f'<a class="rg" href="#{esc(e["target_anchor"])}">'
            f'<span class="rb" style="background:{c["dark"]}">{key}</span>'
            f'<span class="rt"><span class="rn">{esc(e["title"]["de"])}</span><span class="rs">{esc(e["subtitle"]["de"])}</span></span>'
            f'<span class="rpg">{esc(e["page_label"]["de"])}</span>'
            f'</a>'
        )

    funding = f'{cov["funding_line_de"]} {cov["grant_id"]}'.strip()
    return f'''<section class="cover">
<div class="band" style="height:{hero_h:.1f}mm"><img class="hero" src="{esc(str(hero))}" alt="{esc(cov["hero_block_alt_de"])}" style="height:{hero_h:.1f}mm">
<img class="lab" src="{esc(str(lab))}" alt="{esc(cov["lab_banner_alt_de"])}"></div>
<div class="cl" style="top:{hero_h + 12:.1f}mm">
  <h1 class="ctitle">{esc(qg["title"]["de"])}</h1>
  <p class="cver">Stand {esc(date_de)} · ATELIER 2.0.0-alpha.2</p>
  <p class="cver">Bezugswerk: Handbuch für Lehrkräfte (V. 1.0 · {esc(date_de)})</p>
</div>
<div class="clogos">{"".join(logos)}</div>
<div class="cfund"><p>{esc(funding)}</p><p>{esc(cov["contact_line_de"])}</p><p>{esc(cov["contact_email"])}</p></div>
<div class="creg" style="top:{hero_h + 12:.1f}mm"><div class="kick g">Inhalt</div>{reg}</div>
{cover_tabs_html()}
</section>'''


def build_page2_html(platform: dict, handbook_dir: Path) -> str:
    ep = platform["quick_guide"]["entry_page"]
    funding_notice = platform["handbook_header"]["cover"]["funding_notice"]["de"]
    date_de = format_de_date(platform["version"])

    img_path = handbook_dir / ep["figure_file"]
    w, h = img_size(img_path)
    img_w = 82.0
    img_h = img_w / (w / h)

    rh_left = f'■  {ep["display_title"]["de"]}'
    rh_right = plain_md(ep["navigation"]["de"])
    rf_right = f'Vertiefung: Handbuch (V. 1.0, {date_de}), {plain_md(ep["further_reading"]["de"])}'

    return f'''<section class="page chI" id="p2">
<div class="phead">
  <div class="pkick">{esc(ep["kicker_top"]["de"])}<br>{esc(ep["kicker_sub"]["de"])}</div>
  <div class="ptbox">
    <h1 class="ptitle" data-rh="{esc(rh_left)}" data-sec="{esc(rh_right)}" data-vf="{esc(rf_right)}" data-bm="{esc(ep["display_title"]["de"])}">{esc(ep["display_title"]["de"])}</h1>
    <p class="psub">{esc(ep["subtitle"]["de"])}</p>
  </div>
</div>
<div class="grid2 p2-grid">
  <div class="col-left">
    <p class="intro">{inline(ep["intro"]["de"])}</p>
    <figure class="fig-side">
      <div class="fig-im"><img src="{esc(str(img_path))}" alt="{esc(ep["figure_alt"]["de"])}" style="width:{img_w:.1f}mm;height:{img_h:.1f}mm"></div>
      <figcaption class="cap">{inline(ep["figure_caption"]["de"])}</figcaption>
    </figure>
    <div class="front-box">
      <div class="kick">Projekt &amp; Förderung</div>
      <p>{inline(ep["project_context"]["de"])}</p>
      <p>{inline(funding_notice)}</p>
    </div>
  </div>
  <div class="col-right">
    <div class="kick sec-kick">Bedienung</div>
    {steps_html(ep["steps"], compact=True)}
  </div>
</div>
</section>'''


def build_mode_page_html(qg: dict, date_de: str, handbook_dir: Path) -> str:
    page_num = qg["page_number"]
    ch_key = qg["chapter_key"]
    kicker_top = qg["kicker_top"]["de"]
    kicker_sub = qg["kicker_sub"]["de"]
    title = qg["display_title"]["de"]
    subtitle = qg["subtitle"]["de"]

    img_path = handbook_dir / qg["figure_file"]
    w, h = img_size(img_path)
    asp = w / h
    left_w = 152.0 if page_num in (5, 6, 13) else 156.0
    max_h = 95.0 if page_num in (5, 6, 13) else 98.0
    ih = min(left_w / asp, max_h)
    iw = ih * asp

    rh_left = f"■  {kicker_top} · {title}"
    rh_right = plain_md(qg["navigation"]["de"])
    rf_right = f'Vertiefung: Handbuch (V. 1.0, {date_de}), {plain_md(qg["further_reading"]["de"])}'

    # Use compact steps on dense 4- and 5-step pages to preserve generous breathing room
    compact = (len(qg["steps"]) >= 5) or (page_num in (5, 6, 13))
    extra_cls = " mode-tight" if page_num in (5, 6, 13) else ""

    return f'''<section class="page ch{ch_key}{extra_cls}" id="p{page_num}">
<div class="phead">
  <div class="pkick">{esc(kicker_top)}<br>{esc(kicker_sub)}</div>
  <div class="ptbox">
    <h1 class="ptitle" data-rh="{esc(rh_left)}" data-sec="{esc(rh_right)}" data-vf="{esc(rf_right)}" data-bm="{esc(kicker_top)} · {esc(title)}">{esc(title)}</h1>
    <p class="psub">{esc(subtitle)}</p>
  </div>
</div>
<div class="grid2 mode-grid">
  <div class="col-left" style="flex:0 0 {left_w:.1f}mm;width:{left_w:.1f}mm">
    <p class="intro">{inline(qg["intro"]["de"])}</p>
    <figure class="fig-hero">
      <img src="{esc(str(img_path))}" alt="{esc(qg["figure_alt"]["de"])}" style="width:{iw:.1f}mm;height:{ih:.1f}mm">
      <figcaption class="cap">{inline(qg["figure_caption"]["de"])}</figcaption>
    </figure>
  </div>
  <div class="col-right">
    <div class="kick sec-kick">Bedienung</div>
    {steps_html(qg["steps"], compact=compact)}
  </div>
</div>
</section>'''


def build_ll_group_page_html(group: dict, places_by_num: dict[str, dict], date_de: str, handbook_dir: Path) -> str:
    qg = group["quick_guide"]
    grp_num = group["group_index"]
    page_num = qg["page_number"]
    title = group["title"]["de"]
    img_path = handbook_dir / qg["figure_file"]
    w, h = img_size(img_path)
    asp = w / h

    instruments = []
    for pn in group["place_numbers"]:
        pl = places_by_num[str(pn).zfill(2)]
        ent = pl["quick_guide_entry"]
        nm = (ent.get("display_name") or pl["title"])["de"]
        instruments.append((nm, ent["modality"]["de"], ent["summary"]["de"]))
    n_inst = len(instruments)

    # Geometry tuned per instrument count for zero overflow and high screenshot legibility
    if grp_num == 1:
        left_w, max_h, compact_steps, compact_tbl, extra_cls = 86.0, 51.0, True, True, " g1-dense"
    elif grp_num == 2:
        left_w, max_h, compact_steps, compact_tbl, extra_cls = 108.0, 64.0, True, True, " g2-dense"
    elif grp_num == 3:
        left_w, max_h, compact_steps, compact_tbl, extra_cls = 96.0, 68.0, True, True, " g3-dense"
    elif grp_num == 4:
        left_w, max_h, compact_steps, compact_tbl, extra_cls = 112.0, 80.0, True, False, ""
    elif grp_num == 5:
        left_w, max_h, compact_steps, compact_tbl, extra_cls = 110.0, 80.0, True, False, ""
    else:
        left_w, max_h, compact_steps, compact_tbl, extra_cls = 110.0, 82.0, True, False, ""

    ih = min(left_w / asp, max_h)
    iw = ih * asp

    rh_left = "■  Modus 4 · Latent Lab"
    rh_right = plain_md(qg["navigation"]["de"])
    rf_right = f'Vertiefung: Handbuch (V. 1.0, {date_de}), {plain_md(qg["further_reading"]["de"])}'

    rows_html = ""
    for nm, med, desc in instruments:
        rows_html += (
            f'<tr><td class="inm">{inline(nm)}</td>'
            f'<td class="imed">{inline(med)}</td>'
            f'<td class="idesc">{inline(desc)}</td></tr>'
        )
    tbl_cls = "itbl compact" if compact_tbl else "itbl"
    bm_label = f"Gruppe {grp_num} · {title}"

    return f'''<section class="page ch4{extra_cls}" id="p{page_num}">
<div class="phead">
  <div class="pkick">Latent Lab<br>Gruppe {grp_num} von 6</div>
  <div class="ptbox">
    <h1 class="ptitle bml2" data-rh="{esc(rh_left)}" data-sec="{esc(rh_right)}" data-vf="{esc(rf_right)}" data-bm="{esc(bm_label)}">{esc(title)}</h1>
    <p class="psub">{n_inst} Instrumente · {esc(qg["subtitle"]["de"])}</p>
  </div>
</div>
<div class="grid2 ll-grid" style="--lw:{iw:.1f}mm">
  <div class="col-left" style="width:{iw:.1f}mm">
    <figure class="fig-hero">
      <img src="{esc(str(img_path))}" alt="{esc(qg["figure_alt"]["de"])}" style="width:{iw:.1f}mm;height:{ih:.1f}mm">
      <figcaption class="cap">{inline(qg["figure_caption"]["de"])}</figcaption>
    </figure>
  </div>
  <div class="col-right">
    <p class="intro">{inline(qg["intro"]["de"])}</p>
    <div class="kick sec-kick">Bedienung</div>
    {steps_html(qg["steps"], compact=compact_steps)}
  </div>
</div>
<div class="inst-wrap">
  <div class="kick sec-kick">Instrumente ({n_inst})</div>
  <table class="{tbl_cls}"><tbody>{rows_html}</tbody></table>
</div>
</section>'''


def build_css(fonts: dict[str, Path], work: Path) -> str:
    ff = ""
    for fam, w, st, name, _src, _loc in FONT_FACES:
        ff += f'@font-face{{font-family:{fam};font-weight:{w};font-style:{st};src:url("{fonts[name]}")}}\n'

    pages = ""
    for k in ORDER:
        c = CHAPTERS[k]
        bg = make_tab_svg(k, work)
        pages += (
            f'@page ch{k}{{background:url("{bg}") no-repeat -{M_OUT}mm -{TOP}mm;background-size:{PAGE_W}mm {PAGE_H}mm;'
            f'@top-left{{color:{c["dark"]}}}}}\n'
            f'section.ch{k}{{page:ch{k}}}\n'
            f'.ch{k} .pkick,.ch{k} .kick,.ch{k} .inm{{color:{c["dark"]}}}\n'
            f'.ch{k} .kick.g{{color:{INK2}}}\n'
            f'.ch{k} .phead{{border-bottom-color:{RULE}}} .ch{k} .phead::after{{background:{c["base"]}}}\n'
            f'.ch{k} .mk{{background:{c["dark"]}}}\n'
            f'.ch{k} .front-box{{border-top-color:{c["base"]}}}\n'
            f'.ch{k} .itbl{{border-top-color:{c["base"]}}}\n'
        )

    body = f'''
@page{{size:{PAGE_W}mm {PAGE_H}mm;margin:{TOP}mm {M_OUT}mm {BOTTOM}mm {M_OUT}mm;
 @top-left{{content:string(chap,first);font:600 9pt HbSans;text-align:left;vertical-align:bottom;padding-bottom:7mm;white-space:nowrap}}
 @top-right{{content:string(sec,first);font:400 8.5pt HbSans;color:{INK2};text-align:right;vertical-align:bottom;padding-bottom:7mm;white-space:nowrap}}
 @bottom-left{{content:counter(page) "  ·  ATELIER · Kurzanleitung";font:400 8.5pt HbSans;color:{INK2};text-align:left;vertical-align:top;padding-top:5.2mm;white-space:nowrap}}
 @bottom-right{{content:string(vf,first);font:400 8pt HbSans;color:{INK2};text-align:right;vertical-align:top;padding-top:5.4mm;white-space:nowrap}}
}}
@page cover{{margin:0;
 @top-left{{content:none}} @top-right{{content:none}} @bottom-left{{content:none}} @bottom-right{{content:none}}}}
{pages}
*{{box-sizing:border-box}}
html{{font-family:HbSerifText,serif;font-size:9.2pt;line-height:12.8pt;color:{INK};hyphens:auto;-webkit-hyphens:auto;hyphenate-character:"-"}}
body{{margin:0;background:#FFFFFF}}
p{{margin:0 0 1.7mm 0}}
b{{font-family:HbSans,sans-serif;font-weight:600;font-size:0.97em}}
em{{font-style:italic}}
code{{font-family:HbMono,monospace;font-size:0.88em;background:transparent;padding:0;hyphens:none}}
a{{color:inherit;text-decoration:none}}
h1,h2,h3,h4{{bookmark-level:none}}
.kick{{font:600 8pt/10.5pt HbSans;letter-spacing:0.08em;text-transform:uppercase}}
.kick.g{{color:{INK2}}}
.sec-kick{{margin:0 0 1.6mm 0}}

/* ---- Cover (identical geometry to build_handbuch_neusatz.py) ---- */
section.cover{{page:cover;position:relative;width:{PAGE_W}mm;height:{PAGE_H}mm;overflow:hidden}}
.cover .band{{position:absolute;left:0;top:0;width:{PAGE_W}mm;background:#080A0B}}
.cover .hero{{position:absolute;left:0;top:0;width:{PAGE_W}mm}}
.ctab{{position:absolute;left:{PAGE_W - 9}mm;width:9mm;color:#FFFFFF;font:700 12pt HbSans;text-align:center}}
.cover .lab{{position:absolute;left:{M_OUT}mm;top:8mm;height:5.2mm}}
.cover .cl{{position:absolute;left:{M_OUT}mm;width:150mm}}
.cover .ctitle{{font:700 30pt/34pt HbSans;margin:0 0 3mm 0;color:{INK};letter-spacing:-0.01em;bookmark-level:none}}
.cover .cver{{font:400 10pt/13.5pt HbSans;color:{INK2};margin:0}}
.cover .clogos{{position:absolute;left:{M_OUT}mm;top:{PAGE_H - 48}mm;width:150mm}}
.cover .clogos img{{margin-right:7mm;vertical-align:middle}}
.cover .cfund{{position:absolute;left:{M_OUT}mm;top:{PAGE_H - 30}mm;width:150mm;font:400 8.5pt/11.5pt HbSans;color:{INK2}}}
.cover .cfund p{{margin:0}}
.cover .creg{{position:absolute;left:{CONTENT_L + COL_W + GUT}mm;width:{COL_W}mm}}
.cover .creg .kick{{margin-bottom:1.6mm}}
.rg{{display:flex;align-items:center;border-top:0.3mm solid #E6E8EC;padding:2.1mm 0;gap:3.2mm}}
.rb{{flex:0 0 7mm;width:7mm;height:7mm;color:#FFFFFF;font:700 9.5pt/7mm HbSans;text-align:center;display:block}}
.rt{{flex:1 1 auto;display:block;min-width:0}}
.rn{{display:block;font:600 10.5pt/12.5pt HbSans;color:{INK}}}
.rs{{display:block;font:400 8.2pt/10.5pt HbSans;color:{INK2};margin-top:0.3mm}}
.rpg{{flex:0 0 auto;font:600 8.5pt/11pt HbSans;color:{INK2};white-space:nowrap}}

/* ---- Content pages ---- */
section.page{{break-before:page;width:{FULL_W}mm;min-height:{CONTENT_H - 0.5:.1f}mm;display:flex;flex-direction:column}}
.phead{{position:relative;display:flex;align-items:flex-end;gap:{GUT}mm;padding-bottom:2.2mm;margin-bottom:3mm;border-bottom:0.3mm solid {RULE};flex:0 0 auto}}
.phead::after{{content:"";position:absolute;left:0;bottom:-0.85mm;width:{MCOL}mm;height:1.4mm}}
.pkick{{flex:0 0 {MCOL}mm;width:{MCOL}mm;text-align:right;font:600 8pt/10.2pt HbSans;letter-spacing:0.06em;text-transform:uppercase}}
.ptbox{{flex:1 1 auto;min-width:0}}
.ptitle{{font:700 18pt/20.5pt HbSans;margin:0;color:{INK};string-set:chap attr(data-rh),sec attr(data-sec),vf attr(data-vf);bookmark-level:1;bookmark-label:attr(data-bm)}}
.ptitle.bml2{{bookmark-level:2}}
.psub{{font:italic 400 9.3pt/11.8pt HbSans;color:{INK2};margin:0.4mm 0 0 0}}

/* ---- Flex two-column grids (0 layout tables per K8) ---- */
.grid2{{display:flex;gap:{GUT}mm;align-items:flex-start;flex:0 0 auto}}
.mode-grid .col-right{{flex:1 1 auto;min-width:0}}
.p2-grid .col-left{{flex:0 0 144mm;width:144mm}}
.p2-grid .col-right{{flex:1 1 auto;min-width:0}}
.ll-grid .col-left{{flex:0 0 auto}}
.ll-grid .col-right{{flex:1 1 auto;min-width:0}}

.intro{{font-size:9.1pt;line-height:12.7pt;margin:0 0 2.4mm 0}}
.mode-tight .intro{{font-size:8.7pt;line-height:12pt;margin:0 0 2mm 0}}
.p2-grid .intro{{font-size:8.9pt;line-height:12.2pt;margin:0 0 2.2mm 0}}
.ll-grid .intro{{font-size:8.7pt;line-height:12pt;margin:0 0 1.9mm 0}}

.g1-dense .phead{{padding-bottom:1.7mm;margin-bottom:2mm}}
.g1-dense .ll-grid .intro{{font-size:8.35pt;line-height:11.2pt;margin:0 0 1.4mm 0}}
.g1-dense .step.compact{{margin:0 0 1.05mm 0}}
.g1-dense .step.compact p{{font-size:8.05pt;line-height:10.7pt}}
.g1-dense .cap{{font-size:7.6pt;line-height:10pt}}
.g1-dense .inst-wrap{{padding-top:1.3mm}}
.g1-dense table.itbl.compact td{{padding:0.55mm 2.3mm 0.55mm 0}}
.g1-dense table.itbl.compact td.inm{{width:37mm;font-size:7.7pt;line-height:9.6pt}}
.g1-dense table.itbl.compact td.imed{{width:24mm;font-size:7.35pt;line-height:9.5pt}}
.g1-dense table.itbl.compact td.idesc{{font-size:7.65pt;line-height:9.75pt}}
.g3-dense .phead{{padding-bottom:1.8mm;margin-bottom:2.1mm}}
.g3-dense .ll-grid .intro{{font-size:8.45pt;line-height:11.5pt;margin:0 0 1.5mm 0}}
.g3-dense .step.compact{{margin:0 0 1.15mm 0}}
.g3-dense .step.compact p{{font-size:8.15pt;line-height:10.9pt}}
.g3-dense table.itbl.compact td.inm{{width:44mm}}
.g3-dense table.itbl.compact td.imed{{width:18mm}}

.g2-dense .phead{{padding-bottom:1.8mm;margin-bottom:2.2mm}}
.g2-dense .ll-grid .intro{{font-size:8.5pt;line-height:11.6pt;margin:0 0 1.6mm 0}}
.g2-dense .step.compact{{margin:0 0 1.25mm 0}}
.g2-dense .step.compact p{{font-size:8.25pt;line-height:11.1pt}}
.g2-dense .inst-wrap{{padding-top:1.5mm}}

/* ---- Figures ---- */
figure.fig-hero{{margin:0}}
figure.fig-hero img{{display:block;border:0.25mm solid #C8CDD6;background:#080A0B}}
figure.fig-hero .cap{{margin-top:1.3mm}}
figure.fig-side{{display:flex;gap:3.8mm;align-items:flex-start;margin:0 0 2.4mm 0}}
figure.fig-side .fig-im{{flex:0 0 auto}}
figure.fig-side img{{display:block;border:0.25mm solid #C8CDD6;background:#080A0B}}
figure.fig-side .cap{{flex:1 1 auto;min-width:0}}
.cap{{font:400 7.9pt/10.5pt HbSans;color:{INK2};hyphens:auto}}

/* ---- Steps (Bedienung) ---- */
.step{{margin:0 0 2.2mm 0}}
.step:last-child{{margin-bottom:0}}
.step .sh{{display:flex;align-items:center;gap:1.8mm;margin:0 0 0.5mm 0}}
.step .sl{{font:600 9pt/11.8pt HbSans;color:{INK}}}
.step p{{margin:0;font-size:8.85pt;line-height:12.2pt}}
.step.compact{{margin:0 0 1.45mm 0}}
.step.compact .sh{{margin:0 0 0.3mm 0}}
.step.compact .sl{{font:600 8.45pt/10.8pt HbSans;color:{INK}}}
.step.compact p{{font-size:8.3pt;line-height:11.3pt}}
.mk{{flex:0 0 4.1mm;width:4.1mm;height:4.1mm;border-radius:2.05mm;color:#FFFFFF;font:700 7.3pt/4.1mm HbSans;text-align:center;display:inline-block}}
.step.compact .mk{{flex:0 0 3.7mm;width:3.7mm;height:3.7mm;border-radius:1.85mm;font:700 6.9pt/3.7mm HbSans}}

/* ---- Page 2 project & funding box ---- */
.front-box{{border-top:0.5mm solid;padding-top:1.6mm;margin-top:0.8mm}}
.front-box .kick{{margin-bottom:1mm}}
.front-box p{{font:400 7.7pt/10.5pt HbSans;color:{INK};margin:0 0 1.2mm 0}}
.front-box p:last-child{{margin-bottom:0}}

/* ---- Latent Lab structured data table (Instrumente) ---- */
.inst-wrap{{margin-top:auto;padding-top:1.8mm;flex:0 0 auto}}
.inst-wrap .sec-kick{{margin-bottom:0.9mm}}
table.itbl{{width:{FULL_W}mm;border-collapse:collapse;table-layout:fixed;border-top:0.55mm solid;border-bottom:0.3mm solid {RULE}}}
table.itbl tr{{border-top:0.25mm solid #E6E8EC}}
table.itbl tr:first-child{{border-top:none}}
table.itbl td{{vertical-align:top;padding:1.05mm 2.4mm 1.05mm 0}}
table.itbl td.inm{{width:42mm;font:600 8.2pt/10.6pt HbSans;padding-right:2.4mm}}
table.itbl td.imed{{width:40mm;font:italic 400 7.7pt/10.4pt HbSans;color:{INK2};padding-right:2.8mm}}
table.itbl td.idesc{{font:400 8.25pt/10.8pt HbSerifText;color:{INK};padding-right:0}}
table.itbl.compact td{{padding:0.65mm 2.3mm 0.65mm 0}}
table.itbl.compact td.inm{{font-size:7.95pt;line-height:10pt}}
table.itbl.compact td.imed{{font-size:7.5pt;line-height:9.8pt}}
table.itbl.compact td.idesc{{font-size:7.95pt;line-height:10.2pt}}
'''
    return ff + re.sub(r"\b(HbSans|HbSerifText|HbSerifDisplay)\b", r"\1,HbMono", body)


def measure_overflow(doc) -> list[dict]:
    """Check whether any content page overflows its 170 mm content box."""
    MM = 96 / 25.4
    issues = []

    def walk(b):
        yield b
        for c in getattr(b, "children", None) or []:
            yield from walk(c)

    for pi, pg in enumerate(doc.pages):
        if pi == 0:
            continue
        sec_box = None
        for b in walk(pg._page_box):
            el = getattr(b, "element", None)
            if el is not None and el.tag == "section":
                sec_box = b
                break
        if sec_box is None:
            continue
        page_bot = (TOP + CONTENT_H) * MM
        max_child_bot = TOP * MM
        for b in walk(sec_box):
            if b is sec_box:
                continue
            name = type(b).__name__
            if name in ("LineBox",) or "Replaced" in name:
                max_child_bot = max(max_child_bot, b.position_y + b.height)
        free_mm = (page_bot - max_child_bot) / MM
        issues.append({"page": pi + 1, "free_mm": round(free_mm, 2), "overflow": free_mm < -0.1})
    return issues


def load_ssot_inputs(ssot_dir: Path) -> tuple[dict, list[dict], dict[str, dict]]:
    platform = yaml.safe_load((ssot_dir / "platform.yaml").read_text("utf-8"))
    groups = []
    for fp in sorted((ssot_dir / "groups").glob("0[1-6]_*.yaml")):
        groups.append(yaml.safe_load(fp.read_text("utf-8")))
    groups.sort(key=lambda g: g["group_index"])
    places_by_num: dict[str, dict] = {}
    for fp in sorted((ssot_dir / "places").glob("*.yaml")):
        d = yaml.safe_load(fp.read_text("utf-8"))
        places_by_num[str(d["number"]).zfill(2)] = d
    return platform, groups, places_by_num


def build_pdf(ssot_dir: Path, handbook_dir: Path, md_path: Path, out_pdf: Path, report_path: Path | None = None) -> dict:
    platform, groups, places_by_num = load_ssot_inputs(ssot_dir)
    date_de = format_de_date(platform["version"])
    expected_sha = hashlib.sha256(md_path.read_bytes()).hexdigest()

    pages_html = [
        build_cover_html(platform, handbook_dir),
        build_page2_html(platform, handbook_dir),
        build_mode_page_html(places_by_num["02"]["quick_guide"], date_de, handbook_dir),
        build_mode_page_html(places_by_num["03"]["quick_guide"], date_de, handbook_dir),
        build_mode_page_html(places_by_num["01"]["quick_guide"], date_de, handbook_dir),
        build_mode_page_html(places_by_num["05"]["quick_guide"], date_de, handbook_dir),
        *[build_ll_group_page_html(g, places_by_num, date_de, handbook_dir) for g in groups],
        build_mode_page_html(places_by_num["04"]["quick_guide"], date_de, handbook_dir),
    ]

    with tempfile.TemporaryDirectory(prefix="kurzanleitung_build_") as tmp:
        work = Path(tmp)
        fonts = prepare_fonts(handbook_dir / "fonts", work)
        css = build_css(fonts, work)
        doc_html = (
            '<!doctype html><html lang="de"><head><meta charset="utf-8">'
            f'<title>{esc(platform["quick_guide"]["doc_title"]["de"])}</title>'
            '<meta name="author" content="Prof. Dr. Benjamin Jörissen · UCDCAE AI LAB · UNESCO Chair in Digital Culture and Arts in Education (FAU Erlangen-Nürnberg)">'
            f'<meta name="keywords" content="ATELIER, Kurzanleitung, A4-quer, ssot_sha256:{expected_sha}">'
            f'<style>{css}</style></head><body>'
            + "\n".join(pages_html)
            + '</body></html>'
        )

        plain_text = re.sub(r"<style>.*?</style>", "", doc_html, flags=re.S)
        plain_text = html.unescape(re.sub(r"<[^>]+>", " ", plain_text))
        found_forbidden = {f: plain_text.count(f) for f in FORBIDDEN_IN_KURZANLEITUNG if plain_text.count(f) > 0}
        table_count = doc_html.count("<table ")

        import weasyprint
        doc = weasyprint.HTML(string=doc_html, base_url=str(handbook_dir)).render()
        geom = measure_overflow(doc)

        doc.metadata.title = platform["quick_guide"]["doc_title"]["de"]
        doc.metadata.authors = ["Prof. Dr. Benjamin Jörissen · UNESCO Chair in Digital Culture and Arts in Education (FAU Erlangen-Nürnberg)"]
        doc.metadata.keywords = ["ATELIER", "Kurzanleitung", "A4-quer", f"ssot_sha256:{expected_sha}"]
        doc.write_pdf(str(out_pdf))

    assert read_pdf_ssot_sha256(out_pdf) == expected_sha, "Kurzanleitung PDF ssot_sha256 metadata mismatch"
    report = {
        "pages": len(doc.pages),
        "page_size_pt": [round(doc.pages[0].width * 72 / 96, 2), round(doc.pages[0].height * 72 / 96, 2)],
        "pdf_bytes": out_pdf.stat().st_size,
        "pdf_sha256": hashlib.sha256(out_pdf.read_bytes()).hexdigest(),
        "ssot_sha256": expected_sha,
        "data_tables_only": table_count,
        "found_forbidden": found_forbidden,
        "page_geometry": geom,
    }
    if report_path:
        report_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    return report


def check_pdf(md_path: Path, pdf_path: Path) -> int:
    if not md_path.is_file():
        print(f"Missing {md_path}", file=sys.stderr)
        return 1
    if not pdf_path.is_file():
        print(f"Missing {pdf_path}", file=sys.stderr)
        return 1
    expected_sha = hashlib.sha256(md_path.read_bytes()).hexdigest()
    actual_sha = read_pdf_ssot_sha256(pdf_path)
    if actual_sha != expected_sha:
        print(f"{pdf_path.name} ssot_sha256 ({actual_sha}) != {md_path.name} ({expected_sha})", file=sys.stderr)
        return 1
    reader = pypdf.PdfReader(str(pdf_path))
    if len(reader.pages) != 13:
        print(f"{pdf_path.name} has {len(reader.pages)} pages, expected 13", file=sys.stderr)
        return 1
    mb = reader.pages[0].mediabox
    w_pt, h_pt = float(mb.width), float(mb.height)
    if not (abs(w_pt - 841.89) < 2.0 and abs(h_pt - 595.28) < 2.0):
        print(f"{pdf_path.name} page size is {w_pt:.2f}x{h_pt:.2f} pt, expected A4 landscape", file=sys.stderr)
        return 1
    print(f"Kurzanleitung PDF check OK: {pdf_path.name} ({len(reader.pages)} pages A4 landscape, ssot_sha256:{expected_sha[:12]}).")
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--check", action="store_true", help="Verify PDF page count, A4 landscape size and ssot_sha256.")
    ap.add_argument("--ssot-dir", type=Path, default=SSOT_DIR)
    ap.add_argument("--handbook-dir", type=Path, default=HANDBUCH_DIR)
    ap.add_argument("--md", type=Path, default=KURZANLEITUNG_MD)
    ap.add_argument("--out", type=Path, default=PDF_OUT)
    ap.add_argument("--report", type=Path)
    args = ap.parse_args(argv)

    if args.check:
        return check_pdf(args.md, args.out)

    report = build_pdf(args.ssot_dir, args.handbook_dir, args.md, args.out, args.report)
    print(json.dumps(report, indent=2, ensure_ascii=False))
    if report["pages"] != 13 or report["data_tables_only"] != 6 or report["found_forbidden"] or any(g["overflow"] for g in report["page_geometry"]):
        print("Kurzanleitung PDF build FAILED quality/geometry gate!", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
