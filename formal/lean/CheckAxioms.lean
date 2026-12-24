import Lean.Util.CollectAxioms
import Lean.CoreM
import Stochology
import StochologyInvariants

open Lean

def allowedAxioms : List Name :=
  [``propext, ``Classical.choice, ``Quot.sound]

#eval (do
  let env ← getEnv
  let mut thmCount : Nat := 0
  let mut defCount : Nat := 0
  for idx in [:env.allImportedModuleNames.size] do
    let r := env.allImportedModuleNames[idx]!.getRoot
    if r == `Stochology || r == `StochologyInvariants then
      if h : idx < env.header.moduleData.size then
        for name in env.header.moduleData[idx].constNames do
          if env.getModuleIdxFor? name == some idx then
            if let some cinfo := env.constants.find? name then
              match cinfo with
              | .axiomInfo _ =>
                throwError "Forbidden axiom declaration in audited module: {name}"
              | .opaqueInfo _ =>
                throwError "Forbidden opaque declaration in audited module: {name}"
              | .thmInfo _ =>
                thmCount := thmCount + 1
                let axioms ← collectAxioms name
                for ax in axioms do
                  if !(allowedAxioms.contains ax) then
                    throwError "Forbidden axiom {ax} used in theorem {name}"
              | .defnInfo _ =>
                defCount := defCount + 1
                let axioms ← collectAxioms name
                for ax in axioms do
                  if !(allowedAxioms.contains ax) then
                    throwError "Forbidden axiom {ax} used in def {name}"
              | _ => pure ()
  IO.println s!"Audited {thmCount} theorems and {defCount} defs: zero sorryAx, zero custom axioms."
  : CoreM Unit)

