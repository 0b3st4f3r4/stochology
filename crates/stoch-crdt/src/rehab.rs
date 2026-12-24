//! Clock-free monotonic revocable rehabilitation lattices and asymmetric quorum policies.

use alloc::collections::BTreeSet;

use crate::{CrdtError, JoinSemilattice, UNIT};

/// Clock-free monotonic rehabilitation phase within an exile generation.
///
/// Ordering obeys `Quarantined < Canary < Pharmacovigilance < Active`.
#[derive(Clone, Copy, PartialEq, Eq, PartialOrd, Ord, Debug)]
pub enum ExilePhase {
    /// Isolated in quarantine with zero flow conductance and zero witness weight.
    Quarantined,
    /// Restricted probe re-entry with tight conductance cap and zero witness weight.
    Canary,
    /// Extended probationary surveillance with elevated cap and zero witness weight.
    Pharmacovigilance,
    /// Fully reintegrated with nominal conductance and normal witness participation.
    Active,
}

impl ExilePhase {
    /// Returns `true` only when fully [`ExilePhase::Active`].
    ///
    /// Both `Canary` and `Pharmacovigilance` carry zero probationary witness weight.
    #[must_use]
    pub const fn has_witness_power(self) -> bool {
        matches!(self, Self::Active)
    }

    /// Maximum permitted conductance relative to nominal flow, scaled by [`UNIT`].
    #[must_use]
    pub const fn conductance_cap_millionths(self) -> i64 {
        match self {
            Self::Active => UNIT,
            Self::Pharmacovigilance => 350_000,
            Self::Canary => 50_000,
            Self::Quarantined => 0,
        }
    }
}

/// Asymmetric quorum and exponential-backoff policy governing [`RehabLattice`].
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub struct RehabPolicy {
    /// Minimum distinct witnesses required to trigger quarantine (`q_fraud < q_rehab`).
    pub q_fraud: usize,
    /// Minimum distinct witnesses required to advance a rehabilitation phase.
    pub q_rehab: usize,
    /// Baseline probation duration `T_base > 0` for generation-1 pharmacovigilance.
    pub t_base: u64,
}

impl RehabPolicy {
    /// Validates `0 < q_fraud < q_rehab` and `t_base > 0`.
    pub const fn new(q_fraud: usize, q_rehab: usize, t_base: u64) -> Result<Self, CrdtError> {
        if q_fraud == 0 || q_fraud >= q_rehab || t_base == 0 {
            return Err(CrdtError::InvalidDomain(
                "rehabilitation policy requires 0 < q_fraud < q_rehab and t_base > 0",
            ));
        }
        Ok(Self {
            q_fraud,
            q_rehab,
            t_base,
        })
    }

    /// Validates Byzantine-safe quorum parameters (`q_fraud >= max_byzantine + 1` and
    /// `q_fraud < q_rehab`, rejecting undersized `q_fraud = 1` when `max_byzantine >= 1`).
    pub const fn new_byzantine(
        q_fraud: usize,
        q_rehab: usize,
        t_base: u64,
        max_byzantine: usize,
    ) -> Result<Self, CrdtError> {
        let Some(min_fraud) = max_byzantine.checked_add(1) else {
            return Err(CrdtError::InvalidDomain("max_byzantine overflow"));
        };
        if q_fraud < min_fraud || q_fraud >= q_rehab || t_base == 0 {
            return Err(CrdtError::QuorumViolation(
                "rehabilitation policy requires max_byzantine + 1 <= q_fraud < q_rehab and t_base > 0",
            ));
        }
        Ok(Self {
            q_fraud,
            q_rehab,
            t_base,
        })
    }

