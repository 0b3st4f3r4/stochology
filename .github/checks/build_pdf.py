#!/usr/bin/env python3
"""Deterministic PDF edition exporter and validator for the Stochology manuscript.

Reads the built mdBook HTML pages (default `book/`), `book-src/SUMMARY.md`,
`CITATION.cff`, `book.toml`, and `book-src/figures/*.svg`, compiles LaTeX math
spans into Presentation MathML, extracts `<main>` fragments into a single
collision-free HTML5 print document with a vector cover and clickable TOC,
renders the PDF via headless Chromium/Chrome, and validates structure and page count.

Usage:
    python3 .github/checks/build_pdf.py [BUILD_DIR] [OUTPUT_PDF]
"""

from __future__ import annotations

import argparse
import copy
import datetime
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unicodedata
import urllib.parse
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from html.parser import HTMLParser
from pathlib import Path

_CHECKS_DIR = os.path.dirname(os.path.abspath(__file__))
if _CHECKS_DIR not in sys.path:
    sys.path.insert(0, _CHECKS_DIR)

from _pdf_binary import (
    INK_GRAIN_DPI,
    INK_GRAIN_TILE_PATH,
    _apply_ink_economy_grain,
    _apply_margin_rulers,
    _compact_pdf_lossless,
    _load_pdf_catalog_and_pages,
    _parse_pdf_xref,
    _read_pdf_obj,
    _resolve_page_mediabox,
    _run_chromium_print,
    extract_pdf_dest_pages,
    find_chromium_binary,
    validate_pdf,
)
from _pdf_covers import (
    BOOK_SRC,
    COVER_TRAPEZOID_GRAIN_PATH,
    DEFAULT_CHROME_EN,
    PART_ART_PLATES,
    PART_STYLES,
    PLATES_DIR,
    ROMAN_TO_STRATUM,
    ROOT,
    SITE_STYLES,
    STRATUM_STYLES,
    TocEntry,
    TocPart,
    TocSubgroup,
    _build_header_strip_node,
    _cfg_str,
    _entry_toc_code,
    _font_stacks,
    _is_tight_script,
    _strip_entry_prefix,
    _strip_part_prefix,
    _truncate_words,
    build_art_plate_html,
    build_back_cover_svg,
    build_cover_font_head,
    build_cover_svg,
    build_epigraph_html,
    build_part_divider_html,
    build_presentation_html,
    build_title_page_html,
)
from _pdf_tex import (
    HTML_VOID_TAGS,
    TEX_SYMBOLS,
    Node,
    TexParser,
    clean_heading_tex,
    compile_math_in_text,
    render_node,
    xml_escape_attr,
    xml_escape_text,
)

__all__ = [
    "BOOK_SRC",
    "COVER_TRAPEZOID_GRAIN_PATH",
    "DEFAULT_CHROME_EN",
    "HTML_VOID_TAGS",
    "INK_GRAIN_DPI",
    "INK_GRAIN_TILE_PATH",
    "PART_ART_PLATES",
    "PART_STYLES",
    "PDF_CSS",
    "PLATES_DIR",
    "ROMAN_TO_STRATUM",
    "ROOT",
    "SITE_STYLES",
    "STRATUM_STYLES",
    "TEX_SYMBOLS",
    "ChapterMeta",
    "MainHTMLParser",
    "Node",
    "TexParser",
    "TocEntry",
    "TocPart",
    "TocSubgroup",
    "_apply_ink_economy_grain",
    "_apply_margin_rulers",
    "_compact_pdf_lossless",
    "_parse_pdf_xref",
    "_read_pdf_obj",
    "_resolve_page_mediabox",
    "_run_chromium_print",
    "build_art_plate_html",
    "build_back_cover_svg",
    "build_cover_font_head",
    "build_cover_svg",
    "build_dynamic_page_css",
    "build_epigraph_html",
    "build_locale_css",
    "build_part_divider_html",
    "build_pdf",
    "build_presentation_html",
    "build_title_page_html",
    "build_toc_html",
    "clean_heading_tex",
    "compile_math_in_text",
    "compute_pdf_ruler_plan",
    "convert_html_chapter",
    "decorate_chapter_article",
    "extract_chapter_meta",
    "extract_pdf_dest_pages",
    "find_chromium_binary",
    "load_figure_svg_node",
    "load_metadata",
    "main",
    "parse_summary",
    "render_node",
    "scope_svg_ids",
    "validate_pdf",
    "xml_escape_attr",
    "xml_escape_text",
]

HTML_SKIP_MATH_TAGS = frozenset({"code", "pre", "svg", "script", "style", "math"})

SVG_TAG_CASE = {
    "lineargradient": "linearGradient",
    "radialgradient": "radialGradient",
    "clippath": "clipPath",
    "textpath": "textPath",
    "foreignobject": "foreignObject",
    "fegaussianblur": "feGaussianBlur",
    "fecolormatrix": "feColorMatrix",
    "feoffset": "feOffset",
    "feblend": "feBlend",
    "femerge": "feMerge",
    "femergenode": "feMergeNode",
    "feflood": "feFlood",
    "fecomposite": "feComposite",
    "fedropshadow": "feDropShadow",
    "animatemotion": "animateMotion",
    "animatetransform": "animateTransform",
}

SVG_ATTR_CASE = {
    "viewbox": "viewBox",
    "gradientunits": "gradientUnits",
    "gradienttransform": "gradientTransform",
    "patternunits": "patternUnits",
    "patterntransform": "patternTransform",
    "patterncontentunits": "patternContentUnits",
    "preserveaspectratio": "preserveAspectRatio",
    "spreadmethod": "spreadMethod",
    "textlength": "textLength",
    "lengthadjust": "lengthAdjust",
    "clippathunits": "clipPathUnits",
    "maskunits": "maskUnits",
    "maskcontentunits": "maskContentUnits",
    "markerwidth": "markerWidth",
    "markerheight": "markerHeight",
    "markerunits": "markerUnits",
    "refx": "refX",
    "refy": "refY",
    "stddeviation": "stdDeviation",
    "basefrequency": "baseFrequency",
    "numoctaves": "numOctaves",
    "startoffset": "startOffset",
    "pathlength": "pathLength",
}

URL_HASH_RE = re.compile(r"url\((['\"]?)#([^)'\"\s]+)\1\)")


# ------------------------------------------------------------------ SVG loading & ID scoping


def _collect_svg_ids(node: Node | str, out: set[str]) -> None:
    if not isinstance(node, Node):
        return
    for k, v in node.attrs:
        if k == "id" and v:
            out.add(v)
    for ch in node.children:
        _collect_svg_ids(ch, out)


def _rewrite_svg_node_ids(node: Node | str, id_set: set[str], prefix: str) -> None:
    if isinstance(node, str):
        return
    new_attrs: list[tuple[str, str]] = []
    for k, v in node.attrs:
        if k == "id" and v in id_set:
            v = prefix + v
        elif k in ("href", "xlink:href") and v.startswith("#") and v[1:] in id_set:
            v = "#" + prefix + v[1:]
        elif k in ("aria-labelledby", "aria-describedby"):
            v = " ".join(prefix + tok if tok in id_set else tok for tok in v.split())
        elif "#" in v and "url(" in v:
            v = URL_HASH_RE.sub(
                lambda m: f"url({m.group(1)}#{prefix + m.group(2) if m.group(2) in id_set else m.group(2)}{m.group(1)})",
                v,
            )
        new_attrs.append((k, v))
    node.attrs = new_attrs

    if node.tag == "style":
        node.children = [
            URL_HASH_RE.sub(
                lambda m: f"url({m.group(1)}#{prefix + m.group(2) if m.group(2) in id_set else m.group(2)}{m.group(1)})",
                ch,
            )
            if isinstance(ch, str)
            else ch
            for ch in node.children
        ]

    for ch in node.children:
        _rewrite_svg_node_ids(ch, id_set, prefix)


def scope_svg_ids(svg_node: Node, prefix: str) -> Node:
    """Prefix internal `id` and `url(#...)` references inside an SVG so inline SVGs never collide."""
    id_set: set[str] = set()
    _collect_svg_ids(svg_node, id_set)
    if id_set:
        _rewrite_svg_node_ids(svg_node, id_set, prefix)
    return svg_node


def _et_to_svg_node(elem: ET.Element) -> Node:
    local = elem.tag.split("}")[-1]
    tag = SVG_TAG_CASE.get(local.lower(), local)
    attrs: list[tuple[str, str]] = []
    has_xmlns = False
    strip_box_dims = tag == "svg" and any(rk.split("}")[-1].lower() == "viewbox" for rk in elem.attrib)
    for raw_k, raw_v in elem.attrib.items():
        if raw_k.startswith("{http://www.w3.org/1999/xlink}"):
            k = "xlink:" + raw_k.split("}")[-1]
        elif "}" in raw_k:
            k = raw_k.split("}")[-1]
        else:
            k = SVG_ATTR_CASE.get(raw_k.lower(), raw_k)
        if strip_box_dims and k in ("width", "height"):
            continue
        if k == "xmlns":
            has_xmlns = True
        attrs.append((k, raw_v))
    if tag == "svg" and not has_xmlns:
        attrs.append(("xmlns", "http://www.w3.org/2000/svg"))

    children: list[Node | str] = []
    if elem.text:
        children.append(elem.text)
    for child in elem:
        children.append(_et_to_svg_node(child))
        if child.tail:
            children.append(child.tail)
    return Node(tag=tag, attrs=attrs, children=children, is_svg=True)


def load_figure_svg_node(
    rel_src: str, alt_text: str, svg_seq: list[int], src_dir: str = BOOK_SRC
) -> Node | None:
    """Load `<src_dir>/figures/<basename>.svg` (with fallback to `book-src/figures/`) as an inline scoped `<svg>` Node."""
    fname = os.path.basename(urllib.parse.unquote(rel_src))
    fig_path = os.path.join(src_dir, "figures", fname)
    if not os.path.isfile(fig_path):
        fig_path = os.path.join(BOOK_SRC, "figures", fname)
    if not os.path.isfile(fig_path):
        return None
    with open(fig_path, encoding="utf-8") as handle:
        root = ET.fromstring(handle.read())
    node = _et_to_svg_node(root)
    if alt_text and not any(k == "aria-label" or k == "aria-labelledby" for k, _ in node.attrs):
        node.attrs.append(("aria-label", alt_text))
    svg_seq[0] += 1
    return scope_svg_ids(node, f"s{svg_seq[0]}-")


# ------------------------------------------------------------------ HTML <main> -> combined HTML5


def _rewrite_pdf_href(href: str, current_slug: str) -> str:
    if href.startswith(("http:", "https:", "mailto:")):
        return href
    path, has_hash, frag = href.partition("#")
    unquoted_frag = urllib.parse.unquote(frag)
    if not path:
        return f"#doc-{current_slug}--{unquoted_frag}" if unquoted_frag else f"#doc-{current_slug}"
    base = os.path.basename(urllib.parse.unquote(path))
    target_slug = re.sub(r"\.(?:x?html|md)$", "", base)
    if has_hash and unquoted_frag:
        return f"#doc-{target_slug}--{unquoted_frag}"
    return f"#doc-{target_slug}"


class MainHTMLParser(HTMLParser):
    """Parse an mdBook `<main>` fragment into HTML5 + MathML + scoped inline SVGs."""

    def __init__(self, chapter_slug: str, svg_seq: list[int], src_dir: str = BOOK_SRC) -> None:
        super().__init__(convert_charrefs=True)
        self.chapter_slug = chapter_slug
        self.svg_seq = svg_seq
        self.src_dir = src_dir
        self.root = Node("article", [("class", "pdf-chapter"), ("id", f"doc-{chapter_slug}")])
        self.stack: list[Node] = [self.root]
        self.skip_depth = 0

    def _in_svg(self) -> bool:
        return self.stack[-1].is_svg

    def _in_skip_math(self) -> bool:
        return any(n.tag in HTML_SKIP_MATH_TAGS for n in self.stack)

    def _normalize_attrs(self, tag: str, attrs: list[tuple[str, str | None]], in_svg: bool) -> list[tuple[str, str]]:
        out: list[tuple[str, str]] = []
        seen_alt = False
        has_xmlns = False
        strip_box_dims = tag == "svg" and any(rk.lower() == "viewbox" for rk, _ in attrs)
        for raw_k, raw_v in attrs:
            k = SVG_ATTR_CASE.get(raw_k.lower(), raw_k) if in_svg else raw_k.lower()
            v = "" if raw_v is None else raw_v
            if strip_box_dims and k in ("width", "height"):
                continue
            if not in_svg:
                if k == "id":
                    if not v:
                        continue
                    v = f"doc-{self.chapter_slug}--{v}"
                elif k == "href":
                    v = _rewrite_pdf_href(v, self.chapter_slug)
                elif tag == "img" and k == "alt":
                    seen_alt = True
            else:
                if k == "xmlns":
                    has_xmlns = True
            out.append((k, v))
        if tag == "img" and not seen_alt:
            out.append(("alt", ""))
        if tag == "svg" and not has_xmlns:
            out.append(("xmlns", "http://www.w3.org/2000/svg"))
        return out

    def _maybe_upgrade_figure_paragraph(self, p_node: Node) -> None:
        meaningful = [ch for ch in p_node.children if not (isinstance(ch, str) and not ch.strip())]
        if len(meaningful) != 1 or not isinstance(meaningful[0], Node) or meaningful[0].tag != "img":
            return
        img_node = meaningful[0]
        attr_map = dict(img_node.attrs)
        src = attr_map.get("src", "")
        if "figures/" not in src or not src.endswith(".svg"):
            return
        alt_text = attr_map.get("alt", "").strip()
        svg_node = load_figure_svg_node(src, alt_text, self.svg_seq, src_dir=self.src_dir)
        p_node.tag = "figure"
        p_node.attrs = [("class", "stoch-figure")]
        children: list[Node | str] = [svg_node if svg_node is not None else img_node]
        if alt_text:
            children.append(Node("figcaption", children=[Node("strong", children=[alt_text])]))
        p_node.children = children

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        ltag = tag.lower()
        if self.skip_depth > 0:
            if ltag not in HTML_VOID_TAGS:
                self.skip_depth += 1
            return
        if ltag == "script" or (ltag == "style" and not self._in_svg()):
            self.skip_depth += 1
            return
        if ltag == "figure":
            cls = {k.lower(): v or "" for k, v in attrs}.get("class", "")
            if "stoch-art-plate" in cls.split():
                self.skip_depth += 1
                return

        if ltag == "a" and self.stack[-1].tag in ("h1", "h2", "h3", "h4", "h5", "h6"):
            cls = {k.lower(): v or "" for k, v in attrs}.get("class", "")
            if "header" in cls.split():
                unwrap = Node("__unwrap__")
                self.stack[-1].children.append(unwrap)
                self.stack.append(unwrap)
                return

        in_svg = self._in_svg() or ltag == "svg"
        norm_tag = SVG_TAG_CASE.get(ltag, tag if in_svg else ltag)
        norm_attrs = self._normalize_attrs(norm_tag, attrs, in_svg)
        node = Node(norm_tag, norm_attrs, is_svg=in_svg)
        self.stack[-1].children.append(node)
        if norm_tag not in HTML_VOID_TAGS:
            self.stack.append(node)

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if self.skip_depth > 0:
            return
        ltag = tag.lower()
        in_svg = self._in_svg() or ltag == "svg"
        norm_tag = SVG_TAG_CASE.get(ltag, tag if in_svg else ltag)
        norm_attrs = self._normalize_attrs(norm_tag, attrs, in_svg)
        self.stack[-1].children.append(Node(norm_tag, norm_attrs, is_svg=in_svg))

    def handle_endtag(self, tag: str) -> None:
        ltag = tag.lower()
        if self.skip_depth > 0:
            if ltag not in HTML_VOID_TAGS:
                self.skip_depth -= 1
            return
        norm_target = SVG_TAG_CASE.get(ltag, ltag) if self._in_svg() else ltag
        if norm_target in HTML_VOID_TAGS:
            return
        if len(self.stack) > 1 and self.stack[-1].tag == "__unwrap__" and ltag == "a":
            unwrap = self.stack.pop()
            parent = self.stack[-1]
            idx = parent.children.index(unwrap)
            parent.children[idx : idx + 1] = unwrap.children
            return
        for i in range(len(self.stack) - 1, 0, -1):
            cur = self.stack[i].tag
            if cur == norm_target or cur.lower() == ltag:
                closed = self.stack[i]
                del self.stack[i:]
                if closed.tag == "svg":
                    self.svg_seq[0] += 1
                    scope_svg_ids(closed, f"s{self.svg_seq[0]}-")
                elif closed.tag == "p":
                    self._maybe_upgrade_figure_paragraph(closed)
                break

    def handle_data(self, data: str) -> None:
        if self.skip_depth > 0:
            return
        if self._in_skip_math() or "$" not in data:
            self.stack[-1].children.append(data)
            return
        self.stack[-1].children.extend(compile_math_in_text(data))


