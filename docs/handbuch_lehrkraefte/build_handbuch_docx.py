#!/usr/bin/env python3
"""Deterministic pure-Python DOCX builder for ATELIER_Handbuch_fuer_Lehrkraefte.docx.

Reads docs/handbuch_lehrkraefte/HANDBUCH.md (generated from docs/ssot/) and writes
docs/handbuch_lehrkraefte/ATELIER_Handbuch_fuer_Lehrkraefte.docx using python-docx
without external binary dependencies (no pandoc required).

Stamps `ssot_sha256:<hex>` and `figures:<n>` into `core_properties.keywords` so
`build_from_ssot.py --check` and `test_ssot_consolidation.py` verify provenance against
HANDBUCH.md and the number of embedded figures (`word/media/*`).
"""
from __future__ import annotations

import argparse
import hashlib
import io
import re
import sys
import xml.etree.ElementTree as ET
import zipfile
from datetime import datetime, timezone
from pathlib import Path

import docx
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.opc.constants import RELATIONSHIP_TYPE as RT
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Mm, Pt, RGBColor
from PIL import Image

HERE = Path(__file__).resolve().parent
DEFAULT_MD = HERE / "HANDBUCH.md"
DEFAULT_DOCX = HERE / "ATELIER_Handbuch_fuer_Lehrkraefte.docx"

FIXED_TS = datetime(2026, 11, 30, 0, 0, tzinfo=timezone.utc)
FIXED_ZIP_DATE_TIME = (2026, 11, 30, 0, 0, 0)
CONTENT_TYPES_ENTRY = "[Content_Types].xml"

# Figure block format, identical to build_handbuch_pdf.py FIGURE_MD_RE:
#   ![<alt>](abbildungen/<file>)
#   <blank line>
#   **Abb. <ch>.<seq> · <label>:** *<caption>*
FIGURE_MD_RE = re.compile(
    r"^!\[(?P<alt>[^\]\n]*)\]\((?P<file>abbildungen/[A-Za-z0-9_.-]+)\)\n\n"
    r"\*\*Abb\. (?P<ch>[IVX]+|\d+)\.(?P<seq>\d+) · (?P<label>[^\n]+?):\*\* \*(?P<caption>[^\n]+)\*(?=\n|$)",
    re.M,
)
FIGURE_IMG_LINE_RE = re.compile(r"^!\[(?P<alt>[^\]\n]*)\]\((?P<file>abbildungen/[A-Za-z0-9_.-]+)\)$")
FIGURE_CAPTION_LINE_RE = re.compile(
    r"^\*\*Abb\. (?P<ch>[IVX]+|\d+)\.(?P<seq>\d+) · (?P<label>[^\n]+?):\*\* \*(?P<caption>[^\n]+)\*$"
)
CODE_SPAN_RE = re.compile(r"`([^`\n]+)`")

# AI-Literacy box, identical to build_handbuch_pdf.py AILIT_BOX_MD_RE:
#   <!-- ailit-box -->
#   > <one paragraph>
#   <!-- /ailit-box -->
AILIT_BOX_OPEN = "<!-- ailit-box -->"
AILIT_BOX_CLOSE = "<!-- /ailit-box -->"
AILIT_BOX_COUNT = 11  # Vorspann, chapters 1, 2, 3 and 5, Latent Lab groups 1 to 6

FIGURE_MAX_W_MM = 170.0
FIGURE_MAX_H_MM = 134.0

CORE_NS = {"cp": "http://schemas.openxmlformats.org/package/2006/metadata/core-properties"}

INLINE_TOKEN_RE = re.compile(
    r"(`[^`]+`)"
    r"|(\[[^\]]+\]\([^)]+\))"
    r"|(\*\*\*[^*]+?\*\*\*)"
    r"|(\*\*[^*]+?\*\*)"
    r"|(\*[^*\s][^*]*?\*|\*[^*\s]\*)"
)


def count_md_figures(md_text: str) -> int:
    """Number of figure blocks in HANDBUCH.md (same format as build_handbuch_pdf.py)."""
    return len(FIGURE_MD_RE.findall(md_text))


def read_docx_provenance(docx_path: Path) -> tuple[str | None, int | None, int]:
    """Return (ssot_sha256, figures from metadata, number of word/media/* entries).

    Reads docProps/core.xml directly from the zip, without loading the document.
    """
    if not docx_path.exists():
        return None, None, 0
    try:
        with zipfile.ZipFile(docx_path) as zf:
            media_count = sum(
                1 for name in zf.namelist() if name.startswith("word/media/") and not name.endswith("/")
            )
            core_xml = zf.read("docProps/core.xml")
    except (zipfile.BadZipFile, KeyError, OSError):
        return None, None, 0
    try:
        root = ET.fromstring(core_xml)
    except ET.ParseError:
        return None, None, media_count
    kw_el = root.find("cp:keywords", CORE_NS)
    kw = (kw_el.text or "") if kw_el is not None else ""
    m_sha = re.search(r"ssot_sha256:([0-9a-f]{64})", kw)
    m_fig = re.search(r"figures:(\d+)", kw)
    return (
        m_sha.group(1) if m_sha else None,
        int(m_fig.group(1)) if m_fig else None,
        media_count,
    )


