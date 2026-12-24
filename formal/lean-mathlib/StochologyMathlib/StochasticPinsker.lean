module

public import Mathlib.InformationTheory.KullbackLeibler.KLFun
public import Mathlib.Probability.ProbabilityMassFunction.Basic

/-!
# Pinsker's Inequality for Binary and Finite Discrete Distributions

Formalizes the 1-dimensional binary Pinsker inequality (`binary_pinsker_open`,
`binary_pinsker_one`) and finite discrete Pinsker inequality `2 * TV(p, q)^2 ≤ KL(p || q)`
(`finite_pinsker`, `pmf_pinsker`) via `InformationTheory.klFun` convexity onto the Scheffé set.

Scope note: formalized over binary and finite discrete distributions (`Fintype` / `PMF`), leaving
general measurable-space Pinsker via finite-partition supremum outside current scope.
-/

@[expose] public section

namespace StochologyMathlib.Stochastic

open Real Finset InformationTheory

private lemma nonneg_of_antitone_Icc_zero {v u : ℝ} {f f₁ f' : ℝ → ℝ}
    (hvu : v ≤ u) (hcont : ContinuousOn f (Set.Icc v u))
    (hd : ∀ t ∈ Set.Ioo v u, HasDerivAt f₁ (f' t) t)
    (heq : ∀ t ∈ Set.Ioo v u, f₁ =ᶠ[nhds t] f)
    (hnonpos : ∀ t ∈ Set.Ioo v u, f' t ≤ 0) (hfu : f u = 0) : 0 ≤ f v := by
  have hderiv : ∀ t ∈ interior (Set.Icc v u),
      HasDerivWithinAt f (f' t) (interior (Set.Icc v u)) t := by
    intro t ht; rw [interior_Icc] at ht
    exact ((hd t ht).congr_of_eventuallyEq (heq t ht).symm).hasDerivWithinAt
  have hant := antitoneOn_of_hasDerivWithinAt_nonpos (convex_Icc v u) hcont hderiv
    (fun t ht => by rw [interior_Icc] at ht; exact hnonpos t ht)
  have hge := hant ⟨le_rfl, hvu⟩ ⟨hvu, le_rfl⟩ hvu
  rwa [hfu] at hge

/-- Binary Pinsker inequality for `0 < v ≤ u < 1`. -/
lemma binary_pinsker_open {u v : ℝ} (hv0 : 0 < v) (hvu : v ≤ u) (hu1 : u < 1) :
    2 * (u - v) ^ 2 ≤ u * Real.log (u / v) + (1 - u) * Real.log ((1 - u) / (1 - v)) := by
  let g : ℝ → ℝ := fun t =>
    u * Real.log (u / t) + (1 - u) * Real.log ((1 - u) / (1 - t)) - 2 * (u - t) ^ 2
  let g₁ : ℝ → ℝ := fun y =>
    u * (Real.log u - Real.log y) + (1 - u) * (Real.log (1 - u) - Real.log (1 - y)) -
      2 * (u - y) ^ 2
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
  suffices 0 ≤ g v from sub_nonneg.mp this
  refine nonneg_of_antitone_Icc_zero hvu hcont (f₁ := g₁)
    (f' := fun t => -u / t + (1 - u) / (1 - t) + 4 * (u - t)) ?_ ?_ ?_ ?_
  · intro t ht
    have htpos : 0 < t := lt_trans hv0 ht.1
    have h1tpos : 0 < 1 - t := sub_pos.mpr (lt_trans ht.2 hu1)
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
    convert ((h1.const_mul u).fun_add (h2.const_mul (1 - u))).fun_sub h3 using 1
    ring
  · intro t ht
    filter_upwards [Ioo_mem_nhds ht.1 ht.2] with y hy
    have hy0 : 0 < y := lt_trans hv0 hy.1
    have h1y0 : 0 < 1 - y := sub_pos.mpr (lt_trans hy.2 hu1)
    simp only [g, g₁, Real.log_div (ne_of_gt hu0) (ne_of_gt hy0),
      Real.log_div (ne_of_gt h1u0) (ne_of_gt h1y0)]
  · intro t ht
    have htpos : 0 < t := lt_trans hv0 ht.1
    have h1tpos : 0 < 1 - t := sub_pos.mpr (lt_trans ht.2 hu1)
    have hprod : 4 * (t * (1 - t)) ≤ 1 := by nlinarith [sq_nonneg (1 - 2 * t)]
    have hnum : (u - t) * (4 * (t * (1 - t)) - 1) ≤ 0 :=
      mul_nonpos_of_nonneg_of_nonpos (sub_nonneg.mpr (le_of_lt ht.2)) (sub_nonpos.mpr hprod)
    have hid : -u / t + (1 - u) / (1 - t) + 4 * (u - t) =
        ((u - t) * (4 * (t * (1 - t)) - 1)) / (t * (1 - t)) := by field_simp; ring
    rw [hid]
    exact div_nonpos_of_nonpos_of_nonneg hnum (le_of_lt (mul_pos htpos h1tpos))
  · simp [g, div_self (ne_of_gt hu0), div_self (ne_of_gt h1u0)]

/-- Binary Pinsker inequality for `0 < v ≤ 1` when `u = 1`. -/
lemma binary_pinsker_one {v : ℝ} (hv0 : 0 < v) (hv1 : v ≤ 1) :
    2 * (1 - v) ^ 2 ≤ Real.log (1 / v) := by
  let h : ℝ → ℝ := fun t => Real.log (1 / t) - 2 * (1 - t) ^ 2
  let h₁ : ℝ → ℝ := fun y => -Real.log y - 2 * (1 - y) ^ 2
  have hcont : ContinuousOn h (Set.Icc v 1) := by
    intro t ht
    have ht0 : t ≠ 0 := ne_of_gt (lt_of_lt_of_le hv0 ht.1)
    refine ContinuousAt.continuousWithinAt ?_
    exact ((continuousAt_const.div continuousAt_id ht0).log (div_ne_zero one_ne_zero ht0)).sub
      (continuousAt_const.mul ((continuousAt_const.sub continuousAt_id).pow 2))
  suffices 0 ≤ h v from sub_nonneg.mp this
  refine nonneg_of_antitone_Icc_zero hv1 hcont (f₁ := h₁)
    (f' := fun t => -1 / t + 4 * (1 - t)) ?_ ?_ ?_ ?_
  · intro t ht
    have htpos : 0 < t := lt_trans hv0 ht.1
    have hd1 : HasDerivAt (fun y : ℝ => -Real.log y) (-t⁻¹) t :=
      (hasDerivAt_log (ne_of_gt htpos)).neg
    have hsub1 : HasDerivAt (fun y : ℝ => 1 - y) (-1) t := by
      convert (hasDerivAt_const t (1 : ℝ)).fun_sub (hasDerivAt_id' t) using 1
      ring
    have hd2 := (hsub1.fun_pow 2).const_mul (2 : ℝ)
    convert hd1.fun_sub hd2 using 1
    ring
  · intro t ht
    filter_upwards [Ioo_mem_nhds ht.1 ht.2] with y _
    simp [h, h₁]
  · intro t ht
    have htpos : 0 < t := lt_trans hv0 ht.1
    have hid : -1 / t + 4 * (1 - t) = -(1 - 2 * t) ^ 2 / t := by field_simp; ring
    rw [hid]
    exact div_nonpos_of_nonpos_of_nonneg (neg_nonpos.mpr (sq_nonneg _)) (le_of_lt htpos)
  · simp [h]

/-- Total variation distance `TV(p, q) = (1/2) * ∑ x, |p x - q x|` on a finite space. -/
noncomputable def tvDist {α : Type*} [Fintype α] (p q : α → ℝ) : ℝ :=
  (1 / 2 : ℝ) * ∑ x : α, |p x - q x|

/-- Finite Kullback-Leibler divergence `KL(p || q) = ∑ x, p x * log (p x / q x)`. -/
noncomputable def klFinite {α : Type*} [Fintype α] (p q : α → ℝ) : ℝ :=
  ∑ x : α, p x * Real.log (p x / q x)

/-- Scheffé identity: `TV(p, q) = ∑_{q ≤ p} p x - ∑_{q ≤ p} q x` for distributions. -/
lemma tvDist_eq_scheffe {α : Type*} [Fintype α] {p q : α → ℝ}
    (hp1 : ∑ x : α, p x = 1) (hq1 : ∑ x : α, q x = 1) :
    let A : Finset α := Finset.univ.filter fun x => q x ≤ p x
    tvDist p q = (∑ x ∈ A, p x) - (∑ x ∈ A, q x) := by
  classical
  intro A
  have hsum_abs : ∑ x : α, |p x - q x| =
      (∑ x ∈ A, (p x - q x)) + (∑ x ∈ Aᶜ, (q x - p x)) := by
    rw [← Finset.sum_add_sum_compl A (fun x => |p x - q x|)]
    congr 1
    · refine Finset.sum_congr rfl fun x hx => ?_
      simp only [A, Finset.mem_filter, Finset.mem_univ, true_and] at hx
      exact abs_of_nonneg (sub_nonneg.mpr hx)
    · refine Finset.sum_congr rfl fun x hx => ?_
      simp only [A, Finset.mem_compl, Finset.mem_filter, Finset.mem_univ, true_and, not_le] at hx
      rw [abs_of_neg (sub_neg.mpr hx)]; ring
  have hcomp_p : ∑ x ∈ Aᶜ, p x = 1 - ∑ x ∈ A, p x := by
    have := Finset.sum_add_sum_compl A p; linarith
  have hcomp_q : ∑ x ∈ Aᶜ, q x = 1 - ∑ x ∈ A, q x := by
    have := Finset.sum_add_sum_compl A q; linarith
  simp only [tvDist, hsum_abs, Finset.sum_sub_distrib, hcomp_p, hcomp_q]
  ring

/-- Expression of `klFinite` via `InformationTheory.klFun`. -/
lemma klFinite_eq_sum_klFun {α : Type*} [Fintype α] {p q : α → ℝ}
    (hp1 : ∑ x : α, p x = 1) (hq1 : ∑ x : α, q x = 1)
    (hac : ∀ x, q x = 0 → p x = 0) :
    klFinite p q = ∑ x : α, q x * klFun (p x / q x) := by
  have hterm : ∑ x : α, q x * klFun (p x / q x) =
      ∑ x : α, (p x * Real.log (p x / q x) + q x - p x) := by
    refine Finset.sum_congr rfl fun x _ => ?_
    by_cases hq : q x = 0
    · simp [hq, hac x hq, klFun]
    · simp only [klFun]; field_simp
  rw [hterm]
  simp only [Finset.sum_sub_distrib, Finset.sum_add_distrib, hq1, hp1, klFinite]
  ring

/-- Jensen contraction of `∑ x ∈ S, q x * klFun (p x / q x)` onto subset totals. -/
lemma sum_klFun_ge_subset {α : Type*} {S : Finset α} {p q : α → ℝ}
    (hp0 : ∀ x, 0 ≤ p x) (hq0 : ∀ x, 0 ≤ q x) (hac : ∀ x, q x = 0 → p x = 0) :
    (∑ x ∈ S, p x) * Real.log ((∑ x ∈ S, p x) / (∑ x ∈ S, q x)) +
        (∑ x ∈ S, q x) - (∑ x ∈ S, p x) ≤
      ∑ x ∈ S, q x * klFun (p x / q x) := by
  let P := ∑ x ∈ S, p x
  let Q := ∑ x ∈ S, q x
  by_cases hQ : Q = 0
  · have hqS : ∀ x ∈ S, q x = 0 := (Finset.sum_eq_zero_iff_of_nonneg fun x _ => hq0 x).mp hQ
    have hpS : ∀ x ∈ S, p x = 0 := fun x hx => hac x (hqS x hx)
    have hP : P = 0 := Finset.sum_eq_zero hpS
    have hrhs : ∑ x ∈ S, q x * klFun (p x / q x) = 0 :=
      Finset.sum_eq_zero fun x hx => by simp [hqS x hx]
    simp [P, Q, hP, hQ, hrhs]
  · have hQpos : 0 < Q := lt_of_le_of_ne (Finset.sum_nonneg fun x _ => hq0 x) (Ne.symm hQ)
    have hj := convexOn_klFun.map_sum_le (t := S)
      (w := fun x => q x / Q) (p := fun x => p x / q x)
      (fun x _ => div_nonneg (hq0 x) (le_of_lt hQpos))
      (by rw [← Finset.sum_div]; exact div_self hQ)
      (fun x _ => Set.mem_Ici.mpr (div_nonneg (hp0 x) (hq0 x)))
    have havg : ∑ x ∈ S, (q x / Q) • (p x / q x) = P / Q := by
      simp only [smul_eq_mul, P]
      rw [Finset.sum_div]
      refine Finset.sum_congr rfl fun x _ => ?_
      by_cases hqx : q x = 0
      · simp [hqx, hac x hqx]
      · field_simp
    rw [havg] at hj
    have hmul := mul_le_mul_of_nonneg_left hj (le_of_lt hQpos)
    have hLHS : Q * klFun (P / Q) = P * Real.log (P / Q) + Q - P := by
      simp only [klFun]; field_simp
    have hRHS : Q * ∑ x ∈ S, (q x / Q) • klFun (p x / q x) =
        ∑ x ∈ S, q x * klFun (p x / q x) := by
      simp only [smul_eq_mul, Finset.mul_sum]
      refine Finset.sum_congr rfl fun x _ => by field_simp
    rw [hLHS, hRHS] at hmul
    exact hmul

/-- **Pinsker's Inequality** for finite discrete probability distributions:
`2 * TV(p, q)^2 ≤ KL(p || q)`. -/
theorem finite_pinsker {α : Type*} [Fintype α] {p q : α → ℝ}
    (hp0 : ∀ x, 0 ≤ p x) (hq0 : ∀ x, 0 ≤ q x)
    (hp1 : ∑ x : α, p x = 1) (hq1 : ∑ x : α, q x = 1)
    (hac : ∀ x, q x = 0 → p x = 0) :
    2 * tvDist p q ^ 2 ≤ klFinite p q := by
  classical
  let A : Finset α := Finset.univ.filter fun x => q x ≤ p x
  let PA : ℝ := ∑ x ∈ A, p x
  let QA : ℝ := ∑ x ∈ A, q x
  have htv : tvDist p q = PA - QA := tvDist_eq_scheffe hp1 hq1
  have hPA0 : 0 ≤ PA := Finset.sum_nonneg fun x _ => hp0 x
  have hQA0 : 0 ≤ QA := Finset.sum_nonneg fun x _ => hq0 x
  have hPA1 : PA ≤ 1 := by
    have := Finset.sum_le_univ_sum_of_nonneg hp0 (s := A); linarith
  have hQA1 : QA ≤ 1 := by
    have := Finset.sum_le_univ_sum_of_nonneg hq0 (s := A); linarith
  have hQleP : QA ≤ PA := Finset.sum_le_sum fun x hx => by
    simp only [A, Finset.mem_filter, Finset.mem_univ, true_and] at hx; exact hx
  have hcomp_p : ∑ x ∈ Aᶜ, p x = 1 - PA := by
    have := Finset.sum_add_sum_compl A p; linarith
  have hcomp_q : ∑ x ∈ Aᶜ, q x = 1 - QA := by
    have := Finset.sum_add_sum_compl A q; linarith
  have hkl_ge : PA * Real.log (PA / QA) + (1 - PA) * Real.log ((1 - PA) / (1 - QA)) ≤
      klFinite p q := by
    rw [klFinite_eq_sum_klFun hp1 hq1 hac,
      ← Finset.sum_add_sum_compl A (fun x => q x * klFun (p x / q x))]
    have hA := sum_klFun_ge_subset (S := A) hp0 hq0 hac
    have hAc := sum_klFun_ge_subset (S := Aᶜ) hp0 hq0 hac
    rw [hcomp_p, hcomp_q] at hAc
    linarith
  rw [htv]
  refine le_trans ?_ hkl_ge
  by_cases hQA : QA = 0
  · have hqA : ∀ x ∈ A, q x = 0 := (Finset.sum_eq_zero_iff_of_nonneg fun x _ => hq0 x).mp hQA
    have hPA : PA = 0 := Finset.sum_eq_zero fun x hx => hac x (hqA x hx)
    simp [hPA, hQA]
  · have hQApos : 0 < QA := lt_of_le_of_ne hQA0 (Ne.symm hQA)
    by_cases hPA : PA = 1
    · rw [hPA]; simpa using binary_pinsker_one hQApos hQA1
    · exact binary_pinsker_open hQApos hQleP (lt_of_le_of_ne hPA1 hPA)

/-- Pinsker's inequality specialized to `PMF α` on a finite type. -/
theorem pmf_pinsker {α : Type*} [Fintype α] (p q : PMF α)
    (hac : ∀ x, q x = 0 → p x = 0) :
    2 * tvDist (fun x => (p x).toReal) (fun x => (q x).toReal) ^ 2 ≤
      klFinite (fun x => (p x).toReal) (fun x => (q x).toReal) := by
  refine finite_pinsker (fun _ => ENNReal.toReal_nonneg) (fun _ => ENNReal.toReal_nonneg) ?_ ?_ ?_
  · rw [← ENNReal.toReal_sum (fun x _ => p.apply_ne_top x)]
    simpa [tsum_fintype] using congrArg ENNReal.toReal p.tsum_coe
  · rw [← ENNReal.toReal_sum (fun x _ => q.apply_ne_top x)]
    simpa [tsum_fintype] using congrArg ENNReal.toReal q.tsum_coe
  · intro x hx
    have hq0 : q x = 0 := (ENNReal.toReal_eq_zero_iff (q x)).mp hx |>.resolve_right (q.apply_ne_top x)
    simp [hac x hq0]

end StochologyMathlib.Stochastic
