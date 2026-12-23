#!/usr/bin/env python3
"""Deterministic pure-Python DOCX builder for ATELIER_Handbuch_fuer_Lehrkraefte.docx.

Reads docs/handbuch_lehrkraefte/HANDBUCH.md (generated from docs/ssot/) and writes
docs/handbuch_lehrkraefte/ATELIER_Handbuch_fuer_Lehrkraefte.docx using python-docx
without external binary dependencies (no pandoc required).

Design invariants:
- ZERO layout tables: all 6 graphic elements on Blatt 1 (Deckblatt) are independent
  DrawingML `<wp:anchor>` graphic objects, and all 56 handbook figures are clean inline
  `<w:drawing>` paragraphs. Tables (`<w:tbl>`) exist solely for the two statistical
  data matrices A.1 and A.2 in the annex.
- Standard fonts only (`Arial` + `Courier New`), pre-installed on macOS, Windows and Linux
  (zero `Calibri` missing-font warnings in Apple Pages).
- Clean neutral monochrome typography (`#111111` / `#18181B`) across all headings, body text,
  numbered lists and table headers (zero blue headings or 1990s navy header bars).
- Three clean OOXML sections (`<w:sectPr>`): Section 1 = Blatt 1 (Deckblatt, no header/footer),
  Section 2 = Blatt 2 (single pre-populated clickable Inhaltsverzeichnis with dot leaders),
  Section 3 = Blatt 3+ (Hauptteil and Anhang).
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
from docx.enum.section import WD_SECTION
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT, WD_TAB_LEADER
from docx.opc.constants import RELATIONSHIP_TYPE as RT
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Mm, Pt, RGBColor
from PIL import Image
import yaml

HERE = Path(__file__).resolve().parent
DEFAULT_MD = HERE / "HANDBUCH.md"
DEFAULT_DOCX = HERE / "ATELIER_Handbuch_fuer_Lehrkraefte.docx"
DEFAULT_PLATFORM_YAML = HERE.parent / "ssot" / "platform.yaml"

HANDBUCH_HEADER_LINE_RE = re.compile(r'^<p class="(?:subtitle|meta|cover-[a-z]+)">.*</p>$')

FIXED_TS = datetime(2026, 11, 30, 0, 0, tzinfo=timezone.utc)
FIXED_ZIP_DATE_TIME = (2026, 11, 30, 0, 0, 0)
CONTENT_TYPES_ENTRY = "[Content_Types].xml"

EMU_PER_MM = 36000

STANDARD_FONT = "Arial"
MONO_FONT = "Courier New"

INK_BLACK = "000000"
INK_BODY = "000000"
INK_MUTED = "000000"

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
FN_DEF_RE = re.compile(r"^\[\^(?P<id>[^\]\n]+)\]:\s*(?P<body>.+)$")
_DOCX_FN_DEFS: dict[str, str] = {}
_DOCX_FN_USED: list[tuple[int, str]] = []


AILIT_BOX_OPEN = "<!-- ailit-box -->"
AILIT_BOX_CLOSE = "<!-- /ailit-box -->"
AILIT_BOX_COUNT = 10

FIGURE_MAX_W_MM = 170.0
FIGURE_MAX_H_MM = 132.0

CORE_NS = {"cp": "http://schemas.openxmlformats.org/package/2006/metadata/core-properties"}

COVER_PAGE_W_MM = 210.0
COVER_PAGE_H_MM = 297.0
COVER_MARGIN_LR_MM = 18.0
COVER_FRAME_W_MM = 174.0
BODY_MARGIN_LR_MM = 20.0
BODY_TEXT_W_MM = 170.0


def count_md_figures(md_text: str) -> int:
    return len(FIGURE_MD_RE.findall(md_text))


def cover_image_files(platform_doc: dict) -> list[str]:
    cov = platform_doc["handbook_header"]["cover"]
    return (
        [lg["file"] for lg in cov["header_logos"]]
        + [cov["lab_banner_image"], cov["hero_block_image"], cov["funding_logo"]["file"]]
    )


def read_docx_provenance(docx_path: Path) -> tuple[str | None, int | None, int, int | None]:
    if not docx_path.exists():
        return None, None, 0, None
    try:
        with zipfile.ZipFile(docx_path) as zf:
            media_count = sum(
                1 for name in zf.namelist() if name.startswith("word/media/") and not name.endswith("/")
            )
            core_xml = zf.read("docProps/core.xml")
    except (zipfile.BadZipFile, KeyError, OSError):
        return None, None, 0, None
    try:
        root = ET.fromstring(core_xml)
    except ET.ParseError:
        return None, None, media_count, None
    kw_el = root.find("cp:keywords", CORE_NS)
    kw = (kw_el.text or "") if kw_el is not None else ""
    m_sha = re.search(r"ssot_sha256:([0-9a-f]{64})", kw)
    m_fig = re.search(r"(?<![a-z_])figures:(\d+)", kw)
    m_cov = re.search(r"cover_media:(\d+)", kw)
    return (
        m_sha.group(1) if m_sha else None,
        int(m_fig.group(1)) if m_fig else None,
        media_count,
        int(m_cov.group(1)) if m_cov else None,
    )


def read_docx_ssot_sha256(docx_path: Path) -> str | None:
    return read_docx_provenance(docx_path)[0]


def _set_style_fonts(style, font_name: str, *, size_pt: float, color_hex: str,
                     bold: bool = False, italic: bool = False) -> None:
    font = style.font
    font.name = font_name
    font.size = Pt(size_pt)
    font.bold = bold
    font.italic = italic
    font.color.rgb = RGBColor.from_string(color_hex)
    rpr = style.element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.insert(0, rfonts)
    for attr in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        rfonts.set(qn(attr), font_name)
    for theme_attr in ("w:asciiTheme", "w:hAnsiTheme", "w:cstheme", "w:eastAsiaTheme"):
        if qn(theme_attr) in rfonts.attrib:
            del rfonts.attrib[qn(theme_attr)]


def _ensure_paragraph_style(
    doc: docx.Document,
    style_name: str,
    *,
    base_style: str = "Normal",
    font_name: str = STANDARD_FONT,
    size_pt: float = 10.0,
    color_hex: str = INK_BODY,
    bold: bool = False,
    italic: bool = False,
    space_before: float = 0.0,
    space_after: float = 4.8,
    line_spacing: float = 1.30,
    keep_with_next: bool = False,
    keep_together: bool = False,
    left_indent_mm: float | None = None,
    right_indent_mm: float | None = None,
    align=WD_ALIGN_PARAGRAPH.LEFT,
):
    styles = doc.styles
    if style_name in styles:
        st = styles[style_name]
    else:
        st = styles.add_style(style_name, WD_STYLE_TYPE.PARAGRAPH)
        if base_style in styles and style_name != base_style:
            st.base_style = styles[base_style]
    _set_style_fonts(st, font_name, size_pt=size_pt, color_hex=color_hex, bold=bold, italic=italic)
    pf = st.paragraph_format
    pf.alignment = align
    pf.space_before = Pt(space_before)
    pf.space_after = Pt(space_after)
    pf.line_spacing = line_spacing
    pf.keep_with_next = keep_with_next
    pf.keep_together = keep_together
    if left_indent_mm is not None:
        pf.left_indent = Mm(left_indent_mm)
    if right_indent_mm is not None:
        pf.right_indent = Mm(right_indent_mm)
    return st


def _ensure_char_style(
    doc: docx.Document,
    style_name: str,
    *,
    font_name: str = MONO_FONT,
    size_pt: float = 9.0,
    color_hex: str = INK_BLACK,
) -> None:
    styles = doc.styles
    st = styles[style_name] if style_name in styles else styles.add_style(style_name, WD_STYLE_TYPE.CHARACTER)
    _set_style_fonts(st, font_name, size_pt=size_pt, color_hex=color_hex, bold=False)


def _neutralize_theme_fonts_and_colors(doc: docx.Document) -> None:
    """Replace python-docx's stock Microsoft Office Calibri/Cambria/Blue styles across styles.xml."""
    for st in doc.styles:
        el = st.element
        rpr = el.find(qn("w:rPr"))
        if rpr is not None:
            rf = rpr.find(qn("w:rFonts"))
            if rf is not None:
                for attr in list(rf.attrib.keys()):
                    if "Theme" in attr or "theme" in attr:
                        del rf.attrib[attr]
                for attr in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
                    if rf.get(qn(attr)) in ("Calibri", "Calibri Light", "Cambria", "Aptos", "Aptos Display", None):
                        rf.set(qn(attr), STANDARD_FONT)
            col = rpr.find(qn("w:color"))
            if col is not None:
                for t_attr in ("w:themeColor", "w:themeTint", "w:themeShade"):
                    if qn(t_attr) in col.attrib:
                        del col.attrib[qn(t_attr)]
                if col.get(qn("w:val")) in ("2F5496", "1F497D", "4F81BD", "1E3A5F", "5B9BD5"):
                    col.set(qn("w:val"), INK_BLACK)


