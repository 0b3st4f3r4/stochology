-- Note: this file intentionally omits a `module` header so `getEnv` elaborates with
-- full import visibility across all `StochologyMathlib.*` declarations (including private lemmas).
import Lean.Util.CollectAxioms
import Lean.CoreM
import StochologyMathlib

open Lean

def allowedAxioms : List Name :=
  [``propext, ``Classical.choice, ``Quot.sound]

#eval (do
  let env ← getEnv
  let mut thmCount : Nat := 0
  let mut defCount : Nat := 0
  for idx in [:env.allImportedModuleNames.size] do
    if env.allImportedModuleNames[idx]!.getRoot == `StochologyMathlib then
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

#print axioms StochologyMathlib.Calculus.schaeferEquilibria_roots
#print axioms StochologyMathlib.Calculus.contDiff_chamferedCube
#print axioms StochologyMathlib.Calculus.brake2_kkt_optimality
#print axioms StochologyMathlib.Calculus.basel_partial_sum_lt
#print axioms StochologyMathlib.Calculus.leontief_cube_lt_product_survival
#print axioms StochologyMathlib.Isotonic.corp_brier_decomposition
#print axioms StochologyMathlib.Isotonic.corp_brier_tie_pooling_witness
#print axioms StochologyMathlib.Isotonic.preorderProjection_maxmin_bounds
#print axioms StochologyMathlib.Spectral.anderson_morley_spectrum_bounds
#print axioms StochologyMathlib.Stochastic.finite_pinsker
#print axioms StochologyMathlib.Stochastic.expectedCRPS_strict_propriety
#print axioms StochologyMathlib.Stochastic.pareto_expected_crps_not_integrable
#print axioms StochologyMathlib.Stochastic.cvar_convex
#print axioms StochologyMathlib.Stochastic.cvarFin_eq_cvar
#print axioms StochologyMathlib.Stochastic.ebh_fdr_le
#print axioms StochologyMathlib.Stochastic.rfde_crdt_min_tracking_bound
#print axioms StochologyMathlib.Stochastic.kingman_gig1_bound
#print axioms StochologyMathlib.Stochastic.ville_test_martingale
#print axioms StochologyMathlib.StrategicAndCommons.perdomoMap_unique_fixedPoint
#print axioms StochologyMathlib.StrategicAndCommons.lundberg_ruin_bound
#print axioms StochologyMathlib.StrategicAndCommons.frechet_hoeffding_conjunctive
#print axioms StochologyMathlib.StrategicAndCommons.rhoCog_tenBits_bound
#print axioms StochologyMathlib.StrategicAndCommons.replicator_nonamplification_and_extinction
#print axioms StochologyMathlib.StrategicAndCommons.fold_local_stability_before_muCrit
#print axioms StochologyMathlib.WirtingerRCC.wirtinger_refined
#print axioms StochologyMathlib.WirtingerRCC.coupledLK_contractive_monotone_simpleGraph
#print axioms StochologyMathlib.Epistemology.leontiefMin_olc_map
#print axioms StochologyMathlib.Epistemology.leontiefMin_olc_order_invariant
#print axioms StochologyMathlib.Epistemology.leontiefMin_strict_pareto
#print axioms StochologyMathlib.Epistemology.leontiefMin_perm_invariant
#print axioms StochologyMathlib.Epistemology.leontiefMin_zero_barrier
#print axioms StochologyMathlib.Epistemology.weighted_sum_catastrophic_compensation
#print axioms StochologyMathlib.Epistemology.product_catastrophic_compensation
#print axioms StochologyMathlib.Epistemology.leontief_cube_lt_product_threshold_survival
#print axioms StochologyMathlib.Epistemology.leontief_order_strict_refinement
#print axioms StochologyMathlib.Epistemology.leontief_order_unique_of_noncompensatory_tie
#print axioms StochologyMathlib.Epistemology.codiagnostic_non_masking
#print axioms StochologyMathlib.Epistemology.fleck_passive_resistance_floor
#print axioms StochologyMathlib.Epistemology.fleck_harmony_of_illusions_nonidentifiability
#print axioms StochologyMathlib.Epistemology.fleck_absorbing_barrier_refutes_relativism
#print axioms StochologyMathlib.Epistemology.paraconsistent_journal_blocks_actuation
#print axioms StochologyMathlib.Epistemology.handbook_overwrite_erases_dissent
#print axioms StochologyMathlib.Epistemology.preseal_observational_equivalence_pri
#print axioms StochologyMathlib.Epistemology.esoteric_audit_power_le_alpha
#print axioms StochologyMathlib.Epistemology.preseal_paired_laws_witness
#print axioms StochologyMathlib.Epistemology.intercollective_witness_breaks_equivalence
#print axioms StochologyMathlib.Epistemology.reopenBond_strictMono
#print axioms StochologyMathlib.Epistemology.reopenBond_unbounded
#print axioms StochologyMathlib.Epistemology.valves_strictly_noncommuting
#print axioms StochologyMathlib.Epistemology.canonical_circuit_quarantines_gap
#print axioms StochologyMathlib.Epistemology.canonical_circuit_halts_uncertified_clocks
#print axioms StochologyMathlib.Epistemology.canonical_circuit_halts_nonpositive_clocks
#print axioms StochologyMathlib.Epistemology.canonical_circuit_halts_in_uncertainty_band
#print axioms StochologyMathlib.Epistemology.lakatos_uniform_deflation_ville
#print axioms StochologyMathlib.Epistemology.posthoc_harmonic_gt_one
#print axioms StochologyMathlib.Epistemology.posthoc_harmonic_unbounded
#print axioms StochologyMathlib.Epistemology.dual_clock_lakatos_ruin
#print axioms StochologyMathlib.Epistemology.timely_intervention_before_ruin
#print axioms StochologyMathlib.Epistemology.sufficient_cumulative_review_precedes_ruin
#print axioms StochologyMathlib.Epistemology.agnotology_delay_dominance_iff
#print axioms StochologyMathlib.Epistemology.agnotology_zero_enforcement_collapse
#print axioms StochologyMathlib.Epistemology.agnotology_impatience_sharpens_doubt
#print axioms StochologyMathlib.Epistemology.split_ledger_standpoint_wedge
#print axioms StochologyMathlib.Epistemology.testimonial_discount_attenuation
#print axioms StochologyMathlib.Epistemology.testimonial_discount_latency_blowup
#print axioms StochologyMathlib.Epistemology.delayWedge_pos_iff
#print axioms StochologyMathlib.Epistemology.denkzwang_agnotology_disjoint
#print axioms StochologyMathlib.Epistemology.denkzwang_agnotology_exhaustive
#print axioms StochologyMathlib.Epistemology.denkzwang_failclosed_total_partition
#print axioms StochologyMathlib.Epistemology.capture_of_qualitative_flip
#print axioms StochologyMathlib.Epistemology.capture_of_excess_tolerance
#print axioms StochologyMathlib.Epistemology.capture_of_uncertified_domain
#print axioms StochologyMathlib.Epistemology.denkzwang_inhabited
#print axioms StochologyMathlib.Epistemology.agnotology_inhabited
