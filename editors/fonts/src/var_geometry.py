"""Fixed-topology TrueType quadratic contour engine for Spectral Variable Fonts.

Zero boolean CSG: every primitive always emits the exact same contour count,
point count, and on/off-curve flags across all (SPEC, wght) masters so
`fontTools.varLib.build` produces compact, smooth `gvar` deltas natively.

Winding convention in TrueType Y-up coordinates:
- Solid outer contours: CW (signed area < 0)
- Counter / hole contours: CCW (signed area > 0)
Multi-contour overlapping solids are tagged with OVERLAP_SIMPLE (0x0040) on
point 0 in `build_variable_fonts.py`.
"""

from __future__ import annotations

import math
from typing import Sequence

Pt = tuple[float, float]
# A contour is (start_pt, list_of_segments) where each segment is:
#   ("L", (x, y))                  -> lineTo
#   ("Q", (cx, cy), (x, y))        -> qCurveTo (1 off-curve + 1 on-curve)
Seg = tuple
Contour = tuple[Pt, list[Seg]]
Shape = list[Contour]


def _dist(a: Pt, b: Pt) -> float:
    return math.hypot(b[0] - a[0], b[1] - a[1])


def _norm(dx: float, dy: float) -> Pt:
    d = math.hypot(dx, dy)
    if d < 1e-9:
        return (0.0, 0.0)
    return (dx / d, dy / d)


def _signed_area(contour: Contour) -> float:
    """Shoelace signed area using sampled points (CW < 0, CCW > 0 in Y-up)."""
    p0, segs = contour
    pts: list[Pt] = [p0]
    for seg in segs:
        if seg[0] == "L":
            pts.append(seg[1])
        else:
            cx, cy = seg[1]
            ex, ey = seg[2]
            sx, sy = pts[-1]
            pts.append((0.25 * sx + 0.5 * cx + 0.25 * ex, 0.25 * sy + 0.5 * cy + 0.25 * ey))
            pts.append((ex, ey))
    area = 0.0
    n = len(pts)
    for i in range(n):
        x1, y1 = pts[i]
        x2, y2 = pts[(i + 1) % n]
        area += x1 * y2 - x2 * y1
    return 0.5 * area


def _reverse_contour(contour: Contour) -> Contour:
    start, segs = contour
    pts_prev: list[Pt] = [start]
    for seg in segs:
        pts_prev.append(seg[-1])
    rev_start = pts_prev[-1]
    rev_segs: list[Seg] = []
    for i in range(len(segs) - 1, -1, -1):
        seg = segs[i]
        prev = pts_prev[i]
        if seg[0] == "L":
            rev_segs.append(("L", prev))
        else:
            rev_segs.append(("Q", seg[1], prev))
    return (rev_start, rev_segs)


def _ensure_winding(contour: Contour, hole: bool = False) -> Contour:
    a = _signed_area(contour)
    if hole and a < 0:
        return _reverse_contour(contour)
    if not hole and a > 0:
        return _reverse_contour(contour)
    return contour


def _cubic_to_2quads(p0: Pt, p1: Pt, p2: Pt, p3: Pt) -> list[Seg]:
    """De Casteljau split at t=0.5 into 2 smooth quadratic segments (fixed topology)."""
    q01 = ((p0[0] + p1[0]) * 0.5, (p0[1] + p1[1]) * 0.5)
    q12 = ((p1[0] + p2[0]) * 0.5, (p1[1] + p2[1]) * 0.5)
    q23 = ((p2[0] + p3[0]) * 0.5, (p2[1] + p3[1]) * 0.5)
    q012 = ((q01[0] + q12[0]) * 0.5, (q01[1] + q12[1]) * 0.5)
    q123 = ((q12[0] + q23[0]) * 0.5, (q12[1] + q23[1]) * 0.5)
    mid = ((q012[0] + q123[0]) * 0.5, (q012[1] + q123[1]) * 0.5)

    def _c(a0: Pt, a1: Pt, a2: Pt, a3: Pt) -> Pt:
        return (
            0.25 * (3.0 * a1[0] + 3.0 * a2[0] - a0[0] - a3[0]),
            0.25 * (3.0 * a1[1] + 3.0 * a2[1] - a0[1] - a3[1]),
        )

    c1 = _c(p0, q01, q012, mid)
    c2 = _c(mid, q123, q23, p3)
    return [("Q", c1, mid), ("Q", c2, p3)]


