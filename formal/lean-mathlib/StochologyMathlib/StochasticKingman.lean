module

public import Mathlib.MeasureTheory.Function.LpSpace.Basic
public import Mathlib.MeasureTheory.Integral.Bochner.Basic
public import Mathlib.Probability.Independence.Integration

/-!
# Kingman's `GI/G/1` Queue Waiting-Time Bound

Formalizes Kingman's bound for the stationary `GI/G/1` queue (Kingman 1961, 1962;
Appendix A.2 item 15):
1. Deterministic Lindley recursion `W_{n+1} = max (W_n + U_n) 0` and idle time
   `I_{n+1} = max (-(W_n + U_n)) 0`, with orthogonality `W_{n+1} * I_{n+1} = 0`
   (`lindley_orthogonal`) and the quadratic identity
   `W_{n+1}^2 + I_{n+1}^2 = (W_n + U_n)^2` (`lindley_sq_identity`).
2. Stationary second-moment bound `𝔼[W] ≤ 𝔼[U^2] / (2 * (-𝔼[U]))`
   (`kingman_stationary_second_moment_bound`) and stationary variance bound
   `𝔼[W] ≤ Var(U) / (2 * (-𝔼[U]))` (`kingman_stationary_variance_bound`) using
   `𝔼[I] = -𝔼[U]` and `𝔼[I^2] ≥ (𝔼[I])^2`.
3. Explicit `GI/G/1` Kingman bound under `ρ ∈ (0, 1)` (`kingman_gig1_bound`):
   `𝔼[W] ≤ ((c_a^2 / ρ^2 + c_s^2) / 2) * (ρ / (1 - ρ)) * τ_s`.
-/

@[expose] public section

namespace StochologyMathlib.Stochastic

open MeasureTheory ProbabilityTheory

section LindleyDeterministic

/-- Lindley waiting-time update `W_{n+1} = max (W_n + U_n) 0`. -/
def lindleyNext (w u : ℝ) : ℝ := max (w + u) 0

/-- Idle-time complement `I_{n+1} = max (-(W_n + U_n)) 0`. -/
def lindleyIdle (w u : ℝ) : ℝ := max (-(w + u)) 0

/-- Sample-path Lindley waiting-time sequence starting from `w₀`. -/
def lindleySeq (w0 : ℝ) (u : ℕ → ℝ) : ℕ → ℝ
  | 0 => w0
  | n + 1 => lindleyNext (lindleySeq w0 u n) (u n)

/-- Sample-path idle time at step `n + 1`. -/
def lindleyIdleSeq (w0 : ℝ) (u : ℕ → ℝ) (n : ℕ) : ℝ :=
  lindleyIdle (lindleySeq w0 u n) (u n)

lemma lindleyNext_nonneg (w u : ℝ) : 0 ≤ lindleyNext w u := le_max_right _ 0

lemma lindleyIdle_nonneg (w u : ℝ) : 0 ≤ lindleyIdle w u := le_max_right _ 0

/-- Orthogonality of post-step waiting time and idle time: `W_{n+1} * I_{n+1} = 0`. -/
theorem lindley_orthogonal (w u : ℝ) : lindleyNext w u * lindleyIdle w u = 0 := by
  simp only [lindleyNext, lindleyIdle, max_def]
  split_ifs <;> nlinarith

/-- Difference identity: `W_{n+1} - I_{n+1} = W_n + U_n`. -/
theorem lindley_diff (w u : ℝ) : lindleyNext w u - lindleyIdle w u = w + u := by
  simp only [lindleyNext, lindleyIdle, max_def]
  split_ifs <;> linarith

