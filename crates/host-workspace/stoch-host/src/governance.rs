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
/// pinned Schmitt hysteresis (`0 < floor_threshold < wake_threshold <= r0_care`, `Ch. 47`, `Ch. 100 §4`)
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
            || basin_rec.custodian_pk != *custodian_pk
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
        let basin_payload = canonical_basin_signing_payload(custodian_pk, &basin_input);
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
pub struct PartitionStatus {
    /// Cumulative uncorroborated partition duration in the active rolling window.
    pub cumulative_duty_epochs: u64,
    /// Distinct uncorroborated partition events in the active rolling window.
    pub uncorroborated_events: usize,
    /// Monotonic stand-down sequence number isolating reconciliation clearances against replay.
    pub stand_down_seq: u64,
    /// Whether safety-critical actuators must remain in automatic `Regime III-A` stand-down.
    pub stand_down_latched: bool,
    /// Whether repeated or jittered uncorroborated blackouts require independent `S3*` audit clearance.
    pub s3_star_audit_required: bool,
    /// Epoch until which post-clearance exponential-backoff probation holds witness weight at zero.
    pub probation_until_epoch: u64,
    /// `true` while in stand-down, pending `S3*` audit clearance, or inside probation (`now_epoch < probation_until_epoch`).
    pub witness_weight_zero: bool,
}

#[derive(Clone, Copy, PartialEq, Eq, Debug)]
struct PartitionEpisode {
    ended_epoch: u64,
    duration_epochs: u64,
}

#[derive(Clone, Debug, Default)]
struct GroupPartitionState {
    episodes: VecDeque<PartitionEpisode>,
    stand_down_latched: bool,
    s3_star_audit_required: bool,
    stand_down_seq: u64,
    violation_strikes: u32,
    probation_until_epoch: u64,
    last_epoch: Option<u64>,
}

/// Codd *A-mark* cumulative silent-partition guard enforcing automatic `Regime III-A` stand-down
/// and mandatory separate `S3*` escalation past `D_max`, on jittered `< D_max` blackouts tripping
/// per-group OR custodian-wide consolidated rolling duty-cycle or event caps across attested
/// actuator groups (`attested_groups`), or on blackouts during probation; witness weight remains
/// zero until BOTH probation expires AND `s3_star_audit_required` clears (`Ch. 40 §5`).
#[derive(Clone, Debug)]
pub struct PartitionDutyCycleGuard {
    d_max_epochs: u64,
    rolling_window_epochs: u64,
    max_uncorroborated_duty_epochs: u64,
    max_uncorroborated_events: usize,
    base_probation_epochs: u64,
    custodian_pk: [u8; 32],
    external_corroborator_pk: [u8; 32],
    s3_star_auditor_pk: [u8; 32],
    attested_groups: BTreeSet<[u8; 32]>,
    policy_digest: [u8; 32],
    policy_pinned_on_ledger: bool,
    hydrated: bool,
    last_epoch: Option<u64>,
    groups: BTreeMap<[u8; 32], GroupPartitionState>,
}

impl PartitionDutyCycleGuard {
    /// Canonical domain-separated message signed by `external_corroborator_pk` to certify the
    /// attested actuator group registry and cumulative partition thresholds (`Ch. 40 §5`).
    #[allow(clippy::too_many_arguments)]
    #[must_use]
    pub fn policy_message(
        custodian_pk: &[u8; 32],
        external_corroborator_pk: &[u8; 32],
        s3_star_auditor_pk: &[u8; 32],
        d_max_epochs: u64,
        rolling_window_epochs: u64,
        max_uncorroborated_duty_epochs: u64,
        max_uncorroborated_events: usize,
        base_probation_epochs: u64,
        attested_groups: &BTreeSet<[u8; 32]>,
    ) -> Vec<u8> {
        let events_u64 = u64::try_from(max_uncorroborated_events).unwrap_or(u64::MAX);
        let grp_len = u64::try_from(attested_groups.len()).unwrap_or(u64::MAX);
        let mut msg =
            Vec::with_capacity(DOMAIN_PARTITION_POLICY.len() + 144 + attested_groups.len() * 32);
        msg.extend_from_slice(DOMAIN_PARTITION_POLICY);
        msg.extend_from_slice(custodian_pk);
        msg.extend_from_slice(external_corroborator_pk);
        msg.extend_from_slice(s3_star_auditor_pk);
        msg.extend_from_slice(&d_max_epochs.to_le_bytes());
        msg.extend_from_slice(&rolling_window_epochs.to_le_bytes());
        msg.extend_from_slice(&max_uncorroborated_duty_epochs.to_le_bytes());
        msg.extend_from_slice(&events_u64.to_le_bytes());
        msg.extend_from_slice(&base_probation_epochs.to_le_bytes());
        msg.extend_from_slice(&grp_len.to_le_bytes());
        for grp in attested_groups {
            msg.extend_from_slice(grp);
        }
        msg
    }

    #[allow(clippy::too_many_arguments)]
    fn new(
        d_max_epochs: u64,
        rolling_window_epochs: u64,
        max_uncorroborated_duty_epochs: u64,
        max_uncorroborated_events: usize,
        base_probation_epochs: u64,
        custodian_pk: [u8; 32],
        external_corroborator_pk: [u8; 32],
        s3_star_auditor_pk: [u8; 32],
        attested_groups: BTreeSet<[u8; 32]>,
        external_corroborator_policy_sig: &[u8; 64],
    ) -> Result<Self, HostError> {
        if d_max_epochs == 0
            || rolling_window_epochs == 0
            || max_uncorroborated_duty_epochs == 0
            || max_uncorroborated_duty_epochs >= rolling_window_epochs
            || max_uncorroborated_events == 0
            || base_probation_epochs == 0
            || attested_groups.is_empty()
        {
            return Err(HostError::InvalidConfiguration(
                "PartitionDutyCycleGuard requires positive thresholds, non-empty attested_groups, base_probation >= 1, and duty cap < rolling window",
            ));
        }
        if custodian_pk == external_corroborator_pk
            || custodian_pk == s3_star_auditor_pk
            || external_corroborator_pk == s3_star_auditor_pk
        {
            return Err(HostError::LeaseViolation(
                "partition custodian, external corroborator, and S3* auditor keys must be pairwise distinct",
            ));
        }
        let corr_vk = VerifyingKey::from_bytes(&external_corroborator_pk)
            .map_err(|_| HostError::MalformedSignature)?;
        let policy_msg = Self::policy_message(
            &custodian_pk,
            &external_corroborator_pk,
            &s3_star_auditor_pk,
            d_max_epochs,
            rolling_window_epochs,
            max_uncorroborated_duty_epochs,
            max_uncorroborated_events,
            base_probation_epochs,
            &attested_groups,
        );
        corr_vk
            .verify_strict(&policy_msg, &Signature::from_bytes(external_corroborator_policy_sig))
            .map_err(|_| HostError::MalformedSignature)?;
        let policy_digest = *blake3::hash(&policy_msg).as_bytes();
        Ok(Self {
            d_max_epochs,
            rolling_window_epochs,
            max_uncorroborated_duty_epochs,
            max_uncorroborated_events,
            base_probation_epochs,
            custodian_pk,
            external_corroborator_pk,
            s3_star_auditor_pk,
            attested_groups,
            last_epoch: None,
            policy_digest,
            policy_pinned_on_ledger: false,
            hydrated: false,
            groups: BTreeMap::new(),
        })
    }

    /// Reconstructs and hydrates partition duty-cycle, stand-down, `S3*`, and probation state
    /// from persisted `CONTINGENCY_TAPE` records in `ledger`.
    #[allow(clippy::too_many_arguments)]
    pub fn from_ledger(
        d_max_epochs: u64,
        rolling_window_epochs: u64,
        max_uncorroborated_duty_epochs: u64,
        max_uncorroborated_events: usize,
        base_probation_epochs: u64,
        custodian_pk: [u8; 32],
        external_corroborator_pk: [u8; 32],
        s3_star_auditor_pk: [u8; 32],
        attested_groups: BTreeSet<[u8; 32]>,
        external_corroborator_policy_sig: &[u8; 64],
        ledger: &CustodyLedger,
    ) -> Result<Self, HostError> {
        let mut instance = Self::new(
            d_max_epochs,
            rolling_window_epochs,
            max_uncorroborated_duty_epochs,
            max_uncorroborated_events,
            base_probation_epochs,
            custodian_pk,
            external_corroborator_pk,
            s3_star_auditor_pk,
            attested_groups,
            external_corroborator_policy_sig,
        )?;
        let _ = instance.hydrate_from_ledger(ledger)?;
        instance.ensure_policy_pinned(ledger, instance.last_epoch.unwrap_or(0))?;
        Ok(instance)
    }

    fn prune_window(state: &mut GroupPartitionState, rolling_window_epochs: u64, now_epoch: u64) {
        let win_start = now_epoch.saturating_sub(rolling_window_epochs);
        while let Some(front) = state.episodes.front() {
            if front.ended_epoch <= win_start {
                state.episodes.pop_front();
            } else {
                break;
            }
        }
    }

    fn consolidated_in_window(&self, now_epoch: u64) -> (u64, usize) {
        let win_start = now_epoch.saturating_sub(self.rolling_window_epochs);
        let mut duty = 0_u64;
        let mut events = 0_usize;
        for state in self.groups.values() {
            for e in &state.episodes {
                if e.ended_epoch > win_start {
                    duty = duty.saturating_add(e.duration_epochs);
                    events = events.saturating_add(1);
                }
            }
        }
        (duty, events)
    }

