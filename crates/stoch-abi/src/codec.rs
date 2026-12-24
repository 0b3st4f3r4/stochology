//! Safe wire layout definitions, compile-time `abi.toml` bindings, and field gates.
//!
//! All `#[repr(C)]` record layouts, `abi.toml` constants, and safe conversions
//! between wire records and `stoch_core` types live here without raw pointers.

use core::mem::{align_of, size_of};

use stoch_core::{
    accept as accept_core, accept_step_stages_1_3, accept_step_stages_4_5, step as step_core,
    step_bilateral as step_bilateral_core, Assessment, AxisReading, AxialReadings,
    BilateralCoupling, Bounds, Budget, Capacity, ContingencyTape, ControlTape, Declared,
    DiagnosisView, Guards, InitiativePosture, Instrument, MissingSlot, Params, Proposition,
    Regime, Score, Sentence, SevenReadings, Site, State, StepReading, Thresholds, Transcript,
    Verdict, MAX_ABS, SCALE,
};

const ABI_TOML: &str = include_str!("../abi.toml");

const fn trim_ascii(mut s: &[u8]) -> &[u8] {
    while let Some((&first, rest)) = s.split_first() {
        if first == b' ' || first == b'\t' || first == b'\r' {
            s = rest;
        } else {
            break;
        }
    }
    while let Some((&last, rest)) = s.split_last() {
        if last == b' ' || last == b'\t' || last == b'\r' {
            s = rest;
        } else {
            break;
        }
    }
    s
}

const fn strip_comment(s: &[u8]) -> &[u8] {
    let mut i = 0;
    while i < s.len() {
        if s[i] == b'#' {
            let (head, _) = s.split_at(i);
            return head;
        }
        i += 1;
    }
    s
}

const fn bytes_eq(a: &[u8], b: &[u8]) -> bool {
    if a.len() != b.len() {
        return false;
    }
    let mut i = 0;
    while i < a.len() {
        if a[i] != b[i] {
            return false;
        }
        i += 1;
    }
    true
}

const fn find_byte(s: &[u8], needle: u8) -> Option<usize> {
    let mut i = 0;
    while i < s.len() {
        if s[i] == needle {
            return Some(i);
        }
        i += 1;
    }
    None
}

const fn parse_toml_i64(bytes: &[u8]) -> i64 {
    let s = trim_ascii(bytes);
    let (neg, digits) = if let Some((&first, rest)) = s.split_first() {
        if first == b'-' {
            (true, rest)
        } else {
            (false, s)
        }
    } else {
        panic!("empty integer in abi.toml")
    };
    let mut acc: i64 = 0;
    let mut saw_digit = false;
    let mut i = 0;
    while i < digits.len() {
        let b = digits[i];
        if b == b'_' {
            assert!(saw_digit, "leading underscore in abi.toml");
            i += 1;
            continue;
        }
        assert!(b >= b'0' && b <= b'9', "invalid digit in abi.toml");
        saw_digit = true;
        acc = acc * 10 + (b - b'0') as i64;
        i += 1;
    }
    assert!(saw_digit, "no digits in abi.toml");
    if neg {
        -acc
    } else {
        acc
    }
}

const fn abi_toml_i64(key: &str) -> i64 {
    let bytes = ABI_TOML.as_bytes();
    let key_bytes = key.as_bytes();
    let mut in_abi = false;
    let mut start = 0;
    while start <= bytes.len() {
        let mut end = start;
        while end < bytes.len() && bytes[end] != b'\n' {
            end += 1;
        }
        let (_, tail) = bytes.split_at(start);
        let (raw_line, _) = tail.split_at(end - start);
        let line = trim_ascii(strip_comment(raw_line));
        if !line.is_empty() {
            if let Some((&b'[', rest)) = line.split_first() {
                if let Some((&b']', sec)) = rest.split_last() {
                    in_abi = bytes_eq(trim_ascii(sec), b"abi");
                }
            } else if in_abi {
                if let Some(eq_idx) = find_byte(line, b'=') {
                    let (raw_k, raw_v_eq) = line.split_at(eq_idx);
                    let (_, raw_v) = raw_v_eq.split_at(1);
                    if bytes_eq(trim_ascii(raw_k), key_bytes) {
                        return parse_toml_i64(raw_v);
                    }
                }
            }
        }
        if end == bytes.len() {
            break;
        }
        start = end + 1;
    }
    panic!("missing [abi] key in abi.toml")
}

/// The handshake version of this boundary, `02` §2.1.
///
/// The adapter compares it against the version it was built for and refuses to run
/// against another. It is `i64` because the export is `() -> i64`: a version that
/// could alias a regime tag would be read as an action by a caller that forgot the
/// handshake.
pub const ABI_VERSION: i64 = abi_toml_i64("abi_version");

/// The caller-contract code, `02` §2.3: `-14`, `E_CALLER_CONTRACT`.
///
/// It is outside the core's closed range `-1 ..= -12` on purpose. A misaligned
/// pointer is not an inverted extent, and naming it with a state code would let a
/// caller believe the sentence had been judged.
pub const E_CALLER_CONTRACT: i32 = abi_toml_i64("e_caller_contract") as i32;

