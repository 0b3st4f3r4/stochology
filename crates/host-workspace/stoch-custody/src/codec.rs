//! Canonical record structs and keyed HMAC-SHA256 serialization codecs for `stoch-custody`.

use crate::error::CustodyError;
use crate::hmac_sha256::{ct_eq, sha256_parts, HmacKey};
use crate::tables::{
    DOMAIN_BASIN_RECEIPT, DOMAIN_CONTESTATION_CONTENT_SHA256, DOMAIN_CONTESTATION_DIGEST,
    DOMAIN_CONTESTATION_LOG, DOMAIN_DELEG_SEQ, DOMAIN_META, DOMAIN_REOPEN, DOMAIN_REOPEN_COUNT,
    DOMAIN_SNAPSHOT, DOMAIN_TAPE_CONTENT_SHA256,
};

/// Decoded and HMAC-SHA256-verified entry on either [`crate::CONTROL_TAPE`] or [`crate::CONTINGENCY_TAPE`].
#[derive(Clone, PartialEq, Eq, Debug)]
pub struct TapeRecord {
    /// Monotonic 1-based physical record index.
    pub seq: u64,
    /// Valid world event timestamp (`valid_ts <= tx_ts`).
    pub valid_ts: u64,
    /// Archive commitment timestamp.
    pub tx_ts: u64,
    /// Predecessor sequence number on this lineage (`0` if root).
    pub prev_seq: u64,
    /// Predecessor record seal digest (`[0; 32]` if `prev_seq == 0`).
    pub prev_hash: [u8; 32],
    /// Raw opaque sealed payload bytes.
    pub payload: Vec<u8>,
    /// Domain-separated `RFC 2104 HMAC-SHA256` tag sealing the record fields and payload.
    pub seal_hash: [u8; 32],
}

impl TapeRecord {
    /// Keyless canonical `SHA-256` content commitment across all record fields (excluding the
    /// local host `mac_key` HMAC tag) for external multi-custody anchoring and worker receipts.
    pub fn content_sha256(&self) -> Result<[u8; 32], CustodyError> {
        let payload_len = u32::try_from(self.payload.len()).map_err(|_| CustodyError::Overflow)?;
        sha256_parts(&[
            DOMAIN_TAPE_CONTENT_SHA256,
            &self.seq.to_le_bytes(),
            &self.valid_ts.to_le_bytes(),
            &self.tx_ts.to_le_bytes(),
            &self.prev_seq.to_le_bytes(),
            &self.prev_hash,
            &payload_len.to_le_bytes(),
            &self.payload,
        ])
    }
}

/// Decoded and `RFC 2104 HMAC-SHA256`-verified entry from [`crate::REOPEN_LOG`].
#[derive(Clone, PartialEq, Eq, Debug)]
pub struct CounterInductiveReopen {
    /// Monotonic 1-based reopening entry sequence number.
    pub seq: u64,
    /// Valid world timestamp (`valid_ts <= tx_ts`).
    pub valid_ts: u64,
    /// Archive commitment timestamp.
    pub tx_ts: u64,
    /// Custodian escrow bond staked for frame expansion (strictly positive).
    pub escrow_deposit: u64,
    /// Anchored sequence number on [`crate::CONTROL_TAPE`] referenced by this reopening.
    pub prior_control_seq: u64,
    /// Verified `RFC 2104 HMAC-SHA256` seal tag of the anchored [`crate::CONTROL_TAPE`] entry.
    pub prior_control_hash: [u8; 32],
    /// Predecessor reopening sequence (`0` if first).
    pub prev_seq: u64,
    /// Predecessor reopening seal digest (`[0; 32]` if `prev_seq == 0`).
    pub prev_hash: [u8; 32],
    /// Documented rationale or protocol expansion note.
    pub rationale: Vec<u8>,
    /// Domain-separated `RFC 2104 HMAC-SHA256` tag sealing all fields of this reopening record.
    pub seal_hash: [u8; 32],
}

/// Current active operational heads alongside immutable total seal counts.
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub struct CustodyHeads {
    /// Active head sequence on `CONTROL_TAPE` (rewound by `rollback_r0`).
    pub control_active_seq: u64,
    /// Total immutable records written to `CONTROL_TAPE`.
    pub control_total_sealed: u64,
    /// Active head sequence on `CONTINGENCY_TAPE` (rewound by `rollback_r0`).
    pub contingency_active_seq: u64,
    /// Total immutable records written to `CONTINGENCY_TAPE`.
    pub contingency_total_sealed: u64,
    /// Total immutable records written to `REOPEN_LOG`.
    pub reopen_total: u64,
}

#[derive(Clone, Copy)]
pub(crate) struct SnapshotRecord {
    pub(crate) snapshot_id: u64,
    pub(crate) control_head_seq: u64,
    pub(crate) control_head_hash: [u8; 32],
    pub(crate) contingency_head_seq: u64,
    pub(crate) contingency_head_hash: [u8; 32],
}

pub(crate) fn ensure_bitemporal(valid_ts: u64, tx_ts: u64) -> Result<(), CustodyError> {
    if valid_ts > tx_ts {
        Err(CustodyError::InvalidBitemporalOrder { valid_ts, tx_ts })
    } else {
        Ok(())
    }
}

