#!/usr/bin/env python3
"""Cross-platform environment checker for Stochology (Linux & macOS)."""

from __future__ import annotations

import argparse
import importlib.util
import json
import os
import platform
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]

_CHROMIUM_CANDIDATES = (
    "google-chrome",
    "google-chrome-stable",
    "chromium",
    "chromium-browser",
    "/snap/bin/chromium",
    "/usr/bin/google-chrome",
    "/usr/bin/chromium",
    "/usr/bin/chromium-browser",
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
)


def _cmd_version(args: list[str]) -> str | None:
    exe = shutil.which(args[0])
    if exe is None:
        return None
    try:
        proc = subprocess.run(args, capture_output=True, text=True, timeout=5, check=False)
        if proc.returncode != 0:
            return None
        out = (proc.stdout or proc.stderr or "").strip().splitlines()
        return out[0].strip() if out else "installed"
    except (OSError, subprocess.SubprocessError):
        return None


def _expected_lean_toolchain() -> str | None:
    tc = REPO_ROOT / "formal" / "lean" / "lean-toolchain"
    if tc.is_file():
        return tc.read_text(encoding="utf-8").strip()
    return None


def _expected_lean_mathlib_toolchain() -> str | None:
    tc = REPO_ROOT / "formal" / "lean-mathlib" / "lean-toolchain"
    if tc.is_file():
        return tc.read_text(encoding="utf-8").strip()
    return None


def _install_hint(name: str, os_name: str) -> str:
    is_mac = os_name == "Darwin"
    hints = {
        "python3": "brew install python@3.13" if is_mac else "Install Python >= 3.12 via pyenv or apt",
        "git": "brew install git" if is_mac else "sudo apt-get install -y git",
        "curl": "brew install curl" if is_mac else "sudo apt-get install -y curl",
        "rustc": "curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | sh",
        "cargo": "curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | sh",
        "node": "brew install node@24" if is_mac else "nvm install 24",
        "lean": "curl https://raw.githubusercontent.com/leanprover/elan/master/elan-init.sh -sSf | sh",
        "lake": "curl https://raw.githubusercontent.com/leanprover/elan/master/elan-init.sh -sSf | sh",
        "mdbook": "brew install mdbook" if is_mac else "cargo install mdbook --locked --version 0.5.3",
        "chromium": "brew install --cask chromium" if is_mac else "sudo apt-get install -y chromium-browser (or sudo snap install chromium)",
        "duckdb": "python3 -m pip install -r .github/requirements-ci.txt",
        "psycopg2": "python3 -m pip install psycopg2-binary",
        "yaml": "python3 -m pip install -r .github/requirements-ci.txt",
        "docker": "Install OrbStack, Colima, or Docker Desktop" if is_mac else "Install Docker Engine",
        "docker-compose": "Included with OrbStack, Colima, or Docker Desktop" if is_mac else "sudo apt-get install -y docker-compose-v2",
        "openclaw": "npm install -g openclaw@2026.12.8",
    }
    return hints.get(name, f"Install {name}")


def _find_chromium_binary() -> str | None:
    candidates: list[str] = []
    env_bin = os.environ.get("CHROME_BIN", "").strip()
    if env_bin:
        candidates.append(env_bin)
    candidates.extend(_CHROMIUM_CANDIDATES)
    for cand in candidates:
        resolved = shutil.which(cand) or (cand if os.path.isfile(cand) and os.access(cand, os.X_OK) else None)
        if resolved:
            return resolved
    return None


