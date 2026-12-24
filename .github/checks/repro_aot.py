#!/usr/bin/env python3
"""Bit-for-bit AOT `.cwasm` reproducibility and static Regime III-B independence check (P2-C1)."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import tomllib

_CHECKS_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(_CHECKS_DIR))
import wasm_gates
from wasm_gates import ROOT, sha256_file

with open(_CHECKS_DIR / "gates.toml", "rb") as _gates_f:
    _REPRO_AOT = tomllib.load(_gates_f)["repro_aot"]

TARGETS = tuple(_REPRO_AOT["targets"])
FORBIDDEN_EMERGENCY_TOKENS = tuple(_REPRO_AOT["forbidden_emergency_tokens"])


def parse_kv(stdout: str) -> dict[str, str]:
    fields: dict[str, str] = {}
    for token in stdout.strip().split():
        if "=" in token:
            k, v = token.split("=", 1)
            fields[k] = v
    return fields


def check_static_regime_iiib_independence() -> None:
    emergency_rs = ROOT / "crates" / "host-workspace" / "stoch-host" / "src" / "emergency.rs"
    metrics_rs = ROOT / "crates" / "host-workspace" / "stoch-host" / "src" / "metrics.rs"
    for path in (emergency_rs, metrics_rs):
        if not path.is_file():
            raise RuntimeError(f"missing required source for static check: {path}")

    texts = {src: src.read_text(encoding="utf-8") for src in (emergency_rs, metrics_rs)}
    if "step(" not in texts[emergency_rs]:
        raise RuntimeError("emergency.rs must call stoch_core::step directly")

    for src, body in texts.items():
        for token in FORBIDDEN_EMERGENCY_TOKENS:
            if token in body:
                raise RuntimeError(
                    f"static Regime III-B rule violated: {src.relative_to(ROOT)} contains {token!r}"
                )
    print("static-iiib  pass  emergency.rs calls stoch_core::step with zero consensus/lock/async dependencies")


def build_aot_repro_binary(tmpdir: Path) -> Path:
    env = os.environ.copy()
    env.pop("CARGO_TARGET_DIR", None)
    res = wasm_gates.run_cargo(
        ["build", "--release", "--offline", "--locked", "-p", "stoch-aot", "--bin", "stoch_aot_repro"],
        cwd=ROOT / "crates" / "host-workspace",
        tmpdir=tmpdir,
        env=env,
    )
    if res.returncode != 0:
        raise RuntimeError(
            "building stoch_aot_repro failed:\n" + res.stdout[-2000:] + res.stderr[-4000:]
        )
    bin_path = ROOT / "target" / "host-workspace" / "release" / "stoch_aot_repro"
    if not bin_path.is_file():
        raise RuntimeError(f"expected binary not found at {bin_path}")
    return bin_path


def run_aot_precompile(
    aot_bin: Path,
    wasm_path: Path,
    out_path: Path,
    target: str,
    env_overrides: dict[str, str],
) -> dict[str, str]:
    env = os.environ.copy()
    env.update(env_overrides)
    res = subprocess.run(
        [
            str(aot_bin),
            "--wasm",
            str(wasm_path),
            "--out",
            str(out_path),
            "--target",
            target,
        ],
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    if res.returncode != 0:
        raise RuntimeError(
            f"stoch_aot_repro failed for {target}:\n{res.stdout}\n{res.stderr}"
        )
    return parse_kv(res.stdout)


def main() -> int:
    check_static_regime_iiib_independence()

    tmp_base = Path(os.environ.get("TMPDIR") or tempfile.gettempdir())
    tmp_base.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=tmp_base, prefix="stoch-repro-aot-") as scratch:
        work = Path(scratch)
        aot_bin = build_aot_repro_binary(work)

        tree_a = wasm_gates.clone_tree(ROOT, work / "tree-a")
        tree_b = wasm_gates.clone_tree(ROOT, work / "tree-b")

        env_a = {**wasm_gates.PERTURB_ENVS[0], "SOURCE_DATE_EPOCH": "0"}
        env_b = {**wasm_gates.PERTURB_ENVS[1], "SOURCE_DATE_EPOCH": "0"}

        wasm_a = wasm_gates.build(tree_a, work / "tmp-a", shipped=True, extra_env=env_a)
        wasm_b = wasm_gates.build(tree_b, work / "tmp-b", shipped=True, extra_env=env_b)
        wasm_a_bytes = wasm_a.read_bytes()
        if wasm_a_bytes != wasm_b.read_bytes():
            raise RuntimeError("stoch_abi.wasm differs between clean perturbed builds")
        print(
            f"wasm-repro   pass  bytes={len(wasm_a_bytes)} sha256={sha256_file(wasm_a)[:16]}…"
        )

        b3sum_bin = shutil.which("b3sum")
        for target in TARGETS:
            cwasm_a = work / f"stoch_abi.{target}.a.cwasm"
            cwasm_b = work / f"stoch_abi.{target}.b.cwasm"
            info_a = run_aot_precompile(aot_bin, wasm_a, cwasm_a, target, env_a)
            info_b = run_aot_precompile(aot_bin, wasm_b, cwasm_b, target, env_b)

            sha_a = sha256_file(cwasm_a)
            sha_b = sha256_file(cwasm_b)
            if (
                sha_a != sha_b
                or info_a.get("cwasm_blake3") != info_b.get("cwasm_blake3")
            ):
                raise RuntimeError(
                    f"AOT .cwasm diverged for {target}: a={sha_a} b={sha_b}"
                )
            if b3sum_bin:
                b3_a = subprocess.check_output([b3sum_bin, str(cwasm_a)], text=True).split()[0]
                b3_b = subprocess.check_output([b3sum_bin, str(cwasm_b)], text=True).split()[0]
                if b3_a != b3_b or b3_a != info_a.get("cwasm_blake3"):
                    raise RuntimeError(f"b3sum mismatch for {target}: {b3_a} vs {b3_b}")
            print(
                f"cwasm-repro  pass  target={target} bytes={cwasm_a.stat().st_size} "
                f"sha256={sha_a[:16]}… blake3={info_a.get('cwasm_blake3', '')[:16]}…"
            )

    print("all AOT .cwasm reproducibility and static Regime III-B checks pass")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
