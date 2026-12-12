# Stochology Codebase Blueprint

## System Overview

This blueprint documents Stochology's first-party code subtrees alongside the manuscript (`book-src/`, excluded from code contracts). The codebase separates a zero-dependency `#![no_std]` Rust Pure-TCB core and linear-memory WebAssembly ABI (`crates/stoch-*`), an isolated host runtime and persistence workspace (`crates/host-workspace/`), cross-engine TypeScript/Node WASM parity adapters (`adapters/`, `consumers/`), machine-checked Lean 4 proofs (`formal/`), and deterministic publication/PWA tooling (`tools/`, `theme/pwa/`). Vendored third-party MathJax files (`theme/mathjax/`, `mathjax.js`) and test-only directories (`tests/`) are outside contract scope.

## Subdirectories & System Boundaries

- `crates`: [./crates/EGM.md](./crates/EGM.md) - Pure-TCB Rust workspace (`stoch-core`, `stoch-math`, `stoch-crdt`, `stoch-abi`, `stoch-vectors`) and separate host workspace (`crates/host-workspace`: `stoch-aot`, `stoch-custody`, `stoch-host`, `stoch-proptest`).
- `formal`: [./formal/EGM.md](./formal/EGM.md) - Lean `v4.36.0` formal proof packages (`formal/lean` zero-Mathlib constructive/executable invariants and `formal/lean-mathlib` continuous/stochastic proofs), both enforced with `warningAsError = true` and meta-level axiom audits.
- `adapters`: [./adapters/EGM.md](./adapters/EGM.md) - Zero-dependency TypeScript duplex WASM ABI adapter (`adapters/ts/adapter.ts`) and 14-point divergence mutation harness (`adapters/ts/mutation.mjs`).
- `consumers`: [./consumers/EGM.md](./consumers/EGM.md) - Standalone Node.js / V8 parity consumer (`consumers/node/run.mjs`) driving `stoch_abi.wasm` against `crates/stoch-core/vectors.kv` and `crates/stoch-vectors/fixture.toml`.
- `tools`: [./tools/EGM.md](./tools/EGM.md) - Pure Python stdlib translation validator and deterministic `.tar.xz` edition packager (`tools/pack_edition.py`) covering 138 `book-src/` markdown and SVG files per language.
- `theme`: [./theme/EGM.md](./theme/EGM.md) - Offline-capable PWA Service Worker, Web App Manifest, and theme-synced offline fallback (`theme/pwa/`).

## Global Invariants

- **Pure-TCB vs. Host Workspace Separation**: Root `Cargo.toml` excludes `crates/host-workspace`; `stoch-core`, `stoch-math`, and `stoch-crdt` set `#![deny(unsafe_code)]`, `#![deny(clippy::float_arithmetic)]`, and `#![forbid(clippy::cast_possible_truncation)]`, while `stoch-abi` sets `#![deny(unsafe_code)]` (lifted in `crates/stoch-abi/src/abi.rs`) without those clippy lints, using fixed-point millionths (`SCALE = 1_000_000` / `UNIT = 1_000_000`) with compile-time parity asserted in `[crates/stoch-vectors/src/operators.rs:UNIT]`.
- **Linear WASM ABI & Cross-Engine Parity**: `crates/stoch-abi/abi.toml` pins struct layouts, offsets, arena stride (`ARENA_STEP_BYTES = 320`), and `ABI_VERSION = 1` at compile time in `[crates/stoch-abi/src/abi.rs:StateRec]` and at import/handshake time in `[adapters/ts/adapter.ts:open]`; `consumers/node/run.mjs` enforces SHA-256 fixture parity (`[consumers/node/run.mjs:core.digestHex]`) and output equality across all expressible rows in `crates/stoch-core/vectors.kv`.
- **Diagnostic vs. Control Separation**: `[crates/stoch-core/src/diagnose.rs:diagnose]` and `[crates/host-workspace/stoch-host/src/lib.rs:RetrospectiveAudit]` expose no constructors or conversions back into `stoch_core::State`, `Bounds`, `Params`, or `ActionSet`.
- **Single-Use Capability & Durable Custody**: Host FROST signing (`[crates/host-workspace/stoch-host/src/frost.rs:SingleUseNonceStore::consume_and_sign_round2]`), OCap transport delegation (`[crates/host-workspace/stoch-host/src/ocap.rs:TransportDelegationCert::verify_and_activate_with_policy]`), and two-tape custody mutations (`[crates/host-workspace/stoch-custody/src/lib.rs:CustodyLedger::begin_durable_write]`) enforce `redb` `Durability::Immediate` two-phase commit and bitemporal `valid_ts <= tx_ts` ordering.
- **Zero-Axiom-Leakage Formal Proofs**: Both `[formal/lean/CheckAxioms.lean:allowedAxioms]` and `[formal/lean-mathlib/CheckAxiomsMathlib.lean:allowedAxioms]` verify zero custom `.axiomInfo` declarations and restrict dependencies to `propext`, `Classical.choice`, and `Quot.sound`.
- **Book-to-Code & Contract Authority**: `[crates/stoch-vectors/src/topology.rs:reconcile]` and `[crates/stoch-vectors/src/contract.rs:sweep]` verify 35-row Table B.1 / Part V parity and `AGENTS.md` §V-9 concordance against `book-src/*.md` without modifying manuscript prose.

