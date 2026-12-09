module

public import Mathlib.Analysis.Calculus.ContDiff.Deriv
public import Mathlib.Analysis.Calculus.Deriv.Add
public import Mathlib.Analysis.Calculus.Deriv.Comp
public import Mathlib.Analysis.Calculus.Deriv.Mul
public import Mathlib.Analysis.Calculus.Deriv.Pow
public import Mathlib.Tactic

@[expose] public section

namespace StochologyMathlib.Calculus

open Topology

section ChamferedCube

/-- Volume of the chamfered cognitive cube `{x ∈ [0, 1]^3 : x₁ + x₂ + x₃ ≤ B}` (`M08`). -/
noncomputable def chamferedCube (B : ℝ) : ℝ :=
  if B ≤ 0 then 0
  else if B ≤ 1 then B ^ 3 / 6
  else if B ≤ 2 then (B ^ 3 - 3 * (B - 1) ^ 3) / 6
  else if B ≤ 3 then 1 - (3 - B) ^ 3 / 6
  else 1

/-- Explicit first derivative of `chamferedCube` across all piecewise regimes. -/
noncomputable def chamferedCubeDeriv (B : ℝ) : ℝ :=
  if B ≤ 0 then 0
  else if B ≤ 1 then B ^ 2 / 2
  else if B ≤ 2 then (B ^ 2 - 3 * (B - 1) ^ 2) / 2
  else if B ≤ 3 then (3 - B) ^ 2 / 2
  else 0

private lemma chamferedCube_eq_p1 {x : ℝ} (hx0 : 0 < x) (hx1 : x ≤ 1) :
    chamferedCube x = x ^ 3 / 6 := by
  simp [chamferedCube, not_le.mpr hx0, hx1]

private lemma chamferedCube_eq_p2 {x : ℝ} (hx1 : 1 ≤ x) (hx2 : x ≤ 2) :
    chamferedCube x = (x ^ 3 - 3 * (x - 1) ^ 3) / 6 := by
  rcases eq_or_lt_of_le hx1 with rfl | h1
  · simp [chamferedCube]
  · simp [chamferedCube, show ¬ x ≤ 0 by linarith, not_le.mpr h1, hx2]

private lemma chamferedCube_eq_p3 {x : ℝ} (hx2 : 2 ≤ x) (hx3 : x ≤ 3) :
    chamferedCube x = 1 - (3 - x) ^ 3 / 6 := by
  rcases eq_or_lt_of_le hx2 with rfl | h2
  · norm_num [chamferedCube]
  · simp [chamferedCube, show ¬ x ≤ 0 by linarith, show ¬ x ≤ 1 by linarith,
      not_le.mpr h2, hx3]

private lemma chamferedCube_eq_one {x : ℝ} (hx3 : 3 ≤ x) :
    chamferedCube x = 1 := by
  rcases eq_or_lt_of_le hx3 with rfl | h3
  · norm_num [chamferedCube]
  · simp [chamferedCube, show ¬ x ≤ 0 by linarith, show ¬ x ≤ 1 by linarith,
      show ¬ x ≤ 2 by linarith, not_le.mpr h3]

private lemma hasDerivAt_p1 (x : ℝ) :
    HasDerivAt (fun t : ℝ => t ^ 3 / 6) (x ^ 2 / 2) x := by
  convert ((hasDerivAt_pow 3 x).div_const 6) using 1
  ring

private lemma hasDerivAt_p2 (x : ℝ) :
    HasDerivAt (fun t : ℝ => (t ^ 3 - 3 * (t - 1) ^ 3) / 6) ((x ^ 2 - 3 * (x - 1) ^ 2) / 2) x := by
  have h1 := hasDerivAt_pow 3 x
  have h2 := ((hasDerivAt_pow 3 (x - 1)).scomp x ((hasDerivAt_id x).sub_const 1)).const_mul 3
  convert ((h1.sub h2).div_const 6) using 1
  · ext t; simp
  · simp; ring

private lemma hasDerivAt_p3 (x : ℝ) :
    HasDerivAt (fun t : ℝ => 1 - (3 - t) ^ 3 / 6) ((3 - x) ^ 2 / 2) x := by
  have hsub : HasDerivAt (fun t : ℝ => 3 - t) (-1) x := by
    simpa using (hasDerivAt_id x).const_sub 3
  have hpow := ((hasDerivAt_pow 3 (3 - x)).scomp x hsub).div_const 6
  convert (hpow.const_sub 1) using 1
  simp; ring

