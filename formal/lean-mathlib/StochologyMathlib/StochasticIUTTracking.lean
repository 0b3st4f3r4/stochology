module

public import Mathlib.Analysis.Convex.Integral
public import Mathlib.Analysis.Calculus.MeanValue

/-!
# Intersection-Union Test Validity, Minimum-Estimator Bias, Jensen Gap, and RFDE–CRDT Tracking

Combines two compact stochastic foundations under `StochologyMathlib.Stochastic`:
1. Appendix A.6 item 25 (`IUT`): Intersection-Union Test (IUT) Type-I error validity over
   composite unions `⋃ Θ_m`, simultaneous confidence-rectangle minimum band, and concave
   minimum-estimator negative bias `b_min(θ̂) ≤ 0` with exact excess-loss representation.
2. Appendix A.2 item 12 & A.6 item 26a (`JensenGap`, `RFDETracking`): non-negativity of the
   finite-sum and probability-space Jensen gap `Δ_J = 𝔼[f(X)] - f(𝔼[X]) ≥ 0`, coordinate
   minimum 1-Lipschitz continuity w.r.t. `‖·‖_∞`, and hybrid RFDE–CRDT tracking bound
   `|M(ŝ_i(t)) - M(s(t))| ≤ D_max * B`.
-/

@[expose] public section

namespace StochologyMathlib.Stochastic

open MeasureTheory Finset

section IUT

/-- Intersection-Union Test (IUT) validity: if each marginal region `R m` has Type-I error
at most `α` on `Θ₀ m`, then `⋂ m, R m` has Type-I error at most `α` over `⋃ m, Θ₀ m`. -/
theorem iut_validity {Θ Ω ι : Type*} [MeasurableSpace Ω]
    (P : Θ → Measure Ω) (Θ₀ : ι → Set Θ) (R : ι → Set Ω) (α : ENNReal)
    (hmarg : ∀ m, ∀ θ ∈ Θ₀ m, P θ (R m) ≤ α) :
    ∀ θ ∈ ⋃ m, Θ₀ m, P θ (⋂ m, R m) ≤ α := by
  rintro θ hθ
  rw [Set.mem_iUnion] at hθ
  rcases hθ with ⟨m, hm⟩
  exact le_trans (measure_mono (Set.iInter_subset R m)) (hmarg m θ hm)

/-- Supremum IUT Type-I error bound `⨆ θ ∈ ⋃ m, Θ₀ m, P_θ(⋂ m, R m) ≤ α`. -/
theorem iut_iSup_validity {Θ Ω ι : Type*} [MeasurableSpace Ω]
    (P : Θ → Measure Ω) (Θ₀ : ι → Set Θ) (R : ι → Set Ω) (α : ENNReal)
    (hmarg : ∀ m, ∀ θ ∈ Θ₀ m, P θ (R m) ≤ α) :
    ⨆ θ ∈ ⋃ m, Θ₀ m, P θ (⋂ m, R m) ≤ α :=
  iSup₂_le fun θ hθ => iut_validity P Θ₀ R α hmarg θ hθ

/-- Real-valued `Measure.real` IUT validity over finite measures. -/
theorem iut_validity_real {Θ Ω ι : Type*} [MeasurableSpace Ω]
    (P : Θ → Measure Ω) [∀ θ, IsFiniteMeasure (P θ)]
    (Θ₀ : ι → Set Θ) (R : ι → Set Ω) (α : ℝ)
    (hmarg : ∀ m, ∀ θ ∈ Θ₀ m, (P θ).real (R m) ≤ α) :
    ∀ θ ∈ ⋃ m, Θ₀ m, (P θ).real (⋂ m, R m) ≤ α := by
  rintro θ hθ
  rw [Set.mem_iUnion] at hθ
  rcases hθ with ⟨m, hm⟩
  exact le_trans (measureReal_mono (Set.iInter_subset R m)) (hmarg m θ hm)

/-- Confidence-rectangle minimum band: componentwise `[L_m, U_m]` induces `[min L, min U]`. -/
theorem conf_rect_min_band {ι : Type*} {s : Finset ι} (hs : s.Nonempty)
    {L θ U : ι → ℝ} (hband : ∀ m ∈ s, L m ≤ θ m ∧ θ m ≤ U m) :
    s.inf' hs L ≤ s.inf' hs θ ∧ s.inf' hs θ ≤ s.inf' hs U := by
  refine ⟨Finset.le_inf' hs _ fun m hm => le_trans (Finset.inf'_le L hm) (hband m hm).1,
    Finset.le_inf' hs _ fun m hm => le_trans (Finset.inf'_le θ hm) (hband m hm).2⟩

