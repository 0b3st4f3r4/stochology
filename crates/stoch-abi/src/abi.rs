//! The one module that touches a caller's memory.
//!
//! Everything in this file is the linear boundary of the archived design document
//! (`02-arquitetura.md` §2): the pointer gates, the seven function exports (eight including
//! linear memory) and their pointer forms. Nothing outside this file may reach a raw pointer, which is what the
//! crate-level `deny` and the single `allow` below make checkable rather than
//! conventional: a second boundary would need a second `allow`, and a second `allow`
//! is what the boundary test refuses.
//!
//! The port adds nothing to the core. It reads bytes, delegates to safe wire
//! codecs in `codec.rs` and `stoch_core`, and writes bytes back; every predicate
//! is the core's own.

#![allow(unsafe_code)]

use core::mem::{align_of, size_of};
use core::sync::atomic::AtomicU64;

use stoch_core::{DiagnosisFold, Site, StepReading, UnparsableReason, Verdict};

use crate::codec::{
    accept_record, accept_step_stages_1_3_record, accept_step_stages_4_5_record,
    diagnosis_to_wire, encode_verdict, step_bilateral_record, step_record, triple_to_reading,
    validate_sentence_record, BilateralCouplingRec, BilateralOut, DiagnosisOut, RegimeOut,
    StateRec, StepTriple, VerdictOut, ABI_VERSION, E_CALLER_CONTRACT, MAX_STEPS,
};

// ---------------------------------------------------------------------------
// Pointers: refused before they are read.
// ---------------------------------------------------------------------------

/// Whether `len` bytes at `ptr` lie wholly inside this module's memory.
///
/// On wasm32 the memory size is an instruction away, so a pointer that a truncated
/// `i32` or an overflowed arena offset produced is refused instead of trapping. On
/// the host the test harness owns the pointer and the range check is the allocator's;
/// the function returns `true` so that the same code path is exercised natively.
#[inline]
fn in_memory(ptr: usize, len: usize) -> bool {
    #[cfg(target_arch = "wasm32")]
    {
        let bytes = core::arch::wasm32::memory_size(0).saturating_mul(65536);
        match ptr.checked_add(len) {
            Some(end) => end <= bytes,
            None => false,
        }
    }
    #[cfg(not(target_arch = "wasm32"))]
    {
        let _ = (ptr, len);
        true
    }
}

/// Zeroed static guard reserving the 81,920-byte overlap floor (`MAX_STEPS * 80`) in `.bss`.
///
/// `diagnose_at` folds directly into a stack-local `DiagnosisFold` and never writes to
/// static memory; this guard exists solely so `store_span()` and `store_overlaps()`
/// preserve the module's reserved address range against misplaced caller arenas without
/// emitting 81,920 zero bytes into the `.wasm` data segment or using `UnsafeCell`.
const GUARD_WORDS: usize = (MAX_STEPS * size_of::<StepReading>()) / size_of::<AtomicU64>();

const _: () = {
    assert!(GUARD_WORDS * size_of::<AtomicU64>() == MAX_STEPS * size_of::<StepReading>());
};

#[repr(C, align(8))]
struct StaticGuard([AtomicU64; GUARD_WORDS]);

static STATIC_GUARD: StaticGuard = StaticGuard([const { AtomicU64::new(0) }; GUARD_WORDS]);

/// The byte range `[start, end)` this module's own static guard occupies.
#[inline]
pub fn store_span() -> (usize, usize) {
    let start = core::ptr::addr_of!(STATIC_GUARD) as usize;
    (start, start + size_of::<StaticGuard>())
}

/// Whether `[ptr, ptr + len)` intersects this module's static guard.
///
/// The empty interval at a boundary does not intersect: a zero-length input is not
/// a claim on any byte. A range whose end cannot be represented counts as an
/// intersection, because its extent is unknown and the guard is the only thing it
/// can be assumed to reach.
#[inline]
pub fn store_overlaps(ptr: usize, len: usize) -> bool {
    if len == 0 {
        return false;
    }
    let (start, end) = store_span();
    match ptr.checked_add(len) {
        Some(tail) => ptr < end && start < tail,
        None => true,
    }
}

