import Stochology.MathVitalDefs

namespace Stochology.MathVital

theorem inI128_iff (x : Int) : inI128 x = true ↔ i128Min ≤ x ∧ x ≤ i128Max := by
  simp only [inI128, Bool.and_eq_true, decide_eq_true_eq]

theorem narrow_eq_ok {v r : Int} (h : narrow v = .ok r) :
    r = v ∧ inI64 v = true := by
  unfold narrow at h
  split at h
  · cases h; exact ⟨rfl, ‹_›⟩
  · contradiction

theorem checkedAdd128_eq_ok {a b r : Int} (h : checkedAdd128 a b = .ok r) :
    r = a + b ∧ inI128 (a + b) = true := by
  unfold checkedAdd128 at h
  split at h
  · cases h; exact ⟨rfl, ‹_›⟩
  · contradiction

theorem checkedMul128_eq_ok {a b r : Int} (h : checkedMul128 a b = .ok r) :
    r = a * b ∧ inI128 (a * b) = true := by
  unfold checkedMul128 at h
  split at h
  · cases h; exact ⟨rfl, ‹_›⟩
  · contradiction

theorem tdiv_le_tdiv_of_mul_le {a1 a2 b1 b2 : Int}
    (ha1 : 0 ≤ a1) (ha2 : 0 ≤ a2) (hb1 : 0 < b1) (hb2 : 0 < b2)
    (hmul : a1 * b2 ≤ a2 * b1) :
    Int.tdiv a1 b1 ≤ Int.tdiv a2 b2 := by
  rw [Int.tdiv_eq_ediv_of_nonneg ha1, Int.tdiv_eq_ediv_of_nonneg ha2]
  have h1 : (a1 / b1) * b1 ≤ a1 := by
    have hdiv := Int.ediv_mul_add_emod a1 b1
    have hmod := Int.emod_nonneg a1 (Int.ne_of_gt hb1)
    omega
  have h2 : ((a1 / b1) * b2) * b1 ≤ a2 * b1 := by
    have hh : ((a1 / b1) * b1) * b2 ≤ a1 * b2 :=
      Int.mul_le_mul_of_nonneg_right h1 (by omega)
    have hassoc : ((a1 / b1) * b2) * b1 = ((a1 / b1) * b1) * b2 := by
      rw [Int.mul_assoc, Int.mul_comm b2 b1, ← Int.mul_assoc]
    rw [← hassoc] at hh; omega
  have h3 : (a1 / b1) * b2 ≤ a2 := Int.le_of_mul_le_mul_right h2 hb1
  exact (Int.le_ediv_iff_mul_le hb2).mpr h3

theorem intRoot_eq_ok {x r : Int} (h : intRoot x = .ok r) :
    0 ≤ x ∧ r = Int.ofNat (Nat.sqrt x.toNat) := by
  unfold intRoot at h
  split at h
  · contradiction
  · cases h; exact ⟨by omega, rfl⟩

theorem intRoot_spec {x r : Int} (h : intRoot x = .ok r) :
    0 ≤ r ∧ r * r ≤ x ∧ x < (r + 1) * (r + 1) := by
  obtain ⟨hx, rfl⟩ := intRoot_eq_ok h
  have hle : (Nat.sqrt x.toNat) * (Nat.sqrt x.toNat) ≤ x.toNat := Nat.sqrt_le x.toNat
  have hlt : x.toNat < (Nat.sqrt x.toNat + 1) * (Nat.sqrt x.toNat + 1) :=
    Nat.lt_succ_sqrt x.toNat
  have hleZ : (Int.ofNat (Nat.sqrt x.toNat)) * (Int.ofNat (Nat.sqrt x.toNat)) ≤
      Int.ofNat x.toNat := by
    simpa [Int.ofNat_eq_natCast, Int.natCast_mul] using Int.ofNat_le.mpr hle
  have hltZ : Int.ofNat x.toNat <
      (Int.ofNat (Nat.sqrt x.toNat) + 1) * (Int.ofNat (Nat.sqrt x.toNat) + 1) := by
    simpa [Int.ofNat_eq_natCast, Int.natCast_mul, Int.natCast_add] using Int.ofNat_lt.mpr hlt
  have hcast : Int.ofNat x.toNat = x := Int.toNat_of_nonneg hx
  rw [hcast] at hleZ hltZ
  exact ⟨Int.natCast_nonneg _, hleZ, hltZ⟩

