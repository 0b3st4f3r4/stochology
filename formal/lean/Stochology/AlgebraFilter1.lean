import Stochology.RatAlgebra

namespace Stochology.AlgebraFilter1


/-! ## A.1 #1: Cromwell's Interior Probability Floor & Bayes Updating -/

def bayesPosterior (p lr : Rat) : Rat := (p * lr) / (p * lr + (1 - p))

def bayesPosterior2 (p lPos lNeg : Rat) : Rat :=
  (p * lPos) / (p * lPos + (1 - p) * lNeg)

theorem bayesPosterior_interior {p lr : Rat} (hp0 : 0 < p) (hp1 : p < 1) (hlr : 0 < lr) :
    0 < bayesPosterior p lr ∧ bayesPosterior p lr < 1 := by
  unfold bayesPosterior
  have hnum : 0 < p * lr := Rat.mul_pos hp0 hlr
  have hrem : 0 < 1 - p := by grind
  have hden : 0 < p * lr + (1 - p) := by grind
  have hlo : 0 < (p * lr) / (p * lr + (1 - p)) := rat_div_pos hnum hden
  have hdiff : 1 - (p * lr) / (p * lr + (1 - p)) = (1 - p) / (p * lr + (1 - p)) := by
    rw [rat_one_sub_div (by grind)]; grind
  have hhi : 0 < 1 - (p * lr) / (p * lr + (1 - p)) := by rw [hdiff]; exact rat_div_pos hrem hden
  exact ⟨hlo, by grind⟩

theorem bayesPosterior2_interior {p lPos lNeg : Rat}
    (hp0 : 0 < p) (hp1 : p < 1) (h1 : 0 < lPos) (h0 : 0 < lNeg) :
    0 < bayesPosterior2 p lPos lNeg ∧ bayesPosterior2 p lPos lNeg < 1 := by
  have heq : bayesPosterior2 p lPos lNeg = bayesPosterior p (lPos / lNeg) := by
    unfold bayesPosterior2 bayesPosterior
    have hden1 : p * lPos + (1 - p) * lNeg ≠ 0 := by
      have := Rat.mul_pos hp0 h1; have := Rat.mul_pos (show 0 < 1 - p by grind) h0; grind
    have hden2 : p * (lPos / lNeg) + (1 - p) ≠ 0 := by
      have := Rat.mul_pos hp0 (rat_div_pos h1 h0); grind
    rw [Rat.div_def, Rat.div_def, Rat.div_def]
    have h1i := Rat.mul_inv_cancel lNeg (by grind)
    have h2i := Rat.mul_inv_cancel (p * lPos + (1 - p) * lNeg) hden1
    have h3i := Rat.mul_inv_cancel (p * (lPos * lNeg⁻¹) + (1 - p)) hden2
    grind
  rw [heq]; exact bayesPosterior_interior hp0 hp1 (rat_div_pos h1 h0)

theorem bayesPosterior_absorbing_zero (lr : Rat) : bayesPosterior 0 lr = 0 := by
  unfold bayesPosterior; rw [Rat.div_def]; grind

theorem bayesPosterior_absorbing_one {lr : Rat} (hlr : lr ≠ 0) :
    bayesPosterior 1 lr = 1 := by
  unfold bayesPosterior
  have hi := Rat.mul_inv_cancel (1 * lr + (1 - 1)) (by grind)
  rw [Rat.div_def]; grind

private theorem rSum_ge_len_mul {ps : List Rat} {eps : Rat} (h : ∀ q ∈ ps, eps ≤ q) :
    (ps.length : Rat) * eps ≤ rSum ps := by
  induction ps with
  | nil => simp [rSum]
  | cons x xs ih =>
    simp only [List.length_cons, rSum, natCast_succ_rat]
    have hx : eps ≤ x := h x (by simp)
    have hxs := ih fun q hq => h q (List.mem_cons_of_mem x hq)
    grind

private theorem rSum_ge_mem_add_rest {ps : List Rat} {eps p : Rat}
    (hfloor : ∀ q ∈ ps, eps ≤ q) (hp : p ∈ ps) :
    p + ((ps.length : Rat) - 1) * eps ≤ rSum ps := by
  induction ps with
  | nil => simp at hp
  | cons x xs ih =>
    simp only [List.mem_cons, List.length_cons, rSum, natCast_succ_rat] at hp ⊢
    rcases hp with rfl | hmem
    · have hxs := rSum_ge_len_mul fun q hq => hfloor q (List.mem_cons_of_mem p hq)
      grind
    · have hx : eps ≤ x := hfloor x (by simp)
      have hih := ih (fun q hq => hfloor q (List.mem_cons_of_mem x hq)) hmem
      grind

