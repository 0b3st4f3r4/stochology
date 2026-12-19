# stoch-membrane-daemon/src

## Overview

Stateful local UDS JSON-RPC 2.0 sidecar service (`stoch-membrane-daemon`) binding `stoch-core`, `stoch-crdt`, `stoch-host`, and `stoch-custody` into a single `membrane.*` request surface. The library exposes the method inventory, service constructor, request dispatcher, UDS server, and hex helper; the binary parses operator-supplied environment configuration, builds the state, verifies persisted subsystems, and serves the socket until terminated. All runtime wiring uses only `std`, `rustix`, and `ed25519-dalek`; no external JSON or RPC crate is used.

## Interface

- `[lib.rs:MEMBRANE_METHODS]` Constant inventory of the 28 supported `membrane.*` JSON-RPC methods (`seal_and_step`, `accept_sentence`, `epoch_advance`, `upsert_rehab`, `reconcile_witness`, `dtn_enqueue`, `dtn_pop`, `novelty_submit`/`pop`/`clear`/`rotate_keys`, `halt_release`, `halt_rotate_certifiers`, `allostatic_care_step`, `waiver_register`/`renew`/`clear_breach`, `partition_record`/`clear`, `lineage_exit`, `counter_inductive_reopen`/`close`, `record_basin_receipt`, `submit_contestation`, `pack_level1_cue`, `diagnose_off_path`, `vault_anchor_checkpoint`, `vault_verify_receipt`).
- `[lib.rs:MembraneDaemonState]` Service state holding the durable `CustodyLedger`, replicated `SpentCapabilities`, `OcapPolicyConfig`, `AlgedonicDispatcher`, `RehabLattice` registry, `LeontiefEpochState`, `LockFreeMetrics`, `AlgedonicHaltLatch`, per-subsystem optional gates (novelty gate, vault anchor, allostatic care, waiver ledger, partition guard), attested-issuer sets, session token, and monotonic `dtn_pop_seq`.
- `[lib.rs:MembraneDaemonState::new]` Validates the OCap policy and Ed25519 keys, rejects a `group_vk` equal to `custodian_pk` or either external certifier key, loads the halt latch and active reopen sequence from the ledger, hydrates spent UCANs and persisted epoch/rehab state, and returns a ready state.
- `[lib.rs:MembraneDaemonState::with_attested_dtn_and_novelty]`, `with_attested_issuers`, `with_attested_community_issuers`, `with_attested_sovereigns`, `with_vault_anchor`, `with_attested_watchdogs`, `with_novelty_gate`, `with_allostatic_care`, `with_waiver_ledger`, `with_partition_guard`, `with_waiver_policy`, `with_partition_policy`, `with_attested_external_forums` Builder-style configuration hooks for optional authenticated subsystems and issuer allowlists.
- `[lib.rs:MembraneDaemonState::dispatch_json_rpc_line]` Parses one single-line JSON-RPC 2.0 request object, requires a string `method`, an object `params`, and a 32-byte hex `params.auth_token`, compares the token in constant time, and returns a compact JSON-RPC response line.
- `[lib.rs:MembraneDaemonState::dispatch_method]` Re-checks persisted subsystem configuration before routing to the per-method handler (`handle_seal_and_step`, `handle_accept_sentence`, `handle_epoch_advance`, and the remaining 25 handlers), returning JSON-RPC error `-32601` for unknown methods.
- `[lib.rs:serve_uds]` Verifies persisted subsystem configuration, creates the parent directory (`0o700`), binds the socket (`0o600`), removes a stale socket, checks same-UID peers, and serves up to `MAX_CONCURRENT_CONNS` concurrent connections with short-held dispatch locking.
- `[lib.rs:handle_uds_stream]` Handles one client stream through line-delimited requests with read/write timeouts, skipping blank lines and returning compact response lines.
- `[lib.rs:verify_peer_same_uid]` On Linux, reads `SO_PEERCRED` via `rustix` and rejects peers whose UID differs from the daemon effective UID.
- `[lib.rs:decode_hex_bytes]` Decodes a fixed-length `N`-byte lowercase/uppercase hexadecimal string.
- `[main.rs:main]` Binary entrypoint reading required environment variables (`STOCH_MEMBRANE_DB`, `STOCH_MEMBRANE_SOCK`, `STOCH_MEMBRANE_MAC_KEY_HEX`, `STOCH_MEMBRANE_TOKEN_HEX`, `STOCH_MEMBRANE_GROUP_VK_HEX`, `STOCH_MEMBRANE_CUSTODIAN_PK_HEX`, `STOCH_MEMBRANE_TECH_VERIFIER_PK_HEX`, `STOCH_MEMBRANE_COLL_CERTIFIER_PK_HEX`) and optional configuration (`STOCH_MEMBRANE_ATTESTED_ISSUERS_HEX`, `STOCH_MEMBRANE_COMMUNITY_ISSUERS_HEX`, `STOCH_MEMBRANE_WATCHDOGS_HEX`, `STOCH_MEMBRANE_ATTESTED_SOVEREIGNS_HEX`, `STOCH_MEMBRANE_EXTERNAL_FORUMS_HEX`, `STOCH_MEMBRANE_ALLOSTATIC_CARE`, `STOCH_MEMBRANE_S3_STAR_AUDITOR_PK_HEX`, `STOCH_MEMBRANE_EXTERNAL_CUSTODIANS_HEX`, `STOCH_MEMBRANE_TSA_PK_HEX`, `STOCH_MEMBRANE_VAULT_QUORUM`, `STOCH_MEMBRANE_WAIVER_POLICY`, `STOCH_MEMBRANE_PARTITION_GROUPS_HEX`, `STOCH_MEMBRANE_PARTITION_POLICY`), constructs `MembraneDaemonState`, runs the persisted-subsystem preflight, and calls `serve_uds`.