    /// Computes exponential probation horizon `T_vigil(g) = t_base * 2^(g - 1)` for `g >= 1`,
    /// or `0` when `generation == 0` (never exiled).
    pub fn vigil_duration(self, generation: u64) -> Result<u64, CrdtError> {
        if generation == 0 {
            return Ok(0);
        }
        let exp = u32::try_from(generation - 1)
            .map_err(|_| CrdtError::InvalidDomain("exile generation shift overflow"))?;
        let mult = 1_u64
            .checked_shl(exp)
            .ok_or(CrdtError::InvalidDomain("exponential backoff shift overflow"))?;
        self.t_base
            .checked_mul(mult)
            .ok_or(CrdtError::InvalidDomain("exponential backoff multiplication overflow"))
    }

    /// Checks `min_degree >= 2*f + 2`, `num_nodes >= 2*f + 3`, `f + 1 <= q_fraud <= min_degree - f + 1`,
    /// and `q_fraud + 1 <= q_rehab <= min_degree - f` so an honest exiled peer can always reach `q_rehab`.
    pub fn validate_graph_floor(
        self,
        min_degree: usize,
        num_nodes: usize,
        max_byzantine: usize,
    ) -> Result<(), CrdtError> {
        let min_deg_req = max_byzantine
            .checked_mul(2)
            .and_then(|v| v.checked_add(2))
            .ok_or(CrdtError::InvalidDomain("degree floor overflow"))?;
        let min_nodes_req = min_deg_req
            .checked_add(1)
            .ok_or(CrdtError::InvalidDomain("node floor overflow"))?;
        if min_degree < min_deg_req || num_nodes < min_nodes_req {
            return Err(CrdtError::QuorumViolation(
                "graph violates minimum rehabilitation degree/size floor (2f+2 / 2f+3)",
            ));
        }
        let fraud_lo = max_byzantine + 1;
        let fraud_hi = min_degree - max_byzantine + 1;
        let rehab_hi = min_degree - max_byzantine;
        if self.q_fraud < fraud_lo || self.q_fraud > fraud_hi {
            return Err(CrdtError::QuorumViolation(
                "q_fraud outside [f+1, delta(G)-f+1]",
            ));
        }
        if self.q_rehab <= self.q_fraud || self.q_rehab > rehab_hi {
            return Err(CrdtError::QuorumViolation(
                "q_rehab outside [q_fraud+1, delta(G)-f] (rehabilitation deadlock risk)",
            ));
        }
        Ok(())
    }
}

/// Replicated, clock-free revocable rehabilitation lattice for a node.
///
/// Higher `(generation, phase)` dominates lexicographically, so a new quarantine at `g + 1`
/// dominates any concurrent promotion inside `g`, while attested fraud digests accumulate
/// permanently in `attested_fraud_logs`.
#[derive(Clone, PartialEq, Eq, Debug)]
pub struct RehabLattice {
    subject_id: [u8; 32],
    generation: u64,
    phase: ExilePhase,
    attested_fraud_logs: BTreeSet<[u8; 32]>,
    fraud_votes: BTreeSet<(u64, [u8; 32])>,
    rehab_votes: BTreeSet<(u64, ExilePhase, [u8; 32])>,
}

impl Default for RehabLattice {
    fn default() -> Self {
        Self::new_active()
    }
}

impl RehabLattice {
    /// Constructs a healthy peer at generation `0` in [`ExilePhase::Active`].
    #[must_use]
    pub const fn new_active() -> Self {
        Self::new_active_for([0_u8; 32])
    }

    /// Constructs a healthy peer bound to `subject_id` (enforcing non-self voting).
    #[must_use]
    pub const fn new_active_for(subject_id: [u8; 32]) -> Self {
        Self {
            subject_id,
            generation: 0,
            phase: ExilePhase::Active,
            attested_fraud_logs: BTreeSet::new(),
            fraud_votes: BTreeSet::new(),
            rehab_votes: BTreeSet::new(),
        }
    }

    /// Constructs a lattice snapshot directly at `(generation, phase)` for property testing or replay.
    #[must_use]
    pub const fn at_state(generation: u64, phase: ExilePhase) -> Self {
        Self::at_state_for([0_u8; 32], generation, phase)
    }

