import Stochology.Basic

namespace Stochology

/-- Belnap--Dunn four-valued epistemic state (`FDE`) separating gaps from gluts (`paraconsistent.rs`). -/
inductive FdeState
  | neither
  | true
  | false
  | both
  deriving DecidableEq, Repr

namespace FdeState

/-- Information-order join (`<=_k`): bottom `neither`, top `both`. -/
def infoJoin : FdeState → FdeState → FdeState
  | .neither, x => x
  | x, .neither => x
  | .true, .true => .true
  | .false, .false => .false
  | _, _ => .both

/-- Information-order meet (`<=_k`): top `both`, bottom `neither`. -/
def infoMeet : FdeState → FdeState → FdeState
  | .both, x => x
  | x, .both => x
  | .true, .true => .true
  | .false, .false => .false
  | _, _ => .neither

/-- Truth-order meet (`<=_t`): `false < {neither, both} < true`. -/
def truthMeet : FdeState → FdeState → FdeState
  | .false, _ => .false
  | _, .false => .false
  | .true, x => x
  | x, .true => x
  | .neither, .neither => .neither
  | .both, .both => .both
  | .neither, .both => .false
  | .both, .neither => .false

/-- Truth-order join (`<=_t`): `false < {neither, both} < true`. -/
def truthJoin : FdeState → FdeState → FdeState
  | .true, _ => .true
  | _, .true => .true
  | .false, x => x
  | x, .false => x
  | .neither, .neither => .neither
  | .both, .both => .both
  | .neither, .both => .true
  | .both, .neither => .true

/-- De Morgan negation preserving `neither` and `both`. -/
def negate : FdeState → FdeState
  | .neither => .neither
  | .true => .false
  | .false => .true
  | .both => .both

def isGap : FdeState → Bool
  | .neither => Bool.true
  | _ => Bool.false

def isGlut : FdeState → Bool
  | .both => Bool.true
  | _ => Bool.false

theorem isGap_iff (a : FdeState) : a.isGap = Bool.true ↔ a = .neither := by
  cases a <;> simp [isGap]

theorem isGlut_iff (a : FdeState) : a.isGlut = Bool.true ↔ a = .both := by
  cases a <;> simp [isGlut]

/-! ### Information lattice (`<=_k`) laws -/

theorem infoJoin_assoc (a b c : FdeState) : (a.infoJoin b).infoJoin c = a.infoJoin (b.infoJoin c) := by
  cases a <;> cases b <;> cases c <;> rfl

theorem infoJoin_comm (a b : FdeState) : a.infoJoin b = b.infoJoin a := by
  cases a <;> cases b <;> rfl

theorem infoJoin_idem (a : FdeState) : a.infoJoin a = a := by
  cases a <;> rfl

theorem infoJoin_neither_left (a : FdeState) : FdeState.neither.infoJoin a = a := by
  cases a <;> rfl

theorem infoJoin_neither_right (a : FdeState) : a.infoJoin .neither = a := by
  cases a <;> rfl

theorem infoJoin_both_left (a : FdeState) : FdeState.both.infoJoin a = .both := by
  cases a <;> rfl

theorem infoJoin_both_right (a : FdeState) : a.infoJoin .both = .both := by
  cases a <;> rfl

theorem infoMeet_assoc (a b c : FdeState) : (a.infoMeet b).infoMeet c = a.infoMeet (b.infoMeet c) := by
  cases a <;> cases b <;> cases c <;> rfl

theorem infoMeet_comm (a b : FdeState) : a.infoMeet b = b.infoMeet a := by
  cases a <;> cases b <;> rfl

theorem infoMeet_idem (a : FdeState) : a.infoMeet a = a := by
  cases a <;> rfl

theorem info_absorb_join_meet (a b : FdeState) : a.infoJoin (a.infoMeet b) = a := by
  cases a <;> cases b <;> rfl

theorem info_absorb_meet_join (a b : FdeState) : a.infoMeet (a.infoJoin b) = a := by
  cases a <;> cases b <;> rfl

/-! ### Truth lattice (`<=_t`) laws -/

