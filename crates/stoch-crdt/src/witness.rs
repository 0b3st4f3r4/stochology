//! Coordinator-free 1-hop witness reconciliation and equivocation certificates.

use alloc::collections::{BTreeMap, BTreeSet};
use alloc::vec::Vec;

use crate::{CrdtError, ExilePhase};

/// Fixed canonical byte length of [`SignedWitness::canonical_payload`].
pub const WITNESS_PAYLOAD_LEN: usize = 112;

/// Signed neighbor health witness receipt excluding self-attestation.
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub struct SignedWitness {
    /// Neighbor identifier authoring the witness statement.
    pub issuer: [u8; 32],
    /// Target peer being witnessed.
    pub subject: [u8; 32],
    /// Epoch for which conductance is attested.
    pub epoch: u64,
    /// Witnessed peer conductance or health score in millionths.
    pub conductance_millionths: i64,
    /// Content digest binding the attested state payload.
    pub digest: [u8; 32],
}

impl SignedWitness {
    /// Validates that a receipt is not a self-report (`issuer != subject`).
    pub fn ensure_non_self(&self) -> Result<(), CrdtError> {
        if self.issuer == self.subject {
            Err(CrdtError::QuorumViolation("self-report witness rejected"))
        } else {
            Ok(())
        }
    }

    /// Serializes the canonical 112-byte witness signing payload (`issuer || subject || epoch || conductance || digest`).
    #[must_use]
    pub fn canonical_payload(&self) -> [u8; WITNESS_PAYLOAD_LEN] {
        let mut out = [0u8; WITNESS_PAYLOAD_LEN];
        out[0..32].copy_from_slice(&self.issuer);
        out[32..64].copy_from_slice(&self.subject);
        out[64..72].copy_from_slice(&self.epoch.to_le_bytes());
        out[72..80].copy_from_slice(&self.conductance_millionths.to_le_bytes());
        out[80..112].copy_from_slice(&self.digest);
        out
    }
}

/// Self-verifying certificate proving a single witness issued conflicting claims
/// for `(subject, epoch)` across partitioned logs.
///
/// Claims are stored in canonical `(claim_a < claim_b)` order so identical
/// conflicting receipts produce identical certificates regardless of arrival order.
#[derive(Clone, Copy, PartialEq, Eq, PartialOrd, Ord, Debug)]
pub struct EquivocationCertificate {
    /// Equivocating issuer identifier.
    pub issuer: [u8; 32],
    /// Subject peer identifier.
    pub subject: [u8; 32],
    /// Epoch in which conflicting receipts were authored.
    pub epoch: u64,
    /// Lexicographically smaller `(conductance_millionths, digest)` claim.
    pub claim_a: (i64, [u8; 32]),
    /// Lexicographically larger `(conductance_millionths, digest)` claim.
    pub claim_b: (i64, [u8; 32]),
}

impl EquivocationCertificate {
    /// Constructs a canonically ordered equivocation certificate from two conflicting claims.
    pub fn from_claims(
        issuer: [u8; 32],
        subject: [u8; 32],
        epoch: u64,
        first: (i64, [u8; 32]),
        second: (i64, [u8; 32]),
    ) -> Result<Self, CrdtError> {
        let (claim_a, claim_b) = match first.cmp(&second) {
            core::cmp::Ordering::Less => (first, second),
            core::cmp::Ordering::Greater => (second, first),
            core::cmp::Ordering::Equal => {
                return Err(CrdtError::QuorumViolation(
                    "equivocation certificate requires canonical claim_a < claim_b",
                ));
            }
        };
        let cert = Self {
            issuer,
            subject,
            epoch,
            claim_a,
            claim_b,
        };
        cert.verify()?;
        Ok(cert)
    }

    /// Verifies that the certificate is non-self and pairs two strictly distinct,
    /// canonically ordered claims (`claim_a < claim_b`).
    pub fn verify(&self) -> Result<(), CrdtError> {
        if self.issuer == self.subject {
            return Err(CrdtError::QuorumViolation(
                "equivocation certificate cannot cite self-attestation",
            ));
        }
        if self.claim_a >= self.claim_b {
            return Err(CrdtError::QuorumViolation(
                "equivocation certificate requires canonical claim_a < claim_b",
            ));
        }
        Ok(())
    }
}

