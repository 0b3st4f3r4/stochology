# stoch-crdt/src

## Overview

Dependency-free `#![no_std]` (`extern crate alloc;`) integer-only CRDT module (`[../Cargo.toml:package]`) implementing monotonic epoch/capability join-semilattices, revocable rehabilitation lattices, cross-witness equivocation reconciliation, degree-lie proof verification, and priority store-carry DTN queues.

## Interface

- `[lib.rs:UNIT]`: `pub const UNIT: i64 = 1_000_000` (fixed-point `1.0` in millionths).
- `[lib.rs:CrdtError]`: `pub enum CrdtError { InvalidDomain(&'static str), CapacityFull, QuorumViolation(&'static str) }`.
- `[lib.rs:JoinSemilattice]`: `pub trait JoinSemilattice { fn join(&mut self, other: &Self); }`.
- `[lib.rs:pub use]`: Re-exports `DegreeLieProof`, `StoreCarryBundle`, `StoreCarryQueue`, `LeontiefEpochState`, `SpentCapabilities`, `ExilePhase`, `RehabLattice`, `RehabPolicy`, `cross_witness_median`, `cross_witness_reconcile`, `cross_witness_reconcile_audited`, `cross_witness_reconcile_quorum`, `cross_witness_reconcile_quorum_audited`, `EquivocationCertificate`, `SignedWitness`, `WitnessAuditReport`, `WitnessDiscard`, `WitnessDiscardReason`, and `WitnessOutcome`.
- `[epoch.rs:DOMAIN_EPOCH_CERT]`: `pub const DOMAIN_EPOCH_CERT: &[u8] = b"STOCH_EPOCH_CERT_V2"`.
- `[epoch.rs:EpochTransitionCert]`: Quorum-signed epoch certificate `{ from_epoch, to_epoch, min_s_epi, min_s_vital, min_s_gov, group_vk_digest, tx_ts, quorum_sig }` with `floors_in_unit_range` and 99-byte `canonical_payload`.
- `[epoch.rs:SpentCapabilities]`: G-Set of spent `[u8; 32]` capability IDs (`new`, `consume`, `is_spent`, `len`, `is_empty`, `JoinSemilattice`).
- `[epoch.rs:LeontiefEpochState]`: Epoch-keyed minimum axis state `{ epoch, min_s_epi, min_s_vital, min_s_gov, spent_capabilities }` with `new`, `leontief_floor`, `join_if_authorized`, and `JoinSemilattice`.
- `[rehab.rs:ExilePhase]`: Ordered enum `Quarantined < Canary < Pharmacovigilance < Active` with `has_witness_power` and `conductance_cap_millionths`.
- `[rehab.rs:RehabPolicy]`: Threshold and vigil parameters `{ q_fraud, q_rehab, t_base }` with `new`, `new_byzantine`, `vigil_duration`, and `validate_graph_floor`.
- `[rehab.rs:RehabLattice]`: Revocable rehabilitation lattice (`new_active`, `new_active_for`, `at_state`, `at_state_for`, `subject_id`, `generation`, `phase`, `attested_fraud_count`, `witness_weight`, `vote_quarantine`, `vote_quarantine_verified`, `vote_advance`, `vote_advance_verified`, `apply_quorum`, `join_checked`, `join_with_policy`, `Default`, `JoinSemilattice`).
- `[witness.rs:SignedWitness]`: Attestation `{ issuer, subject, epoch, conductance_millionths, digest }` with `ensure_non_self`.
- `[witness.rs:EquivocationCertificate]`: Ordered proof `{ issuer, subject, epoch, claim_a, claim_b }` with `from_claims` and `verify`.
- `[witness.rs:WitnessOutcome]`: `Consistent { median_millionths }` or `Conflicted { conservative_min_millionths, certificates }`.
- `[witness.rs:WitnessDiscardReason]`, `[witness.rs:WitnessDiscard]`, `[witness.rs:WitnessAuditReport]`: Explicit exclusion reason (`WrongSubject | WrongEpoch | InactivePhase(ExilePhase)`), discard record `{ issuer, subject, epoch, reason }`, and combined `{ outcome, discards }` audit report.
- `[witness.rs:cross_witness_reconcile]`, `[witness.rs:cross_witness_reconcile_quorum]`, `[witness.rs:cross_witness_median]`, `[witness.rs:cross_witness_reconcile_audited]`, `[witness.rs:cross_witness_reconcile_quorum_audited]`: Cross-witness reconciliation functions returning `Result<WitnessOutcome | i64, CrdtError>` or `WitnessAuditReport`.
- `[degree.rs:DegreeLieProof]`: Neighbor-count fraud proof `{ accused, epoch, claimed_deg, witnessed_neighbors, witnesses }` with `verify` and `verify_active`.
- `[dtn.rs:StoreCarryBundle]`, `[dtn.rs:StoreCarryQueue]`: Bounded DTN bundle `{ payload, expiry_epoch, urgent }` and queue (`new`, `len`, `is_empty`, `utilization_millionths`, `purge_expired`, `enqueue`, `pop_ready`).

