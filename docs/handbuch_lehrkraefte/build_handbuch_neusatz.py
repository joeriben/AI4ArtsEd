#!/usr/bin/env python3
"""Neusatz des ATELIER-Handbuchs fuer Lehrkraefte (A4 quer) aus HANDBUCH.md und docs/ssot/platform.yaml.

Satzspiegel: Marginalspalte (54 mm) + zwei Textspalten (je 97,5 mm), Farbcode der Arbeitsbereiche,
Registermarken, Kapitelauftakte, Abbildungen mit Legende in der Marginalspalte, Grundsatz-Kasten,
Unterrichtsbeispiel-Karten mit Zeitleiste, Instrumenten-Steckbriefe im Latent Lab.
Satz ueber WeasyPrint (CSS Paged Media), deutsche Silbentrennung ueber Pyphen.
Schriften: Literata, Fira Sans, JetBrains Mono (SIL OFL 1.1 ohne reservierten Schriftnamen), unveraendert
aus google/fonts in fonts/; die variablen Dateien werden beim Bau in feste Schnitte im Arbeitsordner instanziiert.
"""
from __future__ import annotations

import argparse
import hashlib
import html
import re
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import yaml
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer
from PIL import Image, ImageFont

def _make_print_url_fetcher(max_width: int, jpeg_quality: int, subsampling: int = 2):
    import io as _io
    import urllib.parse as _up
    import weasyprint as _wp
    _bytes_cache: dict[str, tuple[bytes, str]] = {}
    _passthrough: set[str] = set()

    def _fetcher(url: str):
        if url in _bytes_cache:
            b_data, r_url = _bytes_cache[url]
            return {"string": b_data, "mime_type": "image/jpeg", "redirected_url": r_url}
        if url in _passthrough or url.startswith("data:"):
            return _wp.default_url_fetcher(url)
        raw_path = _up.unquote(_up.urlparse(url).path) if url.startswith("file://") else url
        if not raw_path.lower().endswith((".png", ".jpg", ".jpeg")):
            _passthrough.add(url)
            return _wp.default_url_fetcher(url)
        p = Path(raw_path)
        if not p.is_file() or p.parent.name == "logos":
            _passthrough.add(url)
            return _wp.default_url_fetcher(url)
        with Image.open(p) as im:
            if im.width <= 700:
                _passthrough.add(url)
                return _wp.default_url_fetcher(url)
            if im.mode in ("RGBA", "LA") or (im.mode == "P" and "transparency" in im.info):
                rgba = im.convert("RGBA")
                rgb = Image.new("RGB", rgba.size, (255, 255, 255))
                rgb.paste(rgba, mask=rgba.split()[3])
            else:
                rgb = im.convert("RGB")
            if rgb.width > max_width:
                new_h = max(1, round(rgb.height * max_width / rgb.width))
                rgb = rgb.resize((max_width, new_h), Image.Resampling.LANCZOS)
            is_sharp = "_detail_" in p.name or "matrix_" in p.name
            buf = _io.BytesIO()
            rgb.save(
                buf,
                format="JPEG",
                quality=max(jpeg_quality, 84) if is_sharp else jpeg_quality,
                subsampling=0 if is_sharp else subsampling,
                optimize=True,
            )
            data = buf.getvalue()
            r_url = f"memory://{p.name}.jpg"
            _bytes_cache[url] = (data, r_url)
            return {"string": data, "mime_type": "image/jpeg", "redirected_url": r_url}

    return _fetcher


# ---------------------------------------------------------------- paths
HERE = Path(__file__).resolve().parent
FONT_DIR = HERE / "fonts"

# ---------------------------------------------------------------- fonts
# (CSS family, weight, style, face name, upstream file under fonts/, axis location or None for a static file)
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


def prepare_fonts(work: Path) -> dict[str, Path]:
    """Face name -> font file: static files from fonts/, variable files instanced into work/fonts/."""
    out = work / "fonts"
    out.mkdir(parents=True, exist_ok=True)
    paths: dict[str, Path] = {}
    for _fam, _w, _st, name, src, loc in FONT_FACES:
        if loc is None:
            paths[name] = FONT_DIR / src
            continue
        dst = out / f"{name}.ttf"
        instancer.instantiateVariableFont(TTFont(FONT_DIR / src), loc).save(dst)
        paths[name] = dst
    return paths

# ---------------------------------------------------------------- geometry (mm)
PAGE_W, PAGE_H = 297.0, 210.0
M_OUT = 17.0           # outer margin left/right
MCOL = 54.0            # margin column
GUT = 7.0              # gutters
TOP, BOTTOM = 24.0, 18.0
CONTENT_L = M_OUT + MCOL + GUT            # 78
CONTENT_W = PAGE_W - CONTENT_L - M_OUT    # 202
COL_W = (CONTENT_W - GUT) / 2             # 97.5
CONTENT_H = PAGE_H - TOP - BOTTOM         # 168
HANG = MCOL + GUT                         # 61: how far spanning blocks reach into the margin column
FIG_MAX_H = 90.0
LEADING_MM = 14.0 * 25.4 / 72             # 5.115 mm per body line

INK, INK2, RULE = "#1A1C20", "#4A505B", "#DADDE3"

CHAPTERS = {
    "I": dict(base="#F57C00", dark="#B34700", t10="#FEF2E6", t30="#FCD8B3"),
    "1": dict(base="#667EEA", dark="#3D4FC4", t10="#F0F2FD", t30="#D1D8F9"),
    "2": dict(base="#E91E63", dark="#C2185B", t10="#FDE8EF", t30="#F8BCD0"),
    "3": dict(base="#7C4DFF", dark="#5B34D6", t10="#F2EDFF", t30="#D8CAFF"),
    "4": dict(base="#00BCD4", dark="#00707E", t10="#E6F8FB", t30="#B3EBF2"),
    "5": dict(base="#4CAF50", dark="#2E7D32", t10="#EDF7EE", t30="#C9E7CA"),
    "A": dict(base="#F57C00", dark="#B34700", t10="#FEF2E6", t30="#FCD8B3"),
}
ORDER = ["I", "1", "2", "3", "4", "5", "A"]
SLOT_H = CONTENT_H / 7

# ---------------------------------------------------------------- text measurement (for steckbrief fitting)
_FONTS: dict = {}


def _font(path: Path, size_pt: float):
    key = (str(path), size_pt)
    if key not in _FONTS:
        _FONTS[key] = ImageFont.truetype(str(path), size=int(round(size_pt * 20)))
    return _FONTS[key]


def est_lines(text: str, font_path: Path, size_pt: float, width_mm: float) -> int:
    """Greedy line count without hyphenation (conservative)."""
    f = _font(font_path, size_pt)
    scale = 1 / 20 * 25.4 / 72  # font units (20x pt) -> mm
    words = re.sub(r"<[^>]+>", "", html.unescape(text)).split()
    if not words:
        return 0
    sp = f.getlength(" ") * scale
    n, cur = 1, 0.0
    for w in words:
        ww = f.getlength(w) * scale * 1.02
        if cur == 0:
            cur = ww
        elif cur + sp + ww <= width_mm:
            cur += sp + ww
        else:
            n += 1
            cur = ww
    return n


# ---------------------------------------------------------------- inline markdown
FN_DEF_RE = re.compile(r"^\[\^(?P<id>[^\]\n]+)\]:\s*(?P<body>.+)$")
FN_REF_RE = re.compile(r"\[\^(?P<id>[^\]\n]+)\](?!:)")
_FN_DEFS: dict[str, str] = {}

CODE_RE = re.compile(r"`([^`]+)`")
LINK_RE = re.compile(r"\[([^\]]+)\]\(([^)\s]+)\)")
BOLD_RE = re.compile(r"\*\*(.+?)\*\*")
ITAL_RE = re.compile(r"(?<![\*\w])\*(?=\S)(.+?)(?<=\S)\*(?![\*\w])")


def inline(s: str) -> str:
    codes: list[str] = []

    def _code(m):
        codes.append(m.group(1))
        return f"\x00{len(codes) - 1}\x00"

    s = CODE_RE.sub(_code, s)
    s = html.escape(s, quote=False)
    links: list[tuple[str, str]] = []

    def _link(m):
        links.append((m.group(1), m.group(2)))
        return f"\x01{len(links) - 1}\x01"

    s = LINK_RE.sub(_link, s)
    s = BOLD_RE.sub(r"<b>\1</b>", s)
    s = ITAL_RE.sub(r"<em>\1</em>", s)

    def _relink(m):
        t, u = links[int(m.group(1))]
        t = BOLD_RE.sub(r"<b>\1</b>", t)
        t = ITAL_RE.sub(r"<em>\1</em>", t)
        return f'<a href="{html.escape(u)}">{t}</a>'

    s = re.sub(r"\x01(\d+)\x01", _relink, s)
    s = re.sub(r"\x00(\d+)\x00", lambda m: f"<code>{html.escape(codes[int(m.group(1))], quote=False)}</code>", s)
    def _fn_sub(m):
        fid = m.group("id")
        if fid not in _FN_DEFS:
            raise ValueError(f"Undefined footnote [^{fid}]")
        return f'<span class="hbfn">{inline(_FN_DEFS[fid])}</span>'
    s = FN_REF_RE.sub(_fn_sub, s)
    return s


def plain(s: str) -> str:
    return re.sub(r"<[^>]+>", "", html.unescape(inline(FN_REF_RE.sub("", s))))