def _setup_styles(doc: docx.Document) -> None:
    _neutralize_theme_fonts_and_colors(doc)

    _ensure_paragraph_style(
        doc, "Normal", font_name=STANDARD_FONT, size_pt=10.0, color_hex=INK_BODY,
        space_before=0.0, space_after=5.0, line_spacing=1.32,
    )
    _ensure_paragraph_style(
        doc, "Heading 1", base_style="Normal", font_name=STANDARD_FONT, size_pt=15.0,
        color_hex=INK_BLACK, bold=True, space_before=14.0, space_after=6.0,
        line_spacing=1.15, keep_with_next=True,
    )
    _ensure_paragraph_style(
        doc, "Heading 2", base_style="Normal", font_name=STANDARD_FONT, size_pt=12.0,
        color_hex=INK_BLACK, bold=True, space_before=12.0, space_after=4.0,
        line_spacing=1.18, keep_with_next=True,
    )
    _ensure_paragraph_style(
        doc, "Heading 3", base_style="Normal", font_name=STANDARD_FONT, size_pt=10.5,
        color_hex=INK_BLACK, bold=True, space_before=8.5, space_after=3.0,
        line_spacing=1.2, keep_with_next=True,
    )
    _ensure_paragraph_style(
        doc, "Title", base_style="Normal", font_name=STANDARD_FONT, size_pt=18.0,
        color_hex=INK_BLACK, bold=True, space_before=0.0, space_after=4.0, keep_with_next=True,
    )
    _ensure_paragraph_style(
        doc, "Subtitle", base_style="Normal", font_name=STANDARD_FONT, size_pt=11.0,
        color_hex=INK_BODY, bold=False, space_before=0.0, space_after=5.0, keep_with_next=True,
    )
    _ensure_paragraph_style(
        doc, "HB List Bullet", base_style="Normal", font_name=STANDARD_FONT, size_pt=10.0,
        color_hex=INK_BODY, space_before=0.0, space_after=3.5, line_spacing=1.28,
    )
    _ensure_paragraph_style(
        doc, "HB List SubBullet", base_style="Normal", font_name=STANDARD_FONT, size_pt=9.6,
        color_hex=INK_BODY, space_before=0.0, space_after=2.8, line_spacing=1.24,
    )
    _ensure_paragraph_style(
        doc, "HB List Number", base_style="Normal", font_name=STANDARD_FONT, size_pt=10.0,
        color_hex=INK_BODY, space_before=0.0, space_after=3.5, line_spacing=1.28,
    )
    _ensure_paragraph_style(
        doc, "HB List SubNumber", base_style="Normal", font_name=STANDARD_FONT, size_pt=9.6,
        color_hex=INK_BODY, space_before=0.0, space_after=2.8, line_spacing=1.24,
    )
    for list_st_name in ("HB List Bullet", "HB List SubBullet", "HB List Number", "HB List SubNumber"):
        doc.styles[list_st_name].element.get_or_add_pPr().append(
            parse_xml(f'<w:contextualSpacing {nsdecls("w")} w:val="0"/>')
        )
    _ensure_paragraph_style(
        doc, "Header", base_style="Normal", font_name=STANDARD_FONT, size_pt=6.7,
        color_hex=INK_MUTED, space_before=0.0, space_after=4.0, line_spacing=1.1,
    )
    _ensure_paragraph_style(
        doc, "Footer", base_style="Normal", font_name=STANDARD_FONT, size_pt=7.5,
        color_hex=INK_MUTED, space_before=4.0, space_after=0.0, line_spacing=1.1,
    )
    _ensure_paragraph_style(
        doc, "HB Indented", base_style="Normal", font_name=STANDARD_FONT, size_pt=9.5,
        color_hex=INK_BODY, space_before=0.0, space_after=4.0, line_spacing=1.25,
        left_indent_mm=6.5,
    )
    _ensure_paragraph_style(
        doc, "HB Figure", base_style="Normal", font_name=STANDARD_FONT, size_pt=9.0,
        color_hex=INK_BLACK, space_before=8.0, space_after=3.0, line_spacing=1.0,
        keep_with_next=True, align=WD_ALIGN_PARAGRAPH.CENTER,
    )
    _ensure_paragraph_style(
        doc, "Caption", base_style="Normal", font_name=STANDARD_FONT, size_pt=8.8,
        color_hex=INK_MUTED, italic=True, space_before=1.0, space_after=9.0,
        line_spacing=1.22, keep_together=True,
    )
    _ensure_paragraph_style(
        doc, "HB AILit Box", base_style="Normal", font_name=STANDARD_FONT, size_pt=8.9,
        color_hex=INK_BODY, space_before=6.0, space_after=8.0, line_spacing=1.28,
        keep_together=True, left_indent_mm=5.0, right_indent_mm=5.0,
    )
    _ensure_paragraph_style(
        doc, "HB TOC Heading", base_style="Normal", font_name=STANDARD_FONT, size_pt=13.5,
        color_hex=INK_BLACK, bold=True, space_before=0.0, space_after=4.5,
        line_spacing=1.1, keep_with_next=True,
    )
    toc1 = _ensure_paragraph_style(
        doc, "TOC 1", base_style="Normal", font_name=STANDARD_FONT, size_pt=8.6,
        color_hex=INK_BLACK, bold=True, space_before=1.8, space_after=0.2, line_spacing=1.04,
    )
    toc1.paragraph_format.tab_stops.add_tab_stop(Mm(BODY_TEXT_W_MM), WD_TAB_ALIGNMENT.RIGHT, WD_TAB_LEADER.DOTS)
    toc2 = _ensure_paragraph_style(
        doc, "TOC 2", base_style="Normal", font_name=STANDARD_FONT, size_pt=8.0,
        color_hex=INK_BODY, bold=False, space_before=0.0, space_after=0.15, line_spacing=1.03,
        left_indent_mm=5.5,
    )
    toc2.paragraph_format.tab_stops.add_tab_stop(Mm(BODY_TEXT_W_MM), WD_TAB_ALIGNMENT.RIGHT, WD_TAB_LEADER.DOTS)

    # Blatt 1 (Deckblatt) clean styles
    _ensure_paragraph_style(
        doc, "HB Cover DocTitle", base_style="Normal", font_name=STANDARD_FONT, size_pt=17.5,
        color_hex=INK_BLACK, bold=True, space_before=0.0, space_after=0.0,
        line_spacing=1.15, align=WD_ALIGN_PARAGRAPH.CENTER,
    )
    _ensure_paragraph_style(
        doc, "HB Cover Version", base_style="Normal", font_name=STANDARD_FONT, size_pt=10.0,
        color_hex=INK_BODY, bold=False, space_before=0.0, space_after=0.0, line_spacing=1.32,
    )
    _ensure_paragraph_style(
        doc, "HB Cover Funding", base_style="Normal", font_name=STANDARD_FONT, size_pt=8.1,
        color_hex=INK_BODY, bold=False, space_before=0.0, space_after=0.0, line_spacing=1.32,
    )
    _ensure_char_style(doc, "HB Code", font_name=MONO_FONT, size_pt=8.8, color_hex=INK_BLACK)


class _NumberingHelper:
    """Clean OOXML numbering definitions in word/numbering.xml with monochrome black markers."""

    def __init__(self, doc: docx.Document) -> None:
        self._num_part = doc.part.numbering_part
        self._el = self._num_part.element
        max_abs = -1
        max_num = 0
        for a in self._el.findall(qn("w:abstractNum")):
            max_abs = max(max_abs, int(a.get(qn("w:abstractNumId"))))
        for n in self._el.findall(qn("w:num")):
            max_num = max(max_num, int(n.get(qn("w:numId"))))
        self._next_abs_id = max_abs + 1
        self._next_num_id = max_num + 1

        self.bullet_num_id = self._register_bullet_numbering()
        self._decimal_abs_id = self._register_decimal_abstract()

    def _insert_abstract(self, xml_str: str) -> None:
        node = parse_xml(xml_str)
        first_num = self._el.find(qn("w:num"))
        if first_num is not None:
            first_num.addprevious(node)
        else:
            self._el.append(node)

    def _register_bullet_numbering(self) -> int:
        abs_id = self._next_abs_id
        self._next_abs_id += 1
        self._insert_abstract(
            f'<w:abstractNum {nsdecls("w")} w:abstractNumId="{abs_id}">'
            f'<w:multiLevelType w:val="hybridMultilevel"/>'
            f'<w:lvl w:ilvl="0">'
            f'<w:start w:val="1"/><w:numFmt w:val="bullet"/><w:suff w:val="tab"/><w:lvlText w:val="•"/><w:lvlJc w:val="left"/>'
            f'<w:pPr><w:tabs><w:tab w:val="num" w:pos="397"/></w:tabs><w:ind w:left="397" w:hanging="255"/></w:pPr>'
            f'<w:rPr><w:rFonts w:ascii="{STANDARD_FONT}" w:hAnsi="{STANDARD_FONT}"/><w:color w:val="{INK_BLACK}"/></w:rPr>'
            f'</w:lvl>'
            f'<w:lvl w:ilvl="1">'
            f'<w:start w:val="1"/><w:numFmt w:val="bullet"/><w:suff w:val="tab"/><w:lvlText w:val="◦"/><w:lvlJc w:val="left"/>'
            f'<w:pPr><w:tabs><w:tab w:val="num" w:pos="737"/></w:tabs><w:ind w:left="737" w:hanging="255"/></w:pPr>'
            f'<w:rPr><w:rFonts w:ascii="{STANDARD_FONT}" w:hAnsi="{STANDARD_FONT}"/><w:color w:val="{INK_BODY}"/></w:rPr>'
            f'</w:lvl>'
            f'</w:abstractNum>'
        )
        num_id = self._next_num_id
        self._next_num_id += 1
        self._el.append(parse_xml(
            f'<w:num {nsdecls("w")} w:numId="{num_id}"><w:abstractNumId w:val="{abs_id}"/></w:num>'
        ))
        return num_id

    def _register_decimal_abstract(self) -> int:
        abs_id = self._next_abs_id
        self._next_abs_id += 1
        self._insert_abstract(
            f'<w:abstractNum {nsdecls("w")} w:abstractNumId="{abs_id}">'
            f'<w:multiLevelType w:val="hybridMultilevel"/>'
            f'<w:lvl w:ilvl="0">'
            f'<w:start w:val="1"/><w:numFmt w:val="decimal"/><w:lvlText w:val="%1."/><w:lvlJc w:val="left"/>'
            f'<w:pPr><w:tabs><w:tab w:val="num" w:pos="397"/></w:tabs><w:ind w:left="397" w:hanging="284"/></w:pPr>'
            f'<w:rPr><w:rFonts w:ascii="{STANDARD_FONT}" w:hAnsi="{STANDARD_FONT}"/><w:b/><w:color w:val="{INK_BLACK}"/></w:rPr>'
            f'</w:lvl>'
            f'<w:lvl w:ilvl="1">'
            f'<w:start w:val="1"/><w:numFmt w:val="decimal"/><w:lvlText w:val="%2."/><w:lvlJc w:val="left"/>'
            f'<w:pPr><w:tabs><w:tab w:val="num" w:pos="737"/></w:tabs><w:ind w:left="737" w:hanging="284"/></w:pPr>'
            f'<w:rPr><w:rFonts w:ascii="{STANDARD_FONT}" w:hAnsi="{STANDARD_FONT}"/><w:b/><w:color w:val="{INK_BODY}"/></w:rPr>'
            f'</w:lvl>'
            f'</w:abstractNum>'
        )
        return abs_id

    def new_decimal_list_id(self) -> int:
        num_id = self._next_num_id
        self._next_num_id += 1
        self._el.append(parse_xml(
            f'<w:num {nsdecls("w")} w:numId="{num_id}">'
            f'<w:abstractNumId w:val="{self._decimal_abs_id}"/>'
            f'<w:lvlOverride w:ilvl="0"><w:startOverride w:val="1"/></w:lvlOverride>'
            f'<w:lvlOverride w:ilvl="1"><w:startOverride w:val="1"/></w:lvlOverride>'
            f'</w:num>'
        ))
        return num_id

    @staticmethod
    def apply(paragraph, num_id: int, level: int = 0) -> None:
        p_pr = paragraph._p.get_or_add_pPr()
        old = p_pr.find(qn("w:numPr"))
        if old is not None:
            p_pr.remove(old)
        num_pr = parse_xml(
            f'<w:numPr {nsdecls("w")}><w:ilvl w:val="{level}"/><w:numId w:val="{num_id}"/></w:numPr>'
        )
        p_style = p_pr.find(qn("w:pStyle"))
        if p_style is not None:
            p_style.addnext(num_pr)
        else:
            p_pr.insert(0, num_pr)


