//! Custody validation, integrity, bitemporal ordering, and storage errors.

/// Custody validation, integrity, bitemporal ordering, or backend storage error.
#[derive(Clone, PartialEq, Eq, Debug)]
pub enum CustodyError {
    /// Rejects `valid_ts > tx_ts` where claimed world time exceeds archival availability time.
    InvalidBitemporalOrder {
        /// Event validity timestamp.
        valid_ts: u64,
        /// Archive transaction availability timestamp.
        tx_ts: u64,
    },
    /// Detects byte tampering, bit-rot, malformed framing, or broken hash chaining on read/verify.
    IntegrityCorruption(&'static str),
    /// Requested sequence number or snapshot identifier does not exist.
    MissingRecord(&'static str),
    /// Attempted to overwrite an existing immutable `R0` snapshot identifier.
    DuplicateSnapshot(u64),
    /// Linear capability identifier was already spent and cannot be replayed.
    ReplayRejected([u8; 32]),
    /// Counter-inductive reopening requires strictly positive custodian escrow.
    ZeroEscrow,
    /// Counter-inductive reopening requires a non-empty, non-whitespace rationale.
    EmptyRationale,
    /// Reopening timestamps must not precede the prior control seal being reopened.
    ReopenPrecedesPriorSeal {
        /// Requested reopening validity timestamp.
        valid_ts: u64,
        /// Requested reopening transaction timestamp.
        tx_ts: u64,
        /// Cited prior control seal validity timestamp.
        prior_valid_ts: u64,
        /// Cited prior control seal transaction timestamp.
        prior_tx_ts: u64,
    },
    /// Reopening escrow deposit fell below the anti-churn minimum for repeated reopens of the same seal.
    InsufficientReopenEscrow {
        /// Minimum required escrow deposit.
        required: u64,
        /// Provided escrow deposit.
        provided: u64,
    },
    /// Sequence counter or payload length exceeded representable limits.
    Overflow,
    /// Underlying `redb` database or transaction failure.
    Storage(String),
}

impl core::fmt::Display for CustodyError {
    fn fmt(&self, f: &mut core::fmt::Formatter<'_>) -> core::fmt::Result {
        match self {
            Self::InvalidBitemporalOrder { valid_ts, tx_ts } => {
                write!(f, "invalid bitemporal order: valid_ts ({valid_ts}) > tx_ts ({tx_ts})")
            }
            Self::IntegrityCorruption(msg) => write!(f, "custody integrity corruption: {msg}"),
            Self::MissingRecord(msg) => write!(f, "missing custody record: {msg}"),
            Self::DuplicateSnapshot(id) => write!(f, "duplicate r0 snapshot_id: {id}"),
            Self::ReplayRejected(_) => write!(f, "spent linear authorization rejected on replay"),
            Self::ZeroEscrow => write!(f, "counter-inductive reopening requires escrow > 0"),
            Self::EmptyRationale => {
                write!(f, "counter-inductive reopening requires a non-empty rationale")
            }
            Self::ReopenPrecedesPriorSeal {
                valid_ts,
                tx_ts,
                prior_valid_ts,
                prior_tx_ts,
            } => write!(
                f,
                "reopening timestamps ({valid_ts}, {tx_ts}) must not precede prior control seal ({prior_valid_ts}, {prior_tx_ts})"
            ),
            Self::InsufficientReopenEscrow { required, provided } => write!(
                f,
                "insufficient reopen escrow deposit: required >= {required}, got {provided}"
            ),
            Self::Overflow => write!(f, "custody counter or payload length overflow"),
            Self::Storage(msg) => write!(f, "custody storage error: {msg}"),
        }
    }
}

impl std::error::Error for CustodyError {}

pub(crate) fn map_storage<E: core::fmt::Display>(err: E) -> CustodyError {
    CustodyError::Storage(err.to_string())
}
