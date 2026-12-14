# Review Report — Commit `0ffb94d9` (`tools/e2e_web.py` Tier-1 Custody Blind Review)

- **Specialist:** `independent-blind-review`
- **Date (UTC):** `2026-12-14 00:52`
- **Target File(s):** `tools/e2e_web.py` (commit `0ffb94d92cff5a714ee34864605acfeb1880764a`)
- **Leontief Verdict:** `CLEAN`

## Audited Central Thesis

Commit `0ffb94d9` replaces fixed `setTimeout` snapshot waits in four E2E test functions (`_tc_command_palette_and_quotients`, `_tc_multilingual_editions_callouts_and_rtl`, `_tc_service_worker_v3_and_pwa_studio`, `_tc_sw_disabled_graceful_degradation`) inside `tools/e2e_web.py` with bounded `8000 ms` polling loops while preserving all Python assertions, error handling, and single-file isolation.

## Findings

No verified defects within this specialist's scope.

## Verification & Counterexamples

- **Commands / Checks Run:**
  - `git show --stat 0ffb94d9` (exit `0`): confirmed single-file isolation — only `tools/e2e_web.py` modified (`56 insertions(+), 32 deletions(-)`).
  - `git show 0ffb94d9` (exit `0`): inspected full diff against `tools/e2e_web.py` lines 1184–1236, 1448–1491, 1538–1586, and 1627–1688.
  - `ruff check tools/e2e_web.py` (exit `0`): `All checks passed!`
  - `python3 -m unittest discover -s tools -p 'test_*.py'` (exit `0`): `Ran 62 tests in 5.256s` (`OK`).
  - `git status --porcelain --untracked-files=all -- ':!reports/reviews/'` (exit `0`): empty (read-only Review Mode preserved).
- **Criteria Audit Summary:**
  1. **Polling termination & bounded deadlines:** All four functions bound polling to `Date.now() + 8000` (`40 ms` interval) and exit cleanly on `Date.now() > deadline`. Worst-case script duration is ~8s (or ~20s in `_tc_service_worker_v3_and_pwa_studio`: `12000 ms` `serviceWorker.ready` guard + `8000 ms` `waitPwa`), strictly within the default `25.0 s` `execute_async_script` timeout (`MarionetteClient.set_script_timeout` / `CdpClient` socket timeout).
  2. **Assertion fidelity:** All Python assertions are unchanged and fail genuinely on timeout:
     - `_tc_command_palette_and_quotients`: `waitOpen` timeout returns `{ ok: false }` -> fails `assert res.get("ok")`; `waitFiltered` timeout yields `s1r1Count: 0` -> fails `assert res["s1r1Count"] >= 1`.
     - `_tc_multilingual_editions_callouts_and_rtl`: `args` matches Python `if` guards (`"01-deciding" in path`, `"51-s1-r1" in path`); timeouts yield `callouts == 0` / `minimap is False` -> fail `assert info["callouts"] >= 1` / `assert info["minimap"] is True`.
     - `_tc_service_worker_v3_and_pwa_studio`: `serviceWorker.ready` timeout returns `{ ok: false }` -> fails `assert sw.get("ok")`; `waitPwa` timeout yields `pwaStatus: ""` -> fails `assert sw["pwaStatus"].strip() != ""`.
     - `_tc_sw_disabled_graceful_degradation`: `waitPanel` timeout yields `panelOpen: false` -> fails `assert res["panelOpen"] is True` (`is-open` fallback matches `_tc_reading_studio_warm_open_race` at `tools/e2e_web.py:1076`).
  3. **Error handling & race safety:** Null guards are intact (`dlg && dlg.hasAttribute("open") && inp`, `if (toggle)`, `?.textContent || ""`, `if (!toggle) return { ok: false }`, `panel && ...`), `clearTimeout(timer)` runs on both resolve and reject paths in `_tc_service_worker_v3_and_pwa_studio`, and async promise chains propagate rejections via `.catch((e) => done({ ok: false, err: String(e) }))`.
  4. **File isolation:** Only `tools/e2e_web.py` is touched in `0ffb94d9`.

## Reviewer Independence Disclosure

This blind review was conducted independently in read-only Review Mode by an isolated `research` subagent with zero prior drafting context, auditing commit `0ffb94d9` against committed git objects and repository checks for human owner attestation.