theorem cromwell_partition_ceiling {ps : List Rat} {eps p : Rat}
    (hsum : rSum ps = 1) (hfloor : ∀ q ∈ ps, eps ≤ q) (hp : p ∈ ps) :
    p ≤ 1 - ((ps.length : Rat) - 1) * eps := by
  have h := rSum_ge_mem_add_rest hfloor hp; grind

/-! ## A.1 #2: Cost–Loss vs. Pauker–Kassirer Thresholds & EVPI -/

def pStarCL (C eta L : Rat) : Rat := min 1 (C / (eta * L))
def pStarPK (C_FP L_FN : Rat) : Rat := C_FP / (C_FP + L_FN)
def evpi (C eta L pi0 : Rat) : Rat := min C (pi0 * (eta * L)) - pi0 * min C (eta * L)

theorem pStarCL_eq_pStarPK_iff {C eta L C_FP L_FN : Rat}
    (_hC : 0 < C) (heta : 0 < eta) (hL : 0 < L) (hFP : 0 < C_FP) (hFN : 0 < L_FN) :
    pStarCL C eta L = pStarPK C_FP L_FN ↔
      C < eta * L ∧ C_FP / L_FN = C / (eta * L - C) := by
  unfold pStarCL pStarPK
  have heL : 0 < eta * L := Rat.mul_pos heta hL
  have hden : 0 < C_FP + L_FN := by grind
  have hi_eL := Rat.mul_inv_cancel (eta * L) (by grind)
  have hi_den := Rat.mul_inv_cancel (C_FP + L_FN) (by grind)
  have hi_FN := Rat.mul_inv_cancel L_FN (by grind)
  have hpk_lt : C_FP / (C_FP + L_FN) < 1 := by
    have hdiff : 1 - C_FP / (C_FP + L_FN) = L_FN / (C_FP + L_FN) := by
      rw [Rat.div_def, Rat.div_def]; grind
    have hpos : 0 < 1 - C_FP / (C_FP + L_FN) := by rw [hdiff]; exact rat_div_pos hFN hden
    grind
  constructor
  · intro heq
    have hlt : C / (eta * L) < 1 := by
      by_cases hle : (1 : Rat) ≤ C / (eta * L)
      · have hmin : min 1 (C / (eta * L)) = 1 := by simp [min, hle]
        rw [hmin] at heq; grind
      · have hmin : min 1 (C / (eta * L)) = C / (eta * L) := by simp [min, hle]
        rw [hmin] at heq; grind
    have hCL : C < eta * L := by
      have hpos : 0 < 1 - C / (eta * L) := by grind
      have hmul : 0 < (eta * L) * (1 - C / (eta * L)) := Rat.mul_pos heL hpos
      have heq2 : (eta * L) * (1 - C / (eta * L)) = eta * L - C := by rw [Rat.div_def]; grind
      rw [heq2] at hmul; grind
    have hle1 : C / (eta * L) ≤ 1 := rat_le_one_of_le heL (by grind)
    have hmin : min 1 (C / (eta * L)) = C / (eta * L) := by
      simp only [min]; split <;> grind
    rw [hmin] at heq
    have hi_sub := Rat.mul_inv_cancel (eta * L - C) (by grind)
    have hcross : C * (C_FP + L_FN) = C_FP * (eta * L) := by
      have : (eta * L) * (C_FP + L_FN) * (C / (eta * L)) =
          (eta * L) * (C_FP + L_FN) * (C_FP / (C_FP + L_FN)) := by rw [heq]
      rw [Rat.div_def, Rat.div_def] at this; grind
    refine ⟨hCL, ?_⟩; rw [Rat.div_def, Rat.div_def]; grind
  · rintro ⟨hCL, hratio⟩
    have hle1 : C / (eta * L) ≤ 1 := rat_le_one_of_le heL (by grind)
    have hmin : min 1 (C / (eta * L)) = C / (eta * L) := by
      simp only [min]; split <;> grind
    rw [hmin]
    have hi_sub := Rat.mul_inv_cancel (eta * L - C) (by grind)
    have hcross : C_FP * (eta * L - C) = C * L_FN := by
      have : L_FN * (eta * L - C) * (C_FP / L_FN) =
          L_FN * (eta * L - C) * (C / (eta * L - C)) := by rw [hratio]
      rw [Rat.div_def, Rat.div_def] at this; grind
    rw [Rat.div_def, Rat.div_def]; grind

