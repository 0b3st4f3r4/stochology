#!/usr/bin/env python3
"""Compile & verify Stochology Spectral Variable Fonts (SPEC 360..700 × wght 300..700).

Outputs:
- editors/fonts/dist/{TelosStochs-Spectral-VF,TelosStochs-Spectral-Italic-VF,SkoposStochs-Spectral-VF}.ttf
- book-src/fonts/{telos-stochs-spectral,telos-stochs-spectral-italic,skopos-stochs-spectral}.woff2
- editors/fonts/specimens/spectral-morph-360-700nm.png

Run with:
  uv run --no-project --with fonttools --with brotli --with pillow \
      python3 editors/fonts/src/build_variable_fonts.py --verify
"""

from __future__ import annotations

import argparse
import io
from pathlib import Path
import sys
import tempfile

from fontTools.designspaceLib import AxisDescriptor, DesignSpaceDocument, SourceDescriptor
from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from fontTools.fontBuilder import FontBuilder
from fontTools.otlLib.builder import buildStatTable
from fontTools.pens.areaPen import AreaPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont, newTable
from fontTools.ttLib.woff2 import compress as woff2_compress
from fontTools.varLib import build as varlib_build
from fontTools.varLib.instancer import instantiateVariableFont
from PIL import Image, ImageDraw, ImageFont

SRC_DIR = Path(__file__).resolve().parent
FONTS_DIR = SRC_DIR.parent
DIST_DIR = FONTS_DIR / "dist"
SPECIMEN_DIR = FONTS_DIR / "specimens"
REPO_ROOT = FONTS_DIR.parent.parent
WEB_FONTS_DIR = REPO_ROOT / "book-src" / "fonts"
sys.path.insert(0, str(SRC_DIR))

from metrics import ASCENDER, CAP_HEIGHT, DESCENDER, ITALIC_ANGLE_DEG, LINE_GAP, MONO_ADVANCE, UPM  # noqa: E402
from var_geometry import emit_shape_to_tt  # noqa: E402
from var_glyphs import build_spectral_glyphs, make_spectral_spec  # noqa: E402

SPEC_STOPS = (360, 525, 666, 700)
WGHT_STOPS = (300, 400, 700)
DEFAULT_SPEC = 666
DEFAULT_WGHT = 400

VF_TARGETS = (
    dict(
        family="Telos Stochs Spectral",
        subfamily="Regular",
        ps_prefix="TelosStochsSpectral",
        is_mono=False,
        is_italic=False,
        ttf_name="TelosStochs-Spectral-VF.ttf",
        woff2_name="telos-stochs-spectral.woff2",
    ),
    dict(
        family="Telos Stochs Spectral",
        subfamily="Italic",
        ps_prefix="TelosStochsSpectral-Italic",
        is_mono=False,
        is_italic=True,
        ttf_name="TelosStochs-Spectral-Italic-VF.ttf",
        woff2_name="telos-stochs-spectral-italic.woff2",
    ),
    dict(
        family="Skopos Stochs Spectral",
        subfamily="Regular",
        ps_prefix="SkoposStochsSpectral",
        is_mono=True,
        is_italic=False,
        ttf_name="SkoposStochs-Spectral-VF.ttf",
        woff2_name="skopos-stochs-spectral.woff2",
    ),
)


def _mark_overlap_simple(tt: TTFont) -> None:
    glyf = tt["glyf"]
    for gname in tt.getGlyphOrder():
        g = glyf[gname]
        if g.numberOfContours >= 2 and not g.isComposite():
            if not getattr(g, "flags", None):
                g.getCoordinates(glyf)
            if g.flags:
                g.flags[0] |= 0x0040  # OVERLAP_SIMPLE


