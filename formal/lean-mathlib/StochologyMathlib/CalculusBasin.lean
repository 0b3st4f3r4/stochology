module

public import Mathlib.Analysis.Calculus.Deriv.Add
public import Mathlib.Analysis.Calculus.Deriv.Mul
public import Mathlib.Analysis.SpecialFunctions.Sqrt
public import Mathlib.Tactic

@[expose] public section

namespace StochologyMathlib.Calculus

open Filter Real Topology

section SchaeferHolling

/-- Schaefer–Holling constant-harvest resilience basin width `D(H) = K * sqrt(1 - 4H / (rK))`
(`Appendix A.2 #15`). -/
noncomputable def schaeferBasin (r K H : ℝ) : ℝ :=
  K * Real.sqrt (1 - 4 * H / (r * K))

/-- Lower equilibrium `X_-(H)` of Schaefer's logistic harvest `r X (1 - X/K) - H = 0`. -/
noncomputable def schaeferEqLower (r K H : ℝ) : ℝ :=
  K / 2 * (1 - Real.sqrt (1 - 4 * H / (r * K)))

/-- Upper (stable) equilibrium `X_+(H)` of Schaefer's logistic harvest `r X (1 - X/K) - H = 0`. -/
noncomputable def schaeferEqUpper (r K H : ℝ) : ℝ :=
  K / 2 * (1 + Real.sqrt (1 - 4 * H / (r * K)))

