# Consumer B — Isolated WebWorker / `worker_threads` ABI v3 Witness (a test double)

**This consumer is a zero-dependency test double built to rehearse the ABI v3 boundary inside an isolated Node `worker_threads` worker; it is not a product or host application.**

```bash
node consumers/webworker/run.mjs [--wasm PATH] [--vectors PATH]
node consumers/webworker/mutation.mjs
```

## Architecture and Isolation Guarantees

- **Worker-only WASM instantiation (`worker.mjs`)**: `stoch_abi.wasm` is compiled and instantiated exclusively inside the `!isMainThread` `worker_threads` worker. Only structured-clone RPC messages cross the boundary; `WebAssembly.Memory` and its backing `ArrayBuffer` never leave the worker.
- **Handshake and digest enforcement**: `openWorker` rejects modules with imports (`E_IMPORTS_PRESENT`), missing exports (`E_MISSING_EXPORT`), `abi_version !== 3n` (`E_ABI_VERSION`), or `vectors_hash` SHA-256 mismatch (`E_DIGEST_MISMATCH`).
- **`AxisMask` and `bindingSetWithin` parity**: `diagnose` computes `bindingMask` inside the worker and `worker.bindingSetWithin(diagnosis, fwerBand)` asserts worker-to-host parity across `AxisMask.EPI` (`1`), `AxisMask.VITAL` (`2`), and `AxisMask.GOV` (`4`).
- **Ex-post diagnostic-vs-control separation**: `worker.diagnose` returns an `Object.freeze`d view tagged against control re-entry. Both client and worker refuse `DiagnosisOut` views, `structuredClone` copies, and object spreads containing diagnostic fields in `step`, `stepBilateral` (`stateA`, `stateB`, and `coupling`), `accept`, and `acceptSentence` (`E_EX_POST_CONTROL`).
- **Normative fixture and 14-point mutation harness**: `run.mjs` verifies all `60` rows of `crates/stoch-core/vectors.kv` (`58` expressible, `2` declared inexpressible `a10` and `a11`, `0` diverging). `mutation.mjs` injects `D1` through `D14` into temporary copies in `os.tmpdir()` and verifies `14/14` mutations are killed.
