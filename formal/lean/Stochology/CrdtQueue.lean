import Stochology.CrdtTypes

namespace Stochology

/-- Three-tier priority matching `stoch_crdt::BundlePriority`. -/
inductive BundlePriority
  | routine
  | discretionaryUrgent
  | physicalSentinel
  deriving DecidableEq

/-- Priority-tagged bundle held in delay-tolerant custody (`stoch_crdt::PriorityBundle`). -/
structure PriorityBundle (α : Type) where
  payload : α
  expiryEpoch : Nat
  priority : BundlePriority
  deriving DecidableEq

/-- Legacy two-tier bundle held in delay-tolerant custody (`stoch_crdt::StoreCarryBundle`). -/
structure StoreCarryBundle (α : Type) where
  payload : α
  expiryEpoch : Nat
  urgent : Bool
  deriving DecidableEq

def StoreCarryBundle.toPriority (b : StoreCarryBundle α) : PriorityBundle α :=
  { payload := b.payload
    expiryEpoch := b.expiryEpoch
    priority := if b.urgent then .discretionaryUrgent else .routine }

def PriorityBundle.toLegacy (b : PriorityBundle α) : StoreCarryBundle α :=
  { payload := b.payload
    expiryEpoch := b.expiryEpoch
    urgent := b.priority != .routine }

/-- Bounded delay-tolerant store-carry queue with optional non-preemptible reserve
exclusively for `.physicalSentinel` bundles (`stoch_crdt::StoreCarryQueue`). -/
structure StoreCarryQueue (α : Type) where
  capacity : Nat
  shedThreshold : Nat
  sentinelReserve : Nat := 0
  items : List (PriorityBundle α)
  deriving DecidableEq

namespace StoreCarryQueue

def nonSentinelCount (q : StoreCarryQueue α) : Nat :=
  (q.items.filter (fun b => b.priority != .physicalSentinel)).length

def Valid (q : StoreCarryQueue α) : Prop :=
  q.sentinelReserve < q.capacity ∧
  1 ≤ q.shedThreshold ∧
  q.shedThreshold ≤ q.capacity - q.sentinelReserve ∧
  q.items.length ≤ q.capacity ∧
  q.nonSentinelCount ≤ q.capacity - q.sentinelReserve

def mkChecked (capacity shedThreshold : Nat) : Except CrdtError (StoreCarryQueue α) :=
  if capacity == 0 || shedThreshold == 0 || shedThreshold > capacity then .error .invalidDomain
  else .ok ⟨capacity, shedThreshold, 0, []⟩

def mkWithReserve (capacity shedThreshold sentinelReserve : Nat) :
    Except CrdtError (StoreCarryQueue α) :=
  if sentinelReserve == 0 || capacity ≤ sentinelReserve then .error .invalidDomain
  else
    let nonSentinelCap := capacity - sentinelReserve
    if shedThreshold == 0 || shedThreshold > nonSentinelCap then .error .invalidDomain
    else .ok ⟨capacity, shedThreshold, sentinelReserve, []⟩

theorem mkChecked_valid {cap shed : Nat} {q : StoreCarryQueue α}
    (h : mkChecked cap shed = .ok q) : q.Valid := by
  dsimp only [mkChecked] at h
  split at h
  · contradiction
  · cases h; rename_i hn
    simp only [Bool.or_eq_true, beq_iff_eq, decide_eq_true_eq, not_or] at hn
    exact ⟨by dsimp; omega, by dsimp; omega, by dsimp; omega, by simp, by simp [nonSentinelCount]⟩

theorem mkWithReserve_valid {cap shed res : Nat} {q : StoreCarryQueue α}
    (h : mkWithReserve cap shed res = .ok q) : q.Valid := by
  dsimp only [mkWithReserve] at h
  split at h
  · contradiction
  · rename_i h1
    simp only [Bool.or_eq_true, beq_iff_eq, decide_eq_true_eq, not_or] at h1
    split at h
    · contradiction
    · cases h; rename_i h2
      simp only [Bool.or_eq_true, beq_iff_eq, decide_eq_true_eq, not_or] at h2
      exact ⟨by dsimp; omega, by dsimp; omega, by dsimp; omega, by simp, by simp [nonSentinelCount]⟩

