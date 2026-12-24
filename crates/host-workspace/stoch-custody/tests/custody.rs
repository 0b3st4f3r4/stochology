//! Integration tests for `stoch-custody`: 2PC persistence, keyed HMAC-SHA256 verification,
//! anti-replay under `rollback_r0`, and escrowed `CounterInductiveReopen`.

use std::fs;
use std::path::PathBuf;
use std::sync::atomic::{AtomicU64, Ordering};

use redb::{Database, Durability, ReadableTable};
use stoch_custody::{
    BasinAttestationInput, ContestationLogInput, CustodyError, CustodyLedger, BASIN_RECEIPTS,
    CONTESTATIONS, CONTROL_TAPE, META, REOPEN_COUNTS,
};

static SEQ: AtomicU64 = AtomicU64::new(0);

struct TempDb {
    dir: PathBuf,
    db_path: PathBuf,
}

impl TempDb {
    fn new(label: &str) -> Self {
        let id = SEQ.fetch_add(1, Ordering::Relaxed);
        let dir = std::env::temp_dir().join(format!(
            "stoch-custody-{label}-{}-{id}",
            std::process::id()
        ));
        fs::create_dir_all(&dir).expect("create test temp dir");
        let db_path = dir.join("custody.redb");
        Self { dir, db_path }
    }
}

impl Drop for TempDb {
    fn drop(&mut self) {
        let _ = fs::remove_dir_all(&self.dir);
    }
}

#[test]
fn bitemporal_order_crash_reopen_and_chain_verification() {
    let tmp = TempDb::new("bitemporal");
    {
        let ledger = CustodyLedger::open_with_key(&tmp.db_path, [0x5A_u8; 32]).expect("open ledger");
        assert!(matches!(
            ledger.append_control(200, 100, b"backdated"),
            Err(CustodyError::InvalidBitemporalOrder { valid_ts: 200, tx_ts: 100 })
        ));
        let c1 = ledger.append_control(100, 110, b"telos-step-1").expect("c1");
        let c2 = ledger.append_control(120, 125, b"telos-step-2").expect("c2");
        assert_eq!(c2.prev_seq, c1.seq);
        assert_eq!(c2.prev_hash, c1.seal_hash);

        let w1 = ledger
            .append_contingency(120, 130, b"world-observation-1")
            .expect("w1");
        assert_eq!(w1.seq, 1);
    }

    // Reopen fresh instance simulating crash recovery / process restart.
    let reopened = CustodyLedger::open_with_key(&tmp.db_path, [0x5A_u8; 32]).expect("reopen");
    let heads = reopened.verify_full_chain().expect("full chain verified");
    assert_eq!(heads.control_total_sealed, 2);
    assert_eq!(heads.contingency_total_sealed, 1);
    let rec2 = reopened.read_control(2).expect("read control 2");
    assert_eq!(rec2.payload, b"telos-step-2");
}

#[test]
fn bit_rot_in_storage_is_caught_on_every_read_and_full_walk() {
    let tmp = TempDb::new("bitrot");
    {
        let ledger = CustodyLedger::open_with_key(&tmp.db_path, [0x5A_u8; 32]).expect("open");
        ledger.append_control(10, 10, b"critical-seal").expect("append");
    }

    // Flip one byte inside stored CONTROL_TAPE record 1 directly via raw redb write.
    {
        let raw_db = Database::open(&tmp.db_path).expect("raw redb open");
        let mut wtx = raw_db.begin_write().expect("begin write");
        wtx.set_durability(Durability::Immediate);
        {
            let mut tbl = wtx.open_table(CONTROL_TAPE).expect("open control");
            let mut corrupted = tbl
                .get(1)
                .expect("get")
                .map(|g| g.value().to_vec())
                .expect("record 1 exists");
            let last_payload_byte = corrupted.len() - 33;
            corrupted[last_payload_byte] ^= 0x01;
            tbl.insert(1, corrupted.as_slice()).expect("overwrite corrupted");
        }
        wtx.commit().expect("commit corrupted payload");
    }

    let ledger = CustodyLedger::open_with_key(&tmp.db_path, [0x5A_u8; 32]).expect("reopen ledger");
    assert!(matches!(
        ledger.read_control(1),
        Err(CustodyError::IntegrityCorruption(_))
    ));
    assert!(matches!(
        ledger.verify_full_chain(),
        Err(CustodyError::IntegrityCorruption(_))
    ));
}

