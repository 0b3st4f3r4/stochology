#!/usr/bin/env python3
"""Structural checks for the Stochology manuscript.

Implements the checks of AGENTS.md section V that read the sources: apparatus,
spine, links (files and #anchors), figures, table B.1 parity, ledger parity and
citation parity (surname and year on one Appendix C entry), numeral census,
contents parity, concordance (§V-9), guard-site cardinality (§V-10), and seven
readings §V does not name but the text admits: math integrity (a display or inline
span that never closes, a subscript that markdown would read as emphasis), notation
(one symbol spelled one way), attribution (an author-year call that cannot be
resolved to one Appendix C entry), falsifier parity (each collapse proposition
carries the condition under which it fails), concordance polarity (§V-9 matches a
substring, so a sentence that negates the canonical string would pass it),
collapse refutation (a stated proposition that says nothing about what would
refute it) and guard footing (seven sites derived from the wrong inventory of
transits, against §V-10(e)). Check §V-8 — the published surface — reads the HTML
mdbook builds, so it lives in surface.py and runs in the render job. Five further
readings are advisory and print rather than fail: orphan bibliography entries,
symbols first set inside a display block, near-duplicate sentences across chapters,
cross-references that name no title they could mean, and notation drift that
renders identically.

A gate may catch a defect the manuscript has not repaired yet. DECLARED_OPEN names
each such site by the key the gate would have used, so the gate prints it and fails
only on what is not declared; a declaration covers one site (a second occurrence
fails) and an entry whose defect is gone is reported as stale.

There is nothing to compile here: the repository is prose plus figures, and every
gate below is a reading of the text. Exit code 0 means no gate failed; the
numeral census only reports.
"""

from __future__ import annotations

import argparse
import bisect
import functools
import glob
import html
import itertools
import os
import re
import sys
import unicodedata
import urllib.parse
from collections import Counter

import tomllib

_CHECKS_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(_CHECKS_DIR))

with open(os.path.join(_CHECKS_DIR, "gates.toml"), "rb") as _gates_f:
    _GATES = tomllib.load(_gates_f)["structure"]
with open(os.path.join(_CHECKS_DIR, "publishing.toml"), "rb") as _pub_f:
    _PUB = tomllib.load(_pub_f)
_RECON_PATH = os.path.join(_CHECKS_DIR, "reconstruction.toml")
if os.path.isfile(_RECON_PATH):
    with open(_RECON_PATH, "rb") as _recon_f:
        _RECON = tomllib.load(_recon_f)
else:
    _RECON = {}

VALID_LAYOUTS = ("legacy-105", "canonical-64")
_LAYOUT_OVERRIDE: str | None = None

ROOT_DOCS = list(_GATES["root_docs"])

failures: list[str] = []


def active_layout() -> str:
    """Return the active corpus layout ('legacy-105' or 'canonical-64')."""
    layout = _LAYOUT_OVERRIDE
    if layout is None:
        layout = _RECON.get("corpus", {}).get("active_layout", "legacy-105")
    if layout not in VALID_LAYOUTS:
        raise ValueError(f"invalid layout {layout!r}; expected one of {VALID_LAYOUTS}")
    return layout


def reset_state(root: str | None = None, layout: str | None = None) -> None:
    """Reset module root, layout override, mutable findings state, and all caches."""
    global ROOT, _LAYOUT_OVERRIDE
    if root is not None:
        ROOT = os.path.abspath(root)
    if layout is not None and layout not in VALID_LAYOUTS:
        raise ValueError(f"invalid layout {layout!r}; expected one of {VALID_LAYOUTS}")
    _LAYOUT_OVERRIDE = layout
    failures.clear()
    _anchor_cache.clear()
    declared_seen.clear()
    for cached_fn in (
        read,
        book_files,
        _line_starts,
        _sub_patterns,
        chapter_files,
        _parse_part_v_quotes,
        bibliography,
        has_entry,
        _parsed_citations,
        collapsed,
        parse_b1_rows,
        bibliography_keys,
    ):
        cached_fn.cache_clear()


def rel(path: str) -> str:
    return os.path.relpath(path, ROOT)


@functools.cache
def read(path: str) -> str:
    with open(path, encoding="utf-8") as handle:
        return handle.read()


@functools.cache
def book_files(pattern: str = "book-src/*.md") -> tuple[str, ...]:
    return tuple(sorted(glob.glob(os.path.join(ROOT, pattern))))


def fail(gate: str, detail: str) -> None:
    failures.append(f"[{gate}] {detail}")


# ---------------------------------------------------------------- 1. apparatus

APPARATUS = [(re.compile(entry["pattern"]), entry["label"]) for entry in _GATES["apparatus"]]

FENCE = re.compile(r"^```.*?^```", re.DOTALL | re.MULTILINE)
SVG_BLOCK = re.compile(r"<svg\b.*?</svg>", re.DOTALL)
HTML_BLOCK = re.compile(r"<figure\b.*?</figure>", re.DOTALL)
DISPLAY_BLOCK = re.compile(r"\$\$.*?\$\$", re.DOTALL)
INLINE_SPAN = re.compile(r"\$[^$]+\$", re.DOTALL)


def blank_lines(match: re.Match) -> str:
    """Remove a match but keep its newlines, so line numbers survive."""
    return "\n" * match.group(0).count("\n")


def _blank_chars(match: re.Match) -> str:
    return " " * len(match.group(0))


@functools.cache
def _line_starts(text: str) -> tuple[int, ...]:
    starts: list[int] = []
    idx = text.find("\n")
    while idx != -1:
        starts.append(idx)
        idx = text.find("\n", idx + 1)
    return tuple(starts)


def _line_no(text: str, pos: int) -> int:
    return bisect.bisect_left(_line_starts(text), pos) + 1


@functools.cache
def _sub_patterns(text: str, patterns: tuple[re.Pattern[str], ...], repl=blank_lines) -> str:
    for pattern in patterns:
        text = pattern.sub(repl, text)
    return text


def check_apparatus() -> None:
    targets = list(book_files())
    targets += [os.path.join(ROOT, name) for name in ROOT_DOCS]
    for path in targets:
        text = read(path)
        for line_no, line in enumerate(text.splitlines(), 1):
            for pattern, label in APPARATUS:
                if pattern.search(line):
                    fail("apparatus", f"{rel(path)}:{line_no}: {label} -> {line.strip()[:90]}")
        for block in FENCE.findall(text):
            if re.search(r"^\s*\$\s|exit code:?\s*\d|^\s*=== ", block, re.MULTILINE):
                fail("apparatus", f"{rel(path)}: fenced block presenting program output")


# ------------------------------------------------------------------- 2. spine

def numbered_block(text: str, heading: str) -> int:
    start = text.find(heading)
    if start < 0:
        return -1
    count = 0
    seen = False
    for line in text[start + len(heading):].splitlines():
        if re.match(r"\s*\d+\.\s", line):
            count += 1
            seen = True
        elif seen and not line.strip():
            break
    return count


CHAPTER_FILE_RE = re.compile(r"^(\d{2,3})-.*\.md$")


@functools.cache
def chapter_files() -> tuple[str, ...]:
    return tuple(
        path for path in book_files("book-src/*.md")
        if CHAPTER_FILE_RE.match(os.path.basename(path))
    )


def _chapter_prefix(path: str) -> str:
    m = CHAPTER_FILE_RE.match(os.path.basename(path))
    return m.group(1) if m else ""


_FORMAL_NOTE_HEADING = re.compile(r"^## Formal Note(?:\s|$)", re.MULTILINE)
_BRIDGE_HEADING = re.compile(r"^## Bridge(?:\s|$)", re.MULTILINE)
_OUTCOMES_HEADING = re.compile(r"^## By the end of this chapter you can\b", re.MULTILINE)
_EXERCISES_HEADING = re.compile(r"^## Exercises\b", re.MULTILINE)
_STRAY_QUOTIENT_RE = re.compile(r"^>\s*(?:Meta-Quotient|Quotient)\s", re.MULTILINE)
_EPIGRAPH_RE = re.compile(r"^>\s+\S")


def _check_canonical_spine() -> None:
    epilogue_name = _RECON.get("canonical_64", {}).get("epilogue", "65-epilogue.md")
    for path in chapter_files():
        number = _chapter_prefix(path)
        ch_num = int(number)
        if number == "00":
            continue
        text = read(path)
        scan_text = FENCE.sub(blank_lines, text)
        first_nonempty = next((line for line in text.splitlines() if line.strip()), "")
        if ch_num == 65:
            if os.path.basename(path) != epilogue_name:
                fail("spine", f"{rel(path)}: expected epilogue filename '{epilogue_name}'")
            if text.lstrip().startswith("<!--"):
                fail("spine", f"{rel(path)}: begins with HTML comment marker '<!--'")
            if not first_nonempty.startswith("# "):
                fail("spine", f"{rel(path)}: first non-empty line must open with '# '")
            bridges = len(_BRIDGE_HEADING.findall(scan_text))
            if bridges != 0:
                fail("spine", f"{rel(path)}: {bridges} bridge sections, expected 0 on epilogue")
            if _OUTCOMES_HEADING.search(scan_text):
                fail("spine", f"{rel(path)}: learning-outcomes heading retired in canonical-64")
            if _EXERCISES_HEADING.search(scan_text):
                fail("spine", f"{rel(path)}: Exercises section retired; the interactive companion owns exercises")
            continue
        if ch_num > 65:
            fail("spine", f"{rel(path)}: chapter number {number} exceeds canonical-64 range (01-64, epilogue 65)")
            continue
        if text.lstrip().startswith("<!--"):
            fail("spine", f"{rel(path)}: begins with HTML comment marker '<!--'")
        if not first_nonempty.startswith("# "):
            fail("spine", f"{rel(path)}: first non-empty line must open with '# '")
        first_h2 = re.search(r"^##\s", scan_text, re.MULTILINE)
        preamble = scan_text[:first_h2.start()] if first_h2 else scan_text
        if not any(
            _EPIGRAPH_RE.match(line) and not _STRAY_QUOTIENT_RE.match(line)
            for line in preamble.splitlines()
        ):
            fail("spine", f"{rel(path)}: missing epigraphic '> ' blockquote before first '## ' heading")
        if _STRAY_QUOTIENT_RE.search(scan_text):
            fail("spine", f"{rel(path)}: chapters 01-64 must not carry '> Quotient ' or '> Meta-Quotient ' blockquotes")
        if _OUTCOMES_HEADING.search(scan_text):
            fail("spine", f"{rel(path)}: learning-outcomes heading retired in canonical-64")
        if _EXERCISES_HEADING.search(scan_text):
            fail("spine", f"{rel(path)}: Exercises section retired; the interactive companion owns exercises")
        formal_notes = list(_FORMAL_NOTE_HEADING.finditer(scan_text))
        if len(formal_notes) > 1:
            fail("spine", f"{rel(path)}: {len(formal_notes)} '## Formal Note' sections, expected at most 1")
        bridges = list(_BRIDGE_HEADING.finditer(scan_text))
        if len(bridges) != 1:
            fail("spine", f"{rel(path)}: {len(bridges)} bridge sections, expected 1")
        elif formal_notes and formal_notes[0].start() >= bridges[0].start():
            fail("spine", f"{rel(path)}: '## Formal Note' must appear strictly before '## Bridge'")


def check_spine() -> None:
    if active_layout() == "canonical-64":
        _check_canonical_spine()
        return
    for path in chapter_files():
        number = _chapter_prefix(path)
        if number == "00":
            continue
        text = read(path)
        bridges = text.count("## Bridge")
        if bridges != 1:
            fail("spine", f"{rel(path)}: {bridges} bridge sections, expected 1")
        outcomes = numbered_block(text, "## By the end of this chapter you can")
        if outcomes != 3:
            fail("spine", f"{rel(path)}: {outcomes} outcomes, expected 3")
        if "## Exercises" in text:
            fail("spine", f"{rel(path)}: Exercises section retired; the interactive companion owns exercises")