/// Whether `[a_start, a_start + a_len)` and `[b_start, b_start + b_len)` intersect.
#[inline]
fn ranges_overlap(a_start: usize, a_len: usize, b_start: usize, b_len: usize) -> bool {
    if a_len == 0 || b_len == 0 {
        return false;
    }
    let Some(a_end) = a_start.checked_add(a_len) else {
        return true;
    };
    let Some(b_end) = b_start.checked_add(b_len) else {
        return true;
    };
    a_start < b_end && b_start < a_end
}

/// Whether a record pointer may be read or written: non-null, aligned, in memory,
/// and not inside the module's own static guard.
#[inline]
fn admissible(ptr: usize, len: usize, align: usize) -> bool {
    ptr != 0 && ptr.is_multiple_of(align) && in_memory(ptr, len) && !store_overlaps(ptr, len)
}

// ---------------------------------------------------------------------------
// The seven function exports.
// ---------------------------------------------------------------------------

/// The handshake version, `02` §2.1.
///
/// Returns [`ABI_VERSION`] and never fails: it is the export an adapter calls before
/// it trusts any other.
#[no_mangle]
pub extern "C" fn abi_version() -> i64 {
    ABI_VERSION
}

/// Write the 32-byte digest of the fixture at `out`, `02` §2.1.
///
/// Returns `0` on success, [`E_CALLER_CONTRACT`] for a null or out-of-memory pointer.
///
/// # Safety
///
/// `out` must be null or a valid linear-memory pointer to 32 writable bytes.
#[no_mangle]
pub unsafe extern "C" fn vectors_hash(out: i32) -> i32 {
    // SAFETY: the pointer is validated by `vectors_hash_at`, which checks null,
    // alignment and range before the single store.
    unsafe { vectors_hash_at(out as usize as *mut [u8; 32]) }
}

/// Take one step and write its regime, `02` §2.1 and §2.4.
///
/// Returns the regime tag `0 ..= 5` on success, or a negative code: the core's
/// `-1 ..= -12` for a refusal of the state, [`E_CALLER_CONTRACT`] for a fault of the
/// record. On any negative return `out` is untouched.
///
/// # Safety
///
/// `rec` and `out` must be valid linear-memory pointers to `StateRec` and `RegimeOut`
/// respectively, or null/misaligned pointers (which are refused with [`E_CALLER_CONTRACT`]).
#[no_mangle]
pub unsafe extern "C" fn step(rec: i32, out: i32) -> i32 {
    // SAFETY: both pointers are validated inside `step_at`.
    unsafe {
        step_at(
            rec as usize as *const StateRec,
            out as usize as *mut RegimeOut,
        )
    }
}

/// Evaluate coupled actor `A` and counterpart `B` under bilateral tempo and basin constraints.
///
/// Returns actor `A`'s effective regime tag `0 ..= 5` on success, or a negative code:
/// the core's `-1 ..= -12` for a refusal of either state or coupling parameter, or
/// [`E_CALLER_CONTRACT`] for a caller/pointer/overlap fault. On any negative return `out`
/// is untouched. `rec_a` and `rec_b` may alias each other; `out` must be disjoint from
/// `rec_a`, `rec_b`, and `coupling`.
///
/// # Safety
///
/// `rec_a`, `rec_b`, `coupling`, and `out` must be valid linear-memory pointers to
/// `StateRec`, `StateRec`, `BilateralCouplingRec`, and `BilateralOut` respectively, or
/// null/misaligned/overlapping pointers (which are refused with [`E_CALLER_CONTRACT`]).
#[no_mangle]
pub unsafe extern "C" fn step_bilateral(
    rec_a: i32,
    rec_b: i32,
    coupling: i32,
    out: i32,
) -> i32 {
    // SAFETY: all four pointers are validated inside `step_bilateral_at`.
    unsafe {
        step_bilateral_at(
            rec_a as usize as *const StateRec,
            rec_b as usize as *const StateRec,
            coupling as usize as *const BilateralCouplingRec,
            out as usize as *mut BilateralOut,
        )
    }
}