## Invariants

- `[lib.rs:#![deny(unsafe_code)]]`, `[lib.rs:#![deny(missing_docs)]]`, `[lib.rs:#![deny(clippy::float_arithmetic)]]`, `[lib.rs:#![forbid(clippy::cast_possible_truncation)]]` and the matching crate-level attributes in `[main.rs:#![deny(unsafe_code)]]` forbid unsafe code, undocumented public items, floating-point arithmetic, and truncating casts.
- `[lib.rs:MAX_LINE_BYTES]` Caps one request line at `262_144` bytes (256 KiB) and rejects larger lines with JSON-RPC `-32600`.
- `[lib.rs:MAX_CONCURRENT_CONNS]` Caps concurrent handled UDS connections at `32`; excess peers are closed without dispatch.
- `[lib.rs:IO_TIMEOUT]` Sets both read and write socket timeouts to `5` seconds.
- `[lib.rs:MAX_DAEMON_DTN_PAYLOAD_BYTES]` Caps DTN payloads at `4096` bytes.
- `[lib.rs:MembraneDaemonState::new]` Requires `group_vk`, `custodian_pk`, `technical_verifier_pk`, and `collegiate_certifier_pk` to be valid Ed25519 keys with `group_vk` distinct from the custodian and certifier keys.
- `[lib.rs:MembraneDaemonState::dispatch_json_rpc_line]` Rejects malformed JSON (`-32700`), non-object or method-less requests (`-32600`), non-object params (`-32602`), missing or mismatched `auth_token` (`-32001`), and unconfigured persisted subsystems (`-32003`).
- `[lib.rs:MembraneDaemonState::verify_persisted_subsystems_configured]` Fails closed when persisted ledger records reference subsystems that are not configured, both at startup and before every dispatch.
- `[lib.rs:MembraneDaemonState::dtn_pop_signing_payload]` Builds the domain-separated payload signed by an oversight key distinct from `custodian_pk` to authorize one `dtn_pop` drain at `next_pop_seq`.
- `[main.rs:main]` Requires every mandatory environment variable to be present and non-empty, requires 32-byte hex for keys/tokens, requires 3 comma-separated integers for `STOCH_MEMBRANE_ALLOSTATIC_CARE`, 8 fields for `STOCH_MEMBRANE_WAIVER_POLICY` and `STOCH_MEMBRANE_PARTITION_POLICY`, and pairs `STOCH_MEMBRANE_PARTITION_POLICY` with `STOCH_MEMBRANE_PARTITION_GROUPS_HEX` and `STOCH_MEMBRANE_EXTERNAL_CUSTODIANS_HEX` with `STOCH_MEMBRANE_TSA_PK_HEX`.

## Side Effects

- `[lib.rs:serve_uds]` Creates the socket parent directory, unlinks a stale socket path, binds a Unix sockets, and processes connections on a scoped thread pool.
- `[lib.rs:MembraneDaemonState]` Persists custody records, reopens, contestations, receipts, and snapshots through `CustodyLedger` `redb` transactions.
- `[main.rs:main]` Reads process environment variables, opens the custody database path, binds the UDS path, and writes fatal/preflight/init errors to stderr while exiting with status `1` on failure.

## Verification

- Run: `cd crates/host-workspace && cargo test --offline --locked -p stoch-membrane-daemon`