def read_docx_ssot_sha256(docx_path: Path) -> str | None:
    return read_docx_provenance(docx_path)[0]


def _add_hyperlink(
    paragraph,
    text: str,
    url: str,
    *,
    size_pt: float = 10.5,
    bold: bool = False,
    italic: bool = False,
) -> None:
    part = paragraph.part
    r_id = part.relate_to(url, RT.HYPERLINK, is_external=True)
    hyperlink = OxmlElement("w:hyperlink")
    hyperlink.set(qn("r:id"), r_id)

    new_run = OxmlElement("w:r")
    rPr = OxmlElement("w:rPr")
    rFonts = OxmlElement("w:rFonts")
    rFonts.set(qn("w:ascii"), "Calibri")
    rFonts.set(qn("w:hAnsi"), "Calibri")
    rPr.append(rFonts)
    if bold:
        rPr.append(OxmlElement("w:b"))
    if italic:
        rPr.append(OxmlElement("w:i"))
    color = OxmlElement("w:color")
    color.set(qn("w:val"), "1D4ED8")
    rPr.append(color)
    u = OxmlElement("w:u")
    u.set(qn("w:val"), "single")
    rPr.append(u)
    sz = OxmlElement("w:sz")
    sz.set(qn("w:val"), str(int(round(size_pt * 2))))
    rPr.append(sz)
    new_run.append(rPr)

    t_el = OxmlElement("w:t")
    if text.startswith(" ") or text.endswith(" "):
        t_el.set(qn("xml:space"), "preserve")
    t_el.text = text
    new_run.append(t_el)
    hyperlink.append(new_run)
    paragraph._p.append(hyperlink)


def _find_closing_delim(s: str, start: int, delim: str) -> int:
    """Find matching `**` or `*` delimiter skipping backtick spans and links."""
    dlen = len(delim)
    i = start
    n = len(s)
    while i <= n - dlen:
        if s[i] == "`":
            end_code = s.find("`", i + 1)
            if end_code != -1:
                i = end_code + 1
                continue
        if s[i] == "[":
            m_lnk = re.match(r"^\[[^\]]+\]\([^)]+\)", s[i:])
            if m_lnk:
                i += m_lnk.end()
                continue
        if dlen == 1 and s.startswith("**", i):
            end_b = _find_closing_delim(s, i + 2, "**")
            if end_b != -1:
                i = end_b + 2
                continue
        if s.startswith(delim, i):
            if dlen == 1 and s.startswith("**", i):
                i += 2
                continue
            if i > start and not s[i - 1].isspace():
                return i
            if i > start and dlen == 2:
                return i
        i += 1
    return -1


