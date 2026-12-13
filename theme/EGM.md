# Book Theme & Offline Web Assets (`theme`)

## Overview

Presentation templates, stylesheets, branding SVGs, offline typesetting assets, and Progressive Web App shell supporting the rendered Stochology web book (`book.css`, `head.hbs`, `header.hbs`, `index.hbs`, `logo-light.svg`, `logo-dark.svg`, `favicon.svg`). The theme provides Auto / Light / Dark polarity alongside a continuous `700 nm`–`360 nm` OKLCH light-spectrum selector with 7 rainbow `T1`–`T7` stops defaulting to **T5 (`575 nm · Yellow · T5`, `H = 90°`, `DEFAULT_POS = 215`)**, deriving an equilateral `0° / +120° / +240°` triad in Light (`#ffffff` canvas, `#715900` / `#006876` / `#8c2e87` triad) and Dark (`#000000` canvas, `#d9ad09` / `#00c9e1` / `#e98ce1` triad) modes with a unified bright metallic silver reticle (`#ffffff` / `#cbd5e1` / `#94a3b8`), synchronized SVG plate filters, GPU-animated grain (disabled in Focus Mode), square-bordered split top/bottom scroll-synchronized bars, slim buttonless scrollbars, and mirrored left (`0`–`1` page) and right (`0`–`1` book from Ch. `00` to Part VII) margin rulers. Code-bearing interactive UI modules reside in `modules`, code-bearing PWA behavior resides in `pwa`, and vendored third-party MathJax assets (`mathjax/`) are excluded from EGM contracts.

## Subdirectories & Boundaries

- `modules`: [./modules/EGM.md](./modules/EGM.md) - Lazy-loaded Interactive Companion UI modules (`i18n.js`, `atlas.js`, `anagnorisis.js`, `anagnorisis-tabs.js`, `wasm-lab.js`, `provenance.js`, `scholar-tools.js`, `quote-bookmarks.js`, `quote-card.js`, `reading-studio.js`, `pwa-studio.js`, `help-dialog.js`, `svg-zoom.js`) registered on `window.__stochShell` and `window.__stochI18n`.
- `pwa`: [./pwa/EGM.md](./pwa/EGM.md) - Service Worker (`sw.js`), pre-paint spectral engine (`spectrum.js`), Web App Manifest (`manifest.webmanifest`), and theme-aware offline fallback page (`offline.html`) providing offline shell precaching, navigation/asset caching strategies, and batch chapter caching.
