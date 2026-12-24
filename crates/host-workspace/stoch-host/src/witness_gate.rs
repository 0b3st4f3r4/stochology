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

/// Domain-separation prefix for quorum-signed witness rehabilitation state persistence.
pub const DOMAIN_REHAB_UPSERT_V1: &[u8] = b"stoch-host/rehab-upsert/v1";

fn encode_exile_phase(phase: ExilePhase) -> u8 {
    match phase {
        ExilePhase::Quarantined => 0,
        ExilePhase::Canary => 1,
        ExilePhase::Pharmacovigilance => 2,
        ExilePhase::Active => 3,
    }
}

/// Canonical domain-separated signing payload authorizing daemon rehabilitation lattice persistence
/// against `group_vk` (`custodian_pk || subject_id || generation || phase_tag || now_secs`).
#[must_use]
pub fn rehab_update_signing_payload(
    custodian_pk: &[u8; 32],
    subject_id: &[u8; 32],
    generation: u64,
    phase: ExilePhase,
    now_secs: u64,
) -> Vec<u8> {
    let mut msg = Vec::with_capacity(DOMAIN_REHAB_UPSERT_V1.len() + 81);
    msg.extend_from_slice(DOMAIN_REHAB_UPSERT_V1);
    msg.extend_from_slice(custodian_pk);
    msg.extend_from_slice(subject_id);
    msg.extend_from_slice(&generation.to_le_bytes());
    msg.push(encode_exile_phase(phase));
    msg.extend_from_slice(&now_secs.to_le_bytes());
    msg
}

/// Strictly verifies a quorum Ed25519 signature (`group_vk`) over [`rehab_update_signing_payload`].
pub fn verify_rehab_update_signature(
    group_vk: &[u8; 32],
    custodian_pk: &[u8; 32],
    subject_id: &[u8; 32],
    generation: u64,
    phase: ExilePhase,
    now_secs: u64,
    quorum_sig: &[u8; 64],
) -> Result<(), HostError> {
    let vk = VerifyingKey::from_bytes(group_vk).map_err(|_| HostError::MalformedSignature)?;
    let msg = rehab_update_signing_payload(custodian_pk, subject_id, generation, phase, now_secs);
    vk.verify_strict(&msg, &Signature::from_bytes(quorum_sig))
        .map_err(|_| HostError::MalformedSignature)
}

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
    reconcile_verified_witnesses_guarded(
        subject,
        epoch,
        max_byzantine,
        envelopes,
        rehab_registry,
        custody_epoch,
        None,
    )
}

