# Progressive Web App Shell (`theme/pwa`)

## Overview

Offline-capable Progressive Web App manifest, Service Worker caching layer, pre-paint spectral theme engine (`spectrum.js`), and offline fallback page for the rendered Stochology web book. `sw.js` precaches the core reading shell, routes HTML navigations network-first with cache and offline fallback, serves hashed/static assets cache-first, serves mutable site metadata (including `spectrum.js`) stale-while-revalidate, falls back to cache-first in `ASSETS_CACHE` for all other same-origin non-navigation `GET` requests, and handles client messages for bulk chapter precaching and cache clearing. `manifest.webmanifest` declares app metadata, icon descriptors, and quick-jump shortcuts; `spectrum.js` provides `window.__stochSpectrum` for synchronous OKLCH/SVG spectral-accent initialization in `theme/index.hbs`; `offline.html` renders the offline fallback UI, synchronizes the light/dark palette from `localStorage`, localizes UI copy across the 11 translated editions when appropriate, and populates cached chapter links from Cache Storage.

## Interface

- Cache constants `SHELL_CACHE` (`"stochology-pwa-v1-shell"`), `PAGES_CACHE` (`"stochology-pwa-v1-pages"`), `ASSETS_CACHE` (`"stochology-pwa-v1-assets"`), `VALID_CACHES`, and `PRECACHE_PATHS` (8 shell paths) (`[sw.js:SHELL_CACHE]`, `[sw.js:PAGES_CACHE]`, `[sw.js:ASSETS_CACHE]`, `[sw.js:VALID_CACHES]`, `[sw.js:PRECACHE_PATHS]`).
- Route classifiers `HASHED_OR_STATIC_RE`, `MUTABLE_ASSET_RE`, `isHtmlNavigation(request)`, `isPageUrl(urlString)`, `isCacheableBasic(response)`, and `scopeUrl(rel)` (`[sw.js:HASHED_OR_STATIC_RE]`, `[sw.js:MUTABLE_ASSET_RE]`, `[sw.js:isHtmlNavigation]`, `[sw.js:isPageUrl]`, `[sw.js:isCacheableBasic]`, `[sw.js:scopeUrl]`).
- Fetch and batch-caching handlers `handleNavigationFetch(event, request)`, `handleCacheFirst(request, cacheName)`, `handleStaleWhileRevalidate(event, request)`, `cacheUrlsInBatches(event, rawUrls)`, `readOfflineStatus()`, and `postReply(event, payload)` (`[sw.js:handleNavigationFetch]`, `[sw.js:handleCacheFirst]`, `[sw.js:handleStaleWhileRevalidate]`, `[sw.js:cacheUrlsInBatches]`, `[sw.js:readOfflineStatus]`, `[sw.js:postReply]`).
- Service Worker event listeners `install`, `activate`, `fetch`, and `message` (accepting `SKIP_WAITING`, `GET_OFFLINE_STATUS`, `CACHE_URLS`, `CLEAR_OFFLINE_CACHE`; emitting `OFFLINE_STATUS`, `CACHE_PROGRESS`, `CACHE_COMPLETE`) (`[sw.js:install]`, `[sw.js:activate]`, `[sw.js:fetch]`, `[sw.js:message]`).
- Web App Manifest fields in `manifest.webmanifest`: `id` (`"./"`), `name`, `short_name`, `start_url` (`"./?source=pwa"`), `scope` (`"./"`), `display` (`"standalone"`), `display_override`, `background_color` (`"#ffffff"`), `theme_color` (`"#715900"`), `icons` (4 entries), and `shortcuts` (4 entries: `./00-preface.html`, `./part-i-introduction.html`, `./41-the-triad-and-the-minimum.html`, `./appendix-g-glossary.html`) (`[manifest.webmanifest:id]`, `[manifest.webmanifest:start_url]`, `[manifest.webmanifest:icons]`, `[manifest.webmanifest:shortcuts]`).
- Offline fallback page theme hook `data-theme` driven by `localStorage` keys `mdbook-theme` (`light` / `dark` plus legacy palette fallback) and `stoch-spectrum` (`0`–`340` spectral accent position, defaulting to `T3` at `pos = 125` / `H = 90°`, `#ffffff`/`#000000` canvas, `#715900`/`#d9ad09` primary, `#006876`/`#00c9e1` secondary, `#8c2e87`/`#e98ce1` tertiary, and unified silver reticle), plus `ul#cached-list` container (`[offline.html:mdbook-theme]`, `[offline.html:data-theme]`, `[offline.html:cached-list]`).
- Pre-paint spectral theme module `spectrum.js` (`window.__stochSpectrum`, copied to site root by `tools/build_web_assets.py` and listed in `assets/offline-manifest.json` for `"Save book offline"`).

## Invariants

