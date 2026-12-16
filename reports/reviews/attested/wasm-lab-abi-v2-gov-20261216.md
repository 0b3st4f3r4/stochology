# Review Report — Commit ea501a24d923a723bf23720d26e3c0087b07568e

- **Target:** Commit ea501a24d923a723bf23720d26e3c0087b07568e
- **Target File(s):** theme/modules/wasm-lab.js, theme/modules/EGM.md, adapters/ts/web_security.test.mjs
- **Specialist:** redteam-gov
- **Leontief Verdict:** EDITORIAL-ONLY

## Audited Central Thesis

Commit `ea501a24d923a723bf23720d26e3c0087b07568e` upgrades the browser WASM Lab (`theme/modules/wasm-lab.js`) to ABI v2 with zero imports, fixes `PRESETS.interior` survival headroom (`tts: 11, ttrEff: 10`) so `Quarantine(T7)` via `basin_unverified` (`212..215`) is not masked by `AlgedonicHalt`, enforces dense `triples` pre-checks (`<= 1024`) and strict signed `i64`/`i32` bounds without primitive coercion, preserves `ContingencyTape::new(0)` and `DiagnosisOut` ex-post isolation, and keeps `theme/modules/EGM.md` and `adapters/ts/web_security.test.mjs` aligned.

## Findings

| ID | Severity | Tag | Location (`file:line` / `§`) | Defect & Concrete Repair Direction |
| :--- | :--- | :--- | :--- | :--- |
| `F1` | `Level 3` | `[Practical-Viability]` | `theme/modules/wasm-lab.js:325-328` | `evalState` returns `payload1: 7` on `Quarantine(T7)`, yet `runProbe()` renders only `res.site` (`VerdictOut.site`, showing `0`) and `res.payload0` (`0`), hiding `T7` in the modal DOM when `basin_unverified` is toggled. Surface `res.payload1` in the `Payload` or `step() regime` tile (e.g., `T` + `res.payload1` for `Quarantine`) so operators distinguish `T7` from `T5`/`T1` visually. |

## Verification

- **Commands Executed (read-only, all exit `0`):**
  - `git show ea501a24d923a723bf23720d26e3c0087b07568e` (exit `0`)
  - `node --test adapters/ts/adapter.test.ts adapters/ts/web_security.test.mjs` -> `53 passed`, `0 failed` (exit `0`)
  - Contract parity script in `.agents/scripts/` -> `PASS`, `44` `EGM.md`, `3057` `[file:symbol]` refs, `39` Lean files (exit `0`)
- **Contract Anchors Checked:**
  - **ABI v2 & zero imports:** `theme/modules/wasm-lab.js:75-76` matches `crates/stoch-abi/abi.toml:5` and `crates/stoch-abi/src/abi.rs:127-129`.
  - **Unmasked `Quarantine(T7)`:** `theme/modules/wasm-lab.js:12` (`tts: 11, ttrEff: 10`), `theme/modules/wasm-lab.js:257-266`, `crates/stoch-core/src/step.rs:160-208`, verified in `adapters/ts/web_security.test.mjs:2357-2383`.
  - **`basin_unverified` (`212..215`) & optional legacy flags:** `theme/modules/wasm-lab.js:54-58`, `theme/modules/wasm-lab.js:93-97`, `crates/stoch-abi/src/codec.rs:230-231`, `crates/stoch-abi/src/codec.rs:343`, `crates/stoch-abi/src/codec.rs:404-410`, `crates/stoch-abi/src/codec.rs:510`, `crates/stoch-abi/src/codec.rs:589`, tested (`1` -> `Quarantine(T7)`, `2` -> `E_CALLER_CONTRACT`, `undefined` -> `0`) at `adapters/ts/web_security.test.mjs:2313-2325`.
  - **Dense `triples` & strict numeric gates:** `theme/modules/wasm-lab.js:33-58`, `theme/modules/wasm-lab.js:99-109`, `theme/modules/wasm-lab.js:136-152`, verified at `adapters/ts/web_security.test.mjs:2326-2350`.
  - **`WIRE_FIELDS`, `ContingencyTape::new(0)`, ex-post isolation, & `EGM.md`:** `theme/modules/wasm-lab.js:20-31`, `crates/stoch-abi/src/codec.rs:591-593`, `crates/stoch-abi/src/abi.rs:420-463`, `theme/modules/EGM.md:21`, `theme/modules/EGM.md:36`.
