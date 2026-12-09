import Stochology.Basic
import Stochology.MathEpistemicTypes

namespace Stochology

def sumList : List Int → Int
  | [] => 0
  | x :: xs => x + sumList xs

def sumSqList : List Int → Int
  | [] => 0
  | x :: xs => x * x + sumSqList xs

def sumSqDiff (x : Int) : List Int → Int
  | [] => 0
  | y :: ys => (x - y) * (x - y) + sumSqDiff x ys

private theorem sq_nonneg (z : Int) : 0 ≤ z * z := by
  rcases Int.le_total 0 z with h | h
  · exact Int.mul_nonneg h h
  · exact Int.mul_nonneg_of_nonpos_of_nonpos h h

theorem sumSqDiff_nonneg (x : Int) : ∀ ys, 0 ≤ sumSqDiff x ys
  | [] => Int.le_refl 0
  | y :: ys => Int.add_nonneg (sq_nonneg (x - y)) (sumSqDiff_nonneg x ys)

theorem sumSqDiff_expand (x : Int) : ∀ ys : List Int,
    sumSqDiff x ys = (ys.length : Int) * (x * x) - 2 * (x * sumList ys) + sumSqList ys
  | [] => by simp [sumSqDiff, sumList, sumSqList]
  | y :: ys => by
    have ih := sumSqDiff_expand x ys
    have hsq : (x - y) * (x - y) = x * x - 2 * (x * y) + y * y := by
      rw [Int.sub_mul, Int.mul_sub, Int.mul_sub, Int.mul_comm y x]; omega
    have hlen : ((y :: ys).length : Int) * (x * x) = x * x + (ys.length : Int) * (x * x) := by
      simp only [List.length_cons, Int.natCast_add, Int.natCast_one, Int.add_mul, Int.one_mul]; omega
    have hsum : 2 * (x * sumList (y :: ys)) = 2 * (x * y) + 2 * (x * sumList ys) := by
      simp only [sumList, Int.mul_add]
    simp only [sumSqDiff, sumSqList]
    rw [ih, hsq, hlen, hsum]
    omega

theorem cauchy_schwarz_int : ∀ ws : List Int,
    (sumList ws) * (sumList ws) ≤ (ws.length : Int) * sumSqList ws
  | [] => by simp [sumList, sumSqList]
  | x :: xs => by
    have ih := cauchy_schwarz_int xs
    have hdiff := sumSqDiff_nonneg x xs
    have hexp := sumSqDiff_expand x xs
    have hlen : ((x :: xs).length : Int) * sumSqList (x :: xs) =
        x * x + (xs.length : Int) * (x * x) + sumSqList xs + (xs.length : Int) * sumSqList xs := by
      simp only [List.length_cons, Int.natCast_add, Int.natCast_one, sumSqList,
        Int.add_mul, Int.mul_add, Int.one_mul]
      omega
    have hsum : sumList (x :: xs) * sumList (x :: xs) =
        x * x + 2 * (x * sumList xs) + sumList xs * sumList xs := by
      simp only [sumList]
      rw [Int.add_mul, Int.mul_add, Int.mul_add, Int.mul_comm (sumList xs) x]
      omega
    omega

def kishAccum (sumW sumW2 : Int) : List Int → Except MathError (Int × Int)
  | [] => .ok (sumW, sumW2)
  | w :: rest =>
    if w ≤ 0 then .error (.invalidDomain "weights must be strictly positive")
    else do
      let sw ← checkedAdd128 sumW w
      let w2 ← checkedMul128 w w
      let sw2 ← checkedAdd128 sumW2 w2
      kishAccum sw sw2 rest

def kishScaleDeff (prod den : Int) : Except MathError Int :=
  if inI128 (prod * UNIT) then divCeilPosDen (prod * UNIT) den
  else do
    let q := Int.tdiv prod den
    let r := prod % den
    let ru ← checkedMul128 r UNIT
    let remScaled ← divCeilPosDen ru den
    let qU ← checkedMul128 q UNIT
    checkedAdd128 qU remScaled

