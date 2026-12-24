import Stochology.CrdtTypes

namespace Stochology

/-- Attested conductance/digest claim `(conductance_millionths, digest)`. -/
structure Claim where
  conductance : Int
  digest : Nat
  deriving DecidableEq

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
  deriving DecidableEq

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
  deriving DecidableEq

namespace EquivocationCertificate

/-- Verifies non-self attribution and canonical strict ordering `claimA < claimB`
(matching `stoch_crdt::EquivocationCertificate::verify`). -/
def verify (c : EquivocationCertificate) : Bool :=
  c.issuer != c.subject && c.claimA.ltb c.claimB

theorem verify_iff (c : EquivocationCertificate) :
    c.verify = true ↔ c.issuer ≠ c.subject ∧ c.claimA.ltb c.claimB = true := by
  simp [verify]

/-- Swapped claims (`claimB < claimA`) are rejected by `verify`, matching Rust `verify()`. -/
theorem verify_rejects_noncanonical_order (c : EquivocationCertificate)
    (h : c.claimB.ltb c.claimA = true) : c.verify = false := by
  simp [verify, Claim.ltb_asymm h]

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
    rename_i _ hv
    exact ⟨((Claim.ltb_iff_leb_ne _ _).mp ((verify_iff _).mp hv).2).1, hv⟩
  · contradiction
  · cases h
    rename_i _ hv
    exact ⟨((Claim.ltb_iff_leb_ne _ _).mp ((verify_iff _).mp hv).2).1, hv⟩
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
      simp [verify, hns, hlt]
    refine ⟨_, by simp [hv], rfl, rfl, rfl, (Claim.ltb_iff_leb_ne _ _).mp hlt |>.1, hv⟩
  · rename_i hnlt
    have h12 : c1.ltb c2 = true := by
      rcases Claim.ltb_trichotomy c1 c2 with h | heq | h
      · exact h
      · exact absurd heq hne
      · exact absurd h hnlt
    have hv : (EquivocationCertificate.mk issuer subject epoch c1 c2).verify = true := by
      simp [verify, hns, h12]
    have hle : c1.leb c2 = true := ((Claim.ltb_iff_leb_ne c1 c2).mp h12).1
    refine ⟨_, by simp [hv], rfl, rfl, rfl, hle, hv⟩

end EquivocationCertificate

/-- Paraconsistent witness reconciliation outcome (`stoch_crdt::WitnessOutcome`). -/
inductive WitnessOutcome
  | consistent (medianMillionths : Int)
  | conflicted (conservativeMinMillionths : Int) (certificates : List EquivocationCertificate)
  deriving DecidableEq

def StrictlySortedClaim : List Claim → Prop
  | [] => True
  | x :: xs => (∀ y ∈ xs, x.ltb y = true) ∧ StrictlySortedClaim xs

def insertClaimSorted (c : Claim) : List Claim → List Claim
  | [] => [c]
  | x :: xs =>
    if c == x then x :: xs
    else if c.ltb x then c :: x :: xs
    else x :: insertClaimSorted c xs

theorem mem_insertClaimSorted {c y : Claim} {cs : List Claim} :
    y ∈ insertClaimSorted c cs ↔ y = c ∨ y ∈ cs := by
  induction cs with
  | nil => simp [insertClaimSorted]
  | cons x xs ih =>
    dsimp only [insertClaimSorted]; split
    · rename_i heq; have hcx := eq_of_beq heq; subst hcx; simp
    · split <;> simp [ih, or_left_comm]