def _append_inline_runs(
    paragraph,
    text: str,
    *,
    base_size_pt: float = 10.5,
    base_color_hex: str = "1E293B",
    default_bold: bool = False,
    default_italic: bool = False,
    bold_color_hex: str | None = None,
    italic_color_hex: str | None = None,
) -> None:
    base_rgb = RGBColor.from_string(base_color_hex)
    bold_rgb = RGBColor.from_string(bold_color_hex) if bold_color_hex else base_rgb
    italic_rgb = RGBColor.from_string(italic_color_hex) if italic_color_hex else base_rgb

    def emit_plain(chunk: str) -> None:
        if not chunk:
            return
        r = paragraph.add_run(chunk)
        r.font.name = "Calibri"
        r.font.size = Pt(base_size_pt)
        r.font.bold = default_bold
        r.font.italic = default_italic
        if default_bold:
            r.font.color.rgb = bold_rgb
        elif default_italic:
            r.font.color.rgb = italic_rgb
        else:
            r.font.color.rgb = base_rgb

    i = 0
    n = len(text)
    buf: list[str] = []

    while i < n:
        ch = text[i]
        if ch == "`":
            end_c = text.find("`", i + 1)
            if end_c != -1:
                emit_plain("".join(buf))
                buf.clear()
                r = paragraph.add_run(text[i + 1:end_c])
                r.font.name = "Menlo"
                r.font.size = Pt(max(base_size_pt - 1.2, 6.8))
                r.font.bold = default_bold
                r.font.italic = False
                r.font.color.rgb = RGBColor(0x0F, 0x17, 0x2A)
                i = end_c + 1
                continue
        if ch == "[":
            m_lnk = re.match(r"^\[([^\]]+)\]\(([^)]+)\)", text[i:])
            if m_lnk:
                emit_plain("".join(buf))
                buf.clear()
                lbl_clean = re.sub(r"\*+", "", m_lnk.group(1))
                _add_hyperlink(
                    paragraph,
                    lbl_clean,
                    m_lnk.group(2),
                    size_pt=base_size_pt,
                    bold=default_bold,
                    italic=default_italic,
                )
                i += m_lnk.end()
                continue
        if text.startswith("***", i) and i + 3 < n and not text[i + 3].isspace():
            end_bi = _find_closing_delim(text, i + 3, "***")
            if end_bi != -1:
                emit_plain("".join(buf))
                buf.clear()
                _append_inline_runs(
                    paragraph,
                    text[i + 3:end_bi],
                    base_size_pt=base_size_pt,
                    base_color_hex=base_color_hex,
                    default_bold=True,
                    default_italic=True,
                    bold_color_hex=bold_color_hex,
                    italic_color_hex=italic_color_hex,
                )
                i = end_bi + 3
                continue
        if text.startswith("**", i) and i + 2 < n and not text[i + 2].isspace():
            end_b = _find_closing_delim(text, i + 2, "**")
            if end_b != -1:
                emit_plain("".join(buf))
                buf.clear()
                _append_inline_runs(
                    paragraph,
                    text[i + 2:end_b],
                    base_size_pt=base_size_pt,
                    base_color_hex=base_color_hex,
                    default_bold=True,
                    default_italic=default_italic,
                    bold_color_hex=bold_color_hex,
                    italic_color_hex=italic_color_hex,
                )
                i = end_b + 2
                continue
        if ch == "*" and not text.startswith("**", i) and i + 1 < n and not text[i + 1].isspace():
            end_it = _find_closing_delim(text, i + 1, "*")
            if end_it != -1:
                emit_plain("".join(buf))
                buf.clear()
                _append_inline_runs(
                    paragraph,
                    text[i + 1:end_it],
                    base_size_pt=base_size_pt,
                    base_color_hex=base_color_hex,
                    default_bold=default_bold,
                    default_italic=True,
                    bold_color_hex=bold_color_hex,
                    italic_color_hex=italic_color_hex,
                )
                i = end_it + 1
                continue
        buf.append(ch)
        i += 1

    emit_plain("".join(buf))


def _tune_style(
    doc: docx.Document,
    style_name: str,
    *,
    font_name: str = "Calibri",
    size_pt: float = 10.5,
    bold: bool | None = None,
    italic: bool | None = None,
    color_hex: str = "1E293B",
    space_before: float = 0.0,
    space_after: float = 4.5,
    line_spacing: float = 1.22,
    keep_with_next: bool | None = None,
) -> None:
    if style_name not in doc.styles:
        return
    st = doc.styles[style_name]
    if getattr(st, "font", None) is not None:
        st.font.name = font_name
        st.font.size = Pt(size_pt)
        if bold is not None:
            st.font.bold = bold
        if italic is not None:
            st.font.italic = italic
        st.font.color.rgb = RGBColor.from_string(color_hex)
    if getattr(st, "paragraph_format", None) is not None:
        pf = st.paragraph_format
        pf.space_before = Pt(space_before)
        pf.space_after = Pt(space_after)
        pf.line_spacing = line_spacing
        if keep_with_next is not None:
            pf.keep_with_next = keep_with_next


def _set_cell_bg(cell, hex_color: str) -> None:
    cell._tc.get_or_add_tcPr().append(parse_xml(f'<w:shd {nsdecls("w")} w:fill="{hex_color}"/>'))


def _style_table_frame(table, top_pad: int, bottom_pad: int, left_pad: int, right_pad: int) -> None:
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    tblPr = table._tbl.tblPr
    tblPr.append(
        parse_xml(
            f'<w:tblBorders {nsdecls("w")}>'
            f'<w:top w:val="single" w:sz="4" w:space="0" w:color="CBD5E1"/>'
            f'<w:bottom w:val="single" w:sz="6" w:space="0" w:color="94A3B8"/>'
            f'<w:insideH w:val="single" w:sz="4" w:space="0" w:color="CBD5E1"/>'
            f'<w:left w:val="none"/><w:right w:val="none"/>'
            f'<w:insideV w:val="single" w:sz="2" w:space="0" w:color="E2E8F0"/>'
            f"</w:tblBorders>"
        )
    )
    tblPr.append(
        parse_xml(
            f'<w:tblCellMar {nsdecls("w")}>'
            f'<w:top w:w="{top_pad}" w:type="dxa"/>'
            f'<w:bottom w:w="{bottom_pad}" w:type="dxa"/>'
            f'<w:left w:w="{left_pad}" w:type="dxa"/>'
            f'<w:right w:w="{right_pad}" w:type="dxa"/>'
            f"</w:tblCellMar>"
        )
    )


