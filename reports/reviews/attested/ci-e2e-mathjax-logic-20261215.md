# Review Report — Commit `a19396b7` (`logic-systems`: MathJax Priority Queue, Startup Decoupling, and Error Eviction)

- **Specialist:** `logic-systems`
- **Date (UTC):** `2026-12-15 18:34`
- **Target File(s):** `adapters/ts/web_security.test.mjs`, `mathjax.js` (commit `a19396b7776cd7950d3fc52ead53c673dff83957`)
- **Leontief Verdict:** `CLEAN`

## Audited Central Thesis

Commit `a19396b7` modifies `mathjax.js` and `adapters/ts/web_security.test.mjs` to serialize MathJax typesetting across a two-lane urgent/normal queue, decouple `MathJax.startup.promise` and `injectMathJaxScript(false)` from offscreen chapter chunking, evict rejected `fetchJson` cache entries so subsequent retries succeed, and verify these invariants in Node VM tests without weakening coverage or runtime gates.

## Findings

No verified defects within this specialist's scope.

## Verification & Counterexamples

- **Commands / Checks Run:**
  - `cargo test --workspace --offline` -> exit `0` (`222` unit/integration tests + `18` doc-tests = `240 passed`, `0` failed).
  - `node --test --experimental-test-coverage --test-coverage-lines=90 --test-coverage-branches=90 --test-coverage-functions=95 adapters/ts/adapter.test.ts adapters/ts/web_security.test.mjs` -> exit `0` (`46/46` tests passed, `0` failed; `99.60%` lines, `95.73%` branches, `100.00%` functions).
- **Audited Code Boundaries & Invariants:**
  - `mathjax.js:3251-3264`: `fetchJson(relPath)` attaches `.catch(function (err) { delete jsonPromises[relPath]; throw err; })` inside the cached promise chain, so cache eviction executes before any caller or retry observes settlement, preventing permanent cache poisoning on HTTP or JSON errors while deduplicating concurrent in-flight requests.
  - `mathjax.js:4225-4260`: `drainMathTypesetQueue()` and `enqueueMathTypeset(fn, urgent)` guard execution with `mathJaxRunning`, resetting `mathJaxRunning = false` on both fulfillment and rejection (`Promise.resolve().then(item.fn)`) before resolving/rejecting `item` and draining the next item (`mathJaxUrgentQueue` before `mathJaxNormalQueue`), preserving `maxInFlight === 1` without deadlock or reentrancy races. Under normal UI usage, `urgent` is only triggered by bounded user interactions via `typesetMath`, avoiding persistent starvation of `normal` offscreen chunks.
  - `mathjax.js:4262-4351`: `runPageTypesetPass()` handles rejections across `fallbackTargets` (`4284-4290`), `firstPass` (`4350`, `firstPass.then(startOffscreen, startOffscreen)`), and offscreen `CHUNK = 16` slices (`4328-4344`), preventing unhandled rejections and ensuring `finishMathPass(root)` always runs.
  - `mathjax.js:4367-4457`: `ensureMathJaxConfig()` `startup.pageReady` and `injectMathJaxScript(typesetPageOnReady)` fire `runPageTypesetPass()` without returning its promise and gate auto-pass execution on `typesetPageOnReady && pendingPageTypeset && !pageTypesetStarted`, while clearing `mathJaxLoadingPromise = null` on load/startup failure (`4410-4420`, `4434`) so `typesetMath` (`4442-4457`, enqueued with `urgent = true`) does not block on background page chunking and failed script loads remain retryable.
  - `adapters/ts/web_security.test.mjs:1646-1712`: extracts the `mathjax.js` queue and injection block (`mathjax.js:4225-4459`) into a clean `vm` context, confirming `injectMathJaxScript(false)` resolves immediately without invoking `runPageTypesetPass` when `pendingPageTypeset` is `true` (testing the already-loaded `window.MathJax` fast path) and confirming `typesetMath` preempts queued `bg2` normal work (`order = ["bg1", "urgent-modal", "bg2"]`, `maxInFlight === 1`).
  - `adapters/ts/web_security.test.mjs:1714-1738`: extracts `fetchJson` (`mathjax.js:3251-3264`), confirming HTTP `503` rejection evicts the cached promise so a retry succeeds (`calls === 2`) and a third read hits the cache (`calls === 2`).

## Reviewer Independence Disclosure

This blind review was conducted in strictly read-only Review Mode by an isolated `research` subagent with zero prior drafting context, inspecting `git show a19396b7776cd7950d3fc52ead53c673dff83957`, `mathjax.js`, and `adapters/ts/web_security.test.mjs` alongside live Rust workspace and Node coverage runs.
