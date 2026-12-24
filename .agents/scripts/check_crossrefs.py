#!/usr/bin/env python3
"""Deterministic prose cross-reference, Bridge handoff, and Layer-0 orchestrator.

Complements .github/checks/structure.py (which already validates relative markdown
links, #anchors, spine counts, Table B.1, citations, concordance, and guard sites).
Checks:
  1. Out-of-range prose references (Chapter > 104, Layer > 35, Appendix > G,
     Stratum > VII, Reflexive Brake > 4, Falsifier > F5, or invalid Appendix subsections).
  2. Sequential ## Bridge handoffs (Ch. NN -> Ch. NN+1 or Part conclusion on boundary).
  3. Unlinked prose cross-reference density (advisory for coherence-editor).
  4. --full-report mode: runs all 8 Layer-0 checks (structure.py plus check_graphs.py,
     check_notation.py, check_symbolic_math.py, check_style_and_citations.py,
     check_custody_provenance.py, check_egm_drift.py, and check_crossrefs.py) into reports/reviews/00-deterministic-report*.md.
"""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
import urllib.parse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

_SCRIPTS_DIR = str(Path(__file__).resolve().parent)
if _SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, _SCRIPTS_DIR)

from _common import (
    BOOK_SRC,
    ROOT,
    VALID_LAYOUTS,
    add_report_args,
    emit_cli_report,
    load_active_layout,
    resolve_files,
    strip_non_prose,
)

REVIEWS_DIR = ROOT / "reports" / "reviews"

MD_LINK_RE = re.compile(r"\[([^\]]+)\]\(([^)]+)\)")

PROSE_CHAPTER_RE = re.compile(r"\bChapters?\s+(\d{1,3})\b")
PROSE_LAYER_RE = re.compile(r"\bLayers?\s+(\d{1,3})\b")
PROSE_APPENDIX_RE = re.compile(r"\bAppendix\s+([A-Z])(?:\.(\d+))?\b")
PROSE_BRAKE_RE = re.compile(r"\bReflexive\s+Brakes?\s+(\d+)\b")
PROSE_FALSIFIER_RE = re.compile(r"\bFalsifiers?\s+F(\d+)\b")

PART_LAST_CHAPTER = {
    8: "part-i-conclusion.md",
    26: "part-ii-conclusion.md",
    41: "part-iii-conclusion.md",
    50: "part-iv-conclusion.md",
    90: "part-v-conclusion.md",
    97: "part-vi-conclusion.md",
    104: "part-vii-conclusion.md",
}

BOOK_LAST_CHAPTER = {
    6: "book-i-conclusion.md",
    14: "book-ii-conclusion.md",
    22: "book-iii-conclusion.md",
    30: "book-iv-conclusion.md",
    38: "book-v-conclusion.md",
    50: "book-vi-conclusion.md",
    57: "book-vii-conclusion.md",
    64: "book-viii-conclusion.md",
}


def load_summary_and_appendices() -> tuple[dict[int, dict], dict[str, set[str]]]:
    summary = (BOOK_SRC / "SUMMARY.md").read_text(encoding="utf-8")
    chapters: dict[int, dict] = {}
    for title, target in MD_LINK_RE.findall(summary):
        base = urllib.parse.unquote(target.split("#", 1)[0].strip())
        m = re.match(r"^(\d{2,3})-.*\.md$", base)
        if m:
            num = int(m.group(1))
            chapters[num] = {"file": base, "title": title.strip()}

    app_sections: dict[str, set[str]] = {}
    for letter in ("A", "B", "C", "D", "E", "F", "G"):
        matches = sorted(BOOK_SRC.glob(f"appendix-{letter.lower()}-*.md"))
        secs: set[str] = set()
        if matches:
            text = matches[0].read_text(encoding="utf-8")
            for hm in re.finditer(rf"^##+\s+{letter}\.(\d+)\b", text, re.MULTILINE):
                secs.add(hm.group(1))
        app_sections[letter] = secs
    return chapters, app_sections


