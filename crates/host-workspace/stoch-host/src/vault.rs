//! Temporal Vault external multi-custody checkpointing, external timestamp anchoring (`TSA`),
//! quorum-authorized `R0` rollback, and offline-verifiable worker countersigned receipts (`Ch. 40 §5`).
//!
//! Pairs the local host `redb` + `RFC 2104 HMAC-SHA256` custody store (`stoch-custody`) with
//! asymmetric `Ed25519` quorum commitments over keyless `SHA-256` record digests so neither a
//! host `mac_key` holder nor the operational custodian can silently rewrite history, drop
//! frontline contestations, roll back `R0` heads unilaterally, or forge timestamped receipts.

use std::collections::BTreeSet;

use ed25519_dalek::{Signature, VerifyingKey};
use stoch_custody::{canonical_envelope_digest, CustodyHeads, CustodyLedger};

use crate::HostError;

const DOMAIN_VAULT_TSA_V1: &[u8] = b"stoch-host/vault-tsa-anchor/v1";
const DOMAIN_VAULT_CHECKPOINT_V1: &[u8] = b"stoch-host/vault-checkpoint/v1";
const DOMAIN_VAULT_CHECKPOINT_BODY_V1: &[u8] = b"stoch-host/vault-checkpoint-body/v1";
const DOMAIN_VAULT_ROLLBACK_V1: &[u8] = b"stoch-host/vault-rollback/v1";
const DOMAIN_VAULT_RECEIPT_V1: &[u8] = b"stoch-host/vault-worker-receipt/v1";
const DOMAIN_VAULT_RECEIPT_BODY_V1: &[u8] = b"stoch-host/vault-worker-receipt-body/v1";
const DOMAIN_VAULT_CUMULATIVE_CONTROL_V1: &[u8] = b"stoch-host/vault-cum-control/v1";
const DOMAIN_VAULT_CUMULATIVE_CONTINGENCY_V1: &[u8] = b"stoch-host/vault-cum-contingency/v1";
const DOMAIN_VAULT_CUMULATIVE_CONTESTATION_V1: &[u8] = b"stoch-host/vault-cum-contestation/v1";

fn fold_cumulative_digest(
    domain: &[u8],
    acc: [u8; 32],
    seq: u64,
    content_sha256: [u8; 32],
) -> Result<[u8; 32], HostError> {
    let mut buf = Vec::with_capacity(domain.len() + 72);
    buf.extend_from_slice(domain);
    buf.extend_from_slice(&acc);
    buf.extend_from_slice(&seq.to_le_bytes());
    buf.extend_from_slice(&content_sha256);
    Ok(canonical_envelope_digest(&buf)?)
}

fn verify_checkpoints_single_pass(
    checkpoints: &[MultiCustodyCheckpoint],
    ledger: &CustodyLedger,
) -> Result<(), HostError> {
    if checkpoints.is_empty() {
        return Ok(());
    }
    ledger.verify_full_chain()?;
    let heads = ledger.heads()?;
    let contestation_total = ledger.contestation_total()?;
    let mut max_ctrl = 0_u64;
    let mut max_cont = 0_u64;
    let mut max_cst = 0_u64;
    for cp in checkpoints {
        if heads.control_total_sealed < cp.control_total_sealed
            || heads.contingency_total_sealed < cp.contingency_total_sealed
            || contestation_total < cp.contestation_total
        {
            return Err(HostError::LeaseViolation(
                "CustodyLedger truncated below externally anchored MultiCustodyCheckpoint",
            ));
        }
        max_ctrl = max_ctrl.max(cp.control_total_sealed);
        max_cont = max_cont.max(cp.contingency_total_sealed);
        max_cst = max_cst.max(cp.contestation_total);
    }

    let mut ctrl_targets: std::collections::BTreeMap<u64, Vec<[u8; 32]>> =
        std::collections::BTreeMap::new();
    let mut cont_targets: std::collections::BTreeMap<u64, Vec<[u8; 32]>> =
        std::collections::BTreeMap::new();
    let mut cst_targets: std::collections::BTreeMap<u64, Vec<[u8; 32]>> =
        std::collections::BTreeMap::new();
    for cp in checkpoints {
        if cp.control_total_sealed == 0 && cp.control_tip_sha256 != [0_u8; 32] {
            return Err(HostError::LeaseViolation(
                "CONTROL_TAPE diverges from anchored MultiCustodyCheckpoint SHA-256",
            ));
        }
        if cp.control_total_sealed > 0 {
            ctrl_targets
                .entry(cp.control_total_sealed)
                .or_default()
                .push(cp.control_tip_sha256);
        }
        if cp.contingency_total_sealed == 0 && cp.contingency_tip_sha256 != [0_u8; 32] {
            return Err(HostError::LeaseViolation(
                "CONTINGENCY_TAPE diverges from anchored MultiCustodyCheckpoint SHA-256",
            ));
        }
        if cp.contingency_total_sealed > 0 {
            cont_targets
                .entry(cp.contingency_total_sealed)
                .or_default()
                .push(cp.contingency_tip_sha256);
        }
        if cp.contestation_total == 0 && cp.contestation_tip_sha256 != [0_u8; 32] {
            return Err(HostError::LeaseViolation(
                "CONTESTATIONS diverges from anchored MultiCustodyCheckpoint SHA-256",
            ));
        }
        if cp.contestation_total > 0 {
            cst_targets
                .entry(cp.contestation_total)
                .or_default()
                .push(cp.contestation_tip_sha256);
        }
    }

    let mut acc = [0_u8; 32];
    for seq in 1..=max_ctrl {
        let digest = ledger.read_control(seq)?.content_sha256()?;
        acc = fold_cumulative_digest(DOMAIN_VAULT_CUMULATIVE_CONTROL_V1, acc, seq, digest)?;
        if let Some(expected_list) = ctrl_targets.get(&seq) {
            if expected_list.iter().any(|exp| *exp != acc) {
                return Err(HostError::LeaseViolation(
                    "CONTROL_TAPE diverges from anchored MultiCustodyCheckpoint SHA-256",
                ));
            }
        }
    }
    let mut acc = [0_u8; 32];
    for seq in 1..=max_cont {
        let digest = ledger.read_contingency(seq)?.content_sha256()?;
        acc = fold_cumulative_digest(DOMAIN_VAULT_CUMULATIVE_CONTINGENCY_V1, acc, seq, digest)?;
        if let Some(expected_list) = cont_targets.get(&seq) {
            if expected_list.iter().any(|exp| *exp != acc) {
                return Err(HostError::LeaseViolation(
                    "CONTINGENCY_TAPE diverges from anchored MultiCustodyCheckpoint SHA-256",
                ));
            }
        }
    }
    let mut acc = [0_u8; 32];
    for seq in 1..=max_cst {
        let digest = ledger.read_contestation(seq)?.content_sha256()?;
        acc = fold_cumulative_digest(DOMAIN_VAULT_CUMULATIVE_CONTESTATION_V1, acc, seq, digest)?;
        if let Some(expected_list) = cst_targets.get(&seq) {
            if expected_list.iter().any(|exp| *exp != acc) {
                return Err(HostError::LeaseViolation(
                    "CONTESTATIONS diverges from anchored MultiCustodyCheckpoint SHA-256",
                ));
            }
        }
    }
    Ok(())
}

/// Returns `true` when a persisted `CONTINGENCY_TAPE` payload is a multi-custody vault record
/// (`DOMAIN_VAULT_CHECKPOINT_V1` or `DOMAIN_VAULT_ROLLBACK_V1`) belonging to `custodian_pk` (`F4`).
#[must_use]
pub fn is_vault_record_for(custodian_pk: &[u8; 32], payload: &[u8]) -> bool {
    [DOMAIN_VAULT_CHECKPOINT_V1, DOMAIN_VAULT_ROLLBACK_V1]
        .iter()
        .any(|prefix| {
            payload.len() >= prefix.len() + 32
                && payload.starts_with(prefix)
                && &payload[prefix.len()..prefix.len() + 32] == custodian_pk
        })
}

/// Record kind constant for [`CONTROL_TAPE`](stoch_custody::CONTROL_TAPE) worker receipts.
pub const VAULT_RECORD_KIND_CONTROL: u8 = 1;
/// Record kind constant for [`CONTINGENCY_TAPE`](stoch_custody::CONTINGENCY_TAPE) worker receipts.
pub const VAULT_RECORD_KIND_CONTINGENCY: u8 = 2;
/// Record kind constant for [`CONTESTATIONS`](stoch_custody::CONTESTATIONS) worker receipts.
pub const VAULT_RECORD_KIND_CONTESTATION: u8 = 3;

