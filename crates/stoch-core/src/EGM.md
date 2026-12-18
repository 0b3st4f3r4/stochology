# stoch-core/src

## Overview

Dependency-free `#![no_std]` deterministic formal core of Stochology (`[../Cargo.toml:package]`). Defines sealed domain types, fixed-point millionths scalars (`SCALE = 1_000_000`), the three canonical operators (`step`, `accept` / `accept_sentence`, `diagnose`), and the compile-time SHA-256 integrity digest over `../vectors.kv`.

## Interface

- `[lib.rs:SCALE]`, `[lib.rs:MAX_ABS]`, `[lib.rs:EXTENT_NOT_PROVIDED]`: Fixed-point scalar `1_000_000`, bound `1_000_000_000`, and extent sentinel `-1`.
- `[lib.rs:Error]`: `pub enum Error` (`AggregateForbidden`, `BoundsInverted`, `CapacityNonPositive`, `ReserveNegative`, `ScaleOverflow`, `ExtentMissing`, `TapeUnsealed`, `AxisUnguarded`, `ProbeUnderflow`, `BoundaryUnlicensed`, `SitePropositionMismatch`, `AbiMismatch`) with `Error::code(self) -> i32` (`-1..=-12`).
- `[lib.rs:Score]`: `pub enum Score { Present(i64), Missing }` with `value` and `is_present`.
- `[lib.rs:Axis]`, `[lib.rs:Site]`, `[lib.rs:Proposition]`, `[lib.rs:Constraint]`, `[lib.rs:HaltCause]`: Circuit enums (`Epistemic`/`Vital`/`Governance`, `T1..=T7`, `P1Epistemic..=P3Governance`, `VitalFloor`/`GovernanceFloor`, 5 `HaltCause` variants) with wire `code()` and `from_code()`/`axis()` helpers.
- `[lib.rs:MissingSlot]`: `pub struct MissingSlot(u8)` with `T1`, `T5`, `T7`, `new`, `get`, and `site`.
- `[lib.rs:ControlTape]`, `[lib.rs:ContingencyTape]`: `ControlTape { Attested, Unattested }` and sealed `ContingencyTape` (`new`, `seal`).
- `[lib.rs:SevenReadings]`, `[lib.rs:Instrument]`, `[lib.rs:Guards]`: Guard readings (`[i64; 7]`, `at(Site)`) and `Instrument { Sealed(SevenReadings), Incomplete(MissingSlot) }` with `is_sealed`.
- `[lib.rs:Bounds]`, `[lib.rs:Capacity]`, `[lib.rs:Thresholds]`, `[lib.rs:Params]` (`reversible`, `divisible`, `linear`, `externally_verified_reversible`, `with_d_rev`, `with_divisible`, `with_linear`, `with_externally_verified_reversible`, `satisfies_d_rev`), `[lib.rs:State]`: Input structures and sealed `State` (`State::seal`, `State::lethal_omission`).
- `[lib.rs:ActionSet]`, `[lib.rs:Regime]`: `ActionSet { External, InwardOnly, None }` and `Regime` (`BufferedAction`, `ReversibleFractionalProbe`, `InwardAction`, `Quarantine`, `AlgedonicHalt`, `NoAction`) with `tag`, `permitted`, `constraint`, `cause`, `missing`, and `fraction`.
- `[lib.rs:VECTORS_DATA_ROWS]`, `[lib.rs:VECTORS_FILE]`, `[lib.rs:VECTORS_BYTES]`, `[lib.rs:VECTORS_SHA256]`, `[lib.rs:VECTORS_SHA256_HEX]`, `[lib.rs:vectors_hash]`, `[lib.rs:vectors_hash_hex]`: Embedded `../vectors.kv` metadata (`60` rows) and SHA-256 constants/accessors backed by `[sha256.rs:digest]` and `[sha256.rs:hex]`.
- `[step.rs:probe_fraction]`: `pub fn probe_fraction(bounds: Bounds, c: i64) -> Result<i64, Error>`.
- `[step.rs:step]`: `pub fn step(s: &State) -> Result<Regime, Error>` (re-exported in `lib.rs`); `[step.rs:step_with_impasse]`: `pub fn step_with_impasse(s: &State) -> Result<(Regime, bool), Error>` (re-exported in `lib.rs`).
- `[accept.rs:Assessment]`, `[accept.rs:AxisReading]`, `[accept.rs:AxialReadings]`, `[accept.rs:Budget]`, `[accept.rs:Declared]`, `[accept.rs:Sentence]`, `[accept.rs:Transcript]`: Acceptance inputs and `Transcript::seal(sentence: Sentence) -> Result<Transcript, Error>`.
- `[accept.rs:UnparsableReason]`, `[accept.rs:Verdict]`: `UnparsableReason` (`Skeleton`, `AxialCoverage`, `MarginMissing`, `BudgetExceeded`, `CounterInductiveReopen`, wire codes `1..=5`) and `Verdict` (`Interior`, `Boundary`, `Collapse`, `Unparsable`, wire tags `0..=3`) with `tag`, `site`, `reason`.
- `[accept.rs:accept]`, `[accept.rs:accept_sentence]`: `pub fn accept(transcript: &Transcript) -> Result<Verdict, Error>` and `pub fn accept_sentence(transcripts: &[Transcript]) -> Result<Verdict, Error>`.
- `[diagnose.rs:StepReading]`, `[diagnose.rs:Trajectory]`: Per-step trajectory reading and borrowed `Trajectory::seal(steps: &[StepReading])` (`len`, `is_empty`).
- `[diagnose.rs:DiagnosisFold]`: Stack-allocated streaming fold accumulator (`new`, `default`, `push`, `finish`), re-exported in `lib.rs`.
- `[diagnose.rs:AxisMask]`: `pub struct AxisMask(u8)` with `EPI = 1`, `VITAL = 2`, `GOV = 4`, `empty()`, `from_bits(u8)`, `bits()`, `contains(Axis)`, `count()`, `is_empty()`, and `is_tied()`, re-exported in `lib.rs`.
- `[diagnose.rs:Diagnosis]`, `[diagnose.rs:DiagnosisView]`, `[diagnose.rs:diagnose]`: `diagnose(&Trajectory<'_>) -> Diagnosis`, `Diagnosis::observe(&self) -> DiagnosisView` (including `binding_mask: AxisMask`), and `DiagnosisView::binding_set_within(&self, fwer_band: i64) -> Result<AxisMask, Error>`.

