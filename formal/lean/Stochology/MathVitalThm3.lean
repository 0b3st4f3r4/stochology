import Stochology.MathVitalDelay

namespace Stochology.MathVital

def thm3Num (muPlus rhoEff : Int) : Except MathError Int :=
  let innerTerm := Int.tdiv (2 * (unit - muPlus) * rhoEff * unit) (unit + rhoEff)
  let innerSq := Int.tdiv (muPlus * muPlus) 4 + innerTerm
  match intRoot innerSq with
  | .error e => .error e
  | .ok innerRoot =>
    let radicandU := unit - Int.tdiv (muPlus + 1) 2 + innerRoot
    match intRoot (radicandU * unit) with
    | .error e => .error e
    | .ok numU => .ok (numU * unit * unit * unit)

def thm3EtaRho (muPlus muMinus rho : Int) (doppler : Bool) :
    Except MathError (Int × Int) :=
  if doppler then
    match checkedAdd128 unit muMinus with
    | .error e => .error e
    | .ok eta => .ok (eta, Int.tdiv ((unit - muPlus) * rho) eta)
  else .ok (unit, rho)

def thm3MaxDelay (muPlus muMinus rho gammaCap lambdaMax : Int) (doppler : Bool) :
    Except MathError Int :=
  if muPlus < 0 || unit ≤ muPlus || muMinus < 0 ||
     rho < 1 || unit < rho || gammaCap ≤ 0 || lambdaMax ≤ 0 then
    .error .invalidDomain
  else
    match thm3EtaRho muPlus muMinus rho doppler with
    | .error e => .error e
    | .ok (etaBar, rhoEff) =>
      match thm3Num muPlus rhoEff with
      | .error e => .error e
      | .ok num =>
        match checkedMul128 gammaCap lambdaMax with
        | .error e => .error e
        | .ok denomGl =>
          match checkedMul128 etaBar denomGl with
          | .error e => .error e
          | .ok denom => narrow (Int.tdiv num denom)

private theorem thm3_inner_mul_le {mp r1 r2 : Int} (hmp : mp < unit) (hle : r1 ≤ r2) :
    (2 * (unit - mp) * r1 * unit) * (unit + r2) ≤
      (2 * (unit - mp) * r2 * unit) * (unit + r1) := by
  have hc : 0 ≤ 2 * (unit - mp) * unit := by
    have h1 : 0 ≤ 2 * (unit - mp) := by omega
    exact Int.mul_nonneg h1 (by decide)
  have hdiff : r1 * (unit + r2) ≤ r2 * (unit + r1) := by
    rw [Int.mul_add, Int.mul_add, Int.mul_comm r1 r2]
    have := Int.mul_le_mul_of_nonneg_right hle (by decide : 0 ≤ unit)
    omega
  have h1 : (2 * (unit - mp) * r1 * unit) * (unit + r2) =
      (2 * (unit - mp) * unit) * (r1 * (unit + r2)) := by
    rw [Int.mul_assoc (2 * (unit - mp)) r1 unit, Int.mul_comm r1 unit,
      ← Int.mul_assoc (2 * (unit - mp)) unit r1, Int.mul_assoc]
  have h2 : (2 * (unit - mp) * r2 * unit) * (unit + r1) =
      (2 * (unit - mp) * unit) * (r2 * (unit + r1)) := by
    rw [Int.mul_assoc (2 * (unit - mp)) r2 unit, Int.mul_comm r2 unit,
      ← Int.mul_assoc (2 * (unit - mp)) unit r2, Int.mul_assoc]
  rw [h1, h2]
  exact Int.mul_le_mul_of_nonneg_left hdiff hc

