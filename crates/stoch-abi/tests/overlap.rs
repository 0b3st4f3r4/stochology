//! The caller's arena must not overlap the module's own static store.

#![allow(unsafe_code)]
//!
//! The buffer the fold borrows lives in the module's static memory, and a caller
//! following the address the document used to publish as a floor would place its
//! arena on that buffer's first byte. The call would then succeed and the caller
//! would read the module's readings as its own records — a silent corruption, which
//! for a reference monitor is worse than any refusal.
//!
//! What is tested here is the refusal and its boundary: an interval that intersects
//! the store's own range, as the module computes that range, is refused with the
//! caller-contract code; the same call with an arena at least `65536` bytes above the
//! floor, on the heap, answers normally.

mod common;

use common::{
    bilateral_coupling, bilateral_out, buffered_record, diagnosis_out, regime_out, triple,
    verdict_out,
};
use stoch_abi::{
    accept_at, accept_sentence_at, diagnose_at, step_at, step_bilateral_at, store_overlaps,
    store_span, vectors_hash_at, BilateralCouplingRec, BilateralOut, DiagnosisOut, RegimeOut,
    StateRec, StepTriple, E_CALLER_CONTRACT, MAX_STEPS,
};

/// The bytes the store occupies, as the module computes them (`MAX_STEPS` slots of 80 bytes).
const STORE_BYTES: usize = 81_920;

/// An arena on the heap, at least `65536` bytes above the store's first byte.
///
/// `Vec<u64>` rather than `Vec<u8>` so the block is 8-aligned and can hold a
/// `StateRec` without a second copy.
struct Arena {
    words: Vec<u64>,
}

impl Arena {
    fn new() -> Self {
        // 320 bytes of arena plus a little slack, in 8-byte words.
        let words = vec![0u64; 48];
        Self { words }
    }

    fn start(&self) -> usize {
        self.words.as_ptr() as usize
    }
}

// ---------------------------------------------------------------------------
// The boundary, as the module computes it.
// ---------------------------------------------------------------------------

#[test]
fn the_store_span_is_the_fold_buffer_and_not_a_measured_floor() {
    let (start, end) = store_span();
    assert!(start != 0, "a static has an address");
    assert!(end > start, "the span is not empty");
    assert_eq!(end - start, STORE_BYTES, "MAX_STEPS slots of 80 bytes");
    assert_eq!(STORE_BYTES, MAX_STEPS * 80);
}

#[test]
fn the_overlap_predicate_holds_the_boundary_exactly() {
    let (start, end) = store_span();

    assert!(store_overlaps(start, 1), "the first byte is the store's");
    assert!(store_overlaps(start, 320), "the caller's arena at the floor");
    assert!(store_overlaps(start - 8, 16), "a range that straddles the floor");
    assert!(store_overlaps(end - 1, 1), "the last byte is the store's");
    assert!(store_overlaps(end - 8, 8), "the tail reaches the last byte");

    assert!(!store_overlaps(end, 1), "the byte after the store is not its own");
    assert!(!store_overlaps(end, 320), "an arena just above the store");
    assert!(!store_overlaps(start + STORE_BYTES, 320), "65536 bytes above");
    assert!(!store_overlaps(start.saturating_sub(4096), 4096), "just below");
    assert!(!store_overlaps(start + 4096, 0), "an empty interval claims no byte");
}

// ---------------------------------------------------------------------------
// The four entry points refuse a pointer into the guard.
// ---------------------------------------------------------------------------

#[test]
fn step_refuses_a_record_that_overlaps_the_store() {
    let (start, _) = store_span();
    let mut out = regime_out();
    // SAFETY: `start` is 8-aligned inside the static guard and refused before dereference.
    let answer = unsafe { step_at(start as *const StateRec, &mut out) };
    assert_eq!(answer, E_CALLER_CONTRACT);
}

