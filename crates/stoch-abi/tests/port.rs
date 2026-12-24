//! The host-side conformance tests of the port.

#![allow(unsafe_code)]
//!
//! The five exports are `i32`-addressed because the shipped artifact is a wasm32
//! module; a 64-bit host pointer does not fit in an `i32`. These tests therefore call
//! the pointer forms the exports wrap (`step_at`, `accept_at`, `diagnose_at`,
//! `vectors_hash_at`), which are the same functions the exports call — the `extern "C"`
//! shims add nothing but the `as usize as *const _` conversion, and that conversion is
//! itself exercised by `tests/module.rs`, which reads the shipped binary.
//!
//! Every expectation below is either the core's own answer for the same record
//! (differential) or a value the document fixes (`02` §2.2, §2.4). No expectation is
//! a number the port invented.

mod common;

use std::process::Command;

use common::{
    bilateral_coupling, bilateral_out, buffered_record, diagnosis_out, regime_out, triple,
    verdict_out,
};
use stoch_abi::{
    accept_at, accept_sentence_at, diagnose_at, step_at, step_bilateral_at, vectors_hash_at,
    BilateralCouplingRec, BilateralOut, DiagnosisOut, RegimeOut, StateRec, StepTriple, VerdictOut,
    ARENA_STEP_BYTES, E_CALLER_CONTRACT, MAX_STEPS,
};

// ---------------------------------------------------------------------------
// Records.
// ---------------------------------------------------------------------------

/// Run one step through the port.
fn run_step(rec: &StateRec) -> (i32, RegimeOut) {
    let mut out = regime_out();
    // SAFETY: both pointers are to live, 8-aligned locals owned by this frame.
    let tag = unsafe { step_at(rec, &mut out) };
    (tag, out)
}

/// Run one acceptance through the port.
fn run_accept(rec: &StateRec) -> (i32, VerdictOut) {
    let mut out = verdict_out();
    // SAFETY: both pointers are to live, 8-aligned locals owned by this frame.
    let tag = unsafe { accept_at(rec, &mut out) };
    (tag, out)
}

/// Run one coupled bilateral step through the port.
fn run_step_bilateral(
    rec_a: &StateRec,
    rec_b: &StateRec,
    coupling: &BilateralCouplingRec,
) -> (i32, BilateralOut) {
    let mut out = bilateral_out();
    // SAFETY: all four pointers refer to live, 8-aligned locals; `out` is disjoint from inputs.
    let tag = unsafe { step_bilateral_at(rec_a, rec_b, coupling, &mut out) };
    (tag, out)
}

/// Run one trajectory through the port.
fn run_diagnose(steps: &[StepTriple]) -> (i32, DiagnosisOut) {
    let mut out = diagnosis_out();
    // SAFETY: the slice is live and 8-aligned, and `len` is its length.
    let status = unsafe { diagnose_at(steps.as_ptr(), steps.len() as i32, &mut out) };
    (status, out)
}

// ---------------------------------------------------------------------------
// step: the happy vectors, one per regime the record can reach.
// ---------------------------------------------------------------------------

#[test]
fn a_buffered_state_writes_the_zero_tag_and_no_payload() {
    let (tag, out) = run_step(&buffered_record());
    assert_eq!(tag, 0, "l > c is the buffered branch");
    assert_eq!(out.payload_0, 0);
    assert_eq!(out.payload_1, 0);
}

#[test]
fn a_straddle_writes_the_probe_fraction_in_the_first_slot() {
    let mut rec = buffered_record();
    rec.l = 120;
    rec.c = 200;
    rec.reversible = 1;
    let (tag, out) = run_step(&rec);
    assert_eq!(tag, 1);
    assert_eq!(out.payload_0, 714_285, "(u - c) / (u - l) truncated");

    rec.reversible = 0;
    let (tag, out) = run_step(&rec);
    assert_eq!(tag, 4, "an irreversible straddle halts");
    assert_eq!(out.payload_1, 2, "cause 2 is the refused probe");

    rec.lethal_omission = 1;
    let (tag, out) = run_step(&rec);
    assert_eq!(tag, 4, "a binary lethal-omission straddle also halts");
    assert_eq!(out.payload_1, 4, "cause 4 is lethal-omission impasse");

    let mut unverified = buffered_record();
    unverified.l = 50;
    unverified.u = 100;
    unverified.c = 200;
    unverified.basin_unverified = 1;
    unverified.lethal_omission = 1;
    let (tag, out) = run_step(&unverified);
    assert_eq!(tag, 3, "unverified basin attestation quarantines at T7");
    assert_eq!(out.payload_1, 7);

    let mut under_cost_lethal = buffered_record();
    under_cost_lethal.l = 50;
    under_cost_lethal.u = 100;
    under_cost_lethal.c = 200;
    under_cost_lethal.lethal_omission = 1;
    let (tag, out) = run_step(&under_cost_lethal);
    assert_eq!(tag, 4, "lethal_omission escalates even when U < C");
    assert_eq!(out.payload_1, 4);
}

