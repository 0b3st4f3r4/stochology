# ABI Cross-Engine Parity Consumers (`consumers`)

## Overview

Cross-engine consumer test doubles exercising the `crates/stoch-abi` WebAssembly port against `crates/stoch-core/vectors.kv`. This directory hosts the Node.js / V8 witness running through `adapters/ts/adapter.ts`, complementing the independent Rust / Wasmtime witness in `crates/host-workspace/stoch-aot/`.

## Subdirectories & Boundaries

- `node`: [./node/EGM.md](./node/EGM.md) - Standalone Node.js consumer (`run.mjs`) that verifies the fixture SHA-256 digest, checks row expressibility on the 7-slot guard wire (`DECLARED_SKIPS` `a10`, `a11`), and asserts exact canonical output parity across `step`, `accept`, `diagnose`, and `seal`.