private theorem filter_filter_length_le {β : Type} (xs : List β) (p q : β → Bool) :
    ((xs.filter p).filter q).length ≤ (xs.filter q).length := by
  induction xs with
  | nil => simp
  | cons x xs ih =>
    simp only [List.filter_cons]
    split <;> split <;> simp_all <;> omega

def purgeExpired (q : StoreCarryQueue α) (now : Nat) : StoreCarryQueue α :=
  { q with items := q.items.filter (fun b => b.expiryEpoch ≥ now) }

theorem purgeExpired_valid {q : StoreCarryQueue α} (hq : q.Valid) (now : Nat) :
    (q.purgeExpired now).Valid := by
  rcases hq with ⟨hres, h1, h2, h3, h4⟩
  refine ⟨hres, h1, h2, Nat.le_trans (List.length_filter_le _ _) h3, ?_⟩
  exact Nat.le_trans (filter_filter_length_le _ _ _) h4

theorem purgeExpired_all_unexpired (q : StoreCarryQueue α) (now : Nat)
    {b : PriorityBundle α} (hb : b ∈ (q.purgeExpired now).items) :
    b.expiryEpoch ≥ now := by
  simp only [purgeExpired, List.mem_filter, decide_eq_true_eq] at hb
  exact hb.2

/-- Soundness of the `min_expiry_epoch` fast path in `dtn.rs::purge_expired`. -/
theorem purgeExpired_noop_of_all_ge (q : StoreCarryQueue α) (now : Nat)
    (hall : ∀ b ∈ q.items, b.expiryEpoch ≥ now) :
    q.purgeExpired now = q := by
  cases q with
  | mk cap shed res items =>
    simp only [purgeExpired, mk.injEq, true_and]
    exact List.filter_eq_self.mpr fun b hb => decide_eq_true (hall b hb)

def utilizationMillionths (q : StoreCarryQueue α) : Int :=
  ((q.items.length : Int) * scale) / (q.capacity : Int)

theorem utilization_bounds {q : StoreCarryQueue α} (hq : q.Valid) :
    0 ≤ q.utilizationMillionths ∧ q.utilizationMillionths ≤ scale := by
  rcases hq with ⟨_, _, _, h3, _⟩
  have hcap : (0 : Int) < q.capacity := by omega
  have hsc : (0 : Int) ≤ scale := by simp [scale]
  refine ⟨Int.ediv_nonneg (Int.mul_nonneg (by omega) hsc) (by omega), ?_⟩
  exact Int.ediv_le_of_le_mul hcap (by
    calc (q.items.length : Int) * scale
        ≤ (q.capacity : Int) * scale := Int.mul_le_mul_of_nonneg_right (by omega) hsc
      _ = scale * (q.capacity : Int) := Int.mul_comm _ _)

private def removeFirstPriority (target : BundlePriority) :
    List (PriorityBundle α) → Option (List (PriorityBundle α))
  | [] => none
  | b :: bs =>
    if b.priority == target then some bs
    else (removeFirstPriority target bs).map (b :: ·)

private theorem removeFirstPriority_spec {target : BundlePriority}
    {xs ys : List (PriorityBundle α)} (h : removeFirstPriority target xs = some ys) :
    ys.length + 1 = xs.length ∧
    (target != .physicalSentinel →
      (ys.filter (fun b => b.priority != .physicalSentinel)).length + 1 =
      (xs.filter (fun b => b.priority != .physicalSentinel)).length) := by
  induction xs generalizing ys with
  | nil => simp [removeFirstPriority] at h
  | cons x xs ih =>
    dsimp only [removeFirstPriority] at h
    split at h
    · rename_i heq
      cases h
      have hxp : x.priority = target := eq_of_beq heq
      refine ⟨rfl, fun hns => ?_⟩
      simp [hxp, hns]
    · cases hm : removeFirstPriority target xs with
      | none => simp [hm] at h
      | some zs =>
        simp [hm] at h; cases h
        rcases ih hm with ⟨hl, hnl⟩
        refine ⟨by simp; omega, fun hns => ?_⟩
        have hnl' := hnl hns
        cases hxf : (x.priority != .physicalSentinel) <;>
          simp [hxf] <;> omega