def _classify_part_key(part_title: str, slugs: list[str] | None = None, pos_idx: int | None = None) -> str:
    low = part_title.strip().lower()
    has_canonical_slugs = bool(
        slugs
        and any(
            re.match(r"^book-[ivx]+-(?:introduction|conclusion)$", s) or s == "65-epilogue"
            for s in slugs
        )
    )
    is_canonical_title = bool(
        re.match(r"^(?:book|livro|libro|livre|buch|boek|книга)\s+(?:viii|vii|vi|iv|v|iii|ii|i)\b", low)
        or low.startswith(("epilogue", "epílogo", "épilogue", "epilogo", "epilog", "эпилог"))
    )
    is_canonical = has_canonical_slugs or is_canonical_title
    if slugs:
        for slug in slugs:
            if m := re.match(r"^book-([ivx]+)-(?:introduction|conclusion)$", slug):
                return f"book-{m.group(1)}"
            if slug == "65-epilogue":
                return "epilogue"
            if m := re.match(r"^part-([ivx]+)-(?:introduction|conclusion)$", slug):
                return f"part-{m.group(1)}"
            if re.match(r"^appendix-[a-g]-", slug):
                return "appendices"
            if is_canonical:
                if re.match(r"^0[1-6]-", slug):
                    return "book-i"
                if re.match(r"^(?:0[7-9]|1[0-4])-", slug):
                    return "book-ii"
                if re.match(r"^(?:1[5-9]|2[0-2])-", slug):
                    return "book-iii"
                if re.match(r"^(?:2[3-9]|30)-", slug):
                    return "book-iv"
                if re.match(r"^3[1-8]-", slug):
                    return "book-v"
                if re.match(r"^(?:39|4\d|50)-", slug):
                    return "book-vi"
                if re.match(r"^5[1-7]-", slug):
                    return "book-vii"
                if re.match(r"^(?:5[89]|6[0-4])-", slug):
                    return "book-viii"
                continue
            if re.match(r"^stratum-(?:0|[ivx]+)-opening$", slug) or re.match(r"^(?:5[1-9]|[6-8]\d|90)-", slug):
                return "part-v"
            if re.match(r"^0[1-8]-", slug):
                return "part-i"
            if re.match(r"^(?:09|1\d|2[0-6])-", slug):
                return "part-ii"
            if re.match(r"^(?:2[7-9]|3\d|4[01])-", slug):
                return "part-iii"
            if re.match(r"^(?:4[2-9]|50)-", slug):
                return "part-iv"
            if re.match(r"^9[1-7]-", slug):
                return "part-vi"
            if re.match(r"^(?:9[89]|10[0-4])-", slug):
                return "part-vii"
    if low.startswith("front"):
        return "front"
    if low.startswith("appendices"):
        return "appendices"
    if low.startswith(("epilogue", "epílogo", "épilogue", "epilogo", "epilog", "эпилог")):
        return "epilogue"
    if m := re.match(r"^(?:book|livro|libro|livre|buch|boek|книга)\s+(viii|vii|vi|iv|v|iii|ii|i)\b", low):
        return f"book-{m.group(1)}"
    m = re.match(r"^part\s+(vii|vi|iv|v|iii|ii|i)\b", low)
    if m:
        return f"part-{m.group(1)}"
    positional = ["part-i", "part-ii", "part-iii", "part-iv", "part-v", "part-vi", "part-vii", "appendices"]
    if pos_idx is not None and 0 <= pos_idx < len(positional):
        return positional[pos_idx]
    return "front"


def parse_summary(summary_path: str) -> tuple[list[TocPart], list[TocEntry]]:
    """Parse SUMMARY.md into a hierarchical TOC tree and flat ordered spine (language-independent)."""
    parts: list[TocPart] = []
    spine: list[TocEntry] = []
    front_part = TocPart(title="Front Matter", key="front", groups=[TocSubgroup(title=None)])
    current_part: TocPart | None = None
    current_group: TocSubgroup | None = None

    with open(summary_path, encoding="utf-8") as handle:
        for raw in handle:
            line = raw.strip()
            if not line:
                continue
            if line.startswith("# ") and not parts and not spine:
                continue
            if line.startswith("# "):
                ptitle = clean_heading_tex(line[2:])
                current_part = TocPart(title=ptitle, key="front", groups=[])
                current_group = None
                parts.append(current_part)
                continue
            if line.startswith("## "):
                if current_part is None:
                    current_part = TocPart(title="Book", key="front", groups=[])
                    parts.append(current_part)
                current_group = TocSubgroup(title=clean_heading_tex(line[3:]))
                current_part.groups.append(current_group)
                continue
            m = re.match(r"^(?:[-*]\s+)?\[([^\]]+)\]\(([^)]+)\)$", line)
            if m:
                label = clean_heading_tex(m.group(1))
                md_href = urllib.parse.unquote(m.group(2))
                slug = re.sub(r"\.md$", "", md_href)
                if slug == "index":
                    continue
                if current_part is None:
                    entry = TocEntry(
                        title=label,
                        slug=slug,
                        html_name=f"{slug}.html",
                        part_key=front_part.key,
                        part_title=front_part.title,
                        group_title=None,
                    )
                    spine.append(entry)
                    front_part.groups[0].entries.append(entry)
                else:
                    if (
                        re.match(r"^(?:part|book)-[ivx]+-conclusion$", slug)
                        and current_group is not None
                        and current_group.title is not None
                    ) or current_group is None:
                        current_group = TocSubgroup(title=None)
                        current_part.groups.append(current_group)
                    entry = TocEntry(
                        title=label,
                        slug=slug,
                        html_name=f"{slug}.html",
                        part_key=current_part.key,
                        part_title=current_part.title,
                        group_title=current_group.title,
                    )
                    spine.append(entry)
                    current_group.entries.append(entry)

    for idx, part in enumerate(parts):
        slugs = [e.slug for g in part.groups for e in g.entries]
        part.key = _classify_part_key(part.title, slugs=slugs, pos_idx=idx)
        for g in part.groups:
            for e in g.entries:
                e.part_key = part.key

    all_parts: list[TocPart] = []
    if front_part.groups[0].entries:
        all_parts.append(front_part)
    all_parts.extend(parts)
    return all_parts, spine



def _deep_merge(base: dict, override: dict) -> dict:
    out = copy.deepcopy(base)
    for k, v in override.items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = _deep_merge(out[k], v)
        else:
            out[k] = copy.deepcopy(v)
    return out


def _load_chrome(chrome_json: str | None, lang: str | None) -> dict:
    chrome = copy.deepcopy(DEFAULT_CHROME_EN)
    if chrome_json:
        with open(chrome_json, encoding="utf-8") as handle:
            data = json.load(handle)
        if not isinstance(data, dict):
            raise ValueError(f"Expected JSON object in {chrome_json}")
        chrome = _deep_merge(chrome, data)
    if lang:
        chrome["lang"] = lang
    eff_lang = str(chrome.get("lang") or "en")
    if "dir" not in chrome or (lang == "ar" and chrome.get("dir") != "rtl"):
        chrome["dir"] = "rtl" if eff_lang == "ar" else "ltr"
    if eff_lang == "ar":
        chrome["dir"] = "rtl"
    return chrome



def load_metadata(chrome: dict | None = None) -> dict[str, str]:
    meta = {
        "title": "Stochology: Theory and Ethics of Strategy Under Uncertainty",
        "main_title": "Stochology",
        "subtitle": "Theory and Ethics of Strategy Under Uncertainty",
        "author": "Silvano Neto",
        "language": "en",
        "dir": "ltr",
        "url": "https://stochology.org/",
        "rights": "CC BY 4.0",
    }
    toml_path = os.path.join(ROOT, "book.toml")
    if os.path.exists(toml_path):
        with open(toml_path, encoding="utf-8") as handle:
            toml = handle.read()
        if m := re.search(r'^language\s*=\s*"([^"]+)"', toml, re.MULTILINE):
            meta["language"] = m.group(1)
        if m := re.search(r'^site-url\s*=\s*"([^"]+)"', toml, re.MULTILINE):
            meta["url"] = m.group(1)

    cff_path = os.path.join(ROOT, "CITATION.cff")
    if os.path.exists(cff_path):
        with open(cff_path, encoding="utf-8") as handle:
            cff = handle.read()
        if m := re.search(r'^title:\s*"([^"]+)"', cff, re.MULTILINE):
            meta["title"] = m.group(1)
        if m := re.search(r'^license:\s*(\S+)', cff, re.MULTILINE):
            meta["rights"] = m.group(1).replace("-", " ")

    if chrome:
        for key in ("title", "main_title", "subtitle", "author", "rights", "dir"):
            if val := chrome.get(key):
                meta[key] = str(val)
        if lang_val := chrome.get("lang"):
            meta["language"] = str(lang_val)

    epoch = os.environ.get("SOURCE_DATE_EPOCH")
    if not epoch:
        try:
            epoch = subprocess.check_output(
                ["git", "log", "-1", "--format=%ct"], cwd=ROOT, text=True, stderr=subprocess.DEVNULL
            ).strip()
        except (subprocess.SubprocessError, OSError):
            epoch = ""
    ts = int(epoch) if epoch and epoch.isdigit() else 1794692400
    dt = datetime.datetime.fromtimestamp(ts, tz=datetime.timezone.utc)
    meta["date"] = dt.strftime("%Y-%m-%d")
    return meta


# ------------------------------------------------------------------ Print layout & cover


def _blank_page_css() -> str:
    """Build CSS rules for `:first` and the 15 blank-header `:left`/`:right`/base named pages."""
    boxes = (
        "  @top-left { content: none; border: none; }\n"
        "  @top-right { content: none; border: none; }\n"
        "  @bottom-left { content: none; border: none; }\n"
        "  @bottom-right { content: none; border: none; }"
    )
    specs: list[tuple[str, tuple[str, ...]]] = [("@page :first", ("margin: 0;",))]
    for name in ("pdf-title-page", "pdf-epigraph"):
        specs.extend([
            (f"@page {name}", ()),
            (f"@page {name}:left", ("margin: 18mm 22mm 19mm 15mm;",)),
            (f"@page {name}:right", ("margin: 18mm 15mm 19mm 22mm;",)),
        ])
    for name, bg in (("pdf-part-divider", "#000000"), ("pdf-back-cover", "#000000"), ("pdf-art-plate", "#ffffff")):
        for suffix in ("", ":left", ":right"):
            specs.append((f"@page {name}{suffix}", ("margin: 0;", f"background: {bg};")))
    blocks = []
    for selector, extra in specs:
        props = "\n".join(f"  {line}" for line in ("size: 160mm 230mm;", *extra))
        blocks.append(f"{selector} {{\n{props}\n{boxes}\n}}")
    return "\n\n".join(blocks)


PDF_CSS = (Path(__file__).resolve().parent / "pdf_base.css").read_text(encoding="utf-8").replace(
    "/* __BLANK_PAGE_CSS__ */", _blank_page_css(), 1
)

@dataclass
class ChapterMeta:
    slug: str
    page_name: str
    part_key: str
    part_short: str
    part_accent: str
    part_tint: str
    accent: str
    tint: str
    kind: str
    folio_label: str
    top_right_text: str
    bottom_left_text: str
    pills: list[tuple[str, bool]] = field(default_factory=list)
    station_mode: str = "none"  # "none" | "laminar" | "superposed"
    active_sites: frozenset[str] = frozenset()


def _css_str(text: str) -> str:
    clean = re.sub(r"\s+", " ", text).strip()
    return clean.replace("\\", "\\\\").replace('"', '\\"')


def _node_text(node: Node | str) -> str:
    if isinstance(node, str):
        return node
    return "".join(_node_text(ch) for ch in node.children)


def _add_class(node: Node, cls_name: str) -> None:
    for idx, (k, v) in enumerate(node.attrs):
        if k == "class":
            tokens = v.split()
            if cls_name not in tokens:
                node.attrs[idx] = ("class", f"{v} {cls_name}".strip())
            return
    node.attrs.append(("class", cls_name))


def _set_style_attr(node: Node, extra_style: str) -> None:
    for idx, (k, v) in enumerate(node.attrs):
        if k == "style":
            sep = ";" if v.strip() and not v.strip().endswith(";") else ""
            node.attrs[idx] = ("style", f"{v}{sep} {extra_style}".strip())
            return
    node.attrs.append(("style", extra_style))


