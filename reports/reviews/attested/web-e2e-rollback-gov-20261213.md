# Review Report — Cross-Browser Web E2E, Live Production Verification, and Pages Rollback (`fca933b5`)

- **Specialist:** `redteam-gov`
- **Date (UTC/Local):** `2026-12-14 00:25 UTC`
- **Target File(s):** `.github/workflows/ci.yml`, `.github/workflows/pages.yml`, `tools/e2e_web.py`, `tools/pages_rollback.py`, `tools/test_platform.py`, `tools/EGM.md`
- **Leontief Verdict:** `EDITORIAL-ONLY`

## Audited Central Thesis

Commit `fca933b5` adds zero-dependency cross-browser E2E verification (`tools/e2e_web.py`, LibreWolf Marionette v3 and Chromium CDP WebSocket across 13 scenarios locally and against `https://stochology.org`), GitHub Pages artifact capture, extraction, and rollback (`tools/pages_rollback.py`), CI and Pages workflow gates (`.github/workflows/ci.yml`, `.github/workflows/pages.yml`), unit tests (`tools/test_platform.py`), and contract updates (`tools/EGM.md`). All workflow-security, redirect-auth-stripping, `isdigit()` path-injection, archive-containment, and runtime origin/status invariants hold against adversarial inspection, and all deterministic verification suites pass. Two non-blocking `Level 3` edge-case gaps remain: `_validate_rel_member` strips leading dots via `lstrip("./")` instead of `removeprefix("./")`, and `TestE2eWeb` lacks mock tests for `__enter__` cleanup, `addScriptToEvaluateOnNewDocument`, and `_assert_clean_page`.

## Findings

| ID | Severity | Tag | Location (`file:line` / `§`) | Defect & Concrete Repair Direction |
| :--- | :--- | :--- | :--- | :--- |
| `F1` | `Level 3` | `[Practical-Viability]` | `tools/pages_rollback.py:191` | `_validate_rel_member` uses `name.lstrip("./")`, which strips leading dots from hidden files such as `.nojekyll` or `.well-known/security.txt` if ever added to `book/`. Replace with `name.removeprefix("./")` before `posixpath.normpath`. |
| `F2` | `Level 3` | `[Practical-Viability]` | `tools/test_platform.py:1273-1481` | `TestE2eWeb` omits direct unit tests for `MarionetteClient.__enter__` / `CdpClient.__enter__` failure cleanup, `CdpClient.start()` calling `Page.addScriptToEvaluateOnNewDocument`, and `_assert_clean_page` `offOrigin` / `responseStatus >= 400` failures. Add mocked unit tests in `TestE2eWeb`. |

## Verification & Counterexamples

- `.github/workflows/ci.yml:1-707` — All external `uses:` actions are 40-char SHA-pinned; every `actions/checkout` sets `persist-credentials: false`; zero `${{ ... }}` interpolation inside `run:` blocks; top-level `permissions: contents: read` with `pull-requests: read` scoped only to `security` and `layer0-oracles`; `web-e2e-librewolf` (`515-566`) and `web-e2e-chromium` (`567-616`) run `tools/e2e_web.py --engine <engine> --book-dir book`.
- `.github/workflows/pages.yml:1-382` — SHA-pinned actions, `persist-credentials: false` on all checkouts, zero `${{ ... }}` in `run:`, `concurrency.cancel-in-progress: false` (`40`), least-privilege `permissions` (`contents: read` top-level/`build`/`verify-live`; `actions: read`, `pages: write`, `id-token: write` only on `deploy` and `rollback`), `retention-days: 30` (`224`, `366`), pre-deploy E2E gate (`219`), `verify-live` against `https://stochology.org` with `--expect-commit`/`--expect-run-id` (`316-319`), and `rollback` restoring `github-pages-rollback` (`322-382`).
- `tools/pages_rollback.py:1-449` — `_StripAuthRedirectHandler` (`25-50`) deletes `Authorization` from `headers` and `unredirected_hdrs` on cross-host or scheme-downgrade redirects and is wired into `_github_json` (`60-62`) and `restore_artifact` (`297-299`); `capture_previous_artifact` validates `live_run_id.isdigit()` (`137`) before querying `/actions/runs/{live_run_id}/artifacts`; `safe_extract_pages_zip` (`197-281`) rejects all non-regular/non-directory members (`SYMTYPE`, `LNKTYPE`, `FIFOTYPE`, device nodes) in Pass 1 (`224-234`), re-checks `(out_root / rel).resolve()` containment in Pass 2 (`236-242`) before writing, and enforces non-empty `index.html` plus `CNAME == expected_domain` (`254-265`).
- `tools/e2e_web.py:1-1970` — `MarionetteClient.__enter__` (`351-357`) and `CdpClient.__enter__` (`525-531`) call `self.close()` if `self.start()` raises; `CdpClient.start()` registers `_PRELOAD_ERROR_HOOK_JS` via `Page.addScriptToEvaluateOnNewDocument` (`611-614`); `_assert_clean_page` (`980-1026`) enforces `offOrigin` and `responseStatus >= 400` via `performance.getEntriesByType("resource")` whenever `base_url` is set across all 13 scenarios (`1052-1663`).
- `tools/test_platform.py:1273-1731` — `TestPagesRollback` covers `_StripAuthRedirectHandler` (cross-host and `https://` -> `http://`), `capture_previous_artifact` (`../evil` rejection + fallback), `safe_extract_pages_zip` (traversal, CNAME, `SYMTYPE`/`LNKTYPE`/`FIFOTYPE`), `verify_restored_live`, and `pages.yml` invariants; `TestE2eWeb` covers framing, binary resolution, `_BookHttpServer`, CLI exit codes, `ci.yml`, `wait_for_live_deploy`, and `verify_remote_origin_and_assets`.
- `tools/EGM.md:1-87` — Interface (`25-27`) and Side Effects (`73-74`) match `e2e_web.py` and `pages_rollback.py` symbols with zero drift.
- **Commands Executed on `fca933b5`:**
  - `ruff check .github/checks .agents/scripts tools` -> `All checks passed!` (exit `0`)
  - `python3 -m unittest discover -s tools -p 'test_*.py'` -> `Ran 62 tests in 5.529s — OK` (exit `0`)
  - `python3 .agents/scripts/check_egm_drift.py` -> `PASS · Active EGM.md: 44 · [file:symbol] refs: 2896 · Drift findings: 0` (exit `0`)
  - `python3 .github/checks/structure.py` -> `all structural gates pass` (exit `0`)

## Reviewer Independence Disclosure

This blind review was conducted independently in read-only Review Mode by an isolated `blind-reviewer` (`redteam-gov`) subagent with zero prior drafting context, auditing commit `fca933b5` against committed git objects and repository checks for human owner attestation.
