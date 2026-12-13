# Stage 5 Zoom Out & Inventive Catalyst Report — Lean EGM Scope Brief

Target: `reports/egm/2026-12-13_lean_egm_scope_brief.md`

---

## High-Altitude Synthesis

The brief conflates two unrelated maintenance candidates and contains three factual inaccuracies about the `formal/lean` code under Candidate A:

1. `didAllowed` is not zero-caller: `MeasurementScale.lean` invokes it in `ordinal_did_forbids_mean` (line 33) and `didAllowed_iff_permitsMean` (line 37), so deleting `didAllowed` alone breaks `lake build --wfail`.
2. `ReserveDynamics.new` does not validate `inI64` bounds required by `ReserveDynamics.Valid` (`MathVitalDefs.lean:52-59`), so it cannot satisfy a `Valid` constructor theorem.
3. `crossWitnessMedian` does not wrap `listMin`; it projects the median branch of `crossWitnessReconcile` and collapses `.conflicted` (which uses `listMin`) into `.error .quorumViolation`.

Across both candidates, Candidate A (pruning `mathlib_smoke`, `crossWitnessMedian`, `ReserveDynamics.new`, and unifying/pruning `didAllowed` onto `ScaleKind.allowsOp .did` after updating its two local theorem callers) cleanly removes dead surface, whereas Candidate B (merging the 4 `Vectors*.lean` files into `Vectors.lean`) is a net negative change that breaks incremental `by decide` build parallelism and adds lockstep churn across `.agents/scripts/verify_formal_invariants.py`, `Stochology.lean`, and three `EGM.md` files without solving regex coupling.

---

## Findings (Zoom Out + TRIZ / Inventive Catalyst)

### 🔴 Blocker 1 — Option A Step 1 Breaks `MeasurementScale.lean` Compilation

- **Source**: `egm-zoom-out`, `egm-inventive-catalyst`
- **Affected Scope**: Brief lines 9–11, 30; `formal/lean/Stochology/MeasurementScale.lean:12-38`
- **Detail**: `didAllowed : ScaleKind → Bool` has two local theorem callers (`ordinal_did_forbids_mean` at line 33, `didAllowed_iff_permitsMean` at line 37) and duplicates `ScaleKind.permitsArithmeticMean` (`MathParaconsistentCodd.lean:55-57`) and `fun s => s.allowsOp .did` (`MeasurementScale.lean:19-23`). Deleting `didAllowed` without updating `ordinal_did_forbids_mean` to assert `s.allowsOp .did = false` and deleting `didAllowed_iff_permitsMean` fails `lake build --wfail`.

### 🔴 Blocker 2 — Candidate B Adds Lockstep Coupling & Loses Incremental `by decide` With Zero Simplification (YAGNI)

- **Source**: `egm-zoom-out`, `egm-inventive-catalyst`
- **Affected Scope**: Brief lines 18–25, 36–41; `.agents/scripts/verify_formal_invariants.py:31-34, 409-540`; `Stochology.lean:11-14`; `formal/**/EGM.md`
- **Detail**: The four `Vectors*.lean` modules total 408 lines (`173 + 91 + 97 + 47`) and cleanly separate schema/predicates, step+seal vectors, accept+diagnose vectors, and the combined 57-vector proof. Merging them eliminates only 3 out of 45 modules while forcing sequential `by decide` elaboration, mixing schema with data literals, and requiring lockstep edits across `verify_formal_invariants.py` (which still retains regex coupling to `VectorRow` and `def allVectors := ...`) and three `EGM.md` files. Keep the four files separate; if oracle coupling is ever tackled later, solve it via layout-independent glob/import discovery or a Lean `#eval` JSON export rather than collapsing source files.

### 🟡 Major 1 — `ReserveDynamics.new` Omits `inI64` Bounds Required by `ReserveDynamics.Valid`

- **Source**: `egm-zoom-out`, `egm-inventive-catalyst`
- **Affected Scope**: Brief lines 12, 16, 31; `formal/lean/Stochology/MathVitalDefs.lean:46-59, 229`; `crates/stoch-math/src/vital.rs:11-28`
- **Detail**: Rust needs `ReserveDynamics::new` because its struct fields are private and stored as `i64`. Lean's `ReserveDynamics` has public fields and unbounded `Int`, and `ReserveDynamics.new` checks only `0 ≤ ...`, omitting `inI64` required by `ReserveDynamics.Valid` (used in `net_ok_of_valid`). Thus `new` cannot prove `Valid` and misleads readers about specification parity. Prune `ReserveDynamics.new`.

### 🟡 Major 2 — `crossWitnessMedian` Silently Discards `.conflicted` Equivocation Evidence & Spec Description Is Wrong

- **Source**: `egm-zoom-out`, `egm-inventive-catalyst`
- **Affected Scope**: Brief lines 13, 16, 32; `formal/lean/Stochology/CrdtWitness.lean:304-326, 496-567`
- **Detail**: `crossWitnessMedian` is not a wrapper around `listMin`; it calls `crossWitnessReconcile` and maps `.conflicted _ _` (the branch holding `listMin` and equivocation certificates) to `.error .quorumViolation`. All six formal proofs target `crossWitnessReconcile`. Prune `crossWitnessMedian`.

### 🟡 Major 3 — Speculative "Future Theorems / Rust Parity" Rationale & Bundled `mathlib_smoke`

- **Source**: `egm-zoom-out`, `egm-inventive-catalyst`
- **Affected Scope**: Brief lines 14, 16; `crates/stoch-math/src/EGM.md:11`; `StochologyMathlib.lean:18`
- **Detail**: No script checks 1:1 Lean-to-Rust symbol parity; `didAllowed` does not even exist in `crates/stoch-math/src/EGM.md`. Meanwhile, `StochologyMathlib.mathlib_smoke` is a bootstrap `True := trivial` theorem already superseded by 16–17 substantive Mathlib modules and `CheckAxiomsMathlib.lean`; prune unconditionally without bundling into the `Stochology` API trade-off.

### 🟢 Nit 1 — Irrelevant Verification Step in Option B & Minor Line Count Drift

- **Source**: `egm-zoom-out`, `egm-inventive-catalyst`
- **Affected Scope**: Brief lines 20, 25, 41; `.agents/scripts/verify_formal_invariants.py:31-36`; `tools/build_web_assets.py:371-376`
- **Detail**: `build_web_assets.py` scrapes `StochologyInvariants.lean` only and does not read `Vectors*.lean`. Vector module paths occupy lines 31–34 of `verify_formal_invariants.py` (lines 35–36 are `TopologyTable.lean` and `ConeGraphData.lean`), and the four `Vectors*.lean` files total 408 lines, not ~390.

---

## Per-Candidate Stage 5 Verdict

- **Candidate A**: **PRUNE all 4**, provided `MeasurementScale.lean` updates `ordinal_did_forbids_mean` to `s.allowsOp .did = false` and removes `didAllowed_iff_permitsMean` cleanly alongside `didAllowed`.
- **Candidate B**: **KEEP SEPARATE (REJECT consolidation)** of `Vectors*.lean`.