def _find_first_tag(node: Node, tag: str) -> Node | None:
    if node.tag == tag:
        return node
    for ch in node.children:
        if isinstance(ch, Node):
            found = _find_first_tag(ch, tag)
            if found is not None:
                return found
    return None


def _extract_emblem_aria(root: Node) -> str:
    for ch in root.children:
        if isinstance(ch, Node) and ch.tag == "figure":
            cls = dict(ch.attrs).get("class", "")
            if "stoch-logo-figure" in cls.split():
                svg = _find_first_tag(ch, "svg")
                if svg is not None:
                    return dict(svg.attrs).get("aria-label", "")
    return ""


def _extract_opening_blockquote_text(root: Node) -> str:
    for ch in root.children:
        if isinstance(ch, Node):
            if ch.tag == "h2":
                break
            if ch.tag == "blockquote":
                return re.sub(r"\s+", " ", _node_text(ch)).strip()
    return ""


def _parse_emblem_keyword(aria: str) -> str:
    m = re.search(r"·\s*([^—]+?)\s*—", aria)
    if not m:
        return ""
    kw = re.sub(r"\s+", " ", m.group(1)).strip()
    if kw.startswith("CH"):
        return ""
    return kw


def _parse_active_sites(text: str) -> frozenset[str]:
    sites: set[str] = set()
    for m in re.finditer(r"T([1-7])\s*\.\.\s*T([1-7])", text):
        a, b = int(m.group(1)), int(m.group(2))
        for k in range(min(a, b), max(a, b) + 1):
            sites.add(f"T{k}")
    for m in re.finditer(r"\bT([1-7])\b", text):
        sites.add(f"T{m.group(1)}")
    return frozenset(sites)


def _translated_keyword(kw: str, lang: str, ch_meta_cfg: dict) -> str:
    """Return localized keyword if provided, keep for English, or drop untranslated English tags."""
    if not kw:
        return ""
    kw_map = ch_meta_cfg.get("keywords")
    if isinstance(kw_map, dict) and kw in kw_map:
        return str(kw_map[kw])
    if lang == "en":
        return kw
    if re.fullmatch(r"[T0-9⊕⊗.\[\]A-Z_]+", kw) and not re.fullmatch(r"[A-Z][A-Z ]+", kw):
        return kw
    return ""


_AXIS_COLORS: dict[str, tuple[str, str]] = {
    "epi": ("#494cb6", "#f0f1f9"),
    "vital": ("#006e41", "#ebf3f0"),
    "gov": ("#a22d00", "#f8eeeb"),
}


def extract_chapter_meta(entry: TocEntry, root: Node, chrome: dict | None = None) -> ChapterMeta:
    ch = chrome or DEFAULT_CHROME_EN
    lang = str(ch.get("lang", "en"))
    pd_cfg = ch.get("part_divider", DEFAULT_CHROME_EN["part_divider"])
    pd_parts = pd_cfg.get("parts", DEFAULT_CHROME_EN["part_divider"]["parts"])
    cm_cfg = ch.get("chapter_meta", DEFAULT_CHROME_EN["chapter_meta"])
    def_cm = DEFAULT_CHROME_EN["chapter_meta"]

    pstyle = PART_STYLES.get(entry.part_key, PART_STYLES["front"])
    part_override = pd_parts.get(entry.part_key, {}) if isinstance(pd_parts, dict) else {}
    part_accent = pstyle["accent"]
    part_tint = pstyle["tint"]
    part_short = str(part_override.get("short", pstyle["short"]))
    accent, tint = part_accent, part_tint

    ch_abbrev = _cfg_str(cm_cfg, def_cm, "ch_abbrev")
    app_abbrev = _cfg_str(cm_cfg, def_cm, "app_abbrev")

    slug = entry.slug
    page_name = "p-" + re.sub(r"[^a-z0-9-]+", "-", slug.lower()).strip("-")
    aria = _extract_emblem_aria(root)
    bq_text = _extract_opening_blockquote_text(root)
    raw_keyword = _parse_emblem_keyword(aria)
    keyword = _translated_keyword(raw_keyword, lang, cm_cfg)

    def _make_meta(
        kind: str,
        folio_label: str,
        top_right_text: str,
        bottom_left_text: str,
        pills: list[tuple[str, bool]],
        *,
        ch_accent: str = part_accent,
        ch_tint: str = part_tint,
        station_mode: str = "none",
        active_sites: frozenset[str] = frozenset(),
    ) -> ChapterMeta:
        return ChapterMeta(
            slug=slug,
            page_name=page_name,
            part_key=entry.part_key,
            part_short=part_short,
            part_accent=part_accent,
            part_tint=part_tint,
            accent=ch_accent,
            tint=ch_tint,
            kind=kind,
            folio_label=folio_label,
            top_right_text=top_right_text,
            bottom_left_text=bottom_left_text,
            pills=pills,
            station_mode=station_mode,
            active_sites=active_sites,
        )

    if slug == "00-preface":
        prol_title = _strip_part_prefix(entry.title, "part-i") if ("—" in entry.title or "–" in entry.title) else entry.title
        top_r = f"00 · {prol_title}" if lang != "en" else "00 · AIM AMONG MIRRORS AND WINDS"
        return _make_meta(
            "prologue",
            _cfg_str(cm_cfg, def_cm, "prologue_folio"),
            _truncate_words(top_r, 42),
            _cfg_str(cm_cfg, def_cm, "prologue_bottom_left"),
            [(_cfg_str(cm_cfg, def_cm, "prologue_pill"), False)],
        )

    if m := re.match(r"^book-([ivx]+)-introduction$", slug):
        roman = m.group(1).upper()
        return _make_meta(
            "part-intro",
            _cfg_str(cm_cfg, def_cm, "book_intro_folio_fmt").format(roman=roman),
            _cfg_str(cm_cfg, def_cm, "book_intro_top_right_fmt").format(roman=roman),
            _cfg_str(cm_cfg, def_cm, "book_intro_bottom_left_fmt").format(roman=roman),
            [(_cfg_str(cm_cfg, def_cm, "book_opening_pill"), False)],
        )

    if m := re.match(r"^book-([ivx]+)-conclusion$", slug):
        roman = m.group(1).upper()
        return _make_meta(
            "part-conclusion",
            _cfg_str(cm_cfg, def_cm, "book_concl_folio_fmt").format(roman=roman),
            _cfg_str(cm_cfg, def_cm, "book_concl_top_right_fmt").format(roman=roman),
            _cfg_str(cm_cfg, def_cm, "book_concl_bottom_left_fmt").format(roman=roman),
            [(_cfg_str(cm_cfg, def_cm, "book_synthesis_pill"), False)],
        )

    if slug == "65-epilogue":
        epil_title = _strip_part_prefix(entry.title, "book-i") if ("—" in entry.title or "–" in entry.title) else entry.title
        return _make_meta(
            "epilogue",
            _cfg_str(cm_cfg, def_cm, "epilogue_folio"),
            _truncate_words(f"65 · {epil_title}", 42),
            _cfg_str(cm_cfg, def_cm, "epilogue_bottom_left"),
            [(_cfg_str(cm_cfg, def_cm, "epilogue_pill"), False)],
        )

    if m := re.match(r"^part-([ivx]+)-introduction$", slug):
        roman = m.group(1).upper()
        return _make_meta(
            "part-intro",
            _cfg_str(cm_cfg, def_cm, "part_intro_folio_fmt").format(roman=roman),
            _cfg_str(cm_cfg, def_cm, "part_intro_top_right_fmt").format(roman=roman),
            _cfg_str(cm_cfg, def_cm, "part_intro_bottom_left_fmt").format(roman=roman),
            [(_cfg_str(cm_cfg, def_cm, "part_opening_pill"), False)],
        )

    if m := re.match(r"^part-([ivx]+)-conclusion$", slug):
        roman = m.group(1).upper()
        return _make_meta(
            "part-conclusion",
            _cfg_str(cm_cfg, def_cm, "part_concl_folio_fmt").format(roman=roman),
            _cfg_str(cm_cfg, def_cm, "part_concl_top_right_fmt").format(roman=roman),
            _cfg_str(cm_cfg, def_cm, "part_concl_bottom_left_fmt").format(roman=roman),
            [(_cfg_str(cm_cfg, def_cm, "part_synthesis_pill"), False)],
        )

    if m := re.match(r"^stratum-(0|[ivx]+)-opening$", slug):
        s_idx = ROMAN_TO_STRATUM.get(m.group(1), 0 if m.group(1) == "0" else 1)
        s_roman, orders_range, accent, tint = STRATUM_STYLES[s_idx]
        return _make_meta(
            "stratum-opening",
            _cfg_str(cm_cfg, def_cm, "stratum_folio_fmt").format(roman=s_roman),
            _truncate_words(entry.title, 42),
            _cfg_str(cm_cfg, def_cm, "stratum_bottom_left_fmt").format(roman=s_roman, orders=orders_range),
            [(_cfg_str(cm_cfg, def_cm, "stratum_pill_fmt").format(roman=s_roman), False), (orders_range, True)],
            ch_accent=accent,
            ch_tint=tint,
        )

    if m := re.match(r"^appendix-([a-g])-", slug):
        letter = m.group(1).upper()
        short_name = _strip_entry_prefix(entry.title, slug, entry.part_key)
        return _make_meta(
            "appendix",
            _cfg_str(cm_cfg, def_cm, "appendix_folio_fmt").format(letter=letter),
            _truncate_words(f"{app_abbrev} {letter} · {short_name}", 42),
            _cfg_str(cm_cfg, def_cm, "appendix_bottom_left_fmt").format(letter=letter),
            [(_cfg_str(cm_cfg, def_cm, "appendix_pill_fmt").format(letter=letter), False)],
        )

    m_num = re.match(r"^(\d{2,3})-", slug)
    num = int(m_num.group(1)) if m_num else 0

    # Canonical-64 Book chapters (never collide with legacy 51..55 / 56..90 Part V orders)
    if entry.part_key.startswith("book-"):
        if entry.part_key == "book-vii" and 51 <= num <= 57:
            site_tok = f"T{num - 50}"
            accent, tint = SITE_STYLES[site_tok]
            return _make_meta(
                "station-laminar",
                _cfg_str(cm_cfg, def_cm, "station_folio_fmt").format(chapter=f"{num:02d}", site=site_tok),
                _truncate_words(f"{ch_abbrev} {num:02d} · {site_tok} · {entry.title}", 42),
                _cfg_str(cm_cfg, def_cm, "station_bottom_left_fmt").format(site=site_tok),
                [(_cfg_str(cm_cfg, def_cm, "laminar_pill"), False)],
                ch_accent=accent,
                ch_tint=tint,
                station_mode="laminar",
                active_sites=frozenset({site_tok}),
            )
        if entry.part_key == "book-viii" and 58 <= num <= 64:
            active_sites = _parse_active_sites(aria) or _parse_active_sites(bq_text)
            if not active_sites:
                active_sites = frozenset({f"T{k}" for k in range(1, 8)})
            super_expr = raw_keyword or "⊕".join(sorted(active_sites))
            return _make_meta(
                "station-superposed",
                _cfg_str(cm_cfg, def_cm, "super_folio_fmt").format(chapter=f"{num:02d}"),
                _truncate_words(f"{ch_abbrev} {num:02d} · {entry.title}", 42),
                _truncate_words(_cfg_str(cm_cfg, def_cm, "super_bottom_left_fmt").format(expr=super_expr), 44),
                [(_cfg_str(cm_cfg, def_cm, "superposed_pill"), False)],
                station_mode="superposed",
                active_sites=active_sites,
            )
        book_pill = _cfg_str(cm_cfg, def_cm, "book_pill_fmt").format(roman=pstyle["roman"])
        pills = [(book_pill, False)]
        if keyword:
            pills.append((keyword, True))
        bottom_left = f"{ch_abbrev} {num:02d} · {keyword}" if keyword else f"{ch_abbrev} {num:02d} · {part_short}"
        return _make_meta(
            "chapter",
            _cfg_str(cm_cfg, def_cm, "chapter_folio_fmt").format(chapter=f"{num:02d}"),
            _truncate_words(f"{ch_abbrev} {num:02d} · {entry.title}", 42),
            _truncate_words(bottom_left, 44),
            pills,
            ch_accent=accent,
            ch_tint=tint,
        )

    # Part V Stratum 0 dual meta-quotients (51-55)
    if 51 <= num <= 55:
        meta_idx = num - 50
        s_roman, _, accent, tint = STRATUM_STYLES[0]
        short_name = _strip_entry_prefix(entry.title, slug, entry.part_key)
        stratum_pill = _cfg_str(cm_cfg, def_cm, "stratum_pill_fmt").format(roman=s_roman)
        pills = [(stratum_pill, False), (f"S0R{meta_idx}", True)]
        return _make_meta(
            "layer",
            f"S0R{meta_idx} · {ch_abbrev} {num:02d}",
            _truncate_words(f"S0R{meta_idx} · {ch_abbrev} {num:02d} · {short_name}", 42),
            _truncate_words(f"{stratum_pill} · Δ · S0R{meta_idx}", 44),
            pills,
            ch_accent=accent,
            ch_tint=tint,
        )

    # Part V layers (56-90)
    if 56 <= num <= 90:
        order_num = num - 55
        s_idx = (order_num - 1) // 5 + 1
        s_roman, _, accent, tint = STRATUM_STYLES[s_idx]
        short_name = _strip_entry_prefix(entry.title, slug, entry.part_key)

        short_guards = (
            [f"T{tm.group(1)}" for tok in gm.group(1).split(",") if (tm := re.search(r"T([1-7])", tok))]
            if (gm := re.search(r"\{([^}]+)\}", bq_text) or re.search(r"\{(T[^}]+)\}", aria))
            else []
        )
        sig = (
            re.sub(r"\s+", "", sm.group(1))
            if (sm := re.search(r"Signature\s*\((\d+\s*,\s*\d+\s*,\s*\d+)\)", bq_text) or re.search(r"\((\d+\s*,\s*\d+\s*,\s*\d+)\)", bq_text))
            else ""
        )

        stratum_pill = _cfg_str(cm_cfg, def_cm, "stratum_pill_fmt").format(roman=s_roman)
        sig_lbl = _cfg_str(cm_cfg, def_cm, "sig_pill_fmt").format(sig=sig) if sig else ""
        pills: list[tuple[str, bool]] = [(stratum_pill, False)]
        if short_guards:
            pills.append(("{" + ", ".join(short_guards) + "}", False))
        if sig_lbl:
            pills.append((sig_lbl, True))

        bottom_parts = [stratum_pill]
        if short_guards:
            bottom_parts.append("{" + ",".join(short_guards) + "}")
        if sig_lbl:
            bottom_parts.append(sig_lbl)

        return _make_meta(
            "layer",
            _cfg_str(cm_cfg, def_cm, "layer_folio_fmt").format(order=f"{order_num:02d}", chapter=f"{num:02d}"),
            _truncate_words(f"L{order_num:02d} · {ch_abbrev} {num:02d} · {short_name}", 42),
            _truncate_words(" · ".join(bottom_parts), 44),
            pills,
            ch_accent=accent,
            ch_tint=tint,
            active_sites=frozenset(short_guards),
        )

    # Part VI laminar stations (91-97)
    if 91 <= num <= 97:
        site_tok = f"T{num - 90}"
        accent, tint = SITE_STYLES[site_tok]
        return _make_meta(
            "station-laminar",
            _cfg_str(cm_cfg, def_cm, "station_folio_fmt").format(chapter=f"{num:02d}", site=site_tok),
            _truncate_words(f"{ch_abbrev} {num:02d} · {site_tok} · {entry.title}", 42),
            _cfg_str(cm_cfg, def_cm, "station_bottom_left_fmt").format(site=site_tok),
            [(_cfg_str(cm_cfg, def_cm, "laminar_pill"), False)],
            ch_accent=accent,
            ch_tint=tint,
            station_mode="laminar",
            active_sites=frozenset({site_tok}),
        )

    # Part VII superposed aim (98-104)
    if 98 <= num <= 104:
        active_sites = _parse_active_sites(aria) or _parse_active_sites(bq_text)
        if not active_sites:
            active_sites = frozenset({f"T{k}" for k in range(1, 8)})
        super_expr = raw_keyword or "⊕".join(sorted(active_sites))
        return _make_meta(
            "station-superposed",
            _cfg_str(cm_cfg, def_cm, "super_folio_fmt").format(chapter=f"{num:02d}"),
            _truncate_words(f"{ch_abbrev} {num:02d} · {entry.title}", 42),
            _truncate_words(_cfg_str(cm_cfg, def_cm, "super_bottom_left_fmt").format(expr=super_expr), 44),
            [(_cfg_str(cm_cfg, def_cm, "superposed_pill"), False)],
            station_mode="superposed",
            active_sites=active_sites,
        )

    # Parts I-IV chapters (01-50)
    pills = []
    bottom_left = f"{ch_abbrev} {num:02d} · {keyword}" if keyword else f"{ch_abbrev} {num:02d} · {part_short}"
    if entry.part_key == "part-ii":
        axis, track_key = (
            ("epi", "track_math") if 9 <= num <= 15 else ("gov", "track_phil") if 16 <= num <= 20 else ("vital", "track_natsci")
        )
        accent, tint = _AXIS_COLORS[axis]
        track_lbl = _cfg_str(cm_cfg, def_cm, track_key)
        pills.append((track_lbl, False))
        if keyword:
            pills.append((keyword, True))
        bottom_left = f"{track_lbl} · {keyword}" if keyword else track_lbl
    elif entry.part_key == "part-iii":
        kw_up = raw_keyword.upper()
        if "EPI" in kw_up:
            accent, tint = _AXIS_COLORS["epi"]
        elif "VITAL" in kw_up:
            accent, tint = _AXIS_COLORS["vital"]
        elif "GOV" in kw_up or "INST" in kw_up:
            accent, tint = _AXIS_COLORS["gov"]
        pills.append((_cfg_str(cm_cfg, def_cm, "foundations_pill"), False))
        if keyword:
            pills.append((keyword, True))
        fbl = _cfg_str(cm_cfg, def_cm, "foundations_bottom_left")
        bottom_left = f"{fbl} · {keyword}" if keyword else fbl
    elif entry.part_key == "part-iv":
        axis, flt_key = (
            ("epi", "filter_i")
            if 43 <= num <= 45
            else ("vital", "filter_ii")
            if 46 <= num <= 47
            else ("gov", "filter_iii")
            if 48 <= num <= 49
            else ("gov", "filter_synth")
            if num == 50
            else ("gov", "filter_loop")
        )
        accent, tint = _AXIS_COLORS[axis]
        flt = _cfg_str(cm_cfg, def_cm, flt_key)
        pills.append((flt, False))
        if keyword and keyword.upper() not in flt.upper():
            pills.append((keyword, True))
        bottom_left = f"{flt} · {keyword}" if keyword and keyword.upper() not in flt.upper() else flt
    else:
        pills.append((_cfg_str(cm_cfg, def_cm, "part_i_pill"), False))
        if keyword:
            pills.append((keyword, True))

    return _make_meta(
        "chapter",
        _cfg_str(cm_cfg, def_cm, "chapter_folio_fmt").format(chapter=f"{num:02d}"),
        _truncate_words(f"{ch_abbrev} {num:02d} · {entry.title}", 42),
        _truncate_words(bottom_left, 44),
        pills,
        ch_accent=accent,
        ch_tint=tint,
    )


