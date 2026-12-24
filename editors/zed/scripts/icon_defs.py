"""Vector icon definitions (16x16 chamfered instrument geometry) for Stochology Zed icons.

Design language aligned with theme/tokens.css:
- Instrument corners are cut (chamfered corners, crisp geometric silhouettes), not pillowed.
- 16x16 viewBox, consistent 1.25px strokes and optical padding.
- Semantic color roles come strictly from T7 Nuclear Triad + T1-T7 spectral stops + metallic silver.
"""

from __future__ import annotations

from dataclasses import dataclass

# ---------------------------------------------------------------------------
# Palettes (exact T7 Dark & Light tokens from theme/tokens.css)
# ---------------------------------------------------------------------------

DARK_PAL = {
    "bg": "#0f1216",
    "surface": "#181d24",
    "ink": "#e6eaf0",
    "muted": "#9aa5b4",
    "silver": "#cbd5e1",
    "frame": "#4b5563",
    "hair": "#323b48",
    # Nuclear Triad
    "gov": "#ff906f",      # S_gov / T7 accent
    "vital": "#48cf8a",    # S_vital / T4 accent
    "epi": "#9fabff",      # S_epi / T2 accent
    # Spectral sites T1-T7
    "t1": "#c79eff",       # Violet
    "t2": "#96adff",       # Indigo
    "t3": "#4cc9ff",       # Blue / Cyan
    "t4": "#52d98c",       # Green
    "t5": "#f2cb4b",       # Yellow / Ochre
    "t6": "#ffa14d",       # Orange
    "t7": "#ff8078",       # Red
    # Soft fills (opaque-blended against #0f1216 for crisp resvg rendering)
    "folder_fill": "#19202a",
    "folder_open_fill": "#1f2835",
    "doc_fill": "#141920",
    "t1_fill": "#261c34",
    "t2_fill": "#1b2135",
    "t3_fill": "#132735",
    "t4_fill": "#132b20",
    "t5_fill": "#2d2614",
    "t6_fill": "#302015",
    "t7_fill": "#311b1b",
    "silver_fill": "#1e252e",
}

LIGHT_PAL = {
    "bg": "#f6f7f9",
    "surface": "#eceff3",
    "ink": "#11151c",
    "muted": "#4e5866",
    "silver": "#475569",
    "frame": "#94a3b8",
    "hair": "#bcc4cf",
    # Nuclear Triad
    "gov": "#a22d00",      # S_gov
    "vital": "#006e41",    # S_vital
    "epi": "#494cb6",      # S_epi
    # Spectral sites T1-T7
    "t1": "#6d28d9",
    "t2": "#3730a3",
    "t3": "#03669c",
    "t4": "#11723e",
    "t5": "#825b00",
    "t6": "#b54008",
    "t7": "#b91c1c",
    # Soft fills (opaque-blended against #f6f7f9)
    "folder_fill": "#e6eaef",
    "folder_open_fill": "#dce2ea",
    "doc_fill": "#f0f2f6",
    "t1_fill": "#ede6fa",
    "t2_fill": "#e5e6f7",
    "t3_fill": "#dfedf7",
    "t4_fill": "#e0f1e7",
    "t5_fill": "#f4ecd6",
    "t6_fill": "#f7e8de",
    "t7_fill": "#f6e3e3",
    "silver_fill": "#e2e7ee",
}


def svg_wrap(body: str) -> str:
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" '
        'viewBox="0 0 16 16" fill="none">'
        f"{body}</svg>\n"
    )


def _doc(p: dict[str, str], stroke: str, fill_key: str, inner: str) -> str:
    """Chamfered-corner instrument document frame + inner glyph."""
    fill = p[fill_key]
    frame = (
        f'<path d="M3.2 1.8h6.4l3.2 3.2v9.2l-1.0 1.0H3.2l-1.0-1.0V2.8l1.0-1.0Z" '
        f'fill="{fill}" stroke="{stroke}" stroke-width="1.15" stroke-linejoin="miter"/>'
        f'<path d="M9.6 1.8v3.2h3.2" stroke="{stroke}" stroke-width="1.05" stroke-linejoin="miter"/>'
    )
    return svg_wrap(frame + inner)


def _folder(p: dict[str, str], stroke: str, fill_key: str, badge: str = "", open_state: bool = False) -> str:
    """Chamfered-corner instrument folder (collapsed or expanded) + optional crisp emblem."""
    fill = p[fill_key]
    if open_state:
        base = (
            f'<path d="M1.5 3.6L2.6 2.5h3.5l1.3 1.3h5.9l1.0 1.0v1.9H2.8L1.5 12.1V3.6Z" '
            f'fill="{fill}" stroke="{stroke}" stroke-width="1.1" stroke-linejoin="miter"/>'
            f'<path d="M2.6 6.7h12.2l-1.4 6.1-0.9 0.7H2.0l-0.6-0.9 1.2-5.9Z" '
            f'fill="{p["bg"]}" fill-opacity="0.82" stroke="{stroke}" stroke-width="1.15" stroke-linejoin="miter"/>'
        )
    else:
        base = (
            f'<path d="M1.5 3.6L2.6 2.5h3.5l1.3 1.3h6.1l1.0 1.0v7.7l-1.0 1.0H2.5l-1.0-1.0V3.6Z" '
            f'fill="{fill}" stroke="{stroke}" stroke-width="1.15" stroke-linejoin="miter"/>'
            f'<path d="M1.5 5.4h13" stroke="{stroke}" stroke-width="0.9" stroke-opacity="0.45"/>'
        )
    return svg_wrap(base + badge)


def _chevron(p: dict[str, str], expanded: bool) -> str:
    col = p["silver"]
    if expanded:
        return svg_wrap(
            f'<path d="M4.2 6.0L8 10.0l3.8-4.0" stroke="{col}" stroke-width="1.35" '
            f'stroke-linecap="square" stroke-linejoin="miter"/>'
        )
    return svg_wrap(
        f'<path d="M6.0 4.2L10.0 8.0l-4.0 3.8" stroke="{col}" stroke-width="1.35" '
        f'stroke-linecap="square" stroke-linejoin="miter"/>'
    )


def _stokhos_eye(cx: float, cy: float, r: float, p: dict[str, str], stroke: str) -> str:
    """Miniature Stókhos crosshair + metallic silver pupil."""
    ri = max(0.9, r * 0.48)
    arm = r + 1.5
    return (
        f'<line x1="{cx-arm:.2f}" y1="{cy:.2f}" x2="{cx-r:.2f}" y2="{cy:.2f}" stroke="{stroke}" stroke-width="1.05"/>'
        f'<line x1="{cx+r:.2f}" y1="{cy:.2f}" x2="{cx+arm:.2f}" y2="{cy:.2f}" stroke="{stroke}" stroke-width="1.05"/>'
        f'<line x1="{cx:.2f}" y1="{cy-arm:.2f}" x2="{cx:.2f}" y2="{cy-r:.2f}" stroke="{stroke}" stroke-width="1.05"/>'
        f'<line x1="{cx:.2f}" y1="{cy+r:.2f}" x2="{cx:.2f}" y2="{cy+arm:.2f}" stroke="{stroke}" stroke-width="1.05"/>'
        f'<circle cx="{cx:.2f}" cy="{cy:.2f}" r="{r:.2f}" fill="{p["bg"]}" stroke="{stroke}" stroke-width="1.15"/>'
        f'<circle cx="{cx:.2f}" cy="{cy:.2f}" r="{ri:.2f}" fill="{stroke}"/>'
    )


def _triad_mark(cx: float, cy: float, r: float, p: dict[str, str]) -> str:
    """Miniature equilateral Nuclear Triad (S_epi top, S_vital left, S_gov right)."""
    x1, y1 = cx, cy - r
    x2, y2 = cx - r * 0.87, cy + r * 0.55
    x3, y3 = cx + r * 0.87, cy + r * 0.55
    return (
        f'<polygon points="{x1:.2f},{y1:.2f} {x3:.2f},{y3:.2f} {x2:.2f},{y2:.2f}" '
        f'stroke="{p["silver"]}" stroke-width="0.95" stroke-linejoin="miter" fill="none"/>'
        f'<circle cx="{x1:.2f}" cy="{y1:.2f}" r="1.45" fill="{p["epi"]}"/>'
        f'<circle cx="{x2:.2f}" cy="{y2:.2f}" r="1.45" fill="{p["vital"]}"/>'
        f'<circle cx="{x3:.2f}" cy="{y3:.2f}" r="1.45" fill="{p["gov"]}"/>'
    )


# ---------------------------------------------------------------------------
# File Icon Builders
# ---------------------------------------------------------------------------

