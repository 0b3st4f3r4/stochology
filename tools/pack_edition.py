#!/usr/bin/env python3
"""Prepare, validate, and deterministically pack translated Stochology editions.

Pure Python standard-library tool supporting cloud LLM translation workflows:
  1. --prepare-bib <lang>:
     Copies book-src/appendix-c-sources.md into
     target/translation-work/<lang>/appendix-c-sources.md (preserving every
     bibliographic entry verbatim) and prints line-numbered non-citation
     headings, tables, and explanatory prose for translation.
  2. --validate-file <lang> <filename> / --validate <lang>:
     Runs strict lossless structural, mathematical, SVG/HTML, table, script,
     non-truncation, English-leakage, and pt-BR locale checks against book-src/.
  3. --pack <lang>:
     Runs --validate <lang>, writes a deterministic sorted .tar.xz archive at
     translations/editions/<lang>.tar.xz (preset=6, normalized metadata, atomic
     rename), re-opens it to verify all `EXPECTED_FILE_COUNT` members extract cleanly
     (`104` under `canonical-64`, `149` under `legacy-105`), and prints
     the compressed archive size in KiB.
"""

from __future__ import annotations

import argparse
import io
import os
import re
import shutil
import sys
import tarfile
import tempfile
import xml.etree.ElementTree as ET
from collections import Counter
from dataclasses import dataclass, field

import tomllib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BOOK_SRC = os.path.join(ROOT, "book-src")
WORK_ROOT = os.path.join(ROOT, "target", "translation-work")
EDITIONS_DIR = os.path.join(ROOT, "translations", "editions")

with open(os.path.join(ROOT, ".github", "checks", "publishing.toml"), "rb") as _pub_f:
    _PUB = tomllib.load(_pub_f)

_RECON_PATH = os.path.join(ROOT, ".github", "checks", "reconstruction.toml")
_ACTIVE_LAYOUT = "legacy-105"
if os.path.isfile(_RECON_PATH):
    with open(_RECON_PATH, "rb") as _recon_f:
        _ACTIVE_LAYOUT = (
            tomllib.load(_recon_f).get("corpus", {}).get("active_layout", "legacy-105")
        )

SUPPORTED_LANGS: tuple[str, ...] = tuple(_PUB["languages"]["all"])
CJK_LANGS = frozenset(_PUB["languages"]["cjk"])
EXPECTED_FILE_COUNT = (
    104
    if _ACTIVE_LAYOUT == "canonical-64"
    else int(_PUB["site"]["expected_edition_file_count"])
)

# Script regexes for non-Latin target editions.
TARGET_SCRIPT_PATTERNS: dict[str, tuple[str, str]] = {
    lang: (spec["name"], spec["pattern"])
    for lang, spec in _PUB["languages"]["scripts"].items()
}

# Unambiguous English function words that do not occur as ordinary words in any
# of the 11 target languages (checked per prose block outside quotes/code/math).
ENGLISH_FUNCTION_WORDS = frozenset(_PUB["languages"]["english_function_words"])

# Clear European Portuguese (pt-PT) tokens rejected in pt-BR prose.
PT_PT_FORBIDDEN_WORDS = frozenset(_PUB["languages"]["pt_pt_forbidden_words"])

SVG_BLOCK_RE = re.compile(r"<svg\b.*?</svg>", re.DOTALL)
FENCE_BLOCK_RE = re.compile(r"```[^\n]*\n.*?```", re.DOTALL)
INLINE_CODE_RE = re.compile(r"`[^`\n]+`")
DISPLAY_MATH_RE = re.compile(r"\$\$.*?\$\$", re.DOTALL)
INLINE_MATH_RE = re.compile(r"\$[^$]+\$", re.DOTALL)
MD_LINK_RE = re.compile(r"\]\(([^)]+)\)")
FIG_REF_RE = re.compile(r"figures/fig-[^\s)\"'>]+")
LOGO_FIGURE_RE = re.compile(r'<figure\s+class="stoch-figure stoch-logo-figure">')
HTML_ID_RE = re.compile(r'\bid="([^"]+)"')
HTML_CLASS_RE = re.compile(r'\bclass="([^"]+)"')
HTML_A_HREF_RE = re.compile(r'<a\b[^>]*\bhref="([^"]+)"')
HTML_IMG_SRC_RE = re.compile(r'<img\b[^>]*\bsrc="([^"]+)"')
HTML_TAG_RE = re.compile(r"<[^>]+>")
STYLE_BLOCK_RE = re.compile(r"<style\b.*?</style>", re.DOTALL | re.IGNORECASE)
BEGIN_ENV_RE = re.compile(r"\\begin\{([^}]+)\}")
END_ENV_RE = re.compile(r"\\end\{([^}]+)\}")
META_BQ_RE = re.compile(
    r"^>(?>[^\n]*?\b(S0R[1-5])\b)"
    r"(?>[^\n]*?\(`?(Δ)`?\))"
    r"(?>[^\n]*?\b(\d{2,3})\b)"
    r"(?>[^\n]*?`([^`\n]*(?:\(\d,\s*\d,\s*\d\))[^`\n]*)`)"
    r"(?>[^\n]*?`(\d+)`)"
    r"(?>[^\n]*?`(\d+)`)"
    r"(?>[^\n]*?`(\d+)`)",
    re.MULTILINE,
)
PART_V_BQ_RE = re.compile(
    r"^>(?>[^\n]*?\b(S[1-7]R[1-5])\b)"
    r"(?>[^\n]*?\(`?(T[1-7])\*`?\))"
    r"(?>[^\n]*?\b(\d{2,3})\b)"
    r"(?>[^\n]*?`([^`\n]*(?:\(\d,\s*\d,\s*\d\))[^`\n]*)`)"
    r"(?>[^\n]*?`(\d+)`)"
    r"(?>[^\n]*?`(\d+)`)"
    r"(?>[^\n]*?`(\d+)`)",
    re.MULTILINE,
)
_UNESCAPED_PIPE_RE = re.compile(r"(?<!\\)\|")
_URI_SCHEME_RE = re.compile(r"^[a-zA-Z][a-zA-Z0-9+.-]*:")
_URL_RE = re.compile(r"https?://\S+")
_DQ_RE = re.compile(r'"[^"\n]{1,240}"')
_CURVED_DQ_RE = re.compile(r"“[^”\n]{1,240}”")
_GUILL_RE = re.compile(r"«[^»\n]{1,240}»")
_ASCII_WORD_RE = re.compile(r"[A-Za-z]+")
_LATIN_LEGAL_RE = re.compile(r"\b(?:ex\s+post|ipso)\s+facto\b", re.IGNORECASE)
_UNICODE_WORD_RE = re.compile(r"[^\W\d_]+", re.UNICODE)
_KANA_RE = re.compile(r"[\u3040-\u30ff]")
_TARGET_SCRIPT_RES = {
    lang: (label, re.compile(pattern))
    for lang, (label, pattern) in TARGET_SCRIPT_PATTERNS.items()
}


