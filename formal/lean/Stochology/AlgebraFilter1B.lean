import Stochology.Basic
import Stochology.RatAlgebra

namespace Stochology.AlgebraFilter1

private theorem natCast_nonneg_rat (n : Nat) : (0 : Rat) ≤ (n : Rat) := by
  induction n with
  | zero => decide
  | succ k ih =>
    have hc : ((k + 1 : Nat) : Rat) = (k : Rat) + 1 := by grind
    rw [hc]; grind

private theorem natCast_pos_rat {n : Nat} (hn : 0 < n) : (0 : Rat) < (n : Rat) := by
  cases n with
  | zero => contradiction
  | succ k =>
    have hc : ((k + 1 : Nat) : Rat) = (k : Rat) + 1 := by grind
    have hk := natCast_nonneg_rat k
    rw [hc]; grind

/-! ## A.1 #3: Deterministic e-BH Sample-Path FDP Bound -/

structure EBHItem where
  isNull : Bool
  isRej : Bool
  eVal : Rat

def ebhFDP (hs : List EBHItem) : Rat :=
  let r := (hs.filter (·.isRej)).length
  let v := (hs.filter fun x => x.isNull && x.isRej).length
  if r = 0 then 0 else (v : Rat) / (r : Rat)

private theorem ebh_false_disc_le {hs : List EBHItem} {thresh : Rat}
    (hnonneg : ∀ x ∈ hs, 0 ≤ x.eVal)
    (hstep : ∀ x ∈ hs, x.isRej = true → thresh ≤ x.eVal) :
    ((hs.filter fun x => x.isNull && x.isRej).length : Rat) * thresh ≤
      rSum ((hs.filter (·.isNull)).map (·.eVal)) := by
  induction hs with
  | nil => simp [rSum]
  | cons x xs ih =>
    have hih := ih (fun y hy => hnonneg y (List.mem_cons_of_mem x hy))
      (fun y hy => hstep y (List.mem_cons_of_mem x hy))
    have hx_nn : 0 ≤ x.eVal := hnonneg x (by simp)
    cases hnull : x.isNull <;> cases hrej : x.isRej <;>
      simp only [List.filter_cons, hnull, hrej, Bool.and_true, Bool.and_false,
        ↓reduceIte, List.map_cons, List.length_cons, rSum]
    · exact hih
    · exact hih
    · grind
    · have hx_ge : thresh ≤ x.eVal := hstep x (by simp) hrej
      have hcast : (((xs.filter fun y => y.isNull && y.isRej).length + 1 : Nat) : Rat) =
          ((xs.filter fun y => y.isNull && y.isRej).length : Rat) + 1 := by grind
      rw [hcast]; grind

theorem ebh_fdp_bound {hs : List EBHItem} {alpha : Rat}
    (halpha : 0 < alpha) (hne : hs ≠ [])
    (hnonneg : ∀ x ∈ hs, 0 ≤ x.eVal)
    (hstep : ∀ x ∈ hs, x.isRej = true →
      (hs.length : Rat) / (alpha * ((hs.filter (·.isRej)).length : Rat)) ≤ x.eVal) :
    ebhFDP hs ≤ (alpha / (hs.length : Rat)) * rSum ((hs.filter (·.isNull)).map (·.eVal)) := by
  unfold ebhFDP
  have hKpos : 0 < (hs.length : Rat) :=
    natCast_pos_rat (by cases hs with | nil => contradiction | cons _ _ => simp)
  have hsum_nn : 0 ≤ rSum ((hs.filter (·.isNull)).map (·.eVal)) := by
    apply rSum_nonneg; intro e he
    rcases List.mem_map.mp he with ⟨x, hx, rfl⟩
    exact hnonneg x (List.mem_filter.mp hx).1
  by_cases hr0 : (hs.filter (·.isRej)).length = 0
  · simp only [hr0, ↓reduceIte]
    exact Rat.mul_nonneg (rat_div_nonneg (by grind) (by grind)) hsum_nn
  · simp only [hr0, ↓reduceIte]
    have hRpos : 0 < ((hs.filter (·.isRej)).length : Rat) :=
      natCast_pos_rat (Nat.pos_of_ne_zero hr0)
    have haR : 0 < alpha * ((hs.filter (·.isRej)).length : Rat) := Rat.mul_pos halpha hRpos
    have hbound := ebh_false_disc_le hnonneg hstep
    have hiK := Rat.mul_inv_cancel (hs.length : Rat) (by grind)
    have hiR := Rat.mul_inv_cancel ((hs.filter (·.isRej)).length : Rat) (by grind)
    have hiaR := Rat.mul_inv_cancel (alpha * ((hs.filter (·.isRej)).length : Rat)) (by grind)
    apply rat_le_of_sub_nonneg
    have hmul : 0 ≤ ((hs.length : Rat) / ((hs.filter (·.isRej)).length : Rat)) *
        ((alpha / (hs.length : Rat)) * rSum ((hs.filter (·.isNull)).map (·.eVal)) -
          ((hs.filter fun x => x.isNull && x.isRej).length : Rat) /
            ((hs.filter (·.isRej)).length : Rat)) := by
      have heq : ((hs.length : Rat) / ((hs.filter (·.isRej)).length : Rat)) *
          ((alpha / (hs.length : Rat)) * rSum ((hs.filter (·.isNull)).map (·.eVal)) -
            ((hs.filter fun x => x.isNull && x.isRej).length : Rat) /
              ((hs.filter (·.isRej)).length : Rat)) =
          (alpha / ((hs.filter (·.isRej)).length : Rat)) *
            (rSum ((hs.filter (·.isNull)).map (·.eVal)) -
              ((hs.filter fun x => x.isNull && x.isRej).length : Rat) *
                ((hs.length : Rat) / (alpha * ((hs.filter (·.isRej)).length : Rat)))) := by
        rw [Rat.div_def, Rat.div_def, Rat.div_def, Rat.div_def, Rat.div_def]; grind
      rw [heq]
      exact Rat.mul_nonneg (rat_div_nonneg (by grind) (by grind)) (by grind)
    exact rat_nonneg_of_mul_pos (rat_div_pos hKpos hRpos) hmul

