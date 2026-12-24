#!/usr/bin/env python3
"""Zero-dependency GitHub Pages artifact capture, safe restore, and rollback verifier."""

from __future__ import annotations

import argparse
import contextlib
import io
import json
import os
import posixpath
import shutil
import sys
import tarfile
import tempfile
import time
import urllib.error
import urllib.request
import zipfile
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

_ARTIFACT_NAMES = ("github-pages", "github-pages-rollback")


class _StripAuthRedirectHandler(urllib.request.HTTPRedirectHandler):
    """HTTP redirect handler that drops Authorization headers across hosts."""

    def redirect_request(
        self,
        req: urllib.request.Request,
        fp: Any,
        code: int,
        msg: str,
        headers: Any,
        newurl: str,
    ) -> urllib.request.Request | None:
        new_req = super().redirect_request(req, fp, code, msg, headers, newurl)
        if new_req is None:
            return None
        old_parts = urlsplit(req.full_url)
        new_parts = urlsplit(newurl)
        if (new_parts.scheme.lower(), new_parts.netloc.lower()) != (
            old_parts.scheme.lower(),
            old_parts.netloc.lower(),
        ):
            for hdr_dict in (new_req.headers, new_req.unredirected_hdrs):
                for key in list(hdr_dict.keys()):
                    if key.lower() == "authorization":
                        del hdr_dict[key]
        return new_req


def _github_json(
    url: str,
    token: str,
    *,
    opener: Any = None,
    timeout_s: float = 15.0,
) -> dict[str, Any]:
    http_opener = (
        opener if opener is not None else urllib.request.build_opener(_StripAuthRedirectHandler())
    )
    req = urllib.request.Request(
        url,
        headers={
            "Accept": "application/vnd.github+json",
            "Authorization": f"Bearer {token}",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "stochology-pages-rollback",
        },
    )
    with http_opener.open(req, timeout=timeout_s) as resp:
        return json.loads(resp.read().decode("utf-8"))


def fetch_live_deploy_meta(
    site_url: str,
    *,
    timeout_s: float = 15.0,
    opener: Any = None,
) -> dict[str, Any] | None:
    """Fetch `<site_url>/assets/deploy-meta.json`, returning dict or None if unavailable."""
    http_opener = opener if opener is not None else urllib.request.build_opener()
    stamp = int(time.time() * 1000)
    req = urllib.request.Request(
        f"{site_url.rstrip('/')}/assets/deploy-meta.json?t={stamp}",
        headers={"Cache-Control": "no-cache", "Pragma": "no-cache"},
    )
    try:
        with http_opener.open(req, timeout=timeout_s) as resp:
            if getattr(resp, "status", 200) != 200:
                return None
            parsed = json.loads(resp.read().decode("utf-8"))
            return parsed if isinstance(parsed, dict) else None
    except (OSError, urllib.error.URLError, ValueError):
        return None


def _pick_pages_artifact(artifacts: list[dict[str, Any]]) -> dict[str, Any] | None:
    candidates = [
        art
        for art in artifacts
        if art.get("name") in _ARTIFACT_NAMES and not bool(art.get("expired"))
    ]
    if not candidates:
        return None
    candidates.sort(key=lambda a: str(a.get("created_at", "")), reverse=True)
    return candidates[0]


