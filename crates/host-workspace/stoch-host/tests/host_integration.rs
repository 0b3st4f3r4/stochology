//! Integration tests for `stoch-host` (`P2-B1`): FROST RFC 9591 DKG + single-use nonces,
//! 512-bitflip & truncation checks, HyParView 2PC, ForkLocalLineage, OCap 113B PoP, HSM FFI
//! strict verification + concurrent TSan check, SolarWatchdogEngine, LockFreeMetrics,
//! Level1Cue <= 10 bits/s, EmergencyLease/Contestation/Allostasis, and Regime III-B independence.

use std::collections::BTreeMap;
use std::fs;
use std::path::PathBuf;
#[cfg(feature = "simulated-hsm-ffi")]
use std::sync::Arc;
use std::sync::atomic::{AtomicBool, AtomicU64, Ordering};
#[cfg(feature = "simulated-hsm-ffi")]
use std::thread;

use ed25519_dalek::{Signer, SigningKey, VerifyingKey};
use frost_ed25519::round2::SignatureShare;
use frost_ed25519::{Identifier, SigningPackage};
use rand_chacha::rand_core::SeedableRng;
use rand_chacha::ChaCha20Rng;
use stoch_core::{
    diagnose, Bounds, Capacity, ControlTape, Guards, HaltCause, Instrument, Params, Regime, Score,
    SevenReadings, State, StepReading, Thresholds, Trajectory, MAX_ABS, SCALE,
};
use stoch_custody::CustodyLedger;
use stoch_host::config::{HostConfig, OcapPolicyConfig};
use stoch_host::disclosure::{
    BindingAxisTag, CoddStatusTag, Level1Cue, Level2AuditDrilldown, RegimeTag,
};
use stoch_host::emergency::{AlgedonicHaltLatch, LocalEmergencyController};
use stoch_host::frost::{
    aggregate_with_independent_verification, run_dkg_3_rounds, verify_group_signature,
    CeremonyKey, SignedFraudProof, SigningOutcome, SingleUseNonceStore,
};
use stoch_host::governance::{
    AllostaticCareLedger, ContestationRecord, EmergencyLease, ForkLocalLineage,
    WaiverPerimeterLedger,
};
#[cfg(feature = "simulated-hsm-ffi")]
use stoch_host::hsm::HsmSigner;
use stoch_host::hsm::{HsmBackend, StrictHsmSigner};
use stoch_host::hyparview::HyParViewOverlay;
use stoch_host::metrics::LockFreeMetrics;
use stoch_host::ocap::{
    OcapFirewall, SandboxCapabilitySet, SandboxIntent, TransportDelegationCert,
    MAX_TRANSPORT_DELEG_TTL_SECS, TRANSPORT_DELEG_PAYLOAD_LEN,
};
use stoch_host::solar::{SolarReading, SolarState, SolarWatchdogConfig, SolarWatchdogEngine};
use stoch_host::{HostError, RetrospectiveAudit};
use stoch_math::{CoddValue, UNIT};

static TEST_SEQ: AtomicU64 = AtomicU64::new(0);

struct TempDb {
    dir: PathBuf,
    path: PathBuf,
}

impl TempDb {
    fn new(tag: &str) -> Self {
        let id = TEST_SEQ.fetch_add(1, Ordering::Relaxed);
        let dir = std::env::temp_dir().join(format!(
            "stoch-host-{tag}-{}-{id}",
            std::process::id()
        ));
        fs::create_dir_all(&dir).expect("create test dir");
        let path = dir.join("custody.redb");
        Self { dir, path }
    }
}

impl Drop for TempDb {
    fn drop(&mut self) {
        let _ = fs::remove_dir_all(&self.dir);
    }
}

fn id_from(u: u16) -> Identifier {
    Identifier::try_from(u).expect("valid non-zero id")
}

