# Python ABI v1 Reference Consumer (`consumers/python`)

## Overview

Zero-external-dependency Python 3.12+ reference consumer and 14-point divergence mutation harness rehearsing the native `crates/stoch-abi` C ABI (`target/release/libstoch_abi.so`). `adapter.py` parses `crates/stoch-abi/abi.toml` via `tomllib`, builds/loads `libstoch_abi.so` via `ctypes`, validates `abi_version() == 1` and `vectors_hash` SHA-256 digest parity, implements exact little-endian wire codecs (`StateRec` 256B, `RegimeOut` 64B, `VerdictOut` 64B, `StepTriple` 40B, `DiagnosisOut` 56B), derives `ActionSet`, `AxisMask`, and `binding_set_within`, and enforces strict ex-post separation (`DiagnosisView` frozen with zero conversion back to `StateRec`). `run.py` drives all 60 rows of `crates/stoch-core/vectors.kv` (`58` expressible, `2` declared inexpressible `a10`/`a11`, `0` diverging), `AxisMask` parity, and ex-post separation checks; `test_consumer.py` and `mutation.py` prove all 14 divergence points (`D1`–`D14`) pass unmutated and fail when individually mutated in temporary copies. This package is a parity witness rather than a host product.

## Interface

- `ABI_VERSION`, `E_CALLER_CONTRACT`, `STATE_REC_BYTES`, `REGIME_OUT_BYTES`, `VERDICT_OUT_BYTES`, `STEP_TRIPLE_BYTES`, `DIAGNOSIS_OUT_BYTES`, `DIGEST_BYTES`, `ARENA_STEP_BYTES`, `ARENA_HEADER_BYTES`, `MAX_STEPS`, `MAX_ABS`, `SAFE_INT_LIMIT`, `AXIS_MASK_EPI`, `AXIS_MASK_VITAL`, `AXIS_MASK_GOV`, `REQUIRED_EXPORTS` — ABI layout, handshake, scale, and bitmask constants (`[adapter.py:load_abi_config]`, `[adapter.py:SAFE_INT_LIMIT]`, `[adapter.py:REQUIRED_EXPORTS]`).
- `AbiError`, `AxisMask`, `StateRec`, `StepTriple`, `Regime`, `VerdictOutWire`, `Verdict`, `DiagnosisView`, `Core` — boundary exception, bitmask, frozen wire/domain dataclasses, and live cdylib handle (`[adapter.py:AbiError]`, `[adapter.py:AxisMask]`, `[adapter.py:StateRec]`, `[adapter.py:DiagnosisView]`, `[adapter.py:Core]`).
- `to_safe_number`, `check_i64`, `check_i32`, `action_set`, `binding_set_within` — strict integer boundary checks, local `ActionSet` lookup, and FWER near-tie axis-bitmask computation (`[adapter.py:to_safe_number]`, `[adapter.py:check_i64]`, `[adapter.py:action_set]`, `[adapter.py:binding_set_within]`).
- `encode_state_rec`, `decode_state_rec`, `decode_regime_out`, `decode_regime`, `decode_verdict_out`, `decode_verdict`, `encode_step_triple`, `decode_step_triple`, `decode_diagnosis_out` — exact little-endian `struct.Struct` codecs and tag/payload validators (`[adapter.py:encode_state_rec]`, `[adapter.py:decode_regime]`, `[adapter.py:decode_verdict]`, `[adapter.py:decode_diagnosis_out]`).
- `Arena`, `arena_bytes`, `assert_base`, `ensure_cdylib_built`, `load_cdylib`, `open_core` — 31-bit `mmap` arena management, Cargo build fallback, symbol verification, and ABI handshake (`[adapter.py:Arena]`, `[adapter.py:ensure_cdylib_built]`, `[adapter.py:load_cdylib]`, `[adapter.py:open_core]`).
- `run_consumer`, `load_fixture_config`, `parse_vectors`, `state_of`, `inexpressible`, `expected_line`, `observed_line`, `verify_axis_mask_parity`, `verify_ex_post_separation` — CLI runner (`--vectors`, `--lib`) driving all 60 `vectors.kv` rows, `AxisMask` parity, and ex-post separation (`[run.py:run_consumer]`, `[run.py:verify_axis_mask_parity]`, `[run.py:verify_ex_post_separation]`).
- `TestDivergencePoints`, `TestCodecsParityAndSeparation` — `unittest` suite covering `D1`–`D14` and full codec/parity/separation invariants (`[test_consumer.py:TestDivergencePoints]`, `[test_consumer.py:TestCodecsParityAndSeparation]`).
- `MUTATIONS`, `run_mutations` — 14-point mutation runner executing control and single-mutation tests in `tempfile.TemporaryDirectory` (`[mutation.py:MUTATIONS]`, `[mutation.py:run_mutations]`).

