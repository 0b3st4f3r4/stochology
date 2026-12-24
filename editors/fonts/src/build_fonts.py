#!/usr/bin/env python3
"""Parametric font foundry compiler & verifier for Skopos Stochs (Code) and Telos Stochs (UI).

Run with:
  uv run --no-project --with skia-pathops --with fonttools --with pillow \
      python3 editors/fonts/src/build_fonts.py --verify
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pathops
from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.areaPen import AreaPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont, newTable
from PIL import Image, ImageDraw, ImageFont

SRC_DIR = Path(__file__).resolve().parent
FONTS_DIR = SRC_DIR.parent
DIST_DIR = FONTS_DIR / "dist"
SPECIMEN_DIR = FONTS_DIR / "specimens"
sys.path.insert(0, str(SRC_DIR))

from geometry import emit_pathops_to_tt, rect_path, subtract  # noqa: E402
from glyphs_cyrillic import build_cyrillic_glyphs  # noqa: E402
from glyphs_diacritics import build_diacritics_and_extra_latin  # noqa: E402
from glyphs_greek_math import build_greek_math_box  # noqa: E402
from glyphs_latin import build_ascii_glyphs  # noqa: E402
from glyphs_ligatures import build_code_ligatures  # noqa: E402
from kerning import build_sans_fea  # noqa: E402
from metrics import (  # noqa: E402
    ALL_STYLES,
    ASCENDER,
    CAP_HEIGHT,
    DESCENDER,
    ITALIC_ANGLE_DEG,
    LINE_GAP,
    MONO_ADVANCE,
    StyleSpec,
    UPM,
    X_HEIGHT,
)

ASCII_CMAP: dict[int, str] = {
    32: "space",
    33: "exclam", 34: "quotedbl", 35: "numbersign", 36: "dollar", 37: "percent",
    38: "ampersand", 39: "quotesingle", 40: "parenleft", 41: "parenright",
    42: "asterisk", 43: "plus", 44: "comma", 45: "hyphen", 46: "period", 47: "slash",
    48: "zero", 49: "one", 50: "two", 51: "three", 52: "four",
    53: "five", 54: "six", 55: "seven", 56: "eight", 57: "nine",
    58: "colon", 59: "semicolon", 60: "less", 61: "equal", 62: "greater",
    63: "question", 64: "at",
    91: "bracketleft", 92: "backslash", 93: "bracketright", 94: "asciicircum",
    95: "underscore", 96: "grave",
    123: "braceleft", 124: "bar", 125: "braceright", 126: "asciitilde",
}
for _c in range(65, 91):
    ASCII_CMAP[_c] = chr(_c)
for _c in range(97, 123):
    ASCII_CMAP[_c] = chr(_c)


def _notdef_path(style: StyleSpec) -> tuple[pathops.Path, int]:
    adv = MONO_ADVANCE if style.is_mono else 540
    sw = max(style.stem_v * 0.72, 46.0)
    outer = rect_path(60, 0, adv - 60, CAP_HEIGHT)
    inner = rect_path(60 + sw, sw, adv - 60 - sw, CAP_HEIGHT - sw)
    return subtract(outer, [inner]), adv


def compile_style(style: StyleSpec) -> Path:
    ascii_map = build_ascii_glyphs(style)
    ext_map, ext_cmap = build_diacritics_and_extra_latin(style, ascii_map)
    gm_map, gm_cmap = build_greek_math_box(style, ascii_map)
    cyr_map, cyr_cmap = build_cyrillic_glyphs(style, ascii_map)
    lig_map, lig_fea = build_code_ligatures(style)

    all_glyphs: dict[str, tuple[pathops.Path, int]] = {".notdef": _notdef_path(style)}
    all_glyphs.update(ascii_map)
    all_glyphs.update(ext_map)
    all_glyphs.update(gm_map)
    all_glyphs.update(cyr_map)
    all_glyphs.update(lig_map)

    cmap: dict[int, str] = dict(ASCII_CMAP)
    cmap[0x00A0] = "space"
    cmap[0x2009] = "space"
    cmap[0x202F] = "space"
    cmap[0x2010] = "hyphen"
    cmap[0x2011] = "hyphen"
    cmap[0x2212] = "endash"
    cmap[0x2715] = "multiply"
    cmap[0x2039] = "less"
    cmap[0x203A] = "greater"
    cmap.update(ext_cmap)
    cmap.update(gm_cmap)
    cmap.update(cyr_cmap)

    glyph_order = [".notdef", "space"] + sorted(k for k in all_glyphs if k not in (".notdef", "space"))

    fb = FontBuilder(UPM, isTTF=True)
    fb.setupGlyphOrder(glyph_order)
    fb.setupCharacterMap(cmap)

    tt_glyphs = {}
    metrics = {}
    for gname in glyph_order:
        p, adv = all_glyphs[gname]
        pen = TTGlyphPen(None)
        emit_pathops_to_tt(p, pen, max_err=0.65)
        g = pen.glyph()
        tt_glyphs[gname] = g
        g.recalcBounds(None)
        lsb = int(g.xMin) if g.numberOfContours > 0 else 0
        metrics[gname] = (int(adv), lsb)

    fb.setupGlyf(tt_glyphs)
    fb.setupHorizontalMetrics(metrics)
    fb.setupHorizontalHeader(ascent=ASCENDER, descent=DESCENDER, lineGap=LINE_GAP)

    full_name = f"{style.family} {style.subfamily}" if style.subfamily != "Regular" else style.family
    fb.setupNameTable(
        {
            "copyright": "Copyright (c) 2026 Silvano Neto — Stochology Project (SIL OFL 1.1)",
            "familyName": style.ribbi_family,
            "styleName": style.ribbi_subfamily,
            "uniqueFontIdentifier": f"1.000;STCH;{style.ps_name}",
            "fullName": full_name,
            "version": "Version 1.000",
            "psName": style.ps_name,
            "designer": "Silvano Neto / Stochology",
            "description": (
                "Precision instrument monospace coding typeface honoring Stochology (skopos)"
                if style.is_mono
                else "Precision instrument humanist-grotesk UI typeface honoring Stochology (telos)"
            ),
            "vendorURL": "https://stochology.org",
            "licenseDescription": "SIL Open Font License 1.1",
            "licenseInfoURL": "https://openfontlicense.org",
            "typographicFamily": style.family,
            "typographicSubfamily": style.subfamily,
        }
    )

    fs_sel = 1 << 7  # USE_TYPO_METRICS
    if style.is_italic:
        fs_sel |= 1 << 0
    if style.is_bold:
        fs_sel |= 1 << 5
    if not style.is_italic and not style.is_bold:
        fs_sel |= 1 << 6

    panose = {
        "bFamilyType": 2,
        "bSerifStyle": 11,
        "bWeight": {300: 4, 400: 5, 500: 6, 600: 7, 700: 8}[style.weight_class],
        "bProportion": 9 if style.is_mono else 3,
        "bContrast": 2,
        "bStrokeVariation": 2,
        "bArmStyle": 3,
        "bLetterForm": 9 if style.is_italic else 2,
        "bMidline": 2,
        "bXHeight": 4,
    }
    avg_w = MONO_ADVANCE if style.is_mono else int(round(sum(m[0] for m in metrics.values() if m[0] > 0) / max(1, sum(1 for m in metrics.values() if m[0] > 0))))
    fb.setupOS2(
        version=4,
        xAvgCharWidth=avg_w,
        usWeightClass=style.weight_class,
        usWidthClass=5,
        fsType=0,
        ySubscriptXSize=540,
        ySubscriptYSize=540,
        ySubscriptXOffset=0,
        ySubscriptYOffset=140,
        ySuperscriptXSize=540,
        ySuperscriptYSize=540,
        ySuperscriptXOffset=0,
        ySuperscriptYOffset=350,
        yStrikeoutSize=int(round(style.stem_h * 0.9)),
        yStrikeoutPosition=int(round(X_HEIGHT * 0.54)),
        sTypoAscender=ASCENDER,
        sTypoDescender=DESCENDER,
        sTypoLineGap=LINE_GAP,
        usWinAscent=ASCENDER,
        usWinDescent=abs(DESCENDER),
        sxHeight=X_HEIGHT,
        sCapHeight=CAP_HEIGHT,
        fsSelection=fs_sel,
        achVendID="STCH",
        panose=panose,
    )

    fb.setupPost(
        italicAngle=ITALIC_ANGLE_DEG if style.is_italic else 0.0,
        underlinePosition=-110,
        underlineThickness=int(round(style.stem_h * 0.85)),
        isFixedPitch=1 if style.is_mono else 0,
    )
    mac_style = (1 if style.is_bold else 0) | (2 if style.is_italic else 0)
    fb.setupHead(
        unitsPerEm=UPM,
        lowestRecPPEM=8,
        macStyle=mac_style,
        created=3880684800,
        modified=3880684800,
    )

    gasp = newTable("gasp")
    gasp.version = 1
    gasp.gaspRange = {0xFFFF: 0x000F}
    fb.font["gasp"] = gasp

    fea = lig_fea if style.is_mono else build_sans_fea(style, set(glyph_order))
    if fea.strip():
        addOpenTypeFeaturesFromString(fb.font, fea)

    DIST_DIR.mkdir(parents=True, exist_ok=True)
    out_path = DIST_DIR / style.filename
    fb.save(str(out_path))
    return out_path


def verify_fonts() -> None:
    errors: list[str] = []
    for style in ALL_STYLES:
        p = DIST_DIR / style.filename
        if not p.is_file():
            errors.append(f"Missing font: {p}")
            continue
        size_kb = p.stat().st_size / 1024.0
        if size_kb > 900.0:
            errors.append(f"{p.name} exceeds 900 KB ({size_kb:.1f} KB)")
        tt = TTFont(str(p))
        os2 = tt["OS/2"]
        post = tt["post"]
        hmtx = tt["hmtx"]
        glyf = tt["glyf"]
        if os2.usWeightClass != style.weight_class:
            errors.append(f"{p.name}: usWeightClass={os2.usWeightClass} != {style.weight_class}")
        if style.is_mono:
            if post.isFixedPitch != 1:
                errors.append(f"{p.name}: isFixedPitch != 1")
            bad_adv = [g for g, (adv, _) in hmtx.metrics.items() if adv not in (0, MONO_ADVANCE)]
            if bad_adv:
                errors.append(f"{p.name}: non-fixed-pitch glyphs: {bad_adv[:8]}")
            if "GSUB" not in tt:
                errors.append(f"{p.name}: missing GSUB table for calt ligatures")
        else:
            if post.isFixedPitch != 0:
                errors.append(f"{p.name}: isFixedPitch != 0 on UI sans font")
            if "GPOS" not in tt:
                errors.append(f"{p.name}: missing GPOS table for kerning")

        for must_have in ("A", "O", "g", "zero", "eight", "at", "ccedilla", "atilde", "Omega", "omicrontonos", "universal", "uni0414", "uni0416", "uni0424", "uni044F"):
            if must_have not in glyf or glyf[must_have].numberOfContours <= 0:
                errors.append(f"{p.name}: empty or missing glyph {must_have!r}")
        for hole_glyph in ("O", "zero", "eight", "o", "e", "uni0424", "uni042E"):
            if glyf[hole_glyph].numberOfContours < 2:
                errors.append(f"{p.name}: expected >=2 contours (outer+hole) on {hole_glyph!r}, got {glyf[hole_glyph].numberOfContours}")
            ap = AreaPen(tt.getGlyphSet())
            tt.getGlyphSet()[hole_glyph].draw(ap)
            if ap.value >= 0:
                errors.append(f"{p.name}: inverted TrueType winding on {hole_glyph!r} (area={ap.value:.1f} >= 0)")
        if not style.is_mono and not style.is_italic and glyf["g"].numberOfContours < 3:
            errors.append(f"{p.name}: expected double-story 'g' (>=3 contours), got {glyf['g'].numberOfContours}")

        fam16 = tt["name"].getName(16, 3, 1, 0x409)
        sub17 = tt["name"].getName(17, 3, 1, 0x409)
        if not fam16 or fam16.toUnicode() != style.family:
            errors.append(f"{p.name}: nameID 16 mismatch ({fam16})")
        if not sub17 or sub17.toUnicode() != style.subfamily:
            errors.append(f"{p.name}: nameID 17 mismatch ({sub17})")

        print(
            f"  Font OK: {p.name:<30} | glyphs={len(tt.getGlyphOrder()):>3} "
            f"| wght={os2.usWeightClass} | {size_kb:5.1f} KB | family='{fam16.toUnicode()}' '{sub17.toUnicode()}'"
        )

    if errors:
        print("\nFONT VERIFICATION FAILED:")
        for e in errors:
            print(f"  - {e}")
        sys.exit(1)
    print("\nALL 16 STOCHOLOGY FONTS VERIFIED SUCCESSFULLY.")


def render_specimens() -> None:
    SPECIMEN_DIR.mkdir(parents=True, exist_ok=True)
    m_light = str(DIST_DIR / "SkoposStochs-Light.ttf")
    m_reg = str(DIST_DIR / "SkoposStochs-Regular.ttf")
    m_med = str(DIST_DIR / "SkoposStochs-Medium.ttf")
    m_bold = str(DIST_DIR / "SkoposStochs-Bold.ttf")
    m_it = str(DIST_DIR / "SkoposStochs-Italic.ttf")
    s_light = str(DIST_DIR / "TelosStochs-Light.ttf")
    s_reg = str(DIST_DIR / "TelosStochs-Regular.ttf")
    s_med = str(DIST_DIR / "TelosStochs-Medium.ttf")
    s_semi = str(DIST_DIR / "TelosStochs-SemiBold.ttf")
    s_bold = str(DIST_DIR / "TelosStochs-Bold.ttf")
    s_it = str(DIST_DIR / "TelosStochs-Italic.ttf")

    def _f(path: str, px: int) -> ImageFont.FreeTypeFont:
        return ImageFont.truetype(path, px)

    # 1. Skopos Stochs (Code) glyph & ligature specimen
    img1 = Image.new("RGB", (1440, 1080), "#0b0e12")
    d1 = ImageDraw.Draw(img1)
    d1.text((40, 28), "SKOPOS STOCHS — Precision Instrument Code Typeface (540 UPM Fixed-Pitch)", fill="#ff906f", font=_f(s_bold, 24))
    d1.line([(40, 66), (1400, 66)], fill="#323b48", width=1)
    rows_mono = [
        ("UPPERCASE (42px)", "ABCDEFGHIJKLMNOPQRSTUVWXYZ", m_reg, 42, "#e6eaf0"),
        ("LOWERCASE (42px)", "abcdefghijklmnopqrstuvwxyz", m_reg, 42, "#e6eaf0"),
        ("DIGITS & DISAMBIG", "0123456789  0O 1lI 5S 8B 6G 2Z  #&@$%?!", m_reg, 40, "#f2cb4b"),
        ("PT-BR & SCHOLARLY", "ÁÀÂÃÇÉÊÍÓÔÕÚ áàâãçéêíóôõú āēīōū ṣṭḍṇḥ ‘“«»’ — … § ° ± × ÷ €", m_reg, 32, "#48cf8a"),
        ("GREEK & STOCHOLOGY", "ΑΒΓΔΕΖΗΘΙΚΛΜΝΞΟΠΡΣΤΥΦΧΨΩ  αβγδεζηθικλμνξοπρσςτυφχψω  στόχος τέλος σκοπός", m_reg, 28, "#9fabff"),
        ("LEAN 4 & LOGIC", "∀ ∃ ∄ ∅ ∆ ∇ ∈ ∉ ∋ ∑ ∏ √ ∞ ∧ ∨ ∩ ∪ ∫ ≈ ≠ ≡ ≤ ≥ ⊂ ⊃ ⊆ ⊇ ⊕ ⊗ ⊥ ⊢ ⊨ ⊤ □ ◇ △ ○ ●", m_reg, 30, "#4cc9ff"),
        ("ARROWS & BOX & PUA", "← ↑ → ↓ ↔ ↕ ⇒ ⇔ ↦ ↪ ⟹ ⟺  ┌──┬──┐ │  │  │ └──┴──┘  ╔══╗  \ue0a0 \ue0a1 \ue0a2", m_reg, 30, "#c79eff"),
        ("LIGATURES (calt)", "-> <- <-> => <=> --> |-> != !== == === <= >= := :: ::= .. ... |> <| |- |= // /// ++ --", m_reg, 30, "#ff906f"),
        ("LIGHT 300 (Zed 15px)", "fn leontief_min(s_epi: i64, s_vital: i64, s_gov: i64) -> i64 { s_epi.min(s_vital).min(s_gov) }", m_light, 22, "#e6eaf0"),
        ("REGULAR 400", "theorem triad_non_compensatory : ∀ e v g, M_Leontief e v g ≤ min e (min v g) := by omega", m_reg, 22, "#e6eaf0"),
        ("MEDIUM 500", "const TRIAD = { S_epi: '#9fabff', S_vital: '#48cf8a', S_gov: '#ff906f' }; // T7 · 666 nm", m_med, 22, "#e6eaf0"),
        ("BOLD 700", "Stochology — Theory & Ethics of Aim Under Structural Uncertainty (stókhos + lógos)", m_bold, 22, "#e6eaf0"),
        ("ITALIC 400", "italic: a f g e i l m n r u  /* Reflexive Brake 4: The minimum is not a weighted sum. */", m_it, 24, "#9aa5b4"),
    ]
    y = 86
    for lbl, txt, fp, px, col in rows_mono:
        d1.text((40, y), lbl, fill="#9aa5b4", font=_f(s_med, 13))
        d1.text((40, y + 19), txt, fill=col, font=_f(fp, px))
        y += px + 34
    img1.save(SPECIMEN_DIR / "skopos-stochs-specimen.png", optimize=True)

    # 2. Telos Stochs (UI) specimen
    img2 = Image.new("RGB", (1440, 1020), "#f6f7f9")
    d2 = ImageDraw.Draw(img2)
    d2.text((40, 28), "TELOS STOCHS — Precision Instrument UI Typeface (Proportional + GPOS Kerning)", fill="#a22d00", font=_f(s_bold, 24))
    d2.line([(40, 66), (1400, 66)], fill="#bcc4cf", width=1)
    y = 88
    for lbl, fp, px in [
        ("Light 300 (Zed UI 16px)", s_light, 26),
        ("Regular 400", s_reg, 26),
        ("Medium 500", s_med, 26),
        ("SemiBold 600", s_semi, 26),
        ("Bold 700", s_bold, 26),
        ("Italic 400", s_it, 26),
    ]:
        d2.text((40, y), lbl, fill="#4e5866", font=_f(s_med, 13))
        d2.text((40, y + 19), "Stochology · Teoria e Ética da Mira sob Incerteza — AVATAR WAVE To We Ty f' 0123456789", fill="#11151c", font=_f(fp, px))
        y += 66
    d2.line([(40, y + 8), (1400, y + 8)], fill="#dde2e8", width=1)
    y += 28
    d2.text((40, y), "KERNING & DIACRITIC PRECISION (32px)", fill="#494cb6", font=_f(s_bold, 14))
    d2.text((40, y + 26), "AVATAR  WAVE  To  We  Ty  Va  Pa  Fa  LT  LY  r.  f'  Ação  Órgão  Coração  Stókhos", fill="#11151c", font=_f(s_reg, 32))
    y += 92
    d2.text((40, y), "ALL UPPER / LOWER / PUNCTUATION", fill="#006e41", font=_f(s_bold, 14))
    d2.text((40, y + 24), "ABCDEFGHIJKLMNOPQRSTUVWXYZ  abcdefghijklmnopqrstuvwxyz", fill="#11151c", font=_f(s_reg, 30))
    d2.text((40, y + 66), "0123456789  !@#$%^&*()_+-=[]{}|;:',.<>/?  áàâãçéêíóôõú  αβγδεζηθλμρστφωΔΘΛΠΣΩ", fill="#11151c", font=_f(s_reg, 26))
    y += 126
    d2.rectangle([40, y, 1400, y + 185], fill="#ffffff", outline="#bcc4cf", width=1)
    d2.rectangle([40, y, 1400, y + 36], fill="#eceff3")
    d2.rectangle([40, y, 250, y + 36], fill="#ffffff", outline="#bcc4cf")
    d2.text((58, y + 9), "diagnose.rs", fill="#11151c", font=_f(s_light, 16))
    d2.text((274, y + 9), "NuclearTriad.lean", fill="#4e5866", font=_f(s_light, 16))
    d2.text((464, y + 9), "00-preface.md", fill="#4e5866", font=_f(s_light, 16))
    d2.text((624, y + 9), "tokens.css", fill="#4e5866", font=_f(s_light, 16))
    d2.text((58, y + 52), "stochology  ›  crates  ›  stoch-core  ›  src  ›  diagnose.rs", fill="#4e5866", font=_f(s_light, 15))
    d2.text((58, y + 88), "UI Preview (Telos Stochs Light 300 · 16px): Margem Epistêmica, Margem Vital e Governança Institucional.", fill="#11151c", font=_f(s_light, 16))
    d2.text((58, y + 116), "UI Preview (Telos Stochs Regular 400 · 16px): O mínimo não é uma soma ponderada — D_diag = (M_Leontief, Θ_basin).", fill="#11151c", font=_f(s_reg, 16))
    d2.rectangle([40, y + 152, 1400, y + 185], fill="#f6f7f9", outline="#dde2e8")
    d2.text((58, y + 160), "main*   0 errors  0 warnings   |   Rust · UTF-8 · LF   |   Ln 42, Col 18   |   Telos Stochs 300 / Skopos Stochs 300", fill="#4e5866", font=_f(s_light, 14))
    img2.save(SPECIMEN_DIR / "telos-stochs-specimen.png", optimize=True)

    # 3 & 4. Pixel-accurate Zed Dark Cockpit & Light Archive previews
    def _render_zed_preview(
        out_path: Path, title: str,
        bg: str, surface: str, elev: str, border: str, hair: str,
        ink: str, muted: str, silver: str,
        c_kw: str, c_fn: str, c_ty: str, c_str: str, c_num: str, c_com: str, c_op: str, c_t1: str,
        code_font_path: str, ui_font_path: str,
    ) -> None:
        im = Image.new("RGB", (1440, 860), surface)
        dr = ImageDraw.Draw(im)
        f_ui = _f(ui_font_path, 16)
        f_ui_sm = _f(ui_font_path, 14)
        f_code = _f(code_font_path, 15)
        f_code_it = _f(m_it, 15)
        f_hdr = _f(s_bold, 15)

        # Borderless title bar (pure tonal plane — zero divider line)
        dr.rectangle([0, 0, 1440, 40], fill=surface)
        dr.text((20, 11), f"Zed  —  {title}", fill=ink, font=f_hdr)
        dr.text((1118, 12), "branch: main  ·  T7 666 nm  ·  frameless", fill=muted, font=f_ui_sm)

        # Borderless sidebar (separated solely by tonal shift surface -> bg)
        sb_w = 270
        dr.rectangle([0, 40, sb_w, 824], fill=surface)
        tree = [
            (0, "▾ stochology", ink),
            (1, "▸ book-src", c_ty),
            (1, "▾ crates", c_kw),
            (2, "▾ stoch-core", c_kw),
            (3, "  diagnose.rs", ink),
            (3, "  lib.rs", muted),
            (1, "▾ formal", c_t1),
            (2, "  NuclearTriad.lean", ink),
            (1, "▸ theme", c_fn),
            (1, "▸ editors", c_ty),
            (1, "  AGENTS.md", c_kw),
            (1, "  EGM.md", c_ty),
            (1, "  Cargo.toml", c_num),
        ]
        ty = 58
        for indent, label, col in tree:
            if label.strip() == "diagnose.rs":
                dr.rectangle([10, ty - 4, sb_w - 10, ty + 24], fill=elev)
            dr.text((18 + indent * 16, ty), label, fill=col, font=f_ui)
            ty += 30

        # Borderless tab bar (pure tonal active tab block)
        dr.rectangle([sb_w, 40, 1440, 78], fill=surface)
        dr.rectangle([sb_w, 40, sb_w + 220, 78], fill=bg)
        dr.text((sb_w + 22, 50), "diagnose.rs", fill=ink, font=f_ui)
        dr.text((sb_w + 240, 50), "NuclearTriad.lean", fill=muted, font=f_ui)
        dr.text((sb_w + 430, 50), "00-preface.md", fill=muted, font=f_ui)

        # Frameless editor canvas
        dr.rectangle([sb_w, 78, 1440, 824], fill=bg)
        code_lines: list[list[tuple[str, str, bool]]] = [
            [("// Stochology — Ex-Post Diagnostic Fold (D_diag = (M_Leontief, Θ_basin))", c_com, True)],
            [("// Strictly diagnostic: never a control law. T7 · 666 nm · OKLCH Triad.", c_com, True)],
            [("pub struct ", c_kw, False), ("DiagnosticVerdict", c_ty, False), (" {", silver, False)],
            [("    pub ", c_kw, False), ("m_leontief", ink, False), (": ", silver, False), ("i64", c_ty, False), (",", silver, False)],
            [("    pub ", c_kw, False), ("theta_basin", ink, False), (": ", silver, False), ("i64", c_ty, False), (",", silver, False)],
            [("}", silver, False)],
            [],
            [("pub fn ", c_kw, False), ("fold_nuclear_triad", c_fn, False), ("(", silver, False), ("s_epi", ink, False), (": ", silver, False), ("i64", c_ty, False), (", ", silver, False), ("s_vital", ink, False), (": ", silver, False), ("i64", c_ty, False), (", ", silver, False), ("s_gov", ink, False), (": ", silver, False), ("i64", c_ty, False), (") -> ", c_op, False), ("i64", c_ty, False), (" {", silver, False)],
            [("    if ", c_kw, False), ("s_epi <= ", ink, False), ("0", c_num, False), (" || ", c_op, False), ("s_vital <= ", ink, False), ("0", c_num, False), (" || ", c_op, False), ("s_gov <= ", ink, False), ("0", c_num, False), (" {", silver, False)],
            [("        return ", c_kw, False), ("0", c_num, False), (";  ", silver, False), ("// Regime III-B: non-compensatory collapse", c_com, True)],
            [("    }", silver, False)],
            [("    s_epi.", ink, False), ("min", c_fn, False), ("(s_vital).", ink, False), ("min", c_fn, False), ("(s_gov)", ink, False)],
            [("}", silver, False)],
            [],
            [("-- Lean 4 Formal Proof: Non-Compensatory Leontief Floor", c_com, True)],
            [("theorem ", c_kw, False), ("leontief_floor", c_fn, False), (" (e v g : ", ink, False), ("Int", c_ty, False), (") : ", silver, False), ("∀ m, m = min e (min v g) → m ≤ e ∧ m ≤ v ∧ m ≤ g", c_ty, False), (" := by", c_kw, False)],
            [("  intro ", c_kw, False), ("m hm; ", ink, False), ("omega", c_fn, False)],
            [],
            [("# Python / PT-BR — Verificação de Margens & Ligaduras", c_com, True)],
            [("def ", c_kw, False), ("avaliar_mira", c_fn, False), ("(margem_epistemica: ", ink, False), ("float", c_ty, False), (", margem_vital: ", ink, False), ("float", c_ty, False), (") -> ", c_op, False), ("str", c_ty, False), (":", silver, False)],
            [("    if ", c_kw, False), ("margem_epistemica != ", ink, False), ("0.0", c_num, False), (" and ", c_kw, False), ("margem_vital >= ", ink, False), ("1.0", c_num, False), (":", silver, False)],
            [("        return ", c_kw, False), ('"Stókhos calibrado: ação sob incerteza com lastro vital."', c_str, False)],
            [("    return ", c_kw, False), ('"Regime III-B — parada obrigatória (télos ≠ skopós)."', c_str, False)],
            [],
            [("/* Ligaduras: -> <- <-> => <=> != !== == === <= >= := :: ::= .. ... |> <| |- |= */", c_com, True)],
            [("/* Desambiguação: 0O 1lI 5S 8B  ·  Emblemas Stochology: \ue0a0  \ue0a1  \ue0a2 */", c_t1, False)],
        ]
        cy = 98
        for lineno, tokens in enumerate(code_lines, start=1):
            if lineno == 12:
                dr.rectangle([sb_w + 1, cy - 3, 1440, cy + 22], fill=elev)
            lnum_col = silver if lineno == 12 else muted
            dr.text((sb_w + 22, cy), f"{lineno:>2}", fill=lnum_col, font=f_code)
            cx = sb_w + 68
            for seg, col, italic_flag in tokens:
                ff = f_code_it if italic_flag else f_code
                dr.text((cx, cy), seg, fill=col, font=ff)
                cx += dr.textlength(seg, font=ff)
            cy += 27

        dr.rectangle([0, 824, 1440, 860], fill=surface)
        dr.text((20, 834), "● Stochology · main   |   0 errors  0 warnings   |   Skopos Stochs 15px · Telos Stochs 16px", fill=muted, font=f_ui_sm)
        dr.text((1170, 834), "Ln 12, Col 34  ·  Rust  ·  UTF-8", fill=silver, font=f_ui_sm)
        im.save(out_path, optimize=True)

    _render_zed_preview(
        SPECIMEN_DIR / "zed-dark-cockpit-preview.png",
        "Arrow 666nm Dark (default) + Light 300 (15px / 16px)",
        bg="#000000", surface="#0f1216", elev="#181d24", border="#323b48", hair="#1f252e",
        ink="#e6eaf0", muted="#9aa5b4", silver="#cbd5e1",
        c_kw="#ff906f", c_fn="#4cc9ff", c_ty="#9fabff", c_str="#48cf8a", c_num="#f2cb4b",
        c_com="#9aa5b4", c_op="#ff906f", c_t1="#c79eff",
        code_font_path=m_light, ui_font_path=s_light,
    )
    _render_zed_preview(
        SPECIMEN_DIR / "zed-light-archive-preview.png",
        "Arrow 666nm Light (default) + Regular 400 (15px / 16px)",
        bg="#ffffff", surface="#f6f7f9", elev="#eceff3", border="#bcc4cf", hair="#dde2e8",
        ink="#11151c", muted="#4e5866", silver="#475569",
        c_kw="#a22d00", c_fn="#03669c", c_ty="#494cb6", c_str="#006e41", c_num="#825b00",
        c_com="#4e5866", c_op="#a22d00", c_t1="#6d28d9",
        code_font_path=m_reg, ui_font_path=s_reg,
    )

    # 5. Direct Benchmark Comparison vs Inter Variable, Iosevka Term, Noto Sans Mono, Ubuntu Mono, DejaVu Sans
    render_benchmark_comparison(m_light, m_reg, m_it, s_light, s_reg, s_bold, s_it)
    print(f"Rendered 5 visual specimens into {SPECIMEN_DIR}")


def render_benchmark_comparison(
    m_light: str, m_reg: str, m_it: str, s_light: str, s_reg: str, s_bold: str, s_it: str
) -> None:
    def _load(path: str, px: int, idx: int = 0) -> ImageFont.FreeTypeFont:
        return ImageFont.truetype(path, px, index=idx)

    iosevka_reg = "/home/silvano-neto/.local/share/fonts/SGr-IosevkaTerm-Regular.ttc"
    iosevka_lt = "/home/silvano-neto/.local/share/fonts/SGr-IosevkaTerm-Light.ttc"
    noto_mono = "/usr/share/fonts/truetype/noto/NotoSansMono-Regular.ttf"
    ubuntu_mono = "/usr/share/fonts/truetype/ubuntu/UbuntuMono[wght].ttf"
    inter_var = "/home/silvano-neto/.local/share/fonts/InterVariable.ttf"
    dejavu_sans = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"

    im = Image.new("RGB", (1480, 1080), "#0b0e12")
    dr = ImageDraw.Draw(im)
    f_hdr = _load(s_bold, 22)
    f_sec = _load(s_bold, 14)
    f_lbl = _load(s_reg, 13)

    dr.text((40, 24), "BENCHMARK — Skopos Stochs (Code) & Telos Stochs (UI) v2 vs. Installed Reference Typefaces", fill="#ff906f", font=f_hdr)

    # Section A: Macro signature glyphs (46px)
    y = 72
    dr.text((40, y), "SIGNATURE GLYPHS (46px) — kite dots, sweeping Q, curved R, double-story g, arrow-chisel t/1, bow 7, calligraphic &", fill="#9fabff", font=f_sec)
    y += 28
    dr.rectangle([40, y, 1440, y + 132], fill="#12161d")
    dr.text((60, y + 12), "Telos Stochs (UI)", fill="#9aa5b4", font=f_lbl)
    dr.text((250, y + 6), "Q R K M a g f t l y & 0 1 7 ? *  i j ; :", fill="#e6eaf0", font=_load(s_reg, 44))
    dr.text((60, y + 72), "Skopos Stochs (Code)", fill="#9aa5b4", font=f_lbl)
    dr.text((250, y + 64), "Q R K M a g f t l y & 0 1 7 ? *  i j ; :", fill="#48cf8a", font=_load(m_reg, 44))
    y += 156

    # Section B: Code Monospace Comparison (16px & 24px)
    dr.text((40, y), "CODE COMPARISON (exact 16px & 24px) — fn fold_triad(s_epi: i64, q: f64) -> Result<(), Err>", fill="#4cc9ff", font=f_sec)
    y += 26
    code_sample_1 = "pub fn fold_triad(s_epi: i64, q_ref: f64) -> i64 { if a != 0 && b >= 1 { g } else { 0 } }"
    code_sample_2 = "Quickly measuring 0O 1lI 5S 8B — margin, judgment, target & telemetry -> ok"
    code_rows = [
        ("Skopos Stochs Light 300 (v2)", m_light, 0, "#e6eaf0"),
        ("Skopos Stochs Regular 400 (v2)", m_reg, 0, "#48cf8a"),
        ("Iosevka Term Light", iosevka_lt, 0, "#cbd5e1"),
        ("Iosevka Term Regular", iosevka_reg, 0, "#cbd5e1"),
        ("Noto Sans Mono Regular", noto_mono, 0, "#cbd5e1"),
        ("Ubuntu Mono", ubuntu_mono, 0, "#cbd5e1"),
    ]
    for label, fpath, idx, col in code_rows:
        if not Path(fpath).is_file():
            continue
        bg_row = "#12171f" if "Skopos" in label else "#0f1216"
        dr.rectangle([40, y, 1440, y + 62], fill=bg_row)
        dr.text((54, y + 8), label, fill="#ff906f" if "Skopos" in label else "#9aa5b4", font=f_lbl)
        dr.text((310, y + 7), code_sample_1, fill=col, font=_load(fpath, 16, idx))
        dr.text((310, y + 31), code_sample_2, fill=col, font=_load(fpath, 20, idx))
        y += 68

    y += 18
    # Section C: UI Proportional Comparison (16px & 24px)
    dr.text((40, y), "UI COMPARISON (exact 16px & 24px) — Stochology · Teoria e Ética da Mira sob Incerteza", fill="#f2cb4b", font=f_sec)
    y += 26
    ui_sample_1 = "Margem Epistêmica, Margem Vital e Governança Institucional — diagnose.rs · NuclearTriad.lean · 0123456789"
    ui_sample_2 = "Quartz & Agency: AVATAR WAVE To We Ty f' Ação Órgão Stókhos — going quietly"
    ui_rows = [
        ("Telos Stochs Light 300 (v2)", s_light, "#e6eaf0"),
        ("Telos Stochs Regular 400 (v2)", s_reg, "#48cf8a"),
        ("Telos Stochs Italic 400 (v2)", s_it, "#9fabff"),
        ("Inter Variable", inter_var, "#cbd5e1"),
        ("DejaVu Sans", dejavu_sans, "#cbd5e1"),
    ]
    for label, fpath, col in ui_rows:
        if not Path(fpath).is_file():
            continue
        bg_row = "#12171f" if "Telos" in label else "#0f1216"
        dr.rectangle([40, y, 1440, y + 62], fill=bg_row)
        dr.text((54, y + 8), label, fill="#ff906f" if "Telos" in label else "#9aa5b4", font=f_lbl)
        dr.text((310, y + 7), ui_sample_1, fill=col, font=_load(fpath, 16))
        dr.text((310, y + 30), ui_sample_2, fill=col, font=_load(fpath, 22))
        y += 68

    im.save(SPECIMEN_DIR / "font-benchmark-comparison.png", optimize=True)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--verify", action="store_true", help="Verify all 16 compiled TTFs")
    parser.add_argument("--no-specimens", action="store_true", help="Skip PNG specimen generation")
    args = parser.parse_args()

    for style in ALL_STYLES:
        out = compile_style(style)
        print(f"Built {out.name}")
    if not args.no_specimens:
        render_specimens()
    if args.verify:
        verify_fonts()


if __name__ == "__main__":
    main()
