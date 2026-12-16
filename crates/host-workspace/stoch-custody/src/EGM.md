# stoch-custody/src

## Overview

Host-only bitemporal two-tape custody storage engine backed by `redb` two-phase commit (2PC) transactions and domain-separated RFC 2104 HMAC-SHA256 authentication. It persists append-only control and contingency tapes, counter-inductive reopen logs with per-seal count tracking and exponential anti-churn escrow enforcement, single-use UCAN replay protection, R2 refusal tracking, monotonic delegation sequences, R0 snapshots/rollbacks, external `FPIC` reception-basin receipts (`BASIN_RECEIPTS`), durable frontline contestations (`CONTESTATIONS`), and authenticated custody heads across 11 `redb` tables.

## Interface

- `[lib.rs:CustodyLedger]` Core persistent custody ledger handle wrapping `redb::Database` and `Zeroizing<[u8; 32]>` MAC key, with methods:
  - `[lib.rs:CustodyLedger::open_with_key]` Opens or creates the `redb` database at `path` using a 32-byte HMAC key, initializing all 11 tables and zeroed heads if absent.
  - `[lib.rs:CustodyLedger::heads]` Reads and verifies the current `CustodyHeads`.
  - `[lib.rs:CustodyLedger::append_control]` Appends an authenticated bitemporal record to `CONTROL_TAPE`.
  - `[lib.rs:CustodyLedger::append_contingency]` Appends an authenticated bitemporal record to `CONTINGENCY_TAPE`.
  - `[lib.rs:CustodyLedger::read_control]` Reads and verifies a record by sequence from `CONTROL_TAPE`.
  - `[lib.rs:CustodyLedger::read_contingency]` Reads and verifies a record by sequence from `CONTINGENCY_TAPE`.
  - `[lib.rs:CustodyLedger::consume_ucan]` Atomically marks a 32-byte `ucan_id` as spent in `SPENT_UCANS`, rejecting duplicates.
  - `[lib.rs:CustodyLedger::is_ucan_spent]` Checks and verifies whether `ucan_id` is recorded in `SPENT_UCANS`.
  - `[lib.rs:CustodyLedger::refuse_r2_target]` Records an R2 target refusal in `REFUSED_R2_TARGETS`.
  - `[lib.rs:CustodyLedger::is_r2_refused]` Checks and verifies whether `target_id` is in `REFUSED_R2_TARGETS`.
  - `[lib.rs:CustodyLedger::unrefuse_r2_target]` Removes an existing verified refusal from `REFUSED_R2_TARGETS`.
  - `[lib.rs:CustodyLedger::delegation_seq]` Reads and verifies the current delegation sequence for `sovereign_id` (0 if absent).
  - `[lib.rs:CustodyLedger::advance_delegation_seq]` Strictly advances a sovereign's delegation sequence in `DELEGATION_SEQS`.
  - `[lib.rs:CustodyLedger::create_r0_snapshot]` Seals an authenticated `R0_SNAPSHOTS` entry capturing current active heads.
  - `[lib.rs:CustodyLedger::rollback_r0]` Rewinds active control/contingency heads to a verified R0 snapshot while preserving sealed records and replay logs.
  - `[lib.rs:CustodyLedger::append_counter_inductive_reopen]` Appends an escrowed counter-inductive reopen record to `REOPEN_LOG` linked to a prior control record and increments `REOPEN_COUNTS`.
  - `[lib.rs:CustodyLedger::read_reopen]` Reads and verifies a record by sequence from `REOPEN_LOG`.
  - `[lib.rs:CustodyLedger::verify_full_chain]` Audits all 11 tables end-to-end for HMAC tags, contiguous 1-based sequences, `REOPEN_COUNTS` parity, snapshot consistency, `BASIN_RECEIPTS`, `CONTESTATIONS`, and hash backlinks.
  - `[lib.rs:CustodyLedger::record_basin_attestation]`, `[lib.rs:CustodyLedger::read_basin_attestation]`, `[lib.rs:CustodyLedger::is_basin_attested]` Persists, reads, and verifies active non-self `FPIC` reception-basin receipts in `BASIN_RECEIPTS`.
  - `[lib.rs:CustodyLedger::append_contestation]`, `[lib.rs:CustodyLedger::read_contestation]` Appends and reads sequential `delta_status_zero` contestations in `CONTESTATIONS`.
  - `[lib.rs:CustodyLedger::compact]` Compacts the underlying `redb` database file to reclaim freelist pages while preserving all authenticated custody invariants.