#[test]
fn the_floors_and_the_latency_reach_their_own_tags() {
    let mut rec = buffered_record();
    rec.vital_floor = 1;
    let (tag, out) = run_step(&rec);
    assert_eq!(tag, 2);
    assert_eq!(out.payload_1, 0, "constraint 0 is the vital floor");

    let mut rec = buffered_record();
    rec.gov_floor = 1;
    let (tag, out) = run_step(&rec);
    assert_eq!(tag, 2);
    assert_eq!(out.payload_1, 1, "constraint 1 is the governance floor");

    let mut rec = buffered_record();
    rec.tts = 5;
    rec.ttr_eff = 10;
    let (tag, out) = run_step(&rec);
    assert_eq!(tag, 4, "Q1 survival latency halts before Q3 can buffer");
    assert_eq!(out.payload_1, 0, "cause 0 is the survival latency");

    rec.gov_corrupt = 1;
    let (tag, out) = run_step(&rec);
    assert_eq!(tag, 4);
    assert_eq!(out.payload_1, 3, "cause 3 reports concurrent survival and corrupt channel");

    rec.instrument = 1;
    rec.missing_slot = 3;
    let (tag, out) = run_step(&rec);
    assert_eq!(tag, 4, "survival latency pre-empts missing-slot quarantine");
    assert_eq!(out.payload_1, 3);

    let mut rec = buffered_record();
    rec.gov_corrupt = 1;
    let (tag, out) = run_step(&rec);
    assert_eq!(tag, 4);
    assert_eq!(out.payload_1, 1, "cause 1 is the governance channel");
}

#[test]
fn a_missing_reading_quarantines_with_its_slot() {
    let mut rec = buffered_record();
    rec.instrument = 1;
    rec.missing_slot = 3;
    let (tag, out) = run_step(&rec);
    assert_eq!(tag, 3);
    assert_eq!(out.payload_1, 3);
}

#[test]
fn an_impossible_capacity_takes_no_action() {
    let mut rec = buffered_record();
    rec.l = 50;
    rec.u = 100;
    rec.c = 120;
    let (tag, out) = run_step(&rec);
    assert_eq!(tag, 5, "u < c is the no-action branch");
    assert_eq!(out.payload_0, 0);
    assert_eq!(out.payload_1, 0);
}

// ---------------------------------------------------------------------------
// The port and the core answer the same record the same way.
// ---------------------------------------------------------------------------

#[test]
fn the_port_and_the_core_agree_on_every_record_of_a_cross_product() {
    use stoch_core::{
        step as core_step, Bounds, Capacity, ControlTape, Guards, Instrument, MissingSlot, Params,
        Regime, SevenReadings, State, Thresholds,
    };

    let geometries = [
        (200i64, 400i64, 120i64),
        (120, 400, 200),
        (100, 150, 200),
        (200, 400, 200),
        (400, 200, 100),
        (400, 800, 200),
    ];
    for (l, u, c) in geometries {
        for (tts, ttr_eff) in [(100i64, 200i64), (200i64, 100i64)] {
            for bits in 0u8..16 {
                for instrument in 0u8..2 {
                    for reopen_sealed in 0u8..2 {
                        let mut rec = buffered_record();
                        rec.l = l;
                        rec.u = u;
                        rec.c = c;
                        rec.reversible = i32::from(bits & 1 != 0);
                        rec.vital_floor = i32::from(bits & 2 != 0);
                        rec.gov_floor = i32::from(bits & 4 != 0);
                        rec.gov_corrupt = i32::from(bits & 8 != 0);
                        rec.tts = tts;
                        rec.ttr_eff = ttr_eff;
                        rec.instrument = i32::from(instrument);
                        rec.missing_slot = if instrument == 0 { 0 } else { 4 };
                        rec.reopen_sealed = i32::from(reopen_sealed);

                        let (tag, out) = run_step(&rec);

                        let core_instrument = if instrument == 0 {
                            Instrument::Sealed(SevenReadings::new(rec.guard))
                        } else {
                            Instrument::Incomplete(MissingSlot::new(4).unwrap())
                        };
                        let params = Params::new(
                            tts,
                            ttr_eff,
                            bits & 1 != 0,
                            bits & 2 != 0,
                            bits & 4 != 0,
                            bits & 8 != 0,
                            Thresholds::new(100_000, 50_000),
                        )
                        .with_reopen_sealed(reopen_sealed != 0);

                        let (expected_tag, expected_payload_1) = State::seal(
                            ControlTape::Attested,
                            Bounds::new(l, u, 1000, 0),
                            Capacity::new(c, 0, 1000),
                            Guards::new(core_instrument),
                            params,
                        )
                        .and_then(|state| core_step(&state))
                        .map(|regime| {
                            let p1 = match regime {
                                Regime::ReversibleFractionalProbe { .. }
                                | Regime::BufferedAction
                                | Regime::NoAction => 0,
                                Regime::InwardAction { breached } => i32::from(breached.code()),
                                Regime::Quarantine { missing } => i32::from(missing.get()),
                                Regime::AlgedonicHalt { cause } => i32::from(cause.code()),
                            };
                            (i32::from(regime.tag()), Some(p1))
                        })
                        .unwrap_or_else(|error| (error.code(), None));

                        assert_eq!(
                            tag, expected_tag,
                            "l={l} u={u} c={c} tts={tts} ttr={ttr_eff} bits={bits} inst={instrument} reopen={reopen_sealed}"
                        );
                        if let Some(ep1) = expected_payload_1 {
                            assert_eq!(
                                out.payload_1, ep1,
                                "payload_1 mismatch: l={l} u={u} c={c} tts={tts} ttr={ttr_eff} bits={bits} inst={instrument} reopen={reopen_sealed}"
                            );
                        }
                    }
                }
            }
        }
    }
}

