# Review Report -- FWER Tied Bottleneck Set, Core-Lean-TS Parity, and Mathematical Chart Monotonicity

- **Specialist:** `logic-systems`
- **Date (UTC/Local):** `2026-12-13 20:02 UTC`
- **Target File(s):** `adapters/ts/EGM.md`, `adapters/ts/adapter.test.ts`, `adapters/ts/adapter.ts`, `crates/host-workspace/stoch-proptest/tests/properties.rs`, `crates/stoch-core/EGM.md`, `crates/stoch-core/src/EGM.md`, `crates/stoch-core/src/diagnose.rs`, `crates/stoch-core/src/lib.rs`, `crates/stoch-core/tests/separation.rs`, `formal/lean/Stochology/Diagnose.lean`, `formal/lean/Stochology/EGM.md`, `formal/lean/Stochology/MeasurementScale.lean`, `book-src/41-the-triad-and-the-minimum.md`, `book-src/50-methodological-families-reflexivity.md`, `book-src/57-s2-r2-formal-governance-exposure.md`, `book-src/65-s3-r5-living-pure-epistemic.md`, `book-src/68-s4-r3-clinical-vital-exposure.md`, `book-src/70-s4-r5-clinical-pure-epistemic.md`, `book-src/89-curvature-of-the-flight-path.md`, `book-src/appendix-a-mathematics.md`
- **Leontief Verdict:** `CLEAN`

## Audited Central Thesis

Across branches `swarm-core-fwer-dev-37254420` (`59d61ce837271c6224fee0d01ebba66ffda7b013`) and `swarm-prose-patcher-fafb1566` (`0a313a35ef80cca560f5a830c0093558905a43a3`, `3aa9281ff1e3753fc59138e8b62b71b95d386e66`), the `Book -> Core` extension for tied bottleneck sets and simultaneous FWER bands (`AxisMask`, `binding_mask`, `binding_set_within`) preserves exact parity across Rust (`#![no_std]`, zero `unsafe`, zero float), Lean 4 (zero `sorryAx`), TypeScript WASM adapter (unchanged 56-byte `DiagnosisOut` at `ABI_VERSION = 1`), and manuscript mathematics (`B(delta_FWER)`, strict upper-branch monotonicity of `phi_a`, and anti-pseudoscience Regime II exclusions).

## Findings

No verified defects within this specialist's scope; none found.

## Verification & Counterexamples

- **Code and Formal Target Coverage (`59d61ce8`):**
  - `crates/stoch-core/src/diagnose.rs:29`: verified `AxisMask(u8)` (`EPI = 1`, `VITAL = 2`, `GOV = 4`, `empty`, `from_bits`, `bits`, `contains`, `count`, `is_empty`, `is_tied`), `Diagnosis.binding_mask`, `DiagnosisView.binding_mask`, `DiagnosisView::binding_set_within` (`ScaleOverflow` outside `0..=MAX_ABS`, `checked_add`, step-0 `CD-2` empty mask, skipping `Vital` on `absorbed`), and unit tests at `crates/stoch-core/src/diagnose.rs:784`.
  - `crates/stoch-core/src/lib.rs:92` and `crates/stoch-core/src/lib.rs:136`: verified updated doctest fixture and `AxisMask` re-export.
  - `crates/stoch-core/tests/separation.rs:371`: verified updated 9-private-field guard on `Diagnosis`.
  - `crates/host-workspace/stoch-proptest/tests/properties.rs:1132`: verified `prop_diagnose_binding_mask_and_fwer_band` across random trajectories, FWER monotonicity, `absorbed` Vital exclusion, step-0 absorption, and `theta_basin` non-interference.
  - `crates/stoch-core/EGM.md:9` and `crates/stoch-core/src/EGM.md:26`, `crates/stoch-core/src/EGM.md:41`: verified contract symbols and invariants match `diagnose.rs`.
  - `formal/lean/Stochology/Diagnose.lean:16`, `formal/lean/Stochology/Diagnose.lean:45`, `formal/lean/Stochology/Diagnose.lean:225`: verified `bindingMask`, `bindingSetWithin`, `theta_basin_non_interference`, and all five theorems (`absorbed_never_sets_vital_in_bindingMask`, `step0_absorption_bindingMask_zero`, `bindingMask_zero_iff_bindingAxis_none`, `bindingSetWithin_zero_eq_bindingMask`, `bindingSetWithin_monotone`).
  - `formal/lean/Stochology/MeasurementScale.lean:169` and `formal/lean/Stochology/EGM.md:13`, `formal/lean/Stochology/EGM.md:67`: verified projection update and contract sync.
  - `adapters/ts/adapter.ts:99`, `adapters/ts/adapter.ts:318`, `adapters/ts/adapter.ts:391`, `adapters/ts/adapter.ts:671`: verified 56-byte `DiagnosisOut` wire layout preserved (`ABI_VERSION = 1`), derived `bindingMask: number`, and `bindingSetWithin(d, fwerBand)` checking `bigint` and `0n..=MAX_ABS`.
  - `adapters/ts/adapter.test.ts:242`, `adapters/ts/adapter.test.ts:257` and `adapters/ts/EGM.md:9`, `adapters/ts/EGM.md:28`: verified FWER/tie/absorption/error tests and EGM contract alignment.
