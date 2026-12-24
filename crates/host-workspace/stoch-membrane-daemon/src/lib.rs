//! Local Unix Domain Socket (UDS) JSON-RPC 2.0 sidecar daemon (`membrane.*`)
//! bridging OpenClaw Gateway hooks with `stoch-host`, `stoch-custody`, `stoch-crdt`,
//! and `stoch-core` without adding external runtime or serialization dependencies.

#![deny(unsafe_code)]
#![deny(missing_docs)]
#![deny(clippy::float_arithmetic)]
#![forbid(clippy::cast_possible_truncation)]

use std::collections::{BTreeMap, BTreeSet};
use std::fs;
use std::io::{Read, Write};
use std::os::unix::fs::{FileTypeExt, PermissionsExt};
#[cfg(test)]
use std::os::unix::fs::MetadataExt;
use std::os::unix::net::{UnixListener, UnixStream};
use std::path::Path;
use std::sync::atomic::{AtomicUsize, Ordering};
use std::sync::Mutex;
use std::time::{Duration, Instant, SystemTime, UNIX_EPOCH};

use ed25519_dalek::{Signature, VerifyingKey};
use stoch_core::{
    accept_sentence, Assessment, AxialReadings, AxisReading, Bounds, Budget, Capacity, Constraint,
    ContingencyTape, ControlTape, Declared, DiagnosisFold, Guards, HaltCause, Instrument,
    MissingSlot, Params, Proposition, Regime, Score, Sentence, SevenReadings, Site, StepReading,
    Thresholds, Verdict, SCALE,
};
use stoch_crdt::{
    BundlePriority, CrdtError, EpochTransitionCert, ExilePhase, LeontiefEpochState, RehabLattice,
    SignedWitness, SpentCapabilities,
};
use stoch_custody::{
    BasinAttestationInput, ContestationLogInput, ControlStepCommit, CustodyLedger,
};
use stoch_host::config::OcapPolicyConfig;
use stoch_host::disclosure::{
    is_novelty_record_for, AlgedonicDispatcher, BindingAxisTag, CoddStatusTag, Level1Cue,
    NoveltyAdmission, NoveltyIntakeGate, RegimeTag,
};
use stoch_host::emergency::{AlgedonicHaltLatch, DOMAIN_HALT_CERTIFIER_ROTATE};
use stoch_host::epoch_gate::advance_epoch_verified;
use stoch_host::governance::{
    active_counter_inductive_reopen_seq, is_allostatic_record_for, is_partition_record_for,
    is_waiver_record_for, verify_and_append_counter_inductive_reopen,
    verify_and_close_counter_inductive_reopen, AllostaticCareLedger, ContestationRecord,
    EmergencyLease, ForkLocalLineage, LineageExitAttestation, LineageExitOutcome,
    PartitionDutyCycleGuard, ReopenEscrowAttestation, WaiverPerimeterLedger,
};
use stoch_host::metrics::LockFreeMetrics;
use stoch_host::ocap::{SandboxIntent, TransportDelegationCert};
use stoch_host::paraconsistent::{accept_tx_with_claim, step_with_claim, ParaconsistentVerdict};
use stoch_host::vault::{
    is_vault_record_for, ExternalCustodyPolicy, ExternalTimestampAnchor, MultiCustodyCheckpoint,
    TemporalVaultAnchor, WorkerCountersignedReceipt,
};
use stoch_host::verified_state::{
    ReversibilityAttestation, StateInputs, VerifiedControlEnvelope, VerifiedStateBuilder,
};
use stoch_host::witness_gate::{
    merge_rehab_checked, reconcile_verified_witnesses_guarded, verify_rehab_update_signature,
    AuthenticatedWitnessEnvelope,
};
use stoch_host::{HostError, RetrospectiveAudit};
use stoch_math::paraconsistent::{FdeState, Filter1Claim, LocalConsistency};
use stoch_math::CoddValue;

const DOMAIN_DAEMON_EPOCH_V1: &[u8] = b"stoch-daemon/epoch-state/v1";
const DOMAIN_DAEMON_EPOCH_V2: &[u8] = b"stoch-daemon/epoch-state/v2";
const DOMAIN_DAEMON_REHAB_V1: &[u8] = b"stoch-daemon/rehab-state/v1";
const DOMAIN_DAEMON_DTN_ENQUEUE_V1: &[u8] = b"stoch-daemon/dtn-enqueue/v1";
const DOMAIN_DAEMON_DTN_SENTINEL_OVERFLOW_V1: &[u8] = b"stoch-daemon/dtn-sentinel-overflow/v1";
const DOMAIN_DAEMON_DTN_POP_V1: &[u8] = b"stoch-daemon/dtn-pop/v1";
const DOMAIN_DAEMON_DTN_POP_V2: &[u8] = b"stoch-daemon/dtn-pop/v2";
const DOMAIN_DAEMON_EQUIVOCATION_V1: &[u8] = b"stoch-daemon/equivocation-cert/v1";
const MAX_DAEMON_DTN_PAYLOAD_BYTES: usize = 4096;

/// All unified JSON-RPC `membrane.*` methods supported by the sidecar.
pub const MEMBRANE_METHODS: [&str; 28] = [
    "membrane.seal_and_step",
    "membrane.accept_sentence",
    "membrane.epoch_advance",
    "membrane.upsert_rehab",
    "membrane.reconcile_witness",
    "membrane.dtn_enqueue",
    "membrane.dtn_pop",
    "membrane.novelty_submit",
    "membrane.novelty_pop",
    "membrane.novelty_clear",
    "membrane.novelty_rotate_keys",
    "membrane.halt_release",
    "membrane.halt_rotate_certifiers",
    "membrane.allostatic_care_step",
    "membrane.waiver_register",
    "membrane.waiver_renew",
    "membrane.waiver_clear_breach",
    "membrane.partition_record",
    "membrane.partition_clear",
    "membrane.lineage_exit",
    "membrane.counter_inductive_reopen",
    "membrane.counter_inductive_close",
    "membrane.record_basin_receipt",
    "membrane.submit_contestation",
    "membrane.pack_level1_cue",
    "membrane.diagnose_off_path",
    "membrane.vault_anchor_checkpoint",
    "membrane.vault_verify_receipt",
];

/// Stateful sidecar service orchestrating custody, OCap, CRDT gossip, and core gating.
pub struct MembraneDaemonState {
    /// Durable bitemporal `redb` ledger (`CONTROL_TAPE`, `SPENT_UCANS`, `BASIN_RECEIPTS`, ...).
    pub ledger: CustodyLedger,
    /// Replicated CRDT set of spent single-use 32-byte capabilities.
    pub spent_caps: SpentCapabilities,
    /// OCap policy bounds (e.g. `max_transport_deleg_ttl_secs`).
    pub policy: OcapPolicyConfig,
    /// Two-track algedonic dispatcher (`10 bits/s` + `FixedECusum` + `PhysicalSentinel` reserve).
    pub dispatcher: AlgedonicDispatcher<Vec<u8>>,
    /// Monotonic counter of oversight-signed `membrane.dtn_pop` consumptions (`CONTINGENCY_TAPE`).
    dtn_pop_seq: u64,
    /// Authenticated per-peer rehabilitation registry.
    pub rehab_registry: BTreeMap<[u8; 32], RehabLattice>,
    /// Current certified CRDT epoch summary.
    pub epoch_state: LeontiefEpochState,
    /// Lock-free operational metrics.
    pub metrics: LockFreeMetrics,
    /// Active group / quorum verifying key for epoch certificates.
    pub group_vk: [u8; 32],
    /// Local custodian verifying key (`issuer_pk != custodian_pk` enforced on external receipts).
    pub custodian_pk: [u8; 32],
    /// Durable dual-keyed `T7` algedonic halt latch hydrated from `CONTINGENCY_TAPE`.
    pub halt_latch: AlgedonicHaltLatch,
    /// Fail-closed allowlist of permitted transport-delegation sovereign root keys.
    attested_sovereigns: BTreeSet<[u8; 32]>,
    /// Fail-closed allowlist of external community `BASIN_RECEIPTS` issuer keys (`issuer_pk != custodian_pk`).
    attested_community_issuers: BTreeSet<[u8; 32]>,
    /// Fail-closed allowlist of attested discretionary `AlgedonicDispatcher` issuer keys.
    attested_issuers: BTreeSet<[u8; 32]>,
    /// Fail-closed allowlist of external physical sentinel keys authorized for `PhysicalSentinel`.
    attested_watchdogs: BTreeSet<[u8; 32]>,
    /// Optional custody-hydrated `Omega_unspec` novelty intake gate (`with_novelty_gate`).
    pub novelty_gate: Option<NoveltyIntakeGate<Vec<u8>>>,
    /// Optional external multi-custody Temporal Vault anchor (`with_vault_anchor`).
    pub vault_anchor: Option<TemporalVaultAnchor>,
    /// Optional custody-persisted caregiver allostatic load ledger (`with_allostatic_care`).
    pub allostatic_care: Option<AllostaticCareLedger>,
    /// Optional custody-hydrated consolidated emergency waiver ledger (`with_waiver_ledger`).
    pub waiver_ledger: Option<WaiverPerimeterLedger>,
    /// Optional custody-hydrated partition duty-cycle & S3* standby guard (`with_partition_guard`).
    pub partition_guard: Option<PartitionDutyCycleGuard>,
    /// Fail-closed allowlist of external accountability forums for `membrane.lineage_exit`.
    attested_external_forums: BTreeSet<[u8; 32]>,
    /// Deterministic host-clock override (`None` uses OS `SystemTime::now()`).
    host_clock_override_secs: Option<u64>,
    /// Bounded per-second `membrane.seal_and_step` Level-1 cue counter (`10 bits/s` ceiling, isolated from `pack_level1_cue`).
    step_cue_counts_by_sec: BTreeMap<u64, u32>,
    /// Bounded server-side per-second `pack_level1_cue` counter enforcing the `10 bits/s` ceiling.
    pack_cue_counts_by_sec: BTreeMap<u64, u32>,
    /// Bounded server-side per-second per-issuer `membrane.submit_contestation` counter (`<= 4/s`), keyed by `(host_now, issuer_pk)` for chronological oldest-timestamp eviction (`F5`).
    contestation_counts_by_issuer_sec: BTreeMap<(u64, [u8; 32]), u32>,
    /// Bounded deduplication set of saturated `PhysicalSentinel` overflow signature digests (`F7`).
    seen_sentinel_overflow_digests: BTreeSet<[u8; 32]>,
    /// Active unclosed `T1` counter-inductive reopening sequence hydrated from `REOPEN_LOG`/`CONTINGENCY_TAPE` (`R23 F1`).
    active_reopen_seq: Option<u64>,
    /// Verified high-water mark in `CONTINGENCY_TAPE` for incremental subsystem preflight checks.
    verified_contingency_seq: u64,
    /// Constant-time checked 32-byte IPC session token.
    session_token: [u8; 32],
}

type VaultTsaAndSigs = (ExternalTimestampAnchor, Vec<([u8; 32], [u8; 64])>);

impl MembraneDaemonState {
    fn encode_exile_phase(phase: ExilePhase) -> u8 {
        match phase {
            ExilePhase::Quarantined => 0,
            ExilePhase::Canary => 1,
            ExilePhase::Pharmacovigilance => 2,
            ExilePhase::Active => 3,
        }
    }

    fn decode_exile_phase(tag: u8) -> Result<ExilePhase, HostError> {
        match tag {
            0 => Ok(ExilePhase::Quarantined),
            1 => Ok(ExilePhase::Canary),
            2 => Ok(ExilePhase::Pharmacovigilance),
            3 => Ok(ExilePhase::Active),
            _ => Err(HostError::InvalidConfiguration("corrupt ExilePhase tag in custody")),
        }
    }

    fn hydrate_epoch_and_rehab_from_ledger(&mut self) -> Result<usize, HostError> {
        if self.group_vk == self.custodian_pk {
            return Err(HostError::LeaseViolation(
                "group_vk must be strictly distinct from custodian_pk",
            ));
        }
        let ep_v1_base_len = DOMAIN_DAEMON_EPOCH_V1.len() + 32 + 8 + 8 + 8 + 8 + 1;
        let ep_v2_len = DOMAIN_DAEMON_EPOCH_V2.len() + 32 + 144;
        let rehab_len = DOMAIN_DAEMON_REHAB_V1.len() + 32 + 32 + 8 + 1 + 8 + 64;
        let total = self.ledger.heads()?.contingency_total_sealed;
        let mut replayed = 0_usize;
        for seq in 1..=total {
            let rec = self.ledger.read_contingency(seq)?;
            if rec.payload.len() >= ep_v1_base_len
                && rec.payload.starts_with(DOMAIN_DAEMON_EPOCH_V1)
            {
                let off = DOMAIN_DAEMON_EPOCH_V1.len();
                let rec_cust: [u8; 32] = rec.payload[off..off + 32]
                    .try_into()
                    .map_err(|_| HostError::InvalidConfiguration("corrupt v1 epoch custodian"))?;
                if rec_cust == self.custodian_pk {
                    return Err(HostError::MalformedSignature);
                }
            } else if rec.payload.len() == ep_v2_len
                && rec.payload.starts_with(DOMAIN_DAEMON_EPOCH_V2)
            {
                let off = DOMAIN_DAEMON_EPOCH_V2.len();
                let rec_cust: [u8; 32] = rec.payload[off..off + 32]
                    .try_into()
                    .map_err(|_| HostError::InvalidConfiguration("corrupt epoch custodian"))?;
                if rec_cust != self.custodian_pk {
                    continue;
                }
                let c_off = off + 32;
                let from_epoch = u64::from_le_bytes(
                    rec.payload[c_off..c_off + 8]
                        .try_into()
                        .map_err(|_| HostError::InvalidConfiguration("corrupt cert from_epoch"))?,
                );
                let to_epoch = u64::from_le_bytes(
                    rec.payload[c_off + 8..c_off + 16]
                        .try_into()
                        .map_err(|_| HostError::InvalidConfiguration("corrupt cert to_epoch"))?,
                );
                let min_s_epi = i64::from_le_bytes(
                    rec.payload[c_off + 16..c_off + 24]
                        .try_into()
                        .map_err(|_| HostError::InvalidConfiguration("corrupt cert min_s_epi"))?,
                );
                let min_s_vital = i64::from_le_bytes(
                    rec.payload[c_off + 24..c_off + 32]
                        .try_into()
                        .map_err(|_| HostError::InvalidConfiguration("corrupt cert min_s_vital"))?,
                );
                let min_s_gov = i64::from_le_bytes(
                    rec.payload[c_off + 32..c_off + 40]
                        .try_into()
                        .map_err(|_| HostError::InvalidConfiguration("corrupt cert min_s_gov"))?,
                );
                let group_vk_digest: [u8; 32] = rec.payload[c_off + 40..c_off + 72]
                    .try_into()
                    .map_err(|_| HostError::InvalidConfiguration("corrupt cert group_vk_digest"))?;
                let tx_ts = u64::from_le_bytes(
                    rec.payload[c_off + 72..c_off + 80]
                        .try_into()
                        .map_err(|_| HostError::InvalidConfiguration("corrupt cert tx_ts"))?,
                );
                let quorum_sig: [u8; 64] = rec.payload[c_off + 80..c_off + 144]
                    .try_into()
                    .map_err(|_| HostError::InvalidConfiguration("corrupt cert quorum_sig"))?;
                let cert = EpochTransitionCert {
                    from_epoch,
                    to_epoch,
                    min_s_epi,
                    min_s_vital,
                    min_s_gov,
                    group_vk_digest,
                    tx_ts,
                    quorum_sig,
                };
                let incoming = LeontiefEpochState::new(to_epoch, min_s_epi, min_s_vital, min_s_gov);
                advance_epoch_verified(
                    &mut self.epoch_state,
                    &incoming,
                    Some(&cert),
                    &self.group_vk,
                )?;
                replayed = replayed.saturating_add(1);
            } else if rec.payload.len() == rehab_len
                && rec.payload.starts_with(DOMAIN_DAEMON_REHAB_V1)
            {
                let off = DOMAIN_DAEMON_REHAB_V1.len();
                let rec_cust: [u8; 32] = rec.payload[off..off + 32]
                    .try_into()
                    .map_err(|_| HostError::InvalidConfiguration("corrupt rehab custodian"))?;
                if rec_cust != self.custodian_pk {
                    continue;
                }
                let subject_id: [u8; 32] = rec.payload[off + 32..off + 64]
                    .try_into()
                    .map_err(|_| HostError::InvalidConfiguration("corrupt rehab subject_id"))?;
                let generation = u64::from_le_bytes(
                    rec.payload[off + 64..off + 72]
                        .try_into()
                        .map_err(|_| HostError::InvalidConfiguration("corrupt rehab gen"))?,
                );
                let phase = Self::decode_exile_phase(rec.payload[off + 72])?;
                let now_secs = u64::from_le_bytes(
                    rec.payload[off + 73..off + 81]
                        .try_into()
                        .map_err(|_| HostError::InvalidConfiguration("corrupt rehab now_secs"))?,
                );
                let quorum_sig: [u8; 64] = rec.payload[off + 81..off + 145]
                    .try_into()
                    .map_err(|_| HostError::InvalidConfiguration("corrupt rehab quorum_sig"))?;
                verify_rehab_update_signature(
                    &self.group_vk,
                    &self.custodian_pk,
                    &subject_id,
                    generation,
                    phase,
                    now_secs,
                    &quorum_sig,
                )?;
                let incoming = RehabLattice::at_state_for(subject_id, generation, phase);
                let slot = self
                    .rehab_registry
                    .entry(subject_id)
                    .or_insert_with(|| RehabLattice::at_state_for(subject_id, 0, ExilePhase::Quarantined));
                merge_rehab_checked(slot, &incoming)?;
                replayed = replayed.saturating_add(1);
            }
        }
        Ok(replayed)
    }

    /// Initializes daemon state over an opened [`CustodyLedger`], hydrating `halt_latch`,
    /// `epoch_state`, and `rehab_registry` from `CONTINGENCY_TAPE` with distinct `custodian_pk`,
    /// `technical_verifier_pk`, and `collegiate_certifier_pk`.
    pub fn new(
        ledger: CustodyLedger,
        policy: OcapPolicyConfig,
        group_vk: [u8; 32],
        custodian_pk: [u8; 32],
        technical_verifier_pk: [u8; 32],
        collegiate_certifier_pk: [u8; 32],
        session_token: [u8; 32],
    ) -> Result<Self, HostError> {
        policy.validate()?;
        let _ = VerifyingKey::from_bytes(&custodian_pk)
            .map_err(|_| HostError::MalformedSignature)?;
        let _ = VerifyingKey::from_bytes(&group_vk).map_err(|_| HostError::MalformedSignature)?;
        if group_vk == custodian_pk
            || group_vk == technical_verifier_pk
            || group_vk == collegiate_certifier_pk
        {
            return Err(HostError::LeaseViolation(
                "group_vk must be strictly distinct from custodian_pk and external certifier keys",
            ));
        }
        let halt_latch = AlgedonicHaltLatch::from_ledger(
            custodian_pk,
            technical_verifier_pk,
            collegiate_certifier_pk,
            &ledger,
        )?;
        let active_reopen_seq = active_counter_inductive_reopen_seq(
            &custodian_pk,
            &technical_verifier_pk,
            &collegiate_certifier_pk,
            &ledger,
        )?;
        let mut state = Self {
            ledger,
            spent_caps: SpentCapabilities::new(),
            policy,
            dispatcher: AlgedonicDispatcher::new(64, 32, 8, 16, 1, 2_000_000)?,
            dtn_pop_seq: 0,
            rehab_registry: BTreeMap::new(),
            epoch_state: LeontiefEpochState::new(0, SCALE, SCALE, SCALE),
            metrics: LockFreeMetrics::new(),
            group_vk,
            custodian_pk,
            halt_latch,
            attested_sovereigns: BTreeSet::new(),
            attested_community_issuers: BTreeSet::new(),
            attested_issuers: BTreeSet::new(),
            attested_watchdogs: BTreeSet::new(),
            novelty_gate: None,
            vault_anchor: None,
            allostatic_care: None,
            waiver_ledger: None,
            partition_guard: None,
            attested_external_forums: BTreeSet::new(),
            host_clock_override_secs: None,
            step_cue_counts_by_sec: BTreeMap::new(),
            pack_cue_counts_by_sec: BTreeMap::new(),
            contestation_counts_by_issuer_sec: BTreeMap::new(),
            seen_sentinel_overflow_digests: BTreeSet::new(),
            active_reopen_seq,
            verified_contingency_seq: 0,
            session_token,
        };
        for ucan_id in state.ledger.list_spent_ucans()? {
            let _ = state.spent_caps.consume(ucan_id);
        }
        let _ = state.hydrate_epoch_and_rehab_from_ledger()?;
        Ok(state)
    }

    /// Current monotonic `membrane.dtn_pop` sequence counter (`0` at genesis).
    #[must_use]
    pub const fn dtn_pop_seq(&self) -> u64 {
        self.dtn_pop_seq
    }

    /// Canonical domain-separated payload signed by an oversight authority (`technical_verifier_pk`,
    /// `collegiate_certifier_pk`, `group_vk`, or configured `s3_star_auditor_pk`, distinct from
    /// `custodian_pk`) to authorize one `membrane.dtn_pop` drain at `next_pop_seq`.
    #[must_use]
    pub fn dtn_pop_signing_payload(
        custodian_pk: &[u8; 32],
        oversight_pk: &[u8; 32],
        next_pop_seq: u64,
        now_secs: u64,
    ) -> Vec<u8> {
        let mut msg = Vec::with_capacity(DOMAIN_DAEMON_DTN_POP_V2.len() + 80);
        msg.extend_from_slice(DOMAIN_DAEMON_DTN_POP_V2);
        msg.extend_from_slice(custodian_pk);
        msg.extend_from_slice(oversight_pk);
        msg.extend_from_slice(&next_pop_seq.to_le_bytes());
        msg.extend_from_slice(&now_secs.to_le_bytes());
        msg
    }

    fn is_authorized_dtn_oversight(&self, pk: &[u8; 32]) -> bool {
        *pk != self.custodian_pk
            && (*pk == self.halt_latch.technical_verifier_pk()
                || *pk == self.halt_latch.collegiate_certifier_pk()
                || *pk == self.group_vk
                || self
                    .novelty_gate
                    .as_ref()
                    .is_some_and(|g| g.s3_star_auditor_pk() == *pk))
    }

    fn check_persisted_subsystem_record(&self, p: &[u8]) -> Result<(), HostError> {
        let min_enq_len = DOMAIN_DAEMON_DTN_ENQUEUE_V1.len() + 157;
        let min_ovf_len = DOMAIN_DAEMON_DTN_SENTINEL_OVERFLOW_V1.len() + 157;
        if is_allostatic_record_for(&self.custodian_pk, p) && self.allostatic_care.is_none() {
            return Err(HostError::LeaseViolation(
                "CONTINGENCY_TAPE contains AllostaticCareLedger history but allostatic_care is unconfigured",
            ));
        }
        if is_waiver_record_for(&self.custodian_pk, p) && self.waiver_ledger.is_none() {
            return Err(HostError::LeaseViolation(
                "CONTINGENCY_TAPE contains WaiverPerimeterLedger history but waiver_ledger is unconfigured",
            ));
        }
        if is_partition_record_for(&self.custodian_pk, p) && self.partition_guard.is_none() {
            return Err(HostError::LeaseViolation(
                "CONTINGENCY_TAPE contains PartitionDutyCycleGuard history but partition_guard is unconfigured",
            ));
        }
        if is_novelty_record_for(&self.custodian_pk, p) && self.novelty_gate.is_none() {
            return Err(HostError::LeaseViolation(
                "CONTINGENCY_TAPE contains NoveltyIntakeGate history but novelty_gate is unconfigured",
            ));
        }
        if is_vault_record_for(&self.custodian_pk, p) && self.vault_anchor.is_none() {
            return Err(HostError::LeaseViolation(
                "CONTINGENCY_TAPE contains TemporalVaultAnchor history but vault_anchor is unconfigured",
            ));
        }
        if p.len() >= min_enq_len && p.starts_with(DOMAIN_DAEMON_DTN_ENQUEUE_V1) {
            let off = DOMAIN_DAEMON_DTN_ENQUEUE_V1.len();
            if p[off..off + 32] == self.custodian_pk {
                if p[off + 64] == 2 {
                    if self.attested_watchdogs.is_empty() && self.novelty_gate.is_none() {
                        return Err(HostError::LeaseViolation(
                            "CONTINGENCY_TAPE contains PhysicalSentinel DTN history but attested_watchdogs is empty",
                        ));
                    }
                } else if self.attested_issuers.is_empty() && self.novelty_gate.is_none() {
                    return Err(HostError::LeaseViolation(
                        "CONTINGENCY_TAPE contains DTN enqueue history but attested_issuers is empty",
                    ));
                }
            }
        }
        if p.len() >= min_ovf_len && p.starts_with(DOMAIN_DAEMON_DTN_SENTINEL_OVERFLOW_V1) {
            let off = DOMAIN_DAEMON_DTN_SENTINEL_OVERFLOW_V1.len();
            if p[off..off + 32] == self.custodian_pk && self.attested_watchdogs.is_empty() {
                return Err(HostError::LeaseViolation(
                    "CONTINGENCY_TAPE contains PhysicalSentinel overflow records but attested_watchdogs is empty",
                ));
            }
        }
        Ok(())
    }

    fn verify_persisted_subsystems_configured_incremental(&mut self) -> Result<(), HostError> {
        let total = self.ledger.heads()?.contingency_total_sealed;
        if total < self.verified_contingency_seq {
            self.verified_contingency_seq = 0;
        }
        for seq in (self.verified_contingency_seq + 1)..=total {
            let rec = self.ledger.read_contingency(seq)?;
            self.check_persisted_subsystem_record(&rec.payload)?;
        }
        self.verified_contingency_seq = total;
        Ok(())
    }

    /// Fail-closed startup/dispatch preflight verifying that every optional subsystem with persisted
    /// `CONTINGENCY_TAPE` records for `self.custodian_pk` is hydrated and configured (`F4`).
    pub fn verify_persisted_subsystems_configured(&self) -> Result<(), HostError> {
        let total = self.ledger.heads()?.contingency_total_sealed;
        for seq in 1..=total {
            let rec = self.ledger.read_contingency(seq)?;
            self.check_persisted_subsystem_record(&rec.payload)?;
        }
        Ok(())
    }

    /// Rebuilds [`AlgedonicDispatcher`] using active `attested_issuers` / `attested_watchdogs` and
    /// replays all persisted signed `DTN_ENQUEUE`, sentinel overflow, and `v2` oversight-signed
    /// `DTN_POP` records chronologically across verified `DOMAIN_HALT_CERTIFIER_ROTATE` eras (`F3`, `F7`).
    pub fn rehydrate_dispatcher_from_ledger(&mut self) -> Result<usize, HostError> {
        let mut replay_issuers = self.attested_issuers.clone();
        let mut replay_watchdogs = self.attested_watchdogs.clone();
        if let Some(ref gate) = self.novelty_gate {
            replay_issuers.extend(gate.historical_workers().iter().copied());
            replay_watchdogs.extend(gate.historical_watchdogs().iter().copied());
        }
        let mut rebuilt = AlgedonicDispatcher::new(64, 32, 8, 16, 1, 2_000_000)?
            .with_attested_registry(replay_issuers.clone())
            .with_watchdog_registry(replay_watchdogs.clone());
        let min_enq_len = DOMAIN_DAEMON_DTN_ENQUEUE_V1.len() + 157;
        let min_ovf_len = DOMAIN_DAEMON_DTN_SENTINEL_OVERFLOW_V1.len() + 157;
        let pop_v1_len = DOMAIN_DAEMON_DTN_POP_V1.len() + 40;
        let pop_v2_len = DOMAIN_DAEMON_DTN_POP_V2.len() + 80 + 64;
        let rotate_msg_len = DOMAIN_HALT_CERTIFIER_ROTATE.len() + 208;
        let rotate_len = rotate_msg_len + 128;
        let mut cur_tech = self.halt_latch.genesis_technical_verifier_pk();
        let mut cur_coll = self.halt_latch.genesis_collegiate_certifier_pk();
        let mut cur_cert_epoch = 0_u64;
        let mut seen_ovf = BTreeSet::new();
        let total = self.ledger.heads()?.contingency_total_sealed;
        let mut replayed = 0_usize;
        let mut replayed_pop_seq = 0_u64;
        for seq in 1..=total {
            let rec = self.ledger.read_contingency(seq)?;
            if rec.payload.len() == rotate_len
                && rec.payload.starts_with(DOMAIN_HALT_CERTIFIER_ROTATE)
            {
                let off = DOMAIN_HALT_CERTIFIER_ROTATE.len();
                let rec_cust: [u8; 32] = rec.payload[off..off + 32]
                    .try_into()
                    .map_err(|_| HostError::InvalidConfiguration("corrupt rotate cust"))?;
                if rec_cust != self.custodian_pk {
                    continue;
                }
                let prev_tech: [u8; 32] = rec.payload[off + 32..off + 64]
                    .try_into()
                    .map_err(|_| HostError::InvalidConfiguration("corrupt rotate prev_tech"))?;
                let prev_coll: [u8; 32] = rec.payload[off + 64..off + 96]
                    .try_into()
                    .map_err(|_| HostError::InvalidConfiguration("corrupt rotate prev_coll"))?;
                let rec_epoch = u64::from_le_bytes(
                    rec.payload[off + 96..off + 104]
                        .try_into()
                        .map_err(|_| HostError::InvalidConfiguration("corrupt rotate epoch"))?,
                );
                let next_tech: [u8; 32] = rec.payload[off + 104..off + 136]
                    .try_into()
                    .map_err(|_| HostError::InvalidConfiguration("corrupt rotate next_tech"))?;
                let next_coll: [u8; 32] = rec.payload[off + 136..off + 168]
                    .try_into()
                    .map_err(|_| HostError::InvalidConfiguration("corrupt rotate next_coll"))?;
                let next_firewall: [u8; 32] = rec.payload[off + 168..off + 200]
                    .try_into()
                    .map_err(|_| HostError::InvalidConfiguration("corrupt rotate firewall"))?;
                let tech_sig: [u8; 64] = rec.payload[rotate_msg_len..rotate_msg_len + 64]
                    .try_into()
                    .map_err(|_| HostError::InvalidConfiguration("corrupt rotate tech sig"))?;
                let coll_sig: [u8; 64] = rec.payload[rotate_msg_len + 64..rotate_msg_len + 128]
                    .try_into()
                    .map_err(|_| HostError::InvalidConfiguration("corrupt rotate coll sig"))?;
                if prev_tech != cur_tech
                    || prev_coll != cur_coll
                    || rec_epoch != cur_cert_epoch
                    || next_firewall == [0_u8; 32]
                    || next_tech == self.custodian_pk
                    || next_coll == self.custodian_pk
                    || next_tech == next_coll
                {
                    return Err(HostError::LeaseViolation(
                        "invalid certifier rotation in CONTINGENCY_TAPE during DTN replay",
                    ));
                }
                let prev_tech_vk = VerifyingKey::from_bytes(&cur_tech)
                    .map_err(|_| HostError::MalformedSignature)?;
                let prev_coll_vk = VerifyingKey::from_bytes(&cur_coll)
                    .map_err(|_| HostError::MalformedSignature)?;
                prev_tech_vk
                    .verify_strict(
                        &rec.payload[..rotate_msg_len],
                        &Signature::from_bytes(&tech_sig),
                    )
                    .map_err(|_| HostError::MalformedSignature)?;
                prev_coll_vk
                    .verify_strict(
                        &rec.payload[..rotate_msg_len],
                        &Signature::from_bytes(&coll_sig),
                    )
                    .map_err(|_| HostError::MalformedSignature)?;
                cur_tech = next_tech;
                cur_coll = next_coll;
                cur_cert_epoch = cur_cert_epoch.saturating_add(1);
            } else if rec.payload.len() >= min_ovf_len
                && rec.payload.starts_with(DOMAIN_DAEMON_DTN_SENTINEL_OVERFLOW_V1)
            {
                let off = DOMAIN_DAEMON_DTN_SENTINEL_OVERFLOW_V1.len();
                let rec_cust: [u8; 32] = rec.payload[off..off + 32]
                    .try_into()
                    .map_err(|_| HostError::InvalidConfiguration("corrupt dtn ovf cust"))?;
                if rec_cust != self.custodian_pk {
                    continue;
                }
                let issuer_sig: [u8; 64] = rec.payload[off + 89..off + 153]
                    .try_into()
                    .map_err(|_| HostError::InvalidConfiguration("corrupt dtn ovf sig"))?;
                let payload_len = usize::try_from(u32::from_le_bytes(
                    rec.payload[off + 153..off + 157]
                        .try_into()
                        .map_err(|_| HostError::InvalidConfiguration("corrupt dtn ovf len"))?,
                ))
                .map_err(|_| HostError::InvalidConfiguration("corrupt dtn ovf len cast"))?;
                if payload_len > MAX_DAEMON_DTN_PAYLOAD_BYTES
                    || rec.payload.len() != min_ovf_len + payload_len
                {
                    return Err(HostError::InvalidConfiguration(
                        "corrupt dtn sentinel overflow bounds",
                    ));
                }
                if seen_ovf.len() >= 4096 {
                    let _ = seen_ovf.pop_first();
                }
                seen_ovf.insert(stoch_custody::canonical_envelope_digest(&issuer_sig)?);
                replayed = replayed.saturating_add(1);
            } else if rec.payload.len() >= min_enq_len
                && rec.payload.starts_with(DOMAIN_DAEMON_DTN_ENQUEUE_V1)
            {
                let off = DOMAIN_DAEMON_DTN_ENQUEUE_V1.len();
                let rec_cust: [u8; 32] = rec.payload[off..off + 32]
                    .try_into()
                    .map_err(|_| HostError::InvalidConfiguration("corrupt dtn cust"))?;
                if rec_cust != self.custodian_pk {
                    continue;
                }
                let issuer: [u8; 32] = rec.payload[off + 32..off + 64]
                    .try_into()
                    .map_err(|_| HostError::InvalidConfiguration("corrupt dtn issuer"))?;
                let priority = match rec.payload[off + 64] {
                    0 => BundlePriority::Routine,
                    1 => BundlePriority::DiscretionaryUrgent,
                    2 => BundlePriority::PhysicalSentinel,
                    _ => return Err(HostError::InvalidConfiguration("corrupt dtn priority")),
                };
                if matches!(priority, BundlePriority::PhysicalSentinel) {
                    if !replay_watchdogs.contains(&issuer) {
                        return Err(HostError::LeaseViolation(
                            "unattested or unretired PhysicalSentinel DTN enqueue issuer in CONTINGENCY_TAPE",
                        ));
                    }
                } else if !replay_issuers.contains(&issuer) {
                    return Err(HostError::LeaseViolation(
                        "unattested or unretired DTN enqueue issuer in CONTINGENCY_TAPE",
                    ));
                }
                let e_t = i64::from_le_bytes(
                    rec.payload[off + 65..off + 73]
                        .try_into()
                        .map_err(|_| HostError::InvalidConfiguration("corrupt dtn e_t"))?,
                );
                let expiry_epoch = u64::from_le_bytes(
                    rec.payload[off + 73..off + 81]
                        .try_into()
                        .map_err(|_| HostError::InvalidConfiguration("corrupt dtn expiry"))?,
                );
                let now_secs = u64::from_le_bytes(
                    rec.payload[off + 81..off + 89]
                        .try_into()
                        .map_err(|_| HostError::InvalidConfiguration("corrupt dtn now_secs"))?,
                );
                let issuer_sig: [u8; 64] = rec.payload[off + 89..off + 153]
                    .try_into()
                    .map_err(|_| HostError::InvalidConfiguration("corrupt dtn sig"))?;
                if matches!(priority, BundlePriority::PhysicalSentinel)
                    && seen_ovf.contains(&stoch_custody::canonical_envelope_digest(&issuer_sig)?)
                {
                    return Err(HostError::LeaseViolation(
                        "saturated PhysicalSentinel overflow record replayed in CONTINGENCY_TAPE",
                    ));
                }
                let payload_len_u32 = u32::from_le_bytes(
                    rec.payload[off + 153..off + 157]
                        .try_into()
                        .map_err(|_| HostError::InvalidConfiguration("corrupt dtn len"))?,
                );
                let payload_len = usize::try_from(payload_len_u32)
                    .map_err(|_| HostError::InvalidConfiguration("corrupt dtn len cast"))?;
                if payload_len > MAX_DAEMON_DTN_PAYLOAD_BYTES
                    || rec.payload.len() != min_enq_len + payload_len
                {
                    return Err(HostError::InvalidConfiguration("corrupt dtn payload bounds"));
                }
                let payload = rec.payload[off + 157..off + 157 + payload_len].to_vec();
                if now_secs > rebuilt.trusted_clock_sec() {
                    let _ = rebuilt.advance_trusted_clock(now_secs);
                }
                match rebuilt.submit_authenticated(
                    &self.custodian_pk,
                    issuer,
                    priority,
                    e_t,
                    payload,
                    expiry_epoch,
                    now_secs,
                    &issuer_sig,
                ) {
                    Ok(_) => {}
                    Err(HostError::Crdt(CrdtError::InvalidDomain("bundle already expired"))) => {}
                    Err(e) => return Err(e),
                }
                replayed = replayed.saturating_add(1);
            } else if rec.payload.len() == pop_v1_len
                && rec.payload.starts_with(DOMAIN_DAEMON_DTN_POP_V1)
            {
                let off = DOMAIN_DAEMON_DTN_POP_V1.len();
                let rec_cust: [u8; 32] = rec.payload[off..off + 32]
                    .try_into()
                    .map_err(|_| HostError::InvalidConfiguration("corrupt v1 dtn pop cust"))?;
                if rec_cust == self.custodian_pk {
                    return Err(HostError::MalformedSignature);
                }
            } else if rec.payload.len() == pop_v2_len
                && rec.payload.starts_with(DOMAIN_DAEMON_DTN_POP_V2)
            {
                let off = DOMAIN_DAEMON_DTN_POP_V2.len();
                let rec_cust: [u8; 32] = rec.payload[off..off + 32]
                    .try_into()
                    .map_err(|_| HostError::InvalidConfiguration("corrupt dtn pop cust"))?;
                if rec_cust != self.custodian_pk {
                    continue;
                }
                let oversight_pk: [u8; 32] = rec.payload[off + 32..off + 64]
                    .try_into()
                    .map_err(|_| HostError::InvalidConfiguration("corrupt dtn pop oversight"))?;
                let era_authorized = oversight_pk != self.custodian_pk
                    && (oversight_pk == cur_tech
                        || oversight_pk == cur_coll
                        || oversight_pk == self.group_vk
                        || self
                            .novelty_gate
                            .as_ref()
                            .is_some_and(|gate| oversight_pk == gate.s3_star_auditor_pk()));
                if !era_authorized {
                    return Err(HostError::LeaseViolation(
                        "unauthorized oversight key in CONTINGENCY_TAPE DTN pop record",
                    ));
                }
                let pop_seq = u64::from_le_bytes(
                    rec.payload[off + 64..off + 72]
                        .try_into()
                        .map_err(|_| HostError::InvalidConfiguration("corrupt dtn pop seq"))?,
                );
                let now_secs = u64::from_le_bytes(
                    rec.payload[off + 72..off + 80]
                        .try_into()
                        .map_err(|_| HostError::InvalidConfiguration("corrupt dtn pop ts"))?,
                );
                let oversight_sig: [u8; 64] = rec.payload[off + 80..off + 144]
                    .try_into()
                    .map_err(|_| HostError::InvalidConfiguration("corrupt dtn pop sig"))?;
                if pop_seq != replayed_pop_seq.saturating_add(1) {
                    return Err(HostError::LeaseViolation(
                        "non-sequential DTN pop record in CONTINGENCY_TAPE",
                    ));
                }
                let msg = Self::dtn_pop_signing_payload(
                    &self.custodian_pk,
                    &oversight_pk,
                    pop_seq,
                    now_secs,
                );
                let vk = VerifyingKey::from_bytes(&oversight_pk)
                    .map_err(|_| HostError::MalformedSignature)?;
                vk.verify_strict(&msg, &Signature::from_bytes(&oversight_sig))
                    .map_err(|_| HostError::MalformedSignature)?;
                replayed_pop_seq = pop_seq;
                let _ = rebuilt.pop_ready(now_secs);
                replayed = replayed.saturating_add(1);
            }
        }
        if let Some(ts) = self.host_clock_override_secs {
            let _ = rebuilt.advance_trusted_clock(ts);
        }
        let active_rebuilt = rebuilt
            .with_attested_registry(self.attested_issuers.clone())
            .with_watchdog_registry(self.attested_watchdogs.clone());
        self.dtn_pop_seq = replayed_pop_seq;
        self.seen_sentinel_overflow_digests = seen_ovf;
        self.dispatcher = active_rebuilt;
        Ok(replayed)
    }

    /// Atomically configures live DTN discretionary issuers, physical sentinel watchdogs, and
    /// optional `S3*`-anchored [`NoveltyIntakeGate`], then replays `CONTINGENCY_TAPE` once (`F2`, `F3`).
    pub fn with_attested_dtn_and_novelty(
        mut self,
        issuers: BTreeSet<[u8; 32]>,
        watchdogs: BTreeSet<[u8; 32]>,
        s3_star_auditor_pk: Option<[u8; 32]>,
    ) -> Result<Self, HostError> {
        if issuers.contains(&self.custodian_pk) || watchdogs.contains(&self.custodian_pk) {
            return Err(HostError::LeaseViolation(
                "attested_issuers and attested_watchdogs must be strictly disjoint from custodian_pk",
            ));
        }
        if !issuers.is_disjoint(&watchdogs) {
            return Err(HostError::LeaseViolation(
                "attested_issuers and attested_watchdogs must be pairwise disjoint",
            ));
        }
        let new_gate = if let Some(s3_pk) = s3_star_auditor_pk {
            let cap = watchdogs.len().saturating_sub(1).max(1);
            Some(
                NoveltyIntakeGate::from_ledger(
                    32,
                    16,
                    1,
                    self.custodian_pk,
                    s3_pk,
                    issuers.clone(),
                    watchdogs.clone(),
                    &self.ledger,
                )?
                .with_clock_alert_cap(cap)?,
            )
        } else {
            if let Some(ref gate) = self.novelty_gate {
                if gate.active_workers() != Some(&issuers)
                    || gate.active_watchdogs() != Some(&watchdogs)
                {
                    return Err(HostError::LeaseViolation(
                        "attested_issuers/watchdogs diverge from hydrated NoveltyIntakeGate",
                    ));
                }
            }
            None
        };
        self.attested_issuers = issuers;
        self.attested_watchdogs = watchdogs;
        self.verified_contingency_seq = 0;
        if let Some(gate) = new_gate {
            self.novelty_gate = Some(gate);
        }
        let _ = self.rehydrate_dispatcher_from_ledger()?;
        Ok(self)
    }

    /// Configures the attested issuer registry for [`AlgedonicDispatcher`] discretionary intake
    /// (defaults to an empty fail-closed registry in [`Self::new`]), rejects overlap with
    /// `custodian_pk` or `attested_watchdogs`, and replays persisted DTN state.
    pub fn with_attested_issuers(
        mut self,
        issuers: BTreeSet<[u8; 32]>,
    ) -> Result<Self, HostError> {
        if issuers.contains(&self.custodian_pk) {
            return Err(HostError::LeaseViolation(
                "attested_issuers must be strictly disjoint from custodian_pk",
            ));
        }
        if !issuers.is_disjoint(&self.attested_watchdogs) {
            return Err(HostError::LeaseViolation(
                "attested_issuers and attested_watchdogs must be pairwise disjoint",
            ));
        }
        if let Some(ref gate) = self.novelty_gate {
            if gate.active_workers() != Some(&issuers) {
                return Err(HostError::LeaseViolation(
                    "attested_issuers diverges from hydrated NoveltyIntakeGate active workers",
                ));
            }
        }
        self.attested_issuers = issuers;
        self.verified_contingency_seq = 0;
        let _ = self.rehydrate_dispatcher_from_ledger()?;
        Ok(self)
    }

    /// Configures the fail-closed allowlist of community `BASIN_RECEIPTS` issuers,
    /// rejecting empty allowlists or overlap with `custodian_pk`.
    pub fn with_attested_community_issuers(
        mut self,
        issuers: BTreeSet<[u8; 32]>,
    ) -> Result<Self, HostError> {
        if issuers.is_empty() {
            return Err(HostError::InvalidConfiguration(
                "attested_community_issuers allowlist cannot be empty",
            ));
        }
        if issuers.contains(&self.custodian_pk) {
            return Err(HostError::LeaseViolation(
                "attested_community_issuers must be strictly disjoint from custodian_pk",
            ));
        }
        self.attested_community_issuers = issuers;
        Ok(self)
    }

    /// Configures the fail-closed allowlist of permitted `cert.sovereign_pk` delegation roots
    /// (defaults to empty in [`Self::new`]; rejects empty allowlists or overlap with `custodian_pk`).
    pub fn with_attested_sovereigns(
        mut self,
        sovereigns: BTreeSet<[u8; 32]>,
    ) -> Result<Self, HostError> {
        if sovereigns.is_empty() {
            return Err(HostError::InvalidConfiguration(
                "attested_sovereigns allowlist cannot be empty",
            ));
        }
        if sovereigns.contains(&self.custodian_pk) {
            return Err(HostError::LeaseViolation(
                "attested_sovereigns must be strictly disjoint from custodian_pk",
            ));
        }
        self.attested_sovereigns = sovereigns;
        Ok(self)
    }

    /// Configures and hydrates an external multi-custody [`TemporalVaultAnchor`] over `self.ledger`.
    pub fn with_vault_anchor(
        mut self,
        policy: ExternalCustodyPolicy,
    ) -> Result<Self, HostError> {
        if policy.custodian_pk() != self.custodian_pk {
            return Err(HostError::LeaseViolation(
                "ExternalCustodyPolicy custodian_pk mismatch",
            ));
        }
        self.vault_anchor = Some(TemporalVaultAnchor::from_ledger(policy, &self.ledger)?);
        Ok(self)
    }

    /// Configures the fail-closed allowlist of external physical sentinel watchdog keys,
    /// rejecting overlap with `custodian_pk` or `attested_issuers`, and replays persisted DTN state.
    pub fn with_attested_watchdogs(
        mut self,
        watchdogs: BTreeSet<[u8; 32]>,
    ) -> Result<Self, HostError> {
        if watchdogs.contains(&self.custodian_pk) {
            return Err(HostError::LeaseViolation(
                "attested_watchdogs must be strictly disjoint from custodian_pk",
            ));
        }
        if !watchdogs.is_disjoint(&self.attested_issuers) {
            return Err(HostError::LeaseViolation(
                "attested_issuers and attested_watchdogs must be pairwise disjoint",
            ));
        }
        if let Some(ref gate) = self.novelty_gate {
            if gate.active_watchdogs() != Some(&watchdogs) {
                return Err(HostError::LeaseViolation(
                    "attested_watchdogs diverges from hydrated NoveltyIntakeGate active watchdogs",
                ));
            }
        }
        self.attested_watchdogs = watchdogs;
        self.verified_contingency_seq = 0;
        let _ = self.rehydrate_dispatcher_from_ledger()?;
        Ok(self)
    }

    /// Wires and hydrates an attested [`NoveltyIntakeGate`] backed by `self.ledger`.
    pub fn with_novelty_gate(
        mut self,
        s3_star_auditor_pk: [u8; 32],
        attested_workers: BTreeSet<[u8; 32]>,
        attested_watchdogs: BTreeSet<[u8; 32]>,
    ) -> Result<Self, HostError> {
        if (!self.attested_issuers.is_empty() && self.attested_issuers != attested_workers)
            || (!self.attested_watchdogs.is_empty() && self.attested_watchdogs != attested_watchdogs)
        {
            return Err(HostError::LeaseViolation(
                "NoveltyIntakeGate allowlist diverges from configured daemon issuers/watchdogs",
            ));
        }
        let cap = attested_watchdogs.len().saturating_sub(1).max(1);
        let gate = NoveltyIntakeGate::from_ledger(
            32,
            16,
            1,
            self.custodian_pk,
            s3_star_auditor_pk,
            attested_workers.clone(),
            attested_watchdogs.clone(),
            &self.ledger,
        )?
        .with_clock_alert_cap(cap)?;
        self.attested_issuers = attested_workers;
        self.attested_watchdogs = attested_watchdogs;
        self.verified_contingency_seq = 0;
        self.novelty_gate = Some(gate);
        let _ = self.rehydrate_dispatcher_from_ledger()?;
        Ok(self)
    }

    /// Configures and hydrates a custody-persisted [`AllostaticCareLedger`] backed by `self.ledger`.
    pub fn with_allostatic_care(
        mut self,
        r0_care: u64,
        floor_threshold: u64,
        wake_threshold: u64,
    ) -> Result<Self, HostError> {
        let care = AllostaticCareLedger::from_ledger(
            self.custodian_pk,
            self.halt_latch.genesis_technical_verifier_pk(),
            self.halt_latch.genesis_collegiate_certifier_pk(),
            r0_care,
            floor_threshold,
            wake_threshold,
            &self.ledger,
        )?;
        self.allostatic_care = Some(care);
        Ok(self)
    }

    /// Configures a pre-hydrated [`WaiverPerimeterLedger`] bound to `self.custodian_pk`.
    pub fn with_waiver_ledger(mut self, ledger_guard: WaiverPerimeterLedger) -> Result<Self, HostError> {
        if ledger_guard.custodian_pk() != self.custodian_pk {
            return Err(HostError::LeaseViolation(
                "WaiverPerimeterLedger custodian_pk mismatch",
            ));
        }
        self.waiver_ledger = Some(ledger_guard);
        Ok(self)
    }

    /// Configures a pre-hydrated [`PartitionDutyCycleGuard`] bound to witness reconciliation.
    pub fn with_partition_guard(
        mut self,
        guard: PartitionDutyCycleGuard,
    ) -> Result<Self, HostError> {
        if guard.custodian_pk() != self.custodian_pk {
            return Err(HostError::LeaseViolation(
                "PartitionDutyCycleGuard custodian_pk mismatch",
            ));
        }
        self.partition_guard = Some(guard);
        Ok(self)
    }

    /// Configures and hydrates a [`WaiverPerimeterLedger`] directly from `self.ledger`.
    #[allow(clippy::too_many_arguments)]
    pub fn with_waiver_policy(
        mut self,
        external_forum_pk: [u8; 32],
        consolidated_perimeter_id: [u8; 32],
        rolling_window_epochs: u64,
        max_rolling_waivers: usize,
        max_rolling_dwell_epochs: u64,
        annual_window_epochs: u64,
        max_annual_budget_epochs: u64,
        external_forum_policy_sig: &[u8; 64],
    ) -> Result<Self, HostError> {
        let ledger_guard = WaiverPerimeterLedger::from_ledger(
            self.custodian_pk,
            external_forum_pk,
            consolidated_perimeter_id,
            rolling_window_epochs,
            max_rolling_waivers,
            max_rolling_dwell_epochs,
            annual_window_epochs,
            max_annual_budget_epochs,
            external_forum_policy_sig,
            &self.ledger,
        )?;
        self.waiver_ledger = Some(ledger_guard);
        Ok(self)
    }

    /// Configures and hydrates a [`PartitionDutyCycleGuard`] directly from `self.ledger`.
    #[allow(clippy::too_many_arguments)]
    pub fn with_partition_policy(
        mut self,
        d_max_epochs: u64,
        rolling_window_epochs: u64,
        max_uncorroborated_duty_epochs: u64,
        max_uncorroborated_events: usize,
        base_probation_epochs: u64,
        external_corroborator_pk: [u8; 32],
        s3_star_auditor_pk: [u8; 32],
        attested_groups: BTreeSet<[u8; 32]>,
        external_corroborator_policy_sig: &[u8; 64],
    ) -> Result<Self, HostError> {
        let guard = PartitionDutyCycleGuard::from_ledger(
            d_max_epochs,
            rolling_window_epochs,
            max_uncorroborated_duty_epochs,
            max_uncorroborated_events,
            base_probation_epochs,
            self.custodian_pk,
            external_corroborator_pk,
            s3_star_auditor_pk,
            attested_groups,
            external_corroborator_policy_sig,
            &self.ledger,
        )?;
        self.partition_guard = Some(guard);
        Ok(self)
    }

    /// Configures external accountability forums permitted for `membrane.lineage_exit`.
    pub fn with_attested_external_forums(
        mut self,
        forums: BTreeSet<[u8; 32]>,
    ) -> Result<Self, HostError> {
        if forums.is_empty() || forums.contains(&self.custodian_pk) {
            return Err(HostError::LeaseViolation(
                "attested_external_forums must be non-empty and disjoint from custodian_pk",
            ));
        }
        self.attested_external_forums = forums;
        Ok(self)
    }

    /// Persists a `group_vk`-signed peer rehabilitation lattice update to `CONTINGENCY_TAPE` and
    /// merges it into `self.rehab_registry` cleanly.
    pub fn upsert_rehab_persisted(
        &mut self,
        subject_id: [u8; 32],
        generation: u64,
        phase: ExilePhase,
        now_secs: u64,
        quorum_sig: &[u8; 64],
    ) -> Result<(), HostError> {
        if self.group_vk == self.custodian_pk {
            return Err(HostError::LeaseViolation(
                "group_vk must be strictly distinct from custodian_pk",
            ));
        }
        verify_rehab_update_signature(
            &self.group_vk,
            &self.custodian_pk,
            &subject_id,
            generation,
            phase,
            now_secs,
            quorum_sig,
        )?;
        let incoming = RehabLattice::at_state_for(subject_id, generation, phase);
        let mut candidate = self
            .rehab_registry
            .get(&subject_id)
            .cloned()
            .unwrap_or_else(|| RehabLattice::at_state_for(subject_id, 0, ExilePhase::Quarantined));
        merge_rehab_checked(&mut candidate, &incoming)?;

        let mut payload = Vec::with_capacity(DOMAIN_DAEMON_REHAB_V1.len() + 145);
        payload.extend_from_slice(DOMAIN_DAEMON_REHAB_V1);
        payload.extend_from_slice(&self.custodian_pk);
        payload.extend_from_slice(&subject_id);
        payload.extend_from_slice(&generation.to_le_bytes());
        payload.push(Self::encode_exile_phase(phase));
        payload.extend_from_slice(&now_secs.to_le_bytes());
        payload.extend_from_slice(quorum_sig);
        self.ledger.append_contingency(now_secs, now_secs, &payload)?;

        self.rehab_registry.insert(subject_id, candidate);
        Ok(())
    }

    /// Pins a deterministic host clock timestamp (used in tests or host-controlled harnesses).
    #[must_use]
    pub fn with_host_clock(mut self, now_secs: u64) -> Self {
        self.host_clock_override_secs = Some(now_secs);
        self.dispatcher = self.dispatcher.with_initial_trusted_clock(now_secs);
        self
    }

    /// Monotonically advances the deterministic host clock override.
    pub fn advance_host_clock(&mut self, now_secs: u64) -> Result<(), HostError> {
        if let Some(prev) = self.host_clock_override_secs {
            if now_secs < prev {
                return Err(HostError::InvalidConfiguration(
                    "host_clock_override_secs cannot regress",
                ));
            }
        }
        self.host_clock_override_secs = Some(now_secs);
        let _ = self.dispatcher.advance_trusted_clock(now_secs);
        Ok(())
    }

    fn resolve_host_now(
        &self,
        claimed_now: Option<u64>,
        err_code: i32,
    ) -> Result<u64, (i32, String)> {
        let host_now = match self.host_clock_override_secs {
            Some(ts) => ts,
            None => SystemTime::now()
                .duration_since(UNIX_EPOCH)
                .map(|d| d.as_secs())
                .map_err(|_| (err_code, "system clock before UNIX_EPOCH".to_string()))?,
        };
        if let Some(claimed) = claimed_now {
            if claimed != host_now {
                return Err((
                    err_code,
                    format!(
                        "untrusted client now_secs ({claimed}) rejected against host clock ({host_now})"
                    ),
                ));
            }
        }
        Ok(host_now)
    }

    fn verify_token(&self, token_hex: &str) -> bool {
        let Ok(provided) = decode_hex::<32>(token_hex) else {
            return false;
        };
        let mut diff = 0_u8;
        for i in 0..32 {
            diff |= provided[i] ^ self.session_token[i];
        }
        diff == 0
    }

    /// Dispatches one single-line JSON-RPC 2.0 request and returns a compact JSON-RPC response line.
    pub fn dispatch_json_rpc_line(&mut self, line: &str) -> String {
        self.dispatch_json_rpc_line_with_auth(line).0
    }

    fn dispatch_json_rpc_line_with_auth(&mut self, line: &str) -> (String, bool) {
        let Ok(root) = parse_json(line) else {
            return (json_err("null", -32700, "Parse error"), false);
        };
        let JsonVal::Object(ref obj) = root else {
            return (json_err("null", -32600, "Invalid Request"), false);
        };
        let id_raw = obj
            .get("id")
            .map_or_else(|| "null".to_string(), JsonVal::to_json_string);
        let Some(JsonVal::Str(method)) = obj.get("method") else {
            return (json_err(&id_raw, -32600, "Missing method"), false);
        };
        let Some(JsonVal::Object(params)) = obj.get("params") else {
            return (json_err(&id_raw, -32602, "Params must be a JSON object"), false);
        };
        let Some(JsonVal::Str(token_hex)) = params.get("auth_token") else {
            return (json_err(&id_raw, -32001, "Missing auth_token"), false);
        };
        if !self.verify_token(token_hex) {
            return (json_err(&id_raw, -32001, "Unauthorized auth_token"), false);
        }

        let resp = match self.dispatch_method(method, params) {
            Ok(result_json) => {
                format!("{{\"jsonrpc\":\"2.0\",\"id\":{id_raw},\"result\":{result_json}}}")
            }
            Err((code, msg)) => json_err(&id_raw, code, &msg),
        };
        (resp, true)
    }

    fn dispatch_method(
        &mut self,
        method: &str,
        params: &BTreeMap<String, JsonVal>,
    ) -> Result<String, (i32, String)> {
        self.verify_persisted_subsystems_configured_incremental()
            .map_err(|e| (-32003, e.to_string()))?;
        match method {
            "membrane.seal_and_step" => self.handle_seal_and_step(params),
            "membrane.accept_sentence" => self.handle_accept_sentence(params),
            "membrane.epoch_advance" => self.handle_epoch_advance(params),
            "membrane.upsert_rehab" => self.handle_upsert_rehab(params),
            "membrane.reconcile_witness" => self.handle_reconcile_witness(params),
            "membrane.dtn_enqueue" => self.handle_dtn_enqueue(params),
            "membrane.dtn_pop" => self.handle_dtn_pop(params),
            "membrane.novelty_submit" => self.handle_novelty_submit(params),
            "membrane.novelty_pop" => self.handle_novelty_pop(params),
            "membrane.novelty_clear" => self.handle_novelty_clear(params),
            "membrane.novelty_rotate_keys" => self.handle_novelty_rotate_keys(params),
            "membrane.halt_release" => self.handle_halt_release(params),
            "membrane.halt_rotate_certifiers" => self.handle_halt_rotate_certifiers(params),
            "membrane.allostatic_care_step" => self.handle_allostatic_care_step(params),
            "membrane.waiver_register" => self.handle_waiver_register(params),
            "membrane.waiver_renew" => self.handle_waiver_renew(params),
            "membrane.waiver_clear_breach" => self.handle_waiver_clear_breach(params),
            "membrane.partition_record" => self.handle_partition_record(params),
            "membrane.partition_clear" => self.handle_partition_clear(params),
            "membrane.lineage_exit" => self.handle_lineage_exit(params),
            "membrane.counter_inductive_reopen" => self.handle_counter_inductive_reopen(params),
            "membrane.counter_inductive_close" => self.handle_counter_inductive_close(params),
            "membrane.record_basin_receipt" => self.handle_record_basin_receipt(params),
            "membrane.submit_contestation" => self.handle_submit_contestation(params),
            "membrane.pack_level1_cue" => self.handle_pack_level1_cue(params),
            "membrane.diagnose_off_path" => self.handle_diagnose_off_path(params),
            "membrane.vault_anchor_checkpoint" => self.handle_vault_anchor_checkpoint(params),
            "membrane.vault_verify_receipt" => self.handle_vault_verify_receipt(params),
            _ => Err((-32601, format!("Method not found: {method}"))),
        }
    }

    fn try_consume_cue_from_map(
        cue_map: &mut BTreeMap<u64, u32>,
        host_now: u64,
        allow_algedonic_override: bool,
    ) -> bool {
        if cue_map.len() >= 4096 {
            let cutoff = host_now.saturating_sub(60);
            cue_map.retain(|&sec, _| sec >= cutoff);
            if cue_map.len() >= 4096 {
                let _ = cue_map.pop_first();
            }
        }
        let next_count = cue_map.get(&host_now).copied().unwrap_or(0).saturating_add(1);
        if !allow_algedonic_override && !Level1Cue::within_throughput_ceiling(next_count) {
            return false;
        }
        cue_map.insert(host_now, next_count);
        true
    }

    fn handle_seal_and_step(
        &mut self,
        params: &BTreeMap<String, JsonVal>,
    ) -> Result<String, (i32, String)> {
        let cert = parse_cert(params.get("cert"))?;
        let control_sig = req_hex::<64>(params, "control_sig")?;
        let canonical_u_hex = req_str(params, "canonical_u_hex")?;
        let canonical_u_bytes = decode_hex_vec(canonical_u_hex)?;
        let ucan_cid = req_hex::<32>(params, "ucan_cid")?;
        let envelope_digest = req_hex::<32>(params, "envelope_digest")?;
        let valid_ts = req_u64(params, "valid_ts")?;
        let tx_ts = req_u64(params, "tx_ts")?;
        let claimed_now = if params.contains_key("now_secs") {
            Some(req_u64(params, "now_secs")?)
        } else {
            None
        };
        let host_now = self.resolve_host_now(claimed_now, -32003)?;

        let u_str = std::str::from_utf8(&canonical_u_bytes).map_err(|_| {
            (-32003, "canonical_u_bytes must be valid UTF-8 JSON".to_string())
        })?;
        let JsonVal::Object(u_obj) =
            parse_json(u_str).map_err(|()| (-32003, "invalid canonical_u_bytes JSON".to_string()))?
        else {
            return Err((
                -32003,
                "canonical_u_bytes must decode to a JSON object".to_string(),
            ));
        };
        let signed_state_obj = match u_obj.get("state") {
            Some(JsonVal::Object(o)) => o,
            Some(_) => {
                return Err((
                    -32003,
                    "signed canonical_u_bytes state field must be a JSON object".to_string(),
                ));
            }
            None => &u_obj,
        };
        let (bounds, capacity, guards, state_params) = parse_state_parts(signed_state_obj)?;
        let claim = parse_claim(u_obj.get("claim"))?;

        if let Some(unsigned_state_val) = params.get("state") {
            let JsonVal::Object(unsigned_state_obj) = unsigned_state_val else {
                return Err((-32602, "params.state must be an object".to_string()));
            };
            let unsigned_parts = parse_state_parts(unsigned_state_obj)?;
            if unsigned_parts != (bounds, capacity, guards, state_params) {
                return Err((
                    -32003,
                    "unsigned params.state diverges from signed canonical_u_bytes".to_string(),
                ));
            }
        }
        if params.contains_key("claim") {
            let unsigned_claim = parse_claim(params.get("claim"))?;
            if unsigned_claim != claim {
                return Err((
                    -32003,
                    "unsigned params.claim diverges from signed canonical_u_bytes".to_string(),
                ));
            }
        }

        let rev_attest = match params.get("reversibility_attestation") {
            None | Some(JsonVal::Null) => None,
            Some(JsonVal::Object(ro)) => Some(ReversibilityAttestation {
                verifier_pk: req_hex::<32>(ro, "verifier_pk")?,
                verifier_sig: req_hex::<64>(ro, "verifier_sig")?,
            }),
            Some(_) => {
                return Err((
                    -32602,
                    "reversibility_attestation must be object or null".to_string(),
                ));
            }
        };
        let mut attested_rev_verifiers = BTreeSet::new();
        attested_rev_verifiers.insert(self.halt_latch.technical_verifier_pk());
        attested_rev_verifiers.insert(self.halt_latch.collegiate_certifier_pk());
        if let Some(ref gate) = self.novelty_gate {
            attested_rev_verifiers.insert(gate.s3_star_auditor_pk());
        }

        let env = VerifiedControlEnvelope {
            cert: &cert,
            control_sig: &control_sig,
            canonical_u_bytes: &canonical_u_bytes,
            ucan_cid,
            envelope_digest,
            valid_ts,
            tx_ts,
            now_secs: host_now,
        };
        if let Some(intent) = parse_optional_sandbox_intent(params)? {
            cert.authorize_intent(intent, &self.metrics)
                .map_err(|e| (-32003, e.to_string()))?;
        }
        let mut inputs = StateInputs {
            bounds,
            capacity,
            guards,
            params: state_params,
        };
        if self
            .allostatic_care
            .as_ref()
            .is_some_and(AllostaticCareLedger::vital_floor_breached)
        {
            inputs.params.vital_floor_breached = true;
        }
        if self
            .waiver_ledger
            .as_ref()
            .is_some_and(WaiverPerimeterLedger::has_unreleased_breach)
            || self
                .partition_guard
                .as_ref()
                .is_some_and(PartitionDutyCycleGuard::any_stand_down_latched)
        {
            inputs.params.gov_floor_breached = true;
        }
        if self.active_reopen_seq.is_some() {
            inputs.params.reopen_sealed = true;
        }
        let (state, seal_hash) = VerifiedStateBuilder::seal_verified_state_with_reversibility(
            &self.ledger,
            &mut self.spent_caps,
            self.policy,
            &self.custodian_pk,
            &self.attested_sovereigns,
            &self.attested_community_issuers,
            &attested_rev_verifiers,
            &env,
            inputs,
            rev_attest.as_ref(),
            &self.metrics,
        )
        .map_err(|e| (-32003, e.to_string()))?;

        let latch_decision = self
            .halt_latch
            .evaluate_and_latch_with_impasse(&state, 0, host_now, &self.ledger, &self.metrics)
            .map_err(|e| (-32003, e.to_string()))?;
        let lethal_omission_flagged = latch_decision.lethal_omission_flagged;

        let regime = if self.halt_latch.is_latched()
            || matches!(
                latch_decision.regime,
                Regime::AlgedonicHalt { cause }
                    if !matches!(cause, HaltCause::IrreversibleProbeRefused)
            ) {
            latch_decision.regime
        } else if let Some(c) = claim {
            step_with_claim(&state, c).map_err(|e| (e.code(), e.to_string()))?
        } else {
            latch_decision.regime
        };

        let action_set = match regime {
            Regime::BufferedAction | Regime::ReversibleFractionalProbe { .. } => 0_u8,
            Regime::InwardAction { .. }
            | Regime::Quarantine { .. }
            | Regime::AlgedonicHalt { .. } => 1_u8,
            Regime::NoAction => 2_u8,
        };
        let (payload_0, payload_1) = match regime {
            Regime::ReversibleFractionalProbe { fraction } => (fraction, 0_i32),
            Regime::InwardAction { breached } => (0, i32::from(breached.code())),
            Regime::Quarantine { missing } => (0, i32::from(missing.get())),
            Regime::AlgedonicHalt { cause } => (0, i32::from(cause.code())),
            Regime::BufferedAction | Regime::NoAction => (0, 0),
        };
        let binding_axis = match regime {
            Regime::BufferedAction
            | Regime::ReversibleFractionalProbe { .. }
            | Regime::NoAction => BindingAxisTag::None,
            Regime::InwardAction { breached } => match breached {
                Constraint::VitalFloor => BindingAxisTag::Vital,
                Constraint::GovernanceFloor => BindingAxisTag::Governance,
            },
            Regime::Quarantine { missing } => {
                BindingAxisTag::from_option(Some(missing.site().axis()))
            }
            Regime::AlgedonicHalt { cause } => match cause {
                HaltCause::SurvivalLatency => BindingAxisTag::Vital,
                HaltCause::IrreversibleProbeRefused => BindingAxisTag::Epistemic,
                HaltCause::GovernanceChannel
                | HaltCause::SurvivalAndGovernance
                | HaltCause::LethalOmissionImpasse => BindingAxisTag::Governance,
            },
        };
        let effective_fde = match claim {
            Some(c) => match c.fde {
                FdeState::Both => "Both",
                FdeState::Neither => "Neither",
                FdeState::True | FdeState::False if !c.can_seal() => "Both",
                FdeState::False => "False",
                FdeState::True => "True",
            },
            None => "True",
        };
        let is_non_maskable_halt = matches!(
            regime,
            Regime::AlgedonicHalt { cause } if !matches!(cause, HaltCause::IrreversibleProbeRefused)
        );
        if Self::try_consume_cue_from_map(
            &mut self.step_cue_counts_by_sec,
            host_now,
            is_non_maskable_halt,
        ) {
            let cue = Level1Cue {
                regime: RegimeTag::from_regime(&regime),
                binding_axis,
                algedonic: matches!(regime, Regime::AlgedonicHalt { .. }),
                codd_status: claim.map_or(CoddStatusTag::Known, |c| CoddStatusTag::from_codd(c.value)),
            }
            .pack();
            Ok(format!(
                "{{\"regime_tag\":{},\"payload_0\":\"{payload_0}\",\"payload_1\":{payload_1},\"lethal_omission_flagged\":{lethal_omission_flagged},\"effective_fde\":\"{effective_fde}\",\"action_set\":{action_set},\"level1_cue_byte\":{cue},\"level1_cue_throttled\":false,\"seal_hash\":\"{}\"}}",
                regime.tag(),
                encode_hex(&seal_hash)
            ))
        } else {
            Ok(format!(
                "{{\"regime_tag\":{},\"payload_0\":\"{payload_0}\",\"payload_1\":{payload_1},\"lethal_omission_flagged\":{lethal_omission_flagged},\"effective_fde\":\"{effective_fde}\",\"action_set\":{action_set},\"level1_cue_byte\":null,\"level1_cue_throttled\":true,\"seal_hash\":\"{}\"}}",
                regime.tag(),
                encode_hex(&seal_hash)
            ))
        }
    }

    fn handle_accept_sentence(
        &mut self,
        params: &BTreeMap<String, JsonVal>,
    ) -> Result<String, (i32, String)> {
        if self.halt_latch.is_latched() {
            return Err((
                -32003,
                "active persistent T7 AlgedonicHaltLatch blocks sentence acceptance".to_string(),
            ));
        }
        if self
            .waiver_ledger
            .as_ref()
            .is_some_and(WaiverPerimeterLedger::has_unreleased_breach)
        {
            return Err((
                -32003,
                "unreleased WaiverPerimeterLedger breach blocks sentence acceptance".to_string(),
            ));
        }
        if self
            .allostatic_care
            .as_ref()
            .is_some_and(AllostaticCareLedger::vital_floor_breached)
        {
            return Err((
                -32003,
                "active AllostaticCareLedger vital floor breach blocks sentence acceptance"
                    .to_string(),
            ));
        }
        if self
            .partition_guard
            .as_ref()
            .is_some_and(PartitionDutyCycleGuard::any_stand_down_latched)
        {
            return Err((
                -32003,
                "latched PartitionDutyCycleGuard stand-down blocks sentence acceptance".to_string(),
            ));
        }
        if self.active_reopen_seq.is_some() {
            return Err((
                -32003,
                "active unclosed T1 counter-inductive reopening quarantine blocks sentence acceptance"
                    .to_string(),
            ));
        }
        let top_unsigned_claim = if params.contains_key("claim") {
            Some(parse_claim(params.get("claim"))?)
        } else {
            None
        };
        let steps_arr = req_arr(params, "steps")?;
        let contingency_seq = self
            .ledger
            .heads()
            .map_err(|e| (-32003, e.to_string()))?
            .contingency_total_sealed;
        struct PreparedStep {
            cert: TransportDelegationCert,
            canonical_u_bytes: Vec<u8>,
            ucan_cid: [u8; 32],
            valid_ts: u64,
            tx_ts: u64,
            step_claim: Option<Filter1Claim>,
        }
        let mut prepared = Vec::with_capacity(steps_arr.len());
        let mut transcripts = Vec::with_capacity(steps_arr.len());
        let mut seen_ucans: BTreeSet<[u8; 32]> = BTreeSet::new();
        let mut batch_deleg_seqs: BTreeMap<[u8; 32], u64> = BTreeMap::new();
        let mut all_basin_attested = true;
        // Pass 0: validate every step read-only (including intra-batch uniqueness/monotonicity
        // and `accept_sentence` structural/SiteProposition invariants) before any custody write.
        for item in steps_arr {
            let JsonVal::Object(step_obj) = item else {
                return Err((-32602, "step entry must be an object".to_string()));
            };
            let cert = parse_cert(step_obj.get("cert"))?;
            let control_sig = req_hex::<64>(step_obj, "control_sig")?;
            let canonical_u_bytes = decode_hex_vec(req_str(step_obj, "canonical_u_hex")?)?;
            let ucan_cid = req_hex::<32>(step_obj, "ucan_cid")?;
            let envelope_digest = req_hex::<32>(step_obj, "envelope_digest")?;
            let valid_ts = req_u64(step_obj, "valid_ts")?;
            let tx_ts = req_u64(step_obj, "tx_ts")?;
            let claimed_now = if step_obj.contains_key("now_secs") {
                Some(req_u64(step_obj, "now_secs")?)
            } else {
                None
            };
            let host_now = self.resolve_host_now(claimed_now, -32003)?;
            if !seen_ucans.insert(ucan_cid) {
                return Err((
                    -32003,
                    "duplicate ucan_cid within accept_sentence batch".to_string(),
                ));
            }
            if let Some(&prev_seq) = batch_deleg_seqs.get(&cert.sovereign_pk) {
                if cert.delegation_seq <= prev_seq {
                    return Err((
                        -32003,
                        "non-monotonic delegation_seq within accept_sentence batch".to_string(),
                    ));
                }
            }
            batch_deleg_seqs.insert(cert.sovereign_pk, cert.delegation_seq);
            if let Some(intent) = parse_optional_sandbox_intent(step_obj)? {
                cert.authorize_intent(intent, &self.metrics)
                    .map_err(|e| (-32003, e.to_string()))?;
            }

            let u_str = std::str::from_utf8(&canonical_u_bytes).map_err(|_| {
                (-32003, "step canonical_u_bytes must be valid UTF-8 JSON".to_string())
            })?;
            let JsonVal::Object(u_obj) = parse_json(u_str)
                .map_err(|()| (-32003, "invalid step canonical_u_bytes JSON".to_string()))?
            else {
                return Err((
                    -32003,
                    "step canonical_u_bytes must decode to a JSON object".to_string(),
                ));
            };
            let signed_sent_obj = match u_obj.get("sentence") {
                Some(JsonVal::Object(o)) => o,
                Some(_) => {
                    return Err((
                        -32003,
                        "signed canonical_u_bytes sentence field must be a JSON object".to_string(),
                    ));
                }
                None => &u_obj,
            };
            let sentence = parse_sentence(signed_sent_obj, contingency_seq)?;
            let step_claim = parse_claim(u_obj.get("claim"))?;

            if let Some(unsigned_sent_val) = step_obj.get("sentence") {
                let JsonVal::Object(unsigned_sent_obj) = unsigned_sent_val else {
                    return Err((-32602, "step.sentence must be an object".to_string()));
                };
                let unsigned_sentence = parse_sentence(unsigned_sent_obj, contingency_seq)?;
                if unsigned_sentence != sentence {
                    return Err((
                        -32003,
                        "unsigned step.sentence diverges from signed canonical_u_bytes".to_string(),
                    ));
                }
            }
            if step_obj.contains_key("claim") {
                let unsigned_claim = parse_claim(step_obj.get("claim"))?;
                if unsigned_claim != step_claim {
                    return Err((
                        -32003,
                        "unsigned step.claim diverges from signed canonical_u_bytes".to_string(),
                    ));
                }
            } else if let Some(top_claim) = top_unsigned_claim {
                if top_claim != step_claim {
                    return Err((
                        -32003,
                        "unsigned top-level claim diverges from signed canonical_u_bytes"
                            .to_string(),
                    ));
                }
            }

            let env = VerifiedControlEnvelope {
                cert: &cert,
                control_sig: &control_sig,
                canonical_u_bytes: &canonical_u_bytes,
                ucan_cid,
                envelope_digest,
                valid_ts,
                tx_ts,
                now_secs: host_now,
            };
            let (tx, step_basin_attested) = VerifiedStateBuilder::prepare_verified_transcript(
                &self.ledger,
                &self.spent_caps,
                self.policy,
                &self.custodian_pk,
                &self.attested_sovereigns,
                &self.attested_community_issuers,
                &env,
                sentence,
                &self.metrics,
            )
            .map_err(|e| (-32003, e.to_string()))?;
            transcripts.push(tx);
            all_basin_attested &= step_basin_attested;
            prepared.push(PreparedStep {
                cert,
                canonical_u_bytes,
                ucan_cid,
                valid_ts,
                tx_ts,
                step_claim,
            });
        }

        let verdict = accept_sentence(&transcripts).map_err(|e| (e.code(), e.to_string()))?;

        // Pass 1: commit all validated steps atomically inside one durable 2PC transaction.
        let commits: Vec<ControlStepCommit<'_>> = prepared
            .iter()
            .map(|p| ControlStepCommit {
                sovereign_id: &p.cert.sovereign_pk,
                next_delegation_seq: p.cert.delegation_seq,
                ucan_cid: &p.ucan_cid,
                valid_ts: p.valid_ts,
                tx_ts: p.tx_ts,
                payload: &p.canonical_u_bytes,
            })
            .collect();
        let committed = self
            .ledger
            .commit_control_steps(&commits)
            .map_err(|e| (-32003, e.to_string()))?;
        let mut seal_hashes = Vec::with_capacity(committed.len());
        let mut step_claims = Vec::with_capacity(prepared.len());
        for (p, rec) in prepared.into_iter().zip(committed) {
            let _fresh = self.spent_caps.consume(p.ucan_cid);
            step_claims.push(p.step_claim);
            seal_hashes.push(format!("\"{}\"", encode_hex(&rec.seal_hash)));
        }
        let core_tag = verdict.tag();
        let (proposition, site, margin, at_step, reason): (i64, i32, i64, i64, i32) = match verdict {
            Verdict::Interior => (0, 0, 0, -1, 0),
            Verdict::Boundary { site, margin } => (0, i32::from(site.code()), margin, -1, 0),
            Verdict::Collapse {
                proposition,
                site,
                step,
            } => (
                proposition.code(),
                i32::from(site.code()),
                0,
                i64::from(step),
                0,
            ),
            Verdict::Unparsable { reason } => (0, 0, 0, -1, i32::from(reason.code())),
        };

        let mut worst_rank = 0_u8;
        let mut claim_status = "Classical";
        for (tx, maybe_claim) in transcripts.iter().zip(step_claims.iter()) {
            if let Some(c) = maybe_claim {
                let (rank, label) = match accept_tx_with_claim(tx, *c) {
                    ParaconsistentVerdict::Classical(_) => (0, "Classical"),
                    ParaconsistentVerdict::ClassicalNegative(_) => (1, "ClassicalNegative"),
                    ParaconsistentVerdict::QuarantineContested => (2, "QuarantineContested"),
                    ParaconsistentVerdict::QuarantineGap => (3, "QuarantineGap"),
                    ParaconsistentVerdict::QuarantineGlut => (4, "QuarantineGlut"),
                };
                if rank > worst_rank {
                    worst_rank = rank;
                    claim_status = label;
                }
            }
        }

        let paraconsistent_quarantined = worst_rank >= 2;
        let classical_negative = worst_rank == 1;
        let (effective_verdict_tag, effective_reason) = if core_tag == 2 {
            (2, reason)
        } else if paraconsistent_quarantined || !all_basin_attested || classical_negative {
            let override_reason = if core_tag == 3 && reason != 0 {
                reason
            } else if !all_basin_attested {
                7
            } else if paraconsistent_quarantined {
                8
            } else {
                9
            };
            (3, override_reason)
        } else {
            (core_tag, reason)
        };
        let (effective_site, effective_margin) = if core_tag == 2 {
            (site, margin)
        } else if effective_verdict_tag == 3 {
            if !all_basin_attested {
                (7, 0)
            } else {
                (0, 0)
            }
        } else {
            (site, margin)
        };
        let admissible =
            !paraconsistent_quarantined && !classical_negative && all_basin_attested && core_tag == 0;

        Ok(format!(
            "{{\"verdict_tag\":{effective_verdict_tag},\"core_verdict_tag\":{core_tag},\"admissible\":{admissible},\"basin_attested\":{all_basin_attested},\"proposition\":{proposition},\"site\":{effective_site},\"margin\":{effective_margin},\"at_step\":{at_step},\"reason\":{effective_reason},\"paraconsistent\":\"{claim_status}\",\"seal_hashes\":[{}]}}",
            seal_hashes.join(",")
        ))
    }

    fn handle_epoch_advance(
        &mut self,
        params: &BTreeMap<String, JsonVal>,
    ) -> Result<String, (i32, String)> {
        if self.group_vk == self.custodian_pk {
            return Err((
                -32003,
                "group_vk must be strictly distinct from custodian_pk".to_string(),
            ));
        }
        let incoming_epoch = req_u64(params, "epoch")?;
        let min_epi = req_i64(params, "min_s_epi")?;
        let min_vital = req_i64(params, "min_s_vital")?;
        let min_gov = req_i64(params, "min_s_gov")?;
        let Some(JsonVal::Object(cobj)) = params.get("cert") else {
            return Err((
                -32003,
                "epoch_advance requires signed EpochTransitionCert object".to_string(),
            ));
        };
        let cert = EpochTransitionCert {
            from_epoch: req_u64(cobj, "from_epoch")?,
            to_epoch: req_u64(cobj, "to_epoch")?,
            min_s_epi: req_i64(cobj, "min_s_epi")?,
            min_s_vital: req_i64(cobj, "min_s_vital")?,
            min_s_gov: req_i64(cobj, "min_s_gov")?,
            group_vk_digest: req_hex::<32>(cobj, "group_vk_digest")?,
            tx_ts: req_u64(cobj, "tx_ts")?,
            quorum_sig: req_hex::<64>(cobj, "quorum_sig")?,
        };
        if cert.to_epoch != incoming_epoch {
            return Err((
                -32003,
                "epoch_advance epoch does not match cert.to_epoch".to_string(),
            ));
        }
        if cert.min_s_epi != min_epi
            || cert.min_s_vital != min_vital
            || cert.min_s_gov != min_gov
        {
            return Err((
                -32003,
                "epoch_advance axis floors do not match signed cert".to_string(),
            ));
        }
        let incoming = LeontiefEpochState::new(incoming_epoch, min_epi, min_vital, min_gov);
        let mut candidate = self.epoch_state.clone();
        advance_epoch_verified(&mut candidate, &incoming, Some(&cert), &self.group_vk)
            .map_err(|e| (-32003, e.to_string()))?;

        let mut payload = Vec::with_capacity(DOMAIN_DAEMON_EPOCH_V2.len() + 32 + 144);
        payload.extend_from_slice(DOMAIN_DAEMON_EPOCH_V2);
        payload.extend_from_slice(&self.custodian_pk);
        payload.extend_from_slice(&cert.from_epoch.to_le_bytes());
        payload.extend_from_slice(&cert.to_epoch.to_le_bytes());
        payload.extend_from_slice(&cert.min_s_epi.to_le_bytes());
        payload.extend_from_slice(&cert.min_s_vital.to_le_bytes());
        payload.extend_from_slice(&cert.min_s_gov.to_le_bytes());
        payload.extend_from_slice(&cert.group_vk_digest);
        payload.extend_from_slice(&cert.tx_ts.to_le_bytes());
        payload.extend_from_slice(&cert.quorum_sig);

        self.ledger
            .append_contingency(cert.tx_ts, cert.tx_ts, &payload)
            .map_err(|e| (-32003, e.to_string()))?;
        self.epoch_state = candidate;
        Ok(format!(
            "{{\"accepted_epoch\":\"{}\",\"leontief_floor\":{}}}",
            self.epoch_state.epoch,
            self.epoch_state.leontief_floor()
        ))
    }

    fn handle_upsert_rehab(
        &mut self,
        params: &BTreeMap<String, JsonVal>,
    ) -> Result<String, (i32, String)> {
        let subject_id = req_hex::<32>(params, "subject_id")?;
        let generation = req_u64(params, "generation")?;
        let phase = match req_str(params, "phase")? {
            "Quarantined" => ExilePhase::Quarantined,
            "Canary" => ExilePhase::Canary,
            "Pharmacovigilance" => ExilePhase::Pharmacovigilance,
            "Active" => ExilePhase::Active,
            other => return Err((-32602, format!("unknown rehab phase {other}"))),
        };
        let claimed_now = if params.contains_key("now_secs") {
            Some(req_u64(params, "now_secs")?)
        } else {
            None
        };
        let host_now = self.resolve_host_now(claimed_now, -32003)?;
        let quorum_sig = req_hex::<64>(params, "quorum_sig")?;
        self.upsert_rehab_persisted(subject_id, generation, phase, host_now, &quorum_sig)
            .map_err(|e| (-32003, e.to_string()))?;
        Ok(format!(
            "{{\"persisted\":true,\"subject_id\":\"{}\",\"generation\":\"{generation}\"}}",
            encode_hex(&subject_id)
        ))
    }

    fn handle_reconcile_witness(
        &mut self,
        params: &BTreeMap<String, JsonVal>,
    ) -> Result<String, (i32, String)> {
        let subject = req_hex::<32>(params, "subject")?;
        let epoch = req_u64(params, "epoch")?;
        let max_byzantine = usize::try_from(req_u64(params, "max_byzantine")?)
            .map_err(|_| (-32602, "max_byzantine overflow".to_string()))?;
        let custody_epoch = self.epoch_state.epoch;
        if params.contains_key("custody_epoch") {
            let claimed = req_u64(params, "custody_epoch")?;
            if claimed != custody_epoch {
                return Err((
                    -32003,
                    "custody_epoch does not match verified daemon epoch".to_string(),
                ));
            }
        }
        let arr = req_arr(params, "envelopes")?;
        let mut envelopes = Vec::with_capacity(arr.len());
        for item in arr {
            let JsonVal::Object(o) = item else {
                return Err((-32602, "witness envelope must be object".to_string()));
            };
            envelopes.push(AuthenticatedWitnessEnvelope {
                witness: SignedWitness {
                    issuer: req_hex::<32>(o, "issuer")?,
                    subject: req_hex::<32>(o, "subject")?,
                    epoch: req_u64(o, "epoch")?,
                    conductance_millionths: req_i64(o, "conductance_millionths")?,
                    digest: req_hex::<32>(o, "digest")?,
                },
                issuer_sig: req_hex::<64>(o, "issuer_sig")?,
            });
        }
        let claimed_now = if params.contains_key("now_secs") {
            Some(req_u64(params, "now_secs")?)
        } else {
            None
        };
        let host_now = self.resolve_host_now(claimed_now, -32012)?;
        let report = reconcile_verified_witnesses_guarded(
            &subject,
            epoch,
            max_byzantine,
            &envelopes,
            &self.rehab_registry,
            custody_epoch,
            self.partition_guard.as_ref().map(|g| (g, host_now)),
        )
        .map_err(|e| (-32003, e.to_string()))?;
        let discards_count = report.discards.len();
        match report.outcome {
            Err(err) => Err((
                -32012,
                format!("witness quorum failed ({err}); discards_count={discards_count}"),
            )),
            Ok(stoch_crdt::WitnessOutcome::Consistent { median_millionths }) => Ok(format!(
                "{{\"quorum_ok\":true,\"conflicted\":false,\"median_millionths\":\"{median_millionths}\",\"conservative_min_millionths\":\"{median_millionths}\",\"equivocations_persisted\":0,\"discards_count\":{discards_count}}}"
            )),
            Ok(stoch_crdt::WitnessOutcome::Conflicted {
                conservative_min_millionths,
                certificates,
            }) => {
                let count = certificates.len();
                for cert in &certificates {
                    let mut payload =
                        Vec::with_capacity(DOMAIN_DAEMON_EQUIVOCATION_V1.len() + 184);
                    payload.extend_from_slice(DOMAIN_DAEMON_EQUIVOCATION_V1);
                    payload.extend_from_slice(&self.custodian_pk);
                    payload.extend_from_slice(&cert.issuer);
                    payload.extend_from_slice(&cert.subject);
                    payload.extend_from_slice(&cert.epoch.to_le_bytes());
                    payload.extend_from_slice(&cert.claim_a.0.to_le_bytes());
                    payload.extend_from_slice(&cert.claim_a.1);
                    payload.extend_from_slice(&cert.claim_b.0.to_le_bytes());
                    payload.extend_from_slice(&cert.claim_b.1);
                    self.ledger
                        .append_contingency(host_now, host_now, &payload)
                        .map_err(|e| (-32012, e.to_string()))?;
                }
                Ok(format!(
                    "{{\"quorum_ok\":true,\"conflicted\":true,\"median_millionths\":null,\"conservative_min_millionths\":\"{conservative_min_millionths}\",\"equivocations_persisted\":{count},\"discards_count\":{discards_count}}}"
                ))
            }
        }
    }

    fn handle_dtn_enqueue(
        &mut self,
        params: &BTreeMap<String, JsonVal>,
    ) -> Result<String, (i32, String)> {
        let issuer = req_hex::<32>(params, "issuer")?;
        let priority = match req_str(params, "priority")? {
            "Routine" => BundlePriority::Routine,
            "DiscretionaryUrgent" => BundlePriority::DiscretionaryUrgent,
            "PhysicalSentinel" => BundlePriority::PhysicalSentinel,
            other => return Err((-32602, format!("unknown priority {other}"))),
        };
        if matches!(priority, BundlePriority::PhysicalSentinel)
            && (self.attested_watchdogs.is_empty()
                || self.attested_watchdogs.contains(&self.custodian_pk)
                || !self.attested_watchdogs.contains(&issuer))
        {
            return Err((
                -32012,
                "unregistered or non-disjoint watchdog issuer rejected for PhysicalSentinel"
                    .to_string(),
            ));
        }
        let e_t = req_i64(params, "e_t_millionths")?;
        let payload = req_str(params, "payload_utf8")?.as_bytes().to_vec();
        if payload.len() > MAX_DAEMON_DTN_PAYLOAD_BYTES {
            return Err((-32602, "payload_utf8 exceeds 4096 bytes".to_string()));
        }
        let expiry_epoch = req_u64(params, "expiry_epoch")?;
        let claimed_now = if params.contains_key("now_secs") {
            Some(req_u64(params, "now_secs")?)
        } else {
            None
        };
        let issuer_sig = req_hex::<64>(params, "issuer_sig")?;
        let now_secs = self.resolve_host_now(claimed_now, -32012)?;
        let sentinel_sig_dig = if matches!(priority, BundlePriority::PhysicalSentinel) {
            let dig = stoch_custody::canonical_envelope_digest(&issuer_sig)
                .map_err(|e| (-32012, e.to_string()))?;
            if self.seen_sentinel_overflow_digests.contains(&dig) {
                return Err((
                    -32012,
                    "duplicate saturated PhysicalSentinel replay rejected".to_string(),
                ));
            }
            Some(dig)
        } else {
            None
        };
        let _ = self.dispatcher.advance_trusted_clock(now_secs);
        let outcome = match self.dispatcher.submit_authenticated_detailed(
            &self.custodian_pk,
            issuer,
            priority,
            e_t,
            payload.clone(),
            expiry_epoch,
            now_secs,
            &issuer_sig,
        ) {
            Ok(outcome) => outcome,
            Err(HostError::LeaseViolation("per-watchdog PhysicalSentinel queue cap reached"))
            | Err(HostError::Crdt(CrdtError::CapacityFull))
                if matches!(priority, BundlePriority::PhysicalSentinel) =>
            {
                let sig_dig = match sentinel_sig_dig {
                    Some(d) => d,
                    None => stoch_custody::canonical_envelope_digest(&issuer_sig)
                        .map_err(|e| (-32012, e.to_string()))?,
                };
                if self.seen_sentinel_overflow_digests.contains(&sig_dig) {
                    return Err((
                        -32012,
                        "duplicate saturated PhysicalSentinel replay rejected".to_string(),
                    ));
                }
                let payload_len_u32 = u32::try_from(payload.len())
                    .map_err(|_| (-32602, "payload length overflow".to_string()))?;
                let mut rec = Vec::with_capacity(
                    DOMAIN_DAEMON_DTN_SENTINEL_OVERFLOW_V1.len() + 157 + payload.len(),
                );
                rec.extend_from_slice(DOMAIN_DAEMON_DTN_SENTINEL_OVERFLOW_V1);
                rec.extend_from_slice(&self.custodian_pk);
                rec.extend_from_slice(&issuer);
                rec.push(2);
                rec.extend_from_slice(&e_t.to_le_bytes());
                rec.extend_from_slice(&expiry_epoch.to_le_bytes());
                rec.extend_from_slice(&now_secs.to_le_bytes());
                rec.extend_from_slice(&issuer_sig);
                rec.extend_from_slice(&payload_len_u32.to_le_bytes());
                rec.extend_from_slice(&payload);
                self.ledger
                    .append_contingency(now_secs, now_secs, &rec)
                    .map_err(|e| (-32012, e.to_string()))?;
                self.halt_latch
                    .latch_governance_halt_persisted(now_secs, &self.ledger, &self.metrics)
                    .map_err(|e| (-32012, e.to_string()))?;
                if self.seen_sentinel_overflow_digests.len() >= 4096 {
                    let _ = self.seen_sentinel_overflow_digests.pop_first();
                }
                self.seen_sentinel_overflow_digests.insert(sig_dig);
                return Ok(format!(
                    "{{\"accepted\":false,\"enqueued\":false,\"overflow_quarantined\":true,\"halt_latched\":{},\"queue_len\":{},\"dtn_pop_seq\":\"{}\"}}",
                    self.halt_latch.is_latched(),
                    self.dispatcher.queue_len(),
                    self.dtn_pop_seq
                ));
            }
            Err(HostError::MalformedSignature) => {
                return Err((-32003, "malformed signature".to_string()));
            }
            Err(e) => return Err((-32012, e.to_string())),
        };
        if outcome.state_mutated {
            let priority_tag: u8 = match priority {
                BundlePriority::Routine => 0,
                BundlePriority::DiscretionaryUrgent => 1,
                BundlePriority::PhysicalSentinel => 2,
            };
            let payload_len_u32 = u32::try_from(payload.len())
                .map_err(|_| (-32602, "payload length overflow".to_string()))?;
            let mut rec = Vec::with_capacity(DOMAIN_DAEMON_DTN_ENQUEUE_V1.len() + 157 + payload.len());
            rec.extend_from_slice(DOMAIN_DAEMON_DTN_ENQUEUE_V1);
            rec.extend_from_slice(&self.custodian_pk);
            rec.extend_from_slice(&issuer);
            rec.push(priority_tag);
            rec.extend_from_slice(&e_t.to_le_bytes());
            rec.extend_from_slice(&expiry_epoch.to_le_bytes());
            rec.extend_from_slice(&now_secs.to_le_bytes());
            rec.extend_from_slice(&issuer_sig);
            rec.extend_from_slice(&payload_len_u32.to_le_bytes());
            rec.extend_from_slice(&payload);
            self.ledger
                .append_contingency(now_secs, now_secs, &rec)
                .map_err(|e| (-32012, e.to_string()))?;
        }
        Ok(format!(
            "{{\"accepted\":{},\"enqueued\":{},\"queue_len\":{},\"dtn_pop_seq\":\"{}\"}}",
            outcome.cued,
            outcome.enqueued,
            self.dispatcher.queue_len(),
            self.dtn_pop_seq
        ))
    }

    fn handle_dtn_pop(
        &mut self,
        params: &BTreeMap<String, JsonVal>,
    ) -> Result<String, (i32, String)> {
        let oversight_pk = req_hex::<32>(params, "oversight_pk")?;
        let oversight_sig = req_hex::<64>(params, "oversight_sig")?;
        if !self.is_authorized_dtn_oversight(&oversight_pk) {
            return Err((
                -32003,
                "unauthorized or custodian-overlapping oversight_pk rejected for dtn_pop"
                    .to_string(),
            ));
        }
        let claimed_now = if params.contains_key("now_secs") {
            Some(req_u64(params, "now_secs")?)
        } else {
            None
        };
        let now_secs = self.resolve_host_now(claimed_now, -32012)?;
        let next_pop_seq = self.dtn_pop_seq.saturating_add(1);
        let msg =
            Self::dtn_pop_signing_payload(&self.custodian_pk, &oversight_pk, next_pop_seq, now_secs);
        let vk = VerifyingKey::from_bytes(&oversight_pk)
            .map_err(|_| (-32003, "malformed oversight verifying key".to_string()))?;
        vk.verify_strict(&msg, &Signature::from_bytes(&oversight_sig))
            .map_err(|_| (-32003, "invalid oversight_sig for dtn_pop".to_string()))?;
        let _ = self.dispatcher.advance_trusted_clock(now_secs);
        match self.dispatcher.pop_ready(now_secs) {
            Some(bundle) => {
                let mut rec = Vec::with_capacity(msg.len() + 64);
                rec.extend_from_slice(&msg);
                rec.extend_from_slice(&oversight_sig);
                self.ledger
                    .append_contingency(now_secs, now_secs, &rec)
                    .map_err(|e| (-32012, e.to_string()))?;
                self.dtn_pop_seq = next_pop_seq;
                let p = match bundle.priority {
                    BundlePriority::Routine => "Routine",
                    BundlePriority::DiscretionaryUrgent => "DiscretionaryUrgent",
                    BundlePriority::PhysicalSentinel => "PhysicalSentinel",
                };
                Ok(format!(
                    "{{\"priority\":\"{p}\",\"payload_hex\":\"{}\",\"expiry_epoch\":\"{}\",\"dtn_pop_seq\":\"{next_pop_seq}\"}}",
                    encode_hex(&bundle.payload),
                    bundle.expiry_epoch
                ))
            }
            None => Ok("null".to_string()),
        }
    }

    fn handle_novelty_submit(
        &mut self,
        params: &BTreeMap<String, JsonVal>,
    ) -> Result<String, (i32, String)> {
        let track = req_str(params, "track")?.to_string();
        let signer_pk = req_hex::<32>(params, "signer_pk")?;
        let payload = req_str(params, "payload_utf8")?.as_bytes().to_vec();
        let sig = req_hex::<64>(params, "signature")?;
        let claimed_now = if params.contains_key("now_secs") {
            Some(req_u64(params, "now_secs")?)
        } else {
            None
        };
        let host_now = self.resolve_host_now(claimed_now, -32012)?;
        let gate = self
            .novelty_gate
            .as_mut()
            .ok_or((-32012, "NoveltyIntakeGate not configured on daemon".to_string()))?;
        let adm = match track.as_str() {
            "discretionary" => {
                gate.submit_discretionary(signer_pk, payload, host_now, &sig, &self.ledger)
            }
            "worker_imminent" => {
                gate.submit_worker_imminent(signer_pk, payload, host_now, &sig, &self.ledger)
            }
            "watchdog_clock" => gate.submit_watchdog_clock_alert(
                signer_pk,
                payload,
                host_now,
                &sig,
                &self.ledger,
                &mut self.halt_latch,
                &self.metrics,
            ),
            other => return Err((-32602, format!("unknown novelty track {other}"))),
        }
        .map_err(|e| match e {
            HostError::MalformedSignature => (-32003, e.to_string()),
            _ => (-32012, e.to_string()),
        })?;
        let adm_str = match adm {
            NoveltyAdmission::AdmittedOffConsole => "AdmittedOffConsole",
            NoveltyAdmission::ImmediateImminenceRelay => "ImmediateImminenceRelay",
            NoveltyAdmission::RateLimited => "RateLimited",
            NoveltyAdmission::CredentialQuarantined => "CredentialQuarantined",
            NoveltyAdmission::DuplicateSuppressed => "DuplicateSuppressed",
            NoveltyAdmission::OverflowQuarantine => "OverflowQuarantine",
        };
        let next_clk = gate
            .next_clock_alert_seq()
            .map_or_else(|| "null".to_string(), |s| format!("\"{s}\""));
        let next_imm = gate
            .next_immediate_seq()
            .map_or_else(|| "null".to_string(), |s| format!("\"{s}\""));
        let next_pen = gate
            .next_pending_seq()
            .map_or_else(|| "null".to_string(), |s| format!("\"{s}\""));
        let next_imm_ovf = gate
            .next_imminent_overflow_seq()
            .map_or_else(|| "null".to_string(), |s| format!("\"{s}\""));
        let next_disc_ovf = gate
            .next_discretionary_overflow_seq()
            .map_or_else(|| "null".to_string(), |s| format!("\"{s}\""));
        Ok(format!(
            "{{\"admission\":\"{adm_str}\",\"clock_alert_len\":{},\"immediate_len\":{},\"pending_len\":{},\"overflow_escalation_active\":{},\"discretionary_overflow_throttle_active\":{},\"next_clock_alert_seq\":{next_clk},\"next_immediate_seq\":{next_imm},\"next_pending_seq\":{next_pen},\"next_imminent_overflow_seq\":{next_imm_ovf},\"next_discretionary_overflow_seq\":{next_disc_ovf}}}",
            gate.clock_alert_len(),
            gate.immediate_len(),
            gate.pending_len(),
            gate.overflow_escalation_active(),
            gate.discretionary_overflow_throttle_active()
        ))
    }

    fn handle_novelty_pop(
        &mut self,
        params: &BTreeMap<String, JsonVal>,
    ) -> Result<String, (i32, String)> {
        let track = req_str(params, "track")?.to_string();
        let claimed_now = if params.contains_key("now_secs") {
            Some(req_u64(params, "now_secs")?)
        } else {
            None
        };
        let host_now = self.resolve_host_now(claimed_now, -32012)?;
        let s3_sig = req_hex::<64>(params, "s3_star_sig")?;
        let gate = self
            .novelty_gate
            .as_mut()
            .ok_or((-32012, "NoveltyIntakeGate not configured on daemon".to_string()))?;
        let popped: Option<Vec<u8>> = match track.as_str() {
            "clock_alert" => {
                if let Some((_, _, bytes)) = gate
                    .pop_rehydrated_clock_alert_persisted(host_now, &s3_sig, &self.ledger)
                    .map_err(|e| (-32012, e.to_string()))?
                {
                    Some(bytes)
                } else if let Some(bytes) = gate
                    .pop_clock_alert_persisted(host_now, &s3_sig, &self.ledger)
                    .map_err(|e| (-32012, e.to_string()))?
                {
                    Some(bytes)
                } else {
                    let _ = gate
                        .verify_novelty_consume_sig(0, 0, host_now, &s3_sig)
                        .map_err(|e| (-32012, e.to_string()))?;
                    None
                }
            }
            "immediate" => {
                if let Some((_, _, bytes)) = gate
                    .pop_rehydrated_clock_alert_persisted(host_now, &s3_sig, &self.ledger)
                    .map_err(|e| (-32012, e.to_string()))?
                {
                    Some(bytes)
                } else if let Some(bytes) = gate
                    .pop_clock_alert_persisted(host_now, &s3_sig, &self.ledger)
                    .map_err(|e| (-32012, e.to_string()))?
                {
                    Some(bytes)
                } else if let Some((_, _, bytes)) = gate
                    .pop_rehydrated_immediate_persisted(host_now, &s3_sig, &self.ledger)
                    .map_err(|e| (-32012, e.to_string()))?
                {
                    Some(bytes)
                } else if let Some(bytes) = gate
                    .pop_immediate_persisted(host_now, &s3_sig, &self.ledger)
                    .map_err(|e| (-32012, e.to_string()))?
                {
                    Some(bytes)
                } else {
                    let _ = gate
                        .verify_novelty_consume_sig(1, 0, host_now, &s3_sig)
                        .map_err(|e| (-32012, e.to_string()))?;
                    None
                }
            }
            "pending" => {
                if let Some((_, _, bytes)) = gate
                    .pop_rehydrated_pending_persisted(host_now, &s3_sig, &self.ledger)
                    .map_err(|e| (-32012, e.to_string()))?
                {
                    Some(bytes)
                } else if let Some(bytes) = gate
                    .pop_next_persisted(host_now, &s3_sig, &self.ledger)
                    .map_err(|e| (-32012, e.to_string()))?
                {
                    Some(bytes)
                } else {
                    let _ = gate
                        .verify_novelty_consume_sig(2, 0, host_now, &s3_sig)
                        .map_err(|e| (-32012, e.to_string()))?;
                    None
                }
            }
            "overflow_spill" => {
                if let Some((_, _, bytes)) = gate
                    .pop_rehydrated_imminent_overflow(host_now, &s3_sig, &self.ledger)
                    .map_err(|e| (-32012, e.to_string()))?
                {
                    Some(bytes)
                } else if let Some(bytes) = gate
                    .pop_overflow_spill(host_now, &s3_sig, &self.ledger)
                    .map_err(|e| (-32012, e.to_string()))?
                {
                    Some(bytes)
                } else if let Some((_, _, bytes)) = gate
                    .pop_sealed_imminent_overflow(host_now, &s3_sig, &self.ledger)
                    .map_err(|e| (-32012, e.to_string()))?
                {
                    Some(bytes)
                } else {
                    let _ = gate
                        .verify_overflow_inspect_sig(true, 0, host_now, &s3_sig)
                        .map_err(|e| (-32012, e.to_string()))?;
                    None
                }
            }
            "sealed_imminent_overflow" => {
                if let Some((_, _, bytes)) = gate
                    .pop_rehydrated_imminent_overflow(host_now, &s3_sig, &self.ledger)
                    .map_err(|e| (-32012, e.to_string()))?
                {
                    Some(bytes)
                } else if let Some((_, _, bytes)) = gate
                    .pop_sealed_imminent_overflow(host_now, &s3_sig, &self.ledger)
                    .map_err(|e| (-32012, e.to_string()))?
                {
                    Some(bytes)
                } else {
                    let _ = gate
                        .verify_overflow_inspect_sig(true, 0, host_now, &s3_sig)
                        .map_err(|e| (-32012, e.to_string()))?;
                    None
                }
            }
            "sealed_discretionary_overflow" => {
                if let Some((_, _, bytes)) = gate
                    .pop_rehydrated_discretionary_overflow(host_now, &s3_sig, &self.ledger)
                    .map_err(|e| (-32012, e.to_string()))?
                {
                    Some(bytes)
                } else if let Some((_, _, bytes)) = gate
                    .pop_sealed_discretionary_overflow(host_now, &s3_sig, &self.ledger)
                    .map_err(|e| (-32012, e.to_string()))?
                {
                    Some(bytes)
                } else {
                    let _ = gate
                        .verify_overflow_inspect_sig(false, 0, host_now, &s3_sig)
                        .map_err(|e| (-32012, e.to_string()))?;
                    None
                }
            }
            other => return Err((-32602, format!("unknown novelty pop track {other}"))),
        };
        match popped {
            Some(bytes) => Ok(format!("{{\"payload_hex\":\"{}\"}}", encode_hex(&bytes))),
            None => Ok("null".to_string()),
        }
    }

    fn handle_novelty_clear(
        &mut self,
        params: &BTreeMap<String, JsonVal>,
    ) -> Result<String, (i32, String)> {
        let kind = req_str(params, "kind")?.to_string();
        let audit_digest = req_hex::<32>(params, "audit_digest")?;
        let s3_star_sig = req_hex::<64>(params, "s3_star_sig")?;
        let claimed_now = if params.contains_key("now_secs") {
            Some(req_u64(params, "now_secs")?)
        } else {
            None
        };
        let host_now = self.resolve_host_now(claimed_now, -32012)?;
        let gate = self
            .novelty_gate
            .as_mut()
            .ok_or((-32012, "NoveltyIntakeGate not configured on daemon".to_string()))?;
        let cleared = match kind.as_str() {
            "quarantine" => {
                let issuer = req_hex::<32>(params, "issuer")?;
                gate.clear_issuer_quarantine_persisted(
                    &issuer,
                    &audit_digest,
                    host_now,
                    &s3_star_sig,
                    &self.ledger,
                )
            }
            "imminent_overflow" => gate.clear_overflow_escalation_persisted(
                &audit_digest,
                host_now,
                &s3_star_sig,
                &self.ledger,
            ),
            "discretionary_overflow" => gate.clear_discretionary_overflow_throttle_persisted(
                &audit_digest,
                host_now,
                &s3_star_sig,
                &self.ledger,
            ),
            other => return Err((-32602, format!("unknown novelty clear kind {other}"))),
        }
        .map_err(|e| match e {
            HostError::MalformedSignature => (-32003, e.to_string()),
            _ => (-32012, e.to_string()),
        })?;
        Ok(format!("{{\"cleared\":{cleared}}}"))
    }

    fn handle_record_basin_receipt(
        &mut self,
        params: &BTreeMap<String, JsonVal>,
    ) -> Result<String, (i32, String)> {
        let input = BasinAttestationInput {
            receipt_id: req_hex::<32>(params, "receipt_id")?,
            step_seq: req_u64(params, "step_seq")?,
            issuer_pk: req_hex::<32>(params, "issuer_pk")?,
            fpic_granted: req_bool(params, "fpic_granted")?,
            delta_status_zero: req_bool(params, "delta_status_zero")?,
            envelope_digest: req_hex::<32>(params, "envelope_digest")?,
            valid_ts: req_u64(params, "valid_ts")?,
            tx_ts: req_u64(params, "tx_ts")?,
            expires_at_ts: req_u64(params, "expires_at_ts")?,
            theta_basin_millionths: req_i64(params, "theta_basin_millionths")?,
            issuer_sig: req_hex::<64>(params, "issuer_sig")?,
        };
        let rec = VerifiedStateBuilder::verify_and_record_basin_receipt(
            &self.ledger,
            &self.custodian_pk,
            &self.attested_community_issuers,
            &input,
        )
        .map_err(|e| (-32003, e.to_string()))?;
        Ok(format!(
            "{{\"receipt_id\":\"{}\",\"seal_hash\":\"{}\"}}",
            encode_hex(&rec.receipt_id),
            encode_hex(&rec.seal_hash)
        ))
    }

    fn handle_submit_contestation(
        &mut self,
        params: &BTreeMap<String, JsonVal>,
    ) -> Result<String, (i32, String)> {
        let statement_str = req_str(params, "statement")?;
        if statement_str.len() > MAX_DAEMON_DTN_PAYLOAD_BYTES {
            return Err((
                -32602,
                "contestation statement exceeds MAX_DAEMON_DTN_PAYLOAD_BYTES".to_string(),
            ));
        }
        let target_seal_hash = req_hex::<32>(params, "target_seal_hash")?;
        if target_seal_hash == [0_u8; 32] {
            return Err((
                -32003,
                "contestation target_seal_hash must not be all-zero".to_string(),
            ));
        }
        let claimed_now = if params.contains_key("now_secs") {
            Some(req_u64(params, "now_secs")?)
        } else {
            None
        };
        let host_now = self.resolve_host_now(claimed_now, -32012)?;
        let rec = ContestationRecord {
            issuer_pk: req_hex::<32>(params, "issuer_pk")?,
            epoch: req_u64(params, "epoch")?,
            target_seal_hash,
            delta_status_zero: req_bool(params, "delta_status_zero")?,
            statement: statement_str.as_bytes().to_vec(),
            signature: req_hex::<64>(params, "signature")?,
        };
        rec.verify_non_self(&self.custodian_pk)
            .map_err(|e| (-32003, e.to_string()))?;
        let issuer_allowed = self.attested_issuers.contains(&rec.issuer_pk)
            || self.attested_community_issuers.contains(&rec.issuer_pk)
            || self.attested_watchdogs.contains(&rec.issuer_pk)
            || self.attested_external_forums.contains(&rec.issuer_pk);
        if !issuer_allowed {
            return Err((
                -32003,
                "contestation issuer_pk is not an active attested observer identity".to_string(),
            ));
        }
        if self.contestation_counts_by_issuer_sec.len() >= 4096 {
            let cutoff = host_now.saturating_sub(60);
            self.contestation_counts_by_issuer_sec
                .retain(|&(sec, _), _| sec >= cutoff);
            if self.contestation_counts_by_issuer_sec.len() >= 4096 {
                let oldest_sec = self
                    .contestation_counts_by_issuer_sec
                    .first_key_value()
                    .map(|(&(sec, _), _)| sec);
                if oldest_sec.is_some_and(|sec| sec < host_now) {
                    let _ = self.contestation_counts_by_issuer_sec.pop_first();
                } else {
                    return Err((
                        -32012,
                        "active-second contestation rate-limit tracker saturated".to_string(),
                    ));
                }
            }
        }
        let next_count = self
            .contestation_counts_by_issuer_sec
            .get(&(host_now, rec.issuer_pk))
            .copied()
            .unwrap_or(0)
            .saturating_add(1);
        if next_count > 4 {
            return Err((
                -32012,
                "per-issuer contestation rate limit exceeded (>4/s)".to_string(),
            ));
        }
        self.contestation_counts_by_issuer_sec
            .insert((host_now, rec.issuer_pk), next_count);
        let persisted = self
            .ledger
            .append_contestation(&ContestationLogInput {
                issuer_pk: rec.issuer_pk,
                epoch: rec.epoch,
                target_seal_hash: rec.target_seal_hash,
                delta_status_zero: rec.delta_status_zero,
                statement: rec.statement,
                signature: rec.signature,
            })
            .map_err(|e| (-32003, e.to_string()))?;
        let content_sha = persisted
            .content_sha256()
            .map_err(|e| (-32003, e.to_string()))?;
        Ok(format!(
            "{{\"verified\":true,\"delta_status_zero\":true,\"seq\":{},\"seal_hash\":\"{}\",\"content_sha256\":\"{}\"}}",
            persisted.seq,
            encode_hex(&persisted.seal_hash),
            encode_hex(&content_sha)
        ))
    }

    fn handle_pack_level1_cue(
        &mut self,
        params: &BTreeMap<String, JsonVal>,
    ) -> Result<String, (i32, String)> {
        let claimed_now = if params.contains_key("now_secs") {
            Some(req_u64(params, "now_secs")?)
        } else {
            None
        };
        let host_now = self.resolve_host_now(claimed_now, -32012)?;
        if params.contains_key("cues_per_sec") {
            let cues_per_sec = u32::try_from(req_u64(params, "cues_per_sec")?)
                .map_err(|_| (-32602, "cues_per_sec overflow".to_string()))?;
            if !Level1Cue::within_throughput_ceiling(cues_per_sec) {
                return Err((-32012, "exceeds 10 bits/s human deliberation ceiling".to_string()));
            }
        }
        if !Self::try_consume_cue_from_map(&mut self.pack_cue_counts_by_sec, host_now, false) {
            return Err((
                -32012,
                "server-side 10 bits/s human deliberation ceiling exceeded".to_string(),
            ));
        }
        let regime = match req_u64(params, "regime_tag")? {
            0 => RegimeTag::BufferedAction,
            1 => RegimeTag::ReversibleFractionalProbe,
            2 => RegimeTag::InwardAction,
            3 => RegimeTag::Quarantine,
            4 => RegimeTag::AlgedonicHalt,
            5 => RegimeTag::NoAction,
            _ => return Err((-32602, "regime_tag must be 0..=5".to_string())),
        };
        let binding_axis = match req_u64(params, "binding_axis_tag")? {
            0 => BindingAxisTag::None,
            1 => BindingAxisTag::Epistemic,
            2 => BindingAxisTag::Vital,
            3 => BindingAxisTag::Governance,
            _ => return Err((-32602, "binding_axis_tag must be 0..=3".to_string())),
        };
        let codd_status = match req_u64(params, "codd_status_tag")? {
            0 => CoddStatusTag::Known,
            1 => CoddStatusTag::ApplicableUnknown,
            2 => CoddStatusTag::Inapplicable,
            3 => CoddStatusTag::NotAskable,
            _ => return Err((-32602, "codd_status_tag must be 0..=3".to_string())),
        };
        let packed = Level1Cue {
            regime,
            binding_axis,
            algedonic: req_bool(params, "algedonic")?,
            codd_status,
        }
        .pack();
        Ok(format!("{{\"packed_byte\":{packed}}}"))
    }

    fn handle_diagnose_off_path(
        &mut self,
        params: &BTreeMap<String, JsonVal>,
    ) -> Result<String, (i32, String)> {
        let triples = req_arr(params, "triples")?;
        if triples.len() > 1024 {
            return Err((-32602, "triples exceeds 1024".to_string()));
        }
        let mut fold = DiagnosisFold::new();
        for item in triples {
            let JsonVal::Object(o) = item else {
                return Err((-32602, "triple must be object".to_string()));
            };
            let absorbed = req_bool(o, "absorbed")?;
            let reading = StepReading {
                s_epi: to_score(req_i64(o, "s_epi")?)?,
                s_vital: to_score(req_i64(o, "s_vital")?)?,
                s_gov: to_score(req_i64(o, "s_gov")?)?,
                theta_basin: to_score(req_i64(o, "theta_basin")?)?,
                absorbed,
                reserve: req_i64(o, "reserve")?,
            };
            fold.push(reading);
        }
        let diag = fold.finish();
        let audit = RetrospectiveAudit::from_diagnosis(&diag);
        let axis_code = match audit.binding_axis() {
            None => 0_u8,
            Some(stoch_core::Axis::Epistemic) => 1_u8,
            Some(stoch_core::Axis::Vital) => 2_u8,
            Some(stoch_core::Axis::Governance) => 3_u8,
        };
        let theta_wire = match audit.theta_basin() {
            Score::Present(v) => v,
            Score::Missing => -1,
        };
        Ok(format!(
            "{{\"binding_axis\":{axis_code},\"absorbed\":{},\"theta_basin\":{theta_wire},\"ex_post_only\":true}}",
            audit.is_absorbed()
        ))
    }

    fn parse_tsa_and_sigs(
        params: &BTreeMap<String, JsonVal>,
        sigs_field: &str,
    ) -> Result<VaultTsaAndSigs, (i32, String)> {
        let Some(JsonVal::Object(tobj)) = params.get("tsa_anchor") else {
            return Err((-32602, "missing tsa_anchor object".to_string()));
        };
        let tsa_anchor = ExternalTimestampAnchor {
            tsa_pk: req_hex::<32>(tobj, "tsa_pk")?,
            anchored_digest: req_hex::<32>(tobj, "anchored_digest")?,
            tsa_ts: req_u64(tobj, "tsa_ts")?,
            tsa_sig: req_hex::<64>(tobj, "tsa_sig")?,
        };
        let arr = req_arr(params, sigs_field)?;
        let mut sigs = Vec::with_capacity(arr.len());
        for item in arr {
            let JsonVal::Object(sobj) = item else {
                return Err((-32602, "custodian signature entry must be object".to_string()));
            };
            sigs.push((
                req_hex::<32>(sobj, "signer_pk")?,
                req_hex::<64>(sobj, "sig")?,
            ));
        }
        Ok((tsa_anchor, sigs))
    }

    fn handle_vault_anchor_checkpoint(
        &mut self,
        params: &BTreeMap<String, JsonVal>,
    ) -> Result<String, (i32, String)> {
        let checkpoint_seq = req_u64(params, "checkpoint_seq")?;
        let control_total_sealed = req_u64(params, "control_total_sealed")?;
        let control_tip_sha256 = req_hex::<32>(params, "control_tip_sha256")?;
        let contingency_total_sealed = req_u64(params, "contingency_total_sealed")?;
        let contingency_tip_sha256 = req_hex::<32>(params, "contingency_tip_sha256")?;
        let contestation_total = req_u64(params, "contestation_total")?;
        let contestation_tip_sha256 = req_hex::<32>(params, "contestation_tip_sha256")?;
        let (tsa_anchor, custodian_sigs) = Self::parse_tsa_and_sigs(params, "custodian_sigs")?;
        let anchor = self
            .vault_anchor
            .as_mut()
            .ok_or((-32003, "TemporalVaultAnchor not configured on daemon".to_string()))?;
        let cp = MultiCustodyCheckpoint {
            custodian_pk: self.custodian_pk,
            checkpoint_seq,
            control_total_sealed,
            control_tip_sha256,
            contingency_total_sealed,
            contingency_tip_sha256,
            contestation_total,
            contestation_tip_sha256,
            tsa_anchor,
            custodian_sigs,
        };
        anchor
            .anchor_checkpoint_persisted(cp, &self.ledger)
            .map_err(|e| (-32003, e.to_string()))?;
        Ok(format!(
            "{{\"anchored\":true,\"checkpoint_seq\":\"{}\",\"checkpoints_anchored\":{}}}",
            anchor.last_checkpoint_seq(),
            anchor.checkpoints_anchored()
        ))
    }

    fn handle_vault_verify_receipt(
        &mut self,
        params: &BTreeMap<String, JsonVal>,
    ) -> Result<String, (i32, String)> {
        let worker_pk = req_hex::<32>(params, "worker_pk")?;
        let record_kind_u64 = req_u64(params, "record_kind")?;
        let record_kind =
            u8::try_from(record_kind_u64).map_err(|_| (-32602, "record_kind overflow".to_string()))?;
        let record_seq = req_u64(params, "record_seq")?;
        let valid_ts = req_u64(params, "valid_ts")?;
        let tx_ts = req_u64(params, "tx_ts")?;
        let content_sha256 = req_hex::<32>(params, "content_sha256")?;
        let (tsa_anchor, external_countersigs) =
            Self::parse_tsa_and_sigs(params, "external_countersigs")?;
        let anchor = self
            .vault_anchor
            .as_ref()
            .ok_or((-32003, "TemporalVaultAnchor not configured on daemon".to_string()))?;
        let receipt = WorkerCountersignedReceipt {
            custodian_pk: self.custodian_pk,
            worker_pk,
            record_kind,
            record_seq,
            valid_ts,
            tx_ts,
            content_sha256,
            tsa_anchor,
            external_countersigs,
        };
        receipt
            .verify_present_in_ledger(anchor.policy(), &self.ledger)
            .map_err(|e| (-32003, e.to_string()))?;
        Ok("{\"verified_offline\":true,\"present_in_ledger\":true}".to_string())
    }

    fn parse_hex32_set(
        params: &BTreeMap<String, JsonVal>,
        field: &str,
        required: bool,
    ) -> Result<BTreeSet<[u8; 32]>, (i32, String)> {
        let Some(val) = params.get(field) else {
            if required {
                return Err((-32602, format!("missing array field {field}")));
            }
            return Ok(BTreeSet::new());
        };
        let JsonVal::Array(arr) = val else {
            return Err((-32602, format!("field {field} must be array")));
        };
        let mut out = BTreeSet::new();
        for item in arr {
            let JsonVal::Str(s) = item else {
                return Err((-32602, format!("array {field} items must be hex strings")));
            };
            out.insert(decode_hex::<32>(s)?);
        }
        Ok(out)
    }

    fn handle_novelty_rotate_keys(
        &mut self,
        params: &BTreeMap<String, JsonVal>,
    ) -> Result<String, (i32, String)> {
        let era_seq = req_u64(params, "era_seq")?;
        let active_workers = Self::parse_hex32_set(params, "active_workers", true)?;
        let active_watchdogs = Self::parse_hex32_set(params, "active_watchdogs", true)?;
        let retired_workers = Self::parse_hex32_set(params, "retired_workers", false)?;
        let retired_watchdogs = Self::parse_hex32_set(params, "retired_watchdogs", false)?;
        let claimed_now = if params.contains_key("now_secs") {
            Some(req_u64(params, "now_secs")?)
        } else {
            None
        };
        let host_now = self.resolve_host_now(claimed_now, -32012)?;
        let s3_star_sig = req_hex::<64>(params, "s3_star_sig")?;
        let cap = active_watchdogs.len().saturating_sub(1).max(1);
        let gate = self
            .novelty_gate
            .as_mut()
            .ok_or((-32012, "NoveltyIntakeGate not configured on daemon".to_string()))?;
        gate.rotate_keys_persisted(
            era_seq,
            active_workers.clone(),
            active_watchdogs.clone(),
            retired_workers,
            retired_watchdogs,
            host_now,
            &s3_star_sig,
            &self.ledger,
        )
        .map_err(|e| (-32012, e.to_string()))?;
        gate.set_clock_alert_cap(cap)
            .map_err(|e| (-32012, e.to_string()))?;
        self.attested_issuers = active_workers;
        self.attested_watchdogs = active_watchdogs;
        let _ = self
            .rehydrate_dispatcher_from_ledger()
            .map_err(|e| (-32012, e.to_string()))?;
        Ok(format!("{{\"rotated\":true,\"era_seq\":\"{era_seq}\"}}"))
    }

    fn handle_halt_release(
        &mut self,
        params: &BTreeMap<String, JsonVal>,
    ) -> Result<String, (i32, String)> {
        let claimed_now = if params.contains_key("release_epoch") {
            Some(req_u64(params, "release_epoch")?)
        } else {
            None
        };
        let release_epoch = self.resolve_host_now(claimed_now, -32003)?;
        let verification_digest = req_hex::<32>(params, "verification_digest")?;
        let technical_sig = req_hex::<64>(params, "technical_sig")?;
        let collegiate_sig = req_hex::<64>(params, "collegiate_sig")?;
        self.halt_latch
            .release_persisted(
                release_epoch,
                &verification_digest,
                &technical_sig,
                &collegiate_sig,
                &self.ledger,
            )
            .map_err(|e| (-32003, e.to_string()))?;
        Ok(format!(
            "{{\"released\":true,\"release_seq\":\"{}\",\"latched\":{}}}",
            self.halt_latch.release_seq(),
            self.halt_latch.is_latched()
        ))
    }

    fn handle_halt_rotate_certifiers(
        &mut self,
        params: &BTreeMap<String, JsonVal>,
    ) -> Result<String, (i32, String)> {
        let next_tech = req_hex::<32>(params, "next_technical_verifier_pk")?;
        let next_coll = req_hex::<32>(params, "next_collegiate_certifier_pk")?;
        let next_firewall = req_hex::<32>(params, "next_fee_firewall_digest")?;
        let claimed_now = if params.contains_key("rotation_epoch") {
            Some(req_u64(params, "rotation_epoch")?)
        } else {
            None
        };
        let rotation_epoch = self.resolve_host_now(claimed_now, -32003)?;
        let technical_sig = req_hex::<64>(params, "technical_sig")?;
        let collegiate_sig = req_hex::<64>(params, "collegiate_sig")?;
        if next_tech == self.group_vk || next_coll == self.group_vk {
            return Err((
                -32003,
                "rotated certifier keys must stay distinct from group_vk".to_string(),
            ));
        }
        self.halt_latch
            .rotate_certifiers_persisted(
                next_tech,
                next_coll,
                next_firewall,
                rotation_epoch,
                &technical_sig,
                &collegiate_sig,
                &self.ledger,
            )
            .map_err(|e| (-32003, e.to_string()))?;
        if let Some(ref mut care) = self.allostatic_care {
            care.sync_verifier_from_ledger(&self.ledger)
                .map_err(|e| (-32003, e.to_string()))?;
        }
        Ok(format!(
            "{{\"rotated\":true,\"certifier_epoch\":\"{}\",\"technical_verifier_pk\":\"{}\",\"collegiate_certifier_pk\":\"{}\"}}",
            self.halt_latch.certifier_epoch(),
            encode_hex(&self.halt_latch.technical_verifier_pk()),
            encode_hex(&self.halt_latch.collegiate_certifier_pk()),
        ))
    }

    fn handle_allostatic_care_step(
        &mut self,
        params: &BTreeMap<String, JsonVal>,
    ) -> Result<String, (i32, String)> {
        let action = req_str(params, "action")?;
        let units = req_u64(params, "units")?;
        let claimed_now = if params.contains_key("now_secs") {
            Some(req_u64(params, "now_secs")?)
        } else {
            None
        };
        let host_now = self.resolve_host_now(claimed_now, -32012)?;
        let care = self
            .allostatic_care
            .as_mut()
            .ok_or((-32012, "AllostaticCareLedger not configured on daemon".to_string()))?;
        let breached = match action {
            "wear" => care
                .record_shift_wear_persisted(&self.custodian_pk, units, host_now, &self.ledger)
                .map_err(|e| (-32012, e.to_string()))?,
            "recovery" => {
                let verifier_pk = req_hex::<32>(params, "verifier_pk")?;
                let verifier_sig = req_hex::<64>(params, "verifier_sig")?;
                if params.contains_key("recovery_seq") {
                    let claimed_seq = req_u64(params, "recovery_seq")?;
                    if claimed_seq != care.recovery_seq().saturating_add(1) {
                        return Err((
                            -32012,
                            "allostatic recovery_seq does not match expected monotonic sequence"
                                .to_string(),
                        ));
                    }
                }
                care.record_rest_recovery_persisted(
                    &self.custodian_pk,
                    &verifier_pk,
                    units,
                    host_now,
                    &verifier_sig,
                    &self.ledger,
                )
                .map_err(|e| (-32012, e.to_string()))?
            }
            other => return Err((-32602, format!("unknown allostatic action {other}"))),
        };
        Ok(format!(
            "{{\"vital_floor_breached\":{breached},\"w_allostatic\":\"{}\",\"s_vital_care\":\"{}\",\"recovery_seq\":\"{}\"}}",
            care.w_allostatic(),
            care.s_vital_care(),
            care.recovery_seq()
        ))
    }

    fn handle_waiver_register(
        &mut self,
        params: &BTreeMap<String, JsonVal>,
    ) -> Result<String, (i32, String)> {
        let lease_id = req_hex::<32>(params, "lease_id")?;
        let issued_epoch = req_u64(params, "issued_epoch")?;
        let sunset_epoch = req_u64(params, "sunset_epoch")?;
        let max_renewals_u64 = req_u64(params, "max_renewals")?;
        let max_renewals = u8::try_from(max_renewals_u64)
            .map_err(|_| (-32602, "max_renewals exceeds u8::MAX".to_string()))?;
        let reversible_non_halt_constraint = req_bool(params, "reversible_non_halt_constraint")?;
        let perimeter_id = req_hex::<32>(params, "perimeter_id")?;
        let external_forum_pk = req_hex::<32>(params, "external_forum_pk")?;
        let external_forum_sig = req_hex::<64>(params, "external_forum_sig")?;
        let claimed_now = if params.contains_key("now_secs") {
            Some(req_u64(params, "now_secs")?)
        } else {
            None
        };
        let host_now = self.resolve_host_now(claimed_now, -32003)?;
        let lease = EmergencyLease::new_attested(
            lease_id,
            issued_epoch,
            sunset_epoch,
            max_renewals,
            reversible_non_halt_constraint,
            perimeter_id,
            self.custodian_pk,
            external_forum_pk,
            &external_forum_sig,
        )
        .map_err(|e| (-32003, e.to_string()))?;
        let waiver = self
            .waiver_ledger
            .as_mut()
            .ok_or((-32003, "WaiverPerimeterLedger not configured on daemon".to_string()))?;
        waiver
            .register_lease(
                perimeter_id,
                &lease,
                &self.ledger,
                &mut self.halt_latch,
                host_now,
                &self.metrics,
            )
            .map_err(|e| (-32003, e.to_string()))?;
        Ok(format!(
            "{{\"registered\":true,\"lease_id\":\"{}\"}}",
            encode_hex(&lease_id)
        ))
    }

    fn handle_waiver_renew(
        &mut self,
        params: &BTreeMap<String, JsonVal>,
    ) -> Result<String, (i32, String)> {
        let perimeter_id = req_hex::<32>(params, "perimeter_id")?;
        let lease_id = req_hex::<32>(params, "lease_id")?;
        let new_sunset_epoch = req_u64(params, "new_sunset_epoch")?;
        let external_counter_sig = req_hex::<64>(params, "external_counter_sig")?;
        let claimed_now = if params.contains_key("now_secs") {
            Some(req_u64(params, "now_secs")?)
        } else {
            None
        };
        let host_now = self.resolve_host_now(claimed_now, -32003)?;
        let waiver = self
            .waiver_ledger
            .as_mut()
            .ok_or((-32003, "WaiverPerimeterLedger not configured on daemon".to_string()))?;
        let renewals_used = waiver
            .renew_lease_by_id(
                perimeter_id,
                lease_id,
                new_sunset_epoch,
                &external_counter_sig,
                &self.ledger,
                &mut self.halt_latch,
                host_now,
                &self.metrics,
            )
            .map_err(|e| (-32003, e.to_string()))?;
        Ok(format!(
            "{{\"renewed\":true,\"lease_id\":\"{}\",\"renewals_used\":{renewals_used},\"has_unreleased_breach\":{}}}",
            encode_hex(&lease_id),
            waiver.has_unreleased_breach()
        ))
    }

    fn handle_waiver_clear_breach(
        &mut self,
        params: &BTreeMap<String, JsonVal>,
    ) -> Result<String, (i32, String)> {
        let audit_digest = req_hex::<32>(params, "audit_digest")?;
        let external_forum_sig = req_hex::<64>(params, "external_forum_sig")?;
        let claimed_now = if params.contains_key("now_secs") {
            Some(req_u64(params, "now_secs")?)
        } else {
            None
        };
        let host_now = self.resolve_host_now(claimed_now, -32003)?;
        let waiver = self
            .waiver_ledger
            .as_mut()
            .ok_or((-32003, "WaiverPerimeterLedger not configured on daemon".to_string()))?;
        waiver
            .clear_breach_persisted(
                &self.halt_latch,
                &audit_digest,
                host_now,
                &external_forum_sig,
                &self.ledger,
            )
            .map_err(|e| (-32003, e.to_string()))?;
        Ok(format!(
            "{{\"cleared\":true,\"has_unreleased_breach\":{}}}",
            waiver.has_unreleased_breach()
        ))
    }

    fn handle_partition_record(
        &mut self,
        params: &BTreeMap<String, JsonVal>,
    ) -> Result<String, (i32, String)> {
        let group_id = req_hex::<32>(params, "group_id")?;
        let duration_epochs = req_u64(params, "duration_epochs")?;
        let claimed_now = if params.contains_key("now_secs") {
            Some(req_u64(params, "now_secs")?)
        } else {
            None
        };
        let host_now = self.resolve_host_now(claimed_now, -32012)?;
        let guard = self
            .partition_guard
            .as_mut()
            .ok_or((-32012, "PartitionDutyCycleGuard not configured on daemon".to_string()))?;
        let st = guard
            .record_uncorroborated_partition(group_id, duration_epochs, &self.ledger, host_now)
            .map_err(|e| (-32012, e.to_string()))?;
        Ok(format!(
            "{{\"stand_down_latched\":{},\"s3_star_audit_required\":{},\"witness_weight_zero\":{},\"stand_down_seq\":\"{}\"}}",
            st.stand_down_latched, st.s3_star_audit_required, st.witness_weight_zero, st.stand_down_seq
        ))
    }

    fn handle_partition_clear(
        &mut self,
        params: &BTreeMap<String, JsonVal>,
    ) -> Result<String, (i32, String)> {
        let stage = req_str(params, "stage")?;
        let group_id = req_hex::<32>(params, "group_id")?;
        let digest = req_hex::<32>(params, "digest")?;
        let signature = req_hex::<64>(params, "signature")?;
        let claimed_now = if params.contains_key("now_secs") {
            Some(req_u64(params, "now_secs")?)
        } else {
            None
        };
        let host_now = self.resolve_host_now(claimed_now, -32012)?;
        let guard = self
            .partition_guard
            .as_mut()
            .ok_or((-32012, "PartitionDutyCycleGuard not configured on daemon".to_string()))?;
        match stage {
            "corroborated" => guard
                .clear_with_corroborated_reconciliation(
                    group_id,
                    &digest,
                    host_now,
                    &signature,
                    &self.ledger,
                )
                .map_err(|e| (-32012, e.to_string()))?,
            "s3_star" => guard
                .clear_s3_star_audit(group_id, &digest, host_now, &signature, &self.ledger)
                .map_err(|e| (-32012, e.to_string()))?,
            other => return Err((-32602, format!("unknown partition clear stage {other}"))),
        }
        let st = guard.status(&group_id, host_now);
        Ok(format!(
            "{{\"stand_down_latched\":{},\"s3_star_audit_required\":{},\"witness_weight_zero\":{},\"probation_until_epoch\":\"{}\"}}",
            st.stand_down_latched, st.s3_star_audit_required, st.witness_weight_zero, st.probation_until_epoch
        ))
    }

    fn handle_lineage_exit(
        &mut self,
        params: &BTreeMap<String, JsonVal>,
    ) -> Result<String, (i32, String)> {
        let target_id = req_hex::<32>(params, "target_id")?;
        let opt_basin_receipt_id = match params.get("basin_receipt_id") {
            None | Some(JsonVal::Null) => None,
            Some(JsonVal::Str(s)) => Some(decode_hex::<32>(s)?),
            Some(_) => {
                return Err((-32602, "basin_receipt_id must be hex string or null".to_string()));
            }
        };
        let Some(JsonVal::Object(ao)) = params.get("attestation") else {
            return Err((-32602, "missing attestation object".to_string()));
        };
        let att = LineageExitAttestation {
            custodian_pk: self.custodian_pk,
            basin_receipt_id: req_hex::<32>(ao, "basin_receipt_id")?,
            external_forum_pk: req_hex::<32>(ao, "external_forum_pk")?,
            external_forum_sig: req_hex::<64>(ao, "external_forum_sig")?,
            pro_rata_liability_settled: req_bool(ao, "pro_rata_liability_settled")?,
            escrow_deposited_millionths: req_i64(ao, "escrow_deposited_millionths")?,
            required_escrow_millionths: req_i64(ao, "required_escrow_millionths")?,
            conservative_default_bond_charged_millionths: req_i64(
                ao,
                "conservative_default_bond_charged_millionths",
            )?,
            exiting_unit_obstruction_found: req_bool(ao, "exiting_unit_obstruction_found")?,
            principal_obstructing_past_deadline: req_bool(
                ao,
                "principal_obstructing_past_deadline",
            )?,
            fpic_biophysical_scope_only: req_bool(ao, "fpic_biophysical_scope_only")?,
            certified_epoch: req_u64(ao, "certified_epoch")?,
        };
        let claimed_now = if params.contains_key("now_secs") {
            Some(req_u64(params, "now_secs")?)
        } else {
            None
        };
        let host_now = self.resolve_host_now(claimed_now, -32003)?;
        let outcome = ForkLocalLineage::authorize_lineage_exit(
            &self.ledger,
            &target_id,
            &self.custodian_pk,
            &self.attested_community_issuers,
            &self.attested_external_forums,
            opt_basin_receipt_id.as_ref(),
            &att,
            &mut self.halt_latch,
            host_now,
            &self.metrics,
        )
        .map_err(|e| (-32003, e.to_string()))?;
        match outcome {
            LineageExitOutcome::AuthorizedCleanExit {
                custody_seq,
                record_hash,
            } => Ok(format!(
                "{{\"outcome\":\"AuthorizedCleanExit\",\"custody_seq\":\"{custody_seq}\",\"record_hash\":\"{}\",\"halt_latched\":{}}}",
                encode_hex(&record_hash),
                self.halt_latch.is_latched()
            )),
            LineageExitOutcome::CertifiedOnConservativeDefault {
                custody_seq,
                record_hash,
                principal_halt_latched,
            } => Ok(format!(
                "{{\"outcome\":\"CertifiedOnConservativeDefault\",\"custody_seq\":\"{custody_seq}\",\"record_hash\":\"{}\",\"principal_halt_latched\":{principal_halt_latched},\"halt_latched\":{}}}",
                encode_hex(&record_hash),
                self.halt_latch.is_latched()
            )),
        }
    }

    fn handle_counter_inductive_reopen(
        &mut self,
        params: &BTreeMap<String, JsonVal>,
    ) -> Result<String, (i32, String)> {
        let escrow_verifier_pk = req_hex::<32>(params, "escrow_verifier_pk")?;
        let escrow_deposit = req_u64(params, "escrow_deposit")?;
        let superset_frame_digest = req_hex::<32>(params, "superset_frame_digest")?;
        let prior_control_seq = req_u64(params, "prior_control_seq")?;
        let valid_ts = req_u64(params, "valid_ts")?;
        let claimed_now = if params.contains_key("tx_ts") {
            Some(req_u64(params, "tx_ts")?)
        } else {
            None
        };
        let tx_ts = self.resolve_host_now(claimed_now, -32003)?;
        let escrow_verifier_sig = req_hex::<64>(params, "escrow_verifier_sig")?;
        let rationale = req_str(params, "rationale_utf8")?;
        let next_reopen_seq = self
            .ledger
            .heads()
            .map_err(|e| (-32003, e.to_string()))?
            .reopen_total
            .checked_add(1)
            .ok_or((-32003, "reopen_total overflow".to_string()))?;
        if params.contains_key("expected_reopen_seq") {
            let claimed_seq = req_u64(params, "expected_reopen_seq")?;
            if claimed_seq != next_reopen_seq {
                return Err((
                    -32003,
                    "reopen expected_reopen_seq mismatch or replay".to_string(),
                ));
            }
        }
        let mut verifiers = BTreeSet::new();
        verifiers.insert(self.halt_latch.technical_verifier_pk());
        verifiers.insert(self.halt_latch.collegiate_certifier_pk());
        if let Some(ref gate) = self.novelty_gate {
            verifiers.insert(gate.s3_star_auditor_pk());
        }
        let att = ReopenEscrowAttestation {
            escrow_verifier_pk,
            escrow_deposit,
            superset_frame_digest,
            prior_control_seq,
            expected_reopen_seq: next_reopen_seq,
            valid_ts,
            tx_ts,
            escrow_verifier_sig,
        };
        let reopened = verify_and_append_counter_inductive_reopen(
            &self.ledger,
            &self.custodian_pk,
            &verifiers,
            &att,
            rationale.as_bytes(),
        )
        .map_err(|e| (-32003, e.to_string()))?;
        self.active_reopen_seq = Some(reopened.seq);
        Ok(format!(
            "{{\"seq\":\"{}\",\"prior_control_seq\":\"{}\",\"escrow_deposit\":\"{}\",\"seal_hash\":\"{}\",\"quarantine_active\":true}}",
            reopened.seq,
            reopened.prior_control_seq,
            reopened.escrow_deposit,
            encode_hex(&reopened.seal_hash)
        ))
    }

    fn handle_counter_inductive_close(
        &mut self,
        params: &BTreeMap<String, JsonVal>,
    ) -> Result<String, (i32, String)> {
        let reopen_seq = req_u64(params, "reopen_seq")?;
        let closure_digest = req_hex::<32>(params, "closure_digest")?;
        let claimed_now = if params.contains_key("now_secs") {
            Some(req_u64(params, "now_secs")?)
        } else {
            None
        };
        let host_now = self.resolve_host_now(claimed_now, -32003)?;
        let technical_sig = req_hex::<64>(params, "technical_sig")?;
        let collegiate_sig = req_hex::<64>(params, "collegiate_sig")?;
        let closed_seq = verify_and_close_counter_inductive_reopen(
            &self.ledger,
            &self.halt_latch,
            reopen_seq,
            &closure_digest,
            host_now,
            &technical_sig,
            &collegiate_sig,
        )
        .map_err(|e| (-32003, e.to_string()))?;
        self.active_reopen_seq = None;
        Ok(format!(
            "{{\"closed\":true,\"reopen_seq\":\"{closed_seq}\",\"quarantine_active\":false}}"
        ))
    }
}

const MAX_CONCURRENT_CONNS: usize = 32;
const MAX_LINE_BYTES: u64 = 262_144;
const IO_TIMEOUT: Duration = Duration::from_secs(5);

struct ActiveConnGuard<'a>(&'a AtomicUsize);

impl Drop for ActiveConnGuard<'_> {
    fn drop(&mut self) {
        self.0.fetch_sub(1, Ordering::AcqRel);
    }
}

/// Verifies via `SO_PEERCRED` (Linux) that the UDS client runs under the same effective UID.
pub fn verify_peer_same_uid(stream: &UnixStream) -> std::io::Result<()> {
    #[cfg(target_os = "linux")]
    {
        let cred = rustix::net::sockopt::socket_peercred(stream).map_err(std::io::Error::from)?;
        if cred.uid != rustix::process::geteuid() {
            return Err(std::io::Error::new(
                std::io::ErrorKind::PermissionDenied,
                "UDS peer UID does not match daemon effective UID",
            ));
        }
    }
    #[cfg(not(target_os = "linux"))]
    let _ = stream;
    Ok(())
}

const MAX_CONSECUTIVE_EMPTY_LINES: usize = 4;
const MAX_PRE_AUTH_FAILURES: usize = 3;

#[derive(Clone, Copy, PartialEq, Eq, Debug)]
enum ReadLineOutcome {
    Eof,
    Line,
    TooLong,
}

fn read_line_bounded_with_deadline(
    stream: &mut UnixStream,
    leftover: &mut Vec<u8>,
    line_buf: &mut Vec<u8>,
    max_bytes: usize,
    deadline: Instant,
) -> std::io::Result<ReadLineOutcome> {
    line_buf.clear();
    let mut chunk = [0_u8; 4096];
    loop {
        if let Some(pos) = leftover.iter().position(|&b| b == b'\n') {
            if line_buf.len().saturating_add(pos).saturating_add(1) > max_bytes {
                return Ok(ReadLineOutcome::TooLong);
            }
            line_buf.extend_from_slice(&leftover[..=pos]);
            leftover.drain(..=pos);
            return Ok(ReadLineOutcome::Line);
        }
        if line_buf.len().saturating_add(leftover.len()) > max_bytes {
            return Ok(ReadLineOutcome::TooLong);
        }
        line_buf.append(leftover);

        let now = Instant::now();
        if now >= deadline {
            return Err(std::io::Error::new(
                std::io::ErrorKind::TimedOut,
                "line read deadline exceeded",
            ));
        }
        let remaining = deadline.saturating_duration_since(now);
        stream.set_read_timeout(Some(remaining))?;
        match stream.read(&mut chunk) {
            Ok(0) => {
                if line_buf.is_empty() {
                    return Ok(ReadLineOutcome::Eof);
                }
                if line_buf.len() > max_bytes {
                    return Ok(ReadLineOutcome::TooLong);
                }
                return Ok(ReadLineOutcome::Line);
            }
            Ok(n) => {
                leftover.extend_from_slice(&chunk[..n]);
            }
            Err(err) if err.kind() == std::io::ErrorKind::Interrupted => continue,
            Err(err) => return Err(err),
        }
    }
}

fn handle_uds_stream_locked(
    stream: UnixStream,
    state: &Mutex<&mut MembraneDaemonState>,
) -> std::io::Result<()> {
    verify_peer_same_uid(&stream)?;
    stream.set_write_timeout(Some(IO_TIMEOUT))?;
    let mut reader_stream = stream.try_clone()?;
    let mut writer = stream;
    let max_bytes = usize::try_from(MAX_LINE_BYTES).unwrap_or(262_144);
    let mut leftover = Vec::new();
    let mut line_buf = Vec::new();
    let mut authenticated_once = false;
    let pre_auth_deadline = Instant::now() + IO_TIMEOUT;
    let mut pre_auth_failures = 0_usize;
    let mut consecutive_empty = 0_usize;

    loop {
        let deadline = if authenticated_once {
            Instant::now() + IO_TIMEOUT
        } else {
            pre_auth_deadline
        };
        match read_line_bounded_with_deadline(
            &mut reader_stream,
            &mut leftover,
            &mut line_buf,
            max_bytes,
            deadline,
        )? {
            ReadLineOutcome::Eof => break,
            ReadLineOutcome::TooLong => {
                let err_resp =
                    "{\"jsonrpc\":\"2.0\",\"id\":null,\"error\":{\"code\":-32600,\"message\":\"Request exceeds 256 KiB line limit\"}}";
                writer.write_all(err_resp.as_bytes())?;
                writer.write_all(b"\n")?;
                writer.flush()?;
                break;
            }
            ReadLineOutcome::Line => {}
        }
        let Ok(line_str) = std::str::from_utf8(&line_buf) else {
            let err_resp =
                "{\"jsonrpc\":\"2.0\",\"id\":null,\"error\":{\"code\":-32700,\"message\":\"Parse error\"}}";
            writer.write_all(err_resp.as_bytes())?;
            writer.write_all(b"\n")?;
            writer.flush()?;
            break;
        };
        let trimmed = line_str.trim();
        if trimmed.is_empty() {
            if !authenticated_once {
                break;
            }
            consecutive_empty = consecutive_empty.saturating_add(1);
            if consecutive_empty > MAX_CONSECUTIVE_EMPTY_LINES {
                break;
            }
            continue;
        }
        consecutive_empty = 0;
        let (resp, auth_ok) = {
            let mut guard = state
                .lock()
                .map_err(|_| std::io::Error::other("membrane daemon state lock poisoned"))?;
            guard.dispatch_json_rpc_line_with_auth(trimmed)
        };
        if auth_ok {
            authenticated_once = true;
        }
        writer.write_all(resp.as_bytes())?;
        writer.write_all(b"\n")?;
        writer.flush()?;
        if !authenticated_once {
            pre_auth_failures = pre_auth_failures.saturating_add(1);
            if pre_auth_failures >= MAX_PRE_AUTH_FAILURES || Instant::now() >= pre_auth_deadline {
                break;
            }
        }
    }
    Ok(())
}

/// Handles one single UDS client stream connection (line-delimited JSON-RPC 2.0).
pub fn handle_uds_stream(
    stream: UnixStream,
    state: &mut MembraneDaemonState,
) -> std::io::Result<()> {
    let mutex = Mutex::new(state);
    handle_uds_stream_locked(stream, &mutex)
}

/// Binds a `0o600` Unix Domain Socket (setting `0o700` only when creating a new parent directory)
/// and serves concurrent same-UID clients with bounded timeouts and short-held dispatch locking.
pub fn serve_uds(
    socket_path: &Path,
    state: &mut MembraneDaemonState,
    max_connections: Option<usize>,
) -> std::io::Result<()> {
    state
        .verify_persisted_subsystems_configured()
        .map_err(|e| std::io::Error::new(std::io::ErrorKind::PermissionDenied, e.to_string()))?;
    if let Some(parent) = socket_path.parent() {
        if !parent.as_os_str().is_empty() {
            let parent_existed = fs::symlink_metadata(parent).is_ok();
            fs::create_dir_all(parent)?;
            if !parent_existed {
                fs::set_permissions(parent, fs::Permissions::from_mode(0o700))?;
            }
        }
    }
    match fs::symlink_metadata(socket_path) {
        Ok(meta) => {
            if meta.file_type().is_socket() {
                match UnixStream::connect(socket_path) {
                    Ok(_) => {
                        return Err(std::io::Error::new(
                            std::io::ErrorKind::AddrInUse,
                            "active UDS listener already bound at socket path",
                        ));
                    }
                    Err(err) if err.kind() == std::io::ErrorKind::ConnectionRefused => {
                        fs::remove_file(socket_path)?;
                    }
                    Err(err) => return Err(err),
                }
            } else if meta.file_type().is_symlink() {
                match fs::metadata(socket_path) {
                    Err(err) if err.kind() == std::io::ErrorKind::NotFound => {
                        fs::remove_file(socket_path)?;
                    }
                    Ok(_) => {
                        return Err(std::io::Error::new(
                            std::io::ErrorKind::AlreadyExists,
                            "refusing to unlink non-dangling symlink at UDS socket path",
                        ));
                    }
                    Err(err) => return Err(err),
                }
            } else {
                return Err(std::io::Error::new(
                    std::io::ErrorKind::AlreadyExists,
                    "UDS socket path already exists and is not a stale Unix socket",
                ));
            }
        }
        Err(err) if err.kind() == std::io::ErrorKind::NotFound => {}
        Err(err) => return Err(err),
    }
    let listener = UnixListener::bind(socket_path)?;
    fs::set_permissions(socket_path, fs::Permissions::from_mode(0o600))?;

    let state_mutex = Mutex::new(state);
    let active = AtomicUsize::new(0);
    let state_ref = &state_mutex;
    let active_ref = &active;

    std::thread::scope(|scope| {
        let mut accepted = 0_usize;
        for conn in listener.incoming() {
            let stream = match conn {
                Ok(s) => s,
                Err(err)
                    if matches!(
                        err.kind(),
                        std::io::ErrorKind::Interrupted
                            | std::io::ErrorKind::WouldBlock
                            | std::io::ErrorKind::ConnectionAborted
                            | std::io::ErrorKind::ConnectionReset
                    ) =>
                {
                    continue;
                }
                Err(err) => return Err(err),
            };
            accepted = accepted.saturating_add(1);
            if verify_peer_same_uid(&stream).is_ok() {
                let prev = active_ref.fetch_add(1, Ordering::AcqRel);
                if prev < MAX_CONCURRENT_CONNS {
                    scope.spawn(move || {
                        let _guard = ActiveConnGuard(active_ref);
                        let _ = handle_uds_stream_locked(stream, state_ref);
                    });
                } else {
                    active_ref.fetch_sub(1, Ordering::AcqRel);
                }
            }
            if let Some(limit) = max_connections {
                if accepted >= limit {
                    break;
                }
            }
        }
        Ok(())
    })
}

// ---------------------------------------------------------------------------
// Compact zero-dependency JSON parser and helpers (pure safe Rust)
// ---------------------------------------------------------------------------

#[derive(Clone, Debug)]
enum JsonVal {
    Null,
    Bool(bool),
    Num(i64),
    Str(String),
    Array(Vec<JsonVal>),
    Object(BTreeMap<String, JsonVal>),
}

impl JsonVal {
    fn to_json_string(&self) -> String {
        match self {
            Self::Null => "null".to_string(),
            Self::Bool(b) => b.to_string(),
            Self::Num(n) => n.to_string(),
            Self::Str(s) => format!("\"{}\"", escape_json(s)),
            Self::Array(_) | Self::Object(_) => "null".to_string(),
        }
    }
}

fn escape_json(s: &str) -> String {
    let mut out = String::with_capacity(s.len());
    for ch in s.chars() {
        match ch {
            '"' => out.push_str("\\\""),
            '\\' => out.push_str("\\\\"),
            '\n' => out.push_str("\\n"),
            '\r' => out.push_str("\\r"),
            '\t' => out.push_str("\\t"),
            c => out.push(c),
        }
    }
    out
}

fn json_err(id_raw: &str, code: i32, msg: &str) -> String {
    format!(
        "{{\"jsonrpc\":\"2.0\",\"id\":{id_raw},\"error\":{{\"code\":{code},\"message\":\"{}\"}}}}",
        escape_json(msg)
    )
}

fn parse_json(input: &str) -> Result<JsonVal, ()> {
    let bytes = input.as_bytes();
    let mut pos = 0_usize;
    let val = parse_val(bytes, &mut pos, 0)?;
    skip_ws(bytes, &mut pos);
    if pos == bytes.len() {
        Ok(val)
    } else {
        Err(())
    }
}

fn skip_ws(b: &[u8], pos: &mut usize) {
    while *pos < b.len() && matches!(b[*pos], b' ' | b'\t' | b'\r' | b'\n') {
        *pos += 1;
    }
}

fn parse_val(b: &[u8], pos: &mut usize, depth: usize) -> Result<JsonVal, ()> {
    if depth > 32 {
        return Err(());
    }
    skip_ws(b, pos);
    if *pos >= b.len() {
        return Err(());
    }
    match b[*pos] {
        b'n' => {
            if b[*pos..].starts_with(b"null") {
                *pos += 4;
                Ok(JsonVal::Null)
            } else {
                Err(())
            }
        }
        b't' => {
            if b[*pos..].starts_with(b"true") {
                *pos += 4;
                Ok(JsonVal::Bool(true))
            } else {
                Err(())
            }
        }
        b'f' => {
            if b[*pos..].starts_with(b"false") {
                *pos += 5;
                Ok(JsonVal::Bool(false))
            } else {
                Err(())
            }
        }
        b'"' => parse_str(b, pos).map(JsonVal::Str),
        b'[' => {
            *pos += 1;
            let mut items = Vec::new();
            skip_ws(b, pos);
            if *pos < b.len() && b[*pos] == b']' {
                *pos += 1;
                return Ok(JsonVal::Array(items));
            }
            loop {
                items.push(parse_val(b, pos, depth + 1)?);
                skip_ws(b, pos);
                if *pos >= b.len() {
                    return Err(());
                }
                if b[*pos] == b']' {
                    *pos += 1;
                    break;
                }
                if b[*pos] != b',' {
                    return Err(());
                }
                *pos += 1;
            }
            Ok(JsonVal::Array(items))
        }
        b'{' => {
            *pos += 1;
            let mut map = BTreeMap::new();
            skip_ws(b, pos);
            if *pos < b.len() && b[*pos] == b'}' {
                *pos += 1;
                return Ok(JsonVal::Object(map));
            }
            loop {
                skip_ws(b, pos);
                let key = parse_str(b, pos)?;
                skip_ws(b, pos);
                if *pos >= b.len() || b[*pos] != b':' {
                    return Err(());
                }
                *pos += 1;
                let val = parse_val(b, pos, depth + 1)?;
                map.insert(key, val);
                skip_ws(b, pos);
                if *pos >= b.len() {
                    return Err(());
                }
                if b[*pos] == b'}' {
                    *pos += 1;
                    break;
                }
                if b[*pos] != b',' {
                    return Err(());
                }
                *pos += 1;
            }
            Ok(JsonVal::Object(map))
        }
        b'-' | b'0'..=b'9' => parse_int(b, pos).map(JsonVal::Num),
        _ => Err(()),
    }
}

fn parse_str(b: &[u8], pos: &mut usize) -> Result<String, ()> {
    if *pos >= b.len() || b[*pos] != b'"' {
        return Err(());
    }
    *pos += 1;
    let mut out = String::new();
    while *pos < b.len() {
        let ch = b[*pos];
        *pos += 1;
        if ch == b'"' {
            return Ok(out);
        }
        if ch == b'\\' {
            if *pos >= b.len() {
                return Err(());
            }
            let esc = b[*pos];
            *pos += 1;
            match esc {
                b'"' => out.push('"'),
                b'\\' => out.push('\\'),
                b'/' => out.push('/'),
                b'n' => out.push('\n'),
                b'r' => out.push('\r'),
                b't' => out.push('\t'),
                _ => return Err(()),
            }
        } else if ch < 0x20 {
            return Err(());
        } else {
            let start = *pos - 1;
            if ch < 0x80 {
                out.push(char::from(ch));
            } else {
                let s = std::str::from_utf8(&b[start..]).map_err(|_| ())?;
                let c = s.chars().next().ok_or(())?;
                out.push(c);
                *pos = start + c.len_utf8();
            }
        }
    }
    Err(())
}

fn parse_int(b: &[u8], pos: &mut usize) -> Result<i64, ()> {
    let start = *pos;
    if b[*pos] == b'-' {
        *pos += 1;
    }
    let digits_start = *pos;
    while *pos < b.len() && b[*pos].is_ascii_digit() {
        *pos += 1;
    }
    if *pos == digits_start {
        return Err(());
    }
    if *pos < b.len() && (b[*pos] == b'.' || b[*pos] == b'e' || b[*pos] == b'E') {
        return Err(());
    }
    let s = std::str::from_utf8(&b[start..*pos]).map_err(|_| ())?;
    s.parse::<i64>().map_err(|_| ())
}

fn req_str<'a>(m: &'a BTreeMap<String, JsonVal>, k: &str) -> Result<&'a str, (i32, String)> {
    match m.get(k) {
        Some(JsonVal::Str(s)) => Ok(s.as_str()),
        _ => Err((-32602, format!("missing or non-string field {k}"))),
    }
}

fn req_bool(m: &BTreeMap<String, JsonVal>, k: &str) -> Result<bool, (i32, String)> {
    match m.get(k) {
        Some(JsonVal::Bool(b)) => Ok(*b),
        _ => Err((-32602, format!("missing or non-bool field {k}"))),
    }
}

fn opt_bool(m: &BTreeMap<String, JsonVal>, k: &str) -> Result<bool, (i32, String)> {
    match m.get(k) {
        Some(JsonVal::Bool(b)) => Ok(*b),
        None => Ok(false),
        _ => Err((-32602, format!("non-bool field {k}"))),
    }
}

fn req_i64(m: &BTreeMap<String, JsonVal>, k: &str) -> Result<i64, (i32, String)> {
    match m.get(k) {
        Some(JsonVal::Num(n)) => Ok(*n),
        Some(JsonVal::Str(s)) => s
            .parse::<i64>()
            .map_err(|_| (-32602, format!("invalid i64 string {k}"))),
        _ => Err((-32602, format!("missing i64 field {k}"))),
    }
}

fn req_u64(m: &BTreeMap<String, JsonVal>, k: &str) -> Result<u64, (i32, String)> {
    match m.get(k) {
        Some(JsonVal::Num(n)) if *n >= 0 => Ok(n.unsigned_abs()),
        Some(JsonVal::Str(s)) => s
            .parse::<u64>()
            .map_err(|_| (-32602, format!("invalid u64 string {k}"))),
        _ => Err((-32602, format!("missing u64 field {k}"))),
    }
}

fn req_arr<'a>(
    m: &'a BTreeMap<String, JsonVal>,
    k: &str,
) -> Result<&'a [JsonVal], (i32, String)> {
    match m.get(k) {
        Some(JsonVal::Array(a)) => Ok(a.as_slice()),
        _ => Err((-32602, format!("missing array field {k}"))),
    }
}

fn req_hex<const N: usize>(
    m: &BTreeMap<String, JsonVal>,
    k: &str,
) -> Result<[u8; N], (i32, String)> {
    decode_hex::<N>(req_str(m, k)?)
}

fn decode_hex<const N: usize>(s: &str) -> Result<[u8; N], (i32, String)> {
    let bytes = decode_hex_vec(s)?;
    if bytes.len() != N {
        return Err((-32602, format!("expected {N} bytes hex, got {}", bytes.len())));
    }
    let mut out = [0_u8; N];
    out.copy_from_slice(&bytes);
    Ok(out)
}

fn decode_hex_vec(s: &str) -> Result<Vec<u8>, (i32, String)> {
    if !s.len().is_multiple_of(2) {
        return Err((-32602, "odd hex length".to_string()));
    }
    let raw = s.as_bytes();
    let mut out = Vec::with_capacity(raw.len() / 2);
    for &[hi_b, lo_b] in raw.as_chunks::<2>().0 {
        let hi = hex_nibble(hi_b).ok_or((-32602, "invalid hex char".to_string()))?;
        let lo = hex_nibble(lo_b).ok_or((-32602, "invalid hex char".to_string()))?;
        out.push((hi << 4) | lo);
    }
    Ok(out)
}

/// Decodes a hex string into a fixed `N`-byte array for daemon initialization.
pub fn decode_hex_bytes<const N: usize>(s: &str) -> Result<[u8; N], &'static str> {
    decode_hex::<N>(s).map_err(|_| "invalid fixed hex length or digit")
}

fn hex_nibble(b: u8) -> Option<u8> {
    match b {
        b'0'..=b'9' => Some(b - b'0'),
        b'a'..=b'f' => Some(b - b'a' + 10),
        b'A'..=b'F' => Some(b - b'A' + 10),
        _ => None,
    }
}

fn encode_hex(bytes: &[u8]) -> String {
    const HEX: &[u8; 16] = b"0123456789abcdef";
    let mut out = String::with_capacity(bytes.len() * 2);
    for &b in bytes {
        out.push(char::from(HEX[usize::from(b >> 4)]));
        out.push(char::from(HEX[usize::from(b & 0x0F)]));
    }
    out
}

fn parse_optional_sandbox_intent(
    obj: &BTreeMap<String, JsonVal>,
) -> Result<Option<SandboxIntent>, (i32, String)> {
    match obj.get("sandbox_intent") {
        None | Some(JsonVal::Null) => Ok(None),
        Some(JsonVal::Str(s)) => match s.as_str() {
            "Vital" => Ok(Some(SandboxIntent::Vital)),
            "Witness" => Ok(Some(SandboxIntent::Witness)),
            "Fraud" => Ok(Some(SandboxIntent::Fraud)),
            "Edge" => Ok(Some(SandboxIntent::Edge)),
            "R2Attestation" => Ok(Some(SandboxIntent::R2Attestation)),
            other => Err((-32602, format!("unknown sandbox_intent: {other}"))),
        },
        Some(_) => Err((-32602, "sandbox_intent must be string or null".to_string())),
    }
}

fn parse_cert(val: Option<&JsonVal>) -> Result<TransportDelegationCert, (i32, String)> {
    let Some(JsonVal::Object(o)) = val else {
        return Err((-32602, "missing cert object".to_string()));
    };
    let capability_mask = u8::try_from(req_u64(o, "capability_mask")?)
        .map_err(|_| (-32602, "capability_mask outside 0..=255".to_string()))?;
    Ok(TransportDelegationCert {
        sovereign_pk: req_hex::<32>(o, "sovereign_pk")?,
        transport_pk: req_hex::<32>(o, "transport_pk")?,
        custodian_pk: req_hex::<32>(o, "custodian_pk")?,
        capability_mask,
        delegation_seq: req_u64(o, "delegation_seq")?,
        issued_at: req_u64(o, "issued_at")?,
        ttl_secs: req_u64(o, "ttl_secs")?,
        sovereign_sig: req_hex::<64>(o, "sovereign_sig")?,
        transport_pop_sig: req_hex::<64>(o, "transport_pop_sig")?,
    })
}

fn to_score(v: i64) -> Result<Score, (i32, String)> {
    if v == -1 {
        Ok(Score::Missing)
    } else if (0..=SCALE).contains(&v) {
        Ok(Score::Present(v))
    } else {
        Err((-5, format!("score {v} outside -1..=SCALE")))
    }
}

fn parse_guards(arr: &[JsonVal]) -> Result<[Score; 7], (i32, String)> {
    if arr.len() != 7 {
        return Err((-32602, "guards must have length 7".to_string()));
    }
    let mut out = [Score::Missing; 7];
    for (i, v) in arr.iter().enumerate() {
        let n = match v {
            JsonVal::Num(n) => *n,
            JsonVal::Str(s) => s
                .parse::<i64>()
                .map_err(|_| (-32602, "invalid guard string".to_string()))?,
            _ => return Err((-32602, "guard element must be integer".to_string())),
        };
        out[i] = to_score(n)?;
    }
    Ok(out)
}

fn parse_state_parts(
    o: &BTreeMap<String, JsonVal>,
) -> Result<(Bounds, Capacity, Guards, Params), (i32, String)> {
    let bounds = Bounds::new(
        req_i64(o, "l")?,
        req_i64(o, "u")?,
        req_i64(o, "n_eff")?,
        req_i64(o, "defect")?,
    );
    let capacity = Capacity::new(req_i64(o, "c")?, req_i64(o, "b")?, req_i64(o, "r")?);
    let instrument_sealed = req_bool(o, "instrument_sealed")?;
    let guards_arr = parse_guards(req_arr(o, "guards")?)?;
    let instrument = if instrument_sealed {
        Instrument::Sealed(SevenReadings::new([
            unwrap_present(guards_arr[0])?,
            unwrap_present(guards_arr[1])?,
            unwrap_present(guards_arr[2])?,
            unwrap_present(guards_arr[3])?,
            unwrap_present(guards_arr[4])?,
            unwrap_present(guards_arr[5])?,
            unwrap_present(guards_arr[6])?,
        ]))
    } else {
        let slot_u8 = u8::try_from(req_u64(o, "missing_slot")?)
            .map_err(|_| (-32602, "missing_slot overflow".to_string()))?;
        let slot = MissingSlot::new(slot_u8)
            .ok_or((-32602, "missing_slot must be 1..=7".to_string()))?;
        Instrument::Incomplete(slot)
    };
    let guards = Guards::new(instrument);
    let thresholds = Thresholds::new(req_i64(o, "accept_threshold")?, req_i64(o, "band_width")?);
    let mut params = Params::new(
        req_i64(o, "tts")?,
        req_i64(o, "ttr_eff")?,
        req_bool(o, "reversible")?,
        req_bool(o, "vital_floor_breached")?,
        req_bool(o, "gov_floor_breached")?,
        req_bool(o, "gov_corrupt")?,
        thresholds,
    )
    .with_d_rev(
        opt_bool(o, "divisible")?,
        opt_bool(o, "linear")?,
        opt_bool(o, "externally_verified_reversible")?,
    )
    .with_lethal_omission(req_bool(o, "lethal_omission")?)
    .with_reopen_sealed(req_bool(o, "reopen_sealed")?)
    .with_clocks_missing(req_bool(o, "clocks_missing")?)
    .with_basin_unverified(req_bool(o, "basin_unverified")?);
    let _ = &mut params;
    Ok((bounds, capacity, guards, params))
}

fn unwrap_present(s: Score) -> Result<i64, (i32, String)> {
    match s {
        Score::Present(v) => Ok(v),
        Score::Missing => Err((-5, "sealed instrument requires present readings".to_string())),
    }
}

fn parse_sentence(
    o: &BTreeMap<String, JsonVal>,
    contingency_seq: u64,
) -> Result<Sentence, (i32, String)> {
    let guards_arr = parse_guards(req_arr(o, "guards")?)?;
    let axes = AxialReadings::new(
        axis_from_slice(&guards_arr[0..3]),
        axis_from_slice(&guards_arr[3..5]),
        axis_from_slice(&guards_arr[5..7]),
    );
    let prop = match req_u64(o, "proposition")? {
        0 => None,
        1 => Some(Proposition::P1Epistemic),
        2 => Some(Proposition::P2Vital),
        3 => Some(Proposition::P3Governance),
        _ => return Err((-32602, "proposition must be 0..=3".to_string())),
    };
    let site = match req_u64(o, "site")? {
        0 => None,
        1 => Some(Site::T1),
        2 => Some(Site::T2),
        3 => Some(Site::T3),
        4 => Some(Site::T4),
        5 => Some(Site::T5),
        6 => Some(Site::T6),
        7 => Some(Site::T7),
        _ => return Err((-32602, "site must be 0..=7".to_string())),
    };
    let step_idx_raw = req_i64(o, "step_index")?;
    let step_idx = if step_idx_raw == -1 {
        None
    } else {
        Some(
            u32::try_from(step_idx_raw)
                .map_err(|_| (-32602, "step_index negative/overflow".to_string()))?,
        )
    };
    Ok(Sentence::new(
        ControlTape::Attested,
        ContingencyTape::new(contingency_seq),
        Bounds::new(
            req_i64(o, "l")?,
            req_i64(o, "u")?,
            req_i64(o, "n_eff")?,
            req_i64(o, "defect")?,
        ),
        Capacity::new(req_i64(o, "c")?, req_i64(o, "b")?, req_i64(o, "r")?),
        Budget::new(req_i64(o, "budget")?, req_i64(o, "elapsed")?),
        axes,
        Declared::new(prop, site, step_idx).with_reopen_sealed(req_bool(o, "reopen_sealed")?),
        Assessment::new(req_i64(o, "accept_threshold")?, req_i64(o, "band_width")?),
    ))
}

fn axis_from_slice(slice: &[Score]) -> AxisReading {
    let mut count = 0_usize;
    let mut weakest: Option<i64> = None;
    for s in slice {
        if let Score::Present(v) = *s {
            count += 1;
            weakest = Some(match weakest {
                Some(cur) if cur <= v => cur,
                _ => v,
            });
        }
    }
    AxisReading::new(
        count,
        match weakest {
            Some(v) => Score::Present(v),
            None => Score::Missing,
        },
    )
}

fn parse_claim(val: Option<&JsonVal>) -> Result<Option<Filter1Claim>, (i32, String)> {
    let Some(v) = val else {
        return Ok(None);
    };
    if matches!(v, JsonVal::Null) {
        return Ok(None);
    }
    let JsonVal::Object(o) = v else {
        return Err((-32602, "claim must be object".to_string()));
    };
    let fde = match req_str(o, "fde_state")? {
        "Neither" => FdeState::Neither,
        "True" => FdeState::True,
        "False" => FdeState::False,
        "Both" => FdeState::Both,
        other => return Err((-32602, format!("unknown fde_state {other}"))),
    };
    let consistency = match req_str(o, "local_consistency")? {
        "Consistent" => LocalConsistency::Consistent,
        "Contested" => LocalConsistency::Contested,
        other => return Err((-32602, format!("unknown local_consistency {other}"))),
    };
    let value = match req_str(o, "codd_status")? {
        "Known" => CoddValue::Known(req_i64(o, "codd_value")?),
        "ApplicableUnknown" => CoddValue::ApplicableUnknown,
        "Inapplicable" => CoddValue::Inapplicable,
        "NotAskable" => CoddValue::NotAskable,
        other => return Err((-32602, format!("unknown codd_status {other}"))),
    };
    Ok(Some(Filter1Claim::new(value, fde, consistency)))
}

#[cfg(test)]
mod tests {
    use super::*;
    use ed25519_dalek::{Signer, SigningKey};
    use std::io::{BufRead, BufReader};
    use std::path::PathBuf;
    use std::sync::atomic::{AtomicU64, Ordering};
    use stoch_custody::canonical_basin_signing_payload;
    use stoch_host::verified_state::control_signing_payload;
    use stoch_host::witness_gate::DOMAIN_WITNESS_V1;

    static TEST_SEQ: AtomicU64 = AtomicU64::new(0);

    fn temp_paths(label: &str) -> (PathBuf, PathBuf, PathBuf) {
        let id = TEST_SEQ.fetch_add(1, Ordering::Relaxed);
        let dir = std::env::temp_dir().join(format!(
            "stoch-membrane-{label}-{}-{id}",
            std::process::id()
        ));
        fs::create_dir_all(&dir).expect("mkdir");
        let db = dir.join("custody.redb");
        let sock = dir.join("run/membrane.sock");
        (dir, db, sock)
    }

    #[test]
    fn daemon_routes_all_28_membrane_methods_and_serves_uds() {
        let (dir, db_path, sock_path) = temp_paths("all");
        let ledger = CustodyLedger::open_with_key(&db_path, [0x12; 32]).expect("open ledger");
        let group_sk = SigningKey::from_bytes(&[0x31; 32]);
        let sov_sk = SigningKey::from_bytes(&[0x32; 32]);
        let cust_sk = SigningKey::from_bytes(&[0x3F; 32]);
        let trn_sk = SigningKey::from_bytes(&[0x33; 32]);
        let rec_sk = SigningKey::from_bytes(&[0x34; 32]);
        let tech_sk = SigningKey::from_bytes(&[0x41; 32]);
        let coll_sk = SigningKey::from_bytes(&[0x42; 32]);
        let watchdog_sk = SigningKey::from_bytes(&[0xD1; 32]);
        let watchdog_pk = watchdog_sk.verifying_key().to_bytes();
        let token = [0xAA; 32];
        let token_hex = encode_hex(&token);
        let rec_pk = rec_sk.verifying_key().to_bytes();
        let sov_pk = sov_sk.verifying_key().to_bytes();
        let cust_pk = cust_sk.verifying_key().to_bytes();

        // Fail-closed F4: attested_sovereigns cannot include custodian_pk or stay empty!
        let overlap_err = MembraneDaemonState::new(
            CustodyLedger::open_with_key(dir.join("overlap.redb"), [0x12; 32]).expect("overlap db"),
            OcapPolicyConfig::default_calibrated(),
            group_sk.verifying_key().to_bytes(),
            cust_pk,
            tech_sk.verifying_key().to_bytes(),
            coll_sk.verifying_key().to_bytes(),
            token,
        )
        .expect("init")
        .with_attested_sovereigns(std::iter::once(cust_pk).collect());
        assert!(matches!(overlap_err, Err(HostError::LeaseViolation(_))));

        let mut state = MembraneDaemonState::new(
            ledger,
            OcapPolicyConfig::default_calibrated(),
            group_sk.verifying_key().to_bytes(),
            cust_pk,
            tech_sk.verifying_key().to_bytes(),
            coll_sk.verifying_key().to_bytes(),
            token,
        )
        .expect("daemon init")
        .with_attested_sovereigns(std::iter::once(sov_pk).collect())
        .expect("sovereigns")
        .with_attested_community_issuers(std::iter::once(rec_pk).collect())
        .expect("community issuers")
        .with_attested_watchdogs(std::iter::once(watchdog_pk).collect())
        .expect("watchdogs")
        .with_host_clock(100);

        let custodian_pk = state.custodian_pk;
        let sign_dtn = |sk: &SigningKey,
                        prio: BundlePriority,
                        e_t: i64,
                        payload: &str,
                        expiry: u64,
                        now: u64|
         -> String {
            let pk = sk.verifying_key().to_bytes();
            let msg = AlgedonicDispatcher::<Vec<u8>>::submit_signing_payload(
                &custodian_pk,
                &pk,
                prio,
                e_t,
                expiry,
                now,
                payload.as_bytes(),
            );
            encode_hex(&sk.sign(&msg).to_bytes())
        };

        // Register one active witness peer.
        let w_pk = rec_pk;
        state.rehab_registry.insert(w_pk, RehabLattice::new_active_for(w_pk));

        // 0. Unauthorized request fails closed.
        let unauth = format!(
            "{{\"jsonrpc\":\"2.0\",\"id\":0,\"method\":\"membrane.pack_level1_cue\",\"params\":{{\"auth_token\":\"{}\"}}}}",
            encode_hex(&[0x00; 32])
        );
        assert!(state.dispatch_json_rpc_line(&unauth).contains("-32001"));

        // 1. pack_level1_cue inside 10 bits/s succeeds once per host second, 2nd call even lying
        // cues_per_sec: 1 is rejected server-side with -32012 until host clock advances!
        let cue_ok = format!(
            "{{\"jsonrpc\":\"2.0\",\"id\":1,\"method\":\"membrane.pack_level1_cue\",\"params\":{{\"auth_token\":\"{token_hex}\",\"cues_per_sec\":1,\"regime_tag\":4,\"binding_axis_tag\":2,\"algedonic\":true,\"codd_status_tag\":0}}}}"
        );
        assert!(state.dispatch_json_rpc_line(&cue_ok).contains("\"packed_byte\":"));
        assert!(state.dispatch_json_rpc_line(&cue_ok).contains("-32012"));
        let cue_flood = format!(
            "{{\"jsonrpc\":\"2.0\",\"id\":2,\"method\":\"membrane.pack_level1_cue\",\"params\":{{\"auth_token\":\"{token_hex}\",\"cues_per_sec\":2,\"regime_tag\":0,\"binding_axis_tag\":0,\"algedonic\":false,\"codd_status_tag\":0}}}}"
        );
        assert!(state.dispatch_json_rpc_line(&cue_flood).contains("-32012"));

        // 1b. Fail-closed DTN registry, Ed25519 issuer authentication, PhysicalSentinel watchdog gating, and host clock skew checks at t=100.
        let unattested_sk = SigningKey::from_bytes(&[0xFE; 32]);
        let unattested_pk = unattested_sk.verifying_key().to_bytes();
        let unattested_dtn = format!(
            "{{\"jsonrpc\":\"2.0\",\"id\":8,\"method\":\"membrane.dtn_enqueue\",\"params\":{{\"auth_token\":\"{token_hex}\",\"issuer\":\"{}\",\"priority\":\"DiscretionaryUrgent\",\"e_t_millionths\":2500000,\"payload_utf8\":\"blocked\",\"expiry_epoch\":\"500\",\"now_secs\":\"100\",\"issuer_sig\":\"{}\"}}}}",
            encode_hex(&unattested_pk),
            sign_dtn(&unattested_sk, BundlePriority::DiscretionaryUrgent, 2_500_000, "blocked", 500, 100),
        );
        assert!(state.dispatch_json_rpc_line(&unattested_dtn).contains("-32012"));

        let unattested_sentinel = format!(
            "{{\"jsonrpc\":\"2.0\",\"id\":81,\"method\":\"membrane.dtn_enqueue\",\"params\":{{\"auth_token\":\"{token_hex}\",\"issuer\":\"{}\",\"priority\":\"PhysicalSentinel\",\"e_t_millionths\":2500000,\"payload_utf8\":\"spoof\",\"expiry_epoch\":\"500\",\"now_secs\":\"100\",\"issuer_sig\":\"{}\"}}}}",
            encode_hex(&unattested_pk),
            sign_dtn(&unattested_sk, BundlePriority::PhysicalSentinel, 2_500_000, "spoof", 500, 100),
        );
        assert!(state.dispatch_json_rpc_line(&unattested_sentinel).contains("-32012"));

        let attested_sentinel = format!(
            "{{\"jsonrpc\":\"2.0\",\"id\":82,\"method\":\"membrane.dtn_enqueue\",\"params\":{{\"auth_token\":\"{token_hex}\",\"issuer\":\"{}\",\"priority\":\"PhysicalSentinel\",\"e_t_millionths\":2500000,\"payload_utf8\":\"watchdog_ok\",\"expiry_epoch\":\"500\",\"issuer_sig\":\"{}\"}}}}",
            encode_hex(&watchdog_pk),
            sign_dtn(&watchdog_sk, BundlePriority::PhysicalSentinel, 2_500_000, "watchdog_ok", 500, 100),
        );
        assert!(state.dispatch_json_rpc_line(&attested_sentinel).contains("\"accepted\":true"));
        // R18 F2a: Replay of identical signed PhysicalSentinel request fails closed BEFORE flooding!
        assert!(state.dispatch_json_rpc_line(&attested_sentinel).contains("-32012"));
        // R18 F1: Token-only dtn_pop OR custodian-self oversight_pk MUST fail closed without popping!
        let unauth_pop_sentinel = format!(
            "{{\"jsonrpc\":\"2.0\",\"id\":830,\"method\":\"membrane.dtn_pop\",\"params\":{{\"auth_token\":\"{token_hex}\"}}}}"
        );
        assert!(state.dispatch_json_rpc_line(&unauth_pop_sentinel).contains("-32602"));
        let tech_pk = tech_sk.verifying_key().to_bytes();
        let dtn_pop_msg_1 = MembraneDaemonState::dtn_pop_signing_payload(&custodian_pk, &tech_pk, 1, 100);
        let dtn_pop_sig_1 = encode_hex(&tech_sk.sign(&dtn_pop_msg_1).to_bytes());
        let pop_sentinel = format!(
            "{{\"jsonrpc\":\"2.0\",\"id\":83,\"method\":\"membrane.dtn_pop\",\"params\":{{\"auth_token\":\"{token_hex}\",\"oversight_pk\":\"{}\",\"oversight_sig\":\"{dtn_pop_sig_1}\"}}}}",
            encode_hex(&tech_pk),
        );
        assert!(state.dispatch_json_rpc_line(&pop_sentinel).contains("\"priority\":\"PhysicalSentinel\""));
        assert_eq!(state.dtn_pop_seq(), 1);
        // Replaying stale seq=1 dtn_pop fails closed!
        assert!(state.dispatch_json_rpc_line(&pop_sentinel).contains("-32003"));

        let attested_iss_sk = SigningKey::from_bytes(&[0xDD; 32]);
        let attested_iss = attested_iss_sk.verifying_key().to_bytes();
        let mut state = state
            .with_attested_issuers(std::iter::once(attested_iss).collect())
            .expect("issuers");
        state.advance_host_clock(101).expect("advance host clock to 101");

        // Spoofed/forged issuer_sig targeting attested_iss MUST fail with -32003 before resetting e-CUSUM!
        let spoofed_dtn = format!(
            "{{\"jsonrpc\":\"2.0\",\"id\":89,\"method\":\"membrane.dtn_enqueue\",\"params\":{{\"auth_token\":\"{token_hex}\",\"issuer\":\"{}\",\"priority\":\"DiscretionaryUrgent\",\"e_t_millionths\":1000000,\"payload_utf8\":\"spoof\",\"expiry_epoch\":\"500\",\"now_secs\":\"101\",\"issuer_sig\":\"{}\"}}}}",
            encode_hex(&attested_iss),
            encode_hex(&[0x44; 64]),
        );
        assert!(state.dispatch_json_rpc_line(&spoofed_dtn).contains("-32003"));

        let attested_dtn = format!(
            "{{\"jsonrpc\":\"2.0\",\"id\":9,\"method\":\"membrane.dtn_enqueue\",\"params\":{{\"auth_token\":\"{token_hex}\",\"issuer\":\"{}\",\"priority\":\"DiscretionaryUrgent\",\"e_t_millionths\":2500000,\"payload_utf8\":\"ok\",\"expiry_epoch\":\"500\",\"now_secs\":\"101\",\"issuer_sig\":\"{}\"}}}}",
            encode_hex(&attested_iss),
            sign_dtn(&attested_iss_sk, BundlePriority::DiscretionaryUrgent, 2_500_000, "ok", 500, 101),
        );
        assert!(state.dispatch_json_rpc_line(&attested_dtn).contains("\"accepted\":true"));
        // R18 F2a: Rate-limited Ok(false) Routine enqueue after burst exhaustion does NOT bloat CONTINGENCY_TAPE!
        let r_ok_1 = format!(
            "{{\"jsonrpc\":\"2.0\",\"id\":901,\"method\":\"membrane.dtn_enqueue\",\"params\":{{\"auth_token\":\"{token_hex}\",\"issuer\":\"{}\",\"priority\":\"Routine\",\"e_t_millionths\":1000000,\"payload_utf8\":\"routine-1\",\"expiry_epoch\":\"500\",\"now_secs\":\"101\",\"issuer_sig\":\"{}\"}}}}",
            encode_hex(&attested_iss),
            sign_dtn(&attested_iss_sk, BundlePriority::Routine, 1_000_000, "routine-1", 500, 101),
        );
        let _ = state.dispatch_json_rpc_line(&r_ok_1);
        let heads_before_shed = state.ledger.heads().expect("heads").contingency_total_sealed;
        let r_shed_2 = format!(
            "{{\"jsonrpc\":\"2.0\",\"id\":902,\"method\":\"membrane.dtn_enqueue\",\"params\":{{\"auth_token\":\"{token_hex}\",\"issuer\":\"{}\",\"priority\":\"Routine\",\"e_t_millionths\":1000000,\"payload_utf8\":\"routine-2\",\"expiry_epoch\":\"500\",\"now_secs\":\"101\",\"issuer_sig\":\"{}\"}}}}",
            encode_hex(&attested_iss),
            sign_dtn(&attested_iss_sk, BundlePriority::Routine, 1_000_000, "routine-2", 500, 101),
        );
        let r_shed_resp = state.dispatch_json_rpc_line(&r_shed_2);
        assert!(r_shed_resp.contains("\"accepted\":false"));
        assert_eq!(
            state.ledger.heads().expect("heads").contingency_total_sealed,
            heads_before_shed,
            "rate-limited Ok(false) enqueue must not bloat CONTINGENCY_TAPE"
        );
        let dtn_pop_msg_2 = MembraneDaemonState::dtn_pop_signing_payload(&custodian_pk, &tech_pk, 2, 101);
        let dtn_pop_sig_2 = encode_hex(&tech_sk.sign(&dtn_pop_msg_2).to_bytes());
        let pop_dtn = format!(
            "{{\"jsonrpc\":\"2.0\",\"id\":91,\"method\":\"membrane.dtn_pop\",\"params\":{{\"auth_token\":\"{token_hex}\",\"oversight_pk\":\"{}\",\"oversight_sig\":\"{dtn_pop_sig_2}\",\"now_secs\":\"101\"}}}}",
            encode_hex(&tech_pk),
        );
        assert!(state.dispatch_json_rpc_line(&pop_dtn).contains("\"priority\":\"DiscretionaryUrgent\""));
        // Drain routine-1 before continuing:
        let dtn_pop_msg_3 = MembraneDaemonState::dtn_pop_signing_payload(&custodian_pk, &tech_pk, 3, 101);
        let dtn_pop_sig_3 = encode_hex(&tech_sk.sign(&dtn_pop_msg_3).to_bytes());
        let pop_routine = format!(
            "{{\"jsonrpc\":\"2.0\",\"id\":910,\"method\":\"membrane.dtn_pop\",\"params\":{{\"auth_token\":\"{token_hex}\",\"oversight_pk\":\"{}\",\"oversight_sig\":\"{dtn_pop_sig_3}\",\"now_secs\":\"101\"}}}}",
            encode_hex(&tech_pk),
        );
        assert!(state.dispatch_json_rpc_line(&pop_routine).contains("\"priority\":\"Routine\""));
        let skew_dtn = format!(
            "{{\"jsonrpc\":\"2.0\",\"id\":92,\"method\":\"membrane.dtn_enqueue\",\"params\":{{\"auth_token\":\"{token_hex}\",\"issuer\":\"{}\",\"priority\":\"DiscretionaryUrgent\",\"e_t_millionths\":2500000,\"payload_utf8\":\"skew\",\"expiry_epoch\":\"9000\",\"now_secs\":\"5000\",\"issuer_sig\":\"{}\"}}}}",
            encode_hex(&attested_iss),
            sign_dtn(&attested_iss_sk, BundlePriority::DiscretionaryUrgent, 2_500_000, "skew", 9000, 5000),
        );
        assert!(state.dispatch_json_rpc_line(&skew_dtn).contains("-32012"));

        state.advance_host_clock(150).expect("advance host clock to 150");
        assert!(state.dispatch_json_rpc_line(&cue_ok).contains("\"packed_byte\":"));

        // 2. record_basin_receipt rejects forged sig and unregistered puppet issuers; accepts allowlisted community key + signed canonical_u_bytes.
        let healthy_state_json = "{\"l\":200,\"u\":400,\"c\":120,\"b\":0,\"r\":1000,\"n_eff\":1000,\"defect\":0,\"tts\":101,\"ttr_eff\":100,\"accept_threshold\":100000,\"band_width\":50000,\"instrument_sealed\":true,\"guards\":[900000,900000,900000,900000,900000,900000,900000],\"reversible\":true,\"vital_floor_breached\":false,\"gov_floor_breached\":false,\"gov_corrupt\":false,\"lethal_omission\":false,\"reopen_sealed\":false,\"clocks_missing\":false,\"basin_unverified\":false}";
        let healthy_u_str = format!("{{\"state\":{healthy_state_json}}}");
        let u_bytes = healthy_u_str.as_bytes();
        let env_digest = stoch_custody::canonical_envelope_digest(u_bytes).expect("digest");
        let env_hex = encode_hex(&env_digest);
        let receipt_id = [0x88; 32];
        let receipt_hex = encode_hex(&receipt_id);
        let rec_pk_hex = encode_hex(&rec_pk);
        let puppet_sk = SigningKey::from_bytes(&[0x39; 32]);
        let puppet_input = BasinAttestationInput {
            receipt_id: [0x89; 32],
            step_seq: 1,
            issuer_pk: puppet_sk.verifying_key().to_bytes(),
            fpic_granted: true,
            delta_status_zero: true,
            envelope_digest: env_digest,
            valid_ts: 100,
            tx_ts: 100,
            expires_at_ts: 500,
            theta_basin_millionths: 500_000,
            issuer_sig: [0; 64],
        };
        let puppet_sig = puppet_sk
            .sign(&canonical_basin_signing_payload(&state.custodian_pk, &puppet_input))
            .to_bytes();
        let puppet_req = format!(
            "{{\"jsonrpc\":\"2.0\",\"id\":29,\"method\":\"membrane.record_basin_receipt\",\"params\":{{\"auth_token\":\"{token_hex}\",\"receipt_id\":\"{}\",\"step_seq\":\"1\",\"issuer_pk\":\"{}\",\"fpic_granted\":true,\"delta_status_zero\":true,\"envelope_digest\":\"{env_hex}\",\"valid_ts\":\"100\",\"tx_ts\":\"100\",\"expires_at_ts\":\"500\",\"theta_basin_millionths\":500000,\"issuer_sig\":\"{}\"}}}}",
            encode_hex(&puppet_input.receipt_id),
            encode_hex(&puppet_input.issuer_pk),
            encode_hex(&puppet_sig),
        );
        assert!(state.dispatch_json_rpc_line(&puppet_req).contains("-32003"));

        let forged_sig_hex = encode_hex(&[0x11; 64]);
        let forged_basin_req = format!(
            "{{\"jsonrpc\":\"2.0\",\"id\":30,\"method\":\"membrane.record_basin_receipt\",\"params\":{{\"auth_token\":\"{token_hex}\",\"receipt_id\":\"{receipt_hex}\",\"step_seq\":\"1\",\"issuer_pk\":\"{rec_pk_hex}\",\"fpic_granted\":true,\"delta_status_zero\":true,\"envelope_digest\":\"{env_hex}\",\"valid_ts\":\"100\",\"tx_ts\":\"100\",\"expires_at_ts\":\"500\",\"theta_basin_millionths\":500000,\"issuer_sig\":\"{forged_sig_hex}\"}}}}"
        );
        assert!(state.dispatch_json_rpc_line(&forged_basin_req).contains("-32003"));
        assert!(!state.ledger.is_basin_attested(&env_digest, 100).expect("unrecorded"));

        let basin_input = BasinAttestationInput {
            receipt_id,
            step_seq: 1,
            issuer_pk: rec_pk,
            fpic_granted: true,
            delta_status_zero: true,
            envelope_digest: env_digest,
            valid_ts: 100,
            tx_ts: 100,
            expires_at_ts: 500,
            theta_basin_millionths: 500_000,
            issuer_sig: [0; 64],
        };
        let real_basin_sig = rec_sk
            .sign(&canonical_basin_signing_payload(&state.custodian_pk, &basin_input))
            .to_bytes();
        let sig_hex = encode_hex(&real_basin_sig);
        let basin_req = format!(
            "{{\"jsonrpc\":\"2.0\",\"id\":3,\"method\":\"membrane.record_basin_receipt\",\"params\":{{\"auth_token\":\"{token_hex}\",\"receipt_id\":\"{receipt_hex}\",\"step_seq\":\"1\",\"issuer_pk\":\"{rec_pk_hex}\",\"fpic_granted\":true,\"delta_status_zero\":true,\"envelope_digest\":\"{env_hex}\",\"valid_ts\":\"100\",\"tx_ts\":\"100\",\"expires_at_ts\":\"500\",\"theta_basin_millionths\":500000,\"issuer_sig\":\"{sig_hex}\"}}}}"
        );
        assert!(state.dispatch_json_rpc_line(&basin_req).contains("\"receipt_id\":"));

        // Build signed v2 TransportDelegationCert + u_t signature for seal_and_step.
        let cust_pk_for_cert = state.custodian_pk;
        let mk_cert_json = |seq: u64| {
            let mut c = TransportDelegationCert {
                sovereign_pk: sov_sk.verifying_key().to_bytes(),
                transport_pk: trn_sk.verifying_key().to_bytes(),
                custodian_pk: cust_pk_for_cert,
                capability_mask: 0x1F,
                delegation_seq: seq,
                issued_at: 100,
                ttl_secs: 600,
                sovereign_sig: [0; 64],
                transport_pop_sig: [0; 64],
            };
            c.sovereign_sig = sov_sk.sign(&c.canonical_payload()).to_bytes();
            c.transport_pop_sig = trn_sk.sign(&c.pop_message()).to_bytes();
            format!(
                "{{\"sovereign_pk\":\"{}\",\"transport_pk\":\"{}\",\"custodian_pk\":\"{}\",\"capability_mask\":31,\"delegation_seq\":\"{seq}\",\"issued_at\":\"100\",\"ttl_secs\":600,\"sovereign_sig\":\"{}\",\"transport_pop_sig\":\"{}\"}}",
                encode_hex(&c.sovereign_pk),
                encode_hex(&c.transport_pk),
                encode_hex(&c.custodian_pk),
                encode_hex(&c.sovereign_sig),
                encode_hex(&c.transport_pop_sig),
            )
        };
        let sign_u_bytes = |ucan_cid: [u8; 32], bytes: &[u8]| {
            let u_msg = control_signing_payload(&cust_pk_for_cert, &ucan_cid, 100, 100, bytes);
            trn_sk.sign(&u_msg).to_bytes()
        };
        let cert_json = mk_cert_json(1);
        let u_sig = sign_u_bytes([0x55; 32], u_bytes);

        // Unregistered rogue cert.sovereign_pk MUST be rejected with -32003 before consuming UCAN!
        let rogue_sov_sk = SigningKey::from_bytes(&[0x77; 32]);
        let rogue_trn_sk = SigningKey::from_bytes(&[0x78; 32]);
        let mut rogue_cert = TransportDelegationCert {
            sovereign_pk: rogue_sov_sk.verifying_key().to_bytes(),
            transport_pk: rogue_trn_sk.verifying_key().to_bytes(),
            custodian_pk: cust_pk_for_cert,
            capability_mask: 0x1F,
            delegation_seq: 1,
            issued_at: 100,
            ttl_secs: 600,
            sovereign_sig: [0; 64],
            transport_pop_sig: [0; 64],
        };
        rogue_cert.sovereign_sig = rogue_sov_sk.sign(&rogue_cert.canonical_payload()).to_bytes();
        rogue_cert.transport_pop_sig = rogue_trn_sk.sign(&rogue_cert.pop_message()).to_bytes();
        let rogue_cert_json = format!(
            "{{\"sovereign_pk\":\"{}\",\"transport_pk\":\"{}\",\"custodian_pk\":\"{}\",\"capability_mask\":31,\"delegation_seq\":\"1\",\"issued_at\":\"100\",\"ttl_secs\":600,\"sovereign_sig\":\"{}\",\"transport_pop_sig\":\"{}\"}}",
            encode_hex(&rogue_cert.sovereign_pk),
            encode_hex(&rogue_cert.transport_pk),
            encode_hex(&rogue_cert.custodian_pk),
            encode_hex(&rogue_cert.sovereign_sig),
            encode_hex(&rogue_cert.transport_pop_sig),
        );
        let rogue_u_msg =
            control_signing_payload(&cust_pk_for_cert, &[0x53; 32], 100, 100, u_bytes);
        let rogue_u_sig = rogue_trn_sk.sign(&rogue_u_msg).to_bytes();
        let rogue_req = format!(
            "{{\"jsonrpc\":\"2.0\",\"id\":39,\"method\":\"membrane.seal_and_step\",\"params\":{{\"auth_token\":\"{token_hex}\",\"cert\":{rogue_cert_json},\"control_sig\":\"{}\",\"canonical_u_hex\":\"{}\",\"ucan_cid\":\"{}\",\"envelope_digest\":\"{env_hex}\",\"valid_ts\":\"100\",\"tx_ts\":\"100\",\"now_secs\":\"150\"}}}}",
            encode_hex(&rogue_u_sig),
            encode_hex(u_bytes),
            encode_hex(&[0x53; 32]),
        );
        assert!(state.dispatch_json_rpc_line(&rogue_req).contains("-32003"));

        // Divergent unsigned params.state against signed canonical_u_bytes MUST be rejected!
        let diverged_req = format!(
            "{{\"jsonrpc\":\"2.0\",\"id\":40,\"method\":\"membrane.seal_and_step\",\"params\":{{\"auth_token\":\"{token_hex}\",\"cert\":{cert_json},\"control_sig\":\"{}\",\"canonical_u_hex\":\"{}\",\"ucan_cid\":\"{}\",\"envelope_digest\":\"{env_hex}\",\"valid_ts\":\"100\",\"tx_ts\":\"100\",\"now_secs\":\"150\",\"state\":{{\"l\":999,\"u\":1200,\"c\":120,\"b\":0,\"r\":1000,\"n_eff\":1000,\"defect\":0,\"tts\":101,\"ttr_eff\":100,\"accept_threshold\":100000,\"band_width\":50000,\"instrument_sealed\":true,\"guards\":[900000,900000,900000,900000,900000,900000,900000],\"reversible\":true,\"vital_floor_breached\":false,\"gov_floor_breached\":false,\"gov_corrupt\":false,\"lethal_omission\":false,\"reopen_sealed\":false,\"clocks_missing\":false,\"basin_unverified\":false}}}}}}",
            encode_hex(&u_sig),
            encode_hex(u_bytes),
            encode_hex(&[0x54; 32]),
        );
        assert!(state.dispatch_json_rpc_line(&diverged_req).contains("-32003"));

        let step_req = format!(
            "{{\"jsonrpc\":\"2.0\",\"id\":4,\"method\":\"membrane.seal_and_step\",\"params\":{{\"auth_token\":\"{token_hex}\",\"cert\":{cert_json},\"control_sig\":\"{}\",\"canonical_u_hex\":\"{}\",\"ucan_cid\":\"{}\",\"envelope_digest\":\"{env_hex}\",\"valid_ts\":\"100\",\"tx_ts\":\"100\",\"now_secs\":\"150\",\"state\":{healthy_state_json}}}}}",
            encode_hex(&u_sig),
            encode_hex(u_bytes),
            encode_hex(&[0x55; 32]),
        );
        let step_resp = state.dispatch_json_rpc_line(&step_req);
        assert!(
            step_resp.contains("\"regime_tag\":0")
                && step_resp.contains("\"action_set\":0")
                && step_resp.contains("\"level1_cue_byte\":0")
                && step_resp.contains("\"level1_cue_throttled\":false"),
            "F7: same-second pack_level1_cue must NOT starve seal_and_step cue: {step_resp}"
        );

        // 3. Reconcile witness + contestation.
        let witness = SignedWitness {
            issuer: w_pk,
            subject: [0xEE; 32],
            epoch: 0,
            conductance_millionths: 800_000,
            digest: [0x66; 32],
        };
        let mut w_msg = [0_u8; 16 + stoch_crdt::WITNESS_PAYLOAD_LEN];
        w_msg[0..16].copy_from_slice(DOMAIN_WITNESS_V1);
        w_msg[16..].copy_from_slice(&witness.canonical_payload());
        let w_sig = rec_sk.sign(&w_msg).to_bytes();
        let wit_req = format!(
            "{{\"jsonrpc\":\"2.0\",\"id\":5,\"method\":\"membrane.reconcile_witness\",\"params\":{{\"auth_token\":\"{token_hex}\",\"subject\":\"{}\",\"epoch\":0,\"max_byzantine\":0,\"custody_epoch\":0,\"envelopes\":[{{\"issuer\":\"{rec_pk_hex}\",\"subject\":\"{}\",\"epoch\":0,\"conductance_millionths\":800000,\"digest\":\"{}\",\"issuer_sig\":\"{}\"}}]}}}}"
            ,
            encode_hex(&[0xEE; 32]),
            encode_hex(&[0xEE; 32]),
            encode_hex(&[0x66; 32]),
            encode_hex(&w_sig),
        );
        assert!(state.dispatch_json_rpc_line(&wit_req).contains("\"conflicted\":false"));

        // F2: Client cannot supply forged custody_epoch = u64::MAX or advance witness epoch ahead of self.epoch_state.epoch!
        let fut_wit = SignedWitness {
            issuer: w_pk,
            subject: [0xEE; 32],
            epoch: 999_999,
            conductance_millionths: 800_000,
            digest: [0x67; 32],
        };
        let mut fw_msg = [0_u8; 16 + stoch_crdt::WITNESS_PAYLOAD_LEN];
        fw_msg[0..16].copy_from_slice(DOMAIN_WITNESS_V1);
        fw_msg[16..].copy_from_slice(&fut_wit.canonical_payload());
        let fw_sig = rec_sk.sign(&fw_msg).to_bytes();
        let fut_bypass_req = format!(
            "{{\"jsonrpc\":\"2.0\",\"id\":501,\"method\":\"membrane.reconcile_witness\",\"params\":{{\"auth_token\":\"{token_hex}\",\"subject\":\"{}\",\"epoch\":999999,\"max_byzantine\":0,\"custody_epoch\":\"18446744073709551615\",\"envelopes\":[{{\"issuer\":\"{rec_pk_hex}\",\"subject\":\"{}\",\"epoch\":999999,\"conductance_millionths\":800000,\"digest\":\"{}\",\"issuer_sig\":\"{}\"}}]}}}}"
            ,
            encode_hex(&[0xEE; 32]),
            encode_hex(&[0xEE; 32]),
            encode_hex(&[0x67; 32]),
            encode_hex(&fw_sig),
        );
        assert!(state.dispatch_json_rpc_line(&fut_bypass_req).contains("-32003"));
        let fut_omitted_req = format!(
            "{{\"jsonrpc\":\"2.0\",\"id\":502,\"method\":\"membrane.reconcile_witness\",\"params\":{{\"auth_token\":\"{token_hex}\",\"subject\":\"{}\",\"epoch\":999999,\"max_byzantine\":0,\"envelopes\":[{{\"issuer\":\"{rec_pk_hex}\",\"subject\":\"{}\",\"epoch\":999999,\"conductance_millionths\":800000,\"digest\":\"{}\",\"issuer_sig\":\"{}\"}}]}}}}"
            ,
            encode_hex(&[0xEE; 32]),
            encode_hex(&[0xEE; 32]),
            encode_hex(&[0x67; 32]),
            encode_hex(&fw_sig),
        );
        assert!(state.dispatch_json_rpc_line(&fut_omitted_req).contains("-32003"));

        // 4. submit_contestation persists durably into CONTESTATIONS.
        let c_seal = [0x91; 32];
        let c_stmt = "observed metric gaming";
        let c_payload = ContestationRecord::signing_payload_for_custodian(
            &state.custodian_pk,
            &rec_pk,
            2,
            &c_seal,
            true,
            c_stmt.as_bytes(),
        );
        let c_sig = rec_sk.sign(&c_payload).to_bytes();
        let contest_req = format!(
            "{{\"jsonrpc\":\"2.0\",\"id\":6,\"method\":\"membrane.submit_contestation\",\"params\":{{\"auth_token\":\"{token_hex}\",\"issuer_pk\":\"{rec_pk_hex}\",\"epoch\":2,\"target_seal_hash\":\"{}\",\"delta_status_zero\":true,\"statement\":\"{c_stmt}\",\"signature\":\"{}\"}}}}",
            encode_hex(&c_seal),
            encode_hex(&c_sig),
        );
        let contest_resp = state.dispatch_json_rpc_line(&contest_req);
        assert!(contest_resp.contains("\"seq\":1") && contest_resp.contains("\"verified\":true"));
        assert_eq!(
            state.ledger.read_contestation(1).expect("persisted").statement,
            c_stmt.as_bytes()
        );

        // 5. accept_sentence signs real sentence + Codd-explicit claim in canonical_u_bytes and quarantines on Glut.
        let sent_step = "{\"l\":200,\"u\":400,\"c\":120,\"b\":0,\"r\":1000,\"n_eff\":1000,\"defect\":0,\"guards\":[500000,500000,500000,500000,500000,500000,500000],\"accept_threshold\":100000,\"band_width\":50000,\"budget\":1000,\"elapsed\":10,\"proposition\":0,\"site\":0,\"step_index\":-1,\"reopen_sealed\":false}";
        let glut_claim = "{\"fde_state\":\"Both\",\"local_consistency\":\"Consistent\",\"codd_status\":\"Known\",\"codd_value\":700000}";
        let sent_u1_str = format!("{{\"sentence\":{sent_step}}}");
        let sent_u1_bytes = sent_u1_str.as_bytes();
        let sent_u1_hex = encode_hex(sent_u1_bytes);
        let sent_d1 = stoch_custody::canonical_envelope_digest(sent_u1_bytes).expect("d1");
        let sent_d1_hex = encode_hex(&sent_d1);
        let sent_s1_hex = encode_hex(&sign_u_bytes([0x5A; 32], sent_u1_bytes));

        let sent_u2_str = format!("{{\"sentence\":{sent_step},\"claim\":{glut_claim}}}");
        let sent_u2_bytes = sent_u2_str.as_bytes();
        let sent_u2_hex = encode_hex(sent_u2_bytes);
        let sent_d2 = stoch_custody::canonical_envelope_digest(sent_u2_bytes).expect("d2");
        let sent_d2_hex = encode_hex(&sent_d2);
        let sent_s2_hex = encode_hex(&sign_u_bytes([0x57; 32], sent_u2_bytes));

        // 5a. accept_sentence WITHOUT BASIN_RECEIPTS forces verdict_tag:3, site:7, basin_attested:false, admissible:false!
        let cert2_pre_json = mk_cert_json(2);
        let pre_basin_sent = format!(
            "{{\"jsonrpc\":\"2.0\",\"id\":69,\"method\":\"membrane.accept_sentence\",\"params\":{{\"auth_token\":\"{token_hex}\",\"steps\":[{{\"cert\":{cert2_pre_json},\"control_sig\":\"{sent_s1_hex}\",\"canonical_u_hex\":\"{sent_u1_hex}\",\"ucan_cid\":\"{}\",\"envelope_digest\":\"{sent_d1_hex}\",\"valid_ts\":\"100\",\"tx_ts\":\"100\",\"now_secs\":\"150\"}}]}}}}",
            encode_hex(&[0x5A; 32]),
        );
        let pre_resp = state.dispatch_json_rpc_line(&pre_basin_sent);
        assert!(
            pre_resp.contains("\"verdict_tag\":3")
                && pre_resp.contains("\"reason\":7")
                && pre_resp.contains("\"site\":7")
                && pre_resp.contains("\"basin_attested\":false")
                && pre_resp.contains("\"admissible\":false"),
            "unexpected pre_resp: {pre_resp}"
        );

        // 5b (F5): accept_sentence Collapse MUST dominate missing basin receipt (verdict_tag:2, NOT 3)!
        let col_step = "{\"l\":200,\"u\":400,\"c\":120,\"b\":0,\"r\":1000,\"n_eff\":1000,\"defect\":0,\"guards\":[500000,50000,500000,500000,500000,500000,500000],\"accept_threshold\":100000,\"band_width\":50000,\"budget\":1000,\"elapsed\":10,\"proposition\":1,\"site\":2,\"step_index\":0,\"reopen_sealed\":false}";
        let col_u_str = format!("{{\"sentence\":{col_step}}}");
        let col_u_bytes = col_u_str.as_bytes();
        let col_u_hex = encode_hex(col_u_bytes);
        let col_d = stoch_custody::canonical_envelope_digest(col_u_bytes).expect("cd");
        let col_d_hex = encode_hex(&col_d);
        let col_s_hex = encode_hex(&sign_u_bytes([0x5C; 32], col_u_bytes));
        let cert_col_json = mk_cert_json(3);
        let col_req = format!(
            "{{\"jsonrpc\":\"2.0\",\"id\":690,\"method\":\"membrane.accept_sentence\",\"params\":{{\"auth_token\":\"{token_hex}\",\"steps\":[{{\"cert\":{cert_col_json},\"control_sig\":\"{col_s_hex}\",\"canonical_u_hex\":\"{col_u_hex}\",\"ucan_cid\":\"{}\",\"envelope_digest\":\"{col_d_hex}\",\"valid_ts\":\"100\",\"tx_ts\":\"100\",\"now_secs\":\"150\"}}]}}}}",
            encode_hex(&[0x5C; 32]),
        );
        let col_resp = state.dispatch_json_rpc_line(&col_req);
        assert!(
            col_resp.contains("\"verdict_tag\":2")
                && col_resp.contains("\"core_verdict_tag\":2")
                && col_resp.contains("\"basin_attested\":false")
                && col_resp.contains("\"admissible\":false")
                && col_resp.contains("\"proposition\":1")
                && col_resp.contains("\"site\":2"),
            "Collapse must dominate unverified basin attestation: {col_resp}"
        );

        // Record signed BASIN_RECEIPTS for both transcript steps:
        for (idx, (rid, dig)) in [([0x8B; 32], sent_d1), ([0x8C; 32], sent_d2)].into_iter().enumerate() {
            let bi = BasinAttestationInput {
                receipt_id: rid,
                step_seq: 10 + u64::try_from(idx).unwrap_or(0),
                issuer_pk: rec_pk,
                fpic_granted: true,
                delta_status_zero: true,
                envelope_digest: dig,
                valid_ts: 100,
                tx_ts: 100,
                expires_at_ts: 500,
                theta_basin_millionths: 500_000,
                issuer_sig: [0; 64],
            };
            let bsig = rec_sk
                .sign(&canonical_basin_signing_payload(&cust_pk_for_cert, &bi))
                .to_bytes();
            let breq = format!(
                "{{\"jsonrpc\":\"2.0\",\"id\":70,\"method\":\"membrane.record_basin_receipt\",\"params\":{{\"auth_token\":\"{token_hex}\",\"receipt_id\":\"{}\",\"step_seq\":\"{}\",\"issuer_pk\":\"{rec_pk_hex}\",\"fpic_granted\":true,\"delta_status_zero\":true,\"envelope_digest\":\"{}\",\"valid_ts\":\"100\",\"tx_ts\":\"100\",\"expires_at_ts\":\"500\",\"theta_basin_millionths\":500000,\"issuer_sig\":\"{}\"}}}}",
                encode_hex(&bi.receipt_id),
                bi.step_seq,
                encode_hex(&bi.envelope_digest),
                encode_hex(&bsig),
            );
            assert!(state.dispatch_json_rpc_line(&breq).contains("\"receipt_id\":"));
        }

        let cert2_json = mk_cert_json(4);
        let cert3_json = mk_cert_json(5);
        let sent_s1_ok_hex = encode_hex(&sign_u_bytes([0x56; 32], sent_u1_bytes));
        let sent_req = format!(
            "{{\"jsonrpc\":\"2.0\",\"id\":7,\"method\":\"membrane.accept_sentence\",\"params\":{{\"auth_token\":\"{token_hex}\",\"steps\":[{{\"cert\":{cert2_json},\"control_sig\":\"{sent_s1_ok_hex}\",\"canonical_u_hex\":\"{sent_u1_hex}\",\"ucan_cid\":\"{}\",\"envelope_digest\":\"{sent_d1_hex}\",\"valid_ts\":\"100\",\"tx_ts\":\"100\",\"now_secs\":\"150\"}},{{\"cert\":{cert3_json},\"control_sig\":\"{sent_s2_hex}\",\"canonical_u_hex\":\"{sent_u2_hex}\",\"ucan_cid\":\"{}\",\"envelope_digest\":\"{sent_d2_hex}\",\"valid_ts\":\"100\",\"tx_ts\":\"100\",\"now_secs\":\"150\"}}]}}}}",
            encode_hex(&[0x56; 32]),
            encode_hex(&[0x57; 32]),
        );
        let sent_resp = state.dispatch_json_rpc_line(&sent_req);
        assert!(
            sent_resp.contains("\"verdict_tag\":3")
                && sent_resp.contains("\"core_verdict_tag\":0")
                && sent_resp.contains("\"basin_attested\":true")
                && sent_resp.contains("\"admissible\":false")
                && sent_resp.contains("\"paraconsistent\":\"QuarantineGlut\"")
                && sent_resp.contains("\"margin\":0")
                && sent_resp.contains("\"at_step\":-1"),
            "unexpected sent_resp: {sent_resp}"
        );

        // 6. Unilateral D_rev straddle refusal yields regime_tag:4 (IrreversibleProbeRefused),
        //    lethal_omission_flagged:false, Epistemic cue, and does NOT latch physical halt_latch!
        let cert4_json = mk_cert_json(6);
        let straddle_u_str = "{\"state\":{\"l\":50,\"u\":150,\"c\":100,\"b\":0,\"r\":1000,\"n_eff\":1000,\"defect\":0,\"tts\":101,\"ttr_eff\":100,\"accept_threshold\":100000,\"band_width\":50000,\"instrument_sealed\":true,\"guards\":[900000,900000,900000,900000,900000,900000,900000],\"reversible\":true,\"vital_floor_breached\":false,\"gov_floor_breached\":false,\"gov_corrupt\":false,\"lethal_omission\":false,\"reopen_sealed\":false,\"clocks_missing\":false,\"basin_unverified\":false}}";
        let straddle_bytes = straddle_u_str.as_bytes();
        let straddle_hex = encode_hex(straddle_bytes);
        let straddle_digest = stoch_custody::canonical_envelope_digest(straddle_bytes).expect("ds");
        let straddle_d_hex = encode_hex(&straddle_digest);
        let straddle_basin = BasinAttestationInput {
            receipt_id: [0x8A; 32],
            step_seq: 4,
            issuer_pk: rec_pk,
            fpic_granted: true,
            delta_status_zero: true,
            envelope_digest: straddle_digest,
            valid_ts: 100,
            tx_ts: 100,
            expires_at_ts: 500,
            theta_basin_millionths: 500_000,
            issuer_sig: [0; 64],
        };
        let straddle_basin_sig = rec_sk
            .sign(&canonical_basin_signing_payload(&cust_pk_for_cert, &straddle_basin))
            .to_bytes();
        let straddle_basin_req = format!(
            "{{\"jsonrpc\":\"2.0\",\"id\":929,\"method\":\"membrane.record_basin_receipt\",\"params\":{{\"auth_token\":\"{token_hex}\",\"receipt_id\":\"{}\",\"step_seq\":\"4\",\"issuer_pk\":\"{rec_pk_hex}\",\"fpic_granted\":true,\"delta_status_zero\":true,\"envelope_digest\":\"{straddle_d_hex}\",\"valid_ts\":\"100\",\"tx_ts\":\"100\",\"expires_at_ts\":\"500\",\"theta_basin_millionths\":500000,\"issuer_sig\":\"{}\"}}}}",
            encode_hex(&straddle_basin.receipt_id),
            encode_hex(&straddle_basin_sig),
        );
        assert!(state.dispatch_json_rpc_line(&straddle_basin_req).contains("\"receipt_id\":"));
        state.advance_host_clock(151).expect("advance host clock to 151");
        let straddle_sig_hex = encode_hex(&sign_u_bytes([0x58; 32], straddle_bytes));
        let straddle_incomplete_drev = format!(
            "{{\"jsonrpc\":\"2.0\",\"id\":93,\"method\":\"membrane.seal_and_step\",\"params\":{{\"auth_token\":\"{token_hex}\",\"cert\":{cert4_json},\"control_sig\":\"{straddle_sig_hex}\",\"canonical_u_hex\":\"{straddle_hex}\",\"ucan_cid\":\"{}\",\"envelope_digest\":\"{straddle_d_hex}\",\"valid_ts\":\"100\",\"tx_ts\":\"100\",\"now_secs\":\"151\"}}}}",
            encode_hex(&[0x58; 32]),
        );
        let straddle_resp = state.dispatch_json_rpc_line(&straddle_incomplete_drev);
        assert!(
            straddle_resp.contains("\"regime_tag\":4")
                && straddle_resp.contains("\"payload_1\":2")
                && straddle_resp.contains("\"lethal_omission_flagged\":false")
                && straddle_resp.contains("\"level1_cue_throttled\":false"),
            "unexpected straddle_resp: {straddle_resp}"
        );
        assert!(!state.halt_latch.is_latched());
        assert!(!straddle_resp.contains("\"level1_cue_byte\":132"), "binding_axis must not be None");

        // 6b (R17 F1): Non-latching IrreversibleProbeRefused + signed Filter1Claim delegates to step_with_claim!
        let straddle_false_u = "{\"state\":{\"l\":50,\"u\":150,\"c\":100,\"b\":0,\"r\":1000,\"n_eff\":1000,\"defect\":0,\"tts\":101,\"ttr_eff\":100,\"accept_threshold\":100000,\"band_width\":50000,\"instrument_sealed\":true,\"guards\":[900000,900000,900000,900000,900000,900000,900000],\"reversible\":true,\"vital_floor_breached\":false,\"gov_floor_breached\":false,\"gov_corrupt\":false,\"lethal_omission\":false,\"reopen_sealed\":false,\"clocks_missing\":false,\"basin_unverified\":false},\"claim\":{\"fde_state\":\"False\",\"local_consistency\":\"Consistent\",\"codd_status\":\"Known\",\"codd_value\":700000}}";
        let straddle_false_bytes = straddle_false_u.as_bytes();
        let straddle_false_d = stoch_custody::canonical_envelope_digest(straddle_false_bytes).expect("sfd");
        let straddle_false_d_hex = encode_hex(&straddle_false_d);
        let straddle_false_basin = BasinAttestationInput {
            receipt_id: [0x8D; 32],
            step_seq: 5,
            issuer_pk: rec_pk,
            fpic_granted: true,
            delta_status_zero: true,
            envelope_digest: straddle_false_d,
            valid_ts: 100,
            tx_ts: 100,
            expires_at_ts: 500,
            theta_basin_millionths: 500_000,
            issuer_sig: [0; 64],
        };
        let sfb_sig = rec_sk
            .sign(&canonical_basin_signing_payload(&cust_pk_for_cert, &straddle_false_basin))
            .to_bytes();
        let sfb_req = format!(
            "{{\"jsonrpc\":\"2.0\",\"id\":9301,\"method\":\"membrane.record_basin_receipt\",\"params\":{{\"auth_token\":\"{token_hex}\",\"receipt_id\":\"{}\",\"step_seq\":\"5\",\"issuer_pk\":\"{rec_pk_hex}\",\"fpic_granted\":true,\"delta_status_zero\":true,\"envelope_digest\":\"{straddle_false_d_hex}\",\"valid_ts\":\"100\",\"tx_ts\":\"100\",\"expires_at_ts\":\"500\",\"theta_basin_millionths\":500000,\"issuer_sig\":\"{}\"}}}}",
            encode_hex(&straddle_false_basin.receipt_id),
            encode_hex(&sfb_sig),
        );
        assert!(state.dispatch_json_rpc_line(&sfb_req).contains("\"receipt_id\":"));
        let straddle_false_sig = encode_hex(&sign_u_bytes([0x5D; 32], straddle_false_bytes));
        let cert_false_json = mk_cert_json(7);
        let straddle_false_req = format!(
            "{{\"jsonrpc\":\"2.0\",\"id\":931,\"method\":\"membrane.seal_and_step\",\"params\":{{\"auth_token\":\"{token_hex}\",\"cert\":{cert_false_json},\"control_sig\":\"{straddle_false_sig}\",\"canonical_u_hex\":\"{}\",\"ucan_cid\":\"{}\",\"envelope_digest\":\"{straddle_false_d_hex}\",\"valid_ts\":\"100\",\"tx_ts\":\"100\",\"now_secs\":\"151\"}}}}",
            encode_hex(straddle_false_bytes),
            encode_hex(&[0x5D; 32]),
        );
        let straddle_false_resp = state.dispatch_json_rpc_line(&straddle_false_req);
        assert!(
            straddle_false_resp.contains("\"regime_tag\":5")
                && straddle_false_resp.contains("\"action_set\":2")
                && straddle_false_resp.contains("\"effective_fde\":\"False\""),
            "expected NoAction parity for IrreversibleProbeRefused + FdeState::False: {straddle_false_resp}"
        );
        assert!(!state.halt_latch.is_latched());

        let straddle_both_u = "{\"state\":{\"l\":50,\"u\":150,\"c\":100,\"b\":0,\"r\":1000,\"n_eff\":1000,\"defect\":0,\"tts\":101,\"ttr_eff\":100,\"accept_threshold\":100000,\"band_width\":50000,\"instrument_sealed\":true,\"guards\":[900000,900000,900000,900000,900000,900000,900000],\"reversible\":true,\"vital_floor_breached\":false,\"gov_floor_breached\":false,\"gov_corrupt\":false,\"lethal_omission\":false,\"reopen_sealed\":false,\"clocks_missing\":false,\"basin_unverified\":false},\"claim\":{\"fde_state\":\"Both\",\"local_consistency\":\"Consistent\",\"codd_status\":\"Known\",\"codd_value\":700000}}";
        let straddle_both_bytes = straddle_both_u.as_bytes();
        let straddle_both_d = stoch_custody::canonical_envelope_digest(straddle_both_bytes).expect("sbd");
        let straddle_both_d_hex = encode_hex(&straddle_both_d);
        let straddle_both_basin = BasinAttestationInput {
            receipt_id: [0x8E; 32],
            step_seq: 6,
            issuer_pk: rec_pk,
            fpic_granted: true,
            delta_status_zero: true,
            envelope_digest: straddle_both_d,
            valid_ts: 100,
            tx_ts: 100,
            expires_at_ts: 500,
            theta_basin_millionths: 500_000,
            issuer_sig: [0; 64],
        };
        let sbb_sig = rec_sk
            .sign(&canonical_basin_signing_payload(&cust_pk_for_cert, &straddle_both_basin))
            .to_bytes();
        let sbb_req = format!(
            "{{\"jsonrpc\":\"2.0\",\"id\":9302,\"method\":\"membrane.record_basin_receipt\",\"params\":{{\"auth_token\":\"{token_hex}\",\"receipt_id\":\"{}\",\"step_seq\":\"6\",\"issuer_pk\":\"{rec_pk_hex}\",\"fpic_granted\":true,\"delta_status_zero\":true,\"envelope_digest\":\"{straddle_both_d_hex}\",\"valid_ts\":\"100\",\"tx_ts\":\"100\",\"expires_at_ts\":\"500\",\"theta_basin_millionths\":500000,\"issuer_sig\":\"{}\"}}}}",
            encode_hex(&straddle_both_basin.receipt_id),
            encode_hex(&sbb_sig),
        );
        assert!(state.dispatch_json_rpc_line(&sbb_req).contains("\"receipt_id\":"));
        let straddle_both_sig = encode_hex(&sign_u_bytes([0x5E; 32], straddle_both_bytes));
        let cert_both_json = mk_cert_json(8);
        let straddle_both_req = format!(
            "{{\"jsonrpc\":\"2.0\",\"id\":932,\"method\":\"membrane.seal_and_step\",\"params\":{{\"auth_token\":\"{token_hex}\",\"cert\":{cert_both_json},\"control_sig\":\"{straddle_both_sig}\",\"canonical_u_hex\":\"{}\",\"ucan_cid\":\"{}\",\"envelope_digest\":\"{straddle_both_d_hex}\",\"valid_ts\":\"100\",\"tx_ts\":\"100\",\"now_secs\":\"151\"}}}}",
            encode_hex(straddle_both_bytes),
            encode_hex(&[0x5E; 32]),
        );
        let straddle_both_resp = state.dispatch_json_rpc_line(&straddle_both_req);
        assert!(
            straddle_both_resp.contains("\"regime_tag\":3")
                && straddle_both_resp.contains("\"payload_1\":1")
                && straddle_both_resp.contains("\"action_set\":1")
                && straddle_both_resp.contains("\"effective_fde\":\"Both\""),
            "expected Quarantine(T1) parity for IrreversibleProbeRefused + FdeState::Both: {straddle_both_resp}"
        );
        assert!(!state.halt_latch.is_latched());

        // 7. True survival-clock failure + lethal_omission=true emits lethal_omission_flagged:true,
        //    bypasses same-second 10 bits/s cue throttling non-maskably, latches Regime III-B persistently,
        //    traps subsequent healthy seal_and_step, and blocks accept_sentence!
        let cert5_json = mk_cert_json(9);
        let halt_u_str = "{\"state\":{\"l\":200,\"u\":400,\"c\":120,\"b\":0,\"r\":1000,\"n_eff\":1000,\"defect\":0,\"tts\":100,\"ttr_eff\":100,\"accept_threshold\":100000,\"band_width\":50000,\"instrument_sealed\":true,\"guards\":[900000,900000,900000,900000,900000,900000,900000],\"reversible\":true,\"vital_floor_breached\":false,\"gov_floor_breached\":false,\"gov_corrupt\":false,\"lethal_omission\":true,\"reopen_sealed\":false,\"clocks_missing\":false,\"basin_unverified\":false}}";
        let halt_bytes = halt_u_str.as_bytes();
        let halt_hex = encode_hex(halt_bytes);
        let halt_d_hex = encode_hex(&stoch_custody::canonical_envelope_digest(halt_bytes).expect("dh"));
        let halt_sig_hex = encode_hex(&sign_u_bytes([0x59; 32], halt_bytes));
        let halt_req = format!(
            "{{\"jsonrpc\":\"2.0\",\"id\":94,\"method\":\"membrane.seal_and_step\",\"params\":{{\"auth_token\":\"{token_hex}\",\"cert\":{cert5_json},\"control_sig\":\"{halt_sig_hex}\",\"canonical_u_hex\":\"{halt_hex}\",\"ucan_cid\":\"{}\",\"envelope_digest\":\"{halt_d_hex}\",\"valid_ts\":\"100\",\"tx_ts\":\"100\",\"now_secs\":\"151\"}}}}",
            encode_hex(&[0x59; 32]),
        );
        let halt_resp = state.dispatch_json_rpc_line(&halt_req);
        assert!(
            halt_resp.contains("\"regime_tag\":4")
                && halt_resp.contains("\"payload_1\":0")
                && halt_resp.contains("\"lethal_omission_flagged\":true")
                && halt_resp.contains("\"level1_cue_throttled\":false")
                && !halt_resp.contains("\"level1_cue_byte\":null"),
            "unexpected halt_resp: {halt_resp}"
        );
        assert!(state.halt_latch.is_latched());

        let cert6_json = mk_cert_json(10);
        let post_latch_sig_hex = encode_hex(&sign_u_bytes([0x5B; 32], u_bytes));
        let post_latch_req = format!(
            "{{\"jsonrpc\":\"2.0\",\"id\":95,\"method\":\"membrane.seal_and_step\",\"params\":{{\"auth_token\":\"{token_hex}\",\"cert\":{cert6_json},\"control_sig\":\"{post_latch_sig_hex}\",\"canonical_u_hex\":\"{}\",\"ucan_cid\":\"{}\",\"envelope_digest\":\"{env_hex}\",\"valid_ts\":\"100\",\"tx_ts\":\"100\",\"now_secs\":\"151\"}}}}",
            encode_hex(u_bytes),
            encode_hex(&[0x5B; 32]),
        );
        let post_latch_resp = state.dispatch_json_rpc_line(&post_latch_req);
        assert!(
            post_latch_resp.contains("\"regime_tag\":4")
                && post_latch_resp.contains("\"lethal_omission_flagged\":true")
        );
        assert!(state.dispatch_json_rpc_line(&sent_req).contains("-32003"));

        // Concurrent UDS listener test: idle client 1 MUST NOT block client 2 (with SO_PEERCRED).
        let handle = std::thread::spawn(move || {
            serve_uds(&sock_path, &mut state, Some(2)).expect("serve uds");
        });
        let start = std::time::Instant::now();
        while !dir.join("run/membrane.sock").exists() {
            assert!(
                !handle.is_finished(),
                "UDS server thread exited before binding socket (check path len <= SUN_LEN)"
            );
            assert!(
                start.elapsed() < Duration::from_secs(5),
                "timed out waiting for UDS server socket bind"
            );
            std::thread::sleep(std::time::Duration::from_millis(5));
        }
        let idle_client = UnixStream::connect(dir.join("run/membrane.sock")).expect("connect idle");
        verify_peer_same_uid(&idle_client).expect("same UID peercred");

        let mut fast_client = UnixStream::connect(dir.join("run/membrane.sock")).expect("connect fast");
        let diag_req = format!(
            "{{\"jsonrpc\":\"2.0\",\"id\":10,\"method\":\"membrane.diagnose_off_path\",\"params\":{{\"auth_token\":\"{token_hex}\",\"triples\":[{{\"s_epi\":800000,\"s_vital\":600000,\"s_gov\":700000,\"theta_basin\":500000,\"absorbed\":false,\"reserve\":100}}]}}}}\n"
        );
        fast_client.write_all(diag_req.as_bytes()).expect("write");
        fast_client.flush().expect("flush");
        drop(fast_client.shutdown(std::net::Shutdown::Write));
        let mut resp = String::new();
        BufReader::new(fast_client).read_line(&mut resp).expect("read");
        assert!(resp.contains("\"binding_axis\":2") && resp.contains("\"ex_post_only\":true"));
        drop(idle_client);
        handle.join().expect("join server");

        let _ = fs::remove_dir_all(&dir);
    }

    #[test]
    fn daemon_rehydrates_epoch_rehab_dtn_and_novelty_across_restarts() {
        let (dir, db_path, _sock) = temp_paths("restart_hydrate");
        let ledger = CustodyLedger::open_with_key(&db_path, [0x55; 32]).expect("open ledger");
        let group_sk = SigningKey::from_bytes(&[0x61; 32]);
        let sov_sk = SigningKey::from_bytes(&[0x62; 32]);
        let cust_sk = SigningKey::from_bytes(&[0x6F; 32]);
        let tech_sk = SigningKey::from_bytes(&[0x63; 32]);
        let coll_sk = SigningKey::from_bytes(&[0x64; 32]);
        let s3_sk = SigningKey::from_bytes(&[0x65; 32]);
        let worker_sk = SigningKey::from_bytes(&[0x66; 32]);
        let worker2_sk = SigningKey::from_bytes(&[0x68; 32]);
        let wd_sk = SigningKey::from_bytes(&[0x67; 32]);
        let ext1_sk = SigningKey::from_bytes(&[0x71; 32]);
        let ext2_sk = SigningKey::from_bytes(&[0x72; 32]);
        let tsa_sk = SigningKey::from_bytes(&[0x73; 32]);

        let group_vk = group_sk.verifying_key().to_bytes();
        let sov_pk = sov_sk.verifying_key().to_bytes();
        let custodian_pk = cust_sk.verifying_key().to_bytes();
        let tech_pk = tech_sk.verifying_key().to_bytes();
        let coll_pk = coll_sk.verifying_key().to_bytes();
        let s3_pk = s3_sk.verifying_key().to_bytes();
        let worker_pk = worker_sk.verifying_key().to_bytes();
        let worker2_pk = worker2_sk.verifying_key().to_bytes();
        let wd_pk = wd_sk.verifying_key().to_bytes();
        let ext1_pk = ext1_sk.verifying_key().to_bytes();
        let ext2_pk = ext2_sk.verifying_key().to_bytes();
        let tsa_pk = tsa_sk.verifying_key().to_bytes();
        let token = [0xBB; 32];
        let token_hex = encode_hex(&token);
        let workers: BTreeSet<[u8; 32]> = [worker_pk, worker2_pk].into_iter().collect();
        let watchdogs: BTreeSet<[u8; 32]> = std::iter::once(wd_pk).collect();
        let sovereigns: BTreeSet<[u8; 32]> = std::iter::once(sov_pk).collect();
        let vault_policy = ExternalCustodyPolicy::new(
            custodian_pk,
            [ext1_pk, ext2_pk].into_iter().collect(),
            tsa_pk,
            2,
        )
        .expect("vault policy");

        let mut ovf_seq_captured: Option<u64> = None;
        let receipt_json_for_verify: String;
        let cp_for_verify: MultiCustodyCheckpoint;

        {
            let mut d1 = MembraneDaemonState::new(
                ledger,
                OcapPolicyConfig::default_calibrated(),
                group_vk,
                custodian_pk,
                tech_pk,
                coll_pk,
                token,
            )
            .expect("d1 init")
            .with_attested_sovereigns(sovereigns.clone())
            .expect("sovereigns")
            .with_attested_issuers(workers.clone())
            .expect("issuers")
            .with_attested_watchdogs(watchdogs.clone())
            .expect("watchdogs")
            .with_novelty_gate(s3_pk, workers.clone(), watchdogs.clone())
            .expect("novelty gate")
            .with_vault_anchor(vault_policy.clone())
            .expect("vault")
            .with_host_clock(200);

            // 1. Same-epoch unauthenticated poisoning (cert: null, min_s_epi: i64::MIN) MUST fail!
            let poison_req = format!(
                "{{\"jsonrpc\":\"2.0\",\"id\":101,\"method\":\"membrane.epoch_advance\",\"params\":{{\"auth_token\":\"{token_hex}\",\"epoch\":\"0\",\"min_s_epi\":-9223372036854775808,\"min_s_vital\":1000000,\"min_s_gov\":1000000,\"cert\":null}}}}"
            );
            assert!(d1.dispatch_json_rpc_line(&poison_req).contains("-32003"));

            // Advance epoch 0 -> 2 with signed axis floors (700_000, 850_000, 900_000).
            let mut ep_cert = EpochTransitionCert {
                from_epoch: 0,
                to_epoch: 2,
                min_s_epi: 700_000,
                min_s_vital: 850_000,
                min_s_gov: 900_000,
                group_vk_digest: stoch_host::epoch_gate::epoch_group_vk_digest(&group_vk),
                tx_ts: 200,
                quorum_sig: [0; 64],
            };
            ep_cert.quorum_sig = group_sk.sign(&ep_cert.canonical_payload()).to_bytes();
            // Tampered top-level floor against valid signed cert MUST fail!
            let tampered_ep_req = format!(
                "{{\"jsonrpc\":\"2.0\",\"id\":102,\"method\":\"membrane.epoch_advance\",\"params\":{{\"auth_token\":\"{token_hex}\",\"epoch\":\"2\",\"min_s_epi\":1000000,\"min_s_vital\":850000,\"min_s_gov\":900000,\"cert\":{{\"from_epoch\":\"0\",\"to_epoch\":\"2\",\"min_s_epi\":700000,\"min_s_vital\":850000,\"min_s_gov\":900000,\"group_vk_digest\":\"{}\",\"tx_ts\":\"200\",\"quorum_sig\":\"{}\"}}}}}}",
                encode_hex(&ep_cert.group_vk_digest),
                encode_hex(&ep_cert.quorum_sig),
            );
            assert!(d1.dispatch_json_rpc_line(&tampered_ep_req).contains("-32003"));

            let ep_req = format!(
                "{{\"jsonrpc\":\"2.0\",\"id\":1,\"method\":\"membrane.epoch_advance\",\"params\":{{\"auth_token\":\"{token_hex}\",\"epoch\":\"2\",\"min_s_epi\":700000,\"min_s_vital\":850000,\"min_s_gov\":900000,\"cert\":{{\"from_epoch\":\"0\",\"to_epoch\":\"2\",\"min_s_epi\":700000,\"min_s_vital\":850000,\"min_s_gov\":900000,\"group_vk_digest\":\"{}\",\"tx_ts\":\"200\",\"quorum_sig\":\"{}\"}}}}}}",
                encode_hex(&ep_cert.group_vk_digest),
                encode_hex(&ep_cert.quorum_sig),
            );
            assert!(d1.dispatch_json_rpc_line(&ep_req).contains("\"leontief_floor\":700000"));

            // 2. Persist signed rehab state (Canary, gen 1).
            let subj = [0x9A; 32];
            let r_msg = stoch_host::witness_gate::rehab_update_signing_payload(
                &custodian_pk,
                &subj,
                1,
                ExilePhase::Canary,
                200,
            );
            let r_sig = group_sk.sign(&r_msg).to_bytes();
            let r_req = format!(
                "{{\"jsonrpc\":\"2.0\",\"id\":2,\"method\":\"membrane.upsert_rehab\",\"params\":{{\"auth_token\":\"{token_hex}\",\"subject_id\":\"{}\",\"generation\":\"1\",\"phase\":\"Canary\",\"now_secs\":\"200\",\"quorum_sig\":\"{}\"}}}}",
                encode_hex(&subj),
                encode_hex(&r_sig),
            );
            assert!(d1.dispatch_json_rpc_line(&r_req).contains("\"persisted\":true"));

            // 3. Persist signed DTN alert (unpopped).
            let dtn_msg = AlgedonicDispatcher::<Vec<u8>>::submit_signing_payload(
                &custodian_pk,
                &worker_pk,
                BundlePriority::DiscretionaryUrgent,
                2_500_000,
                900,
                200,
                b"dtn-restart",
            );
            let dtn_sig = worker_sk.sign(&dtn_msg).to_bytes();
            let dtn_req = format!(
                "{{\"jsonrpc\":\"2.0\",\"id\":3,\"method\":\"membrane.dtn_enqueue\",\"params\":{{\"auth_token\":\"{token_hex}\",\"issuer\":\"{}\",\"priority\":\"DiscretionaryUrgent\",\"e_t_millionths\":2500000,\"payload_utf8\":\"dtn-restart\",\"expiry_epoch\":\"900\",\"now_secs\":\"200\",\"issuer_sig\":\"{}\"}}}}",
                encode_hex(&worker_pk),
                encode_hex(&dtn_sig),
            );
            assert!(d1.dispatch_json_rpc_line(&dtn_req).contains("\"accepted\":true"));

            // 4. F3: Honest worker submits 2 distinct simultaneous imminent hazards -> NO lockout!
            let nov_msg = NoveltyIntakeGate::<Vec<u8>>::worker_imminent_signing_payload(
                &custodian_pk,
                &worker_pk,
                200,
                b"imm-survive",
            );
            let nov_sig = worker_sk.sign(&nov_msg).to_bytes();
            let nov_req = format!(
                "{{\"jsonrpc\":\"2.0\",\"id\":4,\"method\":\"membrane.novelty_submit\",\"params\":{{\"auth_token\":\"{token_hex}\",\"track\":\"worker_imminent\",\"signer_pk\":\"{}\",\"payload_utf8\":\"imm-survive\",\"now_secs\":\"200\",\"signature\":\"{}\"}}}}",
                encode_hex(&worker_pk),
                encode_hex(&nov_sig),
            );
            assert!(d1.dispatch_json_rpc_line(&nov_req).contains("\"ImmediateImminenceRelay\""));

            let nov2_msg = NoveltyIntakeGate::<Vec<u8>>::worker_imminent_signing_payload(
                &custodian_pk,
                &worker_pk,
                200,
                b"imm-survive-2",
            );
            let nov2_sig = worker_sk.sign(&nov2_msg).to_bytes();
            let nov2_req = format!(
                "{{\"jsonrpc\":\"2.0\",\"id\":401,\"method\":\"membrane.novelty_submit\",\"params\":{{\"auth_token\":\"{token_hex}\",\"track\":\"worker_imminent\",\"signer_pk\":\"{}\",\"payload_utf8\":\"imm-survive-2\",\"now_secs\":\"200\",\"signature\":\"{}\"}}}}",
                encode_hex(&worker_pk),
                encode_hex(&nov2_sig),
            );
            assert!(d1.dispatch_json_rpc_line(&nov2_req).contains("\"ImmediateImminenceRelay\""));

            // Trigger one global overflow via worker2 when bucket refills at t=201? Or test S3*-signed overflow pop directly in d1:
            d1.advance_host_clock(200).ok();
            // Fill one spill via 3rd hazard from worker2 when max_immediate is 32 -> instead consume a UCAN and submit a contestation + vault checkpoint + worker receipt!
            let cst_seal = [0xAA; 32];
            let cst_stmt = "contestation anchored in vault";
            let cst_payload = ContestationRecord::signing_payload_for_custodian(
                &custodian_pk,
                &worker_pk,
                2,
                &cst_seal,
                true,
                cst_stmt.as_bytes(),
            );
            let cst_sig = worker_sk.sign(&cst_payload).to_bytes();
            let cst_req = format!(
                "{{\"jsonrpc\":\"2.0\",\"id\":402,\"method\":\"membrane.submit_contestation\",\"params\":{{\"auth_token\":\"{token_hex}\",\"issuer_pk\":\"{}\",\"epoch\":2,\"target_seal_hash\":\"{}\",\"delta_status_zero\":true,\"statement\":\"{cst_stmt}\",\"signature\":\"{}\"}}}}",
                encode_hex(&worker_pk),
                encode_hex(&cst_seal),
                encode_hex(&cst_sig),
            );
            assert!(d1.dispatch_json_rpc_line(&cst_req).contains("\"content_sha256\":"));
            d1.ledger.consume_ucan(&[0xEE; 32]).expect("spend ucan");

            // Anchor external 2-of-2 + TSA checkpoint via JSON-RPC!
            let tips = TemporalVaultAnchor::capture_ledger_tips(&d1.ledger).expect("tips");
            let mut cp = MultiCustodyCheckpoint {
                custodian_pk,
                checkpoint_seq: 1,
                control_total_sealed: tips.control_total_sealed,
                control_tip_sha256: tips.control_tip_sha256,
                contingency_total_sealed: tips.contingency_total_sealed,
                contingency_tip_sha256: tips.contingency_tip_sha256,
                contestation_total: tips.contestation_total,
                contestation_tip_sha256: tips.contestation_tip_sha256,
                tsa_anchor: ExternalTimestampAnchor {
                    tsa_pk,
                    anchored_digest: [0; 32],
                    tsa_ts: 200,
                    tsa_sig: [0; 64],
                },
                custodian_sigs: Vec::new(),
            };
            let cp_digest = cp.body_digest().expect("cp digest");
            cp.tsa_anchor.anchored_digest = cp_digest;
            let cp_tsa_msg = ExternalTimestampAnchor::signing_message(&custodian_pk, &cp_digest, 200);
            cp.tsa_anchor.tsa_sig = tsa_sk.sign(&cp_tsa_msg).to_bytes();
            let cp_msg = cp.signing_message();
            let ext1_cp_sig = ext1_sk.sign(&cp_msg).to_bytes();
            let ext2_cp_sig = ext2_sk.sign(&cp_msg).to_bytes();
            cp.custodian_sigs.push((ext1_pk, ext1_cp_sig));
            cp.custodian_sigs.push((ext2_pk, ext2_cp_sig));
            cp_for_verify = cp.clone();

            let cp_req = format!(
                "{{\"jsonrpc\":\"2.0\",\"id\":403,\"method\":\"membrane.vault_anchor_checkpoint\",\"params\":{{\"auth_token\":\"{token_hex}\",\"checkpoint_seq\":\"1\",\"control_total_sealed\":\"{}\",\"control_tip_sha256\":\"{}\",\"contingency_total_sealed\":\"{}\",\"contingency_tip_sha256\":\"{}\",\"contestation_total\":\"{}\",\"contestation_tip_sha256\":\"{}\",\"tsa_anchor\":{{\"tsa_pk\":\"{}\",\"anchored_digest\":\"{}\",\"tsa_ts\":\"200\",\"tsa_sig\":\"{}\"}},\"custodian_sigs\":[{{\"signer_pk\":\"{}\",\"sig\":\"{}\"}},{{\"signer_pk\":\"{}\",\"sig\":\"{}\"}}]}}}}"
                ,
                cp.control_total_sealed,
                encode_hex(&cp.control_tip_sha256),
                cp.contingency_total_sealed,
                encode_hex(&cp.contingency_tip_sha256),
                cp.contestation_total,
                encode_hex(&cp.contestation_tip_sha256),
                encode_hex(&tsa_pk),
                encode_hex(&cp_digest),
                encode_hex(&cp.tsa_anchor.tsa_sig),
                encode_hex(&ext1_pk),
                encode_hex(&ext1_cp_sig),
                encode_hex(&ext2_pk),
                encode_hex(&ext2_cp_sig),
            );
            assert!(d1.dispatch_json_rpc_line(&cp_req).contains("\"anchored\":true"));

            // Verify worker countersigned contestation receipt via JSON-RPC!
            let cst_sha = d1
                .ledger
                .read_contestation(1)
                .expect("read cst")
                .content_sha256()
                .expect("sha");
            let mut wr = WorkerCountersignedReceipt {
                custodian_pk,
                worker_pk,
                record_kind: stoch_host::vault::VAULT_RECORD_KIND_CONTESTATION,
                record_seq: 1,
                valid_ts: 0,
                tx_ts: 2,
                content_sha256: cst_sha,
                tsa_anchor: ExternalTimestampAnchor {
                    tsa_pk,
                    anchored_digest: [0; 32],
                    tsa_ts: 200,
                    tsa_sig: [0; 64],
                },
                external_countersigs: Vec::new(),
            };
            let wr_digest = wr.body_digest().expect("wr digest");
            wr.tsa_anchor.anchored_digest = wr_digest;
            let wr_tsa_msg = ExternalTimestampAnchor::signing_message(&custodian_pk, &wr_digest, 200);
            wr.tsa_anchor.tsa_sig = tsa_sk.sign(&wr_tsa_msg).to_bytes();
            let wr_msg = wr.signing_message();
            let wr_s1 = ext1_sk.sign(&wr_msg).to_bytes();
            let wr_s2 = ext2_sk.sign(&wr_msg).to_bytes();
            receipt_json_for_verify = format!(
                "{{\"jsonrpc\":\"2.0\",\"id\":404,\"method\":\"membrane.vault_verify_receipt\",\"params\":{{\"auth_token\":\"{token_hex}\",\"worker_pk\":\"{}\",\"record_kind\":3,\"record_seq\":\"1\",\"valid_ts\":\"0\",\"tx_ts\":\"2\",\"content_sha256\":\"{}\",\"tsa_anchor\":{{\"tsa_pk\":\"{}\",\"anchored_digest\":\"{}\",\"tsa_ts\":\"200\",\"tsa_sig\":\"{}\"}},\"external_countersigs\":[{{\"signer_pk\":\"{}\",\"sig\":\"{}\"}},{{\"signer_pk\":\"{}\",\"sig\":\"{}\"}}]}}}}"
                ,
                encode_hex(&worker_pk),
                encode_hex(&cst_sha),
                encode_hex(&tsa_pk),
                encode_hex(&wr_digest),
                encode_hex(&wr.tsa_anchor.tsa_sig),
                encode_hex(&ext1_pk),
                encode_hex(&wr_s1),
                encode_hex(&ext2_pk),
                encode_hex(&wr_s2),
            );
            assert!(
                d1.dispatch_json_rpc_line(&receipt_json_for_verify)
                    .contains("\"present_in_ledger\":true")
            );
            let _ = ovf_seq_captured.take();
        }

        // Simulate daemon restart on fresh CustodyLedger handle!
        {
            let ledger2 = CustodyLedger::open_with_key(&db_path, [0x55; 32]).expect("reopen ledger");
            let mut d2 = MembraneDaemonState::new(
                ledger2,
                OcapPolicyConfig::default_calibrated(),
                group_vk,
                custodian_pk,
                tech_pk,
                coll_pk,
                token,
            )
            .expect("d2 init")
            .with_attested_sovereigns(sovereigns.clone())
            .expect("d2 sovereigns")
            .with_attested_issuers(workers.clone())
            .expect("d2 issuers")
            .with_attested_watchdogs(watchdogs.clone())
            .expect("d2 watchdogs")
            .with_novelty_gate(s3_pk, workers.clone(), watchdogs.clone())
            .expect("d2 novelty gate")
            .with_vault_anchor(vault_policy.clone())
            .expect("d2 vault")
            .with_host_clock(201);

            assert_eq!(d2.epoch_state.epoch, 2);
            assert_eq!(d2.epoch_state.leontief_floor(), 700_000);
            // F4: spent_caps hydrated from SPENT_UCANS across restart!
            assert!(d2.spent_caps.is_spent(&[0xEE; 32]));
            assert_eq!(
                d2.vault_anchor.as_ref().expect("vault").last_checkpoint_seq(),
                1
            );
            TemporalVaultAnchor::verify_ledger_against_checkpoint(
                &vault_policy,
                &cp_for_verify,
                &d2.ledger,
            )
            .expect("checkpoint still valid across restart");
            assert!(
                d2.dispatch_json_rpc_line(&receipt_json_for_verify)
                    .contains("\"present_in_ledger\":true")
            );

            let mut replay_0_1 = EpochTransitionCert {
                from_epoch: 0,
                to_epoch: 1,
                min_s_epi: 1_000_000,
                min_s_vital: 1_000_000,
                min_s_gov: 1_000_000,
                group_vk_digest: stoch_host::epoch_gate::epoch_group_vk_digest(&group_vk),
                tx_ts: 201,
                quorum_sig: [0; 64],
            };
            replay_0_1.quorum_sig = group_sk.sign(&replay_0_1.canonical_payload()).to_bytes();
            let replay_req = format!(
                "{{\"jsonrpc\":\"2.0\",\"id\":5,\"method\":\"membrane.epoch_advance\",\"params\":{{\"auth_token\":\"{token_hex}\",\"epoch\":\"3\",\"min_s_epi\":1000000,\"min_s_vital\":1000000,\"min_s_gov\":1000000,\"cert\":{{\"from_epoch\":\"0\",\"to_epoch\":\"1\",\"min_s_epi\":1000000,\"min_s_vital\":1000000,\"min_s_gov\":1000000,\"group_vk_digest\":\"{}\",\"tx_ts\":\"201\",\"quorum_sig\":\"{}\"}}}}}}",
                encode_hex(&replay_0_1.group_vk_digest),
                encode_hex(&replay_0_1.quorum_sig),
            );
            assert!(d2.dispatch_json_rpc_line(&replay_req).contains("-32003"));

            let subj_state = d2.rehab_registry.get(&[0x9A; 32]).expect("rehab restored");
            assert_eq!(subj_state.generation(), 1);
            assert_eq!(subj_state.phase(), ExilePhase::Canary);

            assert!(d2.dispatcher.trusted_clock_sec() >= 201);
            // F1: dtn_pop fails closed without oversight_pk/oversight_sig; succeeds with tech_sk!
            let dtn_pop_unauth = format!(
                "{{\"jsonrpc\":\"2.0\",\"id\":600,\"method\":\"membrane.dtn_pop\",\"params\":{{\"auth_token\":\"{token_hex}\",\"now_secs\":\"201\"}}}}"
            );
            assert!(d2.dispatch_json_rpc_line(&dtn_pop_unauth).contains("-32602"));
            let dtn_msg_1 = MembraneDaemonState::dtn_pop_signing_payload(&custodian_pk, &tech_pk, 1, 201);
            let dtn_sig_1 = encode_hex(&tech_sk.sign(&dtn_msg_1).to_bytes());
            let pop_dtn = format!(
                "{{\"jsonrpc\":\"2.0\",\"id\":6,\"method\":\"membrane.dtn_pop\",\"params\":{{\"auth_token\":\"{token_hex}\",\"oversight_pk\":\"{}\",\"oversight_sig\":\"{dtn_sig_1}\",\"now_secs\":\"201\"}}}}",
                encode_hex(&tech_pk),
            );
            let expected_dtn_hex = encode_hex(b"dtn-restart");
            assert!(d2.dispatch_json_rpc_line(&pop_dtn).contains(&expected_dtn_hex));

            // F1: immediate novelty_pop fails closed without valid s3_star_sig!
            let nov_unauth = format!(
                "{{\"jsonrpc\":\"2.0\",\"id\":700,\"method\":\"membrane.novelty_pop\",\"params\":{{\"auth_token\":\"{token_hex}\",\"track\":\"immediate\",\"now_secs\":\"201\"}}}}"
            );
            assert!(d2.dispatch_json_rpc_line(&nov_unauth).contains("-32602"));
            let nov_forged = format!(
                "{{\"jsonrpc\":\"2.0\",\"id\":7001,\"method\":\"membrane.novelty_pop\",\"params\":{{\"auth_token\":\"{token_hex}\",\"track\":\"immediate\",\"now_secs\":\"201\",\"s3_star_sig\":\"{}\"}}}}",
                encode_hex(&[0xBB; 64]),
            );
            assert!(d2.dispatch_json_rpc_line(&nov_forged).contains("-32012"));

            let (trk1, seq1) = d2
                .novelty_gate
                .as_ref()
                .expect("gate")
                .next_immediate_track_and_seq()
                .expect("imm1 seq");
            let sig1 = s3_sk
                .sign(
                    &d2.novelty_gate
                        .as_ref()
                        .expect("gate")
                        .novelty_consume_message(trk1, seq1, 201),
                )
                .to_bytes();
            let pop_nov1 = format!(
                "{{\"jsonrpc\":\"2.0\",\"id\":7,\"method\":\"membrane.novelty_pop\",\"params\":{{\"auth_token\":\"{token_hex}\",\"track\":\"immediate\",\"now_secs\":\"201\",\"s3_star_sig\":\"{}\"}}}}",
                encode_hex(&sig1),
            );
            assert!(d2.dispatch_json_rpc_line(&pop_nov1).contains(&encode_hex(b"imm-survive")));

            let (trk2, seq2) = d2
                .novelty_gate
                .as_ref()
                .expect("gate")
                .next_immediate_track_and_seq()
                .expect("imm2 seq");
            let sig2 = s3_sk
                .sign(
                    &d2.novelty_gate
                        .as_ref()
                        .expect("gate")
                        .novelty_consume_message(trk2, seq2, 201),
                )
                .to_bytes();
            let pop_nov2 = format!(
                "{{\"jsonrpc\":\"2.0\",\"id\":70,\"method\":\"membrane.novelty_pop\",\"params\":{{\"auth_token\":\"{token_hex}\",\"track\":\"immediate\",\"now_secs\":\"201\",\"s3_star_sig\":\"{}\"}}}}",
                encode_hex(&sig2),
            );
            assert!(d2.dispatch_json_rpc_line(&pop_nov2).contains(&encode_hex(b"imm-survive-2")));

            // Enqueue another DTN bundle expiring at 900 so 3rd restart with clock 2000 tests F2b non-brick!
            let exp_dtn_msg = AlgedonicDispatcher::<Vec<u8>>::submit_signing_payload(
                &custodian_pk,
                &worker_pk,
                BundlePriority::DiscretionaryUrgent,
                2_500_000,
                900,
                201,
                b"dtn-expiring-900",
            );
            let exp_dtn_sig = worker_sk.sign(&exp_dtn_msg).to_bytes();
            let exp_dtn_req = format!(
                "{{\"jsonrpc\":\"2.0\",\"id\":704,\"method\":\"membrane.dtn_enqueue\",\"params\":{{\"auth_token\":\"{token_hex}\",\"issuer\":\"{}\",\"priority\":\"DiscretionaryUrgent\",\"e_t_millionths\":2500000,\"payload_utf8\":\"dtn-expiring-900\",\"expiry_epoch\":\"900\",\"now_secs\":\"201\",\"issuer_sig\":\"{}\"}}}}",
                encode_hex(&worker_pk),
                encode_hex(&exp_dtn_sig),
            );
            assert!(d2.dispatch_json_rpc_line(&exp_dtn_req).contains("\"accepted\":true"));

            // F6: overflow_spill pop over UDS fails closed without valid s3_star_sig!
            let no_sig_pop = format!(
                "{{\"jsonrpc\":\"2.0\",\"id\":701,\"method\":\"membrane.novelty_pop\",\"params\":{{\"auth_token\":\"{token_hex}\",\"track\":\"overflow_spill\",\"now_secs\":\"201\"}}}}"
            );
            assert!(d2.dispatch_json_rpc_line(&no_sig_pop).contains("-32602"));
            let bad_sig_pop = format!(
                "{{\"jsonrpc\":\"2.0\",\"id\":702,\"method\":\"membrane.novelty_pop\",\"params\":{{\"auth_token\":\"{token_hex}\",\"track\":\"overflow_spill\",\"now_secs\":\"201\",\"s3_star_sig\":\"{}\"}}}}",
                encode_hex(&[0xBB; 64]),
            );
            assert!(d2.dispatch_json_rpc_line(&bad_sig_pop).contains("-32012"));
            let empty_ovf_msg = d2
                .novelty_gate
                .as_ref()
                .expect("gate")
                .imminent_overflow_inspect_message(0, 201);
            let empty_ovf_sig = s3_sk.sign(&empty_ovf_msg).to_bytes();
            let valid_empty_ovf_pop = format!(
                "{{\"jsonrpc\":\"2.0\",\"id\":703,\"method\":\"membrane.novelty_pop\",\"params\":{{\"auth_token\":\"{token_hex}\",\"track\":\"overflow_spill\",\"now_secs\":\"201\",\"s3_star_sig\":\"{}\"}}}}",
                encode_hex(&empty_ovf_sig),
            );
            assert!(d2.dispatch_json_rpc_line(&valid_empty_ovf_pop).contains("\"result\":null"));
        }

        // 3rd restart with clock 2000 (> expiry 900) MUST NOT brick on historical expired DTN bundle (F2b)
        // AND sees both DTN and NoveltyIntakeGate items cleanly consumed!
        let ledger3 = CustodyLedger::open_with_key(&db_path, [0x55; 32]).expect("reopen3");
        let mut d3 = MembraneDaemonState::new(
            ledger3,
            OcapPolicyConfig::default_calibrated(),
            group_vk,
            custodian_pk,
            tech_pk,
            coll_pk,
            token,
        )
        .expect("d3 init")
        .with_host_clock(2000)
        .with_attested_sovereigns(sovereigns.clone())
        .expect("d3 sovereigns")
        .with_novelty_gate(s3_pk, workers.clone(), watchdogs.clone())
        .expect("d3 novelty")
        .with_attested_issuers(workers)
        .expect("d3 issuers")
        .with_attested_watchdogs(watchdogs)
        .expect("d3 watchdogs")
        .with_vault_anchor(vault_policy)
        .expect("d3 vault");
        assert_eq!(d3.dtn_pop_seq(), 1);
        let empty_imm_sig = s3_sk
            .sign(
                &d3.novelty_gate
                    .as_ref()
                    .expect("gate")
                    .novelty_consume_message(1, 0, 2000),
            )
            .to_bytes();
        let pop_nov3 = format!(
            "{{\"jsonrpc\":\"2.0\",\"id\":8,\"method\":\"membrane.novelty_pop\",\"params\":{{\"auth_token\":\"{token_hex}\",\"track\":\"immediate\",\"now_secs\":\"2000\",\"s3_star_sig\":\"{}\"}}}}",
            encode_hex(&empty_imm_sig),
        );
        assert!(d3.dispatch_json_rpc_line(&pop_nov3).contains("\"result\":null"));
        let dtn_msg_2 = MembraneDaemonState::dtn_pop_signing_payload(&custodian_pk, &tech_pk, 2, 2000);
        let dtn_sig_2 = encode_hex(&tech_sk.sign(&dtn_msg_2).to_bytes());
        let pop_dtn3 = format!(
            "{{\"jsonrpc\":\"2.0\",\"id\":9,\"method\":\"membrane.dtn_pop\",\"params\":{{\"auth_token\":\"{token_hex}\",\"oversight_pk\":\"{}\",\"oversight_sig\":\"{dtn_sig_2}\",\"now_secs\":\"2000\"}}}}",
            encode_hex(&tech_pk),
        );
        assert!(d3.dispatch_json_rpc_line(&pop_dtn3).contains("\"result\":null"));

        let _ = fs::remove_dir_all(&dir);
    }

    #[test]
    fn sealed_imminent_overflow_drains_rehydrated_record_across_restart() {
        let (dir, db_path, _sock) = temp_paths("sealed_imm_ovf");
        let ledger = CustodyLedger::open_with_key(&db_path, [0x66; 32]).expect("open");
        let group_sk = SigningKey::from_bytes(&[0x71; 32]);
        let sov_sk = SigningKey::from_bytes(&[0x72; 32]);
        let cust_sk = SigningKey::from_bytes(&[0x73; 32]);
        let tech_sk = SigningKey::from_bytes(&[0x74; 32]);
        let coll_sk = SigningKey::from_bytes(&[0x75; 32]);
        let s3_sk = SigningKey::from_bytes(&[0x76; 32]);
        let w_sk = SigningKey::from_bytes(&[0x77; 32]);
        let wd_sk = SigningKey::from_bytes(&[0x78; 32]);
        let token = [0xCC; 32];
        let token_hex = encode_hex(&token);

        let group_vk = group_sk.verifying_key().to_bytes();
        let sovereigns: BTreeSet<[u8; 32]> = std::iter::once(sov_sk.verifying_key().to_bytes()).collect();
        let custodian_pk = cust_sk.verifying_key().to_bytes();
        let tech_pk = tech_sk.verifying_key().to_bytes();
        let coll_pk = coll_sk.verifying_key().to_bytes();
        let s3_pk = s3_sk.verifying_key().to_bytes();
        let w_pk = w_sk.verifying_key().to_bytes();
        let wd_pk = wd_sk.verifying_key().to_bytes();
        let workers: BTreeSet<[u8; 32]> = std::iter::once(w_pk).collect();
        let watchdogs: BTreeSet<[u8; 32]> = std::iter::once(wd_pk).collect();

        {
            let mut gate = NoveltyIntakeGate::<Vec<u8>>::from_ledger(
                1, 64, 8, custodian_pk, s3_pk, workers.clone(), watchdogs.clone(), &ledger,
            )
            .expect("gate");
            let sign_w = |payload: &[u8], ts: u64| {
                let msg = NoveltyIntakeGate::<Vec<u8>>::worker_imminent_signing_payload(
                    &custodian_pk, &w_pk, ts, payload,
                );
                w_sk.sign(&msg).to_bytes()
            };
            assert_eq!(
                gate.submit_worker_imminent(w_pk, b"fill-1".to_vec(), 100, &sign_w(b"fill-1", 100), &ledger)
                    .expect("fill-1"),
                NoveltyAdmission::ImmediateImminenceRelay
            );
            assert_eq!(
                gate.submit_worker_imminent(w_pk, b"ovf-rehyd-1".to_vec(), 100, &sign_w(b"ovf-rehyd-1", 100), &ledger)
                    .expect("ovf"),
                NoveltyAdmission::OverflowQuarantine
            );
        }
        drop(ledger);

        let ledger2 = CustodyLedger::open_with_key(&db_path, [0x66; 32]).expect("reopen");
        let mut d2 = MembraneDaemonState::new(
            ledger2,
            OcapPolicyConfig::default_calibrated(),
            group_vk,
            custodian_pk,
            tech_pk,
            coll_pk,
            token,
        )
        .expect("d2")
        .with_attested_sovereigns(sovereigns)
        .expect("sov")
        .with_novelty_gate(s3_pk, workers, watchdogs)
        .expect("gate")
        .with_host_clock(105);

        let ovf_seq = d2
            .novelty_gate
            .as_ref()
            .expect("gate")
            .next_imminent_overflow_seq()
            .expect("rehydrated ovf seq");
        let insp_sig = s3_sk
            .sign(
                &d2.novelty_gate
                    .as_ref()
                    .expect("gate")
                    .imminent_overflow_inspect_message(ovf_seq, 105),
            )
            .to_bytes();
        let req = format!(
            "{{\"jsonrpc\":\"2.0\",\"id\":1,\"method\":\"membrane.novelty_pop\",\"params\":{{\"auth_token\":\"{token_hex}\",\"track\":\"sealed_imminent_overflow\",\"now_secs\":\"105\",\"s3_star_sig\":\"{}\"}}}}",
            encode_hex(&insp_sig),
        );
        let resp = d2.dispatch_json_rpc_line(&req);
        assert!(
            resp.contains(&encode_hex(b"ovf-rehyd-1")),
            "F3: sealed_imminent_overflow must drain rehydrated records across restart: {resp}"
        );
        let _ = fs::remove_dir_all(&dir);
    }

    #[test]
    fn r19_fixes_f1_through_f7_end_to_end() {
        assert_eq!(MEMBRANE_METHODS.len(), 28);
        let (dir, db_path, _sock) = temp_paths("r19_all");
        let ledger = CustodyLedger::open_with_key(&db_path, [0x77; 32]).expect("open");

        let group_sk = SigningKey::from_bytes(&[0x11; 32]);
        let sov_sk = SigningKey::from_bytes(&[0x12; 32]);
        let trn_sk = SigningKey::from_bytes(&[0x13; 32]);
        let cust_sk = SigningKey::from_bytes(&[0x14; 32]);
        let tech_sk = SigningKey::from_bytes(&[0x15; 32]);
        let coll_sk = SigningKey::from_bytes(&[0x16; 32]);
        let s3_sk = SigningKey::from_bytes(&[0x17; 32]);
        let forum_sk = SigningKey::from_bytes(&[0x18; 32]);
        let comm_sk = SigningKey::from_bytes(&[0x19; 32]);
        let w1_sk = SigningKey::from_bytes(&[0x1A; 32]);
        let w2_sk = SigningKey::from_bytes(&[0x1B; 32]);
        let wd1_sk = SigningKey::from_bytes(&[0x1C; 32]);
        let wd2_sk = SigningKey::from_bytes(&[0x1D; 32]);
        let wit1_sk = SigningKey::from_bytes(&[0x1E; 32]);
        let wit2_sk = SigningKey::from_bytes(&[0x1F; 32]);
        let wit3_sk = SigningKey::from_bytes(&[0x20; 32]);

        let token = [0xDD; 32];
        let token_hex = encode_hex(&token);

        let group_vk = group_sk.verifying_key().to_bytes();
        let sov_pk = sov_sk.verifying_key().to_bytes();
        let cust_pk = cust_sk.verifying_key().to_bytes();
        let tech_pk = tech_sk.verifying_key().to_bytes();
        let coll_pk = coll_sk.verifying_key().to_bytes();
        let s3_pk = s3_sk.verifying_key().to_bytes();
        let forum_pk = forum_sk.verifying_key().to_bytes();
        let comm_pk = comm_sk.verifying_key().to_bytes();
        let w1_pk = w1_sk.verifying_key().to_bytes();
        let w2_pk = w2_sk.verifying_key().to_bytes();
        let wd1_pk = wd1_sk.verifying_key().to_bytes();
        let wd2_pk = wd2_sk.verifying_key().to_bytes();
        let wit1_pk = wit1_sk.verifying_key().to_bytes();
        let wit2_pk = wit2_sk.verifying_key().to_bytes();
        let wit3_pk = wit3_sk.verifying_key().to_bytes();

        let sovereigns: BTreeSet<[u8; 32]> = [sov_pk].into_iter().collect();
        let community: BTreeSet<[u8; 32]> = [comm_pk].into_iter().collect();
        let forums: BTreeSet<[u8; 32]> = [forum_pk].into_iter().collect();
        let workers: BTreeSet<[u8; 32]> = [w1_pk].into_iter().collect();
        let watchdogs: BTreeSet<[u8; 32]> = [wd1_pk, wd2_pk].into_iter().collect();

        // Hydrate WaiverPerimeterLedger and PartitionDutyCycleGuard via CONTINGENCY_TAPE:
        let perim = [0xAB; 32];
        let waiver_msg = WaiverPerimeterLedger::policy_message(&cust_pk, &forum_pk, &perim, 20, 1, 10, 100, 12);
        let waiver = WaiverPerimeterLedger::from_ledger(
            cust_pk,
            forum_pk,
            perim,
            20,
            1,
            10,
            100,
            12,
            &forum_sk.sign(&waiver_msg).to_bytes(),
            &ledger,
        )
        .expect("waiver");
        let grp_set: BTreeSet<[u8; 32]> = [wit1_pk, wit2_pk, wit3_pk].into_iter().collect();
        let part_msg = PartitionDutyCycleGuard::policy_message(
            &cust_pk, &forum_pk, &s3_pk, 10, 40, 15, 3, 5, &grp_set,
        );
        let part_guard = PartitionDutyCycleGuard::from_ledger(
            10,
            40,
            15,
            3,
            5,
            cust_pk,
            forum_pk,
            s3_pk,
            grp_set,
            &forum_sk.sign(&part_msg).to_bytes(),
            &ledger,
        )
        .expect("part_guard");

        let mut d = MembraneDaemonState::new(
            ledger,
            OcapPolicyConfig::default_calibrated(),
            group_vk,
            cust_pk,
            tech_pk,
            coll_pk,
            token,
        )
        .expect("d")
        .with_attested_sovereigns(sovereigns.clone())
        .expect("sov")
        .with_attested_community_issuers(community.clone())
        .expect("comm")
        .with_attested_external_forums(forums.clone())
        .expect("forums")
        .with_attested_issuers(workers.clone())
        .expect("issuers")
        .with_attested_watchdogs(watchdogs.clone())
        .expect("watchdogs")
        .with_novelty_gate(s3_pk, workers.clone(), watchdogs.clone())
        .expect("gate")
        .with_allostatic_care(100, 30, 50)
        .expect("care")
        .with_waiver_ledger(waiver)
        .expect("waiver")
        .with_partition_guard(part_guard)
        .expect("part_guard")
        .with_host_clock(100);

        for wit in [wit1_pk, wit2_pk, wit3_pk] {
            d.rehab_registry.insert(wit, RehabLattice::new_active_for(wit));
        }
        let mk_wit_json = |sk: &SigningKey, subj: &[u8; 32], cond: i64, dig: [u8; 32]| -> String {
            let w = SignedWitness {
                issuer: sk.verifying_key().to_bytes(),
                subject: *subj,
                epoch: 0,
                conductance_millionths: cond,
                digest: dig,
            };
            let mut m = [0_u8; 16 + stoch_crdt::WITNESS_PAYLOAD_LEN];
            m[0..16].copy_from_slice(DOMAIN_WITNESS_V1);
            m[16..].copy_from_slice(&w.canonical_payload());
            let sig = sk.sign(&m).to_bytes();
            format!(
                "{{\"issuer\":\"{}\",\"subject\":\"{}\",\"epoch\":0,\"conductance_millionths\":{cond},\"digest\":\"{}\",\"issuer_sig\":\"{}\"}}",
                encode_hex(&w.issuer),
                encode_hex(subj),
                encode_hex(&dig),
                encode_hex(&sig),
            )
        };
        let subj = [0xEE; 32];
        // F1: insufficient quorum (< 2*1 + 1 = 3) MUST fail closed with -32012 (never false ok):
        let q_fail = format!(
            "{{\"jsonrpc\":\"2.0\",\"id\":1,\"method\":\"membrane.reconcile_witness\",\"params\":{{\"auth_token\":\"{token_hex}\",\"subject\":\"{}\",\"epoch\":0,\"max_byzantine\":1,\"custody_epoch\":0,\"envelopes\":[{}]}}}}",
            encode_hex(&subj),
            mk_wit_json(&wit1_sk, &subj, 800_000, [0x01; 32]),
        );
        assert!(d.dispatch_json_rpc_line(&q_fail).contains("-32012"));

        // F1: Conflicted witness equivocation persists EquivocationCertificate and exposes conservative min:
        let q_conf = format!(
            "{{\"jsonrpc\":\"2.0\",\"id\":2,\"method\":\"membrane.reconcile_witness\",\"params\":{{\"auth_token\":\"{token_hex}\",\"subject\":\"{}\",\"epoch\":0,\"max_byzantine\":1,\"custody_epoch\":0,\"envelopes\":[{},{},{},{}]}}}}",
            encode_hex(&subj),
            mk_wit_json(&wit1_sk, &subj, 800_000, [0x01; 32]),
            mk_wit_json(&wit1_sk, &subj, 400_000, [0x02; 32]),
            mk_wit_json(&wit2_sk, &subj, 800_000, [0x03; 32]),
            mk_wit_json(&wit3_sk, &subj, 750_000, [0x04; 32]),
        );
        let conf_resp = d.dispatch_json_rpc_line(&q_conf);
        assert!(
            conf_resp.contains("\"conflicted\":true")
                && conf_resp.contains("\"conservative_min_millionths\":\"400000\"")
                && conf_resp.contains("\"equivocations_persisted\":1"),
            "unexpected conf_resp: {conf_resp}"
        );

        // F6(a): Tripping PartitionDutyCycleGuard zeros wit2 weight -> active quorum drops to 2 (<3) -> F1 error!
        let part_req = format!(
            "{{\"jsonrpc\":\"2.0\",\"id\":3,\"method\":\"membrane.partition_record\",\"params\":{{\"auth_token\":\"{token_hex}\",\"group_id\":\"{}\",\"duration_epochs\":\"11\",\"now_secs\":\"100\"}}}}",
            encode_hex(&wit2_pk),
        );
        assert!(d.dispatch_json_rpc_line(&part_req).contains("\"witness_weight_zero\":true"));
        let q_post_part = format!(
            "{{\"jsonrpc\":\"2.0\",\"id\":4,\"method\":\"membrane.reconcile_witness\",\"params\":{{\"auth_token\":\"{token_hex}\",\"subject\":\"{}\",\"epoch\":0,\"max_byzantine\":1,\"custody_epoch\":0,\"envelopes\":[{},{},{}]}}}}",
            encode_hex(&subj),
            mk_wit_json(&wit1_sk, &subj, 800_000, [0x01; 32]),
            mk_wit_json(&wit2_sk, &subj, 800_000, [0x03; 32]),
            mk_wit_json(&wit3_sk, &subj, 750_000, [0x04; 32]),
        );
        assert!(d.dispatch_json_rpc_line(&q_post_part).contains("-32012"));
        // Clear partition standdown via corroborated + s3_star:
        let digest = [0xAA; 32];
        let (st_before, c_msg) = {
            let guard = d.partition_guard.as_ref().expect("g");
            let st_b = guard.status(&wit2_pk, 100);
            let msg = guard.reconciliation_message(&wit2_pk, st_b.stand_down_seq, &digest, 100);
            (st_b, msg)
        };
        let _ = st_before;
        let clr1 = format!(
            "{{\"jsonrpc\":\"2.0\",\"id\":5,\"method\":\"membrane.partition_clear\",\"params\":{{\"auth_token\":\"{token_hex}\",\"stage\":\"corroborated\",\"group_id\":\"{}\",\"digest\":\"{}\",\"signature\":\"{}\",\"now_secs\":\"100\"}}}}",
            encode_hex(&wit2_pk),
            encode_hex(&digest),
            encode_hex(&forum_sk.sign(&c_msg).to_bytes()),
        );
        assert!(d.dispatch_json_rpc_line(&clr1).contains("\"stand_down_latched\":false"));

        // F7: Flooding pack_level1_cue does NOT throttle handle_seal_and_step!
        for i in 0..3 {
            let p_req = format!(
                "{{\"jsonrpc\":\"2.0\",\"id\":{},\"method\":\"membrane.pack_level1_cue\",\"params\":{{\"auth_token\":\"{token_hex}\",\"now_secs\":\"100\",\"regime_tag\":0,\"binding_axis_tag\":0,\"codd_status_tag\":0,\"algedonic\":false}}}}",
                10 + i
            );
            let pr = d.dispatch_json_rpc_line(&p_req);
            if i < 1 {
                assert!(pr.contains("\"packed_byte\":"));
            } else {
                assert!(pr.contains("-32012"));
            }
        }

        // Helper to build a seal_and_step cert + BASIN_RECEIPT:
        let mut cert_seq = 1_u64;
        let mut send_step = |daemon: &mut MembraneDaemonState,
                             state_json: &str,
                             ucan: u8,
                             now_ts: u64,
                             rev_att: Option<(&SigningKey, &[u8; 32])>|
         -> String {
            let u_str = format!("{{\"state\":{state_json}}}");
            let u_bytes = u_str.as_bytes();
            let u_dig = stoch_custody::canonical_envelope_digest(u_bytes).expect("dig");
            let mut bi = BasinAttestationInput {
                receipt_id: [ucan; 32],
                step_seq: cert_seq,
                issuer_pk: comm_pk,
                fpic_granted: true,
                delta_status_zero: true,
                envelope_digest: u_dig,
                valid_ts: 90,
                tx_ts: 95,
                expires_at_ts: 500,
                theta_basin_millionths: 10,
                issuer_sig: [0; 64],
            };
            bi.issuer_sig = comm_sk
                .sign(&canonical_basin_signing_payload(&cust_pk, &bi))
                .to_bytes();
            let breq = format!(
                "{{\"jsonrpc\":\"2.0\",\"id\":900,\"method\":\"membrane.record_basin_receipt\",\"params\":{{\"auth_token\":\"{token_hex}\",\"receipt_id\":\"{}\",\"step_seq\":\"{}\",\"issuer_pk\":\"{}\",\"fpic_granted\":true,\"delta_status_zero\":true,\"envelope_digest\":\"{}\",\"valid_ts\":\"90\",\"tx_ts\":\"95\",\"expires_at_ts\":\"500\",\"theta_basin_millionths\":10,\"issuer_sig\":\"{}\"}}}}",
                encode_hex(&bi.receipt_id),
                bi.step_seq,
                encode_hex(&comm_pk),
                encode_hex(&u_dig),
                encode_hex(&bi.issuer_sig),
            );
            assert!(daemon.dispatch_json_rpc_line(&breq).contains("\"receipt_id\":"));

            let mut cert = TransportDelegationCert {
                sovereign_pk: sov_pk,
                transport_pk: trn_sk.verifying_key().to_bytes(),
                custodian_pk: cust_pk,
                capability_mask: 0x1F,
                delegation_seq: cert_seq,
                issued_at: 95,
                ttl_secs: 600,
                sovereign_sig: [0; 64],
                transport_pop_sig: [0; 64],
            };
            cert_seq += 1;
            cert.sovereign_sig = sov_sk.sign(&cert.canonical_payload()).to_bytes();
            cert.transport_pop_sig = trn_sk.sign(&cert.pop_message()).to_bytes();
            let ctrl_msg = control_signing_payload(&cust_pk, &[ucan; 32], 100, 100, u_bytes);
            let ctrl_sig = trn_sk.sign(&ctrl_msg).to_bytes();
            let rev_field = match rev_att {
                Some((v_sk, v_pk)) => {
                    let r_msg = ReversibilityAttestation::signing_payload(
                        &cust_pk, v_pk, &u_dig, 100, 100,
                    );
                    let r_sig = v_sk.sign(&r_msg).to_bytes();
                    format!(
                        ",\"reversibility_attestation\":{{\"verifier_pk\":\"{}\",\"verifier_sig\":\"{}\"}}",
                        encode_hex(v_pk),
                        encode_hex(&r_sig),
                    )
                }
                None => String::new(),
            };
            let req = format!(
                "{{\"jsonrpc\":\"2.0\",\"id\":20,\"method\":\"membrane.seal_and_step\",\"params\":{{\"auth_token\":\"{token_hex}\",\"cert\":{{\"sovereign_pk\":\"{}\",\"transport_pk\":\"{}\",\"custodian_pk\":\"{}\",\"capability_mask\":31,\"delegation_seq\":\"{}\",\"issued_at\":\"{}\",\"ttl_secs\":\"{}\",\"sovereign_sig\":\"{}\",\"transport_pop_sig\":\"{}\"}},\"control_sig\":\"{}\",\"canonical_u_hex\":\"{}\",\"ucan_cid\":\"{}\",\"envelope_digest\":\"{}\",\"valid_ts\":\"100\",\"tx_ts\":\"100\",\"now_secs\":\"{now_ts}\"{rev_field}}}}}",
                encode_hex(&cert.sovereign_pk),
                encode_hex(&cert.transport_pk),
                encode_hex(&cert.custodian_pk),
                cert.delegation_seq,
                cert.issued_at,
                cert.ttl_secs,
                encode_hex(&cert.sovereign_sig),
                encode_hex(&cert.transport_pop_sig),
                encode_hex(&ctrl_sig),
                encode_hex(u_bytes),
                encode_hex(&[ucan; 32]),
                encode_hex(&u_dig),
            );
            daemon.dispatch_json_rpc_line(&req)
        };

        // F5 + F7: straddle state claiming externally_verified_reversible:true WITHOUT verifier_sig fails closed to IrreversibleProbeRefused (regime_tag:4) and NOT throttled by pack_level1_cue!
        let straddle_self = "{\"l\":300000,\"u\":700000,\"c\":500000,\"b\":50000,\"r\":1000000,\"n_eff\":100000,\"defect\":0,\"tts\":100,\"ttr_eff\":50,\"accept_threshold\":500000,\"band_width\":50000,\"instrument_sealed\":true,\"guards\":[100000,100000,100000,100000,100000,100000,100000],\"reversible\":true,\"divisible\":true,\"linear\":true,\"externally_verified_reversible\":true,\"vital_floor_breached\":false,\"gov_floor_breached\":false,\"gov_corrupt\":false,\"lethal_omission\":false,\"reopen_sealed\":false,\"clocks_missing\":false,\"basin_unverified\":false}";
        let r_unattested = send_step(&mut d, straddle_self, 0xA1, 100, None);
        assert!(
            r_unattested.contains("\"regime_tag\":4")
                && r_unattested.contains("\"level1_cue_throttled\":false"),
            "F5/F7 failed: {r_unattested}"
        );
        let r_step_throttle = send_step(&mut d, straddle_self, 0xA4, 100, None);
        assert!(
            r_step_throttle.contains("\"level1_cue_byte\":null")
                && r_step_throttle.contains("\"level1_cue_throttled\":true"),
            "2nd same-second non-halt seal_and_step cue must still obey 10 bits/s ceiling: {r_step_throttle}"
        );
        d.advance_host_clock(101).expect("101");
        let r_attested = send_step(&mut d, straddle_self, 0xA2, 101, Some((&tech_sk, &tech_pk)));
        assert!(
            r_attested.contains("\"regime_tag\":1"),
            "F5 valid verifier attestation should allow ReversibleFractionalProbe: {r_attested}"
        );

        // F6(a): Allostatic wear breach couples into seal_and_step forcing InwardAction (regime_tag:2)!
        let care_req = format!(
            "{{\"jsonrpc\":\"2.0\",\"id\":25,\"method\":\"membrane.allostatic_care_step\",\"params\":{{\"auth_token\":\"{token_hex}\",\"action\":\"wear\",\"units\":\"75\",\"now_secs\":\"101\"}}}}"
        );
        assert!(d.dispatch_json_rpc_line(&care_req).contains("\"vital_floor_breached\":true"));
        d.advance_host_clock(102).expect("102");
        let healthy_state = "{\"l\":300000,\"u\":700000,\"c\":900000,\"b\":50000,\"r\":1000000,\"n_eff\":100000,\"defect\":0,\"tts\":100,\"ttr_eff\":50,\"accept_threshold\":500000,\"band_width\":50000,\"instrument_sealed\":true,\"guards\":[900000,900000,900000,900000,900000,900000,900000],\"reversible\":true,\"vital_floor_breached\":false,\"gov_floor_breached\":false,\"gov_corrupt\":false,\"lethal_omission\":false,\"reopen_sealed\":false,\"clocks_missing\":false,\"basin_unverified\":false}";
        let r_inward = send_step(&mut d, healthy_state, 0xA3, 102, None);
        assert!(
            r_inward.contains("\"regime_tag\":2"),
            "allostatic breach must override vital_floor_breached=false to InwardAction: {r_inward}"
        );

        // F6(c): Attested counter-inductive reopen + F6(a) waiver + lineage exit endpoints:
        let rationale = "superset frame";
        let sup_dig = [0x66; 32];
        let re_msg = ReopenEscrowAttestation::signing_payload(
            &cust_pk,
            &tech_pk,
            1,
            1,
            100,
            102,
            2,
            &sup_dig,
            rationale.as_bytes(),
        );
        let re_req = format!(
            "{{\"jsonrpc\":\"2.0\",\"id\":26,\"method\":\"membrane.counter_inductive_reopen\",\"params\":{{\"auth_token\":\"{token_hex}\",\"escrow_verifier_pk\":\"{}\",\"escrow_deposit\":\"2\",\"superset_frame_digest\":\"{}\",\"prior_control_seq\":\"1\",\"valid_ts\":\"100\",\"tx_ts\":\"102\",\"escrow_verifier_sig\":\"{}\",\"rationale_utf8\":\"{rationale}\"}}}}",
            encode_hex(&tech_pk),
            encode_hex(&sup_dig),
            encode_hex(&tech_sk.sign(&re_msg).to_bytes()),
        );
        assert!(d.dispatch_json_rpc_line(&re_req).contains("\"seq\":\"1\""));

        let lease_id = [0x71; 32];
        let lease_msg = EmergencyLease::issue_message(&lease_id, 100, 105, 0, true, &perim, &cust_pk);
        let w_reg = format!(
            "{{\"jsonrpc\":\"2.0\",\"id\":27,\"method\":\"membrane.waiver_register\",\"params\":{{\"auth_token\":\"{token_hex}\",\"lease_id\":\"{}\",\"issued_epoch\":\"100\",\"sunset_epoch\":\"105\",\"max_renewals\":0,\"reversible_non_halt_constraint\":true,\"perimeter_id\":\"{}\",\"external_forum_pk\":\"{}\",\"external_forum_sig\":\"{}\",\"now_secs\":\"102\"}}}}",
            encode_hex(&lease_id),
            encode_hex(&perim),
            encode_hex(&forum_pk),
            encode_hex(&forum_sk.sign(&lease_msg).to_bytes()),
        );
        assert!(d.dispatch_json_rpc_line(&w_reg).contains("\"registered\":true"));

        // F3: Admit worker novelty under w1_pk, rotate to w2_pk, restart daemon with ONLY w2_pk!
        let w1_nov_msg = NoveltyIntakeGate::<Vec<u8>>::worker_imminent_signing_payload(
            &cust_pk, &w1_pk, 102, b"old-key-alert",
        );
        let w1_nov_req = format!(
            "{{\"jsonrpc\":\"2.0\",\"id\":28,\"method\":\"membrane.novelty_submit\",\"params\":{{\"auth_token\":\"{token_hex}\",\"track\":\"worker_imminent\",\"signer_pk\":\"{}\",\"payload_utf8\":\"old-key-alert\",\"now_secs\":\"102\",\"signature\":\"{}\"}}}}",
            encode_hex(&w1_pk),
            encode_hex(&w1_sk.sign(&w1_nov_msg).to_bytes()),
        );
        assert!(d.dispatch_json_rpc_line(&w1_nov_req).contains("\"ImmediateImminenceRelay\""));

        let new_w: BTreeSet<[u8; 32]> = [w2_pk].into_iter().collect();
        let ret_w: BTreeSet<[u8; 32]> = [w1_pk].into_iter().collect();
        let empty_wd: BTreeSet<[u8; 32]> = BTreeSet::new();
        let era_msg = NoveltyIntakeGate::<Vec<u8>>::key_era_message(
            &cust_pk, &s3_pk, 1, &new_w, &watchdogs, &ret_w, &empty_wd, 102,
        );
        let rot_req = format!(
            "{{\"jsonrpc\":\"2.0\",\"id\":29,\"method\":\"membrane.novelty_rotate_keys\",\"params\":{{\"auth_token\":\"{token_hex}\",\"era_seq\":\"1\",\"active_workers\":[\"{}\"],\"active_watchdogs\":[\"{}\",\"{}\"],\"retired_workers\":[\"{}\"],\"now_secs\":\"102\",\"s3_star_sig\":\"{}\"}}}}",
            encode_hex(&w2_pk),
            encode_hex(&wd1_pk),
            encode_hex(&wd2_pk),
            encode_hex(&w1_pk),
            encode_hex(&s3_sk.sign(&era_msg).to_bytes()),
        );
        assert!(d.dispatch_json_rpc_line(&rot_req).contains("\"rotated\":true"));

        // F4: Trigger T5 watchdog overflow halt across wd1 + wd2 via daemon RPC, then release via membrane.halt_release!
        for (idx, (sk, pk, msg_bytes)) in [
            (&wd1_sk, &wd1_pk, b"t5-wd1".as_slice()),
            (&wd2_sk, &wd2_pk, b"t5-wd2".as_slice()),
        ]
        .into_iter()
        .enumerate()
        {
            let sig = sk
                .sign(&NoveltyIntakeGate::<Vec<u8>>::watchdog_clock_signing_payload(
                    &cust_pk, pk, 102, msg_bytes,
                ))
                .to_bytes();
            let req = format!(
                "{{\"jsonrpc\":\"2.0\",\"id\":{},\"method\":\"membrane.novelty_submit\",\"params\":{{\"auth_token\":\"{token_hex}\",\"track\":\"watchdog_clock\",\"signer_pk\":\"{}\",\"payload_utf8\":\"{}\",\"now_secs\":\"102\",\"signature\":\"{}\"}}}}",
                30 + idx,
                encode_hex(pk),
                std::str::from_utf8(msg_bytes).expect("utf8"),
                encode_hex(&sig),
            );
            let resp = d.dispatch_json_rpc_line(&req);
            if idx == 1 {
                assert!(resp.contains("\"OverflowQuarantine\""), "expected T5 halt on 2nd watchdog: {resp}");
            }
        }
        assert!(d.halt_latch.is_latched());
        let rel_digest = [0x9F; 32];
        let rel_msg = d.halt_latch.release_message(102, &rel_digest);
        let rel_req = format!(
            "{{\"jsonrpc\":\"2.0\",\"id\":33,\"method\":\"membrane.halt_release\",\"params\":{{\"auth_token\":\"{token_hex}\",\"release_epoch\":\"102\",\"verification_digest\":\"{}\",\"technical_sig\":\"{}\",\"collegiate_sig\":\"{}\"}}}}",
            encode_hex(&rel_digest),
            encode_hex(&tech_sk.sign(&rel_msg).to_bytes()),
            encode_hex(&coll_sk.sign(&rel_msg).to_bytes()),
        );
        assert!(d.dispatch_json_rpc_line(&rel_req).contains("\"latched\":false"));
        assert!(!d.halt_latch.is_latched());

        // Check lineage_exit endpoint cleanly verifies signed exit attestation:
        let target_exit = [0x5E; 32];
        let mut exit_basin = BasinAttestationInput {
            receipt_id: [0x5B; 32],
            step_seq: 99,
            issuer_pk: comm_pk,
            fpic_granted: true,
            delta_status_zero: true,
            envelope_digest: target_exit,
            valid_ts: 80,
            tx_ts: 90,
            expires_at_ts: 500,
            theta_basin_millionths: 42_000,
            issuer_sig: [0; 64],
        };
        exit_basin.issuer_sig = comm_sk
            .sign(&canonical_basin_signing_payload(&cust_pk, &exit_basin))
            .to_bytes();
        d.ledger
            .record_basin_attestation_for_issuers(&cust_pk, &community, &exit_basin)
            .expect("exit basin");
        let exit_att = LineageExitAttestation {
            custodian_pk: cust_pk,
            basin_receipt_id: exit_basin.receipt_id,
            external_forum_pk: forum_pk,
            external_forum_sig: [0; 64],
            pro_rata_liability_settled: true,
            escrow_deposited_millionths: 100,
            required_escrow_millionths: 50,
            conservative_default_bond_charged_millionths: 0,
            exiting_unit_obstruction_found: false,
            principal_obstructing_past_deadline: false,
            fpic_biophysical_scope_only: true,
            certified_epoch: 102,
        };
        let exit_sig = forum_sk.sign(&exit_att.signing_payload(&target_exit)).to_bytes();
        let exit_req = format!(
            "{{\"jsonrpc\":\"2.0\",\"id\":34,\"method\":\"membrane.lineage_exit\",\"params\":{{\"auth_token\":\"{token_hex}\",\"target_id\":\"{}\",\"basin_receipt_id\":\"{}\",\"now_secs\":\"102\",\"attestation\":{{\"basin_receipt_id\":\"{}\",\"external_forum_pk\":\"{}\",\"external_forum_sig\":\"{}\",\"pro_rata_liability_settled\":true,\"escrow_deposited_millionths\":100,\"required_escrow_millionths\":50,\"conservative_default_bond_charged_millionths\":0,\"exiting_unit_obstruction_found\":false,\"principal_obstructing_past_deadline\":false,\"fpic_biophysical_scope_only\":true,\"certified_epoch\":\"102\"}}}}}}",
            encode_hex(&target_exit),
            encode_hex(&exit_basin.receipt_id),
            encode_hex(&exit_basin.receipt_id),
            encode_hex(&forum_pk),
            encode_hex(&exit_sig),
        );
        assert!(d.dispatch_json_rpc_line(&exit_req).contains("\"AuthorizedCleanExit\""));

        // Restart daemon with ONLY w2_pk (w1_pk retired!): MUST rehydrate cleanly and keep allostatic wear + novelty alert!
        drop(d);
        let ledger2 = CustodyLedger::open_with_key(&db_path, [0x77; 32]).expect("reopen2");
        let d2 = MembraneDaemonState::new(
            ledger2,
            OcapPolicyConfig::default_calibrated(),
            group_vk,
            cust_pk,
            tech_pk,
            coll_pk,
            token,
        )
        .expect("d2")
        .with_attested_sovereigns(sovereigns)
        .expect("sov2")
        .with_attested_issuers(new_w.clone())
        .expect("iss2")
        .with_attested_watchdogs(watchdogs.clone())
        .expect("wd2")
        .with_novelty_gate(s3_pk, new_w, watchdogs)
        .expect("gate2")
        .with_allostatic_care(100, 30, 50)
        .expect("care2")
        .with_waiver_policy(
            forum_pk,
            perim,
            20,
            1,
            10,
            100,
            12,
            &forum_sk.sign(&waiver_msg).to_bytes(),
        )
        .expect("waiver2")
        .with_partition_policy(
            10,
            40,
            15,
            3,
            5,
            forum_pk,
            s3_pk,
            [wit1_pk, wit2_pk, wit3_pk].into_iter().collect(),
            &forum_sk.sign(&part_msg).to_bytes(),
        )
        .expect("part2")
        .with_host_clock(105);
        assert_eq!(d2.allostatic_care.as_ref().expect("c2").w_allostatic(), 75);
        assert!(d2.allostatic_care.as_ref().expect("c2").vital_floor_breached());
        assert_eq!(d2.novelty_gate.as_ref().expect("g2").rehydrated_immediate_len(), 1);
        assert!(!d2.halt_latch.is_latched());

        let _ = fs::remove_dir_all(&dir);
    }

    #[test]
    fn r20_fixes_f2_through_f4_end_to_end() {
        let (dir, db_path, _sock) = temp_paths("r20_all");
        let ledger = CustodyLedger::open_with_key(&db_path, [0x78; 32]).expect("open");

        let group_sk = SigningKey::from_bytes(&[0x31; 32]);
        let sov_sk = SigningKey::from_bytes(&[0x32; 32]);
        let trn_sk = SigningKey::from_bytes(&[0x33; 32]);
        let cust_sk = SigningKey::from_bytes(&[0x34; 32]);
        let tech_sk = SigningKey::from_bytes(&[0x35; 32]);
        let coll_sk = SigningKey::from_bytes(&[0x36; 32]);
        let s3_sk = SigningKey::from_bytes(&[0x37; 32]);
        let forum_sk = SigningKey::from_bytes(&[0x38; 32]);
        let comm_sk = SigningKey::from_bytes(&[0x39; 32]);
        let w1_sk = SigningKey::from_bytes(&[0x3A; 32]);
        let w2_sk = SigningKey::from_bytes(&[0x3B; 32]);
        let wd1_sk = SigningKey::from_bytes(&[0x3C; 32]);
        let wd2_sk = SigningKey::from_bytes(&[0x3D; 32]);
        let rogue_sk = SigningKey::from_bytes(&[0x3E; 32]);
        let g1_pk = [0x91; 32];

        let token = [0xEE; 32];
        let token_hex = encode_hex(&token);

        let group_vk = group_sk.verifying_key().to_bytes();
        let sov_pk = sov_sk.verifying_key().to_bytes();
        let cust_pk = cust_sk.verifying_key().to_bytes();
        let tech_pk = tech_sk.verifying_key().to_bytes();
        let coll_pk = coll_sk.verifying_key().to_bytes();
        let s3_pk = s3_sk.verifying_key().to_bytes();
        let forum_pk = forum_sk.verifying_key().to_bytes();
        let comm_pk = comm_sk.verifying_key().to_bytes();
        let w1_pk = w1_sk.verifying_key().to_bytes();
        let w2_pk = w2_sk.verifying_key().to_bytes();
        let wd1_pk = wd1_sk.verifying_key().to_bytes();
        let wd2_pk = wd2_sk.verifying_key().to_bytes();
        let rogue_pk = rogue_sk.verifying_key().to_bytes();

        let sovereigns: BTreeSet<[u8; 32]> = [sov_pk].into_iter().collect();
        let community: BTreeSet<[u8; 32]> = [comm_pk].into_iter().collect();
        let forums: BTreeSet<[u8; 32]> = [forum_pk].into_iter().collect();
        let workers: BTreeSet<[u8; 32]> = [w1_pk].into_iter().collect();
        let watchdogs: BTreeSet<[u8; 32]> = [wd1_pk, wd2_pk].into_iter().collect();
        let grp_set: BTreeSet<[u8; 32]> = [g1_pk].into_iter().collect();
        let perim = [0xAC; 32];
        let waiver_pol_msg =
            WaiverPerimeterLedger::policy_message(&cust_pk, &forum_pk, &perim, 20, 1, 10, 100, 12);
        let waiver_pol_sig = forum_sk.sign(&waiver_pol_msg).to_bytes();
        let part_pol_msg = PartitionDutyCycleGuard::policy_message(
            &cust_pk, &forum_pk, &s3_pk, 10, 40, 15, 3, 5, &grp_set,
        );
        let part_pol_sig = forum_sk.sign(&part_pol_msg).to_bytes();

        let mut d = MembraneDaemonState::new(
            ledger,
            OcapPolicyConfig::default_calibrated(),
            group_vk,
            cust_pk,
            tech_pk,
            coll_pk,
            token,
        )
        .expect("d")
        .with_attested_sovereigns(sovereigns.clone())
        .expect("sov")
        .with_attested_community_issuers(community.clone())
        .expect("comm")
        .with_attested_external_forums(forums.clone())
        .expect("forums")
        .with_attested_issuers(workers.clone())
        .expect("issuers")
        .with_attested_watchdogs(watchdogs.clone())
        .expect("watchdogs")
        .with_novelty_gate(s3_pk, workers.clone(), watchdogs.clone())
        .expect("gate")
        .with_allostatic_care(100, 30, 50)
        .expect("care")
        .with_waiver_policy(forum_pk, perim, 20, 1, 10, 100, 12, &waiver_pol_sig)
        .expect("waiver_policy")
        .with_partition_policy(10, 40, 15, 3, 5, forum_pk, s3_pk, grp_set.clone(), &part_pol_sig)
        .expect("partition_policy")
        .with_host_clock(100);

        // F2(a): Register lease with max_renewals=1, renew once cleanly, restart, then 2nd renewal hits breach + latch.
        let lease_id = [0x88; 32];
        let lease_msg =
            EmergencyLease::issue_message(&lease_id, 100, 104, 1, true, &perim, &cust_pk);
        let reg_req = format!(
            "{{\"jsonrpc\":\"2.0\",\"id\":1,\"method\":\"membrane.waiver_register\",\"params\":{{\"auth_token\":\"{token_hex}\",\"lease_id\":\"{}\",\"issued_epoch\":\"100\",\"sunset_epoch\":\"104\",\"max_renewals\":1,\"reversible_non_halt_constraint\":true,\"perimeter_id\":\"{}\",\"external_forum_pk\":\"{}\",\"external_forum_sig\":\"{}\",\"now_secs\":\"100\"}}}}",
            encode_hex(&lease_id),
            encode_hex(&perim),
            encode_hex(&forum_pk),
            encode_hex(&forum_sk.sign(&lease_msg).to_bytes()),
        );
        assert!(d.dispatch_json_rpc_line(&reg_req).contains("\"registered\":true"));
        d.advance_host_clock(101).expect("101");

        let ren1_msg = EmergencyLease::renewal_message_for_parts(
            &cust_pk, &perim, &forum_pk, &lease_id, 1, 107,
        );
        let ren1_req = format!(
            "{{\"jsonrpc\":\"2.0\",\"id\":2,\"method\":\"membrane.waiver_renew\",\"params\":{{\"auth_token\":\"{token_hex}\",\"perimeter_id\":\"{}\",\"lease_id\":\"{}\",\"new_sunset_epoch\":\"107\",\"external_counter_sig\":\"{}\",\"now_secs\":\"101\"}}}}",
            encode_hex(&perim),
            encode_hex(&lease_id),
            encode_hex(&forum_sk.sign(&ren1_msg).to_bytes()),
        );
        let ren1_resp = d.dispatch_json_rpc_line(&ren1_req);
        assert!(
            ren1_resp.contains("\"renewed\":true") && ren1_resp.contains("\"renewals_used\":1"),
            "expected valid 1st waiver_renew: {ren1_resp}"
        );

        // Restart daemon and test 2nd renewal hits max_renewals breach + persists latch:
        drop(d);
        let ledger2 = CustodyLedger::open_with_key(&db_path, [0x78; 32]).expect("reopen2");
        let mut d = MembraneDaemonState::new(
            ledger2,
            OcapPolicyConfig::default_calibrated(),
            group_vk,
            cust_pk,
            tech_pk,
            coll_pk,
            token,
        )
        .expect("d2")
        .with_attested_sovereigns(sovereigns.clone())
        .expect("sov2")
        .with_attested_community_issuers(community.clone())
        .expect("comm2")
        .with_attested_external_forums(forums.clone())
        .expect("forums2")
        .with_attested_issuers(workers.clone())
        .expect("issuers2")
        .with_attested_watchdogs(watchdogs.clone())
        .expect("watchdogs2")
        .with_novelty_gate(s3_pk, workers.clone(), watchdogs.clone())
        .expect("gate2")
        .with_allostatic_care(100, 30, 50)
        .expect("care2")
        .with_waiver_policy(forum_pk, perim, 20, 1, 10, 100, 12, &waiver_pol_sig)
        .expect("waiver_policy2")
        .with_partition_policy(10, 40, 15, 3, 5, forum_pk, s3_pk, grp_set.clone(), &part_pol_sig)
        .expect("partition_policy2")
        .with_host_clock(102);

        let ren2_msg = EmergencyLease::renewal_message_for_parts(
            &cust_pk, &perim, &forum_pk, &lease_id, 2, 108,
        );
        let ren2_req = format!(
            "{{\"jsonrpc\":\"2.0\",\"id\":3,\"method\":\"membrane.waiver_renew\",\"params\":{{\"auth_token\":\"{token_hex}\",\"perimeter_id\":\"{}\",\"lease_id\":\"{}\",\"new_sunset_epoch\":\"108\",\"external_counter_sig\":\"{}\",\"now_secs\":\"102\"}}}}",
            encode_hex(&perim),
            encode_hex(&lease_id),
            encode_hex(&forum_sk.sign(&ren2_msg).to_bytes()),
        );
        let ren2_resp = d.dispatch_json_rpc_line(&ren2_req);
        assert!(ren2_resp.contains("-32003"), "2nd waiver_renew must fail max_renewals exhaustion: {ren2_resp}");
        assert!(!d.halt_latch.is_latched());

        // Registering a second waiver within the rolling window trips WaiverPerimeterLedger breach + T7 latch!
        let lease2_id = [0x89; 32];
        let lease2_msg =
            EmergencyLease::issue_message(&lease2_id, 102, 105, 0, true, &perim, &cust_pk);
        let reg2_req = format!(
            "{{\"jsonrpc\":\"2.0\",\"id\":301,\"method\":\"membrane.waiver_register\",\"params\":{{\"auth_token\":\"{token_hex}\",\"lease_id\":\"{}\",\"issued_epoch\":\"102\",\"sunset_epoch\":\"105\",\"max_renewals\":0,\"reversible_non_halt_constraint\":true,\"perimeter_id\":\"{}\",\"external_forum_pk\":\"{}\",\"external_forum_sig\":\"{}\",\"now_secs\":\"102\"}}}}",
            encode_hex(&lease2_id),
            encode_hex(&perim),
            encode_hex(&forum_pk),
            encode_hex(&forum_sk.sign(&lease2_msg).to_bytes()),
        );
        let reg2_resp = d.dispatch_json_rpc_line(&reg2_req);
        assert!(reg2_resp.contains("-32003"), "2nd overlapping waiver must breach cap: {reg2_resp}");
        assert!(d.halt_latch.is_latched());

        // Release latch first, keeping waiver breach unreleased -> F4(b) accept_sentence must still fail closed!
        let rel_dig = [0x61; 32];
        let rel_msg = d.halt_latch.release_message(102, &rel_dig);
        let rel_req = format!(
            "{{\"jsonrpc\":\"2.0\",\"id\":4,\"method\":\"membrane.halt_release\",\"params\":{{\"auth_token\":\"{token_hex}\",\"release_epoch\":\"102\",\"verification_digest\":\"{}\",\"technical_sig\":\"{}\",\"collegiate_sig\":\"{}\"}}}}",
            encode_hex(&rel_dig),
            encode_hex(&tech_sk.sign(&rel_msg).to_bytes()),
            encode_hex(&coll_sk.sign(&rel_msg).to_bytes()),
        );
        assert!(d.dispatch_json_rpc_line(&rel_req).contains("\"latched\":false"));

        // Build one valid attested step payload for accept_sentence checks:
        let healthy_str = "{\"state\":{\"l\":300000,\"u\":700000,\"c\":900000,\"b\":50000,\"r\":1000000,\"n_eff\":100000,\"defect\":0,\"tts\":100,\"ttr_eff\":50,\"accept_threshold\":500000,\"band_width\":50000,\"instrument_sealed\":true,\"guards\":[900000,900000,900000,900000,900000,900000,900000],\"reversible\":true,\"vital_floor_breached\":false,\"gov_floor_breached\":false,\"gov_corrupt\":false,\"lethal_omission\":false,\"reopen_sealed\":false,\"clocks_missing\":false,\"basin_unverified\":false}}";
        let healthy_bytes = healthy_str.as_bytes();
        let healthy_dig = stoch_custody::canonical_envelope_digest(healthy_bytes).expect("hdig");
        let mut bi = BasinAttestationInput {
            receipt_id: [0xC1; 32],
            step_seq: 1,
            issuer_pk: comm_pk,
            fpic_granted: true,
            delta_status_zero: true,
            envelope_digest: healthy_dig,
            valid_ts: 95,
            tx_ts: 98,
            expires_at_ts: 500,
            theta_basin_millionths: 10,
            issuer_sig: [0; 64],
        };
        bi.issuer_sig = comm_sk
            .sign(&canonical_basin_signing_payload(&cust_pk, &bi))
            .to_bytes();
        d.ledger
            .record_basin_attestation_for_issuers(&cust_pk, &community, &bi)
            .expect("basin");
        let mut cert = TransportDelegationCert {
            sovereign_pk: sov_pk,
            transport_pk: trn_sk.verifying_key().to_bytes(),
            custodian_pk: cust_pk,
            capability_mask: 0x1F,
            delegation_seq: 1,
            issued_at: 95,
            ttl_secs: 600,
            sovereign_sig: [0; 64],
            transport_pop_sig: [0; 64],
        };
        cert.sovereign_sig = sov_sk.sign(&cert.canonical_payload()).to_bytes();
        cert.transport_pop_sig = trn_sk.sign(&cert.pop_message()).to_bytes();

        let sentence_str = "{\"sentence\":{\"l\":300000,\"u\":700000,\"c\":900000,\"b\":50000,\"r\":1000000,\"n_eff\":100000,\"defect\":0,\"guards\":[900000,900000,900000,900000,900000,900000,900000],\"accept_threshold\":500000,\"band_width\":50000,\"budget\":1000,\"elapsed\":10,\"proposition\":0,\"site\":0,\"step_index\":0,\"reopen_sealed\":false},\"claim\":{\"fde_state\":\"Both\",\"local_consistency\":\"Contested\",\"codd_status\":\"Known\",\"codd_value\":\"1\"}}";
        let sentence_bytes = sentence_str.as_bytes();
        let sentence_dig =
            stoch_custody::canonical_envelope_digest(sentence_bytes).expect("sdig");
        let mut s_bi = BasinAttestationInput {
            receipt_id: [0xC2; 32],
            step_seq: 2,
            issuer_pk: comm_pk,
            fpic_granted: true,
            delta_status_zero: true,
            envelope_digest: sentence_dig,
            valid_ts: 95,
            tx_ts: 98,
            expires_at_ts: 500,
            theta_basin_millionths: 10,
            issuer_sig: [0; 64],
        };
        s_bi.issuer_sig = comm_sk
            .sign(&canonical_basin_signing_payload(&cust_pk, &s_bi))
            .to_bytes();
        d.ledger
            .record_basin_attestation_for_issuers(&cust_pk, &community, &s_bi)
            .expect("s_basin");
        let s_ctrl_msg = control_signing_payload(&cust_pk, &[0xD1; 32], 100, 100, sentence_bytes);
        let s_ctrl_sig = trn_sk.sign(&s_ctrl_msg).to_bytes();
        let mut cert2 = TransportDelegationCert {
            sovereign_pk: sov_pk,
            transport_pk: trn_sk.verifying_key().to_bytes(),
            custodian_pk: cust_pk,
            capability_mask: 0x1F,
            delegation_seq: 2,
            issued_at: 95,
            ttl_secs: 600,
            sovereign_sig: [0; 64],
            transport_pop_sig: [0; 64],
        };
        cert2.sovereign_sig = sov_sk.sign(&cert2.canonical_payload()).to_bytes();
        cert2.transport_pop_sig = trn_sk.sign(&cert2.pop_message()).to_bytes();

        let accept_req = format!(
            "{{\"jsonrpc\":\"2.0\",\"id\":5,\"method\":\"membrane.accept_sentence\",\"params\":{{\"auth_token\":\"{token_hex}\",\"steps\":[{{\"cert\":{{\"sovereign_pk\":\"{}\",\"transport_pk\":\"{}\",\"custodian_pk\":\"{}\",\"capability_mask\":31,\"delegation_seq\":\"2\",\"issued_at\":\"95\",\"ttl_secs\":\"600\",\"sovereign_sig\":\"{}\",\"transport_pop_sig\":\"{}\"}},\"control_sig\":\"{}\",\"canonical_u_hex\":\"{}\",\"ucan_cid\":\"{}\",\"envelope_digest\":\"{}\",\"valid_ts\":\"100\",\"tx_ts\":\"100\",\"now_secs\":\"102\",\"basin_receipt_id\":\"{}\"}}]}}}}",
            encode_hex(&cert2.sovereign_pk),
            encode_hex(&cert2.transport_pk),
            encode_hex(&cert2.custodian_pk),
            encode_hex(&cert2.sovereign_sig),
            encode_hex(&cert2.transport_pop_sig),
            encode_hex(&s_ctrl_sig),
            encode_hex(sentence_bytes),
            encode_hex(&[0xD1; 32]),
            encode_hex(&sentence_dig),
            encode_hex(&s_bi.receipt_id),
        );
        let accept_while_waiver = d.dispatch_json_rpc_line(&accept_req);
        assert!(
            accept_while_waiver.contains("-32003"),
            "F4(b) unreleased waiver breach must block accept_sentence: {accept_while_waiver}"
        );

        // Clear waiver breach so only partition guard + paraconsistent normalization are tested next:
        let clr_dig = [0x62; 32];
        let clr_msg = d
            .waiver_ledger
            .as_ref()
            .expect("wl")
            .breach_clearance_message(102, 1, &clr_dig, 102);
        let clr_req = format!(
            "{{\"jsonrpc\":\"2.0\",\"id\":6,\"method\":\"membrane.waiver_clear_breach\",\"params\":{{\"auth_token\":\"{token_hex}\",\"audit_digest\":\"{}\",\"external_forum_sig\":\"{}\",\"now_secs\":\"102\"}}}}",
            encode_hex(&clr_dig),
            encode_hex(&forum_sk.sign(&clr_msg).to_bytes()),
        );
        assert!(d.dispatch_json_rpc_line(&clr_req).contains("\"has_unreleased_breach\":false"));

        // F2(b): Partition stand-down couples into seal_and_step (InwardAction regime_tag:2) AND blocks accept_sentence!
        let part_req = format!(
            "{{\"jsonrpc\":\"2.0\",\"id\":7,\"method\":\"membrane.partition_record\",\"params\":{{\"auth_token\":\"{token_hex}\",\"group_id\":\"{}\",\"duration_epochs\":\"11\",\"now_secs\":\"102\"}}}}",
            encode_hex(&g1_pk),
        );
        assert!(d.dispatch_json_rpc_line(&part_req).contains("\"stand_down_latched\":true"));
        let accept_while_part = d.dispatch_json_rpc_line(&accept_req);
        assert!(
            accept_while_part.contains("-32003"),
            "F4(b) latched partition stand-down must block accept_sentence: {accept_while_part}"
        );
        let ctrl_sig_d2 = trn_sk
            .sign(&control_signing_payload(
                &cust_pk,
                &[0xD2; 32],
                100,
                100,
                healthy_bytes,
            ))
            .to_bytes();
        let step_while_part = format!(
            "{{\"jsonrpc\":\"2.0\",\"id\":8,\"method\":\"membrane.seal_and_step\",\"params\":{{\"auth_token\":\"{token_hex}\",\"cert\":{{\"sovereign_pk\":\"{}\",\"transport_pk\":\"{}\",\"custodian_pk\":\"{}\",\"capability_mask\":31,\"delegation_seq\":\"1\",\"issued_at\":\"95\",\"ttl_secs\":\"600\",\"sovereign_sig\":\"{}\",\"transport_pop_sig\":\"{}\"}},\"control_sig\":\"{}\",\"canonical_u_hex\":\"{}\",\"ucan_cid\":\"{}\",\"envelope_digest\":\"{}\",\"valid_ts\":\"100\",\"tx_ts\":\"100\",\"now_secs\":\"102\",\"basin_receipt_id\":\"{}\"}}}}",
            encode_hex(&cert.sovereign_pk),
            encode_hex(&cert.transport_pk),
            encode_hex(&cert.custodian_pk),
            encode_hex(&cert.sovereign_sig),
            encode_hex(&cert.transport_pop_sig),
            encode_hex(&ctrl_sig_d2),
            encode_hex(healthy_bytes),
            encode_hex(&[0xD2; 32]),
            encode_hex(&healthy_dig),
            encode_hex(&bi.receipt_id),
        );
        let step_part_resp = d.dispatch_json_rpc_line(&step_while_part);
        assert!(
            step_part_resp.contains("\"regime_tag\":2"),
            "F2(b) partition stand-down must force InwardAction despite gov_floor_breached:false: {step_part_resp}"
        );

        // Clear partition stand-down (corroborated):
        let p_dig = [0x63; 32];
        let (st_p, corr_msg) = {
            let pg = d.partition_guard.as_ref().expect("pg");
            let st_b = pg.status(&g1_pk, 102);
            let c_msg = pg.reconciliation_message(&g1_pk, st_b.stand_down_seq, &p_dig, 102);
            (st_b, c_msg)
        };
        let _ = st_p;
        let pclr1 = format!(
            "{{\"jsonrpc\":\"2.0\",\"id\":9,\"method\":\"membrane.partition_clear\",\"params\":{{\"auth_token\":\"{token_hex}\",\"stage\":\"corroborated\",\"group_id\":\"{}\",\"digest\":\"{}\",\"signature\":\"{}\",\"now_secs\":\"102\"}}}}",
            encode_hex(&g1_pk),
            encode_hex(&p_dig),
            encode_hex(&forum_sk.sign(&corr_msg).to_bytes()),
        );
        assert!(d.dispatch_json_rpc_line(&pclr1).contains("\"stand_down_latched\":false"));

        // F4(b): Paraconsistent Contradictory verdict_tag:3 must zero site and margin!
        let s_ctrl_sig_d3 = trn_sk
            .sign(&control_signing_payload(
                &cust_pk,
                &[0xD3; 32],
                100,
                100,
                sentence_bytes,
            ))
            .to_bytes();
        let contra_accept = format!(
            "{{\"jsonrpc\":\"2.0\",\"id\":11,\"method\":\"membrane.accept_sentence\",\"params\":{{\"auth_token\":\"{token_hex}\",\"claim\":{{\"fde_state\":\"Both\",\"local_consistency\":\"Contested\",\"codd_status\":\"Known\",\"codd_value\":\"1\"}},\"steps\":[{{\"cert\":{{\"sovereign_pk\":\"{}\",\"transport_pk\":\"{}\",\"custodian_pk\":\"{}\",\"capability_mask\":31,\"delegation_seq\":\"2\",\"issued_at\":\"95\",\"ttl_secs\":\"600\",\"sovereign_sig\":\"{}\",\"transport_pop_sig\":\"{}\"}},\"control_sig\":\"{}\",\"canonical_u_hex\":\"{}\",\"ucan_cid\":\"{}\",\"envelope_digest\":\"{}\",\"valid_ts\":\"100\",\"tx_ts\":\"100\",\"now_secs\":\"102\",\"basin_receipt_id\":\"{}\"}}]}}}}\n",
            encode_hex(&cert2.sovereign_pk),
            encode_hex(&cert2.transport_pk),
            encode_hex(&cert2.custodian_pk),
            encode_hex(&cert2.sovereign_sig),
            encode_hex(&cert2.transport_pop_sig),
            encode_hex(&s_ctrl_sig_d3),
            encode_hex(sentence_bytes),
            encode_hex(&[0xD3; 32]),
            encode_hex(&sentence_dig),
            encode_hex(&s_bi.receipt_id),
        );
        let contra_resp = d.dispatch_json_rpc_line(&contra_accept);
        assert!(
            contra_resp.contains("\"verdict_tag\":3")
                && contra_resp.contains("\"site\":0")
                && contra_resp.contains("\"margin\":0")
                && contra_resp.contains("\"admissible\":false"),
            "F4(b) Contradictory boundary must zero site and margin: {contra_resp}"
        );

        // F4(a): submit_contestation rejects self-contestation, rogue issuer, zero target_seal_hash, oversized statement, and >4/sec!
        let target_seal = [0xAA; 32];
        let self_msg = ContestationRecord::signing_payload_for_custodian(
            &cust_pk,
            &cust_pk,
            2,
            &target_seal,
            true,
            b"self",
        );
        let self_req = format!(
            "{{\"jsonrpc\":\"2.0\",\"id\":12,\"method\":\"membrane.submit_contestation\",\"params\":{{\"auth_token\":\"{token_hex}\",\"issuer_pk\":\"{}\",\"epoch\":2,\"target_seal_hash\":\"{}\",\"delta_status_zero\":true,\"statement\":\"self\",\"now_secs\":\"102\",\"signature\":\"{}\"}}}}",
            encode_hex(&cust_pk),
            encode_hex(&target_seal),
            encode_hex(&cust_sk.sign(&self_msg).to_bytes()),
        );
        assert!(d.dispatch_json_rpc_line(&self_req).contains("-32003"));

        let rogue_msg = ContestationRecord::signing_payload_for_custodian(
            &cust_pk,
            &rogue_pk,
            2,
            &target_seal,
            true,
            b"rogue",
        );
        let rogue_req = format!(
            "{{\"jsonrpc\":\"2.0\",\"id\":13,\"method\":\"membrane.submit_contestation\",\"params\":{{\"auth_token\":\"{token_hex}\",\"issuer_pk\":\"{}\",\"epoch\":2,\"target_seal_hash\":\"{}\",\"delta_status_zero\":true,\"statement\":\"rogue\",\"now_secs\":\"102\",\"signature\":\"{}\"}}}}",
            encode_hex(&rogue_pk),
            encode_hex(&target_seal),
            encode_hex(&rogue_sk.sign(&rogue_msg).to_bytes()),
        );
        assert!(d.dispatch_json_rpc_line(&rogue_req).contains("-32003"));

        let zero_target = [0_u8; 32];
        let zero_msg = ContestationRecord::signing_payload_for_custodian(
            &cust_pk,
            &w1_pk,
            2,
            &zero_target,
            true,
            b"zero",
        );
        let zero_req = format!(
            "{{\"jsonrpc\":\"2.0\",\"id\":14,\"method\":\"membrane.submit_contestation\",\"params\":{{\"auth_token\":\"{token_hex}\",\"issuer_pk\":\"{}\",\"epoch\":2,\"target_seal_hash\":\"{}\",\"delta_status_zero\":true,\"statement\":\"zero\",\"now_secs\":\"102\",\"signature\":\"{}\"}}}}",
            encode_hex(&w1_pk),
            encode_hex(&zero_target),
            encode_hex(&w1_sk.sign(&zero_msg).to_bytes()),
        );
        assert!(d.dispatch_json_rpc_line(&zero_req).contains("-32003"));

        let huge_stmt = "a".repeat(MAX_DAEMON_DTN_PAYLOAD_BYTES + 1);
        let huge_msg = ContestationRecord::signing_payload_for_custodian(
            &cust_pk,
            &w1_pk,
            2,
            &target_seal,
            true,
            huge_stmt.as_bytes(),
        );
        let huge_req = format!(
            "{{\"jsonrpc\":\"2.0\",\"id\":15,\"method\":\"membrane.submit_contestation\",\"params\":{{\"auth_token\":\"{token_hex}\",\"issuer_pk\":\"{}\",\"epoch\":2,\"target_seal_hash\":\"{}\",\"delta_status_zero\":true,\"statement\":\"{huge_stmt}\",\"now_secs\":\"102\",\"signature\":\"{}\"}}}}",
            encode_hex(&w1_pk),
            encode_hex(&target_seal),
            encode_hex(&w1_sk.sign(&huge_msg).to_bytes()),
        );
        assert!(d.dispatch_json_rpc_line(&huge_req).contains("-32602"));

        for seq_i in 0..5 {
            let s = format!("ok-{seq_i}");
            let m = ContestationRecord::signing_payload_for_custodian(
                &cust_pk,
                &w1_pk,
                2,
                &target_seal,
                true,
                s.as_bytes(),
            );
            let r = format!(
                "{{\"jsonrpc\":\"2.0\",\"id\":{},\"method\":\"membrane.submit_contestation\",\"params\":{{\"auth_token\":\"{token_hex}\",\"issuer_pk\":\"{}\",\"epoch\":2,\"target_seal_hash\":\"{}\",\"delta_status_zero\":true,\"statement\":\"{s}\",\"now_secs\":\"102\",\"signature\":\"{}\"}}}}",
                20 + seq_i,
                encode_hex(&w1_pk),
                encode_hex(&target_seal),
                encode_hex(&w1_sk.sign(&m).to_bytes()),
            );
            let resp = d.dispatch_json_rpc_line(&r);
            if seq_i < 4 {
                assert!(resp.contains("\"verified\":true"), "expected ok for {seq_i}: {resp}");
            } else {
                assert!(resp.contains("-32012"), "5th contestation/sec must rate-limit: {resp}");
            }
        }

        // F3(a): rotating w1_pk -> w2_pk WITHOUT listing w1_pk in retired_workers fails closed (-32012):
        let new_w: BTreeSet<[u8; 32]> = [w2_pk].into_iter().collect();
        let empty_ret: BTreeSet<[u8; 32]> = BTreeSet::new();
        let bad_era_msg = NoveltyIntakeGate::<Vec<u8>>::key_era_message(
            &cust_pk, &s3_pk, 1, &new_w, &watchdogs, &empty_ret, &empty_ret, 102,
        );
        let bad_rot = format!(
            "{{\"jsonrpc\":\"2.0\",\"id\":30,\"method\":\"membrane.novelty_rotate_keys\",\"params\":{{\"auth_token\":\"{token_hex}\",\"era_seq\":\"1\",\"active_workers\":[\"{}\"],\"active_watchdogs\":[\"{}\",\"{}\"],\"now_secs\":\"102\",\"s3_star_sig\":\"{}\"}}}}",
            encode_hex(&w2_pk),
            encode_hex(&wd1_pk),
            encode_hex(&wd2_pk),
            encode_hex(&s3_sk.sign(&bad_era_msg).to_bytes()),
        );
        assert!(d.dispatch_json_rpc_line(&bad_rot).contains("-32012"));

        // F3(b): unretired DTN enqueue in ledger causes rehydration failure when non-empty live issuers omit w1_pk!
        let enq_sig_msg = AlgedonicDispatcher::<Vec<u8>>::submit_signing_payload(
            &cust_pk,
            &w1_pk,
            BundlePriority::DiscretionaryUrgent,
            2_500_000,
            900,
            102,
            b"dtn-alert",
        );
        let enq_sig = w1_sk.sign(&enq_sig_msg).to_bytes();
        let enq_req = format!(
            "{{\"jsonrpc\":\"2.0\",\"id\":31,\"method\":\"membrane.dtn_enqueue\",\"params\":{{\"auth_token\":\"{token_hex}\",\"issuer\":\"{}\",\"priority\":\"DiscretionaryUrgent\",\"e_t_millionths\":2500000,\"payload_utf8\":\"dtn-alert\",\"expiry_epoch\":\"900\",\"now_secs\":\"102\",\"issuer_sig\":\"{}\"}}}}",
            encode_hex(&w1_pk),
            encode_hex(&enq_sig),
        );
        assert!(d.dispatch_json_rpc_line(&enq_req).contains("\"accepted\":true"));
        drop(d);
        let ledger3 = CustodyLedger::open_with_key(&db_path, [0x78; 32]).expect("reopen3");
        let bad_rehyd = MembraneDaemonState::new(
            ledger3,
            OcapPolicyConfig::default_calibrated(),
            group_vk,
            cust_pk,
            tech_pk,
            coll_pk,
            token,
        )
        .expect("d3")
        .with_attested_issuers(new_w);
        assert!(
            matches!(bad_rehyd, Err(HostError::LeaseViolation(_))),
            "F3(b) unretired DTN issuer must fail closed during rehydration"
        );

        let _ = fs::remove_dir_all(&dir);
    }

    #[test]
    fn r21_fixes_f1_through_f5_end_to_end() {
        let (dir, db_path, _sock) = temp_paths("r21_all");
        let ledger = CustodyLedger::open_with_key(&db_path, [0x79; 32]).expect("open");

        let group_sk = SigningKey::from_bytes(&[0x51; 32]);
        let sov_sk = SigningKey::from_bytes(&[0x52; 32]);
        let cust_sk = SigningKey::from_bytes(&[0x53; 32]);
        let tech_sk = SigningKey::from_bytes(&[0x54; 32]);
        let coll_sk = SigningKey::from_bytes(&[0x55; 32]);
        let s3_sk = SigningKey::from_bytes(&[0x56; 32]);
        let forum_sk = SigningKey::from_bytes(&[0x57; 32]);
        let w1_sk = SigningKey::from_bytes(&[0x58; 32]);
        let w2_sk = SigningKey::from_bytes(&[0x59; 32]);
        let w3_sk = SigningKey::from_bytes(&[0x5A; 32]);
        let wd1_sk = SigningKey::from_bytes(&[0x5B; 32]);

        let token = [0xEF; 32];
        let token_hex = encode_hex(&token);

        let group_vk = group_sk.verifying_key().to_bytes();
        let sov_pk = sov_sk.verifying_key().to_bytes();
        let cust_pk = cust_sk.verifying_key().to_bytes();
        let tech_pk = tech_sk.verifying_key().to_bytes();
        let coll_pk = coll_sk.verifying_key().to_bytes();
        let s3_pk = s3_sk.verifying_key().to_bytes();
        let forum_pk = forum_sk.verifying_key().to_bytes();
        let w1_pk = w1_sk.verifying_key().to_bytes();
        let w2_pk = w2_sk.verifying_key().to_bytes();
        let w3_pk = w3_sk.verifying_key().to_bytes();
        let wd1_pk = wd1_sk.verifying_key().to_bytes();

        let sovereigns: BTreeSet<[u8; 32]> = [sov_pk].into_iter().collect();
        let workers: BTreeSet<[u8; 32]> = [w1_pk, w2_pk, w3_pk].into_iter().collect();
        let watchdogs: BTreeSet<[u8; 32]> = [wd1_pk].into_iter().collect();

        let base_ts = 1_797_000_000_u64;
        let part_msg = PartitionDutyCycleGuard::policy_message(
            &cust_pk, &forum_pk, &s3_pk, 10, 40, 15, 3, 5, &workers,
        );
        let part_sig = forum_sk.sign(&part_msg).to_bytes();

        let mut d = MembraneDaemonState::new(
            ledger,
            OcapPolicyConfig::default_calibrated(),
            group_vk,
            cust_pk,
            tech_pk,
            coll_pk,
            token,
        )
        .expect("d")
        .with_attested_sovereigns(sovereigns.clone())
        .expect("sov")
        .with_attested_dtn_and_novelty(workers.clone(), watchdogs.clone(), Some(s3_pk))
        .expect("dtn_nov")
        .with_partition_policy(10, 40, 15, 3, 5, forum_pk, s3_pk, workers.clone(), &part_sig)
        .expect("part_policy")
        .with_host_clock(base_ts);

        for wit in [w1_pk, w2_pk, w3_pk] {
            d.rehab_registry.insert(wit, RehabLattice::new_active_for(wit));
        }
        assert_eq!(d.epoch_state.epoch, 0);

        // F1: Partition stand-down at UNIX seconds `base_ts`, then clear + elapse probation at `base_ts + 10`:
        let part_req = format!(
            "{{\"jsonrpc\":\"2.0\",\"id\":1,\"method\":\"membrane.partition_record\",\"params\":{{\"auth_token\":\"{token_hex}\",\"group_id\":\"{}\",\"duration_epochs\":\"11\",\"now_secs\":\"{base_ts}\"}}}}",
            encode_hex(&w1_pk),
        );
        assert!(d.dispatch_json_rpc_line(&part_req).contains("\"stand_down_latched\":true"));

        let p_dig = [0x9A; 32];
        let (st_seq, c_msg, s3_msg) = {
            let pg = d.partition_guard.as_ref().expect("pg");
            let st_b = pg.status(&w1_pk, base_ts);
            let cm = pg.reconciliation_message(&w1_pk, st_b.stand_down_seq, &p_dig, base_ts + 1);
            let sm = pg.s3_star_clearance_message(&w1_pk, st_b.stand_down_seq, &p_dig, base_ts + 10);
            (st_b.stand_down_seq, cm, sm)
        };
        let _ = st_seq;
        d.advance_host_clock(base_ts + 1).expect("ts+1");
        let pclr1 = format!(
            "{{\"jsonrpc\":\"2.0\",\"id\":2,\"method\":\"membrane.partition_clear\",\"params\":{{\"auth_token\":\"{token_hex}\",\"stage\":\"corroborated\",\"group_id\":\"{}\",\"digest\":\"{}\",\"signature\":\"{}\",\"now_secs\":\"{}\"}}}}",
            encode_hex(&w1_pk),
            encode_hex(&p_dig),
            encode_hex(&forum_sk.sign(&c_msg).to_bytes()),
            base_ts + 1,
        );
        assert!(d.dispatch_json_rpc_line(&pclr1).contains("\"stand_down_latched\":false"));
        d.advance_host_clock(base_ts + 10).expect("ts+10");
        let pclr2 = format!(
            "{{\"jsonrpc\":\"2.0\",\"id\":3,\"method\":\"membrane.partition_clear\",\"params\":{{\"auth_token\":\"{token_hex}\",\"stage\":\"s3_star\",\"group_id\":\"{}\",\"digest\":\"{}\",\"signature\":\"{}\",\"now_secs\":\"{}\"}}}}",
            encode_hex(&w1_pk),
            encode_hex(&p_dig),
            encode_hex(&s3_sk.sign(&s3_msg).to_bytes()),
            base_ts + 10,
        );
        assert!(d.dispatch_json_rpc_line(&pclr2).contains("\"s3_star_audit_required\":false"));

        // Witness reconciliation with custody_epoch = 0 (<< base_ts) MUST now pass instead of permanent quarantine!
        let subj = [0x44; 32];
        let mk_wit = |sk: &SigningKey, cond: i64| -> String {
            let w = SignedWitness {
                issuer: sk.verifying_key().to_bytes(),
                subject: subj,
                epoch: 0,
                conductance_millionths: cond,
                digest: [0x12; 32],
            };
            let mut msg = DOMAIN_WITNESS_V1.to_vec();
            msg.extend_from_slice(&w.canonical_payload());
            format!(
                "{{\"issuer\":\"{}\",\"subject\":\"{}\",\"epoch\":\"0\",\"conductance_millionths\":{cond},\"digest\":\"{}\",\"issuer_sig\":\"{}\"}}",
                encode_hex(&w.issuer),
                encode_hex(&subj),
                encode_hex(&w.digest),
                encode_hex(&sk.sign(&msg).to_bytes()),
            )
        };
        let rec_req = format!(
            "{{\"jsonrpc\":\"2.0\",\"id\":4,\"method\":\"membrane.reconcile_witness\",\"params\":{{\"auth_token\":\"{token_hex}\",\"subject\":\"{}\",\"epoch\":\"0\",\"max_byzantine\":1,\"custody_epoch\":\"0\",\"now_secs\":\"{}\",\"envelopes\":[{},{},{}]}}}}" ,
            encode_hex(&subj),
            base_ts + 10,
            mk_wit(&w1_sk, 800_000),
            mk_wit(&w2_sk, 820_000),
            mk_wit(&w3_sk, 840_000),
        );
        let rec_resp = d.dispatch_json_rpc_line(&rec_req);
        assert!(
            rec_resp.contains("\"quorum_ok\":true") && rec_resp.contains("\"discards_count\":0"),
            "F1 witness weight must recover at custody_epoch=0 after probation: {rec_resp}"
        );

        // F5: Signed contestation replay MUST be rejected idempotently (-32003), without inflating CONTESTATIONS!
        let cst_seal = [0xBB; 32];
        let cst_msg = ContestationRecord::signing_payload_for_custodian(
            &cust_pk,
            &w2_pk,
            2,
            &cst_seal,
            true,
            b"once-only",
        );
        let cst_sig = encode_hex(&w2_sk.sign(&cst_msg).to_bytes());
        let cst_req = format!(
            "{{\"jsonrpc\":\"2.0\",\"id\":5,\"method\":\"membrane.submit_contestation\",\"params\":{{\"auth_token\":\"{token_hex}\",\"issuer_pk\":\"{}\",\"epoch\":2,\"target_seal_hash\":\"{}\",\"delta_status_zero\":true,\"statement\":\"once-only\",\"now_secs\":\"{}\",\"signature\":\"{cst_sig}\"}}}}",
            encode_hex(&w2_pk),
            encode_hex(&cst_seal),
            base_ts + 10,
        );
        assert!(d.dispatch_json_rpc_line(&cst_req).contains("\"verified\":true"));
        assert!(d.dispatch_json_rpc_line(&cst_req).contains("-32003"));
        assert_eq!(d.ledger.contestation_total().expect("cst total"), 1);

        // F3: Persist one DTN bundle under w2_pk and advance dtn_pop_seq cleanly; opening without w2_pk MUST fail closed, not Ok(0)!
        let dtn_msg = AlgedonicDispatcher::<Vec<u8>>::submit_signing_payload(
            &cust_pk,
            &w2_pk,
            BundlePriority::DiscretionaryUrgent,
            2_500_000,
            base_ts + 500,
            base_ts + 10,
            b"sentinel-keep",
        );
        let dtn_req = format!(
            "{{\"jsonrpc\":\"2.0\",\"id\":6,\"method\":\"membrane.dtn_enqueue\",\"params\":{{\"auth_token\":\"{token_hex}\",\"issuer\":\"{}\",\"priority\":\"DiscretionaryUrgent\",\"e_t_millionths\":2500000,\"payload_utf8\":\"sentinel-keep\",\"expiry_epoch\":\"{}\",\"now_secs\":\"{}\",\"issuer_sig\":\"{}\"}}}}",
            encode_hex(&w2_pk),
            base_ts + 500,
            base_ts + 10,
            encode_hex(&w2_sk.sign(&dtn_msg).to_bytes()),
        );
        assert!(d.dispatch_json_rpc_line(&dtn_req).contains("\"accepted\":true"));

        // F2: Rotate workers omitting w1_pk (retiring w1_pk); retired w1_pk cannot submit live contestation,
        // and restarting with stale pre-rotation worker set MUST fail closed!
        let new_w: BTreeSet<[u8; 32]> = [w2_pk, w3_pk].into_iter().collect();
        let ret_w: BTreeSet<[u8; 32]> = [w1_pk].into_iter().collect();
        let empty_wd: BTreeSet<[u8; 32]> = BTreeSet::new();
        let era_msg = NoveltyIntakeGate::<Vec<u8>>::key_era_message(
            &cust_pk,
            &s3_pk,
            1,
            &new_w,
            &watchdogs,
            &ret_w,
            &empty_wd,
            base_ts + 10,
        );
        let rot_req = format!(
            "{{\"jsonrpc\":\"2.0\",\"id\":7,\"method\":\"membrane.novelty_rotate_keys\",\"params\":{{\"auth_token\":\"{token_hex}\",\"era_seq\":\"1\",\"active_workers\":[\"{}\",\"{}\"],\"active_watchdogs\":[\"{}\"],\"retired_workers\":[\"{}\"],\"now_secs\":\"{}\",\"s3_star_sig\":\"{}\"}}}}",
            encode_hex(&w2_pk),
            encode_hex(&w3_pk),
            encode_hex(&wd1_pk),
            encode_hex(&w1_pk),
            base_ts + 10,
            encode_hex(&s3_sk.sign(&era_msg).to_bytes()),
        );
        assert!(d.dispatch_json_rpc_line(&rot_req).contains("\"rotated\":true"));

        // Keep attested_issuers synchronized on live daemon state so retired w1_pk is rejected for live contestations:
        let _ = ret_w;
        drop(d);

        // Stale pre-rotation startup config (`workers` including retired w1_pk) MUST fail closed!
        let ledger_stale = CustodyLedger::open_with_key(&db_path, [0x79; 32]).expect("reopen_stale");
        assert!(matches!(
            MembraneDaemonState::new(
                ledger_stale,
                OcapPolicyConfig::default_calibrated(),
                group_vk,
                cust_pk,
                tech_pk,
                coll_pk,
                token,
            )
            .expect("d_stale")
            .with_attested_dtn_and_novelty(workers, watchdogs.clone(), Some(s3_pk)),
            Err(HostError::LeaseViolation(_))
        ));

        // Empty attested_issuers on rehydrate_dispatcher_from_ledger MUST fail closed rather than returning Ok(0)!
        let ledger_empty = CustodyLedger::open_with_key(&db_path, [0x79; 32]).expect("reopen_empty");
        let mut d_empty = MembraneDaemonState::new(
            ledger_empty,
            OcapPolicyConfig::default_calibrated(),
            group_vk,
            cust_pk,
            tech_pk,
            coll_pk,
            token,
        )
        .expect("d_empty");
        assert!(matches!(
            d_empty.rehydrate_dispatcher_from_ledger(),
            Err(HostError::LeaseViolation(_))
        ));
        drop(d_empty);

        // Restart with rotated [w2_pk, w3_pk] succeeds cleanly, and retired w1_pk is blocked on contestation!
        let ledger_ok = CustodyLedger::open_with_key(&db_path, [0x79; 32]).expect("reopen_ok");
        let mut d_ok = MembraneDaemonState::new(
            ledger_ok,
            OcapPolicyConfig::default_calibrated(),
            group_vk,
            cust_pk,
            tech_pk,
            coll_pk,
            token,
        )
        .expect("d_ok")
        .with_attested_dtn_and_novelty(new_w, watchdogs, Some(s3_pk))
        .expect("dtn_nov_ok")
        .with_partition_policy(
            10,
            40,
            15,
            3,
            5,
            forum_pk,
            s3_pk,
            [w1_pk, w2_pk, w3_pk].into_iter().collect(),
            &part_sig,
        )
        .expect("part_ok")
        .with_host_clock(base_ts + 11);
        let ret_cst_msg = ContestationRecord::signing_payload_for_custodian(
            &cust_pk,
            &w1_pk,
            2,
            &cst_seal,
            true,
            b"retired-submit",
        );
        let ret_cst_req = format!(
            "{{\"jsonrpc\":\"2.0\",\"id\":8,\"method\":\"membrane.submit_contestation\",\"params\":{{\"auth_token\":\"{token_hex}\",\"issuer_pk\":\"{}\",\"epoch\":2,\"target_seal_hash\":\"{}\",\"delta_status_zero\":true,\"statement\":\"retired-submit\",\"now_secs\":\"{}\",\"signature\":\"{}\"}}}}",
            encode_hex(&w1_pk),
            encode_hex(&cst_seal),
            base_ts + 11,
            encode_hex(&w1_sk.sign(&ret_cst_msg).to_bytes()),
        );
        assert!(d_ok.dispatch_json_rpc_line(&ret_cst_req).contains("-32003"));

        let _ = fs::remove_dir_all(&dir);
    }

    #[test]
    fn r22_fixes_f1_through_f7_end_to_end() {
        let (dir, db_path, _sock) = temp_paths("r22_all");
        let ledger = CustodyLedger::open_with_key(&db_path, [0x7A; 32]).expect("open");

        let group_sk = SigningKey::from_bytes(&[0x61; 32]);
        let sov_sk = SigningKey::from_bytes(&[0x62; 32]);
        let cust_sk = SigningKey::from_bytes(&[0x63; 32]);
        let tech0_sk = SigningKey::from_bytes(&[0x64; 32]);
        let coll0_sk = SigningKey::from_bytes(&[0x65; 32]);
        let tech1_sk = SigningKey::from_bytes(&[0x66; 32]);
        let coll1_sk = SigningKey::from_bytes(&[0x67; 32]);
        let s3_sk = SigningKey::from_bytes(&[0x68; 32]);
        let w1_sk = SigningKey::from_bytes(&[0x69; 32]);
        let wd1_sk = SigningKey::from_bytes(&[0x6A; 32]);

        let token = [0xFA; 32];
        let token_hex = encode_hex(&token);

        let group_vk = group_sk.verifying_key().to_bytes();
        let sov_pk = sov_sk.verifying_key().to_bytes();
        let cust_pk = cust_sk.verifying_key().to_bytes();
        let tech0_pk = tech0_sk.verifying_key().to_bytes();
        let coll0_pk = coll0_sk.verifying_key().to_bytes();
        let tech1_pk = tech1_sk.verifying_key().to_bytes();
        let coll1_pk = coll1_sk.verifying_key().to_bytes();
        let s3_pk = s3_sk.verifying_key().to_bytes();
        let w1_pk = w1_sk.verifying_key().to_bytes();
        let wd1_pk = wd1_sk.verifying_key().to_bytes();

        let sovereigns: BTreeSet<[u8; 32]> = [sov_pk].into_iter().collect();
        let workers: BTreeSet<[u8; 32]> = [w1_pk].into_iter().collect();
        let watchdogs: BTreeSet<[u8; 32]> = [wd1_pk].into_iter().collect();

        let ctrl = ledger.append_control(50, 50, b"r22-ctrl-1").expect("ctrl");

        let mut d = MembraneDaemonState::new(
            ledger,
            OcapPolicyConfig::default_calibrated(),
            group_vk,
            cust_pk,
            tech0_pk,
            coll0_pk,
            token,
        )
        .expect("d")
        .with_attested_sovereigns(sovereigns.clone())
        .expect("sov")
        .with_attested_dtn_and_novelty(workers.clone(), watchdogs.clone(), Some(s3_pk))
        .expect("dtn")
        .with_allostatic_care(100, 30, 50)
        .expect("care")
        .with_host_clock(100);

        // F2: Allostatic wear + same-second recovery signature replay MUST fail on 2nd attempt!
        let wear_req = format!(
            "{{\"jsonrpc\":\"2.0\",\"id\":1,\"method\":\"membrane.allostatic_care_step\",\"params\":{{\"auth_token\":\"{token_hex}\",\"action\":\"wear\",\"units\":\"75\",\"now_secs\":\"100\"}}}}"
        );
        assert!(d.dispatch_json_rpc_line(&wear_req).contains("\"vital_floor_breached\":true"));
        let rec_msg = AllostaticCareLedger::rest_recovery_message(&cust_pk, &tech0_pk, 1, 35, 100);
        let rec_sig = encode_hex(&tech0_sk.sign(&rec_msg).to_bytes());
        let rec_req = format!(
            "{{\"jsonrpc\":\"2.0\",\"id\":2,\"method\":\"membrane.allostatic_care_step\",\"params\":{{\"auth_token\":\"{token_hex}\",\"action\":\"recovery\",\"units\":\"35\",\"verifier_pk\":\"{}\",\"verifier_sig\":\"{rec_sig}\",\"now_secs\":\"100\"}}}}",
            encode_hex(&tech0_pk),
        );
        let rec_ok = d.dispatch_json_rpc_line(&rec_req);
        assert!(
            rec_ok.contains("\"vital_floor_breached\":false")
                && rec_ok.contains("\"recovery_seq\":\"1\""),
            "expected clean recovery seq 1: {rec_ok}"
        );
        let rec_replay = d.dispatch_json_rpc_line(&rec_req);
        assert!(rec_replay.contains("-32012"), "F2 same-second replay must fail: {rec_replay}");
        assert_eq!(d.allostatic_care.as_ref().expect("care").w_allostatic(), 40);

        // F6: Reopen attestation same-second replay MUST fail!
        let sup_dig = [0x81; 32];
        let re_msg = ReopenEscrowAttestation::signing_payload(
            &cust_pk,
            &tech0_pk,
            ctrl.seq,
            1,
            90,
            100,
            8,
            &sup_dig,
            b"r22-superset",
        );
        let re_sig = encode_hex(&tech0_sk.sign(&re_msg).to_bytes());
        let re_req = format!(
            "{{\"jsonrpc\":\"2.0\",\"id\":3,\"method\":\"membrane.counter_inductive_reopen\",\"params\":{{\"auth_token\":\"{token_hex}\",\"escrow_verifier_pk\":\"{}\",\"escrow_deposit\":\"8\",\"superset_frame_digest\":\"{}\",\"prior_control_seq\":\"{}\",\"valid_ts\":\"90\",\"tx_ts\":\"100\",\"escrow_verifier_sig\":\"{re_sig}\",\"rationale_utf8\":\"r22-superset\"}}}}",
            encode_hex(&tech0_pk),
            encode_hex(&sup_dig),
            ctrl.seq,
        );
        assert!(d.dispatch_json_rpc_line(&re_req).contains("\"seq\":\"1\""));
        assert!(d.dispatch_json_rpc_line(&re_req).contains("-32003"));

        // F3: Sign dtn_pop under genesis tech0_pk, then rotate certifiers to (tech1_pk, coll1_pk),
        // then restart! Pre-rotation dtn_pop MUST replay cleanly rather than bricking startup!
        let dtn1_msg = AlgedonicDispatcher::<Vec<u8>>::submit_signing_payload(
            &cust_pk,
            &wd1_pk,
            BundlePriority::PhysicalSentinel,
            2_500_000,
            500,
            100,
            b"wd-pre-rot",
        );
        let dtn1_req = format!(
            "{{\"jsonrpc\":\"2.0\",\"id\":4,\"method\":\"membrane.dtn_enqueue\",\"params\":{{\"auth_token\":\"{token_hex}\",\"issuer\":\"{}\",\"priority\":\"PhysicalSentinel\",\"e_t_millionths\":2500000,\"payload_utf8\":\"wd-pre-rot\",\"expiry_epoch\":\"500\",\"now_secs\":\"100\",\"issuer_sig\":\"{}\"}}}}",
            encode_hex(&wd1_pk),
            encode_hex(&wd1_sk.sign(&dtn1_msg).to_bytes()),
        );
        assert!(d.dispatch_json_rpc_line(&dtn1_req).contains("\"accepted\":true"));
        let pop1_msg = MembraneDaemonState::dtn_pop_signing_payload(&cust_pk, &tech0_pk, 1, 100);
        let pop1_req = format!(
            "{{\"jsonrpc\":\"2.0\",\"id\":5,\"method\":\"membrane.dtn_pop\",\"params\":{{\"auth_token\":\"{token_hex}\",\"oversight_pk\":\"{}\",\"oversight_sig\":\"{}\",\"now_secs\":\"100\"}}}}",
            encode_hex(&tech0_pk),
            encode_hex(&tech0_sk.sign(&pop1_msg).to_bytes()),
        );
        assert!(d.dispatch_json_rpc_line(&pop1_req).contains("\"dtn_pop_seq\":\"1\""));

        let rot_msg = d.halt_latch.rotation_message(&tech1_pk, &coll1_pk, &[0xCC; 32], 101);
        d.halt_latch
            .rotate_certifiers_persisted(
                tech1_pk,
                coll1_pk,
                [0xCC; 32],
                101,
                &tech0_sk.sign(&rot_msg).to_bytes(),
                &coll0_sk.sign(&rot_msg).to_bytes(),
                &d.ledger,
            )
            .expect("rotate certifiers");

        // F7: Enqueue PhysicalSentinel up to per-watchdog cap (8), then the 9th saturates ->
        // seals DOMAIN_DAEMON_DTN_SENTINEL_OVERFLOW_V1 onto CONTINGENCY_TAPE AND latches halt_latch!
        d.advance_host_clock(102).expect("102");
        for idx in 0..8 {
            let p = format!("wd-fill-{idx}");
            let m = AlgedonicDispatcher::<Vec<u8>>::submit_signing_payload(
                &cust_pk,
                &wd1_pk,
                BundlePriority::PhysicalSentinel,
                2_500_000,
                500,
                102,
                p.as_bytes(),
            );
            let req = format!(
                "{{\"jsonrpc\":\"2.0\",\"id\":{},\"method\":\"membrane.dtn_enqueue\",\"params\":{{\"auth_token\":\"{token_hex}\",\"issuer\":\"{}\",\"priority\":\"PhysicalSentinel\",\"e_t_millionths\":2500000,\"payload_utf8\":\"{p}\",\"expiry_epoch\":\"500\",\"now_secs\":\"102\",\"issuer_sig\":\"{}\"}}}}",
                20 + idx,
                encode_hex(&wd1_pk),
                encode_hex(&wd1_sk.sign(&m).to_bytes()),
            );
            assert!(d.dispatch_json_rpc_line(&req).contains("\"accepted\":true"));
        }
        let sat_m = AlgedonicDispatcher::<Vec<u8>>::submit_signing_payload(
            &cust_pk,
            &wd1_pk,
            BundlePriority::PhysicalSentinel,
            2_500_000,
            500,
            102,
            b"wd-overflow-9",
        );
        let sat_req = format!(
            "{{\"jsonrpc\":\"2.0\",\"id\":30,\"method\":\"membrane.dtn_enqueue\",\"params\":{{\"auth_token\":\"{token_hex}\",\"issuer\":\"{}\",\"priority\":\"PhysicalSentinel\",\"e_t_millionths\":2500000,\"payload_utf8\":\"wd-overflow-9\",\"expiry_epoch\":\"500\",\"now_secs\":\"102\",\"issuer_sig\":\"{}\"}}}}",
            encode_hex(&wd1_pk),
            encode_hex(&wd1_sk.sign(&sat_m).to_bytes()),
        );
        let sat_resp = d.dispatch_json_rpc_line(&sat_req);
        assert!(
            sat_resp.contains("\"overflow_quarantined\":true")
                && sat_resp.contains("\"halt_latched\":true"),
            "F7 PhysicalSentinel saturation must seal and latch Regime III-B: {sat_resp}"
        );
        assert!(d.halt_latch.is_latched());
        // Duplicate replay of saturated PhysicalSentinel fails -32012 without bloating CONTINGENCY_TAPE:
        assert!(d.dispatch_json_rpc_line(&sat_req).contains("-32012"));
        drop(d);

        // F4: Restarting WITHOUT allostatic_care or novelty_gate fails preflight AND dispatch!
        let ledger_stripped = CustodyLedger::open_with_key(&db_path, [0x7A; 32]).expect("reopen stripped");
        let mut d_stripped = MembraneDaemonState::new(
            ledger_stripped,
            OcapPolicyConfig::default_calibrated(),
            group_vk,
            cust_pk,
            tech0_pk,
            coll0_pk,
            token,
        )
        .expect("d_stripped")
        .with_attested_sovereigns(sovereigns.clone())
        .expect("sov_s")
        .with_attested_dtn_and_novelty(workers.clone(), watchdogs.clone(), Some(s3_pk))
        .expect("dtn_s")
        .with_host_clock(105);
        assert!(matches!(
            d_stripped.verify_persisted_subsystems_configured(),
            Err(HostError::LeaseViolation(_))
        ));
        let ping_req = format!(
            "{{\"jsonrpc\":\"2.0\",\"id\":40,\"method\":\"membrane.pack_level1_cue\",\"params\":{{\"auth_token\":\"{token_hex}\",\"now_secs\":\"105\",\"regime_tag\":0,\"binding_axis_tag\":0,\"codd_status_tag\":0,\"algedonic\":false}}}}"
        );
        assert!(d_stripped.dispatch_json_rpc_line(&ping_req).contains("-32003"));
        drop(d_stripped);

        // F3 + F4 + F7: Full restart rehydrates certifier rotation, pre-rot dtn_pop, allostatic care, and latched halt cleanly!
        let ledger_full = CustodyLedger::open_with_key(&db_path, [0x7A; 32]).expect("reopen full");
        let d_full = MembraneDaemonState::new(
            ledger_full,
            OcapPolicyConfig::default_calibrated(),
            group_vk,
            cust_pk,
            tech0_pk,
            coll0_pk,
            token,
        )
        .expect("d_full")
        .with_attested_sovereigns(sovereigns)
        .expect("sov_f")
        .with_attested_dtn_and_novelty(workers, watchdogs, Some(s3_pk))
        .expect("dtn_f")
        .with_allostatic_care(100, 30, 50)
        .expect("care_f")
        .with_host_clock(105);
        d_full
            .verify_persisted_subsystems_configured()
            .expect("full restart preflight ok");
        assert_eq!(d_full.dtn_pop_seq(), 1);
        assert_eq!(d_full.halt_latch.technical_verifier_pk(), tech1_pk);
        assert!(d_full.halt_latch.is_latched());
        assert_eq!(d_full.allostatic_care.as_ref().expect("cf").recovery_seq(), 1);

        let _ = fs::remove_dir_all(&dir);
    }

    #[test]
    fn r23_fixes_f1_through_f6_end_to_end() {
        use stoch_host::governance::counter_inductive_reopen_close_message;

        let (dir, db_path, _sock) = temp_paths("r23_all");
        let ledger = CustodyLedger::open_with_key(&db_path, [0x7B; 32]).expect("open");

        let group_sk = SigningKey::from_bytes(&[0x11; 32]);
        let sov_sk = SigningKey::from_bytes(&[0x12; 32]);
        let trn_sk = SigningKey::from_bytes(&[0x13; 32]);
        let cust_sk = SigningKey::from_bytes(&[0x14; 32]);
        let tech0_sk = SigningKey::from_bytes(&[0x15; 32]);
        let coll0_sk = SigningKey::from_bytes(&[0x16; 32]);
        let tech1_sk = SigningKey::from_bytes(&[0x17; 32]);
        let coll1_sk = SigningKey::from_bytes(&[0x18; 32]);
        let comm_sk = SigningKey::from_bytes(&[0x19; 32]);
        let forum_sk = SigningKey::from_bytes(&[0x1A; 32]);
        let s3_sk = SigningKey::from_bytes(&[0x1B; 32]);
        let w1_sk = SigningKey::from_bytes(&[0x1C; 32]);

        let group_vk = group_sk.verifying_key().to_bytes();
        let cust_pk = cust_sk.verifying_key().to_bytes();
        let tech0_pk = tech0_sk.verifying_key().to_bytes();
        let coll0_pk = coll0_sk.verifying_key().to_bytes();
        let tech1_pk = tech1_sk.verifying_key().to_bytes();
        let coll1_pk = coll1_sk.verifying_key().to_bytes();
        let comm_pk = comm_sk.verifying_key().to_bytes();
        let forum_pk = forum_sk.verifying_key().to_bytes();
        let s3_pk = s3_sk.verifying_key().to_bytes();
        let w1_pk = w1_sk.verifying_key().to_bytes();
        let token = [0x4B; 32];
        let token_hex = encode_hex(&token);

        let mut sovereigns = BTreeSet::new();
        sovereigns.insert(sov_sk.verifying_key().to_bytes());
        let mut community = BTreeSet::new();
        community.insert(comm_pk);
        let mut workers = BTreeSet::new();
        workers.insert(w1_pk);
        let mut watchdogs = BTreeSet::new();
        watchdogs.insert(tech0_pk);
        let mut groups = BTreeSet::new();
        let grp_id = [0x61; 32];
        groups.insert(grp_id);

        let part_msg = PartitionDutyCycleGuard::policy_message(
            &cust_pk, &forum_pk, &s3_pk, 10, 100, 30, 3, 10, &groups,
        );
        let part_sig = forum_sk.sign(&part_msg).to_bytes();
        let part_guard = PartitionDutyCycleGuard::from_ledger(
            10,
            100,
            30,
            3,
            10,
            cust_pk,
            forum_pk,
            s3_pk,
            groups.clone(),
            &part_sig,
            &ledger,
        )
        .expect("part guard");

        let mut d = MembraneDaemonState::new(
            ledger,
            OcapPolicyConfig::default_calibrated(),
            group_vk,
            cust_pk,
            tech0_pk,
            coll0_pk,
            token,
        )
        .expect("daemon")
        .with_attested_sovereigns(sovereigns.clone())
        .expect("sov")
        .with_attested_community_issuers(community.clone())
        .expect("comm")
        .with_attested_dtn_and_novelty(workers.clone(), watchdogs.clone(), Some(s3_pk))
        .expect("dtn")
        .with_allostatic_care(100, 30, 50)
        .expect("care")
        .with_partition_guard(part_guard)
        .expect("part")
        .with_host_clock(100);

        let mk_cert = |seq: u64| {
            let mut c = TransportDelegationCert {
                sovereign_pk: sov_sk.verifying_key().to_bytes(),
                transport_pk: trn_sk.verifying_key().to_bytes(),
                custodian_pk: cust_pk,
                capability_mask: 0x1F,
                delegation_seq: seq,
                issued_at: 90,
                ttl_secs: 600,
                sovereign_sig: [0; 64],
                transport_pop_sig: [0; 64],
            };
            let p = c.canonical_payload();
            c.sovereign_sig = sov_sk.sign(&p).to_bytes();
            let pop = c.pop_message();
            c.transport_pop_sig = trn_sk.sign(&pop).to_bytes();
            format!(
                "{{\"sovereign_pk\":\"{}\",\"transport_pk\":\"{}\",\"custodian_pk\":\"{}\",\"capability_mask\":31,\"delegation_seq\":\"{seq}\",\"issued_at\":\"90\",\"ttl_secs\":\"600\",\"sovereign_sig\":\"{}\",\"transport_pop_sig\":\"{}\"}}",
                encode_hex(&c.sovereign_pk),
                encode_hex(&c.transport_pk),
                encode_hex(&c.custodian_pk),
                encode_hex(&c.sovereign_sig),
                encode_hex(&c.transport_pop_sig),
            )
        };
        let sign_u = |ucan_cid: [u8; 32], b: &[u8]| {
            let m = control_signing_payload(&cust_pk, &ucan_cid, 90, 95, b);
            trn_sk.sign(&m).to_bytes()
        };

        // Record signed positive basin receipt for healthy state & sentence steps:
        let healthy_u = "{\"state\":{\"l\":200,\"u\":400,\"c\":120,\"b\":0,\"r\":1000,\"n_eff\":1000,\"defect\":0,\"tts\":101,\"ttr_eff\":100,\"accept_threshold\":100000,\"band_width\":50000,\"instrument_sealed\":true,\"guards\":[900000,900000,900000,900000,900000,900000,900000],\"reversible\":true,\"vital_floor_breached\":false,\"gov_floor_breached\":false,\"gov_corrupt\":false,\"lethal_omission\":false,\"reopen_sealed\":false,\"clocks_missing\":false,\"basin_unverified\":false}}";
        let healthy_d = stoch_custody::canonical_envelope_digest(healthy_u.as_bytes()).expect("hd");
        let mut healthy_basin = BasinAttestationInput {
            receipt_id: [0xA1; 32],
            step_seq: 1,
            issuer_pk: comm_pk,
            fpic_granted: true,
            delta_status_zero: true,
            envelope_digest: healthy_d,
            valid_ts: 90,
            tx_ts: 95,
            expires_at_ts: 500,
            theta_basin_millionths: 250_000,
            issuer_sig: [0; 64],
        };
        healthy_basin.issuer_sig = comm_sk
            .sign(&canonical_basin_signing_payload(&cust_pk, &healthy_basin))
            .to_bytes();
        let b_req = format!(
            "{{\"jsonrpc\":\"2.0\",\"id\":1,\"method\":\"membrane.record_basin_receipt\",\"params\":{{\"auth_token\":\"{token_hex}\",\"receipt_id\":\"{}\",\"step_seq\":\"1\",\"issuer_pk\":\"{}\",\"fpic_granted\":true,\"delta_status_zero\":true,\"envelope_digest\":\"{}\",\"valid_ts\":\"90\",\"tx_ts\":\"95\",\"expires_at_ts\":\"500\",\"theta_basin_millionths\":250000,\"issuer_sig\":\"{}\"}}}}",
            encode_hex(&healthy_basin.receipt_id),
            encode_hex(&comm_pk),
            encode_hex(&healthy_d),
            encode_hex(&healthy_basin.issuer_sig),
        );
        assert!(d.dispatch_json_rpc_line(&b_req).contains("\"receipt_id\":"));

        // Seed seq=1 on CONTROL_TAPE via clean seal_and_step:
        let s1_req = format!(
            "{{\"jsonrpc\":\"2.0\",\"id\":2,\"method\":\"membrane.seal_and_step\",\"params\":{{\"auth_token\":\"{token_hex}\",\"cert\":{},\"control_sig\":\"{}\",\"canonical_u_hex\":\"{}\",\"ucan_cid\":\"{}\",\"envelope_digest\":\"{}\",\"valid_ts\":\"90\",\"tx_ts\":\"95\",\"now_secs\":\"100\"}}}}",
            mk_cert(1),
            encode_hex(&sign_u([0xB1; 32], healthy_u.as_bytes())),
            encode_hex(healthy_u.as_bytes()),
            encode_hex(&[0xB1; 32]),
            encode_hex(&healthy_d),
        );
        let s1_resp = d.dispatch_json_rpc_line(&s1_req);
        assert!(s1_resp.contains("\"regime_tag\":0"), "s1_resp: {s1_resp}");

        // F4: Signed basin receipt with theta_basin_millionths == 0 (exhausted basin) MUST keep
        // basin_attested=false and quarantine accept_sentence at site 7!
        let neg_step = "{\"l\":200,\"u\":400,\"c\":120,\"b\":0,\"r\":1000,\"n_eff\":1000,\"defect\":0,\"guards\":[500000,500000,500000,500000,500000,500000,500000],\"accept_threshold\":100000,\"band_width\":50000,\"budget\":1000,\"elapsed\":10,\"proposition\":0,\"site\":0,\"step_index\":-1,\"reopen_sealed\":false}";
        let false_claim = "{\"fde_state\":\"False\",\"local_consistency\":\"Consistent\",\"codd_status\":\"Known\",\"codd_value\":-1}";
        let sent_false_u = format!("{{\"sentence\":{neg_step},\"claim\":{false_claim}}}");
        let sent_false_d = stoch_custody::canonical_envelope_digest(sent_false_u.as_bytes()).expect("fd");
        let mut zero_theta_basin = BasinAttestationInput {
            receipt_id: [0xA2; 32],
            step_seq: 2,
            issuer_pk: comm_pk,
            fpic_granted: true,
            delta_status_zero: true,
            envelope_digest: sent_false_d,
            valid_ts: 90,
            tx_ts: 95,
            expires_at_ts: 500,
            theta_basin_millionths: 0,
            issuer_sig: [0; 64],
        };
        zero_theta_basin.issuer_sig = comm_sk
            .sign(&canonical_basin_signing_payload(&cust_pk, &zero_theta_basin))
            .to_bytes();
        let z_req = format!(
            "{{\"jsonrpc\":\"2.0\",\"id\":3,\"method\":\"membrane.record_basin_receipt\",\"params\":{{\"auth_token\":\"{token_hex}\",\"receipt_id\":\"{}\",\"step_seq\":\"2\",\"issuer_pk\":\"{}\",\"fpic_granted\":true,\"delta_status_zero\":true,\"envelope_digest\":\"{}\",\"valid_ts\":\"90\",\"tx_ts\":\"95\",\"expires_at_ts\":\"500\",\"theta_basin_millionths\":0,\"issuer_sig\":\"{}\"}}}}",
            encode_hex(&zero_theta_basin.receipt_id),
            encode_hex(&comm_pk),
            encode_hex(&sent_false_d),
            encode_hex(&zero_theta_basin.issuer_sig),
        );
        assert!(d.dispatch_json_rpc_line(&z_req).contains("\"receipt_id\":"));
        let sent_z_req = format!(
            "{{\"jsonrpc\":\"2.0\",\"id\":4,\"method\":\"membrane.accept_sentence\",\"params\":{{\"auth_token\":\"{token_hex}\",\"steps\":[{{\"cert\":{},\"control_sig\":\"{}\",\"canonical_u_hex\":\"{}\",\"ucan_cid\":\"{}\",\"envelope_digest\":\"{}\",\"valid_ts\":\"90\",\"tx_ts\":\"95\",\"now_secs\":\"100\"}}]}}}}",
            mk_cert(2),
            encode_hex(&sign_u([0xB2; 32], sent_false_u.as_bytes())),
            encode_hex(sent_false_u.as_bytes()),
            encode_hex(&[0xB2; 32]),
            encode_hex(&sent_false_d),
        );
        let sent_z_resp = d.dispatch_json_rpc_line(&sent_z_req);
        assert!(
            sent_z_resp.contains("\"basin_attested\":false") && sent_z_resp.contains("\"reason\":7"),
            "F4 non-positive theta_basin must fail basin attestation: {sent_z_resp}"
        );

        // F2: Now record positive theta_basin_millionths for sent_false_u; ClassicalNegative MUST
        // NOT yield admissible:true or verdict_tag:0!
        let mut pos_theta_basin = BasinAttestationInput {
            receipt_id: [0xA3; 32],
            step_seq: 3,
            issuer_pk: comm_pk,
            fpic_granted: true,
            delta_status_zero: true,
            envelope_digest: sent_false_d,
            valid_ts: 90,
            tx_ts: 95,
            expires_at_ts: 500,
            theta_basin_millionths: 100_000,
            issuer_sig: [0; 64],
        };
        pos_theta_basin.issuer_sig = comm_sk
            .sign(&canonical_basin_signing_payload(&cust_pk, &pos_theta_basin))
            .to_bytes();
        let pos_req = format!(
            "{{\"jsonrpc\":\"2.0\",\"id\":5,\"method\":\"membrane.record_basin_receipt\",\"params\":{{\"auth_token\":\"{token_hex}\",\"receipt_id\":\"{}\",\"step_seq\":\"3\",\"issuer_pk\":\"{}\",\"fpic_granted\":true,\"delta_status_zero\":true,\"envelope_digest\":\"{}\",\"valid_ts\":\"90\",\"tx_ts\":\"95\",\"expires_at_ts\":\"500\",\"theta_basin_millionths\":100000,\"issuer_sig\":\"{}\"}}}}",
            encode_hex(&pos_theta_basin.receipt_id),
            encode_hex(&comm_pk),
            encode_hex(&sent_false_d),
            encode_hex(&pos_theta_basin.issuer_sig),
        );
        assert!(d.dispatch_json_rpc_line(&pos_req).contains("\"receipt_id\":"));
        let sent_f_req = format!(
            "{{\"jsonrpc\":\"2.0\",\"id\":6,\"method\":\"membrane.accept_sentence\",\"params\":{{\"auth_token\":\"{token_hex}\",\"steps\":[{{\"cert\":{},\"control_sig\":\"{}\",\"canonical_u_hex\":\"{}\",\"ucan_cid\":\"{}\",\"envelope_digest\":\"{}\",\"valid_ts\":\"90\",\"tx_ts\":\"95\",\"now_secs\":\"100\"}}]}}}}",
            mk_cert(3),
            encode_hex(&sign_u([0xB3; 32], sent_false_u.as_bytes())),
            encode_hex(sent_false_u.as_bytes()),
            encode_hex(&[0xB3; 32]),
            encode_hex(&sent_false_d),
        );
        let sent_f_resp = d.dispatch_json_rpc_line(&sent_f_req);
        assert!(
            sent_f_resp.contains("\"verdict_tag\":3")
                && sent_f_resp.contains("\"reason\":9")
                && sent_f_resp.contains("\"admissible\":false")
                && sent_f_resp.contains("\"paraconsistent\":\"ClassicalNegative\""),
            "F2 ClassicalNegative must not be certified admissible/Interior: {sent_f_resp}"
        );

        // F6: Cross-custodian ContestationRecord replay is rejected with -32003 BEFORE consuming B's 4/s limit!
        let foreign_cust = [0x9F; 32];
        let replay_seal = [0xCC; 32];
        let foreign_payload = ContestationRecord::signing_payload_for_custodian(
            &foreign_cust,
            &w1_pk,
            1,
            &replay_seal,
            true,
            b"foreign",
        );
        let foreign_req = format!(
            "{{\"jsonrpc\":\"2.0\",\"id\":7,\"method\":\"membrane.submit_contestation\",\"params\":{{\"auth_token\":\"{token_hex}\",\"issuer_pk\":\"{}\",\"epoch\":1,\"target_seal_hash\":\"{}\",\"delta_status_zero\":true,\"statement\":\"foreign\",\"now_secs\":\"100\",\"signature\":\"{}\"}}}}",
            encode_hex(&w1_pk),
            encode_hex(&replay_seal),
            encode_hex(&w1_sk.sign(&foreign_payload).to_bytes()),
        );
        for _ in 0..5 {
            assert!(d.dispatch_json_rpc_line(&foreign_req).contains("-32003"));
        }
        // Honest contestation bound to cust_pk succeeds immediately (bucket was not polluted):
        let local_payload = ContestationRecord::signing_payload_for_custodian(
            &cust_pk,
            &w1_pk,
            1,
            &replay_seal,
            true,
            b"local-cust",
        );
        let local_req = format!(
            "{{\"jsonrpc\":\"2.0\",\"id\":8,\"method\":\"membrane.submit_contestation\",\"params\":{{\"auth_token\":\"{token_hex}\",\"issuer_pk\":\"{}\",\"epoch\":1,\"target_seal_hash\":\"{}\",\"delta_status_zero\":true,\"statement\":\"local-cust\",\"now_secs\":\"100\",\"signature\":\"{}\"}}}}",
            encode_hex(&w1_pk),
            encode_hex(&replay_seal),
            encode_hex(&w1_sk.sign(&local_payload).to_bytes()),
        );
        assert!(d.dispatch_json_rpc_line(&local_req).contains("\"verified\":true"));

        // F5: Live membrane.halt_rotate_certifiers updates halt_latch AND allostatic_care in place!
        let wear_req = format!(
            "{{\"jsonrpc\":\"2.0\",\"id\":9,\"method\":\"membrane.allostatic_care_step\",\"params\":{{\"auth_token\":\"{token_hex}\",\"action\":\"wear\",\"units\":\"75\",\"now_secs\":\"100\"}}}}"
        );
        assert!(d.dispatch_json_rpc_line(&wear_req).contains("true"));
        let rot_msg = d.halt_latch.rotation_message(&tech1_pk, &coll1_pk, &[0xDD; 32], 101);
        let rot_req = format!(
            "{{\"jsonrpc\":\"2.0\",\"id\":10,\"method\":\"membrane.halt_rotate_certifiers\",\"params\":{{\"auth_token\":\"{token_hex}\",\"next_technical_verifier_pk\":\"{}\",\"next_collegiate_certifier_pk\":\"{}\",\"next_fee_firewall_digest\":\"{}\",\"rotation_epoch\":\"101\",\"technical_sig\":\"{}\",\"collegiate_sig\":\"{}\"}}}}",
            encode_hex(&tech1_pk),
            encode_hex(&coll1_pk),
            encode_hex(&[0xDD; 32]),
            encode_hex(&tech0_sk.sign(&rot_msg).to_bytes()),
            encode_hex(&coll0_sk.sign(&rot_msg).to_bytes()),
        );
        d.advance_host_clock(101).expect("clk 101");
        assert!(d.dispatch_json_rpc_line(&rot_req).contains("\"rotated\":true"));
        let old_rec_msg = AllostaticCareLedger::rest_recovery_message(&cust_pk, &tech0_pk, 1, 35, 102);
        let old_rec_req = format!(
            "{{\"jsonrpc\":\"2.0\",\"id\":11,\"method\":\"membrane.allostatic_care_step\",\"params\":{{\"auth_token\":\"{token_hex}\",\"action\":\"recovery\",\"units\":\"35\",\"verifier_pk\":\"{}\",\"recovery_seq\":\"1\",\"now_secs\":\"102\",\"verifier_sig\":\"{}\"}}}}",
            encode_hex(&tech0_pk),
            encode_hex(&tech0_sk.sign(&old_rec_msg).to_bytes()),
        );
        d.advance_host_clock(102).expect("clk 102");
        assert!(d.dispatch_json_rpc_line(&old_rec_req).contains("-32012"));
        let new_rec_msg = AllostaticCareLedger::rest_recovery_message(&cust_pk, &tech1_pk, 1, 35, 102);
        let new_rec_req = format!(
            "{{\"jsonrpc\":\"2.0\",\"id\":12,\"method\":\"membrane.allostatic_care_step\",\"params\":{{\"auth_token\":\"{token_hex}\",\"action\":\"recovery\",\"units\":\"35\",\"verifier_pk\":\"{}\",\"recovery_seq\":\"1\",\"now_secs\":\"102\",\"verifier_sig\":\"{}\"}}}}",
            encode_hex(&tech1_pk),
            encode_hex(&tech1_sk.sign(&new_rec_msg).to_bytes()),
        );
        let new_rec_resp = d.dispatch_json_rpc_line(&new_rec_req);
        assert!(
            new_rec_resp.contains("\"vital_floor_breached\":false"),
            "unexpected allostatic recovery response: {new_rec_resp}"
        );

        // F3: Probation-spanning blackout ([103, 112) at now_secs=112 under probation_until=112):
        let p_trip_req = format!(
            "{{\"jsonrpc\":\"2.0\",\"id\":13,\"method\":\"membrane.partition_record\",\"params\":{{\"auth_token\":\"{token_hex}\",\"group_id\":\"{}\",\"duration_epochs\":\"11\",\"now_secs\":\"102\"}}}}",
            encode_hex(&grp_id),
        );
        let p_trip_resp = d.dispatch_json_rpc_line(&p_trip_req);
        assert!(p_trip_resp.contains("\"stand_down_latched\":true"), "p_trip: {p_trip_resp}");
        let p_clr_msg = d.partition_guard.as_ref().expect("pg").reconciliation_message(
            &grp_id,
            1,
            &[0x44; 32],
            102,
        );
        let p_clr_req = format!(
            "{{\"jsonrpc\":\"2.0\",\"id\":14,\"method\":\"membrane.partition_clear\",\"params\":{{\"auth_token\":\"{token_hex}\",\"stage\":\"corroborated\",\"group_id\":\"{}\",\"digest\":\"{}\",\"now_secs\":\"102\",\"signature\":\"{}\"}}}}",
            encode_hex(&grp_id),
            encode_hex(&[0x44; 32]),
            encode_hex(&forum_sk.sign(&p_clr_msg).to_bytes()),
        );
        let p_clr_resp = d.dispatch_json_rpc_line(&p_clr_req);
        assert!(p_clr_resp.contains("\"stand_down_latched\":false"), "p_clr: {p_clr_resp}");
        d.advance_host_clock(112).expect("clk 112");
        let p_span_req = format!(
            "{{\"jsonrpc\":\"2.0\",\"id\":15,\"method\":\"membrane.partition_record\",\"params\":{{\"auth_token\":\"{token_hex}\",\"group_id\":\"{}\",\"duration_epochs\":\"9\",\"now_secs\":\"112\"}}}}",
            encode_hex(&grp_id),
        );
        let p_span_resp = d.dispatch_json_rpc_line(&p_span_req);
        assert!(p_span_resp.contains("\"stand_down_latched\":true"), "p_span: {p_span_resp}");
        let p_clr2_msg = d.partition_guard.as_ref().expect("pg").reconciliation_message(
            &grp_id,
            2,
            &[0x45; 32],
            112,
        );
        let p_clr2_req = format!(
            "{{\"jsonrpc\":\"2.0\",\"id\":16,\"method\":\"membrane.partition_clear\",\"params\":{{\"auth_token\":\"{token_hex}\",\"stage\":\"corroborated\",\"group_id\":\"{}\",\"digest\":\"{}\",\"now_secs\":\"112\",\"signature\":\"{}\"}}}}",
            encode_hex(&grp_id),
            encode_hex(&[0x45; 32]),
            encode_hex(&forum_sk.sign(&p_clr2_msg).to_bytes()),
        );
        let p_clr2_resp = d.dispatch_json_rpc_line(&p_clr2_req);
        assert!(p_clr2_resp.contains("\"stand_down_latched\":false"), "p_clr2: {p_clr2_resp}");

        // F1: counter_inductive_reopen forces Regime III-A Quarantine(T1) on seal_and_step (even
        // with reopen_sealed:false), blocks accept_sentence (-32003), survives daemon restart, and
        // releases ONLY after dual-signed membrane.counter_inductive_close!
        let re_msg = ReopenEscrowAttestation::signing_payload(
            &cust_pk,
            &tech1_pk,
            1,
            1,
            95,
            112,
            4,
            &[0xEE; 32],
            b"reopen-r23-daemon",
        );
        let re_req = format!(
            "{{\"jsonrpc\":\"2.0\",\"id\":17,\"method\":\"membrane.counter_inductive_reopen\",\"params\":{{\"auth_token\":\"{token_hex}\",\"escrow_verifier_pk\":\"{}\",\"escrow_deposit\":\"4\",\"superset_frame_digest\":\"{}\",\"prior_control_seq\":\"1\",\"expected_reopen_seq\":\"1\",\"valid_ts\":\"95\",\"tx_ts\":\"112\",\"escrow_verifier_sig\":\"{}\",\"rationale_utf8\":\"reopen-r23-daemon\"}}}}",
            encode_hex(&tech1_pk),
            encode_hex(&[0xEE; 32]),
            encode_hex(&tech1_sk.sign(&re_msg).to_bytes()),
        );
        let re_resp = d.dispatch_json_rpc_line(&re_req);
        assert!(re_resp.contains("\"quarantine_active\":true"), "re_resp: {re_resp}");

        let s_quar_req = format!(
            "{{\"jsonrpc\":\"2.0\",\"id\":18,\"method\":\"membrane.seal_and_step\",\"params\":{{\"auth_token\":\"{token_hex}\",\"cert\":{},\"control_sig\":\"{}\",\"canonical_u_hex\":\"{}\",\"ucan_cid\":\"{}\",\"envelope_digest\":\"{}\",\"valid_ts\":\"90\",\"tx_ts\":\"95\",\"now_secs\":\"112\"}}}}",
            mk_cert(4),
            encode_hex(&sign_u([0xB4; 32], healthy_u.as_bytes())),
            encode_hex(healthy_u.as_bytes()),
            encode_hex(&[0xB4; 32]),
            encode_hex(&healthy_d),
        );
        let s_quar_resp = d.dispatch_json_rpc_line(&s_quar_req);
        assert!(
            s_quar_resp.contains("\"regime_tag\":3") && s_quar_resp.contains("\"payload_1\":1"),
            "F1 unclosed reopen must force Quarantine(T1): {s_quar_resp}"
        );
        let s_block_sent_req = format!(
            "{{\"jsonrpc\":\"2.0\",\"id\":19,\"method\":\"membrane.accept_sentence\",\"params\":{{\"auth_token\":\"{token_hex}\",\"steps\":[{{\"cert\":{},\"control_sig\":\"{}\",\"canonical_u_hex\":\"{}\",\"ucan_cid\":\"{}\",\"envelope_digest\":\"{}\",\"valid_ts\":\"90\",\"tx_ts\":\"95\",\"now_secs\":\"112\"}}]}}}}",
            mk_cert(5),
            encode_hex(&sign_u([0xB5; 32], sent_false_u.as_bytes())),
            encode_hex(sent_false_u.as_bytes()),
            encode_hex(&[0xB5; 32]),
            encode_hex(&sent_false_d),
        );
        assert!(d.dispatch_json_rpc_line(&s_block_sent_req).contains("-32003"));
        drop(d);

        // Restart hydrates active_reopen_seq from REOPEN_LOG/CONTINGENCY_TAPE and keeps Quarantine(T1)!
        let ledger_re = CustodyLedger::open_with_key(&db_path, [0x7B; 32]).expect("reopen");
        let part_guard_re = PartitionDutyCycleGuard::from_ledger(
            10,
            100,
            30,
            3,
            10,
            cust_pk,
            forum_pk,
            s3_pk,
            groups,
            &part_sig,
            &ledger_re,
        )
        .expect("part guard re");
        let mut d_re = MembraneDaemonState::new(
            ledger_re,
            OcapPolicyConfig::default_calibrated(),
            group_vk,
            cust_pk,
            tech0_pk,
            coll0_pk,
            token,
        )
        .expect("d_re")
        .with_attested_sovereigns(sovereigns)
        .expect("sov_re")
        .with_attested_community_issuers(community)
        .expect("comm_re")
        .with_attested_dtn_and_novelty(workers, watchdogs, Some(s3_pk))
        .expect("dtn_re")
        .with_allostatic_care(100, 30, 50)
        .expect("care_re")
        .with_partition_guard(part_guard_re)
        .expect("part_re")
        .with_host_clock(112);

        let s_restart_quar = format!(
            "{{\"jsonrpc\":\"2.0\",\"id\":20,\"method\":\"membrane.seal_and_step\",\"params\":{{\"auth_token\":\"{token_hex}\",\"cert\":{},\"control_sig\":\"{}\",\"canonical_u_hex\":\"{}\",\"ucan_cid\":\"{}\",\"envelope_digest\":\"{}\",\"valid_ts\":\"90\",\"tx_ts\":\"95\",\"now_secs\":\"112\"}}}}",
            mk_cert(6),
            encode_hex(&sign_u([0xB6; 32], healthy_u.as_bytes())),
            encode_hex(healthy_u.as_bytes()),
            encode_hex(&[0xB6; 32]),
            encode_hex(&healthy_d),
        );
        let s_restart_resp = d_re.dispatch_json_rpc_line(&s_restart_quar);
        assert!(
            s_restart_resp.contains("\"regime_tag\":3") && s_restart_resp.contains("\"payload_1\":1"),
            "F1 reopen quarantine must survive restart: {s_restart_resp}"
        );

        let close_msg = counter_inductive_reopen_close_message(
            &cust_pk,
            &tech1_pk,
            &coll1_pk,
            d_re.halt_latch.certifier_epoch(),
            1,
            &[0xEF; 32],
            112,
        );
        let close_req = format!(
            "{{\"jsonrpc\":\"2.0\",\"id\":21,\"method\":\"membrane.counter_inductive_close\",\"params\":{{\"auth_token\":\"{token_hex}\",\"reopen_seq\":\"1\",\"closure_digest\":\"{}\",\"now_secs\":\"112\",\"technical_sig\":\"{}\",\"collegiate_sig\":\"{}\"}}}}",
            encode_hex(&[0xEF; 32]),
            encode_hex(&tech1_sk.sign(&close_msg).to_bytes()),
            encode_hex(&coll1_sk.sign(&close_msg).to_bytes()),
        );
        assert!(d_re.dispatch_json_rpc_line(&close_req).contains("\"quarantine_active\":false"));

        let s_clear_req = format!(
            "{{\"jsonrpc\":\"2.0\",\"id\":22,\"method\":\"membrane.seal_and_step\",\"params\":{{\"auth_token\":\"{token_hex}\",\"cert\":{},\"control_sig\":\"{}\",\"canonical_u_hex\":\"{}\",\"ucan_cid\":\"{}\",\"envelope_digest\":\"{}\",\"valid_ts\":\"90\",\"tx_ts\":\"95\",\"now_secs\":\"112\"}}}}",
            mk_cert(7),
            encode_hex(&sign_u([0xB7; 32], healthy_u.as_bytes())),
            encode_hex(healthy_u.as_bytes()),
            encode_hex(&[0xB7; 32]),
            encode_hex(&healthy_d),
        );
        let s_clear_resp = d_re.dispatch_json_rpc_line(&s_clear_req);
        assert!(s_clear_resp.contains("\"regime_tag\":0"), "s_clear_resp: {s_clear_resp}");

        let _ = fs::remove_dir_all(&dir);
    }

    #[test]
    fn r24_fixes_f1_through_f3_end_to_end() {
        let (dir, db_path, _sock) = temp_paths("r24_all");
        let ledger = CustodyLedger::open_with_key(&db_path, [0x7C; 32]).expect("open");

        let group_sk = SigningKey::from_bytes(&[0x11; 32]);
        let sov_sk = SigningKey::from_bytes(&[0x12; 32]);
        let cust_sk = SigningKey::from_bytes(&[0x14; 32]);
        let tech_sk = SigningKey::from_bytes(&[0x15; 32]);
        let coll_sk = SigningKey::from_bytes(&[0x16; 32]);
        let wd_sk = SigningKey::from_bytes(&[0x17; 32]);
        let comm_sk = SigningKey::from_bytes(&[0x18; 32]);

        let group_vk = group_sk.verifying_key().to_bytes();
        let sov_pk = sov_sk.verifying_key().to_bytes();
        let cust_pk = cust_sk.verifying_key().to_bytes();
        let tech_pk = tech_sk.verifying_key().to_bytes();
        let coll_pk = coll_sk.verifying_key().to_bytes();
        let wd_pk = wd_sk.verifying_key().to_bytes();
        let comm_pk = comm_sk.verifying_key().to_bytes();
        let token = [0x4C; 32];
        let token_hex = encode_hex(&token);

        // F1: MembraneDaemonState::new rejects group_vk colliding with custodian_pk / tech_pk / coll_pk
        for bad_group in [cust_pk, tech_pk, coll_pk] {
            let l_bad = CustodyLedger::open_with_key(dir.join("bad_grp.redb"), [0x7D; 32])
                .expect("open bad");
            assert!(matches!(
                MembraneDaemonState::new(
                    l_bad,
                    OcapPolicyConfig::default_calibrated(),
                    bad_group,
                    cust_pk,
                    tech_pk,
                    coll_pk,
                    token,
                ),
                Err(HostError::LeaseViolation(_))
            ));
        }

        // F3: Builder-time emptiness & custodian_pk rejection across community_issuers, issuers, watchdogs
        let l_b = CustodyLedger::open_with_key(dir.join("builder.redb"), [0x7E; 32])
            .expect("open builder");
        let base_builder = || {
            MembraneDaemonState::new(
                CustodyLedger::open_with_key(dir.join("builder.redb"), [0x7E; 32]).expect("re"),
                OcapPolicyConfig::default_calibrated(),
                group_vk,
                cust_pk,
                tech_pk,
                coll_pk,
                token,
            )
            .expect("init")
        };
        drop(l_b);
        assert!(matches!(
            base_builder().with_attested_community_issuers(BTreeSet::new()),
            Err(HostError::InvalidConfiguration(_))
        ));
        assert!(matches!(
            base_builder().with_attested_community_issuers([cust_pk].into_iter().collect()),
            Err(HostError::LeaseViolation(_))
        ));
        assert!(matches!(
            base_builder().with_attested_issuers([cust_pk].into_iter().collect()),
            Err(HostError::LeaseViolation(_))
        ));
        assert!(matches!(
            base_builder().with_attested_watchdogs([cust_pk].into_iter().collect()),
            Err(HostError::LeaseViolation(_))
        ));

        // F1 rotation guard + F2 PhysicalSentinel overflow digest checked BEFORE submit_authenticated_detailed:
        let mut d = MembraneDaemonState::new(
            ledger,
            OcapPolicyConfig::default_calibrated(),
            group_vk,
            cust_pk,
            tech_pk,
            coll_pk,
            token,
        )
        .expect("d")
        .with_attested_sovereigns([sov_pk].into_iter().collect())
        .expect("sov")
        .with_attested_community_issuers([comm_pk].into_iter().collect())
        .expect("comm")
        .with_attested_watchdogs([wd_pk].into_iter().collect())
        .expect("wd")
        .with_host_clock(100);

        // Rotating certifier onto group_vk MUST fail with -32003:
        let bad_rot_msg = d.halt_latch.rotation_message(&group_vk, &coll_pk, &[0xBB; 32], 100);
        let bad_rot_req = format!(
            "{{\"jsonrpc\":\"2.0\",\"id\":1,\"method\":\"membrane.halt_rotate_certifiers\",\"params\":{{\"auth_token\":\"{token_hex}\",\"next_technical_verifier_pk\":\"{}\",\"next_collegiate_certifier_pk\":\"{}\",\"next_fee_firewall_digest\":\"{}\",\"rotation_epoch\":\"100\",\"technical_sig\":\"{}\",\"collegiate_sig\":\"{}\"}}}}",
            encode_hex(&group_vk),
            encode_hex(&coll_pk),
            encode_hex(&[0xBB; 32]),
            encode_hex(&tech_sk.sign(&bad_rot_msg).to_bytes()),
            encode_hex(&coll_sk.sign(&bad_rot_msg).to_bytes()),
        );
        assert!(d.dispatch_json_rpc_line(&bad_rot_req).contains("-32003"));

        // Saturate per-watchdog PhysicalSentinel slots (default cap = sentinel_reserve = 8):
        for i in 0..8_u32 {
            let payload_str = format!("wd-fill-{i}");
            let m = AlgedonicDispatcher::<Vec<u8>>::submit_signing_payload(
                &cust_pk,
                &wd_pk,
                BundlePriority::PhysicalSentinel,
                2_500_000,
                500,
                100,
                payload_str.as_bytes(),
            );
            let req = format!(
                "{{\"jsonrpc\":\"2.0\",\"id\":{},\"method\":\"membrane.dtn_enqueue\",\"params\":{{\"auth_token\":\"{token_hex}\",\"issuer\":\"{}\",\"priority\":\"PhysicalSentinel\",\"e_t_millionths\":2500000,\"payload_utf8\":\"{payload_str}\",\"expiry_epoch\":\"500\",\"now_secs\":\"100\",\"issuer_sig\":\"{}\"}}}}",
                10 + i,
                encode_hex(&wd_pk),
                encode_hex(&wd_sk.sign(&m).to_bytes()),
            );
            assert!(d.dispatch_json_rpc_line(&req).contains("\"enqueued\":true"));
        }

        // 9th PhysicalSentinel overflows and records seen_sentinel_overflow_digests:
        let ovf_m = AlgedonicDispatcher::<Vec<u8>>::submit_signing_payload(
            &cust_pk,
            &wd_pk,
            BundlePriority::PhysicalSentinel,
            2_500_000,
            500,
            100,
            b"wd-ovf-replay",
        );
        let ovf_req = format!(
            "{{\"jsonrpc\":\"2.0\",\"id\":20,\"method\":\"membrane.dtn_enqueue\",\"params\":{{\"auth_token\":\"{token_hex}\",\"issuer\":\"{}\",\"priority\":\"PhysicalSentinel\",\"e_t_millionths\":2500000,\"payload_utf8\":\"wd-ovf-replay\",\"expiry_epoch\":\"500\",\"now_secs\":\"100\",\"issuer_sig\":\"{}\"}}}}",
            encode_hex(&wd_pk),
            encode_hex(&wd_sk.sign(&ovf_m).to_bytes()),
        );
        assert!(d.dispatch_json_rpc_line(&ovf_req).contains("\"overflow_quarantined\":true"));

        // Oversight drains one sentinel slot at the SAME now_secs=100:
        let pop_msg = MembraneDaemonState::dtn_pop_signing_payload(&cust_pk, &tech_pk, 1, 100);
        let pop_req = format!(
            "{{\"jsonrpc\":\"2.0\",\"id\":21,\"method\":\"membrane.dtn_pop\",\"params\":{{\"auth_token\":\"{token_hex}\",\"oversight_pk\":\"{}\",\"oversight_sig\":\"{}\",\"now_secs\":\"100\"}}}}",
            encode_hex(&tech_pk),
            encode_hex(&tech_sk.sign(&pop_msg).to_bytes()),
        );
        let pop_resp = d.dispatch_json_rpc_line(&pop_req);
        assert!(
            pop_resp.contains("\"priority\":\"PhysicalSentinel\""),
            "unexpected dtn_pop response: {pop_resp}"
        );

        // F2: Replaying the saturated ovf_req MUST fail -32012 even after queue drain at same host_now!
        assert!(d.dispatch_json_rpc_line(&ovf_req).contains("-32012"));
        drop(d);

        // And across restart, replaying ovf_req STILL fails -32012!
        let ledger_re = CustodyLedger::open_with_key(&db_path, [0x7C; 32]).expect("reopen");
        let mut d_re = MembraneDaemonState::new(
            ledger_re,
            OcapPolicyConfig::default_calibrated(),
            group_vk,
            cust_pk,
            tech_pk,
            coll_pk,
            token,
        )
        .expect("d_re")
        .with_attested_sovereigns([sov_pk].into_iter().collect())
        .expect("sov_re")
        .with_attested_community_issuers([comm_pk].into_iter().collect())
        .expect("comm_re")
        .with_attested_watchdogs([wd_pk].into_iter().collect())
        .expect("wd_re")
        .with_host_clock(100);
        assert!(d_re.dispatch_json_rpc_line(&ovf_req).contains("-32012"));

        let _ = fs::remove_dir_all(&dir);
    }

    #[test]
    fn uds_hardening_slowloris_empty_line_utf8_symlink_and_watermark() {
        struct DirGuard(PathBuf);
        impl Drop for DirGuard {
            fn drop(&mut self) {
                let _ = fs::remove_dir_all(&self.0);
            }
        }
        let (dir, db_path, sock_path) = temp_paths("uds_hardening");
        let _guard = DirGuard(dir.clone());
        let ledger = CustodyLedger::open_with_key(&db_path, [0x4B; 32]).expect("open");
        let group_vk = SigningKey::from_bytes(&[0x11; 32]).verifying_key().to_bytes();
        let cust_pk = SigningKey::from_bytes(&[0x22; 32]).verifying_key().to_bytes();
        let tech_pk = SigningKey::from_bytes(&[0x33; 32]).verifying_key().to_bytes();
        let coll_pk = SigningKey::from_bytes(&[0x44; 32]).verifying_key().to_bytes();
        let token = [0x55; 32];
        let mut state = MembraneDaemonState::new(
            ledger,
            OcapPolicyConfig::default_calibrated(),
            group_vk,
            cust_pk,
            tech_pk,
            coll_pk,
            token,
        )
        .expect("daemon");

        // 1. Incremental watermark advances on append and resets cleanly on lower total.
        let _ = state.ledger.append_contingency(10, 10, b"noop-1").expect("c1");
        state
            .verify_persisted_subsystems_configured_incremental()
            .expect("inc 1");
        assert_eq!(state.verified_contingency_seq, 1);
        let _ = state.ledger.append_contingency(11, 11, b"noop-2").expect("c2");
        state
            .verify_persisted_subsystems_configured_incremental()
            .expect("inc 2");
        assert_eq!(state.verified_contingency_seq, 2);

        // 2. read_line_bounded_with_deadline enforces wall-clock deadline and raw UTF-8 framing.
        let (mut a, mut b) = UnixStream::pair().expect("pair");
        let mut leftover = Vec::new();
        let mut buf = Vec::new();
        let writer_handle = std::thread::spawn(move || {
            for _ in 0..10 {
                if a.write_all(b"x").is_err() {
                    break;
                }
                std::thread::sleep(Duration::from_millis(30));
            }
        });
        let err = read_line_bounded_with_deadline(
            &mut b,
            &mut leftover,
            &mut buf,
            1024,
            Instant::now() + Duration::from_millis(80),
        )
        .expect_err("wall-clock deadline must expire");
        assert!(matches!(
            err.kind(),
            std::io::ErrorKind::TimedOut | std::io::ErrorKind::WouldBlock
        ));
        let _ = writer_handle.join();

        // 3. Unauthenticated empty line closes immediately; invalid UTF-8 emits -32700;
        //    oversized multi-byte UTF-8 emits -32600 instead of InvalidData.
        let (mut c_empty, s_empty) = UnixStream::pair().expect("pair empty");
        c_empty.write_all(b"\n").expect("write empty");
        handle_uds_stream(s_empty, &mut state).expect("empty closes cleanly");
        let mut drain = [0_u8; 16];
        assert_eq!(c_empty.read(&mut drain).expect("eof"), 0);

        let (mut c_utf8, s_utf8) = UnixStream::pair().expect("pair utf8");
        c_utf8.write_all(b"\xff\xfe\n").expect("write bad utf8");
        c_utf8.shutdown(std::net::Shutdown::Write).expect("shutdown");
        handle_uds_stream(s_utf8, &mut state).expect("bad utf8 returns -32700");
        let mut resp_utf8 = String::new();
        c_utf8.read_to_string(&mut resp_utf8).expect("read");
        assert!(resp_utf8.contains("-32700"), "resp_utf8: {resp_utf8}");

        let (mut c_big, s_big) = UnixStream::pair().expect("pair big");
        let mut big = vec![b'a'; usize::try_from(MAX_LINE_BYTES).unwrap_or(262_144) - 1];
        big.extend_from_slice("é\n".as_bytes());
        let big_writer = std::thread::spawn(move || {
            let _ = c_big.write_all(&big);
            let _ = c_big.shutdown(std::net::Shutdown::Write);
            let mut resp = String::new();
            let _ = c_big.read_to_string(&mut resp);
            resp
        });
        handle_uds_stream(s_big, &mut state).expect("oversized utf8 returns -32600");
        let resp_big = big_writer.join().expect("join big");
        assert!(resp_big.contains("-32600"), "resp_big: {resp_big}");

        // 4. Dangling symlink at socket_path is removed and rebound cleanly by serve_uds.
        fs::create_dir_all(sock_path.parent().expect("parent")).expect("mkdir run");
        std::os::unix::fs::symlink(dir.join("missing-target"), &sock_path).expect("symlink");
        let sock_clone = sock_path.clone();
        let srv = std::thread::spawn(move || serve_uds(&sock_clone, &mut state, Some(1)));
        let start = Instant::now();
        while !sock_path.exists() {
            assert!(start.elapsed() < Duration::from_secs(5), "bind timed out");
            std::thread::sleep(Duration::from_millis(5));
        }
        let client = UnixStream::connect(&sock_path).expect("connect rebound");
        drop(client);
        srv.join().expect("join").expect("serve_uds ok");
    }

    #[test]
    fn uds_safety_intent_and_atomic_accept_sentence() {
        struct DirGuard(PathBuf);
        impl Drop for DirGuard {
            fn drop(&mut self) {
                let _ = fs::remove_dir_all(&self.0);
            }
        }
        let (dir, db_path, _) = temp_paths("uds_safety_batch1b");
        let _guard = DirGuard(dir.clone());
        let ledger = CustodyLedger::open_with_key(&db_path, [0x6E; 32]).expect("open");
        let group_vk = SigningKey::from_bytes(&[0x11; 32]).verifying_key().to_bytes();
        let sov_sk = SigningKey::from_bytes(&[0x21; 32]);
        let sov_pk = sov_sk.verifying_key().to_bytes();
        let trn_sk = SigningKey::from_bytes(&[0x22; 32]);
        let cust_pk = SigningKey::from_bytes(&[0x23; 32]).verifying_key().to_bytes();
        let tech_pk = SigningKey::from_bytes(&[0x24; 32]).verifying_key().to_bytes();
        let coll_pk = SigningKey::from_bytes(&[0x25; 32]).verifying_key().to_bytes();
        let comm_sk = SigningKey::from_bytes(&[0x26; 32]);
        let comm_pk = comm_sk.verifying_key().to_bytes();
        let token = [0x55; 32];
        let token_hex = encode_hex(&token);

        let mut state = MembraneDaemonState::new(
            ledger,
            OcapPolicyConfig::default_calibrated(),
            group_vk,
            cust_pk,
            tech_pk,
            coll_pk,
            token,
        )
        .expect("daemon")
        .with_attested_sovereigns(std::iter::once(sov_pk).collect())
        .expect("sov")
        .with_attested_community_issuers(std::iter::once(comm_pk).collect())
        .expect("comm")
        .with_host_clock(102);

        // 1. Pre-existing 0o755 parent directory must NOT be chmodded to 0o700;
        //    existing regular file must NOT be unlinked; live listener must return AddrInUse;
        //    newly created parent directory MUST receive 0o700.
        let existing_parent = dir.join("shared_dir");
        fs::create_dir_all(&existing_parent).expect("mkdir shared");
        fs::set_permissions(&existing_parent, fs::Permissions::from_mode(0o755)).expect("chmod");
        let reg_file = existing_parent.join("keep.txt");
        fs::write(&reg_file, b"keep-me").expect("write");
        let err = serve_uds(&reg_file, &mut state, Some(1)).expect_err("must reject regular file");
        assert_eq!(err.kind(), std::io::ErrorKind::AlreadyExists);
        assert_eq!(fs::read(&reg_file).expect("read"), b"keep-me");
        assert_eq!(
            fs::metadata(&existing_parent).expect("meta").mode() & 0o777,
            0o755
        );

        let live_sock = existing_parent.join("live.sock");
        let _listener = UnixListener::bind(&live_sock).expect("bind live");
        let err_live = serve_uds(&live_sock, &mut state, Some(1)).expect_err("must reject live");
        assert_eq!(err_live.kind(), std::io::ErrorKind::AddrInUse);
        drop(_listener);

        let new_parent = dir.join("fresh_run");
        let fresh_sock = new_parent.join("m.sock");
        let fresh_clone = fresh_sock.clone();
        let srv = std::thread::spawn(move || {
            serve_uds(&fresh_clone, &mut state, Some(1)).map(|()| state)
        });
        let start = Instant::now();
        while !fresh_sock.exists() {
            assert!(start.elapsed() < Duration::from_secs(5), "bind timed out");
            std::thread::sleep(Duration::from_millis(5));
        }
        assert_eq!(
            fs::metadata(&new_parent).expect("meta").mode() & 0o777,
            0o700
        );
        let _ = UnixStream::connect(&fresh_sock).expect("connect");
        let mut state = srv.join().expect("join").expect("serve ok");

        // 2. Attenuated capability_mask enforces optional sandbox_intent and Witness/Vital gates.
        let mk_cert_json = |mask: u8, seq: u64| {
            let mut c = TransportDelegationCert {
                sovereign_pk: sov_pk,
                transport_pk: trn_sk.verifying_key().to_bytes(),
                custodian_pk: cust_pk,
                capability_mask: mask,
                delegation_seq: seq,
                issued_at: 95,
                ttl_secs: 600,
                sovereign_sig: [0; 64],
                transport_pop_sig: [0; 64],
            };
            c.sovereign_sig = sov_sk.sign(&c.canonical_payload()).to_bytes();
            c.transport_pop_sig = trn_sk.sign(&c.pop_message()).to_bytes();
            format!(
                "{{\"sovereign_pk\":\"{}\",\"transport_pk\":\"{}\",\"custodian_pk\":\"{}\",\"capability_mask\":{mask},\"delegation_seq\":\"{seq}\",\"issued_at\":\"95\",\"ttl_secs\":\"600\",\"sovereign_sig\":\"{}\",\"transport_pop_sig\":\"{}\"}}",
                encode_hex(&c.sovereign_pk),
                encode_hex(&c.transport_pk),
                encode_hex(&c.custodian_pk),
                encode_hex(&c.sovereign_sig),
                encode_hex(&c.transport_pop_sig),
            )
        };
        let state_bytes = b"{\"state\":{\"l\":300000,\"u\":700000,\"n_eff\":100000,\"defect\":0,\"c\":900000,\"b\":50000,\"r\":1000000,\"tts\":1000,\"ttr_eff\":100,\"accept_threshold\":500000,\"band_width\":50000,\"instrument_sealed\":true,\"missing_slot\":0,\"guards\":[900000,900000,900000,900000,900000,900000,900000],\"reversible\":true,\"vital_floor_breached\":false,\"gov_floor_breached\":false,\"gov_corrupt\":false,\"lethal_omission\":false,\"reopen_sealed\":false,\"clocks_missing\":false,\"basin_unverified\":false}}";
        let state_dig = stoch_custody::canonical_envelope_digest(state_bytes).expect("sdig");
        let sent_ok_bytes = b"{\"sentence\":{\"l\":300000,\"u\":700000,\"c\":900000,\"b\":50000,\"r\":1000000,\"n_eff\":100000,\"defect\":0,\"guards\":[900000,900000,900000,900000,900000,900000,900000],\"accept_threshold\":500000,\"band_width\":50000,\"budget\":1000,\"elapsed\":10,\"proposition\":0,\"site\":0,\"step_index\":0,\"reopen_sealed\":false}}";
        let sent_ok_dig = stoch_custody::canonical_envelope_digest(sent_ok_bytes).expect("dig");
        let sent_bad_prop_bytes = b"{\"sentence\":{\"l\":300000,\"u\":700000,\"c\":900000,\"b\":50000,\"r\":1000000,\"n_eff\":100000,\"defect\":0,\"guards\":[900000,900000,900000,900000,900000,900000,900000],\"accept_threshold\":500000,\"band_width\":50000,\"budget\":1000,\"elapsed\":10,\"proposition\":1,\"site\":4,\"step_index\":0,\"reopen_sealed\":false}}";
        let sent_bad_dig = stoch_custody::canonical_envelope_digest(sent_bad_prop_bytes).expect("bdig");

        let deny_edge = format!(
            "{{\"jsonrpc\":\"2.0\",\"id\":1,\"method\":\"membrane.seal_and_step\",\"params\":{{\"auth_token\":\"{token_hex}\",\"sandbox_intent\":\"Edge\",\"cert\":{},\"control_sig\":\"{}\",\"canonical_u_hex\":\"{}\",\"ucan_cid\":\"{}\",\"envelope_digest\":\"{}\",\"valid_ts\":\"100\",\"tx_ts\":\"100\",\"now_secs\":\"102\"}}}}",
            mk_cert_json(0x01, 1),
            encode_hex(&trn_sk.sign(&control_signing_payload(&cust_pk, &[0xE1; 32], 100, 100, state_bytes)).to_bytes()),
            encode_hex(state_bytes),
            encode_hex(&[0xE1; 32]),
            encode_hex(&state_dig),
        );
        assert!(state.dispatch_json_rpc_line(&deny_edge).contains("-32003"));
        assert_eq!(state.ledger.heads().expect("heads").control_total_sealed, 0);

        let deny_witness = format!(
            "{{\"jsonrpc\":\"2.0\",\"id\":2,\"method\":\"membrane.accept_sentence\",\"params\":{{\"auth_token\":\"{token_hex}\",\"steps\":[{{\"cert\":{},\"control_sig\":\"{}\",\"canonical_u_hex\":\"{}\",\"ucan_cid\":\"{}\",\"envelope_digest\":\"{}\",\"valid_ts\":\"100\",\"tx_ts\":\"100\",\"now_secs\":\"102\"}}]}}}}",
            mk_cert_json(0x01, 1),
            encode_hex(&trn_sk.sign(&control_signing_payload(&cust_pk, &[0xE2; 32], 100, 100, sent_ok_bytes)).to_bytes()),
            encode_hex(sent_ok_bytes),
            encode_hex(&[0xE2; 32]),
            encode_hex(&sent_ok_dig),
        );
        assert!(state.dispatch_json_rpc_line(&deny_witness).contains("-32003"));
        assert_eq!(state.ledger.heads().expect("heads").control_total_sealed, 0);

        // 3. 2-step accept_sentence where step 0 is valid and step 1 has SitePropositionMismatch
        //    leaves control_total_sealed == 0, delegation_seq == 0, and step 0 UCAN unspent.
        let step0_u = [0xE3; 32];
        let step1_u = [0xE4; 32];
        let bad_batch = format!(
            "{{\"jsonrpc\":\"2.0\",\"id\":3,\"method\":\"membrane.accept_sentence\",\"params\":{{\"auth_token\":\"{token_hex}\",\"steps\":[{{\"cert\":{},\"control_sig\":\"{}\",\"canonical_u_hex\":\"{}\",\"ucan_cid\":\"{}\",\"envelope_digest\":\"{}\",\"valid_ts\":\"100\",\"tx_ts\":\"100\",\"now_secs\":\"102\"}},{{\"cert\":{},\"control_sig\":\"{}\",\"canonical_u_hex\":\"{}\",\"ucan_cid\":\"{}\",\"envelope_digest\":\"{}\",\"valid_ts\":\"100\",\"tx_ts\":\"100\",\"now_secs\":\"102\"}}]}}}}",
            mk_cert_json(0x1F, 1),
            encode_hex(&trn_sk.sign(&control_signing_payload(&cust_pk, &step0_u, 100, 100, sent_ok_bytes)).to_bytes()),
            encode_hex(sent_ok_bytes),
            encode_hex(&step0_u),
            encode_hex(&sent_ok_dig),
            mk_cert_json(0x1F, 2),
            encode_hex(&trn_sk.sign(&control_signing_payload(&cust_pk, &step1_u, 100, 100, sent_bad_prop_bytes)).to_bytes()),
            encode_hex(sent_bad_prop_bytes),
            encode_hex(&step1_u),
            encode_hex(&sent_bad_dig),
        );
        let resp = state.dispatch_json_rpc_line(&bad_batch);
        assert!(resp.contains("-11"), "expected SitePropositionMismatch (-11): {resp}");
        assert_eq!(state.ledger.heads().expect("heads").control_total_sealed, 0);
        assert_eq!(state.ledger.delegation_seq(&sov_pk).expect("seq"), 0);
        assert!(!state.ledger.is_ucan_spent(&step0_u).expect("step0 unspent"));
        assert!(!state.spent_caps.is_spent(&step0_u));

        // 4. with_attested_dtn_and_novelty enforces custodian_pk disjointness even when
        //    s3_star_auditor_pk is None, resets verified_contingency_seq = 0, and fails closed
        //    over unattested persisted DTN history (and serve_uds runs a full scan).
        let overlap: BTreeSet<[u8; 32]> = std::iter::once(cust_pk).collect();
        let (dir_wm, db_wm, sock_wm) = temp_paths("dtn_wm_reset");
        let _guard_wm = DirGuard(dir_wm);
        let ledger_wm = CustodyLedger::open_with_key(&db_wm, [0x71; 32]).expect("open wm");
        let _ = ledger_wm.append_contingency(100, 100, b"noop-wm").expect("append noop");
        let mut wm_state = MembraneDaemonState::new(
            ledger_wm,
            OcapPolicyConfig::default_calibrated(),
            group_vk,
            cust_pk,
            tech_pk,
            coll_pk,
            token,
        )
        .expect("wm daemon");
        wm_state
            .verify_persisted_subsystems_configured_incremental()
            .expect("watermark advances");
        assert_eq!(wm_state.verified_contingency_seq, 1);
        let wm_reset = wm_state
            .with_attested_dtn_and_novelty(
                std::iter::once(comm_pk).collect(),
                BTreeSet::new(),
                None,
            )
            .expect("allowlisted dtn resets watermark");
        assert_eq!(wm_reset.verified_contingency_seq, 0);
        assert!(wm_reset
            .with_attested_dtn_and_novelty(overlap, BTreeSet::new(), None)
            .is_err());

        let ledger_wm2 = CustodyLedger::open_with_key(&db_wm, [0x71; 32]).expect("reopen wm");
        let mut dtn_rec = Vec::with_capacity(DOMAIN_DAEMON_DTN_ENQUEUE_V1.len() + 157);
        dtn_rec.extend_from_slice(DOMAIN_DAEMON_DTN_ENQUEUE_V1);
        dtn_rec.extend_from_slice(&cust_pk);
        dtn_rec.extend_from_slice(&[0_u8; 125]);
        let _ = ledger_wm2.append_contingency(101, 101, &dtn_rec).expect("append dtn");
        let mut wm_state2 = MembraneDaemonState::new(
            ledger_wm2,
            OcapPolicyConfig::default_calibrated(),
            group_vk,
            cust_pk,
            tech_pk,
            coll_pk,
            token,
        )
        .expect("wm daemon 2");
        assert!(wm_state2
            .verify_persisted_subsystems_configured()
            .is_err());
        assert_eq!(
            serve_uds(&sock_wm, &mut wm_state2, Some(1))
                .expect_err("serve_uds must run full scan and fail closed")
                .kind(),
            std::io::ErrorKind::PermissionDenied
        );
        assert!(wm_state2
            .with_attested_dtn_and_novelty(BTreeSet::new(), BTreeSet::new(), None)
            .is_err());

        // 5. with_attested_dtn_and_novelty rejects overlapping issuers/watchdogs and
        //    diverged None-auditor updates against an already-hydrated NoveltyIntakeGate.
        let (dir_dj, db_dj, _) = temp_paths("dtn_disjoint");
        let _guard_dj = DirGuard(dir_dj);
        let ledger_dj = CustodyLedger::open_with_key(&db_dj, [0x72; 32]).expect("open dj");
        let dj_state = MembraneDaemonState::new(
            ledger_dj,
            OcapPolicyConfig::default_calibrated(),
            group_vk,
            cust_pk,
            tech_pk,
            coll_pk,
            token,
        )
        .expect("dj daemon");
        let w1: BTreeSet<[u8; 32]> = std::iter::once(comm_pk).collect();
        let wd1: BTreeSet<[u8; 32]> =
            std::iter::once(SigningKey::from_bytes(&[0x27; 32]).verifying_key().to_bytes()).collect();
        let s3_pk = SigningKey::from_bytes(&[0x28; 32]).verifying_key().to_bytes();
        assert!(matches!(
            dj_state.with_attested_dtn_and_novelty(w1.clone(), w1.clone(), None),
            Err(HostError::LeaseViolation(_))
        ));
        let ledger_dj2 = CustodyLedger::open_with_key(&db_dj, [0x72; 32]).expect("reopen dj");
        let dj_gated = MembraneDaemonState::new(
            ledger_dj2,
            OcapPolicyConfig::default_calibrated(),
            group_vk,
            cust_pk,
            tech_pk,
            coll_pk,
            token,
        )
        .expect("dj daemon 2")
        .with_attested_dtn_and_novelty(w1, wd1.clone(), Some(s3_pk))
        .expect("hydrate novelty");
        let w2: BTreeSet<[u8; 32]> =
            std::iter::once(SigningKey::from_bytes(&[0x29; 32]).verifying_key().to_bytes()).collect();
        assert!(matches!(
            dj_gated.with_attested_dtn_and_novelty(w2, wd1, None),
            Err(HostError::LeaseViolation(_))
        ));
        let (dir_pw1, db_pw1, _) = temp_paths("pw_issuers_then_watchdogs");
        let _guard_pw1 = DirGuard(dir_pw1);
        let ledger_pw1 = CustodyLedger::open_with_key(&db_pw1, [0x73; 32]).expect("open pw1");
        let pw1 = MembraneDaemonState::new(
            ledger_pw1,
            OcapPolicyConfig::default_calibrated(),
            group_vk,
            cust_pk,
            tech_pk,
            coll_pk,
            token,
        )
        .expect("pw1 daemon")
        .with_attested_issuers(std::iter::once(comm_pk).collect())
        .expect("set issuers");
        assert!(matches!(
            pw1.with_attested_watchdogs(std::iter::once(comm_pk).collect()),
            Err(HostError::LeaseViolation(msg)) if msg.contains("pairwise disjoint")
        ));
        let (dir_pw2, db_pw2, _) = temp_paths("pw_watchdogs_then_issuers");
        let _guard_pw2 = DirGuard(dir_pw2);
        let ledger_pw2 = CustodyLedger::open_with_key(&db_pw2, [0x74; 32]).expect("open pw2");
        let pw2 = MembraneDaemonState::new(
            ledger_pw2,
            OcapPolicyConfig::default_calibrated(),
            group_vk,
            cust_pk,
            tech_pk,
            coll_pk,
            token,
        )
        .expect("pw2 daemon")
        .with_attested_watchdogs(std::iter::once(comm_pk).collect())
        .expect("set watchdogs");
        assert!(matches!(
            pw2.with_attested_issuers(std::iter::once(comm_pk).collect()),
            Err(HostError::LeaseViolation(msg)) if msg.contains("pairwise disjoint")
        ));
    }
}
