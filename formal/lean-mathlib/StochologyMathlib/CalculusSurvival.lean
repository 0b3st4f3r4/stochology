module

public import Mathlib.Analysis.Calculus.Deriv.Add
public import Mathlib.Analysis.Calculus.Deriv.Mul
public import Mathlib.Analysis.Calculus.Deriv.Pow
public import Mathlib.Analysis.Complex.ExponentialBounds
public import Mathlib.Analysis.SpecialFunctions.ExpDeriv
public import Mathlib.Analysis.SpecialFunctions.Log.Deriv
public import Mathlib.Analysis.SpecialFunctions.Pow.Real
public import Mathlib.Tactic

@[expose] public section

namespace StochologyMathlib.Calculus

open Filter Real Topology

section PoissonSurvival

/-- Regime III Poisson survival probability `S(W; M) = exp(-M * λ₀ * p_ruin * W)` (`M04`). -/
noncomputable def poissonSurvival (lam0 pRuin W M : ℝ) : ℝ :=
  Real.exp (-M * lam0 * pRuin * W)

/-- **Poisson Survival Scaling (`M04`)**: `S(W; M) = S(W; 1)^M` for all real `M`. -/
theorem poissonSurvival_eq_rpow (lam0 pRuin W M : ℝ) :
    poissonSurvival lam0 pRuin W M = (poissonSurvival lam0 pRuin W 1) ^ M := by
  unfold poissonSurvival
  rw [← Real.exp_mul]
  congr 1
  ring

/-- Natural-number power version of Poisson survival scaling: `S(W; M) = S(W; 1)^M`. -/
theorem poissonSurvival_eq_pow (lam0 pRuin W : ℝ) (M : ℕ) :
    poissonSurvival lam0 pRuin W (M : ℝ) = (poissonSurvival lam0 pRuin W 1) ^ M := by
  unfold poissonSurvival
  rw [← Real.exp_nat_mul]
  congr 1
  ring

/-- As throughput multiplier `M → ∞`, survival `S(W; M) → 0` when `λ₀, p_ruin, W > 0`. -/
theorem poissonSurvival_tendsto_zero {lam0 pRuin W : ℝ}
    (hlam : 0 < lam0) (hp : 0 < pRuin) (hW : 0 < W) :
    Tendsto (fun M : ℝ => poissonSurvival lam0 pRuin W M) atTop (𝓝 0) := by
  have hpos : 0 < lam0 * pRuin * W := by positivity
  have hmul : Tendsto (fun M : ℝ => -(lam0 * pRuin * W) * M) atTop atBot :=
    (tendsto_id.const_mul_atTop_of_neg (neg_lt_zero.mpr hpos))
  refine (Real.tendsto_exp_atBot.comp hmul).congr fun M => ?_
  simp only [Function.comp_apply, poissonSurvival]
  congr 1
  ring

/-- Derivative of Poisson ruin probability `1 - S(W; M)` with respect to `M` is strictly positive. -/
theorem poissonRuin_hasDerivAt {lam0 pRuin W : ℝ} (M : ℝ) :
    HasDerivAt (fun m : ℝ => 1 - poissonSurvival lam0 pRuin W m)
      (lam0 * pRuin * W * poissonSurvival lam0 pRuin W M) M := by
  have hlin : HasDerivAt (fun m : ℝ => -m * lam0 * pRuin * W) (-(lam0 * pRuin * W)) M := by
    have hid := (hasDerivAt_id M).neg
    convert ((hid.mul_const lam0).mul_const pRuin).mul_const W using 1
    · ext m; simp
    · ring
  have hexp : HasDerivAt (poissonSurvival lam0 pRuin W)
      (poissonSurvival lam0 pRuin W M * -(lam0 * pRuin * W)) M := by
    unfold poissonSurvival
    exact hlin.exp
  convert (hexp.const_sub 1) using 1
  ring

theorem poissonRuin_deriv_pos {lam0 pRuin W : ℝ}
    (hlam : 0 < lam0) (hp : 0 < pRuin) (hW : 0 < W) (M : ℝ) :
    0 < lam0 * pRuin * W * poissonSurvival lam0 pRuin W M := by
  unfold poissonSurvival
  positivity

