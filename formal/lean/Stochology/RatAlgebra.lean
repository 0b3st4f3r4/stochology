namespace Stochology

theorem rat_sq_nonneg (x : Rat) : 0 ≤ x * x := by
  rcases @Rat.le_total 0 x with h | h
  · exact Rat.mul_nonneg h h
  · have hsq : x * x = (-x) * (-x) := by grind
    rw [hsq]; exact Rat.mul_nonneg (by grind) (by grind)

theorem rat_pow2_nonneg (x : Rat) : 0 ≤ x ^ 2 := by
  have h : x ^ 2 = x * x := by grind
  rw [h]; exact rat_sq_nonneg x

theorem rat_le_of_sub_nonneg {a b : Rat} (h : 0 ≤ b - a) : a ≤ b :=
  (Rat.le_iff_sub_nonneg a b).mpr h

theorem rat_nonneg_of_mul_pos {c x : Rat} (hc : 0 < c) (h : 0 ≤ c * x) : 0 ≤ x := by
  have hmul : 0 ≤ c⁻¹ * (c * x) := Rat.mul_nonneg (by have := Rat.inv_pos.mpr hc; grind) h
  have hcancel : c⁻¹ * (c * x) = x := by have := Rat.inv_mul_cancel c (by grind); grind
  rwa [hcancel] at hmul

theorem rat_div_nonneg {a b : Rat} (ha : 0 ≤ a) (hb : 0 ≤ b) : 0 ≤ a / b := by
  rw [Rat.div_def]; by_cases hbz : b = 0
  · subst hbz; rw [Rat.inv_zero]; grind
  · have := Rat.inv_pos.mpr (by grind : 0 < b); exact Rat.mul_nonneg ha (by grind)

theorem rat_div_pos {a b : Rat} (ha : 0 < a) (hb : 0 < b) : 0 < a / b := by
  rw [Rat.div_def]; exact Rat.mul_pos ha (Rat.inv_pos.mpr hb)

def rSum : List Rat → Rat | [] => 0 | x :: xs => x + rSum xs
def rSqSum : List Rat → Rat | [] => 0 | x :: xs => x * x + rSqSum xs
def rDot : List Rat → List Rat → Rat | a :: as, b :: bs => a * b + rDot as bs | _, _ => 0

theorem rSum_nonneg {xs : List Rat} (h : ∀ x ∈ xs, 0 ≤ x) : 0 ≤ rSum xs := by
  induction xs with
  | nil => exact Rat.le_refl
  | cons x xs ih => exact Rat.add_nonneg (h x (by simp)) (ih fun y hy => h y (by simp [hy]))

theorem rSqSum_nonneg (xs : List Rat) : 0 ≤ rSqSum xs := by
  induction xs with | nil => exact Rat.le_refl | cons x xs ih => exact Rat.add_nonneg (rat_sq_nonneg x) ih

theorem rSum_map_add {α : Type} (xs : List α) (f g : α → Rat) :
    rSum (xs.map fun x => f x + g x) = rSum (xs.map f) + rSum (xs.map g) := by
  induction xs with | nil => simp [rSum]; grind | cons x xs ih => simp only [List.map_cons, rSum]; rw [ih]; grind

theorem rSum_map_smul {α : Type} (c : Rat) (xs : List α) (f : α → Rat) :
    rSum (xs.map fun x => c * f x) = c * rSum (xs.map f) := by
  induction xs with | nil => simp [rSum] | cons x xs ih => simp only [List.map_cons, rSum]; rw [ih]; grind

private theorem rat_eq_zero_of_sq_le_zero {x : Rat} (h : x ^ 2 ≤ 0) : x = 0 := by
  by_cases hx : x = 0
  · exact hx
  · rcases @Rat.le_total 0 x with _ | _
    · have : 0 < x * x := Rat.mul_pos (by grind) (by grind); grind
    · have : 0 < (-x) * (-x) := Rat.mul_pos (by grind) (by grind); grind