/// The arena stride of the caller, `02` §8.1: 320 bytes per step.
///
/// One stride holds a [`StateRec`] (256 bytes) and its [`RegimeOut`] (64 bytes), so a
/// caller that lays out `off_in = base + slot * ARENA_STEP_BYTES` and
/// `off_out = off_in + 256` never overlaps two steps and never writes over the input
/// it is still reading.
pub const ARENA_STEP_BYTES: usize = abi_toml_i64("arena_step_bytes") as usize;

/// The greatest trajectory length the port can fold in one call, in steps.
///
/// Matches `abi.toml`'s `max_steps` ceiling so caller arena sizing stays bounded.
/// A longer trajectory is refused with [`E_CALLER_CONTRACT`] rather than truncated.
pub const MAX_STEPS: usize = abi_toml_i64("max_steps") as usize;

/// Byte size of a wire [`BilateralCouplingRec`], pinned to `abi.toml`.
pub const BILATERAL_COUPLING_BYTES: usize = abi_toml_i64("bilateral_coupling_bytes") as usize;

/// Byte size of a wire [`BilateralOut`], pinned to `abi.toml`.
pub const BILATERAL_OUT_BYTES: usize = abi_toml_i64("bilateral_out_bytes") as usize;

/// One sealed state on the wire, `02` §2.2: 256 bytes, alignment 8.
#[repr(C)]
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub struct StateRec {
    /// `0`: instrument of observation: `0` sealed, `1` incomplete.
    pub instrument: i32,
    /// `1`: the absent slot, `1 ..= 7` when incomplete and `0` otherwise.
    pub missing_slot: i32,
    /// `2`: lower edge `l`.
    pub l: i64,
    /// `3`: upper edge `u`.
    pub u: i64,
    /// `4`: capacity `c`.
    pub c: i64,
    /// `5`: buffered amount `b`.
    pub b: i64,
    /// `6`: reserve `r`.
    pub r: i64,
    /// `7`: time to serve.
    pub tts: i64,
    /// `8`: effective time to restore.
    pub ttr_eff: i64,
    /// `9`: effective sample size.
    pub n_eff: i64,
    /// `10`: design effect, in integer millionths.
    pub defect: i64,
    /// `11`: In frozen 256-byte C-ABI v3 [`StateRec`], encodes the caller's pre-verified full `D_rev`
    /// conjunction (`reversible && divisible && linear && externally_verified_reversible`; `1` = holds, `0` = fails; Ch. 41 §5).
    /// Host callers evaluating the four conjuncts independently construct `stoch_core::Params::with_d_rev`.
    pub reversible: i32,
    /// `12`: `1` when the governance channel is corrupt, `0` otherwise.
    pub gov_corrupt: i32,
    /// `13`: `1` when the vital floor is breached, `0` otherwise.
    pub vital_floor: i32,
    /// `14`: `1` when the governance floor is breached, `0` otherwise.
    pub gov_floor: i32,
    /// `15`: `0` when the control tape is not attested, `1` when it is.
    pub tape: i32,
    /// `16`: declared site, `0` for none, `1 ..= 7` for `T1 ..= T7`.
    pub site: i32,
    /// `17`: the acceptance threshold of stage 4.
    pub accept_threshold: i64,
    /// `18`: the width of the frontier band of stage 5.
    pub band_width: i64,
    /// `19`: the seven guard readings in site order, `-1` for absent.
    pub guard: [i64; 7],
    /// `20`: the derivation allowance.
    pub budget: i64,
    /// `21`: what the derivation consumed.
    pub elapsed: i64,
    /// `22`: declared collapse proposition, `0` for none, `1 ..= 3` otherwise.
    pub proposition: i32,
    /// `23`: declared step index, `-1` for none.
    pub step_index: i32,
    /// `24`: `1` when an irreversible binary act incurs ruin under omission (`Q3`), `0` otherwise.
    pub lethal_omission: i32,
    /// `25`: `1` when an attested transcript declares counter-inductive frame reopening, `0` otherwise.
    pub reopen_sealed: i32,
    /// `26`: `1` when physical/causal rate clocks (`T5`) are missing or uncalibrated, `0` otherwise.
    pub clocks_missing: i32,
    /// `27`: `1` when pre-outcome basin attestation is unverified (`T7`), `0` otherwise.
    pub basin_unverified: i32,
    /// `28`: declared initiative posture (`0 ..= 4`, mapped via `InitiativePosture::from_code`).
    pub initiative: i32,
    /// `29`: `1` when the internal/external Mētis archive firewall is breached (`T3`), `0` otherwise.
    pub metis_firewall_breached: i32,
    /// `30`: `1` when a credible commitment is unbonded (`T7`), `0` otherwise.
    pub commitment_unbonded: i32,
    /// `31`: reserved, zero.
    pub reserved1: [u8; 28],
}

/// One regime on the wire, `02` §2.2 and §2.4: 64 bytes, alignment 8.
#[repr(C)]
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub struct RegimeOut {
    /// `0`: the probe fraction in millionths; `0` for every other regime.
    pub payload_0: i64,
    /// `1`: the breached floor, the absent slot or the halt cause, by tag.
    pub payload_1: i32,
    /// `2`: reserved, zero.
    pub payload_2: i32,
    /// `3`: reserved, zero.
    pub reserved: [u8; 48],
}

