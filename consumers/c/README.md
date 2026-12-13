# Consumer C — C11 ABI v1 Reference Consumer (a test double)

**This consumer is a test double built to rehearse the ABI v1 native shared-library boundary (`target/release/libstoch_abi.so`); the trigger of PLAN §4.2 remains unmet.**

It is a zero-dependency C11 parity witness (`gcc` or `clang` with `-std=c11 -Wall -Wextra -Werror`) that loads `target/release/libstoch_abi.so` via POSIX `dlopen`, pins all ABI v1 wire record sizes and offsets at compile time with `_Static_assert`, and verifies exact behavior against `crates/stoch-core/vectors.kv`.

## Usage

```sh
make -C consumers/c test
CC=clang make -C consumers/c test
python3 consumers/c/mutation.py
```

All compiled outputs are placed under `target/consumers-c/`; no binaries are emitted inside `consumers/c/`.

## What It Verifies

1. **Compile-time ABI layout pins (`stoch_abi.h`):** `_Static_assert` verifies `sizeof` (`256`, `64`, `64`, `40`, `56`), `_Alignof` (`8`), and every field `offsetof` against `crates/stoch-abi/abi.toml`, plus stride (`320`) and header (`472`) invariants.
2. **Ex-post separation & `AxisMask`:** `stoch_diagnosis_view_t` is exposed as an opaque incomplete type in `stoch_abi.h` (`const stoch_diagnosis_view_t *`), with read-only accessors and `stoch_binding_set_within` parity against `stoch_core::AxisMask`.
3. **Closed 5-symbol handshake & SHA-256 parity (`run.c`):** resolves `abi_version`, `vectors_hash`, `step`, `accept`, and `diagnose` via `dlopen`/`dlsym`, checks `abi_version() == 1`, and checks `vectors_hash` against a built-in FIPS 180-4 SHA-256 digest of `crates/stoch-core/vectors.kv`.
4. **Normative vector parity (`60` rows):** evaluates all `58` expressible rows (`0` diverging) and verifies the declared inexpressible set `{a10, a11}` (`2` rows, matching `consumers/node/run.mjs` L2/L3).
5. **Caller contract & `D1`–`D14` checks (`run.c` & `mutation.py`):** asserts `E_CALLER_CONTRACT (-14)` with untouched output sentinel bytes on null/misaligned pointers and out-of-range lengths, and proves all `14/14` single-line mutations (`D1`–`D14`) are caught in `tempfile.TemporaryDirectory`.