def check_two_layer_hygiene() -> None:
    """Reject internal-symbol and legacy-quotient leaks before '## Formal Note' in canonical-64."""
    if active_layout() != "canonical-64":
        return
    hygiene = _RECON.get("canonical_64", {}).get("prose_hygiene_pending", {})
    tokens = tuple(hygiene.get("forbidden_main_prose_tokens", ()))
    regexes = [(raw, re.compile(raw)) for raw in hygiene.get("forbidden_main_prose_regexes", ())]
    if not tokens and not regexes:
        return
    for path in chapter_files():
        ch_num = int(_chapter_prefix(path))
        if not (0 <= ch_num <= 65):
            continue
        cleaned = _sub_patterns(read(path), (FENCE, SVG_BLOCK))
        formal_note = _FORMAL_NOTE_HEADING.search(cleaned)
        main_prose = cleaned[:formal_note.start()] if formal_note else cleaned
        for token in tokens:
            for match in re.finditer(re.escape(token), main_prose):
                line_no = _line_no(main_prose, match.start())
                fail("two-layer-hygiene", f"{rel(path)}:{line_no}: forbidden main-prose token {token!r}")
        for raw, pattern in regexes:
            for match in pattern.finditer(main_prose):
                line_no = _line_no(main_prose, match.start())
                fail(
                    "two-layer-hygiene",
                    f"{rel(path)}:{line_no}: forbidden main-prose pattern {raw!r} matched {match.group(0)!r}",
                )


# ------------------------------------------------------------------- 3. links

LINK = re.compile(r"\[[^\]]*\]\(([^)\s]+)\)")
HEADING = re.compile(r"^(#{1,6})\s+(.*?)\s*#*\s*$", re.MULTILINE)
HTML_ID = re.compile(r"""\bid=["']([^"']+)["']""")


def heading_slug(heading: str) -> str:
    """The id mdbook gives a heading: its text lowercased, whitespace to '-',
    everything but alphanumerics, '_' and '-' dropped. Checked against the
    rendered book, where it reproduces every heading id."""
    text = re.sub(r"!?\[([^\]]*)\]\([^)]*\)", r"\1", heading)
    text = re.sub(r"<[^>]+>", "", text)
    text = html.unescape(text.replace("`", "").replace("*", ""))
    slug = []
    for char in text.strip().lower():
        if char.isalnum() or char in "_-":
            slug.append(char)
        elif char.isspace():
            slug.append("-")
    return "".join(slug)


_anchor_cache: dict[str, set[str]] = {}


def anchors(path: str) -> set[str]:
    """Every fragment a link may target in a file: heading ids, with mdbook's
    -1, -2 suffixes on repeats, plus explicit HTML id attributes."""
    if path not in _anchor_cache:
        text = FENCE.sub("", read(path))
        found: set[str] = set(HTML_ID.findall(text))
        repeats: Counter = Counter()
        for match in HEADING.finditer(text):
            slug = heading_slug(match.group(2))
            found.add(slug if repeats[slug] == 0 else f"{slug}-{repeats[slug]}")
            repeats[slug] += 1
        _anchor_cache[path] = found
    return _anchor_cache[path]


def check_links() -> None:
    targets = list(book_files())
    targets += [os.path.join(ROOT, name) for name in ROOT_DOCS]
    for path in targets:
        for match in LINK.finditer(read(path)):
            target, _, fragment = match.group(1).partition("#")
            if target.startswith(("http:", "https:", "mailto:")):
                continue
            if target:
                resolved = os.path.normpath(
                    os.path.join(os.path.dirname(path), urllib.parse.unquote(target))
                )
                if not os.path.exists(resolved):
                    fail("links", f"{rel(path)}: {target} does not resolve")
                    continue
            else:
                resolved = path
            if not fragment or not resolved.endswith(".md"):
                continue
            if urllib.parse.unquote(fragment) not in anchors(resolved):
                fail("links", f"{rel(path)}: #{fragment} names no heading or id in {rel(resolved)}")
        if path.startswith(os.path.join(ROOT, "book-src") + os.sep):
            text_no_code = FENCE.sub("", read(path))
            for match in re.finditer(
                r"""\bhref\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s"'=<>`]+))""",
                text_no_code,
                re.IGNORECASE,
            ):
                raw = next(g for g in match.groups() if g is not None).strip()
                target, _, fragment = raw.partition("#")
                scheme = target.lower()
                if scheme.startswith(("http:", "https:", "mailto:")):
                    continue
                if scheme.startswith(("javascript:", "data:", "vbscript:")):
                    fail("links", f"{rel(path)}: disallowed href scheme {raw}")
                    continue
                if target:
                    resolved = os.path.normpath(
                        os.path.join(os.path.dirname(path), urllib.parse.unquote(target))
                    )
                    md_alt = re.sub(r"\.html$", ".md", resolved)
                    if os.path.isfile(resolved):
                        anchor_src = resolved
                    elif os.path.isfile(md_alt):
                        anchor_src = md_alt
                    else:
                        fail("links", f"{rel(path)}: href={target} does not resolve")
                        continue
                else:
                    anchor_src = path
                if not fragment or not anchor_src.endswith(".md"):
                    continue
                if urllib.parse.unquote(fragment) not in anchors(anchor_src):
                    fail(
                        "links",
                        f"{rel(path)}: href #{fragment} names no heading or id in {rel(anchor_src)}",
                    )


# ----------------------------------------------------------------- 4. figures

def check_figures() -> None:
    on_disk = {
        os.path.basename(p) for p in glob.glob(os.path.join(ROOT, "book-src/figures/*"))
    }
    referenced: set[str] = set()
    for path in book_files():
        referenced |= set(re.findall(r"figures/([^)\s\"']+)", read(path)))
    for name in sorted(on_disk - referenced):
        fail("figures", f"figures/{name} is referenced by no chapter")
    for name in sorted(referenced - on_disk):
        fail("figures", f"figures/{name} is referenced but absent")


# ------------------------------------------------------------ 5. table B.1

ROMAN = dict(_GATES["roman_to_stratum"])
B0A_ROW = re.compile(r"^\| `(S0R[1-5])` \| (\d+) \| `S0` \| `Δ` \|")
META_BLOCKQUOTE = re.compile(
    r"> Meta-Quotient `(S0R[1-5])` of Part V · Stratum 0 \(`Δ`\) · Chapter (\d+) · "
    r"Regime `([^`]*)` · Signatures `([^`]*)` · Fiber `(\d+)` stratum-triples? \(`(\d+)` end-to-end, `(\d+)` contiguous\)"
)
B1_ROW = re.compile(r"^\| `(S[1-7]R[1-5])` \| (\d+) \| `(S[1-7])` \| `(T[1-7])` \|")
BLOCKQUOTE = re.compile(
    r"> Quotient `(S[1-7]R[1-5])` of Part V · Stratum ([IVX]+) \(`(T[1-7])\*`\) · Chapter (\d+) · "
    r"Regime `([^`]*)` · Signatures `([^`]*)` · Fiber `(\d+)` triples? \(`(\d+)` endogenous, `(\d+)` exogenous\)"
)
_REGIME_EXPECTED_SIGS = {
    "Trans-Triadic Keystone": ["(1,1,1)"],
    "Governance Axial Exposure": ["(1,2,0)", "(2,1,0)"],
    "Vital Axial Exposure": ["(1,0,2)", "(2,0,1)"],
    "Epistemic Axial Exposure": ["(0,1,2)", "(0,2,1)"],
    "Pure Epistemic Concentration": ["(3,0,0)"],
}
_REGIME_EXPECTED_FIBER = {
    "Trans-Triadic Keystone": 12,
    "Governance Axial Exposure": 9,
    "Vital Axial Exposure": 9,
    "Epistemic Axial Exposure": 4,
    "Pure Epistemic Concentration": 1,
}


def _norm_sigs(text: str) -> tuple[str, ...]:
    return tuple(sorted(f"({m.group(1)},{m.group(2)},{m.group(3)})" for m in re.finditer(r"\((\d),\s*(\d),\s*(\d)\)", text)))


@functools.cache
def _parse_part_v_quotes() -> tuple[
    list[str],
    dict[str, tuple[str, tuple[str, str, str, str, tuple[str, ...], str, str, str], int, re.Match | None]],
    dict[str, tuple[str, int, re.Match | None]],
    dict[str, tuple[str, tuple[str, str, str, tuple[str, ...], str, str, str]]],
]:
    forbidden_91_104: list[str] = []
    chapters: dict[str, tuple[str, tuple[str, str, str, str, tuple[str, ...], str, str, str], int, re.Match | None]] = {}
    by_ch_num: dict[str, tuple[str, int, re.Match | None]] = {}
    meta_chapters: dict[str, tuple[str, tuple[str, str, str, tuple[str, ...], str, str, str]]] = {}
    for path in chapter_files():
        ch_str = _chapter_prefix(path)
        ch_num = int(ch_str)
        content = read(path)
        if 91 <= ch_num <= 104:
            if re.search(r"^>\s*(?:Meta-Quotient|Quotient|Layer\s+\d+\s+of\s+Part\s+V)\b", content, re.MULTILINE):
                forbidden_91_104.append(rel(path))
            continue
        if 51 <= ch_num <= 55:
            m_lines = [line for line in content.splitlines() if line.startswith("> Meta-Quotient ")]
            if len(m_lines) != 1:
                fail("b1", f"{rel(path)}: {len(m_lines)} '> Meta-Quotient' blockquotes, expected 1")
                continue
            mm = META_BLOCKQUOTE.search(m_lines[0])
            if not mm:
                fail("b1", f"{rel(path)}: blockquote does not parse as a Meta-Quotient line")
                continue
            meta_chapters[mm.group(1)] = (
                path,
                (
                    mm.group(2),
                    "Δ",
                    mm.group(3).strip(),
                    _norm_sigs(mm.group(4)),
                    mm.group(5),
                    mm.group(6),
                    mm.group(7),
                ),
            )
            continue
        if not (56 <= ch_num <= 90):
            continue
        q_lines = [line for line in content.splitlines() if line.startswith("> Quotient ")]
        first_match = BLOCKQUOTE.search(q_lines[0]) if len(q_lines) == 1 else None
        by_ch_num[ch_str] = (path, len(q_lines), first_match)
        for match in BLOCKQUOTE.finditer(content):
            chapters[match.group(1)] = (
                path,
                (
                    match.group(4),
                    ROMAN[match.group(2)],
                    match.group(3),
                    match.group(5).strip(),
                    _norm_sigs(match.group(6)),
                    match.group(7),
                    match.group(8),
                    match.group(9),
                ),
                len(q_lines),
                first_match,
            )
    return forbidden_91_104, chapters, by_ch_num, meta_chapters


def parse_b0a_rows() -> dict[str, tuple[str, str, str, tuple[str, ...], str, str, str]]:
    rows: dict[str, tuple[str, str, str, tuple[str, ...], str, str, str]] = {}
    path = os.path.join(ROOT, "book-src/appendix-b-architecture-verification.md")
    for line in read(path).splitlines():
        match = B0A_ROW.match(line)
        if not match:
            continue
        cells = [cell.strip() for cell in line.strip("|").split("|")]
        e2e_ctg = re.search(r"(\d+)\s*/\s*(\d+)", cells[8])
        if not e2e_ctg:
            fail("b1", f"Table B.0a {match.group(1)}: malformed E2E/Contig column {cells[8]!r}")
            continue
        rows[match.group(1)] = (
            match.group(2),
            "Δ",
            cells[4].strip(),
            _norm_sigs(cells[5]),
            cells[6].strip("` "),
            e2e_ctg.group(1),
            e2e_ctg.group(2),
        )
    return rows


