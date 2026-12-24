"""Diacritics, Latin-1 Supplement, European, Stochology scholarly transliteration,
and typographic punctuation for Skopos Stochs (code) and Telos Stochs (UI).
"""

from __future__ import annotations

import pathops

from geometry import (
    circle_path,
    clip_rect,
    diagonal_bar,
    kite_dot,
    poly_path,
    rect_path,
    stroke_cubic,
    stroke_polyline,
    superellipse_ring,
    transform_path,
    union_all,
)
from metrics import (
    CAP_HEIGHT,
    DESCENDER_DEPTH,
    ITALIC_SLOPE,
    OVERSHOOT,
    StyleSpec,
    X_HEIGHT,
    glyph_advance,
)


def _accent_path(kind: str, cx: float, y_base: float, sv: float, sh: float) -> pathops.Path:
    """Build crisp optical diacritic mark centered horizontally at cx, sitting above y_base."""
    w = max(sv * 1.9, 130.0)
    h = max(sh * 1.45, 92.0)
    sw = sh * 0.86
    if kind == "acute":
        return diagonal_bar(cx - w * 0.30, y_base, cx + w * 0.42, y_base + h, sw, cap_flat_y=True)
    if kind == "grave":
        return diagonal_bar(cx + w * 0.30, y_base, cx - w * 0.42, y_base + h, sw, cap_flat_y=True)
    if kind == "circumflex":
        return stroke_polyline(
            [(cx - w * 0.62, y_base + 4), (cx, y_base + h + 4), (cx + w * 0.62, y_base + 4)],
            sw * 0.88,
            join_miter=False,
        )
    if kind == "caron":
        return stroke_polyline(
            [(cx - w * 0.62, y_base + h), (cx, y_base + 4), (cx + w * 0.62, y_base + h)],
            sw * 0.88,
            join_miter=False,
        )
    if kind == "tilde":
        return stroke_cubic(
            (cx - w * 0.72, y_base + h * 0.25),
            (cx - w * 0.24, y_base + h * 1.05),
            (cx + w * 0.24, y_base - h * 0.15),
            (cx + w * 0.72, y_base + h * 0.72),
            sw * 0.88,
            sw * 0.86,
        )
    if kind == "macron":
        return rect_path(cx - w * 0.68, y_base + 24, cx + w * 0.68, y_base + 24 + sw * 0.86)
    if kind == "dieresis":
        ds = max(sv * 1.08, 70.0)
        gap = max(w * 0.45, ds * 0.82)
        return union_all([
            kite_dot(cx - gap, y_base + 18 + ds * 0.5, ds),
            kite_dot(cx + gap, y_base + 18 + ds * 0.5, ds),
        ])
    if kind == "ring":
        r = max(sv * 0.92, 64.0)
        return superellipse_ring(cx - r, y_base + 8, cx + r, y_base + 8 + r * 2.0, sw * 0.68, sw * 0.68, k=0.56)
    if kind == "breve":
        return stroke_cubic(
            (cx - w * 0.58, y_base + h * 0.88),
            (cx - w * 0.34, y_base + 4),
            (cx + w * 0.34, y_base + 4),
            (cx + w * 0.58, y_base + h * 0.88),
            sw * 0.86,
            sw * 0.84,
        )
    if kind == "dotabove":
        ds = max(sv * 1.12, 74.0)
        return kite_dot(cx, y_base + 16 + ds * 0.5, ds)
    if kind == "dotbelow":
        ds = max(sv * 1.10, 72.0)
        return kite_dot(cx, -138 + ds * 0.5, ds)
    if kind == "cedilla":
        stem = rect_path(cx - sw * 0.36, -64, cx + sw * 0.36, 10)
        hook = stroke_cubic(
            (cx, -54),
            (cx + w * 0.58, -58),
            (cx + w * 0.56, -158),
            (cx - w * 0.38, -148),
            sw * 0.82,
            sw * 0.80,
        )
        return union_all([stem, hook])
    if kind == "rough":
        rw = max(sv * 1.18, 78.0)
        rh = max(sh * 1.68, 114.0)
        return stroke_cubic(
            (cx + rw * 0.42, y_base + rh),
            (cx - rw * 0.54, y_base + rh * 0.72),
            (cx - rw * 0.54, y_base + rh * 0.30),
            (cx + rw * 0.42, y_base),
            sw * 0.80,
            sw * 0.76,
        )
    if kind == "smooth":
        rw = max(sv * 1.18, 78.0)
        rh = max(sh * 1.68, 114.0)
        return stroke_cubic(
            (cx - rw * 0.42, y_base + rh),
            (cx + rw * 0.54, y_base + rh * 0.72),
            (cx + rw * 0.54, y_base + rh * 0.30),
            (cx - rw * 0.42, y_base),
            sw * 0.80,
            sw * 0.76,
        )
    return pathops.Path()


