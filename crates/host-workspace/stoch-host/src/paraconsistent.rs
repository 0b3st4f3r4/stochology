//! Host-layer operational paraconsistent wrappers (`4A + 4-R2`).
//!
//! Mirrors Lean 4 `acceptTxParaconsistent`, `acceptTxWithClaim`, `stepParaconsistent`,
//! and `stepWithClaim` (`MathParaconsistentBridge.lean` §4) outside `stoch-core` and
//! `stoch-math`, preserving `gate_c5` (`stoch-core` and `stoch-math` stay dependency-free
//! Pure-TCB crates) and `abi.toml` v1.

use stoch_core::{
    accept, step, Error, HaltCause, MissingSlot, Regime, State, Transcript, Verdict,
};
use stoch_math::paraconsistent::{FdeState, Filter1Claim};

/// Pre-decisional Filter I verdict returned by paraconsistent transaction acceptance.
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum ParaconsistentVerdict {
    /// Affirmative classical outcome (`FdeState::True` with sealable `Filter1Claim`).
    Classical(Result<Verdict, Error>),
    /// Refutation classical outcome (`FdeState::False` with explicit negative witness, distinct from affirmative `Classical`).
    ClassicalNegative(Result<Verdict, Error>),
    /// Epistemic gap quarantine (`FdeState::Neither`).
    QuarantineGap,
    /// Active inter-source glut quarantine (`FdeState::Both`).
    QuarantineGlut,
    /// Unsealable Filter I claim without glut/gap (`can_seal == false`, e.g., contested or missing negative witness).
    QuarantineContested,
}

/// Fuses two epistemic testimony poles via Belnap--Dunn information-order join (`<=_k`).
#[must_use]
pub const fn fuse_poles(det_pole: FdeState, stoch_pole: FdeState) -> FdeState {
    det_pole.info_join(stoch_pole)
}

/// Pre-decisional Filter I wrapper around [`stoch_core::accept`] separating `True` and `False`
/// into distinct [`ParaconsistentVerdict::Classical`] and [`ParaconsistentVerdict::ClassicalNegative`]
/// variants (`4A`).
#[must_use]
pub fn accept_tx_paraconsistent(
    tx: &Transcript,
    epistemic_state: FdeState,
) -> ParaconsistentVerdict {
    match epistemic_state {
        FdeState::Neither => ParaconsistentVerdict::QuarantineGap,
        FdeState::Both => ParaconsistentVerdict::QuarantineGlut,
        FdeState::True => ParaconsistentVerdict::Classical(accept(tx)),
        FdeState::False => ParaconsistentVerdict::ClassicalNegative(accept(tx)),
    }
}

/// Coupled Filter I transaction acceptance gating dispatch on [`Filter1Claim::can_seal`].
#[must_use]
pub fn accept_tx_with_claim(tx: &Transcript, claim: Filter1Claim) -> ParaconsistentVerdict {
    match claim.fde {
        FdeState::Both => ParaconsistentVerdict::QuarantineGlut,
        FdeState::Neither => ParaconsistentVerdict::QuarantineGap,
        FdeState::True | FdeState::False => {
            if claim.can_seal() {
                accept_tx_paraconsistent(tx, claim.fde)
            } else {
                ParaconsistentVerdict::QuarantineContested
            }
        }
    }
}

const T2_MISSING_SLOT: MissingSlot = match MissingSlot::new(2) {
    Some(slot) => slot,
    None => MissingSlot::T1,
};

