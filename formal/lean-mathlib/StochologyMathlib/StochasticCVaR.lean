module

public import Mathlib.MeasureTheory.Integral.Bochner.SumMeasure

/-!
# Coherent Conditional Value-at-Risk (`CVaR_p`) via Rockafellar–Uryasev Representation

Formalizes the variational representation of `CVaR_p` (Rockafellar & Uryasev 2000;
Artzner et al. 1999; Appendix A.2 item 12):
  `CVaR_p(X) = inf_{ζ ∈ ℝ} { ζ + (1 - p)⁻¹ * 𝔼[max (X - ζ) 0] }`
for `p ∈ [0, 1)`, both for integrable random variables on general probability spaces and
for finite discrete distributions on `Fin n`:
- Lower bound `𝔼[X] ≤ CVaR_p(X)` (`cvar_ge_expectation`),
- All four Artzner coherence axioms (`cvar_mono`, `cvar_add_const`,
  `cvar_smul_nonneg`, `cvar_subadditive`) and convexity (`cvar_convex`),
- Equivalence `cvarFin_eq_cvar` between the discrete `Fin n` formula and the atomic
  probability measure `Measure.sum (fun i => ENNReal.ofReal (w i) • Measure.dirac i)`,
  yielding the four discrete coherence axioms (`cvarFin_mono`, `cvarFin_add_const`,
  `cvarFin_smul_nonneg`, `cvarFin_subadditive`).

