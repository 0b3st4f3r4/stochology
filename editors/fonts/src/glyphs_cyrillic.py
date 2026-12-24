"""Complete Russian & Slavic Cyrillic glyph set for Skopos Stochs & Telos Stochs (static 666 nm).

Covers U+0410-U+044F (А-Я, а-я), Ё/ё (U+0401/0451), Ukrainian/Slavic extensions
Є/є (U+0404/0454), І/і (U+0406/0456), Ї/ї (U+0407/0457), Ґ/ґ (U+0490/0491), and № (U+2116).
Includes genuine cursive italic lowercase forms for т, г, п, и, й when style.is_italic.
"""

from __future__ import annotations

import pathops

from geometry import (
    clip_rect,
    diagonal_bar,
    kite_dot,
    rect_path,
    stroke_cubic,
    subtract,
    superellipse_path,
    superellipse_ring,
    transform_path,
    union_all,
)
from glyphs_diacritics import _accent_path
from metrics import (
    CAP_HEIGHT,
    DESCENDER_DEPTH,
    ITALIC_SLOPE,
    OVERSHOOT,
    StyleSpec,
    X_HEIGHT,
    glyph_advance,
)


def _sidebearing(style: StyleSpec, adv: float) -> tuple[float, float]:
    if style.is_mono:
        pad = 48.0 if style.weight_class <= 400 else 42.0
        return (pad, adv - pad)
    pad = 50.0 if style.weight_class <= 400 else 46.0
    return (pad, adv - pad)


def _d_bowl(x0: float, x1: float, y0: float, y1: float, sw_v: float, sw_h: float, k: float = 0.62) -> pathops.Path:
    ym = (y0 + y1) * 0.5
    cx = x0 + (x1 - x0) * 0.44
    rx = max(sw_v + 6.0, x1 - cx)
    ry = (y1 - y0) * 0.5
    outer = superellipse_path(cx, ym, rx, ry, k=k)
    inner = superellipse_path(cx + sw_v * 0.06, ym, max(8.0, rx - sw_v * 0.96), max(8.0, ry - sw_h * 0.94), k=max(0.50, k - 0.04))
    half = clip_rect(subtract(outer, [inner]), x0 + sw_v * 0.3, y0 - 2.0, x1 + 20.0, y1 + 2.0)
    return union_all([
        rect_path(x0, y0, x0 + sw_v, y1),
        half,
        rect_path(x0, y1 - sw_h, cx + 10.0, y1),
        rect_path(x0, y0, cx + 10.0, y0 + sw_h),
    ])


def _open_c_left(x0: float, x1: float, y0: float, y1: float, sw_v: float, sw_h: float) -> pathops.Path:
    ring = superellipse_ring(x0, y0 - OVERSHOOT, x1, y1 + OVERSHOOT, sw_v, sw_h, k=0.60)
    ym = (y0 + y1) * 0.5
    return subtract(ring, [rect_path(x0 - 24.0, ym - (y1 - y0) * 0.22, (x0 + x1) * 0.5 - sw_v * 0.08, ym + (y1 - y0) * 0.22)])


def _open_c_right(x0: float, x1: float, y0: float, y1: float, sw_v: float, sw_h: float) -> pathops.Path:
    ring = superellipse_ring(x0, y0 - OVERSHOOT, x1, y1 + OVERSHOOT, sw_v, sw_h, k=0.60)
    ym = (y0 + y1) * 0.5
    return subtract(ring, [rect_path((x0 + x1) * 0.5 + sw_v * 0.08, ym - (y1 - y0) * 0.22, x1 + 24.0, ym + (y1 - y0) * 0.22)])


