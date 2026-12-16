# Review Report — Commit ea501a24d923a723bf23720d26e3c0087b07568e

- **Target:** Commit ea501a24d923a723bf23720d26e3c0087b07568e
- **Target File(s):** theme/modules/wasm-lab.js, theme/modules/EGM.md, adapters/ts/web_security.test.mjs
- **Specialist:** logic-systems
- **Leontief Verdict:** CLEAN

## Audited Central Thesis

Commit `ea501a24d923a723bf23720d26e3c0087b07568e` upgrades the browser WASM Lab (`theme/modules/wasm-lab.js`) and its contract documentation (`theme/modules/EGM.md`) and test suite (`adapters/ts/web_security.test.mjs`) to ABI v2 (`abi_version = 2`), adding the T7 `basin_unverified` flag at `StateRec` bytes `212..215`, enforcing strict signed `i64`/`i32` bounds and dense `triples` validation (`<= 1024`) before arena growth, and calibrating `PRESETS.interior` (`tts: 11 > ttrEff: 10`) against `stoch_core::step` precedence.

## Findings

No verified defects within this specialist's scope.

## Verification

- **Wire & Arena Parity (`crates/stoch-abi/abi.toml:4-15`, `crates/stoch-abi/src/codec.rs:175-396`, `theme/modules/wasm-lab.js:20-160`):** Verified byte-exact alignment across `StateRec` (256 B, `212..215` `basin_unverified`, `216..255` zero-filled `reserved1` via five 8-byte zero stores at `theme/modules/wasm-lab.js:108`), `RegimeOut` (64 B at `+256`), `VerdictOut` (64 B at `+320`), `DiagnosisOut` (56 B at `+384`), 32 B fixture digest (`+440`), `StepTriple` (40 B at `stride + j * 40`), 472 B arena header (`256 + 64 + 64 + 56 + 32`), 320 B per-step stride (`256 + 64`), `MAX_STEPS = 1024`, and `abi_version() === 2n` (`theme/modules/wasm-lab.js:76`).
- **Bounds, Flags & UI Preset (`theme/modules/wasm-lab.js:12,33-58,136-142,257`, `crates/stoch-core/src/step.rs:204-230`, `adapters/ts/web_security.test.mjs:2197-2383`):** Verified `toI64` enforces `[-(1n << 63n), (1n << 63n) - 1n]` (`bigint`) and `Number.isSafeInteger` (`number`), `toI32` enforces `[-2147483648, 2147483647]` without primitive coercion, `toFlagI32` defaults optional `clocksMissing`/`basinUnverified` to `0` while passing out-of-range integers to Rust `flag()` (`E_CALLER_CONTRACT = -14`), `diagnose` rejects non-arrays, sparse arrays (`!(i in triples)`), non-objects, and `length > 1024` before `ensure(...)`, and `PRESETS.interior` (`tts: 11 > ttrEff: 10`) yields `Interior` + `ReversibleFractionalProbe` with T7 toggle coverage in `openWasmLab`.
- **Executed Read-Only Commands:**
  - `node --test adapters/ts/adapter.test.ts adapters/ts/web_security.test.mjs` — exit `0` (`53/53` passed, including `wasm-lab.js enforces ABI v2, basin_unverified (T7), i32 bounds, and diagnose MAX_STEPS` at `adapters/ts/web_security.test.mjs:2197`).
  - `cargo test --workspace && cargo test --manifest-path crates/host-workspace/Cargo.toml` — exit `0` (`stoch-abi` unit/module/overlap/port tests, `stoch-core` 66 unit + conformance tests, `stoch-custody`, `stoch-host`, `stoch-membrane-daemon`, and `stoch-proptest` 28 property tests all passed).
  - EGM contract parity script (`.agents/scripts/`): exit `0` (`theme/modules/EGM.md:36`).
