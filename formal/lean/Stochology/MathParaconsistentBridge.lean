import Stochology.MathParaconsistentCore
import Stochology.MathParaconsistentLpa
import Stochology.MathEpistemicTypes
import Stochology.StepTypes
import Stochology.Step
import Stochology.Accept
import Stochology.PartsVI_VII

namespace Stochology

/-! ## 1. LPA2v → FDE / Filter1Claim Projection (`paraconsistent.rs`) -/

/-- Fine-grained `LPA2v` projection outcome sitting above `FdeState` without altering Belnap--Dunn `FOUR`. -/
inductive Lpa2vProjection
  | true
  | false
  | both
  | subThresholdOverdetermined
  | saturatedTie
  | bilateralUnderdetermined
  | pureGap
  deriving DecidableEq, Repr

/-- Conservative forgetful map from `Lpa2vProjection` into `(FdeState, LocalConsistency)`. -/
def Lpa2vProjection.toFdePair : Lpa2vProjection → FdeState × LocalConsistency
  | .true => (.true, .consistent)
  | .false => (.false, .consistent)
  | .both | .subThresholdOverdetermined => (.both, .contested)
  | .saturatedTie | .bilateralUnderdetermined => (.neither, .contested)
  | .pureGap => (.neither, .consistent)

namespace AnnotatedEvidence

/-- Classifies `LPA2v` coordinates under thresholds in `[0, scale]`, enforcing
`G_ct ≥ contradictionThreshold ∧ G_ct > 0` for `.both` and isolating sub-threshold gluts
(`0 < G_ct < contradictionThreshold`, intentionally fail-closed relative to a piecewise
boundary in Ch. 21 §3 so unzeroed contradiction never clears as classical `.true`/`.false`),
saturated ties, bilateral underdetermination, and pure gaps. -/
def projectLpa2v (e : AnnotatedEvidence) (certaintyThreshold contradictionThreshold : Int) :
    Except MathError Lpa2vProjection :=
  if certaintyThreshold < 0 || certaintyThreshold > scale ||
     contradictionThreshold < 0 || contradictionThreshold > scale then
    .error (.invalidDomain "LPA2v projection thresholds must lie in [0, UNIT]")
  else if e.contradictionDegree ≥ contradictionThreshold && e.contradictionDegree > 0 then
    .ok .both
  else if e.contradictionDegree > 0 then
    .ok .subThresholdOverdetermined
  else if e.certaintyDegree ≥ certaintyThreshold && e.certaintyDegree > 0 then
    .ok .true
  else if e.certaintyDegree ≤ -certaintyThreshold && e.certaintyDegree < 0 then
    .ok .false
  else if e.certaintyDegree == 0 && e.contradictionDegree == 0 then
    .ok .saturatedTie
  else if e.mu > 0 && e.lambda > 0 then
    .ok .bilateralUnderdetermined
  else
    .ok .pureGap

/-- Projects `LPA2v` coordinates onto `(FdeState, LocalConsistency)` via `projectLpa2v`. -/
def projectFde (e : AnnotatedEvidence) (certaintyThreshold contradictionThreshold : Int) :
    Except MathError (FdeState × LocalConsistency) :=
  match e.projectLpa2v certaintyThreshold contradictionThreshold with
  | .error err => .error err
  | .ok proj => .ok proj.toFdePair

/-- Projects `LPA2v` coordinates into a pre-decisional `Filter1Claim` with explicit polarity:
`.true` seals `.known affirmativeValue`, `.false` seals `.known neg` only when `negativeValue = some neg`,
and all overdetermined, tied, or gap outcomes stay unsealable. -/
def toFilter1ClaimPolarized (e : AnnotatedEvidence) (affirmativeValue : Int)
    (negativeValue : Option Int) (certaintyThreshold contradictionThreshold : Int) :
    Except MathError Filter1Claim :=
  match e.projectLpa2v certaintyThreshold contradictionThreshold with
  | .error err => .error err
  | .ok proj =>
    let claim : Filter1Claim := match proj with
      | .true => ⟨.known affirmativeValue, .true, .consistent⟩
      | .false => match negativeValue with
        | some neg => ⟨.known neg, .false, .consistent⟩
        | none => ⟨.applicableUnknown, .false, .contested⟩
      | .both | .subThresholdOverdetermined => ⟨.applicableUnknown, .both, .contested⟩
      | .saturatedTie | .bilateralUnderdetermined => ⟨.applicableUnknown, .neither, .contested⟩
      | .pureGap => ⟨.applicableUnknown, .neither, .consistent⟩
    .ok claim

/-- Projects `LPA2v` coordinates into a pre-decisional `Filter1Claim` without an explicit negative payload. -/
def toFilter1Claim (e : AnnotatedEvidence) (affirmativeValue certaintyThreshold contradictionThreshold : Int) :
    Except MathError Filter1Claim :=
  e.toFilter1ClaimPolarized affirmativeValue none certaintyThreshold contradictionThreshold

theorem projectFde_invalid_domain (e : AnnotatedEvidence)
    (certaintyThreshold contradictionThreshold : Int)
    (hInv : certaintyThreshold < 0 ∨ certaintyThreshold > scale ∨
            contradictionThreshold < 0 ∨ contradictionThreshold > scale) :
    e.projectFde certaintyThreshold contradictionThreshold =
      .error (.invalidDomain "LPA2v projection thresholds must lie in [0, UNIT]") := by
  unfold projectFde projectLpa2v
  have hcond :
      (certaintyThreshold < 0 || certaintyThreshold > scale ||
       contradictionThreshold < 0 || contradictionThreshold > scale) = true := by
    rcases hInv with h | h | h | h <;> simp [h]
  simp [hcond]

private theorem threshold_cond_false {cThresh ctThresh : Int}
    (hDom : 0 ≤ cThresh ∧ cThresh ≤ scale ∧ 0 ≤ ctThresh ∧ ctThresh ≤ scale) :
    (cThresh < 0 || cThresh > scale || ctThresh < 0 || ctThresh > scale) = false := by
  rcases hDom with ⟨h1, h2, h3, h4⟩
  simp [show ¬(cThresh < 0) by omega, show ¬(cThresh > scale) by omega,
        show ¬(ctThresh < 0) by omega, show ¬(ctThresh > scale) by omega]

/-- Overdetermination (`G_ct ≥ contradictionThreshold ∧ G_ct > 0`) projects to `.both` and blocks sealing. -/
theorem overdetermined_projects_both_cannot_seal
    (e : AnnotatedEvidence) (knownValue certaintyThreshold contradictionThreshold : Int)
    (hDom : 0 ≤ certaintyThreshold ∧ certaintyThreshold ≤ scale ∧
            0 ≤ contradictionThreshold ∧ contradictionThreshold ≤ scale)
    (hOver : e.contradictionDegree ≥ contradictionThreshold ∧ e.contradictionDegree > 0) :
    e.projectLpa2v certaintyThreshold contradictionThreshold = .ok .both ∧
    e.projectFde certaintyThreshold contradictionThreshold = .ok (.both, .contested) ∧
    e.toFilter1Claim knownValue certaintyThreshold contradictionThreshold =
      .ok ⟨.applicableUnknown, .both, .contested⟩ ∧
    ∀ c, e.toFilter1Claim knownValue certaintyThreshold contradictionThreshold = .ok c →
      c.canSeal = false := by
  have hcond := threshold_cond_false hDom
  have hproj : e.projectLpa2v certaintyThreshold contradictionThreshold = .ok .both := by
    unfold projectLpa2v
    simp [hcond, hOver.1, hOver.2]
  have hp : e.projectFde certaintyThreshold contradictionThreshold = .ok (.both, .contested) := by
    simp [projectFde, hproj, Lpa2vProjection.toFdePair]
  have hc : e.toFilter1Claim knownValue certaintyThreshold contradictionThreshold =
      .ok ⟨.applicableUnknown, .both, .contested⟩ := by
    simp [toFilter1Claim, toFilter1ClaimPolarized, hproj]
  refine ⟨hproj, hp, hc, ?_⟩
  intro c hEq
  rw [hc] at hEq
  cases hEq
  decide

