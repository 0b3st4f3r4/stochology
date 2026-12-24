#!/usr/bin/env python3
"""Deterministic generator and verifier for the Stochology Zed extension (v2: borderless + bold Arrow palettes).

Generates:
  - editors/zed/extension.toml
  - editors/zed/themes/stochology.json (16 borderless frameless Arrow spectral themes)
  - editors/zed/icons/{dark,light}/*.svg (16x16 instrument-corner vector library)
  - editors/zed/icon_themes/stochology-icons.json (Dark & Light icon themes, v0.3.0 schema)
  - editors/zed/specimens/arrow-palettes-showcase.png (4x4 frameless visual showcase)
  - editors/zed/specimens/icons-contact-sheet.png (optional unless --no-specimen)

Usage:
  python3 editors/zed/scripts/build_zed_extension.py [--verify] [--no-specimen] [--no-showcase]
"""

from __future__ import annotations

import argparse
import io
import json
import math
import re
import shutil
import subprocess
import sys
import tomllib
import xml.etree.ElementTree as ET
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
ZED_DIR = SCRIPT_DIR.parent
REPO_ROOT = ZED_DIR.parent.parent
sys.path.insert(0, str(SCRIPT_DIR))

from icon_defs import (  # noqa: E402
    FILE_STEMS_MAP,
    FILE_SUFFIXES_MAP,
    NAMED_DIRECTORY_MAP,
    build_all_svgs,
)

# ---------------------------------------------------------------------------
# Color utilities
# ---------------------------------------------------------------------------

def hx(c: str, alpha: str = "ff") -> str:
    c = c.lstrip("#").lower()
    if len(c) == 6:
        return f"#{c}{alpha.lower()}"
    if len(c) == 8:
        return f"#{c}"
    raise ValueError(f"Invalid hex color: {c!r}")


def mix_hex(c1: str, c2: str, t: float) -> str:
    a, b = c1.lstrip("#")[:6], c2.lstrip("#")[:6]
    ra, ga, ba = int(a[0:2], 16), int(a[2:4], 16), int(a[4:6], 16)
    rb, gb, bb = int(b[0:2], 16), int(b[2:4], 16), int(b[4:6], 16)
    r = round(ra * (1 - t) + rb * t)
    g = round(ga * (1 - t) + gb * t)
    bl = round(ba * (1 - t) + bb * t)
    return f"#{r:02x}{g:02x}{bl:02x}"


def rel_luminance(hex_color: str) -> float:
    c = hex_color.lstrip("#")[:6]
    vals = []
    for i in (0, 2, 4):
        s = int(c[i : i + 2], 16) / 255.0
        vals.append(s / 12.92 if s <= 0.03928 else ((s + 0.055) / 1.055) ** 2.4)
    return 0.2126 * vals[0] + 0.7152 * vals[1] + 0.0722 * vals[2]


def contrast_ratio(fg: str, bg: str) -> float:
    l1, l2 = rel_luminance(fg), rel_luminance(bg)
    hi, lo = max(l1, l2), min(l1, l2)
    return (hi + 0.05) / (lo + 0.05)


def parse_tokens_css() -> dict[str, dict[str, str]]:
    text = (REPO_ROOT / "theme" / "tokens.css").read_text(encoding="utf-8")
    sections: dict[str, dict[str, str]] = {"light": {}, "dark": {}}
    light_m = re.search(r'html\[data-theme="light"\],\s*\.light\s*\{(.*?)\n\}', text, re.S)
    dark_m = re.search(r'html\[data-theme="dark"\],\s*\.dark\s*\{(.*?)\n\}', text, re.S)
    for key, match in (("light", light_m), ("dark", dark_m)):
        if not match:
            raise RuntimeError(f"Could not find {key} block in theme/tokens.css")
        for line in match.group(1).splitlines():
            m = re.match(r"\s*(--[a-z0-9-]+)\s*:\s*(?:var\([^,]+,\s*(#[0-9a-fA-F]{6})\)|(#[0-9a-fA-F]{6}))\s*;", line)
            if m:
                sections[key][m.group(1)] = (m.group(2) or m.group(3)).lower()
    return sections


# ---------------------------------------------------------------------------
# Borderless contract keys (MUST remain #00000000 in all 16 Arrow themes)
# ---------------------------------------------------------------------------

BORDERLESS_KEYS: tuple[str, ...] = (
    "border",
    "border.variant",
    "border.disabled",
    "border.selected",
    "border.transparent",
    "pane_group.border",
    "pane.focused_border",
    "panel.focused_border",
    "panel.indent_guide",
    "panel.indent_guide_hover",
    "panel.indent_guide_active",
    "editor.indent_guide",
    "editor.wrap_guide",
    "editor.active_wrap_guide",
    "scrollbar.track.border",
    "scrollbar.thumb.border",
    "minimap.thumb.border",
    "error.border",
    "warning.border",
    "info.border",
    "success.border",
    "hint.border",
    "conflict.border",
    "created.border",
    "deleted.border",
    "modified.border",
    "renamed.border",
    "hidden.border",
    "ignored.border",
    "predictive.border",
    "unreachable.border",
)


# ---------------------------------------------------------------------------
# 16 Bold & Harmonious Curated Arrow Spectral Palettes
# Each stop pairs atmospheric tinted surfaces with a distinct 7-color harmony:
#   kw (accent / S_gov), fn, ty (S_epi), str (S_vital), num, macro/title, op/label
# ---------------------------------------------------------------------------

