# stoch-crdt/src

## Overview

Dependency-free `#![no_std]` (`extern crate alloc;`) integer-only CRDT module (`[../Cargo.toml:package]`) implementing monotonic epoch/capability join-semilattices, revocable rehabilitation lattices, cross-witness equivocation reconciliation, degree-lie proof verification, and priority store-carry DTN queues.

## Interface

- `[lib.rs:UNIT]`: `pub const UNIT: i64 = 1_000_000` (fixed-point `1.0` in millionths).
- `[lib.rs:CrdtError]`: `pub enum CrdtError { InvalidDomain(&'static str), CapacityFull, QuorumViolation(&'static str) }`.
- `[lib.rs:JoinSemilattice]`: `pub trait JoinSemilattice { fn join(&mut self, other: &Self); }`.
- `[lib.rs:SpentCapabilities]`: G-Set of spent `[u8; 32]` capability IDs (`new`, `consume`, `is_spent`, `len`, `is_empty`, `JoinSemilattice`).
- `[lib.rs:LeontiefEpochState]`: Epoch-keyed minimum axis state `{ epoch, min_s_epi, min_s_vital, min_s_gov, spent_capabilities }` with `new`, `leontief_floor`, and `JoinSemilattice`.
- `[lib.rs:ExilePhase]`: Ordered enum `Quarantined < Canary < Pharmacovigilance < Active` with `has_witness_power` and `conductance_cap_millionths`.
- `[lib.rs:RehabPolicy]`: Threshold and vigil parameters `{ q_fraud, q_rehab, t_base }` with `new`, `new_byzantine`, `vigil_duration`, and `validate_graph_floor`.
- `[lib.rs:RehabLattice]`: Revocable rehabilitation lattice (`new_active`, `new_active_for`, `at_state`, `subject_id`, `generation`, `phase`, `attested_fraud_count`, `witness_weight`, `vote_quarantine`, `vote_quarantine_verified`, `vote_advance`, `vote_advance_verified`, `apply_quorum`, `join_checked`, `join_with_policy`, `Default`, `JoinSemilattice`).
- `[lib.rs:SignedWitness]`: Attestation `{ issuer, subject, epoch, conductance_millionths, digest }` with `ensure_non_self`.
- `[lib.rs:EquivocationCertificate]`: Ordered proof `{ issuer, subject, epoch, claim_a, claim_b }` with `from_claims` and `verify`.
- `[lib.rs:WitnessOutcome]`: `Consistent { median_millionths }` or `Conflicted { conservative_min_millionths, certificates }`.
- `[lib.rs:cross_witness_reconcile]`, `[lib.rs:cross_witness_reconcile_quorum]`, `[lib.rs:cross_witness_median]`: Cross-witness reconciliation functions returning `Result<WitnessOutcome | i64, CrdtError>`.
- `[lib.rs:DegreeLieProof]`: Neighbor-count fraud proof `{ accused, epoch, claimed_deg, witnessed_neighbors, witnesses }` with `verify` and `verify_active`.
- `[lib.rs:StoreCarryBundle]`, `[lib.rs:StoreCarryQueue]`: Bounded DTN bundle `{ payload, expiry_epoch, urgent }` and queue (`new`, `len`, `is_empty`, `utilization_millionths`, `purge_expired`, `enqueue`, `pop_ready`).

## Invariants