theorem rDot_sq_le (xs ys : List Rat) : (rDot xs ys) ^ 2 ≤ rSqSum xs * rSqSum ys := by
  induction xs generalizing ys with
  | nil => simp only [rDot, rSqSum]; grind [rat_pow2_nonneg]
  | cons x xs ih =>
    cases ys with | nil => simp only [rDot, rSqSum]; grind [rat_pow2_nonneg] | cons y ys =>
      have hih := ih ys; have hA := rSqSum_nonneg xs; have hB := rSqSum_nonneg ys
      apply rat_le_of_sub_nonneg; simp only [rDot, rSqSum]
      by_cases hAz : rSqSum xs = 0
      · have hD : rDot xs ys = 0 := rat_eq_zero_of_sq_le_zero (by rw [hAz] at hih; grind)
        have hd : (x * x + rSqSum xs) * (y * y + rSqSum ys) - (x * y + rDot xs ys) ^ 2 =
            (x * x) * rSqSum ys := by rw [hAz, hD]; grind
        rw [hd]; exact Rat.mul_nonneg (rat_sq_nonneg x) hB
      · have hid : rSqSum xs * ((x * x + rSqSum xs) * (y * y + rSqSum ys) - (x * y + rDot xs ys) ^ 2) =
            (x * x + rSqSum xs) * (rSqSum xs * rSqSum ys - rDot xs ys ^ 2) +
            (x * rDot xs ys - rSqSum xs * y) ^ 2 := by grind
        refine rat_nonneg_of_mul_pos (by grind : 0 < rSqSum xs) ?_
        rw [hid]; exact Rat.add_nonneg (Rat.mul_nonneg (Rat.add_nonneg (rat_sq_nonneg x) hA) (by grind)) (rat_pow2_nonneg _)

theorem cauchy_schwarz_pairs (ps : List (Rat × Rat)) :
    (rSum (ps.map fun p => p.1 * p.2)) ^ 2 ≤ rSqSum (ps.map Prod.fst) * rSqSum (ps.map Prod.snd) := by
  have h : rDot (ps.map Prod.fst) (ps.map Prod.snd) = rSum (ps.map fun p => p.1 * p.2) := by
    induction ps with | nil => rfl | cons p ps ih => simp only [List.map_cons, rDot, rSum, ih]
  rw [← h]; exact rDot_sq_le _ _

private theorem natCast_succ_rat (n : Nat) : ((n + 1 : Nat) : Rat) = (n : Rat) + 1 := by grind

theorem rSqSum_sub_const (xs : List Rat) (μ : Rat) :
    rSqSum (xs.map (· - μ)) = rSqSum xs - 2 * μ * rSum xs + (xs.length : Rat) * μ ^ 2 := by
  induction xs with
  | nil => simp [rSqSum, rSum]; grind
  | cons x xs ih => simp only [List.map_cons, rSqSum, rSum, List.length_cons, natCast_succ_rat, ih]; grind

private theorem rSum_pair_sq_diff_aux (x : Rat) (xs : List Rat) :
    rSum (xs.map fun y => (x - y) ^ 2) = (xs.length : Rat) * (x * x) - 2 * x * rSum xs + rSqSum xs := by
  induction xs with
  | nil => simp [rSum, rSqSum]; grind
  | cons y ys ih => simp only [List.map_cons, rSum, rSqSum, List.length_cons, natCast_succ_rat, ih]; grind

theorem rVar_pair_identity (xs : List Rat) :
    rSum (xs.map fun x => rSum (xs.map fun y => (x - y) ^ 2)) =
      2 * ((xs.length : Rat) * rSqSum xs - (rSum xs) ^ 2) := by
  induction xs with
  | nil => simp [rSum, rSqSum]; grind
  | cons x xs ih =>
    have h_sym : rSum (xs.map fun y => (y - x) ^ 2) = rSum (xs.map fun y => (x - y) ^ 2) := by
      congr 1; exact List.map_congr_left fun y _ => by grind
    simp only [List.map_cons, rSum]; rw [rSum_map_add, h_sym, ih, rSum_pair_sq_diff_aux]
    simp only [List.length_cons, natCast_succ_rat, rSqSum]; grind

theorem rSum_sq_le_len_mul_rSqSum (xs : List Rat) : (rSum xs) ^ 2 ≤ (xs.length : Rat) * rSqSum xs := by
  have hnn : 0 ≤ rSum (xs.map fun x => rSum (xs.map fun y => (x - y) ^ 2)) :=
    rSum_nonneg fun _ hs => by
      rcases List.mem_map.mp hs with ⟨_, _, rfl⟩
      exact rSum_nonneg fun _ hy => by rcases List.mem_map.mp hy with ⟨_, _, rfl⟩; exact rat_pow2_nonneg _
  rw [rVar_pair_identity] at hnn; exact rat_le_of_sub_nonneg (by grind)

theorem rat_am_gm_sq (a b : Rat) : 4 * (a * b) ≤ (a + b) ^ 2 := by
  have diff_identity : (a + b) ^ 2 - 4 * (a * b) = (a - b) ^ 2 := by grind
  exact rat_le_of_sub_nonneg (by rw [diff_identity]; exact rat_pow2_nonneg (a - b))

end Stochology
