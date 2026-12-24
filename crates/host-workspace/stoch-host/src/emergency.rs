//! Autonomous local survival halt evaluator (`Regime III-B`) and affirmative `T7` halt latch.
//!
//! Operates strictly outside multi-party consensus ceremonies and mutual locking so correlated
//! wide-area brownouts (>1/3 peers unavailable) can never freeze an urgent safety stop, while
//! locking any fired [`Regime::AlgedonicHalt`] until both an independent technical verifier and
//! a collegiate certifier co-sign release outside executive custodian control.

use core::sync::atomic::Ordering;

use ed25519_dalek::{Signature, VerifyingKey};
use stoch_core::{step_with_impasse, Error as CoreError, HaltCause, Regime, State};
use stoch_custody::CustodyLedger;

use crate::metrics::LockFreeMetrics;
use crate::HostError;

pub(crate) const DOMAIN_HALT_RELEASE: &[u8] = b"stoch-host/halt-release/v2";
pub(crate) const DOMAIN_HALT_RELEASE_REC: &[u8] = b"stoch-host/halt-release-record/v2";
const DOMAIN_HALT_RELEASE_REC_V1: &[u8] = b"stoch-host/halt-release-record/v1";
/// Canonical domain-separated prefix for attested external certifier rotation records on `CONTINGENCY_TAPE`.
pub const DOMAIN_HALT_CERTIFIER_ROTATE: &[u8] = b"stoch-host/halt-certifier-rotate/v1";
pub(crate) const DOMAIN_HALT_LATCH: &[u8] = b"stoch-host/halt-latch/v1";
pub(crate) const DOMAIN_LETHAL_IMPASSE: &[u8] = b"stoch-host/lethal-impasse/v1";
pub(crate) const DOMAIN_WAIVER_PERIMETER_TAG: &[u8] = b"stoch-host/waiver-perimeter/v3";

/// Per-step evaluation pairing the canonical [`Regime`] decision with explicit binary
/// lethal-omission impasse co-flagging across Step 1–3 stops (`Ch. 41 §5`).
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub struct LocalStepDecision {
    /// Canonical single-step regime from [`stoch_core::step`].
    pub regime: Regime,
    /// `true` when `State::lethal_omission()` signals a binary lethal-omission impasse alongside any stop.
    pub lethal_omission_flagged: bool,
}

/// Autonomous per-step survival halt evaluator decoupled from distributed agreement paths.
pub struct LocalEmergencyController;

impl LocalEmergencyController {
    /// Evaluates sealed online state locally through [`stoch_core::step_with_impasse`] regardless
    /// of brownouts (`fleet_brownout_ratio_millionths`), returning both [`Regime`] and concurrent
    /// binary `lethal_omission_flagged` impasse status (`Ch. 41 §5`).
    pub fn evaluate_local_survival_with_impasse(
        state: &State,
        fleet_brownout_ratio_millionths: u64,
        metrics: &LockFreeMetrics,
    ) -> Result<LocalStepDecision, CoreError> {
        metrics
            .fleet_brownout_ratio_millionths
            .store(fleet_brownout_ratio_millionths, Ordering::Relaxed);
        let (regime, lethal_omission_flagged) = step_with_impasse(state)?;
        if matches!(regime, Regime::AlgedonicHalt { .. }) {
            metrics
                .local_halt_triggers_total
                .fetch_add(1, Ordering::Relaxed);
        }
        Ok(LocalStepDecision {
            regime,
            lethal_omission_flagged,
        })
    }

    /// Evaluates sealed online state locally through [`stoch_core::step`] regardless of how many
    /// remote peers are disconnected in brownout (`fleet_brownout_ratio_millionths`).
    ///
    /// Updates lock-free observability counters immediately when [`Regime::AlgedonicHalt`] fires.
    pub fn evaluate_local_survival(
        state: &State,
        fleet_brownout_ratio_millionths: u64,
        metrics: &LockFreeMetrics,
    ) -> Result<Regime, CoreError> {
        metrics
            .fleet_brownout_ratio_millionths
            .store(fleet_brownout_ratio_millionths, Ordering::Relaxed);
        let regime = stoch_core::step(state)?;
        if matches!(regime, Regime::AlgedonicHalt { .. }) {
            metrics
                .local_halt_triggers_total
                .fetch_add(1, Ordering::Relaxed);
        }
        Ok(regime)
    }
}

/// Affirmative persistent `T7` halt latch that never expires on a timer and persists across host
/// restarts via `CustodyLedger` (`Ch. 40 §3`, `Ch. 90`).
///
/// Once [`Regime::AlgedonicHalt`] or governance halt triggers, subsequent evaluations stay latched
/// regardless of elapsed epochs, transient metric recovery, or host restarts until both
/// `technical_verifier_pk` and `collegiate_certifier_pk` (strictly distinct from `custodian_pk`)
/// sign [`AlgedonicHaltLatch::release_message`], with full Ed25519 signatures sealed into
/// `CONTINGENCY_TAPE` and re-verified on [`AlgedonicHaltLatch::hydrate_from_ledger`].
/// Certifier keys rotate outside active halts under signed dual attestation bound to an explicit
/// external fee-firewall provenance commitment (`fee_firewall_digest`).
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub struct AlgedonicHaltLatch {
    latched: bool,
    trigger_cause: Option<HaltCause>,
    lethal_omission_flagged: bool,
    latch_epoch: u64,
    release_seq: u64,
    verifier_epoch: u64,
    fee_firewall_digest: [u8; 32],
    hydrated: bool,
    custodian_pk: [u8; 32],
    genesis_technical_verifier_pk: [u8; 32],
    genesis_collegiate_certifier_pk: [u8; 32],
    technical_verifier_pk: [u8; 32],
    collegiate_certifier_pk: [u8; 32],
}

impl AlgedonicHaltLatch {
    fn decode_halt_cause(code: u8) -> Result<HaltCause, HostError> {
        match code {
            0 => Ok(HaltCause::SurvivalLatency),
            1 => Ok(HaltCause::GovernanceChannel),
            2 => Ok(HaltCause::IrreversibleProbeRefused),
            3 => Ok(HaltCause::SurvivalAndGovernance),
            4 => Ok(HaltCause::LethalOmissionImpasse),
            _ => Err(HostError::InvalidConfiguration(
                "corrupt HaltCause code in CONTINGENCY_TAPE",
            )),
        }
    }

    fn new(
        custodian_pk: [u8; 32],
        technical_verifier_pk: [u8; 32],
        collegiate_certifier_pk: [u8; 32],
    ) -> Result<Self, HostError> {
        if custodian_pk == technical_verifier_pk
            || custodian_pk == collegiate_certifier_pk
            || technical_verifier_pk == collegiate_certifier_pk
        {
            return Err(HostError::LeaseViolation(
                "algedonic halt latch requires distinct custodian, technical verifier, and collegiate certifier keys",
            ));
        }
        Ok(Self {
            latched: false,
            trigger_cause: None,
            lethal_omission_flagged: false,
            latch_epoch: 0,
            release_seq: 0,
            verifier_epoch: 0,
            fee_firewall_digest: [0_u8; 32],
            hydrated: false,
            custodian_pk,
            genesis_technical_verifier_pk: technical_verifier_pk,
            genesis_collegiate_certifier_pk: collegiate_certifier_pk,
            technical_verifier_pk,
            collegiate_certifier_pk,
        })
    }