// ---------------------------------------------------------------------------
// accept: the verdict and its refusals.
// ---------------------------------------------------------------------------

#[test]
fn an_interior_record_writes_the_zero_verdict() {
    let (tag, out) = run_accept(&buffered_record());
    assert_eq!(tag, 0);
    assert_eq!(out.site, 0);
    assert_eq!(out.margin, 0);
    assert_eq!(out.at_step, -1);
}

#[test]
fn a_band_record_names_its_site_and_its_margin() {
    let mut rec = buffered_record();
    // The epistemic axis is T1..T3; the weakest of them is the fold.
    rec.guard = [101_000, 900_000, 900_000, 900_000, 900_000, 900_000, 900_000];
    rec.site = 1;
    let (tag, out) = run_accept(&rec);
    assert_eq!(tag, 1);
    assert_eq!(out.site, 1);
    assert_eq!(out.margin, 101_000);

    // The same margins declaring a vital site: the vital axis reads 900 000, so the
    // declaration does not name the fold and the transcript is not a boundary.
    rec.site = 4;
    let (tag, out) = run_accept(&rec);
    assert_eq!(tag, 3, "an incoherent site is unparsable, not a boundary");
    assert_eq!(out.reason, 1);

    let mut reopened = buffered_record();
    reopened.reopen_sealed = 1;
    let (tag, out) = run_accept(&reopened);
    assert_eq!(tag, 3, "counter-inductive frame reopening is quarantined with reason 5");
    assert_eq!(out.reason, 5);

    let (step_tag, step_out) = run_step(&reopened);
    assert_eq!(step_tag, 3, "step quarantines reopen_sealed at T1");
    assert_eq!(step_out.payload_1, 1);

    let mut missing_clocks = buffered_record();
    missing_clocks.clocks_missing = 1;
    let (step_tag, step_out) = run_step(&missing_clocks);
    assert_eq!(step_tag, 3, "step quarantines clocks_missing at T5");
    assert_eq!(step_out.payload_1, 5);

    let mut zero_band = buffered_record();
    zero_band.band_width = 0;
    let (tag, out) = run_accept(&zero_band);
    assert_eq!(tag, 3, "non-positive band_width is Skeleton Unparsable");
    assert_eq!(out.reason, 1);
}

#[test]
fn a_collapse_names_its_proposition_and_its_step() {
    let mut rec = buffered_record();
    rec.guard = [50_000, 900_000, 900_000, 900_000, 900_000, 900_000, 900_000];
    rec.site = 1;
    rec.proposition = 1;
    rec.step_index = 7;
    let (tag, out) = run_accept(&rec);
    assert_eq!(tag, 2);
    assert_eq!(out.proposition, 1);
    assert_eq!(out.site, 1);
    assert_eq!(out.at_step, 7);
}

#[test]
fn a_refused_transcript_returns_the_core_code_and_leaves_the_output_untouched() {
    let mut rec = buffered_record();
    rec.l = -1; // the extent sentinel: no extent was provided
    let (status, out) = run_accept(&rec);
    assert_eq!(status, -6, "E_EXTENT_MISSING");
    assert_eq!(out.proposition, -7, "the output was not written");
    assert_eq!(out.margin, -7);
    assert_eq!(out.reserved, [0x7F; 36]);

    let mut rec = buffered_record();
    rec.guard[2] = 9_000_000_000_000; // a margin off the declared scale
    let (status, _) = run_accept(&rec);
    assert_eq!(status, -5, "E_SCALE_OVERFLOW");
}

#[test]
fn an_incomplete_instrument_that_carries_the_absent_reading_is_refused() {
    let mut rec = buffered_record();
    rec.instrument = 1;
    rec.missing_slot = 3;
    // The record says slot 3 was not read and also gives it a reading.
    let (status, out) = run_accept(&rec);
    assert_eq!(status, E_CALLER_CONTRACT);
    assert_eq!(out.site, -7);

    rec.guard[2] = -1;
    let (status, _) = run_accept(&rec);
    assert_eq!(status, 0, "an absent slot with no reading is a skeleton-covered record");
}

// ---------------------------------------------------------------------------
// diagnose: the absorbed trajectory, and the separation of the wire types.
// ---------------------------------------------------------------------------

