# C11 ABI Parity Consumer (`consumers/c`)

## Overview

Zero-dependency C11 (`-std=c11 -Wall -Wextra -Werror`) reference consumer and 14-point mutation suite rehearsing the `crates/stoch-abi` native C ABI v1 shared-library boundary (`target/release/libstoch_abi.so`) via POSIX `dlopen`. `stoch_abi.h` pins all five wire struct sizes, alignments, and field offsets at compile time against `crates/stoch-abi/abi.toml`, defines `AxisMask` and `binding_set_within` helpers, and enforces opaque `const stoch_diagnosis_view_t *` ex-post separation. `run.c` verifies `abi_version() == 1`, FIPS 180-4 SHA-256 parity between `vectors_hash` and `crates/stoch-core/vectors.kv`, canonical output parity across all 60 fixture rows (`58` expressible, `2` declared inexpressible `{a10, a11}`, `0` diverging), `AxisMask` / `binding_set_within` parity, `E_CALLER_CONTRACT (-14)` refusal on null/misaligned pointers, and divergence-point invariants `D1`–`D14`. `mutation.py` injects 14 single-line mutations into temporary copies and verifies all `14/14` are caught. This package is a parity witness rather than a host application or proof of domain coverage.

## Interface

- `stoch_abi.h` — ABI v1 wire types (`[stoch_abi.h:stoch_state_rec_t]`, `[stoch_abi.h:stoch_regime_out_t]`, `[stoch_abi.h:stoch_verdict_out_t]`, `[stoch_abi.h:stoch_step_triple_t]`, `[stoch_abi.h:stoch_diagnosis_out_t]`) with `_Static_assert` layout pins, regime/verdict/action decoders (`[stoch_abi.h:stoch_decode_regime]`, `[stoch_abi.h:stoch_decode_verdict]`, `[stoch_abi.h:stoch_action_set]`), `AxisMask` / `binding_set_within` helpers (`[stoch_abi.h:stoch_axis_mask_t]`, `[stoch_abi.h:stoch_out_binding_set_within]`), and opaque ex-post view API (`[stoch_abi.h:stoch_diagnosis_view_t]`, `[stoch_abi.h:stoch_binding_set_within]`).
- `run.c` — standalone CLI consumer (`--so <path>`, `--vectors <path>`) implementing `dlopen` symbol loading (`[run.c:load_abi]`), low-31-bit `mmap` arena placement (`[run.c:arena_init]`, `[run.c:arena_ptr_i32]`), built-in SHA-256 (`[run.c:sha256_bytes]`), `vectors.kv` parser and canonical evaluator (`[run.c:parse_vectors]`, `[run.c:state_from_row]`, `[run.c:inexpressible_reason]`, `[run.c:format_expected_line]`, `[run.c:format_observed_line]`), and self-test suites (`[run.c:verify_axis_mask_and_binding]`, `[run.c:verify_caller_contract_and_d1_d14]`, `[run.c:main]`) with isolated ex-post view storage (`[run.c:stoch_diagnosis_view_observe]`).
- `Makefile` — builds `../../target/consumers-c/run` (and builds `../../target/release/libstoch_abi.so` offline via Cargo if missing) and runs parity (`[Makefile:test]`).
- `mutation.py` — standalone Python 3.12 mutation runner executing 14 single-line `D1`–`D14` mutations (`[mutation.py:MUTATIONS]`, `[mutation.py:compile_and_run]`, `[mutation.py:main]`).

## Invariants

- Every wire struct size (`256`, `64`, `64`, `40`, `56`), 8-byte alignment, field offset, `STOCH_ARENA_STEP_BYTES` (`320`), and `STOCH_ARENA_HEADER_BYTES` (`472`) is enforced at compile time via `_Static_assert` (`[stoch_abi.h:stoch_state_rec_t]`).
- `stoch_diagnosis_view_t` is an incomplete type in `stoch_abi.h`; consumer code above the isolated provider holds only `const stoch_diagnosis_view_t *` with no field mutation or conversion back into `stoch_state_rec_t` (`[stoch_abi.h:stoch_diagnosis_view_t]`, `[run.c:stoch_diagnosis_view_observe]`).
- `arena_init` maps the caller arena in the positive 31-bit address range `(0, 0x7fffffff]` (`MAP_32BIT` with low-hint fallback) and `arena_ptr_i32` verifies bounds before narrowing to `int32_t` (`[run.c:arena_init]`, `[run.c:arena_ptr_i32]`).
- `load_abi` resolves all 5 closed exports (`abi_version`, `vectors_hash`, `step`, `accept`, `diagnose`) via `dlsym` and requires `abi_version() == 1` (`[run.c:load_abi]`).
- `vectors_hash` digest bytes must equal the SHA-256 digest of `crates/stoch-core/vectors.kv`, the inexpressible row set must equal `{a10, a11}`, and all 58 expressible rows must match canonical expectations with `0` diverging (`[run.c:inexpressible_reason]`, `[run.c:main]`).
- Null and misaligned pointers and out-of-range lengths (`-1`, `STOCH_MAX_STEPS + 1`) must return `STOCH_E_CALLER_CONTRACT (-14)` with `0xA5`-filled output buffers left untouched (`[run.c:verify_caller_contract_and_d1_d14]`).
- `stoch_out_binding_set_within` rejects `fwer_band < 0` or `fwer_band > STOCH_MAX_ABS` with `STOCH_E_SCALE_OVERFLOW (-5)`, returns an empty mask on `binding_axis == 0` or `ruin_step == 0`, and never marks `VITAL` when `absorbed != 0` (`[stoch_abi.h:stoch_out_binding_set_within]`, `[run.c:verify_axis_mask_and_binding]`).
- Each `MUTATIONS` entry (`D1`–`D14`) in `mutation.py` must appear exactly once in its target file, pass the unmutated control build/run, and fail compilation or execution when injected (`[mutation.py:MUTATIONS]`, `[mutation.py:main]`).

## Side Effects

- `Makefile` creates `../../target/consumers-c/` and compiles `run.c` into `../../target/consumers-c/run` (never inside `consumers/c/`); if `../../target/release/libstoch_abi.so` is absent, invokes `cargo build --release --offline -p stoch-abi` (`[Makefile:test]`).
- `run.c` loads `libstoch_abi.so` via `dlopen`, maps and unmaps an anonymous `mmap` arena, reads `crates/stoch-core/vectors.kv` into heap memory, and prints parity status to stdout/stderr (`[run.c:main]`).
- `mutation.py` copies `stoch_abi.h` and `run.c` into `tempfile.TemporaryDirectory`, compiles and runs control and 14 mutant binaries inside that temporary directory (automatically cleaned up on exit), and exits `0` iff all `14/14` are caught (`[mutation.py:compile_and_run]`, `[mutation.py:main]`).

## Verification

- Run: `make -C consumers/c test && python3 consumers/c/mutation.py && ruff check consumers/c/mutation.py`