/// Judge one transcript and write its verdict, `02` §2.1 and §2.2.
///
/// Returns the verdict tag `0 ..= 3`, or a negative code. On any negative return
/// `out` is untouched.
///
/// # Safety
///
/// `rec` and `out` must be valid linear-memory pointers to `StateRec` and `VerdictOut`
/// respectively, or null/misaligned pointers (which are refused with [`E_CALLER_CONTRACT`]).
#[no_mangle]
pub unsafe extern "C" fn accept(rec: i32, out: i32) -> i32 {
    // SAFETY: both pointers are validated inside `accept_at`.
    unsafe {
        accept_at(
            rec as usize as *const StateRec,
            out as usize as *mut VerdictOut,
        )
    }
}

/// Judge an ordered N-step sentence under Appendix B.1 two-pass semantics.
///
/// Returns the verdict tag `0 ..= 3`, or a negative code. On any negative return
/// `out` is untouched.
///
/// # Safety
///
/// `recs` must point to `len` readable [`StateRec`] records and `out` to a disjoint
/// writable [`VerdictOut`] in linear memory, or invalid pointers/lengths (which are
/// refused with [`E_CALLER_CONTRACT`]).
#[no_mangle]
pub unsafe extern "C" fn accept_sentence(recs: i32, len: i32, out: i32) -> i32 {
    // SAFETY: all three arguments are validated inside `accept_sentence_at`.
    unsafe {
        accept_sentence_at(
            recs as usize as *const StateRec,
            len,
            out as usize as *mut VerdictOut,
        )
    }
}

/// Fold a finished trajectory and write its diagnosis, `02` §2.1 and §8.1.
///
/// Returns `0` on success, [`E_CALLER_CONTRACT`] for a null, misaligned or
/// out-of-memory pointer, for a `len` outside `0 ..= `[`MAX_STEPS`], for a flag
/// outside `0 | 1`, for an absorbed step that carries a vital reading, or for a
/// reserve outside `0 ..= `[`stoch_core::MAX_ABS`]; returns
/// [`stoch_core::Error::ScaleOverflow`]`::code()` for a reading off the declared scale.
/// On any negative return `out` is untouched.
///
/// # Safety
///
/// `triples` must point to `len` readable [`StepTriple`] records and `out` to a
/// writable [`DiagnosisOut`] in linear memory, or invalid pointers/lengths (which
/// are refused with [`E_CALLER_CONTRACT`]).
#[no_mangle]
pub unsafe extern "C" fn diagnose(triples: i32, len: i32, out: i32) -> i32 {
    // SAFETY: all three arguments are validated inside `diagnose_at`.
    unsafe {
        diagnose_at(
            triples as usize as *const StepTriple,
            len,
            out as usize as *mut DiagnosisOut,
        )
    }
}

// ---------------------------------------------------------------------------
// The port proper. These functions take real pointers so that the host tests
// exercise the same code the wasm exports run.
// ---------------------------------------------------------------------------

/// The pointer form of [`vectors_hash`].
///
/// # Safety
///
/// `out` must be null or point to 32 writable bytes inside this module's memory.
pub unsafe fn vectors_hash_at(out: *mut [u8; 32]) -> i32 {
    if out.is_null() || !admissible(out as usize, size_of::<[u8; 32]>(), align_of::<[u8; 32]>()) {
        return E_CALLER_CONTRACT;
    }
    let digest = stoch_core::vectors_hash();
    // SAFETY: the caller contract above places 32 writable bytes at `out`, and the
    // pointer was checked non-null, aligned and in range.
    unsafe { core::ptr::write(out, digest) };
    0
}

