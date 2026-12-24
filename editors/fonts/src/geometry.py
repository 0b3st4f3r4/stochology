"""Cubic Bezier + skia-pathops CSG geometry engine for Stokhos fonts.

All builders work in standard font coordinates (Y-up, baseline at y = 0).
Before emitting TrueType outlines, `emit_pathops_to_tt` runs `pathops.simplify`,
converts cubics to quadratics via Cu2QuPen, and explicitly enforces TrueType
winding direction (outer CW = negative area in Y-up; inner holes CCW = positive
area in Y-up) using signed-area containment checks so counters never fill in.
"""

from __future__ import annotations

import math
from typing import Sequence

import pathops
from fontTools.pens.areaPen import AreaPen
from fontTools.pens.cu2quPen import Cu2QuPen
from fontTools.pens.recordingPen import RecordingPen
from fontTools.pens.reverseContourPen import ReverseContourPen

Pt = tuple[float, float]


def _dist(a: Pt, b: Pt) -> float:
    return math.hypot(b[0] - a[0], b[1] - a[1])


def _norm(dx: float, dy: float) -> Pt:
    d = math.hypot(dx, dy)
    if d < 1e-9:
        return (0.0, 0.0)
    return (dx / d, dy / d)


# ---------------------------------------------------------------------------
# Basic pathops primitives (all returning fresh pathops.Path objects)
# ---------------------------------------------------------------------------

def poly_path(pts: Sequence[Pt]) -> pathops.Path:
    p = pathops.Path()
    if len(pts) < 3:
        return p
    p.moveTo(*pts[0])
    for x, y in pts[1:]:
        p.lineTo(x, y)
    p.close()
    return p


def rect_path(x0: float, y0: float, x1: float, y1: float) -> pathops.Path:
    if x1 < x0:
        x0, x1 = x1, x0
    if y1 < y0:
        y0, y1 = y1, y0
    return poly_path([(x0, y0), (x1, y0), (x1, y1), (x0, y1)])


def chamfer_rect(x0: float, y0: float, x1: float, y1: float, ch: float) -> pathops.Path:
    """Instrument-cut octagon/chamfered rectangle — Stochology dot & terminal signature."""
    if x1 < x0:
        x0, x1 = x1, x0
    if y1 < y0:
        y0, y1 = y1, y0
    c = max(0.0, min(ch, (x1 - x0) * 0.42, (y1 - y0) * 0.42))
    if c < 0.5:
        return rect_path(x0, y0, x1, y1)
    return poly_path([
        (x0 + c, y0), (x1 - c, y0),
        (x1, y0 + c), (x1, y1 - c),
        (x1 - c, y1), (x0 + c, y1),
        (x0, y1 - c), (x0, y0 + c),
    ])


def kite_dot(cx: float, cy: float, size: float) -> pathops.Path:
    """Faceted archer-kite diamond dot with softly truncated tips for optical crispness."""
    rx = size * 0.52
    ry = size * 0.58
    t = size * 0.14  # truncated facet half-width
    return poly_path([
        (cx - t, cy + ry), (cx + t, cy + ry),
        (cx + rx, cy + t), (cx + rx, cy - t),
        (cx + t, cy - ry), (cx - t, cy - ry),
        (cx - rx, cy - t), (cx - rx, cy + t),
    ])


def ink_trap_notch(cx: float, cy: float, w: float, h: float) -> pathops.Path:
    """Subtle optical relief wedge used at sharp diagonal joins (A, M, N, V, W)."""
    hw = w * 0.5
    return poly_path([(cx - hw, cy), (cx + hw, cy), (cx, cy + h)])


def superellipse_path(cx: float, cy: float, rx: float, ry: float, k: float = 0.60) -> pathops.Path:
    """Closed 4-quadrant cubic superellipse (k=0.5523 is circle; k=0.60-0.66 is crisp grotesk)."""
    p = pathops.Path()
    if rx <= 0.1 or ry <= 0.1:
        return p
    kx = rx * k
    ky = ry * k
    p.moveTo(cx, cy + ry)
    p.cubicTo(cx + kx, cy + ry, cx + rx, cy + ky, cx + rx, cy)
    p.cubicTo(cx + rx, cy - ky, cx + kx, cy - ry, cx, cy - ry)
    p.cubicTo(cx - kx, cy - ry, cx - rx, cy - ky, cx - rx, cy)
    p.cubicTo(cx - rx, cy + ky, cx - kx, cy + ry, cx, cy + ry)
    p.close()
    return p


