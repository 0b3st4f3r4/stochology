import Stochology.MathVitalDefs

namespace Stochology.MathVital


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

theorem integerRoot_monotone {x1 x2 r1 r2 : Int} (hle : x1 ≤ x2)
    (h1 : integerRoot x1 = .ok r1) (h2 : integerRoot x2 = .ok r2) : r1 ≤ r2 := by
  obtain ⟨hr1_0, hr1_le, _⟩ := integerRoot_spec h1
  obtain ⟨hr2_0, _, hr2_lt⟩ := integerRoot_spec h2
  exact Classical.byContradiction fun hgt => by
    have hsq := sq_le_of_le (by omega) (show r2 + 1 ≤ r1 by omega)
    omega

def lyapunovHorizonScaled (lnRatioScaled lambda1Scaled : Int) : Except MathError Int :=
  if lnRatioScaled < 0 || lambda1Scaled ≤ 0 then .error (.invalidDomain "invalid lyapunov horizon domain")
  else narrow64 (Int.tdiv (lnRatioScaled * unit) lambda1Scaled)

theorem lyapunovHorizonScaled_nonneg {ln lam h : Int}
    (hok : lyapunovHorizonScaled ln lam = .ok h) : 0 ≤ h := by
  unfold lyapunovHorizonScaled at hok
  by_cases hdom : (ln < 0 || lam ≤ 0) = true
  · simp [hdom] at hok
  · simp only [hdom, Bool.false_eq_true, ↓reduceIte] at hok
    obtain ⟨rfl, _⟩ := narrow64_eq hok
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
    obtain ⟨rfl, _⟩ := narrow64_eq hok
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
  if degI < 0 || degJ < 0 || uniformBudget ≤ 0 then .error (.invalidDomain "invalid utilization domain")
  else
    match checkedMul128 (degI + degJ) unit with
    | .error e => .error e
    | .ok num =>
      match divCeilPosDen num uniformBudget with
      | .error e => .error e
      | .ok q => narrow64 q

theorem divCeilPosDen_nonneg_bounds {num den q : Int}
    (hnum : 0 ≤ num) (hden : 0 < den) (hq : divCeilPosDen num den = .ok q) :
    num ≤ q * den ∧ (q - 1) * den < num ∧ 0 ≤ q := by
  unfold divCeilPosDen at hq
  have hnd : ¬(den ≤ 0) := by omega
  simp only [hnd, ↓reduceIte, hnum] at hq
  obtain ⟨adj, hadj, hq'⟩ := except_bind_eq_ok hq
  obtain rfl := checkedAdd128_eq hadj
  injection hq' with hq_eq
  subst hq_eq
  have hadj_eq : num + (den - 1) = num + den - 1 := by omega
  rw [hadj_eq, Int.tdiv_eq_ediv_of_nonneg (by omega)]
  have hdiv := Int.ediv_mul_add_emod (num + den - 1) den
  have hm1 := Int.emod_nonneg (num + den - 1) (Int.ne_of_gt hden)
  have hm2 := Int.emod_lt_of_pos (num + den - 1) hden
  have hsub : (((num + den - 1) / den) - 1) * den = ((num + den - 1) / den) * den - den := by
    rw [Int.sub_mul, Int.one_mul]
  have hnonneg : 0 ≤ (num + den - 1) / den := Int.ediv_nonneg (by omega) (by omega)
  omega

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
      obtain rfl := checkedMul128_eq hm
      cases hd : divCeilPosDen ((di + dj) * unit) bud with
      | error e => simp [hd] at hok
      | ok q =>
        simp only [hd] at hok
        obtain ⟨rfl, _⟩ := narrow64_eq hok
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