def v_poly(pts: Sequence[Pt], hole: bool = False) -> Shape:
    """Closed CW polygon (or CCW if hole=True) with fixed vertex count len(pts)."""
    if len(pts) < 3:
        return []
    start = pts[0]
    segs: list[Seg] = [("L", p) for p in pts[1:]]
    segs.append(("L", start))
    return [_ensure_winding((start, segs), hole=hole)]


def v_rect(x0: float, y0: float, x1: float, y1: float, hole: bool = False) -> Shape:
    if x1 < x0:
        x0, x1 = x1, x0
    if y1 < y0:
        y0, y1 = y1, y0
    # Always CW: bottom-left -> top-left -> top-right -> bottom-right
    pts = [(x0, y0), (x0, y1), (x1, y1), (x1, y0)]
    return v_poly(pts, hole=hole)


def v_stem(
    x0: float, y0: float, x1: float, y1: float,
    flare: float = 0.0,
    top_flare: bool = True,
    bot_flare: bool = True,
) -> Shape:
    """Fixed 12-point vertical stem morphing between warm flare (>0), flat (0), and UV bevel (<0)."""
    if x1 < x0:
        x0, x1 = x1, x0
    if y1 < y0:
        y0, y1 = y1, y0
    h = max(1.0, y1 - y0)
    t = min(h * 0.22, max(12.0, (x1 - x0) * 0.85))
    tf = flare if top_flare else 0.0
    bf = flare if bot_flare else 0.0
    # Keep bevel inward clamped so stems never self-cross in Light weight
    max_in = (x1 - x0) * 0.26
    tf = max(-max_in, min(tf, max_in * 1.4))
    bf = max(-max_in, min(bf, max_in * 1.4))
    # CW perimeter starting bottom-left
    pts = [
        (x0 - bf, y0),
        (x0 - bf * 0.25, y0 + t * 0.50),
        (x0, y0 + t),
        (x0, y1 - t),
        (x0 - tf * 0.25, y1 - t * 0.50),
        (x0 - tf, y1),
        (x1 + tf, y1),
        (x1 + tf * 0.25, y1 - t * 0.50),
        (x1, y1 - t),
        (x1, y0 + t),
        (x1 + bf * 0.25, y0 + t * 0.50),
        (x1 + bf, y0),
    ]
    return v_poly(pts, hole=False)


def v_kite_dot(cx: float, cy: float, size: float, facet: float = 0.14, aspect: float = 1.12) -> Shape:
    """Fixed 8-point archer-kite dot morphing from soft lozenge (700nm) to needle diamond (360nm)."""
    rx = size * 0.50
    ry = size * 0.50 * aspect
    f = max(0.02, min(0.32, facet))
    tx = rx * f * 2.0
    ty = ry * f * 2.0
    pts = [
        (cx - tx, cy + ry),
        (cx + tx, cy + ry),
        (cx + rx, cy + ty),
        (cx + rx, cy - ty),
        (cx + tx, cy - ry),
        (cx - tx, cy - ry),
        (cx - rx, cy - ty),
        (cx - rx, cy + ty),
    ]
    return v_poly(pts, hole=False)


def v_chamfer_rect(x0: float, y0: float, x1: float, y1: float, ch: float) -> Shape:
    """Always 8 points (CW)."""
    if x1 < x0:
        x0, x1 = x1, x0
    if y1 < y0:
        y0, y1 = y1, y0
    c = max(0.5, min(ch, (x1 - x0) * 0.42, (y1 - y0) * 0.42))
    pts = [
        (x0, y0 + c), (x0, y1 - c),
        (x0 + c, y1), (x1 - c, y1),
        (x1, y1 - c), (x1, y0 + c),
        (x1 - c, y0), (x0 + c, y0),
    ]
    return v_poly(pts, hole=False)