def circle_path(cx: float, cy: float, r: float) -> pathops.Path:
    return superellipse_path(cx, cy, r, r, k=0.55228475)


def superellipse_ring(
    x0: float, y0: float, x1: float, y1: float,
    sw_v: float, sw_h: float, k: float = 0.60,
) -> pathops.Path:
    cx = (x0 + x1) * 0.5
    cy = (y0 + y1) * 0.5
    rx = (x1 - x0) * 0.5
    ry = (y1 - y0) * 0.5
    outer = superellipse_path(cx, cy, rx, ry, k=k)
    irx = max(0.5, rx - sw_v)
    iry = max(0.5, ry - sw_h)
    inner = superellipse_path(cx, cy, irx, iry, k=k)
    out = pathops.Path()
    pathops.difference([outer], [inner], out.getPen())
    return out


def diagonal_bar(
    x0: float, y0: float, x1: float, y1: float, width: float,
    cap_flat_y: bool = False, cap_flat_x: bool = False,
) -> pathops.Path:
    """Crisp diagonal bar with either perpendicular end caps or flat horizontal/vertical cuts."""
    dx, dy = x1 - x0, y1 - y0
    L = math.hypot(dx, dy)
    if L < 1e-6:
        return pathops.Path()
    if cap_flat_y and abs(dy) > 1e-5:
        hw = width * 0.5 * L / abs(dy)
        return poly_path([
            (x0 - hw, y0), (x0 + hw, y0),
            (x1 + hw, y1), (x1 - hw, y1),
        ])
    if cap_flat_x and abs(dx) > 1e-5:
        hh = width * 0.5 * L / abs(dx)
        return poly_path([
            (x0, y0 - hh), (x0, y0 + hh),
            (x1, y1 + hh), (x1, y1 - hh),
        ])
    ux, uy = dx / L, dy / L
    nx, ny = -uy * width * 0.5, ux * width * 0.5
    return poly_path([
        (x0 + nx, y0 + ny), (x1 + nx, y1 + ny),
        (x1 - nx, y1 - ny), (x0 - nx, y0 - ny),
    ])


def _eval_cubic(p0: Pt, p1: Pt, p2: Pt, p3: Pt, t: float) -> Pt:
    u = 1.0 - t
    return (
        u**3 * p0[0] + 3 * u**2 * t * p1[0] + 3 * u * t**2 * p2[0] + t**3 * p3[0],
        u**3 * p0[1] + 3 * u**2 * t * p1[1] + 3 * u * t**2 * p2[1] + t**3 * p3[1],
    )


def _eval_cubic_deriv(p0: Pt, p1: Pt, p2: Pt, p3: Pt, t: float) -> Pt:
    u = 1.0 - t
    return (
        3 * u**2 * (p1[0] - p0[0]) + 6 * u * t * (p2[0] - p1[0]) + 3 * t**2 * (p3[0] - p2[0]),
        3 * u**2 * (p1[1] - p0[1]) + 6 * u * t * (p2[1] - p1[1]) + 3 * t**2 * (p3[1] - p2[1]),
    )


