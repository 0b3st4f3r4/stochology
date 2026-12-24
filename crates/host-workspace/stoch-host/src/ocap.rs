//! Two-level object-capability firewall separating sandboxed domain intentions (`Level 1`)
//! from short-lived host transport key delegations (`Level 2`, exact 146-byte `v2` payload
//! binding audience `custodian_pk` and attenuated Level-1 capability mask).

use core::sync::atomic::Ordering;
use std::collections::BTreeSet;

use ed25519_dalek::{Signature, VerifyingKey};
use stoch_custody::CustodyLedger;

use crate::config::{const_toml_i64, OcapPolicyConfig, DEFAULT_HOST_TOML};
use crate::metrics::LockFreeMetrics;
use crate::HostError;

/// Domain prefix for Level-2 transport key delegation payloads (`25` bytes, `v2`).
pub const DOMAIN_TRANSPORT_DELEG: &[u8; 25] = b"STOCH_TRANSPORT_DELEG_V02";
/// Domain prefix for mutual Proof-of-Possession signed by the ephemeral transport key (`v2`).
pub const DOMAIN_TRANSPORT_POP: &[u8; 23] = b"STOCH_TRANSPORT_POP_V02";
/// Exact canonical byte length of a serialized `v2` transport delegation payload
/// (`25 + 32 + 32 + 32 + 1 + 8 + 8 + 8`).
pub const TRANSPORT_DELEG_PAYLOAD_LEN: usize = 146;
/// Default maximum allowed TTL in seconds for ephemeral Level-2 transport keys (from `host.toml`).
pub const MAX_TRANSPORT_DELEG_TTL_SECS: u64 = {
    let ttl = const_toml_i64(DEFAULT_HOST_TOML, "ocap", "max_transport_deleg_ttl_secs");
    assert!(ttl >= 0, "negative ocap.max_transport_deleg_ttl_secs in host.toml");
    ttl.unsigned_abs()
};

const _: () = assert!(DOMAIN_TRANSPORT_DELEG.len() == 25);
const _: () = assert!(TRANSPORT_DELEG_PAYLOAD_LEN == 146);

/// Level 1 closed capability class permitted out of the isolated Wasm zone.
#[derive(Clone, Copy, PartialEq, Eq, PartialOrd, Ord, Hash, Debug)]
pub enum SandboxIntent {
    /// Physical reserve / vital survival status update.
    Vital,
    /// Cross-witness neighbor observation receipt.
    Witness,
    /// Self-verifying objective Byzantine fraud alert.
    Fraud,
    /// Local neighbor conductance/edge adjustment intent.
    Edge,
    /// Peaceful R2 lineage attestation / abstention notice.
    R2Attestation,
}

/// Level 1 policy mask governing which [`SandboxIntent`] classes a sandbox instance may emit.
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub struct SandboxCapabilitySet {
    /// Permits `SandboxIntent::Vital`.
    pub allow_vital: bool,
    /// Permits `SandboxIntent::Witness`.
    pub allow_witness: bool,
    /// Permits `SandboxIntent::Fraud`.
    pub allow_fraud: bool,
    /// Permits `SandboxIntent::Edge`.
    pub allow_edge: bool,
    /// Permits `SandboxIntent::R2Attestation`.
    pub allow_r2_attestation: bool,
}

impl SandboxCapabilitySet {
    /// Authorizes every nominal Level-1 domain intent (never raw HSM or network sockets).
    #[must_use]
    pub const fn full_sandbox_intents() -> Self {
        Self {
            allow_vital: true,
            allow_witness: true,
            allow_fraud: true,
            allow_edge: true,
            allow_r2_attestation: true,
        }
    }

    /// Checks whether `intent` is permitted by this capability mask.
    #[must_use]
    pub const fn permits(self, intent: SandboxIntent) -> bool {
        match intent {
            SandboxIntent::Vital => self.allow_vital,
            SandboxIntent::Witness => self.allow_witness,
            SandboxIntent::Fraud => self.allow_fraud,
            SandboxIntent::Edge => self.allow_edge,
            SandboxIntent::R2Attestation => self.allow_r2_attestation,
        }
    }