# ---------------------------------------------------------------- block parser
FIG_RE = re.compile(r"^!\[(?P<alt>[^\]]*)\]\((?P<file>abbildungen/[^)]+)\)\s*$")
CAP_RE = re.compile(r"^\*\*Abb\. (?P<num>[IVX\d]+\.\d+) · (?P<label>.+?):\*\* \*(?P<cap>.+)\*\s*$")
HEADER_P_RE = re.compile(r'^<p class="(?P<cls>[a-z-]+)">(?P<html>.*)</p>\s*$')


def parse_blocks(lines: list[str]) -> list[dict]:
    _FN_DEFS.clear()
    clean_lines: list[str] = []
    for _ln in lines:
        _mfn = FN_DEF_RE.match(_ln.strip())
        if _mfn:
            _FN_DEFS[_mfn.group('id')] = _mfn.group('body').strip()
        else:
            clean_lines.append(_ln)
    lines = clean_lines
    blocks: list[dict] = []
    i, n = 0, len(lines)
    while i < n:
        ln = lines[i]
        s = ln.strip()
        if not s or s == "---":
            i += 1
            continue
        if s == "<!-- ailit-box -->":
            body = []
            i += 1
            while i < n and lines[i].strip() != "<!-- /ailit-box -->":
                body.append(lines[i][2:].strip() if lines[i].startswith("> ") else lines[i].strip())
                i += 1
            blocks.append({"t": "ailit", "text": " ".join(body)})
            i += 1
            continue
        if s.startswith("<!--"):
            i += 1
            continue
        if ln.startswith("## "):
            blocks.append({"t": "h1", "text": ln[3:].strip()})
            i += 1
            continue
        if ln.startswith("### "):
            blocks.append({"t": "h2", "text": ln[4:].strip()})
            i += 1
            continue
        if ln.startswith("#### "):
            blocks.append({"t": "h3", "text": ln[5:].strip()})
            i += 1
            continue
        m = FIG_RE.match(s)
        if m:
            j = i + 1
            while j < n and not lines[j].strip():
                j += 1
            mc = CAP_RE.match(lines[j].strip()) if j < n else None
            if not mc:
                raise ValueError(f"line {i + 1}: figure without caption")
            blocks.append({"t": "fig", "file": m.group("file"), "alt": m.group("alt"),
                           "num": mc.group("num"), "label": mc.group("label"), "cap": mc.group("cap")})
            i = j + 1
            continue
        if ln.startswith("|"):
            rows = []
            while i < n and lines[i].startswith("|"):
                rows.append(lines[i])
                i += 1
            blocks.append({"t": "table", "rows": rows})
            continue
        if ln.startswith("> "):
            q = []
            while i < n and lines[i].startswith(">"):
                q.append(lines[i][1:].strip())
                i += 1
            blocks.append({"t": "quote", "lines": q})
            continue
        if ln.startswith("- "):
            blocks.append({"t": "li", "text": ln[2:].strip()})
            i += 1
            continue
        m = re.match(r"^(\d+)\.\s+(.*)$", ln)
        if m:
            blocks.append({"t": "oli", "n": m.group(1), "text": m.group(2).strip()})
            i += 1
            continue
        if ln.startswith("  - "):
            blocks.append({"t": "subli", "text": ln[4:].strip()})
            i += 1
            continue
        m = re.match(r"^  (\d+)\.\s+(.*)$", ln)
        if m:
            blocks.append({"t": "suboli", "n": m.group(1), "text": m.group(2).strip()})
            i += 1
            continue
        if ln.startswith("  "):
            blocks.append({"t": "indent", "text": ln.strip()})
            i += 1
            continue
        mh = HEADER_P_RE.match(s)
        if mh:
            blocks.append({"t": "headerp", "cls": mh.group("cls"), "html": mh.group("html")})
            i += 1
            continue
        if ln.startswith("# "):
            blocks.append({"t": "title", "text": ln[2:].strip()})
            i += 1
            continue
        para = [s]
        i += 1
        while i < n:
            nx = lines[i]
            ns = nx.strip()
            if (not ns or ns == "---" or nx.startswith(("#", "- ", "|", "  ", "<", "![", ">"))
                    or re.match(r"^\d+\.\s+", nx)):
                break
            para.append(ns)
            i += 1
        blocks.append({"t": "p", "text": " ".join(para)})
    return blocks


# ---------------------------------------------------------------- helpers
def lead_in(text: str):
    """'**Label:** rest' -> (label_html, rest_html); also '**Label** *(x)*: rest'."""
    m = re.match(r"^\*\*(?P<lab>.+?):\*\*\s*(?P<rest>.*)$", text)
    if m and "**" not in m.group("lab"):
        return inline(m.group("lab")), inline(m.group("rest"))
    m = re.match(r"^\*\*(?P<lab>[^*]+?)\*\*\s*(?P<par>\*\([^*]+\)\*)\s*:\s*(?P<rest>.*)$", text)
    if m:
        return inline(f"**{m.group('lab')}** {m.group('par')}"), inline(m.group("rest"))
    return None, inline(text)


def chapter_key(h1: str) -> str:
    if h1.startswith("Teil I"):
        return "I"
    if h1.startswith("Anhang"):
        return "A"
    m = re.match(r"Kapitel (\d)", h1)
    return m.group(1) if m else "I"


def split_h2(text: str):
    m = re.match(r"^((?:\d+|[A-Z])(?:\.\d+)*\.?)\s+(.*)$", text)
    if m:
        return m.group(1), m.group(2)
    return "", text


def img_size(path: Path):
    with Image.open(path) as im:
        return im.size


def esc(s: str) -> str:
    return html.escape(s, quote=True)


TERMIN_PREFIX_RE = re.compile(r"^Termin\s+\d+(?:\s*\(\d+\s+Minuten\))?:\s*")
SPAN_MIN_RE = re.compile(r"^(?P<a>\d+)[–-](?P<b>\d+)\s+Minuten\b")
MULT_MIN_RE = re.compile(r"^(?P<n>\d+)\s*[×x]\s*(?P<m>\d+)\s+Minuten\b")
RANGE_MIN_RE = re.compile(r"^(?P<a>\d+)\s+bis\s+(?P<b>\d+)\s+Minuten\b")
MIN_RE = re.compile(r"^(?P<pre>.*?)(?P<min>\d+)\s+Minuten\s*(?P<rest>.*)$")
OPT_HINT_RE = re.compile(r"\b(bei\b|zusätzlich|optional|wahlweise|ergänzend)", re.IGNORECASE)


def parse_schedule(text: str):
    """'15 Minuten X · 85 Minuten Y' -> list of (minutes, label_html, optional). None if not parseable."""
    t = text.strip().rstrip(".")
    parts = [p.strip() for p in re.split(r"\s·\s|;\s|\.\s+(?=Termin\s+\d+\b)", t) if p.strip()]
    segs = []
    for p in parts:
        core = TERMIN_PREFIX_RE.sub("", p).strip()
        ms = SPAN_MIN_RE.match(core)
        if ms:
            dur = max(1, int(ms.group("b")) - int(ms.group("a")))
            segs.append((dur, inline(p), False))
            continue
        mm = MULT_MIN_RE.match(core)
        if mm:
            dur = int(mm.group("n")) * int(mm.group("m"))
            segs.append((dur, inline(p), False))
            continue
        mr = RANGE_MIN_RE.match(core)
        if mr:
            segs.append((int(mr.group("b")), inline(p), False))
            continue
        m = MIN_RE.match(core)
        if not m:
            return None
        pre = m.group("pre").strip()
        segs.append((int(m.group("min")), inline(p), bool(pre and OPT_HINT_RE.search(pre))))
    return segs if len(segs) >= 2 else None


