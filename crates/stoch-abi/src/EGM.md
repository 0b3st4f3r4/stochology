# stoch-abi/src

## Overview

`#![no_std]` (on `wasm32` non-test builds) C-ABI v3 and WebAssembly linear-memory boundary over `stoch-core` (`[../Cargo.toml:dependencies]`), built as both `cdylib` and `rlib` (`[../Cargo.toml:lib]`). Exposes seven `#[no_mangle]` C entrypoints (`abi_version`, `vectors_hash`, `step`, `step_bilateral`, `accept`, `accept_sentence`, `diagnose`), six `pub unsafe fn` raw-pointer equivalents (`*_at`), and `#[repr(C)]` wire structs verified at compile time against `[../abi.toml:abi]`.

## Interface

- `[lib.rs:pub use abi]`, `[lib.rs:pub use codec]`: Re-exports `ABI_VERSION`, `E_CALLER_CONTRACT`, `ARENA_STEP_BYTES`, `BILATERAL_COUPLING_BYTES`, `BILATERAL_OUT_BYTES`, `MAX_STEPS`, `StateRec`, `RegimeOut`, `VerdictOut`, `StepTriple`, `DiagnosisOut`, `BilateralCouplingRec`, `BilateralOut`, `abi_version`, `vectors_hash`, `step`, `step_bilateral`, `accept`, `accept_sentence`, `diagnose`, `vectors_hash_at`, `step_at`, `step_bilateral_at`, `accept_at`, `accept_sentence_at`, `diagnose_at`, `store_span`, and `store_overlaps`.
- `[codec.rs:ABI_VERSION]`: `pub const ABI_VERSION: i64` (`3`), parsed at compile time from `[../abi.toml:abi]`.
- `[codec.rs:E_CALLER_CONTRACT]`: `pub const E_CALLER_CONTRACT: i32` (`-14`), returned on caller-contract or pointer-admissibility violations.
- `[codec.rs:ARENA_STEP_BYTES]`: `pub const ARENA_STEP_BYTES: usize` (`320`), matching `size_of::<StateRec>() + size_of::<RegimeOut>()`.
- `[codec.rs:BILATERAL_COUPLING_BYTES]`: `pub const BILATERAL_COUPLING_BYTES: usize` (`48`), pinned to `abi.toml`.
- `[codec.rs:BILATERAL_OUT_BYTES]`: `pub const BILATERAL_OUT_BYTES: usize` (`160`), pinned to `abi.toml`.
- `[codec.rs:MAX_STEPS]`: `pub const MAX_STEPS: usize` (`1024`), maximum trajectory length accepted by `diagnose` / `diagnose_at`.
- `[codec.rs:StateRec]`: `#[repr(C)] #[derive(Clone, Copy, PartialEq, Eq, Debug)] pub struct StateRec` (256 bytes, align 8) holding `instrument`, `missing_slot`, `l`, `u`, `c`, `b`, `r`, `tts`, `ttr_eff`, `n_eff`, `defect`, `reversible` (pre-verified full `D_rev` conjunction in frozen ABI v3), `gov_corrupt`, `vital_floor`, `gov_floor`, `tape`, `site`, `accept_threshold`, `band_width`, `guard: [i64; 7]`, `budget`, `elapsed`, `proposition`, `step_index`, `lethal_omission`, `reopen_sealed`, `clocks_missing`, `basin_unverified`, `initiative`, `metis_firewall_breached`, `commitment_unbonded`, and `reserved1: [u8; 28]`.
- `[codec.rs:RegimeOut]`: `#[repr(C)] #[derive(Clone, Copy, PartialEq, Eq, Debug)] pub struct RegimeOut` (64 bytes, align 8) holding `payload_0`, `payload_1`, `payload_2`, and `reserved: [u8; 48]`.
- `[codec.rs:VerdictOut]`: `#[repr(C)] #[derive(Clone, Copy, PartialEq, Eq, Debug)] pub struct VerdictOut` (64 bytes, align 8) holding `proposition`, `site`, `margin`, `at_step`, `reason`, and `reserved: [u8; 36]`.
- `[codec.rs:StepTriple]`: `#[repr(C)] #[derive(Clone, Copy, PartialEq, Eq, Debug)] pub struct StepTriple` (40 bytes, align 8) holding `s_epi`, `s_vital`, `s_gov`, `theta_basin`, `absorbed`, and `reserve`.
- `[codec.rs:DiagnosisOut]`: `#[repr(C)] #[derive(Clone, Copy, PartialEq, Eq, Debug)] pub struct DiagnosisOut` (56 bytes, align 8) holding `binding_axis`, `absorbed`, `s_epi`, `s_vital`, `s_gov`, `ruin_step`, `terminal_reserve`, and `theta_basin`.
- `[codec.rs:BilateralCouplingRec]`: `#[repr(C)] #[derive(Clone, Copy, PartialEq, Eq, Debug)] pub struct BilateralCouplingRec` (48 bytes, align 8) holding `tau_loop_a`, `tau_loop_b`, `tau_dwell_a`, `basin_tol_b`, `basin_load_b`, and `spillover_a_to_b`.
- `[codec.rs:BilateralOut]`: `#[repr(C)] #[derive(Clone, Copy, PartialEq, Eq, Debug)] pub struct BilateralOut` (160 bytes, align 8) holding `regime_a_tag`, `regime_b_tag`, `regime_a: RegimeOut`, `regime_b: RegimeOut`, `basin_b_margin`, `tempo_advantage_a`, `basin_b_breached`, `chattering_a`, and `reserved: [u8; 4]`.
- `[abi.rs:abi_version]`: `#[no_mangle] pub extern "C" fn abi_version() -> i64` returning `ABI_VERSION`.
- `[abi.rs:vectors_hash]`: `#[no_mangle] pub unsafe extern "C" fn vectors_hash(out: i32) -> i32` writing the 32-byte `stoch_core::vectors_hash()` digest to `out`.
- `[abi.rs:step]`: `#[no_mangle] pub unsafe extern "C" fn step(rec: i32, out: i32) -> i32` evaluating `stoch_core::step` from `StateRec` into `RegimeOut`.
- `[abi.rs:step_bilateral]`: `#[no_mangle] pub unsafe extern "C" fn step_bilateral(rec_a: i32, rec_b: i32, coupling: i32, out: i32) -> i32` evaluating `stoch_core::step_bilateral` from two `StateRec`s and a `BilateralCouplingRec` into `BilateralOut`, returning `regime_a_tag`.
- `[abi.rs:accept]`: `#[no_mangle] pub unsafe extern "C" fn accept(rec: i32, out: i32) -> i32` evaluating `stoch_core::accept` from `StateRec` into `VerdictOut`.
- `[abi.rs:accept_sentence]`: `#[no_mangle] pub unsafe extern "C" fn accept_sentence(recs: i32, len: i32, out: i32) -> i32` executing two-pass streaming acceptance over `len` `StateRec` records into `VerdictOut`.
- `[abi.rs:diagnose]`: `#[no_mangle] pub unsafe extern "C" fn diagnose(triples: i32, len: i32, out: i32) -> i32` evaluating `stoch_core::DiagnosisFold` over `len` `StepTriple` elements into `DiagnosisOut`.
- `[abi.rs:vectors_hash_at]`: `pub unsafe fn vectors_hash_at(out: *mut [u8; 32]) -> i32`.
- `[abi.rs:step_at]`: `pub unsafe fn step_at(rec: *const StateRec, out: *mut RegimeOut) -> i32`.
- `[abi.rs:step_bilateral_at]`: `pub unsafe fn step_bilateral_at(rec_a: *const StateRec, rec_b: *const StateRec, coupling: *const BilateralCouplingRec, out: *mut BilateralOut) -> i32`.
- `[abi.rs:accept_at]`: `pub unsafe fn accept_at(rec: *const StateRec, out: *mut VerdictOut) -> i32`.
- `[abi.rs:accept_sentence_at]`: `pub unsafe fn accept_sentence_at(recs: *const StateRec, len: i32, out: *mut VerdictOut) -> i32`.
- `[abi.rs:diagnose_at]`: `pub unsafe fn diagnose_at(triples: *const StepTriple, len: i32, out: *mut DiagnosisOut) -> i32`.
- `[abi.rs:store_span]`: `pub fn store_span() -> (usize, usize)` returning `(start, end)` byte addresses of the static `STATIC_GUARD` reservation.
- `[abi.rs:store_overlaps]`: `pub fn store_overlaps(ptr: usize, len: usize) -> bool` checking whether `[ptr, ptr + len)` overlaps `STATIC_GUARD`.

