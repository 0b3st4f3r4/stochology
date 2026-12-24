//! Causal-conservative epoch summary states and consumed linear capabilities.

use alloc::collections::BTreeSet;

use crate::{CrdtError, JoinSemilattice};

/// Domain-separation prefix for host-signed epoch transition certificates (`19` bytes).
pub const DOMAIN_EPOCH_CERT: &[u8] = b"STOCH_EPOCH_CERT_V2";

/// Quorum-signed certificate authorizing an epoch advance on [`LeontiefEpochState`].
///
/// `stoch-crdt` remains `#![no_std]` with zero cryptographic dependencies: the host layer
/// verifies `quorum_sig` over [`EpochTransitionCert::canonical_payload`] against the active
/// group key and validates `0..=UNIT` axis floors before passing `epoch_verified = true`
/// to [`LeontiefEpochState::join_if_authorized`].
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub struct EpochTransitionCert {
    /// Epoch being closed.
    pub from_epoch: u64,
    /// Target causal epoch (`to_epoch > from_epoch`).
    pub to_epoch: u64,
    /// Signed conservative floor along the epistemic axis (`0..=UNIT`).
    pub min_s_epi: i64,
    /// Signed conservative floor along the vital axis (`0..=UNIT`).
    pub min_s_vital: i64,
    /// Signed conservative floor along the governance axis (`0..=UNIT`).
    pub min_s_gov: i64,
    /// Hash digest of the active FROST / quorum verifying key package.
    pub group_vk_digest: [u8; 32],
    /// Custody transaction timestamp authorizing the epoch transition.
    pub tx_ts: u64,
    /// Ed25519 / FROST threshold signature bytes verified by the host layer.
    pub quorum_sig: [u8; 64],
}

impl EpochTransitionCert {
    /// Returns `true` iff all three signed axis floors lie in `[0, crate::UNIT]`.
    #[must_use]
    pub const fn floors_in_unit_range(&self) -> bool {
        self.min_s_epi >= 0
            && self.min_s_epi <= crate::UNIT
            && self.min_s_vital >= 0
            && self.min_s_vital <= crate::UNIT
            && self.min_s_gov >= 0
            && self.min_s_gov <= crate::UNIT
    }

    /// Serializes the canonical 99-byte signing preimage (`DOMAIN_EPOCH_CERT || fields`).
    #[must_use]
    pub fn canonical_payload(&self) -> [u8; 99] {
        let mut out = [0u8; 99];
        out[0..19].copy_from_slice(DOMAIN_EPOCH_CERT);
        out[19..27].copy_from_slice(&self.from_epoch.to_le_bytes());
        out[27..35].copy_from_slice(&self.to_epoch.to_le_bytes());
        out[35..43].copy_from_slice(&self.min_s_epi.to_le_bytes());
        out[43..51].copy_from_slice(&self.min_s_vital.to_le_bytes());
        out[51..59].copy_from_slice(&self.min_s_gov.to_le_bytes());
        out[59..91].copy_from_slice(&self.group_vk_digest);
        out[91..99].copy_from_slice(&self.tx_ts.to_le_bytes());
        out
    }
}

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

    /// Merges `other` into `self` while blocking unauthenticated epoch jumps.
    ///
    /// When `other.epoch > self.epoch`, `epoch_verified` must be `true` (established by host
    /// verification of an [`EpochTransitionCert`]); otherwise `self` is left untouched and
    /// `Err(CrdtError::QuorumViolation)` is returned, preventing Byzantine epoch-reset attacks.
    pub fn join_if_authorized(
        &mut self,
        other: &Self,
        epoch_verified: bool,
    ) -> Result<(), CrdtError> {
        if other.min_s_epi < 0
            || other.min_s_epi > crate::UNIT
            || other.min_s_vital < 0
            || other.min_s_vital > crate::UNIT
            || other.min_s_gov < 0
            || other.min_s_gov > crate::UNIT
        {
            return Err(CrdtError::InvalidDomain("epoch axis floor out of [0, UNIT]"));
        }
        if other.epoch > self.epoch && !epoch_verified {
            return Err(CrdtError::QuorumViolation(
                "unauthenticated epoch advance rejected",
            ));
        }
        self.join(other);
        Ok(())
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

    #[test]
    fn join_if_authorized_blocks_forged_epoch_reset_and_preserves_same_epoch() {
        let mut local = LeontiefEpochState::new(3, 400_000, 600_000, 800_000);
        let forged = LeontiefEpochState::new(u64::MAX, 1_000_000, 1_000_000, 1_000_000);
        assert_eq!(
            local.join_if_authorized(&forged, false),
            Err(CrdtError::QuorumViolation(
                "unauthenticated epoch advance rejected"
            ))
        );
        assert_eq!(local.epoch, 3);
        assert_eq!(local.min_s_epi, 400_000);

        let same_epoch = LeontiefEpochState::new(3, 300_000, 700_000, 750_000);
        assert_eq!(local.join_if_authorized(&same_epoch, false), Ok(()));
        assert_eq!(local.min_s_epi, 300_000);
        assert_eq!(local.min_s_gov, 750_000);

        let certified = LeontiefEpochState::new(4, 900_000, 900_000, 900_000);
        assert_eq!(local.join_if_authorized(&certified, true), Ok(()));
        assert_eq!(local.epoch, 4);
        assert_eq!(local.leontief_floor(), 900_000);

        let cert = EpochTransitionCert {
            from_epoch: 3,
            to_epoch: 4,
            min_s_epi: 900_000,
            min_s_vital: 850_000,
            min_s_gov: 800_000,
            group_vk_digest: [0xAB; 32],
            tx_ts: 1234,
            quorum_sig: [0xCD; 64],
        };
        assert!(cert.floors_in_unit_range());
        let payload = cert.canonical_payload();
        assert_eq!(payload.len(), 99);
        assert_eq!(&payload[0..19], DOMAIN_EPOCH_CERT);
        assert_eq!(&payload[19..27], &3_u64.to_le_bytes());
        assert_eq!(&payload[27..35], &4_u64.to_le_bytes());
        assert_eq!(&payload[35..43], &900_000_i64.to_le_bytes());
        assert_eq!(&payload[43..51], &850_000_i64.to_le_bytes());
        assert_eq!(&payload[51..59], &800_000_i64.to_le_bytes());
        assert_eq!(&payload[59..91], &[0xAB; 32]);
        assert_eq!(&payload[91..99], &1234_u64.to_le_bytes());

        let neg_floor = LeontiefEpochState::new(4, i64::MIN, 900_000, 900_000);
        assert_eq!(
            local.join_if_authorized(&neg_floor, false),
            Err(CrdtError::InvalidDomain("epoch axis floor out of [0, UNIT]"))
        );
        let over_floor = LeontiefEpochState::new(4, crate::UNIT + 1, 900_000, 900_000);
        assert_eq!(
            local.join_if_authorized(&over_floor, true),
            Err(CrdtError::InvalidDomain("epoch axis floor out of [0, UNIT]"))
        );
    }
}
