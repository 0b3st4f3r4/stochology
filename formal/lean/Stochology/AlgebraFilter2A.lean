import Stochology.Basic
import Stochology.RatAlgebra

namespace Stochology.AlgebraFilter2

/-! # Filter II Rational Algebra — Part A (Appendix A.2 #14)
Itô/Kelly quadratic growth optimality and epistemic shrinkage monotonicity. -/

def kellyGrowth (μ σ2 f : Rat) : Rat :=
  μ * f - (1 / 2 : Rat) * σ2 * (f * f)

def itoTimeGrowth (r μ σ2 f : Rat) : Rat :=
  r + f * (μ - r) - (1 / 2 : Rat) * σ2 * (f * f)

theorem itoTimeGrowth_eq_add_kelly (r μ σ2 f : Rat) :
    itoTimeGrowth r μ σ2 f = r + kellyGrowth (μ - r) σ2 f := by
  unfold itoTimeGrowth kellyGrowth
  grind

theorem kelly_peak_diff (μ σ2 f : Rat) (hσ : σ2 ≠ 0) :
    kellyGrowth μ σ2 (μ / σ2) - kellyGrowth μ σ2 f =
      (1 / 2 : Rat) * σ2 * ((f - μ / σ2) * (f - μ / σ2)) := by
  unfold kellyGrowth
  have hdiv : (μ / σ2) * σ2 = μ := Rat.div_mul_cancel hσ
  have ha : σ2 * ((μ / σ2) * (μ / σ2)) = μ * (μ / σ2) := by
    calc σ2 * ((μ / σ2) * (μ / σ2))
        = ((μ / σ2) * σ2) * (μ / σ2) := by grind
      _ = μ * (μ / σ2) := by rw [hdiv]
  have hb : σ2 * (f * (μ / σ2)) = f * μ := by
    calc σ2 * (f * (μ / σ2)) = f * ((μ / σ2) * σ2) := by grind
      _ = f * μ := by rw [hdiv]
  have h1 : μ * (μ / σ2) - (1 / 2 : Rat) * σ2 * ((μ / σ2) * (μ / σ2)) =
      (1 / 2 : Rat) * μ * (μ / σ2) := by
    have hassoc : (1 / 2 : Rat) * σ2 * ((μ / σ2) * (μ / σ2)) =
        (1 / 2 : Rat) * (σ2 * ((μ / σ2) * (μ / σ2))) := by grind
    rw [hassoc, ha]; grind
  have h2 : σ2 * ((f - μ / σ2) * (f - μ / σ2)) =
      σ2 * (f * f) - 2 * μ * f + μ * (μ / σ2) := by
    have hmul : σ2 * ((f - μ / σ2) * (f - μ / σ2)) =
        σ2 * (f * f) - 2 * (σ2 * (f * (μ / σ2))) + σ2 * ((μ / σ2) * (μ / σ2)) := by grind
    rw [hmul, hb, ha]; grind
  have h3 : (1 / 2 : Rat) * σ2 * ((f - μ / σ2) * (f - μ / σ2)) =
      (1 / 2 : Rat) * (σ2 * ((f - μ / σ2) * (f - μ / σ2))) := by grind
  rw [h1, h3, h2]
  grind

theorem kelly_optimal (μ σ2 f : Rat) (hσ : 0 < σ2) :
    kellyGrowth μ σ2 f ≤ kellyGrowth μ σ2 (μ / σ2) := by
  apply rat_le_of_sub_nonneg
  rw [kelly_peak_diff μ σ2 f (by grind)]
  exact Rat.mul_nonneg (Rat.mul_nonneg (by grind) (by grind)) (rat_sq_nonneg _)

theorem kelly_strict_suboptimal (μ σ2 f : Rat) (hσ : 0 < σ2) (hne : f ≠ μ / σ2) :
    kellyGrowth μ σ2 f < kellyGrowth μ σ2 (μ / σ2) := by
  have hdiff_pos : 0 < kellyGrowth μ σ2 (μ / σ2) - kellyGrowth μ σ2 f := by
    rw [kelly_peak_diff μ σ2 f (by grind)]
    have hsq_pos : 0 < (f - μ / σ2) * (f - μ / σ2) := by
      rcases @Rat.le_total 0 (f - μ / σ2) with h | h
      · exact Rat.mul_pos (by grind) (by grind)
      · have heq : (f - μ / σ2) * (f - μ / σ2) = (-(f - μ / σ2)) * (-(f - μ / σ2)) := by grind
        rw [heq]; exact Rat.mul_pos (by grind) (by grind)
    exact Rat.mul_pos (Rat.mul_pos (by grind) hσ) hsq_pos
  grind