#[test]
fn rollback_r0_preserves_spent_ucans_refused_r2_and_immutable_seals() {
    let tmp = TempDb::new("rollback");
    let ledger = CustodyLedger::open_with_key(&tmp.db_path, [0x5A_u8; 32]).expect("open");

    let c1 = ledger.append_control(10, 10, b"pre-snapshot-control").expect("c1");
    let _w1 = ledger
        .append_contingency(10, 12, b"pre-snapshot-world")
        .expect("w1");
    ledger.create_r0_snapshot(1).expect("snapshot 1");

    // Post-snapshot events: spend a linear UCAN, record peaceful refusal, append control 2.
    let ucan = [0xAA_u8; 32];
    let peer = [0xBB_u8; 32];
    ledger.consume_ucan(&ucan).expect("first consume");
    assert!(matches!(ledger.consume_ucan(&ucan), Err(CustodyError::ReplayRejected(_))));
    ledger.refuse_r2_target(&peer).expect("record refusal");
    let _c2 = ledger.append_control(20, 22, b"post-snapshot-control").expect("c2");

    // Rewind operational heads to snapshot 1 (`R0`).
    let rewound = ledger.rollback_r0(1).expect("rollback r0");
    assert_eq!(rewound.control_active_seq, 1);
    assert_eq!(rewound.control_total_sealed, 2);

    // Anti-replay MUST remain active across R0 rollback, and R2 refusal must persist.
    assert!(ledger.is_ucan_spent(&ucan).expect("spent query"));
    assert!(matches!(ledger.consume_ucan(&ucan), Err(CustodyError::ReplayRejected(_))));
    assert!(ledger.is_r2_refused(&peer).expect("r2 refused query"));

    // Subsequent control append forks cleanly off snapshot 1 (`c1`), preserving `c2` intact.
    let c3 = ledger
        .append_control(25, 30, b"post-rollback-branch")
        .expect("c3");
    assert_eq!(c3.seq, 3);
    assert_eq!(c3.prev_seq, c1.seq);
    assert_eq!(c3.prev_hash, c1.seal_hash);

    let verified = ledger.verify_full_chain().expect("full DAG intact");
    assert_eq!(verified.control_total_sealed, 3);
    assert_eq!(verified.control_active_seq, 3);
}

#[test]
fn counter_inductive_reopen_requires_positive_escrow_and_intact_prior_seal() {
    let tmp = TempDb::new("reopen");
    {
        let ledger = CustodyLedger::open_with_key(&tmp.db_path, [0x5A_u8; 32]).expect("open");
        let c1 = ledger.append_control(10, 15, b"initial-frame").expect("c1");

        assert_eq!(
            ledger.append_counter_inductive_reopen(20, 25, 0, c1.seq, b"free-reopen"),
            Err(CustodyError::ZeroEscrow)
        );
        assert!(matches!(
            ledger.append_counter_inductive_reopen(30, 25, 100, c1.seq, b"bad-time"),
            Err(CustodyError::InvalidBitemporalOrder { valid_ts: 30, tx_ts: 25 })
        ));

        let reopen = ledger
            .append_counter_inductive_reopen(20, 25, 500, c1.seq, b"add unobserved sensor class")
            .expect("valid reopen");
        assert_eq!(reopen.seq, 1);
        assert_eq!(reopen.escrow_deposit, 500);
        assert_eq!(reopen.prior_control_hash, c1.seal_hash);
    }

    let reopened = CustodyLedger::open_with_key(&tmp.db_path, [0x5A_u8; 32]).expect("reopen db");
    let heads = reopened.verify_full_chain().expect("verify full chain");
    assert_eq!(heads.reopen_total, 1);
    let entry = reopened.read_reopen(1).expect("read reopen 1");
    assert_eq!(entry.rationale, b"add unobserved sensor class");
}