/-- Sub-threshold overdetermination (`0 < G_ct < contradictionThreshold`) never drops into `neither` and never seals. -/
theorem subthreshold_overdetermined_cannot_seal
    (e : AnnotatedEvidence) (affirmativeValue : Int) (negativeValue : Option Int)
    (certaintyThreshold contradictionThreshold : Int)
    (hDom : 0 ≤ certaintyThreshold ∧ certaintyThreshold ≤ scale ∧
            0 ≤ contradictionThreshold ∧ contradictionThreshold ≤ scale)
    (hSub : 0 < e.contradictionDegree ∧ e.contradictionDegree < contradictionThreshold) :
    e.projectLpa2v certaintyThreshold contradictionThreshold = .ok .subThresholdOverdetermined ∧
    e.projectFde certaintyThreshold contradictionThreshold = .ok (.both, .contested) ∧
    e.toFilter1ClaimPolarized affirmativeValue negativeValue certaintyThreshold contradictionThreshold =
      .ok ⟨.applicableUnknown, .both, .contested⟩ ∧
    ∀ c, e.toFilter1ClaimPolarized affirmativeValue negativeValue certaintyThreshold contradictionThreshold = .ok c →
      c.canSeal = false := by
  have hcond := threshold_cond_false hDom
  have hNotGe : ¬(e.contradictionDegree ≥ contradictionThreshold) := by omega
  have hproj : e.projectLpa2v certaintyThreshold contradictionThreshold = .ok .subThresholdOverdetermined := by
    unfold projectLpa2v
    simp [hcond, hNotGe, hSub.1]
  have hp : e.projectFde certaintyThreshold contradictionThreshold = .ok (.both, .contested) := by
    simp [projectFde, hproj, Lpa2vProjection.toFdePair]
  have hc : e.toFilter1ClaimPolarized affirmativeValue negativeValue certaintyThreshold contradictionThreshold =
      .ok ⟨.applicableUnknown, .both, .contested⟩ := by
    simp [toFilter1ClaimPolarized, hproj]
  refine ⟨hproj, hp, hc, ?_⟩
  intro c hEq
  rw [hc] at hEq
  cases hEq
  decide

/-- Any strictly positive contradiction (`G_ct > 0`) maps to `(.both, .contested)` and blocks sealing. -/
theorem any_overdetermined_cannot_seal
    (e : AnnotatedEvidence) (affirmativeValue : Int) (negativeValue : Option Int)
    (certaintyThreshold contradictionThreshold : Int)
    (hDom : 0 ≤ certaintyThreshold ∧ certaintyThreshold ≤ scale ∧
            0 ≤ contradictionThreshold ∧ contradictionThreshold ≤ scale)
    (hPos : e.contradictionDegree > 0) :
    e.projectFde certaintyThreshold contradictionThreshold = .ok (.both, .contested) ∧
    e.toFilter1ClaimPolarized affirmativeValue negativeValue certaintyThreshold contradictionThreshold =
      .ok ⟨.applicableUnknown, .both, .contested⟩ ∧
    ∀ c, e.toFilter1ClaimPolarized affirmativeValue negativeValue certaintyThreshold contradictionThreshold = .ok c →
      c.canSeal = false := by
  by_cases hGe : e.contradictionDegree ≥ contradictionThreshold
  · have hRes := overdetermined_projects_both_cannot_seal e affirmativeValue certaintyThreshold contradictionThreshold hDom ⟨hGe, hPos⟩
    have hproj := hRes.1
    refine ⟨hRes.2.1, ?_, ?_⟩
    · simp [toFilter1ClaimPolarized, hproj]
    · intro c hc; simp [toFilter1ClaimPolarized, hproj] at hc; subst hc; decide
  · have hLt : e.contradictionDegree < contradictionThreshold := by omega
    have hRes := subthreshold_overdetermined_cannot_seal e affirmativeValue negativeValue certaintyThreshold contradictionThreshold hDom ⟨hPos, hLt⟩
    exact ⟨hRes.2.1, hRes.2.2⟩

private theorem lpa2v_under_or_gap_proj
    (e : AnnotatedEvidence) (certaintyThreshold contradictionThreshold : Int)
    (hDom : 0 ≤ certaintyThreshold ∧ certaintyThreshold ≤ scale ∧
            0 ≤ contradictionThreshold ∧ contradictionThreshold ≤ scale)
    (hNotOver : e.contradictionDegree ≤ 0)
    (hGap : ¬(certaintyThreshold ≤ e.certaintyDegree ∧ 0 < e.certaintyDegree) ∧
            ¬(e.certaintyDegree ≤ -certaintyThreshold ∧ e.certaintyDegree < 0)) :
    e.projectLpa2v certaintyThreshold contradictionThreshold =
      if e.certaintyDegree == 0 && e.contradictionDegree == 0 then .ok .saturatedTie
      else if e.mu > 0 && e.lambda > 0 then .ok .bilateralUnderdetermined
      else .ok .pureGap := by
  have hcond := threshold_cond_false hDom
  have hNotGt0 : ¬(e.contradictionDegree > 0) := by omega
  have hPos : (decide (e.certaintyDegree ≥ certaintyThreshold) && decide (e.certaintyDegree > 0)) = false := by
    rw [Bool.and_eq_false_iff]
    by_cases h1 : certaintyThreshold ≤ e.certaintyDegree
    · right; apply decide_eq_false; intro h2; exact hGap.1 ⟨h1, h2⟩
    · left; apply decide_eq_false; omega
  have hNeg : (decide (e.certaintyDegree ≤ -certaintyThreshold) && decide (e.certaintyDegree < 0)) = false := by
    rw [Bool.and_eq_false_iff]
    by_cases h1 : e.certaintyDegree ≤ -certaintyThreshold
    · right; apply decide_eq_false; intro h2; exact hGap.2 ⟨h1, h2⟩
    · left; apply decide_eq_false; omega
  unfold projectLpa2v
  simp only [hcond, Bool.false_eq_true, ↓reduceIte, hNotGt0]
  rw [hPos]
  simp only [Bool.false_eq_true, ↓reduceIte]
  rw [hNeg]
  simp only [Bool.false_eq_true, ↓reduceIte]
  by_cases hTie : e.certaintyDegree == 0 && e.contradictionDegree == 0
  · simp [hTie]
  · by_cases hBi : e.mu > 0 && e.lambda > 0
    · simp [hTie, hBi]
    · simp [hTie, hBi]

/-- When contradiction is bounded (`G_ct ≤ 0`) and certainty fails threshold, projection yields `.neither` and blocks sealing, distinguishing pure gaps from bilateral/saturated ties. -/
theorem underdetermined_projects_neither_cannot_seal
    (e : AnnotatedEvidence) (knownValue certaintyThreshold contradictionThreshold : Int)
    (hDom : 0 ≤ certaintyThreshold ∧ certaintyThreshold ≤ scale ∧
            0 ≤ contradictionThreshold ∧ contradictionThreshold ≤ scale)
    (hNotOver : e.contradictionDegree ≤ 0)
    (hGap : ¬(certaintyThreshold ≤ e.certaintyDegree ∧ 0 < e.certaintyDegree) ∧
            ¬(e.certaintyDegree ≤ -certaintyThreshold ∧ e.certaintyDegree < 0)) :
    ∃ cons : LocalConsistency,
      (cons = .consistent ↔ e.mu = 0 ∨ e.lambda = 0) ∧
      e.projectFde certaintyThreshold contradictionThreshold = .ok (.neither, cons) ∧
      e.toFilter1Claim knownValue certaintyThreshold contradictionThreshold =
        .ok ⟨.applicableUnknown, .neither, cons⟩ ∧
      ∀ c, e.toFilter1Claim knownValue certaintyThreshold contradictionThreshold = .ok c →
        c.canSeal = false := by
  have hProj := lpa2v_under_or_gap_proj e certaintyThreshold contradictionThreshold hDom hNotOver hGap
  have hmu := e.mu_nonneg
  have hlam := e.lambda_nonneg
  by_cases hTie : e.certaintyDegree == 0 && e.contradictionDegree == 0
  · have hTie' : e.certaintyDegree = 0 ∧ e.contradictionDegree = 0 := by
      simp only [Bool.and_eq_true, beq_iff_eq] at hTie; exact hTie
    have hMuLam : e.mu ≠ 0 ∧ e.lambda ≠ 0 := by
      unfold certaintyDegree contradictionDegree at hTie'
      have hsc : scale = 1000000 := rfl
      omega
    refine ⟨.contested, ?_, ?_, ?_, ?_⟩
    · constructor
      · intro h; cases h
      · intro h; exfalso; rcases h with h | h <;> simp_all
    · simp [projectFde, hProj, hTie, Lpa2vProjection.toFdePair]
    · simp [toFilter1Claim, toFilter1ClaimPolarized, hProj, hTie]
    · intro c hc; simp [toFilter1Claim, toFilter1ClaimPolarized, hProj, hTie] at hc; subst hc; decide
  · by_cases hBi : e.mu > 0 && e.lambda > 0
    · have hBi' : 0 < e.mu ∧ 0 < e.lambda := by
        simp only [Bool.and_eq_true, decide_eq_true_eq] at hBi; exact hBi
      refine ⟨.contested, ?_, ?_, ?_, ?_⟩
      · constructor
        · intro h; cases h
        · intro h; exfalso; rcases h with h | h <;> omega
      · simp [projectFde, hProj, hTie, hBi, Lpa2vProjection.toFdePair]
      · simp [toFilter1Claim, toFilter1ClaimPolarized, hProj, hTie, hBi]
      · intro c hc; simp [toFilter1Claim, toFilter1ClaimPolarized, hProj, hTie, hBi] at hc; subst hc; decide
    · have hPure : e.mu = 0 ∨ e.lambda = 0 := by
        simp only [Bool.and_eq_true, decide_eq_true_eq, not_and] at hBi
        by_cases hm : e.mu > 0
        · right; have := hBi hm; omega
        · left; omega
      refine ⟨.consistent, ?_, ?_, ?_, ?_⟩
      · exact ⟨fun _ => hPure, fun _ => rfl⟩
      · simp [projectFde, hProj, hTie, hBi, Lpa2vProjection.toFdePair]
      · simp [toFilter1Claim, toFilter1ClaimPolarized, hProj, hTie, hBi]
      · intro c hc; simp [toFilter1Claim, toFilter1ClaimPolarized, hProj, hTie, hBi] at hc; subst hc; decide