/// One verdict on the wire, `02` §2.2: 64 bytes, alignment 8.
#[repr(C)]
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub struct VerdictOut {
    /// `0`: the collapse proposition, `0` when the verdict names none.
    pub proposition: i32,
    /// `4`: the guard site, `0` when the verdict names none.
    pub site: i32,
    /// `8`: the margin the band names, `0` for every other verdict.
    pub margin: i64,
    /// `16`: the declared step index, `-1` when none was declared.
    pub at_step: i64,
    /// `24`: the quarantine reason code `1 ..= 5` when `Unparsable`, `0` otherwise.
    pub reason: i32,
    /// `28`: reserved, zero.
    pub reserved: [u8; 36],
}

/// One step of a finished trajectory on the wire, `02` §8.1: 40 bytes, alignment 8.
#[repr(C)]
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub struct StepTriple {
    /// `0`: the epistemic reading, `-1` for absent.
    pub s_epi: i64,
    /// `8`: the vital reading, `-1` for absent.
    pub s_vital: i64,
    /// `16`: the governance reading, `-1` for absent.
    pub s_gov: i64,
    /// `24`: the reception-side basin reading, `-1` for absent.
    pub theta_basin: i64,
    /// `32`: `1` when the absorbing barrier was crossed at this step.
    pub absorbed: i32,
    /// `36`: the reserve at the end of this step (`0 ..= MAX_ABS`).
    pub reserve: i32,
}

/// The diagnostic fold on the wire, `02` §2.2: 56 bytes, alignment 8.
#[repr(C)]
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub struct DiagnosisOut {
    /// `0`: the binding axis, `0` for none, `1 ..= 3` by axis tag.
    pub binding_axis: i32,
    /// `4`: `1` when the trajectory was absorbed.
    pub absorbed: i32,
    /// `8`: the epistemic coordinate of the fold, `-1` for absent.
    pub s_epi: i64,
    /// `16`: the vital coordinate, `-1` when absent or not read.
    pub s_vital: i64,
    /// `24`: the governance coordinate of the fold, `-1` for absent.
    pub s_gov: i64,
    /// `32`: the step at which the barrier was crossed, `-1` when it was not.
    pub ruin_step: i64,
    /// `40`: the reserve at the end of the trajectory, `-1` for an empty one.
    pub terminal_reserve: i64,
    /// `48`: the co-diagnostic reception-basin fold, `-1` for absent.
    pub theta_basin: i64,
}

/// Exact integer bilateral coupling parameters on the wire: 48 bytes, alignment 8.
#[repr(C)]
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub struct BilateralCouplingRec {
    /// `0`: actor `A`'s decision-action loop interval (`tau_loop_A > 0`).
    pub tau_loop_a: i64,
    /// `8`: counterpart `B`'s decision-action loop interval (`tau_loop_B > 0`).
    pub tau_loop_b: i64,
    /// `16`: actor `A`'s minimum anti-chattering dwell interval (`0 <= tau_dwell_A <= MAX_ABS`).
    pub tau_dwell_a: i64,
    /// `24`: reception basin `B`'s total tolerance threshold (`basin_tol_B > 0`).
    pub basin_tol_b: i64,
    /// `32`: baseline external load already present on basin `B` (`0 <= basin_load_B <= MAX_ABS`).
    pub basin_load_b: i64,
    /// `40`: incremental spillover imposed by `A` onto basin `B` (`0 <= spillover_a_to_b <= MAX_ABS`).
    pub spillover_a_to_b: i64,
}

/// Coupled bilateral step output on the wire: 160 bytes, alignment 8.
#[repr(C)]
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub struct BilateralOut {
    /// `0`: effective regime tag for actor `A` (`0 ..= 5`).
    pub regime_a_tag: i32,
    /// `4`: canonical regime tag for counterpart `B` (`0 ..= 5`).
    pub regime_b_tag: i32,
    /// `8`: encoded effective regime payload for actor `A` (`8..72`).
    pub regime_a: RegimeOut,
    /// `72`: encoded canonical regime payload for counterpart `B` (`72..136`).
    pub regime_b: RegimeOut,
    /// `136`: exact floor remaining margin on basin `B` in millionths (`0 ..= SCALE`).
    pub basin_b_margin: i64,
    /// `144`: `1` when actor `A` holds strict tempo advantage over `B`, `0` otherwise.
    pub tempo_advantage_a: i32,
    /// `148`: `1` when `basin_load_b + spillover_a_to_b >= basin_tol_b`, `0` otherwise.
    pub basin_b_breached: i32,
    /// `152`: `1` when `tau_loop_a <= tau_dwell_a`, `0` otherwise.
    pub chattering_a: i32,
    /// `156`: reserved, zero.
    pub reserved: [u8; 4],
}

// ---------------------------------------------------------------------------
// The layout contract, asserted at compile time against `02` §2.2 and §8.1.
// ---------------------------------------------------------------------------

