//! Constitutional emergency leases (Brake 3 non-self-extending sunsets), signed frontline
//! contestations (*Philoctetes* with zero status discounting), discrete caregiver
//! allostatic load (`W_allostatic_t`) feeding online `Params.vital_floor_breached`, and
//! contestatory peaceful lineage branching (`ForkLocalLineage`).

use std::collections::{BTreeMap, BTreeSet, VecDeque};

use ed25519_dalek::{Signature, VerifyingKey};
use stoch_custody::{canonical_basin_signing_payload, BasinAttestationInput, CustodyLedger};

use crate::emergency::{
    AlgedonicHaltLatch, DOMAIN_HALT_CERTIFIER_ROTATE, DOMAIN_WAIVER_PERIMETER_TAG,
};
use crate::metrics::LockFreeMetrics;
use crate::HostError;

const DOMAIN_LEASE_ISSUE: &[u8] = b"stoch-host/lease-issue/v1";
const DOMAIN_LEASE_RENEW: &[u8] = b"stoch-host/lease-renew/v1";
const DOMAIN_CONTESTATION: &[u8] = b"stoch-host/contestation/v1";
const DOMAIN_CONTESTATION_V2: &[u8] = b"stoch-host/contestation/v2";
const DOMAIN_LINEAGE_EXIT: &[u8] = b"stoch-host/lineage-exit/v1";
const DOMAIN_EXIT_CUSTODY: &[u8] = b"stoch-host/lineage-exit-record/v1";
const DOMAIN_WAIVER_POLICY: &[u8] = b"stoch-host/waiver-policy/v2";
const DOMAIN_WAIVER_POLICY_PIN: &[u8] = b"stoch-host/waiver-policy-pin/v1";
const DOMAIN_WAIVER_PERIMETER: &[u8] = DOMAIN_WAIVER_PERIMETER_TAG;
const DOMAIN_WAIVER_BREACH_CLEAR: &[u8] = b"stoch-host/waiver-breach-clear/v2";
const DOMAIN_WAIVER_BREACH_CLEAR_V1: &[u8] = b"stoch-host/waiver-breach-clear/v1";
const DOMAIN_PARTITION_POLICY: &[u8] = b"stoch-host/partition-policy/v1";
const DOMAIN_PARTITION_POLICY_PIN: &[u8] = b"stoch-host/partition-policy-pin/v1";
const DOMAIN_PARTITION_EPISODE: &[u8] = b"stoch-host/partition-standdown/v2";
const DOMAIN_PARTITION_CONSOLIDATED_LATCH: &[u8] = b"stoch-host/partition-consolidated-latch/v1";
const DOMAIN_PARTITION_CLEAR: &[u8] = b"stoch-host/partition-clear/v2";
const DOMAIN_PARTITION_CLEAR_V1: &[u8] = b"stoch-host/partition-clear/v1";
const DOMAIN_PARTITION_S3_CLEAR: &[u8] = b"stoch-host/partition-s3star-clear/v2";
const DOMAIN_PARTITION_S3_CLEAR_V1: &[u8] = b"stoch-host/partition-s3star-clear/v1";
const DOMAIN_ALLOSTATIC_POLICY_PIN: &[u8] = b"stoch-host/allostatic-policy-pin/v1";
const DOMAIN_ALLOSTATIC_WEAR_V1: &[u8] = b"stoch-host/allostatic-wear/v1";
const DOMAIN_ALLOSTATIC_RECOVERY_V1: &[u8] = b"stoch-host/allostatic-recovery/v1";
const DOMAIN_REOPEN_ESCROW_V1: &[u8] = b"stoch-host/reopen-escrow/v1";
const DOMAIN_REOPEN_ATTEST_SEAL_V1: &[u8] = b"stoch-host/reopen-attest-seal/v1";
const DOMAIN_REOPEN_CLOSE_V1: &[u8] = b"stoch-host/reopen-close/v1";

fn payload_matches_custodian(payload: &[u8], prefixes: &[&[u8]], custodian_pk: &[u8; 32]) -> bool {
    prefixes.iter().any(|prefix| {
        payload.len() >= prefix.len() + 32
            && payload.starts_with(prefix)
            && &payload[prefix.len()..prefix.len() + 32] == custodian_pk
    })
}

/// Returns `true` when `payload` is a persisted [`AllostaticCareLedger`] record for `custodian_pk` (`F4`).
#[must_use]
pub fn is_allostatic_record_for(custodian_pk: &[u8; 32], payload: &[u8]) -> bool {
    payload_matches_custodian(
        payload,
        &[
            DOMAIN_ALLOSTATIC_POLICY_PIN,
            DOMAIN_ALLOSTATIC_WEAR_V1,
            DOMAIN_ALLOSTATIC_RECOVERY_V1,
        ],
        custodian_pk,
    )
}

/// Returns `true` when `payload` is a persisted [`WaiverPerimeterLedger`] record for `custodian_pk` (`F4`).
#[must_use]
pub fn is_waiver_record_for(custodian_pk: &[u8; 32], payload: &[u8]) -> bool {
    payload_matches_custodian(
        payload,
        &[
            DOMAIN_WAIVER_POLICY_PIN,
            DOMAIN_WAIVER_PERIMETER,
            DOMAIN_WAIVER_BREACH_CLEAR,
            DOMAIN_WAIVER_BREACH_CLEAR_V1,
        ],
        custodian_pk,
    )
}

/// Returns `true` when `payload` is a persisted [`PartitionDutyCycleGuard`] record for `custodian_pk` (`F4`).
#[must_use]
pub fn is_partition_record_for(custodian_pk: &[u8; 32], payload: &[u8]) -> bool {
    payload_matches_custodian(
        payload,
        &[
            DOMAIN_PARTITION_POLICY_PIN,
            DOMAIN_PARTITION_EPISODE,
            DOMAIN_PARTITION_CONSOLIDATED_LATCH,
            DOMAIN_PARTITION_CLEAR,
            DOMAIN_PARTITION_CLEAR_V1,
            DOMAIN_PARTITION_S3_CLEAR,
            DOMAIN_PARTITION_S3_CLEAR_V1,
        ],
        custodian_pk,
    )
}

/// Constitutional time-bounded emergency authorization lease (`sunset` strictly finite).
#[derive(Clone, PartialEq, Eq, Debug)]
pub struct EmergencyLease {
    lease_id: [u8; 32],
    issued_epoch: u64,
    sunset_epoch: u64,
    max_renewals: u8,
    renewals_used: u8,
    custodian_pk: [u8; 32],
    external_forum_pk: [u8; 32],
    reversible_non_halt_constraint: bool,
    perimeter_id: [u8; 32],
    forum_attested: bool,
}

impl EmergencyLease {
    fn new_unattested(
        lease_id: [u8; 32],
        issued_epoch: u64,
        sunset_epoch: u64,
        max_renewals: u8,
        custodian_pk: [u8; 32],
        external_forum_pk: [u8; 32],
    ) -> Result<Self, HostError> {
        if sunset_epoch <= issued_epoch {
            return Err(HostError::LeaseViolation("sunset_epoch must exceed issued_epoch"));
        }
        if custodian_pk == external_forum_pk {
            return Err(HostError::LeaseViolation(
                "emergency lease cannot self-countersign with identical custodian key",
            ));
        }
        Ok(Self {
            lease_id,
            issued_epoch,
            sunset_epoch,
            max_renewals,
            renewals_used: 0,
            custodian_pk,
            external_forum_pk,
            reversible_non_halt_constraint: false,
            perimeter_id: [0; 32],
            forum_attested: false,
        })
    }

    /// Canonical payload signed by `external_forum_pk` to register an attested reversible-only
    /// emergency waiver across `perimeter_id`.
    #[must_use]
    pub fn issue_message(
        lease_id: &[u8; 32],
        issued_epoch: u64,
        sunset_epoch: u64,
        max_renewals: u8,
        reversible_non_halt_constraint: bool,
        perimeter_id: &[u8; 32],
        custodian_pk: &[u8; 32],
    ) -> Vec<u8> {
        let mut msg = Vec::with_capacity(DOMAIN_LEASE_ISSUE.len() + 114);
        msg.extend_from_slice(DOMAIN_LEASE_ISSUE);
        msg.extend_from_slice(lease_id);
        msg.extend_from_slice(&issued_epoch.to_le_bytes());
        msg.extend_from_slice(&sunset_epoch.to_le_bytes());
        msg.push(max_renewals);
        msg.push(u8::from(reversible_non_halt_constraint));
        msg.extend_from_slice(perimeter_id);
        msg.extend_from_slice(custodian_pk);
        msg
    }

    /// Constructs a perimeter-bound emergency waiver lease strictly requiring reversible non-halt
    /// constraint classification and valid `verify_strict` external-forum signature at issuance.
    #[allow(clippy::too_many_arguments)]
    pub fn new_attested(
        lease_id: [u8; 32],
        issued_epoch: u64,
        sunset_epoch: u64,
        max_renewals: u8,
        reversible_non_halt_constraint: bool,
        perimeter_id: [u8; 32],
        custodian_pk: [u8; 32],
        external_forum_pk: [u8; 32],
        external_forum_issue_sig: &[u8; 64],
    ) -> Result<Self, HostError> {
        if !reversible_non_halt_constraint {
            return Err(HostError::LeaseViolation(
                "active halts, quarantines, and irreversible constraints are strictly unwaivable",
            ));
        }
        let mut lease = Self::new_unattested(
            lease_id,
            issued_epoch,
            sunset_epoch,
            max_renewals,
            custodian_pk,
            external_forum_pk,
        )?;
        let forum_vk = VerifyingKey::from_bytes(&external_forum_pk)
            .map_err(|_| HostError::LeaseViolation("invalid external forum verifying key"))?;
        let msg = Self::issue_message(
            &lease_id,
            issued_epoch,
            sunset_epoch,
            max_renewals,
            reversible_non_halt_constraint,
            &perimeter_id,
            &custodian_pk,
        );
        forum_vk
            .verify_strict(&msg, &Signature::from_bytes(external_forum_issue_sig))
            .map_err(|_| HostError::LeaseViolation("invalid external forum issuance signature"))?;
        lease.reversible_non_halt_constraint = true;
        lease.perimeter_id = perimeter_id;
        lease.forum_attested = true;
        Ok(lease)
    }

    /// Whether external-forum issuance attestation was verified (`true` for perimeter leases).
    #[must_use]
    pub const fn is_forum_attested(&self) -> bool {
        self.forum_attested
    }

    /// Whether the waived constraint was attested as reversible and non-halt.
    #[must_use]
    pub const fn is_reversible_non_halt_constraint(&self) -> bool {
        self.reversible_non_halt_constraint
    }

    /// Consolidated parent/subsidiary/asset/contractor perimeter identifier.
    #[must_use]
    pub const fn perimeter_id(&self) -> [u8; 32] {
        self.perimeter_id
    }

    /// Unique lease identifier.
    #[must_use]
    pub const fn lease_id(&self) -> [u8; 32] {
        self.lease_id
    }

    /// Epoch when the lease enters force.
    #[must_use]
    pub const fn issued_epoch(&self) -> u64 {
        self.issued_epoch
    }

    /// Hard expiration epoch (`sunset_epoch > issued_epoch`).
    #[must_use]
    pub const fn sunset_epoch(&self) -> u64 {
        self.sunset_epoch
    }

    /// Maximum externally counter-signed renewals allowed (`0` for non-renewable).
    #[must_use]
    pub const fn max_renewals(&self) -> u8 {
        self.max_renewals
    }

    /// Renewals consumed so far (`renewals_used <= max_renewals`).
    #[must_use]
    pub const fn renewals_used(&self) -> u8 {
        self.renewals_used
    }

    /// Sovereign/custodian public key prohibited from self-extending this lease.
    #[must_use]
    pub const fn custodian_pk(&self) -> [u8; 32] {
        self.custodian_pk
    }

    /// Independent external accountability forum public key required to co-sign renewals.
    #[must_use]
    pub const fn external_forum_pk(&self) -> [u8; 32] {
        self.external_forum_pk
    }

    /// Returns `true` strictly while `issued_epoch <= now_epoch < sunset_epoch`.
    #[must_use]
    pub const fn is_active(&self, now_epoch: u64) -> bool {
        now_epoch >= self.issued_epoch && now_epoch < self.sunset_epoch
    }

    /// Canonical renewal message bound to
    /// `(custodian_pk, perimeter_id, external_forum_pk, lease_id, next_renewal_index, new_sunset_epoch)`.
    #[must_use]
    pub fn renewal_message_for_parts(
        custodian_pk: &[u8; 32],
        perimeter_id: &[u8; 32],
        external_forum_pk: &[u8; 32],
        lease_id: &[u8; 32],
        next_renewal_index: u8,
        new_sunset_epoch: u64,
    ) -> Vec<u8> {
        let mut msg = Vec::with_capacity(DOMAIN_LEASE_RENEW.len() + 137);
        msg.extend_from_slice(DOMAIN_LEASE_RENEW);
        msg.extend_from_slice(custodian_pk);
        msg.extend_from_slice(perimeter_id);
        msg.extend_from_slice(external_forum_pk);
        msg.extend_from_slice(lease_id);
        msg.push(next_renewal_index);
        msg.extend_from_slice(&new_sunset_epoch.to_le_bytes());
        msg
    }

    /// Canonical renewal message bound to
    /// `(custodian_pk, perimeter_id, external_forum_pk, lease_id, next_renewal_index, new_sunset_epoch)`.
    #[must_use]
    pub fn renewal_message(&self, new_sunset_epoch: u64) -> Vec<u8> {
        Self::renewal_message_for_parts(
            &self.custodian_pk,
            &self.perimeter_id,
            &self.external_forum_pk,
            &self.lease_id,
            self.renewals_used.saturating_add(1),
            new_sunset_epoch,
        )
    }

    fn renew_inner(
        &mut self,
        new_sunset_epoch: u64,
        external_counter_sig: &[u8; 64],
    ) -> Result<(), HostError> {
        if self.renewals_used >= self.max_renewals {
            return Err(HostError::LeaseViolation("max_renewals exhausted"));
        }
        if new_sunset_epoch <= self.sunset_epoch {
            return Err(HostError::LeaseViolation("new sunset_epoch must strictly advance"));
        }
        let forum_vk = VerifyingKey::from_bytes(&self.external_forum_pk)
            .map_err(|_| HostError::LeaseViolation("invalid external forum verifying key"))?;
        let msg = self.renewal_message(new_sunset_epoch);
        let sig = Signature::from_bytes(external_counter_sig);
        forum_vk
            .verify_strict(&msg, &sig)
            .map_err(|_| HostError::LeaseViolation("invalid external forum counter-signature"))?;
        self.renewals_used += 1;
        self.sunset_epoch = new_sunset_epoch;
        Ok(())
    }
}