theorem intRoot_monotone {x1 x2 r1 r2 : Int} (hle : x1 ≤ x2)
    (h1 : intRoot x1 = .ok r1) (h2 : intRoot x2 = .ok r2) : r1 ≤ r2 := by
  obtain ⟨hr1_0, hr1_le, _⟩ := intRoot_spec h1
  obtain ⟨hr2_0, _, hr2_lt⟩ := intRoot_spec h2
  exact Classical.byContradiction fun hgt => by
    have hlt : r2 + 1 ≤ r1 := by omega
    have hsq : (r2 + 1) * (r2 + 1) ≤ r1 * r1 :=
      Int.le_trans (Int.mul_le_mul_of_nonneg_left hlt (by omega))
        (Int.mul_le_mul_of_nonneg_right hlt hr1_0)
    omega

def lyapunovHorizonScaled (lnRatioScaled lambda1Scaled : Int) : Except MathError Int :=
  if lnRatioScaled < 0 || lambda1Scaled ≤ 0 then .error .invalidDomain
  else narrow (Int.tdiv (lnRatioScaled * unit) lambda1Scaled)

theorem lyapunovHorizonScaled_nonneg {ln lam h : Int}
    (hok : lyapunovHorizonScaled ln lam = .ok h) : 0 ≤ h := by
  unfold lyapunovHorizonScaled at hok
  by_cases hdom : (ln < 0 || lam ≤ 0) = true
  · simp [hdom] at hok
  · simp only [hdom, Bool.false_eq_true, ↓reduceIte] at hok
    obtain ⟨rfl, _⟩ := narrow_eq_ok hok
    simp only [Bool.or_eq_true, decide_eq_true_eq] at hdom
    have hnum : 0 ≤ ln * unit := Int.mul_nonneg (by omega) (by decide)
    exact Int.tdiv_nonneg hnum (by omega)

theorem lyapunovHorizonScaled_floor_bounds {ln lam h : Int}
    (hok : lyapunovHorizonScaled ln lam = .ok h) :
    0 ≤ ln ∧ 0 < lam ∧ h * lam ≤ ln * unit ∧ ln * unit < (h + 1) * lam := by
  unfold lyapunovHorizonScaled at hok
  by_cases hdom : (ln < 0 || lam ≤ 0) = true
  · simp [hdom] at hok
  · simp only [hdom, Bool.false_eq_true, ↓reduceIte] at hok
    obtain ⟨rfl, _⟩ := narrow_eq_ok hok
    simp only [Bool.or_eq_true, decide_eq_true_eq] at hdom
    have hln : 0 ≤ ln := by omega
    have hlam : 0 < lam := by omega
    have hnum : 0 ≤ ln * unit := Int.mul_nonneg hln (by decide)
    rw [Int.tdiv_eq_ediv_of_nonneg hnum]
    have hdiv := Int.ediv_mul_add_emod (ln * unit) lam
    have hm1 := Int.emod_nonneg (ln * unit) (Int.ne_of_gt hlam)
    have hm2 := Int.emod_lt_of_pos (ln * unit) hlam
    have hadd : (((ln * unit) / lam) + 1) * lam = ((ln * unit) / lam) * lam + lam := by
      rw [Int.add_mul, Int.one_mul]
    omega

def andersonMorleyUtilization (degI degJ uniformBudget : Int) : Except MathError Int :=
  if degI < 0 || degJ < 0 || uniformBudget ≤ 0 then .error .invalidDomain
  else
    match checkedMul128 (degI + degJ) unit with
    | .error e => .error e
    | .ok num =>
      match divCeilPosDen num uniformBudget with
      | .error e => .error e
      | .ok q => narrow q

