import Stochology.Basic

namespace Stochology

/-- Domain, capacity, or quorum validation failure mirroring `stoch_crdt::CrdtError`. -/
inductive CrdtError
  | invalidDomain
  | capacityFull
  | quorumViolation
  deriving DecidableEq

/-- Grow-only set of consumed linear authorization identifiers (`stoch_crdt::SpentCapabilities`). -/
structure SpentCapabilities where
  spent : Nat → Bool

namespace SpentCapabilities

def empty : SpentCapabilities := ⟨fun _ => false⟩

def isSpent (s : SpentCapabilities) (capId : Nat) : Bool := s.spent capId

def consume (s : SpentCapabilities) (capId : Nat) : Bool × SpentCapabilities :=
  (!s.spent capId, ⟨fun x => s.spent x || x == capId⟩)

def join (a b : SpentCapabilities) : SpentCapabilities :=
  ⟨fun x => a.spent x || b.spent x⟩

@[ext]
theorem ext {a b : SpentCapabilities} (h : ∀ x, a.spent x = b.spent x) : a = b := by
  cases a; cases b; simp only [mk.injEq]; exact funext h

theorem join_assoc (a b c : SpentCapabilities) :
    join (join a b) c = join a (join b c) := by
  ext x; simp [join, Bool.or_assoc]

theorem join_comm (a b : SpentCapabilities) : join a b = join b a := by
  ext x; simp [join, Bool.or_comm]

theorem join_idem (a : SpentCapabilities) : join a a = a := by
  ext x; simp [join]

theorem consume_fresh (s : SpentCapabilities) (c : Nat) (h : s.isSpent c = false) :
    (s.consume c).1 = true ∧ (s.consume c).2.isSpent c = true := by
  dsimp [isSpent] at h
  simp [consume, isSpent, h]

theorem consume_replay (s : SpentCapabilities) (c : Nat) (h : s.isSpent c = true) :
    (s.consume c).1 = false ∧ (s.consume c).2 = s := by
  dsimp [isSpent] at h
  refine ⟨by simp [consume, h], ?_⟩
  ext x
  by_cases hx : x == c
  · have hxc : x = c := eq_of_beq hx
    subst hxc; simp [consume, h]
  · simp [consume, hx]

theorem consume_twice (s : SpentCapabilities) (c : Nat) :
    let s1 := (s.consume c).2
    (s1.consume c).1 = false ∧ (s1.consume c).2 = s1 := by
  intro s1
  have hs1 : s1.isSpent c = true := by simp [s1, consume, isSpent]
  exact consume_replay s1 c hs1

theorem join_preserves_spent (a b : SpentCapabilities) (c : Nat) :
    (join a b).isSpent c = true ↔ a.isSpent c = true ∨ b.isSpent c = true := by
  simp [join, isSpent, Bool.or_eq_true]

theorem consume_monotone (s : SpentCapabilities) (c x : Nat) (h : s.isSpent x = true) :
    (s.consume c).2.isSpent x = true := by
  dsimp [isSpent] at h
  simp [consume, isSpent, h]

end SpentCapabilities

/-- Causal-conservative replicated epoch summary state (`stoch_crdt::LeontiefEpochState`). -/
structure LeontiefEpochState where
  epoch : Nat
  minSEpi : Int
  minSVital : Int
  minSGov : Int
  spentCapabilities : SpentCapabilities

namespace LeontiefEpochState

def mkFresh (epoch : Nat) (e v g : Int) : LeontiefEpochState :=
  ⟨epoch, e, v, g, SpentCapabilities.empty⟩

def leontiefFloor (s : LeontiefEpochState) : Int :=
  min3 s.minSEpi s.minSVital s.minSGov

def join (a b : LeontiefEpochState) : LeontiefEpochState :=
  let caps := a.spentCapabilities.join b.spentCapabilities
  if b.epoch > a.epoch then
    { b with spentCapabilities := caps }
  else if b.epoch == a.epoch then
    { epoch := a.epoch
      minSEpi := min a.minSEpi b.minSEpi
      minSVital := min a.minSVital b.minSVital
      minSGov := min a.minSGov b.minSGov
      spentCapabilities := caps }
  else
    { a with spentCapabilities := caps }

@[ext]
theorem ext {a b : LeontiefEpochState}
    (h1 : a.epoch = b.epoch) (h2 : a.minSEpi = b.minSEpi)
    (h3 : a.minSVital = b.minSVital) (h4 : a.minSGov = b.minSGov)
    (h5 : a.spentCapabilities = b.spentCapabilities) : a = b := by
  cases a; cases b; simp_all

private theorem join_lt_left {a b : LeontiefEpochState} (h : a.epoch < b.epoch) :
    join a b = { b with spentCapabilities := a.spentCapabilities.join b.spentCapabilities } := by
  dsimp only [join]; simp [h]