const _: () = {
    assert!(E_CALLER_CONTRACT as i64 == abi_toml_i64("e_caller_contract"));
    assert!(size_of::<StateRec>() == abi_toml_i64("state_rec_bytes") as usize);
    assert!(align_of::<StateRec>() == 8);
    assert!(core::mem::offset_of!(StateRec, instrument) == 0);
    assert!(core::mem::offset_of!(StateRec, missing_slot) == 4);
    assert!(core::mem::offset_of!(StateRec, l) == 8);
    assert!(core::mem::offset_of!(StateRec, u) == 16);
    assert!(core::mem::offset_of!(StateRec, c) == 24);
    assert!(core::mem::offset_of!(StateRec, b) == 32);
    assert!(core::mem::offset_of!(StateRec, r) == 40);
    assert!(core::mem::offset_of!(StateRec, tts) == 48);
    assert!(core::mem::offset_of!(StateRec, ttr_eff) == 56);
    assert!(core::mem::offset_of!(StateRec, n_eff) == 64);
    assert!(core::mem::offset_of!(StateRec, defect) == 72);
    assert!(core::mem::offset_of!(StateRec, reversible) == 80);
    assert!(core::mem::offset_of!(StateRec, gov_corrupt) == 84);
    assert!(core::mem::offset_of!(StateRec, vital_floor) == 88);
    assert!(core::mem::offset_of!(StateRec, gov_floor) == 92);
    assert!(core::mem::offset_of!(StateRec, tape) == 96);
    assert!(core::mem::offset_of!(StateRec, site) == 100);
    assert!(core::mem::offset_of!(StateRec, accept_threshold) == 104);
    assert!(core::mem::offset_of!(StateRec, band_width) == 112);
    assert!(core::mem::offset_of!(StateRec, guard) == 120);
    assert!(core::mem::offset_of!(StateRec, budget) == 176);
    assert!(core::mem::offset_of!(StateRec, elapsed) == 184);
    assert!(core::mem::offset_of!(StateRec, proposition) == 192);
    assert!(core::mem::offset_of!(StateRec, step_index) == 196);
    assert!(core::mem::offset_of!(StateRec, lethal_omission) == 200);
    assert!(core::mem::offset_of!(StateRec, reopen_sealed) == 204);
    assert!(core::mem::offset_of!(StateRec, clocks_missing) == 208);
    assert!(core::mem::offset_of!(StateRec, basin_unverified) == 212);
    assert!(core::mem::offset_of!(StateRec, initiative) == 216);
    assert!(core::mem::offset_of!(StateRec, metis_firewall_breached) == 220);
    assert!(core::mem::offset_of!(StateRec, commitment_unbonded) == 224);
    assert!(core::mem::offset_of!(StateRec, reserved1) == 228);
};

const _: () = {
    assert!(size_of::<RegimeOut>() == abi_toml_i64("regime_out_bytes") as usize);
    assert!(align_of::<RegimeOut>() == 8);
    assert!(core::mem::offset_of!(RegimeOut, payload_0) == 0);
    assert!(core::mem::offset_of!(RegimeOut, payload_1) == 8);
    assert!(core::mem::offset_of!(RegimeOut, payload_2) == 12);
    assert!(core::mem::offset_of!(RegimeOut, reserved) == 16);

    assert!(size_of::<VerdictOut>() == abi_toml_i64("verdict_out_bytes") as usize);
    assert!(align_of::<VerdictOut>() == 8);
    assert!(core::mem::offset_of!(VerdictOut, proposition) == 0);
    assert!(core::mem::offset_of!(VerdictOut, site) == 4);
    assert!(core::mem::offset_of!(VerdictOut, margin) == 8);
    assert!(core::mem::offset_of!(VerdictOut, at_step) == 16);
    assert!(core::mem::offset_of!(VerdictOut, reason) == 24);
    assert!(core::mem::offset_of!(VerdictOut, reserved) == 28);

    assert!(size_of::<StepTriple>() == abi_toml_i64("step_triple_bytes") as usize);
    assert!(align_of::<StepTriple>() == 8);
    assert!(core::mem::offset_of!(StepTriple, s_epi) == 0);
    assert!(core::mem::offset_of!(StepTriple, s_vital) == 8);
    assert!(core::mem::offset_of!(StepTriple, s_gov) == 16);
    assert!(core::mem::offset_of!(StepTriple, theta_basin) == 24);
    assert!(core::mem::offset_of!(StepTriple, absorbed) == 32);
    assert!(core::mem::offset_of!(StepTriple, reserve) == 36);

    assert!(size_of::<DiagnosisOut>() == abi_toml_i64("diagnosis_out_bytes") as usize);
    assert!(align_of::<DiagnosisOut>() == 8);
    assert!(core::mem::offset_of!(DiagnosisOut, binding_axis) == 0);
    assert!(core::mem::offset_of!(DiagnosisOut, absorbed) == 4);
    assert!(core::mem::offset_of!(DiagnosisOut, s_epi) == 8);
    assert!(core::mem::offset_of!(DiagnosisOut, s_vital) == 16);
    assert!(core::mem::offset_of!(DiagnosisOut, s_gov) == 24);
    assert!(core::mem::offset_of!(DiagnosisOut, ruin_step) == 32);
    assert!(core::mem::offset_of!(DiagnosisOut, terminal_reserve) == 40);
    assert!(core::mem::offset_of!(DiagnosisOut, theta_basin) == 48);

    assert!(size_of::<BilateralCouplingRec>() == BILATERAL_COUPLING_BYTES);
    assert!(size_of::<BilateralCouplingRec>() == abi_toml_i64("bilateral_coupling_bytes") as usize);
    assert!(align_of::<BilateralCouplingRec>() == 8);
    assert!(core::mem::offset_of!(BilateralCouplingRec, tau_loop_a) == 0);
    assert!(core::mem::offset_of!(BilateralCouplingRec, tau_loop_b) == 8);
    assert!(core::mem::offset_of!(BilateralCouplingRec, tau_dwell_a) == 16);
    assert!(core::mem::offset_of!(BilateralCouplingRec, basin_tol_b) == 24);
    assert!(core::mem::offset_of!(BilateralCouplingRec, basin_load_b) == 32);
    assert!(core::mem::offset_of!(BilateralCouplingRec, spillover_a_to_b) == 40);

    assert!(size_of::<BilateralOut>() == BILATERAL_OUT_BYTES);
    assert!(size_of::<BilateralOut>() == abi_toml_i64("bilateral_out_bytes") as usize);
    assert!(align_of::<BilateralOut>() == 8);
    assert!(core::mem::offset_of!(BilateralOut, regime_a_tag) == 0);
    assert!(core::mem::offset_of!(BilateralOut, regime_b_tag) == 4);
    assert!(core::mem::offset_of!(BilateralOut, regime_a) == 8);
    assert!(core::mem::offset_of!(BilateralOut, regime_b) == 72);
    assert!(core::mem::offset_of!(BilateralOut, basin_b_margin) == 136);
    assert!(core::mem::offset_of!(BilateralOut, tempo_advantage_a) == 144);
    assert!(core::mem::offset_of!(BilateralOut, basin_b_breached) == 148);
    assert!(core::mem::offset_of!(BilateralOut, chattering_a) == 152);
    assert!(core::mem::offset_of!(BilateralOut, reserved) == 156);
};