theorem evpi_nonneg {C eta L pi0 : Rat}
    (hC : 0 ≤ C) (heta : 0 ≤ eta) (hL : 0 ≤ L) (hp0 : 0 ≤ pi0) (hp1 : pi0 ≤ 1) :
    0 ≤ evpi C eta L pi0 := by
  unfold evpi
  have heL : 0 ≤ eta * L := Rat.mul_nonneg heta hL
  by_cases h1 : C ≤ pi0 * (eta * L) <;> by_cases h2 : C ≤ eta * L
  · have : 0 ≤ (1 - pi0) * C := Rat.mul_nonneg (by grind) hC
    simp [min, h1, h2]; grind
  · have : 0 ≤ (1 - pi0) * (eta * L) := Rat.mul_nonneg (by grind) heL
    simp [min, h1, h2]; grind
  · have : 0 ≤ pi0 * (eta * L - C) := Rat.mul_nonneg hp0 (by grind)
    simp [min, h1, h2]; grind
  · simp [min, h1, h2]; grind

theorem evpi_boundary_zero {C eta L : Rat} (hC : 0 ≤ C) :
    evpi C eta L 0 = 0 ∧ evpi C eta L 1 = 0 := by
  unfold evpi; constructor
  · simp only [min]; split <;> grind
  · simp only [min]; grind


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
      rw [natCast_succ_rat]; grind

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
    rw [rat_one_sub_div (by grind)]; grind
  have hhi : 0 < 1 - (pT - pC) / pT := by rw [hdiff]; exact rat_div_pos hpC hpT
  exact ⟨hlo, by grind⟩

theorem leeTrimFrac_eq_zero (p : Rat) : leeTrimFrac p p = 0 := by
  unfold leeTrimFrac; rw [Rat.div_def]; grind

theorem leeTrimFrac_complement {pT pC : Rat} (hpT : pT ≠ 0) :
    1 - leeTrimFrac pT pC = pC / pT := by
  unfold leeTrimFrac
  rw [rat_one_sub_div hpT]; grind

theorem leeTrimFrac_monotone {pT1 pT2 pC1 pC2 : Rat}
    (hpC2 : 0 < pC2) (hleC : pC1 ≤ pC2) (hC2T1 : pC2 ≤ pT1) (hleT : pT1 ≤ pT2) :
    leeTrimFrac pT1 pC2 ≤ leeTrimFrac pT2 pC1 := by
  unfold leeTrimFrac
  have hpT1 : 0 < pT1 := by grind
  have hpT2 : 0 < pT2 := by grind
  apply rat_le_of_sub_nonneg
  rw [rat_div_sub_div (by grind) (by grind)]
  have hnum : (pT2 - pC1) * pT1 - (pT1 - pC2) * pT2 =
      pT1 * (pC2 - pC1) + pC2 * (pT2 - pT1) := by grind
  rw [hnum]
  exact rat_div_nonneg
    (Rat.add_nonneg (Rat.mul_nonneg (by grind) (by grind)) (Rat.mul_nonneg (by grind) (by grind)))
    (Rat.mul_nonneg (by grind) (by grind))


/-! ## A.1 #7: Peterson (1976) Fréchet–Hoeffding & Censoring Bounds -/

theorem frechet_hoeffding_bounds {pA pB pAB : Rat}
    (h11 : 0 ≤ pAB) (h10 : 0 ≤ pA - pAB) (h01 : 0 ≤ pB - pAB) (h00 : 0 ≤ 1 - pA - pB + pAB) :
    max 0 (pA + pB - 1) ≤ pAB ∧ pAB ≤ min pA pB := by
  constructor
  · simp only [max]; split <;> grind
  · simp only [min]; split <;> grind

theorem frechet_hoeffding_nonempty {pA pB : Rat}
    (hA0 : 0 ≤ pA) (hA1 : pA ≤ 1) (hB0 : 0 ≤ pB) (hB1 : pB ≤ 1) :
    0 ≤ max 0 (pA + pB - 1) ∧ max 0 (pA + pB - 1) ≤ min pA pB := by
  constructor
  · simp only [max]; split <;> grind
  · simp only [max, min]; split <;> split <;> grind

def censL (n d c : Rat) : Rat := 1 - (d + c) / n
def censU (n d : Rat) : Rat := 1 - d / n

theorem cens_bounds {n d c : Rat} (hn : 0 < n) (hd : 0 ≤ d) (hc : 0 ≤ c) (hdc : d + c ≤ n) :
    0 ≤ censL n d c ∧ censL n d c ≤ censU n d ∧ censU n d ≤ 1 := by
  unfold censL censU
  have hi := Rat.mul_inv_cancel n (by grind)
  have h1 : 1 - (d + c) / n = (n - d - c) / n := by rw [Rat.div_def, Rat.div_def]; grind
  have h2 : (1 - d / n) - (1 - (d + c) / n) = c / n := by
    rw [Rat.div_def, Rat.div_def, Rat.div_def]; grind
  have h3 : 0 ≤ d / n := rat_div_nonneg hd (by grind)
  refine ⟨?_, ?_, ?_⟩
  · rw [h1]; exact rat_div_nonneg (by grind) (by grind)
  · apply rat_le_of_sub_nonneg; rw [h2]; exact rat_div_nonneg hc (by grind)
  · grind