    /// Constructs a lattice snapshot bound to `subject_id` at `(generation, phase)` for verified replay.
    #[must_use]
    pub const fn at_state_for(subject_id: [u8; 32], generation: u64, phase: ExilePhase) -> Self {
        Self {
            subject_id,
            generation,
            phase,
            attested_fraud_logs: BTreeSet::new(),
            fraud_votes: BTreeSet::new(),
            rehab_votes: BTreeSet::new(),
        }
    }

    /// Subject identifier associated with this rehabilitation record.
    #[must_use]
    pub const fn subject_id(&self) -> [u8; 32] {
        self.subject_id
    }

    /// Current exile generation (`0` if never quarantined, `>= 1` once exiled).
    #[must_use]
    pub const fn generation(&self) -> u64 {
        self.generation
    }

    /// Current phase within the active exile generation.
    #[must_use]
    pub const fn phase(&self) -> ExilePhase {
        self.phase
    }

    /// Count of permanent attested fraud digests retained across recoveries.
    #[must_use]
    pub fn attested_fraud_count(&self) -> usize {
        self.attested_fraud_logs.len()
    }

    /// Returns `nominal_weight` strictly when [`ExilePhase::Active`], otherwise `0`.
    #[must_use]
    pub const fn witness_weight(&self, nominal_weight: u64) -> u64 {
        if self.phase.has_witness_power() {
            nominal_weight
        } else {
            0
        }
    }

    /// Records a peer vote to quarantine for an attested fraud digest at the next generation.
    ///
    /// Rejects self-votes (`voter_id == subject_id`). Transitions into
    /// `(generation + 1, Quarantined)` once `policy.q_fraud` distinct voters endorse.
    pub fn vote_quarantine(
        &mut self,
        policy: &RehabPolicy,
        voter_id: [u8; 32],
        fraud_digest: [u8; 32],
    ) -> Result<bool, CrdtError> {
        if voter_id == self.subject_id {
            return Err(CrdtError::QuorumViolation("self-attestation forbidden"));
        }
        self.attested_fraud_logs.insert(fraud_digest);
        let next_gen = self
            .generation
            .checked_add(1)
            .ok_or(CrdtError::InvalidDomain("exile generation overflow"))?;
        self.fraud_votes.insert((next_gen, voter_id));
        let count = self
            .fraud_votes
            .range((next_gen, [0_u8; 32])..=(next_gen, [u8::MAX; 32]))
            .count();
        if count >= policy.q_fraud {
            self.generation = next_gen;
            self.phase = ExilePhase::Quarantined;
            Ok(true)
        } else {
            Ok(false)
        }
    }

    /// Records a quarantine vote only from a witness currently holding [`ExilePhase::Active`] power.
    pub fn vote_quarantine_verified(
        &mut self,
        policy: &RehabPolicy,
        voter_id: [u8; 32],
        voter_phase: ExilePhase,
        fraud_digest: [u8; 32],
    ) -> Result<bool, CrdtError> {
        if !voter_phase.has_witness_power() {
            return Err(CrdtError::QuorumViolation(
                "probationary peer carries zero witness voting weight",
            ));
        }
        self.vote_quarantine(policy, voter_id, fraud_digest)
    }

