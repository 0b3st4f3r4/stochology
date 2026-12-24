# stoch-vectors/src

## Overview

Normative verification harness (`rlib` and `stoch-vectors` CLI binary) depending solely on `stoch-core` and `stoch-math` (`[../Cargo.toml:package]`). Parses and renders `.kv` vector fixtures against `[../fixture.toml:schema]`, executes rows against `stoch-core`, generates the 54-case coverage corpus and census, reconciles Appendix B Table B.1 / Part V topology parity, sweeps `AGENTS.md` concordance across `book-src/` and `crates/`, and exposes `stoch-math` operator wrappers.

## Interface

- `[lib.rs:contract]`, `[lib.rs:fixture]`, `[lib.rs:generator]`, `[lib.rs:operators]`, `[lib.rs:schema]`, `[lib.rs:topology]`: Public submodules plus path helpers `workspace_root()`, `fixture_path()`, `appendix_b_path()`, and `part_v_intro_path()`.
- `[main.rs:main]`: CLI binary defaulting to `check`; supports `check [--vectors PATH]`, `gen`, `census`, `topology`, `concordance`, `operators`, and `help` / `--help` / `-h`.
- `[operators.rs:UNIT]`, `[operators.rs:integer_root]`: Re-exports `stoch_math::{epistemic, governance, vital, OperatorError}`, aliases `UNIT = stoch_core::SCALE`, and delegates `integer_root` to `stoch_math::integer_root_i64`.
- `[schema.rs:COLUMNS]`, `[schema.rs:C_ID]`..`[schema.rs:C_EXPECT_ERROR]`, `[schema.rs:FN_STEP]`, `[schema.rs:FN_ACCEPT]`, `[schema.rs:FN_DIAGNOSE]`, `[schema.rs:FN_SEAL]`, `[schema.rs:HEADER]`: Compile-time constants extracted from `[schema.rs:FIXTURE_TOML]` (`../fixture.toml`).
- `[schema.rs:Row]`, `[schema.rs:ParseError]`, `[schema.rs:required_keys]`, `[schema.rs:axis_margin_key]`, `[schema.rs:column_of]`, `[schema.rs:parse]`, `[schema.rs:render]`, `[schema.rs:expectation_column]`: `.kv` fixture record model (`Row::{ABSENT, new, set, at, flag, function, is_present}`), parser, canonical renderer, and lookup helpers.
- `[fixture.rs:ACCEPT_THRESHOLD]`, `[fixture.rs:BAND_WIDTH]`, `[fixture.rs:Outcome]`, `[fixture.rs:Report]`, `[fixture.rs:run]`, `[fixture.rs:run_rows]`, `[fixture.rs:expected_line]`, `[fixture.rs:observed_line]`: Fixture runner executing `step`, `accept`, `diagnose`, and `seal` rows against `stoch_core` (`Outcome::agrees`, `Report::{mismatches, agrees, rows}`).
- `[generator.rs:Case]`, `[generator.rs:cases]`, `[generator.rs:corpus]`, `[generator.rs:Census]`, `[generator.rs:census]`: Generates 54 coverage cases (`g01`–`g54`) and tallies regime/verdict/site/slot/axis/error coverage (`Census::missing`).
- `[topology.rs:axis_of]`, `[topology.rs:binom]`, `[topology.rs:all_triples]`, `[topology.rs:signature]`, `[topology.rs:vandermonde]`, `[topology.rs:exposure_of]`, `[topology.rs:signatures_of_regime]`, `[topology.rs:j73_edge_count]`, `[topology.rs:TableRow]`, `[topology.rs:Anchor]`, `[topology.rs:StratumReport]`, `[topology.rs:Parity]`, `[topology.rs:parse_table]`, `[topology.rs:parse_anchors]`, `[topology.rs:reconcile]`, `[topology.rs:render]`: Quotient 1 combinatorial 7-site / 35-triple / 245-configuration Vandermonde parity engine against Appendix B Table B.1 and Part V intro anchors.
- `[contract.rs:ConcordanceRow]`, `[contract.rs:Sweep]`, `[contract.rs:workspace_root]`, `[contract.rs:collapse]`, `[contract.rs:read_contract]`, `[contract.rs:parse_contract]`, `[contract.rs:book_files]`, `[contract.rs:sweep]`: Concordance table parser and corpus/crate sweep (`Sweep::passed`).

## Invariants

