module

public import Mathlib.MeasureTheory.Integral.Bochner.Basic
public import Mathlib.Data.Finset.Max

/-!
# e-BH False Discovery Rate Control

Formalizes the `e-BH` multiple-testing procedure (Wang & Ramdas 2022) over `K` hypotheses:
- deterministic sample-path FDP bound `FDP(S) ≤ (α / K) * ∑ j ∈ H₀, e_j`,
- measurability of the data-dependent rejection count and proportion,
- expected `FDR ≤ α` under arbitrary dependence when `𝔼[E_j] ≤ 1` for `j ∈ H₀`.
-/

@[expose] public section

namespace StochologyMathlib.Stochastic

open MeasureTheory Finset

/-- Candidate rejection counts `k ∈ {0, ..., K}` satisfying `|{j : k * e_j ≥ K / α}| ≥ k`. -/
noncomputable def ebhCandidates {K : ℕ} (α : ℝ) (e : Fin K → ℝ) : Finset ℕ :=
  (Finset.range (K + 1)).filter fun k =>
    k ≤ (Finset.univ.filter fun j : Fin K => (K : ℝ) / α ≤ (k : ℝ) * e j).card

lemma zero_mem_ebhCandidates {K : ℕ} (α : ℝ) (e : Fin K → ℝ) : 0 ∈ ebhCandidates α e := by
  simp [ebhCandidates]

/-- Largest self-consistent rejection count `k*` in the e-BH procedure. -/
noncomputable def ebhCard {K : ℕ} (α : ℝ) (e : Fin K → ℝ) : ℕ :=
  (ebhCandidates α e).max' ⟨0, zero_mem_ebhCandidates α e⟩

/-- Rejection set `S` selected by e-BH at threshold `K / (α * k*)`. -/
noncomputable def ebhReject {K : ℕ} (α : ℝ) (e : Fin K → ℝ) : Finset (Fin K) :=
  Finset.univ.filter fun j : Fin K => (K : ℝ) / α ≤ (ebhCard α e : ℝ) * e j

lemma ebhCard_le {K : ℕ} (α : ℝ) (e : Fin K → ℝ) : ebhCard α e ≤ K := by
  have hmem : ebhCard α e ∈ ebhCandidates α e := Finset.max'_mem _ _
  simp only [ebhCandidates, Finset.mem_filter, Finset.mem_range] at hmem
  exact Nat.lt_succ_iff.mp hmem.1

lemma ebhReject_card_eq {K : ℕ} {α : ℝ} {e : Fin K → ℝ} (he : ∀ j, 0 ≤ e j) :
    (ebhReject α e).card = ebhCard α e := by
  have hmem : ebhCard α e ∈ ebhCandidates α e := Finset.max'_mem _ _
  simp only [ebhCandidates, Finset.mem_filter, Finset.mem_range] at hmem
  refine le_antisymm ?_ hmem.2
  by_contra hlt
  have hsucc_le : ebhCard α e + 1 ≤ (ebhReject α e).card := Nat.lt_iff_add_one_le.mp (not_le.mp hlt)
  have hcard_le_K : (ebhReject α e).card ≤ K := by simpa using Finset.card_le_univ (ebhReject α e)
  have hsub : ebhReject α e ⊆
      Finset.univ.filter fun j : Fin K => (K : ℝ) / α ≤ ((ebhCard α e + 1 : ℕ) : ℝ) * e j := by
    intro j hj
    simp only [ebhReject, Finset.mem_filter, Finset.mem_univ, true_and] at hj ⊢
    exact le_trans hj (mul_le_mul_of_nonneg_right (Nat.cast_le.mpr (Nat.le_succ _)) (he j))
  have hcand : ebhCard α e + 1 ∈ ebhCandidates α e := by
    simp only [ebhCandidates, Finset.mem_filter, Finset.mem_range]
    exact ⟨Nat.lt_succ_of_le (le_trans hsucc_le hcard_le_K),
      le_trans hsucc_le (Finset.card_le_card hsub)⟩
  have hmax : ebhCard α e + 1 ≤ ebhCard α e := Finset.le_max' _ _ hcand
  omega

