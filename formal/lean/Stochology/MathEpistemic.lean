import Stochology.MathEpistemicDeff
import Stochology.MathEpistemicMoulton

namespace Stochology

/-- Declared non-response parameter tuple `(rho, sigma, responseFraction)`.
    On census (`responseFraction = UNIT`) or constant-outcome (`sigma = 0`) inputs,
    finite-roster correlation is `0/0` undefined and `rho` acts only as an ignored
    placeholder for the zero mean-shift in `mengBias` and `correctedLevel`. -/
structure Nonresponse where
  rho : Int
  sigma : Int
  responseFraction : Int
  deriving DecidableEq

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

def Nonresponse.hasZeroDefectCorrelation (p : Nonresponse) : Bool := p.rho == 0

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

/-- Fixed-point data-defect index `ρ^2 / UNIT`, truncated toward zero (`Int.tdiv`)
to mirror `crates/stoch-math/src/epistemic.rs`. -/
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
  obtain ⟨num, _, h⟩ := except_bind_eq_ok h
  obtain ⟨den, _, h⟩ := except_bind_eq_ok h
  dsimp only at h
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
  obtain ⟨b2, hb2, h⟩ := except_bind_eq_ok h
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
    exact ⟨b2, hb2, hr0, h1, h2⟩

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
  obtain ⟨mag, hm, h⟩ := except_bind_eq_ok h
  simp only [Except.ok.injEq] at h
  obtain ⟨_, _, hmag, _, _⟩ := mengBias_spec hm
  split at h <;> subst h <;> constructor <;> intro <;> omega

structure Interval where
  lo : Int
  hi : Int
  deriving DecidableEq

def Interval.new (lo hi : Int) : Except MathError Interval :=
  if lo > hi then .error (.invalidDomain "inverted interval")
  else .ok ⟨lo, hi⟩

def calcDeffHalfExpand (width scaleExcess : Int) : Except MathError Int :=
  if width > 0 && scaleExcess > 0 then do
    let num ← checkedMul128 width scaleExcess
    let den := 2 * UNIT
    let adj ← checkedAdd128 num (den - 1)
    .ok (Int.tdiv adj den)
  else .ok 0

theorem calcDeffHalfExpand_nonneg {width scaleExcess dhe : Int}
    (hw : 0 ≤ width) (hs : 0 ≤ scaleExcess)
    (h : calcDeffHalfExpand width scaleExcess = .ok dhe) : 0 ≤ dhe := by
  unfold calcDeffHalfExpand at h
  by_cases hpos : (width > 0 && scaleExcess > 0) = true
  · simp only [hpos, ↓reduceIte] at h
    obtain ⟨num, hm, h⟩ := except_bind_eq_ok h
    have hnum := checkedMul128_eq hm
    obtain ⟨adj, ha, h⟩ := except_bind_eq_ok h
    have hadj := checkedAdd128_eq ha
    injection h with heq; subst heq
    have hnn : 0 ≤ width * scaleExcess := Int.mul_nonneg hw hs
    have hadj_nn : 0 ≤ adj := by rw [hadj, hnum]; have hu : UNIT = 1000000 := rfl; omega
    exact Int.tdiv_nonneg hadj_nn (by decide)
  · simp only [hpos, Bool.false_eq_true, ↓reduceIte, Except.ok.injEq] at h
    omega

def widenBeforeSeal (raw : Interval) (mengBiasAbs deffTotal coreLossMargin : Int) :
    Except MathError Interval := do
  if raw.lo > raw.hi || mengBiasAbs < 0 || deffTotal < UNIT || coreLossMargin < 0 then
    .error (.invalidDomain "invalid epistemic discount parameters")
  else
    let width := raw.hi - raw.lo
    let sqrtDeff ← integerRootCeil (deffTotal * UNIT)
    let scaleExcess := sqrtDeff - UNIT
    let deffHalfExpand ← calcDeffHalfExpand width scaleExcess
    let extra ← narrow64 (mengBiasAbs + coreLossMargin + deffHalfExpand)
    let lo ← checkedSub64 raw.lo extra
    let hi ← checkedAdd64 raw.hi extra
    Interval.new lo hi