## Invariants

- `[lib.rs:#![cfg_attr(all(not(test), target_arch = "wasm32"), no_std)]]` & `[lib.rs:#![deny(unsafe_code)]]`: Crate compiles `no_std` on non-test `wasm32` builds and sets `#![deny(missing_docs)]`, `#![deny(unsafe_op_in_unsafe_fn)]`, and `#![deny(unsafe_code)]`; `[abi.rs:#![allow(unsafe_code)]]` is the only module permitted to contain `unsafe`.
- `[codec.rs:abi_toml_i64]`: Compile-time const TOML parser (`[codec.rs:parse_toml_i64]`) panics if any required `[abi]` key is missing or contains invalid integer syntax in `../abi.toml`.
- `[codec.rs:StateRec]`: Compile-time assertions enforce `size_of::<StateRec>() == 256`, `align_of::<StateRec>() == 8`, and exact field offsets from `instrument` (`0`) through `basin_unverified` (`212`), `initiative` (`216`), `metis_firewall_breached` (`220`), `commitment_unbonded` (`224`), and `reserved1` (`228`).
- `[codec.rs:RegimeOut]`: Compile-time assertions enforce `size_of::<RegimeOut>() == 64`, `align_of::<RegimeOut>() == 8`, and offsets `payload_0: 0`, `payload_1: 8`, `payload_2: 12`, `reserved: 16`.
- `[codec.rs:VerdictOut]`: Compile-time assertions enforce `size_of::<VerdictOut>() == 64`, `align_of::<VerdictOut>() == 8`, and offsets `proposition: 0`, `site: 4`, `margin: 8`, `at_step: 16`, `reason: 24`, `reserved: 28`.
- `[codec.rs:StepTriple]`: Compile-time assertions enforce `size_of::<StepTriple>() == 40`, `align_of::<StepTriple>() == 8`, and offsets `s_epi: 0`, `s_vital: 8`, `s_gov: 16`, `theta_basin: 24`, `absorbed: 32`, `reserve: 36`.
- `[codec.rs:DiagnosisOut]`: Compile-time assertions enforce `size_of::<DiagnosisOut>() == 56`, `align_of::<DiagnosisOut>() == 8`, and offsets `binding_axis: 0`, `absorbed: 4`, `s_epi: 8`, `s_vital: 16`, `s_gov: 24`, `ruin_step: 32`, `terminal_reserve: 40`, `theta_basin: 48`.
- `[codec.rs:BilateralCouplingRec]`: Compile-time assertions enforce `size_of::<BilateralCouplingRec>() == 48` (`BILATERAL_COUPLING_BYTES`), `align_of::<BilateralCouplingRec>() == 8`, and offsets `tau_loop_a: 0`, `tau_loop_b: 8`, `tau_dwell_a: 16`, `basin_tol_b: 24`, `basin_load_b: 32`, `spillover_a_to_b: 40`.
- `[codec.rs:BilateralOut]`: Compile-time assertions enforce `size_of::<BilateralOut>() == 160` (`BILATERAL_OUT_BYTES`), `align_of::<BilateralOut>() == 8`, and offsets `regime_a_tag: 0`, `regime_b_tag: 4`, `regime_a: 8`, `regime_b: 72`, `basin_b_margin: 136`, `tempo_advantage_a: 144`, `basin_b_breached: 148`, `chattering_a: 152`, `reserved: 156`.
- `[codec.rs:ARENA_STEP_BYTES]`: Compile-time assertions enforce `ARENA_STEP_BYTES == size_of::<StateRec>() + size_of::<RegimeOut>()` (`320`) and `abi.toml:arena_header_bytes` (`472`) equals `StateRec + RegimeOut + VerdictOut + DiagnosisOut + digest_bytes (32)`.
- `[abi.rs:GUARD_WORDS]` & `[abi.rs:StaticGuard]`: Compile-time assertion enforces `GUARD_WORDS * size_of::<AtomicU64>() == MAX_STEPS * size_of::<StepReading>()`; `#[repr(C, align(8))] struct StaticGuard([AtomicU64; GUARD_WORDS])` places zero-initialized static `STATIC_GUARD` in `.bss`.
- `[abi.rs:admissible]`: Every read/write pointer argument must be non-null (`ptr != 0`), aligned (`ptr.is_multiple_of(align)`), within module memory (`[abi.rs:in_memory]`), and disjoint from `STATIC_GUARD` (`!store_overlaps`), else `E_CALLER_CONTRACT` (`-14`) is returned before any dereference.
- `[abi.rs:in_memory]`: On `wasm32`, requires `ptr.checked_add(len)` to succeed with `end <= core::arch::wasm32::memory_size(0).saturating_mul(65536)`; on non-`wasm32` targets, returns `true`.
- `[abi.rs:store_overlaps]`: Returns `false` when `len == 0` and `true` when `ptr.checked_add(len) == None`, otherwise checks interval overlap against `store_span()`.
- `[codec.rs:flag]`: Wire boolean fields (`reversible`, `gov_corrupt`, `vital_floor`, `gov_floor`, `lethal_omission`, `reopen_sealed`, `clocks_missing`, `basin_unverified`, `metis_firewall_breached`, `commitment_unbonded`, `StepTriple.absorbed`) must be `0` or `1`; any other value returns `E_CALLER_CONTRACT`.
- `[codec.rs:margin]`: Wire margin/score fields must be `-1` (`Score::Missing`) or in `0..=SCALE` (`Score::Present`); out-of-range values return `stoch_core::Error::ScaleOverflow.code()`.
- `[codec.rs:site]`, `[codec.rs:proposition]`, `[codec.rs:step_index]`, `[codec.rs:initiative]`: Wire `site` must be `0` (`None`) or `1..=7`; `proposition` must be `0` (`None`) or `1..=3`; `step_index` must be `-1` (`None`) or `>= 0`; `initiative` must be `0..=4` mapped via `InitiativePosture::from_code`; invalid values return `E_CALLER_CONTRACT`.
- `[codec.rs:validate_tape_and_instrument]` & `[codec.rs:state_from]`: Requires `rec.reserved1 == [0u8; 28]`, `tape` in `0 | 1`, and either `instrument == 0 && missing_slot == 0` or `instrument == 1 && missing_slot in 1..=7`, validates `initiative`, `metis_firewall_breached`, and `commitment_unbonded`, then delegates semantic admission to `stoch_core::State::seal`.
- `[codec.rs:encode_regime]` & `[codec.rs:step_bilateral_record]`: Shared regime encoding helper used by both `step_record` and `step_bilateral_record`; `step_bilateral_record` validates both `StateRec` inputs, delegates to `stoch_core::step_bilateral`, and encodes `(regime_a_tag, BilateralOut)`.
- `[codec.rs:verdict_from]` / `[codec.rs:transcript_from]`: Validates via `validate_tape_and_instrument`, gates `clocks_missing`, `basin_unverified`, `initiative`, `metis_firewall_breached`, and `commitment_unbonded`, enforces `guard[(missing_slot - 1) as usize] == -1` when `instrument == 1`, aggregates guard slices `0..=2`, `3..=4`, `5..=6` via `[codec.rs:axis_reading]`, fixes `ContingencyTape::new(0)`, and delegates to `Transcript::seal` and `stoch_core::accept`.
- `[codec.rs:triple_to_reading]` & `[abi.rs:diagnose_at]`: Requires `len` in `0..=MAX_STEPS` (`0..=1024`), validates `triples` admissibility for `len * size_of::<StepTriple>()` bytes when `len > 0`, rejects `absorbed && s_vital.is_present()` and `reserve < 0 || i64::from(reserve) > MAX_ABS` with `E_CALLER_CONTRACT`, and folds triples via `stoch_core::DiagnosisFold`.
- `[abi.rs:step_at]`, `[abi.rs:step_bilateral_at]`, `[abi.rs:accept_at]`, `[abi.rs:accept_sentence_at]`, `[abi.rs:diagnose_at]`, `[abi.rs:vectors_hash_at]`: Construct the full output struct before writing; `step_bilateral_at` additionally requires `out` disjoint from `rec_a`, `rec_b`, and `coupling` (while permitting `rec_a == rec_b`); on any negative return code, caller output memory is left untouched.
- `[abi.rs:kani_proofs]`: `#[cfg(kani)]` harnesses verifying pointer admissibility/guard non-overlap, `step_at` null/output preservation, `step_bilateral_at` null/output/bounds invariants, and `diagnose_at` length-bound checks cleanly inside the single `allow(unsafe_code)` module.