# ---------------------------------------------------------------- renderer
class Renderer:
    def __init__(self, md_path: Path, platform_path: Path, base: Path, workdir: Path,
                 fig_h: dict | None = None, split_cards: set | None = None, right_k: dict | None = None,
                 defer: dict | None = None, fonts: dict[str, Path] | None = None):
        self.defer = defer if defer is not None else {}
        self.fonts = fonts if fonts is not None else prepare_fonts(workdir)
        self.fig_h = fig_h or {}
        self.right_k: dict = right_k if right_k is not None else {}
        self.split_cards = split_cards or set()
        self.card_n = 0
        self.managed: dict = {}
        self.md_path = md_path
        self.base = base
        self.work = workdir
        self.platform = yaml.safe_load(platform_path.read_text("utf-8"))
        self.lines = md_path.read_text("utf-8").splitlines()
        self.blocks = parse_blocks(self.lines)
        self.serif = self.fonts["Literata-Text-Regular"]
        self.sans = self.fonts["FiraSans-Regular"]
        self.anchor_n = 0
        self.toc: list[tuple[str, str, str, str]] = []  # (level, key, text, anchor)
        self.fig_count = 0

    # -------------------------------------------------- utilities
    def anchor(self) -> str:
        self.anchor_n += 1
        return f"a{self.anchor_n}"

    def figure_html(self, b: dict, mode: str = "span") -> str:
        p = self.base / b["file"]
        w, h = img_size(p)
        asp = w / h
        self.fig_count += 1
        label = inline(b["label"])
        cap = inline(b["cap"])
        cap_html = (f'<span class="fn">Abb. {esc(b["num"])}</span> <span class="fl">{label}.</span> {cap}')
        if mode == "span":
            fid = "f" + b["num"].replace(".", "-")
            orig = min(CONTENT_W / asp, FIG_MAX_H)
            ih = min(orig, self.fig_h.get(fid, orig))
            iw = ih * asp
            cap_plain = plain(b["label"]) + " " + plain(b["cap"]) + " Abb. 0.00"
            capm = est_lines(cap_plain, self.sans, 9, MCOL) * (12.5 * 25.4 / 72)
            capw = max(min(CONTENT_W, iw), 150.0)
            capb = est_lines(cap_plain, self.sans, 9, capw) * (12.5 * 25.4 / 72) + 2.5
            below = capm > ih + 3
            self.managed[fid] = {"kind": "fig", "h": ih, "orig": orig, "asp": asp, "capm": capm, "capb": capb}
            img = f'<img src="{esc(str(p))}" alt="{esc(b["alt"])}" style="width:{iw:.1f}mm">'
            if below:
                return (f'<figure class="fig below" id="{fid}"><div class="im">{img}</div>'
                        f'<figcaption class="cap" style="width:{capw:.1f}mm">{cap_html}</figcaption></figure>')
            return (f'<figure class="fig" id="{fid}"><figcaption class="cap">{cap_html}</figcaption>'
                    f'<div class="im">{img}</div></figure>')
        raise ValueError(mode)

    # -------------------------------------------------- flow items
    def li_html(self, b: dict, lit: bool = False) -> str:
        t = b["t"]
        if t == "li":
            if lit:
                return f'<div class="lit">{inline(b["text"])}</div>'
            lab, rest = lead_in(b["text"])
            if lab:
                return f'<div class="item"><div class="ih"><span class="sq"></span>{lab}</div><p>{rest}</p></div>'
            return f'<div class="bul"><span class="sq"></span>{rest}</div>'
        if t == "oli":
            lab, rest = lead_in(b["text"])
            mk = f'<span class="mk">{esc(b["n"])}</span>'
            if lab:
                return f'<div class="item num"><div class="ih">{mk}{lab}</div><p>{rest}</p></div>'
            return f'<div class="nbul">{mk}<p>{rest}</p></div>'
        if t == "subli":
            return f'<div class="bul sub"><span class="ci"></span>{inline(b["text"])}</div>'
        if t == "suboli":
            return f'<div class="nbul sub"><span class="mk s">{esc(b["n"])}</span><p>{inline(b["text"])}</p></div>'
        if t == "indent":
            cls = "litnote" if lit else "ind"
            return f'<p class="{cls}">{inline(b["text"])}</p>'
        raise ValueError(t)

    def quote_html(self, b: dict) -> str:
        lines = b["lines"]
        first = lines[0]
        label = ""
        m = re.match(r"^\*\*Grundsatz:\*\*\s*(.*)$", first)
        if m:
            label = "Grundsatz"
            lines = [m.group(1)] + lines[1:]
        out = []
        for ln in lines:
            ln = ln.rstrip()
            mb = re.match(r"^\*\*(.+)\*\*$", ln)
            out.append(inline(mb.group(1)) if mb and "**" not in mb.group(1) else inline(ln))
        body = "<br>".join(out)
        lab = f'<div class="kick">{label}</div>' if label else ""
        return f'<div class="gs">{lab}<p>{body}</p></div>'

    def ailit_html(self, b: dict) -> str:
        t = b["text"]
        m = re.match(r"^\[AI-Literacy\]\([^)]*\)\*:\*\s*(.*)$", t)
        body = inline(m.group(1)) if m else inline(t)
        return f'<div class="ail"><span class="kick">AI-Literacy</span> {body}</div>'

    # -------------------------------------------------- cards (Unterrichtsbeispiele)
    def card_html(self, kicker: str, title_html: str, rahmen: list[str], body_items: list[str],
                  schedule_label: str | None, schedule_text: str | None, fach: str | None) -> str:
        meta = ""
        if rahmen:
            rows = "".join(
                (f'<div class="dur">{ICON_CLOCK}{inline(r)}</div>' if idx == len(rahmen) - 1 and re.search(r"Minute|Stunde|Tag|×", r)
                 else f'<div class="mr">{inline(r)}</div>')
                for idx, r in enumerate(rahmen))
            meta += f'<div class="ml">Rahmen</div>{rows}'
        if fach:
            meta += f'<div class="ml sp">Fachbezug</div><div class="mf">{fach}</div>'
        sched = ""
        if schedule_text:
            segs = parse_schedule(schedule_text)
            lab = esc(schedule_label or "Ablauf")
            if segs:
                total = sum(s[0] for s in segs)
                cells = ""
                for k, (mn, stxt, opt) in enumerate(segs):
                    cls = "opt" if opt else f"s{k % 3}"
                    bar_lbl = f"{k + 1} · {mn} Min" if (mn / total >= 0.085 and len(segs) <= 8) else f"{k + 1}"
                    cells += f'<td class="{cls}" style="width:{mn / total * 100:.2f}%"><span>{bar_lbl}</span></td>'
                cols = min(len(segs), 4)
                rows_html = ""
                for r0 in range(0, len(segs), cols):
                    chunk = segs[r0:r0 + cols]
                    row_cells = "".join(
                        f'<div class="lg"><span class="mk s">{r0 + j + 1}</span><span>{stxt}</span></div>'
                        for j, (_mn, stxt, _opt) in enumerate(chunk)
                    )
                    if len(chunk) < cols:
                        row_cells += '<div class="lg empty"></div>' * (cols - len(chunk))
                    rows_html += f'<div class="lrow">{row_cells}</div>'
                sched = (f'<div class="sched"><div class="ml">{lab}</div><table class="bar"><tr>{cells}</tr></table>'
                         f'<div class="legend c{cols}">{rows_html}</div></div>')
            else:
                sched = f'<div class="sched"><div class="ml">{lab}</div><p class="stext">{inline(schedule_text)}</p></div>'
        body = "".join(body_items)
        self.card_n += 1
        cid = f"c{self.card_n}"
        lh = 12.5 * 25.4 / 72
        meta_h = 4.0
        if rahmen:
            meta_h += 4.5 + sum(est_lines(r, self.sans, 9.5, MCOL) for r in rahmen) * lh
        if fach:
            meta_h += 7.5 + est_lines(fach, self.sans, 9, MCOL) * lh
        self.managed[cid] = {"kind": "card", "meta_h": meta_h}
        split = " split" if cid in self.split_cards else ""
        return (f'<div class="card{split}" id="{cid}"><div class="meta">{meta}</div>'
                f'<div class="ck">{kicker}</div><h4 class="ct">{title_html}</h4>'
                f'<div class="cbody">{body}</div>{sched}</div>')

    # -------------------------------------------------- page furniture
    def tab_svg(self, key: str, all_tabs: bool = False) -> Path:
        rects = []
        keys = ORDER if all_tabs else [key]
        for k in keys:
            i = ORDER.index(k)
            y = TOP + i * SLOT_H
            c = CHAPTERS[k]
            rects.append(f'<rect x="{PAGE_W - 9}" y="{y:.2f}" width="9" height="{SLOT_H - 1:.2f}" fill="{c["dark"]}"/>'
                         f'<text x="{PAGE_W - 4.5}" y="{y + SLOT_H / 2 + 1.5:.2f}" font-family="HbSans" font-weight="700" '
                         f'font-size="4.2" fill="#FFFFFF" text-anchor="middle">{k}</text>')
        rule = "" if all_tabs else f'<line x1="{M_OUT}" y1="17.6" x2="{PAGE_W - M_OUT}" y2="17.6" stroke="{RULE}" stroke-width="0.25"/>'
        svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{PAGE_W}mm" height="{PAGE_H}mm" viewBox="0 0 {PAGE_W} {PAGE_H}">'
               f'{rule}{"".join(rects)}</svg>')
        ET.fromstring(svg)  # WeasyPrint drops a background it cannot parse without failing the build
        p = self.work / f"bg_{key}{'_all' if all_tabs else ''}.svg"
        p.write_text(svg, "utf-8")
        return p

    # -------------------------------------------------- main
    def build_html(self) -> str:
        hh = self.platform["handbook_header"]
        cov = hh["cover"]
        work_areas = {wa["chapter"]: wa for wa in self.platform["work_areas"]}
        # chapters
        chapters: list[dict] = []
        header_ps: list[dict] = []
        cur = None
        for b in self.blocks:
            if b["t"] == "h1":
                cur = {"h1": b["text"], "blocks": []}
                chapters.append(cur)
            elif cur is None:
                if b["t"] == "headerp":
                    header_ps.append(b)
            else:
                cur["blocks"].append(b)
        for ch in chapters:
            key = chapter_key(ch["h1"])
            ch["key"] = key
            if " · " in ch["h1"]:
                lab, name = ch["h1"].split(" · ", 1)
            else:
                lab, name = ch["h1"], ch["h1"]
            ch["label"], ch["name"] = lab, name
            h2s = [split_h2(b["text"]) for b in ch["blocks"] if b["t"] == "h2"]
            ch["h2s"] = h2s
            if key.isdigit():
                lbl = work_areas[int(key)]["vorspann_label_de"]
                ch["sub"] = re.sub(r"\s*\(.*\)\s*$", "", lbl)
            elif key == "I":
                ch["sub"] = " · ".join(t for _, t in h2s)
            else:
                ch["sub"] = ""
            if key == "A":
                ch["name"], ch["sub"] = "Anhang", name

        body = [self.cover_html(chapters, cov), self.front_html(header_ps), "<!--TOC-->"]
        for ch in chapters:
            body.append(self.chapter_html(ch))
        doc_body = "\n".join(body)
        doc_body = doc_body.replace("<!--TOC-->", self.toc_html(chapters))
        css = self.css()
        return (f'<!doctype html><html lang="de"><head><meta charset="utf-8"><title>{esc(hh["title_de"])}</title>'
                f'<meta name="author" content="UCDCAE AI LAB · UNESCO Chair in Digital Culture and Arts in Education (FAU Erlangen-Nürnberg)">'
                f'<style>{css}</style></head><body>{doc_body}</body></html>')

    # -------------------------------------------------- cover
    def cover_html(self, chapters, cov) -> str:
        b = self.base
        hero = b / cov["hero_block_image"]
        hw, hh_ = img_size(hero)
        hero_h = PAGE_W * hh_ / hw
        lab = b / cov["lab_banner_image"]
        logos = []
        for lg in cov["header_logos"]:
            p = b / lg["file"]
            logos.append(f'<img src="{esc(str(p))}" alt="{esc(lg["alt_de"])}" style="height:{float(lg["height_mm"]) * 0.55:.1f}mm">')
        fl = cov["funding_logo"]
        logos.append(f'<img src="{esc(str(b / fl["file"]))}" alt="{esc(fl.get("alt_de", "BMBFSFJ"))}" style="height:{float(fl["height_mm"]) * 0.8:.1f}mm">')
        reg = ""
        for ch in chapters:
            c = CHAPTERS[ch["key"]]
            reg += (f'<div class="rg"><div class="rbc"><span class="rb" style="background:{c["dark"]}">{ch["key"]}</span></div>'
                    f'<div class="rt"><div class="rn">{esc(ch["name"])}</div><div class="rs">{esc(ch["sub"])}</div></div></div>')
        funding = f'{cov["funding_line_de"]} {cov["grant_id"]}'.strip()
        return f'''<section class="cover">
<div class="band" style="height:{hero_h:.1f}mm"><img class="hero" src="{esc(str(hero))}" alt="{esc(cov["hero_block_alt_de"])}" style="height:{hero_h:.1f}mm">
<img class="lab" src="{esc(str(lab))}" alt="{esc(cov["lab_banner_alt_de"])}"></div>
<div class="cl" style="top:{hero_h + 12:.1f}mm"><h1 class="ctitle">{esc(cov["doc_title_de"])}</h1>
<p class="cver">{esc(cov["version_line_de"])}</p><p class="cver">{esc(cov["automated_notice"]["de"])}</p></div>
<div class="clogos">{"".join(logos)}</div>
<div class="cfund"><p>{esc(funding)}</p><p>{esc(cov["contact_line_de"])}</p><p>{esc(cov["contact_email"])}</p></div>
<div class="creg" style="top:{hero_h + 12:.1f}mm"><div class="kick g">Inhalt</div>{reg}</div>
{self.cover_tabs()}
</section>'''

    def cover_tabs(self) -> str:
        out = ""
        for i, k in enumerate(ORDER):
            y = TOP + i * SLOT_H
            out += (f'<div class="ctab" style="top:{y:.2f}mm;height:{SLOT_H - 1:.2f}mm;background:{CHAPTERS[k]["dark"]};'
                    f'line-height:{SLOT_H - 1:.2f}mm">{k}</div>')
        return out

    def front_html(self, header_ps) -> str:
        paras = []
        for hp in header_ps:
            if hp["cls"] in ("cover-context", "cover-funding", "meta"):
                h = hp["html"].replace("<strong>", "<b>").replace("</strong>", "</b>")
                paras.append(f"<p>{h}</p>")
        return (f'<section class="front"><div class="flabel">Zu diesem<br>Handbuch</div>'
                f'<div class="cols front-cols">{"".join(paras)}</div></section>')

    def toc_html(self, chapters) -> str:
        rows = ""
        for lvl, key, text, anc in self.toc:
            c = CHAPTERS[key]
            if lvl == "1":
                rows += (f'<div class="t1"><span class="tsq" style="background:{c["dark"]}"></span>'
                         f'<span class="tt"><a href="#{anc}">{esc(text)}</a></span>'
                         f'<span class="tp"><a class="pg" href="#{anc}"></a></span></div>')
            else:
                num, t = split_h2(text)
                rows += (f'<div class="t2"><span class="tn" style="color:{c["dark"]}">{esc(num)}</span>'
                         f'<span class="tt"><a href="#{anc}">{inline(t)}</a></span>'
                         f'<span class="tp"><a class="pg" href="#{anc}"></a></span></div>')
        return f'<section class="tocp"><div class="flabel">Inhalt</div><div class="toc">{rows}</div></section>'

    # -------------------------------------------------- chapter
    def chapter_html(self, ch: dict) -> str:
        key = ch["key"]
        c = CHAPTERS[key]
        a = self.anchor()
        self.toc.append(("1", key, f'{ch["label"]} · {ch["name"]}' if key != "A" else ch["label"] + " · " + ch["sub"], a))
        h2list = "".join(f'<div class="ic"><span class="icn">{esc(n)}</span><span>{inline(t)}</span></div>'
                         for n, t in ch["h2s"])
        sub = f'<p class="osub">{esc(ch["sub"])}</p>' if ch["sub"] and key.isdigit() else ""
        title_txt = ch["name"] if key != "A" else ch["sub"]
        long_cls = " long" if len(title_txt) > 14 else ""
        rh_label = f'{ch["label"]} · {ch["name"]}' if key != "A" else ch["label"]
        opener = (f'<div class="opener" id="{a}">'
                  f'<div class="onum">{key}</div>'
                  f'<div class="otitle"><div class="kick">{esc(ch["label"])}</div>'
                  f'<h1 class="oh{long_cls}" data-rh="■  {esc(rh_label)}" data-bm="{esc(rh_label)}">{esc(title_txt)}</h1>{sub}</div>'
                  f'<div class="olist"><div class="kick g">In diesem Kapitel</div>{h2list}</div></div>'
                  f'<div class="orule"></div>')
        out = [f'<section class="chapter ch{key}">', opener]
        out.append(self.flow(ch, key))
        out.append("</section>")
        return "\n".join(out)

    def flow(self, ch: dict, key: str) -> str:
        blocks = ch["blocks"]
        out: list[str] = []
        buf: list[str] = []

        pending: list = []  # [html, remaining_items]

        def flush():
            if buf:
                out.append(f'<div class="cols">{"".join(buf)}</div>')
                buf.clear()

        def release_all():
            flush()
            while pending:
                out.append(pending.pop(0)[0])

        def add(item: str):
            buf.append(item)
            for pf in pending:
                pf[1] -= 1
            if pending and pending[0][1] <= 0:
                flush()
                while pending and pending[0][1] <= 0:
                    out.append(pending.pop(0)[0])

        cur_h2 = ""
        in_lit = False
        group_title = None
        group_total = 0
        group_idx = 0
        first_in_group = False
        i = 0
        n = len(blocks)
        while i < n:
            b = blocks[i]
            t = b["t"]
            if t == "h2":
                release_all()
                num, title = split_h2(b["text"])
                cur_h2 = b["text"]
                in_lit = title.startswith("Weiterführende Literatur")
                a = self.anchor()
                self.toc.append(("2", key, b["text"], a))
                brk = ""
                mg = re.match(r"^Gruppe (\d+) · (.*)$", title)
                if key == "4" and mg:
                    group_title = f"Gruppe {mg.group(1)}"
                    group_total = sum(1 for bb in self._section(blocks, i) if bb["t"] == "h3" and re.match(r"^\d+\. ", bb["text"]))
                    group_idx = 0
                    first_in_group = True
                else:
                    group_title = None
                if key == "A" and num == "A.2":
                    brk = " brk"
                out.append(f'<h2 class="h2{brk}" id="{a}" data-rh="{esc(b["text"])}"><span class="n">{esc(num)}</span>{inline(title)}</h2>')
                i += 1
                continue
            if t == "h3":
                text = b["text"]
                # Kapitel-4-Instrument
                if key == "4" and group_title and re.match(r"^\d+\. ", text):
                    release_all()
                    group_idx += 1
                    j = i + 1
                    sec = []
                    while j < n and blocks[j]["t"] not in ("h2", "h3"):
                        sec.append(blocks[j])
                        j += 1
                    out.append(self.instrument_html(text, sec, group_title, group_idx, group_total,
                                                    first_in_group, out, key))
                    first_in_group = False
                    i = j
                    continue
                # Unterrichtsbeispiel-Karte
                if re.match(r"^(Beispiel \d+|Einstiegsbeispiel) · ", text) and i + 1 < n and blocks[i + 1]["t"] == "p" \
                        and blocks[i + 1]["text"].startswith("*Rahmen:"):
                    release_all()
                    j = i + 1
                    sec = []
                    while j < n and blocks[j]["t"] not in ("h2", "h3"):
                        sec.append(blocks[j])
                        j += 1
                    out.append(self.example_card(text, sec))
                    i = j
                    continue
                add(f'<h3 class="h3">{inline(text)}</h3>')
                i += 1
                continue
            if t == "fig":
                release_all()
                fh = self.figure_html(b)
                fid = "f" + b["num"].replace(".", "-")
                if self.defer.get(fid, 0) > 0:
                    pending.append([fh, self.defer[fid]])
                else:
                    out.append(fh)
                i += 1
                continue
            if t == "table":
                release_all()
                out.append(self.matrix_html(cur_h2))
                i += 1
                continue
            if t == "quote":
                add(self.quote_html(b))
                i += 1
                continue
            if t == "ailit":
                add(self.ailit_html(b))
                i += 1
                continue
            if t in ("li", "oli", "subli", "suboli", "indent"):
                add(self.li_html(b, lit=in_lit))
                i += 1
                continue
            if t == "p":
                txt = b["text"]
                if re.match(r"^\*Lesehinweis:", txt):
                    release_all()
                    out.append(f'<p class="mxnote">{inline(txt)}</p>')
                else:
                    add(f"<p>{inline(txt)}</p>")
                i += 1
                continue
            raise ValueError(f"unhandled block {t}")
        release_all()
        return "\n".join(out)

    def _section(self, blocks, i):
        j = i + 1
        res = []
        while j < len(blocks) and blocks[j]["t"] != "h2":
            res.append(blocks[j])
            j += 1
        return res

    # -------------------------------------------------- example card (chapters 1-3, 5, 4.1)
    def example_card(self, h3: str, sec: list[dict]) -> str:
        kick, title = h3.split(" · ", 1)
        rahmen_txt = re.sub(r"^\*Rahmen:\s*", "", sec[0]["text"]).rstrip("*").strip()
        rahmen = [r.strip() for r in rahmen_txt.split(" · ")]
        body_items: list[str] = []
        sched_label = sched_text = fach = None
        for b in sec[1:]:
            if b["t"] == "p":
                m = re.match(r"^\*(?P<lab>Ablauf|Mögliche Zeitaufteilung[^*]*):\*\s*(?P<rest>.*)$", b["text"])
                if m:
                    sched_label, sched_text = m.group("lab"), m.group("rest")
                    continue
                m = re.match(r"^\*Fachbezug:\*\s*(?P<rest>.*)$", b["text"])
                if m:
                    fach = inline(m.group("rest"))
                    continue
                body_items.append(f"<p>{inline(b['text'])}</p>")
            elif b["t"] in ("li", "oli", "subli", "suboli", "indent"):
                body_items.append(self.li_html(b))
            else:
                raise ValueError(f"unexpected block in example: {b['t']}")
        return self.card_html(esc(kick), inline(title), rahmen, body_items, sched_label, sched_text, fach)

    # -------------------------------------------------- latent lab instrument
    def instrument_html(self, h3: str, sec: list[dict], group_title: str, idx: int, total: int,
                        first_in_group: bool, out_so_far: list[str], key: str) -> str:
        m = re.match(r"^(\d+)\.\s+(.*)$", h3)
        name_md = m.group(2)
        sub = ""
        name_html = inline(name_md)
        mp = re.match(r"^(?P<name>.+?)\s*\*\((?P<sub>.+)\)\*$", name_md)
        if mp:
            name_html = inline(mp.group("name").strip())
            sub = inline(mp.group("sub").strip())
        # parts
        parts: list[dict] = []
        figs: list[tuple[int, dict]] = []
        trailing: list[tuple[int, object]] = []
        ub_seen = False
        for pos, b in enumerate(sec):
            if b["t"] == "fig":
                figs.append((pos, b))
                if ub_seen or parts:
                    trailing.append((pos, b))
                continue
            if b["t"] == "li" and not ub_seen:
                lab, rest = lead_in(b["text"])
                raw_lab = re.match(r"^\*\*(.+?):?\*\*", b["text"])
                if b["text"].startswith("**Unterrichtsbeispiel ·"):
                    ub_seen = True
                    parts.append({"kind": "ub", "raw": b["text"], "extra": []})
                    continue
                parts.append({"kind": "part", "lab": lab, "rest": rest, "raw": b["text"], "extra": []})
                continue
            if ub_seen:
                trailing.append((pos, b))
            elif parts:
                parts[-1]["extra"].append(b)
            else:
                trailing.append((pos, b))
        hero = figs[0][1] if figs else None
        trailing = [(p, b) for p, b in trailing if b is not hero]

        def part_html(pt, boxed_stolper=True):
            extra = "".join(self.li_html(e) if e["t"] in ("li", "oli", "subli", "suboli", "indent")
                            else (f"<p>{inline(e['text'])}</p>" if e["t"] == "p" else self.quote_html(e) if e["t"] == "quote" else "")
                            for e in pt["extra"])
            lab_plain = re.sub(r"<[^>]+>", "", pt["lab"] or "")
            if lab_plain.startswith("Typischer Stolperstein") and boxed_stolper:
                return (f'<div class="stolper"><div class="sk">{ICON_WARN}{pt["lab"]}</div>'
                        f'<p>{pt["rest"]}</p>{extra}</div>')
            return f'<div class="part"><div class="pk">{pt["lab"]}</div><p>{pt["rest"]}</p>{extra}</div>'

        def part_height(pt) -> float:
            txt = pt["rest"] + " ".join(e.get("text", "") for e in pt["extra"])
            lines = est_lines(txt, self.serif, 10, COL_W - (8 if "Stolperstein" in (pt["lab"] or "") else 0))
            lines += sum(1 for e in pt["extra"] if e["t"] in ("oli", "li"))
            h = lines * LEADING_MM + 5.5 + 3.5
            if "Stolperstein" in (pt["lab"] or ""):
                h += 7
            return h

        core = [p for p in parts if p["kind"] == "part"]
        ub = next((p for p in parts if p["kind"] == "ub"), None)
        header_h = 19.0
        avail = CONTENT_H - header_h - 4
        right, rest_parts, used = [], [], 0.0
        heights = [part_height(pt) for pt in core]
        hid0 = ("if" + hero["num"].replace(".", "-")) if hero else None
        kmax = self.right_k.get(hid0, len(core))
        for pt, h in zip(core, heights):
            if not rest_parts and len(right) < kmax and (not right or used + h <= avail):
                right.append(pt)
                used += h
            else:
                rest_parts.append(pt)
        cls = "instr"
        # hero geometry in M+A cell
        cell_w = MCOL + GUT + COL_W
        hero_html = ""
        if hero:
            p = self.base / hero["file"]
            w, h = img_size(p)
            asp = w / h
            cap_txt = plain(hero["label"]) + " " + plain(hero["cap"])
            cap_h = est_lines(cap_txt, self.sans, 9, cell_w) * (12.5 * 25.4 / 72) + 3
            ih0 = min(cell_w / asp, avail - cap_h - 2)
            hid = "f" + hero["num"].replace(".", "-")
            ih = min(ih0, self.fig_h.get(hid, ih0))
            iw = ih * asp
            self.managed["i" + hid] = {"kind": "instr", "h": ih, "orig": ih0, "fid": hid, "parts": heights[:len(right)],
                                      "k": len(right), "cap": cap_h}
            self.fig_count += 1
            hero_html = (f'<figure class="hfig"><img src="{esc(str(p))}" alt="{esc(hero["alt"])}" style="width:{iw:.1f}mm">'
                         f'<figcaption class="cap"><span class="fn">Abb. {esc(hero["num"])}</span> '
                         f'<span class="fl">{inline(hero["label"])}.</span> {inline(hero["cap"])}</figcaption></figure>')
        kick = f"{group_title}<br>Instrument {idx} von {total}"
        a = self.anchor()
        top_id = "i" + ("f" + hero["num"].replace(".", "-") if hero else a)
        head = (f'<div class="ihead {cls}" id="{a}"><div class="ikick">{ICON_FLASK}<span>{kick}</span></div>'
                f'<div><h3 class="ititle">{name_html}</h3>' + (f'<p class="isub">{sub}</p>' if sub else "") + '</div></div>')
        table = (f'<table class="core"><tr><td class="cl">{hero_html}</td><td class="gap"></td>'
                 f'<td class="cr">{"".join(part_html(p) for p in right)}</td></tr></table>')
        html_out = [f'<div class="itop" id="{top_id}">' + head + table + "</div>"]
        if rest_parts:
            html_out.append(f'<div class="cols">{"".join(part_html(p) for p in rest_parts)}</div>')
        if ub:
            html_out.append(self.ub_card(ub))
        buf: list[str] = []
        for _, b in trailing:
            if b["t"] == "fig":
                if buf:
                    html_out.append(f'<div class="cols">{"".join(buf)}</div>')
                    buf = []
                html_out.append(self.figure_html(b))
            elif b["t"] == "p":
                buf.append(f"<p>{inline(b['text'])}</p>")
            elif b["t"] in ("li", "oli", "subli", "suboli", "indent"):
                buf.append(self.li_html(b))
            elif b["t"] == "quote":
                buf.append(self.quote_html(b))
            elif b["t"] == "ailit":
                buf.append(self.ailit_html(b))
            else:
                raise ValueError(f"unexpected trailing block {b['t']}")
        if buf:
            html_out.append(f'<div class="cols">{"".join(buf)}</div>')
        return '<div class="instrument">' + "\n".join(html_out) + "</div>"

    def ub_card(self, ub: dict) -> str:
        raw = ub["raw"]
        m = re.match(r"^\*\*Unterrichtsbeispiel · (?P<title>.+?) \(\*(?P<rahmen>.+?)\*\):\*\*\s*(?P<body>.*)$", raw)
        if not m:
            raise ValueError(f"cannot parse Unterrichtsbeispiel: {raw[:80]}")
        body = m.group("body")
        sched_text = None
        ms = re.match(r"^(?P<b>.*?)\s*\*Ablauf:\*\s*(?P<s>.*)$", body)
        if ms:
            body, sched_text = ms.group("b"), ms.group("s")
        rahmen = [r.strip() for r in m.group("rahmen").split(" · ")]
        body_items = [f"<p>{inline(body)}</p>"]
        for e in ub["extra"]:
            body_items.append(self.li_html(e) if e["t"] != "p" else f"<p>{inline(e['text'])}</p>")
        return self.card_html("Unterrichtsbeispiel", inline(m.group("title")), rahmen, body_items,
                              "Ablauf" if sched_text else None, sched_text, None)

    # -------------------------------------------------- annex matrices
    def matrix_html(self, h2: str) -> str:
        num = "1" if h2.startswith("A.1") else "2"
        src = self.base / f"anhang_matrix_{num}.pdf"
        stem = self.work / f"anhang_matrix_{num}"
        png = Path(str(stem) + ".png")
        if not png.exists() or src.stat().st_mtime >= png.stat().st_mtime:
            subprocess.run(["pdftoppm", "-r", "300", "-png", "-singlefile", str(src), str(stem)], check=True)
        w, h = img_size(png)
        width = min(CONTENT_W + HANG, (CONTENT_H - 34) * w / h)
        return (f'<div class="matrix"><img src="{esc(str(png))}" alt="Übersichtsmatrix {num}" '
                f'style="width:{width:.1f}mm"></div>')

    # -------------------------------------------------- CSS
    def css(self) -> str:
        ff = ""
        for fam, w, st, name, _src, _loc in FONT_FACES:
            ff += f'@font-face{{font-family:{fam};font-weight:{w};font-style:{st};src:url("{self.fonts[name]}")}}\n'
        pages = ""
        for k in ORDER:
            c = CHAPTERS[k]
            bg = self.tab_svg(k)
            pages += (f'@page ch{k}{{background:url("{bg}") no-repeat -{CONTENT_L}mm -{TOP}mm;background-size:{PAGE_W}mm {PAGE_H}mm;'
                      f'@top-left-corner{{color:{c["dark"]}}}}}\n'
                      f'section.ch{k}{{page:ch{k}}}\n'
                      f'.ch{k} .kick,.ch{k} h2 .n,.ch{k} .pk,.ch{k} .icn,.ch{k} .fn,.ch{k} .ml,.ch{k} .ck,.ch{k} .ikick{{color:{c["dark"]}}}\n'
                      f'.ch{k} .kick.g,.ch{k} .ml{{color:{INK2}}}\n'
                      f'.ch{k} .onum{{color:{c["base"]}}}\n'
                      f'.ch{k} .orule{{border-top-color:{RULE}}} .ch{k} .orule::before{{background:{c["base"]}}}\n'
                      f'.ch{k} .gs{{background:{c["t10"]};border-top-color:{c["base"]}}}\n'
                      f'.ch{k} .card{{background:{c["t10"]}}}\n'
                      f'.ch{k} .mk,.ch{k} .sq,.ch{k} .bar td.s0{{background:{c["dark"]}}}\n'
                      f'.ch{k} .bar td.s1{{background:{c["t30"]}}} .ch{k} .bar td.s2{{background:{c["base"]}}}\n'
                      f'.ch{k} .bar td.opt{{border-color:{c["base"]}}}\n'
                      f'.ch{k} .ci{{border-color:{c["base"]}}}\n'
                      f'.ch{k} .ail{{border-top-color:{c["base"]}}}\n'
                      f'.ch{k} .ihead{{border-bottom-color:{RULE}}} .ch{k} .ihead::after{{background:{c["base"]}}}\n'
                      f'.ch{k} .ikick svg{{color:{c["dark"]}}}\n'
                      f'.ch{k} .dur{{color:{c["dark"]}}}\n')
        cover_bg = self.tab_svg("I", all_tabs=True)
        # JetBrains Mono carries the signs Fira Sans and Literata lack (■, ●); every text stack falls back to it.
        body = f'''
@page{{size:{PAGE_W}mm {PAGE_H}mm;margin:{TOP}mm {M_OUT}mm {BOTTOM}mm {CONTENT_L}mm;
 @top-left-corner{{content:string(chap,first);font:600 9pt HbSans;padding-left:{M_OUT}mm;text-align:left;vertical-align:bottom;padding-bottom:7.6mm}}
 @top-right{{content:string(sec,first);font:400 9pt HbSans;color:{INK2};text-align:right;vertical-align:bottom;padding-bottom:7.6mm}}
 @bottom-left-corner{{content:counter(page);font:700 9.5pt HbSans;color:{INK};padding-left:{M_OUT}mm;text-align:left;vertical-align:top;padding-top:6mm}}
 @bottom-left{{content:"ATELIER · Handbuch für Lehrkräfte";font:400 9pt HbSans;color:{INK2};text-align:left;vertical-align:top;padding-top:6.2mm}}
 @footnote{{border-top:0.25mm solid {RULE};padding-top:1.8mm;margin-top:2.5mm;max-width:100%}}
}}
span.hbfn{{float:footnote;font:400 8pt/11pt HbSans;color:{INK2};hyphens:auto}}
::footnote-call{{content:counter(footnote);font:600 6.5pt/0 HbSans;vertical-align:super}}
::footnote-marker{{content:counter(footnote) ". ";font:600 8pt/11pt HbSans;color:{INK}}}
@page cover{{margin:0;
 @top-left-corner{{content:none}} @top-right{{content:none}} @bottom-left-corner{{content:none}} @bottom-left{{content:none}}}}
@page front{{@top-left-corner{{content:none}} @top-right{{content:none}}}}
{pages}
html{{font-family:HbSerifText,serif;font-size:10pt;line-height:14pt;color:{INK};hyphens:auto;-webkit-hyphens:auto;hyphenate-character:"-"}}
body{{margin:0}}
p{{margin:0 0 2.2mm 0;orphans:2;widows:2}}
b{{font-family:HbSans,sans-serif;font-weight:600;font-size:0.98em}}
em{{font-style:italic}}
code{{font-family:HbMono,monospace;font-size:0.84em;background:#EEF0F3;padding:0 0.6mm;hyphens:none}}
a{{color:inherit;text-decoration:none}}
h1,h2,h3,h4{{bookmark-level:none}}
.kick{{font:600 8.5pt/11pt HbSans;letter-spacing:0.08em;text-transform:uppercase}}
.kick.g{{color:{INK2}}}
.cols{{columns:2;column-gap:{GUT}mm;column-fill:balance;margin:0 0 3mm 0}}
/* cover */
section.cover{{page:cover;position:relative;width:{PAGE_W}mm;height:{PAGE_H}mm;overflow:hidden}}
.cover .band{{position:absolute;left:0;top:0;width:{PAGE_W}mm;background:#080A0B}}
.cover .hero{{position:absolute;left:0;top:0;width:{PAGE_W}mm}}
.ctab{{position:absolute;left:{PAGE_W - 9}mm;width:9mm;color:#fff;font:700 12pt HbSans;text-align:center}}
.cover .lab{{position:absolute;left:{M_OUT}mm;top:8mm;height:5.2mm}}
.cover .cl{{position:absolute;left:{M_OUT}mm;width:150mm}}
.cover .ctitle{{font:700 30pt/34pt HbSans;margin:0 0 3mm 0;color:{INK};letter-spacing:-0.01em;bookmark-level:none}}
.cover .cver{{font:400 10pt/13pt HbSans;color:{INK2};margin:0}}
.cover .clogos{{position:absolute;left:{M_OUT}mm;top:{PAGE_H - 48}mm;width:150mm}}
.cover .clogos img{{margin-right:7mm;vertical-align:middle}}
.cover .cfund{{position:absolute;left:{M_OUT}mm;top:{PAGE_H - 30}mm;width:150mm;font:400 8.5pt/11.5pt HbSans;color:{INK2}}}
.cover .cfund p{{margin:0}}
.cover .creg{{position:absolute;left:{CONTENT_L + COL_W + GUT}mm;width:{COL_W}mm}}
.rg{{display:table;table-layout:fixed;width:100%;border-top:0.3mm solid #E6E8EC;padding:1.6mm 0}}
.rbc{{display:table-cell;width:7mm;vertical-align:middle}}
.rt{{display:table-cell;vertical-align:middle;padding-left:3.5mm}}
.rb{{width:7mm;height:7mm;color:#fff;font:700 9.5pt/7mm HbSans;text-align:center;display:block}}
.rn{{font:600 11pt/13pt HbSans;color:{INK}}}
.rs{{font:400 8.5pt/11pt HbSans;color:{INK2}}}
/* front + toc */
section.front,section.tocp{{page:front;break-before:page;position:relative}}
.flabel{{position:absolute;left:-{HANG}mm;top:0;width:{MCOL}mm;text-align:right;font:600 15pt/19.5pt HbSans;color:{INK};hyphens:manual}}
.front-cols p{{font-size:10pt}}
.toc{{columns:2;column-gap:{GUT}mm}}
.t1{{display:table;table-layout:fixed;width:100%;font:600 10.5pt/14pt HbSans;margin:3.4mm 0 1mm 0;break-inside:avoid;break-after:avoid}}
.t1:first-child{{margin-top:0}}
.t1>*,.t2>*{{display:table-cell;vertical-align:top}}
.tsq{{width:2.6mm;height:2.6mm;border-top:1.2mm solid #fff;border-bottom:1.2mm solid #fff;box-sizing:content-box}}
.t1 .tt{{padding-left:2.5mm}}
.t2{{display:table;table-layout:fixed;width:100%;font:400 9pt/12.2pt HbSans;margin:0 0 0.6mm 0;break-inside:avoid}}
.tn{{width:13.5mm;font-weight:600;padding-left:5.1mm;box-sizing:border-box}}
.tp{{width:9mm;text-align:right}}
.tp a.pg::after{{content:target-counter(attr(href),page);color:{INK2};font-weight:400}}
/* chapter opener */
section.chapter{{break-before:page}}
.opener{{display:table;margin-left:-{HANG}mm;width:{PAGE_W - 2 * M_OUT}mm;table-layout:fixed;margin-bottom:0}}
.opener>div{{display:table-cell;vertical-align:top}}
.onum{{width:{MCOL}mm;font:700 92pt/72pt HbSans;text-align:right;padding-right:{GUT}mm;letter-spacing:-0.03em}}
.otitle{{width:{COL_W}mm;padding-right:{GUT}mm}}
.oh{{font:700 36pt/40pt HbSans;margin:1.5mm 0 0 0;color:{INK};string-set:chap attr(data-rh),sec "";bookmark-level:1;bookmark-label:attr(data-bm)}}
.oh.long{{font-size:26pt;line-height:30pt}}
.osub{{font:italic 400 15pt/20pt HbSerifDisplay;color:#3D424B;margin:2mm 0 0 0;hyphens:manual}}
.olist{{padding-top:0.5mm}}
.ic{{display:table;width:100%;font:400 9pt/12pt HbSans;margin-top:1.1mm}}
.ic>span{{display:table-cell}}
.icn{{width:9mm;font-weight:600}}
.orule{{margin:6mm 0 6mm -{HANG}mm;width:{PAGE_W - 2 * M_OUT}mm;border-top:0.3mm solid {RULE};position:relative}}
.orule::before{{content:"";position:absolute;left:0;top:-0.9mm;width:{MCOL}mm;height:1.5mm}}
/* headings */
h2.h2{{position:relative;margin:6mm 0 3.5mm 0;font:600 15pt/19.5pt HbSans;color:{INK};string-set:sec attr(data-rh);break-after:avoid;bookmark-level:2;bookmark-label:attr(data-rh)}}
h2.h2 .n{{position:absolute;left:-{HANG}mm;width:{MCOL}mm;text-align:right}}
h2.h2.brk{{break-before:page;margin-top:0}}
.opener+.orule+h2.h2{{margin-top:0}}
h3.h3{{font:600 11.5pt/15pt HbSans;margin:4mm 0 1.6mm 0;break-after:avoid;color:{INK}}}
.cols>h3.h3:first-child{{margin-top:0}}
/* lists */
.item{{margin:0 0 2.6mm 0}}
.ih{{font:600 10pt/13.5pt HbSans;margin:0 0 0.8mm 0;break-after:avoid}}
.ih .sq{{display:inline-block;width:1.7mm;height:1.7mm;margin-right:2mm;vertical-align:0.4mm}}
.item p{{margin:0}}
.item.num .ih .mk{{margin-right:2mm}}
.mk{{display:inline-block;width:4.6mm;height:4.6mm;border-radius:2.3mm;color:#fff;font:700 7.8pt/4.6mm HbSans;text-align:center;vertical-align:0.1mm}}
.mk.s{{width:4mm;height:4mm;border-radius:2mm;font-size:7pt;line-height:4mm}}
.bul{{position:relative;padding-left:4.5mm;margin:0 0 1.6mm 0}}
.bul .sq{{position:absolute;left:0.4mm;top:1.85mm;width:1.5mm;height:1.5mm}}
.bul.sub{{margin-left:4.5mm}}
.bul .ci{{position:absolute;left:0.4mm;top:1.75mm;width:1.2mm;height:1.2mm;border:0.3mm solid;border-radius:1mm}}
.nbul{{position:relative;padding-left:6.5mm;margin:0 0 1.8mm 0}}
.nbul .mk{{position:absolute;left:0;top:0.4mm}}
.nbul p{{margin:0}}
.nbul.sub{{margin-left:6.5mm}}
.ind{{margin-left:4.5mm}}
.lit{{padding-left:5mm;text-indent:-5mm;margin:0 0 0.8mm 0;font-size:9.5pt;line-height:13.5pt;overflow-wrap:anywhere}}
.litnote{{margin:0 0 3mm 5mm;font:400 8.8pt/12pt HbSans;color:{INK2}}}
/* grundsatz + ailit */
.gs{{border-top:0.9mm solid;padding:2.6mm 3.4mm 3mm 3.4mm;margin:1mm 0 3.6mm 0;break-inside:avoid}}
.gs .kick{{margin-bottom:1.2mm}}
.gs p{{font:italic 400 11.5pt/15.5pt HbSerifDisplay;margin:0;hyphens:manual}}
.ail{{border-top:0.4mm solid;padding:1.6mm 0 0 0;margin:2mm 0 3.6mm 0;font:400 9pt/12.5pt HbSans;color:{INK};break-inside:avoid}}
.ail .kick{{margin-right:1.5mm}}
/* figures */
figure.fig{{display:table;margin:3mm 0 5mm -{HANG}mm;width:{PAGE_W - 2 * M_OUT}mm;table-layout:fixed;break-inside:avoid}}
figure.fig>.cap{{display:table-cell;width:{MCOL}mm;padding-right:{GUT}mm;vertical-align:top}}
figure.fig>.im{{display:table-cell;vertical-align:top}}
figure.fig img{{display:block}}
figure.fig.below{{display:block;margin-left:0;width:auto}}
figure.fig.below>.im{{display:block}}
figure.fig.below>.cap{{display:block;padding:2mm 0 0 0}}
.cap{{font:400 9pt/12.5pt HbSans;color:{INK2};hyphens:auto}}
.fn{{font-weight:600}}
.fl{{font-weight:600;color:{INK}}}
/* example cards */
.card{{position:relative;margin:3mm -4mm 5mm -{HANG + 4}mm;padding:4mm 4mm 4.5mm {HANG + 4}mm;break-inside:avoid;box-decoration-break:clone}}
.card .meta{{position:absolute;left:4mm;top:4mm;width:{MCOL}mm}}
.ck{{font:600 8.5pt/11pt HbSans;letter-spacing:0.08em;text-transform:uppercase}}
.ct{{font:600 13pt/17pt HbSans;margin:0.6mm 0 2.4mm 0;color:{INK};bookmark-level:none}}
.cbody{{columns:2;column-gap:{GUT}mm}}
.cbody p{{margin:0 0 2.2mm 0}}
.ml{{font:600 8.5pt/11pt HbSans;letter-spacing:0.08em;text-transform:uppercase;margin:0 0 0.8mm 0}}
.ml.sp{{margin-top:3.2mm}}
.mr{{font:400 9.5pt/12.5pt HbSans;color:{INK}}}
.dur{{font:600 9.5pt/12.5pt HbSans;margin-top:0.6mm}}
.dur svg{{width:3.2mm;height:3.2mm;vertical-align:-0.5mm;margin-right:1.2mm}}
.mf{{font:400 9pt/12.5pt HbSans;color:{INK}}}
.sched{{margin-top:2.4mm;break-inside:avoid}}
.ct{{break-after:avoid}}
.sched .ml{{margin-bottom:1.2mm}}
.bar{{width:{CONTENT_W}mm;table-layout:fixed;border-collapse:collapse;margin:0 0 2mm 0}}
.bar td{{height:5.4mm;padding:0;border-right:0.7mm solid #FFFFFF;font:600 8pt/5.4mm HbSans;white-space:nowrap;overflow:hidden;color:{INK}}}
.bar td span{{padding-left:1.6mm}}
.bar td.s0{{color:#fff}}
.bar td.opt{{background:#fff;border:0.35mm dashed;border-right-style:dashed}}
.legend{{display:table;width:{CONTENT_W}mm;table-layout:fixed}}
.legend .lrow{{display:table-row}}
.legend .lg{{display:table-cell;font:400 8.8pt/12pt HbSans;padding:0 4mm 1.8mm 0;vertical-align:top}}
.legend .lg .mk{{float:left;margin:0.6mm 1.6mm 0 0}}
.stext{{font:400 9pt/12.5pt HbSans;margin:0}}
/* instruments */
.instrument{{}}
.ihead{{position:relative;display:table;width:{PAGE_W - 2 * M_OUT}mm;margin:0 0 4mm -{HANG}mm;padding-bottom:2.6mm;border-bottom:0.3mm solid;break-after:avoid}}
.ihead::after{{content:"";position:absolute;left:0;bottom:-0.9mm;width:{MCOL}mm;height:1.5mm}}
.itop{{break-inside:avoid}}
.card.split{{break-inside:auto}}
.ihead>div{{display:table-cell;vertical-align:bottom}}
.ikick{{width:{MCOL}mm;padding-right:{GUT}mm;text-align:right;font:600 8.5pt/11pt HbSans;letter-spacing:0.06em;text-transform:uppercase}}
.ikick svg{{width:5mm;height:5mm;display:block;margin:0 0 1.2mm auto}}
.ititle{{font:700 20pt/23pt HbSans;margin:0;color:{INK};bookmark-level:3;bookmark-label:content()}}
.isub{{font:italic 400 9.5pt/12.5pt HbSans;color:{INK2};margin:0.6mm 0 0 0}}
table.core{{margin-left:-{HANG}mm;width:{PAGE_W - 2 * M_OUT}mm;border-collapse:collapse;table-layout:fixed;break-inside:avoid;margin-bottom:3mm}}
table.core td{{vertical-align:top;padding:0}}
table.core td.cl{{width:{MCOL + GUT + COL_W}mm}}
table.core td.gap{{width:{GUT}mm}}
table.core td.cr{{width:{COL_W}mm}}
.hfig{{margin:0}}
.hfig img{{display:block;margin-bottom:2mm}}
.part{{margin:0 0 3mm 0}}
.pk{{font:600 8.5pt/11pt HbSans;letter-spacing:0.08em;text-transform:uppercase;margin:0 0 1mm 0;break-after:avoid}}
.part p{{margin:0 0 1.6mm 0}}
.stolper{{background:#F4F2EE;padding:2.4mm 3mm 2.6mm 3mm;margin:0 0 3mm 0;break-inside:avoid}}
.stolper .sk{{font:600 8.5pt/11pt HbSans;letter-spacing:0.08em;text-transform:uppercase;color:{INK};margin:0 0 1mm 0}}
.stolper .sk svg{{width:3.6mm;height:3.6mm;vertical-align:-0.7mm;margin-right:1.4mm}}
.stolper p{{margin:0}}
/* annex */
.matrix{{margin:2mm 0 3mm -{HANG}mm}}
.matrix img{{display:block}}
.mxnote{{font:italic 400 9pt/12.5pt HbSans;color:{INK2};margin-left:-{HANG}mm;width:{PAGE_W - 2 * M_OUT}mm}}
'''
        return ff + re.sub(r"\b(HbSans|HbSerifText|HbSerifDisplay)\b", r"\1,HbMono", body)