@dataclass
class ValidationReport:
    """Collects per-file and corpus-level validation errors."""

    errors: list[str] = field(default_factory=list)

    def add(self, rel_path: str, msg: str) -> None:
        self.errors.append(f"[{rel_path}] {msg}")

    @property
    def ok(self) -> bool:
        return not self.errors


def validate_lang(lang: str) -> None:
    if lang not in SUPPORTED_LANGS:
        raise ValueError(
            f"Unsupported language {lang!r}. Expected one of: {', '.join(SUPPORTED_LANGS)}"
        )


def expected_relative_files() -> list[str]:
    """Return sorted relative paths of the `EXPECTED_FILE_COUNT` files in book-src/ (`104` canonical-64, `149` legacy-105)."""
    if not os.path.isdir(BOOK_SRC):
        raise FileNotFoundError(f"Missing book-src directory: {BOOK_SRC}")
    md_files = [
        fn
        for fn in os.listdir(BOOK_SRC)
        if fn.endswith(".md") and os.path.isfile(os.path.join(BOOK_SRC, fn))
    ]
    fig_dir = os.path.join(BOOK_SRC, "figures")
    svg_files = [
        f"figures/{fn}"
        for fn in os.listdir(fig_dir)
        if fn.endswith(".svg") and os.path.isfile(os.path.join(fig_dir, fn))
    ]
    files = sorted(md_files + svg_files)
    if len(files) != EXPECTED_FILE_COUNT:
        raise RuntimeError(
            f"Expected {EXPECTED_FILE_COUNT} files in book-src/, found {len(files)}"
        )
    return files


def normalize_rel_filename(lang: str, filename: str) -> str:
    """Normalize a user-supplied filename argument into a safe book-src relative path."""
    norm = filename.replace("\\", "/").strip()
    for prefix in (
        f"target/translation-work/{lang}/",
        "book-src/",
        "./",
    ):
        norm = norm.removeprefix(prefix)
    if os.path.isabs(norm) or ".." in norm.split("/"):
        raise ValueError(f"Unsafe relative filename: {filename!r}")
    return norm


def read_utf8(path: str) -> str:
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def blank_preserving_newlines(match: re.Match[str]) -> str:
    return "\n" * match.group(0).count("\n")


def extract_svg_visible_text(svg_src: str) -> str:
    """Extract human-readable text nodes and aria-labels from an SVG fragment."""
    root = ET.fromstring(svg_src)
    parts: list[str] = []
    for el in root.iter():
        tag_local = el.tag.rsplit("}", 1)[-1].lower()
        if tag_local == "style":
            continue
        if el.text and el.text.strip():
            parts.append(el.text.strip())
        if el.tail and el.tail.strip():
            parts.append(el.tail.strip())
        aria = el.get("aria-label")
        if aria and aria.strip():
            parts.append(aria.strip())
    return " ".join(parts)


def svg_signature(svg_src: str) -> tuple[str | None, Counter[str]]:
    """Parse SVG XML and return (viewBox, multiset of element id attributes)."""
    root = ET.fromstring(svg_src)
    local_tag = root.tag.rsplit("}", 1)[-1].lower()
    if local_tag != "svg":
        raise ValueError(f"Root element is <{local_tag}>, expected <svg>")
    view_box = root.get("viewBox")
    ids = Counter(el.get("id") for el in root.iter() if el.get("id") is not None)
    return view_box, ids


def mask_code(text: str) -> tuple[str, int, int, list[str]]:
    """Strip fenced code blocks and inline code spans, checking delimiter parity.

    Returns (masked_text, fence_count, inline_code_count, structural_errors).
    """
    errs: list[str] = []
    # Count fence delimiter lines outside nothing else
    fence_markers = len(re.findall(r"(?m)^```", text))
    if fence_markers % 2 != 0:
        errs.append(f"Unbalanced ``` fenced code markers ({fence_markers})")
    fences = FENCE_BLOCK_RE.findall(text)
    no_fences = FENCE_BLOCK_RE.sub(blank_preserving_newlines, text)

    # Check inline backticks
    raw_backticks = no_fences.count("`")
    inline_spans = INLINE_CODE_RE.findall(no_fences)
    if raw_backticks != 2 * len(inline_spans):
        errs.append(
            f"Unbalanced or multiline inline backticks (backticks={raw_backticks}, spans={len(inline_spans)})"
        )
    masked = INLINE_CODE_RE.sub(" CODE_SPAN ", no_fences)
    return masked, len(fences), len(inline_spans), errs