def _build_master(target: dict, nm: int, wght: int, out_path: Path) -> None:
    spec = make_spectral_spec(nm, wght, is_mono=target["is_mono"], is_italic=target["is_italic"])
    glyph_map, cmap, fea = build_spectral_glyphs(spec)
    glyph_order = [".notdef", "space"] + sorted(k for k in glyph_map if k not in (".notdef", "space"))

    fb = FontBuilder(UPM, isTTF=True)
    fb.setupGlyphOrder(glyph_order)
    fb.setupCharacterMap(cmap)

    tt_glyphs = {}
    metrics = {}
    for gname in glyph_order:
        shape, adv = glyph_map[gname]
        pen = TTGlyphPen(None)
        emit_shape_to_tt(shape, pen)
        g = pen.glyph()
        tt_glyphs[gname] = g
        g.recalcBounds(None)
        lsb = int(g.xMin) if g.numberOfContours > 0 else 0
        metrics[gname] = (int(adv), lsb)

    fb.setupGlyf(tt_glyphs)
    fb.setupHorizontalMetrics(metrics)
    fb.setupHorizontalHeader(ascent=ASCENDER, descent=DESCENDER, lineGap=LINE_GAP)

    style_name = target["subfamily"]
    ps_name = f"{target['ps_prefix']}-S{nm}W{wght}"
    fb.setupNameTable(
        {
            "copyright": "Copyright (c) 2026 Silvano Neto — Stochology Project (SIL OFL 1.1)",
            "familyName": target["family"],
            "styleName": style_name,
            "uniqueFontIdentifier": f"1.000;STCH;{ps_name}",
            "fullName": f"{target['family']} {style_name}" if style_name != "Regular" else target["family"],
            "version": "Version 1.000",
            "psName": ps_name,
            "designer": "Silvano Neto / Stochology",
            "description": "Chromatic-spectrum variable typeface (SPEC 360..700 nm x wght 300..700) honoring Stochology",
            "vendorURL": "https://stochology.org",
            "licenseDescription": "SIL Open Font License 1.1",
            "licenseInfoURL": "https://openfontlicense.org",
            "typographicFamily": target["family"],
            "typographicSubfamily": style_name,
        }
    )

    fs_sel = (1 << 7) | ((1 << 0) if target["is_italic"] else (1 << 6))
    avg_w = MONO_ADVANCE if target["is_mono"] else int(round(sum(m[0] for m in metrics.values() if m[0] > 0) / max(1, sum(1 for m in metrics.values() if m[0] > 0))))
    fb.setupOS2(
        version=4,
        xAvgCharWidth=avg_w,
        usWeightClass=wght,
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
        yStrikeoutSize=int(round(spec.stem_h * 0.9)),
        yStrikeoutPosition=int(round(spec.x_height * 0.54)),
        sTypoAscender=ASCENDER,
        sTypoDescender=DESCENDER,
        sTypoLineGap=LINE_GAP,
        usWinAscent=ASCENDER,
        usWinDescent=abs(DESCENDER),
        sxHeight=int(round(spec.x_height)),
        sCapHeight=CAP_HEIGHT,
        fsSelection=fs_sel,
        achVendID="STCH",
        panose={
            "bFamilyType": 2, "bSerifStyle": 11,
            "bWeight": {300: 4, 400: 5, 700: 8}[wght],
            "bProportion": 9 if target["is_mono"] else 3,
            "bContrast": 2, "bStrokeVariation": 2, "bArmStyle": 3,
            "bLetterForm": 9 if target["is_italic"] else 2,
            "bMidline": 2, "bXHeight": 4,
        },
    )
    fb.setupPost(
        italicAngle=ITALIC_ANGLE_DEG if target["is_italic"] else 0.0,
        underlinePosition=-110,
        underlineThickness=int(round(spec.stem_h * 0.85)),
        isFixedPitch=1 if target["is_mono"] else 0,
    )
    fb.setupHead(
        unitsPerEm=UPM,
        lowestRecPPEM=8,
        macStyle=(2 if target["is_italic"] else 0),
        created=3880684800,
        modified=3880684800,
    )
    gasp = newTable("gasp")
    gasp.version = 1
    gasp.gaspRange = {0xFFFF: 0x000F}
    fb.font["gasp"] = gasp

    if fea.strip():
        addOpenTypeFeaturesFromString(fb.font, fea)

    _mark_overlap_simple(fb.font)
    fb.save(str(out_path))


