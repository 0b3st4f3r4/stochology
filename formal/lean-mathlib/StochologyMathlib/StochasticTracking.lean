module

public import Mathlib.Analysis.Convex.Integral
public import Mathlib.Analysis.Convex.Jensen
public import Mathlib.Analysis.Calculus.MeanValue

/-!
# Jensen Gap and Hybrid RFDE–CRDT 1-Lipschitz Tracking Bound

Formalizes:
1. Non-negativity of the Jensen gap `Δ_J = 𝔼[f(X)] - f(𝔼[X]) ≥ 0` for finite convex
   combinations (Appendix A.2 item 12) and Bochner expectations on probability spaces.
2. Coordinate minimum 1-Lipschitz continuity with respect to `‖·‖_∞` and the hybrid
   RFDE–CRDT delayed-state tracking bound `|M(ŝ_i(t)) - M(s(t))| ≤ D_max * B`
   (Appendix A.6 item 26a).
-/

@[expose] public section

namespace StochologyMathlib.Stochastic

open MeasureTheory Finset

section JensenGap

/-- Finite-sum Jensen gap: `0 ≤ (∑ i ∈ t, w_i • f(x_i)) - f(∑ i ∈ t, w_i • x_i)`. -/
noncomputable def jensenGapFinset {E : Type*} [AddCommGroup E] [Module ℝ E]
    {ι : Type*} (f : E → ℝ) (t : Finset ι) (w : ι → ℝ) (x : ι → E) : ℝ :=
  (∑ i ∈ t, w i * f (x i)) - f (∑ i ∈ t, w i • x i)

/-- Non-negativity of the finite-sum Jensen gap for a convex function `f` on `s`. -/
theorem jensenGapFinset_nonneg {E : Type*} [AddCommGroup E] [Module ℝ E]
    {ι : Type*} {s : Set E} {f : E → ℝ} (hf : ConvexOn ℝ s f)
    {t : Finset ι} {w : ι → ℝ} {x : ι → E}
    (hw₀ : ∀ i ∈ t, 0 ≤ w i) (hw₁ : ∑ i ∈ t, w i = 1) (hx : ∀ i ∈ t, x i ∈ s) :
    0 ≤ jensenGapFinset f t w x := by
  have h := hf.map_sum_le hw₀ hw₁ hx
  simp only [smul_eq_mul] at h
  exact sub_nonneg.mpr h

/-- Measure-theoretic Jensen gap `Δ_J = 𝔼[f(X)] - f(𝔼[X])`. -/
noncomputable def jensenGap {Ω E : Type*} [MeasurableSpace Ω] [NormedAddCommGroup E]
    [NormedSpace ℝ E] [CompleteSpace E] (μ : Measure Ω) (f : E → ℝ) (X : Ω → E) : ℝ :=
  (∫ ω, f (X ω) ∂μ) - f (∫ ω, X ω ∂μ)

/-- Non-negativity of the measure-theoretic Jensen gap `Δ_J ≥ 0` on a probability space. -/
theorem jensenGap_nonneg {Ω E : Type*} [MeasurableSpace Ω] [NormedAddCommGroup E]
    [NormedSpace ℝ E] [CompleteSpace E] {μ : Measure Ω} [IsProbabilityMeasure μ]
    {s : Set E} {f : E → ℝ} (hf : ConvexOn ℝ s f) (hfc : ContinuousOn f s) (hsc : IsClosed s)
    {X : Ω → E} (hXs : ∀ᵐ ω ∂μ, X ω ∈ s) (hXi : Integrable X μ)
    (hfXi : Integrable (f ∘ X) μ) :
    0 ≤ jensenGap μ f X :=
  sub_nonneg.mpr (hf.map_integral_le hfc hsc hXs hXi hfXi)

end JensenGap

section RFDETracking