def v_superellipse(cx: float, cy: float, rx: float, ry: float, k: float = 0.60, hole: bool = False) -> Shape:
    """Closed 4-quadrant superellipse -> 8 quadratic segments (fixed 16 pts total)."""
    rx = max(1.0, rx)
    ry = max(1.0, ry)
    kx = rx * k
    ky = ry * k
    # CW order: top -> right -> bottom -> left
    p_t = (cx, cy + ry)
    p_r = (cx + rx, cy)
    p_b = (cx, cy - ry)
    p_l = (cx - rx, cy)
    segs: list[Seg] = []
    segs.extend(_cubic_to_2quads(p_t, (cx + kx, cy + ry), (cx + rx, cy + ky), p_r))
    segs.extend(_cubic_to_2quads(p_r, (cx + rx, cy - ky), (cx + kx, cy - ry), p_b))
    segs.extend(_cubic_to_2quads(p_b, (cx - kx, cy - ry), (cx - rx, cy - ky), p_l))
    segs.extend(_cubic_to_2quads(p_l, (cx - rx, cy + ky), (cx - kx, cy + ry), p_t))
    c: Contour = (p_t, segs)
    return [_ensure_winding(c, hole=hole)]


def v_ring(x0: float, y0: float, x1: float, y1: float, sw_v: float, sw_h: float, k: float = 0.60) -> Shape:
    """Superelliptical ring: [outer CW, inner CCW] (always 2 contours, 32 pts total)."""
    cx = (x0 + x1) * 0.5
    cy = (y0 + y1) * 0.5
    rx = max(sw_v + 4.0, (x1 - x0) * 0.5)
    ry = max(sw_h + 4.0, (y1 - y0) * 0.5)
    outer = v_superellipse(cx, cy, rx, ry, k=k, hole=False)
    irx = max(2.0, rx - sw_v)
    iry = max(2.0, ry - sw_h)
    inner = v_superellipse(cx, cy, irx, iry, k=max(0.48, k - 0.03), hole=True)
    return outer + inner


def v_d_bowl(x0: float, y0: float, x1: float, y1: float, sw_v: float, sw_h: float, k: float = 0.62) -> Shape:
    """Clean D-shaped bowl: [outer CW, inner CCW], flat left bar + curved right half."""
    mid_x = min(x1 - sw_v * 1.15, x0 + (x1 - x0) * 0.44)
    rx = max(sw_v * 0.9, x1 - mid_x)
    ry = max(sw_h * 1.1, (y1 - y0) * 0.5)
    cy = (y0 + y1) * 0.5
    kx = rx * k
    ky = ry * k

    # Outer CW: (x0,y0) -> (x0,y1) -> (mid_x,y1) -> (x1,cy) -> (mid_x,y0) -> (x0,y0)
    o_segs: list[Seg] = [("L", (x0, y1)), ("L", (mid_x, y1))]
    o_segs.extend(_cubic_to_2quads((mid_x, y1), (mid_x + kx, y1), (x1, cy + ky), (x1, cy)))
    o_segs.extend(_cubic_to_2quads((x1, cy), (x1, cy - ky), (mid_x + kx, y0), (mid_x, y0)))
    o_segs.append(("L", (x0, y0)))
    outer = _ensure_winding(((x0, y0), o_segs), hole=False)

    # Inner CCW: (x0+sw_v, y0+sw_h) -> (mid_x, y0+sw_h) -> (x1-sw_v, cy) -> (mid_x, y1-sw_h) -> (x0+sw_v, y1-sw_h)
    ix0 = x0 + sw_v
    iy0 = y0 + sw_h
    iy1 = y1 - sw_h
    irx = max(2.0, rx - sw_v * 0.98)
    iry = max(2.0, ry - sw_h)
    ik = max(0.48, k - 0.04)
    ikx = irx * ik
    iky = iry * ik
    imx = max(ix0 + 1.0, mid_x)
    i_segs: list[Seg] = [("L", (imx, iy0))]
    i_segs.extend(_cubic_to_2quads((imx, iy0), (imx + ikx, iy0), (imx + irx, cy - iky), (imx + irx, cy)))
    i_segs.extend(_cubic_to_2quads((imx + irx, cy), (imx + irx, cy + iky), (imx + ikx, iy1), (imx, iy1)))
    i_segs.extend([("L", (ix0, iy1)), ("L", (ix0, iy0))])
    inner = _ensure_winding(((ix0, iy0), i_segs), hole=True)
    return [outer, inner]