/// Extends [`reconcile_verified_witnesses`] by forcing `ExilePhase::Quarantined` (zero witness
/// weight) for any witness issuer currently under stand-down, `S3*` audit, or probation in an
/// optional [`crate::governance::PartitionDutyCycleGuard`] (`F6(a)`), evaluated against explicit
/// host-clock `guard_now_secs` (`F1`).
pub fn reconcile_verified_witnesses_guarded(
    subject: &[u8; 32],
    epoch: u64,
    max_byzantine: usize,
    envelopes: &[AuthenticatedWitnessEnvelope],
    rehab_registry: &BTreeMap<[u8; 32], RehabLattice>,
    custody_epoch: u64,
    partition_guard: Option<(&crate::governance::PartitionDutyCycleGuard, u64)>,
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

        let mut phase = rehab_registry
            .get(&env.witness.issuer)
            .map_or(ExilePhase::Quarantined, RehabLattice::phase);
        if partition_guard.is_some_and(|(g, guard_now_secs)| {
            g.status(&env.witness.issuer, guard_now_secs)
                .witness_weight_zero
        }) {
            phase = ExilePhase::Quarantined;
        }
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

        // 6. PartitionDutyCycleGuard stand-down zeroes witness weight even for Active rehab peers.
        let cust_sk = SigningKey::from_bytes(&[0xC1; 32]);
        let corr_sk = SigningKey::from_bytes(&[0xC2; 32]);
        let s3_sk = SigningKey::from_bytes(&[0xC3; 32]);
        let w1_pk = sk1.verifying_key().to_bytes();
        let w2_pk = sk2.verifying_key().to_bytes();
        let mut attested_groups = std::collections::BTreeSet::new();
        attested_groups.insert(w1_pk);
        attested_groups.insert(w2_pk);
        let mut dir = std::env::temp_dir();
        dir.push(format!("stoch_host_wgate_part_{}", std::process::id()));
        let _ = std::fs::remove_dir_all(&dir);
        let ledger = stoch_custody::CustodyLedger::open_with_key(&dir, [0x71; 32]).expect("open");
        let p_msg = crate::governance::PartitionDutyCycleGuard::policy_message(
            &cust_sk.verifying_key().to_bytes(),
            &corr_sk.verifying_key().to_bytes(),
            &s3_sk.verifying_key().to_bytes(),
            10,
            40,
            15,
            3,
            5,
            &attested_groups,
        );
        let mut guard = crate::governance::PartitionDutyCycleGuard::from_ledger(
            10,
            40,
            15,
            3,
            5,
            cust_sk.verifying_key().to_bytes(),
            corr_sk.verifying_key().to_bytes(),
            s3_sk.verifying_key().to_bytes(),
            attested_groups,
            &corr_sk.sign(&p_msg).to_bytes(),
            &ledger,
        )
        .expect("guard");
        let st = guard
            .record_uncorroborated_partition(w1_pk, 11, &ledger, 5)
            .expect("trip standdown");
        assert!(st.witness_weight_zero);
        let guarded = reconcile_verified_witnesses_guarded(
            &subject,
            5,
            1,
            &[e1, e2, e3],
            &registry,
            5,
            Some((&guard, 5)),
        )
        .expect("audited");
        assert!(matches!(guarded.outcome, Err(CrdtError::QuorumViolation(_))));
        assert_eq!(guarded.discards.len(), 1);

        // R21 F1: When guard uses host_now (UNIX seconds ~1.79e9) while custody_epoch=0, clearing
        // S3* after probation elapses restores witness weight rather than permanent quarantine!
        let mut dir2 = std::env::temp_dir();
        dir2.push(format!("stoch_host_wit_f1_{}", std::process::id()));
        let _ = std::fs::remove_dir_all(&dir2);
        let ledger2 = stoch_custody::CustodyLedger::open_with_key(&dir2, [0x72; 32]).expect("open2");
        let base_ts = 1_797_000_000_u64;
        let w3_pk = sk3.verifying_key().to_bytes();
        let attested2: std::collections::BTreeSet<[u8; 32]> = [w1_pk, w2_pk, w3_pk].into_iter().collect();
        let p_msg2 = crate::governance::PartitionDutyCycleGuard::policy_message(
            &cust_sk.verifying_key().to_bytes(),
            &corr_sk.verifying_key().to_bytes(),
            &s3_sk.verifying_key().to_bytes(),
            10,
            40,
            15,
            3,
            5,
            &attested2,
        );
        let mut g2 = crate::governance::PartitionDutyCycleGuard::from_ledger(
            10,
            40,
            15,
            3,
            5,
            cust_sk.verifying_key().to_bytes(),
            corr_sk.verifying_key().to_bytes(),
            s3_sk.verifying_key().to_bytes(),
            attested2,
            &corr_sk.sign(&p_msg2).to_bytes(),
            &ledger2,
        )
        .expect("g2");
        let st2 = g2
            .record_uncorroborated_partition(w1_pk, 11, &ledger2, base_ts)
            .expect("trip2");
        let dig2 = [0xD2; 32];
        let corr_sig2 = corr_sk
            .sign(&g2.reconciliation_message(&w1_pk, st2.stand_down_seq, &dig2, base_ts + 1))
            .to_bytes();
        g2.clear_with_corroborated_reconciliation(w1_pk, &dig2, base_ts + 1, &corr_sig2, &ledger2)
            .expect("corr2");
        let s3_sig2 = s3_sk
            .sign(&g2.s3_star_clearance_message(&w1_pk, st2.stand_down_seq, &dig2, base_ts + 10))
            .to_bytes();
        g2.clear_s3_star_audit(w1_pk, &dig2, base_ts + 10, &s3_sig2, &ledger2)
            .expect("s3_2");
        let s0 = make_w(&sk1, 0, 800_000);
        let s0_2 = make_w(&sk2, 0, 820_000);
        let s0_3 = make_w(&sk3, 0, 840_000);
        let restored = reconcile_verified_witnesses_guarded(
            &subject,
            0,
            1,
            &[
                sign_witness(&sk1, &s0),
                sign_witness(&sk2, &s0_2),
                sign_witness(&sk3, &s0_3),
            ],
            &registry,
            0,
            Some((&g2, base_ts + 10)),
        )
        .expect("restored");
        assert!(matches!(
            restored.outcome,
            Ok(stoch_crdt::WitnessOutcome::Consistent { .. })
        ));
        assert!(restored.discards.is_empty());
        let _ = std::fs::remove_dir_all(&dir);
        let _ = std::fs::remove_dir_all(&dir2);
    }
}
