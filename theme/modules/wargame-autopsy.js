(function () {
  "use strict";
  var S = window.__stochShell;
  if (!S) return;

  var VAULT_KEY = "stoch-autopsies-v1", SAFE_PAGE_FILE_RE = /^[a-z0-9][a-z0-9._-]*\.html$/;
  var SAFE_DOI_RE = /^https?:\/\//i, SHA256_RE = /^[0-9a-f]{64}$/i, ARENA_ID_RE = /^a[1-8]$/;
  var SITES = ["T1", "T2", "T3", "T4", "T5", "T6", "T7"];
  var diagCache = new WeakMap();

  function hasUnsafeProtoKey(obj) {
    return !!obj && typeof obj === "object" && (Object.prototype.hasOwnProperty.call(obj, "__proto__") || Object.prototype.hasOwnProperty.call(obj, "constructor") || Object.prototype.hasOwnProperty.call(obj, "prototype"));
  }

  function safeSig(triples) {
    try { return Array.isArray(triples) ? JSON.stringify(triples) : null; } catch (e) { return null; }
  }

  function fmtMetric(v) { var s = String(v); return s === "-1" ? "Missing (-1)" : s; }

  function axisProp(axis) {
    var a = String(axis || "");
    if (a.indexOf("Epistemic") !== -1) return "Collapse Proposition 1 · Blind Undersizing";
    if (a.indexOf("Vital") !== -1) return "Collapse Proposition 2 · Impotent Lucidity";
    if (a.indexOf("Governance") !== -1) return "Collapse Proposition 3 · Capture & Pillaging";
    return null;
  }

  function classifyCollapse(diag, session) {
    if (!diag || diag.err) return "Unparsable Trajectory";
    if (diag.absorbed && String(diag.ruinStep) === "0") return "Absorbed at Initial Step (t = 0) — Vital Ruin";
    var sEpi = String(diag.sEpi), sVital = String(diag.sVital), sGov = String(diag.sGov), th = String(diag.thetaBasin);
    if (sEpi === "-1" || (!diag.absorbed && sVital === "-1") || sGov === "-1" || th === "-1" || (diag.bindingAxis === "None" && !diag.absorbed && String(diag.ruinStep) !== "0")) {
      return "Indeterminate — Missing Axis / Incomplete Fold";
    }
    var basin = th === "0" || !!(session && session.basinBreached);
    var axes = Array.isArray(diag.bindingAxes) && diag.bindingAxes.length ? diag.bindingAxes.map(String) : (diag.bindingAxis && diag.bindingAxis !== "None" ? [String(diag.bindingAxis)] : []);
    if (basin && diag.absorbed) return "Cross-Perimeter Basin Displacement + Collapse Proposition 2 · Impotent Lucidity" + (axes.length ? " (" + axes.join(" & ") + ")" : "");
    if (basin) return "Cross-Perimeter Basin Displacement";
    if (diag.absorbed) return "Collapse Proposition 2 · Impotent Lucidity" + (axes.length ? " (" + axes.join(" & ") + ")" : "");
    var minMargin = Math.min(Number(sEpi), Number(sVital), Number(sGov));
    if (!Number.isFinite(minMargin)) return "Indeterminate — Missing Axis / Incomplete Fold";
    var base = (session && session.arena && session.arena.baseState) || {};
    var threshold = base.acceptThreshold !== undefined && Number.isFinite(Number(base.acceptThreshold)) ? Number(base.acceptThreshold) : 100000;
    var band = base.bandWidth !== undefined && Number.isFinite(Number(base.bandWidth)) ? Number(base.bandWidth) : 50000;
    if (minMargin < threshold) {
      var props = [];
      axes.forEach(function (ax) { var p = axisProp(ax); if (p && props.indexOf(p) === -1) props.push(p); });
      return props.length ? props.join(" & ") : "Collapse Proposition 2 · Impotent Lucidity";
    }
    if (minMargin < threshold + band) return "Boundary Margin — Weakest Axis: " + (axes.length ? axes.join(" & ") : "None");
    return "Viable Trajectory — Weakest Axis: " + (axes.length ? axes.join(" & ") : "None");
  }

  function buildVaultCapsule(arena, session, diag, sha) {
    if (!diag || diag.err) return null;
    var steps = session && Array.isArray(session.triples) ? session.triples.length : 0;
    if (steps > 256) return null;
    var cleanSha = typeof sha === "string" && SHA256_RE.test(sha) ? sha.toLowerCase() : "";
    var rawId = arena && typeof arena.id === "string" ? arena.id : "";
    var aid = ARENA_ID_RE.test(rawId) ? rawId : "arena";
    var sites = Array.isArray(arena && arena.defaultSites) ? arena.defaultSites.filter(function (s) { return typeof s === "string" && SITES.indexOf(s) !== -1; }).slice(0, 16) : [];
    var p1 = ("Book " + String(arena && arena.book || "?") + " (" + String(arena && arena.mode || "single") + ") sealed after " + steps + " turn(s).").slice(0, 4000);
    var p2 = ("Categorical verdict: " + classifyCollapse(diag, session) + ".").slice(0, 4000);
    var p3 = ("Binding axis: " + String(diag.bindingAxis || "None") + "; Θ_basin=" + String(diag.thetaBasin) + "; absorbed=" + (diag.absorbed ? "yes" : "no") + ".").slice(0, 4000);
    return {
      schema: "stoch-capsule-v1", id: "wg-" + aid + "-" + Date.now(), room: "general", caseId: "wargame-" + aid, alias: "",
      title: ("Wargame · " + String(arena && arena.title ? arena.title : "Arena")).slice(0, 300),
      p1: p1, p2: p2, p3: p3, sites: sites, falsifiers: [], refusals: [],
      indicatorFold: {
        csvSha256: "", steps: steps, bindingAxis: String(diag.bindingAxis || "None").slice(0, 64), absorbed: !!diag.absorbed,
        sEpi: String(diag.sEpi), sVital: String(diag.sVital), sGov: String(diag.sGov),
        thetaBasin: String(diag.thetaBasin), ruinStep: String(diag.ruinStep), terminalReserve: String(diag.terminalReserve)
      },
      sealedAt: new Date().toISOString(), sha256: cleanSha, reopenings: []
    };
  }

  function makeTile(lbl, val) {
    var tile = S.makeEl("div", "stoch-wasm-metric");
    tile.appendChild(S.makeEl("span", "stoch-wasm-metric-k", null, lbl));
    tile.appendChild(S.makeEl("strong", "stoch-wasm-metric-v", null, String(val)));
    return tile;
  }

  function saveCapsule(arena, session, diag, btn, statusEl) {
    var baseCap = buildVaultCapsule(arena, session, diag, "");
    if (!baseCap) { statusEl.textContent = "Cannot save unparsable or oversized capsule."; return; }
    btn.disabled = true; statusEl.textContent = "Sealing capsule...";
    function persist(cap) {
      var raw = S.readJson(VAULT_KEY, []);
      var list = Array.isArray(raw) ? raw.filter(function (x) { return x && typeof x === "object" && !hasUnsafeProtoKey(x); }) : [];
      list.unshift(cap); S.writeJson(VAULT_KEY, list.slice(0, 200));
      statusEl.textContent = cap.sha256 ? ("Saved to Anagnórisis Vault (" + cap.sha256.slice(0, 12) + "…).") : "Saved to Anagnórisis Vault (unattested hash: WebCrypto or anagnorisis unavailable).";
    }
    S.loadModule("anagnorisis").then(function (anag) {
      if (!anag || typeof anag.canonicalPayload !== "function" || typeof anag.sha256Hex !== "function") return persist(baseCap);
      return anag.sha256Hex(anag.canonicalPayload(baseCap)).then(function (sha) {
        baseCap.sha256 = typeof sha === "string" && SHA256_RE.test(sha) ? sha.toLowerCase() : "";
        persist(baseCap);
      });
    }).catch(function () { persist(baseCap); });
  }

  function renderAutopsy(container, session, core, mdl) {
    container.innerHTML = "";
    if (!session || session.sealed !== true) {
      container.appendChild(S.makeEl("p", "stoch-wg-brief", null, "Ex-post autopsy unlocks only after the trajectory is sealed — Reflexive Brake 4 forbids live Leontief scoring."));
      return { err: "E_NOT_SEALED" };
    }
    var sig = safeSig(session.triples), cached = diagCache.get(session), diag;
    if (sig !== null && cached && cached.sig === sig && cached.diag && !cached.diag.err) {
      diag = cached.diag;
    } else {
      diag = core && typeof core.diagnose === "function" ? core.diagnose(session.triples) : { err: "E_NO_CORE" };
      if (sig !== null && diag && !diag.err) diagCache.set(session, { sig: sig, diag: diag });
    }
    var arena = session.arena || {}, wrap = S.makeEl("div", "stoch-wg-autopsy", { "data-wg-autopsy": "ready" });
    wrap.appendChild(S.makeEl("div", "stoch-wg-collapse", null, classifyCollapse(diag, session)));
    if (diag.err) {
      wrap.appendChild(S.makeEl("p", "stoch-wg-brief", null, "Diagnostic fold error: " + diag.err));
      container.appendChild(wrap); return diag;
    }
    var grid = S.makeEl("div", "stoch-wasm-grid");
    [
      ["Binding Axis (M_Leontief)", diag.bindingAxis],
      ["Tied Axes", Array.isArray(diag.bindingAxes) && diag.bindingAxes.length ? diag.bindingAxes.join(", ") : "—"],
      ["sEpi", fmtMetric(diag.sEpi)], ["sVital", fmtMetric(diag.sVital)], ["sGov", fmtMetric(diag.sGov)], ["Θ_basin", fmtMetric(diag.thetaBasin)],
      ["Absorbed", diag.absorbed ? "Yes" : "No"], ["Ruin Step", diag.ruinStep], ["Terminal Reserve", diag.terminalReserve]
    ].forEach(function (pair) { grid.appendChild(makeTile(pair[0], pair[1])); });
    wrap.appendChild(grid);

    var chRow = S.makeEl("div", "stoch-wg-strip");
    (arena.chapters || []).forEach(function (ch) {
      if (!ch || typeof ch.file !== "string" || !SAFE_PAGE_FILE_RE.test(ch.file)) return;
      var a = S.makeEl("a", "stoch-wg-chip", { href: S.chapterHref(ch.file) }, ch.label || ch.file);
      a.addEventListener("click", function () { if (mdl && typeof mdl.close === "function") mdl.close(); });
      chRow.appendChild(a);
    });
    if (chRow.childNodes.length) wrap.appendChild(chRow);

    (arena.evidence || []).forEach(function (ev) {
      if (!ev || typeof ev !== "object") return;
      var card = S.makeEl("div", "stoch-wg-brief");
      card.appendChild(S.makeEl("strong", null, null, String(ev.source || "")));
      if (ev.claim) card.appendChild(S.makeEl("p", null, null, String(ev.claim)));
      if (ev.entry) card.appendChild(S.makeEl("p", "stoch-bm-local-note", null, String(ev.entry)));
      if (typeof ev.doi === "string" && SAFE_DOI_RE.test(ev.doi)) {
        card.appendChild(S.makeEl("a", "stoch-wg-chip", { href: ev.doi, target: "_blank", rel: "noopener noreferrer", "aria-label": "DOI for " + String(ev.source || "source") }, "DOI ↗"));
      }
      wrap.appendChild(card);
    });

    var saveRow = S.makeEl("div", "stoch-wg-strip");
    var saveBtn = S.makeEl("button", "stoch-quote-action-btn is-primary", { type: "button", "data-wg-action": "save-vault" }, "Save to Anagnórisis Vault");
    var statusEl = S.makeEl("span", "stoch-bm-local-note", { role: "status", "aria-live": "polite" });
    saveBtn.addEventListener("click", function () { saveCapsule(arena, session, diag, saveBtn, statusEl); });
    saveRow.appendChild(saveBtn); saveRow.appendChild(statusEl);
    wrap.appendChild(saveRow); container.appendChild(wrap);
    return diag;
  }

  S.registerFeature("wargame-autopsy", { renderAutopsy: renderAutopsy, classifyCollapse: classifyCollapse, buildVaultCapsule: buildVaultCapsule });
})();
