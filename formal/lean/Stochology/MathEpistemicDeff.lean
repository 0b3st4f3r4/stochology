import Stochology.MathEpistemicTypes

namespace Stochology

def effectiveSample (size designEffect : Int) : Except OperatorError Int := do
  if size < 0 then .error (.outOfRange "effective_sample: negative size")
  else if designEffect < UNIT then .error .belowUnit
  else
    let num ← checkedMulOp128 size UNIT
    narrowOp (Int.tdiv num designEffect)

def composeDesignEffectsLoop (acc : Int) : List Int → Except OperatorError Int
  | [] => .ok acc
  | eff :: rest =>
    if eff < UNIT then .error .belowUnit
    else do
      let next ← narrowOp (acc + (eff - UNIT))
      composeDesignEffectsLoop next rest

def composeDesignEffects (effects : List Int) : Except OperatorError Int :=
  if effects.isEmpty then .error (.empty "design effects")
  else composeDesignEffectsLoop UNIT effects

def designEffectProductBoundLoop (acc : Int) : List Int → Except OperatorError Int
  | [] => narrowOp acc
  | eff :: rest =>
    if eff < UNIT then .error .belowUnit
    else do
      let prod ← checkedMulOp128 acc eff
      let next := Int.tdiv prod UNIT
      if next > i64Max then .error .overflow
      else designEffectProductBoundLoop next rest

def designEffectProductBound (effects : List Int) : Except OperatorError Int :=
  if effects.isEmpty then .error (.empty "design effects")
  else designEffectProductBoundLoop UNIT effects

def combineDeffAdditive (deffCluster deffKish : Int) : Except MathError Int :=
  if deffCluster < UNIT || deffKish < UNIT then .error (.invalidDomain "invalid component design effect")
  else narrow64 (deffCluster + deffKish - UNIT)

def negativeIccClusterDeff (clusterSize rhoIccScaled : Int) : Except OperatorError Int := do
  if clusterSize ≤ 0 then .error (.nonPositive "cluster_size")
  else if rhoIccScaled > 0 || rhoIccScaled < -UNIT then
    .error (.outOfRange "negative_icc_cluster_deff: rho_icc outside [-UNIT, 0]")
  else
    let steps ← checkedSubOp128 clusterSize 1
    let delta ← checkedMulOp128 steps rhoIccScaled
    let deff ← checkedAddOp128 UNIT delta
    if deff ≤ 0 then .error (.outOfRange "negative_icc_cluster_deff: rho_icc violates Kish lower bound")
    else narrowOp deff

def repulsiveEffectiveSample (size designEffect : Int) : Except OperatorError Int := do
  if size < 0 then .error (.outOfRange "repulsive_effective_sample: negative size")
  else if designEffect ≤ 0 then .error (.nonPositive "repulsive_effective_sample: design_effect")
  else if designEffect > UNIT then .error (.outOfRange "repulsive_effective_sample: design_effect exceeds UNIT")
  else
    let num ← checkedMulOp128 size UNIT
    narrowOp (Int.tdiv num designEffect)

theorem step_product_truncation_identity {a b : Int} (ha : 0 ≤ a) (hb : 0 ≤ b) :
    Int.tdiv ((UNIT + a) * (UNIT + b)) UNIT = UNIT + a + b + Int.tdiv (a * b) UNIT ∧
    UNIT + a + b ≤ Int.tdiv ((UNIT + a) * (UNIT + b)) UNIT := by
  have hu : 0 < UNIT := by decide
  have hne : UNIT ≠ 0 := by omega
  have hprod_nn : 0 ≤ (UNIT + a) * (UNIT + b) := Int.mul_nonneg (by omega) (by omega)
  have hab_nn : 0 ≤ a * b := Int.mul_nonneg ha hb
  have hexpand : (UNIT + a) * (UNIT + b) = a * b + UNIT * (UNIT + a + b) := by
    rw [Int.add_mul, Int.mul_add, Int.mul_add, Int.mul_add, Int.mul_add, Int.mul_comm a UNIT]
    omega
  have h1 : Int.tdiv ((UNIT + a) * (UNIT + b)) UNIT = UNIT + a + b + Int.tdiv (a * b) UNIT := by
    rw [Int.tdiv_eq_ediv_of_nonneg hprod_nn, Int.tdiv_eq_ediv_of_nonneg hab_nn, hexpand,
      Int.add_mul_ediv_left (a * b) (UNIT + a + b) hne]
    omega
  exact ⟨h1, by have := Int.tdiv_nonneg hab_nn (by omega : 0 ≤ UNIT); omega⟩