def thm3Num (muPlus rhoEff : Int) : Except MathError Int :=
  let innerTerm := Int.tdiv (2 * (unit - muPlus) * rhoEff * unit) (unit + rhoEff)
  let innerSq := Int.tdiv (muPlus * muPlus) 4 + innerTerm
  match integerRoot innerSq with
  | .error e => .error e
  | .ok innerRoot =>
    let radicandU := unit - Int.tdiv (muPlus + 1) 2 + innerRoot
    match integerRoot (radicandU * unit) with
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
    .error (.invalidDomain "invalid thm3 domain")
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
          | .ok denom => narrow64 (Int.tdiv num denom)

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
  cases hir1 : integerRoot (Int.tdiv (mp * mp) 4 + Int.tdiv (2 * (unit - mp) * r1 * unit) (unit + r1)) with
  | error e => simp [hir1] at hn1
  | ok ir1 =>
    simp only [hir1] at hn1
    cases hir2 : integerRoot (Int.tdiv (mp * mp) 4 + Int.tdiv (2 * (unit - mp) * r2 * unit) (unit + r2)) with
    | error e => simp [hir2] at hn2
    | ok ir2 =>
      simp only [hir2] at hn2
      cases hnu1 : integerRoot ((unit - Int.tdiv (mp + 1) 2 + ir1) * unit) with
      | error e => simp [hnu1] at hn1
      | ok nu1 =>
        simp only [hnu1, Except.ok.injEq] at hn1
        cases hnu2 : integerRoot ((unit - Int.tdiv (mp + 1) 2 + ir2) * unit) with
        | error e => simp [hnu2] at hn2
        | ok nu2 =>
          simp only [hnu2, Except.ok.injEq] at hn2
          have ha1 : 0 ≤ 2 * (unit - mp) * r1 * unit :=
            Int.mul_nonneg (Int.mul_nonneg (by omega) hr1) (by decide)
          have ha2 : 0 ≤ 2 * (unit - mp) * r2 * unit :=
            Int.mul_nonneg (Int.mul_nonneg (by omega) (by omega)) (by decide)
          have hb1 : 0 < unit + r1 := by simp only [unit, UNIT, scale]; omega
          have hb2 : 0 < unit + r2 := by simp only [unit, UNIT, scale]; omega
          have hterm := tdiv_le_tdiv_of_mul_le ha1 ha2 hb1 hb2 (thm3_inner_mul_le hmp hle)
          have hir_le := integerRoot_monotone (by omega) hir1 hir2
          have hrad : (unit - Int.tdiv (mp + 1) 2 + ir1) * unit ≤
              (unit - Int.tdiv (mp + 1) 2 + ir2) * unit :=
            Int.mul_le_mul_of_nonneg_right (by omega) (by decide)
          have hnu_le := integerRoot_monotone hrad hnu1 hnu2
          obtain ⟨hnu1_0, _, _⟩ := integerRoot_spec hnu1
          have h0 : 0 ≤ nu1 * unit * unit * unit :=
            Int.mul_nonneg (Int.mul_nonneg (Int.mul_nonneg hnu1_0 (by decide)) (by decide))
              (by decide)
          have hle_n : nu1 * unit * unit * unit ≤ nu2 * unit * unit * unit :=
            Int.mul_le_mul_of_nonneg_right
              (Int.mul_le_mul_of_nonneg_right
                (Int.mul_le_mul_of_nonneg_right hnu_le (by decide)) (by decide)) (by decide)
          subst hn1; subst hn2
          exact ⟨h0, hle_n⟩