const _: () = {
    assert!(ARENA_STEP_BYTES >= size_of::<StateRec>() + size_of::<RegimeOut>());
    assert!(size_of::<StateRec>() + size_of::<RegimeOut>() == ARENA_STEP_BYTES);
    assert!(
        abi_toml_i64("arena_header_bytes") as usize
            == size_of::<StateRec>()
                + size_of::<RegimeOut>()
                + size_of::<VerdictOut>()
                + size_of::<DiagnosisOut>()
                + abi_toml_i64("digest_bytes") as usize
    );
};

// ---------------------------------------------------------------------------
// The field gate and safe record conversions.
// ---------------------------------------------------------------------------

/// Read a `0 | 1` flag, refusing anything else.
#[inline]
pub(crate) fn flag(value: i32) -> Result<bool, i32> {
    match value {
        0 => Ok(false),
        1 => Ok(true),
        _ => Err(E_CALLER_CONTRACT),
    }
}

/// Read one guard reading: `-1` is absent, otherwise a margin on the declared scale.
#[inline]
pub(crate) fn margin(value: i64) -> Result<Score, i32> {
    if value == -1 {
        Ok(Score::Missing)
    } else if (0..=SCALE).contains(&value) {
        Ok(Score::Present(value))
    } else {
        Err(stoch_core::Error::ScaleOverflow.code())
    }
}

/// Read a wire tag for a site: `0` is none, `1 ..= 7` is `T1 ..= T7`.
#[inline]
pub(crate) fn site(value: i32) -> Result<Option<Site>, i32> {
    match value {
        0 => Ok(None),
        1..=7 => Ok(Site::from_code(value as u8)),
        _ => Err(E_CALLER_CONTRACT),
    }
}

/// Read a wire tag for a collapse proposition: `0` is none, `1 ..= 3` otherwise.
#[inline]
pub(crate) fn proposition(value: i32) -> Result<Option<Proposition>, i32> {
    match value {
        0 => Ok(None),
        1..=3 => Ok(Proposition::from_code(i64::from(value))),
        _ => Err(E_CALLER_CONTRACT),
    }
}

/// Read a declared step index: `-1` is none, `0 ..= u32::MAX` is a step.
#[inline]
pub(crate) fn step_index(value: i32) -> Result<Option<u32>, i32> {
    if value == -1 {
        Ok(None)
    } else if value >= 0 {
        Ok(Some(value as u32))
    } else {
        Err(E_CALLER_CONTRACT)
    }
}

/// Read an initiative posture wire tag: `0 ..= 4` mapped via `InitiativePosture::from_code`.
#[inline]
pub(crate) fn initiative(value: i32) -> Result<InitiativePosture, i32> {
    match value {
        0..=4 => InitiativePosture::from_code(value as u8).ok_or(E_CALLER_CONTRACT),
        _ => Err(E_CALLER_CONTRACT),
    }
}

/// Validate `reserved1`, `tape`, and `instrument`/`missing_slot` for a wire [`StateRec`].
fn validate_tape_and_instrument(rec: &StateRec) -> Result<(ControlTape, Option<MissingSlot>), i32> {
    if rec.reserved1 != [0u8; 28] {
        return Err(E_CALLER_CONTRACT);
    }

    let tape = match rec.tape {
        0 => ControlTape::Unattested,
        1 => ControlTape::Attested,
        _ => return Err(E_CALLER_CONTRACT),
    };

    let missing = match rec.instrument {
        0 => {
            if rec.missing_slot != 0 {
                return Err(E_CALLER_CONTRACT);
            }
            None
        }
        1 => {
            if !(1..=7).contains(&rec.missing_slot) {
                return Err(E_CALLER_CONTRACT);
            }
            match MissingSlot::new(rec.missing_slot as u8) {
                Some(slot) => Some(slot),
                None => return Err(E_CALLER_CONTRACT),
            }
        }
        _ => return Err(E_CALLER_CONTRACT),
    };

    Ok((tape, missing))
}