def _dotless_i(base_i: pathops.Path, adv: int) -> pathops.Path:
    """Strip the upper dot from i/j by clipping below X_HEIGHT + 24."""
    return clip_rect(base_i, -200, DESCENDER_DEPTH - 60, adv + 200, X_HEIGHT + 24)


# Map: (unicode_char, glyph_name, base_glyph_name, accent_kind, is_upper)
PRECOMPOSED_LATIN: list[tuple[str, str, str, str, bool]] = [
    # Portuguese + Latin-1 full
    ("À", "Agrave", "A", "grave", True),
    ("Á", "Aacute", "A", "acute", True),
    ("Â", "Acircumflex", "A", "circumflex", True),
    ("Ã", "Atilde", "A", "tilde", True),
    ("Ä", "Adieresis", "A", "dieresis", True),
    ("Å", "Aring", "A", "ring", True),
    ("Ā", "Amacron", "A", "macron", True),
    ("Ç", "Ccedilla", "C", "cedilla", True),
    ("Ć", "Cacute", "C", "acute", True),
    ("Č", "Ccaron", "C", "caron", True),
    ("È", "Egrave", "E", "grave", True),
    ("É", "Eacute", "E", "acute", True),
    ("Ê", "Ecircumflex", "E", "circumflex", True),
    ("Ë", "Edieresis", "E", "dieresis", True),
    ("Ē", "Emacron", "E", "macron", True),
    ("Ì", "Igrave", "I", "grave", True),
    ("Í", "Iacute", "I", "acute", True),
    ("Î", "Icircumflex", "I", "circumflex", True),
    ("Ï", "Idieresis", "I", "dieresis", True),
    ("Ī", "Imacron", "I", "macron", True),
    ("Ñ", "Ntilde", "N", "tilde", True),
    ("Ò", "Ograve", "O", "grave", True),
    ("Ó", "Oacute", "O", "acute", True),
    ("Ô", "Ocircumflex", "O", "circumflex", True),
    ("Õ", "Otilde", "O", "tilde", True),
    ("Ö", "Odieresis", "O", "dieresis", True),
    ("Ō", "Omacron", "O", "macron", True),
    ("Ù", "Ugrave", "U", "grave", True),
    ("Ú", "Uacute", "U", "acute", True),
    ("Û", "Ucircumflex", "U", "circumflex", True),
    ("Ü", "Udieresis", "U", "dieresis", True),
    ("Ū", "Umacron", "U", "macron", True),
    ("Ý", "Yacute", "Y", "acute", True),
    ("Ś", "Sacute", "S", "acute", True),
    ("Š", "Scaron", "S", "caron", True),
    ("Ṣ", "Sdotbelow", "S", "dotbelow", True),
    ("Ṭ", "Tdotbelow", "T", "dotbelow", True),
    ("Ḍ", "Ddotbelow", "D", "dotbelow", True),
    ("Ṇ", "Ndotbelow", "N", "dotbelow", True),
    ("Ḥ", "Hdotbelow", "H", "dotbelow", True),
    ("Ž", "Zcaron", "Z", "caron", True),
    ("Ǎ", "Acaron", "A", "caron", True),
    ("Ǐ", "Icaron", "I", "caron", True),
    ("Ṅ", "Ndotaccent", "N", "dotabove", True),
    # Lowercase
    ("à", "agrave", "a", "grave", False),
    ("á", "aacute", "a", "acute", False),
    ("â", "acircumflex", "a", "circumflex", False),
    ("ã", "atilde", "a", "tilde", False),
    ("ä", "adieresis", "a", "dieresis", False),
    ("å", "aring", "a", "ring", False),
    ("ā", "amacron", "a", "macron", False),
    ("ç", "ccedilla", "c", "cedilla", False),
    ("ć", "cacute", "c", "acute", False),
    ("č", "ccaron", "c", "caron", False),
    ("è", "egrave", "e", "grave", False),
    ("é", "eacute", "e", "acute", False),
    ("ê", "ecircumflex", "e", "circumflex", False),
    ("ë", "edieresis", "e", "dieresis", False),
    ("ē", "emacron", "e", "macron", False),
    ("ì", "igrave", "dotlessi", "grave", False),
    ("í", "iacute", "dotlessi", "acute", False),
    ("î", "icircumflex", "dotlessi", "circumflex", False),
    ("ï", "idieresis", "dotlessi", "dieresis", False),
    ("ī", "imacron", "dotlessi", "macron", False),
    ("ñ", "ntilde", "n", "tilde", False),
    ("ò", "ograve", "o", "grave", False),
    ("ó", "oacute", "o", "acute", False),
    ("ô", "ocircumflex", "o", "circumflex", False),
    ("õ", "otilde", "o", "tilde", False),
    ("ö", "odieresis", "o", "dieresis", False),
    ("ō", "omacron", "o", "macron", False),
    ("ù", "ugrave", "u", "grave", False),
    ("ú", "uacute", "u", "acute", False),
    ("û", "ucircumflex", "u", "circumflex", False),
    ("ü", "udieresis", "u", "dieresis", False),
    ("ū", "umacron", "u", "macron", False),
    ("ý", "yacute", "y", "acute", False),
    ("ÿ", "ydieresis", "y", "dieresis", False),
    ("ś", "sacute", "s", "acute", False),
    ("š", "scaron", "s", "caron", False),
    ("ṣ", "sdotbelow", "s", "dotbelow", False),
    ("ṭ", "tdotbelow", "t", "dotbelow", False),
    ("ḍ", "ddotbelow", "d", "dotbelow", False),
    ("ṇ", "ndotbelow", "n", "dotbelow", False),
    ("ṛ", "rdotbelow", "r", "dotbelow", False),
    ("ḷ", "ldotbelow", "l", "dotbelow", False),
    ("ḥ", "hdotbelow", "h", "dotbelow", False),
    ("ḫ", "hbrevebelow", "h", "dotbelow", False),
    ("ž", "zcaron", "z", "caron", False),
    ("ǎ", "acaron", "a", "caron", False),
    ("ǐ", "icaron", "dotlessi", "caron", False),
    ("ṅ", "ndotaccent", "n", "dotabove", False),
]