private theorem widenBeforeSeal_extra {raw : Interval} {mb deff clm : Int} {w : Interval}
    (h : widenBeforeSeal raw mb deff clm = .ok w) :
    ∃ extra : Int, 0 ≤ extra ∧ w.lo = raw.lo - extra ∧ w.hi = raw.hi + extra ∧ raw.lo ≤ raw.hi := by
  unfold widenBeforeSeal at h
  by_cases hdom : (raw.lo > raw.hi || mb < 0 || deff < UNIT || clm < 0) = true
  · simp [hdom] at h
  · have hdom' : raw.lo ≤ raw.hi ∧ 0 ≤ mb ∧ UNIT ≤ deff ∧ 0 ≤ clm := by
      simp only [Bool.or_eq_true, decide_eq_true_eq] at hdom; omega
    rcases hdom' with ⟨hinv, hmb, hdeff, hclm⟩
    simp only [hdom, Bool.false_eq_true, ↓reduceIte] at h
    obtain ⟨sd, hrc, h⟩ := except_bind_eq_ok h
    obtain ⟨hsd0, hsd2⟩ := integerRootCeil_spec hrc
    have hsd_ge : UNIT ≤ sd :=
      le_of_sq_le (by decide) hsd0 (Int.le_trans (Int.mul_le_mul_of_nonneg_right hdeff (by decide)) hsd2)
    obtain ⟨dhe, hdhe, h⟩ := except_bind_eq_ok h
    have hdhe_nn : 0 ≤ dhe := calcDeffHalfExpand_nonneg (by omega) (by omega) hdhe
    obtain ⟨extra, hex, h⟩ := except_bind_eq_ok h
    obtain ⟨hex_eq, _⟩ := narrow64_eq hex
    obtain ⟨lo, hlo, h⟩ := except_bind_eq_ok h
    obtain ⟨hi, hhi, h⟩ := except_bind_eq_ok h
    obtain ⟨hlo_eq, _⟩ := narrow64_eq hlo
    obtain ⟨hhi_eq, _⟩ := narrow64_eq hhi
    unfold Interval.new at h
    split at h
    · contradiction
    · injection h with hw; subst hw
      exact ⟨extra, by omega, hlo_eq, hhi_eq, hinv⟩

theorem widenBeforeSeal_containment {raw w : Interval} {mb deff clm : Int}
    (h : widenBeforeSeal raw mb deff clm = .ok w) :
    w.lo ≤ raw.lo ∧ raw.hi ≤ w.hi ∧ w.lo ≤ w.hi := by
  obtain ⟨extra, hex, hlo, hhi, hinv⟩ := widenBeforeSeal_extra h
  omega

theorem widenBeforeSeal_midpoint {raw w : Interval} {mb deff clm : Int}
    (h : widenBeforeSeal raw mb deff clm = .ok w) :
    w.lo + w.hi = raw.lo + raw.hi := by
  obtain ⟨extra, _, hlo, hhi, _⟩ := widenBeforeSeal_extra h
  omega