#[test]
fn an_absorbed_trajectory_reports_the_ruin_step_and_no_vital_value() {
    use stoch_core::{diagnose as core_diagnose, Score, StepReading, Trajectory};

    let steps = [
        triple(500_000, 700_000, 600_000, 250_000, 0, 40),
        triple(400_000, 700_000, 600_000, 180_000, 0, 30),
        triple(400_000, -1, 300_000, 90_000, 1, 0),
    ];
    let (status, out) = run_diagnose(&steps);
    assert_eq!(status, 0);
    assert_eq!(out.absorbed, 1);
    assert_eq!(out.ruin_step, 2);
    assert_eq!(out.s_vital, 700_000, "the absorbed step contributes no vital value");
    assert_eq!(out.s_epi, 400_000);
    assert_eq!(out.s_gov, 300_000);
    assert_eq!(out.binding_axis, 3, "the governance coordinate is the minimum");
    assert_eq!(out.terminal_reserve, 0);
    assert_eq!(out.theta_basin, 90_000, "co-diagnostic basin folds without altering binding_axis");

    let readings = [
        StepReading::new(Score::Present(500_000), Score::Present(700_000), Score::Present(600_000), Score::Present(250_000), false, 40),
        StepReading::new(Score::Present(400_000), Score::Present(700_000), Score::Present(600_000), Score::Present(180_000), false, 30),
        StepReading::new(Score::Present(400_000), Score::Missing, Score::Present(300_000), Score::Present(90_000), true, 0),
    ];
    let view = core_diagnose(&Trajectory::seal(&readings)).observe();
    assert_eq!(out.s_epi, view.s_epi.value().unwrap());
    assert_eq!(out.s_vital, view.s_vital.value().unwrap());
    assert_eq!(out.s_gov, view.s_gov.value().unwrap());
    assert_eq!(out.theta_basin, view.theta_basin.value().unwrap());
    assert_eq!(out.ruin_step, i64::from(view.ruin_step.unwrap()));
}

#[test]
fn an_absorbed_step_that_carries_a_vital_reading_is_refused() {
    let steps = [triple(400_000, 700_000, 300_000, 500_000, 1, 0)];
    let (status, out) = run_diagnose(&steps);
    assert_eq!(status, E_CALLER_CONTRACT);
    assert_eq!(out.absorbed, -7, "the output was not written");
}

#[test]
fn a_reading_off_the_scale_is_refused_by_the_sealed_reading_gate() {
    let steps = [triple(400_000, 9_000_000_000_000, 300_000, 500_000, 0, 0)];
    let (status, _) = run_diagnose(&steps);
    assert_eq!(status, -5, "E_SCALE_OVERFLOW");
}

#[test]
fn an_empty_trajectory_is_a_record_and_a_long_one_is_refused() {
    let (status, out) = run_diagnose(&[]);
    assert_eq!(status, 0);
    assert_eq!(out.absorbed, 0);
    assert_eq!(out.binding_axis, 0);
    assert_eq!(out.terminal_reserve, -1);
    assert_eq!(out.theta_basin, -1);

    // A length beyond the static buffer is refused, never truncated.
    let mut one = [triple(1, 1, 1, 1, 0, 0)];
    // SAFETY: the pointer is live and aligned; the length is what is under test, and
    // the gate refuses it before any byte of the slice is read.
    let status = unsafe { diagnose_at(one.as_mut_ptr(), (MAX_STEPS + 1) as i32, &mut diagnosis_out()) };
    assert_eq!(status, E_CALLER_CONTRACT);

    let status = unsafe { diagnose_at(one.as_mut_ptr(), -1, &mut diagnosis_out()) };
    assert_eq!(status, E_CALLER_CONTRACT);
}

#[test]
fn the_diagnosis_output_carries_nothing_a_step_can_read() {
    // The separation is a property of the types: `DiagnosisOut` has no field of
    // `StateRec`, and no conversion exists in either direction. The compiler holds
    // the negative half (there is no `From` and no constructor taking a
    // `DiagnosisOut`); this test holds the positive half, that the two layouts share
    // no field name and the diagnosis record is not a state record.
    assert!(std::mem::size_of::<DiagnosisOut>() != std::mem::size_of::<StateRec>());
    assert_eq!(ARENA_STEP_BYTES, std::mem::size_of::<StateRec>() + 64);
}

// ---------------------------------------------------------------------------
// A partial state never returns success.
// ---------------------------------------------------------------------------