def _check_chromium(os_name: str, repo_root: Path = REPO_ROOT) -> dict[str, Any]:
    resolved = _find_chromium_binary()
    if resolved is None:
        return {
            "name": "chromium",
            "tier": "recommended",
            "ok": False,
            "version": "missing",
            "note": "",
            "hint": _install_hint("chromium", os_name),
        }

    try:
        proc = subprocess.run([resolved, "--version"], capture_output=True, text=True, timeout=5, check=False)
        raw_out = (proc.stdout or proc.stderr or "").strip()
        first_line = raw_out.splitlines()[0].strip() if raw_out else "installed"
        rc = proc.returncode
    except (OSError, subprocess.SubprocessError) as exc:
        return {
            "name": "chromium",
            "tier": "recommended",
            "ok": False,
            "version": "unusable",
            "note": str(exc),
            "hint": _install_hint("chromium", os_name),
        }

    if rc != 0 or "cannot open shared object file" in raw_out or "error while loading shared libraries" in raw_out:
        return {
            "name": "chromium",
            "tier": "recommended",
            "ok": False,
            "version": "unusable",
            "note": first_line,
            "hint": _install_hint("chromium", os_name),
        }

    try:
        resolved_real = str(Path(resolved).resolve())
    except OSError:
        resolved_real = resolved
    is_snap = "/snap/" in resolved or "/snap/" in resolved_real or "snap" in first_line.lower()
    if is_snap:
        hidden_parts = [p for p in repo_root.resolve().parts if p.startswith(".") and p not in (".", "..")]
        if hidden_parts:
            return {
                "name": "chromium",
                "tier": "recommended",
                "ok": False,
                "version": first_line,
                "note": f"Snap Chromium blocked by hidden workspace path ({', '.join(hidden_parts)})",
                "hint": "Move workspace out of hidden directories (.*) or set CHROME_BIN to a non-snap Chromium",
            }
        return {
            "name": "chromium",
            "tier": "recommended",
            "ok": True,
            "version": first_line,
            "note": "snap confinement: non-hidden workspace OK",
            "hint": "",
        }

    return {
        "name": "chromium",
        "tier": "recommended",
        "ok": True,
        "version": first_line,
        "note": "",
        "hint": "",
    }


def _resolve_pre_commit_home() -> Path:
    env_home = os.environ.get("PRE_COMMIT_HOME", "").strip()
    if env_home:
        return Path(env_home).expanduser()
    xdg_cache = os.environ.get("XDG_CACHE_HOME", "").strip()
    base = Path(xdg_cache).expanduser() if xdg_cache else Path.home() / ".cache"
    return base / "pre-commit"


def _check_pre_commit_home(cache_dir: Path | None = None) -> dict[str, Any]:
    target = cache_dir if cache_dir is not None else _resolve_pre_commit_home()
    source_label = "PRE_COMMIT_HOME" if os.environ.get("PRE_COMMIT_HOME", "").strip() else "default cache"
    if target.exists():
        writable = target.is_dir() and os.access(target, os.W_OK | os.X_OK)
        if writable and (target / ".lock").exists():
            writable = os.access(target / ".lock", os.W_OK)
    else:
        probe = target.parent
        while not probe.exists() and probe != probe.parent:
            probe = probe.parent
        writable = probe.is_dir() and os.access(probe, os.W_OK | os.X_OK)

    if writable:
        return {
            "name": "pre-commit",
            "tier": "recommended",
            "ok": True,
            "version": str(target),
            "note": f"{source_label} writable",
            "hint": "",
        }
    return {
        "name": "pre-commit",
        "tier": "recommended",
        "ok": False,
        "version": "not writable",
        "note": str(target),
        "hint": "export PRE_COMMIT_HOME=${XDG_CACHE_HOME:-$HOME/.cache}/pre-commit (or a persistent user-writable directory)",
    }