private theorem removeFirstPriority_exists {target : BundlePriority}
    {xs : List (PriorityBundle α)} (h : ∃ x ∈ xs, x.priority = target) :
    ∃ ys, removeFirstPriority target xs = some ys := by
  induction xs with
  | nil => rcases h with ⟨_, hm, _⟩; cases hm
  | cons x xs ih =>
    dsimp only [removeFirstPriority]
    by_cases hx : x.priority = target
    · simp [hx]
    · have hxb : (x.priority == target) = false := beq_false_of_ne hx
      simp only [hxb, Bool.false_eq_true, ↓reduceIte]
      rcases h with ⟨u, hmem, hu⟩
      rcases List.mem_cons.mp hmem with rfl | htail
      · exact absurd hu hx
      · rcases ih ⟨u, htail, hu⟩ with ⟨ys, hys⟩
        exact ⟨x :: ys, by simp [hys]⟩

private def nonSentinelCountList (xs : List (PriorityBundle α)) : Nat :=
  (xs.filter (fun b => b.priority != .physicalSentinel)).length

private theorem nonSentinelCountList_append_nonSentinel (xs : List (PriorityBundle α))
    {b : PriorityBundle α} (hb : b.priority != .physicalSentinel) :
    nonSentinelCountList (xs ++ [b]) = nonSentinelCountList xs + 1 := by
  simp [nonSentinelCountList, List.filter_append, hb]

private theorem nonSentinelCountList_append_sentinel (xs : List (PriorityBundle α))
    {b : PriorityBundle α} (hb : b.priority = .physicalSentinel) :
    nonSentinelCountList (xs ++ [b]) = nonSentinelCountList xs := by
  simp [nonSentinelCountList, List.filter_append, hb]

def enqueuePriority (q : StoreCarryQueue α) (b : PriorityBundle α) (now : Nat) :
    Except CrdtError (StoreCarryQueue α) :=
  let q1 := q.purgeExpired now
  if b.expiryEpoch < now then .error .invalidDomain
  else
    let nonCap := q1.capacity - q1.sentinelReserve
    let nonCnt := q1.nonSentinelCount
    match b.priority with
    | .routine =>
      if q1.items.length ≥ q1.shedThreshold || nonCnt ≥ nonCap then .error .capacityFull
      else .ok { q1 with items := q1.items ++ [b] }
    | .discretionaryUrgent =>
      if nonCnt ≥ nonCap || q1.items.length ≥ q1.capacity then
        match removeFirstPriority .routine q1.items with
        | some items' => .ok { q1 with items := items' ++ [b] }
        | none => .error .capacityFull
      else .ok { q1 with items := q1.items ++ [b] }
    | .physicalSentinel =>
      if q1.items.length ≥ q1.capacity then
        match removeFirstPriority .routine q1.items with
        | some items' => .ok { q1 with items := items' ++ [b] }
        | none =>
          match removeFirstPriority .discretionaryUrgent q1.items with
          | some items' => .ok { q1 with items := items' ++ [b] }
          | none => .error .capacityFull
      else .ok { q1 with items := q1.items ++ [b] }

def enqueue (q : StoreCarryQueue α) (b : StoreCarryBundle α) (now : Nat) :
    Except CrdtError (StoreCarryQueue α) :=
  q.enqueuePriority b.toPriority now