#[test]
fn frost_3_of_4_dkg_sign_cheater_timeout_rollback_and_512_bitflips() {
    let tmp = TempDb::new("frost");
    let ledger = CustodyLedger::open_with_key(&tmp.path, [0x5A_u8; 32]).expect("open ledger");
    let _seed = ledger.append_control(10, 10, b"dkg-epoch-0").expect("seed");
    ledger.create_r0_snapshot(1).expect("snap 1");

    let mut rng = ChaCha20Rng::seed_from_u64(0x570C_4F95_9101_0001);
    let dkg = run_dkg_3_rounds(3, 4, &mut rng).expect("3-of-4 DKG succeeds");
    assert_eq!(dkg.key_packages.len(), 4);

    let mut nonces_1 = SingleUseNonceStore::new();
    let mut nonces_2 = SingleUseNonceStore::new();
    let mut nonces_3 = SingleUseNonceStore::new();
    let mut nonces_4 = SingleUseNonceStore::new();

    let ceremony_1 = CeremonyKey {
        assembly_id: [0x11; 32],
        ucan_cid: [0x22; 32],
        attempt: 1,
    };
    let msg = b"r2-governance-commit-state";

    // Round 1 commitments from {1, 2, 3}.
    let c1 = nonces_1
        .commit_round1(ceremony_1, &dkg.key_packages[&id_from(1)], &ledger, &mut rng)
        .expect("c1");
    let c2 = nonces_2
        .commit_round1(ceremony_1, &dkg.key_packages[&id_from(2)], &ledger, &mut rng)
        .expect("c2");
    let c3 = nonces_3
        .commit_round1(ceremony_1, &dkg.key_packages[&id_from(3)], &ledger, &mut rng)
        .expect("c3");
    let commitments = BTreeMap::from([(id_from(1), c1), (id_from(2), c2), (id_from(3), c3)]);
    let pkg1 = SigningPackage::new(commitments, msg);

    // Silent timeout when signer 3 drops before round-2 emission: NEVER emits fraud proof.
    let s1 = nonces_1
        .consume_and_sign_round2(ceremony_1, &pkg1, &dkg.key_packages[&id_from(1)], &ledger)
        .expect("s1");
    let s2 = nonces_2
        .consume_and_sign_round2(ceremony_1, &pkg1, &dkg.key_packages[&id_from(2)], &ledger)
        .expect("s2");
    let partial_shares = BTreeMap::from([(id_from(1), s1), (id_from(2), s2)]);
    let timeout_res = aggregate_with_independent_verification(
        ceremony_1,
        &pkg1,
        &partial_shares,
        &dkg.public_key_package,
    )
    .expect("timeout classification");
    assert_eq!(
        timeout_res,
        SigningOutcome::PeerTimeout {
            timed_out: vec![id_from(3)]
        }
    );

    // Anti-replay invariant: consuming the same ceremony nonce after rollback_r0 fails cleanly.
    let _ = ledger.rollback_r0(1).expect("rollback r0");
    assert!(matches!(
        nonces_1.commit_round1(ceremony_1, &dkg.key_packages[&id_from(1)], &ledger, &mut rng),
        Err(HostError::NonceReplayRejected(_))
    ));
    assert!(matches!(
        nonces_1.consume_and_sign_round2(
            ceremony_1,
            &pkg1,
            &dkg.key_packages[&id_from(1)],
            &ledger
        ),
        Err(HostError::NonceReplayRejected(_))
    ));

    // Attempt 2: signer 3 submits a tampered round-2 share -> self-verifying FrostRound2Cheater!
    let ceremony_2 = CeremonyKey { attempt: 2, ..ceremony_1 };
    let c1_a2 = nonces_1
        .commit_round1(ceremony_2, &dkg.key_packages[&id_from(1)], &ledger, &mut rng)
        .expect("c1_a2");
    let c2_a2 = nonces_2
        .commit_round1(ceremony_2, &dkg.key_packages[&id_from(2)], &ledger, &mut rng)
        .expect("c2_a2");
    let c3_a2 = nonces_3
        .commit_round1(ceremony_2, &dkg.key_packages[&id_from(3)], &ledger, &mut rng)
        .expect("c3_a2");
    let pkg2 = SigningPackage::new(
        BTreeMap::from([(id_from(1), c1_a2), (id_from(2), c2_a2), (id_from(3), c3_a2)]),
        msg,
    );
    let s1_a2 = nonces_1
        .consume_and_sign_round2(ceremony_2, &pkg2, &dkg.key_packages[&id_from(1)], &ledger)
        .expect("s1_a2");
    let s2_a2 = nonces_2
        .consume_and_sign_round2(ceremony_2, &pkg2, &dkg.key_packages[&id_from(2)], &ledger)
        .expect("s2_a2");
    let s3_real = nonces_3
        .consume_and_sign_round2(ceremony_2, &pkg2, &dkg.key_packages[&id_from(3)], &ledger)
        .expect("s3_real");
    let mut bad_bytes = s3_real.serialize();
    bad_bytes[0] ^= 0x01;
    let s3_bad = SignatureShare::deserialize(&bad_bytes).expect("deserializable tampered scalar");

    let cheater_res = aggregate_with_independent_verification(
        ceremony_2,
        &pkg2,
        &BTreeMap::from([(id_from(1), s1_a2), (id_from(2), s2_a2), (id_from(3), s3_bad)]),
        &dkg.public_key_package,
    )
    .expect("cheater outcome");
    assert!(matches!(
        cheater_res,
        SigningOutcome::CheaterDetected(ref proof)
            if matches!(
                proof.as_ref(),
                SignedFraudProof::FrostRound2Cheater { culprit, .. } if *culprit == id_from(3)
            )
    ));

    // Attempt 3: replace culprit 3 with honest signer 4 -> valid aggregated Ed25519 signature.
    let ceremony_3 = CeremonyKey { attempt: 3, ..ceremony_1 };
    let c1_a3 = nonces_1
        .commit_round1(ceremony_3, &dkg.key_packages[&id_from(1)], &ledger, &mut rng)
        .expect("c1_a3");
    let c2_a3 = nonces_2
        .commit_round1(ceremony_3, &dkg.key_packages[&id_from(2)], &ledger, &mut rng)
        .expect("c2_a3");
    let c4_a3 = nonces_4
        .commit_round1(ceremony_3, &dkg.key_packages[&id_from(4)], &ledger, &mut rng)
        .expect("c4_a3");
    let pkg3 = SigningPackage::new(
        BTreeMap::from([(id_from(1), c1_a3), (id_from(2), c2_a3), (id_from(4), c4_a3)]),
        msg,
    );
    let s1_a3 = nonces_1
        .consume_and_sign_round2(ceremony_3, &pkg3, &dkg.key_packages[&id_from(1)], &ledger)
        .expect("s1_a3");
    let s2_a3 = nonces_2
        .consume_and_sign_round2(ceremony_3, &pkg3, &dkg.key_packages[&id_from(2)], &ledger)
        .expect("s2_a3");
    let s4_a3 = nonces_4
        .consume_and_sign_round2(ceremony_3, &pkg3, &dkg.key_packages[&id_from(4)], &ledger)
        .expect("s4_a3");

    let sig = match aggregate_with_independent_verification(
        ceremony_3,
        &pkg3,
        &BTreeMap::from([(id_from(1), s1_a3), (id_from(2), s2_a3), (id_from(4), s4_a3)]),
        &dkg.public_key_package,
    )
    .expect("aggregate")
    {
        SigningOutcome::Aggregated(sig) => sig,
        other => panic!("expected aggregated signature, got {other:?}"),
    };

    let sig_bytes = sig.serialize().expect("serialize sig");
    assert_eq!(sig_bytes.len(), 64);
    verify_group_signature(&dkg.public_key_package, msg, &sig_bytes).expect("valid group sig");

    // Exhaustive single-bit flip check across all 512 bits + truncation + trailing bytes.
    for bit_idx in 0..512usize {
        let mut flipped = sig_bytes.clone();
        flipped[bit_idx / 8] ^= 1_u8 << (bit_idx % 8);
        assert!(
            matches!(
                verify_group_signature(&dkg.public_key_package, msg, &flipped),
                Err(HostError::MalformedSignature)
            ),
            "bit {bit_idx} mutation unexpectedly accepted"
        );
    }
    assert!(matches!(
        verify_group_signature(&dkg.public_key_package, msg, &sig_bytes[..63]),
        Err(HostError::MalformedSignature)
    ));
    let mut extended = sig_bytes;
    extended.push(0x00);
    assert!(matches!(
        verify_group_signature(&dkg.public_key_package, msg, &extended),
        Err(HostError::MalformedSignature)
    ));
}

