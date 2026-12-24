# stoch-proptest

## Overview

Host-only property-based testing crate in `crates/host-workspace` exercising `stoch-core`, `stoch-abi`, `stoch-math`, `stoch-crdt`, `stoch-custody`, and `stoch-host` outside the Pure TCB workspace and WebAssembly build targets. Property test suites reside in `tests/` (excluded from contract extraction).

## Subdirectories & Boundaries

- `src`: [./src/EGM.md](./src/EGM.md) - Documentation-only crate root stub (`lib.rs`) anchoring the `stoch-proptest` package.