def _ze(x0: float, x1: float, y0: float, y1: float, sv: float, sh: float) -> pathops.Path:
    ym = y0 + (y1 - y0) * 0.52
    top_r = superellipse_ring(x0 + 14.0, ym - sh * 0.46, x1 - 10.0, y1 + OVERSHOOT, sv * 0.92, sh * 0.90, k=0.58)
    top_c = subtract(top_r, [rect_path(x0 - 20.0, ym + sh * 0.30, (x0 + x1) * 0.50, ym + (y1 - ym) * 0.56)])
    bot_r = superellipse_ring(x0, y0 - OVERSHOOT, x1, ym + sh * 0.46, sv * 0.96, sh * 0.92, k=0.58)
    bot_c = subtract(bot_r, [rect_path(x0 - 20.0, y0 + (ym - y0) * 0.40, (x0 + x1) * 0.50, ym - sh * 0.30)])
    mid = rect_path((x0 + x1) * 0.36, ym - sh * 0.42, (x0 + x1) * 0.72, ym + sh * 0.42)
    return union_all([top_c, bot_c, mid])


def _de(x0: float, x1: float, y0: float, y1: float, sv: float, sh: float, desc: float) -> pathops.Path:
    s = sv * 0.94
    left_pad = 16.0
    right_pad = 16.0
    foot_ext = 20.0
    body_x0 = x0 + left_pad
    body_x1 = x1 - right_pad
    top = rect_path(body_x0 + (body_x1 - body_x0) * 0.16, y1 - sh, body_x1, y1)
    right = rect_path(body_x1 - s, y0 + sh * 0.3, body_x1, y1)
    left_leg = stroke_cubic(
        (body_x0 + (body_x1 - body_x0) * 0.22, y1 - sh * 0.3),
        (body_x0 + (body_x1 - body_x0) * 0.18, y0 + (y1 - y0) * 0.24),
        (body_x0 + 8.0, y0 + sh * 0.4),
        (body_x0 - 4.0, y0 + sh * 0.4),
        sw_v=s * 0.94, sw_h=sh * 0.90,
    )
    base = rect_path(x0 - foot_ext * 0.2, y0, x1 + foot_ext * 0.2, y0 + sh)
    serif_l = rect_path(x0 - foot_ext * 0.2, y0 - desc, x0 - foot_ext * 0.2 + s * 0.86, y0 + sh)
    serif_r = rect_path(x1 + foot_ext * 0.2 - s * 0.86, y0 - desc, x1 + foot_ext * 0.2, y0 + sh)
    return union_all([top, right, left_leg, base, serif_l, serif_r])


def _zhe(x0: float, x1: float, y0: float, y1: float, sv: float, sh: float, is_mono: bool) -> pathops.Path:
    cx = (x0 + x1) * 0.5
    s = sv * (0.76 if is_mono else 0.88)
    ym = (y0 + y1) * 0.48
    stem = rect_path(cx - s * 0.5, y0, cx + s * 0.5, y1)
    # Four articulated legs kicking off slightly left/right of spine
    ul = diagonal_bar(cx - s * 0.25, ym + 4.0, x0 + 6.0, y1, s * 0.86, cap_flat_y=True)
    ll = diagonal_bar(cx - s * 0.25, ym - 4.0, x0, y0, s * 0.90, cap_flat_y=True)
    ur = diagonal_bar(cx + s * 0.25, ym + 4.0, x1 - 6.0, y1, s * 0.86, cap_flat_y=True)
    lr = diagonal_bar(cx + s * 0.25, ym - 4.0, x1, y0, s * 0.90, cap_flat_y=True)
    mid = rect_path(cx - (x1 - x0) * 0.28, ym - sh * 0.44, cx + (x1 - x0) * 0.28, ym + sh * 0.44)
    return clip_rect(union_all([stem, ul, ll, ur, lr, mid]), x0 - 16.0, y0, x1 + 16.0, y1)


def _i_cyr(x0: float, x1: float, y0: float, y1: float, sv: float) -> pathops.Path:
    s = sv * 0.94
    return clip_rect(union_all([
        rect_path(x0, y0, x0 + s, y1),
        rect_path(x1 - s, y0, x1, y1),
        diagonal_bar(x0 + s * 0.48, y0, x1 - s * 0.48, y1, s * 0.90, cap_flat_y=True),
    ]), x0 - 10.0, y0, x1 + 10.0, y1)


