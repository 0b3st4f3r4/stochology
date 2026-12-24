"""Cover, front-matter, art-plate, and part-divider SVG/HTML generators for Stochology PDFs."""

from __future__ import annotations

import base64
import functools
import math
import os
import re
import unicodedata
from dataclasses import dataclass, field

import tomllib
from _pdf_tex import Node, render_node, xml_escape_attr, xml_escape_text

_CHECKS_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(_CHECKS_DIR))
BOOK_SRC = os.path.join(ROOT, "book-src")
PLATES_DIR = os.path.join(BOOK_SRC, "plates")
COVER_TRAPEZOID_GRAIN_PATH = os.path.join(_CHECKS_DIR, "cover-trapezoid-grain.png")

with open(os.path.join(_CHECKS_DIR, "publishing.toml"), "rb") as _pub_f:
    _PUB = tomllib.load(_pub_f)
with open(os.path.join(_CHECKS_DIR, "chrome-en.toml"), "rb") as _chrome_f:
    _CHROME_EN = tomllib.load(_chrome_f)
DEFAULT_CHROME_EN: dict[str, object] = _CHROME_EN

@dataclass
class TocEntry:
    title: str
    slug: str
    html_name: str
    part_key: str = "front"
    part_title: str = "Front Matter"
    group_title: str | None = None


@dataclass
class TocSubgroup:
    title: str | None
    entries: list[TocEntry] = field(default_factory=list)


@dataclass
class TocPart:
    title: str
    key: str = "front"
    groups: list[TocSubgroup] = field(default_factory=list)

def _cfg_str(cfg: dict, default_cfg: dict, key: str) -> str:
    return str(cfg.get(key, default_cfg[key]))

def _font_stacks(lang: str) -> tuple[str, str, str]:
    """Return (sans_stack, serif_stack, mono_stack) tailored for the edition script."""
    if lang == "zh-CN":
        return (
            "'Noto Sans CJK SC', 'Open Sans', 'Inter', 'DejaVu Sans', system-ui, sans-serif",
            "'Noto Serif CJK SC', 'Literata', 'DejaVu Serif', Georgia, serif",
            "'Source Code Pro', 'Noto Sans Mono CJK SC', 'Noto Sans CJK SC', 'DejaVu Sans Mono', ui-monospace, monospace",
        )
    if lang == "ja":
        return (
            "'Noto Sans CJK JP', 'Open Sans', 'Inter', 'DejaVu Sans', system-ui, sans-serif",
            "'Noto Serif CJK JP', 'Literata', 'DejaVu Serif', Georgia, serif",
            "'Source Code Pro', 'Noto Sans Mono CJK JP', 'Noto Sans CJK JP', 'DejaVu Sans Mono', ui-monospace, monospace",
        )
    if lang == "hi":
        return (
            "'Noto Sans Devanagari', 'Open Sans', 'Inter', 'DejaVu Sans', system-ui, sans-serif",
            "'Noto Serif Devanagari', 'Noto Sans Devanagari', 'Literata', Georgia, serif",
            "'Source Code Pro', 'Noto Sans Devanagari', 'DejaVu Sans Mono', ui-monospace, monospace",
        )
    if lang == "ar":
        return (
            "'Noto Sans Arabic', 'Noto Naskh Arabic', 'Open Sans', 'Inter', system-ui, sans-serif",
            "'Noto Naskh Arabic', 'Noto Sans Arabic', 'Literata', Georgia, serif",
            "'Source Code Pro', 'Noto Sans Arabic', 'Noto Naskh Arabic', ui-monospace, monospace",
        )
    if lang == "ru":
        return (
            "'Open Sans', 'Inter', 'DejaVu Sans', 'Liberation Sans', system-ui, sans-serif",
            "'DejaVu Serif', 'Noto Serif', Georgia, serif",
            "'Source Code Pro', 'DejaVu Sans Mono', 'Liberation Mono', ui-monospace, monospace",
        )
    return (
        "'Open Sans', 'Inter', 'Liberation Sans', 'DejaVu Sans', system-ui, sans-serif",
        "'Literata', 'Charter', Georgia, serif",
        "'Source Code Pro', 'JetBrains Mono', 'Liberation Mono', ui-monospace, monospace",
    )


def _is_tight_script(lang: str) -> bool:
    """Scripts where positive or negative letter-spacing breaks shaping or crowds wide glyphs."""
    return lang in {"ar", "hi", "zh-CN", "ja"}

_CJK_NO_START = frozenset("。、，．・：；！？）」』】》〉〕％…—–ーぁぃぅぇぉっゃゅょゎァィゥェォッャュョヮヵヶ")
_CJK_NO_END = frozenset("（「『【《〈〔")


def _char_visual_width(ch: str) -> float:
    cat = unicodedata.category(ch)
    if cat == "Mn":
        return 0.0
    if cat == "Mc":
        return 0.45
    eaw = unicodedata.east_asian_width(ch)
    if eaw in ("W", "F"):
        return 1.9
    return 1.0


def _visual_width(text: str) -> float:
    return sum(_char_visual_width(ch) for ch in text)


def _tokenize_for_wrap(text: str) -> list[tuple[str, bool]]:
    """Split text into (token, space_before) units, breaking CJK runs at character boundaries."""
    tokens: list[tuple[str, bool]] = []
    for word_idx, word in enumerate(text.split()):
        space_before = word_idx > 0
        buf = ""
        first_in_word = True
        i = 0
        n = len(word)
        while i < n:
            ch = word[i]
            is_wide = unicodedata.east_asian_width(ch) in ("W", "F")
            if is_wide:
                if buf:
                    if ch in _CJK_NO_START:
                        buf += ch
                        i += 1
                        continue
                    tokens.append((buf, space_before and first_in_word))
                    buf = ""
                    first_in_word = False
                if ch in _CJK_NO_END:
                    buf = ch
                    i += 1
                    continue
                unit = ch
                i += 1
                while i < n and word[i] in _CJK_NO_START:
                    unit += word[i]
                    i += 1
                tokens.append((unit, space_before and first_in_word))
                first_in_word = False
            else:
                buf += ch
                i += 1
        if buf:
            tokens.append((buf, space_before and first_in_word))
    return tokens


def _wrap_cover_lines(text: str, max_chars: int = 34) -> list[str]:
    """Wrap cover/divider text cleanly on word boundaries and CJK visual widths."""
    tokens = _tokenize_for_wrap(text)
    if not tokens:
        return []
    lines: list[str] = []
    current = tokens[0][0]
    current_w = _visual_width(current)
    for tok, space_before in tokens[1:]:
        sep = " " if space_before else ""
        tok_w = _visual_width(tok) + (1.0 if space_before else 0.0)
        if current_w + tok_w <= max_chars:
            current = f"{current}{sep}{tok}"
            current_w += tok_w
        else:
            lines.append(current)
            current = tok
            current_w = _visual_width(tok)
    lines.append(current)
    return lines


def _lerp_rgb(stops: list[tuple[float, tuple[int, int, int]]], u: float) -> str:
    """Linearly interpolate an RGB color across normalized [0, 1] stops."""
    u = max(0.0, min(1.0, u))
    for i in range(len(stops) - 1):
        u0, c0 = stops[i]
        u1, c1 = stops[i + 1]
        if u <= u1:
            t = 0.0 if u1 == u0 else (u - u0) / (u1 - u0)
            r = round(c0[0] + (c1[0] - c0[0]) * t)
            g = round(c0[1] + (c1[1] - c0[1]) * t)
            b = round(c0[2] + (c1[2] - c0[2]) * t)
            return f"rgb({r},{g},{b})"
    r, g, b = stops[-1][1]
    return f"rgb({r},{g},{b})"


def build_cover_font_head(abs_build: str) -> str:
    """Emit stylesheet and @font-face tags for bundled fonts under `abs_build/fonts/`."""
    fonts_dir = os.path.join(abs_build, "fonts")
    if not os.path.isdir(fonts_dir):
        return ""

    parts: list[str] = []
    css_candidates = sorted(
        fname
        for fname in os.listdir(fonts_dir)
        if fname == "fonts.css" or (fname.startswith("fonts-") and fname.endswith(".css"))
    )
    if css_candidates:
        parts.append(f'  <link rel="stylesheet" href="fonts/{xml_escape_attr(css_candidates[0])}" />')

    face_rules: list[str] = []
    if os.path.isfile(os.path.join(fonts_dir, "literata-400.woff2")):
        face_rules.append(
            "@font-face {\n"
            '  font-family: "Literata";\n'
            "  font-style: normal;\n"
            "  font-weight: 400 700;\n"
            "  font-display: block;\n"
            '  src: url("fonts/literata-400.woff2") format("woff2");\n'
            "}"
        )
    if os.path.isfile(os.path.join(fonts_dir, "literata-italic.woff2")):
        face_rules.append(
            "@font-face {\n"
            '  font-family: "Literata";\n'
            "  font-style: italic;\n"
            "  font-weight: 400 700;\n"
            "  font-display: block;\n"
            '  src: url("fonts/literata-italic.woff2") format("woff2");\n'
            "}"
        )
    if face_rules:
        parts.append("  <style>\n" + "\n".join(face_rules) + "\n  </style>")
    return "\n".join(parts)


_SAFE_INLINE_TAG_RE = re.compile(r"&lt;(/?(?:em|i|strong|b|sub|sup))&gt;")


def _render_safe_inline_html(text: str) -> str:
    """Escape text for HTML/XML while restoring whitelisted inline formatting tags (em/i/strong/b/sub/sup)."""
    return _SAFE_INLINE_TAG_RE.sub(r"<\1>", xml_escape_text(text))


def _svg_text_attrs(
    is_rtl: bool,
    tight: bool,
    x_ltr: float,
    x_rtl: float,
    anchor_ltr: str = "start",
    anchor_rtl: str = "start",
    letter_spacing: str = "",
    rtl_dir: bool = True,
) -> str:
    x_val = x_rtl if is_rtl else x_ltr
    anchor = anchor_rtl if is_rtl else anchor_ltr
    parts = [f'x="{x_val:.1f}"' if isinstance(x_val, float) else f'x="{x_val}"']
    if anchor != "start":
        parts.append(f'text-anchor="{anchor}"')
    if is_rtl:
        parts.append('direction="rtl" unicode-bidi="embed"' if rtl_dir else 'direction="ltr" unicode-bidi="embed"')
    if letter_spacing and not tight:
        parts.append(f'letter-spacing="{letter_spacing}"')
    return " ".join(parts)


def _split_book_title(meta: dict[str, str], default_sub: str = "") -> tuple[str, str]:
    """Split a localized book title into `(main_title, subtitle)`."""
    raw_title = meta.get("title", "Stochology: Theory and Ethics of Strategy Under Uncertainty")
    if meta.get("main_title") and meta.get("subtitle"):
        return str(meta["main_title"]).strip(), str(meta["subtitle"]).strip()
    if ":" in raw_title or "：" in raw_title:
        sep = "：" if "：" in raw_title and (":" not in raw_title or raw_title.index("：") < raw_title.index(":")) else ":"
        main_title, subtitle = (part.strip() for part in raw_title.split(sep, 1))
        return main_title, subtitle
    return raw_title.strip(), default_sub


@functools.lru_cache(maxsize=1)
def _cover_trapezoid_grain_b64() -> str:
    if not os.path.isfile(COVER_TRAPEZOID_GRAIN_PATH):
        raise FileNotFoundError(f"Missing cover trapezoidal grain asset: {COVER_TRAPEZOID_GRAIN_PATH}")
    with open(COVER_TRAPEZOID_GRAIN_PATH, "rb") as handle:
        return base64.b64encode(handle.read()).decode("ascii")


def _cover_trapezoid_grain_svg(height: int = 1756) -> str:
    """Embed the conformal trapezoidal perspective blue-noise grain for a dark chamber."""
    b64 = _cover_trapezoid_grain_b64()
    return (
        f'    <image x="0" y="0" width="2100" height="{height}" preserveAspectRatio="none" '
        f'style="image-rendering: pixelated;" href="data:image/png;base64,{b64}"/>\n'
    )


def _isolate_rtl_ranges(text: str, is_rtl: bool) -> str:
    if not is_rtl:
        return xml_escape_text(text)
    parts = re.split(r"(\d{1,3}[–—-]\d{1,3})", text)
    return "".join(
        f"\u2066{xml_escape_text(p)}\u2069" if idx % 2 == 1 else xml_escape_text(p)
        for idx, p in enumerate(parts)
    )


def _cover_chamber_header(
    top_l_attrs: str,
    top_left_txt: str,
    top_r_attrs: str,
    top_right_txt: str,
    mono_stack: str,
    *,
    ticks: bool = False,
    pill_backdrops: bool = False,
    is_rtl: bool = False,
    tight: bool = False,
) -> str:
    tick_block = ""
    halo = "" if (pill_backdrops or not ticks) else ' paint-order="stroke" stroke="#000000" stroke-width="10" stroke-linejoin="round"'
    pill_block = ""
    if pill_backdrops:
        w_l = max(240.0, _visual_width(top_left_txt) * (32.0 * 0.62 + (0.0 if tight else 4.2)) + 44.0)
        w_r = max(260.0, _visual_width(top_right_txt) * (28.0 * 0.62 + (0.0 if tight else 2.5)) + 44.0)
        lx_box = 1982.0 - w_l if is_rtl else 118.0
        rx_box = 118.0 if is_rtl else 1982.0 - w_r
        pill_block = (
            f'    <rect x="{lx_box:.1f}" y="76" width="{w_l:.1f}" height="58" rx="6" fill="#000000" fill-opacity="0.95" stroke="#475569" stroke-width="1.4"/>\n'
            f'    <rect x="{rx_box:.1f}" y="78" width="{w_r:.1f}" height="54" rx="6" fill="#000000" fill-opacity="0.95" stroke="#475569" stroke-width="1.4"/>\n'
        )
    if ticks:
        tick_block = (
            '\n    <g stroke="#323b48" stroke-width="1.5">'
            + "".join(f'\n      <line x1="{x}" y1="158" x2="{x}" y2="170"/>' for x in (140, 747, 1353, 1960))
            + "\n    </g>"
        )
    left_fill = "#ffffff" if pill_backdrops else "#e6eaf0"
    right_fill = "#e6eaf0" if pill_backdrops else "#9aa5b4"
    weight = "600" if pill_backdrops else "500"
    return (
        f"{pill_block}"
        f'    <text class="cov-mono" {top_l_attrs} y="116"{halo} fill="{left_fill}" font-family="{mono_stack}" font-size="32" font-weight="{weight}">{_isolate_rtl_ranges(top_left_txt, is_rtl)}</text>\n'
        f'    <text class="cov-mono" {top_r_attrs} y="116"{halo} fill="{right_fill}" font-family="{mono_stack}" font-size="28" font-weight="{weight}">{_isolate_rtl_ranges(top_right_txt, is_rtl)}</text>\n'
        f'    <line x1="140" y1="164" x2="1960" y2="164" stroke="#1f252e" stroke-width="1.5"/>'
        f"{tick_block}"
    )


