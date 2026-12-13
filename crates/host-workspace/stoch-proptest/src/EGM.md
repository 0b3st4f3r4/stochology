# stoch-proptest/src

## Overview

Host-only property-based testing harness crate (`crates/host-workspace/stoch-proptest`) targeting `stoch-core`, `stoch-abi`, `stoch-math`, `stoch-crdt`, `stoch-custody`, and `stoch-host` outside the Pure TCB workspace and WebAssembly artifacts. The `src/lib.rs` file serves solely as a crate documentation stub while property tests reside in `../tests/`.

## Interface

- None (`[lib.rs]` contains only crate-level documentation comments and exports no public symbols; property tests live in `../tests/`, which is excluded from interface extraction).

## Invariants

- None

## Side Effects

- None

## Verification

- Run: `cargo build --release --offline --locked -p stoch-abi --target wasm32-unknown-unknown && (cd crates/host-workspace && cargo test --offline --locked && cargo test --offline --locked -p stoch-host --features simulated-hsm-ffi && cargo test --doc --offline --locked -p stoch-host)`
