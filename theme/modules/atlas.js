(function () {
  "use strict";
  var S = window.__stochShell;
  if (!S) return;

  var VISIT_KEY = "stoch-visited-v1";
  var STRATA = ["S1", "S2", "S3", "S4", "S5", "S6", "S7"];
  var state = { graphMode: "g1", siteFilter: "", doorFilter: "", selected: "S1R1", data: null, dataLang: "" };
  var atlasCacheLang = "", atlasCachePromise = null;

  function hasUnsafeProtoKey(obj) {
    return !!obj && typeof obj === "object" && (Object.prototype.hasOwnProperty.call(obj, "__proto__") || Object.prototype.hasOwnProperty.call(obj, "constructor") || Object.prototype.hasOwnProperty.call(obj, "prototype"));
  }

  function mergeAtlasOverlay(base, overlay) {
    if (!base || !overlay || typeof overlay !== "object" || Array.isArray(overlay) || hasUnsafeProtoKey(overlay)) return base;
    var out = Object.assign({}, base);
    if (Array.isArray(base.orders) && overlay.orders && typeof overlay.orders === "object" && !Array.isArray(overlay.orders) && !hasUnsafeProtoKey(overlay.orders)) {
      out.orders = base.orders.map(function (o) {
        var ov = o && Object.prototype.hasOwnProperty.call(overlay.orders, o.order) ? overlay.orders[o.order] : null;
        if (!ov || typeof ov !== "object" || Array.isArray(ov) || hasUnsafeProtoKey(ov)) return o;
        var no = Object.assign({}, o);
        if (typeof ov.name === "string" && ov.name.trim()) no.name = ov.name;
        if (typeof ov.regime === "string" && ov.regime.trim()) no.regime = ov.regime;
        return no;
      });
    }
    if (Array.isArray(base.doors) && overlay.doors && typeof overlay.doors === "object" && !Array.isArray(overlay.doors) && !hasUnsafeProtoKey(overlay.doors)) {
      out.doors = base.doors.map(function (d) {
        var title = d && Object.prototype.hasOwnProperty.call(overlay.doors, d.id) ? overlay.doors[d.id] : null;
        return (typeof title === "string" && title.trim()) ? Object.assign({}, d, { title: title }) : d;
      });
    }
    if (Array.isArray(base.timeline) && overlay.timeline && typeof overlay.timeline === "object" && !Array.isArray(overlay.timeline) && !hasUnsafeProtoKey(overlay.timeline)) {
      out.timeline = base.timeline.map(function (w) {
        var ovW = w && Object.prototype.hasOwnProperty.call(overlay.timeline, w.site) ? overlay.timeline[w.site] : null;
        if (!ovW || typeof ovW !== "object" || Array.isArray(ovW) || hasUnsafeProtoKey(ovW)) return w;
        var nw = Object.assign({}, w);
        if (typeof ovW.title === "string" && ovW.title.trim()) nw.title = ovW.title;
        if (typeof ovW.note === "string" && ovW.note.trim()) nw.note = ovW.note;
        return nw;
      });
    }
    return out;
  }

  function loadAtlas() {
    var lang = typeof S.getCurrentLang === "function" ? S.getCurrentLang() : "en";
    if (atlasCachePromise && atlasCacheLang === lang) return atlasCachePromise;
    atlasCacheLang = lang;
    var ovP = (lang && lang !== "en")
      ? S.fetchJson("atlas." + lang + ".json").catch(function () { return null; })
      : Promise.resolve(null);
    atlasCachePromise = Promise.all([S.fetchJson("atlas.json"), ovP]).then(function (pair) {
      return mergeAtlasOverlay(pair[0], pair[1]);
    }).catch(function (err) {
      atlasCachePromise = null;
      throw err;
    });
    return atlasCachePromise;
  }

  function readVisited() {
    var v = S.readJson(VISIT_KEY, {});
    return v && typeof v === "object" && !Array.isArray(v) ? v : {};
  }

  function recordCurrentVisit() {
    var n = S.getChapterNum();
    if (n >= 0) { var v = readVisited(); v[String(n).padStart(2, "0")] = 1; S.writeJson(VISIT_KEY, v); }
  }

  function computeCone(orderId, byOrder) {
    var seen = {}, stack = [orderId];
    while (stack.length) {
      var cur = stack.pop();
      if (seen[cur]) continue;
      seen[cur] = true;
      var node = byOrder[cur];
      if (node && node.parents) node.parents.forEach(function (p) { if (!seen[p]) stack.push(p); });
    }
    return seen;
  }

  function openAtlas(opener, focusArg) {
    var initialTab = "dual";
    var isLegacyQuotient = /-s[1-7]-r[1-5]-/i.test(S.getCurrentPageFile() || "");
    function orderCh(o, legacy) {
      if (legacy) return o.ch;
      var m = String(o.file || "").match(/^(\d{2,3})-/);
      return m ? parseInt(m[1], 10) : o.ch;
    }
    function orderRow(o) {
      var m = String(o.order || "").match(/R([1-5])$/i);
      return m ? parseInt(m[1], 10) - 1 : (o.ch - 56) % 5;
    }
    if (focusArg && /^S[1-7]R[1-5]$/i.test(focusArg)) state.selected = focusArg.toUpperCase();
    else {
      var n = S.getChapterNum();
      if (isLegacyQuotient && n >= 56 && n <= 90) {
        var qidx = n - 56;
        state.selected = "S" + (Math.floor(qidx / 5) + 1) + "R" + ((qidx % 5) + 1);
      } else if (!isLegacyQuotient && ((n >= 51 && n <= 64) || (n >= 91 && n <= 104))) initialTab = "horizon";
    }
    var tm = S.createTabbedModal({
      id: "stoch-atlas-dialog", title: S.mt("atlasTitle", "35-Quotient Dual Atlas"), cls: "stoch-wide-modal", opener: opener,
      initialTab: initialTab, tabs: [["dual", S.mt("atlasTabDual", "Appendix B: G1 DAG / J(7,3)")], ["horizon", S.mt("atlasTabHorizon", "Books VII–VIII: Horizon")]]
    });
    var mdl = tm.mdl, pDual = tm.panels.dual, pHorizon = tm.panels.horizon;

    var ctrl = S.makeEl("div", "stoch-atlas-controls");
    var gSeg = S.makeSegRow({
      items: [["g1", "G1 DAG (83)"], ["j73", S.mt("atlasProj", "P7□J(7,3) Projection")], ["both", S.mt("atlasBoth", "Both")]],
      activeId: state.graphMode,
      onSelect: function (id) { state.graphMode = id; renderAll(); }
    });
    ctrl.appendChild(gSeg.el);

    var siteSel = S.makeEl("select", "stoch-atlas-select", { "aria-label": S.mt("atlasFilterSite", "Filter guard site") });
    siteSel.appendChild(S.makeEl("option", null, { value: "" }, S.mt("atlasAllSites", "All sites (T1–T7)")));
    ["T1", "T2", "T3", "T4", "T5", "T6", "T7"].forEach(function (ts) { siteSel.appendChild(S.makeEl("option", null, { value: ts }, ts)); });
    siteSel.value = state.siteFilter;
    siteSel.addEventListener("change", function () { state.siteFilter = siteSel.value; renderAll(); });
    ctrl.appendChild(siteSel);

    var doorSel = S.makeEl("select", "stoch-atlas-select", { "aria-label": S.mt("atlasFilterRoom", "Filter door") });
    doorSel.addEventListener("change", function () { state.doorFilter = doorSel.value; renderAll(); });
    function populateDoors(data) {
      doorSel.innerHTML = "";
      doorSel.appendChild(S.makeEl("option", null, { value: "" }, S.mt("atlasAllRooms", "All 7 Stratum Rooms")));
      (data && data.doors ? data.doors : []).forEach(function (dr) { doorSel.appendChild(S.makeEl("option", null, { value: dr.id }, dr.title)); });
      doorSel.value = state.doorFilter;
    }
    populateDoors(state.data);
    ctrl.appendChild(doorSel);

    var clearBtn = S.makeEl("button", "stoch-bm-mini-btn", { type: "button", hidden: "hidden" }, S.mt("atlasClearFilters", "Clear filters"));
    clearBtn.addEventListener("click", function () {
      state.siteFilter = ""; state.doorFilter = "";
      siteSel.value = ""; doorSel.value = "";
      renderAll();
    });
    ctrl.appendChild(clearBtn);

    var legendBar = S.makeEl("div", "stoch-atlas-legend");
    var layout = S.makeEl("div", "stoch-atlas-layout");
    var leftCol = S.makeEl("div", "stoch-atlas-main");
    var svgWrap = S.makeEl("div", "stoch-atlas-canvas");
    var detailBox = S.makeEl("div", "stoch-atlas-detail");
    leftCol.appendChild(svgWrap); leftCol.appendChild(legendBar);
    layout.appendChild(leftCol); layout.appendChild(detailBox);
    pDual.appendChild(ctrl); pDual.appendChild(layout);

    function renderAll() {
      var data = state.data;
      if (!data) return;
      clearBtn.hidden = !(state.siteFilter || state.doorFilter);
      var hadFocus = svgWrap.contains(document.activeElement);
      svgWrap.innerHTML = "";
      var byOrder = {};
      data.orders.forEach(function (o) { byOrder[o.order] = o; });
      var cone = computeCone(state.selected, byOrder);
      var visited = readVisited();
      var fileCount = Object.create(null);
      data.orders.forEach(function (o) {
        var fk = String(o.file || "");
        if (fk) fileCount[fk] = (fileCount[fk] || 0) + 1;
      });
      var isOrderVisited = function (o) {
        if (isLegacyQuotient) return !!visited[String(orderCh(o, true)).padStart(2, "0")];
        if (visited[o.order]) return true;
        var fk = String(o.file || "");
        return fk && fileCount[fk] === 1 ? !!visited[String(orderCh(o, false)).padStart(2, "0")] : false;
      };
      var visitedCount = 0;
      data.orders.forEach(function (o) { if (isOrderVisited(o)) visitedCount++; });

      legendBar.innerHTML = "";
      [
        ["dag", S.mt("atlasLegendDag", "G1 DAG")],
        ["cone", S.mt("atlasLegendCone", "Cone")],
        ["j73", S.mt("atlasLegendJ73", "J(7,3)")],
        ["visited", S.mt("atlasLegendVisited", "Visited")]
      ].forEach(function (lg) {
        var sp = S.makeEl("span", "stoch-atlas-legend-item");
        sp.appendChild(S.makeEl("span", "stoch-atlas-swatch is-" + lg[0], { "aria-hidden": "true" }));
        sp.appendChild(document.createTextNode(lg[1]));
        legendBar.appendChild(sp);
      });
      legendBar.appendChild(S.makeEl("span", "stoch-bm-local-note stoch-atlas-progress", null, S.mt("atlasVisitedProgress", "Visited: {v}/35", visitedCount)));

      var doorOrders = null;
      if (state.doorFilter) {
        data.doors.forEach(function (d) { if (d.id === state.doorFilter) { doorOrders = {}; d.orders.forEach(function (x) { doorOrders[x] = true; }); } });
      }

      var pos = {};
      data.orders.forEach(function (o, idx) {
        var col = STRATA.indexOf(o.stratum), row = orderRow(o);
        pos[o.order] = { x: 64 + col * 112, y: 46 + row * 68 };
      });

      var svg = S.svgEl("svg", { viewBox: "0 0 800 370", class: "stoch-atlas-svg", role: "img", "aria-label": S.mt("atlasGraphAria", "35-Quotient Graph") });
      STRATA.forEach(function (st, i) {
        svg.appendChild(S.svgEl("text", { x: 64 + i * 112, y: 18, "text-anchor": "middle", class: "stoch-atlas-col-lbl" }, st));
      });

      if (state.graphMode === "j73" || state.graphMode === "both") {
        data.j73Edges.forEach(function (e) {
          var p1 = pos[e.a], p2 = pos[e.b];
          if (!p1 || !p2) return;
          var hit = e.a === state.selected || e.b === state.selected;
          svg.appendChild(S.svgEl("line", {
            x1: p1.x, y1: p1.y, x2: p2.x, y2: p2.y,
            class: "stoch-atlas-edge " + (e.lateral ? "is-lateral" : "is-comp") + (hit ? " is-active" : "")
          }));
        });
      }
      if (state.graphMode === "g1" || state.graphMode === "both") {
        data.g1Edges.forEach(function (e) {
          var p1 = pos[e[0]], p2 = pos[e[1]];
          if (!p1 || !p2) return;
          var inCone = !!(cone[e[0]] && cone[e[1]]);
          svg.appendChild(S.svgEl("line", {
            x1: p1.x, y1: p1.y, x2: p2.x, y2: p2.y,
            class: "stoch-atlas-edge is-g1" + (inCone ? " is-cone" : "")
          }));
        });
      }

      data.orders.forEach(function (o) {
        var pt = pos[o.order];
        if (!pt) return;
        var col = STRATA.indexOf(o.stratum);
        var row = orderRow(o);
        var isSel = o.order === state.selected;
        var matchSite = !state.siteFilter || o.triple.indexOf(state.siteFilter) !== -1;
        var matchDoor = !doorOrders || !!doorOrders[o.order];
        var active = matchSite && matchDoor;
        var g = S.svgEl("g", {
          class: "stoch-atlas-node" + (isSel ? " is-selected" : "") + (cone[o.order] ? " is-in-cone" : "") + (!active ? " is-dim" : ""),
          "data-primary": o.primary, "data-order": o.order,
          tabindex: isSel ? "0" : "-1", role: "button", "aria-pressed": isSel ? "true" : "false", "aria-label": o.order + " " + o.name
        });
        g.appendChild(S.svgEl("circle", { cx: pt.x, cy: pt.y, r: isSel ? 21 : 17 }));
        g.appendChild(S.svgEl("text", { x: pt.x, y: pt.y + 4, "text-anchor": "middle", class: "stoch-atlas-node-lbl" }, o.order));
        if (isOrderVisited(o)) g.appendChild(S.svgEl("circle", { cx: pt.x + 14, cy: pt.y - 12, r: 3.5, class: "stoch-atlas-visited" }));
        g.addEventListener("click", function () { state.selected = o.order; renderAll(); });
        g.addEventListener("keydown", function (ev) {
          var nextCol = col, nextRow = row, moved = false;
          if (ev.key === "ArrowRight") { nextCol = (col + 1) % 7; moved = true; }
          else if (ev.key === "ArrowLeft") { nextCol = (col + 6) % 7; moved = true; }
          else if (ev.key === "ArrowDown") { nextRow = (row + 1) % 5; moved = true; }
          else if (ev.key === "ArrowUp") { nextRow = (row + 4) % 5; moved = true; }
          else if (ev.key === "Home") { nextCol = 0; nextRow = 0; moved = true; }
          else if (ev.key === "End") { nextCol = 6; nextRow = 4; moved = true; }
          else if (ev.key === "Enter" || ev.key === " ") {
            ev.preventDefault(); ev.stopPropagation();
            state.selected = o.order; renderAll();
            return;
          }
          if (moved) {
            ev.preventDefault(); ev.stopPropagation();
            var nextId = "S" + (nextCol + 1) + "R" + (nextRow + 1);
            if (byOrder[nextId]) {
              state.selected = nextId;
              renderAll();
            }
          }
        });
        svg.appendChild(g);
      });
      svgWrap.appendChild(svg);
      if (hadFocus) {
        var focusNode = svg.querySelector('[data-order="' + state.selected + '"]');
        if (focusNode && typeof focusNode.focus === "function") focusNode.focus();
      }

      var sel = byOrder[state.selected];
      detailBox.innerHTML = "";
      if (sel) {
        var coneList = Object.keys(cone).sort();
        var selCh = orderCh(sel, false);
        detailBox.appendChild(S.makeEl("h4", null, null, sel.order + " (" + S.mt("atlasChShort", "Ch. {v}", selCh) + ") · " + sel.name));
        var tripleRow = S.makeEl("div", "stoch-atlas-triples");
        sel.triple.forEach(function (ts) {
          tripleRow.appendChild(S.makeEl("span", "stoch-mm-chip" + (ts === sel.primary ? " is-primary" : ""), { "data-site": ts }, ts + (ts === sel.primary ? "*" : "")));
        });
        detailBox.appendChild(tripleRow);
        detailBox.appendChild(S.makeEl("p", "stoch-bm-local-note", null, S.mt("atlasStratum", "Stratum") + " " + sel.stratum + " · " + S.mt("atlasAnchor", "Anchor") + " " + sel.primary + "* · " + S.mt("atlasFiber", "Fiber") + " " + (sel.fiber || "-") + " (" + (sel.endo !== undefined ? sel.endo + "/" + sel.exo : "") + ") · " + sel.regime));
        detailBox.appendChild(S.makeEl("p", "stoch-bm-local-note", null, "Cone(" + sel.order + "): " + S.mt("atlasQuotients", "{v} quotients", coneList.length)));
        var coneRow = S.makeEl("div", "stoch-atlas-cone-chips");
        coneList.forEach(function (cid) {
          var cb = S.makeEl("button", "stoch-bm-mini-btn" + (cid === sel.order ? " is-active" : ""), { type: "button", "aria-pressed": cid === sel.order ? "true" : "false" }, cid);
          cb.addEventListener("click", function () { state.selected = cid; renderAll(); });
          coneRow.appendChild(cb);
        });
        detailBox.appendChild(coneRow);
        var go = S.makeEl("a", "stoch-quote-action-btn is-primary", { href: S.chapterHref(sel.file) }, S.mt("atlasOpenCh", "Open Ch. {v} →", selCh));
        go.addEventListener("click", function () {
          if (!isLegacyQuotient) {
            var v = readVisited();
            v[sel.order] = 1;
            S.writeJson(VISIT_KEY, v);
          }
          mdl.close();
        });
        detailBox.appendChild(go);
      }

      var curCh = S.getChapterNum();
      pHorizon.innerHTML = "";
      var hGrid = S.makeEl("div", "stoch-horizon-grid");
      data.timeline.forEach(function (w) {
        var isHere = curCh === w.laminar || curCh === w.superposed;
        var card = S.makeEl("div", "stoch-bm-item stoch-horizon-card" + (isHere ? " is-relevant" : ""), { "data-site": w.site });
        var head = S.makeEl("div", "stoch-horizon-card-head");
        head.appendChild(S.makeEl("span", "stoch-mm-chip is-primary", { "data-site": w.site }, w.site));
        head.appendChild(S.makeEl("strong", null, null, w.window + " · " + w.title));
        card.appendChild(head);
        card.appendChild(S.makeEl("p", "stoch-bm-local-note", null, w.note));
        var links = S.makeEl("div", "stoch-quote-seg-row");
        var isCanon = w.laminar < 65;
        var a1 = S.makeEl("a", "stoch-bm-mini-btn", { href: S.chapterHref(w.laminarFile) }, isCanon ? S.mt("atlasBookVIILaminar", "Book VII · Ch. {v} (Laminar)", w.laminar) : S.mt("atlasLaminar", "Part VI · Ch. {v} (Laminar)", w.laminar));
        var a2 = S.makeEl("a", "stoch-bm-mini-btn", { href: S.chapterHref(w.superFile) }, isCanon ? S.mt("atlasBookVIIISuper", "Book VIII · Ch. {v} (Superposed)", w.superposed) : S.mt("atlasSuperposed", "Part VII · Ch. {v} (Superposed)", w.superposed));
        a1.addEventListener("click", function () { mdl.close(); });
        a2.addEventListener("click", function () { mdl.close(); });
        links.appendChild(a1); links.appendChild(a2);
        card.appendChild(links); hGrid.appendChild(card);
      });
      pHorizon.appendChild(hGrid);
    }

    mdl.open(opener);
    var curLang = typeof S.getCurrentLang === "function" ? S.getCurrentLang() : "en";
    if (state.data && state.dataLang === curLang) { renderAll(); return; }
    svgWrap.textContent = S.mt("atlasLoading", "Loading 35-quotient graph...");
    loadAtlas().then(function (d) {
      state.data = d;
      state.dataLang = curLang;
      populateDoors(d);
      renderAll();
    }).catch(function () { svgWrap.textContent = S.mt("atlasLoadErr", "Could not load atlas.json"); });
  }

  if (S.onStorageReady) S.onStorageReady(recordCurrentVisit);
  else recordCurrentVisit();
  S.registerFeature("atlas", { openAtlas: openAtlas, recordCurrentVisit: recordCurrentVisit, loadAtlas: loadAtlas, mergeAtlasOverlay: mergeAtlasOverlay });
})();