#[test]
fn counter_inductive_reopen_enforces_rationale_causality_and_per_seal_anti_churn() {
    let tmp = TempDb::new("reopen_guards");
    let ledger = CustodyLedger::open_with_key(&tmp.db_path, [0x5B_u8; 32]).expect("open");
    let c1 = ledger.append_control(50, 60, b"seal-1").expect("c1");
    let c2 = ledger.append_control(70, 80, b"seal-2").expect("c2");

    assert_eq!(
        ledger.append_counter_inductive_reopen(55, 65, 1, c1.seq, b""),
        Err(CustodyError::EmptyRationale)
    );
    assert_eq!(
        ledger.append_counter_inductive_reopen(55, 65, 1, c1.seq, b" \t\n "),
        Err(CustodyError::EmptyRationale)
    );
    assert_eq!(
        ledger.append_counter_inductive_reopen(49, 65, 1, c1.seq, b"pre-valid"),
        Err(CustodyError::ReopenPrecedesPriorSeal {
            valid_ts: 49,
            tx_ts: 65,
            prior_valid_ts: 50,
            prior_tx_ts: 60,
        })
    );
    assert_eq!(
        ledger.append_counter_inductive_reopen(55, 59, 1, c1.seq, b"pre-tx"),
        Err(CustodyError::ReopenPrecedesPriorSeal {
            valid_ts: 55,
            tx_ts: 59,
            prior_valid_ts: 50,
            prior_tx_ts: 60,
        })
    );

    // 1st reopen of c1 requires escrow >= 1; 2nd requires >= 2; 3rd requires >= 4.
    ledger
        .append_counter_inductive_reopen(55, 65, 1, c1.seq, b"first reopen")
        .expect("reopen 1");
    assert_eq!(
        ledger.append_counter_inductive_reopen(56, 66, 1, c1.seq, b"second reopen too cheap"),
        Err(CustodyError::InsufficientReopenEscrow {
            required: 2,
            provided: 1,
        })
    );
    ledger
        .append_counter_inductive_reopen(56, 66, 2, c1.seq, b"second reopen")
        .expect("reopen 2");
    assert_eq!(
        ledger.append_counter_inductive_reopen(57, 67, 3, c1.seq, b"third reopen too cheap"),
        Err(CustodyError::InsufficientReopenEscrow {
            required: 4,
            provided: 3,
        })
    );
    ledger
        .append_counter_inductive_reopen(57, 67, 4, c1.seq, b"third reopen")
        .expect("reopen 3");

    // Distinct control seal c2 starts fresh at floor 1.
    ledger
        .append_counter_inductive_reopen(75, 85, 1, c2.seq, b"first reopen on c2")
        .expect("c2 reopen 1");
    let heads = ledger.verify_full_chain().expect("full chain verified");
    assert_eq!(heads.reopen_total, 4);
}

#[test]
fn hot_unrefuse_and_monotonic_delegation_seq_survive_reopen_and_rollback() {
    let tmp = TempDb::new("deleg_unrefuse");
    let target = [0x42_u8; 32];
    let sovereign = [0x11_u8; 32];
    let ucan = [0x77_u8; 32];
    {
        let ledger = CustodyLedger::open_with_key(&tmp.db_path, [0x5A_u8; 32]).expect("open");
        let _ = ledger.append_control(10, 10, b"seed").expect("seed");
        ledger.create_r0_snapshot(1).expect("snap");
        ledger.consume_ucan(&ucan).expect("spend ucan");

        ledger.refuse_r2_target(&target).expect("refuse target");
        assert!(ledger.is_r2_refused(&target).expect("query refused"));
        assert!(ledger.unrefuse_r2_target(&target).expect("hot unrefuse"));
        assert!(!ledger.unrefuse_r2_target(&target).expect("idempotent second unrefuse"));
        assert!(!ledger.is_r2_refused(&target).expect("target cleared"));

        assert_eq!(ledger.delegation_seq(&sovereign).expect("seq 0"), 0);
        ledger.advance_delegation_seq(&sovereign, 1).expect("seq 1");
        assert!(matches!(
            ledger.advance_delegation_seq(&sovereign, 1),
            Err(CustodyError::ReplayRejected(_))
        ));
        ledger.advance_delegation_seq(&sovereign, 4).expect("seq 4");

        // R0 rollback preserves delegation_seq and SPENT_UCANS.
        let _ = ledger.rollback_r0(1).expect("rollback");
        assert_eq!(ledger.delegation_seq(&sovereign).expect("seq kept"), 4);
        assert!(ledger.is_ucan_spent(&ucan).expect("ucan kept"));
    }

    let reopened = CustodyLedger::open_with_key(&tmp.db_path, [0x5A_u8; 32]).expect("reopen");
    let _ = reopened.verify_full_chain().expect("full chain verified");
    assert_eq!(reopened.delegation_seq(&sovereign).expect("seq persisted"), 4);
    assert!(matches!(
        reopened.advance_delegation_seq(&sovereign, 3),
        Err(CustodyError::ReplayRejected(_))
    ));
}

#[test]
fn keyed_hmac_rejects_opening_or_reading_under_wrong_mac_key() {
    let tmp = TempDb::new("wrong_key");
    let key_a = [0xAA_u8; 32];
    let key_b = [0xBB_u8; 32];
    {
        let ledger = CustodyLedger::open_with_key(&tmp.db_path, key_a).expect("open with key A");
        let _ = ledger.append_control(10, 10, b"authenticated-seal").expect("append");
        assert_eq!(ledger.verify_full_chain().expect("chain ok").control_total_sealed, 1);
    }
    assert!(matches!(
        CustodyLedger::open_with_key(&tmp.db_path, key_b),
        Err(CustodyError::IntegrityCorruption(_))
    ));
    let reopened = CustodyLedger::open_with_key(&tmp.db_path, key_a).expect("reopen with key A");
    assert_eq!(reopened.read_control(1).expect("read").payload, b"authenticated-seal");
}

