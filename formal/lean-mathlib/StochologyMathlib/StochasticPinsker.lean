module

public import StochologyMathlib.StochasticBinaryPinsker
public import Mathlib.InformationTheory.KullbackLeibler.KLFun
public import Mathlib.Analysis.Convex.Jensen
public import Mathlib.Probability.ProbabilityMassFunction.Basic

/-!
# Pinsker's Inequality for Finite Discrete Distributions

Formalizes Pinsker's inequality `2 * TV(p, q)^2 ≤ KL(p || q)` over finite distributions
`p, q : α → ℝ` (and `PMF α`) via Mathlib's `InformationTheory.klFun` convexity
(log-sum / data-processing onto the Scheffé set `{x | q x ≤ p x}`) and the scalar
binary Pinsker bound from `StochasticBinaryPinsker`.
-/

@[expose] public section

namespace StochologyMathlib.Stochastic

open Real Finset InformationTheory

/-- Total variation distance `TV(p, q) = (1/2) * ∑ x, |p x - q x|` on a finite space. -/
noncomputable def tvDist {α : Type*} [Fintype α] (p q : α → ℝ) : ℝ :=
  (1 / 2 : ℝ) * ∑ x : α, |p x - q x|

/-- Finite Kullback-Leibler divergence `KL(p || q) = ∑ x, p x * log (p x / q x)`. -/
noncomputable def klFinite {α : Type*} [Fintype α] (p q : α → ℝ) : ℝ :=
  ∑ x : α, p x * Real.log (p x / q x)

/-- Scheffé identity: `TV(p, q) = ∑_{q ≤ p} p x - ∑_{q ≤ p} q x` for distributions. -/
lemma tvDist_eq_scheffe {α : Type*} [Fintype α] {p q : α → ℝ}
    (hp1 : ∑ x : α, p x = 1) (hq1 : ∑ x : α, q x = 1) :
    let A : Finset α := Finset.univ.filter fun x => q x ≤ p x
    tvDist p q = (∑ x ∈ A, p x) - (∑ x ∈ A, q x) := by
  classical
  intro A
  have hsum_abs : ∑ x : α, |p x - q x| =
      (∑ x ∈ A, (p x - q x)) + (∑ x ∈ Aᶜ, (q x - p x)) := by
    rw [← Finset.sum_add_sum_compl A (fun x => |p x - q x|)]
    congr 1
    · refine Finset.sum_congr rfl fun x hx => ?_
      simp only [A, Finset.mem_filter, Finset.mem_univ, true_and] at hx
      exact abs_of_nonneg (sub_nonneg.mpr hx)
    · refine Finset.sum_congr rfl fun x hx => ?_
      simp only [A, Finset.mem_compl, Finset.mem_filter, Finset.mem_univ, true_and, not_le] at hx
      rw [abs_of_neg (sub_neg.mpr hx)]; ring
  have hcomp_p : ∑ x ∈ Aᶜ, p x = 1 - ∑ x ∈ A, p x := by
    have := Finset.sum_add_sum_compl A p; linarith
  have hcomp_q : ∑ x ∈ Aᶜ, q x = 1 - ∑ x ∈ A, q x := by
    have := Finset.sum_add_sum_compl A q; linarith
  simp only [tvDist, hsum_abs, Finset.sum_sub_distrib, hcomp_p, hcomp_q]
  ring

/-- Expression of `klFinite` via `InformationTheory.klFun`. -/
lemma klFinite_eq_sum_klFun {α : Type*} [Fintype α] {p q : α → ℝ}
    (hp1 : ∑ x : α, p x = 1) (hq1 : ∑ x : α, q x = 1)
    (hac : ∀ x, q x = 0 → p x = 0) :
    klFinite p q = ∑ x : α, q x * klFun (p x / q x) := by
  have hterm : ∑ x : α, q x * klFun (p x / q x) =
      ∑ x : α, (p x * Real.log (p x / q x) + q x - p x) := by
    refine Finset.sum_congr rfl fun x _ => ?_
    by_cases hq : q x = 0
    · simp [hq, hac x hq, klFun]
    · simp only [klFun]; field_simp
  rw [hterm]
  simp only [Finset.sum_sub_distrib, Finset.sum_add_distrib, hq1, hp1, klFinite]
  ring

