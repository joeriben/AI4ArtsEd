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

ICON_TOKEN_RE = re.compile(r"\{\{icon:([a-z0-9_]+)\}\}")

_LORA_GRID_PATHS = "".join(
    f'<path d="{d}" opacity="0.5" stroke-width="1.9"/>'
    for d in [
        "M 32.00 30.08 L 4.48 43.84",
        "M 32.00 30.08 L 59.52 43.84",
        "M 38.88 33.52 L 11.36 47.28",
        "M 25.12 33.52 L 52.64 47.28",
        "M 45.76 36.96 L 18.24 50.72",
        "M 18.24 36.96 L 45.76 50.72",
        "M 52.64 40.40 L 25.12 54.16",
        "M 11.36 40.40 L 38.88 54.16",
        "M 59.52 43.84 L 32.00 57.60",
        "M 4.48 43.84 L 32.00 57.60",
    ]
)
_LORA_NET_PATHS = "".join(
    f'<path d="{d}"/>'
    for d in [
        "M 32.00 7.04 L 30.28 7.90 L 28.56 8.76 L 26.84 9.62 L 25.12 10.48 L 23.40 11.34 L 21.68 12.20 L 19.96 13.06 L 18.24 13.92 L 16.52 14.78 L 14.80 15.64 L 13.08 16.50 L 11.36 17.36 L 9.64 18.22 L 7.92 19.08 L 6.20 19.94 L 4.48 20.80",
        "M 32.00 7.04 L 33.72 7.90 L 35.44 8.76 L 37.16 9.62 L 38.88 10.48 L 40.60 11.34 L 42.32 12.20 L 44.04 13.06 L 45.76 13.92 L 47.48 14.78 L 49.20 15.64 L 50.92 16.50 L 52.64 17.36 L 54.36 18.22 L 56.08 19.08 L 57.80 19.94 L 59.52 20.80",
        "M 38.88 10.48 L 37.16 11.66 L 35.44 12.82 L 33.72 13.97 L 32.00 15.07 L 30.28 16.13 L 28.56 17.15 L 26.84 18.10 L 25.12 18.99 L 23.40 19.82 L 21.68 20.59 L 19.96 21.30 L 18.24 21.95 L 16.52 22.57 L 14.80 23.14 L 13.08 23.70 L 11.36 24.24",
        "M 25.12 10.48 L 26.84 11.66 L 28.56 12.82 L 30.28 13.97 L 32.00 15.07 L 33.72 16.13 L 35.44 17.15 L 37.16 18.10 L 38.88 19.01 L 40.60 19.88 L 42.32 20.74 L 44.04 21.60 L 45.76 22.45 L 47.48 23.21 L 49.20 23.81 L 50.92 24.25 L 52.64 24.61",
        "M 45.76 13.92 L 44.04 15.23 L 42.32 16.52 L 40.60 17.79 L 38.88 19.01 L 37.16 20.20 L 35.44 21.36 L 33.72 22.49 L 32.00 23.57 L 30.28 24.52 L 28.56 25.27 L 26.84 25.81 L 25.12 26.21 L 23.40 26.56 L 21.68 26.92 L 19.96 27.30 L 18.24 27.69",
        "M 18.24 13.92 L 19.96 15.23 L 21.68 16.52 L 23.40 17.78 L 25.12 18.99 L 26.84 20.14 L 28.56 21.23 L 30.28 22.32 L 32.00 23.57 L 33.72 25.39 L 35.44 28.35 L 37.16 32.76 L 38.88 37.96 L 40.60 42.09 L 42.32 43.20 L 44.04 40.91 L 45.76 36.78",
        "M 52.64 17.36 L 50.92 18.54 L 49.20 19.73 L 47.48 20.97 L 45.76 22.45 L 44.04 24.55 L 42.32 27.83 L 40.60 32.56 L 38.88 37.96 L 37.16 42.18 L 35.44 43.36 L 33.72 41.27 L 32.00 37.48 L 30.28 34.02 L 28.56 31.96 L 26.84 31.24 L 25.12 31.30",
        "M 11.36 17.36 L 13.08 18.54 L 14.80 19.70 L 16.52 20.85 L 18.24 21.95 L 19.96 23.02 L 21.68 24.04 L 23.40 25.07 L 25.12 26.21 L 26.84 27.76 L 28.56 30.13 L 30.28 33.54 L 32.00 37.48 L 33.72 40.63 L 35.44 41.60 L 37.16 40.18 L 38.88 37.49",
        "M 59.52 20.80 L 57.80 21.66 L 56.08 22.54 L 54.36 23.47 L 52.64 24.61 L 50.92 26.24 L 49.20 28.81 L 47.48 32.52 L 45.76 36.78 L 44.04 40.18 L 42.32 41.30 L 40.60 39.99 L 38.88 37.49 L 37.16 35.31 L 35.44 34.24 L 33.72 34.17 L 32.00 34.69",
        "M 4.48 20.80 L 6.20 21.66 L 7.92 22.52 L 9.64 23.38 L 11.36 24.24 L 13.08 25.10 L 14.80 25.96 L 16.52 26.82 L 18.24 27.69 L 19.96 28.56 L 21.68 29.46 L 23.40 30.37 L 25.12 31.30 L 26.84 32.21 L 28.56 33.07 L 30.28 33.89 L 32.00 34.69",
    ]
)
_D_PLUS = "M440-440H200v-80h240v-240h80v240h240v80H520v240h-80v-240Z"