def kishDesignEffect (weights : List Int) : Except MathError Int := do
  if weights.isEmpty then .error (.invalidDomain "weights slice cannot be empty")
  else
    let (sumW, sumW2) ← kishAccum 0 0 weights
    let n : Int := weights.length
    let den ← checkedMul128 sumW sumW
    let prod ← checkedMul128 n sumW2
    let deff ← kishScaleDeff prod den
    narrow64 (if deff < UNIT then UNIT else deff)

private theorem kishAccum_spec : ∀ (ws : List Int) (sw0 sw20 sw sw2 : Int),
    0 ≤ sw0 → 0 ≤ sw20 →
    kishAccum sw0 sw20 ws = .ok (sw, sw2) →
    sw = sw0 + sumList ws ∧ sw2 = sw20 + sumSqList ws ∧
    (ws ≠ [] → 0 < sumList ws ∧ 0 < sumSqList ws)
  | [], sw0, sw20, sw, sw2, _, _, h => by
    simp only [kishAccum, Except.ok.injEq, Prod.mk.injEq] at h
    exact ⟨by simp [sumList, h.1], by simp [sumSqList, h.2], fun hne => absurd rfl hne⟩
  | w :: rest, sw0, sw20, sw, sw2, h0, h20, h => by
    unfold kishAccum at h
    split at h
    · contradiction
    · rename_i hw
      simp only [Bind.bind, Except.bind] at h
      cases ha1 : checkedAdd128 sw0 w with
      | error _ => simp [ha1] at h
      | ok sw1 =>
        simp only [ha1] at h; have hsw1 := checkedAdd128_eq ha1
        cases hm : checkedMul128 w w with
        | error _ => simp [hm] at h
        | ok w2 =>
          simp only [hm] at h; have hw2 := checkedMul128_eq hm
          cases ha2 : checkedAdd128 sw20 w2 with
          | error _ => simp [ha2] at h
          | ok sw21 =>
            simp only [ha2] at h; have hsw21 := checkedAdd128_eq ha2
            have hw_pos : 0 < w := by omega
            have hw2_pos : 0 < w * w := Int.mul_pos hw_pos hw_pos
            obtain ⟨hs1, hs2, hrest⟩ :=
              kishAccum_spec rest sw1 sw21 sw sw2 (by omega) (by omega) h
            refine ⟨?_, ?_, ?_⟩
            · simp only [sumList]; omega
            · simp only [sumSqList]; omega
            · intro _
              by_cases hr : rest = []
              · subst hr; simp [sumList, sumSqList]; exact ⟨hw_pos, hw2_pos⟩
              · obtain ⟨hr1, hr2⟩ := hrest hr
                simp only [sumList, sumSqList]; exact ⟨by omega, by omega⟩

theorem divCeilPosDen_ge_of_mul_le {a den k : Int} (hden : 0 < den) (ha : 0 ≤ a)
    (hk : k * den ≤ a) {r : Int} (hdiv : divCeilPosDen a den = .ok r) : k ≤ r := by
  unfold divCeilPosDen at hdiv
  have h1 : ¬(den ≤ 0) := by omega
  simp only [h1, ↓reduceIte, ha, Bind.bind, Except.bind] at hdiv
  cases hadj : checkedAdd128 a (den - 1) with
  | error _ => simp [hadj] at hdiv
  | ok adj =>
    simp only [hadj, Except.ok.injEq] at hdiv
    have hadj_eq := checkedAdd128_eq hadj
    have hadj_nn : 0 ≤ adj := by omega
    rw [← hdiv, Int.tdiv_eq_ediv_of_nonneg hadj_nn]
    exact (Int.le_ediv_iff_mul_le hden).mpr (by omega)

