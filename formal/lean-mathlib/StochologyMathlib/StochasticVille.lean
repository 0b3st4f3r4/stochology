module

public import Mathlib.Probability.Martingale.OptionalStopping

/-!
# Ville's Maximal Inequality for Non-Negative Supermartingales

Formalizes Ville's maximal inequality (Ville 1939; Appendix A.1 item 4) for adapted
non-negative discrete-time supermartingales `E : ℕ → Ω → ℝ`:
- optional-stopping monotonicity `𝔼[E_N] ≤ 𝔼[E_τ] ≤ 𝔼[E_0]` at the first-hitting
  stopping time `τ = inf {t ≤ N : E_t ≥ λ}`,
- finite-horizon maximal bound `ℙ(max_{t ≤ N} E_t ≥ λ) ≤ 𝔼[E_0] / λ` for `λ > 0`,
- unbounded-horizon corollaries over `∃ t, E_t ≥ λ` and `⨆ t, E_t ≥ λ` via
  `Monotone.measure_iUnion`, plus the `e`-process test-martingale bound at `1 / α`.
-/

@[expose] public section

namespace StochologyMathlib.Stochastic

open MeasureTheory Finset Filter
open scoped MeasureTheory ENNReal

section Ville

variable {Ω : Type*} {m0 : MeasurableSpace Ω} {μ : Measure Ω} {𝒢 : Filtration ℕ m0}

/-- Running maximum `max_{t ≤ N} E_t(ω)` over discrete horizon `0 ... N`. -/
noncomputable def villeMax (E : ℕ → Ω → ℝ) (N : ℕ) (ω : Ω) : ℝ :=
  (range (N + 1)).sup' nonempty_range_add_one fun t => E t ω

/-- First hitting time `inf {t ≤ N : E_t ≥ λ}`, defaulting to `N` when never hit. -/
noncomputable def villeStoppingTime (E : ℕ → Ω → ℝ) (lam : ℝ) (N : ℕ) : Ω → WithTop ℕ :=
  fun ω => (hittingBtwn E {y : ℝ | lam ≤ y} 0 N ω : ℕ)

