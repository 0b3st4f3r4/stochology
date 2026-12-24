#!/usr/bin/env python3
"""Check built HTML pages against the published-surface clause of AGENTS.md §V-8.

Supports both corpus layouts via `--layout legacy-105|canonical-64` (defaulting
to `active_layout` in `.github/checks/reconstruction.toml`, falling back to
`legacy-105`):

- `legacy-105`: every page in Part V (51-90) carries four printed objects
  declaring its quotient identity: for S0 (51-55), the blockquote
  (`Meta-Quotient S0Rj ...`), masthead SVG `aria-label`, and two visible `<text>`
  lines (`PART V · STRATUM S0 · META-QUOTIENT S0Rj` and `CHNN · Δ · Rj · F STRATUM-TRIPLE[S]`);
  for S1-S7 (56-90), the blockquote (`Quotient SiRj ...`), masthead SVG `aria-label`,
  and two visible uppercase `<text>` lines (`PART V · STRATUM Si · QUOTIENT SiRj`
  and `CHNN · Ta* · Rj · F TRIPLE[S]`).
- `canonical-64`: every numbered page (`00`-`65`) must carry zero stray
  `Meta-Quotient S0Rj` or `Quotient SiRj` blockquotes, and chapters `01`-`64`
  must carry a masthead SVG (`stoch-figure stoch-logo-figure` or containing
  `BOOK [IVX]+`) with matching `CH{NN}` in `aria-label` and visible `<text>`
  plus a visible `BOOK [IVX]+` label. Prologue `00` and Epilogue `65` belong to
  no numbered Book, so they are checked only for stray quotient blockquotes.
"""

from __future__ import annotations

import html
import os
import re
import sys
import tomllib

_CHECKS_DIR = os.path.dirname(os.path.abspath(__file__))
_RECON_PATH = os.path.join(_CHECKS_DIR, "reconstruction.toml")
_PUB_PATH = os.path.join(_CHECKS_DIR, "publishing.toml")
VALID_LAYOUTS = ("legacy-105", "canonical-64")


def _localized_subdirs() -> frozenset[str]:
    try:
        with open(_PUB_PATH, "rb") as handle:
            return frozenset(tomllib.load(handle).get("languages", {}).get("all", ()))
    except OSError:
        return frozenset()

BLOCKQUOTE_TAG = re.compile(r"<blockquote\b[^>]*>(.*?)</blockquote>", re.DOTALL)
FIGURE_TAG = re.compile(r"<figure\b([^>]*)>(.*?)</figure>", re.DOTALL)
SVG_TAG = re.compile(r"<svg\b[^>]*>.*?</svg>", re.DOTALL)
SVG_OPEN_TAG = re.compile(r"<svg\b([^>]*)>")
TEXT_TAG = re.compile(r"<text\b[^>]*>(.*?)</text>", re.DOTALL)
CLASS_ATTR = re.compile(r'\bclass=["\']([^"\']*)["\']')
ARIA_ATTR = re.compile(r'\baria-label=["\']([^"\']*)["\']')
HTML_TAG = re.compile(r"<[^>]+>")

ROMAN_TO_STRATUM = {
    "I": "S1",
    "II": "S2",
    "III": "S3",
    "IV": "S4",
    "V": "S5",
    "VI": "S6",
    "VII": "S7",
}

META_QUOTIENT_LINE = re.compile(
    r"Meta-Quotient (S0R[1-5]) of Part V · Stratum 0 \((Δ)\) · Chapter (\d+) · "
    r"Regime ([^·\n]+?) · Signatures ([^·\n]+?) · Fiber (\d+) stratum-triples? \((\d+) end-to-end, (\d+) contiguous\)"
)
META_ARIA_LABEL = re.compile(
    r'aria-label="Stochology Meta-Quotient (S0R[1-5]) \(CH(\d+) · (Δ) · (R[1-5]) · (\d+) stratum-triples?\)'
)
META_VISIBLE_QUOTIENT = re.compile(r"PART V · STRATUM (S0) · META-QUOTIENT (S0R[1-5])")
META_VISIBLE_CHAPTER = re.compile(r"CH(\d+) · (Δ) · (R[1-5]) · (\d+) STRATUM-TRIPLES?")
QUOTIENT_LINE = re.compile(
    r"Quotient (S[1-7]R[1-5]) of Part V · Stratum ([IVX]+) \((T[1-7])\*\) · Chapter (\d+) · "
    r"Regime ([^·\n]+?) · Signatures ([^·\n]+?) · Fiber (\d+) triples? \((\d+) endogenous, (\d+) exogenous\)"
)
ARIA_LABEL = re.compile(
    r'aria-label="Stochology Quotient (S[1-7]R[1-5]) \(CH(\d+) · (T[1-7])\* · (R[1-5]) · (\d+) triples?\)'
)
VISIBLE_QUOTIENT = re.compile(r"PART V · STRATUM (S[1-7]) · QUOTIENT (S[1-7]R[1-5])")
VISIBLE_CHAPTER = re.compile(r"CH(\d+) · (T[1-7])\* · (R[1-5]) · (\d+) TRIPLES?")
PART_V_CHAPTER_FILE = re.compile(r"^(\d+)-s[0-7]-r[1-5]-.*\.html$")
CANONICAL_CHAPTER_FILE = re.compile(r"^(\d{2})-.*\.html$")
STRAY_META_QUOTIENT = re.compile(r"\bMeta-Quotient\s+S0R[1-5]\b")
STRAY_QUOTIENT = re.compile(r"\bQuotient\s+S[1-7]R[1-5]\b")
CANONICAL_CH = re.compile(r"\bCH(\d+)\b")
CANONICAL_BOOK = re.compile(r"\bBOOK\s+[IVX]+\b")


