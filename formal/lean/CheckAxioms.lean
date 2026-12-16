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