/// The pointer form of [`step`].
///
/// # Safety
///
/// `rec` must point to a readable [`StateRec`] and `out` to a writable
/// [`RegimeOut`], both inside this module's memory.
pub unsafe fn step_at(rec: *const StateRec, out: *mut RegimeOut) -> i32 {
    if rec.is_null()
        || out.is_null()
        || !admissible(rec as usize, size_of::<StateRec>(), align_of::<StateRec>())
        || !admissible(out as usize, size_of::<RegimeOut>(), align_of::<RegimeOut>())
    {
        return E_CALLER_CONTRACT;
    }

    // SAFETY: `rec` is aligned and in range for a whole `StateRec`, and the struct is
    // `Copy` and carries no invalid bit pattern, so the read is a copy of caller
    // bytes and creates no reference into caller memory.
    let record = unsafe { core::ptr::read(rec) };

    let (tag, written) = match step_record(&record) {
        Ok(result) => result,
        Err(code) => return code,
    };
    // SAFETY: the output pointer was checked aligned and in range for 64 bytes, and
    // the record is assembled in full before this store.
    unsafe { core::ptr::write(out, written) };

    tag
}

/// The pointer form of [`step_bilateral`].
///
/// Allows `rec_a == rec_b`; requires `out` to be disjoint from `rec_a`, `rec_b`, and
/// `coupling`, and all four pointers to be non-null, aligned, in linear memory, and
/// clear of `STATIC_GUARD`. On any negative return `out` is untouched.
///
/// # Safety
///
/// `rec_a` and `rec_b` must point to readable [`StateRec`] records, `coupling` to a
/// readable [`BilateralCouplingRec`], and `out` to a disjoint writable [`BilateralOut`],
/// all inside this module's memory.
pub unsafe fn step_bilateral_at(
    rec_a: *const StateRec,
    rec_b: *const StateRec,
    coupling: *const BilateralCouplingRec,
    out: *mut BilateralOut,
) -> i32 {
    if rec_a.is_null()
        || rec_b.is_null()
        || coupling.is_null()
        || out.is_null()
        || !admissible(rec_a as usize, size_of::<StateRec>(), align_of::<StateRec>())
        || !admissible(rec_b as usize, size_of::<StateRec>(), align_of::<StateRec>())
        || !admissible(
            coupling as usize,
            size_of::<BilateralCouplingRec>(),
            align_of::<BilateralCouplingRec>(),
        )
        || !admissible(
            out as usize,
            size_of::<BilateralOut>(),
            align_of::<BilateralOut>(),
        )
        || ranges_overlap(
            rec_a as usize,
            size_of::<StateRec>(),
            out as usize,
            size_of::<BilateralOut>(),
        )
        || ranges_overlap(
            rec_b as usize,
            size_of::<StateRec>(),
            out as usize,
            size_of::<BilateralOut>(),
        )
        || ranges_overlap(
            coupling as usize,
            size_of::<BilateralCouplingRec>(),
            out as usize,
            size_of::<BilateralOut>(),
        )
    {
        return E_CALLER_CONTRACT;
    }

    // SAFETY: each input pointer is non-null, aligned, in range, and disjoint from `out`;
    // the wire structs are `Copy` with no invalid bit patterns.
    let record_a = unsafe { core::ptr::read(rec_a) };
    let record_b = unsafe { core::ptr::read(rec_b) };
    let coupling_rec = unsafe { core::ptr::read(coupling) };

    let (tag, written) = match step_bilateral_record(&record_a, &record_b, &coupling_rec) {
        Ok(result) => result,
        Err(code) => return code,
    };
    // SAFETY: `out` was checked non-null, aligned, in range for 160 bytes, and disjoint
    // from all inputs; the record is assembled in full before this store.
    unsafe { core::ptr::write(out, written) };

    tag
}

/// The pointer form of [`accept`].
///
/// # Safety
///
/// `rec` must point to a readable [`StateRec`] and `out` to a writable
/// [`VerdictOut`], both inside this module's memory.
pub unsafe fn accept_at(rec: *const StateRec, out: *mut VerdictOut) -> i32 {
    if rec.is_null()
        || out.is_null()
        || !admissible(rec as usize, size_of::<StateRec>(), align_of::<StateRec>())
        || !admissible(out as usize, size_of::<VerdictOut>(), align_of::<VerdictOut>())
    {
        return E_CALLER_CONTRACT;
    }

    // SAFETY: as in `step_at`; the pointer is aligned and in range for a `StateRec`.
    let record = unsafe { core::ptr::read(rec) };

    let (tag, written) = match accept_record(&record) {
        Ok(result) => result,
        Err(code) => return code,
    };
    // SAFETY: the output pointer was checked aligned and in range for 64 bytes, and
    // the record is assembled in full before this store.
    unsafe { core::ptr::write(out, written) };

    tag
}