private theorem thm3MaxDelay_unpack {mp mm rho gamma lam : Int} {doppler : Bool} {d : Int}
    (hok : thm3MaxDelay mp mm rho gamma lam doppler = .ok d) :
    0 ≤ mp ∧ mp < unit ∧ 0 ≤ mm ∧ 1 ≤ rho ∧ rho ≤ unit ∧ 0 < gamma ∧ 0 < lam ∧
    ∃ eta r num dgl denom,
      thm3EtaRho mp mm rho doppler = .ok (eta, r) ∧
      thm3Num mp r = .ok num ∧
      checkedMul128 gamma lam = .ok dgl ∧
      checkedMul128 eta dgl = .ok denom ∧
      d = Int.tdiv num denom := by
  unfold thm3MaxDelay at hok
  by_cases hdom : (mp < 0 || unit ≤ mp || mm < 0 ||
      rho < 1 || unit < rho || gamma ≤ 0 || lam ≤ 0) = true
  · simp [hdom] at hok
  · simp only [hdom, Bool.false_eq_true, ↓reduceIte] at hok
    simp only [Bool.or_eq_true, decide_eq_true_eq] at hdom
    split at hok <;> try contradiction
    rename_i eta r heq
    split at hok <;> try contradiction
    rename_i num hn
    split at hok <;> try contradiction
    rename_i dgl hgl
    split at hok <;> try contradiction
    rename_i denom hd
    obtain ⟨rfl, _⟩ := narrow64_eq hok
    exact ⟨by omega, by omega, by omega, by omega, by omega, by omega, by omega,
      eta, r, num, dgl, denom, heq, hn, hgl, hd, rfl⟩

theorem thm3MaxDelay_nonneg {mp mm rho gamma lam : Int} {doppler : Bool} {d : Int}
    (hok : thm3MaxDelay mp mm rho gamma lam doppler = .ok d) : 0 ≤ d := by
  obtain ⟨_, hmp, hmm0, hrho1, _, hgam0, hlam0, eta, r, num, dgl, denom,
    heq, hn, hgl, hd, rfl⟩ := thm3MaxDelay_unpack hok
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
        obtain rfl := checkedAdd128_eq ha
        have het : 0 < unit + mm := by simp only [unit, UNIT, scale]; omega
        have hnum : 0 ≤ (unit - mp) * rho := Int.mul_nonneg (by omega) (by omega)
        exact ⟨het, Int.tdiv_nonneg hnum (by omega)⟩
  obtain rfl := checkedMul128_eq hgl
  obtain rfl := checkedMul128_eq hd
  obtain ⟨hnum0, _⟩ := thm3Num_nonneg_and_monotone hmp hr0 (Int.le_refl r) hn hn
  have hdgl0 : 0 < gamma * lam := Int.mul_pos hgam0 hlam0
  have hden0 : 0 < eta * (gamma * lam) := Int.mul_pos heta0 hdgl0
  exact Int.tdiv_nonneg hnum0 (by omega)

private theorem thm3_step_monotone {mp gamma lam eta1 eta2 r1 r2 num1 num2 dgl denom1 denom2 : Int}
    (hmp : mp < unit) (hgam : 0 < gamma) (hlam : 0 < lam)
    (heta2 : 0 < eta2) (heta : eta2 ≤ eta1) (hr1 : 0 ≤ r1) (hr : r1 ≤ r2)
    (hn1 : thm3Num mp r1 = .ok num1) (hn2 : thm3Num mp r2 = .ok num2)
    (hgl : checkedMul128 gamma lam = .ok dgl)
    (hd1 : checkedMul128 eta1 dgl = .ok denom1) (hd2 : checkedMul128 eta2 dgl = .ok denom2) :
    Int.tdiv num1 denom1 ≤ Int.tdiv num2 denom2 := by
  obtain rfl := checkedMul128_eq hgl
  obtain rfl := checkedMul128_eq hd1
  obtain rfl := checkedMul128_eq hd2
  obtain ⟨hnum1_0, hnum_le⟩ := thm3Num_nonneg_and_monotone hmp hr1 hr hn1 hn2
  have hdgl : 0 < gamma * lam := Int.mul_pos hgam hlam
  have hden2 : 0 < eta2 * (gamma * lam) := Int.mul_pos heta2 hdgl
  have hden1 : 0 < eta1 * (gamma * lam) := Int.mul_pos (by omega) hdgl
  have hden_le : eta2 * (gamma * lam) ≤ eta1 * (gamma * lam) :=
    Int.mul_le_mul_of_nonneg_right heta (by omega)
  have hmul : num1 * (eta2 * (gamma * lam)) ≤ num2 * (eta1 * (gamma * lam)) :=
    Int.le_trans (Int.mul_le_mul_of_nonneg_right hnum_le (by omega))
      (Int.mul_le_mul_of_nonneg_left hden_le (by omega))
  exact tdiv_le_tdiv_of_mul_le hnum1_0 (by omega) hden1 hden2 hmul

