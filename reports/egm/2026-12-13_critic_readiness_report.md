# Stages 7 & 9 Critic & Implementation Readiness Report — Lean EGM Scope Brief

Target: `reports/egm/2026-12-13_lean_egm_scope_brief.md`

---

## Overall Verdict

- **Candidate A (Prune `didAllowed`, `ReserveDynamics.new`, `crossWitnessMedian`, `mathlib_smoke`)**: **Approve pruning all 4 only after** applying the exact codebase corrections below (`ordinal_did_forbids_mean` + `didAllowed_iff_permitsMean` fix, unconditional removal of `ReserveDynamics.new`, empty `public section` / `namespace` cleanup in `StochologyMathlib.lean`, and custody + Layer-0 + oracle verification commands).
- **Candidate B (Consolidate `VectorsSchema.lean`, `VectorsStep.lean`, `VectorsAcceptDiag.lean`, `Vectors.lean`)**: **Reject / Keep Separate.** Consolidating triggers `spec_shrinking` custody escalation (`check_custody_provenance.py:508`), loses parallel `by decide` compilation units, omits `VectorsSchema` import migration (`Accept`, `StepTypes`, `Diagnose`), and retains regex coupling in `.agents/scripts/verify_formal_invariants.py`.

---

## Hidden-Consumer & Custody Verification

- `didAllowed`: Not exported by `StochologyInvariants.lean`, not referenced by Rust/TS/Python/web assets, absent from `crates/stoch-math/src/EGM.md`, **but called twice locally** in `MeasurementScale.lean` (`ordinal_did_forbids_mean` at line 33; `didAllowed_iff_permitsMean` at line 37).
- `ReserveDynamics.new`: Zero Lean/CI/web callers; omits `inI64` checks required by `ReserveDynamics.Valid` (`MathVitalDefs.lean:52-54, 229`), unlike Rust's private-field `i64` constructor (`crates/stoch-math/src/vital.rs:11-28`).
- `crossWitnessMedian`: Zero Lean/CI/web callers; wraps `crossWitnessReconcile` (`CrdtWitness.lean:321-326`) and discards `.conflicted` equivocation evidence into `.error .quorumViolation`; all six proofs target `crossWitnessReconcile`.
- `mathlib_smoke`: Zero callers anywhere (`CheckAxiomsMathlib.lean` inspects `env.constants` dynamically by namespace root).
- `Vectors*.lean`: Imported by `Stochology.lean:11-14`, re-exported by `StochologyInvariants.lean:24-26`, and parsed via four path constants in `.agents/scripts/verify_formal_invariants.py:31-34` (CI `lean` job in `.github/workflows/ci.yml:465`). `tools/build_web_assets.py` reads only `StochologyInvariants.lean`.
- **Custody tier**: Both `^formal/` and `.agents/scripts/verify_formal_invariants.py` are `tier1-invariant-core` (`custody.toml:23`), and editing `.agents/scripts/verify_formal_invariants.py` sets `spec_shrinking = True` (`check_custody_provenance.py:508-515`), requiring `>= 2` `Human-T1-Signoff` reviewers + post-patch `blind-review`.

---

## Consolidated Stage 7 & 9 Findings (`egm-design`, `egm-codebase-details`, `egm-style`)

### 🔴 Blockers

1. **Option A Step 1 breaks `MeasurementScale.lean` (`didAllowed` has 2 local theorem callers)**
   - *Fix*: Update `ordinal_did_forbids_mean` (`MeasurementScale.lean:32-34`) to `s.allowsOp .did = false ∧ s.permitsArithmeticMean = false` (`rcases h with rfl | rfl <;> decide`), delete `didAllowed_iff_permitsMean` (lines 36–38) and `didAllowed` (lines 11–14), and remove `[MeasurementScale.lean:didAllowed]` from `formal/lean/Stochology/EGM.md:52`.
2. **Candidate B triggers `spec_shrinking`, breaks `Vectors.lean` imports if executed as written, and fails YAGNI**
   - *Impact*: Pointing all 4 constants (`VECTORS_*_PATH`) to `Vectors.lean` leaves 4 reads of 1 file, `Vectors.lean:1-3` lacks `Stochology.{Accept, StepTypes, Diagnose}` (live in `VectorsSchema.lean:1-3`), merging serializes `by decide` proofs, and editing `verify_formal_invariants.py` triggers `spec_shrinking`. Reject Candidate B.
3. **Inaccurate descriptions of `ReserveDynamics.new` & `crossWitnessMedian` + unactionable `ReserveDynamics.Valid` branch**
   - *Fix*: Correct brief lines 12–13 to reflect actual code (`new` omits `inI64` so it cannot prove `Valid`; `crossWitnessMedian` wraps `crossWitnessReconcile` and drops `.conflicted`), and delete the parenthetical constructor-theorem hedge in Step 2.
4. **Missing decision outcome, approval criteria, and undefined `"Waves 1–3"` gate**
   - *Fix*: State the post-Waves 1–3 precondition explicitly and define concrete approval criteria and tier-1 custody ownership.

### 🟡 Majors

5. **`tier1-invariant-core` custody rules and verification command asymmetries**
   - Option A Step 5 omits `python3 .agents/scripts/verify_formal_invariants.py`, `check_crossrefs.py --full-report` / `check_custody_provenance.py --strict-bloat`, and `lake exe cache get` (needed only in cold CI for `lean-mathlib`, never run offline against pre-populated local `.lake/packages` without network). Option B Step 5 includes `tools/build_web_assets.py` unnecessarily.
6. **Option A Step 4 leaves empty `public section` / `namespace StochologyMathlib` block in `StochologyMathlib.lean:13-20`**
   - *Fix*: Remove lines 13–20 cleanly alongside `mathlib_smoke`, leaving `module` + `public import`s, and remove `[StochologyMathlib.lean:mathlib_smoke]` from `formal/lean-mathlib/EGM.md:14`.
7. **Option B Step 3/4 codebase gaps (if ever executed)**
   - Vector constants are `.agents/scripts/verify_formal_invariants.py:31-34` (lines 35–36 are `TopologyTable.lean` and `ConeGraphData.lean`); script uses regex/bracket parsers (no AST); `_parse_vector_row_schema` (`411-413`) and `verify_vectors_kv_lean_parity` (`487-515`) plus `Stochology/EGM.md:18` and `lean/EGM.md:13` (`Vectors*` → `Vectors`) were omitted.
8. **Terminology mismatch (`Candidate` vs `Option`), speculative `"future theorems"` rationale, and undefined project terms**
   - Standardize naming, decouple `mathlib_smoke` from domain-API framing, calibrate Rust-parity claims (no automated symbol-by-symbol check exists; `didAllowed` is not in Rust), and gloss `EGM.md`, `CRDT`, `Lake`, `Mathlib`, `.kv`.

### 🟢 Nits

9. Line count across the four `Vectors*.lean` files is `408` lines (`173 + 91 + 97 + 47`), not `~390`; drop hardcoded line numbers `31–36` in favor of constant names.