def build_file_icons(p: dict[str, str]) -> dict[str, str]:
    icons: dict[str, str] = {}

    # Default / generic chamfered document
    icons["file"] = _doc(
        p, p["silver"], "doc_fill",
        f'<line x1="4.8" y1="7.8" x2="10.8" y2="7.8" stroke="{p["muted"]}" stroke-width="1.1"/>'
        f'<line x1="4.8" y1="10.3" x2="10.8" y2="10.3" stroke="{p["muted"]}" stroke-width="1.1"/>'
        f'<line x1="4.8" y1="12.8" x2="8.5" y2="12.8" stroke="{p["muted"]}" stroke-width="1.1"/>',
    )

    # --- Stochology signature canonical files ---
    icons["stoch-agents"] = svg_wrap(
        f'<circle cx="8" cy="8.4" r="6.1" fill="{p["surface"]}" stroke="{p["silver"]}" stroke-width="0.85" stroke-dasharray="1.8 1.4"/>'
        + _triad_mark(8, 8.7, 4.7, p)
        + f'<circle cx="8" cy="8.9" r="1.55" fill="{p["bg"]}" stroke="{p["silver"]}" stroke-width="0.95"/>'
        f'<circle cx="8" cy="8.9" r="0.6" fill="{p["ink"]}"/>'
    )
    icons["stoch-egm"] = svg_wrap(
        f'<polygon points="8,1.5 14,4.9 14,11.1 8,14.5 2,11.1 2,4.9" fill="{p["t2_fill"]}" stroke="{p["epi"]}" stroke-width="1.2" stroke-linejoin="miter"/>'
        f'<polygon points="8,4.0 11.7,10.5 4.3,10.5" fill="none" stroke="{p["silver"]}" stroke-width="1.05" stroke-linejoin="miter"/>'
        f'<circle cx="8" cy="8.3" r="1.2" fill="{p["gov"]}"/>'
    )
    icons["stoch-summary"] = _doc(
        p, p["epi"], "t2_fill",
        f'<rect x="4.5" y="6.8" width="1.6" height="1.6" fill="{p["epi"]}"/>'
        f'<line x1="7.2" y1="7.6" x2="11.2" y2="7.6" stroke="{p["silver"]}" stroke-width="1.15"/>'
        f'<rect x="4.5" y="9.5" width="1.6" height="1.6" fill="{p["vital"]}"/>'
        f'<line x1="7.2" y1="10.3" x2="11.2" y2="10.3" stroke="{p["silver"]}" stroke-width="1.15"/>'
        f'<rect x="4.5" y="12.2" width="1.6" height="1.6" fill="{p["gov"]}"/>'
        f'<line x1="7.2" y1="13.0" x2="10.0" y2="13.0" stroke="{p["silver"]}" stroke-width="1.15"/>',
    )
    icons["stoch-citation"] = _doc(
        p, p["t5"], "t5_fill",
        f'<circle cx="7.8" cy="8.2" r="2.5" fill="none" stroke="{p["t5"]}" stroke-width="1.15"/>'
        f'<path d="M6.4 10.4L5.6 13.7l2.2-1.1 2.2 1.1-0.8-3.3" fill="{p["t5"]}" fill-opacity="0.35" stroke="{p["t5"]}" stroke-width="1.05" stroke-linejoin="miter"/>',
    )
    icons["stoch-manifest"] = svg_wrap(
        f'<path d="M2.8 2.2h10.4l1.0 1.0v9.6l-1.0 1.0H2.8l-1.0-1.0V3.2l1.0-1.0Z" fill="{p["t6_fill"]}" stroke="{p["gov"]}" stroke-width="1.15"/>'
        f'<line x1="4.4" y1="5.6" x2="11.6" y2="5.6" stroke="{p["gov"]}" stroke-width="1.15"/>'
        f'<line x1="4.4" y1="8.2" x2="9.2" y2="8.2" stroke="{p["silver"]}" stroke-width="1.1"/>'
        f'<circle cx="11.1" cy="8.2" r="1.05" fill="{p["vital"]}"/>'
        f'<line x1="4.4" y1="10.8" x2="7.5" y2="10.8" stroke="{p["silver"]}" stroke-width="1.1"/>'
        f'<circle cx="10.0" cy="10.8" r="1.05" fill="{p["epi"]}"/>'
    )
    icons["stoch-spectrum"] = svg_wrap(
        f'<rect x="1.8" y="3.0" width="12.4" height="10.0" rx="1" fill="{p["surface"]}" stroke="{p["silver"]}" stroke-width="1.05"/>'
        f'<rect x="3.1" y="4.5" width="1.4" height="7.0" fill="{p["t1"]}"/>'
        f'<rect x="4.5" y="4.5" width="1.4" height="7.0" fill="{p["t2"]}"/>'
        f'<rect x="5.9" y="4.5" width="1.4" height="7.0" fill="{p["t3"]}"/>'
        f'<rect x="7.3" y="4.5" width="1.4" height="7.0" fill="{p["t4"]}"/>'
        f'<rect x="8.7" y="4.5" width="1.4" height="7.0" fill="{p["t5"]}"/>'
        f'<rect x="10.1" y="4.5" width="1.4" height="7.0" fill="{p["t6"]}"/>'
        f'<rect x="11.5" y="4.5" width="1.4" height="7.0" fill="{p["t7"]}"/>'
    )
    icons["stoch-vectors"] = svg_wrap(
        f'<rect x="2.0" y="2.0" width="12.0" height="12.0" fill="{p["t3_fill"]}" stroke="{p["t3"]}" stroke-width="1.15"/>'
        f'<path d="M2 6h12M2 10h12M6 2v12M10 2v12" stroke="{p["t3"]}" stroke-width="0.8" stroke-opacity="0.55"/>'
        f'<circle cx="6" cy="10" r="1.25" fill="{p["vital"]}"/>'
        f'<circle cx="10" cy="6" r="1.25" fill="{p["gov"]}"/>'
        f'<line x1="6" y1="10" x2="10" y2="6" stroke="{p["ink"]}" stroke-width="1.05"/>'
    )
    icons["stoch-zed"] = svg_wrap(
        f'<polygon points="3.0,2.2 13.0,2.2 14.0,3.2 14.0,12.8 13.0,13.8 3.0,13.8 2.0,12.8 2.0,3.2" fill="{p["t2_fill"]}" stroke="{p["epi"]}" stroke-width="1.15"/>'
        f'<path d="M4.6 5.2h6.8L5.0 10.8h6.4" stroke="{p["ink"]}" stroke-width="1.35" stroke-linecap="square" stroke-linejoin="miter"/>'
        f'<circle cx="11.4" cy="5.2" r="1.0" fill="{p["gov"]}"/>'
    )
    icons["readme"] = _doc(
        p, p["t3"], "t3_fill",
        f'<circle cx="7.6" cy="6.9" r="0.95" fill="{p["t3"]}"/>'
        f'<path d="M7.6 8.9v3.9M6.2 8.9h1.4M6.0 12.8h3.2" stroke="{p["t3"]}" stroke-width="1.2" stroke-linecap="square"/>',
    )
    icons["license"] = svg_wrap(
        f'<path d="M8 1.6L13.4 3.4v4.7c0 3.3-2.3 5.3-5.4 6.4-3.1-1.1-5.4-3.1-5.4-6.4V3.4L8 1.6Z" fill="{p["t5_fill"]}" stroke="{p["t5"]}" stroke-width="1.15" stroke-linejoin="miter"/>'
        f'<path d="M5.6 8.1l1.7 1.7 3.2-3.4" stroke="{p["t5"]}" stroke-width="1.25" stroke-linecap="square" stroke-linejoin="miter"/>'
    )
    icons["changelog"] = _doc(
        p, p["t4"], "t4_fill",
        f'<path d="M5.0 7.5h5.8M5.0 10.0h4.2M5.0 12.5h5.0" stroke="{p["t4"]}" stroke-width="1.15" stroke-linecap="square"/>'
        f'<circle cx="11.0" cy="10.0" r="0.95" fill="{p["gov"]}"/>',
    )

    # --- Core languages of the repository ---
    icons["rust"] = svg_wrap(
        f'<polygon points="8,1.5 10.1,3.2 12.8,3.2 13.0,5.8 14.7,8 13.0,10.2 12.8,12.8 10.1,12.8 8,14.5 5.9,12.8 3.2,12.8 3.0,10.2 1.3,8 3.0,5.8 3.2,3.2 5.9,3.2" '
        f'fill="{p["t6_fill"]}" stroke="{p["gov"]}" stroke-width="1.1" stroke-linejoin="miter"/>'
        f'<path d="M5.6 10.8V5.4h3.2c1.2 0 1.9 0.7 1.9 1.6s-0.7 1.6-1.9 1.6H5.6M8.3 8.6l2.3 2.2" stroke="{p["ink"]}" stroke-width="1.25" stroke-linecap="square" stroke-linejoin="miter"/>'
    )
    icons["cargo"] = svg_wrap(
        f'<polygon points="8,1.8 13.8,4.9 13.8,11.1 8,14.2 2.2,11.1 2.2,4.9" fill="{p["t6_fill"]}" stroke="{p["t6"]}" stroke-width="1.15" stroke-linejoin="miter"/>'
        f'<path d="M2.2 4.9L8 8.0l5.8-3.1M8 8.0v6.2" stroke="{p["t6"]}" stroke-width="1.1"/>'
        f'<path d="M5.1 3.35L10.9 6.45" stroke="{p["gov"]}" stroke-width="1.05"/>'
    )
    icons["lean"] = svg_wrap(
        f'<polygon points="8,1.6 13.6,4.8 13.6,11.2 8,14.4 2.4,11.2 2.4,4.8" fill="{p["t1_fill"]}" stroke="{p["t1"]}" stroke-width="1.15" stroke-linejoin="miter"/>'
        f'<path d="M5.2 4.5v7.0M5.2 8.0h5.4" stroke="{p["ink"]}" stroke-width="1.4" stroke-linecap="square"/>'
        f'<circle cx="10.9" cy="4.8" r="1.0" fill="{p["t1"]}"/>'
    )
    icons["olean"] = svg_wrap(
        f'<polygon points="8,2.0 13.2,5.0 13.2,11.0 8,14.0 2.8,11.0 2.8,5.0" fill="{p["t1_fill"]}" stroke="{p["muted"]}" stroke-width="1.05" stroke-dasharray="2.1 1.4"/>'
        f'<path d="M5.8 5.4v5.2M5.8 8.0h4.2" stroke="{p["t1"]}" stroke-width="1.15" stroke-linecap="square"/>'
    )
    icons["python"] = svg_wrap(
        f'<path d="M4.2 3.0h5.2l1.2 1.2v3.3H5.4L3.0 9.0V4.2L4.2 3.0Z" fill="{p["t3_fill"]}" stroke="{p["t3"]}" stroke-width="1.15" stroke-linejoin="miter"/>'
        f'<path d="M11.8 13.0H6.6l-1.2-1.2V8.5h5.2l2.4-1.5v4.8l-1.2 1.2Z" fill="{p["t5_fill"]}" stroke="{p["t5"]}" stroke-width="1.15" stroke-linejoin="miter"/>'
        f'<circle cx="5.9" cy="5.2" r="0.85" fill="{p["t3"]}"/>'
        f'<circle cx="10.1" cy="10.8" r="0.85" fill="{p["t5"]}"/>'
    )
    icons["markdown"] = svg_wrap(
        f'<rect x="1.5" y="3.0" width="13.0" height="10.0" fill="{p["t2_fill"]}" stroke="{p["epi"]}" stroke-width="1.15"/>'
        f'<path d="M3.3 10.6V5.4l1.9 2.5 1.9-2.5v5.2" stroke="{p["ink"]}" stroke-width="1.2" stroke-linecap="square" stroke-linejoin="miter"/>'
        f'<path d="M10.9 5.3v4.8M9.1 8.4l1.8 2.0 1.8-2.0" stroke="{p["epi"]}" stroke-width="1.2" stroke-linecap="square" stroke-linejoin="miter"/>'
    )
    icons["mdx"] = svg_wrap(
        f'<rect x="1.5" y="3.0" width="13.0" height="10.0" fill="{p["t5_fill"]}" stroke="{p["t5"]}" stroke-width="1.15"/>'
        f'<path d="M3.1 10.5V5.5l1.8 2.3 1.8-2.3v5.0" stroke="{p["ink"]}" stroke-width="1.15" stroke-linecap="square" stroke-linejoin="miter"/>'
        f'<path d="M9.1 5.6l3.6 4.8M12.7 5.6l-3.6 4.8" stroke="{p["t5"]}" stroke-width="1.25" stroke-linecap="square"/>'
    )
    icons["asciidoc"] = _doc(
        p, p["t2"], "t2_fill",
        f'<path d="M5.2 12.6L7.8 6.4l2.6 6.2M6.1 10.6h3.4" stroke="{p["t2"]}" stroke-width="1.2" stroke-linecap="square" stroke-linejoin="miter"/>',
    )
    icons["javascript"] = svg_wrap(
        f'<rect x="2.0" y="2.0" width="12.0" height="12.0" fill="{p["t5_fill"]}" stroke="{p["t5"]}" stroke-width="1.15"/>'
        f'<path d="M6.8 6.3v4.4c0 1.0-0.6 1.5-1.6 1.5h-0.8" stroke="{p["t5"]}" stroke-width="1.35" stroke-linecap="square"/>'
        f'<path d="M12.1 7.2c-0.4-0.6-1.0-0.9-1.8-0.9-0.9 0-1.5 0.5-1.5 1.2s0.5 1.0 1.5 1.3c1.0 0.3 1.9 0.7 1.9 1.7s-0.8 1.6-2.0 1.6c-0.9 0-1.6-0.4-2.0-1.0" stroke="{p["ink"]}" stroke-width="1.2" stroke-linecap="square"/>'
    )
    icons["typescript"] = svg_wrap(
        f'<rect x="2.0" y="2.0" width="12.0" height="12.0" fill="{p["t3_fill"]}" stroke="{p["t3"]}" stroke-width="1.15"/>'
        f'<path d="M3.6 6.4h4.4M5.8 6.4v5.8" stroke="{p["ink"]}" stroke-width="1.3" stroke-linecap="square"/>'
        f'<path d="M12.3 7.2c-0.4-0.6-0.9-0.8-1.6-0.8-0.8 0-1.4 0.5-1.4 1.1s0.5 0.9 1.4 1.2c0.9 0.3 1.7 0.7 1.7 1.6s-0.7 1.5-1.8 1.5c-0.8 0-1.5-0.3-1.9-0.9" stroke="{p["t3"]}" stroke-width="1.2" stroke-linecap="square"/>'
    )
    icons["react-ts"] = svg_wrap(
        f'<ellipse cx="8" cy="8" rx="6.2" ry="2.4" stroke="{p["t3"]}" stroke-width="1.05"/>'
        f'<ellipse cx="8" cy="8" rx="6.2" ry="2.4" transform="rotate(60 8 8)" stroke="{p["t3"]}" stroke-width="1.05"/>'
        f'<ellipse cx="8" cy="8" rx="6.2" ry="2.4" transform="rotate(120 8 8)" stroke="{p["t3"]}" stroke-width="1.05"/>'
        f'<circle cx="8" cy="8" r="1.4" fill="{p["t3"]}"/>'
    )
    icons["react-js"] = svg_wrap(
        f'<ellipse cx="8" cy="8" rx="6.2" ry="2.4" stroke="{p["t5"]}" stroke-width="1.05"/>'
        f'<ellipse cx="8" cy="8" rx="6.2" ry="2.4" transform="rotate(60 8 8)" stroke="{p["t5"]}" stroke-width="1.05"/>'
        f'<ellipse cx="8" cy="8" rx="6.2" ry="2.4" transform="rotate(120 8 8)" stroke="{p["t5"]}" stroke-width="1.05"/>'
        f'<circle cx="8" cy="8" r="1.4" fill="{p["t5"]}"/>'
    )
    icons["c"] = svg_wrap(
        f'<polygon points="8,1.7 13.5,4.9 13.5,11.1 8,14.3 2.5,11.1 2.5,4.9" fill="{p["t2_fill"]}" stroke="{p["t2"]}" stroke-width="1.15"/>'
        f'<path d="M10.4 6.2A2.9 2.9 0 1 0 10.4 9.8" stroke="{p["ink"]}" stroke-width="1.5" stroke-linecap="square"/>'
    )
    icons["cpp"] = svg_wrap(
        f'<polygon points="8,1.7 13.5,4.9 13.5,11.1 8,14.3 2.5,11.1 2.5,4.9" fill="{p["t2_fill"]}" stroke="{p["epi"]}" stroke-width="1.15"/>'
        f'<path d="M8.1 6.3A2.3 2.3 0 1 0 8.1 9.7" stroke="{p["ink"]}" stroke-width="1.35" stroke-linecap="square"/>'
        f'<path d="M9.6 8h2.6M10.9 6.7v2.6" stroke="{p["epi"]}" stroke-width="1.15" stroke-linecap="square"/>'
    )
    icons["header"] = svg_wrap(
        f'<polygon points="8,1.7 13.5,4.9 13.5,11.1 8,14.3 2.5,11.1 2.5,4.9" fill="{p["t1_fill"]}" stroke="{p["t1"]}" stroke-width="1.15"/>'
        f'<path d="M5.6 5.2v5.6M10.4 5.2v5.6M5.6 8h4.8" stroke="{p["ink"]}" stroke-width="1.35" stroke-linecap="square"/>'
    )
    icons["go"] = svg_wrap(
        f'<rect x="1.8" y="3.8" width="12.4" height="8.4" fill="{p["t3_fill"]}" stroke="{p["t3"]}" stroke-width="1.15"/>'
        f'<path d="M6.8 6.8H4.6v2.6h2.2V8.2H5.8M9.3 6.6a1.5 1.5 0 1 0 0 3.0 1.5 1.5 0 1 0 0-3.0Z" stroke="{p["ink"]}" stroke-width="1.15" stroke-linecap="square"/>'
    )
    icons["zig"] = svg_wrap(
        f'<rect x="2.0" y="2.0" width="12.0" height="12.0" fill="{p["t6_fill"]}" stroke="{p["t6"]}" stroke-width="1.15"/>'
        f'<path d="M4.0 5.4h4.5L4.0 10.6h8.0l-4.5-5.2" stroke="{p["t6"]}" stroke-width="1.35" stroke-linecap="square" stroke-linejoin="miter"/>'
    )
    icons["java"] = _doc(
        p, p["t7"], "t7_fill",
        f'<path d="M5.0 9.4h4.6v2.0a2.3 2.3 0 0 1-4.6 0V9.4ZM9.6 9.8h1.1a0.9 0.9 0 0 1 0 1.8H9.6" stroke="{p["t7"]}" stroke-width="1.1"/>'
        f'<path d="M6.2 7.8c0-0.9 1.0-1.0 1.0-1.9M8.3 7.8c0-0.9 1.0-1.0 1.0-1.9" stroke="{p["silver"]}" stroke-width="0.95"/>',
    )
    icons["kotlin"] = svg_wrap(
        f'<polygon points="2.2,2.2 13.8,2.2 8.2,8 13.8,13.8 2.2,13.8" fill="{p["t1_fill"]}" stroke="{p["t1"]}" stroke-width="1.15" stroke-linejoin="miter"/>'
        f'<path d="M2.2 13.8L13.8 2.2M2.2 2.2L8.2 8" stroke="{p["gov"]}" stroke-width="1.05" stroke-opacity="0.7"/>'
    )
    icons["ruby"] = svg_wrap(
        f'<polygon points="4.6,2.4 11.4,2.4 14.2,6.0 8,13.8 1.8,6.0" fill="{p["t7_fill"]}" stroke="{p["t7"]}" stroke-width="1.15" stroke-linejoin="miter"/>'
        f'<path d="M1.8 6.0h12.4M4.6 2.4L8 6.0l3.4-3.6M8 6.0v7.8" stroke="{p["t7"]}" stroke-width="0.95"/>'
    )
    icons["php"] = svg_wrap(
        f'<rect x="1.3" y="4.2" width="13.4" height="7.6" fill="{p["t2_fill"]}" stroke="{p["t2"]}" stroke-width="1.15"/>'
        f'<path d="M3.6 10.2V6.3h1.6c0.8 0 1.2 0.4 1.2 1.0s-0.4 1.0-1.2 1.0H3.6M7.2 10.2V5.8M7.2 7.8h1.8v2.4M10.4 10.2V6.3h1.6c0.8 0 1.2 0.4 1.2 1.0s-0.4 1.0-1.2 1.0h-1.6" stroke="{p["ink"]}" stroke-width="1.05" stroke-linecap="square"/>'
    )
    icons["swift"] = svg_wrap(
        f'<rect x="2.0" y="2.0" width="12.0" height="12.0" fill="{p["t6_fill"]}" stroke="{p["t6"]}" stroke-width="1.15"/>'
        f'<path d="M4.2 10.5c2.2 0.5 4.4-0.3 6.2-2.4L5.6 5.2M9.2 4.3c1.5 1.8 2.2 3.9 2.2 6.0l1.1 1.2" stroke="{p["t6"]}" stroke-width="1.25" stroke-linecap="square"/>'
    )
    icons["lua"] = svg_wrap(
        f'<circle cx="7.4" cy="8.6" r="5.3" fill="{p["t2_fill"]}" stroke="{p["t2"]}" stroke-width="1.15"/>'
        f'<circle cx="9.1" cy="6.8" r="1.5" fill="{p["bg"]}" stroke="{p["ink"]}" stroke-width="1.0"/>'
        f'<circle cx="12.8" cy="3.2" r="1.4" fill="{p["t3"]}"/>'
    )
    icons["r"] = svg_wrap(
        f'<circle cx="8" cy="8" r="5.9" fill="{p["t3_fill"]}" stroke="{p["t3"]}" stroke-width="1.15"/>'
        f'<path d="M5.9 11.2V5.0h2.8c1.1 0 1.8 0.6 1.8 1.5s-0.7 1.5-1.8 1.5H5.9M8.3 8.0l2.4 3.2" stroke="{p["ink"]}" stroke-width="1.3" stroke-linecap="square" stroke-linejoin="miter"/>'
    )
    icons["julia"] = svg_wrap(
        f'<circle cx="8" cy="4.8" r="2.2" fill="{p["vital"]}"/>'
        f'<circle cx="4.6" cy="10.8" r="2.2" fill="{p["t7"]}"/>'
        f'<circle cx="11.4" cy="10.8" r="2.2" fill="{p["t1"]}"/>'
    )
    icons["haskell"] = svg_wrap(
        f'<path d="M2.0 3.6l3.3 4.4-3.3 4.4M5.4 3.6l3.3 4.4-3.3 4.4M8.7 3.6l3.9 8.8" stroke="{p["t1"]}" stroke-width="1.35" stroke-linecap="square" stroke-linejoin="miter"/>'
        f'<path d="M10.4 6.6h3.8M11.6 9.3h2.6" stroke="{p["epi"]}" stroke-width="1.2" stroke-linecap="square"/>'
    )
    icons["elixir"] = svg_wrap(
        f'<path d="M8.2 1.8C6.6 4.7 3.8 7.5 3.8 10.3a4.2 4.2 0 0 0 8.4 0c0-2.5-2.0-5.1-4.0-8.5Z" fill="{p["t1_fill"]}" stroke="{p["t1"]}" stroke-width="1.2" stroke-linejoin="miter"/>'
        f'<path d="M6.4 10.7a2.0 2.0 0 0 0 2.3 1.7" stroke="{p["ink"]}" stroke-width="1.05" stroke-linecap="square"/>'
    )

    # --- Web & templates ---
    icons["html"] = svg_wrap(
        f'<path d="M2.5 2.0h11.0l-1.0 10.2L8 14.0l-4.5-1.8L2.5 2.0Z" fill="{p["t6_fill"]}" stroke="{p["t6"]}" stroke-width="1.15" stroke-linejoin="miter"/>'
        f'<path d="M5.2 5.4L3.9 8.0l1.3 2.6M10.8 5.4l1.3 2.6-1.3 2.6M8.8 5.0L7.2 11.0" stroke="{p["ink"]}" stroke-width="1.05" stroke-linecap="square"/>'
    )
    icons["handlebars"] = svg_wrap(
        f'<rect x="1.8" y="2.8" width="12.4" height="10.4" fill="{p["t6_fill"]}" stroke="{p["gov"]}" stroke-width="1.15"/>'
        f'<path d="M5.4 5.2C4.2 5.2 4.5 7.4 3.4 8.0c1.1 0.6 0.8 2.8 2.0 2.8M10.6 5.2c1.2 0 0.9 2.2 2.0 2.8-1.1 0.6-0.8 2.8-2.0 2.8" stroke="{p["ink"]}" stroke-width="1.2" stroke-linecap="square"/>'
    )
    icons["css"] = svg_wrap(
        f'<path d="M2.5 2.0h11.0l-1.0 10.2L8 14.0l-4.5-1.8L2.5 2.0Z" fill="{p["t3_fill"]}" stroke="{p["t3"]}" stroke-width="1.15" stroke-linejoin="miter"/>'
        f'<path d="M5.3 5.5h5.4l-0.4 2.4H6.1M5.6 10.2l2.4 0.9 2.4-0.9 0.2-2.3" stroke="{p["ink"]}" stroke-width="1.15" stroke-linecap="square" stroke-linejoin="miter"/>'
    )
    icons["scss"] = svg_wrap(
        f'<rect x="2.0" y="2.0" width="12.0" height="12.0" fill="{p["t1_fill"]}" stroke="{p["t1"]}" stroke-width="1.15"/>'
        f'<path d="M10.7 5.7c-0.7-0.7-2.2-0.9-3.4-0.2-1.2 0.7-1.2 1.8 0 2.3l1.4 0.6c1.2 0.5 1.2 1.8-0.3 2.3-1.2 0.4-2.5 0.1-3.1-0.6" stroke="{p["ink"]}" stroke-width="1.2" stroke-linecap="square"/>'
    )

    # --- Data, Config & Schemas ---
    icons["json"] = svg_wrap(
        f'<path d="M5.5 2.8C4.0 2.8 4.4 6.6 2.8 8.0c1.6 1.4 1.2 5.2 2.7 5.2M10.5 2.8c1.5 0 1.1 3.8 2.7 5.2-1.6 1.4-1.2 5.2-2.7 5.2" stroke="{p["t5"]}" stroke-width="1.35" stroke-linecap="square" stroke-linejoin="miter"/>'
        f'<circle cx="8" cy="8" r="1.15" fill="{p["silver"]}"/>'
    )
    icons["toml"] = svg_wrap(
        f'<path d="M5.0 2.4H2.4v11.2H5.0M11.0 2.4h2.6v11.2H11.0" stroke="{p["gov"]}" stroke-width="1.3" stroke-linecap="square"/>'
        f'<path d="M5.3 5.2h5.4M8.0 5.2v6.6" stroke="{p["ink"]}" stroke-width="1.4" stroke-linecap="square"/>'
    )
    icons["yaml"] = svg_wrap(
        f'<path d="M3.0 3.0l3.0 4.4v5.6M9.0 3.0L6.0 7.4" stroke="{p["t7"]}" stroke-width="1.35" stroke-linecap="square" stroke-linejoin="miter"/>'
        f'<line x1="9.6" y1="6.2" x2="13.4" y2="6.2" stroke="{p["silver"]}" stroke-width="1.15"/>'
        f'<line x1="9.6" y1="9.1" x2="13.4" y2="9.1" stroke="{p["silver"]}" stroke-width="1.15"/>'
        f'<line x1="9.6" y1="12.0" x2="12.4" y2="12.0" stroke="{p["silver"]}" stroke-width="1.15"/>'
    )
    icons["xml"] = svg_wrap(
        f'<path d="M5.0 4.4L1.8 8.0l3.2 3.6M11.0 4.4l3.2 3.6-3.2 3.6" stroke="{p["t6"]}" stroke-width="1.3" stroke-linecap="square" stroke-linejoin="miter"/>'
        f'<line x1="9.2" y1="3.4" x2="6.8" y2="12.6" stroke="{p["silver"]}" stroke-width="1.2"/>'
    )
    icons["config"] = svg_wrap(
        f'<polygon points="8,1.8 13.4,4.9 13.4,11.1 8,14.2 2.6,11.1 2.6,4.9" fill="{p["silver_fill"]}" stroke="{p["silver"]}" stroke-width="1.15"/>'
        f'<circle cx="8" cy="8" r="2.3" stroke="{p["ink"]}" stroke-width="1.25"/>'
    )
    icons["env"] = svg_wrap(
        f'<rect x="2.2" y="2.8" width="11.6" height="10.4" fill="{p["t5_fill"]}" stroke="{p["t5"]}" stroke-width="1.15"/>'
        f'<circle cx="6.2" cy="8.0" r="1.8" stroke="{p["t5"]}" stroke-width="1.2"/>'
        f'<path d="M8.0 8.0h4.2M10.8 8.0v1.8" stroke="{p["ink"]}" stroke-width="1.2" stroke-linecap="square"/>'
    )
    icons["database"] = svg_wrap(
        f'<ellipse cx="8" cy="4.0" rx="5.0" ry="1.8" fill="{p["t3_fill"]}" stroke="{p["t3"]}" stroke-width="1.15"/>'
        f'<path d="M3.0 4.0v8.0c0 1.0 2.2 1.8 5.0 1.8s5.0-0.8 5.0-1.8V4.0" stroke="{p["t3"]}" stroke-width="1.15"/>'
        f'<path d="M3.0 8.0c0 1.0 2.2 1.8 5.0 1.8s5.0-0.8 5.0-1.8" stroke="{p["t3"]}" stroke-width="1.05"/>'
    )
    icons["table"] = svg_wrap(
        f'<rect x="2.0" y="2.5" width="12.0" height="11.0" fill="{p["t4_fill"]}" stroke="{p["vital"]}" stroke-width="1.15"/>'
        f'<path d="M2.0 5.9h12.0M2.0 9.6h12.0M6.2 5.9v7.6M10.2 5.9v7.6" stroke="{p["vital"]}" stroke-width="0.95"/>'
    )
    icons["kv"] = svg_wrap(
        f'<rect x="2.0" y="2.5" width="12.0" height="11.0" fill="{p["t2_fill"]}" stroke="{p["epi"]}" stroke-width="1.15"/>'
        f'<path d="M4.2 6.1h2.8M8.8 6.1h3.0M4.2 8.7h2.8M8.8 8.7h3.0M4.2 11.3h2.8M8.8 11.3h2.2" stroke="{p["ink"]}" stroke-width="1.05"/>'
        f'<circle cx="7.9" cy="6.1" r="0.6" fill="{p["epi"]}"/>'
        f'<circle cx="7.9" cy="8.7" r="0.6" fill="{p["vital"]}"/>'
        f'<circle cx="7.9" cy="11.3" r="0.6" fill="{p["gov"]}"/>'
    )

    # --- Shell, Infra, Build & Git ---
    icons["shell"] = svg_wrap(
        f'<rect x="1.8" y="2.8" width="12.4" height="10.4" fill="{p["t4_fill"]}" stroke="{p["vital"]}" stroke-width="1.15"/>'
        f'<path d="M4.1 6.0l2.4 2.0-2.4 2.0M7.7 10.2h3.9" stroke="{p["vital"]}" stroke-width="1.3" stroke-linecap="square" stroke-linejoin="miter"/>'
    )
    icons["docker"] = svg_wrap(
        f'<path d="M2.0 8.5h11.0l-1.0 3.7c-0.3 0.9-1.1 1.3-2.3 1.3H5.2c-2.0 0-3.2-1.4-3.2-3.5V8.5Z" fill="{p["t3_fill"]}" stroke="{p["t3"]}" stroke-width="1.15" stroke-linejoin="miter"/>'
        f'<rect x="4.0" y="6.0" width="2.0" height="2.0" fill="{p["t3"]}"/>'
        f'<rect x="6.6" y="6.0" width="2.0" height="2.0" fill="{p["t3"]}"/>'
        f'<rect x="9.2" y="6.0" width="2.0" height="2.0" fill="{p["t3"]}"/>'
        f'<rect x="6.6" y="3.4" width="2.0" height="2.0" fill="{p["t3"]}" fill-opacity="0.7"/>'
        f'<path d="M13.0 8.2l1.4-0.8" stroke="{p["t3"]}" stroke-width="1.2"/>'
    )
    icons["git"] = svg_wrap(
        f'<polygon points="8,1.5 14.5,8 8,14.5 1.5,8" fill="{p["t6_fill"]}" stroke="{p["gov"]}" stroke-width="1.15" stroke-linejoin="miter"/>'
        f'<line x1="8" y1="5.0" x2="8" y2="11.0" stroke="{p["gov"]}" stroke-width="1.1"/>'
        f'<line x1="8" y1="6.8" x2="10.4" y2="8.8" stroke="{p["gov"]}" stroke-width="1.1"/>'
        f'<circle cx="8" cy="5.0" r="1.2" fill="{p["gov"]}"/>'
        f'<circle cx="8" cy="11.0" r="1.2" fill="{p["gov"]}"/>'
        f'<circle cx="10.4" cy="8.8" r="1.2" fill="{p["gov"]}"/>'
    )
    icons["makefile"] = svg_wrap(
        f'<rect x="2.0" y="2.4" width="12.0" height="11.2" fill="{p["t6_fill"]}" stroke="{p["t6"]}" stroke-width="1.15"/>'
        f'<path d="M4.0 11.2V5.2l2.1 2.9 2.1-2.9v6.0" stroke="{p["ink"]}" stroke-width="1.15" stroke-linecap="square" stroke-linejoin="miter"/>'
        f'<path d="M10.4 5.2v6.0M10.4 8.2l2.0-2.1" stroke="{p["t6"]}" stroke-width="1.15" stroke-linecap="square"/>'
    )
    icons["lock"] = svg_wrap(
        f'<rect x="3.2" y="7.0" width="9.6" height="6.8" fill="{p["silver_fill"]}" stroke="{p["muted"]}" stroke-width="1.15"/>'
        f'<path d="M5.2 7.0V5.2a2.8 2.8 0 0 1 5.6 0V7.0" stroke="{p["muted"]}" stroke-width="1.2"/>'
        f'<circle cx="8" cy="10.4" r="1.1" fill="{p["silver"]}"/>'
    )
    icons["test"] = svg_wrap(
        f'<path d="M6.0 2.0h4.0M6.8 2.0v4.0L3.3 12.6l0.9 1.4h7.6l0.9-1.4L9.2 6.0V2.0" fill="{p["t4_fill"]}" stroke="{p["vital"]}" stroke-width="1.15" stroke-linejoin="miter"/>'
        f'<line x1="4.9" y1="9.8" x2="11.1" y2="9.8" stroke="{p["vital"]}" stroke-width="1.05"/>'
        f'<circle cx="7.0" cy="11.8" r="0.8" fill="{p["vital"]}"/>'
        f'<circle cx="9.6" cy="11.5" r="0.65" fill="{p["t4"]}"/>'
    )

    # --- Publishing, TeX, Docs, Logs ---
    icons["tex"] = _doc(
        p, p["vital"], "t4_fill",
        f'<path d="M4.4 7.8h3.4M6.1 7.8v4.6M8.9 7.8v4.6M8.9 7.8h2.5M8.9 10.1h2.0M8.9 12.4h2.5" stroke="{p["vital"]}" stroke-width="1.05" stroke-linecap="square"/>',
    )
    icons["pdf"] = _doc(
        p, p["t7"], "t7_fill",
        f'<path d="M4.5 12.4V7.4h2.0c0.9 0 1.4 0.5 1.4 1.3s-0.5 1.3-1.4 1.3H4.5M9.0 12.4V7.4h1.3c1.0 0 1.6 1.0 1.6 2.5s-0.6 2.5-1.6 2.5H9.0" stroke="{p["t7"]}" stroke-width="1.0" stroke-linecap="square"/>',
    )
    icons["text"] = _doc(
        p, p["muted"], "doc_fill",
        f'<line x1="4.7" y1="7.4" x2="10.9" y2="7.4" stroke="{p["ink"]}" stroke-width="1.0"/>'
        f'<line x1="4.7" y1="9.9" x2="10.9" y2="9.9" stroke="{p["muted"]}" stroke-width="1.0"/>'
        f'<line x1="4.7" y1="12.4" x2="8.8" y2="12.4" stroke="{p["muted"]}" stroke-width="1.0"/>',
    )
    icons["log"] = _doc(
        p, p["t5"], "t5_fill",
        f'<circle cx="5.2" cy="7.6" r="0.7" fill="{p["vital"]}"/>'
        f'<line x1="6.8" y1="7.6" x2="11.0" y2="7.6" stroke="{p["muted"]}" stroke-width="1.0"/>'
        f'<circle cx="5.2" cy="10.1" r="0.7" fill="{p["t5"]}"/>'
        f'<line x1="6.8" y1="10.1" x2="10.4" y2="10.1" stroke="{p["muted"]}" stroke-width="1.0"/>'
        f'<circle cx="5.2" cy="12.6" r="0.7" fill="{p["t7"]}"/>'
        f'<line x1="6.8" y1="12.6" x2="10.0" y2="12.6" stroke="{p["muted"]}" stroke-width="1.0"/>',
    )
    icons["diff"] = svg_wrap(
        f'<rect x="2.0" y="2.0" width="12.0" height="12.0" fill="{p["surface"]}" stroke="{p["silver"]}" stroke-width="1.1"/>'
        f'<path d="M5.0 5.6h6.0M8.0 2.9v5.4" stroke="{p["vital"]}" stroke-width="1.2" stroke-linecap="square"/>'
        f'<path d="M5.0 11.4h6.0" stroke="{p["t7"]}" stroke-width="1.25" stroke-linecap="square"/>'
    )

    # --- Media, Fonts, Binary, WASM, Archives ---
    icons["svg"] = svg_wrap(
        f'<rect x="2.0" y="2.0" width="12.0" height="12.0" fill="{p["t5_fill"]}" stroke="{p["t5"]}" stroke-width="1.15"/>'
        f'<path d="M3.6 11.6L7.0 5.0l3.0 4.6 2.4-3.0" stroke="{p["t5"]}" stroke-width="1.25" stroke-linecap="square" stroke-linejoin="miter"/>'
        f'<circle cx="7.0" cy="5.0" r="1.25" fill="{p["bg"]}" stroke="{p["ink"]}" stroke-width="0.9"/>'
        f'<circle cx="10.0" cy="9.6" r="1.25" fill="{p["bg"]}" stroke="{p["ink"]}" stroke-width="0.9"/>'
    )
    icons["image"] = svg_wrap(
        f'<rect x="1.8" y="2.6" width="12.4" height="10.8" fill="{p["t3_fill"]}" stroke="{p["t3"]}" stroke-width="1.15"/>'
        f'<path d="M2.6 12.2l3.4-4.0 2.4 2.6 1.8-2.0 3.2 3.4" stroke="{p["t3"]}" stroke-width="1.15" stroke-linejoin="miter"/>'
        f'<circle cx="10.8" cy="5.8" r="1.2" fill="{p["t5"]}"/>'
    )
    icons["font"] = svg_wrap(
        f'<rect x="2.0" y="2.0" width="12.0" height="12.0" fill="{p["t7_fill"]}" stroke="{p["gov"]}" stroke-width="1.15"/>'
        f'<path d="M4.6 11.8L8.0 4.2l3.4 7.6M5.8 9.2h4.4" stroke="{p["ink"]}" stroke-width="1.35" stroke-linecap="square" stroke-linejoin="miter"/>'
    )
    icons["wasm"] = svg_wrap(
        f'<path d="M2.0 2.4h4.2a1.8 1.8 0 0 0 3.6 0h4.2v11.2H2.0V2.4Z" fill="{p["t1_fill"]}" stroke="{p["t1"]}" stroke-width="1.15" stroke-linejoin="miter"/>'
        f'<path d="M4.2 6.8l1.1 4.2 1.2-3.0 1.2 3.0 1.1-4.2" stroke="{p["ink"]}" stroke-width="1.05" stroke-linecap="square" stroke-linejoin="miter"/>'
        f'<path d="M10.1 11.0l1.1-4.2 1.1 4.2M10.4 9.7h1.6" stroke="{p["t1"]}" stroke-width="0.95" stroke-linecap="square"/>'
    )
    icons["archive"] = svg_wrap(
        f'<rect x="2.2" y="2.2" width="11.6" height="11.6" fill="{p["t5_fill"]}" stroke="{p["t5"]}" stroke-width="1.15"/>'
        f'<path d="M7.0 3.2h2.0v1.4H7.0zM7.0 5.6h2.0v1.4H7.0zM7.0 8.0h2.0v1.4H7.0z" fill="{p["t5"]}"/>'
        f'<rect x="6.3" y="10.2" width="3.4" height="2.4" fill="none" stroke="{p["ink"]}" stroke-width="1.0"/>'
    )
    icons["binary"] = svg_wrap(
        f'<rect x="2.2" y="2.2" width="11.6" height="11.6" fill="{p["silver_fill"]}" stroke="{p["muted"]}" stroke-width="1.15"/>'
        f'<path d="M4.6 5.2h1.8v2.2H4.6zM9.0 5.2v2.4M4.8 9.4v2.4M8.8 9.4h1.8v2.2H8.8z" stroke="{p["silver"]}" stroke-width="1.1"/>'
    )
    icons["patch"] = _doc(
        p, p["t6"], "t6_fill",
        f'<path d="M5.0 8.4h4.2M7.1 6.3v4.2M5.0 12.2h4.2" stroke="{p["t6"]}" stroke-width="1.15" stroke-linecap="square"/>',
    )
    icons["audio"] = svg_wrap(
        f'<path d="M6.4 11.4V4.0l6.0-1.4v7.4" stroke="{p["t1"]}" stroke-width="1.25" stroke-linecap="square" stroke-linejoin="miter"/>'
        f'<circle cx="4.8" cy="11.8" r="1.8" fill="{p["t1_fill"]}" stroke="{p["t1"]}" stroke-width="1.15"/>'
        f'<circle cx="10.8" cy="10.4" r="1.8" fill="{p["t1_fill"]}" stroke="{p["t1"]}" stroke-width="1.15"/>'
    )
    icons["video"] = svg_wrap(
        f'<rect x="1.8" y="3.2" width="12.4" height="9.6" fill="{p["t7_fill"]}" stroke="{p["t7"]}" stroke-width="1.15"/>'
        f'<polygon points="6.6,5.8 10.8,8.0 6.6,10.2" fill="{p["t7"]}"/>'
    )

    return icons


