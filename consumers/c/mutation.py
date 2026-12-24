#!/usr/bin/env python3
"""14-point ABI v3 mutation study for the C11 consumer (`D1`-`D14`).

Applies 14 targeted single-line mutations to temporary copies of `stoch_abi.h`
and `run.c` inside `tempfile.TemporaryDirectory`, compiles with `gcc` or `clang`
(`-std=c11 -Wall -Wextra -Werror`), runs against `target/release/libstoch_abi.so`,
and verifies that all 14 mutations are caught after an unmutated control pass.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
HEADER_PATH = HERE / "stoch_abi.h"
SOURCE_PATH = HERE / "run.c"
SO_PATH = Path(os.environ.get("STOCH_SO_PATH", ROOT / "target/release/libstoch_abi.so"))
VECTORS_PATH = Path(os.environ.get("STOCH_VECTORS_PATH", ROOT / "crates/stoch-core/vectors.kv"))


@dataclass(frozen=True)
class Mutation:
    """Single-line divergence-point mutation specification."""

    point: str
    target: str
    why: str
    old_line: str
    new_line: str


MUTATIONS: tuple[Mutation, ...] = (
    Mutation(
        point="D1",
        target="stoch_abi.h",
        why="ABI version constant drifts from 3, violating handshake version check",
        old_line="#define STOCH_ABI_VERSION          INT64_C(3)",
        new_line="#define STOCH_ABI_VERSION          INT64_C(4)",
    ),
    Mutation(
        point="D2",
        target="stoch_abi.h",
        why="probe fraction is adjusted on the caller side instead of crossing verbatim",
        old_line="        out->fraction = raw->payload_0;",
        new_line="        out->fraction = raw->payload_0 + 1;",
    ),
    Mutation(
        point="D3",
        target="run.c",
        why="lower bound `l` is byte-swapped to big-endian on the wire",
        old_line="    out->l = row->val[COL_L];",
        new_line="    out->l = (int64_t)__builtin_bswap64((uint64_t)row->val[COL_L]);",
    ),
    Mutation(
        point="D4",
        target="run.c",
        why="Missing sentinel (-1) on `s_vital` is coerced to present zero",
        old_line="    return view ? view->wire.s_vital : STOCH_SCORE_MISSING;",
        new_line="    return (view && view->wire.s_vital >= 0) ? view->wire.s_vital : 0;",
    ),
    Mutation(
        point="D5",
        target="stoch_abi.h",
        why="regime tag check widens to 0..=6 so an unknown tag is accepted",
        old_line="    if (tag > 5) {",
        new_line="    if (tag > 6) {",
    ),
    Mutation(
        point="D6",
        target="run.c",
        why="arena triple capacity drops to 1 step so MAX_STEPS=1024 overflows bounds",
        old_line="    size_t triples_bytes = (size_t)STOCH_MAX_STEPS * sizeof(stoch_step_triple_t);",
        new_line="    size_t triples_bytes = sizeof(stoch_step_triple_t);",
    ),
    Mutation(
        point="D7",
        target="stoch_abi.h",
        why="E_CALLER_CONTRACT shifts from -14 to -1, aliasing core refusal codes",
        old_line="#define STOCH_E_CALLER_CONTRACT    (-14)",
        new_line="#define STOCH_E_CALLER_CONTRACT    (-1)",
    ),
    Mutation(
        point="D8",
        target="stoch_abi.h",
        why="negative regime refusal code is not returned as a refusal in decode_regime",
        old_line="    if (tag < 0) { return tag; } /* preserve negative regime/caller refusal */",
        new_line="    if (tag < -100) { return tag; } /* preserve negative regime/caller refusal */",
    ),
    Mutation(
        point="D9",
        target="run.c",
        why="instrument field is dropped in favor of gov_floor, misrouting quarantine",
        old_line="    out->instrument = instrument;",
        new_line="    out->instrument = (row->val[COL_GOV_FLOOR] == 1) ? 1 : 0;",
    ),
    Mutation(
        point="D10",
        target="run.c",
        why="acceptance threshold shifts by +1, moving the half-open band edge",
        old_line="    rec.accept_threshold = DEFAULT_ACCEPT_THRESHOLD;",
        new_line="    rec.accept_threshold = DEFAULT_ACCEPT_THRESHOLD + 1;",
    ),
    Mutation(
        point="D11",
        target="run.c",
        why="consumer demands an undeclared export outside the closed 7-symbol surface",
        old_line='    "diagnose",',
        new_line='    "diagnose_v2",',
    ),
    Mutation(
        point="D12",
        target="run.c",
        why="digest buffer pointer is offset by 1 byte, breaking SHA-256 parity",
        old_line="    int32_t dig_ptr = arena_ptr_i32(&arena, arena.digest, STOCH_DIGEST_BYTES);",
        new_line="    int32_t dig_ptr = arena_ptr_i32(&arena, arena.digest + 1, STOCH_DIGEST_BYTES);",
    ),
    Mutation(
        point="D13",
        target="stoch_abi.h",
        why="NoAction maps to ActionSet::InwardOnly instead of ActionSet::None",
        old_line="        return STOCH_ACTION_NONE;",
        new_line="        return STOCH_ACTION_INWARD_ONLY;",
    ),
    Mutation(
        point="D14",
        target="stoch_abi.h",
        why="unknown InwardAction constraint payload is accepted instead of refused",
        old_line="        if (raw->payload_1 < 0 || raw->payload_1 > 1) {",
        new_line="        if (false) {",
    ),
)


def pick_compiler() -> str:
    """Select C11 compiler from CC or PATH (gcc/clang)."""
    env_cc = os.environ.get("CC")
    if env_cc:
        resolved = shutil.which(env_cc)
        if resolved:
            return resolved
    for candidate in ("gcc", "clang"):
        resolved = shutil.which(candidate)
        if resolved:
            return resolved
    raise RuntimeError("no C compiler (gcc or clang) found in PATH")


def ensure_shared_lib() -> None:
    """Build target/release/libstoch_abi.so offline if missing."""
    if SO_PATH.is_file():
        return
    env = dict(os.environ)
    if not env.get("TMPDIR"):
        fallback_tmp = Path.home() / ".cache" / "rs-tmp"
        fallback_tmp.mkdir(parents=True, exist_ok=True)
        env["TMPDIR"] = str(fallback_tmp)
    proc = subprocess.run(
        ["cargo", "build", "--release", "--offline", "--locked", "-p", "stoch-abi"],
        cwd=ROOT,
        env=env,
        check=False,
    )
    if proc.returncode != 0 or not SO_PATH.is_file():
        raise RuntimeError(f"failed to build {SO_PATH}")


def compile_and_run(cc: str, workdir: Path, bin_name: str) -> tuple[str, int]:
    """Compile run.c in workdir and execute against libstoch_abi.so and vectors.kv."""
    bin_path = workdir / bin_name
    comp = subprocess.run(
        [
            cc,
            "-std=c11",
            "-Wall",
            "-Wextra",
            "-Werror",
            "-O2",
            "-I",
            str(workdir),
            "-o",
            str(bin_path),
            str(workdir / "run.c"),
            "-ldl",
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    if comp.returncode != 0:
        return ("compile-fail", comp.returncode)

    run = subprocess.run(
        [str(bin_path), "--so", str(SO_PATH), "--vectors", str(VECTORS_PATH)],
        capture_output=True,
        text=True,
        check=False,
    )
    return ("runtime-pass" if run.returncode == 0 else "runtime-fail", run.returncode)


def main() -> int:
    """Run unmutated control and all 14 single-line mutations in a temporary directory."""
    cc = pick_compiler()
    ensure_shared_lib()
    if not VECTORS_PATH.is_file():
        print(f"fatal: missing fixture {VECTORS_PATH}", file=sys.stderr)
        return 2

    header_src = HEADER_PATH.read_text(encoding="utf-8")
    c_src = SOURCE_PATH.read_text(encoding="utf-8")

    with tempfile.TemporaryDirectory(prefix="stoch-c-mutation-") as tmp:
        workdir = Path(tmp)
        tmp_header = workdir / "stoch_abi.h"
        tmp_source = workdir / "run.c"

        tmp_header.write_text(header_src, encoding="utf-8")
        tmp_source.write_text(c_src, encoding="utf-8")
        ctrl_phase, ctrl_rc = compile_and_run(cc, workdir, "control_run")
        if ctrl_phase != "runtime-pass" or ctrl_rc != 0:
            print(f"control FAILED ({ctrl_phase}, rc={ctrl_rc})", file=sys.stderr)
            return 1

        caught_count = 0
        for m in MUTATIONS:
            base_text = header_src if m.target == "stoch_abi.h" else c_src
            hits = base_text.count(m.old_line)
            if hits != 1:
                print(f"{m.point}  NOT CAUGHT (pattern occurs {hits} times in {m.target})")
                continue

            mutated_text = base_text.replace(m.old_line, m.new_line, 1)
            if m.target == "stoch_abi.h":
                tmp_header.write_text(mutated_text, encoding="utf-8")
                tmp_source.write_text(c_src, encoding="utf-8")
            else:
                tmp_header.write_text(header_src, encoding="utf-8")
                tmp_source.write_text(mutated_text, encoding="utf-8")

            phase, rc = compile_and_run(cc, workdir, f"mutant_{m.point}")
            if phase != "runtime-pass" and rc != 0:
                caught_count += 1
                print(f"{m.point}  caught ({phase}, rc={rc})")
            else:
                print(f"{m.point}  NOT CAUGHT ({phase}, rc={rc})")
            print(f"     violation: {m.why}")

    total = len(MUTATIONS)
    print(f"\n{caught_count} of {total} points are caught by C11 consumer ({Path(cc).name})")
    return 0 if caught_count == total else 1


if __name__ == "__main__":
    raise SystemExit(main())
