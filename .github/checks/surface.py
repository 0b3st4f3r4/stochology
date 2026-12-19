#!/usr/bin/env python3
"""Check the built Part V HTML pages against the published-surface clause of
AGENTS.md §V-8 (Quotient 1 edition).

Every page that belongs to one chapter in Part V (51-90) carries four printed
objects declaring its quotient identity: for S0 (51-55), the blockquote
(`Meta-Quotient S0Rj ...`), masthead SVG `aria-label`, and two visible `<text>`
lines (`PART V · STRATUM S0 · META-QUOTIENT S0Rj` and `CHNN · Δ · Rj · F STRATUM-TRIPLE[S]`);
for S1-S7 (56-90), the blockquote (`Quotient SiRj ...`), masthead SVG `aria-label`,
and two visible uppercase `<text>` lines (`PART V · STRATUM Si · QUOTIENT SiRj`
and `CHNN · Ta* · Rj · F TRIPLE[S]`).
"""

from __future__ import annotations

import html
import os
import re
import sys

BLOCKQUOTE_TAG = re.compile(r"<blockquote\b[^>]*>(.*?)</blockquote>", re.DOTALL)
SVG_TAG = re.compile(r"<svg\b[^>]*>.*?</svg>", re.DOTALL)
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
        if len(meta_quotes) > 1 or page_chapter is None:
            return []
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
    if not quotient_quotes:
        return []
    if len(quotient_quotes) > 1 or page_chapter is None:
        return []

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


def chapter_from_filename(name: str) -> int | None:
    match = PART_V_CHAPTER_FILE.match(name)
    return int(match.group(1)) if match else None


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print("usage: surface.py BOOK_DIR", file=sys.stderr)
        return 2
    book_dir = argv[1]
    if not os.path.isdir(book_dir):
        print(f"not a directory: {book_dir}", file=sys.stderr)
        return 2

    pages_checked = 0
    failures: list[str] = []
    for dirpath, _, filenames in os.walk(book_dir):
        for name in sorted(filenames):
            if not name.endswith(".html"):
                continue
            full = os.path.join(dirpath, name)
            rel = os.path.relpath(full, book_dir)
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

    print(f"surface: ok ({pages_checked} quotient pages)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
