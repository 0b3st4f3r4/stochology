#!/usr/bin/env python3
"""Package a reproducible archival release snapshot for Stochology.

Pure Python 3.12+ standard-library CLI that verifies citation metadata parity
(`CITATION.cff` <-> `.zenodo.json`), validates `stoch_abi.wasm` against its
16 KiB size budget, verifies all 11 translated edition `.tar.xz` archives,
optionally bundles built `book/stochology*.pdf` deliverables, evaluates the
custody release gate from `.agents/scripts/custody.toml`, and emits a
deterministic `release_manifest.json` and `SHA256SUMS.txt`.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
import sys
import tomllib
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUT_DIR = "target/release-bundle"
WASM_REL_PATH = Path("target") / "wasm32-unknown-unknown" / "release" / "stoch_abi.wasm"
WASM_BUDGET = 16384
CUSTODY_REL_PATH = Path(".agents") / "scripts" / "custody.toml"
PUBLISHING_REL_PATH = Path(".github") / "checks" / "publishing.toml"
EDITIONS_REL_DIR = Path("translations") / "editions"
BOOK_REL_DIR = Path("book")

RELEASE_GATE_BLOCKED = "BLOCKED_PENDING_INDEPENDENT_REVIEW"
RELEASE_GATE_READY = "ELIGIBLE_FOR_INDEPENDENT_REVIEW"

_PROTECTED_ROOT_DIRS = (
    "book-src",
    "crates",
    "formal",
    "adapters",
    "consumers",
    "tools",
    "theme",
    "translations",
    ".agents",
    ".github",
    "reports",
)


def _unquote(value: str) -> str:
    value = value.strip()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in ('"', "'"):
        return value[1:-1]
    return value


def parse_citation_cff(text: str) -> dict[str, Any]:
    """Parse the CFF 1.2.0 metadata subset used by `CITATION.cff` without PyYAML."""
    data: dict[str, Any] = {}
    lines = text.splitlines()
    i = 0
    while i < len(lines):
        raw = lines[i]
        stripped = raw.strip()
        if not stripped or stripped.startswith("#"):
            i += 1
            continue
        if raw.startswith(" "):
            i += 1
            continue
        if ":" not in raw:
            i += 1
            continue
        key, rest = raw.split(":", 1)
        key = key.strip()
        val = rest.strip()
        if val in (">-", ">", "|-", "|"):
            fold = val.startswith(">")
            block_lines: list[str] = []
            i += 1
            while i < len(lines):
                nxt = lines[i]
                if nxt.strip() == "":
                    block_lines.append("")
                    i += 1
                    continue
                if not nxt.startswith(" "):
                    break
                block_lines.append(nxt.strip())
                i += 1
            if fold:
                data[key] = " ".join(part for part in block_lines if part).strip()
            else:
                data[key] = "\n".join(block_lines).strip()
            continue
        if val == "":
            i += 1
            items: list[Any] = []
            mapping: dict[str, Any] = {}
            mode: str | None = None
            while i < len(lines):
                nxt = lines[i]
                nxt_stripped = nxt.strip()
                if not nxt_stripped or nxt_stripped.startswith("#"):
                    i += 1
                    continue
                if not nxt.startswith(" "):
                    break
                indent = len(nxt) - len(nxt.lstrip(" "))
                if nxt_stripped.startswith("- "):
                    mode = "list"
                    item_body = nxt_stripped[2:].strip()
                    if ":" in item_body and not item_body.startswith(("http://", "https://")):
                        ik, iv = item_body.split(":", 1)
                        entry: dict[str, Any] = {ik.strip(): _unquote(iv)}
                        i += 1
                        while i < len(lines):
                            sub = lines[i]
                            sub_stripped = sub.strip()
                            if not sub_stripped:
                                i += 1
                                continue
                            sub_indent = len(sub) - len(sub.lstrip(" "))
                            if sub_indent <= indent or sub_stripped.startswith("- "):
                                break
                            if ":" in sub_stripped:
                                sk, sv = sub_stripped.split(":", 1)
                                entry[sk.strip()] = _unquote(sv)
                            i += 1
                        items.append(entry)
                        continue
                    items.append(_unquote(item_body))
                    i += 1
                    continue
                if ":" in nxt_stripped and mode != "list":
                    mode = "dict"
                    mk, mv = nxt_stripped.split(":", 1)
                    mv_s = mv.strip()
                    if mv_s == "":
                        sub_items: list[dict[str, Any]] = []
                        i += 1
                        while i < len(lines):
                            sub = lines[i]
                            sub_stripped = sub.strip()
                            if not sub_stripped:
                                i += 1
                                continue
                            sub_indent = len(sub) - len(sub.lstrip(" "))
                            if sub_indent <= indent:
                                break
                            if sub_stripped.startswith("- "):
                                sk, sv = sub_stripped[2:].split(":", 1)
                                sub_entry: dict[str, Any] = {sk.strip(): _unquote(sv)}
                                i += 1
                                while i < len(lines):
                                    sub2 = lines[i]
                                    sub2_s = sub2.strip()
                                    if not sub2_s:
                                        i += 1
                                        continue
                                    if (len(sub2) - len(sub2.lstrip(" "))) <= sub_indent or sub2_s.startswith("- "):
                                        break
                                    if ":" in sub2_s:
                                        s2k, s2v = sub2_s.split(":", 1)
                                        sub_entry[s2k.strip()] = _unquote(s2v)
                                    i += 1
                                sub_items.append(sub_entry)
                                continue
                            i += 1
                        mapping[mk.strip()] = sub_items
                        continue
                    mapping[mk.strip()] = _unquote(mv_s)
                i += 1
            data[key] = items if mode == "list" else mapping
            continue
        data[key] = _unquote(val)
        i += 1
    return data


def verify_citation_zenodo_parity(cff: dict[str, Any], zenodo: dict[str, Any]) -> None:
    """Verify strict verbatim alignment between `CITATION.cff` and `.zenodo.json`."""
    for field in ("title", "version", "date-released", "license", "abstract", "repository"):
        if not str(cff.get(field, "")).strip():
            raise ValueError(f"CITATION.cff missing required field: {field}")

    if cff["title"] != zenodo.get("title"):
        raise ValueError("Title mismatch between CITATION.cff and .zenodo.json")
    if cff["version"] != zenodo.get("version"):
        raise ValueError("Version mismatch between CITATION.cff and .zenodo.json")
    if cff["date-released"] != zenodo.get("publication_date"):
        raise ValueError("Release date mismatch between CITATION.cff and .zenodo.json")
    if zenodo.get("upload_type") != "book":
        raise ValueError(f".zenodo.json upload_type must be 'book', got {zenodo.get('upload_type')!r}")

    cff_license = str(cff["license"]).strip().lower()
    zen_license = str(zenodo.get("license", "")).strip().lower()
    if cff_license != "cc-by-4.0" or zen_license != "cc-by-4.0":
        raise ValueError(f"License mismatch or non-CC-BY-4.0: {cff_license!r} vs {zen_license!r}")

    if cff["abstract"] != zenodo.get("description"):
        raise ValueError("Abstract/description mismatch between CITATION.cff and .zenodo.json")

    cff_authors = cff.get("authors")
    zen_creators = zenodo.get("creators")
    if not isinstance(cff_authors, list) or not cff_authors:
        raise ValueError("CITATION.cff must declare non-empty authors")
    if not isinstance(zen_creators, list) or not zen_creators:
        raise ValueError(".zenodo.json must declare non-empty creators")

    expected_creators = [
        f"{author['family-names']}, {author['given-names']}" for author in cff_authors
    ]
    actual_creators = [creator.get("name") for creator in zen_creators]
    if expected_creators != actual_creators:
        raise ValueError(f"Creators mismatch: {expected_creators!r} != {actual_creators!r}")

    if cff.get("keywords") != zenodo.get("keywords"):
        raise ValueError("Keywords mismatch between CITATION.cff and .zenodo.json")

    related = zenodo.get("related_identifiers")
    if not isinstance(related, list) or not any(
        isinstance(item, dict) and item.get("identifier") == cff["repository"]
        for item in related
    ):
        raise ValueError(
            f".zenodo.json related_identifiers must reference repository {cff['repository']!r}"
        )


def resolve_bundle_out_dir(raw_out: str | Path, repo_root: Path = ROOT) -> Path:
    """Resolve output directory and strictly refuse `book-src/` and protected repo trees."""
    root_resolved = repo_root.resolve()
    candidate = Path(raw_out)
    if not candidate.is_absolute():
        candidate = root_resolved / candidate
    resolved = candidate.resolve()

    if resolved == root_resolved:
        raise ValueError("Refusing to write release bundle directly into repository root")

    book_src_resolved = (root_resolved / "book-src").resolve()
    if resolved == book_src_resolved or resolved.is_relative_to(book_src_resolved):
        raise ValueError(f"Refusing to write release bundle inside book-src/: {resolved}")

    for protected in _PROTECTED_ROOT_DIRS:
        protected_path = (root_resolved / protected).resolve()
        if resolved == protected_path or resolved.is_relative_to(protected_path):
            raise ValueError(f"Refusing to write release bundle inside protected directory {protected}/: {resolved}")

    return resolved


def evaluate_release_gate(custody_path: Path) -> tuple[str, dict[str, Any]]:
    """Evaluate `RELEASE_GATE` from `.agents/scripts/custody.toml` `[roles].developer`."""
    if not custody_path.is_file():
        raise FileNotFoundError(f"Missing custody configuration: {custody_path}")
    with custody_path.open("rb") as handle:
        custody = tomllib.load(handle)

    roles = custody.get("roles", {})
    owners = [str(v).strip() for v in roles.get("owner", []) if str(v).strip()]
    developers = [str(v).strip() for v in roles.get("developer", []) if str(v).strip()]
    viewers = [str(v).strip() for v in roles.get("viewer", []) if str(v).strip()]

    gate = RELEASE_GATE_READY if developers else RELEASE_GATE_BLOCKED
    info = {
        "owner_count": len(owners),
        "developer_count": len(developers),
        "viewer_count": len(viewers),
        "independent_reviewers_present": bool(developers),
        "developers": developers,
    }
    return gate, info


def sha256_file(path: Path) -> str:
    """Compute lowercase hexadecimal SHA-256 digest for a file."""
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        while chunk := handle.read(65536):
            digest.update(chunk)
    return digest.hexdigest()


def _git_head(repo_root: Path) -> str:
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "--short", "HEAD"],
            cwd=repo_root,
            text=True,
            stderr=subprocess.DEVNULL,
        ).strip()
    except (OSError, subprocess.SubprocessError):
        return "unknown"


def _load_supported_langs(repo_root: Path) -> tuple[str, ...]:
    pub_path = repo_root / PUBLISHING_REL_PATH
    if not pub_path.is_file():
        raise FileNotFoundError(f"Missing publishing manifest: {pub_path}")
    with pub_path.open("rb") as handle:
        pub = tomllib.load(handle)
    langs = tuple(str(lang) for lang in pub.get("languages", {}).get("all", []))
    if len(langs) != 11:
        raise ValueError(f"Expected 11 supported languages in {pub_path}, found {len(langs)}")
    return langs


def _prepare_clean_bundle_targets(out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    for subdir in ("editions", "pdf", "wasm"):
        sub_path = out_dir / subdir
        if sub_path.exists():
            shutil.rmtree(sub_path)
    for filename in ("CITATION.cff", ".zenodo.json", "release_manifest.json", "SHA256SUMS.txt"):
        file_path = out_dir / filename
        if file_path.exists():
            file_path.unlink()


def package_release(
    out_dir: str | Path = DEFAULT_OUT_DIR,
    repo_root: Path = ROOT,
    *,
    require_pdfs: bool = False,
) -> dict[str, Any]:
    """Assemble and checksum a reproducible release bundle outside `book-src/`."""
    repo_root = repo_root.resolve()
    bundle_dir = resolve_bundle_out_dir(out_dir, repo_root=repo_root)

    cff_path = repo_root / "CITATION.cff"
    zenodo_path = repo_root / ".zenodo.json"
    if not cff_path.is_file():
        raise FileNotFoundError(f"Missing {cff_path}")
    if not zenodo_path.is_file():
        raise FileNotFoundError(f"Missing {zenodo_path}")

    cff = parse_citation_cff(cff_path.read_text(encoding="utf-8"))
    zenodo = json.loads(zenodo_path.read_text(encoding="utf-8"))
    verify_citation_zenodo_parity(cff, zenodo)

    langs = _load_supported_langs(repo_root)

    wasm_src = repo_root / WASM_REL_PATH
    if not wasm_src.is_file():
        raise FileNotFoundError(f"Missing WASM binary: {wasm_src}")
    wasm_size = wasm_src.stat().st_size
    if wasm_size <= 0 or wasm_size > WASM_BUDGET:
        raise ValueError(
            f"WASM binary size {wasm_size} bytes violates budget (1..{WASM_BUDGET})"
        )

    edition_sources: list[Path] = []
    for lang in sorted(langs):
        arc = repo_root / EDITIONS_REL_DIR / f"{lang}.tar.xz"
        if not arc.is_file() or arc.stat().st_size <= 0:
            raise FileNotFoundError(f"Missing or empty translated edition archive: {arc}")
        edition_sources.append(arc)

    expected_pdf_names = ["stochology.pdf"] + [f"stochology-{lang}.pdf" for lang in sorted(langs)]
    book_dir = repo_root / BOOK_REL_DIR
    pdf_sources: list[Path] = []
    if book_dir.is_dir():
        for name in expected_pdf_names:
            pdf_path = book_dir / name
            if pdf_path.is_file() and pdf_path.stat().st_size > 0:
                pdf_sources.append(pdf_path)

    found_pdf_names = {p.name for p in pdf_sources}
    missing_pdfs = [name for name in expected_pdf_names if name not in found_pdf_names]
    if require_pdfs and missing_pdfs:
        raise FileNotFoundError(f"Missing required built PDFs in {book_dir}: {missing_pdfs}")

    release_gate, custody_info = evaluate_release_gate(repo_root / CUSTODY_REL_PATH)

    _prepare_clean_bundle_targets(bundle_dir)

    copied: list[tuple[Path, str]] = []

    def _copy_item(src: Path, rel_dest: str) -> None:
        dest = bundle_dir / rel_dest
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, dest)
        try:
            src_rel = src.relative_to(repo_root).as_posix()
        except ValueError:
            src_rel = str(src)
        copied.append((dest, src_rel))

    _copy_item(cff_path, "CITATION.cff")
    _copy_item(zenodo_path, ".zenodo.json")
    _copy_item(wasm_src, "wasm/stoch_abi.wasm")
    for arc in edition_sources:
        _copy_item(arc, f"editions/{arc.name}")
    for pdf_path in pdf_sources:
        _copy_item(pdf_path, f"pdf/{pdf_path.name}")

    artifacts = sorted(
        (
            {
                "bundle_path": dest.relative_to(bundle_dir).as_posix(),
                "source_path": src_rel,
                "size_bytes": dest.stat().st_size,
                "sha256": sha256_file(dest),
            }
            for dest, src_rel in copied
        ),
        key=lambda item: item["bundle_path"],
    )

    manifest: dict[str, Any] = {
        "schema_version": 1,
        "title": cff["title"],
        "version": cff["version"],
        "date_released": cff["date-released"],
        "license": cff["license"],
        "git_head": _git_head(repo_root),
        "RELEASE_GATE": release_gate,
        "custody": custody_info,
        "wasm_budget_bytes": WASM_BUDGET,
        "wasm_size_bytes": wasm_size,
        "editions_count": len(edition_sources),
        "pdfs_included": len(pdf_sources),
        "pdfs_expected": len(expected_pdf_names),
        "pdfs_complete": len(missing_pdfs) == 0,
        "missing_pdfs": missing_pdfs,
        "artifacts": artifacts,
    }

    manifest_path = bundle_dir / "release_manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    checksum_targets = sorted(
        [dest for dest, _ in copied] + [manifest_path],
        key=lambda p: p.relative_to(bundle_dir).as_posix(),
    )
    sums_lines = [
        f"{sha256_file(p)}  {p.relative_to(bundle_dir).as_posix()}"
        for p in checksum_targets
    ]
    (bundle_dir / "SHA256SUMS.txt").write_text("\n".join(sums_lines) + "\n", encoding="utf-8")

    return manifest


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Package a reproducible archival release snapshot into --out-dir (outside book-src/)."
    )
    parser.add_argument(
        "--out-dir",
        default=DEFAULT_OUT_DIR,
        help=f"Output bundle directory (default: {DEFAULT_OUT_DIR}; book-src/ is refused).",
    )
    parser.add_argument(
        "--require-pdfs",
        action="store_true",
        help="Fail unless all 12 built book/stochology*.pdf deliverables are present.",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Emit the full release_manifest.json payload on stdout.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        manifest = package_release(
            out_dir=args.out_dir,
            repo_root=ROOT,
            require_pdfs=args.require_pdfs,
        )
    except (ValueError, FileNotFoundError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    if args.json:
        print(json.dumps(manifest, indent=2, sort_keys=True))
    else:
        print(
            f"release-bundle: version={manifest['version']} "
            f"editions={manifest['editions_count']} "
            f"pdfs={manifest['pdfs_included']}/{manifest['pdfs_expected']} "
            f"wasm={manifest['wasm_size_bytes']}B "
            f"RELEASE_GATE={manifest['RELEASE_GATE']}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