def _build_chapter_header_node(meta: ChapterMeta) -> Node:
    return _build_header_strip_node(
        meta.folio_label,
        meta.pills,
        station_mode=meta.station_mode,
        active_sites=meta.active_sites,
    )


_CELL_MATH_SPLIT_OPS_AFTER = frozenset({",", ";"})
_CELL_MATH_SPLIT_OPS_BEFORE = frozenset(
    {"=", "\u2264", "\u2265", "\u2260", "\u2248", "\u223c", "\u2192", "\u2194", "\u2295", "\u2297", "\u2282", "\u228a", "\u2286"}
)
_CELL_MATH_OPEN_FENCES = frozenset({"(", "[", "{", "\u27e8"})
_CELL_MATH_CLOSE_FENCES = frozenset({")", "]", "}", "\u27e9"})


def _count_table_cols(table: Node) -> int:
    first_tr = _find_first_tag(table, "tr")
    if first_tr is None:
        return 0
    return sum(1 for ch in first_tr.children if isinstance(ch, Node) and ch.tag in ("th", "td"))


def _iter_tag_nodes(node: Node, tag: str) -> list[Node]:
    found: list[Node] = []
    for ch in node.children:
        if isinstance(ch, Node):
            if ch.tag == tag:
                found.append(ch)
            found.extend(_iter_tag_nodes(ch, tag))
    return found


def _inject_wbr_in_str(
    text: str, *, split_camel: bool = False, trailing_node: bool = False
) -> list[Node | str]:
    """Insert <wbr> break opportunities after '/', long '_', em-dash, and long CamelCase identifiers."""
    out: list[Node | str] = []
    parts = re.split(r"(\s+)", text)
    for part_idx, tok in enumerate(parts):
        if not tok:
            continue
        if tok.isspace():
            out.append(tok)
            continue
        is_last_tok = part_idx == len(parts) - 1
        # Split after '/', '—', long '_', or long internal CamelCase transitions
        segs: list[str] = []
        buf: list[str] = []
        n = len(tok)
        for idx, ch in enumerate(tok):
            buf.append(ch)
            nxt = tok[idx + 1] if idx + 1 < n else ""
            insert_after = False
            if ch in ("/", "\u2014"):
                if (nxt and nxt not in (",", ".", ";", ":", ")", "]", "}")) or (
                    not nxt and is_last_tok and trailing_node
                ):
                    insert_after = True
            elif (ch == "_" and n >= 12 and nxt) or (
                split_camel
                and n >= 13
                and (ch.islower() or ch.isdigit())
                and nxt.isupper()
            ):
                insert_after = True
            if insert_after:
                segs.append("".join(buf))
                buf.clear()
        if buf:
            segs.append("".join(buf))
        for s_idx, seg in enumerate(segs):
            if s_idx > 0:
                out.append(Node("wbr"))
            out.append(seg)
    return out


def _split_wide_cell_math(math_node: Node) -> list[Node | str]:
    """Split long inline MathML inside narrow table cells at top-level relational/separator ops."""
    if len(_node_text(math_node)) < 9:
        return [math_node]
    children = [ch for ch in math_node.children if not (isinstance(ch, str) and not ch.strip())]
    if len(children) == 1 and isinstance(children[0], Node) and children[0].tag == "mrow":
        children = [ch for ch in children[0].children if not (isinstance(ch, str) and not ch.strip())]
    if len(children) < 3:
        return [math_node]

    def _seg_text_len(nodes: list[Node | str]) -> int:
        return sum(len(_node_text(x)) for x in nodes)

    segments: list[list[Node | str]] = []
    cur: list[Node | str] = []
    depth = 0
    for ch in children:
        txt = _node_text(ch).strip() if isinstance(ch, Node) else str(ch).strip()
        is_mo = isinstance(ch, Node) and ch.tag == "mo"
        if is_mo and txt in _CELL_MATH_CLOSE_FENCES:
            depth = max(0, depth - 1)
        elif not is_mo:
            # Handle closing fences inside scripted wrappers such as ]_A or )^k before checking op splits.
            closes = sum(1 for c in txt if c in _CELL_MATH_CLOSE_FENCES)
            opens = sum(1 for c in txt if c in _CELL_MATH_OPEN_FENCES)
            if closes > opens:
                depth = max(0, depth - (closes - opens))
        if depth == 0 and is_mo and txt in _CELL_MATH_SPLIT_OPS_BEFORE and cur and _seg_text_len(cur) >= 2:
            segments.append(cur)
            cur = [ch]
            continue
        cur.append(ch)
        if is_mo and txt in _CELL_MATH_OPEN_FENCES:
            depth += 1
        elif not is_mo:
            opens = sum(1 for c in txt if c in _CELL_MATH_OPEN_FENCES)
            closes = sum(1 for c in txt if c in _CELL_MATH_CLOSE_FENCES)
            if opens > closes:
                depth += opens - closes
        elif depth == 0 and is_mo and txt in _CELL_MATH_SPLIT_OPS_AFTER and _seg_text_len(cur) >= 3:
            segments.append(cur)
            cur = []
    if cur:
        if segments and _seg_text_len(cur) < 3:
            segments[-1].extend(cur)
        else:
            segments.append(cur)

    if len(segments) <= 1 or any(_seg_text_len(seg) < 2 for seg in segments):
        return [math_node]

    attrs = list(math_node.attrs)
    out: list[Node | str] = []
    for s_idx, seg in enumerate(segments):
        if s_idx > 0:
            out.append(" ")
        out.append(Node("math", list(attrs), seg))
    return out


def _prepare_cell_wrapping(node: Node, *, in_code: bool = False) -> None:
    """Recursively insert soft break points inside table <td> content without touching SVG or headers."""
    new_children: list[Node | str] = []
    children = node.children
    for idx, ch in enumerate(children):
        if isinstance(ch, str):
            has_next_node = any(isinstance(nxt, Node) for nxt in children[idx + 1 : idx + 2])
            new_children.extend(
                _inject_wbr_in_str(ch, split_camel=in_code, trailing_node=has_next_node)
            )
        elif ch.tag == "math":
            new_children.extend(_split_wide_cell_math(ch))
        elif ch.tag in ("svg", "wbr"):
            new_children.append(ch)
        else:
            _prepare_cell_wrapping(ch, in_code=(in_code or ch.tag == "code"))
            new_children.append(ch)
    node.children = new_children


def _apply_fixed_colgroup(table: Node, ncols: int) -> None:
    """Apply proportional <colgroup> + fixed table layout to dense 5-6 col prose tables."""
    trs = _iter_tag_nodes(table, "tr")
    hdr_max_word = [1.0] * ncols
    body_max_word = [1.0] * ncols
    body_lens = [[] for _ in range(ncols)]
    for tr in trs:
        cells = [ch for ch in tr.children if isinstance(ch, Node) and ch.tag in ("th", "td")]
        if len(cells) != ncols:
            continue
        is_hdr = all(c.tag == "th" for c in cells)
        for ci, cell in enumerate(cells):
            txt = re.sub(r"\s+", " ", _node_text(cell)).strip()
            words = [w for w in re.split(r"[\s/,]+", txt) if w]
            if is_hdr:
                if words:
                    hdr_max_word[ci] = max(hdr_max_word[ci], float(max(len(w) for w in words)))
            else:
                body_lens[ci].append(len(txt))
                if words:
                    body_max_word[ci] = max(body_max_word[ci], float(max(len(w) for w in words)))

    if not any(body_lens):
        return
    avg_len = [sum(col) / len(col) if col else 10.0 for col in body_lens]
    if sum(avg_len) < 140.0:
        return

    raw_w = [
        min(
            27.0,
            max(
                18.5
                if (c == 0 and avg_len[c] >= 12.0)
                else (19.5 if (c == 1 and (hdr_max_word[c] >= 9.0 or body_max_word[c] >= 12.0)) else (12.0 if c >= 2 else 8.5)),
                hdr_max_word[c] * 1.15,
                avg_len[c] ** 0.58,
            ),
        )
        for c in range(ncols)
    ]
    total = sum(raw_w) or 100.0
    widths = [w * 100.0 / total for w in raw_w]
    colgroup = Node(
        "colgroup",
        [],
        [Node("col", [("style", f"width: {w:.2f}%;")]) for w in widths],
    )
    table.children = [ch for ch in table.children if not (isinstance(ch, Node) and ch.tag == "colgroup")]
    table.children.insert(0, colgroup)
    _add_class(table, "pdf-table-fixed")


def _tag_tables(node: Node) -> None:
    """Classify 5-6 col and 7+ col tables so dense ledgers fit cleanly on 123 mm measure."""
    for ch in node.children:
        if isinstance(ch, Node):
            if ch.tag == "table":
                ncols = _count_table_cols(ch)
                if ncols >= 7:
                    _add_class(ch, "pdf-table-dense")
                elif ncols >= 5:
                    _add_class(ch, "pdf-table-wide")
                    if ncols <= 6:
                        _apply_fixed_colgroup(ch, ncols)
                for td in _iter_tag_nodes(ch, "td"):
                    _prepare_cell_wrapping(td)
            else:
                _tag_tables(ch)


_PDF_CIRCUIT_SITES: dict[str, tuple[str, str, str, str]] = {
    "T1": ("T1 Framing", "P₃→P₂", "epi", "#6d28d9"),
    "T2": ("T2 Severity", "P₂→P₁", "epi", "#3730a3"),
    "T3": ("T3 Archive", "P₁→P₂", "epi", "#03669c"),
    "T4": ("T4 Formalization", "P₂→P₃", "vital", "#11723e"),
    "T5": ("T5 Temporal", "P₁→P₃", "vital", "#825b00"),
    "T6": ("T6 Performative", "P₃→P₁", "gov", "#b54008"),
    "T7": ("T7 Liability", "Closure", "gov", "#b91c1c"),
}


