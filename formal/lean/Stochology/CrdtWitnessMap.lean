import Stochology.CrdtWitnessClaimList

namespace Stochology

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

end Stochology
