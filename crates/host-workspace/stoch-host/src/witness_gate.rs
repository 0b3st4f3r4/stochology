//! Host cryptographic witness verification, authenticated `ExilePhase` lookup,
//! and custody-anchored `vigil_ticks` computation (`Frente D`).

use std::collections::BTreeMap;

use ed25519_dalek::{Signature, VerifyingKey};
use stoch_crdt::{
    cross_witness_reconcile_quorum_audited, ExilePhase, RehabLattice, SignedWitness,
    WitnessAuditReport, WITNESS_PAYLOAD_LEN,
};

use crate::HostError;

/// Domain-separation prefix for Ed25519 witness signatures (`16` bytes).
pub const DOMAIN_WITNESS_V1: &[u8] = b"STOCH_WITNESS_V1";

/// Cryptographically signed witness envelope verified before CRDT reconciliation.
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub struct AuthenticatedWitnessEnvelope {
    /// Underlying `stoch-crdt` witness claim.
    pub witness: SignedWitness,
    /// Ed25519 signature over `DOMAIN_WITNESS_V1 || witness.canonical_payload()` by `witness.issuer`.
    pub issuer_sig: [u8; 64],
}

/// Verifies every witness signature and epoch bound (`witness.epoch <= custody_epoch`),
/// derives each issuer's [`ExilePhase`] strictly from the local authenticated `rehab_registry`
/// (defaulting unregistered Sybils to [`ExilePhase::Quarantined`]), and runs
/// [`cross_witness_reconcile_quorum_audited`].
pub fn reconcile_verified_witnesses(
    subject: &[u8; 32],
    epoch: u64,
    max_byzantine: usize,
    envelopes: &[AuthenticatedWitnessEnvelope],
    rehab_registry: &BTreeMap<[u8; 32], RehabLattice>,
    custody_epoch: u64,
) -> Result<WitnessAuditReport, HostError> {
    let mut phases: Vec<ExilePhase> = Vec::with_capacity(envelopes.len());
    for env in envelopes {
        if env.witness.epoch > custody_epoch {
            return Err(HostError::OcapDenied(
                "witness receipt claims future epoch beyond custody_epoch",
            ));
        }
        let vk = VerifyingKey::from_bytes(&env.witness.issuer)
            .map_err(|_| HostError::MalformedSignature)?;
        let sig = Signature::from_bytes(&env.issuer_sig);
        let mut msg = [0_u8; 16 + WITNESS_PAYLOAD_LEN];
        msg[0..16].copy_from_slice(DOMAIN_WITNESS_V1);
        msg[16..].copy_from_slice(&env.witness.canonical_payload());
        vk.verify_strict(&msg, &sig)
            .map_err(|_| HostError::MalformedSignature)?;

        let phase = rehab_registry
            .get(&env.witness.issuer)
            .map_or(ExilePhase::Quarantined, RehabLattice::phase);
        phases.push(phase);
    }

    let pairs: Vec<(&SignedWitness, ExilePhase)> = envelopes
        .iter()
        .zip(phases.iter().copied())
        .map(|(env, phase)| (&env.witness, phase))
        .collect();

    Ok(cross_witness_reconcile_quorum_audited(
        subject,
        epoch,
        max_byzantine,
        &pairs,
    ))
}

/// Merges `incoming` into `target` strictly via [`RehabLattice::join_checked`],
/// rejecting cross-subject overwrites.
pub fn merge_rehab_checked(
    target: &mut RehabLattice,
    incoming: &RehabLattice,
) -> Result<(), HostError> {
    target.join_checked(incoming)?;
    Ok(())
}

/// Derives `vigil_ticks` deterministically from authenticated custody timestamps rather
/// than trusting caller-supplied counters.
pub fn compute_custody_vigil_ticks(
    now_tx_ts: u64,
    exile_start_tx_ts: u64,
) -> Result<u64, HostError> {
    if now_tx_ts < exile_start_tx_ts {
        return Err(HostError::OcapDenied(
            "custody now_tx_ts precedes exile_start_tx_ts",
        ));
    }
    Ok(now_tx_ts - exile_start_tx_ts)
}

