import Stochology.Basic
import Stochology.MathEpistemicTypes

namespace Stochology

structure Nonresponse where
  rho : Int
  sigma : Int
  responseFraction : Int
  deriving DecidableEq, Repr

def Nonresponse.Valid (p : Nonresponse) : Prop :=
  -UNIT ≤ p.rho ∧ p.rho ≤ UNIT ∧ 0 ≤ p.sigma ∧ p.sigma ≤ SIGMA_CAP ∧
    0 < p.responseFraction ∧ p.responseFraction ≤ UNIT

def Nonresponse.new (rho sigma responseFraction : Int) : Except OperatorError Nonresponse :=
  if rho < -UNIT || rho > UNIT then .error (.outOfRange "rho outside [-1, 1]")
  else if sigma < 0 then .error (.outOfRange "negative sigma")
  else if sigma > SIGMA_CAP then .error (.outOfRange "sigma above the declared cap")
  else if responseFraction ≤ 0 || responseFraction > UNIT then
    .error (.outOfRange "response fraction outside (0, 1]")
  else .ok ⟨rho, sigma, responseFraction⟩

def Nonresponse.ignorable (p : Nonresponse) : Bool := p.rho == 0

theorem nonresponse_new_valid {rho sigma f : Int} {p : Nonresponse}
    (h : Nonresponse.new rho sigma f = .ok p) : p.Valid := by
  unfold Nonresponse.new at h
  split at h
  · contradiction
  · split at h
    · contradiction
    · split at h
      · contradiction
      · split at h
        · contradiction
        · rename_i h1 h2 h3 h4
          injection h with hp; subst hp
          have h1' : -UNIT ≤ rho ∧ rho ≤ UNIT := by
            simp only [Bool.or_eq_true, decide_eq_true_eq] at h1; omega
          have h4' : 0 < f ∧ f ≤ UNIT := by
            simp only [Bool.or_eq_true, decide_eq_true_eq] at h4; omega
          exact ⟨h1'.1, h1'.2, by dsimp; omega, by dsimp; omega, h4'.1, h4'.2⟩

def dataDefectIndex (p : Nonresponse) : Except OperatorError Int :=
  narrowOp (Int.tdiv (p.rho * p.rho) UNIT)

def prodOp128 (acc : Int) : List Int → Except OperatorError Int
  | [] => .ok acc
  | x :: xs => do
    let next ← checkedMulOp128 acc x
    prodOp128 next xs

def mengBiasSquared (p : Nonresponse) : Except OperatorError Int := do
  let num ← prodOp128 1 [p.rho, p.rho, p.sigma, p.sigma, UNIT - p.responseFraction]
  let den ← prodOp128 1 [UNIT, UNIT, p.responseFraction]
  if num < 0 || den ≤ 0 then .error (.outOfRange "a square cannot be negative")
  else
    let q := Int.tdiv num den
    if q < 0 then .error (.outOfRange "a square cannot be negative")
    else narrowOp q

def mengBias (p : Nonresponse) : Except OperatorError Int := do
  let b2 ← mengBiasSquared p
  integerRootI64 b2

def signedBias (p : Nonresponse) : Except OperatorError Int := do
  let mag ← mengBias p
  .ok (if p.rho < 0 then -mag else mag)

def correctedLevel (respondentLevel : Int) (p : Nonresponse) : Except OperatorError Int := do
  let sb ← signedBias p
  checkedSubOp64 respondentLevel sb