/// Signed frontline contestation record requiring zero status discounting (`delta_status_zero`).
#[derive(Clone, PartialEq, Eq, Debug)]
pub struct ContestationRecord {
    /// Signing frontline observer/custodian public key.
    pub issuer_pk: [u8; 32],
    /// Epoch in which contestation is filed.
    pub epoch: u64,
    /// `HMAC-SHA256` seal tag of the challenged sealed tape record or institutional directive.
    pub target_seal_hash: [u8; 32],
    /// Constitutional guarantee that testimonial weight carries zero status discounting (`delta = 0`).
    pub delta_status_zero: bool,
    /// Contestation text / technical grounds.
    pub statement: Vec<u8>,
    /// Strict Ed25519 signature over `(DOMAIN_CONTESTATION || epoch || target_seal_hash || delta_status_zero || statement)`.
    pub signature: [u8; 64],
}

impl ContestationRecord {
    /// Canonical byte payload authenticated by `signature`.
    #[must_use]
    pub fn signing_payload(
        epoch: u64,
        target_seal_hash: &[u8; 32],
        delta_status_zero: bool,
        statement: &[u8],
    ) -> Vec<u8> {
        let mut msg = Vec::with_capacity(DOMAIN_CONTESTATION.len() + 41 + statement.len());
        msg.extend_from_slice(DOMAIN_CONTESTATION);
        msg.extend_from_slice(&epoch.to_le_bytes());
        msg.extend_from_slice(target_seal_hash);
        msg.push(u8::from(delta_status_zero));
        msg.extend_from_slice(statement);
        msg
    }

    /// Custodian-bound domain-separated byte payload (`DOMAIN_CONTESTATION_V2`) binding BOTH
    /// `custodian_pk` and `issuer_pk` alongside `(epoch, target_seal_hash, delta_status_zero, statement)`
    /// to prevent cross-custodian contestation replay (`R23 F6`).
    #[must_use]
    pub fn signing_payload_for_custodian(
        custodian_pk: &[u8; 32],
        issuer_pk: &[u8; 32],
        epoch: u64,
        target_seal_hash: &[u8; 32],
        delta_status_zero: bool,
        statement: &[u8],
    ) -> Vec<u8> {
        let mut msg = Vec::with_capacity(DOMAIN_CONTESTATION_V2.len() + 105 + statement.len());
        msg.extend_from_slice(DOMAIN_CONTESTATION_V2);
        msg.extend_from_slice(custodian_pk);
        msg.extend_from_slice(issuer_pk);
        msg.extend_from_slice(&epoch.to_le_bytes());
        msg.extend_from_slice(target_seal_hash);
        msg.push(u8::from(delta_status_zero));
        msg.extend_from_slice(statement);
        msg
    }

    /// Verifies `delta_status_zero == true`, non-empty statement, and strict Ed25519 signature.
    pub fn verify(&self) -> Result<(), HostError> {
        if !self.delta_status_zero || self.statement.is_empty() {
            return Err(HostError::LeaseViolation(
                "contestation requires delta_status_zero=true and non-empty statement",
            ));
        }
        let vk = VerifyingKey::from_bytes(&self.issuer_pk)
            .map_err(|_| HostError::LeaseViolation("invalid contestation issuer public key"))?;
        let payload = Self::signing_payload(
            self.epoch,
            &self.target_seal_hash,
            self.delta_status_zero,
            &self.statement,
        );
        let sig = Signature::from_bytes(&self.signature);
        vk.verify_strict(&payload, &sig)
            .map_err(|_| HostError::LeaseViolation("invalid contestation signature"))
    }

    /// Rejects custodian self-signed contestations (`issuer_pk == custodian_pk`) and enforces
    /// strict custodian-bound Ed25519 verification over [`Self::signing_payload_for_custodian`]
    /// (`DOMAIN_CONTESTATION_V2`), blocking cross-custodian replays and legacy unbound payloads.
    pub fn verify_non_self(&self, custodian_pk: &[u8; 32]) -> Result<(), HostError> {
        if &self.issuer_pk == custodian_pk {
            return Err(HostError::LeaseViolation(
                "custodian_pk cannot self-issue frontline contestations",
            ));
        }
        if !self.delta_status_zero || self.statement.is_empty() {
            return Err(HostError::LeaseViolation(
                "contestation requires delta_status_zero=true and non-empty statement",
            ));
        }
        let vk = VerifyingKey::from_bytes(&self.issuer_pk)
            .map_err(|_| HostError::LeaseViolation("invalid contestation issuer public key"))?;
        let payload = Self::signing_payload_for_custodian(
            custodian_pk,
            &self.issuer_pk,
            self.epoch,
            &self.target_seal_hash,
            self.delta_status_zero,
            &self.statement,
        );
        let sig = Signature::from_bytes(&self.signature);
        vk.verify_strict(&payload, &sig)
            .map_err(|_| HostError::LeaseViolation("invalid custodian-bound contestation signature"))
    }
}

fn parse_and_verify_certifier_rotation(
    custodian_pk: &[u8; 32],
    payload: &[u8],
    cur_tech: &mut [u8; 32],
    cur_coll: &mut [u8; 32],
    cur_cert_epoch: &mut u64,
) -> Result<bool, HostError> {
    let rotate_msg_len = DOMAIN_HALT_CERTIFIER_ROTATE.len() + 208;
    let rotate_len = rotate_msg_len + 128;
    if payload.len() != rotate_len || !payload.starts_with(DOMAIN_HALT_CERTIFIER_ROTATE) {
        return Ok(false);
    }
    let off = DOMAIN_HALT_CERTIFIER_ROTATE.len();
    let rec_cust: [u8; 32] = payload[off..off + 32]
        .try_into()
        .map_err(|_| HostError::InvalidConfiguration("corrupt rotate custodian"))?;
    if rec_cust != *custodian_pk {
        return Ok(false);
    }
    let prev_tech: [u8; 32] = payload[off + 32..off + 64]
        .try_into()
        .map_err(|_| HostError::InvalidConfiguration("corrupt rotate prev_tech"))?;
    let prev_coll: [u8; 32] = payload[off + 64..off + 96]
        .try_into()
        .map_err(|_| HostError::InvalidConfiguration("corrupt rotate prev_coll"))?;
    let rec_epoch = u64::from_le_bytes(
        payload[off + 96..off + 104]
            .try_into()
            .map_err(|_| HostError::InvalidConfiguration("corrupt rotate epoch"))?,
    );
    let next_tech: [u8; 32] = payload[off + 104..off + 136]
        .try_into()
        .map_err(|_| HostError::InvalidConfiguration("corrupt rotate next_tech"))?;
    let next_coll: [u8; 32] = payload[off + 136..off + 168]
        .try_into()
        .map_err(|_| HostError::InvalidConfiguration("corrupt rotate next_coll"))?;
    let next_firewall: [u8; 32] = payload[off + 168..off + 200]
        .try_into()
        .map_err(|_| HostError::InvalidConfiguration("corrupt rotate firewall"))?;
    let tech_sig: [u8; 64] = payload[rotate_msg_len..rotate_msg_len + 64]
        .try_into()
        .map_err(|_| HostError::InvalidConfiguration("corrupt rotate tech sig"))?;
    let coll_sig: [u8; 64] = payload[rotate_msg_len + 64..rotate_msg_len + 128]
        .try_into()
        .map_err(|_| HostError::InvalidConfiguration("corrupt rotate coll sig"))?;
    if prev_tech != *cur_tech
        || prev_coll != *cur_coll
        || rec_epoch != *cur_cert_epoch
        || next_firewall == [0_u8; 32]
        || next_tech == *custodian_pk
        || next_coll == *custodian_pk
        || next_tech == next_coll
        || (next_tech == *cur_tech && next_coll == *cur_coll)
    {
        return Err(HostError::LeaseViolation(
            "unanchored or non-monotonic certifier rotation record in CONTINGENCY_TAPE",
        ));
    }
    let prev_tech_vk =
        VerifyingKey::from_bytes(cur_tech).map_err(|_| HostError::MalformedSignature)?;
    let prev_coll_vk =
        VerifyingKey::from_bytes(cur_coll).map_err(|_| HostError::MalformedSignature)?;
    prev_tech_vk
        .verify_strict(&payload[..rotate_msg_len], &Signature::from_bytes(&tech_sig))
        .map_err(|_| HostError::MalformedSignature)?;
    prev_coll_vk
        .verify_strict(&payload[..rotate_msg_len], &Signature::from_bytes(&coll_sig))
        .map_err(|_| HostError::MalformedSignature)?;
    let _ = VerifyingKey::from_bytes(&next_tech).map_err(|_| HostError::MalformedSignature)?;
    let _ = VerifyingKey::from_bytes(&next_coll).map_err(|_| HostError::MalformedSignature)?;
    *cur_tech = next_tech;
    *cur_coll = next_coll;
    *cur_cert_epoch = cur_cert_epoch.saturating_add(1);
    Ok(true)
}

/// Discrete caregiver allostatic load carrier `W_allostatic,t` (`Ch. 42 §1.1.1`).
///
/// Accumulates emergency strain `psi_t >= 0` (`W_{t+1} = W_t + psi_t`) and enforces construction-time
/// pinned Schmitt hysteresis (`0 < floor_threshold < wake_threshold <= r0_care`, `Ch. 47`, `Ch. 95 §4`)
/// so `record_shift_wear` latches breaches immediately and `Params.vital_floor_breached` cannot be
/// bypassed via caller-supplied relaxed thresholds.
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub struct AllostaticCareLedger {
    custodian_pk: [u8; 32],
    genesis_technical_verifier_pk: [u8; 32],
    genesis_collegiate_certifier_pk: [u8; 32],
    verifier_pk: [u8; 32],
    hydrated: bool,
    policy_pinned_on_ledger: bool,
    last_ts: Option<u64>,
    recovery_seq: u64,
    r0_care: u64,
    floor_threshold: u64,
    wake_threshold: u64,
    w_allostatic: u64,
    breached_latch: bool,
}

impl AllostaticCareLedger {
    /// Initializes an unstrained caregiver ledger pinning `0 < floor_threshold < wake_threshold <= r0_care`.
    pub fn new(
        r0_care: u64,
        floor_threshold: u64,
        wake_threshold: u64,
    ) -> Result<Self, HostError> {
        if floor_threshold == 0 || wake_threshold <= floor_threshold || wake_threshold > r0_care {
            return Err(HostError::InvalidConfiguration(
                "AllostaticCareLedger requires 0 < floor_threshold < wake_threshold <= r0_care",
            ));
        }
        Ok(Self {
            custodian_pk: [0_u8; 32],
            genesis_technical_verifier_pk: [0_u8; 32],
            genesis_collegiate_certifier_pk: [0_u8; 32],
            verifier_pk: [0_u8; 32],
            hydrated: false,
            policy_pinned_on_ledger: false,
            last_ts: None,
            recovery_seq: 0,
            r0_care,
            floor_threshold,
            wake_threshold,
            w_allostatic: 0,
            breached_latch: false,
        })
    }

    /// Canonical domain-separated message signed by `verifier_pk` authorizing caregiver rest recovery
    /// bound to strictly monotonic `recovery_seq` (`F2`).
    #[must_use]
    pub fn rest_recovery_message(
        custodian_pk: &[u8; 32],
        verifier_pk: &[u8; 32],
        recovery_seq: u64,
        recovery_units: u64,
        now_secs: u64,
    ) -> Vec<u8> {
        let mut msg = Vec::with_capacity(DOMAIN_ALLOSTATIC_RECOVERY_V1.len() + 88);
        msg.extend_from_slice(DOMAIN_ALLOSTATIC_RECOVERY_V1);
        msg.extend_from_slice(custodian_pk);
        msg.extend_from_slice(verifier_pk);
        msg.extend_from_slice(&recovery_seq.to_le_bytes());
        msg.extend_from_slice(&recovery_units.to_le_bytes());
        msg.extend_from_slice(&now_secs.to_le_bytes());
        msg
    }

    /// Active technical verifier public key tracked by this allostatic care ledger.
    #[must_use]
    pub const fn verifier_pk(&self) -> [u8; 32] {
        self.verifier_pk
    }

    /// Monotonic count of verified rest-recovery seals (`0` at genesis).
    #[must_use]
    pub const fn recovery_seq(&self) -> u64 {
        self.recovery_seq
    }

    /// Opens and hydrates an [`AllostaticCareLedger`] backed by `CONTINGENCY_TAPE`, anchoring
    /// certifier rotations at genesis `(genesis_technical_verifier_pk, genesis_collegiate_certifier_pk)`,
    /// pinning threshold configuration against downgrades, and re-verifying persisted recovery seals.
    pub fn from_ledger(
        custodian_pk: [u8; 32],
        genesis_technical_verifier_pk: [u8; 32],
        genesis_collegiate_certifier_pk: [u8; 32],
        r0_care: u64,
        floor_threshold: u64,
        wake_threshold: u64,
        ledger: &CustodyLedger,
    ) -> Result<Self, HostError> {
        let mut care = Self::new(r0_care, floor_threshold, wake_threshold)?;
        care.hydrate_from_ledger(
            &custodian_pk,
            &genesis_technical_verifier_pk,
            &genesis_collegiate_certifier_pk,
            ledger,
        )?;
        care.ensure_policy_pinned(ledger, care.last_ts.unwrap_or(0))?;
        Ok(care)
    }

