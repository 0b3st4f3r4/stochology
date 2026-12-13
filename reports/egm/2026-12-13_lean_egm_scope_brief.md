# Lean 4 Formalization: Pruning Zero-Caller Symbols and Consolidating Vector Modules

## Feature Spec

### Goal and Scope

During the Lean 4 codebase slimming audit across `formal/lean/` and `formal/lean-mathlib/`, two structural cleanup candidates were deferred because they either prune public declarations documented in `EGM.md` contract files or merge Lean modules parsed by an external Python verification oracle (`.agents/scripts/verify_formal_invariants.py`). This brief evaluates whether to execute either or both changes after Waves 1–3 complete.

### Candidate A: Zero-Caller Public Symbols Documented in `EGM.md`

Four definitions or theorems currently have zero callers anywhere in the Lean packages, Rust crates, TypeScript adapters, Python scripts, or web build tools, yet remain listed in their directory `EGM.md` interface sections:

1. `Stochology.MeasurementScale.didAllowed` in `formal/lean/Stochology/MeasurementScale.lean` (listed in `formal/lean/Stochology/EGM.md`): boolean predicate checking whether two scales are at least interval-level and equal, duplicated in intent by `ScaleKind.allowsOp`.
2. `Stochology.MathVital.ReserveDynamics.new` in `formal/lean/Stochology/MathVitalDefs.lean` (listed in `formal/lean/Stochology/EGM.md`): smart constructor validating non-negative reserve inputs.
3. `Stochology.CrdtWitness.crossWitnessMedian` in `formal/lean/Stochology/CrdtWitness.lean` (listed in `formal/lean/Stochology/EGM.md`): median wrapper around `listMin` for reconciled witness readings.
4. `StochologyMathlib.mathlib_smoke` in `formal/lean-mathlib/StochologyMathlib.lean` (listed in `formal/lean-mathlib/EGM.md`): `theorem mathlib_smoke : True := trivial` used originally as a Mathlib toolchain smoke test.

The design tension is between dead-code surface reduction (shrinking exported Lean API surface and `EGM.md` maintenance) versus preserving domain API completeness where a helper constructor (`ReserveDynamics.new`), aggregation entry point (`crossWitnessMedian`), or scale predicate (`didAllowed`) mirrors Rust/specification vocabulary or prevents API drift for future theorems.

### Candidate B: Consolidating the Four Vector Conformance Modules (`Vectors*.lean`)

Under `formal/lean/Stochology/`, conformance vectors are currently split across four small modules:

- `VectorsSchema.lean`: defines `VectorRow`, `checkStepRow`, `checkSealRow`, `checkAcceptRow`, `checkDiagnoseRow`, `checkRow`.
- `VectorsStep.lean`: defines `stepVectors` (25 rows), `sealVectors` (4 rows), and conformance theorems.
- `VectorsAcceptDiag.lean`: defines `acceptVectors` (21 rows), `diagnoseVectors` (7 rows), and conformance theorems.
- `Vectors.lean`: imports `VectorsStep` and `VectorsAcceptDiag`, defines `allVectors` (57 rows) and overall coverage proofs.

Together, the four files total ~390 lines. Meanwhile, `.agents/scripts/verify_formal_invariants.py` (lines 31–36) hardcodes all four file paths to parse the Lean vector tables and cross-check them against `crates/stoch-core/vectors.kv`. Consolidating them reduces module overhead (from 4 files down to 1 `Vectors.lean`) but requires updating `.agents/scripts/verify_formal_invariants.py` in the same patch and loses separate Lake incremental compilation units for step/seal vs accept/diagnose vectors.

## Detailed Implementation Plan

### Option A Execution Steps (If Approved)

1. Remove `didAllowed` from `formal/lean/Stochology/MeasurementScale.lean` and remove `[MeasurementScale.lean:didAllowed]` from `formal/lean/Stochology/EGM.md`.
2. Remove `ReserveDynamics.new` from `formal/lean/Stochology/MathVitalDefs.lean` (or verify whether `ReserveDynamics.Valid` needs a proof-level constructor theorem instead) and remove `[MathVitalDefs.lean:ReserveDynamics.new]` from `formal/lean/Stochology/EGM.md`.
3. Remove `crossWitnessMedian` from `formal/lean/Stochology/CrdtWitness.lean` and remove `[CrdtWitness.lean:crossWitnessMedian]` from `formal/lean/Stochology/EGM.md`.
4. Remove `mathlib_smoke` from `formal/lean-mathlib/StochologyMathlib.lean` and remove `[StochologyMathlib.lean:mathlib_smoke]` from `formal/lean-mathlib/EGM.md`.
5. Run `(cd formal/lean && lake build --wfail && lake env lean CheckAxioms.lean)` and `(cd formal/lean-mathlib && lake build --wfail && lake env lean CheckAxiomsMathlib.lean)`.

### Option B Execution Steps (If Approved)

1. Merge the contents of `VectorsSchema.lean`, `VectorsStep.lean`, and `VectorsAcceptDiag.lean` directly into `formal/lean/Stochology/Vectors.lean` inside `namespace Stochology`.
2. Delete `VectorsSchema.lean`, `VectorsStep.lean`, and `VectorsAcceptDiag.lean`, and remove their imports from `formal/lean/Stochology.lean`.
3. Update `.agents/scripts/verify_formal_invariants.py` lines 31–36 (`VECTORS_SCHEMA_PATH`, `VECTORS_STEP_PATH`, `VECTORS_ACCEPT_DIAG_PATH`, `VECTORS_BARREL_PATH`) so all regex/AST readers point to `LEAN_DIR / "Vectors.lean"`.
4. Update `formal/lean/Stochology/EGM.md`, `formal/lean/EGM.md`, and `formal/EGM.md` module counts and anchor filenames (`VectorsSchema.lean:*`, `VectorsStep.lean:*`, `VectorsAcceptDiag.lean:*` → `Vectors.lean:*`).
5. Run `(cd formal/lean && lake build --wfail && lake env lean CheckAxioms.lean)`, `python3 .agents/scripts/verify_formal_invariants.py`, and `python3 tools/build_web_assets.py`.