theorem truthMeet_assoc (a b c : FdeState) : (a.truthMeet b).truthMeet c = a.truthMeet (b.truthMeet c) := by
  cases a <;> cases b <;> cases c <;> rfl

theorem truthMeet_comm (a b : FdeState) : a.truthMeet b = b.truthMeet a := by
  cases a <;> cases b <;> rfl

theorem truthMeet_idem (a : FdeState) : a.truthMeet a = a := by
  cases a <;> rfl

theorem truthJoin_assoc (a b c : FdeState) : (a.truthJoin b).truthJoin c = a.truthJoin (b.truthJoin c) := by
  cases a <;> cases b <;> cases c <;> rfl

theorem truthJoin_comm (a b : FdeState) : a.truthJoin b = b.truthJoin a := by
  cases a <;> cases b <;> rfl

theorem truthJoin_idem (a : FdeState) : a.truthJoin a = a := by
  cases a <;> rfl

theorem truth_absorb_join_meet (a b : FdeState) : a.truthJoin (a.truthMeet b) = a := by
  cases a <;> cases b <;> rfl

theorem truth_absorb_meet_join (a b : FdeState) : a.truthMeet (a.truthJoin b) = a := by
  cases a <;> cases b <;> rfl

theorem truthMeet_distrib_join (a b c : FdeState) :
    a.truthMeet (b.truthJoin c) = (a.truthMeet b).truthJoin (a.truthMeet c) := by
  cases a <;> cases b <;> cases c <;> rfl

theorem truthJoin_distrib_meet (a b c : FdeState) :
    a.truthJoin (b.truthMeet c) = (a.truthJoin b).truthMeet (a.truthJoin c) := by
  cases a <;> cases b <;> cases c <;> rfl

theorem truth_bounds (a : FdeState) :
    a.truthMeet .false = .false ∧ a.truthMeet .true = a ∧
    a.truthJoin .false = a ∧ a.truthJoin .true = .true := by
  cases a <;> decide

/-! ### Bilattice interlacing & De Morgan laws -/

theorem negate_involutive (a : FdeState) : a.negate.negate = a := by
  cases a <;> rfl

theorem negate_fixed_points :
    FdeState.neither.negate = .neither ∧ FdeState.both.negate = .both := by
  decide

theorem deMorgan_truthMeet (a b : FdeState) :
    (a.truthMeet b).negate = a.negate.truthJoin b.negate := by
  cases a <;> cases b <;> rfl

theorem deMorgan_truthJoin (a b : FdeState) :
    (a.truthJoin b).negate = a.negate.truthMeet b.negate := by
  cases a <;> cases b <;> rfl

theorem negate_infoJoin (a b : FdeState) :
    (a.infoJoin b).negate = a.negate.infoJoin b.negate := by
  cases a <;> cases b <;> rfl

theorem negate_infoMeet (a b : FdeState) :
    (a.infoMeet b).negate = a.negate.infoMeet b.negate := by
  cases a <;> cases b <;> rfl

theorem infoJoin_distrib_truthMeet (a b c : FdeState) :
    a.infoJoin (b.truthMeet c) = (a.infoJoin b).truthMeet (a.infoJoin c) := by
  cases a <;> cases b <;> cases c <;> rfl

theorem infoJoin_distrib_truthJoin (a b c : FdeState) :
    a.infoJoin (b.truthJoin c) = (a.infoJoin b).truthJoin (a.infoJoin c) := by
  cases a <;> cases b <;> cases c <;> rfl

theorem truthMeet_distrib_infoJoin (a b c : FdeState) :
    a.truthMeet (b.infoJoin c) = (a.truthMeet b).infoJoin (a.truthMeet c) := by
  cases a <;> cases b <;> cases c <;> rfl

theorem truthJoin_distrib_infoJoin (a b c : FdeState) :
    a.truthJoin (b.infoJoin c) = (a.truthJoin b).infoJoin (a.truthJoin c) := by
  cases a <;> cases b <;> cases c <;> rfl

end FdeState

/-- Four-state Codd relational semantics (`lib.rs`: never coerces missingness to zero). -/
inductive CoddValue
  | known (v : Int)
  | applicableUnknown
  | inapplicable
  | notAskable
  deriving DecidableEq, Repr