    fn ensure_policy_pinned(
        &mut self,
        ledger: &CustodyLedger,
        now_secs: u64,
    ) -> Result<(), HostError> {
        if self.policy_pinned_on_ledger {
            return Ok(());
        }
        let pin_len = DOMAIN_ALLOSTATIC_POLICY_PIN.len() + 32 + 24;
        let total = ledger.heads()?.contingency_total_sealed;
        for seq in 1..=total {
            let rec = ledger.read_contingency(seq)?;
            if rec.payload.len() == pin_len && rec.payload.starts_with(DOMAIN_ALLOSTATIC_POLICY_PIN)
            {
                let off = DOMAIN_ALLOSTATIC_POLICY_PIN.len();
                let rec_cust: [u8; 32] = rec.payload[off..off + 32]
                    .try_into()
                    .map_err(|_| HostError::InvalidConfiguration("corrupt allostatic pin cust"))?;
                if rec_cust != self.custodian_pk {
                    continue;
                }
                let rec_r0 = u64::from_le_bytes(
                    rec.payload[off + 32..off + 40]
                        .try_into()
                        .map_err(|_| HostError::InvalidConfiguration("corrupt allostatic pin r0"))?,
                );
                let rec_floor = u64::from_le_bytes(
                    rec.payload[off + 40..off + 48].try_into().map_err(|_| {
                        HostError::InvalidConfiguration("corrupt allostatic pin floor")
                    })?,
                );
                let rec_wake = u64::from_le_bytes(
                    rec.payload[off + 48..off + 56].try_into().map_err(|_| {
                        HostError::InvalidConfiguration("corrupt allostatic pin wake")
                    })?,
                );
                if rec_r0 != self.r0_care
                    || rec_floor != self.floor_threshold
                    || rec_wake != self.wake_threshold
                {
                    return Err(HostError::LeaseViolation(
                        "AllostaticCareLedger threshold mismatch or downgrade against pinned policy",
                    ));
                }
                self.policy_pinned_on_ledger = true;
                return Ok(());
            }
        }
        let mut payload = Vec::with_capacity(pin_len);
        payload.extend_from_slice(DOMAIN_ALLOSTATIC_POLICY_PIN);
        payload.extend_from_slice(&self.custodian_pk);
        payload.extend_from_slice(&self.r0_care.to_le_bytes());
        payload.extend_from_slice(&self.floor_threshold.to_le_bytes());
        payload.extend_from_slice(&self.wake_threshold.to_le_bytes());
        ledger.append_contingency(now_secs, now_secs, &payload)?;
        self.policy_pinned_on_ledger = true;
        Ok(())
    }

    /// Replays persisted allostatic wear and Ed25519-verified recovery events from `CONTINGENCY_TAPE`,
    /// walking `DOMAIN_HALT_CERTIFIER_ROTATE` transitions strictly forward from genesis
    /// `(genesis_technical_verifier_pk, genesis_collegiate_certifier_pk)` with epoch monotonicity
    /// so pre-rotation recovery seals remain valid while unanchored rogue edges fail closed (`F4`).
    pub fn hydrate_from_ledger(
        &mut self,
        custodian_pk: &[u8; 32],
        genesis_technical_verifier_pk: &[u8; 32],
        genesis_collegiate_certifier_pk: &[u8; 32],
        ledger: &CustodyLedger,
    ) -> Result<usize, HostError> {
        if custodian_pk == genesis_technical_verifier_pk
            || custodian_pk == genesis_collegiate_certifier_pk
            || genesis_technical_verifier_pk == genesis_collegiate_certifier_pk
        {
            return Err(HostError::LeaseViolation(
                "AllostaticCareLedger requires pairwise distinct custodian and genesis certifier keys",
            ));
        }
        let _ = VerifyingKey::from_bytes(genesis_technical_verifier_pk)
            .map_err(|_| HostError::MalformedSignature)?;
        let _ = VerifyingKey::from_bytes(genesis_collegiate_certifier_pk)
            .map_err(|_| HostError::MalformedSignature)?;
        self.hydrated = false;
        self.policy_pinned_on_ledger = false;
        self.custodian_pk = *custodian_pk;
        self.genesis_technical_verifier_pk = *genesis_technical_verifier_pk;
        self.genesis_collegiate_certifier_pk = *genesis_collegiate_certifier_pk;
        let mut cur_tech = *genesis_technical_verifier_pk;
        let mut cur_coll = *genesis_collegiate_certifier_pk;
        let mut cur_cert_epoch = 0_u64;
        self.verifier_pk = cur_tech;
        self.last_ts = None;
        self.recovery_seq = 0;
        self.w_allostatic = 0;
        self.breached_latch = false;

        let pin_len = DOMAIN_ALLOSTATIC_POLICY_PIN.len() + 32 + 24;
        let wear_len = DOMAIN_ALLOSTATIC_WEAR_V1.len() + 48;
        let rec_len = DOMAIN_ALLOSTATIC_RECOVERY_V1.len() + 88 + 64;
        let total = ledger.heads()?.contingency_total_sealed;
        let mut replayed = 0_usize;

        for seq in 1..=total {
            let rec = ledger.read_contingency(seq)?;
            if parse_and_verify_certifier_rotation(
                custodian_pk,
                &rec.payload,
                &mut cur_tech,
                &mut cur_coll,
                &mut cur_cert_epoch,
            )? {
                self.verifier_pk = cur_tech;
                replayed = replayed.saturating_add(1);
            } else if rec.payload.len() == wear_len && rec.payload.starts_with(DOMAIN_ALLOSTATIC_WEAR_V1) {
                let off = DOMAIN_ALLOSTATIC_WEAR_V1.len();
                let rec_cust: [u8; 32] = rec.payload[off..off + 32]
                    .try_into()
                    .map_err(|_| HostError::InvalidConfiguration("corrupt allostatic custodian"))?;
                if rec_cust != *custodian_pk {
                    continue;
                }
                let psi_t = u64::from_le_bytes(
                    rec.payload[off + 32..off + 40]
                        .try_into()
                        .map_err(|_| HostError::InvalidConfiguration("corrupt allostatic psi"))?,
                );
                let ts = u64::from_le_bytes(
                    rec.payload[off + 40..off + 48]
                        .try_into()
                        .map_err(|_| HostError::InvalidConfiguration("corrupt allostatic ts"))?,
                );
                if let Some(prev) = self.last_ts {
                    if ts < prev {
                        return Err(HostError::InvalidConfiguration(
                            "non-monotonic allostatic wear timestamp in CONTINGENCY_TAPE",
                        ));
                    }
                }
                self.record_shift_wear(psi_t);
                self.last_ts = Some(ts);
                replayed = replayed.saturating_add(1);
            } else if rec.payload.len() == pin_len
                && rec.payload.starts_with(DOMAIN_ALLOSTATIC_POLICY_PIN)
            {
                let off = DOMAIN_ALLOSTATIC_POLICY_PIN.len();
                let rec_cust: [u8; 32] = rec.payload[off..off + 32]
                    .try_into()
                    .map_err(|_| HostError::InvalidConfiguration("corrupt allostatic pin cust"))?;
                if rec_cust != *custodian_pk {
                    continue;
                }
                let rec_r0 = u64::from_le_bytes(
                    rec.payload[off + 32..off + 40]
                        .try_into()
                        .map_err(|_| HostError::InvalidConfiguration("corrupt allostatic pin r0"))?,
                );
                let rec_floor = u64::from_le_bytes(
                    rec.payload[off + 40..off + 48].try_into().map_err(|_| {
                        HostError::InvalidConfiguration("corrupt allostatic pin floor")
                    })?,
                );
                let rec_wake = u64::from_le_bytes(
                    rec.payload[off + 48..off + 56].try_into().map_err(|_| {
                        HostError::InvalidConfiguration("corrupt allostatic pin wake")
                    })?,
                );
                if rec_r0 != self.r0_care
                    || rec_floor != self.floor_threshold
                    || rec_wake != self.wake_threshold
                {
                    return Err(HostError::LeaseViolation(
                        "AllostaticCareLedger threshold mismatch or downgrade against pinned policy",
                    ));
                }
                self.policy_pinned_on_ledger = true;
                replayed = replayed.saturating_add(1);
            } else if rec.payload.len() == rec_len
                && rec.payload.starts_with(DOMAIN_ALLOSTATIC_RECOVERY_V1)
            {
                let off = DOMAIN_ALLOSTATIC_RECOVERY_V1.len();
                let rec_cust: [u8; 32] = rec.payload[off..off + 32]
                    .try_into()
                    .map_err(|_| HostError::InvalidConfiguration("corrupt recovery custodian"))?;
                if rec_cust != *custodian_pk {
                    continue;
                }
                let rec_ver: [u8; 32] = rec.payload[off + 32..off + 64]
                    .try_into()
                    .map_err(|_| HostError::InvalidConfiguration("corrupt recovery verifier"))?;
                if rec_ver != cur_tech {
                    return Err(HostError::LeaseViolation(
                        "unanchored or out-of-era allostatic recovery verifier in CONTINGENCY_TAPE",
                    ));
                }
                let rec_seq = u64::from_le_bytes(
                    rec.payload[off + 64..off + 72]
                        .try_into()
                        .map_err(|_| HostError::InvalidConfiguration("corrupt recovery seq"))?,
                );
                if rec_seq != self.recovery_seq.saturating_add(1) {
                    return Err(HostError::LeaseViolation(
                        "non-sequential or replayed allostatic recovery_seq in CONTINGENCY_TAPE",
                    ));
                }
                let recovery_units = u64::from_le_bytes(
                    rec.payload[off + 72..off + 80]
                        .try_into()
                        .map_err(|_| HostError::InvalidConfiguration("corrupt recovery units"))?,
                );
                let ts = u64::from_le_bytes(
                    rec.payload[off + 80..off + 88]
                        .try_into()
                        .map_err(|_| HostError::InvalidConfiguration("corrupt recovery ts"))?,
                );
                let sig: [u8; 64] = rec.payload[off + 88..off + 152]
                    .try_into()
                    .map_err(|_| HostError::InvalidConfiguration("corrupt recovery sig"))?;
                if let Some(prev) = self.last_ts {
                    if ts < prev {
                        return Err(HostError::InvalidConfiguration(
                            "non-monotonic allostatic recovery timestamp in CONTINGENCY_TAPE",
                        ));
                    }
                }
                let vk = VerifyingKey::from_bytes(&rec_ver)
                    .map_err(|_| HostError::MalformedSignature)?;
                let msg =
                    Self::rest_recovery_message(custodian_pk, &rec_ver, rec_seq, recovery_units, ts);
                vk.verify_strict(&msg, &Signature::from_bytes(&sig))
                    .map_err(|_| HostError::MalformedSignature)?;
                let _ = self.record_rest_recovery(recovery_units);
                self.recovery_seq = rec_seq;
                self.last_ts = Some(ts);
                replayed = replayed.saturating_add(1);
            }
        }
        self.hydrated = true;
        Ok(replayed)
    }

    /// Persists step wear `psi_t` to `CONTINGENCY_TAPE` BEFORE mutating RAM, returning updated `vital_floor_breached()`.
    pub fn record_shift_wear_persisted(
        &mut self,
        custodian_pk: &[u8; 32],
        psi_t: u64,
        now_secs: u64,
        ledger: &CustodyLedger,
    ) -> Result<bool, HostError> {
        if !self.hydrated || *custodian_pk != self.custodian_pk {
            return Err(HostError::LeaseViolation(
                "AllostaticCareLedger must be hydrated and bound to custodian_pk",
            ));
        }
        if let Some(prev) = self.last_ts {
            if now_secs < prev {
                return Err(HostError::InvalidConfiguration(
                    "non-monotonic allostatic care timestamp rejected",
                ));
            }
        }
        let mut payload = Vec::with_capacity(DOMAIN_ALLOSTATIC_WEAR_V1.len() + 48);
        payload.extend_from_slice(DOMAIN_ALLOSTATIC_WEAR_V1);
        payload.extend_from_slice(custodian_pk);
        payload.extend_from_slice(&psi_t.to_le_bytes());
        payload.extend_from_slice(&now_secs.to_le_bytes());
        ledger.append_contingency(now_secs, now_secs, &payload)?;
        self.record_shift_wear(psi_t);
        self.last_ts = Some(now_secs);
        Ok(self.vital_floor_breached())
    }

    /// Re-synchronizes [`Self::verifier_pk`] from persisted `DOMAIN_HALT_CERTIFIER_ROTATE`
    /// transitions anchored at genesis keys on `CONTINGENCY_TAPE`, ensuring live certifier
    /// rotations take effect immediately without daemon restart (`R23 F5`).
    pub fn sync_verifier_from_ledger(&mut self, ledger: &CustodyLedger) -> Result<[u8; 32], HostError> {
        if !self.hydrated {
            return Err(HostError::LeaseViolation(
                "AllostaticCareLedger must be hydrated before syncing certifiers",
            ));
        }
        let mut cur_tech = self.genesis_technical_verifier_pk;
        let mut cur_coll = self.genesis_collegiate_certifier_pk;
        let mut cur_cert_epoch = 0_u64;
        let total = ledger.heads()?.contingency_total_sealed;
        for seq in 1..=total {
            let rec = ledger.read_contingency(seq)?;
            let _ = parse_and_verify_certifier_rotation(
                &self.custodian_pk,
                &rec.payload,
                &mut cur_tech,
                &mut cur_coll,
                &mut cur_cert_epoch,
            )?;
        }
        self.verifier_pk = cur_tech;
        Ok(cur_tech)
    }

    /// Verifies external verifier Ed25519 signature over [`Self::rest_recovery_message`] and
    /// persists recovery BEFORE updating Schmitt hysteresis state, returning updated `vital_floor_breached()`.
    pub fn record_rest_recovery_persisted(
        &mut self,
        custodian_pk: &[u8; 32],
        verifier_pk: &[u8; 32],
        recovery_units: u64,
        now_secs: u64,
        verifier_sig: &[u8; 64],
        ledger: &CustodyLedger,
    ) -> Result<bool, HostError> {
        if !self.hydrated || *custodian_pk != self.custodian_pk {
            return Err(HostError::LeaseViolation(
                "AllostaticCareLedger must be hydrated and bound to custodian_pk",
            ));
        }
        let _ = self.sync_verifier_from_ledger(ledger)?;
        if *verifier_pk != self.verifier_pk {
            return Err(HostError::LeaseViolation(
                "AllostaticCareLedger verifier_pk does not match active technical verifier",
            ));
        }
        if let Some(prev) = self.last_ts {
            if now_secs < prev {
                return Err(HostError::InvalidConfiguration(
                    "non-monotonic allostatic care timestamp rejected",
                ));
            }
        }
        let next_seq = self
            .recovery_seq
            .checked_add(1)
            .ok_or(HostError::InvalidConfiguration("allostatic recovery_seq overflow"))?;
        let vk = VerifyingKey::from_bytes(verifier_pk)
            .map_err(|_| HostError::MalformedSignature)?;
        let msg = Self::rest_recovery_message(
            custodian_pk,
            verifier_pk,
            next_seq,
            recovery_units,
            now_secs,
        );
        vk.verify_strict(&msg, &Signature::from_bytes(verifier_sig))
            .map_err(|_| HostError::MalformedSignature)?;

        let mut payload = Vec::with_capacity(msg.len() + 64);
        payload.extend_from_slice(&msg);
        payload.extend_from_slice(verifier_sig);
        ledger.append_contingency(now_secs, now_secs, &payload)?;
        let breached = self.record_rest_recovery(recovery_units);
        self.recovery_seq = next_seq;
        self.last_ts = Some(now_secs);
        Ok(breached)
    }