theorem insertClaimSorted_sorted {c : Claim} {cs : List Claim} (h : StrictlySortedClaim cs) :
    StrictlySortedClaim (insertClaimSorted c cs) := by
  induction cs with
  | nil => simp [insertClaimSorted, StrictlySortedClaim]
  | cons x xs ih =>
    dsimp only [insertClaimSorted]; split
    · exact h
    · rename_i hne; split
      · rename_i hlt
        refine ⟨fun y hy => ?_, h⟩
        rcases List.mem_cons.mp hy with rfl | hy'
        · exact hlt
        · exact Claim.ltb_trans hlt (h.1 y hy')
      · rename_i hnlt
        have hcx : c ≠ x := fun hce => by simp [hce] at hne
        have hxc : x.ltb c = true := by
          rcases Claim.ltb_trichotomy c x with h1 | h1 | h1
          · simp [h1] at hnlt
          · contradiction
          · exact h1
        refine ⟨fun y hy => ?_, ih h.2⟩
        rcases mem_insertClaimSorted.mp hy with rfl | hy'
        · exact hxc
        · exact h.1 y hy'

private theorem ins_nil (a : Claim) : insertClaimSorted a [] = [a] := rfl
private theorem ins_eq (a : Claim) (xs : List Claim) :
    insertClaimSorted a (a :: xs) = a :: xs := by simp [insertClaimSorted]
private theorem ins_lt {a x : Claim} {xs : List Claim} (h : a.ltb x = true) :
    insertClaimSorted a (x :: xs) = a :: x :: xs := by
  simp [insertClaimSorted, beq_false_of_ne (Claim.ltb_iff_leb_ne a x |>.mp h).2, h]
private theorem ins_gt {a x : Claim} {xs : List Claim} (h : x.ltb a = true) :
    insertClaimSorted a (x :: xs) = x :: insertClaimSorted a xs := by
  simp [insertClaimSorted, beq_false_of_ne (Claim.ltb_iff_leb_ne x a |>.mp h).2.symm, Claim.ltb_asymm h]

theorem insertClaimSorted_comm (a b : Claim) (cs : List Claim) :
    insertClaimSorted a (insertClaimSorted b cs) = insertClaimSorted b (insertClaimSorted a cs) := by
  induction cs with
  | nil =>
    rw [ins_nil, ins_nil]
    rcases Claim.ltb_trichotomy a b with hab | rfl | hba
    · rw [ins_lt hab, ins_gt hab, ins_nil]
    · rw [ins_eq]
    · rw [ins_lt hba, ins_gt hba, ins_nil]
  | cons x xs ih =>
    rcases Claim.ltb_trichotomy a x with hax | hax | hxa <;>
      rcases Claim.ltb_trichotomy b x with hbx | hbx | hxb
    · rcases Claim.ltb_trichotomy a b with hab | rfl | hba
      · simp only [ins_lt hax, ins_lt hbx, ins_lt hab, ins_gt hab]
      · simp only [ins_lt hax, ins_eq]
      · simp only [ins_lt hax, ins_lt hbx, ins_lt hba, ins_gt hba]
    · subst hbx; simp only [ins_eq, ins_lt hax, ins_gt hax]
    · simp only [ins_gt hxb, ins_lt hax, ins_gt (Claim.ltb_trans hax hxb)]
    · subst hax; simp only [ins_eq, ins_lt hbx, ins_gt hbx]
    · subst hax; subst hbx; rfl
    · subst hax; simp only [ins_eq, ins_gt hxb]
    · simp only [ins_lt hbx, ins_gt hxa, ins_gt (Claim.ltb_trans hbx hxa)]
    · subst hbx; simp only [ins_eq, ins_gt hxa]
    · simp only [ins_gt hxa, ins_gt hxb, ih]

theorem two_distinct_in_sorted {c1 c2 : Claim} {cs : List Claim}
    (h1 : c1 ∈ cs) (h2 : c2 ∈ cs) (hne : c1 ≠ c2) :
    ∃ first other rest, cs = first :: other :: rest := by
  cases cs with
  | nil => cases h1
  | cons x xs =>
    cases xs with
    | nil => simp only [List.mem_singleton] at h1 h2; subst h1 h2; contradiction
    | cons y ys => exact ⟨x, y, ys, rfl⟩


def insertIssuerClaim (issuer : Nat) (c : Claim) :
    List (Nat × List Claim) → List (Nat × List Claim)
  | [] => [(issuer, [c])]
  | (k, cs) :: rest =>
    if issuer == k then (k, insertClaimSorted c cs) :: rest
    else if issuer < k then (issuer, [c]) :: (k, cs) :: rest
    else (k, cs) :: insertIssuerClaim issuer c rest

private theorem map_nil (i : Nat) (c : Claim) : insertIssuerClaim i c [] = [(i, [c])] := rfl
private theorem map_eq (i : Nat) (c : Claim) (cs : List Claim) (rest : List (Nat × List Claim)) :
    insertIssuerClaim i c ((i, cs) :: rest) = (i, insertClaimSorted c cs) :: rest := by
  simp [insertIssuerClaim]
private theorem map_lt {i k : Nat} {c : Claim} {cs : List Claim}
    {rest : List (Nat × List Claim)} (h : i < k) :
    insertIssuerClaim i c ((k, cs) :: rest) = (i, [c]) :: (k, cs) :: rest := by
  simp [insertIssuerClaim, beq_false_of_ne (by omega : i ≠ k), h]
private theorem map_gt {i k : Nat} {c : Claim} {cs : List Claim}
    {rest : List (Nat × List Claim)} (h : k < i) :
    insertIssuerClaim i c ((k, cs) :: rest) = (k, cs) :: insertIssuerClaim i c rest := by
  simp [insertIssuerClaim, beq_false_of_ne (by omega : i ≠ k), show ¬(i < k) by omega]

theorem insertIssuerClaim_comm (i1 i2 : Nat) (c1 c2 : Claim) (m : List (Nat × List Claim)) :
    insertIssuerClaim i1 c1 (insertIssuerClaim i2 c2 m) =
      insertIssuerClaim i2 c2 (insertIssuerClaim i1 c1 m) := by
  induction m with
  | nil =>
    rw [map_nil, map_nil]
    rcases Nat.lt_trichotomy i1 i2 with h | rfl | h
    · rw [map_lt h, map_gt h, map_nil]
    · rw [map_eq, map_eq]
      have hc : insertClaimSorted c1 [c2] = insertClaimSorted c2 [c1] := by
        simpa [insertClaimSorted] using insertClaimSorted_comm c1 c2 []
      rw [hc]
    · rw [map_lt h, map_gt h, map_nil]
  | cons kv rest ih =>
    rcases kv with ⟨k, cs⟩
    rcases Nat.lt_trichotomy i1 k with h1k | h1k | hk1 <;>
      rcases Nat.lt_trichotomy i2 k with h2k | h2k | hk2
    · rcases Nat.lt_trichotomy i1 i2 with h12 | rfl | h21
      · simp only [map_lt h1k, map_lt h2k, map_lt h12, map_gt h12]
      · simp only [map_lt h1k, map_eq]
        have hc : insertClaimSorted c1 [c2] = insertClaimSorted c2 [c1] := by
          simpa [insertClaimSorted] using insertClaimSorted_comm c1 c2 []
        rw [hc]
      · simp only [map_lt h1k, map_lt h2k, map_lt h21, map_gt h21]
    · subst h2k; simp only [map_eq, map_lt h1k, map_gt h1k]
    · simp only [map_gt hk2, map_lt h1k, map_gt (by omega : i1 < i2)]
    · subst h1k; simp only [map_eq, map_lt h2k, map_gt h2k]
    · subst h1k; subst h2k; simp only [map_eq, insertClaimSorted_comm]
    · subst h1k; simp only [map_eq, map_gt hk2]
    · simp only [map_lt h2k, map_gt hk1, map_gt (by omega : i2 < i1)]
    · subst h2k; simp only [map_eq, map_gt hk1]
    · simp only [map_gt hk1, map_gt hk2, ih]

def StrictlySortedKeys : List (Nat × List Claim) → Prop
  | [] => True
  | (k, _) :: rest => (∀ kv ∈ rest, k < kv.1) ∧ StrictlySortedKeys rest

theorem mem_unique_of_sortedKeys {m : List (Nat × List Claim)} (h : StrictlySortedKeys m)
    {k : Nat} {cs1 cs2 : List Claim} (h1 : (k, cs1) ∈ m) (h2 : (k, cs2) ∈ m) : cs1 = cs2 := by
  induction m with
  | nil => cases h1
  | cons hd tl ih =>
    rcases hd with ⟨k0, cs0⟩
    rcases List.mem_cons.mp h1 with h1' | h1' <;> rcases List.mem_cons.mp h2 with h2' | h2'
    · cases h1'; cases h2'; rfl
    · cases h1'; exfalso; have := h.1 (k, cs2) h2'; omega
    · cases h2'; exfalso; have := h.1 (k, cs1) h1'; omega
    · exact ih h.2 h1' h2'

theorem mem_insertIssuerClaim_key {i k : Nat} {c : Claim} {cs : List Claim}
    {m : List (Nat × List Claim)} (h : (k, cs) ∈ insertIssuerClaim i c m) :
    k = i ∨ ∃ cs0, (k, cs0) ∈ m := by
  induction m with
  | nil => simp only [insertIssuerClaim, List.mem_singleton] at h; cases h; exact .inl rfl
  | cons hd tl ih =>
    rcases hd with ⟨k0, cs0⟩; dsimp only [insertIssuerClaim] at h; split at h
    · rcases List.mem_cons.mp h with he | ht
      · cases he; exact .inr ⟨cs0, List.mem_cons_self⟩
      · exact .inr ⟨cs, List.mem_cons_of_mem _ ht⟩
    · split at h
      · rcases List.mem_cons.mp h with he | ht
        · cases he; exact .inl rfl
        · exact .inr ⟨cs, ht⟩
      · rcases List.mem_cons.mp h with he | ht
        · cases he; exact .inr ⟨cs, List.mem_cons_self⟩
        · rcases ih ht with rfl | ⟨cs1, hm1⟩
          · exact .inl rfl
          · exact .inr ⟨cs1, List.mem_cons_of_mem _ hm1⟩

theorem insertIssuerClaim_sortedKeys {i : Nat} {c : Claim} {m : List (Nat × List Claim)}
    (h : StrictlySortedKeys m) : StrictlySortedKeys (insertIssuerClaim i c m) := by
  induction m with
  | nil => simp [insertIssuerClaim, StrictlySortedKeys]
  | cons hd tl ih =>
    rcases hd with ⟨k, cs⟩; dsimp only [insertIssuerClaim]; split
    · exact h
    · rename_i hne; split
      · rename_i hlt; refine ⟨fun kv hkv => ?_, h⟩
        rcases List.mem_cons.mp hkv with rfl | hkv'
        · exact hlt
        · exact Nat.lt_trans hlt (h.1 kv hkv')
      · rename_i hnlt; have hki : k < i := by simp only [beq_iff_eq] at hne; omega
        refine ⟨fun kv hkv => ?_, ih h.2⟩
        rcases kv with ⟨k', cs'⟩
        rcases mem_insertIssuerClaim_key hkv with rfl | ⟨cs1, hm⟩
        · exact hki
        · exact h.1 (k', cs1) hm

def buildPerIssuer : List (SignedWitness × ExilePhase) → List (Nat × List Claim)
  | [] => []
  | p :: ps => insertIssuerClaim p.1.issuer p.1.claim (buildPerIssuer ps)

theorem buildPerIssuer_perm {a b : List (SignedWitness × ExilePhase)} (h : a.Perm b) :
    buildPerIssuer a = buildPerIssuer b := by
  induction h with
  | nil => rfl
  | cons x _ ih => simp [buildPerIssuer, ih]
  | swap x y l => simp [buildPerIssuer, insertIssuerClaim_comm]
  | trans _ _ ih1 ih2 => exact ih1.trans ih2

theorem buildPerIssuer_sortedKeys (active : List (SignedWitness × ExilePhase)) :
    StrictlySortedKeys (buildPerIssuer active) := by
  induction active with
  | nil => simp [buildPerIssuer, StrictlySortedKeys]
  | cons _ _ ih => exact insertIssuerClaim_sortedKeys ih

private theorem insertIssuerClaim_mem_new (i : Nat) (c : Claim) (m : List (Nat × List Claim)) :
    ∃ cs, (i, cs) ∈ insertIssuerClaim i c m ∧ c ∈ cs := by
  induction m with
  | nil => exact ⟨[c], List.mem_cons_self, List.mem_cons_self⟩
  | cons hd tl ih =>
    rcases hd with ⟨k, cs0⟩; dsimp only [insertIssuerClaim]; split
    · rename_i heq; have hik := eq_of_beq heq; subst hik
      exact ⟨insertClaimSorted c cs0, List.mem_cons_self, mem_insertClaimSorted.mpr (.inl rfl)⟩
    · split
      · exact ⟨[c], List.mem_cons_self, List.mem_cons_self⟩
      · rcases ih with ⟨cs, hm, hc⟩; exact ⟨cs, List.mem_cons_of_mem _ hm, hc⟩

private theorem insertIssuerClaim_preserves {i : Nat} {c : Claim} {m : List (Nat × List Claim)}
    {k : Nat} {cs : List Claim} (hk : (k, cs) ∈ m) :
    ∃ cs', (k, cs') ∈ insertIssuerClaim i c m ∧ ∀ z ∈ cs, z ∈ cs' := by
  induction m with
  | nil => cases hk
  | cons hd tl ih =>
    rcases hd with ⟨k0, cs0⟩; dsimp only [insertIssuerClaim]
    rcases List.mem_cons.mp hk with he | ht
    · cases he; split
      · exact ⟨_, List.mem_cons_self, fun z hz => mem_insertClaimSorted.mpr (.inr hz)⟩
      · split
        · exact ⟨cs, List.mem_cons_of_mem _ List.mem_cons_self, fun _ hz => hz⟩
        · exact ⟨cs, List.mem_cons_self, fun _ hz => hz⟩
    · split
      · exact ⟨cs, List.mem_cons_of_mem _ ht, fun _ hz => hz⟩
      · split
        · exact ⟨cs, List.mem_cons_of_mem _ (List.mem_cons_of_mem _ ht), fun _ hz => hz⟩
        · rcases ih ht with ⟨cs', hm', hsub⟩; exact ⟨cs', List.mem_cons_of_mem _ hm', hsub⟩

theorem buildPerIssuer_mem {active : List (SignedWitness × ExilePhase)}
    {wp : SignedWitness × ExilePhase} (h : wp ∈ active) :
    ∃ cs, (wp.1.issuer, cs) ∈ buildPerIssuer active ∧ wp.1.claim ∈ cs := by
  induction active with
  | nil => cases h
  | cons x xs ih =>
    rcases List.mem_cons.mp h with rfl | htail
    · exact insertIssuerClaim_mem_new _ _ _
    · rcases ih htail with ⟨cs, hmem, hc⟩
      rcases insertIssuerClaim_preserves hmem with ⟨cs', hmem', hsub⟩
      exact ⟨cs', hmem', hsub _ hc⟩


def matchingReceipts (subject epoch : Nat) (receipts : List (SignedWitness × ExilePhase)) :
    List (SignedWitness × ExilePhase) :=
  receipts.filter (fun p => p.1.subject == subject && p.1.epoch == epoch)

def hasSelfReport (subject epoch : Nat) (receipts : List (SignedWitness × ExilePhase)) : Bool :=
  (matchingReceipts subject epoch receipts).any (fun p => p.1.issuer == p.1.subject)

def activeMatching (subject epoch : Nat) (receipts : List (SignedWitness × ExilePhase)) :
    List (SignedWitness × ExilePhase) :=
  (matchingReceipts subject epoch receipts).filter (fun p => p.2.hasWitnessPower)

def certsForIssuer (subject epoch issuer : Nat) : List Claim → List EquivocationCertificate
  | [] => []
  | first :: rest =>
    rest.filterMap (fun other =>
      match EquivocationCertificate.fromClaims issuer subject epoch first other with
      | .ok c => some c
      | .error _ => none)

def buildCerts (subject epoch : Nat) (perIssuer : List (Nat × List Claim)) :
    List EquivocationCertificate :=
  perIssuer.flatMap (fun kv => certsForIssuer subject epoch kv.1 kv.2)

abbrev listMin : List Int → Option Int := foldList

def insertIntSorted (v : Int) : List Int → List Int
  | [] => [v]
  | x :: xs => if v ≤ x then v :: x :: xs else x :: insertIntSorted v xs

def sortedValues (perIssuer : List (Nat × List Claim)) : List Int :=
  perIssuer.foldr
    (fun kv acc => match kv.2 with | c :: _ => insertIntSorted c.conductance acc | [] => acc) []

/-- Reconciles neighbor receipts for `(subject, epoch)` (`stoch_crdt::cross_witness_reconcile`). -/
def crossWitnessReconcile (subject epoch : Nat)
    (receipts : List (SignedWitness × ExilePhase)) : Except CrdtError WitnessOutcome :=
  if hasSelfReport subject epoch receipts then .error .quorumViolation
  else
    let active := activeMatching subject epoch receipts
    if active.isEmpty then .error .quorumViolation
    else
      let perIssuer := buildPerIssuer active
      let certs := buildCerts subject epoch perIssuer
      if !certs.isEmpty then
        match listMin (active.map (fun p => p.1.conductanceMillionths)) with
        | some m => .ok (.conflicted m certs)
        | none => .error .quorumViolation
      else
        let vals := sortedValues perIssuer
        .ok (.consistent (vals.getD ((vals.length - 1) / 2) 0))

theorem listMin_le {xs : List Int} {m : Int} (h : listMin xs = some m) :
    ∀ x ∈ xs, m ≤ x := fun _ hx => foldList_le_mem h hx

theorem listMin_mem {xs : List Int} {m : Int} (h : listMin xs = some m) : m ∈ xs :=
  foldList_mem h

theorem listMin_perm {xs ys : List Int} (h : xs.Perm ys) : listMin xs = listMin ys :=
  foldList_perm h

theorem buildPerIssuer_inv {subject : Nat} {active : List (SignedWitness × ExilePhase)}
    (hns : ∀ wp ∈ active, wp.1.issuer ≠ subject) :
    ∀ kv ∈ buildPerIssuer active, kv.1 ≠ subject ∧ StrictlySortedClaim kv.2 := by
  induction active with
  | nil => intro kv hk; cases hk
  | cons x xs ih =>
    have hxs := ih (fun wp h => hns wp (List.mem_cons_of_mem _ h))
    have hx : x.1.issuer ≠ subject := hns x List.mem_cons_self
    intro kv hk; dsimp only [buildPerIssuer] at hk
    have go : ∀ m : List (Nat × List Claim),
        (∀ kv' ∈ m, kv'.1 ≠ subject ∧ StrictlySortedClaim kv'.2) →
        ∀ kv' ∈ insertIssuerClaim x.1.issuer x.1.claim m,
          kv'.1 ≠ subject ∧ StrictlySortedClaim kv'.2 := by
      intro m hm kv' hk'
      induction m generalizing kv' with
      | nil =>
        simp only [insertIssuerClaim, List.mem_singleton] at hk'; subst hk'
        exact ⟨hx, by simp [StrictlySortedClaim]⟩
      | cons hd tl ihm =>
        rcases hd with ⟨k, cs⟩
        have hhd := hm (k, cs) List.mem_cons_self
        have htl : ∀ z ∈ tl, z.1 ≠ subject ∧ StrictlySortedClaim z.2 :=
          fun z hz => hm z (List.mem_cons_of_mem _ hz)
        dsimp only [insertIssuerClaim] at hk'; split at hk'
        · rcases List.mem_cons.mp hk' with rfl | hmem
          · exact ⟨hhd.1, insertClaimSorted_sorted hhd.2⟩
          · exact htl kv' hmem
        · split at hk'
          · rcases List.mem_cons.mp hk' with rfl | hmem
            · exact ⟨hx, by simp [StrictlySortedClaim]⟩
            · exact hm kv' hmem
          · rcases List.mem_cons.mp hk' with rfl | hmem
            · exact hhd
            · exact ihm htl kv' hmem
    exact go (buildPerIssuer xs) hxs kv hk

theorem certsForIssuer_all_valid {subject epoch issuer : Nat} {cs : List Claim}
    (hns : issuer ≠ subject) (hsort : StrictlySortedClaim cs) :
    ∀ c ∈ certsForIssuer subject epoch issuer cs,
      c.verify = true ∧ c.claimA.leb c.claimB = true := by
  cases cs with
  | nil => intro c hc; cases hc
  | cons first rest =>
    intro c hc
    simp only [certsForIssuer, List.mem_filterMap] at hc
    rcases hc with ⟨other, hmem, hmatch⟩
    have hlt : first.ltb other = true := hsort.1 other hmem
    have hne : first ≠ other := (Claim.ltb_iff_leb_ne first other).mp hlt |>.2
    rcases EquivocationCertificate.fromClaims_eq_ok (epoch := epoch) hns hne with ⟨cert, hok, _, _, _, hle, hv⟩
    simp only [hok] at hmatch; cases hmatch; exact ⟨hv, hle⟩


/-- Self-reports (`issuer == subject`) for `(subject, epoch)` are unconditionally rejected. -/
theorem reconcile_rejects_self_report (subject epoch : Nat)
    (receipts : List (SignedWitness × ExilePhase))
    (h : ∃ wp ∈ receipts, wp.1.subject = subject ∧ wp.1.epoch = epoch ∧ wp.1.issuer = wp.1.subject) :
    crossWitnessReconcile subject epoch receipts = .error .quorumViolation := by
  have hself : hasSelfReport subject epoch receipts = true := by
    rcases h with ⟨wp, hmem, hs, he, hi⟩
    simp only [hasSelfReport, matchingReceipts, List.any_eq_true, List.mem_filter,
      Bool.and_eq_true, beq_iff_eq]
    exact ⟨wp, ⟨hmem, hs, he⟩, hi⟩
  simp [crossWitnessReconcile, hself]

/-- Non-`Active`, non-self receipts are filtered out without changing reconciliation. -/
theorem reconcile_non_active_ignored (subject epoch : Nat) (w : SignedWitness) (p : ExilePhase)
    (receipts : List (SignedWitness × ExilePhase)) (hns : w.issuer ≠ w.subject) (hp : p ≠ .active) :
    crossWitnessReconcile subject epoch ((w, p) :: receipts) =
      crossWitnessReconcile subject epoch receipts := by
  have hp' : p.hasWitnessPower = false := by cases p <;> simp_all [ExilePhase.hasWitnessPower]
  have h1 : hasSelfReport subject epoch ((w, p) :: receipts) = hasSelfReport subject epoch receipts := by
    simp [hasSelfReport, matchingReceipts, List.filter_cons]; split <;> simp [hns]
  have h2 : activeMatching subject epoch ((w, p) :: receipts) = activeMatching subject epoch receipts := by
    simp [activeMatching, matchingReceipts, List.filter_cons]; split <;> simp [hp']
  simp [crossWitnessReconcile, h1, h2]

/-- General active-witness congruence when neither list carries a matching self-report. -/
theorem reconcile_active_congr (subject epoch : Nat)
    {r1 r2 : List (SignedWitness × ExilePhase)}
    (hs1 : hasSelfReport subject epoch r1 = false)
    (hs2 : hasSelfReport subject epoch r2 = false)
    (ha : activeMatching subject epoch r1 = activeMatching subject epoch r2) :
    crossWitnessReconcile subject epoch r1 = crossWitnessReconcile subject epoch r2 := by
  simp [crossWitnessReconcile, hs1, hs2, ha]

/-- If zero `Active` matching witnesses exist, reconciliation returns `quorumViolation`. -/
theorem reconcile_err_without_active (subject epoch : Nat)
    (receipts : List (SignedWitness × ExilePhase))
    (h : activeMatching subject epoch receipts = []) :
    crossWitnessReconcile subject epoch receipts = .error .quorumViolation := by
  dsimp only [crossWitnessReconcile]; split
  · rfl
  · simp [h]

/-- Arrival-order / permutation invariance (no last-write-wins erasure across orderings). -/
theorem reconcile_perm_invariant (subject epoch : Nat)
    {r1 r2 : List (SignedWitness × ExilePhase)} (hp : r1.Perm r2) :
    crossWitnessReconcile subject epoch r1 = crossWitnessReconcile subject epoch r2 := by
  have hm : (matchingReceipts subject epoch r1).Perm (matchingReceipts subject epoch r2) := hp.filter _
  have hs : hasSelfReport subject epoch r1 = hasSelfReport subject epoch r2 := by
    dsimp only [hasSelfReport]
    cases hb : (matchingReceipts subject epoch r2).any (fun p => p.1.issuer == p.1.subject)
    · rw [Bool.eq_false_iff]; intro ht
      simp only [List.any_eq_true] at ht
      rcases ht with ⟨x, hxm, hxb⟩
      have : (matchingReceipts subject epoch r2).any (fun p => p.1.issuer == p.1.subject) = true :=
        List.any_eq_true.mpr ⟨x, hm.mem_iff.mp hxm, hxb⟩
      simp [hb] at this
    · simp only [List.any_eq_true] at hb ⊢
      rcases hb with ⟨x, hxm, hxb⟩
      exact ⟨x, hm.mem_iff.mpr hxm, hxb⟩
  have ha : (activeMatching subject epoch r1).Perm (activeMatching subject epoch r2) := hm.filter _
  have he : (activeMatching subject epoch r1).isEmpty = (activeMatching subject epoch r2).isEmpty := by
    cases h1 : (activeMatching subject epoch r1).isEmpty <;>
      cases h2 : (activeMatching subject epoch r2).isEmpty <;> try rfl
    · have := ha.length_eq; simp_all
    · have := ha.length_eq; simp_all
  have hpi := buildPerIssuer_perm ha
  have hlm : listMin ((activeMatching subject epoch r1).map (fun p => p.1.conductanceMillionths)) =
      listMin ((activeMatching subject epoch r2).map (fun p => p.1.conductanceMillionths)) :=
    listMin_perm (ha.map _)
  simp [crossWitnessReconcile, hs, he, hpi, hlm]

/-- Equivocation surfaces `Conflicted` with self-verifying canonical certificates and exact conservative min. -/
theorem reconcile_conflicted_on_equivocation (subject epoch : Nat)
    (receipts : List (SignedWitness × ExilePhase))
    (hnoself : hasSelfReport subject epoch receipts = false)
    {w1 w2 : SignedWitness}
    (h1 : (w1, .active) ∈ receipts) (h2 : (w2, .active) ∈ receipts)
    (hs1 : w1.subject = subject) (he1 : w1.epoch = epoch)
    (hs2 : w2.subject = subject) (he2 : w2.epoch = epoch)
    (his : w1.issuer = w2.issuer) (hne : w1.claim ≠ w2.claim) :
    ∃ minVal certs,
      crossWitnessReconcile subject epoch receipts = .ok (.conflicted minVal certs) ∧
      certs ≠ [] ∧
      (∀ c ∈ certs, c.verify = true ∧ c.claimA.leb c.claimB = true) ∧
      (∀ wp ∈ activeMatching subject epoch receipts, minVal ≤ wp.1.conductanceMillionths) ∧
      (∃ wp ∈ activeMatching subject epoch receipts, wp.1.conductanceMillionths = minVal) := by
  have ha1 : (w1, .active) ∈ activeMatching subject epoch receipts := by
    simp [activeMatching, matchingReceipts, h1, hs1, he1, ExilePhase.hasWitnessPower]
  have ha2 : (w2, .active) ∈ activeMatching subject epoch receipts := by
    simp [activeMatching, matchingReceipts, h2, hs2, he2, ExilePhase.hasWitnessPower]
  have hnonempty : (activeMatching subject epoch receipts).isEmpty = false := by
    cases h : activeMatching subject epoch receipts with
    | nil => rw [h] at ha1; cases ha1
    | cons _ _ => rfl
  have hns : ∀ wp ∈ activeMatching subject epoch receipts, wp.1.issuer ≠ subject := by
    intro wp hwp heq
    have hwp' : wp ∈ matchingReceipts subject epoch receipts := (List.mem_filter.mp hwp).1
    have hwps : wp.1.subject = subject := by
      have := (List.mem_filter.mp hwp').2
      simp only [Bool.and_eq_true, beq_iff_eq] at this; exact this.1
    have hself : hasSelfReport subject epoch receipts = true := by
      simp only [hasSelfReport, List.any_eq_true, beq_iff_eq]
      exact ⟨wp, hwp', heq.trans hwps.symm⟩
    simp [hnoself] at hself
  have hinv := buildPerIssuer_inv hns
  rcases buildPerIssuer_mem ha1 with ⟨cs1, hm1, hc1⟩
  rcases buildPerIssuer_mem ha2 with ⟨cs2, hm2, hc2⟩
  rw [← his] at hm2
  have hcs_eq := mem_unique_of_sortedKeys (buildPerIssuer_sortedKeys _) hm1 hm2
  subst hcs_eq
  rcases two_distinct_in_sorted hc1 hc2 hne with ⟨first, other, rest, hcs_shape⟩
  have ⟨hiss_ne, hsort⟩ := hinv (w1.issuer, cs1) hm1
  rw [hcs_shape] at hsort
  have hlt : first.ltb other = true := hsort.1 other List.mem_cons_self
  have hne_fo : first ≠ other := (Claim.ltb_iff_leb_ne first other).mp hlt |>.2
  rcases EquivocationCertificate.fromClaims_eq_ok (epoch := epoch) hiss_ne hne_fo with
    ⟨cert0, hok0, _, _, _, _, _⟩
  have hcert_mem : cert0 ∈ buildCerts subject epoch (buildPerIssuer (activeMatching subject epoch receipts)) := by
    simp only [buildCerts, List.mem_flatMap]
    refine ⟨(w1.issuer, cs1), hm1, ?_⟩
    rw [hcs_shape]; simp [certsForIssuer, List.mem_filterMap]
    exact Or.inl (by simp [hok0])
  have hcerts_ne : (buildCerts subject epoch (buildPerIssuer (activeMatching subject epoch receipts))).isEmpty = false := by
    cases h : buildCerts subject epoch (buildPerIssuer (activeMatching subject epoch receipts)) with
    | nil => rw [h] at hcert_mem; cases hcert_mem
    | cons _ _ => rfl
  have hmin_eq : ∃ minVal, listMin ((activeMatching subject epoch receipts).map (fun p => p.1.conductanceMillionths)) = some minVal := by
    cases h : activeMatching subject epoch receipts with
    | nil => rw [h] at ha1; cases ha1
    | cons x xs => simp [listMin, foldList]
  rcases hmin_eq with ⟨minVal, hmin⟩
  refine ⟨minVal, buildCerts subject epoch (buildPerIssuer (activeMatching subject epoch receipts)), ?_, ?_, ?_, ?_, ?_⟩
  · simp [crossWitnessReconcile, hnoself, hnonempty, hcerts_ne, hmin]
  · intro heq; rw [heq] at hcert_mem; cases hcert_mem
  · intro c hc
    simp only [buildCerts, List.mem_flatMap] at hc
    rcases hc with ⟨kv, hkv, hck⟩
    have ⟨hkns, hksort⟩ := hinv kv hkv
    exact certsForIssuer_all_valid hkns hksort c hck
  · intro wp hwp
    exact listMin_le hmin _ (List.mem_map.mpr ⟨wp, hwp, rfl⟩)
  · have hm := listMin_mem hmin
    rcases List.mem_map.mp hm with ⟨wp, hwp, heqv⟩
    exact ⟨wp, hwp, heqv⟩

/-! ### Quorum & Audited Reconciliation (`stoch-crdt/src/witness.rs`) -/

inductive WitnessDiscardReason
  | wrongSubject
  | wrongEpoch
  | inactivePhase (phase : ExilePhase)
  deriving DecidableEq

structure WitnessDiscard where
  issuer : Nat
  subject : Nat
  epoch : Nat
  reason : WitnessDiscardReason
  deriving DecidableEq

structure WitnessAuditReport where
  outcome : Except CrdtError WitnessOutcome
  discards : List WitnessDiscard

private def filterReceiptsAudited (subject epoch : Nat) :
    List (SignedWitness × ExilePhase) →
    Except CrdtError (List (SignedWitness × ExilePhase)) × List WitnessDiscard
  | [] => (.ok [], [])
  | (w, ph) :: rest =>
    if w.subject != subject then
      let (out, ds) := filterReceiptsAudited subject epoch rest
      (out, ⟨w.issuer, w.subject, w.epoch, .wrongSubject⟩ :: ds)
    else if w.epoch != epoch then
      let (out, ds) := filterReceiptsAudited subject epoch rest
      (out, ⟨w.issuer, w.subject, w.epoch, .wrongEpoch⟩ :: ds)
    else if w.issuer == w.subject then
      (.error .quorumViolation, [])
    else if !ph.hasWitnessPower then
      let (out, ds) := filterReceiptsAudited subject epoch rest
      (out, ⟨w.issuer, w.subject, w.epoch, .inactivePhase ph⟩ :: ds)
    else
      let (out, ds) := filterReceiptsAudited subject epoch rest
      (out.map ((w, ph) :: ·), ds)

private theorem filterReceiptsAudited_eq_active (subject epoch : Nat)
    (receipts : List (SignedWitness × ExilePhase)) :
    (hasSelfReport subject epoch receipts = true →
      (filterReceiptsAudited subject epoch receipts).1 = .error .quorumViolation) ∧
    (hasSelfReport subject epoch receipts = false →
      (filterReceiptsAudited subject epoch receipts).1 = .ok (activeMatching subject epoch receipts) ∧
      (activeMatching subject epoch receipts).length +
        (filterReceiptsAudited subject epoch receipts).2.length = receipts.length) := by
  induction receipts with
  | nil =>
    simp [hasSelfReport, matchingReceipts, activeMatching, filterReceiptsAudited]
  | cons hd tl ih =>
    rcases hd with ⟨w, ph⟩
    by_cases hs : w.subject = subject
    · by_cases he : w.epoch = epoch
      · by_cases hself : w.issuer = w.subject
        · have hsr : hasSelfReport subject epoch ((w, ph) :: tl) = true := by
            simp only [hasSelfReport, matchingReceipts, List.filter_cons, hs, he,
              beq_self_eq_true, Bool.and_self, ↓reduceIte, List.any_cons, hself, Bool.true_or]
          exact ⟨fun _ => by simp [filterReceiptsAudited, hs, he, hself],
                 fun hf => by simp [hsr] at hf⟩
        · have hns_s : (w.issuer == subject) = false := beq_false_of_ne (fun h => hself (h.trans hs.symm))
          have hsr : hasSelfReport subject epoch ((w, ph) :: tl) = hasSelfReport subject epoch tl := by
            simp only [hasSelfReport, matchingReceipts, List.filter_cons, hs, he,
              beq_self_eq_true, Bool.and_self, ↓reduceIte, List.any_cons, hns_s, Bool.false_or]
          have hfr : filterReceiptsAudited subject epoch ((w, ph) :: tl) =
              if !ph.hasWitnessPower then
                ((filterReceiptsAudited subject epoch tl).1,
                 ⟨w.issuer, w.subject, w.epoch, .inactivePhase ph⟩ :: (filterReceiptsAudited subject epoch tl).2)
              else
                ((filterReceiptsAudited subject epoch tl).1.map ((w, ph) :: ·),
                 (filterReceiptsAudited subject epoch tl).2) := by
            simp [filterReceiptsAudited, hs, he, show w.issuer ≠ subject from fun h => hself (h.trans hs.symm)]
          cases hpow : ph.hasWitnessPower
          · have ham : activeMatching subject epoch ((w, ph) :: tl) = activeMatching subject epoch tl := by
              simp [activeMatching, matchingReceipts, hs, he, hpow]
            constructor
            · intro ht
              have htl := ih.1 (by rwa [hsr] at ht)
              rw [hfr]; simp [hpow, htl]
            · intro hf
              rcases ih.2 (by rwa [hsr] at hf) with ⟨hok, hlen⟩
              rw [hfr, ham]; simp [hpow, hok]; omega
          · have ham : activeMatching subject epoch ((w, ph) :: tl) =
                (w, ph) :: activeMatching subject epoch tl := by
              simp [activeMatching, matchingReceipts, hs, he, hpow]
            constructor
            · intro ht
              have htl := ih.1 (by rwa [hsr] at ht)
              rw [hfr]; simp [hpow, htl, Except.map]
            · intro hf
              rcases ih.2 (by rwa [hsr] at hf) with ⟨hok, hlen⟩
              rw [hfr, ham]; simp [hpow, hok, Except.map, List.length_cons]; omega
      · have hsr : hasSelfReport subject epoch ((w, ph) :: tl) = hasSelfReport subject epoch tl := by
          simp [hasSelfReport, matchingReceipts, hs, he]
        have hfr : filterReceiptsAudited subject epoch ((w, ph) :: tl) =
            ((filterReceiptsAudited subject epoch tl).1,
             ⟨w.issuer, w.subject, w.epoch, .wrongEpoch⟩ :: (filterReceiptsAudited subject epoch tl).2) := by
          simp [filterReceiptsAudited, hs, he]
        have ham : activeMatching subject epoch ((w, ph) :: tl) = activeMatching subject epoch tl := by
          simp [activeMatching, matchingReceipts, hs, he]
        constructor
        · intro ht
          rw [hfr]; exact ih.1 (by rwa [hsr] at ht)
        · intro hf
          rcases ih.2 (by rwa [hsr] at hf) with ⟨hok, hlen⟩
          rw [hfr, ham]; refine ⟨hok, ?_⟩; simp; omega
    · have hsr : hasSelfReport subject epoch ((w, ph) :: tl) = hasSelfReport subject epoch tl := by
        simp [hasSelfReport, matchingReceipts, hs]
      have hfr : filterReceiptsAudited subject epoch ((w, ph) :: tl) =
          ((filterReceiptsAudited subject epoch tl).1,
           ⟨w.issuer, w.subject, w.epoch, .wrongSubject⟩ :: (filterReceiptsAudited subject epoch tl).2) := by
        simp [filterReceiptsAudited, hs]
      have ham : activeMatching subject epoch ((w, ph) :: tl) = activeMatching subject epoch tl := by
        simp [activeMatching, matchingReceipts, hs]
      constructor
      · intro ht
        rw [hfr]; exact ih.1 (by rwa [hsr] at ht)
      · intro hf
        rcases ih.2 (by rwa [hsr] at hf) with ⟨hok, hlen⟩
        rw [hfr, ham]; refine ⟨hok, ?_⟩; simp; omega

private theorem buildPerIssuer_isEmpty_iff (active : List (SignedWitness × ExilePhase)) :
    (buildPerIssuer active).isEmpty = active.isEmpty := by
  cases active with
  | nil => rfl
  | cons x xs =>
    rcases buildPerIssuer_mem (active := x :: xs) List.mem_cons_self with ⟨cs, hm, _⟩
    cases h : buildPerIssuer (x :: xs) with
    | nil => rw [h] at hm; cases hm
    | cons _ _ => rfl

def reconcileWithQuorumAudited (subject epoch minIssuers : Nat)
    (receipts : List (SignedWitness × ExilePhase)) : WitnessAuditReport :=
  let (filtered, discards) := filterReceiptsAudited subject epoch receipts
  match filtered with
  | .error e => ⟨.error e, discards⟩
  | .ok active =>
    let perIssuer := buildPerIssuer active
    if perIssuer.isEmpty && minIssuers ≤ 1 then ⟨.error .quorumViolation, discards⟩
    else if perIssuer.length < minIssuers then ⟨.error .quorumViolation, discards⟩
    else
      let certs := buildCerts subject epoch perIssuer
      if !certs.isEmpty then
        match listMin (active.map (fun p => p.1.conductanceMillionths)) with
        | some m => ⟨.ok (.conflicted m certs), discards⟩
        | none => ⟨.error .quorumViolation, discards⟩
      else
        let vals := sortedValues perIssuer
        ⟨.ok (.consistent (vals.getD ((vals.length - 1) / 2) 0)), discards⟩

def crossWitnessReconcileQuorum (subject epoch maxByzantine : Nat)
    (receipts : List (SignedWitness × ExilePhase)) : Except CrdtError WitnessOutcome :=
  (reconcileWithQuorumAudited subject epoch (2 * maxByzantine + 1) receipts).outcome

def crossWitnessReconcileAudited (subject epoch : Nat)
    (receipts : List (SignedWitness × ExilePhase)) : WitnessAuditReport :=
  reconcileWithQuorumAudited subject epoch 1 receipts

def crossWitnessReconcileQuorumAudited (subject epoch maxByzantine : Nat)
    (receipts : List (SignedWitness × ExilePhase)) : WitnessAuditReport :=
  reconcileWithQuorumAudited subject epoch (2 * maxByzantine + 1) receipts

theorem reconcileAudited_outcome_eq_reconcile (subject epoch : Nat)
    (receipts : List (SignedWitness × ExilePhase)) :
    (crossWitnessReconcileAudited subject epoch receipts).outcome =
      crossWitnessReconcile subject epoch receipts := by
  dsimp only [crossWitnessReconcileAudited, reconcileWithQuorumAudited, crossWitnessReconcile]
  cases hsr : hasSelfReport subject epoch receipts with
  | true =>
    have herr := (filterReceiptsAudited_eq_active subject epoch receipts).1 hsr
    simp [herr]
  | false =>
    have hok := ((filterReceiptsAudited_eq_active subject epoch receipts).2 hsr).1
    simp only [hok, Bool.false_eq_true, ↓reduceIte, Nat.le_refl, decide_true, Bool.and_true]
    rw [buildPerIssuer_isEmpty_iff]
    cases hpi : (activeMatching subject epoch receipts).isEmpty with
    | true => simp
    | false =>
      have hlen_pos : 0 < (buildPerIssuer (activeMatching subject epoch receipts)).length := by
        cases h : buildPerIssuer (activeMatching subject epoch receipts) with
        | nil =>
          have := buildPerIssuer_isEmpty_iff (activeMatching subject epoch receipts)
          rw [h, hpi] at this; cases this
        | cons _ _ => simp
      simp [show ¬((buildPerIssuer (activeMatching subject epoch receipts)).length < 1) by omega]
      split
      · rfl
      · cases listMin ((activeMatching subject epoch receipts).map (fun p => p.1.conductanceMillionths)) <;> rfl

theorem reconcileQuorum_rejects_below_2f_plus_1 (subject epoch maxByzantine : Nat)
    (receipts : List (SignedWitness × ExilePhase))
    (hbelow : (buildPerIssuer (activeMatching subject epoch receipts)).length < 2 * maxByzantine + 1) :
    crossWitnessReconcileQuorum subject epoch maxByzantine receipts = .error .quorumViolation := by
  dsimp only [crossWitnessReconcileQuorum, reconcileWithQuorumAudited]
  cases hsr : hasSelfReport subject epoch receipts with
  | true =>
    have herr := (filterReceiptsAudited_eq_active subject epoch receipts).1 hsr
    simp [herr]
  | false =>
    have hok := ((filterReceiptsAudited_eq_active subject epoch receipts).2 hsr).1
    simp only [hok]
    split
    · rfl
    · simp

/-- Without a self-report, every receipt is either folded as active or recorded in `discards`. -/
theorem reconcileAudited_no_silent_drop (subject epoch minIssuers : Nat)
    (receipts : List (SignedWitness × ExilePhase))
    (hnoself : hasSelfReport subject epoch receipts = false) :
    (activeMatching subject epoch receipts).length +
      (reconcileWithQuorumAudited subject epoch minIssuers receipts).discards.length =
      receipts.length := by
  rcases (filterReceiptsAudited_eq_active subject epoch receipts).2 hnoself with ⟨hok, hlen⟩
  dsimp only [reconcileWithQuorumAudited]
  simp only [hok]
  split
  · exact hlen
  · split
    · exact hlen
    · split
      · cases listMin ((activeMatching subject epoch receipts).map (fun p => p.1.conductanceMillionths)) <;>
          exact hlen
      · exact hlen

end Stochology