/// The pointer form of [`accept_sentence`].
///
/// Executes Pass 1 (`Stages 1–3`) across all `len` records before Pass 2 (`Stages 4–5`)
/// in `O(1)` stack space, matching `stoch_core::accept_sentence`.
///
/// # Safety
///
/// `recs` must point to `len` readable [`StateRec`] records and `out` to a disjoint
/// writable [`VerdictOut`] inside this module's memory; `len` must satisfy `0 ..= MAX_STEPS`.
pub unsafe fn accept_sentence_at(recs: *const StateRec, len: i32, out: *mut VerdictOut) -> i32 {
    if out.is_null() || !admissible(out as usize, size_of::<VerdictOut>(), align_of::<VerdictOut>()) {
        return E_CALLER_CONTRACT;
    }
    if len < 0 {
        return E_CALLER_CONTRACT;
    }
    let len = len as usize;
    if len > MAX_STEPS {
        return E_CALLER_CONTRACT;
    }
    if len == 0 {
        let (tag, written) = encode_verdict(Verdict::Unparsable {
            reason: UnparsableReason::Skeleton,
        });
        // SAFETY: `out` was checked non-null, aligned, in range, and clear of the guard.
        unsafe { core::ptr::write(out, written) };
        return tag;
    }

    let Some(in_bytes) = len.checked_mul(size_of::<StateRec>()) else {
        return E_CALLER_CONTRACT;
    };
    if recs.is_null()
        || !admissible(recs as usize, in_bytes, align_of::<StateRec>())
        || ranges_overlap(
            recs as usize,
            in_bytes,
            out as usize,
            size_of::<VerdictOut>(),
        )
    {
        return E_CALLER_CONTRACT;
    }

    // Pass 0: validate wire fields, Transcript::seal, and pre-stage SitePropositionMismatch
    // across every step before any verdict is written to `out`.
    let mut index = 0usize;
    while index < len {
        // SAFETY: `[recs, recs + len)` is aligned, in range, and disjoint from `out`.
        let record = unsafe { core::ptr::read(recs.add(index)) };
        if let Err(code) = validate_sentence_record(&record) {
            return code;
        }
        index += 1;
    }

    // Pass 1: Stages 1–3 across all steps before any Stage 4 fold.
    let mut index = 0usize;
    while index < len {
        // SAFETY: `[recs, recs + len)` is aligned, in range, and disjoint from `out`.
        let record = unsafe { core::ptr::read(recs.add(index)) };
        match accept_step_stages_1_3_record(&record) {
            Ok(Some(early)) => {
                let (tag, written) = encode_verdict(early);
                // SAFETY: `out` was checked writable for 64 bytes and disjoint from `recs`.
                unsafe { core::ptr::write(out, written) };
                return tag;
            }
            Ok(None) => {}
            Err(code) => return code,
        }
        index += 1;
    }

    // Pass 2: Stages 4–5 step by step, halting on earliest Unparsable/Collapse.
    let mut best_boundary: Option<(Site, i64)> = None;
    let mut index = 0usize;
    while index < len {
        // SAFETY: `[recs, recs + len)` is aligned, in range, and disjoint from `out`.
        let record = unsafe { core::ptr::read(recs.add(index)) };
        let verdict = match accept_step_stages_4_5_record(&record) {
            Ok(v) => v,
            Err(code) => return code,
        };
        match verdict {
            v @ (Verdict::Unparsable { .. } | Verdict::Collapse { .. }) => {
                let (tag, written) = encode_verdict(v);
                // SAFETY: `out` was checked writable for 64 bytes and disjoint from `recs`.
                unsafe { core::ptr::write(out, written) };
                return tag;
            }
            Verdict::Boundary { site, margin } => match best_boundary {
                Some((_, best_margin)) if margin >= best_margin => {}
                _ => best_boundary = Some((site, margin)),
            },
            Verdict::Interior => {}
        }
        index += 1;
    }

    let final_verdict = match best_boundary {
        Some((site, margin)) => Verdict::Boundary { site, margin },
        None => Verdict::Interior,
    };
    let (tag, written) = encode_verdict(final_verdict);
    // SAFETY: `out` was checked writable for 64 bytes and disjoint from `recs`.
    unsafe { core::ptr::write(out, written) };
    tag
}

