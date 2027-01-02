(function () {
  "use strict";

  var REPO_URL = "https://github.com/0b3st4f3r4/stochology";

  function getPathToRoot() {
    if (typeof window !== "undefined" && typeof window.path_to_root === "string") {
      return window.path_to_root;
    }
    if (typeof path_to_root === "string") {
      return path_to_root;
    }
    return "";
  }

  var PDF_EDITIONS = [
    { code: "en", label: "English", file: "stochology.pdf" },
    { code: "pt-BR", label: "Português (Brasil)" },
    { code: "es", label: "Español" },
    { code: "zh-CN", label: "中文（简体）" },
    { code: "hi", label: "हिन्दी" },
    { code: "ru", label: "Русский" },
    { code: "ar", label: "العربية", rtl: true },
    { code: "af", label: "Afrikaans" },
    { code: "fr", label: "Français" },
    { code: "it", label: "Italiano" },
    { code: "de", label: "Deutsch" },
    { code: "ja", label: "日本語" }
  ];

  var TRANSLATED_LANGS = PDF_EDITIONS.slice(1).map(function (e) { return e.code; });

  function matchTranslatedLang(candidate) {
    if (!candidate) return null;
    var norm = String(candidate).trim().toLowerCase();
    for (var i = 0; i < TRANSLATED_LANGS.length; i++) {
      if (TRANSLATED_LANGS[i].toLowerCase() === norm) return TRANSLATED_LANGS[i];
    }
    return null;
  }

  function getCurrentLang() {
    if (typeof document !== "undefined" && document.documentElement) {
      var htmlLang = matchTranslatedLang(document.documentElement.getAttribute("lang"));
      if (htmlLang) return htmlLang;
    }
    if (typeof window !== "undefined" && window.location && typeof window.location.pathname === "string") {
      var parts = window.location.pathname.split("/");
      var dirs = parts.slice(0, -1);
      for (var i = dirs.length - 1; i >= 0; i--) {
        var hit = matchTranslatedLang(dirs[i]);
        if (hit) return hit;
      }
    }
    return "en";
  }

  function getSiteRoot() {
    var root = getPathToRoot();
    return getCurrentLang() === "en" ? root : root + "../";
  }

  function getCurrentPageFile() {
    if (typeof window === "undefined" || !window.location || typeof window.location.pathname !== "string") {
      return "index.html";
    }
    var path = window.location.pathname;
    if (!path || path.charAt(path.length - 1) === "/") return "index.html";
    var seg = path.slice(path.lastIndexOf("/") + 1);
    if (!seg || matchTranslatedLang(seg)) return "index.html";
    return seg;
  }

  function mt(key, fallback, value) {
    var i18n = typeof window !== "undefined" ? window.__stochI18n : null;
    var lang = getCurrentLang();
    var msg = (i18n && i18n[lang] && i18n[lang][key]) || (i18n && i18n.en && i18n.en[key]) || fallback || key;
    return value !== undefined ? msg.replace("{v}", String(value)) : msg;
  }

  function makeEl(tag, cls, attrs, text) {
    var node = document.createElement(tag);
    if (cls) node.className = cls;
    if (attrs) {
      for (var k in attrs) {
        if (Object.prototype.hasOwnProperty.call(attrs, k) && attrs[k] !== null && attrs[k] !== undefined) {
          node.setAttribute(k, attrs[k]);
        }
      }
    }
    if (text !== undefined && text !== null) node.textContent = text;
    return node;
  }

  function isEditableTarget(el) {
    if (!el || !el.tagName) return false;
    if (el.isContentEditable) return true;
    var tag = el.tagName.toUpperCase();
    return tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT";
  }

  function isAnyDialogOpen() {
    if (typeof document === "undefined") return false;
    return !!document.querySelector("dialog[open]");
  }

  function isTouchUI() {
    if (typeof window === "undefined") return false;
    try {
      if (window.matchMedia && window.matchMedia("(pointer: coarse)").matches) return true;
      if (window.matchMedia && window.matchMedia("(hover: none) and (max-width: 900px)").matches) return true;
    } catch (e) {}
    return typeof navigator !== "undefined" && (navigator.maxTouchPoints || 0) > 0 && (window.innerWidth || 1024) <= 900;
  }

  function ensureA11yAnnouncer() {
    if (typeof document === "undefined" || !document.body) return null;
    var el = document.getElementById("stoch-a11y-announcer");
    if (el) return el;
    el = makeEl("div", "sr-only stoch-sr-only", {
      id: "stoch-a11y-announcer", role: "status", "aria-live": "polite", "aria-atomic": "true"
    });
    document.body.appendChild(el);
    return el;
  }

  var announceTimer = null;
  function announceStatus(message) {
    if (!message) return;
    var el = ensureA11yAnnouncer();
    if (!el) return;
    if (announceTimer) clearTimeout(announceTimer);
    el.textContent = "";
    announceTimer = setTimeout(function () {
      el.textContent = message;
    }, 20);
  }

  var MATH_SEGMENT_RE = /\\[\s\S]|(\$\$(?:\\[\s\S]|[^\\$]|\$(?!\$))*\$\$|\$(?:\\[\s\S]|[^\\$])+\$)/g;

  function normalizeMathText(text) {
    if (text.indexOf("$") === -1) return text;
    return text.replace(MATH_SEGMENT_RE, function (m, seg) {
      if (!seg) return m;
      return seg
        .replace(/[‘’]/g, "'")
        .replace(/(\\[\s\S])|%/g, function (pm, esc) {
          return esc ? esc : "\\%";
        });
    });
  }

  function injectSkipLink() {
    if (typeof document === "undefined" || !document.body) return;
    if (document.querySelector(".stoch-skip-link, .lab-skip-link")) return;
    var mainEl = document.getElementById("mdbook-content") || document.querySelector("main");
    if (!mainEl) return;
    if (!mainEl.id) mainEl.id = "mdbook-content";
    if (!mainEl.hasAttribute("tabindex")) mainEl.setAttribute("tabindex", "-1");
    document.body.insertBefore(makeEl("a", "stoch-skip-link", { id: "stoch-skip-link", href: "#" + mainEl.id }, mt("skipToMain", "Skip to main content")), document.body.firstChild);
  }

  function buildEditionLabel(edition) {
    var labelSpan = document.createElement("span");
    if (edition.rtl) {
      labelSpan.appendChild(makeEl("bdi", null, { dir: "rtl" }, edition.label));
    } else {
      labelSpan.textContent = edition.label;
    }
    return labelSpan;
  }

  function wireActionMenu(toggle, list, optionSelector, onBeforeOpen, getDefaultFocusIndex, optionsCfg) {
    optionsCfg = optionsCfg || {};

    function getOptions() {
      return list.querySelectorAll(optionSelector);
    }

    function focusOption(index) {
      var options = getOptions();
      if (!options.length) return;
      var wrapped = ((index % options.length) + options.length) % options.length;
      options[wrapped].focus();
    }

    var pendingFocusIndex = null;
    function onOpen() {
      if (onBeforeOpen) onBeforeOpen();
      if (pendingFocusIndex !== null) {
        focusOption(pendingFocusIndex);
        pendingFocusIndex = null;
        return;
      }
      var idx = getDefaultFocusIndex ? getDefaultFocusIndex(getOptions()) : 0;
      focusOption(idx >= 0 ? idx : 0);
    }

    var pm = wirePopoverMenu(toggle, list, onOpen);
    list._stochMenuApi = pm;

    toggle.addEventListener("keydown", function (event) {
      if (event.key === "ArrowDown" || event.key === "Home") {
        event.preventDefault();
        pendingFocusIndex = 0;
        if (isMenuOpen(list)) focusOption(0);
        else pm.open();
      } else if (event.key === "ArrowUp" || event.key === "End") {
        event.preventDefault();
        pendingFocusIndex = -1;
        if (isMenuOpen(list)) focusOption(-1);
        else pm.open();
      }
    });

    list.addEventListener("keydown", function (event) {
      var options = getOptions();
      if (!options.length) return;
      var active = document.activeElement && document.activeElement.closest
        ? document.activeElement.closest(optionSelector)
        : null;
      var idx = -1;
      for (var k = 0; k < options.length; k++) {
        if (options[k] === active) {
          idx = k;
          break;
        }
      }
      if (event.key === "ArrowLeft" || event.key === "ArrowRight") {
        event.preventDefault();
        event.stopPropagation();
      } else if (event.key === "ArrowDown") {
        event.preventDefault();
        focusOption(idx < 0 ? 0 : idx + 1);
      } else if (event.key === "ArrowUp") {
        event.preventDefault();
        focusOption(idx < 0 ? options.length - 1 : idx - 1);
      } else if (event.key === "Home") {
        event.preventDefault();
        focusOption(0);
      } else if (event.key === "End") {
        event.preventDefault();
        focusOption(options.length - 1);
      }
    });

    list.addEventListener("click", function (event) {
      var option = event.target.closest(optionSelector);
      if (!option) return;
      if (optionsCfg.onOptionClick && optionsCfg.onOptionClick(option, event) === true) {
        return;
      }
      if (optionsCfg.keepOpenOnClick) return;
      pm.close();
      focusVisibleToggle(toggle);
    });
  }

  function buildEditionMenu(cfg) {
    if (typeof document === "undefined" || document.getElementById(cfg.toggleId)) return;
    var rightButtons = document.querySelector("#mdbook-menu-bar .right-buttons");
    if (!rightButtons) return;

    var label = mt(cfg.titleKey, cfg.titleFallback);
    var toggle = makeEl("button", "icon-button stoch-bar-overflow-item " + cfg.toggleCls, {
      type: "button",
      id: cfg.toggleId,
      title: label,
      "aria-label": label,
      "aria-haspopup": "true",
      "aria-expanded": "false",
      "aria-controls": cfg.listId
    });
    toggle.innerHTML = '<span class="fa-svg">' + cfg.svg + "</span>";

    var list = makeEl("ul", "theme-popup " + cfg.listCls, {
      id: cfg.listId,
      role: "menu",
      "aria-label": label
    });

    for (var i = 0; i < PDF_EDITIONS.length; i++) {
      var ed = PDF_EDITIONS[i];
      var item = makeEl("li", null, { role: "none" });
      var option = makeEl("a", "theme " + cfg.optionCls, {
        role: cfg.optionRole,
        lang: ed.code
      });
      if (cfg.configureOption) cfg.configureOption(option, ed);
      var labelSpan = buildEditionLabel(ed);
      labelSpan.className = cfg.labelCls;
      option.appendChild(labelSpan);
      option.appendChild(makeEl("span", cfg.codeCls, null, ed.code));
      item.appendChild(option);
      list.appendChild(item);
    }

    var syncFn = cfg.onInit ? cfg.onInit(list) : null;
    var anchor = cfg.getAnchor(rightButtons);
    rightButtons.insertBefore(toggle, anchor);
    var bodyHost = document.getElementById("mdbook-body-container") || document.body;
    if (bodyHost) bodyHost.appendChild(list);
    else rightButtons.insertBefore(list, anchor);
    wireActionMenu(toggle, list, "." + cfg.optionCls, syncFn, cfg.getDefaultFocus);
  }

  function injectPdfDownloadButton() {
    var siteRoot = getSiteRoot();
    buildEditionMenu({
      toggleId: "stoch-pdf-download",
      toggleCls: "stoch-pdf-download",
      listId: "stoch-pdf-list",
      listCls: "stoch-pdf-popup",
      optionCls: "stoch-pdf-option",
      optionRole: "menuitem",
      labelCls: "stoch-pdf-label",
      codeCls: "stoch-pdf-code",
      titleKey: "pdfTitle",
      titleFallback: "Download PDF editions",
      svg: '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512" aria-hidden="true" focusable="false"><path d="M232 48C232 34.7 242.7 24 256 24C269.3 24 280 34.7 280 48L280 262.1L359 183C368.4 173.6 383.6 173.6 393 183C402.4 192.4 402.4 207.6 393 217L273 337C263.6 346.4 248.4 346.4 239 337L119 217C109.6 207.6 109.6 192.4 119 183C128.4 173.6 143.6 173.6 153 183L232 262.1L232 48Z"/><path d="M72 344C85.3 344 96 354.7 96 368L96 408C96 416.8 103.2 424 112 424L400 424C408.8 424 416 416.8 416 408L416 368C416 354.7 426.7 344 440 344C453.3 344 464 354.7 464 368L464 408C464 443.3 435.3 472 400 472L112 472C76.7 472 48 443.3 48 408L48 368C48 354.7 58.7 344 72 344Z"/></svg>',
      configureOption: function (option, ed) {
        var pdfFile = ed.file || ("stochology-" + ed.code + ".pdf");
        option.href = siteRoot + pdfFile;
        option.setAttribute("download", pdfFile);
      },
      getAnchor: function (rb) {
        return rb.querySelector(".stoch-repo-link, a[href*='github.com']") || document.getElementById("stoch-more-toggle") || rb.firstChild;
      }
    });
  }

  function injectLanguageSwitcher() {
    buildEditionMenu({
      toggleId: "stoch-lang-toggle",
      toggleCls: "stoch-lang-toggle",
      listId: "stoch-lang-list",
      listCls: "stoch-lang-popup",
      optionCls: "stoch-lang-option",
      optionRole: "menuitemradio",
      labelCls: "stoch-lang-label",
      codeCls: "stoch-lang-code",
      titleKey: "languageTitle",
      titleFallback: "Switch language",
      svg: '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" aria-hidden="true" focusable="false"><circle cx="12" cy="12" r="9.25" fill="none" stroke="currentColor" stroke-width="1.8"/><ellipse cx="12" cy="12" rx="4.2" ry="9.25" fill="none" stroke="currentColor" stroke-width="1.6"/><path d="M3.2 9.2h17.6M3.2 14.8h17.6" fill="none" stroke="currentColor" stroke-width="1.6"/></svg>',
      configureOption: function (option, ed) {
        option.setAttribute("aria-checked", "false");
        option.setAttribute("data-lang", ed.code);
      },
      onInit: function (list) {
        function syncLanguageOptions() {
          var activeLang = getCurrentLang();
          var siteRoot = getSiteRoot();
          var pageFile = getCurrentPageFile();
          var hash = typeof window !== "undefined" && window.location && window.location.hash ? window.location.hash : "";
          var options = list.querySelectorAll(".stoch-lang-option");
          for (var j = 0; j < options.length; j++) {
            var opt = options[j];
            var code = opt.getAttribute("data-lang");
            var isSelected = code === activeLang;
            opt.href = (code === "en" ? siteRoot : siteRoot + code + "/") + pageFile + hash;
            opt.classList.toggle("theme-selected", isSelected);
            opt.setAttribute("aria-checked", isSelected ? "true" : "false");
          }
        }
        syncLanguageOptions();
        return syncLanguageOptions;
      },
      getAnchor: function (rb) {
        return document.getElementById("stoch-font-toggle") || document.getElementById("stoch-pdf-download") || rb.firstChild;
      },
      getDefaultFocus: function (options) {
        for (var idx = 0; idx < options.length; idx++) {
          if (options[idx].classList.contains("theme-selected")) return idx;
        }
        return 0;
      }
    });
  }

  function dismissPageLoader() {
    var loader = document.getElementById("stoch-page-loader");
    if (!loader || loader.getAttribute("data-dismissed") === "true") return;
    loader.setAttribute("data-dismissed", "true");

    setTimeout(function () {
      loader.classList.add("stoch-loader-hidden");
      setTimeout(function () {
        if (loader && loader.parentNode) {
          loader.parentNode.removeChild(loader);
        }
      }, 400);
    }, 150);
  }

  function extractRenderedText(el) {
    if (!el) return "";
    if (!el.querySelector || !el.querySelector("mjx-container")) {
      return (el.textContent || "").trim();
    }
    var clone = el.cloneNode(true);
    var mjxHidden = clone.querySelectorAll("mjx-math");
    for (var i = 0; i < mjxHidden.length; i++) {
      if (mjxHidden[i].parentNode) {
        mjxHidden[i].parentNode.removeChild(mjxHidden[i]);
      }
    }
    return (clone.textContent || "").trim();
  }

  function enhanceResponsiveTables(root, refreshLabels) {
    var wrappers = root.querySelectorAll(".table-wrapper");
    for (var j = 0; j < wrappers.length; j++) {
      var wrapper = wrappers[j];
      if (!wrapper.hasAttribute("tabindex")) {
        wrapper.setAttribute("tabindex", "0");
      }
      if (!wrapper.hasAttribute("role")) {
        wrapper.setAttribute("role", "region");
      }
      if (
        (!wrapper.hasAttribute("aria-label") ||
          (refreshLabels && wrapper.getAttribute("data-stoch-auto-label") === "true")) &&
        !wrapper.hasAttribute("aria-labelledby")
      ) {
        var prev = wrapper.previousElementSibling;
        while (prev && !/^H[1-6]$/.test(prev.tagName)) {
          prev = prev.previousElementSibling;
        }
        var label = prev ? extractRenderedText(prev) : mt("specTableAria", "Specification table");
        wrapper.setAttribute("aria-label", label);
        wrapper.setAttribute("data-stoch-auto-label", "true");
      }

      var table = wrapper.querySelector("table");
      if (!table) continue;
      var ths = table.querySelectorAll("thead th");
      if (ths.length >= 3) {
        table.setAttribute("data-responsive-stacked", "true");
        var colLabels = [];
        for (var h = 0; h < ths.length; h++) {
          if (!ths[h].hasAttribute("scope")) {
            ths[h].setAttribute("scope", "col");
          }
          var txt = extractRenderedText(ths[h]);
          colLabels.push(txt);
        }
        var rows = table.querySelectorAll("tbody tr");
        for (var r = 0; r < rows.length; r++) {
          var tds = rows[r].querySelectorAll("td");
          for (var c = 0; c < tds.length; c++) {
            if (
              colLabels[c] &&
              (!tds[c].hasAttribute("data-col-label") ||
                (refreshLabels && tds[c].getAttribute("data-stoch-auto-col-label") === "true"))
            ) {
              tds[c].setAttribute("data-col-label", colLabels[c]);
              tds[c].setAttribute("data-stoch-auto-col-label", "true");
            }
          }
        }
      }
    }
  }

  function enhanceScrollablePreBlocks(root) {
    var pres = root.querySelectorAll("pre");
    for (var i = 0; i < pres.length; i++) {
      var pre = pres[i];
      if (pre.querySelector("code.language-mermaid")) continue;
      if (!pre.hasAttribute("tabindex")) {
        pre.setAttribute("tabindex", "0");
      }
    }
  }

  function updateMathScrollState(el) {
    if (!el) return;
    var sl = el.scrollLeft || 0;
    var cw = el.clientWidth || 0;
    var sw = el.scrollWidth || 0;
    if (sl > 2) el.setAttribute("data-scroll-left", "true");
    else el.removeAttribute("data-scroll-left");
    if (cw > 0 && sl + cw < sw - 2) el.setAttribute("data-scroll-right", "true");
    else el.removeAttribute("data-scroll-right");
  }

  function bindMathScrollWatcher(el) {
    if (!el || el.getAttribute("data-stoch-math-scroll-bound") === "true") return;
    if (typeof el.addEventListener !== "function") return;
    el.setAttribute("data-stoch-math-scroll-bound", "true");
    try {
      el.addEventListener("scroll", function () {
        updateMathScrollState(el);
      }, { passive: true });
    } catch (e) {
      el.addEventListener("scroll", function () {
        updateMathScrollState(el);
      }, false);
    }
  }

  function getHostInnerWidth(host) {
    if (!host) return 0;
    var cw = host.clientWidth || 0;
    if (!cw && typeof host.getBoundingClientRect === "function") {
      cw = host.getBoundingClientRect().width || 0;
    }
    if (cw > 0 && typeof window.getComputedStyle === "function") {
      try {
        var cs = window.getComputedStyle(host);
        if (cs) {
          var pl = parseFloat(cs.paddingLeft) || 0;
          var pr = parseFloat(cs.paddingRight) || 0;
          if (cw > pl + pr) return cw - pl - pr;
        }
      } catch (e) {}
    }
    return cw;
  }

  function enhanceResponsiveMath(root) {
    if (!root || typeof root.querySelectorAll !== "function") return;
    var containers = root.querySelectorAll('mjx-container[jax="CHTML"]');
    var hostWidths = typeof Map === "function" ? new Map() : null;
    var plans = [];
    // Read phase: measure all container/host widths before applying DOM writes to avoid layout thrashing.
    for (var i = 0; i < containers.length; i++) {
      var el = containers[i];
      var isDisplay = el.getAttribute("display") === "true";
      if (isDisplay) {
        var overflows = (el.clientWidth || 0) > 0 && (el.scrollWidth || 0) > el.clientWidth + 2;
        plans.push({ el: el, isDisplay: true, overflows: overflows });
      } else {
        if (typeof el.closest === "function" && el.closest("table")) {
          plans.push({ el: el, isDisplay: false, inTable: true, needsScroll: false });
          continue;
        }
        var host = (typeof el.closest === "function" &&
          el.closest("p, li, blockquote, dd, dt, figcaption, h1, h2, h3, h4, h5, h6, main")) || root;
        var hostW = hostWidths && hostWidths.has(host) ? hostWidths.get(host) : undefined;
        if (hostW === undefined) {
          hostW = getHostInnerWidth(host);
          if (hostWidths) hostWidths.set(host, hostW);
        }
        var inner = typeof el.querySelector === "function" ? (el.querySelector("mjx-math") || el) : el;
        var rectW = typeof inner.getBoundingClientRect === "function"
          ? (inner.getBoundingClientRect().width || 0)
          : 0;
        var mathW = rectW > 0 ? rectW : (el.scrollWidth || 0);
        var needsScroll = hostW > 0 && mathW > hostW - 4;
        plans.push({ el: el, isDisplay: false, inTable: false, needsScroll: needsScroll });
      }
    }
    // Write phase: mutate classes and accessibility attributes without intervening layout reads.
    for (var j = 0; j < plans.length; j++) {
      var plan = plans[j];
      var target = plan.el;
      if (plan.isDisplay) {
        if (target.classList && typeof target.classList.toggle === "function") {
          target.classList.toggle("stoch-math-overflow", plan.overflows);
        }
        if (plan.overflows) {
          if (!target.hasAttribute("tabindex")) {
            target.setAttribute("tabindex", "0");
            target.setAttribute("data-stoch-math-tabindex", "true");
          }
          if (!target.hasAttribute("role")) {
            target.setAttribute("role", "region");
            target.setAttribute("data-stoch-math-role", "true");
          }
          if (!target.hasAttribute("aria-label") && !target.hasAttribute("aria-labelledby")) {
            target.setAttribute("aria-label", mt("scrollEqAria", "Scrollable equation"));
            target.setAttribute("data-stoch-math-label", "true");
          }
          bindMathScrollWatcher(target);
          updateMathScrollState(target);
        } else {
          if (target.hasAttribute("data-scroll-left")) target.removeAttribute("data-scroll-left");
          if (target.hasAttribute("data-scroll-right")) target.removeAttribute("data-scroll-right");
          if (target.getAttribute("data-stoch-math-tabindex") === "true") {
            target.removeAttribute("tabindex");
            target.removeAttribute("data-stoch-math-tabindex");
          }
          if (target.getAttribute("data-stoch-math-role") === "true") {
            target.removeAttribute("role");
            target.removeAttribute("data-stoch-math-role");
          }
          if (target.getAttribute("data-stoch-math-label") === "true") {
            target.removeAttribute("aria-label");
            target.removeAttribute("data-stoch-math-label");
          }
        }
      } else if (plan.inTable) {
        if (target.classList && typeof target.classList.remove === "function") {
          target.classList.remove("stoch-math-inline-scroll");
        }
        if (target.hasAttribute("data-scroll-left")) target.removeAttribute("data-scroll-left");
        if (target.hasAttribute("data-scroll-right")) target.removeAttribute("data-scroll-right");
      } else {
        if (target.classList && typeof target.classList.toggle === "function") {
          target.classList.toggle("stoch-math-inline-scroll", plan.needsScroll);
        }
        if (plan.needsScroll) {
          if (!target.hasAttribute("tabindex")) {
            target.setAttribute("tabindex", "0");
            target.setAttribute("data-stoch-math-tabindex", "true");
          }
          bindMathScrollWatcher(target);
          updateMathScrollState(target);
        } else {
          if (target.hasAttribute("data-scroll-left")) target.removeAttribute("data-scroll-left");
          if (target.hasAttribute("data-scroll-right")) target.removeAttribute("data-scroll-right");
          if (target.getAttribute("data-stoch-math-tabindex") === "true") {
            target.removeAttribute("tabindex");
            target.removeAttribute("data-stoch-math-tabindex");
          }
        }
      }
    }
  }

  var mathResizeTimer = null;
  function scheduleMathResponsiveRefresh() {
    if (mathResizeTimer) clearTimeout(mathResizeTimer);
    mathResizeTimer = setTimeout(function () {
      mathResizeTimer = null;
      var root = document.querySelector("main") || document.body;
      if (root) enhanceResponsiveMath(root);
    }, 150);
  }

  if (typeof window !== "undefined" && typeof window.addEventListener === "function") {
    window.addEventListener("resize", scheduleMathResponsiveRefresh, { passive: true });
    window.addEventListener("orientationchange", scheduleMathResponsiveRefresh, { passive: true });
  }
  if (typeof document !== "undefined" && document.fonts && document.fonts.ready && typeof document.fonts.ready.then === "function") {
    document.fonts.ready.then(function () {
      var root = document.querySelector("main") || document.body;
      if (root) enhanceResponsiveMath(root);
    });
  }

  function setupPlateZoomModals(root) {
    var plates = root.querySelectorAll("figure.stoch-art-plate");
    for (var i = 0; i < plates.length; i++) {
      (function (plate) {
        if (plate.getAttribute("data-plate-zoom-ready") === "true") return;
        var media = plate.querySelector(".stoch-art-plate-media");
        var img = media ? media.querySelector("img") : null;
        if (!media || !img) return;
        plate.setAttribute("data-plate-zoom-ready", "true");

        function resolvePlateMeta() {
          var titleNode = plate.querySelector(".stoch-art-plate-title");
          var kickerNode = plate.querySelector(".stoch-art-plate-kicker");
          var deckNode = plate.querySelector(".stoch-art-plate-deck");
          var titleText = titleNode
            ? titleNode.textContent.trim()
            : kickerNode
              ? kickerNode.textContent.trim()
              : mt("plateFallbackTitle", "Editorial Plate");
          var deckText = deckNode ? deckNode.textContent.trim() : "";
          var altText = (img.getAttribute("alt") || "").trim();
          var captionText = deckText && altText && deckText !== altText
            ? deckText + " — " + altText
            : deckText || altText;
          return { titleText: titleText, captionText: captionText };
        }

        var btn = makeEl("button", "stoch-plate-zoom-btn", {
          type: "button",
          "aria-label": mt("plateZoomAria", "Open plate in full-screen zoom modal") + ": " + resolvePlateMeta().titleText
        }, mt("plateZoomBtn", "⤢ Zoom Plate"));
        btn.addEventListener("click", function (event) {
          event.preventDefault();
          event.stopPropagation();
          var meta = resolvePlateMeta();
          openFeature("svg-zoom", "open", btn, { target: img, title: meta.titleText, caption: meta.captionText });
        });
        media.appendChild(btn);

        img.style.cursor = "zoom-in";
        img.addEventListener("click", function (event) {
          event.preventDefault();
          var meta = resolvePlateMeta();
          openFeature("svg-zoom", "open", btn, { target: img, title: meta.titleText, caption: meta.captionText });
        });
      })(plates[i]);
    }
  }

  function setupSvgZoomModals(root) {
    setupPlateZoomModals(root);

    var figures = root.querySelectorAll("figure.stoch-figure:not(.stoch-logo-figure)");
    for (var i = 0; i < figures.length; i++) {
      (function (fig) {
        if (fig.getAttribute("data-svg-zoom-ready") === "true") return;
        fig.setAttribute("data-svg-zoom-ready", "true");

        function resolveFigureTargetAndMeta() {
          var target =
            fig.querySelector("svg") ||
            fig.querySelector('img[src$=".svg"]');
          var cap = fig.querySelector("figcaption");
          var strong = cap ? cap.querySelector("strong") : null;
          var titleText = strong
            ? strong.textContent.trim()
            : fig.getAttribute("aria-label") ||
              (target && target.getAttribute("aria-label")) ||
              mt("svgFallbackTitle", "SVG Architectural Diagram");
          var captionText = cap ? cap.textContent.trim() : "";
          return { target: target, titleText: titleText, captionText: captionText };
        }

        var actionsBar = makeEl("div", "stoch-figure-actions");
        var zoomBtn = makeEl("button", "stoch-svg-zoom-trigger", {
          type: "button",
          "aria-label": mt("svgZoomAria", "Open SVG diagram in full-screen zoom modal")
        }, mt("svgZoomBtn", "⤢ Zoom SVG"));
        zoomBtn.addEventListener("click", function () {
          var info = resolveFigureTargetAndMeta();
          if (info.target) {
            openFeature("svg-zoom", "open", zoomBtn, { target: info.target, title: info.titleText, caption: info.captionText });
          }
        });
        actionsBar.appendChild(zoomBtn);
        fig.insertBefore(actionsBar, fig.firstChild);

        fig.addEventListener("click", function (ev) {
          if (ev.target.closest("button, a, input, select, textarea, figcaption")) {
            return;
          }
          if (ev.target.closest("svg") || ev.target.closest('img[src$=".svg"]')) {
            var info = resolveFigureTargetAndMeta();
            if (info.target) {
              openFeature("svg-zoom", "open", zoomBtn, { target: info.target, title: info.titleText, caption: info.captionText });
            }
          }
        });
      })(figures[i]);
    }
  }

  // A link climbing one level above the site root points at a repository file outside the book
  // (crates/, data/, AGENTS.md, README.md). Send it to GitHub; mdBook renamed ".md" to ".html".
  function rewriteRepositoryLinks(root) {
    var depth = (getPathToRoot().match(/\.\.\//g) || []).length;
    var links = root.querySelectorAll('a[href^="../"]');
    for (var i = 0; i < links.length; i++) {
      var m = links[i].getAttribute("href").match(/^((?:\.\.\/)+)([^#]*)(#.*)?$/);
      if (!m || m[1].length / 3 !== depth + 1) continue;
      var path = m[2].replace(/\.html$/, ".md");
      var kind = path === "" || path.charAt(path.length - 1) === "/" ? "tree" : "blob";
      links[i].setAttribute("href", REPO_URL + "/" + kind + "/main/" + path + (m[3] || ""));
    }
  }

  // theme/index.hbs ships Auto / Light / Dark polarity + a continuous Red-to-Ultraviolet
  // light-spectrum picker (700 nm–360 nm) inside #mdbook-theme-list. mdBook's built-in
  // book.js manages polarity persistence and class swapping, while this file drives the
  // spectral OKLCH tokens via window.__stochSpectrum, highlight.js stylesheets, native
  // popover placement, aria-checked, and meta[name="theme-color"].
  var SPECTRUM_EN = {
    toggleTitle: "Appearance & light spectrum",
    modeLabel: "Appearance",
    auto: "Auto",
    light: "Light",
    dark: "Dark",
    spectrumLabel: "Light spectrum",
    bandsAria: "Spectral bands",
    minLbl: "360 nm · UV",
    maxLbl: "700 nm · Red",
    reset: "Reset defaults",
    red: "Red",
    orange: "Orange",
    yellow: "Yellow",
    green: "Green",
    blue: "Blue",
    indigo: "Indigo",
    violet: "Violet"
  };

  function stext(key) {
    return mt("sp_" + key, SPECTRUM_EN[key] || key);
  }

  function bandKeyForNm(nm) {
    if (nm >= 645) return "red";
    if (nm >= 605) return "orange";
    if (nm >= 555) return "yellow";
    if (nm >= 490) return "green";
    if (nm >= 435) return "blue";
    if (nm >= 402) return "indigo";
    return "violet";
  }

  function siteKeyForNm(nm) {
    if (nm >= 645) return "T7";
    if (nm >= 605) return "T6";
    if (nm >= 555) return "T5";
    if (nm >= 490) return "T4";
    if (nm >= 435) return "T3";
    if (nm >= 402) return "T2";
    return "T1";
  }

  function formatSpectrumLabel(nm) {
    return nm + " nm · " + stext(bandKeyForNm(nm)) + " · " + siteKeyForNm(nm);
  }

  // Native menu plumbing. Both menus are popovers, which puts them in the top layer (the
  // stacking order costs no z-index), hands light dismissal and Escape to the browser, and
  // lets theme/book.css place each one under its own toggle with CSS anchor positioning.
  // A browser without the popover API keeps the imperative `display` toggle, and a browser
  // with popover but without anchor positioning keeps the measured offset from
  // pinMenuUnderButton, so nothing regresses where the primitives are missing.
  var MENU_HAS_POPOVER =
    typeof window.HTMLElement === "function" &&
    typeof HTMLElement.prototype.showPopover === "function" &&
    typeof HTMLElement.prototype.hidePopover === "function";
  var MENU_HAS_ANCHOR =
    typeof window.CSS === "object" &&
    typeof CSS.supports === "function" &&
    CSS.supports("anchor-name: --stoch-menu");

  var registeredMenus = [];

  function registerMenuEntry(toggle, menu, closeFn) {
    for (var i = 0; i < registeredMenus.length; i++) {
      if (registeredMenus[i].menu === menu) return;
    }
    registeredMenus.push({ toggle: toggle, menu: menu, close: closeFn });
  }

  function closeOtherMenus(exceptMenu) {
    for (var i = 0; i < registeredMenus.length; i++) {
      var entry = registeredMenus[i];
      if (!entry || !entry.menu || entry.menu === exceptMenu) continue;
      if (isMenuOpen(entry.menu)) {
        entry.close();
      }
    }
  }

  function closeAllMenus() {
    closeOtherMenus(null);
  }

  function isMenuOpen(menu) {
    if (!menu) return false;
    return MENU_HAS_POPOVER ? menu.matches(":popover-open") : menu.style.display === "block";
  }

  function showMenu(menu) {
    if (!menu) return;
    closeOtherMenus(menu);
    menu.style.display = "";
    if (!MENU_HAS_POPOVER) {
      menu.style.display = "block";
      return;
    }
    if (isMenuOpen(menu)) return;
    try {
      menu.showPopover();
    } catch (e) {
      menu.style.display = "block";
    }
  }

  function hideMenu(menu) {
    if (!menu) return;
    if (!MENU_HAS_POPOVER) {
      menu.style.display = "none";
      return;
    }
    if (!isMenuOpen(menu)) return;
    try {
      menu.hidePopover();
    } catch (e) {
      menu.style.display = "none";
    }
  }

  function getMenuAnchorButton(button) {
    if (!button) return null;
    var rect = button.getBoundingClientRect();
    if (rect.width > 0 && rect.height > 0) return button;
    var moreToggle = document.getElementById("stoch-more-toggle");
    if (moreToggle) {
      var mRect = moreToggle.getBoundingClientRect();
      if (mRect.width > 0 && mRect.height > 0) return moreToggle;
    }
    return button;
  }

  function focusVisibleToggle(toggle) {
    var target = getMenuAnchorButton(toggle);
    if (target && typeof target.focus === "function") {
      target.focus();
    }
  }

  function isMobileBar() {
    return typeof window !== "undefined" && window.innerWidth <= 640;
  }

  // Keep the measured fallback alive where anchor positioning is missing, or when
  // an overflow menu opens from another anchor.
  function positionMenu(button, menu) {
    if (!button || !menu || !isMenuOpen(menu)) return;
    var anchor = getMenuAnchorButton(button);
    if (!MENU_HAS_ANCHOR || anchor !== button || isMobileBar()) {
      pinMenuUnderButton(anchor, menu);
    } else {
      menu.style.positionArea = "";
      menu.style.justifySelf = "";
      menu.style.left = "";
      menu.style.right = "";
      menu.style.top = "";
      menu.style.maxWidth = "";
    }
  }

  var menuEscInstalled = false;
  function ensureMenuEscListener() {
    if (menuEscInstalled || typeof document === "undefined") return;
    menuEscInstalled = true;
    document.addEventListener("keydown", function (event) {
      if (event.key !== "Escape" || isAnyDialogOpen()) return;
      for (var i = 0; i < registeredMenus.length; i++) {
        var entry = registeredMenus[i];
        if (entry && entry.menu && isMenuOpen(entry.menu)) {
          event.preventDefault();
          event.stopPropagation();
          entry.close();
          if (document.documentElement.getAttribute("data-stoch-focus") !== "on") {
            focusVisibleToggle(entry.toggle);
          }
          return;
        }
      }
    }, true);
  }

  // Unified popover + imperative fallback menu plumbing.
  function wirePopoverMenu(toggle, menu, onOpen, opts) {
    if (!toggle || !menu) return null;
    opts = opts || {};
    ensureMenuEscListener();

    function closeMenu() {
      hideMenu(menu);
      toggle.setAttribute("aria-expanded", "false");
      if (document.documentElement.getAttribute("data-stoch-focus") === "on") {
        blurMenuBarFocus();
        setTimeout(blurMenuBarFocus, 0);
      }
    }

    registerMenuEntry(toggle, menu, closeMenu);

    if (MENU_HAS_POPOVER) {
      menu.setAttribute("popover", "auto");
      if (toggle.tagName === "BUTTON") {
        toggle.setAttribute("popovertarget", menu.id);
        toggle.setAttribute("popovertargetaction", "toggle");
      } else {
        var dismissedAtPointerDown = false;
        toggle.addEventListener("pointerdown", function () {
          dismissedAtPointerDown = isMenuOpen(menu);
        });
        toggle.addEventListener("click", function (event) {
          event.preventDefault();
          if (dismissedAtPointerDown) {
            dismissedAtPointerDown = false;
            return;
          }
          if (isMenuOpen(menu)) hideMenu(menu);
          else showMenu(menu);
        });
      }
      menu.addEventListener("beforetoggle", function (event) {
        if (event.newState === "open") {
          closeOtherMenus(menu);
          menu.style.display = "";
        }
      });
      menu.addEventListener("toggle", function (event) {
        var open = event.newState === "open";
        toggle.setAttribute("aria-expanded", open ? "true" : "false");
        if (!open) {
          if (document.documentElement.getAttribute("data-stoch-focus") === "on") {
            blurMenuBarFocus();
            setTimeout(blurMenuBarFocus, 0);
          }
          return;
        }
        if (onOpen) onOpen();
        positionMenu(toggle, menu);
      });
      window.addEventListener("resize", function () {
        if (isMenuOpen(menu)) positionMenu(toggle, menu);
      });
      if (opts.stopNativeToggleClick) {
        document.addEventListener("click", function (event) {
          if (event.target && event.target.closest && event.target.closest("#" + toggle.id)) event.stopPropagation();
        }, true);
      }
      var nativeApi = {
        native: true,
        open: function () { showMenu(menu); },
        close: closeMenu
      };
      menu._stochMenuApi = nativeApi;
      return nativeApi;
    }

    menu.style.display = "none";
    function openFallback() {
      closeOtherMenus(menu);
      showMenu(menu);
      pinMenuUnderButton(toggle, menu);
      toggle.setAttribute("aria-expanded", "true");
      if (onOpen) onOpen();
    }
    if (opts.skipFallbackClick) {
      toggle.addEventListener("click", function () {
        closeOtherMenus(menu);
        pinMenuUnderButton(toggle, menu);
      });
    } else {
      toggle.addEventListener("click", function (event) {
        event.preventDefault();
        if (isMenuOpen(menu)) {
          closeMenu();
          focusVisibleToggle(toggle);
        } else {
          openFallback();
        }
      });
      document.addEventListener("click", function (event) {
        if (isMenuOpen(menu) && !toggle.contains(event.target) && !menu.contains(event.target)) closeMenu();
      });
    }
    window.addEventListener("resize", function () {
      if (isMenuOpen(menu)) pinMenuUnderButton(toggle, menu);
    });
    var fbApi = { native: false, open: openFallback, close: closeMenu };
    menu._stochMenuApi = fbApi;
    return fbApi;
  }

  // mdBook persists the polarity under `mdbook-theme`; no key means Auto (`default_theme`).
  function paletteActiveSlot() {
    var saved = null;
    try {
      saved = localStorage.getItem("mdbook-theme");
    } catch (e) {
      saved = null;
    }
    if (saved === "light" || saved === "dark") return saved;
    return "default_theme";
  }

  function isDarkOS() {
    return !!(window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches);
  }

  function syncPaletteMenuState(list) {
    var active = paletteActiveSlot();
    var buttons = list.querySelectorAll("button.theme");
    for (var i = 0; i < buttons.length; i++) {
      var slot = buttons[i].id.replace(/^mdbook-theme-/, "");
      var on = slot === active;
      buttons[i].setAttribute("aria-checked", on ? "true" : "false");
      buttons[i].classList.toggle("theme-selected", on);
    }
  }

  function applyPaletteHighlight(dark) {
    var lightSheet = document.getElementById("mdbook-highlight-css");
    var darkSheet = document.getElementById("mdbook-ayu-highlight-css");
    var tomorrowSheet = document.getElementById("mdbook-tomorrow-night-css");
    if (!lightSheet || !darkSheet) return;
    lightSheet.disabled = !!dark;
    darkSheet.disabled = !dark;
    if (tomorrowSheet) tomorrowSheet.disabled = true;
  }

  function refreshThemeColorMeta() {
    var meta = document.querySelector('meta[name="theme-color"]');
    if (!meta) return;
    setTimeout(function () {
      meta.setAttribute("content", getComputedStyle(document.documentElement).backgroundColor);
    }, 1);
  }

  function syncSpectrumUI(list) {
    var dark = isDarkThemeActive();
    var spec = typeof window !== "undefined" ? window.__stochSpectrum : null;
    var pos = spec ? spec.readPos() : 306;
    var tok = spec ? spec.apply(pos, dark) : { pos: pos, nm: 360 + pos, accent: "" };
    var siteKey = siteKeyForNm(tok.nm);
    var labelText = formatSpectrumLabel(tok.nm);

    if (list) {
      syncPaletteMenuState(list);

      var slider = list.querySelector("#stoch-spectrum-slider");
      if (slider) {
        slider.value = String(tok.pos);
        slider.setAttribute("aria-valuetext", labelText);
      }
      var valEl = list.querySelector("#stoch-spectrum-value");
      if (valEl) valEl.textContent = labelText;
      var swatchEl = list.querySelector("#stoch-spectrum-swatch");
      if (swatchEl && tok.accent3) swatchEl.style.backgroundColor = tok.accent3;
      var swatchEl2 = list.querySelector("#stoch-spectrum-swatch-2");
      if (swatchEl2 && tok.accent2) swatchEl2.style.backgroundColor = tok.accent2;
      var swatchEl3 = list.querySelector("#stoch-spectrum-swatch-3");
      if (swatchEl3 && tok.accent) swatchEl3.style.backgroundColor = tok.accent;

      var stops = list.querySelectorAll(".stoch-spectrum-stop");
      for (var i = 0; i < stops.length; i++) {
        var stopSite = stops[i].getAttribute("data-site");
        var active = stopSite === siteKey;
        stops[i].setAttribute("aria-pressed", active ? "true" : "false");
      }
    }

    applyPaletteHighlight(dark);
    refreshThemeColorMeta();
  }

  function localizeSpectrumPopover(toggle, list) {
    var title = stext("toggleTitle");
    toggle.title = title;
    toggle.setAttribute("aria-label", title);
    list.setAttribute("aria-label", title);

    var modeLabel = list.querySelector("#stoch-mode-label");
    if (modeLabel) modeLabel.textContent = stext("modeLabel");
    var btnAuto = list.querySelector("#mdbook-theme-default_theme");
    if (btnAuto) btnAuto.textContent = stext("auto");
    var btnLight = list.querySelector("#mdbook-theme-light");
    if (btnLight) btnLight.textContent = stext("light");
    var btnDark = list.querySelector("#mdbook-theme-dark");
    if (btnDark) btnDark.textContent = stext("dark");

    var specLabel = list.querySelector("#stoch-spectrum-label");
    if (specLabel) specLabel.textContent = stext("spectrumLabel");
    var stopsGroup = list.querySelector(".stoch-spectrum-stops");
    if (stopsGroup) stopsGroup.setAttribute("aria-label", stext("bandsAria"));
    var minLbl = list.querySelector("#stoch-spectrum-min-lbl");
    if (minLbl) minLbl.textContent = stext("minLbl");
    var maxLbl = list.querySelector("#stoch-spectrum-max-lbl");
    if (maxLbl) maxLbl.textContent = stext("maxLbl");
    var resetBtn = list.querySelector("#stoch-spectrum-reset");
    if (resetBtn) resetBtn.textContent = stext("reset");

    var stops = list.querySelectorAll(".stoch-spectrum-stop");
    for (var i = 0; i < stops.length; i++) {
      var stopPos = Number(stops[i].getAttribute("data-pos"));
      var stopNm = 360 + stopPos;
      var stopSite = stops[i].getAttribute("data-site") || siteKeyForNm(stopNm);
      var bandKey = stops[i].getAttribute("data-band") || bandKeyForNm(stopNm);
      var tip = stopSite + " · " + stopNm + " nm · " + stext(bandKey);
      stops[i].title = tip;
      stops[i].setAttribute("aria-label", tip);
    }
  }

  function initThemeLabels() {
    var list = document.getElementById("mdbook-theme-list");
    if (!list) return;
    var toggle = document.getElementById("mdbook-theme-toggle");
    if (!toggle) return;

    localizeSpectrumPopover(toggle, list);

    wirePopoverMenu(toggle, list, function () {
      syncSpectrumUI(list);
      var selected = list.querySelector(".theme-selected");
      if (selected) selected.focus();
    }, { skipFallbackClick: true, stopNativeToggleClick: true });

    syncSpectrumUI(list);

    if (window.matchMedia) {
      var scheme = window.matchMedia("(prefers-color-scheme: dark)");
      var onSchemeChange = function () {
        setTimeout(function () {
          syncSpectrumUI(list);
        }, 0);
      };
      if (typeof scheme.addEventListener === "function") scheme.addEventListener("change", onSchemeChange);
      else if (typeof scheme.addListener === "function") scheme.addListener(onSchemeChange);
    }

    list.addEventListener("click", function (event) {
      var modeBtn = event.target.closest("button.theme");
      if (modeBtn) {
        setTimeout(function () {
          syncSpectrumUI(list);
          announceStatus(mt("announcePalette", "Appearance: {v}", modeBtn.textContent.trim()));
        }, 0);
        return;
      }

      var stopBtn = event.target.closest(".stoch-spectrum-stop");
      if (stopBtn) {
        var pos = Number(stopBtn.getAttribute("data-pos"));
        if (window.__stochSpectrum) window.__stochSpectrum.writePos(pos);
        syncSpectrumUI(list);
        var nm = 360 + pos;
        var stopSite = stopBtn.getAttribute("data-site") || siteKeyForNm(nm);
        var bandKey = stopBtn.getAttribute("data-band") || bandKeyForNm(nm);
        announceStatus(stext("spectrumLabel") + ": " + stopSite + " · " + nm + " nm · " + stext(bandKey));
        return;
      }

      var resetBtn = event.target.closest("#stoch-spectrum-reset");
      if (resetBtn) {
        if (window.__stochSpectrum) window.__stochSpectrum.clearPos();
        var defaultBtn = list.querySelector("#mdbook-theme-default_theme");
        if (defaultBtn && !defaultBtn.classList.contains("theme-selected")) {
          defaultBtn.click();
        }
        setTimeout(function () {
          syncSpectrumUI(list);
          announceStatus(mt("announceReset", "Reading settings reset to defaults"));
        }, 0);
      }
    });

    list.addEventListener("keydown", function (event) {
      if (event.key === "ArrowLeft" || event.key === "ArrowRight") {
        event.stopPropagation();
      }
    });

    var slider = list.querySelector("#stoch-spectrum-slider");
    if (slider) {
      slider.addEventListener("input", function () {
        var pos = Number(slider.value);
        if (window.__stochSpectrum) window.__stochSpectrum.writePos(pos);
        syncSpectrumUI(list);
      });
      slider.addEventListener("change", function () {
        var nm = 360 + Number(slider.value);
        announceStatus(stext("spectrumLabel") + ": " + formatSpectrumLabel(nm));
      });
      slider.addEventListener("keydown", function (event) {
        if (
          event.key === "ArrowLeft" ||
          event.key === "ArrowRight" ||
          event.key === "ArrowUp" ||
          event.key === "ArrowDown" ||
          event.key === "Home" ||
          event.key === "End"
        ) {
          event.stopPropagation();
        }
      });
    }
  }

  // Reading & Accessibility Studio: persisted reading settings on <html>.
  var SCALE_KEY = "stoch-font-scale";
  var LEADING_KEY = "stoch-leading";
  var ALIGN_KEY = "stoch-align";
  var FOCUS_KEY = "stoch-focus";
  var RULERS_KEY = "stoch-rulers";
  var FOCUS_SIDEBAR_KEY = "stoch-focus-sidebar";
  var CONTRAST_KEY = "stoch-contrast";

  var STUDIO_SCALES = ["85", "95", "100", "110", "120", "130"];
  var STUDIO_LEADINGS = ["compact", "standard", "relaxed"];
  var STUDIO_ALIGNS = ["auto", "left", "justify"];
  var STUDIO_FOCUS_STATES = ["off", "on"];
  var STUDIO_RULERS_STATES = ["off", "on"];
  var STUDIO_CONTRASTS = ["standard", "high"];
  var STUDIO_DEFAULTS = {
    scale: "100",
    leading: "standard",
    align: "auto",
    focus: "off",
    rulers: "off",
    contrast: "standard"
  };

  function readStudioOption(key, allowed, fallback) {
    try {
      var saved = localStorage.getItem(key);
      for (var i = 0; i < allowed.length; i++) {
        if (allowed[i] === saved) return saved;
      }
    } catch (e) {}
    return fallback;
  }

  function writeStudioOption(key, value) {
    try {
      localStorage.setItem(key, value);
    } catch (e) {}
  }

  function readReadingStudioState() {
    return {
      scale: readStudioOption(SCALE_KEY, STUDIO_SCALES, STUDIO_DEFAULTS.scale),
      leading: readStudioOption(LEADING_KEY, STUDIO_LEADINGS, STUDIO_DEFAULTS.leading),
      align: readStudioOption(ALIGN_KEY, STUDIO_ALIGNS, STUDIO_DEFAULTS.align),
      focus: readStudioOption(FOCUS_KEY, STUDIO_FOCUS_STATES, STUDIO_DEFAULTS.focus),
      rulers: readStudioOption(RULERS_KEY, STUDIO_RULERS_STATES, STUDIO_DEFAULTS.rulers),
      contrast: readStudioOption(CONTRAST_KEY, STUDIO_CONTRASTS, STUDIO_DEFAULTS.contrast)
    };
  }

  function applyReadingStudioState(state) {
    if (!document.documentElement || !state) return;
    var root = document.documentElement;
    root.setAttribute("data-stoch-scale", state.scale);
    root.setAttribute("data-stoch-leading", state.leading);
    root.setAttribute("data-stoch-align", state.align);
    root.setAttribute("data-stoch-focus", state.focus);
    root.setAttribute("data-stoch-rulers", state.rulers || "off");
    root.setAttribute("data-stoch-contrast", state.contrast);
    syncFocusExitButton(state.focus === "on");
  }

  function syncFocusExitButton(isOn) {
    if (typeof document === "undefined") return;
    var btn = document.getElementById("stoch-focus-exit");
    if (btn) btn.hidden = !isOn;
  }

  function blurMenuBarFocus() {
    if (typeof document === "undefined") return;
    var bar = document.getElementById("mdbook-menu-bar");
    var ae = document.activeElement;
    if (bar && ae && bar.contains(ae) && typeof ae.blur === "function") {
      ae.blur();
    }
  }

  function updateFocusExitLabel(btn) {
    if (!btn) return;
    var label = mt("exitFocusMode", "Exit focus mode");
    btn.title = isTouchUI() ? label : (label + " (F)");
    btn.setAttribute("aria-label", label);
    var span = btn.querySelector(".stoch-focus-exit-label");
    if (span) span.textContent = label;
  }

  function injectFocusExitButton() {
    if (typeof document === "undefined" || !document.body || document.getElementById("stoch-focus-exit")) return;
    var btn = makeEl("button", "stoch-focus-exit", {
      type: "button",
      id: "stoch-focus-exit",
      "aria-keyshortcuts": "f"
    });
    var icon = makeEl("span", "stoch-focus-exit-icon", { "aria-hidden": "true" });
    icon.innerHTML =
      '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" aria-hidden="true" focusable="false">' +
      '<path d="M8 3v3a2 2 0 0 1-2 2H3M21 8h-3a2 2 0 0 1-2-2V3M3 16h3a2 2 0 0 1 2 2v3M16 21v-3a2 2 0 0 1 2-2h3" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"/>' +
      "</svg>";
    btn.appendChild(icon);
    btn.appendChild(makeEl("span", "stoch-focus-exit-label"));
    updateFocusExitLabel(btn);
    btn.hidden = document.documentElement.getAttribute("data-stoch-focus") !== "on";
    btn.addEventListener("click", function (event) {
      event.preventDefault();
      setFocusModeActive(false);
      if (event && event.detail === 0) {
        var studioToggle = document.getElementById("stoch-font-toggle");
        if (studioToggle && typeof studioToggle.focus === "function") studioToggle.focus();
      }
    });
    document.body.appendChild(btn);
  }

  var syncingFocusSidebar = false;
  function readFocusCollapsedSidebar() {
    try { return localStorage.getItem(FOCUS_SIDEBAR_KEY) === "1"; } catch (e) { return false; }
  }
  function writeFocusCollapsedSidebar(collapsed) {
    try {
      if (collapsed) localStorage.setItem(FOCUS_SIDEBAR_KEY, "1");
      else localStorage.removeItem(FOCUS_SIDEBAR_KEY);
    } catch (e) {}
  }
  function clickSidebarToggle(btn) {
    syncingFocusSidebar = true;
    try { btn.click(); } finally { syncingFocusSidebar = false; }
  }
  function syncFocusSidebar(isOn) {
    var cb = document.getElementById("mdbook-sidebar-toggle-anchor");
    var btn = document.getElementById("mdbook-sidebar-toggle");
    if (!cb || !btn) return;
    var wide = window.innerWidth >= 1080;
    if (isOn) {
      if (wide && cb.checked) {
        writeFocusCollapsedSidebar(true);
        clickSidebarToggle(btn);
      }
    } else {
      var wasCollapsed = readFocusCollapsedSidebar();
      writeFocusCollapsedSidebar(false);
      if (wasCollapsed && wide && !cb.checked) {
        clickSidebarToggle(btn);
      }
    }
  }

  function pinMenuUnderButton(button, menu) {
    if (!button || !menu || !isMenuOpen(menu)) return;
    var anchor = getMenuAnchorButton(button);
    if (!anchor) return;
    var rect = anchor.getBoundingClientRect();
    var rtl =
      document.documentElement &&
      typeof getComputedStyle === "function" &&
      getComputedStyle(document.documentElement).direction === "rtl";
    menu.style.positionArea = "none";
    menu.style.justifySelf = "auto";
    menu.style.left = "0px";
    menu.style.right = "auto";
    var origin = menu.getBoundingClientRect().left;
    var vw = window.innerWidth || document.documentElement.clientWidth || 375;
    var maxW = Math.max(160, vw - 16);
    menu.style.maxWidth = maxW + "px";
    var width = Math.min(menu.offsetWidth || menu.getBoundingClientRect().width || 150, maxW);
    var rawLeft = rtl ? rect.left - origin : rect.right - origin - width;
    var minLeft = 8 - origin;
    var maxLeft = vw - origin - width - 8;
    var clampedLeft = Math.max(minLeft, Math.min(rawLeft, maxLeft));
    menu.style.left = clampedLeft + "px";
    menu.style.right = "auto";

    var bar = document.getElementById("mdbook-menu-bar");
    var isBottom = Boolean(anchor.closest && anchor.closest("#stoch-bottom-bar"));
    menu.style.top = "0px";
    var topOrigin = menu.getBoundingClientRect().top;
    if (isBottom) {
      var menuHeight = menu.offsetHeight || menu.getBoundingClientRect().height || 240;
      menu.style.top = Math.max(8, rect.top - topOrigin - menuHeight - 6) + "px";
    } else {
      var anchorBottom = rect.height > 0 ? rect.bottom : (bar ? bar.getBoundingClientRect().bottom : 52);
      menu.style.top = Math.max(4, anchorBottom - topOrigin + 4) + "px";
    }
  }

  function setFocusModeActive(nextOn) {
    var val = nextOn ? "on" : "off";
    writeStudioOption(FOCUS_KEY, val);
    document.documentElement.setAttribute("data-stoch-focus", val);
    syncFocusExitButton(nextOn);
    if (nextOn) {
      closeAllMenus();
      blurMenuBarFocus();
      setTimeout(blurMenuBarFocus, 0);
    }
    syncFocusSidebar(nextOn);
    var rs = stochFeatures["reading-studio"];
    if (rs && rs.syncUI) rs.syncUI();
    announceStatus(mt(nextOn ? "announceFocusOn" : "announceFocusOff", nextOn ? "Focus mode enabled" : "Focus mode disabled"));
  }

  function setRulersVisible(nextOn) {
    var val = nextOn ? "on" : "off";
    writeStudioOption(RULERS_KEY, val);
    document.documentElement.setAttribute("data-stoch-rulers", val);
    var rs = stochFeatures["reading-studio"];
    if (rs && rs.syncUI) rs.syncUI();
    announceStatus(mt("marginRulers", "Margin rulers") + ": " + val);
  }

  function injectCommandPaletteButton() {
    if (typeof document === "undefined" || document.getElementById("stoch-cmd-toggle")) return;
    var rightButtons = document.querySelector("#mdbook-menu-bar .right-buttons");
    if (!rightButtons) return;
    var label = isTouchUI() ? mt("cmdPalette", "Command Palette") : (mt("cmdPalette", "Command Palette") + " (Cmd/Ctrl+K)");
    var isMac = typeof navigator !== "undefined" && /Mac|iPhone|iPad|iPod/i.test(navigator.platform || navigator.userAgent || "");
    var btn = makeEl("button", "icon-button stoch-cmd-toggle", {
      type: "button",
      id: "stoch-cmd-toggle",
      title: label,
      "aria-label": label,
      "aria-keyshortcuts": "Control+k Meta+k"
    });
    btn.appendChild(makeEl("kbd", "stoch-cmd-keycap", { "aria-hidden": "true" }, isTouchUI() ? "⌘" : (isMac ? "⌘K" : "Ctrl+K")));
    btn.addEventListener("click", function (event) {
      event.preventDefault();
      openFeature("scholar-tools", "openCommandPalette", btn);
    });
    var anchor = document.getElementById("stoch-more-toggle") || null;
    rightButtons.insertBefore(btn, anchor);
  }

  function injectReadingStudio() {
    if (document.getElementById("stoch-font-toggle")) return;
    var host = document.querySelector("#mdbook-menu-bar .right-buttons");
    if (!host) return;
    var anchor =
      document.getElementById("stoch-pdf-download") ||
      host.querySelector(".stoch-repo-link, a[href*='github.com']") ||
      document.getElementById("stoch-more-toggle") ||
      host.firstChild;

    var studioLabel = mt("readingStudioTitle", "Reading & accessibility studio");
    var toggle = makeEl("button", "icon-button stoch-font-toggle", {
      type: "button",
      id: "stoch-font-toggle",
      title: studioLabel,
      "aria-label": studioLabel,
      "aria-haspopup": "true",
      "aria-expanded": "false",
      "aria-controls": "stoch-font-list"
    });
    toggle.appendChild(makeEl("span", "stoch-bar-glyph", { "aria-hidden": "true" }, "Aa"));
    host.insertBefore(toggle, anchor);

    var sidebarCb = document.getElementById("mdbook-sidebar-toggle-anchor");
    if (sidebarCb) {
      sidebarCb.addEventListener("change", function () {
        if (!syncingFocusSidebar && sidebarCb.checked) {
          writeFocusCollapsedSidebar(false);
        }
      });
    }
    if (document.documentElement.getAttribute("data-stoch-focus") === "on") {
      syncFocusSidebar(true);
    }

    function warmStudio() {
      loadModule("reading-studio")
        .then(function (mod) {
          if (mod && typeof mod.warm === "function") mod.warm(toggle);
        })
        .catch(function () {});
    }
    toggle.addEventListener("pointerenter", warmStudio, { once: true });
    toggle.addEventListener("focus", warmStudio, { once: true });
    toggle.addEventListener("click", function (event) {
      if (document.getElementById("stoch-font-list")) return;
      event.preventDefault();
      openFeature("reading-studio", "open", toggle);
    });
  }

  var outlineItems = [];

  function collectOutlineHeadings(root) {
    if (!root) return [];
    var raw = root.querySelectorAll("h2, h3");
    var items = [];
    for (var i = 0; i < raw.length; i++) {
      var h = raw[i];
      if (
        h.classList.contains("mdbook-help-title") ||
        h.classList.contains("stoch-sr-only") ||
        h.hasAttribute("hidden") ||
        h.getAttribute("aria-hidden") === "true"
      ) {
        continue;
      }
      var id = h.getAttribute("id");
      if (!id) {
        var anchor = h.querySelector('a.header[href^="#"]');
        if (anchor) {
          id = anchor.getAttribute("href").slice(1);
          if (id) h.id = id;
        }
      }
      if (!id) {
        id = "stoch-sec-" + (i + 1);
        h.id = id;
      }
      var text = normalizeMathText(extractRenderedText(h)).replace(/\s+/g, " ").trim();
      if (!text) continue;
      items.push({
        el: h,
        id: id,
        level: h.tagName === "H3" ? "3" : "2",
        text: text
      });
    }
    return items;
  }

  function ensureBottomBar() {
    if (typeof document === "undefined") return null;
    var host = document.getElementById("mdbook-body-container") || document.body;
    if (!host) return null;
    var bar = document.getElementById("stoch-bottom-bar");
    if (!bar) {
      bar = makeEl("div", "stoch-bottom-bar", {
        id: "stoch-bottom-bar",
        role: "region",
        "aria-label": mt("bottomBarAria", "Chapter tools and navigation")
      });
      host.appendChild(bar);
    }
    var left = bar.querySelector(".left-buttons") || bar.appendChild(makeEl("div", "left-buttons"));
    var right = bar.querySelector(".right-buttons") || bar.appendChild(makeEl("div", "right-buttons"));
    return { bar: bar, left: left, right: right };
  }

  function relocateBottomRepoLink() {
    if (typeof document === "undefined") return;
    var bottom = ensureBottomBar();
    if (!bottom) return;
    var repoLink = document.querySelector("#mdbook-menu-bar .right-buttons .stoch-repo-link, #mdbook-menu-bar .right-buttons a[href*='github.com']");
    if (!repoLink) return;
    repoLink.classList.remove("stoch-bar-overflow-item");
    bottom.right.appendChild(repoLink);
  }

  function injectOutlineMenu(root) {
    if (typeof document === "undefined" || document.getElementById("stoch-outline-toggle")) return;
    var bottom = ensureBottomBar();
    if (!bottom) return;
    var rightButtons = bottom.right;

    outlineItems = collectOutlineHeadings(root || document.querySelector("main"));

    var outTitle = mt("outlineTitle", "On this page");
    var outHdr = mt("outlineHeader", "On This Page");
    var toggle = makeEl("button", "icon-button stoch-outline-toggle", {
      type: "button", id: "stoch-outline-toggle", title: outTitle,
      "aria-label": outTitle, "aria-haspopup": "true", "aria-expanded": "false", "aria-controls": "stoch-outline-list"
    });
    toggle.innerHTML =
      '<span class="fa-svg">' +
      '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" aria-hidden="true" focusable="false">' +
      '<path d="M4 6h16M8 12h12M8 18h9" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round"/>' +
      '<circle cx="4.5" cy="12" r="1.25" fill="currentColor"/>' +
      '<circle cx="4.5" cy="18" r="1.25" fill="currentColor"/>' +
      "</svg>" +
      "</span>";

    var list = makeEl("div", "theme-popup stoch-outline-popup", {
      id: "stoch-outline-list", role: "menu", "aria-label": outHdr
    });

    var anchor =
      document.getElementById("stoch-bookmarks-toggle") ||
      rightButtons.querySelector(".stoch-repo-link, a[href*='github.com']") ||
      null;
    rightButtons.insertBefore(toggle, anchor);
    var bodyHost = document.getElementById("mdbook-body-container") || document.body;
    if (bodyHost) bodyHost.appendChild(list);
    else rightButtons.insertBefore(list, anchor);

    if (outlineItems.length < 2) {
      toggle.hidden = true;
      toggle.style.display = "none";
      toggle.setAttribute("aria-hidden", "true");
      return;
    }

    list.appendChild(makeEl("div", "stoch-outline-header", null, outHdr));

    var ul = makeEl("ul", "stoch-outline-items", { role: "none" });
    for (var i = 0; i < outlineItems.length; i++) {
      var item = outlineItems[i];
      var li = makeEl("li", null, { role: "none" });
      li.appendChild(makeEl("a", "theme stoch-outline-link", {
        role: "menuitem", "data-level": item.level, "data-target-id": item.id, href: "#" + item.id
      }, item.text));
      ul.appendChild(li);
    }
    list.appendChild(ul);

    function syncOutlineActive() {
      if (!outlineItems.length) return;
      var activeId = outlineItems[0].id;
      for (var k = 0; k < outlineItems.length; k++) {
        var rect = outlineItems[k].el.getBoundingClientRect();
        if (rect.top <= 120) {
          activeId = outlineItems[k].id;
        } else {
          break;
        }
      }
      var links = list.querySelectorAll(".stoch-outline-link");
      for (var m = 0; m < links.length; m++) {
        var on = links[m].getAttribute("data-target-id") === activeId;
        links[m].classList.toggle("is-active", on);
        if (on) links[m].setAttribute("aria-current", "location");
        else links[m].removeAttribute("aria-current");
      }
    }

    if (typeof window.IntersectionObserver === "function") {
      var obs = new window.IntersectionObserver(
        function () {
          syncOutlineActive();
        },
        { rootMargin: "-64px 0px -65% 0px", threshold: 0 }
      );
      for (var o = 0; o < outlineItems.length; o++) {
        obs.observe(outlineItems[o].el);
      }
    }

    wireActionMenu(
      toggle,
      list,
      ".stoch-outline-link",
      syncOutlineActive,
      function (options) {
        for (var idx = 0; idx < options.length; idx++) {
          if (options[idx].classList.contains("is-active")) return idx;
        }
        return 0;
      },
      {
        onOptionClick: function (option, event) {
          var targetId = option.getAttribute("data-target-id");
          var targetEl = targetId ? document.getElementById(targetId) : null;
          if (!targetEl) return false;
          event.preventDefault();
          hideMenu(list);
          toggle.setAttribute("aria-expanded", "false");
          var reduced =
            window.matchMedia &&
            window.matchMedia("(prefers-reduced-motion: reduce)").matches;
          targetEl.scrollIntoView({
            behavior: reduced ? "auto" : "smooth",
            block: "start"
          });
          if (window.history && typeof window.history.replaceState === "function") {
            try {
              window.history.replaceState(null, "", "#" + targetId);
            } catch (e) {}
          }
          syncOutlineActive();
          return true;
        }
      }
    );
  }

  var globalShortcutsInstalled = false;
  function installGlobalShortcuts() {
    if (globalShortcutsInstalled || typeof document === "undefined") return;
    globalShortcutsInstalled = true;
    document.addEventListener(
      "keydown",
      function (event) {
        if ((event.ctrlKey || event.metaKey) && !event.altKey && (event.key === "k" || event.key === "K")) {
          var cmdDlg = document.getElementById("stoch-cmd-dialog");
          var cmdOpen = !!(cmdDlg && (cmdDlg.open || cmdDlg.hasAttribute("open")));
          if (cmdOpen && cmdDlg._stochModal) {
            event.preventDefault();
            cmdDlg._stochModal.close();
            return;
          }
          if (isAnyDialogOpen()) return;
          event.preventDefault();
          openFeature("scholar-tools", "openCommandPalette", document.activeElement);
          return;
        }
        if (event.ctrlKey || event.metaKey || event.altKey) return;
        if (isEditableTarget(event.target)) return;
        if (event.key === "?") {
          event.preventDefault();
          event.stopImmediatePropagation();
          openFeature("help-dialog", "toggle", document.activeElement);
          return;
        }
        if (!event.shiftKey && (event.key === "f" || event.key === "F") && !isAnyDialogOpen()) {
          event.preventDefault();
          var isOn = document.documentElement.getAttribute("data-stoch-focus") === "on";
          setFocusModeActive(!isOn);
          return;
        }
        if (!event.shiftKey && (event.key === "b" || event.key === "B")) {
          var bmDlg = document.getElementById("stoch-bookmarks-dialog");
          var bmOpen = !!(bmDlg && (bmDlg.open || bmDlg.hasAttribute("open")));
          if (!isAnyDialogOpen() || bmOpen) {
            event.preventDefault();
            openFeature("quote-bookmarks", "toggleBookmarks", document.activeElement);
          }
          return;
        }
        if (!event.shiftKey && (event.key === "g" || event.key === "G") && !isAnyDialogOpen()) {
          event.preventDefault();
          openFeature("atlas", "openAtlas", document.activeElement);
        }
      },
      true
    );
  }

  function classifyTouchGesture(session) {
    if (!session || session.dt > 650 || !session.points || !session.points.length) return null;
    var pts = session.points;
    if (session.maxTouches === 3) {
      if (pts.length < 3 || session.dt > 350) return null;
      for (var i = 0; i < 3; i++) {
        if (Math.hypot(pts[i].ex - pts[i].sx, pts[i].ey - pts[i].sy) >= 24) return null;
      }
      return "help";
    }
    if (session.maxTouches === 2) {
      if (pts.length < 2) return null;
      var p0 = pts[0], p1 = pts[1];
      var dx0 = p0.ex - p0.sx, dy0 = p0.ey - p0.sy, dx1 = p1.ex - p1.sx, dy1 = p1.ey - p1.sy;
      if (session.dt <= 300 && Math.hypot(dx0, dy0) < 18 && Math.hypot(dx1, dy1) < 18) return "focus";
      var startDist = Math.hypot(p1.sx - p0.sx, p1.sy - p0.sy), endDist = Math.hypot(p1.ex - p0.ex, p1.ey - p0.ey);
      if (Math.abs(endDist - startDist) >= 48) return null;
      var avgDx = (dx0 + dx1) / 2, avgDy = (dy0 + dy1) / 2;
      if (Math.abs(avgDy) >= 64 && Math.abs(avgDy) > Math.abs(avgDx) * 1.4 && dy0 * dy1 > 0) return avgDy > 0 ? "command-palette" : "bookmarks";
      if (Math.abs(avgDx) >= 64 && Math.abs(avgDx) > Math.abs(avgDy) * 1.4 && dx0 * dx1 > 0) return (session.isRtl ? avgDx > 0 : avgDx < 0) ? "atlas" : "search";
      return null;
    }
    if (session.maxTouches === 1) {
      if (session.allowSingleSwipe !== true || session.dt > 600) return null;
      var q = pts[0], vw = session.vw || 375;
      if (q.sx <= 24 || q.sx >= vw - 24) return null;
      var dx = q.ex - q.sx, dy = q.ey - q.sy;
      if (Math.abs(dx) >= 72 && Math.abs(dx) > Math.abs(dy) * 1.6) return (session.isRtl ? dx > 0 : dx < 0) ? "next-chapter" : "prev-chapter";
    }
    return null;
  }

  var gestureHudTimer = null;
  function showGestureFeedback(label) {
    if (!label || typeof document === "undefined" || !document.body) return;
    var hud = document.getElementById("stoch-gesture-hud");
    if (!hud) {
      hud = makeEl("div", "stoch-gesture-hud", { id: "stoch-gesture-hud", "aria-hidden": "true" });
      document.body.appendChild(hud);
    }
    hud.textContent = label;
    hud.classList.add("is-visible");
    if (gestureHudTimer) clearTimeout(gestureHudTimer);
    gestureHudTimer = setTimeout(function () { hud.classList.remove("is-visible"); }, 950);
    announceStatus(label);
  }

  var touchGesturesInstalled = false;
  function installTouchGestures() {
    if (touchGesturesInstalled || typeof document === "undefined") return;
    touchGesturesInstalled = true;
    function isAnyOverlayOpen() {
      if (isAnyDialogOpen()) return true;
      for (var i = 0; i < registeredMenus.length; i++) {
        if (registeredMenus[i] && registeredMenus[i].menu && isMenuOpen(registeredMenus[i].menu)) return true;
      }
      var sw = document.getElementById("mdbook-search-wrapper");
      return Boolean(sw && !sw.classList.contains("hidden"));
    }
    function hasTextSelection() {
      if (typeof window === "undefined" || typeof window.getSelection !== "function") return false;
      var sel = window.getSelection();
      return Boolean(sel && String(sel).trim().length > 0);
    }
    function isMobileSidebarOpen() {
      var cb = document.getElementById("mdbook-sidebar-toggle-anchor");
      return Boolean(cb && cb.checked && (window.innerWidth || 1024) <= 1080);
    }
    function isGestureBlockedTarget(el, checkHorizontalScroll) {
      if (!el || isEditableTarget(el)) return true;
      if (el.closest && el.closest("a, button, input, textarea, select, label, summary, [role='slider'], .stoch-epigraph-track, .stoch-table-wrap, pre, table, mjx-container[display='true'], .stoch-figure, svg, #mdbook-sidebar, #mdbook-menu-bar, #stoch-bottom-bar")) return true;
      if (!checkHorizontalScroll || typeof getComputedStyle !== "function") return false;
      for (var cur = el; cur && cur !== document.body && cur !== document.documentElement; cur = cur.parentElement) {
        if ((cur.scrollWidth || 0) > (cur.clientWidth || 0) + 4) {
          var ox = getComputedStyle(cur).overflowX;
          if (ox === "auto" || ox === "scroll") return true;
        }
      }
      return false;
    }

    var session = null;
    function resetSession() { session = null; }
    function recordTouches(touchList, isStart) {
      if (!session || !touchList) return;
      for (var i = 0; i < touchList.length; i++) {
        var t = touchList[i], existing = session.pointsById[t.identifier];
        if (isStart && !existing) {
          session.pointsById[t.identifier] = { sx: t.clientX, sy: t.clientY, ex: t.clientX, ey: t.clientY };
          session.order.push(t.identifier);
        } else if (existing) { existing.ex = t.clientX; existing.ey = t.clientY; }
      }
    }

    document.addEventListener("touchstart", function (event) {
      if (!event.touches || !event.touches.length) return;
      if (!session) session = { startTime: Date.now(), maxTouches: event.touches.length, pointsById: {}, order: [], startTarget: event.target, canceled: false };
      else session.maxTouches = Math.max(session.maxTouches, event.touches.length);
      if (session.maxTouches > 3) { session.canceled = true; return; }
      recordTouches(event.touches, true);
    }, { passive: true });
    document.addEventListener("touchmove", function (event) {
      if (session && !session.canceled) recordTouches(event.touches, false);
    }, { passive: true });
    document.addEventListener("touchcancel", resetSession, { passive: true });
    document.addEventListener("touchend", function (event) {
      if (!session) return;
      recordTouches(event.changedTouches, false);
      if (event.touches && event.touches.length > 0) return;
      var cur = session;
      resetSession();
      if (cur.canceled || isEditableTarget(cur.startTarget)) return;
      var pts = [];
      for (var i = 0; i < cur.order.length; i++) {
        var pt = cur.pointsById[cur.order[i]];
        if (pt) pts.push(pt);
      }
      var vw = (typeof window !== "undefined" && (window.innerWidth || document.documentElement.clientWidth)) || 375;
      var isRtl = Boolean(document.documentElement && ((typeof getComputedStyle === "function" && getComputedStyle(document.documentElement).direction === "rtl") || document.documentElement.dir === "rtl"));
      var allowSingleSwipe = !isAnyOverlayOpen() && !hasTextSelection() && !isMobileSidebarOpen() && !isGestureBlockedTarget(cur.startTarget, true);
      var cmd = classifyTouchGesture({ maxTouches: cur.maxTouches, dt: Date.now() - cur.startTime, points: pts, vw: vw, isRtl: isRtl, allowSingleSwipe: allowSingleSwipe });
      if (!cmd) return;
      if (cmd === "help") {
        var openDlgs = document.querySelectorAll("dialog[open]");
        for (var d = 0; d < openDlgs.length; d++) { if (openDlgs[d].id !== "stoch-help-dialog") return; }
        openFeature("help-dialog", "toggle");
        showGestureFeedback(mt("helpTabGestures", "Gestures"));
        return;
      }
      if (cmd === "bookmarks") {
        var bmOpen = document.getElementById("stoch-bookmarks-dialog");
        var onlyBm = bmOpen && (bmOpen.open || bmOpen.hasAttribute("open"));
        if (isAnyOverlayOpen() && !onlyBm) return;
        openFeature("quote-bookmarks", "toggleBookmarks");
        showGestureFeedback(mt("bookmarks", "Bookmarks"));
        return;
      }
      if (isAnyOverlayOpen()) return;
      if (cmd === "focus") {
        var isOn = document.documentElement.getAttribute("data-stoch-focus") === "on";
        setFocusModeActive(!isOn);
        showGestureFeedback(mt(!isOn ? "announceFocusOn" : "announceFocusOff", !isOn ? "Focus mode enabled" : "Focus mode disabled"));
      } else if (cmd === "command-palette") {
        openFeature("scholar-tools", "openCommandPalette");
        showGestureFeedback(mt("cmdPalette", "Command Palette"));
      } else if (cmd === "atlas") {
        openFeature("atlas", "openAtlas");
        showGestureFeedback(mt("atlasTitle", "35-Quotient Dual Atlas"));
      } else if (cmd === "search") {
        var stBtn = document.getElementById("mdbook-search-toggle");
        if (stBtn) { stBtn.click(); showGestureFeedback(stBtn.getAttribute("aria-label") || "Search"); }
      } else if (cmd === "next-chapter" || cmd === "prev-chapter") {
        var sel = cmd === "next-chapter" ? ".nav-chapters.next, .mobile-nav-chapters.next" : ".nav-chapters.previous, .mobile-nav-chapters.previous";
        var link = document.querySelector(sel);
        if (link && link.getAttribute("href")) {
          showGestureFeedback(link.getAttribute("aria-label") || link.getAttribute("title") || cmd);
          link.click();
        }
      }
    }, { passive: true });
  }

  function injectHelpButton() {
    if (typeof document === "undefined") return;
    installGlobalShortcuts();
    installTouchGestures();
    if (document.getElementById("stoch-help-toggle")) return;
    var bottom = ensureBottomBar();
    if (!bottom) return;
    var leftButtons = bottom.left;

    var helpLbl = isTouchUI() ? mt("helpTitleTouch", "Guide, controls & gestures") : mt("helpTitle", "Guide, controls & shortcuts (?)");
    var toggle = makeEl("button", "icon-button stoch-help-toggle", {
      type: "button", id: "stoch-help-toggle", title: helpLbl,
      "aria-label": helpLbl, "aria-haspopup": "dialog", "aria-controls": "stoch-help-dialog"
    });
    toggle.innerHTML =
      '<span class="fa-svg">' +
      '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" aria-hidden="true" focusable="false">' +
      '<circle cx="12" cy="12" r="9.25" fill="none" stroke="currentColor" stroke-width="1.8"/>' +
      '<path d="M9.6 9.4a2.6 2.6 0 0 1 4.9 1.1c0 1.6-2.5 2.1-2.5 3.6" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/>' +
      '<circle cx="12" cy="17.2" r="1.1" fill="currentColor"/>' +
      "</svg>" +
      "</span>";

    toggle.addEventListener("click", function (event) {
      event.preventDefault();
      openFeature("help-dialog", "toggle", toggle);
    });

    leftButtons.appendChild(toggle);
  }

  function injectMoreMenu() {
    if (typeof document === "undefined" || document.getElementById("stoch-more-toggle")) return;
    var rightButtons = document.querySelector("#mdbook-menu-bar .right-buttons");
    if (!rightButtons) return;

    var moreLbl = mt("moreTitle", "More tools");
    var toggle = makeEl("button", "icon-button stoch-more-toggle", {
      type: "button", id: "stoch-more-toggle", title: moreLbl,
      "aria-label": moreLbl, "aria-haspopup": "true", "aria-expanded": "false", "aria-controls": "stoch-more-list"
    });
    toggle.innerHTML =
      '<span class="fa-svg">' +
      '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" aria-hidden="true" focusable="false">' +
      '<circle cx="5.5" cy="12" r="1.75" fill="currentColor"/>' +
      '<circle cx="12" cy="12" r="1.75" fill="currentColor"/>' +
      '<circle cx="18.5" cy="12" r="1.75" fill="currentColor"/>' +
      "</svg>" +
      "</span>";

    var list = makeEl("ul", "theme-popup stoch-more-popup", {
      id: "stoch-more-list", role: "menu", "aria-label": moreLbl
    });

    rightButtons.appendChild(toggle);
    rightButtons.appendChild(list);

    function createMoreItem(tag, iconText, labelText, badgeText) {
      var li = makeEl("li", null, { role: "none" });
      var el = makeEl(tag, "theme stoch-more-item", { role: "menuitem", type: tag === "button" ? "button" : null });
      el.appendChild(makeEl("span", "stoch-more-icon", { "aria-hidden": "true" }, iconText));
      el.appendChild(makeEl("span", "stoch-more-label", null, labelText));
      if (badgeText) el.appendChild(makeEl("span", "stoch-more-badge", null, badgeText));
      li.appendChild(el);
      list.appendChild(li);
      return el;
    }

    function populateMoreMenu() {
      list.innerHTML = "";
      createMoreItem("button", "⌘", mt("toolsTitle", "Instruments & Studio"), null).setAttribute("data-more-action", "tools");
      createMoreItem("button", "⊕", mt("moreLanguage", "Language"), getCurrentLang()).setAttribute("data-more-action", "lang");
      createMoreItem("button", "↓", mt("morePdf", "PDF Editions"), null).setAttribute("data-more-action", "pdf");

      if (pwaState.deferredInstall) {
        createMoreItem("button", "⬇", mt("pwaInstallApp", "Install app"), null).setAttribute("data-more-action", "install");
      }
    }

    populateMoreMenu();

    wireActionMenu(toggle, list, ".stoch-more-item", populateMoreMenu, null, {
      onOptionClick: function (option, event) {
        var action = option.getAttribute("data-more-action");
        if (!action) return false;
        event.preventDefault();
        event.stopPropagation();
        hideMenu(list);
        toggle.setAttribute("aria-expanded", "false");
        if (action === "install") {
          openFeature("pwa-studio", "triggerInstall");
          return true;
        }
        if (action === "tools") {
          var toolsBtn = document.getElementById("stoch-tools-toggle");
          var toolsList = document.getElementById("stoch-tools-list");
          if (toolsBtn && toolsList && toolsList._stochMenuApi) {
            toolsList._stochMenuApi.open();
          } else {
            openFeature("scholar-tools", "openCommandPalette", toggle);
          }
          return true;
        }

        var map = {
          lang: ["stoch-lang-toggle", "stoch-lang-list"],
          pdf: ["stoch-pdf-download", "stoch-pdf-list"]
        };
        var pair = map[action];
        if (!pair) return true;
        var targetToggle = document.getElementById(pair[0]);
        var targetList = document.getElementById(pair[1]);
        if (!targetToggle || !targetList) return true;
        if (targetList._stochMenuApi) {
          targetList._stochMenuApi.open();
        } else {
          showMenu(targetList);
          targetToggle.setAttribute("aria-expanded", "true");
          positionMenu(targetToggle, targetList);
        }
        return true;
      }
    });
  }

  function refreshBarTitleText() {
    var btn = document.getElementById("stoch-bar-title");
    var h1 = document.querySelector("main h1");
    if (!btn || !h1) return;
    var cleanTitle = normalizeMathText(extractRenderedText(h1)).replace(/\s+/g, " ").trim();
    btn.textContent = cleanTitle;
    btn.title = cleanTitle;
  }

  function setupBarTitle() {
    var btn = document.getElementById("stoch-bar-title");
    var h1 = document.querySelector("main h1");
    if (!btn || !h1) return;
    var heroTarget = document.querySelector("main > .stoch-logo-figure") || h1;

    btn.setAttribute("aria-label", mt("scrollToTop", "Scroll to top"));
    refreshBarTitleText();

    function updateVisibility(barBottomOverride) {
      var barBottom = typeof barBottomOverride === "number"
        ? barBottomOverride
        : (function () {
            var b = document.getElementById("mdbook-menu-bar");
            return b ? b.getBoundingClientRect().bottom : 52;
          })();
      var rect = heroTarget.getBoundingClientRect();
      btn.classList.toggle("is-visible", rect.bottom <= barBottom + 2);
    }

    var bar = document.getElementById("mdbook-menu-bar");
    var barRect = bar ? bar.getBoundingClientRect() : null;
    updateVisibility(barRect ? barRect.bottom : 52);

    if (typeof window.IntersectionObserver === "function") {
      var barHeight = barRect ? Math.round(barRect.height || 52) : 52;
      var obs = new window.IntersectionObserver(
        function () {
          updateVisibility();
        },
        { rootMargin: "-" + barHeight + "px 0px 0px 0px", threshold: [0, 1] }
      );
      obs.observe(heroTarget);
    } else {
      window.addEventListener("scroll", function () { updateVisibility(); }, { passive: true });
    }

    if (btn.getAttribute("data-bar-title-wired") !== "true") {
      btn.setAttribute("data-bar-title-wired", "true");
      btn.addEventListener("click", function () {
        var reduced =
          window.matchMedia &&
          window.matchMedia("(prefers-reduced-motion: reduce)").matches;
        window.scrollTo({
          top: 0,
          behavior: reduced ? "auto" : "smooth"
        });
      });
    }
  }

  function setupBookRuler() {
    if (typeof document === "undefined") return;
    var ruler = document.getElementById("stoch-book-ruler");
    if (!ruler) return;

    var links = document.querySelectorAll("#mdbook-sidebar li.chapter-item > .chapter-link-wrapper > a[href]");
    var bookPages = [];
    var seen = Object.create(null);

    for (var i = 0; i < links.length; i++) {
      var href = links[i].getAttribute("href");
      if (!href || href.charAt(0) === "#" || /^([a-z][a-z0-9+.-]*:|\/\/)/i.test(href)) continue;
      var clean = href.split("#")[0].split("?")[0];
      if (!clean) continue;
      var seg = clean.slice(clean.lastIndexOf("/") + 1);
      if (!seg || seg === "index.html" || seg === "print.html" || seg.indexOf("appendix-") === 0) continue;
      if (seen[seg]) continue;
      seen[seg] = true;
      bookPages.push(seg);
    }

    var currentFile = getCurrentPageFile();
    var idx = bookPages.indexOf(currentFile);
    if (idx < 0 || bookPages.length === 0) {
      ruler.hidden = true;
      while (ruler.firstChild) ruler.removeChild(ruler.firstChild);
      return;
    }

    var N = bookPages.length;
    var frag = document.createDocumentFragment();
    for (var step = 0; step <= 10; step++) {
      var p = step / 10;
      var val = (idx + p) / N;
      var span = document.createElement("span");
      span.className = "stoch-ruler-mark" + (step === 0 || step === 5 || step === 10 ? " is-anchor" : "");
      span.style.setProperty("--p", String(p));
      if (idx === 0 && step === 0) {
        span.textContent = "0";
      } else if (idx === N - 1 && step === 10) {
        span.textContent = "1";
      } else {
        span.textContent = val.toFixed(4);
      }
      frag.appendChild(span);
    }

    while (ruler.firstChild) ruler.removeChild(ruler.firstChild);
    ruler.appendChild(frag);
    ruler.hidden = false;
  }

  var scrollBarsWired = false;

  function setupScrollBars() {
    if (typeof window === "undefined" || typeof document === "undefined") return;
    var root = document.documentElement;
    function getScrollY() {
      var se = document.scrollingElement;
      return Math.max(0, window.scrollY || window.pageYOffset || (se ? se.scrollTop : 0) || 0);
    }
    var lastY = getScrollY();

    function sync(isScrollEvent) {
      var se = document.scrollingElement || root;
      var maxScroll = Math.max(0, (se.scrollHeight || 0) - (window.innerHeight || root.clientHeight || 0));
      var y = getScrollY();
      if (maxScroll <= 24 || y >= maxScroll - 24) {
        root.setAttribute("data-stoch-scroll", "both");
        lastY = y;
        return;
      }
      if (y <= 24) {
        root.setAttribute("data-stoch-scroll", "top");
        lastY = y;
        return;
      }
      if (!isScrollEvent) {
        if (!root.getAttribute("data-stoch-scroll")) {
          root.setAttribute("data-stoch-scroll", "both");
        }
        lastY = y;
        return;
      }
      var delta = y - lastY;
      if (delta > 6) {
        root.setAttribute("data-stoch-scroll", "down");
        lastY = y;
      } else if (delta < -6) {
        root.setAttribute("data-stoch-scroll", "up");
        lastY = y;
      }
    }

    sync(false);
    if (scrollBarsWired) return;
    scrollBarsWired = true;
    window.addEventListener("scroll", function () { sync(true); }, { passive: true });
    window.addEventListener("resize", function () { sync(false); }, { passive: true });
  }

  var domPrepared = false;
  var resolveDomPrepared = null;
  var domPreparedPromise = new Promise(function (resolve) {
    resolveDomPrepared = resolve;
  });

  function findHtmlTagEnd(html, start) {
    var quote = "";
    for (var i = start + 1; i < html.length; i++) {
      var ch = html.charAt(i);
      if (quote) {
        if (ch === quote) quote = "";
      } else if (ch === '"' || ch === "'") {
        quote = ch;
      } else if (ch === ">") {
        return i;
      }
    }
    return -1;
  }

  function parseHtmlTagHead(html, lt) {
    var n = html.length;
    var p = lt + 1;
    var isClose = false;
    if (p < n && html.charAt(p) === "/") {
      isClose = true;
      p += 1;
    }
    if (p >= n) return null;
    var c0 = html.charCodeAt(p);
    if (!((c0 >= 65 && c0 <= 90) || (c0 >= 97 && c0 <= 122))) return null;
    var nameStart = p;
    p += 1;
    while (p < n) {
      var ch = html.charCodeAt(p);
      if (
        (ch >= 65 && ch <= 90) ||
        (ch >= 97 && ch <= 122) ||
        (ch >= 48 && ch <= 57) ||
        ch === 45 ||
        ch === 95 ||
        ch === 58
      ) {
        p += 1;
      } else {
        break;
      }
    }
    if (p >= n) return null;
    var next = html.charAt(p);
    if (next !== " " && next !== "\t" && next !== "\n" && next !== "\r" && next !== "\f" && next !== "/" && next !== ">") {
      return null;
    }
    return {
      isClose: isClose,
      tagName: html.slice(nameStart, p).toLowerCase(),
      afterName: p
    };
  }

  function isSelfClosingHtmlTag(html, lt, tagEnd) {
    var j = tagEnd - 1;
    while (j > lt) {
      var ch = html.charAt(j);
      if (ch === " " || ch === "\t" || ch === "\n" || ch === "\r" || ch === "\f") {
        j -= 1;
      } else {
        return ch === "/";
      }
    }
    return false;
  }

  function maskProtectedSubtrees(html, codeSlots) {
    var out = [];
    var cursor = 0;
    var i = 0;
    var n = html.length;
    var lastGt = html.lastIndexOf(">");
    var activeTag = "";
    var depth = 0;
    var blockStart = 0;
    var missCount = 0;

    while (i < n) {
      var lt = html.indexOf("<", i);
      if (lt === -1 || lt > lastGt) break;

      if (html.slice(lt, lt + 4) === "<!--") {
        var commentEnd = html.indexOf("-->", lt + 4);
        if (commentEnd === -1) break;
        i = commentEnd + 3;
        continue;
      }

      var head = parseHtmlTagHead(html, lt);
      if (!head) {
        i = lt + 1;
        continue;
      }

      var tagEnd = findHtmlTagEnd(html, lt);
      if (tagEnd === -1) {
        missCount += 1;
        if (missCount > 16) break;
        i = lt + 1;
        continue;
      }

      var isSelfClosing = !head.isClose && isSelfClosingHtmlTag(html, lt, tagEnd);

      if (depth === 0) {
        if (!head.isClose && (head.tagName === "code" || head.tagName === "pre" || head.tagName === "svg")) {
          if (lt > cursor) out.push(html.slice(cursor, lt));
          if (isSelfClosing) {
            codeSlots.push(html.slice(lt, tagEnd + 1));
            out.push("\x00CODE_SLOT_" + (codeSlots.length - 1) + "\x00");
            cursor = tagEnd + 1;
          } else {
            activeTag = head.tagName;
            depth = 1;
            blockStart = lt;
          }
        }
      } else if (head.tagName === activeTag) {
        if (head.isClose) {
          depth -= 1;
          if (depth === 0) {
            codeSlots.push(html.slice(blockStart, tagEnd + 1));
            out.push("\x00CODE_SLOT_" + (codeSlots.length - 1) + "\x00");
            cursor = tagEnd + 1;
            activeTag = "";
          }
        } else if (!isSelfClosing) {
          depth += 1;
        }
      }

      i = tagEnd + 1;
    }

    if (depth > 0) {
      out.push(html.slice(blockStart));
    } else if (cursor < n) {
      out.push(html.slice(cursor));
    }
    return out.join("");
  }

  function maskNonEmTagsAndComments(html, codeSlots) {
    var out = [];
    var cursor = 0;
    var i = 0;
    var n = html.length;
    var lastGt = html.lastIndexOf(">");
    var missCount = 0;

    while (i < n) {
      var lt = html.indexOf("<", i);
      if (lt === -1 || lt > lastGt) break;

      if (html.slice(lt, lt + 4) === "<!--") {
        var commentEnd = html.indexOf("-->", lt + 4);
        if (commentEnd === -1) break;
        if (lt > cursor) out.push(html.slice(cursor, lt));
        codeSlots.push(html.slice(lt, commentEnd + 3));
        out.push("\x00CODE_SLOT_" + (codeSlots.length - 1) + "\x00");
        cursor = commentEnd + 3;
        i = commentEnd + 3;
        continue;
      }

      var head = parseHtmlTagHead(html, lt);
      if (!head) {
        i = lt + 1;
        continue;
      }

      var tagEnd = findHtmlTagEnd(html, lt);
      if (tagEnd === -1) {
        missCount += 1;
        if (missCount > 16) break;
        i = lt + 1;
        continue;
      }

      var keepUnmasked =
        (head.tagName === "em" &&
          html.slice(head.afterName, tagEnd).trim() === "") ||
        (head.tagName === "mark" &&
          html.slice(lt, tagEnd + 1).indexOf("$") === -1);

      if (!keepUnmasked) {
        if (lt > cursor) out.push(html.slice(cursor, lt));
        codeSlots.push(html.slice(lt, tagEnd + 1));
        out.push("\x00CODE_SLOT_" + (codeSlots.length - 1) + "\x00");
        cursor = tagEnd + 1;
      }

      i = tagEnd + 1;
    }

    if (cursor < n) {
      out.push(html.slice(cursor));
    }
    return out.join("");
  }

  function restoreEmphasisInMath(container, selector) {
    if (!container) return;
    var mathContainers = container.querySelectorAll(selector);
    for (var mc = 0; mc < mathContainers.length; mc++) {
      var el = mathContainers[mc];
      var html = el.innerHTML;
      if (html.indexOf("$") === -1) continue;
      var lowerHtml = html.toLowerCase();
      if (lowerHtml.indexOf("<em>") === -1 && lowerHtml.indexOf("<mark") === -1) continue;
      var codeSlots = [];
      var maskedHtml = maskProtectedSubtrees(html, codeSlots);
      maskedHtml = maskNonEmTagsAndComments(maskedHtml, codeSlots);
      var fixedHtml = maskedHtml.replace(MATH_SEGMENT_RE, function (m, seg) {
        if (!seg) return m;
        return seg
          .replace(/<\/?em>/gi, "_")
          .replace(/<\/?mark(?:\s+(?:"[^"]*"|'[^']*'|[^>"'])*)?\s*>/gi, "");
      });
      if (fixedHtml !== maskedHtml) {
        fixedHtml = fixedHtml.replace(/\x00CODE_SLOT_(\d+)\x00/g, function (slotMatch, idx) {
          var slotIndex = parseInt(idx, 10);
          return slotIndex >= 0 && slotIndex < codeSlots.length ? codeSlots[slotIndex] : slotMatch;
        });
        el.innerHTML = fixedHtml;
      }
    }
  }

  function normalizeMathTextNodes(container) {
    if (!container) return;
    var walker = document.createTreeWalker(container, NodeFilter.SHOW_TEXT, {
      acceptNode: function (node) {
        var parent = node.parentElement;
        if (!parent) return NodeFilter.FILTER_REJECT;
        if (parent.closest && parent.closest("code, pre, script, style, svg, mjx-container")) {
          return NodeFilter.FILTER_REJECT;
        }
        return node.nodeValue && node.nodeValue.indexOf("$") !== -1
          ? NodeFilter.FILTER_ACCEPT
          : NodeFilter.FILTER_SKIP;
      }
    });

    var nodes = [];
    while (walker.nextNode()) {
      nodes.push(walker.currentNode);
    }
    for (var i = 0; i < nodes.length; i++) {
      nodes[i].nodeValue = normalizeMathText(nodes[i].nodeValue);
    }
  }

  function prepareDocumentForMathAndTables() {
    if (domPrepared) return;
    domPrepared = true;
    try {
      injectSkipLink();
      ensureA11yAnnouncer();
      injectPdfDownloadButton();
      initThemeLabels();
      injectReadingStudio();
      injectFocusExitButton();
      injectLanguageSwitcher();

      var root = document.querySelector("main") || document.body;
      if (!root) {
        injectHelpButton();
        injectMoreMenu();
        return;
      }

      rewriteRepositoryLinks(root);

      restoreEmphasisInMath(root, "p, li, td, th, h1, h2, h3, h4, h5, h6, figcaption");
      normalizeMathTextNodes(root);

      injectOutlineMenu(document.querySelector("main") || root);
      injectToolsMenu();
      injectBookmarksButton();
      relocateBottomRepoLink();
      injectHelpButton();
      injectMoreMenu();
      injectCommandPaletteButton();
      setupBookRuler();
      initPwaController();

      var sidebar = document.getElementById("mdbook-sidebar");
      if (sidebar && sidebar !== root && !root.contains(sidebar)) {
        restoreEmphasisInMath(
          sidebar,
          "li.part-title, a.header-in-summary, li.chapter-item > .chapter-link-wrapper > a"
        );
        normalizeMathTextNodes(sidebar);
      }

      enhanceResponsiveTables(root);
      enhanceScrollablePreBlocks(root);
      injectCircuitMinimap(root);
      enhancePedagogicalCallouts(root);
      enhanceHomeSemanticColors(root);

      var svgImgs = root.querySelectorAll('p > img[src*="figures/"][src$=".svg"]');
      for (var k = 0; k < svgImgs.length; k++) {
        (function (img) {
          var parentP = img.parentElement;
          if (!parentP || parentP.children.length !== 1) return;
          var altText = (img.getAttribute("alt") || "").trim();
          var srcAttr = img.getAttribute("src") || "";
          var fig = document.createElement("figure");
          fig.className = "stoch-figure";
          parentP.parentNode.replaceChild(fig, parentP);
          fig.appendChild(img);
          if (altText) {
            var cap = document.createElement("figcaption");
            var strong = document.createElement("strong");
            strong.textContent = normalizeMathText(altText);
            cap.appendChild(strong);
            fig.appendChild(cap);
          }
          if (typeof window.DOMParser === "function" && srcAttr) {
            var sameOriginSvg = false;
            try {
              var svgUrl = new URL(srcAttr, window.location.href);
              sameOriginSvg = svgUrl.origin === window.location.origin;
            } catch (e) {}
            if (sameOriginSvg) window
              .fetch(srcAttr)
              .then(function (resp) {
                return resp.ok ? resp.text() : Promise.reject();
              })
              .then(function (svgMarkup) {
                var doc = new window.DOMParser().parseFromString(svgMarkup, "image/svg+xml");
                var svgEl = doc && doc.documentElement;
                if (svgEl && svgEl.tagName && svgEl.tagName.toLowerCase() === "svg" && img.parentNode === fig) {
                  var imported = document.importNode(svgEl, true);
                  if (altText && !imported.getAttribute("aria-label")) {
                    imported.setAttribute("aria-label", altText);
                  }
                  fig.replaceChild(imported, img);
                }
              })
              .catch(function () {});
          }
        })(svgImgs[k]);
      }

      setupSvgZoomModals(root);
      setupEmblemSettle(root);
      initEpigraphCarousels(root);
      // Batch geometry reads (getBoundingClientRect / scrollHeight) after all DOM writes.
      setupBarTitle();
      setupScrollBars();
      dismissPageLoader();
      scheduleIdle(autoloadModules, 600, 150);
    } finally {
      if (resolveDomPrepared) resolveDomPrepared();
    }
  }

  function getCircuitSites() {
    return {
      T1: { label: mt("mmT1", "T1 Framing"), crossing: "P₃→P₂", axis: "epi", color: "var(--site-t1)" },
      T2: { label: mt("mmT2", "T2 Severity"), crossing: "P₂→P₁", axis: "epi", color: "var(--site-t2)" },
      T3: { label: mt("mmT3", "T3 Archive"), crossing: "P₁→P₂", axis: "epi", color: "var(--site-t3)" },
      T4: { label: mt("mmT4", "T4 Formalization"), crossing: "P₂→P₃", axis: "vital", color: "var(--site-t4)" },
      T5: { label: mt("mmT5", "T5 Temporal"), crossing: "P₁→P₃", axis: "vital", color: "var(--site-t5)" },
      T6: { label: mt("mmT6", "T6 Performative"), crossing: "P₃→P₁", axis: "gov", color: "var(--site-t6)" },
      T7: { label: mt("mmT7", "T7 Liability"), crossing: mt("mmClosure", "Closure"), axis: "gov", color: "var(--site-t7)" }
    };
  }

  function svgEl(tag, attrs, text) {
    var el = document.createElementNS("http://www.w3.org/2000/svg", tag);
    if (attrs) {
      for (var k in attrs) {
        if (Object.prototype.hasOwnProperty.call(attrs, k) && attrs[k] !== null && attrs[k] !== undefined) {
          el.setAttribute(k, String(attrs[k]));
        }
      }
    }
    if (text !== undefined && text !== null) el.textContent = String(text);
    return el;
  }

  function buildCircuitMiniSvg(activeSet, primarySite) {
    var CIRCUIT_SITES = getCircuitSites();
    var svg = svgEl("svg", {
      viewBox: "0 0 240 164",
      width: "240",
      height: "164",
      fill: "none",
      role: "img",
      "aria-label": mt("minimapAria", "Mediation circuit mini-map")
    });
    var defs = svgEl("defs");
    var marker = svgEl("marker", {
      id: "stoch-mm-arr",
      viewBox: "0 0 8 8",
      refX: "6.5",
      refY: "4",
      markerWidth: "4.5",
      markerHeight: "4.5",
      orient: "auto"
    });
    marker.appendChild(svgEl("path", { d: "M 1 1.2 L 7 4 L 1 6.8 z", fill: "currentColor" }));
    defs.appendChild(marker);
    svg.appendChild(defs);

    var edges = [
      { id: "T3", d: "M 54 122 Q 70 68 106 34", lx: 66, ly: 66, dashed: false },
      { id: "T2", d: "M 114 40 Q 86 80 62 126", lx: 92, ly: 88, dashed: true },
      { id: "T4", d: "M 134 34 Q 170 68 186 122", lx: 174, ly: 66, dashed: false },
      { id: "T1", d: "M 178 126 Q 154 80 126 40", lx: 148, ly: 88, dashed: true },
      { id: "T6", d: "M 178 140 Q 120 156 62 140", lx: 120, ly: 155, dashed: false },
      { id: "T5", d: "M 64 132 Q 120 120 176 132", lx: 120, ly: 118, dashed: true }
    ];

    for (var i = 0; i < edges.length; i++) {
      var e = edges[i];
      var isOn = !!activeSet[e.id];
      var isPrim = primarySite === e.id;
      var meta = CIRCUIT_SITES[e.id];
      var strokeColor = isOn ? meta.color : "var(--muted)";
      var pathAttrs = {
        d: e.d,
        stroke: strokeColor,
        "stroke-width": isPrim ? "2.4" : isOn ? "1.9" : "1.0",
        "stroke-opacity": isOn ? "0.95" : "0.24",
        "marker-end": "url(#stoch-mm-arr)",
        style: "color:" + strokeColor
      };
      if (e.dashed) pathAttrs["stroke-dasharray"] = "3.5 2.2";
      svg.appendChild(svgEl("path", pathAttrs));

      var pill = svgEl("g", { opacity: isOn ? "1" : "0.38" });
      pill.appendChild(
        svgEl("rect", {
          x: e.lx - 11,
          y: e.ly - 8,
          width: 22,
          height: 15,
          rx: 2,
          fill: isOn ? "var(--surface)" : "var(--canvas)",
          stroke: isOn ? meta.color : "var(--border)",
          "stroke-width": isPrim ? "1.6" : "1"
        })
      );
      pill.appendChild(
        svgEl(
          "text",
          {
            x: e.lx,
            y: e.ly + 3,
            "text-anchor": "middle",
            fill: isOn ? meta.color : "var(--muted)",
            "font-family": "var(--mono-font)",
            "font-size": "8.5",
            "font-weight": isOn || isPrim ? "700" : "600"
          },
          e.id + (isPrim ? "*" : "")
        )
      );
      svg.appendChild(pill);
    }

    var t7On = !!activeSet.T7;
    var t7Prim = primarySite === "T7";
    var t7Color = CIRCUIT_SITES.T7.color;
    var spokes = [
      [120, 42, 120, 82],
      [58, 128, 108, 100],
      [182, 128, 132, 100]
    ];
    for (var s = 0; s < spokes.length; s++) {
      svg.appendChild(
        svgEl("line", {
          x1: spokes[s][0],
          y1: spokes[s][1],
          x2: spokes[s][2],
          y2: spokes[s][3],
          stroke: t7On ? t7Color : "var(--muted)",
          "stroke-width": t7On ? "1.3" : "0.9",
          "stroke-opacity": t7On ? "0.8" : "0.2"
        })
      );
    }
    svg.appendChild(
      svgEl("circle", {
        cx: 120,
        cy: 95,
        r: t7On ? 13 : 10,
        fill: "var(--surface)",
        stroke: t7On ? t7Color : "var(--border)",
        "stroke-width": t7Prim ? "2.1" : t7On ? "1.6" : "1"
      })
    );
    svg.appendChild(
      svgEl(
        "text",
        {
          x: 120,
          y: 98.5,
          "text-anchor": "middle",
          fill: t7On ? t7Color : "var(--muted)",
          "font-family": "var(--mono-font)",
          "font-size": "9",
          "font-weight": t7On ? "700" : "600"
        },
        "T7" + (t7Prim ? "*" : "")
      )
    );

    var planes = [
      { cx: 120, cy: 26, label: mt("mmP2Archive", "P₂ Archive"), color: "var(--plane-e)", ty: 11 },
      { cx: 46, cy: 134, label: mt("mmP1World", "P₁ World"), color: "var(--plane-v)", ty: 154 },
      { cx: 194, cy: 134, label: mt("mmP3Inst", "P₃ Inst."), color: "var(--plane-g)", ty: 154 }
    ];
    for (var p = 0; p < planes.length; p++) {
      var pl = planes[p];
      svg.appendChild(
        svgEl("circle", {
          cx: pl.cx,
          cy: pl.cy,
          r: 6.5,
          fill: "var(--surface)",
          stroke: pl.color,
          "stroke-width": "2"
        })
      );
      svg.appendChild(svgEl("circle", { cx: pl.cx, cy: pl.cy, r: 2.4, fill: pl.color }));
      svg.appendChild(
        svgEl(
          "text",
          {
            x: pl.cx,
            y: pl.ty,
            "text-anchor": "middle",
            fill: pl.color,
            "font-family": "var(--mono-font)",
            "font-size": "8.5",
            "font-weight": "700"
          },
          pl.label
        )
      );
    }
    return svg;
  }

  function injectCircuitMinimap(root) {
    if (!root || root.querySelector(".stoch-circuit-minimap")) return;
    var CIRCUIT_SITES = getCircuitSites();
    var masthead = root.querySelector("figure.stoch-logo-figure");
    if (!masthead) return;
    var svg = masthead.querySelector("svg");
    if (!svg) return;

    var aria = svg.getAttribute("aria-label") || "";
    var visibleText = (svg.textContent || "").replace(/\s+/g, " ");
    var combinedMeta = aria + " " + visibleText;
    var pageFile = getCurrentPageFile();
    var chNum = getChapterNum();

    var mode = null;
    var orderCode = "";
    var chapterCode = "";
    var primarySite = "";
    var activeList = [];
    var sig = null;
    var sigsText = "";
    var fiberText = "";

    var STRATUM_ANCHOR = { "1": "T5", "2": "T1", "3": "T4", "4": "T2", "5": "T3", "6": "T6", "7": "T7" };
    var REGIME_SIGS = {
      "1": [[1, 1, 1]],
      "2": [[2, 1, 0], [1, 2, 0]],
      "3": [[2, 0, 1], [1, 0, 2]],
      "4": [[0, 2, 1], [0, 1, 2]],
      "5": [[3, 0, 0]]
    };

    var bqs = root.querySelectorAll("blockquote");
    var bqMetaText = "";
    var matchedOrder = "";
    for (var b = 0; b < bqs.length; b++) {
      var txt = bqs[b].textContent || "";
      var qMatch = txt.match(/\b(S[1-7]R[1-5])\b/i);
      if (qMatch && (/(?:Quotient\s+|T[1-7]\*|\(\s*[0-3]\s*,\s*[0-3]\s*,\s*[0-3]\s*\))/i.test(txt))) {
        matchedOrder = qMatch[1].toUpperCase();
        bqMetaText = txt;
        break;
      }
    }
    var qFileM = pageFile.match(/-(s[1-7])-(r[1-5])-/i);
    var isLegacyPartV = !!qFileM || /(?:^|[^\w-])Quotient\s+S[1-7]R[1-5]\b/i.test(bqMetaText);

    if (isLegacyPartV) {
      mode = "part-v";
      var qIdx = chNum - 56;
      orderCode = matchedOrder || (qFileM ? (qFileM[1] + qFileM[2]).toUpperCase() : ("S" + (Math.floor(qIdx / 5) + 1) + "R" + ((qIdx % 5) + 1)));
      chapterCode = chNum >= 0 ? (mt("mmChPrefix", "CH") + String(chNum)) : "";

      var ariaQ = combinedMeta.match(/\b(S[1-7]R[1-5])\b/i);
      if (!bqMetaText && ariaQ) orderCode = ariaQ[1].toUpperCase();

      var pm5 = (bqMetaText + " " + combinedMeta).match(/(T[1-7])\*/i);
      primarySite = pm5 ? pm5[1].toUpperCase() : (STRATUM_ANCHOR[orderCode.charAt(1)] || "");

      var parsedSigs = [];
      var reSig = /\(\s*([0-3])\s*,\s*([0-3])\s*,\s*([0-3])\s*\)/g;
      var sm;
      while ((sm = reSig.exec(bqMetaText))) {
        parsedSigs.push([parseInt(sm[1], 10), parseInt(sm[2], 10), parseInt(sm[3], 10)]);
      }
      if (!parsedSigs.length) {
        parsedSigs = REGIME_SIGS[orderCode.charAt(3)] || [[1, 1, 1]];
      }
      sig = parsedSigs[0];
      sigsText = parsedSigs.map(function (s) { return "(" + s.join(", ") + ")"; }).join(", ");

      var fibM = bqMetaText.match(/(?:^|[\s·.])(\d+)\s+[^\n·(（]{1,28}[(（][^\d\n)）]*(\d+)[^\d\n)）]+(\d+)[^\n)）]*[)）]/);
      if (fibM) {
        fiberText = fibM[1] + " " + mt("mmTriples", "triples") + " (" + fibM[2] + " " + mt("mmEndo", "endo") + ", " + fibM[3] + " " + mt("mmExo", "exo") + ")";
      }

      var hasE = false, hasV = false, hasG = false;
      for (var si = 0; si < parsedSigs.length; si++) {
        if (parsedSigs[si][0] > 0) hasE = true;
        if (parsedSigs[si][1] > 0) hasV = true;
        if (parsedSigs[si][2] > 0) hasG = true;
      }
      if (hasE) activeList.push("T1", "T2", "T3");
      if (hasV) activeList.push("T4", "T5");
      if (hasG) activeList.push("T6", "T7");
    } else if (chNum >= 51 && chNum <= 57) {
      mode = "book-vii";
      chapterCode = mt("mmChPrefix", "CH") + String(chNum);
      primarySite = "T" + String(chNum - 50);
      activeList = [primarySite];
    } else if (chNum >= 58 && chNum <= 64) {
      mode = "book-viii";
      chapterCode = mt("mmChPrefix", "CH") + String(chNum);
      primarySite = "T" + String(chNum - 57);
      activeList = ["T1", "T2", "T3", "T4", "T5", "T6", "T7"];
    } else if (chNum >= 91 && chNum <= 97) {
      mode = "part-vi";
      chapterCode = mt("mmChPrefix", "CH") + String(chNum);
      primarySite = "T" + String(chNum - 90);
      activeList = [primarySite];
    }

    if (!activeList.length) {
      var partVIM = aria.match(/CH(9[1-7])\s+·\s+(T[1-7])\b/i) ||
        visibleText.match(/CH(9[1-7])\s+·\s+(T[1-7])\b/i);
      if (partVIM) {
        mode = "part-vi";
        chapterCode = "CH" + partVIM[1];
        primarySite = partVIM[2].toUpperCase();
        activeList = [primarySite];
      }
    }

    if (mode === "part-v" && !sig && activeList.length) {
      var counts = { epi: 0, vital: 0, gov: 0 };
      for (var i = 0; i < activeList.length; i++) {
        var meta = CIRCUIT_SITES[activeList[i]];
        if (meta) counts[meta.axis] += 1;
      }
      sig = [counts.epi, counts.vital, counts.gov];
      sigsText = "(" + sig.join(", ") + ")";
    }

    if (!mode || !activeList.length) return;

    var activeSet = {};
    for (var a = 0; a < activeList.length; a++) {
      activeSet[activeList[a]] = true;
    }

    var aside = makeEl("aside", "stoch-circuit-minimap", {
      role: "region",
      "aria-label": mt("minimapAria", "Mediation circuit mini-map"),
      "data-minimap-mode": mode
    });

    var diagramBox = makeEl("div", "stoch-circuit-minimap-diagram");
    diagramBox.appendChild(buildCircuitMiniSvg(activeSet, primarySite));
    aside.appendChild(diagramBox);

    var infoBox = makeEl("div", "stoch-circuit-minimap-meta");
    var kickerText = mode === "part-v"
      ? mt("minimapKickerV", "Part V Circuit Map · {v}", orderCode + " · " + chapterCode + (primarySite ? " · " + primarySite + "*" : ""))
      : mode === "book-viii"
        ? mt("minimapKickerVIII", "Book VIII Superposed · {v}", chapterCode + " · " + primarySite)
        : mode === "book-vii"
          ? mt("minimapKickerVII", "Book VII Laminar · {v}", chapterCode + " · " + primarySite)
          : mt("minimapKickerVI", "Part VI Laminar Station · {v}", chapterCode + " · " + primarySite);
    var kickerRow = makeEl("div", "stoch-circuit-minimap-kicker-row");
    kickerRow.appendChild(makeEl("p", "stoch-circuit-minimap-kicker", null, kickerText));
    var atlasBtn = makeEl("button", "stoch-mm-atlas-btn", { type: "button" }, mt("atlasTitle", "Atlas") + " ⤢");
    atlasBtn.addEventListener("click", function () {
      openFeature("atlas", "openAtlas", atlasBtn, orderCode || chapterCode);
    });
    kickerRow.appendChild(atlasBtn);
    infoBox.appendChild(kickerRow);

    var guardRow = makeEl("div", "stoch-circuit-minimap-guards");
    guardRow.appendChild(makeEl("span", "stoch-circuit-minimap-label", null, mt("minimapActiveGuards", "Active guards")));
    for (var g = 0; g < activeList.length; g++) {
      var siteId = activeList[g];
      var sMeta = CIRCUIT_SITES[siteId];
      if (!sMeta) continue;
      var chip = makeEl(
        "span",
        "stoch-mm-chip stoch-mm-chip--" + sMeta.axis + (siteId === primarySite ? " is-primary" : ""),
        { "data-site": siteId },
        sMeta.label + " (" + sMeta.crossing + ")"
      );
      guardRow.appendChild(chip);
    }
    infoBox.appendChild(guardRow);

    if (mode === "part-v" && sig) {
      var sigRow = makeEl("div", "stoch-circuit-minimap-sig");
      sigRow.appendChild(makeEl("span", "stoch-circuit-minimap-label", null, mt("minimapSignature", "Signature (E, V, G)")));
      sigRow.appendChild(makeEl("code", "stoch-mm-sig-code", null, (sigsText || "(" + sig.join(", ") + ")") + (fiberText ? " · " + fiberText : "")));
      var expMsgs = [];
      if (sig[0] === 0) expMsgs.push(mt("minimapExpE", "k₁ = 0 · Epistemic exposed locally (covered via Cone)"));
      if (sig[1] === 0) expMsgs.push(mt("minimapExpV", "k₂ = 0 · Vital exposed locally (covered via Cone)"));
      if (sig[2] === 0) expMsgs.push(mt("minimapExpG", "k₃ = 0 · Governance exposed locally (covered via Cone)"));
      if (!expMsgs.length) expMsgs.push(mt("minimapKeystone", "(1, 1, 1) Trans-triadic keystone · all 3 axes guarded locally"));
      for (var m = 0; m < expMsgs.length; m++) {
        var expCls = sig[0] === 0 || sig[1] === 0 || sig[2] === 0
          ? "stoch-mm-exposure is-exposed"
          : "stoch-mm-exposure is-keystone";
        sigRow.appendChild(makeEl("span", expCls, null, expMsgs[m]));
      }
      infoBox.appendChild(sigRow);
    } else if (mode === "part-vi" || mode === "book-vii") {
      infoBox.appendChild(makeEl("p", "stoch-mm-exposure is-laminar", null, mt("minimapLaminar", "Isolated single-site transit along laminar shot")));
    }

    aside.appendChild(infoBox);
    masthead.insertAdjacentElement("afterend", aside);
  }

  var CALLOUT_BOUNDARY_RE = /^(?:Where the model breaks in practice|Domain(?: failure)? boundary|Onde o modelo (?:quebra|falha) na prática|Fronteira d[eo] domínio|Dónde se rompe el modelo en la práctica|(?:Frontera|Límite) de dominio|(?:Là )?Où le modèle (?:échoue|se brise) en pratique|Frontière (?:du|de) domaine|Dove il modello si spezza nella pratica|Confine di dominio|Wo das Modell in der Praxis bricht|(?:Bereichs|Domänen)grenze|Waar die model in die praktyk breek|Domeingrens|أين ينكسر النموذج (?:عمليًا|في الممارسة)|حدّ? (?:النطاق|المجال)|模型在实践中失效之处|领域边界|व्यावहारिक रूप से मॉडल कहाँ टूटता है|(?:डोमेन|क्षेत्र)[- ]?सीमा|Где модель ломается на практике|Граница (?:предметной )?области|(?:実践においてモデルが破綻する境界|モデルが実践で破綻する地点|実践でモデルが破綻する箇所)|領域の?境界)/i;
  var CALLOUT_PRAXIS_RE = /^(?:Practice audit|Auditoria (?:de )?prática|Auditoría (?:de )?práctica|Audit de pratique|Audit (?:di pratica|pratico)|Praxisaudit|Praktyk-?oudit|تدقيق (?:الممارسة|عملي)|实践审计|(?:व्यावहारिक|अभ्यास) ऑडिट|(?:Аудит практики|Практический аудит)|実践監査)/i;
  var CALLOUT_MAXIM_RE = /^(?:Maxim|Máxima|Maxime|Massima|Maksim|Maksime|Максима|格言|सूत्र|सूक्ति|حكمة|القاعدة العملية)\s?[:：]?$/i;

  function enhancePedagogicalCallouts(root) {
    if (!root) return;
    var quotes = root.querySelectorAll("blockquote");
    for (var i = 0; i < quotes.length; i++) {
      var bq = quotes[i];
      if (bq.classList.contains("stoch-callout")) continue;
      var raw = (bq.textContent || "").trim();
      if (/\bS[1-7]R[1-5]\b[\s\S]*T[1-7]\*/i.test(raw) || /\{T[1-7][A-Za-z]*\s*,/.test(raw)) continue;
      var firstStrong = bq.querySelector("p:first-child > strong:first-child");
      if (!firstStrong) continue;
      var lead = (firstStrong.textContent || "").trim();
      if (CALLOUT_BOUNDARY_RE.test(lead)) {
        bq.classList.add("stoch-callout", "stoch-callout--boundary");
      } else if (CALLOUT_PRAXIS_RE.test(lead)) {
        bq.classList.add("stoch-callout", "stoch-callout--praxis");
      } else if (CALLOUT_MAXIM_RE.test(lead)) {
        bq.classList.add("stoch-callout", "stoch-callout--maxim");
      }
    }
  }

  function enhanceHomeSemanticColors(root) {
    if (!root || !root.querySelector(".stoch-home")) return;
    var itRows = root.querySelectorAll(".stoch-itinerary-row");
    var routes = itRows.length >= 5
      ? ["essential", "commander", "scientist", "commons", "cathedral"]
      : ["triad", "part4", "shot", "strata"];
    for (var i = 0; i < itRows.length && i < routes.length; i++) {
      if (!itRows[i].getAttribute("data-route")) itRows[i].setAttribute("data-route", routes[i]);
    }
    var doors = root.querySelectorAll(".stoch-door-card");
    for (var d = 0; d < doors.length; d++) {
      if (!doors[d].getAttribute("data-stratum")) doors[d].setAttribute("data-stratum", "s" + (d + 1));
      var kicker = doors[d].querySelector(".stoch-door-kicker");
      if (kicker && !kicker.querySelector(".stoch-tag-site") && typeof document !== "undefined" && document.createDocumentFragment) {
        var walker = document.createTreeWalker(kicker, NodeFilter.SHOW_TEXT, null);
        var txtNodes = [];
        while (walker.nextNode()) txtNodes.push(walker.currentNode);
        for (var tn = 0; tn < txtNodes.length; tn++) {
          var node = txtNodes[tn], v = node.nodeValue || "", m = v.match(/^(.*?)\b(T[1-7])(\*)([\s\S]*)$/);
          if (m && node.parentNode) {
            var frag = document.createDocumentFragment();
            if (m[1]) frag.appendChild(document.createTextNode(m[1]));
            frag.appendChild(makeEl("span", "stoch-tag-site", { "data-site": m[2] }, m[2] + m[3]));
            if (m[4]) frag.appendChild(document.createTextNode(m[4]));
            node.parentNode.replaceChild(frag, node);
            break;
          }
        }
      }
    }
    var atlasRows = root.querySelectorAll(".stoch-atlas-row");
    var parts = atlasRows.length >= 10
      ? ["0", "1", "2", "3", "4", "5", "6", "7", "8", "65"]
      : ["1", "2", "3", "4", "5", "6", "7"];
    for (var a = 0; a < atlasRows.length && a < parts.length; a++) {
      if (!atlasRows[a].getAttribute("data-part")) atlasRows[a].setAttribute("data-part", parts[a]);
    }
    var svg = root.querySelector("figure.stoch-home-plate svg");
    if (svg) {
      var texts = svg.querySelectorAll("text");
      for (var t = 0; t < texts.length; t++) {
        var sm = (texts[t].textContent || "").trim().match(/^T([1-7])$/);
        if (!sm) continue;
        var vName = "--site-t" + sm[1];
        if (!texts[t].getAttribute("fill") || texts[t].getAttribute("fill").indexOf("--site-t") === -1) {
          texts[t].setAttribute("fill", "var(" + vName + ")");
        }
        var prev = texts[t].previousElementSibling;
        if (prev && prev.tagName && prev.tagName.toLowerCase() === "rect") {
          prev.setAttribute("fill", "var(" + vName + "-bg)");
          prev.setAttribute("stroke", "var(" + vName + ")");
        } else if (prev && prev.tagName && prev.tagName.toLowerCase() === "circle") {
          prev.setAttribute("fill", "var(" + vName + "-bg)");
          prev.setAttribute("stroke", "var(" + vName + ")");
          var outer = prev.previousElementSibling;
          if (outer && outer.tagName && outer.tagName.toLowerCase() === "circle") outer.setAttribute("stroke", "var(" + vName + ")");
        }
      }
    }
  }

  function initEpigraphCarousels(root) {
    var carousels = root.querySelectorAll(".stoch-home-epigraph");
    if (!carousels.length) return;

    for (var c = 0; c < carousels.length; c++) {
      (function (carousel) {
        if (carousel.getAttribute("data-epigraph-ready") === "1") return;
        carousel.setAttribute("data-epigraph-ready", "1");

        var track = carousel.querySelector(".stoch-epigraph-track");
        var prevBtn = carousel.querySelector('[data-direction="previous"]');
        var nextBtn = carousel.querySelector('[data-direction="next"]');
        var markersNav = carousel.querySelector(".stoch-epigraph-markers");
        var statusEl = carousel.querySelector("[data-epigraph-status]");
        var counterEl = carousel.querySelector(".stoch-epigraph-counter");
        if (!track) return;

        var slides = [].slice.call(track.querySelectorAll(".stoch-epigraph-slide"));
        var n = slides.length;
        if (!n) return;

        var currentIdx = 0;
        var markers = [];

        function showSlide(index, announce) {
          currentIdx = ((index % n) + n) % n;
          for (var i = 0; i < n; i++) {
            var active = i === currentIdx;
            if (active) {
              slides[i].setAttribute("data-active", "true");
              slides[i].setAttribute("aria-hidden", "false");
            } else {
              slides[i].removeAttribute("data-active");
              slides[i].setAttribute("aria-hidden", "true");
            }
          }
          if (counterEl) {
            counterEl.textContent = currentIdx + 1 + " / " + n;
          }
          for (var k = 0; k < markers.length; k++) {
            if (k === currentIdx) {
              markers[k].setAttribute("aria-current", "true");
            } else {
              markers[k].removeAttribute("aria-current");
            }
          }
          if (announce && statusEl) {
            statusEl.textContent = currentIdx + 1 + " / " + n;
          }
        }

        if (markersNav) {
          markersNav.innerHTML = "";
          for (var i = 0; i < n; i++) {
            var btn = document.createElement("button");
            btn.type = "button";
            btn.className = "stoch-epigraph-marker";
            btn.setAttribute(
              "aria-label",
              slides[i].getAttribute("data-marker-name") || String(i + 1)
            );
            (function (idx) {
              btn.addEventListener("click", function () {
                showSlide(idx, true);
              });
            })(i);
            markersNav.appendChild(btn);
            markers.push(btn);
          }
        }

        if (prevBtn) {
          prevBtn.addEventListener("click", function () {
            showSlide(currentIdx - 1, true);
          });
        }
        if (nextBtn) {
          nextBtn.addEventListener("click", function () {
            showSlide(currentIdx + 1, true);
          });
        }

        track.addEventListener("keydown", function (event) {
          var isRtl = document.documentElement.dir === "rtl";
          if (event.key === "ArrowRight") {
            event.preventDefault();
            showSlide(currentIdx + (isRtl ? -1 : 1), true);
          } else if (event.key === "ArrowLeft") {
            event.preventDefault();
            showSlide(currentIdx + (isRtl ? 1 : -1), true);
          } else if (event.key === "Home") {
            event.preventDefault();
            showSlide(0, true);
          } else if (event.key === "End") {
            event.preventDefault();
            showSlide(n - 1, true);
          }
        });

        var touchStartX = null;
        var touchStartY = null;
        track.addEventListener(
          "touchstart",
          function (event) {
            if (event.touches && event.touches.length === 1) {
              touchStartX = event.touches[0].clientX;
              touchStartY = event.touches[0].clientY;
            } else {
              touchStartX = null;
              touchStartY = null;
            }
          },
          { passive: true }
        );
        track.addEventListener(
          "touchend",
          function (event) {
            if (touchStartX === null || !event.changedTouches || !event.changedTouches.length) return;
            var dx = event.changedTouches[0].clientX - touchStartX;
            var dy = event.changedTouches[0].clientY - touchStartY;
            touchStartX = null;
            touchStartY = null;
            if (Math.abs(dx) >= 40 && Math.abs(dx) > Math.abs(dy)) {
              var isRtl = document.documentElement.dir === "rtl";
              var forward = isRtl ? dx > 0 : dx < 0;
              showSlide(currentIdx + (forward ? 1 : -1), true);
            }
          },
          { passive: true }
        );

        showSlide(0, false);
      })(carousels[c]);
    }
  }

  /* Chapter emblem motion. Only the seal moves. Every chapter carries its mark as inline SVG,
     so the page can number its parts directly: the emblem's groups are walked in document
     order and each child gets an index, which the stylesheet turns into a stagger. The mark
     settles once when it enters the viewport and stops there — motion here is a calibration
     pass, not a loop. Data figures are left alone: an instrument's plate reports a
     measurement, and a report does not perform.

     `js-plates` is added only after the indices are written, before anything is hidden, so a
     script that dies earlier leaves the emblem fully drawn instead of blank. */
  function enhanceMobileMasthead(fig, svg) {
    if (!fig || !svg || fig.classList.contains("stoch-home-seal")) return;
    if (fig.querySelector(".stoch-logo-mobile-meta")) return;
    var vb = (svg.getAttribute("viewBox") || "").trim();
    if (vb !== "0 0 800 132") return;
    var groups = [];
    for (var i = 0; i < svg.children.length; i++) {
      if (svg.children[i].tagName && svg.children[i].tagName.toLowerCase() === "g") groups.push(svg.children[i]);
    }
    if (groups.length < 2) return;
    var texts = groups[1].querySelectorAll("text");
    if (!texts || !texts.length) return;

    var items = [];
    for (var t = 0; t < texts.length; t++) {
      var s = (texts[t].textContent || "").replace(/\s+/g, " ").trim();
      if (s) items.push(s);
    }
    if (!items.length) return;

    var cap = makeEl("figcaption", "stoch-logo-mobile-meta");
    if (items.length >= 2) {
      var top = makeEl("div", "stoch-logo-mobile-top");
      top.appendChild(makeEl("span", "stoch-logo-mobile-kicker", null, items[0]));
      if (items.length >= 3) top.appendChild(makeEl("span", "stoch-logo-mobile-badge", null, items[1]));
      cap.appendChild(top);
    }
    var titleIdx = items.length >= 3 ? 2 : (items.length === 2 ? 1 : 0);
    cap.appendChild(makeEl("div", "stoch-logo-mobile-title", null, items[titleIdx]));
    if (items.length > titleIdx + 1) {
      cap.appendChild(makeEl("div", "stoch-logo-mobile-sub", null, items.slice(titleIdx + 1).join(" · ")));
    }
    fig.appendChild(cap);

    if (typeof window !== "undefined" && typeof window.matchMedia === "function") {
      var mq = window.matchMedia("(max-width: 640px)");
      var syncVb = function () {
        svg.setAttribute("viewBox", mq.matches ? "0 0 132 132" : "0 0 800 132");
      };
      syncVb();
      if (typeof mq.addEventListener === "function") mq.addEventListener("change", syncVb);
      else if (typeof mq.addListener === "function") mq.addListener(syncVb);
      window.addEventListener("beforeprint", function () { svg.setAttribute("viewBox", "0 0 800 132"); });
      window.addEventListener("afterprint", syncVb);
    }
  }

  function setupEmblemSettle(root) {
    var figures = root.querySelectorAll(".stoch-logo-figure");
    if (!figures.length) {
      return;
    }

    var emblems = [];
    for (var f = 0; f < figures.length; f++) {
      var svg = figures[f].querySelector("svg");
      if (!svg) continue;
      enhanceMobileMasthead(figures[f], svg);
      var n = 0;
      for (var g = 0; g < svg.children.length; g++) {
        var group = svg.children[g];
        if (group.tagName.toLowerCase() !== "g") continue;
        for (var k = 0; k < group.children.length; k++) {
          /* Capped so a dense emblem does not spend a second arriving; the cap is also what
             keeps the last label from landing well after the reader has started reading. */
          group.children[k].style.setProperty("--i", String(Math.min(n, 24)));
          n += 1;
        }
      }
      emblems.push(figures[f]);
    }

    if (!emblems.length) {
      return;
    }

    var settle = function (figure) {
      figure.classList.add("is-settled");
    };

    document.documentElement.classList.add("js-plates");

    if (typeof window.IntersectionObserver !== "function") {
      for (var r = 0; r < emblems.length; r++) settle(emblems[r]);
      return;
    }

    var observer = new window.IntersectionObserver(
      function (entries) {
        for (var e = 0; e < entries.length; e++) {
          if (!entries[e].isIntersecting) continue;
          settle(entries[e].target);
          observer.unobserve(entries[e].target);
        }
      },
      { rootMargin: "0px 0px -6% 0px", threshold: 0.05 }
    );

    for (var o = 0; o < emblems.length; o++) {
      observer.observe(emblems[o]);
    }

    /* An emblem that never intersects — a page opened at an anchor below it, a viewport the
       observer never reports, a tab kept hidden — must not stay invisible. */
    window.setTimeout(function () {
      for (var t = 0; t < emblems.length; t++) {
        settle(emblems[t]);
      }
    }, 1400);
  }

  function isDarkThemeActive() {
    var cl = document.documentElement.classList;
    if (cl.contains("dark")) return true;
    if (cl.contains("light")) return false;
    return isDarkOS();
  }

  var pwaState = { cachedPages: 0, caching: false, done: 0, total: 0, swReady: false, deferredInstall: null };

  function rewritePwaLinks() {
    if (typeof document === "undefined" || getCurrentLang() === "en") return;
    var siteRoot = getSiteRoot();
    var appleLink = document.querySelector('link[rel="apple-touch-icon"]');
    if (appleLink) appleLink.setAttribute("href", siteRoot + "icons/apple-touch-icon.png");
  }

  function syncOfflinePill(announceChange) {
    if (typeof document === "undefined") return;
    var online = typeof navigator === "undefined" || navigator.onLine !== false;
    var pill = document.getElementById("stoch-pwa-offline-pill");
    if (!pill) {
      var bar = document.getElementById("mdbook-menu-bar");
      pill = makeEl("div", "stoch-pwa-offline-pill", { id: "stoch-pwa-offline-pill", role: "status" }, mt("pwaOfflinePill", "Offline — cached copy"));
      if (bar && bar.parentNode) {
        bar.parentNode.insertBefore(pill, bar.nextSibling);
      } else if (document.body) {
        document.body.appendChild(pill);
      } else {
        return;
      }
    }
    pill.hidden = online;
    pill.style.display = online ? "none" : "";
    var ps = stochFeatures["pwa-studio"];
    if (ps && ps.refreshUI) ps.refreshUI();
    if (announceChange) {
      announceStatus(online ? mt("pwaOnline", "Online") : mt("pwaOfflinePill", "Offline — cached copy"));
    }
  }

  var pwaInitialized = false;
  function initPwaController() {
    if (pwaInitialized || typeof window === "undefined") return;
    pwaInitialized = true;
    rewritePwaLinks();
    syncOfflinePill(false);

    window.addEventListener("online", function () { syncOfflinePill(true); });
    window.addEventListener("offline", function () { syncOfflinePill(true); });

    window.addEventListener("beforeinstallprompt", function (event) {
      event.preventDefault();
      pwaState.deferredInstall = event;
      var ps = stochFeatures["pwa-studio"];
      if (ps && ps.refreshUI) ps.refreshUI();
    });
    window.addEventListener("appinstalled", function () {
      pwaState.deferredInstall = null;
      var ps = stochFeatures["pwa-studio"];
      if (ps && ps.refreshUI) ps.refreshUI();
      announceStatus(mt("pwaInstallDone", "Stochology installed as app"));
    });

    if (
      !("serviceWorker" in navigator) ||
      !window.location ||
      (window.location.protocol !== "http:" && window.location.protocol !== "https:")
    ) {
      return;
    }

    function registerSw() {
      var swScope = getSiteRoot() || "./";
      navigator.serviceWorker
        .register(swScope + "sw.js", { scope: swScope })
        .then(function (reg) {
          pwaState.swReady = true;
          if (reg.waiting && navigator.serviceWorker.controller) {
            openFeature("pwa-studio", "showUpdateToast", reg.waiting);
          }
          reg.addEventListener("updatefound", function () {
            var nw = reg.installing;
            if (!nw) return;
            nw.addEventListener("statechange", function () {
              if (nw.state === "installed" && navigator.serviceWorker.controller) {
                openFeature("pwa-studio", "showUpdateToast", nw);
              }
            });
          });
        })
        .catch(function () {});
    }

    if (document.readyState === "complete") {
      registerSw();
    } else {
      window.addEventListener("load", registerSw);
    }
  }

  // -------------------------------------------------------------------------
  // Shared Modular Shell Bridge (`window.__stochShell`) & Tools Launcher
  // -------------------------------------------------------------------------

  var modulePromises = Object.create(null);
  var jsonPromises = Object.create(null);
  var stochFeatures = Object.create(null);
  var ALLOWED_MODULES = Object.create(null);
  [
    "anagnorisis", "anagnorisis-tabs", "atlas", "help-dialog", "i18n",
    "provenance", "pwa-studio", "quote-bookmarks", "quote-card",
    "reading-studio", "scholar-tools", "svg-zoom", "wargame",
    "wargame-autopsy", "wasm-lab"
  ].forEach(function (m) { ALLOWED_MODULES[m] = true; });
  var mathReadyCallbacks = [];
  var mathTypesetDone = false;

  function loadModule(name) {
    if (typeof name !== "string" || !/^[a-z0-9-]+$/i.test(name) || !ALLOWED_MODULES[name]) {
      return Promise.reject(new Error("Invalid module name"));
    }
    var existing = stochFeatures[name] || (name === "i18n" && typeof window !== "undefined" && window.__stochI18n);
    if (existing) return Promise.resolve(existing);
    if (modulePromises[name]) return modulePromises[name];
    var rel = "assets/modules/" + name + ".js";
    var siteUrl = getSiteRoot() + rel;
    var pathUrl = getPathToRoot() + rel;
    var candidates = [siteUrl, siteUrl + (siteUrl.indexOf("?") === -1 ? "?r=" : "&r=") + Date.now()];
    if (pathUrl !== siteUrl) candidates.push(pathUrl);
    if (typeof window !== "undefined" && window.location && /^https?:$/i.test(window.location.protocol || "")) {
      var absUrl = "/" + rel;
      if (candidates.indexOf(absUrl) === -1) candidates.push(absUrl);
    }
    modulePromises[name] = new Promise(function (resolve, reject) {
      function fail(err) {
        delete modulePromises[name];
        reject(err);
      }
      function attempt(idx) {
        var sc = document.createElement("script");
        sc.src = candidates[idx];
        sc.async = true;
        sc.onload = function () {
          var registered = stochFeatures[name] || (name === "i18n" && typeof window !== "undefined" && window.__stochI18n);
          if (registered) { resolve(stochFeatures[name] || true); return; }
          if (sc.parentNode) sc.parentNode.removeChild(sc);
          if (idx + 1 < candidates.length) attempt(idx + 1);
          else fail(new Error("Module did not register " + name));
        };
        sc.onerror = function () {
          if (sc.parentNode) sc.parentNode.removeChild(sc);
          if (idx + 1 < candidates.length) attempt(idx + 1);
          else fail(new Error("Failed to load module " + name));
        };
        document.head.appendChild(sc);
      }
      attempt(0);
    });
    return modulePromises[name];
  }

  function fetchJson(relPath) {
    if (typeof relPath !== "string" || !/^[a-z0-9_./-]+$/i.test(relPath) || relPath.indexOf("..") !== -1) {
      return Promise.reject(new Error("Invalid data path"));
    }
    if (jsonPromises[relPath]) return jsonPromises[relPath];
    jsonPromises[relPath] = window
      .fetch(getSiteRoot() + "assets/data/" + relPath, { credentials: "same-origin" })
      .then(function (r) {
        if (!r.ok) throw new Error("HTTP " + r.status);
        return r.json();
      })
      .catch(function (err) {
        delete jsonPromises[relPath];
        throw err;
      });
    return jsonPromises[relPath];
  }

  var statusToastTimer = null;
  function showStatusToast(message) {
    if (typeof document === "undefined" || !document.body || !message) return;
    var toast = document.getElementById("stoch-status-toast");
    if (!toast) {
      toast = makeEl("div", "stoch-pwa-toast stoch-status-toast", {
        id: "stoch-status-toast",
        role: "status",
        "aria-live": "polite"
      });
      var msgSpan = makeEl("span", "stoch-pwa-toast-msg");
      var dismiss = makeEl("button", "stoch-pwa-toast-dismiss", {
        type: "button",
        "aria-label": mt("close", "Close")
      }, "✕");
      dismiss.addEventListener("click", function () { toast.hidden = true; });
      toast.appendChild(msgSpan);
      toast.appendChild(dismiss);
      document.body.appendChild(toast);
      toast._msg = msgSpan;
    }
    if (toast._msg) toast._msg.textContent = message;
    toast.hidden = false;
    if (statusToastTimer) clearTimeout(statusToastTimer);
    statusToastTimer = setTimeout(function () { toast.hidden = true; }, 5200);
  }

  function openFeature(modName, methodName, opener, arg) {
    var needI18n = getCurrentLang() !== "en" && !(typeof window !== "undefined" && window.__stochI18n);
    var readyP = needI18n
      ? Promise.all([loadModule("i18n").catch(function () { return null; }), loadModule(modName)])
      : loadModule(modName);
    return readyP
      .then(function () {
        var mod = stochFeatures[modName];
        if (!mod || typeof mod[methodName] !== "function") {
          throw new Error("Missing method " + modName + "." + methodName);
        }
        return mod[methodName](opener, arg);
      })
      .catch(function (err) {
        if (typeof console !== "undefined" && typeof console.warn === "function") {
          console.warn("[stochology] openFeature failed:", modName, methodName, err);
        }
        var msg = mt("moduleLoadError", "Unable to load tool ({v}). Check connection or local assets and try again.", modName);
        announceStatus(msg);
        showStatusToast(msg);
      });
  }

  function copyText(text) {
    if (navigator.clipboard && typeof navigator.clipboard.writeText === "function") {
      return navigator.clipboard.writeText(text);
    }
    return new Promise(function (resolve, reject) {
      try {
        var ta = makeEl("textarea", null, { readonly: "" });
        ta.value = text;
        ta.style.cssText = "position:fixed;opacity:0;pointer-events:none;";
        document.body.appendChild(ta);
        ta.select();
        var ok = document.execCommand && document.execCommand("copy");
        document.body.removeChild(ta);
        if (ok) resolve(); else reject(new Error("copy failed"));
      } catch (e) { reject(e); }
    });
  }

  var modalStack = [];
  var modalEscInstalled = false;
  function ensureModalEscListener() {
    if (modalEscInstalled || typeof document === "undefined") return;
    modalEscInstalled = true;
    document.addEventListener("keydown", function (e) {
      if (e.key !== "Escape" || e.defaultPrevented) return;
      if (document.querySelector(".stoch-prov-pop:not([hidden]), [popover]:popover-open")) return;
      var active = e.target || document.activeElement;
      if (active && typeof active.closest === "function" && active.closest(".stoch-bm-note-edit:not([hidden])")) return;
      while (modalStack.length && !modalStack[modalStack.length - 1].isOpen()) {
        modalStack.pop();
      }
      var top = modalStack[modalStack.length - 1];
      if (top && top.isOpen()) {
        if (typeof top._closedby === "function" && top._closedby() === "none") return;
        e.preventDefault();
        e.stopPropagation();
        top.close();
      }
    }, true);
  }

  function isPointerOutsideDialog(e, dlg) {
    var r = dlg.getBoundingClientRect();
    return e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom;
  }

  function createModal(opts) {
    var existing = document.getElementById(opts.id);
    if (existing && existing._stochModal) {
      if (typeof existing._stochModal._updateOpts === "function") existing._stochModal._updateOpts(opts);
      else existing._stochModal.titleEl.textContent = opts.title || "";
      return existing._stochModal;
    }
    ensureModalEscListener();
    var activeOnClose = typeof opts.onClose === "function" ? opts.onClose : null;
    var activeRestoreFallback = typeof opts.restoreFocusFallback === "function" ? opts.restoreFocusFallback : null;
    var activeClosedby = opts.closedby || "any";
    var titleId = opts.titleId || (opts.id + "-title");
    var dlgAttrs = { id: opts.id, "aria-modal": "true", "aria-labelledby": titleId, closedby: activeClosedby };
    var dlg = makeEl("dialog", "stoch-modal " + (opts.cls || ""), dlgAttrs);
    var hdr = makeEl("div", opts.headerCls || "stoch-quote-dialog-header");
    var titleEl = makeEl(opts.titleTag || "h3", opts.titleCls || "stoch-quote-dialog-title", { id: titleId }, opts.title || "");
    var closeBtn = makeEl("button", opts.closeCls || "stoch-quote-dialog-close", {
      type: "button", "aria-label": opts.closeAria || mt("close", "Close")
    }, opts.closeText || "✕");
    hdr.appendChild(titleEl);
    if (!opts.noBody) hdr.appendChild(closeBtn);
    var body = opts.noBody ? null : makeEl("div", opts.bodyCls || "stoch-quote-dialog-body");
    dlg.appendChild(hdr);
    if (body) dlg.appendChild(body);
    document.body.appendChild(dlg);

    var openerRef = opts.opener || null;
    var handle = null;
    function popFromStack() {
      var idx = modalStack.lastIndexOf(handle);
      if (idx !== -1) modalStack.splice(idx, 1);
    }
    function finishClose() {
      popFromStack();
      if (activeOnClose) activeOnClose();
      var target = openerRef;
      if ((!target || !document.contains(target) || typeof target.focus !== "function") && activeRestoreFallback) {
        target = activeRestoreFallback();
      }
      if (target && document.contains(target) && typeof target.focus === "function") target.focus();
      openerRef = null;
    }
    function closeFn() {
      var wasOpen = !!(dlg.open || dlg.hasAttribute("open"));
      var usedNativeClose = false;
      if (typeof dlg.close === "function") {
        try { if (dlg.open) { dlg.close(); usedNativeClose = true; } } catch (_) {}
      }
      dlg.removeAttribute("open");
      if (!usedNativeClose && wasOpen) finishClose();
    }
    closeBtn.addEventListener("click", function (e) { e.preventDefault(); e.stopPropagation(); closeFn(); });
    dlg.addEventListener("cancel", function (e) {
      e.preventDefault();
      while (modalStack.length && !modalStack[modalStack.length - 1].isOpen()) modalStack.pop();
      if (modalStack[modalStack.length - 1] === handle) closeFn();
    });
    dlg.addEventListener("close", finishClose);
    var pressedOutside = false;
    dlg.addEventListener("pointerdown", function (e) {
      pressedOutside = activeClosedby === "any" && isPointerOutsideDialog(e, dlg);
    });
    dlg.addEventListener("pointerup", function (e) {
      if (pressedOutside && activeClosedby === "any" && isPointerOutsideDialog(e, dlg)) closeFn();
      pressedOutside = false;
    });
    dlg.addEventListener("keydown", function (e) { if (e.key === "ArrowLeft" || e.key === "ArrowRight") e.stopPropagation(); });

    var hdrTouch = null;
    hdr.addEventListener("touchstart", function (e) {
      if (!e.touches || e.touches.length !== 1 || (e.target && e.target.closest && e.target.closest("button, a, input, select, textarea"))) { hdrTouch = null; return; }
      hdrTouch = { x: e.touches[0].clientX, y: e.touches[0].clientY, t: Date.now() };
    }, { passive: true });
    hdr.addEventListener("touchend", function (e) {
      if (!hdrTouch || !e.changedTouches || !e.changedTouches.length) return;
      var dx = e.changedTouches[0].clientX - hdrTouch.x, dy = e.changedTouches[0].clientY - hdrTouch.y, dt = Date.now() - hdrTouch.t;
      hdrTouch = null;
      if (dt <= 500 && dy >= 56 && Math.abs(dy) > Math.abs(dx) * 1.4) closeFn();
    }, { passive: true });

    handle = {
      el: dlg, headerEl: hdr, titleEl: titleEl, closeBtn: closeBtn, body: body,
      isOpen: function () { return !!(dlg.open || dlg.hasAttribute("open")); },
      _closedby: function () { return activeClosedby; },
      _updateOpts: function (nextOpts) {
        if (!nextOpts) return;
        titleEl.textContent = nextOpts.title || "";
        activeOnClose = typeof nextOpts.onClose === "function" ? nextOpts.onClose : null;
        activeRestoreFallback = typeof nextOpts.restoreFocusFallback === "function" ? nextOpts.restoreFocusFallback : null;
        if (nextOpts.closedby) {
          activeClosedby = nextOpts.closedby;
          dlg.setAttribute("closedby", activeClosedby);
        }
        if (nextOpts.opener) openerRef = nextOpts.opener;
      },
      open: function (op) {
        openerRef = op || openerRef || (typeof document !== "undefined" ? document.activeElement : null);
        closeAllMenus();
        popFromStack();
        modalStack.push(handle);
        if (typeof dlg.showModal === "function") { try { dlg.showModal(); } catch (_) { dlg.setAttribute("open", "open"); } }
        else dlg.setAttribute("open", "open");
        if (!opts.noAutoFocusClose) closeBtn.focus();
      },
      close: closeFn
    };
    dlg._stochModal = handle;
    return handle;
  }

  function dlBlob(blob, filename) {
    var u = URL.createObjectURL(blob), a = document.createElement("a");
    a.href = u; a.download = filename; document.body.appendChild(a); a.click(); document.body.removeChild(a);
    setTimeout(function () { URL.revokeObjectURL(u); }, 1500);
  }

  function readCssTokens(defaults) {
    var st = typeof window !== "undefined" && typeof window.getComputedStyle === "function"
      ? window.getComputedStyle(document.documentElement)
      : null;
    var out = {};
    for (var k in defaults) {
      if (!Object.prototype.hasOwnProperty.call(defaults, k)) continue;
      var spec = defaults[k];
      var isArr = Array.isArray(spec);
      var cssVar = isArr ? spec[0] : k;
      var fb = isArr ? spec[1] : spec;
      var v = st ? st.getPropertyValue(cssVar) : "";
      out[k] = v && v.trim() ? v.trim() : fb;
    }
    return out;
  }

  function onThemeChange(el, cb) {
    if (typeof MutationObserver !== "function" || typeof cb !== "function") return null;
    var obs = new MutationObserver(function () {
      if (el && !el.isConnected) { obs.disconnect(); return; }
      cb();
    });
    obs.observe(document.documentElement, { attributes: true, attributeFilter: ["class", "style", "data-stoch-spectrum"] });
    return obs;
  }

  function getChapterNum() {
    var m = (getCurrentPageFile() || "").match(/^(\d{2,3})-/);
    return m ? parseInt(m[1], 10) : -1;
  }

  function makeSegRow(opts) {
    opts = opts || {};
    var row = makeEl("div", opts.cls || "stoch-quote-seg-row");
    var btns = {};
    var activeId = opts.activeId;
    function setActive(id) {
      activeId = id;
      for (var k in btns) {
        if (Object.prototype.hasOwnProperty.call(btns, k)) {
          btns[k].setAttribute("aria-pressed", k === id ? "true" : "false");
        }
      }
    }
    var items = opts.items || [];
    for (var i = 0; i < items.length; i++) {
      (function (item) {
        var id = item[0], label = item[1], extra = item[2];
        var attrs = { type: "button", "aria-pressed": id === activeId ? "true" : "false" };
        if (extra) {
          for (var ak in extra) {
            if (Object.prototype.hasOwnProperty.call(extra, ak)) attrs[ak] = extra[ak];
          }
        }
        var btn = makeEl("button", opts.btnCls || "stoch-quote-seg-btn", attrs, label);
        btn.addEventListener("click", function () {
          setActive(id);
          if (opts.onSelect) opts.onSelect(id, btn);
        });
        btns[id] = btn;
        row.appendChild(btn);
      })(items[i]);
    }
    return { el: row, btns: btns, setActive: setActive };
  }

  function makeFileButton(opts) {
    opts = opts || {};
    var inpAttrs = { type: "file" };
    if (opts.accept) inpAttrs.accept = opts.accept;
    if (opts.multiple) inpAttrs.multiple = "multiple";
    var input = makeEl("input", "sr-only", inpAttrs);
    var button = makeEl("button", opts.cls || "stoch-bm-mini-btn", { type: "button" }, opts.label || "Import");
    button.addEventListener("click", function () { input.click(); });
    input.addEventListener("change", function () {
      var files = input.files;
      if (!files || !files.length) return;
      if (opts.onFiles) {
        opts.onFiles(files);
      } else if (opts.onText) {
        for (var i = 0; i < files.length; i++) {
          (function (file) {
            var reader = new FileReader();
            reader.onload = function () { opts.onText(String(reader.result || ""), file); };
            reader.readAsText(file);
          })(files[i]);
        }
      }
      input.value = "";
    });
    if (opts.parent) {
      opts.parent.appendChild(input);
      opts.parent.appendChild(button);
    }
    return { input: input, button: button };
  }

  function chapterHref(file, lang) {
    var l = lang || getCurrentLang();
    return getSiteRoot() + (l === "en" ? "" : l + "/") + file;
  }

  var IDB_NAME = "stochology-studio-v1";
  var IDB_STORE = "kv";
  var LS_MIRROR_LIMIT = 65536;
  var TS_KEY = "stoch-storage-ts-v1";
  var memStore = Object.create(null);
  var memTs = Object.create(null);
  var dirtyKeys = Object.create(null);
  var idbPromise = null;
  var storageHydrated = false;
  var storageReadyCallbacks = [];

  function readTsMap(raw) {
    try {
      var txt = typeof raw === "string" ? raw : (typeof window !== "undefined" && window.localStorage ? window.localStorage.getItem(TS_KEY) : null);
      var obj = txt ? JSON.parse(txt) : null;
      return obj && typeof obj === "object" && !Array.isArray(obj) ? obj : Object.create(null);
    } catch (e) { return Object.create(null); }
  }

  function mergeTsMaps(a, b) {
    var out = Object.create(null);
    var srcA = a || Object.create(null);
    var srcB = b || Object.create(null);
    var k;
    for (k in srcA) if (Object.prototype.hasOwnProperty.call(srcA, k)) out[k] = Number(srcA[k]) || 0;
    for (k in srcB) if (Object.prototype.hasOwnProperty.call(srcB, k)) out[k] = Math.max(out[k] || 0, Number(srcB[k]) || 0);
    return out;
  }

  function bumpTs(key) {
    if (!key || key === TS_KEY) return;
    var ts = mergeTsMaps(memTs, readTsMap());
    ts[key] = Date.now();
    memTs = ts;
    var raw = JSON.stringify(ts);
    if (typeof window !== "undefined" && window.localStorage) {
      try { window.localStorage.setItem(TS_KEY, raw); } catch (e) {}
    }
    if (hasIdb()) idbPutRaw(TS_KEY, raw);
  }

  function markStorageHydrated(dispatchEv) {
    storageHydrated = true;
    var cbs = storageReadyCallbacks.slice();
    storageReadyCallbacks = [];
    for (var i = 0; i < cbs.length; i++) {
      try { cbs[i](); } catch (e) {}
    }
    if (dispatchEv && typeof window !== "undefined" && typeof window.dispatchEvent === "function" && typeof window.CustomEvent === "function") {
      window.dispatchEvent(new window.CustomEvent("stoch-storage-ready"));
    }
  }

  function hasIdb() {
    return typeof window !== "undefined" && !!window.indexedDB;
  }

  function openIdb() {
    if (!hasIdb()) return Promise.resolve(null);
    if (idbPromise) return idbPromise;
    idbPromise = new Promise(function (resolve) {
      try {
        var req = window.indexedDB.open(IDB_NAME, 1);
        req.onupgradeneeded = function () {
          var db = req.result;
          if (!db.objectStoreNames.contains(IDB_STORE)) {
            db.createObjectStore(IDB_STORE);
          }
        };
        req.onsuccess = function () { resolve(req.result); };
        req.onerror = function () { resolve(null); };
      } catch (e) { resolve(null); }
    });
    return idbPromise;
  }

  function idbGetRaw(key) {
    return openIdb().then(function (db) {
      if (!db) return null;
      return new Promise(function (resolve) {
        try {
          var tx = db.transaction(IDB_STORE, "readonly");
          var req = tx.objectStore(IDB_STORE).get(key);
          req.onsuccess = function () { resolve(typeof req.result === "string" ? req.result : null); };
          req.onerror = function () { resolve(null); };
        } catch (e) { resolve(null); }
      });
    });
  }

  function idbPutRaw(key, raw) {
    return openIdb().then(function (db) {
      if (!db) return false;
      return new Promise(function (resolve) {
        try {
          var tx = db.transaction(IDB_STORE, "readwrite");
          tx.objectStore(IDB_STORE).put(raw, key);
          tx.oncomplete = function () { resolve(true); };
          tx.onerror = function () { resolve(false); };
        } catch (e) { resolve(false); }
      });
    });
  }

  function idbHydrate() {
    if (!hasIdb()) {
      markStorageHydrated(false);
      return;
    }
    openIdb().then(function (db) {
      if (!db) {
        markStorageHydrated(false);
        return;
      }
      try {
        var tx = db.transaction(IDB_STORE, "readonly");
        var store = tx.objectStore(IDB_STORE);
        if (typeof store.openCursor !== "function") {
          markStorageHydrated(false);
          return;
        }
        var changed = false;
        var idbVals = Object.create(null);
        var curReq = store.openCursor();
        curReq.onsuccess = function (ev) {
          var cur = ev && ev.target ? ev.target.result : curReq.result;
          if (cur) {
            if (typeof cur.key === "string" && typeof cur.value === "string") idbVals[cur.key] = cur.value;
            cur.continue();
            return;
          }
          var lsTs = readTsMap();
          var idbTs = readTsMap(idbVals[TS_KEY]);
          memTs = mergeTsMaps(memTs, mergeTsMaps(lsTs, idbTs));
          var tsChanged = false;
          for (var k in idbVals) {
            if (!Object.prototype.hasOwnProperty.call(idbVals, k) || k === TS_KEY || dirtyKeys[k]) continue;
            var lsRaw = null;
            try { lsRaw = window.localStorage ? window.localStorage.getItem(k) : null; } catch (e) {}
            if (typeof lsRaw === "string" && (lsTs[k] || 0) > (idbTs[k] || 0)) {
              memStore[k] = lsRaw;
              idbPutRaw(k, lsRaw);
              memTs[k] = lsTs[k];
              idbTs[k] = lsTs[k];
              tsChanged = true;
            } else if (memStore[k] !== idbVals[k]) {
              memStore[k] = idbVals[k];
              changed = true;
            }
          }
          // Migrate existing localStorage stoch-* keys not yet in IndexedDB.
          try {
            if (window.localStorage && typeof window.localStorage.length === "number") {
              for (var i = 0; i < window.localStorage.length; i++) {
                var lk = window.localStorage.key(i);
                if (lk && lk.indexOf("stoch") === 0 && lk !== TS_KEY && !dirtyKeys[lk] && idbVals[lk] === undefined) {
                  var lsVal = window.localStorage.getItem(lk);
                  if (typeof lsVal === "string") {
                    memStore[lk] = lsVal;
                    idbPutRaw(lk, lsVal);
                  }
                }
              }
            }
          } catch (e) {}
          if (tsChanged) idbPutRaw(TS_KEY, JSON.stringify(idbTs));
          markStorageHydrated(changed);
        };
        curReq.onerror = function () { markStorageHydrated(false); };
      } catch (e) { markStorageHydrated(false); }
    });
  }

  function readJson(key, fb) {
    try {
      var r = typeof memStore[key] === "string" ? memStore[key] : null;
      if (r === null && window.localStorage) {
        r = window.localStorage.getItem(key);
        if (typeof r === "string") memStore[key] = r;
      }
      var p = r ? JSON.parse(r) : fb;
      return (p !== null && p !== undefined) ? p : fb;
    } catch (e) { return fb; }
  }

  function writeJson(key, val) {
    try {
      var raw = JSON.stringify(val);
      dirtyKeys[key] = true;
      memStore[key] = raw;
      bumpTs(key);
      var useIdb = hasIdb();
      if (useIdb) {
        var putP = idbPutRaw(key, raw);
        if (raw.length > LS_MIRROR_LIMIT) {
          putP.then(function (ok) {
            if (ok && window.localStorage) {
              try { window.localStorage.removeItem(key); } catch (e) {}
            }
          });
        } else if (window.localStorage) {
          try { window.localStorage.setItem(key, raw); } catch (e) {}
        }
      } else if (window.localStorage) {
        try { window.localStorage.setItem(key, raw); } catch (e) {}
      }
    } catch (e) {}
  }

  function readJsonAsync(key, fb) {
    if (dirtyKeys[key] && typeof memStore[key] === "string") {
      try {
        var dp = JSON.parse(memStore[key]);
        return Promise.resolve((dp !== null && dp !== undefined) ? dp : fb);
      } catch (e) { return Promise.resolve(fb); }
    }
    return Promise.all([idbGetRaw(key), idbGetRaw(TS_KEY)]).then(function (res) {
      var raw = res[0];
      var idbTs = readTsMap(res[1]);
      var lsTs = readTsMap();
      memTs = mergeTsMaps(memTs, mergeTsMaps(lsTs, idbTs));
      var lsRaw = null;
      try { lsRaw = window.localStorage ? window.localStorage.getItem(key) : null; } catch (e) {}
      if (typeof lsRaw === "string" && ((lsTs[key] || 0) > (idbTs[key] || 0) || typeof raw !== "string")) {
        memStore[key] = lsRaw;
        if (hasIdb() && (lsTs[key] || 0) > (idbTs[key] || 0)) idbPutRaw(key, lsRaw);
        try {
          var lp = JSON.parse(lsRaw);
          return (lp !== null && lp !== undefined) ? lp : fb;
        } catch (e) { return fb; }
      }
      if (typeof raw === "string") {
        memStore[key] = raw;
        try {
          var p = JSON.parse(raw);
          return (p !== null && p !== undefined) ? p : fb;
        } catch (e) { return fb; }
      }
      return readJson(key, fb);
    });
  }

  function writeJsonAsync(key, val) {
    try {
      var raw = JSON.stringify(val);
      dirtyKeys[key] = true;
      memStore[key] = raw;
      bumpTs(key);
      var useIdb = hasIdb();
      if (!useIdb) {
        if (window.localStorage) {
          try { window.localStorage.setItem(key, raw); } catch (e) {}
        }
        return Promise.resolve(true);
      }
      if (raw.length <= LS_MIRROR_LIMIT && window.localStorage) {
        try { window.localStorage.setItem(key, raw); } catch (e) {}
      }
      return idbPutRaw(key, raw).then(function (ok) {
        if (ok && raw.length > LS_MIRROR_LIMIT && window.localStorage) {
          try { window.localStorage.removeItem(key); } catch (e) {}
        }
        return ok;
      });
    } catch (e) {
      return Promise.resolve(false);
    }
  }

  function storageBackend() {
    return hasIdb() ? "indexeddb" : "localstorage";
  }

  function bytesToHex(buf) {
    return Array.from(new Uint8Array(buf)).map(function (b) { return b.toString(16).padStart(2, "0"); }).join("");
  }

  function createTabbedModal(opts) {
    var mdl = createModal(opts), body = mdl.body;
    body.innerHTML = "";
    var tabsEl = makeEl("div", opts.tabsCls || "stoch-tabs", { role: "tablist" });
    var panels = {}, tabBtns = {}, defs = opts.tabs || [];
    var activeId = opts.initialTab || (defs[0] && defs[0][0]);
    var pfx = opts.tabIdPrefix || opts.id;
    var arrowNav = opts.arrowNav !== false;
    function activate(id, moveFocus) {
      defs.forEach(function (d) {
        var on = d[0] === id;
        tabBtns[d[0]].setAttribute("aria-selected", on ? "true" : "false");
        if (arrowNav) tabBtns[d[0]].tabIndex = on ? 0 : -1;
        panels[d[0]].hidden = !on;
      });
      if (moveFocus && tabBtns[id]) tabBtns[id].focus();
      if (tabBtns[id] && typeof tabBtns[id].scrollIntoView === "function") {
        try { tabBtns[id].scrollIntoView({ block: "nearest", inline: "nearest" }); } catch (_) {}
      }
      if (body && typeof body.scrollTop === "number") body.scrollTop = 0;
      if (typeof opts.onActivate === "function") opts.onActivate(id);
    }
    defs.forEach(function (d) {
      var id = d[0], on = id === activeId;
      var btnAttrs = { type: "button", role: "tab", "aria-selected": on ? "true" : "false" };
      var panelAttrs = null;
      if (pfx) {
        btnAttrs.id = pfx + "-tab-" + id;
        btnAttrs["aria-controls"] = pfx + "-panel-" + id;
        if (arrowNav) btnAttrs.tabindex = on ? "0" : "-1";
        panelAttrs = { id: pfx + "-panel-" + id, role: "tabpanel", "aria-labelledby": btnAttrs.id, tabindex: "0" };
      }
      var b = makeEl("button", opts.tabCls || "stoch-tab", btnAttrs, d[1]);
      var p = makeEl(opts.panelTag || "div", opts.panelCls || "stoch-panel", panelAttrs);
      p.hidden = !on;
      b.addEventListener("click", function () { activate(id, arrowNav); });
      tabBtns[id] = b; panels[id] = p; tabsEl.appendChild(b);
    });
    if (arrowNav) {
      tabsEl.addEventListener("keydown", function (event) {
        var idx = -1;
        for (var i = 0; i < defs.length; i++) {
          if (tabBtns[defs[i][0]] === document.activeElement) { idx = i; break; }
        }
        if (idx < 0) idx = 0;
        var rtl = document.documentElement.dir === "rtl";
        var nextIdx = null;
        if (event.key === "ArrowRight") nextIdx = idx + (rtl ? -1 : 1);
        else if (event.key === "ArrowLeft") nextIdx = idx + (rtl ? 1 : -1);
        else if (event.key === "Home") nextIdx = 0;
        else if (event.key === "End") nextIdx = defs.length - 1;
        if (nextIdx === null) return;
        event.preventDefault();
        event.stopPropagation();
        var wrapped = ((nextIdx % defs.length) + defs.length) % defs.length;
        activate(defs[wrapped][0], true);
      });
    }
    if (opts.tabsOutsideBody !== false) {
      if (typeof mdl.el.querySelectorAll === "function") {
        var oldTabs = mdl.el.querySelectorAll(".stoch-tabs, [role='tablist']");
        for (var ti = 0; ti < oldTabs.length; ti++) {
          if (oldTabs[ti].parentNode === mdl.el) mdl.el.removeChild(oldTabs[ti]);
        }
      }
      mdl.el.insertBefore(tabsEl, body);
    } else body.appendChild(tabsEl);
    defs.forEach(function (d) { body.appendChild(panels[d[0]]); });
    return { mdl: mdl, tabs: tabsEl, panels: panels, tabBtns: tabBtns, activate: activate };
  }

  function createPopover(ariaLabel) {
    var pop = null, anchor = null, hasNativePop = typeof HTMLElement !== "undefined" && Object.prototype.hasOwnProperty.call(HTMLElement.prototype, "popover");
    function restoreFocus() {
      var tgt = anchor;
      anchor = null;
      if (tgt && document.contains(tgt) && typeof tgt.focus === "function") tgt.focus();
    }
    function close() {
      if (!pop) return;
      if (hasNativePop && typeof pop.hidePopover === "function") {
        try { if (pop.matches && pop.matches(":popover-open")) pop.hidePopover(); } catch (e) {}
      }
      pop.hidden = true;
      restoreFocus();
    }
    function open(anchorEl, fillFn, maxW, estH) {
      anchor = anchorEl;
      if (!pop) {
        var popAttrs = { role: "dialog", "aria-label": ariaLabel || mt("detailsAria", "Details") };
        if (hasNativePop) popAttrs.popover = "auto";
        pop = makeEl("div", "stoch-prov-pop", popAttrs);
        document.body.appendChild(pop);
        if (hasNativePop) {
          pop.addEventListener("toggle", function (ev) {
            if (ev && ev.newState === "closed" && (!pop.matches || !pop.matches(":popover-open"))) { pop.hidden = true; restoreFocus(); }
          });
        } else {
          document.addEventListener("pointerdown", function (e) {
            if (pop && !pop.hidden && !pop.contains(e.target) && e.target !== anchor && !(anchor && anchor.contains(e.target))) close();
          }, true);
          document.addEventListener("keydown", function (e) {
            if (e.key === "Escape" && pop && !pop.hidden) { e.preventDefault(); e.stopPropagation(); close(); }
          }, true);
        }
      }
      pop.innerHTML = "";
      fillFn(pop, close);
      pop.hidden = false;
      var r = anchorEl.getBoundingClientRect(), vw = window.innerWidth, vh = window.innerHeight;
      pop.style.left = Math.max(8, Math.min(vw - (maxW || 370), Math.round(r.left))) + "px";
      pop.style.top = (r.bottom + (estH || 240) < vh ? Math.round(r.bottom + 8) : Math.max(60, Math.round(r.top - (estH || 220)))) + "px";
      if (hasNativePop && typeof pop.showPopover === "function") {
        pop.style.position = "fixed";
        pop.style.margin = "0";
        try { if (!pop.matches || !pop.matches(":popover-open")) pop.showPopover(); } catch (e) {}
      }
      var focusTgt = pop.querySelector("button, a[href], input, select, textarea, [tabindex]:not([tabindex='-1'])");
      if (focusTgt && typeof focusTgt.focus === "function") focusTgt.focus();
      else { pop.tabIndex = -1; if (typeof pop.focus === "function") pop.focus(); }
      return pop;
    }
    return { open: open, close: close };
  }

  function createInlineNoteEditor(card, opts) {
    var box = card.querySelector(".stoch-bm-note-edit");
    if (box) {
      box.hidden = !box.hidden;
      if (!box.hidden) {
        var curInp = box.querySelector("input");
        if (curInp && typeof curInp.focus === "function") curInp.focus();
      }
      return;
    }
    box = makeEl("div", "stoch-bm-note-edit");
    var inp = makeEl("input", "stoch-bm-note-input", { type: "text", value: opts.value || "", placeholder: opts.placeholder || "" });
    var sv = makeEl("button", "stoch-bm-mini-btn", { type: "button" }, opts.saveLabel || "✓");
    sv.addEventListener("click", function () { opts.onSave(inp.value.trim(), box); });
    inp.addEventListener("keydown", function (ev) {
      if (ev.key === "Enter") { ev.preventDefault(); ev.stopPropagation(); opts.onSave(inp.value.trim(), box); }
      else if (ev.key === "Escape") { ev.preventDefault(); ev.stopPropagation(); box.hidden = true; }
    });
    box.appendChild(inp); box.appendChild(sv); card.appendChild(box); inp.focus();
  }

  function injectBookmarksButton() {
    if (typeof document === "undefined" || document.getElementById("stoch-bookmarks-toggle")) return;
    var bottom = ensureBottomBar();
    if (!bottom) return;
    var rightButtons = bottom.right;
    var bmLabel = isTouchUI() ? mt("bookmarks", "Bookmarks") : (mt("bookmarks", "Bookmarks") + " (B)");
    var btn = makeEl("button", "icon-button stoch-bookmarks-toggle", {
      id: "stoch-bookmarks-toggle",
      type: "button",
      title: bmLabel,
      "aria-label": mt("bookmarks", "Bookmarks")
    });
    btn.innerHTML =
      '<span class="fa-svg">' +
      '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" aria-hidden="true" focusable="false">' +
      '<path d="M6.5 4.25h11a1.25 1.25 0 0 1 1.25 1.25v14.75l-6.75-4.1-6.75 4.1V5.5a1.25 1.25 0 0 1 1.25-1.25z" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/>' +
      "</svg>" +
      "</span>";
    btn.appendChild(makeEl("span", "stoch-bm-badge", { hidden: "hidden" }, "0"));
    btn.addEventListener("click", function () { openFeature("quote-bookmarks", "toggleBookmarks", btn); });
    var anchor = rightButtons.querySelector(".stoch-repo-link, a[href*='github.com']") || null;
    rightButtons.insertBefore(btn, anchor);
  }

  function injectToolsMenu() {
    if (typeof document === "undefined" || document.getElementById("stoch-tools-toggle")) return;
    var rightButtons = document.querySelector("#mdbook-menu-bar .right-buttons");
    if (!rightButtons) return;
    var toggle = makeEl("button", "icon-button stoch-tools-toggle stoch-bar-overflow-item", {
      id: "stoch-tools-toggle", type: "button", title: mt("toolsTitle", "Instruments & Studio"),
      "aria-label": mt("toolsTitle", "Instruments & Studio"), "aria-haspopup": "true", "aria-expanded": "false", "aria-controls": "stoch-tools-list"
    });
    toggle.innerHTML =
      '<span class="fa-svg">' +
      '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" aria-hidden="true" focusable="false">' +
      '<rect x="4" y="4" width="6.5" height="6.5" rx="1.4" fill="none" stroke="currentColor" stroke-width="1.8"/>' +
      '<rect x="13.5" y="4" width="6.5" height="6.5" rx="1.4" fill="none" stroke="currentColor" stroke-width="1.8"/>' +
      '<rect x="4" y="13.5" width="6.5" height="6.5" rx="1.4" fill="none" stroke="currentColor" stroke-width="1.8"/>' +
      '<circle cx="16.75" cy="16.75" r="3.25" fill="none" stroke="currentColor" stroke-width="1.8"/>' +
      "</svg>" +
      "</span>";
    var list = makeEl("ul", "theme-popup stoch-more-popup stoch-tools-popup", { id: "stoch-tools-list", role: "menu" });
    var anchor = document.getElementById("stoch-more-toggle") || null;
    rightButtons.insertBefore(toggle, anchor);
    var bodyHost = document.getElementById("mdbook-body-container") || document.body;
    if (bodyHost) bodyHost.appendChild(list);
    else rightButtons.insertBefore(list, anchor);

    function populate() {
      list.innerHTML = "";
      var touch = isTouchUI();
      [
        ["⌘", "cmdPalette", "scholar-tools", "openCommandPalette", touch ? null : "⌘K"],
        ["◈", "atlasTitle", "atlas", "openAtlas", touch ? null : "G"],
        ["⚙", "wasmTitle", "wasm-lab", "openWasmLab", "WASM"],
        ["♞", "wargameTitle", "wargame", "openWargame", "8"],
        ["⚖", "autopsyTitle", "anagnorisis", "openAnagnorisis", "SHA"],
        ["§", "provTitle", "provenance", "openProofs", "Lean"],
        ["⇄", "parallelTitle", "scholar-tools", "openParallel", "12"],
        ["🔊", "voiceTitle", "scholar-tools", "openVoice", "TTS"]
      ].forEach(function (sp) {
        var li = makeEl("li", null, { role: "none" });
        var btn = makeEl("button", "theme stoch-more-item", { type: "button", role: "menuitem", "data-mod": sp[2], "data-fn": sp[3] });
        btn.appendChild(makeEl("span", "stoch-more-icon", { "aria-hidden": "true" }, sp[0]));
        btn.appendChild(makeEl("span", "stoch-more-label", null, mt(sp[1], sp[1])));
        btn.appendChild(makeEl("span", "stoch-more-badge", null, sp[4]));
        li.appendChild(btn); list.appendChild(li);
      });
    }
    populate();
    wireActionMenu(toggle, list, ".stoch-more-item", populate, null, {
      onOptionClick: function (opt, ev) {
        ev.preventDefault(); ev.stopPropagation();
        hideMenu(list); toggle.setAttribute("aria-expanded", "false");
        openFeature(opt.getAttribute("data-mod"), opt.getAttribute("data-fn"), toggle);
        return true;
      }
    });
  }

  function autoloadModules() {
    loadModule("i18n").then(function () {
      var tToggle = document.getElementById("mdbook-theme-toggle");
      var tList = document.getElementById("mdbook-theme-list");
      if (tToggle && tList) {
        localizeSpectrumPopover(tToggle, tList);
        syncSpectrumUI(tList);
      }
      [
        ["stoch-pdf-download", "pdfTitle", "Download PDF editions"],
        ["stoch-lang-toggle", "languageTitle", "Switch language"],
        ["stoch-font-toggle", "readingStudioTitle", "Reading & accessibility studio"],
        ["stoch-outline-toggle", "outlineTitle", "On this page"],
        ["stoch-help-toggle", isTouchUI() ? "helpTitleTouch" : "helpTitle", isTouchUI() ? "Guide, controls & gestures" : "Guide, controls & shortcuts (?)"],
        ["stoch-more-toggle", "moreTitle", "More tools"]
      ].forEach(function (sp) {
        var el = document.getElementById(sp[0]);
        if (el) { var lbl = mt(sp[1], sp[2]); el.title = lbl; el.setAttribute("aria-label", lbl); }
      });
      var barTitle = document.getElementById("stoch-bar-title");
      if (barTitle) barTitle.setAttribute("aria-label", mt("scrollToTop", "Scroll to top"));
      var bt = document.getElementById("stoch-bookmarks-toggle");
      if (bt) { bt.title = isTouchUI() ? mt("bookmarks", "Bookmarks") : (mt("bookmarks", "Bookmarks") + " (B)"); bt.setAttribute("aria-label", mt("bookmarks", "Bookmarks")); }
      var tt = document.getElementById("stoch-tools-toggle");
      if (tt) { tt.title = mt("toolsTitle", "Instruments & Studio"); tt.setAttribute("aria-label", mt("toolsTitle", "Instruments & Studio")); }
      var ct = document.getElementById("stoch-cmd-toggle");
      if (ct) {
        var clbl = isTouchUI() ? mt("cmdPalette", "Command Palette") : (mt("cmdPalette", "Command Palette") + " (Cmd/Ctrl+K)");
        ct.title = clbl;
        ct.setAttribute("aria-label", clbl);
        var ckbd = ct.querySelector(".stoch-cmd-keycap");
        if (ckbd) {
          var isMac = typeof navigator !== "undefined" && /Mac|iPhone|iPad|iPod/i.test(navigator.platform || navigator.userAgent || "");
          ckbd.textContent = isTouchUI() ? "⌘" : (isMac ? "⌘K" : "Ctrl+K");
        }
      }
      var bb = document.getElementById("stoch-bottom-bar");
      if (bb) bb.setAttribute("aria-label", mt("bottomBarAria", "Chapter tools and navigation"));
      var fe = document.getElementById("stoch-focus-exit");
      if (fe) updateFocusExitLabel(fe);
      var skipLink = document.getElementById("stoch-skip-link");
      if (skipLink) skipLink.textContent = mt("skipToMain", "Skip to main content");
      var existingMm = document.querySelector(".stoch-circuit-minimap");
      if (existingMm && existingMm.parentNode) {
        var mmRoot = existingMm.closest("main") || document;
        existingMm.parentNode.removeChild(existingMm);
        injectCircuitMinimap(mmRoot);
      }
      loadModule("quote-bookmarks");
      loadModule("scholar-tools");
      loadModule("provenance");
    }).catch(function () {});
  }

  if (typeof window !== "undefined") {
    window.__stochShell = {
      langs: PDF_EDITIONS.map(function (e) { return [e.code, e.label]; }),
      getSiteRoot: getSiteRoot,
      getCurrentLang: getCurrentLang,
      getCurrentPageFile: getCurrentPageFile,
      getChapterNum: getChapterNum,
      mt: mt,
      makeEl: makeEl,
      svgEl: svgEl,
      makeSegRow: makeSegRow,
      makeFileButton: makeFileButton,
      dlBlob: dlBlob,
      readCssTokens: readCssTokens,
      onThemeChange: onThemeChange,
      announceStatus: announceStatus,
      closeAllMenus: closeAllMenus,
      extractRenderedText: extractRenderedText,
      normalizeMathText: normalizeMathText,
      isAnyDialogOpen: isAnyDialogOpen,
      isEditableTarget: isEditableTarget,
      isTouchUI: isTouchUI,
      classifyTouchGesture: classifyTouchGesture,
      enhancePedagogicalCallouts: enhancePedagogicalCallouts,
      enhanceHomeSemanticColors: enhanceHomeSemanticColors,
      createModal: createModal,
      createTabbedModal: createTabbedModal,
      createPopover: createPopover,
      createInlineNoteEditor: createInlineNoteEditor,
      chapterHref: chapterHref,
      readJson: readJson,
      writeJson: writeJson,
      readJsonAsync: readJsonAsync,
      writeJsonAsync: writeJsonAsync,
      storageBackend: storageBackend,
      bytesToHex: bytesToHex,
      copyText: copyText,
      loadModule: loadModule,
      fetchJson: fetchJson,
      typesetMath: typesetMath,
      setFocusModeActive: setFocusModeActive,
      setRulersVisible: setRulersVisible,
      openFeature: openFeature,
      onStorageReady: function (cb) {
        if (storageHydrated) { try { cb(); } catch (e) {} }
        else storageReadyCallbacks.push(cb);
      },
      _studio: {
        SCALES: STUDIO_SCALES,
        DEFAULTS: STUDIO_DEFAULTS,
        KEYS: { scale: SCALE_KEY, leading: LEADING_KEY, align: ALIGN_KEY, focus: FOCUS_KEY, rulers: RULERS_KEY, contrast: CONTRAST_KEY },
        readOption: readStudioOption,
        writeOption: writeStudioOption,
        readState: readReadingStudioState,
        applyState: applyReadingStudioState,
        syncFocusSidebar: syncFocusSidebar,
        wirePopoverMenu: wirePopoverMenu
      },
      _pwa: { state: pwaState },
      registerFeature: function (name, api) { stochFeatures[name] = api; },
      onMathReady: function (cb) {
        if (mathTypesetDone) { try { cb(); } catch (e) {} }
        else mathReadyCallbacks.push(cb);
      },
      getMathItems: function () {
        var d = window.MathJax && window.MathJax.startup && window.MathJax.startup.document;
        return d && d.math ? Array.from(d.math) : [];
      }
    };
  }

  // Paint with saved reading studio settings before controls are wired up.
  idbHydrate();
  document.documentElement.classList.add("stoch-help-ready");
  applyReadingStudioState(readReadingStudioState());
  rewritePwaLinks();
  injectPdfDownloadButton();

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", prepareDocumentForMathAndTables);
  } else {
    prepareDocumentForMathAndTables();
  }

  // Safety fallback: dismiss loader under any condition within 1.2s so content is never blocked
  setTimeout(dismissPageLoader, 1200);
  if (typeof window !== "undefined") {
    window.addEventListener("load", dismissPageLoader);
  }

  function scheduleIdle(fn, timeoutMs, fallbackMs) {
    if (typeof window !== "undefined" && typeof window.requestIdleCallback === "function") {
      window.requestIdleCallback(fn, timeoutMs ? { timeout: timeoutMs } : undefined);
    } else {
      setTimeout(fn, fallbackMs || 0);
    }
  }

  function textHasMathDelimiters(text) {
    if (!text) return false;
    if (text.indexOf("$") === -1 && text.indexOf("\\") === -1) return false;
    var inInline = false;
    var inDisplay = false;
    var inParen = false;
    var inBracket = false;
    for (var i = 0, n = text.length; i < n; i++) {
      var ch = text.charAt(i);
      if (ch === "\\" && i + 1 < n) {
        var nx = text.charAt(i + 1);
        if (nx === "(") { inParen = true; i += 1; continue; }
        if (nx === ")" && inParen) return true;
        if (nx === "[") { inBracket = true; i += 1; continue; }
        if (nx === "]" && inBracket) return true;
        i += 1;
        continue;
      }
      if (ch === "$") {
        if (i + 1 < n && text.charAt(i + 1) === "$") {
          if (inDisplay) return true;
          inDisplay = true;
          i += 1;
        } else {
          if (inInline) return true;
          inInline = true;
        }
      }
    }
    return false;
  }

  function hasMathDelimiters(container) {
    if (!container) return false;
    var rawText = container.textContent || "";
    if (rawText.indexOf("$") === -1 && rawText.indexOf("\\") === -1) return false;
    if (typeof document.createTreeWalker !== "function" || typeof NodeFilter === "undefined") {
      return textHasMathDelimiters(rawText);
    }
    var walker = document.createTreeWalker(container, NodeFilter.SHOW_TEXT, {
      acceptNode: function (node) {
        var p = node.parentElement;
        if (!p) return NodeFilter.FILTER_REJECT;
        if (p.closest && p.closest("script, noscript, style, textarea, pre, code, svg")) {
          return NodeFilter.FILTER_REJECT;
        }
        return NodeFilter.FILTER_ACCEPT;
      }
    });
    var curBlock = null;
    var curChunks = [];
    while (walker.nextNode()) {
      var node = walker.currentNode;
      var v = node.nodeValue;
      if (!v) continue;
      if (textHasMathDelimiters(v)) return true;
      var p = node.parentElement;
      var blk = p && p.closest
        ? p.closest("p, li, td, th, blockquote, figcaption, h1, h2, h3, h4, h5, h6, dd, dt, summary, caption")
        : container;
      if (!blk) blk = container;
      if (blk !== curBlock) {
        if (curChunks.length > 1 && textHasMathDelimiters(curChunks.join(""))) return true;
        curBlock = blk;
        curChunks = [v];
      } else {
        curChunks.push(v);
      }
    }
    return curChunks.length > 1 && textHasMathDelimiters(curChunks.join(""));
  }

  function finishMathPass(root) {
    if (root) {
      enhanceResponsiveTables(root, true);
      enhanceResponsiveMath(root);
    }
    refreshBarTitleText();
    mathTypesetDone = true;
    for (var c = 0; c < mathReadyCallbacks.length; c++) {
      try { mathReadyCallbacks[c](); } catch (e) {}
    }
    mathReadyCallbacks = [];
  }

  function collectMathCandidates(root) {
    var raw = root.querySelectorAll(
      "p, li, td, th, blockquote, figcaption, h1, h2, h3, h4, dd, dt, summary, caption"
    );
    var candidateSet = typeof Set === "function" ? new Set() : null;
    var candidates = [];
    for (var i = 0; i < raw.length; i++) {
      var el = raw[i];
      var dominated = false;
      var p = el.parentElement;
      while (p && p !== root) {
        if (candidateSet ? candidateSet.has(p) : candidates.indexOf(p) !== -1) {
          dominated = true;
          break;
        }
        p = p.parentElement;
      }
      if (dominated) continue;
      if (hasMathDelimiters(el)) {
        candidates.push(el);
        if (candidateSet) candidateSet.add(el);
      }
    }
    return candidates;
  }

  var mathJaxLoadingPromise = null;
  var mathJaxUrgentQueue = [];
  var mathJaxNormalQueue = [];
  var mathJaxRunning = false;
  var mathJaxJobTimeoutMs = 8000;
  var resolveMathJaxReady = null;
  var pendingPageTypeset = false;
  var pageTypesetStarted = false;

  function drainMathTypesetQueue() {
    if (mathJaxRunning) return;
    var item = mathJaxUrgentQueue.length ? mathJaxUrgentQueue.shift() : mathJaxNormalQueue.shift();
    if (!item) return;
    mathJaxRunning = true;
    var settled = false;
    var hasTimers = typeof setTimeout === "function" && typeof clearTimeout === "function";
    var timer = null;
    if (hasTimers && mathJaxJobTimeoutMs > 0) {
      timer = setTimeout(function () {
        if (settled) return;
        settled = true;
        mathJaxRunning = false;
        item.reject(new Error("MathJax typeset timeout"));
        drainMathTypesetQueue();
      }, mathJaxJobTimeoutMs);
    }
    Promise.resolve()
      .then(item.fn)
      .then(
        function (val) {
          if (settled) return;
          settled = true;
          if (timer !== null) clearTimeout(timer);
          mathJaxRunning = false;
          item.resolve(val);
          drainMathTypesetQueue();
        },
        function (err) {
          if (settled) return;
          settled = true;
          if (timer !== null) clearTimeout(timer);
          mathJaxRunning = false;
          item.reject(err);
          drainMathTypesetQueue();
        }
      );
  }

  function enqueueMathTypeset(fn, urgent) {
    return new Promise(function (resolve, reject) {
      var entry = { fn: fn, resolve: resolve, reject: reject };
      if (urgent) mathJaxUrgentQueue.push(entry);
      else mathJaxNormalQueue.push(entry);
      drainMathTypesetQueue();
    });
  }

  function runPageTypesetPass() {
    var root = document.querySelector("main") || document.body;
    pageTypesetStarted = true;
    pendingPageTypeset = false;
    if (!root || !window.MathJax || typeof window.MathJax.typesetPromise !== "function") {
      finishMathPass(root);
      return Promise.resolve();
    }
    var candidates = collectMathCandidates(root);
    var sidebar = document.getElementById("mdbook-sidebar");
    var sidebarTargets = [];
    if (sidebar && sidebar !== root && !root.contains(sidebar)) {
      var sbNodes = sidebar.querySelectorAll(
        "li.part-title, a.header-in-summary, li.chapter-item > .chapter-link-wrapper > a"
      );
      for (var si = 0; si < sbNodes.length; si++) {
        if (hasMathDelimiters(sbNodes[si])) sidebarTargets.push(sbNodes[si]);
      }
    }

    if (candidates.length === 0) {
      var fallbackTargets = sidebarTargets.length ? [root].concat(sidebarTargets) : [root];
      return enqueueMathTypeset(function () {
        return window.MathJax.typesetPromise(fallbackTargets);
      }).then(function () {
        finishMathPass(root);
      }, function () {
        finishMathPass(root);
      });
    }

    // Read viewport positions in a single pass before typesetting writes.
    var cutoff = (window.innerHeight || document.documentElement.clientHeight || 900) * 1.6;
    var visible = [];
    var offscreen = [];
    for (var k = 0; k < candidates.length; k++) {
      if (candidates[k].getBoundingClientRect().top < cutoff) {
        visible.push(candidates[k]);
      } else {
        offscreen.push(candidates[k]);
      }
    }
    for (var st = 0; st < sidebarTargets.length; st++) {
      offscreen.push(sidebarTargets[st]);
    }

    var firstPass = visible.length
      ? enqueueMathTypeset(function () { return window.MathJax.typesetPromise(visible); }).then(function () {
          enhanceResponsiveMath(root);
        }, function () {})
      : Promise.resolve();

    function startOffscreen() {
      if (offscreen.length === 0) {
        finishMathPass(root);
        return;
      }
      return new Promise(function (resolve) {
        var idx = 0;
        var CHUNK = 16;
        function runNextChunk() {
          if (idx >= offscreen.length) {
            finishMathPass(root);
            resolve();
            return;
          }
          var slice = offscreen.slice(idx, idx + CHUNK);
          idx += CHUNK;
          enqueueMathTypeset(function () {
            return window.MathJax.typesetPromise(slice);
          }).then(function () {
            if (idx >= offscreen.length) {
              finishMathPass(root);
              resolve();
            } else {
              scheduleIdle(runNextChunk, 200, 0);
            }
          }, function () {
            if (idx >= offscreen.length) {
              finishMathPass(root);
              resolve();
            } else {
              scheduleIdle(runNextChunk, 200, 0);
            }
          });
        }
        scheduleIdle(runNextChunk, 200, 0);
      });
    }

    return firstPass.then(startOffscreen, startOffscreen);
  }

  function ensureMathJaxConfig() {
    if (window.MathJax && typeof window.MathJax.typesetPromise === "function") return;
    if (window.MathJax && window.MathJax.startup) return;
    window.MathJax = {
      loader: {
        paths: { mathjax: getSiteRoot() + "mathjax" },
        load: ["[tex]/unicode", "[tex]/boldsymbol"]
      },
      tex: {
        packages: { "[+]": ["unicode", "boldsymbol"] },
        inlineMath: [["$", "$"], ["\\(", "\\)"]],
        displayMath: [["$$", "$$"], ["\\[", "\\]"]],
        processEscapes: true
      },
      options: {
        skipHtmlTags: ["script", "noscript", "style", "textarea", "pre", "code", "svg"]
      },
      startup: {
        typeset: false,
        pageReady: function () {
          return domPreparedPromise
            .then(function () {
              return window.MathJax.startup.defaultPageReady();
            })
            .then(function () {
              if (resolveMathJaxReady && window.MathJax && typeof window.MathJax.typesetPromise === "function") {
                resolveMathJaxReady(window.MathJax);
              }
              var root = document.querySelector("main") || document.body;
              if (!pendingPageTypeset || !root || typeof window.MathJax.typesetPromise !== "function") {
                if (!pageTypesetStarted) finishMathPass(root);
                return;
              }
              if (!pageTypesetStarted) runPageTypesetPass();
            });
        }
      }
    };
  }

  function injectMathJaxScript(typesetPageOnReady) {
    if (typesetPageOnReady && !pageTypesetStarted) pendingPageTypeset = true;
    if (mathJaxLoadingPromise) {
      return mathJaxLoadingPromise.then(function (mj) {
        if (typesetPageOnReady && pendingPageTypeset && !pageTypesetStarted && mj && typeof mj.typesetPromise === "function") {
          runPageTypesetPass();
        }
        return mj;
      });
    }
    if (window.MathJax && typeof window.MathJax.typesetPromise === "function") {
      if (typesetPageOnReady && pendingPageTypeset && !pageTypesetStarted) {
        runPageTypesetPass();
      }
      return Promise.resolve(window.MathJax);
    }
    ensureMathJaxConfig();
    mathJaxLoadingPromise = new Promise(function (resolve) {
      var settled = false;
      function settle(val) {
        if (settled) return;
        settled = true;
        resolveMathJaxReady = null;
        if (!val || typeof val.typesetPromise !== "function") mathJaxLoadingPromise = null;
        resolve(val && typeof val.typesetPromise === "function" ? val : null);
      }
      resolveMathJaxReady = settle;
      function waitReady() {
        var mj = window.MathJax;
        if (mj && mj.startup && mj.startup.promise && typeof mj.startup.promise.then === "function") {
          mj.startup.promise.then(function () {
            settle(window.MathJax);
          }).catch(function () {
            settle(window.MathJax);
          });
        } else {
          settle(mj);
        }
      }
      // MathJax is vendored beside the theme, fonts included, so the algebra on the page does not
      // depend on a third party answering at read time. The CDN stays only as a fallback for a
      // partial deploy, where the theme directory was published without its payload.
      var s = document.createElement("script");
      s.src = getSiteRoot() + "mathjax/tex-chtml.js";
      s.async = true;
      s.onload = waitReady;
      s.onerror = function () {
        if (window.MathJax && window.MathJax.loader && window.MathJax.loader.paths) {
          window.MathJax.loader.paths.mathjax = "https://cdn.jsdelivr.net/npm/mathjax@3.2.2/es5";
        }
        var fallback = document.createElement("script");
        fallback.src = "https://cdn.jsdelivr.net/npm/mathjax@3.2.2/es5/tex-chtml.js";
        fallback.async = true;
        fallback.onload = waitReady;
        fallback.onerror = function () { settle(null); };
        document.head.appendChild(fallback);
      };
      document.head.appendChild(s);
    });
    return mathJaxLoadingPromise;
  }

  function typesetMath(elements) {
    var arr = Array.isArray(elements) ? elements : (elements ? [elements] : []);
    var list = arr.filter(function (el) { return el && el.isConnected; });
    if (!list.length) return Promise.resolve();
    return injectMathJaxScript(false).then(function (mj) {
      if (!mj || typeof mj.typesetPromise !== "function") return;
      return enqueueMathTypeset(function () {
        var active = list.filter(function (el) { return el && el.isConnected; });
        if (!active.length) return;
        if (typeof mj.typesetClear === "function") {
          try { mj.typesetClear(active); } catch (e) {}
        }
        return mj.typesetPromise(active).then(function () {
          if (typeof enhanceResponsiveMath === "function") {
            for (var i = 0; i < active.length; i++) enhanceResponsiveMath(active[i]);
          }
        }, function () {});
      }, true);
    });
  }

  function bootMathJaxIfNeeded() {
    var mathRoot = document.querySelector("main") || document.body;
    if (!hasMathDelimiters(mathRoot)) {
      finishMathPass(mathRoot);
      return;
    }
    injectMathJaxScript(true).then(function (mj) {
      if (!mj && !pageTypesetStarted) finishMathPass(mathRoot);
    });
  }

  if (domPrepared) {
    bootMathJaxIfNeeded();
  } else {
    domPreparedPromise.then(bootMathJaxIfNeeded);
  }
})();
