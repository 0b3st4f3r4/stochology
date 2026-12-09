import Stochology.CrdtWitnessMap

namespace Stochology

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

def listMin : List Int → Option Int
  | [] => none
  | x :: xs => some (match listMin xs with | none => x | some m => min x m)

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

def crossWitnessMedian (subject epoch : Nat)
    (receipts : List (SignedWitness × ExilePhase)) : Except CrdtError Int :=
  match crossWitnessReconcile subject epoch receipts with
  | .ok (.consistent med) => .ok med
  | .ok (.conflicted _ _) => .error .quorumViolation
  | .error e => .error e

theorem listMin_le {xs : List Int} {m : Int} (h : listMin xs = some m) :
    ∀ x ∈ xs, m ≤ x := by
  induction xs generalizing m with
  | nil => simp [listMin] at h
  | cons y ys ih =>
    dsimp only [listMin] at h
    cases hm : listMin ys with
    | none =>
      simp [hm] at h; subst h
      intro x hx; rcases List.mem_cons.mp hx with rfl | hx'
      · exact Int.le_refl _
      · exfalso; cases ys with | nil => cases hx' | cons _ _ => simp [listMin] at hm
    | some m' =>
      simp [hm] at h; subst h
      intro x hx; rcases List.mem_cons.mp hx with rfl | hx'
      · omega
      · have := ih hm x hx'; omega

theorem listMin_mem {xs : List Int} {m : Int} (h : listMin xs = some m) : m ∈ xs := by
  induction xs generalizing m with
  | nil => simp [listMin] at h
  | cons y ys ih =>
    dsimp only [listMin] at h
    cases hm : listMin ys with
    | none => simp [hm] at h; subst h; exact List.mem_cons_self
    | some m' =>
      simp [hm] at h; subst h
      by_cases hle : y ≤ m'
      · have : min y m' = y := by omega
        rw [this]; exact List.mem_cons_self
      · have : min y m' = m' := by omega
        rw [this]; exact List.mem_cons_of_mem _ (ih hm)

theorem listMin_perm {xs ys : List Int} (h : xs.Perm ys) : listMin xs = listMin ys := by
  induction h with
  | nil => rfl
  | cons x _ ih => simp [listMin, ih]
  | swap x y l =>
    dsimp only [listMin]
    cases listMin l with
    | none => simp; omega
    | some m => simp; omega
  | trans _ _ ih1 ih2 => exact ih1.trans ih2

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

end Stochology
