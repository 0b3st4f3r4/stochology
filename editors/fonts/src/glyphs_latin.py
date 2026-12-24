"""Complete 95-glyph printable ASCII Latin set for Skopos Stochs & Telos Stochs (v2).

Design language: "Incised Archer Neo-Humanist"
- Faceted kite dots (kite_dot) unified across i, j, ., :, ;, !, ?, and 0 center reticle.
- Sculpted horizontal/vertical contrast (stem_h ≈ 0.835 * stem_v).
- Micro-ink-traps at acute diagonal vertices (A, M, N, V, W).
- Signature expressive glyphs: sweeping curved-tail Q, S-inflected R, articulated K/k,
  splayed classical M (UI), double-story humanist g (Telos Stochs upright), arrow-fletching
  chiseled t/1, bow-curved 7, open calligraphic &, sculpted 6-point reticle *, cursive
  descending f and exit hooks in italics.
"""

from __future__ import annotations

import math
from typing import Callable

import pathops

from geometry import (
    clip_rect,
    diagonal_bar,
    ink_trap_notch,
    kite_dot,
    poly_path,
    rect_path,
    stroke_cubic,
    stroke_polyline,
    subtract,
    superellipse_path,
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


def _sidebearing(style: StyleSpec, adv: float) -> tuple[float, float]:
    if style.is_mono:
        pad = 50.0 if style.weight_class <= 400 else 44.0
        return (pad, adv - pad)
    pad = 52.0 if style.weight_class <= 400 else 48.0
    return (pad, adv - pad)


def _dot(cx: float, cy: float, size: float) -> pathops.Path:
    return kite_dot(cx, cy, size)


def _exit_hook(x_stem_r: float, y0: float, sw_v: float, sw_h: float, reach: float = 42.0, lift: float = 0.36) -> pathops.Path:
    """Gentle refined cursive exit terminal (low whisper curve, never flicking steeply up)."""
    return stroke_cubic(
        (x_stem_r - sw_v * 0.5, max(y0 + sw_h * 1.15, 62.0)),
        (x_stem_r - sw_v * 0.45, -OVERSHOOT + sw_h * 0.44),
        (x_stem_r + reach * 0.50, -OVERSHOOT + sw_h * 0.38),
        (x_stem_r + reach, sw_h * lift),
        sw_v=sw_v * 0.88,
        sw_h=sw_h * 0.84,
        w_start=0.96,
        w_end=0.76,
    )


def _n_shape(x0: float, x1: float, y0: float, y1: float, sw_v: float, sw_h: float, it_exit: bool = False) -> pathops.Path:
    """Notch-free neo-humanist arch built from a clipped superelliptical ring + stems."""
    left = rect_path(x0, y0, x0 + sw_v, y1)
    span_w = x1 - x0
    arch_h = min((y1 - y0) * 0.45, max(span_w * 0.56, 178.0))
    arch_cy = y1 + OVERSHOOT - arch_h
    rx = span_w * 0.5
    cx = (x0 + x1) * 0.5
    outer = superellipse_path(cx, arch_cy, rx, arch_h, k=0.60)
    irx = max(8.0, rx - sw_v)
    iry = max(8.0, arch_h - sw_h * 0.94)
    inner = superellipse_path(cx, arch_cy - sw_h * 0.05, irx, iry, k=0.56)
    arch = clip_rect(subtract(outer, [inner]), x0, arch_cy, x1 + 2.0, y1 + OVERSHOOT + 4.0)
    right_y0 = sw_h * 1.15 if it_exit else y0
    right = rect_path(x1 - sw_v, right_y0, x1, arch_cy + 4.0)
    parts = [left, arch, right]
    if it_exit:
        parts.append(_exit_hook(x1, y0, sw_v, sw_h, reach=46.0))
    return union_all(parts)


def _u_shape(x0: float, x1: float, y0: float, y1: float, sw_v: float, sw_h: float, it_exit: bool = False) -> pathops.Path:
    raw = _n_shape(x0, x1, y0, y1, sw_v, sw_h, it_exit=False)
    cx = (x0 + x1) * 0.5
    cy = (y0 + y1) * 0.5
    base = transform_path(raw, sx=-1.0, sy=-1.0, cx=cx, cy=cy)
    if it_exit:
        return union_all([base, _exit_hook(x1, y0, sw_v, sw_h, reach=44.0)])
    return base


def _bowl_side(x0: float, x1: float, y0: float, y1: float, sw_v: float, sw_h: float, k: float = 0.60) -> pathops.Path:
    return superellipse_ring(x0, y0 - OVERSHOOT, x1, y1 + OVERSHOOT, sw_v, sw_h, k=k)


def _comma_tail(cx: float, y_top: float, size: float) -> pathops.Path:
    dot = _dot(cx, y_top - size * 0.50, size)
    tail = poly_path([
        (cx + size * 0.42, y_top - size * 0.48),
        (cx + size * 0.42, y_top - size * 1.12),
        (cx - size * 0.14, y_top - size * 2.02),
        (cx - size * 0.46, y_top - size * 1.80),
        (cx + size * 0.04, y_top - size * 0.96),
    ])
    return union_all([dot, tail])


def _s_curve(x0: float, x1: float, y0: float, y1: float, sw_v: float, sw_h: float, upper_inset: float = 16.0) -> pathops.Path:
    ym = (y0 + y1) * 0.50 + (y1 - y0) * 0.02
    ux0 = x0 + upper_inset * 0.55
    ux1 = x1 - upper_inset
    p_top = (ux1 - sw_v * 0.30, y1 - (y1 - ym) * 0.44)
    p_top_mid = ((ux0 + ux1) * 0.50, y1 + OVERSHOOT - sw_h * 0.48)
    p_left = (ux0 + sw_v * 0.48, (y1 + ym) * 0.50 + 4.0)
    p_mid = ((x0 + x1) * 0.50, ym)
    p_right = (x1 - sw_v * 0.48, (y0 + ym) * 0.50 - 6.0)
    p_bot_mid = ((x0 + x1) * 0.50, y0 - OVERSHOOT + sw_h * 0.48)
    p_bot = (x0 + sw_v * 0.28, y0 + (ym - y0) * 0.42)

    s1 = stroke_cubic(p_top, (ux1 - sw_v * 0.18, y1 + OVERSHOOT - sw_h * 0.45), (p_top_mid[0] + (ux1 - ux0) * 0.22, p_top_mid[1]), p_top_mid, sw_v, sw_h, steps=18, w_start=0.84, w_end=0.96)
    s2 = stroke_cubic(p_top_mid, (ux0 + sw_v * 0.45, p_top_mid[1]), (p_left[0], y1 - (y1 - ym) * 0.20), p_left, sw_v, sw_h, steps=18, w_start=0.96, w_end=0.96)
    s3 = stroke_cubic(p_left, (p_left[0], ym + (y1 - ym) * 0.08), (p_mid[0] - (x1 - x0) * 0.18, ym + sw_h * 0.58), p_mid, sw_v, sw_h, steps=18, w_start=0.96, w_end=0.94)
    s4 = stroke_cubic(p_mid, (p_mid[0] + (x1 - x0) * 0.22, ym - sw_h * 0.58), (p_right[0], ym - (ym - y0) * 0.08), p_right, sw_v, sw_h, steps=18, w_start=0.94, w_end=0.98)
    s5 = stroke_cubic(p_right, (p_right[0], y0 + (ym - y0) * 0.18), (x1 - sw_v * 0.45, p_bot_mid[1]), p_bot_mid, sw_v, sw_h, steps=18, w_start=0.98, w_end=0.96)
    s6 = stroke_cubic(p_bot_mid, (p_bot_mid[0] - (x1 - x0) * 0.24, p_bot_mid[1]), (x0 + sw_v * 0.18, y0 - OVERSHOOT + sw_h * 0.45), p_bot, sw_v, sw_h, steps=18, w_start=0.96, w_end=0.84)
    return union_all([s1, s2, s3, s4, s5, s6])


def _open_c(
    x0: float, x1: float, y0: float, y1: float, sw_v: float, sw_h: float,
    cut_top_y: float | None = None, cut_bot_y: float | None = None,
) -> pathops.Path:
    ring = superellipse_ring(x0, y0 - OVERSHOOT, x1, y1 + OVERSHOOT, sw_v, sw_h, k=0.60)
    ym = (y0 + y1) * 0.5
    ct = cut_top_y if cut_top_y is not None else ym + (y1 - ym) * 0.36
    cb = cut_bot_y if cut_bot_y is not None else ym - (ym - y0) * 0.36
    cutter = rect_path((x0 + x1) * 0.5 + sw_v * 0.08, cb, x1 + 40.0, ct)
    return subtract(ring, [cutter])


def _build_two_story_a(x0: float, x1: float, y0: float, y1: float, sw_v: float, sw_h: float) -> pathops.Path:
    stem_r = rect_path(x1 - sw_v, y0 + 20, x1, y1 * 0.66)
    foot = stroke_cubic(
        (x1 - sw_v * 0.5, 36), (x1 - sw_v * 0.44, 0), (x1 + 8, 0), (x1 + 16, 10),
        sw_v=sw_v * 0.82, sw_h=sw_h * 0.80, w_start=0.96, w_end=0.78,
    )
    top_arch = stroke_cubic(
        (x0 + sw_v * 0.46, y1 * 0.72),
        (x0 + sw_v * 0.70, y1 + OVERSHOOT * 0.68),
        (x1 - sw_v * 0.45, y1 + OVERSHOOT * 0.82),
        (x1 - sw_v * 0.50, y1 * 0.62),
        sw_v=sw_v, sw_h=sw_h, w_start=0.82, w_end=1.0,
    )
    bowl_top = y1 * 0.59
    bowl = superellipse_ring(x0, y0 - OVERSHOOT, x1 - sw_v * 0.14, bowl_top, sw_v * 0.92, sw_h * 0.90, k=0.58)
    return clip_rect(union_all([stem_r, foot, top_arch, bowl]), x0 - 20.0, y0 - OVERSHOOT, x1 + 22.0, y1 + OVERSHOOT + 6.0)


def _build_single_story_a(x0: float, x1: float, y0: float, y1: float, sw_v: float, sw_h: float, it_exit: bool) -> pathops.Path:
    bowl = superellipse_ring(x0, y0 - OVERSHOOT, x1 - sw_v * 0.08, y1 + OVERSHOOT, sw_v * 0.94, sw_h * 0.92, k=0.60)
    stem = rect_path(x1 - sw_v, sw_h * 1.1 if it_exit else y0, x1, y1)
    parts = [bowl, stem]
    if it_exit:
        parts.append(_exit_hook(x1, y0, sw_v, sw_h, reach=46.0))
    return union_all(parts)


def _build_double_story_g(x0: float, x1: float, y1: float, sw_v: float, sw_h: float) -> pathops.Path:
    """Balanced humanist double-story g for Telos Stochs UI (clean counters at 16px Light-Bold)."""
    sv_g = sw_v * 0.84
    sh_g = sw_h * 0.78
    w = x1 - x0
    # Upper oval centered cleanly
    top_x0 = x0 + w * 0.08
    top_x1 = x1 - w * 0.08
    top_bowl = superellipse_ring(top_x0, y1 * 0.42, top_x1, y1 + OVERSHOOT * 0.75, sv_g * 0.94, sh_g * 0.92, k=0.58)
    # Compact angled ear
    ear = poly_path([
        (top_x1 - sv_g * 0.50, y1 - sh_g * 0.65),
        (x1 + 14, y1 + 10),
        (x1 + 8, y1 + sh_g * 0.68),
        (top_x1 - sv_g * 0.82, y1 - sh_g * 0.05),
    ])
    # Sinuous tucked neck connecting lower-left of upper bowl into upper-left of lower loop
    neck = stroke_cubic(
        (top_x0 + w * 0.24, y1 * 0.48),
        (x0 + w * 0.04, y1 * 0.30),
        (x0 + w * 0.08, y1 * 0.14),
        (x0 + w * 0.34, y1 * 0.14),
        sw_v=sv_g * 0.86, sw_h=sh_g * 0.84,
    )
    # Proportional lower loop sitting cleanly under the baseline
    bot_loop = superellipse_ring(x0 - 4, DESCENDER_DEPTH * 0.92, x1 + 4, y1 * 0.20, sv_g * 0.94, sh_g * 0.90, k=0.60)
    return union_all([top_bowl, ear, neck, bot_loop])


def _build_single_story_g(x0: float, x1: float, y0: float, y1: float, sw_v: float, sw_h: float) -> pathops.Path:
    """Crisp single-story g with subtle ear + fluid descender hook for Skopos Stochs & italics."""
    bowl = superellipse_ring(x0, y0 - OVERSHOOT * 0.3, x1 - sw_v * 0.08, y1 + OVERSHOOT, sw_v * 0.94, sw_h * 0.92, k=0.60)
    stem = rect_path(x1 - sw_v, DESCENDER_DEPTH * 0.36, x1, y1)
    cx = (x0 + x1) * 0.5
    hook = stroke_cubic(
        (x1 - sw_v * 0.50, DESCENDER_DEPTH * 0.38),
        (x1 - sw_v * 0.48, DESCENDER_DEPTH - 8.0),
        (cx - (x1 - x0) * 0.24, DESCENDER_DEPTH - 10.0),
        (x0 + sw_v * 0.30, DESCENDER_DEPTH * 0.28),
        sw_v=sw_v * 0.94, sw_h=sw_h * 0.92, w_start=1.0, w_end=0.80,
    )
    return union_all([bowl, stem, hook])


def _digit_zero(x0: float, x1: float, y0: float, y1: float, sw_v: float, sw_h: float, slash: bool = False) -> pathops.Path:
    ring = superellipse_ring(x0, y0 - OVERSHOOT, x1, y1 + OVERSHOOT, sw_v, sw_h, k=0.63)
    cx, cy = (x0 + x1) * 0.5, (y0 + y1) * 0.5
    if slash:
        outer = superellipse_path(cx, cy, (x1 - x0) * 0.5 - 4.0, (y1 - y0) * 0.5 + OVERSHOOT - 4.0, k=0.63)
        bar = diagonal_bar(x0 + sw_v * 0.35, y0 + sw_h * 0.5, x1 - sw_v * 0.35, y1 - sw_h * 0.5, sw_h * 0.72)
        clipped = pathops.Path()
        pathops.intersection([bar], [outer], clipped.getPen())
        return union_all([ring, clipped])
    ds = max(sw_h * 1.12, 68.0)
    return union_all([ring, kite_dot(cx, cy, ds)])


def build_ascii_glyphs(style: StyleSpec) -> dict[str, tuple[pathops.Path, int]]:
    sv = style.stem_v
    sh = style.stem_h
    C = CAP_HEIGHT
    X = X_HEIGHT
    D = DESCENDER_DEPTH
    is_mono = style.is_mono
    is_it = style.is_italic

    def box(ch: str) -> tuple[float, float, int]:
        adv = glyph_advance(style, ch)
        x0, x1 = _sidebearing(style, adv)
        return x0, x1, adv

    def italic_wrap(p: pathops.Path, adv: int) -> pathops.Path:
        if not is_it or len(p) == 0:
            return p
        return transform_path(p, sx=0.985, shear_x=ITALIC_SLOPE, cx=adv * 0.5, cy=X * 0.45)

    out: dict[str, tuple[pathops.Path, int]] = {}

    def add(name: str, ch: str, builder: Callable[[float, float], pathops.Path], shear: bool = True) -> None:
        x0, x1, adv = box(ch)
        p = builder(x0, x1)
        if shear:
            p = italic_wrap(p, adv)
        out[name] = (p, adv)

    out["space"] = (pathops.Path(), glyph_advance(style, " "))

    # --- Uppercase A-Z ---
    def _A(x0, x1):
        cx = (x0 + x1) * 0.5
        apex = sv * 0.54
        left = diagonal_bar(x0, 0, cx - apex * 0.30, C, sv, cap_flat_y=True)
        right = diagonal_bar(x1, 0, cx + apex * 0.30, C, sv, cap_flat_y=True)
        bar_y = C * 0.31
        bar = rect_path(x0 + (x1 - x0) * 0.20, bar_y, x1 - (x1 - x0) * 0.20, bar_y + sh * 0.96)
        trap = ink_trap_notch(cx, C - sv * 1.48, sv * 0.24, -sv * 0.42)
        return subtract(union_all([left, right, bar]), [trap]) if style.weight_class >= 600 else union_all([left, right, bar])

    def _B(x0, x1):
        ym = C * 0.53
        stem = rect_path(x0, 0, x0 + sv, C)
        top_w = x1 - x0 - 20.0
        top_outer = superellipse_path(x0 + top_w * 0.54, (ym + C) * 0.5 - sh * 0.08, top_w * 0.46, (C - ym) * 0.5 + sh * 0.12, k=0.62)
        top_inner = superellipse_path(x0 + sv + (top_w - sv * 1.92) * 0.45, (ym + C) * 0.5 - sh * 0.05, max(8.0, (top_w - sv * 1.92) * 0.55), max(8.0, (C - ym) * 0.5 - sh * 0.84), k=0.58)
        top_ring = clip_rect(subtract(top_outer, [top_inner]), x0 + sv * 0.4, ym - sh * 0.42, x1 + 20, C + 5)
        bot_w = x1 - x0
        bot_outer = superellipse_path(x0 + bot_w * 0.54, ym * 0.5, bot_w * 0.46, ym * 0.5, k=0.62)
        bot_inner = superellipse_path(x0 + sv + (bot_w - sv * 1.94) * 0.45, ym * 0.5, max(8.0, (bot_w - sv * 1.94) * 0.55), max(8.0, ym * 0.5 - sh * 0.90), k=0.58)
        bot_ring = clip_rect(subtract(bot_outer, [bot_inner]), x0 + sv * 0.4, -5, x1 + 20, ym + sh * 0.42)
        top_flat = rect_path(x0, C - sh, x0 + top_w * 0.56, C)
        mid_flat = rect_path(x0, ym - sh * 0.44, x0 + top_w * 0.56, ym + sh * 0.44)
        bot_flat = rect_path(x0, 0, x0 + bot_w * 0.58, sh)
        return union_all([stem, top_ring, bot_ring, top_flat, mid_flat, bot_flat])

    def _C(x0, x1):
        return _open_c(x0, x1, 0, C, sv, sh, cut_top_y=C * 0.69, cut_bot_y=C * 0.31)

    def _D(x0, x1):
        stem = rect_path(x0, 0, x0 + sv, C)
        cx = x0 + (x1 - x0) * 0.48
        outer = superellipse_path(cx, C * 0.5, x1 - cx, C * 0.5, k=0.64)
        inner = superellipse_path(cx + sv * 0.06, C * 0.5, max(8.0, (x1 - cx) - sv), max(8.0, C * 0.5 - sh), k=0.60)
        half = clip_rect(subtract(outer, [inner]), x0 + sv * 0.4, 0, x1 + 20, C)
        return union_all([stem, half, rect_path(x0, C - sh, cx + 10, C), rect_path(x0, 0, cx + 10, sh)])

    def _E(x0, x1):
        return union_all([
            rect_path(x0, 0, x0 + sv, C),
            rect_path(x0, C - sh, x1, C),
            rect_path(x0, C * 0.52 - sh * 0.48, x1 - (x1 - x0) * 0.14, C * 0.52 + sh * 0.48),
            rect_path(x0, 0, x1, sh),
        ])

    def _F(x0, x1):
        return union_all([
            rect_path(x0, 0, x0 + sv, C),
            rect_path(x0, C - sh, x1, C),
            rect_path(x0, C * 0.50 - sh * 0.48, x1 - (x1 - x0) * 0.16, C * 0.50 + sh * 0.48),
        ])

    def _G(x0, x1):
        c_part = _open_c(x0, x1, 0, C, sv, sh, cut_top_y=C * 0.68, cut_bot_y=C * 0.42)
        spur = rect_path(x1 - sv, 0, x1, C * 0.46)
        bar = rect_path((x0 + x1) * 0.52, C * 0.46 - sh * 0.96, x1, C * 0.46)
        return union_all([c_part, spur, bar])

    def _H(x0, x1):
        return union_all([
            rect_path(x0, 0, x0 + sv, C),
            rect_path(x1 - sv, 0, x1, C),
            rect_path(x0, C * 0.52 - sh * 0.48, x1, C * 0.52 + sh * 0.48),
        ])

    def _I(x0, x1):
        cx = (x0 + x1) * 0.5
        if is_mono:
            sw = max(x1 - x0 - 40, sv * 2.2)
            return union_all([
                rect_path(cx - sv * 0.5, 0, cx + sv * 0.5, C),
                rect_path(cx - sw * 0.5, C - sh, cx + sw * 0.5, C),
                rect_path(cx - sw * 0.5, 0, cx + sw * 0.5, sh),
            ])
        return rect_path(cx - sv * 0.5, 0, cx + sv * 0.5, C)

    def _J(x0, x1):
        stem_x1 = x1 - (18 if is_mono else 12)
        stem = rect_path(stem_x1 - sv, C * 0.30, stem_x1, C)
        top_serif = rect_path(x0 + 30, C - sh, x1, C) if is_mono else pathops.Path()
        hook = stroke_cubic(
            (stem_x1 - sv * 0.5, C * 0.32),
            (stem_x1 - sv * 0.5, -OVERSHOOT + sh * 0.45),
            (x0 + sv * 0.35, -OVERSHOOT + sh * 0.45),
            (x0 + sv * 0.32, C * 0.25),
            sw_v=sv, sw_h=sh,
        )
        return union_all([stem, top_serif, hook])

    def _K(x0, x1):
        # Articulated neo-humanist K: lower leg kicks off the upper diagonal arm
        stem = rect_path(x0, 0, x0 + sv, C)
        jy = C * 0.41
        jx = x0 + sv * 0.58
        up = diagonal_bar(jx, jy - 10, x1, C, sv * 0.94, cap_flat_y=True)
        leg_start_x = jx + (x1 - jx) * 0.28
        leg_start_y = jy + (C - jy) * 0.22
        leg = diagonal_bar(leg_start_x, leg_start_y, x1 + 6, 0, sv * 0.98, cap_flat_y=True)
        return union_all([stem, up, leg])

    def _L(x0, x1):
        return union_all([rect_path(x0, 0, x0 + sv, C), rect_path(x0, 0, x1, sh)])

    def _M(x0, x1):
        cx = (x0 + x1) * 0.5
        s = sv * 0.96
        splay = 0.0 if is_mono else 16.0
        left_s = diagonal_bar(x0, 0, x0 + splay, C, s, cap_flat_y=True)
        right_s = diagonal_bar(x1, 0, x1 - splay, C, s, cap_flat_y=True)
        v_l = diagonal_bar(x0 + splay + s * 0.25, C, cx, C * 0.20, s * 0.86, cap_flat_y=True)
        v_r = diagonal_bar(x1 - splay - s * 0.25, C, cx, C * 0.20, s * 0.86, cap_flat_y=True)
        return clip_rect(union_all([left_s, right_s, v_l, v_r]), x0 - 20, 0, x1 + 20, C)

    def _N(x0, x1):
        s = sv * 0.94
        return clip_rect(union_all([
            rect_path(x0, 0, x0 + s, C),
            rect_path(x1 - s, 0, x1, C),
            diagonal_bar(x0 + s * 0.52, C, x1 - s * 0.52, 0, s * 0.92, cap_flat_y=True),
        ]), x0 - 10, 0, x1 + 10, C)

    def _O(x0, x1):
        return _bowl_side(x0, x1, 0, C, sv, sh, k=0.61)

    def _P(x0, x1):
        ym = C * 0.44
        stem = rect_path(x0, 0, x0 + sv, C)
        cx = x0 + (x1 - x0) * 0.50
        outer = superellipse_path(cx, (ym + C) * 0.5, x1 - cx, (C - ym) * 0.5, k=0.63)
        inner = superellipse_path(cx + sv * 0.08, (ym + C) * 0.5, max(8.0, (x1 - cx) - sv), max(8.0, (C - ym) * 0.5 - sh), k=0.58)
        bowl = clip_rect(subtract(outer, [inner]), x0 + sv * 0.3, ym, x1 + 20, C)
        return union_all([stem, bowl, rect_path(x0, C - sh, cx + 12, C), rect_path(x0, ym, cx + 12, ym + sh)])

    def _Q(x0, x1):
        # Signature sweeping curved tail emerging cleanly from lower right interior
        ring = _bowl_side(x0, x1, 0, C, sv, sh, k=0.61)
        cx = (x0 + x1) * 0.5
        tail = stroke_cubic(
            (cx + (x1 - x0) * 0.04, C * 0.28),
            (cx + (x1 - x0) * 0.22, C * 0.16),
            (cx + (x1 - x0) * 0.36, -68.0),
            (x1 + (28.0 if not is_mono else 12.0), -118.0),
            sw_v=sv * 0.88, sw_h=sh * 0.84, w_start=0.80, w_end=1.0,
        )
        return union_all([ring, tail])

    def _R(x0, x1):
        # Signature subtly S-inflected curved leg
        p = _P(x0, x1)
        leg_x0 = x0 + (x1 - x0) * 0.46
        leg = stroke_cubic(
            (leg_x0, C * 0.46),
            (x1 - (x1 - x0) * 0.22, C * 0.40),
            (x1 - (x1 - x0) * 0.12, C * 0.14),
            (x1 + 6, 0),
            sw_v=sv * 0.96, sw_h=sh * 0.92, w_start=0.92, w_end=1.0,
        )
        return clip_rect(union_all([p, leg]), x0 - 10, 0, x1 + 36, C)

    def _S(x0, x1):
        return _s_curve(x0, x1, 0, C, sv, sh, upper_inset=18.0)

    def _T(x0, x1):
        cx = (x0 + x1) * 0.5
        return union_all([rect_path(x0, C - sh, x1, C), rect_path(cx - sv * 0.5, 0, cx + sv * 0.5, C)])

    def _U(x0, x1):
        left = rect_path(x0, C * 0.35, x0 + sv, C)
        right = rect_path(x1 - sv, C * 0.35, x1, C)
        cx = (x0 + x1) * 0.5
        outer = superellipse_path(cx, C * 0.36, (x1 - x0) * 0.5, C * 0.36 + OVERSHOOT, k=0.60)
        inner = superellipse_path(cx, C * 0.36, max(8.0, (x1 - x0) * 0.5 - sv), max(8.0, C * 0.36 + OVERSHOOT - sh), k=0.58)
        cup = clip_rect(subtract(outer, [inner]), x0 - 10, -OVERSHOOT - 5, x1 + 10, C * 0.38)
        return union_all([left, right, cup])

    def _V(x0, x1):
        cx = (x0 + x1) * 0.5
        apex = sv * 0.50
        return clip_rect(union_all([
            diagonal_bar(x0, C, cx - apex * 0.30, 0, sv, cap_flat_y=True),
            diagonal_bar(x1, C, cx + apex * 0.30, 0, sv, cap_flat_y=True),
        ]), x0 - 15, 0, x1 + 15, C)

    def _W(x0, x1):
        w = x1 - x0
        s = sv * (0.76 if is_mono else 0.82)
        return clip_rect(union_all([
            diagonal_bar(x0, C, x0 + w * 0.24, 0, s, cap_flat_y=True),
            diagonal_bar(x0 + w * 0.24, 0, x0 + w * 0.50, C * 0.82, s * 0.86, cap_flat_y=True),
            diagonal_bar(x0 + w * 0.50, C * 0.82, x0 + w * 0.76, 0, s * 0.86, cap_flat_y=True),
            diagonal_bar(x0 + w * 0.76, 0, x1, C, s, cap_flat_y=True),
        ]), x0 - 15, 0, x1 + 15, C)

    def _X(x0, x1):
        return union_all([
            diagonal_bar(x0, C, x1, 0, sv * 0.96, cap_flat_y=True),
            diagonal_bar(x1, C, x0, 0, sv * 0.96, cap_flat_y=True),
        ])

    def _Y(x0, x1):
        cx = (x0 + x1) * 0.5
        my = C * 0.44
        return union_all([
            diagonal_bar(x0, C, cx, my, sv * 0.95, cap_flat_y=True),
            diagonal_bar(x1, C, cx, my, sv * 0.95, cap_flat_y=True),
            rect_path(cx - sv * 0.5, 0, cx + sv * 0.5, my + 24),
        ])

    def _Z(x0, x1):
        return union_all([
            rect_path(x0, C - sh, x1, C),
            rect_path(x0, 0, x1, sh),
            diagonal_bar(x1, C - sh * 0.4, x0, sh * 0.4, sv * 0.96, cap_flat_y=True),
        ])

    for ch, fn in [
        ("A", _A), ("B", _B), ("C", _C), ("D", _D), ("E", _E), ("F", _F),
        ("G", _G), ("H", _H), ("I", _I), ("J", _J), ("K", _K), ("L", _L),
        ("M", _M), ("N", _N), ("O", _O), ("P", _P), ("Q", _Q), ("R", _R),
        ("S", _S), ("T", _T), ("U", _U), ("V", _V), ("W", _W), ("X", _X),
        ("Y", _Y), ("Z", _Z),
    ]:
        add(ch, ch, fn)

    # --- Lowercase a-z ---
    def _a(x0, x1):
        if is_it:
            return _build_single_story_a(x0, x1, 0, X, sv, sh, it_exit=True)
        return _build_two_story_a(x0, x1, 0, X, sv, sh)

    def _b(x0, x1):
        stem = rect_path(x0, 0, x0 + sv, C)
        bowl = _bowl_side(x0 + sv * 0.14, x1, 0, X, sv * 0.95, sh * 0.94, k=0.60)
        return union_all([stem, bowl])

    def _c(x0, x1):
        return _open_c(x0, x1, 0, X, sv * 0.96, sh * 0.95, cut_top_y=X * 0.69, cut_bot_y=X * 0.31)

    def _d(x0, x1):
        stem = rect_path(x1 - sv, sh * 1.1 if is_it else 0, x1, C)
        bowl = _bowl_side(x0, x1 - sv * 0.14, 0, X, sv * 0.95, sh * 0.94, k=0.60)
        parts = [stem, bowl]
        if is_it:
            parts.append(_exit_hook(x1, 0, sv, sh, reach=44.0))
        return union_all(parts)

    def _e(x0, x1):
        ring = superellipse_ring(x0, -OVERSHOOT, x1, X + OVERSHOOT, sv * 0.95, sh * 0.92, k=0.60)
        bar_y = X * 0.50
        cut = rect_path((x0 + x1) * 0.52, X * 0.24, x1 + 30, bar_y - sh * 0.42)
        bar = rect_path(x0 + sv * 0.3, bar_y - sh * 0.46, x1 - sv * 0.04, bar_y + sh * 0.46)
        return union_all([subtract(ring, [cut]), bar])

    def _f(x0, x1):
        cx = x0 + (x1 - x0) * 0.42 if is_mono else x0 + (x1 - x0) * 0.48
        if is_it:
            # True cursive descending f
            stem = rect_path(cx - sv * 0.48, D * 0.42, cx + sv * 0.48, C - 95)
            top_arch = stroke_cubic(
                (cx, C - 110), (cx, C + OVERSHOOT - sh * 0.34),
                (x1 - 8, C + OVERSHOOT - sh * 0.34), (x1 + 26, C - sh * 0.58),
                sv * 0.92, sh * 0.90,
            )
            bot_tail = stroke_cubic(
                (cx, D * 0.46), (cx, D - 10),
                (x0 - 38, D - 10), (x0 - 52, D * 0.46),
                sv * 0.90, sh * 0.86, w_start=0.95, w_end=0.72,
            )
            bar = rect_path(x0 - 10, X - sh * 0.92, x1 + 16, X)
            return union_all([stem, top_arch, bot_tail, bar])
        stem = rect_path(cx - sv * 0.5, 0, cx + sv * 0.5, C - 95)
        arch = stroke_cubic(
            (cx, C - 115), (cx, C + OVERSHOOT - sh * 0.34),
            (x1 - 12, C + OVERSHOOT - sh * 0.34), (x1 + (22 if not is_mono else 0), C - sh * 0.52),
            sv * 0.94, sh * 0.92,
        )
        bar = rect_path(x0, X - sh * 0.94, x1 + (0 if is_mono else 12), X)
        return union_all([stem, arch, bar])

    def _g(x0, x1):
        if not is_mono and not is_it:
            return _build_double_story_g(x0, x1, X, sv, sh)
        return _build_single_story_g(x0, x1, 0, X, sv, sh)

    def _h(x0, x1):
        return union_all([rect_path(x0, 0, x0 + sv, C), _n_shape(x0, x1, 0, X, sv, sh, it_exit=is_it)])

    def _i(x0, x1):
        cx = (x0 + x1) * 0.5
        dot = _dot(cx, C * 0.90, max(sv * 1.24, 80.0))
        if is_mono:
            stem = rect_path(cx - sv * 0.5, sh * 0.9 if is_it else 0, cx + sv * 0.5, X)
            top = rect_path(cx - (x1 - x0) * 0.30, X - sh, cx + sv * 0.5, X)
            if is_it:
                return union_all([stem, top, _exit_hook(cx + sv * 0.5, 0, sv, sh, reach=52.0), dot])
            base = rect_path(cx - (x1 - x0) * 0.34, 0, cx + (x1 - x0) * 0.34, sh)
            return union_all([stem, top, base, dot])
        stem = rect_path(cx - sv * 0.5, sh * 0.9 if is_it else 0, cx + sv * 0.5, X)
        if is_it:
            return union_all([stem, _exit_hook(cx + sv * 0.5, 0, sv, sh, reach=42.0), dot])
        return union_all([stem, dot])

    def _j(x0, x1):
        cx = (x0 + x1) * 0.5 + (28 if is_mono else 12)
        dot = _dot(cx, C * 0.90, max(sv * 1.24, 80.0))
        stem = rect_path(cx - sv * 0.5, D * 0.30, cx + sv * 0.5, X)
        hook = stroke_cubic((cx, D * 0.34), (cx, D), (x0 + sv * 0.25, D), (x0 - 8, D * 0.80), sw_v=sv, sw_h=sh)
        serif = rect_path(x0 + 36, X - sh, cx + sv * 0.5, X) if is_mono else pathops.Path()
        return union_all([stem, hook, serif, dot])

    def _k(x0, x1):
        # Articulated k echoing capital K
        stem = rect_path(x0, 0, x0 + sv, C)
        jy = X * 0.40
        jx = x0 + sv * 0.56
        up = diagonal_bar(jx, jy - 8, x1, X, sv * 0.88, cap_flat_y=True)
        leg = diagonal_bar(jx + (x1 - jx) * 0.24, jy + (X - jy) * 0.24, x1 + 4, 0, sv * 0.94, cap_flat_y=True)
        return union_all([stem, up, leg])

    def _l(x0, x1):
        cx = (x0 + x1) * 0.5
        if is_mono:
            stem = rect_path(cx - sv * 0.5, sh * 0.8, cx + sv * 0.5, C)
            top = poly_path([(x0 + 36, C - sh * 1.15), (cx + sv * 0.5, C), (cx + sv * 0.5, C - sh * 0.92), (x0 + 36, C - sh * 1.80)])
            foot = _exit_hook(cx + sv * 0.5, 0, sv, sh, reach=min(max(x1 - cx - 26, 38.0), 62.0), lift=0.38)
            return union_all([stem, top, foot])
        # Subtle low curved foot in Telos Stochs UI (disambiguates l from I/1 gracefully)
        stem = rect_path(cx - sv * 0.5, sh * 0.9, cx + sv * 0.5, C)
        foot = _exit_hook(cx + sv * 0.5, 0, sv, sh, reach=42.0 if is_it else 32.0, lift=0.34)
        return union_all([stem, foot])

    def _m(x0, x1):
        mid = (x0 + x1) * 0.5
        s = sv * (0.76 if is_mono else 0.88)
        sh_m = sh * (0.86 if is_mono else 0.92)
        left_arch = _n_shape(x0, mid + s * 0.5, 0, X, s, sh_m, it_exit=False)
        right_arch = _n_shape(mid - s * 0.5, x1, 0, X, s, sh_m, it_exit=is_it)
        return union_all([left_arch, right_arch])

    def _n(x0, x1):
        return _n_shape(x0, x1, 0, X, sv, sh, it_exit=is_it)

    def _o(x0, x1):
        return _bowl_side(x0, x1, 0, X, sv * 0.96, sh * 0.94, k=0.60)

    def _p(x0, x1):
        return union_all([rect_path(x0, D, x0 + sv, X), _bowl_side(x0 + sv * 0.14, x1, 0, X, sv * 0.95, sh * 0.94, k=0.60)])

    def _q(x0, x1):
        return union_all([rect_path(x1 - sv, D, x1, X), _bowl_side(x0, x1 - sv * 0.14, 0, X, sv * 0.95, sh * 0.94, k=0.60)])

    def _r(x0, x1):
        stem = rect_path(x0, 0, x0 + sv, X)
        span_w = max(x1 - x0, sv * 2.2)
        arch_h = X * 0.44
        arch_cy = X + OVERSHOOT - arch_h
        outer = superellipse_path(x0 + span_w * 0.62, arch_cy, span_w * 0.56, arch_h, k=0.58)
        inner = superellipse_path(x0 + span_w * 0.62 + sv * 0.14, arch_cy - sh * 0.04, max(8.0, span_w * 0.56 - sv * 0.95), max(8.0, arch_h - sh * 0.94), k=0.54)
        arch = clip_rect(subtract(outer, [inner]), x0 + sv * 0.05, X * 0.64, x1 + 8.0, X + OVERSHOOT + 4.0)
        return union_all([stem, arch])

    def _s(x0, x1):
        return _s_curve(x0, x1, 0, X, sv * 0.95, sh * 0.92, upper_inset=14.0)

    def _t(x0, x1):
        # Signature arrow-fletching angled chisel top (~22°) + calm low curved foot
        cx = x0 + (x1 - x0) * 0.45
        chisel = poly_path([
            (cx - sv * 0.5, sh * 0.8),
            (cx + sv * 0.5, sh * 0.8),
            (cx + sv * 0.5, C * 0.95),
            (cx - sv * 0.5, C * 0.87),
        ])
        bar = rect_path(x0, X - sh * 0.94, x1, X)
        foot = _exit_hook(cx + sv * 0.5, 0, sv * 0.95, sh * 0.92, reach=min(max(x1 - cx - 22, 36.0), 68.0), lift=0.38)
        return union_all([chisel, bar, foot])

    def _u(x0, x1):
        return _u_shape(x0, x1, 0, X, sv, sh, it_exit=is_it)

    def _v(x0, x1):
        cx = (x0 + x1) * 0.5
        apex = sv * 0.46
        return clip_rect(union_all([
            diagonal_bar(x0, X, cx - apex * 0.28, 0, sv * 0.94, cap_flat_y=True),
            diagonal_bar(x1, X, cx + apex * 0.28, 0, sv * 0.94, cap_flat_y=True),
        ]), x0 - 15, 0, x1 + 15, X)

    def _w(x0, x1):
        w = x1 - x0
        s = sv * (0.74 if is_mono else 0.82)
        return clip_rect(union_all([
            diagonal_bar(x0, X, x0 + w * 0.24, 0, s, cap_flat_y=True),
            diagonal_bar(x0 + w * 0.24, 0, x0 + w * 0.50, X * 0.80, s * 0.86, cap_flat_y=True),
            diagonal_bar(x0 + w * 0.50, X * 0.80, x0 + w * 0.76, 0, s * 0.86, cap_flat_y=True),
            diagonal_bar(x0 + w * 0.76, 0, x1, X, s, cap_flat_y=True),
        ]), x0 - 15, 0, x1 + 15, X)

    def _x(x0, x1):
        return union_all([
            diagonal_bar(x0, X, x1, 0, sv * 0.94, cap_flat_y=True),
            diagonal_bar(x1, X, x0, 0, sv * 0.94, cap_flat_y=True),
        ])

    def _y(x0, x1):
        # Smooth curving descending tail turning gently left
        cx = (x0 + x1) * 0.5
        left = diagonal_bar(x0, X, cx - sv * 0.14, 0, sv * 0.92, cap_flat_y=True)
        right = diagonal_bar(x1, X, cx + sv * 0.08, -22, sv * 0.92, cap_flat_y=True)
        tail = stroke_cubic(
            (cx + sv * 0.06, -12),
            (cx - 28, D * 0.72),
            (x0 + 52, D - 10),
            (x0 - 8, D * 0.82),
            sw_v=sv * 0.92, sw_h=sh * 0.86, w_start=0.95, w_end=0.76,
        )
        return union_all([left, right, tail])

    def _z(x0, x1):
        return union_all([
            rect_path(x0, X - sh * 0.96, x1, X),
            rect_path(x0, 0, x1, sh * 0.96),
            diagonal_bar(x1, X - sh * 0.4, x0, sh * 0.4, sv * 0.94, cap_flat_y=True),
        ])

    for ch, fn in [
        ("a", _a), ("b", _b), ("c", _c), ("d", _d), ("e", _e), ("f", _f),
        ("g", _g), ("h", _h), ("i", _i), ("j", _j), ("k", _k), ("l", _l),
        ("m", _m), ("n", _n), ("o", _o), ("p", _p), ("q", _q), ("r", _r),
        ("s", _s), ("t", _t), ("u", _u), ("v", _v), ("w", _w), ("x", _x),
        ("y", _y), ("z", _z),
    ]:
        add(ch, ch, fn)

    # --- Digits 0-9 ---
    def _0(x0, x1):
        return _digit_zero(x0, x1, 0, C, sv, sh, slash=False)

    def _0_slash(x0, x1):
        return _digit_zero(x0, x1, 0, C, sv, sh, slash=True)

    def _1(x0, x1):
        # Arrow-bevel beak matching t
        cx = (x0 + x1) * 0.5 + 16
        stem = rect_path(cx - sv * 0.5, 0, cx + sv * 0.5, C)
        base = rect_path(x0 + 30, 0, x1 - 24, sh)
        beak = poly_path([
            (x0 + 36, C * 0.72),
            (cx + sv * 0.08, C),
            (cx + sv * 0.08, C - sh * 1.15),
            (x0 + 36, C * 0.72 - sh * 1.05),
        ])
        return union_all([stem, base, beak])

    def _2(x0, x1):
        ym = C * 0.62
        top_r = superellipse_ring(x0 + 4, ym - (C - ym) * 0.45, x1, C + OVERSHOOT, sv * 0.95, sh * 0.92, k=0.58)
        top_arc = clip_rect(top_r, x0, C * 0.66, x1 + 10, C + OVERSHOOT + 4)
        diag = diagonal_bar(x1 - sv * 0.42, C * 0.72, x0 + sv * 0.48, sh * 0.35, sv * 0.92, cap_flat_y=True)
        base = rect_path(x0, 0, x1, sh)
        return clip_rect(union_all([top_arc, diag, base]), x0 - 8, 0, x1 + 8, C + OVERSHOOT + 4)

    def _3(x0, x1):
        ym = C * 0.52
        top_r = superellipse_ring(x0 + 18, ym - sh * 0.48, x1 - 12, C + OVERSHOOT, sv * 0.94, sh * 0.92, k=0.58)
        top_c = subtract(top_r, [rect_path(x0 - 20, ym + sh * 0.30, (x0 + x1) * 0.52, C * 0.80)])
        bot_r = superellipse_ring(x0, -OVERSHOOT, x1, ym + sh * 0.48, sv * 0.96, sh * 0.94, k=0.58)
        bot_c = subtract(bot_r, [rect_path(x0 - 20, C * 0.22, (x0 + x1) * 0.52, ym - sh * 0.32)])
        mid = rect_path((x0 + x1) * 0.38, ym - sh * 0.44, (x0 + x1) * 0.70, ym + sh * 0.44)
        return union_all([top_c, bot_c, mid])

    def _4(x0, x1):
        bar_y = C * 0.25
        vx = x1 - (x1 - x0) * 0.28
        return union_all([
            rect_path(vx - sv * 0.5, 0, vx + sv * 0.5, C),
            rect_path(x0, bar_y, x1, bar_y + sh),
            diagonal_bar(vx - sv * 0.2, C, x0 + sv * 0.38, bar_y + sh * 0.4, sv * 0.94, cap_flat_y=True),
        ])

    def _5(x0, x1):
        ym = C * 0.58
        top = rect_path(x0 + 22, C - sh, x1 - 14, C)
        stem = rect_path(x0 + 22, ym - sh * 0.52, x0 + 22 + sv * 0.94, C)
        bowl_r = superellipse_ring(x0, -OVERSHOOT, x1, ym + sh * 0.36, sv * 0.96, sh * 0.94, k=0.58)
        bowl = subtract(bowl_r, [rect_path(x0 - 20, C * 0.22, (x0 + x1) * 0.52, ym - sh * 0.52)])
        return union_all([top, stem, bowl])

    def _6(x0, x1):
        bowl = _bowl_side(x0, x1, 0, C * 0.56, sv * 0.96, sh * 0.94, k=0.60)
        spine = stroke_cubic(
            (x0 + sv * 0.46, C * 0.30), (x0 + sv * 0.44, C * 0.74),
            (x0 + (x1 - x0) * 0.50, C + OVERSHOOT - sh * 0.40), (x1 - sv * 0.36, C * 0.84),
            sw_v=sv * 0.94, sw_h=sh * 0.90, w_start=0.98, w_end=0.80,
        )
        return union_all([bowl, spine])

    def _7(x0, x1):
        # Signature subtly tensioned archer-bow curve diagonal
        top = rect_path(x0, C - sh, x1, C)
        bow = stroke_cubic(
            (x1 - sv * 0.42, C - sh * 0.45),
            (x1 - sv * 0.55, C * 0.58),
            (x0 + (x1 - x0) * 0.38, C * 0.38),
            (x0 + (x1 - x0) * 0.32, 0),
            sw_v=sv * 0.96, sw_h=sh * 0.92,
        )
        return clip_rect(union_all([top, bow]), x0 - 10, 0, x1 + 10, C)

    def _8(x0, x1):
        ym = C * 0.54
        top = superellipse_ring(x0 + 18, ym - sh * 0.48, x1 - 18, C + OVERSHOOT, sv * 0.92, sh * 0.90, k=0.60)
        bot = superellipse_ring(x0, -OVERSHOOT, x1, ym + sh * 0.48, sv * 0.96, sh * 0.94, k=0.60)
        return union_all([top, bot])

    def _9(x0, x1):
        return transform_path(_6(x0, x1), sx=-1.0, sy=-1.0, cx=(x0 + x1) * 0.5, cy=C * 0.5)

    for name, ch, fn in [
        ("zero", "0", _0), ("zero.slash", "0", _0_slash),
        ("one", "1", _1), ("two", "2", _2), ("three", "3", _3), ("four", "4", _4),
        ("five", "5", _5), ("six", "6", _6), ("seven", "7", _7), ("eight", "8", _8), ("nine", "9", _9),
    ]:
        add(name, ch, fn)

    # --- Punctuation & Operators (unified kite_dot signature) ---
    def _cx(x0, x1):
        return (x0 + x1) * 0.5

    dot_sz = max(sv * 1.24, 82.0)

    add("period", ".", lambda x0, x1: _dot(_cx(x0, x1), dot_sz * 0.54, dot_sz))
    add("comma", ",", lambda x0, x1: _comma_tail(_cx(x0, x1), dot_sz * 1.05, dot_sz))
    add("colon", ":", lambda x0, x1: union_all([_dot(_cx(x0, x1), dot_sz * 0.54, dot_sz), _dot(_cx(x0, x1), X - dot_sz * 0.52, dot_sz)]))
    add("semicolon", ";", lambda x0, x1: union_all([_comma_tail(_cx(x0, x1), dot_sz * 1.05, dot_sz), _dot(_cx(x0, x1), X - dot_sz * 0.52, dot_sz)]))
    add("exclam", "!", lambda x0, x1: union_all([
        poly_path([(_cx(x0, x1) - sv * 0.56, C), (_cx(x0, x1) + sv * 0.56, C), (_cx(x0, x1) + sv * 0.34, C * 0.28), (_cx(x0, x1) - sv * 0.34, C * 0.28)]),
        _dot(_cx(x0, x1), dot_sz * 0.54, dot_sz),
    ]))
    add("question", "?", lambda x0, x1: union_all([
        stroke_cubic((x0 + 26, C * 0.74), (x0 + 26, C + OVERSHOOT - sh * 0.42), (x1 - 22, C + OVERSHOOT - sh * 0.42), (x1 - 26, C * 0.72), sv * 0.94, sh * 0.92),
        stroke_cubic((x1 - 26, C * 0.72), (x1 - 26, C * 0.48), (_cx(x0, x1), C * 0.46), (_cx(x0, x1), C * 0.28), sv * 0.94, sh * 0.92),
        _dot(_cx(x0, x1), dot_sz * 0.54, dot_sz),
    ]))
    add("hyphen", "-", lambda x0, x1: rect_path(x0 + 18, C * 0.40 - sh * 0.48, x1 - 18, C * 0.40 + sh * 0.48), shear=False)
    add("underscore", "_", lambda x0, x1: rect_path(x0 - 22, -138, x1 + 22, -138 + sh * 0.92), shear=False)
    add("plus", "+", lambda x0, x1: union_all([
        rect_path(x0, C * 0.42 - sh * 0.48, x1, C * 0.42 + sh * 0.48),
        rect_path(_cx(x0, x1) - sv * 0.48, C * 0.42 - (x1 - x0) * 0.5, _cx(x0, x1) + sv * 0.48, C * 0.42 + (x1 - x0) * 0.5),
    ]), shear=False)
    add("equal", "=", lambda x0, x1: union_all([
        rect_path(x0, C * 0.52 - sh * 0.46, x1, C * 0.52 + sh * 0.46),
        rect_path(x0, C * 0.32 - sh * 0.46, x1, C * 0.32 + sh * 0.46),
    ]), shear=False)
    add("less", "<", lambda x0, x1: stroke_polyline([(x1 - 12, C * 0.72), (x0 + 12, C * 0.42), (x1 - 12, C * 0.12)], sh * 0.98, join_miter=False), shear=False)
    add("greater", ">", lambda x0, x1: stroke_polyline([(x0 + 12, C * 0.72), (x1 - 12, C * 0.42), (x0 + 12, C * 0.12)], sh * 0.98, join_miter=False), shear=False)
    add("slash", "/", lambda x0, x1: diagonal_bar(x0, -85, x1, C + 55, sv * 0.88, cap_flat_y=True), shear=False)
    add("backslash", "\\", lambda x0, x1: diagonal_bar(x0, C + 55, x1, -85, sv * 0.88, cap_flat_y=True), shear=False)
    add("bar", "|", lambda x0, x1: rect_path(_cx(x0, x1) - sv * 0.42, -165, _cx(x0, x1) + sv * 0.42, C + 125), shear=False)
    add("parenleft", "(", lambda x0, x1: stroke_cubic((_cx(x0, x1) + 75, C + 92), (_cx(x0, x1) - 65, C * 0.65), (_cx(x0, x1) - 65, C * 0.12), (_cx(x0, x1) + 75, -138), sv * 0.90, sh * 0.84))
    add("parenright", ")", lambda x0, x1: stroke_cubic((_cx(x0, x1) - 75, C + 92), (_cx(x0, x1) + 65, C * 0.65), (_cx(x0, x1) + 65, C * 0.12), (_cx(x0, x1) - 75, -138), sv * 0.90, sh * 0.84))
    add("bracketleft", "[", lambda x0, x1: union_all([
        rect_path(_cx(x0, x1) - 60, -132, _cx(x0, x1) - 60 + sv * 0.88, C + 92),
        rect_path(_cx(x0, x1) - 60, C + 92 - sh * 0.88, _cx(x0, x1) + 85, C + 92),
        rect_path(_cx(x0, x1) - 60, -132, _cx(x0, x1) + 85, -132 + sh * 0.88),
    ]))
    add("bracketright", "]", lambda x0, x1: union_all([
        rect_path(_cx(x0, x1) + 60 - sv * 0.88, -132, _cx(x0, x1) + 60, C + 92),
        rect_path(_cx(x0, x1) - 85, C + 92 - sh * 0.88, _cx(x0, x1) + 60, C + 92),
        rect_path(_cx(x0, x1) - 85, -132, _cx(x0, x1) + 60, -132 + sh * 0.88),
    ]))
    # Sculpted braces with crisp central beak
    add("braceleft", "{", lambda x0, x1: union_all([
        stroke_cubic((_cx(x0, x1) + 84, C + 92), (_cx(x0, x1) - 24, C + 92), (_cx(x0, x1) + 8, C * 0.56), (_cx(x0, x1) - 88, C * 0.42), sv * 0.86, sh * 0.80),
        stroke_cubic((_cx(x0, x1) - 88, C * 0.42), (_cx(x0, x1) + 8, C * 0.28), (_cx(x0, x1) - 24, -132), (_cx(x0, x1) + 84, -132), sv * 0.86, sh * 0.80),
    ]))
    add("braceright", "}", lambda x0, x1: union_all([
        stroke_cubic((_cx(x0, x1) - 84, C + 92), (_cx(x0, x1) + 24, C + 92), (_cx(x0, x1) - 8, C * 0.56), (_cx(x0, x1) + 88, C * 0.42), sv * 0.86, sh * 0.80),
        stroke_cubic((_cx(x0, x1) + 88, C * 0.42), (_cx(x0, x1) - 8, C * 0.28), (_cx(x0, x1) + 24, -132), (_cx(x0, x1) - 84, -132), sv * 0.86, sh * 0.80),
    ]))
    add("quotesingle", "'", lambda x0, x1: poly_path([
        (_cx(x0, x1) - sv * 0.44, C + 32), (_cx(x0, x1) + sv * 0.44, C + 32),
        (_cx(x0, x1) + sv * 0.22, C - 208), (_cx(x0, x1) - sv * 0.22, C - 208),
    ]))
    add("quotedbl", '"', lambda x0, x1: union_all([
        poly_path([(_cx(x0, x1) - 74 - sv * 0.34, C + 32), (_cx(x0, x1) - 74 + sv * 0.34, C + 32), (_cx(x0, x1) - 74 + sv * 0.16, C - 208), (_cx(x0, x1) - 74 - sv * 0.16, C - 208)]),
        poly_path([(_cx(x0, x1) + 74 - sv * 0.34, C + 32), (_cx(x0, x1) + 74 + sv * 0.34, C + 32), (_cx(x0, x1) + 74 + sv * 0.16, C - 208), (_cx(x0, x1) + 74 - sv * 0.16, C - 208)]),
    ]))
    add("grave", "`", lambda x0, x1: diagonal_bar(_cx(x0, x1) - 65, C + 45, _cx(x0, x1) + 55, C - 110, sv * 0.88, cap_flat_y=True))
    add("asciicircum", "^", lambda x0, x1: stroke_polyline([(x0 + 18, C * 0.56), (_cx(x0, x1), C + 12), (x1 - 18, C * 0.56)], sh * 0.96, join_miter=False), shear=False)
    add("asciitilde", "~", lambda x0, x1: stroke_cubic((x0 - 6, C * 0.36), (x0 + (x1 - x0) * 0.28, C * 0.62), (x1 - (x1 - x0) * 0.28, C * 0.22), (x1 + 6, C * 0.48), sv * 0.90, sh * 0.90), shear=False)

    def _asterisk(x0, x1):
        # Tapered 6-point reticle star
        cx, cy = _cx(x0, x1), C * 0.78
        r_out = 138.0 if not is_mono else 148.0
        hw_root = max(sh * 0.46, 22.0)
        parts = []
        for ang in (90, 150, 210, 270, 330, 30):
            rad = math.radians(ang)
            ux, uy = math.cos(rad), math.sin(rad)
            nx, ny = -uy, ux
            parts.append(poly_path([
                (cx + nx * hw_root * 0.65, cy + ny * hw_root * 0.65),
                (cx + ux * r_out + nx * hw_root * 0.28, cy + uy * r_out + ny * hw_root * 0.28),
                (cx + ux * r_out - nx * hw_root * 0.28, cy + uy * r_out - ny * hw_root * 0.28),
                (cx - nx * hw_root * 0.65, cy - ny * hw_root * 0.65),
            ]))
        return union_all(parts)

    add("asterisk", "*", _asterisk, shear=False)

    def _numbersign(x0, x1):
        return union_all([
            diagonal_bar(x0 + (x1 - x0) * 0.26, 0, x0 + (x1 - x0) * 0.42, C, sv * 0.80, cap_flat_y=True),
            diagonal_bar(x0 + (x1 - x0) * 0.62, 0, x0 + (x1 - x0) * 0.78, C, sv * 0.80, cap_flat_y=True),
            rect_path(x0 - 6, C * 0.62, x1 + 6, C * 0.62 + sh * 0.80),
            rect_path(x0 - 6, C * 0.26, x1 + 6, C * 0.26 + sh * 0.80),
        ])

    add("numbersign", "#", _numbersign)
    add("dollar", "$", lambda x0, x1: union_all([
        _s_curve(x0, x1, 0, C, sv * 0.94, sh * 0.90, upper_inset=14.0),
        rect_path(_cx(x0, x1) - sv * 0.34, -90, _cx(x0, x1) + sv * 0.34, C + 90),
    ]))

    def _percent(x0, x1):
        r = 108.0 if is_mono else 125.0
        return union_all([
            superellipse_ring(x0, C - r * 2.1, x0 + r * 2.0, C, sv * 0.72, sh * 0.70, k=0.58),
            superellipse_ring(x1 - r * 2.0, 0, x1, r * 2.1, sv * 0.72, sh * 0.70, k=0.58),
            diagonal_bar(x0 + 18, 0, x1 - 18, C, sv * 0.80, cap_flat_y=True),
        ])

    add("percent", "%", _percent)

    def _ampersand(x0, x1):
        # Sculpted open figure-8 ampersand (balanced upper teardrop + rounded lower bowl + clean diagonal tail)
        w = x1 - x0
        top_r = superellipse_ring(x0 + w * 0.14, C * 0.48, x0 + w * 0.68, C + OVERSHOOT, sv * 0.82, sh * 0.78, k=0.58)
        bot_r = superellipse_ring(x0, -OVERSHOOT, x0 + w * 0.76, C * 0.54, sv * 0.88, sh * 0.84, k=0.58)
        # Open the right flank of the lower bowl smoothly
        bot_open = subtract(bot_r, [rect_path(x0 + w * 0.54, C * 0.18, x1 + 20, C * 0.56)])
        # Diagonal crossing stroke from upper-left shoulder down through waist to lower-right foot
        tail = diagonal_bar(x0 + w * 0.24, C * 0.58, x1 + 2, 0, sv * 0.86, cap_flat_y=True)
        # Right rising sweep finishing the lower bowl
        sweep = diagonal_bar(x0 + w * 0.56, C * 0.04, x1 - 4, C * 0.42, sv * 0.78, cap_flat_y=True)
        return union_all([top_r, bot_open, tail, sweep])

    add("ampersand", "&", _ampersand)

    def _at(x0, x1):
        outer = _open_c(x0, x1, -40, C + 10, sv * 0.74, sh * 0.70, cut_top_y=C * 0.30, cut_bot_y=C * 0.14)
        ix0 = x0 + (x1 - x0) * 0.25
        ix1 = x1 - (x1 - x0) * 0.25
        inner = superellipse_ring(ix0, C * 0.20, ix1, C * 0.74, sv * 0.70, sh * 0.68, k=0.60)
        stem = rect_path(ix1 - sv * 0.70, C * 0.18, ix1, C * 0.74)
        link = stroke_cubic((ix1 - sv * 0.35, C * 0.22), (ix1 + 10, C * 0.10), (x1 - sv * 0.36, C * 0.16), (x1 - sv * 0.36, C * 0.44), sv * 0.70, sh * 0.68)
        return union_all([outer, inner, stem, link])

    add("at", "@", _at)

    return out