/// Coupled Regime wrapper around [`stoch_core::step`] coupled with Belnap--Dunn [`FdeState`] (`4A + 4-R2`).
///
/// Survival latency, governance-channel integrity, mētis-firewall quarantine (`T3`),
/// clock-loss (`T5`), step floors (`InwardAction`), `T7` unverified-basin or
/// unbonded-commitment quarantine (`Quarantine { missing: MissingSlot::T7 }`), and binary
/// `LethalOmissionImpasse` preempt any epistemic gap or glut. Under `FdeState::False`,
/// post-guard Q3 action regimes (`BufferedAction`, `ReversibleFractionalProbe`,
/// `IrreversibleProbeRefused`, and `Err(ProbeUnderflow)`) fold safely to
/// `Ok(Regime::NoAction)`, while `Incomplete`, `reopen_sealed`, step floors, `T3`, `T5`,
/// `T7`, and `LethalOmissionImpasse` remain untouched ahead of Q3.
///
/// Beyond ordinary Q3 regimes and `NoAction`, the remaining `_ =>` wildcard arms under
/// `FdeState::Both`/`FdeState::Neither` (`Instrument::Incomplete(T4 | T6)`, `T1`↔`T2`,
/// `reopen_sealed` — coinciding on `T1` under `Both` without preserving reopen-cause
/// distinction and folded to `T2` under `Neither` — `IrreversibleProbeRefused`, and
/// `Err(_)`) fold to `ActionSet::InwardOnly` `Quarantine(T1 | T2)`.
pub fn step_paraconsistent(s: &State, epistemic_state: FdeState) -> Result<Regime, Error> {
    let base = step(s);
    match epistemic_state {
        FdeState::True => base,
        FdeState::False => match base {
            Ok(Regime::BufferedAction)
            | Ok(Regime::ReversibleFractionalProbe { .. })
            | Ok(Regime::AlgedonicHalt {
                cause: HaltCause::IrreversibleProbeRefused,
            })
            | Ok(Regime::NoAction)
            | Err(Error::ProbeUnderflow) => Ok(Regime::NoAction),
            other => other,
        },
        FdeState::Both => match base {
            Ok(Regime::AlgedonicHalt {
                cause:
                    HaltCause::SurvivalLatency
                    | HaltCause::SurvivalAndGovernance
                    | HaltCause::GovernanceChannel
                    | HaltCause::LethalOmissionImpasse,
            })
            | Ok(Regime::InwardAction { .. })
            | Ok(Regime::Quarantine {
                missing: MissingSlot::T3 | MissingSlot::T5 | MissingSlot::T7,
            }) => base,
            _ => Ok(Regime::Quarantine {
                missing: MissingSlot::T1,
            }),
        },
        FdeState::Neither => match base {
            Ok(Regime::AlgedonicHalt {
                cause:
                    HaltCause::SurvivalLatency
                    | HaltCause::SurvivalAndGovernance
                    | HaltCause::GovernanceChannel
                    | HaltCause::LethalOmissionImpasse,
            })
            | Ok(Regime::InwardAction { .. })
            | Ok(Regime::Quarantine {
                missing: MissingSlot::T3 | MissingSlot::T5 | MissingSlot::T7,
            }) => base,
            _ => Ok(Regime::Quarantine {
                missing: T2_MISSING_SLOT,
            }),
        },
    }
}