namespace CoddValue

def known? : CoddValue → Option Int
  | .known v => some v
  | _ => none

def isKnown : CoddValue → Bool
  | .known _ => true
  | _ => false

theorem isKnown_iff (c : CoddValue) : c.isKnown = true ↔ ∃ v, c = .known v := by
  cases c with
  | known v => exact ⟨fun _ => ⟨v, rfl⟩, fun _ => rfl⟩
  | _ => simp [isKnown]

theorem known?_some_iff (c : CoddValue) (v : Int) : c.known? = some v ↔ c = .known v := by
  cases c with
  | known w => simp [known?, eq_comm]
  | _ => simp [known?]

theorem known_zero_distinguishable :
    CoddValue.known 0 ≠ .applicableUnknown ∧
    CoddValue.known 0 ≠ .inapplicable ∧
    CoddValue.known 0 ≠ .notAskable ∧
    (CoddValue.known 0).isKnown = true ∧
    CoddValue.applicableUnknown.known? = none ∧
    CoddValue.inapplicable.known? = none ∧
    CoddValue.notAskable.known? = none := by
  decide

end CoddValue

/-- Stevens measurement scale gating arithmetic averages (`lib.rs`). -/
inductive ScaleKind
  | nominal
  | ordinal
  | intervalScale
  | ratio
  deriving DecidableEq, Repr

namespace ScaleKind

def permitsArithmeticMean : ScaleKind → Bool
  | .intervalScale | .ratio => true
  | .nominal | .ordinal => false

def level : ScaleKind → Nat
  | .nominal => 0
  | .ordinal => 1
  | .intervalScale => 2
  | .ratio => 3

theorem permitsArithmeticMean_iff (s : ScaleKind) :
    s.permitsArithmeticMean = true ↔ s = .intervalScale ∨ s = .ratio := by
  cases s <;> simp [permitsArithmeticMean]

theorem permitsArithmeticMean_iff_level (s : ScaleKind) :
    s.permitsArithmeticMean = true ↔ 2 ≤ s.level := by
  cases s <;> decide

theorem nominal_ordinal_forbid_mean :
    ScaleKind.nominal.permitsArithmeticMean = false ∧
    ScaleKind.ordinal.permitsArithmeticMean = false := by
  decide

end ScaleKind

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

def canonicalize (c : Filter1Claim) : Filter1Claim :=
  match c.value with
  | .notAskable => { value := .notAskable, fde := .neither, consistency := .consistent }
  | _ => if c.fde.isGlut then { value := c.value, fde := .both, consistency := .contested } else c

def mergeCanonical (a b : Filter1Claim) : Filter1Claim :=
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

def mergeClaim (a b : Filter1Claim) : Filter1Claim :=
  if a == b then a else mergeCanonical a.canonicalize b.canonicalize

/-- Canonical Filter I invariant: `notAskable` has `(neither, consistent)` and gluts (`both`) are `contested`. -/
def isCanonical (c : Filter1Claim) : Prop :=
  (c.value = .notAskable → c.fde = .neither ∧ c.consistency = .consistent) ∧
  (c.fde = .both → c.consistency = .contested)

theorem canSeal_iff (c : Filter1Claim) :
    c.canSeal = true ↔
      (∃ v, c.value = .known v) ∧ c.fde ≠ .neither ∧ c.fde ≠ .both ∧ c.consistency = .consistent := by
  rcases c with ⟨v, f, k⟩
  cases v <;> cases f <;> cases k <;> simp [canSeal, CoddValue.isKnown, FdeState.isGap, FdeState.isGlut]

theorem canonicalize_isCanonical (c : Filter1Claim) : c.canonicalize.isCanonical := by
  rcases c with ⟨v, f, k⟩
  cases v <;> cases f <;> cases k <;> simp [canonicalize, isCanonical, FdeState.isGlut]

theorem canonicalize_eq_self {c : Filter1Claim} (hc : c.isCanonical) : c.canonicalize = c := by
  rcases c with ⟨v, f, k⟩
  cases v <;> cases f <;> cases k <;> simp_all [canonicalize, isCanonical, FdeState.isGlut]