def _check_topology(master_paths: list[Path], default_path: Path) -> None:
    d_tt = TTFont(str(default_path))
    d_glyf = d_tt["glyf"]
    for mp in master_paths:
        if mp == default_path:
            continue
        m_tt = TTFont(str(mp))
        m_glyf = m_tt["glyf"]
        for gn in d_tt.getGlyphOrder():
            dg = d_glyf[gn]
            mg = m_glyf[gn]
            if dg.numberOfContours != mg.numberOfContours:
                raise RuntimeError(f"Contour mismatch on {gn!r}: {default_path.name}={dg.numberOfContours} vs {mp.name}={mg.numberOfContours}")
            if dg.numberOfContours > 0:
                if list(dg.endPtsOfContours) != list(mg.endPtsOfContours):
                    raise RuntimeError(f"Point count mismatch on {gn!r}: {default_path.name}={dg.endPtsOfContours} vs {mp.name}={mg.endPtsOfContours}")
                dg_on = [bool(f & 1) for f in dg.flags]
                mg_on = [bool(f & 1) for f in mg.flags]
                if dg_on != mg_on:
                    raise RuntimeError(f"On-curve flag mismatch on {gn!r}: {mp.name}")


def compile_vf(target: dict) -> tuple[Path, Path]:
    DIST_DIR.mkdir(parents=True, exist_ok=True)
    WEB_FONTS_DIR.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="stoch-vf-") as tmpdir:
        tmp = Path(tmpdir)
        ds = DesignSpaceDocument()

        a_spec = AxisDescriptor()
        a_spec.name = "Spectrum"
        a_spec.tag = "SPEC"
        a_spec.minimum = 360
        a_spec.default = DEFAULT_SPEC
        a_spec.maximum = 700
        ds.addAxis(a_spec)

        a_wght = AxisDescriptor()
        a_wght.name = "Weight"
        a_wght.tag = "wght"
        a_wght.minimum = 300
        a_wght.default = DEFAULT_WGHT
        a_wght.maximum = 700
        ds.addAxis(a_wght)

        master_paths: list[Path] = []
        default_path: Path | None = None
        for nm in SPEC_STOPS:
            for wght in WGHT_STOPS:
                mp = tmp / f"{target['ps_prefix']}-S{nm}W{wght}.ttf"
                _build_master(target, nm, wght, mp)
                master_paths.append(mp)
                if nm == DEFAULT_SPEC and wght == DEFAULT_WGHT:
                    default_path = mp
                sd = SourceDescriptor()
                sd.path = str(mp)
                sd.name = f"S{nm}W{wght}"
                sd.location = {"Spectrum": nm, "Weight": wght}
                ds.addSource(sd)

        assert default_path is not None
        _check_topology(master_paths, default_path)

        ds_path = tmp / "designspace.designspace"
        ds.write(str(ds_path))

        vf, _, _ = varlib_build(ds_path)
        _mark_overlap_simple(vf)

        # OpenType STAT table naming SPEC and wght stops
        buildStatTable(
            vf,
            axes=[
                dict(
                    tag="SPEC",
                    name="Spectrum (nm)",
                    values=[
                        dict(value=360, name="Ultraviolet 360nm"),
                        dict(value=525, name="Green 525nm"),
                        dict(value=666, name="Canonical 666nm", flags=0x2),
                        dict(value=700, name="Red 700nm"),
                    ],
                ),
                dict(
                    tag="wght",
                    name="Weight",
                    values=[
                        dict(value=300, name="Light"),
                        dict(value=400, name="Regular", flags=0x2),
                        dict(value=700, name="Bold"),
                    ],
                ),
            ],
        )

        # Ensure clean fvar/name/STAT/head defaults
        vf["head"].created = 3880684800
        vf["head"].modified = 3880684800
        ttf_out = DIST_DIR / target["ttf_name"]
        vf.save(str(ttf_out))

        woff2_out = WEB_FONTS_DIR / target["woff2_name"]
        woff2_compress(str(ttf_out), str(woff2_out))
        return ttf_out, woff2_out