    /// Reconstructs and hydrates a persistent `T7` halt latch from `CustodyLedger`, restoring
    /// unreleased `AlgedonicHaltLatch`, waiver-perimeter breach, certifier rotations, and
    /// Ed25519-verified release state across restarts.
    pub fn from_ledger(
        custodian_pk: [u8; 32],
        technical_verifier_pk: [u8; 32],
        collegiate_certifier_pk: [u8; 32],
        ledger: &CustodyLedger,
    ) -> Result<Self, HostError> {
        let mut instance = Self::new(custodian_pk, technical_verifier_pk, collegiate_certifier_pk)?;
        let _ = instance.hydrate_from_ledger(ledger)?;
        Ok(instance)
    }

    /// Replays all matching halt-latch, certifier-rotation, waiver-breach, and dual-certified
    /// Ed25519 halt-release records for `self.custodian_pk` from `CONTINGENCY_TAPE`, restoring
    /// latch state idempotently across restarts while rejecting forged or unsigned releases.
    pub fn hydrate_from_ledger(&mut self, ledger: &CustodyLedger) -> Result<usize, HostError> {
        self.hydrated = false;
        self.latched = false;
        self.trigger_cause = None;
        self.lethal_omission_flagged = false;
        self.latch_epoch = 0;
        self.release_seq = 0;
        self.verifier_epoch = 0;
        self.fee_firewall_digest = [0_u8; 32];
        self.technical_verifier_pk = self.genesis_technical_verifier_pk;
        self.collegiate_certifier_pk = self.genesis_collegiate_certifier_pk;

        let latch_len = DOMAIN_HALT_LATCH.len() + 32 + 1 + 1 + 8 + 8;
        let impasse_len = DOMAIN_LETHAL_IMPASSE.len() + 32 + 8 + 8;
        let rotate_msg_len = DOMAIN_HALT_CERTIFIER_ROTATE.len() + 32 + 32 + 32 + 8 + 32 + 32 + 32 + 8;
        let rotate_len = rotate_msg_len + 128;
        let release_v1_len = DOMAIN_HALT_RELEASE_REC_V1.len() + 32 + 8 + 8 + 32;
        let release_v2_len = DOMAIN_HALT_RELEASE_REC.len() + 192 + 128;
        let waiver_len =
            DOMAIN_WAIVER_PERIMETER_TAG.len() + 32 + 32 + 32 + 32 + 8 + 8 + 8 + 1 + 1 + 1 + 1;
        let total = ledger.heads()?.contingency_total_sealed;
        let mut replayed = 0_usize;
        for seq in 1..=total {
            let rec = ledger.read_contingency(seq)?;
            if rec.payload.len() == latch_len && rec.payload.starts_with(DOMAIN_HALT_LATCH) {
                let off = DOMAIN_HALT_LATCH.len();
                let rec_custodian: [u8; 32] = rec.payload[off..off + 32]
                    .try_into()
                    .map_err(|_| HostError::InvalidConfiguration("corrupt latch custodian"))?;
                if rec_custodian != self.custodian_pk {
                    continue;
                }
                let cause = Self::decode_halt_cause(rec.payload[off + 32])?;
                let lethal_flag = rec.payload[off + 33] != 0;
                let latch_epoch = u64::from_le_bytes(
                    rec.payload[off + 34..off + 42]
                        .try_into()
                        .map_err(|_| HostError::InvalidConfiguration("corrupt latch epoch"))?,
                );
                let rec_release_seq = u64::from_le_bytes(
                    rec.payload[off + 42..off + 50]
                        .try_into()
                        .map_err(|_| HostError::InvalidConfiguration("corrupt latch release_seq"))?,
                );
                if !self.latched {
                    self.latched = true;
                    self.latch_epoch = latch_epoch;
                    self.trigger_cause = Some(cause);
                }
                self.lethal_omission_flagged |= lethal_flag;
                self.release_seq = self.release_seq.max(rec_release_seq);
                replayed = replayed.saturating_add(1);
            } else if rec.payload.len() == impasse_len
                && rec.payload.starts_with(DOMAIN_LETHAL_IMPASSE)
            {
                let off = DOMAIN_LETHAL_IMPASSE.len();
                let rec_custodian: [u8; 32] = rec.payload[off..off + 32]
                    .try_into()
                    .map_err(|_| HostError::InvalidConfiguration("corrupt impasse custodian"))?;
                if rec_custodian != self.custodian_pk {
                    continue;
                }
                let _impasse_epoch = u64::from_le_bytes(
                    rec.payload[off + 32..off + 40]
                        .try_into()
                        .map_err(|_| HostError::InvalidConfiguration("corrupt impasse epoch"))?,
                );
                let rec_release_seq =
                    u64::from_le_bytes(rec.payload[off + 40..off + 48].try_into().map_err(
                        |_| HostError::InvalidConfiguration("corrupt impasse release_seq"),
                    )?);
                self.lethal_omission_flagged = true;
                self.release_seq = self.release_seq.max(rec_release_seq);
                replayed = replayed.saturating_add(1);
            } else if rec.payload.len() == waiver_len
                && rec.payload.starts_with(DOMAIN_WAIVER_PERIMETER_TAG)
            {
                let off = DOMAIN_WAIVER_PERIMETER_TAG.len();
                let rec_custodian: [u8; 32] = rec.payload[off..off + 32]
                    .try_into()
                    .map_err(|_| HostError::InvalidConfiguration("corrupt waiver custodian"))?;
                if rec_custodian != self.custodian_pk {
                    continue;
                }
                let now_epoch = u64::from_le_bytes(
                    rec.payload[off + 144..off + 152]
                        .try_into()
                        .map_err(|_| HostError::InvalidConfiguration("corrupt waiver now_epoch"))?,
                );
                let breached = rec.payload[off + 155] != 0;
                if breached {
                    if !self.latched {
                        self.latched = true;
                        self.latch_epoch = now_epoch;
                        self.trigger_cause = Some(HaltCause::GovernanceChannel);
                    }
                    replayed = replayed.saturating_add(1);
                }
            } else if rec.payload.len() == rotate_len
                && rec.payload.starts_with(DOMAIN_HALT_CERTIFIER_ROTATE)
            {
                let off = DOMAIN_HALT_CERTIFIER_ROTATE.len();
                let rec_custodian: [u8; 32] = rec.payload[off..off + 32]
                    .try_into()
                    .map_err(|_| HostError::InvalidConfiguration("corrupt rotate custodian"))?;
                if rec_custodian != self.custodian_pk {
                    continue;
                }
                if self.latched {
                    return Err(HostError::LeaseViolation(
                        "certifier rotation sealed during active T7 halt rejected",
                    ));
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
                let _rot_epoch = u64::from_le_bytes(
                    rec.payload[off + 200..off + 208]
                        .try_into()
                        .map_err(|_| HostError::InvalidConfiguration("corrupt rotate ts"))?,
                );
                let tech_sig: [u8; 64] = rec.payload[rotate_msg_len..rotate_msg_len + 64]
                    .try_into()
                    .map_err(|_| HostError::InvalidConfiguration("corrupt rotate tech sig"))?;
                let coll_sig: [u8; 64] = rec.payload[rotate_msg_len + 64..rotate_msg_len + 128]
                    .try_into()
                    .map_err(|_| HostError::InvalidConfiguration("corrupt rotate coll sig"))?;
                if prev_tech != self.technical_verifier_pk
                    || prev_coll != self.collegiate_certifier_pk
                    || rec_epoch != self.verifier_epoch
                    || next_firewall == [0_u8; 32]
                    || self.custodian_pk == next_tech
                    || self.custodian_pk == next_coll
                    || next_tech == next_coll
                    || (next_tech == self.technical_verifier_pk
                        && next_coll == self.collegiate_certifier_pk)
                {
                    return Err(HostError::LeaseViolation(
                        "invalid or non-monotonic certifier rotation record",
                    ));
                }
                let prev_tech_vk = VerifyingKey::from_bytes(&self.technical_verifier_pk)
                    .map_err(|_| HostError::MalformedSignature)?;
                let prev_coll_vk = VerifyingKey::from_bytes(&self.collegiate_certifier_pk)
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
                let _ = VerifyingKey::from_bytes(&next_tech)
                    .map_err(|_| HostError::MalformedSignature)?;
                let _ = VerifyingKey::from_bytes(&next_coll)
                    .map_err(|_| HostError::MalformedSignature)?;
                self.technical_verifier_pk = next_tech;
                self.collegiate_certifier_pk = next_coll;
                self.verifier_epoch = self.verifier_epoch.saturating_add(1);
                self.fee_firewall_digest = next_firewall;
                replayed = replayed.saturating_add(1);
            } else if rec.payload.len() == release_v1_len
                && rec.payload.starts_with(DOMAIN_HALT_RELEASE_REC_V1)
            {
                let off = DOMAIN_HALT_RELEASE_REC_V1.len();
                let rec_custodian: [u8; 32] = rec.payload[off..off + 32]
                    .try_into()
                    .map_err(|_| HostError::InvalidConfiguration("corrupt v1 release custodian"))?;
                if rec_custodian == self.custodian_pk {
                    return Err(HostError::MalformedSignature);
                }
            } else if rec.payload.len() == release_v2_len
                && rec.payload.starts_with(DOMAIN_HALT_RELEASE_REC)
            {
                let off = DOMAIN_HALT_RELEASE_REC.len();
                let rec_custodian: [u8; 32] = rec.payload[off..off + 32]
                    .try_into()
                    .map_err(|_| HostError::InvalidConfiguration("corrupt release custodian"))?;
                if rec_custodian != self.custodian_pk {
                    continue;
                }
                let rec_tech_pk: [u8; 32] = rec.payload[off + 32..off + 64]
                    .try_into()
                    .map_err(|_| HostError::InvalidConfiguration("corrupt release tech pk"))?;
                let rec_coll_pk: [u8; 32] = rec.payload[off + 64..off + 96]
                    .try_into()
                    .map_err(|_| HostError::InvalidConfiguration("corrupt release coll pk"))?;
                let rec_cert_epoch = u64::from_le_bytes(
                    rec.payload[off + 96..off + 104]
                        .try_into()
                        .map_err(|_| HostError::InvalidConfiguration("corrupt release cert epoch"))?,
                );
                let rec_firewall: [u8; 32] = rec.payload[off + 104..off + 136]
                    .try_into()
                    .map_err(|_| HostError::InvalidConfiguration("corrupt release firewall"))?;
                let rec_release_seq = u64::from_le_bytes(
                    rec.payload[off + 136..off + 144]
                        .try_into()
                        .map_err(|_| HostError::InvalidConfiguration("corrupt release seq"))?,
                );
                let rec_latch_epoch = u64::from_le_bytes(
                    rec.payload[off + 144..off + 152]
                        .try_into()
                        .map_err(|_| HostError::InvalidConfiguration("corrupt release latch epoch"))?,
                );
                let rec_release_epoch = u64::from_le_bytes(
                    rec.payload[off + 152..off + 160]
                        .try_into()
                        .map_err(|_| HostError::InvalidConfiguration("corrupt release epoch"))?,
                );
                let rec_ver_digest: [u8; 32] = rec.payload[off + 160..off + 192]
                    .try_into()
                    .map_err(|_| HostError::InvalidConfiguration("corrupt release digest"))?;
                let tech_sig: [u8; 64] = rec.payload[off + 192..off + 256]
                    .try_into()
                    .map_err(|_| HostError::InvalidConfiguration("corrupt release tech sig"))?;
                let coll_sig: [u8; 64] = rec.payload[off + 256..off + 320]
                    .try_into()
                    .map_err(|_| HostError::InvalidConfiguration("corrupt release coll sig"))?;
                if !self.latched
                    || rec_tech_pk != self.technical_verifier_pk
                    || rec_coll_pk != self.collegiate_certifier_pk
                    || rec_cert_epoch != self.verifier_epoch
                    || rec_firewall != self.fee_firewall_digest
                    || rec_release_seq != self.release_seq.saturating_add(1)
                    || rec_latch_epoch != self.latch_epoch
                    || rec_release_epoch < self.latch_epoch
                {
                    return Err(HostError::LeaseViolation(
                        "forged or mismatched CONTINGENCY_TAPE halt release state",
                    ));
                }
                let expected_msg = self.release_message(rec_release_epoch, &rec_ver_digest);
                let tech_vk = VerifyingKey::from_bytes(&self.technical_verifier_pk)
                    .map_err(|_| HostError::MalformedSignature)?;
                let coll_vk = VerifyingKey::from_bytes(&self.collegiate_certifier_pk)
                    .map_err(|_| HostError::MalformedSignature)?;
                tech_vk
                    .verify_strict(&expected_msg, &Signature::from_bytes(&tech_sig))
                    .map_err(|_| HostError::MalformedSignature)?;
                coll_vk
                    .verify_strict(&expected_msg, &Signature::from_bytes(&coll_sig))
                    .map_err(|_| HostError::MalformedSignature)?;
                self.release_seq = rec_release_seq;
                self.latched = false;
                self.trigger_cause = None;
                self.lethal_omission_flagged = false;
                replayed = replayed.saturating_add(1);
            }
        }
        self.hydrated = true;
        Ok(replayed)
    }

    /// Returns `true` while an affirmative `T7` halt remains locked.
    #[must_use]
    pub const fn is_latched(&self) -> bool {
        self.latched
    }

    /// Returns `true` if a concurrent binary lethal-omission impasse was co-flagged with the step or latch.
    #[must_use]
    pub const fn lethal_omission_flagged(&self) -> bool {
        self.lethal_omission_flagged
    }

    /// Original [`HaltCause`] recorded when the latch engaged, if latched.
    #[must_use]
    pub const fn trigger_cause(&self) -> Option<HaltCause> {
        self.trigger_cause
    }

    /// Epoch at which the active latch originally engaged (`0` if never latched).
    #[must_use]
    pub const fn latch_epoch(&self) -> u64 {
        self.latch_epoch
    }

    /// Monotonic count of completed dual-certified latch releases.
    #[must_use]
    pub const fn release_seq(&self) -> u64 {
        self.release_seq
    }

    /// Executive custodian public key excluded from unilateral latch release.
    #[must_use]
    pub const fn custodian_pk(&self) -> [u8; 32] {
        self.custodian_pk
    }

    /// Monotonic count of attested external certifier rotations committed to `CONTINGENCY_TAPE`.
    #[must_use]
    pub const fn certifier_epoch(&self) -> u64 {
        self.verifier_epoch
    }

    /// Monotonic count of attested external verifier rotations committed to `CONTINGENCY_TAPE`.
    #[must_use]
    pub const fn verifier_epoch(&self) -> u64 {
        self.verifier_epoch
    }

    /// Active independent technical verifier public key authorized for dual release signing.
    #[must_use]
    pub const fn technical_verifier_pk(&self) -> [u8; 32] {
        self.technical_verifier_pk
    }

    /// Active independent collegiate certifier public key authorized for dual release signing.
    #[must_use]
    pub const fn collegiate_certifier_pk(&self) -> [u8; 32] {
        self.collegiate_certifier_pk
    }

    /// Initial genesis technical verifier public key anchored before any key rotations.
    #[must_use]
    pub const fn genesis_technical_verifier_pk(&self) -> [u8; 32] {
        self.genesis_technical_verifier_pk
    }

    /// Initial genesis collegiate certifier public key anchored before any key rotations.
    #[must_use]
    pub const fn genesis_collegiate_certifier_pk(&self) -> [u8; 32] {
        self.genesis_collegiate_certifier_pk
    }

    /// Active external fee-firewall provenance commitment bound to certifier rotations and releases.
    #[must_use]
    pub const fn fee_firewall_digest(&self) -> [u8; 32] {
        self.fee_firewall_digest
    }

    /// Returns `true` once [`Self::hydrate_from_ledger`] or [`Self::from_ledger`] succeeded.
    #[must_use]
    pub const fn is_hydrated(&self) -> bool {
        self.hydrated
    }

    fn require_hydrated(&self) -> Result<(), HostError> {
        if !self.hydrated {
            return Err(HostError::LeaseViolation(
                "AlgedonicHaltLatch must be hydrated from CustodyLedger",
            ));
        }
        Ok(())
    }

    fn append_latch_record(
        &self,
        now_epoch: u64,
        cause: HaltCause,
        ledger: &CustodyLedger,
    ) -> Result<(), HostError> {
        let mut payload = Vec::with_capacity(DOMAIN_HALT_LATCH.len() + 50);
        payload.extend_from_slice(DOMAIN_HALT_LATCH);
        payload.extend_from_slice(&self.custodian_pk);
        payload.push(cause.code());
        payload.push(u8::from(self.lethal_omission_flagged));
        payload.extend_from_slice(&self.latch_epoch.to_le_bytes());
        payload.extend_from_slice(&self.release_seq.to_le_bytes());
        ledger.append_contingency(now_epoch, now_epoch, &payload)?;
        Ok(())
    }

    fn append_impasse_record(
        &self,
        now_epoch: u64,
        ledger: &CustodyLedger,
    ) -> Result<(), HostError> {
        let mut payload = Vec::with_capacity(DOMAIN_LETHAL_IMPASSE.len() + 48);
        payload.extend_from_slice(DOMAIN_LETHAL_IMPASSE);
        payload.extend_from_slice(&self.custodian_pk);
        payload.extend_from_slice(&now_epoch.to_le_bytes());
        payload.extend_from_slice(&self.release_seq.to_le_bytes());
        ledger.append_contingency(now_epoch, now_epoch, &payload)?;
        Ok(())
    }

    fn latch_governance_halt_in_memory(&mut self, now_epoch: u64, metrics: &LockFreeMetrics) {
        if !self.latched {
            self.latched = true;
            self.latch_epoch = now_epoch;
            self.trigger_cause = Some(HaltCause::GovernanceChannel);
        }
        metrics
            .local_halt_triggers_total
            .fetch_add(1, Ordering::Relaxed);
    }

    /// Engages an affirmative `T7` governance halt latch AND appends a durable seal onto
    /// `CONTINGENCY_TAPE` so restarts cannot clear the halt without dual-signature release.
    pub fn latch_governance_halt_persisted(
        &mut self,
        now_epoch: u64,
        ledger: &CustodyLedger,
        metrics: &LockFreeMetrics,
    ) -> Result<(), HostError> {
        self.require_hydrated()?;
        let prev = *self;
        self.latch_governance_halt_in_memory(now_epoch, metrics);
        if let Err(err) = self.append_latch_record(now_epoch, HaltCause::GovernanceChannel, ledger) {
            *self = prev;
            return Err(err);
        }
        Ok(())
    }

    /// Evaluates `state` via [`LocalEmergencyController::evaluate_local_survival_with_impasse`],
    /// engages/persists `AlgedonicHaltLatch` into `CustodyLedger` when [`Regime::AlgedonicHalt`]
    /// fires, and co-reports any concurrent `lethal_omission_flagged` impasse across Step 1–3 stops.
    pub fn evaluate_and_latch_with_impasse(
        &mut self,
        state: &State,
        fleet_brownout_ratio_millionths: u64,
        now_epoch: u64,
        ledger: &CustodyLedger,
        metrics: &LockFreeMetrics,
    ) -> Result<LocalStepDecision, HostError> {
        self.require_hydrated()?;
        let decision = LocalEmergencyController::evaluate_local_survival_with_impasse(
            state,
            fleet_brownout_ratio_millionths,
            metrics,
        )?;
        let prev = *self;
        let combined_impasse = self.lethal_omission_flagged || decision.lethal_omission_flagged;
        if let Regime::AlgedonicHalt { cause } = decision.regime {
            if cause == HaltCause::IrreversibleProbeRefused {
                if !self.lethal_omission_flagged && decision.lethal_omission_flagged {
                    if let Err(err) = self.append_impasse_record(now_epoch, ledger) {
                        *self = prev;
                        return Err(err);
                    }
                }
                self.lethal_omission_flagged = combined_impasse;
                let regime = if self.latched {
                    Regime::AlgedonicHalt {
                        cause: self.trigger_cause.unwrap_or(HaltCause::GovernanceChannel),
                    }
                } else {
                    Regime::AlgedonicHalt { cause }
                };
                return Ok(LocalStepDecision {
                    regime,
                    lethal_omission_flagged: combined_impasse,
                });
            }
            let need_record = !self.latched
                || (!self.lethal_omission_flagged && decision.lethal_omission_flagged);
            if !self.latched {
                self.latched = true;
                self.latch_epoch = now_epoch;
                self.trigger_cause = Some(cause);
            }
            self.lethal_omission_flagged = combined_impasse;
            if need_record {
                if let Err(err) = self.append_latch_record(now_epoch, cause, ledger) {
                    *self = prev;
                    return Err(err);
                }
            }
            return Ok(LocalStepDecision {
                regime: Regime::AlgedonicHalt { cause },
                lethal_omission_flagged: combined_impasse,
            });
        }
        if !self.lethal_omission_flagged && decision.lethal_omission_flagged {
            if let Err(err) = self.append_impasse_record(now_epoch, ledger) {
                *self = prev;
                return Err(err);
            }
        }
        self.lethal_omission_flagged = combined_impasse;
        if self.latched {
            return Ok(LocalStepDecision {
                regime: Regime::AlgedonicHalt {
                    cause: self.trigger_cause.unwrap_or(HaltCause::GovernanceChannel),
                },
                lethal_omission_flagged: combined_impasse,
            });
        }
        Ok(LocalStepDecision {
            regime: decision.regime,
            lethal_omission_flagged: combined_impasse,
        })
    }

    /// Evaluates `state` via [`LocalEmergencyController::evaluate_local_survival_with_impasse`],
    /// engages/persists `AlgedonicHaltLatch` into `CustodyLedger` when [`Regime::AlgedonicHalt`]
    /// fires, and returns only the resolved [`Regime`].
    pub fn evaluate_and_latch(
        &mut self,
        state: &State,
        fleet_brownout_ratio_millionths: u64,
        now_epoch: u64,
        ledger: &CustodyLedger,
        metrics: &LockFreeMetrics,
    ) -> Result<Regime, HostError> {
        self.evaluate_and_latch_with_impasse(
            state,
            fleet_brownout_ratio_millionths,
            now_epoch,
            ledger,
            metrics,
        )
        .map(|d| d.regime)
    }

    /// Canonical domain-separated payload required from both independent current certifiers to
    /// rotate external certifier keys outside an active halt, bound to `fee_firewall_digest`.
    #[must_use]
    pub fn rotation_message(
        &self,
        next_technical_verifier_pk: &[u8; 32],
        next_collegiate_certifier_pk: &[u8; 32],
        next_fee_firewall_digest: &[u8; 32],
        rotation_epoch: u64,
    ) -> Vec<u8> {
        let mut msg = Vec::with_capacity(DOMAIN_HALT_CERTIFIER_ROTATE.len() + 208);
        msg.extend_from_slice(DOMAIN_HALT_CERTIFIER_ROTATE);
        msg.extend_from_slice(&self.custodian_pk);
        msg.extend_from_slice(&self.technical_verifier_pk);
        msg.extend_from_slice(&self.collegiate_certifier_pk);
        msg.extend_from_slice(&self.verifier_epoch.to_le_bytes());
        msg.extend_from_slice(next_technical_verifier_pk);
        msg.extend_from_slice(next_collegiate_certifier_pk);
        msg.extend_from_slice(next_fee_firewall_digest);
        msg.extend_from_slice(&rotation_epoch.to_le_bytes());
        msg
    }

    /// Rotates active certifier keys outside an active `T7` halt, verifying dual Ed25519 approval
    /// from BOTH outgoing certifiers plus a non-zero `next_fee_firewall_digest` and sealing the
    /// full signed record onto `CONTINGENCY_TAPE` prior to updating RAM.
    #[allow(clippy::too_many_arguments)]
    pub fn rotate_certifiers_persisted(
        &mut self,
        next_technical_verifier_pk: [u8; 32],
        next_collegiate_certifier_pk: [u8; 32],
        next_fee_firewall_digest: [u8; 32],
        rotation_epoch: u64,
        current_tech_sig: &[u8; 64],
        current_coll_sig: &[u8; 64],
        ledger: &CustodyLedger,
    ) -> Result<(), HostError> {
        self.require_hydrated()?;
        if self.latched {
            return Err(HostError::LeaseViolation(
                "cannot rotate certifiers while AlgedonicHaltLatch is latched",
            ));
        }
        if next_fee_firewall_digest == [0_u8; 32] {
            return Err(HostError::InvalidConfiguration(
                "certifier rotation requires non-zero fee_firewall_digest commitment",
            ));
        }
        if self.custodian_pk == next_technical_verifier_pk
            || self.custodian_pk == next_collegiate_certifier_pk
            || next_technical_verifier_pk == next_collegiate_certifier_pk
        {
            return Err(HostError::LeaseViolation(
                "rotated certifier keys must stay pairwise distinct from custodian_pk",
            ));
        }
        if next_technical_verifier_pk == self.technical_verifier_pk
            && next_collegiate_certifier_pk == self.collegiate_certifier_pk
        {
            return Err(HostError::InvalidConfiguration(
                "certifier rotation must advance at least one verifier or certifier key",
            ));
        }
        let _ = VerifyingKey::from_bytes(&next_technical_verifier_pk)
            .map_err(|_| HostError::MalformedSignature)?;
        let _ = VerifyingKey::from_bytes(&next_collegiate_certifier_pk)
            .map_err(|_| HostError::MalformedSignature)?;
        let curr_tech_vk = VerifyingKey::from_bytes(&self.technical_verifier_pk)
            .map_err(|_| HostError::MalformedSignature)?;
        let curr_coll_vk = VerifyingKey::from_bytes(&self.collegiate_certifier_pk)
            .map_err(|_| HostError::MalformedSignature)?;
        let msg = self.rotation_message(
            &next_technical_verifier_pk,
            &next_collegiate_certifier_pk,
            &next_fee_firewall_digest,
            rotation_epoch,
        );
        curr_tech_vk
            .verify_strict(&msg, &Signature::from_bytes(current_tech_sig))
            .map_err(|_| HostError::MalformedSignature)?;
        curr_coll_vk
            .verify_strict(&msg, &Signature::from_bytes(current_coll_sig))
            .map_err(|_| HostError::MalformedSignature)?;

        let mut payload = Vec::with_capacity(msg.len() + 128);
        payload.extend_from_slice(&msg);
        payload.extend_from_slice(current_tech_sig);
        payload.extend_from_slice(current_coll_sig);
        ledger.append_contingency(rotation_epoch, rotation_epoch, &payload)?;

        self.technical_verifier_pk = next_technical_verifier_pk;
        self.collegiate_certifier_pk = next_collegiate_certifier_pk;
        self.verifier_epoch = self.verifier_epoch.saturating_add(1);
        self.fee_firewall_digest = next_fee_firewall_digest;
        Ok(())
    }

    /// Canonical domain-separated payload required from both independent release signers,
    /// cryptographically bound to `custodian_pk`, active verifier/certifier keys,
    /// `certifier_epoch`, `fee_firewall_digest`, monotonic `release_seq`, `latch_epoch`,
    /// `release_epoch`, and `verification_digest`.
    #[must_use]
    pub fn release_message(&self, release_epoch: u64, verification_digest: &[u8; 32]) -> Vec<u8> {
        let next_seq = self.release_seq.saturating_add(1);
        let mut msg = Vec::with_capacity(DOMAIN_HALT_RELEASE.len() + 192);
        msg.extend_from_slice(DOMAIN_HALT_RELEASE);
        msg.extend_from_slice(&self.custodian_pk);
        msg.extend_from_slice(&self.technical_verifier_pk);
        msg.extend_from_slice(&self.collegiate_certifier_pk);
        msg.extend_from_slice(&self.verifier_epoch.to_le_bytes());
        msg.extend_from_slice(&self.fee_firewall_digest);
        msg.extend_from_slice(&next_seq.to_le_bytes());
        msg.extend_from_slice(&self.latch_epoch.to_le_bytes());
        msg.extend_from_slice(&release_epoch.to_le_bytes());
        msg.extend_from_slice(verification_digest);
        msg
    }

    fn release_in_memory(
        &mut self,
        release_epoch: u64,
        verification_digest: &[u8; 32],
        technical_sig: &[u8; 64],
        collegiate_sig: &[u8; 64],
    ) -> Result<(), HostError> {
        if !self.latched {
            return Err(HostError::LeaseViolation("halt latch is not currently engaged"));
        }
        if release_epoch < self.latch_epoch {
            return Err(HostError::LeaseViolation(
                "halt release_epoch cannot precede latch_epoch",
            ));
        }
        let tech_vk = VerifyingKey::from_bytes(&self.technical_verifier_pk)
            .map_err(|_| HostError::MalformedSignature)?;
        let coll_vk = VerifyingKey::from_bytes(&self.collegiate_certifier_pk)
            .map_err(|_| HostError::MalformedSignature)?;
        let msg = self.release_message(release_epoch, verification_digest);
        tech_vk
            .verify_strict(&msg, &Signature::from_bytes(technical_sig))
            .map_err(|_| HostError::MalformedSignature)?;
        coll_vk
            .verify_strict(&msg, &Signature::from_bytes(collegiate_sig))
            .map_err(|_| HostError::MalformedSignature)?;
        self.release_seq = self.release_seq.saturating_add(1);
        self.latched = false;
        self.trigger_cause = None;
        self.lethal_omission_flagged = false;
        Ok(())
    }

    /// Verifies dual-certified release signatures AND appends a durable Ed25519-signed release
    /// seal onto `CONTINGENCY_TAPE` so post-restart hydration re-verifies external signatures.
    pub fn release_persisted(
        &mut self,
        release_epoch: u64,
        verification_digest: &[u8; 32],
        technical_sig: &[u8; 64],
        collegiate_sig: &[u8; 64],
        ledger: &CustodyLedger,
    ) -> Result<(), HostError> {
        self.require_hydrated()?;
        let prev = *self;
        self.release_in_memory(release_epoch, verification_digest, technical_sig, collegiate_sig)?;
        let mut payload = Vec::with_capacity(DOMAIN_HALT_RELEASE_REC.len() + 192 + 128);
        payload.extend_from_slice(DOMAIN_HALT_RELEASE_REC);
        payload.extend_from_slice(&self.custodian_pk);
        payload.extend_from_slice(&self.technical_verifier_pk);
        payload.extend_from_slice(&self.collegiate_certifier_pk);
        payload.extend_from_slice(&self.verifier_epoch.to_le_bytes());
        payload.extend_from_slice(&self.fee_firewall_digest);
        payload.extend_from_slice(&self.release_seq.to_le_bytes());
        payload.extend_from_slice(&self.latch_epoch.to_le_bytes());
        payload.extend_from_slice(&release_epoch.to_le_bytes());
        payload.extend_from_slice(verification_digest);
        payload.extend_from_slice(technical_sig);
        payload.extend_from_slice(collegiate_sig);
        if let Err(err) = ledger.append_contingency(release_epoch, release_epoch, &payload) {
            *self = prev;
            return Err(err.into());
        }
        Ok(())
    }
}

#[cfg(test)]
mod tests {
    use ed25519_dalek::{Signer, SigningKey};
    use stoch_core::{
        Bounds, Capacity, ControlTape, Guards, Instrument, Params, SevenReadings, Thresholds,
        MAX_ABS, SCALE,
    };