def default_layout() -> str:
    try:
        with open(_RECON_PATH, "rb") as handle:
            data = tomllib.load(handle)
    except OSError:
        return "legacy-105"
    layout = data.get("corpus", {}).get("active_layout", "legacy-105")
    return layout if layout in VALID_LAYOUTS else "legacy-105"


def _is_logo_element(attrs: str) -> bool:
    match = CLASS_ATTR.search(attrs)
    if not match:
        return False
    classes = set(match.group(1).split())
    return "stoch-figure" in classes and "stoch-logo-figure" in classes


def _find_canonical_masthead(page_html: str) -> str | None:
    for fig_attrs, fig_body in FIGURE_TAG.findall(page_html):
        if _is_logo_element(fig_attrs):
            inner_svgs = SVG_TAG.findall(fig_body)
            if inner_svgs:
                return inner_svgs[0]
    all_svgs = SVG_TAG.findall(page_html)
    for svg in all_svgs:
        open_match = SVG_OPEN_TAG.match(svg)
        if open_match and _is_logo_element(open_match.group(1)):
            return svg
    for svg in all_svgs:
        if CANONICAL_BOOK.search(html.unescape(svg)):
            return svg
    return None


def text_of(raw_html: str) -> str:
    return html.unescape(HTML_TAG.sub("", raw_html)).strip()


