## Paraphrase of Feature Spec

**How the existing system works, per this document:** Two Lean 4 packages (`formal/lean/` and `formal/lean-mathlib/`) contain formal definitions and proofs whose public declarations are documented in directory-level `EGM.md` contract files. Four documented symbols (`didAllowed`, `ReserveDynamics.new`, `crossWitnessMedian`, and `mathlib_smoke`) currently have zero callers across the Lean packages, Rust crates, TypeScript adapters, Python scripts, or web build tools. Separately, conformance vector schemas, rows, and proofs under `formal/lean/Stochology/` are split across four modules (`VectorsSchema.lean`, `VectorsStep.lean`, `VectorsAcceptDiag.lean`, and `Vectors.lean`) totaling ~390 lines, and `.agents/scripts/verify_formal_invariants.py` hardcodes all four paths to parse the Lean tables and cross-check them against `crates/stoch-core/vectors.kv`.

**What this proposes:** Following a Lean 4 slimming audit, the brief evaluates two deferred cleanup options to consider after "Waves 1–3" finish. Candidate A removes the four zero-caller symbols and their `EGM.md` entries to shrink the exported API and maintenance burden, at the risk of losing vocabulary parity with Rust/specification terms or future theorem helpers. Candidate B merges the four `Vectors*.lean` modules into a single `Vectors.lean` file to reduce module overhead, which requires updating `.agents/scripts/verify_formal_invariants.py` in lockstep and giving up separate Lake incremental compilation units for step/seal versus accept/diagnose vectors.

## Paraphrase of Detailed Implementation Plan

**How the existing system works, per this document:** `formal/lean/Stochology/EGM.md` and `formal/lean-mathlib/EGM.md` track symbol anchors (such as `[MeasurementScale.lean:didAllowed]`), while `formal/lean/EGM.md` and `formal/EGM.md` also track module counts and anchor filenames. The package imports the vector modules through `formal/lean/Stochology.lean`, axiom checks live in `CheckAxioms.lean` and `CheckAxiomsMathlib.lean`, and `.agents/scripts/verify_formal_invariants.py` reads the four vector paths via constants on lines 31–36 (`VECTORS_SCHEMA_PATH`, `VECTORS_STEP_PATH`, `VECTORS_ACCEPT_DIAG_PATH`, `VECTORS_BARREL_PATH`).

**What this proposes:** If Option A is approved, delete the four symbols from their Lean files (or verify whether `ReserveDynamics.Valid` needs a proof-level constructor theorem instead of `ReserveDynamics.new`), remove their anchor entries from the two package `EGM.md` files, and run `lake build --wfail` plus `lake env lean` on `CheckAxioms.lean` and `CheckAxiomsMathlib.lean`. If Option B is approved, merge `VectorsSchema.lean`, `VectorsStep.lean`, and `VectorsAcceptDiag.lean` into `Vectors.lean` under `namespace Stochology`, delete those three files and remove their imports from `Stochology.lean`, point all four path constants in `verify_formal_invariants.py` to `LEAN_DIR / "Vectors.lean"`, update module counts and anchors across three `EGM.md` files, and run the Lean build/axiom check, `verify_formal_invariants.py`, and `tools/build_web_assets.py`.

## Findings

1. **🔴 Blocker — Missing evaluation outcome, approval criteria, and undefined "Waves 1–3" prerequisite**
   - **Affected Scope:** Goal and Scope (line 6); Option A / Option B headings (lines 29, 36)
   - **Discrepancy Description & Rationale:** Line 6 states the brief *"evaluates whether to execute either or both changes after Waves 1–3 complete"*, and lines 29 and 36 label the execution plans *"(If Approved)"*. However, "Waves 1–3" is never defined or linked, so a new reader cannot tell what prerequisites must finish before acting. Moreover, the brief never reaches a recommendation or states any decision criteria or approver role to resolve the design tension in line 16, leaving the implementation plan unactionable.

2. **🔴 Blocker — Unresolved conditional branch inside Option A Step 2 (`ReserveDynamics.Valid`)**
   - **Affected Scope:** Option A Execution Steps, Step 2 (line 31)
   - **Discrepancy Description & Rationale:** Step 2 instructs: *"Remove `ReserveDynamics.new` from `formal/lean/Stochology/MathVitalDefs.lean` (or verify whether `ReserveDynamics.Valid` needs a proof-level constructor theorem instead)"*. Neither `ReserveDynamics.Valid` nor how to decide whether it needs a proof-level constructor theorem is explained anywhere in the brief. If it *does* need one, the plan gives no naming, signature, or `EGM.md` update instructions, making Step 2 ambiguous to execute.

3. **🔴 Blocker — Contradictory description of `crossWitnessMedian` as a wrapper around `listMin`**
   - **Affected Scope:** Candidate A, item 3 (line 13)
   - **Discrepancy Description & Rationale:** Line 13 describes `crossWitnessMedian` as a *"median wrapper around `listMin` for reconciled witness readings."* Mathematically, a median and a minimum (`listMin`) are distinct aggregations. Without explaining what `listMin` or "reconciled witness readings" do here, a reader cannot tell whether this is a typo in the brief, a misnamed Lean function, or a domain-specific convention, making it impossible to judge whether removing it is safe.

4. **🟡 Major — Undefined `EGM.md` contract system, anchor syntax, and unintroduced `EGM.md` files**
   - **Affected Scope:** Lines 6, 8–14, 16, 30–33, 40
   - **Discrepancy Description & Rationale:** `EGM.md` is treated as a formal contract with `"interface sections"`, bracketed anchors (`[MeasurementScale.lean:didAllowed]`), and `"module counts"`, yet the brief never defines what `EGM` stands for, what schema `EGM.md` uses, or what tool checks it. Furthermore, Option B Step 4 (line 40) requires updating `formal/lean/EGM.md` and `formal/EGM.md`, neither of which was mentioned in the Feature Spec.