    /// Records a witness vote to advance `self.phase` one step forward within the current generation.
    ///
    /// Rejects self-votes (`voter_id == subject_id`). Transitions occur strictly along
    /// `Quarantined -> Canary -> Pharmacovigilance -> Active`, require at least
    /// `policy.q_rehab` votes, and guard `Pharmacovigilance -> Active` with
    /// `vigil_ticks >= policy.vigil_duration(self.generation)`.
    pub fn vote_advance(
        &mut self,
        policy: &RehabPolicy,
        voter_id: [u8; 32],
        vigil_ticks: u64,
    ) -> Result<ExilePhase, CrdtError> {
        if voter_id == self.subject_id {
            return Err(CrdtError::QuorumViolation("self-attestation forbidden"));
        }
        let target = match self.phase {
            ExilePhase::Quarantined => ExilePhase::Canary,
            ExilePhase::Canary => ExilePhase::Pharmacovigilance,
            ExilePhase::Pharmacovigilance => ExilePhase::Active,
            ExilePhase::Active => return Ok(ExilePhase::Active),
        };
        if target == ExilePhase::Active {
            let required = policy.vigil_duration(self.generation)?;
            if vigil_ticks < required {
                return Err(CrdtError::QuorumViolation(
                    "pharmacovigilance backoff window has not elapsed",
                ));
            }
        }
        self.rehab_votes.insert((self.generation, target, voter_id));
        let count = self
            .rehab_votes
            .range((self.generation, target, [0_u8; 32])..=(self.generation, target, [u8::MAX; 32]))
            .count();
        if count >= policy.q_rehab {
            self.phase = target;
        }
        Ok(self.phase)
    }

    /// Records a rehabilitation advancement vote only from an [`ExilePhase::Active`] witness.
    pub fn vote_advance_verified(
        &mut self,
        policy: &RehabPolicy,
        voter_id: [u8; 32],
        voter_phase: ExilePhase,
        vigil_ticks: u64,
    ) -> Result<ExilePhase, CrdtError> {
        if !voter_phase.has_witness_power() {
            return Err(CrdtError::QuorumViolation(
                "probationary peer carries zero witness voting weight",
            ));
        }
        self.vote_advance(policy, voter_id, vigil_ticks)
    }

    /// Re-evaluates accumulated vote cardinalities after a CRDT join against `policy`.
    pub fn apply_quorum(
        &mut self,
        policy: &RehabPolicy,
        observed_vigil_ticks: u64,
    ) -> Result<(), CrdtError> {
        loop {
            let next_gen = self
                .generation
                .checked_add(1)
                .ok_or(CrdtError::InvalidDomain("exile generation overflow"))?;
            let f_count = self
                .fraud_votes
                .range((next_gen, [0_u8; 32])..=(next_gen, [u8::MAX; 32]))
                .filter(|(_, id)| *id != self.subject_id)
                .count();
            if f_count >= policy.q_fraud {
                self.generation = next_gen;
                self.phase = ExilePhase::Quarantined;
                continue;
            }
            break;
        }
        loop {
            let target = match self.phase {
                ExilePhase::Quarantined => ExilePhase::Canary,
                ExilePhase::Canary => ExilePhase::Pharmacovigilance,
                ExilePhase::Pharmacovigilance => ExilePhase::Active,
                ExilePhase::Active => break,
            };
            if target == ExilePhase::Active
                && observed_vigil_ticks < policy.vigil_duration(self.generation)?
            {
                break;
            }
            let r_count = self
                .rehab_votes
                .range((self.generation, target, [0_u8; 32])..=(self.generation, target, [u8::MAX; 32]))
                .filter(|(_, _, id)| *id != self.subject_id)
                .count();
            if r_count >= policy.q_rehab {
                self.phase = target;
            } else {
                break;
            }
        }
        Ok(())
    }

    /// Joins `other` safely, returning `Err(CrdtError::InvalidDomain)` on `subject_id` mismatch.
    pub fn join_checked(&mut self, other: &Self) -> Result<(), CrdtError> {
        if self.subject_id != other.subject_id {
            return Err(CrdtError::InvalidDomain(
                "cannot merge RehabLattice states across distinct subject_id values",
            ));
        }
        self.join(other);
        Ok(())
    }

    /// Joins `other` as a join-semilattice and immediately re-evaluates merged quorums.
    pub fn join_with_policy(
        &mut self,
        other: &Self,
        policy: &RehabPolicy,
        observed_vigil_ticks: u64,
    ) -> Result<(), CrdtError> {
        self.join_checked(other)?;
        self.apply_quorum(policy, observed_vigil_ticks)
    }
}

