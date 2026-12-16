//! Host-authenticated pre-seal bridge gating `ControlTape::Attested` (`Frente B`).
//!
//! Ensures no untrusted caller (such as a compromised TypeScript/OpenClaw plugin) can
//! forge `ControlTape::Attested` or bypass linear `SPENT_UCANS` / `BASIN_RECEIPTS` checks.

use ed25519_dalek::{Signature, VerifyingKey};
use stoch_core::{
    Bounds, Capacity, ControlTape, Guards, Params, Sentence, State, Transcript,
};
use stoch_crdt::SpentCapabilities;
use stoch_custody::{
    canonical_basin_signing_payload, BasinAttestationInput, BasinAttestationRecord, CustodyLedger,
};

use crate::config::OcapPolicyConfig;
use crate::metrics::LockFreeMetrics;
use crate::ocap::TransportDelegationCert;
use crate::HostError;

/// Domain-separation prefix for signing canonical `u_t` control-tape payloads (`21` bytes).
pub const DOMAIN_CONTROL_TAPE_V1: &[u8] = b"STOCH_CONTROL_TAPE_V1";

/// Pre-seal authenticated inputs required to promote a control tape to `ControlTape::Attested`.
pub struct VerifiedControlEnvelope<'a> {
    /// Ephemeral Level-2 transport delegation certificate bound to the sender's sovereign key.
    pub cert: &'a TransportDelegationCert,
    /// Ed25519 signature by `cert.transport_pk` over `DOMAIN_CONTROL_TAPE_V1 || canonical_u_bytes`.
    pub control_sig: &'a [u8; 64],
    /// Canonical byte serialization of `u_t` committed into `CONTROL_TAPE`.
    pub canonical_u_bytes: &'a [u8],
    /// Single-use 32-byte linear capability identifier (`SPENT_UCANS` + `SpentCapabilities`).
    pub ucan_cid: [u8; 32],
    /// Digest binding external `BASIN_RECEIPTS` (`G_basin(t)`) to this envelope.
    pub envelope_digest: [u8; 32],
    /// Bitemporal event validity timestamp (`valid_ts <= tx_ts`).
    pub valid_ts: u64,
    /// Archive commitment timestamp.
    pub tx_ts: u64,
    /// Host wall-clock timestamp in seconds for delegation TTL check.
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

/// Host builder that verifies OCap delegation, Ed25519 control signature, UCAN linear
/// consumption, bitemporal custody commit, and `BASIN_RECEIPTS` before sealing core types.
pub struct VerifiedStateBuilder;

impl VerifiedStateBuilder {
    fn verify_and_commit_envelope(
        ledger: &CustodyLedger,
        spent_caps: &mut SpentCapabilities,
        policy: OcapPolicyConfig,
        env: &VerifiedControlEnvelope<'_>,
        metrics: &LockFreeMetrics,
    ) -> Result<([u8; 32], bool), HostError> {
        if env.canonical_u_bytes.is_empty() {
            return Err(HostError::OcapDenied("empty control-tape payload rejected"));
        }
        if spent_caps.is_spent(&env.ucan_cid) {
            return Err(HostError::OcapDenied(
                "linear capability already spent in CRDT set",
            ));
        }
        env.cert.verify_and_activate_with_policy(
            env.now_secs,
            policy,
            ledger,
            metrics,
        )?;

        let transport_vk = VerifyingKey::from_bytes(&env.cert.transport_pk)
            .map_err(|_| HostError::MalformedSignature)?;
        let sig = Signature::from_bytes(env.control_sig);
        let mut msg = Vec::with_capacity(DOMAIN_CONTROL_TAPE_V1.len() + env.canonical_u_bytes.len());
        msg.extend_from_slice(DOMAIN_CONTROL_TAPE_V1);
        msg.extend_from_slice(env.canonical_u_bytes);
        transport_vk
            .verify_strict(&msg, &sig)
            .map_err(|_| HostError::MalformedSignature)?;

        ledger.consume_ucan(&env.ucan_cid)?;
        let _fresh = spent_caps.consume(env.ucan_cid);
        let tape_rec = ledger.append_control(env.valid_ts, env.tx_ts, env.canonical_u_bytes)?;
        let basin_attested = ledger.is_basin_attested(&env.envelope_digest, env.tx_ts)?;
        Ok((tape_rec.seal_hash, basin_attested))
    }

    /// Verifies `env` and seals a [`stoch_core::State`] with [`ControlTape::Attested`],
    /// forcing `inputs.params.basin_unverified = true` whenever `BASIN_RECEIPTS` lacks an active receipt.
    pub fn seal_verified_state(
        ledger: &CustodyLedger,
        spent_caps: &mut SpentCapabilities,
        policy: OcapPolicyConfig,
        env: &VerifiedControlEnvelope<'_>,
        mut inputs: StateInputs,
        metrics: &LockFreeMetrics,
    ) -> Result<(State, [u8; 32]), HostError> {
        let (seal_hash, basin_attested) =
            Self::verify_and_commit_envelope(ledger, spent_caps, policy, env, metrics)?;
        inputs.params.basin_unverified = inputs.params.basin_unverified || !basin_attested;
        let state = State::seal(
            ControlTape::Attested,
            inputs.bounds,
            inputs.capacity,
            inputs.guards,
            inputs.params,
        )?;
        Ok((state, seal_hash))
    }

