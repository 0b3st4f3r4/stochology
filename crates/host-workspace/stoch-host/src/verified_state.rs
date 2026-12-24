//! Host-authenticated pre-seal bridge gating `ControlTape::Attested` (`Frente B`).
//!
//! Ensures no untrusted caller (such as a compromised TypeScript/OpenClaw plugin) can
//! forge `ControlTape::Attested` or bypass linear `SPENT_UCANS` / `BASIN_RECEIPTS` checks.

use std::collections::BTreeSet;

use ed25519_dalek::{Signature, VerifyingKey};
use stoch_core::{
    Bounds, Capacity, ControlTape, Guards, Params, Sentence, State, Transcript,
};
use stoch_crdt::SpentCapabilities;
use stoch_custody::{
    canonical_basin_signing_payload, canonical_envelope_digest, BasinAttestationInput,
    BasinAttestationRecord, CustodyLedger,
};

use crate::config::OcapPolicyConfig;
use crate::metrics::LockFreeMetrics;
use crate::ocap::{SandboxIntent, TransportDelegationCert};
use crate::HostError;

/// Domain-separation prefix for signing canonical `v2` control-tape envelopes (`21` bytes).
pub const DOMAIN_CONTROL_TAPE_V2: &[u8] = b"STOCH_CONTROL_TAPE_V2";

/// Canonical domain-separated signing payload bound by `env.control_sig`:
/// `DOMAIN_CONTROL_TAPE_V2 || custodian_pk || ucan_cid || valid_ts || tx_ts || canonical_u_bytes`.
#[must_use]
pub fn control_signing_payload(
    custodian_pk: &[u8; 32],
    ucan_cid: &[u8; 32],
    valid_ts: u64,
    tx_ts: u64,
    canonical_u_bytes: &[u8],
) -> Vec<u8> {
    let mut msg = Vec::with_capacity(DOMAIN_CONTROL_TAPE_V2.len() + 80 + canonical_u_bytes.len());
    msg.extend_from_slice(DOMAIN_CONTROL_TAPE_V2);
    msg.extend_from_slice(custodian_pk);
    msg.extend_from_slice(ucan_cid);
    msg.extend_from_slice(&valid_ts.to_le_bytes());
    msg.extend_from_slice(&tx_ts.to_le_bytes());
    msg.extend_from_slice(canonical_u_bytes);
    msg
}

/// Domain-separation prefix for independent external reversibility verification (`29` bytes).
pub const DOMAIN_REVERSIBILITY_ATTEST_V1: &[u8] = b"STOCH_REVERSIBILITY_ATTEST_V1";

/// External technical-verifier attestation certifying `externally_verified_reversible` for one
/// sealed `u_t` control envelope (`F5`, preventing operational caller self-certification).
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub struct ReversibilityAttestation {
    /// Verifying key of the external technical verifier (`!= custodian_pk` and allowlisted).
    pub verifier_pk: [u8; 32],
    /// Strict Ed25519 signature over [`Self::signing_payload`].
    pub verifier_sig: [u8; 64],
}

impl ReversibilityAttestation {
    /// Canonical domain-separated message signed by an external verifier (`DOMAIN_REVERSIBILITY_ATTEST_V1 || custodian_pk || verifier_pk || envelope_digest || valid_ts || tx_ts`).
    #[must_use]
    pub fn signing_payload(
        custodian_pk: &[u8; 32],
        verifier_pk: &[u8; 32],
        envelope_digest: &[u8; 32],
        valid_ts: u64,
        tx_ts: u64,
    ) -> Vec<u8> {
        let mut msg = Vec::with_capacity(DOMAIN_REVERSIBILITY_ATTEST_V1.len() + 112);
        msg.extend_from_slice(DOMAIN_REVERSIBILITY_ATTEST_V1);
        msg.extend_from_slice(custodian_pk);
        msg.extend_from_slice(verifier_pk);
        msg.extend_from_slice(envelope_digest);
        msg.extend_from_slice(&valid_ts.to_le_bytes());
        msg.extend_from_slice(&tx_ts.to_le_bytes());
        msg
    }

    /// Validates verifier allowlist membership, custodian separation, and strict Ed25519 signature.
    pub fn verify(
        &self,
        custodian_pk: &[u8; 32],
        attested_verifiers: &BTreeSet<[u8; 32]>,
        envelope_digest: &[u8; 32],
        valid_ts: u64,
        tx_ts: u64,
    ) -> Result<(), HostError> {
        if attested_verifiers.is_empty() || attested_verifiers.contains(custodian_pk) {
            return Err(HostError::LeaseViolation(
                "attested reversibility verifier registry must be non-empty and disjoint from custodian_pk",
            ));
        }
        if self.verifier_pk == *custodian_pk || !attested_verifiers.contains(&self.verifier_pk) {
            return Err(HostError::LeaseViolation(
                "reversibility verifier_pk is unregistered or equals custodian_pk",
            ));
        }
        let vk = VerifyingKey::from_bytes(&self.verifier_pk)
            .map_err(|_| HostError::MalformedSignature)?;
        let msg = Self::signing_payload(
            custodian_pk,
            &self.verifier_pk,
            envelope_digest,
            valid_ts,
            tx_ts,
        );
        vk.verify_strict(&msg, &Signature::from_bytes(&self.verifier_sig))
            .map_err(|_| HostError::MalformedSignature)
    }
}

/// Pre-seal authenticated inputs required to promote a control tape to `ControlTape::Attested`.
pub struct VerifiedControlEnvelope<'a> {
    /// Ephemeral Level-2 transport delegation certificate bound to the sender's sovereign key.
    pub cert: &'a TransportDelegationCert,
    /// Ed25519 signature by `cert.transport_pk` over [`control_signing_payload`].
    pub control_sig: &'a [u8; 64],
    /// Canonical byte serialization of `u_t` committed into `CONTROL_TAPE`.
    pub canonical_u_bytes: &'a [u8],
    /// Single-use 32-byte linear capability identifier (`SPENT_UCANS` + `SpentCapabilities`).
    pub ucan_cid: [u8; 32],
    /// Digest binding external `BASIN_RECEIPTS` (`G_basin(t)`) to `canonical_u_bytes` (`SHA-256`).
    pub envelope_digest: [u8; 32],
    /// Bitemporal event validity timestamp in UNIX seconds (`valid_ts <= tx_ts <= now_secs`).
    pub valid_ts: u64,
    /// Archive commitment timestamp in UNIX seconds (`valid_ts <= tx_ts <= now_secs`).
    pub tx_ts: u64,
    /// Trusted host live decision instant in UNIX seconds (delegation TTL and receipt freshness).
    pub now_secs: u64,
}

/// Input geometry and parameter bundle for [`VerifiedStateBuilder::seal_verified_state`].
#[derive(Debug, Clone, Copy)]
pub struct StateInputs {
    /// Epistemic bounds and confidence/missingness parameters.
    pub bounds: Bounds,
    /// Vital capacity and reserve metrics.
    pub capacity: Capacity,
    /// Seven-site guard readings.
    pub guards: Guards,
    /// Institutional/regime parameters and thresholds.
    pub params: Params,
}