theorem cens_width {n d c : Rat} (hn : n ≠ 0) :
    censU n d - censL n d c = c / n := by
  unfold censU censL
  have hi := Rat.mul_inv_cancel n hn
  rw [Rat.div_def, Rat.div_def, Rat.div_def]; grind

theorem cens_containment {n d c s : Rat} (hn : 0 < n) (hlo : d ≤ s) (hhi : s ≤ d + c) :
    censL n d c ≤ 1 - s / n ∧ 1 - s / n ≤ censU n d := by
  unfold censL censU
  have hi := Rat.mul_inv_cancel n (by grind)
  have h1 : (1 - s / n) - (1 - (d + c) / n) = (d + c - s) / n := by
    rw [Rat.div_def, Rat.div_def, Rat.div_def]; grind
  have h2 : (1 - d / n) - (1 - s / n) = (s - d) / n := by
    rw [Rat.div_def, Rat.div_def, Rat.div_def]; grind
  constructor
  · apply rat_le_of_sub_nonneg; rw [h1]; exact rat_div_nonneg (by grind) (by grind)
  · apply rat_le_of_sub_nonneg; rw [h2]; exact rat_div_nonneg (by grind) (by grind)

/-! ## A.1 #8: Keynes (1921) Evidential Weight V(n) = n / (n + k) -/

def keynesWeight (n k : Rat) : Rat := n / (n + k)

theorem keynesWeight_bounds {n k : Rat} (hn : 0 ≤ n) (hk : 0 < k) :
    0 ≤ keynesWeight n k ∧ keynesWeight n k < 1 := by
  unfold keynesWeight
  have hden : 0 < n + k := by grind
  have hlo : 0 ≤ n / (n + k) := rat_div_nonneg hn (by grind)
  have hdiff : 1 - n / (n + k) = k / (n + k) := by
    rw [rat_one_sub_div (by grind)]; grind
  have hhi : 0 < 1 - n / (n + k) := by rw [hdiff]; exact rat_div_pos hk hden
  exact ⟨hlo, by grind⟩

theorem keynesWeight_zero (k : Rat) : keynesWeight 0 k = 0 := by
  unfold keynesWeight; rw [Rat.div_def]; grind

theorem keynesWeight_complement {n k : Rat} (hne : n + k ≠ 0) :
    1 - keynesWeight n k = k / (n + k) := by
  unfold keynesWeight
  rw [rat_one_sub_div hne]; grind

theorem keynesWeight_mono_n {n1 n2 k : Rat} (hn1 : 0 ≤ n1) (hle : n1 ≤ n2) (hk : 0 < k) :
    keynesWeight n1 k ≤ keynesWeight n2 k := by
  unfold keynesWeight
  have hd1 : 0 < n1 + k := by grind
  have hd2 : 0 < n2 + k := by grind
  apply rat_le_of_sub_nonneg
  rw [rat_div_sub_div (by grind) (by grind)]
  have hnum : n2 * (n1 + k) - n1 * (n2 + k) = k * (n2 - n1) := by grind
  rw [hnum]
  exact rat_div_nonneg (Rat.mul_nonneg (by grind) (by grind)) (Rat.mul_nonneg (by grind) (by grind))

theorem keynesWeight_anti_k {n k1 k2 : Rat} (hn : 0 ≤ n) (hk1 : 0 < k1) (hle : k1 ≤ k2) :
    keynesWeight n k2 ≤ keynesWeight n k1 := by
  unfold keynesWeight
  have hd1 : 0 < n + k1 := by grind
  have hd2 : 0 < n + k2 := by grind
  apply rat_le_of_sub_nonneg
  rw [rat_div_sub_div (by grind) (by grind)]
  have hnum : n * (n + k2) - n * (n + k1) = n * (k2 - k1) := by grind
  rw [hnum]
  exact rat_div_nonneg (Rat.mul_nonneg hn (by grind)) (Rat.mul_nonneg (by grind) (by grind))

/-! ## A.1 #10: Kish–Moulton Additive vs. Product Identity -/

def deffAdd (d1 d2 : Rat) : Rat := d1 + d2 - 1
def deffProd (d1 d2 : Rat) : Rat := d1 * d2
def deffCluster (mTilde rhoI : Rat) : Rat := 1 + (mTilde - 1) * rhoI
def kishDeffList (ws : List Rat) : Rat := (ws.length : Rat) * rSqSum ws / (rSum ws) ^ 2
def mTildeList (ms : List Rat) : Rat := rSqSum ms / rSum ms