#print axioms Stochology.AnnotatedEvidence.overdetermined_projects_both_cannot_seal
#print axioms Stochology.AnnotatedEvidence.underdetermined_projects_neither_cannot_seal
#print axioms Stochology.AnnotatedEvidence.total_evidence_below_threshold_projects_neither
#print axioms Stochology.AnnotatedEvidence.zero_certainty_at_zero_threshold_projects_neither
#print axioms Stochology.unsealable_claim_triggers_reopen_quarantine
#print axioms Stochology.reopen_release_requires_canSeal
#print axioms Stochology.unsealable_claim_reopen_accept_unparsable
#print axioms Stochology.overdetermined_evidence_triggers_reopen
#print axioms Stochology.non_explosion_without_circ
#print axioms Stochology.gentle_explosion_with_circ
#print axioms Stochology.mbc_local_classicality_under_circ
#print axioms Stochology.glut_and_gap_block_interior_approval
#print axioms Stochology.vital_preemption_overrides_glut
#print axioms Stochology.glut_quarantines_ordinary_action
#print axioms Stochology.closedStochastic_linear
#print axioms Stochology.leontief_iff_box
#print axioms Stochology.compensatory_mean_hides_collapse
#print axioms Stochology.uncalibrated_charts_flip_bottleneck
#print axioms Stochology.mnar_archive_hides_true_loss
#print axioms Stochology.Filter1Claim.mergeClaim_no_seal_from_unsealable
#print axioms Stochology.Filter1Claim.notAskable_plus_glut_preserves_notAskable_and_glut
#print axioms Stochology.AnnotatedEvidence.subthreshold_overdetermined_cannot_seal
#print axioms Stochology.AnnotatedEvidence.pure_gap_projects_neither_consistent
#print axioms Stochology.AnnotatedEvidence.saturated_tie_projects_neither_contested
#print axioms Stochology.AnnotatedEvidence.false_without_negative_payload_cannot_seal
#print axioms Stochology.false_produces_classicalNegative_not_affirmative
#print axioms Stochology.unsealable_claim_blocks_classical_accept
#print axioms Stochology.false_returns_noAction_after_safety_guards
#print axioms Stochology.stepWithClaim_unsealable_blocks_ordinary_action
#print axioms Stochology.dualAxis_preserves_seven_sites
#print axioms Stochology.dualAxis_bijective_initiative
#print axioms Stochology.dualAxis_bijective_guard
#print axioms Stochology.dualAxis_no_eighth_site
#print axioms Stochology.dual_initiative_preserves_non_commutation_119
#print axioms Stochology.dual_initiative_never_bypasses_collapse
#print axioms Stochology.metis_advantage_iff_eta_lt_threshold
#print axioms Stochology.metis_blowback_iff_eta_gt_threshold
#print axioms Stochology.strict_firewall_eta_zero_maximizes_gain
#print axioms Stochology.strict_firewall_beats_baseline
#print axioms Stochology.metis_echo_tightens_threshold
#print axioms Stochology.metis_echo_advantage_iff
#print axioms Stochology.nonzero_rhoRY_strictly_degrades_archive
#print axioms Stochology.vault_repeated_opening_always_deviates
#print axioms Stochology.vault_tampered_always_deviates
#print axioms Stochology.vault_intact_first_opening_separates_telos_from_skopos
#print axioms Stochology.faster_tempo_raises_rival_discrepancy
#print axioms Stochology.empty_kairos_window_when_floor_exceeds_rival
#print axioms Stochology.vital_floor_preempts_tempo_advantage
#print axioms Stochology.endurance_ratio_iff
#print axioms Stochology.melian_preemption_despite_endurance_advantage
#print axioms Stochology.bilateral_tempo_fails_on_basin_breach
#print axioms Stochology.bilateral_tempo_fails_on_vital_breach
#print axioms Stochology.third_perimeter_spillover_blindness_witness
#print axioms Stochology.empty_kairos_window_when_loop_exceeds_tts
#print axioms Stochology.ttrEff_ge_loop_of_kingman_wait
#print axioms Stochology.ch26_victory_vs_basin_separation
#print axioms Stochology.non_compensatory_leontief_iff
#print axioms Stochology.accept_sentence
#print axioms Stochology.stage_non_commutation_119
#print axioms Stochology.absorbed_never_binds_vital
#print axioms Stochology.Grammar.parse_iff_render
#print axioms Stochology.Grammar.unique_derivation
#print axioms Stochology.Params.satisfiesDRev_iff
#print axioms Stochology.step_initiative_invariance
#print axioms Stochology.step_sealed_error_only_underflow
#print axioms Stochology.step_tier7_metis_firewall_breached
#print axioms Stochology.step_tier7_commitment_unbonded
#print axioms Stochology.step_refines_basinGuard_route
#print axioms Stochology.abi_v3_guard_and_drev_witnesses
#print axioms Stochology.route_total
#print axioms Stochology.meta_vandermonde_35_structural
#print axioms Stochology.g1_no_cycles
#print axioms Stochology.coneFunctor_mono
#print axioms Stochology.LeontiefEpochState.joinIfAuthorized_blocks_unauthenticated_advance
#print axioms Stochology.LeontiefEpochState.joinIfAuthorized_preserves_floors_in_unit_range
#print axioms Stochology.StoreCarryQueue.mkWithReserve_valid
#print axioms Stochology.StoreCarryQueue.enqueuePriority_valid
#print axioms Stochology.StoreCarryQueue.enqueuePriority_sentinel_never_starved_by_discretionary
#print axioms Stochology.StoreCarryQueue.popReadyPriority_prioritizes_sentinel
#print axioms Stochology.StoreCarryQueue.purgeExpired_noop_of_all_ge
#print axioms Stochology.RehabState.joinWithPolicy_split_votes_quarantine_witness
#print axioms Stochology.RehabState.duplicate_voter_cannot_spoof_quorum
#print axioms Stochology.RehabState.applyQuorum_zero_qFraud_noop
#print axioms Stochology.RehabState.countFraudVotes_cons_dup
#print axioms Stochology.RehabState.countRehabVotes_cons_dup
#print axioms Stochology.EquivocationCertificate.verify_rejects_noncanonical_order
#print axioms Stochology.DegreeLieProof.verifyActive_conservative_min_order_witness
#print axioms Stochology.reconcileAudited_outcome_eq_reconcile
#print axioms Stochology.reconcileQuorum_rejects_below_2f_plus_1
#print axioms Stochology.reconcileAudited_no_silent_drop
#print axioms Stochology.epistemic_rust_vectors_conformance
#print axioms Stochology.MathVital.recoveryTime_sound
#print axioms Stochology.MathVital.recoveryTime_minimal
#print axioms Stochology.MathVital.recoveryTime_none_spec
#print axioms Stochology.MathVital.recoveryTime_total
#print axioms Stochology.MathVital.recoveryTime_total_at_crossing
#print axioms Stochology.MathVital.recoveryTime_overflow_parity_witnesses
#print axioms Stochology.MathVital.thm3MaxDelay_nonneg
#print axioms Stochology.brake4_step_thresholds_invariant
#print axioms Stochology.level1Cue_pack_roundtrip
#print axioms Stochology.level1Cue_lsb_wire_witness
#print axioms Stochology.paraconsistent_preserves_lethal_inward_t7
#print axioms Stochology.stepWithClaim_preserves_lethal_inward_t7
#print axioms Stochology.paraconsistent_preserves_t3_firewall
#print axioms Stochology.stepWithClaim_preserves_t3_firewall
#print axioms Stochology.kingmanGig1WaitBoundRat_nonneg
#print axioms Stochology.kingmanHeavyTraffic_le_gig1_sojourn
#print axioms Stochology.kingmanHeavyTraffic_underestimates_gig1_witness
#print axioms Stochology.ttrEff_ge_loop_of_kingman_gig1_wait
#print axioms Stochology.brake3_cd1_equality_halts
#print axioms Stochology.brake3_no_fastpath_outside_window
#print axioms Stochology.brake3_normal_requires_strict_ttrOrd
#print axioms Stochology.brake3_sunset_prevents_lock_in
#print axioms Stochology.brake3_hysteresis_prevents_chatter
