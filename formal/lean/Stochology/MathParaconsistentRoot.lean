import Stochology.Basic

namespace Stochology

private theorem mid_pos_of_gt {x m : Nat} (h : ¬ m * m ≤ x) : 0 < m := by
  cases m with
  | zero => exact absurd (Nat.zero_le x) h
  | succ _ => exact Nat.succ_pos _

/-- Binary-search loop matching `stoch_math::integer_root` (`lib.rs:109-121`). -/
def intSqrtLoop (x low high : Nat) : Nat :=
  if h : low ≤ high then
    if hsq : (low + (high - low) / 2) * (low + (high - low) / 2) ≤ x then
      intSqrtLoop x (low + (high - low) / 2 + 1) high
    else
      intSqrtLoop x low (low + (high - low) / 2 - 1)
  else
    high
termination_by high + 1 - low
decreasing_by
  · have hm : low + (high - low) / 2 ≤ high := by omega
    omega
  · have hpos : 0 < low + (high - low) / 2 := mid_pos_of_gt hsq
    have _hm1 : low ≤ low + (high - low) / 2 := by omega
    have _hm2 : low + (high - low) / 2 ≤ high := by omega
    omega

/-- Exact floor integer square root over `Nat` (`lib.rs:96-122`). -/
def intSqrt (x : Nat) : Nat :=
  if x < 2 then x else intSqrtLoop x 1 x

/-- Exact `Int` floor square root returning `none` on negative inputs (`InvalidDomain`). -/
def integerRootInt (v : Int) : Option Int :=
  if v < 0 then none else some (Int.ofNat (intSqrt v.toNat))

private theorem nat_sq_lt_succ_sq (x : Nat) : x < (x + 1) * (x + 1) := by
  have h : (x + 1) * (x + 1) = x * x + 2 * x + 1 := by
    rw [Nat.add_mul, Nat.mul_add, Nat.mul_add]; omega
  have hxx : x ≤ x * x := by
    cases x with
    | zero => omega
    | succ k => exact Nat.le_mul_self (k + 1)
  omega

private theorem intSqrtLoop_inv (x low high : Nat)
    (hord : low ≤ high + 1)
    (hlo : low = 0 ∨ (low - 1) * (low - 1) ≤ x)
    (hhi : x < (high + 1) * (high + 1)) :
    intSqrtLoop x low high * intSqrtLoop x low high ≤ x ∧
    x < (intSqrtLoop x low high + 1) * (intSqrtLoop x low high + 1) := by
  unfold intSqrtLoop
  split
  · rename_i hle
    have hm_ge : low ≤ low + (high - low) / 2 := by omega
    have hm_le : low + (high - low) / 2 ≤ high := by omega
    split
    · rename_i hsq
      exact intSqrtLoop_inv x (low + (high - low) / 2 + 1) high (by omega)
        (Or.inr (by simpa using hsq)) hhi
    · rename_i hgt
      have hpos : 0 < low + (high - low) / 2 := mid_pos_of_gt hgt
      have hhi' : x < (low + (high - low) / 2 - 1 + 1) * (low + (high - low) / 2 - 1 + 1) := by
        have hsub : low + (high - low) / 2 - 1 + 1 = low + (high - low) / 2 := by omega
        rw [hsub]; omega
      exact intSqrtLoop_inv x low (low + (high - low) / 2 - 1) (by omega) hlo hhi'
  · rename_i hlt
    have heq : high + 1 = low := by omega
    rcases hlo with h0 | hsq
    · omega
    · rw [← heq] at hsq
      have hsub : high + 1 - 1 = high := by omega
      rw [hsub] at hsq
      exact ⟨hsq, hhi⟩
termination_by high + 1 - low
decreasing_by
  · have _hm : low + (high - low) / 2 ≤ high := by omega
    omega
  · have _hpos : 0 < low + (high - low) / 2 := mid_pos_of_gt (by assumption)
    have _hm1 : low ≤ low + (high - low) / 2 := by omega
    have _hm2 : low + (high - low) / 2 ≤ high := by omega
    omega

theorem intSqrt_spec (x : Nat) :
    intSqrt x * intSqrt x ≤ x ∧ x < (intSqrt x + 1) * (intSqrt x + 1) := by
  unfold intSqrt
  split
  · rename_i hx
    have hcases : x = 0 ∨ x = 1 := by omega
    rcases hcases with rfl | rfl <;> decide
  · exact intSqrtLoop_inv x 1 x (by omega) (Or.inr (Nat.zero_le x)) (nat_sq_lt_succ_sq x)

theorem intSqrt_unique (x r : Nat) (h1 : r * r ≤ x) (h2 : x < (r + 1) * (r + 1)) :
    r = intSqrt x := by
  obtain ⟨hs1, hs2⟩ := intSqrt_spec x
  by_cases hne : r = intSqrt x
  · exact hne
  · have hlt : r < intSqrt x ∨ intSqrt x < r := by omega
    rcases hlt with h | h
    · have hle : r + 1 ≤ intSqrt x := h
      have hmul : (r + 1) * (r + 1) ≤ intSqrt x * intSqrt x := Nat.mul_le_mul hle hle
      omega
    · have hle : intSqrt x + 1 ≤ r := h
      have hmul : (intSqrt x + 1) * (intSqrt x + 1) ≤ r * r := Nat.mul_le_mul hle hle
      omega