#[test]
fn duplicate_r0_snapshot_rejected_and_verify_full_chain_catches_orphans_and_reopen_count_desync() {
    let tmp = TempDb::new("parity_checks");
    let key = [0x5A_u8; 32];
    {
        let ledger = CustodyLedger::open_with_key(&tmp.db_path, key).expect("open");
        let c1 = ledger.append_control(10, 10, b"seal-1").expect("c1");
        ledger.create_r0_snapshot(1).expect("snapshot 1");
        assert_eq!(
            ledger.create_r0_snapshot(1),
            Err(CustodyError::DuplicateSnapshot(1))
        );
        ledger
            .append_counter_inductive_reopen(20, 20, 1, c1.seq, b"reopen-1")
            .expect("reopen");
        assert_eq!(ledger.verify_full_chain().expect("verified").reopen_total, 1);
    }

    // Remove REOPEN_COUNTS entry via raw redb write -> verify_full_chain catches desync.
    {
        let raw_db = Database::open(&tmp.db_path).expect("raw redb open");
        let mut wtx = raw_db.begin_write().expect("begin write");
        wtx.set_durability(Durability::Immediate);
        {
            let mut tbl = wtx.open_table(REOPEN_COUNTS).expect("open reopen_counts");
            let _ = tbl.remove(1).expect("remove count");
        }
        wtx.commit().expect("commit");
    }
    {
        let ledger = CustodyLedger::open_with_key(&tmp.db_path, key).expect("reopen");
        assert!(matches!(
            ledger.verify_full_chain(),
            Err(CustodyError::IntegrityCorruption(_))
        ));
    }

    // Separate DB: insert unsealed orphan row into CONTROL_TAPE -> table.len() != total_sealed caught.
    let tmp2 = TempDb::new("orphan_row");
    {
        let ledger = CustodyLedger::open_with_key(&tmp2.db_path, key).expect("open2");
        let _ = ledger.append_control(10, 10, b"seal-1").expect("c1");
    }
    {
        let raw_db = Database::open(&tmp2.db_path).expect("raw redb open2");
        let mut wtx = raw_db.begin_write().expect("begin write");
        wtx.set_durability(Durability::Immediate);
        {
            let mut tbl = wtx.open_table(CONTROL_TAPE).expect("open control");
            tbl.insert(99, b"orphan-unsealed".as_slice()).expect("insert orphan");
        }
        wtx.commit().expect("commit");
    }
    let ledger2 = CustodyLedger::open_with_key(&tmp2.db_path, key).expect("reopen2");
    assert!(matches!(
        ledger2.verify_full_chain(),
        Err(CustodyError::IntegrityCorruption(_))
    ));
}

#[test]
fn compact_preserves_authenticated_custody_chain() {
    let tmp = TempDb::new("compact");
    let key = [0x5A_u8; 32];
    {
        let mut ledger = CustodyLedger::open_with_key(&tmp.db_path, key).expect("open");
        let _ = ledger.append_control(10, 10, b"seal-before-compact").expect("c1");
        for i in 0_u8..16 {
            let target = [i; 32];
            ledger.refuse_r2_target(&target).expect("refuse");
            ledger.unrefuse_r2_target(&target).expect("unrefuse");
        }
        ledger.create_r0_snapshot(1).expect("snap");
        let _compacted = ledger.compact().expect("compact succeeds");
        assert_eq!(ledger.verify_full_chain().expect("chain intact").control_total_sealed, 1);
    }

    let reopened = CustodyLedger::open_with_key(&tmp.db_path, key).expect("reopen after compact");
    let heads = reopened.verify_full_chain().expect("reopened chain verified");
    assert_eq!(heads.control_total_sealed, 1);
    assert_eq!(reopened.read_control(1).expect("read control 1").payload, b"seal-before-compact");
}