pub(crate) fn verify_prev_link(
    prev_seq: u64,
    prev_hash: [u8; 32],
    current_seq: u64,
    hashes: &[[u8; 32]],
) -> Result<(), CustodyError> {
    if prev_seq == 0 {
        if prev_hash != [0_u8; 32] {
            return Err(CustodyError::IntegrityCorruption("non-zero genesis prev_hash"));
        }
        return Ok(());
    }
    if prev_seq >= current_seq {
        return Err(CustodyError::IntegrityCorruption("non-monotonic prev_seq backlink"));
    }
    let idx = usize::try_from(prev_seq - 1).map_err(|_| CustodyError::Overflow)?;
    let expected = hashes.get(idx).ok_or(CustodyError::IntegrityCorruption(
        "prev_seq target missing from tape",
    ))?;
    if *expected != prev_hash {
        return Err(CustodyError::IntegrityCorruption("tape prev_hash mismatch"));
    }
    Ok(())
}

pub(crate) fn compute_key_tag(
    mac_key: &HmacKey,
    domain: &[u8],
    key: &[u8; 32],
) -> Result<[u8; 32], CustodyError> {
    mac_key.mac(&[domain, key])
}

pub(crate) fn verify_tag(
    mac_key: &HmacKey,
    domain: &[u8],
    key: &[u8; 32],
    stored: &[u8; 32],
) -> Result<(), CustodyError> {
    let expected = compute_key_tag(mac_key, domain, key)?;
    if ct_eq(&expected, stored) {
        Ok(())
    } else {
        Err(CustodyError::IntegrityCorruption("key authentication tag mismatch"))
    }
}

fn encode_u64_mac(
    mac_key: &HmacKey,
    domain: &[u8],
    key_bytes: &[u8],
    value: u64,
) -> Result<[u8; 40], CustodyError> {
    let val_bytes = value.to_le_bytes();
    let tag = mac_key.mac(&[domain, key_bytes, &val_bytes])?;
    let mut out = [0_u8; 40];
    out[0..8].copy_from_slice(&val_bytes);
    out[8..40].copy_from_slice(&tag);
    Ok(out)
}

fn verify_hmac_suffix(
    stored: &[u8],
    expected: &[u8],
    err_msg: &'static str,
) -> Result<(), CustodyError> {
    let stored_tag: [u8; 32] = stored
        .get(stored.len().saturating_sub(32)..)
        .and_then(|s| s.try_into().ok())
        .ok_or(CustodyError::IntegrityCorruption(err_msg))?;
    let expected_tag: [u8; 32] = expected
        .get(expected.len().saturating_sub(32)..)
        .and_then(|s| s.try_into().ok())
        .ok_or(CustodyError::IntegrityCorruption(err_msg))?;
    if ct_eq(&stored_tag, &expected_tag) {
        Ok(())
    } else {
        Err(CustodyError::IntegrityCorruption(err_msg))
    }
}

fn verify_u64_mac(
    mac_key: &HmacKey,
    domain: &[u8],
    key_bytes: &[u8],
    stored: &[u8; 40],
    err_msg: &'static str,
) -> Result<u64, CustodyError> {
    let value = read_u64(&stored[0..8])?;
    let expected = encode_u64_mac(mac_key, domain, key_bytes, value)?;
    verify_hmac_suffix(stored, &expected, err_msg)?;
    Ok(value)
}

pub(crate) fn encode_deleg_seq(
    mac_key: &HmacKey,
    sovereign_id: &[u8; 32],
    seq: u64,
) -> Result<[u8; 40], CustodyError> {
    encode_u64_mac(mac_key, DOMAIN_DELEG_SEQ, sovereign_id, seq)
}

pub(crate) fn verify_deleg_seq(
    mac_key: &HmacKey,
    sovereign_id: &[u8; 32],
    stored: &[u8; 40],
) -> Result<u64, CustodyError> {
    verify_u64_mac(
        mac_key,
        DOMAIN_DELEG_SEQ,
        sovereign_id,
        stored,
        "delegation_seq HMAC mismatch",
    )
}

pub(crate) fn encode_reopen_count(
    mac_key: &HmacKey,
    prior_control_seq: u64,
    count: u64,
) -> Result<[u8; 40], CustodyError> {
    encode_u64_mac(
        mac_key,
        DOMAIN_REOPEN_COUNT,
        &prior_control_seq.to_le_bytes(),
        count,
    )
}

pub(crate) fn decode_reopen_count(
    mac_key: &HmacKey,
    prior_control_seq: u64,
    stored: &[u8; 40],
) -> Result<u64, CustodyError> {
    verify_u64_mac(
        mac_key,
        DOMAIN_REOPEN_COUNT,
        &prior_control_seq.to_le_bytes(),
        stored,
        "reopen_count HMAC mismatch",
    )
}

#[allow(clippy::too_many_arguments)]
fn compute_tape_hash(
    mac_key: &HmacKey,
    domain: &[u8],
    seq: u64,
    valid_ts: u64,
    tx_ts: u64,
    prev_seq: u64,
    prev_hash: &[u8; 32],
    payload: &[u8],
) -> Result<[u8; 32], CustodyError> {
    let payload_len = u32::try_from(payload.len()).map_err(|_| CustodyError::Overflow)?;
    mac_key.mac(
        &[
            domain,
            &seq.to_le_bytes(),
            &valid_ts.to_le_bytes(),
            &tx_ts.to_le_bytes(),
            &prev_seq.to_le_bytes(),
            prev_hash,
            &payload_len.to_le_bytes(),
            payload,
        ],
    )
}

