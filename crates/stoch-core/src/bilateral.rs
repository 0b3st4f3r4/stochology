//! Bilateral tempo and basin-spillover coupling operator (Chs. 24 & 63).
//!
//! Reduced integer unidirectional `A -> B` coupling primitive pairing two
//! independent sealed states (`state_a`, `state_b`) with an exact integer
//! [`BilateralCoupling`] record capturing actor `A`'s loop latency against
//! rival `B`, `A`'s anti-chattering dwell floor, and external spillover from
//! `A` onto `B`'s reception basin (`TwoArcherParams.thetaBasinStep` /
//! `BilateralStep` parity).
//!
//! **Scope limits:** this primitive omits bottleneck service rate `mu_A`
//! (`TempoWindow.stable`), folds `omega_B * kappa * b_A` into the single
//! caller-supplied `spillover_a_to_b`, omits reverse `B -> A` coupling, and
//! omits any unmonitored third perimeter `C` (Ch. 63:170). Consequently,
//! `tempo_advantage_a == true` does **not** certify queueing stability,
//! reciprocal viability, or third-perimeter non-export.
//!
//! All arithmetic is exact signed integer math (`i64` checked intermediates, floor
//! division in millionths of [`SCALE`], clamped to `0 ..= SCALE`). The coupling
//! checks are strictly **non-weakening** and align with [`step`]'s precedence:
//! on an external regime emitted for `A` (`Regime::BufferedAction` or
//! `Regime::ReversibleFractionalProbe`), they apply in exact order:
//!
//! 1. `state_a.params.tts <= tau_loop_a` -> `AlgedonicHalt { cause: SurvivalLatency }`
//!    (empty *kairós* window when loop meets or exceeds survival exhaustion);
//! 2. `tau_loop_a > state_a.params.ttr_eff` -> `Quarantine { missing: MissingSlot::T5 }`
//!    (declared recovery latency violates `TTR_eff >= tau_loop_A` / `httrGeLoop`);
//! 3. `chattering_a` (`tau_loop_a <= tau_dwell_a`) -> `InwardAction { breached: VitalFloor }`
//!    (matches [`step`]'s `VitalFloor > T7` precedence);
//! 4. `basin_b_breached` -> `Quarantine { missing: MissingSlot::T7 }`.
//!
//! Every earlier inward, quarantine, halt, or `ActionSet::None` (`U <= C`) outcome
//! is preserved untouched.

use crate::{step, Constraint, Error, HaltCause, MissingSlot, Regime, State, MAX_ABS, SCALE};

/// Exact integer coupling parameters between actor `A` and counterpart basin `B`.
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub struct BilateralCoupling {
    /// Actor `A`'s decision-action loop interval (`tau_loop_A > 0`).
    pub tau_loop_a: i64,
    /// Counterpart `B`'s decision-action loop interval (`tau_loop_B > 0`).
    pub tau_loop_b: i64,
    /// Actor `A`'s minimum anti-chattering dwell interval (`0 <= tau_dwell_A <= MAX_ABS`).
    pub tau_dwell_a: i64,
    /// Reception basin `B`'s total tolerance threshold (`basin_tol_B > 0`).
    pub basin_tol_b: i64,
    /// Baseline external load already present on basin `B` (`0 <= basin_load_B <= MAX_ABS`).
    pub basin_load_b: i64,
    /// Incremental spillover imposed by `A` onto basin `B` (`0 <= spillover_a_to_b <= MAX_ABS`).
    pub spillover_a_to_b: i64,
}

impl BilateralCoupling {
    /// Construct a bilateral coupling descriptor from its six integer quantities.
    pub const fn new(
        tau_loop_a: i64,
        tau_loop_b: i64,
        tau_dwell_a: i64,
        basin_tol_b: i64,
        basin_load_b: i64,
        spillover_a_to_b: i64,
    ) -> Self {
        BilateralCoupling {
            tau_loop_a,
            tau_loop_b,
            tau_dwell_a,
            basin_tol_b,
            basin_load_b,
            spillover_a_to_b,
        }
    }
}

