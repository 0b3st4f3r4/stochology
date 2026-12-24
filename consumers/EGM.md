# ABI Cross-Engine Parity Consumers (`consumers`)

## Overview

Cross-engine consumer reference witnesses exercising the `crates/stoch-abi` ABI v1 across WebAssembly (`target/wasm32-unknown-unknown/release/stoch_abi.wasm`) and native `cdylib` (`target/release/libstoch_abi.so`) against `crates/stoch-core/vectors.kv` and `crates/stoch-vectors/fixture.toml`. Alongside the standalone Node.js / V8 witness (`node/`) and the independent Rust / Wasmtime witness in `crates/host-workspace/stoch-aot/`, this directory hosts isolated `worker_threads` WebWorker (`webworker/`), pure Python 3.12 stdlib (`python/`), and C11 `dlopen` (`c/`) reference consumers enforcing 60-vector parity, `AxisMask`/`binding_set_within`, ex-post diagnostic separation, and 14-point divergence mutation kills.

## Subdirectories & Boundaries

- `node`: [./node/EGM.md](./node/EGM.md) - Standalone Node.js consumer (`run.mjs`) that verifies the fixture SHA-256 digest, checks row expressibility on the 7-slot guard wire (`DECLARED_SKIPS` `a10`, `a11`), and asserts exact canonical output parity across `step`, `accept`, `diagnose`, and `seal`.
- `webworker`: [./webworker/EGM.md](./webworker/EGM.md) - Isolated Node `worker_threads` / WebWorker ABI v1 reference consumer (`worker.mjs`, `run.mjs`, `mutation.mjs`) enforcing linear-memory isolation across structured-clone messaging, 60-row `vectors.kv` parity, `AxisMask`/`binding_set_within` parity, frozen ex-post diagnostic views, and 14-point mutation checks.
- `python`: [./python/EGM.md](./python/EGM.md) - Pure Python 3.12 stdlib `ctypes` consumer (`adapter.py`, `run.py`, `test_consumer.py`, `mutation.py`) driving `libstoch_abi.so` with exact ABI v1 struct codecs, 60-row `vectors.kv` parity, `AxisMask`/`binding_set_within` parity, frozen `DiagnosisView` separation, and 14-point mutation checks.
- `c`: [./c/EGM.md](./c/EGM.md) - C11 `dlopen` consumer (`stoch_abi.h`, `run.c`, `Makefile`, `mutation.py`) driving `libstoch_abi.so` with `_Static_assert` struct size/offset pins, 60-row `vectors.kv` parity, `AxisMask`/`binding_set_within` parity, opaque `const stoch_diagnosis_view_t` separation, `E_CALLER_CONTRACT` pointer checks, and 14-point mutation checks.
