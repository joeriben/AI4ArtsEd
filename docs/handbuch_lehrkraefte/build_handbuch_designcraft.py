#!/usr/bin/env python3
"""Deterministischer DesignCraft-Satzgenerator fuer das ATELIER-Handbuch fuer Lehrkraefte.

Erzeugt aus ``HANDBUCH.md`` und ``docs/ssot/platform.yaml`` ueber ``designcraft-cli``:
  1. ``ATELIER_Handbuch_fuer_Lehrkraefte.designcraft`` (offenes natives DTP-Layoutformat,
     alle 62 Abbildungen verlustfrei eingebettet, Knuth-Plass-Absatzkomposition,
     deutsche Silbentrennung nach Reform 2006, Musterseiten A/B, lebendes Inhaltsverzeichnis)
  2. ``ATELIER_Handbuch_fuer_Lehrkraefte_DesignCraft.pdf`` (druckfertiges PDF mit Tag-Struktur
     und klickbaren PDF-Lesezeichen, rein schwarze Typografie #000000 auf Weiss)
  3. ``ATELIER_Handbuch_fuer_Lehrkraefte.idml`` (offenes InDesign-/Affinity-Austauschpaket)
"""

from __future__ import annotations

import argparse
import hashlib
import html
import json
import os
import re
import subprocess
import sys
import zipfile
from pathlib import Path

from PIL import Image
import yaml

HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parent.parent
DEFAULT_MD = HERE / "HANDBUCH.md"
DEFAULT_PLATFORM_YAML = REPO_ROOT / "docs/ssot/platform.yaml"
DEFAULT_DESIGNCRAFT = HERE / "ATELIER_Handbuch_fuer_Lehrkraefte.designcraft"
DEFAULT_DC_PDF = HERE / "ATELIER_Handbuch_fuer_Lehrkraefte_DesignCraft.pdf"
DEFAULT_IDML = HERE / "ATELIER_Handbuch_fuer_Lehrkraefte.idml"
DEFAULT_CLI = Path("/Applications/DesignCraft.app/Contents/MacOS/designcraft-cli")

PT_PER_MM = 72.0 / 25.4
PAGE_W_MM = 210.0
PAGE_H_MM = 297.0
MARGIN_LR_MM = 18.0
MARGIN_TB_MM = 20.0
CONTENT_W_MM = PAGE_W_MM - 2.0 * MARGIN_LR_MM  # 174.0 mm
CONTENT_W_PT = CONTENT_W_MM * PT_PER_MM        # 493.228 pt

FIGURE_MAX_W_MM = 174.0
FIGURE_MAX_H_MM = 132.0
AILIT_BOX_OPEN = "<!-- ailit-box -->"
AILIT_BOX_CLOSE = "<!-- /ailit-box -->"
AILIT_BOX_COUNT = 10
FIXED_CREATED_UNIX = 1796306400  # 2026-12-03T14:00:00Z

STANDARD_FONT = "Arial"
MONO_FONT = "Courier New"
LANG_DE = "German: 2006 Reform"

HANDBUCH_HEADER_LINE_RE = re.compile(
    r'^<p class="(?:subtitle|meta|cover-[a-z]+)">.*</p>\s*$'
)
FIGURE_IMG_LINE_RE = re.compile(
    r"^!\[(?P<alt>[^\]\n]*)\]\((?P<file>abbildungen/[A-Za-z0-9_.-]+)\)\s*$"
)
FIGURE_CAPTION_LINE_RE = re.compile(
    r"^\*\*Abb\. (?P<ch>[IVX]+|\d+)\.(?P<seq>\d+) · (?P<label>[^\n]+?):\*\* "
    r"\*(?P<caption>[^\n]+)\*\s*$"
)
CODE_SPAN_RE = re.compile(r"`([^`]+)`")
LINK_RE = re.compile(r"\[([^\]]+)\]\(([^)]+)\)")
FN_DEF_RE = re.compile(r"^\[\^(?P<id>[^\]\n]+)\]:\s*(?P<body>.+)$")
FN_REF_RE = re.compile(r"\[\^(?P<id>[^\]\n]+)\](?!:)")


def mm(val: float) -> float:
    return round(val * PT_PER_MM, 4)


def _width_for_height_mm(img_path: Path, height_mm: float) -> float:
    with Image.open(img_path) as im:
        return height_mm * (im.size[0] / im.size[1])


def _figure_size_pt(img_path: Path) -> tuple[float, float]:
    with Image.open(img_path) as im:
        w_px, h_px = im.size
    aspect = w_px / h_px
    w_mm = FIGURE_MAX_W_MM
    h_mm = w_mm / aspect
    if h_mm > FIGURE_MAX_H_MM:
        h_mm = FIGURE_MAX_H_MM
        w_mm = FIGURE_MAX_H_MM * aspect
    return mm(w_mm), mm(h_mm)


def _html_to_md_inline(inner_html: str) -> str:
    txt = re.sub(r"<strong>(.*?)</strong>", r"**\1**", inner_html)
    txt = re.sub(r"<em>(.*?)</em>", r"*\1*", txt)
    txt = re.sub(r"<code>(.*?)</code>", r"`\1`", txt)
    return html.unescape(txt)


def _find_closing_delim(text: str, start: int, delim: str) -> int:
    pos = start
    n = len(text)
    dlen = len(delim)
    while pos < n:
        if text[pos] == "`":
            end_code = text.find("`", pos + 1)
            if end_code != -1:
                pos = end_code + 1
                continue
        if text.startswith(delim, pos):
            if delim == "*" and text.startswith("**", pos):
                pos += 2
                continue
            return pos
        pos += 1
    return -1


def _resolve_char_style(*, bold: bool, italic: bool, code: bool = False,
                        subscript: bool = False, link: bool = False) -> str:
    if subscript:
        return "HB Subscript"
    if code:
        return "HB Code Bold" if bold else "HB Code"
    if link:
        return "HB Link"
    if bold and italic:
        return "HB BoldItalic"
    if bold:
        return "HB Bold"
    if italic:
        return "HB Italic"
    return "[None]"


def _tokenize_inline(
    text: str,
    *,
    bold: bool = False,
    italic: bool = False,
    link_url: str | None = None,
) -> list[tuple[str, str, str | None]]:
    """Parse inline Markdown into (plain_text, char_style, url_or_none) segments."""
    out: list[tuple[str, str, str | None]] = []

    def emit_plain(chunk: str) -> None:
        if not chunk:
            return
        parts = chunk.split("₂")
        base_style = _resolve_char_style(bold=bold, italic=italic, link=bool(link_url))
        for idx, part in enumerate(parts):
            if part:
                out.append((part, base_style, link_url))
            if idx < len(parts) - 1:
                out.append(("2", "HB Subscript", link_url))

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
                code_txt = text[i + 1:end_c].replace("₂", "2")
                if code_txt:
                    out.append((code_txt, _resolve_char_style(bold=bold, italic=False, code=True), link_url))
                i = end_c + 1
                continue
        if ch == "[":
            m_fn = FN_REF_RE.match(text, i)
            if m_fn:
                emit_plain("".join(buf))
                buf.clear()
                out.append(("", f"__FOOTNOTE__:{m_fn.group('id')}", None))
                i = m_fn.end()
                continue
            m_lnk = LINK_RE.match(text, i)
            if m_lnk:
                emit_plain("".join(buf))
                buf.clear()
                out.extend(_tokenize_inline(m_lnk.group(1), bold=bold, italic=italic, link_url=m_lnk.group(2)))
                i = m_lnk.end()
                continue
        if text.startswith("***", i) and i + 3 < n and not text[i + 3].isspace():
            end_bi = _find_closing_delim(text, i + 3, "***")
            if end_bi != -1:
                emit_plain("".join(buf))
                buf.clear()
                out.extend(_tokenize_inline(text[i + 3:end_bi], bold=True, italic=True, link_url=link_url))
                i = end_bi + 3
                continue
        if text.startswith("**", i) and i + 2 < n and not text[i + 2].isspace():
            end_b = _find_closing_delim(text, i + 2, "**")
            if end_b != -1:
                emit_plain("".join(buf))
                buf.clear()
                out.extend(_tokenize_inline(text[i + 2:end_b], bold=True, italic=italic, link_url=link_url))
                i = end_b + 2
                continue
        if ch == "*" and not text.startswith("**", i) and i + 1 < n and not text[i + 1].isspace():
            end_it = _find_closing_delim(text, i + 1, "*")
            if end_it != -1:
                emit_plain("".join(buf))
                buf.clear()
                out.extend(_tokenize_inline(text[i + 1:end_it], bold=bold, italic=True, link_url=link_url))
                i = end_it + 1
                continue
        buf.append(ch)
        i += 1

    emit_plain("".join(buf))
    return out