def verify_vfs() -> None:
    errors: list[str] = []
    coords_check = [
        (360, 300), (360, 400), (360, 700), (525, 400),
        (666, 400), (700, 400), (700, 700),
    ]
    for target in VF_TARGETS:
        ttf_p = DIST_DIR / target["ttf_name"]
        w2_p = WEB_FONTS_DIR / target["woff2_name"]
        if not ttf_p.is_file() or not w2_p.is_file():
            errors.append(f"Missing VF outputs for {target['family']} {target['subfamily']}")
            continue
        w2_kb = w2_p.stat().st_size / 1024.0
        ttf_kb = ttf_p.stat().st_size / 1024.0
        if w2_kb > 300.0:
            errors.append(f"{w2_p.name} exceeds 300 KB ({w2_kb:.1f} KB)")
        tt = TTFont(str(ttf_p))
        for req_tbl in ("fvar", "gvar", "HVAR", "STAT"):
            if req_tbl not in tt:
                errors.append(f"{ttf_p.name}: missing required table {req_tbl}")
        axes = [(a.axisTag, a.minValue, a.defaultValue, a.maxValue) for a in tt["fvar"].axes]
        expected_axes = [("SPEC", 360.0, 666.0, 700.0), ("wght", 300.0, 400.0, 700.0)]
        if axes != expected_axes:
            errors.append(f"{ttf_p.name}: unexpected axes {axes} != {expected_axes}")

        # Verify OVERLAP_SIMPLE flag on multi-contour simple glyphs
        for gn in ("O", "zero", "eight", "uni0424"):
            g = tt["glyf"][gn]
            if g.numberOfContours >= 2:
                if not getattr(g, "flags", None):
                    g.getCoordinates(tt["glyf"])
                if not (g.flags[0] & 0x0040):
                    errors.append(f"{ttf_p.name}: OVERLAP_SIMPLE missing on {gn!r}")

        advs_by_spec: dict[int, dict[str, int]] = {}
        for nm, wght in coords_check:
            inst = instantiateVariableFont(TTFont(str(ttf_p)), {"SPEC": nm, "wght": wght}, inplace=False)
            gs = inst.getGlyphSet()
            hmtx = inst["hmtx"]
            for hole_g in ("O", "o", "zero", "eight", "e", "g", "uni041E", "uni0424", "uni042E"):
                ap = AreaPen(gs)
                gs[hole_g].draw(ap)
                if ap.value >= 0:
                    errors.append(f"{ttf_p.name} @({nm},{wght}): inverted winding on {hole_g!r} (area={ap.value:.1f})")
            if target["is_mono"]:
                bad = [gn for gn, (av, _) in hmtx.metrics.items() if av not in (0, MONO_ADVANCE)]
                if bad:
                    errors.append(f"{ttf_p.name} @({nm},{wght}): non-fixed pitch {bad[:6]}")
            elif wght == 400 or nm == 700:
                advs_by_spec.setdefault(nm, {k: hmtx[k][0] for k in ("O", "A", "n")})

        if not target["is_mono"]:
            for ch in ("O", "A", "n"):
                seq = [advs_by_spec[nm][ch] for nm in (700, 666, 525, 360)]
                if not (seq[0] > seq[1] > seq[2] > seq[3]):
                    errors.append(f"{ttf_p.name}: advance width not strictly decreasing for {ch!r}: {seq}")

        print(
            f"  VF OK: {w2_p.name:<34} | ttf={ttf_kb:5.1f} KB | woff2={w2_kb:5.1f} KB "
            f"| glyphs={len(tt.getGlyphOrder()):>3} | axes={axes}"
        )

    if errors:
        print("\nVARIABLE FONT VERIFICATION FAILED:")
        for e in errors:
            print(f"  - {e}")
        sys.exit(1)
    print("\nALL 3 SPECTRAL VARIABLE FONTS VERIFIED SUCCESSFULLY.")


