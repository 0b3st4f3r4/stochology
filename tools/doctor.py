#!/usr/bin/env python3
"""Cross-platform environment checker for Stochology (Linux & macOS)."""

from __future__ import annotations

import argparse
import importlib.util
import json
import platform
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]


def _cmd_version(args: list[str]) -> str | None:
    exe = shutil.which(args[0])
    if exe is None:
        return None
    try:
        proc = subprocess.run(args, capture_output=True, text=True, timeout=5, check=False)
        out = (proc.stdout or proc.stderr or "").strip().splitlines()
        return out[0].strip() if out else "installed"
    except (OSError, subprocess.SubprocessError):
        return "installed"


def _expected_lean_toolchain() -> str | None:
    tc = REPO_ROOT / "formal" / "lean" / "lean-toolchain"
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
        "duckdb": "python3 -m pip install -r .github/requirements-ci.txt",
        "psycopg2": "python3 -m pip install psycopg2-binary",
        "yaml": "python3 -m pip install -r .github/requirements-ci.txt",
        "kubectl": "brew install kubectl" if is_mac else "Install kubectl or k3s",
        "helm": "brew install helm" if is_mac else "Install Helm >= 3.14",
        "docker": "Install OrbStack, Colima, or Docker Desktop" if is_mac else "Install Docker / k3s",
        "openclaw": "npm install -g openclaw@2026.12.8",
    }
    return hints.get(name, f"Install {name}")


def collect_report() -> dict[str, Any]:
    os_name = platform.system()
    arch = platform.machine()
    expected_lean = _expected_lean_toolchain()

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
        ("kubectl", ["kubectl", "version", "--client"], "optional"),
        ("helm", ["helm", "version", "--short"], "optional"),
        ("docker", ["docker", "--version"], "optional"),
        ("openclaw", ["openclaw", "--version"], "optional"),
    ):
        ver = _cmd_version(args)
        ok = ver is not None
        if tool == "node" and ver:
            raw_v = ver.lstrip("v").split(".", 1)[0]
            try:
                ok = int(raw_v) >= 22
            except ValueError:
                ok = True
        note = ""
        if tool == "lean" and expected_lean and ver and expected_lean.split(":")[-1].lstrip("v") not in ver:
            note = f"expected {expected_lean}"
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

    req_fail = sum(1 for c in checks if c["tier"] == "required" and not c["ok"])
    all_fail = sum(1 for c in checks if not c["ok"])
    return {
        "os": os_name,
        "arch": arch,
        "repo_root": str(REPO_ROOT),
        "expected_lean_toolchain": expected_lean,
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