## Global Side Effects

- **Host Custody & Runtime State**: `stoch-custody` creates/mutates persistent `redb` databases (`CONTROL_TAPE`, `CONTINGENCY_TAPE`, `REOPEN_LOG`, `SPENT_UCANS`, `REFUSED_R2_TARGETS`, `R0_SNAPSHOTS`, `DELEGATION_SEQS`, `META`); `stoch-host` reads `HostConfig` TOML files and updates `AtomicU64` `LockFreeMetrics`, `HyParViewOverlay` peer sets, and (under `simulated-hsm-ffi`) heap `OpaqueHsmSlot` FFI state.
- **WASM / AOT & Consumer Execution**: `stoch-abi` mutates its static `TRAJECTORY` buffer across `diagnose_at` calls; `stoch-aot` (`stoch_aot_repro`) reads `.wasm` and writes `.cwasm` files; `adapters/ts/mutation.mjs` writes/removes temporary mutant files and spawns `node --test` subprocesses; `consumers/node/run.mjs` spawns `cargo build` if `stoch_abi.wasm` is absent.
- **Lean Axiom Audits & Edition Packaging**: `CheckAxioms.lean` and `CheckAxiomsMathlib.lean` print audit summaries via `IO.println` during elaboration; `tools/pack_edition.py` writes temporary work directories (`target/translation-work/<lang>/`) and deterministic archives (`translations/editions/<lang>.tar.xz`).
- **PWA Client Caching**: `theme/pwa/sw.js` and `offline.html` read/write browser Cache Storage (`stochology-pwa-v1-*`), `localStorage` (`mdbook-theme`, `stoch-spectrum`), and `html[data-theme]`.

## System Verification

- Run: `cargo test --offline && cargo test --doc --offline -p stoch-core`
- Run: `cargo build --release --offline --locked -p stoch-abi --target wasm32-unknown-unknown && (cd crates/host-workspace && cargo test --offline --locked && cargo test --offline --locked -p stoch-host --features simulated-hsm-ffi && cargo test --doc --offline --locked -p stoch-host)`
- Run: `cargo build --release --offline --locked -p stoch-abi --target wasm32-unknown-unknown && node --test adapters/ts/adapter.test.ts && node adapters/ts/mutation.mjs && node consumers/node/run.mjs`
- Run: `(cd formal/lean && lake build --wfail && lake env lean CheckAxioms.lean) && python3 .agents/scripts/verify_formal_invariants.py`
- Run: `cd formal/lean-mathlib && lake exe cache get && lake build --wfail && lake env lean CheckAxiomsMathlib.lean`
- Run: `python3 .github/checks/structure.py && mdbook build && python3 .github/checks/surface.py book`
- Local syntax check (outside CI): `python3 -m py_compile tools/pack_edition.py`