/// Paraconsistent witness reconciliation outcome separating locally consistent
/// quorums (`circ A`) from partitioned conflict states (`Both`) carrying proofs.
#[derive(Clone, PartialEq, Eq, Debug)]
pub enum WitnessOutcome {
    /// All active witnesses for `(subject, epoch)` are locally consistent; holds lower median.
    Consistent {
        /// Lower median conductance in millionths across active witnesses.
        median_millionths: i64,
    },
    /// Active witness equivocation occurred; holds conservative minimum and self-verifying proofs.
    Conflicted {
        /// Conservative component-wise minimum across all observed active claims (no LWW erasure).
        conservative_min_millionths: i64,
        /// Canonical self-verifying certificates documenting each detected equivocation.
        certificates: Vec<EquivocationCertificate>,
    },
}

/// Cause recorded when a candidate witness receipt is excluded from active quorum folding.
#[derive(Clone, Copy, PartialEq, Eq, PartialOrd, Ord, Debug)]
pub enum WitnessDiscardReason {
    /// Receipt targets a subject different from the reconciliation target.
    WrongSubject,
    /// Receipt pertains to an epoch different from the queried epoch.
    WrongEpoch,
    /// Issuer currently lacks active witness power under the rehabilitation lattice.
    InactivePhase(ExilePhase),
}

/// Explicit record of a discarded candidate witness receipt.
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub struct WitnessDiscard {
    /// Issuer identifier on the discarded receipt.
    pub issuer: [u8; 32],
    /// Subject identifier on the discarded receipt.
    pub subject: [u8; 32],
    /// Epoch on the discarded receipt.
    pub epoch: u64,
    /// Deterministic reason the receipt was excluded from active folding.
    pub reason: WitnessDiscardReason,
}

/// Complete audit output of cross-witness reconciliation, pairing the outcome
/// with every non-silent receipt exclusion record.
#[derive(Clone, PartialEq, Eq, Debug)]
pub struct WitnessAuditReport {
    /// Quorum-checked reconciliation outcome (`Consistent`, `Conflicted`, or `Err`).
    pub outcome: Result<WitnessOutcome, CrdtError>,
    /// Ordered log of excluded receipts (wrong subject, wrong epoch, or inactive phase).
    pub discards: Vec<WitnessDiscard>,
}

enum IssuerClaims {
    Single(i64, [u8; 32]),
    Multi(BTreeSet<(i64, [u8; 32])>),
}

impl IssuerClaims {
    fn insert(&mut self, claim: (i64, [u8; 32])) {
        match self {
            IssuerClaims::Single(v, d) if *v == claim.0 && *d == claim.1 => {}
            IssuerClaims::Single(v, d) => {
                let mut set = BTreeSet::new();
                set.insert((*v, *d));
                set.insert(claim);
                *self = IssuerClaims::Multi(set);
            }
            IssuerClaims::Multi(set) => {
                set.insert(claim);
            }
        }
    }
}