def _el(x0: float, x1: float, y0: float, y1: float, sv: float, sh: float) -> pathops.Path:
    s = sv * 0.96
    top = rect_path(x0 + (x1 - x0) * 0.16, y1 - sh, x1, y1)
    right = rect_path(x1 - s, y0, x1, y1)
    left = stroke_cubic(
        (x0 + (x1 - x0) * 0.24, y1 - sh * 0.35),
        (x0 + (x1 - x0) * 0.18, y0 + (y1 - y0) * 0.20),
        (x0 + 18.0, y0 - OVERSHOOT + sh * 0.45),
        (x0 - 8.0, y0 + sh * 0.30),
        sw_v=s * 0.95, sw_h=sh * 0.90,
    )
    return clip_rect(union_all([top, right, left]), x0 - 20.0, y0 - OVERSHOOT, x1 + 10.0, y1)


def _pe(x0: float, x1: float, y0: float, y1: float, sv: float, sh: float) -> pathops.Path:
    return union_all([
        rect_path(x0, y0, x0 + sv, y1),
        rect_path(x1 - sv, y0, x1, y1),
        rect_path(x0, y1 - sh, x1, y1),
    ])


def _ef(x0: float, x1: float, y0: float, y1: float, sv: float, sh: float, ext_top: float = 0.0, ext_bot: float = 0.0) -> pathops.Path:
    cx = (x0 + x1) * 0.5
    s = sv * 0.88
    h = y1 - y0
    return union_all([
        rect_path(cx - s * 0.5, y0 - ext_bot, cx + s * 0.5, y1 + ext_top),
        superellipse_ring(x0, y0 + h * 0.14, x1, y1 - h * 0.14, s * 0.92, sh * 0.88, k=0.58),
    ])


def _tse(x0: float, x1: float, y0: float, y1: float, sv: float, sh: float, desc: float) -> pathops.Path:
    body = union_all([
        rect_path(x0, y0, x0 + sv, y1),
        rect_path(x1 - sv, y0, x1, y1),
        rect_path(x0, y0, x1, y0 + sh),
    ])
    tail = rect_path(x1 - sv * 0.65, y0 - desc, x1 + 18.0, y0 + sh)
    return union_all([body, tail])


def _che(x0: float, x1: float, y0: float, y1: float, sv: float, sh: float) -> pathops.Path:
    my = y0 + (y1 - y0) * 0.44
    return union_all([
        rect_path(x1 - sv, y0, x1, y1),
        stroke_cubic(
            (x0 + sv * 0.48, y1), (x0 + sv * 0.42, my),
            (x0 + (x1 - x0) * 0.45, my - sh * 0.15), (x1 - sv * 0.45, my + sh * 0.10),
            sw_v=sv * 0.94, sw_h=sh * 0.90,
        ),
    ])


def _sha(x0: float, x1: float, y0: float, y1: float, sv: float, sh: float, is_mono: bool) -> pathops.Path:
    s = sv * (0.72 if is_mono else 0.86)
    cx = (x0 + x1) * 0.5
    return union_all([
        rect_path(x0, y0, x0 + s, y1),
        rect_path(cx - s * 0.5, y0, cx + s * 0.5, y1),
        rect_path(x1 - s, y0, x1, y1),
        rect_path(x0, y0, x1, y0 + sh),
    ])


def _yu(x0: float, x1: float, y0: float, y1: float, sv: float, sh: float, is_mono: bool) -> pathops.Path:
    s = sv * (0.72 if is_mono else 0.84)
    stem = rect_path(x0, y0, x0 + s, y1)
    bx0 = x0 + s * 2.05
    ring = superellipse_ring(bx0, y0 - OVERSHOOT, x1, y1 + OVERSHOOT, s * 0.94, sh * 0.92, k=0.60)
    bar_y = (y0 + y1) * 0.5
    link = rect_path(x0 + s * 0.4, bar_y - sh * 0.46, bx0 + s * 0.5, bar_y + sh * 0.46)
    return union_all([stem, ring, link])


