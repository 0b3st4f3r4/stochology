//! The one module that touches a caller's memory.
//!
//! Everything in this file is the linear boundary of the archived design document
//! (`02-arquitetura.md` §2): the pointer gates, the five exports and their pointer
//! forms. Nothing outside this file may reach a raw pointer, which is what the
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

use stoch_core::{DiagnosisFold, StepReading};

use crate::codec::{
    accept_record, diagnosis_to_wire, step_record, triple_to_reading, DiagnosisOut, RegimeOut,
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

/// Whether a record pointer may be read or written: non-null, aligned, in memory,
/// and not inside the module's own static guard.
#[inline]
fn admissible(ptr: usize, len: usize, align: usize) -> bool {
    ptr != 0 && ptr.is_multiple_of(align) && in_memory(ptr, len) && !store_overlaps(ptr, len)
}

// ---------------------------------------------------------------------------
// The five exports.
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
    let address = out as usize;
    if !admissible(address, size_of::<[u8; 32]>(), align_of::<[u8; 32]>()) {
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
    if !admissible(
        rec as usize,
        size_of::<StateRec>(),
        align_of::<StateRec>(),
    ) || !admissible(out as usize, size_of::<RegimeOut>(), align_of::<RegimeOut>())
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

/// The pointer form of [`accept`].
///
/// # Safety
///
/// `rec` must point to a readable [`StateRec`] and `out` to a writable
/// [`VerdictOut`], both inside this module's memory.
pub unsafe fn accept_at(rec: *const StateRec, out: *mut VerdictOut) -> i32 {
    if !admissible(
        rec as usize,
        size_of::<StateRec>(),
        align_of::<StateRec>(),
    ) || !admissible(out as usize, size_of::<VerdictOut>(), align_of::<VerdictOut>())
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

/// The pointer form of [`diagnose`].
///
/// # Safety
///
/// `triples` must point to `len` readable [`StepTriple`] records and `out` to a
/// writable [`DiagnosisOut`], both inside this module's memory; `len` must be
/// non-negative.
pub unsafe fn diagnose_at(triples: *const StepTriple, len: i32, out: *mut DiagnosisOut) -> i32 {
    if !admissible(out as usize, size_of::<DiagnosisOut>(), align_of::<DiagnosisOut>()) {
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
        && !admissible(
            triples as usize,
            len * size_of::<StepTriple>(),
            align_of::<StepTriple>(),
        )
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
    fn the_version_is_one_and_never_zero() {
        assert_eq!(abi_version(), 1);
        assert_eq!(ABI_VERSION, 1);
    }

    #[test]
    fn a_null_or_misaligned_pointer_is_a_caller_contract_fault() {
        // SAFETY: null pointers are exactly what this test asserts are refused.
        unsafe {
            assert_eq!(vectors_hash_at(core::ptr::null_mut()), E_CALLER_CONTRACT);
            assert_eq!(step_at(core::ptr::null(), core::ptr::null_mut()), E_CALLER_CONTRACT);
            assert_eq!(accept_at(core::ptr::null(), core::ptr::null_mut()), E_CALLER_CONTRACT);
            assert_eq!(diagnose_at(core::ptr::null(), 0, core::ptr::null_mut()), E_CALLER_CONTRACT);

            assert_eq!(vectors_hash(0), E_CALLER_CONTRACT);
            assert_eq!(step(0, 0), E_CALLER_CONTRACT);
            assert_eq!(accept(0, 0), E_CALLER_CONTRACT);
            assert_eq!(diagnose(0, 0, 0), E_CALLER_CONTRACT);
        }
        assert!(store_overlaps(usize::MAX, 1));
    }
}