def check_page(path: str, page_chapter: int | None) -> list[str]:
    with open(path, encoding="utf-8") as handle:
        text = handle.read()
    meta_quotes: list[re.Match] = []
    quotient_quotes: list[re.Match] = []
    for raw in BLOCKQUOTE_TAG.findall(text):
        flat = " ".join(text_of(raw).split())
        mm = META_QUOTIENT_LINE.search(flat)
        if mm:
            meta_quotes.append(mm)
        match = QUOTIENT_LINE.search(flat)
        if match:
            quotient_quotes.append(match)
    if meta_quotes and not quotient_quotes:
        if page_chapter is None:
            return []
        if len(meta_quotes) > 1:
            return [f"page carries {len(meta_quotes)} Meta-Quotient blockquotes (expected 1)"]
        bq = meta_quotes[0]
        qid, anchor, ch_bq, _reg, _sigs, fiber, _e2e, _ctg = bq.groups()
        regime_short = qid[2:]
        if int(ch_bq) != page_chapter:
            return [f"blockquote declares Chapter {ch_bq}, page is {page_chapter:02d}"]
        svgs = [s for s in SVG_TAG.findall(text) if "Stochology Meta-Quotient" in s or "META-QUOTIENT" in s]
        if not svgs:
            return [f"page carries Meta-Quotient {qid} blockquote without a masthead SVG"]
        masthead = svgs[0]
        errors: list[str] = []
        vis_text = text_of(masthead)
        aria = META_ARIA_LABEL.search(html.unescape(masthead))
        vis_q = META_VISIBLE_QUOTIENT.search(vis_text)
        vis_ch = META_VISIBLE_CHAPTER.search(vis_text)
        if aria is None:
            errors.append("masthead SVG has no Meta-Quotient aria-label")
        if vis_q is None:
            errors.append("masthead SVG has no visible meta-quotient label")
        if vis_ch is None:
            errors.append("masthead SVG has no visible chapter/fiber label")
        if errors:
            return errors
        a_qid, a_ch, a_anchor, a_reg, a_fiber = aria.groups()
        vq_stratum, vq_qid = vis_q.groups()
        vc_ch, vc_anchor, vc_reg, vc_fiber = vis_ch.groups()
        if a_qid != qid or vq_qid != qid:
            errors.append(f"meta-quotient label mismatch: bq={qid}, aria={a_qid}, visible={vq_qid}")
        if vq_stratum != "S0":
            errors.append(f"stratum mismatch: bq=S0, visible={vq_stratum}")
        if int(a_ch) != page_chapter or int(vc_ch) != page_chapter:
            errors.append(f"chapter mismatch: page={page_chapter:02d}, aria={a_ch}, visible={vc_ch}")
        if a_anchor != anchor or vc_anchor != anchor:
            errors.append(f"map token mismatch: bq={anchor}, aria={a_anchor}, visible={vc_anchor}")
        if a_reg != regime_short or vc_reg != regime_short:
            errors.append(f"regime mismatch: bq={regime_short}, aria={a_reg}, visible={vc_reg}")
        if a_fiber != fiber or vc_fiber != fiber:
            errors.append(f"fiber count mismatch: bq={fiber}, aria={a_fiber}, visible={vc_fiber}")
        return errors
    if meta_quotes and quotient_quotes:
        if page_chapter is None:
            return []
        return ["page mixes Meta-Quotient and Quotient blockquotes"]
    if not quotient_quotes:
        return []
    if page_chapter is None:
        return []
    if len(quotient_quotes) > 1:
        return [f"page carries {len(quotient_quotes)} Quotient blockquotes (expected 1)"]

    bq = quotient_quotes[0]
    qid, roman, anchor, ch_bq, _reg, _sigs, fiber, _endo, _exo = bq.groups()
    stratum = ROMAN_TO_STRATUM.get(roman)
    regime_short = qid[2:]
    if int(ch_bq) != page_chapter:
        return [f"blockquote declares Chapter {ch_bq}, page is {page_chapter:02d}"]

    svgs = [s for s in SVG_TAG.findall(text) if "Stochology Quotient" in s or "PART V · STRATUM" in s]
    if not svgs:
        return [f"page carries Quotient {qid} blockquote without a masthead SVG"]
    masthead = svgs[0]

    errors: list[str] = []
    vis_text = text_of(masthead)
    aria = ARIA_LABEL.search(html.unescape(masthead))
    vis_q = VISIBLE_QUOTIENT.search(vis_text)
    vis_ch = VISIBLE_CHAPTER.search(vis_text)

    if aria is None:
        errors.append("masthead SVG has no Quotient aria-label")
    if vis_q is None:
        errors.append("masthead SVG has no visible quotient label")
    if vis_ch is None:
        errors.append("masthead SVG has no visible chapter/fiber label")
    if errors:
        return errors

    a_qid, a_ch, a_anchor, a_reg, a_fiber = aria.groups()
    vq_stratum, vq_qid = vis_q.groups()
    vc_ch, vc_anchor, vc_reg, vc_fiber = vis_ch.groups()

    if a_qid != qid or vq_qid != qid:
        errors.append(f"quotient label mismatch: bq={qid}, aria={a_qid}, visible={vq_qid}")
    if vq_stratum != stratum:
        errors.append(f"stratum mismatch: bq={stratum}, visible={vq_stratum}")
    if int(a_ch) != page_chapter or int(vc_ch) != page_chapter:
        errors.append(f"chapter mismatch: page={page_chapter:02d}, aria={a_ch}, visible={vc_ch}")
    if a_anchor != anchor or vc_anchor != anchor:
        errors.append(f"anchor mismatch: bq={anchor}, aria={a_anchor}, visible={vc_anchor}")
    if a_reg != regime_short or vc_reg != regime_short:
        errors.append(f"regime mismatch: bq={regime_short}, aria={a_reg}, visible={vc_reg}")
    if a_fiber != fiber or vc_fiber != fiber:
        errors.append(f"fiber count mismatch: bq={fiber}, aria={a_fiber}, visible={vc_fiber}")

    return errors