## Side Effects

- `[abi.rs:diagnose_at]`: Reads `len` `StepTriple` records from `triples.add(index)` via `core::ptr::read`, accumulates them in stack-allocated `stoch_core::DiagnosisFold`, and writes 56-byte `DiagnosisOut` via `core::ptr::write` (does not mutate `STATIC_GUARD`).
- `[abi.rs:vectors_hash_at]`: Writes 32-byte digest from `stoch_core::vectors_hash()` to caller memory via `core::ptr::write`.
- `[abi.rs:step_at]`: Reads 256-byte `StateRec` via `core::ptr::read` and writes 64-byte `RegimeOut` via `core::ptr::write`.
- `[abi.rs:step_bilateral_at]`: Reads two 256-byte `StateRec` records and a 48-byte `BilateralCouplingRec` via `core::ptr::read` and writes 160-byte `BilateralOut` via `core::ptr::write`.
- `[abi.rs:accept_at]`: Reads 256-byte `StateRec` via `core::ptr::read` and writes 64-byte `VerdictOut` via `core::ptr::write`.
- `[abi.rs:accept_sentence_at]`: Reads `len` 256-byte `StateRec` records across two passes via `core::ptr::read` and writes 64-byte `VerdictOut` via `core::ptr::write`.
- `[abi.rs:vectors_hash]`, `[abi.rs:step]`, `[abi.rs:step_bilateral]`, `[abi.rs:accept]`, `[abi.rs:accept_sentence]`, `[abi.rs:diagnose]`: Cast `i32` linear-memory offsets to raw pointers and delegate to `*_at`.
- `[lib.rs:panic]`: Executes `core::arch::wasm32::unreachable()` trap on panic in `wasm32` non-test builds.

## Verification

- Run: `cargo test --offline -p stoch-abi` (workspace: `cargo test --offline && cargo clippy --workspace --all-targets --offline -- -D warnings`)
