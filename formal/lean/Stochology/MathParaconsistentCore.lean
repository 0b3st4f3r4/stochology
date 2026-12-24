import Stochology.Basic

namespace Stochology

/-- Belnap--Dunn four-valued epistemic state (`FDE`) separating gaps from gluts (`paraconsistent.rs`). -/
inductive FdeState
  | neither
  | true
  | false
  | both
  deriving DecidableEq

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
  deriving DecidableEq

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
  deriving DecidableEq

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
  deriving DecidableEq

/-- Pre-decisional Filter I record pairing Codd missingness with Belnap--Dunn conflict tracking. -/
structure Filter1Claim where
  value : CoddValue
  fde : FdeState
  consistency : LocalConsistency
  deriving DecidableEq

namespace Filter1Claim

def canSeal (c : Filter1Claim) : Bool :=
  c.value.isKnown && !c.fde.isGap && !c.fde.isGlut && (c.consistency == .consistent)

def mergeCons : LocalConsistency → LocalConsistency → LocalConsistency
  | .consistent, .consistent => .consistent
  | _, _ => .contested

theorem mergeCons_idem (a : LocalConsistency) : mergeCons a a = a := by
  cases a <;> rfl

theorem mergeCons_comm (a b : LocalConsistency) : mergeCons a b = mergeCons b a := by
  cases a <;> cases b <;> rfl

theorem mergeCons_assoc (a b c : LocalConsistency) :
    mergeCons (mergeCons a b) c = mergeCons a (mergeCons b c) := by
  cases a <;> cases b <;> cases c <;> rfl

/-- `1A-tight` canonicalization: preserves `notAskable` alongside `both + contested`, normalizes
non-`notAskable` gluts to `(applicableUnknown, both, contested)`, and forces `contested` on
incoherent `(known _, neither)` and `(applicableUnknown, true | false)` pairs. -/
def canonicalize (c : Filter1Claim) : Filter1Claim :=
  match c.value, c.fde, c.consistency with
  | .notAskable, .neither, k => { value := .notAskable, fde := .neither, consistency := k }
  | .notAskable, _, _ => { value := .notAskable, fde := .both, consistency := .contested }
  | _, .both, _ => { value := .applicableUnknown, fde := .both, consistency := .contested }
  | .known x, .neither, _ => { value := .known x, fde := .neither, consistency := .contested }
  | .applicableUnknown, .true, _ => { value := .applicableUnknown, fde := .true, consistency := .contested }
  | .applicableUnknown, .false, _ => { value := .applicableUnknown, fde := .false, consistency := .contested }
  | v, f, k => { value := v, fde := f, consistency := k }

/-- Canonical Filter I invariant under `1A-tight`. -/
def isCanonical (c : Filter1Claim) : Prop :=
  (c.value = .notAskable → c.fde = .neither ∨ (c.fde = .both ∧ c.consistency = .contested)) ∧
  (c.value ≠ .notAskable → c.fde = .both → c.value = .applicableUnknown ∧ c.consistency = .contested) ∧
  (c.value.isKnown = true → c.fde = .neither → c.consistency = .contested) ∧
  (c.value = .applicableUnknown → (c.fde = .true ∨ c.fde = .false) → c.consistency = .contested)

private def isNotAskableOrUnknown : CoddValue → Bool
  | .notAskable | .applicableUnknown => true
  | _ => false

def valJoin? : CoddValue → CoddValue → Option CoddValue
  | .applicableUnknown, v => some v
  | v, .applicableUnknown => some v
  | .inapplicable, .inapplicable => some .inapplicable
  | .known x, .known y => if x == y then some (.known x) else none
  | _, _ => none

private theorem valJoin?_comm (a b : CoddValue) : valJoin? a b = valJoin? b a := by
  cases a <;> cases b <;> simp [valJoin?]
  rename_i x y
  by_cases hxy : x = y
  · subst hxy; rfl
  · simp [hxy, Ne.symm hxy]

private theorem valJoin?_assoc (a b c : CoddValue) :
    (valJoin? a b).bind (fun ab => valJoin? ab c) =
      (valJoin? b c).bind (fun bc => valJoin? a bc) := by
  cases a <;> cases b <;> cases c <;> simp [valJoin?]
  case known.known.known x y z =>
    by_cases hxy : x = y <;> by_cases hyz : y = z
    · subst hxy; subst hyz; simp
    · simp [hxy, hyz]
    · subst hyz; simp [hxy]
    · simp [hxy, hyz]
  all_goals
    rename_i x y
    by_cases hxy : x = y <;> simp [hxy]