def check_canonical_page(path: str, page_chapter: int) -> list[str]:
    with open(path, encoding="utf-8") as handle:
        text = handle.read()
    errors: list[str] = []
    for raw in BLOCKQUOTE_TAG.findall(text):
        flat = " ".join(text_of(raw).split())
        stray = STRAY_META_QUOTIENT.search(flat) or STRAY_QUOTIENT.search(flat)
        if stray:
            errors.append(f"forbidden stray quotient blockquote ({stray.group(0)})")

    if page_chapter in (0, 65):
        return errors

    masthead = _find_canonical_masthead(text)
    if masthead is None:
        errors.append("canonical chapter page has no masthead SVG")
        return errors

    open_match = SVG_OPEN_TAG.match(masthead)
    aria_match = ARIA_ATTR.search(open_match.group(1)) if open_match else None
    aria_val = html.unescape(aria_match.group(1)) if aria_match else ""
    aria_ch = CANONICAL_CH.search(aria_val)

    vis_parts = [text_of(t) for t in TEXT_TAG.findall(masthead)]
    vis_text = " ".join(" ".join(vis_parts).split())
    vis_ch = CANONICAL_CH.search(vis_text)
    vis_book = CANONICAL_BOOK.search(vis_text)

    if aria_ch is None:
        errors.append("masthead SVG has no CH aria-label")
    if vis_ch is None:
        errors.append("masthead SVG has no visible CH label")
    if vis_book is None:
        errors.append("masthead SVG has no visible BOOK [IVX]+ label")

    expected = f"{page_chapter:02d}"
    if aria_ch is not None and aria_ch.group(1) != expected:
        errors.append(f"chapter mismatch in aria-label: page={expected}, aria=CH{aria_ch.group(1)}")
    if vis_ch is not None and vis_ch.group(1) != expected:
        errors.append(f"chapter mismatch in visible text: page={expected}, visible=CH{vis_ch.group(1)}")

    return errors


def chapter_from_filename(name: str) -> int | None:
    match = PART_V_CHAPTER_FILE.match(name)
    return int(match.group(1)) if match else None


def canonical_chapter_from_filename(name: str) -> int | None:
    match = CANONICAL_CHAPTER_FILE.match(name)
    if not match:
        return None
    num = int(match.group(1))
    return num if 0 <= num <= 65 else None


def _parse_args(argv: list[str]) -> tuple[str | None, str | None, int]:
    layout: str | None = None
    positionals: list[str] = []
    idx = 1
    while idx < len(argv):
        arg = argv[idx]
        if arg == "--layout":
            if idx + 1 >= len(argv):
                print("usage: surface.py [--layout legacy-105|canonical-64] BOOK_DIR", file=sys.stderr)
                return None, None, 2
            layout = argv[idx + 1]
            idx += 2
        elif arg.startswith("--layout="):
            layout = arg.split("=", 1)[1]
            idx += 1
        elif arg.startswith("-"):
            print("usage: surface.py [--layout legacy-105|canonical-64] BOOK_DIR", file=sys.stderr)
            return None, None, 2
        else:
            positionals.append(arg)
            idx += 1

    if len(positionals) != 1:
        print("usage: surface.py [--layout legacy-105|canonical-64] BOOK_DIR", file=sys.stderr)
        return None, None, 2

    if layout is None:
        layout = default_layout()
    elif layout not in VALID_LAYOUTS:
        print(f"invalid layout: {layout} (expected one of {', '.join(VALID_LAYOUTS)})", file=sys.stderr)
        return None, None, 2

    return positionals[0], layout, 0


def main(argv: list[str]) -> int:
    book_dir, layout, code = _parse_args(argv)
    if code != 0 or book_dir is None or layout is None:
        return code
    if not os.path.isdir(book_dir):
        print(f"not a directory: {book_dir}", file=sys.stderr)
        return 2

    pages_checked = 0
    failures: list[str] = []
    lang_dirs = _localized_subdirs()
    abs_book = os.path.abspath(book_dir)
    for dirpath, dirnames, filenames in os.walk(book_dir):
        if os.path.abspath(dirpath) == abs_book and lang_dirs:
            dirnames[:] = [d for d in dirnames if d not in lang_dirs]
        for name in sorted(filenames):
            if not name.endswith(".html"):
                continue
            full = os.path.join(dirpath, name)
            rel = os.path.relpath(full, book_dir)
            if layout == "canonical-64":
                ch = canonical_chapter_from_filename(os.path.basename(rel))
                if ch is None:
                    continue
                errors = check_canonical_page(full, ch)
                pages_checked += 1
            else:
                ch = chapter_from_filename(os.path.basename(rel))
                errors = check_page(full, ch)
                if errors or ch is not None:
                    pages_checked += 1
            for message in errors:
                failures.append(f"  {rel}: {message}")

    if failures:
        print(f"surface: FAILED ({len(failures)} findings across {pages_checked} pages):")
        for line in failures:
            print(line)
        return 1

    if pages_checked == 0:
        print(f"surface: FAILED (0 pages matched layout {layout} in {book_dir})")
        return 1

    label = "canonical pages" if layout == "canonical-64" else "quotient pages"
    print(f"surface: ok ({pages_checked} {label})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