def extract_math_metrics(
    masked_no_code: str,
) -> tuple[dict[str, object], list[str]]:
    """Analyze LaTeX delimiters and environments on code-masked text."""
    errs: list[str] = []
    # Replace escaped dollar signs inside prose/math (e.g., $\$1$)
    no_esc = masked_no_code.replace(r"\$", "\u00a4")

    dd_count = no_esc.count("$$")
    if dd_count % 2 != 0:
        errs.append(f"Unbalanced '$$' display math delimiters ({dd_count})")
    display_blocks = DISPLAY_MATH_RE.findall(no_esc)
    for idx, blk in enumerate(display_blocks, 1):
        inner = blk[2:-2]
        if inner.count("$") % 2 != 0:
            errs.append(f"Display math block #{idx} contains odd '$' count")

    no_display = DISPLAY_MATH_RE.sub(blank_preserving_newlines, no_esc)
    # Check per-paragraph inline '$' parity
    para_lines: list[str] = []
    para_start = 1
    for lineno, line in enumerate(no_display.splitlines() + [""], 1):
        if line.strip():
            if not para_lines:
                para_start = lineno
            para_lines.append(line)
        elif para_lines:
            if "\n".join(para_lines).count("$") % 2 != 0:
                errs.append(f"Line {para_start}: paragraph has unclosed '$' inline math")
            para_lines = []

    inline_spans = INLINE_MATH_RE.findall(no_display)
    no_inline = INLINE_MATH_RE.sub(" INLINE_MATH ", no_display)
    stray_dollars = no_inline.count("$")
    if stray_dollars:
        errs.append(f"Found {stray_dollars} unmatched '$' outside math spans")

    # Mask LaTeX line-break double-backslashes (e.g. `\\[10pt]` inside `cases`) so
    # the second backslash before `[` is not miscounted as a `\[` display delimiter.
    no_dbl = no_esc.replace(r"\\", "\u00a5\u00a5")
    paren_open = no_dbl.count(r"\(")
    paren_close = no_dbl.count(r"\)")
    bracket_open = no_dbl.count(r"\[")
    bracket_close = no_dbl.count(r"\]")
    if paren_open != paren_close:
        errs.append(f"Unbalanced \\( ({paren_open}) vs \\) ({paren_close})")
    if bracket_open != bracket_close:
        errs.append(f"Unbalanced \\[ ({bracket_open}) vs \\] ({bracket_close})")

    begin_envs = Counter(BEGIN_ENV_RE.findall(no_esc))
    end_envs = Counter(END_ENV_RE.findall(no_esc))
    if begin_envs != end_envs:
        errs.append(f"Mismatched \\begin/\\end environments: {dict(begin_envs)} vs {dict(end_envs)}")

    metrics: dict[str, object] = {
        "display_blocks": len(display_blocks),
        "inline_spans": len(inline_spans),
        "paren_open": paren_open,
        "paren_close": paren_close,
        "bracket_open": bracket_open,
        "bracket_close": bracket_close,
        "begin_envs": begin_envs,
    }
    return metrics, errs


def extract_tables(masked_no_code_no_svg: str) -> list[list[int]]:
    """Return list of tables, each as a list of unescaped pipe-column counts per row."""
    tables: list[list[int]] = []
    current: list[int] = []
    for line in masked_no_code_no_svg.splitlines():
        s = line.strip()
        if s.startswith("|") and s.endswith("|") and len(s) >= 2:
            # Mask inline math on the row so $|x|$ inside a cell doesn't count as a pipe
            row_masked = INLINE_MATH_RE.sub(" M ", s.replace(r"\$", "\u00a4"))
            pipes = _UNESCAPED_PIPE_RE.findall(row_masked)
            current.append(len(pipes) - 1)
        else:
            if current:
                tables.append(current)
                current = []
    if current:
        tables.append(current)
    return tables


def extract_relative_links(masked_no_code_no_svg: str) -> tuple[Counter[str], Counter[str]]:
    """Extract multisets of relative .md link targets and figures/fig-*.svg references."""
    md_targets: Counter[str] = Counter()
    for m in MD_LINK_RE.finditer(masked_no_code_no_svg):
        target = m.group(1).strip()
        if _URI_SCHEME_RE.match(target):
            continue
        base = target.split("#", 1)[0]
        if base.endswith(".md"):
            md_targets[target] += 1
    fig_refs = Counter(FIG_REF_RE.findall(masked_no_code_no_svg))
    return md_targets, fig_refs


