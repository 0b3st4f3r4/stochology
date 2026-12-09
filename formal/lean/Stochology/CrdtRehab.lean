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

/-- Mirrors `RehabLattice::join` (`crates/stoch-crdt/src/lib.rs:565-579`). -/
def join (a b : RehabLattice) : RehabLattice :=
  if a.subjectId ≠ b.subjectId then a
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
  all_goals
    apply RehabLattice.ext <;> dsimp only <;>
      first
      | exact hac
      | omega
      | exact toNat_inj (by omega)
      | (intro x; simp [Bool.or_assoc])

theorem join_comm_fibered {a b : RehabLattice} (hab : a.subjectId = b.subjectId) :
    a.join b = b.join a := by
  dsimp only [join]
  simp only [hab, ne_eq, not_true_eq_false, ↓reduceIte, pairLt,
    Bool.or_eq_true, Bool.and_eq_true, beq_iff_eq, decide_eq_true_eq]
  repeat' split
  all_goals try (exfalso; omega)
  all_goals
    apply RehabLattice.ext <;> dsimp only <;>
      first
      | exact hab
      | omega
      | exact toNat_inj (by omega)
      | (intro x; simp [Bool.or_comm])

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

theorem joinChecked_assoc (a b c : RehabLattice) :
    (joinChecked a b).bind (fun ab => joinChecked ab c) =
      (joinChecked b c).bind (fun bc => joinChecked a bc) := by
  dsimp only [joinChecked, Except.bind]
  by_cases hab : (a.subjectId == b.subjectId) = true <;>
    by_cases hbc : (b.subjectId == c.subjectId) = true
  · have hab' : a.subjectId = b.subjectId := beq_iff_eq.mp hab
    have hbc' : b.subjectId = c.subjectId := beq_iff_eq.mp hbc
    have hac : (a.subjectId == c.subjectId) = true := beq_iff_eq.mpr (hab'.trans hbc')
    have h1 : (a.join b).subjectId = a.subjectId := by simp [join, hab']
    have h2 : (b.join c).subjectId = b.subjectId := by simp [join, hbc']
    simp [hab, hbc, h1, h2, hac, join_assoc_fibered hab' hbc']
  · have hab' : a.subjectId = b.subjectId := beq_iff_eq.mp hab
    have hbc' : b.subjectId ≠ c.subjectId := fun h => hbc (beq_iff_eq.mpr h)
    have h1 : (a.join b).subjectId = a.subjectId := by simp [join, hab']
    have hbcf : (b.subjectId == c.subjectId) = false := Bool.eq_false_iff.mpr hbc
    have hacf : (a.subjectId == c.subjectId) = false :=
      beq_false_of_ne (fun h => hbc' (hab'.symm.trans h))
    simp [hab, hbcf, h1, hacf]
  · have hbc' : b.subjectId = c.subjectId := beq_iff_eq.mp hbc
    have h2 : (b.join c).subjectId = b.subjectId := by simp [join, hbc']
    have habf : (a.subjectId == b.subjectId) = false := Bool.eq_false_iff.mpr hab
    simp [habf, hbc, h2]
  · have habf : (a.subjectId == b.subjectId) = false := Bool.eq_false_iff.mpr hab
    have hbcf : (b.subjectId == c.subjectId) = false := Bool.eq_false_iff.mpr hbc
    simp [habf, hbcf]

private def ceA : RehabLattice := mkSnapshot 1 0 .active
private def ceB : RehabLattice := mkSnapshot 2 0 .active
private def ceC : RehabLattice := mkSnapshot 1 1 .quarantined

/-- Explicit counterexample: `RehabLattice::join` breaks commutativity across `subject_id`. -/
theorem join_not_comm_cross_subject : ceA.join ceB ≠ ceB.join ceA := by
  intro h
  have hs := congrArg RehabLattice.subjectId h
  simp [ceA, ceB, mkSnapshot, join] at hs

/-- Explicit counterexample: `RehabLattice::join` breaks associativity across `subject_id`. -/
theorem join_not_assoc_cross_subject : (ceA.join ceB).join ceC ≠ ceA.join (ceB.join ceC) := by
  intro h
  have hg := congrArg RehabLattice.generation h
  simp [ceA, ceB, ceC, mkSnapshot, join, pairLt] at hg

end RehabLattice

/-- Byzantine 1-hop quorum band (`App. A §A.6 #26a`). -/
def inByzantineBand (f delta qFraud qRehab : Nat) : Prop :=
  f + 1 ≤ qFraud ∧ qFraud ≤ delta - f - 1 ∧ qFraud + 1 ≤ qRehab ∧ qRehab ≤ delta - f

/-- Existence of `(q_fraud, q_rehab)` in the 1-hop band holds iff `δ(G) ≥ 2f + 2`. -/
theorem byzantine_band_iff (f delta : Nat) :
    (∃ qFraud qRehab : Nat, inByzantineBand f delta qFraud qRehab) ↔ delta ≥ 2 * f + 2 := by
  constructor
  · rintro ⟨qf, qr, h1, _, h3, h4⟩
    omega
  · intro hdelta
    refine ⟨f + 1, f + 2, ?_⟩
    simp only [inByzantineBand]
    omega

/-- In any graph with `n ≥ δ(G) + 1`, band non-emptiness forces `δ(G) ≥ 2f + 2` and `n ≥ 2f + 3`. -/
theorem byzantine_band_graph_iff (f delta n : Nat) (hn : n ≥ delta + 1) :
    (∃ qFraud qRehab : Nat, inByzantineBand f delta qFraud qRehab) ↔
      (delta ≥ 2 * f + 2 ∧ n ≥ 2 * f + 3) := by
  rw [byzantine_band_iff]
  omega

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
  refine ⟨⟨h1, ?_, h3, h4⟩, hd, hn⟩
  omega

theorem band_implies_validateGraphFloor {f delta n qFraud qRehab tBase : Nat}
    (hb : inByzantineBand f delta qFraud qRehab) (hn : n ≥ delta + 1) :
    validateGraphFloor ⟨qFraud, qRehab, tBase⟩ delta n f = true := by
  have hd : delta ≥ 2 * f + 2 := (byzantine_band_iff f delta).mp ⟨qFraud, qRehab, hb⟩
  rcases hb with ⟨h1, _, h3, h4⟩
  simp only [validateGraphFloor, Bool.and_eq_true, decide_eq_true_eq]
  omega

/-- Safety: `≤ f` Byzantine neighbors cannot reach `q_fraud ≥ f + 1`. -/
theorem byzantine_cannot_frame (p : RehabPolicy) {f b : Nat}
    (hf : f + 1 ≤ p.qFraud) (hb : b ≤ f) : b < p.qFraud := by omega

/-- Liveness floor: any node with `deg ≥ δ(G)` and `≤ f` Byzantine neighbors has `≥ q_rehab` honest neighbors. -/
theorem honest_neighbors_reach_q_rehab {p : RehabPolicy} {delta n f deg byz : Nat}
    (hval : validateGraphFloor p delta n f = true) (hdeg : deg ≥ delta) (hbyz : byz ≤ f) :
    deg - byz ≥ p.qRehab := by
  have ⟨⟨_, _, _, h4⟩, hd, _⟩ := validateGraphFloor_implies_band hval
  omega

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
