import Stochology.CrdtTypes

namespace Stochology

/-- Bundle held in delay-tolerant custody (`stoch_crdt::StoreCarryBundle`). -/
structure StoreCarryBundle (α : Type) where
  payload : α
  expiryEpoch : Nat
  urgent : Bool
  deriving DecidableEq, Repr

/-- Bounded delay-tolerant store-carry queue (`stoch_crdt::StoreCarryQueue`). -/
structure StoreCarryQueue (α : Type) where
  capacity : Nat
  shedThreshold : Nat
  items : List (StoreCarryBundle α)
  deriving DecidableEq, Repr

namespace StoreCarryQueue

def Valid (q : StoreCarryQueue α) : Prop :=
  1 ≤ q.shedThreshold ∧ q.shedThreshold ≤ q.capacity ∧ q.items.length ≤ q.capacity

def mkChecked (capacity shedThreshold : Nat) : Except CrdtError (StoreCarryQueue α) :=
  if capacity == 0 || shedThreshold == 0 || shedThreshold > capacity then .error .invalidDomain
  else .ok ⟨capacity, shedThreshold, []⟩

theorem mkChecked_valid {cap shed : Nat} {q : StoreCarryQueue α}
    (h : mkChecked cap shed = .ok q) : q.Valid := by
  dsimp only [mkChecked] at h
  split at h
  · contradiction
  · cases h; rename_i hn
    simp only [Bool.or_eq_true, beq_iff_eq, decide_eq_true_eq, not_or] at hn
    exact ⟨by dsimp; omega, by dsimp; omega, by simp⟩

def purgeExpired (q : StoreCarryQueue α) (now : Nat) : StoreCarryQueue α :=
  { q with items := q.items.filter (fun b => b.expiryEpoch ≥ now) }

theorem purgeExpired_valid {q : StoreCarryQueue α} (hq : q.Valid) (now : Nat) :
    (q.purgeExpired now).Valid :=
  ⟨hq.1, hq.2.1, Nat.le_trans (List.length_filter_le _ _) hq.2.2⟩

theorem purgeExpired_all_unexpired (q : StoreCarryQueue α) (now : Nat)
    {b : StoreCarryBundle α} (hb : b ∈ (q.purgeExpired now).items) :
    b.expiryEpoch ≥ now := by
  simp only [purgeExpired, List.mem_filter, decide_eq_true_eq] at hb
  exact hb.2

def utilizationMillionths (q : StoreCarryQueue α) : Int :=
  ((q.items.length : Int) * scale) / (q.capacity : Int)

theorem utilization_bounds {q : StoreCarryQueue α} (hq : q.Valid) :
    0 ≤ q.utilizationMillionths ∧ q.utilizationMillionths ≤ scale := by
  rcases hq with ⟨h1, h2, h3⟩
  have hcap : (0 : Int) < q.capacity := by omega
  have hsc : (0 : Int) ≤ scale := by simp [scale]
  refine ⟨Int.ediv_nonneg (Int.mul_nonneg (by omega) hsc) (by omega), ?_⟩
  exact Int.ediv_le_of_le_mul hcap (by
    calc (q.items.length : Int) * scale
        ≤ (q.capacity : Int) * scale := Int.mul_le_mul_of_nonneg_right (by omega) hsc
      _ = scale * (q.capacity : Int) := Int.mul_comm _ _)

private def removeFirstNonUrgent : List (StoreCarryBundle α) → Option (List (StoreCarryBundle α))
  | [] => none
  | b :: bs => if !b.urgent then some bs else (removeFirstNonUrgent bs).map (b :: ·)

private theorem removeFirstNonUrgent_len {xs ys : List (StoreCarryBundle α)}
    (h : removeFirstNonUrgent xs = some ys) : ys.length + 1 = xs.length := by
  induction xs generalizing ys with
  | nil => simp [removeFirstNonUrgent] at h
  | cons x xs ih =>
    dsimp only [removeFirstNonUrgent] at h; split at h
    · cases h; rfl
    · cases hm : removeFirstNonUrgent xs with
      | none => simp [hm] at h
      | some zs => simp [hm] at h; cases h; have := ih hm; simp; omega