    /// Pinned vital breach floor threshold (`0 < floor_threshold < wake_threshold`).
    #[must_use]
    pub const fn floor_threshold(&self) -> u64 {
        self.floor_threshold
    }

    /// Pinned Schmitt hysteresis wake threshold (`floor_threshold < wake_threshold <= r0_care`).
    #[must_use]
    pub const fn wake_threshold(&self) -> u64 {
        self.wake_threshold
    }

    /// Accumulates non-negative step strain `psi_t` monotonically (`W_{t+1} = W_t + psi_t`),
    /// latching `breached_latch` immediately whenever `s_vital_care() < floor_threshold`.
    pub fn record_shift_wear(&mut self, psi_t: u64) {
        self.w_allostatic = self.w_allostatic.saturating_add(psi_t);
        if self.s_vital_care() < self.floor_threshold {
            self.breached_latch = true;
        }
    }

    /// Cumulative recorded wear `W_allostatic,t`.
    #[must_use]
    pub const fn w_allostatic(&self) -> u64 {
        self.w_allostatic
    }

    /// Remaining caregiver vital endurance `S_vital,t^care = max(0, R_0^care - W_allostatic,t)`.
    #[must_use]
    pub const fn s_vital_care(&self) -> u64 {
        self.r0_care.saturating_sub(self.w_allostatic)
    }

    /// Returns `true` when remaining care endurance fell below pinned `floor_threshold` or Schmitt
    /// recovery hysteresis has not yet cleared `wake_threshold`, signalling `stoch_core::Params.vital_floor_breached`.
    #[must_use]
    pub const fn vital_floor_breached(&self) -> bool {
        self.breached_latch || self.s_vital_care() < self.floor_threshold
    }

    /// Applies bounded caregiver rest/recovery (`W_{t+1} = max(0, W_t - recovery_units)`)
    /// under pinned asymmetric Schmitt hysteresis (`wake_threshold > floor_threshold`, Cap. 47/95).
    pub fn record_rest_recovery(&mut self, recovery_units: u64) -> bool {
        let was_breached = self.breached_latch || self.s_vital_care() < self.floor_threshold;
        self.w_allostatic = self.w_allostatic.saturating_sub(recovery_units);
        let s_vital_care = self.s_vital_care();
        self.breached_latch = if s_vital_care < self.floor_threshold {
            true
        } else if was_breached {
            s_vital_care < self.wake_threshold
        } else {
            false
        };
        self.vital_floor_breached()
    }
}

/// Externally attested counter-inductive reopening proof binding funded anti-churn escrow and a
/// strict superset frame digest (`F6(c)`).
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub struct ReopenEscrowAttestation {
    /// Allowlisted external escrow/frame verifier verifying key (`!= custodian_pk`).
    pub escrow_verifier_pk: [u8; 32],
    /// Attested escrow deposit passed through to `CustodyLedger::append_counter_inductive_reopen`.
    pub escrow_deposit: u64,
    /// Non-zero commitment to the strict superset frame (`S_sup`) justifying reopening.
    pub superset_frame_digest: [u8; 32],
    /// Downstream sealed `CONTROL_TAPE` sequence number being reopened (`>= 1`).
    pub prior_control_seq: u64,
    /// Strictly sequential expected `REOPEN_LOG` sequence number (`reopen_total + 1`), preventing replay (`F6`).
    pub expected_reopen_seq: u64,
    /// Bitemporal event validity timestamp (`>= prior_control.valid_ts` and `<= tx_ts`).
    pub valid_ts: u64,
    /// Bitemporal transaction timestamp (`>= prior_control.tx_ts`).
    pub tx_ts: u64,
    /// Strict Ed25519 signature by `escrow_verifier_pk` over [`Self::signing_payload`].
    pub escrow_verifier_sig: [u8; 64],
}

impl ReopenEscrowAttestation {
    /// Canonical domain-separated payload committing custodian, verifier, control seal, monotonic
    /// expected reopen sequence, timestamps, escrow amount, superset frame digest, and `BLAKE3(rationale)`.
    #[allow(clippy::too_many_arguments)]
    #[must_use]
    pub fn signing_payload(
        custodian_pk: &[u8; 32],
        escrow_verifier_pk: &[u8; 32],
        prior_control_seq: u64,
        expected_reopen_seq: u64,
        valid_ts: u64,
        tx_ts: u64,
        escrow_deposit: u64,
        superset_frame_digest: &[u8; 32],
        rationale: &[u8],
    ) -> Vec<u8> {
        let rationale_hash = *blake3::hash(rationale).as_bytes();
        let mut msg = Vec::with_capacity(DOMAIN_REOPEN_ESCROW_V1.len() + 168);
        msg.extend_from_slice(DOMAIN_REOPEN_ESCROW_V1);
        msg.extend_from_slice(custodian_pk);
        msg.extend_from_slice(escrow_verifier_pk);
        msg.extend_from_slice(&prior_control_seq.to_le_bytes());
        msg.extend_from_slice(&expected_reopen_seq.to_le_bytes());
        msg.extend_from_slice(&valid_ts.to_le_bytes());
        msg.extend_from_slice(&tx_ts.to_le_bytes());
        msg.extend_from_slice(&escrow_deposit.to_le_bytes());
        msg.extend_from_slice(superset_frame_digest);
        msg.extend_from_slice(&rationale_hash);
        msg
    }
}

/// Cryptographically verifies an allowlisted external verifier's escrow and superset-frame
/// attestation before invoking `CustodyLedger::append_counter_inductive_reopen` and sealing the
/// attestation record onto `CONTINGENCY_TAPE` (`F6(c)`).
pub fn verify_and_append_counter_inductive_reopen(
    ledger: &CustodyLedger,
    custodian_pk: &[u8; 32],
    attested_escrow_verifiers: &BTreeSet<[u8; 32]>,
    attestation: &ReopenEscrowAttestation,
    rationale: &[u8],
) -> Result<stoch_custody::CounterInductiveReopen, HostError> {
    if attested_escrow_verifiers.is_empty() || attested_escrow_verifiers.contains(custodian_pk) {
        return Err(HostError::LeaseViolation(
            "attested escrow verifier registry must be non-empty and disjoint from custodian_pk",
        ));
    }
    if attestation.escrow_verifier_pk == *custodian_pk
        || !attested_escrow_verifiers.contains(&attestation.escrow_verifier_pk)
    {
        return Err(HostError::LeaseViolation(
            "reopen escrow verifier_pk is unregistered or equals custodian_pk",
        ));
    }
    if attestation.escrow_deposit == 0 || attestation.superset_frame_digest == [0_u8; 32] {
        return Err(HostError::LeaseViolation(
            "counter-inductive reopen requires positive escrow_deposit and non-zero superset_frame_digest",
        ));
    }
    let next_reopen_seq = ledger
        .heads()?
        .reopen_total
        .checked_add(1)
        .ok_or(HostError::InvalidConfiguration("reopen_total overflow"))?;
    if attestation.expected_reopen_seq != next_reopen_seq {
        return Err(HostError::LeaseViolation(
            "counter-inductive reopen attestation expected_reopen_seq mismatch or replay",
        ));
    }
    let vk = VerifyingKey::from_bytes(&attestation.escrow_verifier_pk)
        .map_err(|_| HostError::MalformedSignature)?;
    let msg = ReopenEscrowAttestation::signing_payload(
        custodian_pk,
        &attestation.escrow_verifier_pk,
        attestation.prior_control_seq,
        attestation.expected_reopen_seq,
        attestation.valid_ts,
        attestation.tx_ts,
        attestation.escrow_deposit,
        &attestation.superset_frame_digest,
        rationale,
    );
    vk.verify_strict(&msg, &Signature::from_bytes(&attestation.escrow_verifier_sig))
        .map_err(|_| HostError::MalformedSignature)?;

    let reopen = ledger.append_counter_inductive_reopen(
        attestation.valid_ts,
        attestation.tx_ts,
        attestation.escrow_deposit,
        attestation.prior_control_seq,
        rationale,
    )?;

    let mut seal = Vec::with_capacity(DOMAIN_REOPEN_ATTEST_SEAL_V1.len() + 184);
    seal.extend_from_slice(DOMAIN_REOPEN_ATTEST_SEAL_V1);
    seal.extend_from_slice(custodian_pk);
    seal.extend_from_slice(&reopen.seq.to_le_bytes());
    seal.extend_from_slice(&attestation.escrow_verifier_pk);
    seal.extend_from_slice(&attestation.prior_control_seq.to_le_bytes());
    seal.extend_from_slice(&attestation.escrow_deposit.to_le_bytes());
    seal.extend_from_slice(&attestation.superset_frame_digest);
    seal.extend_from_slice(&attestation.escrow_verifier_sig);
    ledger.append_contingency(attestation.tx_ts, attestation.tx_ts, &seal)?;
    Ok(reopen)
}

/// Canonical domain-separated payload signed by BOTH active external certifiers
/// (`technical_verifier_pk` and `collegiate_certifier_pk`) at `certifier_epoch` to close an
/// active `T1` counter-inductive reopening quarantine (`R23 F1`).
#[must_use]
#[allow(clippy::too_many_arguments)]
pub fn counter_inductive_reopen_close_message(
    custodian_pk: &[u8; 32],
    technical_verifier_pk: &[u8; 32],
    collegiate_certifier_pk: &[u8; 32],
    certifier_epoch: u64,
    reopen_seq: u64,
    closure_digest: &[u8; 32],
    now_secs: u64,
) -> Vec<u8> {
    let mut msg = Vec::with_capacity(DOMAIN_REOPEN_CLOSE_V1.len() + 152);
    msg.extend_from_slice(DOMAIN_REOPEN_CLOSE_V1);
    msg.extend_from_slice(custodian_pk);
    msg.extend_from_slice(technical_verifier_pk);
    msg.extend_from_slice(collegiate_certifier_pk);
    msg.extend_from_slice(&certifier_epoch.to_le_bytes());
    msg.extend_from_slice(&reopen_seq.to_le_bytes());
    msg.extend_from_slice(closure_digest);
    msg.extend_from_slice(&now_secs.to_le_bytes());
    msg
}

/// Replays `DOMAIN_HALT_CERTIFIER_ROTATE` and `DOMAIN_REOPEN_CLOSE_V1` records on `CONTINGENCY_TAPE`
/// chronologically from genesis certifier keys and returns `Some(reopen_total)` whenever
/// `REOPEN_LOG` has an unclosed `T1` counter-inductive reopening (`R23 F1`).
pub fn active_counter_inductive_reopen_seq(
    custodian_pk: &[u8; 32],
    genesis_technical_verifier_pk: &[u8; 32],
    genesis_collegiate_certifier_pk: &[u8; 32],
    ledger: &CustodyLedger,
) -> Result<Option<u64>, HostError> {
    if custodian_pk == genesis_technical_verifier_pk
        || custodian_pk == genesis_collegiate_certifier_pk
        || genesis_technical_verifier_pk == genesis_collegiate_certifier_pk
    {
        return Err(HostError::LeaseViolation(
            "reopen quarantine requires pairwise distinct custodian and genesis certifier keys",
        ));
    }
    let _ = VerifyingKey::from_bytes(genesis_technical_verifier_pk)
        .map_err(|_| HostError::MalformedSignature)?;
    let _ = VerifyingKey::from_bytes(genesis_collegiate_certifier_pk)
        .map_err(|_| HostError::MalformedSignature)?;
    let heads = ledger.heads()?;
    let reopen_total = heads.reopen_total;
    let total = heads.contingency_total_sealed;

    let mut cur_tech = *genesis_technical_verifier_pk;
    let mut cur_coll = *genesis_collegiate_certifier_pk;
    let mut cur_cert_epoch = 0_u64;
    let mut highest_closed = 0_u64;

    let close_msg_len = DOMAIN_REOPEN_CLOSE_V1.len() + 152;
    let close_rec_len = close_msg_len + 128;

    for seq in 1..=total {
        let rec = ledger.read_contingency(seq)?;
        if parse_and_verify_certifier_rotation(
            custodian_pk,
            &rec.payload,
            &mut cur_tech,
            &mut cur_coll,
            &mut cur_cert_epoch,
        )? {
            continue;
        }
        if rec.payload.len() == close_rec_len && rec.payload.starts_with(DOMAIN_REOPEN_CLOSE_V1) {
            let off = DOMAIN_REOPEN_CLOSE_V1.len();
            let rec_cust: [u8; 32] = rec.payload[off..off + 32]
                .try_into()
                .map_err(|_| HostError::InvalidConfiguration("corrupt reopen close custodian"))?;
            if rec_cust != *custodian_pk {
                continue;
            }
            let rec_tech: [u8; 32] = rec.payload[off + 32..off + 64]
                .try_into()
                .map_err(|_| HostError::InvalidConfiguration("corrupt reopen close tech"))?;
            let rec_coll: [u8; 32] = rec.payload[off + 64..off + 96]
                .try_into()
                .map_err(|_| HostError::InvalidConfiguration("corrupt reopen close coll"))?;
            let rec_cert_epoch = u64::from_le_bytes(
                rec.payload[off + 96..off + 104]
                    .try_into()
                    .map_err(|_| HostError::InvalidConfiguration("corrupt reopen close cert_epoch"))?,
            );
            let rec_reopen_seq = u64::from_le_bytes(
                rec.payload[off + 104..off + 112]
                    .try_into()
                    .map_err(|_| HostError::InvalidConfiguration("corrupt reopen close seq"))?,
            );
            let rec_digest: [u8; 32] = rec.payload[off + 112..off + 144]
                .try_into()
                .map_err(|_| HostError::InvalidConfiguration("corrupt reopen close digest"))?;
            let tech_sig: [u8; 64] = rec.payload[close_msg_len..close_msg_len + 64]
                .try_into()
                .map_err(|_| HostError::InvalidConfiguration("corrupt reopen close tech_sig"))?;
            let coll_sig: [u8; 64] = rec.payload[close_msg_len + 64..close_msg_len + 128]
                .try_into()
                .map_err(|_| HostError::InvalidConfiguration("corrupt reopen close coll_sig"))?;
            if rec_tech != cur_tech
                || rec_coll != cur_coll
                || rec_cert_epoch != cur_cert_epoch
                || rec_digest == [0_u8; 32]
                || rec_reopen_seq <= highest_closed
                || rec_reopen_seq > reopen_total
            {
                return Err(HostError::LeaseViolation(
                    "invalid, stale, or out-of-era counter-inductive reopen closure in CONTINGENCY_TAPE",
                ));
            }
            let tech_vk =
                VerifyingKey::from_bytes(&cur_tech).map_err(|_| HostError::MalformedSignature)?;
            let coll_vk =
                VerifyingKey::from_bytes(&cur_coll).map_err(|_| HostError::MalformedSignature)?;
            tech_vk
                .verify_strict(
                    &rec.payload[..close_msg_len],
                    &Signature::from_bytes(&tech_sig),
                )
                .map_err(|_| HostError::MalformedSignature)?;
            coll_vk
                .verify_strict(
                    &rec.payload[..close_msg_len],
                    &Signature::from_bytes(&coll_sig),
                )
                .map_err(|_| HostError::MalformedSignature)?;
            highest_closed = rec_reopen_seq;
        }
    }

    if reopen_total > highest_closed {
        Ok(Some(reopen_total))
    } else {
        Ok(None)
    }
}

