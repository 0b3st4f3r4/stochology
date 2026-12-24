//! Host-side bitemporal two-tape local custody storage engine backed by `redb` (2PC + immediate
//! durability) and keyed RFC 2104 `HMAC-SHA256` per-read integrity verification, exposing keyless
//! `SHA-256` content commitments (`TapeRecord::content_sha256`, `ContestationLogRecord::content_sha256`)
//! for external multi-custody quorum anchoring, TSA anchoring, and worker-retained countersigned receipts
//! enforced in `stoch-host::vault::TemporalVaultAnchor` (`Ch. 40 §5`).
//!
//! Preserves strict linear `SPENT_UCANS` anti-replay records and `REFUSED_R2_TARGETS` across
//! `rollback_r0`, keeps `CONTROL_TAPE`, `CONTINGENCY_TAPE`, and `REOPEN_LOG` immutable, and
//! guards counter-inductive frame reopenings behind positive custodian escrow.

#![deny(unsafe_code)]
#![deny(missing_docs)]
#![deny(clippy::float_arithmetic)]
#![forbid(clippy::cast_possible_truncation)]

mod codec;
mod error;
mod hmac_sha256;
mod tables;

use std::collections::{BTreeMap, BTreeSet};
use std::path::Path;

use redb::{Database, Durability, ReadableTable, ReadableTableMetadata};
use zeroize::Zeroizing;

pub use crate::codec::{
    canonical_basin_signing_payload, contestation_submission_digest, BasinAttestationInput,
    BasinAttestationRecord, ContestationLogInput, ContestationLogRecord, CounterInductiveReopen,
    CustodyHeads, TapeRecord,
};
pub use crate::error::CustodyError;
pub use crate::tables::{
    BASIN_RECEIPTS, CONTESTATIONS, CONTESTATION_DIGESTS, CONTINGENCY_TAPE, CONTROL_TAPE,
    DELEGATION_SEQS, META, R0_SNAPSHOTS, REFUSED_R2_TARGETS, REOPEN_COUNTS, REOPEN_LOG,
    SPENT_UCANS,
};

use crate::codec::{
    build_basin_receipt, build_contestation_record, build_reopen_record, build_tape_record,
    compute_key_tag, decode_basin_receipt, decode_contestation_record, decode_heads,
    decode_reopen_count, decode_reopen_record, decode_snapshot, decode_tape_record,
    encode_basin_receipt, encode_contestation_record, encode_deleg_seq, encode_heads,
    encode_reopen_count, encode_reopen_record, encode_snapshot, encode_tape_record,
    ensure_bitemporal, verify_deleg_seq, verify_prev_link, verify_tag, SnapshotRecord,
};
use crate::error::map_storage;
use crate::hmac_sha256::{ct_eq, HmacKey};
use crate::tables::{
    DOMAIN_CONTESTATION_SEEN_MAC, DOMAIN_CONTINGENCY, DOMAIN_CONTROL, DOMAIN_R2_REFUSAL,
    DOMAIN_UCAN, META_HEADS_KEY,
};

#[cfg(test)]
const DEFAULT_LOCAL_MAC_KEY: [u8; 32] = *b"stoch-custody:default-mac-key-v1";

/// Computes the canonical 32-byte `SHA-256` digest of `canonical_u_bytes`
/// binding signed control-tape payloads to `BASIN_RECEIPTS` lookup (`G_basin(t)`).
pub fn canonical_envelope_digest(canonical_u_bytes: &[u8]) -> Result<[u8; 32], CustodyError> {
    crate::hmac_sha256::sha256_digest(canonical_u_bytes)
}

/// Host custody ledger wrapping `redb` (2PC + `Durability::Immediate`) and keyed `HMAC-SHA256`.
pub struct CustodyLedger {
    db: Database,
    mac_key: HmacKey,
}

fn begin_durable_write_on(db: &Database) -> Result<redb::WriteTransaction, CustodyError> {
    let mut tx = db.begin_write().map_err(map_storage)?;
    tx.set_durability(Durability::Immediate);
    tx.set_two_phase_commit(true);
    Ok(tx)
}

/// Single pre-validated control-tape commit bundled inside [`CustodyLedger::commit_control_steps`].
#[derive(Clone, Copy, Debug)]
pub struct ControlStepCommit<'a> {
    /// Sovereign delegator key whose sequence in [`DELEGATION_SEQS`] must strictly advance.
    pub sovereign_id: &'a [u8; 32],
    /// New strictly increasing delegation sequence for `sovereign_id`.
    pub next_delegation_seq: u64,
    /// Linear `UCAN` identifier marked spent in [`SPENT_UCANS`].
    pub ucan_cid: &'a [u8; 32],
    /// Bitemporal valid timestamp (`valid_ts <= tx_ts`).
    pub valid_ts: u64,
    /// Bitemporal transaction timestamp (`valid_ts <= tx_ts`).
    pub tx_ts: u64,
    /// Canonical control-tape payload bytes appended to [`CONTROL_TAPE`].
    pub payload: &'a [u8],
}

impl CustodyLedger {
    /// Test-only helper opening a custody database under a fixed local fixture key.
    /// Non-test callers must supply an externally managed key via [`Self::open_with_key`].
    #[cfg(test)]
    pub fn open(path: impl AsRef<Path>) -> Result<Self, CustodyError> {
        Self::open_with_key(path, DEFAULT_LOCAL_MAC_KEY)
    }

    /// Opens or initializes a custody database at `path` authenticated with `mac_key`
    /// (`RFC 2104` `HMAC-SHA256`), verifying existing metadata integrity under that key.
    pub fn open_with_key(path: impl AsRef<Path>, mac_key: [u8; 32]) -> Result<Self, CustodyError> {
        let raw_key = Zeroizing::new(mac_key);
        let mac_key = HmacKey::new(&*raw_key)?;
        let db = Database::create(path.as_ref()).map_err(map_storage)?;
        {
            let tx = begin_durable_write_on(&db)?;
            {
                let control_tbl = tx.open_table(CONTROL_TAPE).map_err(map_storage)?;
                let contingency_tbl = tx.open_table(CONTINGENCY_TAPE).map_err(map_storage)?;
                let reopen_log_tbl = tx.open_table(REOPEN_LOG).map_err(map_storage)?;
                let reopen_counts_tbl = tx.open_table(REOPEN_COUNTS).map_err(map_storage)?;
                let spent_ucans_tbl = tx.open_table(SPENT_UCANS).map_err(map_storage)?;
                let refused_r2_tbl = tx.open_table(REFUSED_R2_TARGETS).map_err(map_storage)?;
                let r0_snaps_tbl = tx.open_table(R0_SNAPSHOTS).map_err(map_storage)?;
                let deleg_seqs_tbl = tx.open_table(DELEGATION_SEQS).map_err(map_storage)?;
                let basin_receipts_tbl = tx.open_table(BASIN_RECEIPTS).map_err(map_storage)?;
                let contestations_tbl = tx.open_table(CONTESTATIONS).map_err(map_storage)?;
                let contestation_digests_tbl =
                    tx.open_table(CONTESTATION_DIGESTS).map_err(map_storage)?;
                let mut meta = tx.open_table(META).map_err(map_storage)?;
                let existing = meta
                    .get(META_HEADS_KEY)
                    .map_err(map_storage)?
                    .map(|g| decode_heads(&mac_key, g.value()));
                match existing {
                    Some(res) => {
                        let _ = res?;
                    }
                    None => {
                        let all_empty = meta.is_empty().map_err(map_storage)?
                            && control_tbl.is_empty().map_err(map_storage)?
                            && contingency_tbl.is_empty().map_err(map_storage)?
                            && reopen_log_tbl.is_empty().map_err(map_storage)?
                            && reopen_counts_tbl.is_empty().map_err(map_storage)?
                            && spent_ucans_tbl.is_empty().map_err(map_storage)?
                            && refused_r2_tbl.is_empty().map_err(map_storage)?
                            && r0_snaps_tbl.is_empty().map_err(map_storage)?
                            && deleg_seqs_tbl.is_empty().map_err(map_storage)?
                            && basin_receipts_tbl.is_empty().map_err(map_storage)?
                            && contestations_tbl.is_empty().map_err(map_storage)?
                            && contestation_digests_tbl.is_empty().map_err(map_storage)?;
                        if !all_empty {
                            return Err(CustodyError::IntegrityCorruption(
                                "custody heads metadata missing on non-empty database",
                            ));
                        }
                        let init = CustodyHeads {
                            control_active_seq: 0,
                            control_total_sealed: 0,
                            contingency_active_seq: 0,
                            contingency_total_sealed: 0,
                            reopen_total: 0,
                        };
                        let bytes = encode_heads(&mac_key, &init)?;
                        meta.insert(META_HEADS_KEY, bytes.as_slice())
                            .map_err(map_storage)?;
                    }
                }
            }
            tx.commit().map_err(map_storage)?;
        }
        Ok(Self { db, mac_key })
    }