def collect_report() -> dict[str, Any]:
    os_name = platform.system()
    arch = platform.machine()
    expected_lean = _expected_lean_toolchain()
    expected_lean_mathlib = _expected_lean_mathlib_toolchain()

    checks: list[dict[str, Any]] = []

    py_ver = f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}"
    checks.append({
        "name": "python3",
        "tier": "required",
        "ok": sys.version_info >= (3, 12),
        "version": py_ver,
        "hint": _install_hint("python3", os_name),
    })

    for tool, args, tier in (
        ("git", ["git", "--version"], "required"),
        ("curl", ["curl", "--version"], "required"),
        ("rustc", ["rustc", "--version"], "required"),
        ("cargo", ["cargo", "--version"], "required"),
        ("node", ["node", "--version"], "required"),
        ("lean", ["lean", "--version"], "recommended"),
        ("lake", ["lake", "--version"], "recommended"),
        ("mdbook", ["mdbook", "--version"], "recommended"),
        ("docker", ["docker", "--version"], "optional"),
        ("docker-compose", ["docker", "compose", "version"], "optional"),
        ("openclaw", ["openclaw", "--version"], "optional"),
    ):
        ver = _cmd_version(args)
        ok = ver is not None
        if tool == "node" and ver:
            raw_v = ver.lstrip("v").split(".", 1)[0]
            try:
                ok = int(raw_v) >= 22
            except ValueError:
                ok = False
        note = ""
        if tool == "lean":
            notes: list[str] = []
            if expected_lean and expected_lean_mathlib and expected_lean != expected_lean_mathlib:
                ok = False
                notes.append(f"toolchain drift: {expected_lean} vs mathlib {expected_lean_mathlib}")
            pin = expected_lean or expected_lean_mathlib
            if pin and ver and pin.split(":")[-1].lstrip("v") not in ver:
                notes.append(f"expected {pin}")
            elif expected_lean_mathlib and ver and expected_lean_mathlib.split(":")[-1].lstrip("v") not in ver:
                notes.append(f"expected mathlib {expected_lean_mathlib}")
            note = "; ".join(notes)
        checks.append({
            "name": tool,
            "tier": tier,
            "ok": ok,
            "version": ver or "missing",
            "note": note,
            "hint": "" if ok else _install_hint(tool, os_name),
        })

    for mod, tier in (("duckdb", "optional"), ("psycopg2", "optional"), ("yaml", "recommended")):
        ok = importlib.util.find_spec(mod) is not None
        checks.append({
            "name": f"py:{mod}",
            "tier": tier,
            "ok": ok,
            "version": "installed" if ok else "missing",
            "note": "",
            "hint": "" if ok else _install_hint(mod, os_name),
        })

    checks.append(_check_chromium(os_name))
    checks.append(_check_pre_commit_home())

    req_fail = sum(1 for c in checks if c["tier"] == "required" and not c["ok"])
    all_fail = sum(1 for c in checks if not c["ok"])
    return {
        "os": os_name,
        "arch": arch,
        "repo_root": str(REPO_ROOT),
        "expected_lean_toolchain": expected_lean,
        "expected_lean_mathlib_toolchain": expected_lean_mathlib,
        "required_failures": req_fail,
        "total_missing": all_fail,
        "checks": checks,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--strict", action="store_true", help="Exit non-zero if any check (required/recommended/optional) is missing.")
    args = parser.parse_args(argv)

    rep = collect_report()
    if args.json:
        print(json.dumps(rep, indent=2))
    else:
        print(f"Stochology Doctor ({rep['os']} / {rep['arch']}) — {rep['repo_root']}")
        if rep["expected_lean_toolchain"]:
            print(f"Pinned Lean toolchain: {rep['expected_lean_toolchain']}")
        print(f"{'CHECK':<14} {'TIER':<12} {'STATUS':<8} {'VERSION / DETAILS'}")
        print("-" * 72)
        for c in rep["checks"]:
            status = "OK" if c["ok"] else "MISSING"
            detail = c["version"]
            if c.get("note"):
                detail += f" ({c['note']})"
            if not c["ok"] and c.get("hint"):
                detail += f" -> {c['hint']}"
            print(f"{c['name']:<14} {c['tier']:<12} {status:<8} {detail}")

    if args.strict:
        return 1 if rep["total_missing"] > 0 else 0
    return 1 if rep["required_failures"] > 0 else 0


if __name__ == "__main__":
    raise SystemExit(main())
