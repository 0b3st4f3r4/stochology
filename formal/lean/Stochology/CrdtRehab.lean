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

/-- Mirrors `RehabLattice::join` (`crates/stoch-crdt/src/lib.rs:565-583`). -/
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

/-- Mirrors `RehabLattice::join_checked` (`crates/stoch-crdt/src/lib.rs:543-551`). -/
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

/-- Mirrors `RehabPolicy::validate_graph_floor` (`crates/stoch-crdt/src/lib.rs:264-296`). -/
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

end Stochology
