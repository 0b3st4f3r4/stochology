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