def enqueue (q : StoreCarryQueue α) (b : StoreCarryBundle α) (now : Nat) :
    Except CrdtError (StoreCarryQueue α) :=
  let q1 := q.purgeExpired now
  if b.expiryEpoch < now then .error .invalidDomain
  else if !b.urgent && q1.items.length ≥ q1.shedThreshold then .error .capacityFull
  else if q1.items.length ≥ q1.capacity then
    if b.urgent then match removeFirstNonUrgent q1.items with
      | some items' => .ok { q1 with items := items' ++ [b] }
      | none => .error .capacityFull
    else .error .capacityFull
  else .ok { q1 with items := q1.items ++ [b] }

theorem enqueue_valid {q q' : StoreCarryQueue α} {b : StoreCarryBundle α} {now : Nat}
    (hq : q.Valid) (he : q.enqueue b now = .ok q') : q'.Valid := by
  have hq1 := purgeExpired_valid hq now
  dsimp only [enqueue] at he
  split at he; · contradiction
  · split at he; · contradiction
    · split at he
      · split at he
        · cases hm : removeFirstNonUrgent (q.purgeExpired now).items with
          | none => simp [hm] at he
          | some ys =>
            simp [hm] at he; cases he; have hlen := removeFirstNonUrgent_len hm
            have hcap := hq1.2.2
            exact ⟨hq1.1, hq1.2.1, by simp; omega⟩
        · contradiction
      · cases he; have hcap := hq1.2.2; exact ⟨hq1.1, hq1.2.1, by simp; omega⟩

theorem enqueue_sheds_non_urgent {q : StoreCarryQueue α} {b : StoreCarryBundle α} {now : Nat}
    (hshed : (q.purgeExpired now).items.length ≥ q.shedThreshold)
    (hnon : b.urgent = false) (hunexp : b.expiryEpoch ≥ now) :
    q.enqueue b now = .error .capacityFull := by
  have hs : (!b.urgent && (q.purgeExpired now).items.length ≥ (q.purgeExpired now).shedThreshold) = true := by
    simp [hnon, purgeExpired]; exact hshed
  simp [enqueue, show ¬(b.expiryEpoch < now) by omega, hs]

private def takeFirstUrgent :
    List (StoreCarryBundle α) → Option (StoreCarryBundle α × List (StoreCarryBundle α))
  | [] => none
  | b :: bs => if b.urgent then some (b, bs) else (takeFirstUrgent bs).map (fun p => (p.1, b :: p.2))

private theorem takeFirstUrgent_spec {xs rest : List (StoreCarryBundle α)} {b : StoreCarryBundle α}
    (h : takeFirstUrgent xs = some (b, rest)) :
    b.urgent = true ∧ b ∈ xs ∧ rest.length + 1 = xs.length := by
  induction xs generalizing b rest with
  | nil => simp [takeFirstUrgent] at h
  | cons x xs ih =>
    dsimp only [takeFirstUrgent] at h; split at h
    · cases h; exact ⟨by assumption, List.mem_cons_self, rfl⟩
    · cases hm : takeFirstUrgent xs with
      | none => simp [hm] at h
      | some p =>
        simp [hm] at h; rcases h with ⟨rfl, rfl⟩
        rcases ih hm with ⟨hu, hmem, hlen⟩
        exact ⟨hu, List.mem_cons_of_mem _ hmem, by simp; omega⟩

private theorem takeFirstUrgent_of_exists {xs : List (StoreCarryBundle α)}
    (h : ∃ u ∈ xs, u.urgent = true) : (takeFirstUrgent xs).isSome = true := by
  induction xs with
  | nil => rcases h with ⟨_, hmem, _⟩; cases hmem
  | cons x xs ih =>
    dsimp only [takeFirstUrgent]
    by_cases hx : x.urgent = true
    · simp [hx]
    · have hx' : x.urgent = false := Bool.eq_false_iff.mpr hx
      simp only [hx', Bool.false_eq_true, ↓reduceIte]
      have hex : ∃ u ∈ xs, u.urgent = true := by
        rcases h with ⟨u, hmem, hu⟩
        rcases List.mem_cons.mp hmem with rfl | hmem'
        · contradiction
        · exact ⟨u, hmem', hu⟩
      cases hm : takeFirstUrgent xs with
      | none => have := ih hex; simp [hm] at this
      | some _ => simp

def popReady (q : StoreCarryQueue α) (now : Nat) :
    Option (StoreCarryBundle α) × StoreCarryQueue α :=
  let q1 := q.purgeExpired now
  let popFront := match q1.items with
    | [] => (none, q1)
    | b :: rest => (some b, { q1 with items := rest })
  if q1.items.length ≥ q1.shedThreshold then
    match takeFirstUrgent q1.items with
    | some (b, rest) => (some b, { q1 with items := rest })
    | none => popFront
  else popFront

theorem popReady_valid {q : StoreCarryQueue α} (hq : q.Valid) (now : Nat) :
    (q.popReady now).2.Valid := by
  have hq1 := purgeExpired_valid hq now
  rcases hq1 with ⟨h1, h2, h3⟩
  dsimp only [popReady]; split
  · cases hm : takeFirstUrgent (q.purgeExpired now).items with
    | some p => rcases takeFirstUrgent_spec hm with ⟨_, _, hlen⟩; exact ⟨h1, h2, by dsimp; omega⟩
    | none =>
      cases hi : (q.purgeExpired now).items with
      | nil => exact ⟨h1, h2, by simp [hi]⟩
      | cons _ _ => exact ⟨h1, h2, by simp [hi] at h3; dsimp; omega⟩
  · cases hi : (q.purgeExpired now).items with
    | nil => exact ⟨h1, h2, by simp [hi]⟩
    | cons _ _ => exact ⟨h1, h2, by simp [hi] at h3; dsimp; omega⟩

theorem popReady_not_expired {q : StoreCarryQueue α} {now : Nat} {b : StoreCarryBundle α}
    (h : (q.popReady now).1 = some b) : b.expiryEpoch ≥ now := by
  have hmem : b ∈ (q.purgeExpired now).items := by
    dsimp only [popReady] at h; split at h
    · cases hm : takeFirstUrgent (q.purgeExpired now).items with
      | some p => simp [hm] at h; subst h; exact (takeFirstUrgent_spec hm).2.1
      | none =>
        simp [hm] at h
        cases hi : (q.purgeExpired now).items with
        | nil => simp [hi] at h
        | cons _ _ => simp [hi] at h; subst h; exact List.mem_cons_self
    · cases hi : (q.purgeExpired now).items with
      | nil => simp [hi] at h
      | cons _ _ => simp [hi] at h; subst h; exact List.mem_cons_self
  exact purgeExpired_all_unexpired q now hmem

theorem popReady_prioritizes_urgent {q : StoreCarryQueue α} {now : Nat}
    (hshed : (q.purgeExpired now).items.length ≥ q.shedThreshold)
    (hurg : ∃ u ∈ (q.purgeExpired now).items, u.urgent = true) :
    ∃ b, (q.popReady now).1 = some b ∧ b.urgent = true ∧ b.expiryEpoch ≥ now := by
  dsimp only [popReady]
  have hshed' : (q.purgeExpired now).items.length ≥ (q.purgeExpired now).shedThreshold := hshed
  simp only [hshed', ↓reduceIte]
  have hsome := takeFirstUrgent_of_exists hurg
  cases hm : takeFirstUrgent (q.purgeExpired now).items with
  | none => simp [hm] at hsome
  | some p =>
    rcases takeFirstUrgent_spec hm with ⟨hu, hmem, _⟩
    exact ⟨p.1, rfl, hu, purgeExpired_all_unexpired q now hmem⟩

end StoreCarryQueue

end Stochology