/-- Integrability of pointwise finite minimum over integrable estimators. -/
lemma integrable_inf' {Ω ι : Type*} [MeasurableSpace Ω] {μ : Measure Ω}
    {s : Finset ι} (hs : s.Nonempty) (θhat : ι → Ω → ℝ)
    (hint : ∀ m ∈ s, Integrable (θhat m) μ) :
    Integrable (fun ω => s.inf' hs (fun m => θhat m ω)) μ := by
  induction hs using Finset.Nonempty.cons_induction with
  | singleton a => simpa using hint a (Finset.mem_singleton_self a)
  | cons a s ha hne ih =>
    have hint_a := hint a (Finset.mem_cons_self a s)
    have hint_s := ih fun m hm => hint m (Finset.mem_cons_of_mem hm)
    have heq : (fun ω => (Finset.cons a s ha).inf' ⟨a, Finset.mem_cons_self a s⟩
        (fun m => θhat m ω)) =
        fun ω => min (θhat a ω) (s.inf' hne (fun m => θhat m ω)) := by
      ext ω; exact Finset.inf'_cons hne _
    rw [heq]
    exact hint_a.inf hint_s

/-- Negative bias of minimum estimator (`𝔼[min_i θ̂_i] ≤ min_i 𝔼[θ̂_i]`). -/
theorem min_estimator_bias_nonpos {Ω ι : Type*} [MeasurableSpace Ω] {μ : Measure Ω}
    {s : Finset ι} (hs : s.Nonempty) (θhat : ι → Ω → ℝ)
    (hint : ∀ m ∈ s, Integrable (θhat m) μ) :
    ∫ ω, s.inf' hs (fun m => θhat m ω) ∂μ ≤ s.inf' hs (fun m => ∫ ω, θhat m ω ∂μ) := by
  have hint_inf := integrable_inf' hs θhat hint
  refine Finset.le_inf' hs _ fun m hm => ?_
  exact integral_mono hint_inf (hint m hm) fun ω => Finset.inf'_le (fun i => θhat i ω) hm

/-- Exact concave plug-in bias identity:
`𝔼[min_m θ̂_m] - min_m 𝔼[θ̂_m] = - 𝔼[max_m (θ̂_{m*} - θ̂_m)]`
where `m* ∈ s` minimizes `m ↦ 𝔼[θ̂_m]`. -/
theorem min_estimator_bias_eq_neg_excess {Ω ι : Type*} [MeasurableSpace Ω] {μ : Measure Ω}
    {s : Finset ι} (hs : s.Nonempty) (θhat : ι → Ω → ℝ)
    (hint : ∀ m ∈ s, Integrable (θhat m) μ)
    {mStar : ι} (hmStar : mStar ∈ s)
    (hmin : ∀ m ∈ s, ∫ ω, θhat mStar ω ∂μ ≤ ∫ ω, θhat m ω ∂μ) :
    (∫ ω, s.inf' hs (fun m => θhat m ω) ∂μ) - s.inf' hs (fun m => ∫ ω, θhat m ω ∂μ) =
      -∫ ω, s.sup' hs (fun m => θhat mStar ω - θhat m ω) ∂μ := by
  have hinf_eq : s.inf' hs (fun m => ∫ ω, θhat m ω ∂μ) = ∫ ω, θhat mStar ω ∂μ :=
    le_antisymm (Finset.inf'_le _ hmStar) (Finset.le_inf' hs _ hmin)
  have hint_inf := integrable_inf' hs θhat hint
  have hpw : ∀ ω, s.sup' hs (fun m => θhat mStar ω - θhat m ω) =
      θhat mStar ω - s.inf' hs (fun m => θhat m ω) := fun ω => by
    refine le_antisymm ?_ ?_
    · exact Finset.sup'_le hs _ fun m hm => sub_le_sub_left (Finset.inf'_le (fun i => θhat i ω) hm) _
    · obtain ⟨m0, hm0, hm0_eq⟩ := Finset.exists_mem_eq_inf' hs (fun m => θhat m ω)
      rw [hm0_eq]
      exact Finset.le_sup' (fun m => θhat mStar ω - θhat m ω) hm0
  simp_rw [hpw]
  rw [hinf_eq, integral_sub (hint mStar hmStar) hint_inf]
  ring

end IUT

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