- `[operators.rs:UNIT]`: Compile-time assertion `assert!(UNIT == stoch_math::UNIT)` binds `stoch_core::SCALE == stoch_math::UNIT`.
- `[lib.rs:18-31]` & `[operators.rs:32-47]`: Module doc-comment `compile_fail` doctests enforce type separation across `stoch_core` (`Verdict`, `Diagnosis`, `step`, `accept`) and `stoch_math` (`SurvivalOutcome`, `Integrity`).
- `[schema.rs:toml_i64]` & `[schema.rs:columns_block]`: Compile-time `../fixture.toml` parsing panics on missing keys/sections, malformed integers, unterminated quotes, or missing `C_*` columns.
- `[schema.rs:Row::set]`, `[schema.rs:parse]`, `[schema.rs:parse_record]`: `Row` enforces `column < COLUMNS`, initializes slots to `Row::ABSENT` (`[../fixture.toml:schema]`), and tracks explicit presence via `present: [bool; COLUMNS]` (`is_present`) so explicit `-1` values round-trip distinctly from omitted keys; `parse` rejects `\r`, `\t`, `,`, and leading/trailing whitespace, and `parse_record` enforces unique known keys, non-empty `id`, `fn` in `0..=3`, and required/conditional expectation keys (treating omitted `C_EXPECT_ERROR` as `0`).
- `[fixture.rs:Outcome::agrees]`, `[fixture.rs:expected_line]`, `[fixture.rs:observed_line]`: Requires exact single-line canonical string match between `expected_line` (defaulting omitted `C_EXPECT_ERROR` to `0`) and `observed_line`.
- `[fixture.rs:seal_state]` & `[fixture.rs:tape]`: Used by `run_step` (`flat_margin = false`) and `run_seal` (`flat_margin = true`); `seal_state` returns `Result<State, i32>`, rejecting invalid or wrapping `C_MISSING_SLOT` values outside `1..=7` with `-14` via `u8::try_from` instead of panicking; `site` likewise uses `u8::try_from`; `tape` maps only `C_TAPE == 1` to `ControlTape::Attested` (`-1` and `0` to `ControlTape::Unattested`), and non-incomplete `run_step` seals `SevenReadings` by clamping `C_M_EPI` via `.max(0)` (whereas `run_seal` fills `500_000`).
- `[fixture.rs:run_accept]`, `[fixture.rs:run_diagnose]`, `[fixture.rs:score]`: `run_accept` maps `C_TAPE == 0` to `ControlTape::Unattested` (non-zero including `-1` to `ControlTape::Attested`) and decodes `C_M_EPI`, `C_M_VITAL`, `C_M_GOV` via `score` (negative values -> `Score::Missing`), while `run_diagnose` decodes `C_EPI`, `C_VITAL`, `C_GOV`, `C_BASIN` via `score` (negative values -> `Score::Missing`) and both clamp `C_R` via `.max(0)`.
- `[generator.rs:census]` & `[generator.rs:cases]`: Tallies coverage solely from `stoch_core` canonical output (`outcome.actual`), never from `Case::covers`; aligns `g32`–`g38` collapse axes with guard sites and `g43` with mismatch error `-11`.
- `[topology.rs:reconcile]`, `[topology.rs:parse_table]`, `[topology.rs:parse_anchors]`: Enforce strict two-character `S1..S7` / `T1..T7` tokens (rejecting trailing junk like `S1R1` or `S1foo`) and fail on truncated `< 2`-column anchor rows; reconcile Table B.0a (`S0R1`–`S0R5`, chapters `51`–`55`, `35` meta-configurations) and all 35 Quotient 1 rows (`S1R1`–`S7R5`, chapters `56`–`90`, strata `1`–`7`), exact `axis_of` `3/2/2` signatures, Vandermonde fiber counts (`12 + 9 + 9 + 4 + 1 = 35` per stratum, `7 × 35 = 245` total), `15 + 20 = 35` endogenous/exogenous split per stratum (`105 + 140 = 245` total), `J(7,3)` (`210`), `P_7 □ J(7,3)` (`1,680`), and `K_7 □ J(7,3)` (`2,205`) edges, and 7 distinct stratum anchors.
- `[contract.rs:parse_contract]` & `[contract.rs:sweep]`: Requires the 6-row `9. **Concordance.**` table in `AGENTS.md`, verifies every canonical string appears in `book-src/*.md` and no contradicting variant appears in `book-src/*.md`, and verifies neither canonical strings nor contradicting variants appear in `crates/**/*.rs`.

## Side Effects

- `[main.rs:main]`: Reads `std::env::args()`, writes to stdout/stderr, and exits with `0`, `1`, or `2` (`[main.rs:operators]` panics via `.expect(...)` if any hardcoded operator call fails).
- `[main.rs:check]`, `[main.rs:topology_report]`, `[contract.rs:read_contract]`, `[contract.rs:book_files]`, `[contract.rs:sweep]`: Perform filesystem reads/directory traversal on `AGENTS.md`, `book-src/`, `crates/`, or `--vectors PATH`.
- `[topology.rs:axis_of]`: Panics if invoked with a site outside `1..=7`.

## Verification

- Run: `cargo test --offline -p stoch-vectors` (workspace: `cargo test --offline && cargo clippy --workspace --all-targets --offline -- -D warnings`)
