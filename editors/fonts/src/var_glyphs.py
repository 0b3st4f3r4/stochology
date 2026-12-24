"""Fixed-topology Spectral Variable Font glyph builder (SPEC 360..700 × wght 300..700).

Chromatic typography design philosophy (Red 700 nm -> Ultraviolet 360 nm):
- 700 nm (Red · long wavelength, warm editorial humanist):
    wider open stance (1.06x), stronger calligraphic contrast (stem_h/stem_v = 0.72),
    organic oval bowls (k = 0.54), warm flared stems (+14), soft diamond dots,
    expansive Q/R/y tails, slightly lower calm x-height (-16).
- 666 nm (Canonical Red · T7 default, matching fixed Zed form):
    balanced neo-humanist precision (1.00x, contrast 0.835, k = 0.60, flare +3).
- 525 nm (Green · T4 mid anchor, architectural grotesk):
    neutral poised stance (0.96x, contrast 0.90, k = 0.67, flare 0, taller x-height +12).
- 360 nm (Ultraviolet · T1 short wavelength, condensed crystalline/laser):
    narrow high-frequency stance (0.88x), near-monoline laser contrast (0.97),
    faceted squircle bowls (k = 0.78), crisp bevel terminals (-10), needle dots,
    tight sharp terminals, tall x-height (+24).

Covers: 95 printable ASCII + zero.slash, Latin-1/PT-BR/European/IAST diacritics,
full Greek (+ tonic/polytonic), full Russian + Slavic Cyrillic (w/ cursive italics),
Lean 4 / math / logic, arrows, geometric shapes, superscripts/subscripts, box drawing,
Stochology PUA emblems, and Skopos Stochs `calt` code ligatures.
"""

from __future__ import annotations

from dataclasses import dataclass
import math

from metrics import (
    CAP_HEIGHT,
    DESCENDER_DEPTH,
    ITALIC_SLOPE,
    MONO_ADVANCE,
    OVERSHOOT,
    glyph_advance as _base_glyph_advance,
    StyleSpec,
)
from var_geometry import (
    Shape,
    v_arc_ribbon,
    v_chamfer_rect,
    v_cubic_ribbon,
    v_d_bowl,
    v_diagonal_bar,
    v_join,
    v_kite_dot,
    v_poly,
    v_polyline,
    v_rect,
    v_ring,
    v_stem,
    v_superellipse,
    v_transform,
)


@dataclass(frozen=True)
class SpectralSpec:
    nm: int               # 360, 525, 666, 700
    weight_class: int     # 300, 400, 700
    is_mono: bool
    is_italic: bool
    width_scale: float
    contrast_ratio: float
    bowl_k: float
    x_height_delta: float
    flare: float
    kite_facet: float
    kite_aspect: float
    tail_sweep: float
    mono_pad: float

    @property
    def stem_v(self) -> float:
        if self.is_mono:
            base = {300: 54.0, 400: 72.0, 700: 118.0}[self.weight_class]
        else:
            base = {300: 56.0, 400: 76.0, 700: 124.0}[self.weight_class]
        return base * (0.98 if self.is_italic else 1.0)

    @property
    def stem_h(self) -> float:
        return self.stem_v * self.contrast_ratio

    @property
    def x_height(self) -> float:
        return 542.0 + self.x_height_delta

    @property
    def dummy_style(self) -> StyleSpec:
        return StyleSpec(
            family="", subfamily="", weight_class=self.weight_class,
            is_mono=self.is_mono, is_italic=self.is_italic, is_bold=(self.weight_class >= 700),
            stem_v=self.stem_v, stem_h=self.stem_h, thin_factor=0.74, tracking=0.0,
            filename="", ribbi_family="", ribbi_subfamily="", ps_name="",
        )


SPECTRAL_ANCHORS: dict[int, dict[str, float]] = {
    700: dict(width_scale=1.06, contrast_ratio=0.72,  bowl_k=0.54, x_height_delta=-16.0, flare=14.0,  kite_facet=0.22, kite_aspect=1.02, tail_sweep=1.28, mono_pad=38.0),
    666: dict(width_scale=1.00, contrast_ratio=0.835, bowl_k=0.60, x_height_delta=0.0,   flare=3.0,   kite_facet=0.14, kite_aspect=1.12, tail_sweep=1.00, mono_pad=50.0),
    525: dict(width_scale=0.96, contrast_ratio=0.90,  bowl_k=0.67, x_height_delta=12.0,  flare=0.0,   kite_facet=0.10, kite_aspect=1.22, tail_sweep=0.78, mono_pad=56.0),
    360: dict(width_scale=0.88, contrast_ratio=0.97,  bowl_k=0.78, x_height_delta=24.0,  flare=-10.0, kite_facet=0.04, kite_aspect=1.38, tail_sweep=0.50, mono_pad=68.0),
}


def make_spectral_spec(nm: int, weight_class: int, is_mono: bool, is_italic: bool) -> SpectralSpec:
    p = SPECTRAL_ANCHORS[nm]
    return SpectralSpec(nm=nm, weight_class=weight_class, is_mono=is_mono, is_italic=is_italic, **p)


def spectral_advance(spec: SpectralSpec, ch: str) -> int:
    if spec.is_mono:
        return MONO_ADVANCE
    base = _base_glyph_advance(spec.dummy_style, ch)
    if ch in "─│┌┐└┘├┤┬┴┼═║╔╗╚╝╠╣╦╩╬":
        return base
    if ch.isdigit():
        return int(round(560.0 * spec.width_scale))
    return int(round(base * spec.width_scale))