    /// Encodes this capability mask into its canonical 5-bit representation (`0x00..=0x1F`).
    #[must_use]
    pub const fn to_bitmask(self) -> u8 {
        (if self.allow_vital { 1 << 0 } else { 0 })
            | (if self.allow_witness { 1 << 1 } else { 0 })
            | (if self.allow_fraud { 1 << 2 } else { 0 })
            | (if self.allow_edge { 1 << 3 } else { 0 })
            | (if self.allow_r2_attestation { 1 << 4 } else { 0 })
    }

    /// Decodes a canonical 5-bit capability mask, rejecting reserved upper bits (`bits & !0x1F != 0`).
    pub const fn from_bitmask(bits: u8) -> Result<Self, HostError> {
        if (bits & !0x1F) != 0 {
            return Err(HostError::OcapDenied(
                "reserved upper bits set in SandboxCapabilitySet bitmask",
            ));
        }
        Ok(Self {
            allow_vital: (bits & (1 << 0)) != 0,
            allow_witness: (bits & (1 << 1)) != 0,
            allow_fraud: (bits & (1 << 2)) != 0,
            allow_edge: (bits & (1 << 3)) != 0,
            allow_r2_attestation: (bits & (1 << 4)) != 0,
        })
    }
}

/// Enforces Level-1 capability containment and increments lock-free violation telemetry on denial.
pub struct OcapFirewall;

impl OcapFirewall {
    /// Validates `intent` against `mask`, recording lock-free violation counts when denied.
    pub fn authorize_intent(
        mask: SandboxCapabilitySet,
        intent: SandboxIntent,
        metrics: &LockFreeMetrics,
    ) -> Result<(), HostError> {
        if mask.permits(intent) {
            Ok(())
        } else {
            metrics.ocap_violations_total.fetch_add(1, Ordering::Relaxed);
            Err(HostError::OcapDenied("sandbox intent denied by Level-1 OCap mask"))
        }
    }
}

/// Level-2 short-lived transport key delegation certificate with audience binding,
/// attenuated Level-1 capability mask, and mutual Proof-of-Possession.
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub struct TransportDelegationCert {
    /// Long-term sovereign public key authenticating this delegation (`verify_strict`).
    pub sovereign_pk: [u8; 32],
    /// Ephemeral session transport public key bound to `sovereign_pk`.
    pub transport_pk: [u8; 32],
    /// Target custodian audience verifying key preventing cross-host delegation replay.
    pub custodian_pk: [u8; 32],
    /// Attenuated non-zero 5-bit [`SandboxCapabilitySet`] mask (`0x01..=0x1F`).
    pub capability_mask: u8,
    /// Monotonic sequence persisted in `CustodyLedger::DELEGATION_SEQS`.
    pub delegation_seq: u64,
    /// UNIX issuance timestamp in seconds.
    pub issued_at: u64,
    /// Validity window in seconds (`1 <= ttl_secs <= policy.max_transport_deleg_ttl_secs`).
    pub ttl_secs: u64,
    /// Signature over the 146-byte canonical delegation payload by `sovereign_pk`.
    pub sovereign_sig: [u8; 64],
    /// Mutual Proof-of-Possession signature over `DOMAIN_TRANSPORT_POP || payload_146` by `transport_pk`.
    pub transport_pop_sig: [u8; 64],
}

impl TransportDelegationCert {
    /// Encodes the exact 146-byte canonical `v2` delegation payload signed by `sovereign_pk`.
    #[must_use]
    pub fn canonical_payload(&self) -> [u8; TRANSPORT_DELEG_PAYLOAD_LEN] {
        let mut buf = [0_u8; TRANSPORT_DELEG_PAYLOAD_LEN];
        buf[0..25].copy_from_slice(DOMAIN_TRANSPORT_DELEG);
        buf[25..57].copy_from_slice(&self.sovereign_pk);
        buf[57..89].copy_from_slice(&self.transport_pk);
        buf[89..121].copy_from_slice(&self.custodian_pk);
        buf[121] = self.capability_mask;
        buf[122..130].copy_from_slice(&self.delegation_seq.to_le_bytes());
        buf[130..138].copy_from_slice(&self.issued_at.to_le_bytes());
        buf[138..146].copy_from_slice(&self.ttl_secs.to_le_bytes());
        buf
    }