theorem widenBeforeSeal_identity {raw : Interval}
    (hlo : inI64 raw.lo = true) (hhi : inI64 raw.hi = true) (hinv : raw.lo ≤ raw.hi) :
    widenBeforeSeal raw 0 UNIT 0 = .ok raw := by
  have hroot : integerRoot (UNIT * UNIT) = .ok UNIT := by
    have hge : ¬(UNIT * UNIT < 0) := by decide
    have heq : Int.ofNat (Nat.sqrt (UNIT * UNIT).toNat) = UNIT :=
      integerRoot_unique (by decide) (by decide) (Int.le_refl _) (by decide)
        (by simp [integerRoot, hge])
    simpa [integerRoot, hge] using heq
  have hmul : checkedMul128 UNIT UNIT = .ok (UNIT * UNIT) := by
    simp [checkedMul128, show inI128 (UNIT * UNIT) = true by decide]
  have hrc : integerRootCeil (UNIT * UNIT) = .ok UNIT := by
    simp [integerRootCeil, hroot, hmul, Bind.bind, Except.bind]
  have hdhe : calcDeffHalfExpand (raw.hi - raw.lo) 0 = .ok 0 := by
    simp [calcDeffHalfExpand]
  have hnot1 : ¬(raw.lo > raw.hi) := by omega
  have hex : narrow64 0 = .ok 0 := rfl
  have hsub : checkedSub64 raw.lo 0 = .ok raw.lo := by simp [checkedSub64, narrow64, hlo]
  have hadd : checkedAdd64 raw.hi 0 = .ok raw.hi := by simp [checkedAdd64, narrow64, hhi]
  have hnew : Interval.new raw.lo raw.hi = .ok raw := by simp [Interval.new, hnot1]
  unfold widenBeforeSeal
  simp [hnot1, show ¬((0 : Int) < 0) by decide, show ¬(UNIT < UNIT) by decide,
    hrc, hdhe, hex, hsub, hadd, hnew, Bind.bind, Except.bind]

theorem widenBeforeSeal_domain_rejects (raw : Interval) (mb deff clm : Int)
    (hbad : raw.lo > raw.hi ∨ mb < 0 ∨ deff < UNIT ∨ clm < 0) :
    widenBeforeSeal raw mb deff clm = .error (.invalidDomain "invalid epistemic discount parameters") := by
  have hcond : (raw.lo > raw.hi || mb < 0 || deff < UNIT || clm < 0) = true := by
    simp only [Bool.or_eq_true, decide_eq_true_eq]; omega
  simp [widenBeforeSeal, hcond]


/-- Truncated fixed-point Chao1 algebraic plug-in estimator (`f1^2 / (2 * f2)` for `f2 > 0`,
    and `f1 * (f1 - 1) / 2` for `f2 == 0`), mirroring Rust `chao1_lower_bound`: truncation
    toward zero bounds only the exact arithmetic ratio from below and is **not** a realized
    sample lower bound on unseen units (legacy name preserved). -/
def chao1LowerBound (f1 f2 : Int) : Except MathError Int := do
  if f1 < 0 || f2 < 0 then .error (.invalidDomain "negative count")
  else if f1 == 0 then .ok 0
  else if f2 > 0 then
    let num0 ← checkedMul128 f1 f1
    let num ← checkedMul128 num0 UNIT
    let den ← checkedMul128 f2 2
    narrow64 (Int.tdiv num den)
  else
    let num0 ← checkedMul128 f1 (f1 - 1)
    let num ← checkedMul128 num0 UNIT
    narrow64 (Int.tdiv num 2)

/-- Truncated fixed-point Chao2 two-list incidence algebraic plug-in estimator
    (`f1^2 / (4 * m)` for `m > 0`, and `f1 * (f1 - 1) / 4` for `m == 0`), mirroring Rust
    `chao2_two_list_lower_bound`: truncation toward zero bounds only the exact arithmetic ratio
    from below and is **not** a realized sample lower bound on unseen units `n00` (e.g.,
    `(1, 0, 1)` returns `UNIT / 4 > 0` even when `n00 = 0`; legacy name preserved). -/
def chao2TwoListLowerBound (n10 n01 m : Int) : Except MathError Int := do
  if n10 < 0 || n01 < 0 || m < 0 then .error (.invalidDomain "negative count")
  else
    let f1 ← checkedAdd128 n10 n01
    if f1 == 0 then .ok 0
    else if m > 0 then
      let num0 ← checkedMul128 f1 f1
      let num ← checkedMul128 num0 UNIT
      let den ← checkedMul128 m 4
      narrow64 (Int.tdiv num den)
    else
      let num0 ← checkedMul128 f1 (f1 - 1)
      let num ← checkedMul128 num0 UNIT
      narrow64 (Int.tdiv num 4)