/-! ## A.1 #5: Manski (1990) Non-Parametric ATE Bounds -/

def manskiL (p ybar ymin : Rat) : Rat := p * ybar + (1 - p) * ymin
def manskiU (p ybar ymax : Rat) : Rat := p * ybar + (1 - p) * ymax
def manskiATEL (p1 y1 p0 y0 ymin ymax : Rat) : Rat := manskiL p1 y1 ymin - manskiU p0 y0 ymax
def manskiATEU (p1 y1 p0 y0 ymin ymax : Rat) : Rat := manskiU p1 y1 ymax - manskiL p0 y0 ymin

theorem manski_arm_width (p ybar ymin ymax : Rat) :
    manskiU p ybar ymax - manskiL p ybar ymin = (1 - p) * (ymax - ymin) := by
  unfold manskiU manskiL; grind

theorem manski_ate_width (p1 y1 p0 y0 ymin ymax : Rat) :
    manskiATEU p1 y1 p0 y0 ymin ymax - manskiATEL p1 y1 p0 y0 ymin ymax =
      ((1 - p1) + (1 - p0)) * (ymax - ymin) := by
  unfold manskiATEU manskiATEL manskiU manskiL; grind

theorem manski_ate_containment {p1 y1 u1 p0 y0 u0 ymin ymax : Rat}
    (_hp1_lo : 0 ≤ p1) (hp1_hi : p1 ≤ 1) (_hp0_lo : 0 ≤ p0) (hp0_hi : p0 ≤ 1)
    (hu1_lo : ymin ≤ u1) (hu1_hi : u1 ≤ ymax) (hu0_lo : ymin ≤ u0) (hu0_hi : u0 ≤ ymax) :
    manskiATEL p1 y1 p0 y0 ymin ymax ≤ (p1 * y1 + (1 - p1) * u1) - (p0 * y0 + (1 - p0) * u0) ∧
    (p1 * y1 + (1 - p1) * u1) - (p0 * y0 + (1 - p0) * u0) ≤ manskiATEU p1 y1 p0 y0 ymin ymax := by
  unfold manskiATEL manskiATEU manskiL manskiU
  have h1a : 0 ≤ (1 - p1) * (u1 - ymin) := Rat.mul_nonneg (by grind) (by grind)
  have h1b : 0 ≤ (1 - p1) * (ymax - u1) := Rat.mul_nonneg (by grind) (by grind)
  have h0a : 0 ≤ (1 - p0) * (u0 - ymin) := Rat.mul_nonneg (by grind) (by grind)
  have h0b : 0 ≤ (1 - p0) * (ymax - u0) := Rat.mul_nonneg (by grind) (by grind)
  constructor <;> grind