theorem deffProd_sub_deffAdd (d1 d2 : Rat) :
    deffProd d1 d2 - deffAdd d1 d2 = (d1 - 1) * (d2 - 1) := by
  unfold deffProd deffAdd; grind

theorem deffAdd_le_deffProd {d1 d2 : Rat} (h1 : 1 ≤ d1) (h2 : 1 ≤ d2) :
    deffAdd d1 d2 ≤ deffProd d1 d2 := by
  apply rat_le_of_sub_nonneg; rw [deffProd_sub_deffAdd]
  exact Rat.mul_nonneg (by grind) (by grind)

theorem deffProd_lt_deffAdd_neg_icc {mTilde rhoI cv2W : Rat}
    (hm : 1 < mTilde) (hrho : rhoI < 0) (hcv : 0 < cv2W) :
    deffProd (deffCluster mTilde rhoI) (1 + cv2W) <
      deffAdd (deffCluster mTilde rhoI) (1 + cv2W) := by
  have hgap : deffAdd (deffCluster mTilde rhoI) (1 + cv2W) -
      deffProd (deffCluster mTilde rhoI) (1 + cv2W) =
      (mTilde - 1) * (-rhoI) * cv2W := by
    unfold deffAdd deffProd deffCluster; grind
  have hpos : 0 < (mTilde - 1) * (-rhoI) * cv2W :=
    Rat.mul_pos (Rat.mul_pos (by grind) (by grind)) hcv
  grind

private theorem rSum_pos_of_pos {xs : List Rat} (hne : xs ≠ []) (hpos : ∀ x ∈ xs, 0 < x) :
    0 < rSum xs := by
  cases xs with
  | nil => contradiction
  | cons x rest =>
    simp only [rSum]
    have hx : 0 < x := hpos x (by simp)
    have hrest : 0 ≤ rSum rest := rSum_nonneg fun y hy => by
      have := hpos y (List.mem_cons_of_mem x hy); grind
    grind

theorem kishDeffList_ge_one {ws : List Rat} (hne : ws ≠ []) (hpos : ∀ w ∈ ws, 0 < w) :
    1 ≤ kishDeffList ws := by
  unfold kishDeffList
  have hs_pos : 0 < rSum ws := rSum_pos_of_pos hne hpos
  have hden_pos : 0 < (rSum ws) ^ 2 := by
    have : (rSum ws) ^ 2 = rSum ws * rSum ws := by grind
    rw [this]; exact Rat.mul_pos hs_pos hs_pos
  have hcs := rSum_sq_le_len_mul_rSqSum ws
  have hdiff : (ws.length : Rat) * rSqSum ws / (rSum ws) ^ 2 - 1 =
      ((ws.length : Rat) * rSqSum ws - (rSum ws) ^ 2) / (rSum ws) ^ 2 := by
    have hi := Rat.mul_inv_cancel ((rSum ws) ^ 2) (by grind)
    rw [Rat.div_def, Rat.div_def]; grind
  apply rat_le_of_sub_nonneg; rw [hdiff]
  exact rat_div_nonneg (by grind) (by grind)

theorem mBar_le_mTildeList {ms : List Rat} (hne : ms ≠ []) (hpos : ∀ m ∈ ms, 0 < m) :
    rSum ms / (ms.length : Rat) ≤ mTildeList ms := by
  unfold mTildeList
  have hlen_pos : 0 < (ms.length : Rat) := by
    cases ms with
    | nil => contradiction
    | cons _ rest =>
      simp only [List.length_cons, natCast_succ_rat]
      have hnn : (0 : Rat) ≤ (rest.length : Rat) := natCast_nonneg_rat rest.length
      grind
  have hs_pos : 0 < rSum ms := rSum_pos_of_pos hne hpos
  have hden_pos : 0 < (ms.length : Rat) * rSum ms := Rat.mul_pos hlen_pos hs_pos
  have hcs := rSum_sq_le_len_mul_rSqSum ms
  have hdiff : rSqSum ms / rSum ms - rSum ms / (ms.length : Rat) =
      ((ms.length : Rat) * rSqSum ms - (rSum ms) ^ 2) / ((ms.length : Rat) * rSum ms) := by
    have hi1 := Rat.mul_inv_cancel (rSum ms) (by grind)
    have hi2 := Rat.mul_inv_cancel (ms.length : Rat) (by grind)
    have hi12 := Rat.mul_inv_cancel ((ms.length : Rat) * rSum ms) (by grind)
    rw [Rat.div_def, Rat.div_def, Rat.div_def]; grind
  apply rat_le_of_sub_nonneg; rw [hdiff]
  exact rat_div_nonneg (by grind) (by grind)


/-! ## A.1 #9: Meng (2018) Finite-Population Squared Identity & n_eff(ρ̄) Monotonicity -/