/-- Both `X_-(H)` and `X_+(H)` satisfy Schaefer's logistic harvest equilibrium `r X (1 - X/K) - H = 0`
for `0 < r`, `0 < K`, `H ≤ r * K / 4`, and their separation equals `schaeferBasin r K H`. -/
theorem schaeferEquilibria_roots {r K H : ℝ} (hr : 0 < r) (hK : 0 < K) (hH : H ≤ r * K / 4) :
    r * schaeferEqLower r K H * (1 - schaeferEqLower r K H / K) - H = 0 ∧
    r * schaeferEqUpper r K H * (1 - schaeferEqUpper r K H / K) - H = 0 ∧
    schaeferEqUpper r K H - schaeferEqLower r K H = schaeferBasin r K H := by
  have hnonneg : 0 ≤ 1 - 4 * H / (r * K) := by
    rw [sub_nonneg, div_le_one (by positivity)]
    linarith
  have hsq : Real.sqrt (1 - 4 * H / (r * K)) ^ 2 = 1 - 4 * H / (r * K) :=
    Real.sq_sqrt hnonneg
  refine ⟨?_, ?_, ?_⟩
  · unfold schaeferEqLower
    have hmul : (1 - Real.sqrt (1 - 4 * H / (r * K))) *
        (1 - (K / 2 * (1 - Real.sqrt (1 - 4 * H / (r * K)))) / K) =
        (1 - Real.sqrt (1 - 4 * H / (r * K)) ^ 2) / 2 := by
      field_simp [hK.ne']; ring
    calc r * (K / 2 * (1 - Real.sqrt (1 - 4 * H / (r * K)))) *
            (1 - K / 2 * (1 - Real.sqrt (1 - 4 * H / (r * K))) / K) - H
        = r * K / 2 * ((1 - Real.sqrt (1 - 4 * H / (r * K))) *
            (1 - K / 2 * (1 - Real.sqrt (1 - 4 * H / (r * K))) / K)) - H := by ring
      _ = r * K / 2 * ((1 - Real.sqrt (1 - 4 * H / (r * K)) ^ 2) / 2) - H := by rw [hmul]
      _ = 0 := by rw [hsq]; field_simp [hr.ne', hK.ne']; ring
  · unfold schaeferEqUpper
    have hmul : (1 + Real.sqrt (1 - 4 * H / (r * K))) *
        (1 - (K / 2 * (1 + Real.sqrt (1 - 4 * H / (r * K)))) / K) =
        (1 - Real.sqrt (1 - 4 * H / (r * K)) ^ 2) / 2 := by
      field_simp [hK.ne']; ring
    calc r * (K / 2 * (1 + Real.sqrt (1 - 4 * H / (r * K)))) *
            (1 - K / 2 * (1 + Real.sqrt (1 - 4 * H / (r * K))) / K) - H
        = r * K / 2 * ((1 + Real.sqrt (1 - 4 * H / (r * K))) *
            (1 - K / 2 * (1 + Real.sqrt (1 - 4 * H / (r * K))) / K)) - H := by ring
      _ = r * K / 2 * ((1 - Real.sqrt (1 - 4 * H / (r * K)) ^ 2) / 2) - H := by rw [hmul]
      _ = 0 := by rw [hsq]; field_simp [hr.ne', hK.ne']; ring
  · unfold schaeferEqUpper schaeferEqLower schaeferBasin
    ring

/-- Boundary values of `D(H)`: `D(0) = K` and `D(rK/4) = 0`. -/
theorem schaeferBasin_endpoints {r K : ℝ} (hr : 0 < r) (hK : 0 < K) :
    schaeferBasin r K 0 = K ∧ schaeferBasin r K (r * K / 4) = 0 := by
  unfold schaeferBasin
  refine ⟨by simp, ?_⟩
  have hrk : r * K ≠ 0 := by positivity
  have hzero : 1 - 4 * (r * K / 4) / (r * K) = 0 := by
    field_simp [hrk]; ring
  rw [hzero, Real.sqrt_zero, mul_zero]

/-- `D(H)` is strictly decreasing on `(-∞, rK/4]` (and hence on `[0, rK/4]`). -/
theorem schaeferBasin_strictAntiOn {r K : ℝ} (hr : 0 < r) (hK : 0 < K) :
    StrictAntiOn (schaeferBasin r K) (Set.Iic (r * K / 4)) := by
  intro H₁ _ H₂ hH₂ hlt
  unfold schaeferBasin
  refine mul_lt_mul_of_pos_left ?_ hK
  refine Real.sqrt_lt_sqrt ?_ ?_
  · rw [sub_nonneg, div_le_one (by positivity)]
    linarith [show H₂ ≤ r * K / 4 from hH₂]
  · have hrk : 0 < r * K := by positivity
    linarith [div_lt_div_of_pos_right (by linarith : 4 * H₁ < 4 * H₂) hrk]

/-- Explicit derivative formula `dD/dH = -2 / (r * sqrt(1 - 4H / (rK)))` for `H < rK/4`. -/
theorem schaeferBasin_hasDerivAt {r K H : ℝ} (hr : 0 < r) (hK : 0 < K) (hH : H < r * K / 4) :
    HasDerivAt (schaeferBasin r K) (-2 / (r * Real.sqrt (1 - 4 * H / (r * K)))) H := by
  have hpos : 0 < 1 - 4 * H / (r * K) := by
    rw [sub_pos, div_lt_one (by positivity)]
    linarith
  have hlin : HasDerivAt (fun h : ℝ => 1 - 4 * h / (r * K)) (-(4 / (r * K))) H := by
    have hmul : HasDerivAt (fun h : ℝ => 4 * h / (r * K)) (4 / (r * K)) H := by
      convert ((hasDerivAt_id H).const_mul 4).div_const (r * K) using 1
      · ext h; simp
      · ring
    convert hmul.const_sub 1 using 1
  have hsqrt : HasDerivAt (fun h : ℝ => Real.sqrt (1 - 4 * h / (r * K)))
      ((1 / (2 * Real.sqrt (1 - 4 * H / (r * K)))) * (-(4 / (r * K)))) H := by
    convert (Real.hasDerivAt_sqrt hpos.ne').scomp H hlin using 1
    · rfl
    · simp; ring
  unfold schaeferBasin
  convert hsqrt.const_mul K using 1
  have hsne : Real.sqrt (1 - 4 * H / (r * K)) ≠ 0 := (Real.sqrt_pos.mpr hpos).ne'
  field_simp [hr.ne', hK.ne', hsne]
  ring

/-- **Critical Harvest Derivative Blowup (`A.2 #15`)**: As `H → (rK/4)⁻`,
`dD/dH → -∞`. -/
theorem schaeferBasin_deriv_tendsto_atBot {r K : ℝ} (hr : 0 < r) (hK : 0 < K) :
    Tendsto (deriv (schaeferBasin r K)) (𝓝[<] (r * K / 4)) atBot := by
  have hrk : 0 < r * K := by positivity
  have h_inside : Tendsto (fun H : ℝ => 1 - 4 * H / (r * K)) (𝓝[<] (r * K / 4)) (𝓝[>] 0) := by
    rw [tendsto_nhdsWithin_iff]
    refine ⟨?_, ?_⟩
    · have hcont : Continuous (fun H : ℝ => 1 - 4 * H / (r * K)) := by fun_prop
      have h0 : 1 - 4 * (r * K / 4) / (r * K) = 0 := by field_simp [hrk.ne']; ring
      exact (h0 ▸ hcont.continuousAt.tendsto).mono_left nhdsWithin_le_nhds
    · filter_upwards [self_mem_nhdsWithin] with H (hH : H < r * K / 4)
      rw [Set.mem_Ioi, sub_pos, div_lt_one hrk]
      linarith
  have h_sqrt : Tendsto (fun H : ℝ => Real.sqrt (1 - 4 * H / (r * K)))
      (𝓝[<] (r * K / 4)) (𝓝[>] 0) := by
    rw [tendsto_nhdsWithin_iff]
    refine ⟨?_, ?_⟩
    · have hcont : ContinuousAt Real.sqrt 0 := Real.continuous_sqrt.continuousAt
      rw [← Real.sqrt_zero]
      exact hcont.tendsto.comp (h_inside.mono_right nhdsWithin_le_nhds)
    · filter_upwards [self_mem_nhdsWithin] with H (hH : H < r * K / 4)
      rw [Set.mem_Ioi, Real.sqrt_pos, sub_pos, div_lt_one hrk]
      linarith
  have h_inv : Tendsto (fun H : ℝ => (Real.sqrt (1 - 4 * H / (r * K)))⁻¹)
      (𝓝[<] (r * K / 4)) atTop :=
    tendsto_inv_nhdsGT_zero.comp h_sqrt
  have h_scaled : Tendsto (fun H : ℝ => -(2 / r) * (Real.sqrt (1 - 4 * H / (r * K)))⁻¹)
      (𝓝[<] (r * K / 4)) atBot :=
    h_inv.const_mul_atTop_of_neg (neg_lt_zero.mpr (by positivity : 0 < 2 / r))
  refine h_scaled.congr' ?_
  filter_upwards [self_mem_nhdsWithin] with H (hH : H < r * K / 4)
  rw [(schaeferBasin_hasDerivAt hr hK hH).deriv]
  ring

end SchaeferHolling

end StochologyMathlib.Calculus