#[allow(clippy::too_many_arguments)]
pub(crate) fn build_tape_record(
    mac_key: &HmacKey,
    domain: &[u8],
    seq: u64,
    valid_ts: u64,
    tx_ts: u64,
    prev_seq: u64,
    prev_hash: [u8; 32],
    payload: &[u8],
) -> Result<TapeRecord, CustodyError> {
    let seal_hash =
        compute_tape_hash(mac_key, domain, seq, valid_ts, tx_ts, prev_seq, &prev_hash, payload)?;
    Ok(TapeRecord {
        seq,
        valid_ts,
        tx_ts,
        prev_seq,
        prev_hash,
        payload: payload.to_vec(),
        seal_hash,
    })
}

pub(crate) fn encode_tape_record(rec: &TapeRecord) -> Result<Vec<u8>, CustodyError> {
    let payload_len = u32::try_from(rec.payload.len()).map_err(|_| CustodyError::Overflow)?;
    let total_len = 68_usize
        .checked_add(rec.payload.len())
        .and_then(|n| n.checked_add(32))
        .ok_or(CustodyError::Overflow)?;
    let mut out = Vec::with_capacity(total_len);
    out.extend_from_slice(&rec.seq.to_le_bytes());
    out.extend_from_slice(&rec.valid_ts.to_le_bytes());
    out.extend_from_slice(&rec.tx_ts.to_le_bytes());
    out.extend_from_slice(&rec.prev_seq.to_le_bytes());
    out.extend_from_slice(&rec.prev_hash);
    out.extend_from_slice(&payload_len.to_le_bytes());
    out.extend_from_slice(&rec.payload);
    out.extend_from_slice(&rec.seal_hash);
    Ok(out)
}

pub(crate) fn decode_tape_record(
    mac_key: &HmacKey,
    domain: &[u8],
    expected_seq: u64,
    bytes: &[u8],
) -> Result<TapeRecord, CustodyError> {
    if bytes.len() < 100 {
        return Err(CustodyError::IntegrityCorruption("truncated tape record"));
    }
    let seq = read_u64(&bytes[0..8])?;
    let valid_ts = read_u64(&bytes[8..16])?;
    let tx_ts = read_u64(&bytes[16..24])?;
    let prev_seq = read_u64(&bytes[24..32])?;
    let prev_hash: [u8; 32] = bytes[32..64]
        .try_into()
        .map_err(|_| CustodyError::IntegrityCorruption("invalid prev_hash width"))?;
    let payload_len = usize::try_from(read_u32(&bytes[64..68])?)
        .map_err(|_| CustodyError::Overflow)?;
    let payload_end = 68_usize
        .checked_add(payload_len)
        .ok_or(CustodyError::IntegrityCorruption("tape payload length overflow"))?;
    let total_len = payload_end
        .checked_add(32)
        .ok_or(CustodyError::IntegrityCorruption("tape record length overflow"))?;
    if bytes.len() != total_len {
        return Err(CustodyError::IntegrityCorruption("tape record length mismatch"));
    }
    if seq != expected_seq {
        return Err(CustodyError::IntegrityCorruption("tape sequence key mismatch"));
    }
    ensure_bitemporal(valid_ts, tx_ts)
        .map_err(|_| CustodyError::IntegrityCorruption("bitemporal invariant broken on disk"))?;

    let payload = &bytes[68..payload_end];
    let stored_hash: [u8; 32] = bytes[payload_end..total_len]
        .try_into()
        .map_err(|_| CustodyError::IntegrityCorruption("invalid seal_hash width"))?;
    let expected_hash =
        compute_tape_hash(mac_key, domain, seq, valid_ts, tx_ts, prev_seq, &prev_hash, payload)?;
    if !ct_eq(&stored_hash, &expected_hash) {
        return Err(CustodyError::IntegrityCorruption("tape HMAC seal mismatch"));
    }
    Ok(TapeRecord {
        seq,
        valid_ts,
        tx_ts,
        prev_seq,
        prev_hash,
        payload: payload.to_vec(),
        seal_hash: stored_hash,
    })
}

#[allow(clippy::too_many_arguments)]
fn compute_reopen_hash(
    mac_key: &HmacKey,
    seq: u64,
    valid_ts: u64,
    tx_ts: u64,
    escrow_deposit: u64,
    prior_control_seq: u64,
    prior_control_hash: &[u8; 32],
    prev_seq: u64,
    prev_hash: &[u8; 32],
    rationale: &[u8],
) -> Result<[u8; 32], CustodyError> {
    let r_len = u32::try_from(rationale.len()).map_err(|_| CustodyError::Overflow)?;
    mac_key.mac(
        &[
            DOMAIN_REOPEN,
            &seq.to_le_bytes(),
            &valid_ts.to_le_bytes(),
            &tx_ts.to_le_bytes(),
            &escrow_deposit.to_le_bytes(),
            &prior_control_seq.to_le_bytes(),
            prior_control_hash,
            &prev_seq.to_le_bytes(),
            prev_hash,
            &r_len.to_le_bytes(),
            rationale,
        ],
    )
}

#[allow(clippy::too_many_arguments)]
pub(crate) fn build_reopen_record(
    mac_key: &HmacKey,
    seq: u64,
    valid_ts: u64,
    tx_ts: u64,
    escrow_deposit: u64,
    prior_control_seq: u64,
    prior_control_hash: [u8; 32],
    prev_seq: u64,
    prev_hash: [u8; 32],
    rationale: &[u8],
) -> Result<CounterInductiveReopen, CustodyError> {
    let seal_hash = compute_reopen_hash(
        mac_key,
        seq,
        valid_ts,
        tx_ts,
        escrow_deposit,
        prior_control_seq,
        &prior_control_hash,
        prev_seq,
        &prev_hash,
        rationale,
    )?;
    Ok(CounterInductiveReopen {
        seq,
        valid_ts,
        tx_ts,
        escrow_deposit,
        prior_control_seq,
        prior_control_hash,
        prev_seq,
        prev_hash,
        rationale: rationale.to_vec(),
        seal_hash,
    })
}