private theorem loop_compose_le_product :
    ∀ (effs : List Int) (ac ap prod : Int),
      UNIT ≤ ac → ac ≤ ap →
      designEffectProductBoundLoop ap effs = .ok prod →
      ∃ comp, composeDesignEffectsLoop ac effs = .ok comp ∧ UNIT ≤ comp ∧ comp ≤ prod
  | [], ac, ap, prod, hac, hap, hp => by
    unfold designEffectProductBoundLoop at hp
    obtain ⟨hpr, _⟩ := narrowOp_eq hp; subst hpr
    have hac_i64 : inI64 ac = true := by
      simp only [inI64, Bool.and_eq_true, decide_eq_true_eq] at *
      have : i64Min ≤ UNIT := by decide
      omega
    exact ⟨ac, rfl, hac, hap⟩
  | eff :: rest, ac, ap, prod, hac, hap, hp => by
    unfold designEffectProductBoundLoop at hp
    by_cases he : eff < UNIT
    · simp [he] at hp
    · simp only [he, ↓reduceIte] at hp
      obtain ⟨pval, hm, hp⟩ := except_bind_eq_ok hp
      have hpval := checkedMulOp128_eq hm; rw [hpval] at hp
      by_cases hgt : Int.tdiv (ap * eff) UNIT > i64Max
      · simp [hgt] at hp
      · simp only [hgt, ↓reduceIte] at hp
        have hstep := (step_product_truncation_identity (show 0 ≤ ap - UNIT by omega) (show 0 ≤ eff - UNIT by omega)).2
        have hap_rw : UNIT + (ap - UNIT) = ap := by omega
        have heff_rw : UNIT + (eff - UNIT) = eff := by omega
        rw [hap_rw, heff_rw] at hstep
        have hnext_i64 : inI64 (ac + (eff - UNIT)) = true := by
          simp only [inI64, Bool.and_eq_true, decide_eq_true_eq]
          have : i64Min ≤ UNIT := by decide
          omega
        obtain ⟨comp, hc, hcu, hcp⟩ := loop_compose_le_product rest (ac + (eff - UNIT))
          (Int.tdiv (ap * eff) UNIT) prod (by omega) (by omega) hp
        exact ⟨comp, by simp [composeDesignEffectsLoop, he, narrowOp, hnext_i64, hc, Bind.bind, Except.bind], hcu, hcp⟩

theorem composeDesignEffects_le_productBound {effects : List Int} {prod : Int}
    (h : designEffectProductBound effects = .ok prod) :
    ∃ comp, composeDesignEffects effects = .ok comp ∧ UNIT ≤ comp ∧ comp ≤ prod := by
  unfold designEffectProductBound at h
  by_cases hemp : effects.isEmpty = true
  · simp [hemp] at h
  · simp only [hemp, Bool.false_eq_true, ↓reduceIte] at h
    obtain ⟨comp, hc, hcu, hcp⟩ := loop_compose_le_product effects UNIT UNIT prod (Int.le_refl _) (Int.le_refl _) h
    exact ⟨comp, by simp [composeDesignEffects, hemp, hc], hcu, hcp⟩

theorem negativeIccClusterDeff_bounds {m rho d : Int}
    (h : negativeIccClusterDeff m rho = .ok d) :
    1 ≤ m ∧ -UNIT ≤ rho ∧ rho ≤ 0 ∧ d = UNIT + (m - 1) * rho ∧ 0 < d ∧ d ≤ UNIT := by
  unfold negativeIccClusterDeff at h
  split at h
  · contradiction
  · split at h
    · contradiction
    · rename_i hm hrho
      obtain ⟨steps, hs, h⟩ := except_bind_eq_ok h
      have hsteps := checkedSubOp128_eq hs
      obtain ⟨delta, hmul, h⟩ := except_bind_eq_ok h
      have hdelta := checkedMulOp128_eq hmul
      obtain ⟨deff, hadd, h⟩ := except_bind_eq_ok h
      have hdeff : deff = UNIT + (m - 1) * rho := by
        rw [checkedAddOp128_eq hadd, hdelta, hsteps]
      split at h
      · contradiction
      · rename_i hpos
        obtain ⟨hd, _⟩ := narrowOp_eq h
        have hrho' : -UNIT ≤ rho ∧ rho ≤ 0 := by
          simp only [Bool.or_eq_true, decide_eq_true_eq] at hrho; omega
        have hle : (m - 1) * rho ≤ 0 := Int.mul_nonpos_of_nonneg_of_nonpos (by omega) hrho'.2
        exact ⟨by omega, hrho'.1, hrho'.2, by omega, by omega, by omega⟩

