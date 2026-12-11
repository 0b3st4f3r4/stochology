# Book Theme & Offline Web Assets (`theme`)

## Overview

Presentation templates, stylesheets, branding SVGs, offline typesetting assets, and Progressive Web App shell supporting the rendered Stochology web book (`book.css`, `head.hbs`, `header.hbs`, `index.hbs`). Code-bearing PWA behavior resides in the `pwa` subdirectory; vendored third-party MathJax assets (`mathjax/`) are excluded from EGM contracts.

## Subdirectories & Boundaries

- `pwa`: [./pwa/EGM.md](./pwa/EGM.md) - Service Worker (`sw.js`), Web App Manifest (`manifest.webmanifest`), and theme-aware offline fallback page (`offline.html`) providing offline shell precaching, navigation/asset caching strategies, and batch chapter caching.
