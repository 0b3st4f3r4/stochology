import Stochology.Basic
import Stochology.MathEpistemicTypes

namespace Stochology

def moultonAccum (n sumM2 mMax : Int) : List Int → Except MathError (Int × Int × Int)
  | [] => .ok (n, sumM2, mMax)
  | m :: rest =>
    if m ≤ 0 then .error (.invalidDomain "cluster size must be at least 1")
    else do
      let n1 ← checkedAdd128 n m
      let m2 ← checkedMul128 m m
      let sm2 ← checkedAdd128 sumM2 m2
      let mm := if m > mMax then m else mMax
      moultonAccum n1 sm2 mm rest

def moultonClusterDeff (clusterSizes : List Int) (rhoClScaled : Int) : Except MathError Int := do
  if clusterSizes.isEmpty then .error (.invalidDomain "cluster_sizes cannot be empty")
  else if rhoClScaled < -UNIT || rhoClScaled > UNIT then
    .error (.invalidDomain "rho_cl outside [-UNIT, UNIT]")
  else
    let (n, sumM2, mMax) ← moultonAccum 0 0 0 clusterSizes
    let mm1 ← checkedMul128 (mMax - 1) rhoClScaled
    let psdMargin ← checkedAdd128 UNIT mm1
    if psdMargin ≤ 0 then .error (.invalidDomain "rho_cl violates cluster positive-semidefinite bound")
    else
      let excessNum ← checkedMul128 (sumM2 - n) rhoClScaled
      let excess ← divCeilPosDen excessNum n
      let deff ← checkedAdd128 UNIT excess
      if deff ≤ 0 then .error (.invalidDomain "cluster design effect must stay positive")
      else narrow64 deff

theorem moultonAccum_bound : ∀ (cs : List Int) (n0 s0 mm0 n s mm : Int),
    0 ≤ n0 → 0 ≤ mm0 → 0 ≤ s0 - n0 → s0 - n0 ≤ n0 * (mm0 - 1) →
    moultonAccum n0 s0 mm0 cs = .ok (n, s, mm) →
    (n0 > 0 ∨ cs ≠ [] → 0 < n ∧ 1 ≤ mm) ∧ 0 ≤ s - n ∧ s - n ≤ n * (mm - 1)
  | [], n0, s0, mm0, n, s, mm, _, _, hsn, hbd, h => by
    simp only [moultonAccum, Except.ok.injEq, Prod.mk.injEq] at h
    rcases h with ⟨rfl, rfl, rfl⟩
    refine ⟨fun hne => ?_, hsn, hbd⟩
    rcases hne with hpos | hne
    · refine ⟨hpos, ?_⟩
      by_cases h0 : mm0 = 0
      · subst h0; simp only [Int.zero_sub, Int.mul_neg, Int.mul_one] at hbd; omega
      · omega
    · exact absurd rfl hne
  | m :: rest, n0, s0, mm0, n, s, mm, hn0, hmm0, hsn, hbd, h => by
    unfold moultonAccum at h
    split at h
    · contradiction
    · simp only [Bind.bind, Except.bind] at h
      cases ha1 : checkedAdd128 n0 m with
      | error _ => simp [ha1] at h
      | ok n1 =>
        simp only [ha1] at h; have hn1 := checkedAdd128_eq ha1
        cases hm2 : checkedMul128 m m with
        | error _ => simp [hm2] at h
        | ok m2 =>
          simp only [hm2] at h; have hm2e := checkedMul128_eq hm2
          cases ha2 : checkedAdd128 s0 m2 with
          | error _ => simp [ha2] at h
          | ok sm2 =>
            simp only [ha2] at h; have hsm2 := checkedAdd128_eq ha2
            rename_i hm_pos
            have hm1 : 1 ≤ m := by omega
            let mm1 := if m > mm0 then m else mm0
            have hmm1_ge : mm0 ≤ mm1 := by dsimp [mm1]; split <;> omega
            have hmm1_m : m ≤ mm1 := by dsimp [mm1]; split <;> omega
            have hsn1 : 0 ≤ sm2 - n1 := by
              have : m ≤ m * m := by
                have := Int.mul_le_mul_of_nonneg_left hm1 (by omega : 0 ≤ m); omega
              omega
            have hbd1 : sm2 - n1 ≤ n1 * (mm1 - 1) := by
              have h1 : s0 - n0 ≤ n0 * (mm1 - 1) :=
                Int.le_trans hbd (Int.mul_le_mul_of_nonneg_left (by omega) hn0)
              have h2 : m * m - m ≤ m * (mm1 - 1) := by
                have hm_le := Int.mul_le_mul_of_nonneg_left hmm1_m (by omega : 0 ≤ m)
                rw [Int.mul_sub, Int.mul_one]; omega
              have h3 : n1 * (mm1 - 1) = n0 * (mm1 - 1) + m * (mm1 - 1) := by
                rw [hn1, Int.add_mul]
              omega
            have hih := moultonAccum_bound rest n1 sm2 mm1 n s mm (by omega) (by omega) hsn1 hbd1 h
            exact ⟨fun _ => hih.1 (Or.inl (by omega)), hih.2.1, hih.2.2⟩