#[test]
fn hyparview_2pc_and_peaceful_lineage_preserve_invariants() {
    let tmp = TempDb::new("hyparview_lineage");
    let ledger = CustodyLedger::open_with_key(&tmp.path, [0x5A_u8; 32]).expect("open");

    let mut overlay = HyParViewOverlay::new(2, 4).expect("overlay");
    let p1 = [1; 32];
    let p2 = [2; 32];
    let p3 = [3; 32];
    assert!(overlay.seed_peer(p1));
    assert!(overlay.seed_peer(p2));

    overlay.propose_phase_a(1, p3, Some(p2)).expect("phase a");
    overlay.acquire_phase_b1_locks(1).expect("locks");
    overlay.vote_phase_b1(1, p1, true).expect("vote 1");
    overlay.vote_phase_b1(1, p2, true).expect("vote 2");
    assert!(overlay.commit_phase_b2(1, 2).expect("commit"));
    assert_eq!(overlay.pending_stubs_count(), 0);
    assert_eq!(overlay.active_locks_count(), 0);
    assert!(overlay.is_active(&p3));
    assert!(!overlay.is_active(&p2));

    // Aborted/timed-out rewiring leaves zero stubs and zero locks.
    overlay.propose_phase_a(2, p2, Some(p1)).expect("phase a 2");
    overlay.acquire_phase_b1_locks(2).expect("locks 2");
    overlay.abort_or_timeout(2).expect("abort");
    assert_eq!(overlay.pending_stubs_count(), 0);
    assert_eq!(overlay.active_locks_count(), 0);
    assert!(overlay.is_active(&p1));

    // Peaceful lineage fork does not spend any UCAN and can be hot-revoked.
    let target = [0xCD; 32];
    let ucan = [0xEF; 32];
    ForkLocalLineage::r2_refuse(&ledger, &target).expect("r2_refuse");
    assert!(ledger.is_r2_refused(&target).expect("refused"));
    assert!(!ledger.is_ucan_spent(&ucan).expect("ucan untouched"));
    assert!(ForkLocalLineage::remaining_quorum_viable(4, 1, 3));
    assert!(ForkLocalLineage::r2_unrefuse(&ledger, &target).expect("r2_unrefuse"));
    assert!(!ledger.is_r2_refused(&target).expect("unrefused"));
}