def _ya(x0: float, x1: float, y0: float, y1: float, sv: float, sh: float) -> pathops.Path:
    s = sv * 0.94
    ym = y0 + (y1 - y0) * 0.42
    stem = rect_path(x1 - s, y0, x1, y1)
    cx = x1 - (x1 - x0) * 0.48
    rx = max(s + 6.0, cx - x0)
    ry = (y1 - ym) * 0.5
    outer = superellipse_path(cx, (ym + y1) * 0.5, rx, ry, k=0.62)
    inner = superellipse_path(cx - s * 0.06, (ym + y1) * 0.5, max(8.0, rx - s * 0.95), max(8.0, ry - sh * 0.92), k=0.58)
    bowl = clip_rect(subtract(outer, [inner]), x0 - 10.0, ym, x1 - s * 0.3, y1 + 2.0)
    leg = stroke_cubic(
        (x1 - (x1 - x0) * 0.44, ym + sh * 0.4),
        (x0 + (x1 - x0) * 0.24, ym + sh * 0.1),
        (x0 + (x1 - x0) * 0.16, y0 + (ym - y0) * 0.30),
        (x0 - 4.0, y0),
        sw_v=s * 0.96, sw_h=sh * 0.92,
    )
    return clip_rect(union_all([
        stem, bowl,
        rect_path(cx - 8.0, y1 - sh, x1, y1),
        rect_path(cx - 8.0, ym, x1, ym + sh),
        leg,
    ]), x0 - 16.0, y0, x1 + 8.0, y1)


def _soft_sign(x0: float, x1: float, y0: float, y1: float, sv: float, sh: float) -> pathops.Path:
    ym = y0 + (y1 - y0) * 0.54
    stem = rect_path(x0, y0, x0 + sv, y1)
    bowl = _d_bowl(x0, x1, y0, ym + sh * 0.25, sv * 0.94, sh * 0.92, k=0.60)
    return union_all([stem, bowl])


def _hard_sign(x0: float, x1: float, y0: float, y1: float, sv: float, sh: float) -> pathops.Path:
    sx0 = x0 + (x1 - x0) * 0.18
    flag = rect_path(x0 - 10.0, y1 - sh, sx0 + sv, y1)
    return union_all([flag, _soft_sign(sx0, x1, y0, y1, sv * 0.92, sh * 0.92)])


def _yeru(x0: float, x1: float, y0: float, y1: float, sv: float, sh: float, is_mono: bool) -> pathops.Path:
    s = sv * (0.72 if is_mono else 0.86)
    split = x0 + (x1 - x0) * 0.64
    return union_all([
        _soft_sign(x0, split, y0, y1, s, sh * 0.92),
        rect_path(x1 - s, y0, x1, y1),
    ])


def _be_lower(x0: float, x1: float, sv: float, sh: float) -> pathops.Path:
    bowl = superellipse_ring(x0, -OVERSHOOT, x1, X_HEIGHT + OVERSHOOT, sv * 0.94, sh * 0.92, k=0.60)
    spine = stroke_cubic(
        (x0 + sv * 0.48, X_HEIGHT * 0.52),
        (x0 + sv * 0.42, CAP_HEIGHT * 0.86),
        (x0 + (x1 - x0) * 0.52, CAP_HEIGHT * 0.92),
        (x1 - 8.0, CAP_HEIGHT),
        sw_v=sv * 0.92, sw_h=sh * 0.90,
    )
    return union_all([bowl, spine])


def _italic_te(x0: float, x1: float, sv: float, sh: float) -> pathops.Path:
    s = sv * 0.78
    m1 = x0 + (x1 - x0) * 0.50
    def _arch(ax0: float, ax1: float) -> pathops.Path:
        span_w = ax1 - ax0
        arch_h = min(X_HEIGHT * 0.45, max(span_w * 0.56, 150.0))
        cy = X_HEIGHT + OVERSHOOT - arch_h
        outer = superellipse_path((ax0 + ax1) * 0.5, cy, span_w * 0.5, arch_h, k=0.60)
        inner = superellipse_path((ax0 + ax1) * 0.5, cy - sh * 0.04, max(8.0, span_w * 0.5 - s), max(8.0, arch_h - sh * 0.90), k=0.56)
        return union_all([
            rect_path(ax0, 0, ax0 + s, X_HEIGHT),
            clip_rect(subtract(outer, [inner]), ax0, cy, ax1 + 2.0, X_HEIGHT + OVERSHOOT + 4.0),
            rect_path(ax1 - s, 0, ax1, cy + 4.0),
        ])
    return union_all([_arch(x0, m1 + s * 0.5), _arch(m1 - s * 0.5, x1)])