theorem enqueuePriority_valid {q q' : StoreCarryQueue α} {b : PriorityBundle α} {now : Nat}
    (hq : q.Valid) (he : q.enqueuePriority b now = .ok q') : q'.Valid := by
  have hq1 := purgeExpired_valid hq now
  rcases hq1 with ⟨hres, hs1, hs2, hlen, hns⟩
  dsimp only [nonSentinelCount] at hns
  dsimp only [enqueuePriority] at he
  split at he; · contradiction
  · cases hbp : b.priority with
    | routine =>
      simp only [hbp] at he
      split at he
      · contradiction
      · rename_i hok
        simp only [Bool.or_eq_true, decide_eq_true_eq, not_or] at hok
        dsimp only [nonSentinelCount] at hok
        cases he
        refine ⟨hres, hs1, hs2, by simp; omega, ?_⟩
        dsimp only [nonSentinelCount]
        rw [List.filter_append]
        simp only [hbp, List.filter_cons, bne_iff_ne, ne_eq, reduceCtorEq, not_false_eq_true,
          ↓reduceIte, List.filter_nil, List.length_append, List.length_singleton]
        omega
    | discretionaryUrgent =>
      simp only [hbp] at he
      split at he
      · cases hm : removeFirstPriority .routine (q.purgeExpired now).items with
        | none => simp [hm] at he
        | some ys =>
          simp [hm] at he; cases he
          rcases removeFirstPriority_spec hm with ⟨hl, hnl⟩
          have hnl' := hnl (by decide)
          refine ⟨hres, hs1, hs2, by dsimp; simp; omega, ?_⟩
          dsimp only [nonSentinelCount]
          rw [List.filter_append]
          simp only [hbp, List.filter_cons, bne_iff_ne, ne_eq, reduceCtorEq, not_false_eq_true,
            ↓reduceIte, List.filter_nil, List.length_append, List.length_singleton]
          omega
      · rename_i hok
        simp only [Bool.or_eq_true, decide_eq_true_eq, not_or] at hok
        dsimp only [nonSentinelCount] at hok
        cases he
        refine ⟨hres, hs1, hs2, by dsimp; simp; omega, ?_⟩
        dsimp only [nonSentinelCount]
        rw [List.filter_append]
        simp only [hbp, List.filter_cons, bne_iff_ne, ne_eq, reduceCtorEq, not_false_eq_true,
          ↓reduceIte, List.filter_nil, List.length_append, List.length_singleton]
        omega
    | physicalSentinel =>
      simp only [hbp] at he
      split at he
      · cases hm1 : removeFirstPriority .routine (q.purgeExpired now).items with
        | some ys =>
          simp [hm1] at he; cases he
          rcases removeFirstPriority_spec hm1 with ⟨hl, hnl⟩
          have hnl' := hnl (by decide)
          refine ⟨hres, hs1, hs2, by dsimp; simp; omega, ?_⟩
          dsimp only [nonSentinelCount]
          rw [List.filter_append]
          simp only [hbp, List.filter_cons, bne_self_eq_false, Bool.false_eq_true, ↓reduceIte,
            List.filter_nil, List.length_append, List.length_nil]
          omega
        | none =>
          simp only [hm1] at he
          cases hm2 : removeFirstPriority .discretionaryUrgent (q.purgeExpired now).items with
          | none => simp [hm2] at he
          | some ys =>
            simp [hm2] at he; cases he
            rcases removeFirstPriority_spec hm2 with ⟨hl, hnl⟩
            have hnl' := hnl (by decide)
            refine ⟨hres, hs1, hs2, by dsimp; simp; omega, ?_⟩
            dsimp only [nonSentinelCount]
            rw [List.filter_append]
            simp only [hbp, List.filter_cons, bne_self_eq_false, Bool.false_eq_true, ↓reduceIte,
              List.filter_nil, List.length_append, List.length_nil]
            omega
      · rename_i hok
        cases he
        refine ⟨hres, hs1, hs2, by dsimp; simp; omega, ?_⟩
        dsimp only [nonSentinelCount]
        rw [List.filter_append]
        simp only [hbp, List.filter_cons, bne_self_eq_false, Bool.false_eq_true, ↓reduceIte,
          List.filter_nil, List.length_append, List.length_nil]
        omega

theorem enqueue_valid {q q' : StoreCarryQueue α} {b : StoreCarryBundle α} {now : Nat}
    (hq : q.Valid) (he : q.enqueue b now = .ok q') : q'.Valid :=
  enqueuePriority_valid hq he

theorem enqueue_sheds_non_urgent {q : StoreCarryQueue α} {b : StoreCarryBundle α} {now : Nat}
    (hshed : (q.purgeExpired now).items.length ≥ q.shedThreshold)
    (hnon : b.urgent = false) (hunexp : b.expiryEpoch ≥ now) :
    q.enqueue b now = .error .capacityFull := by
  have hprio : b.toPriority.priority = .routine := by simp [StoreCarryBundle.toPriority, hnon]
  have hexp : b.toPriority.expiryEpoch = b.expiryEpoch := rfl
  have hge : (q.purgeExpired now).items.length ≥ (q.purgeExpired now).shedThreshold := hshed
  simp [enqueue, enqueuePriority, hprio, hexp, show ¬(b.expiryEpoch < now) by omega, hge]

def sentinelCount (q : StoreCarryQueue α) : Nat :=
  (q.items.filter (fun b => b.priority == .physicalSentinel)).length

private theorem list_length_eq_nonSentinel_add_sentinel (xs : List (PriorityBundle α)) :
    xs.length = (xs.filter (fun b => b.priority != .physicalSentinel)).length +
      (xs.filter (fun b => b.priority == .physicalSentinel)).length := by
  induction xs with
  | nil => rfl
  | cons x xs ih =>
    cases hp : x.priority <;> simp [hp] <;> omega

/-- A `physicalSentinel` bundle can never be starved by a flood of `routine` or
`discretionaryUrgent` items whenever the unexpired sentinel count is strictly below
`sentinelReserve`: it appends directly into the reserved sentinel capacity without eviction. -/
theorem enqueuePriority_sentinel_never_starved_by_discretionary
    {q : StoreCarryQueue α} {b : PriorityBundle α} {now : Nat}
    (hq : q.Valid)
    (hbp : b.priority = .physicalSentinel) (hunexp : b.expiryEpoch ≥ now)
    (hsentLt : (q.purgeExpired now).sentinelCount < q.sentinelReserve) :
    q.enqueuePriority b now =
      .ok { q.purgeExpired now with items := (q.purgeExpired now).items ++ [b] } := by
  have hq1 := purgeExpired_valid hq now
  rcases hq1 with ⟨hres_lt, _, _, _, hns⟩
  have hpart := list_length_eq_nonSentinel_add_sentinel (q.purgeExpired now).items
  dsimp only [nonSentinelCount, sentinelCount] at hns hsentLt
  have hlt : (q.purgeExpired now).items.length < (q.purgeExpired now).capacity := by
    dsimp [purgeExpired] at hres_lt hns hsentLt hpart ⊢; omega
  simp [enqueuePriority, hbp, show ¬(b.expiryEpoch < now) by omega,
    show ¬((q.purgeExpired now).items.length ≥ (q.purgeExpired now).capacity) by omega]

private def takeFirstPriority (target : BundlePriority) :
    List (PriorityBundle α) → Option (PriorityBundle α × List (PriorityBundle α))
  | [] => none
  | b :: bs =>
    if b.priority == target then some (b, bs)
    else (takeFirstPriority target bs).map (fun p => (p.1, b :: p.2))

private theorem takeFirstPriority_spec {target : BundlePriority}
    {xs rest : List (PriorityBundle α)} {b : PriorityBundle α}
    (h : takeFirstPriority target xs = some (b, rest)) :
    b.priority = target ∧ b ∈ xs ∧ rest.length + 1 = xs.length ∧
    (rest.filter (fun x => x.priority != .physicalSentinel)).length ≤
    (xs.filter (fun x => x.priority != .physicalSentinel)).length := by
  induction xs generalizing b rest with
  | nil => simp [takeFirstPriority] at h
  | cons x xs ih =>
    dsimp only [takeFirstPriority] at h; split at h
    · rename_i heq; cases h
      refine ⟨eq_of_beq heq, List.mem_cons_self, rfl, ?_⟩
      simp only [List.filter_cons]; split <;> simp <;> omega
    · cases hm : takeFirstPriority target xs with
      | none => simp [hm] at h
      | some p =>
        simp [hm] at h; rcases h with ⟨rfl, rfl⟩
        rcases ih hm with ⟨hp, hmem, hlen, hns⟩
        refine ⟨hp, List.mem_cons_of_mem _ hmem, by simp; omega, ?_⟩
        cases hxf : (x.priority != .physicalSentinel) <;>
          simp [hxf] <;> omega

private theorem takeFirstPriority_of_exists {target : BundlePriority}
    {xs : List (PriorityBundle α)} (h : ∃ u ∈ xs, u.priority = target) :
    (takeFirstPriority target xs).isSome = true := by
  induction xs with
  | nil => rcases h with ⟨_, hmem, _⟩; cases hmem
  | cons x xs ih =>
    dsimp only [takeFirstPriority]
    by_cases hx : x.priority = target
    · simp [hx]
    · have hxb : (x.priority == target) = false := beq_false_of_ne hx
      simp only [hxb, Bool.false_eq_true, ↓reduceIte]
      have hex : ∃ u ∈ xs, u.priority = target := by
        rcases h with ⟨u, hmem, hu⟩
        rcases List.mem_cons.mp hmem with rfl | hmem'
        · exact absurd hu hx
        · exact ⟨u, hmem', hu⟩
      cases hm : takeFirstPriority target xs with
      | none => have := ih hex; simp [hm] at this
      | some _ => simp

def popReadyPriority (q : StoreCarryQueue α) (now : Nat) :
    Option (PriorityBundle α) × StoreCarryQueue α :=
  let q1 := q.purgeExpired now
  let popFront := match q1.items with
    | [] => (none, q1)
    | b :: rest => (some b, { q1 with items := rest })
  match takeFirstPriority .physicalSentinel q1.items with
  | some (b, rest) => (some b, { q1 with items := rest })
  | none =>
    if q1.items.length ≥ q1.shedThreshold then
      match takeFirstPriority .discretionaryUrgent q1.items with
      | some (b, rest) => (some b, { q1 with items := rest })
      | none => popFront
    else popFront

def popReady (q : StoreCarryQueue α) (now : Nat) :
    Option (StoreCarryBundle α) × StoreCarryQueue α :=
  let res := q.popReadyPriority now
  (res.1.map PriorityBundle.toLegacy, res.2)

theorem popReadyPriority_valid {q : StoreCarryQueue α} (hq : q.Valid) (now : Nat) :
    (q.popReadyPriority now).2.Valid := by
  have hq1 := purgeExpired_valid hq now
  rcases hq1 with ⟨hres, h1, h2, h3, h4⟩
  dsimp only [nonSentinelCount] at h4
  dsimp only [popReadyPriority]
  cases hsent : takeFirstPriority .physicalSentinel (q.purgeExpired now).items with
  | some p =>
    rcases p with ⟨pb, rest⟩
    rcases takeFirstPriority_spec hsent with ⟨_, _, hlen, hns⟩
    refine ⟨hres, h1, h2, ?_, ?_⟩
    · dsimp only; omega
    · dsimp only [nonSentinelCount]; omega
  | none =>
    simp only
    by_cases hshed : (q.purgeExpired now).items.length ≥ (q.purgeExpired now).shedThreshold
    · simp only [hshed, ↓reduceIte]
      cases hdisc : takeFirstPriority .discretionaryUrgent (q.purgeExpired now).items with
      | some p =>
        rcases p with ⟨pb, rest⟩
        rcases takeFirstPriority_spec hdisc with ⟨_, _, hlen, hns⟩
        refine ⟨hres, h1, h2, ?_, ?_⟩
        · dsimp only; omega
        · dsimp only [nonSentinelCount]; omega
      | none =>
        cases hi : (q.purgeExpired now).items with
        | nil =>
          exact ⟨hres, h1, h2, by simp [hi], by simp [nonSentinelCount, hi]⟩
        | cons hd tl =>
          refine ⟨hres, h1, h2, ?_, ?_⟩
          · dsimp only; have h3' : tl.length + 1 ≤ (q.purgeExpired now).capacity := by simpa [hi] using h3
            omega
          · dsimp only [nonSentinelCount]
            rw [hi] at h4; cases hhd : (hd.priority != .physicalSentinel) <;>
              simp [hhd] at h4 ⊢ <;> omega
    · simp only [hshed, ↓reduceIte]
      cases hi : (q.purgeExpired now).items with
      | nil =>
        exact ⟨hres, h1, h2, by simp [hi], by simp [nonSentinelCount, hi]⟩
      | cons hd tl =>
        refine ⟨hres, h1, h2, ?_, ?_⟩
        · dsimp only; have h3' : tl.length + 1 ≤ (q.purgeExpired now).capacity := by simpa [hi] using h3
          omega
        · dsimp only [nonSentinelCount]
          rw [hi] at h4; cases hhd : (hd.priority != .physicalSentinel) <;>
            simp [hhd] at h4 ⊢ <;> omega

theorem popReady_valid {q : StoreCarryQueue α} (hq : q.Valid) (now : Nat) :
    (q.popReady now).2.Valid :=
  popReadyPriority_valid hq now

theorem popReadyPriority_not_expired {q : StoreCarryQueue α} {now : Nat} {b : PriorityBundle α}
    (h : (q.popReadyPriority now).1 = some b) : b.expiryEpoch ≥ now := by
  have hmem : b ∈ (q.purgeExpired now).items := by
    dsimp only [popReadyPriority] at h
    cases hsent : takeFirstPriority .physicalSentinel (q.purgeExpired now).items with
    | some p => simp [hsent] at h; subst h; exact (takeFirstPriority_spec hsent).2.1
    | none =>
      simp only [hsent] at h; split at h
      · cases hdisc : takeFirstPriority .discretionaryUrgent (q.purgeExpired now).items with
        | some p => simp [hdisc] at h; subst h; exact (takeFirstPriority_spec hdisc).2.1
        | none =>
          simp [hdisc] at h
          cases hi : (q.purgeExpired now).items with
          | nil => simp [hi] at h
          | cons _ _ => simp [hi] at h; subst h; exact List.mem_cons_self
      · cases hi : (q.purgeExpired now).items with
        | nil => simp [hi] at h
        | cons _ _ => simp [hi] at h; subst h; exact List.mem_cons_self
  exact purgeExpired_all_unexpired q now hmem

theorem popReady_not_expired {q : StoreCarryQueue α} {now : Nat} {b : StoreCarryBundle α}
    (h : (q.popReady now).1 = some b) : b.expiryEpoch ≥ now := by
  dsimp only [popReady] at h
  cases hp : (q.popReadyPriority now).1 with
  | none => simp [hp] at h
  | some pb =>
    simp [hp] at h; subst h
    exact popReadyPriority_not_expired hp

theorem popReadyPriority_prioritizes_sentinel {q : StoreCarryQueue α} {now : Nat}
    (hsent : ∃ u ∈ (q.purgeExpired now).items, u.priority = .physicalSentinel) :
    ∃ b, (q.popReadyPriority now).1 = some b ∧
      b.priority = .physicalSentinel ∧ b.expiryEpoch ≥ now := by
  dsimp only [popReadyPriority]
  have hsome := takeFirstPriority_of_exists hsent
  cases hm : takeFirstPriority .physicalSentinel (q.purgeExpired now).items with
  | none => simp [hm] at hsome
  | some p =>
    rcases takeFirstPriority_spec hm with ⟨hp, hmem, _, _⟩
    exact ⟨p.1, rfl, hp, purgeExpired_all_unexpired q now hmem⟩

theorem popReady_prioritizes_urgent {q : StoreCarryQueue α} {now : Nat}
    (hshed : (q.purgeExpired now).items.length ≥ q.shedThreshold)
    (hurg : ∃ u ∈ (q.purgeExpired now).items, u.toLegacy.urgent = true) :
    ∃ b, (q.popReady now).1 = some b ∧ b.urgent = true ∧ b.expiryEpoch ≥ now := by
  dsimp only [popReady, popReadyPriority]
  cases hsent : takeFirstPriority .physicalSentinel (q.purgeExpired now).items with
  | some p =>
    rcases takeFirstPriority_spec hsent with ⟨hp, hmem, _, _⟩
    exact ⟨p.1.toLegacy, by simp, by simp [PriorityBundle.toLegacy, hp], purgeExpired_all_unexpired q now hmem⟩
  | none =>
    have hshed' : (q.purgeExpired now).items.length ≥ (q.purgeExpired now).shedThreshold := hshed
    simp only [hshed', ↓reduceIte]
    have hdisc_ex : ∃ u ∈ (q.purgeExpired now).items, u.priority = .discretionaryUrgent := by
      rcases hurg with ⟨u, hmem, hu⟩
      cases hp : u.priority with
      | routine => simp [PriorityBundle.toLegacy, hp] at hu
      | discretionaryUrgent => exact ⟨u, hmem, hp⟩
      | physicalSentinel =>
        have hsome := takeFirstPriority_of_exists (xs := (q.purgeExpired now).items) ⟨u, hmem, hp⟩
        simp [hsent] at hsome
    have hsome := takeFirstPriority_of_exists hdisc_ex
    cases hdisc : takeFirstPriority .discretionaryUrgent (q.purgeExpired now).items with
    | none => simp [hdisc] at hsome
    | some p =>
      rcases takeFirstPriority_spec hdisc with ⟨hp, hmem, _, _⟩
      exact ⟨p.1.toLegacy, by simp, by simp [PriorityBundle.toLegacy, hp], purgeExpired_all_unexpired q now hmem⟩

end StoreCarryQueue

end Stochology