def _cover_svg_shell(
    aria_label: str,
    clip_id: str,
    chamber_body: str,
    horizon_colors: tuple[str, str, str],
    plinth_body: str,
    *,
    mono_stack: str,
    sans_stack: str,
    auth_attrs: str,
    author_disp: str,
    sub_attrs: str,
    sub_text: str,
    sub_fs: int,
    url_attrs: str,
    url_display: str,
    rights_date: str,
    chamber_bg_extra: str = "",
) -> str:
    grid = "\n".join(f'      <line x1="{x}" y1="0" x2="{x}" y2="1756"/>' for x in (140, 747, 1353, 1960))
    horizon = "\n".join(
        f'  <rect x="{x}" y="1756" width="700" height="12" fill="{col}"/>'
        for x, col in zip((0, 700, 1400), horizon_colors)
    )
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 2100 3019" preserveAspectRatio="xMidYMid slice" direction="ltr" role="img" aria-label="{xml_escape_attr(aria_label)}">
  <defs>
    <clipPath id="{clip_id}">
      <rect x="0" y="0" width="2100" height="1756"/>
    </clipPath>
  </defs>

  <rect width="2100" height="3019" fill="#ffffff"/>
  <rect x="0" y="0" width="2100" height="1756" fill="#000000"/>

  <g clip-path="url(#{clip_id})">
{chamber_bg_extra}    <g stroke="#181d24" stroke-width="1">
{grid}
    </g>

{chamber_body}
  </g>

{horizon}

{plinth_body}

  <line x1="140" y1="2660" x2="1960" y2="2660" stroke="#0a0a0a" stroke-width="2.5"/>
  <text class="cov-sans" {auth_attrs} y="2748" fill="#0a0a0a" font-family="{sans_stack}" font-size="48" font-weight="700">{xml_escape_text(author_disp)}</text>
  <text class="cov-mono" {sub_attrs} y="2816" fill="#424242" font-family="{mono_stack}" font-size="{sub_fs}" font-weight="500">{_isolate_rtl_ranges(sub_text, "rtl" in sub_attrs)}</text>
  <text class="cov-mono" {url_attrs} y="2748" fill="#0a0a0a" font-family="{mono_stack}" font-size="34" font-weight="500">{xml_escape_text(url_display)}</text>
  <text class="cov-mono" {url_attrs} y="2816" fill="#424242" font-family="{mono_stack}" font-size="28" font-weight="500">{xml_escape_text(rights_date)}</text>
</svg>"""


def build_cover_svg(meta: dict[str, str], chrome: dict | None = None) -> str:
    """Render a full-bleed A4 Swiss Editorial / Instrumentalist vector cover."""
    ch = chrome or DEFAULT_CHROME_EN
    cov = ch.get("cover", DEFAULT_CHROME_EN["cover"])
    lang = meta.get("language", "en")
    is_rtl = meta.get("dir", "ltr") == "rtl"
    tight = _is_tight_script(lang)

    main_title, subtitle_raw = _split_book_title(meta)

    subtitle_lines = _wrap_cover_lines(subtitle_raw, max_chars=30)[:4] if subtitle_raw else []
    sub_fs = 70 if len(subtitle_lines) <= 3 else 58
    sub_step = 88 if len(subtitle_lines) <= 3 else 74
    url_display = re.sub(r"^https?://", "", meta.get("url", "stochology.org")).rstrip("/")

    sans_stack, serif_stack, mono_stack = _font_stacks(lang)

    # 1. Calibrated astrolabe ticks (cx=1260, cy=940, r=620)
    cx, cy = 1260.0, 940.0
    r_astrolabe = 620.0
    astrolabe_ticks: list[str] = []
    for deg in range(0, 360, 5):
        rad = math.radians(deg)
        is_major = deg % 30 == 0
        r_in = 602.0 if is_major else 612.0
        r_out = 628.0 if is_major else 620.0
        stroke = "#323b48" if is_major else "#1f252e"
        sw = "2.0" if is_major else "1.2"
        x1 = cx + r_in * math.cos(rad)
        y1 = cy + r_in * math.sin(rad)
        x2 = cx + r_out * math.cos(rad)
        y2 = cy + r_out * math.sin(rad)
        astrolabe_ticks.append(
            f'      <line x1="{x1:.2f}" y1="{y1:.2f}" x2="{x2:.2f}" y2="{y2:.2f}" '
            f'stroke="{stroke}" stroke-width="{sw}"/>'
        )

    # 2. Generative vertical-bar Pareto heavy-tail density wave (x=140..1960, baseline y=1756)
    bar_stops: list[tuple[float, tuple[int, int, int]]] = [
        (0.00, (216, 70, 255)),   # T1 Violet-Magenta (#d846ff)
        (0.17, (124, 134, 255)),  # T2 Indigo (#7c86ff)
        (0.34, (0, 224, 255)),    # T3 Cyan (#00e0ff)
        (0.50, (46, 229, 141)),   # T4 Green (#2ee58d)
        (0.67, (255, 204, 0)),    # T5 Gold (#ffcc00)
        (0.83, (255, 126, 26)),   # T6 Orange (#ff7e1a)
        (1.00, (255, 59, 48)),    # T7 Red (#ff3b30)
    ]
    n_bars = 92
    p_shape = 3.4
    q_tail = 1.45
    pareto_bars: list[str] = []
    pareto_pts: list[str] = []
    for i in range(n_bars):
        u = i / (n_bars - 1)
        x = 140.0 + 1820.0 * u
        t = (x - 140.0) / 415.0
        if t <= 0.0:
            val = 0.0
        else:
            val = (t**p_shape) * (
                ((p_shape + q_tail) / (q_tail + p_shape * (t**p_shape))) ** ((p_shape + q_tail) / p_shape)
            )
            val *= 1.0 - (u**4.0)
        y_top = 1756.0 - 536.0 * val
        pareto_pts.append(f"{x:.1f},{y_top:.1f}")
        if y_top < 1754.5:
            col = _lerp_rgb(bar_stops, u)
            pareto_bars.append(
                f'      <line x1="{x:.1f}" y1="1756" x2="{x:.1f}" y2="{y_top:.1f}" '
                f'stroke="{col}" stroke-opacity="0.96" stroke-width="5.0"/>'
            )

    # 3. Crosswind ballistic trajectory sheaf: telos (180, 1490) -> Stokhos reticle (1355, 1015)
    sheaf_paths: list[str] = []
    for k in range(-7, 8):
        if k == 0:
            continue
        s = k / 7.0
        c1x = 510.0 + 25.0 * s
        c1y = 1010.0 + 90.0 * s
        c2x = 975.0 + 35.0 * s
        c2y = 855.0 + 125.0 * s
        ex = 1355.0 + 36.0 * s
        ey = 1015.0 + 145.0 * s + 16.0 * s * s
        op = 0.07 + 0.13 * (1.0 - abs(s))
        sheaf_paths.append(
            f'      <path d="M 180 1490 C {c1x:.1f} {c1y:.1f}, {c2x:.1f} {c2y:.1f}, {ex:.1f} {ey:.1f}" '
            f'fill="none" stroke="#e6eaf0" stroke-opacity="{op:.3f}" stroke-width="1.4"/>'
        )
    principal_path = (
        '      <path d="M 180 1490 C 510 1010, 975 855, 1355 1015" '
        'fill="none" stroke="#cbd5e1" stroke-width="4.2" stroke-linecap="round"/>'
    )

    # 4. Leontief inner triangle (R_tri=415) & clockwise mediation arcs (R_arc=475)
    r_tri = 415.0
    r_arc = 475.0
    v_epi = (cx + r_tri * math.cos(math.radians(-90)), cy + r_tri * math.sin(math.radians(-90)))
    v_gov = (cx + r_tri * math.cos(math.radians(30)), cy + r_tri * math.sin(math.radians(30)))
    v_vital = (cx + r_tri * math.cos(math.radians(150)), cy + r_tri * math.sin(math.radians(150)))
    tri_points = f"{v_epi[0]:.2f},{v_epi[1]:.2f} {v_gov[0]:.2f},{v_gov[1]:.2f} {v_vital[0]:.2f},{v_vital[1]:.2f}"

    arc_specs = [
        (168.0, 252.0, "#48cf8a", "T", "1"),
        (-72.0, 12.0, "#9fabff", "T", "2"),
        (48.0, 132.0, "#ff906f", "T", "3"),
    ]
    arc_svg: list[str] = []
    guard_svg: list[str] = []
    for deg_s, deg_e, color, t_sym, t_idx in arc_specs:
        rad_s = math.radians(deg_s)
        rad_arc_e = math.radians(deg_e - 0.5)
        rad_e = math.radians(deg_e)
        sx, sy = cx + r_arc * math.cos(rad_s), cy + r_arc * math.sin(rad_s)
        ax, ay = cx + r_arc * math.cos(rad_arc_e), cy + r_arc * math.sin(rad_arc_e)
        tx, ty = cx + r_arc * math.cos(rad_e), cy + r_arc * math.sin(rad_e)
        ux, uy = -math.sin(rad_e), math.cos(rad_e)
        nx, ny = math.cos(rad_e), math.sin(rad_e)
        arrow_len, arrow_half = 26.0, 14.0
        w1x, w1y = tx - arrow_len * ux + arrow_half * nx, ty - arrow_len * uy + arrow_half * ny
        w2x, w2y = tx - arrow_len * ux - arrow_half * nx, ty - arrow_len * uy - arrow_half * ny
        arc_svg.append(
            f'      <path d="M {sx:.2f} {sy:.2f} A {r_arc:.0f} {r_arc:.0f} 0 0 1 {ax:.2f} {ay:.2f}" '
            f'fill="none" stroke="{color}" stroke-width="7.5" stroke-linecap="butt"/>'
        )
        arc_svg.append(
            f'      <path d="M {w1x:.2f} {w1y:.2f} L {tx:.2f} {ty:.2f} L {w2x:.2f} {w2y:.2f}" '
            f'fill="none" stroke="{color}" stroke-width="7.0" stroke-linecap="round" stroke-linejoin="round"/>'
        )
        mid_rad = math.radians(0.5 * (deg_s + deg_e))
        mx, my = cx + r_arc * math.cos(mid_rad), cy + r_arc * math.sin(mid_rad)
        bx, by = cx + 542.0 * math.cos(mid_rad), cy + 542.0 * math.sin(mid_rad)
        guard_svg.append(
            f'      <circle cx="{mx:.2f}" cy="{my:.2f}" r="6.0" fill="#000000" stroke="{color}" stroke-width="2.6"/>'
        )
        guard_svg.append(
            f'      <rect x="{bx - 29.0:.1f}" y="{by - 20.0:.1f}" width="58" height="40" rx="8" fill="#000000" fill-opacity="0.95" stroke="{color}" stroke-opacity="0.72" stroke-width="1.5"/>'
        )
        guard_svg.append(
            f'      <text class="cov-mono" x="{bx:.1f}" y="{by + 9.0:.1f}" text-anchor="middle" fill="#ffffff" '
            f'font-family="{mono_stack}" font-size="26" font-weight="600">{t_sym}<tspan dy="5" font-size="18">{t_idx}</tspan></text>'
        )

    # Inner chord guard sites T4, T5, T6 and centroid closure T7
    r_chord = r_tri * 0.5
    inner_guards = [
        (210.0, "4"),
        (-30.0, "5"),
        (90.0, "6"),
    ]
    for deg_m, t_idx in inner_guards:
        rad_m = math.radians(deg_m)
        mx, my = cx + r_chord * math.cos(rad_m), cy + r_chord * math.sin(rad_m)
        bx, by = cx + 158.0 * math.cos(rad_m), cy + 158.0 * math.sin(rad_m)
        guard_svg.append(
            f'      <circle cx="{mx:.2f}" cy="{my:.2f}" r="4.2" fill="#e6eaf0" fill-opacity="0.55"/>'
        )
        guard_svg.append(
            f'      <rect x="{bx - 27.0:.1f}" y="{by - 19.0:.1f}" width="54" height="38" rx="8" fill="#000000" fill-opacity="0.95" stroke="#475569" stroke-width="1.3"/>'
        )
        guard_svg.append(
            f'      <text class="cov-mono" x="{bx:.1f}" y="{by + 8.0:.1f}" text-anchor="middle" fill="#ffffff" '
            f'font-family="{mono_stack}" font-size="24" font-weight="600">T<tspan dy="5" font-size="17">{t_idx}</tspan></text>'
        )
    # T7 centroid closure
    guard_svg.append(
        f'      <circle cx="{cx:.0f}" cy="{cy:.0f}" r="5.5" fill="#0f1216" stroke="#9aa5b4" stroke-width="2"/>'
    )
    guard_svg.append(
        f'      <rect x="{cx - 27.0:.1f}" y="{cy - 53.0:.1f}" width="54" height="38" rx="8" fill="#000000" fill-opacity="0.95" stroke="#64748b" stroke-width="1.3"/>'
    )
    guard_svg.append(
        f'      <text class="cov-mono" x="{cx:.1f}" y="{cy - 26.0:.1f}" text-anchor="middle" fill="#ffffff" '
        f'font-family="{mono_stack}" font-size="24" font-weight="600">T<tspan dy="5" font-size="17">7</tspan></text>'
    )

    main_w = max(1.0, _visual_width(main_title))
    main_fs = 252 if main_w <= 10.5 else max(118, int(252 * 10.5 / main_w))
    main_ls = "" if tight else f' letter-spacing="{-9 if main_fs >= 200 else -4}"'
    main_x = "1970" if is_rtl else "130"
    main_anchor = ' direction="rtl" unicode-bidi="embed"' if is_rtl else ""
    sub_x = "1960" if is_rtl else "140"
    sub_anchor = ' direction="rtl" unicode-bidi="embed"' if is_rtl else ""

    subtitle_svg = "\n".join(
        f'  <text class="cov-serif" x="{sub_x}" y="{2248 + idx * sub_step}"{sub_anchor} fill="#0a0a0a" font-family="{serif_stack}" '
        f'font-size="{sub_fs}" font-weight="400">{xml_escape_text(line)}</text>'
        for idx, line in enumerate(subtitle_lines)
    )

    top_left_txt = str(cov.get("top_left", "STÓKHOS · LÓGOS"))
    top_right_txt = str(cov.get("top_right", "00—104 · VII PARTS · V META + XXXV ORDERS"))
    triad_hdg = str(cov.get("triad_heading", "NUCLEAR TRIAD"))
    epi_lbl = str(cov.get("epi_label", "EPISTEMIC"))
    vital_lbl = str(cov.get("vital_label", "VITAL"))
    gov_lbl = str(cov.get("gov_label", "GOVERNANCE"))
    v_arch_lbl = str(cov.get("vertex_archive", "ARCHIVE"))
    v_world_lbl = str(cov.get("vertex_world", "WORLD"))
    v_inst_lbl = str(cov.get("vertex_institution", "INSTITUTION"))
    plinth_kicker = str(cov.get("plinth_kicker", "THEORY & ETHICS OF AIM"))
    edition_line = str(cov.get("edition_line", "Open Treatise · ∞, Ø, 00–104 & Appendices A–G"))
    cover_aria = f'{meta["title"]} — {cov.get("aria_label", "cover")}'
    author_disp = meta["author"].upper() if not tight else meta["author"]

    top_l_attrs = _svg_text_attrs(is_rtl, tight, 140, 1960, "start", "start", "4.2", rtl_dir=True)
    top_r_attrs = _svg_text_attrs(is_rtl, tight, 1960, 140, "end", "end", "2.5", rtl_dir=True)
    plinth_attrs = _svg_text_attrs(is_rtl, tight, 140, 1960, "start", "start", "4.2", rtl_dir=True)
    auth_attrs = _svg_text_attrs(is_rtl, tight, 140, 1960, "start", "start", "4", rtl_dir=True)
    ed_attrs = _svg_text_attrs(is_rtl, tight, 140, 1960, "start", "start", rtl_dir=True)
    url_attrs = _svg_text_attrs(is_rtl, False, 1960, 140, "end", "start", rtl_dir=False)

    spec_dir = ' direction="rtl" unicode-bidi="embed"' if is_rtl else ""
    spec_ls = "" if (is_rtl or tight) else ' letter-spacing="3.2"'
    spec_hdg_x = 610 if is_rtl else 140
    spec_rect_x, spec_txt_x = (592, 574) if is_rtl else (140, 176)
    spec_rows = [
        (300, 316, "#9fabff", "epi", epi_lbl),
        (354, 370, "#48cf8a", "vital", vital_lbl),
        (408, 424, "#ff906f", "gov", gov_lbl),
    ]
    spec_row_svg = "\n".join(
        f'      <rect x="{spec_rect_x}" y="{ry}" width="18" height="18" fill="{col}"/>\n'
        + (
            f'      <text class="cov-mono" x="{spec_txt_x}" y="{ty}"{spec_dir} fill="#ffffff" font-family="{mono_stack}" font-size="28" font-weight="600">{xml_escape_text(lbl)} · S<tspan dy="6" font-size="19">{sub}</tspan></text>'
            if is_rtl
            else f'      <text class="cov-mono" x="{spec_txt_x}" y="{ty}" fill="#ffffff" font-family="{mono_stack}" font-size="28" font-weight="600">S<tspan dy="6" font-size="19">{sub}</tspan><tspan dy="-6"> · {xml_escape_text(lbl)}</tspan></text>'
        )
        for ry, ty, col, sub, lbl in spec_rows
    )
    spec_hdg_w = _visual_width(triad_hdg) * (26.0 * 0.62 + (0.0 if (is_rtl or tight) else 3.2)) + 48.0
    spec_row_w = max(_visual_width(lbl) + len(sub) + 3.0 for _, _, _, sub, lbl in spec_rows) * (28.0 * 0.62) + 84.0
    spec_card_w = min(620.0, max(524.0, spec_hdg_w, spec_row_w))
    spec_eq_dir = ' direction="ltr" unicode-bidi="embed"' if is_rtl else ""
    spec_block = f"""    <g>
      <rect x="116" y="220" width="{spec_card_w:.1f}" height="374" rx="8" fill="#000000" fill-opacity="0.95" stroke="#475569" stroke-width="1.5"/>
      <text class="cov-mono" x="{spec_hdg_x}" y="264"{spec_dir} fill="#cbd5e1" font-family="{mono_stack}" font-size="26" font-weight="600"{spec_ls}>{xml_escape_text(triad_hdg)}</text>
{spec_row_svg}
      <line x1="140" y1="468" x2="{116.0 + spec_card_w - 24.0:.1f}" y2="468" stroke="#334155" stroke-width="1.5"/>
      <text class="cov-mono" x="140" y="516"{spec_eq_dir} fill="#e6eaf0" font-family="{mono_stack}" font-size="26" font-weight="600">M = min(S<tspan dy="5" font-size="18">epi</tspan><tspan dy="-5">, S</tspan><tspan dy="5" font-size="18">vital</tspan><tspan dy="-5">, S</tspan><tspan dy="5" font-size="18">gov</tspan><tspan dy="-5">)</tspan></text>
      <text class="cov-mono" x="140" y="564"{spec_eq_dir} fill="#e6eaf0" font-family="{mono_stack}" font-size="26" font-weight="600">D = (M, Θ<tspan dy="5" font-size="18">basin</tspan><tspan dy="-5">) · T</tspan><tspan dy="5" font-size="18">1</tspan><tspan dy="-5">–T</tspan><tspan dy="5" font-size="18">7</tspan></text>
    </g>"""

    v_ls = "" if tight else ' letter-spacing="1.4"'
    v_dir = ' direction="rtl"' if is_rtl else ""

    def _vertex_pill_w(lbl: str, sub: str) -> float:
        return max(180.0, (_visual_width(lbl) + len(sub) + 4.0) * (28.0 * 0.62 + (0.0 if tight else 1.4)) + 40.0)

    pw_epi = _vertex_pill_w(v_arch_lbl, "epi")
    pw_vital = _vertex_pill_w(v_world_lbl, "vital")
    pw_gov = _vertex_pill_w(v_inst_lbl, "gov")

    chamber_body = f"""{_cover_chamber_header(top_l_attrs, top_left_txt, top_r_attrs, top_right_txt, mono_stack, ticks=True, pill_backdrops=True, is_rtl=is_rtl, tight=tight)}

