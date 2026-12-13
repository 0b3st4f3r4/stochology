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

  function decodeEquationSymbols(anchor, tex) {
    S.fetchJson("provenance.json").then(function (data) {
      if (!eqPop) eqPop = S.createPopover("Formula symbols");
      eqPop.open(anchor, function (popEl) {
        var hits = (data.symbols || []).filter(function (sy) {
          var tk = sy.plain.split(/[,;\s]+/)[0];
          return tk && tk.length >= 1 && tex.indexOf(tk.replace(/\\./g, "")) !== -1;
        }).slice(0, 6);
        popEl.appendChild(S.makeEl("div", "stoch-prov-pop-head", null, S.mt("eqDecode", "Symbols in formula")));
        if (!hits.length) popEl.appendChild(S.makeEl("p", "stoch-bm-local-note", null, tex));
        hits.forEach(function (h) {
          var r = S.makeEl("div", "stoch-prov-ledger-row");
          r.appendChild(S.makeEl("strong", null, null, h.plain + " — " + h.name));
          r.appendChild(S.makeEl("p", null, null, h.role));
          popEl.appendChild(r);
        });
      }, 360, 200);
    }).catch(function () {});
  }

  // --- 2. Same-Origin 12-Language Parallel Reader ---
  function sanitizeHtmlFragment(rootNode) {
    if (!rootNode) return null;
    var clone = rootNode.cloneNode(true);
    clone.querySelectorAll("script, iframe, object, embed, style, .stoch-eq-tools, .stoch-mm-atlas-btn").forEach(function (x) { x.remove(); });
    var all = clone.querySelectorAll("*");
    for (var i = 0; i < all.length; i++) {
      var el = all[i];
      el.removeAttribute("id");
      var attrs = Array.from(el.attributes || []);
      for (var j = 0; j < attrs.length; j++) {
        var name = attrs[j].name.toLowerCase();
        if (name.indexOf("on") === 0) { el.removeAttribute(attrs[j].name); continue; }
        if (name === "href" || name === "src" || name === "xlink:href" || name === "action" || name === "formaction") {
          var v = String(attrs[j].value || "").replace(/[\u0000-\u0020]+/g, "");
          if (/^(?:javascript|vbscript|data\s*:\s*text\/html):/i.test(v)) el.removeAttribute(attrs[j].name);
        }
      }
    }
    return clone;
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
    var sel = S.makeEl("select", "stoch-atlas-select", { "aria-label": "Target edition language" });
    LANGS.forEach(function (l) {
      if (l[0] !== curLang) sel.appendChild(S.makeEl("option", null, { value: l[0] }, l[1] + " (" + l[0] + ")"));
    });
    if (curLang !== "pt-BR") sel.value = "pt-BR";
    var grid = S.makeEl("div", "stoch-parallel-grid");
    var left = S.makeEl("div", "stoch-parallel-pane", { id: "stoch-par-left" }), right = S.makeEl("div", "stoch-parallel-pane", { id: "stoch-par-right" });
    left.dir = curLang === "ar" ? "rtl" : "ltr";

    function loadOther() {
      var seq = ++parSeq;
      if (parCtrl) { try { parCtrl.abort(); } catch (e) {} }
      parCtrl = typeof AbortController === "function" ? new AbortController() : null;
      var target = sel.value, url = S.chapterHref(S.getCurrentPageFile(), target);
      right.dir = target === "ar" ? "rtl" : "ltr";
      right.textContent = "Loading " + target + "...";
      var opts = parCtrl ? { credentials: "same-origin", signal: parCtrl.signal } : { credentials: "same-origin" };
      window.fetch(url, opts)
        .then(function (r) { if (!r.ok) throw new Error(r.status); return r.text(); })
        .then(function (html) {
          if (seq !== parSeq) return;
          var doc = new DOMParser().parseFromString(html, "text/html");
          var rm = doc.querySelector("main");
          if (rm) moveChildren(right, sanitizeHtmlFragment(rm));
          else right.textContent = "Empty edition";
          var curMain = document.querySelector("main");
          if (curMain) moveChildren(left, sanitizeHtmlFragment(curMain));
          if (window.MathJax && typeof window.MathJax.typesetPromise === "function") {
            window.MathJax.typesetPromise([right]).catch(function () {});
          }
        })
        .catch(function (err) {
          if (seq !== parSeq || (err && err.name === "AbortError")) return;
          right.textContent = "Translated edition unavailable locally (" + target + "). Full multilingual build runs on publishing.";
        });
    }
    sel.addEventListener("change", loadOther);
    bar.appendChild(S.makeEl("span", "stoch-bm-local-note", null, curLang + " ⇄ ")); bar.appendChild(sel);
    grid.appendChild(left); grid.appendChild(right);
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
    S.fetchJson("atlas.json").then(function (d) { atlasData = d; render(); }).catch(function () {});
    S.fetchJson("provenance.json").then(function (d) { provData = d; render(); }).catch(function () {});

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
    var actions = [
      ["Toggle Focus Mode" + (touch ? "" : " (F)"), function () { S.setFocusModeActive(document.documentElement.getAttribute("data-stoch-focus") !== "on"); }],
      ["Toggle Margin Rulers", function () { if (S.setRulersVisible) S.setRulersVisible(document.documentElement.getAttribute("data-stoch-rulers") !== "on"); }],
      ["On This Page (Outline)", function () { outlineMode = true; inp.value = ""; render(); inp.focus(); }, null, true],
      ["Open Bookmarks" + (touch ? "" : " (B)"), "quote-bookmarks", "toggleBookmarks"],
      ["Open 35-Quotient Atlas" + (touch ? "" : " (G)") + " · Tier 3", "atlas", "openAtlas"],
      ["Open WASM Triad Lab · Tier 3", "wasm-lab", "openWasmLab"],
      ["Open Anagnórisis & Autopsy Vault · Tier 3", "anagnorisis", "openAnagnorisis"],
      ["Working Rooms: Real-Indicator Autopsies", "anagnorisis", "openAnagnorisis", { tab: "rooms" }],
      ["Real-Indicator Workbench (CSV/WASM)", "anagnorisis", "openAnagnorisis", { tab: "workbench" }],
      ["Collective Anagnórisis Room", "anagnorisis", "openAnagnorisis", { tab: "collective" }],
      ["Open Provenance & Lean 4 Proofs", "provenance", "openProofs"],
      ["Open Reader Guide / Help" + (touch ? "" : " (?)"), "help-dialog", "toggle"],
      ["Compare Edition (12 langs)", function () { openParallel(opener); }],
      ["Listen to Chapter (Voice)", openVoice]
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
        addHit("Back", S.mt("cmdPalette", "Command Palette"), "Return to all commands & search", function () {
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
          addHit("Source", s.author + " (" + s.year + ")", s.entry.slice(0, 110) + "…", function () { mdl.close(); S.openFeature("provenance", "openProofs", opener); });
        });
        finishRender();
        return;
      }

      if (q.charAt(0) === "~" && provData) {
        var gq = ql.slice(1);
        provData.glossary.filter(function (g) { return !gq || g.term.toLowerCase().indexOf(gq) !== -1; }).slice(0, 12).forEach(function (g) {
          addHit("Term", g.term, g.def.slice(0, 110) + "…", function () { mdl.close(); S.openFeature("provenance", "openProofs", opener); });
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
          addHit(o.order, "Ch. " + o.ch + " · " + o.name, o.stratum + " (" + o.primary + "*) · " + o.regime + " · {" + o.triple.join(", ") + "} · (" + o.sig.join(", ") + ")", null, S.chapterHref(o.file));
        });
      }

      var chapLinks = Array.from(document.querySelectorAll("#mdbook-sidebar a[href]"));
      var chTerm = ql.charAt(0) === "#" ? ql.slice(1) : ql;
      if (chTerm) {
        chapLinks.filter(function (a) { return (a.textContent || "").toLowerCase().indexOf(chTerm) !== -1; }).slice(0, 10).forEach(function (a) {
          addHit("Chapter", a.textContent.trim(), "", null, a.getAttribute("href"));
        });
      }

      actions.filter(function (ac) { return !ql || ac[0].toLowerCase().indexOf(ql) !== -1; }).forEach(function (ac) {
        addHit("Tool", ac[0], "", function () {
          if (!ac[3]) mdl.close();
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
    if (!isHome && /^\d{2}-/.test(pf)) {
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
      var spiralNote = document.querySelector(".stoch-spiral-note");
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
        S.fetchJson("atlas.json").then(function (data) {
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
  var voiceDock = null, voiceIdx = 0, voiceQueue = [], voiceCanceling = false, activeUtterance = null;
  function openVoice() {
    if (!("speechSynthesis" in window)) { S.announceStatus("Speech synthesis unavailable in this browser."); return; }
    var mainEl = document.querySelector("main");
    if (!mainEl) return;
    voiceQueue = Array.from(mainEl.querySelectorAll("h1, h2, h3, p, li, blockquote")).map(function (el) {
      return { el: el, text: S.normalizeMathText(S.extractRenderedText(el)).replace(/\([^)]*\d{4}[^)]*\)/g, "").replace(/\s+/g, " ").trim() };
    }).filter(function (x) { return x.text.length > 3; });
    voiceIdx = 0;

    if (!voiceDock) {
      voiceDock = S.makeEl("div", "stoch-voice-dock", { id: "stoch-voice-dock", role: "region", "aria-label": S.mt("voiceTitle", "Voice reader") });
      var status = S.makeEl("span", "stoch-bm-local-note stoch-voice-status");
      var playBtn = S.makeEl("button", "stoch-bm-mini-btn", { type: "button" }, S.mt("voicePause", "Pause"));
      var spdSel = S.makeEl("select", "stoch-atlas-select", { "aria-label": S.mt("voiceSpeed", "Speed") });
      ["0.9", "1.0", "1.2", "1.45", "1.7"].forEach(function (v) { spdSel.appendChild(S.makeEl("option", null, { value: v }, v + "×")); });
      spdSel.value = "1.0";
      var stopBtn = S.makeEl("button", "stoch-bm-mini-btn", { type: "button" }, S.mt("voiceStop", "Stop"));
      playBtn.addEventListener("click", function () {
        if (window.speechSynthesis.paused) { window.speechSynthesis.resume(); playBtn.textContent = S.mt("voicePause", "Pause"); }
        else if (window.speechSynthesis.speaking) { window.speechSynthesis.pause(); playBtn.textContent = S.mt("voiceResume", "Resume"); }
        else speakNext();
      });
      spdSel.addEventListener("change", function () {
        if (window.speechSynthesis.speaking || window.speechSynthesis.paused) {
          voiceCanceling = true;
          activeUtterance = null;
          window.speechSynthesis.cancel();
          voiceCanceling = false;
          playBtn.textContent = S.mt("voicePause", "Pause");
          speakNext();
        }
      });
      stopBtn.addEventListener("click", function () {
        voiceCanceling = true;
        activeUtterance = null;
        window.speechSynthesis.cancel();
        clearActiveVoice();
        voiceDock.hidden = true;
      });
      voiceDock.appendChild(status); voiceDock.appendChild(playBtn); voiceDock.appendChild(spdSel); voiceDock.appendChild(stopBtn);
      document.body.appendChild(voiceDock);
      voiceDock._status = status; voiceDock._spd = spdSel; voiceDock._play = playBtn;
    }

    function clearActiveVoice() {
      mainEl.querySelectorAll(".stoch-voice-active").forEach(function (n) { n.classList.remove("stoch-voice-active"); });
    }
    function speakNext() {
      if (voiceIdx >= voiceQueue.length) { activeUtterance = null; clearActiveVoice(); voiceDock.hidden = true; return; }
      var item = voiceQueue[voiceIdx];
      clearActiveVoice(); item.el.classList.add("stoch-voice-active");
      if (item.el.scrollIntoView) item.el.scrollIntoView({ behavior: "smooth", block: "center" });
      voiceDock._status.textContent = (voiceIdx + 1) + "/" + voiceQueue.length;
      var u = new SpeechSynthesisUtterance(item.text);
      activeUtterance = u;
      voiceCanceling = false;
      u.lang = S.getCurrentLang();
      u.rate = parseFloat(voiceDock._spd.value || "1.0");
      u.onend = function () {
        if (voiceCanceling || u !== activeUtterance || voiceDock.hidden) return;
        voiceIdx++; speakNext();
      };
      u.onerror = function (ev) {
        if (voiceCanceling || u !== activeUtterance || voiceDock.hidden) return;
        if (ev && (ev.error === "canceled" || ev.error === "interrupted")) return;
        voiceIdx++; speakNext();
      };
      window.speechSynthesis.speak(u);
    }

    voiceCanceling = true;
    activeUtterance = null;
    window.speechSynthesis.cancel();
    voiceCanceling = false;
    voiceDock.hidden = false;
    voiceDock._play.textContent = S.mt("voicePause", "Pause");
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