/-- False discovery proportion `|S ∩ H₀| / max(1, |S|)`. -/
noncomputable def fdp {K : ℕ} (S H0 : Finset (Fin K)) : ℝ :=
  if S.card = 0 then 0 else ((S ∩ H0).card : ℝ) / (S.card : ℝ)

lemma fdp_nonneg {K : ℕ} (S H0 : Finset (Fin K)) : 0 ≤ fdp S H0 := by
  unfold fdp; split_ifs <;> positivity

lemma fdp_le_one {K : ℕ} (S H0 : Finset (Fin K)) : fdp S H0 ≤ 1 := by
  unfold fdp
  split_ifs with h0
  · exact zero_le_one
  · rw [div_le_one (Nat.cast_pos.mpr (Nat.pos_of_ne_zero h0))]
    exact Nat.cast_le.mpr (Finset.card_le_card Finset.inter_subset_left)

/-- Deterministic sample-path FDP bound for e-BH: `FDP(S) ≤ (α / K) * ∑ j ∈ H₀, e_j`. -/
theorem ebh_fdp_le {K : ℕ} {α : ℝ} (hK : 0 < K) (hα : 0 < α)
    {e : Fin K → ℝ} (he : ∀ j, 0 ≤ e j) (H0 : Finset (Fin K)) :
    fdp (ebhReject α e) H0 ≤ (α / (K : ℝ)) * ∑ j ∈ H0, e j := by
  unfold fdp
  split_ifs with h0
  · exact mul_nonneg (by positivity) (Finset.sum_nonneg fun j _ => he j)
  · have hrpos : (0 : ℝ) < (ebhReject α e).card := Nat.cast_pos.mpr (Nat.pos_of_ne_zero h0)
    have hcard : (ebhReject α e).card = ebhCard α e := ebhReject_card_eq he
    have hterm : ∀ j ∈ ebhReject α e ∩ H0,
        (1 : ℝ) / ((ebhReject α e).card : ℝ) ≤ (α / (K : ℝ)) * e j := by
      intro j hj
      have hjR := (Finset.mem_inter.mp hj).1
      simp only [ebhReject, Finset.mem_filter, Finset.mem_univ, true_and] at hjR
      rw [← hcard] at hjR
      by_cases hej : e j = 0
      · simp [hej] at hjR
        have : (0 : ℝ) < (K : ℝ) / α := by positivity
        linarith
      · have hej_pos : 0 < e j := lt_of_le_of_ne (he j) (Ne.symm hej)
        rw [one_div, inv_le_comm₀ hrpos (by positivity)]
        calc (α / (K : ℝ) * e j)⁻¹ = ((K : ℝ) / α) / e j := by field_simp
          _ ≤ (ebhReject α e).card := (div_le_iff₀ hej_pos).mpr (by simpa [mul_comm] using hjR)
    calc (((ebhReject α e ∩ H0).card : ℝ) / ((ebhReject α e).card : ℝ))
        = ∑ _j ∈ ebhReject α e ∩ H0, (1 : ℝ) / ((ebhReject α e).card : ℝ) := by
          simp [Finset.sum_const, nsmul_eq_mul, div_eq_mul_inv]
      _ ≤ ∑ j ∈ ebhReject α e ∩ H0, (α / (K : ℝ)) * e j := Finset.sum_le_sum hterm
      _ ≤ ∑ j ∈ H0, (α / (K : ℝ)) * e j :=
          Finset.sum_le_sum_of_subset_of_nonneg Finset.inter_subset_right
            fun j _ _ => mul_nonneg (by positivity) (he j)
      _ = (α / (K : ℝ)) * ∑ j ∈ H0, e j := by rw [← Finset.mul_sum]

