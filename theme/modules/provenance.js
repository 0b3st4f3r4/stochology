(function () {
  "use strict";
  var S = window.__stochShell;
  if (!S) return;

  var pop = null, wired = false, provCacheLang = "", provCachePromise = null;
  var CITE_INLINE_RE = /\b([A-ZÀ-ÖØ-Þ][A-Za-zÀ-ÖØ-öø-ÿ'\-]+)(?:\s+et al\.?)?(?:\s+(?:&amp;|&|and|e|y|und|et|en|и|و)\s+[A-ZÀ-ÖØ-Þ][A-Za-zÀ-ÖØ-öø-ÿ'\-]+)?\s+\(?([12]\d{3}[a-z]?)\)?/g;
  var LEAN_TOK_RE = /\b(?:theorem|lemma|let|in|if|then|else|fun|with|match|some|none|true|false|decide|have|show|from|Nat|Int|Rat|Real|Bool|Prop|List|Option|Fin)\b|[∀∃∈∉⊆∧∨¬↔→⇒≤≥≠×·⟨⟩]|:=|->|<->|=>|<=|>=|!=/g;
  var LEAN_TYPES = { Nat: 1, Int: 1, Rat: 1, Real: 1, Bool: 1, Prop: 1, List: 1, Option: 1, Fin: 1 };
  var LEAN_KWS = { theorem: 1, lemma: 1, let: 1, "in": 1, "if": 1, then: 1, "else": 1, fun: 1, "with": 1, match: 1, some: 1, none: 1, "true": 1, "false": 1, decide: 1, have: 1, show: 1, from: 1 };

  function typesetBox(els) {
    if (!els || typeof S.typesetMath !== "function") return Promise.resolve();
    return S.typesetMath(Array.isArray(els) ? els : [els]);
  }

  function mergeProvenanceOverlay(base, overlay) {
    if (!base || !overlay || typeof overlay !== "object") return base;
    var out = Object.assign({}, base);
    if (Array.isArray(overlay.glossary) && overlay.glossary.length) out.glossary = overlay.glossary;
    if (Array.isArray(overlay.symbols) && overlay.symbols.length) out.symbols = overlay.symbols;
    if (Array.isArray(overlay.ledger) && overlay.ledger.length) {
      out.ledger = overlay.ledger;
      if (base.sources && typeof base.sources === "object") {
        var nextSources = Object.create(null), bySig = Object.create(null);
        Object.keys(base.sources).forEach(function (k) {
          var src = base.sources[k];
          if (!src) return;
          var sig = (src.author || "") + "|" + (src.year || "") + "|" + (src.entry || "");
          if (!bySig[sig]) bySig[sig] = Object.assign({}, src, { ledger: [] });
          nextSources[k] = bySig[sig];
        });
        overlay.ledger.forEach(function (row) {
          if (row && row.k && nextSources[row.k]) {
            nextSources[row.k].ledger.push({ claim: row.claim, report: row.report });
          }
        });
        out.sources = nextSources;
      }
    }
    return out;
  }

  function mergeLeanOverlay(base, overlay) {
    if (!base || !overlay || typeof overlay !== "object" || Array.isArray(overlay)) return base;
    var out = Object.assign({}, base);
    if (overlay.planes && typeof overlay.planes === "object" && !Array.isArray(overlay.planes)) {
      out._planes = overlay.planes;
    }
    if (Array.isArray(base.theorems) && overlay.featured && typeof overlay.featured === "object" && !Array.isArray(overlay.featured)) {
      out.theorems = base.theorems.map(function (ln) {
        if (!ln || !ln.thm) return ln;
        var note = Object.prototype.hasOwnProperty.call(overlay.featured, ln.thm) ? overlay.featured[ln.thm] : null;
        return (typeof note === "string" && note.trim()) ? Object.assign({}, ln, { note: note }) : ln;
      });
    }
    return out;
  }

  function loadProv() {
    var lang = typeof S.getCurrentLang === "function" ? S.getCurrentLang() : "en";
    if (provCachePromise && provCacheLang === lang) return provCachePromise;
    provCacheLang = lang;
    provCachePromise = Promise.all([
      S.fetchJson("provenance.json"),
      (lang && lang !== "en")
        ? S.fetchJson("provenance." + lang + ".json").catch(function () { return null; })
        : Promise.resolve(null)
    ]).then(function (pair) {
      return mergeProvenanceOverlay(pair[0], pair[1]);
    }).catch(function (err) {
      provCachePromise = null;
      throw err;
    });
    return provCachePromise;
  }

  function appendHighlightedLean(pre, code) {
    var last = 0, m;
    LEAN_TOK_RE.lastIndex = 0;
    while ((m = LEAN_TOK_RE.exec(code))) {
      if (m.index > last) pre.appendChild(document.createTextNode(code.slice(last, m.index)));
      var tok = m[0];
      var cls = LEAN_KWS[tok] ? "stoch-lean-kw" : (LEAN_TYPES[tok] ? "stoch-lean-ty" : "stoch-lean-op");
      pre.appendChild(S.makeEl("span", cls, null, tok));
      last = m.index + tok.length;
    }
    if (last < code.length) pre.appendChild(document.createTextNode(code.slice(last)));
  }

  function showCitationPopover(anchorEl, entry) {
    if (!pop) pop = S.createPopover(S.mt("provPopAria", "Source & Ledger"));
    pop.open(anchorEl, function (popEl, closePop) {
      popEl.dir = (typeof S.getCurrentLang === "function" && S.getCurrentLang() === "ar") ? "rtl" : "ltr";
      var head = S.makeEl("div", "stoch-prov-pop-head");
      head.appendChild(S.makeEl("strong", null, null, entry.author + " (" + entry.year + ")"));
      var cls = S.makeEl("button", "stoch-quote-dialog-close", { type: "button", "aria-label": S.mt("close", "Close") }, "✕");
      cls.addEventListener("click", closePop);
      head.appendChild(cls);
      popEl.appendChild(head);
      popEl.appendChild(S.makeEl("p", "stoch-prov-entry", null, entry.entry));
      if (entry.doi && /^https?:\/\//i.test(String(entry.doi))) {
        popEl.appendChild(S.makeEl("a", "stoch-bm-mini-btn", { href: entry.doi, target: "_blank", rel: "noopener noreferrer" }, "DOI ↗"));
      }
      if (entry.ledger && entry.ledger.length) {
        popEl.appendChild(S.makeEl("div", "stoch-prov-ledger-hdr", null, S.mt("provLedgerHdr", "Appendix D Claim Ledger ({v})", entry.ledger.length)));
        entry.ledger.slice(0, 3).forEach(function (lr) {
          var card = S.makeEl("div", "stoch-prov-ledger-row");
          card.appendChild(S.makeEl("strong", null, null, lr.claim));
          card.appendChild(S.makeEl("p", null, null, lr.report));
          popEl.appendChild(card);
        });
      }
      typesetBox(popEl);
    }, 370, 240);
  }

  function enhanceInlineCitations(data) {
    if (wired || !data || !data.sources) return;
    wired = true;
    var mainEl = document.querySelector("main");
    if (!mainEl) return;
    var walker = document.createTreeWalker(mainEl, NodeFilter.SHOW_TEXT, {
      acceptNode: function (n) {
        if (!n.nodeValue || n.nodeValue.length < 6) return NodeFilter.FILTER_REJECT;
        var p = n.parentElement;
        if (!p || p.closest("a, button, h1, h2, h3, h4, h5, h6, mjx-container, code, pre, svg, script, style, figcaption")) return NodeFilter.FILTER_REJECT;
        return /[12]\d{3}/.test(n.nodeValue) ? NodeFilter.FILTER_ACCEPT : NodeFilter.FILTER_REJECT;
      }
    });
    var nodes = [], n;
    while ((n = walker.nextNode())) nodes.push(n);

    nodes.forEach(function (txtNode) {
      var str = txtNode.nodeValue, frag = document.createDocumentFragment(), last = 0, changed = false;
      CITE_INLINE_RE.lastIndex = 0;
      var m;
      while ((m = CITE_INLINE_RE.exec(str))) {
        var key = m[1].toLowerCase() + ":" + m[2];
        var entry = data.sources[key];
        if (!entry) continue;
        changed = true;
        if (m.index > last) frag.appendChild(document.createTextNode(str.slice(last, m.index)));
        var btn = S.makeEl("button", "stoch-cite-hit", { type: "button", title: entry.author + " (" + entry.year + ")" }, m[0]);
        (function (e, b) { b.addEventListener("click", function (ev) { ev.stopPropagation(); showCitationPopover(b, e); }); })(entry, btn);
        frag.appendChild(btn);
        last = m.index + m[0].length;
      }
      if (changed) {
        if (last < str.length) frag.appendChild(document.createTextNode(str.slice(last)));
        txtNode.parentNode.replaceChild(frag, txtNode);
      }
    });
  }

  function openProofs(opener, opts) {
    opts = opts && typeof opts === "object" ? opts : {};
    var initTab = (opts.tab === "sym" || opts.tab === "gloss" || opts.tab === "lean") ? opts.tab : "lean";
    var tm = S.createTabbedModal({
      id: "stoch-prov-dialog", title: S.mt("provTitle", "Provenance & Lean 4 Proofs"), cls: "stoch-wide-modal", opener: opener,
      initialTab: initTab,
      tabs: [["lean", S.mt("provTabLean", "Lean 4 Proofs")], ["sym", S.mt("provTabSym", "Symbol Collisions")], ["gloss", S.mt("provTabGloss", "Glossary & Ledger")]]
    });
    var mdl = tm.mdl, pLean = tm.panels.lean, pSym = tm.panels.sym, pGloss = tm.panels.gloss;
    mdl.body.insertBefore(S.makeEl("p", "stoch-bm-local-note", null, S.mt("provNotice", "Contract §II Notice: External machine-checked verification artifacts do not override manuscript chapters; chapters govern where definitions meet sources.")), mdl.body.firstChild);

    mdl.open(opener);
    pLean.textContent = S.mt("provLoading", "Loading provenance.json...");
    var provLang = typeof S.getCurrentLang === "function" ? S.getCurrentLang() : "en";
    var leanOvP = (provLang && provLang !== "en")
      ? S.fetchJson("lean-proofs." + provLang + ".json").catch(function () { return null; })
      : Promise.resolve(null);
    Promise.all([
      loadProv(),
      S.fetchJson("lean-proofs.json").catch(function () { return null; }),
      leanOvP
    ]).then(function (pair) {
      var data = pair[0], leanCatalog = mergeLeanOverlay(pair[1], pair[2]);
      var planeLabels = (leanCatalog && leanCatalog._planes) || {};
      var ch = S.getChapterNum();
      pLean.innerHTML = "";
      var allTheorems = (leanCatalog && Array.isArray(leanCatalog.theorems) && leanCatalog.theorems.length)
        ? leanCatalog.theorems.slice()
        : (data.lean || []).map(function (ln) {
          return Object.assign({ mod: "StochologyInvariants", line: 0, featured: true, tex: "" }, ln);
        });
      allTheorems.sort(function (a, b) {
        var ar = ch >= 0 && Array.isArray(a.chapters) && a.chapters.indexOf(ch) !== -1 ? 0 : 1;
        var br = ch >= 0 && Array.isArray(b.chapters) && b.chapters.indexOf(ch) !== -1 ? 0 : 1;
        if (ar !== br) return ar - br;
        return (b.featured ? 1 : 0) - (a.featured ? 1 : 0);
      });
      var modulesMeta = (leanCatalog && Array.isArray(leanCatalog.modules)) ? leanCatalog.modules : [];
      var activeCount = allTheorems.filter(function (ln) { return ch >= 0 && Array.isArray(ln.chapters) && ln.chapters.indexOf(ch) !== -1; }).length;
      var featuredCount = allTheorems.filter(function (ln) { return ln.featured; }).length || allTheorems.length;
      var leanScope = activeCount > 0 ? "active" : "featured";
      var leanModFilter = "";
      var leanLimit = 24;

      var leanStatsNote = S.makeEl("p", "stoch-bm-local-note", null, S.mt("provLeanStats", "{v} kernel-checked Lean 4 theorems (live from formal/lean/)", allTheorems.length));
      var leanCtrlRow = S.makeEl("div", "stoch-lean-controls");
      var leanSearch = S.makeEl("input", "stoch-filter-input", { type: "search", placeholder: S.mt("provLeanSearch", "Search Lean theorems, modules, or formulas...") });
      var leanModSel = S.makeEl("select", "stoch-atlas-select", { "aria-label": S.mt("provLeanSource", "Lean 4 source") });
      leanModSel.appendChild(S.makeEl("option", null, { value: "" }, S.mt("provLeanAllMods", "All Lean modules ({v})", modulesMeta.length || 1)));
      modulesMeta.forEach(function (mm) {
        leanModSel.appendChild(S.makeEl("option", null, { value: mm.mod }, mm.mod + " (" + mm.count + ")"));
      });
      leanCtrlRow.appendChild(leanSearch); leanCtrlRow.appendChild(leanModSel);

      var scopeItems = [];
      if (activeCount > 0) scopeItems.push(["active", S.mt("provFilterActive", "Active chapter ({v})", activeCount)]);
      scopeItems.push(["featured", S.mt("provLeanHighlights", "Core Invariants ({v})", featuredCount)]);
      scopeItems.push(["all", S.mt("provFilterAll", "All ({v})", allTheorems.length)]);
      var leanSeg = S.makeSegRow({
        items: scopeItems,
        activeId: leanScope,
        onSelect: function (id) { leanScope = id; leanLimit = 24; renderLean(); }
      });
      var leanStatus = S.makeEl("div", "stoch-cmd-status");
      var leanList = S.makeEl("div", "stoch-bm-list");

      function renderLean(skipTypeset) {
        var q = (leanSearch.value || "").toLowerCase().trim();
        leanList.innerHTML = "";
        var filtered = allTheorems.filter(function (ln) {
          if (leanModFilter && ln.mod !== leanModFilter) return false;
          if (!q && !leanModFilter) {
            if (leanScope === "active" && !(ch >= 0 && Array.isArray(ln.chapters) && ln.chapters.indexOf(ch) !== -1)) return false;
            if (leanScope === "featured" && !ln.featured) return false;
          }
          if (!q) return true;
          return ((ln.mod || "") + " " + ln.thm + " " + (ln.note || "") + " " + (ln.section || "") + " " + (ln.sig || "")).toLowerCase().indexOf(q) !== -1;
        });
        leanStatus.textContent = S.mt("cmdResults", "{v} results", filtered.length);
        if (!filtered.length) {
          leanList.appendChild(S.makeEl("p", "stoch-bm-empty", null, S.mt("provNoMatches", "No matching entries.")));
          return;
        }
        filtered.slice(0, leanLimit).forEach(function (ln) {
          var relevant = ch >= 0 && Array.isArray(ln.chapters) && ln.chapters.indexOf(ch) !== -1;
          var card = S.makeEl("div", "stoch-bm-item" + (relevant ? " is-relevant" : ""));
          var head = S.makeEl("div", "stoch-prov-card-head");
          var titleWrap = S.makeEl("div", "stoch-lean-title-wrap");
          var planeDisp = (planeLabels && Object.prototype.hasOwnProperty.call(planeLabels, ln.plane) && planeLabels[ln.plane]) ? planeLabels[ln.plane] : ln.plane;
          titleWrap.appendChild(S.makeEl("strong", null, null, (ln.mod || "StochologyInvariants") + "." + ln.thm + " [" + planeDisp + "]" + (relevant ? " · " + S.mt("provActiveCh", "Active chapter") : "")));
          if (ln.module) {
            titleWrap.appendChild(S.makeEl("span", "stoch-lean-meta", null, ln.module + (ln.line ? ":" + ln.line : "")));
          }
          head.appendChild(titleWrap);
          if (ln.sig) {
            var copyLbl = S.mt("provCopySig", "Copy");
            var cp = S.makeEl("button", "stoch-bm-mini-btn", { type: "button" }, copyLbl);
            cp.addEventListener("click", function () {
              S.copyText("theorem " + ln.thm + " " + ln.sig).then(function () {
                cp.textContent = "✓";
                setTimeout(function () { cp.textContent = copyLbl; }, 1200);
              }).catch(function () {});
            });
            head.appendChild(cp);
          }
          card.appendChild(head);
          var descParts = [];
          if (ln.note) descParts.push(ln.note);
          if (ln.chapters && ln.chapters.length) descParts.push(S.mt("provChs", "Chs.") + " " + ln.chapters.join(", "));
          if (descParts.length) {
            card.appendChild(S.makeEl("p", "stoch-bm-local-note", null, descParts.join(" · ")));
          }
          if (ln.tex) {
            card.appendChild(S.makeEl("div", "stoch-lean-formula", null, "\\[" + ln.tex + "\\]"));
          }
          if (ln.sig) {
            var pre = S.makeEl("pre", "stoch-cite-pre stoch-lean-code");
            appendHighlightedLean(pre, "theorem " + ln.thm + " " + ln.sig);
            card.appendChild(pre);
          }
          leanList.appendChild(card);
        });
        if (filtered.length > leanLimit) {
          var moreBtn = S.makeEl("button", "stoch-quote-seg-btn", { type: "button" }, S.mt("provLeanLoadMore", "Show more ({v} remaining)", filtered.length - leanLimit));
          moreBtn.addEventListener("click", function () { leanLimit += 24; renderLean(); });
          leanList.appendChild(moreBtn);
        }
        if (skipTypeset !== true) typesetBox(leanList);
      }
      leanSearch.addEventListener("input", function () { leanLimit = 24; renderLean(); });
      leanModSel.addEventListener("change", function () { leanModFilter = leanModSel.value; leanLimit = 24; renderLean(); });
      pLean.appendChild(leanStatsNote); pLean.appendChild(leanCtrlRow); pLean.appendChild(leanSeg.el); pLean.appendChild(leanStatus); pLean.appendChild(leanList);
      renderLean(true);

      pSym.innerHTML = "";
      var symMode = "collisions";
      var symCtrl = S.makeEl("div", "stoch-comp-row");
      var symInput = S.makeEl("input", "stoch-filter-input", { type: "search", placeholder: S.mt("provSymSearch", "Filter symbols...") });
      var symSeg = S.makeSegRow({
        items: [["collisions", S.mt("provSymCollisions", "Collisions only")], ["all", S.mt("provSymAll", "All symbols")]],
        activeId: symMode,
        onSelect: function (id) { symMode = id; renderSyms(); }
      });
      var symStatus = S.makeEl("span", "stoch-cmd-status");
      var symList = S.makeEl("div", "stoch-bm-list");
      function renderSyms(skipTypeset) {
        var sq = (symInput.value || "").toLowerCase().trim();
        symList.innerHTML = "";
        var hits = (data.symbols || []).filter(function (s) {
          if (symMode === "collisions" && !s.collision) return false;
          if (!sq) return true;
          return (s.plain + " " + s.name + " " + s.role).toLowerCase().indexOf(sq) !== -1;
        });
        symStatus.textContent = S.mt("cmdResults", "{v} results", hits.length);
        if (!hits.length) {
          symList.appendChild(S.makeEl("p", "stoch-bm-empty", null, S.mt("provNoMatches", "No matching entries.")));
          return;
        }
        hits.forEach(function (sym) {
          var row = S.makeEl("div", "stoch-bm-item");
          row.appendChild(S.makeEl("strong", null, null, (sym.sym || sym.plain) + " — " + sym.name));
          row.appendChild(S.makeEl("p", "stoch-bm-local-note", null, sym.role));
          symList.appendChild(row);
        });
        if (skipTypeset !== true) typesetBox(symList);
      }
      symInput.addEventListener("input", renderSyms);
      symCtrl.appendChild(symSeg.el);
      pSym.appendChild(symInput); pSym.appendChild(symCtrl); pSym.appendChild(symStatus); pSym.appendChild(symList);
      renderSyms(true);

      pGloss.innerHTML = "";
      var scope = (opts.scope === "gloss" || opts.scope === "ledger" || opts.scope === "sources") ? opts.scope : "all";
      var q = S.makeEl("input", "stoch-filter-input", { type: "search", placeholder: S.mt("filterAll", "Search glossary & claim ledger...") });
      if (opts.query) q.value = String(opts.query);
      var scopeSeg = S.makeSegRow({
        items: [
          ["all", S.mt("provScopeAll", "All")],
          ["gloss", S.mt("provScopeGloss", "Glossary")],
          ["ledger", S.mt("provScopeLedger", "Claim Ledger")],
          ["sources", S.mt("provScopeSources", "Sources")]
        ],
        activeId: scope,
        onSelect: function (id) { scope = id; renderSearch(); }
      });
      var resCount = S.makeEl("div", "stoch-cmd-status");
      var res = S.makeEl("div", "stoch-bm-list");
      var srcMap = data.sources || {}, uniqSources = [], seenSrc = Object.create(null);
      Object.keys(srcMap).forEach(function (k) {
        var e = srcMap[k];
        if (!e) return;
        var sig = (e.author || "") + "|" + (e.year || "") + "|" + (e.entry || "");
        if (!seenSrc[sig]) { seenSrc[sig] = true; uniqSources.push(e); }
      });
      function renderSearch(skipTypeset) {
        var term = (q.value || "").toLowerCase().trim();
        res.innerHTML = "";
        var cards = [];
        if (scope === "all" || scope === "gloss") {
          (data.glossary || []).forEach(function (g) {
            if (!term || (g.term + " " + g.def).toLowerCase().indexOf(term) !== -1) {
              cards.push({ badge: S.mt("provScopeGloss", "Glossary"), title: g.term, body: g.def });
            }
          });
        }
        if (scope === "all" || scope === "ledger") {
          (data.ledger || []).forEach(function (lr) {
            if (!term || (lr.claim + " " + lr.source + " " + lr.report).toLowerCase().indexOf(term) !== -1) {
              cards.push({ badge: S.mt("provScopeLedger", "Claim Ledger"), title: lr.claim + " · " + lr.source, body: lr.report });
            }
          });
        }
        if (scope === "all" || scope === "sources") {
          uniqSources.forEach(function (s) {
            if (!term || (s.author + " " + s.year + " " + s.entry).toLowerCase().indexOf(term) !== -1) {
              cards.push({ badge: S.mt("provScopeSources", "Sources"), title: s.author + " (" + s.year + ")", body: s.entry, doi: s.doi });
            }
          });
        }
        resCount.textContent = S.mt("cmdResults", "{v} results", cards.length);
        if (!cards.length) {
          res.appendChild(S.makeEl("p", "stoch-bm-empty", null, S.mt("provNoMatches", "No matching entries.")));
          return;
        }
        cards.slice(0, 30).forEach(function (it) {
          var c = S.makeEl("div", "stoch-bm-item");
          var hdr = S.makeEl("div", "stoch-prov-card-head");
          hdr.appendChild(S.makeEl("strong", null, null, it.title));
          hdr.appendChild(S.makeEl("span", "stoch-bm-type", null, it.badge));
          c.appendChild(hdr);
          c.appendChild(S.makeEl("p", "stoch-bm-local-note", null, it.body));
          if (it.doi && /^https?:\/\//i.test(String(it.doi))) {
            c.appendChild(S.makeEl("a", "stoch-bm-mini-btn", { href: it.doi, target: "_blank", rel: "noopener noreferrer" }, "DOI ↗"));
          }
          res.appendChild(c);
        });
        if (skipTypeset !== true) typesetBox(res);
      }
      q.addEventListener("input", renderSearch);
      pGloss.appendChild(q); pGloss.appendChild(scopeSeg.el); pGloss.appendChild(resCount); pGloss.appendChild(res);
      renderSearch(true);
      typesetBox([leanList, symList, res]);
    }).catch(function () { pLean.textContent = S.mt("provLoadErr", "Failed to load provenance.json"); });
  }

  if (!S.loadProvenance) S.loadProvenance = loadProv;
  S.registerFeature("provenance", { openProofs: openProofs, loadProv: loadProv, mergeProvenanceOverlay: mergeProvenanceOverlay, mergeLeanOverlay: mergeLeanOverlay });
  loadProv().then(enhanceInlineCitations).catch(function () {});
})();