fn reconcile_with_quorum_audited(
    subject: &[u8; 32],
    epoch: u64,
    min_issuers: usize,
    receipts: &[(&SignedWitness, ExilePhase)],
) -> WitnessAuditReport {
    let mut discards = Vec::new();
    let mut per_issuer: BTreeMap<[u8; 32], IssuerClaims> = BTreeMap::new();
    for (receipt, issuer_phase) in receipts {
        if receipt.subject != *subject {
            discards.push(WitnessDiscard {
                issuer: receipt.issuer,
                subject: receipt.subject,
                epoch: receipt.epoch,
                reason: WitnessDiscardReason::WrongSubject,
            });
            continue;
        }
        if receipt.epoch != epoch {
            discards.push(WitnessDiscard {
                issuer: receipt.issuer,
                subject: receipt.subject,
                epoch: receipt.epoch,
                reason: WitnessDiscardReason::WrongEpoch,
            });
            continue;
        }
        if let Err(err) = receipt.ensure_non_self() {
            return WitnessAuditReport {
                outcome: Err(err),
                discards,
            };
        }
        if !issuer_phase.has_witness_power() {
            discards.push(WitnessDiscard {
                issuer: receipt.issuer,
                subject: receipt.subject,
                epoch: receipt.epoch,
                reason: WitnessDiscardReason::InactivePhase(*issuer_phase),
            });
            continue;
        }
        let claim = (receipt.conductance_millionths, receipt.digest);
        match per_issuer.get_mut(&receipt.issuer) {
            Some(claims) => claims.insert(claim),
            None => {
                per_issuer.insert(receipt.issuer, IssuerClaims::Single(claim.0, claim.1));
            }
        }
    }
    if per_issuer.is_empty() && min_issuers <= 1 {
        return WitnessAuditReport {
            outcome: Err(CrdtError::QuorumViolation(
                "no active cross-witness receipts available",
            )),
            discards,
        };
    }
    if per_issuer.len() < min_issuers {
        return WitnessAuditReport {
            outcome: Err(CrdtError::QuorumViolation(
                "active neighbor witness count below 2f + 1",
            )),
            discards,
        };
    }

    let mut certificates = Vec::new();
    let mut values = Vec::with_capacity(per_issuer.len());
    let mut global_min = i64::MAX;

    for (issuer, claims) in &per_issuer {
        match claims {
            IssuerClaims::Single(v, _) => {
                global_min = global_min.min(*v);
                if certificates.is_empty() {
                    values.push(*v);
                }
            }
            IssuerClaims::Multi(set) => {
                let mut iter = set.iter();
                if let Some(&first) = iter.next() {
                    global_min = global_min.min(first.0);
                    for &other in iter {
                        global_min = global_min.min(other.0);
                        match EquivocationCertificate::from_claims(
                            *issuer, *subject, epoch, first, other,
                        ) {
                            Ok(cert) => certificates.push(cert),
                            Err(err) => {
                                return WitnessAuditReport {
                                    outcome: Err(err),
                                    discards,
                                }
                            }
                        }
                    }
                }
            }
        }
    }

    let outcome = if !certificates.is_empty() {
        Ok(WitnessOutcome::Conflicted {
            conservative_min_millionths: global_min,
            certificates,
        })
    } else {
        let mid = (values.len() - 1) / 2;
        let (_, &mut median_millionths, _) = values.select_nth_unstable(mid);
        Ok(WitnessOutcome::Consistent { median_millionths })
    };

    WitnessAuditReport { outcome, discards }
}

fn reconcile_with_quorum(
    subject: &[u8; 32],
    epoch: u64,
    min_issuers: usize,
    receipts: &[(&SignedWitness, ExilePhase)],
) -> Result<WitnessOutcome, CrdtError> {
    reconcile_with_quorum_audited(subject, epoch, min_issuers, receipts).outcome
}

/// Reconciles neighbor health receipts for `(subject, epoch)` without erasing dissent.
///
/// Enforces:
/// 1. Self-reports (`issuer == subject`) are rejected;
/// 2. Only peers currently in [`ExilePhase::Active`] contribute witness readings;
/// 3. Conflicting claims from the same `issuer` surface as [`WitnessOutcome::Conflicted`]
///    carrying canonical [`EquivocationCertificate`]s and a conservative minimum rather than
///    a last-write-wins overwrite.
pub fn cross_witness_reconcile(
    subject: &[u8; 32],
    epoch: u64,
    receipts: &[(&SignedWitness, ExilePhase)],
) -> Result<WitnessOutcome, CrdtError> {
    reconcile_with_quorum(subject, epoch, 1, receipts)
}

/// Quorum-enforcing variant of [`cross_witness_reconcile`] requiring at least `2 * max_byzantine + 1`
/// distinct active neighbor issuers for `(subject, epoch)`.
pub fn cross_witness_reconcile_quorum(
    subject: &[u8; 32],
    epoch: u64,
    max_byzantine: usize,
    receipts: &[(&SignedWitness, ExilePhase)],
) -> Result<WitnessOutcome, CrdtError> {
    let required = max_byzantine
        .checked_mul(2)
        .and_then(|v| v.checked_add(1))
        .ok_or(CrdtError::InvalidDomain("witness quorum overflow"))?;
    reconcile_with_quorum(subject, epoch, required, receipts)
}

/// Audited variant of [`cross_witness_reconcile`] returning every excluded receipt alongside the outcome.
pub fn cross_witness_reconcile_audited(
    subject: &[u8; 32],
    epoch: u64,
    receipts: &[(&SignedWitness, ExilePhase)],
) -> WitnessAuditReport {
    reconcile_with_quorum_audited(subject, epoch, 1, receipts)
}