/-- Strong underdetermination (`mu + lambda < certaintyThreshold`) implies an unsealable `.neither` gap. -/
theorem total_evidence_below_threshold_projects_neither
    (e : AnnotatedEvidence) (knownValue certaintyThreshold contradictionThreshold : Int)
    (hDom : 0 ≤ certaintyThreshold ∧ certaintyThreshold ≤ scale ∧
            0 ≤ contradictionThreshold ∧ contradictionThreshold ≤ scale)
    (hLow : e.mu + e.lambda < certaintyThreshold) :
    e.isUnderdetermined = true ∧
    (∃ cons, e.projectFde certaintyThreshold contradictionThreshold = .ok (.neither, cons)) ∧
    ∀ c, e.toFilter1Claim knownValue certaintyThreshold contradictionThreshold = .ok c →
      c.canSeal = false := by
  have hmu := e.mu_nonneg
  have hlam := e.lambda_nonneg
  have hUnder : e.isUnderdetermined = true := by
    rw [isUnderdetermined_iff]
    omega
  have hNotOver : e.contradictionDegree ≤ 0 := by
    unfold contradictionDegree
    omega
  have hGap : ¬(certaintyThreshold ≤ e.certaintyDegree ∧ 0 < e.certaintyDegree) ∧
              ¬(e.certaintyDegree ≤ -certaintyThreshold ∧ e.certaintyDegree < 0) := by
    unfold certaintyDegree
    omega
  obtain ⟨cons, _, hFde, _, hSeal⟩ := underdetermined_projects_neither_cannot_seal
    e knownValue certaintyThreshold contradictionThreshold hDom hNotOver hGap
  exact ⟨hUnder, ⟨cons, hFde⟩, hSeal⟩

/-- Even at `certaintyThreshold = 0`, zero certainty (`G_c = 0`) with `G_ct ≤ 0` stays `.neither` and cannot seal, isolating `(0, 0)` from `(scale/2, scale/2)`. -/
theorem zero_certainty_at_zero_threshold_projects_neither
    (e : AnnotatedEvidence) (knownValue contradictionThreshold : Int)
    (hCtDom : 0 ≤ contradictionThreshold ∧ contradictionThreshold ≤ scale)
    (hNotOver : e.contradictionDegree ≤ 0)
    (hZero : e.certaintyDegree = 0) :
    ∃ cons : LocalConsistency,
      (cons = .consistent ↔ e.mu = 0 ∧ e.lambda = 0) ∧
      e.projectFde 0 contradictionThreshold = .ok (.neither, cons) ∧
      ∀ c, e.toFilter1Claim knownValue 0 contradictionThreshold = .ok c → c.canSeal = false := by
  have hDom : 0 ≤ (0 : Int) ∧ (0 : Int) ≤ scale ∧ 0 ≤ contradictionThreshold ∧ contradictionThreshold ≤ scale :=
    ⟨Int.le_refl 0, by decide, hCtDom.1, hCtDom.2⟩
  have hGap : ¬((0 : Int) ≤ e.certaintyDegree ∧ 0 < e.certaintyDegree) ∧
              ¬(e.certaintyDegree ≤ -(0 : Int) ∧ e.certaintyDegree < 0) := by
    omega
  obtain ⟨cons, hCons, hFde, _, hSeal⟩ := underdetermined_projects_neither_cannot_seal
    e knownValue 0 contradictionThreshold hDom hNotOver hGap
  refine ⟨cons, ?_, hFde, hSeal⟩
  have hEq : e.mu = e.lambda := by unfold certaintyDegree at hZero; omega
  constructor
  · intro hc; have hOr := hCons.mp hc; omega
  · intro ⟨h1, _⟩; exact hCons.mpr (Or.inl h1)

/-- `5B`: Pure one-sided or `(0, 0)` gaps project cleanly to `.pureGap` and `(.neither, .consistent)`. -/
theorem pure_gap_projects_neither_consistent
    (e : AnnotatedEvidence) (knownValue certaintyThreshold contradictionThreshold : Int)
    (hDom : 0 ≤ certaintyThreshold ∧ certaintyThreshold ≤ scale ∧
            0 ≤ contradictionThreshold ∧ contradictionThreshold ≤ scale)
    (hNotOver : e.contradictionDegree ≤ 0)
    (hGap : ¬(certaintyThreshold ≤ e.certaintyDegree ∧ 0 < e.certaintyDegree) ∧
            ¬(e.certaintyDegree ≤ -certaintyThreshold ∧ e.certaintyDegree < 0))
    (hPure : e.mu = 0 ∨ e.lambda = 0) :
    e.projectLpa2v certaintyThreshold contradictionThreshold = .ok .pureGap ∧
    e.projectFde certaintyThreshold contradictionThreshold = .ok (.neither, .consistent) ∧
    e.toFilter1Claim knownValue certaintyThreshold contradictionThreshold =
      .ok ⟨.applicableUnknown, .neither, .consistent⟩ ∧
    ∀ c, e.toFilter1Claim knownValue certaintyThreshold contradictionThreshold = .ok c → c.canSeal = false := by
  have hProj := lpa2v_under_or_gap_proj e certaintyThreshold contradictionThreshold hDom hNotOver hGap
  have hNotTie : (e.certaintyDegree == 0 && e.contradictionDegree == 0) = false := by
    rw [Bool.and_eq_false_iff, beq_eq_false_iff_ne, beq_eq_false_iff_ne]
    unfold certaintyDegree contradictionDegree
    have hsc : scale = 1000000 := rfl
    by_cases h1 : e.mu - e.lambda = 0
    · right; rcases hPure with h | h <;> omega
    · left; exact h1
  have hNotBi : (e.mu > 0 && e.lambda > 0) = false := by
    rw [Bool.and_eq_false_iff]
    rcases hPure with h | h
    · left; apply decide_eq_false; omega
    · right; apply decide_eq_false; omega
  have hPureP : e.projectLpa2v certaintyThreshold contradictionThreshold = .ok .pureGap := by
    rw [hProj, hNotTie, hNotBi]; rfl
  refine ⟨hPureP, ?_, ?_, ?_⟩
  · simp [projectFde, hPureP, Lpa2vProjection.toFdePair]
  · simp [toFilter1Claim, toFilter1ClaimPolarized, hPureP]
  · intro c hc; simp [toFilter1Claim, toFilter1ClaimPolarized, hPureP] at hc; subst hc; decide