lemma measurable_ebhCard {K : ℕ} {Ω : Type*} [MeasurableSpace Ω] (α : ℝ)
    (E : Fin K → Ω → ℝ) (hE : ∀ j, Measurable (E j)) :
    Measurable (fun ω => ebhCard α (fun j => E j ω)) := by
  let cnt (k : ℕ) (ω : Ω) : ℕ :=
    (Finset.univ.filter fun j : Fin K => (K : ℝ) / α ≤ (k : ℝ) * E j ω).card
  have hcnt : ∀ k, Measurable (cnt k) := fun k => by
    have heq : cnt k = fun ω => ∑ j : Fin K, if (K : ℝ) / α ≤ (k : ℝ) * E j ω then 1 else 0 := by
      ext ω; simp only [cnt, Finset.card_filter]
    rw [heq]
    refine Finset.measurable_sum _ fun j _ => Measurable.ite ?_ measurable_const measurable_const
    exact measurableSet_le measurable_const (measurable_const.mul (hE j))
  refine measurable_to_countable' fun m => ?_
  have hset : (fun ω => ebhCard α (fun j => E j ω)) ⁻¹' {m} =
      ({ω | m ≤ K} ∩ {ω | m ≤ cnt m ω}) ∩
        ⋂ k ∈ Finset.range (K + 1), ({ω | k ≤ cnt k ω}ᶜ ∪ {ω | k ≤ m}) := by
    ext ω
    simp only [Set.mem_preimage, Set.mem_singleton_iff, Set.mem_inter_iff, Set.mem_ofPred_eq,
      Set.mem_iInter, Set.mem_compl_iff, Set.mem_union]
    constructor
    · intro hm
      have hmem : ebhCard α (fun j => E j ω) ∈ ebhCandidates α (fun j => E j ω) :=
        Finset.max'_mem _ _
      rw [hm] at hmem
      simp only [ebhCandidates, Finset.mem_filter, Finset.mem_range] at hmem
      refine ⟨⟨Nat.lt_succ_iff.mp hmem.1, hmem.2⟩, fun k hk => ?_⟩
      by_cases hkc : k ≤ cnt k ω
      · right; rw [← hm]
        exact Finset.le_max' _ _ (by simp [ebhCandidates, cnt, hk, hkc])
      · left; exact hkc
    · rintro ⟨⟨hmK, hmc⟩, hmax⟩
      have hmem : m ∈ ebhCandidates α (fun j => E j ω) := by
        simp [ebhCandidates, cnt, Nat.lt_succ_of_le hmK, hmc]
      refine le_antisymm (Finset.max'_le _ _ _ fun k hk => ?_) (Finset.le_max' _ _ hmem)
      simp only [ebhCandidates, Finset.mem_filter, Finset.mem_range] at hk
      rcases hmax k (Finset.mem_range.mpr hk.1) with hno | hle
      · exact absurd hk.2 hno
      · exact hle
  rw [hset]
  have hmK : MeasurableSet {ω : Ω | m ≤ K} := by by_cases h : m ≤ K <;> simp [h]
  refine (hmK.inter (measurableSet_le measurable_const (hcnt m))).inter ?_
  exact Finset.measurableSet_biInter _ fun k _ =>
    (measurableSet_le measurable_const (hcnt k)).compl.union (by by_cases h : k ≤ m <;> simp [h])