/// Result of evaluating [`step_bilateral`] across actor `A`, counterpart `B`, and basin `B`.
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub struct BilateralOutcome {
    /// Effective regime for actor `A` after non-weakening basin and dwell enforcement.
    pub regime_a: Regime,
    /// Unmodified canonical operator regime for counterpart `B`.
    pub regime_b: Regime,
    /// `true` iff `A` clears `tts`, `httrGeLoop` (`tau_loop_a <= ttr_eff`), dwell,
    /// and basin checks, acts strictly faster than `B`, and retains an external regime.
    /// Does **not** certify `mu_A` stability, `B -> A` coupling, or perimeter `C` (Ch. 63:170).
    pub tempo_advantage_a: bool,
    /// Exact floor remaining margin on basin `B` in millionths (`0 ..= SCALE`).
    pub basin_b_margin: i64,
    /// `true` iff `basin_load_b + spillover_a_to_b >= basin_tol_b`.
    pub basin_b_breached: bool,
    /// `true` iff `tau_loop_a <= tau_dwell_a` (dwell floor violated).
    pub chattering_a: bool,
}

/// Validates a strictly positive quantity inside `1 ..= MAX_ABS`.
fn validate_positive(value: i64) -> Result<(), Error> {
    if value <= 0 {
        Err(Error::CapacityNonPositive)
    } else if value > MAX_ABS {
        Err(Error::ScaleOverflow)
    } else {
        Ok(())
    }
}

/// Validates a nonnegative quantity inside `0 ..= MAX_ABS`.
fn validate_nonneg(value: i64) -> Result<(), Error> {
    if !(0..=MAX_ABS).contains(&value) {
        Err(Error::ScaleOverflow)
    } else {
        Ok(())
    }
}

/// Computes exact floored reception-basin margin on `B` in millionths (`0 ..= SCALE`)
/// together with the exact breach indicator `total_load >= basin_tol_b`.
///
/// Sub-quantum positive headroom (`total_load < tol` with `(tol - total_load) * SCALE < tol`)
/// floors `basin_b_margin` to `0` while keeping `basin_b_breached == false`.
fn basin_margin_b(coupling: &BilateralCoupling) -> Result<(i64, bool), Error> {
    let total_load = coupling
        .basin_load_b
        .checked_add(coupling.spillover_a_to_b)
        .ok_or(Error::ScaleOverflow)?;
    let tol = coupling.basin_tol_b;
    if total_load >= tol {
        Ok((0, true))
    } else {
        let rem = tol.checked_sub(total_load).ok_or(Error::ScaleOverflow)?;
        let num = rem.checked_mul(SCALE).ok_or(Error::ScaleOverflow)?;
        let raw = num.checked_div(tol).ok_or(Error::ScaleOverflow)?;
        Ok((raw.clamp(0, SCALE), false))
    }
}

