import Stochology.Accept

namespace Stochology

/-- Pass 1 check on a single step: `sealCheck`, `prestageCheck` (`-11`), then Stages 1–3. -/
def pass1Step (tx : Tx) : Option Out :=
  match sealCheck tx with
  | some e => some e
  | none => match prestageCheck tx with
    | some e => some e
    | none => [1, 2, 3].findSome? (evalStage false tx)

/-- Pass 1 across all steps in order. -/
def pass1 (txs : List Tx) : Option Out := txs.findSome? pass1Step

/-- Pass 2 per-step evaluation of Stages 4–5. -/
def judgeStages45 (tx : Tx) : Out :=
  ([4, 5].findSome? (evalStage false tx)).getD (.ok .interior)

/-- Pass 2 loop across all steps: earliest `Collapse`/`Unparsable`, else min `Boundary` (earliest on tie). -/
def pass2Go (best : Option (Site × Int)) : List Tx → Out
  | [] => match best with | some (s, m) => .ok (.boundary s m) | none => .ok .interior
  | tx :: rest =>
    match judgeStages45 tx with
    | .ok (.boundary s m) =>
      let next := match best with | some (_, bm) => if m < bm then some (s, m) else best | none => some (s, m)
      pass2Go next rest
    | .ok .interior => pass2Go best rest
    | v => v

/-- Multi-step acceptance predicate matching `stoch_core::accept::accept_sentence` verbatim. -/
def accept_sentence (txs : List Tx) : Out :=
  if txs.isEmpty then .ok (.unparsable .skeleton)
  else match pass1 txs with | some early => early | none => pass2Go none txs

theorem accept_sentence_singleton (tx : Tx) : accept_sentence [tx] = accept tx := by
  simp only [accept_sentence, List.isEmpty_cons, Bool.false_eq_true, ↓reduceIte, pass1, accept, acceptOrder]
  cases hseal : sealCheck tx with
  | some _ => simp [pass1Step, hseal]
  | none =>
    cases hpre : prestageCheck tx with
    | some _ => simp [pass1Step, hseal, hpre]
    | none =>
      cases h1 : evalStage false tx 1 with
      | some _ => simp [pass1Step, hseal, hpre, List.findSome?, h1]
      | none =>
        cases h2 : evalStage false tx 2 with
        | some _ => simp [pass1Step, hseal, hpre, List.findSome?, h1, h2]
        | none =>
          cases h3 : evalStage false tx 3 with
          | some _ => simp [pass1Step, hseal, hpre, List.findSome?, h1, h2, h3]
          | none =>
            simp only [pass1Step, hseal, hpre, List.findSome?, h1, h2, h3, pass2Go, judgeStages45]
            cases h4 : evalStage false tx 4 with
            | some v => cases v with | err _ => rfl | ok vd => cases vd <;> rfl
            | none =>
              cases h5 : evalStage false tx 5 with
              | some v => cases v with | err _ => rfl | ok vd => cases vd <;> rfl
              | none => rfl

private theorem findSome_append_none {α β} (f : α → Option β) :
    ∀ {xs ys : List α}, (∀ x ∈ xs, f x = none) → (xs ++ ys).findSome? f = ys.findSome? f
  | [], _, _ => rfl
  | x :: xs, ys, h => by
    have hx := h x (by simp)
    have ih := findSome_append_none f (xs := xs) (ys := ys) (fun y hy => h y (by simp [hy]))
    simp [hx, ih]

/-- Pass 1 globally preempts Pass 2: any earlier-step Pass 2 `Collapse` is overridden by a later Pass 1 fault. -/
theorem pass1_preempts_pass2 (pfx sfx : List Tx) (bad : Tx)
    (hp : ∀ tx ∈ pfx, pass1Step tx = none) (hb : pass1Step bad = some out) :
    accept_sentence (pfx ++ bad :: sfx) = out := by
  have hne : (pfx ++ bad :: sfx).isEmpty = false := by cases pfx <;> simp
  simp [accept_sentence, hne, pass1, findSome_append_none pass1Step hp, List.findSome?, hb]

