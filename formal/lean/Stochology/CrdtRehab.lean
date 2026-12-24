import Stochology.CrdtTypes

namespace Stochology

/-- Replicated, clock-free revocable rehabilitation lattice (`stoch_crdt::RehabLattice`). -/
structure RehabLattice where
  subjectId : Nat
  generation : Nat
  phase : ExilePhase
  attestedFraudLogs : Nat → Bool
  fraudVotes : Nat × Nat → Bool
  rehabVotes : Nat × ExilePhase × Nat → Bool

namespace RehabLattice

@[ext]
theorem ext {a b : RehabLattice}
    (h1 : a.subjectId = b.subjectId) (h2 : a.generation = b.generation)
    (h3 : a.phase = b.phase) (h4 : ∀ x, a.attestedFraudLogs x = b.attestedFraudLogs x)
    (h5 : ∀ x, a.fraudVotes x = b.fraudVotes x)
    (h6 : ∀ x, a.rehabVotes x = b.rehabVotes x) : a = b := by
  cases a; cases b; simp only [mk.injEq]
  exact ⟨h1, h2, h3, funext h4, funext h5, funext h6⟩

def mkSnapshot (subjectId generation : Nat) (phase : ExilePhase) : RehabLattice :=
  { subjectId := subjectId
    generation := generation
    phase := phase
    attestedFraudLogs := fun _ => false
    fraudVotes := fun _ => false
    rehabVotes := fun _ => false }

def pairLt (g1 : Nat) (p1 : ExilePhase) (g2 : Nat) (p2 : ExilePhase) : Bool :=
  g1 < g2 || (g1 == g2 && p1.toNat < p2.toNat)

/-- Mirrors `RehabLattice::join` (`crates/stoch-crdt/src/rehab.rs:421`). -/
def join (a b : RehabLattice) : RehabLattice :=
  if a.subjectId ≠ b.subjectId then
    if b.subjectId < a.subjectId then b else a
  else
    let gp := if pairLt a.generation a.phase b.generation b.phase
              then (b.generation, b.phase) else (a.generation, a.phase)
    { subjectId := a.subjectId
      generation := gp.1
      phase := gp.2
      attestedFraudLogs := fun d => a.attestedFraudLogs d || b.attestedFraudLogs d
      fraudVotes := fun x => a.fraudVotes x || b.fraudVotes x
      rehabVotes := fun x => a.rehabVotes x || b.rehabVotes x }

/-- Mirrors `RehabLattice::join_checked` (`crates/stoch-crdt/src/rehab.rs:393`). -/
def joinChecked (a b : RehabLattice) : Except CrdtError RehabLattice :=
  if a.subjectId == b.subjectId then .ok (join a b)
  else .error .invalidDomain

private theorem toNat_inj {p q : ExilePhase} (h : p.toNat = q.toNat) : p = q := by
  cases p <;> cases q <;> simp_all [ExilePhase.toNat]

theorem join_assoc_fibered {a b c : RehabLattice}
    (hab : a.subjectId = b.subjectId) (hbc : b.subjectId = c.subjectId) :
    (a.join b).join c = a.join (b.join c) := by
  have hac : a.subjectId = c.subjectId := hab.trans hbc
  dsimp only [join]
  simp only [hab, hbc, ne_eq, not_true_eq_false, ↓reduceIte, pairLt,
    Bool.or_eq_true, Bool.and_eq_true, beq_iff_eq, decide_eq_true_eq]
  repeat' split
  all_goals dsimp only at *
  all_goals try (exfalso; omega)
  all_goals apply RehabLattice.ext <;> dsimp only <;>
    first | exact hac | omega | exact toNat_inj (by omega) | (intro x; simp [Bool.or_assoc])

theorem join_comm_fibered {a b : RehabLattice} (hab : a.subjectId = b.subjectId) :
    a.join b = b.join a := by
  dsimp only [join]
  simp only [hab, ne_eq, not_true_eq_false, ↓reduceIte, pairLt,
    Bool.or_eq_true, Bool.and_eq_true, beq_iff_eq, decide_eq_true_eq]
  repeat' split
  all_goals try (exfalso; omega)
  all_goals apply RehabLattice.ext <;> dsimp only <;>
    first | exact hab | omega | exact toNat_inj (by omega) | (intro x; simp [Bool.or_comm])