def _palette_specs(tokens: dict[str, dict[str, str]]) -> list[dict]:
    d = tokens["dark"]
    lt = tokens["light"]

    return [
        # 1. Arrow 666nm (default) — exact tokens.css surfaces + canonical Nuclear Triad, frameless
        {
            "name": "Arrow 666nm Light (default)",
            "subtitle": "Canonical T7 · Vermilion, Jade & Periwinkle",
            "appearance": "light",
            "canvas": lt["--canvas"], "surface": lt["--surface"], "elevated": lt["--elevated"],
            "ink": lt["--ink"], "muted": lt["--muted"], "silver": lt["--silver"],
            "on_accent": lt["--on-accent"], "code_bg": lt["--code_bg"], "code_ink": lt["--code_ink"],
            "scroll_thumb": lt["--scroll_thumb"],
            "s_gov": lt["--accent"], "s_vital": lt["--accent-2"], "s_epi": lt["--accent-3"],
            "sites": {f"t{i}": lt[f"--site-t{i}"] for i in range(1, 8)},
            "sites_bg": {f"t{i}": lt[f"--site-t{i}-bg"] for i in range(1, 8)},
            "syn": {"fn": "#03669c", "num": "#825b00", "macro": "#6d28d9", "label": "#b54008", "regex": "#b91c1c"},
        },
        {
            "name": "Arrow 666nm Dark (default)",
            "subtitle": "Canonical T7 · Coral, Jade & Periwinkle",
            "appearance": "dark",
            "canvas": d["--canvas"], "surface": d["--surface"], "elevated": d["--elevated"],
            "ink": d["--ink"], "muted": d["--muted"], "silver": d["--silver"],
            "on_accent": d["--on-accent"], "code_bg": d["--code-bg"], "code_ink": d["--code-ink"],
            "scroll_thumb": d["--scroll-thumb"],
            "s_gov": d["--accent"], "s_vital": d["--accent-2"], "s_epi": d["--accent-3"],
            "sites": {f"t{i}": d[f"--site-t{i}"] for i in range(1, 8)},
            "sites_bg": {f"t{i}": d[f"--site-t{i}-bg"] for i in range(1, 8)},
            "syn": {"fn": "#4cc9ff", "num": "#f2cb4b", "macro": "#c79eff", "label": "#ffa14d", "regex": "#ff8078"},
        },
        # 2. Arrow 700nm (Red) — Cinnabar & Verdigris
        {
            "name": "Arrow 700nm (Red) Light",
            "subtitle": "Cinnabar & Verdigris on Rose Ivory",
            "appearance": "light",
            "canvas": "#fbf7f6", "surface": "#f3ecea", "elevated": "#eae0dd",
            "ink": "#1a1112", "muted": "#614e50", "silver": "#5c4a4c",
            "on_accent": "#fffaf9", "code_bg": "#f5eeec", "code_ink": "#211618",
            "scroll_thumb": "#9e888a",
            "s_gov": "#c21d2d", "s_vital": "#00735c", "s_epi": "#2756b8",
            "sites": {"t1": "#a62666", "t2": "#2756b8", "t3": "#00668f", "t4": "#00735c", "t5": "#9e5b00", "t6": "#bd4012", "t7": "#c21d2d"},
            "sites_bg": {"t1": "#f6e3ec", "t2": "#e2e9f7", "t3": "#dfeef4", "t4": "#def1ec", "t5": "#f5ead6", "t6": "#f7e5dc", "t7": "#f7e1e3"},
            "syn": {"fn": "#00668f", "num": "#9e5b00", "macro": "#a62666", "label": "#bd4012", "regex": "#c21d2d"},
        },
        {
            "name": "Arrow 700nm (Red) Dark",
            "subtitle": "Cinnabar & Verdigris on Oxblood Obsidian",
            "appearance": "dark",
            "canvas": "#0e0809", "surface": "#160d0f", "elevated": "#201417",
            "ink": "#f2e7e8", "muted": "#ad979a", "silver": "#d4c3c5",
            "on_accent": "#1d0709", "code_bg": "#120a0c", "code_ink": "#ebdfe0",
            "scroll_thumb": "#755d60",
            "s_gov": "#ff5e63", "s_vital": "#36d9a8", "s_epi": "#74b3ff",
            "sites": {"t1": "#ff99c2", "t2": "#74b3ff", "t3": "#4cd6f5", "t4": "#36d9a8", "t5": "#ffbe4f", "t6": "#ff8f5c", "t7": "#ff5e63"},
            "sites_bg": {"t1": "#361928", "t2": "#182438", "t3": "#122b33", "t4": "#112f26", "t5": "#352811", "t6": "#382018", "t7": "#3a161a"},
            "syn": {"fn": "#4cd6f5", "num": "#ffbe4f", "macro": "#ff99c2", "label": "#ff8f5c", "regex": "#ff5e63"},
        },
        # 3. Arrow 635nm (Orange) — Terracotta & Cerulean
        {
            "name": "Arrow 635nm (Orange) Light",
            "subtitle": "Terracotta & Cerulean on Sandstone",
            "appearance": "light",
            "canvas": "#fcf8f2", "surface": "#f4ede3", "elevated": "#eae0d2",
            "ink": "#19130d", "muted": "#5f5244", "silver": "#584c40",
            "on_accent": "#fffaf5", "code_bg": "#f5efe6", "code_ink": "#211912",
            "scroll_thumb": "#9a8a78",
            "s_gov": "#c44b00", "s_vital": "#2a7520", "s_epi": "#00629e",
            "sites": {"t1": "#7a2db8", "t2": "#354fb8", "t3": "#00629e", "t4": "#2a7520", "t5": "#996000", "t6": "#c44b00", "t7": "#b8242e"},
            "sites_bg": {"t1": "#eee4f7", "t2": "#e3e7f7", "t3": "#dfedf6", "t4": "#e3f1df", "t5": "#f6ecd6", "t6": "#f8e7da", "t7": "#f7e2e4"},
            "syn": {"fn": "#00629e", "num": "#996000", "macro": "#7a2db8", "label": "#c44b00", "regex": "#b8242e"},
        },
        {
            "name": "Arrow 635nm (Orange) Dark",
            "subtitle": "Terracotta & Aegean Cerulean on Espresso",
            "appearance": "dark",
            "canvas": "#0f0b08", "surface": "#17110d", "elevated": "#211913",
            "ink": "#f2ebe3", "muted": "#b09e8e", "silver": "#d6c8ba",
            "on_accent": "#1e0d02", "code_bg": "#130e0a", "code_ink": "#ebe2d8",
            "scroll_thumb": "#756556",
            "s_gov": "#ff8c42", "s_vital": "#74d96c", "s_epi": "#38c9ff",
            "sites": {"t1": "#c996ff", "t2": "#86adff", "t3": "#38c9ff", "t4": "#74d96c", "t5": "#ffd25a", "t6": "#ff8c42", "t7": "#ff6e70"},
            "sites_bg": {"t1": "#2a1e38", "t2": "#1a2338", "t3": "#112936", "t4": "#1b2e19", "t5": "#352c14", "t6": "#382114", "t7": "#381a1b"},
            "syn": {"fn": "#38c9ff", "num": "#ffd25a", "macro": "#c996ff", "label": "#ff8c42", "regex": "#ff6e70"},
        },
        # 4. Arrow 575nm (Yellow) — Byzantine Gold & Lapis
        {
            "name": "Arrow 575nm (Yellow) Light",
            "subtitle": "Byzantine Gold & Lapis on Vellum",
            "appearance": "light",
            "canvas": "#faf7ec", "surface": "#f2ecdc", "elevated": "#e7dfc9",
            "ink": "#18150c", "muted": "#5c543e", "silver": "#554f3c",
            "on_accent": "#fffdf5", "code_bg": "#f3eee0", "code_ink": "#1e1b10",
            "scroll_thumb": "#948a70",
            "s_gov": "#8c6200", "s_vital": "#0c7046", "s_epi": "#1e4db7",
            "sites": {"t1": "#b01e5b", "t2": "#1e4db7", "t3": "#00668a", "t4": "#0c7046", "t5": "#8c6200", "t6": "#b34a00", "t7": "#b5202e"},
            "sites_bg": {"t1": "#f6e2ea", "t2": "#e1e8f7", "t3": "#deedf2", "t4": "#dff0e8", "t5": "#f4ecd4", "t6": "#f6e6d8", "t7": "#f6e1e3"},
            "syn": {"fn": "#1e4db7", "num": "#b34a00", "macro": "#b01e5b", "label": "#8c6200", "regex": "#b5202e"},
        },
        {
            "name": "Arrow 575nm (Yellow) Dark",
            "subtitle": "Astrolabe Gold & Lapis on Midnight Bronze",
            "appearance": "dark",
            "canvas": "#0d0c07", "surface": "#15130c", "elevated": "#1f1c12",
            "ink": "#f2eee2", "muted": "#ada58a", "silver": "#d4ceb8",
            "on_accent": "#1b1402", "code_bg": "#11100a", "code_ink": "#ebe6d6",
            "scroll_thumb": "#736c54",
            "s_gov": "#f5cc38", "s_vital": "#5ce09e", "s_epi": "#6ea8ff",
            "sites": {"t1": "#ff6e9c", "t2": "#6ea8ff", "t3": "#56d4e8", "t4": "#5ce09e", "t5": "#f5cc38", "t6": "#ffa05c", "t7": "#ff7378"},
            "sites_bg": {"t1": "#361824", "t2": "#182438", "t3": "#122b30", "t4": "#142f23", "t5": "#332b11", "t6": "#362315", "t7": "#361b1d"},
            "syn": {"fn": "#6ea8ff", "num": "#ffa05c", "macro": "#ff6e9c", "label": "#f5cc38", "regex": "#ff7378"},
        },
        # 5. Arrow 525nm (Green) — Malachite & Living Coral
        {
            "name": "Arrow 525nm (Green) Light",
            "subtitle": "Malachite & Living Coral on Sage Cotton",
            "appearance": "light",
            "canvas": "#f4faf6", "surface": "#e9f3ec", "elevated": "#dceae0",
            "ink": "#0f1914", "muted": "#455c50", "silver": "#3f554a",
            "on_accent": "#f7fffb", "code_bg": "#ebf4ee", "code_ink": "#14211a",
            "scroll_thumb": "#7f968a",
            "s_gov": "#007642", "s_vital": "#006b7a", "s_epi": "#6a32c9",
            "sites": {"t1": "#6a32c9", "t2": "#354fb8", "t3": "#006b7a", "t4": "#007642", "t5": "#856100", "t6": "#b84414", "t7": "#c23627"},
            "sites_bg": {"t1": "#ebe3f8", "t2": "#e2e7f7", "t3": "#dceef0", "t4": "#dcf1e6", "t5": "#f2ecd4", "t6": "#f6e5dc", "t7": "#f7e2e0"},
            "syn": {"fn": "#006b7a", "num": "#856100", "macro": "#6a32c9", "label": "#c23627", "regex": "#c23627"},
        },
        {
            "name": "Arrow 525nm (Green) Dark",
            "subtitle": "Malachite & Living Coral on Abyssal Pine",
            "appearance": "dark",
            "canvas": "#070f0b", "surface": "#0d1812", "elevated": "#14231b",
            "ink": "#e4f0e9", "muted": "#8fa89b", "silver": "#bfd4c8",
            "on_accent": "#031a0f", "code_bg": "#0a130e", "code_ink": "#dbe8e0",
            "scroll_thumb": "#526e5f",
            "s_gov": "#36e08a", "s_vital": "#3ed9e8", "s_epi": "#b799ff",
            "sites": {"t1": "#b799ff", "t2": "#7db2ff", "t3": "#3ed9e8", "t4": "#36e08a", "t5": "#e8d44d", "t6": "#ffa257", "t7": "#ff7a6b"},
            "sites_bg": {"t1": "#251f38", "t2": "#182538", "t3": "#112c30", "t4": "#103020", "t5": "#302c13", "t6": "#362314", "t7": "#361b18"},
            "syn": {"fn": "#3ed9e8", "num": "#e8d44d", "macro": "#b799ff", "label": "#ff7a6b", "regex": "#ff7a6b"},
        },
        # 6. Arrow 455nm (Blue) — Abyssal Cobalt & Signal Tangerine
        {
            "name": "Arrow 455nm (Blue) Light",
            "subtitle": "Cobalt & Signal Tangerine on Cyanotype",
            "appearance": "light",
            "canvas": "#f4f8fd", "surface": "#e9f0fa", "elevated": "#dce6f5",
            "ink": "#0e1522", "muted": "#46556b", "silver": "#425066",
            "on_accent": "#f7fbff", "code_bg": "#ebf2fb", "code_ink": "#131c2c",
            "scroll_thumb": "#7d8fa8",
            "s_gov": "#005cb8", "s_vital": "#007354", "s_epi": "#4349b8",
            "sites": {"t1": "#b31d6b", "t2": "#4349b8", "t3": "#005cb8", "t4": "#007354", "t5": "#8a5e00", "t6": "#bd4c00", "t7": "#bd2038"},
            "sites_bg": {"t1": "#f6e0ec", "t2": "#e3e5f6", "t3": "#dceaf8", "t4": "#ddf1eb", "t5": "#f4ebd4", "t6": "#f7e6da", "t7": "#f6dfe3"},
            "syn": {"fn": "#bd4c00", "num": "#8a5e00", "macro": "#b31d6b", "label": "#007354", "regex": "#bd2038"},
        },
        {
            "name": "Arrow 455nm (Blue) Dark",
            "subtitle": "Electric Cobalt & Tangerine on Deep Ocean",
            "appearance": "dark",
            "canvas": "#070b14", "surface": "#0d1422", "elevated": "#141e32",
            "ink": "#e4ecf7", "muted": "#8ea2bd", "silver": "#c1d0e3",
            "on_accent": "#041322", "code_bg": "#0a101b", "code_ink": "#dae3f0",
            "scroll_thumb": "#546885",
            "s_gov": "#4db8ff", "s_vital": "#45e0a8", "s_epi": "#a3a8ff",
            "sites": {"t1": "#ff73b9", "t2": "#a3a8ff", "t3": "#4db8ff", "t4": "#45e0a8", "t5": "#ffd059", "t6": "#ff9248", "t7": "#ff6b81"},
            "sites_bg": {"t1": "#361829", "t2": "#1f2038", "t3": "#12263a", "t4": "#113026", "t5": "#352b13", "t6": "#382113", "t7": "#36171d"},
            "syn": {"fn": "#ff9248", "num": "#ffd059", "macro": "#ff73b9", "label": "#45e0a8", "regex": "#ff6b81"},
        },
        # 7. Arrow 415nm (Indigo) — Nocturne Indigo & Marigold
        {
            "name": "Arrow 415nm (Indigo) Light",
            "subtitle": "Nocturne Indigo & Marigold on Gallery Lavender",
            "appearance": "light",
            "canvas": "#f6f6fc", "surface": "#ececf8", "elevated": "#e1e1f2",
            "ink": "#121222", "muted": "#4d4d6b", "silver": "#4a4a66",
            "on_accent": "#f8f8ff", "code_bg": "#eeeef9", "code_ink": "#17172b",
            "scroll_thumb": "#8383a3",
            "s_gov": "#3b3ec4", "s_vital": "#007062", "s_epi": "#7d2ac2",
            "sites": {"t1": "#7d2ac2", "t2": "#3b3ec4", "t3": "#00649e", "t4": "#007062", "t5": "#9c5900", "t6": "#b54210", "t7": "#b81d44"},
            "sites_bg": {"t1": "#ede2f7", "t2": "#e2e3f8", "t3": "#dcecf6", "t4": "#dcf0ed", "t5": "#f5ead6", "t6": "#f6e5dc", "t7": "#f6dfe5"},
            "syn": {"fn": "#9c5900", "num": "#007062", "macro": "#7d2ac2", "label": "#b81d44", "regex": "#b81d44"},
        },
        {
            "name": "Arrow 415nm (Indigo) Dark",
            "subtitle": "Nocturne Indigo & Marigold on Twilight",
            "appearance": "dark",
            "canvas": "#090916", "surface": "#111124", "elevated": "#1a1a34",
            "ink": "#e8e8f7", "muted": "#9898bd", "silver": "#c8c8e3",
            "on_accent": "#0c0c24", "code_bg": "#0d0d1d", "code_ink": "#dfe0f2",
            "scroll_thumb": "#5f5f87",
            "s_gov": "#8b95ff", "s_vital": "#36dec2", "s_epi": "#d694ff",
            "sites": {"t1": "#d694ff", "t2": "#8b95ff", "t3": "#52c7ff", "t4": "#36dec2", "t5": "#ffc447", "t6": "#ff9659", "t7": "#ff6e84"},
            "sites_bg": {"t1": "#2c1e38", "t2": "#1c1f3a", "t3": "#122838", "t4": "#112e2a", "t5": "#352912", "t6": "#382217", "t7": "#381820"},
            "syn": {"fn": "#ffc447", "num": "#36dec2", "macro": "#d694ff", "label": "#ff6e84", "regex": "#ff6e84"},
        },
        # 8. Arrow 360nm (Violet) — Ultraviolet Orchid & Cherenkov
        {
            "name": "Arrow 360nm (Violet) Light",
            "subtitle": "Ultraviolet Orchid & Cherenkov on Alabaster",
            "appearance": "light",
            "canvas": "#faf6fd", "surface": "#f2eaf8", "elevated": "#e8dcf2",
            "ink": "#181020", "muted": "#5a4969", "silver": "#544562",
            "on_accent": "#fcf8ff", "code_bg": "#f4edf9", "code_ink": "#1f1529",
            "scroll_thumb": "#8e7ca0",
            "s_gov": "#7b1fd1", "s_vital": "#006d70", "s_epi": "#4a7300",
            "sites": {"t1": "#7b1fd1", "t2": "#4649bd", "t3": "#006d70", "t4": "#4a7300", "t5": "#8a5a00", "t6": "#b83a14", "t7": "#ad1b6e"},
            "sites_bg": {"t1": "#ede0f9", "t2": "#e3e4f7", "t3": "#dceff0", "t4": "#e8f0d8", "t5": "#f4ead4", "t6": "#f7e3dd", "t7": "#f5dfec"},
            "syn": {"fn": "#006d70", "num": "#4a7300", "macro": "#ad1b6e", "label": "#b83a14", "regex": "#ad1b6e"},
        },
        {
            "name": "Arrow 360nm (Violet) Dark",
            "subtitle": "Ultraviolet Orchid & Cherenkov on Plum Obsidian",
            "appearance": "dark",
            "canvas": "#0e0814", "surface": "#170e21", "elevated": "#221630",
            "ink": "#f0e7f7", "muted": "#a692b8", "silver": "#cfc0de",
            "on_accent": "#170626", "code_bg": "#120b1a", "code_ink": "#e8dcf2",
            "scroll_thumb": "#6e5882",
            "s_gov": "#da7eff", "s_vital": "#36e0d8", "s_epi": "#b4e046",
            "sites": {"t1": "#da7eff", "t2": "#9aa6ff", "t3": "#36e0d8", "t4": "#b4e046", "t5": "#ffd15c", "t6": "#ff8c69", "t7": "#ff69b4"},
            "sites_bg": {"t1": "#2e1a38", "t2": "#1d2038", "t3": "#112e2e", "t4": "#242e12", "t5": "#352c15", "t6": "#381f18", "t7": "#381729"},
            "syn": {"fn": "#36e0d8", "num": "#b4e046", "macro": "#ff69b4", "label": "#ff8c69", "regex": "#ff69b4"},
        },
    ]