theorem mergeCanonical_isCanonical (a b : Filter1Claim) : (mergeCanonical a b).isCanonical := by
  rcases a with ⟨va, fa, ca⟩; rcases b with ⟨vb, fb, cb⟩
  cases va <;> cases vb <;> simp only [mergeCanonical, isCanonical]
  all_goals try exact ⟨fun _ => ⟨rfl, rfl⟩, fun h => by cases h⟩
  case known.known x y =>
    by_cases h : x = y
    · subst h; simp only [beq_self_eq_true, ↓reduceIte]
      exact ⟨(fun h => by cases h), (fun h => by simp [(FdeState.isGlut_iff _).mpr h])⟩
    · simp [beq_false_of_ne h, FdeState.isGlut]
  all_goals
    first
    | (simp [FdeState.isGlut]; done)
    | exact ⟨(fun h => by cases h), (fun h => by simp [(FdeState.isGlut_iff _).mpr h])⟩

theorem mergeCanonical_idem (c : Filter1Claim) (hc : c.isCanonical) : mergeCanonical c c = c := by
  rcases c with ⟨v, f, k⟩
  cases v <;> cases f <;> cases k <;> simp_all [mergeCanonical, isCanonical, FdeState.infoJoin, FdeState.isGlut]

theorem mergeCanonical_comm (a b : Filter1Claim) : mergeCanonical a b = mergeCanonical b a := by
  rcases a with ⟨va, fa, ca⟩; rcases b with ⟨vb, fb, cb⟩
  cases va <;> cases vb <;> simp only [mergeCanonical]
  case known.known x y =>
    by_cases h : x = y
    · subst h
      simp only [beq_self_eq_true, ↓reduceIte, FdeState.infoJoin_comm fa fb]
      cases ca <;> cases cb <;> rfl
    · simp [beq_false_of_ne h, beq_false_of_ne (Ne.symm h), FdeState.isGlut]
  all_goals
    first
    | (simp [FdeState.isGlut]; done)
    | (rw [FdeState.infoJoin_comm fa fb]; cases ca <;> cases cb <;> rfl)

private theorem mergeCanonical_notAskable_left (a b : Filter1Claim) (h : a.value = .notAskable) :
    mergeCanonical a b = ⟨.notAskable, .neither, .consistent⟩ := by
  rcases a with ⟨va, _, _⟩; simp at h; subst h; simp [mergeCanonical]

private theorem mergeCanonical_notAskable_right (a b : Filter1Claim) (h : b.value = .notAskable) :
    mergeCanonical a b = ⟨.notAskable, .neither, .consistent⟩ := by
  rcases b with ⟨vb, _, _⟩; simp at h; subst h; cases va : a.value <;> simp [mergeCanonical, va]

private theorem mergeCanonical_same_val {va vb : CoddValue} (hne : va ≠ .notAskable) (heq : va = vb)
    (fa fb : FdeState) (ca cb : LocalConsistency) :
    mergeCanonical ⟨va, fa, ca⟩ ⟨vb, fb, cb⟩ =
      ⟨va, fa.infoJoin fb,
        if (fa.infoJoin fb).isGlut then .contested
        else match ca, cb with | .consistent, .consistent => .consistent | _, _ => .contested⟩ := by
  subst heq; cases va with | notAskable => exact absurd rfl hne | _ => simp [mergeCanonical]

private theorem mergeCanonical_diff_val {va vb : CoddValue} (ha : va ≠ .notAskable) (hb : vb ≠ .notAskable)
    (hdiff : va ≠ vb) (fa fb : FdeState) (ca cb : LocalConsistency) :
    mergeCanonical ⟨va, fa, ca⟩ ⟨vb, fb, cb⟩ = ⟨.applicableUnknown, .both, .contested⟩ := by
  cases va <;> cases vb <;> simp_all [mergeCanonical, FdeState.isGlut]