def build_diacritics_and_extra_latin(
    style: StyleSpec,
    ascii_glyphs: dict[str, tuple[pathops.Path, int]],
) -> tuple[dict[str, tuple[pathops.Path, int]], dict[int, str]]:
    """Return (glyph_map, unicode_to_glyphname) for extended Latin & typographic punctuation."""
    sv = style.stem_v
    sh = style.stem_h
    C = CAP_HEIGHT
    X = X_HEIGHT
    is_it = style.is_italic

    glyphs: dict[str, tuple[pathops.Path, int]] = {}
    cmap: dict[int, str] = {}

    def put(ch: str, name: str, path: pathops.Path, adv: int) -> None:
        glyphs[name] = (path, adv)
        cmap[ord(ch)] = name

    # dotlessi (U+0131)
    i_path, i_adv = ascii_glyphs["i"]
    di_path = _dotless_i(i_path, i_adv)
    put("ı", "dotlessi", di_path, i_adv)

    # Standalone combining marks (zero-width)
    for ch, gname, kind in [
        ("\u0300", "gravecomb", "grave"),
        ("\u0301", "acutecomb", "acute"),
        ("\u0302", "circumflexcomb", "circumflex"),
        ("\u0303", "tildecomb", "tilde"),
        ("\u0304", "macroncomb", "macron"),
        ("\u0306", "brevecomb", "breve"),
        ("\u0307", "dotabovecomb", "dotabove"),
        ("\u0308", "dieresiscomb", "dieresis"),
        ("\u030A", "ringcomb", "ring"),
        ("\u030C", "caroncomb", "caron"),
        ("\u0323", "dotbelowcomb", "dotbelow"),
        ("\u0327", "cedillacomb", "cedilla"),
    ]:
        y_mark = X + 76
        mp = _accent_path(kind, -240.0, y_mark, sv, sh)
        put(ch, gname, mp, 0)

    # Precomposed Latin letters
    for ch, gname, base_name, kind, is_upper in PRECOMPOSED_LATIN:
        base_p, base_adv = glyphs[base_name] if base_name in glyphs else ascii_glyphs[base_name]
        cx = base_adv * 0.5
        if kind in ("cedilla", "dotbelow"):
            y_mark = 0.0
            shift_x = -40.0 * ITALIC_SLOPE if is_it else 0.0
        else:
            y_mark = (C + 68.0) if is_upper else (X + 68.0)
            shift_x = ((y_mark - X * 0.45) * ITALIC_SLOPE) if is_it else 0.0
        mark = _accent_path(kind, cx + shift_x, y_mark, sv, sh)
        if is_it and kind not in ("dotbelow", "ring", "dieresis", "dotabove"):
            mark = transform_path(mark, shear_x=ITALIC_SLOPE * 0.65, cx=cx + shift_x, cy=y_mark + 40)
        put(ch, gname, union_all([base_p, mark]), base_adv)

    # Special European letters: ø Ø ß ł Ł đ Đ æ Æ œ Œ
    o_p, o_adv = ascii_glyphs["o"]
    O_p, O_adv = ascii_glyphs["O"]
    put("ø", "oslash", union_all([o_p, diagonal_bar(48, -32, o_adv - 48, X + 36, sh * 0.78)]), o_adv)
    put("Ø", "Oslash", union_all([O_p, diagonal_bar(52, -38, O_adv - 52, C + 38, sh * 0.80)]), O_adv)

    l_p, l_adv = ascii_glyphs["l"]
    L_p, L_adv = ascii_glyphs["L"]
    put("ł", "lslash", union_all([l_p, diagonal_bar(l_adv * 0.14, X * 0.48, l_adv * 0.86, X * 0.76, sh * 0.78)]), l_adv)
    put("Ł", "Lslash", union_all([L_p, diagonal_bar(L_adv * 0.06, C * 0.36, L_adv * 0.62, C * 0.60, sh * 0.80)]), L_adv)

    d_p, d_adv = ascii_glyphs["d"]
    D_p, D_adv = ascii_glyphs["D"]
    put("đ", "dcroat", union_all([d_p, rect_path(d_adv * 0.42, C * 0.76, d_adv - 18, C * 0.76 + sh * 0.80)]), d_adv)
    put("Đ", "Dcroat", union_all([D_p, rect_path(12, C * 0.48, D_adv * 0.56, C * 0.48 + sh * 0.82)]), D_adv)

    # Open-E (ɛ / Ɛ) for Akan/Twi and modifier left half-ring (ʿ) for Arabic transliteration
    from geometry import subtract
    for ch_e, nm_e, h_e, s_f in [("ɛ", "epsilonlatin", X, 0.88), ("Ɛ", "Epsilonlatin", C, 0.92)]:
        e_adv = glyph_advance(style, ch_e)
        ep_pad = 48.0 if style.is_mono else 52.0
        ex0, ex1 = ep_pad, e_adv - ep_pad
        e_ring = union_all([
            superellipse_ring(ex0, h_e * 0.46, ex1, h_e + OVERSHOOT * 0.5, sv * s_f, sh * s_f, k=0.58),
            superellipse_ring(ex0, -OVERSHOOT * 0.5, ex1, h_e * 0.54, sv * s_f, sh * s_f, k=0.58),
        ])
        e_p = subtract(e_ring, [
            rect_path((ex0 + ex1) * 0.62, h_e * 0.58, ex1 + 24, h_e * 0.84),
            rect_path((ex0 + ex1) * 0.62, h_e * 0.16, ex1 + 24, h_e * 0.42),
        ])
        if is_it:
            e_p = transform_path(e_p, sx=0.985, shear_x=ITALIC_SLOPE, cx=e_adv * 0.5, cy=X * 0.45)
        put(ch_e, nm_e, e_p, e_adv)

    ayn_adv = glyph_advance(style, "ʿ")
    ayn_cx = ayn_adv * 0.5
    ayn_r = min(ayn_adv * 0.34, max(sv * 1.05, 76.0))
    ayn_p = stroke_cubic(
        (ayn_cx + ayn_r * 0.52, C * 0.94),
        (ayn_cx - ayn_r * 0.72, C * 0.90),
        (ayn_cx - ayn_r * 0.72, C * 0.68),
        (ayn_cx + ayn_r * 0.52, C * 0.64),
        sv * 0.76, sh * 0.74,
    )
    if is_it:
        ayn_p = transform_path(ayn_p, sx=0.985, shear_x=ITALIC_SLOPE, cx=ayn_cx, cy=X * 0.45)
    put("ʿ", "modleftc", ayn_p, ayn_adv)

    # Eszett ß
    ss_adv = glyph_advance(style, "ß")
    ss_x0, ss_x1 = 52.0, ss_adv - 48.0
    ss_stem = rect_path(ss_x0, 0, ss_x0 + sv, C - 95)
    ss_top = stroke_cubic(
        (ss_x0 + sv * 0.5, C - 110),
        (ss_x0 + sv * 0.5, C + OVERSHOOT - sh * 0.38),
        (ss_x1 - sv * 0.45, C + OVERSHOOT - sh * 0.38),
        (ss_x1 - sv * 0.65, C * 0.56),
        sv * 0.94, sh * 0.92,
    )
    ss_bot = stroke_cubic(
        (ss_x1 - sv * 0.72, C * 0.56),
        (ss_x1 - sv * 0.20, C * 0.50),
        (ss_x1 - sv * 0.32, -OVERSHOOT + sh * 0.42),
        (ss_x0 + sv * 1.45, sh * 0.60),
        sv * 0.96, sh * 0.94,
    )
    ss_p = union_all([ss_stem, ss_top, ss_bot])
    if is_it:
        ss_p = transform_path(ss_p, sx=0.985, shear_x=ITALIC_SLOPE, cx=ss_adv * 0.5, cy=X * 0.45)
    put("ß", "germandbls", ss_p, ss_adv)

    # Ligature letters æ Æ œ Œ (clean scaled compositions)
    for ch, gname, left_k, right_k in [
        ("æ", "ae", "a", "e"),
        ("Æ", "AE", "A", "E"),
        ("œ", "oe", "o", "e"),
        ("Œ", "OE", "O", "E"),
    ]:
        adv = glyph_advance(style, ch)
        lp, la = ascii_glyphs[left_k]
        rp, ra = ascii_glyphs[right_k]
        sx = (adv * 0.56) / max(la, 1)
        sx2 = (adv * 0.56) / max(ra, 1)
        p1 = transform_path(lp, sx=sx, tx=-24)
        p2 = transform_path(rp, sx=sx2, tx=adv * 0.43)
        put(ch, gname, union_all([p1, p2]), adv)

    # --- Typographic Punctuation & Editorial Symbols ---
    dot_sz = max(sv * 1.15, 76.0)

    def _put_dash(ch: str, name: str, margin: float) -> None:
        adv = glyph_advance(style, ch)
        put(ch, name, rect_path(margin, C * 0.40 - sh * 0.46, adv - margin, C * 0.40 + sh * 0.46), adv)

    _put_dash("–", "endash", 28.0 if not style.is_mono else 18.0)
    _put_dash("—", "emdash", 12.0 if not style.is_mono else 0.0)

    # Ellipsis …
    el_adv = glyph_advance(style, "…")
    el_ds = max(sv * 1.08, 72.0)
    put("…", "ellipsis", union_all([
        kite_dot(el_adv * frac, el_ds * 0.52, el_ds)
        for frac in (0.18, 0.50, 0.82)
    ]), el_adv)

    # Middle dot · and Bullet •
    md_adv = glyph_advance(style, "·")
    put("·", "periodcentered", kite_dot(md_adv * 0.5, C * 0.42, dot_sz * 1.06), md_adv)
    bl_adv = glyph_advance(style, "•")
    br = max(sv * 1.35, 92.0)
    put("•", "bullet", circle_path(bl_adv * 0.5, C * 0.42, br), bl_adv)

    # Smart quotes ‘ ’ “ ”
    def _quote_single(cx: float, open_q: bool) -> pathops.Path:
        qsz = max(sv * 1.12, 76.0)
        if open_q:
            d = kite_dot(cx, C - qsz * 1.25, qsz)
            t = poly_path([(cx - qsz * 0.44, C - qsz * 0.92), (cx - qsz * 0.44, C - qsz * 0.20), (cx + qsz * 0.24, C + 52), (cx + qsz * 0.50, C + 32), (cx - qsz * 0.06, C - qsz * 0.52)])
            return union_all([d, t])
        d = kite_dot(cx, C - qsz * 0.25, qsz)
        t = poly_path([(cx + qsz * 0.44, C - qsz * 0.25), (cx + qsz * 0.44, C - qsz * 0.95), (cx - qsz * 0.24, C - qsz * 1.90), (cx - qsz * 0.50, C - qsz * 1.70), (cx + qsz * 0.06, C - qsz * 0.78)])
        return union_all([d, t])

    for ch, name, is_open, dbl in [
        ("‘", "quoteleft", True, False),
        ("’", "quoteright", False, False),
        ("“", "quotedblleft", True, True),
        ("”", "quotedblright", False, True),
    ]:
        adv = glyph_advance(style, ch)
        if dbl:
            off = 76.0 if not style.is_mono else 86.0
            put(ch, name, union_all([_quote_single(adv * 0.5 - off, is_open), _quote_single(adv * 0.5 + off, is_open)]), adv)
        else:
            put(ch, name, _quote_single(adv * 0.5, is_open), adv)

    # Guillemets « »
    for ch, name, left_dir in [("«", "guillemotleft", True), ("»", "guillemotright", False)]:
        adv = glyph_advance(style, ch)
        cx = adv * 0.5
        dx = 78.0
        parts = []
        for off in (-68.0, 68.0):
            if left_dir:
                pts = [(cx + off + dx * 0.5, X * 0.80), (cx + off - dx * 0.5, X * 0.46), (cx + off + dx * 0.5, X * 0.12)]
            else:
                pts = [(cx + off - dx * 0.5, X * 0.80), (cx + off + dx * 0.5, X * 0.46), (cx + off - dx * 0.5, X * 0.12)]
            parts.append(stroke_polyline(pts, sh * 0.82, join_miter=False))
        put(ch, name, union_all(parts), adv)

    # Section §, Pilcrow ¶, Dagger †, Double Dagger ‡
    sec_adv = glyph_advance(style, "§")
    s_p, s_adv = ascii_glyphs["s"]
    s1 = transform_path(s_p, sx=0.84, sy=0.84, tx=(sec_adv - s_adv * 0.84) * 0.5, ty=240)
    s2 = transform_path(s_p, sx=0.84, sy=0.84, tx=(sec_adv - s_adv * 0.84) * 0.5, ty=-75)
    put("§", "section", union_all([s1, s2]), sec_adv)

    pil_adv = glyph_advance(style, "¶")
    put("¶", "paragraph", union_all([
        rect_path(pil_adv * 0.52, -70, pil_adv * 0.52 + sv * 0.84, C),
        rect_path(pil_adv * 0.72, -70, pil_adv * 0.72 + sv * 0.84, C),
        rect_path(pil_adv * 0.34, C - sh * 0.88, pil_adv * 0.84, C),
        superellipse_ring(pil_adv * 0.16, C * 0.44, pil_adv * 0.58, C, sv * 0.86, sh * 0.86, k=0.58),
    ]), pil_adv)

    dag_adv = glyph_advance(style, "†")
    put("†", "dagger", union_all([
        rect_path(dag_adv * 0.5 - sv * 0.44, -90, dag_adv * 0.5 + sv * 0.44, C),
        rect_path(dag_adv * 0.16, C * 0.62, dag_adv * 0.84, C * 0.62 + sh * 0.88),
    ]), dag_adv)
    put("‡", "daggerdbl", union_all([
        rect_path(dag_adv * 0.5 - sv * 0.44, -90, dag_adv * 0.5 + sv * 0.44, C),
        rect_path(dag_adv * 0.16, C * 0.64, dag_adv * 0.84, C * 0.64 + sh * 0.86),
        rect_path(dag_adv * 0.16, C * 0.24, dag_adv * 0.84, C * 0.24 + sh * 0.86),
    ]), dag_adv)

    # Degree °, ±, ×, ÷
    deg_adv = glyph_advance(style, "°")
    dr = 104.0
    put("°", "degree", superellipse_ring(deg_adv * 0.5 - dr, C - dr * 2.0, deg_adv * 0.5 + dr, C, sv * 0.76, sh * 0.76, k=0.58), deg_adv)

    pm_adv = glyph_advance(style, "±")
    put("±", "plusminus", union_all([
        rect_path(52, C * 0.52 - sh * 0.45, pm_adv - 52, C * 0.52 + sh * 0.45),
        rect_path(pm_adv * 0.5 - sv * 0.45, C * 0.52 - 175, pm_adv * 0.5 + sv * 0.45, C * 0.52 + 175),
        rect_path(52, C * 0.14 - sh * 0.45, pm_adv - 52, C * 0.14 + sh * 0.45),
    ]), pm_adv)

    mul_adv = glyph_advance(style, "×")
    r_m = 165.0
    cy_m = C * 0.42
    put("×", "multiply", union_all([
        diagonal_bar(mul_adv * 0.5 - r_m, cy_m - r_m, mul_adv * 0.5 + r_m, cy_m + r_m, sh * 0.94),
        diagonal_bar(mul_adv * 0.5 - r_m, cy_m + r_m, mul_adv * 0.5 + r_m, cy_m - r_m, sh * 0.94),
    ]), mul_adv)

    div_adv = glyph_advance(style, "÷")
    put("÷", "divide", union_all([
        rect_path(52, cy_m - sh * 0.46, div_adv - 52, cy_m + sh * 0.46),
        kite_dot(div_adv * 0.5, cy_m + 122 + dot_sz * 0.48, dot_sz * 1.02),
        kite_dot(div_adv * 0.5, cy_m - 122 - dot_sz * 0.48, dot_sz * 1.02),
    ]), div_adv)

    # Currency & Legal: € £ ¥ © ® ™
    c_p, c_adv = ascii_glyphs["C"]
    eu_adv = glyph_advance(style, "€")
    c_shifted = transform_path(c_p, tx=(eu_adv - c_adv) * 0.5 + 16)
    put("€", "Euro", union_all([
        c_shifted,
        rect_path(24, C * 0.56, eu_adv * 0.72, C * 0.56 + sh * 0.80),
        rect_path(24, C * 0.34, eu_adv * 0.66, C * 0.34 + sh * 0.80),
    ]), eu_adv)

    lb_adv = glyph_advance(style, "£")
    put("£", "sterling", union_all([
        stroke_cubic((lb_adv * 0.78, C * 0.76), (lb_adv * 0.72, C + OVERSHOOT), (lb_adv * 0.26, C + OVERSHOOT), (lb_adv * 0.28, C * 0.62), sv * 0.92, sh * 0.90),
        rect_path(lb_adv * 0.28 - sv * 0.46, 0, lb_adv * 0.28 + sv * 0.46, C * 0.64),
        rect_path(lb_adv * 0.14, 0, lb_adv * 0.86, sh),
        rect_path(lb_adv * 0.12, C * 0.44, lb_adv * 0.72, C * 0.44 + sh * 0.85),
    ]), lb_adv)

    y_p, y_adv = ascii_glyphs["Y"]
    yn_adv = glyph_advance(style, "¥")
    put("¥", "yen", union_all([
        transform_path(y_p, tx=(yn_adv - y_adv) * 0.5),
        rect_path(yn_adv * 0.18, C * 0.40, yn_adv * 0.82, C * 0.40 + sh * 0.80),
        rect_path(yn_adv * 0.18, C * 0.20, yn_adv * 0.82, C * 0.20 + sh * 0.80),
    ]), yn_adv)

    for ch, name, inner_k in [("©", "copyright", "C"), ("®", "registered", "R")]:
        adv = glyph_advance(style, ch)
        rad = min(adv * 0.44, C * 0.46)
        cy = C * 0.50
        ring = superellipse_ring(adv * 0.5 - rad, cy - rad, adv * 0.5 + rad, cy + rad, sv * 0.72, sh * 0.72, k=0.56)
        ip, ia = ascii_glyphs[inner_k]
        sc = 0.52
        inner = transform_path(ip, sx=sc, sy=sc, tx=adv * 0.5 - ia * sc * 0.5, ty=cy - C * sc * 0.5)
        put(ch, name, union_all([ring, inner]), adv)

    tm_adv = glyph_advance(style, "™")
    tp, ta = ascii_glyphs["T"]
    mp, _ = ascii_glyphs["M"]
    sc = 0.44
    put("™", "trademark", union_all([
        transform_path(tp, sx=sc, sy=sc, tx=36, ty=C * 0.54),
        transform_path(mp, sx=sc, sy=sc, tx=36 + ta * sc * 0.95, ty=C * 0.54),
    ]), tm_adv)

    return glyphs, cmap