/// Summary of current local ledger sequence counts and keyless `SHA-256` tip commitments.
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub struct LedgerTipSnapshot {
    /// Total immutable records on `CONTROL_TAPE`.
    pub control_total_sealed: u64,
    /// Keyless `SHA-256` commitment of `CONTROL_TAPE` at `control_total_sealed` (`[0; 32]` if `0`).
    pub control_tip_sha256: [u8; 32],
    /// Total immutable records on `CONTINGENCY_TAPE`.
    pub contingency_total_sealed: u64,
    /// Keyless `SHA-256` commitment of `CONTINGENCY_TAPE` at `contingency_total_sealed` (`[0; 32]` if `0`).
    pub contingency_tip_sha256: [u8; 32],
    /// Total immutable records in `CONTESTATIONS`.
    pub contestation_total: u64,
    /// Keyless `SHA-256` commitment of `CONTESTATIONS` at `contestation_total` (`[0; 32]` if `0`).
    pub contestation_tip_sha256: [u8; 32],
}

/// Fail-closed multi-custody policy enforcing strict separation between local custodian,
/// independent external custodian quorum, and external timestamp authority (`Ch. 40 §3, §5`).
#[derive(Clone, PartialEq, Eq, Debug)]
pub struct ExternalCustodyPolicy {
    custodian_pk: [u8; 32],
    external_custodians: BTreeSet<[u8; 32]>,
    tsa_pk: [u8; 32],
    quorum_threshold: usize,
}

impl ExternalCustodyPolicy {
    /// Constructs a validated policy enforcing valid Ed25519 keys, `quorum_threshold >= 2`,
    /// `external_custodians.len() >= quorum_threshold`, and pairwise disjointness between
    /// `custodian_pk`, `tsa_pk`, and all `external_custodians`.
    pub fn new(
        custodian_pk: [u8; 32],
        external_custodians: BTreeSet<[u8; 32]>,
        tsa_pk: [u8; 32],
        quorum_threshold: usize,
    ) -> Result<Self, HostError> {
        if quorum_threshold < 2 {
            return Err(HostError::LeaseViolation(
                "ExternalCustodyPolicy requires quorum_threshold >= 2",
            ));
        }
        if external_custodians.len() < quorum_threshold {
            return Err(HostError::LeaseViolation(
                "ExternalCustodyPolicy requires external_custodians >= quorum_threshold",
            ));
        }
        if VerifyingKey::from_bytes(&custodian_pk).is_err()
            || VerifyingKey::from_bytes(&tsa_pk).is_err()
        {
            return Err(HostError::MalformedSignature);
        }
        if tsa_pk == custodian_pk
            || external_custodians.contains(&custodian_pk)
            || external_custodians.contains(&tsa_pk)
        {
            return Err(HostError::LeaseViolation(
                "ExternalCustodyPolicy requires disjoint custodian_pk, tsa_pk, and external_custodians",
            ));
        }
        for pk in &external_custodians {
            if VerifyingKey::from_bytes(pk).is_err() {
                return Err(HostError::MalformedSignature);
            }
        }
        Ok(Self {
            custodian_pk,
            external_custodians,
            tsa_pk,
            quorum_threshold,
        })
    }

    /// Operational local custodian verifying key.
    #[must_use]
    pub const fn custodian_pk(&self) -> [u8; 32] {
        self.custodian_pk
    }

    /// Independent external multi-custody verifying keys.
    #[must_use]
    pub const fn external_custodians(&self) -> &BTreeSet<[u8; 32]> {
        &self.external_custodians
    }

    /// External timestamp authority (`TSA`) verifying key.
    #[must_use]
    pub const fn tsa_pk(&self) -> [u8; 32] {
        self.tsa_pk
    }

    /// Minimum distinct external custodian signatures required (`>= 2`).
    #[must_use]
    pub const fn quorum_threshold(&self) -> usize {
        self.quorum_threshold
    }
}

/// Independent external timestamp authority attestation over an anchored commitment digest.
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub struct ExternalTimestampAnchor {
    /// Verifying key of the external TSA.
    pub tsa_pk: [u8; 32],
    /// Anchored commitment digest (`SHA-256`).
    pub anchored_digest: [u8; 32],
    /// External timestamp issued by the TSA in UNIX seconds.
    pub tsa_ts: u64,
    /// Ed25519 signature by `tsa_pk` over [`Self::signing_message`].
    pub tsa_sig: [u8; 64],
}

impl ExternalTimestampAnchor {
    /// Canonical domain-separated message signed by `tsa_pk`.
    #[must_use]
    pub fn signing_message(
        custodian_pk: &[u8; 32],
        anchored_digest: &[u8; 32],
        tsa_ts: u64,
    ) -> Vec<u8> {
        let mut msg = Vec::with_capacity(DOMAIN_VAULT_TSA_V1.len() + 72);
        msg.extend_from_slice(DOMAIN_VAULT_TSA_V1);
        msg.extend_from_slice(custodian_pk);
        msg.extend_from_slice(anchored_digest);
        msg.extend_from_slice(&tsa_ts.to_le_bytes());
        msg
    }

    /// Verifies TSA key identity, digest binding, and strict Ed25519 signature.
    pub fn verify_tsa_anchor(
        &self,
        policy: &ExternalCustodyPolicy,
        expected_digest: &[u8; 32],
    ) -> Result<(), HostError> {
        if self.tsa_pk != policy.tsa_pk {
            return Err(HostError::LeaseViolation(
                "ExternalTimestampAnchor tsa_pk mismatch against ExternalCustodyPolicy",
            ));
        }
        if &self.anchored_digest != expected_digest {
            return Err(HostError::LeaseViolation(
                "ExternalTimestampAnchor digest mismatch",
            ));
        }
        let vk = VerifyingKey::from_bytes(&self.tsa_pk).map_err(|_| HostError::MalformedSignature)?;
        let msg = Self::signing_message(&policy.custodian_pk, expected_digest, self.tsa_ts);
        vk.verify_strict(&msg, &Signature::from_bytes(&self.tsa_sig))
            .map_err(|_| HostError::MalformedSignature)
    }
}

fn verify_external_custodian_quorum(
    policy: &ExternalCustodyPolicy,
    msg: &[u8],
    sigs: &[([u8; 32], [u8; 64])],
) -> Result<(), HostError> {
    let mut seen = BTreeSet::new();
    for (signer_pk, sig_bytes) in sigs {
        if *signer_pk == policy.custodian_pk
            || *signer_pk == policy.tsa_pk
            || !policy.external_custodians.contains(signer_pk)
        {
            return Err(HostError::LeaseViolation(
                "signature key not in ExternalCustodyPolicy.external_custodians",
            ));
        }
        if !seen.insert(*signer_pk) {
            return Err(HostError::LeaseViolation(
                "duplicate external custodian signer key rejected",
            ));
        }
        let vk = VerifyingKey::from_bytes(signer_pk).map_err(|_| HostError::MalformedSignature)?;
        vk.verify_strict(msg, &Signature::from_bytes(sig_bytes))
            .map_err(|_| HostError::MalformedSignature)?;
    }
    if seen.len() < policy.quorum_threshold {
        return Err(HostError::LeaseViolation(
            "insufficient external multi-custody quorum signatures",
        ));
    }
    Ok(())
}

/// Externally TSA-stamped and quorum-signed ledger checkpoint tying keyless `SHA-256` tip
/// commitments across `CONTROL_TAPE`, `CONTINGENCY_TAPE`, and `CONTESTATIONS`.
#[derive(Clone, PartialEq, Eq, Debug)]
pub struct MultiCustodyCheckpoint {
    /// Operational custodian identity being anchored.
    pub custodian_pk: [u8; 32],
    /// Monotonic 1-based checkpoint sequence number.
    pub checkpoint_seq: u64,
    /// `CONTROL_TAPE` total sealed count covered by this checkpoint.
    pub control_total_sealed: u64,
    /// Keyless `SHA-256` digest of `CONTROL_TAPE` at `control_total_sealed`.
    pub control_tip_sha256: [u8; 32],
    /// `CONTINGENCY_TAPE` total sealed count covered by this checkpoint.
    pub contingency_total_sealed: u64,
    /// Keyless `SHA-256` digest of `CONTINGENCY_TAPE` at `contingency_total_sealed`.
    pub contingency_tip_sha256: [u8; 32],
    /// `CONTESTATIONS` total record count covered by this checkpoint.
    pub contestation_total: u64,
    /// Keyless `SHA-256` digest of `CONTESTATIONS` at `contestation_total`.
    pub contestation_tip_sha256: [u8; 32],
    /// External TSA anchor over [`Self::body_digest`].
    pub tsa_anchor: ExternalTimestampAnchor,
    /// Distinct external custodian Ed25519 signatures over [`Self::signing_message`].
    pub custodian_sigs: Vec<([u8; 32], [u8; 64])>,
}