private theorem pass1Step_of_stages13 {tx : Tx} {out : Out}
    (hs : sealCheck tx = none) (hp : prestageCheck tx = none)
    (h : pass1Step tx = some out) : ∃ r, out = .ok (.unparsable r) := by
  simp only [pass1Step, hs, hp, List.findSome?] at h
  cases h1 : evalStage false tx 1 with
  | some _ =>
    simp only [h1] at h; cases h; simp only [evalStage] at h1
    split at h1
    · cases h1; exact ⟨_, rfl⟩
    · split at h1 <;> (try (split at h1)) <;> cases h1 <;> exact ⟨_, rfl⟩
  | none =>
    cases h2 : evalStage false tx 2 with
    | some _ => simp only [h1, h2] at h; cases h; simp only [evalStage] at h2; split at h2 <;> cases h2; exact ⟨_, rfl⟩
    | none =>
      simp only [h1, h2] at h
      cases h3 : evalStage false tx 3 with
      | none => simp [h3] at h
      | some _ => simp only [h3] at h; cases h; simp only [evalStage] at h3; split at h3 <;> cases h3; exact ⟨_, rfl⟩

/-- Any Stage 1–3 `Unparsable` step anywhere in a sealed, axis-compatible sentence preempts `Collapse`. -/
theorem pass1_unparsable_preempts_collapse (txs : List Tx) (hne : txs ≠ [])
    (hok : ∀ tx ∈ txs, sealCheck tx = none ∧ prestageCheck tx = none)
    (hex : ∃ tx ∈ txs, ∃ r, pass1Step tx = some (.ok (.unparsable r))) :
    (∃ r, accept_sentence txs = .ok (.unparsable r)) ∧
    (∀ p s k, accept_sentence txs ≠ .ok (.collapse p s k)) := by
  have hp1 : ∃ out, pass1 txs = some out ∧ ∃ r, out = .ok (.unparsable r) := by
    induction txs with
    | nil => contradiction
    | cons x xs ih =>
      rcases hex with ⟨t, ht, r, htr⟩
      cases hx : pass1Step x with
      | some o =>
        have ⟨hs, hp⟩ := hok x (by simp)
        exact ⟨o, by simp [pass1, hx], pass1Step_of_stages13 hs hp hx⟩
      | none =>
        have hxs : xs ≠ [] := by intro h0; subst h0; simp at ht; subst ht; simp [hx] at htr
        have hex' : ∃ tx ∈ xs, ∃ r, pass1Step tx = some (.ok (.unparsable r)) := by
          rcases List.mem_cons.mp ht with rfl | hmem
          · simp [hx] at htr
          · exact ⟨t, hmem, r, htr⟩
        have hsub := ih hxs (fun y hy => hok y (by simp [hy])) hex'
        simpa [pass1, hx] using hsub
  have hne' : txs.isEmpty = false := by cases txs <;> simp_all
  rcases hp1 with ⟨out, hpass, r, rfl⟩
  refine ⟨⟨r, by simp [accept_sentence, hne', hpass]⟩, ?_⟩
  intro p s k hcol; simp [accept_sentence, hne', hpass] at hcol

/-- Stepwise equality of two trajectories modulo contingency tape `w_t`. -/
inductive ContingencyRel : List Tx → List Tx → Prop
  | nil : ContingencyRel [] []
  | cons {a b : Tx} {xs ys : List Tx} (c : Nat) :
      b = { a with contingency := c } → ContingencyRel xs ys → ContingencyRel (a :: xs) (b :: ys)

private theorem pass1Step_contingency (tx : Tx) (c : Nat) :
    pass1Step { tx with contingency := c } = pass1Step tx := by cases tx; rfl

private theorem judgeStages45_contingency (tx : Tx) (c : Nat) :
    judgeStages45 { tx with contingency := c } = judgeStages45 tx := by cases tx; rfl

private theorem pass1_contingency {txs₁ txs₂ : List Tx}
    (h : ContingencyRel txs₁ txs₂) : pass1 txs₁ = pass1 txs₂ := by
  induction h with
  | nil => rfl
  | @cons a b xs ys c hc _ ih =>
    have h1 := pass1Step_contingency a c
    unfold pass1 List.findSome?
    rw [hc, h1]
    cases pass1Step a <;> simp [pass1] at ih ⊢ <;> exact ih

private theorem pass2Go_contingency (best : Option (Site × Int)) {txs₁ txs₂ : List Tx}
    (h : ContingencyRel txs₁ txs₂) : pass2Go best txs₁ = pass2Go best txs₂ := by
  induction h generalizing best with
  | nil => rfl
  | @cons a b xs ys c hc _ ih =>
    have h1 := judgeStages45_contingency a c
    unfold pass2Go
    rw [hc, h1]
    cases judgeStages45 a with
    | err _ => rfl
    | ok v => cases v with
      | interior => exact ih best
      | boundary s m => exact ih _
      | collapse _ _ _ => rfl
      | unparsable _ => rfl

/-- N-step contingency invariance: `accept_sentence` never reads `contingency` at any step. -/
theorem contingency_invariance_sentence (txs₁ txs₂ : List Tx)
    (h : ContingencyRel txs₁ txs₂) : accept_sentence txs₁ = accept_sentence txs₂ := by
  cases h with
  | nil => rfl
  | cons c hc hrest =>
    have hfull := ContingencyRel.cons c hc hrest
    simp [accept_sentence, pass1_contingency hfull, pass2Go_contingency none hfull]

theorem contingency_invariance_sentence_map (txs : List Tx) (f : Tx → Nat) :
    accept_sentence (txs.map (fun tx => { tx with contingency := f tx })) = accept_sentence txs := by
  refine (contingency_invariance_sentence txs _ ?_).symm
  induction txs with | nil => exact .nil | cons x xs ih => exact .cons (f x) rfl ih

private theorem pass2Go_interior_prefix : ∀ {pfx sfx : List Tx},
    (∀ p ∈ pfx, judgeStages45 p = .ok .interior) → pass2Go none (pfx ++ sfx) = pass2Go none sfx
  | [], _, _ => rfl
  | p :: pfx, sfx, hp => by
    have hpi := hp p (by simp)
    have ih := pass2Go_interior_prefix (pfx := pfx) (sfx := sfx) (fun y hy => hp y (by simp [hy]))
    simp [pass2Go, hpi, ih]

/-- Prefix invariance (B.1): prepending an admissible `Interior` history never changes `accept_sentence`. -/
theorem prefix_invariance_step (pfx sfx : List Tx) (hsfx : sfx ≠ [])
    (hp : ∀ p ∈ pfx, pass1Step p = none ∧ judgeStages45 p = .ok .interior) :
    accept_sentence (pfx ++ sfx) = accept_sentence sfx := by
  have h1 : (pfx ++ sfx).isEmpty = false := by cases pfx <;> cases sfx <;> simp_all
  have h2 : sfx.isEmpty = false := by cases sfx <;> simp_all
  have hp1 : ∀ p ∈ pfx, pass1Step p = none := fun p h => (hp p h).1
  have hp2 : ∀ p ∈ pfx, judgeStages45 p = .ok .interior := fun p h => (hp p h).2
  simp [accept_sentence, h1, h2, pass1, findSome_append_none pass1Step hp1, pass2Go_interior_prefix hp2]

/-- Two admissible `Interior` histories preceding a shared step `tx` produce identical verdicts. -/
theorem prefix_invariance (pfx₁ pfx₂ : List Tx) (tx : Tx)
    (h1 : ∀ p ∈ pfx₁, pass1Step p = none ∧ judgeStages45 p = .ok .interior)
    (h2 : ∀ p ∈ pfx₂, pass1Step p = none ∧ judgeStages45 p = .ok .interior) :
    accept_sentence (pfx₁ ++ [tx]) = accept_sentence (pfx₂ ++ [tx]) := by
  rw [prefix_invariance_step pfx₁ [tx] (by simp) h1, prefix_invariance_step pfx₂ [tx] (by simp) h2]

theorem accept_sentence_vectors :
    accept_sentence [] = .ok (.unparsable .skeleton) ∧
    accept_sentence [ { mEpi := some 50000, mVital := some 50000, mGov := some 50000,
                        prop := some .p1, site := some .t1, stepIdx := some 0 },
                      { attested := false, mEpi := some 200000, mVital := some 200000, mGov := some 200000 } ] =
      .ok (.unparsable .skeleton) ∧
    accept_sentence [ { mEpi := some 130000, mVital := some 130000, mGov := some 130000, site := some .t2 },
                      { mEpi := some 105000, mVital := some 105000, mGov := some 105000, site := some .t5 } ] =
      .ok (.boundary .t5 105000) ∧
    accept_sentence [ { mEpi := some 105000, mVital := some 105000, mGov := some 105000, site := some .t2 },
                      { mEpi := some 105000, mVital := some 105000, mGov := some 105000, site := some .t5 } ] =
      .ok (.boundary .t2 105000) := by
  decide

end Stochology
