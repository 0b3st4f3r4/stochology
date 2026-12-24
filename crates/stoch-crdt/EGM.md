# stoch-crdt

## Overview

Crate root for `stoch-crdt` (`rlib`), the zero-dependency `#![no_std]` (`extern crate alloc;`) integer-only CRDT and distributed witness reconciliation crate within the pure trusted base. Contains production source under `src/` and integration tests under `tests/` (excluded from source symbol extraction).

## Subdirectories & Boundaries

- `src`: [./src/EGM.md](./src/EGM.md) - `#![no_std]` join-semilattice primitives (`SpentCapabilities`, `LeontiefEpochState`), revocable rehabilitation (`ExilePhase`, `RehabPolicy`, `RehabLattice`), cross-witness equivocation/quorum reconciliation, `DegreeLieProof` verification, and priority `StoreCarryQueue` DTN buffering.