/// Host builder for live decision-time verification (not archive-as-of replay): validates OCap
/// delegation, attenuated `capability_mask` (`SandboxIntent`), Ed25519 control signature over
/// `DOMAIN_CONTROL_TAPE_V2 || custodian_pk || ucan_cid || valid_ts || tx_ts || canonical_u_bytes`,
/// canonical digest identity `env.envelope_digest == SHA-256(canonical_u_bytes)`, monotonic
/// UNIX-second timestamps (`valid_ts <= tx_ts <= now_secs`), UCAN linear consumption, bitemporal
/// custody commit, and active `BASIN_RECEIPTS` for that derived digest at `env.now_secs`.
/// Callers at the trusted host boundary must construct `StateInputs` / `Sentence` from the same
/// authenticated `canonical_u_bytes` payload prior to calling [`Self::seal_verified_state`] or
/// [`Self::seal_verified_transcript`], as those helpers do not deserialize `canonical_u_bytes`.
pub struct VerifiedStateBuilder;

impl VerifiedStateBuilder {
    #[allow(clippy::too_many_arguments)]
    fn verify_control_envelope_readonly(
        ledger: &CustodyLedger,
        spent_caps: &SpentCapabilities,
        policy: OcapPolicyConfig,
        custodian_pk: &[u8; 32],
        attested_sovereigns: &BTreeSet<[u8; 32]>,
        required_intent: SandboxIntent,
        env: &VerifiedControlEnvelope<'_>,
        metrics: &LockFreeMetrics,
    ) -> Result<[u8; 32], HostError> {
        if env.canonical_u_bytes.is_empty() {
            return Err(HostError::OcapDenied("empty control-tape payload rejected"));
        }
        if env.valid_ts > env.tx_ts || env.tx_ts > env.now_secs {
            return Err(HostError::OcapDenied(
                "control envelope timestamps must satisfy valid_ts <= tx_ts <= now_secs",
            ));
        }
        let derived_digest = canonical_envelope_digest(env.canonical_u_bytes)?;
        if env.envelope_digest != derived_digest {
            return Err(HostError::OcapDenied(
                "envelope_digest does not match SHA-256(canonical_u_bytes)",
            ));
        }
        if spent_caps.is_spent(&env.ucan_cid) || ledger.is_ucan_spent(&env.ucan_cid)? {
            return Err(HostError::OcapDenied(
                "linear capability already spent in custody or CRDT set",
            ));
        }
        let transport_vk = env.cert.verify_for_sovereigns_readonly(
            env.now_secs,
            policy,
            custodian_pk,
            attested_sovereigns,
            ledger,
            metrics,
        )?;
        env.cert.authorize_intent(required_intent, metrics)?;
        let sig = Signature::from_bytes(env.control_sig);
        let msg = control_signing_payload(
            custodian_pk,
            &env.ucan_cid,
            env.valid_ts,
            env.tx_ts,
            env.canonical_u_bytes,
        );
        transport_vk
            .verify_strict(&msg, &sig)
            .map_err(|_| HostError::MalformedSignature)?;
        Ok(derived_digest)
    }

    /// Verifies `env` (including pinned `cert.sovereign_pk` in `attested_sovereigns`, audience
    /// `custodian_pk`, capability mask, `control_sig`, and `env.envelope_digest == SHA-256(canonical_u_bytes)`)
    /// and seals a [`stoch_core::State`] with [`ControlTape::Attested`] strictly BEFORE mutating
    /// `DELEGATION_SEQS`, `SPENT_UCANS`, or `CONTROL_TAPE` atomically via
    /// [`CustodyLedger::commit_control_step`].
    #[allow(clippy::too_many_arguments)]
    pub fn seal_verified_state(
        ledger: &CustodyLedger,
        spent_caps: &mut SpentCapabilities,
        policy: OcapPolicyConfig,
        custodian_pk: &[u8; 32],
        attested_sovereigns: &BTreeSet<[u8; 32]>,
        attested_community_issuers: &BTreeSet<[u8; 32]>,
        env: &VerifiedControlEnvelope<'_>,
        mut inputs: StateInputs,
        metrics: &LockFreeMetrics,
    ) -> Result<(State, [u8; 32]), HostError> {
        let derived_digest = Self::verify_control_envelope_readonly(
            ledger,
            spent_caps,
            policy,
            custodian_pk,
            attested_sovereigns,
            SandboxIntent::Vital,
            env,
            metrics,
        )?;
        let basin_attested = ledger.is_basin_attested_by(
            custodian_pk,
            &derived_digest,
            env.now_secs,
            attested_community_issuers,
        )?;
        inputs.params.basin_unverified = inputs.params.basin_unverified || !basin_attested;
        inputs.params.externally_verified_reversible = false;
        let state = State::seal(
            ControlTape::Attested,
            inputs.bounds,
            inputs.capacity,
            inputs.guards,
            inputs.params,
        )?;
        let tape_rec = ledger.commit_control_step(
            &env.cert.sovereign_pk,
            env.cert.delegation_seq,
            &env.ucan_cid,
            env.valid_ts,
            env.tx_ts,
            env.canonical_u_bytes,
        )?;
        let _fresh = spent_caps.consume(env.ucan_cid);
        Ok((state, tape_rec.seal_hash))
    }

    /// Verifies `env` plus optional external [`ReversibilityAttestation`] and validates
    /// [`State::seal`] BEFORE atomically committing `DELEGATION_SEQS`, `SPENT_UCANS`, and
    /// `CONTROL_TAPE` (`F5`), forcing `inputs.params.externally_verified_reversible = false`
    /// whenever no valid verifier-signed attestation is supplied.
    #[allow(clippy::too_many_arguments)]
    pub fn seal_verified_state_with_reversibility(
        ledger: &CustodyLedger,
        spent_caps: &mut SpentCapabilities,
        policy: OcapPolicyConfig,
        custodian_pk: &[u8; 32],
        attested_sovereigns: &BTreeSet<[u8; 32]>,
        attested_community_issuers: &BTreeSet<[u8; 32]>,
        attested_reversibility_verifiers: &BTreeSet<[u8; 32]>,
        env: &VerifiedControlEnvelope<'_>,
        mut inputs: StateInputs,
        reversibility_attestation: Option<&ReversibilityAttestation>,
        metrics: &LockFreeMetrics,
    ) -> Result<(State, [u8; 32]), HostError> {
        let derived_digest = canonical_envelope_digest(env.canonical_u_bytes)?;
        if env.envelope_digest != derived_digest {
            return Err(HostError::OcapDenied(
                "envelope_digest does not match SHA-256(canonical_u_bytes)",
            ));
        }
        if let Some(att) = reversibility_attestation {
            if att.verifier_pk == env.cert.sovereign_pk || att.verifier_pk == env.cert.transport_pk {
                return Err(HostError::LeaseViolation(
                    "reversibility verifier cannot equal sovereign_pk or transport_pk",
                ));
            }
            att.verify(
                custodian_pk,
                attested_reversibility_verifiers,
                &derived_digest,
                env.valid_ts,
                env.tx_ts,
            )?;
        }
        let verified_digest = Self::verify_control_envelope_readonly(
            ledger,
            spent_caps,
            policy,
            custodian_pk,
            attested_sovereigns,
            SandboxIntent::Vital,
            env,
            metrics,
        )?;
        let basin_attested = ledger.is_basin_attested_by(
            custodian_pk,
            &verified_digest,
            env.now_secs,
            attested_community_issuers,
        )?;
        inputs.params.basin_unverified = inputs.params.basin_unverified || !basin_attested;
        inputs.params.externally_verified_reversible =
            inputs.params.externally_verified_reversible && reversibility_attestation.is_some();
        let state = State::seal(
            ControlTape::Attested,
            inputs.bounds,
            inputs.capacity,
            inputs.guards,
            inputs.params,
        )?;
        let tape_rec = ledger.commit_control_step(
            &env.cert.sovereign_pk,
            env.cert.delegation_seq,
            &env.ucan_cid,
            env.valid_ts,
            env.tx_ts,
            env.canonical_u_bytes,
        )?;
        let _fresh = spent_caps.consume(env.ucan_cid);
        Ok((state, tape_rec.seal_hash))
    }