ICON_CLOCK = ('<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round">'
              '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/></svg>')
ICON_WARN = ('<svg viewBox="0 0 24 24" fill="none" stroke="#1A1C20" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">'
             '<path d="M12 3 2 20h20L12 3z"/><path d="M12 10v4"/><path d="M12 17.2v.01"/></svg>')
ICON_FLASK = ('<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round">'
              '<path d="M9 3h6"/><path d="M10 3v6l-5.5 9.5A1.7 1.7 0 0 0 6 21h12a1.7 1.7 0 0 0 1.5-2.5L14 9V3"/><path d="M7.5 15h9"/></svg>')


MM = 96 / 25.4


def _walk(b):
    yield b
    for c in getattr(b, "children", None) or []:
        yield from _walk(c)


def analyse(doc, managed: dict):
    """First-fragment geometry of managed elements, free space per page (mm) and the leading element per page."""
    top_lim, bot_lim = TOP * MM, (TOP + CONTENT_H) * MM
    first: dict = {}
    free: list[float] = []
    lead: list = []
    for pi, pg in enumerate(doc.pages):
        maxb = top_lim
        lead_tag = None
        for b in _walk(pg._page_box):
            el = getattr(b, "element", None)
            if el is None:
                continue
            if lead_tag is None and el.tag not in ("html", "body", "section") and b.position_y >= top_lim - 1:
                lead_tag = (el.tag, el.get("class") or "")
            eid = el.get("id")
            if eid in managed and eid not in first:
                first[eid] = {"page": pi, "y": b.position_y / MM, "h": b.margin_height() / MM, "box": b}
            if el.tag == "section":
                for ch in b.children:
                    ce = getattr(ch, "element", None)
                    kids = ch.children if (ce is not None and (ce.get("class") or "") == "instrument") else [ch]
                    for k in kids:
                        if k.position_y >= top_lim - 1:
                            maxb = max(maxb, min(k.position_y + k.margin_height(), bot_lim))
        free.append((bot_lim - maxb) / MM)
        lead.append(lead_tag)
    return first, free, lead