# ---------------------------------------------------------------------------
# Folder Icon Builders (collapsed + expanded)
# ---------------------------------------------------------------------------

def _badge_specs(p: dict[str, str]) -> dict[str, tuple[str, str, str]]:
    """Map folder icon key -> (border_color, fill_key, inner_svg_badge)."""
    return {
        # Stochology signature folders
        "folder-book": (
            p["epi"], "t2_fill",
            f'<polygon points="10.8,7.0 13.6,11.8 8.0,11.8" fill="{p["bg"]}" stroke="{p["epi"]}" stroke-width="1.0" stroke-linejoin="miter"/>'
            f'<circle cx="10.8" cy="10.1" r="0.8" fill="{p["gov"]}"/>',
        ),
        "folder-crates": (
            p["gov"], "t6_fill",
            f'<polygon points="10.8,6.7 13.5,8.2 13.5,11.3 10.8,12.8 8.1,11.3 8.1,8.2" fill="{p["bg"]}" stroke="{p["gov"]}" stroke-width="1.0" stroke-linejoin="miter"/>'
            f'<path d="M8.1 8.2l2.7 1.5 2.7-1.5M10.8 9.7v3.1" stroke="{p["gov"]}" stroke-width="0.85"/>',
        ),
        "folder-formal": (
            p["t1"], "t1_fill",
            f'<path d="M9.0 7.1v5.2M9.0 9.7h4.2" stroke="{p["t1"]}" stroke-width="1.25" stroke-linecap="square"/>',
        ),
        "folder-theme": (
            p["t3"], "t3_fill",
            f'<rect x="7.8" y="8.0" width="1.1" height="4.2" fill="{p["t1"]}"/>'
            f'<rect x="8.9" y="8.0" width="1.1" height="4.2" fill="{p["t3"]}"/>'
            f'<rect x="10.0" y="8.0" width="1.1" height="4.2" fill="{p["t4"]}"/>'
            f'<rect x="11.1" y="8.0" width="1.1" height="4.2" fill="{p["t5"]}"/>'
            f'<rect x="12.2" y="8.0" width="1.1" height="4.2" fill="{p["gov"]}"/>',
        ),
        "folder-tools": (
            p["silver"], "silver_fill",
            _stokhos_eye(10.8, 9.7, 1.55, p, p["silver"]),
        ),
        "folder-bridge": (
            p["t1"], "t1_fill",
            f'<path d="M7.8 9.7h5.8M11.6 7.8l2.0 1.9-2.0 1.9" stroke="{p["t1"]}" stroke-width="1.15" stroke-linecap="square" stroke-linejoin="miter"/>'
            f'<circle cx="7.9" cy="9.7" r="1.1" fill="{p["vital"]}"/>',
        ),
        "folder-translations": (
            p["t4"], "t4_fill",
            f'<circle cx="10.8" cy="9.8" r="2.9" fill="{p["bg"]}" stroke="{p["t4"]}" stroke-width="1.0"/>'
            f'<ellipse cx="10.8" cy="9.8" rx="1.2" ry="2.9" stroke="{p["t4"]}" stroke-width="0.8"/>'
            f'<line x1="7.9" y1="9.8" x2="13.7" y2="9.8" stroke="{p["t4"]}" stroke-width="0.8"/>',
        ),
        "folder-reports": (
            p["t5"], "t5_fill",
            f'<rect x="7.8" y="9.8" width="1.4" height="2.6" fill="{p["epi"]}"/>'
            f'<rect x="9.9" y="7.6" width="1.4" height="4.8" fill="{p["vital"]}"/>'
            f'<rect x="12.0" y="8.7" width="1.4" height="3.7" fill="{p["gov"]}"/>',
        ),
        "folder-agents": (
            p["t3"], "t3_fill",
            _stokhos_eye(10.8, 9.7, 1.6, p, p["t3"]),
        ),
        "folder-github": (
            p["vital"], "t4_fill",
            f'<path d="M10.8 6.8l2.7 1.1v2.2c0 1.6-1.1 2.4-2.7 3.0-1.6-0.6-2.7-1.4-2.7-3.0V7.9l2.7-1.1Z" fill="{p["bg"]}" stroke="{p["vital"]}" stroke-width="1.0" stroke-linejoin="miter"/>'
            f'<path d="M9.6 9.8l0.9 0.9 1.6-1.7" stroke="{p["vital"]}" stroke-width="1.05" stroke-linecap="square"/>',
        ),
        "folder-media": (
            p["t5"], "t5_fill",
            f'<rect x="7.8" y="7.3" width="5.8" height="4.8" fill="{p["bg"]}" stroke="{p["t5"]}" stroke-width="0.95"/>'
            f'<path d="M8.4 11.4l1.6-1.8 1.2 1.2 0.8-0.9 1.2 1.5" stroke="{p["t5"]}" stroke-width="0.9"/>',
        ),
        "folder-fonts": (
            p["gov"], "t7_fill",
            f'<path d="M8.8 12.1l2.0-4.8 2.0 4.8M9.5 10.6h2.6" stroke="{p["gov"]}" stroke-width="1.15" stroke-linecap="square" stroke-linejoin="miter"/>',
        ),
        "folder-editors": (
            p["epi"], "t2_fill",
            f'<path d="M8.5 7.5h4.6l-4.2 4.6h4.2" stroke="{p["epi"]}" stroke-width="1.2" stroke-linecap="square" stroke-linejoin="miter"/>',
        ),
        # General engineering folders
        "folder-src": (
            p["t3"], "t3_fill",
            f'<path d="M9.6 7.8L7.9 9.7l1.7 1.9M12.0 7.8l1.7 1.9-1.7 1.9" stroke="{p["t3"]}" stroke-width="1.15" stroke-linecap="square" stroke-linejoin="miter"/>',
        ),
        "folder-lib": (
            p["t2"], "t2_fill",
            f'<path d="M8.2 7.5v4.6M10.4 7.5v4.6M12.6 7.5v4.6" stroke="{p["t2"]}" stroke-width="1.25" stroke-linecap="square"/>',
        ),
        "folder-tests": (
            p["vital"], "t4_fill",
            f'<path d="M9.7 7.1h2.2M10.1 7.1v1.8L8.3 12.0h5.0l-1.8-3.1V7.1" fill="{p["bg"]}" stroke="{p["vital"]}" stroke-width="0.95" stroke-linejoin="miter"/>',
        ),
        "folder-docs": (
            p["epi"], "t2_fill",
            f'<path d="M8.4 7.8h4.8M8.4 9.7h4.8M8.4 11.6h3.2" stroke="{p["epi"]}" stroke-width="1.05" stroke-linecap="square"/>',
        ),
        "folder-config": (
            p["silver"], "silver_fill",
            f'<circle cx="10.8" cy="9.8" r="2.2" fill="{p["bg"]}" stroke="{p["silver"]}" stroke-width="1.1"/>'
            f'<circle cx="10.8" cy="9.8" r="0.7" fill="{p["silver"]}"/>',
        ),
        "folder-dist": (
            p["muted"], "silver_fill",
            f'<rect x="8.3" y="7.5" width="5.0" height="4.6" fill="none" stroke="{p["muted"]}" stroke-width="1.05" stroke-dasharray="1.5 1.1"/>',
        ),
        "folder-git": (
            p["gov"], "t7_fill",
            f'<circle cx="9.6" cy="8.4" r="1.0" fill="{p["gov"]}"/>'
            f'<circle cx="9.6" cy="11.6" r="1.0" fill="{p["gov"]}"/>'
            f'<circle cx="12.2" cy="10.0" r="1.0" fill="{p["gov"]}"/>'
            f'<path d="M9.6 8.4v3.2M9.6 9.3l2.6 0.7" stroke="{p["gov"]}" stroke-width="0.95"/>',
        ),
        "folder-db": (
            p["t3"], "t3_fill",
            f'<ellipse cx="10.8" cy="7.9" rx="2.7" ry="1.0" fill="{p["bg"]}" stroke="{p["t3"]}" stroke-width="0.95"/>'
            f'<path d="M8.1 7.9v3.8c0 0.55 1.2 1.0 2.7 1.0s2.7-0.45 2.7-1.0V7.9" stroke="{p["t3"]}" stroke-width="0.95"/>',
        ),
        "folder-docker": (
            p["t3"], "t3_fill",
            f'<rect x="8.1" y="9.1" width="1.5" height="1.5" fill="{p["t3"]}"/>'
            f'<rect x="10.0" y="9.1" width="1.5" height="1.5" fill="{p["t3"]}"/>'
            f'<rect x="11.9" y="9.1" width="1.5" height="1.5" fill="{p["t3"]}"/>'
            f'<rect x="10.0" y="7.2" width="1.5" height="1.5" fill="{p["t3"]}"/>',
        ),
        "folder-modules": (
            p["t4"], "t4_fill",
            f'<rect x="8.0" y="7.4" width="2.2" height="2.2" fill="{p["bg"]}" stroke="{p["t4"]}" stroke-width="0.95"/>'
            f'<rect x="11.2" y="7.4" width="2.2" height="2.2" fill="{p["bg"]}" stroke="{p["t4"]}" stroke-width="0.95"/>'
            f'<rect x="8.0" y="10.4" width="2.2" height="2.2" fill="{p["bg"]}" stroke="{p["t4"]}" stroke-width="0.95"/>'
            f'<rect x="11.2" y="10.4" width="2.2" height="2.2" fill="{p["t4"]}" stroke="{p["t4"]}" stroke-width="0.95"/>',
        ),
        "folder-server": (
            p["t6"], "t6_fill",
            f'<rect x="8.0" y="7.2" width="5.5" height="2.1" fill="{p["bg"]}" stroke="{p["t6"]}" stroke-width="0.95"/>'
            f'<rect x="8.0" y="10.2" width="5.5" height="2.1" fill="{p["bg"]}" stroke="{p["t6"]}" stroke-width="0.95"/>'
            f'<circle cx="9.2" cy="8.25" r="0.5" fill="{p["vital"]}"/>'
            f'<circle cx="9.2" cy="11.25" r="0.5" fill="{p["t5"]}"/>',
        ),
        "folder-styles": (
            p["t1"], "t1_fill",
            f'<path d="M8.5 7.5h4.6M8.5 9.8h3.4M8.5 12.1h4.6" stroke="{p["t1"]}" stroke-width="1.15" stroke-linecap="square"/>',
        ),
        "folder-pwa": (
            p["t5"], "t5_fill",
            f'<path d="M11.1 6.7l-2.6 3.5h2.2l-0.4 2.7 2.8-3.7h-2.3l0.3-2.5Z" fill="{p["t5"]}"/>',
        ),
        "folder-zed": (
            p["epi"], "t2_fill",
            f'<rect x="8.0" y="7.2" width="5.4" height="5.2" fill="{p["bg"]}" stroke="{p["epi"]}" stroke-width="0.95"/>'
            f'<path d="M9.0 8.5h3.4L9.2 11.1h3.2" stroke="{p["ink"]}" stroke-width="1.0" stroke-linecap="square"/>',
        ),
        "folder-public": (
            p["t4"], "t4_fill",
            f'<path d="M8.2 11.8l2.6-4.6 2.6 4.6" fill="none" stroke="{p["t4"]}" stroke-width="1.05"/>'
            f'<circle cx="10.8" cy="10.5" r="0.7" fill="{p["t4"]}"/>',
        ),
    }