    use super::*;

    fn sealed_state(tts: i64, ttr_eff: i64, gov_corrupt: bool) -> State {
        State::seal(
            ControlTape::Attested,
            Bounds::new(250, 300, 1000, 0),
            Capacity::new(200, 0, MAX_ABS),
            Guards::new(Instrument::Sealed(SevenReadings::new([SCALE; 7]))),
            Params::new(tts, ttr_eff, true, false, gov_corrupt, false, Thresholds::new(1, 1)),
        )
        .expect("valid sealed state")
    }

    #[test]
    fn halt_latch_rejects_shared_custodian_verifier_or_certifier_keys() {
        let a = [0x11; 32];
        let b = [0x22; 32];
        let c = [0x33; 32];
        assert!(matches!(
            AlgedonicHaltLatch::new(a, a, c),
            Err(HostError::LeaseViolation(_))
        ));
        assert!(matches!(
            AlgedonicHaltLatch::new(a, b, a),
            Err(HostError::LeaseViolation(_))
        ));
        assert!(matches!(
            AlgedonicHaltLatch::new(a, b, b),
            Err(HostError::LeaseViolation(_))
        ));
    }

    #[test]
    fn halt_latch_never_expires_on_timer_and_requires_dual_release_certification() {
        let custodian_sk = SigningKey::from_bytes(&[0x11; 32]);
        let custodian_b_sk = SigningKey::from_bytes(&[0x19; 32]);
        let tech_sk = SigningKey::from_bytes(&[0x22; 32]);
        let coll_sk = SigningKey::from_bytes(&[0x33; 32]);
        let cust_a_pk = custodian_sk.verifying_key().to_bytes();
        let cust_b_pk = custodian_b_sk.verifying_key().to_bytes();
        let tech_pk = tech_sk.verifying_key().to_bytes();
        let coll_pk = coll_sk.verifying_key().to_bytes();
        let dir = std::env::temp_dir().join(format!(
            "stoch-emergency-release-test-{}-{}",
            std::process::id(),
            cust_a_pk[0]
        ));
        let _ = std::fs::remove_dir_all(&dir);
        let ledger = CustodyLedger::open_with_key(&dir, [0x7A; 32]).expect("open ledger");
        let mut latch =
            AlgedonicHaltLatch::from_ledger(cust_a_pk, tech_pk, coll_pk, &ledger)
                .expect("distinct keys");
        let mut latch_b =
            AlgedonicHaltLatch::from_ledger(cust_b_pk, tech_pk, coll_pk, &ledger)
                .expect("distinct keys b");
        let metrics = LockFreeMetrics::new();

        let halt_state = sealed_state(10, 50, false);
        let healthy_state = sealed_state(200, 50, false);

        assert_eq!(
            latch
                .evaluate_and_latch(&halt_state, 0, 100, &ledger, &metrics)
                .expect("eval"),
            Regime::AlgedonicHalt {
                cause: HaltCause::SurvivalLatency
            }
        );
        assert_eq!(
            latch_b
                .evaluate_and_latch(&halt_state, 0, 100, &ledger, &metrics)
                .expect("eval b"),
            Regime::AlgedonicHalt {
                cause: HaltCause::SurvivalLatency
            }
        );
        assert!(latch.is_latched());
        assert_eq!(latch.latch_epoch(), 100);

        // Advancing far into the future on a healthy state MUST NOT expire the halt latch.
        assert_eq!(
            latch
                .evaluate_and_latch(&healthy_state, 0, 999_999, &ledger, &metrics)
                .expect("latched eval"),
            Regime::AlgedonicHalt {
                cause: HaltCause::SurvivalLatency
            }
        );
        assert!(latch.is_latched());

        let digest = [0xAB; 32];
        let msg = latch.release_message(120, &digest);
        let tech_sig: [u8; 64] = tech_sk.sign(&msg).to_bytes();
        let coll_sig: [u8; 64] = coll_sk.sign(&msg).to_bytes();
        let cust_sig: [u8; 64] = custodian_sk.sign(&msg).to_bytes();

        // Custodian signature or cross-custodian replay MUST fail cleanly without unlocking.
        assert!(matches!(
            latch.release_persisted(120, &digest, &cust_sig, &coll_sig, &ledger),
            Err(HostError::MalformedSignature)
        ));
        assert!(matches!(
            latch.release_persisted(120, &digest, &tech_sig, &cust_sig, &ledger),
            Err(HostError::MalformedSignature)
        ));
        assert!(matches!(
            latch_b.release_persisted(120, &digest, &tech_sig, &coll_sig, &ledger),
            Err(HostError::MalformedSignature)
        ));
        assert!(latch.is_latched());
        assert!(latch_b.is_latched());

        // Dual independent certification releases latch A cleanly and increments release_seq.
        latch
            .release_persisted(120, &digest, &tech_sig, &coll_sig, &ledger)
            .expect("dual-certified release succeeds");
        assert!(!latch.is_latched());
        assert!(latch_b.is_latched());
        assert_eq!(latch.release_seq(), 1);
        assert_eq!(
            latch
                .evaluate_and_latch(&healthy_state, 0, 121, &ledger, &metrics)
                .expect("healthy after certified release"),
            Regime::BufferedAction
        );
        let _ = std::fs::remove_dir_all(&dir);
    }