#[test]
fn ocap_two_levels_and_146_byte_delegation_cert_enforce_pop_and_monotonic_seq() {
    let tmp = TempDb::new("ocap");
    let ledger = CustodyLedger::open_with_key(&tmp.path, [0x5A_u8; 32]).expect("open");
    let metrics = LockFreeMetrics::new();

    // Level 1 intent containment.
    let mut mask = SandboxCapabilitySet::full_sandbox_intents();
    mask.allow_edge = false;
    OcapFirewall::authorize_intent(mask, SandboxIntent::Vital, &metrics).expect("vital ok");
    assert!(matches!(
        OcapFirewall::authorize_intent(mask, SandboxIntent::Edge, &metrics),
        Err(HostError::OcapDenied(_))
    ));
    assert_eq!(metrics.ocap_violations_total.load(Ordering::Relaxed), 1);

    // Level 2 146-byte v2 cert with audience custodian_pk, capability_mask, sovereign + transport PoP + monotonic delegation_seq.
    let sovereign_sk = SigningKey::from_bytes(&[0x33; 32]);
    let transport_sk = SigningKey::from_bytes(&[0x44; 32]);
    let custodian_pk = SigningKey::from_bytes(&[0x55; 32]).verifying_key().to_bytes();
    let sovereigns: std::collections::BTreeSet<[u8; 32]> =
        std::iter::once(sovereign_sk.verifying_key().to_bytes()).collect();
    let mut cert = TransportDelegationCert {
        sovereign_pk: sovereign_sk.verifying_key().to_bytes(),
        transport_pk: transport_sk.verifying_key().to_bytes(),
        custodian_pk,
        capability_mask: SandboxCapabilitySet::full_sandbox_intents().to_bitmask(),
        delegation_seq: 1,
        issued_at: 1_000,
        ttl_secs: 600,
        sovereign_sig: [0; 64],
        transport_pop_sig: [0; 64],
    };
    let payload = cert.canonical_payload();
    assert_eq!(payload.len(), TRANSPORT_DELEG_PAYLOAD_LEN);
    assert_eq!(payload.len(), 146);
    cert.sovereign_sig = sovereign_sk.sign(&payload).to_bytes();
    cert.transport_pop_sig = transport_sk.sign(&cert.pop_message()).to_bytes();

    // Unpinned/empty allowlist and mismatched custodian audience are rejected.
    let empty_sov = std::collections::BTreeSet::new();
    assert!(matches!(
        cert.verify_and_activate(1_200, &custodian_pk, &empty_sov, &ledger, &metrics),
        Err(HostError::OcapDenied(_))
    ));
    assert!(matches!(
        cert.verify_and_activate(1_200, &[0x99; 32], &sovereigns, &ledger, &metrics),
        Err(HostError::OcapDenied(_))
    ));

    cert.verify_and_activate(1_200, &custodian_pk, &sovereigns, &ledger, &metrics)
        .expect("valid activation");
    // Replaying same seq=1 must fail.
    assert!(matches!(
        cert.verify_and_activate(1_200, &custodian_pk, &sovereigns, &ledger, &metrics),
        Err(HostError::Custody(_))
    ));
    // Expired certificate fails.
    let mut expired = cert;
    expired.delegation_seq = 2;
    let p2 = expired.canonical_payload();
    expired.sovereign_sig = sovereign_sk.sign(&p2).to_bytes();
    expired.transport_pop_sig = transport_sk.sign(&expired.pop_message()).to_bytes();
    assert!(matches!(
        expired.verify_and_activate(1_600, &custodian_pk, &sovereigns, &ledger, &metrics),
        Err(HostError::OcapDenied(_))
    ));
    // TTL > 3600 fails.
    let mut over_ttl = cert;
    over_ttl.ttl_secs = 3_601;
    assert!(matches!(
        over_ttl.verify_and_activate(1_200, &custodian_pk, &sovereigns, &ledger, &metrics),
        Err(HostError::OcapDenied(_))
    ));
}

struct MockSafeBackend {
    sk: SigningKey,
    glitch_next: AtomicBool,
}

impl HsmBackend for MockSafeBackend {
    fn verifying_key(&self) -> VerifyingKey {
        self.sk.verifying_key()
    }

    fn sign_raw(&self, msg: &[u8]) -> Result<[u8; 64], HostError> {
        let mut sig = self.sk.sign(msg).to_bytes();
        if self.glitch_next.swap(false, Ordering::AcqRel) {
            sig[17] ^= 0x80;
        }
        Ok(sig)
    }
}

#[test]
fn hsm_strict_wrapper_catches_fault_without_ffi() {
    let metrics = LockFreeMetrics::new();
    let signer = StrictHsmSigner::new(MockSafeBackend {
        sk: SigningKey::from_bytes(&[0x55; 32]),
        glitch_next: AtomicBool::new(false),
    });

    let sig = signer
        .sign_and_verify_strict(b"safe-backend-payload", &metrics)
        .expect("nominal strict sign succeeds");
    assert_eq!(sig.len(), 64);

    signer.backend().glitch_next.store(true, Ordering::Release);
    assert_eq!(
        signer.sign_and_verify_strict(b"glitched-msg", &metrics),
        Err(HostError::HsmFaultInjectionDetected)
    );
    assert_eq!(metrics.hsm_fault_injections_total.load(Ordering::Relaxed), 1);
}

#[cfg(feature = "simulated-hsm-ffi")]
#[test]
fn hsm_ffi_sign_verify_strict_catches_fault_and_is_thread_safe() {
    let metrics = Arc::new(LockFreeMetrics::new());
    let signer = Arc::new(HsmSigner::from_seed([0x55; 32]).expect("init hsm slot"));

    let sig_bytes = signer
        .sign_and_verify_strict(b"canonical-payload", &metrics)
        .expect("nominal FFI sign passes verify_strict");
    assert_eq!(sig_bytes.len(), 64);

    // Concurrent reads/signing under ThreadSanitizer.
    let mut handles = Vec::new();
    for t in 0..4_u8 {
        let s = Arc::clone(&signer);
        let m = Arc::clone(&metrics);
        handles.push(thread::spawn(move || {
            for round in 0..16_u8 {
                let msg = [t, round, 0xAA, 0x55];
                let out = s
                    .sign_and_verify_strict(&msg, &m)
                    .expect("concurrent sign ok");
                assert_eq!(out.len(), 64);
            }
        }));
    }
    for h in handles {
        h.join().expect("thread finished");
    }

    // Arm simulated physical fault glitch inside C-ABI module -> verify_strict rejects & counts.
    signer.arm_simulated_fault_glitch().expect("arm fault");
    assert_eq!(
        signer.sign_and_verify_strict(b"glitched-msg", &metrics),
        Err(HostError::HsmFaultInjectionDetected)
    );
    assert_eq!(metrics.hsm_fault_injections_total.load(Ordering::Relaxed), 1);
}

