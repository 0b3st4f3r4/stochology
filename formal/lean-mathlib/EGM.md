# stochology_mathlib (`formal/lean-mathlib`)

## Overview

Root Lake package (`stochology_mathlib`) pinning Lean `v4.36.0` and Mathlib `v4.36.0`, exporting the `StochologyMathlib` library and running a meta-level axiom audit (`CheckAxiomsMathlib.lean`) to verify zero `sorryAx` and zero custom axioms across all `StochologyMathlib` declarations.

## Interface

- **Toolchain & Lake Configuration**:
  - `[lean-toolchain:leanprover/lean4:v4.36.0]` pins Lean `leanprover/lean4:v4.36.0`.
  - `[lakefile.toml:name]` package `"stochology_mathlib"` (`[lakefile.toml:version]` `"0.1.0"`), `[lakefile.toml:defaultTargets]` `["StochologyMathlib"]`, `[lakefile.toml:lean_lib]` `"StochologyMathlib"`, `[lakefile.toml:require]` `"mathlib"` at `v4.36.0`, and `[lakefile.toml:warningAsError]` `warningAsError = true`.
- **Root Library Entrypoint (`StochologyMathlib.lean`)**:
  - `[StochologyMathlib.lean:module]` declares `public section` and publicly imports `Mathlib.Analysis.Calculus.ContDiff.Basic`, `StochologyMathlib.Spectral`, `StochologyMathlib.Calculus`, `StochologyMathlib.IsotonicProjection`, `StochologyMathlib.Stochastic`, and `StochologyMathlib.StrategicAndCommons`.
  - `[StochologyMathlib.lean:mathlib_smoke]` smoke theorem `StochologyMathlib.mathlib_smoke : True`.
- **Axiom Audit Entrypoint (`CheckAxiomsMathlib.lean`)**:
  - `[CheckAxiomsMathlib.lean:import]` imports `Lean` and `StochologyMathlib`, defines `[CheckAxiomsMathlib.lean:allowedAxioms]` and `[CheckAxiomsMathlib.lean:isAuditedRoot]`, and executes `[CheckAxiomsMathlib.lean:#eval]` (`MetaM Unit` axiom audit).
- **Submodules**:
  - [StochologyMathlib](./StochologyMathlib/EGM.md) — Mathlib-backed calculus, isotonic projection, spectral bounds, stochastic inequalities, strategic/commons dynamics, and Wirtinger-RCC proofs.

## Invariants

- `[CheckAxiomsMathlib.lean:allowedAxioms]` Only standard Lean axioms `[``propext, ``Classical.choice, ``Quot.sound]` are permitted across `[CheckAxiomsMathlib.lean:isAuditedRoot]` (`n.getRoot == \`StochologyMathlib`).
- `[CheckAxiomsMathlib.lean:#eval]` No `.axiomInfo` declarations may exist in `StochologyMathlib`, and `collectAxioms` on every `.thmInfo` and `.defnInfo` in `StochologyMathlib` must stay within `allowedAxioms` (zero `sorryAx`, zero custom axioms).
- `[lakefile.toml:warningAsError]` `warningAsError = true` enforces warning-free Lake builds.

## Side Effects

- `[CheckAxiomsMathlib.lean:#eval]` Reads `env.constants` via `getEnv` / `collectAxioms` during Lean elaboration, prints `"Audited {thmCount} theorems and {defCount} defs: zero sorryAx, zero custom axioms."` to stdout via `IO.println`, or aborts elaboration via `throwError` on forbidden axioms.

## Verification

- Run: `cd formal/lean-mathlib && lake exe cache get && lake build --wfail && lake env lean CheckAxiomsMathlib.lean`