#[test]
fn step_refuses_an_output_record_that_overlaps_the_store() {
    let (start, _) = store_span();
    let rec = buffered_record();
    // SAFETY: the input is a live local; the output pointer is inside the static guard
    // and the gate must refuse it before writing.
    let answer = unsafe { step_at(&rec, start as *mut RegimeOut) };
    assert_eq!(answer, E_CALLER_CONTRACT);
}

#[test]
fn accept_refuses_a_record_that_overlaps_the_store() {
    let (start, _) = store_span();
    let mut out = verdict_out();
    // SAFETY: `start` is 8-aligned inside the static guard and refused before dereference.
    let answer = unsafe { accept_at(start as *const StateRec, &mut out) };
    assert_eq!(answer, E_CALLER_CONTRACT);
    // SAFETY: `start` is 8-aligned inside the static guard and refused before dereference.
    let sentence_answer = unsafe { accept_sentence_at(start as *const StateRec, 1, &mut out) };
    assert_eq!(sentence_answer, E_CALLER_CONTRACT);
}

#[test]
fn diagnose_refuses_a_trajectory_that_overlaps_the_store() {
    let (start, _) = store_span();
    let mut out = diagnosis_out();
    // SAFETY: `start` is 8-aligned inside the static guard and refused before dereference.
    let answer = unsafe { diagnose_at(start as *const StepTriple, 1, &mut out) };
    assert_eq!(answer, E_CALLER_CONTRACT);
}

#[test]
fn diagnose_refuses_an_output_record_that_overlaps_the_store() {
    let (start, _) = store_span();
    let steps = [triple(900_000, 700_000, 800_000, 850_000, 0, 1000)];
    // SAFETY: the input slice is a live local; the output pointer is inside the static guard.
    let answer = unsafe { diagnose_at(steps.as_ptr(), 1, start as *mut DiagnosisOut) };
    assert_eq!(answer, E_CALLER_CONTRACT);
}

#[test]
fn vectors_hash_refuses_a_destination_that_overlaps_the_store() {
    let (start, _) = store_span();
    // SAFETY: the destination is inside the static guard and refused before writing.
    let answer = unsafe { vectors_hash_at(start as *mut [u8; 32]) };
    assert_eq!(answer, E_CALLER_CONTRACT);
}

#[test]
fn step_bilateral_refuses_store_and_output_overlaps_but_allows_aliased_inputs() {
    let (start, _) = store_span();
    let rec = buffered_record();
    let coupling = bilateral_coupling();
    let sentinel = bilateral_out();
    let mut out = sentinel;

    // SAFETY: each pointer into `STATIC_GUARD` is 8-aligned and refused before dereference.
    unsafe {
        assert_eq!(
            step_bilateral_at(start as *const StateRec, &rec, &coupling, &mut out),
            E_CALLER_CONTRACT
        );
        assert_eq!(out, sentinel);
        assert_eq!(
            step_bilateral_at(&rec, start as *const StateRec, &coupling, &mut out),
            E_CALLER_CONTRACT
        );
        assert_eq!(out, sentinel);
        assert_eq!(
            step_bilateral_at(
                &rec,
                &rec,
                start as *const BilateralCouplingRec,
                &mut out,
            ),
            E_CALLER_CONTRACT
        );
        assert_eq!(out, sentinel);
        assert_eq!(
            step_bilateral_at(&rec, &rec, &coupling, start as *mut BilateralOut),
            E_CALLER_CONTRACT
        );
    }

    // `out` overlapping `rec_a`, `rec_b`, or `coupling` must be refused without touching memory.
    let mut slab = [0u64; 64]; // 512 bytes, 8-aligned
    let base = slab.as_mut_ptr() as *mut u8;
    // SAFETY: all derived pointers sit inside `slab`, 8-aligned, and overlap checks refuse
    // before any read or write.
    unsafe {
        let p_a = base as *const StateRec;
        let p_b = base.add(256) as *const StateRec;
        let p_c = base.add(8) as *const BilateralCouplingRec;
        let p_out_a = base.add(64) as *mut BilateralOut;
        let p_out_b = base.add(256) as *mut BilateralOut;
        let p_out_c = base.add(16) as *mut BilateralOut;
        assert_eq!(step_bilateral_at(p_a, p_b, p_c, p_out_a), E_CALLER_CONTRACT);
        assert_eq!(step_bilateral_at(p_a, p_b, p_c, p_out_b), E_CALLER_CONTRACT);
        assert_eq!(step_bilateral_at(&rec, &rec, p_c, p_out_c), E_CALLER_CONTRACT);
    }

    // Aliasing `rec_a == rec_b` with disjoint `coupling` and `out` succeeds.
    // SAFETY: `rec` and `coupling` are live locals disjoint from `out`.
    let tag = unsafe { step_bilateral_at(&rec, &rec, &coupling, &mut out) };
    assert_eq!(tag, 0);
    assert_eq!(out.regime_a_tag, 0);
    assert_eq!(out.regime_b_tag, 0);
    assert_eq!(out.tempo_advantage_a, 1);
    assert_eq!(out.basin_b_margin, 500_000);
    assert_eq!(out.basin_b_breached, 0);
    assert_eq!(out.chattering_a, 0);
    assert_eq!(out.reserved, [0u8; 4]);
}

