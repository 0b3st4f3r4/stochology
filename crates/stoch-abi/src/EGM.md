# stoch-abi/src

## Overview

Zero-dependency `#![no_std]` (on `wasm32` non-test builds) C-ABI and WebAssembly linear-memory boundary for `stoch-core`, built as both `cdylib` and `rlib` (`[../Cargo.toml:lib]`). Exposes five `#[no_mangle] pub extern "C"` entrypoints (`abi_version`, `vectors_hash`, `step`, `accept`, `diagnose`), four `pub unsafe fn` raw-pointer equivalents, and `#[repr(C)]` wire structs verified at compile time against `[../abi.toml:abi]`.

## Interface

- `[lib.rs:pub use abi]`: Re-exports `ABI_VERSION`, `E_CALLER_CONTRACT`, `ARENA_STEP_BYTES`, `MAX_STEPS`, `StateRec`, `RegimeOut`, `VerdictOut`, `StepTriple`, `DiagnosisOut`, `abi_version`, `vectors_hash`, `step`, `accept`, `diagnose`, `vectors_hash_at`, `step_at`, `accept_at`, `diagnose_at`, `store_span`, and `store_overlaps`.
- `[abi.rs:ABI_VERSION]`: `pub const ABI_VERSION: i64` (`1`), parsed at compile time from `[../abi.toml:abi]`.
- `[abi.rs:E_CALLER_CONTRACT]`: `pub const E_CALLER_CONTRACT: i32` (`-14`), returned on caller-contract or pointer-admissibility violations.
- `[abi.rs:ARENA_STEP_BYTES]`: `pub const ARENA_STEP_BYTES: usize` (`320`), matching `size_of::<StateRec>() + size_of::<RegimeOut>()`.
- `[abi.rs:MAX_STEPS]`: `pub const MAX_STEPS: usize` (`1024`), maximum trajectory length accepted by `diagnose` / `diagnose_at`.
- `[abi.rs:StateRec]`: `#[repr(C)] #[derive(Clone, Copy, PartialEq, Eq, Debug)] pub struct StateRec` (256 bytes, align 8) holding `instrument`, `missing_slot`, `l`, `u`, `c`, `b`, `r`, `tts`, `ttr_eff`, `n_eff`, `defect`, `reversible`, `gov_corrupt`, `vital_floor`, `gov_floor`, `tape`, `site`, `accept_threshold`, `band_width`, `guard: [i64; 7]`, `budget`, `elapsed`, `proposition`, `step_index`, `lethal_omission`, `reopen_sealed`, `clocks_missing`, and `reserved1: [u8; 44]`.
- `[abi.rs:RegimeOut]`: `#[repr(C)] #[derive(Clone, Copy, PartialEq, Eq, Debug)] pub struct RegimeOut` (64 bytes, align 8) holding `payload_0`, `payload_1`, `payload_2`, and `reserved: [u8; 48]`.
- `[abi.rs:VerdictOut]`: `#[repr(C)] #[derive(Clone, Copy, PartialEq, Eq, Debug)] pub struct VerdictOut` (64 bytes, align 8) holding `proposition`, `site`, `margin`, `at_step`, `reason`, and `reserved: [u8; 36]`.
- `[abi.rs:StepTriple]`: `#[repr(C)] #[derive(Clone, Copy, PartialEq, Eq, Debug)] pub struct StepTriple` (40 bytes, align 8) holding `s_epi`, `s_vital`, `s_gov`, `theta_basin`, `absorbed`, and `reserve`.
- `[abi.rs:DiagnosisOut]`: `#[repr(C)] #[derive(Clone, Copy, PartialEq, Eq, Debug)] pub struct DiagnosisOut` (56 bytes, align 8) holding `binding_axis`, `absorbed`, `s_epi`, `s_vital`, `s_gov`, `ruin_step`, `terminal_reserve`, and `theta_basin`.
- `[abi.rs:abi_version]`: `#[no_mangle] pub extern "C" fn abi_version() -> i64` returning `ABI_VERSION`.
- `[abi.rs:vectors_hash]`: `#[no_mangle] pub extern "C" fn vectors_hash(out: i32) -> i32` writing the 32-byte `stoch_core::vectors_hash()` digest to `out`.
- `[abi.rs:step]`: `#[no_mangle] pub extern "C" fn step(rec: i32, out: i32) -> i32` evaluating `stoch_core::step` from `StateRec` into `RegimeOut`.
- `[abi.rs:accept]`: `#[no_mangle] pub extern "C" fn accept(rec: i32, out: i32) -> i32` evaluating `stoch_core::accept` from `StateRec` into `VerdictOut`.
- `[abi.rs:diagnose]`: `#[no_mangle] pub extern "C" fn diagnose(triples: i32, len: i32, out: i32) -> i32` evaluating `stoch_core::diagnose` over `len` `StepTriple` elements into `DiagnosisOut`.
- `[abi.rs:vectors_hash_at]`: `pub unsafe fn vectors_hash_at(out: *mut [u8; 32]) -> i32`.
- `[abi.rs:step_at]`: `pub unsafe fn step_at(rec: *const StateRec, out: *mut RegimeOut) -> i32`.
- `[abi.rs:accept_at]`: `pub unsafe fn accept_at(rec: *const StateRec, out: *mut VerdictOut) -> i32`.
- `[abi.rs:diagnose_at]`: `pub unsafe fn diagnose_at(triples: *const StepTriple, len: i32, out: *mut DiagnosisOut) -> i32`.
- `[abi.rs:store_span]`: `pub fn store_span() -> (usize, usize)` returning `(start, end)` byte addresses of the static `TRAJECTORY` buffer.
- `[abi.rs:store_overlaps]`: `pub fn store_overlaps(ptr: usize, len: usize) -> bool` checking whether `[ptr, ptr + len)` overlaps `TRAJECTORY`.