- `[codec.rs:TapeRecord]` (re-exported via `[lib.rs:TapeRecord]`) Decoded, verified tape record (`seq`, `valid_ts`, `tx_ts`, `prev_seq`, `prev_hash`, `payload`, `seal_hash`).
- `[codec.rs:CounterInductiveReopen]` (re-exported via `[lib.rs:CounterInductiveReopen]`) Decoded, verified counter-inductive reopen record (`seq`, `valid_ts`, `tx_ts`, `escrow_deposit`, `prior_control_seq`, `prior_control_hash`, `prev_seq`, `prev_hash`, `rationale`, `seal_hash`).
- `[codec.rs:CustodyHeads]` (re-exported via `[lib.rs:CustodyHeads]`) Active heads and total seal counters (`control_active_seq`, `control_total_sealed`, `contingency_active_seq`, `contingency_total_sealed`, `reopen_total`).
- `[error.rs:CustodyError]` (re-exported via `[lib.rs:CustodyError]`) Error enum (`InvalidBitemporalOrder`, `IntegrityCorruption`, `MissingRecord`, `DuplicateSnapshot`, `ReplayRejected`, `ZeroEscrow`, `EmptyRationale`, `ReopenPrecedesPriorSeal`, `InsufficientReopenEscrow`, `Overflow`, `Storage`).
- `[tables.rs:CONTROL_TAPE]`, `[tables.rs:CONTINGENCY_TAPE]`, `[tables.rs:REOPEN_LOG]`, `[tables.rs:SPENT_UCANS]`, `[tables.rs:REFUSED_R2_TARGETS]`, `[tables.rs:R0_SNAPSHOTS]`, `[tables.rs:DELEGATION_SEQS]`, `[tables.rs:REOPEN_COUNTS]`, `[tables.rs:BASIN_RECEIPTS]`, `[tables.rs:CONTESTATIONS]`, `[tables.rs:META]` (all re-exported in `[lib.rs]`) `redb::TableDefinition` constants for the 11 custody tables.

## Invariants

- `[lib.rs:#![deny(unsafe_code)]]` Enforces `#![deny(unsafe_code)]`, `#![deny(missing_docs)]`, `#![deny(clippy::float_arithmetic)]`, and `#![forbid(clippy::cast_possible_truncation)]`.
- `[lib.rs:begin_durable_write_on]` All write transactions enforce `Durability::Immediate` and `set_two_phase_commit(true)`.
- `[tables.rs:DOMAIN_CONTROL]`, `[tables.rs:DOMAIN_CONTINGENCY]`, `[tables.rs:DOMAIN_REOPEN]`, `[tables.rs:DOMAIN_REOPEN_COUNT]`, `[tables.rs:DOMAIN_UCAN]`, `[tables.rs:DOMAIN_R2_REFUSAL]`, `[tables.rs:DOMAIN_DELEG_SEQ]`, `[tables.rs:DOMAIN_SNAPSHOT]`, `[tables.rs:DOMAIN_BASIN_RECEIPT]`, `[tables.rs:DOMAIN_CONTESTATION_LOG]`, `[tables.rs:DOMAIN_META]` Every persisted record kind uses a distinct versioned HMAC-SHA256 domain separation prefix.
- `[codec.rs:ensure_bitemporal]` Enforces `valid_ts <= tx_ts`, returning `CustodyError::InvalidBitemporalOrder` otherwise (`[lib.rs:CustodyLedger::append_tape]`, `[lib.rs:CustodyLedger::append_counter_inductive_reopen]`).
- `[codec.rs:verify_prev_link]` Enforces lineage backlink integrity: `prev_seq == 0` requires `prev_hash == [0_u8; 32]`; otherwise `prev_seq < current_seq` and the prior `seal_hash` must match `prev_hash`.
- `[codec.rs:decode_tape_record]` Enforces `payload.len()` fits in `u32` (`[codec.rs:compute_tape_hash]`), exact record length `68 + payload_len + 32` (`>= 100`), `seq == expected_seq`, `valid_ts <= tx_ts`, and constant-time HMAC verification via `[hmac_sha256.rs:ct_eq]`.
- `[codec.rs:decode_reopen_record]` Enforces `rationale.len()` fits in `u32` (`[codec.rs:compute_reopen_hash]`), exact record length `116 + r_len + 32` (`>= 148`), `seq == expected_seq`, `escrow_deposit != 0`, `prior_control_seq != 0`, `valid_ts <= tx_ts`, and constant-time HMAC verification under `DOMAIN_REOPEN`.
- `[codec.rs:decode_heads]` and `[codec.rs:decode_snapshot]` Enforce exact 72-byte heads and 120-byte snapshot layouts (`snapshot_id == expected_id`) with constant-time `[hmac_sha256.rs:ct_eq]` HMAC-SHA256 verification.
- `[codec.rs:verify_tag]`, `[codec.rs:verify_deleg_seq]`, and `[codec.rs:decode_reopen_count]` Enforce constant-time key-tag checks and 40-byte `(u64 LE + 32-byte HMAC-SHA256)` layouts under `DOMAIN_DELEG_SEQ` and `DOMAIN_REOPEN_COUNT`.
- `[hmac_sha256.rs:Sha256::update]` Enforces checked `u64` bit-length accumulation (`CustodyError::Overflow` on overflow); `[hmac_sha256.rs:hmac_sha256]` implements RFC 2104 64-byte block key normalization; `[hmac_sha256.rs:ct_eq]` compares 32-byte tags in constant time via `subtle::ConstantTimeEq`.
- `[lib.rs:CustodyLedger::append_tape]` Increments sequence via `checked_add(1)`, chains `prev_seq`/`prev_hash` to the active head, and updates both `*_total_sealed` and `*_active_seq`.
- `[lib.rs:CustodyLedger::consume_ucan]` Rejects already-spent UCANs (after verifying the stored tag) with `CustodyError::ReplayRejected`.
- `[lib.rs:CustodyLedger::advance_delegation_seq]` Rejects `next_seq <= current` with `CustodyError::ReplayRejected`.
- `[lib.rs:CustodyLedger::create_r0_snapshot]` Rejects duplicate `snapshot_id` with `CustodyError::DuplicateSnapshot` and binds snapshots to verified active tape seal hashes.
- `[lib.rs:CustodyLedger::rollback_r0]` Rewinds only `control_active_seq` and `contingency_active_seq` to a verified snapshot (verifying matching seal hashes) while preserving `*_total_sealed`, `reopen_total`, `SPENT_UCANS`, `REFUSED_R2_TARGETS`, `REOPEN_LOG`, `REOPEN_COUNTS`, and all sealed tape records.
- `[lib.rs:CustodyLedger::append_counter_inductive_reopen]` Enforces `escrow_deposit > 0` (`ZeroEscrow`), non-whitespace `rationale` (`EmptyRationale`), valid `prior_control_seq >= 1` (`MissingRecord`), causal non-precedence `valid_ts >= prior_control.valid_ts && tx_ts >= prior_control.tx_ts` (`ReopenPrecedesPriorSeal`), exponential anti-churn escrow `escrow_deposit >= 1_u64 << r_same_seal.min(20)` (`InsufficientReopenEscrow`), and `REOPEN_COUNTS` parity.
- `[lib.rs:CustodyLedger::verify_full_chain]` Verifies all HMAC tags, `active_seq <= total_sealed`, contiguous `1..=total` chains (`verify_tape_chain`), `REOPEN_COUNTS` vs `REOPEN_LOG` parity, snapshot consistency (`verify_snapshot_head`), `BASIN_RECEIPTS`, `CONTESTATIONS`, and prior control references across all 11 tables.

