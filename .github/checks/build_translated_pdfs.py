#!/usr/bin/env python3
"""Build all 11 translated web and PDF editions from translations/editions/<lang>.tar.xz.

For each target language:
  1. Safely unpacks `translations/editions/<lang>.tar.xz` into a temporary source dir.
  2. Builds the live translated mdBook HTML site directly into `<out-dir>/<lang>/`
     using `MDBOOK_BOOK__SRC`, `MDBOOK_BOOK__LANGUAGE`, `MDBOOK_BOOK__TITLE`, and
     (for Arabic) `MDBOOK_BOOK__TEXT_DIRECTION=rtl`, restoring stable `mathjax.js`,
     `spectrum.js`, and `theme/` CSS filenames inside `<out-dir>/<lang>/`.
  3. Unless `--web-only` is set, builds `<out-dir>/stochology-<lang>.pdf` via
     `build_pdf.py <out-dir>/<lang> <out-dir>/stochology-<lang>.pdf` with `--lang`,
     `--src-dir`, and `--chrome-json`.
  4. Removes temporary unpacked source directories in `finally:`.

Usage:
    python3 .github/checks/build_translated_pdfs.py [--langs pt-BR,ar] [--out-dir book] [--jobs 1] [--web-only]
"""

from __future__ import annotations

import argparse
import concurrent.futures
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import time
from dataclasses import dataclass

import tomllib

_CHECKS_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(_CHECKS_DIR))
BUILD_PDF_SCRIPT = os.path.join(ROOT, ".github", "checks", "build_pdf.py")
EDITIONS_DIR = os.path.join(ROOT, "translations", "editions")
CHROME_DIR = os.path.join(ROOT, "translations", "chrome")

with open(os.path.join(_CHECKS_DIR, "publishing.toml"), "rb") as _pub_f:
    _PUB = tomllib.load(_pub_f)

ALL_LANGS: tuple[str, ...] = tuple(_PUB["languages"]["all"])

GITHUB_PAGES_SAFE_MIB = float(_PUB["site"]["github_pages_safe_mib"])


@dataclass
class BuildResult:
    lang: str
    web_dir: str
    web_bytes: int
    pages: int
    pdf_bytes: int
    elapsed_s: float
    output_pdf: str | None


def _safe_extract_tar_xz(archive_path: str, dest_dir: str) -> int:
    """Safely extract a .tar.xz archive into dest_dir, rejecting path traversal or links."""
    abs_dest = os.path.abspath(dest_dir)
    extracted = 0
    with tarfile.open(archive_path, "r:xz") as tf:
        for member in tf.getmembers():
            if member.issym() or member.islnk() or member.isdev() or member.isfifo() or member.ischr() or member.isblk():
                raise ValueError(f"Unsafe tar member type in {archive_path}: {member.name!r}")
            raw_name = member.name.lstrip("./")
            if not raw_name:
                continue
            if os.path.isabs(member.name) or ".." in os.path.normpath(member.name).split(os.sep):
                raise ValueError(f"Unsafe tar member path in {archive_path}: {member.name!r}")
            target = os.path.abspath(os.path.join(abs_dest, member.name))
            if target != abs_dest and not target.startswith(abs_dest + os.sep):
                raise ValueError(f"Tar path traversal blocked in {archive_path}: {member.name!r}")
            if member.isdir():
                os.makedirs(target, exist_ok=True)
            elif member.isfile():
                os.makedirs(os.path.dirname(target), exist_ok=True)
                src_f = tf.extractfile(member)
                if src_f is None:
                    raise ValueError(f"Could not read tar member {member.name!r} from {archive_path}")
                with src_f, open(target, "wb") as out_f:
                    shutil.copyfileobj(src_f, out_f)
                extracted += 1
    return extracted


def _dir_size_bytes(path: str) -> int:
    total = 0
    for dirpath, _, filenames in os.walk(path):
        for fname in filenames:
            fpath = os.path.join(dirpath, fname)
            if os.path.isfile(fpath):
                total += os.path.getsize(fpath)
    return total


def _restore_stable_web_assets(web_dir: str) -> None:
    """Restore unhashed stable shell, spectral, and theme CSS assets inside a built web dir."""
    for src_path, dst_rel in (
        (os.path.join(ROOT, "mathjax.js"), "mathjax.js"),
        (os.path.join(ROOT, "theme", "pwa", "spectrum.js"), "spectrum.js"),
        (os.path.join(ROOT, "theme", "tokens.css"), os.path.join("theme", "tokens.css")),
        (os.path.join(ROOT, "theme", "book.css"), os.path.join("theme", "book.css")),
    ):
        if os.path.isfile(src_path):
            dst_path = os.path.join(web_dir, dst_rel)
            os.makedirs(os.path.dirname(dst_path), exist_ok=True)
            shutil.copy2(src_path, dst_path)


