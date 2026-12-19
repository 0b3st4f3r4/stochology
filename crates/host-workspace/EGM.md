# host-workspace

## Overview

Host-side Cargo workspace (`crates/host-workspace`) grouping the five host crates (`stoch-aot`, `stoch-custody`, `stoch-host`, `stoch-membrane-daemon`, `stoch-proptest`) outside the Pure TCB workspace. Together these packages handle offline deterministic Wasmtime `.cwasm` precompilation, persistent `redb` 2PC HMAC-SHA256 custody storage, operational host governance/cryptography/telemetry/watchdogs, the local UDS JSON-RPC membrane sidecar, and property-based cross-crate verification.

## Subdirectories & Boundaries

- `stoch-aot`: [./stoch-aot/EGM.md](./stoch-aot/EGM.md) - Deterministic offline Wasmtime `.cwasm` precompiler binary (`stoch_aot_repro`) reporting SHA-256 and BLAKE3 digests.
- `stoch-custody`: [./stoch-custody/EGM.md](./stoch-custody/EGM.md) - Persistent 12-table `redb` 2PC two-tape bitemporal custody storage with RFC 2104 HMAC-SHA256 authentication and anti-churn reopens.
- `stoch-host`: [./stoch-host/EGM.md](./stoch-host/EGM.md) - Host governance, FROST Ed25519 single-use nonce store, OCap firewall, strict HSM seam, HyParView 2PC overlay, lock-free OpenMetrics, Level 1/2 disclosure, and solar watchdog.
- `stoch-membrane-daemon`: [./stoch-membrane-daemon/EGM.md](./stoch-membrane-daemon/EGM.md) - Local UDS JSON-RPC 2.0 `membrane.*` sidecar binding `stoch-core`, `stoch-crdt`, `stoch-host`, and `stoch-custody` over same-UID sockets.
- `stoch-proptest`: [./stoch-proptest/EGM.md](./stoch-proptest/EGM.md) - Host-only property-based testing harness crate over `stoch-core`, `stoch-abi`, `stoch-math`, `stoch-crdt`, `stoch-custody`, and `stoch-host`.
