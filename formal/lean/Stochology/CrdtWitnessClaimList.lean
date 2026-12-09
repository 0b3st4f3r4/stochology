import Stochology.CrdtWitnessTypes

namespace Stochology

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

end Stochology
