# stoch-membrane-daemon

## Overview

Host-only local Unix Domain Socket (UDS) JSON-RPC 2.0 membrane sidecar crate in `crates/host-workspace`. It bridges OpenClaw Gateway hooks (`membrane.*` methods) with `stoch-core`, `stoch-crdt`, `stoch-host`, and `stoch-custody` over a same-UID `0o600` socket inside a `0o700` directory, without adding external runtime or serialization dependencies. The crate ships one library and one binary target (`stoch-membrane-daemon`, `publish = false`); tests are inline `#[cfg(test)]` modules.

## Subdirectories & Boundaries

- `src`: [./src/EGM.md](./src/EGM.md) - `MembraneDaemonState` service state, the 28-method `membrane.*` JSON-RPC dispatcher, UDS server loop, zero-dependency JSON parser, and the `stoch-membrane-daemon` binary entrypoint.
