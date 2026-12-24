"""14-point divergence mutation harness (`D1`-`D14`) for the Python ABI v3 consumer."""

from __future__ import annotations

from dataclasses import dataclass
import os
from pathlib import Path
import subprocess
import sys
import tempfile

_HERE = Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

from adapter import default_cdylib_path, find_repo_root


@dataclass(frozen=True, slots=True)
class Mutation:
    """Single targeted violation mapped to its `TestDivergencePoints` test method."""

    point: str
    test_method: str
    why: str
    old: str
    new: str


MUTATIONS: tuple[Mutation, ...] = (
    Mutation(
        point="D1",
        test_method="test_D01_i64_crosses_as_int_and_safe_number_refuses_2_pow_53",
        why="the safe-integer limit moves past 2^53, so a lost bit is accepted",
        old="SAFE_INT_LIMIT = 9007199254740991",
        new="SAFE_INT_LIMIT = 9007199254740994",
    ),
    Mutation(
        point="D2",
        test_method="test_D02_probe_fraction_comes_from_module_truncating",
        why="the probe fraction is adjusted on the Python side instead of crossing verbatim",
        old="            fraction=payload_0,",
        new="            fraction=payload_0 + 1,",
    ),
    Mutation(
        point="D3",
        test_method="test_D03_wire_records_are_little_endian",
        why="StateRec is encoded big-endian instead of little-endian",
        old='STATE_REC_STRUCT: Final[struct.Struct] = struct.Struct("<iiqqqqqqqqqiiiiiiqq7qqqiiiiiiiii28s")',
        new='STATE_REC_STRUCT: Final[struct.Struct] = struct.Struct(">iiqqqqqqqqqiiiiiiqq7qqqiiiiiiiii28s")',
    ),
    Mutation(
        point="D4",
        test_method="test_D04_minus_one_is_missing_not_zero",
        why="the Missing sentinel (-1) is coerced to zero on read",
        old="""        binding_mask=mask,
        absorbed=absorbed,
        s_epi=s_epi,
        s_vital=s_vital,""",
        new="""        binding_mask=mask,
        absorbed=absorbed,
        s_epi=s_epi,
        s_vital=0 if s_vital < 0 else s_vital,""",
    ),
    Mutation(
        point="D5",
        test_method="test_D05_regime_tag_outside_0_to_5_refused",
        why="the regime tag gate widens to 0..=6 so an unknown tag is accepted",
        old="    if not is_strict_int(tag) or tag < 0 or tag > 5:  # regime tag gate",
        new="    if not is_strict_int(tag) or tag < 0 or tag > 6:  # regime tag gate",
    ),
    Mutation(
        point="D6",
        test_method="test_D06_arena_grows_and_refreshes_view",
        why="arena ensure skips growth and buffer-view rebuild on reserve()",
        old="        if needed > self._alloc_size:",
        new="        if False:",
    ),
    Mutation(
        point="D7",
        test_method="test_D07_arena_base_alignment_and_floor_enforced",
        why="assert_base drops the floor check so an arena below floor is accepted",
        old="    if base < floor:",
        new="    if False:",
    ),
    Mutation(
        point="D8",
        test_method="test_D08_negative_return_raises_core_error",
        why="a negative return from step is not raised as E_CORE",
        old="        if tag < 0:  # step core refusal",
        new="        if tag < -100:  # step core refusal",
    ),
    Mutation(
        point="D9",
        test_method="test_D09_latency_and_corruption_preempt_quarantine",
        why="the instrument field is replaced so incomplete slots skip quarantine",
        old='        check_i32(state.instrument, "instrument"),',
        new='        check_i32(state.gov_floor, "instrument"),',
    ),
    Mutation(
        point="D10",
        test_method="test_D10_frontier_band_is_half_open",
        why="accept_threshold shifts by +1 so the upper band edge flips sides",
        old='        check_i64(state.accept_threshold, "accept_threshold"),',
        new='        check_i64(state.accept_threshold, "accept_threshold") + 1,',
    ),
    Mutation(
        point="D11",
        test_method="test_D11_required_exports_and_cdylib_surface",
        why="the adapter demands an export the cdylib does not expose",
        old="""REQUIRED_EXPORTS: Final[tuple[str, ...]] = (
    "abi_version",
    "vectors_hash",
    "step",
    "step_bilateral",
    "accept",
    "accept_sentence",
    "diagnose",
)""",
        new="""REQUIRED_EXPORTS: Final[tuple[str, ...]] = (
    "abi_version",
    "vectors_hash",
    "step",
    "step_bilateral",
    "accept",
    "accept_sentence",
    "diagnose",
    "diagnose_v2",
)""",
    ),
    Mutation(
        point="D12",
        test_method="test_D12_vectors_hash_matches_fixture_on_disk",
        why="vectors_hash writes one byte off so the digest diverges from disk",
        old="        status = self._lib.vectors_hash(digest_ptr)",
        new="        status = self._lib.vectors_hash(digest_ptr + 1)",
    ),
    Mutation(
        point="D13",
        test_method="test_D13_action_set_derived_locally",
        why="NoAction (tag 5) maps to InwardOnly instead of None",
        old="        return 2  # ActionSet::None",
        new="        return 1  # ActionSet::None",
    ),
    Mutation(
        point="D14",
        test_method="test_D14_unknown_payload_refused_never_defaulted",
        why="an unknown constraint payload is accepted instead of raising E_UNKNOWN_PAYLOAD",
        old="        if payload_1 < 0 or payload_1 > 1:",
        new="        if False:",
    ),
)


