# stoch-host

## Overview

Host governance, threshold cryptography, object-capability firewall, HSM verification seam, peer overlay, and solar watchdog crate in `crates/host-workspace`. It loads policy from `host.toml` (`DEFAULT_HOST_TOML`), exposes optional `simulated-hsm-ffi` C-ABI fault-injection hooks, and delegates durable custody and core evaluation to `stoch-custody` and `stoch-core`; integration tests reside in `tests/` (excluded from contract extraction).

## Subdirectories & Boundaries

- `src`: [./src/EGM.md](./src/EGM.md) - Host modules (`config`, `disclosure`, `emergency`, `frost`, `governance`, `hsm`, `hyparview`, `metrics`, `ocap`, `solar`), `HostError`, and `RetrospectiveAudit`.