/// Evaluates actor `A` and counterpart `B` under reduced unidirectional `A -> B`
/// tempo and basin constraints.
///
/// Omits `mu_A` (`TempoWindow.stable`), folds `omega_B * kappa * b_A` into
/// `spillover_a_to_b`, omits `B -> A` coupling, and omits third perimeter `C`
/// (Ch. 63:170); `tempo_advantage_a == true` therefore certifies neither
/// reciprocal viability nor third-perimeter non-export. `ActionSet::None` on
/// `U <= C` is preserved unchanged as a safe non-external outcome.
///
/// Returns [`Error::CapacityNonPositive`] if `tau_loop_a`, `tau_loop_b`, or `basin_tol_b`
/// is non-positive, and [`Error::ScaleOverflow`] if any coupling field exceeds [`MAX_ABS`]
/// or if `tau_dwell_a`, `basin_load_b`, or `spillover_a_to_b` is negative. Operator errors
/// from [`step`] on either state propagate unchanged.
///
/// Neither argument can accept a diagnostic fold:
///
/// ```compile_fail
/// use stoch_core::{diagnose, step_bilateral, BilateralCoupling, Score, StepReading, Trajectory};
///
/// let readings = [StepReading {
///     s_epi: Score::Present(1),
///     s_vital: Score::Present(1),
///     s_gov: Score::Present(1),
///     theta_basin: Score::Present(1),
///     absorbed: false,
///     reserve: 10,
/// }];
/// let trajectory = Trajectory::seal(&readings);
/// let diagnosis = diagnose(&trajectory);
/// let coupling = BilateralCoupling::new(10, 20, 5, 100, 10, 10);
/// // `step_bilateral` takes `&State`, never `&Diagnosis`.
/// let _ = step_bilateral(&diagnosis, &diagnosis, &coupling);
/// ```
pub fn step_bilateral(
    state_a: &State,
    state_b: &State,
    coupling: &BilateralCoupling,
) -> Result<BilateralOutcome, Error> {
    validate_positive(coupling.tau_loop_a)?;
    validate_positive(coupling.tau_loop_b)?;
    validate_positive(coupling.basin_tol_b)?;
    validate_nonneg(coupling.tau_dwell_a)?;
    validate_nonneg(coupling.basin_load_b)?;
    validate_nonneg(coupling.spillover_a_to_b)?;

    let (basin_b_margin, basin_b_breached) = basin_margin_b(coupling)?;
    let raw_a = step(state_a)?;
    let regime_b = step(state_b)?;
    let chattering_a = coupling.tau_loop_a <= coupling.tau_dwell_a;

    let regime_a = if matches!(
        raw_a,
        Regime::BufferedAction | Regime::ReversibleFractionalProbe { .. }
    ) {
        if state_a.params.tts <= coupling.tau_loop_a {
            Regime::AlgedonicHalt {
                cause: HaltCause::SurvivalLatency,
            }
        } else if coupling.tau_loop_a > state_a.params.ttr_eff {
            Regime::Quarantine {
                missing: MissingSlot::T5,
            }
        } else if chattering_a {
            Regime::InwardAction {
                breached: Constraint::VitalFloor,
            }
        } else if basin_b_breached {
            Regime::Quarantine {
                missing: MissingSlot::T7,
            }
        } else {
            raw_a
        }
    } else {
        raw_a
    };

    let tempo_advantage_a = !chattering_a
        && !basin_b_breached
        && coupling.tau_loop_a <= state_a.params.ttr_eff
        && coupling.tau_loop_a < coupling.tau_loop_b
        && matches!(
            regime_a,
            Regime::BufferedAction | Regime::ReversibleFractionalProbe { .. }
        );

    Ok(BilateralOutcome {
        regime_a,
        regime_b,
        tempo_advantage_a,
        basin_b_margin,
        basin_b_breached,
        chattering_a,
    })
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::{
        Bounds, Capacity, ControlTape, Guards, HaltCause, Instrument, Params, SevenReadings,
        Thresholds,
    };

    fn sealed_state(l: i64, u: i64, c: i64, params: Params, instrument: Instrument) -> State {
        State::seal(
            ControlTape::Attested,
            Bounds::new(l, u, 1000, 0),
            Capacity::new(c, 0, 1000),
            Guards::new(instrument),
            params,
        )
        .unwrap()
    }

    fn clean_params() -> Params {
        Params::new(11, 10, true, false, false, false, Thresholds::new(0, 0))
    }

    fn sealed_inst() -> Instrument {
        Instrument::Sealed(SevenReadings::new([SCALE; 7]))
    }

    fn buffered_state() -> State {
        sealed_state(400, 800, 200, clean_params(), sealed_inst())
    }

    fn probe_state() -> State {
        sealed_state(120, 400, 200, clean_params(), sealed_inst())
    }

    #[test]
    fn validates_coupling_bounds_with_closed_error_codes() {
        let a = buffered_state();
        let b = buffered_state();

        for bad in [
            BilateralCoupling::new(0, 20, 5, 100, 0, 0),
            BilateralCoupling::new(-1, 20, 5, 100, 0, 0),
            BilateralCoupling::new(10, 0, 5, 100, 0, 0),
            BilateralCoupling::new(10, -3, 5, 100, 0, 0),
            BilateralCoupling::new(10, 20, 5, 0, 0, 0),
            BilateralCoupling::new(10, 20, 5, -5, 0, 0),
        ] {
            assert_eq!(step_bilateral(&a, &b, &bad), Err(Error::CapacityNonPositive));
        }

        let over = MAX_ABS + 1;
        for bad in [
            BilateralCoupling::new(over, 20, 5, 100, 0, 0),
            BilateralCoupling::new(10, over, 5, 100, 0, 0),
            BilateralCoupling::new(10, 20, 5, over, 0, 0),
            BilateralCoupling::new(10, 20, -1, 100, 0, 0),
            BilateralCoupling::new(10, 20, over, 100, 0, 0),
            BilateralCoupling::new(10, 20, 5, 100, -1, 0),
            BilateralCoupling::new(10, 20, 5, 100, over, 0),
            BilateralCoupling::new(10, 20, 5, 100, 0, -1),
            BilateralCoupling::new(10, 20, 5, 100, 0, over),
        ] {
            assert_eq!(step_bilateral(&a, &b, &bad), Err(Error::ScaleOverflow));
        }
    }

    #[test]
    fn computes_exact_basin_margins_and_handles_max_abs_without_overflow() {
        let a = buffered_state();
        let b = buffered_state();

        let zero_load = step_bilateral(&a, &b, &BilateralCoupling::new(10, 20, 5, 100, 0, 0))
            .unwrap();
        assert_eq!(zero_load.basin_b_margin, SCALE);
        assert!(!zero_load.basin_b_breached);
        assert!(zero_load.tempo_advantage_a);
        assert!(!zero_load.chattering_a);

        let half_load = step_bilateral(&a, &b, &BilateralCoupling::new(10, 20, 5, 100, 20, 30))
            .unwrap();
        assert_eq!(half_load.basin_b_margin, SCALE / 2);
        assert!(!half_load.basin_b_breached);

        let equal_load = step_bilateral(&a, &b, &BilateralCoupling::new(10, 20, 5, 100, 40, 60))
            .unwrap();
        assert_eq!(equal_load.basin_b_margin, 0);
        assert!(equal_load.basin_b_breached);
        assert_eq!(
            equal_load.regime_a,
            Regime::Quarantine {
                missing: MissingSlot::T7
            }
        );
        assert!(!equal_load.tempo_advantage_a);

        let sub_quantum = step_bilateral(
            &a,
            &b,
            &BilateralCoupling::new(10, 20, 5, MAX_ABS, MAX_ABS - 1, 0),
        )
        .unwrap();
        assert_eq!(sub_quantum.basin_b_margin, 0);
        assert!(!sub_quantum.basin_b_breached);
        assert_eq!(sub_quantum.regime_a, Regime::BufferedAction);
        assert!(sub_quantum.tempo_advantage_a);

        let max_sum = step_bilateral(
            &a,
            &b,
            &BilateralCoupling::new(MAX_ABS, MAX_ABS, MAX_ABS, MAX_ABS, MAX_ABS, MAX_ABS),
        )
        .unwrap();
        assert_eq!(max_sum.basin_b_margin, 0);
        assert!(max_sum.basin_b_breached);
        assert!(max_sum.chattering_a);
        // `clean_params()` has `tts = 11 <= MAX_ABS = tau_loop_a`, so SurvivalLatency wins.
        assert_eq!(
            max_sum.regime_a,
            Regime::AlgedonicHalt {
                cause: HaltCause::SurvivalLatency
            }
        );
        assert!(!max_sum.tempo_advantage_a);
    }

    #[test]
    fn enforces_step_aligned_tts_ttr_dwell_tempo_and_basin_precedence() {
        let b = sealed_state(400, 800, 200, Params::new(5, 10, true, false, false, false, Thresholds::new(0, 0)), sealed_inst());
        let expected_b = Regime::AlgedonicHalt {
            cause: HaltCause::SurvivalLatency,
        };

        // `Logic F1` audit witness: `tts = 11, ttr_eff = 10, tau_loop_a = 15` halts.
        let loop_exceeds_tts = step_bilateral(
            &buffered_state(),
            &b,
            &BilateralCoupling::new(15, 20, 5, 100, 10, 10),
        )
        .unwrap();
        assert_eq!(
            loop_exceeds_tts.regime_a,
            Regime::AlgedonicHalt {
                cause: HaltCause::SurvivalLatency
            }
        );
        assert!(!loop_exceeds_tts.tempo_advantage_a);
        assert_eq!(loop_exceeds_tts.regime_b, expected_b);

        // Equality boundary `tts == tau_loop_a` also halts (preempting `T5`, dwell, and `T7`).
        let loop_eq_tts = step_bilateral(
            &buffered_state(),
            &b,
            &BilateralCoupling::new(11, 20, 11, 100, 50, 60),
        )
        .unwrap();
        assert_eq!(
            loop_eq_tts.regime_a,
            Regime::AlgedonicHalt {
                cause: HaltCause::SurvivalLatency
            }
        );
        assert!(loop_eq_tts.basin_b_breached);
        assert!(loop_eq_tts.chattering_a);
        assert!(!loop_eq_tts.tempo_advantage_a);

        // `httrGeLoop`: `tau_loop_a > ttr_eff` while `tts > tau_loop_a` quarantines at `T5`
        // (preempting chattering and basin breach).
        let long_tts = sealed_state(
            400,
            800,
            200,
            Params::new(20, 10, true, false, false, false, Thresholds::new(0, 0)),
            sealed_inst(),
        );
        let httr_violated = step_bilateral(
            &long_tts,
            &b,
            &BilateralCoupling::new(15, 20, 15, 100, 50, 60),
        )
        .unwrap();
        assert_eq!(
            httr_violated.regime_a,
            Regime::Quarantine {
                missing: MissingSlot::T5
            }
        );
        assert!(httr_violated.basin_b_breached);
        assert!(httr_violated.chattering_a);
        assert!(!httr_violated.tempo_advantage_a);

        // `tau_loop_a == tau_dwell_a` triggers chattering inward turn on buffered and probe regimes.
        let chat_buf = step_bilateral(
            &buffered_state(),
            &b,
            &BilateralCoupling::new(10, 20, 10, 100, 10, 10),
        )
        .unwrap();
        assert!(chat_buf.chattering_a);
        assert!(!chat_buf.basin_b_breached);
        assert!(!chat_buf.tempo_advantage_a);
        assert_eq!(
            chat_buf.regime_a,
            Regime::InwardAction {
                breached: Constraint::VitalFloor
            }
        );
        assert_eq!(chat_buf.regime_b, expected_b);

        let chat_probe = step_bilateral(
            &probe_state(),
            &b,
            &BilateralCoupling::new(10, 20, 10, 100, 10, 10),
        )
        .unwrap();
        assert!(chat_probe.chattering_a);
        assert_eq!(
            chat_probe.regime_a,
            Regime::InwardAction {
                breached: Constraint::VitalFloor
            }
        );

        // `tau_loop_a == tau_loop_b` denies tempo advantage without altering external regime.
        let tie = step_bilateral(
            &probe_state(),
            &b,
            &BilateralCoupling::new(10, 10, 5, 100, 10, 10),
        )
        .unwrap();
        assert!(!tie.chattering_a);
        assert!(!tie.basin_b_breached);
        assert!(!tie.tempo_advantage_a);
        assert_eq!(
            tie.regime_a,
            Regime::ReversibleFractionalProbe { fraction: 714_285 }
        );

        // Strict advantage on reversible probe preserves fraction and sets `tempo_advantage_a`.
        let faster_probe = step_bilateral(
            &probe_state(),
            &b,
            &BilateralCoupling::new(9, 10, 5, 100, 10, 10),
        )
        .unwrap();
        assert!(faster_probe.tempo_advantage_a);
        assert_eq!(
            faster_probe.regime_a,
            Regime::ReversibleFractionalProbe { fraction: 714_285 }
        );

        // `Logic F3`: `VitalFloor` (chattering) takes precedence over `T7` (basin breach),
        // matching `step.rs`'s `VitalFloor > T7` ordering.
        let both = step_bilateral(
            &probe_state(),
            &b,
            &BilateralCoupling::new(10, 20, 10, 100, 50, 60),
        )
        .unwrap();
        assert!(both.basin_b_breached);
        assert!(both.chattering_a);
        assert!(!both.tempo_advantage_a);
        assert_eq!(
            both.regime_a,
            Regime::InwardAction {
                breached: Constraint::VitalFloor
            }
        );
    }

    #[test]
    fn never_weakens_non_external_regimes_and_propagates_step_errors() {
        let b = buffered_state();
        // Trips all four external guards (`tts <= tau_loop_a`, `tau_loop_a > ttr_eff`,
        // `chattering_a`, and `basin_b_breached`) simultaneously.
        let hostile = BilateralCoupling::new(15, 20, 15, 100, 80, 30);

        let halt = sealed_state(
            400,
            800,
            200,
            Params::new(5, 10, true, false, false, false, Thresholds::new(0, 0)),
            sealed_inst(),
        );
        let quar = sealed_state(
            400,
            800,
            200,
            clean_params(),
            Instrument::Incomplete(MissingSlot::T1),
        );
        let inward = sealed_state(
            400,
            800,
            200,
            Params::new(11, 10, true, false, true, false, Thresholds::new(0, 0)),
            sealed_inst(),
        );
        let no_action = sealed_state(100, 150, 200, clean_params(), sealed_inst());

        for state_a in [halt, quar, inward, no_action] {
            let expected = step(&state_a).unwrap();
            let out = step_bilateral(&state_a, &b, &hostile).unwrap();
            assert_eq!(out.regime_a, expected);
            assert!(out.basin_b_breached);
            assert!(out.chattering_a);
            assert!(!out.tempo_advantage_a);
        }

        let underflow = sealed_state(0, MAX_ABS, MAX_ABS - 1, clean_params(), sealed_inst());
        assert_eq!(
            step_bilateral(&underflow, &b, &BilateralCoupling::new(10, 20, 5, 100, 0, 0)),
            Err(Error::ProbeUnderflow)
        );
        assert_eq!(
            step_bilateral(&b, &underflow, &BilateralCoupling::new(10, 20, 5, 100, 0, 0)),
            Err(Error::ProbeUnderflow)
        );
    }
}

