import Stochology.Basic
import Stochology.MathParaconsistentFde
import Stochology.MathParaconsistentCodd

namespace Stochology

/-- LFI primitive consistency marker (`paraconsistent.rs`). -/
inductive LocalConsistency
  | consistent
  | contested
  deriving DecidableEq, Repr

/-- Pre-decisional Filter I record pairing Codd missingness with Belnap--Dunn conflict tracking. -/
structure Filter1Claim where
  value : CoddValue
  fde : FdeState
  consistency : LocalConsistency
  deriving DecidableEq, Repr

namespace Filter1Claim

def canSeal (c : Filter1Claim) : Bool :=
  c.value.isKnown && !c.fde.isGap && !c.fde.isGlut && (c.consistency == .consistent)

def mergeClaim (a b : Filter1Claim) : Filter1Claim :=
  match a.value, b.value with
  | .notAskable, _ => { value := .notAskable, fde := .neither, consistency := .consistent }
  | _, .notAskable => { value := .notAskable, fde := .neither, consistency := .consistent }
  | _, _ =>
    let fde0 := a.fde.infoJoin b.fde
    let cons0 := match a.consistency, b.consistency with
      | .consistent, .consistent => LocalConsistency.consistent
      | _, _ => LocalConsistency.contested
    let (value, fde1, cons1) := match a.value, b.value with
      | .inapplicable, .inapplicable => (CoddValue.inapplicable, fde0, cons0)
      | .known x, .known y =>
        if x == y then (.known x, fde0, cons0)
        else (.applicableUnknown, .both, .contested)
      | .applicableUnknown, .applicableUnknown => (.applicableUnknown, fde0, cons0)
      | _, _ => (.applicableUnknown, .both, .contested)
    let cons2 := if fde1.isGlut then LocalConsistency.contested else cons1
    { value := value, fde := fde1, consistency := cons2 }

/-- Canonical Filter I invariant: `notAskable` has `(neither, consistent)` and gluts (`both`) are `contested`. -/
def isCanonical (c : Filter1Claim) : Prop :=
  (c.value = .notAskable → c.fde = .neither ∧ c.consistency = .consistent) ∧
  (c.fde = .both → c.consistency = .contested)

theorem canSeal_iff (c : Filter1Claim) :
    c.canSeal = true ↔
      (∃ v, c.value = .known v) ∧ c.fde ≠ .neither ∧ c.fde ≠ .both ∧ c.consistency = .consistent := by
  rcases c with ⟨v, f, k⟩
  cases v <;> cases f <;> cases k <;> simp [canSeal, CoddValue.isKnown, FdeState.isGap, FdeState.isGlut]

theorem mergeClaim_isCanonical (a b : Filter1Claim) : (mergeClaim a b).isCanonical := by
  rcases a with ⟨va, fa, ca⟩
  rcases b with ⟨vb, fb, cb⟩
  cases va <;> cases vb <;> simp only [mergeClaim, isCanonical]
  all_goals try exact ⟨fun _ => ⟨rfl, rfl⟩, fun h => by cases h⟩
  case known.known x y =>
    by_cases h : x = y
    · subst h; cases fa <;> cases fb <;> cases ca <;> cases cb <;> simp [FdeState.infoJoin, FdeState.isGlut]
    · simp [beq_false_of_ne h, FdeState.isGlut]
  all_goals
    cases fa <;> cases fb <;> cases ca <;> cases cb <;> simp [FdeState.infoJoin, FdeState.isGlut]

theorem mergeClaim_idem_iff (c : Filter1Claim) : mergeClaim c c = c ↔ c.isCanonical := by
  rcases c with ⟨v, f, k⟩
  cases v <;> cases f <;> cases k <;> simp [mergeClaim, isCanonical, FdeState.infoJoin, FdeState.isGlut]

theorem mergeClaim_idem (c : Filter1Claim) (hc : c.isCanonical) : mergeClaim c c = c :=
  (mergeClaim_idem_iff c).2 hc

theorem mergeClaim_comm (a b : Filter1Claim) : mergeClaim a b = mergeClaim b a := by
  rcases a with ⟨va, fa, ca⟩
  rcases b with ⟨vb, fb, cb⟩
  cases va <;> cases vb <;> simp only [mergeClaim]
  case known.known x y =>
    by_cases h : x = y
    · subst h; cases fa <;> cases fb <;> cases ca <;> cases cb <;> rfl
    · simp [beq_false_of_ne h, beq_false_of_ne (Ne.symm h), FdeState.isGlut]
  all_goals
    cases fa <;> cases fb <;> cases ca <;> cases cb <;> rfl

private theorem mergeClaim_notAskable_left (a b : Filter1Claim) (h : a.value = .notAskable) :
    mergeClaim a b = ⟨.notAskable, .neither, .consistent⟩ := by
  rcases a with ⟨va, fa, ca⟩; simp at h; subst h; simp [mergeClaim]

private theorem mergeClaim_notAskable_right (a b : Filter1Claim) (h : b.value = .notAskable) :
    mergeClaim a b = ⟨.notAskable, .neither, .consistent⟩ := by
  rcases b with ⟨vb, fb, cb⟩; simp at h; subst h
  cases va : a.value <;> simp [mergeClaim, va]

private theorem mergeClaim_same_val {va vb : CoddValue} (hne : va ≠ .notAskable) (heq : va = vb)
    (fa fb : FdeState) (ca cb : LocalConsistency) :
    mergeClaim ⟨va, fa, ca⟩ ⟨vb, fb, cb⟩ =
      ⟨va, fa.infoJoin fb,
        if (fa.infoJoin fb).isGlut then .contested
        else match ca, cb with | .consistent, .consistent => .consistent | _, _ => .contested⟩ := by
  subst heq
  cases va with
  | notAskable => exact absurd rfl hne
  | known x => simp [mergeClaim]
  | applicableUnknown => simp [mergeClaim]
  | inapplicable => simp [mergeClaim]

