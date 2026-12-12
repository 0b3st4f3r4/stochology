//! Constitutional emergency leases (Brake 3 non-self-extending sunsets), signed frontline
//! contestations (*Philoctetes* with zero status discounting), discrete caregiver
//! allostatic load (`W_allostatic_t`) feeding online `Params.vital_floor_breached`, and
//! contestatory peaceful lineage branching (`ForkLocalLineage`).

use ed25519_dalek::{Signature, VerifyingKey};
use stoch_custody::CustodyLedger;

use crate::HostError;

const DOMAIN_LEASE_RENEW: &[u8] = b"stoch-host/lease-renew/v1";
const DOMAIN_CONTESTATION: &[u8] = b"stoch-host/contestation/v1";

/// Constitutional time-bounded emergency authorization lease (`sunset` strictly finite).
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub struct EmergencyLease {
    lease_id: [u8; 32],
    issued_epoch: u64,
    sunset_epoch: u64,
    max_renewals: u8,
    renewals_used: u8,
    custodian_pk: [u8; 32],
    external_forum_pk: [u8; 32],
}

impl EmergencyLease {
    /// Constructs a time-bounded emergency lease rejecting inverted deadlines or identical keys.
    pub fn new(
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
        })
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

    /// Canonical renewal message bound to `(lease_id, next_renewal_index, new_sunset_epoch)`.
    #[must_use]
    pub fn renewal_message(&self, new_sunset_epoch: u64) -> Vec<u8> {
        let next_idx = self.renewals_used.saturating_add(1);
        let mut msg = Vec::with_capacity(DOMAIN_LEASE_RENEW.len() + 41);
        msg.extend_from_slice(DOMAIN_LEASE_RENEW);
        msg.extend_from_slice(&self.lease_id);
        msg.push(next_idx);
        msg.extend_from_slice(&new_sunset_epoch.to_le_bytes());
        msg
    }

    /// Renews the emergency lease ONLY with a valid external accountability-forum signature
    /// (`verify_strict`), within `max_renewals`, and extending strictly forward (`> sunset_epoch`).
    pub fn renew(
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
}

/// Discrete caregiver allostatic load carrier `W_allostatic,t` (`Ch. 42 §1.1.1`).
///
/// Accumulates emergency strain `psi_t >= 0` (`W_{t+1} = W_t + psi_t`) and supports bounded rest
/// recovery under asymmetric Schmitt hysteresis (`Ch. 47`, `Ch. 95 §4`) so online
/// `Params.vital_floor_breached` fires before human operators cross exhaustion even while
/// physical equipment reserves look intact.
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub struct AllostaticCareLedger {
    r0_care: u64,
    w_allostatic: u64,
    breached_latch: bool,
}

impl AllostaticCareLedger {
    /// Initializes an unstrained caregiver ledger with baseline capacity `r0_care`.
    #[must_use]
    pub const fn new(r0_care: u64) -> Self {
        Self {
            r0_care,
            w_allostatic: 0,
            breached_latch: false,
        }
    }

    /// Accumulates non-negative step strain `psi_t` monotonically (`W_{t+1} = W_t + psi_t`).
    pub fn record_shift_wear(&mut self, psi_t: u64) {
        self.w_allostatic = self.w_allostatic.saturating_add(psi_t);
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

    /// Returns `true` when remaining care endurance falls below `floor_threshold` or Schmitt
    /// recovery hysteresis has not yet cleared, signalling `stoch_core::Params.vital_floor_breached`.
    #[must_use]
    pub const fn vital_floor_breached(&self, floor_threshold: u64) -> bool {
        self.breached_latch || self.s_vital_care() < floor_threshold
    }

    /// Applies bounded caregiver rest/recovery (`W_{t+1} = max(0, W_t - recovery_units)`)
    /// under asymmetric Schmitt hysteresis (`wake_threshold > floor_threshold`, Cap. 47/95).
    pub fn record_rest_recovery(
        &mut self,
        recovery_units: u64,
        floor_threshold: u64,
        wake_threshold: u64,
    ) -> Result<bool, HostError> {
        if wake_threshold <= floor_threshold {
            return Err(HostError::InvalidConfiguration(
                "wake_threshold must exceed floor_threshold",
            ));
        }
        let was_breached = self.breached_latch || self.s_vital_care() < floor_threshold;
        self.w_allostatic = self.w_allostatic.saturating_sub(recovery_units);
        let s_vital_care = self.s_vital_care();
        self.breached_latch = if s_vital_care < floor_threshold {
            true
        } else if was_breached {
            s_vital_care < wake_threshold
        } else {
            false
        };
        Ok(self.vital_floor_breached(floor_threshold))
    }
}

/// Operations managing non-coercive peaceful lineage branching without Byzantine sanctions.
pub struct ForkLocalLineage;

impl ForkLocalLineage {
    /// Persists a peaceful local abstention (`r2-refuse`) against `target_id` without spending
    /// any `UCAN` authorization token in `SPENT_UCANS`.
    pub fn r2_refuse(ledger: &CustodyLedger, target_id: &[u8; 32]) -> Result<(), HostError> {
        ledger.refuse_r2_target(target_id)?;
        Ok(())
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