#[test]
fn basin_receipts_enforce_non_self_fpic_bitemporal_window_and_hmac() {
    let tmp = TempDb::new("basin");
    let key = [0x3C_u8; 32];
    let custodian_pk = [0x11_u8; 32];
    let receiver_pk = [0x22_u8; 32];
    let envelope_digest = [0x44_u8; 32];
    let receipt_id = [0x55_u8; 32];

    {
        let ledger = CustodyLedger::open_with_key(&tmp.db_path, key).expect("open");
        assert!(!ledger.is_basin_attested(&envelope_digest, 50).expect("empty"));

        // Self-attestation by custodian must fail.
        let self_input = BasinAttestationInput {
            receipt_id,
            step_seq: 1,
            issuer_pk: custodian_pk,
            fpic_granted: true,
            delta_status_zero: true,
            envelope_digest,
            valid_ts: 10,
            tx_ts: 20,
            expires_at_ts: 100,
            theta_basin_millionths: 500_000,
            issuer_sig: [0xAA; 64],
        };
        assert!(matches!(
            ledger.record_basin_attestation(&custodian_pk, &self_input),
            Err(CustodyError::IntegrityCorruption(_))
        ));

        // Non-zero status discount must fail.
        let discounted = BasinAttestationInput {
            issuer_pk: receiver_pk,
            delta_status_zero: false,
            ..self_input
        };
        assert!(matches!(
            ledger.record_basin_attestation(&custodian_pk, &discounted),
            Err(CustodyError::IntegrityCorruption(_))
        ));

        // Valid external FPIC receipt commits and verifies across window (max(valid_ts, tx_ts), expires_at_ts)
        // requiring strictly prior custody seal (`tx_ts < now_ts`).
        let valid = BasinAttestationInput {
            issuer_pk: receiver_pk,
            delta_status_zero: true,
            ..self_input
        };
        let rec = ledger
            .record_basin_attestation(&custodian_pk, &valid)
            .expect("record valid receipt");
        assert_eq!(rec.receipt_id, receipt_id);
        assert_eq!(ledger.read_basin_attestation(&receipt_id).expect("read"), rec);
        assert!(!ledger
            .is_basin_attested(&envelope_digest, 15)
            .expect("late-recorded receipt rejected before tx_ts"));
        assert!(!ledger
            .is_basin_attested(&envelope_digest, 20)
            .expect("same-second receipt rejected; must precede decision instant"));
        assert!(ledger.is_basin_attested(&envelope_digest, 21).expect("active"));
        assert!(!ledger.is_basin_attested(&envelope_digest, 100).expect("expired"));

        // Duplicate receipt_id replay rejected.
        assert!(matches!(
            ledger.record_basin_attestation(&custodian_pk, &valid),
            Err(CustodyError::ReplayRejected(_))
        ));

        // Community-issuer allowlist enforcement blocks empty allowlists, custodian self-inclusion,
        // and unregistered puppet issuers both on write and on lookup!
        let mut empty_issuers = std::collections::BTreeSet::new();
        assert!(!ledger
            .is_basin_attested_by(&custodian_pk, &envelope_digest, 21, &empty_issuers)
            .expect("empty allowlist query"));
        assert!(matches!(
            ledger.record_basin_attestation_for_issuers(&custodian_pk, &empty_issuers, &valid),
            Err(CustodyError::IntegrityCorruption(_))
        ));
        let mut self_allowlist = std::collections::BTreeSet::new();
        self_allowlist.insert(custodian_pk);
        assert!(matches!(
            ledger.record_basin_attestation_for_issuers(&custodian_pk, &self_allowlist, &valid),
            Err(CustodyError::IntegrityCorruption(_))
        ));
        let mut other_issuers = std::collections::BTreeSet::new();
        other_issuers.insert([0xFE; 32]);
        assert!(!ledger
            .is_basin_attested_by(&custodian_pk, &envelope_digest, 21, &other_issuers)
            .expect("unregistered receiver_pk excluded from allowlisted lookup"));
        assert!(matches!(
            ledger.record_basin_attestation_for_issuers(
                &custodian_pk,
                &other_issuers,
                &BasinAttestationInput {
                    receipt_id: [0xC9; 32],
                    ..valid
                },
            ),
            Err(CustodyError::IntegrityCorruption(_))
        ));
        empty_issuers.insert(receiver_pk);
        assert!(ledger
            .is_basin_attested_by(&custodian_pk, &envelope_digest, 21, &empty_issuers)
            .expect("allowlisted issuer passes lookup"));
        assert!(!ledger
            .is_basin_attested_by(&[0xEE; 32], &envelope_digest, 21, &empty_issuers)
            .expect("receipt bound to custodian A must not satisfy custodian B"));

        // Non-positive theta_basin_millionths (0 = exhausted, -1 = missing sentinel) can be logged
        // forensically but MUST NOT pass live admission in is_basin_attested or is_basin_attested_by.
        for (idx, non_pos_theta) in [0_i64, -1_i64].into_iter().enumerate() {
            let bad_digest = [0x60 + idx as u8; 32];
            let bad_input = BasinAttestationInput {
                receipt_id: [0x70 + idx as u8; 32],
                step_seq: 2 + idx as u64,
                issuer_pk: receiver_pk,
                fpic_granted: true,
                delta_status_zero: true,
                envelope_digest: bad_digest,
                valid_ts: 10,
                tx_ts: 20,
                expires_at_ts: 100,
                theta_basin_millionths: non_pos_theta,
                issuer_sig: [0xBB; 64],
            };
            ledger
                .record_basin_attestation_for_issuers(&custodian_pk, &empty_issuers, &bad_input)
                .expect("record forensic non-positive basin");
            assert!(!ledger
                .is_basin_attested(&bad_digest, 21)
                .expect("non-positive theta_basin rejected"));
            assert!(!ledger
                .is_basin_attested_by(&custodian_pk, &bad_digest, 21, &empty_issuers)
                .expect("non-positive theta_basin rejected on allowlisted lookup"));
        }

        ledger.verify_full_chain().expect("full chain verified with BASIN_RECEIPTS");
    }

    // Tampering BASIN_RECEIPTS directly on disk must be caught by verify_full_chain.
    {
        let db = Database::open(&tmp.db_path).expect("raw open");
        let mut wtx = db.begin_write().expect("wtx");
        wtx.set_durability(Durability::Immediate);
        {
            let mut tbl = wtx.open_table(BASIN_RECEIPTS).expect("open basin");
            let mut raw = tbl
                .get(&receipt_id)
                .expect("get")
                .expect("present")
                .value()
                .to_vec();
            raw[10] ^= 0xFF;
            tbl.insert(&receipt_id, raw.as_slice()).expect("corrupt");
        }
        wtx.commit().expect("commit");
    }
    let reopened = CustodyLedger::open_with_key(&tmp.db_path, key).expect("reopen");
    assert!(matches!(
        reopened.verify_full_chain(),
        Err(CustodyError::IntegrityCorruption(_))
    ));
}

