module

public import Mathlib.Analysis.SpecialFunctions.ImproperIntegrals

/-!
# CRPS Strict Propriety and Pareto `𝒫_1` Integrability Threshold

Formalizes the Continuous Ranked Probability Score (CRPS; Hersbach 2000;
Gneiting & Raftery 2007; Appendix A.2 item 12):
- exact decomposition `CRPS_expected(F, G) - CRPS_expected(G, G) = ∫ (F(t) - G(t))^2 dt`
  and strict propriety (`> 0` whenever `F.cdf ≠ G.cdf`) over finite-support step CDFs,
- Pareto tail CRPS pointwise integrability iff `α > 1 / 2` (`t^{-2α}` in `L¹(c, ∞)`),
- Pareto first-moment failure in `L¹` for `α ≤ 1` (`t · t^{-(α+1)}`), and divergence
  of expected Pareto CRPS for `α ∈ (1 / 2, 1]`.

Scope note: strict propriety is formalized for finite-support step CDFs (`FiniteLaw`, a
strict subclass of `𝒫_1`), while Pareto integrability/divergence characterizes the continuous
`α > 1 / 2` and `α ≤ 1` thresholds.
-/

@[expose] public section

namespace StochologyMathlib.Stochastic

open MeasureTheory Finset Set

section FiniteCRPS

/-- Finite discrete probability law on `ℝ` with non-negative weights summing to `1`. -/
structure FiniteLaw where
  support : Finset ℝ
  prob : ℝ → ℝ
  nonneg : ∀ y, 0 ≤ prob y
  sum_one : ∑ y ∈ support, prob y = 1

/-- Right-continuous step cumulative distribution function `F(t) = ∑_{y ≤ t} p(y)`. -/
noncomputable def FiniteLaw.cdf (F : FiniteLaw) (t : ℝ) : ℝ :=
  ∑ y ∈ F.support, if y ≤ t then F.prob y else 0

/-- Point-mass law at `y`, whose CDF is the step indicator `1_{y ≤ t}`. -/
noncomputable def FiniteLaw.dirac (y : ℝ) : FiniteLaw := ⟨{y}, fun _ => 1, fun _ => zero_le_one, by simp⟩

lemma FiniteLaw.dirac_cdf (y t : ℝ) : (FiniteLaw.dirac y).cdf t = if y ≤ t then 1 else 0 := by
  dsimp [FiniteLaw.cdf, FiniteLaw.dirac]; rw [Finset.sum_singleton]

lemma FiniteLaw.support_nonempty (F : FiniteLaw) : F.support.Nonempty := by
  by_contra h; rw [Finset.not_nonempty_iff_eq_empty] at h; have h1 := F.sum_one; simp [h] at h1

lemma FiniteLaw.cdf_nonneg (F : FiniteLaw) (t : ℝ) : 0 ≤ F.cdf t :=
  Finset.sum_nonneg fun y _ => by split_ifs <;> [exact F.nonneg y; exact le_rfl]

lemma FiniteLaw.cdf_le_one (F : FiniteLaw) (t : ℝ) : F.cdf t ≤ 1 :=
  (Finset.sum_le_sum fun y _ => by split_ifs <;> [exact le_rfl; exact F.nonneg y]).trans_eq F.sum_one

lemma FiniteLaw.cdf_eq_zero_of_lt (F : FiniteLaw) {a t : ℝ} (ha : ∀ y ∈ F.support, a ≤ y) (ht : t < a) :
    F.cdf t = 0 := Finset.sum_eq_zero fun y hy => by simp [not_le.mpr (lt_of_lt_of_le ht (ha y hy))]

lemma FiniteLaw.cdf_eq_one_of_le (F : FiniteLaw) {b t : ℝ} (hb : ∀ y ∈ F.support, y ≤ b) (ht : b ≤ t) :
    F.cdf t = 1 := (Finset.sum_congr rfl fun y hy => by simp [(hb y hy).trans ht]).trans F.sum_one

lemma FiniteLaw.measurable_cdf (F : FiniteLaw) : Measurable F.cdf :=
  Finset.measurable_sum _ fun _ _ => measurable_const.ite measurableSet_Ici measurable_const