theorem kishScaleDeff_ge_unit {prod den deff : Int}
    (hden : 0 < den) (hcs : den ≤ prod) (hs : kishScaleDeff prod den = .ok deff) :
    UNIT ≤ deff := by
  unfold kishScaleDeff at hs
  by_cases hi : inI128 (prod * UNIT) = true
  · simp only [hi, ↓reduceIte] at hs
    have hnn : 0 ≤ prod * UNIT := Int.mul_nonneg (by omega) (by decide)
    have hk : UNIT * den ≤ prod * UNIT := by
      rw [Int.mul_comm UNIT den]
      exact Int.mul_le_mul_of_nonneg_right hcs (by decide)
    exact divCeilPosDen_ge_of_mul_le hden hnn hk hs
  · simp only [hi, Bool.false_eq_true, ↓reduceIte, Bind.bind, Except.bind] at hs
    cases hru : checkedMul128 (prod % den) UNIT with
    | error _ => simp [hru] at hs
    | ok ru =>
      simp only [hru] at hs; have hru_eq := checkedMul128_eq hru
      cases hrem : divCeilPosDen ru den with
      | error _ => simp [hrem] at hs
      | ok rem =>
        simp only [hrem] at hs
        cases hqu : checkedMul128 (Int.tdiv prod den) UNIT with
        | error _ => simp [hqu] at hs
        | ok qU =>
          simp only [hqu] at hs; have hqu_eq := checkedMul128_eq hqu
          have hadd := checkedAdd128_eq hs
          have hq : 1 ≤ Int.tdiv prod den := by
            rw [Int.tdiv_eq_ediv_of_nonneg (show 0 ≤ prod by omega)]
            exact (Int.le_ediv_iff_mul_le hden).mpr (show 1 * den ≤ prod by omega)
          have hrem_nn : 0 ≤ rem := by
            have hmod : 0 ≤ prod % den := Int.emod_nonneg prod (by omega)
            have hru_nn : 0 ≤ ru := by rw [hru_eq]; exact Int.mul_nonneg hmod (by decide)
            exact divCeilPosDen_ge_of_mul_le hden hru_nn (by omega) hrem
          have hqu_ge : UNIT ≤ qU := by
            rw [hqu_eq]
            have : 1 * UNIT ≤ Int.tdiv prod den * UNIT :=
              Int.mul_le_mul_of_nonneg_right hq (by decide)
            omega
          omega

theorem kishDesignEffect_ge_unit {ws : List Int} {d : Int}
    (h : kishDesignEffect ws = .ok d) : UNIT ≤ d := by
  unfold kishDesignEffect at h
  by_cases hemp : ws.isEmpty = true
  · simp [hemp] at h
  · simp only [hemp, Bool.false_eq_true, ↓reduceIte, Bind.bind, Except.bind] at h
    cases hacc : kishAccum 0 0 ws with
    | error _ => simp [hacc] at h
    | ok pair =>
      simp only [hacc] at h
      cases hd : checkedMul128 pair.1 pair.1 with
      | error _ => simp [hd] at h
      | ok den =>
        simp only [hd] at h
        cases hp : checkedMul128 (ws.length : Int) pair.2 with
        | error _ => simp [hp] at h
        | ok prod =>
          simp only [hp] at h
          cases hs : kishScaleDeff prod den with
          | error _ => simp [hs] at h
          | ok deff =>
            simp only [hs] at h
            obtain ⟨hd_eq, _⟩ := narrow64_eq h
            split at hd_eq <;> omega

theorem kishDesignEffect_unclamped_ge_unit {ws : List Int} (hne : ws ≠ [])
    {sw sw2 den prod deff : Int}
    (hacc : kishAccum 0 0 ws = .ok (sw, sw2))
    (hden : den = sw * sw) (hprod : prod = (ws.length : Int) * sw2)
    (hs : kishScaleDeff prod den = .ok deff) : UNIT ≤ deff := by
  obtain ⟨hsw, hsw2, hpos⟩ := kishAccum_spec ws 0 0 sw sw2 (Int.le_refl 0) (Int.le_refl 0) hacc
  obtain ⟨hsum_pos, _⟩ := hpos hne
  have hden_pos : 0 < den := by rw [hden]; exact Int.mul_pos (by omega) (by omega)
  have hle : den ≤ prod := by rw [hden, hprod, hsw, hsw2]; simpa using cauchy_schwarz_int ws
  exact kishScaleDeff_ge_unit hden_pos hle hs

end Stochology
