import Stochology.Step
import Stochology.Diagnose
import Stochology.MathParaconsistentCore
import Stochology.MathEpistemicDeff
import Stochology.MathEpistemicMoulton

namespace Stochology

/-- Operations gated by Stevens measurement scale. -/
inductive ScaleOp | mean | did | medianOdd | rankCorr deriving DecidableEq

def ScaleKind.allowsOp : ScaleKind → ScaleOp → Bool
  | .nominal, _ => false
  | .ordinal, .medianOdd | .ordinal, .rankCorr => true
  | .ordinal, .mean | .ordinal, .did => false
  | .intervalScale, _ | .ratio, _ => true

/-- Guarded metric descriptor enforcing linear scale and forbidding non-linear composites under DiD. -/
structure LinearMetricKey where
  scale : ScaleKind
  isNonlinearComposite : Bool
  hLin : scale.allowsOp .did = true ∧ isNonlinearComposite = false
  deriving DecidableEq

theorem ordinal_did_forbids_mean (s : ScaleKind) (h : s = .nominal ∨ s = .ordinal) :
    s.allowsOp .did = false ∧ s.permitsArithmeticMean = false := by
  rcases h with rfl | rfl <;> decide

/-- Constructive counterexample: strictly monotone relabeling flips DiD sign on ordinal data. -/
theorem ordinal_did_not_scale_invariant :
    ∃ (f : Int → Int) (preT postT preC postC : Int),
      (∀ x y, x < y → f x < f y) ∧
      ((postT - preT) - (postC - preC) > 0) ∧
      ((f postT - f preT) - (f postC - f preC) < 0) := by
  let f : Int → Int := fun x => if x ≤ 0 then x else 100 + (x - 1)
  refine ⟨f, 1, 4, 0, 2, ?_, by omega, ?_⟩
  · intro x y hxy
    dsimp [f]
    split <;> split <;> omega
  · dsimp [f]
    omega

/-- Sound Filter-I claim merge delegating to `Filter1Claim.mergeClaim`: preserves `known x` when
merged with an uncontested gap `(applicableUnknown, neither, consistent)`, while blocking sealability
whenever the secondary claim carries a glut (`both`) or contestation. -/
def mergeKnownWithGap (primary secondary : Filter1Claim) : Filter1Claim :=
  Filter1Claim.mergeClaim primary secondary

theorem known_plus_gap_preserves_known (x : Int) (f1 : FdeState) (hf1 : f1 ≠ .both)
    (c1 c2 : LocalConsistency) :
    (mergeKnownWithGap ⟨.known x, f1, c1⟩ ⟨.applicableUnknown, .neither, c2⟩).value = .known x := by
  have hne : (⟨.known x, f1, c1⟩ : Filter1Claim) ≠ ⟨.applicableUnknown, .neither, c2⟩ := by
    intro h; cases h
  cases f1 <;> cases c1 <;> cases c2 <;>
    simp_all [mergeKnownWithGap, Filter1Claim.mergeClaim, beq_false_of_ne hne,
      Filter1Claim.canonicalize, Filter1Claim.mergeCanonical, Filter1Claim.mergeCanonicalCore,
      Filter1Claim.valJoin?, Filter1Claim.mergeCons, FdeState.infoJoin]

theorem known_plus_gap_preserves_sealability (x : Int) :
    (mergeKnownWithGap ⟨.known x, .true, .consistent⟩ ⟨.applicableUnknown, .neither, .consistent⟩).canSeal = true := by
  rw [mergeKnownWithGap, Filter1Claim.known_plus_gap_preserves_known_canonical]
  simp [Filter1Claim.canSeal, CoddValue.isKnown, FdeState.isGap, FdeState.isGlut]

