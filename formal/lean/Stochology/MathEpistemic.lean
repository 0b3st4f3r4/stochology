import Stochology.Basic
import Stochology.MathEpistemicTypes
import Stochology.MathEpistemicWiden
import Stochology.MathEpistemicDeff
import Stochology.MathEpistemicMeng
import Stochology.MathEpistemicKish
import Stochology.MathEpistemicMoulton
import Stochology.MathEpistemicChao

namespace Stochology

theorem composeDesignEffects_pair_formula {a b : Int} (ha : 0 ≤ a) (hb : 0 ≤ b)
    (hi1 : inI64 (UNIT + a) = true) (hi2 : inI64 (UNIT + a + b) = true) :
    composeDesignEffects [UNIT + a, UNIT + b] = .ok (UNIT + a + b) := by
  have h1 : ¬(UNIT + a < UNIT) := by omega
  have h2 : ¬(UNIT + b < UNIT) := by omega
  have hn1 : narrowOp (UNIT + (UNIT + a - UNIT)) = .ok (UNIT + a) := by
    have heq1 : UNIT + (UNIT + a - UNIT) = UNIT + a := by omega
    simp [narrowOp, heq1, hi1]
  have hn2 : narrowOp (UNIT + a + (UNIT + b - UNIT)) = .ok (UNIT + a + b) := by
    have heq2 : UNIT + a + (UNIT + b - UNIT) = UNIT + a + b := by omega
    simp [narrowOp, heq2, hi2]
  simp [composeDesignEffects, composeDesignEffectsLoop, h1, h2, hn1, hn2,
    Bind.bind, Except.bind]

theorem combineDeffAdditive_eq_pair {a b : Int} (ha : 0 ≤ a) (hb : 0 ≤ b)
    (hi : inI64 (UNIT + a + b) = true) :
    combineDeffAdditive (UNIT + a) (UNIT + b) = .ok (UNIT + a + b) := by
  have hnot : (UNIT + a < UNIT || UNIT + b < UNIT) = false := by
    simp only [Bool.or_eq_false_iff, decide_eq_false_iff_not]; omega
  have heq : UNIT + a + (UNIT + b) - UNIT = UNIT + a + b := by omega
  simp [combineDeffAdditive, hnot, narrow64, heq, hi]

theorem composeDesignEffects_strict_lt_pair {a b comp prod : Int}
    (ha : 0 ≤ a) (hb : 0 ≤ b) (hstrict : UNIT ≤ a * b)
    (hc : composeDesignEffects [UNIT + a, UNIT + b] = .ok comp)
    (hp : designEffectProductBound [UNIT + a, UNIT + b] = .ok prod) :
    comp < prod := by
  have h1 : ¬(UNIT + a < UNIT) := by omega
  have h2 : ¬(UNIT + b < UNIT) := by omega
  unfold composeDesignEffects composeDesignEffectsLoop at hc
  simp only [List.isEmpty, Bool.false_eq_true, ↓reduceIte, h1, Bind.bind, Except.bind] at hc
  cases hc1 : narrowOp (UNIT + (UNIT + a - UNIT)) with
  | error _ => simp [hc1] at hc
  | ok c1 =>
    simp only [hc1] at hc
    obtain ⟨hc1_eq, _⟩ := narrowOp_eq hc1
    unfold composeDesignEffectsLoop at hc
    simp only [h2, ↓reduceIte, Bind.bind, Except.bind] at hc
    cases hc2 : narrowOp (c1 + (UNIT + b - UNIT)) with
    | error _ => simp [hc2] at hc
    | ok c2 =>
      simp only [hc2, composeDesignEffectsLoop, Except.ok.injEq] at hc
      obtain ⟨hc2_eq, _⟩ := narrowOp_eq hc2
      unfold designEffectProductBound designEffectProductBoundLoop at hp
      simp only [List.isEmpty, Bool.false_eq_true, ↓reduceIte, h1, Bind.bind, Except.bind] at hp
      cases hp1 : checkedMulOp128 UNIT (UNIT + a) with
      | error _ => simp [hp1] at hp
      | ok p1 =>
        simp only [hp1] at hp
        have hp1_eq := checkedMulOp128_eq hp1
        have hdiv1 : Int.tdiv p1 UNIT = UNIT + a := by
          have hua : 0 ≤ UNIT + a := by have : UNIT = 1000000 := rfl; omega
          rw [hp1_eq, Int.mul_comm UNIT (UNIT + a),
            Int.tdiv_eq_ediv_of_nonneg (Int.mul_nonneg hua (by decide : 0 ≤ UNIT)),
            Int.mul_ediv_cancel _ (by decide : UNIT ≠ 0)]
        rw [hdiv1] at hp
        by_cases hgt1 : UNIT + a > i64Max
        · simp [hgt1] at hp
        · simp only [hgt1, ↓reduceIte] at hp
          unfold designEffectProductBoundLoop at hp
          simp only [h2, ↓reduceIte, Bind.bind, Except.bind] at hp
          cases hp2 : checkedMulOp128 (UNIT + a) (UNIT + b) with
          | error _ => simp [hp2] at hp
          | ok p2 =>
            simp only [hp2] at hp
            have hp2_eq := checkedMulOp128_eq hp2
            rw [hp2_eq] at hp
            by_cases hgt2 : Int.tdiv ((UNIT + a) * (UNIT + b)) UNIT > i64Max
            · simp [hgt2] at hp
            · simp only [hgt2, ↓reduceIte] at hp
              unfold designEffectProductBoundLoop at hp
              obtain ⟨hprod, _⟩ := narrowOp_eq hp
              have hid := (step_product_truncation_identity ha hb).1
              have hab_nn : 0 ≤ a * b := Int.mul_nonneg ha hb
              have hrem : 1 ≤ Int.tdiv (a * b) UNIT := by
                rw [Int.tdiv_eq_ediv_of_nonneg hab_nn]
                exact (Int.le_ediv_iff_mul_le (by decide : 0 < UNIT)).mpr (by omega)
              omega