# Print-calibrated vector SVGs on pure white paper (#FFFFFF):
# (viewBox, inner_markup, mode_dict)
PDF_ICON_SPECS: dict[str, tuple[str, str, dict]] = {
    "home": ("0 -960 960 960", '<path d="M240-200h120v-240h240v240h120v-360L480-740 240-560v360Zm-80 80v-480l320-240 320 240v480H520v-240h-80v240H160Zm320-350Z"/>', {}),
    "nav_together": ("0 -960 960 960", '<path d="M40-160v-160q0-34 23.5-57t56.5-23h131q20 0 38 10t29 27q29 39 71.5 61t90.5 22q49 0 91.5-22t70.5-61q13-17 30.5-27t36.5-10h131q34 0 57 23t23 57v160H640v-91q-35 25-75.5 38T480-200q-43 0-84-13.5T320-252v92H40Zm440-160q-38 0-72-17.5T351-386q-17-25-42.5-39.5T253-440q22-37 93-58.5T480-520q63 0 134 21.5t93 58.5q-29 0-55 14.5T609-386q-22 32-56 49t-73 17ZM160-440q-50 0-85-35t-35-85q0-51 35-85.5t85-34.5q51 0 85.5 34.5T280-560q0 50-34.5 85T160-440Zm640 0q-50 0-85-35t-35-85q0-51 35-85.5t85-34.5q51 0 85.5 34.5T920-560q0 50-34.5 85T800-440ZM480-560q-50 0-85-35t-35-85q0-51 35-85.5t85-34.5q51 0 85.5 34.5T600-680q0 50-34.5 85T480-560Z"/>', {}),
    "nav_challenge": ("0 -960 960 960", '<path d="M160-360q-50 0-85-35t-35-85q0-50 35-85t85-35v-80q0-33 23.5-56.5T240-760h120q0-50 35-85t85-35q50 0 85 35t35 85h120q33 0 56.5 23.5T800-680v80q50 0 85 35t35 85q0 50-35 85t-85 35v160q0 33-23.5 56.5T720-120H240q-33 0-56.5-23.5T160-200v-160Zm200-80q25 0 42.5-17.5T420-500q0-25-17.5-42.5T360-560q-25 0-42.5 17.5T300-500q0 25 17.5 42.5T360-440Zm240 0q25 0 42.5-17.5T660-500q0-25-17.5-42.5T600-560q-25 0-42.5 17.5T540-500q0 25 17.5 42.5T600-440ZM320-280h320v-80H320v80Zm-80 80h480v-480H240v480Zm240-240Z"/>', {}),
    "nav_flow": ("0 -960 960 960", '<path d="M750-614q-27 27-62 41t-70 14q-35 0-69-13.5T488-614l-75-75q-15-15-34-22.5t-39-7.5q-20 0-39 7.5T267-689l-75 75-57-57 75-75q27-27 61-40.5t69-13.5q35 0 68.5 13.5T469-746l75 75q16 16 35 23.5t39 7.5q20 0 39.5-7.5T693-671l75-75 57 57-75 75Zm0 200q-27 27-61.5 40.5T619-360q-35 0-69.5-13.5T488-414l-75-75q-15-15-34-22.5t-39-7.5q-20 0-39 7.5T267-489l-75 75-57-56 75-76q27-27 61-40.5t69-13.5q35 0 68.5 13.5T469-546l75 75q16 16 35 23.5t39 7.5q20 0 39.5-7.5T693-471l75-75 57 57-75 75Zm-1 200q-27 27-61 40.5T619-160q-35 0-69.5-13.5T488-214l-76-75q-15-15-34-22.5t-39-7.5q-20 0-39 7.5T266-289l-75 75-56-56 75-76q27-27 61-40.5t69-13.5q35 0 68.5 13.5T469-346l75 75q16 16 35.5 23.5T619-240q20 0 39-7.5t35-23.5l75-75 56 57-75 75Z"/>', {}),
    "nav_lab": ("0 -960 960 960", '<path d="M200-120v-80h200v-80q-83 0-141.5-58.5T200-480q0-61 33.5-111t90.5-73q8-34 35.5-55t62.5-21l-22-62 38-14-14-36 76-28 12 38 38-14 110 300-38 14 14 38-76 28-12-38-38 14-24-66q-15 14-34.5 21t-39.5 5q-22-2-41-13.5T338-582q-27 16-42.5 43T280-480q0 50 35 85t85 35h320v80H520v80h240v80H200Zm346-458 36-14-68-188-38 14 70 188Zm-126-22q17 0 28.5-11.5T460-640q0-17-11.5-28.5T420-680q-17 0-28.5 11.5T380-640q0 17 11.5 28.5T420-600Zm126 22Zm-126-62Zm0 0Z"/>', {}),
    "nav_canvas": ("0 0 24 24", '<path d="M22 11V3h-7v3H9V3H2v8h7V8h2v10h4v3h7v-8h-7v3h-2V8h2v3z"/>', {}),
    "help_mask": ("0 -960 960 960", '<path d="M760-660q17 0 28.5-11.5T800-700q0-17-11.5-28.5T760-740q-17 0-28.5 11.5T720-700q0 17 11.5 28.5T760-660Zm-160 0q17 0 28.5-11.5T640-700q0-17-11.5-28.5T600-740q-17 0-28.5 11.5T560-700q0 17 11.5 28.5T600-660Zm-20 136h200q0-35-30.5-55.5T680-600q-39 0-69.5 20.5T580-524ZM110-150q-70-70-70-170v-280h480v280q0 100-70 170T280-80q-100 0-170-70Zm283-57q47-47 47-113v-200H120v200q0 66 47 113t113 47q66 0 113-47Zm287-153q-26 0-51.5-5.5T580-382v-94q22 17 47.5 26.5T680-440q66 0 113-47t47-113v-200H520v140h-80v-220h480v280q0 100-70 170t-170 70Zm-480-20q17 0 28.5-11.5T240-420q0-17-11.5-28.5T200-460q-17 0-28.5 11.5T160-420q0 17 11.5 28.5T200-380Zm188.5-11.5Q400-403 400-420t-11.5-28.5Q377-460 360-460t-28.5 11.5Q320-437 320-420t11.5 28.5Q343-380 360-380t28.5-11.5Zm-39 127Q380-285 380-320H180q0 35 30.5 55.5T280-244q39 0 69.5-20.5ZM280-340Zm400-280Z"/>', {"color": "#2B5F8C"}),
    "settings_gear": ("0 -960 960 960", '<path d="m370-80-16-128q-13-5-24.5-12T307-235l-119 50L78-375l103-78q-1-7-1-13.5v-27q0-6.5 1-13.5L78-585l110-190 119 50q11-8 23-15t24-12l16-128h220l16 128q13 5 24.5 12t22.5 15l119-50 110 190-103 78q1 7 1 13.5v27q0 6.5-2 13.5l103 78-110 190-118-50q-11 8-23 15t-24 12L590-80H370Zm70-80h79l14-106q31-8 57.5-23.5T639-327l99 41 39-68-86-65q5-14 7-29.5t2-31.5q0-16-2-31.5t-7-29.5l86-65-39-68-99 42q-22-23-48.5-38.5T533-694l-13-106h-79l-14 106q-31 8-57.5-23.5T321-633l-99-41-39 68 86 64q-5 15-7 30t-2 32q0 16 2 31t7 30l-86 65 39 68 99-42q22 23 48.5 38.5T427-266l13 106Zm42-180q58 0 99-41t41-99q0-58-41-99t-99-41q-59 0-99.5 41T342-480q0 58 40.5 99t99.5 41Zm-2-140Z"/>', {}),
    "voice": ("0 -960 960 960", '<path d="M560-131v-82q90-26 145-100t55-168q0-94-55-168T560-749v-82q124 28 202 125.5T840-481q0 127-78 224.5T560-131ZM120-360v-240h160l200-200v640L280-360H120Zm440 40v-322q47 22 73.5 66t26.5 96q0 51-26.5 94.5T560-320ZM400-606l-86 86H200v80h114l86 86v-252ZM300-480Z"/>', {}),
    "bg_swatch": ("0 0 16 16", '<circle cx="8" cy="8" r="5.5" fill="#1A1C20" fill-opacity="0.22" stroke="#1A1C20" stroke-width="1.5"/>', {"raw": True}),
    "plus_green": ("0 -960 960 960", f'<path d="{_D_PLUS}"/>', {"color": "#2E7D32"}),
    "plus": ("0 -960 960 960", f'<path d="{_D_PLUS}"/>', {}),
    "perspective_yellow": ("0 -960 960 960", '<path d="M480-60q-50 0-85-35t-35-85q0-50 35-85t85-35q50 0 85 35t35 85q0 50-35 85t-85 35Zm0-80q17 0 28.5-11.5T520-180q0-17-11.5-28.5T480-220q-17 0-28.5 11.5T440-180q0 17 11.5 28.5T480-140Zm-260-70q-50 0-85-35t-35-85q0-50 35-85t85-35q50 0 85 35t35 85q0 50-35 85t-85 35Zm520 0q-50 0-85-35t-35-85q0-50 35-85t85-35q50 0 85 35t35 85q0 50-35 85t-85 35Zm-520-80q17 0 28.5-11.5T260-330q0-17-11.5-28.5T220-370q-17 0-28.5 11.5T180-330q0 17 11.5 28.5T220-290Zm520 0q17 0 28.5-11.5T780-330q0-17-11.5-28.5T740-370q-17 0-28.5 11.5T700-330q0 17 11.5 28.5T740-290ZM220-510q-50 0-85-35t-35-85q0-50 35-85t85-35q50 0 85 35t35 85q0 50-35 85t-85 35Zm520 0q-50 0-85-35t-35-85q0-50 35-85t85-35q50 0 85 35t35 85q0 50-35 85t-85 35Zm-520-80q17 0 28.5-11.5T260-630q0-17-11.5-28.5T220-670q-17 0-28.5 11.5T180-630q0 17 11.5 28.5T220-590Zm520 0q17 0 28.5-11.5T780-630q0-17-11.5-28.5T740-670q-17 0-28.5 11.5T700-630q0 17 11.5 28.5T740-590Zm-260-70q-50 0-85-35t-35-85q0-50 35-85t85-35q50 0 85 35t35 85q0 50-35 85t-85 35Zm0-80q17 0 28.5-11.5T520-780q0-17-11.5-28.5T480-820q-17 0-28.5 11.5T440-780q0 17 11.5 28.5T480-740Z"/>', {"color": "#C67C00"}),
    "lora_purple": ("0 0 64 64", _LORA_GRID_PATHS + _LORA_NET_PATHS, {"stroke": True, "sw": 2.6, "color": "#5B34D6"}),
    "medium_image": ("0 0 24 24", '<rect x="3" y="4" width="18" height="16" rx="2"/><circle cx="8.5" cy="9.5" r="1.6"/><path d="M21 15.5 15.5 10 5 20.5"/>', {"stroke": True, "sw": 1.8}),
    "medium_video": ("0 0 24 24", '<rect x="3" y="5" width="18" height="14" rx="2"/><path d="M10 8.7 15.5 12 10 15.3Z" fill="#1A1C20" stroke="none"/>', {"stroke": True, "sw": 1.8}),
    "medium_sound": ("0 0 24 24", '<path d="M9 17.5V6l10-2v10"/><circle cx="6.5" cy="17.5" r="2.5"/><circle cx="16.5" cy="15.5" r="2.5"/>', {"stroke": True, "sw": 1.8}),
    "medium_object3d": ("0 0 24 24", '<path d="M12 2.8 20.5 7v10L12 21.2 3.5 17V7Z"/><path d="M3.5 7 12 11.6 20.5 7"/><path d="M12 11.6V21.2"/>', {"stroke": True, "sw": 1.8}),
    "medium_code": ("0 0 24 24", '<path d="M8.5 8 4.5 12l4 4"/><path d="M15.5 8l4 4-4 4"/><path d="M13.4 5.5 10.6 18.5"/>', {"stroke": True, "sw": 1.8}),
    "medium_text": ("0 0 24 24", '<path d="M4 6.5h16"/><path d="M4 11.5h16"/><path d="M4 16.5h10.5"/>', {"stroke": True, "sw": 1.8}),
    "play_triangle": ("0 0 24 24", '<polygon points="8,5.5 19,12 8,18.5"/>', {}),
    "stop_ring": ("0 0 24 24", '<circle cx="12" cy="12" r="8.2" fill="none" stroke="#1A1C20" stroke-opacity="0.32" stroke-width="2"/><path d="M12 3.8A8.2 8.2 0 0 1 20.2 12" fill="none" stroke="#1A1C20" stroke-width="2" stroke-linecap="round"/><rect x="9" y="9" width="6" height="6" rx="1" fill="#1A1C20"/>', {"raw": True}),
    "star": ("0 -960 960 960", '<path d="m354-287 126-76 126 77-33-144 111-96-146-13-58-136-58 135-146 13 111 97-33 143ZM233-120l65-281L80-590l288-25 112-265 112 265 288 25-218 189 65 281-247-149-247 149Zm247-350Z"/>', {}),
    "share": ("0 -960 960 960", '<path d="M680-80q-50 0-85-35t-35-85q0-6 3-28L282-392q-16 15-37 23.5t-45 8.5q-50 0-85-35t-35-85q0-50 35-85t85-35q24 0 45 8.5t37 23.5l281-164q-2-7-2.5-13.5T560-760q0-50 35-85t85-35q50 0 85 35t35 85q0 50-35 85t-85 35q-24 0-45-8.5T598-672L317-508q2 7 2.5 13.5t.5 14.5q0 8-.5 14.5T317-452l281 164q16-15 37-23.5t45-8.5q50 0 85 35t35 85q0 50-35 85t-85 35Zm0-80q17 0 28.5-11.5T720-200q0-17-11.5-28.5T680-240q-17 0-28.5 11.5T640-200q0 17 11.5 28.5T680-160ZM200-440q17 0 28.5-11.5T240-480q0-17-11.5-28.5T200-520q-17 0-28.5 11.5T160-480q0 17 11.5 28.5T200-440Zm480-280q17 0 28.5-11.5T720-760q0-17-11.5-28.5T680-800q-17 0-28.5 11.5T640-760q0 17 11.5 28.5T680-720Z"/>', {}),
    "download": ("0 -960 960 960", '<path d="M480-320 280-520l56-58 104 104v-326h80v326l104-104 56 58-200 200ZM240-160q-33 0-56.5-23.5T160-240v-120h80v120h480v-120h80v120q0 33-23.5 56.5T720-160H240Z"/>', {}),
    "print": ("0 -960 960 960", '<path d="M640-640v-120H320v120h-80v-200h480v200h-80Zm-480 80h640-640Zm560 100q17 0 28.5-11.5T760-500q0-17-11.5-28.5T720-540q-17 0-28.5 11.5T680-500q0 17 11.5 28.5T720-460Zm-80 260v-160H320v160h320Zm80 80H240v-160H80v-240q0-51 35-85.5t85-34.5h560q51 0 85.5 34.5T880-520v240H720v160Zm80-240v-160q0-17-11.5-28.5T760-560H200q-17 0-28.5 11.5T160-520v160h80v-80h480v80h80Z"/>', {}),
    "analyze": ("0 -960 960 960", '<path d="M440-240q116 0 198-81.5T720-520q0-116-82-198t-198-82q-117 0-198.5 82T160-520q0 117 81.5 198.5T440-240Zm0-120q-83 0-147.5-44.5T200-520q28-70 92.5-115T440-680q82 0 146.5 45T680-520q-29 71-93.5 115.5T440-360Zm0-60q55 0 101-26.5t72-73.5q-26-46-72-73t-101-27q-56 0-102 27t-72 73q26 47 72 73.5T440-420Zm0-40q25 0 42.5-17t17.5-43q0-25-17.5-42.5T440-580q-26 0-43 17.5T380-520q0 26 17 43t43 17Zm0 300q-75 0-140.5-28.5t-114-77q-48.5-48.5-77-114T80-520q0-74 28.5-139.5t77-114.5q48.5-49 114-77.5T440-880q74 0 139.5 28.5T694-774q49 49 77.5 114.5T800-520q0 64-21 121t-58 104l159 159-57 56-159-158q-47 37-104 57.5T440-160Z"/>', {}),
    "keep_left": ("0 0 20 20", '<path d="M15.5 10H4.5M9 5.5 4.5 10 9 14.5"/>', {"stroke": True, "sw": 1.9}),
    "close_x": ("0 0 20 20", '<path d="M5.5 5.5 14.5 14.5M14.5 5.5 5.5 14.5"/>', {"stroke": True, "sw": 1.9}),
    "col_fold": ("0 0 16 16", '<rect x="1.6" y="2.6" width="12.8" height="10.8" rx="1.6"/><path d="M6.4 2.6v10.8"/><path d="M11.9 6.3 9.6 8l2.3 1.7"/>', {"stroke": True, "sw": 1.4}),
    "pencil": ("0 -960 960 960", '<path d="M200-200h57l391-391-57-57-391 391v57Zm-80 80v-170l528-527q12-11 26.5-17t30.5-6q16 0 31 6t26 18l55 56q12 11 17.5 26t5.5 30q0 16-5.5 30.5T817-647L290-120H120Zm640-584-56-56 56 56Zm-141 85-28-29 57 57-29-28Z"/>', {}),
    "copy": ("0 -960 960 960", '<path d="M360-240q-33 0-56.5-23.5T280-320v-480q0-33 23.5-56.5T360-880h360q33 0 56.5 23.5T800-800v480q0 33-23.5 56.5T720-240H360Zm0-80h360v-480H360v480ZM200-80q-33 0-56.5-23.5T120-160v-560h80v560h440v80H200Z"/>', {}),
    "paste": ("0 -960 960 960", '<path d="M200-120q-33 0-56.5-23.5T120-200v-560q0-33 23.5-56.5T200-840h167q11-35 43-57.5t70-22.5q40 0 71.5 22.5T594-840h166q33 0 56.5 23.5T840-760v560q0 33-23.5 56.5T760-120H200Zm0-80h560v-560h-80v120H280v-120h-80v560Zm280-560q17 0 28.5-11.5T520-800q0-17-11.5-28.5T480-840q-17 0-28.5 11.5T440-800q0 17 11.5 28.5T480-760Z"/>', {}),
    "translate": ("0 0 60 30", '<rect width="60" height="30" fill="#012169"/><path d="M0,0 L60,30 M60,0 L0,30" stroke="#FFFFFF" stroke-width="6"/><path d="M0,0 L60,30 M60,0 L0,30" stroke="#C8102E" stroke-width="2"/><path d="M30,0 V30 M0,15 H60" stroke="#FFFFFF" stroke-width="10"/><path d="M30,0 V30 M0,15 H60" stroke="#C8102E" stroke-width="6"/><rect x="0.75" y="0.75" width="58.5" height="28.5" fill="none" stroke="#9AA1AC" stroke-width="1.5"/>', {"raw": True, "wide": True}),
    "clear": ("0 -960 960 960", '<path d="M280-120q-33 0-56.5-23.5T200-200v-520h-40v-80h200v-40h240v40h200v80h-40v520q0 33-23.5 56.5T680-120H280Zm400-600H280v520h400v-520ZM360-280h80v-360h-80v360Zm160 0h80v-360h-80v360Z"/>', {}),
}