def _stray_canonical_quotients() -> list[str]:
    bad: list[str] = []
    for path in chapter_files():
        if not (0 <= int(_chapter_prefix(path)) <= 65):
            continue
        scan_text = FENCE.sub(blank_lines, read(path))
        if _STRAY_QUOTIENT_RE.search(scan_text):
            bad.append(rel(path))
    return bad


def check_b1() -> None:
    b0a = parse_b0a_rows()
    if len(b0a) != 5:
        fail("b1", f"table B.0a has {len(b0a)} rows, expected 5")

    rows = parse_b1_rows()
    table: dict[str, tuple[str, str, str, str, tuple[str, ...], str, str, str]] = {}
    for code, row in rows.items():
        if row["_malformed_fb"] is not None:
            fail("b1", f"{code}: malformed fiber column {row['_malformed_fb']!r}")
            continue
        table[code] = (
            row["chapter"],
            row["stratum"],
            row["anchor"],
            row["regime"],
            row["signatures"],
            str(row["fiber"]),
            str(row["endo"]),
            str(row["exo"]),
        )
    if len(table) != 35:
        fail("b1", f"table has {len(table)} rows, expected 35")

    if active_layout() == "canonical-64":
        total_b0a_fiber = 0
        for code, row_val in sorted(b0a.items()):
            _ch, _delta, reg, sigs, fiber_s, _e2e, _ctg = row_val
            if reg not in _REGIME_EXPECTED_FIBER:
                fail("b1", f"{code}: unknown regime {reg!r}")
                continue
            if sigs != tuple(_REGIME_EXPECTED_SIGS[reg]):
                fail("b1", f"{code}: signatures {sigs} != expected {_REGIME_EXPECTED_SIGS[reg]}")
            if not fiber_s.isdigit():
                fail("b1", f"{code}: malformed fiber value {fiber_s!r}")
                continue
            fiber = int(fiber_s)
            if fiber != _REGIME_EXPECTED_FIBER[reg]:
                fail("b1", f"{code}: fiber {fiber} != expected {_REGIME_EXPECTED_FIBER[reg]}")
            total_b0a_fiber += fiber
        if total_b0a_fiber != 35:
            fail("b1", f"table B.0a total fiber {total_b0a_fiber}, expected 35")
        for bad_rel in _stray_canonical_quotients():
            fail("b1", f"{bad_rel}: canonical-64 chapters 00-65 must not carry a '> Quotient ' or '> Meta-Quotient ' blockquote")
        return

    forbidden_91_104, quoted_info, _, meta_quoted = _parse_part_v_quotes()
    for bad_rel in forbidden_91_104:
        fail("b1", f"{bad_rel}: Chapters 91-104 must not carry a Part V Meta-Quotient, Quotient, or Layer blockquote")

    for code, row_val in sorted(b0a.items()):
        if code not in meta_quoted:
            fail("b1", f"{code}: missing Meta-Quotient blockquote in chapter {row_val[0]}")
            continue
        if meta_quoted[code][1] != row_val:
            fail("b1", f"{code}: table B.0a {row_val} != blockquote {meta_quoted[code][1]}")

    quoted = {code: info[1] for code, info in quoted_info.items()}
    for code, row_val in sorted(table.items()):
        if code not in quoted:
            fail("b1", f"{code}: missing Quotient blockquote in chapter {row_val[0]}")
            continue
        if quoted[code] != row_val:
            fail("b1", f"{code}: table {row_val} != blockquote {quoted[code]}")


# ----------------------------------------------------------- 6. ledger parity

# An entry is a bold author key followed by the first parenthesis that carries a
# year: "- **Surname, X., & Other, Y.** (2004)." or, for edited volumes,
# "- **Surname, X.** (Eds.). (2008).". Entries dated only by era (c. 400 BCE) or
# by a law report have no four-digit year and cannot be cited by one.
BIB_ENTRY = re.compile(
    r"^- \*\*(.+?)\*\*(?: \(Eds?\.\)\.)? \(([^)]*\d{4}[^)]*)\)", re.MULTILINE
)


def fold(text: str) -> str:
    """Accent-insensitive form, so 'Holmström' in prose meets 'Holmström' in a key
    whichever normalisation either file was saved in."""
    return unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()


@functools.lru_cache(maxsize=1)
def bibliography() -> list[tuple[str, set[str]]]:
    text = read(os.path.join(ROOT, "book-src/appendix-c-sources.md"))
    return [(fold(key), set(re.findall(r"\d{4}", years))) for key, years in BIB_ENTRY.findall(text)]


@functools.cache
def has_entry(surname: str, year: str) -> bool:
    """True when one entry carries both the surname, as a whole word of its
    author key, and the year. A surname elsewhere in the file and a year on a
    different entry do not add up to a source."""
    name = fold(re.sub(r"['’]s$", "", surname))
    word = re.compile(r"(?<![A-Za-z])" + re.escape(name) + r"(?![a-z])")
    return any(year in years and word.search(key) for key, years in bibliography())


def check_ledger() -> None:
    ledger = read(os.path.join(ROOT, "book-src/appendix-d-claim-ledger.md"))
    rows = 0
    for line in ledger.splitlines():
        if not line.startswith("| ") or line.startswith(("| :", "| Claim")):
            continue
        cells = [cell.strip() for cell in line.strip("|").split("|")]
        if len(cells) < 2:
            continue
        rows += 1
        source = cells[1]
        for surname, year in re.findall(r"([A-Z][A-Za-zÀ-ÿ'\-]+)[^;|]*?\((\d{4})", source):
            if not has_entry(surname, year):
                fail("ledger", f"row {rows}: {surname} ({year}) has no entry in Appendix C with that surname and year")
    if rows == 0:
        fail("ledger", "no claim rows found")


# ------------------------------------------------------- 6b. citation parity

# Every author-year citation in the prose must name an Appendix C entry that
# carries the same surname and the same year. Two forms are read:
#   narrative      Surname (2004), Surname's (2004), Surname et al. (2004),
#                  Surname and Other (2004), A, B and C (2004)
#   parenthetical  (Surname 2004), (Surname & Other 2004; Third et al. 1999)
# A narrative citation is satisfied when any capitalised word of its author run,
# or the word just before it, matches: "the Lighthill Report (1973)" names
# Lighthill, and "Kish weighting and Chao's (1984)" names Chao.

CITE_NAME = r"(?:Mc|Mac|De|Di|La|Le)?[A-ZÀ-Ý][a-zà-ÿ'’]+(?:-[A-ZÀ-Ý]?[a-zà-ÿ'’]+)*"
CITE_NARRATIVE = re.compile(
    r"(?:(" + CITE_NAME + r")\s+)?((?:" + CITE_NAME + r")(?:(?:,\s+" + CITE_NAME + r")*+,?\s+(?:and|&)\s+"
    + CITE_NAME + r"|\s+et al\.)?)(?:'s|’s)?\s+\((\d{4})[a-z]?(?:[,;][^)]*)?\)"
)
CITE_GROUP = re.compile(r"\(([^()]*\d{4}[^()]*)\)")
CITE_ITEM = re.compile(r"^\s*(?:see |e\.g\.,? |cf\. )?(" + CITE_NAME + r")[^;]*?\s(\d{4})[a-z]?\s*$")
NOT_AUTHORS = {
    "Chapter", "Chapters", "Layer", "Layers", "Appendix", "Part", "Table", "Figure", "Section", "Stratum",
    "The", "A", "In", "On", "Of", "For", "See", "By", "At", "And", "Or", "If", "As",
    "January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December",
}
CITATION_EXEMPT = tuple(_GATES["citation_exempt"])


_CITATION_INLINE_MATH = re.compile(r"\$[^$\n]+\$")
_INLINE_WRAP_MATH = re.compile(r"\$[^$]*?\$", re.DOTALL)
_BACKTICK_SPAN = re.compile(r"`[^`]*`")
_MD_LINK_TARGET = re.compile(r"\]\([^)]*\)")
_CITE_NAME_RE = re.compile(CITE_NAME)
_CITE_YEAR_SUFFIX_RE = re.compile(r"\b(\d{4})([a-z])\b")
_STRAY_SUBSUP_RE = re.compile(r"(?<!\\)[_^]")
_MATHRM_BLOCK_RE = re.compile(r"\\mathrm\{[^{}]*\}")
_FALSIFIER_ORD_RES = {ordinal: re.compile(r"\$F\\_" + str(ordinal) + r"\$") for ordinal in range(1, 6)}
_NEG_CLAUSE_RE = re.compile(r"\b(not|never|cannot|n't)\b")
_DISPLAY_CMD_SUB_RE = re.compile(r"\\([A-Za-z]+)|\_\{?([A-Za-z][A-Za-z0-9]*)")
_DISPLAY_MATHRM_RE = re.compile(r"\\mathrm\{([A-Za-z][A-Za-z0-9]{2,})\}")
_SENT_SPLIT_RE = re.compile(r"(?<=[.!?])\s+")
_WS_COLLAPSE_RE = re.compile(r"\s+")
_LOWER_WORD2_RE = re.compile(r"[a-z]{2,}")
_LOWER_WORD4_RE = re.compile(r"[a-z]{4,}")
_CHAPTER_NUM_RE = re.compile(r"\bChapter (\d{2,3})\b")
_INLINE_USD_MATH_RE = re.compile(r"\$([^$\n]+)\$")


def citation_text(text: str) -> str:
    """Prose only, with line numbers preserved: figures, fences and math removed,
    link targets dropped so a file name never reads as an author."""
    text = _sub_patterns(text, (SVG_BLOCK, HTML_BLOCK, FENCE, DISPLAY_BLOCK))
    text = _CITATION_INLINE_MATH.sub("", text)
    return _MD_LINK_TARGET.sub("]", text)


def _extract_citations(
    text: str,
) -> tuple[list[tuple[int, list[str], str, str]], list[tuple[int, list[str], str, str]]]:
    checks: list[tuple[int, list[str], str, str]] = []
    calls: list[tuple[int, list[str], str, str]] = []
    for line_no, line in enumerate(citation_text(text).splitlines(), 1):
        if "(" not in line:
            continue
        for match in CITE_NARRATIVE.finditer(line):
            before, run, year = match.group(1), match.group(2), match.group(3)
            raw_names = [name for name in _CITE_NAME_RE.findall(run) if name not in NOT_AUTHORS]
            names = list(raw_names)
            if before and before not in NOT_AUTHORS:
                names.append(before)
            if raw_names:
                checks.append((line_no, names, year, f"{run} ({year})"))
            calls.append((line_no, names, year, ""))
        for group in CITE_GROUP.finditer(line):
            for part in group.group(1).split(";"):
                item = CITE_ITEM.match(part)
                if not item or item.group(1) in NOT_AUTHORS:
                    continue
                year = item.group(2)
                checks.append((line_no, [item.group(1)], year, f"({part.strip()})"))
                names = [name for name in _CITE_NAME_RE.findall(part) if name not in NOT_AUTHORS]
                suffix = next((m.group(2) for m in _CITE_YEAR_SUFFIX_RE.finditer(part) if m.group(1) == year), "")
                calls.append((line_no, names, year, suffix))
    return checks, calls


@functools.cache
def _parsed_citations(
    path: str,
) -> tuple[list[tuple[int, list[str], str, str]], list[tuple[int, list[str], str, str]]]:
    return _extract_citations(read(path))


def check_citations() -> None:
    targets = list(book_files())
    targets += [os.path.join(ROOT, name) for name in ("README.md", "CONTRIBUTING.md")]
    for path in targets:
        if path.endswith(CITATION_EXEMPT):
            continue
        for line_no, names, year, label in _parsed_citations(path)[0]:
            if not any(has_entry(name, year) for name in names):
                fail("citations", f"{rel(path)}:{line_no}: {label} matches no Appendix C entry by surname and year")


# ------------------------------------------------------------ 7. numeral census