/-- Jensen contraction of `∑ x ∈ S, q x * klFun (p x / q x)` onto subset totals. -/
lemma sum_klFun_ge_subset {α : Type*} {S : Finset α} {p q : α → ℝ}
    (hp0 : ∀ x, 0 ≤ p x) (hq0 : ∀ x, 0 ≤ q x) (hac : ∀ x, q x = 0 → p x = 0) :
    (∑ x ∈ S, p x) * Real.log ((∑ x ∈ S, p x) / (∑ x ∈ S, q x)) +
        (∑ x ∈ S, q x) - (∑ x ∈ S, p x) ≤
      ∑ x ∈ S, q x * klFun (p x / q x) := by
  let P := ∑ x ∈ S, p x
  let Q := ∑ x ∈ S, q x
  by_cases hQ : Q = 0
  · have hqS : ∀ x ∈ S, q x = 0 := (Finset.sum_eq_zero_iff_of_nonneg fun x _ => hq0 x).mp hQ
    have hpS : ∀ x ∈ S, p x = 0 := fun x hx => hac x (hqS x hx)
    have hP : P = 0 := Finset.sum_eq_zero hpS
    have hrhs : ∑ x ∈ S, q x * klFun (p x / q x) = 0 :=
      Finset.sum_eq_zero fun x hx => by simp [hqS x hx]
    simp [P, Q, hP, hQ, hrhs]
  · have hQpos : 0 < Q := lt_of_le_of_ne (Finset.sum_nonneg fun x _ => hq0 x) (Ne.symm hQ)
    have hj := convexOn_klFun.map_sum_le (t := S)
      (w := fun x => q x / Q) (p := fun x => p x / q x)
      (fun x _ => div_nonneg (hq0 x) (le_of_lt hQpos))
      (by rw [← Finset.sum_div]; exact div_self hQ)
      (fun x _ => Set.mem_Ici.mpr (div_nonneg (hp0 x) (hq0 x)))
    have havg : ∑ x ∈ S, (q x / Q) • (p x / q x) = P / Q := by
      simp only [smul_eq_mul, P]
      rw [Finset.sum_div]
      refine Finset.sum_congr rfl fun x _ => ?_
      by_cases hqx : q x = 0
      · simp [hqx, hac x hqx]
      · field_simp
    rw [havg] at hj
    have hmul := mul_le_mul_of_nonneg_left hj (le_of_lt hQpos)
    have hLHS : Q * klFun (P / Q) = P * Real.log (P / Q) + Q - P := by
      simp only [klFun]; field_simp
    have hRHS : Q * ∑ x ∈ S, (q x / Q) • klFun (p x / q x) =
        ∑ x ∈ S, q x * klFun (p x / q x) := by
      simp only [smul_eq_mul, Finset.mul_sum]
      refine Finset.sum_congr rfl fun x _ => by field_simp
    rw [hLHS, hRHS] at hmul
    exact hmul

