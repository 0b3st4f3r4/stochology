"""Parametric design metrics for Skopos Stochs (code) and Telos Stochs (UI).

Aesthetic contract (aligned with Stochology theme/tokens.css):
- Instrument precision: superelliptical bowls (k = 0.60), clean cut terminals,
  subtle chamfered square dots and punctuation.
- Calibrated specifically for Zed at weight 300 (Light) and 15px (code) / 16px (UI),
  while offering a full 300-700 weight ramp plus true optical italics.
"""

from __future__ import annotations

from dataclasses import dataclass
import math

# Shared vertical coordinate system (UPM = 1000; 1200 total line rhythm aligned w/ Inter 1210 & Iosevka 1250)
UPM = 1000
ASCENDER = 950
DESCENDER = -250
LINE_GAP = 0
CAP_HEIGHT = 732
X_HEIGHT = 542
OVERSHOOT = 15
DESCENDER_DEPTH = -212
MONO_ADVANCE = 540
SANS_TABULAR_NUM_ADV = 560
ITALIC_ANGLE_DEG = -9.5
ITALIC_SLOPE = math.tan(math.radians(-ITALIC_ANGLE_DEG))  # positive shear x += y * slope


@dataclass(frozen=True)
class StyleSpec:
    family: str            # "Skopos Stochs" or "Telos Stochs"
    subfamily: str         # "Light", "Regular", "Medium", "SemiBold", "Bold", "Light Italic", "Italic", "Bold Italic"
    weight_class: int      # 300, 400, 500, 600, 700
    is_mono: bool
    is_italic: bool
    is_bold: bool
    stem_v: float          # vertical stroke thickness in UPM
    stem_h: float          # horizontal stroke thickness in UPM
    thin_factor: float     # optical taper factor at arch joins / thin strokes
    tracking: float        # subtle sidebearing adjustment
    filename: str
    ribbi_family: str
    ribbi_subfamily: str
    ps_name: str


def _make_styles(family: str, prefix: str, is_mono: bool) -> list[StyleSpec]:
    # Sculpted neo-humanist stroke contrast: stem_h ≈ 0.835 * stem_v
    if is_mono:
        weights = [
            ("Light", 300, 54.0, 45.0, 0.74, False),
            ("Regular", 400, 72.0, 60.0, 0.74, False),
            ("Medium", 500, 88.0, 74.0, 0.72, False),
            ("SemiBold", 600, 104.0, 87.0, 0.70, False),
            ("Bold", 700, 118.0, 98.0, 0.68, True),
        ]
    else:
        weights = [
            ("Light", 300, 56.0, 47.0, 0.74, False),
            ("Regular", 400, 76.0, 63.0, 0.74, False),
            ("Medium", 500, 92.0, 77.0, 0.72, False),
            ("SemiBold", 600, 108.0, 90.0, 0.70, False),
            ("Bold", 700, 124.0, 104.0, 0.68, True),
        ]
    italic_set = {300, 400, 700}

    specs: list[StyleSpec] = []
    for wname, wcls, sv, sh, tf, is_bold in weights:
        if wcls in (400, 700):
            rfam = family
            rsub = "Bold" if is_bold else "Regular"
        else:
            rfam = f"{family} {wname}"
            rsub = "Regular"
        if wcls == 300:
            trk = 0.0 if is_mono else 8.0
        elif wcls >= 600:
            trk = 0.0 if is_mono else 12.0
        else:
            trk = 0.0
        specs.append(
            StyleSpec(
                family=family,
                subfamily=wname,
                weight_class=wcls,
                is_mono=is_mono,
                is_italic=False,
                is_bold=is_bold,
                stem_v=sv,
                stem_h=sh,
                thin_factor=tf,
                tracking=trk,
                filename=f"{prefix}-{wname}.ttf",
                ribbi_family=rfam,
                ribbi_subfamily=rsub,
                ps_name=f"{prefix}-{wname}",
            )
        )
        if wcls in italic_set:
            sub = "Italic" if wcls == 400 else f"{wname} Italic"
            ps_sub = "Italic" if wcls == 400 else f"{wname}Italic"
            if wcls == 400:
                rfam_i, rsub_i = family, "Italic"
            elif wcls == 700:
                rfam_i, rsub_i = family, "Bold Italic"
            else:
                rfam_i, rsub_i = f"{family} {wname}", "Italic"
            specs.append(
                StyleSpec(
                    family=family,
                    subfamily=sub,
                    weight_class=wcls,
                    is_mono=is_mono,
                    is_italic=True,
                    is_bold=is_bold,
                    stem_v=sv * 0.98,
                    stem_h=sh * 0.98,
                    thin_factor=tf,
                    tracking=0.0 if is_mono else (6.0 if wcls == 300 else 0.0),
                    filename=f"{prefix}-{ps_sub}.ttf",
                    ribbi_family=rfam_i,
                    ribbi_subfamily=rsub_i,
                    ps_name=f"{prefix}-{ps_sub}",
                )
            )
    return specs