#[test]
fn contestations_persist_audit_and_reject_corruption() {
    let tmp = TempDb::new("contestations");
    let key = [0x4D_u8; 32];
    {
        let ledger = CustodyLedger::open_with_key(&tmp.db_path, key).expect("open");
        assert!(matches!(
            ledger.append_contestation(&ContestationLogInput {
                issuer_pk: [0x11; 32],
                epoch: 2,
                target_seal_hash: [0x22; 32],
                delta_status_zero: false,
                statement: b"discounted".to_vec(),
                signature: [0x33; 64],
            }),
            Err(CustodyError::IntegrityCorruption(_))
        ));
        let rec = ledger
            .append_contestation(&ContestationLogInput {
                issuer_pk: [0x11; 32],
                epoch: 2,
                target_seal_hash: [0x22; 32],
                delta_status_zero: true,
                statement: b"proxy gaming observed at S6".to_vec(),
                signature: [0x33; 64],
            })
            .expect("append contestation");
        assert_eq!(rec.seq, 1);
        ledger.verify_full_chain().expect("full chain verified");
    }

    let reopened = CustodyLedger::open_with_key(&tmp.db_path, key).expect("reopen");
    let loaded = reopened.read_contestation(1).expect("read contestation 1");
    assert_eq!(loaded.statement, b"proxy gaming observed at S6");
    reopened.verify_full_chain().expect("reopened full chain ok");
    drop(reopened);

    {
        let db = Database::open(&tmp.db_path).expect("raw open");
        let mut wtx = db.begin_write().expect("wtx");
        wtx.set_durability(Durability::Immediate);
        {
            let mut tbl = wtx.open_table(CONTESTATIONS).expect("open contestations");
            let mut raw = tbl.get(1).expect("get").expect("present").value().to_vec();
            raw[10] ^= 0xFF;
            tbl.insert(1, raw.as_slice()).expect("corrupt");
        }
        wtx.commit().expect("commit");
    }
    let tampered = CustodyLedger::open_with_key(&tmp.db_path, key).expect("reopen");
    assert!(matches!(
        tampered.verify_full_chain(),
        Err(CustodyError::IntegrityCorruption(_))
    ));
    drop(tampered);

    // Chained contestation rewrite even with recomputed mac_key HMAC on seq=1 MUST break prev_hash at seq=2!
    let tmp2 = TempDb::new("contestations_chain");
    {
        let ledger = CustodyLedger::open_with_key(&tmp2.db_path, key).expect("open");
        let r1 = ledger
            .append_contestation(&ContestationLogInput {
                issuer_pk: [0x11; 32],
                epoch: 1,
                target_seal_hash: [0x21; 32],
                delta_status_zero: true,
                statement: b"c1".to_vec(),
                signature: [0x31; 64],
            })
            .expect("c1");
        let r2 = ledger
            .append_contestation(&ContestationLogInput {
                issuer_pk: [0x12; 32],
                epoch: 2,
                target_seal_hash: [0x22; 32],
                delta_status_zero: true,
                statement: b"c2".to_vec(),
                signature: [0x32; 64],
            })
            .expect("c2");
        assert_eq!(r1.prev_hash, [0_u8; 32]);
        assert_eq!(r2.prev_hash, r1.seal_hash);
        assert_ne!(r1.content_sha256().expect("s1"), r2.content_sha256().expect("s2"));
    }
    let tmp_forged = TempDb::new("contestations_forged");
    let forged_r1_raw = {
        let f_ledger = CustodyLedger::open_with_key(&tmp_forged.db_path, key).expect("open forged");
        let _ = f_ledger
            .append_contestation(&ContestationLogInput {
                issuer_pk: [0x11; 32],
                epoch: 1,
                target_seal_hash: [0x21; 32],
                delta_status_zero: true,
                statement: b"NOMINAL_REWRITTEN".to_vec(),
                signature: [0x31; 64],
            })
            .expect("f1");
        drop(f_ledger);
        let db_f = Database::open(&tmp_forged.db_path).expect("raw f");
        let rtx = db_f.begin_read().expect("rtx");
        let tbl = rtx.open_table(CONTESTATIONS).expect("tbl");
        tbl.get(1).expect("g").expect("p").value().to_vec()
    };
    {
        let db2 = Database::open(&tmp2.db_path).expect("raw 2");
        let mut wtx = db2.begin_write().expect("wtx");
        wtx.set_durability(Durability::Immediate);
        {
            let mut tbl = wtx.open_table(CONTESTATIONS).expect("tbl");
            tbl.insert(1, forged_r1_raw.as_slice()).expect("overwrite 1");
        }
        wtx.commit().expect("commit");
    }
    let broken_chain = CustodyLedger::open_with_key(&tmp2.db_path, key).expect("reopen2");
    assert!(matches!(
        broken_chain.verify_full_chain(),
        Err(CustodyError::IntegrityCorruption("contestation prev_hash mismatch"))
    ));

    // Replaying identical contestation input MUST fail closed without inflating CONTESTATIONS:
    let tmp_replay = TempDb::new("contestations_replay");
    {
        let ledger = CustodyLedger::open_with_key(&tmp_replay.db_path, key).expect("open");
        let input = ContestationLogInput {
            issuer_pk: [0x11; 32],
            epoch: 1,
            target_seal_hash: [0x21; 32],
            delta_status_zero: true,
            statement: b"unique-contestation".to_vec(),
            signature: [0x31; 64],
        };
        let r1 = ledger.append_contestation(&input).expect("first append");
        assert_eq!(r1.seq, 1);
        assert!(matches!(
            ledger.append_contestation(&input),
            Err(CustodyError::ReplayRejected(_))
        ));
        assert_eq!(ledger.contestation_total().expect("total"), 1);
        ledger.verify_full_chain().expect("full chain ok after replay reject");
    }
}