/-- Core `1A-tight` semilattice join evaluated on canonicalized operands. -/
def mergeCanonicalCore (a b : Filter1Claim) : Filter1Claim :=
  let consJoin := mergeCons a.consistency b.consistency
  match a.value, b.value with
  | .notAskable, vb =>
    if a.fde == .neither && b.fde == .neither && isNotAskableOrUnknown vb then
      { value := .notAskable, fde := .neither, consistency := consJoin }
    else
      { value := .notAskable, fde := .both, consistency := .contested }
  | va, .notAskable =>
    if a.fde == .neither && b.fde == .neither && isNotAskableOrUnknown va then
      { value := .notAskable, fde := .neither, consistency := consJoin }
    else
      { value := .notAskable, fde := .both, consistency := .contested }
  | va, vb =>
    let fdeJoin := a.fde.infoJoin b.fde
    if fdeJoin == .both then
      { value := .applicableUnknown, fde := .both, consistency := .contested }
    else
      match valJoin? va vb with
      | some v => { value := v, fde := fdeJoin, consistency := consJoin }
      | none => { value := .applicableUnknown, fde := .both, consistency := .contested }

def mergeCanonical (a b : Filter1Claim) : Filter1Claim :=
  mergeCanonicalCore a.canonicalize b.canonicalize

def mergeClaim (a b : Filter1Claim) : Filter1Claim :=
  if a == b then a else mergeCanonical a b

theorem canSeal_iff (c : Filter1Claim) :
    c.canSeal = true ↔
      (∃ v, c.value = .known v) ∧ c.fde ≠ .neither ∧ c.fde ≠ .both ∧ c.consistency = .consistent := by
  rcases c with ⟨v, f, k⟩
  cases v <;> cases f <;> cases k <;> simp [canSeal, CoddValue.isKnown, FdeState.isGap, FdeState.isGlut]

theorem canonicalize_isCanonical (c : Filter1Claim) : c.canonicalize.isCanonical := by
  rcases c with ⟨v, f, k⟩
  cases v <;> cases f <;> cases k <;>
    simp [canonicalize, isCanonical, CoddValue.isKnown]

theorem canonicalize_eq_self {c : Filter1Claim} (hc : c.isCanonical) : c.canonicalize = c := by
  rcases c with ⟨v, f, k⟩
  rcases hc with ⟨h1, h2, h3, h4⟩
  cases v <;> cases f <;> cases k <;>
    simp_all [canonicalize, CoddValue.isKnown]

theorem canonicalize_idem (c : Filter1Claim) : c.canonicalize.canonicalize = c.canonicalize :=
  canonicalize_eq_self (canonicalize_isCanonical c)

theorem mergeCanonicalCore_isCanonical {a b : Filter1Claim} (ha : a.isCanonical) (hb : b.isCanonical) :
    (mergeCanonicalCore a b).isCanonical := by
  rcases a with ⟨va, fa, ca⟩
  rcases b with ⟨vb, fb, cb⟩
  rcases ha with ⟨ha1, ha2, ha3, ha4⟩
  rcases hb with ⟨hb1, hb2, hb3, hb4⟩
  cases va <;> cases vb <;> cases fa <;> cases fb <;> cases ca <;> cases cb <;>
    simp_all [mergeCanonicalCore, mergeCons, isNotAskableOrUnknown, valJoin?, FdeState.infoJoin,
      isCanonical, CoddValue.isKnown]
  all_goals
    try (rename_i x y; by_cases hxy : x = y <;> simp [hxy])

theorem mergeCanonical_isCanonical (a b : Filter1Claim) : (mergeCanonical a b).isCanonical :=
  mergeCanonicalCore_isCanonical (canonicalize_isCanonical a) (canonicalize_isCanonical b)

