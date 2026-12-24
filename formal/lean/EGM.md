# stochology_invariants (`formal/lean`)

## Overview

Root zero-Mathlib Lake package (`stochology_invariants`) pinning Lean `v4.36.0`, exporting the 42-module `Stochology` core library (`Stochology.lean`), re-exporting key invariant theorems under `StochologyInvariants` (`StochologyInvariants.lean`), and running a meta-level axiom audit (`CheckAxioms.lean`) to verify zero `sorryAx` and zero custom axioms.

## Interface

- **Toolchain & Lake Configuration**:
  - `[lean-toolchain:leanprover/lean4:v4.36.0]` pins Lean `leanprover/lean4:v4.36.0`.
  - `[lakefile.toml:name]` package `"stochology_invariants"` (`[lakefile.toml:version]` `"0.1.0"`), `[lakefile.toml:defaultTargets]` `["Stochology", "StochologyInvariants"]`, `[lakefile.toml:warningAsError]` `warningAsError = true`, and `[lakefile.toml:lean_lib]` targets `Stochology` and `StochologyInvariants`.
- **Root Umbrella Library (`Stochology.lean`)**:
  - `[Stochology.lean:import]` imports all 42 `Stochology.*` submodules (`Basic`, `Grammar`, `Accept`, `Step*`, `BasinGuard`, `Diagnose`, `Vectors*`, `Topology*`, `Cone*`, `Crdt*`, `MathParaconsistent*` including `MathParaconsistentBridge`, `MathEpistemic*`, `MathVital*`, `RatAlgebra`, `AlgebraFilter1`/`2`/`3`, `MeasurementScale`, `L01Disclosure`, `PartsVI_VII`, `DualAxis`, `MetisIsolation`, `BilateralTempo`).
- **Curated Invariants Facade (`StochologyInvariants.lean`)**:
  - `[StochologyInvariants.lean:export]` imports `Stochology`, opens `Stochology` inside `namespace StochologyInvariants`, and re-exports core symbols across types, acceptance, diagnostics, LL(1) grammar, ABI v3 `step` kernel, basin routing, cone functor, topology/cones, conformance vectors, CRDT parity models (`BundlePriority`, `PriorityBundle`, `StoreCarryQueue`, `EpochTransitionCert`, `DegreeLieProof`, `WitnessAuditReport`), paraconsistent wrappers (`stepParaconsistent`, `stepWithClaim`, `paraconsistent_preserves_lethal_inward_t7`, `stepWithClaim_preserves_lethal_inward_t7`), differential signs, exact `GI/G/1` Kingman bounds, `MathVital.recoveryTime` parity, dual axes, *mētis* isolation, and bilateral tempo.
  - `[StochologyInvariants.lean:contingency_invariance]`, `[StochologyInvariants.lean:non_compensatory_leontief]`, `[StochologyInvariants.lean:seven_guard_sites]`, `[StochologyInvariants.lean:vandermonde_35_and_partition]`, `[StochologyInvariants.lean:product_245_and_bipartition]`, `[StochologyInvariants.lean:stage_non_commutation_119]`, `[StochologyInvariants.lean:johnson_j73_invariants]`, `[StochologyInvariants.lean:core_vectors_conformance]`, `[StochologyInvariants.lean:pre_absorption_vital_ignores_absorbed]`, `[StochologyInvariants.lean:missing_nonabsorbed_vital_poisons_fold]`, `[StochologyInvariants.lean:absorbed_never_binds_vital]`, `[StochologyInvariants.lean:differential_sign_trichotomy]`.
- **Axiom Audit Entrypoint (`CheckAxioms.lean`)**:
  - `[CheckAxioms.lean:import]` imports `Lean.Util.CollectAxioms`, `Lean.CoreM`, `Stochology`, and `StochologyInvariants`; defines `[CheckAxioms.lean:allowedAxioms]`, executes `[CheckAxioms.lean:#eval]` (`CoreM Unit` axiom audit), and prints `#print axioms` spot-checks across core, grammar, `step`, basin, topology/cone, CRDT, epistemic/vital math, measurement scale, disclosure, paraconsistent bridge, `PartsVI_VII`, `DualAxis`, `MetisIsolation`, and `BilateralTempo` theorems.
- **Submodules**:
  - [Stochology](./Stochology/EGM.md) — 42 executable and proof-bearing zero-Mathlib Lean 4 modules.

## Invariants

- `[lakefile.toml:warningAsError]` Compiler warnings are treated as build errors (`warningAsError = true`).
- `[CheckAxioms.lean:allowedAxioms]` Audited modules (`env.allImportedModuleNames` root `` `Stochology `` or `` `StochologyInvariants ``, iterating `env.header.moduleData[idx].constNames`) must contain zero `.axiomInfo` and zero `.opaqueInfo` declarations, and all `.thmInfo` and `.defnInfo` declarations (including `_private.*` and non-namespace declarations) may depend only on `propext`, `Classical.choice`, and `Quot.sound` (zero `sorryAx`, zero custom axioms).
- `[StochologyInvariants.lean:contingency_invariance]` `accept` is invariant under changes to `Tx.contingency`.
- `[StochologyInvariants.lean:non_compensatory_leontief]` Any axis below `τ` forces `min3 e v g < τ`.
- `[StochologyInvariants.lean:seven_guard_sites]` Guard site cardinality satisfies `3 * (3 - 1) + 1 = 7`; `[StochologyInvariants.lean:vandermonde_35_and_partition]` Vandermonde counts `12 + 9 + 9 + 4 + 1 = 35` and `5 * 7 = 35`; `[StochologyInvariants.lean:product_245_and_bipartition]` `245` product configs (`105` endo + `140` exo), `1,680` edges in `P_7 □ J(7,3)`, and `2,205` edges in `K_7 □ J(7,3)`.
- `[StochologyInvariants.lean:stage_non_commutation_119]` All 120 permutations of `[1, 2, 3, 4, 5]` satisfy `separatesPerm = true`.
- `[StochologyInvariants.lean:johnson_j73_invariants]` `siteTriples.length = 35`, regular degree `j73DegSite = 12`, and `210` edges.
- `[StochologyInvariants.lean:core_vectors_conformance]` All 21 `acceptVectors` satisfy `fn == 1 && checkRow`.
- `[StochologyInvariants.lean:pre_absorption_vital_ignores_absorbed]`, `[StochologyInvariants.lean:missing_nonabsorbed_vital_poisons_fold]`, `[StochologyInvariants.lean:absorbed_never_binds_vital]` Absorbed steps are excluded from `sVital` and never bind `.vital`, while missing non-absorbed `sVital` poisons the fold.
- `[StochologyInvariants.lean:differential_sign_trichotomy]` On `ValidDifferentialDomain gov pivot`, `differentialSign` strictly partitions into `.negative`, `.neutral`, and `.positive`.

## Side Effects

- `[CheckAxioms.lean:#eval]` At elaboration time, iterates `env.allImportedModuleNames` and `env.header.moduleData[idx].constNames`, looks up constants via `env.constants.find?`, throws an elaboration error (`throwError`) on any forbidden axiom/opaque, or prints `"Audited {thmCount} theorems and {defCount} defs: zero sorryAx, zero custom axioms."` to stdout via `IO.println`.

## Verification

- Run: `(cd formal/lean && lake build --wfail && lake env lean CheckAxioms.lean) && python3 .agents/scripts/verify_formal_invariants.py`