def _normalize_matrix2_cell(val: str) -> str:
    val = val.strip()
    if "*" in val:
        toks = re.findall(r"\*\*[BIA]\*\*|\*[BIA]\*", val)
        if toks and "".join(toks) == val:
            return " ".join(toks)
    return val


def _render_pipe_table(doc: docx.Document, table_lines: list[str]) -> None:
    rows_raw = []
    for idx, ln in enumerate(table_lines):
        cells = [c.strip() for c in ln.strip().strip("|").split("|")]
        if idx == 1 and all(re.match(r"^:?-{2,}:?$", c) for c in cells):
            continue
        rows_raw.append(cells)
    if not rows_raw:
        return
    ncols = len(rows_raw[0])
    tbl = doc.add_table(rows=len(rows_raw), cols=ncols)

    if ncols == 6:
        col_widths = [Mm(22), Mm(88), Mm(15), Mm(15), Mm(14), Mm(16)]
        _style_table_frame(tbl, 55, 55, 75, 75)
        for r_i, cells in enumerate(rows_raw):
            first_plain = re.sub(r"\*+", "", cells[0]).strip()
            is_domain = first_plain in ("Engage", "Create", "Manage", "Shape") and not cells[1].strip()
            is_sum = first_plain in ("Summe", "Darüber")
            for c_i in range(ncols):
                val = cells[c_i] if c_i < len(cells) else ""
                cell = tbl.rows[r_i].cells[c_i]
                cell.width = col_widths[c_i]
                cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
                if r_i == 0:
                    _set_cell_bg(cell, "1E3A5F")
                elif is_domain:
                    _set_cell_bg(cell, "E2E8F0")
                elif is_sum:
                    _set_cell_bg(cell, "F1F5F9")
                elif r_i % 2 == 1:
                    _set_cell_bg(cell, "F8FAFC")
                cp = cell.paragraphs[0]
                cp.paragraph_format.space_before = Pt(0)
                cp.paragraph_format.space_after = Pt(0)
                cp.paragraph_format.line_spacing = 1.08
                if c_i >= 2:
                    cp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
                if r_i == 0:
                    r = cp.add_run(re.sub(r"\*+", "", val))
                    r.font.name = "Calibri"
                    r.font.size = Pt(8.5)
                    r.font.bold = True
                    r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
                else:
                    _append_inline_runs(
                        cp,
                        val,
                        base_size_pt=8.5,
                        base_color_hex="0F172A",
                        bold_color_hex="0F172A",
                        italic_color_hex="B45309",
                    )
    else:
        col_widths = [Mm(40)] + [Mm(6.3)] * max(ncols - 2, 0) + ([Mm(10.3)] if ncols >= 2 else [])
        _style_table_frame(tbl, 32, 32, 22, 22)
        for r_i, cells in enumerate(rows_raw):
            for c_i in range(ncols):
                val = _normalize_matrix2_cell(cells[c_i] if c_i < len(cells) else "")
                cell = tbl.rows[r_i].cells[c_i]
                if c_i < len(col_widths):
                    cell.width = col_widths[c_i]
                cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
                if r_i == 0:
                    _set_cell_bg(cell, "1E3A5F")
                elif r_i % 2 == 0:
                    _set_cell_bg(cell, "F8FAFC")
                cp = cell.paragraphs[0]
                cp.paragraph_format.space_before = Pt(0)
                cp.paragraph_format.space_after = Pt(0)
                cp.paragraph_format.line_spacing = 1.0
                cp.alignment = WD_ALIGN_PARAGRAPH.LEFT if c_i == 0 else WD_ALIGN_PARAGRAPH.CENTER
                fsize = 7.5 if c_i == 0 else 7.0
                if r_i == 0:
                    r = cp.add_run(re.sub(r"\*+", "", val))
                    r.font.name = "Calibri"
                    r.font.size = Pt(fsize)
                    r.font.bold = True
                    r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
                else:
                    _append_inline_runs(
                        cp,
                        val,
                        base_size_pt=fsize,
                        base_color_hex="334155",
                        bold_color_hex="1D4ED8",
                        italic_color_hex="B45309",
                    )


def _figure_size_mm(img_path: Path) -> tuple[float, float]:
    with Image.open(img_path) as im:
        w_px, h_px = im.size
    aspect = w_px / h_px
    target_w_mm = FIGURE_MAX_W_MM
    target_h_mm = target_w_mm / aspect
    if target_h_mm > FIGURE_MAX_H_MM:
        target_h_mm = FIGURE_MAX_H_MM
        target_w_mm = FIGURE_MAX_H_MM * aspect
    return target_w_mm, target_h_mm