#[test]
fn solar_watchdog_maps_lvd_blackout_to_codd_and_checkpoints_without_fraud() {
    let tmp = TempDb::new("solar");
    let ledger = CustodyLedger::open_with_key(&tmp.path, [0x5A_u8; 32]).expect("open");
    let metrics = LockFreeMetrics::new();
    let mut engine = SolarWatchdogEngine::new(SolarWatchdogConfig::default_calibrated()).expect("cfg");

    // Nominal step sets EMA cleanly inside Nominal.
    let s1 = engine
        .step_reading(
            SolarReading {
                voltage_scaled: 900_000,
                soc_scaled: 850_000,
                bus_powered: true,
            },
            10,
            10,
            &ledger,
            &metrics,
        )
        .expect("nominal");
    assert_eq!(s1.state, SolarState::Nominal);
    assert_eq!(s1.voltage_codd, CoddValue::Known(900_000));
    assert_eq!(s1.energy_kappa_scale_millionths, UNIT);

    // Low-voltage disconnect / unpowered bus: MUST report ApplicableUnknown, never Known(0).
    let mut pre_lvd_triggered = false;
    for ts in 11..=30 {
        let out = engine
            .step_reading(
                SolarReading {
                    voltage_scaled: 0,
                    soc_scaled: 800_000,
                    bus_powered: false,
                },
                ts,
                ts,
                &ledger,
                &metrics,
            )
            .expect("blackout step");
        assert_eq!(out.voltage_codd, CoddValue::ApplicableUnknown);
        if out.checkpoint_written {
            pre_lvd_triggered = true;
            assert_eq!(out.state, SolarState::PreLvdShutdown);
            assert_eq!(out.energy_kappa_scale_millionths, 0);
        }
    }
    assert!(pre_lvd_triggered);
    assert_eq!(metrics.redb_checkpoints_total.load(Ordering::Relaxed), 1);
    assert_eq!(ledger.heads().expect("heads").contingency_total_sealed, 1);

    // Level-1 cue packs into 8 bits (<= 10 bits/s) and Level-2 audit drilldown captures state.
    let cue = Level1Cue {
        regime: RegimeTag::AlgedonicHalt,
        binding_axis: BindingAxisTag::Vital,
        algedonic: true,
        codd_status: CoddStatusTag::from_codd(CoddValue::ApplicableUnknown),
    };
    let packed = cue.pack();
    assert_eq!(Level1Cue::unpack(packed).expect("unpack"), cue);
    assert!(Level1Cue::within_throughput_ceiling(0));
    assert!(Level1Cue::within_throughput_ceiling(1));
    assert!(!Level1Cue::within_throughput_ceiling(2));

    let step_reading = StepReading::new(
        Score::Present(SCALE),
        Score::Present(200_000),
        Score::Present(SCALE),
        Score::Present(SCALE),
        false,
        50,
    );
    let steps = [step_reading];
    let diag = diagnose(&Trajectory::seal(&steps));
    let _drilldown = Level2AuditDrilldown {
        custody_heads: ledger.heads().expect("heads"),
        retrospective_audit: RetrospectiveAudit::from_diagnosis(&diag),
        metrics: metrics.snapshot(),
    };
    let om = metrics.render_openmetrics();
    assert!(om.contains("# TYPE stoch_redb_checkpoints counter"));
    assert!(om.contains("stoch_redb_checkpoints_total 1"));
    assert!(om.ends_with("# EOF\n"));
    assert_eq!(
        LockFreeMetrics::default()
            .solar_kappa_scale_millionths
            .load(Ordering::Relaxed),
        1_000_000
    );
}