/// The pointer form of [`diagnose`].
///
/// # Safety
///
/// `triples` must point to `len` readable [`StepTriple`] records and `out` to a
/// writable [`DiagnosisOut`], both inside this module's memory; `len` must be
/// non-negative.
pub unsafe fn diagnose_at(triples: *const StepTriple, len: i32, out: *mut DiagnosisOut) -> i32 {
    if out.is_null() || !admissible(out as usize, size_of::<DiagnosisOut>(), align_of::<DiagnosisOut>()) {
        return E_CALLER_CONTRACT;
    }
    if len < 0 {
        return E_CALLER_CONTRACT;
    }
    let len = len as usize;
    if len > MAX_STEPS {
        return E_CALLER_CONTRACT;
    }
    if len > 0
        && (triples.is_null()
            || !admissible(
                triples as usize,
                len * size_of::<StepTriple>(),
                align_of::<StepTriple>(),
            ))
    {
        return E_CALLER_CONTRACT;
    }

    let mut fold = DiagnosisFold::new();
    let mut index = 0usize;
    while index < len {
        // SAFETY: the input range was checked to hold `len` triples; each read is a
        // copy of an aligned, in-range record.
        let triple = unsafe { core::ptr::read(triples.add(index)) };
        let reading = match triple_to_reading(&triple) {
            Ok(reading) => reading,
            Err(code) => return code,
        };
        fold.push(reading);
        index += 1;
    }

    let view = fold.finish().observe();
    let written = diagnosis_to_wire(&view);
    // SAFETY: the output pointer was checked aligned and in range for 56 bytes, and
    // the record is assembled in full before this store.
    unsafe { core::ptr::write(out, written) };

    0
}

// ---------------------------------------------------------------------------
// Unit tests for the gates that can be exercised without a caller's arena.
// ---------------------------------------------------------------------------

#[cfg(test)]
mod port_tests {
    use super::*;

    #[test]
    fn the_version_is_three_and_never_zero() {
        assert_eq!(abi_version(), 3);
        assert_eq!(ABI_VERSION, 3);
    }

    #[test]
    fn a_null_or_misaligned_pointer_is_a_caller_contract_fault() {
        // SAFETY: null pointers are exactly what this test asserts are refused.
        unsafe {
            assert_eq!(vectors_hash_at(core::ptr::null_mut()), E_CALLER_CONTRACT);
            assert_eq!(step_at(core::ptr::null(), core::ptr::null_mut()), E_CALLER_CONTRACT);
            assert_eq!(
                step_bilateral_at(
                    core::ptr::null(),
                    core::ptr::null(),
                    core::ptr::null(),
                    core::ptr::null_mut(),
                ),
                E_CALLER_CONTRACT
            );
            assert_eq!(accept_at(core::ptr::null(), core::ptr::null_mut()), E_CALLER_CONTRACT);
            assert_eq!(
                accept_sentence_at(core::ptr::null(), 0, core::ptr::null_mut()),
                E_CALLER_CONTRACT
            );
            assert_eq!(diagnose_at(core::ptr::null(), 0, core::ptr::null_mut()), E_CALLER_CONTRACT);

            assert_eq!(vectors_hash(0), E_CALLER_CONTRACT);
            assert_eq!(step(0, 0), E_CALLER_CONTRACT);
            assert_eq!(step_bilateral(0, 0, 0, 0), E_CALLER_CONTRACT);
            assert_eq!(accept(0, 0), E_CALLER_CONTRACT);
            assert_eq!(accept_sentence(0, 0, 0), E_CALLER_CONTRACT);
            assert_eq!(diagnose(0, 0, 0), E_CALLER_CONTRACT);
        }
        assert!(!admissible(0, 8, 8));
        assert!(store_overlaps(usize::MAX, 1));
    }
}

