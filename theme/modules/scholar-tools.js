(function () {
  "use strict";
  var S = window.__stochShell;
  if (!S) return;

  var LANGS = S.langs || window.__stochLangs || [];
  var DOOR_KEY = "stoch-active-door-v1";
  var LAST_KEY = "stoch-last-read-v1";
  var eqWired = false, eqPop = null;

  function makeEqCopyBtn(label, titleKey, titleFb, getText) {
    var btn = S.makeEl("button", "stoch-eq-btn", { type: "button", title: S.mt(titleKey, titleFb) }, label);
    btn.addEventListener("click", function (e) {
      e.stopPropagation();
      S.copyText(getText()).then(function () { btn.textContent = "✓"; setTimeout(function () { btn.textContent = label; }, 1200); });
    });
    return btn;
  }

  // --- 1. Equation Inspector (`MathJax.startup.document.math`) ---
  function wireEquationInspector() {
    if (eqWired) return;
    eqWired = true;
    var items = S.getMathItems();
    if (!items || !items.length) return;
    items.forEach(function (item) {
      var root = item && item.typesetRoot;
      if (!root || !item.display || root.querySelector(".stoch-eq-tools")) return;
      root.classList.add("stoch-eq-has-tools");
      var bar = S.makeEl("span", "stoch-eq-tools");
      var texBtn = makeEqCopyBtn("TeX", "eqCopyTex", "Copy LaTeX", function () { return item.math || ""; });
      var mmlBtn = makeEqCopyBtn("MML", "eqCopyMml", "Copy MathML", function () {
        var mml = root.querySelector("mjx-assistive-mml");
        return mml ? mml.innerHTML : "";
      });
      var symBtn = S.makeEl("button", "stoch-eq-btn", { type: "button", title: S.mt("eqDecode", "Symbols") }, "Σ");
      symBtn.addEventListener("click", function (e) {
        e.stopPropagation();
        decodeEquationSymbols(symBtn, item.math || "");
      });
      bar.appendChild(texBtn); bar.appendChild(mmlBtn); bar.appendChild(symBtn);
      root.appendChild(bar);
    });
  }

  function fetchLocalizedAtlas() {
    var lang = typeof S.getCurrentLang === "function" ? S.getCurrentLang() : "en";
    var ovP = (lang && lang !== "en")
      ? S.fetchJson("atlas." + lang + ".json").catch(function () { return null; })
      : Promise.resolve(null);
    return Promise.all([S.fetchJson("atlas.json"), ovP]).then(function (pair) {
      var base = pair[0], ov = pair[1];
      if (!base || !ov || typeof ov !== "object" || Array.isArray(ov)) return base;
      var out = Object.assign({}, base);
      if (Array.isArray(base.orders) && ov.orders && typeof ov.orders === "object") {
        out.orders = base.orders.map(function (o) {
          var x = o && Object.prototype.hasOwnProperty.call(ov.orders, o.order) ? ov.orders[o.order] : null;
          if (!x || typeof x !== "object") return o;
          return Object.assign({}, o, x.name ? { name: x.name } : {}, x.regime ? { regime: x.regime } : {});
        });
      }
      if (Array.isArray(base.doors) && ov.doors && typeof ov.doors === "object") {
        out.doors = base.doors.map(function (d) {
          var t = d && Object.prototype.hasOwnProperty.call(ov.doors, d.id) ? ov.doors[d.id] : null;
          return (typeof t === "string" && t.trim()) ? Object.assign({}, d, { title: t }) : d;
        });
      }
      return out;
    });
  }

  function fetchLocalizedProv() {
    if (typeof S.loadProvenance === "function") return S.loadProvenance();
    return S.loadModule("provenance").then(function (m) {
      if (m && typeof m.loadProv === "function") return m.loadProv();
      return S.fetchJson("provenance.json");
    }).catch(function () { return S.fetchJson("provenance.json"); });
  }

  function decodeEquationSymbols(anchor, tex) {
    fetchLocalizedProv().then(function (data) {
      if (!eqPop) eqPop = S.createPopover(S.mt("eqFormulaSymbols", "Formula symbols"));
      eqPop.open(anchor, function (popEl) {
        var hits = (data.symbols || []).filter(function (sy) {
          var tk = sy.plain.split(/[,;\s]+/)[0];
          return tk && tk.length >= 1 && tex.indexOf(tk.replace(/\\./g, "")) !== -1;
        }).slice(0, 6);
        popEl.appendChild(S.makeEl("div", "stoch-prov-pop-head", null, S.mt("eqDecode", "Symbols in formula")));
        if (!hits.length) popEl.appendChild(S.makeEl("p", "stoch-bm-local-note", null, tex));
        hits.forEach(function (h) {
          var r = S.makeEl("div", "stoch-prov-ledger-row");
          r.appendChild(S.makeEl("strong", null, null, (h.sym || h.plain) + " — " + h.name));
          r.appendChild(S.makeEl("p", null, null, h.role));
          popEl.appendChild(r);
        });
        if (typeof S.typesetMath === "function") S.typesetMath([popEl]);
      }, 360, 200);
    }).catch(function () {});
  }

  // --- 2. Same-Origin 12-Language Parallel Reader ---
  var SAFE_HTML_TAGS = Object.assign(Object.create(null), {
    main: 1, article: 1, section: 1, div: 1, p: 1, span: 1, br: 1, hr: 1,
    h1: 1, h2: 1, h3: 1, h4: 1, h5: 1, h6: 1, blockquote: 1, pre: 1, code: 1,
    em: 1, strong: 1, i: 1, b: 1, u: 1, s: 1, sub: 1, sup: 1, small: 1, mark: 1,
    abbr: 1, cite: 1, q: 1, dfn: 1, kbd: 1, samp: 1, var: 1,
    ul: 1, ol: 1, li: 1, dl: 1, dt: 1, dd: 1,
    figure: 1, figcaption: 1, img: 1, a: 1,
    table: 1, thead: 1, tbody: 1, tfoot: 1, tr: 1, th: 1, td: 1, caption: 1, colgroup: 1, col: 1,
    details: 1, summary: 1,
    "mjx-container": 1, "mjx-math": 1, "mjx-assistive-mml": 1,
    math: 1, mrow: 1, mi: 1, mn: 1, mo: 1, msup: 1, msub: 1, msubsup: 1,
    mfrac: 1, msqrt: 1, mroot: 1, mtext: 1, mspace: 1, mtable: 1, mtr: 1, mtd: 1,
    mover: 1, munder: 1, munderover: 1, mpadded: 1, mphantom: 1, mfenced: 1, menclose: 1, mstyle: 1,
    svg: 1, g: 1, path: 1, circle: 1, ellipse: 1, rect: 1, line: 1, polyline: 1, polygon: 1,
    text: 1, tspan: 1, defs: 1, marker: 1, title: 1, desc: 1
  });
  var SAFE_HTML_ATTRS = Object.assign(Object.create(null), {
    "class": 1, dir: 1, lang: 1, role: 1, title: 1, alt: 1, href: 1, src: 1,
    colspan: 1, rowspan: 1, scope: 1, headers: 1, open: 1, start: 1, width: 1, height: 1,
    loading: 1, decoding: 1, target: 1, rel: 1,
    viewbox: 1, d: 1, x: 1, y: 1, x1: 1, y1: 1, x2: 1, y2: 1, cx: 1, cy: 1, r: 1, rx: 1, ry: 1,
    points: 1, fill: 1, stroke: 1, "stroke-width": 1, "stroke-dasharray": 1, "stroke-linecap": 1,
    "stroke-linejoin": 1, opacity: 1, "fill-opacity": 1, "stroke-opacity": 1, transform: 1,
    "text-anchor": 1, "dominant-baseline": 1, "font-size": 1, "font-weight": 1, "font-family": 1,
    xmlns: 1, "marker-end": 1, "marker-start": 1, "markerwidth": 1, "markerheight": 1,
    refx: 1, refy: 1, orient: 1, "preserveaspectratio": 1,
    display: 1, mathcolor: 1, mathvariant: 1, scriptlevel: 1, lspace: 1, rspace: 1, fence: 1, separator: 1, stretchy: 1
  });
  var DROP_HTML_SEL = "script, iframe, object, embed, style, template, base, meta, link, form, input, textarea, select, button, set, animate, animatetransform, animatemotion, foreignobject, use, handler, .stoch-eq-tools, .stoch-mm-atlas-btn";

  function isSafeFragmentUrl(rawVal) {
    var v = String(rawVal || "").replace(/[\u0000-\u0020]+/g, "");
    if (!v) return false;
    if (/^[\\/]{2}/.test(v)) return false;
    if (/^(?:javascript|vbscript):/i.test(v)) return false;
    if (/^data:/i.test(v)) return /^data:image\/(?:png|jpeg|jpg|gif|webp);base64,/i.test(v);
    return true;
  }

  function cleanElementAttrs(el) {
    el.removeAttribute("id");
    var attrs = Array.from(el.attributes || []);
    for (var j = 0; j < attrs.length; j++) {
      var rawName = attrs[j].name;
      var name = rawName.toLowerCase();
      if (name.indexOf("on") === 0 || name === "style" || name === "name" || name === "srcset" || name === "poster" || name === "srcdoc" || name === "action" || name === "formaction" || name === "xlink:href") {
        el.removeAttribute(rawName);
        continue;
      }
      if (!SAFE_HTML_ATTRS[name] && name.indexOf("aria-") !== 0 && name.indexOf("data-") !== 0) {
        el.removeAttribute(rawName);
        continue;
      }
      if (name === "href" || name === "src") {
        if (!isSafeFragmentUrl(attrs[j].value)) el.removeAttribute(rawName);
      } else if (name === "target" && typeof el.setAttribute === "function") {
        el.setAttribute("rel", "noopener noreferrer");
      } else if ((name === "fill" || name === "stroke" || name === "marker-end" || name === "marker-start") &&
        /url\s*\(/i.test(String(attrs[j].value || "")) &&
        !/^\s*url\(\s*#[a-z0-9_-]+\s*\)\s*$/i.test(String(attrs[j].value || ""))) {
        el.removeAttribute(rawName);
      }
    }
  }

  function sanitizeSubtree(node) {
    if (!node || !node.childNodes) return;
    var kids = Array.from(node.childNodes);
    for (var i = 0; i < kids.length; i++) {
      var child = kids[i];
      if (!child || child.nodeType !== 1) continue;
      var tag = String(child.tagName || "").toLowerCase();
      var cls = String((child.getAttribute && child.getAttribute("class")) || "");
      if (!SAFE_HTML_TAGS[tag] || tag === "template" || /\bstoch-(?:eq-tools|mm-atlas-btn)\b/.test(cls)) {
        if (typeof child.remove === "function") child.remove();
        else if (child.parentNode) child.parentNode.removeChild(child);
        continue;
      }
      cleanElementAttrs(child);
      sanitizeSubtree(child);
    }
  }

  function sanitizeHtmlFragment(rootNode) {
    if (!rootNode) return null;
    var clone = rootNode.cloneNode(true);
    if (typeof clone.querySelectorAll === "function") {
      clone.querySelectorAll(DROP_HTML_SEL).forEach(function (x) { x.remove(); });
      var all = clone.querySelectorAll("*");
      for (var i = 0; i < all.length; i++) {
        var el = all[i];
        var tag = String(el.tagName || "").toLowerCase();
        if (tag && !SAFE_HTML_TAGS[tag]) {
          cleanElementAttrs(el);
          if (typeof el.remove === "function") el.remove();
          continue;
        }
        cleanElementAttrs(el);
      }
    }
    sanitizeSubtree(clone);
    return clone;
  }

  function rebaseRelativeUrls(rootNode, baseUrl) {
    if (!rootNode || !baseUrl || typeof rootNode.querySelectorAll !== "function") return;
    var nodes = rootNode.querySelectorAll("[src], [href]");
    for (var i = 0; i < nodes.length; i++) {
      var el = nodes[i];
      ["src", "href"].forEach(function (attr) {
        if (!el.hasAttribute || !el.hasAttribute(attr)) return;
        var raw = String(el.getAttribute(attr) || "").trim();
        if (!raw || raw.charAt(0) === "#" || /^(?:https?:|mailto:|data:|javascript:|vbscript:)/i.test(raw)) return;
        try {
          var abs = new URL(raw, baseUrl);
          if (abs.origin === window.location.origin && (abs.protocol === "http:" || abs.protocol === "https:")) {
            el.setAttribute(attr, abs.href);
          }
        } catch (e) {}
      });
    }
  }

  function moveChildren(target, source) {
    target.innerHTML = "";
    if (!source) return;
    while (source.firstChild) target.appendChild(source.firstChild);
  }

  function openParallel(opener) {
    var parCtrl = null, parSeq = 0;
    var mdl = S.createModal({
      id: "stoch-parallel-dialog",
      title: S.mt("parallelTitle", "Compare Edition (12 langs)"),
      cls: "stoch-wide-modal",
      opener: opener,
      onClose: function () { if (parCtrl) { try { parCtrl.abort(); } catch (e) {} parCtrl = null; } }
    });
    var body = mdl.body; body.innerHTML = "";
    var bar = S.makeEl("div", "stoch-bm-toolbar"), curLang = S.getCurrentLang();
    var sel = S.makeEl("select", "stoch-atlas-select", { "aria-label": S.mt("parTargetLang", "Target edition language") });
    var savedPar = null;
    try { savedPar = window.sessionStorage ? window.sessionStorage.getItem("stoch-par-lang-v1") : null; } catch (e) {}
    var hasSavedPar = false;
    LANGS.forEach(function (l) {
      if (l[0] !== curLang) {
        sel.appendChild(S.makeEl("option", null, { value: l[0] }, l[1] + " (" + l[0] + ")"));
        if (l[0] === savedPar) hasSavedPar = true;
      }
    });
    if (hasSavedPar) sel.value = savedPar;
    else if (curLang !== "pt-BR") sel.value = "pt-BR";

    var syncScroll = true;
    var syncBtn = S.makeEl("button", "stoch-bm-mini-btn", { type: "button", "aria-pressed": "true" }, S.mt("parSyncScroll", "Sync scroll"));
    syncBtn.addEventListener("click", function () {
      syncScroll = !syncScroll;
      syncBtn.setAttribute("aria-pressed", syncScroll ? "true" : "false");
    });

    var grid = S.makeEl("div", "stoch-parallel-grid");
    var leftPane = S.makeEl("div", "stoch-parallel-pane");
    var rightPane = S.makeEl("div", "stoch-parallel-pane");
    var leftHead = S.makeEl("div", "stoch-parallel-pane-head");
    var curEntry = LANGS.filter(function (l) { return l[0] === curLang; })[0];
    leftHead.appendChild(S.makeEl("strong", null, null, (curEntry ? curEntry[1] : curLang) + " (" + curLang + ")"));
    var left = S.makeEl("div", "stoch-parallel-pane-body", { id: "stoch-par-left" });
    left.dir = curLang === "ar" ? "rtl" : "ltr";
    leftPane.appendChild(leftHead); leftPane.appendChild(left);

    var rightHead = S.makeEl("div", "stoch-parallel-pane-head");
    var rightTitle = S.makeEl("strong", null, null, "");
    var openEditionLink = S.makeEl("a", "stoch-bm-mini-btn", { href: "#" }, S.mt("parOpenEdition", "Open edition ↗"));
    rightHead.appendChild(rightTitle); rightHead.appendChild(openEditionLink);
    var right = S.makeEl("div", "stoch-parallel-pane-body", { id: "stoch-par-right" });
    rightPane.appendChild(rightHead); rightPane.appendChild(right);

    var curMainNow = document.querySelector("main");
    if (curMainNow) moveChildren(left, sanitizeHtmlFragment(curMainNow));

    var syncLock = false;
    function bindSync(src, dst) {
      src.addEventListener("scroll", function () {
        if (!syncScroll || syncLock) return;
        var maxSrc = src.scrollHeight - src.clientHeight;
        var maxDst = dst.scrollHeight - dst.clientHeight;
        if (maxSrc <= 0 || maxDst <= 0) return;
        syncLock = true;
        dst.scrollTop = Math.round((src.scrollTop / maxSrc) * maxDst);
        if (typeof window.requestAnimationFrame === "function") {
          window.requestAnimationFrame(function () { syncLock = false; });
        } else {
          setTimeout(function () { syncLock = false; }, 16);
        }
      }, { passive: true });
    }
    bindSync(left, right);
    bindSync(right, left);

    function loadOther() {
      var seq = ++parSeq;
      if (parCtrl) { try { parCtrl.abort(); } catch (e) {} }
      parCtrl = typeof AbortController === "function" ? new AbortController() : null;
      var tgtEntry = LANGS.filter(function (l) { return l[0] === sel.value; })[0];
      if (!tgtEntry) return;
      var target = tgtEntry[0], url = S.chapterHref(S.getCurrentPageFile(), target);
      if (/^(?:javascript|vbscript|data):/i.test(url.replace(/[\u0000-\u0020]+/g, ""))) return;
      try { if (window.sessionStorage) window.sessionStorage.setItem("stoch-par-lang-v1", target); } catch (e) {}
      rightTitle.textContent = tgtEntry[1] + " (" + target + ")";
      openEditionLink.setAttribute("href", url);
      right.dir = target === "ar" ? "rtl" : "ltr";
      right.textContent = S.mt("parLoading", "Loading {v}...", target);
      var opts = parCtrl ? { credentials: "same-origin", signal: parCtrl.signal } : { credentials: "same-origin" };
      window.fetch(url, opts)
        .then(function (r) { if (!r.ok) throw new Error(r.status); return r.text(); })
        .then(function (html) {
          if (seq !== parSeq) return;
          var doc = new DOMParser().parseFromString(html, "text/html");
          var rm = doc.querySelector("main");
          if (rm) {
            var cleanRm = sanitizeHtmlFragment(rm);
            rebaseRelativeUrls(cleanRm, new URL(url, window.location.href).href);
            moveChildren(right, cleanRm);
          } else right.textContent = S.mt("parEmpty", "Empty edition");
          var curMain = document.querySelector("main");
          if (curMain && !left.childNodes.length) moveChildren(left, sanitizeHtmlFragment(curMain));
          if (typeof S.typesetMath === "function") {
            S.typesetMath([right]).catch(function () {});
          }
        })
        .catch(function (err) {
          if (seq !== parSeq || (err && err.name === "AbortError")) return;
          right.textContent = S.mt("parUnavailable", "Translated edition unavailable locally ({v}). Full multilingual build runs on publishing.", target);
        });
    }
    sel.addEventListener("change", loadOther);
    bar.appendChild(S.makeEl("span", "stoch-bm-local-note", null, curLang + " ⇄ "));
    bar.appendChild(sel);
    bar.appendChild(syncBtn);
    grid.appendChild(leftPane); grid.appendChild(rightPane);
    body.appendChild(bar); body.appendChild(grid);
    mdl.open(opener);
    loadOther();
  }

  // --- 3. Semantic Cmd/Ctrl+K Command Palette (Tier 2 Hub) ---
  function openCommandPalette(opener) {
    var mdl = S.createModal({ id: "stoch-cmd-dialog", title: S.mt("cmdPalette", "Command Palette"), cls: "stoch-bookmarks-dialog", opener: opener });
    var body = mdl.body; body.innerHTML = "";
    var inp = S.makeEl("input", "stoch-filter-input", {
      type: "search",
      role: "combobox",
      "aria-expanded": "true",
      "aria-controls": "stoch-cmd-list",
      "aria-autocomplete": "list",
      "aria-activedescendant": "",
      placeholder: S.mt("cmdPlaceholder", "#41, S6R1, T4, @Wong, ~anagnórisis, or action...")
    });
    var statusEl = S.makeEl("div", "stoch-cmd-status", { role: "status", "aria-live": "polite", "aria-atomic": "true" });
    var list = S.makeEl("div", "stoch-bm-list", { id: "stoch-cmd-list", role: "listbox", "aria-label": S.mt("cmdPalette", "Command Palette") });
    body.appendChild(inp); body.appendChild(statusEl); body.appendChild(list);

    var atlasData = null, provData = null;
    var outlineMode = false;
    var items = [];
    var activeIdx = -1;
    fetchLocalizedAtlas().then(function (d) { atlasData = d; render(); }).catch(function () {});
    fetchLocalizedProv().then(function (d) { provData = d; render(); }).catch(function () {});

    function collectHeadings() {
      var mainEl = document.querySelector("main");
      if (!mainEl) return [];
      var hs = mainEl.querySelectorAll("h2, h3"), out = [];
      for (var i = 0; i < hs.length; i++) {
        var h = hs[i];
        if (h.hasAttribute("hidden") || h.getAttribute("aria-hidden") === "true" || h.classList.contains("stoch-sr-only")) continue;
        var txt = S.normalizeMathText(S.extractRenderedText(h)).replace(/\s+/g, " ").trim();
        if (!txt) continue;
        if (!h.id) h.id = "stoch-sec-" + (i + 1);
        out.push({ id: h.id, level: h.tagName === "H3" ? "H3" : "H2", text: txt, el: h });
      }
      return out;
    }

    var touch = Boolean(S.isTouchUI && S.isTouchUI());
    if (!touch) {
      body.appendChild(S.makeEl("div", "stoch-cmd-hints", null, S.mt("cmdHints", "↑↓ navigate · Enter open · Esc close")));
    }
    var actions = [
      [S.mt("cmdToggle", "Toggle: {v}", S.mt("focusMode", "Focus mode")) + (touch ? "" : " (F)"), function () { S.setFocusModeActive(document.documentElement.getAttribute("data-stoch-focus") !== "on"); }, null, false, "focus mode zen " + S.mt("cmdKwFocus", "")],
      [S.mt("cmdToggle", "Toggle: {v}", S.mt("marginRulers", "Margin rulers")), function () { if (S.setRulersVisible) S.setRulersVisible(document.documentElement.getAttribute("data-stoch-rulers") !== "on"); }, null, false, "rulers margin " + S.mt("cmdKwRulers", "")],
      [S.mt("outlineHeader", "On This Page"), function () { outlineMode = true; inp.value = ""; render(); inp.focus(); }, null, true, "outline toc headings sections " + S.mt("cmdKwOutline", "")],
      [S.mt("bookmarks", "Bookmarks") + (touch ? "" : " (B)"), "quote-bookmarks", "toggleBookmarks", null, "bookmarks saved quotes " + S.mt("cmdKwBookmarks", "")],
      [S.mt("atlasTitle", "35-Quotient Dual Atlas") + (touch ? "" : " (G)"), "atlas", "openAtlas", null, "atlas graph dag j73 quotient s1 s7 " + S.mt("cmdKwAtlas", "")],
      [S.mt("wasmTitle", "WASM Triad & Grammar Lab"), "wasm-lab", "openWasmLab", null, "wasm triad grammar abi sha256 " + S.mt("cmdKwWasm", "")],
      [S.mt("wargameTitle", "Strategic Wargame · 8 Arenas"), "wargame", "openWargame", null, "wargame arena bilateral ooda play " + S.mt("cmdKwWargame", "")],
      [S.mt("autopsyTitle", "Anagnórisis & Autopsy Vault"), "anagnorisis", "openAnagnorisis", null, "anagnorisis autopsy vault sha " + S.mt("cmdKwAutopsy", "")],
      [S.mt("tabRooms", "Working Rooms"), "anagnorisis", "openAnagnorisis", { tab: "rooms" }, "rooms companion " + S.mt("cmdKwRooms", "")],
      [S.mt("tabWorkbench", "Real-Indicator Workbench"), "anagnorisis", "openAnagnorisis", { tab: "workbench" }, "workbench csv probes " + S.mt("cmdKwWorkbench", "")],
      [S.mt("openCollective", "Collective Anagnórisis Room"), "anagnorisis", "openAnagnorisis", { tab: "collective" }, "collective dissent " + S.mt("cmdKwCollective", "")],
      [S.mt("provTitle", "Provenance & Lean 4 Proofs"), "provenance", "openProofs", null, "provenance lean proofs glossary ledger " + S.mt("cmdKwProv", "")],
      [S.mt("helpDialogTitle", "Stochology Reader Guide") + (touch ? "" : " (?)"), "help-dialog", "toggle", null, "help guide shortcuts " + S.mt("cmdKwHelp", "")],
      [S.mt("parallelTitle", "Compare Edition (12 langs)"), function () { openParallel(opener); }, null, false, "parallel compare 12 languages edition " + S.mt("cmdKwParallel", "")],
      [S.mt("voiceTitle", "Listen to Chapter"), openVoice, null, false, "voice tts listen speech audio " + S.mt("cmdKwVoice", "")]
    ];

    function setActive(idx) {
      if (!items.length) {
        activeIdx = -1;
        inp.setAttribute("aria-activedescendant", "");
        return;
      }
      activeIdx = ((idx % items.length) + items.length) % items.length;
      for (var i = 0; i < items.length; i++) {
        var on = i === activeIdx;
        items[i].classList.toggle("is-active", on);
        items[i].setAttribute("aria-selected", on ? "true" : "false");
      }
      var cur = items[activeIdx];
      inp.setAttribute("aria-activedescendant", cur.id);
      if (typeof cur.scrollIntoView === "function") cur.scrollIntoView({ block: "nearest" });
    }

    function addHit(badge, title, sub, onPick, href, external) {
      var idx = items.length;
      var attrs = {
        id: "stoch-cmd-opt-" + idx,
        role: "option",
        "aria-selected": "false",
        tabindex: "-1"
      };
      if (href) {
        attrs.href = href;
        if (external) {
          attrs.target = "_blank";
          attrs.rel = "noopener noreferrer";
        }
      } else {
        attrs.type = "button";
      }
      var el = S.makeEl(href ? "a" : "button", "stoch-cmd-item", attrs);
      el.appendChild(S.makeEl("span", "stoch-bm-type", null, badge));
      var mid = S.makeEl("div", "stoch-cmd-mid");
      mid.appendChild(S.makeEl("strong", null, null, title));
      if (sub) mid.appendChild(S.makeEl("span", "stoch-bm-local-note", null, sub));
      el.appendChild(mid);
      el.addEventListener("mouseenter", function () { setActive(idx); });
      if (onPick) el.addEventListener("click", onPick);
      else el.addEventListener("click", function () { mdl.close(); });
      items.push(el);
      list.appendChild(el);
    }

    function finishRender() {
      statusEl.textContent = S.mt("cmdResults", "{v} results", items.length);
      if (!items.length) {
        setActive(-1);
        list.appendChild(S.makeEl("p", "stoch-bm-empty", null, S.mt("cmdEmpty", "No matching chapters, quotients, sources, or tools.")));
      } else {
        setActive(0);
      }
    }

    function render() {
      var q = (inp.value || "").trim(), ql = q.toLowerCase();
      list.innerHTML = "";
      items = [];
      activeIdx = -1;

      if (outlineMode) {
        addHit(S.mt("cmdBack", "Back"), S.mt("cmdPalette", "Command Palette"), S.mt("cmdBackSub", "Return to all commands & search"), function () {
          outlineMode = false; inp.value = ""; render(); inp.focus();
        });
        collectHeadings().filter(function (h) { return !ql || h.text.toLowerCase().indexOf(ql) !== -1; }).forEach(function (h) {
          addHit(h.level, h.text, "", function (ev) {
            ev.preventDefault();
            mdl.close();
            var reduced = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
            h.el.scrollIntoView({ behavior: reduced ? "auto" : "smooth", block: "start" });
            if (window.history && typeof window.history.replaceState === "function") {
              try { window.history.replaceState(null, "", "#" + h.id); } catch (e) {}
            }
          }, "#" + h.id);
        });
        finishRender();
        return;
      }

      if (q.charAt(0) === "@" && provData) {
        var sq = ql.slice(1);
        Object.keys(provData.sources).filter(function (k) { return !sq || k.indexOf(sq) !== -1; }).slice(0, 12).forEach(function (k) {
          var s = provData.sources[k];
          addHit(S.mt("cmdBadgeSource", "Source"), s.author + " (" + s.year + ")", s.entry.slice(0, 110) + "…", function () {
            mdl.close(); S.openFeature("provenance", "openProofs", opener, { tab: "gloss", scope: "sources", query: s.author });
          });
        });
        finishRender();
        return;
      }

      if (q.charAt(0) === "~" && provData) {
        var gq = ql.slice(1);
        provData.glossary.filter(function (g) { return !gq || g.term.toLowerCase().indexOf(gq) !== -1; }).slice(0, 12).forEach(function (g) {
          addHit(S.mt("cmdBadgeTerm", "Term"), g.term, g.def.slice(0, 110) + "…", function () {
            mdl.close(); S.openFeature("provenance", "openProofs", opener, { tab: "gloss", scope: "gloss", query: g.term });
          });
        });
        finishRender();
        return;
      }

      if (atlasData && q) {
        var qCompact = ql.replace(/\s+/g, "");
        var isQuotientOrSite = /^s[1-7](?:r[1-5])?$|^r[1-5]$|^t[1-7]\*?$|^\(/i.test(qCompact);
        var orderHits = atlasData.orders.filter(function (o) {
          if (o.order.toLowerCase().indexOf(ql) !== -1) return true;
          if (o.stratum.toLowerCase() === ql) return true;
          if (o.regime && o.regime.toLowerCase().indexOf(ql) !== -1) return true;
          if ((o.primary && o.primary.toLowerCase() === ql.replace(/\*$/, "")) || o.triple.join(",").toLowerCase().indexOf(ql) !== -1) return true;
          if (("(" + o.sig.join(",") + ")").indexOf(qCompact) !== -1) return true;
          if (o.sigs && o.sigs.some(function (sg) { return ("(" + sg.join(",") + ")").indexOf(qCompact) !== -1; })) return true;
          return (q.length >= 2 || isQuotientOrSite) && o.name.toLowerCase().indexOf(ql) !== -1;
        });
        orderHits.sort(function (a, b) {
          var ae = a.order.toLowerCase() === ql ? 0 : (a.order.toLowerCase().indexOf(ql) === 0 ? 1 : 2);
          var be = b.order.toLowerCase() === ql ? 0 : (b.order.toLowerCase().indexOf(ql) === 0 ? 1 : 2);
          return ae - be || a.ch - b.ch;
        });
        orderHits.slice(0, 8).forEach(function (o) {
          addHit(o.order, S.mt("atlasChShort", "Ch. {v}", o.ch) + " · " + o.name, o.stratum + " (" + o.primary + "*) · " + o.regime + " · {" + o.triple.join(", ") + "} · (" + o.sig.join(", ") + ")", null, S.chapterHref(o.file));
        });
      }

      var chapLinks = Array.from(document.querySelectorAll("#mdbook-sidebar a[href]"));
      var chTerm = ql.charAt(0) === "#" ? ql.slice(1) : ql;
      if (chTerm) {
        chapLinks.filter(function (a) { return (a.textContent || "").toLowerCase().indexOf(chTerm) !== -1; }).slice(0, 10).forEach(function (a) {
          addHit(S.mt("cmdBadgeChapter", "Chapter"), a.textContent.trim(), "", null, a.getAttribute("href"));
        });
      }

      actions.filter(function (ac) {
        if (!ql) return true;
        return ac[0].toLowerCase().indexOf(ql) !== -1 || (ac[4] && ac[4].indexOf(ql) !== -1);
      }).forEach(function (ac) {
        addHit(S.mt("cmdBadgeTool", "Tool"), ac[0], "", function () {
          if (ac[3] !== true) mdl.close();
          if (typeof ac[1] === "function") ac[1]();
          else S.openFeature(ac[1], ac[2], opener, ac[3]);
        });
      });

      finishRender();
    }

    inp.addEventListener("input", render);
    inp.addEventListener("keydown", function (ev) {
      if (ev.key === "ArrowDown") {
        ev.preventDefault(); ev.stopPropagation();
        setActive(activeIdx + 1);
      } else if (ev.key === "ArrowUp") {
        ev.preventDefault(); ev.stopPropagation();
        setActive(activeIdx <= 0 ? items.length - 1 : activeIdx - 1);
      } else if (ev.key === "Home" && items.length) {
        ev.preventDefault(); ev.stopPropagation();
        setActive(0);
      } else if (ev.key === "End" && items.length) {
        ev.preventDefault(); ev.stopPropagation();
        setActive(items.length - 1);
      } else if (ev.key === "Enter" && activeIdx >= 0 && items[activeIdx]) {
        ev.preventDefault(); ev.stopPropagation();
        items[activeIdx].click();
      }
    });
    mdl.open(opener);
    render();
    inp.focus();
  }

  // --- 4. Live Faceted Filters on Appendices B, C, D, G ---
  function initAppendixFilters() {
    var pf = S.getCurrentPageFile();
    if (!/^appendix-(?:b|c|d|g)-/i.test(pf)) return;
    var mainEl = document.querySelector("main");
    if (!mainEl || mainEl.querySelector(".stoch-apx-filter-bar")) return;
    var target = mainEl.querySelector(".table-wrapper table") || mainEl.querySelector("ul");
    if (!target || !target.parentNode) return;
    var bar = S.makeEl("div", "stoch-apx-filter-bar");
    var inp = S.makeEl("input", "stoch-filter-input", { type: "search", placeholder: S.mt("filterAll", "Filter rows live...") });
    var countEl = S.makeEl("span", "stoch-bm-local-note");
    bar.appendChild(inp); bar.appendChild(countEl);
    var anchor = target.closest(".table-wrapper") || target;
    anchor.parentNode.insertBefore(bar, anchor);

    function applyFilter() {
      var q = (inp.value || "").toLowerCase().trim(), items = target.tagName === "TABLE" ? Array.from(target.querySelectorAll("tbody tr")) : Array.from(mainEl.querySelectorAll("ul > li"));
      var shown = 0;
      items.forEach(function (el) {
        var hit = !q || (el.textContent || "").toLowerCase().indexOf(q) !== -1;
        el.hidden = !hit; if (hit) shown++;
      });
      countEl.textContent = q ? (shown + " / " + items.length) : "";
    }
    inp.addEventListener("input", applyFilter);
  }

  // --- 5. Anti-Gamification Reading Trail & Entry Door Spiral ---
  function initTrailAndDoors() {
    var pf = S.getCurrentPageFile(), isHome = pf === "index.html";
    if (!isHome && /^\d{2,3}-/.test(pf)) {
      var h1 = document.querySelector("main h1");
      if (S.writeJson) S.writeJson(LAST_KEY, { file: pf, lang: S.getCurrentLang(), title: h1 ? S.normalizeMathText(S.extractRenderedText(h1)).trim() : pf });
    } else if (isHome) {
      var renderResumePill = function () {
        var saved = S.readJson ? S.readJson(LAST_KEY, null) : null;
        var mainEl = document.querySelector("main");
        if (saved && typeof saved.file === "string" && /^[a-z0-9][a-z0-9._-]*\.html(?:#[a-zA-Z0-9._:-]+)?$/i.test(saved.file) && mainEl && !mainEl.querySelector(".stoch-resume-pill")) {
          var cleanFile = saved.file.split("#")[0];
          var labelTitle = saved.title || cleanFile;
          if (saved.lang !== S.getCurrentLang()) {
            var sideLinks = document.querySelectorAll('#mdbook-sidebar a[href$="' + cleanFile + '"]');
            if (sideLinks.length && sideLinks[0].textContent) labelTitle = sideLinks[0].textContent.trim();
          }
          var pill = S.makeEl("a", "stoch-resume-pill", { href: saved.file }, S.mt("resumeReading", "Resume") + ": " + labelTitle + " →");
          var h1El = mainEl.querySelector("h1");
          if (h1El && h1El.nextSibling) h1El.parentNode.insertBefore(pill, h1El.nextSibling);
        }
      };
      renderResumePill();
      if (S.onStorageReady) S.onStorageReady(renderResumePill);
      var cards = document.querySelectorAll(".stoch-door-card");
      var activeDoor = null;
      try { activeDoor = localStorage.getItem(DOOR_KEY); } catch (e) {}
      cards.forEach(function (c, idx) {
        if (c.querySelector(".stoch-door-actions")) return;
        var id = "d" + (idx + 1);
        var actions = S.makeEl("div", "stoch-door-actions");
        var btn = S.makeEl("button", "stoch-bm-mini-btn stoch-door-follow", { type: "button", "aria-pressed": activeDoor === id ? "true" : "false" }, S.mt(activeDoor === id ? "followingDoor" : "followDoor", activeDoor === id ? "Following room" : "Follow this room"));
        btn.addEventListener("click", function () {
          var cur = "";
          try {
            cur = localStorage.getItem(DOOR_KEY) === id ? "" : id;
            localStorage.setItem(DOOR_KEY, cur);
          } catch (e) {}
          cards.forEach(function (oc, oi) {
            var ob = oc.querySelector(".stoch-door-follow"), on = cur === ("d" + (oi + 1));
            if (ob) { ob.setAttribute("aria-pressed", on ? "true" : "false"); ob.textContent = S.mt(on ? "followingDoor" : "followDoor", on ? "Following room" : "Follow this room"); }
          });
        });
        var autopsyBtn = S.makeEl("button", "stoch-bm-mini-btn", { type: "button" }, S.mt("openRoomAutopsy", "Open Room Autopsy"));
        autopsyBtn.addEventListener("click", function () {
          S.openFeature("anagnorisis", "openAnagnorisis", autopsyBtn, { tab: "rooms", room: "S" + (idx + 1) });
        });
        actions.appendChild(btn);
        actions.appendChild(autopsyBtn);
        c.appendChild(actions);
      });
      var spiralNotes = document.querySelectorAll(".stoch-spiral-note");
      var spiralNote = spiralNotes.length ? spiralNotes[spiralNotes.length - 1] : null;
      if (spiralNote && !spiralNote.querySelector(".stoch-door-actions")) {
        var spiralActions = S.makeEl("div", "stoch-door-actions");
        var compBtn = S.makeEl("button", "stoch-bm-mini-btn", { type: "button" }, S.mt("openCompanion", "Open Interactive Companion →"));
        compBtn.addEventListener("click", function () {
          S.openFeature("anagnorisis", "openAnagnorisis", compBtn, { tab: "rooms" });
        });
        var collBtn = S.makeEl("button", "stoch-bm-mini-btn", { type: "button" }, S.mt("openCollective", "Collective Anagnórisis Room"));
        collBtn.addEventListener("click", function () {
          S.openFeature("anagnorisis", "openAnagnorisis", collBtn, { tab: "collective" });
        });
        spiralActions.appendChild(compBtn);
        spiralActions.appendChild(collBtn);
        spiralNote.appendChild(spiralActions);
      }
    }

    // Show "Next in Door Spiral" when an entry door is active on non-home chapter pages
    try {
      var dId = localStorage.getItem(DOOR_KEY);
      if (!isHome && dId) {
        fetchLocalizedAtlas().then(function (data) {
          var door = (data.doors || []).filter(function (d) { return d.id === dId; })[0];
          if (!door) return;
          var idx = door.spiral.indexOf(pf), nextFile = door.spiral[(idx >= 0 && idx + 1 < door.spiral.length) ? idx + 1 : 0];
          var nav = document.querySelector(".nav-wrapper");
          if (nav && nextFile && !nav.querySelector(".stoch-door-bar")) {
            var bar = S.makeEl("div", "stoch-door-bar");
            bar.appendChild(S.makeEl("span", "stoch-bm-local-note", null, door.title));
            bar.appendChild(S.makeEl("a", "stoch-bm-mini-btn", { href: S.chapterHref(nextFile) }, S.mt("nextInDoor", "Next in room") + " →"));
            var roomAutopsyBtn = S.makeEl("button", "stoch-bm-mini-btn", { type: "button" }, S.mt("openRoomAutopsy", "Room Autopsy"));
            roomAutopsyBtn.addEventListener("click", function () {
              S.openFeature("anagnorisis", "openAnagnorisis", roomAutopsyBtn, { tab: "rooms", room: "S" + dId.slice(1) });
            });
            bar.appendChild(roomAutopsyBtn);
            var stp = S.makeEl("button", "stoch-bm-mini-btn", { type: "button" }, S.mt("stopDoor", "Exit"));
            stp.addEventListener("click", function () { try { localStorage.removeItem(DOOR_KEY); } catch (e) {} bar.remove(); });
            bar.appendChild(stp); nav.insertBefore(bar, nav.firstChild);
          }
        }).catch(function () {});
      }
    } catch (e) {}
  }

  // --- 6. Offline Math-Aware Voice Reader ---
  var voiceDock = null, voiceIdx = 0, voiceCharOffset = 0, voiceQueue = [];
  var voicePaused = false, voiceCanceling = false, activeUtterance = null, voiceUnloadWired = false;
  function clearActiveVoice() {
    document.querySelectorAll("main .stoch-voice-active").forEach(function (n) { n.classList.remove("stoch-voice-active"); });
  }
  function updateVoiceUI() {
    if (!voiceDock) return;
    if (voiceDock._play) {
      voiceDock._play.textContent = voicePaused ? S.mt("voiceResume", "Resume") : S.mt("voicePause", "Pause");
      voiceDock._play.setAttribute("aria-pressed", voicePaused ? "true" : "false");
    }
    var total = voiceQueue.length;
    if (voiceDock._status && total > 0) {
      voiceDock._status.textContent = (voiceIdx + 1) + "/" + total;
    }
    if (voiceDock._prev) voiceDock._prev.disabled = voiceIdx <= 0;
    if (voiceDock._next) voiceDock._next.disabled = !total || voiceIdx >= total - 1;
    if (voiceDock._fill) {
      var pct = total > 0 ? Math.round(((voiceIdx + 1) / total) * 100) : 0;
      voiceDock._fill.style.inlineSize = pct + "%";
    }
  }
  function cancelSpeechNow() {
    voiceCanceling = true;
    activeUtterance = null;
    if ("speechSynthesis" in window) {
      try { window.speechSynthesis.cancel(); } catch (e) {}
    }
  }
  function pauseVoice() {
    if (!voiceDock || voiceDock.hidden || voicePaused) return;
    voicePaused = true;
    cancelSpeechNow();
    updateVoiceUI();
  }
  function resumeVoice() {
    if (!voiceDock || voiceDock.hidden) return;
    voicePaused = false;
    updateVoiceUI();
    if ("speechSynthesis" in window) {
      try { if (window.speechSynthesis.paused) window.speechSynthesis.resume(); } catch (e) {}
    }
    speakNext();
  }
  function stopVoice() {
    voicePaused = false;
    voiceCharOffset = 0;
    cancelSpeechNow();
    clearActiveVoice();
    if (voiceDock) {
      voiceDock.hidden = true;
      updateVoiceUI();
    }
  }
  function focusVoiceItem(item) {
    clearActiveVoice();
    if (!item || !item.el) return;
    item.el.classList.add("stoch-voice-active");
    if (item.el.scrollIntoView) item.el.scrollIntoView({ behavior: "smooth", block: "center" });
  }
  function stepVoice(delta) {
    if (!voiceDock || voiceDock.hidden || !voiceQueue.length) return;
    var next = Math.max(0, Math.min(voiceQueue.length - 1, voiceIdx + delta));
    if (next === voiceIdx && voiceCharOffset === 0) return;
    voiceIdx = next;
    voiceCharOffset = 0;
    if (voicePaused) {
      focusVoiceItem(voiceQueue[voiceIdx]);
      updateVoiceUI();
      return;
    }
    cancelSpeechNow();
    speakNext();
  }
  function speakNext() {
    if (voicePaused || !voiceDock || voiceDock.hidden) return;
    if (voiceIdx >= voiceQueue.length) { stopVoice(); return; }
    var item = voiceQueue[voiceIdx];
    var baseOffset = (voiceCharOffset >= 0 && voiceCharOffset < item.text.length) ? voiceCharOffset : 0;
    var rawSlice = item.text.slice(baseOffset);
    var leadMatch = rawSlice.match(/^\s+/);
    if (leadMatch) baseOffset += leadMatch[0].length;
    var remaining = item.text.slice(baseOffset);
    if (!remaining) {
      voiceIdx++;
      voiceCharOffset = 0;
      speakNext();
      return;
    }
    voiceCharOffset = baseOffset;
    focusVoiceItem(item);
    updateVoiceUI();
    var u = new SpeechSynthesisUtterance(remaining);
    activeUtterance = u;
    voiceCanceling = false;
    u.lang = S.getCurrentLang();
    u.rate = parseFloat(voiceDock._spd.value || "1.0");
    u.onboundary = function (ev) {
      if (voiceCanceling || voicePaused || u !== activeUtterance || !voiceDock || voiceDock.hidden) return;
      if (ev && typeof ev.charIndex === "number" && ev.charIndex >= 0 && baseOffset + ev.charIndex < item.text.length) {
        voiceCharOffset = baseOffset + ev.charIndex;
      }
    };
    u.onend = function () {
      if (voiceCanceling || voicePaused || u !== activeUtterance || !voiceDock || voiceDock.hidden) return;
      voiceIdx++;
      voiceCharOffset = 0;
      speakNext();
    };
    u.onerror = function (ev) {
      if (voiceCanceling || voicePaused || u !== activeUtterance || !voiceDock || voiceDock.hidden) return;
      var code = ev && ev.error;
      if (code === "canceled" || code === "interrupted") return;
      voicePaused = true;
      activeUtterance = null;
      updateVoiceUI();
    };
    try { if (window.speechSynthesis.paused) window.speechSynthesis.resume(); } catch (e) {}
    window.speechSynthesis.speak(u);
  }
  function openVoice() {
    if (!("speechSynthesis" in window)) { S.announceStatus(S.mt("voiceUnavailable", "Speech synthesis unavailable in this browser.")); return; }
    var mainEl = document.querySelector("main");
    if (!mainEl) return;
    var voiceSel = "h1, h2, h3, p, li, blockquote";
    voiceQueue = Array.from(mainEl.querySelectorAll(voiceSel)).filter(function (el) {
      return !el.querySelector || !el.querySelector(voiceSel);
    }).map(function (el) {
      return { el: el, text: S.normalizeMathText(S.extractRenderedText(el)).replace(/\([^)]*\d{4}[^)]*\)/g, "").replace(/\s+/g, " ").trim() };
    }).filter(function (x) { return x.text.length > 3; });
    if (!voiceQueue.length) return;
    voiceIdx = 0;
    voiceCharOffset = 0;
    voicePaused = false;

    if (!voiceDock) {
      voiceDock = S.makeEl("div", "stoch-voice-dock", { id: "stoch-voice-dock", role: "region", "aria-label": S.mt("voiceTitle", "Voice reader") });
      var row = S.makeEl("div", "stoch-voice-controls");
      var status = S.makeEl("span", "stoch-bm-local-note stoch-voice-status");
      var prevBtn = S.makeEl("button", "stoch-bm-mini-btn", { type: "button", "data-voice-action": "prev", "aria-label": S.mt("voicePrev", "Previous paragraph"), title: S.mt("voicePrev", "Previous paragraph") }, "◀");
      var playBtn = S.makeEl("button", "stoch-bm-mini-btn", { type: "button", "data-voice-action": "play", "aria-pressed": "false" }, S.mt("voicePause", "Pause"));
      var nextBtn = S.makeEl("button", "stoch-bm-mini-btn", { type: "button", "data-voice-action": "next", "aria-label": S.mt("voiceNext", "Next paragraph"), title: S.mt("voiceNext", "Next paragraph") }, "▶");
      var spdSel = S.makeEl("select", "stoch-atlas-select", { "aria-label": S.mt("voiceSpeed", "Speed") });
      ["0.9", "1.0", "1.2", "1.45", "1.7"].forEach(function (v) { spdSel.appendChild(S.makeEl("option", null, { value: v }, v + "×")); });
      spdSel.value = "1.0";
      var stopBtn = S.makeEl("button", "stoch-bm-mini-btn", { type: "button", "data-voice-action": "stop" }, S.mt("voiceStop", "Stop"));
      var bar = S.makeEl("div", "stoch-voice-progress", { "aria-hidden": "true" });
      var fill = S.makeEl("div", "stoch-voice-progress-fill");
      bar.appendChild(fill);
      prevBtn.addEventListener("click", function () { stepVoice(-1); });
      playBtn.addEventListener("click", function () {
        if (voicePaused) resumeVoice();
        else pauseVoice();
      });
      nextBtn.addEventListener("click", function () { stepVoice(1); });
      spdSel.addEventListener("change", function () {
        if (!voiceDock || voiceDock.hidden || voicePaused) return;
        cancelSpeechNow();
        speakNext();
      });
      stopBtn.addEventListener("click", stopVoice);
      row.appendChild(status); row.appendChild(prevBtn); row.appendChild(playBtn); row.appendChild(nextBtn); row.appendChild(spdSel); row.appendChild(stopBtn);
      voiceDock.appendChild(row); voiceDock.appendChild(bar);
      document.body.appendChild(voiceDock);
      voiceDock._status = status; voiceDock._spd = spdSel; voiceDock._play = playBtn;
      voiceDock._prev = prevBtn; voiceDock._next = nextBtn; voiceDock._fill = fill;
    }
    if (!voiceUnloadWired) {
      voiceUnloadWired = true;
      window.addEventListener("pagehide", stopVoice);
    }

    cancelSpeechNow();
    voiceDock.hidden = false;
    updateVoiceUI();
    speakNext();
  }

  S.registerFeature("scholar-tools", {
    openCommandPalette: openCommandPalette,
    openParallel: openParallel,
    openVoice: openVoice,
    sanitizeHtmlFragment: sanitizeHtmlFragment
  });

  S.onMathReady(wireEquationInspector);
  initAppendixFilters();
  initTrailAndDoors();
})();