def _minimap_cfg(chrome: dict | None) -> dict:
    def_mm = DEFAULT_CHROME_EN.get("circuit_minimap", {})
    raw_mm = (chrome or DEFAULT_CHROME_EN).get("circuit_minimap", {})
    merged = dict(def_mm)
    if isinstance(raw_mm, dict):
        merged.update({k: v for k, v in raw_mm.items() if k != "sites"})
        sites = dict(def_mm.get("sites", {}))
        if isinstance(raw_mm.get("sites"), dict):
            sites.update(raw_mm["sites"])
        merged["sites"] = sites
    return merged


def _build_pdf_circuit_svg(
    active_sites: frozenset[str], primary_site: str, slug: str, chrome: dict | None = None
) -> Node:
    """Build a compact mediation-circuit SVG Node for Parts V and VI PDF chapters."""
    mm = _minimap_cfg(chrome)
    arr_id = f"mm-arr-{slug}"
    children: list[Node | str] = [
        Node(
            "defs",
            [],
            [
                Node(
                    "marker",
                    [
                        ("id", arr_id),
                        ("viewBox", "0 0 8 8"),
                        ("refX", "6.5"),
                        ("refY", "4"),
                        ("markerWidth", "4.5"),
                        ("markerHeight", "4.5"),
                        ("orient", "auto"),
                    ],
                    [Node("path", [("d", "M 1 1.2 L 7 4 L 1 6.8 z"), ("fill", "#4e5866")], [], is_svg=True)],
                    is_svg=True,
                )
            ],
            is_svg=True,
        )
    ]

    edges = [
        ("T3", "M 54 122 Q 70 68 106 34", 66, 66, False),
        ("T2", "M 114 40 Q 86 80 62 126", 92, 88, True),
        ("T4", "M 134 34 Q 170 68 186 122", 174, 66, False),
        ("T1", "M 178 126 Q 154 80 126 40", 148, 88, True),
        ("T6", "M 178 140 Q 120 156 62 140", 120, 155, False),
        ("T5", "M 64 132 Q 120 120 176 132", 120, 118, True),
    ]
    for site_id, d, lx, ly, dashed in edges:
        is_on = site_id in active_sites
        is_prim = site_id == primary_site
        color = _PDF_CIRCUIT_SITES[site_id][3] if is_on else "#4e5866"
        pattrs = [
            ("d", d),
            ("stroke", color),
            ("stroke-width", "2.4" if is_prim else "1.9" if is_on else "1.0"),
            ("stroke-opacity", "0.95" if is_on else "0.25"),
            ("marker-end", f"url(#{arr_id})"),
        ]
        if dashed:
            pattrs.append(("stroke-dasharray", "3.5 2.2"))
        children.append(Node("path", pattrs, [], is_svg=True))
        pill_lbl = site_id + ("*" if is_prim else "")
        children.append(
            Node(
                "g",
                [("opacity", "1" if is_on else "0.42")],
                [
                    Node(
                        "rect",
                        [
                            ("x", str(lx - 11)),
                            ("y", str(ly - 8)),
                            ("width", "22"),
                            ("height", "15"),
                            ("rx", "2"),
                            ("fill", "#ffffff" if is_on else "#f6f7f9"),
                            ("stroke", color if is_on else "#bcc4cf"),
                            ("stroke-width", "1.6" if is_prim else "1"),
                        ],
                        [],
                        is_svg=True,
                    ),
                    Node(
                        "text",
                        [
                            ("x", str(lx)),
                            ("y", str(ly + 3)),
                            ("text-anchor", "middle"),
                            ("fill", color),
                            ("font-family", "monospace"),
                            ("font-size", "8.5"),
                            ("font-weight", "700" if is_on else "600"),
                        ],
                        [pill_lbl],
                        is_svg=True,
                    ),
                ],
                is_svg=True,
            )
        )

    t7_on = "T7" in active_sites
    t7_prim = primary_site == "T7"
    t7_col = "#b91c1c" if t7_on else "#4e5866"
    for x1, y1, x2, y2 in ((120, 42, 120, 82), (58, 128, 108, 100), (182, 128, 132, 100)):
        children.append(
            Node(
                "line",
                [
                    ("x1", str(x1)),
                    ("y1", str(y1)),
                    ("x2", str(x2)),
                    ("y2", str(y2)),
                    ("stroke", t7_col),
                    ("stroke-width", "1.3" if t7_on else "0.9"),
                    ("stroke-opacity", "0.8" if t7_on else "0.2"),
                ],
                [],
                is_svg=True,
            )
        )
    children.append(
        Node(
            "circle",
            [
                ("cx", "120"),
                ("cy", "95"),
                ("r", "13" if t7_on else "10"),
                ("fill", "#ffffff"),
                ("stroke", t7_col if t7_on else "#bcc4cf"),
                ("stroke-width", "2.1" if t7_prim else "1.6" if t7_on else "1"),
            ],
            [],
            is_svg=True,
        )
    )
    children.append(
        Node(
            "text",
            [
                ("x", "120"),
                ("y", "98.5"),
                ("text-anchor", "middle"),
                ("fill", t7_col),
                ("font-family", "monospace"),
                ("font-size", "9"),
                ("font-weight", "700" if t7_on else "600"),
            ],
            ["T7" + ("*" if t7_prim else "")],
            is_svg=True,
        )
    )
    for cx, cy, lbl, col, ty in (
        (120, 26, str(mm.get("p2_archive", "P₂ Archive")), "#494cb6", 11),
        (46, 134, str(mm.get("p1_world", "P₁ World")), "#006e41", 154),
        (194, 134, str(mm.get("p3_inst", "P₃ Inst.")), "#a22d00", 154),
    ):
        children.append(
            Node("circle", [("cx", str(cx)), ("cy", str(cy)), ("r", "6.5"), ("fill", "#ffffff"), ("stroke", col), ("stroke-width", "2")], [], is_svg=True)
        )
        children.append(Node("circle", [("cx", str(cx)), ("cy", str(cy)), ("r", "2.4"), ("fill", col)], [], is_svg=True))
        children.append(
            Node(
                "text",
                [("x", str(cx)), ("y", str(ty)), ("text-anchor", "middle"), ("fill", col), ("font-family", "monospace"), ("font-size", "8.5"), ("font-weight", "700")],
                [lbl],
                is_svg=True,
            )
        )

    return Node(
        "svg",
        [("xmlns", "http://www.w3.org/2000/svg"), ("viewBox", "0 0 240 164"), ("fill", "none"), ("role", "img"), ("aria-label", str(mm.get("aria_label", "Mediation circuit mini-map")))],
        children,
        is_svg=True,
    )


def _inject_pdf_circuit_minimap(meta: ChapterMeta, root: Node, chrome: dict | None = None) -> None:
    """Insert a compact mediation-circuit mini-map before .pdf-outcomes in Parts V and VI."""
    if meta.kind not in ("layer", "station-laminar") or not meta.active_sites:
        return

    mm = _minimap_cfg(chrome)
    mm_sites = mm.get("sites", {})
    aria = _extract_emblem_aria(root)
    primary_site = ""
    if pm := re.search(r"(T[1-7])\*", aria):
        primary_site = pm.group(1)
    elif len(meta.active_sites) == 1:
        primary_site = next(iter(meta.active_sites))

    chips: list[Node | str] = []
    for site_id in sorted(meta.active_sites):
        info = _PDF_CIRCUIT_SITES.get(site_id)
        if not info:
            continue
        loc = mm_sites.get(site_id)
        if isinstance(loc, (list, tuple)) and len(loc) >= 2:
            site_name, site_crossing = str(loc[0]), str(loc[1])
        else:
            site_name, site_crossing = info[0], info[1]
        chips.append(Node("span", [("class", f"pdf-mm-chip pdf-mm-chip--{info[2]}")], [f"{site_name} ({site_crossing})"]))

    if meta.kind == "layer":
        e_cnt = sum(1 for s in meta.active_sites if _PDF_CIRCUIT_SITES[s][2] == "epi")
        v_cnt = sum(1 for s in meta.active_sites if _PDF_CIRCUIT_SITES[s][2] == "vital")
        g_cnt = sum(1 for s in meta.active_sites if _PDF_CIRCUIT_SITES[s][2] == "gov")
        exp_parts: list[str] = []
        if e_cnt == 0:
            exp_parts.append(str(mm.get("epi_exposed", "k₁ = 0 · Epistemic exposed locally (Cone)")))
        if v_cnt == 0:
            exp_parts.append(str(mm.get("vital_exposed", "k₂ = 0 · Vital exposed locally (Cone)")))
        if g_cnt == 0:
            exp_parts.append(str(mm.get("gov_exposed", "k₃ = 0 · Governance exposed locally (Cone)")))
        if not exp_parts:
            exp_msg = str(mm.get("keystone_fmt", "Signature ({e}, {v}, {g}) · Keystone (all 3 axes guarded)")).format(e=e_cnt, v=v_cnt, g=g_cnt)
            exp_cls = "pdf-mm-exposure is-keystone"
        else:
            exp_msg = str(mm.get("signature_fmt", "Signature ({e}, {v}, {g}) · ")).format(e=e_cnt, v=v_cnt, g=g_cnt) + "; ".join(exp_parts)
            exp_cls = "pdf-mm-exposure is-exposed"
        kicker = meta.folio_label
    else:
        kicker = meta.folio_label
        exp_msg = str(mm.get("laminar_subtitle", "Isolated single-site transit along laminar shot"))
        exp_cls = "pdf-mm-exposure"

    aside = Node(
        "aside",
        [("class", "pdf-circuit-minimap")],
        [
            Node("div", [("class", "pdf-circuit-minimap-svg")], [_build_pdf_circuit_svg(meta.active_sites, primary_site, meta.slug, chrome)]),
            Node(
                "div",
                [("class", "pdf-circuit-minimap-meta")],
                [
                    Node("p", [("class", "pdf-mm-kicker")], [kicker]),
                    Node("div", [("class", "pdf-mm-guards")], chips),
                    Node("p", [("class", exp_cls)], [exp_msg]),
                ],
            ),
        ],
    )

    insert_idx = None
    for idx, ch in enumerate(root.children):
        if isinstance(ch, Node) and "pdf-outcomes" in dict(ch.attrs).get("class", "").split():
            insert_idx = idx
            break
    if insert_idx is None:
        for idx, ch in enumerate(root.children):
            if isinstance(ch, Node) and ch.tag == "h2":
                insert_idx = idx
                break
    if insert_idx is not None:
        root.children.insert(insert_idx, aside)


_BOUNDARY_CALLOUT_RE = re.compile(
    r"^(?:Where the model breaks in practice|Domain(?: failure)? boundary|"
    r"Onde o modelo quebra na prática|Dónde se rompe el modelo en la práctica|"
    r"Où le modèle échoue en pratique|Dove il modello si spezza nella pratica|"
    r"Wo das Modell in der Praxis bricht|Waar die model in die praktyk breek|"
    r"أين ينكسر النموذج عمليًا|模型在实践中失效之处|व्यावहारिक रूप से मॉडल कहाँ टूटता है|"
    r"Где модель ломается на практике|実践においてモデルが破綻する境界)"
)
_PRAXIS_CALLOUT_RE = re.compile(
    r"^(?:Practice audit|Auditoria de prática|Auditoría de práctica|"
    r"Audit de pratique|Audit di pratica|Praxisaudit|Praktykoudit|"
    r"تدقيق الممارسة|实践审计|व्यावहारिक ऑडिट|Аудит практики|実践監査)"
)


def _tag_pedagogical_callouts(root: Node) -> None:
    """Tag body Domain-boundary and Practice-audit blockquotes with distinct PDF callout classes."""
    for ch in root.children:
        if not isinstance(ch, Node):
            continue
        if ch.tag == "blockquote":
            cls = dict(ch.attrs).get("class", "")
            if "pdf-chapter-note" in cls.split():
                continue
            txt = re.sub(r"\s+", " ", _node_text(ch)).strip()
            if _BOUNDARY_CALLOUT_RE.match(txt):
                _add_class(ch, "pdf-callout-boundary")
            elif _PRAXIS_CALLOUT_RE.match(txt):
                _add_class(ch, "pdf-callout-praxis")
        elif ch.tag not in ("aside", "footer", "header"):
            _tag_pedagogical_callouts(ch)