NUMERAL = re.compile(r"\d")
CITATION = re.compile(r"\((?:[^()]*?)\d{4}[a-z]?\)|\d{4}[a-z]?\)")
MATH = re.compile(r"\$[^$]+\$|\$\$.*?\$\$", re.DOTALL)
EDITORIAL = re.compile(r"^\s*(?:\d+\.|[-*])\s|^#{1,6}\s|^\|")


def census() -> int:
    flagged = 0
    for path in book_files():
        text = read(path)
        body = text.split("\n", 1)[1] if "\n" in text else ""
        body = FENCE.sub("", SVG_BLOCK.sub("", HTML_BLOCK.sub("", body)))
        for line_no, line in enumerate(body.splitlines(), 2):
            if not NUMERAL.search(line):
                continue
            if CITATION.search(line) or MATH.search(line) or EDITORIAL.search(line):
                continue
            if re.match(r"^\s*[<>|]|^\s*#", line):
                continue
            flagged += 1
            if flagged <= 25:
                print(f"  census {rel(path)}: {line.strip()[:100]}")
    return flagged



# -------------------------------------------------------- 8. contents parity

SUMMARY = re.compile(r"\[([^\]]+)\]\(([^)]+\.md)\)")


def _check_canonical_summary(entries: list[tuple[str, str]]) -> None:
    canon = _RECON.get("canonical_64", {})
    prologue_name = canon.get("prologue", "00-preface.md")
    epilogue_name = canon.get("epilogue", "65-epilogue.md")
    targets = [target for _text, target in entries]
    if targets.count(prologue_name) != 1:
        fail("contents", f"SUMMARY.md links {prologue_name} {targets.count(prologue_name)} times, expected 1")
    if targets.count(epilogue_name) != 1:
        fail("contents", f"SUMMARY.md links {epilogue_name} {targets.count(epilogue_name)} times, expected 1")

    chapter_positions: list[tuple[int, int, str]] = []
    for idx, target in enumerate(targets):
        m = CHAPTER_FILE_RE.match(target)
        if not m:
            continue
        ch_num = int(m.group(1))
        if ch_num == 0:
            if target != prologue_name:
                fail("contents", f"SUMMARY.md links unexpected prologue target {target!r}, expected {prologue_name!r}")
            continue
        if ch_num == 65:
            if target != epilogue_name:
                fail("contents", f"SUMMARY.md links unexpected epilogue target {target!r}, expected {epilogue_name!r}")
            continue
        if not (1 <= ch_num <= 64):
            fail("contents", f"SUMMARY.md links out-of-range chapter {target!r} for canonical-64")
            continue
        chapter_positions.append((idx, ch_num, target))

    counts = Counter(ch_num for _idx, ch_num, _target in chapter_positions)
    for expected in range(1, 65):
        if counts[expected] != 1:
            fail("contents", f"SUMMARY.md links chapter {expected:02d} {counts[expected]} times, expected 1")
    seq = [ch_num for _idx, ch_num, _target in chapter_positions]
    if seq != sorted(seq):
        fail("contents", "SUMMARY.md chapters 01-64 are not in monotone ascending order")
    if chapter_positions:
        if targets.count(prologue_name) == 1 and targets.index(prologue_name) > chapter_positions[0][0]:
            fail("contents", f"SUMMARY.md must list {prologue_name} before chapters 01-64")
        if targets.count(epilogue_name) == 1 and targets.index(epilogue_name) < chapter_positions[-1][0]:
            fail("contents", f"SUMMARY.md must list {epilogue_name} after chapters 01-64")

    for letter in "abcdefg":
        app_re = re.compile(rf"^appendix-{letter}(?:-[^/]+)?\.md$")
        matches = [target for target in targets if app_re.match(target)]
        if len(matches) != 1:
            fail("contents", f"SUMMARY.md links appendix {letter.upper()} {len(matches)} times, expected 1")


def check_contents() -> None:
    summary = read(os.path.join(ROOT, "book-src/SUMMARY.md"))
    entries = SUMMARY.findall(summary)
    for text, target in entries:
        path = os.path.join(ROOT, "book-src", target)
        if not os.path.exists(path):
            fail("contents", f"SUMMARY.md lists {target}, which does not exist")
            continue
        if target == "index.md":
            continue
        title = next(
            (line[2:].strip() for line in read(path).splitlines() if re.match(r"^# \S", line)),
            None,
        )
        if not title:
            fail("contents", f"{target}: no title line")
            continue
        entry = re.sub(r"^Chapter \d{2,3} \u2014 ", "", re.sub(r"\s+", " ", text.replace("*", ""))).strip()
        heading = re.sub(r"\s+", " ", title.replace("*", "")).strip()
        heading = re.sub(r"^Chapter \d{2,3} \u2014 ", "", heading).strip()
        if not (entry == heading or entry.startswith(heading) or heading.startswith(entry)):
            fail("contents", f"SUMMARY.md '{entry[:50]}' does not agree with '{heading[:50]}'")
    if active_layout() == "canonical-64":
        _check_canonical_summary(entries)


# ------------------------------------------------------------ 9. concordance

# §V-9: every row of the contract's table is copied here verbatim. Changing a
# string is a change to AGENTS.md and takes the same human confirmation as a
# retitling; the gate must not be repaired by rewording the manuscript.

CONCORDANCE = [
    (entry["proposition"], entry["canonical"], list(entry["variants"]))
    for entry in _GATES["concordance"]
]
CONCORDANCE_CANONICAL_64 = [
    (entry["proposition"], entry["canonical"], list(entry["variants"]))
    for entry in _GATES.get("concordance_canonical_64", [])
]
CONCORDANCE_PENDING = [
    (entry["proposition"], entry["canonical"], list(entry["variants"]))
    for entry in _RECON.get("canonical_64", {}).get("concordance_pending", [])
]


def active_concordance() -> list[tuple[str, str, list[str]]]:
    if active_layout() == "canonical-64":
        rows = list(CONCORDANCE)
        seen = {c for _, c, _ in rows}
        for row in CONCORDANCE_CANONICAL_64 + CONCORDANCE_PENDING:
            if row[1] not in seen:
                rows.append(row)
                seen.add(row[1])
        return rows
    return CONCORDANCE


def collapse(text: str) -> str:
    return re.sub(r"\s+", " ", text)


@functools.cache
def collapsed(path: str) -> str:
    return collapse(read(path))


def check_concordance() -> None:
    texts = {
        path: collapsed(path)
        for path in book_files()
    }
    for proposition, canonical, variants in active_concordance():
        if not any(canonical in body for body in texts.values()):
            fail("concordance", f"{proposition}: canonical string occurs in no book-src/ file -> '{canonical}'")
        for path, body in texts.items():
            for variant in variants:
                if variant in body:
                    fail("concordance", f"{rel(path)}: contradicting variant of {proposition} -> '{variant}'")


# ----------------------------------------------- 9b. declared open defects

# A gate can catch a defect the manuscript has not repaired yet. Shipping it as
# a failure would leave the tree red for everyone working beside it; omitting it
# would leave the defect unread. A declared entry names the defect by the key the
# gate would have used, so the gate prints it and only fails on what is not
# declared. The list cannot outlive its reason: an entry whose defect is gone is
# reported as stale and removed by the next pass over this file.
DECLARED_OPEN: dict[str, set[tuple[str, str]]] = {
    gate: {tuple(pair) for pair in pairs}
    for gate, pairs in _GATES.get("declared_open", {}).items()
}
declared_seen: set[tuple[str, str, str]] = set()


def declare(gate: str, path: str, key: str) -> bool:
    """One declaration covers one site: a second occurrence of the same key is a
    new defect and fails, so a declared defect cannot become a licence."""
    entry = (rel(path), key)
    if entry in DECLARED_OPEN.get(gate, set()) and (gate, entry[0], entry[1]) not in declared_seen:
        declared_seen.add((gate, entry[0], entry[1]))
        print(f"  declared open [{gate}] {rel(path)}: {key}")
        return True
    return False


def report_stale_declarations() -> None:
    stale = [
        (gate, entry)
        for gate, entries in DECLARED_OPEN.items()
        for entry in entries
        if (gate, entry[0], entry[1]) not in declared_seen
    ]
    for gate, (path, key) in sorted(stale):
        fail("stale-declaration", f"[{gate}] {path}: declared defect no longer present (remove the entry): {key}")


# ------------------------------------------------------- 10. guard-site count

SITES = tuple(_GATES["sites"])
TABLE_E1_HEADER = _GATES["table_e1_header"]
TABLE_E1_HEADERS = tuple(_GATES.get("table_e1_headers", (TABLE_E1_HEADER,)))
FORBIDDEN_FOOTING = tuple(_GATES["forbidden_footing"])


@functools.lru_cache(maxsize=1)
def parse_b1_rows() -> dict[str, dict]:
    rows: dict[str, dict] = {}
    path = os.path.join(ROOT, "book-src/appendix-b-architecture-verification.md")
    for line in read(path).splitlines():
        match = B1_ROW.match(line)
        if not match:
            continue
        cells = [cell.strip() for cell in line.strip("|").split("|")]
        fb = re.search(r"(\d+)\s*\((\d+)/(\d+)\)", cells[6])
        rows[match.group(1)] = {
            "chapter": match.group(2),
            "stratum": match.group(3),
            "anchor": match.group(4),
            "regime": cells[4].strip(),
            "signatures": _norm_sigs(cells[5]),
            "fiber": int(fb.group(1)) if fb else -1,
            "endo": int(fb.group(2)) if fb else -1,
            "exo": int(fb.group(3)) if fb else -1,
            "_malformed_fb": None if fb else cells[6],
        }
    return rows


def table_e1_sites(headers: tuple[str, ...] | None = None) -> list[str] | None:
    if headers is None:
        headers = TABLE_E1_HEADERS if active_layout() == "canonical-64" else (TABLE_E1_HEADER,)
    lines = read(os.path.join(ROOT, "book-src/appendix-e-lexicon.md")).splitlines()
    start = next((index for index, line in enumerate(lines) if line.startswith(headers)), None)
    if start is None:
        return None
    named: list[str] = []
    for line in lines[start + 1:]:
        if not line.startswith("|"):
            break
        cells = [cell.strip() for cell in line.strip("|").split("|")]
        if not cells or cells[0].startswith(":"):
            continue
        named.append(cells[0].strip("`"))
    return named


