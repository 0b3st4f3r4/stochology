# stoch-custody

## Overview

Host-only bitemporal two-tape custody storage crate in `crates/host-workspace`. It provides persistent 12-table `redb` 2PC storage with domain-separated RFC 2104 HMAC-SHA256 authentication for control/contingency tapes, counter-inductive reopens and per-seal reopen counts, UCAN replay logs, R2 refusals, delegation sequences, and R0 snapshots; integration tests reside in `tests/` (excluded from contract extraction).

## Subdirectories & Boundaries

- `src`: [./src/EGM.md](./src/EGM.md) - `CustodyLedger` implementation, binary record codecs, RFC 2104 HMAC-SHA256 verifier, `CustodyError`, and 12 `redb` table definitions.