def decorate_chapter_article(root: Node, meta: ChapterMeta, chrome: dict | None = None) -> None:
    """Attach per-chapter theme variables and wrap common structural blocks."""
    ch_cfg = (chrome or DEFAULT_CHROME_EN).get("chapter_meta", DEFAULT_CHROME_EN["chapter_meta"])
    outcomes_set = {
        re.sub(r"\s+", " ", str(h)).strip().lower()
        for h in ch_cfg.get("outcomes_headings", ["By the end of this chapter you can"])
        if str(h).strip()
    }
    bridge_set = {
        re.sub(r"\s+", " ", str(h)).strip().lower()
        for h in ch_cfg.get("bridge_headings", ["Bridge"])
        if str(h).strip()
    }
    is_numbered_chapter = meta.kind in ("chapter", "layer", "station-laminar", "station-superposed")

    root.attrs.append(("data-part", meta.part_key))
    root.attrs.append(("data-kind", meta.kind))
    _set_style_attr(
        root,
        f"page: {meta.page_name}; --part-accent: {meta.part_accent}; --part-tint: {meta.part_tint}; "
        f"--ch-accent: {meta.accent}; --ch-tint: {meta.tint};",
    )

    # 1. Tag opening blockquote before first <h2> as .pdf-chapter-note
    seen_h2 = False
    for ch in root.children:
        if isinstance(ch, Node):
            if ch.tag == "h2":
                seen_h2 = True
                break
            if ch.tag == "blockquote" and not seen_h2:
                _add_class(ch, "pdf-chapter-note")

    # 2. Tag italic epigraph lead on part-intro, part-conclusion, stratum-opening
    if meta.kind in ("part-intro", "part-conclusion", "stratum-opening"):
        seen_h1 = False
        for ch in root.children:
            if isinstance(ch, Node):
                if ch.tag == "h1":
                    seen_h1 = True
                    continue
                if seen_h1:
                    if ch.tag in ("h2", "hr"):
                        break
                    if ch.tag == "p":
                        meaningful = [c for c in ch.children if not (isinstance(c, str) and not c.strip())]
                        if len(meaningful) == 1 and isinstance(meaningful[0], Node) and meaningful[0].tag in ("em", "i"):
                            _add_class(ch, "pdf-lead")
                        break

    # 3. Wrap "By the end of this chapter you can" (or localized equivalent) + <ol> into <aside class="pdf-outcomes">
    outcomes_wrapped = False
    i = 0
    while i < len(root.children):
        ch = root.children[i]
        if isinstance(ch, Node) and ch.tag == "h2":
            heading_txt = re.sub(r"\s+", " ", _node_text(ch)).strip().lower()
            if heading_txt in outcomes_set:
                j = i + 1
                while j < len(root.children) and isinstance(root.children[j], str) and not root.children[j].strip():
                    j += 1
                if j < len(root.children) and isinstance(root.children[j], Node) and root.children[j].tag == "ol":
                    aside = Node("aside", [("class", "pdf-outcomes")], [ch, root.children[j]])
                    root.children[i : j + 1] = [aside]
                    outcomes_wrapped = True
                    break
        i += 1
    if not outcomes_wrapped and is_numbered_chapter:
        for i, ch in enumerate(root.children):
            if isinstance(ch, Node) and ch.tag == "h2":
                heading_txt = re.sub(r"\s+", " ", _node_text(ch)).strip().lower()
                if not re.match(r"^\d+[.\s、．]", heading_txt):
                    j = i + 1
                    while j < len(root.children) and isinstance(root.children[j], str) and not root.children[j].strip():
                        j += 1
                    if j < len(root.children) and isinstance(root.children[j], Node) and root.children[j].tag == "ol":
                        li_cnt = sum(1 for c in root.children[j].children if isinstance(c, Node) and c.tag == "li")
                        if li_cnt == 3:
                            aside = Node("aside", [("class", "pdf-outcomes")], [ch, root.children[j]])
                            root.children[i : j + 1] = [aside]
                break

    # 4. Wrap closing <h2>Bridge</h2> (or localized equivalent) + trailing siblings into <footer class="pdf-bridge">
    bridge_idx = None
    last_h2_idx = None
    for idx, ch in enumerate(root.children):
        if isinstance(ch, Node) and ch.tag == "h2":
            last_h2_idx = idx
            if re.sub(r"\s+", " ", _node_text(ch)).strip().lower() in bridge_set:
                bridge_idx = idx
    if bridge_idx is None and is_numbered_chapter and last_h2_idx is not None:
        last_txt = re.sub(r"\s+", " ", _node_text(root.children[last_h2_idx])).strip()
        if last_txt and not re.match(r"^\d+[.\s、．]", last_txt) and len(last_txt) <= 40:
            bridge_idx = last_h2_idx
    if bridge_idx is not None:
        bridge_items = [c for c in root.children[bridge_idx:] if not (isinstance(c, str) and not c.strip())]
        footer = Node("footer", [("class", "pdf-bridge")], bridge_items)
        root.children[bridge_idx:] = [footer]

    # 5. Insert per-chapter header strip right before first <h1>
    h1_idx = 0
    for idx, ch in enumerate(root.children):
        if isinstance(ch, Node) and ch.tag == "h1":
            h1_idx = idx
            break
    root.children.insert(h1_idx, _build_chapter_header_node(meta))

    # 6. Classify multi-column tables for responsive print typography
    _tag_tables(root)

    # 7. Inject recurring circuit mini-map (Parts V & VI) and tag pedagogical callouts
    _inject_pdf_circuit_minimap(meta, root, chrome)
    _tag_pedagogical_callouts(root)


def build_locale_css(lang: str, is_rtl: bool, chrome: dict) -> str:
    """Emit script-specific font stacks, tracking adjustments, and full RTL mirroring CSS."""
    _ = chrome
    sans_stack, serif_stack, mono_stack = _font_stacks(lang)
    tight = _is_tight_script(lang)
    lines: list[str] = [
        ":root {",
        f"  --font-sans: {sans_stack};",
        f"  --font-serif: {serif_stack};",
        f"  --mono-font: {mono_stack};",
        "}",
    ]
    if tight:
        lines.append(
            """
html, body {
  word-spacing: normal;
  letter-spacing: 0;
}
.pdf-title-page .tp-eyebrow,
.pdf-title-page .tp-author,
.pdf-title-page .tp-title,
.pdf-title-page .tp-emblem-kicker,
.pdf-epigraph .ep-top,
.pdf-epigraph .ep-region,
.pdf-epigraph .ep-attrib,
.pdf-epigraph .ep-foot,
.pdf-presentation .pres-card-tag,
.pdf-presentation .pres-note-label,
.pdf-toc .toc-eyebrow,
.pdf-toc .toc-title,
.pdf-toc .toc-part-badge,
.pdf-toc .toc-part-title,
.pdf-toc .toc-group-title,
.pdf-ch-folio,
.pdf-ch-pill,
.pdf-outcomes > h2,
.pdf-bridge > h2,
thead th,
figcaption strong,
h1, h2, h3, h4, h5, h6 {
  letter-spacing: 0 !important;
  text-transform: none;
}
"""
        )
    if lang in ("zh-CN", "ja"):
        lines.append(
            """
html, body, p, li, td {
  hyphens: none !important;
  line-break: strict;
}
"""
        )
    if is_rtl:
        lines.append(
            """
html[dir="rtl"],
[dir="rtl"] body {
  direction: rtl;
  hyphens: none !important;
  word-spacing: normal !important;
}
[dir="rtl"] math,
[dir="rtl"] .math-display,
[dir="rtl"] code,
[dir="rtl"] pre,
[dir="rtl"] svg {
  direction: ltr;
  unicode-bidi: isolate;
}
[dir="rtl"] .math-display {
  text-align: center;
}
[dir="rtl"] pre {
  border-left: 0.6pt solid var(--code-border);
  border-right: 2pt solid #4e5866;
  text-align: left;
}
[dir="rtl"] article.pdf-chapter > p,
[dir="rtl"] article.pdf-chapter section > p,
[dir="rtl"] .pdf-presentation p {
  text-align: justify;
  text-align-last: right;
  hyphens: none !important;
}
[dir="rtl"] article.pdf-chapter :is(ul, ol, li, blockquote),
[dir="rtl"] .pdf-presentation .pres-card-tag,
[dir="rtl"] .pdf-presentation .pres-card-title,
[dir="rtl"] .pdf-presentation .pres-card-body,
[dir="rtl"] .pdf-presentation .pres-paths li,
[dir="rtl"] .pdf-presentation .pres-note,
[dir="rtl"] .pdf-outcomes,
[dir="rtl"] .pdf-outcomes > ol > li,
[dir="rtl"] .pdf-bridge,
[dir="rtl"] .pdf-bridge > p,
[dir="rtl"] th,
[dir="rtl"] td,
[dir="rtl"] article.pdf-chapter :is(th, td, th p, td p) {
  text-align: right;
  text-align-last: right;
  hyphens: none !important;
}
[dir="rtl"] ul,
[dir="rtl"] ol {
  padding-left: 0;
  padding-right: 1.4em;
}
[dir="rtl"] .pdf-outcomes > ol {
  padding-left: 0;
  padding-right: 1.35em;
}
[dir="rtl"] .pdf-circuit-minimap-meta {
  text-align: right;
}
[dir="rtl"] .pdf-mm-guards {
  justify-content: flex-start;
}
[dir="rtl"] .pdf-presentation .pres-paths li {
  padding-left: 0;
  padding-right: 9pt;
}
[dir="rtl"] .pdf-presentation .pres-paths li::before {
  left: auto;
  right: 0;
}
[dir="rtl"] h1,
[dir="rtl"] h2 {
  background-position: right bottom;
}
[dir="rtl"] .pdf-presentation h1::after {
  left: auto;
  right: 0;
}
[dir="rtl"] h3 {
  padding-left: 0;
  padding-right: 6.5pt;
  border-left: 0;
  border-right: 2pt solid var(--ch-accent);
}
[dir="rtl"] blockquote {
  padding: 6.5pt 12pt 6.5pt 10pt;
  background-position: right top, 0 0;
  border-left: 0.5pt solid var(--hairline);
  border-right: 0;
  border-radius: 1.5pt 0 0 1.5pt;
}
[dir="rtl"] blockquote.pdf-chapter-note {
  border-left: 0.6pt solid var(--border);
  border-right: 3pt solid var(--ch-accent);
  border-radius: 1.5pt 0 0 1.5pt;
}
[dir="rtl"] blockquote.pdf-callout-boundary {
  border-left: 0.45pt solid #d7d8ef;
  border-right: 2pt solid #494cb6;
  border-radius: 1.5pt 0 0 1.5pt;
}
[dir="rtl"] blockquote.pdf-callout-praxis {
  border-left: 0.45pt solid #ebd1c7;
  border-right: 2pt solid #a22d00;
  border-radius: 1.5pt 0 0 1.5pt;
}
[dir="rtl"] .pdf-circuit-minimap {
  border-left: 0.45pt solid var(--hairline);
  border-right: 1.8pt solid var(--ch-accent);
  border-radius: 1.5pt 0 0 1.5pt;
}
[dir="rtl"] .pdf-circuit-minimap-meta {
  text-align: right;
}
[dir="rtl"] .pdf-lead {
  padding: 4pt 10pt 4pt 0;
  border-left: 0;
  border-right: 2pt solid var(--ch-accent);
  background: none;
  text-align: right !important;
}
[dir="rtl"] .pdf-title-page .tp-emblem-wrap {
  border-left: 0.6pt solid var(--border);
  border-right: 2.5pt solid #475569;
}
[dir="rtl"] .pdf-title-page .tp-colophon-right {
  text-align: left;
}
[dir="rtl"] .pdf-presentation .pres-note {
  border-left: 0;
  border-right: 2.5pt solid #475569;
}
[dir="rtl"] .pdf-epigraph .ep-entry {
  padding-left: 0;
  padding-right: 6pt;
  border-left: 0;
  border-right: 1.1pt solid #bcc4cf;
  text-align: right;
}
[dir="rtl"] .pdf-epigraph .ep-quote,
[dir="rtl"] .pdf-epigraph .ep-attrib {
  text-align: right;
}
[dir="rtl"] .pdf-epigraph .ep-orig[dir="ltr"] {
  direction: ltr;
  unicode-bidi: isolate;
  text-align: left;
}
[dir="rtl"] .pdf-toc .toc-part-page,
[dir="rtl"] .pdf-toc .toc-page {
  text-align: left;
}
"""
        )
    return "\n".join(lines)


def build_dynamic_page_css(
    chapter_metas: list[ChapterMeta],
    lang: str = "en",
    is_rtl: bool = False,
    chrome: dict | None = None,
) -> str:
    """Emit mirrored recto/verso @page rules carrying per-part and per-chapter headers/footers."""
    ch = chrome or DEFAULT_CHROME_EN
    run = ch.get("running", DEFAULT_CHROME_EN["running"])
    def_run = DEFAULT_CHROME_EN["running"]
    sans_stack, _, mono_stack = _font_stacks(lang)
    tight = _is_tight_script(lang)
    ls_rule = "letter-spacing: 0; text-transform: none;" if tight else "letter-spacing: 0.06em; text-transform: uppercase;"

    mono_hdr_base = f"font-family: {mono_stack}; font-size: 6.2pt; font-weight: 500; {ls_rule}"
    mono_footer = f"font-family: {mono_stack}; font-size: 6.0pt; font-weight: 500; {ls_rule} color: #4e5866;"
    folio_footer = f"font-family: {sans_stack}; font-size: 7.5pt; font-weight: 700; color: #11151c;"

    book_short = _css_str(str(run.get("book_short", def_run["book_short"])))
    sub_short = _css_str(str(run.get("subtitle_short", def_run["subtitle_short"])))
    foot_left = _css_str(str(run.get("footer_left", def_run["footer_left"])))
    toc_hdr = _css_str(str(run.get("toc_header", def_run["toc_header"])))
    toc_foot = _css_str(str(run.get("toc_footer", def_run["toc_footer"])))
    pres_hdr = _css_str(str(run.get("presentation_header", def_run["presentation_header"])))

    def _page_block(
        selector: str,
        inner_top: str,
        inner_col: str,
        outer_top: str,
        outer_col: str,
        inner_bot: str,
        *,
        left_is_inner: bool,
    ) -> str:
        inner_t = (inner_top, inner_col)
        outer_t = (outer_top, outer_col)
        inner_b = (f'"{inner_bot}"', mono_footer)
        outer_b = ("counter(page)", folio_footer)
        (tl, tl_c), (tr, tr_c), (bl, bl_f), (br, br_f) = (
            (inner_t, outer_t, inner_b, outer_b)
            if left_is_inner
            else (outer_t, inner_t, outer_b, inner_b)
        )
        return (
            f"@page {selector} {{\n"
            f'  @top-left {{ content: "{tl}"; {mono_hdr_base} color: {tl_c}; }}\n'
            f'  @top-right {{ content: "{tr}"; {mono_hdr_base} color: {tr_c}; }}\n'
            f"  @bottom-left {{ content: {bl}; {bl_f} }}\n"
            f"  @bottom-right {{ content: {br}; {br_f} }}\n"
            "}"
        )

    def _mirrored_pair(
        page_name: str,
        inner_top: str,
        inner_col: str,
        outer_top: str,
        outer_col: str,
        inner_bot: str,
    ) -> str:
        # CSS Paged Media (:right = right-hand page with inner gutter on left;
        # :left = left-hand page with inner gutter on right). Chromium already
        # flips page-1 progression from :right to :left under dir="rtl", so
        # margins (pdf_base.css) and inner/outer chrome stay bound to the physical side.
        right_blk = _page_block(
            f"{page_name}:right", inner_top, inner_col, outer_top, outer_col, inner_bot, left_is_inner=True
        )
        left_blk = _page_block(
            f"{page_name}:left", inner_top, inner_col, outer_top, outer_col, inner_bot, left_is_inner=False
        )
        return f"{right_blk}\n{left_blk}"

    rules: list[str] = [
        _page_block("", book_short, "#475569", sub_short, "#4e5866", foot_left, left_is_inner=not is_rtl),
    ]
    rules.extend([
        _mirrored_pair("pdf-toc", book_short, "#475569", toc_hdr, "#11151c", toc_foot),
        _mirrored_pair("pdf-presentation", book_short, "#475569", pres_hdr, "#11151c", toc_foot),
    ])
    for m in chapter_metas:
        rules.append(
            _mirrored_pair(
                m.page_name,
                _css_str(m.part_short),
                m.part_accent,
                _css_str(m.top_right_text),
                "#11151c",
                _css_str(m.bottom_left_text),
            )
        )
    return "\n".join(rules)