private lemma hasDerivAt_union_Iic_Ici {f : ℝ → ℝ} {f' x : ℝ}
    (hL : HasDerivWithinAt f f' (Set.Iic x) x)
    (hR : HasDerivWithinAt f f' (Set.Ici x) x) : HasDerivAt f f' x := by
  rw [← hasDerivWithinAt_univ, ← Set.Iic_union_Ici (a := x)]
  exact hL.union hR

/-- `chamferedCube` is differentiable everywhere on `ℝ` with derivative `chamferedCubeDeriv`,
including across the piecewise knots `B = 0, 1, 2, 3`. -/
theorem chamferedCube_hasDerivAt (B : ℝ) :
    HasDerivAt chamferedCube (chamferedCubeDeriv B) B := by
  rcases lt_trichotomy B 0 with h0 | rfl | h0
  · have hmem : chamferedCube =ᶠ[𝓝 B] (fun _ => (0 : ℝ)) := by
      filter_upwards [Iio_mem_nhds h0] with x hx
      simp [chamferedCube, hx.le]
    simpa [chamferedCubeDeriv, h0.le] using (hasDerivAt_const B (0 : ℝ)).congr_of_eventuallyEq hmem
  · simp only [chamferedCubeDeriv, le_rfl, ↓reduceIte]
    refine hasDerivAt_union_Iic_Ici ?_ ?_
    · refine (hasDerivAt_const (0 : ℝ) (0 : ℝ)).hasDerivWithinAt.congr_of_eventuallyEq ?_
        (by simp [chamferedCube])
      filter_upwards [self_mem_nhdsWithin] with x (hx : x ≤ 0)
      simp [chamferedCube, hx]
    · have hp : HasDerivWithinAt (fun t : ℝ => t ^ 3 / 6) 0 (Set.Ici 0) 0 := by
        simpa using (hasDerivAt_p1 0).hasDerivWithinAt
      refine hp.congr_of_eventuallyEq ?_ (by simp [chamferedCube])
      filter_upwards [inter_mem_nhdsWithin (Set.Ici 0) (Iio_mem_nhds one_pos)] with x hx
      rcases eq_or_lt_of_le hx.1 with rfl | hx0
      · simp [chamferedCube]
      · exact chamferedCube_eq_p1 hx0 hx.2.le
  rcases lt_trichotomy B 1 with h1 | rfl | h1
  · have hmem : chamferedCube =ᶠ[𝓝 B] (fun t => t ^ 3 / 6) := by
      filter_upwards [Ioo_mem_nhds h0 h1] with x hx
      exact chamferedCube_eq_p1 hx.1 hx.2.le
    simpa [chamferedCubeDeriv, not_le.mpr h0, h1.le] using (hasDerivAt_p1 B).congr_of_eventuallyEq hmem
  · have hd : chamferedCubeDeriv 1 = 1 / 2 := by norm_num [chamferedCubeDeriv]
    rw [hd]
    refine hasDerivAt_union_Iic_Ici ?_ ?_
    · have hp : HasDerivWithinAt (fun t : ℝ => t ^ 3 / 6) (1 / 2) (Set.Iic 1) 1 := by
        simpa using (hasDerivAt_p1 1).hasDerivWithinAt
      refine hp.congr_of_eventuallyEq ?_ (by simp [chamferedCube])
      filter_upwards [inter_mem_nhdsWithin (Set.Iic 1) (Ioi_mem_nhds one_pos)] with x hx
      exact chamferedCube_eq_p1 hx.2 hx.1
    · have hp : HasDerivWithinAt (fun t : ℝ => (t ^ 3 - 3 * (t - 1) ^ 3) / 6) (1 / 2) (Set.Ici 1) 1 := by
        convert (hasDerivAt_p2 1).hasDerivWithinAt using 1; norm_num
      refine hp.congr_of_eventuallyEq ?_ (by simp [chamferedCube])
      filter_upwards [inter_mem_nhdsWithin (Set.Ici 1) (Iio_mem_nhds one_lt_two)] with x hx
      exact chamferedCube_eq_p2 hx.1 hx.2.le
  rcases lt_trichotomy B 2 with h2 | rfl | h2
  · have hmem : chamferedCube =ᶠ[𝓝 B] (fun t => (t ^ 3 - 3 * (t - 1) ^ 3) / 6) := by
      filter_upwards [Ioo_mem_nhds h1 h2] with x hx
      exact chamferedCube_eq_p2 hx.1.le hx.2.le
    simpa [chamferedCubeDeriv, show ¬ B ≤ 0 by linarith, not_le.mpr h1, h2.le] using
      (hasDerivAt_p2 B).congr_of_eventuallyEq hmem
  · have hd : chamferedCubeDeriv 2 = 1 / 2 := by norm_num [chamferedCubeDeriv]
    rw [hd]
    refine hasDerivAt_union_Iic_Ici ?_ ?_
    · have hp : HasDerivWithinAt (fun t : ℝ => (t ^ 3 - 3 * (t - 1) ^ 3) / 6) (1 / 2) (Set.Iic 2) 2 := by
        convert (hasDerivAt_p2 2).hasDerivWithinAt using 1; norm_num
      refine hp.congr_of_eventuallyEq ?_ (by simp [chamferedCube])
      filter_upwards [inter_mem_nhdsWithin (Set.Iic 2) (Ioi_mem_nhds one_lt_two)] with x hx
      exact chamferedCube_eq_p2 hx.2.le hx.1
    · have hp : HasDerivWithinAt (fun t : ℝ => 1 - (3 - t) ^ 3 / 6) (1 / 2) (Set.Ici 2) 2 := by
        convert (hasDerivAt_p3 2).hasDerivWithinAt using 1; norm_num
      refine hp.congr_of_eventuallyEq ?_ (by norm_num [chamferedCube])
      filter_upwards [inter_mem_nhdsWithin (Set.Ici 2) (Iio_mem_nhds (by norm_num : (2 : ℝ) < 3))] with x hx
      exact chamferedCube_eq_p3 hx.1 hx.2.le
  rcases lt_trichotomy B 3 with h3 | rfl | h3
  · have hmem : chamferedCube =ᶠ[𝓝 B] (fun t => 1 - (3 - t) ^ 3 / 6) := by
      filter_upwards [Ioo_mem_nhds h2 h3] with x hx
      exact chamferedCube_eq_p3 hx.1.le hx.2.le
    simpa [chamferedCubeDeriv, show ¬ B ≤ 0 by linarith, show ¬ B ≤ 1 by linarith,
      not_le.mpr h2, h3.le] using (hasDerivAt_p3 B).congr_of_eventuallyEq hmem
  · have hd : chamferedCubeDeriv 3 = 0 := by norm_num [chamferedCubeDeriv]
    rw [hd]
    refine hasDerivAt_union_Iic_Ici ?_ ?_
    · have hp : HasDerivWithinAt (fun t : ℝ => 1 - (3 - t) ^ 3 / 6) 0 (Set.Iic 3) 3 := by
        convert (hasDerivAt_p3 3).hasDerivWithinAt using 1; norm_num
      refine hp.congr_of_eventuallyEq ?_ (by norm_num [chamferedCube])
      filter_upwards [inter_mem_nhdsWithin (Set.Iic 3) (Ioi_mem_nhds (by norm_num : (2 : ℝ) < 3))] with x hx
      exact chamferedCube_eq_p3 hx.2.le hx.1
    · refine (hasDerivAt_const (3 : ℝ) (1 : ℝ)).hasDerivWithinAt.congr_of_eventuallyEq ?_
        (by simp [chamferedCube]; norm_num)
      filter_upwards [self_mem_nhdsWithin] with x hx
      exact chamferedCube_eq_one hx
  · have hmem : chamferedCube =ᶠ[𝓝 B] (fun _ => (1 : ℝ)) := by
      filter_upwards [Ioi_mem_nhds h3] with x hx
      exact chamferedCube_eq_one hx.le
    simpa [chamferedCubeDeriv, show ¬ B ≤ 0 by linarith, show ¬ B ≤ 1 by linarith,
      show ¬ B ≤ 2 by linarith, not_le.mpr h3] using
      (hasDerivAt_const B (1 : ℝ)).congr_of_eventuallyEq hmem

/-- `chamferedCubeDeriv` is continuous everywhere on `ℝ`. -/
theorem continuous_chamferedCubeDeriv : Continuous chamferedCubeDeriv := by
  unfold chamferedCubeDeriv
  refine Continuous.if_le (by fun_prop) ?_ continuous_id continuous_const (fun _ h => by subst h; norm_num)
  refine Continuous.if_le (by fun_prop) ?_ continuous_id continuous_const (fun _ h => by subst h; norm_num)
  refine Continuous.if_le (by fun_prop) ?_ continuous_id continuous_const (fun _ h => by subst h; norm_num)
  refine Continuous.if_le (by fun_prop) (by fun_prop) continuous_id continuous_const
    (fun _ h => by subst h; norm_num)

/-- **Chamfered Cube `C¹` Regularity (`M08`)**: `chamferedCube` is `ContDiff ℝ 1` across all
knots `B = 0, 1, 2, 3`. -/
theorem contDiff_chamferedCube : ContDiff ℝ 1 chamferedCube := by
  rw [contDiff_one_iff_deriv]
  refine ⟨fun B => (chamferedCube_hasDerivAt B).differentiableAt, ?_⟩
  have hderiv : deriv chamferedCube = chamferedCubeDeriv :=
    funext fun B => (chamferedCube_hasDerivAt B).deriv
  rw [hderiv]
  exact continuous_chamferedCubeDeriv

theorem chamferedCube_knots :
    chamferedCube 1 = 1 / 6 ∧ chamferedCube (3 / 2) = 1 / 2 ∧ chamferedCube 2 = 5 / 6 ∧
    deriv chamferedCube 1 = 1 / 2 ∧ deriv chamferedCube 2 = 1 / 2 := by
  have d1 := (chamferedCube_hasDerivAt 1).deriv
  have d2 := (chamferedCube_hasDerivAt 2).deriv
  norm_num [chamferedCube, chamferedCubeDeriv] at d1 d2 ⊢
  exact ⟨d1, d2⟩

end ChamferedCube

end StochologyMathlib.Calculus