## Invariants

- `[lib.rs:unsafe_code]`: Crate sets `#![deny(missing_docs)]`, `#![deny(unsafe_op_in_unsafe_fn)]`, and `#![deny(unsafe_code)]`; `[abi.rs:allow(unsafe_code)]` is the only module permitted to contain `unsafe`.
- `[abi.rs:abi_toml_i64]`: Compile-time const TOML parser panics if any required `[abi]` key is missing or contains invalid integer syntax in `../abi.toml`.
- `[abi.rs:StateRec]`: Compile-time assertions enforce `size_of::<StateRec>() == 256`, `align_of::<StateRec>() == 8`, and exact field offsets from `instrument` (`0`) through `reserved1` (`212`).
- `[abi.rs:RegimeOut]`: Compile-time assertions enforce `size_of::<RegimeOut>() == 64`, `align_of::<RegimeOut>() == 8`, and offsets `payload_0: 0`, `payload_1: 8`, `payload_2: 12`, `reserved: 16`.
- `[abi.rs:VerdictOut]`: Compile-time assertions enforce `size_of::<VerdictOut>() == 64`, `align_of::<VerdictOut>() == 8`, and offsets `proposition: 0`, `site: 4`, `margin: 8`, `at_step: 16`, `reason: 24`, `reserved: 28`.
- `[abi.rs:StepTriple]`: Compile-time assertions enforce `size_of::<StepTriple>() == 40`, `align_of::<StepTriple>() == 8`, and offsets `s_epi: 0`, `s_vital: 8`, `s_gov: 16`, `theta_basin: 24`, `absorbed: 32`, `reserve: 36`.
- `[abi.rs:DiagnosisOut]`: Compile-time assertions enforce `size_of::<DiagnosisOut>() == 56`, `align_of::<DiagnosisOut>() == 8`, and offsets `binding_axis: 0`, `absorbed: 4`, `s_epi: 8`, `s_vital: 16`, `s_gov: 24`, `ruin_step: 32`, `terminal_reserve: 40`, `theta_basin: 48`.
- `[abi.rs:ARENA_STEP_BYTES]`: Compile-time assertions enforce `ARENA_STEP_BYTES == 320` and `abi.toml:arena_header_bytes` (`472`) equals `StateRec + RegimeOut + VerdictOut + DiagnosisOut + digest_bytes (32)`.
- `[abi.rs:admissible]`: Every read/write pointer argument must be non-null (`ptr != 0`), aligned (`ptr % align == 0`), within module memory (`[abi.rs:in_memory]`), and disjoint from `TRAJECTORY` (`!store_overlaps`), else `E_CALLER_CONTRACT` (`-14`) is returned before any dereference.
- `[abi.rs:in_memory]`: On `wasm32`, requires `ptr.checked_add(len)` to succeed with `end <= wasm32::memory_size(0) * 65536`; on non-`wasm32` targets, returns `true`.
- `[abi.rs:store_overlaps]`: Treats `len == 0` as non-overlapping and `ptr.checked_add(len) == None` as overlapping.
- `[abi.rs:flag]`: Wire boolean fields (`reversible`, `gov_corrupt`, `vital_floor`, `gov_floor`, `lethal_omission`, `reopen_sealed`, `clocks_missing`, `StepTriple.absorbed`) must be `0` or `1`; any other value returns `E_CALLER_CONTRACT`.
- `[abi.rs:margin]`: Wire margin/score fields must be `-1` (`Score::Missing`) or in `0..=SCALE` (`Score::Present`); out-of-range values return `stoch_core::Error::ScaleOverflow.code()`.
- `[abi.rs:site]`, `[abi.rs:proposition]`, `[abi.rs:step_index]`: Wire `site` must be `0` (`None`) or `1..=7`; `proposition` must be `0` (`None`) or `1..=3`; `step_index` must be `-1` (`None`) or `>= 0`; invalid values return `E_CALLER_CONTRACT`.
- `[abi.rs:state_from]`: Requires `tape` in `0 | 1` and either `instrument == 0 && missing_slot == 0` or `instrument == 1 && missing_slot in 1..=7`, then delegates semantic admission to `stoch_core::State::seal`.
- `[abi.rs:verdict_from]`: Requires `tape` in `0 | 1`, enforces `guard[(missing_slot - 1) as usize] == -1` when `instrument == 1`, aggregates guard slices `0..=2`, `3..=4`, `5..=6` into `AxialReadings`, fixes `ContingencyTape::new(0)`, and delegates to `Transcript::seal` and `stoch_core::accept`.
- `[abi.rs:diagnose_at]`: Requires `len` in `0..=MAX_STEPS` (`0..=1024`), validates `triples` admissibility when `len > 0`, and rejects `absorbed && s_vital.is_present()` with `E_CALLER_CONTRACT`.
- `[abi.rs:step_at]`, `[abi.rs:accept_at]`, `[abi.rs:vectors_hash_at]`: Construct the full output struct before writing; on any negative return code, caller output memory is left untouched.
- `[abi.rs:TrajectoryBuffer]`: `unsafe impl Sync for TrajectoryBuffer` assumes single-threaded, non-reentrant execution of `diagnose_at`; `EMPTY_READING` uses an all-zero representation (`Score::Present(0)`, `false`, `0`) so `TRAJECTORY` resides in zero-initialized static storage.