impl MultiCustodyCheckpoint {
    /// Computes canonical `SHA-256` body commitment anchored by the external TSA.
    pub fn body_digest(&self) -> Result<[u8; 32], HostError> {
        let mut buf = Vec::with_capacity(DOMAIN_VAULT_CHECKPOINT_BODY_V1.len() + 160);
        buf.extend_from_slice(DOMAIN_VAULT_CHECKPOINT_BODY_V1);
        buf.extend_from_slice(&self.custodian_pk);
        buf.extend_from_slice(&self.checkpoint_seq.to_le_bytes());
        buf.extend_from_slice(&self.control_total_sealed.to_le_bytes());
        buf.extend_from_slice(&self.control_tip_sha256);
        buf.extend_from_slice(&self.contingency_total_sealed.to_le_bytes());
        buf.extend_from_slice(&self.contingency_tip_sha256);
        buf.extend_from_slice(&self.contestation_total.to_le_bytes());
        buf.extend_from_slice(&self.contestation_tip_sha256);
        Ok(canonical_envelope_digest(&buf)?)
    }

    /// Canonical message signed by each external custodian quorum member.
    #[must_use]
    pub fn signing_message(&self) -> Vec<u8> {
        let mut buf = Vec::with_capacity(DOMAIN_VAULT_CHECKPOINT_V1.len() + 296);
        buf.extend_from_slice(DOMAIN_VAULT_CHECKPOINT_V1);
        buf.extend_from_slice(&self.custodian_pk);
        buf.extend_from_slice(&self.checkpoint_seq.to_le_bytes());
        buf.extend_from_slice(&self.control_total_sealed.to_le_bytes());
        buf.extend_from_slice(&self.control_tip_sha256);
        buf.extend_from_slice(&self.contingency_total_sealed.to_le_bytes());
        buf.extend_from_slice(&self.contingency_tip_sha256);
        buf.extend_from_slice(&self.contestation_total.to_le_bytes());
        buf.extend_from_slice(&self.contestation_tip_sha256);
        buf.extend_from_slice(&self.tsa_anchor.tsa_pk);
        buf.extend_from_slice(&self.tsa_anchor.anchored_digest);
        buf.extend_from_slice(&self.tsa_anchor.tsa_ts.to_le_bytes());
        buf.extend_from_slice(&self.tsa_anchor.tsa_sig);
        buf
    }

    /// Verifies custodian binding, external TSA signature over `body_digest`, and external
    /// multi-custody quorum signatures completely offline (no `mac_key` required).
    pub fn verify(&self, policy: &ExternalCustodyPolicy) -> Result<(), HostError> {
        if self.custodian_pk != policy.custodian_pk {
            return Err(HostError::LeaseViolation(
                "MultiCustodyCheckpoint custodian_pk mismatch",
            ));
        }
        if self.checkpoint_seq == 0 {
            return Err(HostError::LeaseViolation(
                "MultiCustodyCheckpoint requires checkpoint_seq >= 1",
            ));
        }
        let digest = self.body_digest()?;
        self.tsa_anchor.verify_tsa_anchor(policy, &digest)?;
        let msg = self.signing_message();
        verify_external_custodian_quorum(policy, &msg, &self.custodian_sigs)
    }

    fn encode_record(&self) -> Result<Vec<u8>, HostError> {
        let count_u32 = u32::try_from(self.custodian_sigs.len())
            .map_err(|_| HostError::InvalidConfiguration("checkpoint custodian_sigs overflow"))?;
        let base = self.signing_message();
        let mut out = Vec::with_capacity(base.len() + 4 + self.custodian_sigs.len() * 96);
        out.extend_from_slice(&base);
        out.extend_from_slice(&count_u32.to_le_bytes());
        for (pk, sig) in &self.custodian_sigs {
            out.extend_from_slice(pk);
            out.extend_from_slice(sig);
        }
        Ok(out)
    }

    fn decode_record(bytes: &[u8]) -> Result<Self, HostError> {
        let header_len = DOMAIN_VAULT_CHECKPOINT_V1.len() + 296;
        if bytes.len() < header_len + 4 || !bytes.starts_with(DOMAIN_VAULT_CHECKPOINT_V1) {
            return Err(HostError::InvalidConfiguration(
                "corrupt MultiCustodyCheckpoint record in CONTINGENCY_TAPE",
            ));
        }
        let off = DOMAIN_VAULT_CHECKPOINT_V1.len();
        let custodian_pk: [u8; 32] = bytes[off..off + 32]
            .try_into()
            .map_err(|_| HostError::InvalidConfiguration("corrupt checkpoint custodian"))?;
        let checkpoint_seq = u64::from_le_bytes(
            bytes[off + 32..off + 40]
                .try_into()
                .map_err(|_| HostError::InvalidConfiguration("corrupt checkpoint seq"))?,
        );
        let control_total_sealed = u64::from_le_bytes(
            bytes[off + 40..off + 48]
                .try_into()
                .map_err(|_| HostError::InvalidConfiguration("corrupt checkpoint ctrl_total"))?,
        );
        let control_tip_sha256: [u8; 32] = bytes[off + 48..off + 80]
            .try_into()
            .map_err(|_| HostError::InvalidConfiguration("corrupt checkpoint ctrl_sha"))?;
        let contingency_total_sealed = u64::from_le_bytes(
            bytes[off + 80..off + 88]
                .try_into()
                .map_err(|_| HostError::InvalidConfiguration("corrupt checkpoint cont_total"))?,
        );
        let contingency_tip_sha256: [u8; 32] = bytes[off + 88..off + 120]
            .try_into()
            .map_err(|_| HostError::InvalidConfiguration("corrupt checkpoint cont_sha"))?;
        let contestation_total = u64::from_le_bytes(
            bytes[off + 120..off + 128]
                .try_into()
                .map_err(|_| HostError::InvalidConfiguration("corrupt checkpoint cst_total"))?,
        );
        let contestation_tip_sha256: [u8; 32] = bytes[off + 128..off + 160]
            .try_into()
            .map_err(|_| HostError::InvalidConfiguration("corrupt checkpoint cst_sha"))?;
        let tsa_pk: [u8; 32] = bytes[off + 160..off + 192]
            .try_into()
            .map_err(|_| HostError::InvalidConfiguration("corrupt checkpoint tsa_pk"))?;
        let anchored_digest: [u8; 32] = bytes[off + 192..off + 224]
            .try_into()
            .map_err(|_| HostError::InvalidConfiguration("corrupt checkpoint tsa digest"))?;
        let tsa_ts = u64::from_le_bytes(
            bytes[off + 224..off + 232]
                .try_into()
                .map_err(|_| HostError::InvalidConfiguration("corrupt checkpoint tsa_ts"))?,
        );
        let tsa_sig: [u8; 64] = bytes[off + 232..off + 296]
            .try_into()
            .map_err(|_| HostError::InvalidConfiguration("corrupt checkpoint tsa_sig"))?;
        let sig_count = usize::try_from(u32::from_le_bytes(
            bytes[header_len..header_len + 4]
                .try_into()
                .map_err(|_| HostError::InvalidConfiguration("corrupt checkpoint sig count"))?,
        ))
        .map_err(|_| HostError::InvalidConfiguration("checkpoint sig count cast"))?;
        let expected_len = header_len + 4 + sig_count.saturating_mul(96);
        if bytes.len() != expected_len {
            return Err(HostError::InvalidConfiguration(
                "corrupt checkpoint trailing bytes",
            ));
        }
        let mut custodian_sigs = Vec::with_capacity(sig_count);
        for idx in 0..sig_count {
            let base = header_len + 4 + idx * 96;
            let pk: [u8; 32] = bytes[base..base + 32]
                .try_into()
                .map_err(|_| HostError::InvalidConfiguration("corrupt checkpoint signer"))?;
            let sig: [u8; 64] = bytes[base + 32..base + 96]
                .try_into()
                .map_err(|_| HostError::InvalidConfiguration("corrupt checkpoint sig"))?;
            custodian_sigs.push((pk, sig));
        }
        Ok(Self {
            custodian_pk,
            checkpoint_seq,
            control_total_sealed,
            control_tip_sha256,
            contingency_total_sealed,
            contingency_tip_sha256,
            contestation_total,
            contestation_tip_sha256,
            tsa_anchor: ExternalTimestampAnchor {
                tsa_pk,
                anchored_digest,
                tsa_ts,
                tsa_sig,
            },
            custodian_sigs,
        })
    }
}

