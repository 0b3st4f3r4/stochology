//! Coordinator-free 1-hop witness reconciliation and equivocation certificates.

use alloc::collections::{BTreeMap, BTreeSet};
use alloc::vec::Vec;

use crate::{CrdtError, ExilePhase};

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
        let (claim_a, claim_b) = if second < first {
            (second, first)
        } else {
            (first, second)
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

fn reconcile_with_quorum(
    subject: &[u8; 32],
    epoch: u64,
    min_issuers: usize,
    receipts: &[(&SignedWitness, ExilePhase)],
) -> Result<WitnessOutcome, CrdtError> {
    let mut per_issuer: BTreeMap<[u8; 32], IssuerClaims> = BTreeMap::new();
    for (receipt, issuer_phase) in receipts {
        if receipt.subject != *subject || receipt.epoch != epoch {
            continue;
        }
        receipt.ensure_non_self()?;
        if !issuer_phase.has_witness_power() {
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
        return Err(CrdtError::QuorumViolation(
            "no active cross-witness receipts available",
        ));
    }
    if per_issuer.len() < min_issuers {
        return Err(CrdtError::QuorumViolation(
            "active neighbor witness count below 2f + 1",
        ));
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
                        certificates.push(EquivocationCertificate::from_claims(
                            *issuer, *subject, epoch, first, other,
                        )?);
                    }
                }
            }
        }
    }

    if !certificates.is_empty() {
        return Ok(WitnessOutcome::Conflicted {
            conservative_min_millionths: global_min,
            certificates,
        });
    }

    let mid = (values.len() - 1) / 2;
    let (_, &mut median_millionths, _) = values.select_nth_unstable(mid);
    Ok(WitnessOutcome::Consistent { median_millionths })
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
}