- **Manuscript Math Target Coverage (`0a313a35`, `3aa9281f`):**
  - `book-src/41-the-triad-and-the-minimum.md:245`, `book-src/41-the-triad-and-the-minimum.md:291`, `book-src/41-the-triad-and-the-minimum.md:349`: verified `B(delta_FWER)` and explicit `Regime II` exclusion on `VUS` (`pi_i = 1`), asymmetric `Both`, out-of-AD, and unconfirmed *in silico* inputs.
  - `book-src/50-methodological-families-reflexivity.md:277`, `book-src/50-methodological-families-reflexivity.md:362`, `book-src/50-methodological-families-reflexivity.md:366`: verified `Brake 4` anti-shielding, finite non-self-extending sunset, and pre-registered `N_narrow,max` cap in `F_4`.
  - `book-src/57-s2-r2-formal-governance-exposure.md:42`, `book-src/65-s3-r5-living-pure-epistemic.md:38`, `book-src/68-s4-r3-clinical-vital-exposure.md:27`, `book-src/70-s4-r5-clinical-pure-epistemic.md:36`: verified metrological stratification, non-commutative pre-seal manifest rule, Mendelian locus-detection boundary, and zero prohibited apparatus tokens (`AGENTS.md` §IV).
  - `book-src/89-curvature-of-the-flight-path.md:95`, `book-src/89-curvature-of-the-flight-path.md:101`, `book-src/89-curvature-of-the-flight-path.md:109` and `book-src/appendix-a-mathematics.md:284`: verified synthetic analytical illustration labels, `B(delta_FWER)` parity, and strict upper-branch monotonicity `lim_{s->inf} phi_a(s) = 1`.
- **Commands Executed (`code` + `math`):**
  - `cargo test` -> exit `0` (`27` proptests passed in `stoch-proptest`, all workspace unit, integration, and doc tests passed). Executed `--offline` on both root workspace and `crates/host-workspace/Cargo.toml`.
  - `lake --dir=formal/lean build --wfail` (`85` jobs) and `lake --dir=formal/lean env lean formal/lean/CheckAxioms.lean` -> exit `0` (`Audited 3546 theorems and 2605 defs: zero sorryAx, zero custom axioms`).
  - `python3 .agents/scripts/verify_formal_invariants.py` -> exit `0` (`5/5` parity suites PASS) and `python3 .agents/scripts/check_symbolic_math.py` -> exit `0` (`13/13` proofs PASS).
  - `node --test adapters/ts/adapter.test.ts adapters/ts/web_security.test.mjs` -> exit `0` (`34` passed), `node adapters/ts/mutation.mjs` -> exit `0` (`14` of `14` caught), `python3 .github/checks/wasm_gates.py` -> exit `0` (`11` decided, `0` failed).
  - `python3 .github/checks/structure.py`, `python3 .agents/scripts/check_notation.py`, `python3 .agents/scripts/check_style_and_citations.py`, `python3 .agents/scripts/check_crossrefs.py` -> exit `0`.

## Reviewer Independence Disclosure

This review was conducted independently in strictly read-only Review Mode by `rigor-verifier` on isolated worktree commits `59d61ce837271c6224fee0d01ebba66ffda7b013`, `0a313a35ef80cca560f5a830c0093558905a43a3`, and `3aa9281ff1e3753fc59138e8b62b71b95d386e66` without modifying any manuscript, Rust, Lean, or adapter source files.
