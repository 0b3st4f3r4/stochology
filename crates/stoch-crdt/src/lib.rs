//! Causal-conservative join-semilattices, revocable rehabilitation,
//! coordinator-free 1-hop Byzantine proofs, and delay-tolerant bundle queues
//! (`#![no_std] + alloc`, zero external dependencies, zero floats).
//!
//! ```
//! use stoch_crdt::{ExilePhase, JoinSemilattice, LeontiefEpochState, SpentCapabilities};
//!
//! let mut a = LeontiefEpochState::new(1, 700_000, 600_000, 900_000);
//! let mut b = LeontiefEpochState::new(1, 500_000, 800_000, 750_000);
//! a.join(&b);
//! b.join(&LeontiefEpochState::new(1, 700_000, 600_000, 900_000));
//! assert_eq!(a, b);
//! assert_eq!(a.min_s_epi, 500_000);
//! assert_eq!(a.min_s_vital, 600_000);
//! assert!(!ExilePhase::Pharmacovigilance.has_witness_power());
//!
//! let mut caps = SpentCapabilities::new();
//! assert!(caps.consume([1; 32]));
//! assert!(!caps.consume([1; 32]));
//! ```

#![no_std]
#![deny(unsafe_code)]
#![deny(missing_docs)]
#![deny(clippy::float_arithmetic)]
#![forbid(clippy::cast_possible_truncation)]

extern crate alloc;

mod degree;
mod dtn;
mod epoch;
mod rehab;
mod witness;

pub use degree::DegreeLieProof;
pub use dtn::{BundlePriority, PriorityBundle, StoreCarryBundle, StoreCarryQueue};
pub use epoch::{EpochTransitionCert, LeontiefEpochState, SpentCapabilities, DOMAIN_EPOCH_CERT};
pub use rehab::{ExilePhase, RehabLattice, RehabPolicy};
pub use witness::{
    cross_witness_median, cross_witness_reconcile, cross_witness_reconcile_audited,
    cross_witness_reconcile_quorum, cross_witness_reconcile_quorum_audited,
    EquivocationCertificate, SignedWitness, WitnessAuditReport, WitnessDiscard,
    WitnessDiscardReason, WitnessOutcome, WITNESS_PAYLOAD_LEN,
};

/// Fixed-point unit corresponding to `1.0` in millionths.
pub const UNIT: i64 = 1_000_000;

/// Domain, capacity, or quorum validation failure in `stoch-crdt`.
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum CrdtError {
    /// Parameter violates declared mathematical or algebraic bounds.
    InvalidDomain(&'static str),
    /// Delay-tolerant custody buffer reached capacity or shed non-urgent load.
    CapacityFull,
    /// Byzantine quorum, self-report exclusion, or equivocation check failed.
    QuorumViolation(&'static str),
}

impl core::fmt::Display for CrdtError {
    fn fmt(&self, f: &mut core::fmt::Formatter<'_>) -> core::fmt::Result {
        match self {
            CrdtError::InvalidDomain(msg) | CrdtError::QuorumViolation(msg) => f.write_str(msg),
            CrdtError::CapacityFull => f.write_str("store-carry custody capacity full"),
        }
    }
}

impl core::error::Error for CrdtError {}

/// Associative, commutative, and idempotent join-semilattice operation.
pub trait JoinSemilattice {
    /// Merges `other` into `self` preserving associativity, commutativity, and idempotence.
    fn join(&mut self, other: &Self);
}

#[cfg(test)]
mod tests {
    use alloc::format;

    use super::*;

    #[test]
    fn crdt_error_implements_display_and_core_error() {
        fn render<E: core::error::Error>(err: &E) -> alloc::string::String {
            format!("{err}")
        }
        assert!(!render(&CrdtError::CapacityFull).is_empty());
        assert!(!render(&CrdtError::InvalidDomain("domain")).is_empty());
        assert!(!render(&CrdtError::QuorumViolation("quorum")).is_empty());
    }
}
