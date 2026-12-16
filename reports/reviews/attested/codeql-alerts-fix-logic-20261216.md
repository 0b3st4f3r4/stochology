# Blind Review — CodeQL Security Fixes Rust ABI Pointers

- **Specialist:** `logic-systems`
- **Leontief Verdict:** `CLEAN`
- **Target File(s):** `crates/stoch-abi/src/abi.rs`

## Audited Central Thesis

Commit `9691abdf` adds explicit raw-pointer `.is_null()` checks before `admissible(...)` across all five `crates/stoch-abi/src/abi.rs` `*_at` entry points (`vectors_hash_at`, `step_at`, `accept_at`, `accept_sentence_at`, `diagnose_at`) while preserving alignment, linear-memory range, static-guard overlap, `ranges_overlap`, and `# SAFETY` invariants, and asserts `!admissible(0, 8, 8)` in `port_tests`.

## Findings

No verified defects within this specialist's scope.

## Verification

- `git show 9691abdf -- crates/stoch-abi/src/abi.rs` — exited `0`; confirmed explicit `.is_null()` guards precede `admissible(...)` in all five `*_at` entry points and `assert!(!admissible(0, 8, 8));` executes in `port_tests`.
- `cargo test --workspace --offline` — exited `0`; `226` unit/integration tests passed and `18` doc-tests passed.
- `cargo clippy --workspace --all-targets --offline -- -D warnings` — exited `0`; clean build across workspace targets.
- `node --test adapters/ts/adapter.test.ts adapters/ts/web_security.test.mjs` — exited `0`; `52` passed.
- **Inspected Anchors:**
  - `crates/stoch-abi/src/abi.rs:114`, `crates/stoch-abi/src/abi.rs:245`, `crates/stoch-abi/src/abi.rs:262`, `crates/stoch-abi/src/abi.rs:293`, `crates/stoch-abi/src/abi.rs:325`, `crates/stoch-abi/src/abi.rs:347`, `crates/stoch-abi/src/abi.rs:421`, `crates/stoch-abi/src/abi.rs:431`, `crates/stoch-abi/src/abi.rs:498`