/-- **Pinsker's Inequality** for finite discrete probability distributions:
`2 * TV(p, q)^2 ≤ KL(p || q)`. -/
theorem finite_pinsker {α : Type*} [Fintype α] {p q : α → ℝ}
    (hp0 : ∀ x, 0 ≤ p x) (hq0 : ∀ x, 0 ≤ q x)
    (hp1 : ∑ x : α, p x = 1) (hq1 : ∑ x : α, q x = 1)
    (hac : ∀ x, q x = 0 → p x = 0) :
    2 * tvDist p q ^ 2 ≤ klFinite p q := by
  classical
  let A : Finset α := Finset.univ.filter fun x => q x ≤ p x
  let PA : ℝ := ∑ x ∈ A, p x
  let QA : ℝ := ∑ x ∈ A, q x
  have htv : tvDist p q = PA - QA := tvDist_eq_scheffe hp1 hq1
  have hPA0 : 0 ≤ PA := Finset.sum_nonneg fun x _ => hp0 x
  have hQA0 : 0 ≤ QA := Finset.sum_nonneg fun x _ => hq0 x
  have hPA1 : PA ≤ 1 := by
    have := Finset.sum_le_univ_sum_of_nonneg hp0 (s := A); linarith
  have hQA1 : QA ≤ 1 := by
    have := Finset.sum_le_univ_sum_of_nonneg hq0 (s := A); linarith
  have hQleP : QA ≤ PA := Finset.sum_le_sum fun x hx => by
    simp only [A, Finset.mem_filter, Finset.mem_univ, true_and] at hx; exact hx
  have hcomp_p : ∑ x ∈ Aᶜ, p x = 1 - PA := by
    have := Finset.sum_add_sum_compl A p; linarith
  have hcomp_q : ∑ x ∈ Aᶜ, q x = 1 - QA := by
    have := Finset.sum_add_sum_compl A q; linarith
  have hkl_ge : PA * Real.log (PA / QA) + (1 - PA) * Real.log ((1 - PA) / (1 - QA)) ≤
      klFinite p q := by
    rw [klFinite_eq_sum_klFun hp1 hq1 hac,
      ← Finset.sum_add_sum_compl A (fun x => q x * klFun (p x / q x))]
    have hA := sum_klFun_ge_subset (S := A) hp0 hq0 hac
    have hAc := sum_klFun_ge_subset (S := Aᶜ) hp0 hq0 hac
    rw [hcomp_p, hcomp_q] at hAc
    linarith
  rw [htv]
  refine le_trans ?_ hkl_ge
  by_cases hQA : QA = 0
  · have hqA : ∀ x ∈ A, q x = 0 := (Finset.sum_eq_zero_iff_of_nonneg fun x _ => hq0 x).mp hQA
    have hPA : PA = 0 := Finset.sum_eq_zero fun x hx => hac x (hqA x hx)
    simp [hPA, hQA]
  · have hQApos : 0 < QA := lt_of_le_of_ne hQA0 (Ne.symm hQA)
    by_cases hPA : PA = 1
    · rw [hPA]; simpa using binary_pinsker_one hQApos hQA1
    · exact binary_pinsker_open hQApos hQleP (lt_of_le_of_ne hPA1 hPA)

/-- Pinsker's inequality specialized to `PMF α` on a finite type. -/
theorem pmf_pinsker {α : Type*} [Fintype α] (p q : PMF α)
    (hac : ∀ x, q x = 0 → p x = 0) :
    2 * tvDist (fun x => (p x).toReal) (fun x => (q x).toReal) ^ 2 ≤
      klFinite (fun x => (p x).toReal) (fun x => (q x).toReal) := by
  refine finite_pinsker (fun _ => ENNReal.toReal_nonneg) (fun _ => ENNReal.toReal_nonneg) ?_ ?_ ?_
  · rw [← ENNReal.toReal_sum (fun x _ => p.apply_ne_top x)]
    simpa [tsum_fintype] using congrArg ENNReal.toReal p.tsum_coe
  · rw [← ENNReal.toReal_sum (fun x _ => q.apply_ne_top x)]
    simpa [tsum_fintype] using congrArg ENNReal.toReal q.tsum_coe
  · intro x hx
    have hq0 : q x = 0 := (ENNReal.toReal_eq_zero_iff (q x)).mp hx |>.resolve_right (q.apply_ne_top x)
    simp [hac x hq0]

end StochologyMathlib.Stochastic
