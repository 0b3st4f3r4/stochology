# stoch-abi

## Overview

Crate root for `stoch-abi` (`cdylib` + `rlib`), the linear-memory C/WebAssembly ABI boundary wrapping `stoch-core` with compile-time layout and constant checks from `abi.toml`. Contains production source under `src/` and host/boundary integration tests under `tests/` (excluded from source symbol extraction).

## Subdirectories & Boundaries

- `src`: [./src/EGM.md](./src/EGM.md) - `#![no_std]` (on non-test `wasm32`) C-ABI v3 boundary exporting `abi_version`, `vectors_hash`, `step`, `step_bilateral`, `accept`, `accept_sentence`, `diagnose`, `*_at` raw-pointer entrypoints, `#[repr(C)]` wire codecs (`codec.rs`), pointer-admissibility checks, and `STATIC_GUARD` address-span protection.
