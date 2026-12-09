import Stochology.CrdtWitnessReconcile

namespace Stochology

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
    | cons x xs => simp [listMin]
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

end Stochology
