# stoch-abi

## Overview

Crate root for `stoch-abi` (`cdylib` + `rlib`), the linear-memory C/WebAssembly ABI boundary wrapping `stoch-core` with compile-time layout and constant checks from `abi.toml`. Contains production source under `src/` and host/boundary integration tests under `tests/` (excluded from source symbol extraction).

## Subdirectories & Boundaries

- `src`: [./src/EGM.md](./src/EGM.md) - `#![no_std]` C-ABI boundary exporting `abi_version`, `vectors_hash`, `step`, `accept`, `diagnose`, `*_at` raw-pointer entrypoints, `#[repr(C)]` wire structs, pointer-admissibility checks, and static `TRAJECTORY` buffer management.