theorem divCeilPosDen_nonneg_bounds {num den q : Int}
    (hnum : 0 ≤ num) (hden : 0 < den) (hq : divCeilPosDen num den = .ok q) :
    num ≤ q * den ∧ (q - 1) * den < num ∧ 0 ≤ q := by
  unfold divCeilPosDen at hq
  have hnd : ¬(den ≤ 0) := by omega
  simp only [hnd, ↓reduceIte, hnum] at hq
  split at hq
  · cases hq
    have hdiv := Int.ediv_mul_add_emod (num + den - 1) den
    have hm1 := Int.emod_nonneg (num + den - 1) (Int.ne_of_gt hden)
    have hm2 := Int.emod_lt_of_pos (num + den - 1) hden
    have hsub : (((num + den - 1) / den) - 1) * den = ((num + den - 1) / den) * den - den := by
      rw [Int.sub_mul, Int.one_mul]
    have hnonneg : 0 ≤ (num + den - 1) / den := Int.ediv_nonneg (by omega) (by omega)
    omega
  · contradiction

theorem andersonMorleyUtilization_ceil_bounds {di dj bud u : Int}
    (hok : andersonMorleyUtilization di dj bud = .ok u) :
    0 ≤ di ∧ 0 ≤ dj ∧ 0 < bud ∧
    (di + dj) * unit ≤ u * bud ∧ (u - 1) * bud < (di + dj) * unit ∧ 0 ≤ u := by
  unfold andersonMorleyUtilization at hok
  by_cases hdom : (di < 0 || dj < 0 || bud ≤ 0) = true
  · simp [hdom] at hok
  · simp only [hdom, Bool.false_eq_true, ↓reduceIte] at hok
    cases hm : checkedMul128 (di + dj) unit with
    | error e => simp [hm] at hok
    | ok num =>
      simp only [hm] at hok
      obtain ⟨rfl, _⟩ := checkedMul128_eq_ok hm
      cases hd : divCeilPosDen ((di + dj) * unit) bud with
      | error e => simp [hd] at hok
      | ok q =>
        simp only [hd] at hok
        obtain ⟨rfl, _⟩ := narrow_eq_ok hok
        simp only [Bool.or_eq_true, decide_eq_true_eq] at hdom
        have hdi : 0 ≤ di := by omega
        have hdj : 0 ≤ dj := by omega
        have hbud : 0 < bud := by omega
        have hnum : 0 ≤ (di + dj) * unit := Int.mul_nonneg (by omega) (by decide)
        obtain ⟨h1, h2, h3⟩ := divCeilPosDen_nonneg_bounds hnum hbud hd
        exact ⟨hdi, hdj, hbud, h1, h2, h3⟩

theorem andersonMorleyUtilization_breach_strict {di dj bud u : Int}
    (hbreach : bud < di + dj) (hok : andersonMorleyUtilization di dj bud = .ok u) :
    unit < u := by
  obtain ⟨_, _, hbud, hceil, _, _⟩ := andersonMorleyUtilization_ceil_bounds hok
  have hlt : bud * unit < (di + dj) * unit := Int.mul_lt_mul_of_pos_right hbreach (by decide)
  have hlt2 : unit * bud < u * bud := by rw [Int.mul_comm unit bud]; omega
  exact Int.lt_of_mul_lt_mul_right hlt2 (by omega)

theorem andersonMorleyUtilization_safe_le_unit {di dj bud u : Int}
    (hsafe : di + dj ≤ bud) (hok : andersonMorleyUtilization di dj bud = .ok u) :
    u ≤ unit := by
  obtain ⟨_, _, hbud, _, hceil, _⟩ := andersonMorleyUtilization_ceil_bounds hok
  have hle : (di + dj) * unit ≤ bud * unit := Int.mul_le_mul_of_nonneg_right hsafe (by decide)
  have hlt : (u - 1) * bud < unit * bud := by rw [Int.mul_comm unit bud]; omega
  have hlt2 : u - 1 < unit := Int.lt_of_mul_lt_mul_right hlt (by omega)
  omega

end Stochology.MathVital
