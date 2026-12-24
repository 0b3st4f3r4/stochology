/* Stochology Service Worker — Offline Shell, Chapter Cache & Asset Strategy */
"use strict";

var SHELL_CACHE = "stochology-pwa-v3-shell";
var PAGES_CACHE = "stochology-pwa-v3-pages";
var ASSETS_CACHE = "stochology-pwa-v3-assets";
var VALID_CACHES = [SHELL_CACHE, PAGES_CACHE, ASSETS_CACHE];
var MAX_BATCH_URLS = 500;
var cacheGeneration = 0;
var activeBatchGen = 0;

var PRECACHE_PATHS = [
  "./",
  "./index.html",
  "./offline.html",
  "./manifest.webmanifest",
  "./mathjax.js",
  "./theme/book.css",
  "./favicon.svg",
  "./icons/icon-192.png"
];

var HASHED_OR_STATIC_RE =
  /(?:-[0-9a-f]{8}\.(?:css|js|woff2?|svg|png|jpe?g)$|\/(?:mathjax|fonts|plates|figures|icons)\/)/i;
var MUTABLE_ASSET_RE =
  /(?:\/(?:mathjax\.js|spectrum\.js|theme\/(?:tokens|book)\.css|toc\.js|searchindex[^/]*\.js|manifest\.webmanifest)|\/assets\/(?:modules\/|data\/|offline-manifest\.json|stoch_abi\.wasm)).*$/i;
