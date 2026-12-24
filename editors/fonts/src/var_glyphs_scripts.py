"""Extended-script glyph builders (Greek, Cyrillic, math/logic, arrows, box, PUA, .notdef) for Spectral Variable Fonts."""

from __future__ import annotations

import math
from typing import Any, Callable

from metrics import (
    ASCENDER,
    CAP_HEIGHT,
    DESCENDER,
    DESCENDER_DEPTH,
    ITALIC_SLOPE,
    MONO_ADVANCE,
    OVERSHOOT,
)
from var_geometry import (
    Shape,
    v_arc_ribbon,
    v_cubic_ribbon,
    v_d_bowl,
    v_diagonal_bar,
    v_join,
    v_poly,
    v_polyline,
    v_rect,
    v_ring,
    v_stem,
    v_superellipse,
    v_transform,
)


def add_extended_scripts(
    spec: Any,
    glyphs: dict[str, tuple[Shape, int]],
    box: Callable[[str], tuple[float, float, int]],
    put_char: Callable[..., None],
    n_arch: Callable[..., Shape],
    open_c: Callable[..., Shape],
    accent_shape: Callable[[str, float, float], Shape],
    arrow_head: Callable[..., Shape],
    di_shape: Shape,
    di_adv: int,
    spectral_advance: Callable[[Any, str], int],
) -> tuple[float, float]:
    """Populate Greek, Cyrillic, math/logic, shapes, arrows, super/sub, box, PUA, and .notdef.

    Returns (ym, sw) for downstream monospace `calt` ligature rules.
    """
    sv = spec.stem_v
    sh = spec.stem_h
    k = spec.bowl_k
    fl = spec.flare
    swp = spec.tail_sweep
    C = CAP_HEIGHT
    X = spec.x_height
    D = DESCENDER_DEPTH
    is_mono = spec.is_mono
    is_it = spec.is_italic

    # === 6. GREEK (FULL UPPER/LOWER + TONIC/POLYTONIC) ===
    for ch, gname, src in [
        ("Α", "Alpha", "A"), ("Β", "Beta", "B"), ("Ε", "Epsilon", "E"), ("Ζ", "Zeta", "Z"),
        ("Η", "Eta", "H"), ("Ι", "Iota", "I"), ("Κ", "Kappa", "K"), ("Μ", "Mu", "M"),
        ("Ν", "Nu", "N"), ("Ο", "Omicron", "O"), ("Ρ", "Rho", "P"), ("Τ", "Tau", "T"),
        ("Υ", "Upsilon", "Y"), ("Χ", "Chi", "X"), ("ο", "omicron", "o"), ("ν", "nu", "v"),
        ("κ", "kappa", "k"), ("ρ", "rho", "p"),
    ]:
        p, a = glyphs[src]
        put_char(ch, gname, p, a)

    def gbox(ch: str) -> tuple[float, float, int]:
        return box(ch)

    x0, x1, a = gbox("Γ")
    put_char("Γ", "Gamma", v_join(v_stem(x0, 0, x0 + sv, C, fl), v_rect(x0, C - sh, x1, C)), a, shear=True)
    x0, x1, a = gbox("Δ")
    cx = (x0 + x1) * 0.5
    put_char("Δ", "Delta", v_join(v_diagonal_bar(x0, 0, cx, C, sv * 0.96, cap_flat_y=True), v_diagonal_bar(x1, 0, cx, C, sv * 0.96, cap_flat_y=True), v_rect(x0, 0, x1, sh)), a, shear=True)
    x0, x1, a = gbox("Θ")
    put_char("Θ", "Theta", v_join(v_ring(x0, -OVERSHOOT, x1, C + OVERSHOOT, sv, sh, k=k), v_rect(x0 + sv * 1.1, C * 0.50 - sh * 0.48, x1 - sv * 1.1, C * 0.50 + sh * 0.48)), a, shear=True)
    x0, x1, a = gbox("Λ")
    cx = (x0 + x1) * 0.5
    put_char("Λ", "Lambda", v_join(v_diagonal_bar(x0, 0, cx, C, sv * 0.98, cap_flat_y=True), v_diagonal_bar(x1, 0, cx, C, sv * 0.98, cap_flat_y=True)), a, shear=True)
    x0, x1, a = gbox("Ξ")
    put_char("Ξ", "Xi", v_join(v_rect(x0, C - sh, x1, C), v_rect(x0 + 34, C * 0.50 - sh * 0.48, x1 - 34, C * 0.50 + sh * 0.48), v_rect(x0, 0, x1, sh)), a, shear=True)
    x0, x1, a = gbox("Π")
    put_char("Π", "Pi", v_join(v_stem(x0, 0, x0 + sv, C, fl), v_stem(x1 - sv, 0, x1, C, fl), v_rect(x0, C - sh, x1, C)), a, shear=True)
    x0, x1, a = gbox("Σ")
    put_char("Σ", "Sigma", v_join(v_rect(x0, C - sh, x1, C), v_rect(x0, 0, x1, sh), v_diagonal_bar(x0 + 10, C - sh * 0.3, (x0 + x1) * 0.56, C * 0.50, sv * 0.94, cap_flat_y=True), v_diagonal_bar((x0 + x1) * 0.56, C * 0.50, x0 + 10, sh * 0.3, sv * 0.94, cap_flat_y=True)), a, shear=True)
    x0, x1, a = gbox("Φ")
    cx = (x0 + x1) * 0.5
    put_char("Φ", "Phi", v_join(v_stem(cx - sv * 0.5, 0, cx + sv * 0.5, C, fl), v_ring(x0, C * 0.16, x1, C * 0.84, sv * 0.92, sh * 0.90, k=k)), a, shear=True)
    x0, x1, a = gbox("Ψ")
    cx = (x0 + x1) * 0.5
    put_char("Ψ", "Psi", v_join(v_stem(cx - sv * 0.5, 0, cx + sv * 0.5, C, fl), v_cubic_ribbon((x0 + sv * 0.45, C), (x0 + sv * 0.35, C * 0.32), (x1 - sv * 0.35, C * 0.32), (x1 - sv * 0.45, C), sv * 0.92, sh * 0.90, steps=16)), a, shear=True)
    x0, x1, a = gbox("Ω")
    cx = (x0 + x1) * 0.5
    put_char("Ω", "Omega", v_join(v_arc_ribbon(cx, C * 0.55, (x1 - x0) * 0.49, C * 0.47 + OVERSHOOT * 0.6, sv * 0.96, sh * 0.94, k, -52.0, 232.0, steps=24), v_rect(x0, 0, cx - (x1 - x0) * 0.10, sh), v_rect(cx + (x1 - x0) * 0.10, 0, x1, sh)), a, shear=True)

    x0, x1, a = gbox("α")
    put_char("α", "alpha", v_join(v_ring(x0, -OVERSHOOT, x1 - sv * 0.52, X + OVERSHOOT, sv * 0.90, sh * 0.88, k=k), v_diagonal_bar(x1 - sv * 0.12, X, x1 - sv * 0.92, 0, sv * 0.84, cap_flat_y=True), v_diagonal_bar(x1 - sv * 0.82, X * 0.45, x1 + 4, 0, sv * 0.80, cap_flat_y=True)), a, shear=True)
    x0, x1, a = gbox("β")
    put_char("β", "beta", v_join(v_stem(x0, D, x0 + sv * 0.94, C, fl * 0.7), v_ring(x0 + sv * 0.10, X * 0.56, x1 - 22, C + OVERSHOOT, sv * 0.88, sh * 0.86, k=k), v_ring(x0 + sv * 0.10, -OVERSHOOT, x1, X * 0.64, sv * 0.92, sh * 0.90, k=k)), a, shear=True)
    x0, x1, a = gbox("γ")
    cx = (x0 + x1) * 0.5
    put_char("γ", "gamma", v_join(v_diagonal_bar(x0, X, cx + 10, D, sv * 0.90, cap_flat_y=True), v_diagonal_bar(x1, X, cx - 10, D, sv * 0.90, cap_flat_y=True)), a, shear=True)
    x0, x1, a = gbox("δ")
    put_char("δ", "delta", v_join(v_ring(x0, -OVERSHOOT, x1, X + OVERSHOOT * 0.5, sv * 0.94, sh * 0.90, k=k), v_cubic_ribbon((x1 - sv * 0.55, X * 0.78), (x0 + 20, C * 0.82), (x0 + 50, C + OVERSHOOT), (x1 - 22, C * 0.92), sv * 0.92, sh * 0.88, steps=14)), a, shear=True)
    x0, x1, a = gbox("ε")
    put_char("ε", "epsilon", v_join(open_c(x0, x1, 0, X, sv * 0.90, sh * 0.88, 38.0), v_rect(x0 + sv * 0.4, X * 0.50 - sh * 0.42, (x0 + x1) * 0.72, X * 0.50 + sh * 0.42)), a, shear=True)
    x0, x1, a = gbox("ζ")
    put_char("ζ", "zeta", v_join(v_rect(x0 + 10, C - sh * 0.90, x1, C), v_cubic_ribbon((x1 - 16, C - sh * 0.4), (x0 - 12, C * 0.48), (x0, -10), (x1 - 24, 16), sv * 0.90, sh * 0.88, steps=14), v_cubic_ribbon((x1 - 24, 16), (x1 + 8, 12), (x1 - 10, D), (x0 + 60, D), sv * 0.88, sh * 0.86, steps=10)), a, shear=True)
    x0, x1, a = gbox("η")
    np_, na_ = glyphs["n"]
    put_char("η", "eta", v_join(v_transform(np_, tx=(a - na_) * 0.5), v_stem(x1 - sv, D, x1, X * 0.45, fl * 0.6)), a)
    x0, x1, a = gbox("θ")
    put_char("θ", "theta", v_join(v_ring(x0 + 16, -OVERSHOOT, x1 - 16, C + OVERSHOOT, sv * 0.92, sh * 0.90, k=k), v_rect(x0 + 16 + sv * 0.4, C * 0.50 - sh * 0.46, x1 - 16 - sv * 0.4, C * 0.50 + sh * 0.46)), a, shear=True)
    x0, x1, a = gbox("ι")
    cx = (x0 + x1) * 0.5
    put_char("ι", "iota", v_join(v_stem(cx - sv * 0.48, sh * 0.8, cx + sv * 0.48, X, fl * 0.6, True, False), v_cubic_ribbon((cx, sh * 1.4), (cx, -OVERSHOOT + sh * 0.4), (cx + 75, -OVERSHOOT + sh * 0.4), (x1 - 10, sh * 0.55), sv * 0.92, sh * 0.88, steps=10)), a, shear=True)
    x0, x1, a = gbox("λ")
    put_char("λ", "lambda", v_join(v_diagonal_bar(x0 + 28, C, x1, 0, sv * 0.94, cap_flat_y=True), v_diagonal_bar((x0 + x1) * 0.52, C * 0.52, x0, 0, sv * 0.94, cap_flat_y=True)), a, shear=True)
    x0, x1, a = gbox("μ")
    up_, ua_ = glyphs["u"]
    put_char("μ", "mu", v_join(v_transform(up_, tx=(a - ua_) * 0.5), v_stem(x0, D, x0 + sv, X * 0.50, fl * 0.6)), a)
    x0, x1, a = gbox("ξ")
    put_char("ξ", "xi", v_join(v_rect(x0 + 14, C - sh * 0.86, x1 - 6, C), v_cubic_ribbon((x1 - 24, C - sh * 0.4), (x0, C * 0.72), (x0 + 10, X * 0.82), (x1 - 44, X * 0.80), sv * 0.86, sh * 0.82, steps=12), v_cubic_ribbon((x1 - 44, X * 0.80), (x0 - 10, X * 0.52), (x0, 0), (x1 - 24, 18), sv * 0.88, sh * 0.84, steps=12), v_cubic_ribbon((x1 - 24, 18), (x1 + 6, 10), (x1 - 10, D), (x0 + 60, D), sv * 0.86, sh * 0.82, steps=10)), a, shear=True)
    x0, x1, a = gbox("π")
    put_char("π", "pi", v_join(v_rect(x0 - 10, X - sh, x1 + 10, X), v_stem(x0 + 44, 0, x0 + 44 + sv * 0.94, X, fl * 0.7, False, True), v_stem(x1 - 44 - sv * 0.94, 0, x1 - 44, X, fl * 0.7, False, True)), a, shear=True)
    x0, x1, a = gbox("σ")
    put_char("σ", "sigma", v_join(v_ring(x0, -OVERSHOOT, x1 - 36, X + OVERSHOOT, sv * 0.94, sh * 0.92, k=k), v_rect((x0 + x1) * 0.45, X - sh * 0.94, x1 + 16, X)), a, shear=True)
    x0, x1, a = gbox("ς")
    put_char("ς", "sigma1", v_join(v_cubic_ribbon((x1 - 12, X * 0.88), (x0, X + OVERSHOOT), (x0, 0), (x1 - 28, 22), sv * 0.92, sh * 0.90, steps=14), v_cubic_ribbon((x1 - 28, 22), (x1 + 8, 12), (x1 - 10, D), (x0 + 55, D), sv * 0.90, sh * 0.88, steps=10)), a, shear=True)
    x0, x1, a = gbox("τ")
    cx = (x0 + x1) * 0.5
    put_char("τ", "tau", v_join(v_rect(x0, X - sh, x1, X), v_stem(cx - sv * 0.48, 0, cx + sv * 0.48, X, fl * 0.7, False, True)), a, shear=True)
    x0, x1, a = gbox("υ")
    put_char("υ", "upsilon", v_cubic_ribbon((x0 + sv * 0.45, X), (x0 + sv * 0.30, -OVERSHOOT), (x1 - sv * 0.30, -OVERSHOOT), (x1 - sv * 0.45, X), sv * 0.94, sh * 0.92, steps=16), a, shear=True)
    x0, x1, a = gbox("φ")
    cx = (x0 + x1) * 0.5
    put_char("φ", "phi", v_join(v_ring(x0, -OVERSHOOT, x1, X + OVERSHOOT, sv * 0.92, sh * 0.90, k=k), v_stem(cx - sv * 0.46, D, cx + sv * 0.46, X + 52, fl * 0.6)), a, shear=True)
    x0, x1, a = gbox("χ")
    put_char("χ", "chi", v_join(v_diagonal_bar(x0, X, x1, D, sv * 0.92, cap_flat_y=True), v_diagonal_bar(x1, X, x0, D, sv * 0.92, cap_flat_y=True)), a, shear=True)
    x0, x1, a = gbox("ψ")
    cx = (x0 + x1) * 0.5
    put_char("ψ", "psi", v_join(v_stem(cx - sv * 0.46, D, cx + sv * 0.46, X + 45, fl * 0.6), v_cubic_ribbon((x0 + sv * 0.42, X), (x0 + sv * 0.28, -OVERSHOOT), (x1 - sv * 0.28, -OVERSHOOT), (x1 - sv * 0.42, X), sv * 0.90, sh * 0.88, steps=16)), a, shear=True)
    x0, x1, a = gbox("ω")
    cx = (x0 + x1) * 0.5
    put_char("ω", "omega", v_join(v_cubic_ribbon((x0 + sv * 0.38, X), (x0 + sv * 0.16, -OVERSHOOT), (cx - sv * 0.18, -OVERSHOOT), (cx, X * 0.56), sv * 0.86, sh * 0.84, steps=12), v_cubic_ribbon((cx, X * 0.56), (cx + sv * 0.18, -OVERSHOOT), (x1 - sv * 0.16, -OVERSHOOT), (x1 - sv * 0.38, X), sv * 0.86, sh * 0.84, steps=12)), a, shear=True)

    for ch, gname, base_g, kind in [
        ("ά", "alphatonos", "alpha", "acute"), ("έ", "epsilontonos", "epsilon", "acute"),
        ("ή", "etatonos", "eta", "acute"), ("ί", "iotatonos", "iota", "acute"),
        ("ό", "omicrontonos", "omicron", "acute"), ("ύ", "upsilontonos", "upsilon", "acute"),
        ("ώ", "omegatonos", "omega", "acute"), ("Ά", "Alphatonos", "Alpha", "acute"),
        ("Έ", "Epsilontonos", "Epsilon", "acute"), ("Ή", "Etatonos", "Eta", "acute"),
        ("Ί", "Iotatonos", "Iota", "acute"), ("Ό", "Omicrontonos", "Omicron", "acute"),
        ("Ύ", "Upsilontonos", "Upsilon", "acute"), ("Ώ", "Omegatonos", "Omega", "acute"),
        ("ᾶ", "alphaperispomeni", "alpha", "tilde"), ("ῆ", "etaperispomeni", "eta", "tilde"),
        ("ῖ", "iotaperispomeni", "iota", "tilde"), ("ῦ", "upsilonperispomeni", "upsilon", "tilde"),
        ("ῶ", "omegaperispomeni", "omega", "tilde"),
        ("Ὁ", "Omicronrough", "Omicron", "rough"), ("ὁ", "omicronrough", "omicron", "rough"),
        ("ὀ", "omicronsmooth", "omicron", "smooth"), ("ἡ", "etarough", "eta", "rough"),
        ("ὲ", "epsilongrave", "epsilon", "grave"), ("ὸ", "omicrongrave", "omicron", "grave"),
    ]:
        bp, ba = glyphs[base_g]
        ym_g = (C if ch.isupper() else X) + (54.0 if ch == "Ὁ" else 68.0)
        shx = ((ym_g - X * 0.45) * ITALIC_SLOPE) if is_it else 0.0
        cx_g = (ba * 0.28 if (ch == "Ὁ" and not is_mono) else ba * 0.5) + shx
        put_char(ch, gname, v_join(bp, accent_shape(kind, cx_g, ym_g)), ba)

    # === 7. CYRILLIC (FULL RUSSIAN + SLAVIC + CURSIVE ITALICS) ===
    for cyr, lat in [
        ("А", "A"), ("В", "B"), ("Е", "E"), ("К", "K"), ("М", "M"), ("Н", "H"),
        ("О", "O"), ("Р", "P"), ("С", "C"), ("Т", "T"), ("Х", "X"), ("І", "I"),
        ("а", "a"), ("е", "e"), ("о", "o"), ("р", "p"), ("с", "c"), ("у", "y"), ("х", "x"), ("і", "i"),
    ]:
        p, a = glyphs[lat]
        put_char(cyr, f"uni{ord(cyr):04X}", p, a)

    def _cyr_ze(x0, x1, y0, y1, wv, wh):
        ym = y0 + (y1 - y0) * 0.52
        cx = (x0 + x1) * 0.5
        return v_join(
            v_arc_ribbon(cx, (ym + y1) * 0.5, max(wv + 4.0, (x1 - x0) * 0.47), (y1 - ym) * 0.5 + OVERSHOOT * 0.6, wv * 0.92, wh * 0.90, k, 148.0, -88.0, steps=14),
            v_arc_ribbon(cx, y0 + (ym - y0) * 0.5, max(wv + 4.0, (x1 - x0) * 0.50), (ym - y0) * 0.5 + OVERSHOOT * 0.6, wv * 0.96, wh * 0.92, k, 88.0, -146.0, steps=14),
            v_rect((x0 + x1) * 0.36, ym - wh * 0.42, (x0 + x1) * 0.72, ym + wh * 0.42),
        )

    def _cyr_de(x0, x1, y0, y1, desc):
        s = sv * 0.94
        bx0, bx1 = x0 + 16.0, x1 - 16.0
        return v_join(
            v_rect(bx0 + (bx1 - bx0) * 0.16, y1 - sh, bx1, y1),
            v_stem(bx1 - s, y0 + sh * 0.3, bx1, y1, fl * 0.6, False, False),
            v_cubic_ribbon((bx0 + (bx1 - bx0) * 0.22, y1 - sh * 0.3), (bx0 + (bx1 - bx0) * 0.18, y0 + (y1 - y0) * 0.24), (bx0 + 8.0, y0 + sh * 0.4), (bx0 - 4.0, y0 + sh * 0.4), s * 0.94, sh * 0.90, steps=12),
            v_rect(x0 - 4.0, y0, x1 + 4.0, y0 + sh),
            v_rect(x0 - 4.0, y0 - desc, x0 - 4.0 + s * 0.86, y0 + sh),
            v_rect(x1 + 4.0 - s * 0.86, y0 - desc, x1 + 4.0, y0 + sh),
        )

    def _cyr_zhe(x0, x1, y0, y1):
        cx = (x0 + x1) * 0.5
        s = sv * (0.76 if is_mono else 0.88)
        ym = (y0 + y1) * 0.48
        return v_join(
            v_stem(cx - s * 0.5, y0, cx + s * 0.5, y1, fl * 0.6),
            v_diagonal_bar(cx - s * 0.25, ym + 4, x0 + 6, y1, s * 0.86, cap_flat_y=True),
            v_diagonal_bar(cx - s * 0.25, ym - 4, x0, y0, s * 0.90, cap_flat_y=True),
            v_diagonal_bar(cx + s * 0.25, ym + 4, x1 - 6, y1, s * 0.86, cap_flat_y=True),
            v_diagonal_bar(cx + s * 0.25, ym - 4, x1, y0, s * 0.90, cap_flat_y=True),
            v_rect(cx - (x1 - x0) * 0.28, ym - sh * 0.44, cx + (x1 - x0) * 0.28, ym + sh * 0.44),
        )

    def _cyr_i(x0, x1, y0, y1):
        s = sv * 0.94
        return v_join(v_stem(x0, y0, x0 + s, y1, fl * 0.7), v_stem(x1 - s, y0, x1, y1, fl * 0.7), v_diagonal_bar(x0 + s * 0.48, y0, x1 - s * 0.48, y1, s * 0.90, cap_flat_y=True))

    def _cyr_el(x0, x1, y0, y1):
        s = sv * 0.96
        return v_join(
            v_rect(x0 + (x1 - x0) * 0.16, y1 - sh, x1, y1),
            v_stem(x1 - s, y0, x1, y1, fl * 0.7, False, True),
            v_cubic_ribbon((x0 + (x1 - x0) * 0.24, y1 - sh * 0.35), (x0 + (x1 - x0) * 0.18, y0 + (y1 - y0) * 0.20), (x0 + 18, y0 - OVERSHOOT + sh * 0.45), (x0 - 8 * swp, y0 + sh * 0.30), s * 0.95, sh * 0.90, steps=12),
        )

    def _cyr_ef(x0, x1, y0, y1, et=0.0, eb=0.0):
        cx = (x0 + x1) * 0.5
        s = sv * 0.88
        h = y1 - y0
        return v_join(v_stem(cx - s * 0.5, y0 - eb, cx + s * 0.5, y1 + et, fl * 0.6), v_ring(x0, y0 + h * 0.14, x1, y1 - h * 0.14, s * 0.92, sh * 0.88, k=k))

    def _cyr_sha(x0, x1, y0, y1):
        s = sv * (0.72 if is_mono else 0.86)
        cx = (x0 + x1) * 0.5
        return v_join(v_stem(x0, y0, x0 + s, y1, fl * 0.6), v_stem(cx - s * 0.5, y0, cx + s * 0.5, y1, fl * 0.6), v_stem(x1 - s, y0, x1, y1, fl * 0.6), v_rect(x0, y0, x1, y0 + sh))

    def _cyr_yu(x0, x1, y0, y1):
        s = sv * (0.72 if is_mono else 0.84)
        bx0 = x0 + s * 2.05
        by = (y0 + y1) * 0.5
        return v_join(v_stem(x0, y0, x0 + s, y1, fl * 0.6), v_ring(bx0, y0 - OVERSHOOT, x1, y1 + OVERSHOOT, s * 0.94, sh * 0.92, k=k), v_rect(x0 + s * 0.4, by - sh * 0.46, bx0 + s * 0.5, by + sh * 0.46))

    def _cyr_ya(x0, x1, y0, y1):
        ym = y0 + (y1 - y0) * 0.42
        # Mirror D-bowl horizontally for upper-left bowl of Я
        bowl_r = v_d_bowl(x0, ym, x1, y1, sv * 0.94, sh * 0.92, k=k)
        bowl_l = v_transform(bowl_r, sx=-1.0, cx=(x0 + x1) * 0.5, cy=(ym + y1) * 0.5)
        leg = v_cubic_ribbon((x1 - (x1 - x0) * 0.44, ym + sh * 0.4), (x0 + (x1 - x0) * 0.24, ym + sh * 0.1), (x0 + (x1 - x0) * 0.16, y0 + (ym - y0) * 0.30), (x0 - 4 * swp, y0), sv * 0.96, sh * 0.92, steps=12)
        return v_join(v_stem(x1 - sv * 0.94, y0, x1, y1, fl * 0.6), bowl_l, leg)

    def _soft(x0, x1, y0, y1):
        ym = y0 + (y1 - y0) * 0.54
        return v_join(v_stem(x0, y0, x0 + sv, y1, fl * 0.7), v_d_bowl(x0, y0, x1, ym + sh * 0.25, sv * 0.94, sh * 0.92, k=k))

    def _hard(x0, x1, y0, y1):
        sx0 = x0 + (x1 - x0) * 0.18
        return v_join(v_rect(x0 - 10, y1 - sh, sx0 + sv, y1), _soft(sx0, x1, y0, y1))

    def _yeru(x0, x1, y0, y1):
        s = sv * (0.72 if is_mono else 0.86)
        split = x0 + (x1 - x0) * 0.64
        return v_join(v_stem(x0, y0, x0 + s, y1, fl * 0.6), v_d_bowl(x0, y0, split, y0 + (y1 - y0) * 0.58, s * 0.92, sh * 0.90, k=k), v_stem(x1 - s, y0, x1, y1, fl * 0.6))

    ym_u = C + 68.0
    ym_l = X + 64.0
    shx_u = ((ym_u - X * 0.45) * ITALIC_SLOPE) if is_it else 0.0
    shx_l = ((ym_l - X * 0.45) * ITALIC_SLOPE) if is_it else 0.0

    # Uppercase Cyrillic
    x0, x1, a = box("Б")
    put_char("Б", f"uni{ord('Б'):04X}", v_join(v_rect(x0, C - sh, x1 - 12, C), v_stem(x0, 0, x0 + sv, C, fl), v_d_bowl(x0, 0, x1, C * 0.56, sv * 0.96, sh * 0.94, k=k)), a, shear=True)
    x0, x1, a = box("Г")
    put_char("Г", f"uni{ord('Г'):04X}", v_join(v_stem(x0, 0, x0 + sv, C, fl), v_rect(x0, C - sh, x1, C)), a, shear=True)
    x0, x1, a = box("Д")
    put_char("Д", f"uni{ord('Д'):04X}", _cyr_de(x0, x1, 0, C, 112.0), a, shear=True)
    ep, ea = glyphs["E"]
    put_char("Ё", f"uni{ord('Ё'):04X}", v_join(ep, accent_shape("dieresis", ea * 0.5 + shx_u, ym_u)), ea)
    x0, x1, a = box("Ж")
    put_char("Ж", f"uni{ord('Ж'):04X}", _cyr_zhe(x0, x1, 0, C), a, shear=True)
    x0, x1, a = box("З")
    put_char("З", f"uni{ord('З'):04X}", _cyr_ze(x0, x1, 0, C, sv, sh), a, shear=True)
    x0, x1, a = box("И")
    put_char("И", f"uni{ord('И'):04X}", _cyr_i(x0, x1, 0, C), a, shear=True)
    ip_c, ia_c = glyphs[f"uni{ord('И'):04X}"]
    put_char("Й", f"uni{ord('Й'):04X}", v_join(ip_c, accent_shape("breve", ia_c * 0.5 + shx_u, ym_u)), ia_c)
    x0, x1, a = box("Л")
    put_char("Л", f"uni{ord('Л'):04X}", _cyr_el(x0, x1, 0, C), a, shear=True)
    x0, x1, a = box("П")
    put_char("П", f"uni{ord('П'):04X}", v_join(v_stem(x0, 0, x0 + sv, C, fl), v_stem(x1 - sv, 0, x1, C, fl), v_rect(x0, C - sh, x1, C)), a, shear=True)
    x0, x1, a = box("У")
    put_char("У", f"uni{ord('У'):04X}", v_join(v_diagonal_bar(x0, C, (x0 + x1) * 0.52, C * 0.30, sv * 0.94, cap_flat_y=True), v_cubic_ribbon((x1 - sv * 0.44, C), (x1 - sv * 0.58, C * 0.45), ((x0 + x1) * 0.42, 0), (x0 + 6, 0), sv * 0.94, sh * 0.90, steps=14)), a, shear=True)
    x0, x1, a = box("Ф")
    put_char("Ф", f"uni{ord('Ф'):04X}", _cyr_ef(x0, x1, 0, C), a, shear=True)
    x0, x1, a = box("Ц")
    put_char("Ц", f"uni{ord('Ц'):04X}", v_join(v_stem(x0, 0, x0 + sv, C, fl), v_stem(x1 - sv, 0, x1, C, fl), v_rect(x0, 0, x1, sh), v_rect(x1 - sv * 0.65, -112, x1 + 16, sh)), a, shear=True)
    x0, x1, a = box("Ч")
    put_char("Ч", f"uni{ord('Ч'):04X}", v_join(v_stem(x1 - sv, 0, x1, C, fl), v_cubic_ribbon((x0 + sv * 0.48, C), (x0 + sv * 0.42, C * 0.44), (x0 + (x1 - x0) * 0.45, C * 0.44 - sh * 0.15), (x1 - sv * 0.45, C * 0.44 + sh * 0.10), sv * 0.94, sh * 0.90, steps=12)), a, shear=True)
    x0, x1, a = box("Ш")
    put_char("Ш", f"uni{ord('Ш'):04X}", _cyr_sha(x0, x1, 0, C), a, shear=True)
    x0, x1, a = box("Щ")
    put_char("Щ", f"uni{ord('Щ'):04X}", v_join(_cyr_sha(x0, x1, 0, C), v_rect(x1 - sv * 0.55, -112, x1 + 16, sh)), a, shear=True)
    x0, x1, a = box("Ъ")
    put_char("Ъ", f"uni{ord('Ъ'):04X}", _hard(x0, x1, 0, C), a, shear=True)
    x0, x1, a = box("Ы")
    put_char("Ы", f"uni{ord('Ы'):04X}", _yeru(x0, x1, 0, C), a, shear=True)
    x0, x1, a = box("Ь")
    put_char("Ь", f"uni{ord('Ь'):04X}", _soft(x0, x1, 0, C), a, shear=True)
    x0, x1, a = box("Э")
    put_char("Э", f"uni{ord('Э'):04X}", v_join(v_transform(open_c(x0, x1, 0, C, sv, sh, 40.0), sx=-1.0, cx=(x0 + x1) * 0.5, cy=C * 0.5), v_rect(x0 + 26, C * 0.50 - sh * 0.46, x1 - sv * 0.5, C * 0.50 + sh * 0.46)), a, shear=True)
    x0, x1, a = box("Ю")
    put_char("Ю", f"uni{ord('Ю'):04X}", _cyr_yu(x0, x1, 0, C), a, shear=True)
    x0, x1, a = box("Я")
    put_char("Я", f"uni{ord('Я'):04X}", _cyr_ya(x0, x1, 0, C), a, shear=True)
    x0, x1, a = box("Є")
    put_char("Є", f"uni{ord('Є'):04X}", v_join(open_c(x0, x1, 0, C, sv, sh, 40.0), v_rect(x0 + sv * 0.5, C * 0.50 - sh * 0.46, x1 - 26, C * 0.50 + sh * 0.46)), a, shear=True)
    ip_lat, ia_lat = glyphs["I"]
    put_char("Ї", f"uni{ord('Ї'):04X}", v_join(ip_lat, accent_shape("dieresis", ia_lat * 0.5 + shx_u, ym_u)), ia_lat)
    x0, x1, a = box("Ґ")
    put_char("Ґ", f"uni{ord('Ґ'):04X}", v_join(v_stem(x0, 0, x0 + sv, C, fl), v_rect(x0, C - sh, x1, C), v_rect(x1 - sv * 0.85, C - sh, x1, C + 62)), a, shear=True)

    # Lowercase Cyrillic (genuine cursive italic forms in italic VF!)
    x0, x1, a = box("б")
    put_char("б", f"uni{ord('б'):04X}", v_join(v_ring(x0, -OVERSHOOT, x1, X + OVERSHOOT, sv * 0.94, sh * 0.92, k=k), v_cubic_ribbon((x0 + sv * 0.48, X * 0.52), (x0 + sv * 0.42, C * 0.86), (x0 + (x1 - x0) * 0.52, C * 0.92), (x1 - 8, C), sv * 0.92, sh * 0.90, steps=14)), a, shear=True)
    x0, x1, a = box("в")
    put_char("в", f"uni{ord('в'):04X}", v_join(v_d_bowl(x0, X * 0.46, x1 - 14, X, sv * 0.86, sh * 0.84, k=k), v_d_bowl(x0, 0, x1, X * 0.56, sv * 0.92, sh * 0.88, k=k)), a, shear=True)
    x0, x1, a = box("г")
    if is_it:
        put_char("г", f"uni{ord('г'):04X}", v_cubic_ribbon((x0 + sv * 0.3, X * 0.14), (x0 + sv * 0.4, X + OVERSHOOT), (x1 - sv * 0.2, X + OVERSHOOT), (x1 - sv * 0.1, X * 0.82), sv * 0.92, sh * 0.88, steps=14), a, shear=True)
    else:
        put_char("г", f"uni{ord('г'):04X}", v_join(v_stem(x0, 0, x0 + sv, X, fl * 0.8), v_rect(x0, X - sh, x1, X)), a, shear=True)
    x0, x1, a = box("д")
    put_char("д", f"uni{ord('д'):04X}", _cyr_de(x0, x1, 0, X, 98.0), a, shear=True)
    epl, eal = glyphs["e"]
    put_char("ё", f"uni{ord('ё'):04X}", v_join(epl, accent_shape("dieresis", eal * 0.5 + shx_l, ym_l)), eal)
    x0, x1, a = box("ж")
    put_char("ж", f"uni{ord('ж'):04X}", _cyr_zhe(x0, x1, 0, X), a, shear=True)
    x0, x1, a = box("з")
    put_char("з", f"uni{ord('з'):04X}", _cyr_ze(x0, x1, 0, X, sv * 0.94, sh * 0.92), a, shear=True)
    x0, x1, a = box("и")
    if is_it:
        up_, ua_ = glyphs["u"]
        put_char("и", f"uni{ord('и'):04X}", v_transform(up_, tx=(a - ua_) * 0.5), a, shear=False)
    else:
        put_char("и", f"uni{ord('и'):04X}", _cyr_i(x0, x1, 0, X), a, shear=True)
    ipl_c, ial_c = glyphs[f"uni{ord('и'):04X}"]
    put_char("й", f"uni{ord('й'):04X}", v_join(ipl_c, accent_shape("breve", ial_c * 0.5 + shx_l, ym_l)), ial_c)
    x0, x1, a = box("к")
    sk = sv * 0.94
    jy = X * 0.46
    put_char("к", f"uni{ord('к'):04X}", v_join(v_stem(x0, 0, x0 + sk, X, fl * 0.7), v_diagonal_bar(x0 + sk * 0.55, jy, x1, X, sk * 0.88, cap_flat_y=True), v_diagonal_bar(x0 + sk * 0.55 + (x1 - x0) * 0.22, jy + (X - jy) * 0.20, x1 + 2, 0, sk * 0.92, cap_flat_y=True)), a, shear=True)
    x0, x1, a = box("л")
    put_char("л", f"uni{ord('л'):04X}", _cyr_el(x0, x1, 0, X), a, shear=True)
    x0, x1, a = box("м")
    cx = (x0 + x1) * 0.5
    sm = sv * (0.76 if is_mono else 0.88)
    put_char("м", f"uni{ord('м'):04X}", v_join(v_stem(x0, 0, x0 + sm, X, fl * 0.7), v_stem(x1 - sm, 0, x1, X, fl * 0.7), v_diagonal_bar(x0 + sm * 0.4, X, cx, X * 0.16, sm * 0.84, cap_flat_y=True), v_diagonal_bar(x1 - sm * 0.4, X, cx, X * 0.16, sm * 0.84, cap_flat_y=True)), a, shear=True)
    x0, x1, a = box("н")
    put_char("н", f"uni{ord('н'):04X}", v_join(v_stem(x0, 0, x0 + sv, X, fl * 0.8), v_stem(x1 - sv, 0, x1, X, fl * 0.8), v_rect(x0, X * 0.50 - sh * 0.46, x1, X * 0.50 + sh * 0.46)), a, shear=True)
    x0, x1, a = box("п")
    if is_it:
        np_, na_ = glyphs["n"]
        put_char("п", f"uni{ord('п'):04X}", v_transform(np_, tx=(a - na_) * 0.5), a, shear=False)
    else:
        put_char("п", f"uni{ord('п'):04X}", v_join(v_stem(x0, 0, x0 + sv, X, fl * 0.8), v_stem(x1 - sv, 0, x1, X, fl * 0.8), v_rect(x0, X - sh, x1, X)), a, shear=True)
    x0, x1, a = box("т")
    if is_it:
        s_t = sv * 0.78
        m_t = x0 + (x1 - x0) * 0.5
        put_char("т", f"uni{ord('т'):04X}", v_join(n_arch(x0, m_t + s_t * 0.5, 0, X, s_t, sh * 0.9, False), n_arch(m_t - s_t * 0.5, x1, 0, X, s_t, sh * 0.9, False)), a, shear=True)
    else:
        cx = (x0 + x1) * 0.5
        put_char("т", f"uni{ord('т'):04X}", v_join(v_rect(x0, X - sh, x1, X), v_stem(cx - sv * 0.5, 0, cx + sv * 0.5, X, fl * 0.8, False, True)), a, shear=True)
    x0, x1, a = box("ф")
    put_char("ф", f"uni{ord('ф'):04X}", _cyr_ef(x0, x1, 0, X, 175.0, abs(D) * 0.92), a, shear=True)
    x0, x1, a = box("ц")
    put_char("ц", f"uni{ord('ц'):04X}", v_join(v_stem(x0, 0, x0 + sv, X, fl * 0.7), v_stem(x1 - sv, 0, x1, X, fl * 0.7), v_rect(x0, 0, x1, sh), v_rect(x1 - sv * 0.65, -98, x1 + 16, sh)), a, shear=True)
    x0, x1, a = box("ч")
    put_char("ч", f"uni{ord('ч'):04X}", v_join(v_stem(x1 - sv, 0, x1, X, fl * 0.7), v_cubic_ribbon((x0 + sv * 0.48, X), (x0 + sv * 0.42, X * 0.44), (x0 + (x1 - x0) * 0.45, X * 0.44 - sh * 0.15), (x1 - sv * 0.45, X * 0.44 + sh * 0.10), sv * 0.94, sh * 0.90, steps=12)), a, shear=True)
    x0, x1, a = box("ш")
    put_char("ш", f"uni{ord('ш'):04X}", _cyr_sha(x0, x1, 0, X), a, shear=True)
    x0, x1, a = box("щ")
    put_char("щ", f"uni{ord('щ'):04X}", v_join(_cyr_sha(x0, x1, 0, X), v_rect(x1 - sv * 0.55, -98, x1 + 16, sh)), a, shear=True)
    x0, x1, a = box("ъ")
    put_char("ъ", f"uni{ord('ъ'):04X}", _hard(x0, x1, 0, X), a, shear=True)
    x0, x1, a = box("ы")
    put_char("ы", f"uni{ord('ы'):04X}", _yeru(x0, x1, 0, X), a, shear=True)
    x0, x1, a = box("ь")
    put_char("ь", f"uni{ord('ь'):04X}", _soft(x0, x1, 0, X), a, shear=True)
    x0, x1, a = box("э")
    put_char("э", f"uni{ord('э'):04X}", v_join(v_transform(open_c(x0, x1, 0, X, sv * 0.94, sh * 0.92, 40.0), sx=-1.0, cx=(x0 + x1) * 0.5, cy=X * 0.5), v_rect(x0 + 24, X * 0.50 - sh * 0.44, x1 - sv * 0.5, X * 0.50 + sh * 0.44)), a, shear=True)
    x0, x1, a = box("ю")
    put_char("ю", f"uni{ord('ю'):04X}", _cyr_yu(x0, x1, 0, X), a, shear=True)
    x0, x1, a = box("я")
    put_char("я", f"uni{ord('я'):04X}", _cyr_ya(x0, x1, 0, X), a, shear=True)
    x0, x1, a = box("є")
    put_char("є", f"uni{ord('є'):04X}", v_join(open_c(x0, x1, 0, X, sv * 0.94, sh * 0.92, 40.0), v_rect(x0 + sv * 0.5, X * 0.50 - sh * 0.44, x1 - 24, X * 0.50 + sh * 0.44)), a, shear=True)
    put_char("ї", f"uni{ord('ї'):04X}", v_join(di_shape, accent_shape("dieresis", di_adv * 0.5 + shx_l, ym_l)), di_adv)
    x0, x1, a = box("ґ")
    put_char("ґ", f"uni{ord('ґ'):04X}", v_join(v_stem(x0, 0, x0 + sv, X, fl * 0.7), v_rect(x0, X - sh, x1, X), v_rect(x1 - sv * 0.85, X - sh, x1, X + 52)), a, shear=True)
    x0, x1, a = box("№")
    mid = x0 + (x1 - x0) * 0.56
    sn = sv * (0.64 if is_mono else 0.72)
    put_char("№", f"uni{ord('№'):04X}", v_join(v_stem(x0, 0, x0 + sn, C, fl * 0.5), v_stem(mid - sn, 0, mid, C, fl * 0.5), v_diagonal_bar(x0 + sn * 0.48, C, mid - sn * 0.48, 0, sn * 0.88, cap_flat_y=True), v_ring(mid + 18, C * 0.46, x1, C + OVERSHOOT * 0.4, sn * 0.76, sh * 0.72, k=k), v_rect(mid + 20, C * 0.28, x1, C * 0.28 + sh * 0.72)), a, shear=True)

    # === 8. MATH, LOGIC, ARROWS, SHAPES, SUPER/SUB, BOX, PUA ===
    sw = sh * 0.94
    ym = C * 0.44
    ap_, aa_ = glyphs["A"]
    put_char("∀", "universal", v_transform(ap_, sy=-1.0, cx=aa_ * 0.5, cy=C * 0.5), aa_)
    ep_, ea_ = glyphs["E"]
    put_char("∃", "existential", v_transform(ep_, sx=-1.0, cx=ea_ * 0.5, cy=C * 0.5), ea_)
    ex_p, ex_a = glyphs["existential"]
    put_char("∄", "notexistential", v_join(ex_p, v_diagonal_bar(44, -40, ex_a - 44, C + 40, sw * 0.88)), ex_a)
    x0, x1, a = gbox("∅")
    put_char("∅", "emptyset", v_join(v_ring(x0 + 18, 24, x1 - 18, C - 24, sv * 0.88, sh * 0.88, k=k), v_diagonal_bar(x0 + 8, -32, x1 - 8, C + 32, sw * 0.88)), a)
    dp_, da_ = glyphs["Delta"]
    put_char("∆", "increment", dp_, da_)
    put_char("∇", "gradient", v_transform(dp_, sy=-1.0, cx=da_ * 0.5, cy=C * 0.5), da_)
    x0, x1, a = gbox("∈")
    elem = v_join(v_arc_ribbon((x0 + x1) * 0.5 + 32, ym, (x1 - x0) * 0.55, C * 0.34, sv * 0.88, sh * 0.86, k, 90.0, 270.0, steps=18), v_rect(x0 + sv * 0.4, ym - sw * 0.44, x1 - 12, ym + sw * 0.44))
    put_char("∈", "element", elem, a)
    put_char("∉", "notelement", v_join(elem, v_diagonal_bar(x0 + 36, -12, x1 - 32, C * 0.88, sw * 0.84)), a)
    put_char("∋", "suchthat", v_transform(elem, sx=-1.0, cx=a * 0.5, cy=ym), a)
    put_char("∑", "summation", *glyphs["Sigma"])
    put_char("∏", "product", *glyphs["Pi"])
    x0, x1, a = gbox("√")
    put_char("√", "radical", v_polyline([(x0, C * 0.36), (x0 + (x1 - x0) * 0.28, 0), (x0 + (x1 - x0) * 0.62, C + 30), (x1 + 24, C + 30)], sw * 0.92), a)
    x0, x1, a = gbox("∞")
    cx = (x0 + x1) * 0.5
    ri = (x1 - x0) * 0.27
    ri_y = max(ri * 1.48, C * 0.25)
    put_char("∞", "infinity", v_join(v_ring(x0, ym - ri_y, cx + sv * 0.34, ym + ri_y, sv * 0.66, sh * 0.66, k=k), v_ring(cx - sv * 0.34, ym - ri_y, x1, ym + ri_y, sv * 0.66, sh * 0.66, k=k)), a)
    # Mathematical Script Capital D (𝒟, U+1D49F)
    dx0, dx1, da = gbox("𝒟")
    dw = dx1 - dx0
    put_char("𝒟", "Dscript", v_join(
        v_cubic_ribbon((dx0 + dw * 0.26, C * 0.88), (dx0 + dw * 0.30, C * 0.58), (dx0 + dw * 0.16, C * 0.22), (dx0 + dw * 0.10, C * 0.04), sv * 0.86, sh * 0.72, steps=12, w_start=0.88, w_end=0.78),
        v_cubic_ribbon((dx0 - dw * 0.02, C * 0.76), (dx0 + dw * 0.08, C * 1.04), (dx0 + dw * 0.62, C * 1.08), (dx1 + dw * 0.02, C * 0.62), sv * 0.78, sh * 0.70, steps=14, w_start=0.62, w_end=0.96),
        v_cubic_ribbon((dx1 + dw * 0.02, C * 0.62), (dx1 + dw * 0.04, C * 0.16), (dx0 + dw * 0.56, -OVERSHOOT * 0.8), (dx0 + dw * 0.12, C * 0.02), sv * 0.84, sh * 0.70, steps=14, w_start=0.96, w_end=0.66),
        v_cubic_ribbon((dx0 + dw * 0.12, C * 0.02), (dx0 - dw * 0.04, C * 0.06), (dx0 - dw * 0.04, C * 0.18), (dx0 + dw * 0.06, C * 0.18), sv * 0.56, sh * 0.54, steps=8, w_start=0.68, w_end=0.52),
    ), da, shear=True)
    x0, x1, a = gbox("∧")
    cx = (x0 + x1) * 0.5
    land = v_polyline([(x0 + 18, C * 0.14), (cx, C * 0.78), (x1 - 18, C * 0.14)], sw)
    put_char("∧", "logicaland", land, a)
    put_char("∨", "logicalor", v_transform(land, sy=-1.0, cx=cx, cy=C * 0.46), a)
    put_char("¬", "logicalnot", v_join(v_rect(x0, C * 0.52, x1, C * 0.52 + sw), v_rect(x1 - sv * 0.92, C * 0.24, x1, C * 0.52 + sw)), a)
    cap_s = v_cubic_ribbon((x0 + sv * 0.5, C * 0.12), (x0 + sv * 0.4, C * 0.86), (x1 - sv * 0.4, C * 0.86), (x1 - sv * 0.5, C * 0.12), sv * 0.92, sh * 0.90, steps=16)
    put_char("∩", "intersection", cap_s, a)
    put_char("∪", "union", v_transform(cap_s, sy=-1.0, cx=cx, cy=C * 0.46), a)
    x0, x1, a = gbox("∫")
    cx = (x0 + x1) * 0.5
    put_char("∫", "integral", v_cubic_ribbon((x0 + 16, D + 20), (cx + 12, D - 10), (cx - 12, C + 30), (x1 - 16, C - 10), sv * 0.86, sh * 0.82, steps=20), a)
    x0, x1, a = gbox("≈")
    t1 = v_cubic_ribbon((x0, ym + 85), (x0 + (x1 - x0) * 0.30, ym + 195), (x1 - (x1 - x0) * 0.30, ym + 25), (x1, ym + 135), sv * 0.86, sh * 0.84, steps=14)
    put_char("≈", "approxequal", v_join(t1, v_transform(t1, ty=-175)), a)
    eqp, eqa = glyphs["equal"]
    put_char("≠", "notequal", v_join(eqp, v_diagonal_bar(eqa * 0.22, C * 0.08, eqa * 0.78, C * 0.76, sw * 0.88)), eqa)
    put_char("≡", "equivalence", v_join(v_rect(x0, ym + 115, x1, ym + 115 + sw * 0.90), v_rect(x0, ym - sw * 0.45, x1, ym + sw * 0.45), v_rect(x0, ym - 115 - sw * 0.90, x1, ym - 115)), a)
    le_s = v_join(v_polyline([(x1 - 12, C * 0.76), (x0 + 14, C * 0.52), (x1 - 12, C * 0.28)], sw * 0.94), v_rect(x0 + 12, C * 0.08, x1 - 12, C * 0.08 + sw * 0.94))
    put_char("≤", "lessequal", le_s, a)
    put_char("≥", "greaterequal", v_transform(le_s, sx=-1.0, cx=a * 0.5, cy=ym), a)
    sub_s = v_arc_ribbon((x0 + x1) * 0.5 + 32, ym, (x1 - x0) * 0.55, C * 0.29, sv * 0.88, sh * 0.86, k, 90.0, 270.0, steps=18)
    put_char("⊂", "propersubset", sub_s, a)
    put_char("⊃", "propersuperset", v_transform(sub_s, sx=-1.0, cx=a * 0.5, cy=ym), a)
    put_char("⊄", "notsubset", v_join(sub_s, v_diagonal_bar(x0 + 30, 0, x1 - 24, C * 0.88, sw * 0.84)), a)
    sub_eq = v_join(v_transform(sub_s, ty=46), v_rect(x0 + 14, C * 0.06, x1 - 14, C * 0.06 + sw * 0.90))
    put_char("⊆", "reflexsubset", sub_eq, a)
    put_char("⊇", "reflexsuperset", v_transform(sub_eq, sx=-1.0, cx=a * 0.5, cy=ym), a)
    rop = min((x1 - x0) * 0.48, 220.0)
    cx = a * 0.5
    circ_op = v_ring(cx - rop, ym - rop, cx + rop, ym + rop, sv * 0.82, sh * 0.82, k=0.56)
    put_char("⊕", "circleplus", v_join(circ_op, v_rect(cx - rop + 22, ym - sw * 0.42, cx + rop - 22, ym + sw * 0.42), v_rect(cx - sw * 0.42, ym - rop + 22, cx + sw * 0.42, ym + rop - 22)), a)
    dr = rop * 0.64
    put_char("⊗", "circlemultiply", v_join(circ_op, v_diagonal_bar(cx - dr, ym - dr, cx + dr, ym + dr, sw * 0.82), v_diagonal_bar(cx - dr, ym + dr, cx + dr, ym - dr, sw * 0.82)), a)
    perp_s = v_join(v_rect(x0, C * 0.10, x1, C * 0.10 + sw), v_rect(cx - sv * 0.46, C * 0.10, cx + sv * 0.46, C * 0.80))
    put_char("⊥", "perpendicular", perp_s, a)
    put_char("⊤", "top", v_transform(perp_s, sy=-1.0, cx=cx, cy=C * 0.45), a)
    put_char("⊢", "proves", v_join(v_rect(x0 + 28, C * 0.10, x0 + 28 + sv * 0.92, C * 0.80), v_rect(x0 + 28, ym - sw * 0.46, x1 - 12, ym + sw * 0.46)), a)
    put_char("⊨", "models", v_join(v_rect(x0 + 28, C * 0.10, x0 + 28 + sv * 0.92, C * 0.80), v_rect(x0 + 28, ym + 56, x1 - 12, ym + 56 + sw * 0.88), v_rect(x0 + 28, ym - 56 - sw * 0.88, x1 - 12, ym - 56)), a)

    # Shapes
    x0, x1, a = gbox("□")
    cx = a * 0.5
    ss = min((x1 - x0) * 0.46, 205.0)
    sq_s = v_join(v_rect(cx - ss, ym - ss, cx + ss, ym + ss, False), v_rect(cx - ss + sv * 0.84, ym - ss + sh * 0.84, cx + ss - sv * 0.84, ym + ss - sh * 0.84, True))
    put_char("□", "whitesquare", sq_s, a)
    put_char("◇", "lozenge", v_transform(sq_s, rotate_deg=45, cx=cx, cy=ym), a)
    tri_s = v_join(v_poly([(cx, ym + ss * 1.1), (cx + ss * 1.05, ym - ss * 0.85), (cx - ss * 1.05, ym - ss * 0.85)], False), v_poly([(cx, ym + ss * 0.55), (cx + ss * 0.52, ym - ss * 0.52), (cx - ss * 0.52, ym - ss * 0.52)], True))
    put_char("△", "whitetriangle", tri_s, a)
    put_char("▽", "whitetriangledown", v_transform(tri_s, sy=-1.0, cx=cx, cy=ym), a)
    put_char("○", "whitecircle", v_ring(cx - ss, ym - ss, cx + ss, ym + ss, sv * 0.84, sh * 0.84, k=0.56), a)
    put_char("●", "blackcircle", v_superellipse(cx, ym, ss * 0.90, ss * 0.90, k=0.5523), a)
    put_char("◎", "bullseye", v_join(v_ring(cx - ss, ym - ss, cx + ss, ym + ss, sv * 0.72, sh * 0.72, k=0.56), v_ring(cx - ss * 0.48, ym - ss * 0.48, cx + ss * 0.48, ym + ss * 0.48, sv * 0.66, sh * 0.66, k=0.56)), a)
    put_char("◉", "fisheye", v_join(v_ring(cx - ss, ym - ss, cx + ss, ym + ss, sv * 0.72, sh * 0.72, k=0.56), v_superellipse(cx, ym, ss * 0.44, ss * 0.44, k=0.5523)), a)
    put_char("★", "blackstar", v_poly([(cx + math.cos(math.radians(90 + i * 36)) * (ss * 1.08 if i % 2 == 0 else ss * 0.44), ym + math.sin(math.radians(90 + i * 36)) * (ss * 1.08 if i % 2 == 0 else ss * 0.44)) for i in range(10)]), a)

    # Arrows
    x0, x1, a = gbox("→")
    cx = a * 0.5
    ah = 164.0
    ar_s = v_join(v_rect(x0, ym - sw * 0.45, x1 - sw * 0.6, ym + sw * 0.45), arrow_head(x1, ym, 1, 0, ah, sw * 0.90))
    put_char("→", "arrowright", ar_s, a)
    put_char("←", "arrowleft", v_transform(ar_s, sx=-1.0, cx=cx, cy=ym), a)
    au_s = v_join(v_rect(cx - sv * 0.45, C * 0.06, cx + sv * 0.45, C * 0.86 - sw * 0.5), arrow_head(cx, C * 0.86, 0, 1, ah, sw * 0.90))
    put_char("↑", "arrowup", au_s, a)
    put_char("↓", "arrowdown", v_transform(au_s, sy=-1.0, cx=cx, cy=C * 0.46), a)
    put_char("↔", "arrowboth", v_join(v_rect(x0 + sw * 0.6, ym - sw * 0.45, x1 - sw * 0.6, ym + sw * 0.45), arrow_head(x1, ym, 1, 0, ah * 0.92, sw * 0.88), arrow_head(x0, ym, -1, 0, ah * 0.92, sw * 0.88)), a)
    put_char("↕", "arrowupdn", v_join(v_rect(cx - sv * 0.45, C * 0.12, cx + sv * 0.45, C * 0.80), arrow_head(cx, C * 0.86, 0, 1, ah * 0.92, sw * 0.88), arrow_head(cx, C * 0.06, 0, -1, ah * 0.92, sw * 0.88)), a)
    put_char("⇒", "arrowdblright", v_join(v_rect(x0, ym + 46, x1 - ah * 0.55, ym + 46 + sw * 0.80), v_rect(x0, ym - 46 - sw * 0.80, x1 - ah * 0.55, ym - 46), arrow_head(x1, ym, 1, 0, ah * 1.05, sw * 0.88)), a)
    put_char("⇔", "arrowdblboth", v_join(v_rect(x0 + ah * 0.55, ym + 46, x1 - ah * 0.55, ym + 46 + sw * 0.80), v_rect(x0 + ah * 0.55, ym - 46 - sw * 0.80, x1 - ah * 0.55, ym - 46), arrow_head(x1, ym, 1, 0, ah * 0.96, sw * 0.86), arrow_head(x0, ym, -1, 0, ah * 0.96, sw * 0.86)), a)
    put_char("↦", "mapsto", v_join(v_rect(x0, ym - 110, x0 + sv * 0.88, ym + 110), v_rect(x0, ym - sw * 0.45, x1 - sw * 0.5, ym + sw * 0.45), arrow_head(x1, ym, 1, 0, ah, sw * 0.88)), a)
    put_char("↪", "hookrightarrow", v_join(v_cubic_ribbon((x0 + 96, ym + 135), (x0 - 8, ym + 135), (x0 - 8, ym), (x0 + 96, ym), sv * 0.82, sh * 0.82, steps=12), v_rect(x0 + 86, ym - sw * 0.44, x1 - sw * 0.5, ym + sw * 0.44), arrow_head(x1, ym, 1, 0, ah * 0.94, sw * 0.86)), a)
    lx0, lx1, la = gbox("⟹")
    put_char("⟹", "longarrowdblright", v_join(v_rect(lx0 - 12, ym + 46, lx1 - ah * 0.50, ym + 46 + sw * 0.80), v_rect(lx0 - 12, ym - 46 - sw * 0.80, lx1 - ah * 0.50, ym - 46), arrow_head(lx1 + 8, ym, 1, 0, ah * 1.05, sw * 0.88)), la)
    put_char("⟺", "longarrowdblboth", v_join(v_rect(lx0 + ah * 0.50, ym + 46, lx1 - ah * 0.50, ym + 46 + sw * 0.80), v_rect(lx0 + ah * 0.50, ym - 46 - sw * 0.80, lx1 - ah * 0.50, ym - 46), arrow_head(lx1 + 8, ym, 1, 0, ah * 0.96, sw * 0.86), arrow_head(lx0 - 8, ym, -1, 0, ah * 0.96, sw * 0.86)), la)

    # Superscripts & subscripts
    for ch, gname, src in [("⁰", "zerosuperior", "zero"), ("¹", "onesuperior", "one"), ("²", "twosuperior", "two"), ("³", "threesuperior", "three"), ("⁴", "foursuperior", "four"), ("⁵", "fivesuperior", "five"), ("⁶", "sixsuperior", "six"), ("⁷", "sevensuperior", "seven"), ("⁸", "eightsuperior", "eight"), ("⁹", "ninesuperior", "nine"), ("⁺", "plussuperior", "plus"), ("⁻", "minussuperior", "hyphen"), ("ⁿ", "nsuperior", "n"), ("ⁱ", "isuperior", "i")]:
        sp_, sa_ = glyphs[src]
        adv = spectral_advance(spec, ch)
        put_char(ch, gname, v_transform(sp_, sx=0.54, sy=0.54, tx=(adv - sa_ * 0.54) * 0.5, ty=C * 0.48), adv)
    for ch, gname, src in [("₀", "zeroinferior", "zero"), ("₁", "oneinferior", "one"), ("₂", "twoinferior", "two"), ("₃", "threeinferior", "three"), ("₄", "fourinferior", "four"), ("₅", "fiveinferior", "five"), ("₆", "sixinferior", "six"), ("₇", "seveninferior", "seven"), ("₈", "eightinferior", "eight"), ("₉", "nineinferior", "nine")]:
        sp_, sa_ = glyphs[src]
        adv = spectral_advance(spec, ch)
        put_char(ch, gname, v_transform(sp_, sx=0.54, sy=0.54, tx=(adv - sa_ * 0.54) * 0.5, ty=-140), adv)

    # Box drawing (single)
    bw = spectral_advance(spec, "─")
    bcx = bw * 0.5
    bcy = (ASCENDER + DESCENDER) * 0.5
    hb = max(sh * 0.85, 60.0) * 0.5
    for ch, name, (L, R, U, Dn) in [
        ("─", "SF100000", (True, True, False, False)), ("│", "SF110000", (False, False, True, True)),
        ("┌", "SF010000", (False, True, False, True)), ("┐", "SF030000", (True, False, False, True)),
        ("└", "SF020000", (False, True, True, False)), ("┘", "SF040000", (True, False, True, False)),
        ("├", "SF080000", (False, True, True, True)), ("┤", "SF090000", (True, False, True, True)),
        ("┬", "SF060000", (True, True, False, True)), ("┴", "SF070000", (True, True, True, False)),
        ("┼", "SF050000", (True, True, True, True)),
    ]:
        parts: Shape = v_rect(bcx - hb, bcy - hb, bcx + hb, bcy + hb)
        if L:
            parts.extend(v_rect(0, bcy - hb, bcx + hb, bcy + hb))
        if R:
            parts.extend(v_rect(bcx - hb, bcy - hb, bw, bcy + hb))
        if U:
            parts.extend(v_rect(bcx - hb, bcy - hb, bcx + hb, ASCENDER))
        if Dn:
            parts.extend(v_rect(bcx - hb, DESCENDER, bcx + hb, bcy + hb))
        put_char(ch, name, parts, bw)

    # PUA Emblems
    pa = spectral_advance(spec, "\ue0a0")
    pcx, pcy = pa * 0.5, C * 0.48
    pr = min(pa * 0.40, 235.0)
    v1, v2, v3 = (pcx, pcy + pr), (pcx - pr * 0.88, pcy - pr * 0.56), (pcx + pr * 0.88, pcy - pr * 0.56)
    put_char("\ue0a0", "stoch_triad", v_join(v_diagonal_bar(*v1, *v2, sw * 0.68), v_diagonal_bar(*v2, *v3, sw * 0.68), v_diagonal_bar(*v3, *v1, sw * 0.68), v_superellipse(*v1, pr * 0.24, pr * 0.24, k=0.5523), v_superellipse(*v2, pr * 0.24, pr * 0.24, k=0.5523), v_superellipse(*v3, pr * 0.24, pr * 0.24, k=0.5523)), pa)
    put_char("\ue0a1", "stoch_reticle", v_join(v_ring(pcx - pr * 0.72, pcy - pr * 0.72, pcx + pr * 0.72, pcy + pr * 0.72, sv * 0.72, sh * 0.72, k=k), v_superellipse(pcx, pcy, pr * 0.22, pr * 0.22, k=0.5523), v_rect(pcx - pr * 1.08, pcy - sw * 0.36, pcx - pr * 0.55, pcy + sw * 0.36), v_rect(pcx + pr * 0.55, pcy - sw * 0.36, pcx + pr * 1.08, pcy + sw * 0.36), v_rect(pcx - sw * 0.36, pcy - pr * 1.08, pcx + sw * 0.36, pcy - pr * 0.55), v_rect(pcx - sw * 0.36, pcy + pr * 0.55, pcx + sw * 0.36, pcy + pr * 1.08)), pa)
    put_char("\ue0a2", "stoch_eye", v_join(v_cubic_ribbon((pcx - pr, pcy), (pcx - pr * 0.4, pcy + pr * 0.85), (pcx + pr * 0.4, pcy + pr * 0.85), (pcx + pr, pcy), sv * 0.72, sh * 0.70, steps=14), v_cubic_ribbon((pcx - pr, pcy), (pcx - pr * 0.4, pcy - pr * 0.85), (pcx + pr * 0.4, pcy - pr * 0.85), (pcx + pr, pcy), sv * 0.72, sh * 0.70, steps=14), v_superellipse(pcx, pcy, pr * 0.28, pr * 0.28, k=0.5523)), pa)

    # .notdef
    nd_adv = MONO_ADVANCE if is_mono else int(round(540 * spec.width_scale))
    nd_sw = max(sv * 0.72, 46.0)
    glyphs[".notdef"] = (v_join(v_rect(60, 0, nd_adv - 60, C, False), v_rect(60 + nd_sw, nd_sw, nd_adv - 60 - nd_sw, C - nd_sw, True)), nd_adv)

    return ym, sw