theorem manski_ate_monotone_obs {p1 p1' y1 p0 p0' y0 ymin ymax : Rat}
    (hp1 : p1' ≤ p1) (hp0 : p0' ≤ p0)
    (hy1_lo : ymin ≤ y1) (hy1_hi : y1 ≤ ymax)
    (hy0_lo : ymin ≤ y0) (hy0_hi : y0 ≤ ymax) :
    manskiATEL p1' y1 p0' y0 ymin ymax ≤ manskiATEL p1 y1 p0 y0 ymin ymax ∧
    manskiATEU p1 y1 p0 y0 ymin ymax ≤ manskiATEU p1' y1 p0' y0 ymin ymax := by
  unfold manskiATEL manskiATEU manskiL manskiU
  have hL1 : 0 ≤ (p1 - p1') * (y1 - ymin) := Rat.mul_nonneg (by grind) (by grind)
  have hU0 : 0 ≤ (p0 - p0') * (ymax - y0) := Rat.mul_nonneg (by grind) (by grind)
  have hU1 : 0 ≤ (p1 - p1') * (ymax - y1) := Rat.mul_nonneg (by grind) (by grind)
  have hL0 : 0 ≤ (p0 - p0') * (y0 - ymin) := Rat.mul_nonneg (by grind) (by grind)
  constructor <;> grind

theorem manski_point_id (y1 y0 ymin ymax : Rat) :
    manskiATEL 1 y1 1 y0 ymin ymax = y1 - y0 ∧
    manskiATEU 1 y1 1 y0 ymin ymax = y1 - y0 := by
  unfold manskiATEL manskiATEU manskiL manskiU; constructor <;> grind

/-! ## A.1 #6: Lee (2009) Monotone Attrition Trimming Fraction -/

def leeTrimFrac (pT pC : Rat) : Rat := (pT - pC) / pT

theorem leeTrimFrac_mem_open_unit {pT pC : Rat} (hpC : 0 < pC) (hlt : pC < pT) :
    0 < leeTrimFrac pT pC ∧ leeTrimFrac pT pC < 1 := by
  unfold leeTrimFrac
  have hpT : 0 < pT := by grind
  have hlo : 0 < (pT - pC) / pT := rat_div_pos (by grind) hpT
  have hdiff : 1 - (pT - pC) / pT = pC / pT := by
    have hi := Rat.mul_inv_cancel pT (by grind)
    rw [Rat.div_def, Rat.div_def]; grind
  have hhi : 0 < 1 - (pT - pC) / pT := by rw [hdiff]; exact rat_div_pos hpC hpT
  exact ⟨hlo, by grind⟩

theorem leeTrimFrac_eq_zero (p : Rat) : leeTrimFrac p p = 0 := by
  unfold leeTrimFrac; rw [Rat.div_def]; grind

theorem leeTrimFrac_complement {pT pC : Rat} (hpT : pT ≠ 0) :
    1 - leeTrimFrac pT pC = pC / pT := by
  unfold leeTrimFrac
  have hi := Rat.mul_inv_cancel pT hpT
  rw [Rat.div_def, Rat.div_def]; grind

theorem leeTrimFrac_monotone {pT1 pT2 pC1 pC2 : Rat}
    (hpC2 : 0 < pC2) (hleC : pC1 ≤ pC2) (hC2T1 : pC2 ≤ pT1) (hleT : pT1 ≤ pT2) :
    leeTrimFrac pT1 pC2 ≤ leeTrimFrac pT2 pC1 := by
  unfold leeTrimFrac
  have hpT1 : 0 < pT1 := by grind
  have hpT2 : 0 < pT2 := by grind
  have hi1 := Rat.mul_inv_cancel pT1 (by grind)
  have hi2 := Rat.mul_inv_cancel pT2 (by grind)
  apply rat_le_of_sub_nonneg
  have heq : (pT2 - pC1) / pT2 - (pT1 - pC2) / pT1 =
      (pT1 * (pC2 - pC1) + pC2 * (pT2 - pT1)) / (pT1 * pT2) := by
    have hi12 := Rat.mul_inv_cancel (pT1 * pT2) (by have := Rat.mul_pos hpT1 hpT2; grind)
    rw [Rat.div_def, Rat.div_def, Rat.div_def]; grind
  rw [heq]
  exact rat_div_nonneg
    (Rat.add_nonneg (Rat.mul_nonneg (by grind) (by grind)) (Rat.mul_nonneg (by grind) (by grind)))
    (Rat.mul_nonneg (by grind) (by grind))

end Stochology.AlgebraFilter1