def _add_figure(doc: docx.Document, img_path: Path, alt: str) -> None:
    if not img_path.exists():
        raise FileNotFoundError(f"Figure image missing: {img_path}")
    target_w_mm, _target_h_mm = _figure_size_mm(img_path)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(8)
    p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.keep_with_next = True
    run = p.add_run()
    inline_shape = run.add_picture(str(img_path), width=Mm(target_w_mm))
    if alt:
        doc_pr = inline_shape._inline.find(qn("wp:docPr"))
        if doc_pr is not None:
            doc_pr.set("descr", alt)


def _add_figure_caption(doc: docx.Document, m_cap: re.Match) -> None:
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.space_before = Pt(1)
    p.paragraph_format.space_after = Pt(9)
    p.paragraph_format.keep_together = True
    dark = RGBColor(0x0F, 0x17, 0x2A)

    def bold_run(text: str, *, code: bool = False) -> None:
        if not text:
            return
        r = p.add_run(text)
        r.font.name = "Menlo" if code else "Calibri"
        r.font.size = Pt(8.2 if code else 9.0)
        r.font.bold = True
        r.font.color.rgb = dark

    bold_run(f"Abb. {m_cap.group('ch')}.{m_cap.group('seq')} · ")
    label = m_cap.group("label")
    pos = 0
    for m_code in CODE_SPAN_RE.finditer(label):
        bold_run(label[pos:m_code.start()])
        bold_run(m_code.group(1), code=True)
        pos = m_code.end()
    bold_run(label[pos:])
    bold_run(": ")
    _append_inline_runs(
        p,
        m_cap.group("caption"),
        base_size_pt=9.0,
        base_color_hex="334155",
        default_italic=True,
    )


def _add_ailit_box(doc: docx.Document, text: str) -> None:
    """One AI-Literacy note as a bordered, shaded paragraph, matching the PDF's div.ailit-box."""
    p = doc.add_paragraph()
    # pBdr and shd precede w:spacing and w:ind in CT_PPr, so they go in first.
    p_pr = p._p.get_or_add_pPr()
    p_pr.append(parse_xml(
        f'<w:pBdr {nsdecls("w")}>'
        '<w:top w:val="single" w:sz="4" w:space="4" w:color="CBD5E1"/>'
        '<w:left w:val="single" w:sz="16" w:space="6" w:color="475569"/>'
        '<w:bottom w:val="single" w:sz="4" w:space="4" w:color="CBD5E1"/>'
        '<w:right w:val="single" w:sz="4" w:space="4" w:color="CBD5E1"/>'
        '</w:pBdr>'
    ))
    p_pr.append(parse_xml(f'<w:shd {nsdecls("w")} w:val="clear" w:color="auto" w:fill="F8FAFC"/>'))
    pf = p.paragraph_format
    pf.keep_together = True
    pf.space_before = Pt(4)
    pf.space_after = Pt(6)
    pf.left_indent = Mm(1.5)
    pf.right_indent = Mm(1.5)
    _append_inline_runs(p, text, base_size_pt=9.0, base_color_hex="334155", default_italic=False)