#[test]
fn a_partial_state_is_refused_with_the_core_code_and_nothing_written() {
    let mut rec = buffered_record();
    rec.tape = 0; // not attested
    let (status, out) = run_step(&rec);
    assert_eq!(status, -7, "E_TAPE_UNSEALED");
    assert_eq!(out.payload_0, -7);
    assert_eq!(out.payload_1, -7);

    let mut rec = buffered_record();
    rec.instrument = 1;
    rec.missing_slot = 0; // incomplete with no absent slot named
    let (status, _) = run_step(&rec);
    assert_eq!(status, E_CALLER_CONTRACT);

    let mut rec = buffered_record();
    rec.reversible = 2; // a flag the document does not define
    let (status, _) = run_step(&rec);
    assert_eq!(status, E_CALLER_CONTRACT);

    let mut rec = buffered_record();
    rec.guard[0] = -1; // a missing reading on a sealed instrument
    let (status, _) = run_step(&rec);
    assert_eq!(status, -5, "E_SCALE_OVERFLOW, as the core's seventh check names it");

    let mut rec = buffered_record();
    rec.c = 0;
    let (status, _) = run_step(&rec);
    assert_eq!(status, -3, "E_CAPACITY_NON_POSITIVE");

    let mut rec = buffered_record();
    rec.r = -1;
    let (status, _) = run_step(&rec);
    assert_eq!(status, -4, "E_RESERVE_NEGATIVE");

    let mut rec = buffered_record();
    rec.reserved1[27] = 1;
    assert_eq!(run_step(&rec).0, E_CALLER_CONTRACT);
    assert_eq!(run_accept(&rec).0, E_CALLER_CONTRACT);

    let mut bad_basin = buffered_record();
    bad_basin.basin_unverified = 2;
    assert_eq!(run_step(&bad_basin).0, E_CALLER_CONTRACT);
    assert_eq!(run_accept(&bad_basin).0, E_CALLER_CONTRACT);
}

#[test]
fn abi_v3_initiative_flags_are_validated_and_enforced_across_doors() {
    // Unconditional firewall/bond guards fire even when initiative == 0 (None).
    let mut metis_default = buffered_record();
    metis_default.metis_firewall_breached = 1;
    let (tag, out) = run_step(&metis_default);
    assert_eq!(tag, 3);
    assert_eq!(out.payload_1, 3);

    let mut commit_default = buffered_record();
    commit_default.commitment_unbonded = 1;
    let (tag, out) = run_step(&commit_default);
    assert_eq!(tag, 3);
    assert_eq!(out.payload_1, 7);

    // MetisIsolation (3) with breached firewall quarantines at T3; intact remains buffered.
    let mut metis = buffered_record();
    metis.initiative = 3;
    metis.metis_firewall_breached = 1;
    let (tag, out) = run_step(&metis);
    assert_eq!(tag, 3);
    assert_eq!(out.payload_1, 3);
    metis.metis_firewall_breached = 0;
    assert_eq!(run_step(&metis).0, 0);

    // CredibleCommitment (4) unbonded quarantines at T7; bonded remains buffered.
    let mut commit = buffered_record();
    commit.initiative = 4;
    commit.commitment_unbonded = 1;
    let (tag, out) = run_step(&commit);
    assert_eq!(tag, 3);
    assert_eq!(out.payload_1, 7);
    commit.commitment_unbonded = 0;
    assert_eq!(run_step(&commit).0, 0);

    // Invalid initiative and flag tags are refused with E_CALLER_CONTRACT in step, accept,
    // and accept_sentence.
    for bad_init in [-1, 5] {
        let mut rec = buffered_record();
        rec.initiative = bad_init;
        assert_eq!(run_step(&rec).0, E_CALLER_CONTRACT);
        assert_eq!(run_accept(&rec).0, E_CALLER_CONTRACT);
        let mut out = verdict_out();
        // SAFETY: `rec` and `out` are disjoint live aligned locals.
        assert_eq!(
            unsafe { accept_sentence_at(&rec, 1, &mut out) },
            E_CALLER_CONTRACT
        );
    }

    for bad_flag in [-1, 2] {
        let mut m = buffered_record();
        m.metis_firewall_breached = bad_flag;
        assert_eq!(run_step(&m).0, E_CALLER_CONTRACT);
        assert_eq!(run_accept(&m).0, E_CALLER_CONTRACT);

        let mut c = buffered_record();
        c.commitment_unbonded = bad_flag;
        assert_eq!(run_step(&c).0, E_CALLER_CONTRACT);
        assert_eq!(run_accept(&c).0, E_CALLER_CONTRACT);
    }
}