def strip_non_prose_for_lexical_checks(
    text: str, *, is_bib: bool = False
) -> str:
    """Return prose-only text with SVGs, code, math, URLs, HTML tags, and quotes removed."""
    if is_bib:
        lines = [ln for ln in text.splitlines() if not ln.lstrip().startswith("- **")]
        text = "\n".join(lines)

    # Extract readable text from SVGs rather than dropping them completely when
    # checking pt-PT / English leakage? No: SVG text is short labels, not prose blocks.
    # For pt-PT lexical checks we check SVG labels separately or append them cleanly.
    s = SVG_BLOCK_RE.sub("\n", text)
    s = STYLE_BLOCK_RE.sub("\n", s)
    s = FENCE_BLOCK_RE.sub("\n", s)
    s = INLINE_CODE_RE.sub(" ", s)
    s = DISPLAY_MATH_RE.sub("\n", s.replace(r"\$", "\u00a4"))
    s = INLINE_MATH_RE.sub(" ", s)
    s = MD_LINK_RE.sub(" ", s)
    s = _URL_RE.sub(" ", s)
    s = HTML_TAG_RE.sub(" ", s)
    # Strip quoted titles/citations so English paper titles or quotes don't trigger leaks
    s = _DQ_RE.sub(" ", s)
    s = _CURVED_DQ_RE.sub(" ", s)
    return _GUILL_RE.sub(" ", s)


def check_english_leakage(prose: str, rel_path: str, report: ValidationReport) -> None:
    """Detect large untranslated English prose blocks outside quotes/code/math."""
    blocks: list[str] = []
    for chunk in re.split(r"\n\s*\n", prose):
        stripped = chunk.strip()
        if not stripped:
            continue
        # Large markdown tables (like appendix-d) must be checked row-by-row so one
        # untranslated row isn't diluted across 300 translated rows.
        lines = stripped.splitlines()
        if sum(1 for ln in lines if ln.lstrip().startswith("|")) >= 3:
            blocks.extend(lines)
        else:
            blocks.append(stripped)

    for block in blocks:
        words = _ASCII_WORD_RE.findall(block.lower())
        if len(words) < 14:
            continue
        hits = [w for w in words if w in ENGLISH_FUNCTION_WORDS]
        if len(hits) >= 5 and (len(hits) / len(words)) >= 0.17:
            snippet = " ".join(block.split())[:100]
            report.add(
                rel_path,
                f"Possible untranslated English prose block ({len(hits)}/{len(words)} EN function words): {snippet!r}",
            )
            return  # Report first offending block per file to keep output concise


def check_pt_br_locale(
    prose: str, svg_labels: str, rel_path: str, report: ValidationReport
) -> None:
    """Reject clear European Portuguese (pt-PT) lexicon outside quotes/code/URLs."""
    combined = prose + "\n" + svg_labels
    # Preserve universal Latin legal phrases used in pt-BR (*ex post facto*, *ipso facto*)
    combined = _LATIN_LEGAL_RE.sub(" ", combined)
    tokens = _UNICODE_WORD_RE.findall(combined.lower())
    bad = sorted({tok for tok in tokens if tok in PT_PT_FORBIDDEN_WORDS})
    if bad:
        report.add(
            rel_path,
            f"European Portuguese (pt-PT) spelling/lexicon detected for pt-BR: {', '.join(bad)}",
        )


def check_target_script(
    lang: str,
    prose_with_svg_text: str,
    rel_path: str,
    is_svg: bool,
    report: ValidationReport,
) -> None:
    """Verify target script characters are present for non-Latin scripts."""
    if lang not in _TARGET_SCRIPT_RES:
        return
    label, pattern_re = _TARGET_SCRIPT_RES[lang]
    count = len(pattern_re.findall(prose_with_svg_text))
    min_chars = 2 if is_svg else 20
    if count < min_chars:
        report.add(
            rel_path,
            f"Missing/insufficient {label} script characters ({count} < {min_chars})",
        )
    if lang == "ja" and not is_svg:
        # Ensure Japanese prose actually contains Kana, not Chinese-only Hanzi
        kana_count = len(_KANA_RE.findall(prose_with_svg_text))
        if kana_count < 10:
            report.add(
                rel_path,
                f"Insufficient Japanese Kana characters ({kana_count} < 10)",
            )


def check_length_ratio(
    lang: str,
    src_len: int,
    tgt_len: int,
    label: str,
    rel_path: str,
    report: ValidationReport,
) -> None:
    if src_len == 0:
        return
    ratio = tgt_len / src_len
    min_ratio = 0.15 if lang in CJK_LANGS else 0.35
    max_ratio = 3.5
    if ratio < min_ratio or ratio > max_ratio:
        report.add(
            rel_path,
            f"{label} length ratio out of bounds: {ratio:.2f} ({tgt_len}/{src_len}, expected {min_ratio:.2f}..{max_ratio:.2f})",
        )


def _compare_svg_sigs(
    src_svg: str,
    tgt_svg: str,
    rel_path: str,
    report: ValidationReport,
    *,
    label_prefix: str = "SVG",
) -> bool:
    try:
        src_vb, src_ids = svg_signature(src_svg)
    except (ET.ParseError, ValueError) as exc:
        report.add(rel_path, f"Source {label_prefix} parse error: {exc}")
        return False

    try:
        tgt_vb, tgt_ids = svg_signature(tgt_svg)
    except (ET.ParseError, ValueError) as exc:
        report.add(rel_path, f"Malformed XML in {label_prefix}: {exc}")
        return False

    if tgt_vb != src_vb:
        report.add(rel_path, f"{label_prefix} viewBox mismatch: {tgt_vb!r} != {src_vb!r}")
    _check_counter_diff(f"{label_prefix} id", src_ids, tgt_ids, rel_path, report)
    return True