/-- The coordinate minimum `M(x) = min_{m} x_m` on a nonempty finite product is 1-Lipschitz
with respect to the `ℓ_∞` norm `‖·‖`. -/
theorem coordinateMin_one_lipschitz {ι : Type*} [Fintype ι] [Nonempty ι]
    (x y : ι → ℝ) :
    |Finset.univ.inf' Finset.univ_nonempty x - Finset.univ.inf' Finset.univ_nonempty y| ≤
      ‖x - y‖ := by
  have hle : ∀ u v : ι → ℝ,
      Finset.univ.inf' Finset.univ_nonempty u - Finset.univ.inf' Finset.univ_nonempty v ≤
        ‖u - v‖ := fun u v => by
    have hpt : ∀ m : ι, Finset.univ.inf' Finset.univ_nonempty u ≤ v m + ‖u - v‖ := fun m => by
      have hm : |u m - v m| ≤ ‖u - v‖ := by
        simpa [Pi.sub_apply, Real.norm_eq_abs] using norm_le_pi_norm (u - v) m
      linarith [(abs_le.mp hm).2, Finset.inf'_le u (Finset.mem_univ m)]
    have hinf : Finset.univ.inf' Finset.univ_nonempty u ≤
        Finset.univ.inf' Finset.univ_nonempty (fun m => v m + ‖u - v‖) :=
      Finset.le_inf' Finset.univ_nonempty _ fun m _ => hpt m
    have hshift : Finset.univ.inf' Finset.univ_nonempty (fun m => v m + ‖u - v‖) =
        Finset.univ.inf' Finset.univ_nonempty v + ‖u - v‖ := by
      refine le_antisymm ?_ ?_
      · obtain ⟨m, _, hm⟩ := Finset.exists_mem_eq_inf' Finset.univ_nonempty v
        rw [hm]; exact Finset.inf'_le (fun m => v m + ‖u - v‖) (Finset.mem_univ m)
      · exact Finset.le_inf' Finset.univ_nonempty _ fun m _ =>
          by linarith [Finset.inf'_le v (Finset.mem_univ m)]
    linarith [hinf, hshift]
  refine abs_le.mpr ⟨?_, hle x y⟩
  have hsym := hle y x
  rw [norm_sub_rev] at hsym
  linarith

/-- Hybrid RFDE–CRDT 1-Lipschitz tracking bound (Appendix A.6 item 26a):
if `M` is 1-Lipschitz w.r.t. `‖·‖_∞`, delays satisfy `0 ≤ d_k ≤ D_max`, and
`‖s'(ξ)‖_∞ ≤ B` on `[t - D_max, t]`, then `|M(ŝ(t)) - M(s(t))| ≤ D_max * B`. -/
theorem rfde_crdt_tracking_bound {ι : Type*} [Fintype ι] [Nonempty ι]
    {M : (ι → ℝ) → ℝ} (hM : ∀ x y, |M x - M y| ≤ ‖x - y‖)
    {s s' : ℝ → (ι → ℝ)} {t Dmax B : ℝ}
    (hD : 0 ≤ Dmax) (hB : 0 ≤ B)
    (hs : ∀ ξ ∈ Set.Icc (t - Dmax) t, HasDerivWithinAt s (s' ξ) (Set.Icc (t - Dmax) t) ξ)
    (hbound : ∀ ξ ∈ Set.Icc (t - Dmax) t, ‖s' ξ‖ ≤ B)
    {d : ι → ℝ} (hd : ∀ k, 0 ≤ d k ∧ d k ≤ Dmax) :
    |M (fun k => s (t - d k) k) - M (s t)| ≤ Dmax * B := by
  have ht_mem : t ∈ Set.Icc (t - Dmax) t := ⟨by linarith, le_rfl⟩
  have hpi : ‖(fun k => s (t - d k) k) - s t‖ ≤ Dmax * B := by
    rw [pi_norm_le_iff_of_nonneg (mul_nonneg hD hB)]
    intro k
    have hdk_mem : t - d k ∈ Set.Icc (t - Dmax) t := ⟨by linarith [(hd k).2], by linarith [(hd k).1]⟩
    have hmvt := (convex_Icc (t - Dmax) t).norm_image_sub_le_of_norm_hasDerivWithin_le
      hs hbound ht_mem hdk_mem
    have hcomp : ‖(s (t - d k) - s t) k‖ ≤ ‖s (t - d k) - s t‖ := norm_le_pi_norm _ k
    have hdist : ‖(t - d k) - t‖ = d k := by
      rw [sub_sub_cancel_left, norm_neg, Real.norm_of_nonneg (hd k).1]
    rw [hdist] at hmvt
    calc ‖((fun k => s (t - d k) k) - s t) k‖
        = ‖(s (t - d k) - s t) k‖ := rfl
      _ ≤ ‖s (t - d k) - s t‖ := hcomp
      _ ≤ B * d k := hmvt
      _ ≤ B * Dmax := mul_le_mul_of_nonneg_left (hd k).2 hB
      _ = Dmax * B := mul_comm B Dmax
  exact le_trans (hM _ _) hpi

/-- Specialization of `rfde_crdt_tracking_bound` to the common coordinate minimum `min_k s_k`. -/
theorem rfde_crdt_min_tracking_bound {ι : Type*} [Fintype ι] [Nonempty ι]
    {s s' : ℝ → (ι → ℝ)} {t Dmax B : ℝ}
    (hD : 0 ≤ Dmax) (hB : 0 ≤ B)
    (hs : ∀ ξ ∈ Set.Icc (t - Dmax) t, HasDerivWithinAt s (s' ξ) (Set.Icc (t - Dmax) t) ξ)
    (hbound : ∀ ξ ∈ Set.Icc (t - Dmax) t, ‖s' ξ‖ ≤ B)
    {d : ι → ℝ} (hd : ∀ k, 0 ≤ d k ∧ d k ≤ Dmax) :
    |Finset.univ.inf' Finset.univ_nonempty (fun k => s (t - d k) k) -
      Finset.univ.inf' Finset.univ_nonempty (s t)| ≤ Dmax * B :=
  rfde_crdt_tracking_bound coordinateMin_one_lipschitz hD hB hs hbound hd

end RFDETracking

end StochologyMathlib.Stochastic