    /// Replays all matching partition episode, stand-down clearance, and `S3*` clearance records
    /// from `CONTINGENCY_TAPE`, restoring rolling episodes, probation, and latches idempotently.
    /// Replays all persisted partition episodes, consolidated latches, and Ed25519-verified
    /// clearances for `self.custodian_pk` from `CONTINGENCY_TAPE`, rejecting forged or unsigned clearances.
    pub fn hydrate_from_ledger(&mut self, ledger: &CustodyLedger) -> Result<usize, HostError> {
        self.hydrated = false;
        self.groups.clear();
        self.last_epoch = None;
        self.policy_pinned_on_ledger = false;
        let ep_len = DOMAIN_PARTITION_EPISODE.len() + 32 + 32 + 8 + 8 + 8 + 1 + 1;
        let cons_len = DOMAIN_PARTITION_CONSOLIDATED_LATCH.len() + 32 + 32 + 8 + 8;
        let clr_v1_len = DOMAIN_PARTITION_CLEAR_V1.len() + 32 + 32 + 8 + 8 + 8 + 32;
        let clr_len = DOMAIN_PARTITION_CLEAR.len() + 32 + 32 + 8 + 8 + 8 + 32 + 64;
        let s3_v1_len = DOMAIN_PARTITION_S3_CLEAR_V1.len() + 32 + 32 + 8 + 8 + 32;
        let s3_len = DOMAIN_PARTITION_S3_CLEAR.len() + 32 + 32 + 8 + 8 + 32 + 64;
        let pin_len = DOMAIN_PARTITION_POLICY_PIN.len() + 32 + 32;
        let total = ledger.heads()?.contingency_total_sealed;
        let mut replayed = 0_usize;
        for seq in 1..=total {
            let rec = ledger.read_contingency(seq)?;
            if rec.payload.len() == ep_len && rec.payload.starts_with(DOMAIN_PARTITION_EPISODE) {
                let off = DOMAIN_PARTITION_EPISODE.len();
                let rec_custodian: [u8; 32] = rec.payload[off..off + 32]
                    .try_into()
                    .map_err(|_| HostError::InvalidConfiguration("corrupt partition custodian"))?;
                if rec_custodian != self.custodian_pk {
                    continue;
                }
                let group_id: [u8; 32] = rec.payload[off + 32..off + 64]
                    .try_into()
                    .map_err(|_| HostError::InvalidConfiguration("corrupt partition group_id"))?;
                let now_epoch = u64::from_le_bytes(
                    rec.payload[off + 64..off + 72]
                        .try_into()
                        .map_err(|_| HostError::InvalidConfiguration("corrupt partition now"))?,
                );
                let duration_epochs = u64::from_le_bytes(
                    rec.payload[off + 72..off + 80]
                        .try_into()
                        .map_err(|_| HostError::InvalidConfiguration("corrupt partition duration"))?,
                );
                let stand_down_seq = u64::from_le_bytes(
                    rec.payload[off + 80..off + 88]
                        .try_into()
                        .map_err(|_| HostError::InvalidConfiguration("corrupt partition seq"))?,
                );
                let stand_down_latched = rec.payload[off + 88] != 0;
                let s3_star_audit_required = rec.payload[off + 89] != 0;
                let state = self.groups.entry(group_id).or_default();
                if self.last_epoch.is_some_and(|p| now_epoch < p)
                    || state.last_epoch.is_some_and(|p| now_epoch < p)
                {
                    return Err(HostError::LeaseViolation(
                        "non-monotonic now_epoch in partition episode on CONTINGENCY_TAPE",
                    ));
                }
                Self::prune_window(state, self.rolling_window_epochs, now_epoch);
                state.episodes.push_back(PartitionEpisode {
                    ended_epoch: now_epoch,
                    duration_epochs,
                });
                state.stand_down_seq = stand_down_seq;
                state.stand_down_latched = stand_down_latched;
                state.s3_star_audit_required = s3_star_audit_required;
                state.last_epoch = Some(now_epoch);
                self.last_epoch = Some(now_epoch);
                replayed = replayed.saturating_add(1);
            } else if rec.payload.len() == cons_len
                && rec.payload.starts_with(DOMAIN_PARTITION_CONSOLIDATED_LATCH)
            {
                let off = DOMAIN_PARTITION_CONSOLIDATED_LATCH.len();
                let rec_custodian: [u8; 32] = rec.payload[off..off + 32]
                    .try_into()
                    .map_err(|_| HostError::InvalidConfiguration("corrupt consolidated custodian"))?;
                if rec_custodian != self.custodian_pk {
                    continue;
                }
                let group_id: [u8; 32] = rec.payload[off + 32..off + 64]
                    .try_into()
                    .map_err(|_| HostError::InvalidConfiguration("corrupt consolidated group_id"))?;
                let now_epoch = u64::from_le_bytes(
                    rec.payload[off + 64..off + 72]
                        .try_into()
                        .map_err(|_| HostError::InvalidConfiguration("corrupt consolidated now"))?,
                );
                let stand_down_seq = u64::from_le_bytes(
                    rec.payload[off + 72..off + 80]
                        .try_into()
                        .map_err(|_| HostError::InvalidConfiguration("corrupt consolidated seq"))?,
                );
                let state = self.groups.entry(group_id).or_default();
                if self.last_epoch.is_some_and(|p| now_epoch < p)
                    || state.last_epoch.is_some_and(|p| now_epoch < p)
                {
                    return Err(HostError::LeaseViolation(
                        "non-monotonic now_epoch in consolidated partition latch on CONTINGENCY_TAPE",
                    ));
                }
                state.stand_down_seq = state.stand_down_seq.max(stand_down_seq);
                state.stand_down_latched = true;
                state.s3_star_audit_required = true;
                state.last_epoch = Some(now_epoch);
                self.last_epoch = Some(now_epoch);
                replayed = replayed.saturating_add(1);
            } else if rec.payload.len() == clr_v1_len
                && rec.payload.starts_with(DOMAIN_PARTITION_CLEAR_V1)
            {
                let off = DOMAIN_PARTITION_CLEAR_V1.len();
                let rec_custodian: [u8; 32] = rec.payload[off..off + 32]
                    .try_into()
                    .map_err(|_| HostError::InvalidConfiguration("corrupt v1 clear custodian"))?;
                if rec_custodian == self.custodian_pk {
                    return Err(HostError::MalformedSignature);
                }
            } else if rec.payload.len() == clr_len && rec.payload.starts_with(DOMAIN_PARTITION_CLEAR)
            {
                let off = DOMAIN_PARTITION_CLEAR.len();
                let rec_custodian: [u8; 32] = rec.payload[off..off + 32]
                    .try_into()
                    .map_err(|_| HostError::InvalidConfiguration("corrupt clear custodian"))?;
                if rec_custodian != self.custodian_pk {
                    continue;
                }
                let group_id: [u8; 32] = rec.payload[off + 32..off + 64]
                    .try_into()
                    .map_err(|_| HostError::InvalidConfiguration("corrupt clear group_id"))?;
                let stand_down_seq = u64::from_le_bytes(
                    rec.payload[off + 64..off + 72]
                        .try_into()
                        .map_err(|_| HostError::InvalidConfiguration("corrupt clear seq"))?,
                );
                let probation_until_epoch = u64::from_le_bytes(
                    rec.payload[off + 72..off + 80]
                        .try_into()
                        .map_err(|_| HostError::InvalidConfiguration("corrupt clear probation"))?,
                );
                let now_epoch = u64::from_le_bytes(
                    rec.payload[off + 80..off + 88]
                        .try_into()
                        .map_err(|_| HostError::InvalidConfiguration("corrupt clear now"))?,
                );
                let reconciliation_digest: [u8; 32] = rec.payload[off + 88..off + 120]
                    .try_into()
                    .map_err(|_| HostError::InvalidConfiguration("corrupt clear digest"))?;
                let corroborator_sig: [u8; 64] = rec.payload[off + 120..off + 184]
                    .try_into()
                    .map_err(|_| HostError::InvalidConfiguration("corrupt clear sig"))?;
                if !self.attested_groups.contains(&group_id)
                    || !self
                        .groups
                        .get(&group_id)
                        .is_some_and(|st| st.stand_down_latched && st.stand_down_seq == stand_down_seq)
                {
                    return Err(HostError::LeaseViolation(
                        "forged or mismatched partition reconciliation clearance on CONTINGENCY_TAPE",
                    ));
                }
                let expected_msg = self.reconciliation_message(
                    &group_id,
                    stand_down_seq,
                    &reconciliation_digest,
                    now_epoch,
                );
                let corr_vk = VerifyingKey::from_bytes(&self.external_corroborator_pk)
                    .map_err(|_| HostError::MalformedSignature)?;
                corr_vk
                    .verify_strict(&expected_msg, &Signature::from_bytes(&corroborator_sig))
                    .map_err(|_| HostError::MalformedSignature)?;
                let state = self.groups.entry(group_id).or_default();
                if self.last_epoch.is_some_and(|p| now_epoch < p)
                    || state.last_epoch.is_some_and(|p| now_epoch < p)
                {
                    return Err(HostError::LeaseViolation(
                        "non-monotonic now_epoch in partition reconciliation clearance on CONTINGENCY_TAPE",
                    ));
                }
                let expected_backoff = self
                    .base_probation_epochs
                    .saturating_mul(1_u64 << state.violation_strikes.min(20));
                let expected_probation = now_epoch.saturating_add(expected_backoff);
                if probation_until_epoch != expected_probation {
                    return Err(HostError::LeaseViolation(
                        "tampered probation_until_epoch in partition reconciliation clearance on CONTINGENCY_TAPE",
                    ));
                }
                Self::prune_window(state, self.rolling_window_epochs, now_epoch);
                state.violation_strikes = state.violation_strikes.saturating_add(1);
                state.probation_until_epoch = expected_probation;
                state.stand_down_latched = false;
                state.last_epoch = Some(now_epoch);
                self.last_epoch = Some(now_epoch);
                replayed = replayed.saturating_add(1);
            } else if rec.payload.len() == s3_v1_len
                && rec.payload.starts_with(DOMAIN_PARTITION_S3_CLEAR_V1)
            {
                let off = DOMAIN_PARTITION_S3_CLEAR_V1.len();
                let rec_custodian: [u8; 32] = rec.payload[off..off + 32]
                    .try_into()
                    .map_err(|_| HostError::InvalidConfiguration("corrupt v1 s3 custodian"))?;
                if rec_custodian == self.custodian_pk {
                    return Err(HostError::MalformedSignature);
                }
            } else if rec.payload.len() == s3_len
                && rec.payload.starts_with(DOMAIN_PARTITION_S3_CLEAR)
            {
                let off = DOMAIN_PARTITION_S3_CLEAR.len();
                let rec_custodian: [u8; 32] = rec.payload[off..off + 32]
                    .try_into()
                    .map_err(|_| HostError::InvalidConfiguration("corrupt s3 custodian"))?;
                if rec_custodian != self.custodian_pk {
                    continue;
                }
                let group_id: [u8; 32] = rec.payload[off + 32..off + 64]
                    .try_into()
                    .map_err(|_| HostError::InvalidConfiguration("corrupt s3 group_id"))?;
                let stand_down_seq = u64::from_le_bytes(
                    rec.payload[off + 64..off + 72]
                        .try_into()
                        .map_err(|_| HostError::InvalidConfiguration("corrupt s3 seq"))?,
                );
                let now_epoch = u64::from_le_bytes(
                    rec.payload[off + 72..off + 80]
                        .try_into()
                        .map_err(|_| HostError::InvalidConfiguration("corrupt s3 now"))?,
                );
                let audit_digest: [u8; 32] = rec.payload[off + 80..off + 112]
                    .try_into()
                    .map_err(|_| HostError::InvalidConfiguration("corrupt s3 digest"))?;
                let auditor_sig: [u8; 64] = rec.payload[off + 112..off + 176]
                    .try_into()
                    .map_err(|_| HostError::InvalidConfiguration("corrupt s3 sig"))?;
                if !self.attested_groups.contains(&group_id)
                    || !self.groups.get(&group_id).is_some_and(|st| {
                        !st.stand_down_latched
                            && st.s3_star_audit_required
                            && st.stand_down_seq == stand_down_seq
                            && now_epoch >= st.probation_until_epoch
                    })
                {
                    return Err(HostError::LeaseViolation(
                        "forged or premature partition S3* clearance on CONTINGENCY_TAPE",
                    ));
                }
                let expected_msg = self.s3_star_clearance_message(
                    &group_id,
                    stand_down_seq,
                    &audit_digest,
                    now_epoch,
                );
                let s3_vk = VerifyingKey::from_bytes(&self.s3_star_auditor_pk)
                    .map_err(|_| HostError::MalformedSignature)?;
                s3_vk
                    .verify_strict(&expected_msg, &Signature::from_bytes(&auditor_sig))
                    .map_err(|_| HostError::MalformedSignature)?;
                let state = self.groups.entry(group_id).or_default();
                if self.last_epoch.is_some_and(|p| now_epoch < p)
                    || state.last_epoch.is_some_and(|p| now_epoch < p)
                {
                    return Err(HostError::LeaseViolation(
                        "non-monotonic now_epoch in partition S3* clearance on CONTINGENCY_TAPE",
                    ));
                }
                state.s3_star_audit_required = false;
                state.last_epoch = Some(now_epoch);
                self.last_epoch = Some(now_epoch);
                replayed = replayed.saturating_add(1);
            } else if rec.payload.len() == pin_len
                && rec.payload.starts_with(DOMAIN_PARTITION_POLICY_PIN)
            {
                let off = DOMAIN_PARTITION_POLICY_PIN.len();
                let rec_custodian: [u8; 32] = rec.payload[off..off + 32].try_into().map_err(
                    |_| HostError::InvalidConfiguration("corrupt partition policy pin"),
                )?;
                if rec_custodian != self.custodian_pk {
                    continue;
                }
                let rec_digest: [u8; 32] = rec.payload[off + 32..off + 64].try_into().map_err(
                    |_| HostError::InvalidConfiguration("corrupt partition pin digest"),
                )?;
                if rec_digest != self.policy_digest {
                    return Err(HostError::LeaseViolation(
                        "PartitionDutyCycleGuard policy downgrade or mismatch rejected against pinned CONTINGENCY_TAPE policy",
                    ));
                }
                self.policy_pinned_on_ledger = true;
                replayed = replayed.saturating_add(1);
            }
        }
        self.hydrated = true;
        Ok(replayed)
    }

    /// Returns the canonical BLAKE3 digest of this guard's corroborator-attested partition policy.
    #[must_use]
    pub const fn policy_digest(&self) -> [u8; 32] {
        self.policy_digest
    }

