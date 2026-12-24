module

public import Mathlib.Analysis.Calculus.Deriv.MeanValue
public import Mathlib.Analysis.Real.Pi.Bounds
public import Mathlib.Analysis.SpecialFunctions.Sqrt
public import Mathlib.MeasureTheory.Integral.IntervalIntegral.FundThmCalculus
public import StochologyMathlib.Spectral

/-!
# Refined Wirtinger Inequality and Coupled Wirtinger–RCC Delay–Jitter Stability
Appendix A.2 item 15a (Seuret–Gouaisbaut 2013; Park–Ko–Jeong 2011): `wirtinger_refined`,
`rcc_quadratic_lower_bound`, `wirtinger_rcc_delay_split`, `coupledLK_pos`, `coupledLK_contractive_monotone`.
-/

@[expose] public section
namespace StochologyMathlib.WirtingerRCC
open MeasureTheory intervalIntegral Filter Real Topology Finset Matrix

section RefinedWirtinger
noncomputable def wirtingerOmega (x : ℝ → ℝ) (a b : ℝ) : ℝ := (1 / (b - a)) * (∫ t in a..b, x t) - (x a + x b) / 2
noncomputable def wirtingerResidual (x x' : ℝ → ℝ) (a b t : ℝ) : ℝ :=
  x' t - (x b - x a) / (b - a) + (12 * wirtingerOmega x a b / (b - a) ^ 2) * (t - (a + b) / 2)

lemma integral_sub_midpoint (a b : ℝ) : ∫ t in a..b, (t - (a + b) / 2) = 0 := by
  have hF : ∀ t ∈ Set.uIcc a b, HasDerivAt (fun s => (s - (a + b) / 2) ^ 2 / 2) (t - (a + b) / 2) t := fun t _ => (((by simpa using (hasDerivAt_id t).sub_const ((a + b) / 2) : HasDerivAt (fun s : ℝ => s - (a + b) / 2) 1 t).fun_pow 2).div_const 2).congr_deriv (by ring)
  rw [integral_eq_sub_of_hasDerivAt hF ((continuous_id.sub continuous_const).intervalIntegrable a b)]; ring
lemma integral_sub_midpoint_sq (a b : ℝ) : ∫ t in a..b, (t - (a + b) / 2) ^ 2 = (b - a) ^ 3 / 12 := by
  have hF : ∀ t ∈ Set.uIcc a b, HasDerivAt (fun s => (s - (a + b) / 2) ^ 3 / 3) ((t - (a + b) / 2) ^ 2) t := fun t _ => (((by simpa using (hasDerivAt_id t).sub_const ((a + b) / 2) : HasDerivAt (fun s : ℝ => s - (a + b) / 2) 1 t).fun_pow 3).div_const 3).congr_deriv (by ring)
  rw [integral_eq_sub_of_hasDerivAt hF (((continuous_id.sub continuous_const).pow 2).intervalIntegrable a b)]; ring

lemma integral_deriv_mul_sub_midpoint {x x' : ℝ → ℝ} {a b : ℝ} (hab : a < b) (hderiv : ∀ t ∈ Set.uIcc a b, HasDerivAt x (x' t) t)
    (hcx : ContinuousOn x (Set.uIcc a b)) (hcx' : ContinuousOn x' (Set.uIcc a b)) : ∫ t in a..b, x' t * (t - (a + b) / 2) = -(b - a) * wirtingerOmega x a b := by
  let m := (a + b) / 2; have hi_xf : IntervalIntegrable (fun t => x' t * (t - m)) volume a b := (hcx'.mul (continuous_id.sub continuous_const).continuousOn).intervalIntegrable
  have hftc := integral_eq_sub_of_hasDerivAt (fun t ht => by simpa [mul_one] using (hderiv t ht).fun_mul ((hasDerivAt_id t).sub_const m)) (hi_xf.add hcx.intervalIntegrable); rw [integral_add hi_xf hcx.intervalIntegrable] at hftc
  have h1 : ∫ t in a..b, x' t * (t - m) = x b * (b - m) - x a * (a - m) - ∫ t in a..b, x t := by linarith
  unfold wirtingerOmega; rw [h1]; dsimp only [m]; field_simp [sub_ne_zero.mpr hab.ne']; ring

/-- **Refined Wirtinger Inequality (Seuret–Gouaisbaut 2013, Lemma 1)** via `L²`-residual square. -/
theorem wirtinger_refined {x x' : ℝ → ℝ} {a b : ℝ} (hab : a < b) (hderiv : ∀ t ∈ Set.uIcc a b, HasDerivAt x (x' t) t)
    (hcx : ContinuousOn x (Set.uIcc a b)) (hcx' : ContinuousOn x' (Set.uIcc a b)) :
    (x b - x a) ^ 2 / (b - a) + 12 * wirtingerOmega x a b ^ 2 / (b - a) ≤ ∫ t in a..b, x' t ^ 2 := by
  let L := b - a; let c1 := (x b - x a) / L; let c2 := 12 * wirtingerOmega x a b / L ^ 2; let f : ℝ → ℝ := fun t => t - (a + b) / 2
  have hf : ContinuousOn f (Set.uIcc a b) := (continuous_id.sub continuous_const).continuousOn
  have hi2 : IntervalIntegrable (fun t => x' t ^ 2) volume a b := (hcx'.pow 2).intervalIntegrable; have hi1 : IntervalIntegrable x' volume a b := hcx'.intervalIntegrable
  have hif : IntervalIntegrable (fun t => x' t * f t) volume a b := (hcx'.mul hf).intervalIntegrable; have hif0 : IntervalIntegrable f volume a b := hf.intervalIntegrable
  have hif2 : IntervalIntegrable (fun t => f t ^ 2) volume a b := (hf.pow 2).intervalIntegrable; have hic : IntervalIntegrable (fun _ : ℝ => c1 ^ 2) volume a b := intervalIntegrable_const
  have hnn : 0 ≤ ∫ t in a..b, wirtingerResidual x x' a b t ^ 2 := integral_nonneg hab.le fun _ _ => sq_nonneg _
  rw [show (fun t => wirtingerResidual x x' a b t ^ 2) = fun t => x' t ^ 2 + ((-2 * c1) * x' t + (2 * c2) * (x' t * f t) + (c1 ^ 2 + (-2 * c1 * c2) * f t + c2 ^ 2 * f t ^ 2)) by ext t; simp only [wirtingerResidual, c1, c2, L, f]; ring,
    integral_add hi2 (((hi1.const_mul _).add (hif.const_mul _)).add ((hic.add (hif0.const_mul _)).add (hif2.const_mul _))), integral_add ((hi1.const_mul _).add (hif.const_mul _)) ((hic.add (hif0.const_mul _)).add (hif2.const_mul _)),
    integral_add (hi1.const_mul _) (hif.const_mul _), integral_add (hic.add (hif0.const_mul _)) (hif2.const_mul _), integral_add hic (hif0.const_mul _)] at hnn
  simp only [intervalIntegral.integral_const_mul, intervalIntegral.integral_const, smul_eq_mul] at hnn
  rw [integral_eq_sub_of_hasDerivAt hderiv hi1, integral_sub_midpoint a b, integral_sub_midpoint_sq a b, integral_deriv_mul_sub_midpoint hab hderiv hcx hcx'] at hnn
  linarith [show (∫ t in a..b, x' t ^ 2) + ((-2 * c1 * (x b - x a) + 2 * c2 * (-(b - a) * wirtingerOmega x a b)) + (((b - a) * c1 ^ 2 + -2 * c1 * c2 * 0) + c2 ^ 2 * ((b - a) ^ 3 / 12))) =
    (∫ t in a..b, x' t ^ 2) - (x b - x a) ^ 2 / (b - a) - 12 * wirtingerOmega x a b ^ 2 / (b - a) by dsimp only [c1, c2, L]; field_simp [sub_ne_zero.mpr hab.ne']; ring]
end RefinedWirtinger

section WirtingerRCCBounds
noncomputable def hThm3Eff (muPlus rhoEff : ℝ) : ℝ := Real.sqrt (1 - muPlus / 2 + Real.sqrt (muPlus ^ 2 / 4 + (1 - muPlus) * (2 * rhoEff / (1 + rhoEff))))
def dopplerEta (doppler : Bool) (muMinus : ℝ) : ℝ := if doppler then 1 + muMinus else 1
noncomputable def dopplerRho (doppler : Bool) (muPlus muMinus rhoSec : ℝ) : ℝ := if doppler then ((1 - muPlus) / (1 + muMinus)) * rhoSec else rhoSec
noncomputable def hThm3 (doppler : Bool) (muPlus muMinus rhoSec : ℝ) : ℝ := hThm3Eff muPlus (dopplerRho doppler muPlus muMinus rhoSec)
noncomputable def wirtingerRccCeiling (doppler : Bool) (muPlus muMinus rhoSec gammaMax lamMax : ℝ) : ℝ :=
  hThm3 doppler muPlus muMinus rhoSec / (dopplerEta doppler muMinus * gammaMax * lamMax)

lemma hThm3_bounds (doppler : Bool) {muPlus muMinus rhoSec : ℝ} (hmp0 : 0 ≤ muPlus) (hmp1 : muPlus < 1) (hmm : 0 ≤ muMinus) (hr0 : 0 < rhoSec) (hr1 : rhoSec ≤ 1) :
    1 ≤ hThm3 doppler muPlus muMinus rhoSec ∧ hThm3 doppler muPlus muMinus rhoSec ≤ Real.sqrt 2 ∧ hThm3 doppler muPlus muMinus rhoSec < Real.pi / 2 := by
  let re := dopplerRho doppler muPlus muMinus rhoSec
  have hre0 : 0 < re := (by dsimp [re, dopplerRho]; split_ifs; exact mul_pos (div_pos (sub_pos.mpr hmp1) (by linarith)) hr0; exact hr0)
  have hre1 : re ≤ 1 := (by dsimp [re, dopplerRho]; split_ifs; exact ((mul_le_mul_of_nonneg_right ((div_le_one (by linarith)).mpr (by linarith)) hr0.le).trans_eq (one_mul _)).trans hr1; exact hr1)
  have hsq1 : muPlus / 2 ≤ Real.sqrt (muPlus ^ 2 / 4 + (1 - muPlus) * (2 * re / (1 + re))) :=
    (Real.sqrt_sq (by linarith)).symm.le.trans_eq (by ring_nf) |>.trans (Real.sqrt_le_sqrt (le_add_of_nonneg_right (mul_nonneg (sub_nonneg.mpr hmp1.le) (div_nonneg (by linarith) (by linarith)))))
  have hfrac : 2 * re / (1 + re) ≤ 1 := (div_le_one (by linarith)).mpr (by linarith); have hsq2 : Real.sqrt (muPlus ^ 2 / 4 + (1 - muPlus) * (2 * re / (1 + re))) ≤ 1 - muPlus / 2 := (Real.sqrt_le_iff).mpr ⟨by linarith, by linarith [mul_le_mul_of_nonneg_left hfrac (sub_nonneg.mpr hmp1.le)]⟩
  have hhi : hThm3 doppler muPlus muMinus rhoSec ≤ Real.sqrt 2 := by unfold hThm3 hThm3Eff; exact Real.sqrt_le_sqrt (by linarith)
  exact ⟨by rw [← Real.sqrt_one]; unfold hThm3 hThm3Eff; exact Real.sqrt_le_sqrt (by linarith), hhi, lt_of_le_of_lt hhi (by have : Real.sqrt 2 < 3 / 2 := (Real.sqrt_lt' (by norm_num)).mpr (by norm_num); linarith [Real.pi_gt_three])⟩
/-- **Park–Ko–Jeong (2011) RCC** and Wirtinger–RCC delay-interval split on `[t - τ̄, t]`. -/
theorem rcc_quadratic_lower_bound {α s ξ₁ ξ₂ : ℝ} (h0 : 0 < α) (h1 : α < 1) (hs : |s| ≤ 1) : ξ₁ ^ 2 + 2 * s * ξ₁ * ξ₂ + ξ₂ ^ 2 ≤ ξ₁ ^ 2 / α + ξ₂ ^ 2 / (1 - α) := by
  have h1m : 0 < 1 - α := sub_pos.mpr h1; rw [← sub_nonneg, show ξ₁ ^ 2 / α + ξ₂ ^ 2 / (1 - α) - (ξ₁ ^ 2 + 2 * s * ξ₁ * ξ₂ + ξ₂ ^ 2) = (((1 - α) * ξ₁ - s * α * ξ₂) ^ 2 + (1 - s ^ 2) * (α * ξ₂) ^ 2) / (α * (1 - α)) by field_simp [h0.ne', h1m.ne']; ring]
  exact div_nonneg (add_nonneg (sq_nonneg _) (mul_nonneg (by linarith [mul_nonneg (sub_nonneg.mpr (abs_le.mp hs).2) (by linarith [(abs_le.mp hs).1] : 0 ≤ 1 + s), show (1 - s) * (1 + s) = 1 - s ^ 2 by ring]) (sq_nonneg _))) (mul_pos h0 h1m).le
theorem wirtinger_rcc_delay_split {z z' : ℝ → ℝ} {t τ τbar : ℝ} (hτbar : 0 < τbar) (hτ0 : 0 ≤ τ) (hτ1 : τ ≤ τbar)
    (hderiv : ∀ s ∈ Set.Icc (t - τbar) t, HasDerivAt z (z' s) s) (hcz : ContinuousOn z (Set.Icc (t - τbar) t)) (hcz' : ContinuousOn z' (Set.Icc (t - τbar) t)) :
    (z t - z (t - τ)) ^ 2 ≤ τbar * ∫ s in (t - τbar)..t, z' s ^ 2 := by
  rcases eq_or_lt_of_le hτ0 with h0 | hpos
  · rw [← h0, sub_zero, sub_self, zero_pow two_ne_zero]; exact mul_nonneg hτbar.le (integral_nonneg (by linarith) fun _ _ => sq_nonneg _)
  · have hsub1 : Set.uIcc (t - τ) t ⊆ Set.Icc (t - τbar) t := by rw [Set.uIcc_of_le (by linarith)]; exact Set.Icc_subset_Icc (by linarith) le_rfl
    have hW1 := wirtinger_refined (a := t - τ) (b := t) (by linarith) (fun s hs => hderiv s (hsub1 hs)) (hcz.mono hsub1) (hcz'.mono hsub1)
    rw [show t - (t - τ) = τ by ring] at hW1; have hΩ : 0 ≤ 12 * wirtingerOmega z (t - τ) t ^ 2 / τ := div_nonneg (by positivity) hpos.le
    rcases eq_or_lt_of_le hτ1 with rfl | hlt
    · exact ((div_le_iff₀ hτbar).mp (by linarith)).trans_eq (mul_comm _ _)
    · have hI2 : 0 ≤ ∫ s in (t - τbar)..(t - τ), z' s ^ 2 := integral_nonneg (by linarith) fun _ _ => sq_nonneg _
      have hi1 : IntervalIntegrable (fun s => z' s ^ 2) volume (t - τ) t := ((hcz'.pow 2).mono (Set.Icc_subset_Icc (by linarith) le_rfl)).intervalIntegrable_of_Icc (by linarith); have hi2 : IntervalIntegrable (fun s => z' s ^ 2) volume (t - τbar) (t - τ) := ((hcz'.pow 2).mono (Set.Icc_subset_Icc le_rfl (by linarith))).intervalIntegrable_of_Icc (by linarith)
      calc (z t - z (t - τ)) ^ 2 ≤ (z t - z (t - τ)) ^ 2 / (τ / τbar) := by simpa using rcc_quadratic_lower_bound (α := τ / τbar) (s := 0) (ξ₁ := z t - z (t - τ)) (ξ₂ := 0) (div_pos hpos hτbar) ((div_lt_one hτbar).mpr hlt) (by norm_num)
        _ = τbar * ((z t - z (t - τ)) ^ 2 / τ) := by field_simp [hpos.ne', hτbar.ne']
        _ ≤ τbar * ∫ s in (t - τbar)..t, z' s ^ 2 := by rw [← integral_add_adjacent_intervals hi2 hi1]; exact mul_le_mul_of_nonneg_left (by linarith) hτbar.le
end WirtingerRCCBounds

section CoupledGraphLK
def incidenceMulVec {V E : Type*} [DecidableEq V] [Fintype E] (u v : E → V) (φ : E → ℝ) (i : V) : ℝ :=
  ∑ e : E, ((if i = u e then (1 : ℝ) else 0) - (if i = v e then 1 else 0)) * φ e
def edgeDiff {V E : Type*} (u v : E → V) (y : V → ℝ) (e : E) : ℝ := y (u e) - y (v e)
lemma dotProduct_incidenceMulVec {V E : Type*} [Fintype V] [DecidableEq V] [Fintype E] (u v : E → V) (y : V → ℝ) (φ : E → ℝ) :
    y ⬝ᵥ incidenceMulVec u v φ = ∑ e : E, edgeDiff u v y e * φ e := by
  simp only [dotProduct, incidenceMulVec, edgeDiff, Finset.mul_sum]; rw [Finset.sum_comm]
  exact Finset.sum_congr rfl fun e _ => by simp only [mul_sub, sub_mul, Finset.sum_sub_distrib, mul_ite, ite_mul, mul_zero, one_mul, zero_mul, Finset.sum_ite_eq', Finset.mem_univ, ↓reduceIte]
lemma incidence_and_edge_sq_le {V E : Type*} [Fintype V] [DecidableEq V] [Fintype E] (u v : E → V) {lamMax : ℝ} (hlam : 0 ≤ lamMax)
    (hray : ∀ y : V → ℝ, ∑ e : E, edgeDiff u v y e ^ 2 ≤ lamMax * (y ⬝ᵥ y)) (φ : E → ℝ) :
    (∑ i : V, incidenceMulVec u v φ i ^ 2 ≤ lamMax * ∑ e : E, φ e ^ 2) ∧ (∑ e : E, edgeDiff u v (incidenceMulVec u v φ) e ^ 2 ≤ lamMax ^ 2 * ∑ e : E, φ e ^ 2) := by
  let y := incidenceMulVec u v φ; have hy_nn : 0 ≤ y ⬝ᵥ y := Finset.sum_nonneg fun i _ => mul_self_nonneg (y i)
  have h1 : y ⬝ᵥ y ≤ lamMax * ∑ e : E, φ e ^ 2 := by
    rcases eq_or_lt_of_le hy_nn with hy0 | hy_pos
    · rw [← hy0]; exact mul_nonneg hlam (Finset.sum_nonneg fun _ _ => sq_nonneg _)
    · have hcs := Finset.sum_mul_sq_le_sq_mul_sq (Finset.univ : Finset E) (edgeDiff u v y) φ; rw [← dotProduct_incidenceMulVec u v y φ] at hcs
      have hsq : (y ⬝ᵥ y) * (y ⬝ᵥ y) ≤ (y ⬝ᵥ y) * (lamMax * ∑ e : E, φ e ^ 2) := by
        simpa [sq, mul_assoc, mul_left_comm] using hcs.trans (mul_le_mul_of_nonneg_right (hray y) (Finset.sum_nonneg fun _ _ => sq_nonneg _))
      exact le_of_mul_le_mul_left hsq hy_pos
  exact ⟨by simpa [dotProduct, sq] using h1, (hray y).trans ((mul_le_mul_of_nonneg_left h1 hlam).trans_eq (by ring))⟩
noncomputable def coupledLK {V E : Type*} [Fintype V] [Fintype E] (u v : E → V) (x x' : ℝ → V → ℝ) (τ : E → ℝ → ℝ) (q r tauBar t : ℝ) : ℝ :=
  (1 / 2 : ℝ) * (∑ i : V, x t i ^ 2) + (q / 2) * (∑ e : E, ∫ s in (t - τ e t)..t, edgeDiff u v (x s) e ^ 2) +
  (r / 2) * tauBar * (∑ e : E, ∫ θ in (-tauBar)..0, ∫ s in (t + θ)..t, edgeDiff u v (x' s) e ^ 2)
/-- **Strict positivity** of the coupled Lyapunov–Krasovskii functional. -/
theorem coupledLK_pos {V E : Type*} [Fintype V] [Fintype E] (u v : E → V) (x x' : ℝ → V → ℝ) (τ : E → ℝ → ℝ)
    {q r tauBar t : ℝ} (hq : 0 ≤ q) (hr : 0 ≤ r) (htb : 0 < tauBar) (hτ : ∀ e, 0 ≤ τ e t) :
    (1 / 2 : ℝ) * (∑ i : V, x t i ^ 2) ≤ coupledLK u v x x' τ q r tauBar t ∧ (x t ≠ 0 → 0 < coupledLK u v x x' τ q r tauBar t) := by
  have hv1 : 0 ≤ (q / 2) * ∑ e : E, ∫ s in (t - τ e t)..t, edgeDiff u v (x s) e ^ 2 := mul_nonneg (by linarith) (Finset.sum_nonneg fun e _ => integral_nonneg (by linarith [hτ e]) fun _ _ => sq_nonneg _)
  have hv2 : 0 ≤ (r / 2) * tauBar * ∑ e : E, ∫ θ in (-tauBar)..0, ∫ s in (t + θ)..t, edgeDiff u v (x' s) e ^ 2 := mul_nonneg (by positivity) (Finset.sum_nonneg fun e _ => integral_nonneg (by linarith) fun θ hθ => integral_nonneg (by linarith [hθ.2]) fun _ _ => sq_nonneg _)
  refine ⟨by unfold coupledLK; linarith, fun hne => ?_⟩; obtain ⟨i, hi⟩ := Function.ne_iff.mp hne; unfold coupledLK; linarith [Finset.sum_pos' (fun j _ => sq_nonneg _) ⟨i, Finset.mem_univ i, sq_pos_of_ne_zero hi⟩]

lemma quad_le_endpoints {A B C p1 p2 phi : ℝ} (hA : 0 ≤ A) (hsec : 0 ≤ (phi - p1) * (p2 - phi)) :
    A * phi ^ 2 + B * phi + C ≤ max (A * p1 ^ 2 + B * p1 + C) (A * p2 ^ 2 + B * p2 + C) := by
  let α := min p1 p2; let β := max p1 p2
  have hsec' : 0 ≤ (phi - α) * (β - phi) := by
    dsimp [α, β]; rcases le_total p1 p2 with h | h
    · simpa [h] using hsec
    · rw [min_eq_right h, max_eq_left h]; linarith [show (phi - p2) * (p1 - phi) = (phi - p1) * (p2 - phi) by ring]
  rw [← show max (A * α ^ 2 + B * α + C) (A * β ^ 2 + B * β + C) = max (A * p1 ^ 2 + B * p1 + C) (A * p2 ^ 2 + B * p2 + C) by rcases le_total p1 p2 with h | h <;> simp [α, β, h, max_comm]]
  rcases eq_or_lt_of_le (min_le_max : α ≤ β) with heq | hlt
  · have h0 : (phi - α) ^ 2 = 0 := le_antisymm (by have hαβ : α = β := heq; rw [← hαβ] at hsec'; linarith [show (phi - α) * (α - phi) = -(phi - α) ^ 2 by ring]) (sq_nonneg _)
    simp [sub_eq_zero.mp (sq_eq_zero_iff.mp h0)]
  · have hdiff : (β - phi) * (A * α ^ 2 + B * α + C) + (phi - α) * (A * β ^ 2 + B * β + C) - (β - α) * (A * phi ^ 2 + B * phi + C) = A * (β - α) * (phi - α) * (β - phi) := by ring
    have hge : 0 ≤ A * (β - α) * (phi - α) * (β - phi) := by rw [mul_assoc (A * (β - α))]; exact mul_nonneg (by positivity) hsec'
    have hpa : 0 ≤ phi - α := by by_contra h; exact (mul_neg_of_neg_of_pos (not_le.mp h) (by linarith)).not_ge hsec'
    have hbp : 0 ≤ β - phi := by by_contra h; exact (mul_neg_of_pos_of_neg (by linarith) (not_le.mp h)).not_ge hsec'
    let M := max (A * α ^ 2 + B * α + C) (A * β ^ 2 + B * β + C)
    exact le_of_mul_le_mul_left (by linarith [hdiff, hge, mul_le_mul_of_nonneg_left (le_max_left (A * α ^ 2 + B * α + C) (A * β ^ 2 + B * β + C)) hbp, mul_le_mul_of_nonneg_left (le_max_right (A * α ^ 2 + B * α + C) (A * β ^ 2 + B * β + C)) hpa, show (β - phi) * M + (phi - α) * M = (β - α) * M by ring]) (sub_pos.mpr hlt)

lemma sector_widen {a1 a2 b1 b2 z p : ℝ} (ha : a2 ≤ a1) (hab : a1 ≤ b1) (hb : b1 ≤ b2) (hp : 0 ≤ (p - a1 * z) * (b1 * z - p)) : 0 ≤ (p - a2 * z) * (b2 * z - p) := by
  rw [show (p - a2 * z) * (b2 * z - p) = (p - a1 * z) * (b1 * z - p) + (a1 - a2) * z * (b1 * z - p) + (b2 - b1) * z * (p - a1 * z) + (a1 - a2) * (b2 - b1) * z ^ 2 by ring]
  rcases le_total 0 z with hz | hz
  · have h1 : a1 * z ≤ p := (by by_contra h; have := not_le.mp h; exact (mul_neg_of_neg_of_pos (by linarith) (by linarith [mul_le_mul_of_nonneg_right hab hz])).not_ge hp); have h2 : p ≤ b1 * z := (by by_contra h; have := not_le.mp h; exact (mul_neg_of_pos_of_neg (by linarith [mul_le_mul_of_nonneg_right hab hz]) (by linarith)).not_ge hp)
    linarith [mul_nonneg (mul_nonneg (by linarith : 0 ≤ a1 - a2) hz) (by linarith : 0 ≤ b1 * z - p), mul_nonneg (mul_nonneg (by linarith : 0 ≤ b2 - b1) hz) (by linarith : 0 ≤ p - a1 * z), mul_nonneg (mul_nonneg (by linarith : 0 ≤ a1 - a2) (by linarith : 0 ≤ b2 - b1)) (sq_nonneg z)]
  · have h1 : b1 * z ≤ p := (by by_contra h; have := not_le.mp h; exact (mul_neg_of_neg_of_pos (by linarith [mul_le_mul_of_nonneg_right hab (neg_nonneg.mpr hz)]) (by linarith)).not_ge hp); have h2 : p ≤ a1 * z := (by by_contra h; have := not_le.mp h; exact (mul_neg_of_pos_of_neg (by linarith) (by linarith [mul_le_mul_of_nonneg_right hab (neg_nonneg.mpr hz)])).not_ge hp)
    linarith [mul_nonneg (mul_nonneg (by linarith : 0 ≤ a1 - a2) (by linarith : 0 ≤ -z)) (by linarith : 0 ≤ p - b1 * z), mul_nonneg (mul_nonneg (by linarith : 0 ≤ b2 - b1) (by linarith : 0 ≤ -z)) (by linarith : 0 ≤ a1 * z - p), mul_nonneg (mul_nonneg (by linarith : 0 ≤ a1 - a2) (by linarith : 0 ≤ b2 - b1)) (sq_nonneg z)]

private lemma lk_quad_cs {muPlus gammaEff a qt d0 zTau phi delta A B C : ℝ}
    (hg : 0 < gammaEff) (hrem : 0 < 1 - qt - d0)
    (hA : A = a ^ 2 / (2 * gammaEff) + 1 / (2 * gammaEff * (1 - qt - d0)))
    (hB : B = -zTau - qt / (1 - qt - d0) * zTau)
    (hC : C = (qt * gammaEff / 2 * (muPlus + qt / (1 - qt - d0))) * zTau ^ 2) :
    -(zTau + delta) * phi + (qt * gammaEff / 2) * ((zTau + delta) ^ 2 - (1 - muPlus) * zTau ^ 2) +
      (1 / (2 * gammaEff)) * a ^ 2 * phi ^ 2 - (gammaEff / 2) * delta ^ 2 + (d0 * gammaEff / 2) * delta ^ 2 ≤
      A * phi ^ 2 + B * phi + C := by
  have hsq :
      A * phi ^ 2 + B * phi + C -
        (-(zTau + delta) * phi + (qt * gammaEff / 2) * ((zTau + delta) ^ 2 - (1 - muPlus) * zTau ^ 2) +
          (1 / (2 * gammaEff)) * a ^ 2 * phi ^ 2 - (gammaEff / 2) * delta ^ 2 + (d0 * gammaEff / 2) * delta ^ 2) =
        (gammaEff * (1 - qt - d0) / 2) * (delta + (phi - qt * gammaEff * zTau) / (gammaEff * (1 - qt - d0))) ^ 2 := by
    rw [hA, hB, hC]; field_simp [hg.ne', hrem.ne']; ring
  have hnn : 0 ≤ (gammaEff * (1 - qt - d0) / 2) *
      (delta + (phi - qt * gammaEff * zTau) / (gammaEff * (1 - qt - d0))) ^ 2 :=
    mul_nonneg (div_nonneg (mul_nonneg hg.le hrem.le) zero_le_two) (sq_nonneg _)
  linarith [hsq, hnn]

private lemma lk_quad_p2 {muPlus rhoEff gammaEff a h2 qt d0 zTau A B C : ℝ}
    (hg : 0 < gammaEff) (ha2 : a ^ 2 < h2) (hqt0 : 0 < qt) (hqt1 : qt < 1) (hd0 : 0 < d0)
    (hrem : 0 < 1 - qt - d0) (hh2_sub : h2 = 1 + (1 - muPlus) * qt) (hr2 : rhoEff ^ 2 ≤ 1)
    (hgap : d0 / ((1 - qt - d0) * (1 - qt)) ≤ (h2 - a ^ 2) * rhoEff ^ 2 / 2)
    (hA : A = a ^ 2 / (2 * gammaEff) + 1 / (2 * gammaEff * (1 - qt - d0)))
    (hB : B = -zTau - qt / (1 - qt - d0) * zTau)
    (hC : C = (qt * gammaEff / 2 * (muPlus + qt / (1 - qt - d0))) * zTau ^ 2) :
    A * (gammaEff * zTau) ^ 2 + B * (gammaEff * zTau) + C ≤ -(gammaEff * (h2 - a ^ 2) * rhoEff ^ 2 / 4) * zTau ^ 2 := by
  have hq1 : 0 < 1 - qt := sub_pos.mpr hqt1
  have hid : A * (gammaEff * zTau) ^ 2 + B * (gammaEff * zTau) + C =
      gammaEff / 2 * (a ^ 2 - h2 + (1 - qt) ^ 2 * (d0 / ((1 - qt - d0) * (1 - qt)))) * zTau ^ 2 := by
    rw [hA, hB, hC, hh2_sub]; field_simp [hg.ne', hrem.ne', hq1.ne']; ring
  have hq1sq : (1 - qt) ^ 2 ≤ 1 := by
    linarith [mul_nonneg hqt0.le (by linarith : 0 ≤ 2 - qt), show qt * (2 - qt) = 1 - (1 - qt) ^ 2 by ring]
  have hgap2 : d0 / ((1 - qt - d0) * (1 - qt)) ≤ (h2 - a ^ 2) / 2 :=
    hgap.trans (div_le_div_of_nonneg_right (mul_le_of_le_one_right (sub_pos.mpr ha2).le hr2) zero_le_two)
  have hterm : 0 ≤ d0 / ((1 - qt - d0) * (1 - qt)) :=
    div_nonneg hd0.le (mul_nonneg hrem.le hq1.le)
  have hb : (1 - qt) ^ 2 * (d0 / ((1 - qt - d0) * (1 - qt))) ≤ (h2 - a ^ 2) / 2 :=
    (mul_le_mul hq1sq hgap2 hterm zero_le_one).trans_eq (one_mul _)
  have hc2 : a ^ 2 - h2 + (1 - qt) ^ 2 * (d0 / ((1 - qt - d0) * (1 - qt))) ≤ -(h2 - a ^ 2) * rhoEff ^ 2 / 2 := by
    linarith [hb, mul_le_mul_of_nonneg_left hr2 (sub_pos.mpr ha2).le]
  rw [hid]
  exact (mul_le_mul_of_nonneg_right (mul_le_mul_of_nonneg_left hc2 (div_nonneg hg.le zero_le_two)) (sq_nonneg zTau)).trans_eq (by ring)

private lemma lk_quad_p1 {muPlus rhoEff gammaEff a h2 qt d0 zTau A B C : ℝ}
    (hr0 : 0 < rhoEff) (hg : 0 < gammaEff) (hqt1 : qt < 1) (hd0 : 0 < d0)
    (hrem : 0 < 1 - qt - d0) (hh2_sub : h2 = 1 + (1 - muPlus) * qt)
    (hqt_sq : (1 - muPlus) * qt ^ 2 + muPlus * qt = 2 * rhoEff / (1 + rhoEff))
    (hgap : d0 / ((1 - qt - d0) * (1 - qt)) ≤ (h2 - a ^ 2) * rhoEff ^ 2 / 2)
    (hrqsq : (rhoEff - qt) ^ 2 ≤ 1)
    (hA : A = a ^ 2 / (2 * gammaEff) + 1 / (2 * gammaEff * (1 - qt - d0)))
    (hB : B = -zTau - qt / (1 - qt - d0) * zTau)
    (hC : C = (qt * gammaEff / 2 * (muPlus + qt / (1 - qt - d0))) * zTau ^ 2) :
    A * (rhoEff * gammaEff * zTau) ^ 2 + B * (rhoEff * gammaEff * zTau) + C ≤
      -(gammaEff * (h2 - a ^ 2) * rhoEff ^ 2 / 4) * zTau ^ 2 := by
  have hq1 : 0 < 1 - qt := sub_pos.mpr hqt1
  have hrp : 1 + rhoEff ≠ 0 := (by linarith)
  have hnum2 : rhoEff ^ 2 - 2 * rhoEff + 2 * rhoEff / (1 + rhoEff) = -rhoEff ^ 2 * (1 - 2 * rhoEff / (1 + rhoEff)) := by
    field_simp [hrp]; ring
  have hquad_id : -2 * rhoEff + qt * muPlus + (rhoEff - qt) ^ 2 / (1 - qt) = -h2 * rhoEff ^ 2 := by
    field_simp [hq1.ne']
    rw [show (-(2 * rhoEff) + qt * muPlus) * (1 - qt) + (rhoEff - qt) ^ 2 =
        rhoEff ^ 2 - 2 * rhoEff + ((1 - muPlus) * qt ^ 2 + muPlus * qt) by ring,
      hqt_sq, hnum2, ← hqt_sq,
      show 1 - ((1 - muPlus) * qt ^ 2 + muPlus * qt) = (1 + (1 - muPlus) * qt) * (1 - qt) by ring,
      ← hh2_sub]
    ring
  have hsub : A * (rhoEff * gammaEff * zTau) ^ 2 + B * (rhoEff * gammaEff * zTau) + C =
      gammaEff / 2 * (a ^ 2 * rhoEff ^ 2 + (-2 * rhoEff + qt * muPlus + (rhoEff - qt) ^ 2 / (1 - qt)) +
        (rhoEff - qt) ^ 2 * (d0 / ((1 - qt - d0) * (1 - qt)))) * zTau ^ 2 := by
    rw [hA, hB, hC]; field_simp [hg.ne', hrem.ne', hq1.ne']; ring
  rw [hquad_id] at hsub
  have hterm : 0 ≤ d0 / ((1 - qt - d0) * (1 - qt)) := div_nonneg hd0.le (mul_nonneg hrem.le hq1.le)
  have hb : (rhoEff - qt) ^ 2 * (d0 / ((1 - qt - d0) * (1 - qt))) ≤ (h2 - a ^ 2) * rhoEff ^ 2 / 2 :=
    (mul_le_mul hrqsq hgap hterm zero_le_one).trans_eq (one_mul _)
  have hc1 : a ^ 2 * rhoEff ^ 2 + -h2 * rhoEff ^ 2 + (rhoEff - qt) ^ 2 * (d0 / ((1 - qt - d0) * (1 - qt))) ≤
      -(h2 - a ^ 2) * rhoEff ^ 2 / 2 := by linarith
  rw [hsub]
  exact (mul_le_mul_of_nonneg_right (mul_le_mul_of_nonneg_left hc1 (div_nonneg hg.le zero_le_two)) (sq_nonneg zTau)).trans_eq (by ring)

lemma lk_edge_dissipation_sub {muPlus rhoEff gammaEff a h2 qt d0 zTau phi delta : ℝ} (hr0 : 0 < rhoEff) (hr1 : rhoEff < 1) (hg : 0 < gammaEff) (ha2 : a ^ 2 < h2)
    (hqt0 : 0 < qt) (hqt1 : qt < 1) (hd0 : 0 < d0) (hrem : 0 < 1 - qt - d0) (hqt_h2 : (1 - muPlus) * qt = h2 - 1)
    (hqt_sq : (1 - muPlus) * qt ^ 2 + muPlus * qt = 2 * rhoEff / (1 + rhoEff)) (hgap : d0 / ((1 - qt - d0) * (1 - qt)) ≤ (h2 - a ^ 2) * rhoEff ^ 2 / 2)
    (hsec : 0 ≤ (phi - (rhoEff * gammaEff) * zTau) * (gammaEff * zTau - phi)) :
    -(zTau + delta) * phi + (qt * gammaEff / 2) * ((zTau + delta) ^ 2 - (1 - muPlus) * zTau ^ 2) + (1 / (2 * gammaEff)) * a ^ 2 * phi ^ 2 - (gammaEff / 2) * delta ^ 2 ≤ -(gammaEff * (h2 - a ^ 2) * rhoEff ^ 2 / 4) * zTau ^ 2 - (d0 * gammaEff / 2) * delta ^ 2 := by
  have hh2_sub : h2 = 1 + (1 - muPlus) * qt := (by linarith)
  have hr2 : rhoEff ^ 2 ≤ 1 := by
    linarith [mul_nonneg (sub_nonneg.mpr hr1.le) (by linarith : 0 ≤ 1 + rhoEff), show (1 - rhoEff) * (1 + rhoEff) = 1 - rhoEff ^ 2 by ring]
  have hrqsq : (rhoEff - qt) ^ 2 ≤ 1 := by
    linarith [mul_nonneg (by linarith : 0 ≤ 1 - (rhoEff - qt)) (by linarith : 0 ≤ 1 + (rhoEff - qt)),
      show (1 - (rhoEff - qt)) * (1 + (rhoEff - qt)) = 1 - (rhoEff - qt) ^ 2 by ring]
  generalize hA : a ^ 2 / (2 * gammaEff) + 1 / (2 * gammaEff * (1 - qt - d0)) = A
  generalize hB : -zTau - qt / (1 - qt - d0) * zTau = B
  generalize hC : (qt * gammaEff / 2 * (muPlus + qt / (1 - qt - d0))) * zTau ^ 2 = C
  have hA0 : 0 ≤ A := by rw [← hA]; positivity
  have hcs := lk_quad_cs (phi := phi) (delta := delta) hg hrem hA.symm hB.symm hC.symm
  have hqle := quad_le_endpoints (A := A) (B := B) (C := C) (p1 := rhoEff * gammaEff * zTau) (p2 := gammaEff * zTau) hA0
    (by simpa [mul_assoc] using hsec)
  have hp2 := lk_quad_p2 hg ha2 hqt0 hqt1 hd0 hrem hh2_sub hr2 hgap hA.symm hB.symm hC.symm
  have hp1 := lk_quad_p1 hr0 hg hqt1 hd0 hrem hh2_sub hqt_sq hgap hrqsq hA.symm hB.symm hC.symm
  linarith [max_le hp1 hp2]

lemma lk_edge_dissipation {muPlus rhoEff gammaEff a : ℝ} (hmp0 : 0 ≤ muPlus) (hmp1 : muPlus < 1) (hr0 : 0 < rhoEff) (hr1 : rhoEff ≤ 1) (hg : 0 < gammaEff) (ha0 : 0 < a) (ha : a < hThm3Eff muPlus rhoEff) :
    ∃ qtilde rtilde cDiss epsDelta : ℝ, 0 ≤ qtilde ∧ qtilde < rtilde ∧ 0 < cDiss ∧ 0 < epsDelta ∧
      ∀ zTau phi delta : ℝ, 0 ≤ (phi - (rhoEff * gammaEff) * zTau) * (gammaEff * zTau - phi) →
        -(zTau + delta) * phi + (qtilde * gammaEff / 2) * ((zTau + delta) ^ 2 - (1 - muPlus) * zTau ^ 2) + (rtilde / (2 * gammaEff)) * a ^ 2 * phi ^ 2 - (rtilde * gammaEff / 2) * delta ^ 2 ≤ -cDiss * zTau ^ 2 - epsDelta * delta ^ 2 := by
  let S := Real.sqrt (muPlus ^ 2 / 4 + (1 - muPlus) * (2 * rhoEff / (1 + rhoEff)))
  have hSsq : S ^ 2 = muPlus ^ 2 / 4 + (1 - muPlus) * (2 * rhoEff / (1 + rhoEff)) := Real.sq_sqrt (by positivity)
  have hS_ge : muPlus / 2 ≤ S :=
    (Real.sqrt_sq (by linarith)).symm.le.trans_eq (by ring_nf) |>.trans (Real.sqrt_le_sqrt (le_add_of_nonneg_right (by positivity)))
  let h2 := 1 - muPlus / 2 + S
  have ha2 : a ^ 2 < h2 := by
    rw [← Real.sq_sqrt (by dsimp [h2]; linarith : 0 ≤ h2)]
    exact sq_lt_sq' (by linarith [Real.sqrt_nonneg h2, ha0]) ha
  rcases eq_or_lt_of_le hr1 with rfl | hrlt
  · have hS1 : S = 1 - muPlus / 2 :=
      (sq_eq_sq₀ (Real.sqrt_nonneg _) (by linarith)).mp (by rw [show (2 : ℝ) * 1 / (1 + 1) = 1 by ring, mul_one] at hSsq; rw [hSsq]; ring)
    have hh2_val : h2 = 2 - muPlus := by change 1 - muPlus / 2 + S = 2 - muPlus; linarith
    let eps := (h2 - a ^ 2) / (2 * a ^ 2)
    have heps0 : 0 < eps := div_pos (sub_pos.mpr ha2) (mul_pos zero_lt_two (sq_pos_of_pos ha0))
    refine ⟨1, 1 + eps, gammaEff * (h2 - a ^ 2) / 4, eps * gammaEff / 2, zero_le_one, lt_add_of_pos_right 1 heps0,
      div_pos (mul_pos hg (sub_pos.mpr ha2)) (by norm_num), div_pos (mul_pos heps0 hg) zero_lt_two, fun zTau phi delta hsec => ?_⟩
    have hphi : phi = gammaEff * zTau := sub_eq_zero.mp (sq_eq_zero_iff.mp (le_antisymm
      (by linarith [hsec, show (phi - 1 * gammaEff * zTau) * (gammaEff * zTau - phi) = -(phi - gammaEff * zTau) ^ 2 by ring] : (phi - gammaEff * zTau) ^ 2 ≤ 0) (sq_nonneg _)))
    have heq : (1 + eps) * a ^ 2 - h2 = -(h2 - a ^ 2) / 2 := by dsimp [eps]; field_simp [ha0.ne']; ring
    rw [hphi, ← sub_nonneg,
      show -(gammaEff * (h2 - a ^ 2) / 4) * zTau ^ 2 - eps * gammaEff / 2 * delta ^ 2 -
          (-(zTau + delta) * (gammaEff * zTau) + 1 * gammaEff / 2 * ((zTau + delta) ^ 2 - (1 - muPlus) * zTau ^ 2) +
            (1 + eps) / (2 * gammaEff) * a ^ 2 * (gammaEff * zTau) ^ 2 - (1 + eps) * gammaEff / 2 * delta ^ 2) =
        gammaEff / 2 * (-((1 + eps) * a ^ 2 - h2) - (h2 - a ^ 2) / 2) * zTau ^ 2 by
          rw [hh2_val]; field_simp [hg.ne']; ring,
      heq, show -(-(h2 - a ^ 2) / 2) - (h2 - a ^ 2) / 2 = 0 by ring, mul_zero, zero_mul]
  · have h1m : 0 < 1 - muPlus := sub_pos.mpr hmp1
    have hpos_t : 0 < (1 - muPlus) * (2 * rhoEff / (1 + rhoEff)) := by positivity
    have hS_gt : muPlus / 2 < S :=
      (Real.sqrt_sq (by linarith)).symm.trans_lt (Real.sqrt_lt_sqrt (by positivity) (by linarith [show (muPlus / 2) ^ 2 = muPlus ^ 2 / 4 by ring]))
    have hS_lt : S < 1 - muPlus / 2 := (Real.sqrt_lt' (by linarith)).mpr (by
      have hfrac : 2 * rhoEff / (1 + rhoEff) < 1 := (div_lt_one (by linarith)).mpr (by linarith)
      linarith [mul_lt_mul_of_pos_left hfrac h1m])
    let qt := (h2 - 1) / (1 - muPlus)
    have hqt0 : 0 < qt := div_pos (by change 0 < 1 - muPlus / 2 + S - 1; linarith) h1m
    have hqt1 : qt < 1 := (div_lt_one h1m).mpr (by change 1 - muPlus / 2 + S - 1 < 1 - muPlus; linarith)
    let d0 := ((1 - qt) / 2) * min 1 ((h2 - a ^ 2) * rhoEff ^ 2 * (1 - qt) / 2)
    have hd0_pos : 0 < d0 := mul_pos (div_pos (sub_pos.mpr hqt1) zero_lt_two)
      (lt_min one_pos (div_pos (mul_pos (mul_pos (sub_pos.mpr ha2) (sq_pos_of_pos hr0)) (sub_pos.mpr hqt1)) zero_lt_two))
    have hd0_le : d0 ≤ (1 - qt) / 2 := mul_le_of_le_one_right (div_nonneg (sub_pos.mpr hqt1).le zero_le_two) (min_le_left _ _)
    have hrem : 0 < 1 - qt - d0 := (by linarith)
    have hqt_h2 : (1 - muPlus) * qt = h2 - 1 := mul_div_cancel₀ _ h1m.ne'
    have hqt_sq : (1 - muPlus) * qt ^ 2 + muPlus * qt = 2 * rhoEff / (1 + rhoEff) := by
      have hS_eq : (1 - muPlus) * qt + muPlus / 2 = S := by linarith [hqt_h2, show h2 - (1 - muPlus / 2) = S by dsimp [h2]; ring]
      exact mul_left_cancel₀ h1m.ne' (by linarith [hSsq, show ((1 - muPlus) * qt + muPlus / 2) ^ 2 = S ^ 2 by rw [hS_eq]])
    have hgap : d0 / ((1 - qt - d0) * (1 - qt)) ≤ (h2 - a ^ 2) * rhoEff ^ 2 / 2 := by
      rw [div_le_iff₀ (mul_pos hrem (sub_pos.mpr hqt1))]
      exact (mul_le_mul_of_nonneg_left (min_le_right _ _) (div_nonneg (sub_pos.mpr hqt1).le zero_le_two)).trans
        ((mul_le_mul_of_nonneg_right (by linarith : (1 - qt) / 2 ≤ 1 - qt - d0)
          (div_nonneg (mul_nonneg (mul_nonneg (sub_pos.mpr ha2).le (sq_nonneg rhoEff)) (sub_pos.mpr hqt1).le) zero_le_two)).trans_eq (by ring))
    exact ⟨qt, 1, gammaEff * (h2 - a ^ 2) * rhoEff ^ 2 / 4, d0 * gammaEff / 2, hqt0.le, hqt1,
      div_pos (mul_pos (mul_pos hg (sub_pos.mpr ha2)) (sq_pos_of_pos hr0)) (by norm_num),
      div_pos (mul_pos hd0_pos hg) zero_lt_two,
      fun zTau phi delta hsec => by
        rw [one_mul]
        exact lk_edge_dissipation_sub hr0 hrlt hg ha2 hqt0 hqt1 hd0_pos hrem hqt_h2 hqt_sq hgap hsec⟩

lemma hasDerivAt_delayIntegral_window {g : ℝ → ℝ} (hg : Continuous g) {τ : ℝ → ℝ} {τ' t : ℝ} (hτ : HasDerivAt τ τ' t) :
    HasDerivAt (fun u => ∫ s in (u - τ u)..u, g s) (g t - g (t - τ t) * (1 - τ')) t := by
  let G : ℝ → ℝ := fun u => ∫ s in 0..u, g s; have hG : ∀ u, HasDerivAt G (g u) u := fun u => integral_hasDerivAt_right (hg.intervalIntegrable 0 u) (hg.stronglyMeasurableAtFilter _ _) hg.continuousAt
  rw [show (fun u => ∫ s in (u - τ u)..u, g s) = fun u => G u - G (u - τ u) by ext u; have := integral_add_adjacent_intervals (μ := volume) (hg.intervalIntegrable 0 (u - τ u)) (hg.intervalIntegrable (u - τ u) u); dsimp only [G]; linarith]
  exact (hG t).fun_sub (by simpa [Function.comp_def] using (hG (t - τ t)).comp t ((hasDerivAt_id t).fun_sub hτ))

lemma hasDerivAt_doubleIntegral_window {h : ℝ → ℝ} (hh : Continuous h) (tauBar t : ℝ) :
    HasDerivAt (fun u => ∫ θ in (-tauBar)..0, ∫ s in (u + θ)..u, h s) (tauBar * h t - ∫ s in (t - tauBar)..t, h s) t := by
  let F : ℝ → ℝ := fun u => ∫ s in 0..u, h s; have hF : ∀ u, HasDerivAt F (h u) u := fun u => integral_hasDerivAt_right (hh.intervalIntegrable 0 u) (hh.stronglyMeasurableAtFilter _ _) hh.continuousAt
  have hFc : Continuous F := continuous_iff_continuousAt.mpr fun u => (hF u).continuousAt; let G : ℝ → ℝ := fun v => ∫ u in 0..v, F u; have hG : ∀ v, HasDerivAt G (F v) v := fun v => integral_hasDerivAt_right (hFc.intervalIntegrable 0 v) (hFc.stronglyMeasurableAtFilter _ _) hFc.continuousAt
  rw [show (fun u => ∫ θ in (-tauBar)..0, ∫ s in (u + θ)..u, h s) = fun u => tauBar * F u - (G u - G (u - tauBar)) by
    ext u; simp_rw [show ∀ θ, (∫ s in (u + θ)..u, h s) = F u - F (θ + u) from fun θ => by have := integral_add_adjacent_intervals (μ := volume) (hh.intervalIntegrable 0 (u + θ)) (hh.intervalIntegrable (u + θ) u); simpa [F, add_comm] using eq_sub_of_add_eq' this]
    have hiF : IntervalIntegrable (fun θ => F (θ + u)) volume (-tauBar) 0 := (hFc.comp (continuous_id.add continuous_const)).intervalIntegrable _ _
    rw [integral_sub (intervalIntegrable_const (μ := volume)) hiF]; have hcomp := integral_comp_add_right F u (a := -tauBar) (b := 0); simp only [neg_add_eq_sub, zero_add] at hcomp
    have hadj := integral_add_adjacent_intervals (μ := volume) (hFc.intervalIntegrable 0 (u - tauBar)) (hFc.intervalIntegrable (u - tauBar) u); simp only [intervalIntegral.integral_const, smul_eq_mul, zero_sub, neg_neg]; dsimp only [G] at *; linarith [hcomp, hadj]]
  have hFt : F t - F (t - tauBar) = ∫ s in (t - tauBar)..t, h s := (by have := integral_add_adjacent_intervals (μ := volume) (hh.intervalIntegrable 0 (t - tauBar)) (hh.intervalIntegrable (t - tauBar) t); dsimp only [F]; linarith)
  refine (((hF t).const_mul tauBar).fun_sub ((hG t).fun_sub ((hG (t - tauBar)).comp t ((hasDerivAt_id t).sub_const tauBar)))).congr_deriv ?_; rw [← hFt]; ring

private lemma coupledLK_pointwise_deriv_nonpos {V E : Type*} [Fintype V] [DecidableEq V] [Fintype E]
    (u v : E → V) {lamMax gammaOsm gammaMax tauBar gammaEff rhoSec rhoEff a qt rt cDiss epsDelta q r κ : ℝ}
    (hlam : 0 < lamMax) (hray : ∀ y : V → ℝ, ∑ e : E, edgeDiff u v y e ^ 2 ≤ lamMax * (y ⬝ᵥ y))
    (hgo : 0 < gammaOsm) (hgg : gammaOsm ≤ gammaMax) (hrho : rhoSec = gammaOsm / gammaMax)
    (htb0 : 0 < tauBar) (doppler : Bool) (muPlus muMinus : ℝ)
    (hge0 : 0 < gammaEff) (hq0 : 0 ≤ q) (hqr' : q < r) (hk0 : 0 < κ)
    (hγ_def : gammaEff = dopplerEta doppler muMinus * gammaMax)
    (hρ_def : rhoEff = dopplerRho doppler muPlus muMinus rhoSec)
    (ha_def : a = tauBar * gammaEff * lamMax)
    (hq_def : q = qt * gammaEff) (hr_def : r = rt * gammaEff)
    (hk_def : κ = min cDiss epsDelta / 2)
    (hgm : 0 < gammaMax) (hmp0 : 0 ≤ muPlus) (hmp1 : muPlus < 1) (hmm : 0 ≤ muMinus)
    (hdiss : ∀ zTau phi delta : ℝ, 0 ≤ (phi - (rhoEff * gammaEff) * zTau) * (gammaEff * zTau - phi) →
      -(zTau + delta) * phi + (qt * gammaEff / 2) * ((zTau + delta) ^ 2 - (1 - muPlus) * zTau ^ 2) +
        (rt / (2 * gammaEff)) * a ^ 2 * phi ^ 2 - (rt * gammaEff / 2) * delta ^ 2 ≤ -cDiss * zTau ^ 2 - epsDelta * delta ^ 2)
    (x x' : ℝ → V → ℝ) (τ τ' : E → ℝ → ℝ) (ψ : E → ℝ → ℝ)
    (hx : ∀ t i, HasDerivAt (fun s => x s i) (x' t i) t)
    (hτ : ∀ e t, 0 ≤ τ e t ∧ τ e t ≤ tauBar)
    (hτd : ∀ e t, HasDerivAt (τ e) (τ' e t) t ∧ -muMinus ≤ τ' e t ∧ τ' e t ≤ muPlus)
    (hode : ∀ t, x' t = -incidenceMulVec u v (fun e => ψ e (edgeDiff u v (x (t - τ e t)) e)))
    (hsec : ∀ e z, 0 ≤ (ψ e z - gammaOsm * z) * (gammaMax * z - ψ e z))
    (z z' : ℝ → E → ℝ) (hz : ∀ s e, z s e = edgeDiff u v (x s) e) (hz' : ∀ s e, z' s e = edgeDiff u v (x' s) e)
    (hcx : ∀ i, Continuous (fun t => x t i)) (hcx' : ∀ i, Continuous (fun t => x' t i)) (t : ℝ) :
    (∑ i : V, x t i * x' t i) + (q / 2) * ∑ e : E, (z t e ^ 2 - z (t - τ e t) e ^ 2 * (1 - τ' e t)) +
      (r / 2) * tauBar * ∑ e : E, (tauBar * z' t e ^ 2 - ∫ s in (t - tauBar)..t, z' s e ^ 2) +
      κ * ∑ e : E, z t e ^ 2 ≤ 0 := by
  let φ : E → ℝ := fun e => ψ e (z (t - τ e t) e)
  have hdot : ∑ i : V, x t i * x' t i = -∑ e : E, z t e * φ e := by
    simpa only [dotProduct, φ, hz] using (congrArg (x t ⬝ᵥ ·) (hode t)).trans (by rw [dotProduct_neg, dotProduct_incidenceMulVec])
  have hedge_sq : ∑ e : E, z' t e ^ 2 ≤ lamMax ^ 2 * ∑ e : E, φ e ^ 2 := by
    have hneg : ∀ y : V → ℝ, ∀ e, edgeDiff u v (-y) e ^ 2 = edgeDiff u v y e ^ 2 := fun y e => by
      dsimp only [edgeDiff, Pi.neg_apply]; ring
    have hz'_eq : ∀ e, z' t e ^ 2 = edgeDiff u v (incidenceMulVec u v φ) e ^ 2 := fun e => by
      rw [hz', hode t, hneg]; simp only [φ, hz]
    rw [Finset.sum_congr rfl fun e _ => hz'_eq e]
    exact (incidence_and_edge_sq_le u v hlam.le hray φ).2
  have hsec_w : ∀ e, 0 ≤ (φ e - (rhoEff * gammaEff) * z (t - τ e t) e) * (gammaEff * z (t - τ e t) e - φ e) := fun e => by
    have hlo : rhoEff * gammaEff ≤ gammaOsm := by
      rw [hρ_def, hγ_def]; cases doppler
      · simp only [dopplerRho, dopplerEta, Bool.false_eq_true, ↓reduceIte, one_mul, hrho, div_mul_cancel₀ _ hgm.ne', le_rfl]
      · simp only [dopplerRho, dopplerEta, ↓reduceIte]
        have h1m0 : 1 + muMinus ≠ 0 := (by linarith)
        rw [show ((1 - muPlus) / (1 + muMinus)) * rhoSec * ((1 + muMinus) * gammaMax) = (1 - muPlus) * gammaOsm by
          rw [hrho]; field_simp [h1m0, hgm.ne']]
        exact mul_le_of_le_one_left hgo.le (by linarith [hmp0])
    have hhi : gammaMax ≤ gammaEff := by
      rw [hγ_def]; cases doppler
      · simp only [dopplerEta, Bool.false_eq_true, ↓reduceIte, one_mul, le_rfl]
      · exact le_mul_of_one_le_left hgm.le (by simp only [dopplerEta, ↓reduceIte]; linarith)
    exact sector_widen hlo hgg hhi (by simpa only [φ, hz] using hsec e _)
  have hV'1 : (r / 2) * tauBar ^ 2 * ∑ e : E, z' t e ^ 2 ≤ (rt / (2 * gammaEff)) * a ^ 2 * ∑ e : E, φ e ^ 2 := by
    rw [← (show (r / 2) * tauBar ^ 2 * lamMax ^ 2 = (rt / (2 * gammaEff)) * a ^ 2 by
      rw [hr_def, ha_def]; field_simp [hge0.ne']), mul_assoc ((r / 2) * tauBar ^ 2)]
    exact mul_le_mul_of_nonneg_left hedge_sq (mul_nonneg (div_nonneg (hq0.trans hqr'.le) zero_le_two) (sq_nonneg tauBar))
  have hV'2 : (r / 2) * ∑ e : E, (z t e - z (t - τ e t) e) ^ 2 ≤ (r / 2) * tauBar * ∑ e : E, ∫ s in (t - tauBar)..t, z' s e ^ 2 := by
    rw [Finset.mul_sum, Finset.mul_sum]
    refine Finset.sum_le_sum fun e _ => ?_
    rw [mul_assoc (r / 2) tauBar]
    refine mul_le_mul_of_nonneg_left ?_ (div_nonneg (hq0.trans hqr'.le) zero_le_two)
    have hsplit := wirtinger_rcc_delay_split (t := t) htb0 (hτ e t).1 (hτ e t).2
      (fun s _ => (hx s (u e)).fun_sub (hx s (v e)))
      ((hcx (u e)).sub (hcx (v e))).continuousOn
      ((hcx' (u e)).sub (hcx' (v e))).continuousOn
    simpa only [hz, hz', edgeDiff] using hsplit
  have hτ_le : (q / 2) * ∑ e : E, (z t e ^ 2 - z (t - τ e t) e ^ 2 * (1 - τ' e t)) ≤
      (q / 2) * ∑ e : E, (z t e ^ 2 - (1 - muPlus) * z (t - τ e t) e ^ 2) :=
    mul_le_mul_of_nonneg_left (Finset.sum_le_sum fun e _ => by
      linarith [mul_le_mul_of_nonneg_right (by linarith [(hτd e t).2.2] : 1 - muPlus ≤ 1 - τ' e t) (sq_nonneg (z (t - τ e t) e))]) (div_nonneg hq0 zero_le_two)
  have hV'split : (r / 2) * tauBar * ∑ e : E, (tauBar * z' t e ^ 2 - ∫ s in (t - tauBar)..t, z' s e ^ 2) =
      (r / 2) * tauBar ^ 2 * ∑ e : E, z' t e ^ 2 - (r / 2) * tauBar * ∑ e : E, ∫ s in (t - tauBar)..t, z' s e ^ 2 := by
    simp only [Finset.sum_sub_distrib, mul_sub, ← Finset.mul_sum, mul_assoc]; ring
  have hk1 : 2 * κ ≤ cDiss := by rw [hk_def]; linarith [min_le_left cDiss epsDelta]
  have hk2 : 2 * κ ≤ epsDelta := by rw [hk_def]; linarith [min_le_right cDiss epsDelta]
  have hsum_ed : ∑ e : E, (-(z t e * φ e) + (q / 2) * (z t e ^ 2 - (1 - muPlus) * z (t - τ e t) e ^ 2) +
      (rt / (2 * gammaEff)) * a ^ 2 * φ e ^ 2 - (r / 2) * (z t e - z (t - τ e t) e) ^ 2 + κ * z t e ^ 2) ≤ 0 := by
    refine (Finset.sum_le_sum fun e _ => ?_).trans_eq Finset.sum_const_zero
    generalize hzT : z (t - τ e t) e = zTau
    generalize hdel : z t e - zTau = delta
    have hq2 : -cDiss * zTau ^ 2 - epsDelta * delta ^ 2 + κ * (zTau + delta) ^ 2 ≤ 0 := by
      linarith [mul_nonneg hk0.le (sq_nonneg (zTau - delta)), mul_le_mul_of_nonneg_right hk1 (sq_nonneg zTau),
        mul_le_mul_of_nonneg_right hk2 (sq_nonneg delta)]
    rw [show z t e = zTau + delta by linarith [hdel], hq_def, hr_def]
    linarith [add_le_add_right (hdiss zTau (φ e) delta (by rw [← hzT]; exact hsec_w e)) (κ * (zTau + delta) ^ 2), hq2]
  have hbound : (∑ i : V, x t i * x' t i) + (q / 2) * ∑ e : E, (z t e ^ 2 - z (t - τ e t) e ^ 2 * (1 - τ' e t)) +
      (r / 2) * tauBar * ∑ e : E, (tauBar * z' t e ^ 2 - ∫ s in (t - tauBar)..t, z' s e ^ 2) + κ * ∑ e : E, z t e ^ 2 ≤
      -∑ e : E, z t e * φ e + (q / 2) * ∑ e : E, (z t e ^ 2 - (1 - muPlus) * z (t - τ e t) e ^ 2) +
        ((rt / (2 * gammaEff)) * a ^ 2 * ∑ e : E, φ e ^ 2 - (r / 2) * ∑ e : E, (z t e - z (t - τ e t) e) ^ 2) +
        κ * ∑ e : E, z t e ^ 2 := by
    rw [hdot, hV'split]; exact add_le_add (add_le_add (add_le_add le_rfl hτ_le) (sub_le_sub hV'1 hV'2)) le_rfl
  refine hbound.trans (le_of_eq_of_le ?_ hsum_ed)
  rw [Finset.mul_sum, Finset.mul_sum, Finset.mul_sum, Finset.mul_sum,
    ← Finset.sum_neg_distrib, ← Finset.sum_add_distrib, ← Finset.sum_sub_distrib, ← Finset.sum_add_distrib, ← Finset.sum_add_distrib]
  exact Finset.sum_congr rfl fun e _ => by ring

/-- **Wirtinger–RCC Coupled Contractive Monotonicity** below `τ̄ < H_Thm3 / (η̄ Γ λ_max)`. -/
theorem coupledLK_contractive_monotone {V E : Type*} [Fintype V] [DecidableEq V] [Fintype E] (u v : E → V) {lamMax : ℝ} (hlam : 0 < lamMax)
    (hray : ∀ y : V → ℝ, ∑ e : E, edgeDiff u v y e ^ 2 ≤ lamMax * (y ⬝ᵥ y)) (doppler : Bool) {muPlus muMinus rhoSec gammaOsm gammaMax tauBar : ℝ}
    (hmp0 : 0 ≤ muPlus) (hmp1 : muPlus < 1) (hmm : 0 ≤ muMinus) (hgo : 0 < gammaOsm) (hgg : gammaOsm ≤ gammaMax) (hrho : rhoSec = gammaOsm / gammaMax)
    (htb0 : 0 < tauBar) (htb_ceil : tauBar < wirtingerRccCeiling doppler muPlus muMinus rhoSec gammaMax lamMax)
    (x x' : ℝ → V → ℝ) (τ τ' : E → ℝ → ℝ) (ψ : E → ℝ → ℝ) (hx : ∀ t i, HasDerivAt (fun s => x s i) (x' t i) t) (hcx' : ∀ i, Continuous (fun t => x' t i))
    (hτ : ∀ e t, 0 ≤ τ e t ∧ τ e t ≤ tauBar) (hτd : ∀ e t, HasDerivAt (τ e) (τ' e t) t ∧ -muMinus ≤ τ' e t ∧ τ' e t ≤ muPlus)
    (hode : ∀ t, x' t = -incidenceMulVec u v (fun e => ψ e (edgeDiff u v (x (t - τ e t)) e))) (hsec : ∀ e z, 0 ≤ (ψ e z - gammaOsm * z) * (gammaMax * z - ψ e z)) :
    ∃ q r κ : ℝ, 0 ≤ q ∧ q < r ∧ 0 < κ ∧ (∀ t, (1 / 2 : ℝ) * (∑ i : V, x t i ^ 2) ≤ coupledLK u v x x' τ q r tauBar t) ∧
      (∀ t₁ t₂, t₁ ≤ t₂ → coupledLK u v x x' τ q r tauBar t₂ ≤ coupledLK u v x x' τ q r tauBar t₁ - κ * ∫ s in t₁..t₂, ∑ e : E, edgeDiff u v (x s) e ^ 2) ∧
      (∀ t₁ t₂, t₁ < t₂ → (∃ c ∈ Set.Icc t₁ t₂, ∃ e : E, edgeDiff u v (x c) e ≠ 0) → coupledLK u v x x' τ q r tauBar t₂ < coupledLK u v x x' τ q r tauBar t₁) := by
  generalize hγ_def : dopplerEta doppler muMinus * gammaMax = gammaEff
  generalize hρ_def : dopplerRho doppler muPlus muMinus rhoSec = rhoEff
  generalize ha_def : tauBar * gammaEff * lamMax = a
  have hgm : 0 < gammaMax := hgo.trans_le hgg
  have hr0 : 0 < rhoSec := hrho ▸ div_pos hgo hgm
  have hge0 : 0 < gammaEff := by
    rw [← hγ_def]; cases doppler
    · simpa [dopplerEta] using hgm
    · exact mul_pos (by simp only [dopplerEta, ↓reduceIte]; linarith) hgm
  have hre0 : 0 < rhoEff := by
    rw [← hρ_def]; cases doppler
    · simpa [dopplerRho] using hr0
    · exact mul_pos (div_pos (sub_pos.mpr hmp1) (by linarith)) hr0
  have hre1 : rhoEff ≤ 1 := by
    have hr1 : rhoSec ≤ 1 := hrho ▸ (div_le_one hgm).mpr hgg
    rw [← hρ_def]; cases doppler
    · simpa [dopplerRho] using hr1
    · simp only [dopplerRho, ↓reduceIte]
      exact ((mul_le_mul_of_nonneg_right ((div_le_one (by linarith)).mpr (by linarith)) hr0.le).trans_eq (one_mul _)).trans hr1
  have ha : a < hThm3Eff muPlus rhoEff := by
    have hlt := (lt_div_iff₀ (mul_pos hge0 hlam)).mp (by simpa only [wirtingerRccCeiling, hThm3, ← hγ_def, ← hρ_def] using htb_ceil)
    simpa only [← ha_def, ← hρ_def, mul_assoc] using hlt
  have ha0 : 0 < a := by rw [← ha_def]; exact mul_pos (mul_pos htb0 hge0) hlam
  obtain ⟨qt, rt, cDiss, epsDelta, hqt0, hqr, hc0, he0, hdiss⟩ := lk_edge_dissipation hmp0 hmp1 hre0 hre1 hge0 ha0 ha
  generalize hq_def : qt * gammaEff = q
  generalize hr_def : rt * gammaEff = r
  generalize hk_def : min cDiss epsDelta / 2 = κ
  have hq0 : 0 ≤ q := by rw [← hq_def]; exact mul_nonneg hqt0 hge0.le
  have hqr' : q < r := by rw [← hq_def, ← hr_def]; exact mul_lt_mul_of_pos_right hqr hge0
  have hk0 : 0 < κ := by rw [← hk_def]; exact div_pos (lt_min hc0 he0) zero_lt_two
  let z : ℝ → E → ℝ := fun t e => edgeDiff u v (x t) e
  let z' : ℝ → E → ℝ := fun t e => edgeDiff u v (x' t) e
  have hcx : ∀ i, Continuous (fun t => x t i) := fun i => continuous_iff_continuousAt.mpr fun t => (hx t i).continuousAt
  have hcz : ∀ e, Continuous (fun t => z t e) := fun e => (hcx _).sub (hcx _)
  have hcz' : ∀ e, Continuous (fun t => z' t e) := fun e => (hcx' _).sub (hcx' _)
  have hsc : Continuous (fun s => ∑ e : E, z s e ^ 2) := by fun_prop
  have hle_fn : ∀ t₁ t₂, t₁ ≤ t₂ → coupledLK u v x x' τ q r tauBar t₂ ≤ coupledLK u v x x' τ q r tauBar t₁ - κ * ∫ s in t₁..t₂, ∑ e : E, z s e ^ 2 := by
    have hW_deriv : ∀ t, HasDerivAt (fun u0 => coupledLK u v x x' τ q r tauBar u0 + κ * ∫ s in 0..u0, ∑ e : E, z s e ^ 2)
        ((∑ i : V, x t i * x' t i) + (q / 2) * ∑ e : E, (z t e ^ 2 - z (t - τ e t) e ^ 2 * (1 - τ' e t)) +
          (r / 2) * tauBar * ∑ e : E, (tauBar * z' t e ^ 2 - ∫ s in (t - tauBar)..t, z' s e ^ 2) + κ * ∑ e : E, z t e ^ 2) t := fun t => by
      have hd0 : HasDerivAt (fun y => (1 / 2 : ℝ) * ∑ i : V, x y i ^ 2) (∑ i : V, x t i * x' t i) t := by
        refine ((HasDerivAt.fun_sum fun i (_ : i ∈ (Finset.univ : Finset V)) => (hx t i).fun_pow 2).const_mul (1 / 2 : ℝ)).congr_deriv ?_
        rw [Finset.mul_sum]; exact Finset.sum_congr rfl fun i _ => by ring
      exact ((hd0.fun_add ((HasDerivAt.fun_sum fun e (_ : e ∈ (Finset.univ : Finset E)) =>
        hasDerivAt_delayIntegral_window ((hcz e).pow 2) (hτd e t).1).const_mul (q / 2))).fun_add
        ((HasDerivAt.fun_sum fun e (_ : e ∈ (Finset.univ : Finset E)) =>
          hasDerivAt_doubleIntegral_window ((hcz' e).pow 2) tauBar t).const_mul ((r / 2) * tauBar))).fun_add
        ((integral_hasDerivAt_right (hsc.intervalIntegrable 0 t) (hsc.stronglyMeasurableAtFilter _ _) hsc.continuousAt).const_mul κ)
    have hW_anti : Antitone (fun u0 => coupledLK u v x x' τ q r tauBar u0 + κ * ∫ s in 0..u0, ∑ e : E, z s e ^ 2) :=
      antitone_of_hasDerivAt_nonpos hW_deriv fun t =>
        coupledLK_pointwise_deriv_nonpos u v hlam hray hgo hgg hrho htb0 doppler muPlus muMinus hge0 hq0 hqr' hk0
          hγ_def.symm hρ_def.symm ha_def.symm hq_def.symm hr_def.symm hk_def.symm hgm hmp0 hmp1 hmm hdiss
          x x' τ τ' ψ hx hτ hτd hode hsec z z' (fun _ _ => rfl) (fun _ _ => rfl) hcx hcx' t
    intro t₁ t₂ hle
    have hm := hW_anti hle
    dsimp only at hm
    rw [← integral_add_adjacent_intervals (μ := volume) (hsc.intervalIntegrable 0 t₁) (hsc.intervalIntegrable t₁ t₂), mul_add] at hm
    linarith
  refine ⟨q, r, κ, hq0, hqr', hk0, fun t => (coupledLK_pos u v x x' τ hq0 (hq0.trans hqr'.le) htb0 fun e => (hτ e t).1).1, hle_fn, fun t₁ t₂ hlt ⟨c, hc, e, hne⟩ => ?_⟩
  have hint_pos : 0 < ∫ s in t₁..t₂, ∑ e : E, z s e ^ 2 := by
    simpa using integral_lt_integral_of_continuousOn_of_le_of_exists_lt hlt continuousOn_const hsc.continuousOn
      (fun s _ => Finset.sum_nonneg fun _ _ => sq_nonneg _)
      ⟨c, hc, Finset.sum_pos' (fun _ _ => sq_nonneg _) ⟨e, Finset.mem_univ e, sq_pos_of_ne_zero hne⟩⟩
  linarith [hle_fn t₁ t₂ hlt.le, mul_pos hk0 hint_pos]
end CoupledGraphLK

section SpectralBridge

open SimpleGraph

/-- `(u, v)` is a faithful 1-to-1 orientation of the undirected edges of `G`:
every edge index `e : E` joins adjacent vertices `G.Adj (u e) (v e)`, and every adjacent
pair `(i, j)` arises from a unique `e : E` in either direction. -/
def IsGraphOrientation {V E : Type*} (G : SimpleGraph V) (u v : E → V) : Prop :=
  (∀ e : E, G.Adj (u e) (v e)) ∧
  (∀ i j : V, G.Adj i j → ∃! e : E, (u e = i ∧ v e = j) ∨ (u e = j ∧ v e = i))

private lemma sum_adjPairs_swap {V : Type*} [Fintype V] [DecidableEq V]
    (G : SimpleGraph V) [DecidableRel G.Adj] (f : V → V → ℝ) :
    ∑ p ∈ (Finset.univ : Finset (V × V)).filter (fun p => G.Adj p.1 p.2), f p.1 p.2 =
      ∑ p ∈ (Finset.univ : Finset (V × V)).filter (fun p => G.Adj p.1 p.2), f p.2 p.1 := by
  refine Finset.sum_bij (fun p _ => (p.2, p.1)) ?_ ?_ ?_ ?_
  · intro p hp
    simp only [Finset.mem_filter, Finset.mem_univ, true_and] at hp ⊢
    exact hp.symm
  · intro p₁ _ p₂ _ h
    ext
    · exact congrArg Prod.snd h
    · exact congrArg Prod.fst h
  · intro q hq
    refine ⟨(q.2, q.1), ?_, rfl⟩
    simp only [Finset.mem_filter, Finset.mem_univ, true_and] at hq ⊢
    exact hq.symm
  · intro _ _
    rfl

private lemma sum_adjPairs_eq_nested {V : Type*} [Fintype V] [DecidableEq V]
    (G : SimpleGraph V) [DecidableRel G.Adj] (f : V → V → ℝ) :
    ∑ p ∈ (Finset.univ : Finset (V × V)).filter (fun p => G.Adj p.1 p.2), f p.1 p.2 =
      ∑ i : V, ∑ j ∈ G.neighborFinset i, f i j := by
  rw [Finset.sum_filter, Fintype.sum_prod_type]
  refine Finset.sum_congr rfl fun i _ => ?_
  rw [← Finset.sum_filter]
  refine Finset.sum_congr ?_ fun _ _ => rfl
  ext j
  simp [G.mem_neighborFinset]

theorem lapMatrix_quad_eq_half_sum_adj_sq {V : Type*} [Fintype V] [DecidableEq V]
    (G : SimpleGraph V) [DecidableRel G.Adj] (y : V → ℝ) :
    2 * (y ⬝ᵥ (G.lapMatrix ℝ *ᵥ y)) =
      ∑ p ∈ (Finset.univ : Finset (V × V)).filter (fun p => G.Adj p.1 p.2), (y p.1 - y p.2) ^ 2 := by
  let E2 := (Finset.univ : Finset (V × V)).filter (fun p => G.Adj p.1 p.2)
  have h1 : y ⬝ᵥ (G.lapMatrix ℝ *ᵥ y) = ∑ p ∈ E2, y p.1 * (y p.1 - y p.2) := by
    simp only [dotProduct, G.lapMatrix_mulVec_apply', Finset.mul_sum]
    exact (sum_adjPairs_eq_nested G (fun i j => y i * (y i - y j))).symm
  have h2 : ∑ p ∈ E2, y p.1 * (y p.1 - y p.2) = ∑ p ∈ E2, y p.2 * (y p.2 - y p.1) :=
    sum_adjPairs_swap G (fun i j => y i * (y i - y j))
  calc 2 * (y ⬝ᵥ (G.lapMatrix ℝ *ᵥ y))
      = ∑ p ∈ E2, y p.1 * (y p.1 - y p.2) + ∑ p ∈ E2, y p.2 * (y p.2 - y p.1) := by linarith
    _ = ∑ p ∈ E2, (y p.1 * (y p.1 - y p.2) + y p.2 * (y p.2 - y p.1)) :=
        (Finset.sum_add_distrib).symm
    _ = ∑ p ∈ E2, (y p.1 - y p.2) ^ 2 :=
        Finset.sum_congr rfl fun p _ => by ring

/-- Exact equivalence between oriented incidence edge-difference energy `∑ e, edgeDiff u v y e ^ 2`
and the undirected graph Laplacian quadratic form `y ⬝ᵥ (G.lapMatrix ℝ *ᵥ y)`. -/
theorem simpleGraph_edgeDiff_sq_eq_lapMatrix_quad {V E : Type*}
    [Fintype V] [DecidableEq V] [Fintype E]
    (G : SimpleGraph V) [DecidableRel G.Adj] {u v : E → V}
    (hor : IsGraphOrientation G u v) (y : V → ℝ) :
    ∑ e : E, edgeDiff u v y e ^ 2 = y ⬝ᵥ (G.lapMatrix ℝ *ᵥ y) := by
  let E2 := (Finset.univ : Finset (V × V)).filter (fun p => G.Adj p.1 p.2)
  let toPair : E ⊕ E → V × V
    | Sum.inl e => (u e, v e)
    | Sum.inr e => (v e, u e)
  have hbij :
      ∑ x : E ⊕ E, (y (toPair x).1 - y (toPair x).2) ^ 2 =
        ∑ p ∈ E2, (y p.1 - y p.2) ^ 2 := by
    refine Finset.sum_bij (fun x _ => toPair x) ?_ ?_ ?_ ?_
    · intro x _
      rcases x with e | e <;> simp only [Finset.mem_filter, Finset.mem_univ, true_and, E2, toPair]
      · exact hor.1 e
      · exact (hor.1 e).symm
    · intro x₁ _ x₂ _ heq
      rcases x₁ with e₁ | e₁ <;> rcases x₂ with e₂ | e₂ <;> dsimp only [toPair] at heq
      · have h12 : e₁ = e₂ := by
          obtain ⟨e, _, he_uniq⟩ := hor.2 (u e₁) (v e₁) (hor.1 e₁)
          exact (he_uniq e₁ (Or.inl ⟨rfl, rfl⟩)).trans
            (he_uniq e₂ (Or.inl ⟨(congrArg Prod.fst heq).symm, (congrArg Prod.snd heq).symm⟩)).symm
        exact congrArg Sum.inl h12
      · have h12 : e₁ = e₂ := by
          obtain ⟨e, _, he_uniq⟩ := hor.2 (u e₁) (v e₁) (hor.1 e₁)
          exact (he_uniq e₁ (Or.inl ⟨rfl, rfl⟩)).trans
            (he_uniq e₂ (Or.inr ⟨(congrArg Prod.snd heq).symm, (congrArg Prod.fst heq).symm⟩)).symm
        subst h12
        exact False.elim ((hor.1 e₁).ne (congrArg Prod.fst heq))
      · have h12 : e₁ = e₂ := by
          obtain ⟨e, _, he_uniq⟩ := hor.2 (u e₁) (v e₁) (hor.1 e₁)
          exact (he_uniq e₁ (Or.inl ⟨rfl, rfl⟩)).trans
            (he_uniq e₂ (Or.inr ⟨(congrArg Prod.fst heq).symm, (congrArg Prod.snd heq).symm⟩)).symm
        subst h12
        exact False.elim ((hor.1 e₁).ne (congrArg Prod.snd heq))
      · have h12 : e₁ = e₂ := by
          obtain ⟨e, _, he_uniq⟩ := hor.2 (u e₁) (v e₁) (hor.1 e₁)
          exact (he_uniq e₁ (Or.inl ⟨rfl, rfl⟩)).trans
            (he_uniq e₂ (Or.inl ⟨(congrArg Prod.snd heq).symm, (congrArg Prod.fst heq).symm⟩)).symm
        exact congrArg Sum.inr h12
    · intro p hp
      simp only [Finset.mem_filter, Finset.mem_univ, true_and, E2] at hp
      obtain ⟨e, he, _⟩ := hor.2 p.1 p.2 hp
      rcases he with ⟨h1, h2⟩ | ⟨h1, h2⟩
      · exact ⟨Sum.inl e, Finset.mem_univ _, by ext <;> simp [toPair, h1, h2]⟩
      · exact ⟨Sum.inr e, Finset.mem_univ _, by ext <;> simp [toPair, h1, h2]⟩
    · intro _ _
      rfl
  have hsum : ∑ x : E ⊕ E, (y (toPair x).1 - y (toPair x).2) ^ 2 = 2 * ∑ e : E, edgeDiff u v y e ^ 2 := by
    rw [Fintype.sum_sum_type]
    have hrev : ∀ e : E, (y (v e) - y (u e)) ^ 2 = edgeDiff u v y e ^ 2 := fun e => by
      dsimp only [edgeDiff]; ring
    simp only [toPair, edgeDiff] at hrev ⊢
    have h2 : ∑ e : E, (y (v e) - y (u e)) ^ 2 = ∑ e : E, (y (u e) - y (v e)) ^ 2 :=
      Finset.sum_congr rfl fun e _ => hrev e
    linarith
  have hquad := lapMatrix_quad_eq_half_sum_adj_sq G y
  linarith

/-- Composes `simpleGraph_edgeDiff_sq_eq_lapMatrix_quad` with `Spectral.anderson_morley_rayleigh`
to instantiate the Wirtinger–RCC spectral bound `∑ e, edgeDiff u v y e ^ 2 ≤ max_{i~j} (d_i + d_j) * (y ⬝ᵥ y)`. -/
theorem simpleGraph_edgeDiff_sq_le_anderson_morley {V E : Type*}
    [Fintype V] [DecidableEq V] [Fintype E]
    (G : SimpleGraph V) [DecidableRel G.Adj] {u v : E → V}
    (hor : IsGraphOrientation G u v) (y : V → ℝ) :
    ∑ e : E, edgeDiff u v y e ^ 2 ≤ StochologyMathlib.Spectral.maxAdjDegreeSum G * (y ⬝ᵥ y) := by
  rw [simpleGraph_edgeDiff_sq_eq_lapMatrix_quad G hor y]
  exact StochologyMathlib.Spectral.anderson_morley_rayleigh G y

/-- Every nonempty oriented simple graph automatically has strictly positive Anderson–Morley ceiling `max_{i~j}(d_i + d_j) > 0`. -/
theorem maxAdjDegreeSum_pos_of_orientation {V E : Type*}
    [Fintype V] [DecidableEq V] [Nonempty E]
    (G : SimpleGraph V) [DecidableRel G.Adj] {u v : E → V}
    (hor : IsGraphOrientation G u v) :
    0 < StochologyMathlib.Spectral.maxAdjDegreeSum G := by
  let e0 : E := Classical.arbitrary E
  have hadj : G.Adj (u e0) (v e0) := hor.1 e0
  have hdeg : 0 < G.degree (u e0) := by
    rw [← G.card_neighborFinset_eq_degree]
    exact Finset.card_pos.mpr ⟨v e0, (G.mem_neighborFinset _ _).mpr hadj⟩
  have hsum_pos : (0 : ℝ) < (G.degree (u e0) + G.degree (v e0) : ℝ) := by positivity
  exact lt_of_lt_of_le hsum_pos (StochologyMathlib.Spectral.degree_add_le_maxAdjDegreeSum G hadj)

/-- End-to-end contraction theorem linking `Spectral.lean` (Anderson–Morley degree-pair bound)
to `coupledLK_contractive_monotone` for any oriented simple graph `(G, u, v)`. -/
theorem coupledLK_contractive_monotone_simpleGraph {V E : Type*}
    [Fintype V] [DecidableEq V] [Fintype E] [Nonempty E]
    (G : SimpleGraph V) [DecidableRel G.Adj] {u v : E → V}
    (hor : IsGraphOrientation G u v) (doppler : Bool)
    {muPlus muMinus rhoSec gammaOsm gammaMax tauBar : ℝ}
    (hmp0 : 0 ≤ muPlus) (hmp1 : muPlus < 1) (hmm : 0 ≤ muMinus)
    (hgo : 0 < gammaOsm) (hgg : gammaOsm ≤ gammaMax) (hrho : rhoSec = gammaOsm / gammaMax)
    (htb0 : 0 < tauBar)
    (htb_ceil : tauBar < wirtingerRccCeiling doppler muPlus muMinus rhoSec gammaMax
      (StochologyMathlib.Spectral.maxAdjDegreeSum G))
    (x x' : ℝ → V → ℝ) (τ τ' : E → ℝ → ℝ) (ψ : E → ℝ → ℝ)
    (hx : ∀ t i, HasDerivAt (fun s => x s i) (x' t i) t)
    (hcx' : ∀ i, Continuous (fun t => x' t i))
    (hτ : ∀ e t, 0 ≤ τ e t ∧ τ e t ≤ tauBar)
    (hτd : ∀ e t, HasDerivAt (τ e) (τ' e t) t ∧ -muMinus ≤ τ' e t ∧ τ' e t ≤ muPlus)
    (hode : ∀ t, x' t = -incidenceMulVec u v (fun e => ψ e (edgeDiff u v (x (t - τ e t)) e)))
    (hsec : ∀ e z, 0 ≤ (ψ e z - gammaOsm * z) * (gammaMax * z - ψ e z)) :
    ∃ q r κ : ℝ, 0 ≤ q ∧ q < r ∧ 0 < κ ∧
      (∀ t, (1 / 2 : ℝ) * (∑ i : V, x t i ^ 2) ≤ coupledLK u v x x' τ q r tauBar t) ∧
      (∀ t₁ t₂, t₁ ≤ t₂ → coupledLK u v x x' τ q r tauBar t₂ ≤
        coupledLK u v x x' τ q r tauBar t₁ - κ * ∫ s in t₁..t₂, ∑ e : E, edgeDiff u v (x s) e ^ 2) ∧
      (∀ t₁ t₂, t₁ < t₂ → (∃ c ∈ Set.Icc t₁ t₂, ∃ e : E, edgeDiff u v (x c) e ≠ 0) →
        coupledLK u v x x' τ q r tauBar t₂ < coupledLK u v x x' τ q r tauBar t₁) :=
  coupledLK_contractive_monotone u v (maxAdjDegreeSum_pos_of_orientation G hor)
    (fun y => simpleGraph_edgeDiff_sq_le_anderson_morley G hor y)
    doppler hmp0 hmp1 hmm hgo hgg hrho htb0 htb_ceil x x' τ τ' ψ hx hcx' hτ hτd hode hsec

end SpectralBridge

end StochologyMathlib.WirtingerRCC