theorem dataDefectIndex_bounds {p : Nonresponse} (hv : p.Valid) :
    ∃ d, dataDefectIndex p = .ok d ∧ 0 ≤ d ∧ d ≤ UNIT := by
  rcases hv with ⟨hr1, hr2, _⟩
  have hnn : 0 ≤ p.rho * p.rho := by
    rcases Int.le_total 0 p.rho with hp | hn
    · exact Int.mul_nonneg hp hp
    · exact Int.mul_nonneg_of_nonpos_of_nonpos hn hn
  have hsq : p.rho * p.rho ≤ UNIT * UNIT := by
    have h_abs : Int.natAbs p.rho ≤ UNIT.toNat := by omega
    have h_le : (Int.natAbs p.rho : Int) * (Int.natAbs p.rho : Int) ≤ UNIT * UNIT :=
      sq_le_of_le (Int.natCast_nonneg _) (by omega)
    have h_nat : p.rho * p.rho = (Int.natAbs p.rho : Int) * (Int.natAbs p.rho : Int) := by
      have hsq' : p.rho * p.rho = ↑(p.rho.natAbs * p.rho.natAbs) := by
        rw [← Int.natAbs_mul_self]
      rw [hsq', Int.natCast_mul]
    omega
  have hu : 0 < UNIT := by decide
  have hd_nn : 0 ≤ Int.tdiv (p.rho * p.rho) UNIT := Int.tdiv_nonneg hnn (by omega)
  have hd_le : Int.tdiv (p.rho * p.rho) UNIT ≤ UNIT := by
    rw [Int.tdiv_eq_ediv_of_nonneg hnn]
    exact Int.ediv_le_of_le_mul hu (by omega)
  have hi64 : inI64 (Int.tdiv (p.rho * p.rho) UNIT) = true := by
    simp only [inI64, Bool.and_eq_true, decide_eq_true_eq]
    have : i64Min ≤ 0 := by decide
    have : UNIT ≤ i64Max := by decide
    omega
  exact ⟨Int.tdiv (p.rho * p.rho) UNIT, by simp [dataDefectIndex, narrowOp, hi64], hd_nn, hd_le⟩

theorem dataDefectIndex_rho_zero {p : Nonresponse} (hz : p.rho = 0) :
    dataDefectIndex p = .ok 0 := by
  simp [dataDefectIndex, hz, narrowOp, show inI64 0 = true by decide]

theorem mengBiasSquared_nonneg {p : Nonresponse} {b2 : Int}
    (h : mengBiasSquared p = .ok b2) : 0 ≤ b2 := by
  unfold mengBiasSquared at h
  simp only [Bind.bind, Except.bind] at h
  cases hnum : prodOp128 1 [p.rho, p.rho, p.sigma, p.sigma, UNIT - p.responseFraction] with
  | error _ => simp [hnum] at h
  | ok num =>
    simp only [hnum] at h
    cases hden : prodOp128 1 [UNIT, UNIT, p.responseFraction] with
    | error _ => simp [hden] at h
    | ok den =>
      simp only [hden] at h
      split at h
      · contradiction
      · split at h
        · contradiction
        · obtain ⟨hb, _⟩ := narrowOp_eq h
          omega

private theorem prodOp128_den_eq {f : Int} (hf1 : 0 < f) (hf2 : f ≤ UNIT) :
    prodOp128 1 [UNIT, UNIT, f] = .ok (UNIT * UNIT * f) := by
  have h1 : inI128 UNIT = true := by decide
  have h2 : inI128 (UNIT * UNIT) = true := by decide
  have h3 : inI128 (UNIT * UNIT * f) = true := by
    simp only [inI128, Bool.and_eq_true, decide_eq_true_eq]
    have hnn : 0 ≤ UNIT * UNIT * f := Int.mul_nonneg (by decide) (by omega)
    have hup : UNIT * UNIT * f ≤ UNIT * UNIT * UNIT :=
      Int.mul_le_mul_of_nonneg_left hf2 (by decide)
    have : i128Min ≤ 0 := by decide
    have : UNIT * UNIT * UNIT ≤ i128Max := by decide
    omega
  simp [prodOp128, checkedMulOp128, h1, h2, h3, Bind.bind, Except.bind]

theorem mengBiasSquared_rho_zero {p : Nonresponse} (hv : p.Valid) (hz : p.rho = 0) :
    mengBiasSquared p = .ok 0 := by
  rcases hv with ⟨_, _, _, _, hf1, hf2⟩
  have hnum : prodOp128 1 [p.rho, p.rho, p.sigma, p.sigma, UNIT - p.responseFraction] = .ok 0 := by
    simp [prodOp128, hz, checkedMulOp128, show inI128 0 = true by decide, Bind.bind, Except.bind]
  have hden := prodOp128_den_eq hf1 hf2
  have hpos : 0 < UNIT * UNIT * p.responseFraction :=
    Int.mul_pos (by decide) hf1
  have hnot_pos : ¬(UNIT * UNIT * p.responseFraction ≤ 0) := by omega
  simp [mengBiasSquared, hnum, hden, hnot_pos, narrowOp, show inI64 0 = true by decide,
    Bind.bind, Except.bind]

theorem mengBias_spec {p : Nonresponse} {b : Int} (h : mengBias p = .ok b) :
    ∃ b2, mengBiasSquared p = .ok b2 ∧ 0 ≤ b ∧ b * b ≤ b2 ∧ b2 < (b + 1) * (b + 1) := by
  unfold mengBias at h
  simp only [Bind.bind, Except.bind] at h
  cases hb2 : mengBiasSquared p with
  | error _ => simp [hb2] at h
  | ok b2 =>
    simp only [hb2] at h
    unfold integerRootI64 at h
    have hnn : 0 ≤ b2 := mengBiasSquared_nonneg hb2
    have hnot : ¬(b2 < 0) := by omega
    simp only [hnot, ↓reduceIte] at h
    cases hr : integerRoot b2 with
    | error e => simp [hr] at h; cases e <;> simp at h
    | ok r =>
      simp only [hr] at h
      obtain ⟨hb, _⟩ := narrowOp_eq h
      obtain ⟨hr0, h1, h2⟩ := integerRoot_spec hr
      subst hb
      exact ⟨b2, rfl, hr0, h1, h2⟩

theorem mengBias_rho_zero {p : Nonresponse} (hv : p.Valid) (hz : p.rho = 0) :
    mengBias p = .ok 0 := by
  have hsq : (Nat.sqrt 0 : Int) = 0 := by decide
  simp [mengBias, mengBiasSquared_rho_zero hv hz, integerRootI64, integerRoot,
    hsq, narrowOp, show inI64 0 = true by decide, Bind.bind, Except.bind]

theorem signedBias_rho_zero {p : Nonresponse} (hv : p.Valid) (hz : p.rho = 0) :
    signedBias p = .ok 0 := by
  simp [signedBias, mengBias_rho_zero hv hz, hz, Bind.bind, Except.bind]

theorem correctedLevel_rho_zero {lvl : Int} {p : Nonresponse}
    (hv : p.Valid) (hz : p.rho = 0) (hi : inI64 lvl = true) :
    correctedLevel lvl p = .ok lvl := by
  simp [correctedLevel, signedBias_rho_zero hv hz, checkedSubOp64, narrowOp, hi,
    Bind.bind, Except.bind]

theorem signedBias_sign {p : Nonresponse} {sb : Int} (h : signedBias p = .ok sb) :
    (0 ≤ p.rho → 0 ≤ sb) ∧ (p.rho < 0 → sb ≤ 0) := by
  unfold signedBias at h
  simp only [Bind.bind, Except.bind] at h
  cases hm : mengBias p with
  | error _ => simp [hm] at h
  | ok mag =>
    simp only [hm, Except.ok.injEq] at h
    obtain ⟨_, _, hmag, _, _⟩ := mengBias_spec hm
    split at h <;> subst h <;> constructor <;> intro <;> omega

end Stochology