/// Offline-verifiable worker-retained receipt externally countersigned by the multi-custody
/// quorum and timestamped by the external TSA (`Ch. 40 §3, §5`).
#[derive(Clone, PartialEq, Eq, Debug)]
pub struct WorkerCountersignedReceipt {
    /// Operational custodian identity against which the record was filed.
    pub custodian_pk: [u8; 32],
    /// Frontline worker / issuer public key owning the receipt.
    pub worker_pk: [u8; 32],
    /// Ledger table kind (`VAULT_RECORD_KIND_CONTROL | CONTINGENCY | CONTESTATION`).
    pub record_kind: u8,
    /// Monotonic 1-based sequence inside the target table.
    pub record_seq: u64,
    /// Valid timestamp (`0` for `CONTESTATIONS`, `rec.valid_ts` for tapes).
    pub valid_ts: u64,
    /// Archive commitment timestamp (`rec.epoch` or `rec.tx_ts`).
    pub tx_ts: u64,
    /// Keyless `SHA-256` content digest (`TapeRecord::content_sha256` / `ContestationLogRecord::content_sha256`).
    pub content_sha256: [u8; 32],
    /// External TSA anchor over [`Self::body_digest`].
    pub tsa_anchor: ExternalTimestampAnchor,
    /// Distinct external custodian Ed25519 countersignatures over [`Self::signing_message`].
    pub external_countersigs: Vec<([u8; 32], [u8; 64])>,
}

impl WorkerCountersignedReceipt {
    /// Computes canonical `SHA-256` body digest anchored by the external TSA.
    pub fn body_digest(&self) -> Result<[u8; 32], HostError> {
        let mut buf = Vec::with_capacity(DOMAIN_VAULT_RECEIPT_BODY_V1.len() + 121);
        buf.extend_from_slice(DOMAIN_VAULT_RECEIPT_BODY_V1);
        buf.extend_from_slice(&self.custodian_pk);
        buf.extend_from_slice(&self.worker_pk);
        buf.push(self.record_kind);
        buf.extend_from_slice(&self.record_seq.to_le_bytes());
        buf.extend_from_slice(&self.valid_ts.to_le_bytes());
        buf.extend_from_slice(&self.tx_ts.to_le_bytes());
        buf.extend_from_slice(&self.content_sha256);
        Ok(canonical_envelope_digest(&buf)?)
    }

    /// Canonical message countersigned by each external custodian quorum member.
    #[must_use]
    pub fn signing_message(&self) -> Vec<u8> {
        let mut buf = Vec::with_capacity(DOMAIN_VAULT_RECEIPT_V1.len() + 257);
        buf.extend_from_slice(DOMAIN_VAULT_RECEIPT_V1);
        buf.extend_from_slice(&self.custodian_pk);
        buf.extend_from_slice(&self.worker_pk);
        buf.push(self.record_kind);
        buf.extend_from_slice(&self.record_seq.to_le_bytes());
        buf.extend_from_slice(&self.valid_ts.to_le_bytes());
        buf.extend_from_slice(&self.tx_ts.to_le_bytes());
        buf.extend_from_slice(&self.content_sha256);
        buf.extend_from_slice(&self.tsa_anchor.tsa_pk);
        buf.extend_from_slice(&self.tsa_anchor.anchored_digest);
        buf.extend_from_slice(&self.tsa_anchor.tsa_ts.to_le_bytes());
        buf.extend_from_slice(&self.tsa_anchor.tsa_sig);
        buf
    }

    /// Verifies worker separation, TSA timestamp signature, and external multi-custody quorum
    /// countersignatures completely offline without access to host storage or `mac_key`.
    pub fn verify_offline(&self, policy: &ExternalCustodyPolicy) -> Result<(), HostError> {
        if self.custodian_pk != policy.custodian_pk {
            return Err(HostError::LeaseViolation(
                "WorkerCountersignedReceipt custodian_pk mismatch",
            ));
        }
        if self.worker_pk == policy.custodian_pk {
            return Err(HostError::LeaseViolation(
                "WorkerCountersignedReceipt worker_pk cannot equal custodian_pk",
            ));
        }
        if self.record_seq == 0
            || !matches!(
                self.record_kind,
                VAULT_RECORD_KIND_CONTROL
                    | VAULT_RECORD_KIND_CONTINGENCY
                    | VAULT_RECORD_KIND_CONTESTATION
            )
        {
            return Err(HostError::InvalidConfiguration(
                "WorkerCountersignedReceipt invalid record_kind or seq",
            ));
        }
        let digest = self.body_digest()?;
        self.tsa_anchor.verify_tsa_anchor(policy, &digest)?;
        let msg = self.signing_message();
        verify_external_custodian_quorum(policy, &msg, &self.external_countersigs)
    }

    /// Verifies [`Self::verify_offline`] AND confirms the attested record exists unaltered at
    /// `record_seq` inside `ledger` (detecting deletion, truncation, or local `mac_key` rewrite).
    pub fn verify_present_in_ledger(
        &self,
        policy: &ExternalCustodyPolicy,
        ledger: &CustodyLedger,
    ) -> Result<(), HostError> {
        self.verify_offline(policy)?;
        match self.record_kind {
            VAULT_RECORD_KIND_CONTROL => {
                let rec = ledger.read_control(self.record_seq)?;
                if rec.valid_ts != self.valid_ts
                    || rec.tx_ts != self.tx_ts
                    || rec.content_sha256()? != self.content_sha256
                {
                    return Err(HostError::LeaseViolation(
                        "CONTROL_TAPE record diverges from WorkerCountersignedReceipt",
                    ));
                }
            }
            VAULT_RECORD_KIND_CONTINGENCY => {
                let rec = ledger.read_contingency(self.record_seq)?;
                if rec.valid_ts != self.valid_ts
                    || rec.tx_ts != self.tx_ts
                    || rec.content_sha256()? != self.content_sha256
                {
                    return Err(HostError::LeaseViolation(
                        "CONTINGENCY_TAPE record diverges from WorkerCountersignedReceipt",
                    ));
                }
            }
            VAULT_RECORD_KIND_CONTESTATION => {
                let rec = ledger.read_contestation(self.record_seq)?;
                if rec.issuer_pk != self.worker_pk
                    || rec.content_sha256()? != self.content_sha256
                {
                    return Err(HostError::LeaseViolation(
                        "CONTESTATIONS record diverges from WorkerCountersignedReceipt",
                    ));
                }
            }
            _ => {
                return Err(HostError::InvalidConfiguration(
                    "unknown WorkerCountersignedReceipt record_kind",
                ));
            }
        }
        Ok(())
    }
}

/// Persisted Temporal Vault anchor enforcing external multi-custody checkpointing, external TSA
/// verification, anti-truncation ledger checks, and quorum-signed `R0` rollback authorization.
#[derive(Clone, PartialEq, Eq, Debug)]
pub struct TemporalVaultAnchor {
    policy: ExternalCustodyPolicy,
    hydrated: bool,
    last_checkpoint: Option<MultiCustodyCheckpoint>,
    checkpoints_anchored: usize,
}

impl TemporalVaultAnchor {
    /// Sole public constructor: hydrates and re-verifies all `DOMAIN_VAULT_CHECKPOINT_V1`
    /// and `DOMAIN_VAULT_ROLLBACK_V1` seals from `CONTINGENCY_TAPE` under `policy`.
    pub fn from_ledger(
        policy: ExternalCustodyPolicy,
        ledger: &CustodyLedger,
    ) -> Result<Self, HostError> {
        let mut anchor = Self {
            policy,
            hydrated: false,
            last_checkpoint: None,
            checkpoints_anchored: 0,
        };
        let _ = anchor.hydrate_from_ledger(ledger)?;
        Ok(anchor)
    }

    fn require_hydrated(&self) -> Result<(), HostError> {
        if !self.hydrated {
            return Err(HostError::LeaseViolation(
                "TemporalVaultAnchor must be constructed via from_ledger",
            ));
        }
        Ok(())
    }

