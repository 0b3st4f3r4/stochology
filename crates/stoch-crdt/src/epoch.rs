//! Causal-conservative epoch summary states and consumed linear capabilities.

use alloc::collections::BTreeSet;

use crate::JoinSemilattice;

/// Grow-only set of consumed linear authorization identifiers (`G-Set`).
///
/// Once an identifier is inserted via [`SpentCapabilities::consume`], merging replicas
/// across partitioned logs never resurrects spent capability authority.
#[derive(Clone, PartialEq, Eq, Default, Debug)]
pub struct SpentCapabilities {
    spent: BTreeSet<[u8; 32]>,
}

impl SpentCapabilities {
    /// Constructs an empty capability-consumption set.
    #[must_use]
    pub const fn new() -> Self {
        Self {
            spent: BTreeSet::new(),
        }
    }

    /// Consumes a capability identifier strictly at most once.
    ///
    /// Returns `true` when freshly recorded and `false` on replay.
    pub fn consume(&mut self, capability_id: [u8; 32]) -> bool {
        self.spent.insert(capability_id)
    }

    /// Returns `true` if `capability_id` has already been consumed.
    #[must_use]
    pub fn is_spent(&self, capability_id: &[u8; 32]) -> bool {
        self.spent.contains(capability_id)
    }

    /// Number of consumed capability identifiers in the set.
    #[must_use]
    pub fn len(&self) -> usize {
        self.spent.len()
    }

    /// Returns `true` when no capabilities have been consumed.
    #[must_use]
    pub fn is_empty(&self) -> bool {
        self.spent.is_empty()
    }
}

impl JoinSemilattice for SpentCapabilities {
    fn join(&mut self, other: &Self) {
        self.spent.extend(other.spent.iter().copied());
    }
}

/// Causal-conservative replicated epoch summary state (`RFDE-CRDT`).
///
/// Merging selects the higher causal epoch, resolves same-epoch ties by component-wise
/// conservative minimum across `(S_epi, S_vital, S_gov)`, and unions spent capabilities.
/// This structure summarizes replicated state diagnostics without issuing live step commands.
#[derive(Clone, PartialEq, Eq, Debug)]
pub struct LeontiefEpochState {
    /// Monotonic causal epoch index.
    pub epoch: u64,
    /// Conservative floor observed along the epistemic axis.
    pub min_s_epi: i64,
    /// Conservative floor observed along the vital axis.
    pub min_s_vital: i64,
    /// Conservative floor observed along the governance axis.
    pub min_s_gov: i64,
    /// Monotonically growing set of spent linear capability identifiers.
    pub spent_capabilities: SpentCapabilities,
}

impl LeontiefEpochState {
    /// Creates an epoch state summary with an empty capability set.
    #[must_use]
    pub const fn new(epoch: u64, min_s_epi: i64, min_s_vital: i64, min_s_gov: i64) -> Self {
        Self {
            epoch,
            min_s_epi,
            min_s_vital,
            min_s_gov,
            spent_capabilities: SpentCapabilities::new(),
        }
    }

    /// Returns the non-compensatory three-axis bottle-neck floor (`min(epi, vital, gov)`).
    #[must_use]
    pub fn leontief_floor(&self) -> i64 {
        self.min_s_epi.min(self.min_s_vital).min(self.min_s_gov)
    }
}

impl JoinSemilattice for LeontiefEpochState {
    fn join(&mut self, other: &Self) {
        if other.epoch > self.epoch {
            self.epoch = other.epoch;
            self.min_s_epi = other.min_s_epi;
            self.min_s_vital = other.min_s_vital;
            self.min_s_gov = other.min_s_gov;
        } else if other.epoch == self.epoch {
            self.min_s_epi = self.min_s_epi.min(other.min_s_epi);
            self.min_s_vital = self.min_s_vital.min(other.min_s_vital);
            self.min_s_gov = self.min_s_gov.min(other.min_s_gov);
        }
        self.spent_capabilities.join(&other.spent_capabilities);
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn id(byte: u8) -> [u8; 32] {
        [byte; 32]
    }

    #[test]
    fn spent_capabilities_and_epoch_state_satisfy_aci() {
        let mut a = LeontiefEpochState::new(3, 700_000, 600_000, 800_000);
        assert!(a.spent_capabilities.consume(id(1)));
        assert!(!a.spent_capabilities.consume(id(1)));

        let mut b = LeontiefEpochState::new(3, 500_000, 900_000, 750_000);
        assert!(b.spent_capabilities.consume(id(2)));

        let mut ab = a.clone();
        ab.join(&b);
        let mut ba = b.clone();
        ba.join(&a);
        assert_eq!(ab, ba);
        assert_eq!(ab.min_s_epi, 500_000);
        assert_eq!(ab.min_s_vital, 600_000);
        assert_eq!(ab.min_s_gov, 750_000);
        assert!(ab.spent_capabilities.is_spent(&id(1)));
        assert!(ab.spent_capabilities.is_spent(&id(2)));
        assert_eq!(ab.leontief_floor(), 500_000);

        let before = ab.clone();
        ab.join(&before);
        assert_eq!(ab, before);

        let mut c = LeontiefEpochState::new(4, 950_000, 950_000, 950_000);
        c.spent_capabilities.consume(id(3));
        ab.join(&c);
        assert_eq!(ab.epoch, 4);
        assert_eq!(ab.leontief_floor(), 950_000);
        assert!(ab.spent_capabilities.is_spent(&id(1)));
        assert!(ab.spent_capabilities.is_spent(&id(2)));
        assert!(ab.spent_capabilities.is_spent(&id(3)));
    }
}