class _ScriptBuilder:
    def __init__(self) -> None:
        self.steps: list[dict] = []

    def add(self, command: str, params: dict | None = None) -> int:
        idx = len(self.steps)
        self.steps.append({"command": command, "params": params or {}})
        return idx


def _normalize_matrix2_cell(val: str) -> str:
    val = val.strip()
    if "*" in val:
        toks = re.findall(r"\*\*[BIA]\*\*|\*[BIA]\*", val)
        if toks and "".join(toks) == val:
            return " ".join(toks)
    return val


def _strip_md_for_cell(val: str, *, matrix2: bool = False) -> tuple[str, bool, bool]:
    """Return (plain_text, is_all_bold, is_all_italic) for compact matrix cell formatting."""
    s = _normalize_matrix2_cell(val) if matrix2 else val.strip()
    s = s.replace("₂", "2")
    if not s:
        return "", False, False
    has_bold = "**" in s
    plain = re.sub(r"\*+|`", "", s)
    only_italic = (not has_bold) and ("*" in s)
    return plain, has_bold, only_italic


def build_designcraft(
    md_path: Path = DEFAULT_MD,
    out_dc: Path = DEFAULT_DESIGNCRAFT,
    out_pdf: Path = DEFAULT_DC_PDF,
    out_idml: Path | None = DEFAULT_IDML,
    platform_path: Path = DEFAULT_PLATFORM_YAML,
    cli_path: Path = DEFAULT_CLI,
) -> dict:
    if not cli_path.is_file():
        raise FileNotFoundError(f"designcraft-cli not found at {cli_path}")

    md_bytes = md_path.read_bytes()
    hb_sha = hashlib.sha256(md_bytes).hexdigest()
    _raw_lines = md_bytes.decode("utf-8").splitlines()
    fn_defs: dict[str, str] = {}
    lines: list[str] = []
    for _rl in _raw_lines:
        _m_fnd = FN_DEF_RE.match(_rl.strip())
        if _m_fnd:
            fn_defs[_m_fnd.group("id")] = _m_fnd.group("body").strip()
        else:
            lines.append(_rl)
    platform_doc = yaml.safe_load(platform_path.read_text("utf-8"))
    hdr_cfg = platform_doc["handbook_header"]
    cov = hdr_cfg["cover"]
    base_dir = md_path.parent

    sb = _ScriptBuilder()

    # 1. Create A4 single-page document (4 initial pages: 1=Cover, 2=TOC, 3..4=Body start + autoflow)
    sb.add("file.new", {
        "preset": "A4",
        "facingPages": False,
        "pages": 4,
        "title": hdr_cfg["title_de"],
        "margins": {
            "top": mm(MARGIN_TB_MM),
            "bottom": mm(MARGIN_TB_MM),
            "inside": mm(MARGIN_LR_MM),
            "outside": mm(MARGIN_LR_MM),
        },
    })
    sb.add("file.info", {
        "documentTitle": hdr_cfg["title_de"],
        "author": "UCDCAE AI LAB · UNESCO Chair in Digital Culture and Arts in Education (FAU Erlangen-Nürnberg)",
        "description": cov["automated_notice"]["de"],
        "keywords": [
            "ATELIER",
            "Handbuch",
            "SSoT",
            f"cover_media:{len(cov['header_logos']) + 3}",
            f"ssot_sha256:{hb_sha}",
        ],
    })

    # 2. Character styles (100 % #000000 monochrome standard typography per K8)
    sb.add("style.character.create", {"name": "HB Bold", "chars": {"fontFamily": STANDARD_FONT, "fontStyle": "Bold", "fill": "[Black]"}})
    sb.add("style.character.create", {"name": "HB Italic", "chars": {"fontFamily": STANDARD_FONT, "fontStyle": "Italic", "fill": "[Black]"}})
    sb.add("style.character.create", {"name": "HB BoldItalic", "chars": {"fontFamily": STANDARD_FONT, "fontStyle": "Bold Italic", "fill": "[Black]"}})
    sb.add("style.character.create", {"name": "HB Code", "chars": {"fontFamily": MONO_FONT, "fontStyle": "Regular", "size": 8.7, "fill": "[Black]"}})
    sb.add("style.character.create", {"name": "HB Code Bold", "chars": {"fontFamily": MONO_FONT, "fontStyle": "Bold", "size": 8.7, "fill": "[Black]"}})
    sb.add("style.character.create", {"name": "HB Link", "chars": {"underline": True, "fill": "[Black]"}})
    sb.add("style.character.create", {"name": "HB Subscript", "chars": {"position": "subscript", "fill": "[Black]"}})
    sb.add("style.character.create", {"name": "HB Footnote Ref", "chars": {"fontFamily": STANDARD_FONT, "fontStyle": "Regular", "fill": "[Black]"}})

    # 3. Paragraph styles (Knuth-Plass composer + German 2006 hyphenation)
    base_hyph = {
        "hyphenate": True,
        "composer": "paragraph",
        "hyphMinWord": 6,
        "hyphAfterFirst": 3,
        "hyphBeforeLast": 3,
        "hyphLimit": 2,
        "keepLinesTogether": True,
        "keepAllLines": False,
        "keepFirst": 2,
        "keepLast": 2,
    }
    sb.add("style.paragraph.create", {
        "name": "HB Running Header",
        "para": {"align": "left", "hyphenate": False, "tabs": [{"position": CONTENT_W_PT, "align": "right"}]},
        "chars": {"fontFamily": STANDARD_FONT, "fontStyle": "Regular", "size": 6.8, "leading": {"kind": "points", "value": 9.0}, "fill": "[Black]", "language": LANG_DE},
    })
    sb.add("style.paragraph.create", {
        "name": "HB Running Footer",
        "para": {"align": "left", "hyphenate": False, "tabs": [{"position": CONTENT_W_PT, "align": "right"}]},
        "chars": {"fontFamily": STANDARD_FONT, "fontStyle": "Regular", "size": 7.4, "leading": {"kind": "points", "value": 9.5}, "fill": "[Black]", "language": LANG_DE},
    })
    sb.add("style.paragraph.create", {
        "name": "HB Cover Title",
        "para": {"align": "center", "hyphenate": False},
        "chars": {"fontFamily": STANDARD_FONT, "fontStyle": "Bold", "size": 17.5, "leading": {"kind": "points", "value": 21.0}, "fill": "[Black]", "language": LANG_DE},
    })
    sb.add("style.paragraph.create", {
        "name": "HB Cover Version",
        "para": {"align": "left", "spaceAfter": 2.5, "hyphenate": False},
        "chars": {"fontFamily": STANDARD_FONT, "fontStyle": "Regular", "size": 10.0, "leading": {"kind": "points", "value": 13.5}, "fill": "[Black]", "language": LANG_DE},
    })
    sb.add("style.paragraph.create", {
        "name": "HB Cover Funding",
        "para": {"align": "left", "spaceAfter": 2.0, "hyphenate": False},
        "chars": {"fontFamily": STANDARD_FONT, "fontStyle": "Regular", "size": 8.2, "leading": {"kind": "points", "value": 11.2}, "fill": "[Black]", "language": LANG_DE},
    })
    sb.add("style.paragraph.create", {
        "name": "HB TOC Title",
        "para": {"align": "left", "spaceAfter": 5.5, "hyphenate": False, "keepWithNext": 1},
        "chars": {"fontFamily": STANDARD_FONT, "fontStyle": "Bold", "size": 13.5, "leading": {"kind": "points", "value": 16.5}, "fill": "[Black]", "language": LANG_DE},
    })
    sb.add("style.paragraph.create", {
        "name": "HB TOC 1",
        "para": {"align": "left", "spaceBefore": 1.8, "spaceAfter": 0.3, "hyphenate": False, "tabs": [{"position": CONTENT_W_PT, "align": "right", "leader": "."}]},
        "chars": {"fontFamily": STANDARD_FONT, "fontStyle": "Bold", "size": 8.4, "leading": {"kind": "points", "value": 10.2}, "fill": "[Black]", "language": LANG_DE},
    })
    sb.add("style.paragraph.create", {
        "name": "HB TOC 2",
        "para": {"align": "left", "leftIndent": mm(5.5), "spaceBefore": 0.0, "spaceAfter": 0.15, "hyphenate": False, "tabs": [{"position": CONTENT_W_PT, "align": "right", "leader": "."}]},
        "chars": {"fontFamily": STANDARD_FONT, "fontStyle": "Regular", "size": 7.9, "leading": {"kind": "points", "value": 9.6}, "fill": "[Black]", "language": LANG_DE},
    })
    sb.add("style.paragraph.create", {
        "name": "HB H1 First",
        "para": {
            "align": "left", "spaceBefore": 0.0, "spaceAfter": 7.0, "hyphenate": False, "keepWithNext": 1,
            "ruleBelow": {"on": True, "weight": 0.6, "color": "[Black]", "tint": 1.0, "columnWidth": True, "offset": 3.5, "leftIndent": 0.0, "rightIndent": 0.0},
        },
        "chars": {"fontFamily": STANDARD_FONT, "fontStyle": "Bold", "size": 15.0, "leading": {"kind": "points", "value": 18.5}, "fill": "[Black]", "language": LANG_DE},
    })
    sb.add("style.paragraph.create", {
        "name": "HB H1",
        "basedOn": "HB H1 First",
        "para": {"startParagraph": "nextPage"},
    })
    sb.add("style.paragraph.create", {
        "name": "HB H2",
        "para": {"align": "left", "spaceBefore": 12.0, "spaceAfter": 4.0, "hyphenate": False, "keepWithNext": 1},
        "chars": {"fontFamily": STANDARD_FONT, "fontStyle": "Bold", "size": 12.0, "leading": {"kind": "points", "value": 15.2}, "fill": "[Black]", "language": LANG_DE},
    })
    sb.add("style.paragraph.create", {
        "name": "HB H2 Break",
        "basedOn": "HB H2",
        "para": {"startParagraph": "nextPage", "spaceBefore": 0.0, "spaceAfter": 4.0, "keepWithNext": 1},
    })
    sb.add("style.paragraph.create", {
        "name": "HB H3",
        "para": {"align": "left", "spaceBefore": 8.5, "spaceAfter": 3.0, "hyphenate": False, "keepWithNext": 1},
        "chars": {"fontFamily": STANDARD_FONT, "fontStyle": "Bold", "size": 10.4, "leading": {"kind": "points", "value": 13.4}, "fill": "[Black]", "language": LANG_DE},
    })
    sb.add("style.paragraph.create", {
        "name": "HB Body",
        "para": {**base_hyph, "align": "leftJustified", "spaceBefore": 0.0, "spaceAfter": 5.2},
        "chars": {"fontFamily": STANDARD_FONT, "fontStyle": "Regular", "size": 9.8, "leading": {"kind": "points", "value": 13.4}, "fill": "[Black]", "language": LANG_DE},
    })
    sb.add("style.paragraph.create", {
        "name": "HB Body Keep",
        "basedOn": "HB Body",
        "para": {"keepWithNext": 1},
    })
    sb.add("style.paragraph.create", {
        "name": "HB Footnote",
        "para": {
            **base_hyph, "align": "leftJustified", "spaceBefore": 0.0, "spaceAfter": 2.4,
            "leftIndent": mm(4.0), "firstLineIndent": -mm(4.0),
            "tabs": [{"position": mm(4.0), "align": "left"}],
        },
        "chars": {"fontFamily": STANDARD_FONT, "fontStyle": "Regular", "size": 8.0, "leading": {"kind": "points", "value": 10.6}, "fill": "[Black]", "language": LANG_DE},
    })
    sb.add("footnote.options", {
        "style": "arabic",
        "startAt": 1,
        "restart": "never",
        "suffix": ".",
        "affixIn": "text",
        "separator": "\t",
        "refPosition": "superscript",
        "refCharStyle": "HB Footnote Ref",
        "paraStyle": "HB Footnote",
        "spaceBefore": 6.0,
        "spaceBetween": 2.0,
        "rule": {"on": True, "weight": 0.4, "color": "[Black]", "tint": 1.0, "width": mm(45.0), "offset": 3.0, "leftIndent": 0.0},
    })
    sb.add("style.paragraph.create", {
        "name": "HB Vorspann Meta",
        "para": {**base_hyph, "align": "leftJustified", "spaceBefore": 0.0, "spaceAfter": 4.5},
        "chars": {"fontFamily": STANDARD_FONT, "fontStyle": "Regular", "size": 8.9, "leading": {"kind": "points", "value": 12.2}, "fill": "[Black]", "language": LANG_DE},
    })
    sb.add("style.paragraph.create", {
        "name": "HB Bullet",
        "para": {
            **base_hyph, "align": "leftJustified", "spaceBefore": 0.0, "spaceAfter": 3.2,
            "listType": "bullets", "bulletChar": "•", "leftIndent": mm(5.2), "firstLineIndent": -mm(5.2), "listTab": mm(5.2),
        },
        "chars": {"fontFamily": STANDARD_FONT, "fontStyle": "Regular", "size": 9.7, "leading": {"kind": "points", "value": 13.0}, "fill": "[Black]", "language": LANG_DE},
    })
    sb.add("style.paragraph.create", {
        "name": "HB Bullet Keep",
        "basedOn": "HB Bullet",
        "para": {"keepWithNext": 1},
    })
    sb.add("style.paragraph.create", {
        "name": "HB SubBullet",
        "para": {
            **base_hyph, "align": "leftJustified", "spaceBefore": 0.0, "spaceAfter": 2.6,
            "listType": "bullets", "bulletChar": "◦", "leftIndent": mm(10.0), "firstLineIndent": -mm(4.8), "listTab": mm(10.0),
        },
        "chars": {"fontFamily": STANDARD_FONT, "fontStyle": "Regular", "size": 9.4, "leading": {"kind": "points", "value": 12.6}, "fill": "[Black]", "language": LANG_DE},
    })
    sb.add("style.paragraph.create", {
        "name": "HB List Manual",
        "para": {
            **base_hyph, "align": "leftJustified", "spaceBefore": 0.0, "spaceAfter": 3.2,
            "leftIndent": mm(5.2), "firstLineIndent": -mm(5.2), "tabs": [{"position": mm(5.2), "align": "left"}],
        },
        "chars": {"fontFamily": STANDARD_FONT, "fontStyle": "Regular", "size": 9.7, "leading": {"kind": "points", "value": 13.0}, "fill": "[Black]", "language": LANG_DE},
    })
    sb.add("style.paragraph.create", {
        "name": "HB SubList Manual",
        "para": {
            **base_hyph, "align": "leftJustified", "spaceBefore": 0.0, "spaceAfter": 2.6,
            "leftIndent": mm(10.0), "firstLineIndent": -mm(4.8), "tabs": [{"position": mm(10.0), "align": "left"}],
        },
        "chars": {"fontFamily": STANDARD_FONT, "fontStyle": "Regular", "size": 9.4, "leading": {"kind": "points", "value": 12.6}, "fill": "[Black]", "language": LANG_DE},
    })
    sb.add("style.paragraph.create", {
        "name": "HB Indented",
        "para": {**base_hyph, "align": "leftJustified", "leftIndent": mm(5.2), "spaceBefore": 0.0, "spaceAfter": 3.6},
        "chars": {"fontFamily": STANDARD_FONT, "fontStyle": "Regular", "size": 9.4, "leading": {"kind": "points", "value": 12.6}, "fill": "[Black]", "language": LANG_DE},
    })
    sb.add("style.paragraph.create", {
        "name": "HB AILit Box",
        "para": {
            **base_hyph, "align": "leftJustified", "leftIndent": mm(4.0), "rightIndent": mm(4.0),
            "spaceBefore": 7.5, "spaceAfter": 9.0, "keepAllLines": True,
            "borderOn": True, "borderColor": "[Black]", "borderWidth": "column",
            "borderWeights": [0.5, 0.5, 0.5, 0.5],
            "borderOffsets": [5.5, 0.0, 5.5, 0.0],
        },
        "chars": {"fontFamily": STANDARD_FONT, "fontStyle": "Regular", "size": 8.8, "leading": {"kind": "points", "value": 12.0}, "fill": "[Black]", "language": LANG_DE},
    })
    sb.add("style.paragraph.create", {
        "name": "HB FigAnchor",
        "para": {"align": "center", "spaceBefore": 6.5, "spaceAfter": 2.0, "hyphenate": False, "keepWithNext": 1},
        "chars": {"fontFamily": STANDARD_FONT, "fontStyle": "Regular", "size": 4.0, "leading": {"kind": "auto"}, "fill": "[Black]"},
    })
    sb.add("style.paragraph.create", {
        "name": "HB Caption",
        "para": {**base_hyph, "align": "left", "spaceBefore": 1.5, "spaceAfter": 8.5, "keepLinesTogether": True, "keepAllLines": True},
        "chars": {"fontFamily": STANDARD_FONT, "fontStyle": "Italic", "size": 8.6, "leading": {"kind": "points", "value": 11.4}, "fill": "[Black]", "language": LANG_DE},
    })
    # Table paragraph & cell styles
    sb.add("style.paragraph.create", {
        "name": "HB M1 Header",
        "para": {"align": "left", "hyphenate": False},
        "chars": {"fontFamily": STANDARD_FONT, "fontStyle": "Bold", "size": 7.9, "leading": {"kind": "points", "value": 9.8}, "fill": "[Black]", "language": LANG_DE},
    })
    sb.add("style.paragraph.create", {
        "name": "HB M1 Header Num",
        "basedOn": "HB M1 Header",
        "para": {"align": "right"},
    })
    sb.add("style.paragraph.create", {
        "name": "HB M1 Cell",
        "para": {"align": "left", "hyphenate": True, "composer": "paragraph"},
        "chars": {"fontFamily": STANDARD_FONT, "fontStyle": "Regular", "size": 7.8, "leading": {"kind": "points", "value": 9.8}, "fill": "[Black]", "language": LANG_DE},
    })
    sb.add("style.paragraph.create", {
        "name": "HB M1 Cell Bold",
        "basedOn": "HB M1 Cell",
        "chars": {"fontStyle": "Bold"},
    })
    sb.add("style.paragraph.create", {
        "name": "HB M1 Cell Num",
        "basedOn": "HB M1 Cell",
        "para": {"align": "right", "hyphenate": False},
    })
    sb.add("style.paragraph.create", {
        "name": "HB M1 Cell Num Bold",
        "basedOn": "HB M1 Cell Num",
        "chars": {"fontStyle": "Bold"},
    })
    sb.add("style.paragraph.create", {
        "name": "HB M2 Header Left",
        "para": {"align": "left", "hyphenate": False},
        "chars": {"fontFamily": STANDARD_FONT, "fontStyle": "Bold", "size": 6.8, "leading": {"kind": "points", "value": 8.2}, "fill": "[Black]", "language": LANG_DE},
    })
    sb.add("style.paragraph.create", {
        "name": "HB M2 Header Center",
        "basedOn": "HB M2 Header Left",
        "para": {"align": "center"},
    })
    sb.add("style.paragraph.create", {
        "name": "HB M2 Cell Left",
        "para": {"align": "left", "hyphenate": False},
        "chars": {"fontFamily": STANDARD_FONT, "fontStyle": "Regular", "size": 6.7, "leading": {"kind": "points", "value": 8.2}, "fill": "[Black]", "language": LANG_DE},
    })
    sb.add("style.paragraph.create", {
        "name": "HB M2 Cell Left Bold",
        "basedOn": "HB M2 Cell Left",
        "chars": {"fontStyle": "Bold"},
    })
    sb.add("style.paragraph.create", {
        "name": "HB M2 Cell Center",
        "para": {"align": "center", "hyphenate": False},
        "chars": {"fontFamily": STANDARD_FONT, "fontStyle": "Regular", "size": 6.4, "leading": {"kind": "points", "value": 8.0}, "fill": "[Black]"},
    })
    sb.add("style.paragraph.create", {
        "name": "HB M2 Cell Center Bold",
        "basedOn": "HB M2 Cell Center",
        "chars": {"fontStyle": "Bold"},
    })
    sb.add("style.paragraph.create", {
        "name": "HB M2 Cell Center Italic",
        "basedOn": "HB M2 Cell Center",
        "chars": {"fontStyle": "Italic"},
    })

    # Reusable Cell Styles for Matrices A.1 and A.2
    for cs_name, p_st, ins, sw in [
        ("CS M1 Hdr L", "HB M1 Header", [3.2, 3.5, 3.2, 3.5], 0.5),
        ("CS M1 Hdr R", "HB M1 Header Num", [3.2, 3.5, 3.2, 3.5], 0.5),
        ("CS M1 Body L", "HB M1 Cell", [2.6, 3.5, 2.6, 3.5], 0.35),
        ("CS M1 Body L Bold", "HB M1 Cell Bold", [2.6, 3.5, 2.6, 3.5], 0.35),
        ("CS M1 Body R", "HB M1 Cell Num", [2.6, 3.5, 2.6, 3.5], 0.35),
        ("CS M1 Body R Bold", "HB M1 Cell Num Bold", [2.6, 3.5, 2.6, 3.5], 0.35),
        ("CS M2 Hdr L", "HB M2 Header Left", [2.2, 2.5, 2.2, 2.5], 0.5),
        ("CS M2 Hdr C", "HB M2 Header Center", [2.2, 0.8, 2.2, 0.8], 0.5),
        ("CS M2 Body L", "HB M2 Cell Left", [1.8, 2.5, 1.8, 2.5], 0.3),
        ("CS M2 Body L Bold", "HB M2 Cell Left Bold", [1.8, 2.5, 1.8, 2.5], 0.3),
        ("CS M2 Body C", "HB M2 Cell Center", [1.8, 0.6, 1.8, 0.6], 0.3),
        ("CS M2 Body C Bold", "HB M2 Cell Center Bold", [1.8, 0.6, 1.8, 0.6], 0.3),
        ("CS M2 Body C Italic", "HB M2 Cell Center Italic", [1.8, 0.6, 1.8, 0.6], 0.3),
    ]:
        sb.add("style.cell.create", {
            "name": cs_name,
            "insets": ins,
            "vj": "center",
            "paragraphStyle": p_st,
            "stroke": {"weight": sw, "color": "[Black]", "tint": 1.0},
        })

    # 4. Configure Parent Pages: A-Parent (Header + Footer for Body 3+) and B-Parent (Footer only for TOC Page 2)
    sb.add("frame.create", {"spread": {"kind": "parent", "index": 0}, "rect": [mm(18.0), mm(10.0), mm(192.0), mm(16.0)], "content": "text", "caret": True})
    sb.add("style.paragraph.apply", {"name": "HB Running Header"})
    sb.add("text.insert", {"text": f"{hdr_cfg['running_header_left_de']}\t{hdr_cfg['running_header_right_de']}", "raw": True})

    sb.add("frame.create", {"spread": {"kind": "parent", "index": 0}, "rect": [mm(18.0), mm(281.5), mm(192.0), mm(288.5)], "content": "text", "caret": True})
    sb.add("style.paragraph.apply", {"name": "HB Running Footer"})
    sb.add("text.insert", {"text": f"{hdr_cfg['running_footer_left_de']}\tSeite \ue000", "raw": True})

    sb.add("layout.parents.new", {"prefix": "B", "name": "TOC-Parent"})
    sb.add("frame.create", {"spread": {"kind": "parent", "index": 1}, "rect": [mm(18.0), mm(281.5), mm(192.0), mm(288.5)], "content": "text", "caret": True})
    sb.add("style.paragraph.apply", {"name": "HB Running Footer"})
    sb.add("text.insert", {"text": f"{hdr_cfg['running_footer_left_de']}\tSeite \ue000", "raw": True})

    sb.add("layout.pages.applyParent", {"pages": [0], "parent": None})
    sb.add("layout.pages.applyParent", {"pages": [1], "parent": "B-TOC-Parent"})

    # 5. Render Blatt 1 (Deckblatt) on spread 0 with 6 embedded graphics and exact cover text frames
    logos_by_id = {lg["id"]: lg for lg in cov["header_logos"]}
    fau_lg = logos_by_id["fau"]
    ai_lg = logos_by_id["ai4artsed"]
    un_lg = logos_by_id["unesco_chair"]

    fau_p = base_dir / fau_lg["file"]
    ai_p = base_dir / ai_lg["file"]
    un_p = base_dir / un_lg["file"]
    lab_p = base_dir / cov["lab_banner_image"]
    hero_p = base_dir / cov["hero_block_image"]
    bmbf_p = base_dir / cov["funding_logo"]["file"]

    fau_w = _width_for_height_mm(fau_p, float(fau_lg["height_mm"]))
    ai_w = _width_for_height_mm(ai_p, float(ai_lg["height_mm"]))
    un_w = _width_for_height_mm(un_p, float(un_lg["height_mm"]))
    lab_w = _width_for_height_mm(lab_p, float(cov["lab_banner_height_mm"]))
    hero_w = float(cov["hero_block_width_mm"])
    bmbf_w = _width_for_height_mm(bmbf_p, float(cov["funding_logo"]["height_mm"]))

    cover_placements = [
        (fau_p, 18.0, 14.5, fau_w),
        (ai_p, (PAGE_W_MM - ai_w) / 2.0, 15.2, ai_w),
        (un_p, 192.0 - un_w, 15.4, un_w),
        (lab_p, (PAGE_W_MM - lab_w) / 2.0, 59.8, lab_w),
        (hero_p, 18.0, 69.5, hero_w),
        (bmbf_p, 192.0 - bmbf_w, 259.0, bmbf_w),
    ]
    for c_path, cx_mm, cy_mm, cw_mm in cover_placements:
        s_idx = sb.add("file.place", {"path": str(c_path), "spread": 0, "x": mm(cx_mm), "y": mm(cy_mm), "width": mm(cw_mm)})
        sb.add("links.embed", {"asset": f"${s_idx}.asset"})

    # Cover title frame
    sb.add("frame.create", {"spread": 0, "rect": [mm(18.0), mm(148.5), mm(192.0), mm(164.0)], "content": "text", "caret": True})
    sb.add("style.paragraph.apply", {"name": "HB Cover Title"})
    sb.add("text.insert", {"text": cov["doc_title_de"], "raw": True})

    # Cover version & automated notice frame
    sb.add("frame.create", {"spread": 0, "rect": [mm(18.0), mm(224.0), mm(192.0), mm(244.0)], "content": "text", "caret": True})
    sb.add("style.paragraph.apply", {"name": "HB Cover Version"})
    sb.add("text.insert", {"text": f"{cov['version_line_de']}\n{cov['automated_notice']['de']}", "raw": True})

    # Cover funding & contact 3-line frame
    cover_footer_txt = "\n".join([
        f"{cov['funding_line_de']} {cov['grant_id']}".strip(),
        cov["contact_line_de"],
        cov["contact_email"],
    ])
    sb.add("frame.create", {"spread": 0, "rect": [mm(18.0), mm(259.5), mm(192.0 - bmbf_w - 4.0), mm(283.0)], "content": "text", "caret": True})
    sb.add("style.paragraph.apply", {"name": "HB Cover Funding"})
    sb.add("text.insert", {"text": cover_footer_txt, "raw": True})

    # 6. Build threaded body story starting on Blatt 3 (spread 2)
    body_rect = [mm(18.0), mm(20.0), mm(192.0), mm(277.0)]
    body_frame_step = sb.add("frame.create", {"spread": 2, "rect": body_rect, "content": "text", "caret": True})
    story_ref = f"${body_frame_step}.story"
    frame_ref = f"${body_frame_step}.id"
    cur_byte = 0

    def emit_paragraph(para_style: str, segments: list[tuple[str, str, str | None]]) -> None:
        nonlocal cur_byte
        has_fn = any(seg[1].startswith("__FOOTNOTE__:") for seg in segments)
        sb.add("text.select", {"story": story_ref, "anchor": cur_byte, "focus": cur_byte})
        sb.add("style.paragraph.apply", {"name": para_style, "clearOverrides": True})
        para_start = cur_byte
        if not has_fn:
            full_txt = "".join(seg[0] for seg in segments)
            ins_txt = full_txt + "\n"
            sb.add("text.insert", {"text": ins_txt, "raw": True})
            rel_pos = 0
            for seg_txt, c_style, url in segments:
                b_len = len(seg_txt.encode("utf-8"))
                if b_len > 0 and (c_style != "[None]" or url):
                    sb.add("text.select", {"story": story_ref, "anchor": para_start + rel_pos, "focus": para_start + rel_pos + b_len})
                    if c_style != "[None]":
                        sb.add("style.character.apply", {"name": c_style})
                    if url:
                        sb.add("hyperlink.create", {"url": url})
                rel_pos += b_len
            cur_byte += len(ins_txt.encode("utf-8"))
            return

        chunk_buf: list[str] = []
        for seg_txt, c_style, _url in segments:
            if c_style.startswith("__FOOTNOTE__:"):
                if chunk_buf:
                    c_str = "".join(chunk_buf)
                    sb.add("text.select", {"story": story_ref, "anchor": cur_byte, "focus": cur_byte})
                    sb.add("text.insert", {"text": c_str, "raw": True})
                    cur_byte += len(c_str.encode("utf-8"))
                    chunk_buf.clear()
                fid = c_style.split(":", 1)[1]
                if fid not in fn_defs:
                    raise ValueError(f"Undefined DesignCraft footnote [^{fid}]")
                plain_fn = re.sub(r"\*+([^*]+)\*+", r"\1", fn_defs[fid])
                plain_fn = re.sub(r"`([^`]+)`", r"\1", plain_fn)
                sb.add("text.select", {"story": story_ref, "anchor": cur_byte, "focus": cur_byte})
                sb.add("footnote.insert", {"text": plain_fn})
                sb.add("footnote.goToReference", {})
                cur_byte += 3  # \uE00A footnote reference marker = 3 UTF-8 bytes
            elif seg_txt:
                chunk_buf.append(seg_txt)
        tail_str = "".join(chunk_buf) + "\n"
        sb.add("text.select", {"story": story_ref, "anchor": cur_byte, "focus": cur_byte})
        sb.add("text.insert", {"text": tail_str, "raw": True})
        cur_byte += len(tail_str.encode("utf-8"))

        rel_pos = 0
        for seg_txt, c_style, url in segments:
            if c_style.startswith("__FOOTNOTE__:"):
                rel_pos += 3
                continue
            b_len = len(seg_txt.encode("utf-8"))
            if b_len > 0 and (c_style != "[None]" or url):
                sb.add("text.select", {"story": story_ref, "anchor": para_start + rel_pos, "focus": para_start + rel_pos + b_len})
                if c_style != "[None]":
                    sb.add("style.character.apply", {"name": c_style})
                if url:
                    sb.add("hyperlink.create", {"url": url})
            rel_pos += b_len

    def emit_figure(img_path: Path, m_cap: re.Match) -> None:
        nonlocal cur_byte
        w_pt, _h_pt = _figure_size_pt(img_path)
        sb.add("text.select", {"story": story_ref, "anchor": cur_byte, "focus": cur_byte})
        sb.add("style.paragraph.apply", {"name": "HB FigAnchor", "clearOverrides": True})
        pl_step = sb.add("file.place", {"path": str(img_path), "spread": 2, "x": mm(18.0), "y": mm(20.0), "width": w_pt})
        sb.add("links.embed", {"asset": f"${pl_step}.asset"})
        sb.add("anchored.insert", {
            "ids": [f"${pl_step}.id"],
            "story": story_ref,
            "pos": cur_byte,
            "position": "aboveLine",
            "align": "center",
            "spaceBefore": 4.0,
            "spaceAfter": 2.0,
        })
        cur_byte += 3  # \uE00E anchored object marker = 3 UTF-8 bytes
        sb.add("text.select", {"story": story_ref, "anchor": cur_byte, "focus": cur_byte})
        sb.add("text.insert", {"text": "\n", "raw": True})
        cur_byte += 1

        cap_segments: list[tuple[str, str, str | None]] = [
            (f"Abb. {m_cap.group('ch')}.{m_cap.group('seq')} · ", "HB Bold", None)
        ]
        label = m_cap.group("label")
        pos = 0
        for m_code in CODE_SPAN_RE.finditer(label):
            if m_code.start() > pos:
                cap_segments.append((label[pos:m_code.start()], "HB Bold", None))
            cap_segments.append((m_code.group(1), "HB Code Bold", None))
            pos = m_code.end()
        if pos < len(label):
            cap_segments.append((label[pos:], "HB Bold", None))
        cap_segments.append((": ", "HB Bold", None))
        cap_segments.extend(_tokenize_inline(m_cap.group("caption"), italic=True))
        emit_paragraph("HB Caption", cap_segments)

    def emit_table(tbl_lines: list[str]) -> None:
        nonlocal cur_byte
        rows_raw: list[list[str]] = []
        for idx, r_ln in enumerate(tbl_lines):
            cells = [c.strip() for c in r_ln.strip().strip("|").split("|")]
            if idx == 1 and all(re.match(r"^:?-{2,}:?$", c) for c in cells):
                continue
            rows_raw.append(cells)
        if not rows_raw:
            return
        nrows = len(rows_raw)
        ncols = len(rows_raw[0])
        is_m1 = (ncols == 6)
        vec_pdf = base_dir / ("anhang_matrix_1.pdf" if is_m1 else "anhang_matrix_2.pdf")
        if vec_pdf.is_file():
            sb.add("text.select", {"story": story_ref, "anchor": cur_byte, "focus": cur_byte})
            sb.add("style.paragraph.apply", {"name": "HB FigAnchor", "clearOverrides": True})
            pl_step = sb.add("file.place", {
                "path": str(vec_pdf),
                "pdfPage": 1,
                "pdfCrop": "media",
                "spread": 2,
                "x": mm(18.0),
                "y": mm(20.0),
                "width": CONTENT_W_PT,
            })
            sb.add("links.embed", {"asset": f"${pl_step}.asset"})
            sb.add("anchored.insert", {
                "ids": [f"${pl_step}.id"],
                "story": story_ref,
                "pos": cur_byte,
                "position": "aboveLine",
                "align": "center",
                "spaceBefore": 2.0,
                "spaceAfter": 4.0,
            })
            cur_byte += 3  # \uE00E anchored object marker = 3 UTF-8 bytes
            sb.add("text.select", {"story": story_ref, "anchor": cur_byte, "focus": cur_byte})
            sb.add("text.insert", {"text": "\n", "raw": True})
            cur_byte += 1
            return

        parsed_rows: list[list[tuple[str, bool, bool]]] = []
        tsv_lines: list[str] = []
        for r_i, cells in enumerate(rows_raw):
            prow = []
            trow = []
            for c_i in range(ncols):
                raw_v = cells[c_i] if c_i < len(cells) else ""
                plain_v, is_b, is_it = _strip_md_for_cell(raw_v, matrix2=not is_m1)
                prow.append((plain_v, is_b, is_it))
                trow.append(plain_v)
            parsed_rows.append(prow)
            tsv_lines.append("\t".join(trow))

        sb.add("text.select", {"story": story_ref, "anchor": cur_byte, "focus": cur_byte})
        sb.add("style.paragraph.apply", {"name": "HB Body", "clearOverrides": True})
        tsv_blob = "\n".join(tsv_lines)
        t_start = cur_byte
        sb.add("text.insert", {"text": tsv_blob, "raw": True})
        t_end = t_start + len(tsv_blob.encode("utf-8"))
        sb.add("text.select", {"story": story_ref, "anchor": t_start, "focus": t_end})
        conv_step = sb.add("table.convertFromText", {"width": CONTENT_W_PT})
        tbl_ref = f"${conv_step}.table"

        sb.add("table.options", {
            "story": story_ref,
            "table": tbl_ref,
            "headerRows": 1,
            "repeatHeader": True,
            "spaceBefore": 5.0,
            "spaceAfter": 7.0,
            "border": {"weight": 0.6, "color": "[Black]", "tint": 1.0},
        })

        if is_m1:
            col_w_mm = [22.0, 92.0, 15.0, 15.0, 14.0, 16.0]
            for c_i, w_m in enumerate(col_w_mm):
                sb.add("table.setColumnWidth", {"story": story_ref, "table": tbl_ref, "col": c_i, "width": mm(w_m)})
            sb.add("style.cell.apply", {"name": "CS M1 Hdr L", "story": story_ref, "table": tbl_ref, "rows": [0, 0], "cols": [0, 1]})
            sb.add("style.cell.apply", {"name": "CS M1 Hdr R", "story": story_ref, "table": tbl_ref, "rows": [0, 0], "cols": [2, 5]})
            sb.add("style.cell.apply", {"name": "CS M1 Body L", "story": story_ref, "table": tbl_ref, "rows": [1, nrows - 1], "cols": [0, 1]})
            sb.add("style.cell.apply", {"name": "CS M1 Body R", "story": story_ref, "table": tbl_ref, "rows": [1, nrows - 1], "cols": [2, 5]})
            for r_i in range(1, nrows):
                first_txt = parsed_rows[r_i][0][0]
                row_bold = first_txt in ("Engage", "Create", "Manage", "Shape", "Summe") or parsed_rows[r_i][0][1]
                if row_bold:
                    sb.add("style.cell.apply", {"name": "CS M1 Body L Bold", "story": story_ref, "table": tbl_ref, "rows": [r_i, r_i], "cols": [0, 1]})
                    sb.add("style.cell.apply", {"name": "CS M1 Body R Bold", "story": story_ref, "table": tbl_ref, "rows": [r_i, r_i], "cols": [2, 5]})
        else:
            col0_mm = 37.5
            col_last_mm = 10.5
            mid_cols = max(ncols - 2, 1)
            mid_w_mm = (CONTENT_W_MM - col0_mm - col_last_mm) / mid_cols
            sb.add("table.setColumnWidth", {"story": story_ref, "table": tbl_ref, "col": 0, "width": mm(col0_mm)})
            for c_i in range(1, ncols - 1):
                sb.add("table.setColumnWidth", {"story": story_ref, "table": tbl_ref, "col": c_i, "width": mm(mid_w_mm)})
            sb.add("table.setColumnWidth", {"story": story_ref, "table": tbl_ref, "col": ncols - 1, "width": mm(col_last_mm)})

            sb.add("style.cell.apply", {"name": "CS M2 Hdr L", "story": story_ref, "table": tbl_ref, "rows": [0, 0], "cols": [0, 0]})
            sb.add("style.cell.apply", {"name": "CS M2 Hdr C", "story": story_ref, "table": tbl_ref, "rows": [0, 0], "cols": [1, ncols - 1]})
            sb.add("style.cell.apply", {"name": "CS M2 Body L", "story": story_ref, "table": tbl_ref, "rows": [1, nrows - 1], "cols": [0, 0]})
            sb.add("style.cell.apply", {"name": "CS M2 Body C", "story": story_ref, "table": tbl_ref, "rows": [1, nrows - 1], "cols": [1, ncols - 1]})
            for r_i in range(1, nrows):
                for c_i in range(ncols):
                    _ptxt, is_b, is_it = parsed_rows[r_i][c_i]
                    if c_i == 0 and is_b:
                        sb.add("style.cell.apply", {"name": "CS M2 Body L Bold", "story": story_ref, "table": tbl_ref, "row": r_i, "col": c_i})
                    elif c_i > 0 and is_b:
                        sb.add("style.cell.apply", {"name": "CS M2 Body C Bold", "story": story_ref, "table": tbl_ref, "row": r_i, "col": c_i})
                    elif c_i > 0 and is_it:
                        sb.add("style.cell.apply", {"name": "CS M2 Body C Italic", "story": story_ref, "table": tbl_ref, "row": r_i, "col": c_i})

        cur_byte = t_start + 3  # \uE009 table marker = 3 UTF-8 bytes
        sb.add("text.select", {"story": story_ref, "anchor": cur_byte, "focus": cur_byte})
        sb.add("text.insert", {"text": "\n", "raw": True})
        cur_byte += 1

    # 7. Parse HANDBUCH.md into DesignCraft story commands
    h1_count = 0
    fig_count = 0
    ailit_count = 0
    i = 0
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
        if stripped.startswith("<!--") and stripped != AILIT_BOX_OPEN:
            i += 1
            continue
        if stripped == AILIT_BOX_OPEN:
            if i + 2 >= n or not lines[i + 1].startswith("> ") or lines[i + 2].strip() != AILIT_BOX_CLOSE:
                raise ValueError(f"{md_path.name}:{i + 1}: malformed AI-Literacy box")
            emit_paragraph("HB AILit Box", _tokenize_inline(lines[i + 1][2:].strip()))
            ailit_count += 1
            i += 3
            continue
        if ln.startswith("## "):
            h1_count += 1
            st_name = "HB H1 First" if h1_count == 1 else "HB H1"
            emit_paragraph(st_name, _tokenize_inline(ln[3:].strip(), bold=True))
            i += 1
            continue
        if ln.startswith("### "):
            h2_txt = ln[4:].strip()
            h2_style = "HB H2 Break" if h2_txt.startswith("A.2 ") else "HB H2"
            emit_paragraph(h2_style, _tokenize_inline(h2_txt, bold=True))
            i += 1
            continue
        if ln.startswith("#### "):
            emit_paragraph("HB H3", _tokenize_inline(ln[5:].strip(), bold=True))
            i += 1
            continue
        m_img = FIGURE_IMG_LINE_RE.match(stripped)
        if m_img:
            m_cap = None
            if i + 2 < n and not lines[i + 1].strip():
                m_cap = FIGURE_CAPTION_LINE_RE.match(lines[i + 2].strip())
            if m_cap is None:
                raise ValueError(f"{md_path.name}:{i + 1}: figure without caption: {stripped}")
            emit_figure(base_dir / m_img.group("file"), m_cap)
            fig_count += 1
            i += 3
            continue
        if ln.startswith("|"):
            tbl_lines = []
            while i < n and lines[i].startswith("|"):
                tbl_lines.append(lines[i])
                i += 1
            emit_table(tbl_lines)
            continue
        if ln.startswith("- "):
            st_b = "HB Bullet Keep" if ln.startswith("- **Unterrichtsbeispiel ·") else "HB Bullet"
            emit_paragraph(st_b, _tokenize_inline(ln[2:].strip()))
            i += 1
            continue
        m_num = re.match(r"^(\d+)\.\s+(.*)$", ln)
        if m_num:
            segs = [(f"{m_num.group(1)}.\t", "HB Bold", None)] + _tokenize_inline(m_num.group(2).strip())
            emit_paragraph("HB List Manual", segs)
            i += 1
            continue
        if ln.startswith("  - "):
            emit_paragraph("HB SubBullet", _tokenize_inline(ln[4:].strip()))
            i += 1
            continue
        m_subnum = re.match(r"^  (\d+)\.\s+(.*)$", ln)
        if m_subnum:
            segs = [(f"{m_subnum.group(1)}.\t", "HB Bold", None)] + _tokenize_inline(m_subnum.group(2).strip())
            emit_paragraph("HB SubList Manual", segs)
            i += 1
            continue
        if ln.startswith("  "):
            emit_paragraph("HB Indented", _tokenize_inline(ln.strip()))
            i += 1
            continue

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
        st_body = "HB Body Keep" if stripped.startswith("*Rahmen:") else "HB Body"
        emit_paragraph(st_body, _tokenize_inline(" ".join(para_parts)))

    if ailit_count != AILIT_BOX_COUNT:
        raise ValueError(f"Expected {AILIT_BOX_COUNT} AI-Literacy boxes, rendered {ailit_count}")

    # 8. Thread autoflow from page 3 (spread 2) -> page 4 (spread 3) and add pages automatically until 0 overset!
    thread_step = sb.add("text.thread", {
        "from": frame_ref,
        "spread": 3,
        "rect": body_rect,
        "autoflow": True,
    })

    # 9. Generate live Table of Contents on Blatt 2 (page=2) + clickable PDF Bookmarks!
    toc_step = sb.add("toc.generate", {
        "entries": [
            {"style": "HB H1 First", "level": 1, "entryStyle": "HB TOC 1", "pageNumber": "after", "separator": "\t"},
            {"style": "HB H1", "level": 1, "entryStyle": "HB TOC 1", "pageNumber": "after", "separator": "\t"},
            {"style": "HB H2", "level": 2, "entryStyle": "HB TOC 2", "pageNumber": "after", "separator": "\t"},
            {"style": "HB H2 Break", "level": 2, "entryStyle": "HB TOC 2", "pageNumber": "after", "separator": "\t"},
        ],
        "title": "Inhaltsverzeichnis",
        "titleStyle": "HB TOC Title",
        "pageNumbers": True,
        "createBookmarks": True,
        "replace": False,
        "page": 2,
        "rect": [mm(18.0), mm(17.0), mm(192.0), mm(280.0)],
    })
    toc_story_step = sb.add("story.get", {"story": f"${toc_step}.story"})
    body_story_step = sb.add("story.get", {"story": story_ref})
    preflight_step = sb.add("preflight.run", {"minPpi": 72})
    inspect_step = sb.add("document.inspect", {})

    out_dc.parent.mkdir(parents=True, exist_ok=True)
    out_pdf.parent.mkdir(parents=True, exist_ok=True)
    sb.add("file.saveAs", {"path": str(out_dc)})
    sb.add("file.exportPdf", {
        "path": str(out_pdf),
        "tagged": True,
        "bookmarksPanel": True,
        "title": hdr_cfg["title_de"],
        "author": "UCDCAE AI LAB · UNESCO Chair in Digital Culture and Arts in Education (FAU Erlangen-Nürnberg)",
        "created": FIXED_CREATED_UNIX,
    })
    if out_idml is not None:
        out_idml.parent.mkdir(parents=True, exist_ok=True)
        sb.add("file.exportIdml", {"path": str(out_idml), "embedImages": True})

    script_payload = "\n".join(json.dumps(s, ensure_ascii=False) for s in sb.steps)
    proc = subprocess.run(
        [str(cli_path), "script", "-"],
        input=script_payload,
        capture_output=True,
        text=True,
        timeout=240,
    )
    if proc.returncode != 0:
        raise RuntimeError(
            f"designcraft-cli failed (exit {proc.returncode}):\nSTDOUT:\n{proc.stdout[-3000:]}\nSTDERR:\n{proc.stderr[-2000:]}"
        )

    res = json.loads(proc.stdout)
    results = res["results"]
    toc_info = results[toc_step]
    toc_story = results[toc_story_step]
    body_story = results[body_story_step]
    preflight = results[preflight_step]
    doc_info = results[inspect_step]

    if toc_story.get("overset") is not None:
        raise RuntimeError(f"TOC on Blatt 2 overflowed! overset={toc_story.get('overset')}, chars={toc_story.get('oversetChars')}")
    if body_story.get("overset") is not None:
        raise RuntimeError(f"Body story overflowed! overset={body_story.get('overset')}, chars={body_story.get('oversetChars')}")
    if preflight.get("errors", 0) != 0:
        raise RuntimeError(f"DesignCraft preflight errors: {json.dumps(preflight, ensure_ascii=False)}")

    summary = {
        "designcraft_path": str(out_dc),
        "pdf_path": str(out_pdf),
        "idml_path": str(out_idml) if out_idml else None,
        "page_count": doc_info["pageCount"],
        "toc_entries": toc_info["entries"],
        "figures": fig_count,
        "cover_media": len(cover_placements),
        "preflight_errors": preflight["errors"],
        "preflight_warnings": preflight["warnings"],
        "ssot_sha256": hb_sha,
    }
    return summary