/// Rebuild a sealed [`State`] from the record, or name why the record is not one.
pub(crate) fn state_from(rec: &StateRec) -> Result<State, i32> {
    let (tape, missing) = validate_tape_and_instrument(rec)?;
    let instrument = match missing {
        None => Instrument::Sealed(SevenReadings::new(rec.guard)),
        Some(slot) => Instrument::Incomplete(slot),
    };

    let params = Params::new(
        rec.tts,
        rec.ttr_eff,
        flag(rec.reversible)?,
        flag(rec.vital_floor)?,
        flag(rec.gov_floor)?,
        flag(rec.gov_corrupt)?,
        Thresholds::new(rec.accept_threshold, rec.band_width),
    )
    .with_lethal_omission(flag(rec.lethal_omission)?)
    .with_reopen_sealed(flag(rec.reopen_sealed)?)
    .with_clocks_missing(flag(rec.clocks_missing)?)
    .with_basin_unverified(flag(rec.basin_unverified)?)
    .with_initiative(initiative(rec.initiative)?)
    .with_metis_firewall_intact(!flag(rec.metis_firewall_breached)?)
    .with_commitment_bonded(!flag(rec.commitment_unbonded)?);

    State::seal(
        tape,
        Bounds::new(rec.l, rec.u, rec.n_eff, rec.defect),
        Capacity::new(rec.c, rec.b, rec.r),
        Guards::new(instrument),
        params,
    )
    .map_err(|error| error.code())
}

/// Encode a core [`Regime`] into `(tag, RegimeOut)`.
pub(crate) fn encode_regime(regime: Regime) -> (i32, RegimeOut) {
    let (payload_0, payload_1) = match regime {
        Regime::ReversibleFractionalProbe { fraction } => (fraction, 0),
        Regime::InwardAction { breached } => (0, i32::from(breached.code())),
        Regime::Quarantine { missing } => (0, i32::from(missing.get())),
        Regime::AlgedonicHalt { cause } => (0, i32::from(cause.code())),
        Regime::BufferedAction | Regime::NoAction => (0, 0),
    };

    (
        i32::from(regime.tag()),
        RegimeOut {
            payload_0,
            payload_1,
            payload_2: 0,
            reserved: [0u8; 48],
        },
    )
}

/// Evaluate `step` over a validated [`StateRec`] and encode its [`RegimeOut`].
pub(crate) fn step_record(rec: &StateRec) -> Result<(i32, RegimeOut), i32> {
    let state = state_from(rec)?;
    let regime = step_core(&state).map_err(|error| error.code())?;
    Ok(encode_regime(regime))
}

/// Evaluate `step_bilateral` over two validated [`StateRec`]s and a [`BilateralCouplingRec`].
pub(crate) fn step_bilateral_record(
    rec_a: &StateRec,
    rec_b: &StateRec,
    coupling_rec: &BilateralCouplingRec,
) -> Result<(i32, BilateralOut), i32> {
    let state_a = state_from(rec_a)?;
    let state_b = state_from(rec_b)?;
    let coupling = BilateralCoupling::new(
        coupling_rec.tau_loop_a,
        coupling_rec.tau_loop_b,
        coupling_rec.tau_dwell_a,
        coupling_rec.basin_tol_b,
        coupling_rec.basin_load_b,
        coupling_rec.spillover_a_to_b,
    );
    let outcome =
        step_bilateral_core(&state_a, &state_b, &coupling).map_err(|error| error.code())?;
    let (regime_a_tag, regime_a) = encode_regime(outcome.regime_a);
    let (regime_b_tag, regime_b) = encode_regime(outcome.regime_b);

    Ok((
        regime_a_tag,
        BilateralOut {
            regime_a_tag,
            regime_b_tag,
            regime_a,
            regime_b,
            basin_b_margin: outcome.basin_b_margin,
            tempo_advantage_a: i32::from(outcome.tempo_advantage_a),
            basin_b_breached: i32::from(outcome.basin_b_breached),
            chattering_a: i32::from(outcome.chattering_a),
            reserved: [0u8; 4],
        },
    ))
}

/// The weakest reading and the count of readings over a run of sites.
fn axis_reading(margins: &[i64; 7], first: usize, last: usize) -> Result<AxisReading, i32> {
    let mut count = 0usize;
    let mut weakest: Option<i64> = None;
    let mut index = first;
    while index <= last {
        match margin(margins[index])? {
            Score::Present(value) => {
                count += 1;
                weakest = Some(match weakest {
                    Some(current) if current <= value => current,
                    _ => value,
                });
            }
            Score::Missing => {}
        }
        index += 1;
    }
    let weakest = match weakest {
        Some(value) => Score::Present(value),
        None => Score::Missing,
    };
    Ok(AxisReading::new(count, weakest))
}

