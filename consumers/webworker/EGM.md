# WebWorker / `worker_threads` ABI v3 Consumer (`consumers/webworker`)

## Overview

Standalone, zero-dependency Node.js `worker_threads` reference consumer rehearsing the `crates/stoch-abi` WebAssembly ABI v3 boundary (`target/wasm32-unknown-unknown/release/stoch_abi.wasm`). `worker.mjs` instantiates `stoch_abi.wasm` strictly inside an isolated worker thread and communicates over structured-clone message passing without exposing linear memory. `run.mjs` drives all 60 rows of `crates/stoch-core/vectors.kv` (`58` expressible, `2` declared inexpressible, `0` diverging) plus `AxisMask`/`bindingSetWithin` parity, initiative posture guards and `stepBilateral` parity, and ex-post diagnostic-vs-control isolation assertions. `mutation.mjs` executes a 14-point divergence mutation harness (`D1`–`D14`) over temporary copies in `os.tmpdir()`.

## Interface

- `openWorker(wasmBytes, options)` (`[worker.mjs:openWorker]`) — spawns a `Worker` thread over `worker.mjs`, enforces `ABI_VERSION == 3n` and optional SHA-256 `expectedDigest` parity, and returns a frozen async client (`version`, `dataEnd`, `exportNames`, `actionSet`, `digest`, `digestHex`, `step`, `stepBilateral`, `accept`, `acceptSentence`, `diagnose`, `bindingSetWithin`, `reserve`, `info`, `close`).
- `ABI_VERSION`, `BILATERAL_COUPLING_BYTES`, `BILATERAL_OUT_BYTES`, `MAX_ABS`, `MAX_STEPS`, `AXIS_MASK_EPI`, `AXIS_MASK_VITAL`, `AXIS_MASK_GOV`, `AxisMask`, `AbiError` (`[worker.mjs:ABI_VERSION]`, `[worker.mjs:BILATERAL_COUPLING_BYTES]`, `[worker.mjs:BILATERAL_OUT_BYTES]`, `[worker.mjs:AxisMask]`, `[worker.mjs:AbiError]`).
- `toSafeNumber(value)`, `readDataEnd(bytes)`, `assertBase(base, floor)`, `arenaBytes(steps)`, `arenaBase(memoryBytes, steps)`, `actionSet(tag)`, `decodeRegime(tag, payload0, payload1)`, `decodeVerdict(tag, out)`, `bindingSetWithin(d, fwerBand)` (`[worker.mjs:toSafeNumber]`, `[worker.mjs:readDataEnd]`, `[worker.mjs:bindingSetWithin]`).
- `freezeDiagnosisView(raw)`, `isFrozenDiagnosis(value)` (`[worker.mjs:freezeDiagnosisView]`, `[worker.mjs:isFrozenDiagnosis]`).
- `run.mjs` CLI flags `--vectors <path>` and `--wasm <path>` (`[run.mjs:flagValue]`, `[run.mjs:loadWasm]`, `[run.mjs:loadFixtureToml]`, `[run.mjs:parse]`, `[run.mjs:expectedLine]`, `[run.mjs:stateOf]`, `[run.mjs:inexpressible]`, `[run.mjs:observedLine]`, `[run.mjs:verifyWorkerIsolation]`, `[run.mjs:verifyAxisMaskParity]`, `[run.mjs:verifyExPostIsolation]`, `[run.mjs:verifyInitiativeAndBilateral]`).
- `mutation.mjs` mutation runner over `MUTATIONS` `D1`–`D14` (`[mutation.mjs:MUTATIONS]`, `[mutation.mjs:TEST_HARNESS_SOURCE]`, `[mutation.mjs:runTest]`).

## Invariants