def validate_svg_file(
    lang: str, rel_path: str, src_path: str, tgt_path: str, report: ValidationReport
) -> None:
    src_text = read_utf8(src_path)
    tgt_text = read_utf8(tgt_path)
    if not tgt_text.strip():
        report.add(rel_path, "Empty SVG file")
        return

    if not _compare_svg_sigs(src_text, tgt_text, rel_path, report, label_prefix="SVG"):
        return

    src_labels = extract_svg_visible_text(src_text)
    tgt_labels = extract_svg_visible_text(tgt_text)
    check_length_ratio(lang, len(src_labels), len(tgt_labels), "SVG text", rel_path, report)
    check_target_script(lang, tgt_labels, rel_path, is_svg=True, report=report)
    if lang == "pt-BR":
        check_pt_br_locale("", tgt_labels, rel_path, report)


def check_part_v_and_spine(
    rel_path: str, src_text: str, tgt_text: str, report: ValidationReport
) -> None:
    base = os.path.basename(rel_path)
    m_num = re.match(r"^(\d{2,3})-", base)
    if not m_num:
        return
    ch_num = int(m_num.group(1))
    if _ACTIVE_LAYOUT == "canonical-64":
        # Validates language-neutral epigraph and section spine without hardcoding English `## Bridge`.
        if 0 <= ch_num <= 65 and re.search(
            r"^>\s*(?:Meta-Quotient\s+`?S0R[1-5]|Quotient\s+`?S[1-7]R[1-5]|Layer\s+\d+\s+of\s+Part\s+V)\b",
            tgt_text,
            re.MULTILINE,
        ):
            report.add(
                rel_path,
                "Canonical-64 chapters 00-65 must not carry a Meta-Quotient, Quotient, or Layer blockquote",
            )
        if 1 <= ch_num <= 64:
            if not re.search(r"^>\s+\S", tgt_text, re.MULTILINE):
                report.add(rel_path, "Missing opening epigraph blockquote")
            if not re.search(r"^##\s+\S", tgt_text, re.MULTILINE):
                report.add(rel_path, "Missing '##' section heading")
        return
    if ch_num >= 1:
        # Check 3 numbered outcomes under the first ## heading
        m_h2 = re.search(r"^## .+$", tgt_text, re.MULTILINE)
        if not m_h2:
            report.add(rel_path, "Missing '##' outcomes heading")
        else:
            count = 0
            seen = False
            for line in tgt_text[m_h2.end():].splitlines():
                if re.match(r"^\s*\d+\.\s", line):
                    count += 1
                    seen = True
                elif seen and not line.strip():
                    break
            if count != 3:
                report.add(rel_path, f"Expected 3 numbered outcomes under first '##', found {count}")

    if 51 <= ch_num <= 55:
        src_mbq = META_BQ_RE.search(src_text)
        if src_mbq:
            qid, map_tok, bq_ch, sig, fib, e2e, ctg = src_mbq.groups()
            norm_sig = sig.replace(" ", "")
            bq_lines = [ln for ln in tgt_text.splitlines() if ln.lstrip().startswith(">")]
            matched = False
            for ln in bq_lines:
                split_match = re.search(
                    rf"`{re.escape(fib)}`[^·\n(（]{{1,40}}[(（][^`\n)）]*`(\d+)`[^`\n)）]*`(\d+)`[^)\n）]*[)）]",
                    ln,
                )
                if (
                    re.search(rf"\b{re.escape(qid)}\b", ln)
                    and map_tok in ln
                    and re.search(rf"\b{re.escape(bq_ch)}\b", ln)
                    and norm_sig in ln.replace(" ", "")
                    and split_match is not None
                    and split_match.groups() == (e2e, ctg)
                ):
                    matched = True
                    break
            if not matched:
                report.add(
                    rel_path,
                    f"Missing/corrupted Part V S0 blockquote preserving Meta-Quotient {qid}, {map_tok}, Chapter {bq_ch}, {sig}, {fib} ({e2e}/{ctg})",
                )
    elif 56 <= ch_num <= 90:
        src_bq = PART_V_BQ_RE.search(src_text)
        if src_bq:
            qid, anchor, bq_ch, sig, fib, endo, exo = src_bq.groups()
            norm_sig = sig.replace(" ", "")
            bq_lines = [ln for ln in tgt_text.splitlines() if ln.lstrip().startswith(">")]
            matched = False
            for ln in bq_lines:
                if (
                    re.search(rf"\b{re.escape(qid)}\b", ln)
                    and re.search(rf"\b{re.escape(anchor)}\*", ln)
                    and re.search(rf"\b{re.escape(bq_ch)}\b", ln)
                    and norm_sig in ln.replace(" ", "")
                    and re.search(rf"\b{re.escape(fib)}\b", ln)
                    and re.search(rf"\b{re.escape(endo)}\b", ln)
                    and re.search(rf"\b{re.escape(exo)}\b", ln)
                ):
                    matched = True
                    break
            if not matched:
                report.add(
                    rel_path,
                    f"Missing/corrupted Part V blockquote preserving Quotient {qid}, {anchor}*, Chapter {bq_ch}, {sig}, {fib} ({endo}/{exo})",
                )
    elif 91 <= ch_num <= 104:
        if re.search(r"^>\s*(?:Meta-Quotient\s+`?S0R[1-5]|Quotient\s+`?S[1-7]R[1-5]|Layer\s+\d+\s+of\s+Part\s+V)\b", tgt_text, re.MULTILINE):
            report.add(rel_path, "Chapters 91-104 must not carry a Part V Meta-Quotient, Quotient, or Layer blockquote")


def _check_counter_diff(
    label: str,
    src_cnt: Counter[str],
    tgt_cnt: Counter[str],
    rel_path: str,
    report: ValidationReport,
) -> None:
    if tgt_cnt != src_cnt:
        missing = list((src_cnt - tgt_cnt).elements())
        extra = list((tgt_cnt - src_cnt).elements())
        report.add(rel_path, f"{label} mismatch (missing={missing[:5]}, extra={extra[:5]})")


