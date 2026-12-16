# Blind Review — Commit 1866c896 (logic-systems: Hermetic WASM Tests, MathJax Preload & Queue Watchdog)

- **Specialist:** `logic-systems`
- **Leontief Verdict:** `CLEAN`
- **Target File(s):** `adapters/ts/web_security.test.mjs`

## Audited Central Thesis

Commit `1866c896` preserves queue-serialization, priority-preemption, single-settlement, and DOM read/write phase-separation invariants across `mathjax.js`, verified by new deterministic tests in `adapters/ts/web_security.test.mjs`, while leaving the normative Rust core (`crates/`) untouched and passing all hermetic test suites.

## Findings

No verified defects within this specialist's scope.

## Verification & Counterexamples

- **Commands / Checks Run:**
  - `git show 1866c896` -> exit `0` (`inspected full commit diff across adapters/ts/web_security.test.mjs, mathjax.js, tools/build_web_assets.py, tools/e2e_web.py, and tools/test_platform.py`)
  - `node --test --experimental-test-coverage --test-coverage-lines=90 --test-coverage-branches=90 --test-coverage-functions=95 adapters/ts/adapter.test.ts adapters/ts/web_security.test.mjs` -> exit `0` (`50/50 tests passed; adapter.ts 99.57% lines, 95.61% branches, 100.00% functions; test_support.ts 100.00% lines, 100.00% branches, 100.00% functions`)
  - `cargo test --workspace --frozen` -> exit `0` (`all unit, integration, and doc tests passed across stoch-abi, stoch-core, stoch-crdt, stoch-math, and stoch-vectors`)
  - `cargo test --manifest-path crates/host-workspace/Cargo.toml --frozen` -> exit `0` (`all unit, integration, doc tests, and 27 stoch-proptest property tests passed across stoch-custody, stoch-host, and stoch-proptest`)
- **Inspected Invariants & Anchors:**
  - `adapters/ts/web_security.test.mjs:2100-2145` & `mathjax.js:4545-4645`: `ensureMathJaxConfig` sets `loader.paths.mathjax`, preloads `[tex]/unicode` and `[tex]/boldsymbol`, registers them in `tex.packages["[+]"]`, and confirms idempotent `resolveMathJaxReady` settlement via `startup.pageReady()`.
  - `adapters/ts/web_security.test.mjs:2147-2195` & `mathjax.js:4404-4450`: `drainMathTypesetQueue` pairs a per-job `settled` guard with a `mathJaxJobTimeoutMs` timer so urgent calls (`mathJaxUrgentQueue`) proceed ahead of `mathJaxNormalQueue` with single-settlement isolation.
  - `mathjax.js:521-620`: `enhanceResponsiveMath` collects all layout measurements (`clientWidth`, `scrollWidth`, `getBoundingClientRect().width`, and `Map`-memoized `getHostInnerWidth`) into `plans` during the read loop before applying class/attribute mutations and `updateMathScrollState` in the write loop, preventing interleaved layout thrashing.

## Normative Core (`crates/`) Parity

- **Workspace Suites Checked:** `cargo test --workspace --frozen` -> exit `0` (`all workspace crates passed`); `cargo test --manifest-path crates/host-workspace/Cargo.toml --frozen` -> exit `0` (`all host-workspace crates and 27 property tests passed`)
- **Parity Findings:** `MATCH` — commit `1866c896` modifies no files under `crates/` or `book-src/`, and all normative core, ABI, CRDT, math, custody, and property-test suites pass under `--frozen`.