{spec_block}

    <!-- Generative heavy-tailed Pareto density wave (alpha < 2) -->
    <g>
      <defs>
        <linearGradient id="cov-pareto-grad" x1="140" y1="0" x2="1960" y2="0" gradientUnits="userSpaceOnUse">
          <stop offset="0%" stop-color="#d846ff"/>
          <stop offset="17%" stop-color="#7c86ff"/>
          <stop offset="34%" stop-color="#00e0ff"/>
          <stop offset="50%" stop-color="#2ee58d"/>
          <stop offset="67%" stop-color="#ffcc00"/>
          <stop offset="83%" stop-color="#ff7e1a"/>
          <stop offset="100%" stop-color="#ff3b30"/>
        </linearGradient>
      </defs>
      <polygon points="140,1756 {" ".join(pareto_pts)} 1960,1756" fill="#000000" fill-opacity="0.54"/>
      <polygon points="140,1756 {" ".join(pareto_pts)} 1960,1756" fill="url(#cov-pareto-grad)" fill-opacity="0.24"/>
{chr(10).join(pareto_bars)}
      <polyline points="{" ".join(pareto_pts)}" fill="none" stroke="url(#cov-pareto-grad)" stroke-width="4.6" stroke-linecap="round" stroke-linejoin="round"/>
      <polyline points="{" ".join(pareto_pts)}" fill="none" stroke="#ffffff" stroke-opacity="0.72" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/>
    </g>

    <!-- Off-center calibrated astrolabe & triad circuit -->
    <g>
      <circle cx="{cx:.0f}" cy="{cy:.0f}" r="{r_astrolabe:.0f}" fill="none" stroke="#1f252e" stroke-width="1.6"/>
{chr(10).join(astrolabe_ticks)}

      <!-- Inner dashed non-substitutable Leontief triangle -->
      <polygon points="{tri_points}" fill="#0f1216" fill-opacity="0.55" stroke="#e6eaf0" stroke-opacity="0.38" stroke-width="2.2" stroke-dasharray="7 8" stroke-linejoin="round"/>

      <!-- Directed clockwise mediation arcs -->
{chr(10).join(arc_svg)}

      <!-- Guard sites T1..T7 -->
{chr(10).join(guard_svg)}
    </g>

    <!-- Crosswind ballistic trajectory sheaf -->
    <g>
{chr(10).join(sheaf_paths)}
{principal_path}
      <circle cx="180" cy="1490" r="10" fill="#000000" stroke="#e6eaf0" stroke-width="2.6"/>
      <circle cx="180" cy="1490" r="3.2" fill="#cbd5e1"/>
      <rect x="122" y="1504" width="116" height="46" rx="6" fill="#000000" fill-opacity="0.95" stroke="#475569" stroke-width="1.4"/>
      <text class="cov-serif" x="180" y="1536" text-anchor="middle" direction="ltr" unicode-bidi="embed" fill="#ffffff" font-family="'Literata', 'Charter', Georgia, serif" font-size="30" font-weight="600" font-style="italic">télos</text>
    </g>

    <!-- Precision metallic silver Stokhos eyeball & threshold axes -->
    <g>
      <line x1="1355" y1="1061" x2="1355" y2="1756" stroke="#94a3b8" stroke-opacity="0.45" stroke-width="1.8" stroke-dasharray="6 7"/>
      <rect x="1366" y="1693" width="66" height="44" rx="6" fill="#000000" fill-opacity="0.95" stroke="#64748b" stroke-width="1.4"/>
      <text class="cov-mono" x="1399" y="1724" text-anchor="middle" direction="ltr" unicode-bidi="embed" fill="#ffffff" font-family="{mono_stack}" font-size="28" font-weight="600">p*</text>
      <line x1="860" y1="1015" x2="1309" y2="1015" stroke="#94a3b8" stroke-opacity="0.35" stroke-width="1.6" stroke-dasharray="6 7"/>
      <line x1="1401" y1="1015" x2="1780" y2="1015" stroke="#94a3b8" stroke-opacity="0.35" stroke-width="1.6" stroke-dasharray="6 7"/>
{_silver_eyeball_primitives(
    1355.0,
    1015.0,
    r_globe=27.0,
    r_iris=15.5,
    r_pupil=8.8,
    r_glint=3.6,
    globe_fill="url(#cov-eyeball-globe)",
    iris_fill="#94a3b8",
    iris_stroke="#1e293b",
    iris_sw="2.2",
    pupil_fill="#020617",
    halo_r=46.0,
    globe_grad_id="cov-eyeball-globe",
    indent="      ",
)}
    </g>

    <!-- Double-ring Nuclear Triad nodes & plane labels -->
    <g>
      <!-- Archive / S_epi -->
      <circle cx="{v_epi[0]:.2f}" cy="{v_epi[1]:.2f}" r="34" fill="#000000"/>
      <circle cx="{v_epi[0]:.2f}" cy="{v_epi[1]:.2f}" r="28" fill="#000000" stroke="#9fabff" stroke-width="5"/>
      <circle cx="{v_epi[0]:.2f}" cy="{v_epi[1]:.2f}" r="10" fill="#9fabff"/>
      <rect x="{v_epi[0] - pw_epi / 2.0:.1f}" y="{v_epi[1] - 110.0:.1f}" width="{pw_epi:.1f}" height="48" rx="6" fill="#000000" fill-opacity="0.95" stroke="#9fabff" stroke-opacity="0.72" stroke-width="1.6"/>
      <text class="cov-mono" x="{v_epi[0]:.1f}" y="{v_epi[1] - 78:.1f}" text-anchor="middle"{v_dir} fill="#ffffff" font-family="{mono_stack}" font-size="28" font-weight="600"{v_ls}>{xml_escape_text(v_arch_lbl)} · S<tspan dy="5" font-size="20">epi</tspan></text>

      <!-- World / S_vital -->
      <circle cx="{v_vital[0]:.2f}" cy="{v_vital[1]:.2f}" r="34" fill="#000000"/>
      <circle cx="{v_vital[0]:.2f}" cy="{v_vital[1]:.2f}" r="28" fill="#000000" stroke="#48cf8a" stroke-width="5"/>
      <circle cx="{v_vital[0]:.2f}" cy="{v_vital[1]:.2f}" r="10" fill="#48cf8a"/>
      <rect x="{v_vital[0] - pw_vital / 2.0:.1f}" y="{v_vital[1] + 56.0:.1f}" width="{pw_vital:.1f}" height="48" rx="6" fill="#000000" fill-opacity="0.95" stroke="#48cf8a" stroke-opacity="0.72" stroke-width="1.6"/>
      <text class="cov-mono" x="{v_vital[0]:.1f}" y="{v_vital[1] + 88:.1f}" text-anchor="middle"{v_dir} fill="#ffffff" font-family="{mono_stack}" font-size="28" font-weight="600"{v_ls}>{xml_escape_text(v_world_lbl)} · S<tspan dy="5" font-size="20">vital</tspan></text>

      <!-- Institution / S_gov -->
      <circle cx="{v_gov[0]:.2f}" cy="{v_gov[1]:.2f}" r="34" fill="#000000"/>
      <circle cx="{v_gov[0]:.2f}" cy="{v_gov[1]:.2f}" r="28" fill="#000000" stroke="#ff906f" stroke-width="5"/>
      <circle cx="{v_gov[0]:.2f}" cy="{v_gov[1]:.2f}" r="10" fill="#ff906f"/>
      <rect x="{v_gov[0] - pw_gov / 2.0:.1f}" y="{v_gov[1] + 56.0:.1f}" width="{pw_gov:.1f}" height="48" rx="6" fill="#000000" fill-opacity="0.95" stroke="#ff906f" stroke-opacity="0.72" stroke-width="1.6"/>
      <text class="cov-mono" x="{v_gov[0]:.1f}" y="{v_gov[1] + 88:.1f}" text-anchor="middle"{v_dir} fill="#ffffff" font-family="{mono_stack}" font-size="28" font-weight="600"{v_ls}>{xml_escape_text(v_inst_lbl)} · S<tspan dy="5" font-size="20">gov</tspan></text>
    </g>"""
    plinth_body = f"""  <text class="cov-mono" {plinth_attrs} y="1866" fill="#424242" font-family="{mono_stack}" font-size="32" font-weight="500">{xml_escape_text(plinth_kicker)}</text>
  <text class="cov-sans" x="{main_x}" y="2118"{main_anchor} fill="#0a0a0a" font-family="{sans_stack}" font-size="{main_fs}" font-weight="800"{main_ls}>{xml_escape_text(main_title)}</text>
{subtitle_svg}"""
    return _cover_svg_shell(
        cover_aria,
        "cov-chamber-clip",
        chamber_body,
        ("#a22d00", "#006e41", "#494cb6") if is_rtl else ("#494cb6", "#006e41", "#a22d00"),
        plinth_body,
        mono_stack=mono_stack,
        sans_stack=sans_stack,
        auth_attrs=auth_attrs,
        author_disp=author_disp,
        sub_attrs=ed_attrs,
        sub_text=edition_line,
        sub_fs=28,
        url_attrs=url_attrs,
        url_display=url_display,
        rights_date=f'{meta["rights"]} · {meta["date"]}',
        chamber_bg_extra=_cover_trapezoid_grain_svg(),
    )


def _silver_eyeball_primitives(
    cx: float,
    cy: float,
    *,
    r_globe: float,
    r_iris: float,
    r_pupil: float,
    r_glint: float,
    globe_fill: str,
    iris_fill: str,
    iris_stroke: str,
    iris_sw: str,
    pupil_fill: str,
    glint_fill: str = "#ffffff",
    halo_r: float | None = None,
    halo_sw: str = "1.6",
    halo_opacity: str = "0.58",
    globe_grad_id: str | None = None,
    indent: str = "  ",
) -> str:
    """Render a borderless round 3D metallic-silver Stókhos eyeball centered at (cx, cy)."""
    lines: list[str] = []
    if globe_grad_id is not None:
        lines.append(
            f'{indent}<defs><radialGradient id="{globe_grad_id}" cx="38%" cy="35%" r="65%">'
            f'<stop offset="0%" stop-color="#ffffff"/><stop offset="55%" stop-color="#e2e8f0"/>'
            f'<stop offset="100%" stop-color="#94a3b8"/></radialGradient></defs>'
        )
    if halo_r is not None:
        lines.append(
            f'{indent}<circle cx="{cx:.2f}" cy="{cy:.2f}" r="{halo_r:.2f}" fill="none" '
            f'stroke="#94a3b8" stroke-opacity="{halo_opacity}" stroke-width="{halo_sw}"/>'
        )
    lines.append(
        f'{indent}<circle cx="{cx:.2f}" cy="{cy:.2f}" r="{r_globe:.2f}" fill="{globe_fill}"/>'
    )
    lines.append(
        f'{indent}<circle cx="{cx:.2f}" cy="{cy:.2f}" r="{r_iris:.2f}" fill="{iris_fill}" '
        f'stroke="{iris_stroke}" stroke-width="{iris_sw}"/>'
    )
    lines.append(f'{indent}<circle cx="{cx:.2f}" cy="{cy:.2f}" r="{r_pupil:.2f}" fill="{pupil_fill}"/>')
    g1_off = max(r_pupil * 0.56, r_glint * 1.15)
    g2_off = r_pupil * 0.54
    lines.append(
        f'{indent}<circle cx="{cx - g1_off:.2f}" cy="{cy - g1_off:.2f}" r="{r_glint:.2f}" fill="{glint_fill}"/>'
    )
    lines.append(
        f'{indent}<circle cx="{cx + g2_off:.2f}" cy="{cy + g2_off:.2f}" r="{max(0.6, r_glint * 0.44):.2f}" '
        f'fill="{glint_fill}" fill-opacity="0.72"/>'
    )
    return "\n".join(lines)


def _triad_emblem_primitives(
    cx: int,
    cy: int,
    *,
    r_outer: int,
    r_inner: int,
    tri_dx: int,
    tri_top: int,
    tri_bot: int,
    r_reticle: int,
    cross_half: int,
    r_node: float,
    outer_sw: str,
    inner_sw: str,
    outer_dash: str,
    tri_sw: str,
    tri_dash: str,
    ret_sw: str,
    cross_sw: str,
    node_sw: str,
    center_dot_r: float = 0.0,
    indent: str = "  ",
) -> str:
    top_y = cy - tri_top
    bot_y = cy + tri_bot
    left_x = cx - tri_dx
    right_x = cx + tri_dx
    lines = [
        f'{indent}<circle cx="{cx}" cy="{cy}" r="{r_outer}" fill="none" stroke="#bcc4cf" stroke-width="{outer_sw}" stroke-dasharray="{outer_dash}"/>',
        f'{indent}<circle cx="{cx}" cy="{cy}" r="{r_inner}" fill="none" stroke="#94a3b8" stroke-width="{inner_sw}"/>',
        f'{indent}<polygon points="{cx},{top_y} {right_x},{bot_y} {left_x},{bot_y}" fill="none" stroke="#11151c" stroke-width="{tri_sw}" stroke-dasharray="{tri_dash}"/>',
        _silver_eyeball_primitives(
            float(cx),
            float(cy),
            r_globe=1.15 * r_reticle,
            r_iris=0.64 * r_reticle,
            r_pupil=0.35 * r_reticle,
            r_glint=max(0.9, 0.16 * r_reticle),
            globe_fill=f"url(#triad-eyeball-{cx}-{cy})",
            iris_fill="#94a3b8",
            iris_stroke="#334155",
            iris_sw=cross_sw,
            pupil_fill="#020617",
            globe_grad_id=f"triad-eyeball-{cx}-{cy}",
            indent=indent,
        ),
    ]
    for nx, ny, col in (
        (cx, top_y, "#494cb6"),
        (left_x, bot_y, "#006e41"),
        (right_x, bot_y, "#a22d00"),
    ):
        lines.append(f'{indent}<circle cx="{nx}" cy="{ny}" r="{r_node}" fill="#ffffff" stroke="{col}" stroke-width="{node_sw}"/>')
    return "\n".join(lines)


def build_title_page_html(meta: dict[str, str], chrome: dict | None = None) -> str:
    """Render the formal interior Title Page (Folha de Rosto) preceding the TOC."""
    ch = chrome or DEFAULT_CHROME_EN
    tp = ch.get("title_page", DEFAULT_CHROME_EN["title_page"])
    def_tp = DEFAULT_CHROME_EN["title_page"]
    tight = _is_tight_script(meta.get("language", "en"))

    main_title, subtitle = _split_book_title(meta, "Theory and Ethics of Strategy Under Uncertainty")
    url_display = re.sub(r"^https?://", "", meta.get("url", "stochology.org")).rstrip("/")
    author_disp = meta["author"].upper() if not tight else meta["author"]

    emblem_body = _triad_emblem_primitives(
        60,
        60,
        r_outer=52,
        r_inner=37,
        tri_dx=34,
        tri_top=39,
        tri_bot=20,
        r_reticle=9,
        cross_half=14,
        r_node=6.5,
        outer_sw="1.2",
        inner_sw="1",
        outer_dash="3 3",
        tri_sw="1.4",
        tri_dash="4 3",
        ret_sw="1.6",
        cross_sw="1.2",
        node_sw="2.5",
        center_dot_r=2.2,
    )
    emblem_svg = (
        f'<svg class="tp-emblem" viewBox="0 0 120 120" role="img" aria-label="{xml_escape_attr(_cfg_str(tp, def_tp, "emblem_aria"))}">\n'
        f"{emblem_body}\n"
        "</svg>"
    )

    return f"""  <section class="pdf-title-page" aria-label="{xml_escape_attr(_cfg_str(tp, def_tp, "aria_label"))}">
    <div class="tp-top">
      <p class="tp-eyebrow">{xml_escape_text(_cfg_str(tp, def_tp, "eyebrow"))}</p>
      <div class="pdf-triad-rule tp-triad-rule" aria-hidden="true"><span></span><span></span><span></span></div>
    </div>

    <div class="tp-center">
      <p class="tp-author">{xml_escape_text(author_disp)}</p>
      <h1 class="tp-title">{xml_escape_text(main_title)}</h1>
      <p class="tp-subtitle">{xml_escape_text(subtitle)}</p>

      <div class="tp-emblem-wrap">
        {emblem_svg}
        <div class="tp-emblem-meta">
          <p class="tp-emblem-kicker">{xml_escape_text(_cfg_str(tp, def_tp, "emblem_kicker"))}</p>
          <p class="tp-emblem-eq"><span dir="ltr" style="unicode-bidi: isolate;"><i>M</i><sub>Leontief</sub> = min(<i>S</i><sub>epi</sub>, <i>S</i><sub>vital</sub>, <i>S</i><sub>gov</sub>) &nbsp;·&nbsp; 𝒟<sub>diag</sub> = (<i>M</i><sub>Leontief</sub>, &Theta;<sub>basin</sub>)</span><br/>{tp.get("emblem_sub", def_tp["emblem_sub"])}</p>
        </div>
      </div>
    </div>

    <div class="tp-colophon">
      <div>
        <strong>{xml_escape_text(_cfg_str(tp, def_tp, "colophon_scope"))}</strong><br/>
        {xml_escape_text(_cfg_str(tp, def_tp, "colophon_license"))} {xml_escape_text(meta["rights"])}<br/>
        <span dir="ltr">github.com/0b3st4f3r4/stochology</span>
      </div>
      <div class="tp-colophon-right">
        <strong>{xml_escape_text(url_display)}</strong><br/>
        {xml_escape_text(_cfg_str(tp, def_tp, "colophon_format"))}<br/>
        {xml_escape_text(meta["date"])}
      </div>
    </div>
  </section>"""


# Classical-script original epigraph passages (kept verbatim across all editions)
_EPIGRAPH_ORIGS: dict[int, tuple[str, str, str, str]] = {
    1: ("ep-orig ep-serif-orig", "ak", "ltr", "«Sɛ wo were fi na wosankofa a yɛnkyi.»"),
    2: ("ep-orig ep-cjk", "lzh", "ltr", "「昔之善戰者，先為不可勝，以待敵之可勝。不可勝在己，可勝在敵。」"),
    3: ("ep-orig ep-deva", "sa", "ltr", "«कर्मण्येवाधिकारस्ते मा फलेषु कदाचन।»"),
    4: ("ep-orig ep-serif-orig", "pi", "ltr", "«Mā anussavena, mā paramparāya, mā itikirāya, mā piṭakasampadānena…»"),
    5: ("ep-orig ep-ar", "ar", "rtl", "«فطالب الحق ليس هو الناظر في كتب المتقدمين، المسترسل مع طبعه في حسن الظن بهم، بل طالب الحق هو المتهم لظنه فيهم، المتوقف فيما يفهمه عنهم، المتبع الحجة والبرهان…»"),
    6: ("ep-orig ep-serif-orig", "grc", "ltr", "«Ὁ βίος βραχύς, ἡ δὲ τέχνη μακρή, ὁ δὲ καιρὸς ὀξύς, ἡ δὲ πεῖρα σφαλερή, ἡ δὲ κρίσις χαλεπή.»"),
    7: ("ep-orig ep-serif-orig", "nci", "ltr", "«Tlaalahui, tlapetzcahui in tlalticpac.»"),
    8: ("ep-orig ep-serif-orig", "ay", "ltr", "«Qhipnayr uñtasis sarnaqapxañani.»"),
    9: ("ep-orig ep-serif-orig", "mi", "ltr", "«Kia whakatōmuri te haere whakamua.»"),
}


def build_epigraph_html(meta: dict[str, str], chrome: dict | None = None) -> str:
    """Render the dedicated 10-tradition Epigraph (∞) leaf between Title Page and Contents."""
    _ = meta
    ch = chrome or DEFAULT_CHROME_EN
    ep = ch.get("epigraph", DEFAULT_CHROME_EN["epigraph"])
    default_entries = DEFAULT_CHROME_EN["epigraph"]["entries"]
    entries = ep.get("entries") if isinstance(ep.get("entries"), list) and len(ep["entries"]) == 10 else default_entries
    q_open = str(ep.get("quote_open", "“"))
    q_close = str(ep.get("quote_close", "”"))

    lemniscate_svg = f"""<svg class="ep-lemniscate" viewBox="0 0 88 36" role="img" aria-label="{xml_escape_attr(str(ep.get("mark_aria", "Infinity epigraph mark")))}">
      <line x1="2" y1="18" x2="7" y2="18" stroke="#bcc4cf" stroke-width="1"/>
      <line x1="81" y1="18" x2="86" y2="18" stroke="#bcc4cf" stroke-width="1"/>
      <path d="M 44 18 C 34 5, 10 5, 10 18 C 10 31, 34 31, 44 18 C 54 5, 78 5, 78 18 C 78 31, 54 31, 44 18 Z" fill="none" stroke="#475569" stroke-width="2.1" stroke-linejoin="round"/>
      <circle cx="22" cy="18" r="2.1" fill="#494cb6"/>
      <circle cx="44" cy="18" r="2.1" fill="#006e41"/>
      <circle cx="66" cy="18" r="2.1" fill="#a22d00"/>
    </svg>"""

    def render_entry(idx: int) -> str:
        item = entries[idx] if isinstance(entries[idx], dict) else default_entries[idx]
        region = xml_escape_text(str(item.get("region", default_entries[idx]["region"])))
        raw_quote = str(item.get("quote", default_entries[idx]["quote"])).strip()
        if raw_quote.startswith((q_open, "“", "\"", "«", "「")) and raw_quote.endswith((q_close, "”", "\"", "»", "」")):
            quote_html = _render_safe_inline_html(raw_quote)
        else:
            quote_html = f"{xml_escape_text(q_open)}{_render_safe_inline_html(raw_quote)}{xml_escape_text(q_close)}"
        attrib = str(item.get("attrib", default_entries[idx]["attrib"])).lstrip("—–- ").strip()
        orig_html = ""
        if idx in _EPIGRAPH_ORIGS:
            cls, lang_attr, dir_attr, orig_txt = _EPIGRAPH_ORIGS[idx]
            orig_html = f'\n          <p class="{cls}" lang="{lang_attr}" dir="{dir_attr}">{xml_escape_text(orig_txt)}</p>'
        return (
            '        <article class="ep-entry">\n'
            f'          <p class="ep-region">{region}</p>'
            f"{orig_html}\n"
            f'          <p class="ep-quote">{quote_html}</p>\n'
            f'          <p class="ep-attrib">&mdash; {attrib}</p>\n'
            '        </article>'
        )

    col1 = "\n\n".join(render_entry(i) for i in range(5))
    col2 = "\n\n".join(render_entry(i) for i in range(5, 10))

    return f"""  <section id="front-epigraph" class="pdf-epigraph" aria-label="{xml_escape_attr(str(ep.get("aria_label", "Epigraph")))}">
    <div class="ep-top">
      <span class="ep-brand">
        <span class="ep-kicker">{xml_escape_text(str(ep.get("kicker", "∞ · EPIGRAPH")))}</span>
        {lemniscate_svg}
      </span>
      <span class="ep-tag">{xml_escape_text(str(ep.get("tag", "TEN ANCESTRAL HORIZONS")))}</span>
    </div>

    <div class="ep-columns">
      <div class="ep-col">
{col1}
      </div>

      <div class="ep-col">
{col2}
      </div>
    </div>

    <div class="ep-foot">
      <span>{xml_escape_text(str(ep.get("foot_left", "∞ OPEN HORIZON · BEFORE THRESHOLD Ø")))}</span>
      <span>{xml_escape_text(str(ep.get("foot_right", "STÓKHOS · LÓGOS")))}</span>
    </div>
  </section>"""


def _build_header_strip_node(
    folio_label: str,
    pills: list[tuple[str, bool]],
    station_mode: str = "none",
    active_sites: frozenset[str] = frozenset(),
) -> Node:
    left = Node(
        "div",
        [("class", "pdf-ch-head-left")],
        [Node("span", [("class", "pdf-ch-folio")], [folio_label])],
    )
    right_children: list[Node | str] = []
    for text, is_muted in pills:
        cls = "pdf-ch-pill pdf-ch-pill--muted" if is_muted else "pdf-ch-pill"
        right_children.append(Node("span", [("class", cls)], [text]))

    if station_mode != "none":
        active_cls = "is-super" if station_mode == "superposed" else "is-active"
        nodes: list[Node | str] = []
        for idx in range(1, 8):
            site = f"T{idx}"
            cls = f"pdf-station-node {active_cls}" if site in active_sites else "pdf-station-node"
            nodes.append(Node("span", [("class", cls)], [site]))
        right_children.append(Node("div", [("class", "pdf-station-bar"), ("aria-hidden", "true")], nodes))

    right = Node("div", [("class", "pdf-ch-head-right")], right_children)
    return Node("header", [("class", "pdf-ch-head")], [left, right])


def build_presentation_html(meta: dict[str, str], chrome: dict | None = None) -> str:
    """Render the Presentation (Ø) framing page immediately after Contents."""
    _ = meta
    ch = chrome or DEFAULT_CHROME_EN
    pr = ch.get("presentation", DEFAULT_CHROME_EN["presentation"])
    def_pr = DEFAULT_CHROME_EN["presentation"]

    triad_items = pr.get("cards") if isinstance(pr.get("cards"), list) and len(pr["cards"]) == 3 else def_pr["cards"]
    accents = ["#494cb6", "#006e41", "#a22d00"]
    triad_nodes: list[str] = []
    for idx, item in enumerate(triad_items):
        c = item if isinstance(item, dict) else def_pr["cards"][idx]
        triad_nodes.append(
            f'      <div class="pres-triad-card" style="--card-accent: {accents[idx]};">\n'
            f'        <p class="pres-card-tag">{xml_escape_text(str(c.get("tag", def_pr["cards"][idx]["tag"])))}</p>\n'
            f'        <p class="pres-card-title">{c.get("title", def_pr["cards"][idx]["title"])}</p>\n'
            f'        <p class="pres-card-body">{c.get("body", def_pr["cards"][idx]["body"])}</p>\n'
            '      </div>'
        )

    path_items = (
        pr.get("paths_items_html")
        if isinstance(pr.get("paths_items_html"), list) and len(pr["paths_items_html"]) == 4
        else def_pr["paths_items_html"]
    )
    paths_li = "\n".join(f"      <li>{item}</li>" for item in path_items)
    header_html = render_node(
        _build_header_strip_node(
            str(pr.get("kicker", "Ø · PRESENTATION")),
            [(str(pr.get("badge", "THRESHOLD Ø")), False)],
        )
    )

    return f"""  <section id="front-presentation" class="pdf-presentation" style="--part-accent: #475569; --part-tint: #f1f4f8; --ch-accent: #475569; --ch-tint: #f1f4f8;" aria-label="{xml_escape_attr(str(pr.get("aria_label", "Presentation")))}">
    {header_html}

    <h1>{xml_escape_text(str(pr.get("heading", "Ø — Presentation")))}</h1>

    <p class="pdf-lead">{xml_escape_text(str(pr.get("lead", def_pr["lead"])))}</p>

    <p>{pr.get("para1_html", def_pr["para1_html"])}</p>

    <p>{pr.get("para2_html", def_pr["para2_html"])}</p>

    <div class="pres-triad-grid">
{chr(10).join(triad_nodes)}
    </div>

    <h2>{xml_escape_text(str(pr.get("paths_heading", def_pr["paths_heading"])))}</h2>

    <p>{pr.get("paths_intro_html", def_pr["paths_intro_html"])}</p>

    <ul class="pres-paths">
{paths_li}
    </ul>

    <div class="pres-note">
      <span class="pres-note-label">{xml_escape_text(str(pr.get("note_label", def_pr["note_label"])))}</span>
      {pr.get("note_body_html", def_pr["note_body_html"])}
    </div>
  </section>"""


_PLATE_LUMA = (0.2126, 0.7152, 0.0722)
_PLATE_U_NORM = (
    sum(
        math.sqrt(sum(((1.0 if i == j else 0.0) - _PLATE_LUMA[i]) ** 2 for j in range(3)))
        for i in range(3)
    )
    / 3.0
)
_PLATE_B_PRISM = (
    (0.377131, -0.360475, -0.016656),
    (-0.330583, 0.739876, -0.409293),
    (-0.263301, -0.676658, 0.939959),
)
_PLATE_DEFAULT_HUE = 36.9  # T7 (666 nm · Red · DEFAULT_POS = 306)
_PLATE_FILTER_KIND: dict[str, tuple[str, float, float]] = {
    "opening-plate.jpg": ("spectrum", 0.0, _PLATE_DEFAULT_HUE),
    "part-i-plate.jpg": ("single", 36.0, 312.0),     # Part I   · 360 nm · Ultraviolet (T1)
    "part-ii-plate.jpg": ("single", 215.0, 273.1),   # Part II  · 415 nm · Indigo (T2)
    "part-iii-plate.jpg": ("single", 140.0, 241.5),  # Part III · 455 nm · Blue (T3)
    "part-iv-plate.jpg": ("single", 140.0, 148.0),   # Part IV  · 525 nm · Green (T4)
    "book-iv-plate.jpg": ("single", 140.0, 185.0),   # Book IV  · Teal · Initiative & Kairós
    "part-v-plate.jpg": ("single", 36.0, 90.0),      # Part V   · 575 nm · Yellow (T5)
    "part-vi-plate.jpg": ("single", 36.0, 49.1),     # Part VI  · 635 nm · Orange (T6)
    "part-vii-plate.jpg": ("single", 12.0, 25.0),    # Part VII · 700 nm · Red (T7)
}


def _oklch_to_linear_srgb(L: float, C: float, Hdeg: float) -> tuple[float, float, float]:
    h = math.radians(Hdeg)
    a = C * math.cos(h)
    b = C * math.sin(h)
    l_ = L + 0.3963377774 * a + 0.2158037573 * b
    m_ = L - 0.1055613458 * a - 0.0638541728 * b
    s_ = L - 0.0894841775 * a - 1.2914855480 * b
    l, m, s = l_ * l_ * l_, m_ * m_ * m_, s_ * s_ * s_
    return (
        +4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s,
        -1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s,
        -0.0041960863 * l - 0.7034186147 * m + 1.7076147010 * s,
    )


def _oklch_srgb01(L: float, C: float, Hdeg: float) -> tuple[float, float, float]:
    eps = 1e-6
    rgb = _oklch_to_linear_srgb(L, C, Hdeg)
    if not all(-eps <= c <= 1.0 + eps for c in rgb):
        lo, hi = 0.0, C
        for _ in range(18):
            mid = 0.5 * (lo + hi)
            cand = _oklch_to_linear_srgb(L, mid, Hdeg)
            if all(-eps <= c <= 1.0 + eps for c in cand):
                lo, rgb = mid, cand
            else:
                hi = mid
        rgb = _oklch_to_linear_srgb(L, lo, Hdeg)
    return tuple(
        12.92 * max(0.0, min(1.0, c))
        if max(0.0, min(1.0, c)) <= 0.0031308
        else 1.055 * (max(0.0, min(1.0, c)) ** (1.0 / 2.4)) - 0.055
        for c in rgb
    )  # type: ignore[return-value]


def _w3c_hue_matrix(deg: float) -> list[list[float]]:
    rad = math.radians(deg)
    c, s = math.cos(rad), math.sin(rad)
    return [
        [0.213 + c * 0.787 - s * 0.213, 0.715 - c * 0.715 - s * 0.715, 0.072 - c * 0.072 + s * 0.928],
        [0.213 - c * 0.213 + s * 0.143, 0.715 + c * 0.285 + s * 0.140, 0.072 - c * 0.072 - s * 0.283],
        [0.213 - c * 0.213 - s * 0.787, 0.715 - c * 0.715 + s * 0.715, 0.072 + c * 0.928 + s * 0.072],
    ]


def _mul3(A: list[list[float]] | tuple[tuple[float, ...], ...], B: list[list[float]] | tuple[tuple[float, ...], ...]) -> list[list[float]]:
    return [[sum(A[i][k] * B[k][j] for k in range(3)) for j in range(3)] for i in range(3)]


def _format_plate_fe_matrix(M: list[list[float]]) -> str:
    nums: list[str] = []
    for r in range(3):
        nums.extend((f"{M[r][0]:.5f}", f"{M[r][1]:.5f}", f"{M[r][2]:.5f}", "0", "0"))
    nums.extend(("0", "0", "0", "1", "0"))
    return " ".join(nums)


def _build_prism_triad_matrix_str(H: float) -> str:
    sat = 1.05
    vs = [_oklch_srgb01(0.475, 0.165, (H + 120.0 * k) % 360.0) for k in range(3)]
    Tu = [[0.0, 0.0, 0.0] for _ in range(3)]
    for k in range(3):
        dot = sum(vs[k][i] * _PLATE_LUMA[i] for i in range(3))
        cs = [vs[k][i] - dot for i in range(3)]
        norm = math.sqrt(sum(c * c for c in cs)) or 1.0
        for i in range(3):
            Tu[i][k] = cs[i] / norm
    Mc = _mul3(Tu, _PLATE_B_PRISM)
    M = [[_PLATE_LUMA[c] + sat * Mc[r][c] for c in range(3)] for r in range(3)]
    return _format_plate_fe_matrix(M)


def _build_plate_matrix_str(H: float, pre_rot: float) -> str:
    sat = 1.12
    vs = [_oklch_srgb01(0.58, 0.18, (H + 120.0 * k) % 360.0) for k in range(3)]
    mean = [sum(vs[k][i] for k in range(3)) / 3.0 for i in range(3)]
    ds_iso: list[list[float]] = []
    norm_sum = 0.0
    for k in range(3):
        ds = [vs[k][i] - mean[i] for i in range(3)]
        dot = sum(ds[i] * _PLATE_LUMA[i] for i in range(3))
        iso = [ds[i] - dot for i in range(3)]
        ds_iso.append(iso)
        norm_sum += math.sqrt(sum(x * x for x in iso))
    scale = (_PLATE_U_NORM / ((norm_sum / 3.0) or 1.0)) * sat
    M = [[_PLATE_LUMA[c] + scale * ds_iso[c][r] for c in range(3)] for r in range(3)]
    if pre_rot != 0.0:
        M = _mul3(M, _w3c_hue_matrix(-pre_rot))
    return _format_plate_fe_matrix(M)


def _build_plate_filter_svg_def(filename: str, filter_id: str) -> str:
    """Return the scoped <filter> definition matching the web spectral plate shaders."""
    kind, pre_rot, target_hue = _PLATE_FILTER_KIND.get(filename, ("triad", 0.0, _PLATE_DEFAULT_HUE))
    if kind == "spectrum":
        return (
            f'      <filter id="{xml_escape_attr(filter_id)}" color-interpolation-filters="sRGB" x="0" y="0" width="100%" height="100%">\n'
            "        <feComponentTransfer>\n"
            '          <feFuncR type="linear" slope="1.0811" intercept="-0.0324"/>\n'
            '          <feFuncG type="linear" slope="1.1050" intercept="-0.0331"/>\n'
            '          <feFuncB type="linear" slope="1.1628" intercept="-0.0349"/>\n'
            "        </feComponentTransfer>\n"
            "      </filter>"
        )
    if kind == "triad":
        prism_vals = _build_prism_triad_matrix_str(target_hue)
        brass_vals = _build_plate_matrix_str(target_hue, 36.0)
        return (
            f'      <filter id="{xml_escape_attr(filter_id)}" color-interpolation-filters="sRGB" x="0" y="0" width="100%" height="100%">\n'
            '        <feComponentTransfer result="p">\n'
            '          <feFuncR type="linear" slope="1.0811" intercept="-0.0324"/>\n'
            '          <feFuncG type="linear" slope="1.1050" intercept="-0.0331"/>\n'
            '          <feFuncB type="linear" slope="1.1628" intercept="-0.0349"/>\n'
            "        </feComponentTransfer>\n"
            '        <feColorMatrix in="p" type="matrix" values="0 0 0 0 1 0 0 0 0 1 0 0 0 0 1 6 0 -6 0 -0.12" result="m1"/>\n'
            '        <feColorMatrix in="p" type="matrix" values="0 0 0 0 1 0 0 0 0 1 0 0 0 0 1 0 8 -8 0 -0.08" result="m2"/>\n'
            '        <feComposite in="m1" in2="m2" operator="in" result="mask"/>\n'
            f'        <feColorMatrix in="p" type="matrix" values="{prism_vals}" result="prism"/>\n'
            f'        <feColorMatrix in="p" type="matrix" values="{brass_vals}" result="brass"/>\n'
            '        <feComposite in="brass" in2="mask" operator="in" result="brassMasked"/>\n'
            '        <feComposite in="brassMasked" in2="prism" operator="over"/>\n'
            "      </filter>"
        )
    mat_vals = _build_plate_matrix_str(target_hue, pre_rot)
    return (
        f'      <filter id="{xml_escape_attr(filter_id)}" color-interpolation-filters="sRGB" x="0" y="0" width="100%" height="100%">\n'
        "        <feComponentTransfer>\n"
        '          <feFuncR type="linear" slope="1.0811" intercept="-0.0324"/>\n'
        '          <feFuncG type="linear" slope="1.1050" intercept="-0.0331"/>\n'
        '          <feFuncB type="linear" slope="1.1628" intercept="-0.0349"/>\n'
        "        </feComponentTransfer>\n"
        f'        <feColorMatrix type="matrix" values="{mat_vals}"/>\n'
        "      </filter>"
    )


def build_art_plate_html(filename: str, css_mod: str, aria_label: str, alt_text: str) -> str:
    """Embed a full-bleed hand-drawn editorial plate from book-src/plates/ with T7 (666 nm) Light default filter."""
    plate_path = os.path.join(PLATES_DIR, filename)
    if not os.path.isfile(plate_path):
        raise FileNotFoundError(f"Missing PDF art plate asset: {plate_path}")
    ext = os.path.splitext(filename)[1].lower()
    mime = {
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".png": "image/png",
        ".webp": "image/webp",
    }.get(ext, "image/jpeg")
    with open(plate_path, "rb") as handle:
        b64 = base64.b64encode(handle.read()).decode("ascii")
    filter_id = f"pf-{css_mod}"
    filter_def = _build_plate_filter_svg_def(filename, filter_id)
    svg_label = alt_text or aria_label
    return (
        f'  <section class="pdf-art-plate {xml_escape_attr(css_mod)}" aria-label="{xml_escape_attr(aria_label)}">\n'
        f'    <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 848 1219" preserveAspectRatio="xMidYMid slice" role="img" aria-label="{xml_escape_attr(svg_label)}">\n'
        "      <defs>\n"
        f"{filter_def}\n"
        "      </defs>\n"
        f'      <image href="data:{mime};base64,{b64}" x="0" y="0" width="848" height="1219" preserveAspectRatio="xMidYMid slice" filter="url(#{xml_escape_attr(filter_id)})"/>\n'
        "    </svg>\n"
        "  </section>"
    )


PART_ART_PLATES: dict[str, str] = {
    **{f"part-{r}": f"part-{r}-plate.jpg" for r in ("i", "ii", "iii", "iv", "v", "vi", "vii")},
    "book-i": "part-i-plate.jpg",
    "book-ii": "part-ii-plate.jpg",
    "book-iii": "part-iii-plate.jpg",
    "book-iv": "book-iv-plate.jpg",
    "book-v": "part-iv-plate.jpg",
    "book-vi": "part-v-plate.jpg",
    "book-vii": "part-vi-plate.jpg",
    "book-viii": "part-vii-plate.jpg",
}


def build_back_cover_svg(meta: dict[str, str], chrome: dict | None = None) -> str:
    """Render a full-bleed 160x230mm Swiss Editorial / Instrumentalist vector back cover."""
    ch = chrome or DEFAULT_CHROME_EN
    bc = ch.get("back_cover", DEFAULT_CHROME_EN["back_cover"])
    def_bc = DEFAULT_CHROME_EN["back_cover"]
    lang = meta.get("language", "en")
    is_rtl = meta.get("dir", "ltr") == "rtl"
    tight = _is_tight_script(lang)
    url_display = re.sub(r"^https?://", "", meta.get("url", "stochology.org")).rstrip("/")
    sans_stack, serif_stack, mono_stack = _font_stacks(lang)

    headline_raw = _cfg_str(bc, def_bc, "headline")
    headline_lines = _wrap_cover_lines(headline_raw, max_chars=44)
    if len(headline_lines) > 3:
        headline_lines = _wrap_cover_lines(headline_raw, max_chars=52)[:4]
    head_fs = 54 if len(headline_lines) <= 3 else 45
    head_step = 72 if len(headline_lines) <= 3 else 60

    para1_lines = _wrap_cover_lines(str(bc.get("para1", def_bc["para1"])), max_chars=66)[:4]
    para2_lines = _wrap_cover_lines(str(bc.get("para2", def_bc["para2"])), max_chars=66)[:4]
    author_blurb_lines = _wrap_cover_lines(str(bc.get("about_blurb", def_bc["about_blurb"])), max_chars=46)[:5]

    tx_x = "1960" if is_rtl else "140"
    tx_dir = ' direction="rtl" unicode-bidi="embed"' if is_rtl else ""

    head_svg = "\n".join(
        f'    <text class="cov-serif" x="{tx_x}" y="{324 + idx * head_step}"{tx_dir} fill="#ffffff" font-family="{serif_stack}" '
        f'font-size="{head_fs}" font-weight="400">{xml_escape_text(line)}</text>'
        for idx, line in enumerate(headline_lines)
    )
    bar_y = 324 + max(2, len(headline_lines) - 1) * head_step + 40
    bar_x = "1720" if is_rtl else "140"

    para1_svg = "\n".join(
        f'    <text class="cov-sans" x="{tx_x}" y="{572 + idx * 54}"{tx_dir} fill="#f1f5f9" font-family="{sans_stack}" '
        f'font-size="38" font-weight="400">{xml_escape_text(line)}</text>'
        for idx, line in enumerate(para1_lines)
    )
    para2_svg = "\n".join(
        f'    <text class="cov-sans" x="{tx_x}" y="{816 + idx * 54}"{tx_dir} fill="#cbd5e1" font-family="{sans_stack}" '
        f'font-size="38" font-weight="400">{xml_escape_text(line)}</text>'
        for idx, line in enumerate(para2_lines)
    )
    blurb_svg = "\n".join(
        f'  <text class="cov-serif" x="{tx_x}" y="{2016 + idx * 52}"{tx_dir} fill="#11151c" font-family="{serif_stack}" '
        f'font-size="35" font-weight="400">{xml_escape_text(line)}</text>'
        for idx, line in enumerate(author_blurb_lines)
    )

    bc_panels = bc.get("cards") if isinstance(bc.get("cards"), list) and len(bc["cards"]) == 3 else def_bc["cards"]
    panel_xs = [1380, 760, 140] if is_rtl else [140, 760, 1380]
    panel_accents = ["#808aff", "#00d985", "#ff5821"]
    panel_tag_colors = ["#494cb6", "#006e41", "#a22d00"]
    panels_svg: list[str] = []
    for idx in range(3):
        cx = panel_xs[idx]
        accent = panel_accents[idx]
        tag_col = panel_tag_colors[idx]
        c = bc_panels[idx] if isinstance(bc_panels[idx], dict) else def_bc["cards"][idx]
        tag = str(c.get("tag", def_bc["cards"][idx]["tag"]))
        title = str(c.get("title", def_bc["cards"][idx]["title"]))
        body = str(c.get("body", def_bc["cards"][idx]["body"]))
        body_lines = _wrap_cover_lines(body, max_chars=26)[:4]
        text_x = cx + 546 if is_rtl else cx + 34
        c_dir = ' direction="rtl" unicode-bidi="embed"' if is_rtl else ""
        tag_ls = "" if tight else ' letter-spacing="2.4"'
        body_nodes = "\n".join(
            f'      <text class="cov-sans" x="{text_x}" y="{1286 + i * 44}"{c_dir} fill="#262626" '
            f'font-family="{sans_stack}" font-size="31" font-weight="400">{xml_escape_text(ln)}</text>'
            for i, ln in enumerate(body_lines)
        )
        panels_svg.append(
            f'    <g>\n'
            f'      <rect x="{cx}" y="1068" width="580" height="492" rx="6" fill="#ffffff" fill-opacity="0.96" stroke="#1f252e" stroke-width="1.8"/>\n'
            f'      <rect x="{cx}" y="1068" width="580" height="10" rx="2" fill="{accent}"/>\n'
            f'      <text class="cov-mono" x="{text_x}" y="1132"{c_dir} fill="{tag_col}" font-family="{mono_stack}" font-size="25" font-weight="600"{tag_ls}>{xml_escape_text(tag)}</text>\n'
            f'      <text class="cov-sans" x="{text_x}" y="1192"{c_dir} fill="#0a0a0a" font-family="{sans_stack}" font-size="38" font-weight="700">{xml_escape_text(title)}</text>\n'
            f'      <line x1="{cx + 34}" y1="1226" x2="{cx + 546}" y2="1226" stroke="#d4dae3" stroke-width="1.4"/>\n'
            f'{body_nodes}\n'
            f'    </g>'
        )

    # Subtle decorative watermark arcs in upper black chamber corner
    wm_cx, wm_cy = (280, 440) if is_rtl else (1820, 440)
    wm_arcs = "\n".join(
        f'      <circle cx="{wm_cx}" cy="{wm_cy}" r="{r}" fill="none" stroke="#cbd5e1" stroke-opacity="0.24" stroke-width="1.6" stroke-dasharray="{6 + idx * 4} {8 + idx * 3}"/>'
        for idx, r in enumerate((190, 290, 400, 520))
    )

    top_l_attrs = _svg_text_attrs(is_rtl, tight, 140, 1960, "start", "start", "4.2", rtl_dir=True)
    top_r_attrs = _svg_text_attrs(is_rtl, tight, 1960, 140, "end", "end", "2.5", rtl_dir=True)
    ck_attrs = _svg_text_attrs(is_rtl, tight, 140, 1960, "start", "start", "3.5", rtl_dir=True)
    pk_attrs = _svg_text_attrs(is_rtl, tight, 140, 1960, "start", "start", "3.5", rtl_dir=True)
    ab_ls = "" if tight else ' letter-spacing="-0.8"'
    sk_attrs = _svg_text_attrs(is_rtl, tight, 140, 1960, "start", "start", "2.8", rtl_dir=True)
    auth_attrs = _svg_text_attrs(is_rtl, tight, 140, 1960, "start", "start", "4", rtl_dir=True)
    col_attrs = _svg_text_attrs(is_rtl, tight, 140, 1960, "start", "start", rtl_dir=True)
    url_attrs = _svg_text_attrs(is_rtl, False, 1960, 140, "end", "start", rtl_dir=False)
    author_disp = meta["author"].upper() if not tight else meta["author"]

    scope_lines = bc.get("scope_lines") if isinstance(bc.get("scope_lines"), list) and len(bc["scope_lines"]) == 3 else def_bc["scope_lines"]
    scope_svg = "\n".join(
        f'  <text class="cov-mono" x="{tx_x}" y="{2402 + i * 48}"{tx_dir} fill="#11151c" font-family="{mono_stack}" font-size="25" font-weight="500">{xml_escape_text(str(ln))}</text>'
        for i, ln in enumerate(scope_lines)
    )
    plinth_rule_x1, plinth_rule_x2 = (890, 1960) if is_rtl else (140, 1210)

    # Specification panel geometry (left in RTL, right in LTR)
    panel_x = 140 if is_rtl else 1270
    emb_cx = panel_x + 345
    row_l_x = panel_x + 646 if is_rtl else panel_x + 44
    row_r_x = panel_x + 44 if is_rtl else panel_x + 646
    row_l_attr = ' direction="rtl" unicode-bidi="embed"' if is_rtl else ""
    spec_rows = bc.get("spec_rows") if isinstance(bc.get("spec_rows"), list) and len(bc["spec_rows"]) == 5 else def_bc["spec_rows"]
    spec_rows_svg: list[str] = []
    for idx, row in enumerate(spec_rows):
        r = row if isinstance(row, dict) else def_bc["spec_rows"][idx]
        ry = 2194 + idx * 68
        val_txt = meta["rights"] if idx == 4 and not r.get("value") else str(r.get("value", def_bc["spec_rows"][idx]["value"]))
        val_col = "#475569" if idx == 4 else "#11151c"
        has_rtl_chars = any("\u0600" <= c <= "\u06ff" or "\u0750" <= c <= "\u077f" for c in val_txt)
        if is_rtl:
            row_r_attr = ' text-anchor="end" direction="rtl" unicode-bidi="embed"' if has_rtl_chars else ' text-anchor="start" direction="ltr" unicode-bidi="embed"'
        else:
            row_r_attr = ' text-anchor="end"'
        spec_rows_svg.append(
            f'    <text class="cov-mono" x="{row_l_x}" y="{ry}"{row_l_attr} fill="#4e5866" font-family="{mono_stack}" font-size="25" font-weight="500">{xml_escape_text(str(r.get("label", "")))}</text>\n'
            f'    <text class="cov-mono" x="{row_r_x}" y="{ry}"{row_r_attr} fill="{val_col}" font-family="{mono_stack}" font-size="26" font-weight="500">{xml_escape_text(val_txt)}</text>'
        )

    orders_lbl = str(bc.get("orders_label", "35 ORDERS"))
    eq_ls = "" if tight else ' letter-spacing="1.2"'
    back_aria = f'{meta["title"]} — {bc.get("aria_label", "back cover")}'
    circuit_kicker = str(bc.get("circuit_kicker", def_bc["circuit_kicker"]))
    w_head = max((_visual_width(ln) for ln in headline_lines), default=20.0) * (head_fs * 0.56)
    w_body = max((_visual_width(ln) for ln in (para1_lines + para2_lines)), default=30.0) * (38.0 * 0.56)
    w_kick = _visual_width(circuit_kicker) * (28.0 * 0.62 + (0.0 if tight else 3.5))
    prose_w = min(1580.0, max(1240.0, w_head, w_body, w_kick) + 68.0)
    prose_x = (1984.0 - prose_w) if is_rtl else 116.0
    last_y = (816 + (len(para2_lines) - 1) * 54) if para2_lines else (572 + max(0, len(para1_lines) - 1) * 54)
    prose_y = 202.0
    prose_h = min(824.0, max(760.0, (last_y + 42.0) - prose_y))
    eq_plain = f"MLeontief = min(Sepi, Svital, Sgov) · T1–T7 · {orders_lbl}"
    eq_w = min(1840.0, max(980.0, _visual_width(eq_plain) * (26.0 * 0.60 + (0.0 if tight else 1.2)) + 48.0))
    eq_x = (1984.0 - eq_w) if is_rtl else 116.0
    header_svg = _cover_chamber_header(
        top_l_attrs,
        str(bc.get("top_left", def_bc["top_left"])),
        top_r_attrs,
        str(bc.get("top_right", def_bc["top_right"])),
        mono_stack,
        ticks=True,
        pill_backdrops=True,
        is_rtl=is_rtl,
        tight=tight,
    )
    chamber_body = f"""    <g>
{wm_arcs}
      <circle cx="{wm_cx}" cy="{wm_cy}" r="18" fill="#000000" fill-opacity="0.85"/>
      <circle cx="{wm_cx}" cy="{wm_cy}" r="14" fill="none" stroke="#cbd5e1" stroke-opacity="0.55" stroke-width="2.2"/>
      <circle cx="{wm_cx}" cy="{wm_cy}" r="4" fill="#cbd5e1" fill-opacity="0.72"/>
    </g>