/// Verifies dual Ed25519 external certifier approval over
/// [`counter_inductive_reopen_close_message`] and seals the closure record onto
/// `CONTINGENCY_TAPE`, clearing an active `T1` counter-inductive reopening quarantine (`R23 F1`).
#[allow(clippy::too_many_arguments)]
pub fn verify_and_close_counter_inductive_reopen(
    ledger: &CustodyLedger,
    halt_latch: &AlgedonicHaltLatch,
    reopen_seq: u64,
    closure_digest: &[u8; 32],
    now_secs: u64,
    technical_sig: &[u8; 64],
    collegiate_sig: &[u8; 64],
) -> Result<u64, HostError> {
    if !halt_latch.is_hydrated() {
        return Err(HostError::LeaseViolation(
            "AlgedonicHaltLatch must be hydrated to close counter-inductive reopen",
        ));
    }
    if reopen_seq == 0 || *closure_digest == [0_u8; 32] {
        return Err(HostError::LeaseViolation(
            "counter-inductive reopen closure requires positive reopen_seq and non-zero closure_digest",
        ));
    }
    let active_seq = active_counter_inductive_reopen_seq(
        &halt_latch.custodian_pk(),
        &halt_latch.genesis_technical_verifier_pk(),
        &halt_latch.genesis_collegiate_certifier_pk(),
        ledger,
    )?;
    if active_seq != Some(reopen_seq) {
        return Err(HostError::LeaseViolation(
            "reopen_seq does not match active unclosed counter-inductive reopening",
        ));
    }
    let msg = counter_inductive_reopen_close_message(
        &halt_latch.custodian_pk(),
        &halt_latch.technical_verifier_pk(),
        &halt_latch.collegiate_certifier_pk(),
        halt_latch.certifier_epoch(),
        reopen_seq,
        closure_digest,
        now_secs,
    );
    let tech_vk = VerifyingKey::from_bytes(&halt_latch.technical_verifier_pk())
        .map_err(|_| HostError::MalformedSignature)?;
    let coll_vk = VerifyingKey::from_bytes(&halt_latch.collegiate_certifier_pk())
        .map_err(|_| HostError::MalformedSignature)?;
    tech_vk
        .verify_strict(&msg, &Signature::from_bytes(technical_sig))
        .map_err(|_| HostError::MalformedSignature)?;
    coll_vk
        .verify_strict(&msg, &Signature::from_bytes(collegiate_sig))
        .map_err(|_| HostError::MalformedSignature)?;

    let mut payload = Vec::with_capacity(msg.len() + 128);
    payload.extend_from_slice(&msg);
    payload.extend_from_slice(technical_sig);
    payload.extend_from_slice(collegiate_sig);
    ledger.append_contingency(now_secs, now_secs, &payload)?;
    Ok(reopen_seq)
}

/// Cryptographically signed external-forum attestation governing Ch. 40 §5
/// non-confiscatory peaceful lineage exit (`T7`), distinct from local ceremony
/// abstentions in [`ForkLocalLineage::r2_refuse`].
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub struct LineageExitAttestation {
    /// Custodian key of the risk-bearing principal bound under exit accountability.
    pub custodian_pk: [u8; 32],
    /// Exact `BASIN_RECEIPTS` identifier bound to clean exit (`[0; 32]` on default-bond obstruction).
    pub basin_receipt_id: [u8; 32],
    /// Independent external accountability forum verifying key (`!= custodian_pk`).
    pub external_forum_pk: [u8; 32],
    /// External forum Ed25519 signature over [`LineageExitAttestation::signing_payload`].
    pub external_forum_sig: [u8; 64],
    /// Pro-rata environmental and `Theta_basin` decommissioning liabilities settled.
    pub pro_rata_liability_settled: bool,
    /// Funded external basin-audit / decommissioning escrow amount (millionths of unit).
    pub escrow_deposited_millionths: i64,
    /// Required independent baseline escrow amount (millionths > 0).
    pub required_escrow_millionths: i64,
    /// Conservative default bond charged to an obstructing dominant principal (`>= required`).
    pub conservative_default_bond_charged_millionths: i64,
    /// Independent external-forum finding that the exiting unit obstructed the audit.
    pub exiting_unit_obstruction_found: bool,
    /// Dominant risk-bearing principal stalled audit access or missed opening-deadline escrow.
    pub principal_obstructing_past_deadline: bool,
    /// Audit scope restricted strictly to biophysical spillover without extracting `FPIC` knowledge.
    pub fpic_biophysical_scope_only: bool,
    /// Monotonic epoch of independent external-forum certification.
    pub certified_epoch: u64,
}

impl LineageExitAttestation {
    /// Canonical domain-separated signing payload verified strictly against `external_forum_pk`.
    #[must_use]
    pub fn signing_payload(&self, target_id: &[u8; 32]) -> Vec<u8> {
        let mut msg = Vec::with_capacity(DOMAIN_LINEAGE_EXIT.len() + 164);
        msg.extend_from_slice(DOMAIN_LINEAGE_EXIT);
        msg.extend_from_slice(target_id);
        msg.extend_from_slice(&self.custodian_pk);
        msg.extend_from_slice(&self.basin_receipt_id);
        msg.extend_from_slice(&self.external_forum_pk);
        msg.push(u8::from(self.pro_rata_liability_settled));
        msg.extend_from_slice(&self.escrow_deposited_millionths.to_le_bytes());
        msg.extend_from_slice(&self.required_escrow_millionths.to_le_bytes());
        msg.extend_from_slice(&self.conservative_default_bond_charged_millionths.to_le_bytes());
        msg.push(u8::from(self.exiting_unit_obstruction_found));
        msg.push(u8::from(self.principal_obstructing_past_deadline));
        msg.push(u8::from(self.fpic_biophysical_scope_only));
        msg.extend_from_slice(&self.certified_epoch.to_le_bytes());
        msg
    }
}

/// Authorized append-only custody outcome for Ch. 40 §5 peaceful lineage branching.
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum LineageExitOutcome {
    /// Exit authorized cleanly with verified `BASIN_RECEIPTS`, settled liabilities, and full escrow.
    AuthorizedCleanExit {
        /// Monotonic append-only contingency tape sequence recording this irreversible exit.
        custody_seq: u64,
        /// `RFC 2104 HMAC-SHA256` seal hash on the custody tape entry.
        record_hash: [u8; 32],
    },
    /// Dominant principal stalled past deadline; exit proceeds on conservative default bounds
    /// while actively latching [`AlgedonicHaltLatch`] on the obstructing principal.
    CertifiedOnConservativeDefault {
        /// Monotonic append-only contingency tape sequence recording this exit and bond charge.
        custody_seq: u64,
        /// `RFC 2104 HMAC-SHA256` seal hash on the custody tape entry.
        record_hash: [u8; 32],
        /// Confirmation that `AlgedonicHaltLatch` is actively engaged on the principal.
        principal_halt_latched: bool,
    },
}

/// Operations managing non-coercive peaceful lineage branching without Byzantine sanctions.
///
/// [`ForkLocalLineage::r2_refuse`], [`ForkLocalLineage::r2_unrefuse`], and
/// [`ForkLocalLineage::remaining_quorum_viable`] govern reversible local ceremony abstentions
/// (`HyParView` `r2-refuse`), whereas institutional peaceful lineage exit (`Ch. 40 §5`) records an
/// immutable append-only contingency seal via [`ForkLocalLineage::authorize_lineage_exit`].
pub struct ForkLocalLineage;

impl ForkLocalLineage {
    /// Persists a local ceremony abstention (`r2-refuse`) against `target_id` without spending
    /// any `UCAN` authorization token in `SPENT_UCANS`.
    pub fn r2_refuse(ledger: &CustodyLedger, target_id: &[u8; 32]) -> Result<(), HostError> {
        ledger.refuse_r2_target(target_id)?;
        Ok(())
    }

    /// Authorizes institutional peaceful lineage exit (`Ch. 40 §5`) gated strictly on a pre-registered
    /// external-forum public key (`attested_external_forums`), signed external-forum attestation
    /// binding `custodian_pk` + `basin_receipt_id`, exit uniqueness on `CONTINGENCY_TAPE`, zero
    /// exiting-unit obstruction findings, `FPIC` biophysical-only scope, attested community issuer
    /// membership with strictly positive `theta_basin_millionths > 0`, settled pro-rata liabilities
    /// plus full escrow (latching `principal_halt_latch` if clean-exit escrow falls short), or
    /// conservative-default certification latching [`AlgedonicHaltLatch`] on an obstructing principal.
    #[allow(clippy::too_many_arguments)]
    pub fn authorize_lineage_exit(
        ledger: &CustodyLedger,
        target_id: &[u8; 32],
        custodian_pk: &[u8; 32],
        attested_community_issuers: &BTreeSet<[u8; 32]>,
        attested_external_forums: &BTreeSet<[u8; 32]>,
        basin_receipt_id: Option<&[u8; 32]>,
        attestation: &LineageExitAttestation,
        principal_halt_latch: &mut AlgedonicHaltLatch,
        now_ts: u64,
        metrics: &LockFreeMetrics,
    ) -> Result<LineageExitOutcome, HostError> {
        if attested_community_issuers.is_empty() || attested_community_issuers.contains(custodian_pk)
        {
            return Err(HostError::LeaseViolation(
                "attested community issuer registry must be non-empty and disjoint from custodian_pk",
            ));
        }
        if attested_external_forums.is_empty() || attested_external_forums.contains(custodian_pk) {
            return Err(HostError::LeaseViolation(
                "attested external forum registry must be non-empty and disjoint from custodian_pk",
            ));
        }
        if !attested_external_forums.contains(&attestation.external_forum_pk) {
            return Err(HostError::LeaseViolation(
                "attestation external_forum_pk is not registered in attested_external_forums",
            ));
        }
        if attestation.external_forum_pk == *custodian_pk
            || attestation.custodian_pk != *custodian_pk
            || principal_halt_latch.custodian_pk() != *custodian_pk
        {
            return Err(HostError::LeaseViolation(
                "lineage exit attestation failed custodian or external-forum key binding",
            ));
        }
        let forum_vk = VerifyingKey::from_bytes(&attestation.external_forum_pk)
            .map_err(|_| HostError::MalformedSignature)?;
        let forum_msg = attestation.signing_payload(target_id);
        forum_vk
            .verify_strict(&forum_msg, &Signature::from_bytes(&attestation.external_forum_sig))
            .map_err(|_| HostError::MalformedSignature)?;

        if attestation.required_escrow_millionths <= 0 {
            return Err(HostError::InvalidConfiguration(
                "lineage exit requires positive required_escrow_millionths",
            ));
        }
        // Reject replay across ALL persisted CONTINGENCY_TAPE institutional exit seals (even across R0 rollback).
        let total_cont = ledger.heads()?.contingency_total_sealed;
        for seq in 1..=total_cont {
            let rec = ledger.read_contingency(seq)?;
            if rec.payload.len() >= DOMAIN_EXIT_CUSTODY.len() + 32
                && rec.payload.starts_with(DOMAIN_EXIT_CUSTODY)
                && &rec.payload[DOMAIN_EXIT_CUSTODY.len()..DOMAIN_EXIT_CUSTODY.len() + 32]
                    == target_id
            {
                return Err(HostError::LeaseViolation(
                    "lineage exit already recorded for target_id",
                ));
            }
        }
        if attestation.exiting_unit_obstruction_found {
            return Err(HostError::LeaseViolation(
                "exiting unit obstruction blocks peaceful lineage exit",
            ));
        }
        if !attestation.fpic_biophysical_scope_only {
            return Err(HostError::LeaseViolation(
                "lineage exit audit must preserve FPIC biophysical scope",
            ));
        }
        if attestation.principal_obstructing_past_deadline {
            if attestation.conservative_default_bond_charged_millionths
                < attestation.required_escrow_millionths
            {
                return Err(HostError::LeaseViolation(
                    "conservative default bond charge below required escrow baseline",
                ));
            }
            principal_halt_latch.latch_governance_halt_persisted(now_ts, ledger, metrics)?;
            let mut payload = Vec::with_capacity(DOMAIN_EXIT_CUSTODY.len() + 73);
            payload.extend_from_slice(DOMAIN_EXIT_CUSTODY);
            payload.extend_from_slice(target_id);
            payload.push(1);
            payload.extend_from_slice(
                &attestation
                    .conservative_default_bond_charged_millionths
                    .to_le_bytes(),
            );
            payload.extend_from_slice(&attestation.certified_epoch.to_le_bytes());
            let rec = ledger.append_contingency(now_ts, now_ts, &payload)?;
            return Ok(LineageExitOutcome::CertifiedOnConservativeDefault {
                custody_seq: rec.seq,
                record_hash: rec.seal_hash,
                principal_halt_latched: principal_halt_latch.is_latched(),
            });
        }

        if attestation.escrow_deposited_millionths < attestation.required_escrow_millionths {
            principal_halt_latch.latch_governance_halt_persisted(now_ts, ledger, metrics)?;
            let mut halt_note = Vec::with_capacity(80);
            halt_note.extend_from_slice(b"stoch-host/exit-escrow-default/v1");
            halt_note.extend_from_slice(target_id);
            ledger.append_contingency(now_ts, now_ts, &halt_note)?;
            return Err(HostError::LeaseViolation(
                "exit escrow deposited below required baseline; principal halted",
            ));
        }
        if !attestation.pro_rata_liability_settled {
            return Err(HostError::LeaseViolation(
                "pro-rata decommissioning liabilities remain unsettled",
            ));
        }
        let receipt_id = basin_receipt_id.ok_or(HostError::LeaseViolation(
            "missing HMAC-verified BASIN_RECEIPTS attestation",
        ))?;
        if *receipt_id != attestation.basin_receipt_id {
            return Err(HostError::LeaseViolation(
                "basin_receipt_id unbound or mismatched in signed exit attestation",
            ));
        }
        let basin_rec = ledger.read_basin_attestation(receipt_id)?;
        if basin_rec.envelope_digest != *target_id
            || !basin_rec.fpic_granted
            || !basin_rec.delta_status_zero
            || basin_rec.valid_ts > now_ts
            || basin_rec.tx_ts >= now_ts
            || now_ts >= basin_rec.expires_at_ts
            || basin_rec.theta_basin_millionths <= 0
            || !attested_community_issuers.contains(&basin_rec.issuer_pk)
        {
            return Err(HostError::LeaseViolation(
                "basin attestation failed scope, positive theta_basin, timing, or community registry checks",
            ));
        }
        let basin_input = BasinAttestationInput {
            receipt_id: basin_rec.receipt_id,
            step_seq: basin_rec.step_seq,
            issuer_pk: basin_rec.issuer_pk,
            fpic_granted: basin_rec.fpic_granted,
            delta_status_zero: basin_rec.delta_status_zero,
            envelope_digest: basin_rec.envelope_digest,
            valid_ts: basin_rec.valid_ts,
            tx_ts: basin_rec.tx_ts,
            expires_at_ts: basin_rec.expires_at_ts,
            theta_basin_millionths: basin_rec.theta_basin_millionths,
            issuer_sig: basin_rec.issuer_sig,
        };
        let issuer_vk = VerifyingKey::from_bytes(&basin_rec.issuer_pk)
            .map_err(|_| HostError::MalformedSignature)?;
        let basin_payload = canonical_basin_signing_payload(&basin_input);
        issuer_vk
            .verify_strict(&basin_payload, &Signature::from_bytes(&basin_rec.issuer_sig))
            .map_err(|_| HostError::MalformedSignature)?;

        let mut payload = Vec::with_capacity(DOMAIN_EXIT_CUSTODY.len() + 73);
        payload.extend_from_slice(DOMAIN_EXIT_CUSTODY);
        payload.extend_from_slice(target_id);
        payload.push(0);
        payload.extend_from_slice(&attestation.escrow_deposited_millionths.to_le_bytes());
        payload.extend_from_slice(&attestation.certified_epoch.to_le_bytes());
        let rec = ledger.append_contingency(now_ts, now_ts, &payload)?;
        Ok(LineageExitOutcome::AuthorizedCleanExit {
            custody_seq: rec.seq,
            record_hash: rec.seal_hash,
        })
    }