#[test]
fn missing_meta_heads_on_non_empty_db_fails_closed() {
    let tmp = TempDb::new("missing_heads");
    let key = [0x7E_u8; 32];
    {
        let ledger = CustodyLedger::open_with_key(&tmp.db_path, key).expect("open");
        ledger.append_control(10, 10, b"immutable-1").expect("append");
    }
    {
        let db = Database::open(&tmp.db_path).expect("raw open");
        let mut wtx = db.begin_write().expect("wtx");
        wtx.set_durability(Durability::Immediate);
        {
            let mut meta = wtx.open_table(META).expect("open meta");
            let _ = meta.remove("heads_v1").expect("remove heads");
        }
        wtx.commit().expect("commit");
    }
    assert!(matches!(
        CustodyLedger::open_with_key(&tmp.db_path, key),
        Err(CustodyError::IntegrityCorruption(_))
    ));
}

#[test]
fn commit_control_step_is_atomic_and_verify_r0_snapshot_checks_presence() {
    let tmp = TempDb::new("atomic_commit");
    let key = [0x7F_u8; 32];
    let ledger = CustodyLedger::open_with_key(&tmp.db_path, key).expect("open");
    let sov = [0x11_u8; 32];
    let ucan1 = [0x21_u8; 32];
    let ucan2 = [0x22_u8; 32];

    // Pre-spend ucan1.
    ledger.consume_ucan(&ucan1).expect("spend ucan1");
    // Replayed UCAN must abort without advancing DELEGATION_SEQS or CONTROL_TAPE.
    assert!(matches!(
        ledger.commit_control_step(&sov, 1, &ucan1, 10, 10, b"should-not-commit"),
        Err(CustodyError::ReplayRejected(_))
    ));
    assert_eq!(ledger.delegation_seq(&sov).expect("seq"), 0);
    assert_eq!(ledger.heads().expect("heads").control_total_sealed, 0);

    // Invalid bitemporal order must abort cleanly.
    assert!(matches!(
        ledger.commit_control_step(&sov, 1, &ucan2, 20, 10, b"bad-time"),
        Err(CustodyError::InvalidBitemporalOrder { .. })
    ));
    assert_eq!(ledger.delegation_seq(&sov).expect("seq"), 0);
    assert!(!ledger.is_ucan_spent(&ucan2).expect("ucan2 unspent"));

    // Valid commit advances all three atomically.
    let rec = ledger
        .commit_control_step(&sov, 1, &ucan2, 10, 10, b"ok")
        .expect("commit");
    assert_eq!(rec.seq, 1);
    assert_eq!(ledger.delegation_seq(&sov).expect("seq"), 1);
    assert!(ledger.is_ucan_spent(&ucan2).expect("ucan2 spent"));
    assert_eq!(ledger.heads().expect("heads").control_total_sealed, 1);

    // Snapshot verification rejects absent snapshots without mutating anything.
    assert!(matches!(
        ledger.verify_r0_snapshot(999),
        Err(CustodyError::MissingRecord(_))
    ));
    ledger.create_r0_snapshot(7).expect("snap 7");
    ledger.verify_r0_snapshot(7).expect("snap 7 intact");
}