## Invariants

- `[abi]` constants loaded from `crates/stoch-abi/abi.toml` must match `STATE_REC_STRUCT` (`256B`), `REGIME_OUT_STRUCT` (`64B`), `VERDICT_OUT_STRUCT` (`64B`), `STEP_TRIPLE_STRUCT` (`40B`), and `DIAGNOSIS_OUT_STRUCT` (`56B`) (`[adapter.py:load_abi_config]`).
- `is_strict_int` rejects `bool` and non-`int` values; `check_i32` / `check_i64` enforce exact signed integer bounds (`E_INT_REQUIRED`, `E_INT32_RANGE`, `E_INT64_RANGE`), and `to_safe_number` enforces `[-SAFE_INT_LIMIT, SAFE_INT_LIMIT]` (`E_SAFE_INT_PRECISION`) (`[adapter.py:is_strict_int]`, `[adapter.py:to_safe_number]`).
- `load_cdylib` requires all 5 `REQUIRED_EXPORTS` (`E_MISSING_EXPORT`), and `open_core` requires `abi_version() == expected_version` (`E_ABI_VERSION`) (`[adapter.py:load_cdylib]`, `[adapter.py:open_core]`).
- `Arena` maps RW pages strictly within `(0, 0x8000_0000)` at 8-byte alignment (`E_ARENA_BASE`) and enforces `0 <= steps <= MAX_STEPS` (`E_ARENA_OVERFLOW`), refreshing `self._view` whenever capacity grows (`[adapter.py:Arena]`, `[adapter.py:assert_base]`, `[adapter.py:arena_bytes]`).
- `DiagnosisView` is `@dataclass(frozen=True, slots=True)` with no conversion back to `StateRec`, and `Core.step`, `Core.accept`, and `encode_state_rec` explicitly reject `DiagnosisView` with `E_EX_POST_SEPARATION` (`[adapter.py:DiagnosisView]`, `[adapter.py:Core]`, `[adapter.py:encode_state_rec]`).
- `binding_set_within` validates `0 <= fwer_band <= MAX_ABS` (`E_CORE` `-5`), returns `AxisMask.NONE` when `binding_axis == 0` or `ruin_step == 0`, and excludes `Vital` (`2`) whenever `absorbed != 0` (`[adapter.py:binding_set_within]`).
- `run.py` requires `core.digest_hex()` to equal SHA-256 of `vectors.kv`, requires skipped IDs to match `DECLARED_SKIPS = {"a10", "a11"}`, and requires `0` diverging rows across the `58` expressible rows (`[run.py:DECLARED_SKIPS]`, `[run.py:run_consumer]`).
- `mutation.py` requires each of `D1`–`D14` to match exactly once in `adapter.py`, pass its control `unittest` run (`Ran 1 test`), and fail its mutated run inside `tempfile.TemporaryDirectory` (`[mutation.py:run_mutations]`).

## Side Effects

- `load_abi_config` reads `STOCH_ABI_PATH` or `crates/stoch-abi/abi.toml` on import (`[adapter.py:load_abi_config]`).
- `ensure_cdylib_built` builds `stoch-abi` via `cargo build --release --offline -p stoch-abi` when the default `target/release/libstoch_abi.so` is absent (`[adapter.py:ensure_cdylib_built]`).
- `Arena` allocates and unmaps anonymous 31-bit RW pages via `libc.mmap` and `libc.munmap` (`[adapter.py:Arena]`).
- `run.py` reads `crates/stoch-vectors/fixture.toml` and `vectors.kv`, writes per-row parity output to stdout, and returns exit status `1` on digest/skip-set/row divergence (`[run.py:run_consumer]`).
- `mutation.py` creates a `tempfile.TemporaryDirectory`, writes temporary `test_consumer.py` and mutated `adapter.py` copies, runs isolated `unittest` subprocesses, and removes the temporary directory on exit (`[mutation.py:run_mutations]`).

## Verification

- Run: `cargo build --release --offline -p stoch-abi && python3 consumers/python/run.py && python3 -m unittest consumers/python/test_consumer.py && python3 consumers/python/mutation.py && ruff check consumers/python/`