def build_docx(md_path: Path = DEFAULT_MD, out_path: Path = DEFAULT_DOCX) -> Path:
    md_bytes = md_path.read_bytes()
    hb_sha = hashlib.sha256(md_bytes).hexdigest()
    md_text = md_bytes.decode("utf-8")
    lines = md_text.splitlines()
    fig_count = 0
    ailit_count = 0

    doc = docx.Document()
    # Trigger automatic TOC/field refresh when opened in Word/LibreOffice
    settings_el = doc.settings.element
    settings_el.append(parse_xml(f'<w:updateFields {nsdecls("w")} w:val="true"/>'))

    for sec in doc.sections:
        sec.page_width = Mm(210)
        sec.page_height = Mm(297)
        sec.top_margin = Mm(20)
        sec.bottom_margin = Mm(20)
        sec.left_margin = Mm(20)
        sec.right_margin = Mm(20)
        footer = sec.footer
        fp = footer.paragraphs[0] if footer.paragraphs else footer.add_paragraph()
        fp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        run_lbl = fp.add_run("ATELIER · Handbuch für Lehrkräfte   |   Seite ")
        run_lbl.font.name = "Calibri"
        run_lbl.font.size = Pt(8.5)
        run_lbl.font.color.rgb = RGBColor(0x64, 0x74, 0x8B)
        fp._p.append(parse_xml(r'<w:fldSimple %s w:instr="PAGE"/>' % nsdecls("w")))

    _tune_style(doc, "Normal", size_pt=10.5, color_hex="1E293B", space_after=4.5, line_spacing=1.22)
    _tune_style(doc, "Title", size_pt=21.0, bold=True, color_hex="0F172A", space_after=4.0, keep_with_next=True)
    _tune_style(doc, "Subtitle", size_pt=11.5, bold=False, color_hex="334155", space_after=5.0, keep_with_next=True)
    _tune_style(doc, "Heading 1", size_pt=15.5, bold=True, color_hex="0F172A", space_before=16.0, space_after=6.0, keep_with_next=True)
    _tune_style(doc, "Heading 2", size_pt=12.5, bold=True, color_hex="1E3A5F", space_before=12.0, space_after=4.0, keep_with_next=True)
    _tune_style(doc, "Heading 3", size_pt=11.0, bold=True, color_hex="334155", space_before=8.0, space_after=3.0, keep_with_next=True)
    _tune_style(doc, "List Bullet", size_pt=10.5, color_hex="1E293B", space_after=3.0, line_spacing=1.2)
    _tune_style(doc, "List Number", size_pt=10.5, color_hex="1E293B", space_after=3.0, line_spacing=1.2)

    # Pre-collect Heading 1 & Heading 2 entries for an immediate readable Inhaltsverzeichnis
    toc_entries: list[tuple[int, str]] = []
    for ln in lines:
        if ln.startswith("## "):
            toc_entries.append((1, re.sub(r"\*+", "", ln[3:].strip())))
        elif ln.startswith("### "):
            toc_entries.append((2, re.sub(r"\*+", "", ln[4:].strip())))

    toc_inserted = False
    h1_count = 0
    i = 0
    n = len(lines)

    while i < n:
        ln = lines[i]
        stripped = ln.strip()
        if not stripped or stripped == "---":
            i += 1
            continue

        # Top-level title
        if ln.startswith("# "):
            p = doc.add_paragraph(style="Title")
            _append_inline_runs(p, ln[2:].strip(), base_size_pt=21.0, base_color_hex="0F172A")
            i += 1
            continue

        # HTML subtitle / meta lines at head of HANDBUCH.md
        m_sub = re.match(r'^<p class="subtitle">(.*?)</p>$', stripped)
        if m_sub:
            p = doc.add_paragraph(style="Subtitle")
            _append_inline_runs(p, m_sub.group(1), base_size_pt=11.5, base_color_hex="334155")
            i += 1
            continue

        m_meta = re.match(r'^<p class="meta">(.*?)</p>$', stripped)
        if m_meta:
            inner = m_meta.group(1)
            inner = re.sub(r"<strong>(.*?)</strong>", r"**\1**", inner)
            inner = re.sub(r"<em>(.*?)</em>", r"*\1*", inner)
            inner = re.sub(r"<code>(.*?)</code>", r"`\1`", inner)
            p = doc.add_paragraph()
            # Boxed like the PDF's p.meta: left rule #475569, #F8FAFC shading.
            # pBdr and shd precede w:spacing in CT_PPr, so they go in first.
            p_pr = p._p.get_or_add_pPr()
            p_pr.append(parse_xml(
                f'<w:pBdr {nsdecls("w")}><w:left w:val="single" w:sz="12" w:space="6" w:color="475569"/></w:pBdr>'
            ))
            p_pr.append(parse_xml(f'<w:shd {nsdecls("w")} w:val="clear" w:color="auto" w:fill="F8FAFC"/>'))
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(12)
            _append_inline_runs(
                p,
                inner,
                base_size_pt=9.0,
                base_color_hex="334155",
                default_italic=False,
                bold_color_hex="0F172A",
            )
            i += 1
            continue

        # AI-Literacy box: marker, one "> " paragraph, closing marker
        if stripped == AILIT_BOX_OPEN:
            if i + 2 >= n or not lines[i + 1].startswith("> ") or lines[i + 2].strip() != AILIT_BOX_CLOSE:
                raise ValueError(f"{md_path.name}:{i + 1}: malformed AI-Literacy box")
            _add_ailit_box(doc, lines[i + 1][2:].strip())
            ailit_count += 1
            i += 3
            continue

        # Insert Inhaltsverzeichnis right before first ## section
        if ln.startswith("## ") and not toc_inserted:
            toc_inserted = True
            tp_head = doc.add_paragraph()
            tp_head.paragraph_format.space_before = Pt(6)
            tp_head.paragraph_format.space_after = Pt(6)
            tp_head.paragraph_format.keep_with_next = True
            rh = tp_head.add_run("Inhaltsverzeichnis")
            rh.font.name = "Calibri"
            rh.font.size = Pt(13.5)
            rh.font.bold = True
            rh.font.color.rgb = RGBColor(0x0F, 0x17, 0x2A)

            # Native Word TOC field + readable overview entries
            tp_fld = doc.add_paragraph()
            tp_fld.paragraph_format.space_before = Pt(0)
            tp_fld.paragraph_format.space_after = Pt(2)
            tp_fld._p.append(
                parse_xml(r'<w:fldSimple %s w:instr="TOC \o &quot;1-2&quot; \h \z \u"/>' % nsdecls("w"))
            )
            for lvl, entry_txt in toc_entries:
                ep = doc.add_paragraph()
                ep.paragraph_format.left_indent = Mm(0 if lvl == 1 else 6)
                ep.paragraph_format.space_before = Pt(2.5 if lvl == 1 else 0)
                ep.paragraph_format.space_after = Pt(1.0)
                ep.paragraph_format.line_spacing = 1.12
                er = ep.add_run(entry_txt)
                er.font.name = "Calibri"
                er.font.size = Pt(9.5 if lvl == 1 else 9.0)
                er.font.bold = lvl == 1
                er.font.color.rgb = RGBColor(0x0F, 0x17, 0x2A) if lvl == 1 else RGBColor(0x33, 0x41, 0x55)

        if ln.startswith("## "):
            h1_count += 1
            p = doc.add_paragraph(style="Heading 1")
            if h1_count >= 1:
                p.paragraph_format.page_break_before = True
            _append_inline_runs(p, ln[3:].strip(), base_size_pt=15.5, base_color_hex="0F172A")
            i += 1
            continue

        if ln.startswith("### "):
            p = doc.add_paragraph(style="Heading 2")
            _append_inline_runs(p, ln[4:].strip(), base_size_pt=12.5, base_color_hex="1E3A5F")
            i += 1
            continue

        if ln.startswith("#### "):
            p = doc.add_paragraph(style="Heading 3")
            _append_inline_runs(p, ln[5:].strip(), base_size_pt=11.0, base_color_hex="334155")
            i += 1
            continue

        # Figure block: image line, blank line, caption line
        m_img = FIGURE_IMG_LINE_RE.match(stripped)
        if m_img:
            m_cap = None
            if i + 2 < n and not lines[i + 1].strip():
                m_cap = FIGURE_CAPTION_LINE_RE.match(lines[i + 2].strip())
            if m_cap is None:
                raise ValueError(f"{md_path.name}:{i + 1}: figure line without caption block: {stripped}")
            _add_figure(doc, md_path.parent / m_img.group("file"), m_img.group("alt"))
            _add_figure_caption(doc, m_cap)
            fig_count += 1
            i += 3
            continue

        # Pipe tables
        if ln.startswith("|"):
            tbl_lines = []
            while i < n and lines[i].startswith("|"):
                tbl_lines.append(lines[i])
                i += 1
            _render_pipe_table(doc, tbl_lines)
            continue

        # Top-level bullet
        if ln.startswith("- "):
            p = doc.add_paragraph(style="List Bullet")
            if ln.startswith("- **Unterrichtsbeispiel ·"):
                p.paragraph_format.keep_with_next = True
            _append_inline_runs(p, ln[2:].strip())
            i += 1
            continue

        # Top-level numbered list
        m_num = re.match(r"^(\d+)\.\s+(.*)$", ln)
        if m_num:
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Mm(6.5)
            p.paragraph_format.first_line_indent = Mm(-6.5)
            p.paragraph_format.space_after = Pt(3.0)
            p.paragraph_format.line_spacing = 1.2
            rn = p.add_run(f"{m_num.group(1)}. ")
            rn.font.name = "Calibri"
            rn.font.size = Pt(10.5)
            rn.font.bold = True
            rn.font.color.rgb = RGBColor(0x1E, 0x3A, 0x5F)
            _append_inline_runs(p, m_num.group(2).strip())
            i += 1
            continue

        # Indented sub-bullet (`  - ...`)
        if ln.startswith("  - "):
            p = doc.add_paragraph(style="List Bullet")
            p.paragraph_format.left_indent = Mm(12.0)
            _append_inline_runs(p, ln[4:].strip(), base_size_pt=10.0)
            i += 1
            continue

        # Indented sub-numbered item (`  1. ...`)
        m_subnum = re.match(r"^  (\d+)\.\s+(.*)$", ln)
        if m_subnum:
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Mm(13.0)
            p.paragraph_format.first_line_indent = Mm(-5.5)
            p.paragraph_format.space_after = Pt(2.5)
            p.paragraph_format.line_spacing = 1.18
            rn = p.add_run(f"{m_subnum.group(1)}. ")
            rn.font.name = "Calibri"
            rn.font.size = Pt(10.0)
            rn.font.bold = True
            rn.font.color.rgb = RGBColor(0x33, 0x41, 0x55)
            _append_inline_runs(p, m_subnum.group(2).strip(), base_size_pt=10.0)
            i += 1
            continue

        # Indented continuation paragraph (e.g., bibliography annotations `  Kunstpädagogische ...`)
        if ln.startswith("  "):
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Mm(6.5)
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(4.0)
            p.paragraph_format.line_spacing = 1.18
            _append_inline_runs(p, ln.strip(), base_size_pt=9.8, base_color_hex="334155")
            i += 1
            continue

        # Regular paragraph (join consecutive plain lines if any)
        para_parts = [stripped]
        i += 1
        while i < n:
            nxt = lines[i]
            nxt_s = nxt.strip()
            if (
                not nxt_s
                or nxt_s == "---"
                or nxt.startswith(("# ", "## ", "### ", "#### ", "- ", "|", "  ", "<p ", "!["))
                or re.match(r"^\d+\.\s+", nxt)
            ):
                break
            para_parts.append(nxt_s)
            i += 1
        p = doc.add_paragraph(style="Normal")
        if stripped.startswith("*Rahmen:"):
            p.paragraph_format.keep_with_next = True
        _append_inline_runs(p, " ".join(para_parts))

    if ailit_count != AILIT_BOX_COUNT:
        raise ValueError(f"{md_path.name}: expected {AILIT_BOX_COUNT} AI-Literacy boxes, rendered {ailit_count}")

    cp = doc.core_properties
    cp.title = "ATELIER · Handbuch für Lehrkräfte"
    cp.author = "UNESCO Chair in Digital Culture and Arts in Education (FAU Erlangen-Nürnberg)"
    cp.subject = "Pädagogisch-künstlerische Experimentierplattform für die kulturell-ästhetische Medienbildung"
    cp.language = "de-DE"
    cp.created = FIXED_TS
    cp.modified = FIXED_TS
    cp.keywords = f"ATELIER; Handbuch; SSoT; figures:{fig_count}; ssot_sha256:{hb_sha}"

    buffer = io.BytesIO()
    doc.save(buffer)
    deterministic_bytes = _repackage_deterministic(buffer.getvalue())

    out_path.parent.mkdir(parents=True, exist_ok=True)
    if not out_path.exists() or out_path.read_bytes() != deterministic_bytes:
        out_path.write_bytes(deterministic_bytes)
    return out_path