#[test]
fn commit_control_steps_is_all_or_nothing_across_batch() {
    use stoch_custody::ControlStepCommit;

    let tmp = TempDb::new("atomic_batch");
    let key = [0x8A_u8; 32];
    let ledger = CustodyLedger::open_with_key(&tmp.db_path, key).expect("open");
    let sov = [0x31_u8; 32];
    let ucan1 = [0x41_u8; 32];
    let ucan2 = [0x42_u8; 32];

    // Intra-batch duplicate ucan_cid rolls back step 0 completely.
    let dup_ucan = [
        ControlStepCommit {
            sovereign_id: &sov,
            next_delegation_seq: 1,
            ucan_cid: &ucan1,
            valid_ts: 10,
            tx_ts: 10,
            payload: b"step-0",
        },
        ControlStepCommit {
            sovereign_id: &sov,
            next_delegation_seq: 2,
            ucan_cid: &ucan1,
            valid_ts: 10,
            tx_ts: 10,
            payload: b"step-1-dup",
        },
    ];
    assert!(matches!(
        ledger.commit_control_steps(&dup_ucan),
        Err(CustodyError::ReplayRejected(_))
    ));
    assert_eq!(ledger.delegation_seq(&sov).expect("seq"), 0);
    assert!(!ledger.is_ucan_spent(&ucan1).expect("ucan1 unspent"));
    assert_eq!(ledger.heads().expect("heads").control_total_sealed, 0);

    // Intra-batch non-monotonic delegation_seq rolls back step 0 completely.
    let bad_seq = [
        ControlStepCommit {
            sovereign_id: &sov,
            next_delegation_seq: 2,
            ucan_cid: &ucan1,
            valid_ts: 10,
            tx_ts: 10,
            payload: b"step-0",
        },
        ControlStepCommit {
            sovereign_id: &sov,
            next_delegation_seq: 2,
            ucan_cid: &ucan2,
            valid_ts: 10,
            tx_ts: 10,
            payload: b"step-1-stale-seq",
        },
    ];
    assert!(matches!(
        ledger.commit_control_steps(&bad_seq),
        Err(CustodyError::ReplayRejected(_))
    ));
    assert_eq!(ledger.delegation_seq(&sov).expect("seq"), 0);
    assert!(!ledger.is_ucan_spent(&ucan1).expect("ucan1 unspent"));
    assert!(!ledger.is_ucan_spent(&ucan2).expect("ucan2 unspent"));
    assert_eq!(ledger.heads().expect("heads").control_total_sealed, 0);

    // Valid 2-step batch chains prev_hash and commits both atomically.
    let ok_batch = [
        ControlStepCommit {
            sovereign_id: &sov,
            next_delegation_seq: 1,
            ucan_cid: &ucan1,
            valid_ts: 10,
            tx_ts: 10,
            payload: b"step-0",
        },
        ControlStepCommit {
            sovereign_id: &sov,
            next_delegation_seq: 2,
            ucan_cid: &ucan2,
            valid_ts: 11,
            tx_ts: 11,
            payload: b"step-1",
        },
    ];
    let recs = ledger.commit_control_steps(&ok_batch).expect("batch ok");
    assert_eq!(recs.len(), 2);
    assert_eq!(recs[0].seq, 1);
    assert_eq!(recs[1].seq, 2);
    assert_eq!(recs[1].prev_seq, 1);
    assert_eq!(recs[1].prev_hash, recs[0].seal_hash);
    assert_eq!(ledger.delegation_seq(&sov).expect("seq"), 2);
    assert!(ledger.is_ucan_spent(&ucan1).expect("u1 spent"));
    assert!(ledger.is_ucan_spent(&ucan2).expect("u2 spent"));
    assert_eq!(ledger.heads().expect("heads").control_total_sealed, 2);
}
