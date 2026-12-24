# stoch-math

## Overview

Crate root for `stoch-math` (`rlib`), the zero-dependency `#![no_std]` fixed-point (`UNIT = 1_000_000`) integer-only mathematical pre-operator crate within the pure trusted base. Contains production source under `src/` and integration tests under `tests/` (excluded from source symbol extraction).

## Subdirectories & Boundaries

- `src`: [./src/EGM.md](./src/EGM.md) - `#![no_std]` integer-only mathematical operators covering exact roots, Codd 4-valued missingness, interval widening, Lyapunov/delay/utilization/DEFF/Chao bounds, plus `epistemic`, `vital`, `governance`, and `paraconsistent` submodules.