ALL_STYLES: list[StyleSpec] = (
    _make_styles("Skopos Stochs", "SkoposStochs", is_mono=True)
    + _make_styles("Telos Stochs", "TelosStochs", is_mono=False)
)


# Proportional advance widths for Telos Stochs (Regular baseline; slightly adjusted for bold/light)
_SANS_WIDTHS: dict[str, int] = {
    " ": 260,
    "!": 250, '"': 350, "#": 580, "$": 560, "%": 760, "&": 660, "'": 210,
    "(": 310, ")": 310, "*": 400, "+": 560, ",": 240, "-": 370, ".": 240, "/": 360,
    "0": 560, "1": 560, "2": 560, "3": 560, "4": 560,
    "5": 560, "6": 560, "7": 560, "8": 560, "9": 560,
    ":": 240, ";": 240, "<": 540, "=": 560, ">": 540, "?": 490, "@": 860,
    "A": 675, "B": 640, "C": 680, "D": 705, "E": 595, "F": 555, "G": 720, "H": 710,
    "I": 280, "J": 500, "K": 645, "L": 545, "M": 890, "N": 715, "O": 745, "P": 620,
    "Q": 745, "R": 655, "S": 600, "T": 605, "U": 700, "V": 655, "W": 940, "X": 640,
    "Y": 630, "Z": 595,
    "[": 300, "\\": 360, "]": 300, "^": 480, "_": 480, "`": 310,
    "a": 565, "b": 585, "c": 525, "d": 585, "e": 575, "f": 335, "g": 585, "h": 585,
    "i": 248, "j": 258, "k": 528, "l": 252, "m": 875, "n": 585, "o": 590, "p": 585,
    "q": 585, "r": 376, "s": 500, "t": 355, "u": 585, "v": 525, "w": 810, "x": 515,
    "y": 525, "z": 495,
    "{": 330, "|": 250, "}": 330, "~": 540,
    # Extra Latin / punctuation widths
    "æ": 800, "Æ": 870, "œ": 820, "Œ": 890, "ß": 580, "ø": 575, "Ø": 720,
    "đ": 575, "Đ": 690, "ł": 300, "Ł": 540,
    "–": 560, "—": 860, "…": 720, "‘": 240, "’": 240, "“": 380, "”": 380,
    "«": 500, "»": 500, "·": 240, "•": 360, "§": 540, "¶": 560, "†": 480, "‡": 480,
    "°": 360, "±": 560, "×": 560, "÷": 560, "€": 580, "£": 560, "¥": 590,
    "©": 760, "®": 680, "™": 780,
    "ɛ": 530, "Ɛ": 610, "ʿ": 240, "𝒟": 790,
}


def glyph_advance(style: StyleSpec, ch: str) -> int:
    if style.is_mono:
        return MONO_ADVANCE
    base = _SANS_WIDTHS.get(ch)
    if base is None:
        # Sensible proportional defaults for Greek, Math, Symbols, Box
        if ch in "─│┌┐└┘├┤┬┴┼═║╔╗╚╝╠╣╦╩╬":
            return 560
        if ch in "∀∃∄∅∆∇∈∉∋∑∏√∞∧∨∩∪∫≈≠≡≤≥⊂⊃⊄⊆⊇⊕⊗⊥⊢⊨⊤":
            return 640
        if ch in "←↑→↓↔↕⇒⇔↦↪⟹⟺":
            return 720 if ch in "⟹⟺" else 620
        if ch in "⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻ⁿⁱ₀₁₂₃₄₅₆₇₈₉":
            return 340
        if ch in "□◇△▽○●◎◉★":
            return 640
        if ch in "\ue0a0\ue0a1\ue0a2":
            return 720
        if ch in "ΙιІіЇї":
            return 270
        if ch in "ΜΜΩωΨψΦφΘθΞξ":
            return 760
        if ch in "ЖШЩЫЮ":
            return 840
        if ch in "жшщыю":
            return 780
        if ch in "Фф":
            return 720
        if ch in "ДЦМ№":
            return 740
        if ch in "БВГЕЗЙКЛНПРСТУХЧЬЪЭЯЄҐ":
            return 640
        if ch in "мт":
            return 680 if ch == "м" else 560
        if ch in "абвгдеёзийклнопрстухцчъьэяєґ":
            return 560
        base = 560
    if ch.isdigit() or ch in "─│┌┐└┘├┤┬┴┼═║╔╗╚╝╠╣╦╩╬":
        return base
    # Subtle optical width compensation for bold weights (keeps heavy counters open)
    w_delta = (style.weight_class - 400) * 0.08
    if base <= 320:
        w_delta *= 0.45
    return int(round(base + w_delta + style.tracking))
