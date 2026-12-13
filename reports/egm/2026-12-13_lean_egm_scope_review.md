# Consolidated EGM Goldfish Review — Lean 4 Scope Brief

Target: `reports/egm/2026-12-13_lean_egm_scope_brief.md`
Stage Reports:

- Stage 5 (Zoom Out + Inventive Catalyst): `reports/egm/2026-12-13_zoom_out_report.md`
- Stage 6 (Comprehension): `reports/egm/2026-12-13_comprehension_report.md`
- Stages 7 & 9 (Critic + Codebase Details + Style): `reports/egm/2026-12-13_critic_readiness_report.md`

---

## Critique First: Executive Decision Summary

The brief misstates actual behavior for three of the four symbols in Candidate A and proposes a net-harmful consolidation in Candidate B. Based on independent codebase checks across all six Goldfish personas (`egm-zoom-out`, `egm-inventive-catalyst`, `egm-comprehension`, `egm-design`, `egm-codebase-details`, `egm-style`):

| Item | Goldfish Verdict | Exact Prerequisite / Rationale |
|---|---|---|
| **Candidate A.1 — `MeasurementScale.didAllowed`** | **PRUNE (with caller fix)** | Not zero-caller: `ordinal_did_forbids_mean` (`MeasurementScale.lean:33`) and `didAllowed_iff_permitsMean` (`MeasurementScale.lean:37`) call it locally. Update `ordinal_did_forbids_mean` to assert `s.allowsOp .did = false ∧ s.permitsArithmeticMean = false`, delete `didAllowed_iff_permitsMean` and `didAllowed`, and drop `[MeasurementScale.lean:didAllowed]` from `formal/lean/Stochology/EGM.md:52`. |
| **Candidate A.2 — `MathVitalDefs.ReserveDynamics.new`** | **PRUNE** | Omits `inI64` bounds required by `ReserveDynamics.Valid` (`MathVitalDefs.lean:52-59`), cannot prove `Valid`, has zero callers/proofs, and Rust only needed `::new` because Rust struct fields are private. Delete `ReserveDynamics.new` and its `EGM.md:50` anchor. |
| **Candidate A.3 — `CrdtWitness.crossWitnessMedian`** | **PRUNE** | Does not wrap `listMin`; wraps `crossWitnessReconcile` (`CrdtWitness.lean:304-326`) and discards `.conflicted` equivocation evidence into `.error .quorumViolation`. Zero callers/theorems. Delete `crossWitnessMedian` and its `EGM.md:35` anchor. |
| **Candidate A.4 — `StochologyMathlib.mathlib_smoke`** | **PRUNE** | Obsolete toolchain bring-up theorem (`True := trivial`). Delete lines 13–20 (`public section`, `namespace StochologyMathlib`, and `mathlib_smoke`) in `formal/lean-mathlib/StochologyMathlib.lean` and drop `[StochologyMathlib.lean:mathlib_smoke]` in `formal/lean-mathlib/EGM.md:14`. |
| **Candidate B — Merge `Vectors*.lean` (`408` lines)** | **KEEP SEPARATE (REJECT)** | Merging removes only 3 of 45 modules while serializing `by decide` compilation units, mixing schema with data literals, omitting `Stochology.{Accept, StepTypes, Diagnose}` imports from `VectorsSchema.lean`, retaining regex coupling in `.agents/scripts/verify_formal_invariants.py`, and triggering `spec_shrinking` custody escalation (`check_custody_provenance.py:508`). |

---

## Consolidated Action Items by Priority

### 🔴 Blockers (Must Fix Before Executing Any Candidate A/B Edits)

1. **Fix `didAllowed` caller breakage (`MeasurementScale.lean:12-38`)**
   - Update `ordinal_did_forbids_mean` onto `ScaleKind.allowsOp .did` and `ScaleKind.permitsArithmeticMean`; delete `didAllowed_iff_permitsMean` alongside `didAllowed` and `[MeasurementScale.lean:didAllowed]` (`formal/lean/Stochology/EGM.md:52`).
