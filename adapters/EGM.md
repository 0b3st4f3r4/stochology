# Test Adapters (`adapters`)

## Overview

Host-side test-double adapters built to rehearse the `crates/stoch-abi` WebAssembly boundary with zero external dependencies, paired against the Wasmtime parity witness in `crates/host-workspace/stoch-aot/`. The directory groups the TypeScript/Node.js duplex adapter and its divergence-point mutation harness; proving port parity here does not establish domain vector coverage.

## Subdirectories & Boundaries

- `ts`: [./ts/EGM.md](./ts/EGM.md) - Zero-dependency TypeScript duplex adapter (`adapter.ts`) implementing the `stoch_abi.wasm` handshake, top-of-memory arena layout, strict `bigint` boundary, and output record decoders, plus the 14-point mutation study (`mutation.mjs`).