private theorem join_lt_right {a b : LeontiefEpochState} (h : b.epoch < a.epoch) :
    join a b = { a with spentCapabilities := a.spentCapabilities.join b.spentCapabilities } := by
  dsimp only [join]
  have h1 : ¬ (b.epoch > a.epoch) := by omega
  have h2 : (b.epoch == a.epoch) = false := beq_false_of_ne (by omega)
  simp [h1, h2]

private theorem join_eq_epoch {a b : LeontiefEpochState} (h : a.epoch = b.epoch) :
    join a b =
      { epoch := a.epoch
        minSEpi := min a.minSEpi b.minSEpi
        minSVital := min a.minSVital b.minSVital
        minSGov := min a.minSGov b.minSGov
        spentCapabilities := a.spentCapabilities.join b.spentCapabilities } := by
  dsimp only [join]
  simp [h, Nat.lt_irrefl]

private theorem epoch_join_eq_max (a b : LeontiefEpochState) :
    (a.join b).epoch = max a.epoch b.epoch := by
  dsimp only [join]
  split
  · dsimp only; omega
  · split <;> dsimp only <;> omega

private theorem caps_join (a b : LeontiefEpochState) :
    (a.join b).spentCapabilities = a.spentCapabilities.join b.spentCapabilities := by
  dsimp only [join]
  split
  · rfl
  · split <;> rfl

theorem join_assoc (a b c : LeontiefEpochState) :
    join (join a b) c = join a (join b c) := by
  rcases Nat.lt_trichotomy a.epoch b.epoch with hab | hab | hab <;>
    rcases Nat.lt_trichotomy b.epoch c.epoch with hbc | hbc | hbc
  · rw [join_lt_left (a := join a b) (b := c) (by rw [epoch_join_eq_max]; omega),
        join_lt_left (a := a) (b := join b c) (by rw [epoch_join_eq_max]; omega),
        join_lt_left hbc]
    exact LeontiefEpochState.ext rfl rfl rfl rfl (by simp [caps_join, SpentCapabilities.join_assoc])
  · rw [join_eq_epoch (a := join a b) (b := c) (by rw [epoch_join_eq_max]; omega),
        join_lt_left (a := a) (b := join b c) (by rw [epoch_join_eq_max]; omega),
        join_lt_left hab, join_eq_epoch hbc]
    exact LeontiefEpochState.ext rfl rfl rfl rfl (SpentCapabilities.join_assoc _ _ _)
  · rw [join_lt_right (a := join a b) (b := c) (by rw [epoch_join_eq_max]; omega),
        join_lt_left (a := a) (b := join b c) (by rw [epoch_join_eq_max]; omega),
        join_lt_left hab, join_lt_right hbc]
    exact LeontiefEpochState.ext rfl rfl rfl rfl (SpentCapabilities.join_assoc _ _ _)
  · rw [join_lt_left (a := join a b) (b := c) (by rw [epoch_join_eq_max]; omega),
        join_lt_left (a := a) (b := join b c) (by rw [epoch_join_eq_max]; omega),
        join_lt_left hbc]
    exact LeontiefEpochState.ext rfl rfl rfl rfl (by simp [caps_join, SpentCapabilities.join_assoc])
  · rw [join_eq_epoch (a := join a b) (b := c) (by rw [epoch_join_eq_max]; omega),
        join_eq_epoch (a := a) (b := join b c) (by rw [epoch_join_eq_max]; omega),
        join_eq_epoch hab, join_eq_epoch hbc]
    exact LeontiefEpochState.ext rfl (Int.min_assoc _ _ _) (Int.min_assoc _ _ _)
      (Int.min_assoc _ _ _) (SpentCapabilities.join_assoc _ _ _)
  · rw [join_lt_right (a := join a b) (b := c) (by rw [epoch_join_eq_max]; omega),
        join_eq_epoch (a := a) (b := join b c) (by rw [epoch_join_eq_max]; omega),
        join_eq_epoch hab, join_lt_right hbc]
    exact LeontiefEpochState.ext rfl rfl rfl rfl (SpentCapabilities.join_assoc _ _ _)
  · rcases Nat.lt_trichotomy a.epoch c.epoch with hac | hac | hac
    · rw [join_lt_left (a := join a b) (b := c) (by rw [epoch_join_eq_max]; omega),
          join_lt_left (a := a) (b := join b c) (by rw [epoch_join_eq_max]; omega),
          join_lt_left hbc]
      exact LeontiefEpochState.ext rfl rfl rfl rfl (by simp [caps_join, SpentCapabilities.join_assoc])
    · rw [join_eq_epoch (a := join a b) (b := c) (by rw [epoch_join_eq_max]; omega),
          join_eq_epoch (a := a) (b := join b c) (by rw [epoch_join_eq_max]; omega),
          join_lt_right hab, join_lt_left hbc]
      exact LeontiefEpochState.ext rfl rfl rfl rfl (SpentCapabilities.join_assoc _ _ _)
    · rw [join_lt_right (a := join a b) (b := c) (by rw [epoch_join_eq_max]; omega),
          join_lt_right (a := a) (b := join b c) (by rw [epoch_join_eq_max]; omega),
          join_lt_right hab]
      exact LeontiefEpochState.ext rfl rfl rfl rfl (by simp [caps_join, SpentCapabilities.join_assoc])
  · rw [join_lt_right (a := join a b) (b := c) (by rw [epoch_join_eq_max]; omega),
        join_lt_right (a := a) (b := join b c) (by rw [epoch_join_eq_max]; omega),
        join_lt_right hab]
    exact LeontiefEpochState.ext rfl rfl rfl rfl (by simp [caps_join, SpentCapabilities.join_assoc])
  · rw [join_lt_right (a := join a b) (b := c) (by rw [epoch_join_eq_max]; omega),
        join_lt_right (a := a) (b := join b c) (by rw [epoch_join_eq_max]; omega),
        join_lt_right hab]
    exact LeontiefEpochState.ext rfl rfl rfl rfl (by simp [caps_join, SpentCapabilities.join_assoc])