def build_all_svgs(is_dark: bool) -> dict[str, str]:
    p = DARK_PAL if is_dark else LIGHT_PAL
    out: dict[str, str] = {}
    out["chevron-right"] = _chevron(p, expanded=False)
    out["chevron-down"] = _chevron(p, expanded=True)
    out["folder"] = _folder(p, p["silver"], "folder_fill", open_state=False)
    out["folder-open"] = _folder(p, p["silver"], "folder_open_fill", open_state=True)

    for key, (stroke, fill_key, badge) in _badge_specs(p).items():
        out[key] = _folder(p, stroke, fill_key, badge=badge, open_state=False)
        out[f"{key}-open"] = _folder(p, stroke, fill_key, badge=badge, open_state=True)

    out.update(build_file_icons(p))
    return out


# ---------------------------------------------------------------------------
# Mappings: named_directory_icons, file_stems, file_suffixes
# ---------------------------------------------------------------------------

NAMED_DIRECTORY_MAP: dict[str, str] = {
    # Stochology core directories
    "book-src": "folder-book",
    "book": "folder-book",
    "crates": "folder-crates",
    "stoch-core": "folder-crates",
    "stoch-math": "folder-crates",
    "stoch-crdt": "folder-crates",
    "stoch-abi": "folder-crates",
    "stoch-vectors": "folder-crates",
    "host-workspace": "folder-crates",
    "formal": "folder-formal",
    "lean": "folder-formal",
    "lean-mathlib": "folder-formal",
    "Stochology": "folder-formal",
    "StochologyMathlib": "folder-formal",
    ".lake": "folder-dist",
    "theme": "folder-theme",
    "tools": "folder-tools",
    "scripts": "folder-tools",
    "adapters": "folder-bridge",
    "consumers": "folder-bridge",
    "translations": "folder-translations",
    "glossaries": "folder-translations",
    "chrome": "folder-translations",
    "reports": "folder-reports",
    "reviews": "folder-reports",
    "egm": "folder-reports",
    ".agents": "folder-agents",
    "skills": "folder-agents",
    "rules": "folder-agents",
    ".github": "folder-github",
    "workflows": "folder-github",
    "checks": "folder-github",
    "actions": "folder-github",
    "figures": "folder-media",
    "plates": "folder-media",
    "images": "folder-media",
    "img": "folder-media",
    "assets": "folder-media",
    "icons": "folder-media",
    "specimens": "folder-media",
    "fonts": "folder-fonts",
    "editors": "folder-editors",
    # Standard engineering directories
    "src": "folder-src",
    "lib": "folder-lib",
    "bin": "folder-tools",
    "tests": "folder-tests",
    "test": "folder-tests",
    "__tests__": "folder-tests",
    "spec": "folder-tests",
    "docs": "folder-docs",
    "doc": "folder-docs",
    "config": "folder-config",
    ".config": "folder-config",
    ".cargo": "folder-config",
    "build": "folder-dist",
    "dist": "folder-dist",
    "target": "folder-dist",
    "out": "folder-dist",
    "node_modules": "folder-dist",
    "__pycache__": "folder-dist",
    ".git": "folder-git",
    ".zed": "folder-zed",
    "zed": "folder-zed",
    ".vscode": "folder-config",
    "components": "folder-modules",
    "modules": "folder-modules",
    "packages": "folder-modules",
    "pwa": "folder-pwa",
    "public": "folder-public",
    "static": "folder-public",
    "styles": "folder-styles",
    "css": "folder-styles",
    "themes": "folder-theme",
    "icon_themes": "folder-theme",
    "db": "folder-db",
    "database": "folder-db",
    "lakehouse": "folder-db",
    "migrations": "folder-db",
    "dashboards": "folder-reports",
    "api": "folder-server",
    "server": "folder-server",
    "gateway": "folder-server",
    "docker": "folder-docker",
    "stack": "folder-docker",
}