theorem join_idem (a : RehabLattice) : a.join a = a := by
  dsimp only [join]
  simp only [ne_eq, not_true_eq_false, ↓reduceIte, pairLt,
    Nat.lt_irrefl, beq_self_eq_true, Bool.true_and, Bool.false_or, decide_false]
  apply RehabLattice.ext <;> dsimp only <;> first | rfl | (intro x; simp)

theorem joinChecked_comm (a b : RehabLattice) :
    joinChecked a b = joinChecked b a := by
  dsimp only [joinChecked]
  by_cases h : a.subjectId = b.subjectId
  · simp [h, join_comm_fibered h]
  · simp [h, show b.subjectId ≠ a.subjectId from fun hba => h hba.symm]

private theorem join_eq_subjectId {a b : RehabLattice} (h : a.subjectId = b.subjectId) :
    (a.join b).subjectId = a.subjectId := by dsimp only [join]; simp [h]

theorem joinChecked_assoc (a b c : RehabLattice) :
    (joinChecked a b).bind (fun ab => joinChecked ab c) =
      (joinChecked b c).bind (fun bc => joinChecked a bc) := by
  dsimp only [joinChecked, Except.bind]
  by_cases hab : a.subjectId = b.subjectId <;> by_cases hbc : b.subjectId = c.subjectId
  · have h1 := join_eq_subjectId hab
    have h2 := join_eq_subjectId hbc
    simp [hab, hbc, h1, h2, join_assoc_fibered hab hbc]
  · simp [hab, hbc, join_eq_subjectId hab]
  · have hac : a.subjectId ≠ c.subjectId := fun h => hab (h.trans hbc.symm)
    simp [hbc, hac, join_eq_subjectId hbc]
  · simp [hab, hbc]

private theorem join_lt_left {a b : RehabLattice} (h : a.subjectId < b.subjectId) :
    a.join b = a := by
  dsimp only [join]; simp [Nat.ne_of_lt h, Nat.not_lt.mpr (Nat.le_of_lt h)]

private theorem join_lt_right {a b : RehabLattice} (h : b.subjectId < a.subjectId) :
    a.join b = b := by
  dsimp only [join]; simp [Nat.ne_of_gt h, h]

theorem join_comm (a b : RehabLattice) : a.join b = b.join a := by
  rcases Nat.lt_trichotomy a.subjectId b.subjectId with h | h | h
  · rw [join_lt_left h, join_lt_right h]
  · exact join_comm_fibered h
  · rw [join_lt_right h, join_lt_left h]

theorem join_assoc (a b c : RehabLattice) : (a.join b).join c = a.join (b.join c) := by
  rcases Nat.lt_trichotomy a.subjectId b.subjectId with hab | hab | hab <;>
    rcases Nat.lt_trichotomy b.subjectId c.subjectId with hbc | hbc | hbc
  · rw [join_lt_left hab, join_lt_left hbc, join_lt_left (Nat.lt_trans hab hbc), join_lt_left hab]
  · have h1 : a.subjectId < (b.join c).subjectId := by rw [join_eq_subjectId hbc]; exact hab
    rw [join_lt_left hab, join_lt_left (hbc ▸ hab), join_lt_left h1]
  · rw [join_lt_left hab, join_lt_right hbc]
  · have h1 : (a.join b).subjectId < c.subjectId := by rw [join_eq_subjectId hab, hab]; exact hbc
    rw [join_lt_left hbc, join_lt_left h1]
  · exact join_assoc_fibered hab hbc
  · have h1 : c.subjectId < (a.join b).subjectId := by rw [join_eq_subjectId hab, hab]; exact hbc
    rw [join_lt_right h1, join_lt_right hbc, join_lt_right (hab ▸ hbc)]
  · rw [join_lt_right hab, join_lt_left hbc, join_lt_right hab]
  · have h1 : (b.join c).subjectId < a.subjectId := by rw [join_eq_subjectId hbc]; exact hab
    rw [join_lt_right hab, join_lt_right h1]
  · rw [join_lt_right hab, join_lt_right hbc, join_lt_right (Nat.lt_trans hbc hab)]

private def ceA : RehabLattice := mkSnapshot 1 0 .active
private def ceB : RehabLattice := mkSnapshot 2 0 .active
private def ceC : RehabLattice := mkSnapshot 1 1 .quarantined