pub(crate) fn encode_reopen_record(rec: &CounterInductiveReopen) -> Result<Vec<u8>, CustodyError> {
    let r_len = u32::try_from(rec.rationale.len()).map_err(|_| CustodyError::Overflow)?;
    let total_len = 116_usize
        .checked_add(rec.rationale.len())
        .and_then(|n| n.checked_add(32))
        .ok_or(CustodyError::Overflow)?;
    let mut out = Vec::with_capacity(total_len);
    out.extend_from_slice(&rec.seq.to_le_bytes());
    out.extend_from_slice(&rec.valid_ts.to_le_bytes());
    out.extend_from_slice(&rec.tx_ts.to_le_bytes());
    out.extend_from_slice(&rec.escrow_deposit.to_le_bytes());
    out.extend_from_slice(&rec.prior_control_seq.to_le_bytes());
    out.extend_from_slice(&rec.prior_control_hash);
    out.extend_from_slice(&rec.prev_seq.to_le_bytes());
    out.extend_from_slice(&rec.prev_hash);
    out.extend_from_slice(&r_len.to_le_bytes());
    out.extend_from_slice(&rec.rationale);
    out.extend_from_slice(&rec.seal_hash);
    Ok(out)
}

pub(crate) fn decode_reopen_record(
    mac_key: &HmacKey,
    expected_seq: u64,
    bytes: &[u8],
) -> Result<CounterInductiveReopen, CustodyError> {
    if bytes.len() < 148 {
        return Err(CustodyError::IntegrityCorruption("truncated reopen record"));
    }
    let seq = read_u64(&bytes[0..8])?;
    let valid_ts = read_u64(&bytes[8..16])?;
    let tx_ts = read_u64(&bytes[16..24])?;
    let escrow_deposit = read_u64(&bytes[24..32])?;
    let prior_control_seq = read_u64(&bytes[32..40])?;
    let prior_control_hash: [u8; 32] = bytes[40..72]
        .try_into()
        .map_err(|_| CustodyError::IntegrityCorruption("invalid prior_control_hash width"))?;
    let prev_seq = read_u64(&bytes[72..80])?;
    let prev_hash: [u8; 32] = bytes[80..112]
        .try_into()
        .map_err(|_| CustodyError::IntegrityCorruption("invalid reopen prev_hash width"))?;
    let r_len = usize::try_from(read_u32(&bytes[112..116])?)
        .map_err(|_| CustodyError::Overflow)?;
    let rationale_end = 116_usize
        .checked_add(r_len)
        .ok_or(CustodyError::IntegrityCorruption("reopen rationale length overflow"))?;
    let total_len = rationale_end
        .checked_add(32)
        .ok_or(CustodyError::IntegrityCorruption("reopen record length overflow"))?;
    if bytes.len() != total_len {
        return Err(CustodyError::IntegrityCorruption("reopen record length mismatch"));
    }
    if seq != expected_seq || escrow_deposit == 0 || prior_control_seq == 0 {
        return Err(CustodyError::IntegrityCorruption("invalid reopen invariants on disk"));
    }
    ensure_bitemporal(valid_ts, tx_ts)
        .map_err(|_| CustodyError::IntegrityCorruption("reopen bitemporal invariant broken"))?;
    let rationale = &bytes[116..rationale_end];
    let stored_hash: [u8; 32] = bytes[rationale_end..total_len]
        .try_into()
        .map_err(|_| CustodyError::IntegrityCorruption("invalid reopen seal_hash width"))?;
    let expected_hash = compute_reopen_hash(
        mac_key,
        seq,
        valid_ts,
        tx_ts,
        escrow_deposit,
        prior_control_seq,
        &prior_control_hash,
        prev_seq,
        &prev_hash,
        rationale,
    )?;
    if !ct_eq(&stored_hash, &expected_hash) {
        return Err(CustodyError::IntegrityCorruption("reopen HMAC seal mismatch"));
    }
    Ok(CounterInductiveReopen {
        seq,
        valid_ts,
        tx_ts,
        escrow_deposit,
        prior_control_seq,
        prior_control_hash,
        prev_seq,
        prev_hash,
        rationale: rationale.to_vec(),
        seal_hash: stored_hash,
    })
}

pub(crate) fn encode_heads(
    mac_key: &HmacKey,
    heads: &CustodyHeads,
) -> Result<[u8; 72], CustodyError> {
    let ca = heads.control_active_seq.to_le_bytes();
    let ct = heads.control_total_sealed.to_le_bytes();
    let wa = heads.contingency_active_seq.to_le_bytes();
    let wt = heads.contingency_total_sealed.to_le_bytes();
    let rt = heads.reopen_total.to_le_bytes();
    let tag = mac_key.mac(&[DOMAIN_META, &ca, &ct, &wa, &wt, &rt])?;

    let mut out = [0_u8; 72];
    out[0..8].copy_from_slice(&ca);
    out[8..16].copy_from_slice(&ct);
    out[16..24].copy_from_slice(&wa);
    out[24..32].copy_from_slice(&wt);
    out[32..40].copy_from_slice(&rt);
    out[40..72].copy_from_slice(&tag);
    Ok(out)
}