theorem join_comm (a b : LeontiefEpochState) : join a b = join b a := by
  rcases Nat.lt_trichotomy a.epoch b.epoch with h | h | h
  · rw [join_lt_left h, join_lt_right h]
    exact LeontiefEpochState.ext rfl rfl rfl rfl (SpentCapabilities.join_comm _ _)
  · rw [join_eq_epoch h, join_eq_epoch h.symm]
    exact LeontiefEpochState.ext h (Int.min_comm _ _) (Int.min_comm _ _) (Int.min_comm _ _)
      (SpentCapabilities.join_comm _ _)
  · rw [join_lt_right h, join_lt_left h]
    exact LeontiefEpochState.ext rfl rfl rfl rfl (SpentCapabilities.join_comm _ _)

theorem join_idem (a : LeontiefEpochState) : join a a = a := by
  simp [join, Nat.lt_irrefl, SpentCapabilities.join_idem]

theorem floor_same_epoch (a b : LeontiefEpochState) (h : a.epoch = b.epoch) :
    (join a b).leontiefFloor = min a.leontiefFloor b.leontiefFloor := by
  have hlc : ∀ x y z : Int, min x (min y z) = min y (min x z) := fun x y z => by
    rw [← Int.min_assoc, Int.min_comm x y, Int.min_assoc]
  simp only [join_eq_epoch h, leontiefFloor, min3_eq_min]
  rw [Int.min_assoc, Int.min_assoc a.minSVital, hlc b.minSVital, ← Int.min_assoc a.minSVital,
      hlc b.minSEpi, ← Int.min_assoc a.minSEpi]

def floorsInUnitRange (s : LeontiefEpochState) : Bool :=
  0 ≤ s.minSEpi && s.minSEpi ≤ scale &&
  0 ≤ s.minSVital && s.minSVital ≤ scale &&
  0 ≤ s.minSGov && s.minSGov ≤ scale

/-- Authorized merge matching `stoch_crdt::LeontiefEpochState::join_if_authorized`:
checks `[0, scale]` bounds on `other` and rejects unauthenticated epoch jumps. -/
def joinIfAuthorized (localState other : LeontiefEpochState) (epochVerified : Bool) :
    Except CrdtError LeontiefEpochState :=
  if !other.floorsInUnitRange then .error .invalidDomain
  else if other.epoch > localState.epoch && !epochVerified then .error .quorumViolation
  else .ok (localState.join other)

theorem joinIfAuthorized_rejects_out_of_range (a b : LeontiefEpochState) (v : Bool)
    (h : b.floorsInUnitRange = false) :
    joinIfAuthorized a b v = .error .invalidDomain := by
  simp [joinIfAuthorized, h]

theorem joinIfAuthorized_blocks_unauthenticated_advance (a b : LeontiefEpochState)
    (hdom : b.floorsInUnitRange = true) (hadv : b.epoch > a.epoch) :
    joinIfAuthorized a b false = .error .quorumViolation := by
  simp [joinIfAuthorized, hdom, hadv]

theorem joinIfAuthorized_same_epoch_matches_join (a b : LeontiefEpochState)
    (hdom : b.floorsInUnitRange = true) (heq : b.epoch ≤ a.epoch) :
    joinIfAuthorized a b false = .ok (a.join b) := by
  simp [joinIfAuthorized, hdom, show ¬(b.epoch > a.epoch) by omega]