def _entry_toc_label(entry: TocEntry) -> str:
    return _strip_entry_prefix(entry.title, entry.slug, entry.part_key)


def build_toc_html(
    parts: list[TocPart], page_numbers: dict[str, int] | None = None, chrome: dict | None = None
) -> str:
    ch = chrome or DEFAULT_CHROME_EN
    toc_cfg = ch.get("toc", DEFAULT_CHROME_EN["toc"])
    def_toc = DEFAULT_CHROME_EN["toc"]

    def _toc_page_str(dest_id: str) -> str:
        if page_numbers is None:
            return "0000"
        num = page_numbers.get(dest_id)
        return str(num) if num is not None else "—"

    items: list[str] = []
    for part in parts:
        pstyle = PART_STYLES.get(part.key, PART_STYLES["front"])
        accent = pstyle["accent"]
        roman = pstyle["roman"]

        if part.key == "front":
            epig_li = (
                '          <li class="toc-entry"><a class="toc-link" href="#front-epigraph">'
                '<span class="toc-code">∞</span>'
                f'<span class="toc-label">{xml_escape_text(str(toc_cfg.get("epigraph_label", def_toc["epigraph_label"])))}</span>'
                f'<span class="toc-page">{xml_escape_text(_toc_page_str("front-epigraph"))}</span>'
                "</a></li>"
            )
            pres_li = (
                '          <li class="toc-entry"><a class="toc-link" href="#front-presentation">'
                '<span class="toc-code">Ø</span>'
                f'<span class="toc-label">{xml_escape_text(str(toc_cfg.get("presentation_label", def_toc["presentation_label"])))}</span>'
                f'<span class="toc-page">{xml_escape_text(_toc_page_str("front-presentation"))}</span>'
                "</a></li>"
            )
            chap_lis = "\n".join(
                f'          <li class="toc-entry"><a class="toc-link" href="#doc-{xml_escape_attr(e.slug)}">'
                f'<span class="toc-code">{xml_escape_text(_entry_toc_code(e, chrome=ch))}</span>'
                f'<span class="toc-label">{xml_escape_text(_entry_toc_label(e))}</span>'
                f'<span class="toc-page">{xml_escape_text(_toc_page_str(f"doc-{e.slug}"))}</span>'
                "</a></li>"
                for g in part.groups
                for e in g.entries
            )
            front_lis = [epig_li, pres_li]
            if chap_lis:
                front_lis.append(chap_lis)
            lis = "\n".join(front_lis)
            items.append(
                f'      <li class="toc-part" style="--toc-part-accent: {accent};">\n'
                '        <div class="toc-part-head">\n'
                '<span class="toc-part-badge">∞ · Ø–00</span>\n'
                f'          <span class="toc-part-title">{xml_escape_text(str(toc_cfg.get("front_title", def_toc["front_title"])))}</span>\n'
                '        </div>\n'
                f'        <ol class="toc-entries toc-entries--single">\n{lis}\n        </ol>\n'
                '      </li>'
            )
            continue

        group_blocks: list[str] = []
        for group in part.groups:
            if not group.entries:
                continue
            grid_cls = "toc-entries toc-entries--single" if len(group.entries) == 1 else "toc-entries"
            entry_lis = "\n".join(
                f'            <li class="toc-entry"><a class="toc-link" href="#doc-{xml_escape_attr(e.slug)}">'
                f'<span class="toc-code">{xml_escape_text(_entry_toc_code(e, chrome=ch))}</span>'
                f'<span class="toc-label">{xml_escape_text(_entry_toc_label(e))}</span>'
                f'<span class="toc-page">{xml_escape_text(_toc_page_str(f"doc-{e.slug}"))}</span>'
                "</a></li>"
                for e in group.entries
            )
            if group.title:
                group_blocks.append(
                    '        <div class="toc-group">\n'
                    f'          <span class="toc-group-title">{xml_escape_text(group.title)}</span>\n'
                    f'          <ol class="{grid_cls}">\n{entry_lis}\n          </ol>\n'
                    '        </div>'
                )
            else:
                group_blocks.append(f'        <ol class="{grid_cls}">\n{entry_lis}\n        </ol>')

        if part.key == "appendices":
            badge_lbl = str(toc_cfg.get("appendices_badge", roman))
        elif part.key == "epilogue":
            badge_lbl = str(toc_cfg.get("epilogue_badge", "EPILOGUE"))
        elif part.key.startswith("book-"):
            badge_lbl = str(toc_cfg.get("book_badge_fmt", def_toc.get("book_badge_fmt", "BOOK {roman}"))).format(roman=roman)
        else:
            badge_lbl = str(toc_cfg.get("part_badge_fmt", def_toc["part_badge_fmt"])).format(roman=roman)
        part_dest = f"part-{part.key}"
        part_page_str = _toc_page_str(part_dest)
        items.append(
            f'      <li class="toc-part" style="--toc-part-accent: {accent};">\n'
            '        <div class="toc-part-head">\n'
            f'          <a class="toc-part-link" href="#{xml_escape_attr(part_dest)}">\n'
            f'            <span class="toc-part-badge">{xml_escape_text(badge_lbl)}</span>\n'
            f'            <span class="toc-part-title">{xml_escape_text(part.title)}</span>\n'
            f'            <span class="toc-part-page">{xml_escape_text(part_page_str)}</span>\n'
            '          </a>\n'
            '        </div>\n'
            f'{chr(10).join(group_blocks)}\n'
            '      </li>'
        )

    toc_body = "\n".join(items)
    return (
        f'  <nav class="pdf-toc" aria-label="{xml_escape_attr(str(toc_cfg.get("aria_label", def_toc["aria_label"])))}">\n'
        '    <header class="toc-header">\n'
        f'      <p class="toc-eyebrow">{xml_escape_text(str(toc_cfg.get("eyebrow", def_toc["eyebrow"])))}</p>\n'
        f'      <h2 class="toc-title">{xml_escape_text(str(toc_cfg.get("title", def_toc["title"])))}</h2>\n'
        '      <div class="pdf-triad-rule toc-triad-rule" aria-hidden="true"><span></span><span></span><span></span></div>\n'
        '    </header>\n'
        '    <ol>\n'
        f'{toc_body}\n'
        '    </ol>\n'
        '  </nav>'
    )


def convert_html_chapter(
    html_path: str,
    entry: TocEntry,
    svg_seq: list[int],
    src_dir: str = BOOK_SRC,
    chrome: dict | None = None,
) -> tuple[str, ChapterMeta]:
    with open(html_path, encoding="utf-8") as handle:
        raw = handle.read()
    m = re.search(r"<main>(.*?)</main>", raw, re.DOTALL)
    if not m:
        raise ValueError(f"Missing <main> in {html_path}")

    parser = MainHTMLParser(chapter_slug=entry.slug, svg_seq=svg_seq, src_dir=src_dir)
    parser.feed(m.group(1))
    parser.close()
    chapter_meta = extract_chapter_meta(entry, parser.root, chrome=chrome)
    decorate_chapter_article(parser.root, chapter_meta, chrome=chrome)
    return render_node(parser.root), chapter_meta


_NUMBERED_CHAPTER_SLUG_RE = re.compile(r"^\d{2,3}-")


def compute_pdf_ruler_plan(
    dest_pages: dict[str, int],
    total_pages: int,
    parts: list[TocPart],
    spine: list[TocEntry],
    *,
    has_presentation_plate: bool = True,
) -> tuple[set[int], dict[int, tuple[int, int]], dict[int, tuple[int, int]]]:
    """Compute excluded pages, inner chapter (0..1) indices, and outer Ch. 00..104 (0..1) indices."""
    excluded: set[int] = set()
    if total_pages >= 1:
        excluded.add(1)
    if total_pages >= 2:
        excluded.add(total_pages)
    if total_pages >= 3:
        excluded.add(total_pages - 1)

    epig_p = dest_pages.get("front-epigraph")
    if epig_p is not None:
        for p in range(1, min(epig_p, total_pages) + 1):
            excluded.add(p)

    pres_plate_p = dest_pages.get("art-plate-presentation")
    if pres_plate_p is not None and 1 <= pres_plate_p <= total_pages:
        excluded.add(pres_plate_p)
    elif has_presentation_plate:
        first_body_entry = spine[0] if spine else None
        first_body_p = dest_pages.get(f"doc-{first_body_entry.slug}") if first_body_entry else None
        if first_body_p is not None and first_body_p > 1:
            pres_p = dest_pages.get("front-presentation")
            if pres_p is None or (first_body_p - 1) > pres_p:
                excluded.add(first_body_p - 1)

    first_entry_by_part: dict[str, TocEntry] = {}
    for entry in spine:
        first_entry_by_part.setdefault(entry.part_key, entry)

    for part in parts:
        if part.key == "front":
            continue
        div_p = dest_pages.get(f"part-{part.key}")
        if div_p is None:
            continue
        first_e = first_entry_by_part.get(part.key)
        first_ep = dest_pages.get(f"doc-{first_e.slug}") if first_e is not None else None
        if first_ep is not None and first_ep > div_p:
            for p in range(div_p, min(first_ep, total_pages + 1)):
                excluded.add(p)
        else:
            excluded.add(div_p)

    # Inner margin ruler: per-chapter / per-section 0-to-1 progress
    starts_raw: set[int] = set()
    for entry in spine:
        p = dest_pages.get(f"doc-{entry.slug}")
        if p is not None and 1 <= p <= total_pages:
            starts_raw.add(p)
    pres_p = dest_pages.get("front-presentation")
    if pres_p is not None and 1 <= pres_p <= total_pages:
        starts_raw.add(pres_p)
    toc_start = (epig_p + 1) if epig_p is not None else 2
    if 1 <= toc_start <= total_pages and toc_start not in excluded and (not starts_raw or toc_start < min(starts_raw)):
        starts_raw.add(toc_start)

    chapter_index: dict[int, tuple[int, int]] = {}
    starts = sorted(starts_raw)
    for i, start_p in enumerate(starts):
        end_p = starts[i + 1] if i + 1 < len(starts) else total_pages + 1
        sec_pages = [p for p in range(start_p, min(end_p, total_pages + 1)) if p not in excluded]
        total_sec = len(sec_pages)
        for idx, p in enumerate(sec_pages):
            chapter_index[p] = (idx, total_sec)

    # Outer margin ruler: 0 at start of Ch. 00 to 1 at end of Ch. 104
    numbered: list[tuple[int, int]] = []
    for i, entry in enumerate(spine):
        if _NUMBERED_CHAPTER_SLUG_RE.match(entry.slug):
            cand = dest_pages.get(f"doc-{entry.slug}")
            if cand is not None:
                numbered.append((i, cand))

    book_start: int | None = None
    book_end: int | None = None
    if numbered:
        book_start = numbered[0][1]
        last_i = numbered[-1][0]
        for after_entry in spine[last_i + 1 :]:
            cand = dest_pages.get(f"doc-{after_entry.slug}")
            if cand is not None:
                book_end = cand
                break
        if book_end is None:
            book_end = dest_pages.get("part-appendices")
    else:
        for entry in spine:
            if not entry.slug.startswith("appendix-"):
                cand = dest_pages.get(f"doc-{entry.slug}")
                if cand is not None:
                    book_start = cand
                    break
        book_end = dest_pages.get("part-appendices")
        if book_end is None:
            for entry in spine:
                if entry.slug.startswith("appendix-"):
                    cand = dest_pages.get(f"doc-{entry.slug}")
                    if cand is not None:
                        book_end = cand
                        break

    if book_end is None:
        book_end = max(1, total_pages - 1) if total_pages >= 3 else total_pages + 1

    book_index: dict[int, tuple[int, int]] = {}
    if book_start is not None and book_end > book_start:
        book_pages = [p for p in range(book_start, min(book_end, total_pages + 1)) if p not in excluded]
        total_book = len(book_pages)
        for idx, p in enumerate(book_pages):
            book_index[p] = (idx, total_book)

    return excluded, chapter_index, book_index


def _extract_clean_html_headings(doc_html: str) -> list[tuple[int, str]]:
    """Extract (level, clean_text) for every <h1>..<h6> heading in print HTML document order."""
    import html as _html

    out: list[tuple[int, str]] = []
    for m in re.finditer(r"<h([1-6])\b[^>]*>([\s\S]*?)</h\1>", doc_html, re.IGNORECASE):
        lvl = int(m.group(1))
        inner = re.sub(r"<[^>]+>", "", m.group(2))
        text = re.sub(r"\s+", " ", _html.unescape(inner)).strip()
        if text:
            out.append((lvl, text))
    return out