theorem negativeIccClusterDeff_kish_bound_iff {m rho : Int} (hm : 1 ≤ m) :
    0 < UNIT + (m - 1) * rho ↔ m = 1 ∨ (-rho) * (m - 1) < UNIT := by
  have heq : (m - 1) * rho = -((-rho) * (m - 1)) := by
    rw [Int.mul_comm (m - 1) rho, Int.neg_mul, Int.neg_neg]
  by_cases hm1 : m = 1
  · subst hm1; simp [show (0 : Int) < UNIT by decide]
  · constructor
    · intro h; right; omega
    · intro h; rcases h with h1 | h2; exact absurd h1 hm1; omega

theorem effectiveSample_contraction {size deff nEff : Int}
    (h : effectiveSample size deff = .ok nEff) : 0 ≤ nEff ∧ nEff ≤ size := by
  unfold effectiveSample at h
  split at h
  · contradiction
  · split at h
    · contradiction
    · rename_i hsz hde
      obtain ⟨num, hm, h⟩ := except_bind_eq_ok h
      have hnum := checkedMulOp128_eq hm
      obtain ⟨hn, _⟩ := narrowOp_eq h
      have hsz0 : 0 ≤ size := by omega
      have hde0 : UNIT ≤ deff := by omega
      have hu : 0 < UNIT := by decide
      have hnn : 0 ≤ size * UNIT := Int.mul_nonneg hsz0 (by omega)
      have hle : size * UNIT ≤ size * deff := Int.mul_le_mul_of_nonneg_left hde0 hsz0
      rw [hn, hnum, Int.tdiv_eq_ediv_of_nonneg hnn]
      exact ⟨Int.ediv_nonneg hnn (by omega), Int.ediv_le_of_le_mul (by omega) hle⟩

theorem repulsiveEffectiveSample_expansion {size deff nEff : Int}
    (h : repulsiveEffectiveSample size deff = .ok nEff) : size ≤ nEff := by
  unfold repulsiveEffectiveSample at h
  split at h
  · contradiction
  · split at h
    · contradiction
    · split at h
      · contradiction
      · rename_i hsz hdp hdu
        obtain ⟨num, hm, h⟩ := except_bind_eq_ok h
        have hnum := checkedMulOp128_eq hm
        obtain ⟨hn, _⟩ := narrowOp_eq h
        have hsz0 : 0 ≤ size := by omega
        have hde_pos : 0 < deff := by omega
        have hle : size * deff ≤ size * UNIT := Int.mul_le_mul_of_nonneg_left (by omega) hsz0
        rw [hn, hnum, Int.tdiv_eq_ediv_of_nonneg (Int.mul_nonneg hsz0 (by decide))]
        exact (Int.le_ediv_iff_mul_le hde_pos).mpr hle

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
    · obtain ⟨sw1, ha1, h⟩ := except_bind_eq_ok h
      have hsw1 := checkedAdd128_eq ha1
      obtain ⟨w2, hm, h⟩ := except_bind_eq_ok h
      have hw2 := checkedMul128_eq hm
      obtain ⟨sw21, ha2, h⟩ := except_bind_eq_ok h
      have hsw21 := checkedAdd128_eq ha2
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
  simp only [h1, ↓reduceIte, ha] at hdiv
  obtain ⟨adj, hadj, hdiv⟩ := except_bind_eq_ok hdiv
  simp only [Except.ok.injEq] at hdiv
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
  · simp only [hi, Bool.false_eq_true, ↓reduceIte] at hs
    obtain ⟨ru, hru, hs⟩ := except_bind_eq_ok hs
    have hru_eq := checkedMul128_eq hru
    obtain ⟨rem, hrem, hs⟩ := except_bind_eq_ok hs
    obtain ⟨qU, hqu, hs⟩ := except_bind_eq_ok hs
    have hqu_eq := checkedMul128_eq hqu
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
  · simp only [hemp, Bool.false_eq_true, ↓reduceIte] at h
    obtain ⟨pair, _, h⟩ := except_bind_eq_ok h
    obtain ⟨den, _, h⟩ := except_bind_eq_ok h
    obtain ⟨prod, _, h⟩ := except_bind_eq_ok h
    obtain ⟨deff, _, h⟩ := except_bind_eq_ok h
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
