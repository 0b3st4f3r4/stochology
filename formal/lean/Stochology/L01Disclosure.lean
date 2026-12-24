import Stochology.Step
import Stochology.ConeGraph
import Stochology.AlgebraFilter1

namespace Stochology

/-- Compact 8-bit Level-1 disclosure cue (`6 × 4 × 2 × 4 = 192 ≤ 256` states).
    Bit layout (`LSB → MSB`), matching `crates/host-workspace/stoch-host/src/disclosure.rs`:
    - bits `0..=2`: `regime` (3 bits)
    - bits `3..=4`: `axis` (2 bits)
    - bit  `5`:     `algedonic` flag (1 bit)
    - bits `6..=7`: `codd` (2 bits) -/
structure Level1Cue where
  regime : Fin 6
  axis : Fin 4
  algedonic : Bool
  codd : Fin 4
  deriving DecidableEq

def Level1Cue.pack (c : Level1Cue) : Fin 256 :=
  ⟨c.regime.val + c.axis.val * 8 + (if c.algedonic then 32 else 0) + c.codd.val * 64, by
    cases c.algedonic <;> simp <;> omega⟩

def Level1Cue.unpack (b : Fin 256) : Option Level1Cue :=
  let r := b.val % 8
  if hr : r < 6 then
    some
      { regime := ⟨r, hr⟩
        axis := ⟨(b.val / 8) % 4, by omega⟩
        algedonic := (b.val / 32) % 2 == 1
        codd := ⟨(b.val / 64) % 4, by omega⟩ }
  else none

theorem level1Cue_pack_roundtrip (c : Level1Cue) :
    Level1Cue.unpack c.pack = some c := by
  rcases c with ⟨⟨r, hr⟩, ⟨a, ha⟩, alg, ⟨k, hk⟩⟩
  cases alg
  · simp only [Level1Cue.pack, Level1Cue.unpack, Bool.false_eq_true, ↓reduceIte]
    have hr6 : (r + a * 8 + 0 + k * 64) % 8 < 6 := by omega
    simp only [hr6, ↓reduceDIte, Option.some.injEq, Level1Cue.mk.injEq, Fin.ext_iff]
    exact ⟨by omega, by omega, by simp; omega, by omega⟩
  · simp only [Level1Cue.pack, Level1Cue.unpack, ↓reduceIte]
    have hr6 : (r + a * 8 + 32 + k * 64) % 8 < 6 := by omega
    simp only [hr6, ↓reduceDIte, Option.some.injEq, Level1Cue.mk.injEq, Fin.ext_iff]
    exact ⟨by omega, by omega, by simp; omega, by omega⟩

/-- Wire-byte parity witness matching `disclosure.rs::Level1Cue::pack` LSB→MSB layout. -/
theorem level1Cue_lsb_wire_witness :
    Level1Cue.pack ⟨⟨5, by decide⟩, ⟨2, by decide⟩, true, ⟨3, by decide⟩⟩ = ⟨245, by decide⟩ ∧
    Level1Cue.unpack ⟨245, by decide⟩ =
      some ⟨⟨5, by decide⟩, ⟨2, by decide⟩, true, ⟨3, by decide⟩⟩ := by
  decide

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

/-- L01 temporal handoff and DTN timeout budget (`TTS_survival > TTR_eff`). -/
structure L01ClockHandoff where
  ttsSurvival : Int
  ttrDetect : Int
  ttrDelib : Int
  ttrSwitch : Int
  timeoutMs : Nat
  budgetMs : Nat
  deriving DecidableEq

def L01ClockHandoff.ttrEff (h : L01ClockHandoff) : Int :=
  h.ttrDetect + h.ttrDelib + h.ttrSwitch

def L01ClockHandoff.dtnBudgetOk (h : L01ClockHandoff) : Bool :=
  h.timeoutMs ≤ h.budgetMs

def L01ClockHandoff.handoffSafe (h : L01ClockHandoff) : Bool :=
  decide (0 ≤ h.ttsSurvival ∧ 0 ≤ h.ttrEff ∧ h.ttrEff < h.ttsSurvival) && h.dtnBudgetOk

/-- Root cone singleton (`S1R1`, absorbing legacy `L01`). -/
theorem l01_cone_is_singleton : cone (layer 1) = [layer 1] := cone_layer1

/-- Quotient 1 alias for `l01_cone_is_singleton` (`S1R1 = layer 1`). -/
abbrev s1r1_cone_is_singleton := l01_cone_is_singleton