## Side Effects

- `[abi.rs:TRAJECTORY]`: Static `TrajectoryBuffer(UnsafeCell<[StepReading; MAX_STEPS]>)` global buffer reused across `diagnose_at` invocations.
- `[abi.rs:diagnose_at]`: Mutates `TRAJECTORY[0..len]` in place via `core::slice::from_raw_parts_mut`, reads `len` `StepTriple` records from caller memory via `core::ptr::read`, and writes 56-byte `DiagnosisOut` via `core::ptr::write`.
- `[abi.rs:vectors_hash_at]`: Writes 32-byte digest to caller memory via `core::ptr::write`.
- `[abi.rs:step_at]`: Reads 256-byte `StateRec` via `core::ptr::read` and writes 64-byte `RegimeOut` via `core::ptr::write`.
- `[abi.rs:accept_at]`: Reads 256-byte `StateRec` via `core::ptr::read` and writes 64-byte `VerdictOut` via `core::ptr::write`.
- `[abi.rs:vectors_hash]`, `[abi.rs:step]`, `[abi.rs:accept]`, `[abi.rs:diagnose]`: Cast `i32` linear-memory offsets to raw pointers and delegate to `vectors_hash_at`, `step_at`, `accept_at`, and `diagnose_at`.

## Verification

- Run: `cargo test --offline -p stoch-abi` (workspace: `cargo test --offline`)
