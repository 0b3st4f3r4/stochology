# TypeScript WASM ABI Adapter (`adapters/ts`)

## Overview

Zero-dependency TypeScript duplex adapter and mutation harness rehearsing the `crates/stoch-abi` WebAssembly boundary (archived design document §8.2). `adapter.ts` reads `../../crates/stoch-abi/abi.toml` on import, compiles and instantiates caller-supplied `Uint8Array` bytes via `open(bytes, expectedVersion?)` (it does not embed or read `stoch_abi.wasm`), validates the zero-import / six-export ABI handshake, places the caller arena at the top of linear memory above the instantiation image floor (re-deriving the base on every call and refreshing `DataView` across `memory.grow`), keeps every 64-bit integer as `bigint` outside one explicit safe-number boundary, derives `ActionSet` locally (D13), and decodes `step`, `accept`, `diagnose`, and `vectors_hash` outputs into typed records. `mutation.mjs` verifies that each of the 14 divergence-point tests (`D1`–`D14`) passes on the unmutated adapter and fails when its corresponding single-line violation is injected.

## Interface

- `ABI_VERSION`, `STATE_REC_BYTES`, `REGIME_OUT_BYTES`, `VERDICT_OUT_BYTES`, `STEP_TRIPLE_BYTES`, `DIAGNOSIS_OUT_BYTES`, `ARENA_STEP_BYTES`, `ARENA_HEADER_BYTES`, `MAX_STEPS` — exported ABI layout and version constants loaded from `../../crates/stoch-abi/abi.toml` (`[adapter.ts:ABI_VERSION]`, `[adapter.ts:ARENA_HEADER_BYTES]`, `[adapter.ts:MAX_STEPS]`).
- `AbiCode`, `AbiError` — exported union of named adapter error codes (`E_ABI_VERSION`, `E_IMPORTS_PRESENT`, `E_MISSING_EXPORT`, `E_ARENA_BASE`, `E_ARENA_OVERFLOW`, `E_BIGINT_REQUIRED`, `E_BIGINT_PRECISION`, `E_UNKNOWN_TAG`, `E_UNKNOWN_PAYLOAD`, `E_CORE`) and `Error` subclass carrying `abiCode` and nullable `coreCode` (`[adapter.ts:AbiCode]`, `[adapter.ts:AbiError]`).
- `StateRecord`, `StepTriple`, `Regime`, `Verdict`, `DiagnosisOut`, `VerdictOutWire`, `Core` — exported TypeScript interfaces for wire inputs, decoded outputs, and live WASM module handle (`[adapter.ts:StateRecord]`, `[adapter.ts:StepTriple]`, `[adapter.ts:Regime]`, `[adapter.ts:Verdict]`, `[adapter.ts:DiagnosisOut]`, `[adapter.ts:VerdictOutWire]`, `[adapter.ts:Core]`).
- `open(bytes, expectedVersion?)` — instantiates a zero-import WASM module, verifies `abi_version()`, and returns a `Core` instance exposing `version`, `dataEnd`, `base`, `digest()`, `digestHex()`, `step()`, `accept()`, `diagnose()`, `reserve()`, `memoryBytes()`, `exportNames()`, and `close()` (`[adapter.ts:open]`, `[adapter.ts:Core]`).
- `toSafeNumber(value)` — converts `bigint` to `number` within JS safe-integer bounds (`[adapter.ts:toSafeNumber]`).
- `readDataEnd(bytes)`, `assertBase(base, floor)`, `arenaBytes(steps)`, `arenaBase(memoryBytes, steps)` — WASM data-segment parser and top-of-memory arena sizing/alignment helpers (`[adapter.ts:readDataEnd]`, `[adapter.ts:assertBase]`, `[adapter.ts:arenaBytes]`, `[adapter.ts:arenaBase]`).
- `actionSet(tag)`, `decodeRegime(tag, payload0, payload1)`, `decodeVerdict(tag, out)` — locally derived `ActionSet` lookup and checked output decoders (`[adapter.ts:actionSet]`, `[adapter.ts:decodeRegime]`, `[adapter.ts:decodeVerdict]`).
- `MUTATIONS` — standalone mutation runner script in `mutation.mjs` executing the 14 divergence-point checks (`D1`–`D14`) against temporary copies (`[mutation.mjs:MUTATIONS]`, `[mutation.mjs:run]`).

