import Stochology.Basic
import Stochology.RatAlgebra

namespace Stochology.AlgebraFilter2

/-! # Filter II Rational Algebra — Part C (Appendix A.2 #26)
Motter-Lai cascade model over finite graphs: step monotonicity, finite
termination in `<= |V|` steps, and local degree threshold equivalence. -/

def countFailed {n : Nat} (F : Fin n → Bool) : Nat :=
  (List.finRange n).countP F

theorem countFailed_le_card {n : Nat} (F : Fin n → Bool) : countFailed F ≤ n := by
  unfold countFailed
  simpa [List.length_finRange] using List.countP_le_length (p := F) (l := List.finRange n)

private theorem countP_le_of_imp {α : Type} (xs : List α) (p q : α → Bool)
    (h : ∀ x ∈ xs, p x = true → q x = true) : xs.countP p ≤ xs.countP q := by
  induction xs with
  | nil => simp
  | cons x xs ih =>
    simp only [List.countP_cons]
    have htail := ih (fun y hy => h y (by simp [hy]))
    have hhead := h x (by simp)
    cases hp : p x <;> cases hq : q x <;> simp_all <;> omega

private theorem countP_lt_of_imp_witness {α : Type} (xs : List α) (p q : α → Bool)
    (h : ∀ x ∈ xs, p x = true → q x = true)
    (hw : ∃ w ∈ xs, p w = false ∧ q w = true) : xs.countP p < xs.countP q := by
  induction xs with
  | nil => rcases hw with ⟨_, hmem, _⟩; simp at hmem
  | cons x xs ih =>
    rcases hw with ⟨w, hmem, hpw, hqw⟩
    simp only [List.mem_cons] at hmem
    simp only [List.countP_cons]
    rcases hmem with rfl | hmem_tail
    · have htail := countP_le_of_imp xs p q (fun y hy => h y (by simp [hy]))
      simp [hpw, hqw]; omega
    · have hhead := h x (by simp)
      have hlt := ih (fun y hy => h y (by simp [hy])) ⟨w, hmem_tail, hpw, hqw⟩
      cases hp : p x <;> cases hq : q x <;> simp_all <;> omega

def cascadeStep {n : Nat} (load : (Fin n → Bool) → Fin n → Rat) (cap : Fin n → Rat)
    (F : Fin n → Bool) : Fin n → Bool :=
  fun j => F j || decide (cap j < load F j)

def cascadeAt {n : Nat} (load : (Fin n → Bool) → Fin n → Rat) (cap : Fin n → Rat)
    (F0 : Fin n → Bool) : Nat → (Fin n → Bool)
  | 0 => F0
  | t + 1 => cascadeStep load cap (cascadeAt load cap F0 t)

theorem cascadeStep_mono {n : Nat} (load : (Fin n → Bool) → Fin n → Rat) (cap : Fin n → Rat)
    (F : Fin n → Bool) {j : Fin n} (hj : F j = true) :
    cascadeStep load cap F j = true := by
  simp [cascadeStep, hj]

theorem cascadeAt_step_mono {n : Nat} (load : (Fin n → Bool) → Fin n → Rat) (cap : Fin n → Rat)
    (F0 : Fin n → Bool) (t : Nat) {j : Fin n} (hj : cascadeAt load cap F0 t j = true) :
    cascadeAt load cap F0 (t + 1) j = true :=
  cascadeStep_mono load cap (cascadeAt load cap F0 t) hj

theorem cascadeAt_mono {n : Nat} (load : (Fin n → Bool) → Fin n → Rat) (cap : Fin n → Rat)
    (F0 : Fin n → Bool) {t1 t2 : Nat} (hle : t1 ≤ t2) {j : Fin n}
    (hj : cascadeAt load cap F0 t1 j = true) :
    cascadeAt load cap F0 t2 j = true := by
  obtain ⟨k, rfl⟩ := Nat.exists_eq_add_of_le hle
  induction k with
  | zero => simpa using hj
  | succ k ih => exact cascadeAt_step_mono load cap F0 (t1 + k) (ih (by omega))

theorem cascadeAt_countFailed_mono {n : Nat} (load : (Fin n → Bool) → Fin n → Rat)
    (cap : Fin n → Rat) (F0 : Fin n → Bool) {t1 t2 : Nat} (hle : t1 ≤ t2) :
    countFailed (cascadeAt load cap F0 t1) ≤ countFailed (cascadeAt load cap F0 t2) :=
  countP_le_of_imp (List.finRange n) _ _ fun _ _ hj => cascadeAt_mono load cap F0 hle hj

theorem cascadeStep_strict_countFailed {n : Nat} (load : (Fin n → Bool) → Fin n → Rat)
    (cap : Fin n → Rat) (F : Fin n → Bool) (hne : cascadeStep load cap F ≠ F) :
    countFailed F < countFailed (cascadeStep load cap F) := by
  have hw : ∃ j : Fin n, F j = false ∧ cascadeStep load cap F j = true := by
    exact Classical.byContradiction fun hnone => by
      apply hne; funext j
      cases hF : F j
      · cases hS : cascadeStep load cap F j
        · rfl
        · exfalso; exact hnone ⟨j, hF, hS⟩
      · exact cascadeStep_mono load cap F hF
  rcases hw with ⟨w, hFw, hSw⟩
  exact countP_lt_of_imp_witness (List.finRange n) F (cascadeStep load cap F)
    (fun j _ hj => cascadeStep_mono load cap F hj) ⟨w, List.mem_finRange w, hFw, hSw⟩