{header_svg}

    <rect x="{prose_x:.1f}" y="{prose_y:.1f}" width="{prose_w:.1f}" height="{prose_h:.1f}" rx="8" fill="#000000" fill-opacity="0.95" stroke="#475569" stroke-width="1.5"/>
    <text class="cov-mono" {ck_attrs} y="248" fill="#cbd5e1" font-family="{mono_stack}" font-size="28" font-weight="600">{xml_escape_text(circuit_kicker)}</text>
{head_svg}
    <rect x="{bar_x}" y="{bar_y}" width="240" height="5" fill="#cbd5e1"/>

{para1_svg}
{para2_svg}

{chr(10).join(panels_svg)}

    <line x1="140" y1="1624" x2="1960" y2="1624" stroke="#1f252e" stroke-width="1.5"/>
    <rect x="{eq_x:.1f}" y="1654" width="{eq_w:.1f}" height="56" rx="6" fill="#000000" fill-opacity="0.95" stroke="#475569" stroke-width="1.4"/>
    <text class="cov-mono" x="{tx_x}" y="1692"{' text-anchor="end"' if is_rtl else ''} direction="ltr" unicode-bidi="embed" fill="#ffffff" font-family="{mono_stack}" font-size="26" font-weight="600"{eq_ls}>M<tspan dy="5" font-size="19">Leontief</tspan><tspan dy="-5"> = min(S</tspan><tspan dy="5" font-size="19">epi</tspan><tspan dy="-5">, S</tspan><tspan dy="5" font-size="19">vital</tspan><tspan dy="-5">, S</tspan><tspan dy="5" font-size="19">gov</tspan><tspan dy="-5">)&#160;·&#160;T</tspan><tspan dy="5" font-size="19">1</tspan><tspan dy="-5">–T</tspan><tspan dy="5" font-size="19">7</tspan><tspan dy="-5">&#160;·&#160;{xml_escape_text(orders_lbl)}</tspan></text>"""
    plinth_body = f"""  <text class="cov-mono" {pk_attrs} y="1862" fill="#475569" font-family="{mono_stack}" font-size="28" font-weight="500">{xml_escape_text(str(bc.get("plinth_kicker", def_bc["plinth_kicker"])))}</text>
  <text class="cov-sans" x="{tx_x}" y="1938"{tx_dir} fill="#11151c" font-family="{sans_stack}" font-size="52" font-weight="700"{ab_ls}>{xml_escape_text(str(bc.get("about_heading", def_bc["about_heading"])))}</text>
{blurb_svg}

  <line x1="{plinth_rule_x1}" y1="2292" x2="{plinth_rule_x2}" y2="2292" stroke="#bcc4cf" stroke-width="1.5"/>
  <text class="cov-mono" {sk_attrs} y="2348" fill="#4e5866" font-family="{mono_stack}" font-size="25" font-weight="500">{xml_escape_text(str(bc.get("scope_kicker", def_bc["scope_kicker"])))}</text>
{scope_svg}

  <g>
    <rect x="{panel_x}" y="1840" width="690" height="736" rx="4" fill="#ffffff" stroke="#bcc4cf" stroke-width="2"/>
    <rect x="{panel_x}" y="1840" width="690" height="9" rx="2" fill="#11151c"/>

{_triad_emblem_primitives(
    emb_cx,
    1988,
    r_outer=86,
    r_inner=61,
    tri_dx=55,
    tri_top=64,
    tri_bot=32,
    r_reticle=13,
    cross_half=22,
    r_node=10,
    outer_sw="1.6",
    inner_sw="1.4",
    outer_dash="6 5",
    tri_sw="2.4",
    tri_dash="6 5",
    ret_sw="2.4",
    cross_sw="2",
    node_sw="4.5",
    indent="    ",
)}

    <line x1="{panel_x + 44}" y1="2124" x2="{panel_x + 646}" y2="2124" stroke="#bcc4cf" stroke-width="1.5"/>

{chr(10).join(spec_rows_svg)}
  </g>"""
    return _cover_svg_shell(
        back_aria,
        "back-cov-chamber-clip",
        chamber_body,
        ("#a22d00", "#006e41", "#494cb6") if is_rtl else ("#494cb6", "#006e41", "#a22d00"),
        plinth_body,
        mono_stack=mono_stack,
        sans_stack=sans_stack,
        auth_attrs=auth_attrs,
        author_disp=author_disp,
        sub_attrs=col_attrs,
        sub_text=str(bc.get("colophon_left", def_bc["colophon_left"])),
        sub_fs=26,
        url_attrs=url_attrs,
        url_display=url_display,
        rights_date=f'{meta["rights"]} · {meta["date"]}',
        chamber_bg_extra=_cover_trapezoid_grain_svg(),
    )