def content_h(box) -> float:
    """Height of the in-flow content of a (table-cell) box: lowest line/replaced box minus the box top."""
    top = box.position_y
    bot = top
    for b in _walk(box):
        name = type(b).__name__
        if name == "LineBox" or "Replaced" in name:
            bot = max(bot, b.position_y + b.margin_height())
    return (bot - top) / MM


def sub_height(box, tag: str, cls: str | None = None) -> float:
    best = 0.0
    for b in _walk(box):
        el = getattr(b, "element", None)
        if el is not None and el.tag == tag and (cls is None or el.get("class") == cls):
            best = max(best, b.margin_height() / MM)
    return best


def _cell_parts(box):
    cl = cr = 0.0
    parts = []
    for b in _walk(box):
        el = getattr(b, "element", None)
        if el is None:
            continue
        c = el.get("class")
        if c == "cl" and not cl:
            cl = content_h(b)
        elif c == "cr" and not cr:
            cr = content_h(b)
            for ch in b.children:
                for b3 in _walk(ch):
                    e3 = getattr(b3, "element", None)
                    if e3 is not None and e3.get("class") in ("part", "stolper"):
                        parts.append(b3.margin_height() / MM)
                        break
    return cl, cr, parts


def _following_items(fig_box):
    """Single-column heights (mm) of the items in the multi-column block that follows the figure."""
    par = None
    # find parent box (section or instrument wrapper) that contains fig_box as a direct child
    return list(_FOLLOW.get(id(fig_box), []))