def _run_step(
    cmd: list[str],
    label: str,
    timeout: int,
    *,
    env: dict[str, str] | None = None,
    expected_path: str | None = None,
) -> str:
    res = subprocess.run(
        cmd,
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        timeout=timeout,
        check=False,
    )
    if res.returncode != 0 or (expected_path and not os.path.isfile(expected_path)):
        tail = (res.stderr or res.stdout or "")[-2000:]
        raise RuntimeError(f"{label} failed (exit {res.returncode}): {tail}")
    return res.stdout


def _build_one_language(lang: str, out_dir: str, tmp_root: str, web_only: bool = False) -> BuildResult:
    archive_path = os.path.join(EDITIONS_DIR, f"{lang}.tar.xz")
    chrome_path = os.path.join(CHROME_DIR, f"{lang}.json")
    if not os.path.isfile(archive_path):
        raise FileNotFoundError(f"Missing translated edition archive: {archive_path}")
    if not os.path.isfile(chrome_path):
        raise FileNotFoundError(f"Missing chrome JSON file: {chrome_path}")

    with open(chrome_path, encoding="utf-8") as fh:
        chrome_data = json.load(fh)
    book_title = str(chrome_data.get("main_title") or chrome_data.get("title") or "Stochology")

    os.makedirs(tmp_root, exist_ok=True)
    os.makedirs(out_dir, exist_ok=True)
    web_dir = os.path.join(out_dir, lang)
    output_pdf = os.path.join(out_dir, f"stochology-{lang}.pdf")

    work_dir = tempfile.mkdtemp(prefix=f"src-{lang}-", dir=tmp_root)
    tmp_src = os.path.join(work_dir, "src")
    os.makedirs(tmp_src, exist_ok=True)

    t0 = time.monotonic()
    try:
        file_count = _safe_extract_tar_xz(archive_path, tmp_src)
        if file_count < 100 or not os.path.isfile(os.path.join(tmp_src, "SUMMARY.md")):
            raise ValueError(
                f"Archive {archive_path} incomplete ({file_count} files, SUMMARY.md present="
                f"{os.path.isfile(os.path.join(tmp_src, 'SUMMARY.md'))})"
            )

        # Overlay shared non-translated raster plates, webfonts, and site emblems from book-src/.
        for asset_dir in ("plates", "fonts"):
            src_asset_dir = os.path.join(ROOT, "book-src", asset_dir)
            if os.path.isdir(src_asset_dir):
                shutil.copytree(src_asset_dir, os.path.join(tmp_src, asset_dir), dirs_exist_ok=True)
        for asset_file in ("logo.svg", "logo-solid.svg"):
            src_asset_file = os.path.join(ROOT, "book-src", asset_file)
            if os.path.isfile(src_asset_file):
                shutil.copy2(src_asset_file, os.path.join(tmp_src, asset_file))

        env = os.environ.copy()
        env["MDBOOK_BOOK__SRC"] = tmp_src
        env["MDBOOK_BOOK__LANGUAGE"] = lang
        env["MDBOOK_BOOK__TITLE"] = book_title
        if lang == "ar" or chrome_data.get("dir") == "rtl":
            env["MDBOOK_BOOK__TEXT_DIRECTION"] = "rtl"

        _run_step(["mdbook", "build", "-d", web_dir], f"mdbook build for {lang}", 180, env=env)
        _restore_stable_web_assets(web_dir)
        if not os.path.isfile(os.path.join(web_dir, "index.html")):
            raise RuntimeError(f"mdbook build produced no index.html in {web_dir}")

        web_bytes = _dir_size_bytes(web_dir)

        pages = 0
        pdf_bytes = 0
        built_pdf_path: str | None = None
        if not web_only:
            pdf_cmd = [
                sys.executable,
                BUILD_PDF_SCRIPT,
                "--lang",
                lang,
                "--src-dir",
                tmp_src,
                "--chrome-json",
                chrome_path,
                web_dir,
                output_pdf,
            ]
            stdout_text = _run_step(
                pdf_cmd,
                f"build_pdf.py for {lang}",
                600,
                expected_path=output_pdf,
            ).strip()
            if stdout_text:
                print(stdout_text, flush=True)

            if m := re.search(r"(\d+)\s+pages,", stdout_text):
                pages = int(m.group(1))
            else:
                with open(output_pdf, "rb") as fh:
                    pages = len(re.findall(rb"/Type\s*/Page(?![sA-Za-z])", fh.read()))

            pdf_bytes = os.path.getsize(output_pdf)
            built_pdf_path = output_pdf

        elapsed_s = time.monotonic() - t0
        return BuildResult(
            lang=lang,
            web_dir=web_dir,
            web_bytes=web_bytes,
            pages=pages,
            pdf_bytes=pdf_bytes,
            elapsed_s=elapsed_s,
            output_pdf=built_pdf_path,
        )
    finally:
        shutil.rmtree(work_dir, ignore_errors=True)