- Only responses with `response.status === 200` and `response.type === "basic"` are written to Cache Storage (`[sw.js:isCacheableBasic]`).
- Fetch interception skips non-`GET` requests, requests with a `range` header, cross-origin URLs (`url.origin !== self.location.origin`), and `.pdf` URLs (`[sw.js:fetch]`).
- Activation pruning deletes only cache keys prefixed with `"stochology-pwa-"` that are not in `VALID_CACHES` (`[sw.js:activate]`).
- Stale-while-revalidate routes `/mathjax.js`, `/spectrum.js`, `/theme/book.css`, and `/manifest.webmanifest` to `SHELL_CACHE`, and all other matching mutable assets to `ASSETS_CACHE` (`[sw.js:handleStaleWhileRevalidate]`).
- Same-origin non-navigation `GET` requests matching neither `HASHED_OR_STATIC_RE` nor `MUTABLE_ASSET_RE` fall back through `handleCacheFirst(request, ASSETS_CACHE)` (`[sw.js:fetch]`, `[sw.js:handleCacheFirst]`).
- `cacheUrlsInBatches` resolves URLs against `self.registration.scope`, drops cross-origin and `.pdf` entries, strips URL hashes, deduplicates, fetches in batches of `6`, and stores pages in `PAGES_CACHE` (`isPageUrl`) and non-pages in `ASSETS_CACHE` (`[sw.js:cacheUrlsInBatches]`).
- `message` ignores payloads without a string `data.type`, requires `Array.isArray(data.urls)` for `CACHE_URLS`, and `CLEAR_OFFLINE_CACHE` clears `PAGES_CACHE` and `ASSETS_CACHE` while leaving `SHELL_CACHE` intact (`[sw.js:message]`).
- The inline `<head>` script in `offline.html` strips surrounding quotes from `localStorage.getItem("mdbook-theme")`, maps `light`/`dark` (plus legacy palette names), falls back to `prefers-color-scheme: dark` before setting `html[data-theme]`, and reads `stoch-spectrum` to set `--accent` (`[offline.html:data-theme]`).
- The inline `<body>` script in `offline.html` localizes to `pt-BR` only when `navigator.language` matches `/^pt/i` or `location.pathname` matches `/\/pt-BR(\/|$)/i`, enumerates caches matching `/^stochology-pwa-.*-pages$/` while excluding `offline.html` and duplicate URLs, and unhides `#off-empty` when Cache Storage is absent, empty, or rejects (`[offline.html:formatLabel]`, `[offline.html:renderCached]`).

## Side Effects

- `install` opens `SHELL_CACHE`, fetches every `PRECACHE_PATHS` entry with `{ cache: "reload" }`, and puts cacheable basic responses into `SHELL_CACHE` (`[sw.js:install]`).
- `activate` deletes obsolete `"stochology-pwa-*"` caches via `caches.delete` and takes control via `self.clients.claim()` (`[sw.js:activate]`).
- `fetch` issues network requests and writes responses to `PAGES_CACHE` (`handleNavigationFetch`), `ASSETS_CACHE` (`handleCacheFirst` / `handleStaleWhileRevalidate`), or `SHELL_CACHE` (`handleStaleWhileRevalidate`); failed navigations fall back across `PAGES_CACHE`, `SHELL_CACHE`, and cached `./offline.html` (`[sw.js:fetch]`, `[sw.js:handleNavigationFetch]`).
- `message` invokes `self.skipWaiting()`, reads or deletes `PAGES_CACHE`/`ASSETS_CACHE`, fetches `CACHE_URLS` entries with `{ credentials: "same-origin" }`, and posts `OFFLINE_STATUS`, `CACHE_PROGRESS`, and `CACHE_COMPLETE` payloads to `event.source` or all window clients (`[sw.js:message]`, `[sw.js:postReply]`).
- `spectrum.js` reads/writes `localStorage` (`"stoch-spectrum"`) and mutates `document.documentElement` CSS custom properties, `data-stoch-spectrum`, and SVG `feColorMatrix` filter values before first paint.
- `offline.html` reads `localStorage` (`"mdbook-theme"`, `"stoch-spectrum"`) and `window.matchMedia` and mutates `document.documentElement` via `setAttribute("data-theme", ...)` and `--accent` (`[offline.html:data-theme]`).
- The `offline.html` body script conditionally updates `document.documentElement.lang`, `document.title`, and UI text nodes (`#off-kicker`, `#off-title`, `#off-lead`, `#off-retry`, `#off-home`, `#off-cached-title`, `#off-empty`) to `pt-BR` based on `navigator.language` or `location.pathname`, registers a `click` listener on `#off-retry` calling `location.reload()`, and reads `caches.keys()` / `cache.keys()` across `stochology-pwa-*-pages` caches to populate `ul#cached-list` and toggle `#off-empty.hidden` (`[offline.html:cached-list]`, `[offline.html:formatLabel]`, `[offline.html:renderCached]`).

## Verification

- Run: `python3 .github/checks/structure.py` (enforces `check_publishing_parity` for `theme/pwa/sw.js` against `.github/checks/publishing.toml`)