- `[lib.rs:#![no_std]]`: Zero external crate dependencies; `#![deny(unsafe_code)]`, `#![deny(missing_docs)]`, `#![deny(clippy::float_arithmetic)]`, and `#![forbid(clippy::cast_possible_truncation)]`.
- `[lib.rs:SpentCapabilities::consume]`: Monotonic G-Set; `consume` returns `true` only on first insertion and `join` takes set union.
- `[lib.rs:LeontiefEpochState::join]`: Higher `epoch` overwrites `(epoch, min_s_epi, min_s_vital, min_s_gov)`; equal `epoch` takes component-wise `min`; `spent_capabilities` always merges by union; `leontief_floor` returns `min(min_s_epi, min_s_vital, min_s_gov)`.
- `[lib.rs:ExilePhase]`: `has_witness_power` is `true` strictly for `Active`; `conductance_cap_millionths` maps `Active -> 1_000_000`, `Pharmacovigilance -> 350_000`, `Canary -> 50_000`, `Quarantined -> 0`.
- `[lib.rs:RehabPolicy::new]`: Enforces `0 < q_fraud < q_rehab` and `t_base > 0`; `new_byzantine` enforces `max_byzantine + 1 <= q_fraud < q_rehab`; `vigil_duration` returns `0` for generation `0` and checked `t_base * 2^(generation - 1)` for `generation >= 1`; `validate_graph_floor` enforces `min_degree >= 2 * max_byzantine + 2`, `num_nodes >= 2 * max_byzantine + 3`, `max_byzantine + 1 <= q_fraud <= min_degree - max_byzantine + 1`, and `q_fraud + 1 <= q_rehab <= min_degree - max_byzantine`.
- `[lib.rs:RehabLattice::vote_quarantine]` & `[lib.rs:RehabLattice::vote_advance]`: Both reject self-votes (`voter_id == subject_id`); quarantine permanently appends `fraud_digest` and advances to `(generation + 1, Quarantined)` at `q_fraud` distinct votes; advance moves strictly `Quarantined -> Canary -> Pharmacovigilance -> Active` at `q_rehab` distinct votes, gating `Pharmacovigilance -> Active` on `vigil_ticks >= vigil_duration(generation)`.
- `[lib.rs:RehabLattice::vote_quarantine_verified]` & `[lib.rs:RehabLattice::vote_advance_verified]`: Reject voters whose `ExilePhase` lacks `has_witness_power()`.
- `[lib.rs:RehabLattice::apply_quorum]` & `[lib.rs:RehabLattice::join]`: `apply_quorum` excludes `subject_id` votes before replaying escalations and advances; `join` merges matching `subject_id` by lexicographic max `(generation, phase)` and set unions, using deterministic `subject_id` tie-break on mismatch whereas `join_checked`/`join_with_policy` return `Err(InvalidDomain)`.
- `[lib.rs:SignedWitness::ensure_non_self]` & `[lib.rs:EquivocationCertificate::from_claims]`: Reject `issuer == subject`; `from_claims` orders `claim_a <= claim_b` and `verify` rejects `claim_a == claim_b`.
- `[lib.rs:cross_witness_reconcile]`, `[lib.rs:cross_witness_reconcile_quorum]`, `[lib.rs:cross_witness_median]`: Filter to `(subject, epoch)`, reject `issuer == subject`, ignore non-`Active` issuers, require `>= 1` active issuer (`>= 2 * max_byzantine + 1` for quorum), return `Conflicted` with certificates and minimum claim if any issuer has `> 1` distinct `(conductance_millionths, digest)`, else return lower median `values[(len - 1) / 2]`; `cross_witness_median` errors on `Conflicted`.
- `[lib.rs:DegreeLieProof::verify]`: Requires `q_fraud > 0`, excludes `accused` from `witnesses` and `witnessed_neighbors`, requires distinct witnesses `>= q_fraud` (`Active`-filtered in `verify_active`), and requires distinct corroborated neighbors `> claimed_deg`.
- `[lib.rs:StoreCarryQueue::new]`, `[lib.rs:StoreCarryQueue::enqueue]`, `[lib.rs:StoreCarryQueue::pop_ready]`: Enforce `1 <= shed_threshold <= capacity`; purge expired bundles (`expiry_epoch < now_epoch`) before enqueue/pop; reject already-expired incoming bundles; shed non-urgent bundles at `len >= shed_threshold`; when full (`len >= capacity`), evict the oldest non-urgent bundle for `urgent` arrivals or return `CapacityFull`; prioritize oldest `urgent` pop when `len >= shed_threshold`.

## Side Effects

- None

## Verification

- Run: `cargo test --offline -p stoch-crdt`
