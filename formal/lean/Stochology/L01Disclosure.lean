import Stochology.Basic
import Stochology.Step
import Stochology.ConeGraph
import Stochology.RatAlgebra
import Stochology.AlgebraFilter1A

namespace Stochology

/-- Compact 8-bit Level-1 disclosure cue (`6 × 4 × 2 × 4 = 192 ≤ 256` states). -/
structure Level1Cue where
  regime : Fin 6
  axis : Fin 4
  algedonic : Bool
  codd : Fin 4
  deriving DecidableEq, Repr

def Level1Cue.pack (c : Level1Cue) : Fin 256 :=
  ⟨c.regime.val * 32 + c.axis.val * 8 + (if c.algedonic then 4 else 0) + c.codd.val, by
    cases c.algedonic <;> simp <;> omega⟩

def Level1Cue.unpack (b : Fin 256) : Option Level1Cue :=
  let r := b.val / 32
  if hr : r < 6 then
    some
      { regime := ⟨r, hr⟩
        axis := ⟨(b.val / 8) % 4, by omega⟩
        algedonic := (b.val / 4) % 2 == 1
        codd := ⟨b.val % 4, by omega⟩ }
  else none

theorem level1Cue_pack_roundtrip (c : Level1Cue) :
    Level1Cue.unpack c.pack = some c := by
  rcases c with ⟨⟨r, hr⟩, ⟨a, ha⟩, alg, ⟨k, hk⟩⟩
  cases alg
  · simp only [Level1Cue.pack, Level1Cue.unpack, Bool.false_eq_true, ↓reduceIte]
    have hr6 : (r * 32 + a * 8 + 0 + k) / 32 < 6 := by omega
    simp only [hr6, ↓reduceDIte, Option.some.injEq, Level1Cue.mk.injEq, Fin.ext_iff]
    exact ⟨by omega, by omega, by simp; omega, by omega⟩
  · simp only [Level1Cue.pack, Level1Cue.unpack, ↓reduceIte]
    have hr6 : (r * 32 + a * 8 + 4 + k) / 32 < 6 := by omega
    simp only [hr6, ↓reduceDIte, Option.some.injEq, Level1Cue.mk.injEq, Fin.ext_iff]
    exact ⟨by omega, by omega, by simp; omega, by omega⟩

/-- Cognitive bandwidth gate (`8 bits/cue × cuesPerSec ≤ 10 bits/s`). -/
def Level1Cue.withinCeiling (cuesPerSec : Nat) : Bool := cuesPerSec * 8 ≤ 10

theorem level1Cue_ceiling_iff (n : Nat) :
    Level1Cue.withinCeiling n = true ↔ n ≤ 1 := by
  simp only [Level1Cue.withinCeiling, decide_eq_true_eq]
  omega

theorem finiteLatency_admissible_iff {s c tau0 D r : Int}
    (_hc : 0 < c) (_hr : 0 < r) :
    s * r ≥ c * (tau0 * r + D) ↔ s * r - c * D ≥ c * tau0 * r := by
  rw [Int.mul_add, ← Int.mul_assoc]
  omega

/-- L01 temporal handoff and DTN timeout budget (`TTS_survival ≥ TTR_eff`). -/
structure L01ClockHandoff where
  ttsSurvival : Int
  ttrDetect : Int
  ttrDelib : Int
  ttrSwitch : Int
  timeoutMs : Nat
  budgetMs : Nat
  deriving DecidableEq, Repr

def L01ClockHandoff.ttrEff (h : L01ClockHandoff) : Int :=
  h.ttrDetect + h.ttrDelib + h.ttrSwitch

def L01ClockHandoff.dtnBudgetOk (h : L01ClockHandoff) : Bool :=
  h.timeoutMs ≤ h.budgetMs