## Invariants

- Every key under `[abi]` in `abi.toml` must parse as an integer (`Number.isInteger`) (`[adapter.ts:loadAbiConfig]`).
- `toSafeNumber` permits conversion only in `[-9007199254740991n, 9007199254740991n]`, throwing `AbiError("E_BIGINT_PRECISION")` outside range (`[adapter.ts:toSafeNumber]`); `i64` rejects non-`bigint` values with `AbiError("E_BIGINT_REQUIRED")` (`[adapter.ts:i64]`).
- `readDataEnd` requires active data segments (`flag === 0`) to have an `i32.const` (`0x41`) offset, rejects memory-indexed segments (`flag === 2`) with `AbiError("E_ARENA_BASE")`, and rounds up to 8-byte alignment (`[adapter.ts:readDataEnd]`).
- `assertBase` enforces `base >= floor` and `base % 8 === 0` (`E_ARENA_BASE`) (`[adapter.ts:assertBase]`).
- `arenaBytes` requires integer `steps` in `0..=MAX_STEPS`, and `arenaBase` requires computed 8-byte-aligned top-of-memory `base > 0` (`E_ARENA_OVERFLOW`) (`[adapter.ts:arenaBytes]`, `[adapter.ts:arenaBase]`).
- `actionSet` requires integer tag in `0..=5` (`E_UNKNOWN_TAG`) and maps `5 -> 2`, `2|3|4 -> 1`, `0|1 -> 0` (`[adapter.ts:actionSet]`).
- `decodeRegime` requires integer tag in `0..=5` (`E_UNKNOWN_TAG`) and enforces payload bounds: tag `2` requires `0..=1`, tag `3` requires `1..=7`, tag `4` requires `0..=4` (`E_UNKNOWN_PAYLOAD`) (`[adapter.ts:decodeRegime]`).
- `decodeVerdict` requires integer tag in `0..=3` (`E_UNKNOWN_TAG`); tag `3` requires `out.reason` in `1..=5` while tags `0..=2` require `out.reason === 0` (`E_UNKNOWN_PAYLOAD`) (`[adapter.ts:decodeVerdict]`).
- `open` rejects modules with any imports (`E_IMPORTS_PRESENT`), requires all six exports in `REQUIRED_EXPORTS` (`E_MISSING_EXPORT`), requires `abi_version()` to return a `bigint` equal to `expectedVersion` (`E_ABI_VERSION`), requires `state.guard.length === 7` (`E_CORE`), enforces `triples.length <= MAX_STEPS` in `diagnose()` (`E_ARENA_OVERFLOW`), refreshes `DataView` whenever `live.memory.buffer` detaches after `memory.grow`, and throws `AbiError("E_CORE")` on negative `step`/`accept` tags or non-zero `vectors_hash`/`diagnose` status (`[adapter.ts:open]`).
- In `mutation.mjs`, each `MUTATIONS` entry's `from` snippet must appear exactly once in `adapter.ts`, pass its control test run (`status === 0`, `fail === 0`, `pass >= 1`), and fail its mutated test run (`status !== 0`) to exit `0` (`[mutation.mjs:MUTATIONS]`).

## Side Effects

- `loadAbiConfig` synchronously reads `../../crates/stoch-abi/abi.toml` from disk on module import (`[adapter.ts:loadAbiConfig]`).
- `open` compiles and instantiates the WebAssembly module against `{}`, grows linear memory via `live.memory.grow`, writes little-endian fields via `DataView`, and invokes `abi_version`, `vectors_hash`, `step`, `accept`, and `diagnose` exports (`[adapter.ts:open]`).
- `mutation.mjs` reads `adapter.ts` and `adapter.test.ts` (`[mutation.mjs:readFile]`), writes temporary `adapter.mutant.ts` and `adapter.mutant.test.ts` files (`[mutation.mjs:writeFile]`), spawns synchronous `node --test --test-name-pattern` subprocesses (`[mutation.mjs:run]`), removes temporary mutant files in a `finally` block (`[mutation.mjs:rm]`), logs verdicts to stdout, and calls `process.exit(0 | 1)` (`[mutation.mjs:console.log]`).

## Verification

- Run: `node --test adapters/ts/adapter.test.ts && node adapters/ts/mutation.mjs`