_FOLLOW: dict = {}


def index_following(doc):
    _FOLLOW.clear()
    for pg in doc.pages:
        for b in _walk(pg._page_box):
            kids = getattr(b, "children", None) or []
            for i, ch in enumerate(kids):
                el = getattr(ch, "element", None)
                if el is not None and el.tag == "figure" and i + 1 < len(kids):
                    nx = kids[i + 1]
                    ne = getattr(nx, "element", None)
                    if ne is not None and (ne.get("class") or "") == "cols":
                        hs = []
                        for col in nx.children:
                            for it in col.children if getattr(col, "element", None) is ne else [col]:
                                hs.append(it.margin_height() / MM)
                        _FOLLOW[id(ch)] = hs


def fit_pass(first, free, lead, managed, fig_h, split_cards, right_k, defer) -> int:
    changes = 0
    for eid, g in sorted(first.items(), key=lambda kv: (kv[1]["page"], kv[1]["y"])):
        pg = g["page"]
        if pg == 0:
            continue
        offset = g["y"] - TOP
        if offset > 1.5:
            # only a heading may stand above the element on this page
            if offset > 16 or not lead[pg] or lead[pg][0] not in ("h2", "h3"):
                continue
        F = free[pg - 1] - max(0.0, offset)
        m = managed[eid]
        if m["kind"] == "card":
            if F >= max(60.0, m.get("meta_h", 40.0) + 22.0) and eid not in split_cards:
                split_cards.add(eid)
                changes += 1
            continue
        if F < 35:
            continue
        H = g["h"]
        if m["kind"] == "fig":
            capbox = next((b for b in _walk(g["box"]) if getattr(b, "element", None) is not None
                           and b.element.tag == "figcaption"), None)
            cap = content_h(capbox) if capbox is not None else 0.0
            below = "below" in (g["box"].element.get("class") or "")
            body = (m["h"] + cap) if below else max(m["h"], cap)
            over = H - body
            cand = F - 1.5 - over
            if not below and cand < cap:
                cand = F - 1.5 - over - m["capb"]
            elif below:
                cand = F - 1.5 - over - cap
            if cand >= max(0.78 * m["orig"], 45.0) and cand < m["h"] - 0.3:
                fig_h[eid] = cand
                changes += 1
                continue
            # float the figure behind the following text that fits into the gap
            if eid not in defer and F >= 30:
                heights = _following_items(g["box"])
                tot, k = 0.0, 0
                for hh in heights:
                    if tot + hh > 2 * F - 6:
                        break
                    tot += hh
                    k += 1
                if k > 0 and tot >= F * 0.8:
                    defer[eid] = k
                    changes += 1
                    continue
            if cand >= max(0.6 * m["orig"], 45.0) and cand < m["h"] - 0.3:
                fig_h[eid] = cand
                changes += 1
        elif m["kind"] == "instr":
            cl, cr, parts = _cell_parts(g["box"])
            if not parts:
                continue
            over = H - max(cl, cr)
            target = F - 1.5 - over
            pad = max(0.0, cr - sum(parts))
            floor = max(0.5 * m["orig"], 50.0)
            for k in range(len(parts), 0, -1):
                if sum(parts[:k]) + pad > target:
                    continue
                img = m["h"] - max(0.0, cl - target) - 0.5
                if img >= floor:
                    if k < len(parts) or img < m["h"] - 0.3:
                        right_k[eid] = k
                        fig_h[m["fid"]] = min(m["h"], img)
                        changes += 1
                break
    return changes


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--handbook-dir", type=Path, required=True)
    ap.add_argument("--platform", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--html", type=Path)
    ap.add_argument("--passes", type=int, default=5)
    args = ap.parse_args(argv)
    args.handbook_dir = args.handbook_dir.resolve()
    work = args.out.parent.resolve() / "_work"
    work.mkdir(parents=True, exist_ok=True)
    import weasyprint
    fig_h: dict = {}
    split_cards: set = set()
    right_k: dict = {}
    defer: dict = {}
    fonts = prepare_fonts(work)
    _hn_fetcher = _make_print_url_fetcher(max_width=1380, jpeg_quality=74, subsampling=2)
    for pas in range(args.passes + 1):
        r = Renderer(args.handbook_dir / "HANDBUCH.md", args.platform, args.handbook_dir, work, fig_h, split_cards, right_k,
                     defer, fonts)
        doc_html = r.build_html()
        doc = weasyprint.HTML(string=doc_html, base_url=args.handbook_dir.resolve().as_uri() + '/', url_fetcher=_hn_fetcher).render()
        first, free, lead = analyse(doc, r.managed)
        index_following(doc)
        changes = fit_pass(first, free, lead, r.managed, fig_h, split_cards, right_k, defer) if pas < args.passes else 0
        print(f"pass {pas}: pages={len(doc.pages)} changes={changes}", flush=True)
        if not changes:
            break
    if args.html:
        args.html.write_text(doc_html, "utf-8")
    sha = hashlib.sha256((args.handbook_dir / "HANDBUCH.md").read_bytes()).hexdigest()
    doc.metadata.title = r.platform["handbook_header"]["title_de"]
    doc.metadata.authors = ["UCDCAE AI LAB · UNESCO Chair in Digital Culture and Arts in Education (FAU Erlangen-Nürnberg)"]
    doc.metadata.keywords = ["ATELIER", "Handbuch", f"ssot_sha256:{sha}"]
    doc.write_pdf(str(args.out))
    print(f"pages={len(doc.pages)} figures={r.fig_count} -> {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