5. **🟡 Major — Ambiguous refactoring of `verify_formal_invariants.py` path constants**
   - **Affected Scope:** Candidate B (line 25); Option B Execution Steps, Step 3 (line 39)
   - **Discrepancy Description & Rationale:** Step 3 instructs pointing four separate constants (`VECTORS_SCHEMA_PATH`, `VECTORS_STEP_PATH`, `VECTORS_ACCEPT_DIAG_PATH`, `VECTORS_BARREL_PATH`) to `LEAN_DIR / "Vectors.lean"`. `LEAN_DIR` is undefined, and it is unclear how the `"regex/AST readers"` work: if four readers still iterate over those four constants, pointing all four to one file could either run redundant/conflicting parses or break file-specific regex assumptions. The brief does not explain why the four constants are kept instead of unified.

6. **🟡 Major — Unverified import, namespace, and scope effects in Option B Steps 1–2**
   - **Affected Scope:** Candidate B (line 23); Option B Execution Steps, Steps 1–2 (lines 37–38)
   - **Discrepancy Description & Rationale:** Step 2 introduces `formal/lean/Stochology.lean` for the first time without explaining its role in the Feature Spec. More importantly, merging three separate modules into `Vectors.lean` inside `namespace Stochology` does not address whether any modules *other than* `Stochology.lean` import `VectorsSchema`, `VectorsStep`, or `VectorsAcceptDiag`, nor whether the three source files carry different `open` statements, imports, or private/helper symbol collisions when combined.

7. **🟡 Major — Unexplained and asymmetric verification commands (`CheckAxioms*.lean`, `tools/build_web_assets.py`)**
   - **Affected Scope:** Option A Step 5 (line 34); Option B Step 5 (line 41)
   - **Discrepancy Description & Rationale:** Both execution plans introduce `CheckAxioms.lean`, `CheckAxiomsMathlib.lean`, and `tools/build_web_assets.py` without introducing them in the Feature Spec or explaining what they validate. Two asymmetries stand out: (a) Option B runs `tools/build_web_assets.py` while Option A does not, even though line 9 cites `"web build tools"` as a potential caller category; (b) Option A omits `verify_formal_invariants.py` (leaving unclear whether it checks `EGM.md` or those four symbols), and Option B omits `CheckAxiomsMathlib.lean` without stating that `formal/lean-mathlib/` has no dependency on `Vectors*.lean`. Neither plan lists a check for `EGM.md` anchor/count consistency.

8. **🟡 Major — Undefined project/domain terms and unclear cross-language "caller" claim**
   - **Affected Scope:** Lines 9, 11–13, 20–25
   - **Discrepancy Description & Rationale:** Multiple domain-specific terms and acronyms appear without inline definition or documentation links: `CRDT` (`CrdtWitness`), `didAllowed` / `interval-level` / `ScaleKind.allowsOp`, `MathVital` / `ReserveDynamics`, `Step`/`Seal`/`Accept`/`Diagnose` vector rows (`VectorRow`, `check*Row`), and `crates/stoch-core/vectors.kv` (including `.kv` format). Additionally, line 9 asserts that Rust crates, TypeScript adapters, Python scripts, and web build tools have `"zero callers"` of Lean 4 declarations without explaining how non-Lean tools could call Lean symbols (e.g., via name matching, codegen, or documentation references) or how zero-caller status was verified.

9. **🟡 Major — Conflicting rationale on `didAllowed` and missing rationale on `mathlib_smoke`**
   - **Affected Scope:** Candidate A (lines 11, 14, 16)
   - **Discrepancy Description & Rationale:** Line 11 states `didAllowed` is *"duplicated in intent by `ScaleKind.allowsOp`"*, yet line 16 argues removing `didAllowed` risks *"API drift"* and losing Rust/spec vocabulary—without explaining why two duplicate predicates would not themselves cause drift. Conversely, `mathlib_smoke` (line 14) is omitted from the design tension altogether, with no explanation of whether `lake build` in `formal/lean-mathlib/` already makes a dedicated `True := trivial` smoke theorem obsolete or if anything in CI expects it.

10. **🟢 Nit — Undefined Lean/tooling terms (`Lake`, `Mathlib`, `AST`, `BARREL`, `API`)**
    - **Affected Scope:** Lines 6, 14, 16, 25, 34, 39, 41
    - **Discrepancy Description & Rationale:** `Lake` (Lean 4's build tool/package manager), `Mathlib` (Lean's community math library, and why `formal/lean/` vs `formal/lean-mathlib/` are separated), `AST` (Abstract Syntax Tree), `BARREL` (`VECTORS_BARREL_PATH`), and what constitutes the `"exported Lean API"` (Lean visibility vs `EGM.md` listing) are used without brief inline glosses or links for readers unfamiliar with Lean 4 or this codebase's conventions.

11. **🟢 Nit — Terminology mismatch (`Candidate A/B` vs `Option A/B`) and fragile line-number reference**
    - **Affected Scope:** Lines 8, 18, 25, 29, 36, 39
    - **Discrepancy Description & Rationale:** The Feature Spec refers to `Candidate A` and `Candidate B`, while the Detailed Implementation Plan switches to `Option A` and `Option B`. Also, `.agents/scripts/verify_formal_invariants.py (lines 31–36)` cites exact line numbers, which can silently go stale before `"Waves 1–3"` complete; naming the four constants (as done in line 39) is sufficient without hardcoding line numbers in the spec.