def lpUnseenScaled (n10 n01 m : Int) : Except MathError Int :=
  if n10 < 0 || n01 < 0 || m ≤ 0 then .error (.invalidDomain "invalid LP counts")
  else do
    let num0 ← checkedMul128 n10 n01
    let num ← checkedMul128 num0 UNIT
    narrow64 (Int.tdiv num m)

theorem chao1LowerBound_nonneg {f1 f2 r : Int} (h : chao1LowerBound f1 f2 = .ok r) : 0 ≤ r := by
  unfold chao1LowerBound at h
  by_cases hneg : (f1 < 0 || f2 < 0) = true
  · simp [hneg] at h
  · have hnn : 0 ≤ f1 ∧ 0 ≤ f2 := by simp only [Bool.or_eq_true, decide_eq_true_eq] at hneg; omega
    simp only [hneg, Bool.false_eq_true, ↓reduceIte] at h
    by_cases hf0 : (f1 == 0) = true
    · simp only [hf0, ↓reduceIte, Except.ok.injEq] at h; omega
    · simp only [hf0, Bool.false_eq_true, ↓reduceIte] at h
      have hf1_pos : 1 ≤ f1 := by simp only [beq_iff_eq] at hf0; omega
      by_cases hf2 : f2 > 0
      · simp only [hf2, ↓reduceIte] at h
        obtain ⟨n0, h0, h⟩ := except_bind_eq_ok h
        have hn0 := checkedMul128_eq h0
        obtain ⟨num, h1, h⟩ := except_bind_eq_ok h
        have hnum := checkedMul128_eq h1
        obtain ⟨den, hd, h⟩ := except_bind_eq_ok h
        have hden := checkedMul128_eq hd
        obtain ⟨hr, _⟩ := narrow64_eq h
        have : 0 ≤ num := by rw [hnum, hn0]; exact Int.mul_nonneg (Int.mul_nonneg (by omega) (by omega)) (by decide)
        rw [hr]; exact Int.tdiv_nonneg this (by omega)
      · simp only [hf2, ↓reduceIte] at h
        obtain ⟨n0, h0, h⟩ := except_bind_eq_ok h
        have hn0 := checkedMul128_eq h0
        obtain ⟨num, h1, h⟩ := except_bind_eq_ok h
        have hnum := checkedMul128_eq h1
        obtain ⟨hr, _⟩ := narrow64_eq h
        have : 0 ≤ num := by rw [hnum, hn0]; exact Int.mul_nonneg (Int.mul_nonneg (by omega) (by omega)) (by decide)
        rw [hr]; exact Int.tdiv_nonneg this (by decide)

theorem am_gm_int (a b : Int) : 4 * (a * b) ≤ (a + b) * (a + b) := by
  have hsq : 0 ≤ (a - b) * (a - b) := by
    rcases Int.le_total 0 (a - b) with h | h
    · exact Int.mul_nonneg h h
    · exact Int.mul_nonneg_of_nonpos_of_nonpos h h
  have hid : (a + b) * (a + b) - 4 * (a * b) = (a - b) * (a - b) := by
    rw [Int.add_mul, Int.mul_add, Int.mul_add, Int.sub_mul, Int.mul_sub, Int.mul_sub,
      Int.mul_comm b a]
    omega
  omega