pub(crate) fn decode_heads(mac_key: &HmacKey, bytes: &[u8]) -> Result<CustodyHeads, CustodyError> {
    if bytes.len() != 72 {
        return Err(CustodyError::IntegrityCorruption("invalid metadata heads length"));
    }
    let heads = CustodyHeads {
        control_active_seq: read_u64(&bytes[0..8])?,
        control_total_sealed: read_u64(&bytes[8..16])?,
        contingency_active_seq: read_u64(&bytes[16..24])?,
        contingency_total_sealed: read_u64(&bytes[24..32])?,
        reopen_total: read_u64(&bytes[32..40])?,
    };
    let expected = encode_heads(mac_key, &heads)?;
    verify_hmac_suffix(bytes, &expected, "metadata heads HMAC mismatch")?;
    Ok(heads)
}

pub(crate) fn encode_snapshot(
    mac_key: &HmacKey,
    snap: &SnapshotRecord,
) -> Result<[u8; 120], CustodyError> {
    let sid = snap.snapshot_id.to_le_bytes();
    let cs = snap.control_head_seq.to_le_bytes();
    let ws = snap.contingency_head_seq.to_le_bytes();
    let tag = mac_key.mac(
        &[
            DOMAIN_SNAPSHOT,
            &sid,
            &cs,
            &snap.control_head_hash,
            &ws,
            &snap.contingency_head_hash,
        ],
    )?;

    let mut out = [0_u8; 120];
    out[0..8].copy_from_slice(&sid);
    out[8..16].copy_from_slice(&cs);
    out[16..48].copy_from_slice(&snap.control_head_hash);
    out[48..56].copy_from_slice(&ws);
    out[56..88].copy_from_slice(&snap.contingency_head_hash);
    out[88..120].copy_from_slice(&tag);
    Ok(out)
}

pub(crate) fn decode_snapshot(
    mac_key: &HmacKey,
    expected_id: u64,
    bytes: &[u8],
) -> Result<SnapshotRecord, CustodyError> {
    if bytes.len() != 120 {
        return Err(CustodyError::IntegrityCorruption("invalid snapshot length"));
    }
    let snapshot_id = read_u64(&bytes[0..8])?;
    if snapshot_id != expected_id {
        return Err(CustodyError::IntegrityCorruption("snapshot key mismatch"));
    }
    let snap = SnapshotRecord {
        snapshot_id,
        control_head_seq: read_u64(&bytes[8..16])?,
        control_head_hash: bytes[16..48]
            .try_into()
            .map_err(|_| CustodyError::IntegrityCorruption("snapshot hash width"))?,
        contingency_head_seq: read_u64(&bytes[48..56])?,
        contingency_head_hash: bytes[56..88]
            .try_into()
            .map_err(|_| CustodyError::IntegrityCorruption("snapshot hash width"))?,
    };
    let expected = encode_snapshot(mac_key, &snap)?;
    verify_hmac_suffix(bytes, &expected, "snapshot HMAC mismatch")?;
    Ok(snap)
}

fn read_u64(slice: &[u8]) -> Result<u64, CustodyError> {
    let arr: [u8; 8] = slice
        .try_into()
        .map_err(|_| CustodyError::IntegrityCorruption("malformed u64 field"))?;
    Ok(u64::from_le_bytes(arr))
}

fn read_u32(slice: &[u8]) -> Result<u32, CustodyError> {
    let arr: [u8; 4] = slice
        .try_into()
        .map_err(|_| CustodyError::IntegrityCorruption("malformed u32 field"))?;
    Ok(u32::from_le_bytes(arr))
}

fn read_i64(slice: &[u8]) -> Result<i64, CustodyError> {
    let arr: [u8; 8] = slice
        .try_into()
        .map_err(|_| CustodyError::IntegrityCorruption("malformed i64 field"))?;
    Ok(i64::from_le_bytes(arr))
}

/// Caller-supplied parameters for recording an external reception-basin non-export receipt (`T7`).
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub struct BasinAttestationInput {
    /// Unique 32-byte receipt identifier.
    pub receipt_id: [u8; 32],
    /// Monotonic trajectory step sequence bound by this receipt.
    pub step_seq: u64,
    /// External receiver/community verifying public key (`!= custodian_pk`).
    pub issuer_pk: [u8; 32],
    /// Whether Free, Prior, and Informed Consent (`FPIC`) / non-export consent holds.
    pub fpic_granted: bool,
    /// Zero status-discounting flag (`delta_status == 0`, required `true`).
    pub delta_status_zero: bool,
    /// Content digest of the target control envelope being attested.
    pub envelope_digest: [u8; 32],
    /// World validity timestamp (`valid_ts <= tx_ts`).
    pub valid_ts: u64,
    /// Ledger transaction timestamp (`expires_at_ts > tx_ts`).
    pub tx_ts: u64,
    /// Expiration timestamp after which `is_basin_attested` returns `false`.
    pub expires_at_ts: u64,
    /// Optional ex-post `theta_basin` reading in millionths (`-1` when ex ante).
    pub theta_basin_millionths: i64,
    /// External issuer's 64-byte Ed25519 signature bytes over the canonical signing preimage.
    pub issuer_sig: [u8; 64],
}