def check_bridge_handoff(
    path: Path,
    text: str,
    chapters: dict[int, dict],
    *,
    layout: str = "legacy-105",
) -> dict | None:
    is_canonical = layout == "canonical-64"
    max_chapter = 65 if is_canonical else 104
    boundary_map = BOOK_LAST_CHAPTER if is_canonical else PART_LAST_CHAPTER
    m = re.match(r"^(\d{2,3})-.*\.md$", path.name)
    if not m:
        return None
    ch_num = int(m.group(1))
    if ch_num == 0 or (is_canonical and ch_num == 65):
        return None
    bridge_pos = text.rfind("## Bridge")
    if bridge_pos < 0:
        return {"file": path.name, "status": "missing_bridge_heading", "expected": None}

    bridge = text[bridge_pos:]
    targets = {urllib.parse.unquote(t.split("#", 1)[0].strip()) for _, t in MD_LINK_RE.findall(bridge)}

    # Check either Chapter NN+1 or Part/Book boundary conclusion (plus 65-epilogue.md for Ch. 64 in canonical-64)
    expected_candidates: list[str] = []
    if ch_num < max_chapter and (ch_num + 1) in chapters:
        expected_candidates.append(chapters[ch_num + 1]["file"])
    if ch_num in boundary_map:
        expected_candidates.append(boundary_map[ch_num])
    if is_canonical and ch_num == 64 and "65-epilogue.md" not in expected_candidates:
        expected_candidates.append("65-epilogue.md")

    matched = any(cand in targets for cand in expected_candidates)
    if not matched and ch_num < max_chapter:
        nxt = ch_num + 1
        if re.search(rf"\bChapter\s+0?{nxt}\b", bridge):
            matched = True
        elif is_canonical and ch_num == 64 and re.search(r"\bEpilogue\b", bridge, re.IGNORECASE):
            matched = True
        elif nxt in chapters:
            # Allow clean title match when chapter links without number
            clean_title = chapters[nxt]["title"].split(":", 1)[-1].strip().lower()
            if clean_title and clean_title[:24] in bridge.lower():
                matched = True

    return {
        "file": path.name,
        "chapter": ch_num,
        "status": "ok" if matched else "missing_next_handoff",
        "expected": expected_candidates,
        "linked_targets": sorted(targets),
    }


def analyze(file_arg: str | None = None, *, layout: str | None = None) -> dict:
    active_layout = load_active_layout(layout)
    is_canonical = active_layout == "canonical-64"
    max_chapter = 65 if is_canonical else 104
    chapters, app_sections = load_summary_and_appendices()
    paths = [p for p in resolve_files(file_arg) if p.name != "SUMMARY.md"]

    blocking: list[dict] = []
    bridge_issues: list[dict] = []
    unlinked_summary: list[dict] = []

    for path in paths:
        raw = path.read_text(encoding="utf-8")
        cleaned = strip_non_prose(raw)

        for line_no, line in enumerate(cleaned.splitlines(), 1):
            for m in PROSE_CHAPTER_RE.finditer(line):
                num = int(m.group(1))
                if num > max_chapter:
                    blocking.append({"file": path.name, "line": line_no, "token": m.group(0), "reason": f"Chapter number > {max_chapter}"})
            if not (is_canonical and path.name == "appendix-b-architecture-verification.md"):
                for m in PROSE_LAYER_RE.finditer(line):
                    num = int(m.group(1))
                    if not (1 <= num <= 35):
                        blocking.append({"file": path.name, "line": line_no, "token": m.group(0), "reason": "Layer number outside 1..35"})
            for m in PROSE_APPENDIX_RE.finditer(line):
                letter, sub = m.group(1), m.group(2)
                # External paper locators in Appendix C/D (e.g., "(Appendix H)" in Lewis et al. 2020)
                if path.name in ("appendix-c-sources.md", "appendix-d-claim-ledger.md"):
                    ctx_before = line[max(0, m.start() - 2) : m.start()]
                    if "(" in ctx_before or line.lstrip().startswith("|"):
                        continue
                if letter not in app_sections:
                    blocking.append({"file": path.name, "line": line_no, "token": m.group(0), "reason": f"Unknown Appendix {letter}"})
                elif sub and app_sections[letter] and sub not in app_sections[letter]:
                    blocking.append({
                        "file": path.name,
                        "line": line_no,
                        "token": m.group(0),
                        "reason": f"Appendix {letter}.{sub} not among headings {sorted(app_sections[letter])}",
                    })
            for m in PROSE_BRAKE_RE.finditer(line):
                if not (1 <= int(m.group(1)) <= 4):
                    blocking.append({"file": path.name, "line": line_no, "token": m.group(0), "reason": "Reflexive Brake outside 1..4"})
            for m in PROSE_FALSIFIER_RE.finditer(line):
                if not (1 <= int(m.group(1)) <= 5):
                    blocking.append({"file": path.name, "line": line_no, "token": m.group(0), "reason": "Falsifier outside F1..F5"})

        # Count unlinked prose references outside markdown link brackets
        no_links = MD_LINK_RE.sub("", cleaned)
        unlinked_ch = len(PROSE_CHAPTER_RE.findall(no_links))
        unlinked_app = len(PROSE_APPENDIX_RE.findall(no_links))
        if unlinked_ch + unlinked_app > 0:
            unlinked_summary.append({
                "file": path.name,
                "unlinked_chapter_mentions": unlinked_ch,
                "unlinked_appendix_mentions": unlinked_app,
            })

        b = check_bridge_handoff(path, cleaned, chapters, layout=active_layout)
        if b and b["status"] != "ok":
            bridge_issues.append(b)

    return {
        "summary": {
            "files_scanned": len(paths),
            "blocking_count": len(blocking),
            "bridge_handoff_warnings": len(bridge_issues),
            "files_with_unlinked_prose_refs": len(unlinked_summary),
        },
        "blocking": blocking,
        "bridge_issues": bridge_issues,
        "unlinked_hotspots": sorted(
            unlinked_summary,
            key=lambda r: -(r["unlinked_chapter_mentions"] + r["unlinked_appendix_mentions"]),
        ),
    }