def check_guard_sites() -> None:
    rows = parse_b1_rows()
    layout = active_layout()

    # (a) Table E.1 enumerates T1-T7 once each and names no eighth site.
    named = table_e1_sites()
    if named is None:
        if layout == "canonical-64":
            fail("guard-sites", f"appendix E: Table E.1 header (one of {list(TABLE_E1_HEADERS)}) not found")
        else:
            fail("guard-sites", "appendix E: Table E.1 header '| Guard site |' not found")
    else:
        counts = Counter(named)
        for site in SITES:
            if counts[site] != 1:
                fail("guard-sites", f"appendix E: Table E.1 names {site} {counts[site]} times, expected 1")
        for site, count in sorted(counts.items()):
            if site not in SITES:
                fail("guard-sites", f"appendix E: Table E.1 names an eighth site -> '{site}' ({count})")

    # (b) 35 quotient rows exhaust the 7 × 35 = 245 product (`105` endo + `140` exo)
    #     with exact C(7,3) Vandermonde fibers (12+9+9+4+1) per stratum.
    if len(rows) != 35:
        fail("guard-sites", f"table B.1 has {len(rows)} rows, expected 35")
    all_triples = [frozenset(c) for c in itertools.combinations(SITES, 3)]
    epi_sites = {"T1", "T2", "T3"}
    vital_sites = {"T4", "T5"}
    gov_sites = {"T6", "T7"}

    def triple_regime(tr: frozenset[str]) -> str:
        e = sum(1 for x in tr if x in epi_sites)
        v = sum(1 for x in tr if x in vital_sites)
        g = sum(1 for x in tr if x in gov_sites)
        if (e, v, g) == (1, 1, 1):
            return "Trans-Triadic Keystone"
        if (e, v, g) == (3, 0, 0):
            return "Pure Epistemic Concentration"
        if g == 0:
            return "Governance Axial Exposure"
        if v == 0:
            return "Vital Axial Exposure"
        return "Epistemic Axial Exposure"

    by_stratum: dict[str, list[tuple[str, dict]]] = {}
    total_fiber = total_endo = total_exo = 0
    for code, row in sorted(rows.items()):
        by_stratum.setdefault(row["stratum"], []).append((code, row))
        reg = row["regime"]
        if reg not in _REGIME_EXPECTED_FIBER:
            fail("guard-sites", f"{code}: unknown regime {reg!r}")
            continue
        if row["signatures"] != tuple(_REGIME_EXPECTED_SIGS[reg]):
            fail("guard-sites", f"{code}: signatures {row['signatures']} != expected {_REGIME_EXPECTED_SIGS[reg]}")
        fiber_triples = [tr for tr in all_triples if triple_regime(tr) == reg]
        exp_fiber = len(fiber_triples)
        exp_endo = sum(1 for tr in fiber_triples if row["anchor"] in tr)
        exp_exo = exp_fiber - exp_endo
        if (row["fiber"], row["endo"], row["exo"]) != (exp_fiber, exp_endo, exp_exo):
            fail("guard-sites", f"{code}: fiber/endo/exo {(row['fiber'], row['endo'], row['exo'])} != {(exp_fiber, exp_endo, exp_exo)}")
        total_fiber += row["fiber"]
        total_endo += row["endo"]
        total_exo += row["exo"]
    if (total_fiber, total_endo, total_exo) != (245, 105, 140):
        fail("guard-sites", f"global product bipartition {(total_fiber, total_endo, total_exo)} != (245, 105, 140)")

    # (c) each stratum carries 5 regimes (12+9+9+4+1 = 35, 15 endo + 20 exo) and a distinct anchor T1-T7.
    anchor_sites: set[str] = set()
    for stratum, items in sorted(by_stratum.items()):
        if len(items) != 5:
            fail("guard-sites", f"stratum {stratum}: {len(items)} quotients, expected 5")
        anchors = {row["anchor"] for _, row in items}
        if len(anchors) != 1:
            fail("guard-sites", f"stratum {stratum}: multiple anchors declared -> {sorted(anchors)}")
        anchor_sites |= anchors
        s_fiber = sum(row["fiber"] for _, row in items)
        s_endo = sum(row["endo"] for _, row in items)
        s_exo = sum(row["exo"] for _, row in items)
        if (s_fiber, s_endo, s_exo) != (35, 15, 20):
            fail("guard-sites", f"stratum {stratum}: (fiber, endo, exo)={(s_fiber, s_endo, s_exo)} != (35, 15, 20)")
    if anchor_sites != set(SITES):
        fail("guard-sites", f"stratum anchors {sorted(anchor_sites)} != {sorted(SITES)}")

    # (d) in legacy-105, each Part V chapter's blockquote matches Table B.1;
    #     in canonical-64, reject stray quotient blockquotes on chapters 00-65.
    if layout == "canonical-64":
        for bad_rel in _stray_canonical_quotients():
            fail("guard-sites", f"{bad_rel}: canonical-64 chapters 00-65 must not carry a '> Quotient ' or '> Meta-Quotient ' blockquote")
    else:
        _, quoted_info, by_ch_num, _ = _parse_part_v_quotes()
        by_chapter = {info[1][0]: (code, info) for code, info in quoted_info.items()}
        for code, row in sorted(rows.items()):
            ch_entry = by_ch_num.get(row["chapter"])
            if not ch_entry:
                fail("guard-sites", f"{code}: no chapter file for chapter {row['chapter']}")
                continue
            ch_path, q_count, first_match = ch_entry
            if q_count != 1:
                fail("guard-sites", f"{rel(ch_path)}: {q_count} '> Quotient' blockquotes, expected 1")
                continue
            quoted_entry = by_chapter.get(row["chapter"])
            match = quoted_entry[1][3] if quoted_entry else first_match
            if not match:
                fail("guard-sites", f"{rel(ch_path)}: blockquote does not parse as a Quotient line")
                continue
            if match.group(1) != code:
                fail("guard-sites", f"{rel(ch_path)}: blockquote declares {match.group(1)}, row {code} points here")
            if match.group(3) != row["anchor"] or int(match.group(7)) != row["fiber"]:
                fail("guard-sites", f"{code}: chapter {row['chapter']} anchor/fiber mismatch")

    # (e) no file derives the count from a second source: the footing is that the
    #     binomial ratio is injective, not that two counts meet.
    for path in book_files():
        body = collapsed(path)
        for phrase in FORBIDDEN_FOOTING:
            if phrase in body:
                fail("guard-sites", f"{rel(path)}: forbidden footing phrase -> '{phrase}'")


# ------------------------------------------------------- 11. math integrity

# §V says the repository is prose and every gate reads it; math that does not
# close is the one defect that silently turns a displayed identity into prose.
# Three readings, each mechanical: '$$' inside a file is even, '$' inside a
# paragraph is even (inline math may wrap a line, so the paragraph is the unit),
# and no '_' or '^' survives outside math, where markdown reads '_' as emphasis.
ESCAPED_DOLLAR = "\u00a4"


def without_math(text: str) -> str:
    """A line-preserving copy of what markdown reads as prose: escaped dollars
    are neutralised first, so a literal '$5' never opens a span."""
    return _sub_patterns(
        text.replace("\\$", ESCAPED_DOLLAR),
        (DISPLAY_BLOCK, INLINE_SPAN, _BACKTICK_SPAN, SVG_BLOCK),
    )


def check_math() -> None:
    for path in book_files():
        text = read(path)
        delimiters = text.count("$$")
        if delimiters % 2:
            fail("math", f"{rel(path)}: {delimiters} '$$' delimiters -> a display block never closes")
        body = DISPLAY_BLOCK.sub(blank_lines, text).replace("\\$", ESCAPED_DOLLAR)
        paragraph: list[str] = []
        opened = 0
        for line_no, line in enumerate(body.splitlines() + [""], 1):
            if line.strip():
                if not paragraph:
                    opened = line_no
                paragraph.append(line)
                continue
            if paragraph:
                if "\n".join(paragraph).count("$") % 2:
                    fail("math", f"{rel(path)}:{opened}: paragraph carries an odd number of '$' -> inline math unclosed")
                paragraph = []
        for line_no, line in enumerate(without_math(text).splitlines(), 1):
            stray = _STRAY_SUBSUP_RE.search(line)
            if stray:
                fail("math", f"{rel(path)}:{line_no}: unescaped '{stray.group(0)}' outside math -> {line.strip()[:80]}")
        # A display block is math, not a fence: an odd '$' inside one is a second
        # block opened and never closed.
        for match in DISPLAY_BLOCK.finditer(text):
            inner = match.group(0)[2:-2]
            if inner.count("$") % 2:
                line_no = _line_no(text, match.start())
                fail("math", f"{rel(path)}:{line_no}: display block carries an odd number of '$'")


# ------------------------------------------------------------ 12. notation

# One symbol, one spelling. The canonical forms are the ones the manuscript
# already uses; each variant below changes the symbol's identity (an unescaped
# '_' reaches markdown as emphasis, '\text' and the bare subscript set the name
# in a different face, a swapped argument order names a different correlation).
# Whitespace inside a brace group is not listed: it renders identically, so it
# is reported and not failed.
NOTATION = [(entry["label"], [re.compile(p) for p in entry["patterns"]]) for entry in _GATES["notation"]]
NOTATION_IN_MATH = tuple(
    (token, re.compile(r"(?<![A-Za-z])" + token + r"(?![a-z])"))
    for token in _GATES["notation_in_math"]
)


def math_blocks(text: str) -> list[tuple[int, str]]:
    """(line number, body) for every display and inline math span."""
    found = [(match.start(), match.group(0)) for match in DISPLAY_BLOCK.finditer(text)]
    body = DISPLAY_BLOCK.sub(blank_lines, text)
    found += [(match.start(), match.group(0)) for match in INLINE_SPAN.finditer(body)]
    return [(_line_no(text, start), span) for start, span in sorted(found)]


def check_notation() -> None:
    for path in book_files():
        text = read(path)
        for symbol, variants in NOTATION:
            for variant in variants:
                for match in variant.finditer(text):
                    line_no = _line_no(text, match.start())
                    fail("notation", f"{rel(path)}:{line_no}: {symbol} written as '{match.group(0)}'")
        for line_no, span in math_blocks(text):
            bare = _MATHRM_BLOCK_RE.sub("", span)
            for token, token_re in NOTATION_IN_MATH:
                if token_re.search(bare):
                    fail("notation", f"{rel(path)}:{line_no}: {token} set without \\mathrm inside math")


# -------------------------------------------------------- 13. attribution

# Two entries under one surname and one year are indistinguishable to a reader
# who is given only 'Surname (year)'. The citation resolves them by naming a
# co-author that belongs to exactly one of the two, and that is mechanical.

@functools.lru_cache(maxsize=1)
def bibliography_keys() -> list[tuple[str, str, set[str]]]:
    """(first-author surname, year, co-author surnames) per Appendix C entry."""
    entries: list[tuple[str, str, set[str]]] = []
    for folded, years in bibliography():
        first = re.split(r",| and | & ", folded)[0].strip()
        authors = [name for name in re.findall(CITE_NAME, folded) if name != first]
        for year in years:
            entries.append((first, year, set(authors)))
    return entries


def ambiguous_entries() -> dict[tuple[str, str], list[set[str]]]:
    table: dict[tuple[str, str], list[set[str]]] = {}
    for surname, year, coauthors in bibliography_keys():
        table.setdefault((surname, year), []).append(coauthors)
    return {pair: entries for pair, entries in table.items() if len(entries) > 1}


def citation_calls(text: str) -> list[tuple[int, list[str], str, str]]:
    """(line number, author surnames, year, suffix) for every author-year call,
    narrative and parenthetical, on prose with math and figures removed."""
    return _extract_citations(text)[1]


def check_attribution() -> None:
    ambiguous = ambiguous_entries()
    if not ambiguous:
        return
    for path in book_files():
        if path.endswith(CITATION_EXEMPT):
            continue
        for line_no, names, year, suffix in _parsed_citations(path)[1]:
            for name in names:
                entries = ambiguous.get((fold(name), year))
                if not entries or suffix:
                    continue
                named = [entry for entry in entries if entry & {fold(other) for other in names}]
                if len(named) != 1:
                    fail("attribution", f"{rel(path)}:{line_no}: {name} ({year}) is carried by "
                                        f"{len(entries)} Appendix C entries and the call names no co-author "
                                        f"that separates them")


# --------------------------------------------------------- 14. falsifiers

# §I states each collapse proposition so that it could fail. Chapter 50 seals
# the five falsifiers in one place, one per component of the co-diagnostic framework;
# a falsifier that loses its failure condition, or two that test one component,
# is a proposition that cannot fail and a component that is not tested.
FALSIFIER_SECTION = _GATES["falsifier_section"]
FALSIFIER_COMPONENTS = dict(_GATES["falsifier_components"])