theorem cascadeAt_fixed_from {n : Nat} (load : (Fin n → Bool) → Fin n → Rat)
    (cap : Fin n → Rat) (F0 : Fin n → Bool) (t : Nat)
    (hfix : cascadeAt load cap F0 (t + 1) = cascadeAt load cap F0 t) (k : Nat) :
    cascadeAt load cap F0 (t + k) = cascadeAt load cap F0 t := by
  induction k with
  | zero => rfl
  | succ k ih =>
    change cascadeStep load cap (cascadeAt load cap F0 (t + k)) = cascadeAt load cap F0 t
    rw [ih]; exact hfix

private theorem cascade_strict_prefix_lb {n : Nat} (load : (Fin n → Bool) → Fin n → Rat)
    (cap : Fin n → Rat) (F0 : Fin n → Bool) (m : Nat)
    (hne : ∀ t < m, cascadeAt load cap F0 (t + 1) ≠ cascadeAt load cap F0 t) :
    m ≤ countFailed (cascadeAt load cap F0 m) := by
  induction m with
  | zero => exact Nat.zero_le _
  | succ m ih =>
    have hm := ih (fun t ht => hne t (by omega))
    have hlt := cascadeStep_strict_countFailed load cap (cascadeAt load cap F0 m) (hne m (by omega))
    change countFailed (cascadeAt load cap F0 m) < countFailed (cascadeAt load cap F0 (m + 1)) at hlt
    omega

theorem cascadeAt_stabilizes_at_card {n : Nat} (load : (Fin n → Bool) → Fin n → Rat)
    (cap : Fin n → Rat) (F0 : Fin n → Bool) :
    cascadeAt load cap F0 (n + 1) = cascadeAt load cap F0 n := by
  exact Classical.byContradiction fun hne => by
    have hpref : ∀ t < n + 1, cascadeAt load cap F0 (t + 1) ≠ cascadeAt load cap F0 t := by
      intro t ht heq
      obtain ⟨k, hk⟩ := Nat.exists_eq_add_of_le (by omega : t ≤ n)
      have hs1 := cascadeAt_fixed_from load cap F0 t heq (k + 1)
      have hs2 := cascadeAt_fixed_from load cap F0 t heq k
      rw [(by omega : t + (k + 1) = n + 1)] at hs1
      rw [(by omega : t + k = n)] at hs2
      exact hne (hs1.trans hs2.symm)
    have hlb := cascade_strict_prefix_lb load cap F0 (n + 1) hpref
    have hub := countFailed_le_card (cascadeAt load cap F0 (n + 1))
    omega

theorem cascade_terminates_le_card {n : Nat} (load : (Fin n → Bool) → Fin n → Rat)
    (cap : Fin n → Rat) (F0 : Fin n → Bool) :
    ∃ t ≤ n, ∀ k ≥ t, cascadeAt load cap F0 k = cascadeAt load cap F0 t := by
  refine ⟨n, Nat.le_refl n, fun k hk => ?_⟩
  obtain ⟨m, rfl⟩ := Nat.exists_eq_add_of_le hk
  exact cascadeAt_fixed_from load cap F0 n (cascadeAt_stabilizes_at_card load cap F0) m

def capFromTol (tol L0 : Rat) : Rat := (1 + tol) * L0
def tolFromLoad (ρ : Rat) : Rat := (1 - ρ) / ρ
def rhoCrit (z : Rat) : Rat := z / (z + 1)

private theorem rat_mul_div_cancel_c (a b : Rat) (hb : b ≠ 0) : b * (a / b) = a := by
  rw [Rat.mul_comm, Rat.div_mul_cancel hb]

private theorem rat_pos_of_mul_pos {d x : Rat} (hd : 0 < d) (h : 0 < d * x) : 0 < x := by
  have hm := Rat.mul_pos (rat_div_pos (by grind : (0 : Rat) < 1) hd) h
  have hc : (1 / d) * (d * x) = x := by
    have ha : (1 / d) * (d * x) = (d * (1 / d)) * x := by grind
    rw [ha, rat_mul_div_cancel_c 1 d (by grind)]; grind
  rwa [hc] at hm

theorem tolFromLoad_nonneg {ρ : Rat} (hpos : 0 < ρ) (hle : ρ ≤ 1) : 0 ≤ tolFromLoad ρ :=
  rat_div_nonneg (by grind) (by grind)