    /// Hot-revokes a prior peaceful local abstention (`r2-unrefuse`) leaving `SPENT_UCANS` and
    /// sealed custody tapes intact.
    pub fn r2_unrefuse(ledger: &CustodyLedger, target_id: &[u8; 32]) -> Result<bool, HostError> {
        Ok(ledger.unrefuse_r2_target(target_id)?)
    }

    /// Checks whether the remaining honest signers after peaceful abstentions can still meet `threshold`.
    #[must_use]
    pub fn remaining_quorum_viable(
        total_peers: usize,
        abstained_peers: usize,
        threshold: usize,
    ) -> bool {
        total_peers.saturating_sub(abstained_peers) >= threshold
    }
}

#[derive(Clone, Copy, PartialEq, Eq, Debug)]
struct WaiverEntry {
    lease_id: [u8; 32],
    issued_epoch: u64,
    sunset_epoch: u64,
    renewals_used: u8,
    max_renewals: u8,
}

/// Consolidated custody-backed registry blocking paced discrete `EmergencyLease::new_attested`
/// re-issuance, post-expiry renewal bypasses, and entity/asset sharding across a single
/// forum-pinned `consolidated_perimeter_id` (`Ch. 40 §3 item 4`), tracking durable breach latches
/// and rehydrating from `CONTINGENCY_TAPE`.
#[derive(Clone, Debug)]
pub struct WaiverPerimeterLedger {
    custodian_pk: [u8; 32],
    external_forum_pk: [u8; 32],
    consolidated_perimeter_id: [u8; 32],
    rolling_window_epochs: u64,
    max_rolling_waivers: usize,
    max_rolling_dwell_epochs: u64,
    annual_window_epochs: u64,
    max_annual_budget_epochs: u64,
    policy_digest: [u8; 32],
    policy_pinned_on_ledger: bool,
    hydrated: bool,
    last_epoch: Option<u64>,
    unreleased_breach_epoch: Option<u64>,
    entries: VecDeque<WaiverEntry>,
    seen_lease_ids: BTreeSet<[u8; 32]>,
}

impl WaiverPerimeterLedger {
    /// Canonical domain-separated message signed by `external_forum_pk` to certify consolidated
    /// perimeter identity plus rolling and annualized waiver caps (`Ch. 40 §3 item 4`).
    #[allow(clippy::too_many_arguments)]
    #[must_use]
    pub fn policy_message(
        custodian_pk: &[u8; 32],
        external_forum_pk: &[u8; 32],
        consolidated_perimeter_id: &[u8; 32],
        rolling_window_epochs: u64,
        max_rolling_waivers: usize,
        max_rolling_dwell_epochs: u64,
        annual_window_epochs: u64,
        max_annual_budget_epochs: u64,
    ) -> Vec<u8> {
        let max_roll_u64 = u64::try_from(max_rolling_waivers).unwrap_or(u64::MAX);
        let mut msg = Vec::with_capacity(DOMAIN_WAIVER_POLICY.len() + 136);
        msg.extend_from_slice(DOMAIN_WAIVER_POLICY);
        msg.extend_from_slice(custodian_pk);
        msg.extend_from_slice(external_forum_pk);
        msg.extend_from_slice(consolidated_perimeter_id);
        msg.extend_from_slice(&rolling_window_epochs.to_le_bytes());
        msg.extend_from_slice(&max_roll_u64.to_le_bytes());
        msg.extend_from_slice(&max_rolling_dwell_epochs.to_le_bytes());
        msg.extend_from_slice(&annual_window_epochs.to_le_bytes());
        msg.extend_from_slice(&max_annual_budget_epochs.to_le_bytes());
        msg
    }

    #[allow(clippy::too_many_arguments)]
    fn new(
        custodian_pk: [u8; 32],
        external_forum_pk: [u8; 32],
        consolidated_perimeter_id: [u8; 32],
        rolling_window_epochs: u64,
        max_rolling_waivers: usize,
        max_rolling_dwell_epochs: u64,
        annual_window_epochs: u64,
        max_annual_budget_epochs: u64,
        external_forum_policy_sig: &[u8; 64],
    ) -> Result<Self, HostError> {
        if custodian_pk == external_forum_pk {
            return Err(HostError::LeaseViolation(
                "WaiverPerimeterLedger cannot share custodian_pk and external_forum_pk",
            ));
        }
        if rolling_window_epochs == 0
            || max_rolling_waivers != 1
            || max_rolling_dwell_epochs == 0
            || max_rolling_dwell_epochs > rolling_window_epochs
            || annual_window_epochs < rolling_window_epochs
            || max_annual_budget_epochs == 0
            || max_annual_budget_epochs >= annual_window_epochs
            || max_rolling_dwell_epochs > max_annual_budget_epochs
        {
            return Err(HostError::InvalidConfiguration(
                "WaiverPerimeterLedger requires max_rolling_waivers == 1 and non-vacuous positive window/budget bounds",
            ));
        }
        let forum_vk = VerifyingKey::from_bytes(&external_forum_pk)
            .map_err(|_| HostError::MalformedSignature)?;
        let policy_msg = Self::policy_message(
            &custodian_pk,
            &external_forum_pk,
            &consolidated_perimeter_id,
            rolling_window_epochs,
            max_rolling_waivers,
            max_rolling_dwell_epochs,
            annual_window_epochs,
            max_annual_budget_epochs,
        );
        forum_vk
            .verify_strict(&policy_msg, &Signature::from_bytes(external_forum_policy_sig))
            .map_err(|_| HostError::MalformedSignature)?;
        let policy_digest = *blake3::hash(&Self::policy_message(
            &custodian_pk,
            &external_forum_pk,
            &consolidated_perimeter_id,
            rolling_window_epochs,
            max_rolling_waivers,
            max_rolling_dwell_epochs,
            annual_window_epochs,
            max_annual_budget_epochs,
        ))
        .as_bytes();
        Ok(Self {
            custodian_pk,
            external_forum_pk,
            consolidated_perimeter_id,
            rolling_window_epochs,
            max_rolling_waivers,
            max_rolling_dwell_epochs,
            annual_window_epochs,
            max_annual_budget_epochs,
            last_epoch: None,
            policy_digest,
            policy_pinned_on_ledger: false,
            hydrated: false,
            unreleased_breach_epoch: None,
            entries: VecDeque::new(),
            seen_lease_ids: BTreeSet::new(),
        })
    }

    /// Reconstructs and hydrates a consolidated waiver perimeter registry from persisted
    /// `CONTINGENCY_TAPE` records in `ledger`.
    #[allow(clippy::too_many_arguments)]
    pub fn from_ledger(
        custodian_pk: [u8; 32],
        external_forum_pk: [u8; 32],
        consolidated_perimeter_id: [u8; 32],
        rolling_window_epochs: u64,
        max_rolling_waivers: usize,
        max_rolling_dwell_epochs: u64,
        annual_window_epochs: u64,
        max_annual_budget_epochs: u64,
        external_forum_policy_sig: &[u8; 64],
        ledger: &CustodyLedger,
    ) -> Result<Self, HostError> {
        let mut instance = Self::new(
            custodian_pk,
            external_forum_pk,
            consolidated_perimeter_id,
            rolling_window_epochs,
            max_rolling_waivers,
            max_rolling_dwell_epochs,
            annual_window_epochs,
            max_annual_budget_epochs,
            external_forum_policy_sig,
        )?;
        let _ = instance.hydrate_from_ledger(ledger)?;
        instance.ensure_policy_pinned(ledger, instance.last_epoch.unwrap_or(0))?;
        Ok(instance)
    }

    /// Consolidated parent/subsidiary/asset/contractor perimeter identifier pinned to this ledger.
    #[must_use]
    pub const fn consolidated_perimeter_id(&self) -> [u8; 32] {
        self.consolidated_perimeter_id
    }

    /// Returns `true` when an un-released waiver breach record remains active on `CONTINGENCY_TAPE`.
    #[must_use]
    pub const fn has_unreleased_breach(&self) -> bool {
        self.unreleased_breach_epoch.is_some()
    }

    /// Canonical replay-protected breach clearance message signed by `external_forum_pk`, bound to
    /// `(custodian_pk, external_forum_pk, consolidated_perimeter_id, breach_epoch, release_seq, audit_digest, now_epoch)`.
    #[must_use]
    pub fn breach_clearance_message(
        &self,
        breach_epoch: u64,
        release_seq: u64,
        audit_digest: &[u8; 32],
        now_epoch: u64,
    ) -> Vec<u8> {
        let mut msg = Vec::with_capacity(DOMAIN_WAIVER_BREACH_CLEAR.len() + 152);
        msg.extend_from_slice(DOMAIN_WAIVER_BREACH_CLEAR);
        msg.extend_from_slice(&self.custodian_pk);
        msg.extend_from_slice(&self.external_forum_pk);
        msg.extend_from_slice(&self.consolidated_perimeter_id);
        msg.extend_from_slice(&breach_epoch.to_le_bytes());
        msg.extend_from_slice(&now_epoch.to_le_bytes());
        msg.extend_from_slice(&release_seq.to_le_bytes());
        msg.extend_from_slice(audit_digest);
        msg
    }

    /// Clears `unreleased_breach_epoch` ONLY after `halt_latch` has already cleared via dual
    /// verification (`!halt_latch.is_latched()`), verified against an `external_forum_pk` signature
    /// bound to `(custodian_pk, external_forum_pk, consolidated_perimeter_id, breach_epoch, release_seq, audit_digest, now_epoch)`
    /// and persisted onto `CONTINGENCY_TAPE`.
    pub fn clear_breach_persisted(
        &mut self,
        halt_latch: &AlgedonicHaltLatch,
        audit_digest: &[u8; 32],
        now_epoch: u64,
        forum_sig: &[u8; 64],
        ledger: &CustodyLedger,
    ) -> Result<(), HostError> {
        if !self.hydrated {
            return Err(HostError::LeaseViolation(
                "WaiverPerimeterLedger must be hydrated from CustodyLedger",
            ));
        }
        if halt_latch.custodian_pk() != self.custodian_pk {
            return Err(HostError::LeaseViolation(
                "halt_latch custodian_pk mismatched against WaiverPerimeterLedger",
            ));
        }
        if let Some(prev) = self.last_epoch {
            if now_epoch < prev {
                return Err(HostError::InvalidConfiguration(
                    "WaiverPerimeterLedger requires monotonic now_epoch",
                ));
            }
        }
        let Some(breach_epoch) = self.unreleased_breach_epoch else {
            return Err(HostError::LeaseViolation(
                "no unreleased waiver breach active in WaiverPerimeterLedger",
            ));
        };
        if now_epoch < breach_epoch || halt_latch.is_latched() || halt_latch.release_seq() == 0 {
            return Err(HostError::LeaseViolation(
                "cannot clear waiver breach while T7 halt latch remains active, unhydrated/unreleased, or before breach_epoch",
            ));
        }
        let vk = VerifyingKey::from_bytes(&self.external_forum_pk)
            .map_err(|_| HostError::MalformedSignature)?;
        let msg = self.breach_clearance_message(
            breach_epoch,
            halt_latch.release_seq(),
            audit_digest,
            now_epoch,
        );
        vk.verify_strict(&msg, &Signature::from_bytes(forum_sig))
            .map_err(|_| HostError::MalformedSignature)?;

        let mut payload = Vec::with_capacity(msg.len() + 64);
        payload.extend_from_slice(&msg);
        payload.extend_from_slice(forum_sig);
        ledger.append_contingency(now_epoch, now_epoch, &payload)?;
        self.unreleased_breach_epoch = None;
        self.last_epoch = Some(now_epoch);
        Ok(())
    }