def check_falsifiers() -> None:
    located = False
    for path in book_files():
        lines = read(path).splitlines()
        start = next(
            (index for index, line in enumerate(lines)
             if line.startswith("#") and FALSIFIER_SECTION in line),
            None,
        )
        if start is None:
            continue
        located = True
        items: list[tuple[int, int, str]] = []
        for index in range(start + 1, len(lines)):
            if re.match(r"^#{2,4} ", lines[index]):
                break
            numbered = re.match(r"^(\d+)\.\s+(.*)$", lines[index])
            if numbered:
                items.append((index + 1, int(numbered.group(1)), numbered.group(2)))
        if len(items) != 5:
            fail("falsifiers", f"{rel(path)}:{start + 1}: {len(items)} falsifiers under "
                               f"'{FALSIFIER_SECTION}', expected 5")
            continue
        carried: set[str] = set()
        for ordinal, (line_no, number, body) in enumerate(items, 1):
            if number != ordinal:
                fail("falsifiers", f"{rel(path)}:{line_no}: falsifier {ordinal} numbered {number}")
            if not _FALSIFIER_ORD_RES[ordinal].search(body):
                fail("falsifiers", f"{rel(path)}:{line_no}: item {ordinal} does not name F_{ordinal}")
            if "fails if" not in body:
                fail("falsifiers", f"{rel(path)}:{line_no}: F_{ordinal} states no condition under which it fails")
            named = [component for component in FALSIFIER_COMPONENTS if component in body]
            if len(named) != 1:
                fail("falsifiers", f"{rel(path)}:{line_no}: item {ordinal} names {len(named)} "
                                   f"framework components, expected 1")
                continue
            if named[0] in carried:
                fail("falsifiers", f"{rel(path)}:{line_no}: {FALSIFIER_COMPONENTS[named[0]]} "
                                   f"is tested by more than one falsifier")
            carried.add(named[0])
        for component, label in FALSIFIER_COMPONENTS.items():
            if component not in carried:
                fail("falsifiers", f"{rel(path)}: no falsifier tests {label}")
    if not located:
        fail("falsifiers", f"no chapter carries the '{FALSIFIER_SECTION}' section")


# ------------------------------------------- 14b. concordance polarity

# §V-9 matches literal substrings, so a sentence can print the canonical string
# and assert its opposite in the same breath: "not one reading among three, but
# it does enter the minimum as one reading among three" matches the canonical and
# is its negation. The opposite of each canonical string is derived from the
# string itself, so the table of §V-9 is read and not extended.

def opposites_of(canonical: str) -> list[str]:
    """Polarity flips of a canonical string, derived, not authored."""
    match = re.search(r"\b(is|are) not\b", canonical)
    if match:
        return [re.sub(r"\b(is|are) not\b", r"\1", canonical)]
    if re.match(r"^not\b", canonical):
        return [re.sub(r"^not\b\s*", "", canonical)]
    match = re.search(r"\b(\w+) rather than (\w+)\b", canonical)
    if match:
        return [
            canonical[:match.start()]
            + f"{match.group(2)} rather than {match.group(1)}"
            + canonical[match.end():]
        ]
    match = re.search(r"\b(is|are)\b", canonical)
    if match:
        return [canonical[:match.end()] + " not" + canonical[match.end():]]
    if " if " in canonical and re.search(r"\bonly\s+\w+", canonical):
        head_raw = canonical.split(" if ", 1)[0].strip()
        head_uncond = re.sub(r"\bonly\s+", "", head_raw, count=1).strip()
        head_uncond_pl = re.sub(r"\ba (\w+)", r"\1s", head_uncond, count=1)
        flips = [
            f"{head_uncond} regardless",
            f"{head_uncond} even if",
            f"{head_uncond} without",
            f"{head_uncond} in spite of",
            f"{head_uncond} whether or not",
            f"{head_raw} regardless",
            f"{head_raw} even if",
        ]
        if head_uncond_pl != head_uncond:
            flips.extend([
                f"{head_uncond_pl} regardless",
                f"{head_uncond_pl} even if",
                f"{head_uncond_pl} in spite of",
                f"{head_uncond_pl} whether or not",
            ])
        m_only = re.match(r"^(.*?)\s+only\s+(\w+.*)$", head_raw)
        if m_only:
            subj, verb_rest = m_only.group(1), m_only.group(2)
            flips.extend([
                f"{subj} always {verb_rest}",
                f"{subj} alone {verb_rest}",
            ])
        return flips
    if canonical.strip():
        return [
            f"without a {canonical}",
            f"without {canonical}",
            f"no {canonical}",
            f"zero {canonical}",
            f"lacks a {canonical}",
            f"lacks {canonical}",
            f"lacking a {canonical}",
            f"removes the {canonical}",
            f"waives the {canonical}",
            f"bypasses the {canonical}",
            f"drops the {canonical}",
        ]
    return []


def opposite_of(canonical: str) -> str | None:
    """Primary polarity flip of a canonical string, derived, not authored."""
    flips = opposites_of(canonical)
    return flips[0] if flips else None


CLAUSE_BOUNDARY = re.compile(r"[.;:—–]|,\s")


def check_concordance_polarity() -> None:
    texts = {
        path: collapsed(path)
        for path in book_files()
    }
    for proposition, canonical, _variants in active_concordance():
        flips = opposites_of(canonical)
        if not flips:
            fail("concordance-polarity", f"{proposition}: no polarity flip derivable from '{canonical}'")
            continue
        for opposite in flips:
            opp_re = re.compile(re.escape(opposite), re.IGNORECASE)
            for path, body in texts.items():
                if not opp_re.search(body):
                    continue
                for match in opp_re.finditer(body):
                    back = body[max(0, match.start() - 120):match.start()]
                    boundaries = [found.end() for found in CLAUSE_BOUNDARY.finditer(back)]
                    clause = back[boundaries[-1]:] if boundaries else back
                    if _NEG_CLAUSE_RE.search(clause):
                        continue
                    fail("concordance-polarity",
                         f"{rel(path)}: asserts the opposite of {proposition} -> '{body[max(0, match.start() - 40):match.end() + 20].strip()}'")


# ------------------------------------------- 14c. collapse refutation

# §I states each collapse proposition so that it could fail. The propositions are
# stated in the chapters the contract names for them; a statement with no
# condition under which it is refuted is a proposition that cannot fail, and §I
# says what that costs. The site is the paragraph that opens on the proposition,
# and that paragraph is the whole of what is read: a refutation carried in a later
# sentence of the same section, or in a restatement that does not open on the bold
# form, lies outside this gate's reach.
REFUTATION = re.compile(
    r"\bfails? if\b|\bwould be (?:false|refuted)\b|\brefut(?:ed|es|ing)\b|"
    r"\bfalsif(?:ied|ies|ication)\b|\bis refuted\b|\bwould show\b[^.]{0,60}\bfalse\b"
)


def contract_chapters(topic: str) -> set[str]:
    """Chapter numbers the contract's §II names for a topic, read from AGENTS.md."""
    agents_path = os.path.join(ROOT, "AGENTS.md")
    if not os.path.isfile(agents_path):
        return set()
    body = collapse(read(agents_path))
    for part in re.split(r"(?<=[.;])\s", body):
        named = set(re.findall(r"`(\d{2,3})`", part))
        if topic in part.lower() and named:
            return named
    return set()


def check_collapse_refutation() -> None:
    chapters = contract_chapters("collapse propositions")
    if active_layout() == "canonical-64":
        if not chapters or any(int(ch) > 64 for ch in chapters):
            chapters = {"06", "38"}
    elif not chapters:
        fail("collapse-refutation", "the contract names no chapter for the collapse propositions")
        return
    opener = re.compile(r"(?:^|\n\n)(\*\*Collapse Proposition (\d))")
    for path in book_files():
        if _chapter_prefix(path) not in chapters:
            continue
        text = read(path)
        for match in opener.finditer(text):
            ordinal = match.group(2)
            start = match.start(1)
            end = text.find("\n\n", start)
            paragraph = text[start: end if end > 0 else len(text)]
            if REFUTATION.search(paragraph):
                continue
            line_no = _line_no(text, start)
            if declare("collapse-refutation", path, f"Collapse Proposition {ordinal}"):
                continue
            fail("collapse-refutation",
                 f"{rel(path)}:{line_no}: Collapse Proposition {ordinal} carries no sentence "
                 f"saying what would refute it")


# --------------------------------------------- 14d. guard-site footing

# §V-10 fixes the footing: seven is six ordered crossings plus the closure,
# because n = P(P-1)+1 at three planes. Calling the circuit "three transits"
# derives the seven from the wrong number, and it is the one footing error a
# substring ban does not catch, because the phrase names no count at all.
FORBIDDEN_TRANSITS = re.compile(r"three transits of the [^.]{0,60}?circuit", re.IGNORECASE)


def check_guard_footing() -> None:
    for path in book_files():
        for match in FORBIDDEN_TRANSITS.finditer(collapsed(path)):
            if declare("guard-footing", path, collapse(match.group(0))):
                continue
            fail("guard-footing", f"{rel(path)}: the circuit is credited with 'three transits' -> "
                                  f"'{collapse(match.group(0))}'")


# ------------------------------------------------------------ 15. reports

# Four readings below decide nothing: each is a judgement about prose that a
# gate cannot make without a false positive it cannot justify. They print and
# the reader decides. §V-7 sets the precedent (the numeral census).

NOTATION_DRIFT = [
    (re.compile(r"\\rho\\_\{R, Y\}"), "the archive correlation with a space after the comma"),
    (re.compile(r"(?<!\\)[A-Za-z]_\{") , "a symbol subscript with an unescaped underscore"),
]


def report_orphan_entries() -> list[str]:
    """An Appendix C entry no passage cites. A bibliography may legitimately be
    wider than its text, so this reports and does not fail."""
    def prose(path: str) -> str:
        text = _sub_patterns(read(path), (DISPLAY_BLOCK, SVG_BLOCK, HTML_BLOCK, FENCE, _INLINE_WRAP_MATH))
        return _MD_LINK_TARGET.sub("]", text)

    corpus = fold(" ".join(
        prose(path)
        for path in book_files()
        if not path.endswith(CITATION_EXEMPT)
    ))
    words = Counter(re.findall(r"[a-z0-9]+", corpus))
    orphans = []
    for surname, _year, _coauthors in bibliography_keys():
        parts = re.findall(r"[a-z0-9]+", surname)
        if parts and not all(words[part] for part in parts):
            orphans.append(surname)
    return sorted(set(orphans))


GENERIC_SUBSCRIPTS = {
    "eff", "rel", "req", "obs", "post", "total", "crit", "plan", "corrob", "tail", "treat",
    "odds", "true", "global", "discounted", "undiscounted", "coupled", "survival", "restore",
    "retrain", "debiased", "wellformed", "tolerable", "cumulative", "disp", "spill", "vol",
    "sym", "lin", "mm", "tol", "esc", "fs", "oper", "buff", "buf", "consent", "voice",
}


def report_undefined_symbols() -> list[str]:
    """A display block whose subscript or Greek symbol never appears in the
    chapter's prose: the symbol may be defined in an earlier block, so
    proximity alone does not decide it."""
    greek = {
        "alpha", "beta", "gamma", "delta", "epsilon", "varepsilon", "theta", "lambda", "mu", "rho", "sigma", "tau",
        "phi", "psi", "chi", "eta", "kappa", "pi", "omega", "nu", "xi", "zeta",
    }
    findings = []
    for path in chapter_files():
        text = read(path)
        prose = DISPLAY_BLOCK.sub("", text)
        for match in DISPLAY_BLOCK.finditer(text):
            symbols = set()
            for command, subscript in _DISPLAY_CMD_SUB_RE.findall(match.group(0)):
                if command in greek:
                    symbols.add("\\" + command)
                elif subscript:
                    symbols.add(subscript)
            # a multi-letter name set in Roman is a symbol too: an abbreviation
            # that appears in no prose line was introduced inside the display.
            symbols |= {name for name in _DISPLAY_MATHRM_RE.findall(match.group(0))
                        if name.lower() not in GENERIC_SUBSCRIPTS}
            missing = sorted(symbol for symbol in symbols if symbol not in prose)
            if missing:
                line_no = _line_no(text, match.start())
                findings.append(f"{rel(path)}:{line_no}: {', '.join(missing[:4])} appears in no prose line")
    return findings