theorem l01_handoff_safe_implies_survival (h : L01ClockHandoff)
    (hs : h.handoffSafe = true) :
    h.ttrEff < h.ttsSurvival ∧ h.timeoutMs ≤ h.budgetMs := by
  simp only [L01ClockHandoff.handoffSafe, L01ClockHandoff.dtnBudgetOk,
    Bool.and_eq_true, decide_eq_true_eq] at hs
  exact ⟨hs.1.2.2, hs.2⟩

theorem l01_dtn_timeout_breaches_t5 {s : State}
    (hclk : s.params.clocksMissing = false ∧ 0 ≤ s.params.tts ∧ 0 ≤ s.params.ttrEff)
    (hlat : s.params.tts ≤ s.params.ttrEff) (hcor : s.params.govCorrupt = false) :
    step s = .ok (.algedonicHalt .survivalLatency) :=
  step_tier2_survival_preempts_incomplete s hclk hlat hcor

/-- Series reliability model (`R_(1) = min_i R_i`) preventing arithmetic-mean compensation. -/
structure StructuralSeries where
  strengths : List Int
  deriving DecidableEq

def StructuralSeries.minStrength (s : StructuralSeries) : Option Int :=
  foldList s.strengths

theorem structuralSeries_le_mem (s : StructuralSeries) {x m : Int}
    (hfold : s.minStrength = some m) (hx : x ∈ s.strengths) : m ≤ x :=
  foldList_le_mem hfold hx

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
  deriving DecidableEq

abbrev pkThreshold := AlgebraFilter1.pStarPK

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
  unfold pkThreshold AlgebraFilter1.pStarPK
  have hdBase : 0 < cfp + lfn := by grind
  have hdLoc : 0 < alphaLoc * cfp + lfn := by
    have := Rat.mul_pos hL0 hc; grind
  have hdInst : 0 < cfp + alphaInst * lfn := by
    have := Rat.mul_pos hI0 hl; grind
  have h1 : 0 < cfp / (cfp + lfn) - (alphaLoc * cfp) / (alphaLoc * cfp + lfn) := by
    rw [rat_div_sub_div (by grind) (by grind)]
    have heq : cfp * (alphaLoc * cfp + lfn) - alphaLoc * cfp * (cfp + lfn) =
        cfp * lfn * (1 - alphaLoc) := by grind
    rw [heq]
    exact rat_div_pos (Rat.mul_pos (Rat.mul_pos hc hl) (by grind)) (Rat.mul_pos hdBase hdLoc)
  have h2 : 0 < cfp / (cfp + alphaInst * lfn) - cfp / (cfp + lfn) := by
    rw [rat_div_sub_div (by grind) (by grind)]
    have heq : cfp * (cfp + lfn) - cfp * (cfp + alphaInst * lfn) =
        cfp * lfn * (1 - alphaInst) := by grind
    rw [heq]
    exact rat_div_pos (Rat.mul_pos (Rat.mul_pos hc hl) (by grind)) (Rat.mul_pos hdInst hdBase)
  exact ⟨by grind, by grind⟩

/-- Blackstone asymmetric evidentiary proof standards (`C_FP > L_FN`) and PK/CL equivalence. -/
structure ProofStandards where
  cFP : Rat
  lFN : Rat
  cost : Rat
  eta : Rat
  loss : Rat
  deriving DecidableEq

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
    have hle : C / (eta * L_loss) ≤ 1 := rat_le_one_of_le hden (by grind)
    change (if 1 ≤ C / (eta * L_loss) then 1 else C / (eta * L_loss)) = C / (eta * L_loss)
    split <;> grind
  rw [← hcl, show C_FP / (C_FP + L_FN) = AlgebraFilter1.pStarPK C_FP L_FN from rfl]
  rw [eq_comm, heq]
  exact ⟨fun h => h.2, fun h => ⟨hNet, h⟩⟩

theorem blackstone_pk_gt_half_of_asymmetric {C_FP L_FN : Rat}
    (hFN : 0 < L_FN) (hAsym : L_FN < C_FP) :
    (1 : Rat) / 2 < C_FP / (C_FP + L_FN) := by
  have hden : 0 < C_FP + L_FN := by grind
  have hdiff : C_FP / (C_FP + L_FN) - (1 : Rat) / 2 = (C_FP - L_FN) / ((C_FP + L_FN) * 2) := by
    rw [rat_div_sub_div (by grind) (by decide)]; grind
  have hpos : 0 < C_FP / (C_FP + L_FN) - (1 : Rat) / 2 := by
    rw [hdiff]; exact rat_div_pos (by grind) (by grind)
  grind

end Stochology