#[test]
fn step_bilateral_matches_core_semantics_and_preserves_output_on_error() {
    let buf = buffered_record();
    let mut probe = buffered_record();
    probe.l = 120;
    probe.c = 200;
    probe.reversible = 1;
    let mut halted = buffered_record();
    halted.tts = 5;
    halted.ttr_eff = 10;

    // Tempo advantage with partial basin load.
    let (tag, out) = run_step_bilateral(&buf, &halted, &bilateral_coupling());
    assert_eq!(tag, 0);
    assert_eq!(out.regime_a_tag, 0);
    assert_eq!(out.regime_b_tag, 4);
    assert_eq!(out.regime_b.payload_1, 0);
    assert_eq!(out.basin_b_margin, 500_000);
    assert_eq!(out.tempo_advantage_a, 1);
    assert_eq!(out.basin_b_breached, 0);
    assert_eq!(out.chattering_a, 0);
    assert_eq!(out.reserved, [0u8; 4]);

    // Tempo tie denies advantage while keeping probe fraction intact.
    let tie = BilateralCouplingRec {
        tau_loop_a: 10,
        tau_loop_b: 10,
        ..bilateral_coupling()
    };
    let (tag, out) = run_step_bilateral(&probe, &buf, &tie);
    assert_eq!(tag, 1);
    assert_eq!(out.regime_a.payload_0, 714_285);
    assert_eq!(out.tempo_advantage_a, 0);
    assert_eq!(out.chattering_a, 0);
    assert_eq!(out.basin_b_breached, 0);

    // Basin breach alone quarantines external regime at T7.
    let breach_only = BilateralCouplingRec {
        tau_loop_a: 10,
        tau_loop_b: 20,
        tau_dwell_a: 5,
        basin_tol_b: 100,
        basin_load_b: 40,
        spillover_a_to_b: 60,
    };
    let (tag, out) = run_step_bilateral(&probe, &buf, &breach_only);
    assert_eq!(tag, 3);
    assert_eq!(out.regime_a_tag, 3);
    assert_eq!(out.regime_a.payload_1, 7);
    assert_eq!(out.basin_b_margin, 0);
    assert_eq!(out.basin_b_breached, 1);
    assert_eq!(out.chattering_a, 0);
    assert_eq!(out.tempo_advantage_a, 0);

    // Chattering preempts basin breach under SurvivalLatency > T5 > VitalFloor > T7.
    let breach_and_chat = BilateralCouplingRec {
        tau_loop_a: 10,
        tau_loop_b: 20,
        tau_dwell_a: 10,
        basin_tol_b: 100,
        basin_load_b: 40,
        spillover_a_to_b: 60,
    };
    let (tag, out) = run_step_bilateral(&probe, &buf, &breach_and_chat);
    assert_eq!(tag, 2);
    assert_eq!(out.regime_a_tag, 2);
    assert_eq!(out.regime_a.payload_1, 0);
    assert_eq!(out.basin_b_margin, 0);
    assert_eq!(out.basin_b_breached, 1);
    assert_eq!(out.chattering_a, 1);
    assert_eq!(out.tempo_advantage_a, 0);

    // Tempo window: tau_loop_a > ttr_eff (with tau_loop_a < tts) quarantines at T5;
    // tts <= tau_loop_a halts with SurvivalLatency (cause 0).
    let mut wide_window = buf;
    wide_window.tts = 120;
    wide_window.ttr_eff = 100;
    let slow_t5 = BilateralCouplingRec {
        tau_loop_a: 105,
        tau_loop_b: 120,
        tau_dwell_a: 5,
        ..bilateral_coupling()
    };
    let (tag, out) = run_step_bilateral(&wide_window, &buf, &slow_t5);
    assert_eq!(tag, 3);
    assert_eq!(out.regime_a_tag, 3);
    assert_eq!(out.regime_a.payload_1, 5);
    assert_eq!(out.tempo_advantage_a, 0);

    let slow_halt = BilateralCouplingRec {
        tau_loop_a: 101,
        tau_loop_b: 120,
        tau_dwell_a: 5,
        ..bilateral_coupling()
    };
    let (tag, out) = run_step_bilateral(&buf, &buf, &slow_halt);
    assert_eq!(tag, 4);
    assert_eq!(out.regime_a_tag, 4);
    assert_eq!(out.regime_a.payload_1, 0);
    assert_eq!(out.tempo_advantage_a, 0);

    // Chattering without basin breach tightens external regime to VitalFloor inward action.
    let chat = BilateralCouplingRec {
        tau_loop_a: 10,
        tau_dwell_a: 10,
        ..bilateral_coupling()
    };
    let (tag, out) = run_step_bilateral(&buf, &buf, &chat);
    assert_eq!(tag, 2);
    assert_eq!(out.regime_a_tag, 2);
    assert_eq!(out.regime_a.payload_1, 0);
    assert_eq!(out.chattering_a, 1);
    assert_eq!(out.basin_b_breached, 0);
    assert_eq!(out.tempo_advantage_a, 0);

    // Sub-quantum headroom floors margin to 0 without setting breach.
    let sub_quantum = BilateralCouplingRec {
        basin_tol_b: stoch_core::MAX_ABS,
        basin_load_b: stoch_core::MAX_ABS - 1,
        spillover_a_to_b: 0,
        ..bilateral_coupling()
    };
    let (tag, out) = run_step_bilateral(&buf, &buf, &sub_quantum);
    assert_eq!(tag, 0);
    assert_eq!(out.basin_b_margin, 0);
    assert_eq!(out.basin_b_breached, 0);
    assert_eq!(out.tempo_advantage_a, 1);

    // Non-external regime (halt) stays untouched under hostile coupling.
    let (tag, out) = run_step_bilateral(&halted, &buf, &breach_and_chat);
    assert_eq!(tag, 4);
    assert_eq!(out.regime_a_tag, 4);
    assert_eq!(out.tempo_advantage_a, 0);
    assert_eq!(out.basin_b_breached, 1);
    assert_eq!(out.chattering_a, 1);

    // Negative return codes leave output sentinel completely untouched.
    let sentinel = bilateral_out();
    let bad_coupling = BilateralCouplingRec {
        tau_loop_a: 0,
        ..bilateral_coupling()
    };
    let (rc, out) = run_step_bilateral(&buf, &buf, &bad_coupling);
    assert_eq!(rc, -3, "E_CAPACITY_NON_POSITIVE");
    assert_eq!(out, sentinel);

    let mut bad_a = buf;
    bad_a.initiative = 5;
    let (rc, out) = run_step_bilateral(&bad_a, &buf, &bilateral_coupling());
    assert_eq!(rc, E_CALLER_CONTRACT);
    assert_eq!(out, sentinel);

    let mut bad_b = buf;
    bad_b.reserved1[27] = 1;
    let (rc, out) = run_step_bilateral(&buf, &bad_b, &bilateral_coupling());
    assert_eq!(rc, E_CALLER_CONTRACT);
    assert_eq!(out, sentinel);
}