theorem thm3Num_nonneg_and_monotone {mp r1 r2 n1 n2 : Int}
    (hmp : mp < unit) (hr1 : 0 ≤ r1) (hle : r1 ≤ r2)
    (hn1 : thm3Num mp r1 = .ok n1) (hn2 : thm3Num mp r2 = .ok n2) :
    0 ≤ n1 ∧ n1 ≤ n2 := by
  unfold thm3Num at hn1 hn2
  cases hir1 : intRoot (Int.tdiv (mp * mp) 4 + Int.tdiv (2 * (unit - mp) * r1 * unit) (unit + r1)) with
  | error e => simp [hir1] at hn1
  | ok ir1 =>
    simp only [hir1] at hn1
    cases hir2 : intRoot (Int.tdiv (mp * mp) 4 + Int.tdiv (2 * (unit - mp) * r2 * unit) (unit + r2)) with
    | error e => simp [hir2] at hn2
    | ok ir2 =>
      simp only [hir2] at hn2
      cases hnu1 : intRoot ((unit - Int.tdiv (mp + 1) 2 + ir1) * unit) with
      | error e => simp [hnu1] at hn1
      | ok nu1 =>
        simp only [hnu1, Except.ok.injEq] at hn1
        cases hnu2 : intRoot ((unit - Int.tdiv (mp + 1) 2 + ir2) * unit) with
        | error e => simp [hnu2] at hn2
        | ok nu2 =>
          simp only [hnu2, Except.ok.injEq] at hn2
          have ha1 : 0 ≤ 2 * (unit - mp) * r1 * unit :=
            Int.mul_nonneg (Int.mul_nonneg (by omega) hr1) (by decide)
          have ha2 : 0 ≤ 2 * (unit - mp) * r2 * unit :=
            Int.mul_nonneg (Int.mul_nonneg (by omega) (by omega)) (by decide)
          have hb1 : 0 < unit + r1 := by simp only [unit]; omega
          have hb2 : 0 < unit + r2 := by simp only [unit]; omega
          have hterm := tdiv_le_tdiv_of_mul_le ha1 ha2 hb1 hb2 (thm3_inner_mul_le hmp hle)
          have hir_le := intRoot_monotone (by omega) hir1 hir2
          have hrad : (unit - Int.tdiv (mp + 1) 2 + ir1) * unit ≤
              (unit - Int.tdiv (mp + 1) 2 + ir2) * unit :=
            Int.mul_le_mul_of_nonneg_right (by omega) (by decide)
          have hnu_le := intRoot_monotone hrad hnu1 hnu2
          obtain ⟨hnu1_0, _, _⟩ := intRoot_spec hnu1
          have h0 : 0 ≤ nu1 * unit * unit * unit :=
            Int.mul_nonneg (Int.mul_nonneg (Int.mul_nonneg hnu1_0 (by decide)) (by decide))
              (by decide)
          have hle_n : nu1 * unit * unit * unit ≤ nu2 * unit * unit * unit :=
            Int.mul_le_mul_of_nonneg_right
              (Int.mul_le_mul_of_nonneg_right
                (Int.mul_le_mul_of_nonneg_right hnu_le (by decide)) (by decide)) (by decide)
          subst hn1; subst hn2
          exact ⟨h0, hle_n⟩

theorem thm3MaxDelay_nonneg {mp mm rho gamma lam : Int} {doppler : Bool} {d : Int}
    (hok : thm3MaxDelay mp mm rho gamma lam doppler = .ok d) : 0 ≤ d := by
  unfold thm3MaxDelay at hok
  by_cases hdom : (mp < 0 || unit ≤ mp || mm < 0 ||
      rho < 1 || unit < rho || gamma ≤ 0 || lam ≤ 0) = true
  · simp [hdom] at hok
  · simp only [hdom, Bool.false_eq_true, ↓reduceIte] at hok
    simp only [Bool.or_eq_true, decide_eq_true_eq] at hdom
    have hmp : mp < unit := by omega
    have hmp0 : 0 ≤ mp := by omega
    have hmm0 : 0 ≤ mm := by omega
    have hrho1 : 1 ≤ rho := by omega
    have hgam0 : 0 < gamma := by omega
    have hlam0 : 0 < lam := by omega
    cases heq : thm3EtaRho mp mm rho doppler with
    | error e => simp [heq] at hok
    | ok er =>
      rcases er with ⟨eta, r⟩
      simp only [heq] at hok
      have ⟨heta0, hr0⟩ : 0 < eta ∧ 0 ≤ r := by
        unfold thm3EtaRho at heq
        cases doppler
        · simp at heq; rcases heq with ⟨rfl, rfl⟩; exact ⟨by decide, by omega⟩
        · simp only [↓reduceIte] at heq
          cases ha : checkedAdd128 unit mm with
          | error e => simp [ha] at heq
          | ok ev =>
            simp only [ha, Except.ok.injEq, Prod.mk.injEq] at heq
            rcases heq with ⟨rfl, rfl⟩
            obtain ⟨rfl, _⟩ := checkedAdd128_eq_ok ha
            have het : 0 < unit + mm := by simp only [unit]; omega
            have hnum : 0 ≤ (unit - mp) * rho := Int.mul_nonneg (by omega) (by omega)
            exact ⟨het, Int.tdiv_nonneg hnum (by omega)⟩
      cases hn : thm3Num mp r with
      | error e => simp [hn] at hok
      | ok num =>
        simp only [hn] at hok
        cases hgl : checkedMul128 gamma lam with
        | error e => simp [hgl] at hok
        | ok dgl =>
          simp only [hgl] at hok
          cases hd : checkedMul128 eta dgl with
          | error e => simp [hd] at hok
          | ok denom =>
            simp only [hd] at hok
            obtain ⟨rfl, _⟩ := narrow_eq_ok hok
            obtain ⟨rfl, _⟩ := checkedMul128_eq_ok hgl
            obtain ⟨rfl, _⟩ := checkedMul128_eq_ok hd
            obtain ⟨hnum0, _⟩ := thm3Num_nonneg_and_monotone hmp hr0 (Int.le_refl r) hn hn
            have hdgl0 : 0 < gamma * lam := Int.mul_pos hgam0 hlam0
            have hden0 : 0 < eta * (gamma * lam) := Int.mul_pos heta0 hdgl0
            exact Int.tdiv_nonneg hnum0 (by omega)

end Stochology.MathVital