def popN (ps : List (Rat × Rat)) : Rat := (ps.length : Rat)
def sampN (ps : List (Rat × Rat)) : Rat := rSum (ps.map Prod.fst)
def yBarPop (ps : List (Rat × Rat)) : Rat := rSum (ps.map Prod.snd) / popN ps
def yBarSamp (ps : List (Rat × Rat)) : Rat := rSum (ps.map fun p => p.1 * p.2) / sampN ps
def rBar (ps : List (Rat × Rat)) : Rat := sampN ps / popN ps
def covRY (ps : List (Rat × Rat)) : Rat :=
  rSum (ps.map fun p => (p.1 - rBar ps) * (p.2 - yBarPop ps)) / popN ps
def varR (ps : List (Rat × Rat)) : Rat := rBar ps * (1 - rBar ps)
def varY (ps : List (Rat × Rat)) : Rat :=
  rSqSum (ps.map fun p => p.2 - yBarPop ps) / popN ps

private theorem rSum_cov_expand (ps : List (Rat × Rat)) (a b : Rat) :
    rSum (ps.map fun p => (p.1 - a) * (p.2 - b)) =
      rSum (ps.map fun p => p.1 * p.2) - a * rSum (ps.map Prod.snd) -
        b * rSum (ps.map Prod.fst) + (ps.length : Rat) * (a * b) := by
  induction ps with
  | nil => simp [rSum]; grind
  | cons p ps ih =>
    simp only [List.map_cons, rSum, List.length_cons, natCast_succ_rat, ih]; grind

theorem meng_cov_identity {ps : List (Rat × Rat)}
    (hN : 0 < popN ps) (hn : 0 < sampN ps) :
    covRY ps = rBar ps * (yBarSamp ps - yBarPop ps) := by
  unfold covRY rBar yBarSamp yBarPop
  rw [rSum_cov_expand]
  have hiN := Rat.mul_inv_cancel (popN ps) (by grind)
  have hin := Rat.mul_inv_cancel (sampN ps) (by grind)
  unfold popN at hiN ⊢
  unfold sampN at hin ⊢
  rw [Rat.div_def, Rat.div_def, Rat.div_def, Rat.div_def]
  grind

private theorem rSqSum_fst_eq_rSum_of_bin {ps : List (Rat × Rat)}
    (hbin : ∀ p ∈ ps, p.1 = 0 ∨ p.1 = 1) :
    rSqSum (ps.map Prod.fst) = rSum (ps.map Prod.fst) := by
  induction ps with
  | nil => rfl
  | cons p ps ih =>
    simp only [List.map_cons, rSqSum, rSum]
    have hp := hbin p (by simp)
    have hrest := ih fun q hq => hbin q (List.mem_cons_of_mem p hq)
    rcases hp with h0 | h1
    · rw [h0, hrest]; grind
    · rw [h1, hrest]; grind

private theorem rSqSum_r_sub_rBar {ps : List (Rat × Rat)}
    (hbin : ∀ p ∈ ps, p.1 = 0 ∨ p.1 = 1) (hN : 0 < popN ps) :
    rSqSum (ps.map fun p => p.1 - rBar ps) = popN ps * varR ps := by
  have hmap : (ps.map fun p => p.1 - rBar ps) = (ps.map Prod.fst).map (· - rBar ps) := by
    induction ps with | nil => rfl | cons _ _ _ => simp
  rw [hmap, rSqSum_sub_const, rSqSum_fst_eq_rSum_of_bin hbin, List.length_map]
  unfold varR rBar popN sampN
  have hiN := Rat.mul_inv_cancel (ps.length : Rat) (by unfold popN at hN; grind)
  rw [Rat.div_def]; grind