def _run_test(test_method: str, cwd: Path, env: dict[str, str]) -> subprocess.CompletedProcess[str]:
    target = f"test_consumer.TestDivergencePoints.{test_method}"
    return subprocess.run(
        [sys.executable, "-m", "unittest", target],
        cwd=cwd,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )


def run_mutations() -> int:
    """Execute control + 14-point mutation checks inside a temporary directory."""
    root = find_repo_root()
    adapter_src = (_HERE / "adapter.py").read_text(encoding="utf-8")
    tests_src = (_HERE / "test_consumer.py").read_text(encoding="utf-8")

    env = dict(os.environ)
    env["STOCH_REPO_ROOT"] = str(root)
    env.setdefault("STOCH_ABI_PATH", str(root / "crates" / "stoch-abi" / "abi.toml"))
    env.setdefault("STOCH_CDYLIB_PATH", str(default_cdylib_path(root)))
    env.setdefault("STOCH_FIXTURE_PATH", str(root / "crates" / "stoch-core" / "vectors.kv"))
    env["PYTHONDONTWRITEBYTECODE"] = "1"

    caught_count = 0
    with tempfile.TemporaryDirectory(prefix="stoch-py-mutation-") as tmp_name:
        tmp_dir = Path(tmp_name)
        tmp_adapter = tmp_dir / "adapter.py"
        tmp_tests = tmp_dir / "test_consumer.py"
        tmp_tests.write_text(tests_src, encoding="utf-8")

        for mut in MUTATIONS:
            hits = adapter_src.count(mut.old)
            if hits != 1:
                print(f"{mut.point}  NOT CAUGHT (mutation target appeared {hits} times)")
                print(f"     violation: {mut.why}")
                continue

            tmp_adapter.write_text(adapter_src.replace(mut.old, mut.new, 1), encoding="utf-8")
            control = _run_test(mut.test_method, _HERE, env)
            mutated = _run_test(mut.test_method, tmp_dir, env)
            control_out = f"{control.stdout}{control.stderr}"
            mutated_out = f"{mutated.stdout}{mutated.stderr}"
            caught = (
                control.returncode == 0
                and "Ran 1 test" in control_out
                and mutated.returncode != 0
                and "Ran 1 test" in mutated_out
                and "FAILED" in mutated_out
            )
            if caught:
                caught_count += 1
                print(f"{mut.point}  caught (control pass, mutant fail rc={mutated.returncode})")
            else:
                print(
                    f"{mut.point}  NOT CAUGHT (control rc={control.returncode}, mutant rc={mutated.returncode})"
                )
            print(f"     violation: {mut.why}")

    total = len(MUTATIONS)
    print(f"\n{caught_count} of {total} points are caught by their own test")
    return 0 if caught_count == total else 1


if __name__ == "__main__":
    raise SystemExit(run_mutations())
