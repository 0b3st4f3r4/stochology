import Stochology.Basic
import Stochology.MathEpistemicTypes

namespace Stochology

structure Interval where
  lo : Int
  hi : Int
  deriving DecidableEq, Repr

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
  · simp only [hpos, ↓reduceIte, Bind.bind, Except.bind] at h
    cases hm : checkedMul128 width scaleExcess with
    | error _ => simp [hm] at h
    | ok num =>
      simp only [hm] at h
      have hnum : num = width * scaleExcess := by
        unfold checkedMul128 at hm; split at hm <;> simp_all
      cases ha : checkedAdd128 num (2 * UNIT - 1) with
      | error _ => simp [ha] at h
      | ok adj =>
        simp only [ha] at h
        have hadj : adj = num + (2 * UNIT - 1) := by
          unfold checkedAdd128 at ha; split at ha <;> simp_all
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
    simp only [hdom, Bool.false_eq_true, ↓reduceIte, Bind.bind, Except.bind] at h
    cases hrc : integerRootCeil (deff * UNIT) with
    | error _ => simp [hrc] at h
    | ok sd =>
      simp only [hrc] at h
      obtain ⟨hsd0, hsd2⟩ := integerRootCeil_spec hrc
      have hsd_ge : UNIT ≤ sd :=
        le_of_sq_le (by decide) hsd0 (Int.le_trans (Int.mul_le_mul_of_nonneg_right hdeff (by decide)) hsd2)
      cases hdhe : calcDeffHalfExpand (raw.hi - raw.lo) (sd - UNIT) with
      | error _ => simp [hdhe] at h
      | ok dhe =>
        simp only [hdhe] at h
        have hdhe_nn : 0 ≤ dhe := calcDeffHalfExpand_nonneg (by omega) (by omega) hdhe
        cases hex : narrow64 (mb + clm + dhe) with
        | error _ => simp [hex] at h
        | ok extra =>
          simp only [hex] at h
          have hex_eq : extra = mb + clm + dhe := by
            unfold narrow64 at hex; split at hex <;> simp_all
          cases hlo : checkedSub64 raw.lo extra with
          | error _ => simp [hlo] at h
          | ok lo =>
            simp only [hlo] at h
            cases hhi : checkedAdd64 raw.hi extra with
            | error _ => simp [hhi] at h
            | ok hi =>
              simp only [hhi] at h
              have hlo_eq : lo = raw.lo - extra := by
                unfold checkedSub64 narrow64 at hlo; split at hlo <;> simp_all
              have hhi_eq : hi = raw.hi + extra := by
                unfold checkedAdd64 narrow64 at hhi; split at hhi <;> simp_all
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

end Stochology