def check_index_html(
    src_text: str, tgt_text: str, rel_path: str, report: ValidationReport
) -> None:
    """Verify index.md preserves HTML IDs, classes, <svg> blocks, <a href>, and <img>."""
    _check_counter_diff("HTML id", Counter(HTML_ID_RE.findall(src_text)), Counter(HTML_ID_RE.findall(tgt_text)), rel_path, report)
    _check_counter_diff(
        "CSS class",
        Counter(" ".join(c.split()) for c in HTML_CLASS_RE.findall(src_text)),
        Counter(" ".join(c.split()) for c in HTML_CLASS_RE.findall(tgt_text)),
        rel_path,
        report,
    )
    _check_counter_diff("<a href> target", Counter(HTML_A_HREF_RE.findall(src_text)), Counter(HTML_A_HREF_RE.findall(tgt_text)), rel_path, report)
    _check_counter_diff("<img src>", Counter(HTML_IMG_SRC_RE.findall(src_text)), Counter(HTML_IMG_SRC_RE.findall(tgt_text)), rel_path, report)


def validate_markdown_file(
    lang: str, rel_path: str, src_path: str, tgt_path: str, report: ValidationReport
) -> None:
    src_text = read_utf8(src_path)
    tgt_text = read_utf8(tgt_path)
    if not tgt_text.strip():
        report.add(rel_path, "Empty markdown file")
        return

    # 1. Inline <svg> blocks & <figure class="stoch-figure stoch-logo-figure">
    src_logo_figs = len(LOGO_FIGURE_RE.findall(src_text))
    tgt_logo_figs = len(LOGO_FIGURE_RE.findall(tgt_text))
    if tgt_logo_figs != src_logo_figs:
        report.add(
            rel_path,
            f'<figure class="stoch-figure stoch-logo-figure"> count mismatch: {tgt_logo_figs} != {src_logo_figs}',
        )

    src_svgs = SVG_BLOCK_RE.findall(src_text)
    tgt_svgs = SVG_BLOCK_RE.findall(tgt_text)
    svg_label_chunks: list[str] = []
    if len(tgt_svgs) != len(src_svgs):
        report.add(rel_path, f"Inline <svg> block count mismatch: {len(tgt_svgs)} != {len(src_svgs)}")
    else:
        for idx, (s_svg, t_svg) in enumerate(zip(src_svgs, tgt_svgs), 1):
            if _compare_svg_sigs(s_svg, t_svg, rel_path, report, label_prefix=f"Inline <svg> #{idx}"):
                svg_label_chunks.append(extract_svg_visible_text(t_svg))

    # 2. index.md HTML checks
    if rel_path == "index.md":
        check_index_html(src_text, tgt_text, rel_path, report)

    # 3. Code blocks & spans
    src_no_svg = SVG_BLOCK_RE.sub("\n", src_text)
    tgt_no_svg = SVG_BLOCK_RE.sub("\n", tgt_text)
    src_masked, src_fences, src_code_spans, src_code_errs = mask_code(src_no_svg)
    tgt_masked, tgt_fences, tgt_code_spans, tgt_code_errs = mask_code(tgt_no_svg)
    for err in src_code_errs:
        report.add(rel_path, f"Source code error: {err}")
    for err in tgt_code_errs:
        report.add(rel_path, err)
    if tgt_fences != src_fences:
        report.add(rel_path, f"Fenced code block count mismatch: {tgt_fences} != {src_fences}")
    if tgt_code_spans != src_code_spans:
        report.add(rel_path, f"Inline code span count mismatch: {tgt_code_spans} != {src_code_spans}")

    # 4. Math delimiters & environments
    src_math, src_math_errs = extract_math_metrics(src_masked)
    tgt_math, tgt_math_errs = extract_math_metrics(tgt_masked)
    for err in src_math_errs:
        report.add(rel_path, f"Source math error: {err}")
    for err in tgt_math_errs:
        report.add(rel_path, err)
    for key in (
        "display_blocks",
        "inline_spans",
        "paren_open",
        "paren_close",
        "bracket_open",
        "bracket_close",
        "begin_envs",
    ):
        if tgt_math[key] != src_math[key]:
            report.add(rel_path, f"Math {key} mismatch: {tgt_math[key]} != {src_math[key]}")

    # 5. Relative links & figure references
    src_md_links, src_fig_refs = extract_relative_links(src_masked)
    tgt_md_links, tgt_fig_refs = extract_relative_links(tgt_masked)
    _check_counter_diff("Relative .md link", src_md_links, tgt_md_links, rel_path, report)
    _check_counter_diff("Figure reference", src_fig_refs, tgt_fig_refs, rel_path, report)

    # 6. Markdown table row/column structure
    src_tables = extract_tables(src_masked)
    tgt_tables = extract_tables(tgt_masked)
    if tgt_tables != src_tables:
        if len(tgt_tables) != len(src_tables):
            report.add(rel_path, f"Markdown table count mismatch: {len(tgt_tables)} != {len(src_tables)}")
        else:
            for ti, (st, tt) in enumerate(zip(src_tables, tgt_tables), 1):
                if tt != st:
                    report.add(
                        rel_path,
                        f"Table #{ti} structure mismatch: {len(tt)} rows (cols {set(tt)}) != {len(st)} rows (cols {set(st)})",
                    )
                    break

    # 7. Part V > Quotient SiRj and chapter spine
    check_part_v_and_spine(rel_path, src_text, tgt_text, report)

    # 8. Bibliography verbatim check for appendix-c-sources.md
    is_bib = rel_path == "appendix-c-sources.md"
    if is_bib:
        src_bib = [ln for ln in src_text.splitlines() if ln.lstrip().startswith("- **")]
        tgt_bib = [ln for ln in tgt_text.splitlines() if ln.lstrip().startswith("- **")]
        if tgt_bib != src_bib:
            report.add(
                rel_path,
                f"Bibliography citation lines modified ({len(tgt_bib)} entries vs {len(src_bib)} verbatim expected)",
            )

    # 9. Non-truncation length check (non-SVG text, plus visible HTML text for index.md)
    check_length_ratio(
        lang,
        len(src_no_svg.strip()),
        len(tgt_no_svg.strip()),
        "Markdown",
        rel_path,
        report,
    )
    if rel_path == "index.md":
        src_vis = " ".join(HTML_TAG_RE.sub(" ", STYLE_BLOCK_RE.sub(" ", src_no_svg)).split())
        tgt_vis = " ".join(HTML_TAG_RE.sub(" ", STYLE_BLOCK_RE.sub(" ", tgt_no_svg)).split())
        check_length_ratio(lang, len(src_vis), len(tgt_vis), "index.md visible text", rel_path, report)

    # 10. Target script, English leakage, and pt-BR locale
    prose = strip_non_prose_for_lexical_checks(tgt_text, is_bib=is_bib)
    svg_labels = " ".join(svg_label_chunks)
    check_target_script(lang, prose + "\n" + svg_labels, rel_path, is_svg=False, report=report)
    check_english_leakage(prose, rel_path, report)
    if lang == "pt-BR":
        check_pt_br_locale(prose, svg_labels, rel_path, report)


