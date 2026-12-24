//! Host cryptographic verifier gating `LeontiefEpochState` epoch advances (`Frente C`).
//!
//! Prevents Byzantine peers from resetting prior axis shortfalls by announcing inflated
//! future epochs without a valid FROST / Ed25519 quorum signature over [`EpochTransitionCert`].

use ed25519_dalek::{Signature, VerifyingKey};
use stoch_crdt::{EpochTransitionCert, LeontiefEpochState};

use crate::HostError;

/// Computes the canonical BLAKE3 `group_vk_digest` committed in [`EpochTransitionCert`].
#[must_use]
pub fn epoch_group_vk_digest(group_vk: &[u8; 32]) -> [u8; 32] {
    *blake3::hash(group_vk).as_bytes()
}

/// Verifies an [`EpochTransitionCert`] against `group_vk` and expected `current_epoch`.
pub fn verify_epoch_transition(
    cert: &EpochTransitionCert,
    group_vk: &[u8; 32],
    current_epoch: u64,
) -> Result<(), HostError> {
    if cert.from_epoch != current_epoch || cert.to_epoch <= current_epoch {
        return Err(HostError::OcapDenied(
            "epoch transition certificate bounds do not match current epoch",
        ));
    }
    if !cert.floors_in_unit_range() {
        return Err(HostError::OcapDenied(
            "epoch transition certificate axis floors out of [0, UNIT]",
        ));
    }
    let expected_digest = epoch_group_vk_digest(group_vk);
    if expected_digest != cert.group_vk_digest {
        return Err(HostError::OcapDenied(
            "epoch transition certificate group_vk_digest mismatch",
        ));
    }
    let vk = VerifyingKey::from_bytes(group_vk).map_err(|_| HostError::MalformedSignature)?;
    let sig = Signature::from_bytes(&cert.quorum_sig);
    vk.verify_strict(&cert.canonical_payload(), &sig)
        .map_err(|_| HostError::MalformedSignature)
}

/// Merges `incoming` into `local`, requiring a verified [`EpochTransitionCert`] strictly
/// advancing `incoming.epoch > local.epoch` and matching the certified axis floors.
pub fn advance_epoch_verified(
    local: &mut LeontiefEpochState,
    incoming: &LeontiefEpochState,
    cert: Option<&EpochTransitionCert>,
    group_vk: &[u8; 32],
) -> Result<(), HostError> {
    if incoming.epoch <= local.epoch {
        return Err(HostError::OcapDenied(
            "epoch advance requires strictly increasing epoch with EpochTransitionCert",
        ));
    }
    let cert = cert.ok_or(HostError::OcapDenied(
        "epoch advance requires an EpochTransitionCert",
    ))?;
    if cert.to_epoch != incoming.epoch {
        return Err(HostError::OcapDenied(
            "epoch transition certificate target mismatch",
        ));
    }
    if cert.min_s_epi != incoming.min_s_epi
        || cert.min_s_vital != incoming.min_s_vital
        || cert.min_s_gov != incoming.min_s_gov
    {
        return Err(HostError::OcapDenied(
            "epoch transition certificate axis floors mismatch",
        ));
    }
    verify_epoch_transition(cert, group_vk, local.epoch)?;
    local.join_if_authorized(incoming, true)?;
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    use ed25519_dalek::{Signer, SigningKey};

    #[test]
    fn advance_epoch_verified_blocks_forged_jumps_and_accepts_signed_quorum_cert() {
        let group_sk = SigningKey::from_bytes(&[0x77; 32]);
        let group_vk = group_sk.verifying_key().to_bytes();
        let group_digest: [u8; 32] = *blake3::hash(&group_vk).as_bytes();

        let mut local = LeontiefEpochState::new(3, 450_000, 700_000, 800_000);
        let forged = LeontiefEpochState::new(u64::MAX, 1_000_000, 1_000_000, 1_000_000);

        assert!(matches!(
            advance_epoch_verified(&mut local, &forged, None, &group_vk),
            Err(HostError::OcapDenied(_))
        ));
        assert_eq!(local.epoch, 3);
        assert_eq!(local.min_s_epi, 450_000);

        // Same-epoch unauthenticated poisoning (cert = None) is rejected.
        let same_epoch_poison = LeontiefEpochState::new(3, i64::MIN, 700_000, 800_000);
        assert!(matches!(
            advance_epoch_verified(&mut local, &same_epoch_poison, None, &group_vk),
            Err(HostError::OcapDenied(_))
        ));
        assert_eq!(local.min_s_epi, 450_000);

        let mut bad_cert = EpochTransitionCert {
            from_epoch: 3,
            to_epoch: 4,
            min_s_epi: 950_000,
            min_s_vital: 950_000,
            min_s_gov: 950_000,
            group_vk_digest: group_digest,
            tx_ts: 900,
            quorum_sig: [0xAA; 64],
        };
        let next = LeontiefEpochState::new(4, 950_000, 950_000, 950_000);
        assert!(matches!(
            advance_epoch_verified(&mut local, &next, Some(&bad_cert), &group_vk),
            Err(HostError::MalformedSignature)
        ));
        assert_eq!(local.epoch, 3);

        bad_cert.quorum_sig = group_sk.sign(&bad_cert.canonical_payload()).to_bytes();

        // Tampered incoming floors under a genuine cert are rejected.
        let tampered_floors = LeontiefEpochState::new(4, 1_000_000, 950_000, 950_000);
        assert!(matches!(
            advance_epoch_verified(&mut local, &tampered_floors, Some(&bad_cert), &group_vk),
            Err(HostError::OcapDenied(_))
        ));
        assert_eq!(local.epoch, 3);

        // Out-of-range floors even with valid signature are rejected.
        let mut oob_cert = EpochTransitionCert {
            from_epoch: 3,
            to_epoch: 4,
            min_s_epi: 1_000_001,
            min_s_vital: 950_000,
            min_s_gov: 950_000,
            group_vk_digest: group_digest,
            tx_ts: 900,
            quorum_sig: [0; 64],
        };
        oob_cert.quorum_sig = group_sk.sign(&oob_cert.canonical_payload()).to_bytes();
        let oob_next = LeontiefEpochState::new(4, 1_000_001, 950_000, 950_000);
        assert!(matches!(
            advance_epoch_verified(&mut local, &oob_next, Some(&oob_cert), &group_vk),
            Err(HostError::OcapDenied(_))
        ));
        assert_eq!(local.epoch, 3);

        advance_epoch_verified(&mut local, &next, Some(&bad_cert), &group_vk)
            .expect("valid signed cert advances epoch");
        assert_eq!(local.epoch, 4);
        assert_eq!(local.leontief_floor(), 950_000);
    }
}