/// Decoded and `HMAC-SHA256`-verified reception-basin attestation record from [`crate::BASIN_RECEIPTS`].
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub struct BasinAttestationRecord {
    /// Unique 32-byte receipt identifier.
    pub receipt_id: [u8; 32],
    /// Trajectory step sequence bound by this receipt.
    pub step_seq: u64,
    /// Target custodian public key bound by this receipt (`!= issuer_pk`).
    pub custodian_pk: [u8; 32],
    /// External receiver/community public key (`!= custodian_pk`).
    pub issuer_pk: [u8; 32],
    /// Whether `FPIC` / non-export consent holds.
    pub fpic_granted: bool,
    /// Zero status-discounting flag (`true`).
    pub delta_status_zero: bool,
    /// Target control envelope digest.
    pub envelope_digest: [u8; 32],
    /// World validity timestamp.
    pub valid_ts: u64,
    /// Ledger transaction timestamp.
    pub tx_ts: u64,
    /// Receipt expiration timestamp.
    pub expires_at_ts: u64,
    /// Optional `theta_basin` reading in millionths (`-1` if unprovided ex ante).
    pub theta_basin_millionths: i64,
    /// External issuer's Ed25519 signature bytes.
    pub issuer_sig: [u8; 64],
    /// Domain-separated `RFC 2104 HMAC-SHA256` seal tag.
    pub seal_hash: [u8; 32],
}

/// Canonical 200-byte preimage signed by the external basin issuer
/// (`DOMAIN_BASIN_RECEIPT || custodian_pk || fields`).
#[must_use]
pub fn canonical_basin_signing_payload(
    custodian_pk: &[u8; 32],
    input: &BasinAttestationInput,
) -> [u8; 200] {
    let mut out = [0_u8; 200];
    out[0..30].copy_from_slice(DOMAIN_BASIN_RECEIPT);
    out[30..62].copy_from_slice(custodian_pk);
    out[62..94].copy_from_slice(&input.receipt_id);
    out[94..102].copy_from_slice(&input.step_seq.to_le_bytes());
    out[102..134].copy_from_slice(&input.issuer_pk);
    out[134] = u8::from(input.fpic_granted);
    out[135] = u8::from(input.delta_status_zero);
    out[136..168].copy_from_slice(&input.envelope_digest);
    out[168..176].copy_from_slice(&input.valid_ts.to_le_bytes());
    out[176..184].copy_from_slice(&input.tx_ts.to_le_bytes());
    out[184..192].copy_from_slice(&input.expires_at_ts.to_le_bytes());
    out[192..200].copy_from_slice(&input.theta_basin_millionths.to_le_bytes());
    out
}

pub(crate) fn build_basin_receipt(
    mac_key: &HmacKey,
    custodian_pk: &[u8; 32],
    input: &BasinAttestationInput,
) -> Result<BasinAttestationRecord, CustodyError> {
    let preimage = canonical_basin_signing_payload(custodian_pk, input);
    let seal_hash = mac_key.mac(&[&preimage, &input.issuer_sig])?;
    Ok(BasinAttestationRecord {
        receipt_id: input.receipt_id,
        step_seq: input.step_seq,
        custodian_pk: *custodian_pk,
        issuer_pk: input.issuer_pk,
        fpic_granted: input.fpic_granted,
        delta_status_zero: input.delta_status_zero,
        envelope_digest: input.envelope_digest,
        valid_ts: input.valid_ts,
        tx_ts: input.tx_ts,
        expires_at_ts: input.expires_at_ts,
        theta_basin_millionths: input.theta_basin_millionths,
        issuer_sig: input.issuer_sig,
        seal_hash,
    })
}

pub(crate) fn encode_basin_receipt(rec: &BasinAttestationRecord) -> [u8; 266] {
    let mut out = [0_u8; 266];
    out[0..32].copy_from_slice(&rec.receipt_id);
    out[32..40].copy_from_slice(&rec.step_seq.to_le_bytes());
    out[40..72].copy_from_slice(&rec.issuer_pk);
    out[72] = u8::from(rec.fpic_granted);
    out[73] = u8::from(rec.delta_status_zero);
    out[74..106].copy_from_slice(&rec.envelope_digest);
    out[106..114].copy_from_slice(&rec.valid_ts.to_le_bytes());
    out[114..122].copy_from_slice(&rec.tx_ts.to_le_bytes());
    out[122..130].copy_from_slice(&rec.expires_at_ts.to_le_bytes());
    out[130..138].copy_from_slice(&rec.theta_basin_millionths.to_le_bytes());
    out[138..202].copy_from_slice(&rec.issuer_sig);
    out[202..234].copy_from_slice(&rec.custodian_pk);
    out[234..266].copy_from_slice(&rec.seal_hash);
    out
}