theorem mergeCanonicalCore_idem {c : Filter1Claim} (hc : c.isCanonical) :
    mergeCanonicalCore c c = c := by
  rcases c with ⟨v, f, k⟩
  rcases hc with ⟨h1, h2, h3, h4⟩
  cases v <;> cases f <;> cases k <;>
    simp_all [mergeCanonicalCore, mergeCons, isNotAskableOrUnknown, valJoin?, FdeState.infoJoin,
      CoddValue.isKnown]

theorem mergeCanonical_idem (c : Filter1Claim) (hc : c.isCanonical) : mergeCanonical c c = c := by
  simp only [mergeCanonical, canonicalize_eq_self hc]
  exact mergeCanonicalCore_idem hc

theorem mergeCanonicalCore_comm (a b : Filter1Claim) :
    mergeCanonicalCore a b = mergeCanonicalCore b a := by
  rcases a with ⟨va, fa, ca⟩
  rcases b with ⟨vb, fb, cb⟩
  cases va <;> cases vb <;>
    simp only [mergeCanonicalCore, isNotAskableOrUnknown, mergeCons_comm, FdeState.infoJoin_comm, valJoin?_comm]
  all_goals
    first
    | (rw [Bool.and_comm (fa == .neither) (fb == .neither)];
       cases fa <;> cases fb <;> cases ca <;> cases cb <;> rfl)
    | (case known.known x y =>
        by_cases hxy : x = y
        · subst hxy
          cases fa <;> cases fb <;> cases ca <;> cases cb <;> rfl
        · cases fa <;> cases fb <;> simp [beq_false_of_ne hxy, beq_false_of_ne (Ne.symm hxy), valJoin?, FdeState.infoJoin])
    | (cases fa <;> cases fb <;> cases ca <;> cases cb <;> rfl)

theorem mergeCanonical_comm (a b : Filter1Claim) : mergeCanonical a b = mergeCanonical b a :=
  mergeCanonicalCore_comm a.canonicalize b.canonicalize

private theorem mergeCanonicalCore_top_left (b : Filter1Claim) :
    mergeCanonicalCore ⟨.notAskable, .both, .contested⟩ b = ⟨.notAskable, .both, .contested⟩ := by
  rcases b with ⟨vb, fb, cb⟩
  cases vb <;> simp [mergeCanonicalCore]

private theorem mergeCanonicalCore_top_right (a : Filter1Claim) :
    mergeCanonicalCore a ⟨.notAskable, .both, .contested⟩ = ⟨.notAskable, .both, .contested⟩ := by
  rw [mergeCanonicalCore_comm]
  exact mergeCanonicalCore_top_left a

private def isCleanGapU (c : Filter1Claim) : Bool :=
  c.fde == .neither && isNotAskableOrUnknown c.value

private theorem mergeCanonicalCore_notAskable_neither_left (ka : LocalConsistency) (b : Filter1Claim) :
    mergeCanonicalCore ⟨.notAskable, .neither, ka⟩ b =
      if isCleanGapU b then
        ⟨.notAskable, .neither, mergeCons ka b.consistency⟩
      else
        ⟨.notAskable, .both, .contested⟩ := by
  rcases b with ⟨vb, fb, cb⟩
  cases vb <;> cases fb <;> cases ka <;> cases cb <;>
    simp [mergeCanonicalCore, isCleanGapU, isNotAskableOrUnknown, mergeCons]

private theorem mergeCanonicalCore_notAskable_neither_right (a : Filter1Claim) (kb : LocalConsistency) :
    mergeCanonicalCore a ⟨.notAskable, .neither, kb⟩ =
      if isCleanGapU a then
        ⟨.notAskable, .neither, mergeCons a.consistency kb⟩
      else
        ⟨.notAskable, .both, .contested⟩ := by
  rw [mergeCanonicalCore_comm, mergeCanonicalCore_notAskable_neither_left, mergeCons_comm]

private theorem isCleanGapU_mergeCanonicalCore (a b : Filter1Claim) :
    isCleanGapU (mergeCanonicalCore a b) = (isCleanGapU a && isCleanGapU b) := by
  rcases a with ⟨va, fa, ca⟩
  rcases b with ⟨vb, fb, cb⟩
  cases va <;> cases vb <;> cases fa <;> cases fb <;>
    simp [mergeCanonicalCore, isCleanGapU, isNotAskableOrUnknown, valJoin?, FdeState.infoJoin]
  all_goals
    first
    | decide
    | (rename_i x y; by_cases hxy : x = y <;> simp [hxy])

