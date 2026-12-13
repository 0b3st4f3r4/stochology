# stoch-core

## Overview

Crate root for `stoch-core` (`rlib`), the zero-dependency `#![no_std]` deterministic formal core of Stochology, bundling the embedded 60-row `vectors.kv` fixture. Contains production source under `src/` and conformance/property tests under `tests/` (excluded from source symbol extraction).

## Subdirectories & Boundaries

- `src`: [./src/EGM.md](./src/EGM.md) - `#![no_std]` formal core defining sealed inputs (`State`, `Transcript`, `Trajectory`), fixed-point millionths scalars (`SCALE = 1_000_000`), canonical operators (`step`, `accept`, `accept_sentence`, `diagnose`, `DiagnosisFold`, `AxisMask`, `DiagnosisView::binding_set_within`), and compile-time SHA-256 verification over `vectors.kv`.