NEAR_DUPLICATE_TEMPLATE = (
    "It builds on [Layer", "It builds on [S", "Unique root of",
    "It presupposes >", "The order this chapter carries",
    "> Layer ", "> Quotient ", "This chapter's guard", "stoch-logo-figure",
    "Across all twelve `(1, 1, 1)` configurations of",
    "split into six `(2, 1, 0)` configurations",
    "Epistemic density without governance: signature",
    "Vital closure without governance: signature",
    "Under duality with [",
)


def report_near_duplicates(threshold: float = 0.9) -> list[str]:
    """Sentences repeated across chapters. Part V's chapters are built from one
    template, so the template sentences are excluded before comparing: what
    remains is a proposition said twice, which is how a contradiction starts.
    Candidates are found through a trigram index, so the pass stays linear in
    the number of sentences rather than quadratic."""
    import difflib

    sentences: list[tuple[str, str]] = []
    for path in chapter_files():
        text = _sub_patterns(read(path), (DISPLAY_BLOCK, SVG_BLOCK, HTML_BLOCK, FENCE, INLINE_SPAN))
        for sentence in _SENT_SPLIT_RE.split(text):
            sentence = _WS_COLLAPSE_RE.sub(" ", sentence).strip()
            if len(sentence) < 140 or any(marker in sentence for marker in NEAR_DUPLICATE_TEMPLATE):
                continue
            sentences.append((path, sentence))

    def trigrams(sentence: str) -> set[str]:
        words = _LOWER_WORD2_RE.findall(sentence.lower())
        return {" ".join(words[index:index + 3]) for index in range(len(words) - 2)}

    index: dict[str, list[int]] = {}
    grams = [trigrams(sentence) for _path, sentence in sentences]
    for position, gram_set in enumerate(grams):
        for gram in gram_set:
            index.setdefault(gram, []).append(position)

    findings: list[str] = []
    seen: set[tuple[int, int]] = set()
    for position, (left_path, left) in enumerate(sentences):
        candidates: Counter = Counter()
        for gram in grams[position]:
            for other in index[gram]:
                if other > position and sentences[other][0] != left_path:
                    candidates[other] += 1
        for other, shared in candidates.items():
            right_path, right = sentences[other]
            # a trigram overlap below half the shorter set never reaches 0.9
            if shared * 2 < min(len(grams[position]), len(grams[other])):
                continue
            if abs(len(left) - len(right)) > 0.2 * max(len(left), len(right)):
                continue
            key = (position, other)
            if key in seen:
                continue
            seen.add(key)
            ratio = difflib.SequenceMatcher(None, left, right).ratio()
            if ratio > threshold:
                findings.append(f"{ratio:.2f} {rel(left_path)} ~ {rel(right_path)}: {left[:70]}")
    return findings


def report_cross_references() -> list[str]:
    """A 'Chapter NN' whose title shares no content word with the sentence that
    invokes it. Range citations ('Chapters 43-45') and part-level references
    name a span and not a title, so they are read as such."""
    titles: dict[str, set[str]] = {}
    named: dict[str, str] = {}
    stop = {
        "the", "a", "an", "of", "and", "or", "in", "on", "to", "for", "with", "from", "by", "as", "is", "are", "be",
        "at", "into", "its", "their", "this", "that", "what", "how", "why", "not", "no", "than", "then", "under",
        "over", "between", "after", "before", "more", "most", "less", "least",
    }
    for path in chapter_files():
        number = _chapter_prefix(path)
        heading = re.search(r"^# (.+)$", read(path), re.MULTILINE)
        titles[number] = {word for word in _LOWER_WORD4_RE.findall(heading.group(1).lower()) if word not in stop} if heading else set()
        named[number] = heading.group(1).strip() if heading else "(untitled)"
    findings = []
    for path in chapter_files():
        for line_no, line in enumerate(read(path).splitlines(), 1):
            if line.lstrip().startswith(("> Quotient ", "> Meta-Quotient ")):
                continue
            for match in _CHAPTER_NUM_RE.finditer(line):
                number = match.group(1)
                if number not in titles:
                    continue
                content = {word for word in _LOWER_WORD4_RE.findall(line.lower()) if word not in stop}
                if not content & titles[number]:
                    findings.append(f"{rel(path)}:{line_no}: Chapter {number} "
                                    f"'{named[number][:48]}' -> {line.strip()[:60]}")
    return findings


def report_notation_drift() -> list[str]:
    findings = []
    for path in book_files():
        text = read(path)
        for variant, label in NOTATION_DRIFT:
            for match in variant.finditer(text):
                line_no = _line_no(text, match.start())
                findings.append(f"{rel(path)}:{line_no}: {label} -> '{match.group(0)}'")
    return findings


def report() -> None:
    for title, producer in (
        ("orphan Appendix C entries (advisory: a bibliography may be wider than its text)", report_orphan_entries),
        ("symbols first set inside a display block (advisory: an abbreviation may be expanded in words)", report_undefined_symbols),
        ("near-duplicate sentences across chapters (advisory: template sentences excluded)", report_near_duplicates),
        ("cross-references sharing no content word with their sentence (advisory)", report_cross_references),
        ("notation drift that renders identically (advisory)", report_notation_drift),
    ):
        findings = producer()
        print(f"\n{title}: {len(findings)}")
        for item in findings[:12]:
            print("  " + item)
        if len(findings) > 12:
            print(f"  ... {len(findings) - 12} more")


# -------------------------------------------------- 16. year without citation

# A year in prose that no citation pair covers is a date the sentence asserts and
# no source supports — the failure mode §IV names, and the one the numeral census
# cannot see, because the census accepts "1878)" as a citation year. The unit is
# the paragraph: a citation anywhere in it covers the dates in it, since a reader
# takes the paragraph's sources for the paragraph.
#
# Two shapes are excluded because they are not date claims about the world: a
# decade ("the 1990s") and a table cell, where the year belongs to a row whose
# source sits in another column. Dates inside math, links, code, display blocks
# and headings are not prose and are removed before the reading.

YEAR_TOKEN = (
    r"(?:1[5-9]\d\d|20\d\d)[a-z]?"
    r"(?:(?:\s*[/\u2013-]\s*|\s*,\s*)(?:1[5-9]\d\d|20\d\d)[a-z]?)*"
)
YEAR = re.compile(r"(?<![\d.])" + YEAR_TOKEN + r"(?![\d])")
DECADE = re.compile(r"^(?:1[5-9]\d\d|20\d\d)s$")
YEAR_AUTHOR = r"[A-Z][A-Za-z'\u00c0-\u017f-]{1,}"
PAREN_OPEN = re.compile(r"\(")


def paren_year_attributed(prose: str) -> bool:
    """A parenthetical holding a date, with a name inside it or just before it."""
    for match in PAREN_OPEN.finditer(prose):
        inside = re.split(r"\)", prose[match.end():match.end() + 100])[0]
        if not YEAR.search(inside):
            continue
        before = re.split(r"(?<!\bet al)[.;:!?]\s", prose[max(0, match.start() - 100):match.start()])[-1]
        for token in re.findall(YEAR_AUTHOR, before + " " + inside):
            if token not in YEAR_NOT_NAMES:
                return True
    return False


# A date is attributed when a name stands next to it, with or without parentheses:
# "Bernoulli's Ars Conjectandi, published ... in 1713" and "In 1961, John Kingman
# proved" are citations the parenthetical shapes miss. Function words are not
# names — "The 1878 Act" names an act, not an author, so it is not exempt.
YEAR_NOT_NAMES = {
    "A", "All", "An", "And", "Any", "Appendix", "As", "At", "But", "By", "Chapter",
    "Each", "Every", "Figure", "Five", "For", "Four", "From", "His", "Her", "If",
    "In", "It", "Its", "Layer", "No", "Not", "Of", "On", "One", "Or", "Our", "Part",
    "Section", "Seven", "She", "Six", "So", "Some", "Table", "That", "The", "Their",
    "Then", "There", "These", "They", "This", "Those", "Three", "Thus", "To", "Two",
    "What", "When", "Where", "Which", "While", "With",
}
YEAR_MONTHS = re.compile(
    r"(?:January|February|March|April|May|June|July|August|September|October|"
    r"November|December)\s+$"
)


def year_has_name(prose: str, start: int) -> bool:
    before = prose[max(0, start - 90):start]
    if YEAR_MONTHS.search(before):
        return False
    names = [n for n in re.findall(YEAR_AUTHOR, before) if n not in YEAR_NOT_NAMES]
    return bool(names)


def year_has_following_name(prose: str, end: int) -> bool:
    after = prose[end:end + 60]
    return bool(
        re.match(
            r"\)?[^.;:]{0,90}?(?:[A-Z]\.\s*)*[A-Z][A-Za-z'\u00c0-\u017f-]{2,}",
            after,
        )
    )

YEAR_PARAGRAPH = re.compile(r"[^\n]+(?:\n(?![ \t]*\n)[^\n]+)*")
YEAR_TABLE_ROW = re.compile(r"^\s*\|")


_FULL_MD_LINK = re.compile(r"\[[^\]]*\]\([^)]*\)")


def year_prose(text: str) -> str:
    """Blank what is not prose, keeping every offset where it was."""
    return _sub_patterns(
        text,
        (DISPLAY_BLOCK, SVG_BLOCK, HTML_BLOCK, FENCE, _INLINE_WRAP_MATH, _FULL_MD_LINK, _BACKTICK_SPAN),
        repl=_blank_chars,
    )


def year_sites() -> list[tuple[str, int, str]]:
    sites: list[tuple[str, int, str]] = []
    for path in book_files():
        text = read(path)
        for match in YEAR_PARAGRAPH.finditer(text):
            para = match.group(0)
            if not para.strip() or YEAR_TABLE_ROW.match(para):
                continue
            if para.lstrip().startswith(("#", ">")):
                continue
            prose = year_prose(para)
            if paren_year_attributed(prose):
                continue
            if paragraph_attributes(prose):
                continue
            for year in YEAR.finditer(prose):
                token = year.group(0)
                if DECADE.match(token):
                    continue
                if year_has_name(prose, year.start()) or year_has_following_name(prose, year.end()):
                    continue
                line_no = _line_no(text, match.start() + year.start())
                sites.append((rel(path), line_no, token))
    return sites


def paragraph_attributes(prose: str) -> bool:
    """True when some name stands next to some date, nested parentheses aside."""
    flat = re.sub(r"[()\[\]]", "", prose)
    for match in re.finditer(YEAR_AUTHOR + r"(?:[\u2019']s)?", flat):
        name = match.group(0).rstrip("\u2019's")
        if name in YEAR_NOT_NAMES:
            continue
        window = flat[match.end():match.end() + 90]
        window = re.split(r"(?<!\bet al)[.;:]\s", window)[0]
        for year in YEAR.finditer(window):
            abs_start = match.end() + year.start()
            if YEAR_MONTHS.search(flat[max(0, abs_start - 20):abs_start]):
                continue
            return True
    return False


def check_year_citation() -> None:
    for path, line_no, token in year_sites():
        if declare("year-citation", path, token):
            continue
        fail(
            "year-citation",
            f"{path}:{line_no}: the year {token} is asserted in a paragraph that carries "
            "no citation pair, so the date has no stated warrant (§IV)",
        )


# ----------------------------------------------------- 17. ledger coherence

# audit/repair-report.md is the only record that a repair has a finding behind it.
# A path it names that does not exist, or a gate it names that is not a reading
# this file runs, makes the record unverifiable — the ledger becomes prose about
# a repair rather than evidence of one.
#
# What is checked: (a) every book-src path the ledger names exists, (b) every
# backticked token in a gate column is `leitura`, a gate name this file prints, or
# a check_* function defined here. What cannot be checked without git: that every
# file the tree changed appears in the ledger. The ledger is the reference list of
# its own claims, and its completeness is asserted by the wave that wrote it; this
# gate cannot make an omission visible, and says so in the report it feeds.