## Invariants

- `[lib.rs:#![no_std]]`: Zero external crate dependencies (`[../Cargo.toml:package]`); `#![deny(unsafe_code)]`, `#![deny(missing_docs)]`, `#![deny(clippy::float_arithmetic)]`, and `#![forbid(clippy::cast_possible_truncation)]`.
- `[epoch.rs:SpentCapabilities::consume]`: Monotonic G-Set; `consume` returns `true` only on first insertion and `join` takes set union.
- `[epoch.rs:LeontiefEpochState::join]`: Higher `epoch` overwrites `(epoch, min_s_epi, min_s_vital, min_s_gov)`; equal `epoch` takes component-wise `min`; `spent_capabilities` always merges by union; `leontief_floor` returns `min(min_s_epi, min_s_vital, min_s_gov)`; `join_if_authorized` rejects out-of-range (`< 0` or `> UNIT`) axis floors and unverified `other.epoch > self.epoch` transitions.
- `[epoch.rs:EpochTransitionCert::floors_in_unit_range]`: Enforces all three signed axis floors lie in `[0, UNIT]` across the 99-byte `STOCH_EPOCH_CERT_V2` preimage.
- `[rehab.rs:ExilePhase]`: `has_witness_power` is `true` strictly for `Active`; `conductance_cap_millionths` maps `Active -> UNIT`, `Pharmacovigilance -> 350_000`, `Canary -> 50_000`, `Quarantined -> 0`.
- `[rehab.rs:RehabPolicy::new]`: Enforces `0 < q_fraud < q_rehab` and `t_base > 0`; `new_byzantine` enforces `max_byzantine + 1 <= q_fraud < q_rehab`; `vigil_duration` returns `0` for generation `0` and checked `t_base * 2^(generation - 1)` for `generation >= 1`; `validate_graph_floor` enforces `min_degree >= 2 * max_byzantine + 2`, `num_nodes >= 2 * max_byzantine + 3`, `max_byzantine + 1 <= q_fraud <= min_degree - max_byzantine + 1`, and `q_fraud + 1 <= q_rehab <= min_degree - max_byzantine`.
- `[rehab.rs:RehabLattice::vote_quarantine]` & `[rehab.rs:RehabLattice::vote_advance]`: Both reject self-votes (`voter_id == subject_id`); quarantine inserts `fraud_digest` into `attested_fraud_logs` (before checking `generation + 1` overflow) and advances to `(generation + 1, Quarantined)` at `q_fraud` distinct votes; advance moves strictly `Quarantined -> Canary -> Pharmacovigilance -> Active` at `q_rehab` distinct votes, gating `Pharmacovigilance -> Active` on `vigil_ticks >= vigil_duration(generation)`.
- `[rehab.rs:RehabLattice::vote_quarantine_verified]` & `[rehab.rs:RehabLattice::vote_advance_verified]`: Reject voters whose `ExilePhase` lacks `has_witness_power()`.
- `[rehab.rs:RehabLattice::apply_quorum]` & `[rehab.rs:RehabLattice::join]`: `apply_quorum` replays non-self fraud escalations while `count >= q_fraud` and advances phases while `count >= q_rehab` (halting before `Active` if `observed_vigil_ticks < vigil_duration(generation)`); `join` merges matching `subject_id` by lexicographic max `(generation, phase)` and set unions, using deterministic `subject_id` tie-break on mismatch whereas `join_checked`/`join_with_policy` return `Err(InvalidDomain)`.
- `[witness.rs:SignedWitness::ensure_non_self]` & `[witness.rs:EquivocationCertificate::from_claims]`: Reject `issuer == subject`; `from_claims` orders `claim_a <= claim_b` and `verify` rejects `claim_a == claim_b`.
- `[witness.rs:cross_witness_reconcile]`, `[witness.rs:cross_witness_reconcile_quorum]`, `[witness.rs:cross_witness_median]`, `[witness.rs:cross_witness_reconcile_audited]`, `[witness.rs:cross_witness_reconcile_quorum_audited]`: Filter to `(subject, epoch)` (recording `WrongSubject` / `WrongEpoch` discards in audited variants), reject any matching `issuer == subject` regardless of `ExilePhase`, record `InactivePhase` discards and skip non-`Active` issuers, require `>= 1` active issuer (`>= 2 * max_byzantine + 1` for quorum), return `Conflicted` with certificates and minimum claim if any issuer has `> 1` distinct `(conductance_millionths, digest)`, else return lower median `values[(len - 1) / 2]`; `cross_witness_median` errors on `Conflicted`.
- `[degree.rs:DegreeLieProof::verify]`: Requires `q_fraud > 0`, excludes `accused` from `witnesses` and `witnessed_neighbors`, requires distinct witnesses `>= q_fraud` (`Active`-filtered in `verify_active`), and requires distinct corroborated neighbors `> claimed_deg`.
- `[dtn.rs:StoreCarryQueue::new]`, `[dtn.rs:StoreCarryQueue::enqueue]`, `[dtn.rs:StoreCarryQueue::pop_ready]`: Enforce `1 <= shed_threshold <= capacity`; purge expired bundles (`expiry_epoch < now_epoch`) before enqueue/pop; reject already-expired incoming bundles; shed non-urgent bundles at `len >= shed_threshold`; when full (`len >= capacity`), evict the oldest non-urgent bundle for `urgent` arrivals or return `CapacityFull`; prioritize oldest `urgent` pop when `len >= shed_threshold`.

## Side Effects

- `[dtn.rs:StoreCarryQueue::purge_expired]`, `[dtn.rs:StoreCarryQueue::enqueue]`, `[dtn.rs:StoreCarryQueue::pop_ready]`: Mutate the in-memory `VecDeque` (`self.items`) in place.
- `[epoch.rs:SpentCapabilities::consume]`, `[epoch.rs:SpentCapabilities::join]`, `[epoch.rs:LeontiefEpochState::join]`: Mutate in-memory `BTreeSet` / epoch fields on `self` in place.
- `[rehab.rs:RehabLattice::vote_quarantine]`, `[rehab.rs:RehabLattice::vote_advance]`, `[rehab.rs:RehabLattice::apply_quorum]`, `[rehab.rs:RehabLattice::join_checked]`, `[rehab.rs:RehabLattice::join_with_policy]`, `[rehab.rs:JoinSemilattice::join]`: Mutate in-memory `RehabLattice` state and `BTreeSet` logs/votes on `self` in place (zero I/O, clock, or global state effects).

## Verification

- Run: `cargo test --offline -p stoch-crdt` (workspace: `cargo test --offline && cargo clippy --workspace --all-targets --offline -- -D warnings`)