PART_STYLES: dict[str, dict[str, str]] = {
    **_PUB["pdf"]["part_styles"],
    **_PUB["pdf"].get("canonical_book_styles", {}),
}

STRATUM_STYLES: dict[int, tuple[str, str, str, str]] = {
    int(k): (v["roman"], v["orders"], v["accent"], v["tint"])
    for k, v in _PUB["pdf"]["stratum_styles"].items()
}

ROMAN_TO_STRATUM = _PUB["pdf"]["roman_to_stratum"]

SITE_STYLES: dict[str, tuple[str, str]] = {
    site: (spec["accent"], spec["tint"])
    for site, spec in _PUB["pdf"]["site_styles"].items()
}

def _truncate_words(text: str, limit: int) -> str:
    clean = re.sub(r"\s+", " ", text).strip()
    if _visual_width(clean) <= limit:
        return clean
    has_wide = any(unicodedata.east_asian_width(ch) in ("W", "F") for ch in clean)
    budget = max(2.0, limit - 1.5)
    acc = 0.0
    end_idx = 0
    for idx, ch in enumerate(clean):
        w = _char_visual_width(ch)
        if acc + w > budget and idx > 0 and unicodedata.category(ch) not in ("Mn", "Mc"):
            break
        acc += w
        end_idx = idx + 1
    prefix = clean[:end_idx]
    if not has_wide and " " in prefix:
        cut = prefix.rsplit(" ", 1)[0].rstrip(" ,;:-·")
        if cut:
            return cut + "…"
    return prefix.rstrip(" ,;:-·、，") + "…"