#[cfg(kani)]
mod kani_proofs {
    use super::*;

    #[kani::proof]
    fn verify_admissible_rejects_null_misaligned_and_guard_overlap() {
        assert!(!admissible(0, 8, 8));
        let (start, end) = store_span();
        assert!(start < end);
        assert!(store_overlaps(start, 1));
        assert!(store_overlaps(end - 1, 1));
        assert!(!store_overlaps(end, 1));
        assert!(!store_overlaps(start, 0));
        assert!(!admissible(0, 8, 8));
        assert!(store_overlaps(usize::MAX, 1));
        assert!(!admissible(start, 8, 8));

        let addr: usize = kani::any();
        let len: usize = kani::any();
        kani::assume(len > 0);
        if admissible(addr, len, 8) {
            assert!(addr != 0);
            assert!(addr % 8 == 0);
            assert!(!store_overlaps(addr, len));
        }
    }

    #[kani::proof]
    fn verify_step_at_null_and_valid_roundtrip() {
        let mut out = RegimeOut {
            payload_0: 111,
            payload_1: 222,
            payload_2: 333,
            reserved: [9; 48],
        };
        let sentinel = out;
        // SAFETY: passing null `rec` explicitly tests caller-contract refusal.
        let rc_null = unsafe { step_at(core::ptr::null(), &raw mut out) };
        assert_eq!(rc_null, E_CALLER_CONTRACT);
        assert_eq!(out, sentinel);

        let rec = StateRec {
            instrument: 1,
            missing_slot: 0,
            l: kani::any(),
            u: kani::any(),
            c: kani::any(),
            b: kani::any(),
            r: kani::any(),
            tts: kani::any(),
            ttr_eff: kani::any(),
            n_eff: kani::any(),
            defect: 0,
            reversible: kani::any(),
            gov_corrupt: kani::any(),
            vital_floor: kani::any(),
            gov_floor: kani::any(),
            tape: kani::any(),
            site: 0,
            accept_threshold: 0,
            band_width: 0,
            guard: [500_000; 7],
            budget: 0,
            elapsed: 0,
            proposition: 0,
            step_index: -1,
            lethal_omission: kani::any(),
            reopen_sealed: kani::any(),
            clocks_missing: kani::any(),
            basin_unverified: kani::any(),
            initiative: kani::any(),
            metis_firewall_breached: kani::any(),
            commitment_unbonded: kani::any(),
            reserved1: [0; 28],
        };
        let mut out_sym = sentinel;
        // SAFETY: `rec` and `out_sym` are aligned stack values of exact struct sizes.
        let rc = unsafe { step_at(&raw const rec, &raw mut out_sym) };
        if rc < 0 {
            assert_eq!(out_sym, sentinel);
        } else {
            assert!((0..=5).contains(&rc));
        }
    }