def format_markdown(report: dict) -> str:
    s = report["summary"]
    status = "PASS" if s["blocking_count"] == 0 else "FAIL"
    lines = ["# Prose Cross-Reference & Bridge Handoff Audit", ""]
    lines.append(
        f"- **Status:** `{status}` · Scanned `{s['files_scanned']}` files · "
        f"`{s['blocking_count']}` out-of-range prose references · "
        f"`{s['bridge_handoff_warnings']}` Bridge sequential handoff warnings"
    )
    if report["blocking"]:
        lines.extend(["", "## Blocking Out-of-Range References", "", "| File | Line | Token | Reason |", "| :--- | :---: | :--- | :--- |"])
        for b in report["blocking"]:
            lines.append(f"| `{b['file']}` | {b['line']} | `{b['token']}` | {b['reason']} |")

    if report["bridge_issues"]:
        lines.extend(["", "## Bridge Sequential Handoff Warnings", "", "| File | Status | Expected Next | Linked in Bridge |", "| :--- | :--- | :--- | :--- |"])
        for bi in report["bridge_issues"]:
            lines.append(
                f"| `{bi['file']}` | `{bi['status']}` | `{', '.join(bi['expected'] or [])}` | `{', '.join(bi['linked_targets'])}` |"
            )

    if report["unlinked_hotspots"]:
        lines.extend(["", "## Top Unlinked Prose Cross-References (Advisory)", "", "| File | Unlinked `Chapter N` | Unlinked `Appendix X` |", "| :--- | :---: | :---: |"])
        for row in report["unlinked_hotspots"][:20]:
            lines.append(f"| `{row['file']}` | {row['unlinked_chapter_mentions']} | {row['unlinked_appendix_mentions']} |")

    return "\n".join(lines) + "\n"


_SUITE_GATES: tuple[tuple[str, tuple[str, ...], str], ...] = (
    (".github/checks/structure.py", (), "CI gates (§V-1..§V-10, math, links, B.1, ledger, concordance)"),
    (".agents/scripts/check_graphs.py", ("--markdown",), "`G1` DAG acyclicity, `Cone(Q_i)`, zero-axis inheritance, `J(7,3)`"),
    (".agents/scripts/check_notation.py", ("--markdown",), "13 symbol-collision families & LaTeX macro hygiene"),
    (".agents/scripts/check_symbolic_math.py", ("--markdown",), "SymPy/NumPy symbolic proofs for 13 core mathematical claims"),
    (".agents/scripts/check_style_and_citations.py", ("--markdown",), "Running-prose em-dashes, invisible watermarks, DOI/arXiv syntax"),
    (".agents/scripts/check_custody_provenance.py", ("--strict-bloat", "--markdown"), "Custody-tier classification, prose-bloat delta & Git trailers"),
    (".agents/scripts/check_egm_drift.py", ("--markdown",), "EGM contract coverage, `[file:symbol]` resolution & Lean module count"),
)