FILE_STEMS_MAP: dict[str, str] = {
    # Stochology canonical files
    "AGENTS.md": "stoch-agents",
    "EGM.md": "stoch-egm",
    "SUMMARY.md": "stoch-summary",
    "CITATION.cff": "stoch-citation",
    ".zenodo.json": "stoch-citation",
    "book.toml": "stoch-manifest",
    "custody.toml": "stoch-manifest",
    "gates.toml": "stoch-manifest",
    "abi.toml": "stoch-manifest",
    "publishing.toml": "stoch-manifest",
    "reconstruction.toml": "stoch-manifest",
    "chrome-en.toml": "stoch-manifest",
    "deny.toml": "stoch-manifest",
    "tokens.css": "stoch-spectrum",
    "spectrum.js": "stoch-spectrum",
    "vectors.kv": "stoch-vectors",
    "fixture.toml": "stoch-vectors",
    "extension.toml": "stoch-zed",
    # Docs & legal
    "README.md": "readme",
    "README": "readme",
    "CONTRIBUTING.md": "readme",
    "LICENSE": "license",
    "LICENSE-TEXT": "license",
    "LICENSE.md": "license",
    "OFL.txt": "license",
    "THIRD-PARTY-NOTICES.md": "license",
    "CHANGELOG.md": "changelog",
    "NOTICE.txt": "readme",
    # Build / Package / VCS
    "Cargo.toml": "cargo",
    "Cargo.lock": "lock",
    "package.json": "json",
    "package-lock.json": "lock",
    "pnpm-lock.yaml": "lock",
    "yarn.lock": "lock",
    "uv.lock": "lock",
    "flake.lock": "lock",
    "pyproject.toml": "toml",
    "lakefile.toml": "lean",
    "lakefile.lean": "lean",
    "lake-manifest.json": "lock",
    "lean-toolchain": "lean",
    "Makefile": "makefile",
    "makefile": "makefile",
    "Justfile": "makefile",
    "justfile": "makefile",
    "CMakeLists.txt": "makefile",
    "Dockerfile": "docker",
    "Containerfile": "docker",
    "docker-compose.yml": "docker",
    "docker-compose.yaml": "docker",
    "compose.yml": "docker",
    "compose.yaml": "docker",
    ".gitignore": "git",
    ".gitattributes": "git",
    ".gitmodules": "git",
    ".gitmessage": "git",
    ".pre-commit-config.yaml": "git",
    ".editorconfig": "config",
    ".rumdl.toml": "toml",
    ".env": "env",
    ".env.example": "env",
    ".env.local": "env",
    ".coverage": "test",
}

