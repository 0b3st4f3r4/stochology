module

public import Mathlib.Analysis.Calculus.MeanValue
public import Mathlib.Analysis.SpecialFunctions.Log.Deriv

/-!
# Binary Scalar Pinsker Inequality

Proves the 1-dimensional binary Pinsker inequality:
`2 * (u - v)^2 ≤ u * log (u / v) + (1 - u) * log ((1 - u) / (1 - v))`
for `0 < v ≤ u ≤ 1` via derivative monotonicity (`antitoneOn_of_hasDerivWithinAt_nonpos`).
-/

@[expose] public section

namespace StochologyMathlib.Stochastic

open Real

/-- Binary Pinsker inequality for `0 < v ≤ u < 1`. -/
lemma binary_pinsker_open {u v : ℝ} (hv0 : 0 < v) (hvu : v ≤ u) (hu1 : u < 1) :
    2 * (u - v) ^ 2 ≤ u * Real.log (u / v) + (1 - u) * Real.log ((1 - u) / (1 - v)) := by
  let g : ℝ → ℝ := fun t =>
    u * Real.log (u / t) + (1 - u) * Real.log ((1 - u) / (1 - t)) - 2 * (u - t) ^ 2
  have hu0 : 0 < u := lt_of_lt_of_le hv0 hvu
  have h1u0 : 0 < 1 - u := sub_pos.mpr hu1
  have hcont : ContinuousOn g (Set.Icc v u) := by
    intro t ht
    have ht0 : t ≠ 0 := ne_of_gt (lt_of_lt_of_le hv0 ht.1)
    have h1t : 1 - t ≠ 0 := ne_of_gt (sub_pos.mpr (lt_of_le_of_lt ht.2 hu1))
    refine ContinuousAt.continuousWithinAt ?_
    exact (((continuousAt_const.mul ((continuousAt_const.div continuousAt_id ht0).log
      (div_ne_zero (ne_of_gt hu0) ht0))).add
      (continuousAt_const.mul ((continuousAt_const.div (continuousAt_const.sub continuousAt_id)
        h1t).log (div_ne_zero (ne_of_gt h1u0) h1t)))).sub
      (continuousAt_const.mul ((continuousAt_const.sub continuousAt_id).pow 2)))
  have hderiv : ∀ t ∈ interior (Set.Icc v u),
      HasDerivWithinAt g (-u / t + (1 - u) / (1 - t) + 4 * (u - t))
        (interior (Set.Icc v u)) t := by
    intro t ht
    rw [interior_Icc] at ht
    have htpos : 0 < t := lt_trans hv0 ht.1
    have h1tpos : 0 < 1 - t := sub_pos.mpr (lt_trans ht.2 hu1)
    let g₁ : ℝ → ℝ := fun y =>
      u * (Real.log u - Real.log y) + (1 - u) * (Real.log (1 - u) - Real.log (1 - y)) -
        2 * (u - y) ^ 2
    have h1 : HasDerivAt (fun y => Real.log u - Real.log y) (-t⁻¹) t := by
      convert (hasDerivAt_const t (Real.log u)).fun_sub (hasDerivAt_log (ne_of_gt htpos)) using 1
      ring
    have hsub1 : HasDerivAt (fun y : ℝ => 1 - y) (-1) t := by
      convert (hasDerivAt_const t (1 : ℝ)).fun_sub (hasDerivAt_id' t) using 1
      ring
    have h2 : HasDerivAt (fun y => Real.log (1 - u) - Real.log (1 - y)) ((1 - t)⁻¹) t := by
      have hlog := hsub1.log (ne_of_gt h1tpos)
      convert (hasDerivAt_const t (Real.log (1 - u))).fun_sub hlog using 1
      ring
    have hsubu : HasDerivAt (fun y : ℝ => u - y) (-1) t := by
      convert (hasDerivAt_const t u).fun_sub (hasDerivAt_id' t) using 1
      ring
    have h3 : HasDerivAt (fun y => (2 : ℝ) * (u - y) ^ 2) (-(4 * (u - t))) t := by
      convert ((hsubu.fun_pow 2).const_mul (2 : ℝ)) using 1
      ring
    have hd : HasDerivAt g₁ (-u / t + (1 - u) / (1 - t) + 4 * (u - t)) t := by
      convert ((h1.const_mul u).fun_add (h2.const_mul (1 - u))).fun_sub h3 using 1
      ring
    have heq : g₁ =ᶠ[nhds t] g := by
      filter_upwards [Ioo_mem_nhds ht.1 ht.2] with y hy
      have hy0 : 0 < y := lt_trans hv0 hy.1
      have h1y0 : 0 < 1 - y := sub_pos.mpr (lt_trans hy.2 hu1)
      simp only [g, g₁, Real.log_div (ne_of_gt hu0) (ne_of_gt hy0),
        Real.log_div (ne_of_gt h1u0) (ne_of_gt h1y0)]
    exact (hd.congr_of_eventuallyEq heq.symm).hasDerivWithinAt
  have hnonpos : ∀ t ∈ interior (Set.Icc v u), -u / t + (1 - u) / (1 - t) + 4 * (u - t) ≤ 0 := by
    intro t ht
    rw [interior_Icc] at ht
    have htpos : 0 < t := lt_trans hv0 ht.1
    have h1tpos : 0 < 1 - t := sub_pos.mpr (lt_trans ht.2 hu1)
    have hprod : 4 * (t * (1 - t)) ≤ 1 := by nlinarith [sq_nonneg (1 - 2 * t)]
    have hnum : (u - t) * (4 * (t * (1 - t)) - 1) ≤ 0 :=
      mul_nonpos_of_nonneg_of_nonpos (sub_nonneg.mpr (le_of_lt ht.2)) (sub_nonpos.mpr hprod)
    have hid : -u / t + (1 - u) / (1 - t) + 4 * (u - t) =
        ((u - t) * (4 * (t * (1 - t)) - 1)) / (t * (1 - t)) := by field_simp; ring
    rw [hid]
    exact div_nonpos_of_nonpos_of_nonneg hnum (le_of_lt (mul_pos htpos h1tpos))
  have hant := antitoneOn_of_hasDerivWithinAt_nonpos (convex_Icc v u) hcont hderiv hnonpos
  have hge : g u ≤ g v := hant ⟨le_rfl, hvu⟩ ⟨hvu, le_rfl⟩ hvu
  have hgu : g u = 0 := by simp [g, div_self (ne_of_gt hu0), div_self (ne_of_gt h1u0)]
  rw [hgu] at hge
  exact sub_nonneg.mp hge

/-- Binary Pinsker inequality for `0 < v ≤ 1` when `u = 1`. -/
lemma binary_pinsker_one {v : ℝ} (hv0 : 0 < v) (hv1 : v ≤ 1) :
    2 * (1 - v) ^ 2 ≤ Real.log (1 / v) := by
  let h : ℝ → ℝ := fun t => Real.log (1 / t) - 2 * (1 - t) ^ 2
  have hcont : ContinuousOn h (Set.Icc v 1) := by
    intro t ht
    have ht0 : t ≠ 0 := ne_of_gt (lt_of_lt_of_le hv0 ht.1)
    refine ContinuousAt.continuousWithinAt ?_
    exact ((continuousAt_const.div continuousAt_id ht0).log (div_ne_zero one_ne_zero ht0)).sub
      (continuousAt_const.mul ((continuousAt_const.sub continuousAt_id).pow 2))
  have hderiv : ∀ t ∈ interior (Set.Icc v 1),
      HasDerivWithinAt h (-1 / t + 4 * (1 - t)) (interior (Set.Icc v 1)) t := by
    intro t ht
    rw [interior_Icc] at ht
    have htpos : 0 < t := lt_trans hv0 ht.1
    let h₁ : ℝ → ℝ := fun y => -Real.log y - 2 * (1 - y) ^ 2
    have hd : HasDerivAt h₁ (-1 / t + 4 * (1 - t)) t := by
      have hd1 : HasDerivAt (fun y : ℝ => -Real.log y) (-t⁻¹) t :=
        (hasDerivAt_log (ne_of_gt htpos)).neg
      have hsub1 : HasDerivAt (fun y : ℝ => 1 - y) (-1) t := by
        convert (hasDerivAt_const t (1 : ℝ)).fun_sub (hasDerivAt_id' t) using 1
        ring
      have hd2 := (hsub1.fun_pow 2).const_mul (2 : ℝ)
      convert hd1.fun_sub hd2 using 1
      ring
    have heq : h₁ =ᶠ[nhds t] h := by
      filter_upwards [Ioo_mem_nhds ht.1 ht.2] with y _
      simp [h, h₁]
    exact (hd.congr_of_eventuallyEq heq.symm).hasDerivWithinAt
  have hnonpos : ∀ t ∈ interior (Set.Icc v 1), -1 / t + 4 * (1 - t) ≤ 0 := by
    intro t ht
    rw [interior_Icc] at ht
    have htpos : 0 < t := lt_trans hv0 ht.1
    have hid : -1 / t + 4 * (1 - t) = -(1 - 2 * t) ^ 2 / t := by field_simp; ring
    rw [hid]
    exact div_nonpos_of_nonpos_of_nonneg (neg_nonpos.mpr (sq_nonneg _)) (le_of_lt htpos)
  have hant := antitoneOn_of_hasDerivWithinAt_nonpos (convex_Icc v 1) hcont hderiv hnonpos
  have hge : h 1 ≤ h v := hant ⟨le_rfl, hv1⟩ ⟨hv1, le_rfl⟩ hv1
  have hh1 : h 1 = 0 := by simp [h]
  rw [hh1] at hge
  exact sub_nonneg.mp hge

end StochologyMathlib.Stochastic