// ---------------------------------------------------------------------------
// The control: an arena clear of the guard answers normally.
// ---------------------------------------------------------------------------

#[test]
fn the_same_calls_answer_normally_an_arena_of_65536_bytes_above_the_floor() {
    let arena = Arena::new();
    let at = arena.start();
    #[cfg(not(miri))]
    {
        let (start, end) = store_span();
        assert!(at >= end, "the heap arena lies above the store");
        assert!(
            at - start >= STORE_BYTES,
            "the arena is at least 65536 bytes above the floor: {} vs {}",
            at - start,
            STORE_BYTES
        );
    }
    assert!(!store_overlaps(at, 320), "and the gate sees it as clear");

    // The record goes in the arena, the output in a local.
    // SAFETY: the arena is 8-aligned, 320 bytes long, and clear of the store.
    unsafe { core::ptr::write(at as *mut StateRec, buffered_record()) };
    let mut out = regime_out();
    // SAFETY: both pointers are aligned, live, and outside the store.
    let tag = unsafe { step_at(at as *const StateRec, &mut out) };
    assert_eq!(tag, 0, "the buffered branch");
    assert_eq!(out.payload_0, 0, "no payload");
    assert_eq!(out.payload_1, 0, "no payload");

    // accept over the same record: the readings fold to a single floor, which is an
    // interior verdict (0), and nothing is refused as a contract fault.
    let mut verdict = verdict_out();
    // SAFETY: as above.
    let status = unsafe { accept_at(at as *const StateRec, &mut verdict) };
    assert_eq!(status, 0, "interior");
    assert_eq!(verdict.margin, 0, "an interior verdict names no site and no margin");

    // diagnose over one triple placed in the arena.
    // SAFETY: 32 bytes of the 320-byte arena, 8-aligned.
    unsafe { core::ptr::write(at as *mut StepTriple, triple(900_000, 700_000, 800_000, 850_000, 0, 1000)) };
    let mut diagnosis = diagnosis_out();
    // SAFETY: one triple at `at`, output is a live local, both clear of the store.
    let status = unsafe { diagnose_at(at as *const StepTriple, 1, &mut diagnosis) };
    assert_eq!(status, 0, "the fold ran");
    assert_eq!(diagnosis.binding_axis, 2, "binding axis 2 is the vital plane");
    assert_eq!(diagnosis.absorbed, 0);
    assert_eq!(diagnosis.ruin_step, -1, "no ruin on this trajectory");

    // vectors_hash into the arena.
    // SAFETY: 32 bytes of an aligned, clear arena.
    let status = unsafe { vectors_hash_at(at as *mut [u8; 32]) };
    assert_eq!(status, 0);
    // SAFETY: the call just wrote 32 bytes at `at`.
    let digest = unsafe { core::slice::from_raw_parts(at as *const u8, 4) };
    assert_eq!(digest, &[0x1c, 0x19, 0x46, 0x1b], "the fixture's digest prefix");
}