lemma villeMax_ge_iff {E : ℕ → Ω → ℝ} {N : ℕ} {lam : ℝ} {ω : Ω} :
    lam ≤ villeMax E N ω ↔ ∃ t ≤ N, lam ≤ E t ω := by
  simp only [villeMax, le_sup'_iff, mem_range, Nat.lt_succ_iff]

lemma measurable_villeMax {E : ℕ → Ω → ℝ} (hadp : StronglyAdapted 𝒢 E) (N : ℕ) :
    Measurable (villeMax E N) :=
  measurable_range_sup'' fun t _ => (hadp t).measurable.le (𝒢.le t)

lemma isStoppingTime_villeStoppingTime {E : ℕ → Ω → ℝ} (hadp : StronglyAdapted 𝒢 E)
    (lam : ℝ) (N : ℕ) : IsStoppingTime 𝒢 (villeStoppingTime E lam N) :=
  hadp.adapted.isStoppingTime_hittingBtwn measurableSet_Ici

lemma villeStoppingTime_le (E : ℕ → Ω → ℝ) (lam : ℝ) (N : ℕ) (ω : Ω) :
    villeStoppingTime E lam N ω ≤ N :=
  WithTop.coe_le_coe.mpr (hittingBtwn_le ω)

/-- Optional-stopping anti-monotonicity for supermartingales at bounded stopping times. -/
theorem supermartingale_expected_stoppedValue_anti [SigmaFiniteFiltration μ 𝒢]
    {E : ℕ → Ω → ℝ} (hsup : Supermartingale E 𝒢 μ) {τ π : Ω → WithTop ℕ}
    (hτ : IsStoppingTime 𝒢 τ) (hπ : IsStoppingTime 𝒢 π) (hle : τ ≤ π)
    {N : ℕ} (hbdd : ∀ ω, π ω ≤ N) :
    ∫ ω, stoppedValue E π ω ∂μ ≤ ∫ ω, stoppedValue E τ ω ∂μ := by
  have hsub := hsup.neg.expected_stoppedValue_mono hτ hπ hle hbdd
  have hneg_eq : ∀ σ : Ω → WithTop ℕ,
      (∫ ω, stoppedValue (-E) σ ω ∂μ) = -∫ ω, stoppedValue E σ ω ∂μ := fun σ => by
    rw [← integral_neg]
    rfl
  rw [hneg_eq, hneg_eq, neg_le_neg_iff] at hsub
  exact hsub

/-- Expectation of a supermartingale is non-increasing: `𝔼[E_N] ≤ 𝔼[E_0]`. -/
theorem supermartingale_expected_le_initial [SigmaFiniteFiltration μ 𝒢]
    {E : ℕ → Ω → ℝ} (hsup : Supermartingale E 𝒢 μ) (N : ℕ) :
    ∫ ω, E N ω ∂μ ≤ ∫ ω, E 0 ω ∂μ := by
  have h := supermartingale_expected_stoppedValue_anti hsup
    (isStoppingTime_const 𝒢 0) (isStoppingTime_const 𝒢 N)
    (fun _ => WithTop.coe_le_coe.mpr (Nat.zero_le N)) (fun _ => le_rfl)
  simpa only [stoppedValue_const] using h

private lemma integrable_stoppedValue_ville [IsFiniteMeasure μ]
    {E : ℕ → Ω → ℝ} (hsup : Supermartingale E 𝒢 μ) (lam : ℝ) (N : ℕ) :
    Integrable (stoppedValue E (villeStoppingTime E lam N)) μ :=
  (hsup.neg.integrable_stoppedValue (isStoppingTime_villeStoppingTime hsup.stronglyAdapted lam N)
    (villeStoppingTime_le E lam N)).neg.congr (ae_of_all _ fun ω => by simp [stoppedValue])

/-- Optional-stopping decomposition at `τ = inf {t ≤ N : E_t ≥ λ}` splitting on `{max_{t ≤ N} E_t ≥ λ}`. -/
lemma supermartingale_stopped_decomposition [IsFiniteMeasure μ]
    {E : ℕ → Ω → ℝ} (hsup : Supermartingale E 𝒢 μ) (lam : ℝ) (N : ℕ) :
    ∫ ω, stoppedValue E (villeStoppingTime E lam N) ω ∂μ =
      (∫ ω in {ω | lam ≤ villeMax E N ω}, stoppedValue E (villeStoppingTime E lam N) ω ∂μ) +
      (∫ ω in {ω | villeMax E N ω < lam}, E N ω ∂μ) := by
  let A : Set Ω := {ω | lam ≤ villeMax E N ω}
  let τ := villeStoppingTime E lam N
  have hA_meas : MeasurableSet A :=
    measurableSet_le measurable_const (measurable_villeMax hsup.stronglyAdapted N)
  have hτ_int : Integrable (stoppedValue E τ) μ := integrable_stoppedValue_ville hsup lam N
  have hsplit : ∫ ω, stoppedValue E τ ω ∂μ =
      (∫ ω in A, stoppedValue E τ ω ∂μ) + ∫ ω in Aᶜ, stoppedValue E τ ω ∂μ :=
    (integral_add_compl hA_meas hτ_int).symm
  have hcompl_eq : Aᶜ = {ω | villeMax E N ω < lam} := by
    ext ω; simp [A]
  rw [hsplit, hcompl_eq]
  congr 1
  refine setIntegral_congr_fun (measurableSet_lt (measurable_villeMax hsup.stronglyAdapted N)
    measurable_const) fun ω hω => ?_
  have hnot : ¬ lam ≤ villeMax E N ω := not_le.mpr hω
  have hhit : hittingBtwn E {y : ℝ | lam ≤ y} 0 N ω = N := by
    simp only [hittingBtwn, Set.mem_Icc, Set.mem_ofPred_eq, ite_eq_right_iff,
      forall_exists_index, and_imp]
    intro t _ htN hlam
    exact False.elim (hnot (villeMax_ge_iff.mpr ⟨t, htN, hlam⟩))
  have htau : τ ω = (N : WithTop ℕ) := by simp [τ, villeStoppingTime, hhit]
  change E (τ ω).untopA ω = E N ω
  rw [htau]
  exact congrFun (stoppedValue_const E N) ω

/-- Finite-horizon **Ville's maximal inequality** (ENNReal measure form) for a non-negative
supermartingale `E`: `ENNReal.ofReal λ * μ {max_{t ≤ N} E_t ≥ λ} ≤ ENNReal.ofReal (𝔼[E_0])`. -/
theorem ville_maximal_ineq_mul_ennreal [IsFiniteMeasure μ]
    {E : ℕ → Ω → ℝ} (hsup : Supermartingale E 𝒢 μ) (hnonneg : ∀ t ω, 0 ≤ E t ω)
    {lam : ℝ} (hlam : 0 < lam) (N : ℕ) :
    ENNReal.ofReal lam * μ {ω | lam ≤ villeMax E N ω} ≤
      ENNReal.ofReal (∫ ω, E 0 ω ∂μ) := by
  let A : Set Ω := {ω | lam ≤ villeMax E N ω}
  let τ := villeStoppingTime E lam N
  have hA_meas : MeasurableSet A :=
    measurableSet_le measurable_const (measurable_villeMax hsup.stronglyAdapted N)
  have hτ_stop : IsStoppingTime 𝒢 τ := isStoppingTime_villeStoppingTime hsup.stronglyAdapted lam N
  have hτ_le : ∀ ω, τ ω ≤ N := villeStoppingTime_le E lam N
  have hτ_int : Integrable (stoppedValue E τ) μ := integrable_stoppedValue_ville hsup lam N
  have hhit_ge : ∀ ω ∈ A, lam ≤ stoppedValue E τ ω := by
    intro ω hω
    obtain ⟨t, htN, ht⟩ := villeMax_ge_iff.mp hω
    exact stoppedValue_hittingBtwn_mem (s := {y : ℝ | lam ≤ y}) ⟨t, ⟨Nat.zero_le t, htN⟩, ht⟩
  have hset_ge : lam * μ.real A ≤ ∫ ω in A, stoppedValue E τ ω ∂μ := by
    simpa [Measure.real, smul_eq_mul] using
      setIntegral_ge_of_const_le_real hA_meas (measure_ne_top _ _) hhit_ge hτ_int.integrableOn
  have hcomp_nonneg : 0 ≤ ∫ ω in {ω | villeMax E N ω < lam}, E N ω ∂μ :=
    setIntegral_nonneg (measurableSet_lt (measurable_villeMax hsup.stronglyAdapted N) measurable_const)
      fun ω _ => hnonneg N ω
  have hdecomp := supermartingale_stopped_decomposition hsup lam N
  have hstop_le_init : ∫ ω, stoppedValue E τ ω ∂μ ≤ ∫ ω, E 0 ω ∂μ := by
    have h := supermartingale_expected_stoppedValue_anti hsup (isStoppingTime_const 𝒢 0) hτ_stop
      (fun _ => WithTop.coe_le_coe.mpr (Nat.zero_le _)) hτ_le
    simpa only [stoppedValue_const] using h
  have hreal_bound : lam * μ.real A ≤ ∫ ω, E 0 ω ∂μ := by linarith
  calc ENNReal.ofReal lam * μ A
      = ENNReal.ofReal lam * ENNReal.ofReal (μ.real A) := by
        rw [Measure.real, ENNReal.ofReal_toReal (measure_ne_top _ _)]
    _ = ENNReal.ofReal (lam * μ.real A) := by
        rw [ENNReal.ofReal_mul hlam.le]
    _ ≤ ENNReal.ofReal (∫ ω, E 0 ω ∂μ) := ENNReal.ofReal_le_ofReal hreal_bound

/-- Finite-horizon **Ville's maximal inequality**: `ℙ(max_{t ≤ N} E_t ≥ λ) ≤ 𝔼[E_0] / λ`. -/
theorem ville_maximal_ineq [IsFiniteMeasure μ]
    {E : ℕ → Ω → ℝ} (hsup : Supermartingale E 𝒢 μ) (hnonneg : ∀ t ω, 0 ≤ E t ω)
    {lam : ℝ} (hlam : 0 < lam) (N : ℕ) :
    μ.real {ω | lam ≤ villeMax E N ω} ≤ (∫ ω, E 0 ω ∂μ) / lam := by
  have hmul := ville_maximal_ineq_mul_ennreal hsup hnonneg hlam N
  have hle : lam * μ.real {ω | lam ≤ villeMax E N ω} ≤ ∫ ω, E 0 ω ∂μ := by
    rw [← ENNReal.ofReal_le_ofReal_iff (integral_nonneg (hnonneg 0)),
      ENNReal.ofReal_mul hlam.le, Measure.real, ENNReal.ofReal_toReal (measure_ne_top _ _)]
    exact hmul
  exact (le_div_iff₀' hlam).mpr hle

/-- Finite-horizon Ville inequality directly from `StronglyAdapted`, integrability, and
stepwise supermartingale condition `𝔼[E_{t+1} | ℱ_t] ≤ E_t`. -/
theorem ville_maximal_ineq_of_condExp [IsFiniteMeasure μ]
    {E : ℕ → Ω → ℝ} (hadp : StronglyAdapted 𝒢 E) (hint : ∀ t, Integrable (E t) μ)
    (hnonneg : ∀ t ω, 0 ≤ E t ω) (hcond : ∀ t, μ[E (t + 1) | 𝒢 t] ≤ᵐ[μ] E t)
    {lam : ℝ} (hlam : 0 < lam) (N : ℕ) :
    μ.real {ω | ∃ t ≤ N, lam ≤ E t ω} ≤ (∫ ω, E 0 ω ∂μ) / lam := by
  have heq : {ω | ∃ t ≤ N, lam ≤ E t ω} = {ω | lam ≤ villeMax E N ω} := by
    ext ω; simp [villeMax_ge_iff]
  rw [heq]
  exact ville_maximal_ineq (supermartingale_nat hadp hint hcond) hnonneg hlam N

/-- Unbounded-horizon **Ville's maximal inequality** (existential crossing event, ENNReal):
`μ {ω | ∃ t, E_t ≥ λ} ≤ ENNReal.ofReal (𝔼[E_0] / λ)`. -/
theorem ville_maximal_ineq_exists_ennreal [IsFiniteMeasure μ]
    {E : ℕ → Ω → ℝ} (hsup : Supermartingale E 𝒢 μ) (hnonneg : ∀ t ω, 0 ≤ E t ω)
    {lam : ℝ} (hlam : 0 < lam) :
    μ {ω | ∃ t : ℕ, lam ≤ E t ω} ≤ ENNReal.ofReal ((∫ ω, E 0 ω ∂μ) / lam) := by
  let A : ℕ → Set Ω := fun N => {ω | lam ≤ villeMax E N ω}
  have hmono : Monotone A := by
    intro m n hmn ω hω
    obtain ⟨t, htm, ht⟩ := villeMax_ge_iff.mp hω
    exact villeMax_ge_iff.mpr ⟨t, htm.trans hmn, ht⟩
  have hunion : {ω | ∃ t : ℕ, lam ≤ E t ω} = ⋃ N : ℕ, A N := by
    ext ω
    simp only [Set.mem_ofPred_eq, Set.mem_iUnion, A, villeMax_ge_iff]
    exact ⟨fun ⟨t, ht⟩ => ⟨t, t, le_rfl, ht⟩, fun ⟨_, t, _, ht⟩ => ⟨t, ht⟩⟩
  rw [hunion, hmono.measure_iUnion]
  refine iSup_le fun N => ?_
  rw [← ENNReal.ofReal_toReal (measure_ne_top μ (A N))]
  exact ENNReal.ofReal_le_ofReal (ville_maximal_ineq hsup hnonneg hlam N)

/-- Unbounded-horizon **Ville's maximal inequality** for `{ω | ∃ t, E_t ≥ λ}` in `ℝ`. -/
theorem ville_maximal_ineq_exists [IsFiniteMeasure μ]
    {E : ℕ → Ω → ℝ} (hsup : Supermartingale E 𝒢 μ) (hnonneg : ∀ t ω, 0 ≤ E t ω)
    {lam : ℝ} (hlam : 0 < lam) :
    μ.real {ω | ∃ t : ℕ, lam ≤ E t ω} ≤ (∫ ω, E 0 ω ∂μ) / lam := by
  have h := ville_maximal_ineq_exists_ennreal hsup hnonneg hlam
  rw [← ENNReal.ofReal_toReal (measure_ne_top μ _)] at h
  exact (ENNReal.ofReal_le_ofReal_iff (div_nonneg (integral_nonneg (hnonneg 0)) hlam.le)).mp h

/-- Unbounded-horizon **Ville's maximal inequality** for the supremum `⨆ t, E_t ≥ λ` in `ℝ≥0∞`:
handles sequences approaching `λ` asymptotically from below without hitting `λ` in finite time. -/
theorem ville_maximal_ineq_iSup_ennreal [IsFiniteMeasure μ]
    {E : ℕ → Ω → ℝ} (hsup : Supermartingale E 𝒢 μ) (hnonneg : ∀ t ω, 0 ≤ E t ω)
    {lam : ℝ} (hlam : 0 < lam) :
    μ {ω | ENNReal.ofReal lam ≤ ⨆ t : ℕ, ENNReal.ofReal (E t ω)} ≤
      ENNReal.ofReal ((∫ ω, E 0 ω ∂μ) / lam) := by
  let S : Set Ω := {ω | ENNReal.ofReal lam ≤ ⨆ t : ℕ, ENNReal.ofReal (E t ω)}
  have hstep : ∀ k : ℕ,
      μ S ≤ ENNReal.ofReal ((∫ ω, E 0 ω ∂μ) / (lam * ((k + 1 : ℝ) / (k + 2 : ℝ)))) := by
    intro k
    let lam_k : ℝ := lam * ((k + 1 : ℝ) / (k + 2 : ℝ))
    have hlam_k_pos : 0 < lam_k := by positivity
    have hlam_k_lt : lam_k < lam := by
      have hk : ((k + 1 : ℝ) / (k + 2 : ℝ)) < 1 := by
        rw [div_lt_one (by positivity)]; linarith
      exact mul_lt_of_lt_one_right hlam hk
    have hsub : S ⊆ {ω | ∃ t : ℕ, lam_k ≤ E t ω} := by
      intro ω hω
      have hlt : ENNReal.ofReal lam_k < ⨆ t : ℕ, ENNReal.ofReal (E t ω) :=
        lt_of_lt_of_le ((ENNReal.ofReal_lt_ofReal_iff hlam).mpr hlam_k_lt) hω
      obtain ⟨t, ht⟩ := lt_iSup_iff.mp hlt
      exact ⟨t, ((ENNReal.ofReal_lt_ofReal_iff_of_nonneg hlam_k_pos.le).mp ht).le⟩
    exact (measure_mono hsub).trans (ville_maximal_ineq_exists_ennreal hsup hnonneg hlam_k_pos)
  have htend : Tendsto
      (fun k : ℕ => ENNReal.ofReal ((∫ ω, E 0 ω ∂μ) / (lam * ((k + 1 : ℝ) / (k + 2 : ℝ)))))
      atTop (nhds (ENNReal.ofReal ((∫ ω, E 0 ω ∂μ) / lam))) := by
    refine ENNReal.tendsto_ofReal ?_
    have hratio : Tendsto (fun k : ℕ => ((k + 1 : ℝ) / (k + 2 : ℝ))) atTop (nhds 1) := by
      have hrewrite : (fun k : ℕ => ((k + 1 : ℝ) / (k + 2 : ℝ))) =
          fun k : ℕ => (1 : ℝ) - 1 / (((k + 1 : ℕ) : ℝ) + 1) := by
        ext k; push_cast; field_simp; ring
      rw [hrewrite]
      simpa [sub_zero] using (tendsto_const_nhds (x := (1 : ℝ))).sub
        ((tendsto_one_div_add_atTop_nhds_zero_nat (𝕜 := ℝ)).comp (tendsto_add_atTop_nat 1))
    have hdiv : Tendsto
        (fun k : ℕ => (∫ ω, E 0 ω ∂μ) / (lam * ((k + 1 : ℝ) / (k + 2 : ℝ))))
        atTop (nhds ((∫ ω, E 0 ω ∂μ) / (lam * 1))) :=
      Tendsto.div tendsto_const_nhds (Tendsto.mul tendsto_const_nhds hratio) (by simp [hlam.ne'])
    simpa [mul_one] using hdiv
  exact ge_of_tendsto htend (Eventually.of_forall hstep)

/-- Unbounded-horizon **Ville's maximal inequality** for `⨆ t, E_t ≥ λ` in `ℝ`. -/
theorem ville_maximal_ineq_iSup [IsFiniteMeasure μ]
    {E : ℕ → Ω → ℝ} (hsup : Supermartingale E 𝒢 μ) (hnonneg : ∀ t ω, 0 ≤ E t ω)
    {lam : ℝ} (hlam : 0 < lam) :
    μ.real {ω | ENNReal.ofReal lam ≤ ⨆ t : ℕ, ENNReal.ofReal (E t ω)} ≤
      (∫ ω, E 0 ω ∂μ) / lam := by
  have h := ville_maximal_ineq_iSup_ennreal hsup hnonneg hlam
  rw [← ENNReal.ofReal_toReal (measure_ne_top μ _)] at h
  exact (ENNReal.ofReal_le_ofReal_iff (div_nonneg (integral_nonneg (hnonneg 0)) hlam.le)).mp h

/-- Test-martingale specialization (Appendix A.1 item 4): when `𝔼[E_0] ≤ 1` (e.g. `E_0 = 1`)
and `α > 0`, `ℙ(∃ t, E_t ≥ 1 / α) ≤ α` and `ℙ(sup_t E_t ≥ 1 / α) ≤ α`. -/
theorem ville_test_martingale [IsFiniteMeasure μ]
    {E : ℕ → Ω → ℝ} (hsup : Supermartingale E 𝒢 μ) (hnonneg : ∀ t ω, 0 ≤ E t ω)
    (hinit : ∫ ω, E 0 ω ∂μ ≤ 1) {α : ℝ} (hα : 0 < α) :
    μ.real {ω | ∃ t : ℕ, 1 / α ≤ E t ω} ≤ α ∧
      μ.real {ω | ENNReal.ofReal (1 / α) ≤ ⨆ t : ℕ, ENNReal.ofReal (E t ω)} ≤ α := by
  have hlam : 0 < 1 / α := one_div_pos.mpr hα
  have hdiv : (∫ ω, E 0 ω ∂μ) / (1 / α) ≤ α := by
    calc (∫ ω, E 0 ω ∂μ) / (1 / α) = α * ∫ ω, E 0 ω ∂μ := by field_simp
      _ ≤ α * 1 := mul_le_mul_of_nonneg_left hinit hα.le
      _ = α := mul_one α
  exact ⟨(ville_maximal_ineq_exists hsup hnonneg hlam).trans hdiv,
    (ville_maximal_ineq_iSup hsup hnonneg hlam).trans hdiv⟩

end Ville

end StochologyMathlib.Stochastic
