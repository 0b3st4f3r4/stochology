(function () {
  "use strict";
  var S = window.__stochShell;
  if (!S) return;

  var pop = null, wired = false;
  var CITE_INLINE_RE = /\b([A-ZÀ-ÖØ-Þ][A-Za-zÀ-ÖØ-öø-ÿ'\-]+)(?:\s+et al\.?)?(?:\s+(?:&amp;|&|and|e|y|und)\s+[A-ZÀ-ÖØ-Þ][A-Za-zÀ-ÖØ-öø-ÿ'\-]+)?\s+\(?([12]\d{3}[a-z]?)\)?/g;

  function showCitationPopover(anchorEl, entry) {
    if (!pop) pop = S.createPopover("Source & Ledger");
    pop.open(anchorEl, function (popEl, closePop) {
      var head = S.makeEl("div", "stoch-prov-pop-head");
      head.appendChild(S.makeEl("strong", null, null, entry.author + " (" + entry.year + ")"));
      var cls = S.makeEl("button", "stoch-quote-dialog-close", { type: "button", "aria-label": "Close" }, "✕");
      cls.addEventListener("click", closePop);
      head.appendChild(cls);
      popEl.appendChild(head);
      popEl.appendChild(S.makeEl("p", "stoch-prov-entry", null, entry.entry));
      if (entry.doi && /^https?:\/\//i.test(String(entry.doi))) {
        popEl.appendChild(S.makeEl("a", "stoch-bm-mini-btn", { href: entry.doi, target: "_blank", rel: "noopener noreferrer" }, "DOI ↗"));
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

  function openProofs(opener) {
    var tm = S.createTabbedModal({
      id: "stoch-prov-dialog", title: S.mt("provTitle", "Provenance & Lean 4 Proofs"), cls: "stoch-wide-modal", opener: opener,
      tabs: [["lean", "Lean 4 Proofs"], ["sym", "Symbol Collisions"], ["gloss", "Glossary & Ledger"]]
    });
    var mdl = tm.mdl, pLean = tm.panels.lean, pSym = tm.panels.sym, pGloss = tm.panels.gloss;
    mdl.body.insertBefore(S.makeEl("p", "stoch-bm-local-note", null, "Contract §II Notice: External machine-checked verification artifacts do not override manuscript chapters; chapters govern where definitions meet sources."), tm.tabs);

    mdl.open(opener);
    pLean.textContent = "Loading provenance.json...";
    S.fetchJson("provenance.json").then(function (data) {
      var ch = S.getChapterNum();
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

  S.registerFeature("provenance", { openProofs: openProofs, loadProv: function () { return S.fetchJson("provenance.json"); } });
  S.fetchJson("provenance.json").then(enhanceInlineCitations).catch(function () {});
})();