private theorem mergeCanonicalCore_cons_of_clean {x y : Filter1Claim}
    (hx : isCleanGapU x = true) (hy : isCleanGapU y = true) :
    (mergeCanonicalCore x y).consistency = mergeCons x.consistency y.consistency := by
  rcases x with ⟨vx, fx, cx⟩
  rcases y with ⟨vy, fy, cy⟩
  cases vx <;> cases vy <;> cases fx <;> cases fy <;>
    simp_all [isCleanGapU, isNotAskableOrUnknown, mergeCanonicalCore, valJoin?, FdeState.infoJoin]

private theorem mergeCanonicalCore_no_notAskable_eq {a b : Filter1Claim}
    (ha : a.value ≠ .notAskable) (hb : b.value ≠ .notAskable) :
    mergeCanonicalCore a b =
      if (a.fde.infoJoin b.fde) == .both then
        ⟨.applicableUnknown, .both, .contested⟩
      else
        match valJoin? a.value b.value with
        | some v => ⟨v, a.fde.infoJoin b.fde, mergeCons a.consistency b.consistency⟩
        | none => ⟨.applicableUnknown, .both, .contested⟩ := by
  rcases a with ⟨va, fa, ca⟩
  rcases b with ⟨vb, fb, cb⟩
  cases va with
  | notAskable => exact absurd rfl ha
  | _ => cases vb with
    | notAskable => exact absurd rfl hb
    | _ => simp [mergeCanonicalCore]

private theorem infoJoin_eq_both_left {x y : FdeState} (h : x.infoJoin y = .both) (z : FdeState) :
    (x.infoJoin y).infoJoin z = .both := by
  rw [h]; cases z <;> rfl

private theorem infoJoin_eq_both_right {y z : FdeState} (h : y.infoJoin z = .both) (x : FdeState) :
    x.infoJoin (y.infoJoin z) = .both := by
  rw [h]; cases x <;> rfl

private theorem valJoin?_ne_notAskable {a b v : CoddValue}
    (ha : a ≠ .notAskable) (hb : b ≠ .notAskable) (h : valJoin? a b = some v) :
    v ≠ .notAskable := by
  cases a <;> cases b <;> simp [valJoin?] at h <;>
    intro hv <;> subst hv <;> simp_all

private theorem mergeCanonicalCore_ne_notAskable {a b : Filter1Claim}
    (ha : a.value ≠ .notAskable) (hb : b.value ≠ .notAskable) :
    (mergeCanonicalCore a b).value ≠ .notAskable := by
  rw [mergeCanonicalCore_no_notAskable_eq ha hb]
  split
  · simp
  · cases h : valJoin? a.value b.value with
    | none => simp
    | some v => exact valJoin?_ne_notAskable ha hb h

private theorem mergeCanonicalCore_assoc_no_notAskable {a b c : Filter1Claim}
    (ha : a.value ≠ .notAskable) (hb : b.value ≠ .notAskable) (hc : c.value ≠ .notAskable) :
    mergeCanonicalCore (mergeCanonicalCore a b) c = mergeCanonicalCore a (mergeCanonicalCore b c) := by
  have hab_no : (mergeCanonicalCore a b).value ≠ .notAskable :=
    mergeCanonicalCore_ne_notAskable ha hb
  have hbc_no : (mergeCanonicalCore b c).value ≠ .notAskable :=
    mergeCanonicalCore_ne_notAskable hb hc
  rw [mergeCanonicalCore_no_notAskable_eq hab_no hc, mergeCanonicalCore_no_notAskable_eq ha hb,
      mergeCanonicalCore_no_notAskable_eq ha hbc_no, mergeCanonicalCore_no_notAskable_eq hb hc]
  by_cases hfab : a.fde.infoJoin b.fde = .both <;> by_cases hfbc : b.fde.infoJoin c.fde = .both
  · have h1 : (a.fde.infoJoin b.fde).infoJoin c.fde = .both := infoJoin_eq_both_left hfab c.fde
    have h2 : a.fde.infoJoin (b.fde.infoJoin c.fde) = .both := infoJoin_eq_both_right hfbc a.fde
    simp [hfab, hfbc, FdeState.infoJoin_both_left, FdeState.infoJoin_both_right]
  · have h1 : (a.fde.infoJoin b.fde).infoJoin c.fde = .both := infoJoin_eq_both_left hfab c.fde
    have h2 : a.fde.infoJoin (b.fde.infoJoin c.fde) = .both := by
      rw [← FdeState.infoJoin_assoc]; exact h1
    cases hbcV : valJoin? b.value c.value <;>
      simp [hfab, hfbc, h2, FdeState.infoJoin_both_left, FdeState.infoJoin_both_right]
  · have h2 : a.fde.infoJoin (b.fde.infoJoin c.fde) = .both := infoJoin_eq_both_right hfbc a.fde
    have h1 : (a.fde.infoJoin b.fde).infoJoin c.fde = .both := by
      rw [FdeState.infoJoin_assoc]; exact h2
    cases habV : valJoin? a.value b.value <;>
      simp [hfab, hfbc, h1, FdeState.infoJoin_both_left, FdeState.infoJoin_both_right]
  · have hbind := valJoin?_assoc a.value b.value c.value
    cases habV : valJoin? a.value b.value <;> cases hbcV : valJoin? b.value c.value <;>
      simp [hfab, hfbc, habV, hbcV, FdeState.infoJoin_assoc, mergeCons_assoc,
        FdeState.infoJoin_both_left, FdeState.infoJoin_both_right] at hbind ⊢
    · rw [← hbind]
      simp
    · rw [hbind]
      simp
    · rename_i vab vbc
      rw [hbind]