theorem joinIfAuthorized_verified_advance_matches_join (a b : LeontiefEpochState)
    (hdom : b.floorsInUnitRange = true) :
    joinIfAuthorized a b true = .ok (a.join b) := by
  simp [joinIfAuthorized, hdom]

theorem joinIfAuthorized_preserves_floors_in_unit_range {a b out : LeontiefEpochState}
    {v : Bool} (ha : a.floorsInUnitRange = true) (hb : b.floorsInUnitRange = true)
    (hok : joinIfAuthorized a b v = .ok out) : out.floorsInUnitRange = true := by
  unfold joinIfAuthorized at hok
  simp only [hb, Bool.not_true, Bool.false_eq_true, ↓reduceIte] at hok
  split at hok
  · contradiction
  · cases hok
    simp only [join]
    split
    · simpa [floorsInUnitRange] using hb
    · split
      · simp only [floorsInUnitRange, Bool.and_eq_true, decide_eq_true_eq] at ha hb ⊢
        omega
      · simpa [floorsInUnitRange] using ha

end LeontiefEpochState

/-- Quorum-signed certificate metadata authorizing an epoch advance
(`stoch_crdt::EpochTransitionCert`; cryptographic signature verified host-side). -/
structure EpochTransitionCert where
  fromEpoch : Nat
  toEpoch : Nat
  minSEpi : Int
  minSVital : Int
  minSGov : Int
  groupVkDigest : Nat
  txTs : Nat
  deriving DecidableEq

def EpochTransitionCert.floorsInUnitRange (c : EpochTransitionCert) : Bool :=
  0 ≤ c.minSEpi && c.minSEpi ≤ scale &&
  0 ≤ c.minSVital && c.minSVital ≤ scale &&
  0 ≤ c.minSGov && c.minSGov ≤ scale

/-- Clock-free monotonic rehabilitation phase (`stoch_crdt::ExilePhase`). -/
inductive ExilePhase
  | quarantined
  | canary
  | pharmacovigilance
  | active
  deriving DecidableEq

namespace ExilePhase

def toNat : ExilePhase → Nat
  | .quarantined => 0
  | .canary => 1
  | .pharmacovigilance => 2
  | .active => 3

def hasWitnessPower : ExilePhase → Bool
  | .active => true
  | _ => false

def conductanceCapMillionths : ExilePhase → Int
  | .active => scale
  | .pharmacovigilance => 350000
  | .canary => 50000
  | .quarantined => 0

def witnessWeight (p : ExilePhase) (nominal : Nat) : Nat :=
  if p.hasWitnessPower then nominal else 0

theorem pharmacovigilance_zero_witness_weight (w : Nat) :
    witnessWeight .pharmacovigilance w = 0 := rfl

theorem probation_zero_witness_weight {p : ExilePhase} (hp : p ≠ .active) (w : Nat) :
    witnessWeight p w = 0 := by
  cases p <;> simp_all [witnessWeight, hasWitnessPower]

theorem active_witness_weight (w : Nat) : witnessWeight .active w = w := rfl

theorem conductanceCap_bounds (p : ExilePhase) :
    0 ≤ p.conductanceCapMillionths ∧ p.conductanceCapMillionths ≤ scale := by
  cases p <;> simp [conductanceCapMillionths, scale] <;> omega

end ExilePhase

/-- Asymmetric quorum and exponential-backoff policy (`stoch_crdt::RehabPolicy`). -/
structure RehabPolicy where
  qFraud : Nat
  qRehab : Nat
  tBase : Nat
  deriving DecidableEq

namespace RehabPolicy

def valid (p : RehabPolicy) : Prop :=
  0 < p.qFraud ∧ p.qFraud < p.qRehab ∧ 0 < p.tBase

def byzantineValid (p : RehabPolicy) (f : Nat) : Prop :=
  f + 1 ≤ p.qFraud ∧ p.qFraud < p.qRehab ∧ 0 < p.tBase

def vigilDuration (p : RehabPolicy) : Nat → Nat
  | 0 => 0
  | g + 1 => p.tBase * 2 ^ g

theorem vigilDuration_pos (p : RehabPolicy) (ht : 0 < p.tBase) {g : Nat} (hg : 0 < g) :
    0 < p.vigilDuration g := by
  cases g with
  | zero => contradiction
  | succ k => simp [vigilDuration]; exact Nat.mul_pos ht (Nat.pow_pos (by omega))

theorem vigilDuration_double (p : RehabPolicy) {g : Nat} (hg : 0 < g) :
    p.vigilDuration (g + 1) = 2 * p.vigilDuration g := by
  cases g with
  | zero => contradiction
  | succ k =>
    simp [vigilDuration, Nat.pow_succ]
    rw [Nat.mul_comm (2 ^ k) 2, ← Nat.mul_assoc, Nat.mul_comm p.tBase 2, Nat.mul_assoc]

end RehabPolicy

end Stochology