def validate_one_file(lang: str, rel_path: str, report: ValidationReport) -> None:
    src_path = os.path.join(BOOK_SRC, rel_path)
    tgt_path = os.path.join(WORK_ROOT, lang, rel_path)
    if not os.path.isfile(src_path):
        report.add(rel_path, f"Not a valid book-src file: {src_path}")
        return
    if not os.path.isfile(tgt_path):
        report.add(rel_path, f"Missing translated file: {os.path.relpath(tgt_path, ROOT)}")
        return
    if rel_path.endswith(".svg"):
        validate_svg_file(lang, rel_path, src_path, tgt_path, report)
    else:
        validate_markdown_file(lang, rel_path, src_path, tgt_path, report)


def cmd_prepare_bib(lang: str) -> int:
    validate_lang(lang)
    src_bib = os.path.join(BOOK_SRC, "appendix-c-sources.md")
    dest_dir = os.path.join(WORK_ROOT, lang)
    dest_bib = os.path.join(dest_dir, "appendix-c-sources.md")
    os.makedirs(dest_dir, exist_ok=True)
    shutil.copy2(src_bib, dest_bib)

    lines = read_utf8(src_bib).splitlines()
    in_figure = False
    bib_start: int | None = None
    bib_end: int | None = None
    bib_count = 0
    translatable_lines: list[tuple[int, str]] = []
    svg_text_lines: list[tuple[int, str]] = []

    for lineno, line in enumerate(lines, 1):
        s = line.strip()
        if s.startswith("<figure"):
            in_figure = True
        if in_figure:
            if "aria-label=" in line or "<text" in line:
                svg_text_lines.append((lineno, s))
            if s.startswith("</figure"):
                in_figure = False
            continue
        if s.startswith("- **"):
            bib_count += 1
            if bib_start is None:
                bib_start = lineno
            bib_end = lineno
            continue
        if s and s != "---":
            translatable_lines.append((lineno, line))

    print(f"Prepared {os.path.relpath(dest_bib, ROOT)} ({bib_count} verbatim bibliography entries preserved).")
    print(f"VERBATIM CITATION RANGE (DO NOT EDIT): lines {bib_start}–{bib_end} ({bib_count} lines starting with '- **').")
    print("\nSVG masthead lines containing translatable labels:")
    for lineno, text in svg_text_lines:
        print(f"  L{lineno:04d}: {text}")
    print("\nNon-citation headings, table rows, and prose lines to translate:")
    for lineno, text in translatable_lines:
        print(f"  L{lineno:04d}: {text}")
    return 0


def cmd_validate_file(lang: str, filename: str) -> int:
    validate_lang(lang)
    rel_path = normalize_rel_filename(lang, filename)
    expected = set(expected_relative_files())
    if rel_path not in expected:
        print(f"ERROR: {rel_path!r} is not one of the {EXPECTED_FILE_COUNT} expected book-src files.", file=sys.stderr)
        return 1
    report = ValidationReport()
    validate_one_file(lang, rel_path, report)
    if report.ok:
        print(f"OK [{lang}] {rel_path}")
        return 0
    for err in report.errors:
        print(f"FAIL {err}", file=sys.stderr)
    return 1


def check_summary_h1_parity(lang: str, report: ValidationReport) -> None:
    """Ensure every SUMMARY.md chapter/appendix link title matches its target file's H1."""
    if _ACTIVE_LAYOUT != "canonical-64":
        return
    sum_path = os.path.join(WORK_ROOT, lang, "SUMMARY.md")
    if not os.path.isfile(sum_path):
        return
    for lineno, line in enumerate(read_utf8(sum_path).splitlines(), 1):
        for m in re.finditer(r"\[([^\]]+)\]\(([^)#]+\.md)\)", line):
            nav_title, target = m.group(1).strip(), m.group(2).strip()
            if target == "index.md" or _URI_SCHEME_RE.match(target):
                continue
            target_path = os.path.join(WORK_ROOT, lang, target)
            if not os.path.isfile(target_path):
                continue
            first_line = read_utf8(target_path).splitlines()[0] if read_utf8(target_path).splitlines() else ""
            if first_line.startswith("# "):
                h1_title = first_line[2:].strip()
                if nav_title != h1_title:
                    report.add(
                        "SUMMARY.md",
                        f"L{lineno}: title {nav_title!r} != {target} H1 {h1_title!r}",
                    )