/-- Lindley quadratic identity: `W_{n+1}^2 + I_{n+1}^2 = (W_n + U_n)^2`. -/
theorem lindley_sq_identity (w u : ℝ) :
    lindleyNext w u ^ 2 + lindleyIdle w u ^ 2 = (w + u) ^ 2 := by
  calc lindleyNext w u ^ 2 + lindleyIdle w u ^ 2
      = (lindleyNext w u - lindleyIdle w u) ^ 2 + 2 * (lindleyNext w u * lindleyIdle w u) := by
        ring
    _ = (w + u) ^ 2 := by rw [lindley_diff, lindley_orthogonal]; ring

theorem lindleySeq_orthogonal (w0 : ℝ) (u : ℕ → ℝ) (n : ℕ) :
    lindleySeq w0 u (n + 1) * lindleyIdleSeq w0 u n = 0 :=
  lindley_orthogonal _ _

theorem lindleySeq_sq_identity (w0 : ℝ) (u : ℕ → ℝ) (n : ℕ) :
    lindleySeq w0 u (n + 1) ^ 2 + lindleyIdleSeq w0 u n ^ 2 =
      (lindleySeq w0 u n + u n) ^ 2 :=
  lindley_sq_identity _ _

end LindleyDeterministic

section StationaryMoments

private lemma integrable_mul_of_memLp {Ω : Type*} [MeasurableSpace Ω] {μ : Measure Ω}
    {X Y : Ω → ℝ} (hX : MemLp X 2 μ) (hY : MemLp Y 2 μ) :
    Integrable (fun ω => X ω * Y ω) μ := by
  have hdom : Integrable (fun ω => (X ω ^ 2 + Y ω ^ 2) / 2) μ :=
    (hX.integrable_sq.add hY.integrable_sq).div_const 2
  refine hdom.mono' (hX.aestronglyMeasurable.mul hY.aestronglyMeasurable) (ae_of_all _ fun ω => ?_)
  rw [Real.norm_eq_abs, abs_mul]
  nlinarith [sq_nonneg (|X ω| - |Y ω|), sq_abs (X ω), sq_abs (Y ω)]

private lemma integrable_lindleyNext_sq {Ω : Type*} [MeasurableSpace Ω] {μ : Measure Ω}
    {W U : Ω → ℝ} (hW : MemLp W 2 μ) (hU : MemLp U 2 μ) :
    Integrable (fun ω => lindleyNext (W ω) (U ω) ^ 2) μ := by
  have hWU : MemLp (fun ω => W ω + U ω) 2 μ := hW.add hU
  have hmeas : AEStronglyMeasurable (fun ω => lindleyNext (W ω) (U ω) ^ 2) μ :=
    ((continuous_id.max continuous_const).pow 2).comp_aestronglyMeasurable hWU.aestronglyMeasurable
  refine hWU.integrable_sq.mono' hmeas (ae_of_all _ fun ω => ?_)
  rw [Real.norm_of_nonneg (sq_nonneg _)]
  have hI : 0 ≤ lindleyIdle (W ω) (U ω) ^ 2 := sq_nonneg _
  linarith [lindley_sq_identity (W ω) (U ω)]

private lemma integrable_lindleyIdle_sq {Ω : Type*} [MeasurableSpace Ω] {μ : Measure Ω}
    {W U : Ω → ℝ} (hW : MemLp W 2 μ) (hU : MemLp U 2 μ) :
    Integrable (fun ω => lindleyIdle (W ω) (U ω) ^ 2) μ := by
  have hWU : MemLp (fun ω => W ω + U ω) 2 μ := hW.add hU
  have hmeas : AEStronglyMeasurable (fun ω => lindleyIdle (W ω) (U ω) ^ 2) μ :=
    ((continuous_id.neg.max continuous_const).pow 2).comp_aestronglyMeasurable hWU.aestronglyMeasurable
  refine hWU.integrable_sq.mono' hmeas (ae_of_all _ fun ω => ?_)
  rw [Real.norm_of_nonneg (sq_nonneg _)]
  have hW' : 0 ≤ lindleyNext (W ω) (U ω) ^ 2 := sq_nonneg _
  linarith [lindley_sq_identity (W ω) (U ω)]