def _parse_langs(raw: str | None) -> list[str]:
    if not raw or raw.strip().lower() == "all":
        return list(ALL_LANGS)
    requested = [tok.strip() for tok in raw.split(",") if tok.strip()]
    unknown = [lang for lang in requested if lang not in ALL_LANGS]
    if unknown:
        raise ValueError(f"Unknown language code(s): {unknown}. Valid: {', '.join(ALL_LANGS)}")
    return requested


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(
        description="Build translated Stochology web & PDF editions from translations/editions/<lang>.tar.xz."
    )
    parser.add_argument(
        "--langs",
        default="all",
        help=f"Comma-separated language codes or 'all' (default: all -> {','.join(ALL_LANGS)})",
    )
    parser.add_argument(
        "--out-dir",
        default=os.path.join(ROOT, "book"),
        help="Root output directory for <out-dir>/<lang>/ web sites and stochology-<lang>.pdf files (default: book)",
    )
    parser.add_argument(
        "--jobs",
        type=int,
        default=1,
        help="Concurrent workers (default: 1; use 1 on desktop to avoid Chromium resource spikes)",
    )
    parser.add_argument(
        "--web-only",
        action="store_true",
        help="Build only the mdBook HTML sites into <out-dir>/<lang>/ without invoking Chromium PDF builds",
    )
    args = parser.parse_args(argv[1:])

    langs = _parse_langs(args.langs)
    out_dir = os.path.abspath(args.out_dir)
    jobs = max(1, args.jobs)

    # Keep temporary unpacked source under ROOT/target/.pdf-work (gitignored).
    tmp_root = os.path.join(ROOT, "target", ".pdf-work")
    os.makedirs(tmp_root, exist_ok=True)

    results: list[BuildResult] = []
    try:
        if jobs == 1 or len(langs) == 1:
            for idx, lang in enumerate(langs):
                if idx > 0 and not args.web_only:
                    time.sleep(5.0)
                results.append(_build_one_language(lang, out_dir, tmp_root, web_only=args.web_only))
        else:
            with concurrent.futures.ThreadPoolExecutor(max_workers=jobs) as pool:
                futs = {
                    pool.submit(_build_one_language, lang, out_dir, tmp_root, args.web_only): lang
                    for lang in langs
                }
                for fut in concurrent.futures.as_completed(futs):
                    results.append(fut.result())
    finally:
        if os.path.isdir(tmp_root) and not os.listdir(tmp_root):
            shutil.rmtree(tmp_root, ignore_errors=True)

    order_idx = {lang: i for i, lang in enumerate(ALL_LANGS)}
    results.sort(key=lambda r: order_idx.get(r.lang, 999))

    print("\nTranslated Editions Summary")
    print(f"{'Lang':<8} {'Web (MiB)':>10} {'Pages':>7} {'PDF (MiB)':>11} {'Elapsed (s)':>12}  Output")
    print("-" * 82)
    total_web = 0
    total_pdf = 0
    total_elapsed = 0.0
    for r in results:
        w_mib = r.web_bytes / (1024.0 * 1024.0)
        p_mib = r.pdf_bytes / (1024.0 * 1024.0)
        total_web += r.web_bytes
        total_pdf += r.pdf_bytes
        total_elapsed += r.elapsed_s
        target_disp = os.path.relpath(r.output_pdf or r.web_dir, ROOT)
        print(f"{r.lang:<8} {w_mib:>10.2f} {r.pages:>7} {p_mib:>11.2f} {r.elapsed_s:>12.1f}  {target_disp}")

    out_total_bytes = _dir_size_bytes(out_dir) if os.path.isdir(out_dir) else (total_web + total_pdf)
    out_total_mib = out_total_bytes / (1024.0 * 1024.0)
    print("-" * 82)
    print(
        f"{'TOTAL':<8} {total_web / (1024.0 * 1024.0):>10.2f} {sum(r.pages for r in results):>7} "
        f"{total_pdf / (1024.0 * 1024.0):>11.2f} {total_elapsed:>12.1f}  "
        f"(full {os.path.relpath(out_dir, ROOT)}: {out_total_mib:.2f} MiB)"
    )

    if out_total_mib > GITHUB_PAGES_SAFE_MIB:
        print(
            f"ERROR: Combined output directory size {out_total_mib:.2f} MiB exceeds safe GitHub Pages threshold "
            f"({GITHUB_PAGES_SAFE_MIB:.0f} MiB < 1 GiB).",
            file=sys.stderr,
        )
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
