# Node ABI Parity Consumer (`consumers/node`)

## Overview

Standalone Node.js (V8) test-double consumer that rehearses the `crates/stoch-abi` WebAssembly boundary (ABI revision `3`) through `adapters/ts/adapter.ts`. It decodes `crates/stoch-core/vectors.kv` according to `crates/stoch-vectors/fixture.toml`, verifies the module's embedded fixture SHA-256 digest, drives `step`, `accept`, `diagnose`, `seal`, `accept_sentence`, and `step_bilateral` calls across the boundary, checks ABI v3 initiative posture gating (`MetisIsolation`, `CredibleCommitment`, and invalid tag refusal), and compares canonical output strings against each row's declaration. This package is a parity witness rather than a host application or proof of domain coverage.

## Interface

- No ES module exports; standalone executable script (`[run.mjs:loadWasm]`).
- CLI flag `--vectors <path>` (defaults to `crates/stoch-core/vectors.kv`) (`[run.mjs:--vectors]`).
- CLI flag `--wasm <path>` (defaults to `target/wasm32-unknown-unknown/release/stoch_abi.wasm`) (`[run.mjs:--wasm]`).
- `flagValue(flag)` — parses `--vectors` and `--wasm` CLI path arguments (`[run.mjs:flagValue]`).
- `loadWasm()` — loads the compiled `stoch_abi.wasm` bytes, building via Cargo if absent (`[run.mjs:loadWasm]`).
- `loadFixtureToml()` / `col(name)` — parses `crates/stoch-vectors/fixture.toml` schema columns, function IDs, absent marker, and defaults (`[run.mjs:loadFixtureToml]`, `[run.mjs:col]`).
- `parse(text)` — parses `vectors.kv` lines into `{ id, values }` records (`[run.mjs:parse]`).
- `expectedLine(row)` — formats a row's canonical expected output string matching the Rust harness (`[run.mjs:expectedLine]`).
- `stateOf(row)` — builds a `StateRecord` payload for the adapter from a parsed fixture row (`[run.mjs:stateOf]`).
- `inexpressible(row)` — checks whether an `accept` row's axis counts/margins can be expressed on the 7-slot guard array (`[run.mjs:inexpressible]`).
- `observedLine(core, row)` — executes `core.step`, `core.accept`, or `core.diagnose` and formats the canonical observed output string (`[run.mjs:observedLine]`).
- `at(row, column)`, `flag(row, column)`, `score(value)`, `dash(value)` — row accessor and formatting helpers (`[run.mjs:at]`, `[run.mjs:flag]`, `[run.mjs:score]`, `[run.mjs:dash]`).

## Invariants

- CLI flags `--vectors` and `--wasm` require a following non-empty argument not starting with `--`, exiting with status `2` otherwise (`[run.mjs:flagValue]`).
- When `--wasm` is explicitly supplied, `wasmPath` must already exist on disk (no Cargo fallback build); when Cargo fallback builds, both `built.status === 0` and `existsSync(wasmPath)` must hold (`[run.mjs:loadWasm]`).
- Scalar (non-array) settings in `crates/stoch-vectors/fixture.toml` must parse as integers (`/^-?\d+$/` `BigInt`), and all 37 named schema columns in `C` (`id` plus 36 integer columns) must exist (`[run.mjs:loadFixtureToml]`, `[run.mjs:col]`, `[run.mjs:C]`).
- Every non-blank, non-comment (`#`) line in `vectors.kv` must consist of space-separated `key=value` tokens with known keys in `COLUMN_OF`, integer values (`/^-?\d+$/`) for non-`id` columns, and a non-empty `id`; omitted columns default to `ABSENT_MARKER` (`[run.mjs:parse]`).
- `stateOf` constructs a 7-element `guard` array (`-1n` with indices `0`, `3`, `5` populated when axis count `>= 1n` for `FN.accept`; `500_000n` across all 7 slots for `FN.seal`; `mEpi > 0n ? mEpi : 0n` otherwise), sets `missingSlot` only when `instrument === 1`, and clamps `r >= 0n` for `FN.accept` and `FN.step` (`[run.mjs:stateOf]`).
- For `FN.accept` rows, each axis (`epistemic`, `vital`, `governance`) is expressible on the 7-slot guard wire only when `count <= 1n`, `count === 1n` has `margin >= 0n`, and `count === 0n` has `margin < 0n` (`[run.mjs:inexpressible]`).
- The SHA-256 hex digest of `vectorsPath` must equal `core.digestHex()` from the WASM module opened with `ABI_VERSION` (`[run.mjs:digest]`, `[run.mjs:core]`).
- Only `AbiError` instances with `abiCode === "E_CORE"` and `coreCode !== null` map to `${name} err=${error.coreCode}`; all other errors are rethrown, and `FN.seal` delegates to `core.step(stateOf(row))` returning `"seal sealed"` on success (`[run.mjs:observedLine]`).
- The set of skipped inexpressible row IDs must match `DECLARED_SKIPS = Set(["a10", "a11"])` exactly (`[run.mjs:DECLARED_SKIPS]`).
- Every expressible row's `observedLine(core, row)` must strictly equal `expectedLine(row)` (`[run.mjs:diverged]`).
- After vector parity, `run.mjs` asserts `acceptSentence` empty-skeleton (`tag=3, reason=1`) and Pass 1 preemption (`tag=3, reason=2`), initiative posture gating (`MetisIsolation` breached -> `T3`, `CredibleCommitment` unbonded -> `T7`, `initiative=5` -> `E_CORE -14`), and `stepBilateral` parity (tempo advantage, basin breach, chattering, and `tauLoopA=0` refusal `E_CORE -3`) (`[run.mjs:tempoOut]`, `[run.mjs:breachOut]`, `[run.mjs:chatOut]`).

## Side Effects

- Synchronously reads `crates/stoch-vectors/fixture.toml` at module evaluation (`[run.mjs:loadFixtureToml]`).
- Reads `process.argv` and terminates with `process.exit(2)` on invalid CLI flag usage (`[run.mjs:flagValue]`).
- When `wasmPath` does not exist on disk and `--wasm` was not set: creates `$HOME/.cache/rs-tmp` recursively if `TMPDIR` is unset, spawns `cargo build --offline --release -p stoch-abi --target wasm32-unknown-unknown` with inherited stdio, and exits `2` on build failure (`[run.mjs:loadWasm]`).
- Synchronously reads `wasmPath` and instantiates the WebAssembly module via `open(bytes, ABI_VERSION)` (`[run.mjs:open]`).
- Synchronously reads `vectorsPath` once into a buffer (computing its SHA-256 digest and decoding UTF-8 rows) (`[run.mjs:parse]`, `[run.mjs:vectorsRaw]`).
- Writes progress headers, per-row `SKIP` or outcome summaries, and final parity results to stdout via `console.log` (`[run.mjs:rows]`).
- Writes diagnostics to stderr via `console.error` and exits with `process.exit(1)` on digest mismatch, `DECLARED_SKIPS` drift, or any `MISMATCH` (`[run.mjs:digest]`, `[run.mjs:DECLARED_SKIPS]`, `[run.mjs:diverged]`).

## Verification

- Run: `cargo build --release --offline --locked -p stoch-abi --target wasm32-unknown-unknown && node consumers/node/run.mjs`