/// Rebuild and seal a [`Transcript`] from the wire [`StateRec`].
pub(crate) fn transcript_from(rec: &StateRec) -> Result<Transcript, i32> {
    let (tape, missing) = validate_tape_and_instrument(rec)?;
    if let Some(slot) = missing {
        if rec.guard[slot.index()] != -1 {
            return Err(E_CALLER_CONTRACT);
        }
    }

    let axes = AxialReadings::new(
        axis_reading(&rec.guard, 0, 2)?,
        axis_reading(&rec.guard, 3, 4)?,
        axis_reading(&rec.guard, 5, 6)?,
    );

    let assessment = Assessment::new(rec.accept_threshold, rec.band_width);

    let _ = flag(rec.reversible)?;
    let _ = flag(rec.gov_corrupt)?;
    let _ = flag(rec.vital_floor)?;
    let _ = flag(rec.gov_floor)?;
    let _ = flag(rec.lethal_omission)?;
    let _ = flag(rec.clocks_missing)?;
    let _ = flag(rec.basin_unverified)?;
    let _ = initiative(rec.initiative)?;
    let _ = flag(rec.metis_firewall_breached)?;
    let _ = flag(rec.commitment_unbonded)?;

    let sentence = Sentence {
        tape,
        contingency: ContingencyTape::new(0),
        bounds: Bounds::new(rec.l, rec.u, rec.n_eff, rec.defect),
        capacity: Capacity::new(rec.c, rec.b, rec.r),
        budget: Budget::new(rec.budget, rec.elapsed),
        axes,
        declared: Declared::new(
            proposition(rec.proposition)?,
            site(rec.site)?,
            step_index(rec.step_index)?,
        )
        .with_reopen_sealed(flag(rec.reopen_sealed)?),
        assessment,
    };

    Transcript::seal(sentence).map_err(|error| error.code())
}

/// Rebuild the transcript from the record and judge it.
pub(crate) fn verdict_from(rec: &StateRec) -> Result<Verdict, i32> {
    let transcript = transcript_from(rec)?;
    accept_core(&transcript).map_err(|error| error.code())
}

/// Validate wire fields, `Transcript::seal`, and pre-stage axis coherence without folding.
pub(crate) fn validate_sentence_record(rec: &StateRec) -> Result<(), i32> {
    let _ = transcript_from(rec)?;
    if let (Some(prop), Some(s)) = (proposition(rec.proposition)?, site(rec.site)?) {
        if prop.axis() != s.axis() {
            return Err(stoch_core::Error::SitePropositionMismatch.code());
        }
    }
    Ok(())
}

/// Evaluate Pass 1 (Stages 1–3) on one [`StateRec`] in a streaming sentence.
pub(crate) fn accept_step_stages_1_3_record(rec: &StateRec) -> Result<Option<Verdict>, i32> {
    let transcript = transcript_from(rec)?;
    accept_step_stages_1_3(&transcript).map_err(|error| error.code())
}

/// Evaluate Pass 2 (Stages 4–5) on one [`StateRec`] in a streaming sentence.
pub(crate) fn accept_step_stages_4_5_record(rec: &StateRec) -> Result<Verdict, i32> {
    let transcript = transcript_from(rec)?;
    accept_step_stages_4_5(&transcript).map_err(|error| error.code())
}

/// Encode a core [`Verdict`] into `(tag, VerdictOut)`.
pub(crate) fn encode_verdict(verdict: Verdict) -> (i32, VerdictOut) {
    let (proposition_tag, site_tag, margin_val, at_step, reason_tag) = match verdict {
        Verdict::Interior => (0, 0, 0, -1, 0),
        Verdict::Boundary { site, margin } => (0, i32::from(site.code()), margin, -1, 0),
        Verdict::Collapse {
            proposition,
            site,
            step,
        } => (
            proposition.code() as i32,
            i32::from(site.code()),
            0,
            i64::from(step),
            0,
        ),
        Verdict::Unparsable { reason } => (0, 0, 0, -1, i32::from(reason.code())),
    };

    (
        i32::from(verdict.tag()),
        VerdictOut {
            proposition: proposition_tag,
            site: site_tag,
            margin: margin_val,
            at_step,
            reason: reason_tag,
            reserved: [0u8; 36],
        },
    )
}

/// Evaluate `accept` over a validated [`StateRec`] and encode its [`VerdictOut`].
pub(crate) fn accept_record(rec: &StateRec) -> Result<(i32, VerdictOut), i32> {
    let verdict = verdict_from(rec)?;
    Ok(encode_verdict(verdict))
}

/// Validate one wire [`StepTriple`] and convert it into a [`StepReading`].
pub(crate) fn triple_to_reading(triple: &StepTriple) -> Result<StepReading, i32> {
    let absorbed = flag(triple.absorbed)?;
    let s_epi = margin(triple.s_epi)?;
    let s_vital = margin(triple.s_vital)?;
    let s_gov = margin(triple.s_gov)?;
    let theta_basin = margin(triple.theta_basin)?;

    if absorbed && s_vital.is_present() {
        return Err(E_CALLER_CONTRACT);
    }
    if triple.reserve < 0 || i64::from(triple.reserve) > MAX_ABS {
        return Err(E_CALLER_CONTRACT);
    }

    Ok(StepReading::new(
        s_epi,
        s_vital,
        s_gov,
        theta_basin,
        absorbed,
        i64::from(triple.reserve),
    ))
}

/// Encode a [`DiagnosisView`] onto the wire.
pub(crate) fn diagnosis_to_wire(view: &DiagnosisView) -> DiagnosisOut {
    DiagnosisOut {
        binding_axis: match view.binding_axis {
            Some(axis) => i32::from(axis.code()),
            None => 0,
        },
        absorbed: if view.absorbed { 1 } else { 0 },
        s_epi: score_to_wire(view.s_epi),
        s_vital: score_to_wire(view.s_vital),
        s_gov: score_to_wire(view.s_gov),
        ruin_step: match view.ruin_step {
            Some(step) => i64::from(step),
            None => -1,
        },
        terminal_reserve: score_to_wire(view.terminal_reserve),
        theta_basin: score_to_wire(view.theta_basin),
    }
}