    /// Replays all matching `WaiverPerimeterLedger` custody records and forum-signed perimeter
    /// breach clearance records from `CONTINGENCY_TAPE`, verifying `external_forum_pk` +
    /// `consolidated_perimeter_id` + `custodian_pk` + stored Ed25519 clearance signatures and
    /// restoring entries, renewal counters, and unreleased breach state idempotently across restarts.
    pub fn hydrate_from_ledger(&mut self, ledger: &CustodyLedger) -> Result<usize, HostError> {
        self.hydrated = false;
        self.entries.clear();
        self.seen_lease_ids.clear();
        self.last_epoch = None;
        self.policy_pinned_on_ledger = false;
        self.unreleased_breach_epoch = None;
        let rec_len =
            DOMAIN_WAIVER_PERIMETER.len() + 32 + 32 + 32 + 32 + 8 + 8 + 8 + 1 + 1 + 1 + 1;
        let clr_v1_len = DOMAIN_WAIVER_BREACH_CLEAR_V1.len() + 32 + 32 + 32 + 8 + 8 + 8 + 32;
        let clr_len = DOMAIN_WAIVER_BREACH_CLEAR.len() + 32 + 32 + 32 + 8 + 8 + 8 + 32 + 64;
        let pin_len = DOMAIN_WAIVER_POLICY_PIN.len() + 32 + 32 + 32;
        let total = ledger.heads()?.contingency_total_sealed;
        let mut replayed = 0_usize;
        for seq in 1..=total {
            let rec = ledger.read_contingency(seq)?;
            if rec.payload.len() == rec_len && rec.payload.starts_with(DOMAIN_WAIVER_PERIMETER) {
                let off = DOMAIN_WAIVER_PERIMETER.len();
                let rec_custodian: [u8; 32] = rec.payload[off..off + 32]
                    .try_into()
                    .map_err(|_| HostError::InvalidConfiguration("corrupt waiver custody record"))?;
                if rec_custodian != self.custodian_pk {
                    continue;
                }
                let rec_forum: [u8; 32] = rec.payload[off + 32..off + 64]
                    .try_into()
                    .map_err(|_| HostError::InvalidConfiguration("corrupt waiver forum_pk"))?;
                let perimeter_id: [u8; 32] = rec.payload[off + 64..off + 96]
                    .try_into()
                    .map_err(|_| HostError::InvalidConfiguration("corrupt waiver perimeter_id"))?;
                if rec_forum != self.external_forum_pk
                    || perimeter_id != self.consolidated_perimeter_id
                {
                    return Err(HostError::LeaseViolation(
                        "WaiverPerimeterLedger consolidated perimeter sharding or forum swap rejected against CONTINGENCY_TAPE",
                    ));
                }
                let lease_id: [u8; 32] = rec.payload[off + 96..off + 128]
                    .try_into()
                    .map_err(|_| HostError::InvalidConfiguration("corrupt waiver lease_id"))?;
                let issued_epoch = u64::from_le_bytes(
                    rec.payload[off + 128..off + 136]
                        .try_into()
                        .map_err(|_| HostError::InvalidConfiguration("corrupt waiver issued_epoch"))?,
                );
                let sunset_epoch = u64::from_le_bytes(
                    rec.payload[off + 136..off + 144]
                        .try_into()
                        .map_err(|_| HostError::InvalidConfiguration("corrupt waiver sunset_epoch"))?,
                );
                let now_epoch = u64::from_le_bytes(
                    rec.payload[off + 144..off + 152]
                        .try_into()
                        .map_err(|_| HostError::InvalidConfiguration("corrupt waiver now_epoch"))?,
                );
                let renewals_used = rec.payload[off + 152];
                let max_renewals = rec.payload[off + 153];
                let is_renewal = rec.payload[off + 154] != 0;
                let breached = rec.payload[off + 155] != 0;

                self.last_epoch =
                    Some(self.last_epoch.map_or(now_epoch, |prev| prev.max(now_epoch)));
                if breached {
                    if self.unreleased_breach_epoch.is_none() {
                        self.unreleased_breach_epoch = Some(now_epoch);
                    }
                } else if is_renewal {
                    if let Some(existing) =
                        self.entries.iter_mut().find(|e| e.lease_id == lease_id)
                    {
                        existing.sunset_epoch = existing.sunset_epoch.max(sunset_epoch);
                        existing.renewals_used = existing.renewals_used.max(renewals_used);
                        existing.max_renewals = existing.max_renewals.max(max_renewals);
                    }
                } else {
                    self.seen_lease_ids.insert(lease_id);
                    if !self.entries.iter().any(|e| e.lease_id == lease_id) {
                        self.entries.push_back(WaiverEntry {
                            lease_id,
                            issued_epoch,
                            sunset_epoch,
                            renewals_used,
                            max_renewals,
                        });
                    }
                }
                replayed = replayed.saturating_add(1);
            } else if rec.payload.len() == clr_v1_len
                && rec.payload.starts_with(DOMAIN_WAIVER_BREACH_CLEAR_V1)
            {
                let off = DOMAIN_WAIVER_BREACH_CLEAR_V1.len();
                let rec_custodian: [u8; 32] = rec.payload[off..off + 32]
                    .try_into()
                    .map_err(|_| HostError::InvalidConfiguration("corrupt v1 clear custodian"))?;
                let rec_forum: [u8; 32] = rec.payload[off + 32..off + 64]
                    .try_into()
                    .map_err(|_| HostError::InvalidConfiguration("corrupt v1 clear forum"))?;
                let rec_perim: [u8; 32] = rec.payload[off + 64..off + 96]
                    .try_into()
                    .map_err(|_| HostError::InvalidConfiguration("corrupt v1 clear perim"))?;
                if rec_custodian == self.custodian_pk
                    && rec_forum == self.external_forum_pk
                    && rec_perim == self.consolidated_perimeter_id
                {
                    return Err(HostError::MalformedSignature);
                }
            } else if rec.payload.len() == clr_len
                && rec.payload.starts_with(DOMAIN_WAIVER_BREACH_CLEAR)
            {
                let off = DOMAIN_WAIVER_BREACH_CLEAR.len();
                let rec_custodian: [u8; 32] = rec.payload[off..off + 32]
                    .try_into()
                    .map_err(|_| HostError::InvalidConfiguration("corrupt breach clear custodian"))?;
                let rec_forum: [u8; 32] = rec.payload[off + 32..off + 64]
                    .try_into()
                    .map_err(|_| HostError::InvalidConfiguration("corrupt breach clear forum"))?;
                let rec_perim: [u8; 32] = rec.payload[off + 64..off + 96]
                    .try_into()
                    .map_err(|_| HostError::InvalidConfiguration("corrupt breach clear perim"))?;
                if rec_custodian != self.custodian_pk {
                    continue;
                }
                if rec_forum != self.external_forum_pk
                    || rec_perim != self.consolidated_perimeter_id
                {
                    return Err(HostError::LeaseViolation(
                        "WaiverPerimeterLedger breach clearance perimeter/forum mismatch",
                    ));
                }
                let breach_epoch = u64::from_le_bytes(
                    rec.payload[off + 96..off + 104]
                        .try_into()
                        .map_err(|_| HostError::InvalidConfiguration("corrupt breach epoch"))?,
                );
                let now_epoch = u64::from_le_bytes(
                    rec.payload[off + 104..off + 112]
                        .try_into()
                        .map_err(|_| HostError::InvalidConfiguration("corrupt breach clear now"))?,
                );
                let release_seq = u64::from_le_bytes(
                    rec.payload[off + 112..off + 120]
                        .try_into()
                        .map_err(|_| HostError::InvalidConfiguration("corrupt breach clear seq"))?,
                );
                let audit_digest: [u8; 32] = rec.payload[off + 120..off + 152]
                    .try_into()
                    .map_err(|_| HostError::InvalidConfiguration("corrupt breach clear digest"))?;
                let forum_sig: [u8; 64] = rec.payload[off + 152..off + 216]
                    .try_into()
                    .map_err(|_| HostError::InvalidConfiguration("corrupt breach clear sig"))?;
                if self.unreleased_breach_epoch != Some(breach_epoch)
                    || now_epoch < breach_epoch
                    || release_seq == 0
                {
                    return Err(HostError::LeaseViolation(
                        "forged or unmatched waiver breach clearance record on CONTINGENCY_TAPE",
                    ));
                }
                let expected_msg = self.breach_clearance_message(
                    breach_epoch,
                    release_seq,
                    &audit_digest,
                    now_epoch,
                );
                let forum_vk = VerifyingKey::from_bytes(&self.external_forum_pk)
                    .map_err(|_| HostError::MalformedSignature)?;
                forum_vk
                    .verify_strict(&expected_msg, &Signature::from_bytes(&forum_sig))
                    .map_err(|_| HostError::MalformedSignature)?;
                self.unreleased_breach_epoch = None;
                self.last_epoch =
                    Some(self.last_epoch.map_or(now_epoch, |prev| prev.max(now_epoch)));
                replayed = replayed.saturating_add(1);
            } else if rec.payload.len() == pin_len
                && rec.payload.starts_with(DOMAIN_WAIVER_POLICY_PIN)
            {
                let off = DOMAIN_WAIVER_POLICY_PIN.len();
                let rec_custodian: [u8; 32] = rec.payload[off..off + 32]
                    .try_into()
                    .map_err(|_| HostError::InvalidConfiguration("corrupt waiver policy pin"))?;
                let rec_perim: [u8; 32] = rec.payload[off + 32..off + 64]
                    .try_into()
                    .map_err(|_| HostError::InvalidConfiguration("corrupt waiver pin perim"))?;
                if rec_custodian != self.custodian_pk {
                    continue;
                }
                let rec_digest: [u8; 32] = rec.payload[off + 64..off + 96]
                    .try_into()
                    .map_err(|_| HostError::InvalidConfiguration("corrupt waiver pin digest"))?;
                if rec_perim != self.consolidated_perimeter_id || rec_digest != self.policy_digest {
                    return Err(HostError::LeaseViolation(
                        "WaiverPerimeterLedger consolidated perimeter sharding or policy downgrade rejected against pinned CONTINGENCY_TAPE policy",
                    ));
                }
                self.policy_pinned_on_ledger = true;
                replayed = replayed.saturating_add(1);
            }
        }
        self.hydrated = true;
        Ok(replayed)
    }

    /// Returns the canonical BLAKE3 digest of this guard's forum-attested waiver perimeter policy.
    #[must_use]
    pub const fn policy_digest(&self) -> [u8; 32] {
        self.policy_digest
    }

    /// Explicitly pins `policy_digest` onto `CONTINGENCY_TAPE` (`DOMAIN_WAIVER_POLICY_PIN`) and
    /// rejects any conflicting pin already recorded for `(custodian_pk, consolidated_perimeter_id)`.
    pub fn pin_policy_persisted(&mut self, ledger: &CustodyLedger) -> Result<(), HostError> {
        if !self.hydrated {
            return Err(HostError::LeaseViolation(
                "WaiverPerimeterLedger must be hydrated from CustodyLedger",
            ));
        }
        self.ensure_policy_pinned(ledger, self.last_epoch.unwrap_or(0))
    }

    fn ensure_policy_pinned(
        &mut self,
        ledger: &CustodyLedger,
        now_epoch: u64,
    ) -> Result<(), HostError> {
        if self.policy_pinned_on_ledger {
            return Ok(());
        }
        let pin_len = DOMAIN_WAIVER_POLICY_PIN.len() + 32 + 32 + 32;
        let total = ledger.heads()?.contingency_total_sealed;
        for seq in 1..=total {
            let rec = ledger.read_contingency(seq)?;
            if rec.payload.len() == pin_len && rec.payload.starts_with(DOMAIN_WAIVER_POLICY_PIN) {
                let off = DOMAIN_WAIVER_POLICY_PIN.len();
                let rec_custodian: [u8; 32] = rec.payload[off..off + 32]
                    .try_into()
                    .map_err(|_| HostError::InvalidConfiguration("corrupt waiver policy pin"))?;
                let rec_perim: [u8; 32] = rec.payload[off + 32..off + 64]
                    .try_into()
                    .map_err(|_| HostError::InvalidConfiguration("corrupt waiver pin perim"))?;
                if rec_custodian != self.custodian_pk {
                    continue;
                }
                let rec_digest: [u8; 32] = rec.payload[off + 64..off + 96]
                    .try_into()
                    .map_err(|_| HostError::InvalidConfiguration("corrupt waiver pin digest"))?;
                if rec_perim != self.consolidated_perimeter_id || rec_digest != self.policy_digest {
                    return Err(HostError::LeaseViolation(
                        "WaiverPerimeterLedger consolidated perimeter sharding or policy downgrade rejected against pinned CONTINGENCY_TAPE policy",
                    ));
                }
                self.policy_pinned_on_ledger = true;
                return Ok(());
            }
        }
        let mut payload = Vec::with_capacity(pin_len);
        payload.extend_from_slice(DOMAIN_WAIVER_POLICY_PIN);
        payload.extend_from_slice(&self.custodian_pk);
        payload.extend_from_slice(&self.consolidated_perimeter_id);
        payload.extend_from_slice(&self.policy_digest);
        ledger.append_contingency(now_epoch, now_epoch, &payload)?;
        self.policy_pinned_on_ledger = true;
        Ok(())
    }

    /// Pinned custodian verifying key bound to this consolidated waiver perimeter ledger.
    #[must_use]
    pub const fn custodian_pk(&self) -> [u8; 32] {
        self.custodian_pk
    }

    /// Rehydrates both this consolidated waiver perimeter ledger AND `halt_latch` together from
    /// `CONTINGENCY_TAPE`, ensuring any logged breach keeps `halt_latch.is_latched()` active.
    pub fn hydrate_with_latch(
        &mut self,
        ledger: &CustodyLedger,
        halt_latch: &mut AlgedonicHaltLatch,
    ) -> Result<usize, HostError> {
        if halt_latch.custodian_pk() != self.custodian_pk {
            return Err(HostError::LeaseViolation(
                "halt_latch custodian_pk mismatched against WaiverPerimeterLedger",
            ));
        }
        let n1 = self.hydrate_from_ledger(ledger)?;
        let n2 = halt_latch.hydrate_from_ledger(ledger)?;
        Ok(n1.saturating_add(n2))
    }