/// Coupled Regime wrapper enforcing [`Filter1Claim::can_seal`] before permitting classical actions.
pub fn step_with_claim(s: &State, claim: Filter1Claim) -> Result<Regime, Error> {
    match claim.fde {
        FdeState::Both => step_paraconsistent(s, FdeState::Both),
        FdeState::Neither => step_paraconsistent(s, FdeState::Neither),
        FdeState::True | FdeState::False => {
            if claim.can_seal() {
                step_paraconsistent(s, claim.fde)
            } else {
                step_paraconsistent(s, FdeState::Both)
            }
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use stoch_core::{
        Assessment, AxialReadings, AxisReading, Bounds, Budget, Capacity, Constraint,
        ContingencyTape, ControlTape, Declared, Guards, Instrument, Params, Sentence,
        SevenReadings, Thresholds, SCALE,
    };
    use stoch_math::paraconsistent::LocalConsistency;
    use stoch_math::CoddValue;

    fn sample_transcript() -> Transcript {
        let axes = AxialReadings::new(
            AxisReading::new(1, stoch_core::Score::Present(SCALE)),
            AxisReading::new(1, stoch_core::Score::Present(SCALE)),
            AxisReading::new(1, stoch_core::Score::Present(SCALE)),
        );
        let sentence = Sentence::new(
            ControlTape::Attested,
            ContingencyTape::new(0),
            Bounds::new(400, 800, 1000, 0),
            Capacity::new(200, 0, 1000),
            Budget::new(10, 10),
            axes,
            Declared::none(),
            Assessment::new(500_000, 100_000),
        );
        Transcript::seal(sentence).expect("valid transcript")
    }

    fn sealed_state(bounds: Bounds, cap: Capacity, guards: Guards, params: Params) -> State {
        State::seal(ControlTape::Attested, bounds, cap, guards, params).expect("valid state")
    }

    #[test]
    fn accept_tx_separates_true_false_and_enforces_claim_sealability() {
        assert_eq!(fuse_poles(FdeState::True, FdeState::False), FdeState::Both);

        let tx = sample_transcript();
        let aff = accept_tx_paraconsistent(&tx, FdeState::True);
        let neg = accept_tx_paraconsistent(&tx, FdeState::False);
        assert_eq!(aff, ParaconsistentVerdict::Classical(Ok(Verdict::Interior)));
        assert_eq!(
            neg,
            ParaconsistentVerdict::ClassicalNegative(Ok(Verdict::Interior))
        );
        assert_ne!(aff, neg);
        assert_eq!(
            accept_tx_paraconsistent(&tx, FdeState::Neither),
            ParaconsistentVerdict::QuarantineGap
        );
        assert_eq!(
            accept_tx_paraconsistent(&tx, FdeState::Both),
            ParaconsistentVerdict::QuarantineGlut
        );

        let unsealable_false = Filter1Claim::new(
            CoddValue::ApplicableUnknown,
            FdeState::False,
            LocalConsistency::Contested,
        );
        assert_eq!(
            accept_tx_with_claim(&tx, unsealable_false),
            ParaconsistentVerdict::QuarantineContested
        );

        let sealable_false = Filter1Claim::new(
            CoddValue::Known(-1),
            FdeState::False,
            LocalConsistency::Consistent,
        );
        assert_eq!(
            accept_tx_with_claim(&tx, sealable_false),
            ParaconsistentVerdict::ClassicalNegative(Ok(Verdict::Interior))
        );
    }

    #[test]
    fn step_paraconsistent_preserves_vital_preemption_and_guards_on_false_and_claims() {
        let guards = Guards::new(Instrument::Sealed(SevenReadings::new([500_000; 7])));
        let thresh = Thresholds::new(100_000, 50_000);
        let buffered_bounds = Bounds::new(400, 800, 1000, 0);
        let cap = Capacity::new(200, 0, 1000);

        // Surviving state -> BufferedAction on True, NoAction on False, Quarantine T1 on Both, Quarantine T2 on Neither
        let healthy_params = Params::new(200, 100, true, false, false, false, thresh);
        let healthy = sealed_state(buffered_bounds, cap, guards, healthy_params);
        assert_eq!(
            step_paraconsistent(&healthy, FdeState::True),
            Ok(Regime::BufferedAction)
        );
        assert_eq!(
            step_paraconsistent(&healthy, FdeState::False),
            Ok(Regime::NoAction)
        );
        assert_eq!(
            step_paraconsistent(&healthy, FdeState::Both),
            Ok(Regime::Quarantine {
                missing: MissingSlot::T1
            })
        );
        assert_eq!(
            step_paraconsistent(&healthy, FdeState::Neither),
            Ok(Regime::Quarantine {
                missing: T2_MISSING_SLOT
            })
        );

        // Vital ruin overrides Both glut
        let dying_params = Params::new(50, 100, true, false, false, false, thresh);
        let dying = sealed_state(buffered_bounds, cap, guards, dying_params);
        assert_eq!(
            step_paraconsistent(&dying, FdeState::Both),
            Ok(Regime::AlgedonicHalt {
                cause: HaltCause::SurvivalLatency
            })
        );

        // False must NEVER suppress LethalOmissionImpasse or VitalFloor or Quarantine T5
        let lethal_params = healthy_params.with_lethal_omission(true);
        let lethal = sealed_state(buffered_bounds, cap, guards, lethal_params);
        assert_eq!(
            step_paraconsistent(&lethal, FdeState::False),
            Ok(Regime::AlgedonicHalt {
                cause: HaltCause::LethalOmissionImpasse
            })
        );

        let floor_params = Params::new(200, 100, true, true, false, false, thresh);
        let floored = sealed_state(buffered_bounds, cap, guards, floor_params);
        assert_eq!(
            step_paraconsistent(&floored, FdeState::False),
            Ok(Regime::InwardAction {
                breached: Constraint::VitalFloor
            })
        );

        let unsealable_known_gap = Filter1Claim::new(
            CoddValue::Known(42),
            FdeState::True,
            LocalConsistency::Contested,
        );
        assert_eq!(
            step_with_claim(&healthy, unsealable_known_gap),
            Ok(Regime::Quarantine {
                missing: MissingSlot::T1
            })
        );

        // Both, Neither, and unsealable Filter1Claim must NEVER mask LethalOmissionImpasse,
        // VitalFloor / GovernanceFloor InwardAction, or Quarantine(T7).
        for ep in [FdeState::Both, FdeState::Neither] {
            assert_eq!(
                step_paraconsistent(&lethal, ep),
                Ok(Regime::AlgedonicHalt {
                    cause: HaltCause::LethalOmissionImpasse
                })
            );
            assert_eq!(
                step_paraconsistent(&floored, ep),
                Ok(Regime::InwardAction {
                    breached: Constraint::VitalFloor
                })
            );
        }
        assert_eq!(
            step_with_claim(&lethal, unsealable_known_gap),
            Ok(Regime::AlgedonicHalt {
                cause: HaltCause::LethalOmissionImpasse
            })
        );
        let gov_floor_params = Params::new(200, 100, true, false, true, false, thresh);
        let gov_floored = sealed_state(buffered_bounds, cap, guards, gov_floor_params);
        assert_eq!(
            step_paraconsistent(&gov_floored, FdeState::Both),
            Ok(Regime::InwardAction {
                breached: Constraint::GovernanceFloor
            })
        );
        assert_eq!(
            step_paraconsistent(&gov_floored, FdeState::Neither),
            Ok(Regime::InwardAction {
                breached: Constraint::GovernanceFloor
            })
        );
        let t7_params =
            Params::new(200, 100, true, false, false, false, thresh).with_basin_unverified(true);
        let t7_unverified = sealed_state(buffered_bounds, cap, guards, t7_params);
        assert_eq!(
            step_paraconsistent(&t7_unverified, FdeState::Both),
            Ok(Regime::Quarantine {
                missing: MissingSlot::T7
            })
        );
        assert_eq!(
            step_paraconsistent(&t7_unverified, FdeState::Neither),
            Ok(Regime::Quarantine {
                missing: MissingSlot::T7
            })
        );
        assert_eq!(
            step_with_claim(&t7_unverified, unsealable_known_gap),
            Ok(Regime::Quarantine {
                missing: MissingSlot::T7
            })
        );
        let t3_breach = sealed_state(
            buffered_bounds,
            cap,
            guards,
            healthy_params.with_metis_firewall_intact(false),
        );
        for ep in [FdeState::Both, FdeState::Neither, FdeState::False] {
            assert_eq!(
                step_paraconsistent(&t3_breach, ep),
                Ok(Regime::Quarantine {
                    missing: MissingSlot::T3
                })
            );
        }
        assert_eq!(
            step_with_claim(&t3_breach, unsealable_known_gap),
            Ok(Regime::Quarantine {
                missing: MissingSlot::T3
            })
        );
    }
}