def _add_clean_box_border(paragraph) -> None:
    p_pr = paragraph._p.get_or_add_pPr()
    p_pr.append(parse_xml(
        f'<w:pBdr {nsdecls("w")}>'
        f'<w:top w:val="single" w:sz="4" w:space="8" w:color="000000"/>'
        f'<w:left w:val="single" w:sz="4" w:space="10" w:color="000000"/>'
        f'<w:bottom w:val="single" w:sz="4" w:space="8" w:color="000000"/>'
        f'<w:right w:val="single" w:sz="4" w:space="10" w:color="000000"/>'
        f'</w:pBdr>'
    ))


def _add_anchored_picture(
    paragraph,
    img_path: Path,
    *,
    width_mm: float | None = None,
    height_mm: float | None = None,
    pos_h_mm: float = 18.0,
    rel_h: str = "page",
    pos_v_mm: float = 15.0,
    rel_v: str = "page",
    wrap: str = "none",
    alt: str = "",
    doc_id: int = 1,
) -> tuple[float, float]:
    """Insert an independent DrawingML `<wp:anchor>` graphic object (never inside a table)."""
    if not img_path.is_file() or img_path.stat().st_size == 0:
        raise FileNotFoundError(f"Cover image missing or empty: {img_path}")
    with Image.open(img_path) as im:
        w_px, h_px = im.size
    aspect = w_px / h_px
    if width_mm is not None and height_mm is None:
        height_mm = width_mm / aspect
    elif height_mm is not None and width_mm is None:
        width_mm = height_mm * aspect
    assert width_mm is not None and height_mm is not None

    cx = int(round(width_mm * EMU_PER_MM))
    cy = int(round(height_mm * EMU_PER_MM))
    x_emu = int(round(pos_h_mm * EMU_PER_MM))
    y_emu = int(round(pos_v_mm * EMU_PER_MM))

    run = paragraph.add_run()
    inline_shape = run.add_picture(str(img_path), width=Mm(width_mm), height=Mm(height_mm))
    inline_el = inline_shape._inline
    graphic_el = inline_el.find(qn("a:graphic"))

    if wrap == "square_left":
        wrap_xml = '<wp:wrapSquare wrapText="left" distT="0" distB="0" distL="216000" distR="0"/>'
    elif wrap == "top_bottom":
        wrap_xml = '<wp:wrapTopAndBottom distT="0" distB="0"/>'
    else:
        wrap_xml = '<wp:wrapNone/>'

    alt_esc = (
        (alt or "")
        .replace("&", "&amp;")
        .replace('"', "&quot;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
    )
    anchor = parse_xml(
        f'<wp:anchor {nsdecls("wp", "a", "pic", "r")} '
        f'distT="0" distB="0" distL="114300" distR="0" '
        f'simplePos="0" relativeHeight="{251658240 + doc_id * 1024}" '
        f'behindDoc="0" locked="0" layoutInCell="0" allowOverlap="1">'
        f'<wp:simplePos x="0" y="0"/>'
        f'<wp:positionH relativeFrom="{rel_h}"><wp:posOffset>{x_emu}</wp:posOffset></wp:positionH>'
        f'<wp:positionV relativeFrom="{rel_v}"><wp:posOffset>{y_emu}</wp:posOffset></wp:positionV>'
        f'<wp:extent cx="{cx}" cy="{cy}"/>'
        f'<wp:effectExtent l="0" t="0" r="0" b="0"/>'
        f'{wrap_xml}'
        f'<wp:docPr id="{doc_id}" name="CoverGraphic_{doc_id}" descr="{alt_esc}"/>'
        f'<wp:cNvGraphicFramePr><a:graphicFrameLocks noChangeAspect="1"/></wp:cNvGraphicFramePr>'
        f'</wp:anchor>'
    )
    anchor.append(graphic_el)
    drawing = inline_el.getparent()
    drawing.remove(inline_el)
    drawing.append(anchor)
    return width_mm, height_mm


def _add_external_hyperlink(
    paragraph,
    text: str,
    url: str,
    *,
    bold: bool = False,
    italic: bool = False,
) -> None:
    part = paragraph.part
    r_id = part.relate_to(url, RT.HYPERLINK, is_external=True)
    hyperlink = OxmlElement("w:hyperlink")
    hyperlink.set(qn("r:id"), r_id)

    new_run = OxmlElement("w:r")
    rPr = OxmlElement("w:rPr")
    if bold:
        rPr.append(OxmlElement("w:b"))
    if italic:
        rPr.append(OxmlElement("w:i"))
    color = OxmlElement("w:color")
    color.set(qn("w:val"), INK_BODY)
    rPr.append(color)
    u = OxmlElement("w:u")
    u.set(qn("w:val"), "single")
    rPr.append(u)
    new_run.append(rPr)

    t_el = OxmlElement("w:t")
    if text.startswith(" ") or text.endswith(" "):
        t_el.set(qn("xml:space"), "preserve")
    t_el.text = text
    new_run.append(t_el)
    hyperlink.append(new_run)
    paragraph._p.append(hyperlink)


def _find_closing_delim(s: str, start: int, delim: str) -> int:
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
    default_bold: bool = False,
    default_italic: bool = False,
    bold_color_hex: str | None = None,
    italic_color_hex: str | None = None,
    explicit_size_pt: float | None = None,
    explicit_color_hex: str | None = None,
    explicit_font: str | None = None,
) -> None:
    bold_rgb = RGBColor.from_string(bold_color_hex) if bold_color_hex else None
    italic_rgb = RGBColor.from_string(italic_color_hex) if italic_color_hex else None
    exp_rgb = RGBColor.from_string(explicit_color_hex) if explicit_color_hex else None

    def emit_plain(chunk: str) -> None:
        if not chunk:
            return
        r = paragraph.add_run(chunk)
        if explicit_font:
            r.font.name = explicit_font
        if explicit_size_pt is not None:
            r.font.size = Pt(explicit_size_pt)
        if default_bold:
            r.bold = True
        if default_italic:
            r.italic = True
        if default_bold and bold_rgb is not None:
            r.font.color.rgb = bold_rgb
        elif default_italic and italic_rgb is not None:
            r.font.color.rgb = italic_rgb
        elif exp_rgb is not None:
            r.font.color.rgb = exp_rgb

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
                r = paragraph.add_run(text[i + 1:end_c], style="HB Code")
                if explicit_size_pt is not None:
                    r.font.size = Pt(max(explicit_size_pt - 0.8, 6.8))
                if default_bold:
                    r.bold = True
                i = end_c + 1
                continue
        if ch == "[":
            m_fn = re.match(r"^\[\^([^\]\n]+)\](?!:)", text[i:])
            if m_fn:
                fid = m_fn.group(1)
                if fid not in _DOCX_FN_DEFS:
                    raise ValueError(f"Undefined DOCX footnote [^{fid}]")
                emit_plain("".join(buf))
                buf.clear()
                fn_num = len(_DOCX_FN_USED) + 1
                _DOCX_FN_USED.append((fn_num, _DOCX_FN_DEFS[fid]))
                r_fn = paragraph.add_run()
                r_fn.font.name = STANDARD_FONT
                r_fn.font.size = Pt(9.5)
                r_fn.font.superscript = True
                r_fn._r.append(parse_xml(f'<w:footnoteReference {nsdecls("w")} w:id="{fn_num}"/>'))
                i += m_fn.end()
                continue
            m_lnk = re.match(r"^\[([^\]]+)\]\(([^)]+)\)", text[i:])
            if m_lnk:
                emit_plain("".join(buf))
                buf.clear()
                lbl_clean = re.sub(r"\*+", "", m_lnk.group(1))
                _add_external_hyperlink(
                    paragraph,
                    lbl_clean,
                    m_lnk.group(2),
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
                    default_bold=True,
                    default_italic=True,
                    bold_color_hex=bold_color_hex,
                    italic_color_hex=italic_color_hex,
                    explicit_size_pt=explicit_size_pt,
                    explicit_color_hex=explicit_color_hex,
                    explicit_font=explicit_font,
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
                    default_bold=True,
                    default_italic=default_italic,
                    bold_color_hex=bold_color_hex,
                    italic_color_hex=italic_color_hex,
                    explicit_size_pt=explicit_size_pt,
                    explicit_color_hex=explicit_color_hex,
                    explicit_font=explicit_font,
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
                    default_bold=default_bold,
                    default_italic=True,
                    bold_color_hex=bold_color_hex,
                    italic_color_hex=italic_color_hex,
                    explicit_size_pt=explicit_size_pt,
                    explicit_color_hex=explicit_color_hex,
                    explicit_font=explicit_font,
                )
                i = end_it + 1
                continue
        buf.append(ch)
        i += 1

    emit_plain("".join(buf))


def _width_for_height_mm(img_path: Path, height_mm: float) -> float:
    with Image.open(img_path) as im:
        return height_mm * (im.size[0] / im.size[1])