theorem thm3MaxDelay_doppler_le_nodoppler {mp mm rho gamma lam dDop dNo : Int}
    (hdop : thm3MaxDelay mp mm rho gamma lam true = .ok dDop)
    (hno : thm3MaxDelay mp mm rho gamma lam false = .ok dNo) :
    dDop ≤ dNo := by
  obtain ⟨hmp0, hmp, hmm0, hrho1, _, hgam, hlam, eta1, r1, num1, dgl1, denom1,
    her1, hn1, hgl1, hd1, rfl⟩ := thm3MaxDelay_unpack hdop
  obtain ⟨_, _, _, _, _, _, _, eta2, r2, num2, dgl2, denom2,
    her2, hn2, hgl2, hd2, rfl⟩ := thm3MaxDelay_unpack hno
  unfold thm3EtaRho at her1 her2
  simp only [↓reduceIte] at her1
  simp only [Bool.false_eq_true, ↓reduceIte, Except.ok.injEq, Prod.mk.injEq] at her2
  rcases her2 with ⟨rfl, rfl⟩
  cases ha : checkedAdd128 unit mm with
  | error e => simp [ha] at her1
  | ok ev =>
    simp only [ha, Except.ok.injEq, Prod.mk.injEq] at her1
    rcases her1 with ⟨rfl, rfl⟩
    obtain rfl := checkedAdd128_eq ha
    have heta1 : 0 < unit + mm := by simp only [unit, UNIT, scale]; omega
    have hnum_r : 0 ≤ (unit - mp) * rho := Int.mul_nonneg (by omega) (by omega)
    have hr1_0 : 0 ≤ Int.tdiv ((unit - mp) * rho) (unit + mm) := Int.tdiv_nonneg hnum_r (by omega)
    have hmul : ((unit - mp) * rho) * 1 ≤ rho * (unit + mm) := by
      have h1 : (unit - mp) * rho ≤ unit * rho :=
        Int.mul_le_mul_of_nonneg_right (by omega) (by omega)
      have h2 : unit * rho ≤ (unit + mm) * rho :=
        Int.mul_le_mul_of_nonneg_right (by omega) (by omega)
      rw [Int.mul_one, Int.mul_comm rho (unit + mm)]
      omega
    have hr_le : Int.tdiv ((unit - mp) * rho) (unit + mm) ≤ rho := by
      simpa using tdiv_le_tdiv_of_mul_le hnum_r (by omega) heta1 (by decide) hmul
    have hdgl_eq : dgl1 = dgl2 := by
      have := hgl1.symm.trans hgl2; cases this; rfl
    subst hdgl_eq
    exact thm3_step_monotone hmp hgam hlam (by decide) (by simp only [unit, UNIT, scale]; omega)
      hr1_0 hr_le hn1 hn2 hgl1 hd1 hd2