    fn begin_durable_write(&self) -> Result<redb::WriteTransaction, CustodyError> {
        begin_durable_write_on(&self.db)
    }

    /// Reads and `HMAC`-verifies the current operational heads and seal totals.
    pub fn heads(&self) -> Result<CustodyHeads, CustodyError> {
        let tx = self.db.begin_read().map_err(map_storage)?;
        let meta = tx.open_table(META).map_err(map_storage)?;
        let guard = meta
            .get(META_HEADS_KEY)
            .map_err(map_storage)?
            .ok_or(CustodyError::MissingRecord("custody heads metadata absent"))?;
        decode_heads(&self.mac_key, guard.value())
    }

    /// Appends a bitemporal record (`valid_ts <= tx_ts`) to [`CONTROL_TAPE`] with 2PC durability.
    pub fn append_control(
        &self,
        valid_ts: u64,
        tx_ts: u64,
        payload: &[u8],
    ) -> Result<TapeRecord, CustodyError> {
        self.append_tape(true, valid_ts, tx_ts, payload)
    }

    /// Appends a bitemporal record (`valid_ts <= tx_ts`) to [`CONTINGENCY_TAPE`] with 2PC durability.
    pub fn append_contingency(
        &self,
        valid_ts: u64,
        tx_ts: u64,
        payload: &[u8],
    ) -> Result<TapeRecord, CustodyError> {
        self.append_tape(false, valid_ts, tx_ts, payload)
    }

    fn append_tape(
        &self,
        is_control: bool,
        valid_ts: u64,
        tx_ts: u64,
        payload: &[u8],
    ) -> Result<TapeRecord, CustodyError> {
        ensure_bitemporal(valid_ts, tx_ts)?;
        let domain = if is_control {
            DOMAIN_CONTROL
        } else {
            DOMAIN_CONTINGENCY
        };
        let tx = self.begin_durable_write()?;
        let record = {
            let mut meta = tx.open_table(META).map_err(map_storage)?;
            let mut heads = {
                let raw = meta
                    .get(META_HEADS_KEY)
                    .map_err(map_storage)?
                    .ok_or(CustodyError::MissingRecord("custody heads missing"))?;
                decode_heads(&self.mac_key, raw.value())?
            };

            let mut tape = tx
                .open_table(if is_control {
                    CONTROL_TAPE
                } else {
                    CONTINGENCY_TAPE
                })
                .map_err(map_storage)?;

            let prev_seq = if is_control {
                heads.control_active_seq
            } else {
                heads.contingency_active_seq
            };
            let prev_hash = if prev_seq == 0 {
                [0_u8; 32]
            } else {
                let raw_prev = tape
                    .get(prev_seq)
                    .map_err(map_storage)?
                    .ok_or(CustodyError::IntegrityCorruption(
                        "active head sequence missing from tape",
                    ))?;
                decode_tape_record(&self.mac_key, domain, prev_seq, raw_prev.value())?.seal_hash
            };

            let total_ref = if is_control {
                &mut heads.control_total_sealed
            } else {
                &mut heads.contingency_total_sealed
            };
            let new_seq = total_ref.checked_add(1).ok_or(CustodyError::Overflow)?;
            *total_ref = new_seq;
            if is_control {
                heads.control_active_seq = new_seq;
            } else {
                heads.contingency_active_seq = new_seq;
            }

            let record = build_tape_record(
                &self.mac_key,
                domain,
                new_seq,
                valid_ts,
                tx_ts,
                prev_seq,
                prev_hash,
                payload,
            )?;
            let encoded = encode_tape_record(&record)?;
            tape.insert(new_seq, encoded.as_slice())
                .map_err(map_storage)?;

            let heads_bytes = encode_heads(&self.mac_key, &heads)?;
            meta.insert(META_HEADS_KEY, heads_bytes.as_slice())
                .map_err(map_storage)?;
            record
        };
        tx.commit().map_err(map_storage)?;
        Ok(record)
    }

    /// Reads and `HMAC`-verifies control record `seq` (rejects tampering via `IntegrityCorruption`).
    pub fn read_control(&self, seq: u64) -> Result<TapeRecord, CustodyError> {
        self.read_tape(true, seq)
    }

    /// Reads and `HMAC`-verifies contingency record `seq` (rejects tampering via `IntegrityCorruption`).
    pub fn read_contingency(&self, seq: u64) -> Result<TapeRecord, CustodyError> {
        self.read_tape(false, seq)
    }

    fn read_tape(&self, is_control: bool, seq: u64) -> Result<TapeRecord, CustodyError> {
        let domain = if is_control {
            DOMAIN_CONTROL
        } else {
            DOMAIN_CONTINGENCY
        };
        let tx = self.db.begin_read().map_err(map_storage)?;
        let tape = tx
            .open_table(if is_control {
                CONTROL_TAPE
            } else {
                CONTINGENCY_TAPE
            })
            .map_err(map_storage)?;
        let guard = tape
            .get(seq)
            .map_err(map_storage)?
            .ok_or(CustodyError::MissingRecord("tape sequence absent"))?;
        decode_tape_record(&self.mac_key, domain, seq, guard.value())
    }

    /// Atomically consumes a linear `UCAN` identifier if unseen, returning `ReplayRejected` if spent.
    pub fn consume_ucan(&self, ucan_id: &[u8; 32]) -> Result<(), CustodyError> {
        let tx = self.begin_durable_write()?;
        {
            let mut table = tx.open_table(SPENT_UCANS).map_err(map_storage)?;
            let existing = table.get(ucan_id).map_err(map_storage)?.map(|g| *g.value());
            if let Some(tag) = existing {
                verify_tag(&self.mac_key, DOMAIN_UCAN, ucan_id, &tag)?;
                return Err(CustodyError::ReplayRejected(*ucan_id));
            }
            let tag = compute_key_tag(&self.mac_key, DOMAIN_UCAN, ucan_id)?;
            table.insert(ucan_id, &tag).map_err(map_storage)?;
        }
        tx.commit().map_err(map_storage)?;
        Ok(())
    }