def _add_inline_cover_picture(paragraph, img_path: Path, *, width_mm: float | None = None,
                              height_mm: float | None = None, alt: str = "") -> None:
    if not img_path.is_file() or img_path.stat().st_size == 0:
        raise FileNotFoundError(f"Cover image missing or empty: {img_path}")
    run = paragraph.add_run()
    kw = {}
    if width_mm is not None:
        kw["width"] = Mm(width_mm)
    if height_mm is not None:
        kw["height"] = Mm(height_mm)
    inline_shape = run.add_picture(str(img_path), **kw)
    if alt:
        doc_pr = inline_shape._inline.find(qn("wp:docPr"))
        if doc_pr is not None:
            doc_pr.set("descr", alt)


def _render_cover(doc: docx.Document, platform_doc: dict, base_dir: Path) -> int:
    """Render Blatt 1 (Section 1) using genuine vertical paragraph flow (3 inline + 3 page-anchored graphics, ZERO tables, ZERO top space_before) so Apple Pages, WordCraft, LibreOffice, and Word all import identically."""
    cov = platform_doc["handbook_header"]["cover"]
    n_img = 0

    logos_by_id = {lg["id"]: lg for lg in cov["header_logos"]}
    fau_lg = logos_by_id["fau"]
    ai_lg = logos_by_id["ai4artsed"]
    un_lg = logos_by_id["unesco_chair"]

    fau_path = base_dir / fau_lg["file"]
    ai_path = base_dir / ai_lg["file"]
    un_path = base_dir / un_lg["file"]
    lab_path = base_dir / cov["lab_banner_image"]
    hero_path = base_dir / cov["hero_block_image"]
    bmbf_path = base_dir / cov["funding_logo"]["file"]

    fau_h = float(fau_lg["height_mm"])
    ai_h = float(ai_lg["height_mm"])
    ai_w = _width_for_height_mm(ai_path, ai_h)
    un_h = float(un_lg["height_mm"])
    un_w = _width_for_height_mm(un_path, un_h)

    right_edge_mm = COVER_PAGE_W_MM - COVER_MARGIN_LR_MM  # 192.0 mm
    un_x = right_edge_mm - un_w                           # 192.0 mm flush right
    ai_x = (COVER_PAGE_W_MM - ai_w) / 2.0                 # 105.0 mm dead-center axis

    lab_h = float(cov["lab_banner_height_mm"])
    hero_w = float(cov["hero_block_width_mm"])

    # P1: Top logo band — inline FAU establishes real 21.5 mm row height at y = 15.0 mm (space_before = 0); AI4ArtsEd & UNESCO sit at exact page coords
    p_logos = doc.add_paragraph(style="Normal")
    p_logos.paragraph_format.space_before = Pt(0)
    p_logos.paragraph_format.space_after = Mm(22.5)
    p_logos.paragraph_format.line_spacing = 1.0
    _add_inline_cover_picture(p_logos, fau_path, height_mm=fau_h, alt=fau_lg["alt_de"])
    _add_anchored_picture(p_logos, ai_path, width_mm=ai_w, height_mm=ai_h,
                          pos_h_mm=ai_x, pos_v_mm=15.3, alt=ai_lg["alt_de"], doc_id=102)
    _add_anchored_picture(p_logos, un_path, width_mm=un_w, height_mm=un_h,
                          pos_h_mm=un_x, pos_v_mm=15.6, alt=un_lg["alt_de"], doc_id=103)
    n_img += 3

    # P2: Centered UCDCAE AI LAB inline graphic
    p_lab = doc.add_paragraph(style="Normal")
    p_lab.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_lab.paragraph_format.space_before = Pt(0)
    p_lab.paragraph_format.space_after = Mm(3.0)
    p_lab.paragraph_format.line_spacing = 1.0
    _add_inline_cover_picture(p_lab, lab_path, height_mm=lab_h, alt=cov["lab_banner_alt_de"])
    n_img += 1

    # P3: Full-width (174.0 mm) AiTELIER black hero block inline graphic
    p_hero = doc.add_paragraph(style="Normal")
    p_hero.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_hero.paragraph_format.space_before = Pt(0)
    p_hero.paragraph_format.space_after = Mm(20.0)
    p_hero.paragraph_format.line_spacing = 1.0
    _add_inline_cover_picture(p_hero, hero_path, width_mm=hero_w, alt=cov["hero_block_alt_de"])
    n_img += 1

    # P4: Centered document title "Handbuch für Lehrkräfte"
    p_title = doc.add_paragraph(style="HB Cover DocTitle")
    p_title.paragraph_format.space_before = Pt(0)
    p_title.paragraph_format.space_after = Mm(46.0)
    p_title.add_run(cov["doc_title_de"])

    # P5 & P6: Version and automated creation block (separate paragraphs for identical line spacing in Apple Pages, WordCraft, and LibreOffice)
    p_ver1 = doc.add_paragraph(style="HB Cover Version")
    p_ver1.paragraph_format.space_before = Pt(0)
    p_ver1.paragraph_format.space_after = Pt(2.5)
    p_ver1.add_run(cov["version_line_de"])

    p_ver2 = doc.add_paragraph(style="HB Cover Version")
    p_ver2.paragraph_format.space_before = Pt(0)
    p_ver2.paragraph_format.space_after = Mm(17.5)
    p_ver2.add_run(cov["automated_notice"]["de"])

    # P7–P9: Three-line funding & contact block left + right-wrapped BMBFSFJ graphic object
    bmbf_h = float(cov["funding_logo"]["height_mm"])
    bmbf_w = _width_for_height_mm(bmbf_path, bmbf_h)
    footer_lines = [
        f"{cov['funding_line_de']} {cov['grant_id']}".strip(),
        cov["contact_line_de"],
        cov["contact_email"],
    ]
    for idx, ln_txt in enumerate(footer_lines):
        pf = doc.add_paragraph(style="HB Cover Funding")
        pf.paragraph_format.space_before = Pt(0)
        pf.paragraph_format.space_after = Pt(2.0 if idx < len(footer_lines) - 1 else 0.0)
        if idx == 0:
            _add_anchored_picture(
                pf,
                bmbf_path,
                width_mm=bmbf_w,
                height_mm=bmbf_h,
                pos_h_mm=right_edge_mm - bmbf_w,
                rel_h="page",
                pos_v_mm=-1.5,
                rel_v="paragraph",
                wrap="square_left",
                alt=cov["funding_logo"]["alt_de"],
                doc_id=106,
            )
            n_img += 1
        pf.add_run(ln_txt)

    return n_img


def _add_bookmark(paragraph, bookmark_name: str, bm_id: int) -> None:
    bm_start = OxmlElement("w:bookmarkStart")
    bm_start.set(qn("w:id"), str(bm_id))
    bm_start.set(qn("w:name"), bookmark_name)
    bm_end = OxmlElement("w:bookmarkEnd")
    bm_end.set(qn("w:id"), str(bm_id))
    p_el = paragraph._p
    p_pr = p_el.find(qn("w:pPr"))
    if p_pr is not None:
        p_pr.addnext(bm_start)
    else:
        p_el.insert(0, bm_start)
    p_el.append(bm_end)