theorem capFromTol_eq_div {ρ L0 : Rat} (hρ : 0 < ρ) :
    capFromTol (tolFromLoad ρ) L0 = L0 / ρ := by
  unfold capFromTol tolFromLoad
  have hm : ρ * (1 + (1 - ρ) / ρ) = 1 := by
    have hadd : ρ * (1 + (1 - ρ) / ρ) = ρ + ρ * ((1 - ρ) / ρ) := by grind
    rw [hadd, rat_mul_div_cancel_c (1 - ρ) ρ (by grind)]; grind
  have h1 : ρ * ((1 + (1 - ρ) / ρ) * L0) = L0 := by
    calc ρ * ((1 + (1 - ρ) / ρ) * L0) = (ρ * (1 + (1 - ρ) / ρ)) * L0 := by grind
      _ = L0 := by rw [hm]; grind
  have h2 : ρ * (L0 / ρ) = L0 := rat_mul_div_cancel_c L0 ρ (by grind)
  have hz : ρ * ((1 + (1 - ρ) / ρ) * L0 - L0 / ρ) = 0 := by
    have hsub : ρ * ((1 + (1 - ρ) / ρ) * L0 - L0 / ρ) =
        ρ * ((1 + (1 - ρ) / ρ) * L0) - ρ * (L0 / ρ) := by grind
    rw [hsub, h1, h2]; grind
  rcases Rat.mul_eq_zero.mp hz with h0 | h0
  · exfalso; grind
  · grind

theorem local_degree_threshold_iff {z ρ : Rat} (hz : 0 < z) (hρ : 0 < ρ) :
    rhoCrit z < ρ ↔ tolFromLoad ρ < 1 / z := by
  unfold rhoCrit tolFromLoad
  have h1 : (z + 1) * (ρ - z / (z + 1)) = ρ * (z + 1) - z := by
    have hsub : (z + 1) * (ρ - z / (z + 1)) = (z + 1) * ρ - (z + 1) * (z / (z + 1)) := by grind
    rw [hsub, rat_mul_div_cancel_c z (z + 1) (by grind)]; grind
  have h2 : (z * ρ) * (1 / z - (1 - ρ) / ρ) = ρ * (z + 1) - z := by
    have hsub : (z * ρ) * (1 / z - (1 - ρ) / ρ) =
        ρ * (z * (1 / z)) - z * (ρ * ((1 - ρ) / ρ)) := by grind
    rw [hsub, rat_mul_div_cancel_c 1 z (by grind), rat_mul_div_cancel_c (1 - ρ) ρ (by grind)]
    grind
  constructor <;> intro h
  · have hp1 : 0 < ρ * (z + 1) - z := by rw [← h1]; exact Rat.mul_pos (by grind) (by grind)
    have hp2 : 0 < (z * ρ) * (1 / z - (1 - ρ) / ρ) := by rw [h2]; exact hp1
    have hp3 := rat_pos_of_mul_pos (Rat.mul_pos hz hρ) hp2
    grind
  · have hp1 : 0 < ρ * (z + 1) - z := by rw [← h2]; exact Rat.mul_pos (Rat.mul_pos hz hρ) (by grind)
    have hp2 : 0 < (z + 1) * (ρ - z / (z + 1)) := by rw [h1]; exact hp1
    have hp3 := rat_pos_of_mul_pos (by grind : 0 < z + 1) hp2
    grind

theorem local_overload_iff {L0 z ρ : Rat} (hL : 0 < L0) (hz : 0 < z) (hρ : 0 < ρ) :
    L0 / ρ < L0 + L0 / z ↔ rhoCrit z < ρ := by
  have hdiff : (z * ρ) * ((L0 + L0 / z) - L0 / ρ) = L0 * (ρ * (z + 1) - z) := by
    have hsub : (z * ρ) * ((L0 + L0 / z) - L0 / ρ) =
        (z * ρ) * L0 + ρ * (z * (L0 / z)) - z * (ρ * (L0 / ρ)) := by grind
    rw [hsub, rat_mul_div_cancel_c L0 z (by grind), rat_mul_div_cancel_c L0 ρ (by grind)]; grind
  have h1 : (z + 1) * (ρ - z / (z + 1)) = ρ * (z + 1) - z := by
    have hsub : (z + 1) * (ρ - z / (z + 1)) = (z + 1) * ρ - (z + 1) * (z / (z + 1)) := by grind
    rw [hsub, rat_mul_div_cancel_c z (z + 1) (by grind)]; grind
  unfold rhoCrit
  constructor <;> intro h
  · have hp : 0 < L0 * (ρ * (z + 1) - z) := by rw [← hdiff]; exact Rat.mul_pos (Rat.mul_pos hz hρ) (by grind)
    have hp_num := rat_pos_of_mul_pos hL hp
    have hp3 := rat_pos_of_mul_pos (by grind : 0 < z + 1) (by rw [h1]; exact hp_num)
    grind
  · have hp_num : 0 < ρ * (z + 1) - z := by rw [← h1]; exact Rat.mul_pos (by grind) (by grind)
    have hp : 0 < (z * ρ) * ((L0 + L0 / z) - L0 / ρ) := by rw [hdiff]; exact Rat.mul_pos hL hp_num
    have hp3 := rat_pos_of_mul_pos (Rat.mul_pos hz hρ) hp
    grind

end Stochology.AlgebraFilter2