def L01ClockHandoff.handoffSafe (h : L01ClockHandoff) : Bool :=
  decide (0 ≤ h.ttsSurvival ∧ 0 ≤ h.ttrEff ∧ h.ttrEff ≤ h.ttsSurvival) && h.dtnBudgetOk

/-- Root cone singleton (`S1R1`, absorbing legacy `L01`). -/
theorem l01_cone_is_singleton : cone (layer 1) = [layer 1] := by decide

/-- Quotient 1 alias for `l01_cone_is_singleton` (`S1R1 = layer 1`). -/
abbrev s1r1_cone_is_singleton := l01_cone_is_singleton

theorem l01_handoff_safe_implies_survival (h : L01ClockHandoff)
    (hs : h.handoffSafe = true) :
    h.ttrEff ≤ h.ttsSurvival ∧ h.timeoutMs ≤ h.budgetMs := by
  simp only [L01ClockHandoff.handoffSafe, L01ClockHandoff.dtnBudgetOk,
    Bool.and_eq_true, decide_eq_true_eq] at hs
  exact ⟨hs.1.2.2, hs.2⟩

theorem l01_dtn_timeout_breaches_t5 {s : State}
    (hclk : s.params.clocksMissing = false ∧ 0 ≤ s.params.tts ∧ 0 ≤ s.params.ttrEff)
    (hlat : s.params.tts < s.params.ttrEff) (hcor : s.params.govCorrupt = false) :
    step s = .ok (.algedonicHalt .survivalLatency) :=
  step_tier2_survival_preempts_incomplete s hclk hlat hcor

/-- Series reliability model (`R_(1) = min_i R_i`) preventing arithmetic-mean compensation. -/
structure StructuralSeries where
  strengths : List Int
  deriving DecidableEq, Repr

def StructuralSeries.minStrength (s : StructuralSeries) : Option Int :=
  foldList s.strengths

private theorem foldl_min_le_acc_int (xs : List Int) (acc : Int) :
    xs.foldl min acc ≤ acc := by
  induction xs generalizing acc with
  | nil => exact Int.le_refl _
  | cons y ys ih =>
    have hstep : min acc y ≤ acc := by omega
    exact Int.le_trans (ih (min acc y)) hstep

private theorem foldl_min_le_mem_int (xs : List Int) (acc : Int) {x : Int} (hx : x ∈ xs) :
    xs.foldl min acc ≤ x := by
  induction xs generalizing acc with
  | nil => simp at hx
  | cons y ys ih =>
    simp only [List.mem_cons] at hx
    rcases hx with rfl | hys
    · exact Int.le_trans (foldl_min_le_acc_int ys (min acc x)) (by omega)
    · exact ih (min acc y) hys

theorem structuralSeries_le_mem (s : StructuralSeries) {x m : Int}
    (hfold : s.minStrength = some m) (hx : x ∈ s.strengths) : m ≤ x := by
  rcases s with ⟨xs⟩
  cases xs with
  | nil => simp at hx
  | cons hd tl =>
    simp only [StructuralSeries.minStrength, foldList, Option.some.injEq] at hfold
    rw [← hfold]
    simp only [List.mem_cons] at hx
    rcases hx with rfl | htl
    · exact foldl_min_le_acc_int tl x
    · exact foldl_min_le_mem_int tl hd htl

theorem seriesMin_lt_arithmetic_mean_witness (rMin rMax n : Int)
    (hn : 1 < n) (hlt : rMin < rMax) :
    rMin * n < rMin + (n - 1) * rMax := by
  have h1 : (n - 1) * rMin = rMin * n - rMin := by
    rw [Int.sub_mul, Int.one_mul, Int.mul_comm n rMin]
  have hmul : (n - 1) * rMin < (n - 1) * rMax := Int.mul_lt_mul_of_pos_left hlt (by omega)
  omega