/-- `5B`: Saturated `(scale/2, scale/2)` ties project to `.saturatedTie` and `(.neither, .contested)`. -/
theorem saturated_tie_projects_neither_contested
    (e : AnnotatedEvidence) (knownValue certaintyThreshold contradictionThreshold : Int)
    (hDom : 0 ≤ certaintyThreshold ∧ certaintyThreshold ≤ scale ∧
            0 ≤ contradictionThreshold ∧ contradictionThreshold ≤ scale)
    (hTie : e.certaintyDegree = 0 ∧ e.contradictionDegree = 0) :
    e.projectLpa2v certaintyThreshold contradictionThreshold = .ok .saturatedTie ∧
    e.projectFde certaintyThreshold contradictionThreshold = .ok (.neither, .contested) ∧
    e.toFilter1Claim knownValue certaintyThreshold contradictionThreshold =
      .ok ⟨.applicableUnknown, .neither, .contested⟩ ∧
    ∀ c, e.toFilter1Claim knownValue certaintyThreshold contradictionThreshold = .ok c → c.canSeal = false := by
  have hNotOver : e.contradictionDegree ≤ 0 := by omega
  have hGap : ¬(certaintyThreshold ≤ e.certaintyDegree ∧ 0 < e.certaintyDegree) ∧
              ¬(e.certaintyDegree ≤ -certaintyThreshold ∧ e.certaintyDegree < 0) := by omega
  have hProj := lpa2v_under_or_gap_proj e certaintyThreshold contradictionThreshold hDom hNotOver hGap
  have hTieB : (e.certaintyDegree == 0 && e.contradictionDegree == 0) = true := by
    simp [hTie.1, hTie.2]
  have hSat : e.projectLpa2v certaintyThreshold contradictionThreshold = .ok .saturatedTie := by
    rw [hProj, hTieB]; rfl
  refine ⟨hSat, ?_, ?_, ?_⟩
  · simp [projectFde, hSat, Lpa2vProjection.toFdePair]
  · simp [toFilter1Claim, toFilter1ClaimPolarized, hSat]
  · intro c hc; simp [toFilter1Claim, toFilter1ClaimPolarized, hSat] at hc; subst hc; decide

/-- `5B`: Sub-saturated bilateral underdetermination (`mu > 0, lambda > 0, G_ct < 0`) projects to `.bilateralUnderdetermined` and `(.neither, .contested)`. -/
theorem bilateral_underdetermined_projects_neither_contested
    (e : AnnotatedEvidence) (knownValue certaintyThreshold contradictionThreshold : Int)
    (hDom : 0 ≤ certaintyThreshold ∧ certaintyThreshold ≤ scale ∧
            0 ≤ contradictionThreshold ∧ contradictionThreshold ≤ scale)
    (hUnder : e.contradictionDegree < 0)
    (hPos : 0 < e.mu ∧ 0 < e.lambda)
    (hGap : ¬(certaintyThreshold ≤ e.certaintyDegree ∧ 0 < e.certaintyDegree) ∧
            ¬(e.certaintyDegree ≤ -certaintyThreshold ∧ e.certaintyDegree < 0)) :
    e.projectLpa2v certaintyThreshold contradictionThreshold = .ok .bilateralUnderdetermined ∧
    e.projectFde certaintyThreshold contradictionThreshold = .ok (.neither, .contested) ∧
    ∀ c, e.toFilter1Claim knownValue certaintyThreshold contradictionThreshold = .ok c → c.canSeal = false := by
  have hNotOver : e.contradictionDegree ≤ 0 := by omega
  have hProj := lpa2v_under_or_gap_proj e certaintyThreshold contradictionThreshold hDom hNotOver hGap
  have hNotTie : (e.certaintyDegree == 0 && e.contradictionDegree == 0) = false := by
    rw [Bool.and_eq_false_iff, beq_eq_false_iff_ne, beq_eq_false_iff_ne]; right; omega
  have hBiB : (e.mu > 0 && e.lambda > 0) = true := by
    simp [hPos.1, hPos.2]
  have hRes : e.projectLpa2v certaintyThreshold contradictionThreshold = .ok .bilateralUnderdetermined := by
    rw [hProj, hNotTie, hBiB]; rfl
  refine ⟨hRes, ?_, ?_⟩
  · simp [projectFde, hRes, Lpa2vProjection.toFdePair]
  · intro c hc; simp [toFilter1Claim, toFilter1ClaimPolarized, hRes] at hc; subst hc; decide

/-- `4A` polarity guard: a refutation (`proj = .false`) without an explicit negative witness never wraps the affirmative payload as sealable `known`. -/
theorem false_without_negative_payload_cannot_seal
    (e : AnnotatedEvidence) (affirmativeValue certaintyThreshold contradictionThreshold : Int)
    (hDom : 0 ≤ certaintyThreshold ∧ certaintyThreshold ≤ scale ∧
            0 ≤ contradictionThreshold ∧ contradictionThreshold ≤ scale)
    (hNotOver : e.contradictionDegree ≤ 0)
    (hNeg : e.certaintyDegree ≤ -certaintyThreshold ∧ e.certaintyDegree < 0) :
    e.projectLpa2v certaintyThreshold contradictionThreshold = .ok .false ∧
    e.toFilter1Claim affirmativeValue certaintyThreshold contradictionThreshold =
      .ok ⟨.applicableUnknown, .false, .contested⟩ ∧
    ∀ c, e.toFilter1Claim affirmativeValue certaintyThreshold contradictionThreshold = .ok c →
      c.canSeal = false := by
  have hcond := threshold_cond_false hDom
  have hNotGt0 : ¬(e.contradictionDegree > 0) := by omega
  have hPos : (decide (e.certaintyDegree ≥ certaintyThreshold) && decide (e.certaintyDegree > 0)) = false := by
    rw [Bool.and_eq_false_iff]; right; apply decide_eq_false; omega
  have hNegB : (decide (e.certaintyDegree ≤ -certaintyThreshold) && decide (e.certaintyDegree < 0)) = true := by
    simp [hNeg.1, hNeg.2]
  have hRes : e.projectLpa2v certaintyThreshold contradictionThreshold = .ok .false := by
    unfold projectLpa2v
    simp only [hcond, Bool.false_eq_true, ↓reduceIte, hNotGt0]
    rw [hPos]
    simp only [Bool.false_eq_true, ↓reduceIte]
    rw [hNegB]
    simp
  have hc : e.toFilter1Claim affirmativeValue certaintyThreshold contradictionThreshold =
      .ok ⟨.applicableUnknown, .false, .contested⟩ := by
    simp [toFilter1Claim, toFilter1ClaimPolarized, hRes]
  refine ⟨hRes, hc, ?_⟩
  intro c hEq; rw [hc] at hEq; cases hEq; decide

/-- Every `Filter1Claim` emitted by `toFilter1ClaimPolarized` satisfies `1A-tight` `isCanonical`. -/
theorem toFilter1Claim_isCanonical
    (e : AnnotatedEvidence) (affirmativeValue : Int) (negativeValue : Option Int)
    (certaintyThreshold contradictionThreshold : Int) (c : Filter1Claim)
    (hOk : e.toFilter1ClaimPolarized affirmativeValue negativeValue certaintyThreshold contradictionThreshold = .ok c) :
    c.isCanonical := by
  unfold toFilter1ClaimPolarized at hOk
  cases h : e.projectLpa2v certaintyThreshold contradictionThreshold with
  | error err => simp [h] at hOk
  | ok proj =>
    simp [h] at hOk
    subst hOk
    cases proj with
    | false =>
      cases negativeValue <;> simp [Filter1Claim.isCanonical, CoddValue.isKnown]
    | _ => simp [Filter1Claim.isCanonical, CoddValue.isKnown]

end AnnotatedEvidence


/-! ## 2. Bridge from `Filter1Claim.canSeal = false` to `ReopenContract` (`PartsVI_VII.lean`) -/

/-- Gates a `ReopenContract` by Filter I sealability: any unsealable claim triggers reopen quarantine. -/
def Filter1Claim.gateReopen (claim : Filter1Claim) (c : ReopenContract) : ReopenContract :=
  if claim.canSeal then c else c.triggerReopen

