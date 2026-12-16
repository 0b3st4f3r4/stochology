# Review Report — Commit `73a1f95b` (`serve_book.py` Hardening, §IV Scrub & `666 nm` Default Spectrum)

- **Specialist:** `redteam-gov`
- **Date (UTC/Local):** `2026-12-16 10:22 UTC` (`2026-12-16 07:22 -03`)
- **Target File(s):** `CONTRIBUTING.md`, `mathjax.js`, `theme/EGM.md`, `theme/book.css`, `theme/favicon.svg`, `theme/header.hbs`, `theme/index.hbs`, `theme/logo-dark.svg`, `theme/logo-light.svg`, `theme/modules/anagnorisis-tabs.js`, `theme/modules/anagnorisis.js`, `theme/modules/quote-card.js`, `theme/pwa/EGM.md`, `theme/pwa/manifest.webmanifest`, `theme/pwa/offline.html`, `theme/pwa/spectrum.js`, `theme/tokens.css`, `tools/EGM.md`, `tools/build_web_assets.py`, `tools/helm/stochology-stack/files/catalog.html`, `tools/helm/stochology-stack/files/favicon.svg`, `tools/helm/stochology-stack/files/hub.html`, `tools/helm/stochology-stack/files/tokens.css`, `tools/helm/stochology-stack/files/ui.js`, `tools/serve_book.py`, `tools/test_platform.py`
- **Leontief Verdict:** `EDITORIAL-ONLY` (0 `Level 1`, 0 `Level 2`, 2 `Level 3`)

## Audited Central Thesis

Commit `73a1f95b` (`26 files`, `+608/-220`) scrubs prohibited binary names, helper-script paths, and CLI flags from `CONTRIBUTING.md:43,45-47` under `AGENTS.md` §IV/§V-1; hardens `tools/serve_book.py:31-360` and `tools/build_web_assets.py:1179-1250` against port/`--langs` validation edge cases, recursive `MDBOOK_OUTPUT__WEB_ASSETS__COMMAND` inheritance, symlinked translation dirs, stale PDF/`EGM.md` artifacts, broken relative WebP rewrites, and orphaned child process groups; and migrates the default web/Helm OKLCH spectral triad from `575 nm · T5` (`pos = 215`) to `666 nm · Red · T7` (`pos = 306`, `H = 36.9°`) with byte-identical CSS/SVG mirrors and aligned `EGM.md` contracts.

## Findings

| ID | Severity | Tag | Location (`file:line`) | Note |
| :--- | :--- | :--- | :--- | :--- |
| `F1` | `Level 3` | `[Style/Clarity]` | `theme/logo-dark.svg:3,22,35,93-124`; `theme/logo-light.svg:3,23,28,38,96-127` | Non-blocking `<desc>` color-word prose (`Cyan-Teal`/`Orchid`/`Solar Ochre` and `Teal`/`Plum`/`Ochre`) and secondary 3D gradient stop tints remain from the prior palette while primary triad stops and metadata match T7 (`666 nm`). |
| `F2` | `Level 3` | `[Style/Clarity]` | `theme/modules/quote-card.js:243` | Surface preset button labels `"Silver Teal"` and `"Slate Violet"` retain prior hue names alongside updated `#006e41` / `#9fabff` swatches. |

## Verification & Target Anchors

- **`CONTRIBUTING.md:43,45-47`** — Apparatus-scrubbed local preview, PDF, cache, and Lakehouse bullets pass `structure.py`.
- **`tools/serve_book.py:13-360` & `tools/build_web_assets.py:1179-1250`** — `resolve_port`, `validate_langs`, `_link_or_copy_pdf`/`_remove_stale_pdf`, `_hydrate_translations`, `run_backend`, `_terminate_process`, `_normalize_exit_code`, `hydrate_book`, and `_optimize_plates` verified.
- **`666 nm · Red · T7` (`pos = 306`, `H = 36.9°`) & Byte Parity** — Light (`#a22d00`/`#006e41`/`#494cb6`, `#fffbf9`) and Dark (`#ff906f`/`#48cf8a`/`#9fabff`, `#160906`) verified across `mathjax.js:1071`, `theme/book.css:17-26,3342-3348`, `theme/header.hbs:5-20`, `theme/index.hbs:178-191`, `theme/modules/anagnorisis-tabs.js:64,109`, `theme/modules/anagnorisis.js:621`, `theme/modules/quote-card.js:7-10,85-86,243`, `theme/pwa/manifest.webmanifest:14`, `theme/pwa/offline.html:29,63-105`, `theme/pwa/spectrum.js:12`, `theme/tokens.css:10,52,65-69,120,132-136` == `tools/helm/stochology-stack/files/tokens.css:10,52,65-69,120,132-136`, `theme/favicon.svg:3,5,122-137` == `tools/helm/stochology-stack/files/favicon.svg:3,5,122-137`, `theme/logo-dark.svg:3-124`, `theme/logo-light.svg:3-127`, `tools/helm/stochology-stack/files/catalog.html:102`, `tools/helm/stochology-stack/files/hub.html:116`, and `tools/helm/stochology-stack/files/ui.js:144`.
- **Contracts & Gates** — `theme/EGM.md:5`, `theme/pwa/EGM.md:13-15,27`, `tools/EGM.md:22,49-50`, and `tools/test_platform.py:1225,2349-2629` verified: `ruff check` (`All checks passed!`), `python3 -m coverage run -m unittest discover -s tools -p "test_*.py"` (`78 tests OK`, `96%` coverage), `node --test ...` (pass), `structure.py` (pass), `check_style_and_citations.py` (`PASS`), `check_egm_drift.py` (`PASS`, `0` drift), `mdbook build && surface.py book` (`surface: ok (35 quotient pages)`).

Human Review Attestation:

- Reviewed-By: Silvano Neto
- Review-Date: 2026-12-16
- Disposition: User-authorized serve_book hardening, §IV scrub, and 666 nm default spectrum