theorem thm3MaxDelay_doppler_antitone_muMinus {mp mm1 mm2 rho gamma lam d1 d2 : Int}
    (hle : mm1 ≤ mm2)
    (h1 : thm3MaxDelay mp mm1 rho gamma lam true = .ok d1)
    (h2 : thm3MaxDelay mp mm2 rho gamma lam true = .ok d2) :
    d2 ≤ d1 := by
  obtain ⟨hmp0, hmp, hmm1_0, hrho1, _, hgam, hlam, eta1, r1, num1, dgl1, denom1,
    her1, hn1, hgl1, hd1, rfl⟩ := thm3MaxDelay_unpack h1
  obtain ⟨_, _, hmm2_0, _, _, _, _, eta2, r2, num2, dgl2, denom2,
    her2, hn2, hgl2, hd2, rfl⟩ := thm3MaxDelay_unpack h2
  unfold thm3EtaRho at her1 her2
  simp only [↓reduceIte] at her1 her2
  cases ha1 : checkedAdd128 unit mm1 with
  | error e => simp [ha1] at her1
  | ok ev1 =>
    simp only [ha1, Except.ok.injEq, Prod.mk.injEq] at her1
    rcases her1 with ⟨rfl, rfl⟩
    obtain rfl := checkedAdd128_eq ha1
    cases ha2 : checkedAdd128 unit mm2 with
    | error e => simp [ha2] at her2
    | ok ev2 =>
      simp only [ha2, Except.ok.injEq, Prod.mk.injEq] at her2
      rcases her2 with ⟨rfl, rfl⟩
      obtain rfl := checkedAdd128_eq ha2
      have heta1 : 0 < unit + mm1 := by simp only [unit, UNIT, scale]; omega
      have heta2 : 0 < unit + mm2 := by simp only [unit, UNIT, scale]; omega
      have hnum_r : 0 ≤ (unit - mp) * rho := Int.mul_nonneg (by omega) (by omega)
      have hr2_0 : 0 ≤ Int.tdiv ((unit - mp) * rho) (unit + mm2) :=
        Int.tdiv_nonneg hnum_r (by omega)
      have hmul : ((unit - mp) * rho) * (unit + mm1) ≤ ((unit - mp) * rho) * (unit + mm2) :=
        Int.mul_le_mul_of_nonneg_left (by omega) hnum_r
      have hr_le : Int.tdiv ((unit - mp) * rho) (unit + mm2) ≤
          Int.tdiv ((unit - mp) * rho) (unit + mm1) :=
        tdiv_le_tdiv_of_mul_le hnum_r hnum_r heta2 heta1 hmul
      have hdgl_eq : dgl1 = dgl2 := by
        have := hgl1.symm.trans hgl2; cases this; rfl
      subst hdgl_eq
      exact thm3_step_monotone hmp hgam hlam heta1 (by omega) hr2_0 hr_le hn2 hn1 hgl1 hd2 hd1

theorem andersonMorleyUtilization_exact_unit {di dj bud u : Int}
    (heq : di + dj = bud) (hok : andersonMorleyUtilization di dj bud = .ok u) :
    u = unit := by
  have h1 := andersonMorleyUtilization_safe_le_unit (by omega) hok
  obtain ⟨_, _, hbud, hceil, _, _⟩ := andersonMorleyUtilization_ceil_bounds hok
  have h2 : bud * unit ≤ u * bud := by simpa [heq] using hceil
  have h3 : unit ≤ u := Int.le_of_mul_le_mul_right (by rw [Int.mul_comm unit bud]; exact h2) hbud
  omega

theorem lyapunovHorizonScaled_monotone_ln {ln1 ln2 lam h1 h2 : Int}
    (hle : ln1 ≤ ln2) (hok1 : lyapunovHorizonScaled ln1 lam = .ok h1)
    (hok2 : lyapunovHorizonScaled ln2 lam = .ok h2) : h1 ≤ h2 := by
  obtain ⟨hln1, hlam, hb1, _⟩ := lyapunovHorizonScaled_floor_bounds hok1
  obtain ⟨_, _, _, hb2⟩ := lyapunovHorizonScaled_floor_bounds hok2
  have hmul : h1 * lam ≤ ln2 * unit :=
    Int.le_trans hb1 (Int.mul_le_mul_of_nonneg_right hle (by decide))
  have hlt : h1 * lam < (h2 + 1) * lam := Int.lt_of_le_of_lt hmul hb2
  have hlt2 : h1 < h2 + 1 := Int.lt_of_mul_lt_mul_right hlt (by omega)
  omega

end Stochology.MathVital