theorem unsealable_claim_triggers_reopen_quarantine
    (claim : Filter1Claim) (c : ReopenContract)
    (hNoSeal : claim.canSeal = false) :
    let c' := claim.gateReopen c
    c' = c.triggerReopen ∧
    c'.quarantined = true ∧
    c'.reopenFlag = true ∧
    c'.futureSealed = false ∧
    c'.canRelease = false := by
  have hGate : claim.gateReopen c = c.triggerReopen := by
    simp [Filter1Claim.gateReopen, hNoSeal]
  rw [hGate]
  have hQ := reopen_quarantines_and_blocks_release c
  refine ⟨rfl, hQ.2.1, rfl, hQ.2.2.1, hQ.2.2.2⟩

theorem reopen_release_requires_canSeal
    (claim : Filter1Claim) (c : ReopenContract)
    (hRel : (claim.gateReopen c).canRelease = true) :
    claim.canSeal = true := by
  by_cases h : claim.canSeal = true
  · exact h
  · have hFalse : claim.canSeal = false := Bool.eq_false_iff.mpr h
    have hBlk := (unsealable_claim_triggers_reopen_quarantine claim c hFalse).2.2.2.2
    rw [hBlk] at hRel
    cases hRel

theorem unsealable_claim_reopen_accept_unparsable
    (claim : Filter1Claim) (c : ReopenContract) (tx : Tx)
    (hNoSeal : claim.canSeal = false)
    (hSeal : sealCheck tx = none) (hPre : prestageCheck tx = none)
    (hSkel : tx.attested = true ∧ tx.l ≤ tx.u ∧ 0 < tx.c ∧ 0 ≤ tx.r ∧ 0 < tx.band)
    (hBud : tx.elapsed ≤ tx.limit) :
    accept ((claim.gateReopen c).toTx tx) = .ok (.unparsable .reopen) := by
  have hGate : claim.gateReopen c = c.triggerReopen := by
    simp [Filter1Claim.gateReopen, hNoSeal]
  rw [hGate]
  exact reopen_accept_unparsable c tx hSeal hPre hSkel hBud

theorem overdetermined_evidence_triggers_reopen
    (e : AnnotatedEvidence) (knownValue certaintyThreshold contradictionThreshold : Int)
    (claim : Filter1Claim) (c : ReopenContract)
    (hDom : 0 ≤ certaintyThreshold ∧ certaintyThreshold ≤ scale ∧
            0 ≤ contradictionThreshold ∧ contradictionThreshold ≤ scale)
    (hOver : e.contradictionDegree > 0)
    (hClaim : e.toFilter1Claim knownValue certaintyThreshold contradictionThreshold = .ok claim) :
    claim.canSeal = false ∧ (claim.gateReopen c).canRelease = false := by
  have hNoSeal := (AnnotatedEvidence.any_overdetermined_cannot_seal
    e knownValue none certaintyThreshold contradictionThreshold hDom hOver).2.2 claim hClaim
  exact ⟨hNoSeal, (unsealable_claim_triggers_reopen_quarantine claim c hNoSeal).2.2.2.2⟩


/-! ## 3. Logics of Formal Inconsistency (`LFI` / `mbC`)

`MbcValuation` models local consistency containment (`neg_law` and `cons_law`) over `LfiForm`.
Open formal obligation: a formal semantic embedding theorem linking `FdeState` directly to
`MbcValuation` remains tracked outside this module alongside the `stoch-host` operational boundary. -/

inductive LfiForm where
  | atom (n : Nat)
  | neg (a : LfiForm)
  | cons (a : LfiForm)   -- consistency connective `○A`
  | conj (a b : LfiForm)
  | disj (a b : LfiForm)
  | impl (a b : LfiForm)
  deriving DecidableEq, Repr

structure MbcValuation where
  val : LfiForm → Bool
  conj_law : ∀ a b, val (.conj a b) = (val a && val b)
  disj_law : ∀ a b, val (.disj a b) = (val a || val b)
  impl_law : ∀ a b, val (.impl a b) = (!val a || val b)
  neg_law  : ∀ a, val a = false → val (.neg a) = true
  cons_law : ∀ a, val (.cons a) = true → val a = true → val (.neg a) = false

def mbcWitnessVal : LfiForm → Bool
  | .atom 0 => true
  | .atom _ => false
  | .neg (.atom 0) => true
  | .neg a => !mbcWitnessVal a
  | .cons (.atom 0) => false
  | .cons _ => true
  | .conj a b => mbcWitnessVal a && mbcWitnessVal b
  | .disj a b => mbcWitnessVal a || mbcWitnessVal b
  | .impl a b => !mbcWitnessVal a || mbcWitnessVal b

def mbcWitness : MbcValuation where
  val := mbcWitnessVal
  conj_law _ _ := rfl
  disj_law _ _ := rfl
  impl_law _ _ := rfl
  neg_law a ha := by
    cases a with
    | atom n =>
      cases n with
      | zero => simp [mbcWitnessVal] at ha
      | succ k => rfl
    | neg x => change (!mbcWitnessVal (.neg x)) = true; rw [ha]; rfl
    | cons x => change (!mbcWitnessVal (.cons x)) = true; rw [ha]; rfl
    | conj x y => change (!mbcWitnessVal (.conj x y)) = true; rw [ha]; rfl
    | disj x y => change (!mbcWitnessVal (.disj x y)) = true; rw [ha]; rfl
    | impl x y => change (!mbcWitnessVal (.impl x y)) = true; rw [ha]; rfl
  cons_law a hcons ha := by
    cases a with
    | atom n =>
      cases n with
      | zero => simp [mbcWitnessVal] at hcons
      | succ k => simp [mbcWitnessVal] at ha
    | neg x => change (!mbcWitnessVal (.neg x)) = false; rw [ha]; rfl
    | cons x => change (!mbcWitnessVal (.cons x)) = false; rw [ha]; rfl
    | conj x y => change (!mbcWitnessVal (.conj x y)) = false; rw [ha]; rfl
    | disj x y => change (!mbcWitnessVal (.disj x y)) = false; rw [ha]; rfl
    | impl x y => change (!mbcWitnessVal (.impl x y)) = false; rw [ha]; rfl

/-- Local containment in `mbC`: `atom 0` is contradictory without `○(atom 0)` and does not explode `atom 1`. -/
theorem non_explosion_without_circ :
    ∃ v : MbcValuation,
      v.val (.atom 0) = true ∧
      v.val (.neg (.atom 0)) = true ∧
      v.val (.cons (.atom 0)) = false ∧
      v.val (.atom 1) = false ∧
      v.val (.cons (.atom 1)) = true :=
  ⟨mbcWitness, rfl, rfl, rfl, rfl, rfl⟩

/-- Gentle explosion in `mbC`: once `○a = true` is attested, contradiction in `a` yields arbitrary `b`. -/
theorem gentle_explosion_with_circ (v : MbcValuation) (a b : LfiForm)
    (ha : v.val a = true) (hneg : v.val (.neg a) = true) (hcons : v.val (.cons a) = true) :
    v.val b = true := by
  have h := v.cons_law a hcons ha
  rw [h] at hneg
  cases hneg

/-- Local classicality recovered whenever consistency `○a = true` holds. -/
theorem mbc_local_classicality_under_circ (v : MbcValuation) (a : LfiForm)
    (hcons : v.val (.cons a) = true) :
    v.val (.neg a) = !v.val a := by
  cases ha : v.val a with
  | false => rw [v.neg_law a ha]; rfl
  | true => rw [v.cons_law a hcons ha]; rfl


/-! ## 4. Paraconsistent Operational Coupling (`FdeState` × `Accept` / `Step`)

Boundary declaration: `stoch-core::step` remains Pure-TCB and dependency-free (`gate_c5`);
the operational wrappers `acceptTxParaconsistent`, `acceptTxWithClaim`, `stepParaconsistent`,
and `stepWithClaim` mirror the Rust implementation in `crates/host-workspace/stoch-host/src/paraconsistent.rs`. -/

inductive ParaconsistentVerdict where
  | classical (out : Out)
  | classicalNegative (out : Out)
  | quarantineGap
  | quarantineGlut
  | quarantineContested
  deriving DecidableEq

