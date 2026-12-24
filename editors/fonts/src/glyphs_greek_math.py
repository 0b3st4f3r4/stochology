"""Greek alphabet (including polytonic Stochology vowels), Lean 4 / mathematical
logic operators, arrows, super/subscripts, box drawing, and Stochology PUA marks.
"""

from __future__ import annotations

import math

import pathops

from geometry import (
    chamfer_rect,
    circle_path,
    diagonal_bar,
    poly_path,
    rect_path,
    stroke_cubic,
    stroke_polyline,
    subtract,
    superellipse_ring,
    transform_path,
    union_all,
)
from glyphs_diacritics import _accent_path
from metrics import (
    ASCENDER,
    CAP_HEIGHT,
    DESCENDER,
    DESCENDER_DEPTH,
    ITALIC_SLOPE,
    OVERSHOOT,
    StyleSpec,
    X_HEIGHT,
    glyph_advance,
)


def _arrow_head(tx: float, ty: float, dx: float, dy: float, size: float, sw: float) -> pathops.Path:
    """Crisp geometric arrowhead pointing along (dx, dy) with tip at (tx, ty)."""
    L = math.hypot(dx, dy) or 1.0
    ux, uy = dx / L, dy / L
    nx, ny = -uy, ux
    p1 = (tx - ux * size + nx * size * 0.82, ty - uy * size + ny * size * 0.82)
    p2 = (tx - ux * size - nx * size * 0.82, ty - uy * size - ny * size * 0.82)
    return stroke_polyline([p1, (tx, ty), p2], sw * 0.92, join_miter=False)