private theorem mergeClaim_diff_val {va vb : CoddValue} (ha : va ≠ .notAskable) (hb : vb ≠ .notAskable)
    (hdiff : va ≠ vb) (fa fb : FdeState) (ca cb : LocalConsistency) :
    mergeClaim ⟨va, fa, ca⟩ ⟨vb, fb, cb⟩ = ⟨.applicableUnknown, .both, .contested⟩ := by
  cases va <;> cases vb <;> simp_all [mergeClaim, FdeState.isGlut]
  try (rename_i x y; simp [beq_false_of_ne hdiff, FdeState.isGlut])

private theorem mergeClaim_conflict_absorb (c : Filter1Claim) (hc : c.value ≠ .notAskable) :
    mergeClaim ⟨.applicableUnknown, .both, .contested⟩ c = ⟨.applicableUnknown, .both, .contested⟩ := by
  rcases c with ⟨vc, fc, cc⟩
  cases vc with
  | notAskable => exact absurd rfl hc
  | applicableUnknown => simp [mergeClaim, FdeState.infoJoin_both_left, FdeState.isGlut]
  | known _ => simp [mergeClaim, FdeState.isGlut]
  | inapplicable => simp [mergeClaim, FdeState.isGlut]

theorem mergeClaim_assoc (a b c : Filter1Claim) :
    mergeClaim (mergeClaim a b) c = mergeClaim a (mergeClaim b c) := by
  by_cases ha : a.value = .notAskable
  · have h1 : (mergeClaim a b).value = .notAskable := by rw [mergeClaim_notAskable_left a b ha]
    rw [mergeClaim_notAskable_left _ c h1, mergeClaim_notAskable_left a _ ha]
  · by_cases hb : b.value = .notAskable
    · have h1 : (mergeClaim a b).value = .notAskable := by rw [mergeClaim_notAskable_right a b hb]
      have h2 : (mergeClaim b c).value = .notAskable := by rw [mergeClaim_notAskable_left b c hb]
      rw [mergeClaim_notAskable_left _ c h1, mergeClaim_notAskable_right a _ h2]
    · by_cases hc : c.value = .notAskable
      · have h2 : (mergeClaim b c).value = .notAskable := by rw [mergeClaim_notAskable_right b c hc]
        rw [mergeClaim_notAskable_right _ c hc, mergeClaim_notAskable_right a _ h2]
      · rcases a with ⟨va, fa, ca⟩; rcases b with ⟨vb, fb, cb⟩; rcases c with ⟨vc, fc, cc⟩
        simp only at ha hb hc
        by_cases hab : va = vb
        · by_cases hbc : vb = vc
          · have hfc := FdeState.infoJoin_assoc fa fb fc
            rw [mergeClaim_same_val ha hab fa fb ca cb, mergeClaim_same_val hb hbc fb fc cb cc]
            have h1 : va = vc := hab.trans hbc
            rw [mergeClaim_same_val ha h1 (fa.infoJoin fb) fc _ cc,
                mergeClaim_same_val ha hab fa (fb.infoJoin fc) ca _]
            rw [hfc]
            cases fa <;> cases fb <;> cases fc <;> cases ca <;> cases cb <;> cases cc <;> rfl
          · have hac : va ≠ vc := fun h => hbc (hab.symm.trans h)
            rw [mergeClaim_same_val ha hab fa fb ca cb,
                mergeClaim_diff_val ha hc hac,
                mergeClaim_diff_val hb hc hbc]
            rw [mergeClaim_comm ⟨va, fa, ca⟩ ⟨.applicableUnknown, .both, .contested⟩,
                mergeClaim_conflict_absorb ⟨va, fa, ca⟩ ha]
        · rw [mergeClaim_diff_val ha hb hab, mergeClaim_conflict_absorb ⟨vc, fc, cc⟩ hc]
          by_cases hbc : vb = vc
          · rw [mergeClaim_same_val hb hbc fb fc cb cc, mergeClaim_diff_val ha hb hab]
          · rw [mergeClaim_diff_val hb hc hbc, mergeClaim_comm ⟨va, fa, ca⟩ _,
                mergeClaim_conflict_absorb ⟨va, fa, ca⟩ ha]

/-- Explicit non-canonical counterexample `(Known(100), Both, Consistent)` failing idempotence. -/
def nonCanonicalCounterexample : Filter1Claim :=
  { value := .known 100, fde := .both, consistency := .consistent }

theorem nonCanonical_not_idempotent :
    ¬ nonCanonicalCounterexample.isCanonical ∧
    mergeClaim nonCanonicalCounterexample nonCanonicalCounterexample ≠ nonCanonicalCounterexample ∧
    mergeClaim nonCanonicalCounterexample nonCanonicalCounterexample =
      { value := .known 100, fde := .both, consistency := .contested } := by
  refine ⟨?_, by decide, rfl⟩
  intro h
  have := h.2 rfl
  contradiction

theorem mergeClaim_discrepant_known_blocks_seal (x y : Int) (hxy : x ≠ y)
    (fa fb : FdeState) (ca cb : LocalConsistency) :
    let m := mergeClaim ⟨.known x, fa, ca⟩ ⟨.known y, fb, cb⟩
    m = ⟨.applicableUnknown, .both, .contested⟩ ∧ m.canSeal = false := by
  simp [mergeClaim, beq_false_of_ne hxy, FdeState.isGlut, canSeal, CoddValue.isKnown]

end Filter1Claim

end Stochology