Scope note: general `cvar` theorems assume two-sided `Integrable X μ` (stronger than Appendix
A's one-sided `𝔼[X⁺] < ∞`) and formalize the Rockafellar–Uryasev variational infimum, leaving
quantile-tail-integral equivalence outside current scope.
-/

@[expose] public section

namespace StochologyMathlib.Stochastic

open MeasureTheory Finset

section GeneralMeasure

/-- Rockafellar–Uryasev variational objective
`F_p(X, ζ) = ζ + (1 - p)⁻¹ * 𝔼[max (X - ζ) 0]`. -/
noncomputable def ruObjective {Ω : Type*} [MeasurableSpace Ω] (μ : Measure Ω)
    (p : ℝ) (X : Ω → ℝ) (ζ : ℝ) : ℝ :=
  ζ + (1 - p)⁻¹ * ∫ ω, max (X ω - ζ) 0 ∂μ

/-- Conditional Value-at-Risk at level `p ∈ [0, 1)` via Rockafellar–Uryasev infimum. -/
noncomputable def cvar {Ω : Type*} [MeasurableSpace Ω] (μ : Measure Ω)
    (p : ℝ) (X : Ω → ℝ) : ℝ :=
  sInf (Set.range (ruObjective μ p X))

lemma integrable_posPart_sub {Ω : Type*} [MeasurableSpace Ω] {μ : Measure Ω}
    [IsProbabilityMeasure μ] {X : Ω → ℝ} (hX : Integrable X μ) (ζ : ℝ) :
    Integrable (fun ω => max (X ω - ζ) 0) μ :=
  (hX.sub (integrable_const ζ)).pos_part

lemma ruObjective_ge_integral {Ω : Type*} [MeasurableSpace Ω] {μ : Measure Ω}
    [IsProbabilityMeasure μ] {p : ℝ} (hp0 : 0 ≤ p) (hp1 : p < 1)
    {X : Ω → ℝ} (hX : Integrable X μ) (ζ : ℝ) :
    ∫ ω, X ω ∂μ ≤ ruObjective μ p X ζ := by
  have h1p_pos : 0 < 1 - p := sub_pos.mpr hp1
  have h1p_le : 1 - p ≤ 1 := sub_le_self 1 hp0
  have hinv_ge : 1 ≤ (1 - p)⁻¹ := (one_le_inv₀ h1p_pos).mpr h1p_le
  have hpt : ∀ ω, X ω ≤ ζ + (1 - p)⁻¹ * max (X ω - ζ) 0 := fun ω => by
    by_cases h : X ω ≤ ζ
    · simp [h]
    · have hpos : 0 < X ω - ζ := sub_pos.mpr (lt_of_not_ge h)
      rw [max_eq_left (le_of_lt hpos)]
      nlinarith
  have hInt : Integrable (fun ω => ζ + (1 - p)⁻¹ * max (X ω - ζ) 0) μ :=
    (integrable_const ζ).add ((integrable_posPart_sub hX ζ).const_mul _)
  calc ∫ ω, X ω ∂μ
      ≤ ∫ ω, (ζ + (1 - p)⁻¹ * max (X ω - ζ) 0) ∂μ := integral_mono hX hInt hpt
    _ = (∫ _ω : Ω, ζ ∂μ) + (1 - p)⁻¹ * ∫ ω, max (X ω - ζ) 0 ∂μ := by
        rw [integral_add (integrable_const ζ) ((integrable_posPart_sub hX ζ).const_mul _),
          integral_const_mul]
    _ = ruObjective μ p X ζ := by simp [ruObjective]

lemma ruObjective_bddBelow {Ω : Type*} [MeasurableSpace Ω] {μ : Measure Ω}
    [IsProbabilityMeasure μ] {p : ℝ} (hp0 : 0 ≤ p) (hp1 : p < 1)
    {X : Ω → ℝ} (hX : Integrable X μ) :
    BddBelow (Set.range (ruObjective μ p X)) :=
  ⟨∫ ω, X ω ∂μ, by rintro _ ⟨ζ, rfl⟩; exact ruObjective_ge_integral hp0 hp1 hX ζ⟩

theorem cvar_le_ruObjective {Ω : Type*} [MeasurableSpace Ω] {μ : Measure Ω}
    [IsProbabilityMeasure μ] {p : ℝ} (hp0 : 0 ≤ p) (hp1 : p < 1)
    {X : Ω → ℝ} (hX : Integrable X μ) (ζ : ℝ) :
    cvar μ p X ≤ ruObjective μ p X ζ :=
  csInf_le (ruObjective_bddBelow hp0 hp1 hX) ⟨ζ, rfl⟩

/-- Risk-aversion bound: `𝔼[X] ≤ CVaR_p(X)` for `p ∈ [0, 1)`. -/
theorem cvar_ge_expectation {Ω : Type*} [MeasurableSpace Ω] {μ : Measure Ω}
    [IsProbabilityMeasure μ] {p : ℝ} (hp0 : 0 ≤ p) (hp1 : p < 1)
    {X : Ω → ℝ} (hX : Integrable X μ) :
    ∫ ω, X ω ∂μ ≤ cvar μ p X :=
  le_csInf (Set.range_nonempty _) (by rintro _ ⟨ζ, rfl⟩; exact ruObjective_ge_integral hp0 hp1 hX ζ)

/-- Coherence Axiom 1 (Monotonicity): `X ≤ᵐ[μ] Y → CVaR_p(X) ≤ CVaR_p(Y)`. -/
theorem cvar_mono {Ω : Type*} [MeasurableSpace Ω] {μ : Measure Ω}
    [IsProbabilityMeasure μ] {p : ℝ} (hp0 : 0 ≤ p) (hp1 : p < 1)
    {X Y : Ω → ℝ} (hX : Integrable X μ) (hY : Integrable Y μ) (hXY : X ≤ᵐ[μ] Y) :
    cvar μ p X ≤ cvar μ p Y := by
  refine le_csInf (Set.range_nonempty _) ?_
  rintro _ ⟨ζ, rfl⟩
  have hinv_nonneg : 0 ≤ (1 - p)⁻¹ := inv_nonneg.mpr (le_of_lt (sub_pos.mpr hp1))
  have hae : (fun ω => max (X ω - ζ) 0) ≤ᵐ[μ] (fun ω => max (Y ω - ζ) 0) :=
    hXY.mono fun ω hω => max_le_max_right 0 (sub_le_sub_right hω ζ)
  have hint_le : ∫ ω, max (X ω - ζ) 0 ∂μ ≤ ∫ ω, max (Y ω - ζ) 0 ∂μ :=
    integral_mono_ae (integrable_posPart_sub hX ζ) (integrable_posPart_sub hY ζ) hae
  exact le_trans (cvar_le_ruObjective hp0 hp1 hX ζ)
    (add_le_add_right (mul_le_mul_of_nonneg_left hint_le hinv_nonneg) ζ)

/-- Coherence Axiom 2 (Translation Equivariance): `CVaR_p(X + c) = CVaR_p(X) + c`. -/
theorem cvar_add_const {Ω : Type*} [MeasurableSpace Ω] {μ : Measure Ω}
    [IsProbabilityMeasure μ] {p : ℝ} (hp0 : 0 ≤ p) (hp1 : p < 1)
    {X : Ω → ℝ} (hX : Integrable X μ) (c : ℝ) :
    cvar μ p (fun ω => X ω + c) = cvar μ p X + c := by
  have hXc : Integrable (fun ω => X ω + c) μ := hX.add (integrable_const c)
  have hshift : ∀ ζ : ℝ, ruObjective μ p (fun ω => X ω + c) ζ = ruObjective μ p X (ζ - c) + c := by
    intro ζ
    simp only [ruObjective, show ∀ ω, X ω + c - ζ = X ω - (ζ - c) from fun _ => by ring]
    ring
  refine le_antisymm ?_ ?_
  · rw [← sub_le_iff_le_add]
    refine le_csInf (Set.range_nonempty _) ?_
    rintro _ ⟨ξ, rfl⟩
    rw [sub_le_iff_le_add]
    calc cvar μ p (fun ω => X ω + c)
        ≤ ruObjective μ p (fun ω => X ω + c) (ξ + c) := cvar_le_ruObjective hp0 hp1 hXc (ξ + c)
      _ = ruObjective μ p X ξ + c := by rw [hshift]; ring_nf
  · refine le_csInf (Set.range_nonempty _) ?_
    rintro _ ⟨ζ, rfl⟩
    rw [hshift]
    exact add_le_add_left (cvar_le_ruObjective hp0 hp1 hX (ζ - c)) c

/-- Coherence Axiom 3 (Positive Homogeneity): for `c ≥ 0`, `CVaR_p(c * X) = c * CVaR_p(X)`. -/
theorem cvar_smul_nonneg {Ω : Type*} [MeasurableSpace Ω] {μ : Measure Ω}
    [IsProbabilityMeasure μ] {p : ℝ} (hp0 : 0 ≤ p) (hp1 : p < 1)
    {X : Ω → ℝ} (hX : Integrable X μ) {c : ℝ} (hc : 0 ≤ c) :
    cvar μ p (fun ω => c * X ω) = c * cvar μ p X := by
  rcases eq_or_lt_of_le hc with rfl | hcpos
  · simp only [zero_mul]
    have h0 : Integrable (fun _ : Ω => (0 : ℝ)) μ := integrable_const 0
    refine le_antisymm ?_ ?_
    · calc cvar μ p (fun _ => 0)
          ≤ ruObjective μ p (fun _ => 0) 0 := cvar_le_ruObjective hp0 hp1 h0 0
        _ = 0 := by simp [ruObjective]
    · simpa using cvar_ge_expectation hp0 hp1 h0
  · have hcX : Integrable (fun ω => c * X ω) μ := hX.const_mul c
    have hscale : ∀ ξ : ℝ,
        ruObjective μ p (fun ω => c * X ω) (c * ξ) = c * ruObjective μ p X ξ := by
      intro ξ
      have hmax : (fun ω => max (c * X ω - c * ξ) 0) = fun ω => c * max (X ω - ξ) 0 := by
        ext ω; simpa [mul_sub] using (mul_max_of_nonneg (X ω - ξ) 0 hc).symm
      simp only [ruObjective, hmax, integral_const_mul]
      ring
    refine le_antisymm ?_ ?_
    · rw [← div_le_iff₀' hcpos]
      refine le_csInf (Set.range_nonempty _) ?_
      rintro _ ⟨ξ, rfl⟩
      rw [div_le_iff₀' hcpos, ← hscale ξ]
      exact cvar_le_ruObjective hp0 hp1 hcX (c * ξ)
    · refine le_csInf (Set.range_nonempty _) ?_
      rintro _ ⟨ζ, rfl⟩
      have hζ : ζ = c * (ζ / c) := by field_simp
      rw [hζ, hscale (ζ / c)]
      exact mul_le_mul_of_nonneg_left (cvar_le_ruObjective hp0 hp1 hX (ζ / c)) hc

/-- Coherence Axiom 4 (Subadditivity): `CVaR_p(X + Y) ≤ CVaR_p(X) + CVaR_p(Y)`. -/
theorem cvar_subadditive {Ω : Type*} [MeasurableSpace Ω] {μ : Measure Ω}
    [IsProbabilityMeasure μ] {p : ℝ} (hp0 : 0 ≤ p) (hp1 : p < 1)
    {X Y : Ω → ℝ} (hX : Integrable X μ) (hY : Integrable Y μ) :
    cvar μ p (fun ω => X ω + Y ω) ≤ cvar μ p X + cvar μ p Y := by
  have hXY : Integrable (fun ω => X ω + Y ω) μ := hX.add hY
  have hinv_nonneg : 0 ≤ (1 - p)⁻¹ := inv_nonneg.mpr (le_of_lt (sub_pos.mpr hp1))
  have hpair : ∀ ζ₁ ζ₂ : ℝ,
      cvar μ p (fun ω => X ω + Y ω) ≤ ruObjective μ p X ζ₁ + ruObjective μ p Y ζ₂ := by
    intro ζ₁ ζ₂
    have hpt : ∀ ω, max ((X ω + Y ω) - (ζ₁ + ζ₂)) 0 ≤ max (X ω - ζ₁) 0 + max (Y ω - ζ₂) 0 := fun ω => by
      rw [show X ω + Y ω - (ζ₁ + ζ₂) = (X ω - ζ₁) + (Y ω - ζ₂) from by ring]
      exact max_le (add_le_add (le_max_left _ 0) (le_max_left _ 0))
        (add_nonneg (le_max_right _ 0) (le_max_right _ 0))
    have hint : ∫ ω, max ((X ω + Y ω) - (ζ₁ + ζ₂)) 0 ∂μ ≤
        (∫ ω, max (X ω - ζ₁) 0 ∂μ) + ∫ ω, max (Y ω - ζ₂) 0 ∂μ := by
      rw [← integral_add (integrable_posPart_sub hX ζ₁) (integrable_posPart_sub hY ζ₂)]
      exact integral_mono (integrable_posPart_sub hXY (ζ₁ + ζ₂))
        ((integrable_posPart_sub hX ζ₁).add (integrable_posPart_sub hY ζ₂)) hpt
    calc cvar μ p (fun ω => X ω + Y ω)
        ≤ ruObjective μ p (fun ω => X ω + Y ω) (ζ₁ + ζ₂) := cvar_le_ruObjective hp0 hp1 hXY _
      _ ≤ (ζ₁ + ζ₂) + (1 - p)⁻¹ * ((∫ ω, max (X ω - ζ₁) 0 ∂μ) + ∫ ω, max (Y ω - ζ₂) 0 ∂μ) :=
          add_le_add_right (mul_le_mul_of_nonneg_left hint hinv_nonneg) _
      _ = ruObjective μ p X ζ₁ + ruObjective μ p Y ζ₂ := by simp only [ruObjective]; ring
  have hfirst : ∀ ζ₂ : ℝ, cvar μ p (fun ω => X ω + Y ω) - ruObjective μ p Y ζ₂ ≤ cvar μ p X :=
    fun ζ₂ => le_csInf (Set.range_nonempty _) (by rintro _ ⟨ζ₁, rfl⟩; linarith [hpair ζ₁ ζ₂])
  have hsecond : cvar μ p (fun ω => X ω + Y ω) - cvar μ p X ≤ cvar μ p Y :=
    le_csInf (Set.range_nonempty _) (by rintro _ ⟨ζ₂, rfl⟩; linarith [hfirst ζ₂])
  linarith

/-- Convexity of `CVaR_p` as an immediate consequence of subadditivity and positive homogeneity. -/
theorem cvar_convex {Ω : Type*} [MeasurableSpace Ω] {μ : Measure Ω}
    [IsProbabilityMeasure μ] {p : ℝ} (hp0 : 0 ≤ p) (hp1 : p < 1)
    {X Y : Ω → ℝ} (hX : Integrable X μ) (hY : Integrable Y μ)
    {t : ℝ} (ht0 : 0 ≤ t) (ht1 : t ≤ 1) :
    cvar μ p (fun ω => t * X ω + (1 - t) * Y ω) ≤ t * cvar μ p X + (1 - t) * cvar μ p Y := by
  calc cvar μ p (fun ω => t * X ω + (1 - t) * Y ω)
      ≤ cvar μ p (fun ω => t * X ω) + cvar μ p (fun ω => (1 - t) * Y ω) :=
        cvar_subadditive hp0 hp1 (hX.const_mul t) (hY.const_mul (1 - t))
    _ = t * cvar μ p X + (1 - t) * cvar μ p Y := by
        rw [cvar_smul_nonneg hp0 hp1 hX ht0, cvar_smul_nonneg hp0 hp1 hY (sub_nonneg.mpr ht1)]

end GeneralMeasure

section FiniteDiscrete

/-- Discrete Rockafellar–Uryasev variational objective on `Fin n` with probability weights `w`. -/
noncomputable def ruObjectiveFin {n : ℕ} (w : Fin n → ℝ) (p : ℝ)
    (x : Fin n → ℝ) (ζ : ℝ) : ℝ :=
  ζ + (1 - p)⁻¹ * ∑ i : Fin n, w i * max (x i - ζ) 0

/-- Discrete `CVaR_p` on `Fin n` with probability weights `w`. -/
noncomputable def cvarFin {n : ℕ} (w : Fin n → ℝ) (p : ℝ) (x : Fin n → ℝ) : ℝ :=
  sInf (Set.range (ruObjectiveFin w p x))

/-- Atomic probability measure on `Fin n` induced by weights `w`. -/
noncomputable def discreteMeasure {n : ℕ} (w : Fin n → ℝ) : Measure (Fin n) :=
  Measure.sum fun i : Fin n => ENNReal.ofReal (w i) • Measure.dirac i

lemma isProbabilityMeasure_discreteMeasure {n : ℕ} {w : Fin n → ℝ}
    (hw0 : ∀ i, 0 ≤ w i) (hw1 : ∑ i : Fin n, w i = 1) :
    IsProbabilityMeasure (discreteMeasure w) := by
  refine ⟨?_⟩
  simp only [discreteMeasure, Measure.sum_apply _ MeasurableSet.univ, tsum_fintype,
    FunLike.coe_smul, Pi.smul_apply, Measure.dirac_apply_of_mem (Set.mem_univ _),
    smul_eq_mul, mul_one]
  rw [← ENNReal.ofReal_sum_of_nonneg (fun i _ => hw0 i), hw1, ENNReal.ofReal_one]

lemma integrable_discreteMeasure {n : ℕ} {w : Fin n → ℝ}
    (hw0 : ∀ i, 0 ≤ w i) (hw1 : ∑ i : Fin n, w i = 1) (f : Fin n → ℝ) :
    Integrable f (discreteMeasure w) := by
  have := isProbabilityMeasure_discreteMeasure hw0 hw1
  exact Integrable.of_finite

lemma integral_discreteMeasure {n : ℕ} {w : Fin n → ℝ}
    (hw0 : ∀ i, 0 ≤ w i) (hw1 : ∑ i : Fin n, w i = 1) (f : Fin n → ℝ) :
    ∫ i, f i ∂discreteMeasure w = ∑ i : Fin n, w i * f i := by
  rw [discreteMeasure, integral_sum_measure (integrable_discreteMeasure hw0 hw1 f), tsum_fintype]
  refine Finset.sum_congr rfl fun i _ => ?_
  rw [integral_smul_measure, integral_dirac, smul_eq_mul, ENNReal.toReal_ofReal (hw0 i)]

/-- Bridge theorem: discrete `cvarFin w p x` equals `cvar (discreteMeasure w) p x`. -/
theorem cvarFin_eq_cvar {n : ℕ} {w : Fin n → ℝ}
    (hw0 : ∀ i, 0 ≤ w i) (hw1 : ∑ i : Fin n, w i = 1) (p : ℝ) (x : Fin n → ℝ) :
    cvarFin w p x = cvar (discreteMeasure w) p x := by
  have hru : ruObjectiveFin w p x = ruObjective (discreteMeasure w) p x := by
    ext ζ; simp only [ruObjectiveFin, ruObjective, integral_discreteMeasure hw0 hw1]
  simp only [cvarFin, cvar, hru]

theorem cvarFin_mono {n : ℕ} {w : Fin n → ℝ} (hw0 : ∀ i, 0 ≤ w i) (hw1 : ∑ i, w i = 1)
    {p : ℝ} (hp0 : 0 ≤ p) (hp1 : p < 1) {x y : Fin n → ℝ} (hxy : ∀ i, x i ≤ y i) :
    cvarFin w p x ≤ cvarFin w p y := by
  have := isProbabilityMeasure_discreteMeasure hw0 hw1
  simpa only [cvarFin_eq_cvar hw0 hw1] using cvar_mono hp0 hp1
    (integrable_discreteMeasure hw0 hw1 x) (integrable_discreteMeasure hw0 hw1 y) (ae_of_all _ hxy)

theorem cvarFin_add_const {n : ℕ} {w : Fin n → ℝ} (hw0 : ∀ i, 0 ≤ w i) (hw1 : ∑ i, w i = 1)
    {p : ℝ} (hp0 : 0 ≤ p) (hp1 : p < 1) (x : Fin n → ℝ) (c : ℝ) :
    cvarFin w p (fun i => x i + c) = cvarFin w p x + c := by
  have := isProbabilityMeasure_discreteMeasure hw0 hw1
  simpa only [cvarFin_eq_cvar hw0 hw1] using
    cvar_add_const hp0 hp1 (integrable_discreteMeasure hw0 hw1 x) c

theorem cvarFin_smul_nonneg {n : ℕ} {w : Fin n → ℝ} (hw0 : ∀ i, 0 ≤ w i) (hw1 : ∑ i, w i = 1)
    {p : ℝ} (hp0 : 0 ≤ p) (hp1 : p < 1) (x : Fin n → ℝ) {c : ℝ} (hc : 0 ≤ c) :
    cvarFin w p (fun i => c * x i) = c * cvarFin w p x := by
  have := isProbabilityMeasure_discreteMeasure hw0 hw1
  simpa only [cvarFin_eq_cvar hw0 hw1] using
    cvar_smul_nonneg hp0 hp1 (integrable_discreteMeasure hw0 hw1 x) hc

theorem cvarFin_subadditive {n : ℕ} {w : Fin n → ℝ} (hw0 : ∀ i, 0 ≤ w i) (hw1 : ∑ i, w i = 1)
    {p : ℝ} (hp0 : 0 ≤ p) (hp1 : p < 1) (x y : Fin n → ℝ) :
    cvarFin w p (fun i => x i + y i) ≤ cvarFin w p x + cvarFin w p y := by
  have := isProbabilityMeasure_discreteMeasure hw0 hw1
  simpa only [cvarFin_eq_cvar hw0 hw1] using cvar_subadditive hp0 hp1
    (integrable_discreteMeasure hw0 hw1 x) (integrable_discreteMeasure hw0 hw1 y)

end FiniteDiscrete

end StochologyMathlib.Stochastic