#[cfg(kani)]
mod kani_proofs {
    use super::*;
    use crate::{Bounds, Capacity, ControlTape, Guards, Instrument, Params, SevenReadings, Thresholds};

    #[kani::proof]
    fn verify_step_bilateral_total_and_bounded() {
        let state_a = State::seal(
            ControlTape::Attested,
            Bounds::new(400, 800, 1000, 0),
            Capacity::new(200, 0, 1000),
            Guards::new(Instrument::Sealed(SevenReadings::new([SCALE; 7]))),
            Params::new(11, 10, true, false, false, false, Thresholds::new(0, 0)),
        )
        .unwrap();
        let state_b = State::seal(
            ControlTape::Attested,
            Bounds::new(100, 150, 1000, 0),
            Capacity::new(200, 0, 1000),
            Guards::new(Instrument::Sealed(SevenReadings::new([SCALE; 7]))),
            Params::new(11, 10, true, false, false, false, Thresholds::new(0, 0)),
        )
        .unwrap();

        // Explicit extreme boundary: MAX_ABS sums never overflow and `tts <= tau_loop_a` halts.
        let extreme = BilateralCoupling::new(MAX_ABS, MAX_ABS, MAX_ABS, MAX_ABS, MAX_ABS, MAX_ABS);
        let ext_out = step_bilateral(&state_a, &state_b, &extreme).unwrap();
        assert_eq!(ext_out.basin_b_margin, 0);
        assert!(ext_out.basin_b_breached);
        assert!(ext_out.chattering_a);
        assert_eq!(
            ext_out.regime_a,
            Regime::AlgedonicHalt {
                cause: HaltCause::SurvivalLatency
            }
        );
        assert!(!ext_out.tempo_advantage_a);

        // Symbolic bounded sweep over positive/nonnegative coupling invariants.
        let tl_a: i16 = kani::any();
        let tl_b: i16 = kani::any();
        let td_a: i16 = kani::any();
        let tol_b: i16 = kani::any();
        let load_b: i16 = kani::any();
        let spill: i16 = kani::any();
        let coupling = BilateralCoupling::new(
            i64::from(tl_a),
            i64::from(tl_b),
            i64::from(td_a),
            i64::from(tol_b),
            i64::from(load_b),
            i64::from(spill),
        );
        match step_bilateral(&state_a, &state_b, &coupling) {
            Ok(out) => {
                assert!(0 <= out.basin_b_margin && out.basin_b_margin <= SCALE);
                assert_eq!(out.chattering_a, coupling.tau_loop_a <= coupling.tau_dwell_a);
                let total = i128::from(coupling.basin_load_b) + i128::from(coupling.spillover_a_to_b);
                assert_eq!(out.basin_b_breached, total >= i128::from(coupling.basin_tol_b));
                if out.basin_b_breached {
                    assert_eq!(out.basin_b_margin, 0);
                    assert!(!out.tempo_advantage_a);
                }
                if state_a.params.tts <= coupling.tau_loop_a {
                    assert_eq!(
                        out.regime_a,
                        Regime::AlgedonicHalt {
                            cause: HaltCause::SurvivalLatency
                        }
                    );
                    assert!(!out.tempo_advantage_a);
                } else if coupling.tau_loop_a > state_a.params.ttr_eff {
                    assert_eq!(
                        out.regime_a,
                        Regime::Quarantine {
                            missing: MissingSlot::T5
                        }
                    );
                    assert!(!out.tempo_advantage_a);
                } else if out.chattering_a {
                    assert_eq!(
                        out.regime_a,
                        Regime::InwardAction {
                            breached: Constraint::VitalFloor
                        }
                    );
                    assert!(!out.tempo_advantage_a);
                } else if out.basin_b_breached {
                    assert_eq!(
                        out.regime_a,
                        Regime::Quarantine {
                            missing: MissingSlot::T7
                        }
                    );
                }
                if out.tempo_advantage_a {
                    assert!(!out.chattering_a);
                    assert!(!out.basin_b_breached);
                    assert!(coupling.tau_loop_a < state_a.params.tts);
                    assert!(coupling.tau_loop_a <= state_a.params.ttr_eff);
                    assert!(coupling.tau_loop_a < coupling.tau_loop_b);
                    assert!(matches!(
                        out.regime_a,
                        Regime::BufferedAction | Regime::ReversibleFractionalProbe { .. }
                    ));
                }
            }
            Err(Error::CapacityNonPositive | Error::ScaleOverflow) => {}
            Err(_) => panic!("unexpected coupling validation error"),
        }
    }
}
