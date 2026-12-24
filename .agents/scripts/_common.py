"""Shared path, prose-stripping, file-resolution, and report-output helpers for Layer-0 checks."""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import tomllib
from collections.abc import Callable
from pathlib import Path
from typing import Any

VALID_LAYOUTS: tuple[str, str] = ("legacy-105", "canonical-64")


def repo_root() -> Path:
    """Resolve the active repository root (honoring `STOCHOLOGY_REPO_ROOT`)."""
    return Path(os.environ.get("STOCHOLOGY_REPO_ROOT") or Path(__file__).resolve().parents[2]).resolve()


def load_reconstruction_config() -> dict[str, Any]:
    """Load `.github/checks/reconstruction.toml` if present, else return an empty dict."""
    cfg_path = repo_root() / ".github" / "checks" / "reconstruction.toml"
    if not cfg_path.is_file():
        return {}
    with cfg_path.open("rb") as fh:
        return tomllib.load(fh)


def load_active_layout(override: str | None = None) -> str:
    """Return the validated active layout (`legacy-105` or `canonical-64`)."""
    layout = (
        override
        if override is not None
        else load_reconstruction_config().get("corpus", {}).get("active_layout", "legacy-105")
    )
    if layout not in VALID_LAYOUTS:
        raise ValueError(f"Unknown layout {layout!r}; expected one of {', '.join(VALID_LAYOUTS)}.")
    return str(layout)


ROOT = repo_root()
BOOK_SRC = ROOT / "book-src"

_FENCE_OPEN_RE = re.compile(r"^ {0,3}(`{3,}|~{3,})(.*)$")
_FIGURE_OPEN_RE = re.compile(r"<figure\b")
FIGURE_RE = re.compile(r"<figure\b.*?</figure>", re.DOTALL)


def _strip_fences(text: str) -> str:
    """Replace CommonMark fenced code blocks (backtick/tilde, empty, closing len >= opening) with newlines."""
    lines = text.splitlines(keepends=True)
    out: list[str] = []
    fence_char: str | None = None
    fence_len = 0
    pos = 0
    figure_end = 0
    last_fig_close = text.rfind("</figure>")

    def _scan_figures(start: int) -> None:
        nonlocal figure_end, last_fig_close
        search_from = start
        while search_from < pos and search_from <= last_fig_close:
            om = _FIGURE_OPEN_RE.search(text, search_from, pos)
            if om is None:
                break
            close_idx = text.find("</figure>", om.end())
            if close_idx < 0:
                last_fig_close = -1
                break
            end_idx = close_idx + len("</figure>")
            figure_end = max(figure_end, end_idx)
            search_from = end_idx

    for line in lines:
        line_start = pos
        pos += len(line)
        body = line.rstrip("\r\n")
        nl = line[len(body) :]
        if line_start < figure_end:
            _scan_figures(figure_end)
            out.append(line)
            continue
        if fence_char is None:
            m = _FENCE_OPEN_RE.match(body)
            if m:
                marker, info = m.group(1), m.group(2)
                if marker[0] == "~" or "`" not in info:
                    fence_char = marker[0]
                    fence_len = len(marker)
                    out.append(nl)
                    continue
            if _FIGURE_OPEN_RE.search(body):
                _scan_figures(line_start)
            out.append(line)
        else:
            if re.match(rf"^ {{0,3}}{re.escape(fence_char)}{{{fence_len},}}[ \t]*$", body):
                fence_char = None
                fence_len = 0
            out.append(nl)
    return "".join(out)


def strip_non_prose(text: str) -> str:
    """Replace fenced code blocks and SVG `<figure>` blocks with matching newline counts."""

    def _keep_newlines(m: re.Match[str]) -> str:
        return re.sub(r"[^\r\n]+", "", m.group(0))

    stripped = _strip_fences(text)
    last_close = stripped.rfind("</figure>")
    if last_close < 0:
        return stripped
    cutoff = last_close + len("</figure>")
    return FIGURE_RE.sub(_keep_newlines, stripped[:cutoff]) + stripped[cutoff:]


def resolve_files(file_arg: str | None) -> list[Path]:
    """Resolve a chapter number, filename, or substring against `book-src/*.md`."""
    if not file_arg:
        return sorted(BOOK_SRC.glob("*.md"))
    tok = file_arg.strip()
    tok = tok.removeprefix("book-src/")
    p = BOOK_SRC / tok
    if p.is_file() and p.resolve().is_relative_to(BOOK_SRC.resolve()):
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