theorem itoTimeGrowth_optimal (r μ σ2 f : Rat) (hσ : 0 < σ2) :
    itoTimeGrowth r μ σ2 f ≤ itoTimeGrowth r μ σ2 ((μ - r) / σ2) := by
  rw [itoTimeGrowth_eq_add_kelly, itoTimeGrowth_eq_add_kelly]
  have h := kelly_optimal (μ - r) σ2 f hσ
  grind

theorem itoTimeGrowth_double_breakeven (r μ σ2 : Rat) (hσ : σ2 ≠ 0) :
    itoTimeGrowth r μ σ2 (2 * ((μ - r) / σ2)) = r := by
  rw [itoTimeGrowth_eq_add_kelly]
  unfold kellyGrowth
  have hdiv : ((μ - r) / σ2) * σ2 = μ - r := Rat.div_mul_cancel hσ
  have h1 : σ2 * ((2 * ((μ - r) / σ2)) * (2 * ((μ - r) / σ2))) =
      4 * (μ - r) * ((μ - r) / σ2) := by
    calc σ2 * ((2 * ((μ - r) / σ2)) * (2 * ((μ - r) / σ2)))
        = 4 * (((μ - r) / σ2) * σ2) * ((μ - r) / σ2) := by grind
      _ = 4 * (μ - r) * ((μ - r) / σ2) := by rw [hdiv]
  have h2 : (1 / 2 : Rat) * σ2 * ((2 * ((μ - r) / σ2)) * (2 * ((μ - r) / σ2))) =
      (1 / 2 : Rat) * (σ2 * ((2 * ((μ - r) / σ2)) * (2 * ((μ - r) / σ2)))) := by grind
  rw [h2, h1]
  grind

def epistemicShrinkage (nEff c : Rat) : Rat :=
  nEff / (nEff + c)

private theorem rat_mul_div_cancel (a b : Rat) (hb : b ≠ 0) : b * (a / b) = a := by
  rw [Rat.mul_comm, Rat.div_mul_cancel hb]

private theorem rat_eq_of_mul_nz (d x y : Rat) (hd : d ≠ 0) (hx : d * x = d * y) : x = y := by
  have hz : d * (x - y) = 0 := by
    have : d * (x - y) = d * x - d * y := by grind
    rw [this, hx]; grind
  rcases Rat.mul_eq_zero.mp hz with h0 | h0
  · exfalso; exact hd h0
  · grind

theorem epistemicShrinkage_eq_inv (nEff : Rat) (hn : 0 < nEff) :
    epistemicShrinkage nEff 1 = 1 / (1 + 1 / nEff) := by
  unfold epistemicShrinkage
  have h1 : nEff * (1 + 1 / nEff) = nEff + 1 := by
    have hmul : nEff * (1 + 1 / nEff) = nEff + nEff * (1 / nEff) := by grind
    rw [hmul, rat_mul_div_cancel 1 nEff (by grind)]
  have hnz : 1 + 1 / nEff ≠ 0 := by
    have hp : 0 < 1 / nEff := rat_div_pos (by grind) hn
    grind
  have h2 : (nEff + 1) * (1 / (1 + 1 / nEff)) = nEff := by
    calc (nEff + 1) * (1 / (1 + 1 / nEff))
        = (nEff * (1 + 1 / nEff)) * (1 / (1 + 1 / nEff)) := by rw [h1]
      _ = nEff * ((1 + 1 / nEff) * (1 / (1 + 1 / nEff))) := by grind
      _ = nEff * 1 := by rw [rat_mul_div_cancel 1 (1 + 1 / nEff) hnz]
      _ = nEff := by grind
  have h3 : (nEff + 1) * (nEff / (nEff + 1)) = nEff :=
    rat_mul_div_cancel nEff (nEff + 1) (by grind)
  exact rat_eq_of_mul_nz (nEff + 1) _ _ (by grind) (by rw [h3, h2])

theorem epistemicShrinkage_pos (nEff c : Rat) (hn : 0 < nEff) (hc : 0 ≤ c) :
    0 < epistemicShrinkage nEff c :=
  rat_div_pos hn (by grind)

theorem epistemicShrinkage_lt_one (nEff c : Rat) (hn : 0 ≤ nEff) (hc : 0 < c) :
    epistemicShrinkage nEff c < 1 := by
  unfold epistemicShrinkage
  have hden : 0 < nEff + c := by grind
  have hdiff : 1 - nEff / (nEff + c) = c / (nEff + c) := by
    have h1 : (nEff + c) * (1 - nEff / (nEff + c)) = c := by
      have hsub : (nEff + c) * (1 - nEff / (nEff + c)) =
          (nEff + c) - (nEff + c) * (nEff / (nEff + c)) := by grind
      rw [hsub, rat_mul_div_cancel nEff (nEff + c) (by grind)]; grind
    have h2 : (nEff + c) * (c / (nEff + c)) = c :=
      rat_mul_div_cancel c (nEff + c) (by grind)
    exact rat_eq_of_mul_nz (nEff + c) _ _ (by grind) (by rw [h1, h2])
  have hpos : 0 < c / (nEff + c) := rat_div_pos hc hden
  grind