LEDGER = _GATES["ledger_path"]
LEDGER_PATH = re.compile(r"book-src/(?:[0-9]{2,3}-[A-Za-z0-9._-]+|appendix-[A-Za-z0-9._-]+)\.md")
LEDGER_TOKEN = re.compile(r"`([^`\n]+)`")
LEDGER_PROSE = set(_GATES["ledger_prose"])


def gate_names() -> set[str]:
    """The gate labels this file can print, read from its own calls to fail()."""
    source = read(os.path.abspath(__file__))
    return set(re.findall(r'fail\(\s*"([a-z0-9-]+)"', source))


def check_ledger_coherence() -> None:
    path = os.path.join(ROOT, LEDGER)
    if not os.path.exists(path):
        # The ledger is an input of the revision, not a part of the manuscript: the
        # repository keeps the repaired text and the gates, and a wave that keeps a
        # ledger elsewhere still has one to check when it is present. Absence is
        # therefore a state this gate does not judge — but it says so, rather than
        # passing silently, because a record that is gone cannot vouch for anything.
        print(f"  ledger-coherence: {LEDGER} is absent — no ledger to check")
        return
    text = read(path)
    known_gates = gate_names()
    defined_checks = {name for name in globals() if name.startswith("check_")}

    for match in LEDGER_PATH.finditer(text):
        target = os.path.join(ROOT, match.group(0))
        if not os.path.exists(target):
            line_no = _line_no(text, match.start())
            fail(
                "ledger-coherence",
                f"{LEDGER}:{line_no}: names {match.group(0)}, which does not exist in the tree",
            )

    for line_no, body in enumerate(text.splitlines(), start=1):
        if not body.lstrip().startswith("|"):
            continue
        cells = [cell.strip() for cell in body.strip().strip("|").split("|")]
        if len(cells) < 2:
            continue
        # The gate column is the last cell in both table shapes: the four-column
        # repair rows end with it, and the two-column coverage rows are
        # "Arquivo | Portão".
        for token in LEDGER_TOKEN.findall(cells[-1]):
            token = token.strip()
            if not token or token in LEDGER_PROSE:
                continue
            if token.startswith("check_"):
                if token not in defined_checks:
                    fail(
                        "ledger-coherence",
                        f"{LEDGER}:{line_no}: the gate column names {token}, "
                        "which is not a function in this file",
                    )
                continue
            if re.fullmatch(r"[a-z][a-z0-9-]*", token) and token not in known_gates:
                fail(
                    "ledger-coherence",
                    f"{LEDGER}:{line_no}: the gate column names '{token}', "
                    "which is neither a gate this file prints nor 'leitura'",
                )


# ------------------------------------------- 18. ratio limit without hypothesis

# A limit that lands on a ratio of two symbols is a statement about a domain, not
# only about an expression: "tends to $r/(r - \alpha)$ as the diffusion vanishes"
# is false when $r \le \alpha$, because the denominator is not then positive and
# the root the ratio came from does not sit above one. The gate reads the section
# the limit sits in — a section is the block between headings — and asks for one
# inequality between the numerator symbol and the symbols of the denominator, or
# for a positivity gloss on both. The numerator is the expression before `\to`
# only when the ratio is what the arrow points at; a ratio that merely occurs
# beside an arrow is not a limit and is not read.
SECTION_HEADING = re.compile(r"^#{1,4}\s", re.MULTILINE)
LIMIT_ARROW = re.compile(r"\\to\b|\\(?:long)?rightarrow\b|\u2192")
LIMIT_PROSE = re.compile(r"tend(?:s|ing)?\s+(?:to|toward)\s*$", re.IGNORECASE)
LIMIT_RATIOS = (
    re.compile(r"\\frac\s*\{([^{}]+)\}\s*\{([^{}]+)\}"),
    re.compile(r"([A-Za-z\\][A-Za-z0-9_^{}\\ ]*?)\s*/\s*\(([^()]+)\)"),
    re.compile(r"\b([A-Za-z])\s*/\s*([A-Za-z])\b"),
)
MATH_SYMBOL = re.compile(r"\\[A-Za-z]+|[A-Za-z]")
NOT_A_SYMBOL = {
    "frac", "sqrt", "cdot", "left", "right", "bigl", "bigr", "Bigl", "Bigr",
    "ln", "exp", "log", "max", "min", "lim", "to", "infty", "mathrm", "text",
    "ge", "le", "geq", "leq",
}
ORDER = r"(?:>|<|\\ge\b|\\le\b|\\geq\b|\\leq\b)"
VALID_SYMBOL = re.compile(r"^(?:\\[A-Za-z]+|[A-Za-z])$")


def sections_of(text: str):
    starts = [0] + [m.start() for m in SECTION_HEADING.finditer(text)]
    return [(start, text[start:(starts[i + 1] if i + 1 < len(starts) else len(text))])
            for i, start in enumerate(starts)]


def limit_expression(text: str, match: re.Match) -> str | None:
    span = match.group(1)
    arrow = LIMIT_ARROW.search(span)
    if arrow:
        return span[arrow.end():]
    if LIMIT_PROSE.search(text[max(0, match.start() - 40):match.start()]):
        return span
    return None


def symbol_set(expr: str) -> set[str]:
    bare = re.sub(r"\\mathrm\{[^}]*\}|\\text\{[^}]*\}", " ", expr)
    return {token for token in MATH_SYMBOL.findall(bare)} - NOT_A_SYMBOL


def ratio_parts(limit: str):
    for pattern in LIMIT_RATIOS:
        for match in pattern.finditer(limit):
            yield match.group(1), match.group(2)


def positive_in(section: str, symbol: str) -> bool:
    left = rf"{re.escape(symbol)}\s*{ORDER}\s*0"
    right = rf"0\s*{ORDER}\s*{re.escape(symbol)}"
    return bool(re.search(left, section) or re.search(right, section))


def denominator_positive(body: str, bottoms: list[str]) -> bool:
    """The denominator cannot vanish when every symbol in it is declared positive.

    Numerator positivity does not buy the limit: $r/(r-\alpha)$ is finite only
    when $r \neq \alpha$, and $r > 0$, $\alpha > 0$ leave that open. It is the
    denominator's sign that the hypothesis has to fix.
    """
    return bool(bottoms) and all(positive_in(body, b) for b in bottoms)


def constrained(section: str, numerator: str, denominator: str) -> bool:
    pairs = [
        rf"{re.escape(numerator)}\s*{ORDER}\s*{re.escape(denominator)}",
        rf"{re.escape(denominator)}\s*{ORDER}\s*{re.escape(numerator)}",
    ]
    if any(re.search(pattern, section) for pattern in pairs):
        return True
    return positive_in(section, numerator) and positive_in(section, denominator)


def check_ratio_limit() -> None:
    for path in book_files():
        text = read(path)
        for offset, section in sections_of(text):
            for match in _INLINE_USD_MATH_RE.finditer(section):
                limit = limit_expression(section, match)
                if limit is None:
                    continue
                for numerator, denominator in ratio_parts(limit):
                    nums = symbol_set(numerator)
                    if len(nums) != 1:
                        continue
                    top = next(iter(nums))
                    bottoms = symbol_set(denominator) - {top}
                    if not bottoms or not all(VALID_SYMBOL.match(b) for b in bottoms):
                        continue
                    # An inequality is local to the section; a positivity gloss is a
                    # convention of the chapter, so it is read over the whole file.
                    if denominator_positive(text, bottoms):
                        continue
                    missing = [b for b in sorted(bottoms) if not constrained(section, top, b)]
                    if not missing:
                        continue
                    line_no = _line_no(text, offset + match.start())
                    key = f"{top}/({','.join(sorted(bottoms))})"
                    if declare("ratio-limit", path, key):
                        continue
                    fail(
                        "ratio-limit",
                        f"{rel(path)}:{line_no}: the limit {key} names no inequality "
                        f"between {top} and {', '.join(missing)} in its section",
                    )


def check_publishing_parity() -> None:
    import json

    book_toml_path = os.path.join(ROOT, "book.toml")
    if os.path.isfile(book_toml_path):
        with open(book_toml_path, "rb") as handle:
            book_cfg = tomllib.load(handle)
        cname = book_cfg.get("output", {}).get("html", {}).get("cname")
        if cname != _PUB["site"]["domain"]:
            fail(
                "publishing-parity",
                f"book.toml cname={cname!r} != publishing.toml site.domain={_PUB['site']['domain']!r}",
            )

    index_hbs_path = os.path.join(ROOT, "theme", "index.hbs")
    if os.path.isfile(index_hbs_path):
        index_hbs = read(index_hbs_path)
        m = re.search(r"const\s+valid_themes\s*=\s*(\[[^\]]+\])", index_hbs)
        if not m:
            fail("publishing-parity", "theme/index.hbs missing valid_themes array")
        elif json.loads(m.group(1)) != list(_PUB["site"]["valid_themes"]):
            fail("publishing-parity", "theme/index.hbs valid_themes != publishing.toml site.valid_themes")

    sw_path = os.path.join(ROOT, "theme", "pwa", "sw.js")
    if os.path.isfile(sw_path):
        sw_text = read(sw_path)
        pwa = _PUB["pwa"]
        for js_name, toml_key in (
            ("SHELL_CACHE", "shell_cache"),
            ("PAGES_CACHE", "pages_cache"),
            ("ASSETS_CACHE", "assets_cache"),
        ):
            m = re.search(rf'var\s+{js_name}\s*=\s*"([^"]+)"', sw_text)
            if not m:
                fail("publishing-parity", f"theme/pwa/sw.js missing {js_name}")
            elif m.group(1) != pwa[toml_key]:
                fail("publishing-parity", f"theme/pwa/sw.js {js_name}={m.group(1)!r} != publishing.toml pwa.{toml_key}={pwa[toml_key]!r}")
        m_pre = re.search(r"var\s+PRECACHE_PATHS\s*=\s*(\[[^\]]+\])", sw_text)
        if not m_pre:
            fail("publishing-parity", "theme/pwa/sw.js missing PRECACHE_PATHS")
        elif json.loads(m_pre.group(1)) != list(pwa["precache_paths"]):
            fail("publishing-parity", "theme/pwa/sw.js PRECACHE_PATHS != publishing.toml pwa.precache_paths")


# --------------------------------------------------------------------- driver

def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Structural checks for the Stochology manuscript.")
    parser.add_argument(
        "--layout",
        choices=VALID_LAYOUTS,
        default=active_layout(),
        help="Corpus layout to validate (defaults to reconstruction.toml active_layout or legacy-105).",
    )
    args = parser.parse_args(argv)
    global _LAYOUT_OVERRIDE
    prev_override = _LAYOUT_OVERRIDE
    _LAYOUT_OVERRIDE = args.layout
    try:
        layout = active_layout()
        check_apparatus()
        check_spine()
        if layout == "canonical-64":
            check_two_layer_hygiene()
        check_links()
        check_figures()
        check_b1()
        check_ledger()
        check_citations()
        check_contents()
        check_concordance()
        check_guard_sites()
        check_math()
        check_notation()
        check_attribution()
        check_falsifiers()
        check_concordance_polarity()
        check_collapse_refutation()
        check_guard_footing()
        check_year_citation()
        check_ledger_coherence()
        check_ratio_limit()
        check_publishing_parity()

        print("numeral census (advisory, not a gate):")
        flagged = census()
        print(f"  {flagged} candidate lines without a citation year, math span or editorial purpose")

        report_stale_declarations()
        report()

        if failures:
            print(f"\n{len(failures)} structural failure(s):")
            for item in failures:
                print("  " + item)
            return 1
        print("\nall structural gates pass")
        return 0
    finally:
        _LAYOUT_OVERRIDE = prev_override


if __name__ == "__main__":
    sys.exit(main())
