# stochology_mathlib (`formal/lean-mathlib`)

## Overview

Root Lake package (`stochology_mathlib`) pinning Lean `v4.36.0` and Mathlib `v4.36.0`, exporting the `StochologyMathlib` library and running a meta-level axiom audit (`CheckAxiomsMathlib.lean`) to verify zero `sorryAx` and zero custom axioms across all `StochologyMathlib` declarations.

## Interface

- **Toolchain & Lake Configuration**:
  - `[lean-toolchain:leanprover/lean4:v4.36.0]` pins Lean `leanprover/lean4:v4.36.0`.
  - `[lakefile.toml:name]` package `"stochology_mathlib"` (`[lakefile.toml:version]` `"0.1.0"`), `[lakefile.toml:defaultTargets]` `["StochologyMathlib"]`, `[lakefile.toml:lean_lib]` `"StochologyMathlib"`, `[lakefile.toml:require]` `"mathlib"` at `v4.36.0`, and `[lakefile.toml:warningAsError]` `warningAsError = true`.
- **Root Library Entrypoint (`StochologyMathlib.lean`)**:
  - `[StochologyMathlib.lean:module]` publicly re-exports `StochologyMathlib.Spectral`, `StochologyMathlib.CalculusBasin`, `StochologyMathlib.CalculusCube`, `StochologyMathlib.CalculusOpt`, `StochologyMathlib.CalculusSurvival`, `StochologyMathlib.IsotonicProjection`, `StochologyMathlib.StochasticEBH`, `StochologyMathlib.StochasticIUTTracking`, `StochologyMathlib.StochasticPinsker`, `StochologyMathlib.StochasticVille`, `StochologyMathlib.StochasticCRPS`, `StochologyMathlib.StochasticCVaR`, `StochologyMathlib.StochasticKingman`, `StochologyMathlib.WirtingerRCC`, `StochologyMathlib.StrategicAndCommons`, and `StochologyMathlib.Epistemology`.
- **Axiom Audit Entrypoint (`CheckAxiomsMathlib.lean`)**:
  - `[CheckAxiomsMathlib.lean:import]` imports `Lean.Util.CollectAxioms`, `Lean.CoreM`, and `StochologyMathlib`; defines `[CheckAxiomsMathlib.lean:allowedAxioms]` and executes `[CheckAxiomsMathlib.lean:#eval]` (`CoreM Unit` axiom audit).
- **Submodules**:
  - [StochologyMathlib](./StochologyMathlib/EGM.md) — Mathlib-backed calculus, formal epistemology, isotonic projection, spectral bounds, stochastic inequalities, strategic/commons dynamics, and Wirtinger-RCC proofs (`16` submodules).

## Invariants

- `[CheckAxiomsMathlib.lean:allowedAxioms]` Only standard Lean axioms `[``propext, ``Classical.choice, ``Quot.sound]` are permitted across `StochologyMathlib` modules (all imported constants whose `env.allImportedModuleNames` root is `` `StochologyMathlib `` iterated via `env.header.moduleData[idx].constNames`, including `_private.*` and non-namespace declarations).
- `[CheckAxiomsMathlib.lean:#eval]` No `.axiomInfo` or `.opaqueInfo` declarations may exist in `StochologyMathlib` modules, and `collectAxioms` on every `.thmInfo` and `.defnInfo` in `StochologyMathlib` modules must stay within `allowedAxioms` (zero `sorryAx`, zero custom axioms); `74` explicit `#print axioms` spot-checks cover all `16` submodules.
- `[lakefile.toml:warningAsError]` `warningAsError = true` enforces warning-free Lake builds.

## Side Effects

- `[CheckAxiomsMathlib.lean:#eval]` Iterates `env.allImportedModuleNames` and `env.header.moduleData[idx].constNames` via `getEnv` / `env.constants.find?` / `collectAxioms` during Lean elaboration, prints `"Audited {thmCount} theorems and {defCount} defs: zero sorryAx, zero custom axioms."` to stdout via `IO.println`, or aborts elaboration via `throwError` on forbidden axioms.

## Verification

- Run: `cd formal/lean-mathlib && lake exe cache get && lake build --wfail && lake env lean CheckAxiomsMathlib.lean`