def build_greek_math_box(
    style: StyleSpec,
    ascii_glyphs: dict[str, tuple[pathops.Path, int]],
) -> tuple[dict[str, tuple[pathops.Path, int]], dict[int, str]]:
    sv = style.stem_v
    sh = style.stem_h
    C = CAP_HEIGHT
    X = X_HEIGHT
    D = DESCENDER_DEPTH
    is_mono = style.is_mono
    is_it = style.is_italic

    glyphs: dict[str, tuple[pathops.Path, int]] = {}
    cmap: dict[int, str] = {}

    def put(ch: str, name: str, path: pathops.Path, adv: int | None = None, shear: bool = False) -> None:
        a = adv if adv is not None else glyph_advance(style, ch)
        p = path
        if shear and is_it and len(p) > 0:
            p = transform_path(p, sx=0.985, shear_x=ITALIC_SLOPE, cx=a * 0.5, cy=X * 0.45)
        glyphs[name] = (p, a)
        cmap[ord(ch)] = name

    def _box(ch: str) -> tuple[float, float, int]:
        a = glyph_advance(style, ch)
        pad = 48.0 if is_mono else 50.0
        return pad, a - pad, a

    # 1. Greek Uppercase Α-Ω
    for ch, gname, src in [
        ("Α", "Alpha", "A"), ("Β", "Beta", "B"), ("Ε", "Epsilon", "E"),
        ("Ζ", "Zeta", "Z"), ("Η", "Eta", "H"), ("Ι", "Iota", "I"),
        ("Κ", "Kappa", "K"), ("Μ", "Mu", "M"), ("Ν", "Nu", "N"),
        ("Ο", "Omicron", "O"), ("Ρ", "Rho", "P"), ("Τ", "Tau", "T"),
        ("Υ", "Upsilon", "Y"), ("Χ", "Chi", "X"),
    ]:
        p, a = ascii_glyphs[src]
        put(ch, gname, p, a)

    x0, x1, a = _box("Γ")
    put("Γ", "Gamma", union_all([rect_path(x0, 0, x0 + sv, C), rect_path(x0, C - sh, x1, C)]), a, shear=True)

    x0, x1, a = _box("Δ")
    cx = (x0 + x1) * 0.5
    put("Δ", "Delta", union_all([
        diagonal_bar(x0, 0, cx, C, sv * 0.96, cap_flat_y=True),
        diagonal_bar(x1, 0, cx, C, sv * 0.96, cap_flat_y=True),
        rect_path(x0, 0, x1, sh),
    ]), a, shear=True)

    x0, x1, a = _box("Θ")
    put("Θ", "Theta", union_all([
        superellipse_ring(x0, -OVERSHOOT, x1, C + OVERSHOOT, sv, sh, k=0.60),
        rect_path(x0 + sv * 1.1, C * 0.50 - sh * 0.48, x1 - sv * 1.1, C * 0.50 + sh * 0.48),
    ]), a, shear=True)

    x0, x1, a = _box("Λ")
    cx = (x0 + x1) * 0.5
    put("Λ", "Lambda", union_all([
        diagonal_bar(x0, 0, cx, C, sv * 0.98, cap_flat_y=True),
        diagonal_bar(x1, 0, cx, C, sv * 0.98, cap_flat_y=True),
    ]), a, shear=True)

    x0, x1, a = _box("Ξ")
    put("Ξ", "Xi", union_all([
        rect_path(x0, C - sh, x1, C),
        rect_path(x0 + 36, C * 0.50 - sh * 0.48, x1 - 36, C * 0.50 + sh * 0.48),
        rect_path(x0, 0, x1, sh),
    ]), a, shear=True)

    x0, x1, a = _box("Π")
    put("Π", "Pi", union_all([
        rect_path(x0, 0, x0 + sv, C),
        rect_path(x1 - sv, 0, x1, C),
        rect_path(x0, C - sh, x1, C),
    ]), a, shear=True)

    x0, x1, a = _box("Σ")
    put("Σ", "Sigma", union_all([
        rect_path(x0, C - sh, x1, C),
        rect_path(x0, 0, x1, sh),
        diagonal_bar(x0 + 10, C - sh * 0.3, (x0 + x1) * 0.56, C * 0.50, sv * 0.94, cap_flat_y=True),
        diagonal_bar((x0 + x1) * 0.56, C * 0.50, x0 + 10, sh * 0.3, sv * 0.94, cap_flat_y=True),
    ]), a, shear=True)

    x0, x1, a = _box("Φ")
    cx = (x0 + x1) * 0.5
    put("Φ", "Phi", union_all([
        rect_path(cx - sv * 0.5, 0, cx + sv * 0.5, C),
        superellipse_ring(x0, C * 0.16, x1, C * 0.84, sv * 0.92, sh * 0.90, k=0.58),
    ]), a, shear=True)

    x0, x1, a = _box("Ψ")
    cx = (x0 + x1) * 0.5
    put("Ψ", "Psi", union_all([
        rect_path(cx - sv * 0.5, 0, cx + sv * 0.5, C),
        stroke_cubic((x0 + sv * 0.45, C), (x0 + sv * 0.35, C * 0.32), (x1 - sv * 0.35, C * 0.32), (x1 - sv * 0.45, C), sv * 0.92, sh * 0.90),
    ]), a, shear=True)

    x0, x1, a = _box("Ω")
    ring_om = superellipse_ring(x0 + 6, C * 0.10, x1 - 6, C + OVERSHOOT, sv * 0.96, sh * 0.94, k=0.58)
    cut_om = rect_path((x0 + x1) * 0.5 - (x1 - x0) * 0.16, -20, (x0 + x1) * 0.5 + (x1 - x0) * 0.16, C * 0.32)
    put("Ω", "Omega", union_all([
        subtract(ring_om, [cut_om]),
        rect_path(x0, 0, (x0 + x1) * 0.5 - (x1 - x0) * 0.10, sh),
        rect_path((x0 + x1) * 0.5 + (x1 - x0) * 0.10, 0, x1, sh),
    ]), a, shear=True)

    # 2. Greek Lowercase α-ω (+ final sigma ς)
    put("ο", "omicron", *ascii_glyphs["o"])
    put("ν", "nu", *ascii_glyphs["v"])
    put("κ", "kappa", *ascii_glyphs["k"])

    from geometry import clip_rect

    x0, x1, a = _box("α")
    put("α", "alpha", union_all([
        superellipse_ring(x0, -OVERSHOOT, x1 - sv * 0.55, X + OVERSHOOT, sv * 0.90, sh * 0.88, k=0.58),
        clip_rect(diagonal_bar(x1 - sv * 0.12, X, x1 - sv * 0.95, 0, sv * 0.84, cap_flat_y=True), x1 - sv * 1.4, 0, x1 + 8, X),
        clip_rect(diagonal_bar(x1 - sv * 0.88, X * 0.45, x1 + 4, 0, sv * 0.82, cap_flat_y=True), x1 - sv * 1.2, 0, x1 + 12, X * 0.50),
    ]), a, shear=True)

    x0, x1, a = _box("β")
    put("β", "beta", union_all([
        rect_path(x0, D, x0 + sv * 0.94, C),
        superellipse_ring(x0 + sv * 0.10, X * 0.56, x1 - 24, C + OVERSHOOT, sv * 0.88, sh * 0.86, k=0.58),
        superellipse_ring(x0 + sv * 0.10, -OVERSHOOT, x1, X * 0.64, sv * 0.92, sh * 0.90, k=0.58),
    ]), a, shear=True)

    x0, x1, a = _box("γ")
    cx = (x0 + x1) * 0.5
    put("γ", "gamma", union_all([
        diagonal_bar(x0, X, cx + 10, D, sv * 0.90, cap_flat_y=True),
        diagonal_bar(x1, X, cx - 10, D, sv * 0.90, cap_flat_y=True),
    ]), a, shear=True)

    x0, x1, a = _box("δ")
    put("δ", "delta", union_all([
        superellipse_ring(x0, -OVERSHOOT, x1, X + OVERSHOOT * 0.5, sv * 0.94, sh * 0.90, k=0.60),
        stroke_cubic((x1 - sv * 0.55, X * 0.78), (x0 + 20, C * 0.82), (x0 + 50, C + OVERSHOOT), (x1 - 22, C * 0.92), sv * 0.92, sh * 0.88),
    ]), a, shear=True)

    x0, x1, a = _box("ε")
    ep_ring = superellipse_ring(x0, -OVERSHOOT, x1, X + OVERSHOOT, sv * 0.90, sh * 0.88, k=0.58)
    ep_open = subtract(ep_ring, [rect_path((x0 + x1) * 0.54, X * 0.22, x1 + 20, X * 0.78)])
    put("ε", "epsilon", union_all([
        ep_open,
        rect_path(x0 + sv * 0.4, X * 0.50 - sh * 0.42, (x0 + x1) * 0.72, X * 0.50 + sh * 0.42),
    ]), a, shear=True)

    x0, x1, a = _box("ζ")
    put("ζ", "zeta", union_all([
        rect_path(x0 + 10, C - sh * 0.90, x1, C),
        stroke_cubic((x1 - 16, C - sh * 0.4), (x0 - 12, C * 0.48), (x0, -10), (x1 - 24, 16), sv * 0.90, sh * 0.88),
        stroke_cubic((x1 - 24, 16), (x1 + 8, 12), (x1 - 10, D), (x0 + 60, D), sv * 0.88, sh * 0.86),
    ]), a, shear=True)

    x0, x1, a = _box("η")
    n_p, n_a = ascii_glyphs["n"]
    put("η", "eta", union_all([
        transform_path(n_p, tx=(a - n_a) * 0.5),
        rect_path(x1 - sv, D, x1, X * 0.45),
    ]), a)

    x0, x1, a = _box("θ")
    put("θ", "theta", union_all([
        superellipse_ring(x0 + 16, -OVERSHOOT, x1 - 16, C + OVERSHOOT, sv * 0.92, sh * 0.90, k=0.58),
        rect_path(x0 + 16 + sv * 0.4, C * 0.50 - sh * 0.46, x1 - 16 - sv * 0.4, C * 0.50 + sh * 0.46),
    ]), a, shear=True)

    x0, x1, a = _box("ι")
    cx = (x0 + x1) * 0.5
    put("ι", "iota", union_all([
        rect_path(cx - sv * 0.48, sh * 0.8, cx + sv * 0.48, X),
        stroke_cubic((cx, sh * 1.4), (cx, -OVERSHOOT + sh * 0.4), (cx + 75, -OVERSHOOT + sh * 0.4), (x1 - 10, sh * 0.55), sv * 0.92, sh * 0.88),
    ]), a, shear=True)

    x0, x1, a = _box("λ")
    put("λ", "lambda", union_all([
        diagonal_bar(x0 + 28, C, x1, 0, sv * 0.94, cap_flat_y=True),
        diagonal_bar((x0 + x1) * 0.52, C * 0.52, x0, 0, sv * 0.94, cap_flat_y=True),
    ]), a, shear=True)

    x0, x1, a = _box("μ")
    u_p, u_a = ascii_glyphs["u"]
    put("μ", "mu", union_all([
        transform_path(u_p, tx=(a - u_a) * 0.5),
        rect_path(x0, D, x0 + sv, X * 0.50),
    ]), a)

    x0, x1, a = _box("ξ")
    put("ξ", "xi", union_all([
        rect_path(x0 + 14, C - sh * 0.86, x1 - 6, C),
        stroke_cubic((x1 - 24, C - sh * 0.4), (x0, C * 0.72), (x0 + 10, X * 0.82), (x1 - 44, X * 0.80), sv * 0.86, sh * 0.82),
        stroke_cubic((x1 - 44, X * 0.80), (x0 - 10, X * 0.52), (x0, 0), (x1 - 24, 18), sv * 0.88, sh * 0.84),
        stroke_cubic((x1 - 24, 18), (x1 + 6, 10), (x1 - 10, D), (x0 + 60, D), sv * 0.86, sh * 0.82),
    ]), a, shear=True)

    x0, x1, a = _box("π")
    put("π", "pi", union_all([
        rect_path(x0 - 12, X - sh, x1 + 12, X),
        rect_path(x0 + 48, 0, x0 + 48 + sv * 0.94, X),
        rect_path(x1 - 48 - sv * 0.94, 0, x1 - 48, X),
    ]), a, shear=True)

    put("ρ", "rho", *ascii_glyphs["p"])

    x0, x1, a = _box("σ")
    put("σ", "sigma", union_all([
        superellipse_ring(x0, -OVERSHOOT, x1 - 36, X + OVERSHOOT, sv * 0.94, sh * 0.92, k=0.60),
        rect_path((x0 + x1) * 0.45, X - sh * 0.94, x1 + 16, X),
    ]), a, shear=True)

    x0, x1, a = _box("ς")
    put("ς", "sigma1", union_all([
        stroke_cubic((x1 - 12, X * 0.88), (x0, X + OVERSHOOT), (x0, 0), (x1 - 28, 22), sv * 0.92, sh * 0.90),
        stroke_cubic((x1 - 28, 22), (x1 + 8, 12), (x1 - 10, D), (x0 + 55, D), sv * 0.90, sh * 0.88),
    ]), a, shear=True)

    x0, x1, a = _box("τ")
    cx = (x0 + x1) * 0.5
    put("τ", "tau", union_all([
        rect_path(x0, X - sh, x1, X),
        rect_path(cx - sv * 0.48, 0, cx + sv * 0.48, X),
    ]), a, shear=True)

    x0, x1, a = _box("υ")
    put("υ", "upsilon", stroke_cubic(
        (x0 + sv * 0.45, X), (x0 + sv * 0.30, -OVERSHOOT),
        (x1 - sv * 0.30, -OVERSHOOT), (x1 - sv * 0.45, X),
        sv * 0.94, sh * 0.92,
    ), a, shear=True)

    x0, x1, a = _box("φ")
    cx = (x0 + x1) * 0.5
    put("φ", "phi", union_all([
        superellipse_ring(x0, -OVERSHOOT, x1, X + OVERSHOOT, sv * 0.92, sh * 0.90, k=0.58),
        rect_path(cx - sv * 0.46, D, cx + sv * 0.46, X + 52),
    ]), a, shear=True)

    x0, x1, a = _box("χ")
    put("χ", "chi", union_all([
        diagonal_bar(x0, X, x1, D, sv * 0.92, cap_flat_y=True),
        diagonal_bar(x1, X, x0, D, sv * 0.92, cap_flat_y=True),
    ]), a, shear=True)

    x0, x1, a = _box("ψ")
    cx = (x0 + x1) * 0.5
    put("ψ", "psi", union_all([
        rect_path(cx - sv * 0.46, D, cx + sv * 0.46, X + 45),
        stroke_cubic((x0 + sv * 0.42, X), (x0 + sv * 0.28, -OVERSHOOT), (x1 - sv * 0.28, -OVERSHOOT), (x1 - sv * 0.42, X), sv * 0.90, sh * 0.88),
    ]), a, shear=True)

    x0, x1, a = _box("ω")
    cx = (x0 + x1) * 0.5
    put("ω", "omega", union_all([
        stroke_cubic((x0 + sv * 0.38, X), (x0 + sv * 0.16, -OVERSHOOT), (cx - sv * 0.18, -OVERSHOOT), (cx, X * 0.56), sv * 0.86, sh * 0.84),
        stroke_cubic((cx, X * 0.56), (cx + sv * 0.18, -OVERSHOOT), (x1 - sv * 0.16, -OVERSHOOT), (x1 - sv * 0.38, X), sv * 0.86, sh * 0.84),
    ]), a, shear=True)

    # Polytonic Greek vowels for Stochology terms (stókhos, télos, skopós, kairós, sēmeîa, lógos)
    for ch, gname, base_g, kind in [
        ("ά", "alphatonos", "alpha", "acute"),
        ("έ", "epsilontonos", "epsilon", "acute"),
        ("ή", "etatonos", "eta", "acute"),
        ("ί", "iotatonos", "iota", "acute"),
        ("ό", "omicrontonos", "omicron", "acute"),
        ("ύ", "upsilontonos", "upsilon", "acute"),
        ("ώ", "omegatonos", "omega", "acute"),
        ("Ά", "Alphatonos", "Alpha", "acute"),
        ("Έ", "Epsilontonos", "Epsilon", "acute"),
        ("Ή", "Etatonos", "Eta", "acute"),
        ("Ί", "Iotatonos", "Iota", "acute"),
        ("Ό", "Omicrontonos", "Omicron", "acute"),
        ("Ύ", "Upsilontonos", "Upsilon", "acute"),
        ("Ώ", "Omegatonos", "Omega", "acute"),
        ("ᾶ", "alphaperispomeni", "alpha", "tilde"),
        ("ῆ", "etaperispomeni", "eta", "tilde"),
        ("ῖ", "iotaperispomeni", "iota", "tilde"),
        ("ῦ", "upsilonperispomeni", "upsilon", "tilde"),
        ("ῶ", "omegaperispomeni", "omega", "tilde"),
        ("Ὁ", "Omicronrough", "Omicron", "rough"),
        ("ὁ", "omicronrough", "omicron", "rough"),
        ("ὀ", "omicronsmooth", "omicron", "smooth"),
        ("ἡ", "etarough", "eta", "rough"),
        ("ὲ", "epsilongrave", "epsilon", "grave"),
        ("ὸ", "omicrongrave", "omicron", "grave"),
    ]:
        bp, ba = glyphs[base_g]
        is_cap = ch.isupper()
        ym = (CAP_HEIGHT if is_cap else X) + (54 if ch == "Ὁ" else 68)
        sx_it = ((ym - X * 0.45) * ITALIC_SLOPE) if is_it else 0.0
        cx_g = (ba * 0.28 if (ch == "Ὁ" and not is_mono) else ba * 0.5) + sx_it
        put(ch, gname, union_all([bp, _accent_path(kind, cx_g, ym, sv, sh)]), ba)

    # 3. Lean 4 & Mathematical Logic Operators
    sw = sh * 0.94
    ym = C * 0.44

    ap, aa = ascii_glyphs["A"]
    put("∀", "universal", transform_path(ap, sy=-1.0, cx=aa * 0.5, cy=C * 0.5), aa)

    ep, ea = ascii_glyphs["E"]
    put("∃", "existential", transform_path(ep, sx=-1.0, cx=ea * 0.5, cy=C * 0.5), ea)

    ex_p, ex_a = glyphs["existential"]
    put("∄", "notexistential", union_all([ex_p, diagonal_bar(44, -40, ex_a - 44, C + 40, sw * 0.88)]), ex_a)

    x0, x1, a = _box("∅")
    put("∅", "emptyset", union_all([
        superellipse_ring(x0 + 18, 24, x1 - 18, C - 24, sv * 0.88, sh * 0.88, k=0.56),
        diagonal_bar(x0 + 8, -32, x1 - 8, C + 32, sw * 0.88),
    ]), a)

    dp, da = glyphs["Delta"]
    put("∆", "increment", dp, da)
    put("∇", "gradient", transform_path(dp, sy=-1.0, cx=da * 0.5, cy=C * 0.5), da)

    x0, x1, a = _box("∈")
    elem_ring = superellipse_ring(x0, C * 0.10, x1 + (x1 - x0) * 0.55, C * 0.78, sv * 0.88, sh * 0.86, k=0.60)
    elem_arc = clip_rect(elem_ring, x0 - 4, C * 0.08, x1 - 8, C * 0.80)
    elem = union_all([
        elem_arc,
        rect_path(x0 + sv * 0.4, ym - sw * 0.44, x1 - 10, ym + sw * 0.44),
    ])
    put("∈", "element", elem, a)
    put("∉", "notelement", union_all([elem, diagonal_bar(x0 + 36, -12, x1 - 32, C * 0.88, sw * 0.84)]), a)
    put("∋", "suchthat", transform_path(elem, sx=-1.0, cx=a * 0.5, cy=ym), a)

    put("∑", "summation", *glyphs["Sigma"])
    put("∏", "product", *glyphs["Pi"])

    x0, x1, a = _box("√")
    put("√", "radical", stroke_polyline([
        (x0, C * 0.36), (x0 + (x1 - x0) * 0.28, 0),
        (x0 + (x1 - x0) * 0.62, C + 30), (x1 + 24, C + 30),
    ], sw * 0.92, join_miter=False), a)

    x0, x1, a = _box("∞")
    cx = (x0 + x1) * 0.5
    r_inf = (x1 - x0) * 0.27
    r_inf_y = max(r_inf * 1.48, C * 0.25)
    put("∞", "infinity", union_all([
        superellipse_ring(x0, ym - r_inf_y, cx + sv * 0.34, ym + r_inf_y, sv * 0.66, sh * 0.66, k=0.58),
        superellipse_ring(cx - sv * 0.34, ym - r_inf_y, x1, ym + r_inf_y, sv * 0.66, sh * 0.66, k=0.58),
    ]), a)

    # Mathematical Script Capital D (𝒟, U+1D49F)
    dx0, dx1, da = _box("𝒟")
    dw = dx1 - dx0
    put("𝒟", "Dscript", union_all([
        stroke_cubic((dx0 + dw * 0.26, C * 0.88), (dx0 + dw * 0.30, C * 0.58), (dx0 + dw * 0.16, C * 0.22), (dx0 + dw * 0.10, C * 0.04), sv * 0.84, sh * 0.72),
        stroke_cubic((dx0 - dw * 0.02, C * 0.76), (dx0 + dw * 0.08, C * 1.04), (dx0 + dw * 0.62, C * 1.08), (dx1 + dw * 0.02, C * 0.62), sv * 0.78, sh * 0.70),
        stroke_cubic((dx1 + dw * 0.02, C * 0.62), (dx1 + dw * 0.04, C * 0.16), (dx0 + dw * 0.56, -OVERSHOOT * 0.8), (dx0 + dw * 0.12, C * 0.02), sv * 0.84, sh * 0.70),
        stroke_cubic((dx0 + dw * 0.12, C * 0.02), (dx0 - dw * 0.04, C * 0.06), (dx0 - dw * 0.04, C * 0.18), (dx0 + dw * 0.06, C * 0.18), sv * 0.56, sh * 0.54),
    ]), da, shear=True)

    x0, x1, a = _box("∧")
    cx = (x0 + x1) * 0.5
    land = stroke_polyline([(x0 + 18, C * 0.14), (cx, C * 0.78), (x1 - 18, C * 0.14)], sw, join_miter=False)
    put("∧", "logicaland", land, a)
    put("∨", "logicalor", transform_path(land, sy=-1.0, cx=cx, cy=C * 0.46), a)
    put("¬", "logicalnot", union_all([
        rect_path(x0, C * 0.52, x1, C * 0.52 + sw),
        rect_path(x1 - sv * 0.92, C * 0.24, x1, C * 0.52 + sw),
    ]), a)

    cap_p = stroke_cubic((x0 + sv * 0.5, C * 0.12), (x0 + sv * 0.4, C * 0.86), (x1 - sv * 0.4, C * 0.86), (x1 - sv * 0.5, C * 0.12), sv * 0.92, sh * 0.90)
    put("∩", "intersection", cap_p, a)
    put("∪", "union", transform_path(cap_p, sy=-1.0, cx=cx, cy=C * 0.46), a)

    x0, x1, a = _box("∫")
    cx = (x0 + x1) * 0.5
    put("∫", "integral", union_all([
        rect_path(cx - sv * 0.44, D * 0.35, cx + sv * 0.44, C - 30),
        superellipse_ring(cx - sv * 0.44, C - 110, x1, C + 65, sv * 0.82, sh * 0.78, k=0.58)
        if False else clip_rect(superellipse_ring(cx - sv * 0.44, C - 150, x1 + 10, C + 75, sv * 0.82, sh * 0.78, k=0.58), cx - sv * 0.44, C - 35, x1 + 12, C + 80),
        clip_rect(superellipse_ring(x0 - 10, D - 10, cx + sv * 0.44, D + 210, sv * 0.82, sh * 0.78, k=0.58), x0 - 12, D - 15, cx + sv * 0.44, D + 95),
    ]), a)

    x0, x1, a = _box("≈")
    t1 = stroke_cubic((x0, ym + 85), (x0 + (x1 - x0) * 0.30, ym + 195), (x1 - (x1 - x0) * 0.30, ym + 25), (x1, ym + 135), sv * 0.86, sh * 0.84)
    t2 = transform_path(t1, ty=-175)
    put("≈", "approxequal", union_all([t1, t2]), a)

    eq_p, eq_a = ascii_glyphs["equal"]
    put("≠", "notequal", union_all([eq_p, diagonal_bar(eq_a * 0.22, C * 0.08, eq_a * 0.78, C * 0.76, sw * 0.88)]), eq_a)
    put("≡", "equivalence", union_all([
        rect_path(x0, ym + 115, x1, ym + 115 + sw * 0.90),
        rect_path(x0, ym - sw * 0.45, x1, ym + sw * 0.45),
        rect_path(x0, ym - 115 - sw * 0.90, x1, ym - 115),
    ]), a)

    le_p = union_all([
        stroke_polyline([(x1 - 12, C * 0.76), (x0 + 14, C * 0.52), (x1 - 12, C * 0.28)], sw * 0.94, join_miter=False),
        rect_path(x0 + 12, C * 0.08, x1 - 12, C * 0.08 + sw * 0.94),
    ])
    put("≤", "lessequal", le_p, a)
    put("≥", "greaterequal", transform_path(le_p, sx=-1.0, cx=a * 0.5, cy=ym), a)

    sub_ring = superellipse_ring(x0, C * 0.16, x1 + (x1 - x0) * 0.55, C * 0.74, sv * 0.88, sh * 0.86, k=0.60)
    sub_c = clip_rect(sub_ring, x0 - 4, C * 0.14, x1 - 12, C * 0.76)
    put("⊂", "propersubset", sub_c, a)
    put("⊃", "propersuperset", transform_path(sub_c, sx=-1.0, cx=a * 0.5, cy=ym), a)
    put("⊄", "notsubset", union_all([sub_c, diagonal_bar(x0 + 30, 0, x1 - 24, C * 0.88, sw * 0.84)]), a)
    sub_eq = union_all([
        transform_path(sub_c, ty=46),
        rect_path(x0 + 14, C * 0.06, x1 - 14, C * 0.06 + sw * 0.90),
    ])
    put("⊆", "reflexsubset", sub_eq, a)
    put("⊇", "reflexsuperset", transform_path(sub_eq, sx=-1.0, cx=a * 0.5, cy=ym), a)

    r_op = min((x1 - x0) * 0.48, 225.0)
    cx = a * 0.5
    circ_op = superellipse_ring(cx - r_op, ym - r_op, cx + r_op, ym + r_op, sv * 0.82, sh * 0.82, k=0.56)
    put("⊕", "circleplus", union_all([
        circ_op,
        rect_path(cx - r_op + 22, ym - sw * 0.42, cx + r_op - 22, ym + sw * 0.42),
        rect_path(cx - sw * 0.42, ym - r_op + 22, cx + sw * 0.42, ym + r_op - 22),
    ]), a)
    d_r = r_op * 0.64
    put("⊗", "circlemultiply", union_all([
        circ_op,
        diagonal_bar(cx - d_r, ym - d_r, cx + d_r, ym + d_r, sw * 0.82),
        diagonal_bar(cx - d_r, ym + d_r, cx + d_r, ym - d_r, sw * 0.82),
    ]), a)

    perp_p = union_all([
        rect_path(x0, C * 0.10, x1, C * 0.10 + sw),
        rect_path(cx - sv * 0.46, C * 0.10, cx + sv * 0.46, C * 0.80),
    ])
    put("⊥", "perpendicular", perp_p, a)
    put("⊤", "top", transform_path(perp_p, sy=-1.0, cx=cx, cy=C * 0.45), a)
    put("⊢", "proves", union_all([
        rect_path(x0 + 28, C * 0.10, x0 + 28 + sv * 0.92, C * 0.80),
        rect_path(x0 + 28, ym - sw * 0.46, x1 - 12, ym + sw * 0.46),
    ]), a)
    put("⊨", "models", union_all([
        rect_path(x0 + 28, C * 0.10, x0 + 28 + sv * 0.92, C * 0.80),
        rect_path(x0 + 28, ym + 56, x1 - 12, ym + 56 + sw * 0.88),
        rect_path(x0 + 28, ym - 56 - sw * 0.88, x1 - 12, ym - 56),
    ]), a)

    # Geometric shapes: □ ◇ △ ▽ ○ ● ◎ ◉ ★
    x0, x1, a = _box("□")
    cx = a * 0.5
    s = min((x1 - x0) * 0.46, 210.0)
    sq_out = rect_path(cx - s, ym - s, cx + s, ym + s)
    sq_in = rect_path(cx - s + sv * 0.84, ym - s + sh * 0.84, cx + s - sv * 0.84, ym + s - sh * 0.84)
    put("□", "whitesquare", subtract(sq_out, [sq_in]), a)
    put("◇", "lozenge", transform_path(subtract(sq_out, [sq_in]), rotate_deg=45, cx=cx, cy=ym), a)
    tri_o = poly_path([(cx, ym + s * 1.1), (cx + s * 1.05, ym - s * 0.85), (cx - s * 1.05, ym - s * 0.85)])
    tri_i = poly_path([(cx, ym + s * 0.55), (cx + s * 0.52, ym - s * 0.52), (cx - s * 0.52, ym - s * 0.52)])
    tri_p = subtract(tri_o, [tri_i])
    put("△", "whitetriangle", tri_p, a)
    put("▽", "whitetriangledown", transform_path(tri_p, sy=-1.0, cx=cx, cy=ym), a)
    put("○", "whitecircle", superellipse_ring(cx - s, ym - s, cx + s, ym + s, sv * 0.84, sh * 0.84, k=0.56), a)
    put("●", "blackcircle", circle_path(cx, ym, s * 0.90), a)
    put("◎", "bullseye", union_all([
        superellipse_ring(cx - s, ym - s, cx + s, ym + s, sv * 0.72, sh * 0.72, k=0.56),
        superellipse_ring(cx - s * 0.48, ym - s * 0.48, cx + s * 0.48, ym + s * 0.48, sv * 0.66, sh * 0.66, k=0.56),
    ]), a)
    put("◉", "fisheye", union_all([
        superellipse_ring(cx - s, ym - s, cx + s, ym + s, sv * 0.72, sh * 0.72, k=0.56),
        circle_path(cx, ym, s * 0.44),
    ]), a)
    star_pts = []
    for i in range(10):
        ang = math.radians(90 + i * 36)
        rr = s * 1.08 if i % 2 == 0 else s * 0.44
        star_pts.append((cx + math.cos(ang) * rr, ym + math.sin(ang) * rr))
    put("★", "blackstar", poly_path(star_pts), a)

    # Arrows: ← ↑ → ↓ ↔ ↕ ⇒ ⇔ ↦ ↪ ⟹ ⟺
    x0, x1, a = _box("→")
    cx = a * 0.5
    ah = 164.0
    put("→", "arrowright", union_all([
        rect_path(x0, ym - sw * 0.45, x1 - sw * 0.6, ym + sw * 0.45),
        _arrow_head(x1, ym, 1, 0, ah, sw * 0.90),
    ]), a)
    put("←", "arrowleft", transform_path(glyphs["arrowright"][0], sx=-1.0, cx=cx, cy=ym), a)
    put("↑", "arrowup", union_all([
        rect_path(cx - sv * 0.45, C * 0.06, cx + sv * 0.45, C * 0.86 - sw * 0.5),
        _arrow_head(cx, C * 0.86, 0, 1, ah, sw * 0.90),
    ]), a)
    put("↓", "arrowdown", transform_path(glyphs["arrowup"][0], sy=-1.0, cx=cx, cy=C * 0.46), a)
    put("↔", "arrowboth", union_all([
        rect_path(x0 + sw * 0.6, ym - sw * 0.45, x1 - sw * 0.6, ym + sw * 0.45),
        _arrow_head(x1, ym, 1, 0, ah * 0.92, sw * 0.88),
        _arrow_head(x0, ym, -1, 0, ah * 0.92, sw * 0.88),
    ]), a)
    put("↕", "arrowupdn", union_all([
        rect_path(cx - sv * 0.45, C * 0.12, cx + sv * 0.45, C * 0.80),
        _arrow_head(cx, C * 0.86, 0, 1, ah * 0.92, sw * 0.88),
        _arrow_head(cx, C * 0.06, 0, -1, ah * 0.92, sw * 0.88),
    ]), a)

    put("⇒", "arrowdblright", union_all([
        rect_path(x0, ym + 46, x1 - ah * 0.55, ym + 46 + sw * 0.80),
        rect_path(x0, ym - 46 - sw * 0.80, x1 - ah * 0.55, ym - 46),
        _arrow_head(x1, ym, 1, 0, ah * 1.05, sw * 0.88),
    ]), a)
    put("⇔", "arrowdblboth", union_all([
        rect_path(x0 + ah * 0.55, ym + 46, x1 - ah * 0.55, ym + 46 + sw * 0.80),
        rect_path(x0 + ah * 0.55, ym - 46 - sw * 0.80, x1 - ah * 0.55, ym - 46),
        _arrow_head(x1, ym, 1, 0, ah * 0.96, sw * 0.86),
        _arrow_head(x0, ym, -1, 0, ah * 0.96, sw * 0.86),
    ]), a)
    put("↦", "mapsto", union_all([
        rect_path(x0, ym - 110, x0 + sv * 0.88, ym + 110),
        rect_path(x0, ym - sw * 0.45, x1 - sw * 0.5, ym + sw * 0.45),
        _arrow_head(x1, ym, 1, 0, ah, sw * 0.88),
    ]), a)
    put("↪", "hookrightarrow", union_all([
        stroke_cubic((x0 + 96, ym + 135), (x0 - 8, ym + 135), (x0 - 8, ym), (x0 + 96, ym), sv * 0.82, sh * 0.82),
        rect_path(x0 + 86, ym - sw * 0.44, x1 - sw * 0.5, ym + sw * 0.44),
        _arrow_head(x1, ym, 1, 0, ah * 0.94, sw * 0.86),
    ]), a)

    lx0, lx1, la = _box("⟹")
    put("⟹", "longarrowdblright", union_all([
        rect_path(lx0 - 14, ym + 46, lx1 - ah * 0.50, ym + 46 + sw * 0.80),
        rect_path(lx0 - 14, ym - 46 - sw * 0.80, lx1 - ah * 0.50, ym - 46),
        _arrow_head(lx1 + 8, ym, 1, 0, ah * 1.05, sw * 0.88),
    ]), la)
    put("⟺", "longarrowdblboth", union_all([
        rect_path(lx0 + ah * 0.50, ym + 46, lx1 - ah * 0.50, ym + 46 + sw * 0.80),
        rect_path(lx0 + ah * 0.50, ym - 46 - sw * 0.80, lx1 - ah * 0.50, ym - 46),
        _arrow_head(lx1 + 8, ym, 1, 0, ah * 0.96, sw * 0.86),
        _arrow_head(lx0 - 8, ym, -1, 0, ah * 0.96, sw * 0.86),
    ]), la)

    ds = max(sv * 0.94, 62.0)
    put("⋯", "midellipsis", union_all([
        chamfer_rect(a * f - ds * 0.5, ym - ds * 0.5, a * f + ds * 0.5, ym + ds * 0.5, ds * 0.24)
        for f in (0.18, 0.50, 0.82)
    ]), a)
    put("⋮", "vertellipsis", union_all([
        chamfer_rect(a * 0.5 - ds * 0.5, y - ds * 0.5, a * 0.5 + ds * 0.5, y + ds * 0.5, ds * 0.24)
        for y in (C * 0.14, C * 0.46, C * 0.78)
    ]), a)
    put("⋱", "diagellipsis", union_all([
        chamfer_rect(a * fx - ds * 0.5, y - ds * 0.5, a * fx + ds * 0.5, y + ds * 0.5, ds * 0.24)
        for fx, y in ((0.22, C * 0.76), (0.50, C * 0.46), (0.78, C * 0.16))
    ]), a)

    # 4. Superscripts & Subscripts
    for ch, gname, src in [
        ("⁰", "zerosuperior", "zero"), ("¹", "onesuperior", "one"), ("²", "twosuperior", "two"),
        ("³", "threesuperior", "three"), ("⁴", "foursuperior", "four"), ("⁵", "fivesuperior", "five"),
        ("⁶", "sixsuperior", "six"), ("⁷", "sevensuperior", "seven"), ("⁸", "eightsuperior", "eight"),
        ("⁹", "ninesuperior", "nine"), ("⁺", "plussuperior", "plus"), ("⁻", "minussuperior", "hyphen"),
        ("ⁿ", "nsuperior", "n"), ("ⁱ", "isuperior", "i"),
    ]:
        sp, sa = ascii_glyphs[src]
        adv = glyph_advance(style, ch)
        sc = 0.54
        put(ch, gname, transform_path(sp, sx=sc, sy=sc, tx=(adv - sa * sc) * 0.5, ty=C * 0.48), adv)

    for ch, gname, src in [
        ("₀", "zeroinferior", "zero"), ("₁", "oneinferior", "one"), ("₂", "twoinferior", "two"),
        ("₃", "threeinferior", "three"), ("₄", "fourinferior", "four"), ("₅", "fiveinferior", "five"),
        ("₆", "sixinferior", "six"), ("₇", "seveninferior", "seven"), ("₈", "eightinferior", "eight"),
        ("₉", "nineinferior", "nine"),
    ]:
        sp, sa = ascii_glyphs[src]
        adv = glyph_advance(style, ch)
        sc = 0.54
        put(ch, gname, transform_path(sp, sx=sc, sy=sc, tx=(adv - sa * sc) * 0.5, ty=-140), adv)

    # 5. Box Drawing
    bw = glyph_advance(style, "─")
    bcx = bw * 0.5
    bcy = (ASCENDER + DESCENDER) * 0.5
    bt = max(sh * 0.85, 60.0)
    hb = bt * 0.5
    gap = bt * 0.85

    def _box_single(L=False, R=False, U=False, Dn=False) -> pathops.Path:
        parts = [rect_path(bcx - hb, bcy - hb, bcx + hb, bcy + hb)]
        if L:
            parts.append(rect_path(0, bcy - hb, bcx + hb, bcy + hb))
        if R:
            parts.append(rect_path(bcx - hb, bcy - hb, bw, bcy + hb))
        if U:
            parts.append(rect_path(bcx - hb, bcy - hb, bcx + hb, ASCENDER))
        if Dn:
            parts.append(rect_path(bcx - hb, DESCENDER, bcx + hb, bcy + hb))
        return union_all(parts)

    for ch, name, flags in [
        ("─", "SF100000", (True, True, False, False)),
        ("│", "SF110000", (False, False, True, True)),
        ("┌", "SF010000", (False, True, False, True)),
        ("┐", "SF030000", (True, False, False, True)),
        ("└", "SF020000", (False, True, True, False)),
        ("┘", "SF040000", (True, False, True, False)),
        ("├", "SF080000", (False, True, True, True)),
        ("┤", "SF090000", (True, False, True, True)),
        ("┬", "SF060000", (True, True, False, True)),
        ("┴", "SF070000", (True, True, True, False)),
        ("┼", "SF050000", (True, True, True, True)),
    ]:
        put(ch, name, _box_single(*flags), bw)

    dt = bt * 0.62
    hd = dt * 0.5
    off = gap

    def _box_dbl(L=False, R=False, U=False, Dn=False) -> pathops.Path:
        parts: list[pathops.Path] = []
        if L:
            parts.append(rect_path(0, bcy + off - hd, bcx + (off if not R else 0) + hd, bcy + off + hd))
            parts.append(rect_path(0, bcy - off - hd, bcx + (off if not R else 0) + hd, bcy - off + hd))
        if R:
            parts.append(rect_path(bcx - (off if not L else 0) - hd, bcy + off - hd, bw, bcy + off + hd))
            parts.append(rect_path(bcx - (off if not L else 0) - hd, bcy - off - hd, bw, bcy - off + hd))
        if U:
            parts.append(rect_path(bcx - off - hd, bcy - (off if not Dn else 0) - hd, bcx - off + hd, ASCENDER))
            parts.append(rect_path(bcx + off - hd, bcy - (off if not Dn else 0) - hd, bcx + off + hd, ASCENDER))
        if Dn:
            parts.append(rect_path(bcx - off - hd, DESCENDER, bcx - off + hd, bcy + (off if not U else 0) + hd))
            parts.append(rect_path(bcx + off - hd, DESCENDER, bcx + off + hd, bcy + (off if not U else 0) + hd))
        res = union_all(parts)
        if (L or R) and (U or Dn):
            res = subtract(res, [rect_path(bcx - off + hd, bcy - off + hd, bcx + off - hd, bcy + off - hd)])
        return res

    for ch, name, flags in [
        ("═", "SF430000", (True, True, False, False)),
        ("║", "SF240000", (False, False, True, True)),
        ("╔", "SF390000", (False, True, False, True)),
        ("╗", "SF250000", (True, False, False, True)),
        ("╚", "SF380000", (False, True, True, False)),
        ("╝", "SF260000", (True, False, True, False)),
        ("╠", "SF420000", (False, True, True, True)),
        ("╣", "SF230000", (True, False, True, True)),
        ("╦", "SF410000", (True, True, False, True)),
        ("╩", "SF400000", (True, True, True, False)),
        ("╬", "SF440000", (True, True, True, True)),
    ]:
        put(ch, name, _box_dbl(*flags), bw)

    # 6. Stochology PUA Signature Emblems (U+E0A0, U+E0A1, U+E0A2)
    pa = glyph_advance(style, "\ue0a0")
    pcx, pcy = pa * 0.5, C * 0.48
    pr = min(pa * 0.40, 240.0)

    v1 = (pcx, pcy + pr)
    v2 = (pcx - pr * 0.88, pcy - pr * 0.56)
    v3 = (pcx + pr * 0.88, pcy - pr * 0.56)
    put("\ue0a0", "stoch_triad", union_all([
        diagonal_bar(*v1, *v2, sw * 0.68),
        diagonal_bar(*v2, *v3, sw * 0.68),
        diagonal_bar(*v3, *v1, sw * 0.68),
        circle_path(*v1, pr * 0.24),
        circle_path(*v2, pr * 0.24),
        circle_path(*v3, pr * 0.24),
        circle_path(pcx, pcy - pr * 0.04, pr * 0.15),
    ]), pa)

    put("\ue0a1", "stoch_reticle", union_all([
        superellipse_ring(pcx - pr * 0.72, pcy - pr * 0.72, pcx + pr * 0.72, pcy + pr * 0.72, sv * 0.72, sh * 0.72, k=0.56),
        circle_path(pcx, pcy, pr * 0.22),
        rect_path(pcx - pr * 1.10, pcy - sw * 0.36, pcx - pr * 0.55, pcy + sw * 0.36),
        rect_path(pcx + pr * 0.55, pcy - sw * 0.36, pcx + pr * 1.10, pcy + sw * 0.36),
        rect_path(pcx - sw * 0.36, pcy - pr * 1.10, pcx + sw * 0.36, pcy - pr * 0.55),
        rect_path(pcx - sw * 0.36, pcy + pr * 0.55, pcx + sw * 0.36, pcy + pr * 1.10),
    ]), pa)

    put("\ue0a2", "stoch_leontief", union_all([
        rect_path(pcx - pr * 0.88, pcy - pr * 0.85, pcx - pr * 0.42, pcy + pr * 0.05),
        rect_path(pcx - pr * 0.23, pcy - pr * 0.85, pcx + pr * 0.23, pcy + pr * 0.85),
        rect_path(pcx + pr * 0.42, pcy - pr * 0.85, pcx + pr * 0.88, pcy + pr * 0.52),
        rect_path(pcx - pr * 1.00, pcy + pr * 0.05, pcx + pr * 1.00, pcy + pr * 0.05 + sw * 0.70),
    ]), pa)

    return glyphs, cmap
