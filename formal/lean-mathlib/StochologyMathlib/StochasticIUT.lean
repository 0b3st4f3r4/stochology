module

public import Mathlib.MeasureTheory.Integral.Bochner.Basic

/-!
# Intersection-Union Test Validity and Minimum-Estimator Negative Bias

Formalizes Appendix A.6 item 25:
1. Intersection-Union Test (IUT) Type-I error validity over composite unions `⋃ Θ_m`.
2. Simultaneous confidence-rectangle minimum band `min L ≤ min θ ≤ min U`.
3. Concave minimum-estimator negative bias `b_min(θ̂) ≤ 0` (`𝔼[min_i θ̂_i] ≤ min_i 𝔼[θ̂_i]`)
   and exact excess-loss representation.
-/

@[expose] public section

namespace StochologyMathlib.Stochastic

open MeasureTheory Finset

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

end StochologyMathlib.Stochastic
