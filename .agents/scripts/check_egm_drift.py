#!/usr/bin/env python3
"""Deterministic EGM.md contract drift check (Layer 0).

Verifies:
  (a) All active EGM.md files on disk (excluding .git, target, vendor-host, book)
      are listed in the latest reports/egm/*_DRIFT_REPORT.md, and every non-root
      EGM.md is linked by its nearest ancestor EGM.md.
  (b) Every relative `[file:symbol]` target inside every EGM.md resolves on disk.
  (c) The actual formal/lean/Stochology/*.lean module count matches EGM.md,
      formal/EGM.md, and formal/lean/EGM.md.
"""

from __future__ import annotations

import argparse
import os
import re
import sys
from pathlib import Path

_SCRIPTS_DIR = str(Path(__file__).resolve().parent)
if _SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, _SCRIPTS_DIR)

from _common import ROOT, add_report_args, emit_cli_report

EXCLUDE_DIRS = {".git", "target", "vendor-host", "book"}
DRIFT_HEADING_RE = re.compile(r"^##\s+(\S*EGM\.md)\s*$", re.MULTILINE)
MD_LINK_RE = re.compile(r"\[[^\]]*\]\(([^)]+)\)")
FILE_SYM_RE = re.compile(r"`\[([A-Za-z0-9_./-]+):([^\]\n]+)\]`")

LEAN_COUNT_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("EGM.md", re.compile(r"\bformal/lean`?\s+with\s+(\d+)\s+zero-Mathlib\b")),
    ("formal/EGM.md", re.compile(r"\bexporting\s+(\d+)\s+`?Stochology\.\*`?\s+modules\b")),
    (
        "formal/lean/EGM.md",
        re.compile(
            r"(?:the\s+(\d+)-module\s+`Stochology`|"
            r"imports\s+all\s+(\d+)\s+`Stochology\.\*`\s+submodules|"
            r"—\s*(\d+)\s+executable\s+and\s+proof-bearing\s+zero-Mathlib\s+Lean\s+4\s+modules)"
        ),
    ),
)


def find_active_egms(root: Path = ROOT) -> list[Path]:
    """Walk root excluding generated/vendor dirs and return sorted EGM.md paths."""
    found: list[Path] = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if d not in EXCLUDE_DIRS)
        if "EGM.md" in filenames:
            found.append(Path(dirpath) / "EGM.md")
    return sorted(found)