def capture_previous_artifact(
    repo: str,
    site_url: str,
    current_run_id: str,
    token: str,
    *,
    workflow_file: str = "pages.yml",
    api_base: str = "https://api.github.com",
    opener: Any = None,
) -> dict[str, str]:
    """Identify the currently live Pages artifact/run to use if rollback is needed."""
    api = api_base.rstrip("/")
    empty = {
        "previous_run_id": "",
        "previous_commit": "",
        "previous_artifact_id": "",
        "previous_artifact_url": "",
        "source": "none",
    }
    if not token:
        return empty

    live_meta = fetch_live_deploy_meta(site_url, opener=opener)
    if live_meta:
        live_run_id = str(live_meta.get("run_id", "")).strip()
        live_commit = str(live_meta.get("commit", "")).strip()
        if live_run_id and live_run_id.isdigit() and live_run_id != str(current_run_id):
            try:
                data = _github_json(
                    f"{api}/repos/{repo}/actions/runs/{live_run_id}/artifacts",
                    token,
                    opener=opener,
                )
                art = _pick_pages_artifact(list(data.get("artifacts", [])))
                if art is not None:
                    return {
                        "previous_run_id": live_run_id,
                        "previous_commit": live_commit,
                        "previous_artifact_id": str(art["id"]),
                        "previous_artifact_url": str(art["archive_download_url"]),
                        "source": "live-meta",
                    }
            except (OSError, urllib.error.URLError, ValueError):
                pass

    try:
        runs_data = _github_json(
            f"{api}/repos/{repo}/actions/workflows/{workflow_file}/runs?branch=main&status=success&per_page=20",
            token,
            opener=opener,
        )
    except (OSError, urllib.error.URLError, ValueError):
        return empty

    for run in runs_data.get("workflow_runs", []):
        run_id = str(run.get("id", "")).strip()
        if not run_id or run_id == str(current_run_id):
            continue
        try:
            arts_data = _github_json(
                f"{api}/repos/{repo}/actions/runs/{run_id}/artifacts",
                token,
                opener=opener,
            )
        except (OSError, urllib.error.URLError, ValueError):
            continue
        art = _pick_pages_artifact(list(arts_data.get("artifacts", [])))
        if art is not None:
            return {
                "previous_run_id": run_id,
                "previous_commit": str(run.get("head_sha", "")).strip(),
                "previous_artifact_id": str(art["id"]),
                "previous_artifact_url": str(art["archive_download_url"]),
                "source": "workflow-history",
            }

    return empty


def _validate_rel_member(name: str) -> str:
    if name.startswith("/") or ".." in Path(name).parts:
        raise ValueError(f"Unsafe archive member path: {name!r}")
    clean = name
    while clean.startswith("./"):
        clean = clean[2:]
    clean = posixpath.normpath(clean) if clean not in ("", ".") else "."
    if clean == ".." or clean.startswith("../") or clean.startswith("/"):
        raise ValueError(f"Unsafe archive member path: {name!r}")
    return clean


def safe_extract_pages_zip(
    zip_bytes: bytes,
    out_dir: Path,
    *,
    expected_domain: str = "stochology.org",
) -> dict[str, Any]:
    """Safely unpack a GitHub Pages artifact ZIP (`artifact.tar`) and validate its CNAME/index."""
    with zipfile.ZipFile(io.BytesIO(zip_bytes)) as zf:
        tar_names = [
            info.filename
            for info in zf.infolist()
            if not info.is_dir()
            and (info.filename == "artifact.tar" or info.filename.endswith((".tar", ".tar.gz", ".tgz")))
        ]
        if not tar_names:
            raise ValueError("Pages artifact ZIP contains no inner artifact.tar")
        tar_name = "artifact.tar" if "artifact.tar" in tar_names else tar_names[0]
        raw_tar = zf.read(tar_name)

    out_root = out_dir.resolve()
    out_root.parent.mkdir(parents=True, exist_ok=True)
    staging_root = Path(
        tempfile.mkdtemp(prefix=f".{out_root.name}.staging-", dir=str(out_root.parent))
    ).resolve()

    extracted_files = 0
    try:
        with tarfile.open(fileobj=io.BytesIO(raw_tar), mode="r:*") as tf:
            members = tf.getmembers()
            validated_members: list[tuple[tarfile.TarInfo, str]] = []
            for member in members:
                rel = _validate_rel_member(member.name)
                if rel == ".":
                    if member.isdir():
                        continue
                    raise ValueError(
                        f"Forbidden non-directory archive member resolving to root: {member.name!r}"
                    )
                dest = (staging_root / rel).resolve()
                if dest != staging_root and staging_root not in dest.parents:
                    raise ValueError(f"Archive path escapes output dir: {member.name!r}")
                if not (member.isdir() or member.isreg()):
                    raise ValueError(
                        f"Forbidden non-regular/non-directory archive member: {member.name!r}"
                    )
                validated_members.append((member, rel))

            for member, rel in validated_members:
                dest = (staging_root / rel).resolve()
                if dest != staging_root and staging_root not in dest.parents:
                    raise ValueError(f"Archive path escapes output dir on extract: {member.name!r}")
                if member.isdir():
                    dest.mkdir(parents=True, exist_ok=True)
                elif member.isreg():
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    src_f = tf.extractfile(member)
                    if src_f is None:
                        raise ValueError(f"Unreadable regular member: {member.name!r}")
                    with src_f, open(dest, "wb") as dst_f:
                        shutil.copyfileobj(src_f, dst_f)
                    extracted_files += 1

        index_file = staging_root / "index.html"
        if not index_file.is_file() or index_file.stat().st_size == 0:
            raise ValueError(f"Restored Pages artifact missing non-empty index.html in {out_root}")

        cname_file = staging_root / "CNAME"
        if not cname_file.is_file():
            raise ValueError(f"Restored Pages artifact missing CNAME in {out_root}")
        actual_domain = cname_file.read_text(encoding="utf-8").strip()
        if actual_domain != expected_domain:
            raise ValueError(
                f"Restored Pages CNAME mismatch: expected {expected_domain!r}, got {actual_domain!r}"
            )

        deploy_meta: dict[str, Any] | None = None
        meta_file = staging_root / "assets" / "deploy-meta.json"
        if meta_file.is_file():
            try:
                loaded = json.loads(meta_file.read_text(encoding="utf-8"))
                if isinstance(loaded, dict):
                    deploy_meta = loaded
            except ValueError:
                deploy_meta = None

        backup_dir: Path | None = None
        try:
            if out_root.exists() or out_root.is_symlink():
                backup_dir = (
                    out_root.parent / f".{out_root.name}.backup-{os.getpid()}-{time.monotonic_ns()}"
                )
                if out_root.is_symlink() or not out_root.is_dir():
                    out_root.replace(backup_dir)
                else:
                    out_root.rename(backup_dir)
            staging_root.rename(out_root)
        except BaseException:
            if backup_dir is not None and backup_dir.exists() and not out_root.exists():
                with contextlib.suppress(OSError):
                    backup_dir.rename(out_root)
            raise
        finally:
            if backup_dir is not None and backup_dir.exists():
                shutil.rmtree(backup_dir, ignore_errors=True)
    finally:
        if staging_root.exists():
            shutil.rmtree(staging_root, ignore_errors=True)

    return {
        "files": extracted_files,
        "domain": actual_domain,
        "deploy_meta": deploy_meta,
    }