FILE_SUFFIXES_MAP: dict[str, str] = {
    # Rust
    "rs": "rust",
    # Lean 4
    "lean": "lean",
    "olean": "olean",
    "ilean": "olean",
    "trace": "log",
    # Python
    "py": "python",
    "pyi": "python",
    "ipynb": "python",
    # Markdown / Prose
    "md": "markdown",
    "markdown": "markdown",
    "mdx": "mdx",
    "adoc": "asciidoc",
    "asciidoc": "asciidoc",
    "rst": "markdown",
    # JS / TS
    "js": "javascript",
    "mjs": "javascript",
    "cjs": "javascript",
    "jsx": "react-js",
    "ts": "typescript",
    "mts": "typescript",
    "cts": "typescript",
    "tsx": "react-ts",
    # C / C++ / Systems
    "c": "c",
    "h": "header",
    "cc": "cpp",
    "cpp": "cpp",
    "cxx": "cpp",
    "hpp": "header",
    "hxx": "header",
    "go": "go",
    "zig": "zig",
    "java": "java",
    "kt": "kotlin",
    "kts": "kotlin",
    "rb": "ruby",
    "php": "php",
    "swift": "swift",
    "lua": "lua",
    "r": "r",
    "jl": "julia",
    "hs": "haskell",
    "ex": "elixir",
    "exs": "elixir",
    # Web / Templates / Styles
    "html": "html",
    "htm": "html",
    "hbs": "handlebars",
    "handlebars": "handlebars",
    "css": "css",
    "scss": "scss",
    "sass": "scss",
    "less": "css",
    # Config / Data
    "json": "json",
    "jsonc": "json",
    "webmanifest": "json",
    "toml": "toml",
    "yaml": "yaml",
    "yml": "yaml",
    "xml": "xml",
    "ini": "config",
    "cfg": "config",
    "conf": "config",
    "env": "env",
    "kv": "kv",
    "cff": "stoch-citation",
    "sql": "database",
    "duckdb": "database",
    "sqlite": "database",
    "sqlite3": "database",
    "db": "database",
    "parquet": "table",
    "csv": "table",
    "tsv": "table",
    # Shell / Ops
    "sh": "shell",
    "bash": "shell",
    "zsh": "shell",
    "fish": "shell",
    "dockerfile": "docker",
    "lock": "lock",
    # Publishing / Logs / Diffs
    "tex": "tex",
    "bib": "tex",
    "sty": "tex",
    "cls": "tex",
    "pdf": "pdf",
    "txt": "text",
    "log": "log",
    "diff": "diff",
    "patch": "patch",
    # Media / Fonts / Binaries
    "svg": "svg",
    "png": "image",
    "jpg": "image",
    "jpeg": "image",
    "webp": "image",
    "gif": "image",
    "ico": "image",
    "avif": "image",
    "ttf": "font",
    "otf": "font",
    "woff": "font",
    "woff2": "font",
    "wasm": "wasm",
    "cwasm": "wasm",
    "zip": "archive",
    "tar": "archive",
    "gz": "archive",
    "xz": "archive",
    "zst": "archive",
    "bz2": "archive",
    "7z": "archive",
    "bin": "binary",
    "so": "binary",
    "dylib": "binary",
    "dll": "binary",
    "o": "binary",
    "a": "binary",
    "hash": "binary",
    "mp3": "audio",
    "wav": "audio",
    "ogg": "audio",
    "flac": "audio",
    "mp4": "video",
    "webm": "video",
    "mov": "video",
    "mkv": "video",
    "tmpl": "handlebars",
    "test": "test",
}


@dataclass(frozen=True)
class IconBundleSpec:
    dark_name: str = "Stochology Icons (Dark)"
    light_name: str = "Stochology Icons (Light)"