def build_cyrillic_glyphs(
    style: StyleSpec,
    ascii_glyphs: dict[str, tuple[pathops.Path, int]],
) -> tuple[dict[str, tuple[pathops.Path, int]], dict[int, str]]:
    """Build Russian + Slavic Cyrillic glyphs for the static 666 nm Zed font."""
    sv = style.stem_v
    sh = style.stem_h
    C = CAP_HEIGHT
    X = X_HEIGHT
    D = DESCENDER_DEPTH
    is_mono = style.is_mono
    is_it = style.is_italic

    glyphs: dict[str, tuple[pathops.Path, int]] = {}
    cmap: dict[int, str] = {}

    def put(ch: str, path: pathops.Path, adv: int | None = None, shear: bool = False) -> None:
        cp = ord(ch)
        gname = f"uni{cp:04X}"
        a = adv if adv is not None else glyph_advance(style, ch)
        p = path
        if shear and is_it and len(p) > 0:
            p = transform_path(p, sx=0.985, shear_x=ITALIC_SLOPE, cx=a * 0.5, cy=X * 0.45)
        glyphs[gname] = (p, a)
        cmap[cp] = gname

    def box(ch: str) -> tuple[float, float, int]:
        a = glyph_advance(style, ch)
        x0, x1 = _sidebearing(style, a)
        return x0, x1, a

    # Homoglyphs reused directly from ASCII (preserving exact italic styling)
    for cyr, lat in [
        ("А", "A"), ("В", "B"), ("Е", "E"), ("К", "K"), ("М", "M"),
        ("Н", "H"), ("О", "O"), ("Р", "P"), ("С", "C"), ("Т", "T"),
        ("Х", "X"), ("І", "I"),
        ("а", "a"), ("е", "e"), ("о", "o"), ("р", "p"), ("с", "c"),
        ("у", "y"), ("х", "x"), ("і", "i"),
    ]:
        p, a = ascii_glyphs[lat]
        put(cyr, p, a, shear=False)

    # Uppercase Cyrillic
    x0, x1, a = box("Б")
    put("Б", union_all([
        rect_path(x0, C - sh, x1 - 12.0, C),
        rect_path(x0, 0, x0 + sv, C),
        _d_bowl(x0, x1, 0, C * 0.56, sv * 0.96, sh * 0.94, k=0.60),
    ]), a, shear=True)

    x0, x1, a = box("Г")
    put("Г", union_all([rect_path(x0, 0, x0 + sv, C), rect_path(x0, C - sh, x1, C)]), a, shear=True)

    x0, x1, a = box("Д")
    put("Д", _de(x0, x1, 0, C, sv, sh, desc=112.0), a, shear=True)

    # Ё from Е + dieresis
    ep, ea = ascii_glyphs["E"]
    ym_u = C + 68.0
    put("Ё", union_all([ep, _accent_path("dieresis", ea * 0.5 + ((ym_u - X * 0.45) * ITALIC_SLOPE if is_it else 0.0), ym_u, sv, sh)]), ea)

    x0, x1, a = box("Ж")
    put("Ж", _zhe(x0, x1, 0, C, sv, sh, is_mono), a, shear=True)

    x0, x1, a = box("З")
    put("З", _ze(x0, x1, 0, C, sv, sh), a, shear=True)

    x0, x1, a = box("И")
    put("И", _i_cyr(x0, x1, 0, C, sv), a, shear=True)

    x0, x1, a = box("Й")
    ip, ia = glyphs[f"uni{ord('И'):04X}"]
    put("Й", union_all([ip, _accent_path("breve", ia * 0.5 + ((ym_u - X * 0.45) * ITALIC_SLOPE if is_it else 0.0), ym_u, sv, sh)]), ia)

    x0, x1, a = box("Л")
    put("Л", _el(x0, x1, 0, C, sv, sh), a, shear=True)

    x0, x1, a = box("П")
    put("П", _pe(x0, x1, 0, C, sv, sh), a, shear=True)

    x0, x1, a = box("У")
    put("У", union_all([
        diagonal_bar(x0, C, (x0 + x1) * 0.52, C * 0.30, sv * 0.94, cap_flat_y=True),
        stroke_cubic((x1 - sv * 0.44, C), (x1 - sv * 0.58, C * 0.45), ((x0 + x1) * 0.42, 0), (x0 + 6.0, 0), sv * 0.94, sh * 0.90),
    ]), a, shear=True)

    x0, x1, a = box("Ф")
    put("Ф", _ef(x0, x1, 0, C, sv, sh), a, shear=True)

    x0, x1, a = box("Ц")
    put("Ц", _tse(x0, x1, 0, C, sv, sh, desc=112.0), a, shear=True)

    x0, x1, a = box("Ч")
    put("Ч", _che(x0, x1, 0, C, sv, sh), a, shear=True)

    x0, x1, a = box("Ш")
    put("Ш", _sha(x0, x1, 0, C, sv, sh, is_mono), a, shear=True)

    x0, x1, a = box("Щ")
    put("Щ", union_all([_sha(x0, x1, 0, C, sv, sh, is_mono), rect_path(x1 - sv * 0.55, -112.0, x1 + 18.0, sh)]), a, shear=True)

    x0, x1, a = box("Ъ")
    put("Ъ", _hard_sign(x0, x1, 0, C, sv, sh), a, shear=True)

    x0, x1, a = box("Ы")
    put("Ы", _yeru(x0, x1, 0, C, sv, sh, is_mono), a, shear=True)

    x0, x1, a = box("Ь")
    put("Ь", _soft_sign(x0, x1, 0, C, sv, sh), a, shear=True)

    x0, x1, a = box("Э")
    put("Э", union_all([
        _open_c_left(x0, x1, 0, C, sv, sh),
        rect_path(x0 + 28.0, C * 0.50 - sh * 0.46, x1 - sv * 0.5, C * 0.50 + sh * 0.46),
    ]), a, shear=True)

    x0, x1, a = box("Ю")
    put("Ю", _yu(x0, x1, 0, C, sv, sh, is_mono), a, shear=True)

    x0, x1, a = box("Я")
    put("Я", _ya(x0, x1, 0, C, sv, sh), a, shear=True)

    # Slavic Uppercase extensions
    x0, x1, a = box("Є")
    put("Є", union_all([
        _open_c_right(x0, x1, 0, C, sv, sh),
        rect_path(x0 + sv * 0.5, C * 0.50 - sh * 0.46, x1 - 28.0, C * 0.50 + sh * 0.46),
    ]), a, shear=True)

    ip_lat, ia_lat = ascii_glyphs["I"]
    put("Ї", union_all([ip_lat, _accent_path("dieresis", ia_lat * 0.5 + ((ym_u - X * 0.45) * ITALIC_SLOPE if is_it else 0.0), ym_u, sv, sh)]), ia_lat)

    x0, x1, a = box("Ґ")
    put("Ґ", union_all([
        rect_path(x0, 0, x0 + sv, C),
        rect_path(x0, C - sh, x1, C),
        rect_path(x1 - sv * 0.85, C - sh, x1, C + 62.0),
    ]), a, shear=True)

    # Lowercase Cyrillic
    x0, x1, a = box("б")
    put("б", _be_lower(x0, x1, sv, sh), a, shear=True)

    x0, x1, a = box("в")
    put("в", union_all([
        rect_path(x0, 0, x0 + sv * 0.94, X),
        _d_bowl(x0, x1 - 14.0, X * 0.46, X, sv * 0.86, sh * 0.84, k=0.58),
        _d_bowl(x0, x1, 0, X * 0.56, sv * 0.92, sh * 0.88, k=0.58),
    ]), a, shear=True)

    x0, x1, a = box("г")
    if is_it:
        put("г", stroke_cubic((x0 + sv * 0.3, X * 0.14), (x0 + sv * 0.4, X + OVERSHOOT), (x1 - sv * 0.2, X + OVERSHOOT), (x1 - sv * 0.1, X * 0.82), sv * 0.92, sh * 0.88), a, shear=True)
    else:
        put("г", union_all([rect_path(x0, 0, x0 + sv, X), rect_path(x0, X - sh, x1, X)]), a, shear=True)

    x0, x1, a = box("д")
    put("д", _de(x0, x1, 0, X, sv, sh, desc=98.0), a, shear=True)

    ep_l, ea_l = ascii_glyphs["e"]
    ym_l = X + 64.0
    put("ё", union_all([ep_l, _accent_path("dieresis", ea_l * 0.5 + ((ym_l - X * 0.45) * ITALIC_SLOPE if is_it else 0.0), ym_l, sv, sh)]), ea_l)

    x0, x1, a = box("ж")
    put("ж", _zhe(x0, x1, 0, X, sv, sh, is_mono), a, shear=True)

    x0, x1, a = box("з")
    put("з", _ze(x0, x1, 0, X, sv * 0.94, sh * 0.92), a, shear=True)

    x0, x1, a = box("и")
    if is_it:
        up, ua = ascii_glyphs["u"]
        put("и", transform_path(up, tx=(a - ua) * 0.5), a, shear=False)
    else:
        put("и", _i_cyr(x0, x1, 0, X, sv), a, shear=True)

    ip_l, ia_l = glyphs[f"uni{ord('и'):04X}"]
    put("й", union_all([ip_l, _accent_path("breve", ia_l * 0.5 + ((ym_l - X * 0.45) * ITALIC_SLOPE if is_it else 0.0), ym_l, sv, sh)]), ia_l)

    x0, x1, a = box("к")
    s_k = sv * 0.94
    jy = X * 0.46
    put("к", union_all([
        rect_path(x0, 0, x0 + s_k, X),
        diagonal_bar(x0 + s_k * 0.55, jy, x1, X, s_k * 0.88, cap_flat_y=True),
        diagonal_bar(x0 + s_k * 0.55 + (x1 - x0) * 0.22, jy + (X - jy) * 0.20, x1 + 2.0, 0, s_k * 0.92, cap_flat_y=True),
    ]), a, shear=True)

    x0, x1, a = box("л")
    put("л", _el(x0, x1, 0, X, sv, sh), a, shear=True)

    x0, x1, a = box("м")
    cx = (x0 + x1) * 0.5
    s_m = sv * (0.76 if is_mono else 0.88)
    put("м", clip_rect(union_all([
        rect_path(x0, 0, x0 + s_m, X),
        rect_path(x1 - s_m, 0, x1, X),
        diagonal_bar(x0 + s_m * 0.4, X, cx, X * 0.16, s_m * 0.84, cap_flat_y=True),
        diagonal_bar(x1 - s_m * 0.4, X, cx, X * 0.16, s_m * 0.84, cap_flat_y=True),
    ]), x0 - 12.0, 0, x1 + 12.0, X), a, shear=True)

    x0, x1, a = box("н")
    put("н", union_all([
        rect_path(x0, 0, x0 + sv, X),
        rect_path(x1 - sv, 0, x1, X),
        rect_path(x0, X * 0.50 - sh * 0.46, x1, X * 0.50 + sh * 0.46),
    ]), a, shear=True)

    x0, x1, a = box("п")
    if is_it:
        np_, na_ = ascii_glyphs["n"]
        put("п", transform_path(np_, tx=(a - na_) * 0.5), a, shear=False)
    else:
        put("п", _pe(x0, x1, 0, X, sv, sh), a, shear=True)

    x0, x1, a = box("т")
    if is_it:
        put("т", _italic_te(x0, x1, sv, sh), a, shear=True)
    else:
        cx = (x0 + x1) * 0.5
        put("т", union_all([rect_path(x0, X - sh, x1, X), rect_path(cx - sv * 0.5, 0, cx + sv * 0.5, X)]), a, shear=True)

    x0, x1, a = box("ф")
    put("ф", _ef(x0, x1, 0, X, sv, sh, ext_top=175.0, ext_bot=abs(D) * 0.92), a, shear=True)

    x0, x1, a = box("ц")
    put("ц", _tse(x0, x1, 0, X, sv, sh, desc=98.0), a, shear=True)

    x0, x1, a = box("ч")
    put("ч", _che(x0, x1, 0, X, sv, sh), a, shear=True)

    x0, x1, a = box("ш")
    put("ш", _sha(x0, x1, 0, X, sv, sh, is_mono), a, shear=True)

    x0, x1, a = box("щ")
    put("щ", union_all([_sha(x0, x1, 0, X, sv, sh, is_mono), rect_path(x1 - sv * 0.55, -98.0, x1 + 18.0, sh)]), a, shear=True)

    x0, x1, a = box("ъ")
    put("ъ", _hard_sign(x0, x1, 0, X, sv, sh), a, shear=True)

    x0, x1, a = box("ы")
    put("ы", _yeru(x0, x1, 0, X, sv, sh, is_mono), a, shear=True)

    x0, x1, a = box("ь")
    put("ь", _soft_sign(x0, x1, 0, X, sv, sh), a, shear=True)

    x0, x1, a = box("э")
    put("э", union_all([
        _open_c_left(x0, x1, 0, X, sv * 0.94, sh * 0.92),
        rect_path(x0 + 24.0, X * 0.50 - sh * 0.44, x1 - sv * 0.5, X * 0.50 + sh * 0.44),
    ]), a, shear=True)

    x0, x1, a = box("ю")
    put("ю", _yu(x0, x1, 0, X, sv, sh, is_mono), a, shear=True)

    x0, x1, a = box("я")
    put("я", _ya(x0, x1, 0, X, sv, sh), a, shear=True)

    # Slavic Lowercase extensions
    x0, x1, a = box("є")
    put("є", union_all([
        _open_c_right(x0, x1, 0, X, sv * 0.94, sh * 0.92),
        rect_path(x0 + sv * 0.5, X * 0.50 - sh * 0.44, x1 - 24.0, X * 0.50 + sh * 0.44),
    ]), a, shear=True)

    ip_ll, ia_ll = ascii_glyphs["i"]
    dotless = clip_rect(ip_ll, -200.0, D - 40.0, ia_ll + 200.0, X + 22.0)
    put("ї", union_all([dotless, _accent_path("dieresis", ia_ll * 0.5 + ((ym_l - X * 0.45) * ITALIC_SLOPE if is_it else 0.0), ym_l, sv, sh)]), ia_ll)

    x0, x1, a = box("ґ")
    put("ґ", union_all([
        rect_path(x0, 0, x0 + sv, X),
        rect_path(x0, X - sh, x1, X),
        rect_path(x1 - sv * 0.85, X - sh, x1, X + 52.0),
    ]), a, shear=True)

    # № (Numero sign U+2116)
    x0, x1, a = box("№")
    mid = x0 + (x1 - x0) * 0.56
    s_n = sv * (0.64 if is_mono else 0.72)
    n_part = clip_rect(union_all([
        rect_path(x0, 0, x0 + s_n, C),
        rect_path(mid - s_n, 0, mid, C),
        diagonal_bar(x0 + s_n * 0.48, C, mid - s_n * 0.48, 0, s_n * 0.88, cap_flat_y=True),
    ]), x0 - 8.0, 0, mid + 8.0, C)
    o_part = superellipse_ring(mid + 18.0, C * 0.46, x1, C + OVERSHOOT * 0.4, s_n * 0.76, sh * 0.72, k=0.60)
    u_bar = rect_path(mid + 20.0, C * 0.28, x1, C * 0.28 + sh * 0.72)
    put("№", union_all([n_part, o_part, u_bar]), a, shear=True)

    # Also ensure kite_dot import is used only if needed (keep clean)
    _ = kite_dot
    return glyphs, cmap
