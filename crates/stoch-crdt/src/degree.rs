//! Objective, delay-free proofs of peer degree under-reporting.

use alloc::collections::{BTreeMap, BTreeSet};
use alloc::vec::Vec;

use crate::{CrdtError, ExilePhase};

/// Objective, delay-free proof that a peer under-reported its neighbor count or degree.
#[derive(Clone, PartialEq, Eq, Debug)]
pub struct DegreeLieProof {
    /// Accused unit identifier.
    pub accused: [u8; 32],
    /// Epoch in which the degree report occurred.
    pub epoch: u64,
    /// Degree claimed by the accused peer.
    pub claimed_deg: u32,
    /// Distinct neighbors independently corroborated as adjacent to `accused`.
    pub witnessed_neighbors: Vec<[u8; 32]>,
    /// Active peer witnesses signing this proof.
    pub witnesses: Vec<[u8; 32]>,
}

impl DegreeLieProof {
    /// Verifies that `witnesses` satisfies quorum `q_fraud`, excludes the accused, and that
    /// the count of distinct corroborated neighbors strictly exceeds `claimed_deg`.
    pub fn verify(&self, q_fraud: usize) -> Result<(), CrdtError> {
        if q_fraud == 0 {
            return Err(CrdtError::InvalidDomain("q_fraud must be positive"));
        }
        let distinct_witnesses: BTreeSet<[u8; 32]> = self
            .witnesses
            .iter()
            .copied()
            .filter(|w| *w != self.accused)
            .collect();
        if distinct_witnesses.len() < q_fraud {
            return Err(CrdtError::QuorumViolation(
                "insufficient distinct active witnesses for DegreeLieProof",
            ));
        }
        self.verify_neighbor_contradiction()
    }

    /// Verifies quorum `q_fraud` counting only distinct non-accused witnesses whose declared
    /// `witness_phases` entry explicitly carries [`ExilePhase::Active`].
    pub fn verify_active(
        &self,
        q_fraud: usize,
        witness_phases: &[([u8; 32], ExilePhase)],
    ) -> Result<(), CrdtError> {
        if q_fraud == 0 {
            return Err(CrdtError::InvalidDomain("q_fraud must be positive"));
        }
        let mut active_map: BTreeMap<[u8; 32], ExilePhase> = BTreeMap::new();
        for &(id, phase) in witness_phases {
            active_map
                .entry(id)
                .and_modify(|existing| *existing = (*existing).min(phase))
                .or_insert(phase);
        }
        let distinct_active: BTreeSet<[u8; 32]> = self
            .witnesses
            .iter()
            .copied()
            .filter(|w| {
                *w != self.accused
                    && matches!(active_map.get(w), Some(phase) if phase.has_witness_power())
            })
            .collect();
        if distinct_active.len() < q_fraud {
            return Err(CrdtError::QuorumViolation(
                "insufficient distinct active witnesses for DegreeLieProof",
            ));
        }
        self.verify_neighbor_contradiction()
    }

    fn verify_neighbor_contradiction(&self) -> Result<(), CrdtError> {
        let distinct_neighbors: BTreeSet<[u8; 32]> = self
            .witnessed_neighbors
            .iter()
            .copied()
            .filter(|n| *n != self.accused)
            .collect();
        if distinct_neighbors.len() <= usize::try_from(self.claimed_deg).unwrap_or(usize::MAX) {
            return Err(CrdtError::QuorumViolation(
                "corroborated neighbor count does not contradict claimed_deg",
            ));
        }
        Ok(())
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn id(byte: u8) -> [u8; 32] {
        [byte; 32]
    }

    #[test]
    fn degree_lie_proof_checks_quorum_and_active_witness_power() {
        let proof = DegreeLieProof {
            accused: id(9),
            epoch: 12,
            claimed_deg: 1,
            witnessed_neighbors: alloc::vec![id(1), id(2)],
            witnesses: alloc::vec![id(3), id(4)],
        };
        assert_eq!(proof.verify(2), Ok(()));
        assert!(matches!(proof.verify(3), Err(CrdtError::QuorumViolation(_))));
        assert!(matches!(
            proof.verify_active(2, &[(id(3), ExilePhase::Active), (id(4), ExilePhase::Canary)]),
            Err(CrdtError::QuorumViolation(_))
        ));
        assert_eq!(
            proof.verify_active(2, &[(id(3), ExilePhase::Active), (id(4), ExilePhase::Active)]),
            Ok(())
        );
        assert!(matches!(
            proof.verify_active(
                2,
                &[
                    (id(3), ExilePhase::Quarantined),
                    (id(3), ExilePhase::Active),
                    (id(4), ExilePhase::Active),
                ]
            ),
            Err(CrdtError::QuorumViolation(_))
        ));
        assert!(matches!(
            proof.verify_active(
                2,
                &[
                    (id(3), ExilePhase::Active),
                    (id(3), ExilePhase::Quarantined),
                    (id(4), ExilePhase::Active),
                ]
            ),
            Err(CrdtError::QuorumViolation(_))
        ));
    }
}