/-- Cross-`subject_id` join is now commutative and associative via deterministic tie-break. -/
theorem join_cross_subject_aci_examples :
    ceA.join ceB = ceB.join ceA ∧
    (ceA.join ceB).join ceC = ceA.join (ceB.join ceC) :=
  ⟨join_comm ceA ceB, join_assoc ceA ceB ceC⟩

end RehabLattice

/-- Byzantine 1-hop quorum band (`App. A §A.6 #26a`). -/
def inByzantineBand (f delta qFraud qRehab : Nat) : Prop :=
  f + 1 ≤ qFraud ∧ qFraud ≤ delta - f - 1 ∧ qFraud + 1 ≤ qRehab ∧ qRehab ≤ delta - f

/-- Existence of `(q_fraud, q_rehab)` in the 1-hop band holds iff `δ(G) ≥ 2f + 2`. -/
theorem byzantine_band_iff (f delta : Nat) :
    (∃ qFraud qRehab : Nat, inByzantineBand f delta qFraud qRehab) ↔ delta ≥ 2 * f + 2 := by
  constructor
  · rintro ⟨qf, qr, h1, _, h3, h4⟩; omega
  · intro hdelta; refine ⟨f + 1, f + 2, ?_⟩; simp only [inByzantineBand]; omega

/-- In any graph with `n ≥ δ(G) + 1`, band non-emptiness forces `δ(G) ≥ 2f + 2` and `n ≥ 2f + 3`. -/
theorem byzantine_band_graph_iff (f delta n : Nat) (hn : n ≥ delta + 1) :
    (∃ qFraud qRehab : Nat, inByzantineBand f delta qFraud qRehab) ↔
      (delta ≥ 2 * f + 2 ∧ n ≥ 2 * f + 3) := by
  rw [byzantine_band_iff]; omega

/-- Mirrors `RehabPolicy::validate_graph_floor` (`crates/stoch-crdt/src/rehab.rs:110`). -/
def validateGraphFloor (p : RehabPolicy) (delta n f : Nat) : Bool :=
  delta ≥ 2 * f + 2 && n ≥ 2 * f + 3 &&
  f + 1 ≤ p.qFraud && p.qFraud ≤ delta - f + 1 &&
  p.qFraud < p.qRehab && p.qRehab ≤ delta - f

theorem validateGraphFloor_implies_band {p : RehabPolicy} {delta n f : Nat}
    (h : validateGraphFloor p delta n f = true) :
    inByzantineBand f delta p.qFraud p.qRehab ∧ delta ≥ 2 * f + 2 ∧ n ≥ 2 * f + 3 := by
  simp only [validateGraphFloor, Bool.and_eq_true, decide_eq_true_eq] at h
  rcases h with ⟨⟨⟨⟨⟨hd, hn⟩, h1⟩, _⟩, h3⟩, h4⟩
  refine ⟨⟨h1, ?_, h3, h4⟩, hd, hn⟩; omega

theorem band_implies_validateGraphFloor {f delta n qFraud qRehab tBase : Nat}
    (hb : inByzantineBand f delta qFraud qRehab) (hn : n ≥ delta + 1) :
    validateGraphFloor ⟨qFraud, qRehab, tBase⟩ delta n f = true := by
  have hd : delta ≥ 2 * f + 2 := (byzantine_band_iff f delta).mp ⟨qFraud, qRehab, hb⟩
  rcases hb with ⟨h1, _, h3, h4⟩
  simp only [validateGraphFloor, Bool.and_eq_true, decide_eq_true_eq]; omega

/-- Safety: `≤ f` Byzantine neighbors cannot reach `q_fraud ≥ f + 1`. -/
theorem byzantine_cannot_frame (p : RehabPolicy) {f b : Nat}
    (hf : f + 1 ≤ p.qFraud) (hb : b ≤ f) : b < p.qFraud := by omega

/-- Liveness floor: any node with `deg ≥ δ(G)` and `≤ f` Byzantine neighbors has `≥ q_rehab` honest neighbors. -/
theorem honest_neighbors_reach_q_rehab {p : RehabPolicy} {delta n f deg byz : Nat}
    (hval : validateGraphFloor p delta n f = true) (hdeg : deg ≥ delta) (hbyz : byz ≤ f) :
    deg - byz ≥ p.qRehab := by
  have ⟨⟨_, _, _, h4⟩, hd, _⟩ := validateGraphFloor_implies_band hval; omega

