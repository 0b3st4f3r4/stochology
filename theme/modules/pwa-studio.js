(function () {
  "use strict";
  var S = window.__stochShell;
  if (!S || !S._pwa) return;

  var pwaState = S._pwa.state;
  var wiredMsg = false;
  var wiredControls = false;
  var cacheWatchdog = null;

  function clearCacheWatchdog() {
    if (cacheWatchdog) {
      clearTimeout(cacheWatchdog);
      cacheWatchdog = null;
    }
  }

  function armCacheWatchdog() {
    clearCacheWatchdog();
    cacheWatchdog = setTimeout(function () {
      cacheWatchdog = null;
      if (pwaState.caching) {
        pwaState.caching = false;
        refreshUI();
      }
    }, 120000);
  }

  function isIosSafariNonStandalone() {
    if (typeof navigator === "undefined" || typeof window === "undefined") return false;
    var ua = navigator.userAgent || "";
    var isIos = /iPad|iPhone|iPod/.test(ua) || (navigator.platform === "MacIntel" && navigator.maxTouchPoints > 1);
    var isStandalone =
      (window.matchMedia && window.matchMedia("(display-mode: standalone)").matches) ||
      navigator.standalone === true;
    return isIos && !isStandalone && /Safari/.test(ua) && !/CriOS|FxiOS|EdgiOS/.test(ua);
  }

  function getSwContainer() {
    try {
      return (typeof navigator !== "undefined" && "serviceWorker" in navigator && navigator.serviceWorker) || null;
    } catch (e) { return null; }
  }

  function getActiveSwTarget() {
    var sw = getSwContainer();
    if (!sw) return Promise.resolve(null);
    if (sw.controller) return Promise.resolve(sw.controller);
    if (!sw.ready) return Promise.resolve(null);
    return sw.ready
      .then(function (reg) {
        var cur = getSwContainer();
        return (cur && cur.controller) || (reg && reg.active) || null;
      })
      .catch(function () { return null; });
  }

  function requestOfflineStatus() {
    getActiveSwTarget().then(function (sw) {
      if (sw) sw.postMessage({ type: "GET_OFFLINE_STATUS" });
    });
  }

  function refreshUI() {
    var statusEl = document.getElementById("stoch-pwa-status");
    var progressEl = document.getElementById("stoch-pwa-progress");
    var cacheBtn = document.getElementById("stoch-pwa-cache-btn");
    var installBtn = document.getElementById("stoch-pwa-install-btn");
    var online = typeof navigator === "undefined" || navigator.onLine !== false;

    if (statusEl) {
      if (pwaState.caching && pwaState.total > 0) {
        statusEl.textContent = S.mt("pwaCachingProgress", "Saving {v}…", pwaState.done + "/" + pwaState.total);
      } else {
        var netLabel = online ? S.mt("pwaOnline", "Online") : S.mt("pwaOffline", "Offline");
        statusEl.textContent = netLabel + " · " + S.mt("pwaCachedPages", "{v} cached pages", pwaState.cachedPages);
      }
    }
    if (progressEl) {
      if (pwaState.caching && pwaState.total > 0) {
        var pct = Math.min(100, Math.round((pwaState.done / pwaState.total) * 100));
        progressEl.hidden = false;
        progressEl.style.display = "";
        progressEl.value = pct;
        progressEl.style.setProperty("--pwa-progress", pct + "%");
      } else {
        progressEl.hidden = true;
        progressEl.style.display = "none";
      }
    }
    if (cacheBtn) {
      cacheBtn.disabled = !online || pwaState.caching;
    }
    if (installBtn) {
      var showInstall = !!pwaState.deferredInstall;
      installBtn.hidden = !showInstall;
      installBtn.style.display = showInstall ? "" : "none";
    }
  }

  function triggerInstall() {
    if (!pwaState.deferredInstall) return;
    var promptEvent = pwaState.deferredInstall;
    pwaState.deferredInstall = null;
    refreshUI();
    try {
      promptEvent.prompt();
      if (promptEvent.userChoice && typeof promptEvent.userChoice.then === "function") {
        promptEvent.userChoice.then(function () {
          refreshUI();
        }).catch(function () {});
      }
    } catch (e) {}
  }

  function collectBookUrlsForOffline() {
    var seen = {};
    var urls = [];
    function addUrl(raw, baseHref) {
      if (!raw) return;
      try {
        var u = new URL(raw, baseHref || window.location.href);
        if (u.origin !== window.location.origin) return;
        if (u.pathname.toLowerCase().endsWith(".pdf")) return;
        u.hash = "";
        if (!seen[u.href]) {
          seen[u.href] = true;
          urls.push(u.href);
        }
      } catch (e) {}
    }
    addUrl(window.location.href);
    var links = document.querySelectorAll("#mdbook-sidebar a[href]");
    for (var i = 0; i < links.length; i++) {
      addUrl(links[i].getAttribute("href"));
    }
    var siteAbs = new URL(S.getSiteRoot() || "./", window.location.href).href;
    return window
      .fetch(siteAbs + "assets/offline-manifest.json", { credentials: "same-origin" })
      .then(function (r) { return r.ok ? r.json() : null; })
      .then(function (data) {
        var curLang = typeof S.getCurrentLang === "function" ? S.getCurrentLang() : "en";
        if (data && Array.isArray(data.assets)) {
          for (var j = 0; j < data.assets.length; j++) {
            var assetPath = data.assets[j];
            var ovMatch = typeof assetPath === "string" && assetPath.match(/^assets\/data\/[a-z0-9-]+\.([a-z]{2}(?:-[A-Z]{2})?)\.json$/);
            if (ovMatch && ovMatch[1] !== curLang) continue;
            addUrl(assetPath, siteAbs);
          }
        }
        return urls;
      })
      .catch(function () { return urls; });
  }

  function startOfflineBookCache() {
    if (pwaState.caching) return;
    pwaState.caching = true;
    pwaState.done = 0;
    pwaState.total = 0;
    refreshUI();
    armCacheWatchdog();
    collectBookUrlsForOffline().then(function (urls) {
      if (!urls.length) {
        clearCacheWatchdog();
        pwaState.caching = false;
        refreshUI();
        var emptyMsg = S.mt("pwaSwUnavailable", "Offline cache unavailable (no pages found or service worker inactive).");
        var st0 = document.getElementById("stoch-pwa-status");
        if (st0) st0.textContent = emptyMsg;
        S.announceStatus(emptyMsg);
        return;
      }
      return getActiveSwTarget().then(function (sw) {
        if (!sw) {
          clearCacheWatchdog();
          pwaState.caching = false;
          refreshUI();
          var msg = S.mt("pwaSwUnavailable", "Offline cache unavailable (service worker inactive; requires HTTPS or localhost).");
          var statusEl = document.getElementById("stoch-pwa-status");
          if (statusEl) statusEl.textContent = msg;
          S.announceStatus(msg);
          return;
        }
        pwaState.total = urls.length;
        refreshUI();
        armCacheWatchdog();
        sw.postMessage({ type: "CACHE_URLS", urls: urls });
      });
    }).catch(function () {
      clearCacheWatchdog();
      pwaState.caching = false;
      refreshUI();
    });
  }

  function showUpdateToast(waitingWorker) {
    if (!waitingWorker || typeof document === "undefined" || !document.body) return;
    var existing = document.querySelector(".stoch-pwa-toast");
    if (existing && existing.parentNode) existing.parentNode.removeChild(existing);

    var toast = S.makeEl("div", "stoch-pwa-toast", { role: "status", "aria-live": "polite" });
    toast.appendChild(S.makeEl("span", "stoch-pwa-toast-msg", null, S.mt("pwaUpdateMsg", "A new edition of Stochology is ready.")));
    var reloadBtn = S.makeEl("button", "stoch-pwa-toast-btn", { type: "button" }, S.mt("pwaReload", "Reload"));
    var dismissBtn = S.makeEl("button", "stoch-pwa-toast-dismiss", { type: "button", "aria-label": S.mt("pwaDismiss", "Dismiss update notice") }, "✕");
    toast.appendChild(reloadBtn);
    toast.appendChild(dismissBtn);
    document.body.appendChild(toast);

    var reloading = false;
    if (typeof waitingWorker.addEventListener === "function") {
      waitingWorker.addEventListener("statechange", function () {
        if (waitingWorker.state === "redundant") reloading = false;
      });
    }
    reloadBtn.addEventListener("click", function () {
      if (reloading) return;
      reloading = true;
      navigator.serviceWorker.addEventListener("controllerchange", function () {
        window.location.reload();
      }, { once: true });
      waitingWorker.postMessage({ type: "SKIP_WAITING" });
    });
    dismissBtn.addEventListener("click", function () {
      if (toast.parentNode) toast.parentNode.removeChild(toast);
    });
  }

  function ensureSwMessages() {
    var sw = getSwContainer();
    if (wiredMsg || !sw || typeof sw.addEventListener !== "function") return;
    wiredMsg = true;
    try {
      sw.addEventListener("message", function (event) {
        var data = event.data;
        if (!data || typeof data.type !== "string") return;
        if (data.type === "OFFLINE_STATUS") {
          pwaState.cachedPages = typeof data.cachedPages === "number" ? data.cachedPages : 0;
          if (data.cancelled) {
            clearCacheWatchdog();
            pwaState.caching = false;
            pwaState.done = 0;
            pwaState.total = 0;
          }
          refreshUI();
        } else if (data.type === "CACHE_PROGRESS") {
          pwaState.caching = true;
          pwaState.done = typeof data.done === "number" ? data.done : 0;
          pwaState.total = typeof data.total === "number" ? data.total : pwaState.total;
          armCacheWatchdog();
          refreshUI();
        } else if (data.type === "CACHE_COMPLETE") {
          clearCacheWatchdog();
          pwaState.caching = false;
          pwaState.cachedPages = typeof data.cachedPages === "number" ? data.cachedPages : pwaState.cachedPages;
          refreshUI();
          S.announceStatus(S.mt("pwaSavedDone", "Saved {v} pages for offline reading", pwaState.cachedPages));
        }
      });
    } catch (e) {}
  }

  function attach(secPwa) {
    ensureSwMessages();
    if (!wiredControls) {
      wiredControls = true;
      var cacheBtn = document.getElementById("stoch-pwa-cache-btn");
      var installBtn = document.getElementById("stoch-pwa-install-btn");
      if (cacheBtn) cacheBtn.addEventListener("click", startOfflineBookCache);
      if (installBtn) installBtn.addEventListener("click", triggerInstall);
      if (secPwa && isIosSafariNonStandalone() && !secPwa.querySelector(".stoch-studio-pwa-hint")) {
        secPwa.appendChild(S.makeEl("p", "stoch-studio-pwa-hint", null, S.mt("pwaIosHint", "iOS Safari: Share → Add to Home Screen")));
      }
    }
    refreshUI();
    requestOfflineStatus();
  }

  ensureSwMessages();
  S.registerFeature("pwa-studio", {
    attach: attach,
    refreshUI: refreshUI,
    triggerInstall: triggerInstall,
    showUpdateToast: showUpdateToast
  });
})();