var MODULE_ASSET_RE = /\/assets\/modules\/[^/]+\.js$/i;
var CODE_ASSET_RE = /\.(?:m?js|css|json|wasm)(?:$|[?#])/i;

function scopeUrl(rel) {
  return new URL(rel, self.registration.scope).href;
}

function isCacheableBasic(response, requestUrl) {
  if (!(response && response.status === 200 && response.type === "basic")) return false;
  if (response.headers && typeof response.headers.get === "function") {
    if (response.headers.get("content-length") === "0") return false;
    var url = requestUrl || response.url || "";
    if (CODE_ASSET_RE.test(url)) {
      var ctype = String(response.headers.get("content-type") || "").toLowerCase();
      if (ctype.indexOf("text/html") !== -1) return false;
    }
  }
  return true;
}

function isHtmlNavigation(request) {
  if (request.mode === "navigate") return true;
  var accept = request.headers.get("accept") || "";
  return accept.indexOf("text/html") !== -1;
}

function isPageUrl(urlString) {
  var path = new URL(urlString).pathname.toLowerCase();
  return path === "/" || path.charAt(path.length - 1) === "/" || path.endsWith(".html");
}

function broadcastClients(payload) {
  return self.clients.matchAll({ type: "window" }).then(function (clients) {
    for (var i = 0; i < clients.length; i++) {
      clients[i].postMessage(payload);
    }
  });
}

function postReply(event, payload) {
  if (event && event.source && typeof event.source.postMessage === "function") {
    event.source.postMessage(payload);
    return Promise.resolve();
  }
  return broadcastClients(payload);
}

function readOfflineStatus() {
  return Promise.all([
    caches.open(PAGES_CACHE).then(function (c) { return c.keys(); }),
    caches.open(ASSETS_CACHE).then(function (c) { return c.keys(); })
  ]).then(function (results) {
    return {
      type: "OFFLINE_STATUS",
      cachedPages: results[0].length,
      cachedAssets: results[1].length
    };
  });
}

self.addEventListener("install", function (event) {
  event.waitUntil(
    caches.open(SHELL_CACHE).then(function (cache) {
      return Promise.allSettled(
        PRECACHE_PATHS.map(function (rel) {
          var url = scopeUrl(rel);
          return fetch(new Request(url, { cache: "reload" })).then(function (res) {
            if (isCacheableBasic(res, url)) {
              return cache.put(url, res);
            }
          });
        })
      );
    })
  );
});

self.addEventListener("activate", function (event) {
  event.waitUntil(
    caches.keys().then(function (keys) {
      return Promise.all(
        keys.map(function (key) {
          if (key.indexOf("stochology-pwa-") === 0 && VALID_CACHES.indexOf(key) === -1) {
            return caches.delete(key);
          }
          return Promise.resolve(false);
        })
      );
    }).then(function () {
      return self.clients.claim();
    })
  );
});

var SHELL_MUTABLE_RE = /\/(?:mathjax\.js|spectrum\.js|theme\/(?:tokens|book)\.css|manifest\.webmanifest)(?:$|\?)/;

function putIfBasic(event, cacheOrName, key, response) {
  if (!isCacheableBasic(response, key)) return;
  var copy = response.clone();
  var p = typeof cacheOrName === "string"
    ? caches.open(cacheOrName).then(function (c) { return c.put(key, copy); })
    : cacheOrName.put(key, copy);
  event.waitUntil(p.catch(function () {}));
}

function matchWithSearch(cache, url) {
  return cache.match(url).then(function (hit) {
    return hit || cache.match(url, { ignoreSearch: true });
  });
}

function handleNavigationFetch(event, request) {
  return fetch(request)
    .then(function (response) {
      putIfBasic(event, PAGES_CACHE, request.url, response);
      return response;
    })
    .catch(function () {
      return caches.open(PAGES_CACHE).then(function (pageCache) {
        return matchWithSearch(pageCache, request.url);
      }).then(function (hit) {
        if (hit) return hit;
        return caches.open(SHELL_CACHE).then(function (shellCache) {
          return matchWithSearch(shellCache, request.url).then(function (shellHit) {
            return shellHit || shellCache.match(scopeUrl("./offline.html"));
          });
        });
      }).then(function (res) {
        return res || new Response("Offline", {
          status: 503,
          statusText: "Service Unavailable",
          headers: { "Content-Type": "text/plain; charset=utf-8" }
        });
      });
    });
}

function handleCacheFirst(event, request) {
  return caches.open(ASSETS_CACHE).then(function (cache) {
    return cache.match(request.url).then(function (cached) {
      if (isCacheableBasic(cached, request.url)) return cached;
      return caches.open(SHELL_CACHE).then(function (sc) {
        return sc.match(request.url);
      }).then(function (shellCached) {
        if (isCacheableBasic(shellCached, request.url)) return shellCached;
        return fetch(request).then(function (response) {
          putIfBasic(event, cache, request.url, response);
          return response;
        });
      });
    });
  });
}

function handleNetworkFirstAsset(event, request) {
  var cacheKey = request.url;
  try {
    var parsed = new URL(request.url);
    if (MODULE_ASSET_RE.test(parsed.pathname)) cacheKey = parsed.origin + parsed.pathname;
  } catch (e) {}
  return caches.open(ASSETS_CACHE).then(function (cache) {
    return fetch(request)
      .then(function (response) {
        if (isCacheableBasic(response, cacheKey)) {
          putIfBasic(event, cache, cacheKey, response);
          return response;
        }
        return cache.match(cacheKey).then(function (cached) {
          return isCacheableBasic(cached, cacheKey) ? cached : response;
        });
      })
      .catch(function () {
        return cache.match(cacheKey).then(function (cached) {
          if (isCacheableBasic(cached, cacheKey)) return cached;
          return new Response("Offline", {
            status: 503,
            statusText: "Service Unavailable",
            headers: { "Content-Type": "text/plain; charset=utf-8" }
          });
        });
      });
  });
}

function handleStaleWhileRevalidate(event, request) {
  var targetCacheName = SHELL_MUTABLE_RE.test(request.url) ? SHELL_CACHE : ASSETS_CACHE;

  return caches.open(targetCacheName).then(function (cache) {
    return cache.match(request.url).then(function (cached) {
      var networkPromise = fetch(request).then(function (response) {
        putIfBasic(event, cache, request.url, response);
        return response;
      });
      if (isCacheableBasic(cached, request.url)) {
        event.waitUntil(networkPromise.catch(function () {}));
        return cached;
      }
      return networkPromise;
    });
  });
}

self.addEventListener("fetch", function (event) {
  var request = event.request;
  if (!request || request.method !== "GET") return;
  if (request.headers.has("range")) return;

  var url;
  try {
    url = new URL(request.url);
  } catch (e) {
    return;
  }
  if (url.origin !== self.location.origin) return;
  if (url.pathname.toLowerCase().endsWith(".pdf")) return;

  if (isHtmlNavigation(request)) {
    event.respondWith(handleNavigationFetch(event, request));
    return;
  }

  event.respondWith(
    MODULE_ASSET_RE.test(url.pathname)
      ? handleNetworkFirstAsset(event, request)
      : (!HASHED_OR_STATIC_RE.test(url.pathname) && MUTABLE_ASSET_RE.test(url.pathname)
        ? handleStaleWhileRevalidate(event, request)
        : handleCacheFirst(event, request))
  );
});

function cacheUrlsInBatches(event, rawUrls) {
  var gen = ++cacheGeneration;
  activeBatchGen = gen;
  var seen = Object.create(null);
  var urls = [];
  var limit = Math.min(rawUrls.length, MAX_BATCH_URLS);
  for (var i = 0; i < limit; i++) {
    if (typeof rawUrls[i] !== "string" || !rawUrls[i]) continue;
    try {
      var resolved = new URL(rawUrls[i], self.registration.scope);
      if (resolved.protocol !== "http:" && resolved.protocol !== "https:") continue;
      if (resolved.origin !== self.location.origin) continue;
      if (resolved.pathname.toLowerCase().endsWith(".pdf")) continue;
      resolved.hash = "";
      var href = resolved.href;
      if (!seen[href]) {
        seen[href] = true;
        urls.push(href);
      }
    } catch (e) {}
  }

  var total = urls.length;
  var done = 0;
  var failed = 0;
  var batchSize = 6;
  var index = 0;

  function nextBatch() {
    if (gen !== cacheGeneration) return Promise.resolve();
    if (index >= total) {
      return caches.open(PAGES_CACHE).then(function (c) {
        return c.keys();
      }).catch(function () {
        return [];
      }).then(function (keys) {
        if (gen !== cacheGeneration) return;
        activeBatchGen = 0;
        return postReply(event, {
          type: "CACHE_COMPLETE",
          cachedPages: keys.length,
          failed: failed
        });
      });
    }
    var slice = urls.slice(index, index + batchSize);
    index += batchSize;
    return Promise.all(
      slice.map(function (href) {
        var cacheName = isPageUrl(href) ? PAGES_CACHE : ASSETS_CACHE;
        return caches.open(cacheName).then(function (cache) {
          return fetch(new Request(href, { credentials: "same-origin" }))
            .then(function (res) {
              if (gen !== cacheGeneration) return;
              if (isCacheableBasic(res, href)) {
                return cache.put(href, res);
              }
              failed += 1;
            });
        }).catch(function () {
          failed += 1;
        }).then(function () {
          done += 1;
        });
      })
    ).then(function () {
      if (gen !== cacheGeneration) return;
      return postReply(event, {
        type: "CACHE_PROGRESS",
        done: done,
        total: total
      });
    }).then(nextBatch);
  }

  return nextBatch();
}

self.addEventListener("message", function (event) {
  if (!event || event.origin !== self.location.origin) return;
  var data = event.data;
  if (!data || typeof data.type !== "string") return;

  if (data.type === "SKIP_WAITING") {
    self.skipWaiting();
    return;
  }

  if (data.type === "GET_OFFLINE_STATUS") {
    event.waitUntil(
      readOfflineStatus().then(function (status) {
        return postReply(event, status);
      })
    );
    return;
  }

  if (data.type === "CACHE_URLS" && Array.isArray(data.urls)) {
    event.waitUntil(cacheUrlsInBatches(event, data.urls));
    return;
  }

  if (data.type === "CLEAR_OFFLINE_CACHE") {
    var hadActive = activeBatchGen !== 0;
    cacheGeneration += 1;
    activeBatchGen = 0;
    event.waitUntil(
      Promise.all([
        caches.delete(PAGES_CACHE),
        caches.delete(ASSETS_CACHE)
      ]).then(function () {
        var statusMsg = {
          type: "OFFLINE_STATUS",
          cachedPages: 0,
          cachedAssets: 0,
          cancelled: hadActive
        };
        if (hadActive) {
          return Promise.all([
            broadcastClients(statusMsg),
            broadcastClients({ type: "CACHE_COMPLETE", cachedPages: 0, failed: 0, cancelled: true })
          ]);
        }
        return broadcastClients(statusMsg);
      })
    );
  }
});
