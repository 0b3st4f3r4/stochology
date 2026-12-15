# Review Report — Commit `a19396b7` (`redteam-gov`: MathJax Priority Queue, Provenance Batching & E2E Hardening)

- **Specialist:** `redteam-gov`
- **Date (UTC):** `2026-12-15 18:35`
- **Target File(s):** `mathjax.js`, `theme/modules/provenance.js`, `tools/e2e_web.py` (commit `a19396b7776cd7950d3fc52ead53c673dff83957`)
- **Leontief Verdict:** `CLEAN`

## Audited Central Thesis

Commit `a19396b7` decouples `MathJax.startup.promise` from offscreen chapter chunking, prioritizes interactive modal typesetting through a serialized two-lane queue, evicts rejected `fetchJson` promises, batches initial Provenance panel typesetting without disabling interactive filter typesetting, and adds remote-only timeout retries and diagnostic failure snapshots in `tools/e2e_web.py` without introducing XSS, prototype-pollution, off-origin, assertion-weakening, or custody/EGM contract regressions.

## Findings

No verified defects within this specialist's scope.

## Verification & Counterexamples

- **Commands / Checks Run:**
  - `ruff check tools/e2e_web.py` (exit `0`): `All checks passed!`
  - `python3 -m unittest tools/test_platform.py` (exit `0`): `59/59` passed (`Ran 59 tests in 7.335s`).
  - `python3 .agents/scripts/check_egm_drift.py` (exit `0`): `PASS` (`44` `EGM.md`, `2899` refs, `39` `Stochology/*.lean`, `0` drift findings).
  - `node --test adapters/ts/web_security.test.mjs` (exit `0`): `27/27` passed (`27` tests, `0` failed, `0` skipped).
  - `python3 tools/e2e_web.py --engine all --book-dir book --filter atlas_provenance_anagnorisis_help_dialogs` (exit `2`): `ERROR: Hydrated book directory incomplete at /home/silvano-neto/Documents/stochology/book (run mdbook build && python3 tools/build_web_assets.py book --build-wasm)`. Live browser E2E execution was not possible in this workspace because `book/` is not hydrated; `tools/e2e_web.py` invariants were verified by static audit of the commit diff and surrounding functions.
- **Audited File Locations (`file:line`):**
  - `mathjax.js:3251-3264`: `fetchJson` preserves `{ credentials: "same-origin" }` against `getSiteRoot() + "assets/data/" + relPath`, checks `!r.ok`, deletes `jsonPromises[relPath]` on rejection, and rethrows `err` without swallowing failures.
  - `mathjax.js:4225-4260`: `drainMathTypesetQueue` and `enqueueMathTypeset(fn, urgent)` maintain `maxInFlight === 1`, always clear `mathJaxRunning = false` on both resolve and reject before draining the next item, and preempt `mathJaxNormalQueue` when `urgent` is truthy (`typesetMath` at `mathjax.js:4455`).
  - `mathjax.js:4312-4351`: `runPageTypesetPass` invokes `startOffscreen` on both resolution and rejection of `firstPass` (`4350`) so `finishMathPass(root)` cannot remain wedged.
  - `mathjax.js:4367-4440`: `startup.pageReady` calls `runPageTypesetPass()` without blocking `startup.promise` (`4378`); `injectMathJaxScript(false)` neither triggers `runPageTypesetPass()` nor stalls modal typesetting on offscreen chunks (`4385-4400`); `waitReady` clears `mathJaxLoadingPromise = null` whenever `MathJax.typesetPromise` is unavailable or `startup.promise` rejects (`4403-4421`).
  - `theme/modules/provenance.js:12-15`, `theme/modules/provenance.js:200-375`: `typesetBox(els)` handles element arrays; `renderLean(true)` (`265`), `renderSyms(true)` (`302`), and `renderSearch(true)` (`373`) skip duplicate initial passes in favor of a single `typesetBox([leanList, symList, res])` call (`374`). Strict checks `skipTypeset !== true` (`260`, `297`, `369`) guarantee that DOM `input` event listeners passing an `Event` object (`symInput.addEventListener("input", renderSyms)` at `299` and `q.addEventListener("input", renderSearch)` at `371`) still execute `typesetBox`, while null-prototype maps (`Object.create(null)` at `25`, `320`) and `^https?://` DOI filtering (`86`, `364`) remain intact.
  - `tools/e2e_web.py:858-866`, `tools/e2e_web.py:1313-1489`, `tools/e2e_web.py:1618-1693`, `tools/e2e_web.py:2037-2073`: `_open_page` restricts the single 1-second navigation retry strictly to `server is None` (remote mode) and `"timeout" in str(exc).lower()`, re-raising all local errors and non-timeout remote errors; `waitFor` in `_tc_atlas_provenance_anagnorisis_help_dialogs` and `_tc_multilingual_editions_callouts_and_rtl` preserves every DOM, MathJax (`leanMjx`, `symMjx`, `glossMjx`, `dynAlgFilter`, `mjx-merror === 0`), `contingency := c2`, `Wong` ledger, `Anagnorisis`, `Help`, `pt-BR`, and `_assert_clean_page` invariant while emitting JSON diagnostic snapshots only after timeout rejection; `run_engine_suite` raises `effective_timeout` to `max(timeout_s, 35.0)` exclusively when `server is None`.
  - Custody & EGM alignment: Commit `a19396b7` carries `Authorship-Vintage: human-led-ai-assisted`, `Custody-Tier: tier1-invariant-core`, `Human-T1-Signoff: Silvano Neto`, and declared `Oracle-Verified` gates matching `.agents/rules/03-ai-custody-workflow.md`; no contract drift against `theme/EGM.md`, `theme/modules/EGM.md`, or `tools/EGM.md`.

## Reviewer Independence Disclosure

This blind review was conducted independently in strictly read-only Review Mode by an isolated `research` subagent with zero prior drafting context and without modifying any files in the repository.