/// Audited variant of [`cross_witness_reconcile_quorum`] returning every excluded receipt alongside the quorum outcome.
pub fn cross_witness_reconcile_quorum_audited(
    subject: &[u8; 32],
    epoch: u64,
    max_byzantine: usize,
    receipts: &[(&SignedWitness, ExilePhase)],
) -> WitnessAuditReport {
    let Some(required) = max_byzantine.checked_mul(2).and_then(|v| v.checked_add(1)) else {
        return WitnessAuditReport {
            outcome: Err(CrdtError::InvalidDomain("witness quorum overflow")),
            discards: Vec::new(),
        };
    };
    reconcile_with_quorum_audited(subject, epoch, required, receipts)
}

/// Computes the lower median conductance for `subject` at `epoch` from neighbor receipts.
///
/// Enforces three invariants:
/// 1. Self-reports (`issuer == subject`) are rejected;
/// 2. Only peers currently in [`ExilePhase::Active`] contribute non-zero witness weight;
/// 3. Conflicting claims by the same `issuer` for `(subject, epoch)` raise an equivocation error.
pub fn cross_witness_median(
    subject: &[u8; 32],
    epoch: u64,
    receipts: &[(&SignedWitness, ExilePhase)],
) -> Result<i64, CrdtError> {
    match cross_witness_reconcile(subject, epoch, receipts)? {
        WitnessOutcome::Consistent { median_millionths } => Ok(median_millionths),
        WitnessOutcome::Conflicted { .. } => Err(CrdtError::QuorumViolation(
            "equivocating witness receipts from same issuer in epoch",
        )),
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn id(byte: u8) -> [u8; 32] {
        [byte; 32]
    }

    #[test]
    fn cross_witness_excludes_self_probation_and_equivocation() {
        let target = id(10);
        let w_self = SignedWitness {
            issuer: target,
            subject: target,
            epoch: 5,
            conductance_millionths: 999_999,
            digest: id(1),
        };
        assert!(matches!(w_self.ensure_non_self(), Err(CrdtError::QuorumViolation(_))));

        let w1 = SignedWitness {
            issuer: id(1),
            subject: target,
            epoch: 5,
            conductance_millionths: 400_000,
            digest: id(11),
        };
        let w2 = SignedWitness {
            issuer: id(2),
            subject: target,
            epoch: 5,
            conductance_millionths: 800_000,
            digest: id(12),
        };
        let w3_probation = SignedWitness {
            issuer: id(3),
            subject: target,
            epoch: 5,
            conductance_millionths: 50_000,
            digest: id(13),
        };

        let med = cross_witness_median(
            &target,
            5,
            &[
                (&w1, ExilePhase::Active),
                (&w2, ExilePhase::Active),
                (&w3_probation, ExilePhase::Pharmacovigilance),
                (&w3_probation, ExilePhase::Canary),
            ],
        )
        .expect("median");
        assert_eq!(med, 400_000);

        let w2_equiv = SignedWitness {
            issuer: id(2),
            subject: target,
            epoch: 5,
            conductance_millionths: 100_000,
            digest: id(99),
        };
        assert!(matches!(
            cross_witness_median(
                &target,
                5,
                &[(&w1, ExilePhase::Active), (&w2, ExilePhase::Active), (&w2_equiv, ExilePhase::Active)],
            ),
            Err(CrdtError::QuorumViolation(_))
        ));

        let outcome = cross_witness_reconcile(
            &target,
            5,
            &[(&w1, ExilePhase::Active), (&w2, ExilePhase::Active), (&w2_equiv, ExilePhase::Active)],
        )
        .expect("reconciles into conflicted outcome");
        match outcome {
            WitnessOutcome::Conflicted {
                conservative_min_millionths,
                certificates,
            } => {
                assert_eq!(conservative_min_millionths, 100_000);
                assert_eq!(certificates.len(), 1);
                assert_eq!(certificates[0].issuer, id(2));
                assert_eq!(certificates[0].verify(), Ok(()));
            }
            WitnessOutcome::Consistent { .. } => panic!("expected conflicted witness outcome"),
        }

        assert!(matches!(
            cross_witness_reconcile_quorum(
                &target,
                5,
                1,
                &[(&w1, ExilePhase::Active), (&w2, ExilePhase::Active)],
            ),
            Err(CrdtError::QuorumViolation(_))
        ));
        let w3 = SignedWitness {
            issuer: id(3),
            subject: target,
            epoch: 5,
            conductance_millionths: 700_000,
            digest: id(30),
        };
        assert!(matches!(
            cross_witness_reconcile_quorum(
                &target,
                5,
                1,
                &[(&w1, ExilePhase::Active), (&w2, ExilePhase::Active), (&w3, ExilePhase::Active)],
            ),
            Ok(WitnessOutcome::Consistent { median_millionths: 700_000 })
        ));
    }

    #[test]
    fn equivocation_certificate_rejects_non_canonical_ordering() {
        let non_canonical = EquivocationCertificate {
            issuer: id(1),
            subject: id(2),
            epoch: 7,
            claim_a: (800_000, id(2)),
            claim_b: (100_000, id(1)),
        };
        assert!(matches!(
            non_canonical.verify(),
            Err(CrdtError::QuorumViolation(_))
        ));

        let equal = EquivocationCertificate {
            issuer: id(1),
            subject: id(2),
            epoch: 7,
            claim_a: (500_000, id(1)),
            claim_b: (500_000, id(1)),
        };
        assert!(matches!(
            equal.verify(),
            Err(CrdtError::QuorumViolation(_))
        ));
    }

    #[test]
    fn audited_reconcile_records_all_discard_reasons_without_silently_dropping() {
        let target = id(10);
        let other = id(99);
        let w_wrong_subject = SignedWitness {
            issuer: id(1),
            subject: other,
            epoch: 5,
            conductance_millionths: 900_000,
            digest: id(1),
        };
        let w_wrong_epoch = SignedWitness {
            issuer: id(2),
            subject: target,
            epoch: 4,
            conductance_millionths: 900_000,
            digest: id(2),
        };
        let w_inactive_canary = SignedWitness {
            issuer: id(3),
            subject: target,
            epoch: 5,
            conductance_millionths: 50_000,
            digest: id(3),
        };
        let w_inactive_quarantined = SignedWitness {
            issuer: id(4),
            subject: target,
            epoch: 5,
            conductance_millionths: 10_000,
            digest: id(4),
        };
        let w_active = SignedWitness {
            issuer: id(5),
            subject: target,
            epoch: 5,
            conductance_millionths: 650_000,
            digest: id(5),
        };

        let report = cross_witness_reconcile_audited(
            &target,
            5,
            &[
                (&w_wrong_subject, ExilePhase::Active),
                (&w_wrong_epoch, ExilePhase::Active),
                (&w_inactive_canary, ExilePhase::Canary),
                (&w_inactive_quarantined, ExilePhase::Quarantined),
                (&w_active, ExilePhase::Active),
            ],
        );
        assert_eq!(
            report.outcome,
            Ok(WitnessOutcome::Consistent {
                median_millionths: 650_000,
            })
        );
        assert_eq!(
            report.discards,
            alloc::vec![
                WitnessDiscard {
                    issuer: id(1),
                    subject: other,
                    epoch: 5,
                    reason: WitnessDiscardReason::WrongSubject,
                },
                WitnessDiscard {
                    issuer: id(2),
                    subject: target,
                    epoch: 4,
                    reason: WitnessDiscardReason::WrongEpoch,
                },
                WitnessDiscard {
                    issuer: id(3),
                    subject: target,
                    epoch: 5,
                    reason: WitnessDiscardReason::InactivePhase(ExilePhase::Canary),
                },
                WitnessDiscard {
                    issuer: id(4),
                    subject: target,
                    epoch: 5,
                    reason: WitnessDiscardReason::InactivePhase(ExilePhase::Quarantined),
                },
            ]
        );

        let quorum_fail = cross_witness_reconcile_quorum_audited(
            &target,
            5,
            1,
            &[
                (&w_inactive_canary, ExilePhase::Pharmacovigilance),
                (&w_active, ExilePhase::Active),
            ],
        );
        assert!(matches!(
            quorum_fail.outcome,
            Err(CrdtError::QuorumViolation(_))
        ));
        assert_eq!(quorum_fail.discards.len(), 1);
        assert_eq!(
            quorum_fail.discards[0].reason,
            WitnessDiscardReason::InactivePhase(ExilePhase::Pharmacovigilance)
        );

        let w_self = SignedWitness {
            issuer: target,
            subject: target,
            epoch: 5,
            conductance_millionths: 999_999,
            digest: id(6),
        };
        let self_fail = cross_witness_reconcile_audited(
            &target,
            5,
            &[
                (&w_wrong_epoch, ExilePhase::Active),
                (&w_self, ExilePhase::Quarantined),
            ],
        );
        assert!(matches!(
            self_fail.outcome,
            Err(CrdtError::QuorumViolation(_))
        ));
        assert_eq!(self_fail.discards.len(), 1);
        assert_eq!(self_fail.discards[0].reason, WitnessDiscardReason::WrongEpoch);

        let payload = w_active.canonical_payload();
        assert_eq!(&payload[0..32], &id(5));
        assert_eq!(&payload[32..64], &target);
        assert_eq!(&payload[64..72], &5_u64.to_le_bytes());
        assert_eq!(&payload[72..80], &650_000_i64.to_le_bytes());
        assert_eq!(&payload[80..112], &id(5));
    }

    #[test]
    fn equivocation_ordering_duplicate_receipts_and_quorum_bounds() {
        let issuer = id(10);
        let subject = id(20);
        let low = (100_000, id(1));
        let high = (200_000, id(2));

        let cert_asc = EquivocationCertificate::from_claims(issuer, subject, 3, low, high)
            .expect("ascending distinct claims");
        assert_eq!(cert_asc.claim_a, low);
        assert_eq!(cert_asc.claim_b, high);

        let cert_desc = EquivocationCertificate::from_claims(issuer, subject, 3, high, low)
            .expect("descending distinct claims canonicalized");
        assert_eq!(cert_desc.claim_a, low);
        assert_eq!(cert_desc.claim_b, high);

        assert!(matches!(
            EquivocationCertificate::from_claims(issuer, subject, 3, low, low),
            Err(CrdtError::QuorumViolation(_))
        ));

        let w1 = SignedWitness {
            issuer,
            subject,
            epoch: 3,
            conductance_millionths: 500_000,
            digest: id(1),
        };
        let w1_dup = w1;
        let dup_report = reconcile_with_quorum_audited(
            &subject,
            3,
            1,
            &[(&w1, ExilePhase::Active), (&w1_dup, ExilePhase::Active)],
        );
        assert_eq!(
            dup_report.outcome,
            Ok(WitnessOutcome::Consistent {
                median_millionths: 500_000,
            })
        );

        let w1_diff_digest = SignedWitness {
            digest: id(2),
            ..w1
        };
        let diff_digest_report = reconcile_with_quorum_audited(
            &subject,
            3,
            1,
            &[
                (&w1, ExilePhase::Active),
                (&w1_diff_digest, ExilePhase::Active),
            ],
        );
        match diff_digest_report.outcome {
            Ok(WitnessOutcome::Conflicted { certificates, .. }) => {
                assert_eq!(certificates.len(), 1);
            }
            other => panic!("expected conflicted outcome on digest mismatch, got {other:?}"),
        }

        let w1_diff_val = SignedWitness {
            conductance_millionths: 400_000,
            ..w1
        };
        let diff_val_report = reconcile_with_quorum_audited(
            &subject,
            3,
            1,
            &[(&w1, ExilePhase::Active), (&w1_diff_val, ExilePhase::Active)],
        );
        match diff_val_report.outcome {
            Ok(WitnessOutcome::Conflicted { certificates, .. }) => {
                assert_eq!(certificates.len(), 1);
            }
            other => panic!("expected conflicted outcome on value mismatch, got {other:?}"),
        }

        let empty_min1 = reconcile_with_quorum_audited(&subject, 3, 1, &[]);
        assert_eq!(
            empty_min1.outcome,
            Err(CrdtError::QuorumViolation(
                "no active cross-witness receipts available"
            ))
        );

        let empty_min2 = reconcile_with_quorum_audited(&subject, 3, 2, &[]);
        assert_eq!(
            empty_min2.outcome,
            Err(CrdtError::QuorumViolation(
                "active neighbor witness count below 2f + 1"
            ))
        );
    }
}