def _strip_part_prefix(part_title: str, part_key: str) -> str:
    """Strip 'Part X — ' / 'Book X — ' / localized book or part prefixes cleanly."""
    if part_key in ("front", "appendices", "epilogue"):
        return part_title.strip()
    if "—" in part_title or "–" in part_title:
        stripped = re.sub(r"^[^—–]+?\s*[—–]+\s*", "", part_title, count=1).lstrip("—–- \t").strip()
        if stripped:
            return stripped
    for pat in (
        r"^(?:Part|Book|Livro|Libro|Livre|Buch|Boek|Книга)\s+[IVX0-9]+\s*[—–\-:：]*\s*",
        r"^الكتاب\s+\S+\s*[—–\-:：]*\s*",
        r"^第[一二三四五六七八九十百0-9]+[卷部部分]\s*[—–\-:：]*\s*",
        r"^(?:पुस्तक|भाग)\s+\S+\s*[—–\-:：]*\s*",
    ):
        stripped = re.sub(pat, "", part_title, flags=re.IGNORECASE).lstrip("—–- \t").strip()
        if stripped and stripped != part_title.strip():
            return stripped
    if ":" in part_title or "：" in part_title:
        m = re.match(r"^([^:：]{1,28})[:：]\s*(.+)$", part_title)
        if m:
            return m.group(2).lstrip("—–- \t").strip()
    return part_title.strip()