private theorem integerRoot_const {x r : Int} (hx : 0 ≤ x) (hr : 0 ≤ r)
    (h1 : r * r ≤ x) (h2 : x < (r + 1) * (r + 1)) : integerRoot x = .ok r := by
  have hge : ¬(x < 0) := by omega
  have heq : Int.ofNat (Nat.sqrt x.toNat) = r :=
    integerRoot_unique hx hr h1 h2 (by simp [integerRoot, hge])
  simpa [integerRoot, hge] using heq

theorem epistemic_rust_vectors_conformance :
    composeDesignEffects [2 * UNIT, 3 * UNIT, 4 * UNIT] = .ok (7 * UNIT) ∧
    designEffectProductBound [2 * UNIT, 3 * UNIT, 4 * UNIT] = .ok (24 * UNIT) ∧
    composeDesignEffects [UNIT + 1, UNIT + 1] = .ok (UNIT + 2) ∧
    designEffectProductBound [UNIT + 1, UNIT + 1] = .ok (UNIT + 2) ∧
    effectiveSample 1000 UNIT = .ok 1000 ∧
    effectiveSample 1000 (3 * UNIT) = .ok 333 ∧
    negativeIccClusterDeff 5 (-200000) = .ok 200000 ∧
    repulsiveEffectiveSample 100 200000 = .ok 500 ∧
    negativeIccClusterDeff 1 (-UNIT) = .ok UNIT ∧
    kishDesignEffect [UNIT, UNIT, UNIT, UNIT] = .ok UNIT ∧
    kishDesignEffect [UNIT, 3 * UNIT] = .ok 1250000 ∧
    moultonClusterDeff [10, 10] 100000 = .ok 1900000 ∧
    moultonClusterDeff [2, 6] 250000 = .ok 2000000 ∧
    moultonClusterDeff [1, 1, 1] 500000 = .ok UNIT ∧
    combineDeffAdditive 2000000 1250000 = .ok 2250000 ∧
    chao1LowerBound 4 2 = .ok (4 * UNIT) ∧
    chao1LowerBound 5 0 = .ok (10 * UNIT) ∧
    chao2TwoListLowerBound 3 5 2 = .ok (8 * UNIT) ∧
    chao2TwoListLowerBound 3 2 0 = .ok (5 * UNIT) ∧
    lpUnseenScaled 3 5 2 = .ok 7500000 ∧
    dataDefectIndex ⟨1001, 1, UNIT⟩ = .ok 1 ∧
    mengBiasSquared ⟨500000, 1000, 500000⟩ = .ok 250000 ∧
    mengBias ⟨500000, 1000, 500000⟩ = .ok 500 ∧
    signedBias ⟨-500000, 1000, 500000⟩ = .ok (-500) ∧
    correctedLevel 700000 ⟨500000, 1000, 500000⟩ = .ok 699500 ∧
    correctedLevel 700000 ⟨-500000, 1000, 500000⟩ = .ok 700500 ∧
    widenBeforeSeal ⟨100000, 300000⟩ 25000 (4 * UNIT) 10000 = .ok ⟨-35000, 435000⟩ := by
  have hr25 : integerRoot 250000 = .ok 500 :=
    integerRoot_const (by decide) (by decide) (by decide) (by decide)
  have hr4u : integerRoot (4 * UNIT * UNIT) = .ok (2 * UNIT) :=
    integerRoot_const (x := 4 * UNIT * UNIT) (by decide) (by decide) (by decide) (by decide)
  have hb_pos : mengBias ⟨500000, 1000, 500000⟩ = .ok 500 := by
    have hm : mengBiasSquared ⟨500000, 1000, 500000⟩ = .ok 250000 := rfl
    simp [mengBias, hm, integerRootI64, hr25, narrowOp, show inI64 500 = true by decide,
      Bind.bind, Except.bind]
  have hb_neg : mengBias ⟨-500000, 1000, 500000⟩ = .ok 500 := by
    have hm : mengBiasSquared ⟨-500000, 1000, 500000⟩ = .ok 250000 := rfl
    simp [mengBias, hm, integerRootI64, hr25, narrowOp, show inI64 500 = true by decide,
      Bind.bind, Except.bind]
  have hsb_pos : signedBias ⟨500000, 1000, 500000⟩ = .ok 500 := by
    simp [signedBias, hb_pos, Bind.bind, Except.bind]
  have hsb_neg : signedBias ⟨-500000, 1000, 500000⟩ = .ok (-500) := by
    simp [signedBias, hb_neg, Bind.bind, Except.bind]
  have hcl_pos : correctedLevel 700000 ⟨500000, 1000, 500000⟩ = .ok 699500 := by
    simp [correctedLevel, hsb_pos, checkedSubOp64, narrowOp, show inI64 699500 = true by decide,
      Bind.bind, Except.bind]
  have hcl_neg : correctedLevel 700000 ⟨-500000, 1000, 500000⟩ = .ok 700500 := by
    simp [correctedLevel, hsb_neg, checkedSubOp64, narrowOp, show inI64 700500 = true by decide,
      Bind.bind, Except.bind]
  have hwiden : widenBeforeSeal ⟨100000, 300000⟩ 25000 (4 * UNIT) 10000 = .ok ⟨-35000, 435000⟩ := by
    have hrc : integerRootCeil (4 * UNIT * UNIT) = .ok (2 * UNIT) := by
      simp [integerRootCeil, hr4u, checkedMul128,
        show inI128 (2 * UNIT * (2 * UNIT)) = true by decide,
        show ¬(2 * UNIT * (2 * UNIT) < 4 * UNIT * UNIT) by decide,
        Bind.bind, Except.bind]
    have hdhe : calcDeffHalfExpand (Interval.hi ⟨100000, 300000⟩ - Interval.lo ⟨100000, 300000⟩) (2 * UNIT - UNIT) = .ok 100000 := rfl
    have hex : narrow64 (25000 + 10000 + 100000) = .ok 135000 := rfl
    have hlo : checkedSub64 (Interval.lo ⟨100000, 300000⟩) 135000 = .ok (-35000) := rfl
    have hhi : checkedAdd64 (Interval.hi ⟨100000, 300000⟩) 135000 = .ok 435000 := rfl
    have hnew : Interval.new (-35000) 435000 = .ok ⟨-35000, 435000⟩ := rfl
    have hdom : (Interval.lo ⟨100000, 300000⟩ > Interval.hi ⟨100000, 300000⟩ || (25000 : Int) < 0 || 4 * UNIT < UNIT || (10000 : Int) < 0) = false := rfl
    unfold widenBeforeSeal
    rw [hdom]; dsimp only
    simp only [Bool.false_eq_true, ↓reduceIte, Bind.bind, Except.bind]
    rw [hrc]; dsimp only
    rw [hdhe]; dsimp only
    rw [hex]; dsimp only
    rw [hlo]; dsimp only
    rw [hhi]; dsimp only
    exact hnew
  exact ⟨rfl, rfl, rfl, rfl, rfl, rfl, rfl, rfl, rfl, rfl, rfl, rfl, rfl,
    rfl, rfl, rfl, rfl, rfl, rfl, rfl, rfl, rfl, hb_pos, hsb_neg, hcl_pos, hcl_neg, hwiden⟩

end Stochology