theorem intSqrt_monotone {x y : Nat} (h : x ≤ y) : intSqrt x ≤ intSqrt y := by
  obtain ⟨hx1, _⟩ := intSqrt_spec x
  obtain ⟨_, hy2⟩ := intSqrt_spec y
  by_cases hle : intSqrt x ≤ intSqrt y
  · exact hle
  · have hstep : intSqrt y + 1 ≤ intSqrt x := by omega
    have hmul : (intSqrt y + 1) * (intSqrt y + 1) ≤ intSqrt x * intSqrt x := Nat.mul_le_mul hstep hstep
    omega

theorem intSqrt_sq (r : Nat) : intSqrt (r * r) = r :=
  (intSqrt_unique (r * r) r (Nat.le_refl _) (by
    have h : (r + 1) * (r + 1) = r * r + 2 * r + 1 := by
      rw [Nat.add_mul, Nat.mul_add, Nat.mul_add]; omega
    omega)).symm

/-- Clamping initial `high` to `min x (2^64 - 1)` for `x < 2^127` (`i128` domain) yields the same root. -/
theorem intSqrt_clamped_eq (x : Nat) (hx127 : x < 2 ^ 127) :
    intSqrtLoop x 1 (min x (2 ^ 64 - 1)) = intSqrt x := by
  have hbound : x < (min x (2 ^ 64 - 1) + 1) * (min x (2 ^ 64 - 1) + 1) := by
    by_cases hm : x ≤ 2 ^ 64 - 1
    · rw [Nat.min_eq_left hm]; exact nat_sq_lt_succ_sq x
    · rw [Nat.min_eq_right (by omega)]
      have hpow : (2 ^ 64 - 1 + 1) * (2 ^ 64 - 1 + 1) = 2 ^ 128 := by decide
      have h128 : 2 ^ 127 < 2 ^ 128 := by decide
      omega
  have hinv := intSqrtLoop_inv x 1 (min x (2 ^ 64 - 1)) (by omega) (Or.inr (Nat.zero_le x)) hbound
  exact intSqrt_unique x _ hinv.1 hinv.2

theorem integerRootInt_none_iff (v : Int) : integerRootInt v = none ↔ v < 0 := by
  unfold integerRootInt
  split <;> simp [*]

theorem integerRootInt_some_spec (v r : Int) (h : integerRootInt v = some r) :
    0 ≤ r ∧ r * r ≤ v ∧ v < (r + 1) * (r + 1) := by
  unfold integerRootInt at h
  split at h
  · contradiction
  · rename_i hneg
    have hv : 0 ≤ v := by omega
    injection h with hr
    subst hr
    obtain ⟨h1, h2⟩ := intSqrt_spec v.toNat
    have hto : (Int.ofNat v.toNat) = v := Int.toNat_of_nonneg hv
    have hmul1 : Int.ofNat (intSqrt v.toNat * intSqrt v.toNat) ≤ v := by
      rw [← hto]; exact Int.ofNat_le.mpr h1
    have hmul2 : v < Int.ofNat ((intSqrt v.toNat + 1) * (intSqrt v.toNat + 1)) := by
      rw [← hto]; exact Int.ofNat_lt.mpr h2
    refine ⟨Int.natCast_nonneg _, ?_, ?_⟩
    · simpa [Int.natCast_mul] using hmul1
    · simpa [Int.natCast_mul, Int.natCast_add] using hmul2

theorem integerRootInt_unique (v r : Int) (hr : 0 ≤ r) (h1 : r * r ≤ v) (h2 : v < (r + 1) * (r + 1)) :
    integerRootInt v = some r := by
  have hv : 0 ≤ v := by
    have : 0 ≤ r * r := Int.mul_nonneg hr hr
    omega
  have hr_eq : (r.toNat : Int) = r := Int.toNat_of_nonneg hr
  have hv_eq : (v.toNat : Int) = v := Int.toNat_of_nonneg hv
  have hn1 : r.toNat * r.toNat ≤ v.toNat := by
    rw [← Int.ofNat_le]
    simpa [Int.natCast_mul, hr_eq, hv_eq] using h1
  have hn2 : v.toNat < (r.toNat + 1) * (r.toNat + 1) := by
    rw [← Int.ofNat_lt]
    simpa [Int.natCast_mul, Int.natCast_add, hr_eq, hv_eq] using h2
  have heq : r.toNat = intSqrt v.toNat := intSqrt_unique v.toNat r.toNat hn1 hn2
  unfold integerRootInt
  have hnot : ¬ (v < 0) := by omega
  simp [hnot, ← heq]
  omega

end Stochology