    /// Checks and `HMAC`-verifies whether `ucan_id` is marked spent.
    pub fn is_ucan_spent(&self, ucan_id: &[u8; 32]) -> Result<bool, CustodyError> {
        let tx = self.db.begin_read().map_err(map_storage)?;
        let table = tx.open_table(SPENT_UCANS).map_err(map_storage)?;
        match table.get(ucan_id).map_err(map_storage)? {
            Some(tag) => {
                verify_tag(&self.mac_key, DOMAIN_UCAN, ucan_id, tag.value())?;
                Ok(true)
            }
            None => Ok(false),
        }
    }

    /// Returns all `HMAC`-verified spent `UCAN` identifiers currently persisted in [`SPENT_UCANS`].
    pub fn list_spent_ucans(&self) -> Result<Vec<[u8; 32]>, CustodyError> {
        let tx = self.db.begin_read().map_err(map_storage)?;
        let table = tx.open_table(SPENT_UCANS).map_err(map_storage)?;
        let mut out = Vec::new();
        for entry in table.iter().map_err(map_storage)? {
            let (k, v) = entry.map_err(map_storage)?;
            verify_tag(&self.mac_key, DOMAIN_UCAN, k.value(), v.value())?;
            out.push(*k.value());
        }
        Ok(out)
    }

    /// Records a persistent peaceful lineage refusal target (`REFUSED_R2_TARGETS`).
    pub fn refuse_r2_target(&self, target_id: &[u8; 32]) -> Result<(), CustodyError> {
        let tx = self.begin_durable_write()?;
        {
            let mut table = tx.open_table(REFUSED_R2_TARGETS).map_err(map_storage)?;
            let existing = table
                .get(target_id)
                .map_err(map_storage)?
                .map(|g| *g.value());
            if let Some(tag) = existing {
                verify_tag(&self.mac_key, DOMAIN_R2_REFUSAL, target_id, &tag)?;
                return Ok(());
            }
            let tag = compute_key_tag(&self.mac_key, DOMAIN_R2_REFUSAL, target_id)?;
            table.insert(target_id, &tag).map_err(map_storage)?;
        }
        tx.commit().map_err(map_storage)?;
        Ok(())
    }

    /// Checks and `HMAC`-verifies whether `target_id` is recorded in `REFUSED_R2_TARGETS`.
    pub fn is_r2_refused(&self, target_id: &[u8; 32]) -> Result<bool, CustodyError> {
        let tx = self.db.begin_read().map_err(map_storage)?;
        let table = tx.open_table(REFUSED_R2_TARGETS).map_err(map_storage)?;
        match table.get(target_id).map_err(map_storage)? {
            Some(tag) => {
                verify_tag(&self.mac_key, DOMAIN_R2_REFUSAL, target_id, tag.value())?;
                Ok(true)
            }
            None => Ok(false),
        }
    }

    /// Hot-revokes a prior peaceful lineage refusal (`r2-unrefuse`), leaving `SPENT_UCANS`
    /// and all sealed tape records intact.
    ///
    /// Returns `Ok(true)` if an existing verified refusal entry was removed, `Ok(false)` if absent.
    pub fn unrefuse_r2_target(&self, target_id: &[u8; 32]) -> Result<bool, CustodyError> {
        let tx = self.begin_durable_write()?;
        let removed = {
            let mut table = tx.open_table(REFUSED_R2_TARGETS).map_err(map_storage)?;
            let existing = table
                .get(target_id)
                .map_err(map_storage)?
                .map(|g| *g.value());
            if let Some(tag) = existing {
                verify_tag(&self.mac_key, DOMAIN_R2_REFUSAL, target_id, &tag)?;
                let _ = table.remove(target_id).map_err(map_storage)?;
                true
            } else {
                false
            }
        };
        tx.commit().map_err(map_storage)?;
        Ok(removed)
    }

    /// Reads and `HMAC`-verifies the persisted monotonic delegation sequence for `sovereign_id`
    /// (`0` if no transport delegation has yet been persisted).
    pub fn delegation_seq(&self, sovereign_id: &[u8; 32]) -> Result<u64, CustodyError> {
        let tx = self.db.begin_read().map_err(map_storage)?;
        let table = tx.open_table(DELEGATION_SEQS).map_err(map_storage)?;
        match table.get(sovereign_id).map_err(map_storage)? {
            Some(raw) => verify_deleg_seq(&self.mac_key, sovereign_id, raw.value()),
            None => Ok(0),
        }
    }

    /// Persists strictly monotonic `next_seq > current` for `sovereign_id` under 2PC durability.
    ///
    /// Rejects non-increasing or replayed sequences with `CustodyError::ReplayRejected`.
    pub fn advance_delegation_seq(
        &self,
        sovereign_id: &[u8; 32],
        next_seq: u64,
    ) -> Result<(), CustodyError> {
        let tx = self.begin_durable_write()?;
        {
            let mut table = tx.open_table(DELEGATION_SEQS).map_err(map_storage)?;
            let existing = table
                .get(sovereign_id)
                .map_err(map_storage)?
                .map(|g| *g.value());
            let current = match existing {
                Some(raw) => verify_deleg_seq(&self.mac_key, sovereign_id, &raw)?,
                None => 0,
            };
            if next_seq <= current {
                return Err(CustodyError::ReplayRejected(*sovereign_id));
            }
            let encoded = encode_deleg_seq(&self.mac_key, sovereign_id, next_seq)?;
            table.insert(sovereign_id, &encoded).map_err(map_storage)?;
        }
        tx.commit().map_err(map_storage)?;
        Ok(())
    }

    /// Persists an authenticated `R0` recovery checkpoint capturing active control/contingency heads.
    pub fn create_r0_snapshot(&self, snapshot_id: u64) -> Result<CustodyHeads, CustodyError> {
        let tx = self.begin_durable_write()?;
        let heads = {
            let meta = tx.open_table(META).map_err(map_storage)?;
            let heads = {
                let raw = meta
                    .get(META_HEADS_KEY)
                    .map_err(map_storage)?
                    .ok_or(CustodyError::MissingRecord("custody heads missing"))?;
                decode_heads(&self.mac_key, raw.value())?
            };
            let control_tape = tx.open_table(CONTROL_TAPE).map_err(map_storage)?;
            let contingency_tape = tx.open_table(CONTINGENCY_TAPE).map_err(map_storage)?;

            let control_hash = if heads.control_active_seq == 0 {
                [0_u8; 32]
            } else {
                let raw = control_tape
                    .get(heads.control_active_seq)
                    .map_err(map_storage)?
                    .ok_or(CustodyError::IntegrityCorruption("active control seal absent"))?;
                decode_tape_record(&self.mac_key, DOMAIN_CONTROL, heads.control_active_seq, raw.value())?
                    .seal_hash
            };
            let contingency_hash = if heads.contingency_active_seq == 0 {
                [0_u8; 32]
            } else {
                let raw = contingency_tape
                    .get(heads.contingency_active_seq)
                    .map_err(map_storage)?
                    .ok_or(CustodyError::IntegrityCorruption("active contingency seal absent"))?;
                decode_tape_record(
                    &self.mac_key,
                    DOMAIN_CONTINGENCY,
                    heads.contingency_active_seq,
                    raw.value(),
                )?
                .seal_hash
            };

            let snap = SnapshotRecord {
                snapshot_id,
                control_head_seq: heads.control_active_seq,
                control_head_hash: control_hash,
                contingency_head_seq: heads.contingency_active_seq,
                contingency_head_hash: contingency_hash,
            };
            let mut snapshots = tx.open_table(R0_SNAPSHOTS).map_err(map_storage)?;
            if snapshots
                .get(snapshot_id)
                .map_err(map_storage)?
                .is_some()
            {
                return Err(CustodyError::DuplicateSnapshot(snapshot_id));
            }
            let encoded = encode_snapshot(&self.mac_key, &snap)?;
            snapshots
                .insert(snapshot_id, encoded.as_slice())
                .map_err(map_storage)?;
            heads
        };
        tx.commit().map_err(map_storage)?;
        Ok(heads)
    }