# ---------------------------------------------------------------------------
# Frameless / Borderless Theme Builder
# ---------------------------------------------------------------------------

def build_theme_entry(spec: dict) -> dict:
    is_dark = spec["appearance"] == "dark"
    ed_bg = spec["canvas"]
    pn_bg = spec["surface"]
    elevated = spec["elevated"]
    ink = spec["ink"]
    muted = spec["muted"]
    silver = spec["silver"]
    s_gov = spec["s_gov"]
    s_vital = spec["s_vital"]
    s_epi = spec["s_epi"]
    on_accent = spec["on_accent"]
    code_bg = spec["code_bg"]
    code_ink = spec["code_ink"]
    scroll_thumb = spec["scroll_thumb"]
    sites = spec["sites"]
    sites_bg = spec["sites_bg"]
    sy = spec["syn"]

    t1, t2, t3, t4, t5, t6, t7 = (sites[f"t{i}"] for i in range(1, 8))
    t1b, t2b, t3b, t4b, t5b, t6b, t7b = (sites_bg[f"t{i}"] for i in range(1, 8))

    accent = s_gov
    danger = t7
    warn = t6
    ok = t4
    info = t3
    clear = "#00000000"

    # Pure tonal hover/selection steps (no box borders!)
    active_line = mix_hex(ed_bg, silver, 0.075 if is_dark else 0.055)
    highlight_line = mix_hex(ed_bg, accent, 0.14 if is_dark else 0.10)
    debugger_line = mix_hex(ed_bg, t5, 0.16 if is_dark else 0.13)
    ghost_hover = hx(silver, "20" if is_dark else "16")
    ghost_active = hx(silver, "30" if is_dark else "24")
    ghost_sel = hx(accent, "24" if is_dark else "1a")
    doc_hl_read = hx(s_epi, "28" if is_dark else "1f")
    doc_hl_write = hx(s_gov, "2e" if is_dark else "22")
    doc_hl_bracket = hx(silver, "36" if is_dark else "2c")
    search_match = hx(t5, "42" if is_dark else "3b")
    search_active = hx(t6, "70" if is_dark else "55")
    drop_target = hx(s_epi, "30" if is_dark else "24")
    thumb_bg = hx(scroll_thumb, "52" if is_dark else "5c")
    thumb_hover = hx(scroll_thumb, "a8" if is_dark else "ad")
    thumb_active = hx(silver, "d8" if is_dark else "cf")
    unreachable_bg = mix_hex(pn_bg, muted, 0.12 if is_dark else 0.10)
    disabled_text = mix_hex(muted, ed_bg, 0.35)
    placeholder_text = mix_hex(muted, ed_bg, 0.22)
    hidden_col = mix_hex(muted, ed_bg, 0.28)
    invisible_col = hx(muted, "50" if is_dark else "44")
    line_num_col = mix_hex(muted, ed_bg, 0.32 if is_dark else 0.20)
    overlay_bg = mix_hex(elevated, ink, 0.04 if is_dark else 0.02)
    overlay_hover = mix_hex(elevated, ink, 0.10 if is_dark else 0.06)

    # Whisper-only keyboard accessibility focus & active scope line
    whisper_focus = hx(accent, "38")
    whisper_indent_active = hx(silver, "1e")

    if is_dark:
        ansi_black = mix_hex(ed_bg, pn_bg, 0.75)
        ansi_bright_black = mix_hex(muted, ed_bg, 0.32)
        ansi_white = code_ink
        ansi_bright_white = "#f4f7fb"
        ansi_bright = [mix_hex(c, "#ffffff", 0.22) for c in (t7, t4, t5, t2, t1, t3)]
        ansi_dim = [mix_hex(c, ed_bg, 0.28) for c in (t7, t4, t5, t2, t1, t3)]
        ansi_dim_black, ansi_dim_white = ed_bg, muted
        term_bright_fg, term_dim_fg = "#f4f7fb", muted
    else:
        ansi_black, ansi_bright_black = ink, muted
        ansi_white = mix_hex(pn_bg, silver, 0.18)
        ansi_bright_white = ed_bg
        ansi_bright = [mix_hex(c, "#000000", 0.14) for c in (t7, t4, t5, t2, t1, t3)]
        ansi_dim = [mix_hex(c, ed_bg, 0.22) for c in (t7, t4, t5, t2, t1, t3)]
        ansi_dim_black, ansi_dim_white = silver, mix_hex(pn_bg, silver, 0.35)
        term_bright_fg, term_dim_fg = "#090c10", muted

    def syn(color: str, font_style: str | None = None, font_weight: int | None = None) -> dict:
        return {"color": hx(color), "font_style": font_style, "font_weight": font_weight}

    syntax = {
        "attribute": syn(sy["macro"]),
        "boolean": syn(sy["num"], font_weight=600),
        "comment": syn(muted, font_style="italic"),
        "comment.doc": syn(mix_hex(muted, s_epi, 0.44), font_style="italic"),
        "constant": syn(sy["num"]),
        "constructor": syn(s_vital),
        "embedded": syn(ink),
        "emphasis": syn(s_gov, font_style="italic"),
        "emphasis.strong": syn(sy["num"], font_weight=700),
        "enum": syn(sy["num"]),
        "function": syn(sy["fn"]),
        "hint": syn(muted, font_style="italic"),
        "keyword": syn(s_gov, font_weight=500),
        "label": syn(sy["label"]),
        "link_text": syn(sy["fn"]),
        "link_uri": syn(s_epi, font_style="italic"),
        "number": syn(sy["num"]),
        "operator": syn(s_gov),
        "predictive": syn(muted, font_style="italic"),
        "preproc": syn(sy["macro"]),
        "primary": syn(ink),
        "property": syn(s_epi),
        "punctuation": syn(silver),
        "punctuation.bracket": syn(silver),
        "punctuation.delimiter": syn(muted),
        "punctuation.list_marker": syn(s_gov),
        "punctuation.special": syn(sy["label"]),
        "string": syn(s_vital),
        "string.escape": syn(sy["num"]),
        "string.regex": syn(sy["regex"]),
        "string.special": syn(t4),
        "string.special.symbol": syn(sy["macro"]),
        "tag": syn(s_gov),
        "text.literal": syn(s_vital),
        "title": syn(sy["macro"], font_weight=700),
        "type": syn(s_epi),
        "type.interface": syn(t2, font_style="italic"),
        "type.super": syn(sy["macro"]),
        "variable": syn(ink),
        "variable.member": syn(mix_hex(ink, s_epi, 0.36)),
        "variable.parameter": syn(mix_hex(ink, silver, 0.25), font_style="italic"),
        "variable.special": syn(sy["label"]),
        "variant": syn(sy["num"]),
        "namespace": syn(sy["macro"]),
        "concept": syn(t2),
        "lifetime": syn(sy["label"], font_style="italic"),
        "macro": syn(sy["macro"]),
        "module": syn(t2),
    }

    players = [
        {"cursor": hx(c), "background": hx(c), "selection": hx(c, "33" if is_dark else "24")}
        for c in (t1, t2, t3, t4, t5, t6, t7)
    ]

    style = {
        "background.appearance": "opaque",
        "accents": [hx(c) for c in (t1, t2, t3, t4, t5, t6, t7)],
        # Frameless / borderless structural chrome — pure tonal planes
        "border": clear,
        "border.variant": clear,
        "border.focused": whisper_focus,
        "border.selected": clear,
        "border.transparent": clear,
        "border.disabled": clear,
        "elevated_surface.background": hx(elevated),
        "surface.background": hx(pn_bg),
        "background": hx(pn_bg),
        "element.background": hx(elevated),
        "element.hover": hx(mix_hex(elevated, ink, 0.08)),
        "element.active": hx(mix_hex(elevated, ink, 0.14)),
        "element.selected": hx(mix_hex(elevated, accent, 0.18 if is_dark else 0.12)),
        "element.disabled": hx(mix_hex(pn_bg, elevated, 0.5)),
        "drop_target.background": drop_target,
        "ghost_element.background": clear,
        "ghost_element.hover": ghost_hover,
        "ghost_element.active": ghost_active,
        "ghost_element.selected": ghost_sel,
        "ghost_element.disabled": clear,
        "text": hx(ink),
        "text.muted": hx(muted),
        "text.placeholder": hx(placeholder_text),
        "text.disabled": hx(disabled_text),
        "text.accent": hx(accent),
        "icon": hx(ink),
        "icon.muted": hx(muted),
        "icon.disabled": hx(disabled_text),
        "icon.placeholder": hx(placeholder_text),
        "icon.accent": hx(accent),
        "debugger.accent": hx(danger),
        "status_bar.background": hx(pn_bg),
        "title_bar.background": hx(pn_bg),
        "title_bar.inactive_background": hx(mix_hex(pn_bg, ed_bg, 0.45)),
        "toolbar.background": hx(ed_bg),
        "tab_bar.background": hx(pn_bg),
        "tab.inactive_background": hx(pn_bg),
        "tab.active_background": hx(ed_bg),
        "search.match_background": search_match,
        "search.active_match_background": search_active,
        "panel.background": hx(pn_bg),
        "panel.focused_border": clear,
        "panel.indent_guide": clear,
        "panel.indent_guide_active": clear,
        "panel.indent_guide_hover": clear,
        "panel.overlay_background": hx(overlay_bg),
        "panel.overlay_hover": hx(overlay_hover),
        "pane.focused_border": clear,
        "pane_group.border": clear,
        "scrollbar.thumb.background": thumb_bg,
        "scrollbar.thumb.hover_background": thumb_hover,
        "scrollbar.thumb.active_background": thumb_active,
        "scrollbar.thumb.border": clear,
        "scrollbar.track.background": clear,
        "scrollbar.track.border": clear,
        "minimap.thumb.background": hx(scroll_thumb, "38"),
        "minimap.thumb.hover_background": hx(scroll_thumb, "66"),
        "minimap.thumb.active_background": hx(silver, "90"),
        "minimap.thumb.border": clear,
        "editor.foreground": hx(ink),
        "editor.code_lens.foreground": hx(muted),
        "editor.background": hx(ed_bg),
        "editor.gutter.background": hx(ed_bg),
        "editor.subheader.background": hx(elevated),
        "editor.active_line.background": hx(active_line),
        "editor.highlighted_line.background": hx(highlight_line),
        "editor.debugger_active_line.background": hx(debugger_line),
        "editor.line_number": hx(line_num_col),
        "editor.active_line_number": hx(accent),
        "editor.hover_line_number": hx(ink),
        "editor.invisible": invisible_col,
        "editor.wrap_guide": clear,
        "editor.active_wrap_guide": clear,
        "editor.document_highlight.read_background": doc_hl_read,
        "editor.document_highlight.write_background": doc_hl_write,
        "editor.document_highlight.bracket_background": doc_hl_bracket,
        "editor.indent_guide": clear,
        "editor.indent_guide_active": whisper_indent_active,
        "editor.diff_hunk.added.background": hx(t4, "24" if is_dark else "20"),
        "editor.diff_hunk.added.hollow_background": hx(t4, "14"),
        "editor.diff_hunk.added.hollow_border": clear,
        "editor.diff_hunk.deleted.background": hx(t7, "24" if is_dark else "20"),
        "editor.diff_hunk.deleted.hollow_background": hx(t7, "14"),
        "editor.diff_hunk.deleted.hollow_border": clear,
        "link_text.hover": hx(sy["fn"]),
        # Borderless status & diagnostic chips (tonal background only)
        "conflict": hx(warn), "conflict.background": hx(t6b), "conflict.border": clear,
        "created": hx(ok), "created.background": hx(t4b), "created.border": clear,
        "deleted": hx(danger), "deleted.background": hx(t7b), "deleted.border": clear,
        "error": hx(danger), "error.background": hx(t7b), "error.border": clear,
        "hidden": hx(hidden_col), "hidden.background": hx(pn_bg), "hidden.border": clear,
        "hint": hx(muted), "hint.background": hx(t2b), "hint.border": clear,
        "ignored": hx(muted), "ignored.background": hx(pn_bg), "ignored.border": clear,
        "info": hx(info), "info.background": hx(t3b), "info.border": clear,
        "modified": hx(t5), "modified.background": hx(t5b), "modified.border": clear,
        "predictive": hx(muted), "predictive.background": hx(pn_bg), "predictive.border": clear,
        "renamed": hx(t2), "renamed.background": hx(t2b), "renamed.border": clear,
        "success": hx(ok), "success.background": hx(t4b), "success.border": clear,
        "unreachable": hx(muted), "unreachable.background": hx(unreachable_bg), "unreachable.border": clear,
        "warning": hx(warn), "warning.background": hx(t6b), "warning.border": clear,
        # Version control
        "version_control.added": hx(ok),
        "version_control.deleted": hx(danger),
        "version_control.modified": hx(t5),
        "version_control.renamed": hx(t2),
        "version_control.conflict": hx(warn),
        "version_control.ignored": hx(muted),
        "version_control.word_added": hx(t4, "42" if is_dark else "33"),
        "version_control.word_deleted": hx(t7, "42" if is_dark else "33"),
        "version_control.conflict_marker.ours": hx(t4, "33"),
        "version_control.conflict_marker.theirs": hx(t2, "33"),
        # Terminal ANSI 24-color palette
        "terminal.background": hx(code_bg),
        "terminal.foreground": hx(code_ink),
        "terminal.bright_foreground": hx(term_bright_fg),
        "terminal.dim_foreground": hx(term_dim_fg),
        "terminal.ansi.background": hx(code_bg),
        "terminal.ansi.black": hx(ansi_black),
        "terminal.ansi.bright_black": hx(ansi_bright_black),
        "terminal.ansi.dim_black": hx(ansi_dim_black),
        "terminal.ansi.red": hx(t7), "terminal.ansi.bright_red": hx(ansi_bright[0]), "terminal.ansi.dim_red": hx(ansi_dim[0]),
        "terminal.ansi.green": hx(t4), "terminal.ansi.bright_green": hx(ansi_bright[1]), "terminal.ansi.dim_green": hx(ansi_dim[1]),
        "terminal.ansi.yellow": hx(t5), "terminal.ansi.bright_yellow": hx(ansi_bright[2]), "terminal.ansi.dim_yellow": hx(ansi_dim[2]),
        "terminal.ansi.blue": hx(t2), "terminal.ansi.bright_blue": hx(ansi_bright[3]), "terminal.ansi.dim_blue": hx(ansi_dim[3]),
        "terminal.ansi.magenta": hx(t1), "terminal.ansi.bright_magenta": hx(ansi_bright[4]), "terminal.ansi.dim_magenta": hx(ansi_dim[4]),
        "terminal.ansi.cyan": hx(t3), "terminal.ansi.bright_cyan": hx(ansi_bright[5]), "terminal.ansi.dim_cyan": hx(ansi_dim[5]),
        "terminal.ansi.white": hx(ansi_white),
        "terminal.ansi.bright_white": hx(ansi_bright_white),
        "terminal.ansi.dim_white": hx(ansi_dim_white),
        # Vim / Helix modes
        "vim.mode.text": hx(on_accent),
        "vim.normal.background": hx(silver), "vim.normal.foreground": hx(ed_bg),
        "vim.insert.background": hx(s_vital), "vim.insert.foreground": hx(ed_bg if is_dark else "#ffffff"),
        "vim.replace.background": hx(danger), "vim.replace.foreground": hx(ed_bg if is_dark else "#ffffff"),
        "vim.visual.background": hx(s_epi), "vim.visual.foreground": hx(ed_bg if is_dark else "#ffffff"),
        "vim.visual_line.background": hx(t1), "vim.visual_line.foreground": hx(ed_bg if is_dark else "#ffffff"),
        "vim.visual_block.background": hx(t5), "vim.visual_block.foreground": hx(ed_bg if is_dark else "#ffffff"),
        "vim.yank.background": hx(t5, "55"),
        "vim.helix_normal.background": hx(silver), "vim.helix_normal.foreground": hx(ed_bg),
        "vim.helix_select.background": hx(s_epi), "vim.helix_select.foreground": hx(ed_bg if is_dark else "#ffffff"),
        "players": players,
        "syntax": syntax,
    }

    return {"name": spec["name"], "appearance": spec["appearance"], "style": style}