theorem mergeCanonicalCore_assoc {a b c : Filter1Claim}
    (ha : a.isCanonical) (hb : b.isCanonical) (hc : c.isCanonical) :
    mergeCanonicalCore (mergeCanonicalCore a b) c = mergeCanonicalCore a (mergeCanonicalCore b c) := by
  by_cases haN : a.value = .notAskable
  · rcases ha.1 haN with hfa | ⟨hfa, hca⟩
    · rcases a with ⟨va, fa, ca⟩; simp at haN hfa; subst haN; subst hfa
      rw [mergeCanonicalCore_notAskable_neither_left,
          mergeCanonicalCore_notAskable_neither_left,
          isCleanGapU_mergeCanonicalCore]
      by_cases hbClean : isCleanGapU b <;> by_cases hcClean : isCleanGapU c <;>
        simp [hbClean, hcClean, mergeCanonicalCore_top_left, mergeCanonicalCore_notAskable_neither_left,
              mergeCanonicalCore_cons_of_clean, mergeCons_assoc]
    · rcases a with ⟨va, fa, ca⟩; simp at haN hfa hca; subst haN; subst hfa; subst hca
      rw [mergeCanonicalCore_top_left, mergeCanonicalCore_top_left, mergeCanonicalCore_top_left]
  · by_cases hbN : b.value = .notAskable
    · rcases hb.1 hbN with hfb | ⟨hfb, hcb⟩
      · rcases b with ⟨vb, fb, cb⟩; simp at hbN hfb; subst hbN; subst hfb
        rw [mergeCanonicalCore_notAskable_neither_right, mergeCanonicalCore_notAskable_neither_left]
        by_cases haClean : isCleanGapU a <;> by_cases hcClean : isCleanGapU c <;>
          simp [haClean, hcClean, mergeCanonicalCore_top_left, mergeCanonicalCore_top_right,
                mergeCanonicalCore_notAskable_neither_left, mergeCanonicalCore_notAskable_neither_right,
                mergeCons_assoc]
      · rcases b with ⟨vb, fb, cb⟩; simp at hbN hfb hcb; subst hbN; subst hfb; subst hcb
        simp [mergeCanonicalCore_top_left, mergeCanonicalCore_top_right]
    · by_cases hcN : c.value = .notAskable
      · rcases hc.1 hcN with hfc | ⟨hfc, hcc⟩
        · rcases c with ⟨vc, fc, cc⟩; simp at hcN hfc; subst hcN; subst hfc
          rw [mergeCanonicalCore_notAskable_neither_right,
              mergeCanonicalCore_notAskable_neither_right,
              isCleanGapU_mergeCanonicalCore]
          by_cases haClean : isCleanGapU a <;> by_cases hbClean : isCleanGapU b <;>
            simp [haClean, hbClean, mergeCanonicalCore_top_right,
                  mergeCanonicalCore_notAskable_neither_right, mergeCanonicalCore_cons_of_clean,
                  mergeCons_assoc]
        · rcases c with ⟨vc, fc, cc⟩; simp at hcN hfc hcc; subst hcN; subst hfc; subst hcc
          rw [mergeCanonicalCore_top_right, mergeCanonicalCore_top_right, mergeCanonicalCore_top_right]
      · exact mergeCanonicalCore_assoc_no_notAskable haN hbN hcN

