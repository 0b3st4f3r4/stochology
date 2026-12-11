# stoch-aot

## Overview

Deterministic offline Wasmtime AOT `.cwasm` precompiler package (`stoch_aot_repro`) in `crates/host-workspace`. It packages the single-threaded Cranelift precompiler binary and digest reporter; integration tests reside in `tests/` (excluded from contract extraction).

## Subdirectories & Boundaries

- `src`: [./src/EGM.md](./src/EGM.md) - CLI binary (`stoch_aot_repro`) precompiling `.wasm` inputs into `.cwasm` files with `parallel_compilation(false)` and reporting SHA-256 and BLAKE3 digests.