def run_full_validation(lang: str) -> tuple[ValidationReport, list[str]]:
    validate_lang(lang)
    expected = expected_relative_files()
    report = ValidationReport()
    for rel_path in expected:
        validate_one_file(lang, rel_path, report)
    check_summary_h1_parity(lang, report)
    return report, expected


def cmd_validate(lang: str) -> int:
    report, expected = run_full_validation(lang)
    if report.ok:
        print(f"OK [{lang}] All {len(expected)} files validated losslessly.")
        return 0
    for err in report.errors:
        print(f"FAIL {err}", file=sys.stderr)
    print(f"Validation FAILED for {lang}: {len(report.errors)} issue(s).", file=sys.stderr)
    return 1


def _verify_tar_xz(archive_path: str, expected: list[str]) -> None:
    """Re-open archive and verify all `EXPECTED_FILE_COUNT` members extract cleanly into a temp dir."""
    with tempfile.TemporaryDirectory(prefix="verify-pack-") as tmpdir:
        abs_dest = os.path.abspath(tmpdir)
        seen: list[str] = []
        with tarfile.open(archive_path, "r:xz") as tf:
            for member in tf.getmembers():
                if not member.isfile():
                    raise ValueError(f"Non-regular tar member {member.name!r}")
                if os.path.isabs(member.name) or ".." in member.name.split("/"):
                    raise ValueError(f"Unsafe tar member path {member.name!r}")
                target = os.path.abspath(os.path.join(abs_dest, member.name))
                if not target.startswith(abs_dest + os.sep):
                    raise ValueError(f"Traversal tar member {member.name!r}")
                os.makedirs(os.path.dirname(target), exist_ok=True)
                src_f = tf.extractfile(member)
                if src_f is None:
                    raise ValueError(f"Unreadable tar member {member.name!r}")
                with src_f, open(target, "wb") as out_f:
                    shutil.copyfileobj(src_f, out_f)
                if os.path.getsize(target) != member.size:
                    raise ValueError(f"Extracted size mismatch for {member.name!r}")
                seen.append(member.name)
        if seen != expected:
            raise ValueError(
                f"Archive member list mismatch: got {len(seen)} members, expected {len(expected)} sorted paths"
            )


def cmd_pack(lang: str) -> int:
    report, expected = run_full_validation(lang)
    if not report.ok:
        for err in report.errors:
            print(f"FAIL {err}", file=sys.stderr)
        print(f"Aborting --pack {lang}: {len(report.errors)} validation failure(s).", file=sys.stderr)
        return 1

    os.makedirs(EDITIONS_DIR, exist_ok=True)
    out_path = os.path.join(EDITIONS_DIR, f"{lang}.tar.xz")
    tmp_path = os.path.join(EDITIONS_DIR, f".{lang}.tar.xz.tmp.{os.getpid()}")

    try:
        with tarfile.open(tmp_path, "w:xz", format=tarfile.USTAR_FORMAT, preset=6) as tf:
            for rel_path in expected:
                src_file = os.path.join(WORK_ROOT, lang, rel_path)
                with open(src_file, "rb") as fh:
                    data = fh.read()
                ti = tarfile.TarInfo(name=rel_path)
                ti.size = len(data)
                ti.mtime = 0
                ti.uid = 0
                ti.gid = 0
                ti.uname = ""
                ti.gname = ""
                ti.mode = 0o644
                ti.type = tarfile.REGTYPE
                tf.addfile(ti, io.BytesIO(data))

        _verify_tar_xz(tmp_path, expected)
        os.replace(tmp_path, out_path)
    finally:
        if os.path.exists(tmp_path):
            os.unlink(tmp_path)

    size_kib = os.path.getsize(out_path) / 1024.0
    print(
        f"PACKED {os.path.relpath(out_path, ROOT)}: {len(expected)} members verified, {size_kib:.1f} KiB"
    )
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Prepare, validate, and deterministically pack translated Stochology editions."
    )
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument(
        "--prepare-bib",
        metavar="LANG",
        help="Copy appendix-c-sources.md to target/translation-work/<lang>/ and list non-citation lines.",
    )
    group.add_argument(
        "--validate-file",
        nargs=2,
        metavar=("LANG", "FILENAME"),
        help="Validate a single translated file in target/translation-work/<lang>/ against book-src/.",
    )
    group.add_argument(
        "--validate",
        metavar="LANG",
        help="Validate all translated files in target/translation-work/<lang>/ against book-src/ (EXPECTED_FILE_COUNT).",
    )
    group.add_argument(
        "--pack",
        metavar="LANG",
        help="Validate <lang> and pack deterministic translations/editions/<lang>.tar.xz.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        if args.prepare_bib:
            return cmd_prepare_bib(args.prepare_bib)
        if args.validate_file:
            return cmd_validate_file(args.validate_file[0], args.validate_file[1])
        if args.validate:
            return cmd_validate(args.validate)
        if args.pack:
            return cmd_pack(args.pack)
    except ValueError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