#[test]
fn leases_contestation_allostatic_care_and_correlated_brownout_regime_iiib() {
    let tmp = TempDb::new("leases_gov");
    let ledger = CustodyLedger::open_with_key(&tmp.path, [0x4B_u8; 32]).expect("open");
    let metrics = LockFreeMetrics::new();

    let custodian_sk = SigningKey::from_bytes(&[0x66; 32]);
    let forum_sk = SigningKey::from_bytes(&[0x77; 32]);
    let custodian_pk = custodian_sk.verifying_key().to_bytes();
    let forum_pk = forum_sk.verifying_key().to_bytes();
    let perim = [0x91; 32];

    let policy_msg = WaiverPerimeterLedger::policy_message(
        &custodian_pk,
        &forum_pk,
        &perim,
        100,
        1,
        100,
        200,
        120,
    );
    let policy_sig = forum_sk.sign(&policy_msg).to_bytes();
    let mut waivers = WaiverPerimeterLedger::from_ledger(
        custodian_pk,
        forum_pk,
        perim,
        100,
        1,
        100,
        200,
        120,
        &policy_sig,
        &ledger,
    )
    .expect("ledger");
    let mut halt_latch =
        AlgedonicHaltLatch::from_ledger(custodian_pk, [0x81; 32], [0x82; 32], &ledger)
            .expect("latch");

    let issue_msg = EmergencyLease::issue_message(
        &[0x01; 32],
        10,
        50,
        1,
        true,
        &perim,
        &custodian_pk,
    );
    let issue_sig = forum_sk.sign(&issue_msg).to_bytes();
    let mut lease = EmergencyLease::new_attested(
        [0x01; 32],
        10,
        50,
        1,
        true,
        perim,
        custodian_pk,
        forum_pk,
        &issue_sig,
    )
    .expect("attested lease");
    assert!(lease.is_active(49));
    assert!(!lease.is_active(50));
    waivers
        .register_lease(perim, &lease, &ledger, &mut halt_latch, 20, &metrics)
        .expect("register lease");

    // Self-countersigning by custodian must fail cleanly inside WaiverPerimeterLedger.
    let msg = lease.renewal_message(90);
    let self_sig = custodian_sk.sign(&msg).to_bytes();
    assert!(matches!(
        waivers.renew_lease(perim, &mut lease, 90, &self_sig, &ledger, &mut halt_latch, 40, &metrics),
        Err(HostError::LeaseViolation(_))
    ));
    // External accountability forum counter-signature succeeds once while active (`max_renewals = 1`).
    let forum_sig = forum_sk.sign(&msg).to_bytes();
    waivers
        .renew_lease(perim, &mut lease, 90, &forum_sig, &ledger, &mut halt_latch, 40, &metrics)
        .expect("external renew");
    assert!(lease.is_active(80));
    let msg2 = lease.renewal_message(120);
    let forum_sig2 = forum_sk.sign(&msg2).to_bytes();
    assert!(matches!(
        waivers.renew_lease(perim, &mut lease, 120, &forum_sig2, &ledger, &mut halt_latch, 60, &metrics),
        Err(HostError::LeaseViolation(_))
    ));

    // Frontline ContestationRecord (*Philoctetes*) requires delta_status_zero=true bound in signature.
    let c_payload =
        ContestationRecord::signing_payload(42, &[0x99; 32], true, b"telemetry-undercount");
    let c_sig = custodian_sk.sign(&c_payload).to_bytes();
    let rec = ContestationRecord {
        issuer_pk: custodian_sk.verifying_key().to_bytes(),
        epoch: 42,
        target_seal_hash: [0x99; 32],
        delta_status_zero: true,
        statement: b"telemetry-undercount".to_vec(),
        signature: c_sig,
    };
    rec.verify().expect("valid contestation");

    let forged_payload =
        ContestationRecord::signing_payload(42, &[0x99; 32], false, b"telemetry-undercount");
    let forged_rec = ContestationRecord {
        signature: custodian_sk.sign(&forged_payload).to_bytes(),
        ..rec
    };
    assert!(matches!(
        forged_rec.verify(),
        Err(HostError::LeaseViolation(_))
    ));
    assert_eq!(lease.lease_id(), [0x01; 32]);
    assert_eq!(lease.sunset_epoch(), 90);
    assert_eq!(lease.renewals_used(), 1);

    // Allostatic caregiver wear drives Params.vital_floor_breached -> LocalEmergencyController.
    let mut care = AllostaticCareLedger::new(100, 30, 60).expect("valid care ledger");
    care.record_shift_wear(40);
    assert!(!care.vital_floor_breached());
    care.record_shift_wear(35);
    assert!(care.vital_floor_breached());

    // Even under >1/3 (750_000 = 75%) correlated brownout freezing 2/3 FROST quorums,
    // LocalEmergencyController fires Regime III-B AlgedonicHalt immediately.
    let metrics = LockFreeMetrics::new();
    let sealed = State::seal(
        ControlTape::Attested,
        Bounds::new(100, 300, 1000, 0),
        Capacity::new(200, 0, MAX_ABS),
        Guards::new(Instrument::Sealed(SevenReadings::new([SCALE; 7]))),
        Params::new(
            10, // tts < ttr_eff triggers SurvivalLatency Regime III-B halt
            50,
            true,
            care.vital_floor_breached(),
            false,
            false,
            Thresholds::new(1, 1),
        ),
    )
    .expect("sealed state");

    let regime = LocalEmergencyController::evaluate_local_survival(&sealed, 750_000, &metrics)
        .expect("local emergency controller never stalls");
    assert_eq!(
        regime,
        Regime::AlgedonicHalt {
            cause: HaltCause::SurvivalLatency
        }
    );
    assert_eq!(metrics.local_halt_triggers_total.load(Ordering::Relaxed), 1);
    assert_eq!(
        metrics.fleet_brownout_ratio_millionths.load(Ordering::Relaxed),
        750_000
    );

    // Invalid wake_threshold <= floor_threshold or > r0_care must fail at construction.
    assert!(matches!(
        AllostaticCareLedger::new(100, 30, 30),
        Err(HostError::InvalidConfiguration(_))
    ));
    assert!(matches!(
        AllostaticCareLedger::new(100, 30, 101),
        Err(HostError::InvalidConfiguration(_))
    ));
    // Partial rest brings s_vital_care from 25 -> 45 (above floor 30, below wake 60): stays latched.
    assert!(care.record_rest_recovery(20));
    assert!(care.vital_floor_breached());
    // Further rest brings s_vital_care to 65 >= wake 60: clears hysteresis latch.
    assert!(!care.record_rest_recovery(20));
    assert!(!care.vital_floor_breached());
}