/-- Pre-decisional Filter I wrapper around `accept` separating affirmative (`.true`) from
refutation (`.false`) classical verdicts (`4A`). -/
def acceptTxParaconsistent (tx : Tx) (epistemicState : FdeState) : ParaconsistentVerdict :=
  match epistemicState with
  | .neither => .quarantineGap
  | .both    => .quarantineGlut
  | .true    => .classical (accept tx)
  | .false   => .classicalNegative (accept tx)

/-- Coupled Filter I `accept` gate enforcing `Filter1Claim.canSeal` before any classical dispatch. -/
def acceptTxWithClaim (tx : Tx) (claim : Filter1Claim) : ParaconsistentVerdict :=
  match claim.fde with
  | .both    => .quarantineGlut
  | .neither => .quarantineGap
  | .true | .false =>
    if claim.canSeal then acceptTxParaconsistent tx claim.fde
    else .quarantineContested

/-- Fuses deterministic-pole and stochological-pole `FdeState` testimony via information-order join. -/
def fusePoles (detPole stochPole : FdeState) : FdeState :=
  detPole.infoJoin stochPole

theorem fusePoles_preserves_contradiction :
    fusePoles .true .false = .both := by
  decide

/-- Neither gaps (`neither`) nor gluts (`both`) can obtain `classical (.ok .interior)` approval. -/
theorem glut_and_gap_block_interior_approval (tx : Tx) :
    acceptTxParaconsistent tx .both ≠ .classical (.ok .interior) ∧
    acceptTxParaconsistent tx .neither ≠ .classical (.ok .interior) := by
  constructor <;> simp [acceptTxParaconsistent]

/-- `4A`: Refutation testimony (`.false`) produces `.classicalNegative`, never affirmative `.classical (.ok .interior)`. -/
theorem false_produces_classicalNegative_not_affirmative (tx : Tx) :
    acceptTxParaconsistent tx .false = .classicalNegative (accept tx) ∧
    acceptTxParaconsistent tx .false ≠ .classical (.ok .interior) := by
  simp [acceptTxParaconsistent]

/-- Any unsealable `Filter1Claim` blocks both `.classical` and `.classicalNegative` dispatch. -/
theorem unsealable_claim_blocks_classical_accept (tx : Tx) (claim : Filter1Claim)
    (hNoSeal : claim.canSeal = false) :
    ∀ out, acceptTxWithClaim tx claim ≠ .classical out ∧
           acceptTxWithClaim tx claim ≠ .classicalNegative out := by
  intro out
  rcases claim with ⟨v, f, k⟩
  cases f <;> simp [acceptTxWithClaim, hNoSeal]

/-- Regime operator coupled with `FdeState` (`4A + 4-R2`): delegates to `step s`, keeps
vital/channel/`lethalOmissionImpasse`/step-floor/`T3`/`T5`/`T7` preemption ahead of `.both`/`.neither`
(mirroring `crates/host-workspace/stoch-host/src/paraconsistent.rs`), and under `.false` reduces
post-guard Q3 action regimes (`bufferedAction`, `reversibleFractionalProbe`,
`irreversibleProbeRefused`, `probeUnderflow`) to `.noAction` while preserving `T3`, `T5`,
`incomplete`, `reopenSealed`, floors, `T7`, and `lethalOmission`.

Note (wildcard folding): beyond ordinary Q3 actions and `.noAction`, the remaining `_ =>` arms
under `.both`/`.neither` fold `Instrument.incomplete` slots `.t4`/`.t6`, `.t1`↔`.t2`,
`reopenSealed` (coinciding on `.t1` under `.both` without preserving reopen-cause distinction,
and folded to `.t2` under `.neither`), `.ok (.algedonicHalt .irreversibleProbeRefused)`, and
`.error _` values into `.ok (.quarantine .t1)` (under `.both`) or `.ok (.quarantine .t2)`
(under `.neither`), matching `crates/host-workspace/stoch-host/src/paraconsistent.rs` and
landing in `ActionSet.inwardOnly`. -/
def stepParaconsistent (s : State) (epistemicState : FdeState) : Except CoreError Regime :=
  let base := step s
  match epistemicState with
  | .true => base
  | .false =>
    match base with
    | .ok .bufferedAction
    | .ok (.reversibleFractionalProbe _)
    | .ok (.algedonicHalt .irreversibleProbeRefused)
    | .ok .noAction
    | .error .probeUnderflow => .ok .noAction
    | other => other
  | .both =>
    match base with
    | .ok (.algedonicHalt .survivalLatency)
    | .ok (.algedonicHalt .survivalAndGovernance)
    | .ok (.algedonicHalt .governanceChannel)
    | .ok (.algedonicHalt .lethalOmissionImpasse)
    | .ok (.inwardAction _)
    | .ok (.quarantine .t3)
    | .ok (.quarantine .t5)
    | .ok (.quarantine .t7) => base
    | _ => .ok (.quarantine .t1)
  | .neither =>
    match base with
    | .ok (.algedonicHalt .survivalLatency)
    | .ok (.algedonicHalt .survivalAndGovernance)
    | .ok (.algedonicHalt .governanceChannel)
    | .ok (.algedonicHalt .lethalOmissionImpasse)
    | .ok (.inwardAction _)
    | .ok (.quarantine .t3)
    | .ok (.quarantine .t5)
    | .ok (.quarantine .t7) => base
    | _ => .ok (.quarantine .t2)

/-- Coupled Regime operator enforcing `Filter1Claim.canSeal` before executing classical actions. -/
def stepWithClaim (s : State) (claim : Filter1Claim) : Except CoreError Regime :=
  match claim.fde with
  | .both => stepParaconsistent s .both
  | .neither => stepParaconsistent s .neither
  | .true | .false =>
    if claim.canSeal then stepParaconsistent s claim.fde
    else stepParaconsistent s .both

/-- Vital preemption (`tts ≤ ttrEff`) overrides any epistemic state, including active `both` glut. -/
theorem vital_preemption_overrides_glut (s : State) (st : FdeState)
    (hclk : s.params.clocksMissing = false ∧ 0 ≤ s.params.tts ∧ 0 ≤ s.params.ttrEff)
    (hruin : s.params.tts ≤ s.params.ttrEff) :
    stepParaconsistent s st =
      .ok (.algedonicHalt (if s.params.govCorrupt then .survivalAndGovernance else .survivalLatency)) := by
  have hb : (s.params.clocksMissing || s.params.tts < 0 || s.params.ttrEff < 0) = false := by
    simp [hclk.1, show ¬(s.params.tts < 0) by omega, show ¬(s.params.ttrEff < 0) by omega]
  have hstep : step s = .ok (.algedonicHalt (if s.params.govCorrupt then .survivalAndGovernance else .survivalLatency)) := by
    unfold step
    simp [hb, hruin]
    cases s.params.govCorrupt <;> rfl
  cases st <;> cases hgov : s.params.govCorrupt <;> simp_all [stepParaconsistent]

/-- Under active glut (`both`), ordinary external actions (`bufferedAction`, `reversibleFractionalProbe`) are blocked. -/
theorem glut_quarantines_ordinary_action (s : State) :
    stepParaconsistent s .both ≠ .ok .bufferedAction ∧
    ∀ q, stepParaconsistent s .both ≠ .ok (.reversibleFractionalProbe q) := by
  unfold stepParaconsistent
  cases step s with
  | error e => simp
  | ok r =>
    cases r with
    | algedonicHalt cause => cases cause <;> simp
    | quarantine slot => cases slot <;> simp
    | _ => simp