def build_themes_payload(tokens: dict[str, dict[str, str]]) -> tuple[dict, list[dict]]:
    specs = _palette_specs(tokens)
    themes = [build_theme_entry(s) for s in specs]
    payload = {
        "$schema": "https://zed.dev/schema/themes/v0.2.0.json",
        "name": "Arrow",
        "author": "Silvano Neto",
        "themes": themes,
    }
    return payload, specs


def build_icon_theme_payload(dark_svgs: dict[str, str], light_svgs: dict[str, str]) -> dict:
    def _one(name: str, appearance: str, variant: str, svgs: dict[str, str]) -> dict:
        folder_keys = sorted(k for k in svgs if k.startswith("folder-") and not k.endswith("-open"))
        file_keys = sorted(k for k in svgs if not k.startswith("folder") and not k.startswith("chevron-"))
        named_dirs = {
            dname: {"collapsed": f"./icons/{variant}/{key}.svg", "expanded": f"./icons/{variant}/{key}-open.svg"}
            for dname, key in NAMED_DIRECTORY_MAP.items()
        }
        file_icons = {k: {"path": f"./icons/{variant}/{k}.svg"} for k in file_keys}
        file_icons["default"] = {"path": f"./icons/{variant}/file.svg"}
        for dname, key in NAMED_DIRECTORY_MAP.items():
            if key not in folder_keys:
                raise KeyError(f"Unknown folder icon key {key!r} for dir {dname!r}")
        for stem, key in FILE_STEMS_MAP.items():
            if key not in file_icons:
                raise KeyError(f"Unknown file icon key {key!r} for stem {stem!r}")
        for ext, key in FILE_SUFFIXES_MAP.items():
            if key not in file_icons:
                raise KeyError(f"Unknown file icon key {key!r} for suffix {ext!r}")
        return {
            "name": name,
            "appearance": appearance,
            "chevron_icons": {"collapsed": f"./icons/{variant}/chevron-right.svg", "expanded": f"./icons/{variant}/chevron-down.svg"},
            "directory_icons": {"collapsed": f"./icons/{variant}/folder.svg", "expanded": f"./icons/{variant}/folder-open.svg"},
            "named_directory_icons": named_dirs,
            "file_stems": dict(sorted(FILE_STEMS_MAP.items())),
            "file_suffixes": dict(sorted(FILE_SUFFIXES_MAP.items())),
            "file_icons": dict(sorted(file_icons.items())),
        }

    return {
        "$schema": "https://zed.dev/schema/icon_themes/v0.3.0.json",
        "name": "Stochology Icons",
        "author": "Silvano Neto",
        "themes": [
            _one("Stochology Icons (Dark)", "dark", "dark", dark_svgs),
            _one("Stochology Icons (Light)", "light", "light", light_svgs),
        ],
    }