def _collapse_halves(s: str) -> str:
    n = len(s)
    if n >= 4 and n % 2 == 0 and s[: n // 2] == s[n // 2 :]:
        return s[: n // 2].strip()
    if n >= 5 and n % 2 == 1 and s[n // 2] == " " and s[: n // 2] == s[n // 2 + 1 :]:
        return s[: n // 2].strip()
    return s


def _collapse_run_dups(s: str) -> str:
    cur = _collapse_halves(s)
    for _ in range(6):
        nxt = re.sub(r"(.{3,}?)\1", r"\1", cur)
        if nxt == cur:
            break
        cur = nxt
    return _collapse_halves(cur)


def _normalize_pdf_outline(abs_out: str, clean_headings: list[tuple[int, str]]) -> int:
    """Repair Chromium doubled/space-dropped PDF outline titles against clean HTML headings."""
    try:
        import pymupdf
    except ImportError:
        return 0

    def _ns(text: str) -> str:
        return re.sub(r"\s+", "", unicodedata.normalize("NFKC", text)).casefold()

    def _squeeze_math_dups(text: str) -> str:
        return re.sub(r"([a-z0-9])\1+", r"\1", text)

    doc = pymupdf.open(abs_out)
    tmp_path: str | None = None
    try:
        toc = doc.get_toc(simple=False)
        if not toc:
            return 0

        ns_headings = [(lvl, text, _ns(text)) for lvl, text in clean_headings]
        exact_by_ns: dict[str, str] = {}
        exact_by_sq: dict[str, tuple[int, str]] = {}
        for _, h_text, h_ns in ns_headings:
            if h_ns and h_ns not in exact_by_ns:
                exact_by_ns[h_ns] = h_text
            if len(h_ns) >= 15:
                h_sq = _squeeze_math_dups(h_ns)
                if h_sq not in exact_by_sq:
                    exact_by_sq[h_sq] = (len(h_ns), h_text)
        cursor = 0
        changed = 0
        for entry in toc:
            lvl = entry[0]
            raw_title = entry[1]
            norm_raw = re.sub(r"\s+", " ", raw_title).strip()
            ns_raw = _ns(norm_raw)
            dedup_raw = _collapse_run_dups(norm_raw)
            ns_dedup = _ns(dedup_raw)
            matched_text: str | None = None

            # Forward-window match against clean HTML headings in document order
            hi = min(len(ns_headings), cursor + 80)
            for idx in range(cursor, hi):
                h_lvl, h_text, h_ns = ns_headings[idx]
                if not h_ns:
                    continue
                if h_ns == ns_raw or h_ns == ns_dedup:
                    matched_text = h_text
                    cursor = idx + 1
                    break
                if h_lvl == lvl and len(h_ns) >= 15 and any(
                    abs(len(h_ns) - len(cand)) <= 3
                    and _squeeze_math_dups(h_ns) == _squeeze_math_dups(cand)
                    for cand in (ns_raw, ns_dedup)
                ):
                    matched_text = h_text
                    cursor = idx + 1
                    break
                # Chromium sometimes duplicates interior runs across line/node wraps:
                # verify doubled-substring reduction or exact prefix match with repeated text.
                if h_lvl == lvl and len(ns_raw) > len(h_ns) and h_ns in ns_raw:
                    parts = [p for p in ns_raw.split(h_ns) if p]
                    if all(len(p) >= 2 and p in h_ns for p in parts):
                        matched_text = h_text
                        cursor = idx + 1
                        break

            if matched_text is None:
                matched_text = exact_by_ns.get(ns_raw) or exact_by_ns.get(ns_dedup)
            if matched_text is None:
                for cand in (ns_raw, ns_dedup):
                    if len(cand) >= 15:
                        sq_hit = exact_by_sq.get(_squeeze_math_dups(cand))
                        if sq_hit is not None and abs(sq_hit[0] - len(cand)) <= 3:
                            matched_text = sq_hit[1]
                            break

            if (
                matched_text is None
                and dedup_raw != norm_raw
                and any(ch.isalpha() for ch in dedup_raw)
                and (len(dedup_raw) >= 6 or (" " in dedup_raw and len(dedup_raw) >= 4))
            ):
                matched_text = dedup_raw

            if matched_text is not None and matched_text != raw_title:
                entry[1] = matched_text
                changed += 1

        if changed:
            doc.set_toc(toc)
            orig_mode = os.stat(abs_out).st_mode & 0o777
            fd, tmp_path = tempfile.mkstemp(
                prefix=f".{Path(abs_out).name}.outline.",
                suffix=".tmp",
                dir=str(Path(abs_out).parent),
            )
            try:
                os.fchmod(fd, orig_mode)
            finally:
                os.close(fd)
            doc.save(tmp_path, garbage=0, deflate=False)
            doc.close()
            doc = None
            os.replace(tmp_path, abs_out)
            tmp_path = None
        return changed
    finally:
        if doc is not None:
            doc.close()
        if tmp_path is not None:
            try:
                os.unlink(tmp_path)
            except OSError:
                pass


def build_pdf(
    build_dir: str,
    output_pdf: str,
    lang: str | None = None,
    src_dir: str | None = None,
    chrome_json: str | None = None,
    ink_grain: bool = True,
    margin_rulers: bool = True,
) -> int:
    abs_build = os.path.abspath(build_dir)
    if not os.path.isdir(abs_build):
        print(f"build_pdf: missing HTML build directory {build_dir!r}", file=sys.stderr)
        return 1

    eff_src = os.path.abspath(src_dir) if src_dir else BOOK_SRC
    summary_path = os.path.join(eff_src, "SUMMARY.md")
    if not os.path.isfile(summary_path):
        print(f"build_pdf: missing SUMMARY.md at {summary_path}", file=sys.stderr)
        return 1

    chrome = _load_chrome(chrome_json, lang)
    meta = load_metadata(chrome)
    eff_lang = meta["language"]
    is_rtl = meta["dir"] == "rtl"

    plates_cfg = chrome.get("art_plates", DEFAULT_CHROME_EN["art_plates"])
    def_plates = DEFAULT_CHROME_EN["art_plates"]

    def _plate_labels(key: str) -> tuple[str, str]:
        fallback = def_plates.get(key, {}) if isinstance(def_plates, dict) else {}
        def_aria = str(fallback.get("aria", ""))
        def_alt = str(fallback.get("alt", ""))
        if isinstance(plates_cfg, dict) and isinstance(plates_cfg.get(key), dict):
            entry_p = plates_cfg[key]
            return str(entry_p.get("aria", def_aria)), str(entry_p.get("alt", def_alt))
        return def_aria, def_alt

    parts, spine = parse_summary(summary_path)
    parts_by_key = {p.key: p for p in parts}
    svg_seq = [0]
    body_blocks: list[str] = []
    chapter_metas: list[ChapterMeta] = []
    seen_part_keys: set[str] = set()

    for entry in spine:
        html_path = os.path.join(abs_build, entry.html_name)
        if not os.path.isfile(html_path):
            print(f"build_pdf: missing rendered chapter HTML {html_path}", file=sys.stderr)
            return 1
        if entry.part_key != "front" and entry.part_key not in seen_part_keys:
            seen_part_keys.add(entry.part_key)
            if entry.part_key in parts_by_key:
                body_blocks.append(build_part_divider_html(parts_by_key[entry.part_key], meta=meta, chrome=chrome))
        if entry.part_key in PART_ART_PLATES and entry.slug == f"{entry.part_key}-introduction":
            plate_file = PART_ART_PLATES[entry.part_key]
            if os.path.isfile(os.path.join(PLATES_DIR, plate_file)):
                plate_aria, plate_alt = _plate_labels(entry.part_key)
                body_blocks.append(
                    build_art_plate_html(plate_file, f"pdf-art-plate-{entry.part_key}", plate_aria, plate_alt)
                )
        chapter_html, ch_meta = convert_html_chapter(html_path, entry, svg_seq, src_dir=eff_src, chrome=chrome)
        chapter_metas.append(ch_meta)
        body_blocks.append(chapter_html)

    cover_fonts_head = build_cover_font_head(abs_build)
    locale_css = build_locale_css(eff_lang, is_rtl, chrome)
    dynamic_page_css = build_dynamic_page_css(chapter_metas, lang=eff_lang, is_rtl=is_rtl, chrome=chrome)
    cover_svg = build_cover_svg(meta, chrome=chrome)

    op_aria, op_alt = _plate_labels("opening")
    opening_plate_html = build_art_plate_html("opening-plate.jpg", "pdf-art-plate-opening", op_aria, op_alt)
    title_page_html = build_title_page_html(meta, chrome=chrome)
    epigraph_html = build_epigraph_html(meta, chrome=chrome)
    pr_aria, pr_alt = _plate_labels("presentation")
    presentation_plate_html = build_art_plate_html(
        "presentation-plate.jpg", "pdf-art-plate-presentation", pr_aria, pr_alt
    )
    presentation_html = build_presentation_html(meta, chrome=chrome)
    cl_aria, cl_alt = _plate_labels("closing")
    closing_plate_html = build_art_plate_html("closing-plate.jpg", "pdf-art-plate-closing", cl_aria, cl_alt)
    back_cover_svg = build_back_cover_svg(meta, chrome=chrome)

    cov_aria = str(chrome.get("cover", {}).get("aria_label", "Cover"))
    bc_aria = str(chrome.get("back_cover", {}).get("aria_label", "Back cover"))
    dir_attr = f' dir="{xml_escape_attr(meta["dir"])}"' if is_rtl else ""

    joined_body = "\n".join(body_blocks)
    expected_dests = (
        ["front-epigraph", "front-presentation"]
        + [f"doc-{e.slug}" for e in spine]
        + [f"part-{p.key}" for p in parts if p.key != "front"]
    )

    def compose_doc(page_numbers: dict[str, int] | None) -> str:
        return (
            "<!DOCTYPE html>\n"
            f'<html lang="{xml_escape_attr(eff_lang)}"{dir_attr}>\n'
            "<head>\n"
            '  <meta charset="utf-8" />\n'
            f'  <title>{xml_escape_text(meta["title"])}</title>\n'
            f'  <meta name="author" content="{xml_escape_attr(meta["author"])}" />\n'
            + (f"{cover_fonts_head}\n" if cover_fonts_head else "")
            + f'  <style>\n{PDF_CSS}\n{locale_css}\n{dynamic_page_css}\n  </style>\n'
            "</head>\n"
            "<body>\n"
            f'  <section class="pdf-cover" aria-label="{xml_escape_attr(cov_aria)}">\n'
            f'{cover_svg}\n'
            "  </section>\n"
            f'{opening_plate_html}\n'
            f'{title_page_html}\n'
            f'{epigraph_html}\n'
            f'{build_toc_html(parts, page_numbers=page_numbers, chrome=chrome)}\n'
            f'{presentation_html}\n'
            f'{presentation_plate_html}\n'
            + joined_body
            + f"\n{closing_plate_html}"
            + f'\n  <section class="pdf-back-cover" aria-label="{xml_escape_attr(bc_aria)}">\n'
            f'{back_cover_svg}\n'
            "  </section>\n"
            "</body>\n</html>\n"
        )

    abs_out = os.path.abspath(output_pdf)
    os.makedirs(os.path.dirname(abs_out), exist_ok=True)
    # Keep temp HTML, Chrome profile, and temp PDF inside abs_build so Snap Chromium confinement works cleanly.
    tmp_html = os.path.join(abs_build, "_print_edition.html")
    tmp_profile = os.path.join(abs_build, "_chrome_profile")
    tmp_pdf = os.path.join(abs_build, "_stochology.pdf.tmp")

    browser = find_chromium_binary()
    shutil.rmtree(tmp_profile, ignore_errors=True)
    final_doc_html = ""
    try:
        # Pass 1: print with 4-digit placeholders so TOC height is pre-reserved, then extract page map.
        _run_chromium_print(browser, compose_doc(None), tmp_html, tmp_profile, tmp_pdf)
        dest_pages = extract_pdf_dest_pages(tmp_pdf)
        missing = [k for k in expected_dests if k not in dest_pages]
        if missing:
            raise ValueError(f"Missing PDF destinations after pass 1: {missing[:10]}")

        # Pass 2 (+ Pass 3 max): inject page numbers and verify fixed-point convergence.
        final_dest_pages = dest_pages
        for attempt in (2, 3):
            current_map = {k: dest_pages[k] for k in expected_dests}
            final_doc_html = compose_doc(current_map)
            _run_chromium_print(browser, final_doc_html, tmp_html, tmp_profile, tmp_pdf)
            verified = extract_pdf_dest_pages(tmp_pdf)
            missing_v = [k for k in expected_dests if k not in verified]
            if missing_v:
                raise ValueError(f"Missing PDF destinations after pass {attempt}: {missing_v[:10]}")
            next_map = {k: verified[k] for k in expected_dests}
            final_dest_pages = verified
            if next_map == current_map:
                break
            if attempt == 3:
                diffs = [
                    (k, current_map[k], next_map[k])
                    for k in expected_dests
                    if current_map[k] != next_map[k]
                ]
                raise ValueError(f"TOC page numbers did not converge within 3 passes: {diffs[:8]}")
            dest_pages = verified

        try:
            os.replace(tmp_pdf, abs_out)
        except OSError as exc:
            if exc.errno != 18:
                raise
            shutil.copy2(tmp_pdf, abs_out)
            os.remove(tmp_pdf)
    finally:
        for artifact in (tmp_html, tmp_pdf):
            if os.path.exists(artifact):
                os.remove(artifact)
        if os.path.exists(tmp_profile):
            shutil.rmtree(tmp_profile, ignore_errors=True)

    ruler_note = ""
    if margin_rulers:
        with open(abs_out, "rb") as fh:
            _, _, _, pmap = _load_pdf_catalog_and_pages(fh.read(), abs_out)
        excluded_pages, chapter_index, book_index = compute_pdf_ruler_plan(
            final_dest_pages,
            len(pmap),
            parts,
            spine,
            has_presentation_plate=bool(presentation_plate_html),
        )
        r_pages, r_book = _apply_margin_rulers(
            abs_out,
            excluded_pages=excluded_pages,
            chapter_index=chapter_index,
            book_index=book_index,
            is_rtl=is_rtl,
        )
        ruler_note = f", margin-rulers {r_pages}p ({r_book}p book)"

    grain_note = ""
    if ink_grain:
        g_pages, g_wpx, g_hpx, g_kb = _apply_ink_economy_grain(abs_out)
        grain_note = f", ink-grain {INK_GRAIN_DPI}dpi {g_wpx}x{g_hpx}px ({g_kb:.1f} KiB) on {g_pages}p"

    outline_fixed = _normalize_pdf_outline(abs_out, _extract_clean_html_headings(final_doc_html))
    outline_note = f", outline-norm {outline_fixed}" if outline_fixed else ""
    size_kb = _compact_pdf_lossless(abs_out)
    pages, size_kb = validate_pdf(abs_out, min_pages=len(spine))
    print(
        f"pdf: built {output_pdf} ({eff_lang}, {len(spine)} spine sections, {svg_seq[0]} scoped inline SVGs, "
        f"{pages} pages, {size_kb:.1f} KiB{ruler_note}{grain_note}{outline_note})"
    )
    return 0


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(
        description="Build a Stochology PDF edition from an mdBook HTML build directory."
    )
    parser.add_argument("build_dir", nargs="?", default=os.path.join(ROOT, "book"))
    parser.add_argument("output_pdf", nargs="?", default=None)
    parser.add_argument("--lang", default=None, help="Target language code (e.g. en, pt-BR, ar, zh-CN)")
    parser.add_argument("--src-dir", default=None, help="Markdown source directory containing SUMMARY.md and figures/")
    parser.add_argument("--chrome-json", default=None, help="Path to localized chrome JSON file")
    parser.add_argument(
        "--no-ink-grain",
        action="store_true",
        help="Disable universal 600 DPI blue-noise ink-economy micro-granulation.",
    )
    parser.add_argument(
        "--no-margin-rulers",
        action="store_true",
        help="Disable inner 0-to-1 chapter and outer 0-to-1 all-chapters (Ch. 00..104) margin rulers.",
    )
    args = parser.parse_args(argv[1:])

    output_pdf = args.output_pdf if args.output_pdf else os.path.join(args.build_dir, "stochology.pdf")
    return build_pdf(
        args.build_dir,
        output_pdf,
        lang=args.lang,
        src_dir=args.src_dir,
        chrome_json=args.chrome_json,
        ink_grain=not args.no_ink_grain,
        margin_rulers=not args.no_margin_rulers,
    )


if __name__ == "__main__":
    sys.exit(main(sys.argv))