theorem known_plus_glut_blocks_sealability (x : Int) (c2 : LocalConsistency) :
    (mergeKnownWithGap ⟨.known x, .true, .consistent⟩ ⟨.applicableUnknown, .both, c2⟩).canSeal = false := by
  have hne : (⟨.known x, .true, .consistent⟩ : Filter1Claim) ≠ ⟨.applicableUnknown, .both, c2⟩ := by
    intro h; cases h
  cases c2 <;>
    simp [mergeKnownWithGap, Filter1Claim.mergeClaim, beq_false_of_ne hne,
      Filter1Claim.canonicalize, Filter1Claim.mergeCanonical, Filter1Claim.mergeCanonicalCore,
      FdeState.infoJoin, Filter1Claim.canSeal, CoddValue.isKnown, FdeState.isGap, FdeState.isGlut]

theorem iMark_never_collapses_to_unknown {c : CoddValue} (h : c = .inapplicable ∨ c = .notAskable) :
    c ≠ .applicableUnknown ∧ c ≠ .known 0 := by
  rcases h with rfl | rfl <;> decide

/-- Additive DEFF combiner allowing positive `deffCluster ∈ (0, UNIT)` under negative-ICC PSD bounds. -/
def combineDeffAdditiveSigned (deffCluster deffKish : Int) : Except MathError Int :=
  if deffCluster ≤ 0 || deffKish < UNIT then
    .error (.invalidDomain "invalid component design effect")
  else
    let total := deffCluster + deffKish - UNIT
    if total ≤ 0 then .error (.invalidDomain "combined design effect must stay positive")
    else narrow64 total

theorem combineDeffAdditiveSigned_agrees_ge_unit (deffCluster deffKish : Int)
    (hc : UNIT ≤ deffCluster) (hk : UNIT ≤ deffKish) :
    combineDeffAdditiveSigned deffCluster deffKish = combineDeffAdditive deffCluster deffKish := by
  have hu : 0 < UNIT := by decide
  have hcnot : ¬(deffCluster ≤ 0) := by omega
  have hknot : ¬(deffKish < UNIT) := by omega
  have hcnot2 : ¬(deffCluster < UNIT) := by omega
  have htot : ¬(deffCluster + deffKish - UNIT ≤ 0) := by omega
  simp [combineDeffAdditiveSigned, combineDeffAdditive, hcnot, hknot, hcnot2, htot]

theorem combineDeffAdditiveSigned_pos {deffCluster deffKish total : Int}
    (h : combineDeffAdditiveSigned deffCluster deffKish = .ok total) :
    0 < deffCluster ∧ UNIT ≤ deffKish ∧ 0 < total ∧ total = deffCluster + deffKish - UNIT := by
  unfold combineDeffAdditiveSigned at h
  split at h
  · contradiction
  · rename_i hdom
    simp only [Bool.or_eq_true, decide_eq_true_eq] at hdom
    dsimp only at h
    split at h
    · contradiction
    · rename_i hpos
      obtain ⟨ht, _⟩ := narrow64_eq h
      omega

theorem combineDeffAdditiveSigned_neg_icc_psd_ok {deffCluster deffKish : Int}
    (hcPos : 0 < deffCluster) (_hcSub : deffCluster < UNIT)
    (hk : UNIT ≤ deffKish) (h64 : inI64 (deffCluster + deffKish - UNIT) = true) :
    combineDeffAdditiveSigned deffCluster deffKish = .ok (deffCluster + deffKish - UNIT) := by
  have hcnot : ¬(deffCluster ≤ 0) := by omega
  have hknot : ¬(deffKish < UNIT) := by omega
  have htot : ¬(deffCluster + deffKish - UNIT ≤ 0) := by omega
  have hdom : (deffCluster ≤ 0 || deffKish < UNIT) = false := by simp [hcnot, hknot]
  simp only [combineDeffAdditiveSigned, hdom, Bool.false_eq_true, ↓reduceIte, htot]
  simp [narrow64, h64]