## Side Effects

- `[lib.rs:CustodyLedger::open_with_key]` Creates or opens the `redb` file at `path`, initializes all 11 tables, and writes zeroed `META_HEADS_KEY` via 2PC immediate write transaction if absent; `[lib.rs:CustodyLedger]` zeroizes `mac_key` on drop via `Zeroizing<[u8; 32]>`.
- `[lib.rs:CustodyLedger::append_control]` and `[lib.rs:CustodyLedger::append_contingency]` Insert encoded `TapeRecord` entries into `CONTROL_TAPE` or `CONTINGENCY_TAPE` and update `META_HEADS_KEY` in `META` with 2PC immediate durability.
- `[lib.rs:CustodyLedger::consume_ucan]` Inserts `(ucan_id, tag)` into `SPENT_UCANS` with 2PC immediate durability.
- `[lib.rs:CustodyLedger::refuse_r2_target]` and `[lib.rs:CustodyLedger::unrefuse_r2_target]` Insert or delete entries in `REFUSED_R2_TARGETS` with 2PC immediate durability.
- `[lib.rs:CustodyLedger::advance_delegation_seq]` Inserts or updates `(sovereign_id, encoded)` in `DELEGATION_SEQS` with 2PC immediate durability.
- `[lib.rs:CustodyLedger::create_r0_snapshot]` Inserts `(snapshot_id, encoded)` into `R0_SNAPSHOTS` with 2PC immediate durability.
- `[lib.rs:CustodyLedger::rollback_r0]` Overwrites `META_HEADS_KEY` in `META` with rewound active heads using 2PC immediate durability.
- `[lib.rs:CustodyLedger::append_counter_inductive_reopen]` Updates `REOPEN_COUNTS`, inserts `(new_seq, bytes)` into `REOPEN_LOG`, and increments `reopen_total` in `META_HEADS_KEY` with 2PC immediate durability.
- `[lib.rs:CustodyLedger::compact]` Rewrites/reclaims freelist pages in the `redb` file on disk via `Database::compact()`.
- `[lib.rs:CustodyLedger::heads]`, `read_control`, `read_contingency`, `is_ucan_spent`, `is_r2_refused`, `delegation_seq`, `read_reopen`, `verify_full_chain` Read from the `redb` database.
- `[hmac_sha256.rs:Sha256::drop]` and `[hmac_sha256.rs:hmac_sha256]` Zeroize internal SHA-256 state, 64-byte block buffer, and derived key/pad buffers via `zeroize`.

## Verification

- Run: `cargo build --release --offline --locked -p stoch-abi --target wasm32-unknown-unknown && (cd crates/host-workspace && cargo test --offline --locked && cargo test --offline --locked -p stoch-host --features simulated-hsm-ffi && cargo test --doc --offline --locked -p stoch-host)`