/-- Single rehabilitation phase advancement under quorum `q_rehab` and backoff `vigilDuration`. -/
def advancePhase (p : RehabPolicy) (gen : Nat) (phase : ExilePhase) (votes vigilTicks : Nat) :
    ExilePhase :=
  match phase with
  | .quarantined => if votes ≥ p.qRehab then .canary else .quarantined
  | .canary => if votes ≥ p.qRehab then .pharmacovigilance else .canary
  | .pharmacovigilance =>
    if votes ≥ p.qRehab ∧ vigilTicks ≥ p.vigilDuration gen then .active else .pharmacovigilance
  | .active => .active

/-- Deadlock-freedom: once `q_rehab` honest votes and `vigilDuration` elapse, 3 steps always reach `active`. -/
theorem rehab_deadlock_free (p : RehabPolicy) (gen : Nat) (phase : ExilePhase)
    {votes vigilTicks : Nat} (hv : votes ≥ p.qRehab) (ht : vigilTicks ≥ p.vigilDuration gen) :
    advancePhase p gen (advancePhase p gen (advancePhase p gen phase votes vigilTicks) votes vigilTicks)
      votes vigilTicks = .active := by
  cases phase <;> simp [advancePhase, hv, ht]

/-! ### Stateful finite-vote `RehabState` & `DegreeLieProof` (`rehab.rs`, `degree.rs`) -/

private def dedupList [BEq α] : List α → List α
  | [] => []
  | x :: xs => if xs.contains x then dedupList xs else x :: dedupList xs

private def insertUnique [BEq α] (x : α) (xs : List α) : List α :=
  if xs.contains x then xs else x :: xs

private def unionUnique [BEq α] (xs ys : List α) : List α :=
  ys.foldl (fun acc y => insertUnique y acc) (dedupList xs)

/-- Executable finite-vote model mirroring `stoch_crdt::RehabLattice` stateful voting and quorum methods. -/
structure RehabState where
  subjectId : Nat
  generation : Nat
  phase : ExilePhase
  attestedFraudLogs : List Nat
  fraudVotes : List (Nat × Nat)
  rehabVotes : List (Nat × ExilePhase × Nat)
  deriving DecidableEq

namespace RehabState

def newActiveFor (subjectId : Nat) : RehabState :=
  { subjectId, generation := 0, phase := .active
    attestedFraudLogs := [], fraudVotes := [], rehabVotes := [] }

def toLattice (s : RehabState) : RehabLattice :=
  { subjectId := s.subjectId
    generation := s.generation
    phase := s.phase
    attestedFraudLogs := fun d => s.attestedFraudLogs.contains d
    fraudVotes := fun x => s.fraudVotes.contains x
    rehabVotes := fun x => s.rehabVotes.contains x }

def countFraudVotes (s : RehabState) (gen : Nat) : Nat :=
  (dedupList (s.fraudVotes.filter (fun kv => kv.1 == gen && kv.2 != s.subjectId))).length

def countRehabVotes (s : RehabState) (gen : Nat) (target : ExilePhase) : Nat :=
  (dedupList (s.rehabVotes.filter (fun kv => kv.1 == gen && kv.2.1 == target && kv.2.2 != s.subjectId))).length

/-- Appending an already-present fraud vote never increases `countFraudVotes` (universal deduplication). -/
theorem countFraudVotes_cons_dup (s : RehabState) (gen : Nat) (v : Nat × Nat)
    (hmem : v ∈ s.fraudVotes) :
    ({ s with fraudVotes := v :: s.fraudVotes }).countFraudVotes gen = s.countFraudVotes gen := by
  dsimp only [countFraudVotes]
  rw [List.filter_cons]
  by_cases hp : (v.1 == gen && v.2 != s.subjectId) = true
  · simp only [hp, ↓reduceIte]
    have hmf : v ∈ s.fraudVotes.filter (fun kv => kv.1 == gen && kv.2 != s.subjectId) :=
      List.mem_filter.mpr ⟨hmem, hp⟩
    have hc : (s.fraudVotes.filter (fun kv => kv.1 == gen && kv.2 != s.subjectId)).contains v = true :=
      List.contains_iff_mem.mpr hmf
    dsimp only [dedupList]
    rw [hc]; rfl
  · simp [hp]