theorem mergeCanonical_assoc (a b c : Filter1Claim) :
    mergeCanonical (mergeCanonical a b) c = mergeCanonical a (mergeCanonical b c) := by
  simp only [mergeCanonical]
  rw [canonicalize_eq_self (mergeCanonicalCore_isCanonical (canonicalize_isCanonical a) (canonicalize_isCanonical b)),
      canonicalize_eq_self (mergeCanonicalCore_isCanonical (canonicalize_isCanonical b) (canonicalize_isCanonical c))]
  exact mergeCanonicalCore_assoc (canonicalize_isCanonical a) (canonicalize_isCanonical b) (canonicalize_isCanonical c)

private theorem mergeClaim_canL {a b : Filter1Claim} (ha : a.isCanonical) :
    mergeClaim a b = mergeCanonical a b.canonicalize := by
  by_cases h : a = b
  · subst h
    simp [mergeClaim, mergeCanonical, canonicalize_eq_self ha, mergeCanonicalCore_idem ha]
  · simp [mergeClaim, beq_false_of_ne h, mergeCanonical, canonicalize_eq_self ha, canonicalize_idem]

private theorem mergeClaim_canR {a b : Filter1Claim} (hb : b.isCanonical) :
    mergeClaim a b = mergeCanonical a.canonicalize b := by
  by_cases h : a = b
  · subst h
    simp [mergeClaim, mergeCanonical, canonicalize_eq_self hb, mergeCanonicalCore_idem hb]
  · simp [mergeClaim, beq_false_of_ne h, mergeCanonical, canonicalize_eq_self hb, canonicalize_idem]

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
    have hbc' : mergeClaim a c = mergeCanonical a c := by
      simp [mergeClaim, beq_false_of_ne hbc]
    rw [mergeClaim_idem a, hbc', mergeClaim_canR (mergeCanonical_isCanonical _ _)]
    have h1 : mergeCanonical a.canonicalize (mergeCanonical a c) =
        mergeCanonical a (mergeCanonical a c) := by
      simp [mergeCanonical, canonicalize_idem]
    rw [h1, ← mergeCanonical_assoc]
    have h2 : mergeCanonical (mergeCanonical a a) c = mergeCanonical a c := by
      simp only [mergeCanonical, canonicalize_eq_self (mergeCanonicalCore_isCanonical (canonicalize_isCanonical a) (canonicalize_isCanonical a))]
      rw [mergeCanonicalCore_idem (canonicalize_isCanonical a)]
    exact h2.symm
  · subst hbc
    have hab' : mergeClaim a b = mergeCanonical a b := by
      simp [mergeClaim, beq_false_of_ne hab]
    rw [mergeClaim_idem b, hab', mergeClaim_canL (mergeCanonical_isCanonical _ _)]
    have h1 : mergeCanonical (mergeCanonical a b) b.canonicalize =
        mergeCanonical (mergeCanonical a b) b := by
      simp [mergeCanonical, canonicalize_idem]
    rw [h1, mergeCanonical_assoc]
    have h2 : mergeCanonical a (mergeCanonical b b) = mergeCanonical a b := by
      simp only [mergeCanonical, canonicalize_eq_self (mergeCanonicalCore_isCanonical (canonicalize_isCanonical b) (canonicalize_isCanonical b))]
      rw [mergeCanonicalCore_idem (canonicalize_isCanonical b)]
    exact h2
  · have hab' : mergeClaim a b = mergeCanonical a b := by
      simp [mergeClaim, beq_false_of_ne hab]
    have hbc' : mergeClaim b c = mergeCanonical b c := by
      simp [mergeClaim, beq_false_of_ne hbc]
    rw [hab', hbc', mergeClaim_canL (mergeCanonical_isCanonical _ _),
        mergeClaim_canR (mergeCanonical_isCanonical _ _)]
    have hL : mergeCanonical (mergeCanonical a b) c.canonicalize = mergeCanonical (mergeCanonical a b) c := by
      simp [mergeCanonical, canonicalize_idem]
    have hR : mergeCanonical a.canonicalize (mergeCanonical b c) = mergeCanonical a (mergeCanonical b c) := by
      simp [mergeCanonical, canonicalize_idem]
    rw [hL, hR, mergeCanonical_assoc]

/-- Non-canonical `(Known(100), Both, Consistent)` still satisfies exact idempotence. -/
def nonCanonicalKnown100 : Filter1Claim :=
  { value := .known 100, fde := .both, consistency := .consistent }

theorem known100_both_consistent_idem :
    ¬ nonCanonicalKnown100.isCanonical ∧
    mergeClaim nonCanonicalKnown100 nonCanonicalKnown100 = nonCanonicalKnown100 := by
  refine ⟨?_, mergeClaim_idem _⟩
  intro h
  have h1 := (h.2.1 (by decide) rfl).1
  contradiction

theorem mergeClaim_discrepant_known_blocks_seal (x y : Int) (hxy : x ≠ y)
    (fa fb : FdeState) (ca cb : LocalConsistency) :
    let m := mergeClaim ⟨.known x, fa, ca⟩ ⟨.known y, fb, cb⟩
    m = ⟨.applicableUnknown, .both, .contested⟩ ∧ m.canSeal = false := by
  have hne : (⟨.known x, fa, ca⟩ : Filter1Claim) ≠ ⟨.known y, fb, cb⟩ := by
    intro h; injection h with hv; exact hxy (CoddValue.known.inj hv)
  cases fa <;> cases fb <;> cases ca <;> cases cb <;>
    simp [mergeClaim, beq_false_of_ne hne, canonicalize, mergeCanonical, mergeCanonicalCore,
      valJoin?, beq_false_of_ne hxy, FdeState.infoJoin, canSeal, CoddValue.isKnown, FdeState.isGap, FdeState.isGlut]

/-- `C1-a`: `Known(x, True, Consistent) U (ApplicableUnknown, Neither, Consistent)` preserves `Known x`. -/
theorem known_plus_gap_preserves_known_canonical (x : Int) :
    mergeClaim ⟨.known x, .true, .consistent⟩ ⟨.applicableUnknown, .neither, .consistent⟩ =
      ⟨.known x, .true, .consistent⟩ := by
  have hne : (⟨.known x, .true, .consistent⟩ : Filter1Claim) ≠ ⟨.applicableUnknown, .neither, .consistent⟩ := by
    intro h; cases h
  simp [mergeClaim, beq_false_of_ne hne, canonicalize, mergeCanonical, mergeCanonicalCore,
    valJoin?, mergeCons, FdeState.infoJoin]

/-- `C1-b`: `NotAskable` merged with a glut preserves both `NotAskable` and `both + contested`. -/
theorem notAskable_plus_glut_preserves_notAskable_and_glut :
    mergeClaim ⟨.notAskable, .neither, .consistent⟩ ⟨.applicableUnknown, .both, .contested⟩ =
      ⟨.notAskable, .both, .contested⟩ := by
  decide

/-- `1A-tight` soundness: merging two unsealable claims never fabricates sealability. -/
theorem mergeClaim_no_seal_from_unsealable (a b : Filter1Claim)
    (ha : a.canSeal = false) (hb : b.canSeal = false) :
    (mergeClaim a b).canSeal = false := by
  by_cases hab : a = b
  · subst hab; simp [mergeClaim_idem, ha]
  · simp only [mergeClaim, beq_false_of_ne hab, mergeCanonical]
    rcases a with ⟨va, fa, ca⟩
    rcases b with ⟨vb, fb, cb⟩
    cases va <;> cases vb <;> cases fa <;> cases fb <;> cases ca <;> cases cb <;>
      simp_all [canSeal, CoddValue.isKnown, FdeState.isGap, FdeState.isGlut,
        canonicalize, mergeCanonicalCore, isNotAskableOrUnknown, valJoin?, mergeCons, FdeState.infoJoin]
    all_goals
      rename_i x y
      by_cases hxy : x = y <;>
        simp_all

end Filter1Claim

end Stochology