    /// Computes the exact byte slice signed by `transport_pk` to prove possession.
    #[must_use]
    pub fn pop_message(&self) -> [u8; 23 + TRANSPORT_DELEG_PAYLOAD_LEN] {
        let payload = self.canonical_payload();
        let mut msg = [0_u8; 23 + TRANSPORT_DELEG_PAYLOAD_LEN];
        msg[0..23].copy_from_slice(DOMAIN_TRANSPORT_POP);
        msg[23..(23 + TRANSPORT_DELEG_PAYLOAD_LEN)].copy_from_slice(&payload);
        msg
    }

    /// Decodes the non-zero Level-1 capability mask attenuated by this delegation certificate.
    pub fn capability_set(&self) -> Result<SandboxCapabilitySet, HostError> {
        if self.capability_mask == 0 {
            return Err(HostError::OcapDenied(
                "delegation capability_mask must be non-zero",
            ));
        }
        SandboxCapabilitySet::from_bitmask(self.capability_mask)
    }

    /// Checks whether `intent` is allowed by this delegation's attenuated capability mask.
    pub fn authorize_intent(
        &self,
        intent: SandboxIntent,
        metrics: &LockFreeMetrics,
    ) -> Result<(), HostError> {
        let mask = match self.capability_set() {
            Ok(mask) => mask,
            Err(err) => {
                metrics.ocap_violations_total.fetch_add(1, Ordering::Relaxed);
                return Err(err);
            }
        };
        OcapFirewall::authorize_intent(mask, intent, metrics)
    }

    /// Verifies TTL limits under [`OcapPolicyConfig::default_calibrated`], pinned
    /// `attested_sovereigns` membership, audience `custodian_pk`, non-zero capability mask,
    /// expiry against `now_secs`, both strict Ed25519 signatures (`verify_strict`), and atomically
    /// advances `delegation_seq` in `ledger` to prevent replay.
    pub fn verify_and_activate(
        &self,
        now_secs: u64,
        custodian_pk: &[u8; 32],
        attested_sovereigns: &BTreeSet<[u8; 32]>,
        ledger: &CustodyLedger,
        metrics: &LockFreeMetrics,
    ) -> Result<(), HostError> {
        self.verify_and_activate_for_sovereigns(
            now_secs,
            OcapPolicyConfig::default_calibrated(),
            custodian_pk,
            attested_sovereigns,
            ledger,
            metrics,
        )
    }

