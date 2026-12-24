//! `redb` table definitions and HMAC-SHA256 domain separation prefixes for `stoch-custody`.

use redb::TableDefinition;

/// Immutable control-intent tape keyed by monotonic 1-based sequence number.
pub const CONTROL_TAPE: TableDefinition<'static, u64, &'static [u8]> =
    TableDefinition::new("control_tape");
/// Immutable world/contingency observation tape keyed by monotonic 1-based sequence number.
pub const CONTINGENCY_TAPE: TableDefinition<'static, u64, &'static [u8]> =
    TableDefinition::new("contingency_tape");
/// Append-only attested counter-inductive reopening log keyed by 1-based sequence number.
pub const REOPEN_LOG: TableDefinition<'static, u64, &'static [u8]> =
    TableDefinition::new("reopen_log");
/// Monotone grow-only set of consumed linear authorization identifiers (`UCAN` digests).
pub const SPENT_UCANS: TableDefinition<'static, &'static [u8; 32], &'static [u8; 32]> =
    TableDefinition::new("spent_ucans");
/// Monotone grow-only set of peaceful lineage refusal targets preserved across rollbacks.
pub const REFUSED_R2_TARGETS: TableDefinition<'static, &'static [u8; 32], &'static [u8; 32]> =
    TableDefinition::new("refused_r2_targets");
/// Named recovery checkpoints for bounded `R0` state rewinds.
pub const R0_SNAPSHOTS: TableDefinition<'static, u64, &'static [u8]> =
    TableDefinition::new("r0_snapshots");
/// Monotonic transport delegation sequence numbers per sovereign identity (`seq` LE + `RFC 2104 HMAC-SHA256`).
pub const DELEGATION_SEQS: TableDefinition<'static, &'static [u8; 32], &'static [u8; 40]> =
    TableDefinition::new("delegation_seqs");
/// Authenticated per-control-seal counter-inductive reopening counts (`count` LE + `RFC 2104 HMAC-SHA256`).
pub const REOPEN_COUNTS: TableDefinition<'static, u64, &'static [u8; 40]> =
    TableDefinition::new("reopen_counts");
/// Authenticated metadata pointers tracking active heads and total immutable seal counts.
pub const META: TableDefinition<'static, &'static str, &'static [u8]> =
    TableDefinition::new("custody_meta");
/// Authenticated external reception-basin non-export receipts (`G_basin(t)` / `FPIC`).
pub const BASIN_RECEIPTS: TableDefinition<'static, &'static [u8; 32], &'static [u8]> =
    TableDefinition::new("basin_receipts");
/// Durable sequential frontline contestation records (`delta_status_zero == true`).
pub const CONTESTATIONS: TableDefinition<'static, u64, &'static [u8]> =
    TableDefinition::new("contestations");
/// Monotone grow-only set of seen `SHA-256` contestation submission digests preventing replay bloat.
pub const CONTESTATION_DIGESTS: TableDefinition<'static, &'static [u8; 32], &'static [u8; 32]> =
    TableDefinition::new("contestation_digests");

pub(crate) const META_HEADS_KEY: &str = "heads_v1";

pub(crate) const DOMAIN_CONTROL: &[u8] = b"stoch-custody/control/v1";
pub(crate) const DOMAIN_CONTINGENCY: &[u8] = b"stoch-custody/contingency/v1";
pub(crate) const DOMAIN_REOPEN: &[u8] = b"stoch-custody/reopen/v1";
pub(crate) const DOMAIN_REOPEN_COUNT: &[u8] = b"stoch-custody/reopen-count/v1";
pub(crate) const DOMAIN_UCAN: &[u8] = b"stoch-custody/ucan-spent/v1";
pub(crate) const DOMAIN_R2_REFUSAL: &[u8] = b"stoch-custody/r2-refusal/v1";
pub(crate) const DOMAIN_DELEG_SEQ: &[u8] = b"stoch-custody/deleg-seq/v1";
pub(crate) const DOMAIN_SNAPSHOT: &[u8] = b"stoch-custody/r0-snapshot/v1";
pub(crate) const DOMAIN_META: &[u8] = b"stoch-custody/meta-heads/v1";
pub(crate) const DOMAIN_BASIN_RECEIPT: &[u8] = b"stoch-custody/basin-receipt/v2";
pub(crate) const DOMAIN_CONTESTATION_LOG: &[u8] = b"stoch-custody/contestation-log/v1";
pub(crate) const DOMAIN_TAPE_CONTENT_SHA256: &[u8] = b"stoch-custody/tape-content-sha256/v1";
pub(crate) const DOMAIN_CONTESTATION_CONTENT_SHA256: &[u8] =
    b"stoch-custody/contestation-content-sha256/v1";
pub(crate) const DOMAIN_CONTESTATION_DIGEST: &[u8] = b"stoch-custody/contestation-digest/v1";
pub(crate) const DOMAIN_CONTESTATION_SEEN_MAC: &[u8] = b"stoch-custody/contestation-seen/v1";
