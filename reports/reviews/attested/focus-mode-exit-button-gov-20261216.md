# Blind Review — Reading Studio Focus Mode Exit Button and Top-Bar Focus Hygiene

- **Specialist:** `redteam-gov`
- **Leontief Verdict:** `EDITORIAL-ONLY`
- **Target File(s):** `mathjax.js`, `theme/book.css`, `theme/modules/i18n.js`, `tools/e2e_web.py`, `tools/test_platform.py`

## Audited Central Thesis

Commit `0153e578` adds the Reading Studio focus-mode exit button (`#stoch-focus-exit`) with 12-language `exitFocusMode` i18n parity, replaces `:is(:hover, :focus-within)` top-bar reveal with `@media (hover: hover)` and `:has(:focus-visible, [aria-haspopup][aria-expanded="true"], :popover-open)` plus menu-bar closing and focus blurring on focus-mode entry, and adds unit and E2E regression assertions.

## Findings

| ID | Severity | Tag | Location | Note |
| :--- | :--- | :--- | :--- | :--- |
| `F1` | `Level 3` | `[Practical-Viability]` | `mathjax.js:254-255,2071-2072,4205` | `wireActionMenu` calls `focusVisibleToggle(toggle)` prior to the `closeMenu()` macrotask blur, and `injectMoreMenu`/`injectToolsMenu` call `hideMenu(list)` directly rather than routing through `closeMenu()` in the non-popover fallback path. |
| `F2` | `Level 3` | `[Style/Clarity]` | `theme/book.css:5088,5213` | `#stoch-focus-exit` pairs logical `inset-inline-end` with physical `env(safe-area-inset-right, 0px)`; under RTL (`dir="rtl"`), pairing `env(safe-area-inset-left, 0px)` would preserve inset clearance on left-edge cutouts. |
| `F3` | `Level 3` | `[Practical-Viability]` | `tools/e2e_web.py:1103-1120`, `tools/test_platform.py:1519-1564` | `test_focus_mode_exit_button` checks static token presence and `_tc_reading_studio_warm_open_race` checks `hidden` and `activeElement` without asserting computed visibility/opacity, `Escape`-key menu closure in focus mode, or keyboard `detail === 0` focus return to `#stoch-font-toggle`. |

## Verification

- `node --test --experimental-test-coverage --test-coverage-lines=90 --test-coverage-branches=90 --test-coverage-functions=95 adapters/ts/adapter.test.ts adapters/ts/web_security.test.mjs` — exited `0`; `52/52` passed (`99.62%` line coverage, `95.89%` branch coverage, `100.00%` function coverage).
- `python3 -m unittest discover -s tools -p "test_*.py"` — exited `0`; `92/92` tests passed in `16.979s`.
- `ruff check tools/e2e_web.py tools/test_platform.py` — exited `0`; `All checks passed!`.
- `python3 .github/checks/structure.py` — exited `0`; `all structural gates pass`.
- **Inspected Anchors:**
  - `mathjax.js:936`, `mathjax.js:1350`, `mathjax.js:1479`, `mathjax.js:2540`, `mathjax.js:4250`
  - `theme/book.css:5067`, `theme/book.css:5085`, `theme/book.css:5163`, `theme/book.css:6605`
  - `theme/modules/i18n.js:236`, `theme/modules/i18n.js:281`, `theme/modules/i18n.js:720`
  - `tools/e2e_web.py:1103`, `tools/e2e_web.py:1151`
  - `tools/test_platform.py:1519`, `tools/test_platform.py:1564`