#[test]
fn host_config_loads_from_toml_file_and_enforces_overrides() {
    let manifest_toml = PathBuf::from(env!("CARGO_MANIFEST_DIR")).join("host.toml");
    let from_file = HostConfig::from_toml_file(&manifest_toml).expect("load host.toml");
    let embedded = HostConfig::default_embedded().expect("default_embedded");
    assert_eq!(from_file, embedded);
    assert_eq!(
        from_file.ocap,
        OcapPolicyConfig::default_calibrated()
    );
    assert_eq!(
        from_file.ocap.max_transport_deleg_ttl_secs,
        MAX_TRANSPORT_DELEG_TTL_SECS
    );
    assert_eq!(from_file.solar, SolarWatchdogConfig::default_calibrated());

    let custom_toml = r#"
# Custom deployment policy
[ocap]
max_transport_deleg_ttl_secs = 120

[solar]
alpha_num = 1
alpha_den = 2
lvd_enter = 200_000
lvd_recover = 260_000
conserve_enter = 400_000
conserve_recover = 450_000
caution_enter = 700_000
caution_recover = 780_000

[solar.kappa_scale_millionths]
nominal = 950_000
caution = 700_000
conserve = 300_000
pre_lvd_shutdown = 50_000
"#;
    let custom = HostConfig::from_toml_str(custom_toml).expect("parse custom TOML");
    assert_eq!(custom.ocap.max_transport_deleg_ttl_secs, 120);
    assert_eq!(custom.solar.kappa_nominal, 950_000);
    assert_eq!(custom.solar.kappa_pre_lvd_shutdown, 50_000);

    let tmp = TempDb::new("host-config");
    let ledger = CustodyLedger::open_with_key(&tmp.path, [0x77_u8; 32]).expect("open");
    let metrics = LockFreeMetrics::new();

    // Custom OCap policy rejects TTL > 120 even though default allows 3600.
    let sovereign_sk = SigningKey::from_bytes(&[0x31; 32]);
    let transport_sk = SigningKey::from_bytes(&[0x32; 32]);
    let custodian_pk = SigningKey::from_bytes(&[0x33; 32]).verifying_key().to_bytes();
    let sovereigns: std::collections::BTreeSet<[u8; 32]> =
        std::iter::once(sovereign_sk.verifying_key().to_bytes()).collect();
    let mut cert = TransportDelegationCert {
        sovereign_pk: sovereign_sk.verifying_key().to_bytes(),
        transport_pk: transport_sk.verifying_key().to_bytes(),
        custodian_pk,
        capability_mask: SandboxCapabilitySet::full_sandbox_intents().to_bitmask(),
        delegation_seq: 1,
        issued_at: 1_000,
        ttl_secs: 300,
        sovereign_sig: [0; 64],
        transport_pop_sig: [0; 64],
    };
    let payload = cert.canonical_payload();
    cert.sovereign_sig = sovereign_sk.sign(&payload).to_bytes();
    cert.transport_pop_sig = transport_sk.sign(&cert.pop_message()).to_bytes();

    assert!(matches!(
        cert.verify_and_activate_with_policy(
            1_100,
            custom.ocap,
            &custodian_pk,
            &sovereigns,
            &ledger,
            &metrics
        ),
        Err(HostError::OcapDenied(_))
    ));

    // Custom Solar kappa scales are driven by the parsed TOML values.
    let mut engine = SolarWatchdogEngine::new(custom.solar).expect("custom solar");
    let nom = engine
        .step_reading(
            SolarReading {
                voltage_scaled: 900_000,
                soc_scaled: 900_000,
                bus_powered: true,
            },
            1,
            1,
            &ledger,
            &metrics,
        )
        .expect("nominal");
    assert_eq!(nom.state, SolarState::Nominal);
    assert_eq!(nom.energy_kappa_scale_millionths, 950_000);

    // Reject unknown keys, zero TTL, and inverted kappa ordering.
    assert!(matches!(
        HostConfig::from_toml_str(&format!("{custom_toml}\nextra_key = 1\n")),
        Err(HostError::InvalidConfiguration(_))
    ));
    assert!(matches!(
        HostConfig::from_toml_str(&custom_toml.replace("max_transport_deleg_ttl_secs = 120", "max_transport_deleg_ttl_secs = 0")),
        Err(HostError::InvalidConfiguration(_))
    ));
    assert!(matches!(
        HostConfig::from_toml_str(&custom_toml.replace("caution = 700_000", "caution = 250_000")),
        Err(HostError::InvalidConfiguration(_))
    ));
}

