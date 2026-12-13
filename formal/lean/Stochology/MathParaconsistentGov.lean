import Stochology.Basic

namespace Stochology

/-- Domain or arithmetic errors for `governance.rs` operators. -/
inductive GovError
  | outOfRange
  | overflow
  deriving DecidableEq, Repr

/-- Sign of the differential determined solely by governance relative to a caller-declared pivot (`governance.rs:118-145`). -/
inductive DifferentialSign
  | positive
  | negative
  | neutral
  deriving DecidableEq, Repr

namespace DifferentialSign

def factor : DifferentialSign → Int
  | .positive => 1
  | .negative => -1
  | .neutral => 0

theorem factor_bounds (s : DifferentialSign) : -1 ≤ s.factor ∧ s.factor ≤ 1 := by
  cases s <;> decide

end DifferentialSign

/-- Exact domain predicate `[0, 1_000_000] × (0, 1_000_000)` for `differential_sign` (`governance.rs:148-154`). -/
def ValidDifferentialDomain (governance pivot : Int) : Prop :=
  (0 ≤ governance ∧ governance ≤ scale) ∧ (0 < pivot ∧ pivot < scale)

/-- Exact model of `governance::differential_sign` (`governance.rs:148-160`). -/
def differentialSign (governance pivot : Int) : Except GovError DifferentialSign :=
  if governance < 0 || governance > scale then
    .error .outOfRange
  else if pivot ≤ 0 || pivot ≥ scale then
    .error .outOfRange
  else if governance > pivot then
    .ok .positive
  else if governance < pivot then
    .ok .negative
  else
    .ok .neutral

/-- Exact model of `governance::signed_differential` (`governance.rs:163-175`). -/
def signedDifferential (magnitude governance pivot : Int) : Except GovError Int :=
  if magnitude < 0 then
    .error .outOfRange
  else
    match differentialSign governance pivot with
    | .error e => .error e
    | .ok s => .ok (magnitude * s.factor)

theorem differentialSign_ok_iff (governance pivot : Int) :
    (∃ s, differentialSign governance pivot = .ok s) ↔ ValidDifferentialDomain governance pivot := by
  unfold differentialSign ValidDifferentialDomain scale
  by_cases hg : (governance < 0 || governance > 1000000) = true
  · have hg' : governance < 0 ∨ governance > 1000000 := by
      simp only [Bool.or_eq_true, decide_eq_true_eq] at hg; exact hg
    simp only [hg, ↓reduceIte]
    constructor
    · rintro ⟨_, h⟩; cases h
    · intro hdom; omega
  · have hg' : ¬(governance < 0) ∧ ¬(governance > 1000000) := by
      simp only [Bool.or_eq_true, decide_eq_true_eq] at hg; omega
    by_cases hp : (pivot ≤ 0 || pivot ≥ 1000000) = true
    · have hp' : pivot ≤ 0 ∨ pivot ≥ 1000000 := by
        simp only [Bool.or_eq_true, decide_eq_true_eq] at hp; exact hp
      simp only [hg, Bool.false_eq_true, ↓reduceIte, hp]
      constructor
      · rintro ⟨_, h⟩; cases h
      · intro hdom; omega
    · have hp' : ¬(pivot ≤ 0) ∧ ¬(pivot ≥ 1000000) := by
        simp only [Bool.or_eq_true, decide_eq_true_eq] at hp; omega
      simp only [hg, hp, Bool.false_eq_true, ↓reduceIte]
      constructor
      · rintro ⟨_, _⟩; omega
      · intro _
        split
        · exact ⟨.positive, rfl⟩
        · split
          · exact ⟨.negative, rfl⟩
          · exact ⟨.neutral, rfl⟩

theorem differentialSign_rejects_out_of_domain (governance pivot : Int)
    (h : ¬ ValidDifferentialDomain governance pivot) :
    differentialSign governance pivot = .error .outOfRange := by
  unfold differentialSign ValidDifferentialDomain scale at *
  by_cases hg : (governance < 0 || governance > 1000000) = true
  · simp [hg]
  · by_cases hp : (pivot ≤ 0 || pivot ≥ 1000000) = true
    · simp [hg, hp]
    · simp only [Bool.or_eq_true, decide_eq_true_eq] at hg hp
      exfalso; apply h; omega

theorem differentialSign_trichotomy (governance pivot : Int)
    (hdom : ValidDifferentialDomain governance pivot) :
    (governance > pivot → differentialSign governance pivot = .ok .positive) ∧
    (governance < pivot → differentialSign governance pivot = .ok .negative) ∧
    (governance = pivot → differentialSign governance pivot = .ok .neutral) := by
  rcases hdom with ⟨⟨hgn, hgs⟩, ⟨hpn, hps⟩⟩
  unfold differentialSign scale at *
  have h1 : ¬ (governance < 0) := by omega
  have h2 : ¬ (governance > 1000000) := by omega
  have h3 : ¬ (pivot ≤ 0) := by omega
  have h4 : ¬ (pivot ≥ 1000000) := by omega
  refine ⟨?_, ?_, ?_⟩ <;> intro hc
  · have h5 : governance > pivot := hc
    simp [h1, h2, h3, h4, h5]
  · have h5 : ¬ (governance > pivot) := by omega
    have h6 : governance < pivot := hc
    simp [h1, h2, h3, h4, h5, h6]
  · have h5 : ¬ (governance > pivot) := by omega
    have h6 : ¬ (governance < pivot) := by omega
    simp [h1, h2, h3, h4, h5, h6]