    /// Explicitly pins `policy_digest` onto `CONTINGENCY_TAPE` (`DOMAIN_PARTITION_POLICY_PIN`) and
    /// rejects any conflicting policy pin already sealed for `custodian_pk`.
    pub fn pin_policy_persisted(&mut self, ledger: &CustodyLedger) -> Result<(), HostError> {
        if !self.hydrated {
            return Err(HostError::LeaseViolation(
                "PartitionDutyCycleGuard must be hydrated from CustodyLedger",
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
        let pin_len = DOMAIN_PARTITION_POLICY_PIN.len() + 32 + 32;
        let total = ledger.heads()?.contingency_total_sealed;
        for seq in 1..=total {
            let rec = ledger.read_contingency(seq)?;
            if rec.payload.len() == pin_len
                && rec.payload.starts_with(DOMAIN_PARTITION_POLICY_PIN)
            {
                let off = DOMAIN_PARTITION_POLICY_PIN.len();
                let rec_custodian: [u8; 32] = rec.payload[off..off + 32].try_into().map_err(
                    |_| HostError::InvalidConfiguration("corrupt partition policy pin"),
                )?;
                if rec_custodian != self.custodian_pk {
                    continue;
                }
                let rec_digest: [u8; 32] = rec.payload[off + 32..off + 64].try_into().map_err(
                    |_| HostError::InvalidConfiguration("corrupt partition pin digest"),
                )?;
                if rec_digest != self.policy_digest {
                    return Err(HostError::LeaseViolation(
                        "PartitionDutyCycleGuard policy downgrade or mismatch rejected against pinned CONTINGENCY_TAPE policy",
                    ));
                }
                self.policy_pinned_on_ledger = true;
                return Ok(());
            }
        }
        let mut payload = Vec::with_capacity(pin_len);
        payload.extend_from_slice(DOMAIN_PARTITION_POLICY_PIN);
        payload.extend_from_slice(&self.custodian_pk);
        payload.extend_from_slice(&self.policy_digest);
        ledger.append_contingency(now_epoch, now_epoch, &payload)?;
        self.policy_pinned_on_ledger = true;
        Ok(())
    }

    /// Canonical replay-protected message signed by `external_corroborator_pk` bound to
    /// `(custodian_pk, external_corroborator_pk, group_id, stand_down_seq, reconciliation_digest, now_epoch)`.
    #[must_use]
    pub fn reconciliation_message(
        &self,
        group_id: &[u8; 32],
        stand_down_seq: u64,
        reconciliation_digest: &[u8; 32],
        now_epoch: u64,
    ) -> Vec<u8> {
        let mut msg = Vec::with_capacity(DOMAIN_PARTITION_CLEAR.len() + 144);
        msg.extend_from_slice(DOMAIN_PARTITION_CLEAR);
        msg.extend_from_slice(&self.custodian_pk);
        msg.extend_from_slice(&self.external_corroborator_pk);
        msg.extend_from_slice(group_id);
        msg.extend_from_slice(&stand_down_seq.to_le_bytes());
        msg.extend_from_slice(reconciliation_digest);
        msg.extend_from_slice(&now_epoch.to_le_bytes());
        msg
    }

    /// Canonical replay-protected message signed by `s3_star_auditor_pk` to clear `s3_star_audit_required`
    /// once post-clearance probation has elapsed (`custodian_pk, s3_star_auditor_pk, group_id, stand_down_seq, audit_digest, now_epoch`; `Ch. 40 §5`).
    #[must_use]
    pub fn s3_star_clearance_message(
        &self,
        group_id: &[u8; 32],
        stand_down_seq: u64,
        audit_digest: &[u8; 32],
        now_epoch: u64,
    ) -> Vec<u8> {
        let mut msg = Vec::with_capacity(DOMAIN_PARTITION_S3_CLEAR.len() + 144);
        msg.extend_from_slice(DOMAIN_PARTITION_S3_CLEAR);
        msg.extend_from_slice(&self.custodian_pk);
        msg.extend_from_slice(&self.s3_star_auditor_pk);
        msg.extend_from_slice(group_id);
        msg.extend_from_slice(&stand_down_seq.to_le_bytes());
        msg.extend_from_slice(audit_digest);
        msg.extend_from_slice(&now_epoch.to_le_bytes());
        msg
    }

    /// Records an uncorroborated silent partition episode for attested actuator `group_id`,
    /// summing duty across BOTH `group_id` and all custodian-wide attested groups in the rolling
    /// window so sharding cannot evade `Regime III-A` stand-down + `S3*` escalation.
    pub fn record_uncorroborated_partition(
        &mut self,
        group_id: [u8; 32],
        duration_epochs: u64,
        ledger: &CustodyLedger,
        now_epoch: u64,
    ) -> Result<PartitionStatus, HostError> {
        if !self.hydrated {
            return Err(HostError::LeaseViolation(
                "PartitionDutyCycleGuard must be hydrated from CustodyLedger",
            ));
        }
        if duration_epochs == 0 {
            return Err(HostError::InvalidConfiguration(
                "partition duration_epochs must be positive",
            ));
        }
        if !self.attested_groups.contains(&group_id) {
            return Err(HostError::LeaseViolation(
                "unregistered actuator group_id rejected by PartitionDutyCycleGuard",
            ));
        }
        self.ensure_policy_pinned(ledger, now_epoch)?;
        if let Some(prev) = self.last_epoch {
            if now_epoch < prev {
                return Err(HostError::InvalidConfiguration(
                    "PartitionDutyCycleGuard requires custodian-wide monotonic now_epoch",
                ));
            }
        }
        let prev_groups = self.groups.clone();
        {
            let state = self.groups.entry(group_id).or_default();
            if let Some(prev) = state.last_epoch {
                if now_epoch < prev {
                    return Err(HostError::InvalidConfiguration(
                        "PartitionDutyCycleGuard requires monotonic now_epoch",
                    ));
                }
            }
            Self::prune_window(state, self.rolling_window_epochs, now_epoch);
            state.episodes.push_back(PartitionEpisode {
                ended_epoch: now_epoch,
                duration_epochs,
            });
            state.last_epoch = Some(now_epoch);
        }

        let (cons_duty, cons_events) = self.consolidated_in_window(now_epoch);
        let consolidated_tripped = cons_duty > self.max_uncorroborated_duty_epochs
            || cons_events >= self.max_uncorroborated_events;
        let (
            cumulative_duty_epochs,
            uncorroborated_events,
            stand_down_seq,
            stand_down_latched,
            s3_star_audit_required,
            probation_until_epoch,
        ) = {
            let state = self.groups.entry(group_id).or_default();
            let cumulative_duty_epochs = state
                .episodes
                .iter()
                .fold(0_u64, |acc, e| acc.saturating_add(e.duration_epochs));
            let uncorroborated_events = state.episodes.len();

            let in_probation = state.probation_until_epoch > 0
                && (now_epoch < state.probation_until_epoch
                    || (duration_epochs > 0
                        && now_epoch.saturating_sub(duration_epochs) < state.probation_until_epoch));
            let tripped = duration_epochs > self.d_max_epochs
                || cumulative_duty_epochs > self.max_uncorroborated_duty_epochs
                || uncorroborated_events >= self.max_uncorroborated_events
                || consolidated_tripped
                || in_probation;
            if tripped {
                if !state.stand_down_latched {
                    state.stand_down_seq = state.stand_down_seq.saturating_add(1);
                }
                state.stand_down_latched = true;
                state.s3_star_audit_required = true;
            }
            (
                cumulative_duty_epochs,
                uncorroborated_events,
                state.stand_down_seq,
                state.stand_down_latched,
                state.s3_star_audit_required,
                state.probation_until_epoch,
            )
        };

        let mut payload = Vec::with_capacity(DOMAIN_PARTITION_EPISODE.len() + 90);
        payload.extend_from_slice(DOMAIN_PARTITION_EPISODE);
        payload.extend_from_slice(&self.custodian_pk);
        payload.extend_from_slice(&group_id);
        payload.extend_from_slice(&now_epoch.to_le_bytes());
        payload.extend_from_slice(&duration_epochs.to_le_bytes());
        payload.extend_from_slice(&stand_down_seq.to_le_bytes());
        payload.push(u8::from(stand_down_latched));
        payload.push(u8::from(s3_star_audit_required));
        if let Err(err) = ledger.append_contingency(now_epoch, now_epoch, &payload) {
            self.groups = prev_groups;
            return Err(err.into());
        }

        if consolidated_tripped {
            let win_start = now_epoch.saturating_sub(self.rolling_window_epochs);
            let other_contributing: Vec<[u8; 32]> = self
                .groups
                .iter()
                .filter_map(|(&gid, st)| {
                    if gid != group_id && st.episodes.iter().any(|e| e.ended_epoch > win_start) {
                        Some(gid)
                    } else {
                        None
                    }
                })
                .collect();
            for other_gid in other_contributing {
                let seq = {
                    let st = self.groups.entry(other_gid).or_default();
                    if !st.stand_down_latched {
                        st.stand_down_seq = st.stand_down_seq.saturating_add(1);
                    }
                    st.stand_down_latched = true;
                    st.s3_star_audit_required = true;
                    st.last_epoch = Some(st.last_epoch.map_or(now_epoch, |p| p.max(now_epoch)));
                    st.stand_down_seq
                };
                let mut c_payload =
                    Vec::with_capacity(DOMAIN_PARTITION_CONSOLIDATED_LATCH.len() + 80);
                c_payload.extend_from_slice(DOMAIN_PARTITION_CONSOLIDATED_LATCH);
                c_payload.extend_from_slice(&self.custodian_pk);
                c_payload.extend_from_slice(&other_gid);
                c_payload.extend_from_slice(&now_epoch.to_le_bytes());
                c_payload.extend_from_slice(&seq.to_le_bytes());
                if let Err(err) = ledger.append_contingency(now_epoch, now_epoch, &c_payload) {
                    self.groups = prev_groups;
                    return Err(err.into());
                }
            }
        }

        self.last_epoch = Some(now_epoch);

        Ok(PartitionStatus {
            cumulative_duty_epochs,
            uncorroborated_events,
            stand_down_seq,
            stand_down_latched,
            s3_star_audit_required,
            probation_until_epoch,
            witness_weight_zero: stand_down_latched
                || s3_star_audit_required
                || now_epoch < probation_until_epoch,
        })
    }

    /// Current partition status for `group_id` evaluated across the rolling window ending at `now_epoch`.
    #[must_use]
    pub fn status(&self, group_id: &[u8; 32], now_epoch: u64) -> PartitionStatus {
        let Some(state) = self.groups.get(group_id) else {
            return PartitionStatus {
                cumulative_duty_epochs: 0,
                uncorroborated_events: 0,
                stand_down_seq: 0,
                stand_down_latched: false,
                s3_star_audit_required: false,
                probation_until_epoch: 0,
                witness_weight_zero: false,
            };
        };
        let win_start = now_epoch.saturating_sub(self.rolling_window_epochs);
        let mut cumulative_duty_epochs = 0_u64;
        let mut uncorroborated_events = 0_usize;
        for e in &state.episodes {
            if e.ended_epoch > win_start {
                cumulative_duty_epochs = cumulative_duty_epochs.saturating_add(e.duration_epochs);
                uncorroborated_events = uncorroborated_events.saturating_add(1);
            }
        }
        PartitionStatus {
            cumulative_duty_epochs,
            uncorroborated_events,
            stand_down_seq: state.stand_down_seq,
            stand_down_latched: state.stand_down_latched,
            s3_star_audit_required: state.s3_star_audit_required,
            probation_until_epoch: state.probation_until_epoch,
            witness_weight_zero: state.stand_down_latched
                || state.s3_star_audit_required
                || now_epoch < state.probation_until_epoch,
        }
    }

    /// Pinned custodian verifying key bound to this partition duty-cycle guard.
    #[must_use]
    pub const fn custodian_pk(&self) -> [u8; 32] {
        self.custodian_pk
    }

    /// Returns `true` if ANY attested actuator group currently carries a latched `Regime III-A`
    /// stand-down (`F2(b)`).
    #[must_use]
    pub fn any_stand_down_latched(&self) -> bool {
        self.groups.values().any(|st| st.stand_down_latched)
    }

    /// Clears a latched partition stand-down ONLY on verified `stand_down_seq`-bound external
    /// corroborator signature over offline log reconciliation, retaining in-window blackout history
    /// and `s3_star_audit_required`, entering exponential-backoff zero-witness-weight probation,
    /// and persisting the clearance record to `CustodyLedger`.
    pub fn clear_with_corroborated_reconciliation(
        &mut self,
        group_id: [u8; 32],
        reconciliation_digest: &[u8; 32],
        now_epoch: u64,
        corroborator_sig: &[u8; 64],
        ledger: &CustodyLedger,
    ) -> Result<(), HostError> {
        if !self.hydrated {
            return Err(HostError::LeaseViolation(
                "PartitionDutyCycleGuard must be hydrated from CustodyLedger",
            ));
        }
        if !self.attested_groups.contains(&group_id) {
            return Err(HostError::LeaseViolation(
                "unregistered actuator group_id rejected by PartitionDutyCycleGuard",
            ));
        }
        self.ensure_policy_pinned(ledger, now_epoch)?;
        if let Some(prev) = self.last_epoch {
            if now_epoch < prev {
                return Err(HostError::InvalidConfiguration(
                    "PartitionDutyCycleGuard requires custodian-wide monotonic now_epoch",
                ));
            }
        }
        let (stand_down_seq, violation_strikes, last_epoch) = {
            let state = self
                .groups
                .get(&group_id)
                .ok_or(HostError::LeaseViolation("no active partition state for group_id"))?;
            if !state.stand_down_latched {
                return Err(HostError::LeaseViolation(
                    "partition group is not currently latched in stand-down",
                ));
            }
            if let Some(prev) = state.last_epoch {
                if now_epoch < prev {
                    return Err(HostError::InvalidConfiguration(
                        "PartitionDutyCycleGuard requires monotonic now_epoch",
                    ));
                }
            }
            (state.stand_down_seq, state.violation_strikes, state.last_epoch)
        };
        let _ = last_epoch;
        let vk = VerifyingKey::from_bytes(&self.external_corroborator_pk)
            .map_err(|_| HostError::MalformedSignature)?;
        let msg = self.reconciliation_message(
            &group_id,
            stand_down_seq,
            reconciliation_digest,
            now_epoch,
        );
        vk.verify_strict(&msg, &Signature::from_bytes(corroborator_sig))
            .map_err(|_| HostError::MalformedSignature)?;

        let shift = violation_strikes.min(20);
        let backoff = self
            .base_probation_epochs
            .saturating_mul(1_u64 << shift);
        let next_probation = now_epoch.saturating_add(backoff);

        let mut payload = Vec::with_capacity(DOMAIN_PARTITION_CLEAR.len() + 184);
        payload.extend_from_slice(DOMAIN_PARTITION_CLEAR);
        payload.extend_from_slice(&self.custodian_pk);
        payload.extend_from_slice(&group_id);
        payload.extend_from_slice(&stand_down_seq.to_le_bytes());
        payload.extend_from_slice(&next_probation.to_le_bytes());
        payload.extend_from_slice(&now_epoch.to_le_bytes());
        payload.extend_from_slice(reconciliation_digest);
        payload.extend_from_slice(corroborator_sig);
        ledger.append_contingency(now_epoch, now_epoch, &payload)?;

        if let Some(state) = self.groups.get_mut(&group_id) {
            Self::prune_window(state, self.rolling_window_epochs, now_epoch);
            state.violation_strikes = state.violation_strikes.saturating_add(1);
            state.probation_until_epoch = next_probation;
            state.stand_down_latched = false;
            state.last_epoch = Some(now_epoch);
        }
        self.last_epoch = Some(now_epoch);
        Ok(())
    }

    /// Clears `s3_star_audit_required` strictly AFTER stand-down clearance and probation expiry
    /// (`now_epoch >= probation_until_epoch`), gated on a strict `s3_star_auditor_pk` signature
    /// bound to `(custodian_pk, s3_star_auditor_pk, group_id, stand_down_seq, audit_digest, now_epoch)`
    /// and persisted to `CustodyLedger`.
    pub fn clear_s3_star_audit(
        &mut self,
        group_id: [u8; 32],
        audit_digest: &[u8; 32],
        now_epoch: u64,
        auditor_sig: &[u8; 64],
        ledger: &CustodyLedger,
    ) -> Result<(), HostError> {
        if !self.hydrated {
            return Err(HostError::LeaseViolation(
                "PartitionDutyCycleGuard must be hydrated from CustodyLedger",
            ));
        }
        if !self.attested_groups.contains(&group_id) {
            return Err(HostError::LeaseViolation(
                "unregistered actuator group_id rejected by PartitionDutyCycleGuard",
            ));
        }
        self.ensure_policy_pinned(ledger, now_epoch)?;
        if let Some(prev) = self.last_epoch {
            if now_epoch < prev {
                return Err(HostError::InvalidConfiguration(
                    "PartitionDutyCycleGuard requires custodian-wide monotonic now_epoch",
                ));
            }
        }
        let stand_down_seq = {
            let state = self
                .groups
                .get(&group_id)
                .ok_or(HostError::LeaseViolation("no active partition state for group_id"))?;
            if state.stand_down_latched {
                return Err(HostError::LeaseViolation(
                    "cannot clear S3* audit while stand-down remains latched",
                ));
            }
            if !state.s3_star_audit_required {
                return Err(HostError::LeaseViolation(
                    "partition group has no pending S3* audit requirement",
                ));
            }
            if let Some(prev) = state.last_epoch {
                if now_epoch < prev {
                    return Err(HostError::InvalidConfiguration(
                        "PartitionDutyCycleGuard requires monotonic now_epoch",
                    ));
                }
            }
            if now_epoch < state.probation_until_epoch {
                return Err(HostError::LeaseViolation(
                    "cannot clear S3* audit before probation_until_epoch elapses",
                ));
            }
            state.stand_down_seq
        };
        let vk = VerifyingKey::from_bytes(&self.s3_star_auditor_pk)
            .map_err(|_| HostError::MalformedSignature)?;
        let msg = self.s3_star_clearance_message(
            &group_id,
            stand_down_seq,
            audit_digest,
            now_epoch,
        );
        vk.verify_strict(&msg, &Signature::from_bytes(auditor_sig))
            .map_err(|_| HostError::MalformedSignature)?;

        let mut payload = Vec::with_capacity(DOMAIN_PARTITION_S3_CLEAR.len() + 176);
        payload.extend_from_slice(DOMAIN_PARTITION_S3_CLEAR);
        payload.extend_from_slice(&self.custodian_pk);
        payload.extend_from_slice(&group_id);
        payload.extend_from_slice(&stand_down_seq.to_le_bytes());
        payload.extend_from_slice(&now_epoch.to_le_bytes());
        payload.extend_from_slice(audit_digest);
        payload.extend_from_slice(auditor_sig);
        ledger.append_contingency(now_epoch, now_epoch, &payload)?;

        if let Some(state) = self.groups.get_mut(&group_id) {
            state.s3_star_audit_required = false;
            state.last_epoch = Some(now_epoch);
        }
        self.last_epoch = Some(now_epoch);
        Ok(())
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use ed25519_dalek::{Signer, SigningKey};
    use std::path::PathBuf;

    struct TempDirGuard(PathBuf);
    impl Drop for TempDirGuard {
        fn drop(&mut self) {
            let _ = std::fs::remove_dir_all(&self.0);
        }
    }

    fn temp_ledger() -> (TempDirGuard, CustodyLedger) {
        let nanos = std::time::SystemTime::now()
            .duration_since(std::time::UNIX_EPOCH)
            .expect("time")
            .as_nanos();
        let dir = std::env::temp_dir().join(format!(
            "stoch_gov_test_{}_{}",
            std::process::id(),
            nanos
        ));
        std::fs::create_dir_all(&dir).expect("mkdir");
        let path = dir.join("custody.redb");
        let ledger = CustodyLedger::open_with_key(&path, [0x42; 32]).expect("open");
        (TempDirGuard(dir), ledger)
    }

    fn sign_attestation(
        forum: &SigningKey,
        target: &[u8; 32],
        mut att: LineageExitAttestation,
    ) -> LineageExitAttestation {
        att.external_forum_pk = forum.verifying_key().to_bytes();
        let payload = att.signing_payload(target);
        att.external_forum_sig = forum.sign(&payload).to_bytes();
        att
    }

    #[test]
    fn authorize_lineage_exit_enforces_sigs_latch_escrow_and_immutable_custody() {
        let (_dir, ledger) = temp_ledger();
        let target = [0xAA; 32];
        let custodian_sk = SigningKey::from_bytes(&[0x11; 32]);
        let verifier_sk = SigningKey::from_bytes(&[0x12; 32]);
        let collegiate_sk = SigningKey::from_bytes(&[0x13; 32]);
        let forum_sk = SigningKey::from_bytes(&[0x14; 32]);
        let receiver_sk = SigningKey::from_bytes(&[0x22; 32]);
        let custodian_pk = custodian_sk.verifying_key().to_bytes();
        let mut community_issuers = BTreeSet::new();
        community_issuers.insert(receiver_sk.verifying_key().to_bytes());
        let mut forums = BTreeSet::new();
        forums.insert(forum_sk.verifying_key().to_bytes());
        let metrics = LockFreeMetrics::new();

        // AllostaticCareLedger pins floor/wake hysteresis bounds at construction and latches during shift wear.
        assert!(AllostaticCareLedger::new(100, 0, 50).is_err());
        assert!(AllostaticCareLedger::new(100, 30, 30).is_err());
        assert!(AllostaticCareLedger::new(100, 30, 101).is_err());
        let mut care = AllostaticCareLedger::new(100, 30, 50).expect("valid care");
        care.record_shift_wear(75);
        assert!(care.vital_floor_breached());
        assert!(care.record_rest_recovery(20)); // s_vital = 45 < wake=50 remains latched!
        assert!(!care.record_rest_recovery(5)); // s_vital = 50 == wake clears cleanly!

        let mut latch = AlgedonicHaltLatch::from_ledger(
            custodian_pk,
            verifier_sk.verifying_key().to_bytes(),
            collegiate_sk.verifying_key().to_bytes(),
            &ledger,
        )
        .expect("valid latch");

        let receipt_id = [0xB3; 32];
        let base_att = LineageExitAttestation {
            custodian_pk,
            basin_receipt_id: receipt_id,
            external_forum_pk: [0; 32],
            external_forum_sig: [0; 64],
            pro_rata_liability_settled: true,
            escrow_deposited_millionths: 1_000_000,
            required_escrow_millionths: 1_000_000,
            conservative_default_bond_charged_millionths: 0,
            exiting_unit_obstruction_found: false,
            principal_obstructing_past_deadline: false,
            fpic_biophysical_scope_only: true,
            certified_epoch: 100,
        };
        let signed_valid = sign_attestation(&forum_sk, &target, base_att);

        // Unregistered external_forum_pk (even != custodian_pk and validly signed) cannot forge obstruction or default halt!
        let rogue_forum_sk = SigningKey::from_bytes(&[0x59; 32]);
        let mut rogue_att = base_att;
        rogue_att.principal_obstructing_past_deadline = true;
        rogue_att.conservative_default_bond_charged_millionths = 1_000_000;
        let signed_rogue = sign_attestation(&rogue_forum_sk, &[0x91; 32], rogue_att);
        assert!(matches!(
            ForkLocalLineage::authorize_lineage_exit(
                &ledger,
                &[0x91; 32],
                &custodian_pk,
                &community_issuers,
                &forums,
                None,
                &signed_rogue,
                &mut latch,
                100,
                &metrics,
            ),
            Err(HostError::LeaseViolation(_))
        ));
        assert!(!latch.is_latched());
        let mut rogue_block_att = base_att;
        rogue_block_att.exiting_unit_obstruction_found = true;
        let signed_rogue_block = sign_attestation(&rogue_forum_sk, &[0x92; 32], rogue_block_att);
        assert!(matches!(
            ForkLocalLineage::authorize_lineage_exit(
                &ledger,
                &[0x92; 32],
                &custodian_pk,
                &community_issuers,
                &forums,
                Some(&receipt_id),
                &signed_rogue_block,
                &mut latch,
                100,
                &metrics,
            ),
            Err(HostError::LeaseViolation(_))
        ));

        // Unsigned/forged attestation from pinned forum must still fail before exit.
        let mut bad_sig_att = signed_valid;
        bad_sig_att.external_forum_sig[0] ^= 0x55;
        assert!(matches!(
            ForkLocalLineage::authorize_lineage_exit(
                &ledger,
                &target,
                &custodian_pk,
                &community_issuers,
                &forums,
                Some(&receipt_id),
                &bad_sig_att,
                &mut latch,
                100,
                &metrics,
            ),
            Err(HostError::MalformedSignature)
        ));

        // Signed basin receipt with theta_basin == 0 (or < 0) is rejected!
        let mut zero_theta = BasinAttestationInput {
            receipt_id: [0xB1; 32],
            step_seq: 1,
            issuer_pk: receiver_sk.verifying_key().to_bytes(),
            fpic_granted: true,
            delta_status_zero: true,
            envelope_digest: target,
            valid_ts: 90,
            tx_ts: 100,
            expires_at_ts: 500,
            theta_basin_millionths: 0,
            issuer_sig: [0; 64],
        };
        zero_theta.issuer_sig = receiver_sk
            .sign(&canonical_basin_signing_payload(&custodian_pk, &zero_theta))
            .to_bytes();
        ledger
            .record_basin_attestation(&custodian_pk, &zero_theta)
            .expect("record zero theta");
        let mut zero_att = base_att;
        zero_att.basin_receipt_id = [0xB1; 32];
        let signed_zero = sign_attestation(&forum_sk, &target, zero_att);
        assert!(ForkLocalLineage::authorize_lineage_exit(
            &ledger,
            &target,
            &custodian_pk,
            &community_issuers,
            &forums,
            Some(&[0xB1; 32]),
            &signed_zero,
            &mut latch,
            100,
            &metrics,
        )
        .is_err());

        // Non-registry alternate signer in BASIN_RECEIPTS is rejected even if != custodian_pk!
        let rogues_sk = SigningKey::from_bytes(&[0x77; 32]);
        let mut unreg_basin = BasinAttestationInput {
            receipt_id: [0xB2; 32],
            issuer_pk: rogues_sk.verifying_key().to_bytes(),
            theta_basin_millionths: 500_000,
            issuer_sig: [0; 64],
            ..zero_theta
        };
        unreg_basin.issuer_sig = rogues_sk
            .sign(&canonical_basin_signing_payload(&custodian_pk, &unreg_basin))
            .to_bytes();
        ledger
            .record_basin_attestation(&custodian_pk, &unreg_basin)
            .expect("record unreg issuer");
        let mut unreg_att = base_att;
        unreg_att.basin_receipt_id = [0xB2; 32];
        let signed_unreg = sign_attestation(&forum_sk, &target, unreg_att);
        assert!(ForkLocalLineage::authorize_lineage_exit(
            &ledger,
            &target,
            &custodian_pk,
            &community_issuers,
            &forums,
            Some(&[0xB2; 32]),
            &signed_unreg,
            &mut latch,
            100,
            &metrics,
        )
        .is_err());

        // Valid signed BASIN_RECEIPTS + positive theta_basin cleanly authorizes immutable exit:
        let mut valid_basin = BasinAttestationInput {
            receipt_id,
            theta_basin_millionths: 500_000,
            issuer_sig: [0; 64],
            ..zero_theta
        };
        valid_basin.issuer_sig = receiver_sk
            .sign(&canonical_basin_signing_payload(&custodian_pk, &valid_basin))
            .to_bytes();
        ledger
            .record_basin_attestation(&custodian_pk, &valid_basin)
            .expect("record valid basin");
        // Strict tx_ts < now_ts parity with CustodyLedger::is_basin_attested rejects tx_ts == now_ts.
        assert!(ForkLocalLineage::authorize_lineage_exit(
            &ledger,
            &target,
            &custodian_pk,
            &community_issuers,
            &forums,
            Some(&receipt_id),
            &signed_valid,
            &mut latch,
            100,
            &metrics,
        )
        .is_err());
        let clean_out = ForkLocalLineage::authorize_lineage_exit(
            &ledger,
            &target,
            &custodian_pk,
            &community_issuers,
            &forums,
            Some(&receipt_id),
            &signed_valid,
            &mut latch,
            101,
            &metrics,
        )
        .expect("clean exit succeeds");
        assert!(matches!(
            clean_out,
            LineageExitOutcome::AuthorizedCleanExit { .. }
        ));
        // Replaying the same exit target fails durably!
        assert!(ForkLocalLineage::authorize_lineage_exit(
            &ledger,
            &target,
            &custodian_pk,
            &community_issuers,
            &forums,
            Some(&receipt_id),
            &signed_valid,
            &mut latch,
            101,
            &metrics,
        )
        .is_err());

        // Missed clean-exit escrow latches AlgedonicHaltLatch on principal immediately!
        let short_target = [0xBB; 32];
        let mut short_att = base_att;
        short_att.escrow_deposited_millionths = 500_000;
        let signed_short = sign_attestation(&forum_sk, &short_target, short_att);
        assert!(ForkLocalLineage::authorize_lineage_exit(
            &ledger,
            &short_target,
            &custodian_pk,
            &community_issuers,
            &forums,
            Some(&receipt_id),
            &signed_short,
            &mut latch,
            100,
            &metrics,
        )
        .is_err());
        assert!(latch.is_latched());

        // Obstructing principal must charge conservative default bond >= required AND actively latch AlgedonicHaltLatch!
        ledger.create_r0_snapshot(77).expect("r0 snapshot before obstructed exit");
        let mut latch2 = AlgedonicHaltLatch::from_ledger(
            custodian_pk,
            verifier_sk.verifying_key().to_bytes(),
            collegiate_sk.verifying_key().to_bytes(),
            &ledger,
        )
        .expect("latch2");
        let obstructed_target = [0xCC; 32];
        let mut obs_bad_bond = base_att;
        obs_bad_bond.basin_receipt_id = [0; 32];
        obs_bad_bond.pro_rata_liability_settled = false;
        obs_bad_bond.escrow_deposited_millionths = 0;
        obs_bad_bond.principal_obstructing_past_deadline = true;
        obs_bad_bond.conservative_default_bond_charged_millionths = 1_000_000;
        let signed_obs_ok = sign_attestation(&forum_sk, &obstructed_target, obs_bad_bond);
        let obs_out = ForkLocalLineage::authorize_lineage_exit(
            &ledger,
            &obstructed_target,
            &custodian_pk,
            &community_issuers,
            &forums,
            None,
            &signed_obs_ok,
            &mut latch2,
            100,
            &metrics,
        )
        .expect("obstructed exit charges principal and latches halt");
        assert!(matches!(
            obs_out,
            LineageExitOutcome::CertifiedOnConservativeDefault {
                principal_halt_latched: true,
                ..
            }
        ));
        assert!(latch2.is_latched());

        // R0 rollback CANNOT erase either persisted lineage exit uniqueness or principal halt latch!
        let _ = ledger.rollback_r0(77).expect("rollback r0");
        let mut fresh_after_r0 = AlgedonicHaltLatch::from_ledger(
            custodian_pk,
            verifier_sk.verifying_key().to_bytes(),
            collegiate_sk.verifying_key().to_bytes(),
            &ledger,
        )
        .expect("halt latch survives r0 rollback");
        assert!(fresh_after_r0.is_latched());
        assert!(ForkLocalLineage::authorize_lineage_exit(
            &ledger,
            &obstructed_target,
            &custodian_pk,
            &community_issuers,
            &forums,
            None,
            &signed_obs_ok,
            &mut fresh_after_r0,
            101,
            &metrics,
        )
        .is_err());
    }

    #[test]
    fn waiver_perimeter_ledger_and_partition_duty_guard_stop_paced_reissuance_and_flapping() {
        let (_dir, ledger) = temp_ledger();
        let custodian_pk = [0x11; 32];
        let forum_sk = SigningKey::from_bytes(&[0x14; 32]);
        let forum_pk = forum_sk.verifying_key().to_bytes();
        let s3_sk = SigningKey::from_bytes(&[0x15; 32]);
        let s3_pk = s3_sk.verifying_key().to_bytes();
        let metrics = LockFreeMetrics::new();

        let perim = [0x55; 32];

        // WaiverPerimeterLedger rejects max_rolling_waivers > 1, vacuous u64::MAX budgets, and forged policy sigs!
        let bad_policy_sig = forum_sk
            .sign(&WaiverPerimeterLedger::policy_message(
                &custodian_pk, &forum_pk, &perim, 20, 1, 10, 100, 100,
            ))
            .to_bytes();
        assert!(WaiverPerimeterLedger::new(
            custodian_pk, forum_pk, perim, 20, 2, 10, 100, 12, &bad_policy_sig
        )
        .is_err());
        assert!(WaiverPerimeterLedger::new(
            custodian_pk, forum_pk, perim, 20, 1, 10, 100, 100, &bad_policy_sig
        )
        .is_err());
        let policy_msg = WaiverPerimeterLedger::policy_message(
            &custodian_pk, &forum_pk, &perim, 20, 1, 10, 100, 12,
        );
        let policy_sig = forum_sk.sign(&policy_msg).to_bytes();
        assert!(WaiverPerimeterLedger::new(
            custodian_pk, forum_pk, perim, 20, 1, 10, 100, 12, &[0; 64]
        )
        .is_err());

        let tech_sk = SigningKey::from_bytes(&[0x12; 32]);
        let coll_sk = SigningKey::from_bytes(&[0x13; 32]);
        let tech_pk = tech_sk.verifying_key().to_bytes();
        let coll_pk = coll_sk.verifying_key().to_bytes();
        let mut latch =
            AlgedonicHaltLatch::from_ledger(custodian_pk, tech_pk, coll_pk, &ledger)
                .expect("latch");
        let mut waivers = WaiverPerimeterLedger::from_ledger(
            custodian_pk, forum_pk, perim, 20, 1, 10, 100, 12, &policy_sig, &ledger,
        )
        .expect("ledger");

        // Wrong perimeter_id / sharded sub-entity perimeter and wrong-forum leases are refused!
        let shard_perim = [0x56; 32];
        let shard_issue =
            EmergencyLease::issue_message(&[0x08; 32], 1, 6, 1, true, &shard_perim, &custodian_pk);
        let shard_sig = forum_sk.sign(&shard_issue).to_bytes();
        let shard_lease = EmergencyLease::new_attested(
            [0x08; 32], 1, 6, 1, true, shard_perim, custodian_pk, forum_pk, &shard_sig,
        )
        .expect("shard lease");
        assert!(waivers
            .register_lease(shard_perim, &shard_lease, &ledger, &mut latch, 2, &metrics)
            .is_err());

        let sockpuppet_sk = SigningKey::from_bytes(&[0x66; 32]);
        let sock_pk = sockpuppet_sk.verifying_key().to_bytes();
        let sock_issue =
            EmergencyLease::issue_message(&[0x09; 32], 1, 6, 1, true, &perim, &custodian_pk);
        let sock_sig = sockpuppet_sk.sign(&sock_issue).to_bytes();
        let sock_lease = EmergencyLease::new_attested(
            [0x09; 32], 1, 6, 1, true, perim, custodian_pk, sock_pk, &sock_sig,
        )
        .expect("sockpuppet locally valid");
        assert!(waivers
            .register_lease(perim, &sock_lease, &ledger, &mut latch, 2, &metrics)
            .is_err());

        let issue1 =
            EmergencyLease::issue_message(&[0x01; 32], 1, 6, 2, true, &perim, &custodian_pk);
        let sig1 = forum_sk.sign(&issue1).to_bytes();
        let mut l1 = EmergencyLease::new_attested(
            [0x01; 32],
            1,
            6,
            2,
            true,
            perim,
            custodian_pk,
            forum_pk,
            &sig1,
        )
        .expect("l1 attested");

        // Post-expiry renewal of expired lease is rejected cleanly (closes max_rolling_waivers == 1 bypass)!
        let mut l_exp = l1.clone();
        let exp_renew_msg = l_exp.renewal_message(11);
        let exp_renew_sig = forum_sk.sign(&exp_renew_msg).to_bytes();

        waivers
            .register_lease(perim, &l1, &ledger, &mut latch, 2, &metrics)
            .expect("first lease ok");
        assert!(waivers
            .renew_lease(perim, &mut l_exp, 11, &exp_renew_sig, &ledger, &mut latch, 6, &metrics)
            .is_err());
        assert!(!l_exp.is_active(6));

        let renew_msg = l1.renewal_message(11);
        let renew_sig = forum_sk.sign(&renew_msg).to_bytes();
        // Cross-custodian renewal signature binds custodian_pk + perimeter_id + external_forum_pk!
        let other_cust_issue =
            EmergencyLease::issue_message(&[0x01; 32], 1, 6, 2, true, &perim, &[0xAC; 32]);
        let other_cust_sig = forum_sk.sign(&other_cust_issue).to_bytes();
        let other_custodian_lease = EmergencyLease::new_attested(
            [0x01; 32],
            1,
            6,
            2,
            true,
            perim,
            [0xAC; 32],
            forum_pk,
            &other_cust_sig,
        )
        .expect("attested struct");
        assert_ne!(other_custodian_lease.renewal_message(11), renew_msg);
        let cross_cust_renew_sig = forum_sk.sign(&other_custodian_lease.renewal_message(11)).to_bytes();
        assert!(waivers
            .renew_lease(perim, &mut l1, 11, &cross_cust_renew_sig, &ledger, &mut latch, 5, &metrics)
            .is_err());
        // Shrinking or non-extending sunset_epoch AND copied-handle stale renewals_used MUST fail!
        let mut l1_stale = l1.clone();
        let shrink_msg = l1_stale.renewal_message(10);
        let shrink_sig = forum_sk.sign(&shrink_msg).to_bytes();
        let replay_adv_msg = l1_stale.renewal_message(12);
        let replay_adv_sig = forum_sk.sign(&replay_adv_msg).to_bytes();
        waivers
            .renew_lease(perim, &mut l1, 11, &renew_sig, &ledger, &mut latch, 5, &metrics)
            .expect("renew within active budget ok");
        assert!(waivers
            .renew_lease(perim, &mut l1_stale, 10, &shrink_sig, &ledger, &mut latch, 5, &metrics)
            .is_err());
        assert!(waivers
            .renew_lease(perim, &mut l1_stale, 12, &replay_adv_sig, &ledger, &mut latch, 5, &metrics)
            .is_err());

        // Hydrating WaiverPerimeterLedger after simulated restart restores active waivers, seen_lease_ids,
        // and unreleased breach T7 halt latches across both structs!
        let mut rehydrated_waivers = WaiverPerimeterLedger::from_ledger(
            custodian_pk,
            forum_pk,
            perim,
            20,
            1,
            10,
            100,
            12,
            &policy_sig,
            &ledger,
        )
        .expect("rehydrated waivers");
        let issue2 =
            EmergencyLease::issue_message(&[0x02; 32], 6, 9, 0, true, &perim, &custodian_pk);
        let sig2 = forum_sk.sign(&issue2).to_bytes();
        let l2 = EmergencyLease::new_attested(
            [0x02; 32], 6, 9, 0, true, perim, custodian_pk, forum_pk, &sig2,
        )
        .expect("l2 attested");
        assert!(rehydrated_waivers
            .register_lease(perim, &l2, &ledger, &mut latch, 7, &metrics)
            .is_err());
        assert!(latch.is_latched());

        // Simulated restart with fresh RAM objects still restores latched T7 halt and unreleased breach!
        let mut fresh_latch =
            AlgedonicHaltLatch::from_ledger(custodian_pk, tech_pk, coll_pk, &ledger)
                .expect("fresh latch");
        let mut fresh_waivers = WaiverPerimeterLedger::from_ledger(
            custodian_pk, forum_pk, perim, 20, 1, 10, 100, 12, &policy_sig, &ledger,
        )
        .expect("fresh waivers");
        fresh_waivers
            .hydrate_with_latch(&ledger, &mut fresh_latch)
            .expect("hydrate_with_latch");
        assert!(fresh_waivers.has_unreleased_breach());
        assert!(fresh_latch.is_latched());
        assert!(fresh_waivers
            .register_lease(perim, &l2, &ledger, &mut fresh_latch, 8, &metrics)
            .is_err());

        // Dual-signature halt latch release alone does NOT clear WaiverPerimeterLedger breach
        // until external_forum_pk explicitly signs perimeter-scoped breach clearance!
        let audit_digest = [0xEE; 32];
        let rel_msg = fresh_latch.release_message(9, &audit_digest);
        let tech_rel_sig = tech_sk.sign(&rel_msg).to_bytes();
        let coll_rel_sig = coll_sk.sign(&rel_msg).to_bytes();
        fresh_latch
            .release_persisted(9, &audit_digest, &tech_rel_sig, &coll_rel_sig, &ledger)
            .expect("halt latch released independently");
        assert!(!fresh_latch.is_latched());
        assert!(fresh_waivers.has_unreleased_breach());
        let mut post_rel_waivers = WaiverPerimeterLedger::from_ledger(
            custodian_pk, forum_pk, perim, 20, 1, 10, 100, 12, &policy_sig, &ledger,
        )
        .expect("post release rehydration");
        assert!(post_rel_waivers.has_unreleased_breach());
        assert!(post_rel_waivers
            .register_lease(perim, &l2, &ledger, &mut fresh_latch, 9, &metrics)
            .is_err());

        let breach_clear_msg = post_rel_waivers.breach_clearance_message(
            7,
            fresh_latch.release_seq(),
            &audit_digest,
            10,
        );
        let breach_clear_sig = forum_sk.sign(&breach_clear_msg).to_bytes();
        post_rel_waivers
            .clear_breach_persisted(
                &fresh_latch,
                &audit_digest,
                10,
                &breach_clear_sig,
                &ledger,
            )
            .expect("forum-signed breach clearance succeeds");
        assert!(!post_rel_waivers.has_unreleased_breach());
        let post_clear_waivers = WaiverPerimeterLedger::from_ledger(
            custodian_pk, forum_pk, perim, 20, 1, 10, 100, 12, &policy_sig, &ledger,
        )
        .expect("post clear rehydration");
        assert!(!post_clear_waivers.has_unreleased_breach());

        // PartitionDutyCycleGuard enforces attested_groups, consolidated sharding cap, rolling
        // episodes, separate S3* clearance BEFORE restoring witness weight, and hydration!
        let group = [0x77; 32];
        let group_b = [0x78; 32];
        let mut attested_groups = BTreeSet::new();
        attested_groups.insert(group);
        attested_groups.insert(group_b);
        let guard_policy_msg = PartitionDutyCycleGuard::policy_message(
            &custodian_pk,
            &forum_pk,
            &s3_pk,
            10,
            40,
            15,
            3,
            5,
            &attested_groups,
        );
        let guard_policy_sig = forum_sk.sign(&guard_policy_msg).to_bytes();
        let mut guard = PartitionDutyCycleGuard::from_ledger(
            10,
            40,
            15,
            3,
            5,
            custodian_pk,
            forum_pk,
            s3_pk,
            attested_groups.clone(),
            &guard_policy_sig,
            &ledger,
        )
        .expect("guard");

        // Unregistered group_id is rejected cleanly:
        assert!(guard
            .record_uncorroborated_partition([0xFA; 32], 5, &ledger, 10)
            .is_err());

        // Cross-group sharding (group 9 + group_b 7 = 16 > cap 15) trips consolidated guard!
        let shard_custodian_pk = [0xAA; 32];
        let mut shard_guard = PartitionDutyCycleGuard::from_ledger(
            10,
            40,
            15,
            10,
            5,
            shard_custodian_pk,
            forum_pk,
            s3_pk,
            attested_groups.clone(),
            &forum_sk
                .sign(&PartitionDutyCycleGuard::policy_message(
                    &shard_custodian_pk,
                    &forum_pk,
                    &s3_pk,
                    10,
                    40,
                    15,
                    10,
                    5,
                    &attested_groups,
                ))
                .to_bytes(),
            &ledger,
        )
        .expect("shard guard");
        let _ = shard_guard
            .record_uncorroborated_partition(group, 9, &ledger, 10)
            .expect("g1");
        let sg_trip = shard_guard
            .record_uncorroborated_partition(group_b, 7, &ledger, 12)
            .expect("g2 consolidated cap trips");
        // Cross-group backdated epoch (11 < custodian-wide 12) rejected before and after restart!
        assert!(matches!(
            shard_guard.record_uncorroborated_partition(group, 1, &ledger, 11),
            Err(HostError::InvalidConfiguration(_))
        ));
        assert!(sg_trip.stand_down_latched && sg_trip.s3_star_audit_required);
        let sg_g1_after = shard_guard.status(&group, 12);
        assert!(
            sg_g1_after.stand_down_latched
                && sg_g1_after.s3_star_audit_required
                && sg_g1_after.witness_weight_zero,
            "consolidated cap trip must also latch prior contributing group"
        );
        let mut rehydrated_shard = PartitionDutyCycleGuard::from_ledger(
            10,
            40,
            15,
            10,
            5,
            shard_custodian_pk,
            forum_pk,
            s3_pk,
            attested_groups.clone(),
            &forum_sk
                .sign(&PartitionDutyCycleGuard::policy_message(
                    &shard_custodian_pk,
                    &forum_pk,
                    &s3_pk,
                    10,
                    40,
                    15,
                    10,
                    5,
                    &attested_groups,
                ))
                .to_bytes(),
            &ledger,
        )
        .expect("rehydrated shard guard");
        assert_eq!(rehydrated_shard.status(&group, 12), sg_g1_after);
        assert_eq!(rehydrated_shard.status(&group_b, 12), sg_trip);
        assert!(matches!(
            rehydrated_shard.record_uncorroborated_partition(group, 1, &ledger, 11),
            Err(HostError::InvalidConfiguration(_))
        ));

        let s1 = guard
            .record_uncorroborated_partition(group, 9, &ledger, 10)
            .expect("p1");
        assert!(!s1.stand_down_latched && !s1.s3_star_audit_required);
        let s2 = guard
            .record_uncorroborated_partition(group, 9, &ledger, 20)
            .expect("p2");
        assert!(s2.stand_down_latched && s2.s3_star_audit_required && s2.stand_down_seq == 1);

        let digest = [0x88; 32];
        let msg = guard.reconciliation_message(&group, s2.stand_down_seq, &digest, 30);
        let sig = forum_sk.sign(&msg).to_bytes();
        // Cross-custodian replay of `guard` corroborator_sig MUST fail on `rehydrated_shard`!
        assert!(matches!(
            rehydrated_shard.clear_with_corroborated_reconciliation(
                group, &digest, 30, &sig, &ledger
            ),
            Err(HostError::MalformedSignature)
        ));
        assert!(rehydrated_shard.status(&group, 30).stand_down_latched);

        guard
            .clear_with_corroborated_reconciliation(group, &digest, 30, &sig, &ledger)
            .expect("corroborated reconciliation clears stand-down into backoff probation");
        let cleared = guard.status(&group, 30);
        assert!(
            !cleared.stand_down_latched
                && cleared.s3_star_audit_required
                && cleared.cumulative_duty_epochs == 18
                && cleared.witness_weight_zero
                && cleared.probation_until_epoch == 35
        );
        // Even AFTER probation_until_epoch (epoch 35), witness_weight_zero stays TRUE while S3* audit is pending!
        assert!(guard.status(&group, 35).witness_weight_zero);

        // S3* clearance fails before probation expires (epoch 34) and succeeds at epoch 35!
        let early_s3_msg =
            guard.s3_star_clearance_message(&group, s2.stand_down_seq, &digest, 34);
        let early_s3_sig = s3_sk.sign(&early_s3_msg).to_bytes();
        assert!(guard
            .clear_s3_star_audit(group, &digest, 34, &early_s3_sig, &ledger)
            .is_err());

        // Hydrating after restart restores episodes, stand_down_seq, s3_star_audit_required, and probation!
        let mut rehydrated_guard = PartitionDutyCycleGuard::from_ledger(
            10,
            40,
            15,
            3,
            5,
            custodian_pk,
            forum_pk,
            s3_pk,
            attested_groups.clone(),
            &guard_policy_sig,
            &ledger,
        )
        .expect("rehydrated guard");
        let rs = rehydrated_guard.status(&group, 30);
        assert_eq!(rs, cleared);

        let s3_msg =
            rehydrated_guard.s3_star_clearance_message(&group, s2.stand_down_seq, &digest, 35);
        let s3_sig = s3_sk.sign(&s3_msg).to_bytes();
        // Cross-custodian replay of `guard` S3* clearance sig MUST fail on `rehydrated_shard`!
        let shard_rec_msg =
            rehydrated_shard.reconciliation_message(&group, 1, &digest, 30);
        let shard_rec_sig = forum_sk.sign(&shard_rec_msg).to_bytes();
        rehydrated_shard
            .clear_with_corroborated_reconciliation(group, &digest, 30, &shard_rec_sig, &ledger)
            .expect("shard own corroboration succeeds");
        assert!(matches!(
            rehydrated_shard.clear_s3_star_audit(group, &digest, 35, &s3_sig, &ledger),
            Err(HostError::MalformedSignature)
        ));
        assert!(rehydrated_shard.status(&group, 35).s3_star_audit_required);

        rehydrated_guard
            .clear_s3_star_audit(group, &digest, 35, &s3_sig, &ledger)
            .expect("S3* clears cleanly after probation");
        let after_s3 = rehydrated_guard.status(&group, 35);
        assert!(!after_s3.s3_star_audit_required && !after_s3.witness_weight_zero);

        // Any blackout in the same rolling window (even 1 epoch) or saturating u64::MAX sum re-latches cleanly without overflow panic!
        let s3 = rehydrated_guard
            .record_uncorroborated_partition(group, 1, &ledger, 40)
            .expect("p3 inside rolling window re-trips");
        assert!(s3.stand_down_latched && s3.s3_star_audit_required && s3.stand_down_seq == 2);
        // Replay of stand_down_seq=1 reconciliation signature fails on stand_down_seq == 2!
        assert!(matches!(
            rehydrated_guard.clear_with_corroborated_reconciliation(
                group, &digest, 40, &sig, &ledger
            ),
            Err(HostError::MalformedSignature)
        ));

        let sat_custodian_pk = [0xAB; 32];
        let mut sat_groups = BTreeSet::new();
        let sg = [0x99; 32];
        sat_groups.insert(sg);
        let sat_sig = forum_sk
            .sign(&PartitionDutyCycleGuard::policy_message(
                &sat_custodian_pk,
                &forum_pk,
                &s3_pk,
                u64::MAX,
                u64::MAX,
                u64::MAX - 1,
                10,
                5,
                &sat_groups,
            ))
            .to_bytes();
        let mut sat_guard = PartitionDutyCycleGuard::from_ledger(
            u64::MAX,
            u64::MAX,
            u64::MAX - 1,
            10,
            5,
            sat_custodian_pk,
            forum_pk,
            s3_pk,
            sat_groups,
            &sat_sig,
            &ledger,
        )
        .expect("sat guard");
        ledger.create_r0_snapshot(91).expect("r0 snapshot before sat_guard and waiver breach");
        let _ = sat_guard
            .record_uncorroborated_partition(sg, u64::MAX - 4, &ledger, 10)
            .expect("large duration ok");
        let s_sat = sat_guard
            .record_uncorroborated_partition(sg, 10, &ledger, 20)
            .expect("saturates to u64::MAX without panic or wrap");
        assert_eq!(s_sat.cumulative_duty_epochs, u64::MAX);
        assert!(s_sat.stand_down_latched && s_sat.s3_star_audit_required);

        // Fresh custodian incurs a WaiverPerimeterLedger breach after snapshot 91, then invokes rollback_r0(91).
        let r0_cust = [0x91; 32];
        let mut r0_latch =
            AlgedonicHaltLatch::from_ledger(r0_cust, tech_pk, coll_pk, &ledger).expect("r0 latch");
        let r0_policy_msg = WaiverPerimeterLedger::policy_message(
            &r0_cust, &forum_pk, &perim, 20, 1, 10, 100, 12,
        );
        let r0_policy_sig = forum_sk.sign(&r0_policy_msg).to_bytes();
        let mut r0_waivers = WaiverPerimeterLedger::from_ledger(
            r0_cust, forum_pk, perim, 20, 1, 10, 100, 12, &r0_policy_sig, &ledger,
        )
        .expect("r0 waivers");
        let r0_issue =
            EmergencyLease::issue_message(&[0x9A; 32], 1, 12, 0, true, &perim, &r0_cust);
        let r0_lease = EmergencyLease::new_attested(
            [0x9A; 32],
            1,
            12,
            0,
            true,
            perim,
            r0_cust,
            forum_pk,
            &forum_sk.sign(&r0_issue).to_bytes(),
        )
        .expect("r0 lease");
        assert!(r0_waivers
            .register_lease(perim, &r0_lease, &ledger, &mut r0_latch, 2, &metrics)
            .is_err());

        let _ = ledger.rollback_r0(91).expect("rollback r0");
        let restored_sat_guard = PartitionDutyCycleGuard::from_ledger(
            u64::MAX,
            u64::MAX,
            u64::MAX - 1,
            10,
            5,
            sat_custodian_pk,
            forum_pk,
            s3_pk,
            std::iter::once(sg).collect(),
            &sat_sig,
            &ledger,
        )
        .expect("partition guard survives r0 rollback");
        let restored_sat_status = restored_sat_guard.status(&sg, 20);
        assert!(restored_sat_status.stand_down_latched && restored_sat_status.s3_star_audit_required);

        let restored_r0_waivers = WaiverPerimeterLedger::from_ledger(
            r0_cust,
            forum_pk,
            perim,
            20,
            1,
            10,
            100,
            12,
            &r0_policy_sig,
            &ledger,
        )
        .expect("waivers survive r0 rollback");
        assert!(restored_r0_waivers.has_unreleased_breach());

        // Policy-downgrade on restart (even legitimately signed by external_forum_sk) MUST fail
        // against the CONTINGENCY_TAPE policy pin for both WaiverPerimeterLedger and PartitionDutyCycleGuard!
        let looser_waiver_msg = WaiverPerimeterLedger::policy_message(
            &custodian_pk, &forum_pk, &perim, 20, 1, 10, 100, 99,
        );
        let looser_waiver_sig = forum_sk.sign(&looser_waiver_msg).to_bytes();
        assert!(matches!(
            WaiverPerimeterLedger::from_ledger(
                custodian_pk, forum_pk, perim, 20, 1, 10, 100, 99, &looser_waiver_sig, &ledger,
            ),
            Err(HostError::LeaseViolation(_))
        ));
        // R22 F1: Switching consolidated perimeter_id_2 for the same custodian_pk on restart MUST fail closed!
        let sharded_perim = [0xEF; 32];
        let sharded_msg = WaiverPerimeterLedger::policy_message(
            &custodian_pk,
            &forum_pk,
            &sharded_perim,
            20,
            1,
            10,
            100,
            12,
        );
        let sharded_sig = forum_sk.sign(&sharded_msg).to_bytes();
        assert!(matches!(
            WaiverPerimeterLedger::from_ledger(
                custodian_pk,
                forum_pk,
                sharded_perim,
                20,
                1,
                10,
                100,
                12,
                &sharded_sig,
                &ledger,
            ),
            Err(HostError::LeaseViolation(_))
        ));
        let mut unhydrated_waiver = WaiverPerimeterLedger::new(
            custodian_pk, forum_pk, perim, 20, 1, 10, 100, 99, &looser_waiver_sig,
        )
        .expect("locally signed looser waiver policy");
        assert!(matches!(
            unhydrated_waiver.pin_policy_persisted(&ledger),
            Err(HostError::LeaseViolation(_))
        ));

        let looser_part_msg = PartitionDutyCycleGuard::policy_message(
            &sat_custodian_pk,
            &forum_pk,
            &s3_pk,
            500,
            u64::MAX,
            u64::MAX - 1,
            10,
            5,
            &std::iter::once(sg).collect(),
        );
        let looser_part_sig = forum_sk.sign(&looser_part_msg).to_bytes();
        assert!(matches!(
            PartitionDutyCycleGuard::from_ledger(
                500,
                u64::MAX,
                u64::MAX - 1,
                10,
                5,
                sat_custodian_pk,
                forum_pk,
                s3_pk,
                std::iter::once(sg).collect(),
                &looser_part_sig,
                &ledger,
            ),
            Err(HostError::LeaseViolation(_))
        ));
        let mut unhydrated_part = PartitionDutyCycleGuard::new(
            500,
            u64::MAX,
            u64::MAX - 1,
            10,
            5,
            sat_custodian_pk,
            forum_pk,
            s3_pk,
            std::iter::once(sg).collect(),
            &looser_part_sig,
        )
        .expect("locally signed looser partition policy");
        assert!(matches!(
            unhydrated_part.record_uncorroborated_partition(sg, 1, &ledger, 25),
            Err(HostError::LeaseViolation(_))
        ));

        // Local host mac_key forgery of waiver breach clearance or partition clearance fails Ed25519
        // verification during from_ledger hydration!
        let mut forged_waiver_clr = post_clear_waivers.breach_clearance_message(7, 1, &audit_digest, 11);
        forged_waiver_clr.extend_from_slice(&[0xBB; 64]);
        // Append after a simulated fresh breach on another custodian:
        let f_cust = [0x9C; 32];
        let mut f_latch =
            AlgedonicHaltLatch::from_ledger(f_cust, tech_pk, coll_pk, &ledger).expect("f latch");
        let f_pmsg = WaiverPerimeterLedger::policy_message(&f_cust, &forum_pk, &perim, 20, 1, 10, 100, 12);
        let f_psig = forum_sk.sign(&f_pmsg).to_bytes();
        let mut f_waivers = WaiverPerimeterLedger::from_ledger(
            f_cust, forum_pk, perim, 20, 1, 10, 100, 12, &f_psig, &ledger,
        )
        .expect("f waivers");
        let f_iss = EmergencyLease::issue_message(&[0x9B; 32], 1, 12, 0, true, &perim, &f_cust);
        let f_lease = EmergencyLease::new_attested(
            [0x9B; 32],
            1,
            12,
            0,
            true,
            perim,
            f_cust,
            forum_pk,
            &forum_sk.sign(&f_iss).to_bytes(),
        )
        .expect("f lease");
        assert!(f_waivers
            .register_lease(perim, &f_lease, &ledger, &mut f_latch, 2, &metrics)
            .is_err());
        let mut f_clr_payload = f_waivers.breach_clearance_message(2, 1, &audit_digest, 10);
        f_clr_payload.extend_from_slice(&[0x5A; 64]);
        ledger
            .append_contingency(10, 10, &f_clr_payload)
            .expect("mac-authenticated forged breach clear");
        assert!(matches!(
            WaiverPerimeterLedger::from_ledger(
                f_cust, forum_pk, perim, 20, 1, 10, 100, 12, &f_psig, &ledger,
            ),
            Err(HostError::MalformedSignature)
        ));

        let mut fp_payload = Vec::with_capacity(DOMAIN_PARTITION_CLEAR.len() + 184);
        fp_payload.extend_from_slice(DOMAIN_PARTITION_CLEAR);
        fp_payload.extend_from_slice(&rehydrated_guard.custodian_pk);
        fp_payload.extend_from_slice(&group);
        fp_payload.extend_from_slice(&s3.stand_down_seq.to_le_bytes());
        fp_payload.extend_from_slice(&50_u64.to_le_bytes());
        fp_payload.extend_from_slice(&41_u64.to_le_bytes());
        fp_payload.extend_from_slice(&digest);
        fp_payload.extend_from_slice(&[0x6B; 64]);
        ledger
            .append_contingency(41, 41, &fp_payload)
            .expect("mac-authenticated forged partition clear");
        assert!(matches!(
            PartitionDutyCycleGuard::from_ledger(
                10,
                40,
                15,
                3,
                5,
                custodian_pk,
                forum_pk,
                s3_pk,
                attested_groups,
                &guard_policy_sig,
                &ledger,
            ),
            Err(HostError::MalformedSignature)
        ));
    }

    #[test]
    fn allostatic_care_persists_across_restart_and_reopen_requires_external_escrow_attestation() {
        let mut dir = std::env::temp_dir();
        dir.push(format!("stoch_host_care_reopen_{}", std::process::id()));
        let _ = std::fs::remove_dir_all(&dir);
        let ledger = CustodyLedger::open_with_key(&dir, [0x7B; 32]).expect("open ledger");

        let cust_sk = SigningKey::from_bytes(&[0x31; 32]);
        let ver_sk = SigningKey::from_bytes(&[0x32; 32]);
        let coll_sk = SigningKey::from_bytes(&[0x33; 32]);
        let cust_pk = cust_sk.verifying_key().to_bytes();
        let ver_pk = ver_sk.verifying_key().to_bytes();
        let coll_pk = coll_sk.verifying_key().to_bytes();
        let verifiers: BTreeSet<[u8; 32]> = std::iter::once(ver_pk).collect();

        // Self-shared key is rejected fail-closed:
        assert!(matches!(
            AllostaticCareLedger::from_ledger(cust_pk, cust_pk, coll_pk, 100, 30, 50, &ledger),
            Err(HostError::LeaseViolation(_))
        ));

        {
            let mut care =
                AllostaticCareLedger::from_ledger(cust_pk, ver_pk, coll_pk, 100, 30, 50, &ledger)
                    .expect("care");
            assert!(care
                .record_shift_wear_persisted(&cust_pk, 75, 10, &ledger)
                .expect("breach"));
            let bad_rec =
                care.record_rest_recovery_persisted(&cust_pk, &ver_pk, 40, 11, &[0; 64], &ledger);
            assert!(matches!(bad_rec, Err(HostError::MalformedSignature)));
            assert!(care.vital_floor_breached());
            // Partial rest leaves s_vital_care = 45 in Schmitt band [30, 50): still breached!
            let r_msg = AllostaticCareLedger::rest_recovery_message(&cust_pk, &ver_pk, 1, 20, 12);
            let r_sig = ver_sk.sign(&r_msg).to_bytes();
            assert!(care
                .record_rest_recovery_persisted(&cust_pk, &ver_pk, 20, 12, &r_sig, &ledger)
                .expect("schmitt latched"));
            // R22 F2: Replaying same-second verifier_sig MUST fail closed without draining w_allostatic!
            assert!(matches!(
                care.record_rest_recovery_persisted(&cust_pk, &ver_pk, 20, 12, &r_sig, &ledger),
                Err(HostError::MalformedSignature)
            ));
            assert_eq!(care.w_allostatic(), 55);
        }

        // Across restart, wear + recovery replay identically and Schmitt latch stays active:
        let mut care2 =
            AllostaticCareLedger::from_ledger(cust_pk, ver_pk, coll_pk, 100, 30, 50, &ledger)
                .expect("care2");
        assert_eq!(care2.w_allostatic(), 55);
        assert!(care2.vital_floor_breached());
        let r2_msg = AllostaticCareLedger::rest_recovery_message(&cust_pk, &ver_pk, 2, 10, 13);
        let r2_sig = ver_sk.sign(&r2_msg).to_bytes();
        assert!(!care2
            .record_rest_recovery_persisted(&cust_pk, &ver_pk, 10, 13, &r2_sig, &ledger)
            .expect("clears at wake threshold"));

        // Counter-inductive reopen requires non-zero superset frame digest and attested verifier sig:
        let ctrl = ledger.append_control(5, 5, b"control-step-1").expect("ctrl");
        let rationale = b"superset frame expands state horizon safely";
        let zero_att = ReopenEscrowAttestation {
            escrow_verifier_pk: ver_pk,
            escrow_deposit: 2,
            superset_frame_digest: [0; 32],
            prior_control_seq: ctrl.seq,
            expected_reopen_seq: 1,
            valid_ts: 10,
            tx_ts: 10,
            escrow_verifier_sig: [0; 64],
        };
        assert!(matches!(
            verify_and_append_counter_inductive_reopen(
                &ledger, &cust_pk, &verifiers, &zero_att, rationale,
            ),
            Err(HostError::LeaseViolation(_))
        ));

        let sup = [0x99; 32];
        let re_msg = ReopenEscrowAttestation::signing_payload(
            &cust_pk, &ver_pk, ctrl.seq, 1, 10, 10, 4, &sup, rationale,
        );
        let valid_att = ReopenEscrowAttestation {
            escrow_verifier_pk: ver_pk,
            escrow_deposit: 4,
            superset_frame_digest: sup,
            prior_control_seq: ctrl.seq,
            expected_reopen_seq: 1,
            valid_ts: 10,
            tx_ts: 10,
            escrow_verifier_sig: ver_sk.sign(&re_msg).to_bytes(),
        };
        let reopened = verify_and_append_counter_inductive_reopen(
            &ledger, &cust_pk, &verifiers, &valid_att, rationale,
        )
        .expect("attested reopen succeeds");
        assert_eq!(reopened.seq, 1);
        assert_eq!(reopened.escrow_deposit, 4);

        // R22 F6: Replaying identical ReopenEscrowAttestation in the same second MUST fail closed!
        assert!(matches!(
            verify_and_append_counter_inductive_reopen(
                &ledger, &cust_pk, &verifiers, &valid_att, rationale,
            ),
            Err(HostError::LeaseViolation(_))
        ));

        // R20 F3(c): AllostaticCareLedger preserves recovery records across tech_0 -> tech_1 certifier rotation!
        let mut dir_rot = std::env::temp_dir();
        dir_rot.push(format!("stoch_host_care_rot_{}", std::process::id()));
        let _ = std::fs::remove_dir_all(&dir_rot);
        let ledger_rot = CustodyLedger::open_with_key(&dir_rot, [0x7C; 32]).expect("open rot");
        let tech0_sk = SigningKey::from_bytes(&[0x41; 32]);
        let coll0_sk = SigningKey::from_bytes(&[0x42; 32]);
        let tech1_sk = SigningKey::from_bytes(&[0x43; 32]);
        let coll1_sk = SigningKey::from_bytes(&[0x44; 32]);
        let rogue_sk = SigningKey::from_bytes(&[0x45; 32]);
        let tech0_pk = tech0_sk.verifying_key().to_bytes();
        let coll0_pk = coll0_sk.verifying_key().to_bytes();
        let tech1_pk = tech1_sk.verifying_key().to_bytes();
        let coll1_pk = coll1_sk.verifying_key().to_bytes();
        let rogue_pk = rogue_sk.verifying_key().to_bytes();
        let mut latch_rot =
            AlgedonicHaltLatch::from_ledger(cust_pk, tech0_pk, coll0_pk, &ledger_rot)
                .expect("latch rot");
        let mut care_rot = AllostaticCareLedger::from_ledger(
            cust_pk, tech0_pk, coll0_pk, 100, 30, 50, &ledger_rot,
        )
        .expect("care rot");
        assert!(care_rot
            .record_shift_wear_persisted(&cust_pk, 75, 10, &ledger_rot)
            .expect("wear"));
        let r0_msg = AllostaticCareLedger::rest_recovery_message(&cust_pk, &tech0_pk, 1, 35, 11);
        assert!(!care_rot
            .record_rest_recovery_persisted(
                &cust_pk,
                &tech0_pk,
                35,
                11,
                &tech0_sk.sign(&r0_msg).to_bytes(),
                &ledger_rot,
            )
            .expect("recovered by tech0"));
        let rot_msg = latch_rot.rotation_message(&tech1_pk, &coll1_pk, &[0xBB; 32], 12);
        latch_rot
            .rotate_certifiers_persisted(
                tech1_pk,
                coll1_pk,
                [0xBB; 32],
                12,
                &tech0_sk.sign(&rot_msg).to_bytes(),
                &coll0_sk.sign(&rot_msg).to_bytes(),
                &ledger_rot,
            )
            .expect("rotate certifiers");
        let care_after_rot = AllostaticCareLedger::from_ledger(
            cust_pk, tech0_pk, coll0_pk, 100, 30, 50, &ledger_rot,
        )
        .expect("hydrate across rotation");
        assert_eq!(care_after_rot.verifier_pk(), tech1_pk);
        assert_eq!(care_after_rot.w_allostatic(), 40);
        assert!(!care_after_rot.vital_floor_breached());

        // R21 F4(a): Injecting an unanchored/self-signed rotation edge (rogue -> tech1) MUST fail closed!
        let rogue_coll_sk = SigningKey::from_bytes(&[0x46; 32]);
        let rogue_coll_pk = rogue_coll_sk.verifying_key().to_bytes();
        let mut dir_f4a = std::env::temp_dir();
        dir_f4a.push(format!("stoch_host_care_f4a_{}", std::process::id()));
        let _ = std::fs::remove_dir_all(&dir_f4a);
        let ledger_f4a = CustodyLedger::open_with_key(&dir_f4a, [0x7D; 32]).expect("open f4a");
        let mut forged_rot = crate::emergency::DOMAIN_HALT_CERTIFIER_ROTATE.to_vec();
        forged_rot.extend_from_slice(&cust_pk);
        forged_rot.extend_from_slice(&rogue_pk);
        forged_rot.extend_from_slice(&rogue_coll_pk);
        forged_rot.extend_from_slice(&0_u64.to_le_bytes());
        forged_rot.extend_from_slice(&tech1_pk);
        forged_rot.extend_from_slice(&coll1_pk);
        forged_rot.extend_from_slice(&[0xBB; 32]);
        forged_rot.extend_from_slice(&12_u64.to_le_bytes());
        let rt_sig = rogue_sk.sign(&forged_rot).to_bytes();
        let rc_sig = rogue_coll_sk.sign(&forged_rot).to_bytes();
        forged_rot.extend_from_slice(&rt_sig);
        forged_rot.extend_from_slice(&rc_sig);
        ledger_f4a
            .append_contingency(12, 12, &forged_rot)
            .expect("mac append forged rot");
        assert!(matches!(
            AllostaticCareLedger::from_ledger(cust_pk, tech0_pk, coll0_pk, 100, 30, 50, &ledger_f4a),
            Err(HostError::LeaseViolation(_))
        ));

        // R21 F4(b): Appending an unanchored rogue recovery record directly via mac_key MUST fail closed!
        let rogue_msg = AllostaticCareLedger::rest_recovery_message(&cust_pk, &rogue_pk, 2, 40, 13);
        let mut rogue_rec = rogue_msg.clone();
        rogue_rec.extend_from_slice(&rogue_sk.sign(&rogue_msg).to_bytes());
        ledger_rot
            .append_contingency(13, 13, &rogue_rec)
            .expect("append unlinked rogue");
        assert!(matches!(
            AllostaticCareLedger::from_ledger(cust_pk, tech0_pk, coll0_pk, 100, 30, 50, &ledger_rot),
            Err(HostError::LeaseViolation(_))
        ));

        // R23 F1/F3/F5/F6 unit verifications:
        // F1: T1 counter-inductive reopening stays quarantined across restarts and certifier rotations
        // until dual-signed external closure over the active certifier era!
        assert_eq!(
            active_counter_inductive_reopen_seq(&cust_pk, &tech0_pk, &coll0_pk, &ledger_rot)
                .expect("clean reopen state"),
            None
        );
        let prior_ctrl_rot = ledger_rot.append_control(10, 10, b"ctrl-rot").expect("ctrl rot");
        let re_msg_rot = ReopenEscrowAttestation::signing_payload(
            &cust_pk,
            &tech1_pk,
            prior_ctrl_rot.seq,
            1,
            12,
            13,
            2,
            &[0xCC; 32],
            b"reopen-r23-f1",
        );
        let re_att_rot = ReopenEscrowAttestation {
            escrow_verifier_pk: tech1_pk,
            escrow_deposit: 2,
            superset_frame_digest: [0xCC; 32],
            prior_control_seq: prior_ctrl_rot.seq,
            expected_reopen_seq: 1,
            valid_ts: 12,
            tx_ts: 13,
            escrow_verifier_sig: tech1_sk.sign(&re_msg_rot).to_bytes(),
        };
        let r_verifiers: BTreeSet<[u8; 32]> = [tech1_pk].into_iter().collect();
        let reopened_rot = verify_and_append_counter_inductive_reopen(
            &ledger_rot,
            &cust_pk,
            &r_verifiers,
            &re_att_rot,
            b"reopen-r23-f1",
        )
        .expect("reopen under active tech1");
        assert_eq!(reopened_rot.seq, 1);
        assert_eq!(
            active_counter_inductive_reopen_seq(&cust_pk, &tech0_pk, &coll0_pk, &ledger_rot)
                .expect("quarantine active"),
            Some(1)
        );
        let bad_close_msg = counter_inductive_reopen_close_message(
            &cust_pk,
            &tech0_pk,
            &coll0_pk,
            0,
            1,
            &[0xDD; 32],
            14,
        );
        assert!(verify_and_close_counter_inductive_reopen(
            &ledger_rot,
            &latch_rot,
            1,
            &[0xDD; 32],
            14,
            &tech0_sk.sign(&bad_close_msg).to_bytes(),
            &coll0_sk.sign(&bad_close_msg).to_bytes(),
        )
        .is_err());
        let good_close_msg = counter_inductive_reopen_close_message(
            &cust_pk,
            &tech1_pk,
            &coll1_pk,
            latch_rot.certifier_epoch(),
            1,
            &[0xDD; 32],
            14,
        );
        assert_eq!(
            verify_and_close_counter_inductive_reopen(
                &ledger_rot,
                &latch_rot,
                1,
                &[0xDD; 32],
                14,
                &tech1_sk.sign(&good_close_msg).to_bytes(),
                &coll1_sk.sign(&good_close_msg).to_bytes(),
            )
            .expect("close active reopen"),
            1
        );
        assert_eq!(
            active_counter_inductive_reopen_seq(&cust_pk, &tech0_pk, &coll0_pk, &ledger_rot)
                .expect("quarantine cleared after dual closure"),
            None
        );

        // F5: In-session live certifier rotation on shared ledger immediately updates
        // AllostaticCareLedger so retired tech0 is rejected and rotated tech1 is accepted!
        let mut dir_live_care = std::env::temp_dir();
        dir_live_care.push(format!("stoch_host_care_live_{}", std::process::id()));
        let _ = std::fs::remove_dir_all(&dir_live_care);
        let ledger_live =
            CustodyLedger::open_with_key(&dir_live_care, [0x7E; 32]).expect("open live care");
        let mut latch_live =
            AlgedonicHaltLatch::from_ledger(cust_pk, tech0_pk, coll0_pk, &ledger_live)
                .expect("latch live");
        let mut care_live = AllostaticCareLedger::from_ledger(
            cust_pk,
            tech0_pk,
            coll0_pk,
            100,
            30,
            50,
            &ledger_live,
        )
        .expect("care live");
        assert!(care_live
            .record_shift_wear_persisted(&cust_pk, 75, 10, &ledger_live)
            .expect("wear live"));
        let rot_live_msg = latch_live.rotation_message(&tech1_pk, &coll1_pk, &[0xAB; 32], 11);
        latch_live
            .rotate_certifiers_persisted(
                tech1_pk,
                coll1_pk,
                [0xAB; 32],
                11,
                &tech0_sk.sign(&rot_live_msg).to_bytes(),
                &coll0_sk.sign(&rot_live_msg).to_bytes(),
                &ledger_live,
            )
            .expect("rotate live");
        let stale_rec_msg =
            AllostaticCareLedger::rest_recovery_message(&cust_pk, &tech0_pk, 1, 35, 12);
        assert!(care_live
            .record_rest_recovery_persisted(
                &cust_pk,
                &tech0_pk,
                35,
                12,
                &tech0_sk.sign(&stale_rec_msg).to_bytes(),
                &ledger_live,
            )
            .is_err());
        let fresh_rec_msg =
            AllostaticCareLedger::rest_recovery_message(&cust_pk, &tech1_pk, 1, 35, 12);
        assert!(!care_live
            .record_rest_recovery_persisted(
                &cust_pk,
                &tech1_pk,
                35,
                12,
                &tech1_sk.sign(&fresh_rec_msg).to_bytes(),
                &ledger_live,
            )
            .expect("rotated tech1 accepted immediately without restart"));
        assert_eq!(care_live.verifier_pk(), tech1_pk);

        // F3: Blackout spanning probation ([101, 110) reported at t=110 with probation_until=110)
        // MUST trigger stand-down!
        let mut dir_prob = std::env::temp_dir();
        dir_prob.push(format!("stoch_host_prob_span_{}", std::process::id()));
        let _ = std::fs::remove_dir_all(&dir_prob);
        let ledger_prob = CustodyLedger::open_with_key(&dir_prob, [0x7F; 32]).expect("open prob");
        let mut prob_groups = BTreeSet::new();
        let grp_p = [0x91; 32];
        prob_groups.insert(grp_p);
        let pol_p_msg = PartitionDutyCycleGuard::policy_message(
            &cust_pk,
            &tech0_pk,
            &coll0_pk,
            10,
            100,
            30,
            3,
            10,
            &prob_groups,
        );
        let mut p_guard = PartitionDutyCycleGuard::from_ledger(
            10,
            100,
            30,
            3,
            10,
            cust_pk,
            tech0_pk,
            coll0_pk,
            prob_groups,
            &tech0_sk.sign(&pol_p_msg).to_bytes(),
            &ledger_prob,
        )
        .expect("prob guard");
        let st1 = p_guard
            .record_uncorroborated_partition(grp_p, 11, &ledger_prob, 100)
            .expect("trip 1");
        assert!(st1.stand_down_latched);
        let clr_msg = p_guard.reconciliation_message(&grp_p, 1, &[0x33; 32], 100);
        p_guard
            .clear_with_corroborated_reconciliation(
                grp_p,
                &[0x33; 32],
                100,
                &tech0_sk.sign(&clr_msg).to_bytes(),
                &ledger_prob,
            )
            .expect("clear 1");
        assert!(!p_guard.any_stand_down_latched());
        let st_span = p_guard
            .record_uncorroborated_partition(grp_p, 9, &ledger_prob, 110)
            .expect("span probation [101, 110)");
        assert!(
            st_span.stand_down_latched,
            "blackout starting inside probation and reported at probation_until_epoch MUST trip"
        );

        // F6: ContestationRecord::verify_non_self rejects cross-custodian replays & v1 payloads!
        let other_cust = [0x99; 32];
        let v2_msg = ContestationRecord::signing_payload_for_custodian(
            &cust_pk,
            &tech0_pk,
            7,
            &[0x44; 32],
            true,
            b"bound-cust",
        );
        let cst_bound = ContestationRecord {
            issuer_pk: tech0_pk,
            epoch: 7,
            target_seal_hash: [0x44; 32],
            delta_status_zero: true,
            statement: b"bound-cust".to_vec(),
            signature: tech0_sk.sign(&v2_msg).to_bytes(),
        };
        cst_bound.verify_non_self(&cust_pk).expect("bound passes");
        assert!(cst_bound.verify_non_self(&other_cust).is_err());
        let v1_msg = ContestationRecord::signing_payload(7, &[0x44; 32], true, b"bound-cust");
        let cst_v1 = ContestationRecord {
            signature: tech0_sk.sign(&v1_msg).to_bytes(),
            ..cst_bound
        };
        assert!(cst_v1.verify_non_self(&cust_pk).is_err());

        let _ = std::fs::remove_dir_all(&dir);
        let _ = std::fs::remove_dir_all(&dir_rot);
        let _ = std::fs::remove_dir_all(&dir_f4a);
        let _ = std::fs::remove_dir_all(&dir_live_care);
        let _ = std::fs::remove_dir_all(&dir_prob);
    }

    #[test]
    fn partition_guard_hydration_rejects_tampered_probation_until_epoch() {
        struct PathGuard(std::path::PathBuf);
        impl Drop for PathGuard {
            fn drop(&mut self) {
                let _ = std::fs::remove_dir_all(&self.0);
                let _ = std::fs::remove_file(&self.0);
            }
        }
        let g = PathGuard(std::env::temp_dir().join(format!(
            "stoch_host_part_prob_tamper_{}",
            std::process::id()
        )));
        let _ = std::fs::remove_dir_all(&g.0);
        let mac_key = [0x9A_u8; 32];
        let ledger = CustodyLedger::open_with_key(&g.0, mac_key).expect("open");
        let cust_pk = SigningKey::from_bytes(&[0x11; 32]).verifying_key().to_bytes();
        let corr_sk = SigningKey::from_bytes(&[0x22; 32]);
        let corr_pk = corr_sk.verifying_key().to_bytes();
        let s3_sk = SigningKey::from_bytes(&[0x33; 32]);
        let s3_pk = s3_sk.verifying_key().to_bytes();
        let grp = [0x44_u8; 32];
        let groups: BTreeSet<[u8; 32]> = std::iter::once(grp).collect();
        let pol_msg = PartitionDutyCycleGuard::policy_message(
            &cust_pk, &corr_pk, &s3_pk, 10, 100, 30, 3, 10, &groups,
        );
        let pol_sig = corr_sk.sign(&pol_msg).to_bytes();
        let mut guard = PartitionDutyCycleGuard::from_ledger(
            10,
            100,
            30,
            3,
            10,
            cust_pk,
            corr_pk,
            s3_pk,
            groups.clone(),
            &pol_sig,
            &ledger,
        )
        .expect("guard");
        let st = guard
            .record_uncorroborated_partition(grp, 11, &ledger, 100)
            .expect("trip");
        assert!(st.stand_down_latched);

        // Append a genuine corroborator_sig clearance whose unsigned probation_until_epoch is zeroed!
        let digest = [0x77_u8; 32];
        let clr_msg = guard.reconciliation_message(&grp, 1, &digest, 100);
        let clr_sig = corr_sk.sign(&clr_msg).to_bytes();
        let mut forged_payload = Vec::with_capacity(DOMAIN_PARTITION_CLEAR.len() + 184);
        forged_payload.extend_from_slice(DOMAIN_PARTITION_CLEAR);
        forged_payload.extend_from_slice(&cust_pk);
        forged_payload.extend_from_slice(&grp);
        forged_payload.extend_from_slice(&1_u64.to_le_bytes());
        forged_payload.extend_from_slice(&0_u64.to_le_bytes()); // tampered probation_until_epoch!
        forged_payload.extend_from_slice(&100_u64.to_le_bytes());
        forged_payload.extend_from_slice(&digest);
        forged_payload.extend_from_slice(&clr_sig);
        ledger
            .append_contingency(100, 100, &forged_payload)
            .expect("append tampered clear");

        assert!(matches!(
            PartitionDutyCycleGuard::from_ledger(
                10,
                100,
                30,
                3,
                10,
                cust_pk,
                corr_pk,
                s3_pk,
                groups,
                &pol_sig,
                &ledger,
            ),
            Err(HostError::LeaseViolation(_))
        ));
    }
}