def stroke_cubic(
    p0: Pt, p1: Pt, p2: Pt, p3: Pt,
    sw_v: float, sw_h: float | None = None,
    steps: int = 28,
    w_start: float = 1.0, w_end: float = 1.0,
) -> pathops.Path:
    """Anisotropic ribbon stroke along a cubic Bezier (thicker vertical, thinner horizontal)."""
    if sw_h is None:
        sw_h = sw_v
    left: list[Pt] = []
    right: list[Pt] = []
    for i in range(steps + 1):
        t = i / steps
        pt = _eval_cubic(p0, p1, p2, p3, t)
        tx, ty = _eval_cubic_deriv(p0, p1, p2, p3, t)
        if abs(tx) + abs(ty) < 1e-6:
            tx, ty = p3[0] - p0[0], p3[1] - p0[1]
        ux, uy = _norm(tx, ty)
        nx, ny = -uy, ux
        # Anisotropic optical width: horizontal tangent uses sw_h, vertical tangent uses sw_v
        base_w = math.hypot(nx * sw_v, ny * sw_h)
        taper = w_start + (w_end - w_start) * t
        hw = 0.5 * base_w * taper
        left.append((pt[0] + nx * hw, pt[1] + ny * hw))
        right.append((pt[0] - nx * hw, pt[1] - ny * hw))
    pts = left + list(reversed(right))
    return poly_path(pts)


def stroke_polyline(pts: Sequence[Pt], sw: float, extend: float = 0.0, join_miter: bool = True) -> pathops.Path:
    """Robust union of thick segments + circular/square caps at corners."""
    if len(pts) < 2:
        return pathops.Path()
    parts: list[pathops.Path] = []
    for i in range(len(pts) - 1):
        x0, y0 = pts[i]
        x1, y1 = pts[i + 1]
        ux, uy = _norm(x1 - x0, y1 - y0)
        ex0 = x0 - (ux * extend if i == 0 else 0.0)
        ey0 = y0 - (uy * extend if i == 0 else 0.0)
        ex1 = x1 + (ux * extend if i == len(pts) - 2 else 0.0)
        ey1 = y1 + (uy * extend if i == len(pts) - 2 else 0.0)
        parts.append(diagonal_bar(ex0, ey0, ex1, ey1, sw))
        if i > 0:
            if join_miter:
                parts.append(circle_path(x0, y0, sw * 0.5))
            else:
                parts.append(rect_path(x0 - sw * 0.5, y0 - sw * 0.5, x0 + sw * 0.5, y0 + sw * 0.5))
    return union_all(parts)


def union_all(paths: Sequence[pathops.Path]) -> pathops.Path:
    valid = [p for p in paths if len(p) > 0]
    if not valid:
        return pathops.Path()
    if len(valid) == 1:
        return valid[0]
    out = pathops.Path()
    pathops.union(valid, out.getPen())
    return out


def subtract(base: pathops.Path, cutters: Sequence[pathops.Path]) -> pathops.Path:
    valid = [c for c in cutters if len(c) > 0]
    if not valid or len(base) == 0:
        return base
    out = pathops.Path()
    pathops.difference([base], valid, out.getPen())
    return out


def clip_rect(path: pathops.Path, x0: float, y0: float, x1: float, y1: float) -> pathops.Path:
    if len(path) == 0:
        return path
    out = pathops.Path()
    pathops.intersection([path], [rect_path(x0, y0, x1, y1)], out.getPen())
    return out


def transform_path(
    path: pathops.Path,
    *,
    sx: float = 1.0,
    sy: float = 1.0,
    shear_x: float = 0.0,
    tx: float = 0.0,
    ty: float = 0.0,
    rotate_deg: float = 0.0,
    cx: float = 0.0,
    cy: float = 0.0,
) -> pathops.Path:
    """Apply affine transform directly to pathops path points."""
    if len(path) == 0:
        return path
    rad = math.radians(rotate_deg)
    ca, sa = math.cos(rad), math.sin(rad)

    def _tf(pt: tuple[float, float]) -> tuple[float, float]:
        x, y = pt[0] - cx, pt[1] - cy
        x, y = x * sx, y * sy
        if rotate_deg:
            x, y = x * ca - y * sa, x * sa + y * ca
        x += y * shear_x
        return (x + cx + tx, y + cy + ty)

    out = pathops.Path()
    for verb, pts in path:
        tpts = [_tf(p) for p in pts]
        if verb == pathops.PathVerb.MOVE:
            out.moveTo(*tpts[0])
        elif verb == pathops.PathVerb.LINE:
            out.lineTo(*tpts[0])
        elif verb == pathops.PathVerb.QUAD:
            out.quadTo(*tpts[0], *tpts[1])
        elif verb == pathops.PathVerb.CONIC:
            # approximate rare conic via quad/cubic
            out.quadTo(*tpts[0], *tpts[1])
        elif verb == pathops.PathVerb.CUBIC:
            out.cubicTo(*tpts[0], *tpts[1], *tpts[2])
        elif verb == pathops.PathVerb.CLOSE:
            out.close()
    return out