    #[test]
    fn halt_latch_persists_across_restart_and_co_flags_lethal_omission() {
        let custodian_sk = SigningKey::from_bytes(&[0x41; 32]);
        let tech_sk = SigningKey::from_bytes(&[0x42; 32]);
        let coll_sk = SigningKey::from_bytes(&[0x43; 32]);
        let custodian_pk = custodian_sk.verifying_key().to_bytes();
        let tech_pk = tech_sk.verifying_key().to_bytes();
        let coll_pk = coll_sk.verifying_key().to_bytes();

        let dir = std::env::temp_dir().join(format!(
            "stoch-emergency-test-{}-{}",
            std::process::id(),
            custodian_pk[0]
        ));
        let _ = std::fs::remove_dir_all(&dir);
        let ledger = CustodyLedger::open_with_key(&dir, [0x7B; 32]).expect("open ledger");
        let metrics = LockFreeMetrics::new();

        // Co-flagged lethal omission alongside T7 unverified quarantine:
        let t7_and_lethal = State::seal(
            ControlTape::Attested,
            Bounds::new(50, 100, 1000, 0),
            Capacity::new(200, 0, MAX_ABS),
            Guards::new(Instrument::Sealed(SevenReadings::new([SCALE; 7]))),
            Params::new(200, 50, true, false, false, false, Thresholds::new(1, 1))
                .with_basin_unverified(true)
                .with_lethal_omission(true),
        )
        .expect("sealed");
        let mut latch = AlgedonicHaltLatch::from_ledger(custodian_pk, tech_pk, coll_pk, &ledger)
            .expect("latch");
        let d1 = latch
            .evaluate_and_latch_with_impasse(&t7_and_lethal, 0, 10, &ledger, &metrics)
            .expect("eval t7");
        assert!(d1.lethal_omission_flagged);
        assert!(latch.lethal_omission_flagged());

        // Non-halt lethal omission survives restart on its own prior to any AlgedonicHalt:
        let pre_halt_restored =
            AlgedonicHaltLatch::from_ledger(custodian_pk, tech_pk, coll_pk, &ledger)
                .expect("pre-halt restored");
        assert!(!pre_halt_restored.is_latched());
        assert!(pre_halt_restored.lethal_omission_flagged());

        // Survival latency + lethal_omission persists durably across daemon restart:
        let halt_and_lethal = State::seal(
            ControlTape::Attested,
            Bounds::new(250, 300, 1000, 0),
            Capacity::new(200, 0, MAX_ABS),
            Guards::new(Instrument::Sealed(SevenReadings::new([SCALE; 7]))),
            Params::new(10, 50, true, false, false, false, Thresholds::new(1, 1))
                .with_lethal_omission(true),
        )
        .expect("sealed");
        let d2 = latch
            .evaluate_and_latch_with_impasse(&halt_and_lethal, 0, 55, &ledger, &metrics)
            .expect("eval halt");
        assert!(matches!(
            d2.regime,
            Regime::AlgedonicHalt {
                cause: HaltCause::SurvivalLatency
            }
        ));
        assert!(d2.lethal_omission_flagged);

        // Simulated restart recovers latched = true, latch_epoch = 55, cause, and lethal_omission_flagged!
        let mut restored =
            AlgedonicHaltLatch::from_ledger(custodian_pk, tech_pk, coll_pk, &ledger)
                .expect("restored");
        assert!(restored.is_latched());
        assert!(restored.lethal_omission_flagged());
        assert_eq!(restored.latch_epoch(), 55);
        assert_eq!(restored.trigger_cause(), Some(HaltCause::SurvivalLatency));

        let healthy = sealed_state(200, 50, false);
        let d3 = restored
            .evaluate_and_latch_with_impasse(&healthy, 0, 999, &ledger, &metrics)
            .expect("remains halted");
        assert!(matches!(d3.regime, Regime::AlgedonicHalt { .. }));

        // Persisted dual-signature release clears across subsequent restarts:
        let digest = [0xCD; 32];
        let msg = restored.release_message(100, &digest);
        let tech_sig: [u8; 64] = tech_sk.sign(&msg).to_bytes();
        let coll_sig: [u8; 64] = coll_sk.sign(&msg).to_bytes();
        restored
            .release_persisted(100, &digest, &tech_sig, &coll_sig, &ledger)
            .expect("release persisted");
        let restored_after =
            AlgedonicHaltLatch::from_ledger(custodian_pk, tech_pk, coll_pk, &ledger)
                .expect("restored cleared");
        assert!(!restored_after.is_latched());
        assert!(!restored_after.lethal_omission_flagged());
        assert_eq!(restored_after.release_seq(), 1);

        // R0 snapshot rollback CANNOT erase persisted lethal-omission impasse or AlgedonicHaltLatch!
        let r0_custodian = [0x66; 32];
        let mut r0_latch =
            AlgedonicHaltLatch::from_ledger(r0_custodian, tech_pk, coll_pk, &ledger)
                .expect("r0 latch");
        ledger.create_r0_snapshot(71).expect("r0 snapshot");
        let _ = r0_latch
            .evaluate_and_latch_with_impasse(&halt_and_lethal, 0, 200, &ledger, &metrics)
            .expect("r0 halt");
        assert!(r0_latch.is_latched());
        let _ = ledger.rollback_r0(71).expect("rollback r0");
        let after_r0_latch =
            AlgedonicHaltLatch::from_ledger(r0_custodian, tech_pk, coll_pk, &ledger)
                .expect("survives r0 rollback");
        assert!(after_r0_latch.is_latched());
        assert!(after_r0_latch.lethal_omission_flagged());
        assert_eq!(after_r0_latch.latch_epoch(), 200);

        // Unilateral irreversible straddle refusal (without clock/alarm breach) does NOT latch Regime III-B!
        let refusal_custodian = [0x67; 32];
        let mut refusal_latch =
            AlgedonicHaltLatch::from_ledger(refusal_custodian, tech_pk, coll_pk, &ledger)
                .expect("refusal latch");
        let irrev_straddle = State::seal(
            ControlTape::Attested,
            Bounds::new(50, 150, 1000, 0),
            Capacity::new(100, 0, MAX_ABS),
            Guards::new(Instrument::Sealed(SevenReadings::new([SCALE; 7]))),
            Params::new(200, 50, false, false, false, false, Thresholds::new(1, 1)),
        )
        .expect("irrev straddle sealed");
        let ref_dec = refusal_latch
            .evaluate_and_latch_with_impasse(&irrev_straddle, 0, 210, &ledger, &metrics)
            .expect("unilateral refusal ok");
        assert!(matches!(
            ref_dec.regime,
            Regime::AlgedonicHalt {
                cause: HaltCause::IrreversibleProbeRefused
            }
        ));
        assert!(!refusal_latch.is_latched());
        let restored_refusal =
            AlgedonicHaltLatch::from_ledger(refusal_custodian, tech_pk, coll_pk, &ledger)
                .expect("restored unlatched");
        assert!(!restored_refusal.is_latched());

        // Unhydrated internal AlgedonicHaltLatch::new MUST fail closed before hydrate_from_ledger.
        let unhyd_cust = [0x68; 32];
        let mut unhydrated =
            AlgedonicHaltLatch::new(unhyd_cust, tech_pk, coll_pk).expect("unhydrated raw");
        assert!(matches!(
            unhydrated.latch_governance_halt_persisted(1, &ledger, &metrics),
            Err(HostError::LeaseViolation(_))
        ));
        assert!(matches!(
            unhydrated.evaluate_and_latch_with_impasse(&irrev_straddle, 0, 1, &ledger, &metrics),
            Err(HostError::LeaseViolation(_))
        ));

        // Certifier rotation binds attested dual approval + non-zero fee_firewall_digest and survives restart.
        let rot_cust = [0x69; 32];
        let mut rot_latch =
            AlgedonicHaltLatch::from_ledger(rot_cust, tech_pk, coll_pk, &ledger)
                .expect("rot latch");
        let next_tech_sk = SigningKey::from_bytes(&[0x52; 32]);
        let next_coll_sk = SigningKey::from_bytes(&[0x53; 32]);
        let next_tech_pk = next_tech_sk.verifying_key().to_bytes();
        let next_coll_pk = next_coll_sk.verifying_key().to_bytes();
        let firewall_digest = *blake3::hash(b"external-fee-firewall-escrow-v1").as_bytes();
        // Zero fee-firewall digest is rejected fail-closed.
        let zero_rot_msg = rot_latch.rotation_message(&next_tech_pk, &next_coll_pk, &[0; 32], 300);
        assert!(matches!(
            rot_latch.rotate_certifiers_persisted(
                next_tech_pk,
                next_coll_pk,
                [0; 32],
                300,
                &tech_sk.sign(&zero_rot_msg).to_bytes(),
                &coll_sk.sign(&zero_rot_msg).to_bytes(),
                &ledger,
            ),
            Err(HostError::InvalidConfiguration(_))
        ));
        let rot_msg =
            rot_latch.rotation_message(&next_tech_pk, &next_coll_pk, &firewall_digest, 300);
        rot_latch
            .rotate_certifiers_persisted(
                next_tech_pk,
                next_coll_pk,
                firewall_digest,
                300,
                &tech_sk.sign(&rot_msg).to_bytes(),
                &coll_sk.sign(&rot_msg).to_bytes(),
                &ledger,
            )
            .expect("rotation succeeds");
        assert_eq!(rot_latch.certifier_epoch(), 1);
        assert_eq!(rot_latch.fee_firewall_digest(), firewall_digest);

        let mut rot_restarted =
            AlgedonicHaltLatch::from_ledger(rot_cust, tech_pk, coll_pk, &ledger)
                .expect("rot restored");
        assert_eq!(rot_restarted.certifier_epoch(), 1);
        assert_eq!(rot_restarted.technical_verifier_pk(), next_tech_pk);
        assert_eq!(rot_restarted.collegiate_certifier_pk(), next_coll_pk);
        assert_eq!(rot_restarted.fee_firewall_digest(), firewall_digest);

        // Mid-halt rotation MUST be refused.
        rot_restarted
            .latch_governance_halt_persisted(310, &ledger, &metrics)
            .expect("latch rot");
        let mid_rot_msg = rot_restarted.rotation_message(&tech_pk, &coll_pk, &firewall_digest, 311);
        assert!(matches!(
            rot_restarted.rotate_certifiers_persisted(
                tech_pk,
                coll_pk,
                firewall_digest,
                311,
                &next_tech_sk.sign(&mid_rot_msg).to_bytes(),
                &next_coll_sk.sign(&mid_rot_msg).to_bytes(),
                &ledger,
            ),
            Err(HostError::LeaseViolation(_))
        ));

        // Local host mac_key compromise appending forged release payload without valid Ed25519
        // certifier signatures MUST fail during AlgedonicHaltLatch::from_ledger!
        let forge_cust = [0x6A; 32];
        let mut forge_latch =
            AlgedonicHaltLatch::from_ledger(forge_cust, tech_pk, coll_pk, &ledger)
                .expect("forge latch");
        forge_latch
            .latch_governance_halt_persisted(400, &ledger, &metrics)
            .expect("latch forge");
        let mut forged_rel = Vec::with_capacity(DOMAIN_HALT_RELEASE_REC.len() + 192 + 128);
        forged_rel.extend_from_slice(DOMAIN_HALT_RELEASE_REC);
        forged_rel.extend_from_slice(&forge_cust);
        forged_rel.extend_from_slice(&tech_pk);
        forged_rel.extend_from_slice(&coll_pk);
        forged_rel.extend_from_slice(&0_u64.to_le_bytes());
        forged_rel.extend_from_slice(&[0_u8; 32]);
        forged_rel.extend_from_slice(&1_u64.to_le_bytes());
        forged_rel.extend_from_slice(&400_u64.to_le_bytes());
        forged_rel.extend_from_slice(&401_u64.to_le_bytes());
        forged_rel.extend_from_slice(&[0xEE; 32]);
        forged_rel.extend_from_slice(&[0x99; 64]);
        forged_rel.extend_from_slice(&[0x88; 64]);
        ledger
            .append_contingency(401, 401, &forged_rel)
            .expect("append mac-authenticated forged payload");
        assert!(matches!(
            AlgedonicHaltLatch::from_ledger(forge_cust, tech_pk, coll_pk, &ledger),
            Err(HostError::MalformedSignature)
        ));

        let _ = std::fs::remove_dir_all(&dir);
    }
}