/-- Holding `S(W; M) ≥ S₀(W; 1)` under throughput multiplier `M > 0` requires `p_ruin ≤ p₀ / M`. -/
theorem poissonSurvival_threshold_iff {lam0 pRuin p0 W M : ℝ}
    (hlam : 0 < lam0) (hW : 0 < W) (hM : 0 < M) :
    poissonSurvival lam0 pRuin W M ≥ poissonSurvival lam0 p0 W 1 ↔ pRuin ≤ p0 / M := by
  unfold poissonSurvival
  rw [ge_iff_le, Real.exp_le_exp]
  have h1 : -1 * lam0 * p0 * W ≤ -M * lam0 * pRuin * W ↔
      (lam0 * W) * (M * pRuin) ≤ (lam0 * W) * p0 := by
    constructor <;> intro h <;> linarith
  rw [h1, mul_le_mul_iff_right₀ (by positivity : 0 < lam0 * W)]
  exact (le_div_iff₀' hM).symm

end PoissonSurvival

section CubeVsProduct

/-- Product-threshold CDF `V_prod(c) = c * (1 - ln c + (ln c)^2 / 2)` for `x₁ x₂ x₃ ≤ c` (`M07`). -/
noncomputable def productThresholdCDF (c : ℝ) : ℝ :=
  c * (1 - Real.log c + Real.log c ^ 2 / 2)

/-- Derivative of the product-threshold CDF: `d/dc [c (1 - ln c + (ln c)^2 / 2)] = (ln c)^2 / 2`. -/
theorem productThresholdCDF_hasDerivAt {c : ℝ} (hc : 0 < c) :
    HasDerivAt productThresholdCDF (Real.log c ^ 2 / 2) c := by
  have hlog : HasDerivAt Real.log c⁻¹ c := Real.hasDerivAt_log hc.ne'
  have hsq : HasDerivAt (fun x => Real.log x ^ 2) (2 * Real.log c * c⁻¹) c := by
    convert (hasDerivAt_pow 2 (Real.log c)).scomp c hlog using 1
    · rfl
    · simp; ring
  have hbr : HasDerivAt (fun x => 1 - Real.log x + Real.log x ^ 2 / 2)
      (-c⁻¹ + 2 * Real.log c * c⁻¹ / 2) c :=
    (hlog.const_sub 1).add (hsq.div_const 2)
  unfold productThresholdCDF
  convert (hasDerivAt_id c).mul hbr using 1
  · ext x; simp
  · field_simp [hc.ne']; simp only [id]; ring

/-- **Cube vs Product Log Survival Comparison (`M07`)**: For every `t ∈ (0, 1)`, the Leontief
cube survival `(1 - t)^3` is strictly smaller than the product-threshold survival
`1 - V_prod(t^3)`. -/
theorem leontief_cube_lt_product_survival {t : ℝ} (ht0 : 0 < t) (ht1 : t < 1) :
    (1 - t) ^ 3 < 1 - productThresholdCDF (t ^ 3) := by
  let u : ℝ := -Real.log t
  have hu : 0 < u := neg_pos.mpr (Real.log_neg ht0 ht1)
  have hexp1 : 1 + u < Real.exp u := by
    simpa [add_comm] using Real.add_one_lt_exp hu.ne'
  have hexp2 : 1 + u + u ^ 2 / 2 ≤ Real.exp u := by
    have hsum := Real.sum_le_exp_of_nonneg hu.le 3
    simp only [Finset.sum_range_succ, Finset.range_zero, Finset.sum_empty, zero_add,
      pow_zero, Nat.factorial_zero, Nat.cast_one, div_one, pow_one, Nat.factorial_one,
      Nat.factorial_two, Nat.cast_ofNat] at hsum
    linarith
  have hprod_ineq : u + 3 / 2 * u ^ 2 < Real.exp u * (Real.exp u - 1) := by
    have h1 : 0 ≤ 1 + u := by linarith
    have hmul := mul_lt_mul_of_lt_of_le_of_nonneg_of_pos hexp1
      (by linarith : u + u ^ 2 / 2 ≤ Real.exp u - 1) h1 (by linarith : 0 < Real.exp u - 1)
    have hpoly : u + 3 / 2 * u ^ 2 < (1 + u) * (u + u ^ 2 / 2) := by
      have : 0 < u ^ 3 / 2 := by positivity
      linarith
    exact lt_trans hpoly hmul
  have ht_eq : t = Real.exp (-u) := by simp [u, Real.exp_log ht0]
  have hlog3 : Real.log (t ^ 3) = -3 * u := by
    rw [Real.log_pow]; simp [u]
  have hscale : 3 * Real.exp (-3 * u) * (u + 3 / 2 * u ^ 2) <
      3 * Real.exp (-3 * u) * (Real.exp u * (Real.exp u - 1)) :=
    mul_lt_mul_of_pos_left hprod_ineq (by positivity)
  have hre : 3 * Real.exp (-3 * u) * (Real.exp u * (Real.exp u - 1)) =
      3 * Real.exp (-u) - 3 * Real.exp (-2 * u) := by
    have hA : Real.exp (-3 * u) * Real.exp u * Real.exp u = Real.exp (-u) := by
      rw [← Real.exp_add, ← Real.exp_add]; ring_nf
    have hB : Real.exp (-3 * u) * Real.exp u = Real.exp (-2 * u) := by
      rw [← Real.exp_add]; ring_nf
    nlinarith
  have ht3 : t ^ 3 = Real.exp (-3 * u) := by
    rw [ht_eq, ← Real.exp_nat_mul]; simp
  have ht2 : t ^ 2 = Real.exp (-2 * u) := by
    rw [ht_eq, ← Real.exp_nat_mul]; simp
  unfold productThresholdCDF
  rw [hlog3, ht3]
  have hcube : (1 - t) ^ 3 = 1 - 3 * Real.exp (-u) + 3 * Real.exp (-2 * u) - Real.exp (-3 * u) := by
    rw [← ht_eq, ← ht2, ← ht3]; ring
  rw [hcube]
  linarith

theorem leontief_vs_simplex_one_third :
    (1 - (1 / 3 : ℝ)) ^ 3 = 8 / 27 ∧ (8 / 27 : ℝ) < 5 / 6 := by
  norm_num

end CubeVsProduct

end StochologyMathlib.Calculus