theorem hand_innes_limited_liability_gap (B P A L : Int)
    (_hP : 0 < P) (hCap : A < L) (hShift : P * A ≤ B) (hNegl : B < P * L) :
    B < P * L ∧ P * min A L ≤ B := by
  have hmin : min A L = A := by omega
  rw [hmin]
  exact ⟨hNegl, hShift⟩

/-- Split-ledger Pauker–Kassirer thresholds across local (`α_loc`), baseline, and institutional (`α_inst`) scales. -/
structure PaukerKassirerSplitLedger where
  cfp : Rat
  lfn : Rat
  alphaLoc : Rat
  alphaInst : Rat
  deriving DecidableEq, Repr

def pkThreshold (cfp lfn : Rat) : Rat := cfp / (cfp + lfn)

def PaukerKassirerSplitLedger.localThreshold (l : PaukerKassirerSplitLedger) : Rat :=
  pkThreshold (l.alphaLoc * l.cfp) l.lfn

def PaukerKassirerSplitLedger.baseThreshold (l : PaukerKassirerSplitLedger) : Rat :=
  pkThreshold l.cfp l.lfn

def PaukerKassirerSplitLedger.instThreshold (l : PaukerKassirerSplitLedger) : Rat :=
  pkThreshold l.cfp (l.alphaInst * l.lfn)

theorem split_ledger_asymmetry_bounds {cfp lfn alphaLoc alphaInst : Rat}
    (hc : 0 < cfp) (hl : 0 < lfn) (hL0 : 0 < alphaLoc) (hL1 : alphaLoc < 1)
    (hI0 : 0 < alphaInst) (hI1 : alphaInst < 1) :
    pkThreshold (alphaLoc * cfp) lfn < pkThreshold cfp lfn ∧
    pkThreshold cfp lfn < pkThreshold cfp (alphaInst * lfn) := by
  unfold pkThreshold
  have hdBase : 0 < cfp + lfn := by grind
  have hdLoc : 0 < alphaLoc * cfp + lfn := by
    have := Rat.mul_pos hL0 hc; grind
  have hdInst : 0 < cfp + alphaInst * lfn := by
    have := Rat.mul_pos hI0 hl; grind
  have h1 : 0 < cfp / (cfp + lfn) - (alphaLoc * cfp) / (alphaLoc * cfp + lfn) := by
    have hdiff : cfp / (cfp + lfn) - (alphaLoc * cfp) / (alphaLoc * cfp + lfn) =
        (cfp * lfn * (1 - alphaLoc)) / ((cfp + lfn) * (alphaLoc * cfp + lfn)) := by
      have hi1 := Rat.mul_inv_cancel (cfp + lfn) (by grind)
      have hi2 := Rat.mul_inv_cancel (alphaLoc * cfp + lfn) (by grind)
      have hi3 := Rat.mul_inv_cancel ((cfp + lfn) * (alphaLoc * cfp + lfn))
        (by have := Rat.mul_pos hdBase hdLoc; grind)
      rw [Rat.div_def, Rat.div_def, Rat.div_def]; grind
    rw [hdiff]
    exact rat_div_pos (Rat.mul_pos (Rat.mul_pos hc hl) (by grind)) (Rat.mul_pos hdBase hdLoc)
  have h2 : 0 < cfp / (cfp + alphaInst * lfn) - cfp / (cfp + lfn) := by
    have hdiff : cfp / (cfp + alphaInst * lfn) - cfp / (cfp + lfn) =
        (cfp * lfn * (1 - alphaInst)) / ((cfp + alphaInst * lfn) * (cfp + lfn)) := by
      have hi1 := Rat.mul_inv_cancel (cfp + alphaInst * lfn) (by grind)
      have hi2 := Rat.mul_inv_cancel (cfp + lfn) (by grind)
      have hi3 := Rat.mul_inv_cancel ((cfp + alphaInst * lfn) * (cfp + lfn))
        (by have := Rat.mul_pos hdInst hdBase; grind)
      rw [Rat.div_def, Rat.div_def, Rat.div_def]; grind
    rw [hdiff]
    exact rat_div_pos (Rat.mul_pos (Rat.mul_pos hc hl) (by grind)) (Rat.mul_pos hdInst hdBase)
  exact ⟨by grind, by grind⟩