# ---------------------------------------------------------------------------
# TrueType winding normalization & emission
# ---------------------------------------------------------------------------

def _split_contours(rec_value: list[tuple[str, tuple]]) -> list[list[tuple[str, tuple]]]:
    contours: list[list[tuple[str, tuple]]] = []
    cur: list[tuple[str, tuple]] = []
    for op, args in rec_value:
        if op == "moveTo":
            if cur:
                contours.append(cur)
            cur = [(op, args)]
        else:
            cur.append((op, args))
            if op in ("closePath", "endPath"):
                contours.append(cur)
                cur = []
    if cur:
        contours.append(cur)
    return contours


def _replay(contour: list[tuple[str, tuple]], pen) -> None:
    for op, args in contour:
        getattr(pen, op)(*args)


def _contour_points(contour: list[tuple[str, tuple]]) -> list[Pt]:
    pts: list[Pt] = []
    for op, args in contour:
        if op in ("moveTo", "lineTo"):
            pts.append(args[0])
        elif op in ("qCurveTo", "curveTo"):
            for p in args:
                if p is not None:
                    pts.append(p)
    return pts


def _point_in_poly(pt: Pt, poly: list[Pt]) -> bool:
    x, y = pt
    inside = False
    n = len(poly)
    if n < 3:
        return False
    j = n - 1
    for i in range(n):
        xi, yi = poly[i]
        xj, yj = poly[j]
        if ((yi > y) != (yj > y)) and (x < (xj - xi) * (y - yi) / ((yj - yi) + 1e-12) + xi):
            inside = not inside
        j = i
    return inside


def _bbox(pts: list[Pt]) -> tuple[float, float, float, float]:
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    return (min(xs), min(ys), max(xs), max(ys))


def emit_pathops_to_tt(path: pathops.Path, tt_pen, max_err: float = 0.65) -> None:
    """Simplify, convert cubics->quadratics, enforce TrueType winding (outer CW, hole CCW)."""
    if len(path) == 0:
        return
    simplified = pathops.Path()
    pathops.union([path], simplified.getPen(), fix_winding=True)
    # Record quadratic contours first
    rec = RecordingPen()
    cu2qu = Cu2QuPen(rec, max_err=max_err, reverse_direction=False)
    simplified.draw(cu2qu)
    contours = _split_contours(rec.value)
    if not contours:
        return

    meta = []
    for c in contours:
        ap = AreaPen()
        _replay(c, ap)
        area = ap.value
        if abs(area) < 1.0:
            continue
        pts = _contour_points(c)
        if len(pts) < 3:
            continue
        # Flatten curve segments for robust containment test
        sample_pt = pts[0]
        bb = _bbox(pts)
        # Ensure we pick a representative boundary midpoint shifted slightly inward if needed
        meta.append((c, area, pts, bb, sample_pt))

    if not meta:
        return

    # Sort largest absolute area first (outer contours precede holes)
    meta.sort(key=lambda item: -abs(item[1]))

    for idx, (c, area, pts, bb, sample_pt) in enumerate(meta):
        depth = 0
        for jdx in range(idx):
            _, _, p_pts, p_bb, _ = meta[jdx]
            if bb[0] >= p_bb[0] - 0.5 and bb[2] <= p_bb[2] + 0.5 and bb[1] >= p_bb[1] - 0.5 and bb[3] <= p_bb[3] + 0.5:
                # Test point-in-polygon against parent
                if _point_in_poly(sample_pt, p_pts):
                    depth += 1
        # Even depth = outer (must be CW => area < 0 in Y-up)
        # Odd depth = hole (must be CCW => area > 0 in Y-up)
        want_negative = (depth % 2 == 0)
        is_negative = area < 0
        if is_negative != want_negative:
            _replay(c, ReverseContourPen(tt_pen))
        else:
            _replay(c, tt_pen)