pub(crate) fn decode_basin_receipt(
    mac_key: &HmacKey,
    expected_id: &[u8; 32],
    bytes: &[u8],
) -> Result<BasinAttestationRecord, CustodyError> {
    if bytes.len() != 266 {
        return Err(CustodyError::IntegrityCorruption("invalid basin receipt length"));
    }
    let receipt_id: [u8; 32] = bytes[0..32]
        .try_into()
        .map_err(|_| CustodyError::IntegrityCorruption("basin receipt_id width"))?;
    if &receipt_id != expected_id {
        return Err(CustodyError::IntegrityCorruption("basin receipt_id mismatch"));
    }
    let fpic_granted = match bytes[72] {
        0 => false,
        1 => true,
        _ => return Err(CustodyError::IntegrityCorruption("invalid basin fpic flag")),
    };
    let delta_status_zero = match bytes[73] {
        0 => false,
        1 => true,
        _ => return Err(CustodyError::IntegrityCorruption("invalid basin delta_status flag")),
    };
    let custodian_pk: [u8; 32] = bytes[202..234]
        .try_into()
        .map_err(|_| CustodyError::IntegrityCorruption("basin custodian_pk width"))?;
    let input = BasinAttestationInput {
        receipt_id,
        step_seq: read_u64(&bytes[32..40])?,
        issuer_pk: bytes[40..72]
            .try_into()
            .map_err(|_| CustodyError::IntegrityCorruption("basin issuer_pk width"))?,
        fpic_granted,
        delta_status_zero,
        envelope_digest: bytes[74..106]
            .try_into()
            .map_err(|_| CustodyError::IntegrityCorruption("basin envelope_digest width"))?,
        valid_ts: read_u64(&bytes[106..114])?,
        tx_ts: read_u64(&bytes[114..122])?,
        expires_at_ts: read_u64(&bytes[122..130])?,
        theta_basin_millionths: read_i64(&bytes[130..138])?,
        issuer_sig: bytes[138..202]
            .try_into()
            .map_err(|_| CustodyError::IntegrityCorruption("basin issuer_sig width"))?,
    };
    if input.issuer_pk == custodian_pk {
        return Err(CustodyError::IntegrityCorruption(
            "basin receipt self-attestation detected on disk",
        ));
    }
    ensure_bitemporal(input.valid_ts, input.tx_ts)
        .map_err(|_| CustodyError::IntegrityCorruption("basin receipt bitemporal invariant broken"))?;
    if input.expires_at_ts <= input.tx_ts || !input.delta_status_zero {
        return Err(CustodyError::IntegrityCorruption("basin receipt invariant broken on disk"));
    }
    let expected = build_basin_receipt(mac_key, &custodian_pk, &input)?;
    let stored_hash: [u8; 32] = bytes[234..266]
        .try_into()
        .map_err(|_| CustodyError::IntegrityCorruption("basin seal_hash width"))?;
    if !ct_eq(&stored_hash, &expected.seal_hash) {
        return Err(CustodyError::IntegrityCorruption("basin receipt HMAC mismatch"));
    }
    Ok(BasinAttestationRecord {
        seal_hash: stored_hash,
        ..expected
    })
}

/// Verified frontline contestation payload submitted to [`crate::CONTESTATIONS`].
#[derive(Clone, PartialEq, Eq, Debug)]
pub struct ContestationLogInput {
    /// Signing frontline observer/custodian public key.
    pub issuer_pk: [u8; 32],
    /// Epoch in which the contestation is filed.
    pub epoch: u64,
    /// `HMAC-SHA256` seal tag of the contested record or directive.
    pub target_seal_hash: [u8; 32],
    /// Zero status-discounting guarantee (`true` required).
    pub delta_status_zero: bool,
    /// Non-empty contestation statement bytes.
    pub statement: Vec<u8>,
    /// Ed25519 signature verified by the host caller ahead of persistence.
    pub signature: [u8; 64],
}

/// Persisted and `HMAC-SHA256`-authenticated contestation entry in [`crate::CONTESTATIONS`].
#[derive(Clone, PartialEq, Eq, Debug)]
pub struct ContestationLogRecord {
    /// Monotonic 1-based sequence number in `CONTESTATIONS`.
    pub seq: u64,
    /// Predecessor contestation HMAC seal digest (`[0; 32]` for `seq == 1`).
    pub prev_hash: [u8; 32],
    /// Signing frontline observer/custodian public key.
    pub issuer_pk: [u8; 32],
    /// Epoch in which the contestation is filed.
    pub epoch: u64,
    /// Contested record seal tag.
    pub target_seal_hash: [u8; 32],
    /// Zero status-discounting guarantee (`true`).
    pub delta_status_zero: bool,
    /// Contestation statement bytes.
    pub statement: Vec<u8>,
    /// Issuer Ed25519 signature bytes.
    pub signature: [u8; 64],
    /// Domain-separated `RFC 2104 HMAC-SHA256` storage seal tag.
    pub seal_hash: [u8; 32],
}

impl ContestationLogRecord {
    /// Keyless canonical `SHA-256` content commitment across `prev_hash`, all contestation
    /// fields, and worker signature (excluding local `mac_key` HMAC) for external multi-custody &
    /// worker receipts (`F1` chain binding).
    pub fn content_sha256(&self) -> Result<[u8; 32], CustodyError> {
        let stmt_len = u32::try_from(self.statement.len()).map_err(|_| CustodyError::Overflow)?;
        sha256_parts(&[
            DOMAIN_CONTESTATION_CONTENT_SHA256,
            &self.seq.to_le_bytes(),
            &self.prev_hash,
            &self.issuer_pk,
            &self.epoch.to_le_bytes(),
            &self.target_seal_hash,
            &[u8::from(self.delta_status_zero)],
            &stmt_len.to_le_bytes(),
            &self.statement,
            &self.signature,
        ])
    }
}

/// Keyless canonical `SHA-256` submission identity digest for deduplicating signed contestations
/// across `(issuer_pk, epoch, target_seal_hash, delta_status_zero, statement, signature)`.
pub fn contestation_submission_digest(input: &ContestationLogInput) -> Result<[u8; 32], CustodyError> {
    if !input.delta_status_zero || input.statement.is_empty() {
        return Err(CustodyError::IntegrityCorruption(
            "contestation requires delta_status_zero == true and non-empty statement",
        ));
    }
    let stmt_len = u32::try_from(input.statement.len()).map_err(|_| CustodyError::Overflow)?;
    sha256_parts(&[
        DOMAIN_CONTESTATION_DIGEST,
        &input.issuer_pk,
        &input.epoch.to_le_bytes(),
        &input.target_seal_hash,
        &[u8::from(input.delta_status_zero)],
        &stmt_len.to_le_bytes(),
        &input.statement,
        &input.signature,
    ])
}

