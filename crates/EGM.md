# crates

## Overview

Top-level container for Stochology's Rust crates, partitioned by Cargo workspace into the zero-dependency Pure-TCB core workspace (`Cargo.toml` members: `stoch-core`, `stoch-vectors`, `stoch-abi`, `stoch-math`, `stoch-crdt`) and the excluded host/runtime workspace (`crates/host-workspace/Cargo.toml` members: `stoch-aot`, `stoch-custody`, `stoch-host`, `stoch-membrane-daemon`, `stoch-proptest`).

## Subdirectories & Boundaries

- `stoch-core`: [./stoch-core/EGM.md](./stoch-core/EGM.md) - Zero-dependency `#![no_std]` deterministic formal core implementing fixed-point millionths (`SCALE = 1_000_000`) sealed state/trajectory types, `step`, `accept`, `accept_sentence`, and `diagnose` operators, plus compile-time `vectors.kv` SHA-256 verification.
- `stoch-math`: [./stoch-math/EGM.md](./stoch-math/EGM.md) - Zero-dependency `#![no_std]` integer-only mathematical pre-operators (`UNIT = 1_000_000`) covering epistemic, vital, governance, and paraconsistent modules with outward rounding.
- `stoch-crdt`: [./stoch-crdt/EGM.md](./stoch-crdt/EGM.md) - Zero-dependency `#![no_std]` (`alloc`) integer-only CRDT primitives: monotonic capability/epoch join-semilattices, revocable rehabilitation lattice, cross-witness reconciliation, degree-lie proofs, and bounded DTN queues.
- `stoch-abi`: [./stoch-abi/EGM.md](./stoch-abi/EGM.md) - `#![no_std]` (on `wasm32` non-test builds) C-ABI and WebAssembly linear-memory boundary wrapping `stoch-core` against `abi.toml` layout assertions, stack-local `DiagnosisFold`, and `.bss` `STATIC_GUARD` address-span protection.
- `stoch-vectors`: [./stoch-vectors/EGM.md](./stoch-vectors/EGM.md) - Normative verification harness (`rlib` and `stoch-vectors` CLI) reconciling `fixture.toml` / `.kv` fixtures, 54 coverage cases, Table B.1 / Part V topology, and `AGENTS.md` concordance.
- `host-workspace`: [./host-workspace/EGM.md](./host-workspace/EGM.md) - Separate Cargo workspace (`crates/host-workspace`) housing host-only custody storage (`stoch-custody`), governance/FROST/OCap/HSM/HyParView/solar runtime (`stoch-host`), Wasmtime AOT precompiler (`stoch-aot`), local UDS JSON-RPC membrane sidecar (`stoch-membrane-daemon`), and property-based testing (`stoch-proptest`).