    /// Pins `self.sovereign_pk` against a non-empty `attested_sovereigns` allowlist, validates
    /// audience `custodian_pk`, capability mask, TTL, expiry, strict Ed25519 signatures, and
    /// monotonic `delegation_seq` strictly read-only without mutating `DELEGATION_SEQS`.
    pub(crate) fn verify_for_sovereigns_readonly(
        &self,
        now_secs: u64,
        policy: OcapPolicyConfig,
        custodian_pk: &[u8; 32],
        attested_sovereigns: &BTreeSet<[u8; 32]>,
        ledger: &CustodyLedger,
        metrics: &LockFreeMetrics,
    ) -> Result<VerifyingKey, HostError> {
        policy.validate()?;
        let record_violation = || {
            metrics.ocap_violations_total.fetch_add(1, Ordering::Relaxed);
        };
        if attested_sovereigns.is_empty() || !attested_sovereigns.contains(&self.sovereign_pk) {
            record_violation();
            return Err(HostError::OcapDenied(
                "cert.sovereign_pk missing from attested_sovereigns allowlist",
            ));
        }
        if self.custodian_pk != *custodian_pk || VerifyingKey::from_bytes(&self.custodian_pk).is_err()
        {
            record_violation();
            return Err(HostError::OcapDenied(
                "cert.custodian_pk does not match target custodian audience",
            ));
        }
        if self.capability_set().is_err() {
            record_violation();
            return Err(HostError::OcapDenied(
                "delegation capability_mask invalid or zero",
            ));
        }
        if self.ttl_secs == 0 || self.ttl_secs > policy.max_transport_deleg_ttl_secs {
            record_violation();
            return Err(HostError::OcapDenied(
                "delegation TTL outside configured 1..=max_transport_deleg_ttl_secs",
            ));
        }
        let Some(expires_at) = self.issued_at.checked_add(self.ttl_secs) else {
            record_violation();
            return Err(HostError::OcapDenied("delegation expiry timestamp overflow"));
        };
        if now_secs < self.issued_at || now_secs >= expires_at {
            record_violation();
            return Err(HostError::OcapDenied("delegation expired or not yet active"));
        }
        if self.sovereign_pk == self.transport_pk {
            record_violation();
            return Err(HostError::OcapDenied(
                "transport public key must differ from sovereign public key",
            ));
        }

        let sov_vk = VerifyingKey::from_bytes(&self.sovereign_pk).map_err(|_| {
            record_violation();
            HostError::OcapDenied("invalid sovereign public key")
        })?;
        let trn_vk = VerifyingKey::from_bytes(&self.transport_pk).map_err(|_| {
            record_violation();
            HostError::OcapDenied("invalid transport public key")
        })?;

        let payload = self.canonical_payload();
        let sov_sig = Signature::from_bytes(&self.sovereign_sig);
        if sov_vk.verify_strict(&payload, &sov_sig).is_err() {
            record_violation();
            return Err(HostError::OcapDenied("invalid sovereign delegation signature"));
        }

        let pop_msg = self.pop_message();
        let pop_sig = Signature::from_bytes(&self.transport_pop_sig);
        if trn_vk.verify_strict(&pop_msg, &pop_sig).is_err() {
            record_violation();
            return Err(HostError::OcapDenied("invalid mutual transport Proof-of-Possession"));
        }

        let current_seq = ledger.delegation_seq(&self.sovereign_pk)?;
        if self.delegation_seq <= current_seq {
            record_violation();
            return Err(stoch_custody::CustodyError::ReplayRejected(self.sovereign_pk).into());
        }
        Ok(trn_vk)
    }

    /// Pins `self.sovereign_pk` against a non-empty `attested_sovereigns` allowlist, validates
    /// audience `custodian_pk` and capability mask, checks signatures and expiry, and atomically
    /// advances `DELEGATION_SEQS` in `ledger`.
    pub fn verify_and_activate_for_sovereigns(
        &self,
        now_secs: u64,
        policy: OcapPolicyConfig,
        custodian_pk: &[u8; 32],
        attested_sovereigns: &BTreeSet<[u8; 32]>,
        ledger: &CustodyLedger,
        metrics: &LockFreeMetrics,
    ) -> Result<(), HostError> {
        let _ = self.verify_for_sovereigns_readonly(
            now_secs,
            policy,
            custodian_pk,
            attested_sovereigns,
            ledger,
            metrics,
        )?;
        if let Err(err) = ledger.advance_delegation_seq(&self.sovereign_pk, self.delegation_seq) {
            metrics.ocap_violations_total.fetch_add(1, Ordering::Relaxed);
            return Err(err.into());
        }
        Ok(())
    }

    /// Verifies TTL limits against `policy`, pinned `attested_sovereigns` membership, audience
    /// `custodian_pk`, capability mask, expiry against `now_secs`, both strict Ed25519 signatures
    /// (`verify_strict`), and atomically advances `delegation_seq` in `ledger` to prevent replay.
    pub fn verify_and_activate_with_policy(
        &self,
        now_secs: u64,
        policy: OcapPolicyConfig,
        custodian_pk: &[u8; 32],
        attested_sovereigns: &BTreeSet<[u8; 32]>,
        ledger: &CustodyLedger,
        metrics: &LockFreeMetrics,
    ) -> Result<(), HostError> {
        self.verify_and_activate_for_sovereigns(
            now_secs,
            policy,
            custodian_pk,
            attested_sovereigns,
            ledger,
            metrics,
        )
    }
}