theorem meng_corr_sq_le_one {ps : List (Rat × Rat)}
    (hbin : ∀ p ∈ ps, p.1 = 0 ∨ p.1 = 1) (hN : 0 < popN ps) :
    (covRY ps) ^ 2 ≤ varR ps * varY ps := by
  let qs : List (Rat × Rat) := ps.map fun p => (p.1 - rBar ps, p.2 - yBarPop ps)
  have hcs := cauchy_schwarz_pairs qs
  have hdot : rSum (qs.map fun q => q.1 * q.2) = popN ps * covRY ps := by
    have hmap : qs.map (fun q => q.1 * q.2) =
        ps.map (fun p => (p.1 - rBar ps) * (p.2 - yBarPop ps)) := by
      induction ps with | nil => rfl | cons _ _ _ => simp [qs]
    rw [hmap]; unfold covRY
    have hiN := Rat.mul_inv_cancel (popN ps) (by grind)
    rw [Rat.div_def]; grind
  have hfst : rSqSum (qs.map Prod.fst) = popN ps * varR ps := by
    have hmap : qs.map Prod.fst = ps.map (fun p => p.1 - rBar ps) := by
      induction ps with | nil => rfl | cons _ _ _ => simp [qs]
    rw [hmap, rSqSum_r_sub_rBar hbin hN]
  have hsnd : rSqSum (qs.map Prod.snd) = popN ps * varY ps := by
    have hmap : qs.map Prod.snd = ps.map (fun p => p.2 - yBarPop ps) := by
      induction ps with | nil => rfl | cons _ _ _ => simp [qs]
    rw [hmap]; unfold varY
    have hiN := Rat.mul_inv_cancel (popN ps) (by grind)
    rw [Rat.div_def]; grind
  rw [hdot, hfst, hsnd] at hcs
  have hN2 : 0 < popN ps * popN ps := Rat.mul_pos hN hN
  apply rat_le_of_sub_nonneg
  have hmul : 0 ≤ (popN ps * popN ps) * (varR ps * varY ps - (covRY ps) ^ 2) := by
    have heq : (popN ps * popN ps) * (varR ps * varY ps - (covRY ps) ^ 2) =
        (popN ps * varR ps) * (popN ps * varY ps) - (popN ps * covRY ps) ^ 2 := by grind
    rw [heq]; grind
  exact rat_nonneg_of_mul_pos hN2 hmul

theorem meng_sq_identity_cleared {ps : List (Rat × Rat)}
    (hN : 0 < popN ps) (hn : 0 < sampN ps) :
    (yBarSamp ps - yBarPop ps) ^ 2 * varR ps =
      (covRY ps) ^ 2 * ((popN ps - sampN ps) / sampN ps) := by
  rw [meng_cov_identity hN hn]
  unfold varR rBar
  have hiN := Rat.mul_inv_cancel (popN ps) (by grind)
  have hin := Rat.mul_inv_cancel (sampN ps) (by grind)
  rw [Rat.div_def, Rat.div_def]; grind

theorem meng_sq_identity {ps : List (Rat × Rat)}
    (hN : 0 < popN ps) (hn : 0 < sampN ps) (hlt : sampN ps < popN ps) (hvy : varY ps ≠ 0) :
    (yBarSamp ps - yBarPop ps) ^ 2 =
      ((covRY ps) ^ 2 / (varR ps * varY ps)) * ((popN ps - sampN ps) / sampN ps) * varY ps := by
  have hvr : varR ps ≠ 0 := by
    unfold varR rBar
    have h1 : 0 < sampN ps / popN ps := rat_div_pos hn hN
    have h2 : 0 < 1 - sampN ps / popN ps := by
      have hiN := Rat.mul_inv_cancel (popN ps) (by grind)
      have : 1 - sampN ps / popN ps = (popN ps - sampN ps) / popN ps := by
        rw [Rat.div_def, Rat.div_def]; grind
      rw [this]; exact rat_div_pos (by grind) hN
    have := Rat.mul_pos h1 h2; grind
  have hcl := meng_sq_identity_cleared hN hn
  have hivr := Rat.mul_inv_cancel (varR ps) hvr
  have hivy := Rat.mul_inv_cancel (varY ps) hvy
  have hivry := Rat.mul_inv_cancel (varR ps * varY ps) (by
    intro h; have := Rat.mul_eq_zero.mp h; rcases this with h1 | h2 <;> contradiction)
  rw [Rat.div_def, Rat.div_def]
  have hi1 : (yBarSamp ps - yBarPop ps) ^ 2 * (varR ps * (varR ps)⁻¹) =
      (yBarSamp ps - yBarPop ps) ^ 2 := by rw [hivr]; grind
  grind

def nEffMeng (nEffVar f rhoBar : Rat) : Rat :=
  1 / (1 / nEffVar + ((1 - f) / f) * rhoBar ^ 2)

theorem nEffMeng_pos_le {nEffVar f rhoBar : Rat}
    (hn : 0 < nEffVar) (hf0 : 0 < f) (hf1 : f ≤ 1) :
    0 < nEffMeng nEffVar f rhoBar ∧ nEffMeng nEffVar f rhoBar ≤ nEffVar := by
  unfold nEffMeng
  have h1n : 0 < 1 / nEffVar := rat_div_pos (by decide) hn
  have hbias : 0 ≤ ((1 - f) / f) * rhoBar ^ 2 :=
    Rat.mul_nonneg (rat_div_nonneg (by grind) (by grind)) (rat_pow2_nonneg rhoBar)
  have hden : 0 < 1 / nEffVar + ((1 - f) / f) * rhoBar ^ 2 := by grind
  have hi_n := Rat.mul_inv_cancel nEffVar (by grind)
  have hi_d := Rat.mul_inv_cancel (1 / nEffVar + ((1 - f) / f) * rhoBar ^ 2) (by grind)
  refine ⟨rat_div_pos (by decide) hden, ?_⟩
  apply rat_le_of_sub_nonneg
  have hmul : 0 ≤ (1 / nEffVar + ((1 - f) / f) * rhoBar ^ 2) *
      (nEffVar - 1 / (1 / nEffVar + ((1 - f) / f) * rhoBar ^ 2)) := by
    have heq : (1 / nEffVar + ((1 - f) / f) * rhoBar ^ 2) *
        (nEffVar - 1 / (1 / nEffVar + ((1 - f) / f) * rhoBar ^ 2)) =
        nEffVar * (((1 - f) / f) * rhoBar ^ 2) := by
      rw [Rat.div_def, Rat.div_def]; grind
    rw [heq]; exact Rat.mul_nonneg (by grind) hbias
  exact rat_nonneg_of_mul_pos hden hmul