def _repackage_deterministic(package_bytes: bytes) -> bytes:
    """Rewrite an OPC zip with fixed entry order, timestamps, attributes and compression.

    `[Content_Types].xml` comes first (OPC convention), the remaining entries follow
    sorted by name, so repeated builds from the same HANDBUCH.md are byte-identical.
    """
    with zipfile.ZipFile(io.BytesIO(package_bytes)) as src:
        entries = {name: src.read(name) for name in src.namelist()}
    names = sorted(n for n in entries if n != CONTENT_TYPES_ENTRY)
    if CONTENT_TYPES_ENTRY in entries:
        names.insert(0, CONTENT_TYPES_ENTRY)

    out = io.BytesIO()
    with zipfile.ZipFile(out, "w") as dst:
        for name in names:
            info = zipfile.ZipInfo(name, date_time=FIXED_ZIP_DATE_TIME)
            info.create_system = 0
            info.external_attr = 0o644 << 16
            info.compress_type = zipfile.ZIP_DEFLATED
            dst.writestr(info, entries[name], compress_type=zipfile.ZIP_DEFLATED, compresslevel=6)
    return out.getvalue()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=DEFAULT_MD)
    parser.add_argument("--output", type=Path, default=DEFAULT_DOCX)
    parser.add_argument(
        "--check",
        action="store_true",
        help="Verify output DOCX matches input HANDBUCH.md sha256 and figure count.",
    )
    args = parser.parse_args(argv)

    md_bytes = args.input.read_bytes()
    expected_sha = hashlib.sha256(md_bytes).hexdigest()
    if args.check:
        expected_fig_count = count_md_figures(md_bytes.decode("utf-8"))
        actual_sha, meta_fig_count, media_count = read_docx_provenance(args.output)
        ok = True
        if actual_sha != expected_sha:
            print(
                f"{args.output.name} metadata sha256 ({actual_sha}) does not match {args.input.name} ({expected_sha})",
                file=sys.stderr,
            )
            ok = False
        if not (media_count == meta_fig_count == expected_fig_count):
            print(
                f"{args.output.name} figures mismatch: word/media={media_count}, "
                f"metadata={meta_fig_count}, {args.input.name}={expected_fig_count}",
                file=sys.stderr,
            )
            ok = False
        if not ok:
            return 1
        print(
            f"DOCX check OK: {args.output.name} matches {args.input.name} "
            f"({expected_sha[:12]}, {expected_fig_count} figures)."
        )
        return 0

    out = build_docx(args.input, args.output)
    print(f"Built {out} ({out.stat().st_size} bytes, ssot_sha256:{expected_sha[:12]}).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