def _super_pt(cx: float, cy: float, rx: float, ry: float, theta: float, exp_p: float) -> Pt:
    ct = math.cos(theta)
    st = math.sin(theta)
    sx = 1.0 if ct >= 0 else -1.0
    sy = 1.0 if st >= 0 else -1.0
    return (cx + sx * (abs(ct) ** exp_p) * rx, cy + sy * (abs(st) ** exp_p) * ry)


def _k_to_exp(k: float) -> float:
    """Map cubic superellipse handle k (0.52..0.80) smoothly to Lp exponent (1.02..0.48)."""
    t = max(0.0, min(1.0, (k - 0.52) / (0.80 - 0.52)))
    return 1.02 - t * 0.54


def v_arc_ribbon(
    cx: float, cy: float, rx: float, ry: float,
    sw_v: float, sw_h: float, k: float,
    deg0: float, deg1: float,
    steps: int = 20,
    w_start: float = 1.0, w_end: float = 1.0,
) -> Shape:
    """Analytic open superellipse ribbon (1 closed CW contour, 2*(steps+1) pts)."""
    exp_p = _k_to_exp(k)
    r0 = math.radians(deg0)
    r1 = math.radians(deg1)
    # Inset centerline by half stroke so outer bbox matches (cx ± rx, cy ± ry)
    crx = max(4.0, rx - sw_v * 0.5)
    cry = max(4.0, ry - sw_h * 0.5)
    outer_pts: list[Pt] = []
    inner_pts: list[Pt] = []
    eps = 1e-3
    for i in range(steps + 1):
        t = i / steps
        ang = r0 + (r1 - r0) * t
        px, py = _super_pt(cx, cy, crx, cry, ang, exp_p)
        ax, ay = _super_pt(cx, cy, crx, cry, ang - eps, exp_p)
        bx, by = _super_pt(cx, cy, crx, cry, ang + eps, exp_p)
        ux, uy = _norm(bx - ax, by - ay)
        nx, ny = -uy, ux
        taper = w_start + (w_end - w_start) * t
        hw = 0.5 * math.hypot(nx * sw_v, ny * sw_h) * taper
        outer_pts.append((px + nx * hw, py + ny * hw))
        inner_pts.append((px - nx * hw, py - ny * hw))
    return v_poly(outer_pts + list(reversed(inner_pts)), hole=False)


def v_cubic_ribbon(
    p0: Pt, p1: Pt, p2: Pt, p3: Pt,
    sw_v: float, sw_h: float | None = None,
    steps: int = 20,
    w_start: float = 1.0, w_end: float = 1.0,
) -> Shape:
    """Anisotropic cubic Bezier ribbon (1 closed CW contour, 2*(steps+1) pts)."""
    if sw_h is None:
        sw_h = sw_v
    left: list[Pt] = []
    right: list[Pt] = []
    for i in range(steps + 1):
        t = i / steps
        u = 1.0 - t
        px = u**3 * p0[0] + 3 * u**2 * t * p1[0] + 3 * u * t**2 * p2[0] + t**3 * p3[0]
        py = u**3 * p0[1] + 3 * u**2 * t * p1[1] + 3 * u * t**2 * p2[1] + t**3 * p3[1]
        tx = 3 * u**2 * (p1[0] - p0[0]) + 6 * u * t * (p2[0] - p1[0]) + 3 * t**2 * (p3[0] - p2[0])
        ty = 3 * u**2 * (p1[1] - p0[1]) + 6 * u * t * (p2[1] - p1[1]) + 3 * t**2 * (p3[1] - p2[1])
        if abs(tx) + abs(ty) < 1e-6:
            tx, ty = p3[0] - p0[0], p3[1] - p0[1]
        ux, uy = _norm(tx, ty)
        nx, ny = -uy, ux
        hw = 0.5 * math.hypot(nx * sw_v, ny * sw_h) * (w_start + (w_end - w_start) * t)
        left.append((px + nx * hw, py + ny * hw))
        right.append((px - nx * hw, py - ny * hw))
    return v_poly(left + list(reversed(right)), hole=False)