#[cfg(test)]
mod tests {
    use super::*;
    use ed25519_dalek::{Signer, SigningKey};
    use stoch_crdt::{CrdtError, RehabPolicy, WitnessOutcome};

    fn sign_witness(sk: &SigningKey, w: &SignedWitness) -> AuthenticatedWitnessEnvelope {
        let mut msg = [0_u8; 16 + WITNESS_PAYLOAD_LEN];
        msg[0..16].copy_from_slice(DOMAIN_WITNESS_V1);
        msg[16..].copy_from_slice(&w.canonical_payload());
        AuthenticatedWitnessEnvelope {
            witness: *w,
            issuer_sig: sk.sign(&msg).to_bytes(),
        }
    }

    #[test]
    fn witness_gate_blocks_forged_sigs_future_epochs_sybils_and_cross_subject_merges() {
        let policy = RehabPolicy::new(1, 2, 10).expect("policy");
        let subject = [0xAA; 32];
        let sk1 = SigningKey::from_bytes(&[0x01; 32]);
        let sk2 = SigningKey::from_bytes(&[0x02; 32]);
        let sk3 = SigningKey::from_bytes(&[0x03; 32]);
        let sybil_sk = SigningKey::from_bytes(&[0x04; 32]);

        let mut registry = BTreeMap::new();
        for sk in [&sk1, &sk2, &sk3] {
            let id = sk.verifying_key().to_bytes();
            registry.insert(id, RehabLattice::new_active_for(id));
        }

        let make_w = |sk: &SigningKey, epoch: u64, cond: i64| SignedWitness {
            issuer: sk.verifying_key().to_bytes(),
            subject,
            epoch,
            conductance_millionths: cond,
            digest: [0x55; 32],
        };

        let e1 = sign_witness(&sk1, &make_w(&sk1, 5, 700_000));
        let e2 = sign_witness(&sk2, &make_w(&sk2, 5, 800_000));
        let e3 = sign_witness(&sk3, &make_w(&sk3, 5, 900_000));
        let e_sybil = sign_witness(&sybil_sk, &make_w(&sybil_sk, 5, 100_000));

        // 1. Valid quorum of 3 active witnesses + 1 unregistered Sybil (excluded by registry!).
        let report = reconcile_verified_witnesses(
            &subject,
            5,
            1,
            &[e1, e2, e3, e_sybil],
            &registry,
            5,
        )
        .expect("reconcile ok");
        assert_eq!(
            report.outcome,
            Ok(WitnessOutcome::Consistent {
                median_millionths: 800_000
            })
        );
        assert_eq!(report.discards.len(), 1);

        // 2. Future epoch beyond custody_epoch fails closed.
        let e_future = sign_witness(&sk1, &make_w(&sk1, 9, 700_000));
        assert!(matches!(
            reconcile_verified_witnesses(&subject, 9, 0, &[e_future], &registry, 5),
            Err(HostError::OcapDenied(_))
        ));

        // 3. Tampered signature fails closed.
        let mut e_tampered = e1;
        e_tampered.issuer_sig[0] ^= 0xFF;
        assert!(matches!(
            reconcile_verified_witnesses(&subject, 5, 0, &[e_tampered], &registry, 5),
            Err(HostError::MalformedSignature)
        ));

        // 4. merge_rehab_checked refuses mismatched subject_id.
        let mut r1 = RehabLattice::new_active_for(sk1.verifying_key().to_bytes());
        let r2 = RehabLattice::new_active_for(sk2.verifying_key().to_bytes());
        assert!(matches!(
            merge_rehab_checked(&mut r1, &r2),
            Err(HostError::Crdt(CrdtError::InvalidDomain(_)))
        ));

        // 5. Custody-derived vigil_ticks rejects clock reversal.
        assert_eq!(compute_custody_vigil_ticks(25, 10), Ok(15));
        assert!(matches!(
            compute_custody_vigil_ticks(9, 10),
            Err(HostError::OcapDenied(_))
        ));
        let _ = policy;
    }
}