private lemma integral_sq_ge_sq_integral {Ω : Type*} [MeasurableSpace Ω] {μ : Measure Ω}
    [IsProbabilityMeasure μ] {f : Ω → ℝ} (hf : Integrable f μ)
    (hf2 : Integrable (fun ω => f ω ^ 2) μ) :
    (∫ ω, f ω ∂μ) ^ 2 ≤ ∫ ω, f ω ^ 2 ∂μ := by
  set m : ℝ := ∫ ω, f ω ∂μ
  have h1 : Integrable (fun ω => f ω ^ 2 - 2 * m * f ω) μ := hf2.sub (hf.const_mul (2 * m))
  have h2 : Integrable (fun _ : Ω => m ^ 2) μ := integrable_const _
  have hnonneg : 0 ≤ ∫ ω, (f ω ^ 2 - 2 * m * f ω + m ^ 2) ∂μ :=
    integral_nonneg fun ω => show (0 : ℝ) ≤ f ω ^ 2 - 2 * m * f ω + m ^ 2 by
      nlinarith [sq_nonneg (f ω - m)]
  rw [integral_add h1 h2, integral_sub hf2 (hf.const_mul (2 * m)), integral_const_mul] at hnonneg
  simp only [integral_const, smul_eq_mul, measureReal_def, measure_univ, ENNReal.toReal_one,
    one_mul] at hnonneg
  linarith