    #[kani::proof]
    fn verify_step_bilateral_at_null_and_bounds() {
        let sentinel_reg = RegimeOut {
            payload_0: 111,
            payload_1: 222,
            payload_2: 333,
            reserved: [9; 48],
        };
        let sentinel = BilateralOut {
            regime_a_tag: -7,
            regime_b_tag: -7,
            regime_a: sentinel_reg,
            regime_b: sentinel_reg,
            basin_b_margin: -7,
            tempo_advantage_a: -7,
            basin_b_breached: -7,
            chattering_a: -7,
            reserved: [9; 4],
        };
        let mut out = sentinel;
        // SAFETY: null pointers explicitly test caller-contract refusal.
        let rc_null = unsafe {
            step_bilateral_at(
                core::ptr::null(),
                core::ptr::null(),
                core::ptr::null(),
                &raw mut out,
            )
        };
        assert_eq!(rc_null, E_CALLER_CONTRACT);
        assert_eq!(out, sentinel);

        let rec = StateRec {
            instrument: 0,
            missing_slot: 0,
            l: 400,
            u: 800,
            c: 200,
            b: 0,
            r: 1000,
            tts: 11,
            ttr_eff: 10,
            n_eff: 1000,
            defect: 0,
            reversible: 1,
            gov_corrupt: 0,
            vital_floor: 0,
            gov_floor: 0,
            tape: 1,
            site: 0,
            accept_threshold: 0,
            band_width: 0,
            guard: [1_000_000; 7],
            budget: 0,
            elapsed: 0,
            proposition: 0,
            step_index: -1,
            lethal_omission: 0,
            reopen_sealed: 0,
            clocks_missing: 0,
            basin_unverified: 0,
            initiative: kani::any(),
            metis_firewall_breached: kani::any(),
            commitment_unbonded: kani::any(),
            reserved1: [0; 28],
        };
        let tl_a: i16 = kani::any();
        let tl_b: i16 = kani::any();
        let td_a: i16 = kani::any();
        let tol_b: i16 = kani::any();
        let load_b: i16 = kani::any();
        let spill: i16 = kani::any();
        let coupling = BilateralCouplingRec {
            tau_loop_a: i64::from(tl_a),
            tau_loop_b: i64::from(tl_b),
            tau_dwell_a: i64::from(td_a),
            basin_tol_b: i64::from(tol_b),
            basin_load_b: i64::from(load_b),
            spillover_a_to_b: i64::from(spill),
        };
        let mut out_sym = sentinel;
        // SAFETY: `rec`, `coupling`, and `out_sym` are aligned stack structs; `rec_a == rec_b`
        // is allowed while `out_sym` is disjoint from both inputs.
        let rc = unsafe {
            step_bilateral_at(&raw const rec, &raw const rec, &raw const coupling, &raw mut out_sym)
        };
        if rc < 0 {
            assert_eq!(out_sym, sentinel);
        } else {
            assert!((0..=5).contains(&rc));
            assert_eq!(out_sym.regime_a_tag, rc);
            assert!((0..=5).contains(&out_sym.regime_b_tag));
            assert!((0..=stoch_core::SCALE).contains(&out_sym.basin_b_margin));
            assert!(out_sym.tempo_advantage_a == 0 || out_sym.tempo_advantage_a == 1);
            assert!(out_sym.basin_b_breached == 0 || out_sym.basin_b_breached == 1);
            assert!(out_sym.chattering_a == 0 || out_sym.chattering_a == 1);
            assert_eq!(out_sym.reserved, [0; 4]);
        }
    }

    #[kani::proof]
    #[kani::unwind(6)]
    fn verify_diagnose_at_length_bounds() {
        let mut out = DiagnosisOut {
            binding_axis: 7,
            absorbed: 0,
            s_epi: -1,
            s_vital: -1,
            s_gov: -1,
            ruin_step: -1,
            terminal_reserve: 0,
            theta_basin: -1,
        };
        let bad_len: i32 = kani::any();
        kani::assume(bad_len < 0 || (bad_len as usize) > MAX_STEPS);
        let dummy = StepTriple {
            s_epi: 500_000,
            s_vital: 500_000,
            s_gov: 500_000,
            theta_basin: 500_000,
            absorbed: 0,
            reserve: 100,
        };
        let before = out;
        // SAFETY: `dummy` and `out` are valid aligned stack structs.
        let rc_bad = unsafe { diagnose_at(&raw const dummy, bad_len, &raw mut out) };
        assert_eq!(rc_bad, E_CALLER_CONTRACT);
        assert_eq!(out, before);

        let triples = [dummy; 2];
        let small_len: i32 = kani::any();
        kani::assume((0..=2).contains(&small_len));
        // SAFETY: `triples` spans 2 valid aligned `StepTriple` items and `small_len in 0..=2`.
        let rc_ok = unsafe { diagnose_at(triples.as_ptr(), small_len, &raw mut out) };
        assert_eq!(rc_ok, 0);
    }
}