    /// Replays and re-verifies all vault checkpoint and quorum-rollback records from `CONTINGENCY_TAPE`.
    pub fn hydrate_from_ledger(&mut self, ledger: &CustodyLedger) -> Result<usize, HostError> {
        self.hydrated = false;
        self.last_checkpoint = None;
        self.checkpoints_anchored = 0;

        let total = ledger.heads()?.contingency_total_sealed;
        let rb_min_len = DOMAIN_VAULT_ROLLBACK_V1.len() + 84;
        let mut replayed = 0_usize;
        let mut checkpoints: Vec<MultiCustodyCheckpoint> = Vec::new();

        for seq in 1..=total {
            let rec = ledger.read_contingency(seq)?;
            if rec.payload.starts_with(DOMAIN_VAULT_CHECKPOINT_V1) {
                let cp = MultiCustodyCheckpoint::decode_record(&rec.payload)?;
                if cp.custodian_pk != self.policy.custodian_pk {
                    continue;
                }
                cp.verify(&self.policy)?;
                if let Some(ref prev) = self.last_checkpoint {
                    if cp.checkpoint_seq <= prev.checkpoint_seq
                        || cp.tsa_anchor.tsa_ts < prev.tsa_anchor.tsa_ts
                        || cp.control_total_sealed < prev.control_total_sealed
                        || cp.contingency_total_sealed < prev.contingency_total_sealed
                        || cp.contestation_total < prev.contestation_total
                    {
                        return Err(HostError::LeaseViolation(
                            "non-monotonic MultiCustodyCheckpoint in CONTINGENCY_TAPE",
                        ));
                    }
                }
                checkpoints.push(cp.clone());
                self.last_checkpoint = Some(cp);
                self.checkpoints_anchored = self.checkpoints_anchored.saturating_add(1);
                replayed = replayed.saturating_add(1);
            } else if rec.payload.len() >= rb_min_len
                && rec.payload.starts_with(DOMAIN_VAULT_ROLLBACK_V1)
            {
                let off = DOMAIN_VAULT_ROLLBACK_V1.len();
                let rec_custodian: [u8; 32] = rec.payload[off..off + 32]
                    .try_into()
                    .map_err(|_| HostError::InvalidConfiguration("corrupt vault rollback custodian"))?;
                if rec_custodian != self.policy.custodian_pk {
                    continue;
                }
                let snapshot_id = u64::from_le_bytes(
                    rec.payload[off + 32..off + 40]
                        .try_into()
                        .map_err(|_| HostError::InvalidConfiguration("corrupt vault rollback snap"))?,
                );
                let heads_digest: [u8; 32] = rec.payload[off + 40..off + 72]
                    .try_into()
                    .map_err(|_| HostError::InvalidConfiguration("corrupt vault rollback heads"))?;
                let now_secs = u64::from_le_bytes(
                    rec.payload[off + 72..off + 80]
                        .try_into()
                        .map_err(|_| HostError::InvalidConfiguration("corrupt vault rollback ts"))?,
                );
                let sig_count = usize::try_from(u32::from_le_bytes(
                    rec.payload[off + 80..off + 84]
                        .try_into()
                        .map_err(|_| HostError::InvalidConfiguration("corrupt vault rollback cnt"))?,
                ))
                .map_err(|_| HostError::InvalidConfiguration("vault rollback sig count cast"))?;
                if rec.payload.len() != rb_min_len + sig_count.saturating_mul(96) {
                    return Err(HostError::InvalidConfiguration(
                        "corrupt vault rollback trailing bytes",
                    ));
                }
                let mut sigs = Vec::with_capacity(sig_count);
                for idx in 0..sig_count {
                    let base = rb_min_len + idx * 96;
                    let pk: [u8; 32] = rec.payload[base..base + 32]
                        .try_into()
                        .map_err(|_| HostError::InvalidConfiguration("corrupt rb signer"))?;
                    let sig: [u8; 64] = rec.payload[base + 32..base + 96]
                        .try_into()
                        .map_err(|_| HostError::InvalidConfiguration("corrupt rb sig"))?;
                    sigs.push((pk, sig));
                }
                let msg = Self::rollback_message(
                    &self.policy.custodian_pk,
                    snapshot_id,
                    &heads_digest,
                    now_secs,
                );
                verify_external_custodian_quorum(&self.policy, &msg, &sigs)?;
                replayed = replayed.saturating_add(1);
            }
        }
        verify_checkpoints_single_pass(&checkpoints, ledger)?;
        self.hydrated = true;
        Ok(replayed)
    }

    /// Configured multi-custody policy.
    #[must_use]
    pub const fn policy(&self) -> &ExternalCustodyPolicy {
        &self.policy
    }

    /// Most recently anchored checkpoint, if any.
    #[must_use]
    pub const fn latest_checkpoint(&self) -> Option<&MultiCustodyCheckpoint> {
        self.last_checkpoint.as_ref()
    }

    /// Sequence number of the most recently anchored checkpoint (`0` if none).
    #[must_use]
    pub fn last_checkpoint_seq(&self) -> u64 {
        self.last_checkpoint.as_ref().map_or(0, |c| c.checkpoint_seq)
    }

    /// Count of anchored multi-custody checkpoints observed for this custodian.
    #[must_use]
    pub const fn checkpoints_anchored(&self) -> usize {
        self.checkpoints_anchored
    }

    /// Captures current local totals and cumulative keyless `SHA-256` commitments across all
    /// three logs (`1..=total`), covering abandoned `R0`-rollback branches as well as tips.
    pub fn capture_ledger_tips(ledger: &CustodyLedger) -> Result<LedgerTipSnapshot, HostError> {
        let heads = ledger.heads()?;
        let contestation_total = ledger.contestation_total()?;
        let mut control_tip_sha256 = [0_u8; 32];
        for seq in 1..=heads.control_total_sealed {
            let digest = ledger.read_control(seq)?.content_sha256()?;
            control_tip_sha256 = fold_cumulative_digest(
                DOMAIN_VAULT_CUMULATIVE_CONTROL_V1,
                control_tip_sha256,
                seq,
                digest,
            )?;
        }
        let mut contingency_tip_sha256 = [0_u8; 32];
        for seq in 1..=heads.contingency_total_sealed {
            let digest = ledger.read_contingency(seq)?.content_sha256()?;
            contingency_tip_sha256 = fold_cumulative_digest(
                DOMAIN_VAULT_CUMULATIVE_CONTINGENCY_V1,
                contingency_tip_sha256,
                seq,
                digest,
            )?;
        }
        let mut contestation_tip_sha256 = [0_u8; 32];
        for seq in 1..=contestation_total {
            let digest = ledger.read_contestation(seq)?.content_sha256()?;
            contestation_tip_sha256 = fold_cumulative_digest(
                DOMAIN_VAULT_CUMULATIVE_CONTESTATION_V1,
                contestation_tip_sha256,
                seq,
                digest,
            )?;
        }
        Ok(LedgerTipSnapshot {
            control_total_sealed: heads.control_total_sealed,
            control_tip_sha256,
            contingency_total_sealed: heads.contingency_total_sealed,
            contingency_tip_sha256,
            contestation_total,
            contestation_tip_sha256,
        })
    }

    /// Verifies TSA + external multi-custody quorum signatures, monotonicity, and exact keyless
    /// `SHA-256` tip parity with `ledger`, then seals `checkpoint` onto `CONTINGENCY_TAPE`.
    pub fn anchor_checkpoint_persisted(
        &mut self,
        checkpoint: MultiCustodyCheckpoint,
        ledger: &CustodyLedger,
    ) -> Result<(), HostError> {
        self.require_hydrated()?;
        checkpoint.verify(&self.policy)?;
        if let Some(ref prev) = self.last_checkpoint {
            if checkpoint.checkpoint_seq <= prev.checkpoint_seq
                || checkpoint.tsa_anchor.tsa_ts < prev.tsa_anchor.tsa_ts
                || checkpoint.control_total_sealed < prev.control_total_sealed
                || checkpoint.contingency_total_sealed < prev.contingency_total_sealed
                || checkpoint.contestation_total < prev.contestation_total
            {
                return Err(HostError::LeaseViolation(
                    "MultiCustodyCheckpoint regresses prior anchored sequence or totals",
                ));
            }
        }
        let tips = Self::capture_ledger_tips(ledger)?;
        if checkpoint.control_total_sealed != tips.control_total_sealed
            || checkpoint.control_tip_sha256 != tips.control_tip_sha256
            || checkpoint.contingency_total_sealed != tips.contingency_total_sealed
            || checkpoint.contingency_tip_sha256 != tips.contingency_tip_sha256
            || checkpoint.contestation_total != tips.contestation_total
            || checkpoint.contestation_tip_sha256 != tips.contestation_tip_sha256
        {
            return Err(HostError::LeaseViolation(
                "MultiCustodyCheckpoint tips do not match current CustodyLedger state",
            ));
        }
        let encoded = checkpoint.encode_record()?;
        let ts = checkpoint.tsa_anchor.tsa_ts;
        ledger.append_contingency(ts, ts, &encoded)?;
        self.last_checkpoint = Some(checkpoint);
        self.checkpoints_anchored = self.checkpoints_anchored.saturating_add(1);
        Ok(())
    }