/-- Moment identity from the stationary Lindley recursion:
`2 * (-𝔼[U]) * 𝔼[W] + 𝔼[I^2] = 𝔼[U^2]`. -/
lemma lindley_stationary_moment_identity {Ω : Type*} [MeasurableSpace Ω] {μ : Measure Ω}
    {W U : Ω → ℝ} (hW : MemLp W 2 μ) (hU : MemLp U 2 μ)
    (hindep : IndepFun W U μ)
    (hstat2 : ∫ ω, lindleyNext (W ω) (U ω) ^ 2 ∂μ = ∫ ω, W ω ^ 2 ∂μ) :
    2 * (-∫ ω, U ω ∂μ) * ∫ ω, W ω ∂μ + ∫ ω, lindleyIdle (W ω) (U ω) ^ 2 ∂μ =
      ∫ ω, U ω ^ 2 ∂μ := by
  have hW'2 := integrable_lindleyNext_sq hW hU
  have hI2 := integrable_lindleyIdle_sq hW hU
  have hWU := integrable_mul_of_memLp hW hU
  have hLHS : ∫ ω, (lindleyNext (W ω) (U ω) ^ 2 + lindleyIdle (W ω) (U ω) ^ 2) ∂μ =
      ∫ ω, W ω ^ 2 ∂μ + ∫ ω, lindleyIdle (W ω) (U ω) ^ 2 ∂μ := by
    rw [integral_add hW'2 hI2, hstat2]
  have hRHS : ∫ ω, (W ω + U ω) ^ 2 ∂μ =
      ∫ ω, W ω ^ 2 ∂μ + 2 * ∫ ω, W ω * U ω ∂μ + ∫ ω, U ω ^ 2 ∂μ := by
    have hsum : Integrable (fun ω => W ω ^ 2 + 2 * (W ω * U ω)) μ :=
      hW.integrable_sq.add (hWU.const_mul 2)
    have heq : (fun ω => (W ω + U ω) ^ 2) = fun ω => (W ω ^ 2 + 2 * (W ω * U ω)) + U ω ^ 2 := by
      ext ω; ring
    rw [heq, integral_add hsum hU.integrable_sq,
      integral_add hW.integrable_sq (hWU.const_mul 2), integral_const_mul]
  have hid : ∫ ω, (lindleyNext (W ω) (U ω) ^ 2 + lindleyIdle (W ω) (U ω) ^ 2) ∂μ =
      ∫ ω, (W ω + U ω) ^ 2 ∂μ := integral_congr_ae (ae_of_all _ fun ω => lindley_sq_identity _ _)
  have hprod : ∫ ω, W ω * U ω ∂μ = (∫ ω, W ω ∂μ) * ∫ ω, U ω ∂μ :=
    hindep.integral_fun_mul_eq_mul_integral hW.aestronglyMeasurable hU.aestronglyMeasurable
  linarith

/-- Stationary second-moment bound for Lindley queues:
`𝔼[W] ≤ 𝔼[U^2] / (2 * (-𝔼[U]))` when `𝔼[U] < 0`. -/
theorem kingman_stationary_second_moment_bound {Ω : Type*} [MeasurableSpace Ω] {μ : Measure Ω}
    {W U : Ω → ℝ} (hW : MemLp W 2 μ) (hU : MemLp U 2 μ)
    (hindep : IndepFun W U μ)
    (hstat2 : ∫ ω, lindleyNext (W ω) (U ω) ^ 2 ∂μ = ∫ ω, W ω ^ 2 ∂μ)
    (hdrift : ∫ ω, U ω ∂μ < 0) :
    ∫ ω, W ω ∂μ ≤ (∫ ω, U ω ^ 2 ∂μ) / (2 * (-∫ ω, U ω ∂μ)) := by
  have hmom := lindley_stationary_moment_identity hW hU hindep hstat2
  have hI2 : 0 ≤ ∫ ω, lindleyIdle (W ω) (U ω) ^ 2 ∂μ := integral_nonneg fun _ => sq_nonneg _
  have hden : 0 < 2 * (-∫ ω, U ω ∂μ) := by linarith
  rw [le_div_iff₀ hden]
  linarith

/-- Stationary idle-time expectation `𝔼[I] = -𝔼[U]` when `𝔼[W'] = 𝔼[W]`. -/
lemma stationary_idle_expectation {Ω : Type*} [MeasurableSpace Ω] {μ : Measure Ω}
    [IsProbabilityMeasure μ] {W U : Ω → ℝ} (hW : MemLp W 2 μ) (hU : MemLp U 2 μ)
    (hstat1 : ∫ ω, lindleyNext (W ω) (U ω) ∂μ = ∫ ω, W ω ∂μ) :
    ∫ ω, lindleyIdle (W ω) (U ω) ∂μ = -∫ ω, U ω ∂μ := by
  have hWi : Integrable W μ := hW.integrable one_le_two
  have hUi : Integrable U μ := hU.integrable one_le_two
  have hW'i : Integrable (fun ω => lindleyNext (W ω) (U ω)) μ := (hWi.add hUi).pos_part
  have hIi : Integrable (fun ω => lindleyIdle (W ω) (U ω)) μ := (hWi.add hUi).neg.pos_part
  have hdiff : ∫ ω, (lindleyNext (W ω) (U ω) - lindleyIdle (W ω) (U ω)) ∂μ =
      ∫ ω, (W ω + U ω) ∂μ := integral_congr_ae (ae_of_all _ fun ω => lindley_diff _ _)
  rw [integral_sub hW'i hIi, integral_add hWi hUi, hstat1] at hdiff
  linarith

/-- Sharp stationary Kingman variance bound: `𝔼[W] ≤ Var(U) / (2 * (-𝔼[U]))`
where `Var(U) = 𝔼[U^2] - (𝔼[U])^2`. -/
theorem kingman_stationary_variance_bound {Ω : Type*} [MeasurableSpace Ω] {μ : Measure Ω}
    [IsProbabilityMeasure μ] {W U : Ω → ℝ} (hW : MemLp W 2 μ) (hU : MemLp U 2 μ)
    (hindep : IndepFun W U μ)
    (hstat1 : ∫ ω, lindleyNext (W ω) (U ω) ∂μ = ∫ ω, W ω ∂μ)
    (hstat2 : ∫ ω, lindleyNext (W ω) (U ω) ^ 2 ∂μ = ∫ ω, W ω ^ 2 ∂μ)
    (hdrift : ∫ ω, U ω ∂μ < 0) :
    ∫ ω, W ω ∂μ ≤ ((∫ ω, U ω ^ 2 ∂μ) - (∫ ω, U ω ∂μ) ^ 2) / (2 * (-∫ ω, U ω ∂μ)) := by
  have hmom := lindley_stationary_moment_identity hW hU hindep hstat2
  have hI_mean := stationary_idle_expectation hW hU hstat1
  have hIi : Integrable (fun ω => lindleyIdle (W ω) (U ω)) μ :=
    ((hW.integrable one_le_two).add (hU.integrable one_le_two)).neg.pos_part
  have hI2_ge : (∫ ω, U ω ∂μ) ^ 2 ≤ ∫ ω, lindleyIdle (W ω) (U ω) ^ 2 ∂μ := by
    calc (∫ ω, U ω ∂μ) ^ 2 = (-∫ ω, U ω ∂μ) ^ 2 := by ring
      _ = (∫ ω, lindleyIdle (W ω) (U ω) ∂μ) ^ 2 := by rw [hI_mean]
      _ ≤ ∫ ω, lindleyIdle (W ω) (U ω) ^ 2 ∂μ :=
          integral_sq_ge_sq_integral hIi (integrable_lindleyIdle_sq hW hU)
  have hden : 0 < 2 * (-∫ ω, U ω ∂μ) := by linarith
  rw [le_div_iff₀ hden]
  linarith

end StationaryMoments

section KingmanGIG1

/-- **Kingman's Explicit `GI/G/1` Queue Bound** (Appendix A.2 item 15):
for stationary waiting time `W`, service time `S` (mean `τ_s > 0`, squared CV `c_s^2`),
and independent interarrival time `A` (mean `τ_s / ρ`, squared CV `c_a^2`) with
traffic utilization `ρ ∈ (0, 1)`,
  `𝔼[W] ≤ ((c_a^2 / ρ^2 + c_s^2) / 2) * (ρ / (1 - ρ)) * τ_s`. -/
theorem kingman_gig1_bound {Ω : Type*} [MeasurableSpace Ω] {μ : Measure Ω}
    [IsProbabilityMeasure μ] {W S A : Ω → ℝ}
    (hW : MemLp W 2 μ) (hS : MemLp S 2 μ) (hA : MemLp A 2 μ)
    {ρ τs ca2 cs2 : ℝ} (hρ0 : 0 < ρ) (hρ1 : ρ < 1) (hτs : 0 < τs)
    (hS_mean : ∫ ω, S ω ∂μ = τs) (hA_mean : ∫ ω, A ω ∂μ = τs / ρ)
    (hS_var : (∫ ω, S ω ^ 2 ∂μ) - (∫ ω, S ω ∂μ) ^ 2 = cs2 * τs ^ 2)
    (hA_var : (∫ ω, A ω ^ 2 ∂μ) - (∫ ω, A ω ∂μ) ^ 2 = ca2 * (τs / ρ) ^ 2)
    (hindep_SA : IndepFun S A μ)
    (hindep_WU : IndepFun W (fun ω => S ω - A ω) μ)
    (hstat1 : ∫ ω, lindleyNext (W ω) (S ω - A ω) ∂μ = ∫ ω, W ω ∂μ)
    (hstat2 : ∫ ω, lindleyNext (W ω) (S ω - A ω) ^ 2 ∂μ = ∫ ω, W ω ^ 2 ∂μ) :
    ∫ ω, W ω ∂μ ≤ ((ca2 / ρ ^ 2 + cs2) / 2) * (ρ / (1 - ρ)) * τs := by
  let U : Ω → ℝ := fun ω => S ω - A ω
  have hU : MemLp U 2 μ := hS.sub hA
  have hSi : Integrable S μ := hS.integrable one_le_two
  have hAi : Integrable A μ := hA.integrable one_le_two
  have hSA : Integrable (fun ω => S ω * A ω) μ := integrable_mul_of_memLp hS hA
  have hU_mean : ∫ ω, U ω ∂μ = -((1 - ρ) / ρ) * τs := by
    have : ∫ ω, U ω ∂μ = ∫ ω, S ω ∂μ - ∫ ω, A ω ∂μ := integral_sub hSi hAi
    rw [this, hS_mean, hA_mean]
    have hρne : ρ ≠ 0 := ne_of_gt hρ0
    field_simp; ring
  have hdrift : ∫ ω, U ω ∂μ < 0 := by
    rw [hU_mean]
    have hpos : 0 < ((1 - ρ) / ρ) * τs := mul_pos (div_pos (sub_pos.mpr hρ1) hρ0) hτs
    linarith
  have hU2 : ∫ ω, U ω ^ 2 ∂μ =
      ∫ ω, S ω ^ 2 ∂μ - 2 * ((∫ ω, S ω ∂μ) * ∫ ω, A ω ∂μ) + ∫ ω, A ω ^ 2 ∂μ := by
    have hsub : Integrable (fun ω => S ω ^ 2 - 2 * (S ω * A ω)) μ :=
      hS.integrable_sq.sub (hSA.const_mul 2)
    have heq : (fun ω => U ω ^ 2) = fun ω => (S ω ^ 2 - 2 * (S ω * A ω)) + A ω ^ 2 := by
      ext ω; simp only [U]; ring
    rw [heq, integral_add hsub hA.integrable_sq,
      integral_sub hS.integrable_sq (hSA.const_mul 2), integral_const_mul,
      hindep_SA.integral_fun_mul_eq_mul_integral hS.aestronglyMeasurable hA.aestronglyMeasurable]
  have hU_var : (∫ ω, U ω ^ 2 ∂μ) - (∫ ω, U ω ∂μ) ^ 2 = (ca2 / ρ ^ 2 + cs2) * τs ^ 2 := by
    have hmean2 : ∫ ω, U ω ∂μ = ∫ ω, S ω ∂μ - ∫ ω, A ω ∂μ := integral_sub hSi hAi
    rw [hU2, hmean2]
    have hsum_var : (∫ ω, S ω ^ 2 ∂μ - 2 * ((∫ ω, S ω ∂μ) * ∫ ω, A ω ∂μ) + ∫ ω, A ω ^ 2 ∂μ) -
        (∫ ω, S ω ∂μ - ∫ ω, A ω ∂μ) ^ 2 =
        ((∫ ω, S ω ^ 2 ∂μ) - (∫ ω, S ω ∂μ) ^ 2) + ((∫ ω, A ω ^ 2 ∂μ) - (∫ ω, A ω ∂μ) ^ 2) := by
      ring
    rw [hsum_var, hS_var, hA_var]
    have hρne : ρ ≠ 0 := ne_of_gt hρ0
    field_simp; ring
  have hbound := kingman_stationary_variance_bound hW hU hindep_WU hstat1 hstat2 hdrift
  rw [hU_var, hU_mean] at hbound
  have hρne : ρ ≠ 0 := ne_of_gt hρ0
  have h1ρne : 1 - ρ ≠ 0 := ne_of_gt (sub_pos.mpr hρ1)
  have hτsne : τs ≠ 0 := ne_of_gt hτs
  have hid : ((ca2 / ρ ^ 2 + cs2) * τs ^ 2) / (2 * -(-((1 - ρ) / ρ) * τs)) =
      ((ca2 / ρ ^ 2 + cs2) / 2) * (ρ / (1 - ρ)) * τs := by
    field_simp
  rwa [hid] at hbound

end KingmanGIG1

end StochologyMathlib.Stochastic