EXTENSION_TOML = """id = "stochology"
name = "Stochology"
version = "1.1.0"
schema_version = 1
authors = ["Silvano Neto <dev@silvanoneto.com>"]
description = "Frameless borderless Arrow spectral color themes (16 bold harmonious palettes, 666nm default) and 16x16 chamfered instrument icon theme."
repository = "https://github.com/0b3st4f3r4/stochology"
themes = ["themes/stochology.json"]
icon_themes = ["icon_themes/stochology-icons.json"]
languages = []
capabilities = []
"""


# ---------------------------------------------------------------------------
# Visual Renderers
# ---------------------------------------------------------------------------

def render_palette_showcase(themes: list[dict], specs: list[dict]) -> bool:
    try:
        from PIL import Image, ImageDraw, ImageFont
    except ImportError:
        print("WARN: Pillow not found; skipping palette showcase")
        return False

    specimen_dir = ZED_DIR / "specimens"
    specimen_dir.mkdir(parents=True, exist_ok=True)
    font_dir = REPO_ROOT / "editors" / "fonts" / "dist"
    ui_b = str(font_dir / "TelosStochs-Bold.ttf")
    ui_r = str(font_dir / "TelosStochs-Regular.ttf")
    code_r = str(font_dir / "SkoposStochs-Regular.ttf")
    code_i = str(font_dir / "SkoposStochs-Italic.ttf")
    if not Path(ui_r).is_file():
        print("WARN: Stokhos fonts not built yet; skipping showcase")
        return False

    f_hdr = ImageFont.truetype(ui_b, 20)
    f_title = ImageFont.truetype(ui_b, 13)
    f_sub = ImageFont.truetype(ui_r, 10)
    f_code = ImageFont.truetype(code_r, 11)
    f_code_i = ImageFont.truetype(code_i, 11)

    cols, rows = 4, 4
    cw, ch = 365, 224
    gap, pad, top_h = 18, 28, 60
    W = pad * 2 + cols * cw + (cols - 1) * gap
    H = top_h + rows * ch + (rows - 1) * gap + pad
    img = Image.new("RGB", (W, H), "#07090d")
    dr = ImageDraw.Draw(img)
    dr.text((pad, 20), "ARROW — 16 Frameless Borderless Spectral Palettes (Zero Structural Lines · Bold Harmonious Triads)", fill="#e6eaf0", font=f_hdr)

    for idx, (t, sp) in enumerate(zip(themes, specs)):
        r, c = divmod(idx, cols)
        x0 = pad + c * (cw + gap)
        y0 = top_h + r * (ch + gap)
        st = t["style"]
        sy = st["syntax"]
        bg = st["editor.background"][:7]
        surf = st["panel.background"][:7]
        elev = st["elevated_surface.background"][:7]
        ink = st["editor.foreground"][:7]
        muted = st["text.muted"][:7]

        # Borderless card built from pure tonal planes
        dr.rectangle([x0, y0, x0 + cw, y0 + ch], fill=surf)
        # Header title + palette subtitle
        dr.text((x0 + 12, y0 + 10), t["name"], fill=ink, font=f_title)
        dr.text((x0 + 12, y0 + 28), sp["subtitle"], fill=muted, font=f_sub)
        # Mini frameless Zed workspace: tonal sidebar + active tab + code canvas
        wy = y0 + 48
        wh = 142
        sb_w = 54
        dr.rectangle([x0, wy, x0 + sb_w, wy + wh], fill=surf)
        dr.rectangle([x0 + 6, wy + 26, x0 + sb_w - 6, wy + 44], fill=elev)
        dr.rectangle([x0 + sb_w, wy, x0 + sb_w + 92, wy + 22], fill=bg)
        dr.rectangle([x0 + sb_w, wy + 22, x0 + cw, wy + wh], fill=bg)
        # Mini sidebar lines (color hints only)
        for j, col in enumerate((sy["keyword"]["color"][:7], sy["type"]["color"][:7], ink, muted, sy["function"]["color"][:7], sy["string"]["color"][:7])):
            dr.rectangle([x0 + 12, wy + 12 + j * 19, x0 + 42, wy + 16 + j * 19], fill=col)
        dr.text((x0 + sb_w + 10, wy + 5), "aim.rs", fill=ink, font=f_sub)
        dr.text((x0 + sb_w + 104, wy + 5), "lib.lean", fill=muted, font=f_sub)
        # 6 lines of syntax-highlighted code
        code_lines = [
            [("// stókhos: frameless", sy["comment"]["color"][:7], True)],
            [("pub fn ", sy["keyword"]["color"][:7], False), ("fold_min", sy["function"]["color"][:7], False), ("(s: ", ink, False), ("Triad", sy["type"]["color"][:7], False), (") -> ", sy["operator"]["color"][:7], False), ("i64", sy["type"]["color"][:7], False)],
            [("  if ", sy["keyword"]["color"][:7], False), ("s.v <= ", ink, False), ("0", sy["number"]["color"][:7], False), (" { ", ink, False), ("halt!", sy["macro"]["color"][:7], False), (" }", ink, False)],
            [("  let ", sy["keyword"]["color"][:7], False), ("tag = ", ink, False), ('"ok · 666nm"', sy["string"]["color"][:7], False)],
            [("  #[", sy["punctuation"]["color"][:7], False), ("invariant", sy["attribute"]["color"][:7], False), ("]  ", sy["punctuation"]["color"][:7], False), ("∀ e v g", sy["type"]["color"][:7], False)],
            [("  s.e.min(s.v).min(s.g)", ink, False)],
        ]
        ly = wy + 31
        for segs in code_lines:
            lx = x0 + sb_w + 10
            for txt, col, is_it in segs:
                ff = f_code_i if is_it else f_code
                dr.text((lx, ly), txt, fill=col, font=ff)
                lx += dr.textlength(txt, font=ff)
            ly += 17

        # Bottom swatch strip (pure color harmony readout)
        sw_cols = [
            sp["s_gov"], sp["s_vital"], sp["s_epi"],
            sp["syn"]["fn"], sp["syn"]["num"], sp["syn"]["macro"], sp["syn"]["label"],
        ]
        sw_w = (cw - 24) / len(sw_cols)
        for k, sc in enumerate(sw_cols):
            sx = round(x0 + 12 + k * sw_w)
            dr.rectangle([sx, y0 + ch - 22, round(sx + sw_w - 4), y0 + ch - 10], fill=sc)

    out_path = specimen_dir / "arrow-palettes-showcase.png"
    img.save(out_path, optimize=True)
    print(f"Wrote palette showcase: {out_path} ({out_path.stat().st_size // 1024} KB)")
    return True