    /// Audits `ledger` end-to-end AND verifies that all records anchored by `checkpoint`
    /// (`1..=total`, including abandoned `R0`-rollback branches) exist unrewritten and untruncated
    /// under cumulative keyless `SHA-256` commitments.
    pub fn verify_ledger_against_checkpoint(
        policy: &ExternalCustodyPolicy,
        checkpoint: &MultiCustodyCheckpoint,
        ledger: &CustodyLedger,
    ) -> Result<(), HostError> {
        checkpoint.verify(policy)?;
        verify_checkpoints_single_pass(std::slice::from_ref(checkpoint), ledger)
    }

    /// Computes canonical `SHA-256` digest of `CustodyHeads` bound into `rollback_r0_with_quorum`.
    pub fn heads_digest(heads: &CustodyHeads) -> Result<[u8; 32], HostError> {
        let mut buf = Vec::with_capacity(40);
        buf.extend_from_slice(&heads.control_active_seq.to_le_bytes());
        buf.extend_from_slice(&heads.control_total_sealed.to_le_bytes());
        buf.extend_from_slice(&heads.contingency_active_seq.to_le_bytes());
        buf.extend_from_slice(&heads.contingency_total_sealed.to_le_bytes());
        buf.extend_from_slice(&heads.reopen_total.to_le_bytes());
        Ok(canonical_envelope_digest(&buf)?)
    }

    /// Canonical domain-separated message signed by external custodians to authorize an `R0` rollback.
    #[must_use]
    pub fn rollback_message(
        custodian_pk: &[u8; 32],
        snapshot_id: u64,
        heads_digest: &[u8; 32],
        now_secs: u64,
    ) -> Vec<u8> {
        let mut buf = Vec::with_capacity(DOMAIN_VAULT_ROLLBACK_V1.len() + 80);
        buf.extend_from_slice(DOMAIN_VAULT_ROLLBACK_V1);
        buf.extend_from_slice(custodian_pk);
        buf.extend_from_slice(&snapshot_id.to_le_bytes());
        buf.extend_from_slice(heads_digest);
        buf.extend_from_slice(&now_secs.to_le_bytes());
        buf
    }

