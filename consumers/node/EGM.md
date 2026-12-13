# Node ABI Parity Consumer (`consumers/node`)

## Overview

Standalone Node.js (V8) test-double consumer that rehearses the `crates/stoch-abi` WebAssembly boundary through `adapters/ts/adapter.ts`. It decodes `crates/stoch-core/vectors.kv` according to `crates/stoch-vectors/fixture.toml`, verifies the module's embedded fixture SHA-256 digest, drives `step`, `accept`, `diagnose`, and `seal` calls across the boundary, and compares canonical output strings against each row's declaration. This package is a parity witness rather than a host application or proof of domain coverage.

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

- CLI flags `--vectors` and `--wasm` require a following non-empty argument not starting with `--` (`[run.mjs:flagValue]`).
- Scalar settings in `crates/stoch-vectors/fixture.toml` must parse as integers, and all 36 named schema columns must exist (`[run.mjs:loadFixtureToml]`, `[run.mjs:col]`).
- Every non-blank, non-comment (`#`) line in `vectors.kv` must consist of space-separated `key=value` tokens with known keys, integer non-id values, and a non-empty `id`; omitted columns default to `ABSENT_MARKER` (`[run.mjs:parse]`).
- For `FN.accept` rows, each axis (`epistemic`, `vital`, `governance`) is expressible on the 7-slot guard wire only when `count <= 1`, `count === 1` has `margin >= 0`, and `count === 0` has `margin < 0` (`[run.mjs:inexpressible]`).
- The SHA-256 hex digest of `vectorsPath` must equal `core.digestHex()` from the WASM module opened with `ABI_VERSION` (`[run.mjs:core.digestHex]`).
- Only `AbiError` instances with `abiCode === "E_CORE"` map to `${name} err=${error.coreCode}`; all other errors are rethrown (`[run.mjs:observedLine]`).
- The set of skipped inexpressible row IDs must match `DECLARED_SKIPS = Set(["a10", "a11"])` exactly (`[run.mjs:DECLARED_SKIPS]`).
- Every expressible row's `observedLine(core, row)` must strictly equal `expectedLine(row)` (`[run.mjs:diverged]`).

## Side Effects

- Synchronously reads `crates/stoch-vectors/fixture.toml` at module evaluation (`[run.mjs:loadFixtureToml]`).
- Reads `process.argv` and terminates with `process.exit(2)` on invalid CLI flag usage (`[run.mjs:flagValue]`).
- When `wasmPath` does not exist on disk: creates `$HOME/.cache/rs-tmp` recursively if `TMPDIR` is unset, spawns `cargo build --offline --release -p stoch-abi --target wasm32-unknown-unknown` with inherited stdio, and exits `2` on build failure (`[run.mjs:loadWasm]`).
- Synchronously reads `wasmPath` and instantiates the WebAssembly module via `open(bytes, ABI_VERSION)` (`[run.mjs:open]`).
- Synchronously reads `vectorsPath` once into a buffer (computing its SHA-256 digest and decoding UTF-8 rows) (`[run.mjs:parse]`).
- Writes progress headers, per-row `SKIP` or outcome summaries, and final parity results to stdout via `console.log` (`[run.mjs:console.log]`).
- Writes diagnostics to stderr via `console.error` and exits with `process.exit(1)` on digest mismatch, `DECLARED_SKIPS` drift, or any `MISMATCH` (`[run.mjs:console.error]`, `[run.mjs:process.exit]`).

## Verification

- Run: `node consumers/node/run.mjs`