_ACTIVE_ICON_DIR: Path | None = None


def write_icon_svgs(work: Path) -> Path:
    ico_dir = work / "icons"
    ico_dir.mkdir(parents=True, exist_ok=True)
    for key, (vb, body, opts) in PDF_ICON_SPECS.items():
        col = opts.get("color", INK)
        if opts.get("raw"):
            attrs = f'viewBox="{vb}"'
        elif opts.get("stroke"):
            sw = opts.get("sw", 1.8)
            attrs = (
                f'viewBox="{vb}" fill="none" stroke="{col}" stroke-width="{sw}" '
                f'stroke-linecap="round" stroke-linejoin="round"'
            )
        else:
            attrs = f'viewBox="{vb}" fill="{col}"'
        w_px, h_px = ("42", "21") if opts.get("wide") else ("24", "24")
        svg = f'<svg xmlns="http://www.w3.org/2000/svg" width="{w_px}" height="{h_px}" {attrs}>{body}</svg>'
        (ico_dir / f"{key}.svg").write_text(svg, "utf-8")
    return ico_dir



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
    icons: list[str] = []

    def _code(m: re.Match) -> str:
        codes.append(m.group(1))
        return f"\x00C{len(codes) - 1}\x00"

    def _icon(m: re.Match) -> str:
        key = m.group(1)
        if key not in PDF_ICON_SPECS:
            raise ValueError(f"Unknown {{icon:{key}}} in Kurzanleitung SSoT")
        icons.append(key)
        return f"\x00I{len(icons) - 1}\x00"

    s = CODE_RE.sub(_code, s)
    s = ICON_TOKEN_RE.sub(_icon, s)
    s = html.escape(s, quote=False)
    s = BOLD_RE.sub(r"<b>\1</b>", s)
    s = ITAL_RE.sub(r"<em>\1</em>", s)
    s = re.sub(r"\x00C(\d+)\x00", lambda m: f"<code>{html.escape(codes[int(m.group(1))], quote=False)}</code>", s)

    def _render_icon(m: re.Match) -> str:
        key = icons[int(m.group(1))]
        cls = "ii-ico ii-wide" if PDF_ICON_SPECS[key][2].get("wide") else "ii-ico"
        assert _ACTIVE_ICON_DIR is not None, "write_icon_svgs(work) must run before HTML rendering"
        src = esc(str(_ACTIVE_ICON_DIR / f"{key}.svg"))
        return f'<img class="{cls}" src="{src}" alt="">'

    s = re.sub(r"\x00I(\d+)\x00", _render_icon, s)
    return s


