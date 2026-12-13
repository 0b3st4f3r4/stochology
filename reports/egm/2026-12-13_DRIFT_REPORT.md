# EGM Drift Report — 2026-12-13

Summary: Audited all 44 active `EGM.md` contracts (`tools/neo4j/EGM.md` retired in `f9c524d3`; `tools/science-protocol/EGM.md` and `consumers/{webworker,python,c}/EGM.md` added) against first-party non-test source files, `Cargo.toml` / `host.toml` / `abi.toml` / `fixture.toml` / `PROTOCOL.toml` / `Chart.yaml` / `publishing.toml` manifests, `pyproject.toml`, and `.pre-commit-config.yaml`. Synchronized `EGM.md`, `formal/EGM.md`, `formal/lean/EGM.md`, and `formal/lean/Stochology/EGM.md` (`38` -> `39` zero-Mathlib `Stochology.*` modules, `MathParaconsistentBridge` interface/invariants, `CheckAxioms.lean` `#print axioms` checks, `Diagnose` `AxisMask`/`bindingSetWithin` parity, and `verify_formal_invariants.py` `36` Int fields / `60` vectors parity), `tools/EGM.md` (`package_release.py` archival bundler and `tools/science-protocol` external Tier-E protocol + `preregistration.py`), `consumers/EGM.md` and `consumers/{webworker,python,c}/EGM.md` (WebWorker, Python 3.12 stdlib, and C11 `dlopen` ABI v1 reference consumers), `crates/stoch-core/EGM.md` (`57` -> `60` `vectors.kv` rows), `crates/EGM.md` / `crates/stoch-vectors/{,src/}EGM.md` (`52` -> `54` `g01`–`g54` coverage cases), `adapters/ts/EGM.md` (`27` `StateRecord` scalars with `basinUnverified?: 0 | 1` and `216..STATE_REC_BYTES` zero-padding), `consumers/node/EGM.md` (`37` `C` schema columns), `tools/helm/stochology-stack/files/EGM.md` (`/digest`, `get_leontief_digest`, `CATALOGS_CACHE_TTL_SECONDS`, `DIGEST_CACHE_TTL_SECONDS`, `tokens.css`), `tools/openclaw/EGM.md` (`serena_mcp.sh`), and `theme/{,pwa/}EGM.md` (`tokens.css` and `SHELL_MUTABLE_RE`), and verified all 44 active contracts report `No drift detected.`.

## EGM.md

No drift detected.

## crates/EGM.md

No drift detected.

## crates/stoch-abi/EGM.md

No drift detected.

## crates/stoch-abi/src/EGM.md

No drift detected.

## crates/stoch-core/EGM.md

No drift detected.

## crates/stoch-core/src/EGM.md

No drift detected.

## crates/stoch-crdt/EGM.md

No drift detected.

## crates/stoch-crdt/src/EGM.md

No drift detected.

## crates/stoch-math/EGM.md

No drift detected.

## crates/stoch-math/src/EGM.md

No drift detected.

## crates/stoch-vectors/EGM.md

No drift detected.

## crates/stoch-vectors/src/EGM.md

No drift detected.

## crates/host-workspace/EGM.md

No drift detected.

## crates/host-workspace/stoch-aot/EGM.md

No drift detected.

## crates/host-workspace/stoch-aot/src/EGM.md

No drift detected.

## crates/host-workspace/stoch-custody/EGM.md

No drift detected.

## crates/host-workspace/stoch-custody/src/EGM.md

No drift detected.

## crates/host-workspace/stoch-host/EGM.md

No drift detected.

## crates/host-workspace/stoch-host/src/EGM.md

No drift detected.

## crates/host-workspace/stoch-proptest/EGM.md

No drift detected.

## crates/host-workspace/stoch-proptest/src/EGM.md

No drift detected.

## formal/EGM.md

No drift detected.

## formal/lean/EGM.md

No drift detected.

## formal/lean/Stochology/EGM.md

No drift detected.

## formal/lean-mathlib/EGM.md

No drift detected.

## formal/lean-mathlib/StochologyMathlib/EGM.md

No drift detected.

## adapters/EGM.md

No drift detected.

## adapters/ts/EGM.md

No drift detected.

## consumers/EGM.md

No drift detected.

## consumers/node/EGM.md

No drift detected.

## consumers/c/EGM.md

No drift detected.

## consumers/python/EGM.md

No drift detected.

## consumers/webworker/EGM.md

No drift detected.

## tools/EGM.md

No drift detected.

## tools/helm/EGM.md

No drift detected.

## tools/helm/stochology-stack/EGM.md

No drift detected.

## tools/helm/stochology-stack/files/EGM.md

No drift detected.

## tools/lakehouse/EGM.md

No drift detected.

## tools/lib/EGM.md

No drift detected.

## tools/openclaw/EGM.md

No drift detected.

## tools/science-protocol/EGM.md

No drift detected.

## theme/EGM.md

No drift detected.

## theme/modules/EGM.md

No drift detected.

## theme/pwa/EGM.md

No drift detected.