/-- Appending an already-present rehab vote never increases `countRehabVotes` (universal deduplication). -/
theorem countRehabVotes_cons_dup (s : RehabState) (gen : Nat) (target : ExilePhase)
    (v : Nat × ExilePhase × Nat) (hmem : v ∈ s.rehabVotes) :
    ({ s with rehabVotes := v :: s.rehabVotes }).countRehabVotes gen target =
      s.countRehabVotes gen target := by
  dsimp only [countRehabVotes]
  rw [List.filter_cons]
  by_cases hp : (v.1 == gen && v.2.1 == target && v.2.2 != s.subjectId) = true
  · simp only [hp, ↓reduceIte]
    have hmf : v ∈ s.rehabVotes.filter (fun kv => kv.1 == gen && kv.2.1 == target && kv.2.2 != s.subjectId) :=
      List.mem_filter.mpr ⟨hmem, hp⟩
    have hc : (s.rehabVotes.filter (fun kv => kv.1 == gen && kv.2.1 == target && kv.2.2 != s.subjectId)).contains v = true :=
      List.contains_iff_mem.mpr hmf
    dsimp only [dedupList]
    rw [hc]; rfl
  · simp [hp]

/-- Records a fraud vote and advances generation/quarantine when `qFraud` is reached.
Callers are expected to pass a validated `p : RehabPolicy` (`p.valid`, mirroring
`RehabPolicy::new` in `crates/stoch-crdt/src/rehab.rs`). -/
def voteQuarantine (s : RehabState) (p : RehabPolicy) (voterId fraudDigest : Nat) :
    Except CrdtError (Bool × RehabState) :=
  if voterId == s.subjectId then .error .quorumViolation
  else
    let nextGen := s.generation + 1
    let logs := insertUnique fraudDigest s.attestedFraudLogs
    let fVotes := insertUnique (nextGen, voterId) s.fraudVotes
    let s1 : RehabState := { s with attestedFraudLogs := logs, fraudVotes := fVotes }
    if s1.countFraudVotes nextGen ≥ p.qFraud then
      .ok (true, { s1 with generation := nextGen, phase := .quarantined })
    else .ok (false, s1)

def voteQuarantineVerified (s : RehabState) (p : RehabPolicy) (voterId : Nat)
    (voterPhase : ExilePhase) (fraudDigest : Nat) : Except CrdtError (Bool × RehabState) :=
  if !voterPhase.hasWitnessPower then .error .quorumViolation
  else s.voteQuarantine p voterId fraudDigest

/-- Records a rehabilitation vote and advances phase when `qRehab` (and backoff in
`pharmacovigilance`) is reached. Callers are expected to pass a validated `p : RehabPolicy`
(`p.valid`, mirroring `RehabPolicy::new` in `crates/stoch-crdt/src/rehab.rs`). -/
def voteAdvance (s : RehabState) (p : RehabPolicy) (voterId vigilTicks : Nat) :
    Except CrdtError (ExilePhase × RehabState) :=
  if voterId == s.subjectId then .error .quorumViolation
  else
    match s.phase with
    | .active => .ok (.active, s)
    | .quarantined =>
      let rVotes := insertUnique (s.generation, .canary, voterId) s.rehabVotes
      let s1 := { s with rehabVotes := rVotes }
      if s1.countRehabVotes s.generation .canary ≥ p.qRehab then
        .ok (.canary, { s1 with phase := .canary })
      else .ok (.quarantined, s1)
    | .canary =>
      let rVotes := insertUnique (s.generation, .pharmacovigilance, voterId) s.rehabVotes
      let s1 := { s with rehabVotes := rVotes }
      if s1.countRehabVotes s.generation .pharmacovigilance ≥ p.qRehab then
        .ok (.pharmacovigilance, { s1 with phase := .pharmacovigilance })
      else .ok (.canary, s1)
    | .pharmacovigilance =>
      if vigilTicks < p.vigilDuration s.generation then .error .quorumViolation
      else
        let rVotes := insertUnique (s.generation, .active, voterId) s.rehabVotes
        let s1 := { s with rehabVotes := rVotes }
        if s1.countRehabVotes s.generation .active ≥ p.qRehab then
          .ok (.active, { s1 with phase := .active })
        else .ok (.pharmacovigilance, s1)