    /// Read-only Pass-0 validator for [`Self::seal_verified_transcript`]: verifies `env`
    /// (requiring [`SandboxIntent::Witness`]), checks `BASIN_RECEIPTS` clearance for `custodian_pk`,
    /// and seals [`Transcript`] with [`ControlTape::Attested`] without mutating `ledger` or
    /// `spent_caps`.
    #[allow(clippy::too_many_arguments)]
    pub fn prepare_verified_transcript(
        ledger: &CustodyLedger,
        spent_caps: &SpentCapabilities,
        policy: OcapPolicyConfig,
        custodian_pk: &[u8; 32],
        attested_sovereigns: &BTreeSet<[u8; 32]>,
        attested_community_issuers: &BTreeSet<[u8; 32]>,
        env: &VerifiedControlEnvelope<'_>,
        mut sentence: Sentence,
        metrics: &LockFreeMetrics,
    ) -> Result<(Transcript, bool), HostError> {
        let derived_digest = Self::verify_control_envelope_readonly(
            ledger,
            spent_caps,
            policy,
            custodian_pk,
            attested_sovereigns,
            SandboxIntent::Witness,
            env,
            metrics,
        )?;
        let basin_attested = ledger.is_basin_attested_by(
            custodian_pk,
            &derived_digest,
            env.now_secs,
            attested_community_issuers,
        )?;
        sentence.tape = ControlTape::Attested;
        let tx = Transcript::seal(sentence)?;
        Ok((tx, basin_attested))
    }

    /// Verifies `env` (requiring [`SandboxIntent::Witness`]), checks `BASIN_RECEIPTS` clearance
    /// for `custodian_pk`, and validates [`Transcript::seal`] with [`ControlTape::Attested`]
    /// BEFORE atomically committing `DELEGATION_SEQS`, `SPENT_UCANS`, and `CONTROL_TAPE`.
    #[allow(clippy::too_many_arguments)]
    pub fn seal_verified_transcript(
        ledger: &CustodyLedger,
        spent_caps: &mut SpentCapabilities,
        policy: OcapPolicyConfig,
        custodian_pk: &[u8; 32],
        attested_sovereigns: &BTreeSet<[u8; 32]>,
        attested_community_issuers: &BTreeSet<[u8; 32]>,
        env: &VerifiedControlEnvelope<'_>,
        sentence: Sentence,
        metrics: &LockFreeMetrics,
    ) -> Result<(Transcript, [u8; 32], bool), HostError> {
        let (tx, basin_attested) = Self::prepare_verified_transcript(
            ledger,
            spent_caps,
            policy,
            custodian_pk,
            attested_sovereigns,
            attested_community_issuers,
            env,
            sentence,
            metrics,
        )?;
        let tape_rec = ledger.commit_control_step(
            &env.cert.sovereign_pk,
            env.cert.delegation_seq,
            &env.ucan_cid,
            env.valid_ts,
            env.tx_ts,
            env.canonical_u_bytes,
        )?;
        let _fresh = spent_caps.consume(env.ucan_cid);
        Ok((tx, tape_rec.seal_hash, basin_attested))
    }