def restore_artifact(
    artifact_url: str,
    out_dir: Path,
    token: str,
    *,
    expected_domain: str = "stochology.org",
    opener: Any = None,
) -> dict[str, Any]:
    """Download a GitHub Pages artifact ZIP (stripping auth on cross-host redirects) and unpack it."""
    if not artifact_url:
        raise ValueError("Missing previous artifact download URL; cannot roll back")
    if not token:
        raise ValueError("Missing GitHub token; cannot download previous artifact")
    http_opener = (
        opener if opener is not None else urllib.request.build_opener(_StripAuthRedirectHandler())
    )
    req = urllib.request.Request(
        artifact_url,
        headers={
            "Accept": "application/vnd.github+json",
            "Authorization": f"Bearer {token}",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "stochology-pages-rollback",
        },
    )
    with http_opener.open(req, timeout=60) as resp:
        zip_bytes = resp.read()
    return safe_extract_pages_zip(zip_bytes, out_dir, expected_domain=expected_domain)


def verify_restored_live(
    site_url: str,
    *,
    expect_run_id: str = "",
    expect_commit: str = "",
    wait_s: float = 180.0,
    poll_s: float = 5.0,
    opener: Any = None,
) -> dict[str, Any]:
    """Verify `<site_url>` returns HTTP 200 and matches the restored `deploy-meta.json` if present."""
    http_opener = opener if opener is not None else urllib.request.build_opener()
    deadline = time.monotonic() + wait_s
    root_url = site_url.rstrip("/")
    last_info = "no response"

    while True:
        stamp = int(time.time() * 1000)
        try:
            req_home = urllib.request.Request(
                f"{root_url}/?t={stamp}",
                headers={"Cache-Control": "no-cache", "Pragma": "no-cache"},
            )
            with http_opener.open(req_home, timeout=15) as resp:
                home_status = getattr(resp, "status", 200)
                home_body = resp.read()
            if home_status != 200 or len(home_body) == 0:
                last_info = f"home status={home_status} bytes={len(home_body)}"
            elif not expect_run_id and not expect_commit:
                return {"ok": True, "site_url": root_url, "home_status": home_status}
            else:
                meta = fetch_live_deploy_meta(root_url, opener=http_opener)
                if meta is not None:
                    run_ok = not expect_run_id or str(meta.get("run_id", "")) == str(expect_run_id)
                    commit_ok = not expect_commit or str(meta.get("commit", "")) == expect_commit
                    if run_ok and commit_ok:
                        return {
                            "ok": True,
                            "site_url": root_url,
                            "home_status": home_status,
                            "deploy_meta": meta,
                        }
                    last_info = f"deploy-meta mismatch: {meta!r}"
                else:
                    last_info = "deploy-meta.json missing"
        except (OSError, urllib.error.URLError, ValueError) as exc:
            last_info = str(exc)

        if time.monotonic() >= deadline:
            raise RuntimeError(
                f"Timed out verifying restored live site {root_url} "
                f"(expect_run_id={expect_run_id!r}, expect_commit={expect_commit!r}; last={last_info})"
            )
        time.sleep(max(0.05, min(poll_s, max(0.05, deadline - time.monotonic()))))