def check_designcraft(dc_path: Path, md_path: Path, platform_path: Path) -> bool:
    if not dc_path.is_file():
        print(f"Missing DesignCraft file: {dc_path}", file=sys.stderr)
        return False
    expected_sha = hashlib.sha256(md_path.read_bytes()).hexdigest()
    platform_doc = yaml.safe_load(platform_path.read_text("utf-8"))
    expected_cover = len(platform_doc["handbook_header"]["cover"]["header_logos"]) + 3
    expected_figs = sum(1 for ln in md_path.read_text("utf-8").splitlines() if FIGURE_IMG_LINE_RE.match(ln.strip()))

    with zipfile.ZipFile(dc_path) as zf:
        doc = json.loads(zf.read("document.json").decode("utf-8"))
        asset_files = [n for n in zf.namelist() if n.startswith("assets/")]
    kw = doc.get("info", {}).get("keywords", []) if isinstance(doc.get("info"), dict) else []
    doc_raw = json.dumps(doc, ensure_ascii=False)
    if f"ssot_sha256:{expected_sha}" not in doc_raw:
        print(f"{dc_path.name}: sha256 mismatch (expected {expected_sha})", file=sys.stderr)
        return False
    expected_annex = sum(1 for fn in ("anhang_matrix_1.pdf", "anhang_matrix_2.pdf") if (md_path.parent / fn).is_file())
    expected_total = expected_cover + expected_figs + expected_annex
    if len(asset_files) != expected_total:
        print(f"{dc_path.name}: expected {expected_total} embedded assets, found {len(asset_files)}", file=sys.stderr)
        return False
    return True


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=DEFAULT_MD)
    parser.add_argument("--platform", type=Path, default=DEFAULT_PLATFORM_YAML)
    parser.add_argument("--output", type=Path, default=DEFAULT_DESIGNCRAFT)
    parser.add_argument("--pdf", type=Path, default=DEFAULT_DC_PDF)
    parser.add_argument("--idml", type=Path, default=DEFAULT_IDML)
    parser.add_argument("--cli", type=Path, default=DEFAULT_CLI)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args(argv)

    if args.check:
        return 0 if check_designcraft(args.output, args.input, args.platform) else 1

    summary = build_designcraft(
        md_path=args.input,
        out_dc=args.output,
        out_pdf=args.pdf,
        out_idml=args.idml,
        platform_path=args.platform,
        cli_path=args.cli,
    )
    print(json.dumps(summary, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
