(function () {
  "use strict";
  var S = window.__stochShell;
  if (!S) return;

  var cache = null, popEl = null, popAnchor = null, wired = false;
  var CITE_INLINE_RE = /\b([A-ZÀ-ÖØ-Þ][A-Za-zÀ-ÖØ-öø-ÿ'\-]+)(?:\s+et al\.?)?(?:\s+(?:&amp;|&|and|e|y|und)\s+[A-ZÀ-ÖØ-Þ][A-Za-zÀ-ÖØ-öø-ÿ'\-]+)?\s+\(?([12]\d{3}[a-z]?)\)?/g;

  function loadProv() {
    if (cache) return Promise.resolve(cache);
    return S.fetchJson("provenance.json").then(function (d) { cache = d; return d; });
  }

  function closePop() {
    if (popEl) popEl.hidden = true;
  }

  function showCitationPopover(anchorEl, entry) {
    popAnchor = anchorEl;
    if (!popEl) {
      popEl = S.makeEl("div", "stoch-prov-pop", { role: "dialog", "aria-label": "Source & Ledger" });
      document.body.appendChild(popEl);
      document.addEventListener("pointerdown", function (e) {
        if (popEl && !popEl.hidden && !popEl.contains(e.target) && e.target !== popAnchor && !(popAnchor && popAnchor.contains(e.target))) closePop();
      }, true);
      document.addEventListener("keydown", function (e) { if (e.key === "Escape" && popEl && !popEl.hidden) closePop(); }, true);
    }
    popEl.innerHTML = "";
    var head = S.makeEl("div", "stoch-prov-pop-head");
    head.appendChild(S.makeEl("strong", null, null, entry.author + " (" + entry.year + ")"));
    var cls = S.makeEl("button", "stoch-quote-dialog-close", { type: "button", "aria-label": "Close" }, "✕");
    cls.addEventListener("click", closePop);
    head.appendChild(cls);
    popEl.appendChild(head);
    popEl.appendChild(S.makeEl("p", "stoch-prov-entry", null, entry.entry));
    if (entry.doi && /^https?:\/\//i.test(String(entry.doi))) {
      var a = S.makeEl("a", "stoch-bm-mini-btn", { href: entry.doi, target: "_blank", rel: "noopener noreferrer" }, "DOI ↗");
      popEl.appendChild(a);
    }
    if (entry.ledger && entry.ledger.length) {
      popEl.appendChild(S.makeEl("div", "stoch-prov-ledger-hdr", null, "Appendix D Claim Ledger (" + entry.ledger.length + ")"));
      entry.ledger.slice(0, 3).forEach(function (lr) {
        var card = S.makeEl("div", "stoch-prov-ledger-row");
        card.appendChild(S.makeEl("strong", null, null, lr.claim));
        card.appendChild(S.makeEl("p", null, null, lr.report));
        popEl.appendChild(card);
      });
    }
    popEl.hidden = false;
    var r = anchorEl.getBoundingClientRect(), vw = window.innerWidth, vh = window.innerHeight;
    var left = Math.max(8, Math.min(vw - 370, Math.round(r.left)));
    var top = (r.bottom + 240 < vh) ? Math.round(r.bottom + 8) : Math.max(60, Math.round(r.top - 220));
    popEl.style.left = left + "px"; popEl.style.top = top + "px";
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

  function openProofs(opener) {
    var mdl = S.createModal({ id: "stoch-prov-dialog", title: S.mt("provTitle", "Provenance & Lean 4 Proofs"), cls: "stoch-wide-modal", opener: opener });
    var body = mdl.body;
    body.innerHTML = "";

    var notice = S.makeEl("p", "stoch-bm-local-note", null, "Contract §II Notice: External machine-checked verification artifacts do not override manuscript chapters; chapters govern where definitions meet sources.");
    var tabs = S.makeEl("div", "stoch-tabs", { role: "tablist" });
    var pLean = S.makeEl("div", "stoch-panel");
    var pSym = S.makeEl("div", "stoch-panel"); pSym.hidden = true;
    var pGloss = S.makeEl("div", "stoch-panel"); pGloss.hidden = true;
    [["Lean 4 Proofs", pLean, true], ["Symbol Collisions", pSym, false], ["Glossary & Ledger", pGloss, false]].forEach(function (sp) {
      var b = S.makeEl("button", "stoch-tab", { type: "button", role: "tab", "aria-selected": sp[2] ? "true" : "false" }, sp[0]);
      b.addEventListener("click", function () {
        Array.from(tabs.children).forEach(function (x) { x.setAttribute("aria-selected", x === b ? "true" : "false"); });
        [pLean, pSym, pGloss].forEach(function (p) { p.hidden = p !== sp[1]; });
      });
      tabs.appendChild(b);
    });
    body.appendChild(notice); body.appendChild(tabs); body.appendChild(pLean); body.appendChild(pSym); body.appendChild(pGloss);

    mdl.open(opener);
    pLean.textContent = "Loading provenance.json...";
    loadProv().then(function (data) {
      var cm = S.getCurrentPageFile().match(/^(\d{2})-/), ch = cm ? parseInt(cm[1], 10) : -1;
      pLean.innerHTML = "";
      data.lean.forEach(function (ln) {
        var relevant = ch >= 0 && ln.chapters.indexOf(ch) !== -1;
        var card = S.makeEl("div", "stoch-bm-item" + (relevant ? " is-relevant" : ""));
        card.appendChild(S.makeEl("strong", null, null, "StochologyInvariants." + ln.thm + " [" + ln.plane + "]" + (relevant ? " · Active chapter" : "")));
        card.appendChild(S.makeEl("p", "stoch-bm-local-note", null, ln.note + " (Chs. " + ln.chapters.join(", ") + ")"));
        if (ln.sig) card.appendChild(S.makeEl("pre", "stoch-cite-pre", null, ln.sig));
        pLean.appendChild(card);
      });

      pSym.innerHTML = "";
      data.symbols.filter(function (s) { return s.collision; }).forEach(function (sym) {
        var row = S.makeEl("div", "stoch-bm-item");
        row.appendChild(S.makeEl("strong", null, null, sym.plain + " — " + sym.name));
        row.appendChild(S.makeEl("p", "stoch-bm-local-note", null, sym.role));
        pSym.appendChild(row);
      });

      pGloss.innerHTML = "";
      var q = S.makeEl("input", "stoch-filter-input", { type: "search", placeholder: S.mt("filterAll", "Search glossary & claim ledger...") });
      var res = S.makeEl("div", "stoch-bm-list");
      function renderSearch() {
        var term = (q.value || "").toLowerCase().trim();
        res.innerHTML = "";
        var gHits = data.glossary.filter(function (g) { return !term || g.term.toLowerCase().indexOf(term) !== -1 || g.def.toLowerCase().indexOf(term) !== -1; }).slice(0, 24);
        gHits.forEach(function (g) {
          var c = S.makeEl("div", "stoch-bm-item");
          c.appendChild(S.makeEl("strong", null, null, g.term));
          c.appendChild(S.makeEl("p", "stoch-bm-local-note", null, g.def));
          res.appendChild(c);
        });
      }
      q.addEventListener("input", renderSearch);
      pGloss.appendChild(q); pGloss.appendChild(res);
      renderSearch();
    }).catch(function () { pLean.textContent = "Failed to load provenance.json"; });
  }

  S.registerFeature("provenance", { openProofs: openProofs, loadProv: loadProv });
  loadProv().then(enhanceInlineCitations).catch(function () {});
})();