theorem moulton_psd_implies_pos_deff {n S mMax rho excess : Int}
    (hn : 0 < n) (_hm : 1 ≤ mMax) (hS0 : 0 ≤ S) (hS : S ≤ n * (mMax - 1))
    (hpsd : 0 < UNIT + (mMax - 1) * rho)
    (hex : divCeilPosDen (S * rho) n = .ok excess) :
    0 < UNIT + excess ∧ (0 ≤ rho → UNIT ≤ UNIT + excess) ∧ (rho ≤ 0 → UNIT + excess ≤ UNIT) := by
  have hn_not : ¬(n ≤ 0) := by omega
  have hu : 0 < UNIT := by decide
  by_cases hsr : 0 ≤ S * rho
  · have hex_nn : 0 ≤ excess := by
      unfold divCeilPosDen at hex
      simp only [hn_not, ↓reduceIte, hsr, Bind.bind, Except.bind] at hex
      cases ha : checkedAdd128 (S * rho) (n - 1) with
      | error _ => simp [ha] at hex
      | ok adj =>
        simp only [ha, Except.ok.injEq] at hex; have hae := checkedAdd128_eq ha
        rw [← hex]; exact Int.tdiv_nonneg (by omega) (by omega)
    have hle0 : rho ≤ 0 → S * rho = 0 := fun hr0 => by
      have : S * rho ≤ 0 := Int.mul_nonpos_of_nonneg_of_nonpos hS0 hr0
      omega
    have hex0 : rho ≤ 0 → excess = 0 := fun hr0 => by
      have hs0 := hle0 hr0
      unfold divCeilPosDen at hex
      simp only [hn_not, ↓reduceIte, hs0, Int.le_refl, Bind.bind, Except.bind] at hex
      cases ha : checkedAdd128 0 (n - 1) with
      | error _ => simp [ha] at hex
      | ok adj =>
        simp only [ha, Except.ok.injEq] at hex; have hae := checkedAdd128_eq ha
        rw [← hex, hae, Int.zero_add, Int.tdiv_eq_ediv_of_nonneg (by omega)]
        exact Int.ediv_eq_zero_of_lt (by omega) (by omega)
    exact ⟨by omega, fun _ => by omega, fun hr0 => by have := hex0 hr0; omega⟩
  · have hsr_neg : S * rho < 0 := by omega
    have hr_neg : rho < 0 := by
      by_cases hr0 : 0 ≤ rho
      · exact absurd (Int.mul_nonneg hS0 hr0) hsr
      · omega
    unfold divCeilPosDen at hex
    simp only [hn_not, ↓reduceIte, hsr, Except.ok.injEq] at hex
    have hk_pos : 0 < -rho := by omega
    have hsk_nn : 0 ≤ S * (-rho) := Int.mul_nonneg hS0 (by omega)
    have heq_neg : S * rho = -(S * (-rho)) := by rw [Int.mul_neg, Int.neg_neg]
    have hex_neg : excess = -Int.tdiv (S * (-rho)) n := by
      rw [← hex, heq_neg, Int.neg_tdiv]
    have hsk_bound : S * (-rho) ≤ n * ((mMax - 1) * (-rho)) := by
      have h1 := Int.mul_le_mul_of_nonneg_right hS (by omega : 0 ≤ -rho)
      rwa [Int.mul_assoc] at h1
    have hm_neg : (mMax - 1) * (-rho) < UNIT := by
      have : (mMax - 1) * (-rho) = -((mMax - 1) * rho) := by rw [Int.mul_neg]
      omega
    have hlt_mul : S * (-rho) < UNIT * n := by
      have := Int.lt_of_le_of_lt hsk_bound (Int.mul_lt_mul_of_pos_left hm_neg hn)
      rwa [Int.mul_comm n UNIT] at this
    have hdiv_lt : Int.tdiv (S * (-rho)) n < UNIT := by
      rw [Int.tdiv_eq_ediv_of_nonneg hsk_nn]
      exact Int.ediv_lt_of_lt_mul hn hlt_mul
    have hdiv_nn : 0 ≤ Int.tdiv (S * (-rho)) n := Int.tdiv_nonneg hsk_nn (by omega)
    exact ⟨by omega, fun hr0 => absurd hr0 (by omega), fun _ => by omega⟩