lemma FiniteLaw.integrable_continuous_pair (F G : FiniteLaw) (φ : ℝ → ℝ → ℝ)
    (hφ : Continuous (fun p : ℝ × ℝ => φ p.1 p.2)) (h0 : φ 0 0 = 0) (h1 : φ 1 1 = 0) :
    Integrable (fun t => φ (F.cdf t) (G.cdf t)) volume := by
  let S := F.support ∪ G.support
  have hS : S.Nonempty := F.support_nonempty.mono Finset.subset_union_left
  obtain ⟨M, hM⟩ := (isCompact_Icc.prod isCompact_Icc).exists_bound_of_continuousOn
    (hφ.continuousOn : ContinuousOn (fun p : ℝ × ℝ => φ p.1 p.2) (Set.Icc 0 1 ×ˢ Set.Icc 0 1))
  have hm : Measurable (fun t => φ (F.cdf t) (G.cdf t)) :=
    hφ.measurable.comp (F.measurable_cdf.prodMk G.measurable_cdf)
  refine (integrableOn_iff_integrable_of_support_subset (s := Set.Icc (S.min' hS) (S.max' hS))
    fun t ht => ?_).mp (IntegrableOn.of_bound measure_Icc_lt_top hm.aestronglyMeasurable M
      (ae_of_all _ fun t => hM (F.cdf t, G.cdf t)
        ⟨⟨F.cdf_nonneg t, F.cdf_le_one t⟩, ⟨G.cdf_nonneg t, G.cdf_le_one t⟩⟩))
  by_contra hnot; rcases not_and_or.mp hnot with hlt | hgt
  · simp [F.cdf_eq_zero_of_lt (fun _ hz => Finset.min'_le _ _ (Finset.mem_union_left _ hz)) (not_le.mp hlt),
      G.cdf_eq_zero_of_lt (fun _ hz => Finset.min'_le _ _ (Finset.mem_union_right _ hz)) (not_le.mp hlt), h0] at ht
  · simp [F.cdf_eq_one_of_le (fun _ hz => Finset.le_max' _ _ (Finset.mem_union_left _ hz)) (not_le.mp hgt).le,
      G.cdf_eq_one_of_le (fun _ hz => Finset.le_max' _ _ (Finset.mem_union_right _ hz)) (not_le.mp hgt).le, h1] at ht

/-- Sample-path CRPS integrand `(F(t) - 1_{y ≤ t})²`, pointwise `CRPS(F, y)`, and `CRPS_expected(F, G)`. -/
noncomputable def crpsIntegrand (F : FiniteLaw) (y t : ℝ) : ℝ := (F.cdf t - if y ≤ t then 1 else 0) ^ 2
noncomputable def crps (F : FiniteLaw) (y : ℝ) : ℝ := ∫ t : ℝ, crpsIntegrand F y t
noncomputable def expectedCRPS (F G : FiniteLaw) : ℝ := ∑ y ∈ G.support, G.prob y * crps F y

lemma integrable_crpsIntegrand (F : FiniteLaw) (y : ℝ) : Integrable (crpsIntegrand F y) volume := by
  rw [show crpsIntegrand F y = fun t => (F.cdf t - (FiniteLaw.dirac y).cdf t) ^ 2 from by
    ext t; simp [crpsIntegrand, FiniteLaw.dirac_cdf]]
  exact F.integrable_continuous_pair (FiniteLaw.dirac y) (fun a b => (a - b) ^ 2)
    ((continuous_fst.sub continuous_snd).pow 2) (by norm_num) (by norm_num)

lemma integrable_cdf_sq_diff (F G : FiniteLaw) : Integrable (fun t => (F.cdf t - G.cdf t) ^ 2) volume :=
  F.integrable_continuous_pair G (fun a b => (a - b) ^ 2)
    ((continuous_fst.sub continuous_snd).pow 2) (by norm_num) (by norm_num)

lemma integrable_cdf_entropy (G : FiniteLaw) : Integrable (fun t => G.cdf t * (1 - G.cdf t)) volume :=
  G.integrable_continuous_pair G (fun a b => a * (1 - b))
    (continuous_fst.mul (continuous_const.sub continuous_snd)) (by norm_num) (by norm_num)

lemma sum_crpsIntegrand_eq (F G : FiniteLaw) (t : ℝ) :
    ∑ y ∈ G.support, G.prob y * crpsIntegrand F y t =
      (F.cdf t - G.cdf t) ^ 2 + G.cdf t * (1 - G.cdf t) := by
  have hterm : ∀ y ∈ G.support, G.prob y * crpsIntegrand F y t = G.prob y * F.cdf t ^ 2 -
      2 * F.cdf t * (if y ≤ t then G.prob y else 0) + (if y ≤ t then G.prob y else 0) :=
    fun y _ => by simp only [crpsIntegrand]; split_ifs <;> ring
  rw [Finset.sum_congr rfl hterm, Finset.sum_add_distrib, Finset.sum_sub_distrib,
    ← Finset.sum_mul, G.sum_one, ← Finset.mul_sum]
  change 1 * F.cdf t ^ 2 - 2 * F.cdf t * G.cdf t + G.cdf t = (F.cdf t - G.cdf t) ^ 2 + G.cdf t * (1 - G.cdf t)
  ring

/-- Expected CRPS identity: `CRPS_expected(F, G) = ∫ (F - G)² dt + ∫ G(1 - G) dt`. -/
theorem expectedCRPS_eq (F G : FiniteLaw) :
    expectedCRPS F G = (∫ t : ℝ, (F.cdf t - G.cdf t) ^ 2) + ∫ t : ℝ, G.cdf t * (1 - G.cdf t) := by
  calc expectedCRPS F G = ∑ y ∈ G.support, ∫ t : ℝ, G.prob y * crpsIntegrand F y t :=
        Finset.sum_congr rfl fun y _ => by rw [crps, integral_const_mul]
    _ = ∫ t : ℝ, ∑ y ∈ G.support, G.prob y * crpsIntegrand F y t := by
        rw [← integral_finsetSum _ fun y _ => (integrable_crpsIntegrand F y).const_mul _]
    _ = ∫ t : ℝ, ((F.cdf t - G.cdf t) ^ 2 + G.cdf t * (1 - G.cdf t)) := by
        congr 1; ext t; exact sum_crpsIntegrand_eq F G t
    _ = (∫ t : ℝ, (F.cdf t - G.cdf t) ^ 2) + ∫ t : ℝ, G.cdf t * (1 - G.cdf t) :=
        integral_add (integrable_cdf_sq_diff F G) (integrable_cdf_entropy G)

/-- Divergence form of CRPS excess: `CRPS_expected(F, G) - CRPS_expected(G, G) = ∫ (F - G)² dt`. -/
theorem expectedCRPS_sub_self (F G : FiniteLaw) :
    expectedCRPS F G - expectedCRPS G G = ∫ t : ℝ, (F.cdf t - G.cdf t) ^ 2 := by
  linarith [expectedCRPS_eq F G, show expectedCRPS G G = ∫ t : ℝ, G.cdf t * (1 - G.cdf t) from by
    simpa using expectedCRPS_eq G G]

/-- Propriety: `CRPS_expected(G, G) ≤ CRPS_expected(F, G)` for all finite discrete laws `F, G`. -/
theorem expectedCRPS_self_le (F G : FiniteLaw) : expectedCRPS G G ≤ expectedCRPS F G := by
  linarith [expectedCRPS_sub_self F G,
    integral_nonneg (μ := volume) fun t => sq_nonneg (F.cdf t - G.cdf t)]

/-- **Strict propriety of CRPS** on finite-support step CDFs: if `F.cdf ≠ G.cdf`, then
`CRPS_expected(G, G) < CRPS_expected(F, G)`. -/
theorem expectedCRPS_strict_propriety {F G : FiniteLaw} (hne : F.cdf ≠ G.cdf) :
    expectedCRPS G G < expectedCRPS F G := by
  rw [← sub_pos, expectedCRPS_sub_self]
  obtain ⟨t₀, ht₀⟩ : ∃ t₀ : ℝ, F.cdf t₀ ≠ G.cdf t₀ := by
    by_contra h; exact hne (funext fun t => not_not.mp fun ht => h ⟨t, ht⟩)
  let S := (F.support ∪ G.support).filter (fun y => t₀ < y)
  let t₁ : ℝ := if h : S.Nonempty then S.min' h else t₀ + 1
  have ht₀_lt : t₀ < t₁ := by
    dsimp [t₁]; split_ifs with h
    · exact (Finset.mem_filter.mp (Finset.min'_mem S h)).2
    · linarith
  have hstep : ∀ (H : FiniteLaw), H.support ⊆ F.support ∪ G.support →
      ∀ t ∈ Set.Ioc t₀ t₁, t < t₁ → H.cdf t = H.cdf t₀ := fun H hH t ht hlt =>
    Finset.sum_congr rfl fun y hy => by
      by_cases hy₀ : y ≤ t₀
      · simp [hy₀, hy₀.trans ht.1.le]
      · have hyS : y ∈ S := Finset.mem_filter.mpr ⟨hH hy, lt_of_not_ge hy₀⟩
        have ht₁_le : t₁ ≤ y := by
          dsimp [t₁]; split_ifs with h; exact Finset.min'_le _ _ hyS; exact absurd ⟨y, hyS⟩ h
        simp [hy₀, not_le.mpr (hlt.trans_le ht₁_le)]
  let m : ℝ := (t₀ + t₁) / 2
  have hm_gt : t₀ < m := by dsimp [m]; linarith
  have hm_lt : m < t₁ := by dsimp [m]; linarith
  have hcongr : ∫ t in Set.Ioc t₀ m, (F.cdf t - G.cdf t) ^ 2 =
      ∫ _t in Set.Ioc t₀ m, (F.cdf t₀ - G.cdf t₀) ^ 2 :=
    setIntegral_congr_fun measurableSet_Ioc fun t ht => by
      rw [hstep F Finset.subset_union_left t ⟨ht.1, ht.2.trans hm_lt.le⟩ (lt_of_le_of_lt ht.2 hm_lt),
        hstep G Finset.subset_union_right t ⟨ht.1, ht.2.trans hm_lt.le⟩ (lt_of_le_of_lt ht.2 hm_lt)]
  rw [setIntegral_const, smul_eq_mul, Real.volume_real_Ioc_of_le hm_gt.le] at hcongr
  have hle := setIntegral_le_integral (integrable_cdf_sq_diff F G)
    (ae_of_all _ fun _ => sq_nonneg _) (s := Set.Ioc t₀ m)
  linarith [mul_pos (sub_pos.mpr hm_gt) (sq_pos_of_ne_zero (sub_ne_zero.mpr ht₀))]

end FiniteCRPS

section ParetoThreshold

/-- Standard unit-scale Pareto CDF `F_α(t) = 1 - t^{-α}` for `t ≥ 1` and `0` for `t < 1`. -/
noncomputable def paretoCdf (α t : ℝ) : ℝ := if 1 ≤ t then 1 - t ^ (-α) else 0

/-- Tail integrability threshold for CRPS: `t^{-2α}` is integrable on `(c, ∞)` iff `α > 1/2`. -/
theorem pareto_tail_sq_integrable_iff {c α : ℝ} (hc : 0 < c) :
    IntegrableOn (fun t : ℝ => t ^ (-2 * α)) (Set.Ioi c) ↔ (1 / 2 : ℝ) < α := by
  rw [integrableOn_Ioi_rpow_iff hc]; constructor <;> intro h <;> linarith

/-- Pointwise CRPS integrability on the full Pareto law: for every `y ∈ ℝ`,
`(F_α(t) - 1_{y ≤ t})²` is `L¹(ℝ)` iff `α > 1 / 2`. -/
theorem pareto_crps_integrable_iff (α y : ℝ) :
    Integrable (fun t : ℝ => (paretoCdf α t - if y ≤ t then (1 : ℝ) else 0) ^ 2) volume ↔
      (1 / 2 : ℝ) < α := by
  let a : ℝ := min 1 y; let c : ℝ := max 1 y + 1
  have hc_pos : 0 < c := by positivity
  have hc_one : 1 ≤ c := le_trans (le_max_left 1 y) (by linarith)
  have hc_y : y ≤ c := le_trans (le_max_right 1 y) (by linarith)
  let f : ℝ → ℝ := fun t => (paretoCdf α t - if y ≤ t then (1 : ℝ) else 0) ^ 2
  have hf_meas : Measurable f :=
    ((Measurable.ite measurableSet_Ici (measurable_const.sub (measurable_id.pow_const (-α)))
      measurable_const).sub (measurable_const.ite measurableSet_Ici measurable_const)).pow_const 2
  have hf_Iic : IntegrableOn f (Set.Iic c) volume := by
    obtain ⟨M, hM⟩ := isCompact_Icc.exists_bound_of_continuousOn
      (continuousOn_id.rpow_const fun t ht => Or.inl (by dsimp; linarith [ht.1]) :
        ContinuousOn (fun t : ℝ => t ^ (-α)) (Set.Icc 1 c))
    have hM_nn : 0 ≤ M := le_trans (norm_nonneg _) (hM 1 ⟨le_rfl, hc_one⟩)
    have hIcc : IntegrableOn f (Set.Icc a c) volume := by
      refine IntegrableOn.of_bound measure_Icc_lt_top hf_meas.aestronglyMeasurable ((2 + M) ^ 2) ?_
      filter_upwards [ae_restrict_mem measurableSet_Icc] with t ht
      have hpar : |paretoCdf α t| ≤ 1 + M := by
        simp only [paretoCdf]; split_ifs with h1
        · have hMt : |t ^ (-α)| ≤ M := by simpa [Real.norm_eq_abs] using hM t ⟨h1, ht.2⟩
          exact (abs_sub 1 _).trans (by norm_num; linarith)
        · norm_num; linarith
      have hind : |if y ≤ t then (1 : ℝ) else 0| ≤ 1 := by split_ifs <;> norm_num
      dsimp only [f]; rw [Real.norm_eq_abs, abs_of_nonneg (sq_nonneg _), ← sq_abs]
      simpa [abs_of_nonneg (by linarith : 0 ≤ 2 + M)] using
        pow_le_pow_left₀ (abs_nonneg _) ((abs_sub _ _).trans (by linarith : |paretoCdf α t| + _ ≤ 2 + M)) 2
    refine (hIcc.integrable_indicator measurableSet_Icc).integrableOn.congr_fun (fun t ht => ?_)
      measurableSet_Iic
    by_cases hta : a ≤ t
    · rw [Set.indicator_of_mem (⟨hta, ht⟩ : t ∈ Set.Icc a c)]
    · rw [Set.indicator_of_notMem (fun (h : t ∈ Set.Icc a c) => hta h.1)]
      simp [f, paretoCdf, not_le.mpr (lt_of_lt_of_le (not_le.mp hta) (min_le_left 1 y)),
        not_le.mpr (lt_of_lt_of_le (not_le.mp hta) (min_le_right 1 y))]
  have hf_Ioi : IntegrableOn f (Set.Ioi c) volume ↔ (1 / 2 : ℝ) < α := by
    have hcongr := integrableOn_congr_fun (μ := volume) (s := Set.Ioi c) (fun t ht => by
      simp only [f, paretoCdf, hc_one.trans ht.le, hc_y.trans ht.le, ↓reduceIte,
        sub_sub_cancel_left, neg_sq]
      rw [← Real.rpow_natCast, ← Real.rpow_mul (lt_of_lt_of_le hc_pos ht.le).le]; ring_nf)
      measurableSet_Ioi (f := f) (g := fun t : ℝ => t ^ (-2 * α))
    rw [hcongr, pareto_tail_sq_integrable_iff hc_pos]
  rw [← integrableOn_univ, ← Set.Iic_union_Ioi (a := c), integrableOn_union, hf_Ioi]
  exact ⟨fun h => h.2, fun h => ⟨hf_Iic, h⟩⟩

/-- Pareto first-moment integrand `t · t^{-(α + 1)}` is `L¹(c, ∞)` iff `α > 1` (`𝒫_1` regime);
for `α ≤ 1` the first moment fails integrability. -/
theorem pareto_first_moment_integrable_iff {c α : ℝ} (hc : 0 < c) :
    IntegrableOn (fun t : ℝ => t * t ^ (-(α + 1))) (Set.Ioi c) ↔ 1 < α := by
  have hcongr : IntegrableOn (fun t : ℝ => t * t ^ (-(α + 1))) (Set.Ioi c) ↔
      IntegrableOn (fun t : ℝ => t ^ (-α)) (Set.Ioi c) :=
    integrableOn_congr_fun (fun t ht => by
      nth_rw 1 [← Real.rpow_one t]; rw [← Real.rpow_add (hc.trans ht)]; ring_nf) measurableSet_Ioi
  rw [hcongr, integrableOn_Ioi_rpow_iff hc]; constructor <;> intro h <;> linarith

/-- Expected Pareto CRPS divergence on `α ∈ (1 / 2, 1]`: although `CRPS(F_α, y) < ∞` pointwise
for every `y`, its expectation `∫ y > 1, CRPS(F_α, y) · α y^{-(α + 1)} dy` fails `L¹(1, ∞)`. -/
theorem pareto_expected_crps_not_integrable {α : ℝ} (hα_lo : (1 / 2 : ℝ) < α) (hα_hi : α ≤ 1) :
    ¬ IntegrableOn (fun y : ℝ => (∫ t : ℝ, (paretoCdf α t - if y ≤ t then (1 : ℝ) else 0) ^ 2) *
          (α * y ^ (-(α + 1)))) (Set.Ioi 1) := by
  intro hint
  have hint6 := hint.mono (Set.Ioi_subset_Ioi (by norm_num : (1 : ℝ) ≤ 6)) le_rfl
  let c0 : ℝ := 1 - (2 : ℝ) ^ (-α)
  have hc0_pos : 0 < c0 := by
    have := Real.rpow_lt_one_of_one_lt_of_neg (by norm_num : (1 : ℝ) < 2) (by linarith : -α < 0)
    linarith
  let κ : ℝ := α * c0 ^ 2 / 2
  have hκ_pos : 0 < κ := by positivity
  have hsmul : IntegrableOn (fun y : ℝ => κ * y ^ (-α)) (Set.Ioi 6) := by
    refine hint6.mono' (measurable_const.mul (measurable_id.pow_const (-α))).aestronglyMeasurable ?_
    filter_upwards [ae_restrict_mem measurableSet_Ioi] with y hy
    have hy6 : 6 < y := hy; have hy0 : 0 < y := by linarith
    have hint_y := (pareto_crps_integrable_iff α y).mpr hα_lo
    have hIoc_le : (y - 3) * c0 ^ 2 ≤ ∫ t : ℝ, (paretoCdf α t - if y ≤ t then (1 : ℝ) else 0) ^ 2 := by
      rw [show (y - 3) * c0 ^ 2 = ∫ _t in Set.Ioc (2 : ℝ) (y - 1), c0 ^ 2 from by
        rw [setIntegral_const, smul_eq_mul, Real.volume_real_Ioc_of_le (by linarith)]; ring]
      refine (setIntegral_mono_on (integrableOn_const (by simp)) hint_y.integrableOn
        measurableSet_Ioc fun t ht => ?_).trans
        (setIntegral_le_integral hint_y (ae_of_all _ fun _ => sq_nonneg _))
      simp only [paretoCdf, (by linarith [ht.1] : (1 : ℝ) ≤ t), (by linarith [ht.2] : ¬ y ≤ t),
        ↓reduceIte, sub_zero]
      have htpow := Real.rpow_le_rpow_of_nonpos (by norm_num : (0 : ℝ) < 2) ht.1.le (by linarith : -α ≤ 0)
      exact pow_le_pow_left₀ hc0_pos.le (by dsimp [c0]; linarith) 2
    have hdens_nn : 0 ≤ α * y ^ (-(α + 1)) := mul_nonneg (by linarith) (Real.rpow_nonneg hy0.le _)
    have hy_eq : y * y ^ (-(α + 1)) = y ^ (-α) := by
      nth_rw 1 [← Real.rpow_one y]; rw [← Real.rpow_add hy0]; ring_nf
    rw [Real.norm_of_nonneg (mul_nonneg hκ_pos.le (Real.rpow_nonneg hy0.le _))]
    calc κ * y ^ (-α) = (y / 2) * c0 ^ 2 * (α * y ^ (-(α + 1))) := by dsimp [κ]; rw [← hy_eq]; ring
      _ ≤ (y - 3) * c0 ^ 2 * (α * y ^ (-(α + 1))) := by gcongr; linarith
      _ ≤ (∫ t : ℝ, (paretoCdf α t - if y ≤ t then (1 : ℝ) else 0) ^ 2) * (α * y ^ (-(α + 1))) :=
          mul_le_mul_of_nonneg_right hIoc_le hdens_nn
  exact not_integrableOn_Ioi_rpow_of_neg_one_le (a := 6) (s := -α) (by linarith)
    (by have heq : (fun y : ℝ => y ^ (-α)) = fun y => κ⁻¹ * (κ * y ^ (-α)) := by ext y; field_simp
        rw [heq]; exact hsmul.const_mul κ⁻¹)

end ParetoThreshold

end StochologyMathlib.Stochastic
