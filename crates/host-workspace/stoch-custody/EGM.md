# stoch-custody

## Overview

Host-only bitemporal two-tape custody storage crate in `crates/host-workspace`. It provides persistent `redb` 2PC storage with domain-separated HMAC-SHA256 authentication for control/contingency tapes, counter-inductive reopens, UCAN replay logs, R2 refusals, delegation sequences, and R0 snapshots; integration tests reside in `tests/` (excluded from contract extraction).

## Subdirectories & Boundaries

- `src`: [./src/EGM.md](./src/EGM.md) - `CustodyLedger` implementation, binary record codecs, RFC 2104 HMAC-SHA256 verifier, `CustodyError`, and `redb` table definitions.