## Invariants

- `[lib.rs:#![no_std]]`: Zero dependencies, `#![no_std]` (except tests), `#![deny(unsafe_code)]`, `#![deny(missing_docs)]`, `#![deny(clippy::float_arithmetic)]`, and `#![forbid(clippy::cast_possible_truncation)]`.
- `[lib.rs:State::seal]`: Sole constructor for private-field `State`; enforces 7 ordered checks: `ControlTape::Attested` (`TapeUnsealed`), `bounds.l != EXTENT_NOT_PROVIDED` (`ExtentMissing`), bounds/capacity/params in `-MAX_ABS..=MAX_ABS` (`ScaleOverflow`), `bounds.l <= bounds.u` (`BoundsInverted`), `capacity.c > 0` (`CapacityNonPositive`), `capacity.r >= 0` (`ReserveNegative`), and sealed guard margins in `0..=SCALE` (`ScaleOverflow`).
- `[lib.rs:MissingSlot::new]` & `[lib.rs:Site::axis]`: Restrict slots to `1..=7` and partition `T1..=T3 -> Epistemic`, `T4..=T5 -> Vital`, `T6..=T7 -> Governance`.
- `[lib.rs:Regime::permitted]`: Maps `BufferedAction` and `ReversibleFractionalProbe` to `External`; `InwardAction`, `Quarantine`, and `AlgedonicHalt` to `InwardOnly`; and `NoAction` to `None`.
- `[step.rs:probe_fraction]`: Enforces `L < C < U`, checked arithmetic, and positive scaled fraction `((u - c) * SCALE) / (u - l)` in `1..=SCALE - 1` (plus `#[cfg(kani)] mod kani_proofs`).
- `[step.rs:step]`: Enforces fixed precedence: missing/negative clocks -> `AlgedonicHalt(GovernanceChannel)` if `gov_corrupt` else `Quarantine(T5)`; `tts <= ttr_eff` -> `AlgedonicHalt(SurvivalAndGovernance | SurvivalLatency)`; `gov_corrupt` -> `AlgedonicHalt(GovernanceChannel)`; `Instrument::Incomplete(slot)` -> `Quarantine(slot)`; `reopen_sealed` -> `Quarantine(T1)`; `vital_floor_breached` / `gov_floor_breached` -> `InwardAction`; `basin_unverified` -> `Quarantine(T7)`; `lethal_omission` -> `AlgedonicHalt(LethalOmissionImpasse)`; Q3 bounds vs `capacity.c` -> `BufferedAction`, `ReversibleFractionalProbe` (strictly gated on full conjunctive `[lib.rs:Params::satisfies_d_rev]`: `reversible && divisible && linear && externally_verified_reversible`) / `AlgedonicHalt(IrreversibleProbeRefused)`, `NoAction`, or `Err(BoundsInverted)`. `[step.rs:step_with_impasse]` co-flags `s.params.lethal_omission` alongside Step 1–3 stops while leaving `step()`'s single-tag ABI unchanged.
- `[accept.rs:Transcript::seal]`: Sole constructor for `Transcript`; rejects `bounds.l == EXTENT_NOT_PROVIDED`, values outside `[-MAX_ABS, MAX_ABS]`, and `Score::Present` outside `0..=SCALE`.
- `[accept.rs:check_structural_stages]`: Checks `proposition.axis() == site.axis()` (`Err(SitePropositionMismatch)`) before Stage 1 (`ControlTape::Attested`, `l <= u`, `c > 0`, `r >= 0`, `band_width > 0` -> `Skeleton`; `elapsed <= limit` -> `BudgetExceeded`; `!reopen_sealed` -> `CounterInductiveReopen`), Stage 2 (non-zero readings on all 3 axes -> `AxialCoverage`), and Stage 3 (present weakest score on all 3 axes -> `MarginMissing`).
- `[accept.rs:judge_stages_4_5]`: Computes `min(epi, vital, gov)` without reading `Transcript.contingency`; below `accept_threshold` requires declared `proposition`, `site`, `step` and `site_attains_the_fold` for `Collapse`; inside `[accept_threshold, accept_threshold + band_width)` requires `site` attaining the fold for `Boundary`; otherwise `Interior`.
- `[accept.rs:accept_sentence]`: Empty slice returns `Unparsable(Skeleton)`; Pass 1 checks `check_structural_stages` across all transcripts before Pass 2 runs `judge_stages_4_5` sequentially, halting on first `Unparsable`/`Collapse` or returning minimum-margin `Boundary` (earliest on ties) or `Interior`.
- `[diagnose.rs:Diagnosis]`, `[diagnose.rs:DiagnosisFold]`, `[diagnose.rs:AxisMask]`, & `[diagnose.rs:diagnose]`: `Diagnosis` exposes no constructor, `Debug`, `Deref`, `Serialize`, or conversion back to `State`/`Regime`/`ActionSet`; `[diagnose.rs:DiagnosisFold::push]` folds `s_epi`, `s_gov`, and `theta_basin` via `AxisFold` (min across `Score::Present`, permanently `Score::Missing` on any `Score::Missing`), skips `s_vital` when `step.absorbed == true`, latches `absorbed` and `ruin_step` (saturating at `u32::MAX`) on the first absorbed step, and overwrites `terminal_reserve` with `Score::Present(step.reserve)`; `[diagnose.rs:DiagnosisFold::finish]` sets `binding_axis = None` and `binding_mask = AxisMask::empty()` when `ruin_step == Some(0)` or any active axis is missing, and otherwise delegates to `[diagnose.rs:binding_axis]` (omitting `Vital` once `absorbed == true`, ties `Epistemic < Vital < Governance`) while marking all active axes equal to `m_min` in `binding_mask`; `[diagnose.rs:DiagnosisView::binding_set_within]` rejects `fwer_band < 0 || fwer_band > MAX_ABS` with `Error::ScaleOverflow`, returns `AxisMask::empty()` when `binding_axis` is `None`, and marks every active axis (`Vital` skipped when `absorbed`) within `m_min + fwer_band`.
- `[sha256.rs:digest]`: Stack-allocated `const fn` SHA-256 over compile-time `VECTORS_BYTES` (`include_bytes!("../vectors.kv")`).

## Side Effects

- None

## Verification

- Run: `cargo test --offline -p stoch-core && cargo test --doc --offline -p stoch-core` (workspace: `cargo test --offline && cargo clippy --workspace --all-targets --offline -- -D warnings`)