def v_diagonal_bar(
    x0: float, y0: float, x1: float, y1: float, width: float,
    cap_flat_y: bool = False, cap_flat_x: bool = False,
) -> Shape:
    dx, dy = x1 - x0, y1 - y0
    L = math.hypot(dx, dy)
    if L < 1e-6:
        return []
    if cap_flat_y and abs(dy) > 1e-5:
        hw = width * 0.5 * L / abs(dy)
        return v_poly([(x0 - hw, y0), (x0 + hw, y0), (x1 + hw, y1), (x1 - hw, y1)], hole=False)
    if cap_flat_x and abs(dx) > 1e-5:
        hh = width * 0.5 * L / abs(dx)
        return v_poly([(x0, y0 - hh), (x0, y0 + hh), (x1, y1 + hh), (x1, y1 - hh)], hole=False)
    ux, uy = dx / L, dy / L
    nx, ny = -uy * width * 0.5, ux * width * 0.5
    return v_poly([
        (x0 + nx, y0 + ny), (x1 + nx, y1 + ny),
        (x1 - nx, y1 - ny), (x0 - nx, y0 - ny),
    ], hole=False)


def v_polyline(pts: Sequence[Pt], sw: float) -> Shape:
    """Fixed-topology thick polyline: 1 diagonal bar per segment (no CSG)."""
    parts: Shape = []
    for i in range(len(pts) - 1):
        x0, y0 = pts[i]
        x1, y1 = pts[i + 1]
        parts.extend(v_diagonal_bar(x0, y0, x1, y1, sw))
    return parts


def v_join(*shapes: Shape) -> Shape:
    out: Shape = []
    for s in shapes:
        out.extend(s)
    return out


def v_transform(
    shape: Shape,
    *,
    sx: float = 1.0,
    sy: float = 1.0,
    shear_x: float = 0.0,
    tx: float = 0.0,
    ty: float = 0.0,
    rotate_deg: float = 0.0,
    cx: float = 0.0,
    cy: float = 0.0,
) -> Shape:
    rad = math.radians(rotate_deg)
    ca, sa = math.cos(rad), math.sin(rad)
    flip = (sx * sy) < 0

    def _tf(pt: Pt) -> Pt:
        x, y = pt[0] - cx, pt[1] - cy
        x, y = x * sx, y * sy
        if rotate_deg:
            x, y = x * ca - y * sa, x * sa + y * ca
        x += y * shear_x
        return (x + cx + tx, y + cy + ty)

    out: Shape = []
    for start, segs in shape:
        ns = _tf(start)
        nsegs: list[Seg] = []
        for seg in segs:
            if seg[0] == "L":
                nsegs.append(("L", _tf(seg[1])))
            else:
                nsegs.append(("Q", _tf(seg[1]), _tf(seg[2])))
        c = (ns, nsegs)
        if flip:
            c = _reverse_contour(c)
        out.append(c)
    return out


def emit_shape_to_tt(shape: Shape, tt_pen) -> None:
    """Emit fixed-topology contours to a TTGlyphPen (rounding coords to integers)."""
    for start, segs in shape:
        tt_pen.moveTo((round(start[0]), round(start[1])))
        for seg in segs:
            if seg[0] == "L":
                tt_pen.lineTo((round(seg[1][0]), round(seg[1][1])))
            else:
                tt_pen.qCurveTo(
                    (round(seg[1][0]), round(seg[1][1])),
                    (round(seg[2][0]), round(seg[2][1])),
                )
        tt_pen.closePath()