- **Strict worker isolation (`!isMainThread`)**: `WebAssembly.Module`, `WebAssembly.Instance`, `live.memory`, and `DataView` exist only inside `[worker.mjs:openInWorker]` under `!isMainThread`; `digest()` returns a copied 32-byte `Uint8Array` (`.slice()`), `info()` returns scalar/array metadata only, and `openWorker` exposes no `memory` or `buffer` property (`[worker.mjs:openInWorker]`, `[worker.mjs:openWorker]`, `[run.mjs:verifyWorkerIsolation]`).
- **ABI v3 handshake and SHA-256 parity**: `ABI_VERSION` loaded from `crates/stoch-abi/abi.toml` must equal `3n`; `openInWorker` rejects non-empty imports (`E_IMPORTS_PRESENT`), missing exports among the 8 required symbols (`memory`, `abi_version`, `vectors_hash`, `step`, `step_bilateral`, `accept`, `accept_sentence`, `diagnose`) (`E_MISSING_EXPORT`), `abi_version() !== expectedVersion` (`E_ABI_VERSION`), and fixture digest divergence (`E_DIGEST_MISMATCH`) (`[worker.mjs:loadAbiConfig]`, `[worker.mjs:openInWorker]`).
- **`AxisMask` / `bindingSetWithin` parity**: `diagnose` computes `bindingMask = bindingSetWithin(result, 0n)` inside the worker, and `worker.bindingSetWithin(diagnosis, fwerBand)` checks worker-vs-host bitmask equality across ties, FWER bands, delayed/step-0 absorption, `-1n` (`Missing`), and invalid band/axis error gates (`[worker.mjs:bindingSetWithin]`, `[worker.mjs:openWorker]`, `[run.mjs:verifyAxisMaskParity]`).
- **Strict ex-post diagnostic-vs-control separation**: `worker.diagnose` returns an `Object.freeze`d view marked with `EX_POST_BRAND` and `DIAGNOSIS_VIEWS`; both client (`step`/`stepBilateral`/`accept`/`acceptSentence`) and worker (`openInWorker`) invoke `assertControlInput` to reject frozen views, `structuredClone` copies, and object spreads carrying any `DIAGNOSTIC_ONLY_KEYS` (including `coupling` on `stepBilateral`) with `AbiError("E_EX_POST_CONTROL")` (`[worker.mjs:freezeDiagnosisView]`, `[worker.mjs:assertControlInput]`, `[run.mjs:verifyExPostIsolation]`).
- **Normative vector parity and `DECLARED_SKIPS`**: All 58 expressible rows of `crates/stoch-core/vectors.kv` must match `expectedLine(row)` identically across the worker boundary, and the skipped row set must equal `DECLARED_SKIPS = Set(["a10", "a11"])` (`[run.mjs:DECLARED_SKIPS]`, `[run.mjs:observedLine]`).
- **14-point mutation kill guarantee**: Every entry `D1`–`D14` in `MUTATIONS` must match exactly one site in `worker.mjs`, pass on unmutated control (`status === 0`, `fail === 0`, `pass >= 1`), and fail on the mutated temporary copy (`status !== 0`, `fail >= 1`) (`[mutation.mjs:MUTATIONS]`, `[mutation.mjs:runTest]`).

## Side Effects

- Synchronously reads `crates/stoch-abi/abi.toml` (or `STOCH_ABI_PATH`) at module load (`[worker.mjs:loadAbiConfig]`).
- `openWorker` spawns a Node `worker_threads` `Worker` and terminates it on `close()` or failed `init` handshake (`[worker.mjs:openWorker]`).
- `run.mjs` reads `crates/stoch-vectors/fixture.toml`, `vectorsPath`, and `wasmPath` (invoking `cargo build` only when default `wasmPath` is missing and `--wasm` was not supplied) and exits non-zero on any mismatch (`[run.mjs:loadWasm]`, `[run.mjs:loadFixtureToml]`).
- `mutation.mjs` creates a temporary directory under `os.tmpdir()`, writes temporary `worker.mjs` mutants and `harness.test.mjs`, spawns `node --test --test-reporter=tap` subprocesses, and removes the temporary directory in `finally` / signal handlers (`[mutation.mjs:cleanup]`, `[mutation.mjs:runTest]`).

## Verification

- Run: `node consumers/webworker/run.mjs && node consumers/webworker/mutation.mjs`
