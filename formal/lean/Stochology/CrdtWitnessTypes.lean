import Stochology.CrdtTypes

namespace Stochology

/-- Attested conductance/digest claim `(conductance_millionths, digest)`. -/
structure Claim where
  conductance : Int
  digest : Nat
  deriving DecidableEq, Repr

namespace Claim

def ltb (a b : Claim) : Bool :=
  a.conductance < b.conductance || (a.conductance == b.conductance && a.digest < b.digest)

def leb (a b : Claim) : Bool :=
  a.conductance < b.conductance || (a.conductance == b.conductance && a.digest ≤ b.digest)

theorem leb_refl (a : Claim) : a.leb a = true := by
  simp [leb]

theorem leb_trans {a b c : Claim} (hab : a.leb b = true) (hbc : b.leb c = true) :
    a.leb c = true := by
  simp only [leb, Bool.or_eq_true, Bool.and_eq_true, beq_iff_eq, decide_eq_true_eq] at *
  omega

theorem leb_antisymm {a b : Claim} (hab : a.leb b = true) (hba : b.leb a = true) : a = b := by
  cases a; cases b
  simp only [leb, Bool.or_eq_true, Bool.and_eq_true, beq_iff_eq, decide_eq_true_eq] at *
  simp only [mk.injEq]; constructor <;> omega

theorem leb_total (a b : Claim) : a.leb b = true ∨ b.leb a = true := by
  simp only [leb, Bool.or_eq_true, Bool.and_eq_true, beq_iff_eq, decide_eq_true_eq]
  omega

theorem ltb_iff_leb_ne (a b : Claim) : a.ltb b = true ↔ a.leb b = true ∧ a ≠ b := by
  cases a; cases b
  simp only [ltb, leb, Bool.or_eq_true, Bool.and_eq_true, beq_iff_eq, decide_eq_true_eq,
    ne_eq, mk.injEq]; omega

theorem ltb_irrefl (a : Claim) : a.ltb a = false := by
  simp [ltb, Nat.lt_irrefl]

theorem ltb_asymm {a b : Claim} (h : a.ltb b = true) : b.ltb a = false := by
  simp only [ltb, Bool.or_eq_true, Bool.and_eq_true, beq_iff_eq, decide_eq_true_eq] at h
  simp only [ltb, Bool.or_eq_false_iff, Bool.and_eq_false_iff, beq_eq_false_iff_ne,
    decide_eq_false_iff_not]
  omega

theorem ltb_trans {a b c : Claim} (hab : a.ltb b = true) (hbc : b.ltb c = true) :
    a.ltb c = true := by
  simp only [ltb, Bool.or_eq_true, Bool.and_eq_true, beq_iff_eq, decide_eq_true_eq] at *
  omega

theorem ltb_trichotomy (a b : Claim) : a.ltb b = true ∨ a = b ∨ b.ltb a = true := by
  simp only [ltb, Bool.or_eq_true, Bool.and_eq_true, beq_iff_eq, decide_eq_true_eq]
  cases a; cases b; simp only [mk.injEq]; omega

end Claim

/-- Signed neighbor health witness receipt (`stoch_crdt::SignedWitness`). -/
structure SignedWitness where
  issuer : Nat
  subject : Nat
  epoch : Nat
  conductanceMillionths : Int
  digest : Nat
  deriving DecidableEq, Repr

namespace SignedWitness

def claim (w : SignedWitness) : Claim := ⟨w.conductanceMillionths, w.digest⟩

def ensureNonSelf (w : SignedWitness) : Except CrdtError Unit :=
  if w.issuer == w.subject then .error .quorumViolation else .ok ()

theorem ensureNonSelf_eq_ok_iff (w : SignedWitness) :
    w.ensureNonSelf = .ok () ↔ w.issuer ≠ w.subject := by
  simp [ensureNonSelf]

end SignedWitness

/-- Self-verifying equivocation certificate (`stoch_crdt::EquivocationCertificate`). -/
structure EquivocationCertificate where
  issuer : Nat
  subject : Nat
  epoch : Nat
  claimA : Claim
  claimB : Claim
  deriving DecidableEq, Repr