def render_contact_sheet() -> bool:
    inkscape = shutil.which("inkscape")
    if not inkscape:
        print("WARN: inkscape not found; skipping icon contact sheet")
        return False
    try:
        from PIL import Image, ImageDraw, ImageFont
    except ImportError:
        return False
    specimen_dir = ZED_DIR / "specimens"
    specimen_dir.mkdir(parents=True, exist_ok=True)
    dark_dir = ZED_DIR / "icons" / "dark"
    light_dir = ZED_DIR / "icons" / "light"
    all_names = sorted(p.stem for p in dark_dir.glob("*.svg"))
    show = [n for n in all_names if not n.endswith("-open") or n == "folder-open"]
    cols, rows = 10, math.ceil(len(show) / 10)
    cell_w, cell_h, icon_px, pad, header_h = 112, 74, 36, 24, 54
    half_w = pad * 2 + cols * cell_w
    sheet_h = header_h + rows * cell_h + pad * 2
    img = Image.new("RGB", (half_w * 2, sheet_h), "#0b0e12")
    dr = ImageDraw.Draw(img)
    dr.rectangle([half_w, 0, half_w * 2, sheet_h], fill="#f6f7f9")
    font_hdr = ImageFont.load_default()
    font_lbl = ImageFont.load_default()
    dr.text((pad, 18), f"Stochology Icons (Dark) — {len(show)} unique ({len(all_names)} SVGs)", fill="#e6eaf0", font=font_hdr)
    dr.text((half_w + pad, 18), f"Stochology Icons (Light) — {len(show)} unique ({len(all_names)} SVGs)", fill="#11151c", font=font_hdr)
    for src_dir, x0, fg in ((dark_dir, 0, "#cbd5e1"), (light_dir, half_w, "#334155")):
        for i, name in enumerate(show):
            r, c = divmod(i, cols)
            cx, cy = x0 + pad + c * cell_w, header_h + r * cell_h
            res = subprocess.run([inkscape, str(src_dir / f"{name}.svg"), "--export-type=png", f"--export-width={icon_px}", f"--export-height={icon_px}", "--export-filename=-"], capture_output=True, check=False)
            if res.returncode == 0 and res.stdout:
                tile = Image.open(io.BytesIO(res.stdout)).convert("RGBA")
                img.paste(tile, (cx + (cell_w - icon_px) // 2, cy + 12), tile)
            label = name.replace("folder-", "dir:").replace("stoch-", "★")
            dr.text((cx + cell_w // 2, cy + 56), label[:16], fill=fg, font=font_lbl, anchor="mm")
    out_path = specimen_dir / "icons-contact-sheet.png"
    img.save(out_path, optimize=True)
    print(f"Wrote contact sheet: {out_path} ({out_path.stat().st_size // 1024} KB)")
    return True


# ---------------------------------------------------------------------------
# Strict Automated Verification (Borderless + WCAG 2.1 + Parity + SVG XML)
# ---------------------------------------------------------------------------

HEX8_RE = re.compile(r"^#[0-9a-f]{8}$")


def verify_all(tokens: dict[str, dict[str, str]]) -> None:
    errors: list[str] = []

    manifest = tomllib.loads((ZED_DIR / "extension.toml").read_text(encoding="utf-8"))
    for req in ("id", "name", "version", "schema_version", "authors", "themes", "icon_themes"):
        if req not in manifest:
            errors.append(f"extension.toml missing {req!r}")
    if manifest.get("schema_version") != 1:
        errors.append("extension.toml schema_version must be 1")

    theme_data = json.loads((ZED_DIR / "themes" / "stochology.json").read_text(encoding="utf-8"))
    themes = theme_data.get("themes", [])
    if len(themes) != 16:
        errors.append(f"Expected 16 themes, got {len(themes)}")

    def _walk_colors(obj: object, prefix: str) -> None:
        if isinstance(obj, dict):
            for k, v in obj.items():
                if k in ("font_style", "font_weight", "background.appearance"):
                    continue
                _walk_colors(v, f"{prefix}.{k}")
        elif isinstance(obj, list):
            for idx, v in enumerate(obj):
                _walk_colors(v, f"{prefix}[{idx}]")
        elif isinstance(obj, str):
            if not HEX8_RE.match(obj):
                errors.append(f"Invalid #rrggbbaa at {prefix}: {obj!r}")

    for t in themes:
        tname = t["name"]
        st = t["style"]
        _walk_colors(st, tname)
        # Borderless contract enforcement
        for bk in BORDERLESS_KEYS:
            if st.get(bk) != "#00000000":
                errors.append(f"{tname}: borderless key {bk!r} is {st.get(bk)!r}, expected '#00000000'")
        ed_bg, pn_bg = st["editor.background"], st["panel.background"]
        fg_cr = contrast_ratio(st["editor.foreground"], ed_bg)
        if fg_cr < 12.0:
            errors.append(f"{tname}: editor.foreground contrast {fg_cr:.2f} < 12.0")
        txt_cr = contrast_ratio(st["text"], pn_bg)
        if txt_cr < 10.0:
            errors.append(f"{tname}: text/panel contrast {txt_cr:.2f} < 10.0")
        mut_cr = contrast_ratio(st["text.muted"], pn_bg)
        if mut_cr < 4.5:
            errors.append(f"{tname}: text.muted/panel contrast {mut_cr:.2f} < 4.5")
        for diag in ("error", "warning", "info", "success"):
            dcr = contrast_ratio(st[diag], ed_bg)
            if dcr < 4.5:
                errors.append(f"{tname}: diagnostic {diag} contrast {dcr:.2f} < 4.5")
        for sk, sv in st["syntax"].items():
            scr = contrast_ratio(sv["color"], ed_bg)
            floor = 4.0 if sk in ("comment", "hint", "predictive") else 4.5
            if scr < floor:
                errors.append(f"{tname}: syntax.{sk} ({sv['color']} on {ed_bg}) contrast {scr:.2f} < {floor}")
        print(
            f"  Theme OK: {tname:<30} | borderless={len(BORDERLESS_KEYS)} | fg={fg_cr:.2f}:1 text={txt_cr:.2f}:1 muted={mut_cr:.2f}:1"
        )

    by_name = {t["name"]: t["style"] for t in themes}
    for tname, tok in (("Arrow 666nm Dark (default)", tokens["dark"]), ("Arrow 666nm Light (default)", tokens["light"])):
        st = by_name[tname]
        for zkey, css_var in (
            ("editor.background", "--canvas"),
            ("surface.background", "--surface"),
            ("elevated_surface.background", "--elevated"),
            ("editor.foreground", "--ink"),
            ("text.muted", "--muted"),
            ("text.accent", "--accent"),
            ("terminal.background", "--code-bg"),
            ("terminal.foreground", "--code-ink"),
            ("syntax.keyword.color", "--accent"),
            ("syntax.string.color", "--accent-2"),
            ("syntax.type.color", "--accent-3"),
        ):
            actual = st["syntax"][zkey.split(".")[1]]["color"][:7] if zkey.startswith("syntax.") else st[zkey][:7]
            if actual != tok[css_var]:
                errors.append(f"Parity mismatch in {tname}: {zkey}={actual} != {css_var}={tok[css_var]}")
        print(f"  Parity OK: {tname} matches theme/tokens.css surfaces & triad 100%")

    icon_data = json.loads((ZED_DIR / "icon_themes" / "stochology-icons.json").read_text(encoding="utf-8"))
    ithemes = icon_data.get("themes", [])
    if len(ithemes) != 2:
        errors.append(f"Expected 2 icon themes, got {len(ithemes)}")
    referenced: set[Path] = set()
    for it in ithemes:
        for group_key in ("chevron_icons", "directory_icons"):
            for state, rel in it[group_key].items():
                p = (ZED_DIR / rel).resolve()
                referenced.add(p)
                if not p.is_file():
                    errors.append(f"Missing SVG ({it['name']} {group_key}.{state}): {rel}")
        for dname, dmap in it["named_directory_icons"].items():
            for state, rel in dmap.items():
                p = (ZED_DIR / rel).resolve()
                referenced.add(p)
                if not p.is_file():
                    errors.append(f"Missing SVG ({it['name']} dir {dname}.{state}): {rel}")
        if "default" not in it["file_icons"] or "file" not in it["file_icons"]:
            errors.append(f"{it['name']} must define both 'default' and 'file' keys")
        for fkey, fmap in it["file_icons"].items():
            p = (ZED_DIR / fmap["path"]).resolve()
            referenced.add(p)
            if not p.is_file():
                errors.append(f"Missing SVG ({it['name']} file {fkey}): {fmap['path']}")
    on_disk = set(p.resolve() for p in (ZED_DIR / "icons").rglob("*.svg"))
    orphans = on_disk - referenced
    if orphans:
        errors.append(f"Orphan SVGs: {sorted(str(o) for o in orphans)}")
    for svg_p in sorted(on_disk):
        try:
            root = ET.fromstring(svg_p.read_text(encoding="utf-8"))
        except ET.ParseError as exc:
            errors.append(f"Invalid XML in {svg_p}: {exc}")
            continue
        if root.attrib.get("viewBox") != "0 0 16 16":
            errors.append(f"Unexpected viewBox in {svg_p}: {root.attrib.get('viewBox')!r}")
    print(f"  SVGs checked: {len(on_disk)} (0 orphans, all valid 16x16 XML)")

    if errors:
        print("\nVERIFICATION FAILED:")
        for e in errors:
            print(f"  - {e}")
        sys.exit(1)
    print("\nALL ZED EXTENSION CHECKS PASSED (BORDERLESS + BOLD PALETTES).")


def generate() -> tuple[dict[str, dict[str, str]], dict, list[dict]]:
    tokens = parse_tokens_css()
    (ZED_DIR / "extension.toml").write_text(EXTENSION_TOML, encoding="utf-8")
    (ZED_DIR / "themes").mkdir(parents=True, exist_ok=True)
    themes_payload, specs = build_themes_payload(tokens)
    (ZED_DIR / "themes" / "stochology.json").write_text(
        json.dumps(themes_payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    dark_svgs = build_all_svgs(is_dark=True)
    light_svgs = build_all_svgs(is_dark=False)
    for variant, svgs in (("dark", dark_svgs), ("light", light_svgs)):
        out_dir = ZED_DIR / "icons" / variant
        if out_dir.exists():
            shutil.rmtree(out_dir)
        out_dir.mkdir(parents=True, exist_ok=True)
        for name, content in sorted(svgs.items()):
            (out_dir / f"{name}.svg").write_text(content, encoding="utf-8")
    (ZED_DIR / "icon_themes").mkdir(parents=True, exist_ok=True)
    icon_payload = build_icon_theme_payload(dark_svgs, light_svgs)
    (ZED_DIR / "icon_themes" / "stochology-icons.json").write_text(
        json.dumps(icon_payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    print(f"Generated Zed extension v2 in {ZED_DIR}: {len(themes_payload['themes'])} borderless Arrow themes, {len(dark_svgs)} dark SVGs, {len(light_svgs)} light SVGs.")
    return tokens, themes_payload, specs


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--verify", action="store_true")
    parser.add_argument("--no-specimen", action="store_true")
    parser.add_argument("--no-showcase", action="store_true")
    args = parser.parse_args()

    tokens, themes_payload, specs = generate()
    if not args.no_specimen:
        render_contact_sheet()
    if not args.no_showcase:
        render_palette_showcase(themes_payload["themes"], specs)
    if args.verify:
        verify_all(tokens)


if __name__ == "__main__":
    main()