def build_spectral_glyphs(spec: SpectralSpec) -> tuple[dict[str, tuple[Shape, int]], dict[int, str], str]:
    """Return (glyph_map, cmap, fea_code) with 100% invariant topology across (SPEC, wght)."""
    sv = spec.stem_v
    sh = spec.stem_h
    k = spec.bowl_k
    fl = spec.flare
    kf = spec.kite_facet
    ka = spec.kite_aspect
    swp = spec.tail_sweep
    C = CAP_HEIGHT
    X = spec.x_height
    D = DESCENDER_DEPTH
    is_mono = spec.is_mono
    is_it = spec.is_italic

    glyphs: dict[str, tuple[Shape, int]] = {}
    cmap: dict[int, str] = {}

    def box(ch: str) -> tuple[float, float, int]:
        adv = spectral_advance(spec, ch)
        if is_mono:
            pad = spec.mono_pad if spec.weight_class <= 400 else max(30.0, spec.mono_pad - 6.0)
        else:
            pad = (52.0 if spec.weight_class <= 400 else 46.0) * (0.92 if spec.nm == 360 else 1.0)
        return pad, adv - pad, adv

    def italic_wrap(s: Shape, adv: int) -> Shape:
        if not is_it or not s:
            return s
        return v_transform(s, sx=0.985, shear_x=ITALIC_SLOPE, cx=adv * 0.5, cy=X * 0.45)

    def put_ascii(name: str, ch: str, shape: Shape, shear: bool = True) -> None:
        _, _, adv = box(ch)
        glyphs[name] = (italic_wrap(shape, adv) if shear else shape, adv)
        if len(ch) == 1 and name == ch or name in (
            "space", "exclam", "quotedbl", "numbersign", "dollar", "percent",
            "ampersand", "quotesingle", "parenleft", "parenright", "asterisk",
            "plus", "comma", "hyphen", "period", "slash", "zero", "one", "two",
            "three", "four", "five", "six", "seven", "eight", "nine", "colon",
            "semicolon", "less", "equal", "greater", "question", "at",
            "bracketleft", "backslash", "bracketright", "asciicircum",
            "underscore", "grave", "braceleft", "bar", "braceright", "asciitilde",
        ):
            cmap[ord(ch)] = name

    def put_char(ch: str, name: str, shape: Shape, adv: int | None = None, shear: bool = False) -> None:
        a = adv if adv is not None else spectral_advance(spec, ch)
        s = italic_wrap(shape, a) if shear else shape
        glyphs[name] = (s, a)
        cmap[ord(ch)] = name

    def dot(cx: float, cy: float, size: float) -> Shape:
        return v_kite_dot(cx, cy, size, facet=kf, aspect=ka)

    def dot_sz_base() -> float:
        return max(sv * 1.24, 80.0)

    def n_arch(x0: float, x1: float, y0: float, y1: float, wv: float, wh: float, exit_hook: bool = False) -> Shape:
        span_w = max(wv * 2.1, x1 - x0)
        arch_h = min((y1 - y0) * 0.45, max(span_w * 0.54, 172.0))
        cy = y1 + OVERSHOOT - arch_h
        rx = span_w * 0.5
        cx = (x0 + x1) * 0.5
        left = v_stem(x0, y0, x0 + wv, y1, flare=fl * 0.85, top_flare=True, bot_flare=True)
        arch = v_arc_ribbon(cx, cy, rx, arch_h, wv * 0.96, wh * 0.96, k, 180.0, 0.0, steps=16)
        right_y0 = wh * 1.05 if exit_hook else y0
        right = v_stem(x1 - wv, right_y0, x1, cy + 12.0, flare=fl * 0.85, top_flare=False, bot_flare=not exit_hook)
        parts = [left, arch, right]
        if exit_hook:
            reach = 44.0 * swp
            parts.append(v_cubic_ribbon(
                (x1 - wv * 0.5, max(right_y0 + 20.0, 62.0)),
                (x1 - wv * 0.45, -OVERSHOOT + wh * 0.44),
                (x1 + reach * 0.50, -OVERSHOOT + wh * 0.38),
                (x1 + reach, wh * 0.36),
                wv * 0.88, wh * 0.84, steps=10, w_start=0.96, w_end=0.76,
            ))
        return v_join(*parts)

    def exit_hook(x_r: float, y0: float, wv: float, wh: float, reach: float = 42.0, lift: float = 0.36) -> Shape:
        r = reach * swp
        return v_cubic_ribbon(
            (x_r - wv * 0.5, max(y0 + wh * 1.15, 62.0)),
            (x_r - wv * 0.45, -OVERSHOOT + wh * 0.44),
            (x_r + r * 0.50, -OVERSHOOT + wh * 0.38),
            (x_r + r, wh * lift),
            wv * 0.88, wh * 0.84, steps=10, w_start=0.96, w_end=0.76,
        )

    def open_c(x0: float, x1: float, y0: float, y1: float, wv: float, wh: float, gap_deg: float = 42.0) -> Shape:
        cx, cy = (x0 + x1) * 0.5, (y0 + y1) * 0.5
        rx, ry = max(wv + 6.0, (x1 - x0) * 0.5), max(wh + 6.0, (y1 - y0) * 0.5 + OVERSHOOT)
        # Slightly tighter aperture at UV, warmer open mouth at Red
        g = gap_deg * (0.86 if spec.nm == 360 else (1.10 if spec.nm == 700 else 1.0))
        return v_arc_ribbon(cx, cy, rx, ry, wv, wh, k, g, 360.0 - g, steps=24)

    def s_curve(x0: float, x1: float, y0: float, y1: float, wv: float, wh: float, inset: float = 16.0) -> Shape:
        ym = (y0 + y1) * 0.50 + (y1 - y0) * 0.02
        ux0 = x0 + inset * 0.55
        ux1 = x1 - inset
        p_top = (ux1 - wv * 0.28, y1 - (y1 - ym) * 0.40)
        p_tmid = ((ux0 + ux1) * 0.50, y1 + OVERSHOOT - wh * 0.48)
        p_l = (ux0 + wv * 0.48, (y1 + ym) * 0.50 + 4.0)
        p_mid = ((x0 + x1) * 0.50, ym)
        p_r = (x1 - wv * 0.48, (y0 + ym) * 0.50 - 6.0)
        p_bmid = ((x0 + x1) * 0.50, y0 - OVERSHOOT + wh * 0.48)
        p_bot = (x0 + wv * 0.28, y0 + (ym - y0) * 0.38)
        return v_join(
            v_cubic_ribbon(p_top, (ux1 - wv * 0.16, y1 + OVERSHOOT - wh * 0.42), (p_tmid[0] + (ux1 - ux0) * 0.22, p_tmid[1]), p_tmid, wv, wh, steps=10, w_start=0.84, w_end=0.96),
            v_cubic_ribbon(p_tmid, (ux0 + wv * 0.45, p_tmid[1]), (p_l[0], y1 - (y1 - ym) * 0.20), p_l, wv, wh, steps=10, w_start=0.96, w_end=0.96),
            v_cubic_ribbon(p_l, (p_l[0], ym + (y1 - ym) * 0.08), (p_mid[0] - (x1 - x0) * 0.18, ym + wh * 0.56), p_mid, wv, wh, steps=10, w_start=0.96, w_end=0.94),
            v_cubic_ribbon(p_mid, (p_mid[0] + (x1 - x0) * 0.22, ym - wh * 0.56), (p_r[0], ym - (ym - y0) * 0.08), p_r, wv, wh, steps=10, w_start=0.94, w_end=0.98),
            v_cubic_ribbon(p_r, (p_r[0], y0 + (ym - y0) * 0.18), (x1 - wv * 0.45, p_bmid[1]), p_bmid, wv, wh, steps=10, w_start=0.98, w_end=0.96),
            v_cubic_ribbon(p_bmid, (p_bmid[0] - (x1 - x0) * 0.24, p_bmid[1]), (x0 + wv * 0.16, y0 - OVERSHOOT + wh * 0.42), p_bot, wv, wh, steps=10, w_start=0.96, w_end=0.84),
        )

    def comma_tail(cx: float, y_top: float, sz: float) -> Shape:
        return v_join(
            dot(cx, y_top - sz * 0.50, sz),
            v_poly([
                (cx + sz * 0.42, y_top - sz * 0.48),
                (cx + sz * 0.42, y_top - sz * 1.12),
                (cx - sz * 0.14 * swp, y_top - sz * 2.02),
                (cx - sz * 0.46 * swp, y_top - sz * 1.80),
                (cx + sz * 0.04, y_top - sz * 0.96),
            ]),
        )

    def accent_shape(kind: str, cx: float, y_base: float) -> Shape:
        w = max(sv * 1.85, 128.0)
        h = max(sh * 1.45, 90.0)
        sw = sh * 0.86
        if kind == "acute":
            return v_diagonal_bar(cx - w * 0.30, y_base, cx + w * 0.42, y_base + h, sw, cap_flat_y=True)
        if kind == "grave":
            return v_diagonal_bar(cx + w * 0.30, y_base, cx - w * 0.42, y_base + h, sw, cap_flat_y=True)
        if kind == "circumflex":
            return v_polyline([(cx - w * 0.62, y_base + 4), (cx, y_base + h + 4), (cx + w * 0.62, y_base + 4)], sw * 0.88)
        if kind == "caron":
            return v_polyline([(cx - w * 0.62, y_base + h), (cx, y_base + 4), (cx + w * 0.62, y_base + h)], sw * 0.88)
        if kind == "tilde":
            return v_cubic_ribbon((cx - w * 0.72, y_base + h * 0.25), (cx - w * 0.24, y_base + h * 1.05), (cx + w * 0.24, y_base - h * 0.15), (cx + w * 0.72, y_base + h * 0.72), sw * 0.88, sw * 0.86, steps=12)
        if kind == "macron":
            return v_rect(cx - w * 0.68, y_base + 24, cx + w * 0.68, y_base + 24 + sw * 0.86)
        if kind == "dieresis":
            ds = max(sv * 1.06, 68.0)
            gap = max(w * 0.45, ds * 0.82)
            return v_join(dot(cx - gap, y_base + 18 + ds * 0.5, ds), dot(cx + gap, y_base + 18 + ds * 0.5, ds))
        if kind == "ring":
            r = max(sv * 0.90, 62.0)
            return v_ring(cx - r, y_base + 8, cx + r, y_base + 8 + r * 2.0, sw * 0.68, sw * 0.68, k=k)
        if kind == "breve":
            return v_cubic_ribbon((cx - w * 0.58, y_base + h * 0.88), (cx - w * 0.34, y_base + 4), (cx + w * 0.34, y_base + 4), (cx + w * 0.58, y_base + h * 0.88), sw * 0.86, sw * 0.84, steps=12)
        if kind == "dotabove":
            ds = max(sv * 1.10, 72.0)
            return dot(cx, y_base + 16 + ds * 0.5, ds)
        if kind == "dotbelow":
            ds = max(sv * 1.08, 70.0)
            return dot(cx, -138 + ds * 0.5, ds)
        if kind == "cedilla":
            return v_join(
                v_rect(cx - sw * 0.36, -64, cx + sw * 0.36, 10),
                v_cubic_ribbon((cx, -54), (cx + w * 0.58, -58), (cx + w * 0.56, -158), (cx - w * 0.38, -148), sw * 0.82, sw * 0.80, steps=10),
            )
        if kind == "rough":
            rw = max(sv * 1.18, 78.0)
            rh = max(sh * 1.68, 114.0)
            return v_cubic_ribbon(
                (cx + rw * 0.42, y_base + rh),
                (cx - rw * 0.54, y_base + rh * 0.72),
                (cx - rw * 0.54, y_base + rh * 0.30),
                (cx + rw * 0.42, y_base),
                sw * 0.80, sw * 0.76, steps=10, w_start=1.10, w_end=0.72,
            )
        if kind == "smooth":
            rw = max(sv * 1.18, 78.0)
            rh = max(sh * 1.68, 114.0)
            return v_cubic_ribbon(
                (cx - rw * 0.42, y_base + rh),
                (cx + rw * 0.54, y_base + rh * 0.72),
                (cx + rw * 0.54, y_base + rh * 0.30),
                (cx - rw * 0.42, y_base),
                sw * 0.80, sw * 0.76, steps=10, w_start=1.10, w_end=0.72,
            )
        return []

    def arrow_head(tx: float, ty: float, dx: float, dy: float, sz: float, sw: float) -> Shape:
        L = math.hypot(dx, dy) or 1.0
        ux, uy = dx / L, dy / L
        nx, ny = -uy, ux
        p1 = (tx - ux * sz + nx * sz * 0.82, ty - uy * sz + ny * sz * 0.82)
        p2 = (tx - ux * sz - nx * sz * 0.82, ty - uy * sz - ny * sz * 0.82)
        return v_polyline([p1, (tx, ty), p2], sw * 0.92)

    # Space + common web/UI Unicode aliases (reusing existing glyphs, zero topology change)
    put_ascii("space", " ", [], shear=False)
    for _cp, _gn in (
        (0x00A0, "space"),
        (0x2009, "space"),
        (0x202F, "space"),
        (0x2010, "hyphen"),
        (0x2011, "hyphen"),
        (0x2212, "endash"),
        (0x2715, "multiply"),
        (0x2039, "less"),
        (0x203A, "greater"),
    ):
        cmap[_cp] = _gn

    # === 1. UPPERCASE A-Z ===
    def _A(x0, x1):
        cx = (x0 + x1) * 0.5
        apex = sv * 0.50
        return v_join(
            v_diagonal_bar(x0, 0, cx - apex * 0.28, C, sv, cap_flat_y=True),
            v_diagonal_bar(x1, 0, cx + apex * 0.28, C, sv, cap_flat_y=True),
            v_rect(x0 + (x1 - x0) * 0.20, C * 0.31, x1 - (x1 - x0) * 0.20, C * 0.31 + sh * 0.96),
        )

    def _B(x0, x1):
        ym = C * 0.53
        return v_join(
            v_d_bowl(x0, ym - sh * 0.48, x1 - 18.0, C, sv * 0.94, sh * 0.90, k=k),
            v_d_bowl(x0, 0, x1, ym + sh * 0.48, sv * 0.96, sh * 0.94, k=k),
        )

    def _C(x0, x1): return open_c(x0, x1, 0, C, sv, sh, 44.0)
    def _D(x0, x1): return v_d_bowl(x0, 0, x1, C, sv, sh, k=k)
    def _E(x0, x1): return v_join(v_stem(x0, 0, x0 + sv, C, fl), v_rect(x0, C - sh, x1, C), v_rect(x0, C * 0.52 - sh * 0.48, x1 - (x1 - x0) * 0.14, C * 0.52 + sh * 0.48), v_rect(x0, 0, x1, sh))
    def _F(x0, x1): return v_join(v_stem(x0, 0, x0 + sv, C, fl), v_rect(x0, C - sh, x1, C), v_rect(x0, C * 0.50 - sh * 0.48, x1 - (x1 - x0) * 0.16, C * 0.50 + sh * 0.48))
    def _G(x0, x1): return v_join(open_c(x0, x1, 0, C, sv, sh, 42.0), v_stem(x1 - sv, 0, x1, C * 0.46, fl * 0.5, False, True), v_rect((x0 + x1) * 0.52, C * 0.46 - sh * 0.96, x1, C * 0.46))
    def _H(x0, x1): return v_join(v_stem(x0, 0, x0 + sv, C, fl), v_stem(x1 - sv, 0, x1, C, fl), v_rect(x0, C * 0.52 - sh * 0.48, x1, C * 0.52 + sh * 0.48))

    def _I(x0, x1):
        cx = (x0 + x1) * 0.5
        if is_mono:
            sw = max(x1 - x0 - 40.0, sv * 2.1)
            return v_join(v_stem(cx - sv * 0.5, 0, cx + sv * 0.5, C, fl), v_rect(cx - sw * 0.5, C - sh, cx + sw * 0.5, C), v_rect(cx - sw * 0.5, 0, cx + sw * 0.5, sh))
        return v_stem(cx - sv * 0.5, 0, cx + sv * 0.5, C, fl)

    def _J(x0, x1):
        sx1 = x1 - (18.0 if is_mono else 12.0)
        parts = [
            v_stem(sx1 - sv, C * 0.30, sx1, C, fl, True, False),
            v_cubic_ribbon((sx1 - sv * 0.5, C * 0.32), (sx1 - sv * 0.5, -OVERSHOOT + sh * 0.45), (x0 + sv * 0.35, -OVERSHOOT + sh * 0.45), (x0 + sv * 0.32, C * 0.25), sv, sh, steps=16),
        ]
        if is_mono:
            parts.append(v_rect(x0 + 30.0, C - sh, x1, C))
        return v_join(*parts)

    def _K(x0, x1):
        jy = C * 0.41
        jx = x0 + sv * 0.58
        return v_join(
            v_stem(x0, 0, x0 + sv, C, fl),
            v_diagonal_bar(jx, jy - 10, x1, C, sv * 0.94, cap_flat_y=True),
            v_diagonal_bar(jx + (x1 - jx) * 0.28, jy + (C - jy) * 0.22, x1 + 6, 0, sv * 0.98, cap_flat_y=True),
        )

    def _L(x0, x1): return v_join(v_stem(x0, 0, x0 + sv, C, fl), v_rect(x0, 0, x1, sh))

    def _M(x0, x1):
        cx = (x0 + x1) * 0.5
        s = sv * 0.96
        splay = 0.0 if is_mono else (22.0 if spec.nm == 700 else (16.0 if spec.nm == 666 else (8.0 if spec.nm == 525 else 0.0)))
        return v_join(
            v_diagonal_bar(x0, 0, x0 + splay, C, s, cap_flat_y=True),
            v_diagonal_bar(x1, 0, x1 - splay, C, s, cap_flat_y=True),
            v_diagonal_bar(x0 + splay + s * 0.25, C, cx, C * 0.20, s * 0.86, cap_flat_y=True),
            v_diagonal_bar(x1 - splay - s * 0.25, C, cx, C * 0.20, s * 0.86, cap_flat_y=True),
        )

    def _N(x0, x1):
        s = sv * 0.94
        return v_join(v_stem(x0, 0, x0 + s, C, fl), v_stem(x1 - s, 0, x1, C, fl), v_diagonal_bar(x0 + s * 0.52, C, x1 - s * 0.52, 0, s * 0.92, cap_flat_y=True))

    def _O(x0, x1): return v_ring(x0, -OVERSHOOT, x1, C + OVERSHOOT, sv, sh, k=k)
    def _P(x0, x1): return v_join(v_stem(x0, 0, x0 + sv, C, fl), v_d_bowl(x0, C * 0.44, x1, C, sv * 0.96, sh * 0.94, k=k))

    def _Q(x0, x1):
        cx = (x0 + x1) * 0.5
        ext = (26.0 if not is_mono else 10.0) * swp
        return v_join(
            _O(x0, x1),
            v_cubic_ribbon((cx + (x1 - x0) * 0.04, C * 0.28), (cx + (x1 - x0) * 0.22, C * 0.16), (cx + (x1 - x0) * 0.36, -68.0 * swp), (x1 + ext, -118.0 * swp), sv * 0.88, sh * 0.84, steps=14, w_start=0.80, w_end=1.0),
        )

    def _R(x0, x1):
        leg_x0 = x0 + (x1 - x0) * 0.46
        return v_join(
            _P(x0, x1),
            v_cubic_ribbon((leg_x0, C * 0.46), (x1 - (x1 - x0) * 0.22, C * 0.40), (x1 - (x1 - x0) * 0.12, C * 0.14), (x1 + 6.0 * swp, 0), sv * 0.96, sh * 0.92, steps=14, w_start=0.92, w_end=1.0),
        )

    def _S(x0, x1): return s_curve(x0, x1, 0, C, sv, sh, 18.0)
    def _T(x0, x1):
        cx = (x0 + x1) * 0.5
        return v_join(v_rect(x0, C - sh, x1, C), v_stem(cx - sv * 0.5, 0, cx + sv * 0.5, C, fl, False, True))

    def _U(x0, x1):
        cx = (x0 + x1) * 0.5
        rx = max(sv + 4.0, (x1 - x0) * 0.5)
        cup_h = C * 0.36 + OVERSHOOT
        return v_join(
            v_stem(x0, C * 0.35, x0 + sv, C, fl, True, False),
            v_stem(x1 - sv, C * 0.35, x1, C, fl, True, False),
            v_arc_ribbon(cx, C * 0.36, rx, cup_h, sv, sh, k, 180.0, 360.0, steps=16),
        )

    def _V(x0, x1):
        cx = (x0 + x1) * 0.5
        apex = sv * 0.48
        return v_join(v_diagonal_bar(x0, C, cx - apex * 0.28, 0, sv, cap_flat_y=True), v_diagonal_bar(x1, C, cx + apex * 0.28, 0, sv, cap_flat_y=True))

    def _W(x0, x1):
        w = x1 - x0
        s = sv * (0.76 if is_mono else 0.82)
        return v_join(
            v_diagonal_bar(x0, C, x0 + w * 0.24, 0, s, cap_flat_y=True),
            v_diagonal_bar(x0 + w * 0.24, 0, x0 + w * 0.50, C * 0.82, s * 0.86, cap_flat_y=True),
            v_diagonal_bar(x0 + w * 0.50, C * 0.82, x0 + w * 0.76, 0, s * 0.86, cap_flat_y=True),
            v_diagonal_bar(x0 + w * 0.76, 0, x1, C, s, cap_flat_y=True),
        )

    def _X(x0, x1): return v_join(v_diagonal_bar(x0, C, x1, 0, sv * 0.96, cap_flat_y=True), v_diagonal_bar(x1, C, x0, 0, sv * 0.96, cap_flat_y=True))
    def _Y(x0, x1):
        cx = (x0 + x1) * 0.5
        my = C * 0.44
        return v_join(v_diagonal_bar(x0, C, cx, my, sv * 0.95, cap_flat_y=True), v_diagonal_bar(x1, C, cx, my, sv * 0.95, cap_flat_y=True), v_stem(cx - sv * 0.5, 0, cx + sv * 0.5, my + 24, fl, False, True))
    def _Z(x0, x1): return v_join(v_rect(x0, C - sh, x1, C), v_rect(x0, 0, x1, sh), v_diagonal_bar(x1, C - sh * 0.4, x0, sh * 0.4, sv * 0.96, cap_flat_y=True))

    for ch, fn in [("A", _A), ("B", _B), ("C", _C), ("D", _D), ("E", _E), ("F", _F), ("G", _G), ("H", _H), ("I", _I), ("J", _J), ("K", _K), ("L", _L), ("M", _M), ("N", _N), ("O", _O), ("P", _P), ("Q", _Q), ("R", _R), ("S", _S), ("T", _T), ("U", _U), ("V", _V), ("W", _W), ("X", _X), ("Y", _Y), ("Z", _Z)]:
        x0, x1, _ = box(ch)
        put_ascii(ch, ch, fn(x0, x1))

    # === 2. LOWERCASE a-z ===
    def _a(x0, x1):
        if is_it:
            return v_join(v_ring(x0, -OVERSHOOT, x1 - sv * 0.08, X + OVERSHOOT, sv * 0.94, sh * 0.92, k=k), v_stem(x1 - sv, sh * 1.1, x1, X, fl * 0.6, True, False), exit_hook(x1, 0, sv, sh, 46.0))
        return v_join(
            v_stem(x1 - sv, 22, x1, X * 0.66, fl * 0.6, False, False),
            v_cubic_ribbon((x1 - sv * 0.5, 36), (x1 - sv * 0.44, 0), (x1 + 8 * swp, 0), (x1 + 16 * swp, 10), sv * 0.82, sh * 0.80, steps=8, w_start=0.96, w_end=0.78),
            v_cubic_ribbon((x0 + sv * 0.46, X * 0.72), (x0 + sv * 0.70, X + OVERSHOOT * 0.68), (x1 - sv * 0.45, X + OVERSHOOT * 0.82), (x1 - sv * 0.50, X * 0.62), sv, sh, steps=14, w_start=0.82, w_end=1.0),
            v_ring(x0, -OVERSHOOT, x1 - sv * 0.14, X * 0.59, sv * 0.92, sh * 0.90, k=k),
        )

    def _b(x0, x1): return v_join(v_stem(x0, 0, x0 + sv, C, fl), v_ring(x0 + sv * 0.14, -OVERSHOOT, x1, X + OVERSHOOT, sv * 0.95, sh * 0.94, k=k))
    def _c(x0, x1): return open_c(x0, x1, 0, X, sv * 0.96, sh * 0.95, 44.0)

    def _d(x0, x1):
        parts = [v_stem(x1 - sv, sh * 1.1 if is_it else 0, x1, C, fl, True, not is_it), v_ring(x0, -OVERSHOOT, x1 - sv * 0.14, X + OVERSHOOT, sv * 0.95, sh * 0.94, k=k)]
        if is_it:
            parts.append(exit_hook(x1, 0, sv, sh, 44.0))
        return v_join(*parts)

    def _e(x0, x1):
        cx, cy = (x0 + x1) * 0.5, X * 0.50
        rx, ry = max(sv + 4.0, (x1 - x0) * 0.5), X * 0.50 + OVERSHOOT
        return v_join(
            v_arc_ribbon(cx, cy, rx, ry, sv * 0.94, sh * 0.92, k, 2.0, 326.0, steps=24),
            v_rect(x0 + sv * 0.35, cy - sh * 0.46, x1 - sv * 0.08, cy + sh * 0.46),
        )

    def _f(x0, x1):
        cx = x0 + (x1 - x0) * (0.42 if is_mono else 0.48)
        if is_it:
            return v_join(
                v_stem(cx - sv * 0.48, D * 0.42, cx + sv * 0.48, C - 95, fl * 0.5, False, False),
                v_cubic_ribbon((cx, C - 110), (cx, C + OVERSHOOT - sh * 0.34), (x1 - 8, C + OVERSHOOT - sh * 0.34), (x1 + 24 * swp, C - sh * 0.58), sv * 0.92, sh * 0.90, steps=12),
                v_cubic_ribbon((cx, D * 0.46), (cx, D - 10), (x0 - 34 * swp, D - 10), (x0 - 48 * swp, D * 0.46), sv * 0.90, sh * 0.86, steps=12, w_start=0.95, w_end=0.72),
                v_rect(x0 - 10, X - sh * 0.92, x1 + 16, X),
            )
        return v_join(
            v_stem(cx - sv * 0.5, 0, cx + sv * 0.5, C - 95, fl * 0.8, False, True),
            v_cubic_ribbon((cx, C - 115), (cx, C + OVERSHOOT - sh * 0.34), (x1 - 12, C + OVERSHOOT - sh * 0.34), (x1 + (20 * swp if not is_mono else 0), C - sh * 0.52), sv * 0.94, sh * 0.92, steps=12),
            v_rect(x0, X - sh * 0.94, x1 + (0 if is_mono else 12), X),
        )

    def _g(x0, x1):
        if not is_mono and not is_it:
            sv_g, sh_g = sv * 0.84, sh * 0.78
            w = x1 - x0
            tx0, tx1 = x0 + w * 0.08, x1 - w * 0.08
            return v_join(
                v_ring(tx0, X * 0.42, tx1, X + OVERSHOOT * 0.75, sv_g * 0.94, sh_g * 0.92, k=k),
                v_poly([(tx1 - sv_g * 0.50, X - sh_g * 0.65), (x1 + 14, X + 10), (x1 + 8, X + sh_g * 0.68), (tx1 - sv_g * 0.82, X - sh_g * 0.05)]),
                v_cubic_ribbon((tx0 + w * 0.24, X * 0.48), (x0 + w * 0.04, X * 0.30), (x0 + w * 0.08, X * 0.14), (x0 + w * 0.34, X * 0.14), sv_g * 0.86, sh_g * 0.84, steps=12),
                v_ring(x0 - 4, D * 0.92, x1 + 4, X * 0.20, sv_g * 0.94, sh_g * 0.90, k=k),
            )
        cx = (x0 + x1) * 0.5
        return v_join(
            v_ring(x0, -OVERSHOOT * 0.3, x1 - sv * 0.08, X + OVERSHOOT, sv * 0.94, sh * 0.92, k=k),
            v_stem(x1 - sv, D * 0.36, x1, X, fl * 0.5, False, False),
            v_cubic_ribbon((x1 - sv * 0.50, D * 0.38), (x1 - sv * 0.48, D - 8.0), (cx - (x1 - x0) * 0.24, D - 10.0), (x0 + sv * 0.30, D * 0.28), sv * 0.94, sh * 0.92, steps=12, w_start=1.0, w_end=0.80),
        )

    def _h(x0, x1): return v_join(v_stem(x0, 0, x0 + sv, C, fl), n_arch(x0, x1, 0, X, sv, sh, exit_hook=is_it))

    def _i(x0, x1):
        cx = (x0 + x1) * 0.5
        d = dot(cx, C * 0.90, dot_sz_base())
        stem = v_stem(cx - sv * 0.5, sh * 0.9 if is_it else 0, cx + sv * 0.5, X, fl * 0.8, True, not is_it)
        if is_mono:
            top = v_rect(cx - (x1 - x0) * 0.30, X - sh, cx + sv * 0.5, X)
            if is_it:
                return v_join(stem, top, exit_hook(cx + sv * 0.5, 0, sv, sh, 48.0), d)
            return v_join(stem, top, v_rect(cx - (x1 - x0) * 0.34, 0, cx + (x1 - x0) * 0.34, sh), d)
        if is_it:
            return v_join(stem, exit_hook(cx + sv * 0.5, 0, sv, sh, 42.0), d)
        return v_join(stem, d)

    def _j(x0, x1):
        cx = (x0 + x1) * 0.5 + (28 if is_mono else 12)
        parts = [v_stem(cx - sv * 0.5, D * 0.30, cx + sv * 0.5, X, fl * 0.6, True, False), v_cubic_ribbon((cx, D * 0.34), (cx, D), (x0 + sv * 0.25, D), (x0 - 8, D * 0.80), sv, sh, steps=12), dot(cx, C * 0.90, dot_sz_base())]
        if is_mono:
            parts.append(v_rect(x0 + 36, X - sh, cx + sv * 0.5, X))
        return v_join(*parts)

    def _k(x0, x1):
        jy = X * 0.40
        jx = x0 + sv * 0.56
        return v_join(v_stem(x0, 0, x0 + sv, C, fl), v_diagonal_bar(jx, jy - 8, x1, X, sv * 0.88, cap_flat_y=True), v_diagonal_bar(jx + (x1 - jx) * 0.24, jy + (X - jy) * 0.24, x1 + 4, 0, sv * 0.94, cap_flat_y=True))

    def _l(x0, x1):
        cx = (x0 + x1) * 0.5
        if is_mono:
            return v_join(
                v_stem(cx - sv * 0.5, sh * 0.8, cx + sv * 0.5, C, fl * 0.6, True, False),
                v_poly([(x0 + 36, C - sh * 1.15), (cx + sv * 0.5, C), (cx + sv * 0.5, C - sh * 0.92), (x0 + 36, C - sh * 1.80)]),
                exit_hook(cx + sv * 0.5, 0, sv, sh, reach=min(max(x1 - cx - 26, 36.0), 58.0), lift=0.38),
            )
        return v_join(v_stem(cx - sv * 0.5, sh * 0.9, cx + sv * 0.5, C, fl * 0.8, True, False), exit_hook(cx + sv * 0.5, 0, sv, sh, reach=42.0 if is_it else 30.0, lift=0.34))

    def _m(x0, x1):
        mid = (x0 + x1) * 0.5
        s = sv * (0.76 if is_mono else 0.88)
        shm = sh * (0.86 if is_mono else 0.92)
        return v_join(n_arch(x0, mid + s * 0.5, 0, X, s, shm, False), n_arch(mid - s * 0.5, x1, 0, X, s, shm, is_it))

    def _n(x0, x1): return n_arch(x0, x1, 0, X, sv, sh, is_it)
    def _o(x0, x1): return v_ring(x0, -OVERSHOOT, x1, X + OVERSHOOT, sv * 0.96, sh * 0.94, k=k)
    def _p(x0, x1): return v_join(v_stem(x0, D, x0 + sv, X, fl * 0.8), v_ring(x0 + sv * 0.14, -OVERSHOOT, x1, X + OVERSHOOT, sv * 0.95, sh * 0.94, k=k))
    def _q(x0, x1): return v_join(v_stem(x1 - sv, D, x1, X, fl * 0.8), v_ring(x0, -OVERSHOOT, x1 - sv * 0.14, X + OVERSHOOT, sv * 0.95, sh * 0.94, k=k))

    def _r(x0, x1):
        span_w = max(x1 - x0, sv * 2.2)
        arch_h = X * 0.42
        cy = X + OVERSHOOT - arch_h
        return v_join(
            v_stem(x0, 0, x0 + sv, X, fl * 0.8),
            v_arc_ribbon(x0 + span_w * 0.62, cy, span_w * 0.54, arch_h, sv * 0.95, sh * 0.94, k, 165.0, 26.0, steps=12),
        )

    def _s(x0, x1): return s_curve(x0, x1, 0, X, sv * 0.95, sh * 0.92, 14.0)

    def _t(x0, x1):
        cx = x0 + (x1 - x0) * 0.45
        return v_join(
            v_poly([(cx - sv * 0.5, sh * 0.8), (cx + sv * 0.5, sh * 0.8), (cx + sv * 0.5, C * 0.95), (cx - sv * 0.5, C * 0.87)]),
            v_rect(x0, X - sh * 0.94, x1, X),
            exit_hook(cx + sv * 0.5, 0, sv * 0.95, sh * 0.92, reach=min(max(x1 - cx - 22, 34.0), 64.0), lift=0.38),
        )

    def _u(x0, x1):
        base = v_transform(n_arch(x0, x1, 0, X, sv, sh, False), sx=-1.0, sy=-1.0, cx=(x0 + x1) * 0.5, cy=X * 0.5)
        if is_it:
            return v_join(base, exit_hook(x1, 0, sv, sh, 44.0))
        return base

    def _v(x0, x1):
        cx = (x0 + x1) * 0.5
        apex = sv * 0.44
        return v_join(v_diagonal_bar(x0, X, cx - apex * 0.28, 0, sv * 0.94, cap_flat_y=True), v_diagonal_bar(x1, X, cx + apex * 0.28, 0, sv * 0.94, cap_flat_y=True))

    def _w(x0, x1):
        w = x1 - x0
        s = sv * (0.74 if is_mono else 0.82)
        return v_join(
            v_diagonal_bar(x0, X, x0 + w * 0.24, 0, s, cap_flat_y=True),
            v_diagonal_bar(x0 + w * 0.24, 0, x0 + w * 0.50, X * 0.80, s * 0.86, cap_flat_y=True),
            v_diagonal_bar(x0 + w * 0.50, X * 0.80, x0 + w * 0.76, 0, s * 0.86, cap_flat_y=True),
            v_diagonal_bar(x0 + w * 0.76, 0, x1, X, s, cap_flat_y=True),
        )

    def _x(x0, x1): return v_join(v_diagonal_bar(x0, X, x1, 0, sv * 0.94, cap_flat_y=True), v_diagonal_bar(x1, X, x0, 0, sv * 0.94, cap_flat_y=True))

    def _y(x0, x1):
        cx = (x0 + x1) * 0.5
        return v_join(
            v_diagonal_bar(x0, X, cx - sv * 0.14, 0, sv * 0.92, cap_flat_y=True),
            v_diagonal_bar(x1, X, cx + sv * 0.08, -22, sv * 0.92, cap_flat_y=True),
            v_cubic_ribbon((cx + sv * 0.06, -12), (cx - 28 * swp, D * 0.72), (x0 + 52, D - 10), (x0 - 8 * swp, D * 0.82), sv * 0.92, sh * 0.86, steps=12, w_start=0.95, w_end=0.76),
        )

    def _z(x0, x1): return v_join(v_rect(x0, X - sh * 0.96, x1, X), v_rect(x0, 0, x1, sh * 0.96), v_diagonal_bar(x1, X - sh * 0.4, x0, sh * 0.4, sv * 0.94, cap_flat_y=True))

    for ch, fn in [("a", _a), ("b", _b), ("c", _c), ("d", _d), ("e", _e), ("f", _f), ("g", _g), ("h", _h), ("i", _i), ("j", _j), ("k", _k), ("l", _l), ("m", _m), ("n", _n), ("o", _o), ("p", _p), ("q", _q), ("r", _r), ("s", _s), ("t", _t), ("u", _u), ("v", _v), ("w", _w), ("x", _x), ("y", _y), ("z", _z)]:
        x0, x1, _ = box(ch)
        put_ascii(ch, ch, fn(x0, x1))

    # === 3. DIGITS 0-9 ===
    def _0(x0, x1):
        ds = max(sh * 1.12, 68.0)
        return v_join(v_ring(x0, -OVERSHOOT, x1, C + OVERSHOOT, sv, sh, k=min(0.80, k + 0.03)), dot((x0 + x1) * 0.5, C * 0.5, ds))

    def _0_slash(x0, x1):
        return v_join(v_ring(x0, -OVERSHOOT, x1, C + OVERSHOOT, sv, sh, k=min(0.80, k + 0.03)), v_diagonal_bar(x0 + sv * 0.48, sh * 0.65, x1 - sv * 0.48, C - sh * 0.65, sh * 0.72))

    def _1(x0, x1):
        cx = (x0 + x1) * 0.5 + 16
        return v_join(v_stem(cx - sv * 0.5, 0, cx + sv * 0.5, C, fl, False, False), v_rect(x0 + 30, 0, x1 - 24, sh), v_poly([(x0 + 36, C * 0.72), (cx + sv * 0.08, C), (cx + sv * 0.08, C - sh * 1.15), (x0 + 36, C * 0.72 - sh * 1.05)]))

    def _2(x0, x1):
        cx, cy = (x0 + x1) * 0.5, C * 0.70
        rx, ry = max(sv + 4.0, (x1 - x0) * 0.5), C * 0.30 + OVERSHOOT
        return v_join(v_arc_ribbon(cx, cy, rx, ry, sv * 0.95, sh * 0.92, k, 168.0, -14.0, steps=16), v_diagonal_bar(x1 - sv * 0.44, C * 0.66, x0 + sv * 0.48, sh * 0.35, sv * 0.92, cap_flat_y=True), v_rect(x0, 0, x1, sh))

    def _3(x0, x1):
        ym = C * 0.52
        cx = (x0 + x1) * 0.5
        return v_join(
            v_arc_ribbon(cx, (ym + C) * 0.5, max(sv + 4.0, (x1 - x0) * 0.47), (C - ym) * 0.5 + OVERSHOOT * 0.6, sv * 0.92, sh * 0.90, k, 148.0, -88.0, steps=16),
            v_arc_ribbon(cx, ym * 0.5, max(sv + 4.0, (x1 - x0) * 0.50), ym * 0.5 + OVERSHOOT * 0.6, sv * 0.96, sh * 0.94, k, 88.0, -146.0, steps=16),
            v_rect((x0 + x1) * 0.38, ym - sh * 0.44, (x0 + x1) * 0.68, ym + sh * 0.44),
        )

    def _4(x0, x1):
        bar_y = C * 0.25
        vx = x1 - (x1 - x0) * 0.28
        return v_join(v_stem(vx - sv * 0.5, 0, vx + sv * 0.5, C, fl, False, True), v_rect(x0, bar_y, x1, bar_y + sh), v_diagonal_bar(vx - sv * 0.2, C, x0 + sv * 0.38, bar_y + sh * 0.4, sv * 0.94, cap_flat_y=True))

    def _5(x0, x1):
        ym = C * 0.56
        cx = (x0 + x1) * 0.5
        return v_join(
            v_rect(x0 + 22, C - sh, x1 - 14, C),
            v_rect(x0 + 22, ym - sh * 0.5, x0 + 22 + sv * 0.94, C),
            v_arc_ribbon(cx, ym * 0.5, max(sv + 4.0, (x1 - x0) * 0.50), ym * 0.5 + OVERSHOOT * 0.7, sv * 0.96, sh * 0.94, k, 128.0, -146.0, steps=18),
        )

    def _6(x0, x1):
        return v_join(
            v_ring(x0, -OVERSHOOT, x1, C * 0.56 + OVERSHOOT, sv * 0.96, sh * 0.94, k=k),
            v_cubic_ribbon((x0 + sv * 0.46, C * 0.30), (x0 + sv * 0.44, C * 0.74), (x0 + (x1 - x0) * 0.50, C + OVERSHOOT - sh * 0.40), (x1 - sv * 0.36, C * 0.84), sv * 0.94, sh * 0.90, steps=14, w_start=0.98, w_end=0.80),
        )

    def _7(x0, x1):
        return v_join(
            v_rect(x0, C - sh, x1, C),
            v_cubic_ribbon((x1 - sv * 0.42, C - sh * 0.45), (x1 - sv * 0.55, C * 0.58), (x0 + (x1 - x0) * 0.38, C * 0.38), (x0 + (x1 - x0) * 0.32, 0), sv * 0.96, sh * 0.92, steps=14),
        )

    def _8(x0, x1):
        ym = C * 0.54
        return v_join(v_ring(x0 + 18, ym - sh * 0.48, x1 - 18, C + OVERSHOOT, sv * 0.92, sh * 0.90, k=k), v_ring(x0, -OVERSHOOT, x1, ym + sh * 0.48, sv * 0.96, sh * 0.94, k=k))

    def _9(x0, x1):
        return v_transform(_6(x0, x1), sx=-1.0, sy=-1.0, cx=(x0 + x1) * 0.5, cy=C * 0.5)

    for name, ch, fn in [("zero", "0", _0), ("zero.slash", "0", _0_slash), ("one", "1", _1), ("two", "2", _2), ("three", "3", _3), ("four", "4", _4), ("five", "5", _5), ("six", "6", _6), ("seven", "7", _7), ("eight", "8", _8), ("nine", "9", _9)]:
        x0, x1, adv = box(ch)
        if name == "zero.slash":
            glyphs[name] = (italic_wrap(fn(x0, x1), adv), adv)
        else:
            put_ascii(name, ch, fn(x0, x1))

    # === 4. PUNCTUATION & OPERATORS ===
    dsz = dot_sz_base()
    def _cx(x0, x1): return (x0 + x1) * 0.5

    punct_defs = [
        ("period", ".", lambda x0, x1: dot(_cx(x0, x1), dsz * 0.54, dsz), True),
        ("comma", ",", lambda x0, x1: comma_tail(_cx(x0, x1), dsz * 1.05, dsz), True),
        ("colon", ":", lambda x0, x1: v_join(dot(_cx(x0, x1), dsz * 0.54, dsz), dot(_cx(x0, x1), X - dsz * 0.52, dsz)), True),
        ("semicolon", ";", lambda x0, x1: v_join(comma_tail(_cx(x0, x1), dsz * 1.05, dsz), dot(_cx(x0, x1), X - dsz * 0.52, dsz)), True),
        ("exclam", "!", lambda x0, x1: v_join(v_poly([(_cx(x0, x1) - sv * 0.56, C), (_cx(x0, x1) + sv * 0.56, C), (_cx(x0, x1) + sv * 0.34, C * 0.28), (_cx(x0, x1) - sv * 0.34, C * 0.28)]), dot(_cx(x0, x1), dsz * 0.54, dsz)), True),
        ("question", "?", lambda x0, x1: v_join(v_cubic_ribbon((x0 + 26, C * 0.74), (x0 + 26, C + OVERSHOOT - sh * 0.42), (x1 - 22, C + OVERSHOOT - sh * 0.42), (x1 - 26, C * 0.72), sv * 0.94, sh * 0.92, steps=12), v_cubic_ribbon((x1 - 26, C * 0.72), (x1 - 26, C * 0.48), (_cx(x0, x1), C * 0.46), (_cx(x0, x1), C * 0.28), sv * 0.94, sh * 0.92, steps=12), dot(_cx(x0, x1), dsz * 0.54, dsz)), True),
        ("hyphen", "-", lambda x0, x1: v_rect(x0 + 18, C * 0.40 - sh * 0.48, x1 - 18, C * 0.40 + sh * 0.48), False),
        ("underscore", "_", lambda x0, x1: v_rect(x0 - 22, -138, x1 + 22, -138 + sh * 0.92), False),
        ("plus", "+", lambda x0, x1: v_join(v_rect(x0, C * 0.42 - sh * 0.48, x1, C * 0.42 + sh * 0.48), v_rect(_cx(x0, x1) - sv * 0.48, C * 0.42 - (x1 - x0) * 0.5, _cx(x0, x1) + sv * 0.48, C * 0.42 + (x1 - x0) * 0.5)), False),
        ("equal", "=", lambda x0, x1: v_join(v_rect(x0, C * 0.52 - sh * 0.46, x1, C * 0.52 + sh * 0.46), v_rect(x0, C * 0.32 - sh * 0.46, x1, C * 0.32 + sh * 0.46)), False),
        ("less", "<", lambda x0, x1: v_polyline([(x1 - 12, C * 0.72), (x0 + 12, C * 0.42), (x1 - 12, C * 0.12)], sh * 0.98), False),
        ("greater", ">", lambda x0, x1: v_polyline([(x0 + 12, C * 0.72), (x1 - 12, C * 0.42), (x0 + 12, C * 0.12)], sh * 0.98), False),
        ("slash", "/", lambda x0, x1: v_diagonal_bar(x0, -85, x1, C + 55, sv * 0.88, cap_flat_y=True), False),
        ("backslash", "\\", lambda x0, x1: v_diagonal_bar(x0, C + 55, x1, -85, sv * 0.88, cap_flat_y=True), False),
        ("bar", "|", lambda x0, x1: v_rect(_cx(x0, x1) - sv * 0.42, -165, _cx(x0, x1) + sv * 0.42, C + 125), False),
        ("parenleft", "(", lambda x0, x1: v_cubic_ribbon((_cx(x0, x1) + 75, C + 92), (_cx(x0, x1) - 65, C * 0.65), (_cx(x0, x1) - 65, C * 0.12), (_cx(x0, x1) + 75, -138), sv * 0.90, sh * 0.84, steps=16), True),
        ("parenright", ")", lambda x0, x1: v_cubic_ribbon((_cx(x0, x1) - 75, C + 92), (_cx(x0, x1) + 65, C * 0.65), (_cx(x0, x1) + 65, C * 0.12), (_cx(x0, x1) - 75, -138), sv * 0.90, sh * 0.84, steps=16), True),
        ("bracketleft", "[", lambda x0, x1: v_join(v_rect(_cx(x0, x1) - 60, -132, _cx(x0, x1) - 60 + sv * 0.88, C + 92), v_rect(_cx(x0, x1) - 60, C + 92 - sh * 0.88, _cx(x0, x1) + 85, C + 92), v_rect(_cx(x0, x1) - 60, -132, _cx(x0, x1) + 85, -132 + sh * 0.88)), True),
        ("bracketright", "]", lambda x0, x1: v_join(v_rect(_cx(x0, x1) + 60 - sv * 0.88, -132, _cx(x0, x1) + 60, C + 92), v_rect(_cx(x0, x1) - 85, C + 92 - sh * 0.88, _cx(x0, x1) + 60, C + 92), v_rect(_cx(x0, x1) - 85, -132, _cx(x0, x1) + 60, -132 + sh * 0.88)), True),
        ("braceleft", "{", lambda x0, x1: v_join(v_cubic_ribbon((_cx(x0, x1) + 84, C + 92), (_cx(x0, x1) - 24, C + 92), (_cx(x0, x1) + 8, C * 0.56), (_cx(x0, x1) - 88, C * 0.42), sv * 0.86, sh * 0.80, steps=12), v_cubic_ribbon((_cx(x0, x1) - 88, C * 0.42), (_cx(x0, x1) + 8, C * 0.28), (_cx(x0, x1) - 24, -132), (_cx(x0, x1) + 84, -132), sv * 0.86, sh * 0.80, steps=12)), True),
        ("braceright", "}", lambda x0, x1: v_join(v_cubic_ribbon((_cx(x0, x1) - 84, C + 92), (_cx(x0, x1) + 24, C + 92), (_cx(x0, x1) - 8, C * 0.56), (_cx(x0, x1) + 88, C * 0.42), sv * 0.86, sh * 0.80, steps=12), v_cubic_ribbon((_cx(x0, x1) + 88, C * 0.42), (_cx(x0, x1) - 8, C * 0.28), (_cx(x0, x1) + 24, -132), (_cx(x0, x1) - 84, -132), sv * 0.86, sh * 0.80, steps=12)), True),
        ("quotesingle", "'", lambda x0, x1: v_poly([(_cx(x0, x1) - sv * 0.44, C + 32), (_cx(x0, x1) + sv * 0.44, C + 32), (_cx(x0, x1) + sv * 0.22, C - 208), (_cx(x0, x1) - sv * 0.22, C - 208)]), True),
        ("quotedbl", '"', lambda x0, x1: v_join(v_poly([(_cx(x0, x1) - 70 - sv * 0.34, C + 32), (_cx(x0, x1) - 70 + sv * 0.34, C + 32), (_cx(x0, x1) - 70 + sv * 0.16, C - 208), (_cx(x0, x1) - 70 - sv * 0.16, C - 208)]), v_poly([(_cx(x0, x1) + 70 - sv * 0.34, C + 32), (_cx(x0, x1) + 70 + sv * 0.34, C + 32), (_cx(x0, x1) + 70 + sv * 0.16, C - 208), (_cx(x0, x1) + 70 - sv * 0.16, C - 208)])), True),
        ("grave", "`", lambda x0, x1: v_diagonal_bar(_cx(x0, x1) - 65, C + 45, _cx(x0, x1) + 55, C - 110, sv * 0.88, cap_flat_y=True), True),
        ("asciicircum", "^", lambda x0, x1: v_polyline([(x0 + 18, C * 0.56), (_cx(x0, x1), C + 12), (x1 - 18, C * 0.56)], sh * 0.96), False),
        ("asciitilde", "~", lambda x0, x1: v_cubic_ribbon((x0 - 6, C * 0.36), (x0 + (x1 - x0) * 0.28, C * 0.62), (x1 - (x1 - x0) * 0.28, C * 0.22), (x1 + 6, C * 0.48), sv * 0.90, sh * 0.90, steps=14), False),
        ("numbersign", "#", lambda x0, x1: v_join(v_diagonal_bar(x0 + (x1 - x0) * 0.26, 0, x0 + (x1 - x0) * 0.42, C, sv * 0.80, cap_flat_y=True), v_diagonal_bar(x0 + (x1 - x0) * 0.62, 0, x0 + (x1 - x0) * 0.78, C, sv * 0.80, cap_flat_y=True), v_rect(x0 - 6, C * 0.62, x1 + 6, C * 0.62 + sh * 0.80), v_rect(x0 - 6, C * 0.26, x1 + 6, C * 0.26 + sh * 0.80)), True),
        ("dollar", "$", lambda x0, x1: v_join(s_curve(x0, x1, 0, C, sv * 0.94, sh * 0.90, 14.0), v_rect(_cx(x0, x1) - sv * 0.34, -90, _cx(x0, x1) + sv * 0.34, C + 90)), True),
    ]
    for gname, ch, fn, shf in punct_defs:
        x0, x1, _ = box(ch)
        put_ascii(gname, ch, fn(x0, x1), shear=shf)

    # *, %, &, @
    x0, x1, _ = box("*")
    scx, scy = _cx(x0, x1), C * 0.78
    r_out = 138.0 if not is_mono else 148.0
    hwr = max(sh * 0.46, 22.0)
    star_parts: Shape = []
    for ang in (90, 150, 210, 270, 330, 30):
        rd = math.radians(ang)
        ux, uy = math.cos(rd), math.sin(rd)
        nx, ny = -uy, ux
        star_parts.extend(v_poly([(scx + nx * hwr * 0.65, scy + ny * hwr * 0.65), (scx + ux * r_out + nx * hwr * 0.28, scy + uy * r_out + ny * hwr * 0.28), (scx + ux * r_out - nx * hwr * 0.28, scy + uy * r_out - ny * hwr * 0.28), (scx - nx * hwr * 0.65, scy - ny * hwr * 0.65)]))
    put_ascii("asterisk", "*", star_parts, shear=False)

    x0, x1, _ = box("%")
    pr = 104.0 if is_mono else 120.0
    put_ascii("percent", "%", v_join(v_ring(x0, C - pr * 2.1, x0 + pr * 2.0, C, sv * 0.72, sh * 0.70, k=k), v_ring(x1 - pr * 2.0, 0, x1, pr * 2.1, sv * 0.72, sh * 0.70, k=k), v_diagonal_bar(x0 + 18, 0, x1 - 18, C, sv * 0.80, cap_flat_y=True)))

    x0, x1, _ = box("&")
    w_a = x1 - x0
    put_ascii("ampersand", "&", v_join(
        v_ring(x0 + w_a * 0.14, C * 0.48, x0 + w_a * 0.68, C + OVERSHOOT, sv * 0.82, sh * 0.78, k=k),
        v_arc_ribbon(x0 + w_a * 0.38, C * 0.26, w_a * 0.38, C * 0.28 + OVERSHOOT * 0.4, sv * 0.88, sh * 0.84, k, 42.0, 326.0, steps=18),
        v_diagonal_bar(x0 + w_a * 0.24, C * 0.58, x1 + 2, 0, sv * 0.86, cap_flat_y=True),
        v_diagonal_bar(x0 + w_a * 0.56, C * 0.04, x1 - 4, C * 0.42, sv * 0.78, cap_flat_y=True),
    ))

    x0, x1, _ = box("@")
    ix0, ix1 = x0 + (x1 - x0) * 0.25, x1 - (x1 - x0) * 0.25
    put_ascii("at", "@", v_join(
        v_arc_ribbon(_cx(x0, x1), C * 0.48, (x1 - x0) * 0.5, C * 0.52, sv * 0.74, sh * 0.70, k, 0.0, 315.0, steps=24),
        v_ring(ix0, C * 0.20, ix1, C * 0.74, sv * 0.70, sh * 0.68, k=k),
        v_rect(ix1 - sv * 0.70, C * 0.18, ix1, C * 0.74),
        v_cubic_ribbon((ix1 - sv * 0.35, C * 0.22), (ix1 + 10, C * 0.10), (x1 - sv * 0.36, C * 0.16), (x1 - sv * 0.36, C * 0.44), sv * 0.70, sh * 0.68, steps=10),
    ))

    # === 5. EXTENDED LATIN, DIACRITICS & PUNCTUATION ===
    ip, ia = glyphs["i"]
    di_adv = ia
    dx0, dx1, _ = box("i")
    dcx = (dx0 + dx1) * 0.5
    di_shape = italic_wrap(v_stem(dcx - sv * 0.5, sh * 0.9 if is_it else 0, dcx + sv * 0.5, X, fl * 0.8, True, not is_it), di_adv)
    if is_mono:
        di_parts = [v_stem(dcx - sv * 0.5, sh * 0.9 if is_it else 0, dcx + sv * 0.5, X, fl * 0.8, True, not is_it), v_rect(dcx - (dx1 - dx0) * 0.30, X - sh, dcx + sv * 0.5, X)]
        di_parts.append(exit_hook(dcx + sv * 0.5, 0, sv, sh, 48.0) if is_it else v_rect(dcx - (dx1 - dx0) * 0.34, 0, dcx + (dx1 - dx0) * 0.34, sh))
        di_shape = italic_wrap(v_join(*di_parts), di_adv)
    elif is_it:
        di_shape = italic_wrap(v_join(v_stem(dcx - sv * 0.5, sh * 0.9, dcx + sv * 0.5, X, fl * 0.8, True, False), exit_hook(dcx + sv * 0.5, 0, sv, sh, 42.0)), di_adv)
    put_char("ı", "dotlessi", di_shape, di_adv)

    for ch, gname, kind in [
        ("\u0300", "gravecomb", "grave"), ("\u0301", "acutecomb", "acute"),
        ("\u0302", "circumflexcomb", "circumflex"), ("\u0303", "tildecomb", "tilde"),
        ("\u0304", "macroncomb", "macron"), ("\u0306", "brevecomb", "breve"),
        ("\u0307", "dotabovecomb", "dotabove"), ("\u0308", "dieresiscomb", "dieresis"),
        ("\u030A", "ringcomb", "ring"), ("\u030C", "caroncomb", "caron"),
        ("\u0323", "dotbelowcomb", "dotbelow"), ("\u0327", "cedillacomb", "cedilla"),
    ]:
        put_char(ch, gname, accent_shape(kind, -240.0, X + 76.0), 0)

    PRECOMPOSED_LATIN: list[tuple[str, str, str, str, bool]] = [
        ("À", "Agrave", "A", "grave", True), ("Á", "Aacute", "A", "acute", True),
        ("Â", "Acircumflex", "A", "circumflex", True), ("Ã", "Atilde", "A", "tilde", True),
        ("Ä", "Adieresis", "A", "dieresis", True), ("Å", "Aring", "A", "ring", True),
        ("Ā", "Amacron", "A", "macron", True), ("Ç", "Ccedilla", "C", "cedilla", True),
        ("Ć", "Cacute", "C", "acute", True), ("Č", "Ccaron", "C", "caron", True),
        ("È", "Egrave", "E", "grave", True), ("É", "Eacute", "E", "acute", True),
        ("Ê", "Ecircumflex", "E", "circumflex", True), ("Ë", "Edieresis", "E", "dieresis", True),
        ("Ē", "Emacron", "E", "macron", True), ("Ì", "Igrave", "I", "grave", True),
        ("Í", "Iacute", "I", "acute", True), ("Î", "Icircumflex", "I", "circumflex", True),
        ("Ï", "Idieresis", "I", "dieresis", True), ("Ī", "Imacron", "I", "macron", True),
        ("Ñ", "Ntilde", "N", "tilde", True), ("Ò", "Ograve", "O", "grave", True),
        ("Ó", "Oacute", "O", "acute", True), ("Ô", "Ocircumflex", "O", "circumflex", True),
        ("Õ", "Otilde", "O", "tilde", True), ("Ö", "Odieresis", "O", "dieresis", True),
        ("Ō", "Omacron", "O", "macron", True), ("Ù", "Ugrave", "U", "grave", True),
        ("Ú", "Uacute", "U", "acute", True), ("Û", "Ucircumflex", "U", "circumflex", True),
        ("Ü", "Udieresis", "U", "dieresis", True), ("Ū", "Umacron", "U", "macron", True),
        ("Ý", "Yacute", "Y", "acute", True), ("Ś", "Sacute", "S", "acute", True),
        ("Š", "Scaron", "S", "caron", True), ("Ṣ", "Sdotbelow", "S", "dotbelow", True),
        ("Ṭ", "Tdotbelow", "T", "dotbelow", True), ("Ḍ", "Ddotbelow", "D", "dotbelow", True),
        ("Ṇ", "Ndotbelow", "N", "dotbelow", True), ("Ḥ", "Hdotbelow", "H", "dotbelow", True),
        ("Ž", "Zcaron", "Z", "caron", True),
        ("à", "agrave", "a", "grave", False), ("á", "aacute", "a", "acute", False),
        ("â", "acircumflex", "a", "circumflex", False), ("ã", "atilde", "a", "tilde", False),
        ("ä", "adieresis", "a", "dieresis", False), ("å", "aring", "a", "ring", False),
        ("ā", "amacron", "a", "macron", False), ("ç", "ccedilla", "c", "cedilla", False),
        ("ć", "cacute", "c", "acute", False), ("č", "ccaron", "c", "caron", False),
        ("è", "egrave", "e", "grave", False), ("é", "eacute", "e", "acute", False),
        ("ê", "ecircumflex", "e", "circumflex", False), ("ë", "edieresis", "e", "dieresis", False),
        ("ē", "emacron", "e", "macron", False), ("ì", "igrave", "dotlessi", "grave", False),
        ("í", "iacute", "dotlessi", "acute", False), ("î", "icircumflex", "dotlessi", "circumflex", False),
        ("ï", "idieresis", "dotlessi", "dieresis", False), ("ī", "imacron", "dotlessi", "macron", False),
        ("ñ", "ntilde", "n", "tilde", False), ("ò", "ograve", "o", "grave", False),
        ("ó", "oacute", "o", "acute", False), ("ô", "ocircumflex", "o", "circumflex", False),
        ("õ", "otilde", "o", "tilde", False), ("ö", "odieresis", "o", "dieresis", False),
        ("ō", "omacron", "o", "macron", False), ("ù", "ugrave", "u", "grave", False),
        ("ú", "uacute", "u", "acute", False), ("û", "ucircumflex", "u", "circumflex", False),
        ("ü", "udieresis", "u", "dieresis", False), ("ū", "umacron", "u", "macron", False),
        ("ý", "yacute", "y", "acute", False), ("ÿ", "ydieresis", "y", "dieresis", False),
        ("ś", "sacute", "s", "acute", False), ("š", "scaron", "s", "caron", False),
        ("ṣ", "sdotbelow", "s", "dotbelow", False), ("ṭ", "tdotbelow", "t", "dotbelow", False),
        ("ḍ", "ddotbelow", "d", "dotbelow", False), ("ṇ", "ndotbelow", "n", "dotbelow", False),
        ("ṛ", "rdotbelow", "r", "dotbelow", False), ("ḷ", "ldotbelow", "l", "dotbelow", False),
        ("ḥ", "hdotbelow", "h", "dotbelow", False), ("ḫ", "hbrevebelow", "h", "dotbelow", False),
        ("ž", "zcaron", "z", "caron", False),
        ("Ǎ", "Acaron", "A", "caron", True), ("ǎ", "acaron", "a", "caron", False),
        ("Ǐ", "Icaron", "I", "caron", True), ("ǐ", "icaron", "dotlessi", "caron", False),
        ("Ṅ", "Ndotaccent", "N", "dotabove", True), ("ṅ", "ndotaccent", "n", "dotabove", False),
    ]
    for ch, gname, base_name, kind, is_upper in PRECOMPOSED_LATIN:
        bp, badv = glyphs[base_name]
        cx = badv * 0.5
        if kind in ("cedilla", "dotbelow"):
            ym_m = 0.0
            shx = -40.0 * ITALIC_SLOPE if is_it else 0.0
        else:
            ym_m = (C + 68.0) if is_upper else (X + 68.0)
            shx = ((ym_m - X * 0.45) * ITALIC_SLOPE) if is_it else 0.0
        mark = accent_shape(kind, cx + shx, ym_m)
        if is_it and kind not in ("dotbelow", "ring", "dieresis", "dotabove"):
            mark = v_transform(mark, shear_x=ITALIC_SLOPE * 0.65, cx=cx + shx, cy=ym_m + 40)
        put_char(ch, gname, v_join(bp, mark), badv)

    for ch, name, src, bar_fn in [
        ("ø", "oslash", "o", lambda a: v_diagonal_bar(48, -32, a - 48, X + 36, sh * 0.78)),
        ("Ø", "Oslash", "O", lambda a: v_diagonal_bar(52, -38, a - 52, C + 38, sh * 0.80)),
        ("ł", "lslash", "l", lambda a: v_diagonal_bar(a * 0.14, X * 0.48, a * 0.86, X * 0.76, sh * 0.78)),
        ("Ł", "Lslash", "L", lambda a: v_diagonal_bar(a * 0.06, C * 0.36, a * 0.62, C * 0.60, sh * 0.80)),
        ("đ", "dcroat", "d", lambda a: v_rect(a * 0.42, C * 0.76, a - 18, C * 0.76 + sh * 0.80)),
        ("Đ", "Dcroat", "D", lambda a: v_rect(12, C * 0.48, a * 0.56, C * 0.48 + sh * 0.82)),
    ]:
        bp, ba = glyphs[src]
        put_char(ch, name, v_join(bp, bar_fn(ba)), ba)

    # Open-E (ɛ / Ɛ) for Akan/Twi and modifier left half-ring (ʿ) for Arabic transliteration
    ex0, ex1, eadv = box("ɛ")
    ecx = (ex0 + ex1) * 0.5
    erx = max((ex1 - ex0) * 0.48, sv * 1.15)
    put_char("ɛ", "epsilonlatin", v_join(
        v_arc_ribbon(ecx + erx * 0.08, X * 0.74, erx * 0.92, X * 0.28 + OVERSHOOT * 0.5, sv * 0.88, sh * 0.84, k, 52.0, 272.0, steps=14),
        v_arc_ribbon(ecx + erx * 0.08, X * 0.26, erx * 0.96, X * 0.28 + OVERSHOOT * 0.5, sv * 0.90, sh * 0.86, k, 88.0, 312.0, steps=14),
    ), eadv, shear=True)
    Ex0, Ex1, Eadv = box("Ɛ")
    Ecx = (Ex0 + Ex1) * 0.5
    Erx = max((Ex1 - Ex0) * 0.48, sv * 1.2)
    put_char("Ɛ", "Epsilonlatin", v_join(
        v_arc_ribbon(Ecx + Erx * 0.08, C * 0.74, Erx * 0.92, C * 0.28 + OVERSHOOT * 0.5, sv * 0.92, sh * 0.88, k, 52.0, 272.0, steps=14),
        v_arc_ribbon(Ecx + Erx * 0.08, C * 0.26, Erx * 0.96, C * 0.28 + OVERSHOOT * 0.5, sv * 0.94, sh * 0.90, k, 88.0, 312.0, steps=14),
    ), Eadv, shear=True)
    ax_adv = spectral_advance(spec, "ʿ")
    acx = ax_adv * 0.5
    arw = min(ax_adv * 0.34, max(sv * 1.05, 76.0))
    put_char("ʿ", "modleftc", v_arc_ribbon(acx + arw * 0.22, C * 0.80, arw, C * 0.16, sv * 0.76, sh * 0.74, k, 82.0, 278.0, steps=12), ax_adv, shear=True)

    sx0, sx1, sadv = box("ß")
    put_char("ß", "germandbls", v_join(
        v_stem(sx0, 0, sx0 + sv, C - 95, fl * 0.7, False, True),
        v_cubic_ribbon((sx0 + sv * 0.5, C - 110), (sx0 + sv * 0.5, C + OVERSHOOT - sh * 0.38), (sx1 - sv * 0.45, C + OVERSHOOT - sh * 0.38), (sx1 - sv * 0.65, C * 0.56), sv * 0.94, sh * 0.92, steps=12),
        v_cubic_ribbon((sx1 - sv * 0.72, C * 0.56), (sx1 - sv * 0.20, C * 0.50), (sx1 - sv * 0.32, -OVERSHOOT + sh * 0.42), (sx0 + sv * 1.45, sh * 0.60), sv * 0.96, sh * 0.94, steps=12),
    ), sadv, shear=True)

    for ch, gname, lk, rk in [("æ", "ae", "a", "e"), ("Æ", "AE", "A", "E"), ("œ", "oe", "o", "e"), ("Œ", "OE", "O", "E")]:
        adv = spectral_advance(spec, ch)
        lp, la = glyphs[lk]
        rp, ra = glyphs[rk]
        put_char(ch, gname, v_join(v_transform(lp, sx=(adv * 0.56) / max(la, 1), tx=-22), v_transform(rp, sx=(adv * 0.56) / max(ra, 1), tx=adv * 0.43)), adv)

    for ch, name, margin in [("–", "endash", 24.0 if not is_mono else 16.0), ("—", "emdash", 10.0 if not is_mono else 0.0)]:
        a = spectral_advance(spec, ch)
        put_char(ch, name, v_rect(margin, C * 0.40 - sh * 0.46, a - margin, C * 0.40 + sh * 0.46), a)

    ea = spectral_advance(spec, "…")
    eds = max(sv * 1.08, 72.0)
    put_char("…", "ellipsis", v_join(*(dot(ea * f, eds * 0.52, eds) for f in (0.18, 0.50, 0.82))), ea)
    ma = spectral_advance(spec, "·")
    put_char("·", "periodcentered", dot(ma * 0.5, C * 0.42, dsz * 1.04), ma)
    ba = spectral_advance(spec, "•")
    br = max(sv * 1.32, 88.0)
    put_char("•", "bullet", v_superellipse(ba * 0.5, C * 0.42, br, br, k=0.5523), ba)

    def _qsingle(cx: float, open_q: bool) -> Shape:
        qsz = max(sv * 1.12, 74.0)
        if open_q:
            return v_join(dot(cx, C - qsz * 1.25, qsz), v_poly([(cx - qsz * 0.44, C - qsz * 0.92), (cx - qsz * 0.44, C - qsz * 0.20), (cx + qsz * 0.24, C + 52), (cx + qsz * 0.50, C + 32), (cx - qsz * 0.06, C - qsz * 0.52)]))
        return v_join(dot(cx, C - qsz * 0.25, qsz), v_poly([(cx + qsz * 0.44, C - qsz * 0.25), (cx + qsz * 0.44, C - qsz * 0.95), (cx - qsz * 0.24, C - qsz * 1.90), (cx - qsz * 0.50, C - qsz * 1.70), (cx + qsz * 0.06, C - qsz * 0.78)]))

    for ch, name, is_op, dbl in [("‘", "quoteleft", True, False), ("’", "quoteright", False, False), ("“", "quotedblleft", True, True), ("”", "quotedblright", False, True)]:
        a = spectral_advance(spec, ch)
        put_char(ch, name, v_join(_qsingle(a * 0.5 - 74, is_op), _qsingle(a * 0.5 + 74, is_op)) if dbl else _qsingle(a * 0.5, is_op), a)

    for ch, name, left_d in [("«", "guillemotleft", True), ("»", "guillemotright", False)]:
        a = spectral_advance(spec, ch)
        cx = a * 0.5
        dx = 74.0
        parts = []
        for off in (-64.0, 64.0):
            pts = [(cx + off + dx * 0.5, X * 0.80), (cx + off - dx * 0.5, X * 0.46), (cx + off + dx * 0.5, X * 0.12)] if left_d else [(cx + off - dx * 0.5, X * 0.80), (cx + off + dx * 0.5, X * 0.46), (cx + off - dx * 0.5, X * 0.12)]
            parts.append(v_polyline(pts, sh * 0.82))
        put_char(ch, name, v_join(*parts), a)

    sa = spectral_advance(spec, "§")
    sp, s_a = glyphs["s"]
    put_char("§", "section", v_join(v_transform(sp, sx=0.84, sy=0.84, tx=(sa - s_a * 0.84) * 0.5, ty=240), v_transform(sp, sx=0.84, sy=0.84, tx=(sa - s_a * 0.84) * 0.5, ty=-75)), sa)
    pa = spectral_advance(spec, "¶")
    put_char("¶", "paragraph", v_join(v_rect(pa * 0.52, -70, pa * 0.52 + sv * 0.84, C), v_rect(pa * 0.72, -70, pa * 0.72 + sv * 0.84, C), v_rect(pa * 0.34, C - sh * 0.88, pa * 0.84, C), v_ring(pa * 0.16, C * 0.44, pa * 0.58, C, sv * 0.86, sh * 0.86, k=k)), pa)
    da = spectral_advance(spec, "†")
    put_char("†", "dagger", v_join(v_rect(da * 0.5 - sv * 0.44, -90, da * 0.5 + sv * 0.44, C), v_rect(da * 0.16, C * 0.62, da * 0.84, C * 0.62 + sh * 0.88)), da)
    put_char("‡", "daggerdbl", v_join(v_rect(da * 0.5 - sv * 0.44, -90, da * 0.5 + sv * 0.44, C), v_rect(da * 0.16, C * 0.64, da * 0.84, C * 0.64 + sh * 0.86), v_rect(da * 0.16, C * 0.24, da * 0.84, C * 0.24 + sh * 0.86)), da)
    dga = spectral_advance(spec, "°")
    put_char("°", "degree", v_ring(dga * 0.5 - 102, C - 204, dga * 0.5 + 102, C, sv * 0.76, sh * 0.76, k=k), dga)
    pma = spectral_advance(spec, "±")
    put_char("±", "plusminus", v_join(v_rect(48, C * 0.52 - sh * 0.45, pma - 48, C * 0.52 + sh * 0.45), v_rect(pma * 0.5 - sv * 0.45, C * 0.52 - 170, pma * 0.5 + sv * 0.45, C * 0.52 + 170), v_rect(48, C * 0.14 - sh * 0.45, pma - 48, C * 0.14 + sh * 0.45)), pma)
    mua = spectral_advance(spec, "×")
    put_char("×", "multiply", v_join(v_diagonal_bar(mua * 0.5 - 160, C * 0.42 - 160, mua * 0.5 + 160, C * 0.42 + 160, sh * 0.94), v_diagonal_bar(mua * 0.5 - 160, C * 0.42 + 160, mua * 0.5 + 160, C * 0.42 - 160, sh * 0.94)), mua)
    dva = spectral_advance(spec, "÷")
    put_char("÷", "divide", v_join(v_rect(48, C * 0.42 - sh * 0.46, dva - 48, C * 0.42 + sh * 0.46), dot(dva * 0.5, C * 0.42 + 122 + dsz * 0.48, dsz), dot(dva * 0.5, C * 0.42 - 122 - dsz * 0.48, dsz)), dva)
    eua = spectral_advance(spec, "€")
    cp_, ca_ = glyphs["C"]
    put_char("€", "Euro", v_join(v_transform(cp_, tx=(eua - ca_) * 0.5 + 14), v_rect(22, C * 0.56, eua * 0.72, C * 0.56 + sh * 0.80), v_rect(22, C * 0.34, eua * 0.66, C * 0.34 + sh * 0.80)), eua)
    lba = spectral_advance(spec, "£")
    put_char("£", "sterling", v_join(v_cubic_ribbon((lba * 0.78, C * 0.76), (lba * 0.72, C + OVERSHOOT), (lba * 0.26, C + OVERSHOOT), (lba * 0.28, C * 0.62), sv * 0.92, sh * 0.90, steps=12), v_rect(lba * 0.28 - sv * 0.46, 0, lba * 0.28 + sv * 0.46, C * 0.64), v_rect(lba * 0.14, 0, lba * 0.86, sh), v_rect(lba * 0.12, C * 0.44, lba * 0.72, C * 0.44 + sh * 0.85)), lba)
    yna = spectral_advance(spec, "¥")
    yp_, ya_ = glyphs["Y"]
    put_char("¥", "yen", v_join(v_transform(yp_, tx=(yna - ya_) * 0.5), v_rect(yna * 0.18, C * 0.40, yna * 0.82, C * 0.40 + sh * 0.80), v_rect(yna * 0.18, C * 0.20, yna * 0.82, C * 0.20 + sh * 0.80)), yna)
    for ch, name, ik in [("©", "copyright", "C"), ("®", "registered", "R")]:
        a = spectral_advance(spec, ch)
        rad = min(a * 0.44, C * 0.46)
        ip_, ia_ = glyphs[ik]
        put_char(ch, name, v_join(v_ring(a * 0.5 - rad, C * 0.5 - rad, a * 0.5 + rad, C * 0.5 + rad, sv * 0.72, sh * 0.72, k=0.56), v_transform(ip_, sx=0.52, sy=0.52, tx=a * 0.5 - ia_ * 0.26, ty=C * 0.5 - C * 0.26)), a)
    tma = spectral_advance(spec, "™")
    tp_, ta_ = glyphs["T"]
    mp_, _ = glyphs["M"]
    put_char("™", "trademark", v_join(v_transform(tp_, sx=0.44, sy=0.44, tx=34, ty=C * 0.54), v_transform(mp_, sx=0.44, sy=0.44, tx=34 + ta_ * 0.42, ty=C * 0.54)), tma)

    # === 6-8. GREEK, CYRILLIC, MATH/LOGIC, ARROWS, SHAPES, SUPER/SUB, BOX, PUA, .notdef ===
    from var_glyphs_scripts import add_extended_scripts
    ym, sw = add_extended_scripts(
        spec, glyphs, box, put_char, n_arch, open_c, accent_shape, arrow_head, di_shape, di_adv, spectral_advance
    )

    # === 9. MONOSPACE `calt` LIGATURES OR PROPORTIONAL `GPOS` KERNING ===
    fea = ""
    if is_mono:
        W = MONO_ADVANCE
        pad = 48.0
        ah_l = 148.0
        ldsz = max(sv * 1.15, 76.0)
        glyphs["_lig_spacer"] = ([], W)

        def sp(n: int) -> tuple[float, float]:
            return (-(n - 1) * W + pad, W - pad)

        def lig(nm_: str, s: Shape) -> None:
            glyphs[nm_] = (s, W)

        def ldot(cx: float, cy: float) -> Shape:
            return v_chamfer_rect(cx - ldsz * 0.5, cy - ldsz * 0.5, cx + ldsz * 0.5, cy + ldsz * 0.5, ldsz * (0.34 if spec.nm == 700 else (0.24 if spec.nm == 666 else (0.14 if spec.nm == 525 else 0.04))))

        x0, x1 = sp(2)
        lig("arrow_right.liga", v_join(v_rect(x0, ym - sw * 0.45, x1 - sw * 0.5, ym + sw * 0.45), arrow_head(x1, ym, 1, 0, ah_l, sw * 0.92)))
        lig("arrow_left.liga", v_join(v_rect(x0 + sw * 0.5, ym - sw * 0.45, x1, ym + sw * 0.45), arrow_head(x0, ym, -1, 0, ah_l, sw * 0.92)))
        lig("fat_arrow_right.liga", v_join(v_rect(x0, ym + 58, x1 - ah_l * 0.55, ym + 58 + sw * 0.82), v_rect(x0, ym - 58 - sw * 0.82, x1 - ah_l * 0.55, ym - 58), arrow_head(x1, ym, 1, 0, ah_l * 1.18, sw * 0.92)))
        lig("equal_equal.liga", v_join(v_rect(x0, C * 0.51 - sw * 0.46, x1, C * 0.51 + sw * 0.46), v_rect(x0, C * 0.33 - sw * 0.46, x1, C * 0.33 + sw * 0.46)))
        lig("not_equal.liga", v_join(v_rect(x0, C * 0.51 - sw * 0.46, x1, C * 0.51 + sw * 0.46), v_rect(x0, C * 0.33 - sw * 0.46, x1, C * 0.33 + sw * 0.46), v_diagonal_bar((x0 + x1) * 0.5 - 145, C * 0.04, (x0 + x1) * 0.5 + 145, C * 0.80, sw * 0.92)))
        lig("less_equal.liga", v_join(v_polyline([(x1 - 55, C * 0.78), (x0 + 55, C * 0.52), (x1 - 55, C * 0.26)], sw * 0.95), v_rect(x0 + 50, C * 0.08, x1 - 50, C * 0.08 + sw * 0.94)))
        lig("greater_equal.liga", v_join(v_polyline([(x0 + 55, C * 0.78), (x1 - 55, C * 0.52), (x0 + 55, C * 0.26)], sw * 0.95), v_rect(x0 + 50, C * 0.08, x1 - 50, C * 0.08 + sw * 0.94)))
        lig("colon_equal.liga", v_join(ldot(x0 + 95, C * 0.54), ldot(x0 + 95, C * 0.30), v_rect(x0 + 255, C * 0.54 - sw * 0.46, x1, C * 0.54 + sw * 0.46), v_rect(x0 + 255, C * 0.30 - sw * 0.46, x1, C * 0.30 + sw * 0.46)))
        lig("pipe_right.liga", v_join(v_rect(x0 + 120, C * 0.10, x0 + 120 + sv * 0.90, C * 0.74), v_polyline([(x0 + 360, C * 0.74), (x1 - 70, ym), (x0 + 360, C * 0.10)], sw * 0.94)))
        lig("turnstile.liga", v_join(v_rect(x0 + 140, C * 0.10, x0 + 140 + sv * 0.92, C * 0.74), v_rect(x0 + 140, ym - sw * 0.46, x1 - 70, ym + sw * 0.46)))
        lig("models.liga", v_join(v_rect(x0 + 140, C * 0.10, x0 + 140 + sv * 0.92, C * 0.74), v_rect(x0 + 140, ym + 58, x1 - 70, ym + 58 + sw * 0.88), v_rect(x0 + 140, ym - 58 - sw * 0.88, x1 - 70, ym - 58)))
        x0, x1 = sp(3)
        lig("arrow_both.liga", v_join(v_rect(x0 + sw * 0.5, ym - sw * 0.45, x1 - sw * 0.5, ym + sw * 0.45), arrow_head(x0, ym, -1, 0, ah_l, sw * 0.90), arrow_head(x1, ym, 1, 0, ah_l, sw * 0.90)))
        lig("triple_equal.liga", v_join(v_rect(x0, ym + 135 - sw * 0.44, x1, ym + 135 + sw * 0.44), v_rect(x0, ym - sw * 0.44, x1, ym + sw * 0.44), v_rect(x0, ym - 135 - sw * 0.44, x1, ym - 135 + sw * 0.44)))
        lig("fat_arrow_both.liga", v_join(v_rect(x0 + ah_l * 0.55, ym + 58, x1 - ah_l * 0.55, ym + 58 + sw * 0.84), v_rect(x0 + ah_l * 0.55, ym - 58 - sw * 0.84, x1 - ah_l * 0.55, ym - 58), arrow_head(x0, ym, -1, 0, ah_l * 1.08, sw * 0.88), arrow_head(x1, ym, 1, 0, ah_l * 1.08, sw * 0.88)))
        lig("strict_not_equal.liga", v_join(v_rect(x0, ym + 135 - sw * 0.44, x1, ym + 135 + sw * 0.44), v_rect(x0, ym - sw * 0.44, x1, ym + sw * 0.44), v_rect(x0, ym - 135 - sw * 0.44, x1, ym - 135 + sw * 0.44), v_diagonal_bar((x0 + x1) * 0.5 - 175, C * 0.05, (x0 + x1) * 0.5 + 175, C * 0.80, sw * 0.90)))

        rules = [
            ("arrow_both.liga", ["less", "hyphen", "greater"], []),
            ("fat_arrow_both.liga", ["less", "equal", "greater"], []),
            ("triple_equal.liga", ["equal", "equal", "equal"], ["ignore sub equal equal' equal equal;", "ignore sub equal' equal equal equal;"]),
            ("strict_not_equal.liga", ["exclam", "equal", "equal"], ["ignore sub exclam' equal equal equal;"]),
            ("arrow_right.liga", ["hyphen", "greater"], []),
            ("arrow_left.liga", ["less", "hyphen"], ["ignore sub less' hyphen greater;"]),
            ("fat_arrow_right.liga", ["equal", "greater"], ["ignore sub less equal' greater;"]),
            ("equal_equal.liga", ["equal", "equal"], ["ignore sub equal equal' equal;", "ignore sub equal' equal equal;", "ignore sub exclam equal' equal;", "ignore sub less equal' equal;", "ignore sub colon equal' equal;"]),
            ("not_equal.liga", ["exclam", "equal"], ["ignore sub exclam' equal equal;"]),
            ("less_equal.liga", ["less", "equal"], ["ignore sub less' equal equal;", "ignore sub less' equal greater;"]),
            ("greater_equal.liga", ["greater", "equal"], []),
            ("colon_equal.liga", ["colon", "equal"], []),
            ("pipe_right.liga", ["bar", "greater"], []),
            ("turnstile.liga", ["bar", "hyphen"], []),
            ("models.liga", ["bar", "equal"], []),
        ]
        lines = ["languagesystem DFLT dflt;", "languagesystem latn dflt;", "", "feature zero {", "  sub zero by zero.slash;", "} zero;", "", "feature calt {"]
        for idx, (target, seq, ignores) in enumerate(rules):
            lines.append(f"  lookup lig_{idx} {{")
            for ig in ignores:
                lines.append(f"    {ig}")
            if len(seq) == 2:
                lines.append(f"    sub {seq[0]}' {seq[1]} by _lig_spacer;")
                lines.append(f"    sub _lig_spacer {seq[1]}' by {target};")
            else:
                lines.append(f"    sub {seq[0]}' {seq[1]} {seq[2]} by _lig_spacer;")
                lines.append(f"    sub _lig_spacer {seq[1]}' {seq[2]} by _lig_spacer;")
                lines.append(f"    sub _lig_spacer _lig_spacer {seq[2]}' by {target};")
            lines.append(f"  }} lig_{idx};")
        lines.extend(["} calt;", ""])
        fea = "\n".join(lines)
    else:
        from kerning import build_sans_fea
        fea = build_sans_fea(spec.dummy_style, set(glyphs.keys()))
        # Scale kerning values linearly with width_scale for consistent optical tracking across SPEC
        if abs(spec.width_scale - 1.0) > 1e-4:
            import re as _re
            fea = _re.sub(
                r"(pos @\w+ @\w+ )(-?\d+);",
                lambda m: f"{m.group(1)}{int(round(int(m.group(2)) * spec.width_scale))};",
                fea,
            )

    return glyphs, cmap, fea