private theorem mergeCanonical_conflict_absorb (c : Filter1Claim) (hc : c.value ≠ .notAskable) :
    mergeCanonical ⟨.applicableUnknown, .both, .contested⟩ c = ⟨.applicableUnknown, .both, .contested⟩ := by
  rcases c with ⟨vc, _, _⟩
  cases vc with
  | notAskable => exact absurd rfl hc
  | applicableUnknown => simp [mergeCanonical, FdeState.infoJoin_both_left, FdeState.isGlut]
  | _ => simp [mergeCanonical, FdeState.isGlut]

private theorem isGlut_infoJoin_mono {x y : FdeState}
    (h : x.isGlut = true ∨ y.isGlut = true) : (x.infoJoin y).isGlut = true := by
  cases x <;> cases y <;> simp_all [FdeState.isGlut, FdeState.infoJoin]

theorem mergeCanonical_assoc (a b c : Filter1Claim) :
    mergeCanonical (mergeCanonical a b) c = mergeCanonical a (mergeCanonical b c) := by
  by_cases ha : a.value = .notAskable
  · have h1 := mergeCanonical_notAskable_left a b ha
    rw [h1, mergeCanonical_notAskable_left _ c (by simp), mergeCanonical_notAskable_left a _ ha]
  · by_cases hb : b.value = .notAskable
    · have h1 := mergeCanonical_notAskable_right a b hb
      have h2 := mergeCanonical_notAskable_left b c hb
      rw [h1, h2, mergeCanonical_notAskable_left _ c (by simp),
          mergeCanonical_notAskable_right a _ (by simp)]
    · by_cases hc : c.value = .notAskable
      · have h2 := mergeCanonical_notAskable_right b c hc
        rw [h2, mergeCanonical_notAskable_right _ c hc,
            mergeCanonical_notAskable_right a _ (by simp)]
      · rcases a with ⟨va, fa, ca⟩; rcases b with ⟨vb, fb, cb⟩; rcases c with ⟨vc, fc, cc⟩
        simp only at ha hb hc
        by_cases hab : va = vb <;> by_cases hbc : vb = vc
        · rw [mergeCanonical_same_val ha hab fa fb ca cb, mergeCanonical_same_val hb hbc fb fc cb cc,
              mergeCanonical_same_val ha (hab.trans hbc) (fa.infoJoin fb) fc _ cc,
              mergeCanonical_same_val ha hab fa (fb.infoJoin fc) ca _,
              FdeState.infoJoin_assoc fa fb fc]
          cases hab_g : (fa.infoJoin fb).isGlut
          · cases hbc_g : (fb.infoJoin fc).isGlut
            · cases ca <;> cases cb <;> cases cc <;> rfl
            · have hg : (fa.infoJoin (fb.infoJoin fc)).isGlut = true :=
                isGlut_infoJoin_mono (Or.inr hbc_g)
              simp [hg]
          · have hg : (fa.infoJoin (fb.infoJoin fc)).isGlut = true := by
              rw [← FdeState.infoJoin_assoc]; exact isGlut_infoJoin_mono (Or.inl hab_g)
            simp [hg]
        · have hac : va ≠ vc := fun h => hbc (hab.symm.trans h)
          rw [mergeCanonical_same_val ha hab fa fb ca cb, mergeCanonical_diff_val ha hc hac,
              mergeCanonical_diff_val hb hc hbc,
              mergeCanonical_comm ⟨va, fa, ca⟩ ⟨.applicableUnknown, .both, .contested⟩,
              mergeCanonical_conflict_absorb ⟨va, fa, ca⟩ ha]
        · rw [mergeCanonical_diff_val ha hb hab, mergeCanonical_conflict_absorb ⟨vc, fc, cc⟩ hc,
              mergeCanonical_same_val hb hbc fb fc cb cc, mergeCanonical_diff_val ha hb hab]
        · rw [mergeCanonical_diff_val ha hb hab, mergeCanonical_conflict_absorb ⟨vc, fc, cc⟩ hc,
              mergeCanonical_diff_val hb hc hbc, mergeCanonical_comm ⟨va, fa, ca⟩ _,
              mergeCanonical_conflict_absorb ⟨va, fa, ca⟩ ha]