def voteAdvanceVerified (s : RehabState) (p : RehabPolicy) (voterId : Nat)
    (voterPhase : ExilePhase) (vigilTicks : Nat) : Except CrdtError (ExilePhase × RehabState) :=
  if !voterPhase.hasWitnessPower then .error .quorumViolation
  else s.voteAdvance p voterId vigilTicks

private def applyQuorumFraud : Nat → RehabState → RehabPolicy → RehabState
  | 0, s, _ => s
  | fuel + 1, s, p =>
    if p.qFraud == 0 then s
    else
      let nextGen := s.generation + 1
      if s.countFraudVotes nextGen ≥ p.qFraud then
        applyQuorumFraud fuel { s with generation := nextGen, phase := .quarantined } p
      else s

private def applyQuorumRehab : Nat → RehabState → RehabPolicy → Nat → RehabState
  | 0, s, _, _ => s
  | fuel + 1, s, p, vigilTicks =>
    if p.qRehab == 0 then s
    else
      match s.phase with
      | .active => s
      | .quarantined =>
        if s.countRehabVotes s.generation .canary ≥ p.qRehab then
          applyQuorumRehab fuel { s with phase := .canary } p vigilTicks
        else s
      | .canary =>
        if s.countRehabVotes s.generation .pharmacovigilance ≥ p.qRehab then
          applyQuorumRehab fuel { s with phase := .pharmacovigilance } p vigilTicks
        else s
      | .pharmacovigilance =>
        if vigilTicks < p.vigilDuration s.generation then s
        else if s.countRehabVotes s.generation .active ≥ p.qRehab then
          applyQuorumRehab fuel { s with phase := .active } p vigilTicks
        else s

/-- Re-evaluates fraud and rehabilitation quorums against a validated `p : RehabPolicy`
(`p.valid`, mirroring `RehabPolicy::new` in `crates/stoch-crdt/src/rehab.rs`).
On degenerate zero thresholds (unreachable via `RehabPolicy::new`), each sub-pass
independently no-ops on its own zero threshold (`applyQuorumFraud` leaves generation/fraud
phase unchanged when `p.qFraud = 0`; `applyQuorumRehab` leaves `phase` unchanged when
`p.qRehab = 0`), so `applyQuorum` returns `s` unchanged when both are `0` (or when the
remaining non-zero threshold is unmet). -/
def applyQuorum (s : RehabState) (p : RehabPolicy) (observedVigilTicks : Nat) : RehabState :=
  let s1 := applyQuorumFraud (s.fraudVotes.length + 1) s p
  applyQuorumRehab 3 s1 p observedVigilTicks

def joinChecked (a b : RehabState) : Except CrdtError RehabState :=
  if a.subjectId != b.subjectId then .error .invalidDomain
  else
    let gp := if RehabLattice.pairLt a.generation a.phase b.generation b.phase
              then (b.generation, b.phase) else (a.generation, a.phase)
    .ok { subjectId := a.subjectId
          generation := gp.1
          phase := gp.2
          attestedFraudLogs := unionUnique a.attestedFraudLogs b.attestedFraudLogs
          fraudVotes := unionUnique a.fraudVotes b.fraudVotes
          rehabVotes := unionUnique a.rehabVotes b.rehabVotes }

def joinWithPolicy (a b : RehabState) (p : RehabPolicy) (observedVigilTicks : Nat) :
    Except CrdtError RehabState :=
  match a.joinChecked b with
  | .error e => .error e
  | .ok merged => .ok (merged.applyQuorum p observedVigilTicks)

theorem voteQuarantine_rejects_self (s : RehabState) (p : RehabPolicy) (digest : Nat) :
    s.voteQuarantine p s.subjectId digest = .error .quorumViolation := by
  simp [voteQuarantine]

theorem voteQuarantineVerified_rejects_probation (s : RehabState) (p : RehabPolicy)
    (voterId : Nat) {vp : ExilePhase} (hvp : vp ≠ .active) (digest : Nat) :
    s.voteQuarantineVerified p voterId vp digest = .error .quorumViolation := by
  have h : vp.hasWitnessPower = false := by cases vp <;> simp_all [ExilePhase.hasWitnessPower]
  simp [voteQuarantineVerified, h]