/-- Expected `FDR ≤ α` for e-BH under arbitrary dependence when `𝔼[E_j] ≤ 1` on `H₀`. -/
theorem ebh_fdr_le {K : ℕ} {Ω : Type*} [MeasurableSpace Ω] {μ : Measure Ω}
    [IsProbabilityMeasure μ] {α : ℝ} (hK : 0 < K) (hα : 0 < α)
    (H0 : Finset (Fin K)) (E : Fin K → Ω → ℝ)
    (hE_nonneg : ∀ j ω, 0 ≤ E j ω) (hE_meas : ∀ j, Measurable (E j))
    (hE_int : ∀ j ∈ H0, Integrable (E j) μ) (hE_null : ∀ j ∈ H0, ∫ ω, E j ω ∂μ ≤ 1) :
    ∫ ω, fdp (ebhReject α (fun j => E j ω)) H0 ∂μ ≤ α := by
  have hsum_int : Integrable (fun ω => ∑ j ∈ H0, E j ω) μ := by
    classical
    induction H0 using Finset.induction with
    | empty => simp
    | insert a s ha ih =>
      have ha_int := hE_int a (Finset.mem_insert_self a s)
      have hs_int := ih (fun j hj => hE_int j (Finset.mem_insert_of_mem hj))
        (fun j hj => hE_null j (Finset.mem_insert_of_mem hj))
      have hsum : (fun ω => ∑ j ∈ insert a s, E j ω) = fun ω => E a ω + ∑ j ∈ s, E j ω := by
        ext ω; exact Finset.sum_insert ha
      rw [hsum]; exact ha_int.add hs_int
  let f : Ω → ℝ := fun ω => fdp (ebhReject α (fun j => E j ω)) H0
  have hf_meas : Measurable f := by
    have heq : f = fun ω => ∑ k ∈ Finset.range (K + 1),
        if ebhCard α (fun j => E j ω) = k then (if k = 0 then 0 else
          (∑ j ∈ H0, if (K : ℝ) / α ≤ (k : ℝ) * E j ω then (1 : ℝ) else 0) / (k : ℝ))
        else 0 := by
      ext ω
      have hcard := ebhReject_card_eq (α := α) (fun j => hE_nonneg j ω)
      have hle : ebhCard α (fun j => E j ω) ∈ Finset.range (K + 1) :=
        Finset.mem_range.mpr (Nat.lt_succ_of_le (ebhCard_le α _))
      rw [Finset.sum_eq_single (ebhCard α (fun j => E j ω))
        (fun k _ hne => ite_eq_right_iff.mpr (fun h => absurd h.symm hne)) (fun h => absurd hle h)]
      simp only [ite_true, f, fdp, hcard]
      split_ifs with h0
      · rfl
      · congr 1
        have hinter : ebhReject α (fun j => E j ω) ∩ H0 =
            H0.filter fun j => (K : ℝ) / α ≤ (ebhCard α (fun j => E j ω) : ℝ) * E j ω := by
          ext j; simp [ebhReject, and_comm]
        rw [hinter, Finset.card_filter, Nat.cast_sum]; simp
    rw [heq]
    refine Finset.measurable_sum _ fun k _ => Measurable.ite ?_ ?_ measurable_const
    · exact (measurable_ebhCard α E hE_meas) (measurableSet_singleton k)
    · split_ifs
      · exact measurable_const
      · refine (Finset.measurable_sum _ fun j _ =>
          Measurable.ite ?_ measurable_const measurable_const).div_const _
        exact measurableSet_le measurable_const (measurable_const.mul (hE_meas j))
  have hf_int : Integrable f μ :=
    (integrable_const (1 : ℝ)).mono' hf_meas.aestronglyMeasurable
      (ae_of_all _ fun ω => by rw [Real.norm_of_nonneg (fdp_nonneg _ _)]; exact fdp_le_one _ _)
  have hmono : ∫ ω, f ω ∂μ ≤ ∫ ω, (α / (K : ℝ)) * ∑ j ∈ H0, E j ω ∂μ :=
    integral_mono hf_int (hsum_int.const_mul _) fun ω => ebh_fdp_le hK hα (fun j => hE_nonneg j ω) H0
  have hKpos : (0 : ℝ) < K := Nat.cast_pos.mpr hK
  have hcard_le : (H0.card : ℝ) ≤ (K : ℝ) := by
    exact_mod_cast (by simpa using Finset.card_le_univ H0 : H0.card ≤ K)
  calc ∫ ω, f ω ∂μ
      ≤ (α / (K : ℝ)) * ∫ ω, ∑ j ∈ H0, E j ω ∂μ := by simpa [integral_const_mul] using hmono
    _ = (α / (K : ℝ)) * ∑ j ∈ H0, ∫ ω, E j ω ∂μ := by rw [integral_finsetSum H0 hE_int]
    _ ≤ (α / (K : ℝ)) * (H0.card : ℝ) := by
        gcongr
        calc ∑ j ∈ H0, ∫ ω, E j ω ∂μ ≤ ∑ _j ∈ H0, (1 : ℝ) := Finset.sum_le_sum hE_null
          _ = H0.card := by simp
    _ ≤ (α / (K : ℝ)) * (K : ℝ) := by gcongr
    _ = α := by field_simp

end StochologyMathlib.Stochastic
