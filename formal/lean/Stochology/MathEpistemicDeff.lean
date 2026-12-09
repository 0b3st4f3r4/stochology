import Stochology.Basic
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
    · simp only [he, ↓reduceIte, Bind.bind, Except.bind] at hp
      cases hm : checkedMulOp128 ap eff with
      | error _ => simp [hm] at hp
      | ok pval =>
        simp only [hm] at hp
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
      simp only [Bind.bind, Except.bind] at h
      cases hs : checkedSubOp128 m 1 with
      | error _ => simp [hs] at h
      | ok steps =>
        simp only [hs] at h; have hsteps := checkedSubOp128_eq hs
        cases hmul : checkedMulOp128 steps rho with
        | error _ => simp [hmul] at h
        | ok delta =>
          simp only [hmul] at h; have hdelta := checkedMulOp128_eq hmul
          cases hadd : checkedAddOp128 UNIT delta with
          | error _ => simp [hadd] at h
          | ok deff =>
            simp only [hadd] at h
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
      simp only [Bind.bind, Except.bind] at h
      cases hm : checkedMulOp128 size UNIT with
      | error _ => simp [hm] at h
      | ok num =>
        simp only [hm] at h; have hnum := checkedMulOp128_eq hm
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
        simp only [Bind.bind, Except.bind] at h
        cases hm : checkedMulOp128 size UNIT with
        | error _ => simp [hm] at h
        | ok num =>
          simp only [hm] at h; have hnum := checkedMulOp128_eq hm
          obtain ⟨hn, _⟩ := narrowOp_eq h
          have hsz0 : 0 ≤ size := by omega
          have hde_pos : 0 < deff := by omega
          have hle : size * deff ≤ size * UNIT := Int.mul_le_mul_of_nonneg_left (by omega) hsz0
          rw [hn, hnum, Int.tdiv_eq_ediv_of_nonneg (Int.mul_nonneg hsz0 (by decide))]
          exact (Int.le_ediv_iff_mul_le hde_pos).mpr hle

end Stochology