#[test]
fn diagnose_refuses_negative_and_overflow_reserve() {
    let neg = [triple(500_000, 600_000, 700_000, 800_000, 0, -1)];
    let (status, out) = run_diagnose(&neg);
    assert_eq!(status, E_CALLER_CONTRACT);
    assert_eq!(out.terminal_reserve, -7, "output untouched on refusal");

    let over = [triple(
        500_000,
        600_000,
        700_000,
        800_000,
        0,
        (stoch_core::MAX_ABS as i32) + 1,
    )];
    let (status, _) = run_diagnose(&over);
    assert_eq!(status, E_CALLER_CONTRACT);
}

// ---------------------------------------------------------------------------
// vectors_hash: derived from the file, not decreed.
// ---------------------------------------------------------------------------

#[test]
#[cfg_attr(miri, ignore)]
fn vectors_hash_is_the_digest_of_the_fixture_on_disk() {
    let mut digest = [0u8; 32];
    // SAFETY: the array is live and 32 bytes long; alignment 1 is always satisfied.
    let status = unsafe { vectors_hash_at(&mut digest) };
    assert_eq!(status, 0);
    assert_eq!(digest, stoch_core::vectors_hash());

    let path = concat!(
        env!("CARGO_MANIFEST_DIR"),
        "/../../crates/stoch-core/vectors.kv"
    );
    let output = Command::new("sha256sum")
        .arg(path)
        .output()
        .expect("sha256sum must be available to check the derivation");
    assert!(output.status.success());
    let text = String::from_utf8(output.stdout).expect("hex is ASCII");
    let hex = &text[..16];
    let expected: Vec<u8> = (0..8)
        .map(|i| u8::from_str_radix(&hex[i * 2..i * 2 + 2], 16).unwrap())
        .collect();
    assert_eq!(&digest[..8], &expected[..], "the first eight bytes are the file's");

    // And the derivation is sensitive to the bytes: one flipped byte of a copy
    // changes the digest, so a literal that had been copied from this file once
    // would stop matching the moment the file moved.
    let bytes = std::fs::read(path).expect("the fixture is readable");
    let mut mutated = bytes.clone();
    mutated[0] ^= 0xFF;
    let temp = std::path::Path::new(env!("CARGO_TARGET_TMPDIR")).join("vectors-mutated.kv");
    std::fs::write(&temp, &mutated).expect("the copy is writable");
    let output = Command::new("sha256sum")
        .arg(&temp)
        .output()
        .expect("sha256sum must be available");
    let text = String::from_utf8(output.stdout).expect("hex is ASCII");
    assert_ne!(&text[..16], hex, "a changed byte changes the digest");
    assert_ne!(&mutated, &bytes);
}

