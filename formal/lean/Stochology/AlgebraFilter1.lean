import Stochology.Basic
import Stochology.RatAlgebra
import Stochology.AlgebraFilter1A
import Stochology.AlgebraFilter1B
import Stochology.AlgebraFilter1C

namespace Stochology.AlgebraFilter1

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
    simp only [List.map_cons, rSum, List.length_cons, ih]
    have hc : ((ps.length + 1 : Nat) : Rat) = (ps.length : Rat) + 1 := by grind
    rw [hc]; grind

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
