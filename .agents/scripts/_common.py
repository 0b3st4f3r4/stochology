"""Shared path, prose-stripping, file-resolution, and report-output helpers for Layer-0 checks."""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any

ROOT = Path(os.environ.get("STOCHOLOGY_REPO_ROOT") or Path(__file__).resolve().parents[2]).resolve()
BOOK_SRC = ROOT / "book-src"

FENCE_RE = re.compile(r"^```.*?^```", re.DOTALL | re.MULTILINE)
FIGURE_RE = re.compile(r"<figure\b.*?</figure>", re.DOTALL)


def strip_non_prose(text: str) -> str:
    """Replace fenced code blocks and SVG `<figure>` blocks with matching newline counts."""

    def _keep_newlines(m: re.Match[str]) -> str:
        return "\n" * m.group(0).count("\n")

    return FENCE_RE.sub(_keep_newlines, FIGURE_RE.sub(_keep_newlines, text))


def resolve_files(file_arg: str | None) -> list[Path]:
    """Resolve a chapter number, filename, or substring against `book-src/*.md`."""
    if not file_arg:
        return sorted(BOOK_SRC.glob("*.md"))
    tok = file_arg.strip()
    tok = tok.removeprefix("book-src/")
    p = BOOK_SRC / tok
    if p.exists():
        return [p]
    if re.fullmatch(r"\d{1,2}", tok):
        matches = sorted(BOOK_SRC.glob(f"{int(tok):02d}-*.md"))
        if matches:
            return matches
    matches = sorted(BOOK_SRC.glob(f"*{tok}*.md"))
    if matches:
        return matches
    raise FileNotFoundError(f"Could not resolve target file token: {file_arg}")


def require(cond: bool, msg: str) -> None:
    """Runtime invariant check immune to python -O / PYTHONOPTIMIZE."""
    if not cond:
        raise AssertionError(msg)


def emit_report(output: str, out_arg: str | Path | None, *, also_stdout: bool = False) -> None:
    """Write formatted report text to `--out` (creating parent dirs) and/or stdout."""
    if out_arg:
        out_path = Path(out_arg)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(output, encoding="utf-8")
        if also_stdout:
            sys.stdout.write(output)
    else:
        sys.stdout.write(output)


def add_report_args(parser: argparse.ArgumentParser) -> None:
    """Register standard `--json`, `--markdown`, and `--out` flags."""
    parser.add_argument("--json", action="store_true", help="Emit JSON output")
    parser.add_argument("--markdown", action="store_true", help="Emit Markdown summary")
    parser.add_argument("--out", type=Path, help="Optional file path to write output")


def emit_cli_report(
    report: dict[str, Any],
    md_formatter: Callable[[dict[str, Any]], str],
    out_arg: str | Path | None,
    *,
    as_json: bool = False,
    also_stdout: bool = False,
) -> int:
    """Format JSON or Markdown report, emit it, and return 0/1 from blocking_count."""
    output = json.dumps(report, indent=2) + "\n" if as_json else md_formatter(report)
    emit_report(output, out_arg, also_stdout=also_stdout)
    return 0 if report["summary"]["blocking_count"] == 0 else 1