    /// Cryptographically verifies an allowlisted community issuer's reception-basin non-export
    /// attestation (`issuer_sig` over the 200-byte custodian-bound [`canonical_basin_signing_payload`])
    /// before recording it into [`BASIN_RECEIPTS`]. Rejects empty allowlists, custodian self-inclusion,
    /// and unregistered `issuer_pk` keys.
    pub fn verify_and_record_basin_receipt(
        ledger: &CustodyLedger,
        custodian_pk: &[u8; 32],
        attested_community_issuers: &BTreeSet<[u8; 32]>,
        input: &BasinAttestationInput,
    ) -> Result<BasinAttestationRecord, HostError> {
        if attested_community_issuers.is_empty() {
            return Err(HostError::OcapDenied(
                "attested_community_issuers allowlist cannot be empty",
            ));
        }
        if attested_community_issuers.contains(custodian_pk) {
            return Err(HostError::OcapDenied(
                "custodian_pk cannot appear in attested_community_issuers",
            ));
        }
        if !attested_community_issuers.contains(&input.issuer_pk) {
            return Err(HostError::OcapDenied(
                "basin receipt issuer_pk missing from attested_community_issuers",
            ));
        }
        let issuer_vk = VerifyingKey::from_bytes(&input.issuer_pk)
            .map_err(|_| HostError::MalformedSignature)?;
        let preimage = canonical_basin_signing_payload(custodian_pk, input);
        let sig = Signature::from_bytes(&input.issuer_sig);
        issuer_vk
            .verify_strict(&preimage, &sig)
            .map_err(|_| HostError::MalformedSignature)?;
        Ok(ledger.record_basin_attestation_for_issuers(
            custodian_pk,
            attested_community_issuers,
            input,
        )?)
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use ed25519_dalek::{Signer, SigningKey};
    use std::path::PathBuf;
    use std::sync::atomic::AtomicU64;
    use stoch_core::{step, MissingSlot, Regime, SevenReadings, Thresholds, SCALE};

    static TEMP_SEQ: AtomicU64 = AtomicU64::new(0);

    fn temp_db(label: &str) -> (PathBuf, PathBuf) {
        let seq = TEMP_SEQ.fetch_add(1, core::sync::atomic::Ordering::Relaxed);
        let dir = std::env::temp_dir().join(format!(
            "stoch-host-vstate-{label}-{}-{seq}",
            std::process::id()
        ));
        std::fs::create_dir_all(&dir).expect("mkdir");
        let db = dir.join("custody.redb");
        (dir, db)
    }

    fn make_cert(
        sov: &SigningKey,
        trn: &SigningKey,
        custodian_pk: [u8; 32],
        delegation_seq: u64,
        issued_at: u64,
        ttl_secs: u64,
    ) -> TransportDelegationCert {
        let mut cert = TransportDelegationCert {
            sovereign_pk: sov.verifying_key().to_bytes(),
            transport_pk: trn.verifying_key().to_bytes(),
            custodian_pk,
            capability_mask: crate::ocap::SandboxCapabilitySet::full_sandbox_intents().to_bitmask(),
            delegation_seq,
            issued_at,
            ttl_secs,
            sovereign_sig: [0; 64],
            transport_pop_sig: [0; 64],
        };
        let payload = cert.canonical_payload();
        cert.sovereign_sig = sov.sign(&payload).to_bytes();
        let pop = cert.pop_message();
        cert.transport_pop_sig = trn.sign(&pop).to_bytes();
        cert
    }

    fn sign_u(
        trn: &SigningKey,
        custodian_pk: &[u8; 32],
        ucan_cid: &[u8; 32],
        valid_ts: u64,
        tx_ts: u64,
        u_bytes: &[u8],
    ) -> [u8; 64] {
        let msg = control_signing_payload(custodian_pk, ucan_cid, valid_ts, tx_ts, u_bytes);
        trn.sign(&msg).to_bytes()
    }

    #[test]
    fn verified_state_builder_blocks_forged_sig_replay_and_unverified_basin() {
        let (dir, db_path) = temp_db("gate");
        let ledger = CustodyLedger::open_with_key(&db_path, [0x42; 32]).expect("open");
        let mut spent = SpentCapabilities::new();
        let metrics = LockFreeMetrics::new();
        let policy = OcapPolicyConfig::default_calibrated();

        let sov = SigningKey::from_bytes(&[0x11; 32]);
        let trn = SigningKey::from_bytes(&[0x22; 32]);
        let receiver = SigningKey::from_bytes(&[0x33; 32]);
        let mut sovereigns = BTreeSet::new();
        sovereigns.insert(sov.verifying_key().to_bytes());
        let mut community_issuers = BTreeSet::new();
        community_issuers.insert(receiver.verifying_key().to_bytes());
        let u_bytes = b"{\"step\":1,\"l\":200,\"u\":400}";
        let env_digest = canonical_envelope_digest(u_bytes).expect("canonical envelope digest");

        let inputs = StateInputs {
            bounds: Bounds::new(200, 400, 1000, 0),
            capacity: Capacity::new(120, 0, 1000),
            guards: Guards::new(stoch_core::Instrument::Sealed(SevenReadings::new([SCALE; 7]))),
            params: Params::new(100, 10, true, false, false, false, Thresholds::new(100_000, 50_000)),
        };

        // 1. Forged signature must fail atomically before advancing DELEGATION_SEQS, consuming UCAN, or sealing State.
        let custodian_pk = sov.verifying_key().to_bytes();
        let cert1 = make_cert(&sov, &trn, custodian_pk, 1, 100, 600);
        let bad_sig = [0xFF; 64];
        let env_bad = VerifiedControlEnvelope {
            cert: &cert1,
            control_sig: &bad_sig,
            canonical_u_bytes: u_bytes,
            ucan_cid: [0xA1; 32],
            envelope_digest: env_digest,
            valid_ts: 100,
            tx_ts: 100,
            now_secs: 150,
        };
        assert!(matches!(
            VerifiedStateBuilder::seal_verified_state(
                &ledger, &mut spent, policy, &custodian_pk, &sovereigns, &community_issuers, &env_bad, inputs, &metrics
            ),
            Err(HostError::MalformedSignature)
        ));
        assert!(!spent.is_spent(&[0xA1; 32]));
        assert_eq!(ledger.delegation_seq(&custodian_pk).expect("seq"), 0);
        assert_eq!(ledger.heads().expect("heads").control_total_sealed, 0);

        // 1a. Invalid StateInputs (l > u) must fail atomically without burning DELEGATION_SEQS or UCAN.
        let valid_sig_a1 = sign_u(&trn, &custodian_pk, &[0xA1; 32], 100, 100, u_bytes);
        let env_bad_inputs = VerifiedControlEnvelope {
            control_sig: &valid_sig_a1,
            ..env_bad
        };
        let bad_inputs = StateInputs {
            bounds: Bounds::new(500, 400, 1000, 0),
            ..inputs
        };
        assert!(matches!(
            VerifiedStateBuilder::seal_verified_state(
                &ledger, &mut spent, policy, &custodian_pk, &sovereigns, &community_issuers, &env_bad_inputs, bad_inputs, &metrics
            ),
            Err(HostError::Core(_))
        ));
        assert!(!spent.is_spent(&[0xA1; 32]));
        assert!(!ledger.is_ucan_spent(&[0xA1; 32]).expect("ucan"));
        assert_eq!(ledger.delegation_seq(&custodian_pk).expect("seq"), 0);
        assert_eq!(ledger.heads().expect("heads").control_total_sealed, 0);

        // 1b. Unregistered rogue sovereign key (even with valid self-consistent Ed25519 cert) MUST fail!
        let rogue_sov = SigningKey::from_bytes(&[0x44; 32]);
        let rogue_trn = SigningKey::from_bytes(&[0x45; 32]);
        let rogue_cert = make_cert(&rogue_sov, &rogue_trn, custodian_pk, 1, 100, 600);
        let rogue_sig = sign_u(&rogue_trn, &custodian_pk, &[0xA9; 32], 100, 100, u_bytes);
        let env_rogue = VerifiedControlEnvelope {
            cert: &rogue_cert,
            control_sig: &rogue_sig,
            canonical_u_bytes: u_bytes,
            ucan_cid: [0xA9; 32],
            envelope_digest: env_digest,
            valid_ts: 100,
            tx_ts: 100,
            now_secs: 150,
        };
        assert!(matches!(
            VerifiedStateBuilder::seal_verified_state(
                &ledger, &mut spent, policy, &custodian_pk, &sovereigns, &community_issuers, &env_rogue, inputs, &metrics
            ),
            Err(HostError::OcapDenied(_))
        ));
        assert!(!spent.is_spent(&[0xA9; 32]));

        // 2. Valid signature WITHOUT BASIN_RECEIPTS forces Quarantine(T7) on step().
        let cert2 = make_cert(&sov, &trn, custodian_pk, 2, 100, 600);
        let good_sig = sign_u(&trn, &custodian_pk, &[0xA2; 32], 100, 100, u_bytes);
        let env_no_basin = VerifiedControlEnvelope {
            cert: &cert2,
            control_sig: &good_sig,
            canonical_u_bytes: u_bytes,
            ucan_cid: [0xA2; 32],
            envelope_digest: env_digest,
            valid_ts: 100,
            tx_ts: 100,
            now_secs: 150,
        };
        let (state_no_basin, _) = VerifiedStateBuilder::seal_verified_state(
            &ledger,
            &mut spent,
            policy,
            &custodian_pk,
            &sovereigns,
            &community_issuers,
            &env_no_basin,
            inputs,
            &metrics,
        )
        .expect("seals with basin_unverified=true");
        assert_eq!(
            step(&state_no_basin),
            Ok(Regime::Quarantine {
                missing: MissingSlot::T7
            })
        );

        // 3. Replaying same ucan_cid fails immediately without advancing delegation_seq.
        let cert3 = make_cert(&sov, &trn, custodian_pk, 3, 100, 600);
        let env_replay = VerifiedControlEnvelope {
            cert: &cert3,
            ucan_cid: [0xA2; 32],
            ..env_no_basin
        };
        assert!(matches!(
            VerifiedStateBuilder::seal_verified_state(
                &ledger, &mut spent, policy, &custodian_pk, &sovereigns, &community_issuers, &env_replay, inputs, &metrics
            ),
            Err(HostError::OcapDenied(_))
        ));
        assert_eq!(ledger.delegation_seq(&custodian_pk).expect("seq unchanged"), 2);

        // 4. Forged Ed25519 basin receipt signature must fail BEFORE touching BASIN_RECEIPTS.
        let mut basin_input = BasinAttestationInput {
            receipt_id: [0xB1; 32],
            step_seq: 1,
            issuer_pk: receiver.verifying_key().to_bytes(),
            fpic_granted: true,
            delta_status_zero: true,
            envelope_digest: env_digest,
            valid_ts: 90,
            tx_ts: 100,
            expires_at_ts: 500,
            theta_basin_millionths: 500_000,
            issuer_sig: [0x01; 64],
        };
        assert!(matches!(
            VerifiedStateBuilder::verify_and_record_basin_receipt(
                &ledger,
                &custodian_pk,
                &community_issuers,
                &basin_input,
            ),
            Err(HostError::MalformedSignature)
        ));
        assert!(!ledger.is_basin_attested(&env_digest, 100).expect("not recorded"));

        // 4b. Unregistered puppet key (even with valid self-consistent Ed25519 sig) is rejected!
        let puppet = SigningKey::from_bytes(&[0x55; 32]);
        let mut puppet_basin = BasinAttestationInput {
            receipt_id: [0xB9; 32],
            issuer_pk: puppet.verifying_key().to_bytes(),
            issuer_sig: [0; 64],
            ..basin_input
        };
        puppet_basin.issuer_sig = puppet
            .sign(&canonical_basin_signing_payload(&custodian_pk, &puppet_basin))
            .to_bytes();
        assert!(matches!(
            VerifiedStateBuilder::verify_and_record_basin_receipt(
                &ledger,
                &custodian_pk,
                &community_issuers,
                &puppet_basin,
            ),
            Err(HostError::OcapDenied(_))
        ));

        // 5. Decision-time receipt checks at `env.now_secs` (never archive `env.tx_ts`):
        let basin_payload = canonical_basin_signing_payload(&custodian_pk, &basin_input);
        basin_input.issuer_sig = receiver.sign(&basin_payload).to_bytes();
        VerifiedStateBuilder::verify_and_record_basin_receipt(
            &ledger,
            &custodian_pk,
            &community_issuers,
            &basin_input,
        )
        .expect("record verified basin receipt");

        let env_future_tx = VerifiedControlEnvelope {
            cert: &cert3,
            ucan_cid: [0xA4; 32],
            valid_ts: 90,
            tx_ts: 160,
            now_secs: 150,
            ..env_no_basin
        };
        assert!(matches!(
            VerifiedStateBuilder::seal_verified_state(
                &ledger,
                &mut spent,
                policy,
                &custodian_pk,
                &sovereigns,
                &community_issuers,
                &env_future_tx,
                inputs,
                &metrics,
            ),
            Err(HostError::OcapDenied(_))
        ));
        assert!(!spent.is_spent(&[0xA4; 32]));

        let cert_early = make_cert(&sov, &trn, custodian_pk, 4, 90, 600);
        let sig_early = sign_u(&trn, &custodian_pk, &[0xA5; 32], 90, 95, u_bytes);
        let env_before_receipt = VerifiedControlEnvelope {
            cert: &cert_early,
            control_sig: &sig_early,
            ucan_cid: [0xA5; 32],
            valid_ts: 90,
            tx_ts: 95,
            now_secs: 95,
            ..env_no_basin
        };
        let (state_before, _) = VerifiedStateBuilder::seal_verified_state(
            &ledger,
            &mut spent,
            policy,
            &custodian_pk,
            &sovereigns,
            &community_issuers,
            &env_before_receipt,
            inputs,
            &metrics,
        )
        .expect("seals with basin_unverified=true before receipt tx_ts");
        assert_eq!(
            step(&state_before),
            Ok(Regime::Quarantine {
                missing: MissingSlot::T7
            })
        );

        let cert_timely = make_cert(&sov, &trn, custodian_pk, 5, 100, 600);
        let sig_timely = sign_u(&trn, &custodian_pk, &[0xA6; 32], 90, 95, u_bytes);
        let env_older_commit_timely = VerifiedControlEnvelope {
            cert: &cert_timely,
            control_sig: &sig_timely,
            ucan_cid: [0xA6; 32],
            valid_ts: 90,
            tx_ts: 95,
            now_secs: 150,
            ..env_no_basin
        };
        let (state_timely, _) = VerifiedStateBuilder::seal_verified_state(
            &ledger,
            &mut spent,
            policy,
            &custodian_pk,
            &sovereigns,
            &community_issuers,
            &env_older_commit_timely,
            inputs,
            &metrics,
        )
        .expect("timely decision after active receipt succeeds even for older envelope commit");
        assert_eq!(step(&state_timely), Ok(Regime::BufferedAction));

        let cert_exp = make_cert(&sov, &trn, custodian_pk, 6, 400, 600);
        let sig_exp = sign_u(&trn, &custodian_pk, &[0xA7; 32], 100, 100, u_bytes);
        let env_expired = VerifiedControlEnvelope {
            cert: &cert_exp,
            control_sig: &sig_exp,
            ucan_cid: [0xA7; 32],
            valid_ts: 100,
            tx_ts: 100,
            now_secs: 500,
            ..env_no_basin
        };
        let (state_expired, _) = VerifiedStateBuilder::seal_verified_state(
            &ledger,
            &mut spent,
            policy,
            &custodian_pk,
            &sovereigns,
            &community_issuers,
            &env_expired,
            inputs,
            &metrics,
        )
        .expect("expired receipt at live decision time forces basin_unverified=true");
        assert_eq!(
            step(&state_expired),
            Ok(Regime::Quarantine {
                missing: MissingSlot::T7
            })
        );

        let cert4 = make_cert(&sov, &trn, custodian_pk, 7, 100, 600);
        let sig_ok = sign_u(&trn, &custodian_pk, &[0xA3; 32], 100, 100, u_bytes);
        let env_ok = VerifiedControlEnvelope {
            cert: &cert4,
            control_sig: &sig_ok,
            ucan_cid: [0xA3; 32],
            ..env_no_basin
        };
        let (state_ok, _) = VerifiedStateBuilder::seal_verified_state(
            &ledger,
            &mut spent,
            policy,
            &custodian_pk,
            &sovereigns,
            &community_issuers,
            &env_ok,
            inputs,
            &metrics,
        )
        .expect("seals with verified basin");
        assert_eq!(step(&state_ok), Ok(Regime::BufferedAction));

        // 5b. Tampered valid_ts/tx_ts or swapped ucan_cid must fail control_sig verification!
        let cert_swap = make_cert(&sov, &trn, custodian_pk, 8, 100, 600);
        let env_swapped_ts = VerifiedControlEnvelope {
            cert: &cert_swap,
            control_sig: &sig_ok,
            ucan_cid: [0xA3; 32],
            valid_ts: 90,
            tx_ts: 100,
            ..env_ok
        };
        assert!(VerifiedStateBuilder::seal_verified_state(
            &ledger,
            &mut spent,
            policy,
            &custodian_pk,
            &sovereigns,
            &community_issuers,
            &env_swapped_ts,
            inputs,
            &metrics,
        )
        .is_err());
        let env_swapped_cid = VerifiedControlEnvelope {
            cert: &cert_swap,
            control_sig: &sig_ok,
            ucan_cid: [0xAD; 32],
            ..env_ok
        };
        assert!(matches!(
            VerifiedStateBuilder::seal_verified_state(
                &ledger,
                &mut spent,
                policy,
                &custodian_pk,
                &sovereigns,
                &community_issuers,
                &env_swapped_cid,
                inputs,
                &metrics,
            ),
            Err(HostError::MalformedSignature)
        ));
        assert_eq!(ledger.delegation_seq(&custodian_pk).expect("seq unchanged"), 7);

        // 6. Identity binding:
        let env_mismatch = VerifiedControlEnvelope {
            cert: &cert4,
            ucan_cid: [0xA8; 32],
            envelope_digest: [0x99; 32],
            ..env_no_basin
        };
        assert!(matches!(
            VerifiedStateBuilder::seal_verified_state(
                &ledger,
                &mut spent,
                policy,
                &custodian_pk,
                &sovereigns,
                &community_issuers,
                &env_mismatch,
                inputs,
                &metrics,
            ),
            Err(HostError::OcapDenied(_))
        ));
        assert!(!spent.is_spent(&[0xA8; 32]));

        let other_u_bytes = b"{\"step\":2,\"l\":200,\"u\":400}";
        let other_digest = canonical_envelope_digest(other_u_bytes).expect("other digest");
        let mut other_basin = BasinAttestationInput {
            receipt_id: [0xB2; 32],
            step_seq: 2,
            issuer_pk: receiver.verifying_key().to_bytes(),
            fpic_granted: true,
            delta_status_zero: true,
            envelope_digest: other_digest,
            valid_ts: 90,
            tx_ts: 100,
            expires_at_ts: 500,
            theta_basin_millionths: -1,
            issuer_sig: [0; 64],
        };
        let other_payload = canonical_basin_signing_payload(&custodian_pk, &other_basin);
        other_basin.issuer_sig = receiver.sign(&other_payload).to_bytes();
        VerifiedStateBuilder::verify_and_record_basin_receipt(
            &ledger,
            &custodian_pk,
            &community_issuers,
            &other_basin,
        )
        .expect("record other envelope basin receipt");

        let cert5 = make_cert(&sov, &trn, custodian_pk, 8, 100, 600);
        let other_sig = sign_u(&trn, &custodian_pk, &[0xA8; 32], 100, 100, other_u_bytes);
        let env_wrong_basin_step = VerifiedControlEnvelope {
            cert: &cert5,
            control_sig: &other_sig,
            canonical_u_bytes: other_u_bytes,
            ucan_cid: [0xA8; 32],
            envelope_digest: env_digest,
            valid_ts: 100,
            tx_ts: 100,
            now_secs: 150,
        };
        assert!(matches!(
            VerifiedStateBuilder::seal_verified_state(
                &ledger,
                &mut spent,
                policy,
                &custodian_pk,
                &sovereigns,
                &community_issuers,
                &env_wrong_basin_step,
                inputs,
                &metrics,
            ),
            Err(HostError::OcapDenied(_))
        ));

        let unattested_u = b"{\"step\":3,\"l\":200,\"u\":400}";
        let unattested_digest = canonical_envelope_digest(unattested_u).expect("unattested digest");
        let unattested_sig = sign_u(&trn, &custodian_pk, &[0xA8; 32], 100, 100, unattested_u);
        let env_other_receipt_only = VerifiedControlEnvelope {
            cert: &cert5,
            control_sig: &unattested_sig,
            canonical_u_bytes: unattested_u,
            ucan_cid: [0xA8; 32],
            envelope_digest: unattested_digest,
            valid_ts: 100,
            tx_ts: 100,
            now_secs: 150,
        };
        let (state_wrong_receipt, _) = VerifiedStateBuilder::seal_verified_state(
            &ledger,
            &mut spent,
            policy,
            &custodian_pk,
            &sovereigns,
            &community_issuers,
            &env_other_receipt_only,
            inputs,
            &metrics,
        )
        .expect("seals with basin_unverified=true when receipt is for another envelope");
        assert_eq!(
            step(&state_wrong_receipt),
            Ok(Regime::Quarantine {
                missing: MissingSlot::T7
            })
        );

        let _ = std::fs::remove_dir_all(&dir);
    }

    #[test]
    fn reversibility_attestation_blocks_caller_self_certification_and_gates_straddle_probe() {
        let mut dir = std::env::temp_dir();
        dir.push(format!("stoch_host_rev_attest_{}", std::process::id()));
        let _ = std::fs::remove_dir_all(&dir);
        let ledger = CustodyLedger::open_with_key(&dir, [0x4D; 32]).expect("open ledger");
        let mut spent = SpentCapabilities::new();
        let metrics = LockFreeMetrics::new();
        let policy = OcapPolicyConfig::default_calibrated();

        let sov = SigningKey::from_bytes(&[0x51; 32]);
        let trn = SigningKey::from_bytes(&[0x52; 32]);
        let cust = SigningKey::from_bytes(&[0x53; 32]);
        let comm = SigningKey::from_bytes(&[0x54; 32]);
        let ver = SigningKey::from_bytes(&[0x55; 32]);

        let sovereigns: BTreeSet<[u8; 32]> = std::iter::once(sov.verifying_key().to_bytes()).collect();
        let community_issuers: BTreeSet<[u8; 32]> =
            std::iter::once(comm.verifying_key().to_bytes()).collect();
        let verifiers: BTreeSet<[u8; 32]> =
            std::iter::once(ver.verifying_key().to_bytes()).collect();
        let custodian_pk = cust.verifying_key().to_bytes();

        let u_bytes = b"{\"step\":99,\"straddle\":true}";
        let env_digest = canonical_envelope_digest(u_bytes).expect("digest");
        let mut basin = BasinAttestationInput {
            receipt_id: [0x99; 32],
            step_seq: 1,
            issuer_pk: comm.verifying_key().to_bytes(),
            fpic_granted: true,
            delta_status_zero: true,
            envelope_digest: env_digest,
            valid_ts: 90,
            tx_ts: 100,
            expires_at_ts: 500,
            theta_basin_millionths: 500_000,
            issuer_sig: [0; 64],
        };
        basin.issuer_sig = comm
            .sign(&canonical_basin_signing_payload(&custodian_pk, &basin))
            .to_bytes();
        VerifiedStateBuilder::verify_and_record_basin_receipt(
            &ledger,
            &custodian_pk,
            &community_issuers,
            &basin,
        )
        .expect("basin");

        let straddle_inputs = StateInputs {
            bounds: Bounds::new(300_000, 700_000, 100_000, 0),
            capacity: Capacity::new(500_000, 50_000, 1_000_000),
            guards: Guards::new(stoch_core::Instrument::Sealed(SevenReadings::new([100_000; 7]))),
            params: Params::new(
                100,
                50,
                true,
                false,
                false,
                false,
                Thresholds::new(500_000, 50_000),
            )
            .with_d_rev(true, true, true),
        };

        let cert1 = make_cert(&sov, &trn, custodian_pk, 1, 100, 600);
        let sig1 = sign_u(&trn, &custodian_pk, &[0xC1; 32], 100, 100, u_bytes);
        let env1 = VerifiedControlEnvelope {
            cert: &cert1,
            control_sig: &sig1,
            canonical_u_bytes: u_bytes,
            ucan_cid: [0xC1; 32],
            envelope_digest: env_digest,
            valid_ts: 100,
            tx_ts: 100,
            now_secs: 150,
        };
        // Unattested caller-supplied `externally_verified_reversible = true` MUST fail closed to false:
        let (state_unattested, _) = VerifiedStateBuilder::seal_verified_state_with_reversibility(
            &ledger,
            &mut spent,
            policy,
            &custodian_pk,
            &sovereigns,
            &community_issuers,
            &verifiers,
            &env1,
            straddle_inputs,
            None,
            &metrics,
        )
        .expect("seal unattested");
        assert_eq!(
            step(&state_unattested),
            Ok(Regime::AlgedonicHalt {
                cause: stoch_core::HaltCause::IrreversibleProbeRefused,
            })
        );

        // Sovereign self-attestation or forged signature is rejected BEFORE UCAN consumption:
        let sov_att = ReversibilityAttestation {
            verifier_pk: sov.verifying_key().to_bytes(),
            verifier_sig: sov
                .sign(&ReversibilityAttestation::signing_payload(
                    &custodian_pk,
                    &sov.verifying_key().to_bytes(),
                    &env_digest,
                    100,
                    100,
                ))
                .to_bytes(),
        };
        let cert2 = make_cert(&sov, &trn, custodian_pk, 2, 100, 600);
        let sig2 = sign_u(&trn, &custodian_pk, &[0xC2; 32], 100, 100, u_bytes);
        let env2 = VerifiedControlEnvelope {
            cert: &cert2,
            control_sig: &sig2,
            canonical_u_bytes: u_bytes,
            ucan_cid: [0xC2; 32],
            envelope_digest: env_digest,
            valid_ts: 100,
            tx_ts: 100,
            now_secs: 150,
        };
        assert!(matches!(
            VerifiedStateBuilder::seal_verified_state_with_reversibility(
                &ledger,
                &mut spent,
                policy,
                &custodian_pk,
                &sovereigns,
                &community_issuers,
                &verifiers,
                &env2,
                straddle_inputs,
                Some(&sov_att),
                &metrics,
            ),
            Err(HostError::LeaseViolation(_))
        ));
        assert!(!spent.is_spent(&[0xC2; 32]));

        // Valid external verifier attestation permits ReversibleFractionalProbe:
        let rev_msg = ReversibilityAttestation::signing_payload(
            &custodian_pk,
            &ver.verifying_key().to_bytes(),
            &env_digest,
            100,
            100,
        );
        let ver_att = ReversibilityAttestation {
            verifier_pk: ver.verifying_key().to_bytes(),
            verifier_sig: ver.sign(&rev_msg).to_bytes(),
        };
        let (state_attested, _) = VerifiedStateBuilder::seal_verified_state_with_reversibility(
            &ledger,
            &mut spent,
            policy,
            &custodian_pk,
            &sovereigns,
            &community_issuers,
            &verifiers,
            &env2,
            straddle_inputs,
            Some(&ver_att),
            &metrics,
        )
        .expect("seal attested");
        assert!(matches!(
            step(&state_attested),
            Ok(Regime::ReversibleFractionalProbe { .. })
        ));

        // R23 F4: A signed basin receipt with theta_basin_millionths == 0 (exhausted basin) MUST
        // NOT satisfy live basin attestation on seal_verified_state_with_reversibility!
        let zero_u = b"{\"step\":100,\"zero_basin\":true}";
        let zero_d = canonical_envelope_digest(zero_u).expect("zero digest");
        let mut zero_basin = BasinAttestationInput {
            receipt_id: [0x9A; 32],
            step_seq: 2,
            issuer_pk: comm.verifying_key().to_bytes(),
            fpic_granted: true,
            delta_status_zero: true,
            envelope_digest: zero_d,
            valid_ts: 90,
            tx_ts: 100,
            expires_at_ts: 500,
            theta_basin_millionths: 0,
            issuer_sig: [0; 64],
        };
        zero_basin.issuer_sig = comm
            .sign(&canonical_basin_signing_payload(&custodian_pk, &zero_basin))
            .to_bytes();
        VerifiedStateBuilder::verify_and_record_basin_receipt(
            &ledger,
            &custodian_pk,
            &community_issuers,
            &zero_basin,
        )
        .expect("zero basin records forensically");
        let zero_cert = make_cert(&sov, &trn, custodian_pk, 3, 100, 600);
        let zero_sig = sign_u(&trn, &custodian_pk, &[0xC3; 32], 100, 100, zero_u);
        let zero_env = VerifiedControlEnvelope {
            cert: &zero_cert,
            control_sig: &zero_sig,
            canonical_u_bytes: zero_u,
            ucan_cid: [0xC3; 32],
            envelope_digest: zero_d,
            valid_ts: 100,
            tx_ts: 100,
            now_secs: 150,
        };
        let zero_inputs = StateInputs {
            bounds: Bounds::new(300_000, 700_000, 100_000, 0),
            capacity: Capacity::new(500_000, 50_000, 1_000_000),
            guards: Guards::new(stoch_core::Instrument::Sealed(SevenReadings::new([100_000; 7]))),
            params: Params::new(
                100,
                50,
                true,
                false,
                false,
                false,
                Thresholds::new(500_000, 50_000),
            )
            .with_d_rev(true, true, true),
        };
        let zero_rev_msg = ReversibilityAttestation::signing_payload(
            &custodian_pk,
            &ver.verifying_key().to_bytes(),
            &zero_d,
            100,
            100,
        );
        let zero_att = ReversibilityAttestation {
            verifier_pk: ver.verifying_key().to_bytes(),
            verifier_sig: ver.sign(&zero_rev_msg).to_bytes(),
        };
        let (zero_state, _) = VerifiedStateBuilder::seal_verified_state_with_reversibility(
            &ledger,
            &mut spent,
            policy,
            &custodian_pk,
            &sovereigns,
            &community_issuers,
            &verifiers,
            &zero_env,
            zero_inputs,
            Some(&zero_att),
            &metrics,
        )
        .expect("seal zero basin");
        assert!(!ledger
            .is_basin_attested_by(&custodian_pk, &zero_d, 150, &community_issuers)
            .expect("check non-positive basin attestation"));
        assert!(matches!(
            step(&zero_state),
            Ok(Regime::Quarantine { .. })
        ));

        let _ = std::fs::remove_dir_all(&dir);
    }

    #[test]
    fn capability_mask_attenuation_enforced_without_custody_mutation() {
        struct PathGuard(std::path::PathBuf);
        impl Drop for PathGuard {
            fn drop(&mut self) {
                let _ = std::fs::remove_dir_all(&self.0);
                let _ = std::fs::remove_file(&self.0);
            }
        }
        let g = PathGuard(std::env::temp_dir().join(format!(
            "stoch_host_cap_mask_{}",
            std::process::id()
        )));
        let _ = std::fs::remove_dir_all(&g.0);
        let ledger = CustodyLedger::open_with_key(&g.0, [0x9B; 32]).expect("open");
        let metrics = LockFreeMetrics::new();
        let policy = OcapPolicyConfig::default_calibrated();
        let mut spent = SpentCapabilities::new();
        let sov = SigningKey::from_bytes(&[0x11; 32]);
        let trn = SigningKey::from_bytes(&[0x22; 32]);
        let cust = SigningKey::from_bytes(&[0x33; 32]);
        let comm = SigningKey::from_bytes(&[0x44; 32]);
        let cust_pk = cust.verifying_key().to_bytes();
        let sovereigns: BTreeSet<[u8; 32]> = std::iter::once(sov.verifying_key().to_bytes()).collect();
        let communities: BTreeSet<[u8; 32]> = std::iter::once(comm.verifying_key().to_bytes()).collect();
        let payload = b"{\"cap\":\"mask\"}";
        let digest = canonical_envelope_digest(payload).expect("digest");
        let mut basin = BasinAttestationInput {
            receipt_id: [0xA1; 32],
            step_seq: 1,
            issuer_pk: comm.verifying_key().to_bytes(),
            fpic_granted: true,
            delta_status_zero: true,
            envelope_digest: digest,
            valid_ts: 90,
            tx_ts: 100,
            expires_at_ts: 500,
            theta_basin_millionths: 500_000,
            issuer_sig: [0; 64],
        };
        basin.issuer_sig = comm
            .sign(&canonical_basin_signing_payload(&cust_pk, &basin))
            .to_bytes();
        VerifiedStateBuilder::verify_and_record_basin_receipt(
            &ledger,
            &cust_pk,
            &communities,
            &basin,
        )
        .expect("basin");

        let make_masked_cert = |mask: u8, seq: u64| {
            let mut cert = TransportDelegationCert {
                sovereign_pk: sov.verifying_key().to_bytes(),
                transport_pk: trn.verifying_key().to_bytes(),
                custodian_pk: cust_pk,
                capability_mask: mask,
                delegation_seq: seq,
                issued_at: 100,
                ttl_secs: 600,
                sovereign_sig: [0; 64],
                transport_pop_sig: [0; 64],
            };
            cert.sovereign_sig = sov.sign(&cert.canonical_payload()).to_bytes();
            cert.transport_pop_sig = trn.sign(&cert.pop_message()).to_bytes();
            cert
        };
        let state_inputs = || StateInputs {
            bounds: Bounds::new(300_000, 700_000, 100_000, 0),
            capacity: Capacity::new(500_000, 50_000, 1_000_000),
            guards: Guards::new(stoch_core::Instrument::Sealed(SevenReadings::new([900_000; 7]))),
            params: Params::new(100, 50, true, false, false, false, Thresholds::new(500_000, 50_000)),
        };
        let sentence = || {
            Sentence::new(
                ControlTape::Unattested,
                stoch_core::ContingencyTape::new(0),
                Bounds::new(300_000, 700_000, 100_000, 0),
                Capacity::new(500_000, 50_000, 1_000_000),
                stoch_core::Budget::new(100, 10),
                stoch_core::AxialReadings::new(
                    stoch_core::AxisReading::new(1, stoch_core::Score::Present(900_000)),
                    stoch_core::AxisReading::new(1, stoch_core::Score::Present(900_000)),
                    stoch_core::AxisReading::new(1, stoch_core::Score::Present(900_000)),
                ),
                stoch_core::Declared::none(),
                stoch_core::Assessment::new(500_000, 50_000),
            )
        };

        // Witness-only (1 << 1) must be rejected on seal_verified_state without mutating custody.
        let wit_cert = make_masked_cert(1 << 1, 1);
        let u1 = [0xE1; 32];
        let s1 = sign_u(&trn, &cust_pk, &u1, 100, 100, payload);
        let env1 = VerifiedControlEnvelope {
            cert: &wit_cert,
            control_sig: &s1,
            canonical_u_bytes: payload,
            ucan_cid: u1,
            envelope_digest: digest,
            valid_ts: 100,
            tx_ts: 100,
            now_secs: 150,
        };
        assert!(matches!(
            VerifiedStateBuilder::seal_verified_state(
                &ledger, &mut spent, policy, &cust_pk, &sovereigns, &communities, &env1, state_inputs(), &metrics
            ),
            Err(HostError::OcapDenied(_))
        ));
        assert_eq!(ledger.heads().expect("heads").control_total_sealed, 0);
        assert_eq!(ledger.delegation_seq(&wit_cert.sovereign_pk).expect("seq"), 0);
        assert!(!ledger.is_ucan_spent(&u1).expect("u1 unspent"));

        // Witness-only succeeds on seal_verified_transcript.
        assert!(VerifiedStateBuilder::seal_verified_transcript(
            &ledger, &mut spent, policy, &cust_pk, &sovereigns, &communities, &env1, sentence(), &metrics
        )
        .is_ok());

        // Vital-only (1 << 0) must be rejected on seal_verified_transcript without mutating custody.
        let vit_cert = make_masked_cert(1 << 0, 2);
        let u2 = [0xE2; 32];
        let s2 = sign_u(&trn, &cust_pk, &u2, 100, 100, payload);
        let env2 = VerifiedControlEnvelope {
            cert: &vit_cert,
            control_sig: &s2,
            canonical_u_bytes: payload,
            ucan_cid: u2,
            envelope_digest: digest,
            valid_ts: 100,
            tx_ts: 100,
            now_secs: 150,
        };
        assert!(matches!(
            VerifiedStateBuilder::seal_verified_transcript(
                &ledger, &mut spent, policy, &cust_pk, &sovereigns, &communities, &env2, sentence(), &metrics
            ),
            Err(HostError::OcapDenied(_))
        ));
        assert_eq!(ledger.heads().expect("heads").control_total_sealed, 1);
        assert_eq!(ledger.delegation_seq(&vit_cert.sovereign_pk).expect("seq"), 1);
        assert!(!ledger.is_ucan_spent(&u2).expect("u2 unspent"));

        // Vital-only succeeds on seal_verified_state.
        assert!(VerifiedStateBuilder::seal_verified_state(
            &ledger, &mut spent, policy, &cust_pk, &sovereigns, &communities, &env2, state_inputs(), &metrics
        )
        .is_ok());
    }
}
