# formal

## Overview

Parent directory grouping Stochology's Lean 4 formal verification packages (`leanprover/lean4:v4.36.0`): a zero-Mathlib executable/constructive core (`lean`) and a Mathlib-backed continuous-analysis and stochastic-inequalities library (`lean-mathlib`). Both packages enforce warning-free Lake builds and meta-level axiom audits restricting all declarations to standard Lean axioms (`propext`, `Classical.choice`, `Quot.sound`).

## Subdirectories & Boundaries

- `lean`: [lean](./lean/EGM.md) — Zero-Mathlib Lake package (`stochology_invariants`) exporting 42 `Stochology.*` modules, the `StochologyInvariants` facade, and `CheckAxioms.lean` (`(cd formal/lean && lake build --wfail && lake env lean CheckAxioms.lean) && python3 .agents/scripts/verify_formal_invariants.py`).
- `lean-mathlib`: [lean-mathlib](./lean-mathlib/EGM.md) — Mathlib-backed Lake package (`stochology_mathlib`) exporting 16 `StochologyMathlib.*` modules (`Calculus*`, `Epistemology`, `IsotonicProjection`, `Spectral`, `Stochastic*`, `StrategicAndCommons`, `WirtingerRCC`) and `CheckAxiomsMathlib.lean` (`cd formal/lean-mathlib && lake exe cache get && lake build --wfail && lake env lean CheckAxiomsMathlib.lean`).
