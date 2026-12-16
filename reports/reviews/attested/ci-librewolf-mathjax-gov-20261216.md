# Blind Review — Commit 1866c896 (redteam-gov: Hermetic WASM Tests, MathJax Preload & E2E Hardening)

- **Specialist:** `redteam-gov`
- **Leontief Verdict:** `CLEAN`
- **Target File(s):** `mathjax.js`, `tools/build_web_assets.py`, `tools/e2e_web.py`, `tools/test_platform.py`

## Audited Central Thesis

Commit `1866c896` eliminates MathJax layout thrashing, queue starvation, missing TeX extension preloads, cold local E2E navigation delays, and non-hermetic WASM test coupling without introducing external network dependencies on normal loads, E2E gate weakening, path traversal, or `target/` mutations, while preserving the `666 nm` (`DEFAULT_POS = 306`) spectral default.

## Findings

No verified defects within this specialist's scope.

## Verification & Counterexamples

- `python3 .github/checks/structure.py` -> exit `0` (`all structural gates pass`)
- `ruff check tools/e2e_web.py tools/build_web_assets.py tools/test_platform.py` -> exit `0` (`All checks passed!`)
- `python3 -m unittest tools/test_platform.py` -> exit `0` (`Ran 71 tests in 16.361s, OK`)
- `node --test adapters/ts/web_security.test.mjs` -> exit `0` (`31 passed, 0 failed`)
- `mathjax.js:521-620`: `enhanceResponsiveMath` separates DOM/layout reads (`hostWidths` `Map` cache + `plans`, lines `524-553`) from class/attribute writes (lines `555-619`).
- `mathjax.js:4399-4441`, `mathjax.js:4548-4644`, `mathjax.js:1090`: `drainMathTypesetQueue` enforces a guarded `8000` ms `mathJaxJobTimeoutMs` watchdog (`settled` flag prevents stale resolution from clobbering `mathJaxRunning` or later timers); `ensureMathJaxConfig` preloads local `[tex]/unicode` and `[tex]/boldsymbol` from `getSiteRoot() + "mathjax"`, updating `loader.paths.mathjax` to CDN solely inside `s.onerror`; `resolveMathJaxReady` delegates to idempotent `settle`; `syncSpectrumUI` retains fallback position `306` (`666 nm`).
- `tools/build_web_assets.py:1304-1315`, `tools/build_web_assets.py:1271-1285`: `hydrate_book` appends `mathjax/input/tex/extensions/unicode.js` and `mathjax/input/tex/extensions/boldsymbol.js` from a fixed tuple via `.is_file()` under `out / "mathjax" / "input" / "tex" / "extensions"` with no path traversal, leaving production WASM build/budget guards intact.
- `tools/e2e_web.py:847-868`, `tools/e2e_web.py:1382-1384`, `tools/e2e_web.py:1485-1494`: `_open_page` performs at most one retry on deadline exceptions, calls `server.reset_log()` before the retry when `server is not None`, and preserves all post-navigation shell and dialog assertions; `mjRes` is purely diagnostic when the wait predicate expires.
- `tools/test_platform.py:2254-2269`, `tools/test_platform.py:2306-2310`: `TestServeBookAndAssets.setUpClass` isolates the `b"\x00asm\x01\x00\x00\x00"` fixture inside `tempfile.TemporaryDirectory` and patches `cls.bwa.WASM_TARGET` and `sys.modules["build_web_assets"]` with `addClassCleanup` teardown, leaving real `target/` untouched while asserting `unicode.js` and `boldsymbol.js` in `manifest["assets"]`.