/-- `4A`: Under refutation (`.false`), ordinary external actions are blocked while all pre-Q3
safety, floor, quarantine, and lethal-omission guards remain intact, and `.bufferedAction` folds to `.noAction`. -/
theorem false_returns_noAction_after_safety_guards (s : State) :
    (stepParaconsistent s .false ≠ .ok .bufferedAction ∧
      ∀ q, stepParaconsistent s .false ≠ .ok (.reversibleFractionalProbe q)) ∧
    ((∀ slot, step s = .ok (.quarantine slot) → stepParaconsistent s .false = .ok (.quarantine slot)) ∧
     (∀ c, step s = .ok (.inwardAction c) → stepParaconsistent s .false = .ok (.inwardAction c)) ∧
     (step s = .ok (.algedonicHalt .lethalOmissionImpasse) →
       stepParaconsistent s .false = .ok (.algedonicHalt .lethalOmissionImpasse)) ∧
     (step s = .ok .bufferedAction → stepParaconsistent s .false = .ok .noAction)) := by
  refine ⟨?_, ?_, ?_, ?_, ?_⟩
  · constructor
    · unfold stepParaconsistent
      cases step s with
      | error e => cases e <;> simp
      | ok r =>
        cases r with
        | algedonicHalt cause => cases cause <;> simp
        | _ => simp
    · intro q
      unfold stepParaconsistent
      cases step s with
      | error e => cases e <;> simp
      | ok r =>
        cases r with
        | algedonicHalt cause => cases cause <;> simp
        | _ => simp
  · intro slot h; simp [stepParaconsistent, h]
  · intro c h; simp [stepParaconsistent, h]
  · intro h; simp [stepParaconsistent, h]
  · intro h; simp [stepParaconsistent, h]

/-- Unsealable `Filter1Claim` values block ordinary actions (`bufferedAction`, `reversibleFractionalProbe`). -/
theorem stepWithClaim_unsealable_blocks_ordinary_action (s : State) (claim : Filter1Claim)
    (hNoSeal : claim.canSeal = false) :
    stepWithClaim s claim ≠ .ok .bufferedAction ∧
    ∀ q, stepWithClaim s claim ≠ .ok (.reversibleFractionalProbe q) := by
  have hNeither : stepParaconsistent s .neither ≠ .ok .bufferedAction ∧
      ∀ q, stepParaconsistent s .neither ≠ .ok (.reversibleFractionalProbe q) := by
    unfold stepParaconsistent
    cases step s with
    | error e => simp
    | ok r =>
      cases r with
      | algedonicHalt cause => cases cause <;> simp
      | quarantine slot => cases slot <;> simp
      | _ => simp
  rcases claim with ⟨v, f, k⟩
  cases f <;> simp only [stepWithClaim, hNoSeal, Bool.false_eq_true, ↓reduceIte]
  · exact hNeither
  · exact glut_quarantines_ordinary_action s
  · exact glut_quarantines_ordinary_action s
  · exact glut_quarantines_ordinary_action s

/-- Across all four Belnap-Dunn states, `stepParaconsistent` preserves
`lethalOmissionImpasse`, `inwardAction`, and `quarantine .t7` without masking them. -/
theorem paraconsistent_preserves_lethal_inward_t7 (s : State) (st : FdeState) :
    (step s = .ok (.algedonicHalt .lethalOmissionImpasse) →
      stepParaconsistent s st = .ok (.algedonicHalt .lethalOmissionImpasse)) ∧
    (∀ c, step s = .ok (.inwardAction c) →
      stepParaconsistent s st = .ok (.inwardAction c)) ∧
    (step s = .ok (.quarantine .t7) →
      stepParaconsistent s st = .ok (.quarantine .t7)) := by
  refine ⟨fun h => ?_, fun c h => ?_, fun h => ?_⟩ <;>
    cases st <;> simp [stepParaconsistent, h]

/-- `stepWithClaim` (including unsealable claims) preserves `lethalOmissionImpasse`,
`inwardAction`, and `quarantine .t7` without masking them. -/
theorem stepWithClaim_preserves_lethal_inward_t7 (s : State) (claim : Filter1Claim) :
    (step s = .ok (.algedonicHalt .lethalOmissionImpasse) →
      stepWithClaim s claim = .ok (.algedonicHalt .lethalOmissionImpasse)) ∧
    (∀ c, step s = .ok (.inwardAction c) →
      stepWithClaim s claim = .ok (.inwardAction c)) ∧
    (step s = .ok (.quarantine .t7) →
      stepWithClaim s claim = .ok (.quarantine .t7)) := by
  rcases claim with ⟨v, f, k⟩
  refine ⟨fun h => ?_, fun c h => ?_, fun h => ?_⟩
  · cases f <;> dsimp [stepWithClaim]
    · exact (paraconsistent_preserves_lethal_inward_t7 s .neither).1 h
    · split
      · exact (paraconsistent_preserves_lethal_inward_t7 s .true).1 h
      · exact (paraconsistent_preserves_lethal_inward_t7 s .both).1 h
    · split
      · exact (paraconsistent_preserves_lethal_inward_t7 s .false).1 h
      · exact (paraconsistent_preserves_lethal_inward_t7 s .both).1 h
    · exact (paraconsistent_preserves_lethal_inward_t7 s .both).1 h
  · cases f <;> dsimp [stepWithClaim]
    · exact (paraconsistent_preserves_lethal_inward_t7 s .neither).2.1 c h
    · split
      · exact (paraconsistent_preserves_lethal_inward_t7 s .true).2.1 c h
      · exact (paraconsistent_preserves_lethal_inward_t7 s .both).2.1 c h
    · split
      · exact (paraconsistent_preserves_lethal_inward_t7 s .false).2.1 c h
      · exact (paraconsistent_preserves_lethal_inward_t7 s .both).2.1 c h
    · exact (paraconsistent_preserves_lethal_inward_t7 s .both).2.1 c h
  · cases f <;> dsimp [stepWithClaim]
    · exact (paraconsistent_preserves_lethal_inward_t7 s .neither).2.2 h
    · split
      · exact (paraconsistent_preserves_lethal_inward_t7 s .true).2.2 h
      · exact (paraconsistent_preserves_lethal_inward_t7 s .both).2.2 h
    · split
      · exact (paraconsistent_preserves_lethal_inward_t7 s .false).2.2 h
      · exact (paraconsistent_preserves_lethal_inward_t7 s .both).2.2 h
    · exact (paraconsistent_preserves_lethal_inward_t7 s .both).2.2 h

/-- Across all four Belnap-Dunn states, `stepParaconsistent` preserves
`quarantine .t3` (including `!metisFirewallIntact` firewall breaches) without masking it. -/
theorem paraconsistent_preserves_t3_firewall (s : State) (st : FdeState)
    (h : step s = .ok (.quarantine .t3)) :
    stepParaconsistent s st = .ok (.quarantine .t3) := by
  cases st <;> simp [stepParaconsistent, h]

/-- `stepWithClaim` (including unsealable claims) preserves `quarantine .t3` without masking it. -/
theorem stepWithClaim_preserves_t3_firewall (s : State) (claim : Filter1Claim)
    (h : step s = .ok (.quarantine .t3)) :
    stepWithClaim s claim = .ok (.quarantine .t3) := by
  rcases claim with ⟨v, f, k⟩
  cases f with
  | neither => exact paraconsistent_preserves_t3_firewall s .neither h
  | true =>
    dsimp only [stepWithClaim]
    split
    · exact paraconsistent_preserves_t3_firewall s .true h
    · exact paraconsistent_preserves_t3_firewall s .both h
  | false =>
    dsimp only [stepWithClaim]
    split
    · exact paraconsistent_preserves_t3_firewall s .false h
    · exact paraconsistent_preserves_t3_firewall s .both h
  | both => exact paraconsistent_preserves_t3_firewall s .both h

/-! ## 5. Limit Clause Contract Theorems (Koopman, Closed Stochastics, Leontief, OLC, MNAR) -/

/-- Koopman operator over integer observables along an arbitrary map `Φ : X → X`. -/
def koopman {X : Type} (Φ : X → X) (f : X → Int) : X → Int :=
  fun x => f (Φ x)

theorem koopman_linear {X : Type} (Φ : X → X) (a b : Int) (f g : X → Int) :
    koopman Φ (fun x => a * f x + b * g x) =
      fun x => a * koopman Φ f x + b * koopman Φ g x := by
  funext x
  rfl

theorem koopman_comp {X : Type} (Φ Ψ : X → X) (f : X → Int) :
    koopman (fun x => Ψ (Φ x)) f = koopman Φ (koopman Ψ f) := by
  funext x
  rfl

/-- Expectation over a closed, known finite-support distribution with integer weights. -/
def finiteExpectation {X : Type} : List (Int × X) → (X → Int) → Int
  | [], _ => 0
  | (w, x) :: rest, f => w * f x + finiteExpectation rest f