def _strip_entry_prefix(title: str, slug: str, part_key: str) -> str:
    """Strip 'Layer NN: ' or 'Appendix X — ' prefix across all 11 languages."""
    if re.match(r"^(?:5[1-9]|[6-8]\d|90)-", slug):
        s = re.sub(r"^Layer\s+\d+\s*[:：—–-]+\s*", "", title).lstrip("—–- \t").strip()
        if s != title.strip():
            return s
        m = re.match(r"^[^:：]{1,45}[:：]\s*(.+)$", title)
        if m:
            return m.group(1).lstrip("—–- \t").strip()
        m2 = re.match(r"^[^—–]{1,45}[—–]+\s*(.+)$", title)
        if m2:
            return m2.group(1).lstrip("—–- \t").strip()
        return title
    if part_key == "appendices" or re.match(r"^appendix-[a-g]-", slug):
        s = re.sub(r"^Appendix\s+[A-G]\s*[—–-]+\s*", "", title).lstrip("—–- \t").strip()
        if s != title.strip():
            return s
        if "—" in title or "–" in title:
            m = re.match(r"^[^—–]+?\s*[—–]+\s*(.+)$", title)
            if m:
                return m.group(1).lstrip("—–- \t").strip()
        m2 = re.match(r"^[^:：]{1,30}[:：]\s*(.+)$", title)
        if m2:
            return m2.group(1).lstrip("—–- \t").strip()
        return title
    return title