theorem chao2_ge_lp_unseen {n10 n01 m c2 lp : Int}
    (hn10 : 0 ≤ n10) (hn01 : 0 ≤ n01) (hm : 0 < m)
    (hc : chao2TwoListLowerBound n10 n01 m = .ok c2)
    (hl : lpUnseenScaled n10 n01 m = .ok lp) : lp ≤ c2 := by
  have hdom1 : (n10 < 0 || n01 < 0 || m < 0) = false := by
    simp only [Bool.or_eq_false_iff, decide_eq_false_iff_not]; omega
  have hdom2 : (n10 < 0 || n01 < 0 || m ≤ 0) = false := by
    simp only [Bool.or_eq_false_iff, decide_eq_false_iff_not]; omega
  unfold chao2TwoListLowerBound at hc
  simp only [hdom1, Bool.false_eq_true, ↓reduceIte] at hc
  unfold lpUnseenScaled at hl
  simp only [hdom2, Bool.false_eq_true, ↓reduceIte] at hl
  obtain ⟨f1, hf1, hc⟩ := except_bind_eq_ok hc
  have hf1_eq := checkedAdd128_eq hf1
  obtain ⟨lp0, h0, hl⟩ := except_bind_eq_ok hl
  have hlp0 := checkedMul128_eq h0
  obtain ⟨lpNum, h1, hl⟩ := except_bind_eq_ok hl
  have hlpNum := checkedMul128_eq h1
  obtain ⟨hlp_eq, _⟩ := narrow64_eq hl
  by_cases hf0 : (f1 == 0) = true
  · simp only [hf0, ↓reduceIte, Except.ok.injEq] at hc
    have hzero : n10 = 0 ∧ n01 = 0 := by simp only [beq_iff_eq] at hf0; omega
    rw [hlp_eq, hlpNum, hlp0, hzero.1, hzero.2]; simp [← hc]
  · simp only [hf0, Bool.false_eq_true, ↓reduceIte, hm, ↓reduceIte] at hc
    obtain ⟨c0, hn0, hc⟩ := except_bind_eq_ok hc
    have hc0 := checkedMul128_eq hn0
    obtain ⟨cNum, hn1, hc⟩ := except_bind_eq_ok hc
    have hcNum := checkedMul128_eq hn1
    obtain ⟨cDen, hd, hc⟩ := except_bind_eq_ok hc
    have hcDen := checkedMul128_eq hd
    obtain ⟨hc_eq, _⟩ := narrow64_eq hc
    have ham := am_gm_int n10 n01
    have hmul := Int.mul_le_mul_of_nonneg_right ham (by decide : 0 ≤ UNIT)
    rw [Int.mul_assoc 4 (n10 * n01) UNIT] at hmul
    have hamu : 4 * (n10 * n01 * UNIT) ≤ f1 * f1 * UNIT := by rw [hf1_eq]; exact hmul
    have hlp_nn : 0 ≤ n10 * n01 * UNIT :=
      Int.mul_nonneg (Int.mul_nonneg hn10 hn01) (by decide)
    have hc_nn : 0 ≤ f1 * f1 * UNIT := by omega
    rw [hlp_eq, hlpNum, hlp0, hc_eq, hcNum, hc0, hcDen,
      Int.tdiv_eq_ediv_of_nonneg hlp_nn, Int.tdiv_eq_ediv_of_nonneg hc_nn]
    have hcancel : n10 * n01 * UNIT / m = 4 * (n10 * n01 * UNIT) / (4 * m) :=
      (Int.mul_ediv_mul_of_pos (n10 * n01 * UNIT) m (by decide : (0 : Int) < 4)).symm
    rw [hcancel, Int.mul_comm m 4]
    exact Int.ediv_le_ediv (by omega : 0 < 4 * m) hamu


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
  simp only [List.isEmpty, Bool.false_eq_true, ↓reduceIte, h1] at hc
  obtain ⟨c1, hc1, hc⟩ := except_bind_eq_ok hc
  obtain ⟨hc1_eq, _⟩ := narrowOp_eq hc1
  unfold composeDesignEffectsLoop at hc
  simp only [h2, ↓reduceIte] at hc
  obtain ⟨c2, hc2, hc⟩ := except_bind_eq_ok hc
  obtain ⟨hc2_eq, _⟩ := narrowOp_eq hc2
  simp only [composeDesignEffectsLoop, Except.ok.injEq] at hc
  unfold designEffectProductBound designEffectProductBoundLoop at hp
  simp only [List.isEmpty, Bool.false_eq_true, ↓reduceIte, h1] at hp
  obtain ⟨p1, hp1, hp⟩ := except_bind_eq_ok hp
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
    simp only [h2, ↓reduceIte] at hp
    obtain ⟨p2, hp2, hp⟩ := except_bind_eq_ok hp
    rw [checkedMulOp128_eq hp2] at hp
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