pub(crate) fn build_contestation_record(
    mac_key: &HmacKey,
    seq: u64,
    prev_hash: [u8; 32],
    input: &ContestationLogInput,
) -> Result<ContestationLogRecord, CustodyError> {
    if !input.delta_status_zero || input.statement.is_empty() {
        return Err(CustodyError::IntegrityCorruption(
            "contestation requires delta_status_zero == true and non-empty statement",
        ));
    }
    if seq == 1 && !ct_eq(&prev_hash, &[0_u8; 32]) {
        return Err(CustodyError::IntegrityCorruption(
            "genesis contestation prev_hash must be zero",
        ));
    }
    let stmt_len = u32::try_from(input.statement.len()).map_err(|_| CustodyError::Overflow)?;
    let seal_hash = mac_key.mac(&[
        DOMAIN_CONTESTATION_LOG,
        &seq.to_le_bytes(),
        &prev_hash,
        &input.issuer_pk,
        &input.epoch.to_le_bytes(),
        &input.target_seal_hash,
        &[u8::from(input.delta_status_zero)],
        &input.signature,
        &stmt_len.to_le_bytes(),
        &input.statement,
    ])?;
    Ok(ContestationLogRecord {
        seq,
        prev_hash,
        issuer_pk: input.issuer_pk,
        epoch: input.epoch,
        target_seal_hash: input.target_seal_hash,
        delta_status_zero: input.delta_status_zero,
        statement: input.statement.clone(),
        signature: input.signature,
        seal_hash,
    })
}

pub(crate) fn encode_contestation_record(rec: &ContestationLogRecord) -> Result<Vec<u8>, CustodyError> {
    let stmt_len = u32::try_from(rec.statement.len()).map_err(|_| CustodyError::Overflow)?;
    let total_len = 181_usize
        .checked_add(rec.statement.len())
        .and_then(|n| n.checked_add(32))
        .ok_or(CustodyError::Overflow)?;
    let mut out = Vec::with_capacity(total_len);
    out.extend_from_slice(&rec.seq.to_le_bytes());
    out.extend_from_slice(&rec.prev_hash);
    out.extend_from_slice(&rec.issuer_pk);
    out.extend_from_slice(&rec.epoch.to_le_bytes());
    out.extend_from_slice(&rec.target_seal_hash);
    out.push(u8::from(rec.delta_status_zero));
    out.extend_from_slice(&rec.signature);
    out.extend_from_slice(&stmt_len.to_le_bytes());
    out.extend_from_slice(&rec.statement);
    out.extend_from_slice(&rec.seal_hash);
    Ok(out)
}

pub(crate) fn decode_contestation_record(
    mac_key: &HmacKey,
    expected_seq: u64,
    bytes: &[u8],
) -> Result<ContestationLogRecord, CustodyError> {
    if bytes.len() < 214 {
        return Err(CustodyError::IntegrityCorruption("truncated contestation record"));
    }
    let seq = read_u64(&bytes[0..8])?;
    if seq != expected_seq {
        return Err(CustodyError::IntegrityCorruption("contestation seq mismatch"));
    }
    let prev_hash: [u8; 32] = bytes[8..40]
        .try_into()
        .map_err(|_| CustodyError::IntegrityCorruption("contestation prev_hash width"))?;
    let issuer_pk: [u8; 32] = bytes[40..72]
        .try_into()
        .map_err(|_| CustodyError::IntegrityCorruption("contestation issuer_pk width"))?;
    let epoch = read_u64(&bytes[72..80])?;
    let target_seal_hash: [u8; 32] = bytes[80..112]
        .try_into()
        .map_err(|_| CustodyError::IntegrityCorruption("contestation target_seal_hash width"))?;
    let delta_status_zero = bytes[112] == 1;
    if !delta_status_zero {
        return Err(CustodyError::IntegrityCorruption("invalid contestation delta_status_zero"));
    }
    let signature: [u8; 64] = bytes[113..177]
        .try_into()
        .map_err(|_| CustodyError::IntegrityCorruption("contestation signature width"))?;
    let stmt_len = usize::try_from(read_u32(&bytes[177..181])?).map_err(|_| CustodyError::Overflow)?;
    if stmt_len == 0 {
        return Err(CustodyError::IntegrityCorruption("empty contestation statement"));
    }
    let stmt_end = 181_usize.checked_add(stmt_len).ok_or(CustodyError::Overflow)?;
    let expected_total = stmt_end.checked_add(32).ok_or(CustodyError::Overflow)?;
    if bytes.len() != expected_total {
        return Err(CustodyError::IntegrityCorruption("contestation record length mismatch"));
    }
    let statement = bytes[181..stmt_end].to_vec();
    let stored_hash: [u8; 32] = bytes[stmt_end..expected_total]
        .try_into()
        .map_err(|_| CustodyError::IntegrityCorruption("contestation seal_hash width"))?;
    let expected = build_contestation_record(
        mac_key,
        seq,
        prev_hash,
        &ContestationLogInput {
            issuer_pk,
            epoch,
            target_seal_hash,
            delta_status_zero,
            statement,
            signature,
        },
    )?;
    if !ct_eq(&stored_hash, &expected.seal_hash) {
        return Err(CustodyError::IntegrityCorruption("contestation HMAC mismatch"));
    }
    Ok(ContestationLogRecord {
        seal_hash: stored_hash,
        ..expected
    })
}