def build_parser() -> argparse.ArgumentParser:
    """Create CLI argument parser for Pages capture, restore, and verification."""
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    cap = sub.add_parser("capture", help="Capture currently online Pages artifact for rollback")
    cap.add_argument("--repo", required=True, help="GitHub owner/repo")
    cap.add_argument("--site-url", required=True, help="Live Pages URL (e.g. https://stochology.org)")
    cap.add_argument("--current-run-id", required=True, help="Current workflow run ID")
    cap.add_argument("--workflow-file", default="pages.yml", help="Pages workflow filename")
    cap.add_argument("--github-output", default=None, help="Optional GITHUB_OUTPUT path to append key=value")

    rest = sub.add_parser("restore", help="Download and validate previous Pages artifact into --out-dir")
    rest.add_argument("--artifact-url", required=True, help="GitHub artifact archive_download_url")
    rest.add_argument("--out-dir", type=Path, required=True, help="Output directory for restored Pages files")
    rest.add_argument("--expected-domain", default="stochology.org", help="Expected CNAME domain")

    ver = sub.add_parser("verify-restored", help="Poll live site until restored deployment is online")
    ver.add_argument("--site-url", required=True, help="Live Pages URL (e.g. https://stochology.org)")
    ver.add_argument("--expect-run-id", default="", help="Expected restored run_id")
    ver.add_argument("--expect-commit", default="", help="Expected restored commit SHA")
    ver.add_argument("--wait-s", type=float, default=180.0, help="Max wait seconds (default: 180)")
    ver.add_argument("--poll-s", type=float, default=5.0, help="Poll interval seconds (default: 5)")
    return parser


def main(argv: list[str] | None = None) -> int:
    """CLI entry point for Pages rollback operations."""
    args = build_parser().parse_args(argv)
    token = os.environ.get("GH_TOKEN", "") or os.environ.get("GITHUB_TOKEN", "")

    if args.command == "capture":
        info = capture_previous_artifact(
            args.repo,
            args.site_url,
            args.current_run_id,
            token,
            workflow_file=args.workflow_file,
        )
        if args.github_output:
            with open(args.github_output, "a", encoding="utf-8") as fh:
                for key, val in info.items():
                    clean_val = str(val).replace("\n", " ").replace("\r", " ")
                    fh.write(f"{key}={clean_val}\n")
        print(json.dumps(info, indent=2))
        return 0

    if args.command == "restore":
        try:
            summary = restore_artifact(
                args.artifact_url,
                args.out_dir,
                token,
                expected_domain=args.expected_domain,
            )
        except (OSError, urllib.error.URLError, ValueError, zipfile.BadZipFile, tarfile.TarError) as exc:
            print(f"ERROR: {exc}", file=sys.stderr)
            return 1
        print(json.dumps(summary, indent=2))
        return 0

    if args.command == "verify-restored":
        try:
            res = verify_restored_live(
                args.site_url,
                expect_run_id=args.expect_run_id,
                expect_commit=args.expect_commit,
                wait_s=args.wait_s,
                poll_s=args.poll_s,
            )
        except RuntimeError as exc:
            print(f"ERROR: {exc}", file=sys.stderr)
            return 1
        print(json.dumps(res, indent=2))
        return 0

    return 2


if __name__ == "__main__":
    raise SystemExit(main())