def run_full_deterministic_suite(layout: str | None = None) -> int:
    now_utc = datetime.now(timezone.utc)
    stamp = now_utc.strftime("%Y%m%d-%H%M")
    REVIEWS_DIR.mkdir(parents=True, exist_ok=True)
    active_layout = load_active_layout(layout) if layout is not None else None

    def _run_gate(item: tuple[str, tuple[str, ...], str]) -> subprocess.CompletedProcess[str]:
        rel_path, cli_args, _ = item
        extra_args = (
            ("--layout", active_layout)
            if active_layout is not None and rel_path in (".github/checks/structure.py", ".agents/scripts/check_graphs.py")
            else ()
        )
        cmd = [sys.executable, str(ROOT / rel_path), *cli_args, *extra_args]
        try:
            return subprocess.run(
                cmd,
                cwd=ROOT,
                capture_output=True,
                text=True,
                timeout=120,
                check=False,
            )
        except subprocess.TimeoutExpired:
            return subprocess.CompletedProcess(cmd, 124, "", "TIMEOUT after 120s")

    with ThreadPoolExecutor(max_workers=len(_SUITE_GATES)) as pool:
        procs = list(pool.map(_run_gate, _SUITE_GATES))
    ci_out = procs[0].stdout.strip() or procs[0].stderr.strip()
    ci_tail = "\n".join(ci_out.splitlines()[-12:])

    crossref_report = analyze(None, layout=layout)
    crossref_md = format_markdown(crossref_report)

    crossref_ok = crossref_report["summary"]["blocking_count"] == 0
    failed_gates = sum(1 for p in procs if p.returncode != 0) + (0 if crossref_ok else 1)
    total_gates = len(_SUITE_GATES) + 1
    passed_gates = total_gates - failed_gates
    any_fail = failed_gates > 0
    verdict = "BLOCKED" if any_fail else "PASS (WITH ADVISORY HOTSPOTS)"

    sections = [
        f"# Stochology Layer 0 Deterministic Audit Report ({stamp})",
        "",
        f"- **Leontief Layer-0 Verdict:** `{verdict}`",
        f"- **Generated:** `{now_utc.isoformat(timespec='seconds')}`",
        "",
        "## Leontief Summary",
        "",
        "| Leontief Field | Status |",
        "| :--- | :--- |",
        f"| **Verdict ($M_\\mathrm{{Leontief}}$)** | `{verdict}` |",
        f"| **Gates Passing** | `{passed_gates}/{total_gates}` (`{failed_gates}` failing) |",
        f"| **Advisory Hotspots** | `{crossref_report['summary']['bridge_handoff_warnings']}` Bridge · `{crossref_report['summary']['files_with_unlinked_prose_refs']}` unlinked-ref files |",
        "",
        "## Gate Summary",
        "",
        "| Check | Exit / Status | Scope |",
        "| :--- | :---: | :--- |",
        *[
            f"| `{rel_path}` | `{'PASS' if proc.returncode == 0 else 'FAIL'}` | {scope} |"
            for (rel_path, _, scope), proc in zip(_SUITE_GATES, procs, strict=True)
        ],
        f"| `.agents/scripts/check_crossrefs.py` | `{'PASS' if crossref_report['summary']['blocking_count'] == 0 else 'FAIL'}` | Out-of-range prose refs & sequential `## Bridge` handoffs |",
        "",
        "---",
        "",
        "## 1. Existing CI Gate Output (`.github/checks/structure.py` tail)",
        "",
        "```text",
        ci_tail,
        "```",
    ]
    for proc in procs[1:]:
        sections.extend(["", "---", "", proc.stdout.strip() or proc.stderr.strip()])
    sections.extend(["", "---", "", crossref_md.strip(), ""])
    full_md = "\n".join(sections)

    ts_path = REVIEWS_DIR / f"00-deterministic-report-{stamp}.md"
    if ts_path.exists():
        sec_stamp = now_utc.strftime("%Y%m%d-%H%M%S")
        ts_path = REVIEWS_DIR / f"00-deterministic-report-{sec_stamp}.md"
        rev = 2
        while ts_path.exists():
            ts_path = REVIEWS_DIR / f"00-deterministic-report-{sec_stamp}-r{rev}.md"
            rev += 1
    latest_path = REVIEWS_DIR / "00-deterministic-report.md"
    ts_path.write_text(full_md, encoding="utf-8")
    latest_path.write_text(full_md, encoding="utf-8")

    print(f"Wrote {ts_path.relative_to(ROOT)} and updated {latest_path.relative_to(ROOT)} [{verdict}]")
    return 1 if any_fail else 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate prose cross-references, Bridge handoffs, or run full Layer-0 suite.")
    parser.add_argument("--file", help="Target chapter number or filename")
    parser.add_argument(
        "--layout",
        choices=VALID_LAYOUTS,
        default=None,
        help="Layout contract to enforce (defaults to reconstruction.toml active_layout).",
    )
    add_report_args(parser)
    parser.add_argument("--full-report", action="store_true", help="Run all 8 Layer-0 checks and write reports/reviews/00-deterministic-report*.md")
    args = parser.parse_args()

    if args.full_report:
        return run_full_deterministic_suite(layout=args.layout)

    return emit_cli_report(
        analyze(args.file, layout=load_active_layout(args.layout)),
        format_markdown,
        args.out,
        as_json=args.json,
    )


if __name__ == "__main__":
    raise SystemExit(main())