theorem combineDeffAdditiveSigned_moulton_psd_ok {n S mMax rho excess deffKish : Int}
    (hn : 0 < n) (hm : 1 ≤ mMax) (hS0 : 0 ≤ S) (hS : S ≤ n * (mMax - 1))
    (hpsd : 0 < UNIT + (mMax - 1) * rho)
    (hex : divCeilPosDen (S * rho) n = .ok excess)
    (hk : UNIT ≤ deffKish) (h64 : inI64 ((UNIT + excess) + deffKish - UNIT) = true) :
    combineDeffAdditiveSigned (UNIT + excess) deffKish = .ok ((UNIT + excess) + deffKish - UNIT) := by
  have hmout := moulton_psd_implies_pos_deff hn hm hS0 hS hpsd hex
  have hcPos : 0 < UNIT + excess := hmout.1
  have hnot1 : ¬(UNIT + excess ≤ 0) := by omega
  have hnot2 : ¬(deffKish < UNIT) := by omega
  have htot : ¬((UNIT + excess) + deffKish - UNIT ≤ 0) := by omega
  simp [combineDeffAdditiveSigned, hnot1, hnot2, htot, narrow64, h64]

/-- Typed live per-step control output (nominal wrapper isolating `Step` from `Diagnose`). -/
structure StepOutput where
  regime : Regime
  deriving DecidableEq

/-- Typed retrospective diagnostic verdict (`D_diag`, strictly ex-post under Brake 4). -/
structure DiagnoseReport where
  diagnosis : Diagnosis
  deriving DecidableEq

/-- Canonical live step wrapper returning `StepOutput` without consulting any trajectory fold. -/
def runStepOnly (s : State) : Except CoreError StepOutput :=
  (step s).map StepOutput.mk

/-- Canonical ex-post diagnostic wrapper returning `DiagnoseReport`. -/
def foldDiagnoseOnly (steps : List StepReading) : DiagnoseReport :=
  ⟨diagnose steps⟩

/-- Reflexive Brake 4 closure pairing live `StepOutput` with non-interfering `DiagnoseReport`. -/
structure Brake4Closure where
  stepOut : Except CoreError StepOutput
  diagReport : DiagnoseReport

def Brake4Closure.evaluate (s : State) (steps : List StepReading) : Brake4Closure :=
  ⟨runStepOnly s, foldDiagnoseOnly steps⟩

theorem brake4_step_thresholds_invariant (s : State) (t₁ t₂ : Thresholds)
    (steps : List StepReading) :
    (Brake4Closure.evaluate { s with params := { s.params with thresholds := t₁ } } steps).stepOut =
      (Brake4Closure.evaluate { s with params := { s.params with thresholds := t₂ } } steps).stepOut := by
  simp only [Brake4Closure.evaluate, runStepOnly]
  rw [step_threshold_invariance]

theorem brake4_step_diag_non_interference (s : State) (steps₁ steps₂ : List StepReading) :
    (Brake4Closure.evaluate s steps₁).stepOut = (Brake4Closure.evaluate s steps₂).stepOut := rfl

theorem brake4_diagnose_thetaBasin_non_interference (s : State) (steps : List StepReading)
    (f : StepReading → Option Int) :
    let steps' := steps.map (fun r => { r with thetaBasin := f r })
    (Brake4Closure.evaluate s steps').stepOut = (Brake4Closure.evaluate s steps).stepOut ∧
    (Brake4Closure.evaluate s steps').diagReport.diagnosis.bindingAxis =
      (Brake4Closure.evaluate s steps).diagReport.diagnosis.bindingAxis ∧
    (Brake4Closure.evaluate s steps').diagReport.diagnosis.absorbed =
      (Brake4Closure.evaluate s steps).diagReport.diagnosis.absorbed ∧
    (Brake4Closure.evaluate s steps').diagReport.diagnosis.sEpi =
      (Brake4Closure.evaluate s steps).diagReport.diagnosis.sEpi ∧
    (Brake4Closure.evaluate s steps').diagReport.diagnosis.sVital =
      (Brake4Closure.evaluate s steps).diagReport.diagnosis.sVital ∧
    (Brake4Closure.evaluate s steps').diagReport.diagnosis.sGov =
      (Brake4Closure.evaluate s steps).diagReport.diagnosis.sGov := by
  have h := theta_basin_non_interference steps f
  exact ⟨rfl, h.1, h.2.1, h.2.2.2.2.1, h.2.2.2.2.2.1, h.2.2.2.2.2.2.1⟩

end Stochology