/-- Closed stochastic expectation over a fixed distribution `μ` is strictly linear in observables. -/
theorem closedStochastic_linear {X : Type} (μ : List (Int × X)) (a b : Int) (f g : X → Int) :
    finiteExpectation μ (fun x => a * f x + b * g x) =
      a * finiteExpectation μ f + b * finiteExpectation μ g := by
  induction μ with
  | nil => simp [finiteExpectation]
  | cons hd tl ih =>
    rcases hd with ⟨w, x⟩
    simp only [finiteExpectation]
    rw [ih]
    simp only [Int.mul_add]
    have h1 : a * (w * f x) = w * (a * f x) := by
      rw [← Int.mul_assoc, Int.mul_comm a w, Int.mul_assoc]
    have h2 : b * (w * g x) = w * (b * g x) := by
      rw [← Int.mul_assoc, Int.mul_comm b w, Int.mul_assoc]
    have h3 : w * (a * f x + b * g x) = w * (a * f x) + w * (b * g x) := Int.mul_add w (a * f x) (b * g x)
    omega

structure TriadState where
  epi : Int
  vital : Int
  gov : Int
  deriving DecidableEq, Repr

def leontiefMin (s : TriadState) : Int :=
  min s.epi (min s.vital s.gov)

theorem leontiefMin_eq_min3 (s : TriadState) :
    leontiefMin s = min3 s.epi s.vital s.gov :=
  (min3_eq_min s.epi s.vital s.gov).symm

private theorem le_min_iff_int (x y z : Int) : x ≤ min y z ↔ x ≤ y ∧ x ≤ z := by
  change x ≤ (if y ≤ z then y else z) ↔ x ≤ y ∧ x ≤ z
  split <;> omega

private theorem min_le_iff_int (x y z : Int) : min x y ≤ z ↔ x ≤ z ∨ y ≤ z := by
  change (if x ≤ y then x else y) ≤ z ↔ x ≤ z ∨ y ≤ z
  split <;> omega

/-- Leontief threshold satisfaction equals membership in the non-compensatory product box `[τ, ∞)³`. -/
theorem leontief_iff_box (s : TriadState) (τ : Int) :
    leontiefMin s ≥ τ ↔ s.epi ≥ τ ∧ s.vital ≥ τ ∧ s.gov ≥ τ := by
  unfold leontiefMin
  rw [ge_iff_le, le_min_iff_int, le_min_iff_int]

theorem leontief_non_compensatory (s : TriadState) :
    (s.epi ≤ 0 ∨ s.vital ≤ 0 ∨ s.gov ≤ 0) → leontiefMin s ≤ 0 := by
  unfold leontiefMin
  intro h
  rw [min_le_iff_int, min_le_iff_int]
  exact h

/-- Compensatory arithmetic mean masks total vital collapse (`s.vital = 0`) for any `τ > 0`. -/
theorem compensatory_mean_hides_collapse (τ : Int) (hτ : τ > 0) :
    ∃ s : TriadState, s.vital = 0 ∧ (s.epi + s.vital + s.gov) / 3 ≥ τ ∧ leontiefMin s < τ := by
  refine ⟨⟨3 * τ, 0, 3 * τ⟩, rfl, ?_, ?_⟩
  · dsimp only
    omega
  · unfold leontiefMin
    change min (3 * τ) (min 0 (3 * τ)) < τ
    have h1 : min 0 (3 * τ) = 0 := by
      change (if (0 : Int) ≤ 3 * τ then 0 else 3 * τ) = 0
      split <;> omega
    rw [h1]
    change (if 3 * τ ≤ (0 : Int) then 3 * τ else 0) < τ
    split <;> omega

def StrictMonoInt (ψ : Int → Int) : Prop :=
  ∀ a b, a < b → ψ a < ψ b

theorem strictMono_monotone {ψ : Int → Int} (hψ : StrictMonoInt ψ) {a b : Int} (hab : a ≤ b) :
    ψ a ≤ ψ b := by
  rcases Int.lt_or_eq_of_le hab with hlt | heq
  · exact Int.le_of_lt (hψ a b hlt)
  · subst heq
    exact Int.le_refl _

theorem strictMono_iff_le {ψ : Int → Int} (hψ : StrictMonoInt ψ) (a b : Int) :
    a ≤ b ↔ ψ a ≤ ψ b := by
  constructor
  · exact strictMono_monotone hψ
  · intro hψab
    cases Int.lt_or_le b a with
    | inl hba =>
      have := hψ b a hba
      omega
    | inr hab => exact hab

theorem strictMono_min {ψ : Int → Int} (hψ : StrictMonoInt ψ) (a b : Int) :
    ψ (min a b) = min (ψ a) (ψ b) := by
  change ψ (if a ≤ b then a else b) = if ψ a ≤ ψ b then ψ a else ψ b
  by_cases hab : a ≤ b
  · have hψab : ψ a ≤ ψ b := strictMono_monotone hψ hab
    simp [hab, hψab]
  · have hba : b ≤ a := by omega
    have hψba : ψ b ≤ ψ a := strictMono_monotone hψ hba
    have hnot : ¬ (ψ a ≤ ψ b) := by
      intro hle
      exact hab ((strictMono_iff_le hψ a b).2 hle)
    simp [hab, hnot]

def mapCommon (ψ : Int → Int) (s : TriadState) : TriadState :=
  ⟨ψ s.epi, ψ s.vital, ψ s.gov⟩

theorem common_olc_preserves_min_and_order {ψ : Int → Int} (hψ : StrictMonoInt ψ) (s : TriadState) :
    leontiefMin (mapCommon ψ s) = ψ (leontiefMin s) ∧
    (s.epi ≤ s.vital ↔ (mapCommon ψ s).epi ≤ (mapCommon ψ s).vital) := by
  constructor
  · unfold leontiefMin mapCommon
    dsimp only
    rw [← strictMono_min hψ, ← strictMono_min hψ]
  · exact strictMono_iff_le hψ s.epi s.vital

/-- Without OLC (shared ordinal scale), independent zero-anchored rescalings flip the bottleneck axis. -/
theorem uncalibrated_charts_flip_bottleneck :
    ∃ (ψ_epi ψ_vital : Int → Int) (s : TriadState),
      StrictMonoInt ψ_epi ∧ StrictMonoInt ψ_vital ∧
      ψ_epi 0 = 0 ∧ ψ_vital 0 = 0 ∧
      s.epi < s.vital ∧ ψ_epi s.epi > ψ_vital s.vital := by
  refine ⟨(fun x => 3 * x), (fun x => x), ⟨1, 2, 5⟩, ?_, ?_, rfl, rfl, by decide, by decide⟩
  · intro a b hab; dsimp only; omega
  · intro a b hab; dsimp only; omega

/-- MNAR archive missingness (`r(y) = (y < 10)`) hides true losses above any bound `K`. -/
theorem mnar_archive_hides_true_loss (K : Int) :
    ∃ (y1 y2 : Int) (observedMean trueMean : Int),
      let record : Int → Bool := fun y => decide (y < 10)
      record y1 = true ∧ record y2 = false ∧
      observedMean = y1 ∧
      trueMean = (y1 + y2) / 2 ∧
      observedMean = 1 ∧
      trueMean > K := by
  refine ⟨1, if K < 4 then 10 else 2 * K + 2, 1, (1 + (if K < 4 then 10 else 2 * K + 2)) / 2, ?_⟩
  dsimp only
  refine ⟨by decide, ?_, rfl, rfl, rfl, ?_⟩
  · split <;> apply decide_eq_false <;> omega
  · split <;> omega

/-- Absorbing ruin (`w1 ≤ 0`) can occur even while the ensemble average strictly exceeds initial reserve `R0`. -/
theorem ensemble_mean_hides_absorbing_ruin :
    ∃ (R0 w1 w2 : Int),
      R0 = 2 ∧ w1 ≤ 0 ∧ (w1 + w2) / 2 > R0 :=
  ⟨2, 0, 6, rfl, by omega, by omega⟩

/-- Performative shift reverses the offline optimal decision under reactive feedback. -/
theorem performative_shift_breaks_offline_optimum :
    ∃ (lossOffline lossReactive : Bool → Int),
      lossOffline true < lossOffline false ∧
      lossReactive true > lossReactive false := by
  let lossOffline : Bool → Int := fun a => if a then 1 else 5
  let lossReactive : Bool → Int := fun a => if a then 10 else 5
  exact ⟨lossOffline, lossReactive, by decide, by decide⟩

end Stochology