    /// Verifies `env` and seals a [`stoch_core::Transcript`] with [`ControlTape::Attested`].
    pub fn seal_verified_transcript(
        ledger: &CustodyLedger,
        spent_caps: &mut SpentCapabilities,
        policy: OcapPolicyConfig,
        env: &VerifiedControlEnvelope<'_>,
        mut sentence: Sentence,
        metrics: &LockFreeMetrics,
    ) -> Result<(Transcript, [u8; 32]), HostError> {
        let (seal_hash, _basin_attested) =
            Self::verify_and_commit_envelope(ledger, spent_caps, policy, env, metrics)?;
        sentence.tape = ControlTape::Attested;
        let tx = Transcript::seal(sentence)?;
        Ok((tx, seal_hash))
    }

    /// Cryptographically verifies an external reception-basin non-export attestation (`issuer_sig`
    /// over the 168-byte [`canonical_basin_signing_payload`]) before recording it into [`BASIN_RECEIPTS`].
    pub fn verify_and_record_basin_receipt(
        ledger: &CustodyLedger,
        custodian_pk: &[u8; 32],
        input: &BasinAttestationInput,
    ) -> Result<BasinAttestationRecord, HostError> {
        let issuer_vk = VerifyingKey::from_bytes(&input.issuer_pk)
            .map_err(|_| HostError::MalformedSignature)?;
        let preimage = canonical_basin_signing_payload(input);
        let sig = Signature::from_bytes(&input.issuer_sig);
        issuer_vk
            .verify_strict(&preimage, &sig)
            .map_err(|_| HostError::MalformedSignature)?;
        Ok(ledger.record_basin_attestation(custodian_pk, input)?)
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
        delegation_seq: u64,
        issued_at: u64,
        ttl_secs: u64,
    ) -> TransportDelegationCert {
        let mut cert = TransportDelegationCert {
            sovereign_pk: sov.verifying_key().to_bytes(),
            transport_pk: trn.verifying_key().to_bytes(),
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

    fn sign_u(trn: &SigningKey, u_bytes: &[u8]) -> [u8; 64] {
        let mut msg = Vec::with_capacity(DOMAIN_CONTROL_TAPE_V1.len() + u_bytes.len());
        msg.extend_from_slice(DOMAIN_CONTROL_TAPE_V1);
        msg.extend_from_slice(u_bytes);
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
        let u_bytes = b"{\"step\":1,\"l\":200,\"u\":400}";
        let env_digest = [0x99; 32];

        let inputs = StateInputs {
            bounds: Bounds::new(200, 400, 1000, 0),
            capacity: Capacity::new(120, 0, 1000),
            guards: Guards::new(stoch_core::Instrument::Sealed(SevenReadings::new([SCALE; 7]))),
            params: Params::new(100, 10, true, false, false, false, Thresholds::new(100_000, 50_000)),
        };

        // 1. Forged signature must fail before consuming UCAN or sealing State.
        let cert1 = make_cert(&sov, &trn, 1, 100, 600);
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
                &ledger, &mut spent, policy, &env_bad, inputs, &metrics
            ),
            Err(HostError::MalformedSignature)
        ));
        assert!(!spent.is_spent(&[0xA1; 32]));

        // 2. Valid signature WITHOUT BASIN_RECEIPTS forces Quarantine(T7) on step().
        let cert2 = make_cert(&sov, &trn, 2, 100, 600);
        let good_sig = sign_u(&trn, u_bytes);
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

        // 3. Replaying same ucan_cid fails immediately.
        let cert3 = make_cert(&sov, &trn, 3, 100, 600);
        let env_replay = VerifiedControlEnvelope {
            cert: &cert3,
            ucan_cid: [0xA2; 32],
            ..env_no_basin
        };
        assert!(matches!(
            VerifiedStateBuilder::seal_verified_state(
                &ledger, &mut spent, policy, &env_replay, inputs, &metrics
            ),
            Err(HostError::OcapDenied(_))
        ));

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
            theta_basin_millionths: -1,
            issuer_sig: [0x01; 64],
        };
        assert!(matches!(
            VerifiedStateBuilder::verify_and_record_basin_receipt(
                &ledger,
                &sov.verifying_key().to_bytes(),
                &basin_input,
            ),
            Err(HostError::MalformedSignature)
        ));
        assert!(!ledger.is_basin_attested(&env_digest, 100).expect("not recorded"));

        // 5. With valid signed BASIN_RECEIPTS attestation, state steps to BufferedAction.
        let basin_payload = canonical_basin_signing_payload(&basin_input);
        basin_input.issuer_sig = receiver.sign(&basin_payload).to_bytes();
        VerifiedStateBuilder::verify_and_record_basin_receipt(
            &ledger,
            &sov.verifying_key().to_bytes(),
            &basin_input,
        )
        .expect("record verified basin receipt");
        let env_ok = VerifiedControlEnvelope {
            cert: &cert3,
            ucan_cid: [0xA3; 32],
            ..env_no_basin
        };
        let (state_ok, _) = VerifiedStateBuilder::seal_verified_state(
            &ledger, &mut spent, policy, &env_ok, inputs, &metrics,
        )
        .expect("seals with verified basin");
        assert_eq!(step(&state_ok), Ok(Regime::BufferedAction));

        let _ = std::fs::remove_dir_all(&dir);
    }
}