def _estimate_toc_pages(lines: list[str]) -> list[tuple[int, str, str, int]]:
    entries: list[tuple[int, str, str, int]] = []
    cur_page = 2.0
    bm_idx = 0

    i = 0
    n = len(lines)
    while i < n:
        ln = lines[i]
        s = ln.strip()
        if not s or s == "---" or ln.startswith("# ") or HANDBUCH_HEADER_LINE_RE.match(s):
            i += 1
            continue
        if ln.startswith("## "):
            cur_page = float(int(cur_page) + 1)
            bm_idx += 1
            clean = re.sub(r"\*+|`", "", ln[3:].strip())
            entries.append((1, clean, f"_Toc_ATELIER_{bm_idx:02d}", int(cur_page)))
            cur_page += 0.08
            i += 1
            continue
        if ln.startswith("### "):
            if cur_page - int(cur_page) > 0.88:
                cur_page = float(int(cur_page) + 1)
            bm_idx += 1
            clean = re.sub(r"\*+|`", "", ln[4:].strip())
            entries.append((2, clean, f"_Toc_ATELIER_{bm_idx:02d}", int(cur_page)))
            cur_page += 0.06
            i += 1
            continue
        if FIGURE_IMG_LINE_RE.match(s):
            cur_page += 0.46
            i += 3
            continue
        if ln.startswith("|"):
            while i < n and lines[i].startswith("|"):
                cur_page += 0.032
                i += 1
            continue
        cur_page += max(1, (len(s) + 88) // 92) * 0.022 + 0.008
        i += 1
    return entries


def _render_toc_section(doc: docx.Document, toc_entries: list[tuple[int, str, str, int]]) -> None:
    p_hdr = doc.add_paragraph("Inhaltsverzeichnis", style="HB TOC Heading")
    p_hdr.paragraph_format.page_break_before = True

    tab_pos_mm = BODY_TEXT_W_MM
    for lvl, title_txt, bm_name, page_no in toc_entries:
        style_name = "TOC 1" if lvl == 1 else "TOC 2"
        p = doc.add_paragraph(style=style_name)
        p.paragraph_format.tab_stops.clear_all()
        p.paragraph_format.tab_stops.add_tab_stop(Mm(tab_pos_mm), WD_TAB_ALIGNMENT.RIGHT, WD_TAB_LEADER.DOTS)

        hl = OxmlElement("w:hyperlink")
        hl.set(qn("w:anchor"), bm_name)
        hl.set(qn("w:history"), "1")

        r_txt = OxmlElement("w:r")
        rpr_txt = parse_xml(
            f'<w:rPr {nsdecls("w")}>'
            f'<w:rFonts w:ascii="{STANDARD_FONT}" w:hAnsi="{STANDARD_FONT}"/>'
            f'{"<w:b/>" if lvl == 1 else ""}'
            f'<w:color w:val="{INK_BLACK}"/>'
            f'<w:sz w:val="{17 if lvl == 1 else 16}"/>'
            f'</w:rPr>'
        )
        r_txt.append(rpr_txt)
        t_el = OxmlElement("w:t")
        t_el.text = title_txt
        r_txt.append(t_el)
        hl.append(r_txt)

        r_tab = OxmlElement("w:r")
        r_tab.append(OxmlElement("w:tab"))
        hl.append(r_tab)

        r_pg = OxmlElement("w:r")
        rpr_pg = parse_xml(
            f'<w:rPr {nsdecls("w")}>'
            f'<w:rFonts w:ascii="{STANDARD_FONT}" w:hAnsi="{STANDARD_FONT}"/>'
            f'{"<w:b/>" if lvl == 1 else ""}'
            f'<w:color w:val="{INK_BLACK}"/>'
            f'<w:sz w:val="{17 if lvl == 1 else 16}"/>'
            f'</w:rPr>'
        )
        r_pg.append(rpr_pg)
        t_pg = OxmlElement("w:t")
        t_pg.text = str(page_no)
        r_pg.append(t_pg)
        hl.append(r_pg)

        p._p.append(hl)


def _set_cell_bg(cell, hex_color: str) -> None:
    cell._tc.get_or_add_tcPr().append(parse_xml(f'<w:shd {nsdecls("w")} w:fill="{hex_color}"/>'))


def _style_table_frame(table, top_pad: int, bottom_pad: int, left_pad: int, right_pad: int) -> None:
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    tblPr = table._tbl.tblPr
    tblPr.append(
        parse_xml(
            f'<w:tblBorders {nsdecls("w")}>'
            f'<w:top w:val="single" w:sz="6" w:space="0" w:color="000000"/>'
            f'<w:bottom w:val="single" w:sz="6" w:space="0" w:color="000000"/>'
            f'<w:insideH w:val="single" w:sz="4" w:space="0" w:color="000000"/>'
            f'<w:left w:val="none"/><w:right w:val="none"/>'
            f'<w:insideV w:val="single" w:sz="2" w:space="0" w:color="000000"/>'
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


def _set_cell_shading(cell, fill_hex: str) -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    for old in tcPr.findall(qn("w:shd")):
        tcPr.remove(old)
    tcPr.append(parse_xml(f'<w:shd {nsdecls("w")} w:val="clear" w:color="auto" w:fill="{fill_hex}"/>'))


def _set_cell_text_direction(cell, val: str = "btLr") -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    for old in tcPr.findall(qn("w:textDirection")):
        tcPr.remove(old)
    tcPr.append(parse_xml(f'<w:textDirection {nsdecls("w")} w:val="{val}"/>'))


def _set_row_height(row, pt: float, rule: str = "atLeast", cant_split: bool = True, is_header: bool = False) -> None:
    trPr = row._tr.get_or_add_trPr()
    dxa = int(round(pt * 20))
    trPr.append(parse_xml(f'<w:trHeight {nsdecls("w")} w:val="{dxa}" w:hRule="{rule}"/>'))
    if cant_split:
        trPr.append(parse_xml(f'<w:cantSplit {nsdecls("w")}/>'))
    if is_header:
        trPr.append(parse_xml(f'<w:tblHeader {nsdecls("w")}/>'))


def _mm_to_dxa(mm_val: float) -> int:
    return int(round(mm_val * 1440.0 / 25.4))


def _set_cell_width_dxa(cell, mm_val: float) -> None:
    dxa = _mm_to_dxa(mm_val)
    tcPr = cell._tc.get_or_add_tcPr()
    for old in tcPr.findall(qn("w:tcW")):
        tcPr.remove(old)
    tcPr.append(parse_xml(f'<w:tcW {nsdecls("w")} w:w="{dxa}" w:type="dxa"/>'))


def _set_fixed_table_grid(table, col_widths_mm: list[float]) -> None:
    """Enforce exact fixed column widths for LibreOffice Writer, Apple Pages, WordCraft and Word."""
    total_dxa = sum(_mm_to_dxa(w) for w in col_widths_mm)
    tblPr = table._tbl.tblPr
    for tag in ("w:tblW", "w:tblLayout"):
        for old in tblPr.findall(qn(tag)):
            tblPr.remove(old)
    tblPr.append(parse_xml(f'<w:tblW {nsdecls("w")} w:w="{total_dxa}" w:type="dxa"/>'))
    tblPr.append(parse_xml(f'<w:tblLayout {nsdecls("w")} w:type="fixed"/>'))

    tblGrid = table._tbl.tblGrid
    if tblGrid is not None:
        for old in list(tblGrid):
            tblGrid.remove(old)
        for w in col_widths_mm:
            tblGrid.append(parse_xml(f'<w:gridCol {nsdecls("w")} w:w="{_mm_to_dxa(w)}"/>'))


def _style_matrix_borders(table, border_hex: str, top_pad: int, bottom_pad: int, left_pad: int, right_pad: int) -> None:
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    tblPr = table._tbl.tblPr
    tblPr.append(
        parse_xml(
            f'<w:tblBorders {nsdecls("w")}>'
            f'<w:top w:val="single" w:sz="4" w:space="0" w:color="{border_hex}"/>'
            f'<w:bottom w:val="single" w:sz="4" w:space="0" w:color="{border_hex}"/>'
            f'<w:left w:val="single" w:sz="4" w:space="0" w:color="{border_hex}"/>'
            f'<w:right w:val="single" w:sz="4" w:space="0" w:color="{border_hex}"/>'
            f'<w:insideH w:val="single" w:sz="3" w:space="0" w:color="{border_hex}"/>'
            f'<w:insideV w:val="single" w:sz="3" w:space="0" w:color="{border_hex}"/>'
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


def _heat_hex(a: int, b: int) -> tuple[str, str]:
    if a == 0 and b == 0:
        return "FFFFFF", "B8B4AB"
    t = min(1.0, (a + 0.5 * b) / 14.0)
    r = round(243 - t * (243 - 42))
    g = round(246 - t * (246 - 92))
    bl = round(250 - t * (250 - 138))
    fg = "FFFFFF" if t > 0.55 else "1A2A38"
    return f"{r:02X}{g:02X}{bl:02X}", fg


def _load_ssot_annex_data(ssot_dir: Path) -> tuple[dict, dict[str, dict], dict[str, dict]] | None:
    plat_p = ssot_dir / "platform.yaml"
    places_dir = ssot_dir / "places"
    scens_dir = ssot_dir / "scenarios"
    if not (plat_p.is_file() and places_dir.is_dir() and scens_dir.is_dir()):
        return None
    plat = yaml.safe_load(plat_p.read_text(encoding="utf-8"))
    places = {}
    for p in sorted(places_dir.glob("*.yaml")):
        d = yaml.safe_load(p.read_text(encoding="utf-8"))
        places[str(d["number"])] = d
    scens = {}
    for p in sorted(scens_dir.glob("*.yaml")):
        d = yaml.safe_load(p.read_text(encoding="utf-8"))
        scens[str(d["place_number"])] = d
    if not places or not scens:
        return None
    return plat, places, scens


def _add_cell_run(p, text: str, *, size_pt: float, color_hex: str, bold: bool = False, italic: bool = False):
    r = p.add_run(text)
    r.font.name = STANDARD_FONT
    r.font.size = Pt(size_pt)
    r.bold = bold
    r.italic = italic
    r.font.color.rgb = RGBColor.from_string(color_hex)
    return r


def _render_ssot_matrix_1(doc: docx.Document, plat: dict, scens: dict[str, dict]) -> None:
    """Restore original color-coded density heatmap Matrix 1 (A.1) natively in OOXML."""
    apx = plat["appendix_texts_de"]
    levels = ["Basic", "Intermediate", "Advanced"]
    comp_codes = [c["code"] for dom in plat["competence_domains_de"] for c in dom["competences"]]
    n_reports = len(scens)

    m1 = {c: {lv: [0, 0] for lv in levels} for c in comp_codes}
    for sdoc in scens.values():
        for e in sdoc["ailit_mapping"]["direct_a"]:
            m1[e["competence"]][e["level"]][0] += 1
        for e in sdoc["ailit_mapping"]["adapted_b"]:
            m1[e["competence"]][e["level"]][1] += 1
    beyond_cnt = sum(1 for sdoc in scens.values() if sdoc["ailit_mapping"].get("beyond_framework_en"))

    # Total rows: 1 header + 4 domain banners + 19 competences + 1 sum + 1 beyond banner + 1 beyond row = 27
    col_widths_f = [21.0, 83.0, 17.5, 18.0, 16.5, 18.0]
    col_widths = [Mm(w) for w in col_widths_f]
    total_rows = 1 + len(plat["competence_domains_de"]) + len(comp_codes) + 3
    tbl = doc.add_table(rows=total_rows, cols=6)
    _set_fixed_table_grid(tbl, col_widths_f)
    _style_matrix_borders(tbl, "CBD5E1", top_pad=22, bottom_pad=22, left_pad=50, right_pad=50)

    def _prep(cell, width_mm, align=WD_ALIGN_PARAGRAPH.LEFT, fill=None):
        _set_cell_width_dxa(cell, width_mm.mm if hasattr(width_mm, "mm") else width_mm / EMU_PER_MM)
        cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        if fill:
            _set_cell_shading(cell, fill)
        cp = cell.paragraphs[0]
        cp.paragraph_format.space_before = Pt(0)
        cp.paragraph_format.space_after = Pt(0)
        cp.paragraph_format.line_spacing = 1.08
        cp.alignment = align
        return cp

    # Header row
    r_idx = 0
    _set_row_height(tbl.rows[r_idx], 13.5, is_header=True)
    headers = ["Kürzel", "Kompetenzbeschreibung (Arbeitsübersetzung)", "Basic", "Interm.", "Adv.", "Gesamt"]
    for c_i, htxt in enumerate(headers):
        al = WD_ALIGN_PARAGRAPH.CENTER if c_i >= 2 else WD_ALIGN_PARAGRAPH.LEFT
        cp = _prep(tbl.rows[r_idx].cells[c_i], col_widths[c_i], al, "1E293B")
        _add_cell_run(cp, htxt, size_pt=7.2, color_hex="FFFFFF", bold=True)
    r_idx += 1

    # Domain groups + 19 competences
    for dom in plat["competence_domains_de"]:
        _set_row_height(tbl.rows[r_idx], 11.2)
        merged = tbl.rows[r_idx].cells[0].merge(tbl.rows[r_idx].cells[5])
        cp = _prep(merged, Mm(sum(col_widths_f)), WD_ALIGN_PARAGRAPH.LEFT, "E2E8F0")
        _add_cell_run(cp, dom["heading_pdf_de"], size_pt=6.7, color_hex="0F172A", bold=True)
        r_idx += 1

        for comp in dom["competences"]:
            code = comp["code"]
            desc = comp["description_de"]
            _set_row_height(tbl.rows[r_idx], 11.2)
            cp0 = _prep(tbl.rows[r_idx].cells[0], col_widths[0], WD_ALIGN_PARAGRAPH.LEFT, "FFFFFF")
            _add_cell_run(cp0, code, size_pt=7.1, color_hex="0F172A", bold=True)
            cp1 = _prep(tbl.rows[r_idx].cells[1], col_widths[1], WD_ALIGN_PARAGRAPH.LEFT, "FFFFFF")
            _add_cell_run(cp1, desc, size_pt=7.1, color_hex="1E293B")

            tot_a = tot_b = 0
            for lv_i, lv in enumerate(levels, start=2):
                a, b = m1[code][lv]
                tot_a += a
                tot_b += b
                bg_hex, fg_hex = _heat_hex(a, b)
                cp = _prep(tbl.rows[r_idx].cells[lv_i], col_widths[lv_i], WD_ALIGN_PARAGRAPH.CENTER, bg_hex)
                if a == 0 and b == 0:
                    _add_cell_run(cp, "·", size_pt=7.1, color_hex="B8B4AB")
                elif a > 0 and b > 0:
                    _add_cell_run(cp, str(a), size_pt=7.1, color_hex=fg_hex, bold=True)
                    _add_cell_run(cp, f" +{b}", size_pt=6.2, color_hex=fg_hex, italic=True)
                elif a > 0:
                    _add_cell_run(cp, str(a), size_pt=7.1, color_hex=fg_hex, bold=True)
                else:
                    _add_cell_run(cp, f"+{b}", size_pt=6.8, color_hex="9A4E1C", bold=True, italic=True)

            cpt = _prep(tbl.rows[r_idx].cells[5], col_widths[5], WD_ALIGN_PARAGRAPH.CENTER, "F8FAFC")
            _add_cell_run(cpt, str(tot_a), size_pt=7.1, color_hex="0F172A", bold=True)
            if tot_b:
                _add_cell_run(cpt, f" +{tot_b}", size_pt=6.2, color_hex="9A4E1C", italic=True)
            r_idx += 1

    # Sum row
    _set_row_height(tbl.rows[r_idx], 12.2)
    sum_lbl = tbl.rows[r_idx].cells[0].merge(tbl.rows[r_idx].cells[1])
    cps = _prep(sum_lbl, col_widths[0] + col_widths[1], WD_ALIGN_PARAGRAPH.LEFT, "F1F5F9")
    _add_cell_run(cps, f"Summe aller Zuordnungseinträge über {n_reports} Berichte", size_pt=7.1, color_hex="0F172A", bold=True)
    grand_a = grand_b = 0
    for lv_i, lv in enumerate(levels, start=2):
        ca = sum(m1[c][lv][0] for c in comp_codes)
        cb = sum(m1[c][lv][1] for c in comp_codes)
        grand_a += ca
        grand_b += cb
        cp = _prep(tbl.rows[r_idx].cells[lv_i], col_widths[lv_i], WD_ALIGN_PARAGRAPH.CENTER, "F1F5F9")
        _add_cell_run(cp, str(ca), size_pt=7.1, color_hex="0F172A", bold=True)
        _add_cell_run(cp, f" +{cb}", size_pt=6.2, color_hex="9A4E1C", italic=True)
    cpg = _prep(tbl.rows[r_idx].cells[5], col_widths[5], WD_ALIGN_PARAGRAPH.CENTER, "F1F5F9")
    _add_cell_run(cpg, str(grand_a), size_pt=7.1, color_hex="0F172A", bold=True)
    _add_cell_run(cpg, f" +{grand_b}", size_pt=6.2, color_hex="9A4E1C", italic=True)
    r_idx += 1

    # Beyond domain banner
    _set_row_height(tbl.rows[r_idx], 11.2)
    bdom = tbl.rows[r_idx].cells[0].merge(tbl.rows[r_idx].cells[5])
    cpb = _prep(bdom, Mm(sum(col_widths_f)), WD_ALIGN_PARAGRAPH.LEFT, "E2E8F0")
    _add_cell_run(cpb, apx["beyond_domain_pdf_de"], size_pt=6.7, color_hex="0F172A", bold=True)
    r_idx += 1

    # Beyond row
    _set_row_height(tbl.rows[r_idx], 12.2)
    cp0 = _prep(tbl.rows[r_idx].cells[0], col_widths[0], WD_ALIGN_PARAGRAPH.LEFT, "FDF6EF")
    _add_cell_run(cp0, "Darüber", size_pt=7.1, color_hex="0F172A", bold=True)
    cp1 = _prep(tbl.rows[r_idx].cells[1], col_widths[1], WD_ALIGN_PARAGRAPH.LEFT, "FDF6EF")
    _add_cell_run(cp1, apx["beyond_desc_de"], size_pt=7.1, color_hex="1E293B")
    note_cell = tbl.rows[r_idx].cells[2].merge(tbl.rows[r_idx].cells[4])
    cpn = _prep(note_cell, col_widths[2] + col_widths[3] + col_widths[4], WD_ALIGN_PARAGRAPH.CENTER, "FDF6EF")
    _add_cell_run(
        cpn,
        f"{beyond_cnt} von {n_reports} Nutzungsberichten dokumentieren Beiträge jenseits des Rahmens",
        size_pt=6.8,
        color_hex="7C4A1D",
        italic=True,
    )
    cpt = _prep(tbl.rows[r_idx].cells[5], col_widths[5], WD_ALIGN_PARAGRAPH.CENTER, "FDF6EF")
    _add_cell_run(cpt, f"{beyond_cnt}/{n_reports}", size_pt=7.1, color_hex="0F172A", bold=True)


def _render_ssot_matrix_2(doc: docx.Document, plat: dict, places: dict[str, dict], scens: dict[str, dict]) -> None:
    """Restore original color-coded single-page Matrix 2 (A.2) with 90-degree rotated headers natively in OOXML."""
    lvl_letter = {"Basic": "B", "Intermediate": "I", "Advanced": "A"}
    comp_codes = [c["code"] for dom in plat["competence_domains_de"] for c in dom["competences"]]
    place_nums = sorted(places.keys())

    # 174 mm total: col0 = 48.0 mm + 20 cols * 6.30 mm = 174.0 mm (explicit fixed grid for LibreOffice/Pages/Word)
    col_widths_f = [48.0] + [6.30] * (len(comp_codes) + 1)
    col_widths = [Mm(w) for w in col_widths_f]
    tbl = doc.add_table(rows=1 + len(place_nums), cols=len(col_widths))
    _set_fixed_table_grid(tbl, col_widths_f)
    _style_matrix_borders(tbl, "CBD5E1", top_pad=10, bottom_pad=10, left_pad=12, right_pad=12)

    def _prep(cell, width_mm, align=WD_ALIGN_PARAGRAPH.CENTER, fill="FFFFFF", vj=WD_ALIGN_VERTICAL.CENTER):
        _set_cell_width_dxa(cell, width_mm.mm if hasattr(width_mm, "mm") else width_mm / EMU_PER_MM)
        cell.vertical_alignment = vj
        _set_cell_shading(cell, fill)
        cp = cell.paragraphs[0]
        cp.paragraph_format.space_before = Pt(0)
        cp.paragraph_format.space_after = Pt(0)
        cp.paragraph_format.line_spacing = 1.0
        cp.alignment = align
        return cp

    # Header row with 90-degree rotated full labels (E1 · Engage 1 ... Darüber)
    _set_row_height(tbl.rows[0], 56.0, rule="exact", is_header=True)
    cp_corner = _prep(tbl.rows[0].cells[0], col_widths[0], WD_ALIGN_PARAGRAPH.LEFT, "1E293B", WD_ALIGN_VERTICAL.BOTTOM)
    _add_cell_run(cp_corner, "Arbeitsbereich / Instrument", size_pt=6.8, color_hex="FFFFFF", bold=True)

    rot_labels = []
    for c in comp_codes:
        short = c.replace("Engage ", "E").replace("Create ", "C").replace("Manage ", "M").replace("Shape ", "S")
        rot_labels.append(f"{short} · {c}")
    rot_labels.append("Darüber")

    for idx, rlabel in enumerate(rot_labels, start=1):
        cell = tbl.rows[0].cells[idx]
        _set_cell_text_direction(cell, "btLr")
        cp = _prep(cell, col_widths[idx], WD_ALIGN_PARAGRAPH.LEFT, "F8FAFC", WD_ALIGN_VERTICAL.CENTER)
        _add_cell_run(cp, rlabel, size_pt=5.8, color_hex="1E293B", bold=True)

    # 33 place rows (compact ~12.4 pt exact/atLeast -> 33 * 12.6 + 66 = 482 pt ~ 170 mm -> fits 1 page!)
    order_lv = {"B": 0, "I": 1, "A": 2}
    for r_i, num in enumerate(place_nums, start=1):
        _set_row_height(tbl.rows[r_i], 11.4, rule="exact", cant_split=True)
        label = places[num]["matrix_label_de"]
        sdoc = scens[num]
        cp0 = _prep(tbl.rows[r_i].cells[0], col_widths[0], WD_ALIGN_PARAGRAPH.LEFT, "FFFFFF")
        _add_cell_run(cp0, label, size_pt=6.0, color_hex="0F172A", bold=True)

        by_c: dict[str, list[tuple[str, str]]] = {c: [] for c in comp_codes}
        for e in sdoc["ailit_mapping"]["direct_a"]:
            by_c[e["competence"]].append(("a", lvl_letter[e["level"]]))
        for e in sdoc["ailit_mapping"]["adapted_b"]:
            by_c[e["competence"]].append(("b", lvl_letter[e["level"]]))

        for c_i, c in enumerate(comp_codes, start=1):
            items = sorted(by_c[c], key=lambda x: (order_lv[x[1]], 0 if x[0] == "a" else 1))
            if not items:
                cp = _prep(tbl.rows[r_i].cells[c_i], col_widths[c_i], WD_ALIGN_PARAGRAPH.CENTER, "FFFFFF")
                _add_cell_run(cp, "·", size_pt=6.0, color_hex="CBD5E1")
            else:
                has_a = any(k == "a" for k, _ in items)
                bg = "EAF1F7" if has_a else "FBF2EA"
                cp = _prep(tbl.rows[r_i].cells[c_i], col_widths[c_i], WD_ALIGN_PARAGRAPH.CENTER, bg)
                seen = set()
                for k, lv in items:
                    if (k, lv) in seen:
                        continue
                    seen.add((k, lv))
                    if k == "a":
                        _add_cell_run(cp, lv, size_pt=6.0, color_hex="1E4D78", bold=True)
                    else:
                        has_same_a = ("a", lv) in seen
                        txt_b = f"/{lv.lower()}" if has_same_a else lv
                        _add_cell_run(cp, txt_b, size_pt=6.0, color_hex="9A4E1C", bold=True, italic=True)

        c_last = len(comp_codes) + 1
        if sdoc["ailit_mapping"].get("beyond_framework_en"):
            cpb = _prep(tbl.rows[r_i].cells[c_last], col_widths[c_last], WD_ALIGN_PARAGRAPH.CENTER, "FDF3E8")
            _add_cell_run(cpb, "•", size_pt=7.8, color_hex="B8622A", bold=True)
        else:
            cpb = _prep(tbl.rows[r_i].cells[c_last], col_widths[c_last], WD_ALIGN_PARAGRAPH.CENTER, "FFFFFF")
            _add_cell_run(cpb, "·", size_pt=6.0, color_hex="CBD5E1")


def _render_pipe_table(doc: docx.Document, table_lines: list[str], ssot_dir: Path | None = None) -> None:
    """Render genuine statistical data matrices (Anhang A.1 and A.2 only) using the original color-coded design."""
    rows_raw = []
    for idx, ln in enumerate(table_lines):
        cells = [c.strip() for c in ln.strip().strip("|").split("|")]
        if idx == 1 and all(re.match(r"^:?-{2,}:?$", c) for c in cells):
            continue
        rows_raw.append(cells)
    if not rows_raw:
        return
    ncols = len(rows_raw[0])
    ssot_bundle = _load_ssot_annex_data(ssot_dir or (HERE.parent / "ssot"))
    if ssot_bundle is not None:
        plat, places, scens = ssot_bundle
        if ncols == 6:
            _render_ssot_matrix_1(doc, plat, scens)
            return
        if ncols >= 20:
            _render_ssot_matrix_2(doc, plat, places, scens)
            return

    # Minimal fallback if SSoT YAML directory is unavailable
    tbl = doc.add_table(rows=len(rows_raw), cols=ncols)
    _style_table_frame(tbl, 40, 40, 50, 50)
    for r_i, cells in enumerate(rows_raw):
        for c_i in range(ncols):
            val = cells[c_i] if c_i < len(cells) else ""
            cp = tbl.rows[r_i].cells[c_i].paragraphs[0]
            _append_inline_runs(cp, val, explicit_font=STANDARD_FONT, explicit_size_pt=7.5)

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
    p = doc.add_paragraph(style="HB Figure")
    run = p.add_run()
    inline_shape = run.add_picture(str(img_path), width=Mm(target_w_mm))
    if alt:
        doc_pr = inline_shape._inline.find(qn("wp:docPr"))
        if doc_pr is not None:
            doc_pr.set("descr", alt)


def _add_figure_caption(doc: docx.Document, m_cap: re.Match) -> None:
    p = doc.add_paragraph(style="Caption")
    dark = RGBColor.from_string(INK_BLACK)

    def bold_run(text: str, *, code: bool = False) -> None:
        if not text:
            return
        r = p.add_run(text, style="HB Code" if code else None)
        r.bold = True
        r.italic = False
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
    _append_inline_runs(p, m_cap.group("caption"), default_italic=True)


def _add_ailit_box(doc: docx.Document, text: str) -> None:
    p = doc.add_paragraph(style="HB AILit Box")
    _append_inline_runs(p, text)


def _configure_running_header_footer(section, hdr_cfg: dict, *, include_header: bool = True) -> None:
    section.different_first_page_header_footer = False
    section.header.is_linked_to_previous = False
    section.footer.is_linked_to_previous = False

    for st_hf in ("Header", "Footer"):
        ppr_hf = doc_styles_el = section.part.styles[st_hf].element.get_or_add_pPr()
        old_tabs = ppr_hf.find(qn("w:tabs"))
        if old_tabs is not None:
            ppr_hf.remove(old_tabs)
    if include_header:
        hp = section.header.paragraphs[0] if section.header.paragraphs else section.header.add_paragraph()
        hp.style = "Header"
        hp.paragraph_format.tab_stops.clear_all()
        hp.paragraph_format.tab_stops.add_tab_stop(Mm(BODY_TEXT_W_MM), WD_TAB_ALIGNMENT.RIGHT)
        hp.add_run(f"{hdr_cfg['running_header_left_de']}\t{hdr_cfg['running_header_right_de']}")

    fp = section.footer.paragraphs[0] if section.footer.paragraphs else section.footer.add_paragraph()
    fp.style = "Footer"
    fp.paragraph_format.tab_stops.clear_all()
    fp.paragraph_format.tab_stops.add_tab_stop(Mm(BODY_TEXT_W_MM), WD_TAB_ALIGNMENT.RIGHT)
    fp.add_run(f"{hdr_cfg['running_footer_left_de']}\tSeite ")
    for fld_xml in (
        f'<w:fldChar {nsdecls("w")} w:fldCharType="begin"/>',
        f'<w:instrText {nsdecls("w")} xml:space="preserve"> PAGE </w:instrText>',
        f'<w:fldChar {nsdecls("w")} w:fldCharType="separate"/>',
    ):
        fp.add_run()._r.append(parse_xml(fld_xml))
    fp.add_run("2")
    fp.add_run()._r.append(parse_xml(f'<w:fldChar {nsdecls("w")} w:fldCharType="end"/>'))


def build_docx(md_path: Path = DEFAULT_MD, out_path: Path = DEFAULT_DOCX,
               platform_path: Path = DEFAULT_PLATFORM_YAML) -> Path:
    md_bytes = md_path.read_bytes()
    hb_sha = hashlib.sha256(md_bytes).hexdigest()
    md_text = md_bytes.decode("utf-8")
    lines = md_text.splitlines()
    platform_doc = yaml.safe_load(platform_path.read_text("utf-8"))
    hdr_cfg = platform_doc["handbook_header"]
    fig_count = 0
    ailit_count = 0

    doc = docx.Document()
    _setup_styles(doc)
    numbering = _NumberingHelper(doc)

    # Section 1: Blatt 1 (Deckblatt)
    sec_cover = doc.sections[0]
    sec_cover.page_width = Mm(COVER_PAGE_W_MM)
    sec_cover.page_height = Mm(COVER_PAGE_H_MM)
    sec_cover.top_margin = Mm(15)
    sec_cover.bottom_margin = Mm(15)
    sec_cover.left_margin = Mm(COVER_MARGIN_LR_MM)
    sec_cover.right_margin = Mm(COVER_MARGIN_LR_MM)

    cover_media_count = _render_cover(doc, platform_doc, md_path.parent)

    # Section 2: Blatt 2 (Inhaltsverzeichnis)
    toc_entries = _estimate_toc_pages(lines)
    sec_toc = doc.add_section(WD_SECTION.NEW_PAGE)
    sec_toc.page_width = Mm(COVER_PAGE_W_MM)
    sec_toc.page_height = Mm(COVER_PAGE_H_MM)
    sec_toc.top_margin = Mm(17)
    sec_toc.bottom_margin = Mm(17)
    sec_toc.left_margin = Mm(BODY_MARGIN_LR_MM)
    sec_toc.right_margin = Mm(BODY_MARGIN_LR_MM)
    _configure_running_header_footer(sec_toc, hdr_cfg, include_header=False)
    _render_toc_section(doc, toc_entries)

    # Section 3: Blatt 3+ (Hauptteil und Anhang)
    sec_body = doc.add_section(WD_SECTION.NEW_PAGE)
    sec_body.page_width = Mm(COVER_PAGE_W_MM)
    sec_body.page_height = Mm(COVER_PAGE_H_MM)
    sec_body.top_margin = Mm(20)
    sec_body.bottom_margin = Mm(20)
    sec_body.left_margin = Mm(BODY_MARGIN_LR_MM)
    sec_body.right_margin = Mm(BODY_MARGIN_LR_MM)
    _configure_running_header_footer(sec_body, hdr_cfg, include_header=True)

    h1_count = 0
    bm_cursor = 0
    active_num_list_id: int | None = None
    active_subnum_list_id: int | None = None
    i = 0
    _DOCX_FN_DEFS.clear()
    _DOCX_FN_USED.clear()
    _filtered_lines: list[str] = []
    for _l in lines:
        _mf = FN_DEF_RE.match(_l.strip())
        if _mf:
            _DOCX_FN_DEFS[_mf.group('id')] = _mf.group('body').strip()
        else:
            _filtered_lines.append(_l)
    lines = _filtered_lines
    n = len(lines)

    while i < n:
        ln = lines[i]
        stripped = ln.strip()
        if not stripped or stripped == "---":
            i += 1
            continue

        if ln.startswith("# ") or HANDBUCH_HEADER_LINE_RE.match(stripped):
            i += 1
            continue

        if stripped == AILIT_BOX_OPEN:
            active_num_list_id = None
            active_subnum_list_id = None
            if i + 2 >= n or not lines[i + 1].startswith("> ") or lines[i + 2].strip() != AILIT_BOX_CLOSE:
                raise ValueError(f"{md_path.name}:{i + 1}: malformed AI-Literacy box")
            _add_ailit_box(doc, lines[i + 1][2:].strip())
            ailit_count += 1
            i += 3
            continue

        if ln.startswith("## "):
            active_num_list_id = None
            active_subnum_list_id = None
            h1_count += 1
            p = doc.add_paragraph(style="Heading 1")
            p.paragraph_format.page_break_before = True
            _append_inline_runs(p, ln[3:].strip())
            if bm_cursor < len(toc_entries):
                _add_bookmark(p, toc_entries[bm_cursor][2], bm_cursor + 1)
                bm_cursor += 1
            i += 1
            continue

        if ln.startswith("### "):
            active_num_list_id = None
            active_subnum_list_id = None
            h2_txt = ln[4:].strip()
            p = doc.add_paragraph(style="Heading 2")
            if h2_txt.startswith("A.2 "):
                p.paragraph_format.page_break_before = True
                p.paragraph_format.space_before = Pt(0)
            _append_inline_runs(p, h2_txt)
            if bm_cursor < len(toc_entries):
                _add_bookmark(p, toc_entries[bm_cursor][2], bm_cursor + 1)
                bm_cursor += 1
            i += 1
            continue

        if ln.startswith("#### "):
            active_num_list_id = None
            active_subnum_list_id = None
            p = doc.add_paragraph(style="Heading 3")
            _append_inline_runs(p, ln[5:].strip())
            i += 1
            continue

        m_img = FIGURE_IMG_LINE_RE.match(stripped)
        if m_img:
            active_num_list_id = None
            active_subnum_list_id = None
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

        if ln.startswith("|"):
            active_num_list_id = None
            active_subnum_list_id = None
            tbl_lines = []
            while i < n and lines[i].startswith("|"):
                tbl_lines.append(lines[i])
                i += 1
            _render_pipe_table(doc, tbl_lines, ssot_dir=md_path.parent.parent / "ssot")
            continue

        if ln.startswith("- "):
            active_num_list_id = None
            active_subnum_list_id = None
            p = doc.add_paragraph(style="HB List Bullet")
            numbering.apply(p, numbering.bullet_num_id, level=0)
            if ln.startswith("- **Unterrichtsbeispiel ·"):
                p.paragraph_format.keep_with_next = True
            _append_inline_runs(p, ln[2:].strip())
            i += 1
            continue

        m_num = re.match(r"^(\d+)\.\s+(.*)$", ln)
        if m_num:
            active_subnum_list_id = None
            if int(m_num.group(1)) == 1 or active_num_list_id is None:
                active_num_list_id = numbering.new_decimal_list_id()
            p = doc.add_paragraph(style="HB List Number")
            numbering.apply(p, active_num_list_id, level=0)
            _append_inline_runs(p, m_num.group(2).strip())
            i += 1
            continue

        if ln.startswith("  - "):
            p = doc.add_paragraph(style="HB List SubBullet")
            numbering.apply(p, numbering.bullet_num_id, level=1)
            _append_inline_runs(p, ln[4:].strip())
            i += 1
            continue

        m_subnum = re.match(r"^  (\d+)\.\s+(.*)$", ln)
        if m_subnum:
            if int(m_subnum.group(1)) == 1 or active_subnum_list_id is None:
                active_subnum_list_id = numbering.new_decimal_list_id()
            p = doc.add_paragraph(style="HB List SubNumber")
            numbering.apply(p, active_subnum_list_id, level=1)
            _append_inline_runs(p, m_subnum.group(2).strip())
            i += 1
            continue

        if ln.startswith("  "):
            p = doc.add_paragraph(style="HB Indented")
            _append_inline_runs(p, ln.strip())
            i += 1
            continue

        active_num_list_id = None
        active_subnum_list_id = None
        para_parts = [stripped]
        i += 1
        while i < n:
            nxt = lines[i]
            nxt_s = nxt.strip()
            if (
                not nxt_s
                or nxt_s == "---"
                or nxt.startswith(("# ", "## ", "### ", "#### ", "- ", "|", "  ", "<p ", "![", "<!--"))
                or re.match(r"^\d+\.\s+", nxt)
            ):
                break
            para_parts.append(nxt_s)
            i += 1
        p = doc.add_paragraph(style="Normal")
        if len(doc.paragraphs) >= 2 and doc.paragraphs[-2].style.name.startswith("HB List "):
            doc.paragraphs[-2].paragraph_format.space_after = Pt(6.5)
        if stripped.startswith("*Rahmen:"):
            p.paragraph_format.keep_with_next = True
        _append_inline_runs(p, " ".join(para_parts))

    if ailit_count != AILIT_BOX_COUNT:
        raise ValueError(f"{md_path.name}: expected {AILIT_BOX_COUNT} AI-Literacy boxes, rendered {ailit_count}")

    cp = doc.core_properties
    cp.title = "ATELIER · Handbuch für Lehrkräfte"
    cp.author = "UCDCAE AI LAB · UNESCO Chair in Digital Culture and Arts in Education (FAU Erlangen-Nürnberg)"
    cp.subject = "Pädagogisch-künstlerische Experimentierplattform für die kulturell-ästhetische Medienbildung"
    cp.language = "de-DE"
    cp.created = FIXED_TS
    cp.modified = FIXED_TS
    cp.keywords = (
        f"ATELIER; Handbuch; SSoT; cover_media:{cover_media_count}; figures:{fig_count}; ssot_sha256:{hb_sha}"
    )

    buffer = io.BytesIO()
    doc.save(buffer)
    deterministic_bytes = _repackage_deterministic(buffer.getvalue())

    out_path.parent.mkdir(parents=True, exist_ok=True)
    if not out_path.exists() or out_path.read_bytes() != deterministic_bytes:
        out_path.write_bytes(deterministic_bytes)
    return out_path


def _repackage_deterministic(package_bytes: bytes) -> bytes:
    with zipfile.ZipFile(io.BytesIO(package_bytes)) as src:
        entries = {name: src.read(name) for name in src.namelist()}
    if _DOCX_FN_USED and "word/footnotes.xml" not in entries:
        import xml.sax.saxutils as saxutils
        fn_items = [
            '<w:footnote w:type="separator" w:id="-1"><w:p><w:r><w:separator/></w:r></w:p></w:footnote>',
            '<w:footnote w:type="continuationSeparator" w:id="0"><w:p><w:r><w:continuationSeparator/></w:r></w:p></w:footnote>',
        ]
        for fn_num, fn_body in _DOCX_FN_USED:
            plain_fn = re.sub(r"\*+([^*]+)\*+", r"\1", fn_body)
            plain_fn = re.sub(r"`([^`]+)`", r"\1", plain_fn)
            esc_fn = saxutils.escape(plain_fn)
            fn_items.append(
                f'<w:footnote w:id="{fn_num}">'
                f'<w:p><w:pPr><w:spacing w:before="20" w:after="40" w:line="220" w:lineRule="auto"/></w:pPr>'
                f'<w:r><w:rPr><w:rFonts w:ascii="{STANDARD_FONT}" w:hAnsi="{STANDARD_FONT}"/><w:sz w:val="15"/><w:vertAlign w:val="superscript"/></w:rPr><w:footnoteRef/></w:r>'
                f'<w:r><w:rPr><w:rFonts w:ascii="{STANDARD_FONT}" w:hAnsi="{STANDARD_FONT}"/><w:sz w:val="16"/></w:rPr><w:t xml:space="preserve"> {esc_fn}</w:t></w:r>'
                f'</w:p></w:footnote>'
            )
        fn_xml = (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<w:footnotes xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
            + "".join(fn_items)
            + "</w:footnotes>"
        )
        entries["word/footnotes.xml"] = fn_xml.encode("utf-8")
        ct_xml = entries[CONTENT_TYPES_ENTRY].decode("utf-8")
        if "/word/footnotes.xml" not in ct_xml:
            ct_xml = ct_xml.replace(
                "</Types>",
                '<Override PartName="/word/footnotes.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.footnotes+xml"/></Types>',
            )
            entries[CONTENT_TYPES_ENTRY] = ct_xml.encode("utf-8")
        rels_key = "word/_rels/document.xml.rels"
        rels_xml = entries[rels_key].decode("utf-8")
        if "relationships/footnotes" not in rels_xml:
            rels_xml = rels_xml.replace(
                "</Relationships>",
                '<Relationship Id="rIdFootnotes1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/footnotes" Target="footnotes.xml"/></Relationships>',
            )
            entries[rels_key] = rels_xml.encode("utf-8")
    if "word/theme/theme1.xml" in entries:
        t_xml = entries["word/theme/theme1.xml"].decode("utf-8")
        t_xml = t_xml.replace('typeface="Calibri Light"', f'typeface="{STANDARD_FONT}"')
        t_xml = t_xml.replace('typeface="Calibri"', f'typeface="{STANDARD_FONT}"')
        t_xml = t_xml.replace('typeface="Cambria"', f'typeface="{STANDARD_FONT}"')
        t_xml = t_xml.replace('typeface="Aptos Display"', f'typeface="{STANDARD_FONT}"')
        t_xml = t_xml.replace('typeface="Aptos"', f'typeface="{STANDARD_FONT}"')
        entries["word/theme/theme1.xml"] = t_xml.encode("utf-8")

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
    parser.add_argument("--platform", type=Path, default=DEFAULT_PLATFORM_YAML)
    parser.add_argument(
        "--check",
        action="store_true",
        help="Verify output DOCX matches input HANDBUCH.md sha256, figure count and cover image count.",
    )
    args = parser.parse_args(argv)

    md_bytes = args.input.read_bytes()
    expected_sha = hashlib.sha256(md_bytes).hexdigest()
    if args.check:
        expected_fig_count = count_md_figures(md_bytes.decode("utf-8"))
        platform_doc = yaml.safe_load(args.platform.read_text("utf-8"))
        expected_cover_count = len(cover_image_files(platform_doc))
        actual_sha, meta_fig_count, media_count, meta_cover_count = read_docx_provenance(args.output)
        ok = True
        if actual_sha != expected_sha:
            print(
                f"{args.output.name} metadata sha256 ({actual_sha}) does not match {args.input.name} ({expected_sha})",
                file=sys.stderr,
            )
            ok = False
        if not (
            meta_fig_count == expected_fig_count
            and meta_cover_count == expected_cover_count
            and media_count == expected_fig_count + expected_cover_count
        ):
            print(
                f"{args.output.name} images mismatch: word/media={media_count}, "
                f"metadata figures={meta_fig_count} cover_media={meta_cover_count}, "
                f"{args.input.name}={expected_fig_count} figures, {args.platform.name}={expected_cover_count} cover images",
                file=sys.stderr,
            )
            ok = False
        if not ok:
            return 1
        print(
            f"DOCX check OK: {args.output.name} matches {args.input.name} "
            f"({expected_sha[:12]}, {expected_fig_count} figures + {expected_cover_count} cover images)."
        )
        return 0

    out = build_docx(args.input, args.output, args.platform)
    print(f"Built {out} ({out.stat().st_size} bytes, ssot_sha256:{expected_sha[:12]}).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