theorem voteAdvance_rejects_self (s : RehabState) (p : RehabPolicy) (ticks : Nat) :
    s.voteAdvance p s.subjectId ticks = .error .quorumViolation := by
  simp [voteAdvance]

theorem voteAdvance_rejects_early_active (s : RehabState) (p : RehabPolicy)
    (voterId ticks : Nat) (hns : voterId ≠ s.subjectId)
    (hph : s.phase = .pharmacovigilance) (hearly : ticks < p.vigilDuration s.generation) :
    s.voteAdvance p voterId ticks = .error .quorumViolation := by
  simp [voteAdvance, hns, hph, hearly]

theorem voteAdvanceVerified_rejects_probation (s : RehabState) (p : RehabPolicy)
    (voterId : Nat) {vp : ExilePhase} (hvp : vp ≠ .active) (ticks : Nat) :
    s.voteAdvanceVerified p voterId vp ticks = .error .quorumViolation := by
  have h : vp.hasWitnessPower = false := by cases vp <;> simp_all [ExilePhase.hasWitnessPower]
  simp [voteAdvanceVerified, h]

theorem joinWithPolicy_rejects_cross_subject (a b : RehabState) (p : RehabPolicy) (ticks : Nat)
    (hne : a.subjectId ≠ b.subjectId) :
    joinWithPolicy a b p ticks = .error .invalidDomain := by
  simp [joinWithPolicy, joinChecked, hne]

/-- Split quarantine votes across replicas (`1 + 1 = qFraud = 2`) trigger quarantine on `joinWithPolicy`. -/
theorem joinWithPolicy_split_votes_quarantine_witness :
    let p : RehabPolicy := ⟨2, 3, 100⟩
    let a : RehabState := { newActiveFor 42 with attestedFraudLogs := [99], fraudVotes := [(1, 1)] }
    let b : RehabState := { newActiveFor 42 with attestedFraudLogs := [99], fraudVotes := [(1, 2)] }
    match joinWithPolicy a b p 0 with
    | .ok m => m.generation = 1 ∧ m.phase = .quarantined
    | .error _ => False := by
  simp [joinWithPolicy, joinChecked, applyQuorum, applyQuorumFraud, applyQuorumRehab,
    countFraudVotes, countRehabVotes, dedupList, newActiveFor, RehabLattice.pairLt,
    unionUnique, insertUnique, ExilePhase.toNat]

private theorem applyQuorumFraud_zero_eq (fuel : Nat) (s : RehabState) (p : RehabPolicy)
    (hz : p.qFraud = 0) : applyQuorumFraud fuel s p = s := by
  cases fuel <;> simp [applyQuorumFraud, hz]

private theorem applyQuorumRehab_generation (fuel : Nat) (s : RehabState) (p : RehabPolicy)
    (ticks : Nat) : (applyQuorumRehab fuel s p ticks).generation = s.generation := by
  induction fuel generalizing s with
  | zero => rfl
  | succ f ih =>
    dsimp only [applyQuorumRehab]
    split
    · rfl
    · cases hph : s.phase with
      | quarantined =>
        dsimp only
        split
        · exact ih _
        · rfl
      | canary =>
        dsimp only
        split
        · exact ih _
        · rfl
      | pharmacovigilance =>
        dsimp only
        split
        · rfl
        · split
          · exact ih _
          · rfl
      | active => rfl

/-- Duplicate fraud votes from the same voter ID cannot spoof quorum `qFraud = 2`. -/
theorem duplicate_voter_cannot_spoof_quorum :
    let s : RehabState := { newActiveFor 42 with fraudVotes := [(1, 1), (1, 1)] }
    let s' := s.applyQuorum ⟨2, 3, 100⟩ 0
    s'.generation = 0 ∧ s'.phase = .active := by
  simp [applyQuorum, applyQuorumFraud, applyQuorumRehab, countFraudVotes,
    dedupList, newActiveFor]

/-- Degenerate `qFraud = 0` never triggers a generation advance during `applyQuorum`. -/
theorem applyQuorum_zero_qFraud_noop (s : RehabState) (p : RehabPolicy) (ticks : Nat)
    (hz : p.qFraud = 0) : (s.applyQuorum p ticks).generation = s.generation := by
  simp [applyQuorum, applyQuorumFraud_zero_eq _ _ _ hz, applyQuorumRehab_generation]