/-- Blackstone asymmetric evidentiary proof standards (`C_FP > L_FN`) and PK/CL equivalence. -/
structure ProofStandards where
  cFP : Rat
  lFN : Rat
  cost : Rat
  eta : Rat
  loss : Rat
  deriving DecidableEq, Repr

def ProofStandards.pkRatio (p : ProofStandards) : Rat :=
  AlgebraFilter1.pStarPK p.cFP p.lFN

def ProofStandards.clRatio (p : ProofStandards) : Rat :=
  AlgebraFilter1.pStarCL p.cost p.eta p.loss

def ProofStandards.blackstoneAsymmetric (p : ProofStandards) : Bool :=
  decide (p.lFN < p.cFP)

theorem blackstone_pk_cl_equivalence (C_FP L_FN C eta L_loss : Rat)
    (hPos : 0 < C_FP ∧ 0 < L_FN ∧ 0 < C ∧ 0 < eta ∧ 0 < L_loss) (hNet : C < eta * L_loss) :
    C_FP / (C_FP + L_FN) = C / (eta * L_loss) ↔ C_FP / L_FN = C / (eta * L_loss - C) := by
  have heq := AlgebraFilter1.pStarCL_eq_pStarPK_iff hPos.2.2.1 hPos.2.2.2.1 hPos.2.2.2.2 hPos.1 hPos.2.1
  have hcl : AlgebraFilter1.pStarCL C eta L_loss = C / (eta * L_loss) := by
    unfold AlgebraFilter1.pStarCL
    have hden : 0 < eta * L_loss := Rat.mul_pos hPos.2.2.2.1 hPos.2.2.2.2
    have hle : C / (eta * L_loss) ≤ 1 := by
      have hd : 1 - C / (eta * L_loss) = (eta * L_loss - C) / (eta * L_loss) := by
        have hi := Rat.mul_inv_cancel (eta * L_loss) (by grind)
        rw [Rat.div_def, Rat.div_def]; grind
      have hnn : 0 ≤ 1 - C / (eta * L_loss) := by rw [hd]; exact rat_div_nonneg (by grind) (by grind)
      grind
    change (if 1 ≤ C / (eta * L_loss) then 1 else C / (eta * L_loss)) = C / (eta * L_loss)
    split <;> grind
  rw [← hcl, show C_FP / (C_FP + L_FN) = AlgebraFilter1.pStarPK C_FP L_FN from rfl]
  rw [eq_comm, heq]
  exact ⟨fun h => h.2, fun h => ⟨hNet, h⟩⟩

theorem blackstone_pk_gt_half_of_asymmetric {C_FP L_FN : Rat}
    (hFN : 0 < L_FN) (hAsym : L_FN < C_FP) :
    (1 : Rat) / 2 < C_FP / (C_FP + L_FN) := by
  have hden : 0 < C_FP + L_FN := by grind
  have hdiff : C_FP / (C_FP + L_FN) - (1 : Rat) / 2 = (C_FP - L_FN) / (2 * (C_FP + L_FN)) := by
    have hi1 := Rat.mul_inv_cancel (C_FP + L_FN) (by grind)
    have hi2 := Rat.mul_inv_cancel (2 : Rat) (by decide)
    have hi3 := Rat.mul_inv_cancel (2 * (C_FP + L_FN)) (by grind)
    rw [Rat.div_def, Rat.div_def, Rat.div_def]; grind
  have hpos : 0 < C_FP / (C_FP + L_FN) - (1 : Rat) / 2 := by
    rw [hdiff]; exact rat_div_pos (by grind) (by grind)
  grind

end Stochology