def analyze(root: Path = ROOT) -> dict:
    """Run all three EGM drift checks and return structured report dictionary."""
    egms = find_active_egms(root)
    rel_egms = {p.relative_to(root).as_posix() for p in egms}
    findings: list[dict[str, str]] = []

    # (a) Latest drift report coverage and parent -> child EGM.md links
    drift_reports = sorted((root / "reports" / "egm").glob("*_DRIFT_REPORT.md"))
    latest_report = drift_reports[-1] if drift_reports else None
    if latest_report is None:
        findings.append({"kind": "missing_drift_report", "file": "reports/egm/", "detail": "No *_DRIFT_REPORT.md found"})
    else:
        report_text = latest_report.read_text(encoding="utf-8")
        listed = set(DRIFT_HEADING_RE.findall(report_text))
        rel_report = latest_report.relative_to(root).as_posix()
        for missing in sorted(rel_egms - listed):
            findings.append({"kind": "unlisted_egm", "file": missing, "detail": f"Missing from {rel_report}"})
        for stale in sorted(listed - rel_egms):
            findings.append({"kind": "stale_drift_entry", "file": stale, "detail": f"Listed in {rel_report} but absent on disk"})

    egm_texts = {p: p.read_text(encoding="utf-8") for p in egms}
    linked_by_parent: dict[Path, set[str]] = {}
    for parent in egms:
        targets: set[str] = set()
        for raw_target in MD_LINK_RE.findall(egm_texts[parent]):
            target = raw_target.split("#", 1)[0].strip()
            if not target or target.startswith(("http://", "https://")):
                continue
            targets.add(os.path.normpath((parent.parent / target).as_posix()))
        linked_by_parent[parent] = targets

    for child in egms:
        rel_child = child.relative_to(root).as_posix()
        if rel_child == "EGM.md":
            continue
        cur = child.parent.parent
        while cur != root and not (cur / "EGM.md").exists():
            cur = cur.parent
        parent_egm = cur / "EGM.md"
        if parent_egm not in linked_by_parent or os.path.normpath(child.as_posix()) not in linked_by_parent[parent_egm]:
            findings.append({
                "kind": "missing_parent_link",
                "file": rel_child,
                "detail": f"Not linked from ancestor {parent_egm.relative_to(root).as_posix()}",
            })

    # (b) Relative [file:symbol] targets resolve on disk
    sym_ref_count = 0
    for egm in egms:
        rel_egm = egm.relative_to(root).as_posix()
        for m in FILE_SYM_RE.finditer(egm_texts[egm]):
            sym_ref_count += 1
            file_target = m.group(1)
            if file_target.startswith(("http://", "https://")):
                continue
            if not (egm.parent / file_target).exists():
                findings.append({
                    "kind": "broken_symbol_target",
                    "file": rel_egm,
                    "detail": f"Missing relative target `{file_target}` in {m.group(0)}",
                })

    # (c) formal/lean/Stochology/*.lean count matches root, formal, and formal/lean EGM.md
    lean_dir = root / "formal" / "lean" / "Stochology"
    lean_count = len(list(lean_dir.glob("*.lean"))) if lean_dir.is_dir() else 0
    for rel_doc, pat in LEAN_COUNT_PATTERNS:
        doc_path = root / rel_doc
        if not doc_path.is_file():
            findings.append({"kind": "missing_egm", "file": rel_doc, "detail": "Required EGM.md missing"})
            continue
        matches = list(pat.finditer(doc_path.read_text(encoding="utf-8")))
        if not matches:
            findings.append({"kind": "missing_lean_count", "file": rel_doc, "detail": "No Stochology module count found"})
            continue
        for m in matches:
            declared = int(next(g for g in m.groups() if g is not None))
            if declared != lean_count:
                findings.append({
                    "kind": "lean_count_mismatch",
                    "file": rel_doc,
                    "detail": f"Declares {declared} Stochology modules; disk has {lean_count}",
                })

    return {
        "summary": {
            "active_egms": len(egms),
            "symbol_refs_checked": sym_ref_count,
            "lean_modules": lean_count,
            "latest_drift_report": latest_report.relative_to(root).as_posix() if latest_report else None,
            "blocking_count": len(findings),
        },
        "findings": findings,
    }


def format_markdown(report: dict) -> str:
    s = report["summary"]
    status = "PASS" if s["blocking_count"] == 0 else "FAIL"
    lines = [
        "# EGM Contract Drift Audit",
        "",
        (
            f"- **Status:** `{status}` · Active `EGM.md`: `{s['active_egms']}` · "
            f"`[file:symbol]` refs: `{s['symbol_refs_checked']}` · "
            f"`Stochology/*.lean`: `{s['lean_modules']}` · Drift findings: `{s['blocking_count']}`"
        ),
    ]
    if report["findings"]:
        lines.extend(["", "## Drift Findings", "", "| Kind | File | Detail |", "| :--- | :--- | :--- |"])
        for f in report["findings"]:
            lines.append(f"| `{f['kind']}` | `{f['file']}` | {f['detail']} |")
    return "\n".join(lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description="Check EGM.md coverage, relative [file:symbol] targets, and Lean count parity.")
    add_report_args(parser)
    args = parser.parse_args()
    return emit_cli_report(analyze(ROOT), format_markdown, args.out, as_json=args.json)


if __name__ == "__main__":
    raise SystemExit(main())
