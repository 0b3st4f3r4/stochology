"""OpenType calt programming & mathematical ligatures for Skopos Stochs (Code).

Fixed-pitch spacer architecture:
- Every glyph keeps advance width == MONO_ADVANCE (540 UPM).
- An N-character ligature replaces the first N-1 glyphs with `_lig_spacer` (empty,
  advance 540) and replaces the Nth glyph with `<name>.liga` (advance 540, drawn
  spanning x from -(N-1)*540 + pad to 540 - pad).
- `ignore sub` guards prevent partial triggers inside longer sequences.
"""

from __future__ import annotations

import pathops

from geometry import (
    chamfer_rect,
    diagonal_bar,
    rect_path,
    stroke_cubic,
    stroke_polyline,
    union_all,
)
from glyphs_greek_math import _arrow_head
from metrics import CAP_HEIGHT, MONO_ADVANCE, StyleSpec, X_HEIGHT


def build_code_ligatures(style: StyleSpec) -> tuple[dict[str, tuple[pathops.Path, int]], str]:
    """Build all ligature glyphs + FEA source string (calt + zero) for Skopos Stochs."""
    if not style.is_mono:
        return {}, ""

    sv = style.stem_v
    sh = style.stem_h
    sw = sh * 0.94
    C = CAP_HEIGHT
    X = X_HEIGHT
    W = MONO_ADVANCE
    ym = C * 0.42
    pad = 48.0
    ah = 148.0
    dot_sz = max(sv * 1.15, 76.0)

    glyphs: dict[str, tuple[pathops.Path, int]] = {
        "_lig_spacer": (pathops.Path(), W),
    }

    def add_lig(name: str, path: pathops.Path) -> None:
        glyphs[name] = (path, W)

    def span(n: int) -> tuple[float, float]:
        return (-(n - 1) * W + pad, W - pad)

    # Arrows
    x0, x1 = span(2)
    add_lig("arrow_right.liga", union_all([
        rect_path(x0, ym - sw * 0.45, x1 - sw * 0.5, ym + sw * 0.45),
        _arrow_head(x1, ym, 1, 0, ah, sw * 0.92),
    ]))
    add_lig("arrow_left.liga", union_all([
        rect_path(x0 + sw * 0.5, ym - sw * 0.45, x1, ym + sw * 0.45),
        _arrow_head(x0, ym, -1, 0, ah, sw * 0.92),
    ]))
    x0, x1 = span(3)
    add_lig("arrow_both.liga", union_all([
        rect_path(x0 + sw * 0.5, ym - sw * 0.45, x1 - sw * 0.5, ym + sw * 0.45),
        _arrow_head(x0, ym, -1, 0, ah, sw * 0.90),
        _arrow_head(x1, ym, 1, 0, ah, sw * 0.90),
    ]))
    add_lig("long_arrow_right.liga", union_all([
        rect_path(x0, ym - sw * 0.45, x1 - sw * 0.5, ym + sw * 0.45),
        _arrow_head(x1, ym, 1, 0, ah, sw * 0.92),
    ]))
    add_lig("long_arrow_left.liga", union_all([
        rect_path(x0 + sw * 0.5, ym - sw * 0.45, x1, ym + sw * 0.45),
        _arrow_head(x0, ym, -1, 0, ah, sw * 0.92),
    ]))
    add_lig("mapsto.liga", union_all([
        rect_path(x0, ym - 135, x0 + sv * 0.88, ym + 135),
        rect_path(x0, ym - sw * 0.45, x1 - sw * 0.5, ym + sw * 0.45),
        _arrow_head(x1, ym, 1, 0, ah, sw * 0.92),
    ]))
    x0, x1 = span(2)
    d_off = 58.0
    add_lig("fat_arrow_right.liga", union_all([
        rect_path(x0, ym + d_off, x1 - ah * 0.55, ym + d_off + sw * 0.82),
        rect_path(x0, ym - d_off - sw * 0.82, x1 - ah * 0.55, ym - d_off),
        _arrow_head(x1, ym, 1, 0, ah * 1.18, sw * 0.92),
    ]))
    x0, x1 = span(3)
    add_lig("long_fat_arrow_right.liga", union_all([
        rect_path(x0, ym + d_off, x1 - ah * 0.55, ym + d_off + sw * 0.84),
        rect_path(x0, ym - d_off - sw * 0.84, x1 - ah * 0.55, ym - d_off),
        _arrow_head(x1, ym, 1, 0, ah * 1.12, sw * 0.90),
    ]))
    add_lig("long_fat_arrow_left.liga", union_all([
        rect_path(x0 + ah * 0.55, ym + d_off, x1, ym + d_off + sw * 0.84),
        rect_path(x0 + ah * 0.55, ym - d_off - sw * 0.84, x1, ym - d_off),
        _arrow_head(x0, ym, -1, 0, ah * 1.12, sw * 0.90),
    ]))
    add_lig("fat_arrow_both.liga", union_all([
        rect_path(x0 + ah * 0.55, ym + d_off, x1 - ah * 0.55, ym + d_off + sw * 0.84),
        rect_path(x0 + ah * 0.55, ym - d_off - sw * 0.84, x1 - ah * 0.55, ym - d_off),
        _arrow_head(x0, ym, -1, 0, ah * 1.08, sw * 0.88),
        _arrow_head(x1, ym, 1, 0, ah * 1.08, sw * 0.88),
    ]))
    x0, x1 = span(2)
    add_lig("squiggly_right.liga", union_all([
        stroke_cubic((x0, ym - 24), (x0 + (x1 - x0) * 0.25, ym + 115), (x0 + (x1 - x0) * 0.55, ym - 115), (x1 - ah * 0.45, ym), sv * 0.88, sh * 0.86),
        _arrow_head(x1, ym, 1, 0, ah * 0.95, sw * 0.88),
    ]))

    # Equality & Comparisons
    add_lig("equal_equal.liga", union_all([
        rect_path(x0, C * 0.51 - sw * 0.46, x1, C * 0.51 + sw * 0.46),
        rect_path(x0, C * 0.33 - sw * 0.46, x1, C * 0.33 + sw * 0.46),
    ]))
    x0, x1 = span(3)
    add_lig("triple_equal.liga", union_all([
        rect_path(x0, ym + 135 - sw * 0.44, x1, ym + 135 + sw * 0.44),
        rect_path(x0, ym - sw * 0.44, x1, ym + sw * 0.44),
        rect_path(x0, ym - 135 - sw * 0.44, x1, ym - 135 + sw * 0.44),
    ]))
    x0, x1 = span(2)
    cx2 = (x0 + x1) * 0.5
    add_lig("not_equal.liga", union_all([
        rect_path(x0, C * 0.51 - sw * 0.46, x1, C * 0.51 + sw * 0.46),
        rect_path(x0, C * 0.33 - sw * 0.46, x1, C * 0.33 + sw * 0.46),
        diagonal_bar(cx2 - 145, C * 0.04, cx2 + 145, C * 0.80, sw * 0.92),
    ]))
    x0, x1 = span(3)
    cx3 = (x0 + x1) * 0.5
    add_lig("strict_not_equal.liga", union_all([
        rect_path(x0, ym + 135 - sw * 0.44, x1, ym + 135 + sw * 0.44),
        rect_path(x0, ym - sw * 0.44, x1, ym + sw * 0.44),
        rect_path(x0, ym - 135 - sw * 0.44, x1, ym - 135 + sw * 0.44),
        diagonal_bar(cx3 - 175, C * 0.05, cx3 + 175, C * 0.80, sw * 0.90),
    ]))
    x0, x1 = span(2)
    add_lig("less_equal.liga", union_all([
        stroke_polyline([(x1 - 55, C * 0.78), (x0 + 55, C * 0.52), (x1 - 55, C * 0.26)], sw * 0.95, join_miter=False),
        rect_path(x0 + 50, C * 0.08, x1 - 50, C * 0.08 + sw * 0.94),
    ]))
    add_lig("greater_equal.liga", union_all([
        stroke_polyline([(x0 + 55, C * 0.78), (x1 - 55, C * 0.52), (x0 + 55, C * 0.26)], sw * 0.95, join_miter=False),
        rect_path(x0 + 50, C * 0.08, x1 - 50, C * 0.08 + sw * 0.94),
    ]))
    add_lig("shift_left.liga", union_all([
        stroke_polyline([(x0 + 340, C * 0.72), (x0 + 40, ym), (x0 + 340, C * 0.12)], sw * 0.92, join_miter=False),
        stroke_polyline([(x1 - 40, C * 0.72), (x1 - 340, ym), (x1 - 40, C * 0.12)], sw * 0.92, join_miter=False),
    ]))
    add_lig("shift_right.liga", union_all([
        stroke_polyline([(x0 + 40, C * 0.72), (x0 + 340, ym), (x0 + 40, C * 0.12)], sw * 0.92, join_miter=False),
        stroke_polyline([(x1 - 340, C * 0.72), (x1 - 40, ym), (x1 - 340, C * 0.12)], sw * 0.92, join_miter=False),
    ]))

    # Definitions, Pipes, Ranges, Logic, Comments
    add_lig("colon_equal.liga", union_all([
        chamfer_rect(x0 + 95 - dot_sz * 0.5, C * 0.54 - dot_sz * 0.5, x0 + 95 + dot_sz * 0.5, C * 0.54 + dot_sz * 0.5, dot_sz * 0.24),
        chamfer_rect(x0 + 95 - dot_sz * 0.5, C * 0.30 - dot_sz * 0.5, x0 + 95 + dot_sz * 0.5, C * 0.30 + dot_sz * 0.5, dot_sz * 0.24),
        rect_path(x0 + 255, C * 0.54 - sw * 0.46, x1, C * 0.54 + sw * 0.46),
        rect_path(x0 + 255, C * 0.30 - sw * 0.46, x1, C * 0.30 + sw * 0.46),
    ]))
    add_lig("colon_colon.liga", union_all([
        chamfer_rect(cx - dot_sz * 0.5, y - dot_sz * 0.5, cx + dot_sz * 0.5, y + dot_sz * 0.5, dot_sz * 0.24)
        for cx in (x0 + (x1 - x0) * 0.30, x0 + (x1 - x0) * 0.70)
        for y in (dot_sz * 0.5, X - dot_sz * 0.5)
    ]))
    x0, x1 = span(3)
    add_lig("triple_colon.liga", union_all([
        chamfer_rect(cx - dot_sz * 0.5, y - dot_sz * 0.5, cx + dot_sz * 0.5, y + dot_sz * 0.5, dot_sz * 0.24)
        for cx in (x0 + (x1 - x0) * 0.22, (x0 + x1) * 0.50, x0 + (x1 - x0) * 0.78)
        for y in (dot_sz * 0.5, X - dot_sz * 0.5)
    ]))
    add_lig("bnf_def.liga", union_all([
        chamfer_rect(cx - dot_sz * 0.5, y - dot_sz * 0.5, cx + dot_sz * 0.5, y + dot_sz * 0.5, dot_sz * 0.24)
        for cx in (x0 + 130, x0 + 390)
        for y in (C * 0.54, C * 0.30)
    ] + [
        rect_path(x0 + 590, C * 0.54 - sw * 0.46, x1, C * 0.54 + sw * 0.46),
        rect_path(x0 + 590, C * 0.30 - sw * 0.46, x1, C * 0.30 + sw * 0.46),
    ]))
    x0, x1 = span(2)
    add_lig("dot_dot.liga", union_all([
        chamfer_rect(cx - dot_sz * 0.5, 0, cx + dot_sz * 0.5, dot_sz, dot_sz * 0.24)
        for cx in (x0 + (x1 - x0) * 0.30, x0 + (x1 - x0) * 0.70)
    ]))
    x0, x1 = span(3)
    add_lig("ellipsis.liga", union_all([
        chamfer_rect(cx - dot_sz * 0.5, 0, cx + dot_sz * 0.5, dot_sz, dot_sz * 0.24)
        for cx in (x0 + (x1 - x0) * 0.22, (x0 + x1) * 0.50, x0 + (x1 - x0) * 0.78)
    ]))
    add_lig("range_incl.liga", union_all([
        chamfer_rect(cx - dot_sz * 0.5, 0, cx + dot_sz * 0.5, dot_sz, dot_sz * 0.24)
        for cx in (x0 + 150, x0 + 440)
    ] + [
        rect_path(x0 + 660, C * 0.54 - sw * 0.46, x1, C * 0.54 + sw * 0.46),
        rect_path(x0 + 660, C * 0.30 - sw * 0.46, x1, C * 0.30 + sw * 0.46),
    ]))
    x0, x1 = span(2)
    add_lig("pipe_right.liga", union_all([
        rect_path(x0 + 120, C * 0.10, x0 + 120 + sv * 0.90, C * 0.74),
        stroke_polyline([(x0 + 360, C * 0.74), (x1 - 70, ym), (x0 + 360, C * 0.10)], sw * 0.94, join_miter=False),
    ]))
    add_lig("pipe_left.liga", union_all([
        stroke_polyline([(x1 - 360, C * 0.74), (x0 + 70, ym), (x1 - 360, C * 0.10)], sw * 0.94, join_miter=False),
        rect_path(x1 - 120 - sv * 0.90, C * 0.10, x1 - 120, C * 0.74),
    ]))
    add_lig("turnstile.liga", union_all([
        rect_path(x0 + 140, C * 0.10, x0 + 140 + sv * 0.92, C * 0.74),
        rect_path(x0 + 140, ym - sw * 0.46, x1 - 70, ym + sw * 0.46),
    ]))
    add_lig("models.liga", union_all([
        rect_path(x0 + 140, C * 0.10, x0 + 140 + sv * 0.92, C * 0.74),
        rect_path(x0 + 140, ym + 58, x1 - 70, ym + 58 + sw * 0.88),
        rect_path(x0 + 140, ym - 58 - sw * 0.88, x1 - 70, ym - 58),
    ]))
    add_lig("bar_bar.liga", union_all([
        rect_path(cx2 - 105 - sv * 0.42, -140, cx2 - 105 + sv * 0.42, C + 100),
        rect_path(cx2 + 105 - sv * 0.42, -140, cx2 + 105 + sv * 0.42, C + 100),
    ]))
    add_lig("slash_slash.liga", union_all([
        diagonal_bar(x0 + 120, -70, x0 + 440, C + 50, sv * 0.86, cap_flat_y=True),
        diagonal_bar(x0 + 380, -70, x0 + 700, C + 50, sv * 0.86, cap_flat_y=True),
    ]))
    x0, x1 = span(3)
    add_lig("triple_slash.liga", union_all([
        diagonal_bar(x0 + 140, -70, x0 + 450, C + 50, sv * 0.84, cap_flat_y=True),
        diagonal_bar(x0 + 440, -70, x0 + 750, C + 50, sv * 0.84, cap_flat_y=True),
        diagonal_bar(x0 + 740, -70, x0 + 1050, C + 50, sv * 0.84, cap_flat_y=True),
    ]))
    x0, x1 = span(2)
    add_lig("plus_plus.liga", union_all([
        rect_path(x0 + 20, ym - sw * 0.46, x1 - 20, ym + sw * 0.46),
        rect_path(x0 + (x1 - x0) * 0.30 - sv * 0.46, ym - 195, x0 + (x1 - x0) * 0.30 + sv * 0.46, ym + 195),
        rect_path(x0 + (x1 - x0) * 0.70 - sv * 0.46, ym - 195, x0 + (x1 - x0) * 0.70 + sv * 0.46, ym + 195),
    ]))
    add_lig("minus_minus.liga", rect_path(x0 + 20, ym - sw * 0.46, x1 - 20, ym + sw * 0.46))

    rules: list[tuple[str, list[str], list[str]]] = [
        ("arrow_both.liga", ["less", "hyphen", "greater"], []),
        ("long_arrow_right.liga", ["hyphen", "hyphen", "greater"], ["ignore sub hyphen hyphen' hyphen greater;"]),
        ("long_arrow_left.liga", ["less", "hyphen", "hyphen"], ["ignore sub less' hyphen hyphen hyphen;", "ignore sub less' exclam hyphen hyphen;"]),
        ("mapsto.liga", ["bar", "hyphen", "greater"], []),
        ("long_fat_arrow_right.liga", ["equal", "equal", "greater"], ["ignore sub equal equal' equal greater;"]),
        ("long_fat_arrow_left.liga", ["less", "equal", "equal"], ["ignore sub less' equal equal equal;"]),
        ("fat_arrow_both.liga", ["less", "equal", "greater"], []),
        ("triple_equal.liga", ["equal", "equal", "equal"], ["ignore sub equal equal' equal equal;", "ignore sub equal' equal equal equal;"]),
        ("strict_not_equal.liga", ["exclam", "equal", "equal"], ["ignore sub exclam' equal equal equal;"]),
        ("triple_colon.liga", ["colon", "colon", "colon"], ["ignore sub colon colon' colon colon;", "ignore sub colon' colon colon colon;"]),
        ("bnf_def.liga", ["colon", "colon", "equal"], []),
        ("ellipsis.liga", ["period", "period", "period"], ["ignore sub period period' period period;", "ignore sub period' period period period;"]),
        ("range_incl.liga", ["period", "period", "equal"], []),
        ("triple_slash.liga", ["slash", "slash", "slash"], ["ignore sub slash slash' slash slash;", "ignore sub slash' slash slash slash;"]),
        ("arrow_right.liga", ["hyphen", "greater"], ["ignore sub hyphen hyphen' greater;"]),
        ("arrow_left.liga", ["less", "hyphen"], ["ignore sub less' hyphen hyphen;", "ignore sub less' hyphen greater;"]),
        ("fat_arrow_right.liga", ["equal", "greater"], ["ignore sub equal equal' greater;", "ignore sub less equal' greater;"]),
        ("squiggly_right.liga", ["asciitilde", "greater"], []),
        ("equal_equal.liga", ["equal", "equal"], ["ignore sub equal equal' equal;", "ignore sub equal' equal equal;", "ignore sub exclam equal' equal;", "ignore sub less equal' equal;", "ignore sub colon equal' equal;"]),
        ("not_equal.liga", ["exclam", "equal"], ["ignore sub exclam' equal equal;"]),
        ("less_equal.liga", ["less", "equal"], ["ignore sub less' equal equal;", "ignore sub less' equal greater;"]),
        ("greater_equal.liga", ["greater", "equal"], ["ignore sub greater' equal equal;"]),
        ("shift_left.liga", ["less", "less"], ["ignore sub less less' less;", "ignore sub less' less less;"]),
        ("shift_right.liga", ["greater", "greater"], ["ignore sub greater greater' greater;", "ignore sub greater' greater greater;"]),
        ("colon_equal.liga", ["colon", "equal"], ["ignore sub colon colon' equal;"]),
        ("colon_colon.liga", ["colon", "colon"], ["ignore sub colon colon' colon;", "ignore sub colon' colon colon;", "ignore sub colon' colon equal;"]),
        ("dot_dot.liga", ["period", "period"], ["ignore sub period period' period;", "ignore sub period' period period;", "ignore sub period' period equal;"]),
        ("pipe_right.liga", ["bar", "greater"], []),
        ("pipe_left.liga", ["less", "bar"], []),
        ("turnstile.liga", ["bar", "hyphen"], ["ignore sub bar' hyphen greater;"]),
        ("models.liga", ["bar", "equal"], []),
        ("bar_bar.liga", ["bar", "bar"], ["ignore sub bar bar' bar;", "ignore sub bar' bar bar;"]),
        ("slash_slash.liga", ["slash", "slash"], ["ignore sub slash slash' slash;", "ignore sub slash' slash slash;"]),
        ("plus_plus.liga", ["plus", "plus"], ["ignore sub plus plus' plus;", "ignore sub plus' plus plus;"]),
        ("minus_minus.liga", ["hyphen", "hyphen"], ["ignore sub hyphen hyphen' hyphen;", "ignore sub hyphen' hyphen hyphen;", "ignore sub hyphen' hyphen greater;", "ignore sub less hyphen' hyphen;"]),
    ]

    fea_lines = [
        "languagesystem DFLT dflt;",
        "languagesystem latn dflt;",
        "",
        "feature zero {",
        "  sub zero by zero.slash;",
        "} zero;",
        "",
        "feature calt {",
    ]
    for idx, (target, seq, ignores) in enumerate(rules):
        fea_lines.append(f"  lookup lig_{idx}_{target.replace('.', '_')} {{")
        for ig in ignores:
            fea_lines.append(f"    {ig}")
        if len(seq) == 2:
            g0, g1 = seq
            fea_lines.append(f"    sub {g0}' {g1} by _lig_spacer;")
            fea_lines.append(f"    sub _lig_spacer {g1}' by {target};")
        elif len(seq) == 3:
            g0, g1, g2 = seq
            fea_lines.append(f"    sub {g0}' {g1} {g2} by _lig_spacer;")
            fea_lines.append(f"    sub _lig_spacer {g1}' {g2} by _lig_spacer;")
            fea_lines.append(f"    sub _lig_spacer _lig_spacer {g2}' by {target};")
        fea_lines.append(f"  }} lig_{idx}_{target.replace('.', '_')};")
    fea_lines.append("} calt;")
    fea_lines.append("")

    return glyphs, "\n".join(fea_lines)