end RehabState

/-- Objective delay-free proof of degree under-reporting (`stoch_crdt::DegreeLieProof`). -/
structure DegreeLieProof where
  accused : Nat
  epoch : Nat
  claimedDeg : Nat
  witnessedNeighbors : List Nat
  witnesses : List Nat
  deriving DecidableEq

namespace DegreeLieProof

private def dedupNat : List Nat → List Nat
  | [] => []
  | x :: xs => if xs.contains x then dedupNat xs else x :: dedupNat xs

private def phaseMin (a b : ExilePhase) : ExilePhase :=
  if a.toNat ≤ b.toNat then a else b

private def lookupMinPhase (w : Nat) : List (Nat × ExilePhase) → Option ExilePhase
  | [] => none
  | (id, ph) :: rest =>
    let tail := lookupMinPhase w rest
    if id == w then
      match tail with
      | none => some ph
      | some tp => some (phaseMin ph tp)
    else tail

private def verifyNeighborContradiction (p : DegreeLieProof) : Except CrdtError Unit :=
  let distinctNeighbors := dedupNat (p.witnessedNeighbors.filter (fun n => n != p.accused))
  if distinctNeighbors.length ≤ p.claimedDeg then .error .quorumViolation
  else .ok ()

def verify (p : DegreeLieProof) (qFraud : Nat) : Except CrdtError Unit :=
  if qFraud == 0 then .error .invalidDomain
  else
    let distinctWitnesses := dedupNat (p.witnesses.filter (fun w => w != p.accused))
    if distinctWitnesses.length < qFraud then .error .quorumViolation
    else p.verifyNeighborContradiction

/-- Verifies quorum counting only distinct non-accused witnesses whose conservative minimum
declared phase in `witnessPhases` is `.active` (`degree.rs::verify_active`). -/
def verifyActive (p : DegreeLieProof) (qFraud : Nat)
    (witnessPhases : List (Nat × ExilePhase)) : Except CrdtError Unit :=
  if qFraud == 0 then .error .invalidDomain
  else
    let distinctActive := dedupNat (p.witnesses.filter (fun w =>
      w != p.accused &&
      match lookupMinPhase w witnessPhases with
      | some ph => ph.hasWitnessPower
      | none => false))
    if distinctActive.length < qFraud then .error .quorumViolation
    else p.verifyNeighborContradiction

theorem verify_rejects_zero_quorum (p : DegreeLieProof) :
    p.verify 0 = .error .invalidDomain := by
  simp [verify]

theorem verify_requires_strict_contradiction (p : DegreeLieProof) (q : Nat)
    (hq : q ≠ 0) (hle : (dedupNat (p.witnessedNeighbors.filter (fun n => n != p.accused))).length ≤ p.claimedDeg) :
    p.verify q = .error .quorumViolation := by
  simp only [verify, beq_iff_eq, hq, ↓reduceIte, verifyNeighborContradiction, hle]
  split <;> rfl

theorem verifyActive_rejects_probationary_witness :
    let proof : DegreeLieProof := ⟨9, 12, 1, [1, 2], [3, 4]⟩
    proof.verifyActive 2 [(3, .active), (4, .canary)] = .error .quorumViolation ∧
    proof.verifyActive 2 [(3, .active), (4, .active)] = .ok () := by
  constructor <;>
    simp [verifyActive, verifyNeighborContradiction, lookupMinPhase, phaseMin, dedupNat,
      ExilePhase.toNat, ExilePhase.hasWitnessPower]

/-- Duplicate phase entries fold conservatively via `min`, blocking spoofed `.active` overrides. -/
theorem verifyActive_conservative_min_order_witness :
    let proof : DegreeLieProof := ⟨9, 12, 1, [1, 2], [3, 4]⟩
    proof.verifyActive 2 [(3, .quarantined), (3, .active), (4, .active)] = .error .quorumViolation ∧
    proof.verifyActive 2 [(3, .active), (3, .quarantined), (4, .active)] = .error .quorumViolation := by
  constructor <;>
    simp [verifyActive, lookupMinPhase, phaseMin, dedupNat,
      ExilePhase.toNat, ExilePhase.hasWitnessPower]

end DegreeLieProof

end Stochology