private theorem mergeClaim_canL {a b : Filter1Claim} (ha : a.isCanonical) :
    mergeClaim a b = mergeCanonical a b.canonicalize := by
  by_cases h : a = b
  · subst h; simp [mergeClaim, canonicalize_eq_self ha, mergeCanonical_idem a ha]
  · simp [mergeClaim, beq_false_of_ne h, canonicalize_eq_self ha]

private theorem mergeClaim_canR {a b : Filter1Claim} (hb : b.isCanonical) :
    mergeClaim a b = mergeCanonical a.canonicalize b := by
  by_cases h : a = b
  · subst h; simp [mergeClaim, canonicalize_eq_self hb, mergeCanonical_idem a hb]
  · simp [mergeClaim, beq_false_of_ne h, canonicalize_eq_self hb]

theorem mergeClaim_idem (c : Filter1Claim) : mergeClaim c c = c := by simp [mergeClaim]

theorem mergeClaim_comm (a b : Filter1Claim) : mergeClaim a b = mergeClaim b a := by
  by_cases h : a = b
  · subst h; rfl
  · simp [mergeClaim, beq_false_of_ne h, beq_false_of_ne (Ne.symm h), mergeCanonical_comm]

theorem mergeClaim_assoc (a b c : Filter1Claim) :
    mergeClaim (mergeClaim a b) c = mergeClaim a (mergeClaim b c) := by
  by_cases hab : a = b <;> by_cases hbc : b = c
  · subst hab; subst hbc; simp [mergeClaim_idem]
  · subst hab
    have hbc' : mergeClaim a c = mergeCanonical a.canonicalize c.canonicalize := by
      simp [mergeClaim, beq_false_of_ne hbc]
    rw [mergeClaim_idem a, hbc', mergeClaim_canR (mergeCanonical_isCanonical _ _),
        ← mergeCanonical_assoc, mergeCanonical_idem _ (canonicalize_isCanonical a)]
  · subst hbc
    have hab' : mergeClaim a b = mergeCanonical a.canonicalize b.canonicalize := by
      simp [mergeClaim, beq_false_of_ne hab]
    rw [mergeClaim_idem b, hab', mergeClaim_canL (mergeCanonical_isCanonical _ _),
        mergeCanonical_assoc, mergeCanonical_idem _ (canonicalize_isCanonical b)]
  · have hab' : mergeClaim a b = mergeCanonical a.canonicalize b.canonicalize := by
      simp [mergeClaim, beq_false_of_ne hab]
    have hbc' : mergeClaim b c = mergeCanonical b.canonicalize c.canonicalize := by
      simp [mergeClaim, beq_false_of_ne hbc]
    rw [hab', hbc', mergeClaim_canL (mergeCanonical_isCanonical _ _),
        mergeClaim_canR (mergeCanonical_isCanonical _ _), mergeCanonical_assoc]

/-- Non-canonical `(Known(100), Both, Consistent)` now satisfies exact idempotence. -/
def nonCanonicalKnown100 : Filter1Claim :=
  { value := .known 100, fde := .both, consistency := .consistent }

theorem known100_both_consistent_idem :
    ¬ nonCanonicalKnown100.isCanonical ∧
    mergeClaim nonCanonicalKnown100 nonCanonicalKnown100 = nonCanonicalKnown100 :=
  ⟨fun h => by have := h.2 rfl; contradiction, mergeClaim_idem _⟩

theorem mergeClaim_discrepant_known_blocks_seal (x y : Int) (hxy : x ≠ y)
    (fa fb : FdeState) (ca cb : LocalConsistency) :
    let m := mergeClaim ⟨.known x, fa, ca⟩ ⟨.known y, fb, cb⟩
    m = ⟨.applicableUnknown, .both, .contested⟩ ∧ m.canSeal = false := by
  have hne : (⟨.known x, fa, ca⟩ : Filter1Claim) ≠ ⟨.known y, fb, cb⟩ := by
    intro h; injection h with hv; exact hxy (CoddValue.known.inj hv)
  cases fa <;> cases fb <;>
    simp [mergeClaim, beq_false_of_ne hne, canonicalize, mergeCanonical, hxy,
          FdeState.isGlut, canSeal, CoddValue.isKnown]

end Filter1Claim

end Stochology