theorem nEffMeng_anti_rho {nEffVar f rho1 rho2 : Rat}
    (hn : 0 < nEffVar) (hf0 : 0 < f) (hf1 : f ≤ 1) (hr1 : 0 ≤ rho1) (hle : rho1 ≤ rho2) :
    nEffMeng nEffVar f rho2 ≤ nEffMeng nEffVar f rho1 := by
  unfold nEffMeng
  have h1n : 0 < 1 / nEffVar := rat_div_pos (by decide) hn
  have hb1 : 0 ≤ ((1 - f) / f) * rho1 ^ 2 :=
    Rat.mul_nonneg (rat_div_nonneg (by grind) (by grind)) (rat_pow2_nonneg rho1)
  have hb2 : 0 ≤ ((1 - f) / f) * rho2 ^ 2 :=
    Rat.mul_nonneg (rat_div_nonneg (by grind) (by grind)) (rat_pow2_nonneg rho2)
  have hd1 : 0 < 1 / nEffVar + ((1 - f) / f) * rho1 ^ 2 := by grind
  have hd2 : 0 < 1 / nEffVar + ((1 - f) / f) * rho2 ^ 2 := by grind
  have hsq : 0 ≤ rho2 ^ 2 - rho1 ^ 2 := by
    have : rho2 ^ 2 - rho1 ^ 2 = (rho2 - rho1) * (rho2 + rho1) := by grind
    rw [this]; exact Rat.mul_nonneg (by grind) (by grind)
  have hgap : 0 ≤ ((1 - f) / f) * (rho2 ^ 2 - rho1 ^ 2) :=
    Rat.mul_nonneg (rat_div_nonneg (by grind) (by grind)) hsq
  have hid1 := Rat.mul_inv_cancel (1 / nEffVar + ((1 - f) / f) * rho1 ^ 2) (by grind)
  have hid2 := Rat.mul_inv_cancel (1 / nEffVar + ((1 - f) / f) * rho2 ^ 2) (by grind)
  apply rat_le_of_sub_nonneg
  have hmul : 0 ≤ ((1 / nEffVar + ((1 - f) / f) * rho1 ^ 2) *
      (1 / nEffVar + ((1 - f) / f) * rho2 ^ 2)) *
      (1 / (1 / nEffVar + ((1 - f) / f) * rho1 ^ 2) -
        1 / (1 / nEffVar + ((1 - f) / f) * rho2 ^ 2)) := by
    have heq : ((1 / nEffVar + ((1 - f) / f) * rho1 ^ 2) *
        (1 / nEffVar + ((1 - f) / f) * rho2 ^ 2)) *
        (1 / (1 / nEffVar + ((1 - f) / f) * rho1 ^ 2) -
          1 / (1 / nEffVar + ((1 - f) / f) * rho2 ^ 2)) =
        ((1 - f) / f) * (rho2 ^ 2 - rho1 ^ 2) := by
      rw [Rat.div_def, Rat.div_def]; grind
    rw [heq]; exact hgap
  exact rat_nonneg_of_mul_pos (Rat.mul_pos hd1 hd2) hmul

theorem nEffMeng_boundary {nEffVar f rhoBar : Rat} (hn : nEffVar ≠ 0) :
    nEffMeng nEffVar 1 rhoBar = nEffVar ∧ nEffMeng nEffVar f 0 = nEffVar := by
  unfold nEffMeng
  have hi := Rat.mul_inv_cancel nEffVar hn
  constructor
  · have h1 : (1 - (1 : Rat)) / 1 = 0 := by rw [Rat.div_def]; grind
    rw [h1]; rw [Rat.div_def, Rat.div_def]; grind
  · have h0 : (0 : Rat) ^ 2 = 0 := by grind
    rw [h0]; rw [Rat.div_def, Rat.div_def]; grind

end Stochology.AlgebraFilter1