#[test]
fn track_b_hardening_invariants_hold() {
    use std::error::Error as _;

    // 1. HostError::source forwards CustodyError.
    let err = HostError::from(stoch_custody::CustodyError::ZeroEscrow);
    assert!(err.source().is_some());
    assert!(HostError::MalformedSignature.source().is_none());

    // 2. SingleUseNonceStore evicts superseded unconsumed attempt and enforces attempt match.
    let tmp = TempDb::new("hardening");
    let ledger = CustodyLedger::open_with_key(&tmp.path, [0x5A_u8; 32]).expect("open");
    let mut rng = ChaCha20Rng::seed_from_u64(0xDEAD_BEEF_CAFE_0001);
    let dkg = run_dkg_3_rounds(2, 3, &mut rng).expect("dkg");
    let mut store1 = SingleUseNonceStore::new();
    let mut store2 = SingleUseNonceStore::new();
    let k1 = CeremonyKey {
        assembly_id: [0x01; 32],
        ucan_cid: [0x02; 32],
        attempt: 1,
    };
    let k2 = CeremonyKey { attempt: 2, ..k1 };
    let c1_a1 = store1
        .commit_round1(k1, &dkg.key_packages[&id_from(1)], &ledger, &mut rng)
        .expect("c1_a1");
    let c2_a1 = store2
        .commit_round1(k1, &dkg.key_packages[&id_from(2)], &ledger, &mut rng)
        .expect("c2_a1");
    let pkg1 = SigningPackage::new(
        BTreeMap::from([(id_from(1), c1_a1), (id_from(2), c2_a1)]),
        b"msg",
    );
    // Supersede attempt 1 before consuming -> attempt 1 must be evicted & rejected.
    let _c1_a2 = store1
        .commit_round1(k2, &dkg.key_packages[&id_from(1)], &ledger, &mut rng)
        .expect("c1_a2");
    assert!(matches!(
        store1.consume_and_sign_round2(k1, &pkg1, &dkg.key_packages[&id_from(1)], &ledger),
        Err(HostError::NonceReplayRejected(_))
    ));

    // 3. SolarWatchdogEngine commit-then-publish: failed durability never suppresses pre-LVD checkpoint.
    let metrics = LockFreeMetrics::new();
    let mut solar = SolarWatchdogEngine::new(SolarWatchdogConfig::default_calibrated()).expect("cfg");
    assert!(solar
        .step_reading(
            SolarReading {
                voltage_scaled: 0,
                soc_scaled: 0,
                bus_powered: false,
            },
            100, // invalid bitemporal order (valid_ts > tx_ts) -> ledger fails
            50,
            &ledger,
            &metrics,
        )
        .is_err());
    assert_eq!(solar.state(), SolarState::Nominal);
    let ok = solar
        .step_reading(
            SolarReading {
                voltage_scaled: 0,
                soc_scaled: 0,
                bus_powered: false,
            },
            100,
            100,
            &ledger,
            &metrics,
        )
        .expect("retry succeeds");
    assert!(ok.checkpoint_written);
    assert_eq!(metrics.redb_checkpoints_total.load(Ordering::Relaxed), 1);

    // 4. OCap denial metrics on overflow, same key, and invalid keys.
    let sov_sk = SigningKey::from_bytes(&[0x11; 32]);
    let trn_sk = SigningKey::from_bytes(&[0x22; 32]);
    let custodian_pk = SigningKey::from_bytes(&[0x33; 32]).verifying_key().to_bytes();
    let sovereigns: std::collections::BTreeSet<[u8; 32]> =
        std::iter::once(sov_sk.verifying_key().to_bytes()).collect();
    let base = TransportDelegationCert {
        sovereign_pk: sov_sk.verifying_key().to_bytes(),
        transport_pk: trn_sk.verifying_key().to_bytes(),
        custodian_pk,
        capability_mask: SandboxCapabilitySet::full_sandbox_intents().to_bitmask(),
        delegation_seq: 1,
        issued_at: u64::MAX - 10,
        ttl_secs: 60,
        sovereign_sig: [0; 64],
        transport_pop_sig: [0; 64],
    };
    assert!(base
        .verify_and_activate(u64::MAX - 5, &custodian_pk, &sovereigns, &ledger, &metrics)
        .is_err());
    let same_key = TransportDelegationCert {
        issued_at: 100,
        transport_pk: sov_sk.verifying_key().to_bytes(),
        ..base
    };
    assert!(same_key
        .verify_and_activate(110, &custodian_pk, &sovereigns, &ledger, &metrics)
        .is_err());
    let bad_sov = TransportDelegationCert {
        issued_at: 100,
        sovereign_pk: [0; 32],
        ..base
    };
    assert!(bad_sov
        .verify_and_activate(110, &custodian_pk, &sovereigns, &ledger, &metrics)
        .is_err());
    assert_eq!(metrics.ocap_violations_total.load(Ordering::Relaxed), 3);

    // 5. HyParView checks active candidate, phase_b1_locked, and voter membership.
    let mut ov = HyParViewOverlay::new(2, 2).expect("overlay");
    let p1 = [1; 32];
    let p2 = [2; 32];
    let p3 = [3; 32];
    let outsider = [9; 32];
    assert!(ov.seed_peer(p1));
    assert!(matches!(
        ov.propose_phase_a(1, p1, None),
        Err(HostError::HyParViewConflict(_))
    ));
    ov.propose_phase_a(1, p2, None).expect("propose p2");
    assert!(matches!(
        ov.vote_phase_b1(1, p1, true),
        Err(HostError::HyParViewConflict(_))
    ));
    ov.acquire_phase_b1_locks(1).expect("lock");
    assert!(matches!(
        ov.vote_phase_b1(1, outsider, true),
        Err(HostError::HyParViewConflict(_))
    ));
    let _ = p3;
}