2. **Reject Candidate B (`Vectors*.lean` consolidation) — preserve 4-file split**
   - Avoids `spec_shrinking` escalation on `.agents/scripts/verify_formal_invariants.py` (`check_custody_provenance.py:508`), avoids serializing `VectorsStep` + `VectorsAcceptDiag` `by decide` proofs, and avoids 3-file `EGM.md` + `Stochology.lean` churn. (If oracle coupling is ever revisited, use layout-independent discovery or a Lean `#eval` export rather than merging source files.)
3. **Correct `ReserveDynamics.new` & `crossWitnessMedian` specs and close the `Valid` branch**
   - Unconditionally prune `ReserveDynamics.new` (it cannot witness `ReserveDynamics.Valid` without `inI64` checks) and `crossWitnessMedian` (which converts `.conflicted` to `.error .quorumViolation`).
4. **Define prerequisite completion (`Waves 1–3`) and custody/approval rules**
   - Anchor execution explicitly after Waves 1–3 and under `tier1-invariant-core` custody (`custody.toml:23`: `Human-T1-Signoff`, Layer-0 gauntlet, and post-patch `blind-review`).

### 🟡 Majors (Documentation, Readiness & Verification Hygiene)

5. **Fix `StochologyMathlib.lean` cleanup & verification matrix**
   - Remove empty `public section` / `namespace StochologyMathlib` scaffolding (lines 13–20) when pruning `mathlib_smoke`.
   - Include `python3 .agents/scripts/verify_formal_invariants.py`, `python3 .github/checks/structure.py`, and Layer-0 crossref/custody checks in Candidate A verification; drop irrelevant `tools/build_web_assets.py` from vector-file checks (it scrapes only `StochologyInvariants.lean`).
6. **Decouple `mathlib_smoke` rationale & calibrate Rust-parity claims**
   - Remove speculative `"future theorems"` / `"1:1 Rust parity"` arguments (`didAllowed` has no Rust counterpart and duplicates `allowsOp .did` / `permitsArithmeticMean`).
7. **Fix brief terminology (`Candidate` vs `Option`) and define contract jargon**
   - Standardize on one term across Spec and Plan, split Candidate A from Candidate B, and define `EGM.md`, `CRDT`, `Lake`, `Mathlib`, `.kv`, and how cross-language checks work.

### 🟢 Nits

8. Correct `.agents/scripts/verify_formal_invariants.py` vector path range to lines `31–34` (lines `35–36` are `TopologyTable.lean` and `ConeGraphData.lean`), correct total `Vectors*.lean` line count to `408`, and drop fragile line numbers from execution steps.

---

## Traceability Matrix

| Consolidated Item | Stage 5 (`Zoom Out` + `Catalyst`) | Stage 6 (`Comprehension`) | Stage 7 (`Design Critic`) | Stage 9 (`Codebase Details`) | Style (`egm-style`) |
|---|---|---|---|---|---|
| **#1 `didAllowed` callers** | Blocker 1 / Catalyst #1 | — | Blocker 1 | Blocker 1 | Blocker 1 |
| **#2 Reject Candidate B (`Vectors*.lean`)** | Blocker 2 / Catalyst #4 | Majors #5, #6 | Blocker 2 | Blocker 2, Majors #3, #4 | Major #8, #9 |
| **#3 `ReserveDynamics.new` & `crossWitnessMedian`** | Majors #1, #2 / Catalyst #2, #3 | Blockers #2, #3 | Blocker 3 | Major #1, Nit #1 | Blockers #2, #4 |
| **#4 Prerequisites & custody gate** | — | Blocker #1 | Majors #1, #2 | — | Blocker #3 |
| **#5 `StochologyMathlib.lean` & verify suite** | Catalyst #5, Nit #1 | Major #7 | Major #1 | Major #2 | Major #7, #8 |
| **#6 Calibrate parity & decouple `mathlib_smoke`** | Major #3 / Catalyst #5 | Major #9 | Major #2 | — | Major #6 |
| **#7 Terminology & contract definitions** | — | Majors #4, #8, Nits #10, #11 | Nit #1 | — | Majors #5, #10, #11, Nit #13 |
| **#8 Line numbers & LOC count** | Nit #1 | Nit #11 | Nit #1 | Major #3, Nit #1 | Major #7, Nit #12 |