namespace EquivocationCertificate

def verify (c : EquivocationCertificate) : Bool :=
  c.issuer != c.subject && c.claimA != c.claimB

theorem verify_iff (c : EquivocationCertificate) :
    c.verify = true ↔ c.issuer ≠ c.subject ∧ c.claimA ≠ c.claimB := by
  simp [verify]

def fromClaims (issuer subject epoch : Nat) (first second : Claim) :
    Except CrdtError EquivocationCertificate :=
  let (ca, cb) := if second.ltb first then (second, first) else (first, second)
  let cert : EquivocationCertificate := ⟨issuer, subject, epoch, ca, cb⟩
  if cert.verify then .ok cert else .error .quorumViolation

theorem fromClaims_canonical {issuer subject epoch : Nat} {c1 c2 : Claim}
    {cert : EquivocationCertificate}
    (h : fromClaims issuer subject epoch c1 c2 = .ok cert) :
    cert.claimA.leb cert.claimB = true ∧ cert.verify = true := by
  dsimp only [fromClaims] at h
  split at h <;> split at h
  · cases h
    rename_i hlt hv
    exact ⟨(Claim.ltb_iff_leb_ne _ _).mp hlt |>.1, hv⟩
  · contradiction
  · cases h
    rename_i hnlt hv
    refine ⟨?_, hv⟩
    rcases Claim.leb_total c1 c2 with hle | hle
    · exact hle
    · have hne : c1 ≠ c2 := ((verify_iff _).mp hv).2
      have hlt : c2.ltb c1 = true := (Claim.ltb_iff_leb_ne c2 c1).mpr ⟨hle, hne.symm⟩
      contradiction
  · contradiction

theorem fromClaims_arrival_invariant (issuer subject epoch : Nat) (c1 c2 : Claim) :
    fromClaims issuer subject epoch c1 c2 = fromClaims issuer subject epoch c2 c1 := by
  dsimp only [fromClaims]
  rcases Claim.ltb_trichotomy c1 c2 with h12 | rfl | h21
  · have h21f : c2.ltb c1 = false := Claim.ltb_asymm h12
    simp [h12, h21f]
  · simp [Claim.ltb_irrefl]
  · have h12f : c1.ltb c2 = false := Claim.ltb_asymm h21
    simp [h21, h12f]

theorem fromClaims_eq_ok {issuer subject epoch : Nat} {c1 c2 : Claim}
    (hns : issuer ≠ subject) (hne : c1 ≠ c2) :
    ∃ cert, fromClaims issuer subject epoch c1 c2 = .ok cert ∧
      cert.issuer = issuer ∧ cert.subject = subject ∧ cert.epoch = epoch ∧
      cert.claimA.leb cert.claimB = true ∧ cert.verify = true := by
  dsimp only [fromClaims]
  split
  · rename_i hlt
    have hv : (EquivocationCertificate.mk issuer subject epoch c2 c1).verify = true := by
      simp [verify, hns, hne.symm]
    refine ⟨_, by simp [hv], rfl, rfl, rfl, (Claim.ltb_iff_leb_ne _ _).mp hlt |>.1, hv⟩
  · rename_i hnlt
    have hv : (EquivocationCertificate.mk issuer subject epoch c1 c2).verify = true := by
      simp [verify, hns, hne]
    have hle : c1.leb c2 = true := by
      rcases Claim.leb_total c1 c2 with h | h
      · exact h
      · exfalso; exact hnlt ((Claim.ltb_iff_leb_ne c2 c1).mpr ⟨h, hne.symm⟩)
    refine ⟨_, by simp [hv], rfl, rfl, rfl, hle, hv⟩

end EquivocationCertificate

/-- Paraconsistent witness reconciliation outcome (`stoch_crdt::WitnessOutcome`). -/
inductive WitnessOutcome
  | consistent (medianMillionths : Int)
  | conflicted (conservativeMinMillionths : Int) (certificates : List EquivocationCertificate)
  deriving DecidableEq, Repr

end Stochology
