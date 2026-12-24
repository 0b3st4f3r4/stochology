module

public import Mathlib.Analysis.SpecialFunctions.Log.Deriv
public import Mathlib.MeasureTheory.Measure.ProbabilityMeasure
public import StochologyMathlib.StochasticVille

/-!
# Strategic, Actuarial, Immunological, Cognitive, Commons, and Bifurcation Theorems
Six continuous Tier-C theorems across Books V–VIII & Appendix B Table B.1:
(1) Perdomo contraction (`Ch. 31` / `Ch. 47` / `Ch. 63` / Appendix A §A.3 #17) + minimax saddle (Appendix B Table B.1 `S6R3` / legacy `L27`),
(2) Lundberg ruin bound (`Ch. 40`; legacy `L28`),
(3) Fréchet–Hoeffding gate (`S3R1` / legacy `L13`),
(4) `10 bits/s` cognitive queue (`Ch. 60` / Appendix A §A.2 #15 & §A.3 #19; contextual `S1R1` / legacy `L01`),
(5) Replicator decay (`Ch. 14` / `Ch. 37` / `Ch. 57` / Appendix A §A.9; contextual `S7R1` / legacy `L35`),
(6) Bifurcation fold margin `Δ_fold` (`Ch. 61`).
-/

@[expose] public section

namespace StochologyMathlib.StrategicAndCommons

open Filter MeasureTheory ProbabilityTheory Real Topology

section PerdomoAndMinimax

noncomputable def perdomoMap (μ0 ε lam θ : ℝ) : ℝ := (μ0 + ε * θ) / (1 + lam)
noncomputable def perdomoThetaPS (μ0 ε lam : ℝ) : ℝ := μ0 / (1 + lam - ε)

/-- Continuous real-valued fixed-point characterization for `perdomoMap` (complementing the
discrete rational identity `AlgebraFilter3.rrm_fixed_point`). -/
theorem perdomoMap_unique_fixedPoint {μ0 ε lam θ : ℝ} (hstab : |ε| < 1 + lam) :
    perdomoMap μ0 ε lam θ = θ ↔ θ = perdomoThetaPS μ0 ε lam := by
  have h1 : 0 < 1 + lam := lt_of_le_of_lt (abs_nonneg ε) hstab
  have h2 : 1 + lam - ε ≠ 0 := by linarith [(abs_lt.mp hstab).2]
  unfold perdomoMap perdomoThetaPS; constructor <;> intro h
  · rw [div_eq_iff h1.ne'] at h; exact eq_div_of_mul_eq h2 (by linarith)
  · rw [h]; field_simp [h1.ne', h2]; ring

theorem perdomoMap_lipschitz (μ0 ε lam θ₁ θ₂ : ℝ) (h1 : 0 < 1 + lam) :
    |perdomoMap μ0 ε lam θ₁ - perdomoMap μ0 ε lam θ₂| = (|ε| / (1 + lam)) * |θ₁ - θ₂| := by
  unfold perdomoMap; rw [show (μ0 + ε * θ₁) / (1 + lam) - (μ0 + ε * θ₂) / (1 + lam) =
    (ε / (1 + lam)) * (θ₁ - θ₂) by ring, abs_mul, abs_div, abs_of_pos h1]

theorem perdomoMap_iterate_dist (μ0 ε lam θ₀ : ℝ) (hstab : |ε| < 1 + lam) (n : ℕ) :
    |(perdomoMap μ0 ε lam)^[n] θ₀ - perdomoThetaPS μ0 ε lam| =
      (|ε| / (1 + lam)) ^ n * |θ₀ - perdomoThetaPS μ0 ε lam| := by
  have h1 : 0 < 1 + lam := lt_of_le_of_lt (abs_nonneg ε) hstab
  have hfix := (perdomoMap_unique_fixedPoint (μ0 := μ0) hstab).mpr rfl
  induction n with
  | zero => simp
  | succ k ih =>
    rw [Function.iterate_succ_apply']; conv_lhs => rw [← hfix]
    rw [perdomoMap_lipschitz μ0 ε lam _ _ h1, ih, pow_succ']; ring

/-- Under `|ε| / (1 + λ) < 1`, repeated retraining converges geometrically to `θ_PS`. -/
theorem perdomoMap_iterate_tendsto (μ0 ε lam θ₀ : ℝ) (hstab : |ε| < 1 + lam) :
    Tendsto (fun n : ℕ => (perdomoMap μ0 ε lam)^[n] θ₀) atTop (𝓝 (perdomoThetaPS μ0 ε lam)) := by
  have h1 : 0 < 1 + lam := lt_of_le_of_lt (abs_nonneg ε) hstab
  have hpow : Tendsto (fun n : ℕ => (|ε| / (1 + lam)) ^ n * |θ₀ - perdomoThetaPS μ0 ε lam|)
      atTop (𝓝 0) := by simpa using (tendsto_pow_atTop_nhds_zero_of_lt_one
    (div_nonneg (abs_nonneg ε) h1.le) ((div_lt_one h1).mpr hstab)).mul_const _
  rw [tendsto_iff_norm_sub_tendsto_zero]
  exact hpow.congr fun n => by rw [Real.norm_eq_abs, perdomoMap_iterate_dist μ0 ε lam θ₀ hstab n]

/-- General weak minimax inequality `sup_y inf_x L(x, y) ≤ inf_x sup_y L(x, y)`. -/
theorem minimax_sup_inf_le_inf_sup {α β : Type*} [Nonempty α] [Nonempty β] (L : α → β → ℝ)
    (hb : ∀ y, BddBelow (Set.range fun x => L x y)) (ha : ∀ x, BddAbove (Set.range fun y => L x y)) :
    (⨆ y : β, ⨅ x : α, L x y) ≤ ⨅ x : α, ⨆ y : β, L x y :=
  ciSup_le fun y => le_ciInf fun x => (ciInf_le (hb y) x).trans (le_ciSup (ha x) y)

/-- Saddle-point equality: a saddle `(x₀, y₀)` collapses the minimax gap. -/
theorem minimax_saddle_eq {α β : Type*} [Nonempty α] [Nonempty β] (L : α → β → ℝ)
    (hb : ∀ y, BddBelow (Set.range fun x => L x y)) (ha : ∀ x, BddAbove (Set.range fun y => L x y))
    {x₀ : α} {y₀ : β} (hx : ∀ x, L x₀ y₀ ≤ L x y₀) (hy : ∀ y, L x₀ y ≤ L x₀ y₀) :
    (⨆ y : β, ⨅ x : α, L x y) = L x₀ y₀ ∧ L x₀ y₀ = ⨅ x : α, ⨆ y : β, L x y := by
  have hba : BddAbove (Set.range fun y : β => ⨅ x : α, L x y) :=
    ⟨⨆ y, L x₀ y, by rintro _ ⟨y, rfl⟩; exact (ciInf_le (hb y) x₀).trans (le_ciSup (ha x₀) y)⟩
  have hbb : BddBelow (Set.range fun x : α => ⨆ y : β, L x y) :=
    ⟨⨅ x, L x y₀, by rintro _ ⟨x, rfl⟩; exact (ciInf_le (hb y₀) x).trans (le_ciSup (ha x) y₀)⟩
  have h1 := (le_ciInf hx).trans (le_ciSup hba y₀)
  have h2 := (ciInf_le hbb x₀).trans (ciSup_le hy)
  have hgap := minimax_sup_inf_le_inf_sup L hb ha
  exact ⟨le_antisymm (hgap.trans h2) h1, le_antisymm (h1.trans hgap) h2⟩

end PerdomoAndMinimax

section LundbergRuin

/-- **Lundberg Exponential Ruin Bound (`Ch. 40`; legacy `L28`)**: if `exp(-R * U_t)` is a supermartingale with
`R > 0` and `U_0 = u`, then `ℙ(∃ t, U_t ≤ 0) ≤ exp(-R * u)`. -/
theorem lundberg_ruin_bound {Ω : Type*} {m0 : MeasurableSpace Ω} {μ : Measure Ω}
    [IsProbabilityMeasure μ] {𝒢 : Filtration ℕ m0} {U : ℕ → Ω → ℝ} {R u : ℝ}
    (hR : 0 < R) (hU0 : ∀ ω, U 0 ω = u)
    (hsup : Supermartingale (fun t ω => Real.exp (-R * U t ω)) 𝒢 μ) :
    μ.real {ω | ∃ t : ℕ, U t ω ≤ 0} ≤ Real.exp (-R * u) := by
  have hsub : {ω | ∃ t : ℕ, U t ω ≤ 0} ⊆ {ω | ∃ t : ℕ, 1 ≤ Real.exp (-R * U t ω)} := by
    rintro ω ⟨t, ht⟩
    exact ⟨t, Real.one_le_exp (mul_nonneg_of_nonpos_of_nonpos (neg_nonpos.mpr hR.le) ht)⟩
  have hville := StochologyMathlib.Stochastic.ville_maximal_ineq_exists hsup
    (fun t ω => Real.exp_nonneg _) one_pos
  rw [show ∫ ω, Real.exp (-R * U 0 ω) ∂μ = Real.exp (-R * u) by simp [hU0], div_one] at hville
  exact (measureReal_mono hsub).trans hville

theorem lundberg_ruin_bound_of_condExp {Ω : Type*} {m0 : MeasurableSpace Ω} {μ : Measure Ω}
    [IsProbabilityMeasure μ] {𝒢 : Filtration ℕ m0} {U : ℕ → Ω → ℝ} {R u : ℝ}
    (hR : 0 < R) (hU0 : ∀ ω, U 0 ω = u)
    (hadp : StronglyAdapted 𝒢 (fun t ω => Real.exp (-R * U t ω)))
    (hint : ∀ t, Integrable (fun ω => Real.exp (-R * U t ω)) μ)
    (hcond : ∀ t, μ[fun ω => Real.exp (-R * U (t + 1) ω) | 𝒢 t] ≤ᵐ[μ] fun ω => Real.exp (-R * U t ω)) :
    μ.real {ω | ∃ t : ℕ, U t ω < 0} ≤ Real.exp (-R * u) :=
  (measureReal_mono (by rintro ω ⟨t, ht⟩; exact ⟨t, ht.le⟩)).trans
    (lundberg_ruin_bound hR hU0 (supermartingale_nat hadp hint hcond))

/-- Exact Cramér–Lundberg adjustment coefficient `R = θ / ((1 + θ) * μ_X)` for exponential claims. -/
theorem lundberg_exp_claims_adjustment {lam muX theta : ℝ} (hlam : 0 < lam) (hmu : 0 < muX)
    (hth : 0 < theta) : let R := theta / ((1 + theta) * muX)
    0 < R ∧ muX * R < 1 ∧ lam * ((1 - muX * R)⁻¹ - 1) = ((1 + theta) * lam * muX) * R := by
  dsimp only; have h1 : 0 < 1 + theta := by linarith
  have hmR : muX * (theta / ((1 + theta) * muX)) = theta / (1 + theta) := by field_simp [hmu.ne', h1.ne']
  refine ⟨by positivity, by rw [hmR, div_lt_one h1]; linarith, ?_⟩
  rw [hmR, show 1 - theta / (1 + theta) = (1 + theta)⁻¹ by field_simp [h1.ne']; ring, inv_inv]
  field_simp [hlam.ne', hmu.ne', h1.ne']; ring

end LundbergRuin

section FrechetHoeffding

/-- **Fréchet–Hoeffding two-signal conjunctive gate (`S3R1` / legacy `L13`)**:
`max(P(A) + P(B) - 1, 0) ≤ P(A ∩ B) ≤ min(P(A), P(B))`. -/
theorem frechet_hoeffding_conjunctive {Ω : Type*} [MeasurableSpace Ω] {μ : Measure Ω}
    [IsProbabilityMeasure μ] {A B : Set Ω} (_hA : MeasurableSet A) (hB : MeasurableSet B) :
    max (μ.real A + μ.real B - 1) 0 ≤ μ.real (A ∩ B) ∧
      μ.real (A ∩ B) ≤ min (μ.real A) (μ.real B) := by
  have hup : μ.real (A ∩ B) ≤ min (μ.real A) (μ.real B) :=
    le_min (measureReal_mono Set.inter_subset_left) (measureReal_mono Set.inter_subset_right)
  have hadd : μ.real (A ∪ B) + μ.real (A ∩ B) = μ.real A + μ.real B := measureReal_union_add_inter hB
  have hunion : μ.real (A ∪ B) ≤ 1 := measureReal_le_one
  exact ⟨max_le (by linarith) measureReal_nonneg, hup⟩

theorem frechet_hoeffding_probMeasure {Ω : Type*} [MeasurableSpace Ω] (P : ProbabilityMeasure Ω)
    {A B : Set Ω} (hA : MeasurableSet A) (hB : MeasurableSet B) : max ((P A : ℝ) + (P B : ℝ) - 1) 0 ≤
      (P (A ∩ B) : ℝ) ∧ (P (A ∩ B) : ℝ) ≤ min (P A : ℝ) (P B : ℝ) := by
  simpa [ProbabilityMeasure.coeFn_def] using frechet_hoeffding_conjunctive (μ := (P : Measure Ω)) hA hB

theorem frechet_hoeffding_null_arm_veto {Ω : Type*} [MeasurableSpace Ω] {μ : Measure Ω}
    [IsProbabilityMeasure μ] {A B : Set Ω} (hA : MeasurableSet A) (hB : MeasurableSet B)
    (hveto : μ.real A = 0 ∨ μ.real B = 0) : μ.real (A ∩ B) = 0 := by
  have h := frechet_hoeffding_conjunctive (μ := μ) hA hB
  rcases hveto with h0 | h0
  · exact le_antisymm (h.2.trans (min_le_of_left_le h0.le)) measureReal_nonneg
  · exact le_antisymm (h.2.trans (min_le_of_right_le h0.le)) measureReal_nonneg

end FrechetHoeffding

section CognitiveQueue

def cHumanDefault : ℝ := 10
noncomputable def rhoCog (lam C_human : ℝ) : ℝ := lam / C_human
noncomputable def cogMargin (rho : ℝ) : ℝ := (1 - rho)⁻¹

/-- **Cognitive Queue Utilization Bound (`Ch. 60` / Appendix A §A.2 #15 & §A.3 #19; contextual `S1R1` / legacy `L01`)**: `0 ≤ ρ_cog < 1` and `(1 - ρ_cog)⁻¹ ≥ 1`. -/
theorem rhoCog_lt_one_and_margin_pos {lam C_human : ℝ}
    (hlam0 : 0 ≤ lam) (hC : 0 < C_human) (hlt : lam < C_human) :
    0 ≤ rhoCog lam C_human ∧ rhoCog lam C_human < 1 ∧
      0 < cogMargin (rhoCog lam C_human) ∧ 1 ≤ cogMargin (rhoCog lam C_human) := by
  have hrho0 : 0 ≤ rhoCog lam C_human := div_nonneg hlam0 hC.le
  have hrho1 : rhoCog lam C_human < 1 := (div_lt_one hC).mpr hlt
  have hsub : 0 < 1 - rhoCog lam C_human := sub_pos.mpr hrho1
  exact ⟨hrho0, hrho1, inv_pos.mpr hsub, by rw [cogMargin, one_le_inv₀ hsub]; linarith⟩

theorem rhoCog_tenBits_bound {lam : ℝ} (hlam0 : 0 ≤ lam) (hlt : lam < 10) :
    rhoCog lam cHumanDefault < 1 ∧ 0 < cogMargin (rhoCog lam cHumanDefault) :=
  let h := rhoCog_lt_one_and_margin_pos hlam0 (by norm_num [cHumanDefault]) hlt; ⟨h.2.1, h.2.2.1⟩

/-- Critical slowing down as cognitive utilization `ρ → 1⁻`: `(1 - ρ)⁻¹ → +∞`. -/
theorem cogMargin_tendsto_atTop : Tendsto cogMargin (𝓝[<] 1) atTop := by
  have hcont : ContinuousAt (fun rho : ℝ => 1 - rho) 1 := continuousAt_const.sub continuousAt_id
  have hsub : Tendsto (fun rho : ℝ => 1 - rho) (𝓝[<] 1) (𝓝[>] 0) :=
    tendsto_nhdsWithin_iff.mpr ⟨by simpa using hcont.tendsto.mono_left nhdsWithin_le_nhds,
      (eventually_mem_of_tendsto_nhdsWithin (s := Set.Iio 1) tendsto_id).mono fun _ hr => sub_pos.mpr hr⟩
  exact tendsto_inv_nhdsGT_zero.comp hsub

end CognitiveQueue

section ReplicatorDecay

def gammaSelect (c q : ℝ) : ℝ := c - q

theorem replicator_simplex_sum_zero {ι : Type*} (s : Finset ι) (x f : ι → ℝ)
    (hsum : ∑ i ∈ s, x i = 1) : ∑ i ∈ s, x i * (f i - ∑ j ∈ s, x j * f j) = 0 := by
  simp_rw [mul_sub, Finset.sum_sub_distrib, ← Finset.sum_mul, hsum, one_mul, sub_self]

theorem replicator_logOdds_hasDerivAt {x : ℝ → ℝ} {c q t : ℝ} (hx0 : 0 < x t) (hx1 : x t < 1)
    (hdx : HasDerivAt x (x t * (1 - x t) * gammaSelect c q) t) :
    HasDerivAt (fun s => Real.log (x s / (1 - x s))) (gammaSelect c q) t := by
  have h1x : 0 < 1 - x t := sub_pos.mpr hx1
  convert ((hdx.div (hdx.const_sub 1) h1x.ne').log (div_pos hx0 h1x).ne') using 1
  simp only [Pi.div_apply]; field_simp [hx0.ne', h1x.ne']; ring

/-- **Replicator Selection Decay (`Ch. 14` / `Ch. 37` / `Ch. 57` / Appendix A §A.9; contextual `S7R1` / legacy `L35`)**: for the margin-stripping share `x` (`dx/dt = x(1 - x)(c - q)`, complementary to the compliant share `1 - x`), under `q ≥ c`, `x` is antitone; under `q > c`, `x t → 0`. -/
theorem replicator_nonamplification_and_extinction {x : ℝ → ℝ} {c q : ℝ}
    (hx : ∀ t, 0 < x t ∧ x t < 1) (hdx : ∀ t, HasDerivAt x (x t * (1 - x t) * gammaSelect c q) t) :
    (c ≤ q → Antitone x ∧ ∀ t ≥ 0, x t ≤ x 0) ∧ (c < q → Tendsto x atTop (𝓝 0)) := by
  let L : ℝ → ℝ := fun t => Real.log (x t / (1 - x t)) - gammaSelect c q * t
  have hL0 : ∀ t, HasDerivAt L 0 t := fun t => by
    have hlog := replicator_logOdds_hasDerivAt (hx t).1 (hx t).2 (hdx t)
    convert hlog.sub (by simpa using (hasDerivAt_id t).const_mul (gammaSelect c q)) using 1; simp
  have hodds : ∀ t, x t / (1 - x t) = (x 0 / (1 - x 0)) * Real.exp (gammaSelect c q * t) := fun t => by
    have hc := is_const_of_deriv_eq_zero (fun s => (hL0 s).differentiableAt) (fun s => (hL0 s).deriv) t 0
    rw [← Real.exp_log (div_pos (hx t).1 (sub_pos.mpr (hx t).2)),
      show Real.log (x t / (1 - x t)) = Real.log (x 0 / (1 - x 0)) + gammaSelect c q * t by
        dsimp [L] at hc; linarith, Real.exp_add, Real.exp_log (div_pos (hx 0).1 (sub_pos.mpr (hx 0).2))]
  refine ⟨fun hcq => ?_, fun hcq => ?_⟩
  · have hanti : Antitone x := antitone_of_deriv_nonpos (fun t => (hdx t).differentiableAt) fun t => by
      rw [(hdx t).deriv]; exact mul_nonpos_of_nonneg_of_nonpos
        (mul_nonneg (hx t).1.le (sub_pos.mpr (hx t).2).le) (sub_nonpos.mpr hcq)
    exact ⟨hanti, fun t ht => hanti ht⟩
  · have hexp : Tendsto (fun t : ℝ => (x 0 / (1 - x 0)) * Real.exp (gammaSelect c q * t))
        atTop (𝓝 0) := by
      simpa [gammaSelect] using (Real.tendsto_exp_atBot.comp
        (tendsto_id.const_mul_atTop_of_neg (sub_neg.mpr hcq))).const_mul (x 0 / (1 - x 0))
    refine squeeze_zero (fun t => (hx t).1.le) (fun t => ?_) hexp
    rw [← hodds t]; exact le_div_self (hx t).1.le (sub_pos.mpr (hx t).2) (by linarith [(hx t).1])

end ReplicatorDecay

section BifurcationFold

def deltaFold (a gammaConv L_eff : ℝ) : ℝ := (1 - a) ^ 2 - 4 * a * gammaConv * L_eff
noncomputable def muCrit (a gammaConv : ℝ) : ℝ := (1 - a) ^ 2 / (4 * a * gammaConv)
noncomputable def foldRootMinus (a gammaConv L_eff : ℝ) : ℝ :=
  ((1 - a) - Real.sqrt (deltaFold a gammaConv L_eff)) / (2 * a * gammaConv)
noncomputable def foldRootPlus (a gammaConv L_eff : ℝ) : ℝ :=
  ((1 - a) + Real.sqrt (deltaFold a gammaConv L_eff)) / (2 * a * gammaConv)
def foldJacobian (a gammaConv d : ℝ) : ℝ := a * (1 + 2 * gammaConv * d)

theorem deltaFold_iff_lt_muCrit {a gammaConv L_eff : ℝ} (ha0 : 0 < a) (hg : 0 < gammaConv) :
    0 < deltaFold a gammaConv L_eff ↔ L_eff < muCrit a gammaConv := by
  have h4 : 0 < 4 * a * gammaConv := by positivity
  unfold deltaFold muCrit; rw [sub_pos, lt_div_iff₀' h4]

/-- **Coupled Bifurcation Fold Roots & Jacobian (`Ch. 61`)**. -/
theorem foldEquilibria_roots_and_jacobian {a gammaConv L_eff : ℝ}
    (ha0 : 0 < a) (hg : 0 < gammaConv) (hdelta : 0 ≤ deltaFold a gammaConv L_eff) :
    a * gammaConv * (foldRootMinus a gammaConv L_eff) ^ 2 - (1 - a) * foldRootMinus a gammaConv L_eff + L_eff = 0 ∧
      a * gammaConv * (foldRootPlus a gammaConv L_eff) ^ 2 - (1 - a) * foldRootPlus a gammaConv L_eff + L_eff = 0 ∧
      foldJacobian a gammaConv (foldRootMinus a gammaConv L_eff) = 1 - Real.sqrt (deltaFold a gammaConv L_eff) ∧
      foldJacobian a gammaConv (foldRootPlus a gammaConv L_eff) = 1 + Real.sqrt (deltaFold a gammaConv L_eff) := by
  have hsq : Real.sqrt (deltaFold a gammaConv L_eff) ^ 2 = deltaFold a gammaConv L_eff := Real.sq_sqrt hdelta
  have h2 : 2 * a * gammaConv ≠ 0 := by positivity
  have hd : deltaFold a gammaConv L_eff = (1 - a) ^ 2 - 4 * a * gammaConv * L_eff := rfl
  unfold foldRootMinus foldRootPlus foldJacobian
  exact ⟨by field_simp [h2]; linear_combination hsq + hd,
    by field_simp [h2]; linear_combination hsq + hd,
    by field_simp [h2]; ring, by field_simp [h2]; ring⟩

/-- Before `μ_crit` (`L_eff < μ_crit`), `d̄_-` is locally contractive: `0 < J(d̄_-) < 1`. -/
theorem fold_local_stability_before_muCrit {a gammaConv L_eff : ℝ}
    (ha0 : 0 < a) (ha1 : a < 1) (hg : 0 < gammaConv) (hL0 : 0 ≤ L_eff) (hcrit : L_eff < muCrit a gammaConv) :
    0 < foldJacobian a gammaConv (foldRootMinus a gammaConv L_eff) ∧
      foldJacobian a gammaConv (foldRootMinus a gammaConv L_eff) < 1 := by
  have hdelta : 0 < deltaFold a gammaConv L_eff := (deltaFold_iff_lt_muCrit ha0 hg).mpr hcrit
  rw [(foldEquilibria_roots_and_jacobian ha0 hg hdelta.le).2.2.1]
  have hsqrt_pos : 0 < Real.sqrt (deltaFold a gammaConv L_eff) := Real.sqrt_pos.mpr hdelta
  have hle : deltaFold a gammaConv L_eff ≤ (1 - a) ^ 2 := by
    unfold deltaFold; linarith [show 0 ≤ 4 * a * gammaConv * L_eff by positivity]
  have hsqrt_le : Real.sqrt (deltaFold a gammaConv L_eff) ≤ 1 - a := by
    simpa [Real.sqrt_sq (sub_pos.mpr ha1).le] using Real.sqrt_le_sqrt hle
  exact ⟨by linarith, by linarith⟩

/-- Past `μ_crit` (`L_eff > μ_crit`), no real equilibrium exists (`Δ_fold < 0`). -/
theorem fold_no_real_equilibrium_past_muCrit {a gammaConv L_eff : ℝ}
    (ha0 : 0 < a) (hg : 0 < gammaConv) (hcrit : muCrit a gammaConv < L_eff) (d : ℝ) :
    0 < a * gammaConv * d ^ 2 - (1 - a) * d + L_eff := by
  have h4 : 0 < 4 * a * gammaConv := by positivity
  have hdelta_neg : deltaFold a gammaConv L_eff < 0 := by
    unfold deltaFold muCrit at *; rw [div_lt_iff₀' h4] at hcrit; linarith
  have hid : 4 * a * gammaConv * (a * gammaConv * d ^ 2 - (1 - a) * d + L_eff) =
      (2 * a * gammaConv * d - (1 - a)) ^ 2 - deltaFold a gammaConv L_eff := by unfold deltaFold; ring
  exact pos_of_mul_pos_right (by rw [hid]; linarith [sq_nonneg (2 * a * gammaConv * d - (1 - a))]) h4.le

end BifurcationFold

end StochologyMathlib.StrategicAndCommons