/// `Score` on the wire: a present value, or `-1` for an absent one.
#[inline]
fn score_to_wire(score: Score) -> i64 {
    match score {
        Score::Present(value) => value,
        Score::Missing => -1,
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn a_margin_off_the_scale_is_the_core_code_and_not_a_caller_fault() {
        assert_eq!(margin(SCALE + 1), Err(stoch_core::Error::ScaleOverflow.code()));
        assert_eq!(margin(-2), Err(stoch_core::Error::ScaleOverflow.code()));
        assert_eq!(margin(-1), Ok(Score::Missing));
        assert_eq!(margin(0), Ok(Score::Present(0)));
        assert_eq!(margin(SCALE), Ok(Score::Present(SCALE)));
    }

    #[test]
    fn the_field_gate_refuses_tags_it_does_not_define() {
        assert_eq!(flag(2), Err(E_CALLER_CONTRACT));
        assert_eq!(flag(-1), Err(E_CALLER_CONTRACT));
        assert_eq!(site(8), Err(E_CALLER_CONTRACT));
        assert_eq!(proposition(4), Err(E_CALLER_CONTRACT));
        assert_eq!(step_index(-2), Err(E_CALLER_CONTRACT));
        assert_eq!(site(0), Ok(None));
        assert_eq!(step_index(-1), Ok(None));
    }

    #[test]
    fn triple_to_reading_validates_reserve_bounds() {
        let valid = StepTriple {
            s_epi: 500_000,
            s_vital: 500_000,
            s_gov: 500_000,
            theta_basin: 500_000,
            absorbed: 0,
            reserve: 0,
        };
        assert!(triple_to_reading(&valid).is_ok());

        let neg_reserve = StepTriple {
            reserve: -1,
            ..valid
        };
        assert_eq!(triple_to_reading(&neg_reserve), Err(E_CALLER_CONTRACT));

        let over_reserve = StepTriple {
            reserve: (MAX_ABS as i32) + 1,
            ..valid
        };
        assert_eq!(triple_to_reading(&over_reserve), Err(E_CALLER_CONTRACT));
    }

    #[test]
    fn toml_const_helpers_work_at_runtime() {
        assert_eq!(trim_ascii(b" \t\rhello\r\t "), b"hello");
        assert_eq!(trim_ascii(b"   "), b"");
        assert_eq!(strip_comment(b"abi_version = 1 # comment"), b"abi_version = 1 ");
        assert_eq!(strip_comment(b"no_comment"), b"no_comment");
        assert!(bytes_eq(b"abc", b"abc"));
        assert!(!bytes_eq(b"ab", b"abc"));
        assert!(!bytes_eq(b"abc", b"abd"));
        assert_eq!(find_byte(b"a=1", b'='), Some(1));
        assert_eq!(find_byte(b"abc", b'='), None);
        assert_eq!(parse_toml_i64(b" 1_024 "), 1024);
        assert_eq!(parse_toml_i64(b" -42 "), -42);
        assert_eq!(abi_toml_i64("abi_version"), ABI_VERSION);
    }

    fn valid_base_state_rec() -> StateRec {
        StateRec {
            tape: 1,
            instrument: 0,
            missing_slot: 0,
            reversible: 1,
            vital_floor: 0,
            gov_floor: 0,
            gov_corrupt: 0,
            lethal_omission: 0,
            reopen_sealed: 0,
            clocks_missing: 0,
            basin_unverified: 0,
            proposition: 0,
            site: 0,
            step_index: -1,
            initiative: 0,
            metis_firewall_breached: 0,
            commitment_unbonded: 0,
            reserved1: [0u8; 28],
            l: 200,
            u: 400,
            c: 120,
            b: 0,
            r: 100,
            n_eff: 1000,
            defect: 0,
            tts: 20,
            ttr_eff: 10,
            accept_threshold: 500_000,
            band_width: 50_000,
            budget: 100,
            elapsed: 10,
            guard: [800_000; 7],
        }
    }

    #[test]
    fn state_and_verdict_gates_reject_invalid_tags_and_handle_all_missing_axes() {
        let mut bad_tape = valid_base_state_rec();
        bad_tape.tape = 2;
        assert_eq!(step_record(&bad_tape), Err(E_CALLER_CONTRACT));

        let mut bad_missing = valid_base_state_rec();
        bad_missing.instrument = 0;
        bad_missing.missing_slot = 1;
        assert_eq!(step_record(&bad_missing), Err(E_CALLER_CONTRACT));

        let mut bad_inst = valid_base_state_rec();
        bad_inst.instrument = 2;
        assert_eq!(step_record(&bad_inst), Err(E_CALLER_CONTRACT));

        let mut all_missing = valid_base_state_rec();
        all_missing.guard = [-1; 7];
        assert!(verdict_from(&all_missing).is_ok());

        assert_eq!(initiative(5), Err(E_CALLER_CONTRACT));
        assert_eq!(initiative(-1), Err(E_CALLER_CONTRACT));
        assert_eq!(initiative(0), Ok(InitiativePosture::None));
        assert_eq!(initiative(4), Ok(InitiativePosture::CredibleCommitment));
    }
}