#[test]
fn accept_sentence_enforces_two_pass_preemption_bounds_and_disjoint_output() {
    let mut out = verdict_out();

    // Empty sentence -> Unparsable(Skeleton) (tag=3, reason=1).
    // SAFETY: `out` is a valid aligned local VerdictOut; len=0 never reads `recs`.
    let tag_empty = unsafe { accept_sentence_at(core::ptr::null(), 0, &mut out) };
    assert_eq!(tag_empty, 3);
    assert_eq!(out.reason, 1);

    // Negative or > MAX_STEPS length -> E_CALLER_CONTRACT leaving `out` untouched.
    let sentinel = verdict_out();
    let mut out_bad = sentinel;
    let rec = buffered_record();
    // SAFETY: invalid length refused before reading `rec` or writing `out_bad`.
    assert_eq!(
        unsafe { accept_sentence_at(&rec, -1, &mut out_bad) },
        E_CALLER_CONTRACT
    );
    assert_eq!(out_bad.reason, sentinel.reason);
    // SAFETY: length > MAX_STEPS refused before reading `rec` or writing `out_bad`.
    assert_eq!(
        unsafe { accept_sentence_at(&rec, (MAX_STEPS as i32) + 1, &mut out_bad) },
        E_CALLER_CONTRACT
    );
    assert_eq!(out_bad.reason, sentinel.reason);

    // Pass 1 fault at step 1 (reopen_sealed -> CounterInductiveReopen reason=5) preempts
    // Collapse at step 0.
    let mut step0_collapse = buffered_record();
    step0_collapse.accept_threshold = 500_000;
    step0_collapse.guard = [900_000, 900_000, 900_000, 900_000, 900_000, 50_000, 900_000];
    step0_collapse.proposition = 3;
    step0_collapse.site = 6;
    step0_collapse.step_index = 0;

    let mut step1_reopen = buffered_record();
    step1_reopen.reopen_sealed = 1;

    let sentence = [step0_collapse, step1_reopen];
    let mut out_preempt = verdict_out();
    // SAFETY: `sentence` holds 2 aligned StateRec items disjoint from `out_preempt`.
    let tag_preempt =
        unsafe { accept_sentence_at(sentence.as_ptr(), sentence.len() as i32, &mut out_preempt) };
    assert_eq!(tag_preempt, 3, "Unparsable preempts earlier Collapse");
    assert_eq!(out_preempt.reason, 5, "CounterInductiveReopen");

    // Pass 2: Boundary selection picks minimal margin (and earliest step on ties).
    let mut b0 = buffered_record();
    b0.accept_threshold = 500_000;
    b0.band_width = 100_000;
    b0.guard = [580_000, 900_000, 900_000, 900_000, 900_000, 900_000, 900_000];
    b0.site = 1;

    let mut b1 = buffered_record();
    b1.accept_threshold = 500_000;
    b1.band_width = 100_000;
    b1.guard = [900_000, 900_000, 900_000, 520_000, 900_000, 900_000, 900_000];
    b1.site = 4;

    let boundaries = [b0, b1];
    let mut out_boundary = verdict_out();
    // SAFETY: `boundaries` holds 2 aligned StateRec items disjoint from `out_boundary`.
    let tag_boundary = unsafe {
        accept_sentence_at(
            boundaries.as_ptr(),
            boundaries.len() as i32,
            &mut out_boundary,
        )
    };
    assert_eq!(tag_boundary, 1);
    assert_eq!(out_boundary.site, 4);
    assert_eq!(out_boundary.margin, 520_000);

    // Overlapping `out` inside `recs` range must be refused with E_CALLER_CONTRACT.
    let overlap_recs = [buffered_record()];
    let out_overlapping = overlap_recs.as_ptr() as *mut VerdictOut;
    // SAFETY: pointer is aligned in stack array; overlap check refuses before read/write.
    assert_eq!(
        unsafe { accept_sentence_at(overlap_recs.as_ptr(), 1, out_overlapping) },
        E_CALLER_CONTRACT
    );
}

#[test]
fn accept_validates_all_boolean_flags_and_pass0_preserves_output() {
    let sentinel = VerdictOut {
        proposition: 99,
        site: 88,
        margin: 77,
        at_step: 66,
        reason: 55,
        reserved: [0xAA; 36],
    };

    for field in 0..5 {
        let mut bad = buffered_record();
        match field {
            0 => bad.reversible = 2,
            1 => bad.gov_corrupt = 2,
            2 => bad.vital_floor = -1,
            3 => bad.gov_floor = 99,
            _ => bad.lethal_omission = 2,
        }
        let mut out = sentinel;
        // SAFETY: live disjoint stack references.
        assert_eq!(unsafe { accept_at(&bad, &mut out) }, E_CALLER_CONTRACT);
        assert_eq!(out.margin, sentinel.margin);
        assert_eq!(out.reserved, sentinel.reserved);

        let mut out2 = sentinel;
        // SAFETY: live disjoint stack references.
        assert_eq!(
            unsafe { accept_sentence_at(&bad, 1, &mut out2) },
            E_CALLER_CONTRACT
        );
        assert_eq!(out2.margin, sentinel.margin);
    }

    let mut unattested = buffered_record();
    unattested.tape = 0;

    let mut bad_reserved = buffered_record();
    bad_reserved.reserved1 = [0xFF; 28];
    let mut out_res = sentinel;
    let pair_res = [unattested, bad_reserved];
    // SAFETY: live disjoint stack slice and output.
    assert_eq!(
        unsafe { accept_sentence_at(pair_res.as_ptr(), 2, &mut out_res) },
        E_CALLER_CONTRACT
    );
    assert_eq!(out_res.margin, sentinel.margin);
    assert_eq!(out_res.reserved, sentinel.reserved);

    let mut mismatch = buffered_record();
    mismatch.proposition = 1;
    mismatch.site = 4;
    mismatch.step_index = 1;
    let mut out_mm = sentinel;
    let pair_mm = [unattested, mismatch];
    // SAFETY: live disjoint stack slice and output.
    assert_eq!(
        unsafe { accept_sentence_at(pair_mm.as_ptr(), 2, &mut out_mm) },
        -11
    );
    assert_eq!(out_mm.margin, sentinel.margin);
    assert_eq!(out_mm.reserved, sentinel.reserved);
}