def plain_md(s: str) -> str:
    s = re.sub(r"\s*\{\{icon:[a-z0-9_]+\}\}", "", s)
    s = re.sub(r"\*\*([^*]+)\*\*", r"\1", s)
    s = re.sub(r"\*([^*]+)\*", r"\1", s)
    s = re.sub(r"`([^`]+)`", r"\1", s)
    return re.sub(r"  +", " ", s).strip()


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
  <p class="cver">Stand {esc(date_de)} · ATELIER 2.0.0</p>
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
img.ii-ico{{display:inline-block;width:0.98em;height:0.98em;vertical-align:-0.14em;margin:0 0.06em;border:none;background:transparent}}
img.ii-ico.ii-wide{{width:1.42em;height:0.71em;vertical-align:-0.05em}}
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
figure.fig-hero img:not(.ii-ico){{display:block;border:0.25mm solid #C8CDD6;background:#080A0B}}
figure.fig-hero .cap{{margin-top:1.3mm}}
figure.fig-side{{display:flex;gap:3.8mm;align-items:flex-start;margin:0 0 2.4mm 0}}
figure.fig-side .fig-im{{flex:0 0 auto}}
figure.fig-side img:not(.ii-ico){{display:block;border:0.25mm solid #C8CDD6;background:#080A0B}}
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

    global _ACTIVE_ICON_DIR
    with tempfile.TemporaryDirectory(prefix="kurzanleitung_build_") as tmp:
        work = Path(tmp)
        _ACTIVE_ICON_DIR = write_icon_svgs(work)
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
        if "{{" in plain_text or "}}" in plain_text:
            found_forbidden["unresolved_token"] = plain_text.count("{{") + plain_text.count("}}")
        icon_img_count = doc_html.count('class="ii-ico')
        table_count = doc_html.count("<table ")

        import weasyprint
        _ka_fetcher = _make_print_url_fetcher(max_width=2000, jpeg_quality=86, subsampling=0)
        doc = weasyprint.HTML(string=doc_html, base_url=handbook_dir.resolve().as_uri() + '/', url_fetcher=_ka_fetcher).render()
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
        "inline_icons_rendered": icon_img_count,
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