theorem epistemicShrinkage_diff (n1 n2 c : Rat) (hn1 : n1 + c ≠ 0) (hn2 : n2 + c ≠ 0) :
    epistemicShrinkage n2 c - epistemicShrinkage n1 c =
      (c * (n2 - n1)) / ((n1 + c) * (n2 + c)) := by
  unfold epistemicShrinkage
  have hd : (n1 + c) * (n2 + c) ≠ 0 := by
    intro h; rcases Rat.mul_eq_zero.mp h with h0 | h0 <;> contradiction
  have hL : ((n1 + c) * (n2 + c)) * (n2 / (n2 + c) - n1 / (n1 + c)) = c * (n2 - n1) := by
    calc ((n1 + c) * (n2 + c)) * (n2 / (n2 + c) - n1 / (n1 + c))
        = (n1 + c) * ((n2 + c) * (n2 / (n2 + c))) - (n2 + c) * ((n1 + c) * (n1 / (n1 + c))) := by grind
      _ = (n1 + c) * n2 - (n2 + c) * n1 := by
          rw [rat_mul_div_cancel n2 (n2 + c) hn2, rat_mul_div_cancel n1 (n1 + c) hn1]
      _ = c * (n2 - n1) := by grind
  have hR : ((n1 + c) * (n2 + c)) * ((c * (n2 - n1)) / ((n1 + c) * (n2 + c))) = c * (n2 - n1) :=
    rat_mul_div_cancel (c * (n2 - n1)) ((n1 + c) * (n2 + c)) hd
  exact rat_eq_of_mul_nz ((n1 + c) * (n2 + c)) _ _ hd (by rw [hL, hR])

theorem epistemicShrinkage_mono_nEff (n1 n2 c : Rat)
    (hn1 : 0 ≤ n1) (hle : n1 ≤ n2) (hc : 0 < c) :
    epistemicShrinkage n1 c ≤ epistemicShrinkage n2 c := by
  apply rat_le_of_sub_nonneg
  rw [epistemicShrinkage_diff n1 n2 c (by grind) (by grind)]
  exact rat_div_nonneg (Rat.mul_nonneg (by grind) (by grind))
    (Rat.mul_nonneg (by grind) (by grind))

theorem epistemicShrinkage_strictMono_nEff (n1 n2 c : Rat)
    (hn1 : 0 ≤ n1) (hlt : n1 < n2) (hc : 0 < c) :
    epistemicShrinkage n1 c < epistemicShrinkage n2 c := by
  have hpos : 0 < epistemicShrinkage n2 c - epistemicShrinkage n1 c := by
    rw [epistemicShrinkage_diff n1 n2 c (by grind) (by grind)]
    exact rat_div_pos (Rat.mul_pos hc (by grind)) (Rat.mul_pos (by grind) (by grind))
  grind

def epistemicKelly (nEff c μHat r σ2 : Rat) : Rat :=
  epistemicShrinkage nEff c * ((μHat - r) / σ2)

theorem epistemicKelly_bounds (nEff c μHat r σ2 : Rat)
    (hn : 0 < nEff) (hc : 0 < c) (hσ : 0 < σ2) (hμ : r < μHat) :
    0 < epistemicKelly nEff c μHat r σ2 ∧ epistemicKelly nEff c μHat r σ2 < (μHat - r) / σ2 := by
  have hk_pos : 0 < epistemicShrinkage nEff c := epistemicShrinkage_pos nEff c hn (by grind)
  have hk_lt : epistemicShrinkage nEff c < 1 := epistemicShrinkage_lt_one nEff c (by grind) hc
  have hf_pos : 0 < (μHat - r) / σ2 := rat_div_pos (by grind) hσ
  have hgap : (μHat - r) / σ2 - epistemicKelly nEff c μHat r σ2 =
      (1 - epistemicShrinkage nEff c) * ((μHat - r) / σ2) := by
    unfold epistemicKelly; grind
  have hgap_pos : 0 < (μHat - r) / σ2 - epistemicKelly nEff c μHat r σ2 := by
    rw [hgap]; exact Rat.mul_pos (by grind) hf_pos
  exact ⟨Rat.mul_pos hk_pos hf_pos, by grind⟩

end Stochology.AlgebraFilter2