theorem differentialSign_all_signs_reachable (pivot : Int) (hp : 0 < pivot ∧ pivot < scale) :
    differentialSign scale pivot = .ok .positive ∧
    differentialSign 0 pivot = .ok .negative ∧
    differentialSign pivot pivot = .ok .neutral := by
  unfold scale at hp
  have hp1 : ValidDifferentialDomain scale pivot := by unfold ValidDifferentialDomain scale; omega
  have hp0 : ValidDifferentialDomain 0 pivot := by unfold ValidDifferentialDomain scale; omega
  have hpp : ValidDifferentialDomain pivot pivot := by unfold ValidDifferentialDomain scale; omega
  refine ⟨?_, ?_, ?_⟩
  · exact (differentialSign_trichotomy scale pivot hp1).1 (by unfold scale; omega)
  · exact (differentialSign_trichotomy 0 pivot hp0).2.1 (by omega)
  · exact (differentialSign_trichotomy pivot pivot hpp).2.2 rfl

theorem signedDifferential_ok_iff (magnitude governance pivot : Int) :
    (∃ d, signedDifferential magnitude governance pivot = .ok d) ↔
      0 ≤ magnitude ∧ ValidDifferentialDomain governance pivot := by
  unfold signedDifferential
  by_cases hm : magnitude < 0
  · simp [hm]; omega
  · have hok := differentialSign_ok_iff governance pivot
    cases hds : differentialSign governance pivot with
    | error e =>
      simp [hm]
      rintro _ hdom
      obtain ⟨s, hs⟩ := hok.2 hdom
      rw [hs] at hds; contradiction
    | ok s =>
      simp [hm]
      exact ⟨by omega, hok.1 ⟨s, hds⟩⟩

theorem signedDifferential_bounds (magnitude governance pivot d : Int)
    (h : signedDifferential magnitude governance pivot = .ok d) :
    0 ≤ magnitude ∧ -magnitude ≤ d ∧ d ≤ magnitude ∧ d.natAbs ≤ magnitude.toNat := by
  unfold signedDifferential at h
  split at h
  · contradiction
  · rename_i hm
    cases hds : differentialSign governance pivot with
    | error e => simp [hds] at h
    | ok s =>
      simp [hds] at h
      subst h
      cases s <;> simp [DifferentialSign.factor] <;> omega

/-- `signed_differential` never overflows `i64` for any non-negative `i64` magnitude (`<= 2^63 - 1`). -/
theorem signedDifferential_no_i64_overflow (magnitude governance pivot d : Int)
    (hmax : magnitude ≤ 2 ^ 63 - 1)
    (h : signedDifferential magnitude governance pivot = .ok d) :
    -(2 ^ 63) ≤ d ∧ d ≤ 2 ^ 63 - 1 := by
  obtain ⟨hm, hlo, hhi, _⟩ := signedDifferential_bounds magnitude governance pivot d h
  omega

/-- Sign invariance: for any `magnitude > 0`, the sign of `signedDifferential` depends solely on `governance` vs `pivot`. -/
theorem signedDifferential_sign_invariance (magnitude governance pivot d : Int)
    (hmag : 0 < magnitude)
    (h : signedDifferential magnitude governance pivot = .ok d) :
    (d > 0 ↔ governance > pivot) ∧
    (d < 0 ↔ governance < pivot) ∧
    (d = 0 ↔ governance = pivot) := by
  have ⟨_, hdom⟩ := (signedDifferential_ok_iff magnitude governance pivot).1 ⟨d, h⟩
  obtain ⟨hp, hn, hz⟩ := differentialSign_trichotomy governance pivot hdom
  unfold signedDifferential at h
  have hnot : ¬ (magnitude < 0) := by omega
  simp [hnot] at h
  by_cases hgt : governance > pivot
  · simp [hp hgt, DifferentialSign.factor] at h
    subst h; refine ⟨by omega, by omega, by omega⟩
  · by_cases hlt : governance < pivot
    · simp [hn hlt, DifferentialSign.factor] at h
      subst h; refine ⟨by omega, by omega, by omega⟩
    · have heq : governance = pivot := by omega
      simp [hz heq, DifferentialSign.factor] at h
      subst h; refine ⟨by omega, by omega, by omega⟩

theorem signedDifferential_scale_nonneg (k magnitude governance pivot d : Int)
    (hk : 0 ≤ k) (h : signedDifferential magnitude governance pivot = .ok d) :
    signedDifferential (k * magnitude) governance pivot = .ok (k * d) := by
  unfold signedDifferential at h ⊢
  split at h
  · contradiction
  · rename_i hm
    have hkm : ¬ (k * magnitude < 0) := by
      have : 0 ≤ k * magnitude := Int.mul_nonneg hk (by omega)
      omega
    simp only [hkm, ↓reduceIte]
    cases hds : differentialSign governance pivot with
    | error e => simp [hds] at h
    | ok s =>
      simp [hds] at h ⊢
      subst h
      exact Int.mul_assoc k magnitude s.factor

end Stochology