def _build_part_motif_svg(part_key: str, bright: str, accent: str, cx: float = 1400.0) -> str:
    """Generate a bespoke architectural vector motif centered around (cx, 860)."""
    part_key = {
        "book-i": "part-i",
        "book-ii": "part-ii",
        "book-iii": "part-iii",
        "book-v": "part-iv",
        "book-vi": "part-v",
        "book-vii": "part-vi",
        "book-viii": "part-vii",
    }.get(part_key, part_key)
    cy = 860.0
    elems: list[str] = [
        f'<circle cx="{cx:.0f}" cy="{cy:.0f}" r="430" fill="#000000" fill-opacity="0.54"/>',
        f'<circle cx="{cx:.0f}" cy="{cy:.0f}" r="430" fill="none" stroke="#ffffff" stroke-opacity="0.18" stroke-width="1.5"/>',
        f'<circle cx="{cx:.0f}" cy="{cy:.0f}" r="430" fill="none" stroke="{bright}" stroke-opacity="0.32" stroke-width="1.5" stroke-dasharray="4 14"/>',
    ]

    if part_key == "part-i":
        # Crosswind ballistic arc sheaf aiming at a round silver eyeball
        tx, ty = cx + 180.0, 740.0
        ox, oy = cx - 540.0, 1210.0
        for k in range(-4, 5):
            if k == 0:
                continue
            s = k / 4.0
            op = 0.14 + 0.14 * (1.0 - abs(s))
            elems.append(
                f'<path d="M {ox:.0f} {oy:.0f} C {cx - 320 + 20*s:.0f} {820 + 60*s:.0f}, '
                f'{cx - 60 + 25*s:.0f} {660 + 85*s:.0f}, {tx + 35*s:.0f} {ty + 110*s:.0f}" '
                f'fill="none" stroke="#e6eaf0" stroke-opacity="{op:.2f}" stroke-width="1.6"/>'
            )
        elems.append(
            f'<path d="M {ox:.0f} {oy:.0f} C {cx - 320:.0f} 820, {cx - 60:.0f} 660, {tx:.0f} {ty:.0f}" '
            f'fill="none" stroke="{bright}" stroke-width="4.5" stroke-linecap="round"/>'
        )
        elems.append(f'<circle cx="{ox:.0f}" cy="{oy:.0f}" r="9" fill="#000000" stroke="#e6eaf0" stroke-width="2.5"/>')
        elems.append(
            _silver_eyeball_primitives(
                tx,
                ty,
                r_globe=22.0,
                r_iris=12.5,
                r_pupil=7.0,
                r_glint=2.8,
                globe_fill="url(#part-i-eyeball-globe)",
                iris_fill="#94a3b8",
                iris_stroke="#1e293b",
                iris_sw="1.8",
                pupil_fill="#020617",
                halo_r=38.0,
                halo_sw="1.5",
                halo_opacity="0.55",
                globe_grad_id="part-i-eyeball-globe",
                indent="",
            )
        )

    elif part_key == "part-ii":
        # Three orthogonal disciplinary strata planes (Math, Philosophy, Natural Science)
        planes = [(-175, "#9fabff"), (0, "#48cf8a"), (175, "#ff906f")]
        for dy, col in planes:
            y = cy + dy
            pts = f"{cx - 260:.0f},{y:.0f} {cx:.0f},{y - 95:.0f} {cx + 260:.0f},{y:.0f} {cx:.0f},{y + 95:.0f}"
            elems.append(f'<polygon points="{pts}" fill="{col}" fill-opacity="0.08" stroke="{col}" stroke-width="2.6" stroke-linejoin="round"/>')
        for px, py_off in [(cx - 130, -47), (cx, 0), (cx + 130, 47)]:
            elems.append(
                f'<line x1="{px:.0f}" y1="{cy - 175 + py_off:.0f}" x2="{px:.0f}" y2="{cy + 175 + py_off:.0f}" '
                f'stroke="#e6eaf0" stroke-opacity="0.32" stroke-width="1.5" stroke-dasharray="5 7"/>'
            )
            for dy, col in planes:
                elems.append(f'<circle cx="{px:.0f}" cy="{cy + dy + py_off:.0f}" r="6" fill="#000000" stroke="{col}" stroke-width="2.5"/>')

    elif part_key == "part-iii":
        # Three-plane convergence triangle + nested Leontief minimum contours
        for r_scale, op in [(340, 0.82), (245, 0.52), (150, 0.34)]:
            pts = " ".join(
                f"{cx + r_scale * math.cos(math.radians(a)):.1f},{cy + r_scale * math.sin(math.radians(a)):.1f}"
                for a in (-90, 30, 150)
            )
            dash = ' stroke-dasharray="6 7"' if r_scale < 340 else ""
            elems.append(
                f'<polygon points="{pts}" fill="none" stroke="{bright}" stroke-opacity="{op:.2f}" '
                f'stroke-width="2.6"{dash} stroke-linejoin="round"/>'
            )
        for a, col in [(-90, "#9fabff"), (150, "#48cf8a"), (30, "#ff906f")]:
            vx = cx + 340 * math.cos(math.radians(a))
            vy = cy + 340 * math.sin(math.radians(a))
            elems.append(f'<line x1="{cx:.0f}" y1="{cy:.0f}" x2="{vx:.1f}" y2="{vy:.1f}" stroke="#e6eaf0" stroke-opacity="0.22" stroke-width="1.5"/>')
            elems.append(f'<circle cx="{vx:.1f}" cy="{vy:.1f}" r="18" fill="#000000" stroke="{col}" stroke-width="4"/>')
            elems.append(f'<circle cx="{vx:.1f}" cy="{vy:.1f}" r="6" fill="{col}"/>')
        elems.append(
            _silver_eyeball_primitives(
                cx,
                cy,
                r_globe=16.0,
                r_iris=9.2,
                r_pupil=5.2,
                r_glint=2.2,
                globe_fill="url(#part-iii-eyeball-globe)",
                iris_fill="#94a3b8",
                iris_stroke="#1e293b",
                iris_sw="1.5",
                pupil_fill="#020617",
                globe_grad_id="part-iii-eyeball-globe",
                indent="",
            )
        )

    elif part_key == "part-iv":
        # Cyclic sequential mediation loop with 3 filter gates
        r_loop = 310.0
        for d0, d1, col in [(166, 254, "#48cf8a"), (-74, 14, "#9fabff"), (46, 134, "#ff906f")]:
            r0, r1 = math.radians(d0), math.radians(d1)
            x0, y0 = cx + r_loop * math.cos(r0), cy + r_loop * math.sin(r0)
            x1, y1 = cx + r_loop * math.cos(r1), cy + r_loop * math.sin(r1)
            elems.append(f'<path d="M {x0:.1f} {y0:.1f} A {r_loop:.0f} {r_loop:.0f} 0 0 1 {x1:.1f} {y1:.1f}" fill="none" stroke="{col}" stroke-width="6"/>')
            mid = math.radians(0.5 * (d0 + d1))
            gx, gy = cx + r_loop * math.cos(mid), cy + r_loop * math.sin(mid)
            elems.append(f'<rect x="{gx - 18:.1f}" y="{gy - 18:.1f}" width="36" height="36" fill="#000000" stroke="{col}" stroke-width="3"/>')
        for a, col in [(-90, "#9fabff"), (150, "#48cf8a"), (30, "#ff906f")]:
            vx, vy = cx + r_loop * math.cos(math.radians(a)), cy + r_loop * math.sin(math.radians(a))
            elems.append(f'<circle cx="{vx:.1f}" cy="{vy:.1f}" r="16" fill="#000000" stroke="{col}" stroke-width="4"/>')

    elif part_key == "part-v":
        # 7 x 5 = 35 multilayer order lattice
        stratum_cols = ["#c79eff", "#96adff", "#4cc9ff", "#52d98c", "#f2cb4b", "#ffa14d", "#ff8078"]
        x0, y0 = cx - 220.0, cy - 270.0
        dx, dy = 110.0, 90.0
        for r in range(7):
            col = stratum_cols[r]
            ry = y0 + r * dy
            elems.append(f'<line x1="{x0 - 28:.0f}" y1="{ry:.0f}" x2="{x0 + 4*dx + 28:.0f}" y2="{ry:.0f}" stroke="{col}" stroke-opacity="0.28" stroke-width="1.5"/>')
            for c in range(5):
                px = x0 + c * dx
                elems.append(f'<rect x="{px - 15:.1f}" y="{ry - 15:.1f}" width="30" height="30" fill="#000000" stroke="{col}" stroke-width="2.6"/>')
                elems.append(f'<circle cx="{px:.1f}" cy="{ry:.1f}" r="4.5" fill="{col}"/>')

    elif part_key == "part-vi":
        # Single laminar trajectory passing 7 sequentially spaced guard stations T1..T7
        x_start, x_end = cx - 360.0, cx + 360.0
        elems.append(f'<line x1="{x_start:.0f}" y1="{cy:.0f}" x2="{x_end:.0f}" y2="{cy:.0f}" stroke="#ffffff" stroke-opacity="0.16" stroke-width="1.5" stroke-dasharray="5 6"/>')
        pts: list[str] = []
        for k in range(7):
            u = k / 6.0
            sx = x_start + (x_end - x_start) * u
            sy = cy - 95.0 * math.sin(u * math.pi)
            pts.append(f"{sx:.1f},{sy:.1f}")
        elems.append(f'<polyline points="{" ".join(pts)}" fill="none" stroke="{bright}" stroke-width="4" stroke-linejoin="round"/>')
        station_cols = ["#c79eff", "#96adff", "#4cc9ff", "#52d98c", "#f2cb4b", "#ffa14d", "#ff8078"]
        for k in range(7):
            u = k / 6.0
            sx = x_start + (x_end - x_start) * u
            sy = cy - 95.0 * math.sin(u * math.pi)
            col = station_cols[k]
            elems.append(f'<line x1="{sx:.1f}" y1="{cy + 40:.0f}" x2="{sx:.1f}" y2="{sy:.1f}" stroke="{col}" stroke-opacity="0.45" stroke-width="1.5"/>')
            elems.append(f'<circle cx="{sx:.1f}" cy="{sy:.1f}" r="18" fill="#000000" stroke="{col}" stroke-width="3.6"/>')
            elems.append(f'<circle cx="{sx:.1f}" cy="{sy:.1f}" r="5.5" fill="#ffffff"/>')

    elif part_key == "part-vii":
        # Superposed 7-site K7 chord interference ring
        r_ring = 320.0
        nodes: list[tuple[float, float]] = []
        for k in range(7):
            a = math.radians(-90.0 + k * (360.0 / 7.0))
            nodes.append((cx + r_ring * math.cos(a), cy + r_ring * math.sin(a)))
        for i in range(7):
            for j in range(i + 1, 7):
                x1, y1 = nodes[i]
                x2, y2 = nodes[j]
                is_hi = (i, j) in {(0, 1), (1, 5), (5, 6), (0, 6)}
                col = bright if is_hi else "#e6eaf0"
                op = "0.85" if is_hi else "0.18"
                sw = "3.2" if is_hi else "1.3"
                elems.append(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{col}" stroke-opacity="{op}" stroke-width="{sw}"/>')
        for nx, ny in nodes:
            elems.append(f'<circle cx="{nx:.1f}" cy="{ny:.1f}" r="16" fill="#000000" stroke="{bright}" stroke-width="3.4"/>')
            elems.append(f'<circle cx="{nx:.1f}" cy="{ny:.1f}" r="4.5" fill="#cbd5e1"/>')
        elems.append(
            _silver_eyeball_primitives(
                cx,
                cy,
                r_globe=26.0,
                r_iris=15.0,
                r_pupil=8.4,
                r_glint=3.4,
                globe_fill="url(#part-vii-eyeball-globe)",
                iris_fill="#94a3b8",
                iris_stroke="#1e293b",
                iris_sw="2.0",
                pupil_fill="#020617",
                globe_grad_id="part-vii-eyeball-globe",
                indent="",
            )
        )

    elif part_key == "book-iv":
        # Tempo & maneuver fulcrum-arc motif (flanking arc bypassing a rigid center)
        elems.append(f'<circle cx="{cx:.0f}" cy="{cy:.0f}" r="275" fill="none" stroke="{accent}" stroke-opacity="0.34" stroke-width="2" stroke-dasharray="6 8"/>')
        elems.append(f'<rect x="{cx - 92:.0f}" y="{cy - 92:.0f}" width="184" height="184" rx="14" transform="rotate(45 {cx:.0f} {cy:.0f})" fill="{accent}" fill-opacity="0.16" stroke="{bright}" stroke-width="3"/>')
        elems.append(f'<path d="M {cx - 290:.0f} {cy + 145:.0f} C {cx - 220:.0f} {cy - 210:.0f}, {cx + 45:.0f} {cy - 315:.0f}, {cx + 265:.0f} {cy - 170:.0f}" fill="none" stroke="{bright}" stroke-width="5.5" stroke-linecap="round"/>')
        elems.append(f'<path d="M {cx + 205:.0f} {cy - 208:.0f} L {cx + 278:.0f} {cy - 163:.0f} L {cx + 214:.0f} {cy - 116:.0f}" fill="none" stroke="{bright}" stroke-width="4.5" stroke-linecap="round" stroke-linejoin="round"/>')
        elems.append(f'<path d="M {cx - 245:.0f} {cy + 185:.0f} C {cx - 50:.0f} {cy + 290:.0f}, {cx + 190:.0f} {cy + 230:.0f}, {cx + 280:.0f} {cy + 35:.0f}" fill="none" stroke="#e6eaf0" stroke-opacity="0.48" stroke-width="2.6" stroke-dasharray="8 8"/>')
        for px, py, col in [(cx - 290, cy + 145, "#e6eaf0"), (cx + 280, cy + 35, bright), (cx, cy - 275, bright), (cx, cy, "#ffffff")]:
            elems.append(f'<circle cx="{px:.0f}" cy="{py:.0f}" r="14" fill="#000000" stroke="{col}" stroke-width="3.2"/>')
            elems.append(f'<circle cx="{px:.0f}" cy="{py:.0f}" r="4.5" fill="{col}"/>')

    elif part_key == "epilogue":
        # Open horizon line, calm concentric ripples, plumb-bob, and three Triad spheres
        hy = cy - 40.0
        elems.append(f'<line x1="{cx - 330:.0f}" y1="{hy:.0f}" x2="{cx + 330:.0f}" y2="{hy:.0f}" stroke="{bright}" stroke-opacity="0.65" stroke-width="2.6"/>')
        for rx, ry, op in [(120, 28, 0.55), (205, 48, 0.36), (290, 68, 0.22)]:
            elems.append(f'<ellipse cx="{cx:.0f}" cy="{cy + 145:.0f}" rx="{rx}" ry="{ry}" fill="none" stroke="#e6eaf0" stroke-opacity="{op:.2f}" stroke-width="1.8"/>')
        elems.append(f'<line x1="{cx:.0f}" y1="{cy - 300:.0f}" x2="{cx:.0f}" y2="{cy + 92:.0f}" stroke="{bright}" stroke-width="2.8"/>')
        elems.append(f'<polygon points="{cx:.0f},{cy + 132:.0f} {cx - 22:.0f},{cy + 78:.0f} {cx + 22:.0f},{cy + 78:.0f}" fill="#000000" stroke="{bright}" stroke-width="3.2" stroke-linejoin="round"/>')
        elems.append(f'<circle cx="{cx:.0f}" cy="{cy - 300:.0f}" r="8" fill="{bright}"/>')
        for dx, col in [(-150.0, "#9fabff"), (0.0, "#48cf8a"), (150.0, "#ff906f")]:
            elems.append(f'<circle cx="{cx + dx:.0f}" cy="{cy + 270:.0f}" r="20" fill="#000000" stroke="{col}" stroke-width="4"/>')
            elems.append(f'<circle cx="{cx + dx:.0f}" cy="{cy + 270:.0f}" r="6" fill="{col}"/>')

    else:
        # Appendices: 7 calibrated vertical apparatus columns A-G
        x0 = cx - 270.0
        for idx in range(7):
            col_x = x0 + idx * 90.0
            h_top = cy - 250.0 + (idx % 3) * 35.0
            h_bot = cy + 250.0 - ((6 - idx) % 2) * 30.0
            elems.append(f'<line x1="{col_x:.0f}" y1="{cy - 280:.0f}" x2="{col_x:.0f}" y2="{cy + 280:.0f}" stroke="#ffffff" stroke-opacity="0.14" stroke-width="1.5"/>')
            elems.append(f'<line x1="{col_x:.0f}" y1="{h_top:.0f}" x2="{col_x:.0f}" y2="{h_bot:.0f}" stroke="{bright}" stroke-width="5" stroke-linecap="butt"/>')
            elems.append(f'<circle cx="{col_x:.0f}" cy="{h_top:.0f}" r="8" fill="#000000" stroke="{bright}" stroke-width="3"/>')
            elems.append(f'<circle cx="{col_x:.0f}" cy="{h_bot:.0f}" r="8" fill="{bright}"/>')

    return "\n      ".join(elems)


def build_part_divider_html(part: TocPart, meta: dict[str, str] | None = None, chrome: dict | None = None) -> str:
    """Render a full-bleed A4 architectural divider page opening a Part or Appendices."""
    ch = chrome or DEFAULT_CHROME_EN
    lang = (meta or {}).get("language", str(ch.get("lang", "en")))
    is_rtl = (meta or {}).get("dir", str(ch.get("dir", "ltr"))) == "rtl"
    tight = _is_tight_script(lang)
    sans_stack, _, mono_stack = _font_stacks(lang)

    pd_cfg = ch.get("part_divider", DEFAULT_CHROME_EN["part_divider"])
    def_pd = DEFAULT_CHROME_EN["part_divider"]
    run_cfg = ch.get("running", DEFAULT_CHROME_EN["running"])
    pd_parts = pd_cfg.get("parts", def_pd["parts"])
    part_over = pd_parts.get(part.key, {}) if isinstance(pd_parts, dict) else {}

    pstyle = PART_STYLES[part.key]
    roman = pstyle["roman"]
    accent = pstyle["accent"]
    dark = pstyle["dark"]
    bright = pstyle["bright"]
    range_txt = str(part_over.get("range", pstyle["range"]))
    book_short = str(run_cfg.get("book_short", "STOCHOLOGY"))

    # Strip "Part X — " prefix cleanly across all languages
    clean_title = _strip_part_prefix(part.title, part.key) or part.title
    clean_w = _visual_width(clean_title)
    if clean_w <= 32:
        title_fs, line_h, wrap_cols = 104, 114, 24
    elif clean_w <= 58:
        title_fs, line_h, wrap_cols = 80, 92, 33
    else:
        title_fs, line_h, wrap_cols = 66, 76, 40
    title_lines = _wrap_cover_lines(clean_title, max_chars=wrap_cols)

    numeral_size = 380 if len(roman) == 1 else (310 if len(roman) == 2 else 230)
    if part.key == "appendices":
        eyebrow = str(pd_cfg.get("appendices_eyebrow", def_pd["appendices_eyebrow"]))
    elif part.key == "epilogue":
        eyebrow = str(pd_cfg.get("epilogue_eyebrow", def_pd.get("epilogue_eyebrow", "EPILOGUE")))
    elif part.key.startswith("book-"):
        eyebrow = str(pd_cfg.get("book_eyebrow_fmt", def_pd.get("book_eyebrow_fmt", "BOOK {roman}"))).format(roman=roman)
    else:
        eyebrow = str(pd_cfg.get("part_eyebrow_fmt", def_pd["part_eyebrow_fmt"])).format(roman=roman)

    t_x = "1965" if is_rtl else "135"
    t_dir = ' direction="rtl" unicode-bidi="embed"' if is_rtl else ""
    t_ls = "" if tight else f' letter-spacing="{-3 if title_fs >= 90 else -2}"'

    title_svg = "\n".join(
        f'  <text class="cov-sans" x="{t_x}" y="{1895 + i * line_h}"{t_dir} fill="#11151c" font-family="{sans_stack}" '
        f'font-size="{title_fs}" font-weight="800"{t_ls}>{xml_escape_text(line)}</text>'
        for i, line in enumerate(title_lines)
    )
    y_rule = 1895 + (len(title_lines) - 1) * line_h + 48
    y_list = y_rule + 64

    # Build concise mini-contents index (subgroups if named, else entries across 1 or 2 columns)
    named_groups = [g for g in part.groups if g.title]
    index_nodes: list[str] = []
    sections_fmt = str(pd_cfg.get("sections_fmt", def_pd["sections_fmt"]))
    if named_groups:
        row_h = 74 if len(named_groups) <= 6 else 66
        for idx, g in enumerate(named_groups[:8]):
            gy = y_list + idx * row_h
            ch_count = len(g.entries)
            first_code = _entry_toc_code(g.entries[0], chrome=ch) if g.entries else ""
            last_code = _entry_toc_code(g.entries[-1], chrome=ch) if g.entries else ""
            span_lbl = f"{first_code}–{last_code}" if first_code != last_code else first_code
            sec_lbl = sections_fmt.format(n=ch_count)
            span_x, title_x, sec_x = (1960, 1760, 140) if is_rtl else (140, 340, 1960)
            span_extra = ' text-anchor="end" direction="ltr" unicode-bidi="embed"' if is_rtl else ""
            title_extra = ' direction="rtl" unicode-bidi="embed"' if is_rtl else ""
            sec_extra = ' text-anchor="end" direction="rtl" unicode-bidi="embed"' if is_rtl else ' text-anchor="end"'
            index_nodes.extend([
                (
                    f'  <text class="cov-mono" x="{span_x}" y="{gy}"{span_extra} fill="{accent}" font-family="{mono_stack}" '
                    f'font-size="29" font-weight="500">{xml_escape_text(span_lbl)}</text>'
                ),
                (
                    f'  <text class="cov-sans" x="{title_x}" y="{gy}"{title_extra} fill="#11151c" font-family="{sans_stack}" '
                    f'font-size="33" font-weight="600">{xml_escape_text(_truncate_words(g.title or "", 58))}</text>'
                ),
                (
                    f'  <text class="cov-mono" x="{sec_x}" y="{gy}"{sec_extra} fill="#4e5866" font-family="{mono_stack}" '
                    f'font-size="26" font-weight="500">{xml_escape_text(sec_lbl)}</text>'
                ),
            ])
    else:
        flat_entries = [e for g in part.groups for e in g.entries]
        use_two_cols = len(flat_entries) > 10
        row_h = 68
        half = (len(flat_entries) + 1) // 2 if use_two_cols else len(flat_entries)
        for idx, entry in enumerate(flat_entries[:18]):
            col = 1 if (use_two_cols and idx >= half) else 0
            row = idx - half if col == 1 else idx
            by = y_list + row * row_h
            code = _entry_toc_code(entry, chrome=ch)
            label = _strip_entry_prefix(entry.title, entry.slug, part.key) if part.key == "appendices" else entry.title
            max_w = 32 if use_two_cols else 54
            code_fs = 27 if use_two_cols else 30
            lbl_fs = 30 if use_two_cols else 35
            lbl_off = 135 if use_two_cols else 160
            bx = (1960 if col == 0 else 1010) if is_rtl else (140 if col == 0 else 1090)
            lbl_x = bx - lbl_off if is_rtl else bx + lbl_off
            code_extra = ' text-anchor="end" direction="ltr" unicode-bidi="embed"' if is_rtl else ""
            lbl_extra = ' direction="rtl" unicode-bidi="embed"' if is_rtl else ""
            index_nodes.extend([
                (
                    f'  <text class="cov-mono" x="{bx}" y="{by}"{code_extra} fill="{accent}" font-family="{mono_stack}" '
                    f'font-size="{code_fs}" font-weight="500">{xml_escape_text(code)}</text>'
                ),
                (
                    f'  <text class="cov-sans" x="{lbl_x}" y="{by}"{lbl_extra} fill="#11151c" font-family="{sans_stack}" '
                    f'font-size="{lbl_fs}" font-weight="500">{xml_escape_text(_truncate_words(label, max_w))}</text>'
                ),
            ])

    clip_id = f"pdiv-{part.key}-clip"
    motif_cx = 700.0 if is_rtl else 1400.0
    motif_svg = _build_part_motif_svg(part.key, bright, accent, cx=motif_cx)

    top_l_attrs = _svg_text_attrs(is_rtl, tight, 140, 1960, "start", "start", "4.2", rtl_dir=True)
    top_r_attrs = _svg_text_attrs(is_rtl, tight, 1960, 140, "end", "end", "2.5", rtl_dir=True)
    eye_attrs = _svg_text_attrs(is_rtl, tight, 140, 1960, "start", "start", "4", rtl_dir=True)
    num_x = "1970" if is_rtl else "130"
    num_anchor = ' text-anchor="end" direction="ltr" unicode-bidi="embed"' if is_rtl else ""
    eye_w = _visual_width(eyebrow) * (32.0 * 0.62 + (0.0 if tight else 4.0)) + 56.0
    rom_w = _visual_width(roman) * (numeral_size * 0.64) + 56.0
    num_card_w = min(680.0, max(400.0, eye_w, rom_w))
    num_card_x = (1988.0 - num_card_w) if is_rtl else 112.0
    num_rule_x1, num_rule_x2 = (num_card_x + 28.0, 1960.0) if is_rtl else (140.0, num_card_x + num_card_w - 28.0)
    header_svg = _cover_chamber_header(
        top_l_attrs,
        book_short,
        top_r_attrs,
        range_txt,
        mono_stack,
        ticks=True,
        pill_backdrops=True,
        is_rtl=is_rtl,
        tight=tight,
    )

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 2100 3019" preserveAspectRatio="xMidYMid slice" direction="ltr" role="img" aria-label="{xml_escape_attr(part.title)}">
  <defs>
    <clipPath id="{clip_id}">
      <rect x="0" y="0" width="2100" height="1660"/>
    </clipPath>
  </defs>
  <rect width="2100" height="3019" fill="#ffffff"/>
  <rect x="0" y="0" width="2100" height="1660" fill="{dark}"/>
  <g clip-path="url(#{clip_id})">
{_cover_trapezoid_grain_svg(1660)}    <g stroke="#181d24" stroke-width="1">
      <line x1="140" y1="0" x2="140" y2="1660"/>
      <line x1="747" y1="0" x2="747" y2="1660"/>
      <line x1="1353" y1="0" x2="1353" y2="1660"/>
      <line x1="1960" y1="0" x2="1960" y2="1660"/>
    </g>
{header_svg}

    <rect x="{num_card_x:.1f}" y="342" width="{num_card_w:.1f}" height="508" rx="8" fill="#000000" fill-opacity="0.95" stroke="{bright}" stroke-opacity="0.58" stroke-width="1.6"/>
    <text class="cov-mono" {eye_attrs} y="408" fill="{bright}" font-family="{mono_stack}" font-size="32" font-weight="600">{xml_escape_text(eyebrow)}</text>
    <text class="cov-sans" x="{num_x}" y="755"{num_anchor} fill="#ffffff" font-family="{sans_stack}" font-size="{numeral_size}" font-weight="800" letter-spacing="-8">{xml_escape_text(roman)}</text>
    <line x1="{num_rule_x1:.1f}" y1="815" x2="{num_rule_x2:.1f}" y2="815" stroke="{bright}" stroke-width="4"/>

    <g>
      {motif_svg}
    </g>
  </g>
  <rect x="0" y="1660" width="2100" height="10" fill="{accent}"/>
  <text class="cov-mono" {eye_attrs} y="1765" fill="{accent}" font-family="{mono_stack}" font-size="32" font-weight="500">{xml_escape_text(eyebrow)}</text>
{title_svg}
  <line x1="140" y1="{y_rule}" x2="1960" y2="{y_rule}" stroke="#bcc4cf" stroke-width="2"/>
{chr(10).join(index_nodes)}
</svg>"""
    return (
        f'  <section id="part-{xml_escape_attr(part.key)}" class="pdf-part-divider" '
        f'data-part="{xml_escape_attr(part.key)}" aria-label="{xml_escape_attr(part.title)}">\n'
        f"{svg}\n"
        "  </section>"
    )


def _entry_toc_code(entry: TocEntry, chrome: dict | None = None) -> str:
    cm = (chrome or DEFAULT_CHROME_EN).get("chapter_meta", DEFAULT_CHROME_EN["chapter_meta"])
    slug = entry.slug
    if slug == "00-preface":
        return "00"
    if slug == "65-epilogue":
        return "65"
    if re.match(r"^(?:part|book)-[ivx]+-introduction$", slug):
        return str(cm.get("toc_intro_code", "INTRO"))
    if re.match(r"^(?:part|book)-[ivx]+-conclusion$", slug):
        return str(cm.get("toc_concl_code", "CONCL"))
    if m := re.match(r"^stratum-(0|[ivx]+)-opening$", slug):
        return f"S-{m.group(1).upper()}"
    if m := re.match(r"^appendix-([a-g])-", slug):
        return m.group(1).upper()
    if m := re.match(r"^(\d{2,3})-", slug):
        num = int(m.group(1))
        if not (entry.part_key.startswith("book-") or entry.part_key == "epilogue"):
            if 51 <= num <= 55:
                return f"M{num - 50:02d}"
            if 56 <= num <= 90:
                return f"L{num - 55:02d}"
        return f"{num:02d}"
    return "·"