def _inst_font(ttf_path: Path, nm: int, wght: int, px: int) -> ImageFont.FreeTypeFont:
    inst = instantiateVariableFont(TTFont(str(ttf_path)), {"SPEC": nm, "wght": wght}, inplace=False)
    buf = io.BytesIO()
    inst.save(buf)
    buf.seek(0)
    return ImageFont.truetype(buf, px)


def _inst_static_woff(woff_path: Path, wght: int, px: int) -> ImageFont.FreeTypeFont:
    tt = TTFont(str(woff_path))
    if "fvar" in tt:
        inst = instantiateVariableFont(tt, {"wght": wght}, inplace=False)
        tt = inst
    buf = io.BytesIO()
    tt.save(buf)
    buf.seek(0)
    return ImageFont.truetype(buf, px)


def render_morph_specimen() -> None:
    SPECIMEN_DIR.mkdir(parents=True, exist_ok=True)
    ui_vf = DIST_DIR / "TelosStochs-Spectral-VF.ttf"
    ui_it_vf = DIST_DIR / "TelosStochs-Spectral-Italic-VF.ttf"
    code_vf = DIST_DIR / "SkoposStochs-Spectral-VF.ttf"

    stops = [
        (700, "700 nm · Red (Humanist)", "#ff7b6b"),
        (666, "666 nm · Canonical T7 (Zed)", "#ff906f"),
        (575, "575 nm · Gold (T5)", "#f2cb4b"),
        (525, "525 nm · Green (Grotesk T4)", "#48cf8a"),
        (455, "455 nm · Blue (T3)", "#4cc9ff"),
        (360, "360 nm · UV (Laser T1)", "#c79eff"),
    ]

    im = Image.new("RGB", (1520, 1280), "#0b0e12")
    dr = ImageDraw.Draw(im)
    f_hdr = _inst_font(ui_vf, 666, 700, 24)
    f_lbl = _inst_font(ui_vf, 525, 400, 13)
    dr.text((40, 24), "STOCHOLOGY SPECTRAL VARIABLE FONTS — Continuous SPEC (700 nm ↔ 360 nm) × wght (300–700)", fill="#ff906f", font=f_hdr)
    dr.line([(40, 62), (1480, 62)], fill="#2b3340", width=1)

    y = 78
    dr.text((40, y), "TELOS STOCHS SPECTRAL (UI / PROSE) — width, contrast, bowl squircle k, flare/bevel, kite dots & tails morph live", fill="#9fabff", font=_inst_font(ui_vf, 666, 700, 14))
    y += 26
    for nm, label, col in stops:
        dr.rectangle([40, y, 1480, y + 66], fill="#11151b")
        dr.text((54, y + 8), label, fill=col, font=f_lbl)
        dr.text((310, y + 6), "Stochology · Q R K M a g f t 0 1 7 & ? * — Ação, Órgão, στόχος, τέλος", fill="#e6eaf0", font=_inst_font(ui_vf, nm, 400, 23))
        dr.text((310, y + 36), "Русский: ДЖФЩЭЮЯ бдфщэюя  ·  Bold 700: M_Leontief = min(S_epi, S_vital, S_gov)", fill="#cbd5e1", font=_inst_font(ui_vf, nm, 700, 17))
        y += 72

    y += 12
    dr.text((40, y), "TELOS STOCHS SPECTRAL ITALIC — cursive a, descending f, Cyrillic cursive г/и/п/т", fill="#f2cb4b", font=_inst_font(ui_vf, 666, 700, 14))
    y += 24
    for nm, label, col in [(700, "700 nm Italic", "#ff7b6b"), (666, "666 nm Italic", "#ff906f"), (525, "525 nm Italic", "#48cf8a"), (360, "360 nm Italic", "#c79eff")]:
        dr.rectangle([40, y, 1480, y + 40], fill="#11151b")
        dr.text((54, y + 11), label, fill=col, font=f_lbl)
        dr.text((310, y + 7), "a f g e i l m n r u y  ·  теория и практика: г и п т  ·  kairós, mētis, sēmeîa", fill="#e6eaf0", font=_inst_font(ui_it_vf, nm, 400, 22))
        y += 46

    y += 14
    dr.text((40, y), "SKOPOS STOCHS SPECTRAL (CODE, FIXED 540 UPM) — identical column grid across every wavelength + calt ligatures", fill="#48cf8a", font=_inst_font(ui_vf, 666, 700, 14))
    y += 24
    for nm, label, col in [(700, "700 nm Mono", "#ff7b6b"), (666, "666 nm Mono", "#ff906f"), (525, "525 nm Mono", "#48cf8a"), (360, "360 nm Mono", "#c79eff")]:
        dr.rectangle([40, y, 1480, y + 40], fill="#11151b")
        dr.text((54, y + 11), label, fill=col, font=f_lbl)
        dr.text((310, y + 8), "fn fold(e: i64, v: i64) -> i64 { if e != 0 && v >= 1 { e } else { 0 } } // 0O 1lI", fill="#e6eaf0", font=_inst_font(code_vf, nm, 400, 19))
        y += 46

    y += 16
    dr.text((40, y), "NON-WESTERN MULTI-SCRIPT SPECTRAL ADAPTATION (WARM 700 nm Naskh/Serif ↔ COOL 360 nm Sans/Geometric)", fill="#4cc9ff", font=_inst_font(ui_vf, 666, 700, 14))
    y += 26
    naskh = WEB_FONTS_DIR / "noto-naskh-arabic.woff2"
    sans_ar = WEB_FONTS_DIR / "noto-sans-arabic.woff2"
    serif_dv = WEB_FONTS_DIR / "noto-serif-devanagari.woff2"
    sans_dv = WEB_FONTS_DIR / "noto-sans-devanagari.woff2"
    ms_rows = [
        ("700 nm · Arabic (Naskh w455)", naskh, 455, "#ff7b6b", "العلم والعمل تحت عدم اليقين   ستوكولوجيا"),
        ("360 nm · Arabic (Sans w320)", sans_ar, 320, "#c79eff", "العلم والعمل تحت عدم اليقين   ستوكولوجيا"),
        ("700 nm · Devanagari (Serif w455)", serif_dv, 455, "#ff7b6b", "अनिश्चितता में लक्ष्य का सिद्धांत और नीति   स्तोकॉलॉजी"),
        ("360 nm · Devanagari (Sans w320)", sans_dv, 320, "#c79eff", "अनिश्चितता में लक्ष्य का सिद्धांत और नीति   स्तोकॉलॉजी"),
    ]
    for lbl, wp, wght, col, sample in ms_rows:
        if not wp.is_file():
            continue
        dr.rectangle([40, y, 1480, y + 48], fill="#11151b")
        dr.text((54, y + 15), lbl, fill=col, font=f_lbl)
        try:
            dr.text((310, y + 8), sample, fill="#e6eaf0", font=_inst_static_woff(wp, wght, 26))
        except Exception:
            dr.text((310, y + 12), f"[Pillow shaping unavailable for {wp.name}]", fill="#9aa5b4", font=f_lbl)
        y += 54

    dr.text((40, y + 8), "Fixed-topology quadratic outlines · OVERLAP_SIMPLE · zero JS glyph regeneration · 60-120 fps via CSS font-variation-settings: 'SPEC' var(--sp-nm)", fill="#9aa5b4", font=f_lbl)
    out = SPECIMEN_DIR / "spectral-morph-360-700nm.png"
    im.save(out, optimize=True)
    print(f"Rendered spectral morph specimen: {out}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--verify", action="store_true")
    parser.add_argument("--no-specimens", action="store_true")
    args = parser.parse_args()

    for target in VF_TARGETS:
        ttf_out, w2_out = compile_vf(target)
        print(f"Built {ttf_out.name} & {w2_out.name} ({w2_out.stat().st_size / 1024.0:.1f} KB)")
    if not args.no_specimens:
        render_morph_specimen()
    if args.verify:
        verify_vfs()


if __name__ == "__main__":
    main()
