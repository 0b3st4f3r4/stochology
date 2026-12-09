import Stochology.Basic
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
    have hinv := Rat.mul_inv_cancel (p * lr + (1 - p)) (by grind)
    rw [Rat.div_def, Rat.div_def]; grind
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
    simp only [List.length_cons, rSum]
    have hx : eps ≤ x := h x (by simp)
    have hxs := ih fun q hq => h q (List.mem_cons_of_mem x hq)
    have hc : ((xs.length + 1 : Nat) : Rat) = (xs.length : Rat) + 1 := by grind
    rw [hc]; grind

private theorem rSum_ge_mem_add_rest {ps : List Rat} {eps p : Rat}
    (hfloor : ∀ q ∈ ps, eps ≤ q) (hp : p ∈ ps) :
    p + ((ps.length : Rat) - 1) * eps ≤ rSum ps := by
  induction ps with
  | nil => simp at hp
  | cons x xs ih =>
    simp only [List.mem_cons, List.length_cons, rSum] at hp ⊢
    have hc : ((xs.length + 1 : Nat) : Rat) = (xs.length : Rat) + 1 := by grind
    rw [hc]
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

private theorem rat_le_one_of_le {a b : Rat} (hb : 0 < b) (hab : a ≤ b) : a / b ≤ 1 := by
  have hdiff : 1 - a / b = (b - a) / b := by
    have hi := Rat.mul_inv_cancel b (by grind)
    rw [Rat.div_def, Rat.div_def]; grind
  have hnn : 0 ≤ 1 - a / b := by rw [hdiff]; exact rat_div_nonneg (by grind) (by grind)
  grind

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

end Stochology.AlgebraFilter1