theorem moultonClusterDeff_spec {cs : List Int} {rho d : Int}
    (h : moultonClusterDeff cs rho = .ok d) :
    0 < d ∧ (0 ≤ rho → UNIT ≤ d) ∧ (rho ≤ 0 → d ≤ UNIT) := by
  unfold moultonClusterDeff at h
  by_cases hemp : cs.isEmpty = true
  · simp [hemp] at h
  · by_cases hrho : (rho < -UNIT || rho > UNIT) = true
    · simp [hemp, hrho] at h
    · simp only [hemp, hrho, Bool.false_eq_true, ↓reduceIte, Bind.bind, Except.bind] at h
      cases hacc : moultonAccum 0 0 0 cs with
      | error _ => simp [hacc] at h
      | ok res =>
        rcases res with ⟨n, s, mm⟩
        simp only [hacc] at h
        have hne : cs ≠ [] := by intro h0; subst h0; simp at hemp
        have hb := moultonAccum_bound cs 0 0 0 n s mm (Int.le_refl 0) (Int.le_refl 0)
          (Int.le_refl 0) (by decide) hacc
        obtain ⟨hn_pos, hmm_ge⟩ := hb.1 (Or.inr hne)
        cases hmm1 : checkedMul128 (mm - 1) rho with
        | error _ => simp [hmm1] at h
        | ok mm1 =>
          simp only [hmm1] at h; have hmm1_eq := checkedMul128_eq hmm1
          cases hpsd : checkedAdd128 UNIT mm1 with
          | error _ => simp [hpsd] at h
          | ok psd =>
            simp only [hpsd] at h; have hpsd_eq := checkedAdd128_eq hpsd
            by_cases hpsd_le : psd ≤ 0
            · simp [hpsd_le] at h
            · simp only [hpsd_le, ↓reduceIte] at h
              cases hexn : checkedMul128 (s - n) rho with
              | error _ => simp [hexn] at h
              | ok exn =>
                simp only [hexn] at h; have hexn_eq := checkedMul128_eq hexn
                cases hex : divCeilPosDen exn n with
                | error _ => simp [hex] at h
                | ok ex =>
                  simp only [hex] at h
                  cases hde : checkedAdd128 UNIT ex with
                  | error _ => simp [hde] at h
                  | ok deff =>
                    simp only [hde] at h; have hde_eq := checkedAdd128_eq hde
                    by_cases hde_le : deff ≤ 0
                    · simp [hde_le] at h
                    · simp only [hde_le, ↓reduceIte] at h
                      obtain ⟨hd_eq, _⟩ := narrow64_eq h
                      have hex' : divCeilPosDen ((s - n) * rho) n = .ok ex := by rwa [← hexn_eq]
                      have hm := moulton_psd_implies_pos_deff hn_pos hmm_ge hb.2.1 hb.2.2
                        (by omega) hex'
                      rw [hd_eq, hde_eq]
                      exact hm

end Stochology