    /// Enforces `>= quorum_threshold` distinct external custodian signatures over `rollback_message`,
    /// seals the signed authorization onto `CONTINGENCY_TAPE`, and invokes `ledger.rollback_r0(snapshot_id)`.
    pub fn rollback_r0_with_quorum(
        &self,
        snapshot_id: u64,
        now_secs: u64,
        custodian_sigs: &[([u8; 32], [u8; 64])],
        ledger: &CustodyLedger,
    ) -> Result<CustodyHeads, HostError> {
        self.require_hydrated()?;
        let heads = ledger.heads()?;
        let h_digest = Self::heads_digest(&heads)?;
        let msg = Self::rollback_message(&self.policy.custodian_pk, snapshot_id, &h_digest, now_secs);
        verify_external_custodian_quorum(&self.policy, &msg, custodian_sigs)?;
        ledger.verify_r0_snapshot(snapshot_id)?;
        let sig_count_u32 = u32::try_from(custodian_sigs.len())
            .map_err(|_| HostError::InvalidConfiguration("rollback sig count overflow"))?;
        let mut rec_bytes = Vec::with_capacity(msg.len() + 4 + custodian_sigs.len() * 96);
        rec_bytes.extend_from_slice(&msg);
        rec_bytes.extend_from_slice(&sig_count_u32.to_le_bytes());
        for (pk, sig) in custodian_sigs {
            rec_bytes.extend_from_slice(pk);
            rec_bytes.extend_from_slice(sig);
        }
        ledger.append_contingency(now_secs, now_secs, &rec_bytes)?;
        Ok(ledger.rollback_r0(snapshot_id)?)
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use ed25519_dalek::{Signer, SigningKey};
    use stoch_custody::ContestationLogInput;

    fn test_policy_and_keys() -> (
        ExternalCustodyPolicy,
        SigningKey,
        Vec<SigningKey>,
        SigningKey,
    ) {
        let cust_sk = SigningKey::from_bytes(&[0x11; 32]);
        let ext1_sk = SigningKey::from_bytes(&[0x21; 32]);
        let ext2_sk = SigningKey::from_bytes(&[0x22; 32]);
        let ext3_sk = SigningKey::from_bytes(&[0x23; 32]);
        let tsa_sk = SigningKey::from_bytes(&[0x31; 32]);
        let ext_set: BTreeSet<[u8; 32]> = [
            ext1_sk.verifying_key().to_bytes(),
            ext2_sk.verifying_key().to_bytes(),
            ext3_sk.verifying_key().to_bytes(),
        ]
        .into_iter()
        .collect();
        let policy = ExternalCustodyPolicy::new(
            cust_sk.verifying_key().to_bytes(),
            ext_set,
            tsa_sk.verifying_key().to_bytes(),
            2,
        )
        .expect("valid policy");
        (policy, cust_sk, vec![ext1_sk, ext2_sk, ext3_sk], tsa_sk)
    }

    fn build_signed_checkpoint(
        policy: &ExternalCustodyPolicy,
        ext_signers: &[&SigningKey],
        tsa_sk: &SigningKey,
        seq: u64,
        tsa_ts: u64,
        tips: LedgerTipSnapshot,
    ) -> MultiCustodyCheckpoint {
        let mut cp = MultiCustodyCheckpoint {
            custodian_pk: policy.custodian_pk(),
            checkpoint_seq: seq,
            control_total_sealed: tips.control_total_sealed,
            control_tip_sha256: tips.control_tip_sha256,
            contingency_total_sealed: tips.contingency_total_sealed,
            contingency_tip_sha256: tips.contingency_tip_sha256,
            contestation_total: tips.contestation_total,
            contestation_tip_sha256: tips.contestation_tip_sha256,
            tsa_anchor: ExternalTimestampAnchor {
                tsa_pk: policy.tsa_pk(),
                anchored_digest: [0; 32],
                tsa_ts,
                tsa_sig: [0; 64],
            },
            custodian_sigs: Vec::new(),
        };
        let digest = cp.body_digest().expect("digest");
        cp.tsa_anchor.anchored_digest = digest;
        let tsa_msg =
            ExternalTimestampAnchor::signing_message(&policy.custodian_pk(), &digest, tsa_ts);
        cp.tsa_anchor.tsa_sig = tsa_sk.sign(&tsa_msg).to_bytes();
        let sign_msg = cp.signing_message();
        for sk in ext_signers {
            cp.custodian_sigs
                .push((sk.verifying_key().to_bytes(), sk.sign(&sign_msg).to_bytes()));
        }
        cp
    }

    #[test]
    fn vault_rejects_self_custody_and_single_custodian() {
        let cust_sk = SigningKey::from_bytes(&[0x11; 32]);
        let ext1_sk = SigningKey::from_bytes(&[0x21; 32]);
        let ext2_sk = SigningKey::from_bytes(&[0x22; 32]);
        let tsa_sk = SigningKey::from_bytes(&[0x31; 32]);
        let cust_pk = cust_sk.verifying_key().to_bytes();
        let ext1_pk = ext1_sk.verifying_key().to_bytes();
        let ext2_pk = ext2_sk.verifying_key().to_bytes();
        let tsa_pk = tsa_sk.verifying_key().to_bytes();

        // Quorum < 2 rejected:
        assert!(ExternalCustodyPolicy::new(cust_pk, [ext1_pk].into_iter().collect(), tsa_pk, 1).is_err());
        // Custodian inside external_custodians rejected:
        assert!(
            ExternalCustodyPolicy::new(cust_pk, [cust_pk, ext1_pk].into_iter().collect(), tsa_pk, 2)
                .is_err()
        );
        // TSA overlapping external custodian rejected:
        assert!(
            ExternalCustodyPolicy::new(cust_pk, [tsa_pk, ext1_pk].into_iter().collect(), tsa_pk, 2)
                .is_err()
        );
        // TSA overlapping custodian rejected:
        assert!(
            ExternalCustodyPolicy::new(
                cust_pk,
                [ext1_pk, ext2_pk].into_iter().collect(),
                cust_pk,
                2
            )
            .is_err()
        );
    }

    #[test]
    fn multi_custody_checkpoint_catches_local_mac_key_rewrite_and_guards_r0_rollback() {
        let mut dir = std::env::temp_dir();
        dir.push(format!("stoch_host_vault_mac_{}", std::process::id()));
        let _ = std::fs::remove_dir_all(&dir);
        let mac_key = [0x6A; 32];
        let ledger = CustodyLedger::open_with_key(&dir, mac_key).expect("open ledger");
        let (policy, cust_sk, exts, tsa_sk) = test_policy_and_keys();

        let _ = ledger.append_control(10, 10, b"ctrl-1").expect("ctrl-1");
        let _ = ledger.append_contingency(11, 11, b"cont-1").expect("cont-1");
        let _ = ledger.create_r0_snapshot(1).expect("snap 1");
        let worker_sk = SigningKey::from_bytes(&[0x51; 32]);
        let cst_rec = ledger
            .append_contestation(&ContestationLogInput {
                issuer_pk: worker_sk.verifying_key().to_bytes(),
                epoch: 1,
                target_seal_hash: [0xBB; 32],
                delta_status_zero: true,
                statement: b"frontline hazard contestation".to_vec(),
                signature: worker_sk.sign(b"frontline hazard contestation").to_bytes(),
            })
            .expect("contestation");

        let mut anchor = TemporalVaultAnchor::from_ledger(policy.clone(), &ledger).expect("hydrate");
        let tips = TemporalVaultAnchor::capture_ledger_tips(&ledger).expect("tips");

        // Self-signed or 1-of-3 checkpoint fails:
        let cp_1 = build_signed_checkpoint(&policy, &[&exts[0]], &tsa_sk, 1, 12, tips);
        assert!(anchor.anchor_checkpoint_persisted(cp_1, &ledger).is_err());

        let mut cp_self = build_signed_checkpoint(&policy, &[&exts[0]], &tsa_sk, 1, 12, tips);
        let msg = cp_self.signing_message();
        cp_self
            .custodian_sigs
            .push((cust_sk.verifying_key().to_bytes(), cust_sk.sign(&msg).to_bytes()));
        assert!(anchor.anchor_checkpoint_persisted(cp_self, &ledger).is_err());

        // Valid 2-of-3 external custodian + TSA checkpoint succeeds and persists across restart:
        let cp = build_signed_checkpoint(&policy, &[&exts[0], &exts[1]], &tsa_sk, 1, 12, tips);
        anchor
            .anchor_checkpoint_persisted(cp.clone(), &ledger)
            .expect("anchor valid 2-of-3 checkpoint");
        assert_eq!(anchor.last_checkpoint_seq(), 1);
        TemporalVaultAnchor::verify_ledger_against_checkpoint(&policy, &cp, &ledger)
            .expect("ledger verifies against external checkpoint");

        // Offline worker countersigned receipt verifies without mac_key:
        let mut receipt = WorkerCountersignedReceipt {
            custodian_pk: policy.custodian_pk(),
            worker_pk: worker_sk.verifying_key().to_bytes(),
            record_kind: VAULT_RECORD_KIND_CONTESTATION,
            record_seq: cst_rec.seq,
            valid_ts: 0,
            tx_ts: cst_rec.epoch,
            content_sha256: cst_rec.content_sha256().expect("sha"),
            tsa_anchor: ExternalTimestampAnchor {
                tsa_pk: policy.tsa_pk(),
                anchored_digest: [0; 32],
                tsa_ts: 12,
                tsa_sig: [0; 64],
            },
            external_countersigs: Vec::new(),
        };
        let r_digest = receipt.body_digest().expect("r digest");
        receipt.tsa_anchor.anchored_digest = r_digest;
        let r_tsa_msg =
            ExternalTimestampAnchor::signing_message(&policy.custodian_pk(), &r_digest, 12);
        receipt.tsa_anchor.tsa_sig = tsa_sk.sign(&r_tsa_msg).to_bytes();
        let r_msg = receipt.signing_message();
        receipt
            .external_countersigs
            .push((exts[0].verifying_key().to_bytes(), exts[0].sign(&r_msg).to_bytes()));
        receipt
            .external_countersigs
            .push((exts[2].verifying_key().to_bytes(), exts[2].sign(&r_msg).to_bytes()));
        receipt.verify_offline(&policy).expect("offline verify");
        receipt
            .verify_present_in_ledger(&policy, &ledger)
            .expect("present in ledger");

        // Append extra record then test quorum-guarded rollback_r0_with_quorum:
        let _ = ledger.append_control(13, 13, b"ctrl-2").expect("ctrl-2");
        let h_digest =
            TemporalVaultAnchor::heads_digest(&ledger.heads().expect("heads")).expect("h_digest");
        let rb_msg =
            TemporalVaultAnchor::rollback_message(&policy.custodian_pk(), 1, &h_digest, 14);
        assert!(anchor
            .rollback_r0_with_quorum(
                1,
                14,
                &[(exts[0].verifying_key().to_bytes(), exts[0].sign(&rb_msg).to_bytes())],
                &ledger,
            )
            .is_err());
        let rb_heads = anchor
            .rollback_r0_with_quorum(
                1,
                14,
                &[
                    (exts[0].verifying_key().to_bytes(), exts[0].sign(&rb_msg).to_bytes()),
                    (exts[1].verifying_key().to_bytes(), exts[1].sign(&rb_msg).to_bytes()),
                ],
                &ledger,
            )
            .expect("2-of-3 rollback succeeds");
        assert_eq!(rb_heads.control_active_seq, 1);

        // Restarting anchor re-verifies all checkpoint & rollback records:
        let restored_anchor =
            TemporalVaultAnchor::from_ledger(policy.clone(), &ledger).expect("rehydrate anchor");
        assert_eq!(restored_anchor.last_checkpoint_seq(), 1);
        assert_eq!(restored_anchor.checkpoints_anchored(), 1);
        TemporalVaultAnchor::verify_ledger_against_checkpoint(&policy, &cp, &ledger)
            .expect("rollback preserves sealed tips against external checkpoint");

        // Adversary holding `mac_key` rewrites a fresh ledger without the original payload/contestation:
        drop(ledger);
        let mut dir_forged = std::env::temp_dir();
        dir_forged.push(format!("stoch_host_vault_forged_{}", std::process::id()));
        let _ = std::fs::remove_dir_all(&dir_forged);
        let forged = CustodyLedger::open_with_key(&dir_forged, mac_key).expect("open forged");
        let _ = forged.append_control(10, 10, b"ctrl-rewritten").expect("rewritten ctrl");
        let _ = forged.append_contingency(11, 11, b"cont-1").expect("cont-1");
        let cp_rec = cp.encode_record().expect("encode cp");
        let _ = forged
            .append_contingency(cp.tsa_anchor.tsa_ts, cp.tsa_anchor.tsa_ts, &cp_rec)
            .expect("append copied cp onto rewritten ledger");
        assert!(matches!(
            TemporalVaultAnchor::verify_ledger_against_checkpoint(&policy, &cp, &forged),
            Err(HostError::LeaseViolation(_))
        ));
        assert!(matches!(
            TemporalVaultAnchor::from_ledger(policy.clone(), &forged),
            Err(HostError::LeaseViolation(_))
        ));
        // Worker's offline-valid receipt STILL catches employer contestation deletion/rewrite!
        receipt.verify_offline(&policy).expect("worker receipt stays valid offline");
        assert!(receipt.verify_present_in_ledger(&policy, &forged).is_err());

        // R20 F1: Rewriting pre-checkpoint CONTESTATIONS[1] and re-chaining CONTESTATIONS[2] with mac_key
        // changes contestation_tip_sha256 (since content_sha256 commits prev_hash), failing checkpoint verification!
        let mut dir_c2 = std::env::temp_dir();
        dir_c2.push(format!("stoch_host_vault_c2_{}", std::process::id()));
        let _ = std::fs::remove_dir_all(&dir_c2);
        let ledger_c2 = CustodyLedger::open_with_key(&dir_c2, mac_key).expect("open c2");
        let _ = ledger_c2.append_control(10, 10, b"ctrl").expect("ctrl");
        let _ = ledger_c2
            .append_contestation(&stoch_custody::ContestationLogInput {
                issuer_pk: worker_sk.verifying_key().to_bytes(),
                epoch: 1,
                target_seal_hash: [0x11; 32],
                delta_status_zero: true,
                statement: b"frontline alarm 1".to_vec(),
                signature: [0x21; 64],
            })
            .expect("c1");
        let _ = ledger_c2
            .append_contestation(&stoch_custody::ContestationLogInput {
                issuer_pk: worker_sk.verifying_key().to_bytes(),
                epoch: 2,
                target_seal_hash: [0x12; 32],
                delta_status_zero: true,
                statement: b"frontline alarm 2".to_vec(),
                signature: [0x22; 64],
            })
            .expect("c2");
        let tips_c2 = TemporalVaultAnchor::capture_ledger_tips(&ledger_c2).expect("tips c2");
        let cp_c2 = build_signed_checkpoint(&policy, &[&exts[0], &exts[1]], &tsa_sk, 1, 20, tips_c2);
        drop(ledger_c2);

        let mut dir_c2_rew = std::env::temp_dir();
        dir_c2_rew.push(format!("stoch_host_vault_c2_rew_{}", std::process::id()));
        let _ = std::fs::remove_dir_all(&dir_c2_rew);
        let rew = CustodyLedger::open_with_key(&dir_c2_rew, mac_key).expect("open c2 rew");
        let _ = rew.append_control(10, 10, b"ctrl").expect("ctrl");
        let _ = rew
            .append_contestation(&stoch_custody::ContestationLogInput {
                issuer_pk: worker_sk.verifying_key().to_bytes(),
                epoch: 1,
                target_seal_hash: [0x11; 32],
                delta_status_zero: true,
                statement: b"REWRITTEN SILENCED ALARM".to_vec(),
                signature: [0x21; 64],
            })
            .expect("c1 rewritten");
        let _ = rew
            .append_contestation(&stoch_custody::ContestationLogInput {
                issuer_pk: worker_sk.verifying_key().to_bytes(),
                epoch: 2,
                target_seal_hash: [0x12; 32],
                delta_status_zero: true,
                statement: b"frontline alarm 2".to_vec(),
                signature: [0x22; 64],
            })
            .expect("c2 re-chained");
        let cp_c2_bytes = cp_c2.encode_record().expect("cp_c2");
        let _ = rew
            .append_contingency(20, 20, &cp_c2_bytes)
            .expect("cp_c2 append");
        assert!(matches!(
            TemporalVaultAnchor::verify_ledger_against_checkpoint(&policy, &cp_c2, &rew),
            Err(HostError::LeaseViolation(_))
        ));
        assert!(matches!(
            TemporalVaultAnchor::from_ledger(policy.clone(), &rew),
            Err(HostError::LeaseViolation(_))
        ));

        // R22 F5: Rewriting CONTROL_TAPE[1] behind cp_1 AFTER rollback_r0(0) + append(ctrl_2) + cp_2
        // MUST still fail TemporalVaultAnchor::from_ledger because all anchored checkpoints are verified!
        let mut dir_f5 = std::env::temp_dir();
        dir_f5.push(format!("stoch_host_vault_f5_{}", std::process::id()));
        let _ = std::fs::remove_dir_all(&dir_f5);
        let ledger_f5 = CustodyLedger::open_with_key(&dir_f5, mac_key).expect("open f5");
        let _ = ledger_f5.create_r0_snapshot(10).expect("snap0");
        let _ = ledger_f5.append_control(10, 10, b"ctrl-1-truth").expect("c1");
        let mut anchor_f5 =
            TemporalVaultAnchor::from_ledger(policy.clone(), &ledger_f5).expect("anchor f5");
        let tips_1 = TemporalVaultAnchor::capture_ledger_tips(&ledger_f5).expect("tips1");
        let cp_1 = build_signed_checkpoint(&policy, &[&exts[0], &exts[1]], &tsa_sk, 1, 20, tips_1);
        anchor_f5
            .anchor_checkpoint_persisted(cp_1.clone(), &ledger_f5)
            .expect("anchor cp1");
        let _ = ledger_f5.rollback_r0(10).expect("rb0");
        let _ = ledger_f5.append_control(25, 25, b"ctrl-2-new-root").expect("c2");
        let tips_2 = TemporalVaultAnchor::capture_ledger_tips(&ledger_f5).expect("tips2");
        let _cp_2 = build_signed_checkpoint(&policy, &[&exts[0], &exts[1]], &tsa_sk, 2, 30, tips_2);
        drop(ledger_f5);

        let mut dir_f5_rew = std::env::temp_dir();
        dir_f5_rew.push(format!("stoch_host_vault_f5_rew_{}", std::process::id()));
        let _ = std::fs::remove_dir_all(&dir_f5_rew);
        let rew_f5 = CustodyLedger::open_with_key(&dir_f5_rew, mac_key).expect("open f5 rew");
        let _ = rew_f5.create_r0_snapshot(10).expect("snap0");
        let _ = rew_f5.append_control(10, 10, b"ctrl-1-REWRITTEN").expect("c1 rew");
        let _ = rew_f5
            .append_contingency(20, 20, &cp_1.encode_record().expect("cp1"))
            .expect("cp1 append");
        let _ = rew_f5.rollback_r0(10).expect("rb0");
        let _ = rew_f5.append_control(25, 25, b"ctrl-2-new-root").expect("c2");
        let tips_2_rew = TemporalVaultAnchor::capture_ledger_tips(&rew_f5).expect("tips2 rew");
        let cp_2_rew =
            build_signed_checkpoint(&policy, &[&exts[0], &exts[1]], &tsa_sk, 2, 30, tips_2_rew);
        let _ = rew_f5
            .append_contingency(30, 30, &cp_2_rew.encode_record().expect("cp2"))
            .expect("cp2 append");
        assert!(matches!(
            TemporalVaultAnchor::from_ledger(policy, &rew_f5),
            Err(HostError::LeaseViolation(_))
        ));

        let _ = std::fs::remove_dir_all(&dir);
        let _ = std::fs::remove_dir_all(&dir_forged);
        let _ = std::fs::remove_dir_all(&dir_c2);
        let _ = std::fs::remove_dir_all(&dir_c2_rew);
        let _ = std::fs::remove_dir_all(&dir_f5);
        let _ = std::fs::remove_dir_all(&dir_f5_rew);
    }

    #[test]
    fn cumulative_checkpoint_catches_abandoned_r0_branch_and_missing_snapshot_does_not_log() {
        struct PathGuard(std::path::PathBuf);
        impl Drop for PathGuard {
            fn drop(&mut self) {
                let _ = std::fs::remove_dir_all(&self.0);
                let _ = std::fs::remove_file(&self.0);
            }
        }
        let (policy, _cust, exts, tsa_sk) = test_policy_and_keys();
        let mac_key = [0x6C_u8; 32];
        let g1 = PathGuard(std::env::temp_dir().join(format!(
            "stoch_host_vault_cum_a_{}",
            std::process::id()
        )));
        let g2 = PathGuard(std::env::temp_dir().join(format!(
            "stoch_host_vault_cum_b_{}",
            std::process::id()
        )));
        let _ = std::fs::remove_file(&g1.0);
        let _ = std::fs::remove_file(&g2.0);

        let build_branch = |path: &std::path::Path, branch_payload: &[u8]| {
            let ledger = CustodyLedger::open_with_key(path, mac_key).expect("open");
            let _ = ledger.append_control(10, 10, b"root-1").expect("c1");
            let _ = ledger.create_r0_snapshot(1).expect("snap 1");
            let _ = ledger.append_control(11, 11, branch_payload).expect("c2");
            let _ = ledger.rollback_r0(1).expect("rb1");
            let _ = ledger.append_control(12, 12, b"post-rb-3").expect("c3");
            ledger
        };

        let ledger_truth = build_branch(&g1.0, b"abandoned-truth");
        let tips = TemporalVaultAnchor::capture_ledger_tips(&ledger_truth).expect("tips");
        let cp = build_signed_checkpoint(&policy, &[&exts[0], &exts[1]], &tsa_sk, 1, 20, tips);
        let mut anchor =
            TemporalVaultAnchor::from_ledger(policy.clone(), &ledger_truth).expect("anchor");
        anchor
            .anchor_checkpoint_persisted(cp.clone(), &ledger_truth)
            .expect("persist cp");

        let ledger_rew = build_branch(&g2.0, b"abandoned-REWRITTEN");
        let _ = ledger_rew
            .append_contingency(20, 20, &cp.encode_record().expect("encode cp"))
            .expect("append cp");
        assert!(matches!(
            TemporalVaultAnchor::verify_ledger_against_checkpoint(&policy, &cp, &ledger_rew),
            Err(HostError::LeaseViolation(_))
        ));
        assert!(matches!(
            TemporalVaultAnchor::from_ledger(policy, &ledger_rew),
            Err(HostError::LeaseViolation(_))
        ));

        // Missing snapshot_id must fail BEFORE appending DOMAIN_VAULT_ROLLBACK_V1.
        let before = ledger_truth.heads().expect("heads").contingency_total_sealed;
        let heads_d = TemporalVaultAnchor::heads_digest(&ledger_truth.heads().expect("heads"))
            .expect("heads digest");
        let rb_msg = TemporalVaultAnchor::rollback_message(
            &anchor.policy().custodian_pk(),
            999,
            &heads_d,
            30,
        );
        let rb_sigs = [
            (exts[0].verifying_key().to_bytes(), exts[0].sign(&rb_msg).to_bytes()),
            (exts[1].verifying_key().to_bytes(), exts[1].sign(&rb_msg).to_bytes()),
        ];
        assert!(anchor
            .rollback_r0_with_quorum(999, 30, &rb_sigs, &ledger_truth)
            .is_err());
        assert_eq!(
            ledger_truth.heads().expect("heads").contingency_total_sealed,
            before
        );
    }
}
