//! Local Unix Domain Socket (UDS) JSON-RPC 2.0 sidecar daemon (`membrane.*`)
//! bridging OpenClaw Gateway hooks with `stoch-host`, `stoch-custody`, `stoch-crdt`,
//! and `stoch-core` without adding external runtime or serialization dependencies.

#![deny(unsafe_code)]
#![deny(missing_docs)]
#![deny(clippy::float_arithmetic)]
#![forbid(clippy::cast_possible_truncation)]

use std::collections::{BTreeMap, BTreeSet};
use std::fs;
use std::io::{BufRead, BufReader, Read, Write};
use std::os::unix::fs::PermissionsExt;
use std::os::unix::net::{UnixListener, UnixStream};
use std::path::Path;
use std::sync::atomic::{AtomicUsize, Ordering};
use std::sync::Mutex;
use std::time::{Duration, SystemTime, UNIX_EPOCH};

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
use stoch_custody::{BasinAttestationInput, ContestationLogInput, CustodyLedger};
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
use stoch_host::ocap::TransportDelegationCert;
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

    /// Fail-closed startup/dispatch preflight verifying that every optional subsystem with persisted
    /// `CONTINGENCY_TAPE` records for `self.custodian_pk` is hydrated and configured (`F4`).
    pub fn verify_persisted_subsystems_configured(&self) -> Result<(), HostError> {
        let min_enq_len = DOMAIN_DAEMON_DTN_ENQUEUE_V1.len() + 157;
        let min_ovf_len = DOMAIN_DAEMON_DTN_SENTINEL_OVERFLOW_V1.len() + 157;
        let total = self.ledger.heads()?.contingency_total_sealed;
        for seq in 1..=total {
            let rec = self.ledger.read_contingency(seq)?;
            let p = &rec.payload;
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
        self.attested_issuers = issuers.clone();
        self.attested_watchdogs = watchdogs.clone();
        if let Some(s3_pk) = s3_star_auditor_pk {
            let cap = watchdogs.len().saturating_sub(1).max(1);
            let gate = NoveltyIntakeGate::from_ledger(
                32,
                16,
                1,
                self.custodian_pk,
                s3_pk,
                issuers,
                watchdogs,
                &self.ledger,
            )?
            .with_clock_alert_cap(cap)?;
            self.novelty_gate = Some(gate);
        }
        let _ = self.rehydrate_dispatcher_from_ledger()?;
        Ok(self)
    }

    /// Configures the attested issuer registry for [`AlgedonicDispatcher`] discretionary intake
    /// (defaults to an empty fail-closed registry in [`Self::new`]), rejects overlap with
    /// `custodian_pk`, and replays persisted DTN state.
    pub fn with_attested_issuers(
        mut self,
        issuers: BTreeSet<[u8; 32]>,
    ) -> Result<Self, HostError> {
        if issuers.contains(&self.custodian_pk) {
            return Err(HostError::LeaseViolation(
                "attested_issuers must be strictly disjoint from custodian_pk",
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
    /// rejecting overlap with `custodian_pk`, and replays persisted DTN state.
    pub fn with_attested_watchdogs(
        mut self,
        watchdogs: BTreeSet<[u8; 32]>,
    ) -> Result<Self, HostError> {
        if watchdogs.contains(&self.custodian_pk) {
            return Err(HostError::LeaseViolation(
                "attested_watchdogs must be strictly disjoint from custodian_pk",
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
        let Ok(root) = parse_json(line) else {
            return json_err("null", -32700, "Parse error");
        };
        let JsonVal::Object(ref obj) = root else {
            return json_err("null", -32600, "Invalid Request");
        };
        let id_raw = obj
            .get("id")
            .map_or_else(|| "null".to_string(), JsonVal::to_json_string);
        let Some(JsonVal::Str(method)) = obj.get("method") else {
            return json_err(&id_raw, -32600, "Missing method");
        };
        let Some(JsonVal::Object(params)) = obj.get("params") else {
            return json_err(&id_raw, -32602, "Params must be a JSON object");
        };
        let Some(JsonVal::Str(token_hex)) = params.get("auth_token") else {
            return json_err(&id_raw, -32001, "Missing auth_token");
        };
        if !self.verify_token(token_hex) {
            return json_err(&id_raw, -32001, "Unauthorized auth_token");
        }

        match self.dispatch_method(method, params) {
            Ok(result_json) => format!("{{\"jsonrpc\":\"2.0\",\"id\":{id_raw},\"result\":{result_json}}}"),
            Err((code, msg)) => json_err(&id_raw, code, &msg),
        }
    }

    fn dispatch_method(
        &mut self,
        method: &str,
        params: &BTreeMap<String, JsonVal>,
    ) -> Result<String, (i32, String)> {
        self.verify_persisted_subsystems_configured()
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
        let mut transcripts = Vec::with_capacity(steps_arr.len());
        let mut step_claims = Vec::with_capacity(steps_arr.len());
        let mut seal_hashes = Vec::with_capacity(steps_arr.len());
        let mut all_basin_attested = true;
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
            let (tx, seal_hash, step_basin_attested) = VerifiedStateBuilder::seal_verified_transcript(
                &self.ledger,
                &mut self.spent_caps,
                self.policy,
                &self.attested_sovereigns,
                &self.attested_community_issuers,
                &env,
                sentence,
                &self.metrics,
            )
            .map_err(|e| (-32003, e.to_string()))?;
            transcripts.push(tx);
            step_claims.push(step_claim);
            all_basin_attested &= step_basin_attested;
            seal_hashes.push(format!("\"{}\"", encode_hex(&seal_hash)));
        }

        let verdict = accept_sentence(&transcripts).map_err(|e| (e.code(), e.to_string()))?;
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

fn handle_uds_stream_locked(
    stream: UnixStream,
    state: &Mutex<&mut MembraneDaemonState>,
) -> std::io::Result<()> {
    verify_peer_same_uid(&stream)?;
    stream.set_read_timeout(Some(IO_TIMEOUT))?;
    stream.set_write_timeout(Some(IO_TIMEOUT))?;
    let reader_stream = stream.try_clone()?;
    let mut reader = BufReader::new(reader_stream);
    let mut writer = stream;
    let mut line = String::new();
    loop {
        line.clear();
        let n = (&mut reader).take(MAX_LINE_BYTES + 1).read_line(&mut line)?;
        if n == 0 {
            break;
        }
        if u64::try_from(line.len()).unwrap_or(u64::MAX) > MAX_LINE_BYTES {
            let err_resp =
                "{\"jsonrpc\":\"2.0\",\"id\":null,\"error\":{\"code\":-32600,\"message\":\"Request exceeds 256 KiB line limit\"}}";
            writer.write_all(err_resp.as_bytes())?;
            writer.write_all(b"\n")?;
            writer.flush()?;
            break;
        }
        let trimmed = line.trim();
        if trimmed.is_empty() {
            continue;
        }
        let resp = {
            let mut guard = state
                .lock()
                .map_err(|_| std::io::Error::other("membrane daemon state lock poisoned"))?;
            guard.dispatch_json_rpc_line(trimmed)
        };
        writer.write_all(resp.as_bytes())?;
        writer.write_all(b"\n")?;
        writer.flush()?;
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

/// Binds a `0o600` Unix Domain Socket inside a `0o700` directory and serves concurrent
/// same-UID clients with bounded timeouts and short-held dispatch locking.
pub fn serve_uds(
    socket_path: &Path,
    state: &mut MembraneDaemonState,
    max_connections: Option<usize>,
) -> std::io::Result<()> {
    state.verify_persisted_subsystems_configured().map_err(|e| {
        std::io::Error::new(std::io::ErrorKind::PermissionDenied, e.to_string())
    })?;
    if let Some(parent) = socket_path.parent() {
        fs::create_dir_all(parent)?;
        fs::set_permissions(parent, fs::Permissions::from_mode(0o700))?;
    }
    if socket_path.exists() {
        fs::remove_file(socket_path)?;
    }
    let listener = UnixListener::bind(socket_path)?;
    fs::set_permissions(socket_path, fs::Permissions::from_mode(0o600))?;

    let state_mutex = Mutex::new(state);
    let active = AtomicUsize::new(0);
    let state_ref = &state_mutex;
    let active_ref = &active;

    std::thread::scope(|scope| {
        for (count, conn) in listener.incoming().enumerate() {
            let stream = conn?;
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
                if count + 1 >= limit {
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

fn parse_cert(val: Option<&JsonVal>) -> Result<TransportDelegationCert, (i32, String)> {
    let Some(JsonVal::Object(o)) = val else {
        return Err((-32602, "missing cert object".to_string()));
    };
    Ok(TransportDelegationCert {
        sovereign_pk: req_hex::<32>(o, "sovereign_pk")?,
        transport_pk: req_hex::<32>(o, "transport_pk")?,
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

