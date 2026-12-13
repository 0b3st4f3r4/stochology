(function () {
  "use strict";
  var S = window.__stochShell;
  if (!S) return;

  var VISIT_KEY = "stoch-visited-v1";
  var STRATA = ["S1", "S2", "S3", "S4", "S5", "S6", "S7"];
  var state = { graphMode: "g1", siteFilter: "", doorFilter: "", selected: "S1R1", data: null };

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
    if (focusArg && /^S[1-7]R[1-5]$/i.test(focusArg)) state.selected = focusArg.toUpperCase();
    else {
      var n = S.getChapterNum();
      if (n >= 51 && n <= 85) {
        var qidx = n - 51;
        state.selected = "S" + (Math.floor(qidx / 5) + 1) + "R" + ((qidx % 5) + 1);
      } else if (n >= 86 && n <= 99) initialTab = "horizon";
    }
    var tm = S.createTabbedModal({
      id: "stoch-atlas-dialog", title: S.mt("atlasTitle", "35-Quotient Dual Atlas"), cls: "stoch-wide-modal", opener: opener,
      initialTab: initialTab, tabs: [["dual", "Part V: G1 DAG / J(7,3)"], ["horizon", "Parts VI–VII: Horizon"]]
    });
    var mdl = tm.mdl, pDual = tm.panels.dual, pHorizon = tm.panels.horizon;

    var ctrl = S.makeEl("div", "stoch-atlas-controls");
    var gSeg = S.makeSegRow({
      items: [["g1", "G1 DAG (83)"], ["j73", "P7□J(7,3) Projection"], ["both", "Both"]],
      activeId: state.graphMode,
      onSelect: function (id) { state.graphMode = id; renderAll(); }
    });
    ctrl.appendChild(gSeg.el);

    var siteSel = S.makeEl("select", "stoch-atlas-select", { "aria-label": "Filter guard site" });
    siteSel.appendChild(S.makeEl("option", null, { value: "" }, "All sites (T1–T7)"));
    ["T1", "T2", "T3", "T4", "T5", "T6", "T7"].forEach(function (ts) { siteSel.appendChild(S.makeEl("option", null, { value: ts }, ts)); });
    siteSel.value = state.siteFilter;
    siteSel.addEventListener("change", function () { state.siteFilter = siteSel.value; renderAll(); });
    ctrl.appendChild(siteSel);

    var doorSel = S.makeEl("select", "stoch-atlas-select", { "aria-label": "Filter door" });
    doorSel.addEventListener("change", function () { state.doorFilter = doorSel.value; renderAll(); });
    function populateDoors(data) {
      doorSel.innerHTML = "";
      doorSel.appendChild(S.makeEl("option", null, { value: "" }, "All 7 Stratum Rooms"));
      (data && data.doors ? data.doors : []).forEach(function (dr) { doorSel.appendChild(S.makeEl("option", null, { value: dr.id }, dr.title)); });
      doorSel.value = state.doorFilter;
    }
    populateDoors(state.data);
    ctrl.appendChild(doorSel);

    var layout = S.makeEl("div", "stoch-atlas-layout");
    var svgWrap = S.makeEl("div", "stoch-atlas-canvas");
    var detailBox = S.makeEl("div", "stoch-atlas-detail");
    layout.appendChild(svgWrap); layout.appendChild(detailBox);
    pDual.appendChild(ctrl); pDual.appendChild(layout);

    function renderAll() {
      var data = state.data;
      if (!data) return;
      var hadFocus = svgWrap.contains(document.activeElement);
      svgWrap.innerHTML = "";
      var byOrder = {};
      data.orders.forEach(function (o) { byOrder[o.order] = o; });
      var cone = computeCone(state.selected, byOrder);
      var visited = readVisited();

      var doorOrders = null;
      if (state.doorFilter) {
        data.doors.forEach(function (d) { if (d.id === state.doorFilter) { doorOrders = {}; d.orders.forEach(function (x) { doorOrders[x] = true; }); } });
      }

      var pos = {};
      data.orders.forEach(function (o, idx) {
        var col = STRATA.indexOf(o.stratum), row = (o.ch - 51) % 5;
        pos[o.order] = { x: 64 + col * 112, y: 46 + row * 68 };
      });

      var svg = S.svgEl("svg", { viewBox: "0 0 800 370", class: "stoch-atlas-svg", role: "img", "aria-label": "35-Quotient Graph" });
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
        var row = (o.ch - 51) % 5;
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
        if (visited[String(o.ch)]) g.appendChild(S.svgEl("circle", { cx: pt.x + 14, cy: pt.y - 12, r: 3.5, class: "stoch-atlas-visited" }));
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
        detailBox.appendChild(S.makeEl("h4", null, null, sel.order + " (Ch. " + sel.ch + ") · " + sel.name));
        var tripleRow = S.makeEl("div", "stoch-atlas-triples");
        sel.triple.forEach(function (ts) {
          tripleRow.appendChild(S.makeEl("span", "stoch-mm-chip" + (ts === sel.primary ? " is-primary" : ""), { "data-site": ts }, ts + (ts === sel.primary ? "*" : "")));
        });
        detailBox.appendChild(tripleRow);
        detailBox.appendChild(S.makeEl("p", "stoch-bm-local-note", null, "Stratum " + sel.stratum + " · Anchor " + sel.primary + "* · Fiber " + (sel.fiber || "-") + " triples (" + (sel.endo !== undefined ? sel.endo + "/" + sel.exo : "") + ") · " + sel.regime));
        detailBox.appendChild(S.makeEl("p", "stoch-bm-local-note", null, "Cone(" + sel.order + "): " + coneList.length + " quotients (" + coneList.join(", ") + ")"));
        var go = S.makeEl("a", "stoch-quote-action-btn is-primary", { href: S.chapterHref(sel.file) }, "Open Ch. " + sel.ch + " →");
        go.addEventListener("click", function () { mdl.close(); });
        detailBox.appendChild(go);
      }

      pHorizon.innerHTML = "";
      var hGrid = S.makeEl("div", "stoch-horizon-grid");
      data.timeline.forEach(function (w) {
        var card = S.makeEl("div", "stoch-bm-item stoch-horizon-card", { "data-site": w.site });
        var head = S.makeEl("div", "stoch-horizon-card-head");
        head.appendChild(S.makeEl("span", "stoch-mm-chip is-primary", { "data-site": w.site }, w.site));
        head.appendChild(S.makeEl("strong", null, null, w.window + " · " + w.title));
        card.appendChild(head);
        card.appendChild(S.makeEl("p", "stoch-bm-local-note", null, w.note));
        var links = S.makeEl("div", "stoch-quote-seg-row");
        var a1 = S.makeEl("a", "stoch-bm-mini-btn", { href: S.chapterHref(w.laminarFile) }, "Part VI · Ch. " + w.laminar + " (Laminar)");
        var a2 = S.makeEl("a", "stoch-bm-mini-btn", { href: S.chapterHref(w.superFile) }, "Part VII · Ch. " + w.superposed + " (Superposed)");
        links.appendChild(a1); links.appendChild(a2);
        card.appendChild(links); hGrid.appendChild(card);
      });
      pHorizon.appendChild(hGrid);
    }

    mdl.open(opener);
    if (state.data) { renderAll(); return; }
    svgWrap.textContent = "Loading 35-order graph...";
    S.fetchJson("atlas.json").then(function (d) {
      state.data = d;
      populateDoors(d);
      renderAll();
    }).catch(function () { svgWrap.textContent = "Could not load atlas.json"; });
  }

  if (S.onStorageReady) S.onStorageReady(recordCurrentVisit);
  else recordCurrentVisit();
  S.registerFeature("atlas", { openAtlas: openAtlas, recordCurrentVisit: recordCurrentVisit });
})();