    fn window_dwell(
        entries: &VecDeque<WaiverEntry>,
        win_start: u64,
        skip_id: Option<&[u8; 32]>,
    ) -> (usize, u64) {
        let mut count = 0_usize;
        let mut dwell = 0_u64;
        for e in entries {
            if skip_id.is_some_and(|id| *id == e.lease_id) {
                continue;
            }
            if e.sunset_epoch > win_start {
                count = count.saturating_add(1);
                dwell = dwell.saturating_add(
                    e.sunset_epoch
                        .saturating_sub(e.issued_epoch.max(win_start)),
                );
            }
        }
        (count, dwell)
    }

    #[allow(clippy::too_many_arguments)]
    fn evaluate_and_record(
        &mut self,
        perimeter_id: [u8; 32],
        candidate: WaiverEntry,
        skip_existing: bool,
        ledger: &CustodyLedger,
        halt_latch: &mut AlgedonicHaltLatch,
        now_epoch: u64,
        metrics: &LockFreeMetrics,
    ) -> Result<(), HostError> {
        self.ensure_policy_pinned(ledger, now_epoch)?;
        let max_win = self.rolling_window_epochs.max(self.annual_window_epochs);
        let retain_floor = now_epoch.saturating_sub(max_win);
        while let Some(front) = self.entries.front() {
            if front.sunset_epoch <= retain_floor {
                self.entries.pop_front();
            } else {
                break;
            }
        }
        if skip_existing {
            let Some(existing) = self
                .entries
                .iter()
                .find(|e| e.lease_id == candidate.lease_id)
            else {
                return Err(HostError::LeaseViolation(
                    "cannot renew missing EmergencyLease entry in WaiverPerimeterLedger",
                ));
            };
            if candidate.issued_epoch != existing.issued_epoch
                || candidate.max_renewals != existing.max_renewals
                || candidate.sunset_epoch <= existing.sunset_epoch
                || candidate.renewals_used != existing.renewals_used.saturating_add(1)
                || candidate.renewals_used > existing.max_renewals
            {
                return Err(HostError::LeaseViolation(
                    "waiver renewal must strictly extend registered sunset_epoch and canonical renewals_used",
                ));
            }
        }
        let roll_start = now_epoch.saturating_sub(self.rolling_window_epochs);
        let annual_start = now_epoch.saturating_sub(self.annual_window_epochs);
        let skip_id = if skip_existing {
            Some(&candidate.lease_id)
        } else {
            None
        };
        let (roll_count, roll_dwell) = Self::window_dwell(&self.entries, roll_start, skip_id);
        let (_ann_count, ann_dwell) = Self::window_dwell(&self.entries, annual_start, skip_id);
        let cand_roll_dwell = if candidate.sunset_epoch > roll_start {
            candidate
                .sunset_epoch
                .saturating_sub(candidate.issued_epoch.max(roll_start))
        } else {
            0
        };
        let cand_ann_dwell = if candidate.sunset_epoch > annual_start {
            candidate
                .sunset_epoch
                .saturating_sub(candidate.issued_epoch.max(annual_start))
        } else {
            0
        };
        let next_roll_count =
            roll_count.saturating_add(usize::from(candidate.sunset_epoch > roll_start));
        let next_roll_dwell = roll_dwell.saturating_add(cand_roll_dwell);
        let next_ann_dwell = ann_dwell.saturating_add(cand_ann_dwell);

        let mut payload = Vec::with_capacity(DOMAIN_WAIVER_PERIMETER.len() + 156);
        payload.extend_from_slice(DOMAIN_WAIVER_PERIMETER);
        payload.extend_from_slice(&self.custodian_pk);
        payload.extend_from_slice(&self.external_forum_pk);
        payload.extend_from_slice(&perimeter_id);
        payload.extend_from_slice(&candidate.lease_id);
        payload.extend_from_slice(&candidate.issued_epoch.to_le_bytes());
        payload.extend_from_slice(&candidate.sunset_epoch.to_le_bytes());
        payload.extend_from_slice(&now_epoch.to_le_bytes());
        payload.push(candidate.renewals_used);
        payload.push(candidate.max_renewals);
        payload.push(u8::from(skip_existing));
        if next_roll_count > self.max_rolling_waivers
            || next_roll_dwell > self.max_rolling_dwell_epochs
            || next_ann_dwell > self.max_annual_budget_epochs
        {
            halt_latch.latch_governance_halt_persisted(now_epoch, ledger, metrics)?;
            payload.push(1);
            ledger.append_contingency(now_epoch, now_epoch, &payload)?;
            self.unreleased_breach_epoch = Some(now_epoch);
            self.last_epoch = Some(now_epoch);
            return Err(HostError::LeaseViolation(
                "consolidated waiver perimeter rolling or annualized cap breached",
            ));
        }

        payload.push(0);
        ledger.append_contingency(now_epoch, now_epoch, &payload)?;
        if skip_existing {
            if let Some(existing) = self
                .entries
                .iter_mut()
                .find(|e| e.lease_id == candidate.lease_id)
            {
                existing.sunset_epoch = candidate.sunset_epoch;
                existing.renewals_used = candidate.renewals_used;
            }
        } else {
            self.entries.push_back(candidate);
            self.seen_lease_ids.insert(candidate.lease_id);
        }
        self.last_epoch = Some(now_epoch);
        Ok(())
    }

    /// Registers an attested reversible `lease` under `consolidated_perimeter_id`, enforcing
    /// no active `T7` halt/unreleased breach, pinned `external_forum_pk`, `custodian_pk` equality,
    /// active-epoch window bounds, rolling count (`<= 1`), rolling dwell, and annualized budget caps.
    pub fn register_lease(
        &mut self,
        perimeter_id: [u8; 32],
        lease: &EmergencyLease,
        ledger: &CustodyLedger,
        halt_latch: &mut AlgedonicHaltLatch,
        now_epoch: u64,
        metrics: &LockFreeMetrics,
    ) -> Result<(), HostError> {
        if !self.hydrated {
            return Err(HostError::LeaseViolation(
                "WaiverPerimeterLedger must be hydrated from CustodyLedger",
            ));
        }
        if let Some(prev) = self.last_epoch {
            if now_epoch < prev {
                return Err(HostError::InvalidConfiguration(
                    "WaiverPerimeterLedger requires monotonic now_epoch",
                ));
            }
        }
        if self.unreleased_breach_epoch.is_some() || halt_latch.is_latched() {
            return Err(HostError::LeaseViolation(
                "active T7 halt or unreleased waiver breach blocks lease registration",
            ));
        }
        if !lease.is_forum_attested() || !lease.is_reversible_non_halt_constraint() {
            return Err(HostError::LeaseViolation(
                "WaiverPerimeterLedger requires external-forum attested reversible constraint waiver",
            ));
        }
        if perimeter_id != self.consolidated_perimeter_id
            || lease.perimeter_id() != self.consolidated_perimeter_id
            || lease.custodian_pk() != self.custodian_pk
            || lease.external_forum_pk() != self.external_forum_pk
            || halt_latch.custodian_pk() != self.custodian_pk
        {
            return Err(HostError::LeaseViolation(
                "EmergencyLease perimeter, forum key, or custodian_pk mismatched against WaiverPerimeterLedger",
            ));
        }
        if !lease.is_active(now_epoch) {
            return Err(HostError::LeaseViolation(
                "EmergencyLease cannot register backdated or expired at now_epoch",
            ));
        }
        if lease.renewals_used() != 0 {
            return Err(HostError::LeaseViolation(
                "freshly registered EmergencyLease must start with zero renewals_used",
            ));
        }
        if self.seen_lease_ids.contains(&lease.lease_id()) {
            return Err(HostError::LeaseViolation("duplicate EmergencyLease lease_id"));
        }
        let candidate = WaiverEntry {
            lease_id: lease.lease_id(),
            issued_epoch: lease.issued_epoch(),
            sunset_epoch: lease.sunset_epoch(),
            renewals_used: lease.renewals_used(),
            max_renewals: lease.max_renewals(),
        };
        self.evaluate_and_record(
            perimeter_id,
            candidate,
            false,
            ledger,
            halt_latch,
            now_epoch,
            metrics,
        )
    }

    /// Renews a currently active perimeter-registered `EmergencyLease` strictly under pinned
    /// `consolidated_perimeter_id` + `external_forum_pk`, rolling dwell, and annualized budget
    /// enforcement, latching [`AlgedonicHaltLatch`] durably on breach before any renewal mutates.
    #[allow(clippy::too_many_arguments)]
    pub fn renew_lease(
        &mut self,
        perimeter_id: [u8; 32],
        lease: &mut EmergencyLease,
        new_sunset_epoch: u64,
        external_counter_sig: &[u8; 64],
        ledger: &CustodyLedger,
        halt_latch: &mut AlgedonicHaltLatch,
        now_epoch: u64,
        metrics: &LockFreeMetrics,
    ) -> Result<(), HostError> {
        if !self.hydrated {
            return Err(HostError::LeaseViolation(
                "WaiverPerimeterLedger must be hydrated from CustodyLedger",
            ));
        }
        if let Some(prev) = self.last_epoch {
            if now_epoch < prev {
                return Err(HostError::InvalidConfiguration(
                    "WaiverPerimeterLedger requires monotonic now_epoch",
                ));
            }
        }
        if self.unreleased_breach_epoch.is_some() || halt_latch.is_latched() {
            return Err(HostError::LeaseViolation(
                "active T7 halt or unreleased waiver breach blocks lease renewal",
            ));
        }
        if !lease.is_forum_attested()
            || !lease.is_reversible_non_halt_constraint()
            || perimeter_id != self.consolidated_perimeter_id
            || lease.perimeter_id() != self.consolidated_perimeter_id
            || lease.custodian_pk() != self.custodian_pk
            || lease.external_forum_pk() != self.external_forum_pk
            || halt_latch.custodian_pk() != self.custodian_pk
        {
            return Err(HostError::LeaseViolation(
                "lease renewal mismatched against perimeter, forum key, or halt latch custodian",
            ));
        }
        if !lease.is_active(now_epoch) || new_sunset_epoch <= now_epoch {
            return Err(HostError::LeaseViolation(
                "cannot renew expired or inactive EmergencyLease; new_sunset_epoch must exceed now_epoch",
            ));
        }
        let Some(existing) = self.entries.iter().find(|e| e.lease_id == lease.lease_id()) else {
            return Err(HostError::LeaseViolation(
                "cannot renew unregistered EmergencyLease",
            ));
        };
        if lease.renewals_used() != existing.renewals_used {
            return Err(HostError::LeaseViolation(
                "stale or desynchronized EmergencyLease handle renewals_used rejected",
            ));
        }
        let mut staged = lease.clone();
        staged.renew_inner(new_sunset_epoch, external_counter_sig)?;
        let candidate = WaiverEntry {
            lease_id: staged.lease_id(),
            issued_epoch: staged.issued_epoch(),
            sunset_epoch: staged.sunset_epoch(),
            renewals_used: staged.renewals_used(),
            max_renewals: staged.max_renewals(),
        };
        self.evaluate_and_record(
            perimeter_id,
            candidate,
            true,
            ledger,
            halt_latch,
            now_epoch,
            metrics,
        )?;
        *lease = staged;
        Ok(())
    }

    /// Renews a persisted lease directly by `(perimeter_id, lease_id)` for headless daemon RPC
    /// endpoints (`membrane.waiver_renew`), enforcing external-forum counter-signature, canonical
    /// renewal index parity, strictly extended `sunset_epoch`, and consolidated rolling/annual caps (`F2(a)`).
    #[allow(clippy::too_many_arguments)]
    pub fn renew_lease_by_id(
        &mut self,
        perimeter_id: [u8; 32],
        lease_id: [u8; 32],
        new_sunset_epoch: u64,
        external_counter_sig: &[u8; 64],
        ledger: &CustodyLedger,
        halt_latch: &mut AlgedonicHaltLatch,
        now_epoch: u64,
        metrics: &LockFreeMetrics,
    ) -> Result<u8, HostError> {
        if !self.hydrated {
            return Err(HostError::LeaseViolation(
                "WaiverPerimeterLedger must be hydrated from CustodyLedger",
            ));
        }
        if let Some(prev) = self.last_epoch {
            if now_epoch < prev {
                return Err(HostError::InvalidConfiguration(
                    "WaiverPerimeterLedger requires monotonic now_epoch",
                ));
            }
        }
        if self.unreleased_breach_epoch.is_some() || halt_latch.is_latched() {
            return Err(HostError::LeaseViolation(
                "active T7 halt or unreleased waiver breach blocks lease renewal",
            ));
        }
        if perimeter_id != self.consolidated_perimeter_id
            || halt_latch.custodian_pk() != self.custodian_pk
        {
            return Err(HostError::LeaseViolation(
                "lease renewal mismatched against perimeter or halt latch custodian",
            ));
        }
        let existing = *self
            .entries
            .iter()
            .find(|e| e.lease_id == lease_id)
            .ok_or(HostError::LeaseViolation(
                "cannot renew unregistered EmergencyLease",
            ))?;
        if now_epoch < existing.issued_epoch
            || now_epoch >= existing.sunset_epoch
            || new_sunset_epoch <= existing.sunset_epoch
            || new_sunset_epoch <= now_epoch
            || existing.renewals_used >= existing.max_renewals
        {
            return Err(HostError::LeaseViolation(
                "cannot renew expired/exhausted lease or non-advancing new_sunset_epoch",
            ));
        }
        let next_idx = existing.renewals_used.saturating_add(1);
        let forum_vk = VerifyingKey::from_bytes(&self.external_forum_pk)
            .map_err(|_| HostError::LeaseViolation("invalid external forum verifying key"))?;
        let msg = EmergencyLease::renewal_message_for_parts(
            &self.custodian_pk,
            &self.consolidated_perimeter_id,
            &self.external_forum_pk,
            &lease_id,
            next_idx,
            new_sunset_epoch,
        );
        forum_vk
            .verify_strict(&msg, &Signature::from_bytes(external_counter_sig))
            .map_err(|_| HostError::LeaseViolation("invalid external forum counter-signature"))?;
        let candidate = WaiverEntry {
            lease_id,
            issued_epoch: existing.issued_epoch,
            sunset_epoch: new_sunset_epoch,
            renewals_used: next_idx,
            max_renewals: existing.max_renewals,
        };
        self.evaluate_and_record(
            perimeter_id,
            candidate,
            true,
            ledger,
            halt_latch,
            now_epoch,
            metrics,
        )?;
        Ok(next_idx)
    }
}

/// Snapshot status returned by [`PartitionDutyCycleGuard`].
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