    /// Atomically validates and commits `DELEGATION_SEQS`, `SPENT_UCANS`, and a new
    /// [`CONTROL_TAPE`] entry inside a single 2PC durable write transaction.
    pub fn commit_control_step(
        &self,
        sovereign_id: &[u8; 32],
        next_delegation_seq: u64,
        ucan_cid: &[u8; 32],
        valid_ts: u64,
        tx_ts: u64,
        payload: &[u8],
    ) -> Result<TapeRecord, CustodyError> {
        let mut records = self.commit_control_steps(&[ControlStepCommit {
            sovereign_id,
            next_delegation_seq,
            ucan_cid,
            valid_ts,
            tx_ts,
            payload,
        }])?;
        records
            .pop()
            .ok_or(CustodyError::IntegrityCorruption("single commit returned empty batch"))
    }

    /// Atomically validates and commits a batch of control-tape steps (`DELEGATION_SEQS`,
    /// `SPENT_UCANS`, [`CONTROL_TAPE`], and [`META`]) inside one 2PC durable write transaction.
    ///
    /// If any step fails validation (including intra-batch duplicate `ucan_cid` or non-monotonic
    /// `next_delegation_seq` for the same `sovereign_id`), the entire transaction aborts with zero
    /// persisted mutation.
    pub fn commit_control_steps(
        &self,
        steps: &[ControlStepCommit<'_>],
    ) -> Result<Vec<TapeRecord>, CustodyError> {
        if steps.is_empty() {
            return Ok(Vec::new());
        }
        for step in steps {
            ensure_bitemporal(step.valid_ts, step.tx_ts)?;
        }
        let tx = self.begin_durable_write()?;
        let records = {
            let mut deleg_tbl = tx.open_table(DELEGATION_SEQS).map_err(map_storage)?;
            let mut ucan_tbl = tx.open_table(SPENT_UCANS).map_err(map_storage)?;
            let mut meta = tx.open_table(META).map_err(map_storage)?;
            let mut heads = {
                let raw = meta
                    .get(META_HEADS_KEY)
                    .map_err(map_storage)?
                    .ok_or(CustodyError::MissingRecord("custody heads missing"))?;
                decode_heads(&self.mac_key, raw.value())?
            };
            let mut control_tape = tx.open_table(CONTROL_TAPE).map_err(map_storage)?;
            let mut records = Vec::with_capacity(steps.len());

            for step in steps {
                let current_seq = match deleg_tbl.get(step.sovereign_id).map_err(map_storage)? {
                    Some(g) => verify_deleg_seq(&self.mac_key, step.sovereign_id, g.value())?,
                    None => 0,
                };
                if step.next_delegation_seq <= current_seq {
                    return Err(CustodyError::ReplayRejected(*step.sovereign_id));
                }
                if let Some(existing) = ucan_tbl.get(step.ucan_cid).map_err(map_storage)? {
                    verify_tag(&self.mac_key, DOMAIN_UCAN, step.ucan_cid, existing.value())?;
                    return Err(CustodyError::ReplayRejected(*step.ucan_cid));
                }
                let prev_seq = heads.control_active_seq;
                let prev_hash = if prev_seq == 0 {
                    [0_u8; 32]
                } else {
                    let raw_prev = control_tape
                        .get(prev_seq)
                        .map_err(map_storage)?
                        .ok_or(CustodyError::IntegrityCorruption(
                            "active head sequence missing from tape",
                        ))?;
                    decode_tape_record(&self.mac_key, DOMAIN_CONTROL, prev_seq, raw_prev.value())?
                        .seal_hash
                };
                let new_seq = heads
                    .control_total_sealed
                    .checked_add(1)
                    .ok_or(CustodyError::Overflow)?;
                heads.control_total_sealed = new_seq;
                heads.control_active_seq = new_seq;

                let record = build_tape_record(
                    &self.mac_key,
                    DOMAIN_CONTROL,
                    new_seq,
                    step.valid_ts,
                    step.tx_ts,
                    prev_seq,
                    prev_hash,
                    step.payload,
                )?;
                let encoded_rec = encode_tape_record(&record)?;
                let encoded_seq =
                    encode_deleg_seq(&self.mac_key, step.sovereign_id, step.next_delegation_seq)?;
                let ucan_tag = compute_key_tag(&self.mac_key, DOMAIN_UCAN, step.ucan_cid)?;

                deleg_tbl
                    .insert(step.sovereign_id, &encoded_seq)
                    .map_err(map_storage)?;
                ucan_tbl
                    .insert(step.ucan_cid, &ucan_tag)
                    .map_err(map_storage)?;
                control_tape
                    .insert(new_seq, encoded_rec.as_slice())
                    .map_err(map_storage)?;
                records.push(record);
            }
            let heads_bytes = encode_heads(&self.mac_key, &heads)?;
            meta.insert(META_HEADS_KEY, heads_bytes.as_slice())
                .map_err(map_storage)?;
            records
        };
        tx.commit().map_err(map_storage)?;
        Ok(records)
    }

    /// Reads and `HMAC`-verifies that `snapshot_id` exists in [`R0_SNAPSHOTS`] and references
    /// intact control and contingency tape seals without mutating the ledger.
    pub fn verify_r0_snapshot(&self, snapshot_id: u64) -> Result<(), CustodyError> {
        let tx = self.db.begin_read().map_err(map_storage)?;
        let snapshots = tx.open_table(R0_SNAPSHOTS).map_err(map_storage)?;
        let raw_snap = snapshots
            .get(snapshot_id)
            .map_err(map_storage)?
            .ok_or(CustodyError::MissingRecord("r0 snapshot_id absent"))?;
        let snap = decode_snapshot(&self.mac_key, snapshot_id, raw_snap.value())?;
        let control_tape = tx.open_table(CONTROL_TAPE).map_err(map_storage)?;
        let contingency_tape = tx.open_table(CONTINGENCY_TAPE).map_err(map_storage)?;
        if snap.control_head_seq > 0 {
            let raw = control_tape
                .get(snap.control_head_seq)
                .map_err(map_storage)?
                .ok_or(CustodyError::IntegrityCorruption("snapshot control seal absent"))?;
            let rec = decode_tape_record(
                &self.mac_key,
                DOMAIN_CONTROL,
                snap.control_head_seq,
                raw.value(),
            )?;
            if rec.seal_hash != snap.control_head_hash {
                return Err(CustodyError::IntegrityCorruption(
                    "snapshot control hash mismatch",
                ));
            }
        } else if snap.control_head_hash != [0_u8; 32] {
            return Err(CustodyError::IntegrityCorruption(
                "snapshot control hash mismatch",
            ));
        }
        if snap.contingency_head_seq > 0 {
            let raw = contingency_tape
                .get(snap.contingency_head_seq)
                .map_err(map_storage)?
                .ok_or(CustodyError::IntegrityCorruption(
                    "snapshot contingency seal absent",
                ))?;
            let rec = decode_tape_record(
                &self.mac_key,
                DOMAIN_CONTINGENCY,
                snap.contingency_head_seq,
                raw.value(),
            )?;
            if rec.seal_hash != snap.contingency_head_hash {
                return Err(CustodyError::IntegrityCorruption(
                    "snapshot contingency hash mismatch",
                ));
            }
        } else if snap.contingency_head_hash != [0_u8; 32] {
            return Err(CustodyError::IntegrityCorruption(
                "snapshot contingency hash mismatch",
            ));
        }
        Ok(())
    }

    /// Rewinds active operational heads to `snapshot_id` without clearing `SPENT_UCANS`,
    /// `REFUSED_R2_TARGETS`, `REOPEN_LOG`, or historical sealed tape records.
    pub fn rollback_r0(&self, snapshot_id: u64) -> Result<CustodyHeads, CustodyError> {
        let tx = self.begin_durable_write()?;
        let new_heads = {
            let mut meta = tx.open_table(META).map_err(map_storage)?;
            let mut heads = {
                let raw = meta
                    .get(META_HEADS_KEY)
                    .map_err(map_storage)?
                    .ok_or(CustodyError::MissingRecord("custody heads missing"))?;
                decode_heads(&self.mac_key, raw.value())?
            };
            let snapshots = tx.open_table(R0_SNAPSHOTS).map_err(map_storage)?;
            let raw_snap = snapshots
                .get(snapshot_id)
                .map_err(map_storage)?
                .ok_or(CustodyError::MissingRecord("r0 snapshot_id absent"))?;
            let snap = decode_snapshot(&self.mac_key, snapshot_id, raw_snap.value())?;

            let control_tape = tx.open_table(CONTROL_TAPE).map_err(map_storage)?;
            let contingency_tape = tx.open_table(CONTINGENCY_TAPE).map_err(map_storage)?;

            if snap.control_head_seq > 0 {
                let raw = control_tape
                    .get(snap.control_head_seq)
                    .map_err(map_storage)?
                    .ok_or(CustodyError::IntegrityCorruption("snapshot control seal absent"))?;
                let rec =
                    decode_tape_record(&self.mac_key, DOMAIN_CONTROL, snap.control_head_seq, raw.value())?;
                if rec.seal_hash != snap.control_head_hash {
                    return Err(CustodyError::IntegrityCorruption(
                        "snapshot control hash mismatch",
                    ));
                }
            }
            if snap.contingency_head_seq > 0 {
                let raw = contingency_tape
                    .get(snap.contingency_head_seq)
                    .map_err(map_storage)?
                    .ok_or(CustodyError::IntegrityCorruption(
                        "snapshot contingency seal absent",
                    ))?;
                let rec = decode_tape_record(
                    &self.mac_key,
                    DOMAIN_CONTINGENCY,
                    snap.contingency_head_seq,
                    raw.value(),
                )?;
                if rec.seal_hash != snap.contingency_head_hash {
                    return Err(CustodyError::IntegrityCorruption(
                        "snapshot contingency hash mismatch",
                    ));
                }
            }

            heads.control_active_seq = snap.control_head_seq;
            heads.contingency_active_seq = snap.contingency_head_seq;
            let encoded = encode_heads(&self.mac_key, &heads)?;
            meta.insert(META_HEADS_KEY, encoded.as_slice())
                .map_err(map_storage)?;
            heads
        };
        tx.commit().map_err(map_storage)?;
        Ok(new_heads)
    }

    /// Appends an attested counter-inductive reopening strictly downstream of sealed history,
    /// requiring `escrow_deposit > 0`, non-empty rationale, `valid_ts <= tx_ts`, causal ordering
    /// after `prior_control`, and exponentially escalating anti-churn escrow per reopened seal.
    pub fn append_counter_inductive_reopen(
        &self,
        valid_ts: u64,
        tx_ts: u64,
        escrow_deposit: u64,
        prior_control_seq: u64,
        rationale: &[u8],
    ) -> Result<CounterInductiveReopen, CustodyError> {
        ensure_bitemporal(valid_ts, tx_ts)?;
        if escrow_deposit == 0 {
            return Err(CustodyError::ZeroEscrow);
        }
        if rationale.iter().all(u8::is_ascii_whitespace) {
            return Err(CustodyError::EmptyRationale);
        }
        let tx = self.begin_durable_write()?;
        let rec = {
            let mut meta = tx.open_table(META).map_err(map_storage)?;
            let mut heads = {
                let raw = meta
                    .get(META_HEADS_KEY)
                    .map_err(map_storage)?
                    .ok_or(CustodyError::MissingRecord("custody heads missing"))?;
                decode_heads(&self.mac_key, raw.value())?
            };

            let control_tape = tx.open_table(CONTROL_TAPE).map_err(map_storage)?;
            if prior_control_seq == 0 {
                return Err(CustodyError::MissingRecord(
                    "reopen must cite an existing control seal >= 1",
                ));
            }
            let prior_raw = control_tape
                .get(prior_control_seq)
                .map_err(map_storage)?
                .ok_or(CustodyError::MissingRecord("prior control seal absent"))?;
            let prior_control =
                decode_tape_record(&self.mac_key, DOMAIN_CONTROL, prior_control_seq, prior_raw.value())?;
            if valid_ts < prior_control.valid_ts || tx_ts < prior_control.tx_ts {
                return Err(CustodyError::ReopenPrecedesPriorSeal {
                    valid_ts,
                    tx_ts,
                    prior_valid_ts: prior_control.valid_ts,
                    prior_tx_ts: prior_control.tx_ts,
                });
            }

            let mut reopen_counts = tx.open_table(REOPEN_COUNTS).map_err(map_storage)?;
            let r_same_seal = match reopen_counts
                .get(prior_control_seq)
                .map_err(map_storage)?
            {
                Some(raw) => decode_reopen_count(&self.mac_key, prior_control_seq, raw.value())?,
                None => 0,
            };
            let shift = u32::try_from(r_same_seal.min(20)).unwrap_or(20);
            let min_escrow = 1_u64 << shift;
            if escrow_deposit < min_escrow {
                return Err(CustodyError::InsufficientReopenEscrow {
                    required: min_escrow,
                    provided: escrow_deposit,
                });
            }
            let next_same_seal = r_same_seal.checked_add(1).ok_or(CustodyError::Overflow)?;
            let encoded_count =
                encode_reopen_count(&self.mac_key, prior_control_seq, next_same_seal)?;
            reopen_counts
                .insert(prior_control_seq, &encoded_count)
                .map_err(map_storage)?;

            let mut reopen_log = tx.open_table(REOPEN_LOG).map_err(map_storage)?;
            let prev_seq = heads.reopen_total;
            let prev_hash = if prev_seq == 0 {
                [0_u8; 32]
            } else {
                let raw_prev = reopen_log
                    .get(prev_seq)
                    .map_err(map_storage)?
                    .ok_or(CustodyError::IntegrityCorruption("prior reopen entry absent"))?;
                decode_reopen_record(&self.mac_key, prev_seq, raw_prev.value())?.seal_hash
            };

            let new_seq = heads.reopen_total.checked_add(1).ok_or(CustodyError::Overflow)?;
            heads.reopen_total = new_seq;

            let rec = build_reopen_record(
                &self.mac_key,
                new_seq,
                valid_ts,
                tx_ts,
                escrow_deposit,
                prior_control_seq,
                prior_control.seal_hash,
                prev_seq,
                prev_hash,
                rationale,
            )?;
            let bytes = encode_reopen_record(&rec)?;
            reopen_log
                .insert(new_seq, bytes.as_slice())
                .map_err(map_storage)?;
            let heads_bytes = encode_heads(&self.mac_key, &heads)?;
            meta.insert(META_HEADS_KEY, heads_bytes.as_slice())
                .map_err(map_storage)?;
            rec
        };
        tx.commit().map_err(map_storage)?;
        Ok(rec)
    }

    /// Reads and `HMAC`-verifies reopening entry `seq`.
    pub fn read_reopen(&self, seq: u64) -> Result<CounterInductiveReopen, CustodyError> {
        let tx = self.db.begin_read().map_err(map_storage)?;
        let table = tx.open_table(REOPEN_LOG).map_err(map_storage)?;
        let guard = table
            .get(seq)
            .map_err(map_storage)?
            .ok_or(CustodyError::MissingRecord("reopen entry absent"))?;
        decode_reopen_record(&self.mac_key, seq, guard.value())
    }

    /// Walks and cryptographically verifies every record across `CONTROL_TAPE`,
    /// `CONTINGENCY_TAPE`, `REOPEN_LOG`, `REOPEN_COUNTS`, `SPENT_UCANS`,
    /// `REFUSED_R2_TARGETS`, `R0_SNAPSHOTS`, and `DELEGATION_SEQS`.
    pub fn verify_full_chain(&self) -> Result<CustodyHeads, CustodyError> {
        let tx = self.db.begin_read().map_err(map_storage)?;
        let meta = tx.open_table(META).map_err(map_storage)?;
        let raw_heads = meta
            .get(META_HEADS_KEY)
            .map_err(map_storage)?
            .ok_or(CustodyError::MissingRecord("custody heads missing"))?;
        let heads = decode_heads(&self.mac_key, raw_heads.value())?;

        let control_tape = tx.open_table(CONTROL_TAPE).map_err(map_storage)?;
        let control_hashes = verify_tape_chain(
            &self.mac_key,
            DOMAIN_CONTROL,
            &control_tape,
            heads.control_total_sealed,
            heads.control_active_seq,
        )?;

        let contingency_tape = tx.open_table(CONTINGENCY_TAPE).map_err(map_storage)?;
        let contingency_hashes = verify_tape_chain(
            &self.mac_key,
            DOMAIN_CONTINGENCY,
            &contingency_tape,
            heads.contingency_total_sealed,
            heads.contingency_active_seq,
        )?;

        let reopen_log = tx.open_table(REOPEN_LOG).map_err(map_storage)?;
        if reopen_log.len().map_err(map_storage)? != heads.reopen_total {
            return Err(CustodyError::IntegrityCorruption(
                "reopen log table length mismatch",
            ));
        }
        let mut expected_reopen_counts: BTreeMap<u64, u64> = BTreeMap::new();
        let mut prev_reopen_hash = [0_u8; 32];
        for seq in 1..=heads.reopen_total {
            let guard = reopen_log
                .get(seq)
                .map_err(map_storage)?
                .ok_or(CustodyError::IntegrityCorruption("missing reopen entry in chain"))?;
            let rec = decode_reopen_record(&self.mac_key, seq, guard.value())?;
            if rec.prev_seq != seq - 1 || rec.prev_hash != prev_reopen_hash {
                return Err(CustodyError::IntegrityCorruption(
                    "reopen chain backlink mismatch",
                ));
            }
            let idx = usize::try_from(rec.prior_control_seq - 1)
                .map_err(|_| CustodyError::Overflow)?;
            let expected_ctrl = control_hashes.get(idx).ok_or(
                CustodyError::IntegrityCorruption("reopen prior_control_seq out of range"),
            )?;
            if *expected_ctrl != rec.prior_control_hash {
                return Err(CustodyError::IntegrityCorruption(
                    "reopen prior_control_hash mismatch",
                ));
            }
            let entry_count = expected_reopen_counts
                .entry(rec.prior_control_seq)
                .or_insert(0);
            *entry_count = entry_count.checked_add(1).ok_or(CustodyError::Overflow)?;
            prev_reopen_hash = rec.seal_hash;
        }

        let reopen_counts = tx.open_table(REOPEN_COUNTS).map_err(map_storage)?;
        for entry in reopen_counts.iter().map_err(map_storage)? {
            let (k, v) = entry.map_err(map_storage)?;
            let prior_seq = k.value();
            let count = decode_reopen_count(&self.mac_key, prior_seq, v.value())?;
            if count == 0 || expected_reopen_counts.remove(&prior_seq) != Some(count) {
                return Err(CustodyError::IntegrityCorruption(
                    "reopen_counts parity mismatch",
                ));
            }
        }
        if !expected_reopen_counts.is_empty() {
            return Err(CustodyError::IntegrityCorruption(
                "missing reopen_counts entry",
            ));
        }

        let spent_ucans = tx.open_table(SPENT_UCANS).map_err(map_storage)?;
        for entry in spent_ucans.iter().map_err(map_storage)? {
            let (k, v) = entry.map_err(map_storage)?;
            verify_tag(&self.mac_key, DOMAIN_UCAN, k.value(), v.value())?;
        }

        let refused_r2 = tx.open_table(REFUSED_R2_TARGETS).map_err(map_storage)?;
        for entry in refused_r2.iter().map_err(map_storage)? {
            let (k, v) = entry.map_err(map_storage)?;
            verify_tag(&self.mac_key, DOMAIN_R2_REFUSAL, k.value(), v.value())?;
        }

        let snapshots = tx.open_table(R0_SNAPSHOTS).map_err(map_storage)?;
        for entry in snapshots.iter().map_err(map_storage)? {
            let (k, v) = entry.map_err(map_storage)?;
            let snap = decode_snapshot(&self.mac_key, k.value(), v.value())?;
            verify_snapshot_head(
                snap.control_head_seq,
                snap.control_head_hash,
                &control_hashes,
                "snapshot control head mismatch",
            )?;
            verify_snapshot_head(
                snap.contingency_head_seq,
                snap.contingency_head_hash,
                &contingency_hashes,
                "snapshot contingency head mismatch",
            )?;
        }

        let deleg_seqs = tx.open_table(DELEGATION_SEQS).map_err(map_storage)?;
        for entry in deleg_seqs.iter().map_err(map_storage)? {
            let (k, v) = entry.map_err(map_storage)?;
            let _ = verify_deleg_seq(&self.mac_key, k.value(), v.value())?;
        }

        let basin_receipts = tx.open_table(BASIN_RECEIPTS).map_err(map_storage)?;
        for entry in basin_receipts.iter().map_err(map_storage)? {
            let (k, v) = entry.map_err(map_storage)?;
            let _ = decode_basin_receipt(&self.mac_key, k.value(), v.value())?;
        }

        let contestations = tx.open_table(CONTESTATIONS).map_err(map_storage)?;
        let contest_count = contestations.len().map_err(map_storage)?;
        let seen_tbl = tx.open_table(CONTESTATION_DIGESTS).map_err(map_storage)?;
        let mut seen_digests = BTreeSet::new();
        for entry in seen_tbl.iter().map_err(map_storage)? {
            let (k, v) = entry.map_err(map_storage)?;
            verify_tag(
                &self.mac_key,
                DOMAIN_CONTESTATION_SEEN_MAC,
                k.value(),
                v.value(),
            )?;
            if !seen_digests.insert(*k.value()) {
                return Err(CustodyError::IntegrityCorruption(
                    "duplicate contestation_digests key",
                ));
            }
        }
        let mut expected_prev_hash = [0_u8; 32];
        let mut expected_sub_digests = Vec::with_capacity(usize::try_from(contest_count).unwrap_or(0));
        for seq in 1..=contest_count {
            let guard = contestations
                .get(seq)
                .map_err(map_storage)?
                .ok_or(CustodyError::IntegrityCorruption("missing contestation sequence"))?;
            let rec = decode_contestation_record(&self.mac_key, seq, guard.value())?;
            if !ct_eq(&rec.prev_hash, &expected_prev_hash) {
                return Err(CustodyError::IntegrityCorruption(
                    "contestation prev_hash mismatch",
                ));
            }
            expected_sub_digests.push(contestation_submission_digest(&ContestationLogInput {
                issuer_pk: rec.issuer_pk,
                epoch: rec.epoch,
                target_seal_hash: rec.target_seal_hash,
                delta_status_zero: rec.delta_status_zero,
                statement: rec.statement,
                signature: rec.signature,
            })?);
            expected_prev_hash = rec.seal_hash;
        }
        for sub_digest in expected_sub_digests {
            if !seen_digests.remove(&sub_digest) {
                return Err(CustodyError::IntegrityCorruption(
                    "missing contestation_digests entry for contestation record",
                ));
            }
        }
        if !seen_digests.is_empty() {
            return Err(CustodyError::IntegrityCorruption(
                "contestation_digests parity mismatch",
            ));
        }

        Ok(heads)
    }

    /// Persists an authenticated reception-basin non-export attestation (`G_basin(t)` / `FPIC`)
    /// into [`BASIN_RECEIPTS`] with 2PC durability.
    ///
    /// Note: `stoch-custody` is symmetric-MAC storage only; host callers MUST cryptographically
    /// verify `input.issuer_sig` over [`canonical_basin_signing_payload`] via
    /// `stoch_host::verified_state::VerifiedStateBuilder::verify_and_record_basin_receipt`
    /// before invoking this method.
    ///
    /// Rejects self-attestation (`issuer_pk == custodian_pk`), non-zero status discounting
    /// (`!delta_status_zero`), expired windows (`expires_at_ts <= tx_ts`), bitemporal inversion
    /// (`valid_ts > tx_ts`), and duplicate `receipt_id` replays.
    pub fn record_basin_attestation(
        &self,
        custodian_pk: &[u8; 32],
        input: &BasinAttestationInput,
    ) -> Result<BasinAttestationRecord, CustodyError> {
        ensure_bitemporal(input.valid_ts, input.tx_ts)?;
        if &input.issuer_pk == custodian_pk {
            return Err(CustodyError::IntegrityCorruption(
                "basin receipt cannot be self-attested by custodian",
            ));
        }
        if !input.delta_status_zero {
            return Err(CustodyError::IntegrityCorruption(
                "basin receipt requires delta_status_zero == true",
            ));
        }
        if input.expires_at_ts <= input.tx_ts {
            return Err(CustodyError::IntegrityCorruption(
                "basin receipt expires_at_ts must exceed tx_ts",
            ));
        }

        let tx = self.begin_durable_write()?;
        let rec = {
            let mut table = tx.open_table(BASIN_RECEIPTS).map_err(map_storage)?;
            if let Some(existing) = table.get(&input.receipt_id).map_err(map_storage)? {
                let _ = decode_basin_receipt(&self.mac_key, &input.receipt_id, existing.value())?;
                return Err(CustodyError::ReplayRejected(input.receipt_id));
            }
            let rec = build_basin_receipt(&self.mac_key, custodian_pk, input)?;
            let encoded = encode_basin_receipt(&rec);
            table
                .insert(&input.receipt_id, encoded.as_slice())
                .map_err(map_storage)?;
            rec
        };
        tx.commit().map_err(map_storage)?;
        Ok(rec)
    }

    /// Enforces `attested_community_issuers` allowlist membership (non-empty and strictly
    /// disjoint from `custodian_pk`) before recording a verified [`BasinAttestationInput`] into
    /// [`BASIN_RECEIPTS`].
    pub fn record_basin_attestation_for_issuers(
        &self,
        custodian_pk: &[u8; 32],
        attested_community_issuers: &BTreeSet<[u8; 32]>,
        input: &BasinAttestationInput,
    ) -> Result<BasinAttestationRecord, CustodyError> {
        if attested_community_issuers.is_empty() {
            return Err(CustodyError::IntegrityCorruption(
                "attested_community_issuers must be non-empty",
            ));
        }
        if attested_community_issuers.contains(custodian_pk) {
            return Err(CustodyError::IntegrityCorruption(
                "attested_community_issuers cannot include custodian_pk",
            ));
        }
        if !attested_community_issuers.contains(&input.issuer_pk) {
            return Err(CustodyError::IntegrityCorruption(
                "basin receipt issuer_pk missing from attested_community_issuers",
            ));
        }
        self.record_basin_attestation(custodian_pk, input)
    }

    /// Reads and `HMAC`-verifies a basin attestation receipt by `receipt_id`.
    pub fn read_basin_attestation(
        &self,
        receipt_id: &[u8; 32],
    ) -> Result<BasinAttestationRecord, CustodyError> {
        let tx = self.db.begin_read().map_err(map_storage)?;
        let table = tx.open_table(BASIN_RECEIPTS).map_err(map_storage)?;
        let guard = table
            .get(receipt_id)
            .map_err(map_storage)?
            .ok_or(CustodyError::MissingRecord("basin receipt absent"))?;
        decode_basin_receipt(&self.mac_key, receipt_id, guard.value())
    }

    /// Returns `true` iff at least one `HMAC`-verified receipt in [`BASIN_RECEIPTS`] attests
    /// `envelope_digest` with `fpic_granted == true`, `delta_status_zero == true`, strictly
    /// positive reception-basin capacity `theta_basin_millionths > 0`, and strictly prior custody
    /// sealing window `valid_ts <= now_ts`, `tx_ts < now_ts`, and `now_ts < expires_at_ts`.
    ///
    /// Live admission paths should prefer [`Self::is_basin_attested_by`] to enforce
    /// `custodian_pk` binding and an explicit `attested_community_issuers` allowlist.
    pub fn is_basin_attested(
        &self,
        envelope_digest: &[u8; 32],
        now_ts: u64,
    ) -> Result<bool, CustodyError> {
        let tx = self.db.begin_read().map_err(map_storage)?;
        let table = tx.open_table(BASIN_RECEIPTS).map_err(map_storage)?;
        for entry in table.iter().map_err(map_storage)? {
            let (k, v) = entry.map_err(map_storage)?;
            let rec = decode_basin_receipt(&self.mac_key, k.value(), v.value())?;
            if &rec.envelope_digest == envelope_digest
                && rec.fpic_granted
                && rec.delta_status_zero
                && rec.theta_basin_millionths > 0
                && rec.valid_ts <= now_ts
                && rec.tx_ts < now_ts
                && now_ts < rec.expires_at_ts
            {
                return Ok(true);
            }
        }
        Ok(false)
    }

    /// Returns `true` iff at least one `HMAC`-verified receipt in [`BASIN_RECEIPTS`] attests
    /// `envelope_digest` for `custodian_pk` under an allowlisted `issuer_pk` in
    /// `attested_community_issuers`, with `fpic_granted == true`, `delta_status_zero == true`,
    /// strictly positive reception-basin capacity `theta_basin_millionths > 0`,
    /// `valid_ts <= now_ts`, `tx_ts < now_ts`, and `now_ts < expires_at_ts`.
    pub fn is_basin_attested_by(
        &self,
        custodian_pk: &[u8; 32],
        envelope_digest: &[u8; 32],
        now_ts: u64,
        attested_community_issuers: &BTreeSet<[u8; 32]>,
    ) -> Result<bool, CustodyError> {
        if attested_community_issuers.is_empty() {
            return Ok(false);
        }
        let tx = self.db.begin_read().map_err(map_storage)?;
        let table = tx.open_table(BASIN_RECEIPTS).map_err(map_storage)?;
        for entry in table.iter().map_err(map_storage)? {
            let (k, v) = entry.map_err(map_storage)?;
            let rec = decode_basin_receipt(&self.mac_key, k.value(), v.value())?;
            if &rec.custodian_pk == custodian_pk
                && attested_community_issuers.contains(&rec.issuer_pk)
                && &rec.envelope_digest == envelope_digest
                && rec.fpic_granted
                && rec.delta_status_zero
                && rec.theta_basin_millionths > 0
                && rec.valid_ts <= now_ts
                && rec.tx_ts < now_ts
                && now_ts < rec.expires_at_ts
            {
                return Ok(true);
            }
        }
        Ok(false)
    }

    /// Appends a verified frontline contestation entry into [`CONTESTATIONS`] with `prev_hash`
    /// hash-chaining (`[0; 32]` at `seq=1`, prior `seal_hash` thereafter) and 2PC durability.
    pub fn append_contestation(
        &self,
        input: &ContestationLogInput,
    ) -> Result<ContestationLogRecord, CustodyError> {
        let sub_digest = contestation_submission_digest(input)?;
        let tx = self.begin_durable_write()?;
        let rec = {
            let mut seen_tbl = tx.open_table(CONTESTATION_DIGESTS).map_err(map_storage)?;
            if let Some(existing) = seen_tbl.get(&sub_digest).map_err(map_storage)? {
                verify_tag(
                    &self.mac_key,
                    DOMAIN_CONTESTATION_SEEN_MAC,
                    &sub_digest,
                    existing.value(),
                )?;
                return Err(CustodyError::ReplayRejected(sub_digest));
            }
            let mut table = tx.open_table(CONTESTATIONS).map_err(map_storage)?;
            let (next_seq, prev_hash) = match table.last().map_err(map_storage)? {
                Some((last_k, last_v)) => {
                    let last_seq = last_k.value();
                    let last_rec =
                        decode_contestation_record(&self.mac_key, last_seq, last_v.value())?;
                    let next_seq = last_seq.checked_add(1).ok_or(CustodyError::Overflow)?;
                    (next_seq, last_rec.seal_hash)
                }
                None => (1, [0_u8; 32]),
            };
            let rec = build_contestation_record(&self.mac_key, next_seq, prev_hash, input)?;
            let encoded = encode_contestation_record(&rec)?;
            let seen_tag =
                compute_key_tag(&self.mac_key, DOMAIN_CONTESTATION_SEEN_MAC, &sub_digest)?;
            seen_tbl
                .insert(&sub_digest, &seen_tag)
                .map_err(map_storage)?;
            table
                .insert(next_seq, encoded.as_slice())
                .map_err(map_storage)?;
            rec
        };
        tx.commit().map_err(map_storage)?;
        Ok(rec)
    }

    /// Reads and `HMAC`-verifies a contestation record by its 1-based sequence number.
    pub fn read_contestation(&self, seq: u64) -> Result<ContestationLogRecord, CustodyError> {
        let tx = self.db.begin_read().map_err(map_storage)?;
        let table = tx.open_table(CONTESTATIONS).map_err(map_storage)?;
        let guard = table
            .get(seq)
            .map_err(map_storage)?
            .ok_or(CustodyError::MissingRecord("contestation record absent"))?;
        decode_contestation_record(&self.mac_key, seq, guard.value())
    }

    /// Returns the total number of immutable records sealed in [`CONTESTATIONS`].
    pub fn contestation_total(&self) -> Result<u64, CustodyError> {
        let tx = self.db.begin_read().map_err(map_storage)?;
        let table = tx.open_table(CONTESTATIONS).map_err(map_storage)?;
        table.len().map_err(map_storage)
    }

    /// Compacts the underlying `redb` database file to reclaim freelist pages after
    /// snapshot or refusal turnover while preserving all authenticated custody invariants.
    pub fn compact(&mut self) -> Result<bool, CustodyError> {
        self.db.compact().map_err(map_storage)
    }
}

fn verify_tape_chain(
    mac_key: &HmacKey,
    domain: &[u8],
    table: &impl ReadableTable<u64, &'static [u8]>,
    total_sealed: u64,
    active_seq: u64,
) -> Result<Vec<[u8; 32]>, CustodyError> {
    if active_seq > total_sealed {
        return Err(CustodyError::IntegrityCorruption(
            "active head exceeds total_sealed",
        ));
    }
    if table.len().map_err(map_storage)? != total_sealed {
        return Err(CustodyError::IntegrityCorruption(
            "tape table length mismatch",
        ));
    }
    let cap = usize::try_from(total_sealed).map_err(|_| CustodyError::Overflow)?;
    let mut hashes = Vec::with_capacity(cap);
    for seq in 1..=total_sealed {
        let guard = table
            .get(seq)
            .map_err(map_storage)?
            .ok_or(CustodyError::IntegrityCorruption("missing tape seal in chain"))?;
        let rec = decode_tape_record(mac_key, domain, seq, guard.value())?;
        verify_prev_link(rec.prev_seq, rec.prev_hash, seq, &hashes)?;
        hashes.push(rec.seal_hash);
    }
    Ok(hashes)
}

fn verify_snapshot_head(
    seq: u64,
    expected_hash: [u8; 32],
    hashes: &[[u8; 32]],
    err_msg: &'static str,
) -> Result<(), CustodyError> {
    if seq == 0 {
        if expected_hash != [0_u8; 32] {
            return Err(CustodyError::IntegrityCorruption(err_msg));
        }
        return Ok(());
    }
    let idx = usize::try_from(seq - 1).map_err(|_| CustodyError::Overflow)?;
    let sealed = hashes
        .get(idx)
        .ok_or(CustodyError::IntegrityCorruption(err_msg))?;
    if *sealed != expected_hash {
        return Err(CustodyError::IntegrityCorruption(err_msg));
    }
    Ok(())
}