impl JoinSemilattice for RehabLattice {
    /// Merges two [`RehabLattice`] states; protocol callers MUST use [`RehabLattice::join_checked`].
    ///
    /// Note: on `subject_id` mismatch this trait impl picks the smaller `subject_id` only to
    /// satisfy total lattice axioms in homogeneous algebraic property tests; host callers
    /// must invoke [`RehabLattice::join_checked`] so cross-subject merges fail closed.
    fn join(&mut self, other: &Self) {
        if self.subject_id != other.subject_id {
            if other.subject_id < self.subject_id {
                *self = other.clone();
            }
            return;
        }
        if (other.generation, other.phase) > (self.generation, self.phase) {
            self.generation = other.generation;
            self.phase = other.phase;
        }
        self.attested_fraud_logs
            .extend(other.attested_fraud_logs.iter().copied());
        self.fraud_votes.extend(other.fraud_votes.iter().copied());
        self.rehab_votes.extend(other.rehab_votes.iter().copied());
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn id(byte: u8) -> [u8; 32] {
        [byte; 32]
    }

    #[test]
    fn rehabilitation_lattice_enforces_probation_zero_weight_and_backoff() {
        let policy = RehabPolicy::new(2, 3, 100).expect("valid policy");
        assert!(matches!(RehabPolicy::new(3, 3, 100), Err(CrdtError::InvalidDomain(_))));
        assert!(matches!(RehabPolicy::new(1, 2, 0), Err(CrdtError::InvalidDomain(_))));

        let mut node = RehabLattice::new_active();
        assert_eq!(node.witness_weight(10), 10);

        assert!(!node.vote_quarantine(&policy, id(1), id(99)).expect("ok"));
        assert!(node.vote_quarantine(&policy, id(2), id(99)).expect("ok"));
        assert_eq!(node.generation(), 1);
        assert_eq!(node.phase(), ExilePhase::Quarantined);
        assert_eq!(node.witness_weight(10), 0);
        assert_eq!(node.phase().conductance_cap_millionths(), 0);

        for v in [id(1), id(2), id(3)] {
            node.vote_advance(&policy, v, 0).expect("advance canary");
        }
        assert_eq!(node.phase(), ExilePhase::Canary);
        assert!(!node.phase().has_witness_power());
        assert_eq!(node.witness_weight(10), 0);
        assert_eq!(node.phase().conductance_cap_millionths(), 50_000);

        for v in [id(1), id(2), id(3)] {
            node.vote_advance(&policy, v, 0).expect("advance vigil");
        }
        assert_eq!(node.phase(), ExilePhase::Pharmacovigilance);
        assert!(!node.phase().has_witness_power());
        assert_eq!(node.witness_weight(10), 0);
        assert_eq!(node.phase().conductance_cap_millionths(), 350_000);

        assert!(matches!(
            node.vote_advance(&policy, id(1), 99),
            Err(CrdtError::QuorumViolation(_))
        ));
        for v in [id(1), id(2), id(3)] {
            node.vote_advance(&policy, v, 100).expect("advance active");
        }
        assert_eq!(node.phase(), ExilePhase::Active);
        assert_eq!(node.witness_weight(10), 10);
        assert_eq!(node.attested_fraud_count(), 1);

        assert_eq!(policy.vigil_duration(2), Ok(200));
        assert_eq!(policy.vigil_duration(3), Ok(400));

        assert_eq!(policy.validate_graph_floor(4, 5, 1), Ok(()));
        assert!(matches!(
            policy.validate_graph_floor(3, 4, 1),
            Err(CrdtError::QuorumViolation(_))
        ));

        let subject = id(42);
        let mut a = RehabLattice::new_active_for(subject);
        assert!(matches!(
            a.vote_quarantine(&policy, subject, id(99)),
            Err(CrdtError::QuorumViolation(_))
        ));
        assert!(matches!(
            a.vote_quarantine_verified(&policy, id(1), ExilePhase::Quarantined, id(99)),
            Err(CrdtError::QuorumViolation(_))
        ));
        let mut b = RehabLattice::new_active_for(subject);
        assert!(!a.vote_quarantine_verified(&policy, id(1), ExilePhase::Active, id(99)).unwrap());
        assert!(!b.vote_quarantine_verified(&policy, id(2), ExilePhase::Active, id(99)).unwrap());
        a.join_with_policy(&b, &policy, 0).expect("quorum join ok");
        assert_eq!(a.generation(), 1);
        assert_eq!(a.phase(), ExilePhase::Quarantined);
    }

    #[test]
    fn cross_subject_join_and_byzantine_policy_guards() {
        assert!(matches!(
            RehabPolicy::new_byzantine(1, 2, 100, 1),
            Err(CrdtError::QuorumViolation(_))
        ));
        assert!(RehabPolicy::new_byzantine(2, 3, 100, 1).is_ok());

        let mut left = RehabLattice::new_active_for(id(1));
        let mut right = RehabLattice::new_active_for(id(2));
        let policy = RehabPolicy::new(2, 3, 100).unwrap();
        assert!(!right
            .vote_quarantine_verified(&policy, id(10), ExilePhase::Active, id(99))
            .unwrap());
        assert!(right
            .vote_quarantine_verified(&policy, id(11), ExilePhase::Active, id(99))
            .unwrap());
        assert_eq!(right.phase(), ExilePhase::Quarantined);
        assert!(matches!(left.join_checked(&right), Err(CrdtError::InvalidDomain(_))));
        left.join(&right);
        assert_eq!(left.subject_id(), id(1));
        assert_eq!(left.phase(), ExilePhase::Active);
    }

    #[test]
    fn rehab_lattice_cross_subject_join_satisfies_global_aci() {
        let policy = RehabPolicy::new(2, 3, 100).unwrap();

        let mut a0 = RehabLattice::new_active_for(id(1));
        a0.vote_quarantine_verified(&policy, id(10), ExilePhase::Active, id(50))
            .unwrap();

        let mut a1 = RehabLattice::new_active_for(id(1));
        a1.vote_quarantine_verified(&policy, id(11), ExilePhase::Active, id(51))
            .unwrap();

        let mut b = RehabLattice::new_active_for(id(2));
        b.vote_quarantine_verified(&policy, id(10), ExilePhase::Active, id(60))
            .unwrap();
        b.vote_quarantine_verified(&policy, id(11), ExilePhase::Active, id(60))
            .unwrap();
        assert_eq!(b.phase(), ExilePhase::Quarantined);

        let mut c = RehabLattice::new_active_for(id(3));
        c.vote_quarantine_verified(&policy, id(12), ExilePhase::Active, id(70))
            .unwrap();

        let samples = [a0, a1, b, c];
        let join_of = |x: &RehabLattice, y: &RehabLattice| {
            let mut out = x.clone();
            out.join(y);
            out
        };

        for x in &samples {
            assert_eq!(&join_of(x, x), x);
            for y in &samples {
                assert_eq!(join_of(x, y), join_of(y, x));
                for z in &samples {
                    assert_eq!(join_of(&join_of(x, y), z), join_of(x, &join_of(y, z)));
                }
            }
        }
    }

    #[test]
    fn rehab_policy_boundaries_verified_advance_and_quorum_transitions() {
        assert_eq!(ExilePhase::Active.conductance_cap_millionths(), UNIT);
        assert!(matches!(
            RehabPolicy::new_byzantine(1, 2, 10, usize::MAX),
            Err(CrdtError::InvalidDomain(_))
        ));

        let policy = RehabPolicy::new(2, 3, 10).expect("valid");
        assert_eq!(policy.vigil_duration(0), Ok(0));
        assert!(matches!(
            policy.vigil_duration(u64::from(u32::MAX) + 2),
            Err(CrdtError::InvalidDomain(_))
        ));

        // Graph floor rejections for q_fraud and q_rehab bounds.
        let bad_fraud = RehabPolicy::new(5, 6, 10).unwrap();
        assert!(matches!(
            bad_fraud.validate_graph_floor(4, 5, 1),
            Err(CrdtError::QuorumViolation(_))
        ));
        let bad_rehab = RehabPolicy::new(2, 4, 10).unwrap();
        assert!(matches!(
            bad_rehab.validate_graph_floor(4, 5, 1),
            Err(CrdtError::QuorumViolation(_))
        ));

        let def = RehabLattice::default();
        assert_eq!(def, RehabLattice::new_active());
        let snap = RehabLattice::at_state(2, ExilePhase::Canary);
        assert_eq!(snap.generation(), 2);
        assert_eq!(snap.phase(), ExilePhase::Canary);

        // Self-vote and Active no-op on vote_advance, plus vote_advance_verified.
        let mut node = RehabLattice::new_active_for(id(1));
        assert!(matches!(
            node.vote_advance(&policy, id(1), 0),
            Err(CrdtError::QuorumViolation(_))
        ));
        assert_eq!(node.vote_advance(&policy, id(2), 0), Ok(ExilePhase::Active));

        assert!(!node.vote_quarantine(&policy, id(2), id(88)).unwrap());
        assert!(node.vote_quarantine(&policy, id(3), id(88)).unwrap());
        assert_eq!(node.phase(), ExilePhase::Quarantined);

        assert!(matches!(
            node.vote_advance_verified(&policy, id(2), ExilePhase::Canary, 0),
            Err(CrdtError::QuorumViolation(_))
        ));
        for voter in [id(2), id(3), id(4)] {
            let _ = node.vote_advance_verified(&policy, voter, ExilePhase::Active, 0).unwrap();
        }
        assert_eq!(node.phase(), ExilePhase::Canary);

        // Advance Canary -> Pharmacovigilance -> Active via join + apply_quorum.
        let mut replica = RehabLattice::at_state(1, ExilePhase::Canary);
        for voter in [id(2), id(3), id(4)] {
            let _ = replica.vote_advance(&policy, voter, 0).unwrap();
        }
        assert_eq!(replica.phase(), ExilePhase::Pharmacovigilance);
        let mut copy = replica.clone();
        for voter in [id(2), id(3), id(4)] {
            let _ = copy.vote_advance(&policy, voter, 10).unwrap();
        }
        assert_eq!(copy.phase(), ExilePhase::Active);

        // Re-join an older generation/phase with a higher-phase replica, and test apply_quorum backoff halt.
        let mut stalled = RehabLattice::new_active_for(id(1));
        stalled.join(&replica);
        assert_eq!(stalled.phase(), ExilePhase::Pharmacovigilance);
        let mut active_votes = RehabLattice::new_active_for(id(1));
        active_votes.join(&copy);
        // Copy had subject_id=[0;32], so join_with_policy with matching subject_id=id(1) via vote_advance on node:
        for voter in [id(2), id(3), id(4)] {
            let _ = node.vote_advance(&policy, voter, 0).unwrap();
        }
        assert_eq!(node.phase(), ExilePhase::Pharmacovigilance);
        let mut node_clone = node.clone();
        for voter in [id(2), id(3), id(4)] {
            let _ = node_clone.vote_advance(&policy, voter, 10).unwrap();
        }
        node.apply_quorum(&policy, 5).unwrap();
        assert_eq!(node.phase(), ExilePhase::Pharmacovigilance);
        node.join_with_policy(&node_clone, &policy, 10).unwrap();
        assert_eq!(node.phase(), ExilePhase::Active);
    }
}
