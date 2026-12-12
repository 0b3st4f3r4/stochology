(function () {
  "use strict";
  var S = window.__stochShell;
  if (!S) return;

  var VAULT_KEY = "stoch-autopsies-v1";

  function readVault() {
    try { return JSON.parse(localStorage.getItem(VAULT_KEY) || "[]") || []; } catch (e) { return []; }
  }
  function writeVault(v) {
    try { localStorage.setItem(VAULT_KEY, JSON.stringify((v || []).slice(0, 200))); } catch (e) {}
  }

  function sha256Hex(str) {
    if (window.crypto && window.crypto.subtle && window.TextEncoder) {
      return window.crypto.subtle.digest("SHA-256", new window.TextEncoder().encode(str)).then(function (buf) {
        return Array.from(new Uint8Array(buf)).map(function (b) { return b.toString(16).padStart(2, "0"); }).join("");
      });
    }
    return Promise.resolve(null);
  }

  function makeSlider(lbl, min, max, step, val, onCh) {
    var w = S.makeEl("label", "stoch-probe-slider");
    var head = S.makeEl("div", "stoch-probe-slider-head");
    var out = S.makeEl("code", null, null, String(val));
    head.appendChild(S.makeEl("span", null, null, lbl)); head.appendChild(out);
    var inp = S.makeEl("input", null, { type: "range", min: min, max: max, step: step, value: val });
    inp.addEventListener("input", function () { out.textContent = inp.value; onCh(parseFloat(inp.value)); });
    w.appendChild(head); w.appendChild(inp);
    return w;
  }

  function buildProbes(container) {
    var sel = S.makeEl("div", "stoch-quote-seg-row"), stage = S.makeEl("div", "stoch-probe-stage");
    container.appendChild(sel); container.appendChild(stage);

    function drawLeontief() {
      stage.innerHTML = "";
      var E = 0.72, V = 0.14, G = 0.85, tau = 0.25;
      var cvs = S.makeEl("canvas", "stoch-probe-canvas", { width: "640", height: "200" });
      var info = S.makeEl("div", "stoch-wasm-out");
      function upd() {
        var leo = Math.min(E, V, G), mean = (E + V + G) / 3, geom = Math.pow(E * V * G, 1 / 3), vol = Math.pow(1 - tau, 3);
        var ctx = cvs.getContext("2d"); ctx.clearRect(0, 0, 640, 200);
        [["S_epi", E, "#2563eb", 22], ["S_vital", V, "#10b981", 62], ["S_gov", G, "#e11d48", 102], ["M_Leontief", leo, "#f59e0b", 150]].forEach(function (b) {
          ctx.fillStyle = "#64748b44"; ctx.fillRect(110, b[3], 420, 24);
          ctx.fillStyle = b[2]; ctx.fillRect(110, b[3], Math.round(b[1] * 420), 24);
          ctx.fillStyle = getComputedStyle(document.documentElement).getPropertyValue("--ink") || "#16120d";
          ctx.font = "13px monospace"; ctx.fillText(b[0], 10, b[3] + 17); ctx.fillText(b[1].toFixed(2), 542, b[3] + 17);
        });
        ctx.strokeStyle = "#e11d48"; ctx.lineWidth = 2; var tx = 110 + Math.round(tau * 420);
        ctx.beginPath(); ctx.moveTo(tx, 10); ctx.lineTo(tx, 186); ctx.stroke();
        info.textContent = "M_Leontief=" + leo.toFixed(3) + " (" + (leo < tau ? "BELOW τ" : "OK") + ") vs Arithmetic Mean=" + mean.toFixed(3) + " (hides collapse!) · Geom=" + geom.toFixed(3) + " · Orthant Vol (1-τ)³=" + vol.toFixed(3);
      }
      stage.appendChild(makeSlider("S_epi", 0, 1, 0.01, E, function (v) { E = v; upd(); }));
      stage.appendChild(makeSlider("S_vital", 0, 1, 0.01, V, function (v) { V = v; upd(); }));
      stage.appendChild(makeSlider("S_gov", 0, 1, 0.01, G, function (v) { G = v; upd(); }));
      stage.appendChild(makeSlider("Threshold τ", 0.05, 0.6, 0.01, tau, function (v) { tau = v; upd(); }));
      stage.appendChild(cvs); stage.appendChild(info); upd();
    }

    function drawMeng() {
      stage.innerHTML = "";
      var logN = 7, rho = 0.05, f = 0.02, deff = 3.0;
      var out = S.makeEl("div", "stoch-wasm-out");
      function upd() {
        var N = Math.pow(10, logN), nEff = ((1 - f) / Math.max(1e-6, f)) / Math.max(1e-9, rho * rho) / deff;
        var naiveN = N * f / deff, sqrtRatio = Math.sqrt(Math.max(1, naiveN) / Math.max(1, nEff));
        out.textContent = "N=" + N.toExponential(0) + " · Reported sample (f*N/DEFF)=" + Math.round(naiveN).toLocaleString() + " → True Meng–Kish n_eff ≈ " + Math.round(nEff).toLocaleString() + " (effective precision illusion ×" + sqrtRatio.toFixed(1) + "; under ρ_R,Y≠0 big N magnifies bias rather than shrinking MSE).";
      }
      stage.appendChild(makeSlider("log10(Population N)", 3, 9, 0.5, logN, function (v) { logN = v; upd(); }));
      stage.appendChild(makeSlider("Data-defect ρ_R,Y", 0.005, 0.25, 0.005, rho, function (v) { rho = v; upd(); }));
      stage.appendChild(makeSlider("Sampling fraction f", 0.001, 0.2, 0.005, f, function (v) { f = v; upd(); }));
      stage.appendChild(makeSlider("Cluster DEFF", 1, 12, 0.5, deff, function (v) { deff = v; upd(); }));
      stage.appendChild(out); upd();
    }

    function drawKingman() {
      stage.innerHTML = "";
      var rho = 0.88, c2 = 2.0, Ts = 1.0, loadBits = 12, tts = 18;
      var out = S.makeEl("div", "stoch-wasm-out");
      function upd() {
        var wq = (rho / Math.max(0.01, 1 - rho)) * (c2 / 2) * Ts;
        var rhoCog = loadBits / 10.0;
        out.textContent = "E[W_q] ≈ " + wq.toFixed(2) + " units (TTR_eff=" + (wq + Ts).toFixed(2) + " vs TTS_survival=" + tts + ") · Human throughput ρ_cog = " + loadBits + "/10 bits/s = " + rhoCog.toFixed(2) + (rhoCog >= 1 ? " [COMPLIANCE-DoS SATURATION >= 10 bits/s]" : " [within ceiling]");
      }
      stage.appendChild(makeSlider("Utilization ρ", 0.2, 0.98, 0.01, rho, function (v) { rho = v; upd(); }));
      stage.appendChild(makeSlider("Variability (ca²+cs²)", 0.5, 6, 0.25, c2, function (v) { c2 = v; upd(); }));
      stage.appendChild(makeSlider("Deliberate bit load (bits/s)", 2, 24, 1, loadBits, function (v) { loadBits = v; upd(); }));
      stage.appendChild(makeSlider("TTS_survival", 4, 40, 1, tts, function (v) { tts = v; upd(); }));
      stage.appendChild(out); upd();
    }

    function drawGigerenzer() {
      stage.innerHTML = "";
      var prev = 0.07, sens = 0.33, fpRate = 0.169;
      var cvs = S.makeEl("canvas", "stoch-probe-canvas", { width: "500", height: "210" }), out = S.makeEl("div", "stoch-wasm-out");
      function upd() {
        var sick = Math.round(1000 * prev), tp = Math.round(sick * sens), fn = sick - tp;
        var healthy = 1000 - sick, fp = Math.round(healthy * fpRate), alerts = tp + fp;
        var ppv = alerts ? (100 * tp / alerts) : 0;
        var ctx = cvs.getContext("2d"); ctx.clearRect(0, 0, 500, 210);
        for (var i = 0; i < 1000; i++) {
          var col = i % 50, row = Math.floor(i / 50);
          ctx.fillStyle = i < tp ? "#10b981" : (i < sick ? "#f59e0b" : (i < sick + fp ? "#e11d48" : "#94a3b844"));
          ctx.fillRect(4 + col * 9.8, 4 + row * 9.8, 7, 7);
        }
        out.textContent = "Per 1,000 patients (Wong et al. 2021 Sepsis defaults): Sick=" + sick + " (TP=" + tp + " green, FN=" + fn + " amber) · False Alerts (FP)=" + fp + " crimson · PPV = " + tp + "/" + alerts + " = " + ppv.toFixed(1) + "%.";
      }
      stage.appendChild(makeSlider("Prevalence", 0.01, 0.30, 0.01, prev, function (v) { prev = v; upd(); }));
      stage.appendChild(makeSlider("Sensitivity", 0.10, 0.99, 0.01, sens, function (v) { sens = v; upd(); }));
      stage.appendChild(makeSlider("False Positive Rate", 0.01, 0.40, 0.01, fpRate, function (v) { fpRate = v; upd(); }));
      stage.appendChild(cvs); stage.appendChild(out); upd();
    }

    function drawFde() {
      stage.innerHTML = "";
      var aVal = "B", bVal = "N";
      var rowA = S.makeEl("div", "stoch-quote-seg-row"), rowB = S.makeEl("div", "stoch-quote-seg-row"), out = S.makeEl("div", "stoch-wasm-out");
      var ORDER = { F: [0, 1], N: [0, 0], B: [1, 1], T: [1, 0] };
      var BY_PAIR = { "0,1": "F", "0,0": "N (Unobserved / Codd A-mark)", "1,1": "B (Contradictory — Quarantined!)", "1,0": "T" };
      function upd() {
        var pa = ORDER[aVal], pb = ORDER[bVal];
        var andP = [(pa[0] & pb[0]), (pa[1] | pb[1])], orP = [(pa[0] | pb[0]), (pa[1] & pb[1])];
        out.textContent = "A=" + aVal + ", B=" + bVal + "  ⇒  A ∧_FDE B = " + BY_PAIR[andP.join(",")] + "  |  A ∨_FDE B = " + BY_PAIR[orP.join(",")] + " · Ex falso quodlibet blocked: B stays quarantined instead of exploding into global acceptance.";
      }
      [["A", function (v) { aVal = v; upd(); }, rowA], ["B", function (v) { bVal = v; upd(); }, rowB]].forEach(function (cfg) {
        cfg[2].appendChild(S.makeEl("span", "stoch-quote-ctrl-label", null, cfg[0] + ":"));
        ["T", "F", "N", "B"].forEach(function (val) {
          var bt = S.makeEl("button", "stoch-quote-seg-btn", { type: "button" }, val);
          bt.addEventListener("click", function () { cfg[1](val); });
          cfg[2].appendChild(bt);
        });
      });
      stage.appendChild(rowA); stage.appendChild(rowB); stage.appendChild(out); upd();
    }

    var PROBES = [["Leontief (Ch.41)", drawLeontief], ["Meng/Manski (Ch.45)", drawMeng], ["Kingman/10bps (Ch.95)", drawKingman], ["Sepsis Grid (Ch.36)", drawGigerenzer], ["FDE/Codd Null (L06)", drawFde]];
    var pBtns = [];
    PROBES.forEach(function (pr, idx) {
      var b = S.makeEl("button", "stoch-quote-seg-btn", { type: "button", "aria-pressed": idx === 0 ? "true" : "false" }, pr[0]);
      b.addEventListener("click", function () { pBtns.forEach(function (x) { x.setAttribute("aria-pressed", x === b ? "true" : "false"); }); pr[1](); });
      pBtns.push(b); sel.appendChild(b);
    });
    drawLeontief();
  }

  function buildAutopsyStudio(container) {
    container.innerHTML = "";
    container.appendChild(S.makeEl("p", "stoch-bm-local-note", null, "Qualitative Pre-Registration & Autopsy (Reflexive Brake 4: zero numerical scores). Sealed offline with WebCrypto SHA-256."));

    var titleI = S.makeEl("input", "stoch-filter-input", { type: "text", placeholder: "Case / Decision Frame Title (ex-ante t < t_disp)" });
    var p1I = S.makeEl("input", "stoch-filter-input", { type: "text", placeholder: "P1 World: Vital floor / physical buffer / TTS vs TTR" });
    var p2I = S.makeEl("input", "stoch-filter-input", { type: "text", placeholder: "P2 Archive: Missingness / selection / falsifiers F1–F5" });
    var p3I = S.makeEl("input", "stoch-filter-input", { type: "text", placeholder: "P3 Institution: Arrow Test / Refusals R1–R3 / liability closure" });

    var sitesRow = S.makeEl("div", "stoch-quote-seg-row"), activeSites = {};
    ["T1", "T2", "T3", "T4", "T5", "T6", "T7"].forEach(function (ts) {
      var b = S.makeEl("button", "stoch-quote-seg-btn stoch-site-toggle", { type: "button", "data-site": ts, "aria-pressed": "false" }, ts);
      b.addEventListener("click", function () { activeSites[ts] = !activeSites[ts]; b.setAttribute("aria-pressed", activeSites[ts] ? "true" : "false"); });
      sitesRow.appendChild(b);
    });

    var sealBtn = S.makeEl("button", "stoch-quote-action-btn is-primary", { type: "button" }, "Seal Ex-Ante Frame (SHA-256)");
    var listEl = S.makeEl("div", "stoch-bm-list");

    function canonicalPayload(rec) {
      return JSON.stringify({ title: rec.title, p1: rec.p1, p2: rec.p2, p3: rec.p3, sites: rec.sites, sealedAt: rec.sealedAt });
    }

    function renderVault() {
      listEl.innerHTML = "";
      var items = readVault();
      if (!items.length) { listEl.appendChild(S.makeEl("p", "stoch-bm-empty", null, "No sealed pre-registrations stored yet.")); return; }
      items.forEach(function (it) {
        var card = S.makeEl("article", "stoch-bm-item");
        var sites = Array.isArray(it.sites) ? it.sites : [];
        var shaLabel = typeof it.sha256 === "string" && it.sha256 ? it.sha256.slice(0, 24) + "…" : "unavailable";
        card.appendChild(S.makeEl("strong", null, null, (it.title || "Untitled") + (sites.length ? " · {" + sites.join(",") + "}" : "")));
        card.appendChild(S.makeEl("p", "stoch-bm-local-note", null, "Sealed " + (it.sealedAt || "—") + " · SHA-256: " + shaLabel));
        card.appendChild(S.makeEl("p", "stoch-bm-local-note", null, "P1: " + (it.p1 || "") + " | P2: " + (it.p2 || "") + " | P3: " + (it.p3 || "")));
        if (Array.isArray(it.reopenings) && it.reopenings.length) {
          it.reopenings.forEach(function (rp) {
            card.appendChild(S.makeEl("blockquote", "stoch-bm-quote", null, "[Reopened " + rp.at + "] " + rp.note));
          });
        }
        var row = S.makeEl("div", "stoch-bm-item-actions");
        var vBtn = S.makeEl("button", "stoch-bm-mini-btn", { type: "button" }, "Verify SHA");
        vBtn.addEventListener("click", function () {
          sha256Hex(canonicalPayload(it)).then(function (h) {
            if (h === null) vBtn.textContent = "⚠ Unverifiable (WebCrypto unavailable)";
            else vBtn.textContent = (typeof it.sha256 === "string" && it.sha256 && h === it.sha256) ? "✓ Valid" : "✕ Tampered";
          });
        });
        var rpBtn = S.makeEl("button", "stoch-bm-mini-btn", { type: "button" }, "+ Append Reopening");
        rpBtn.addEventListener("click", function () {
          var box = card.querySelector(".stoch-bm-note-edit");
          if (box) { box.hidden = !box.hidden; return; }
          box = S.makeEl("div", "stoch-bm-note-edit");
          var inp = S.makeEl("input", "stoch-bm-note-input", { type: "text", placeholder: "Counter-inductive reopening record (append-only)..." });
          var sv = S.makeEl("button", "stoch-bm-mini-btn", { type: "button" }, "Seal Reopening");
          sv.addEventListener("click", function () {
            if (!inp.value.trim()) return;
            var all = readVault();
            for (var k = 0; k < all.length; k++) if (all[k].id === it.id) {
              all[k].reopenings = all[k].reopenings || [];
              all[k].reopenings.push({ at: new Date().toISOString(), note: inp.value.trim() });
            }
            writeVault(all); renderVault();
          });
          box.appendChild(inp); box.appendChild(sv); card.appendChild(box); inp.focus();
        });
        var del = S.makeEl("button", "stoch-bm-mini-btn stoch-bm-del-btn", { type: "button" }, "✕");
        del.addEventListener("click", function () { writeVault(readVault().filter(function (x) { return x.id !== it.id; })); renderVault(); });
        row.appendChild(vBtn); row.appendChild(rpBtn); row.appendChild(del); card.appendChild(row);
        listEl.appendChild(card);
      });
    }

    sealBtn.addEventListener("click", function () {
      var ttl = (titleI.value || "").trim();
      if (!ttl) { titleI.focus(); return; }
      var rec = {
        id: "aut-" + Date.now(), title: ttl, p1: p1I.value.trim(), p2: p2I.value.trim(), p3: p3I.value.trim(),
        sites: Object.keys(activeSites).filter(function (k) { return activeSites[k]; }).sort(),
        sealedAt: new Date().toISOString(), sha256: "", reopenings: []
      };
      sha256Hex(canonicalPayload(rec)).then(function (h) {
        rec.sha256 = h || "";
        var all = readVault(); all.unshift(rec); writeVault(all);
        titleI.value = p1I.value = p2I.value = p3I.value = "";
        renderVault();
      });
    });

    [titleI, p1I, p2I, p3I, sitesRow, sealBtn, listEl].forEach(function (el) { container.appendChild(el); });
    renderVault();
  }

  function openAnagnorisis(opener, tab) {
    var mdl = S.createModal({ id: "stoch-anag-dialog", title: S.mt("autopsyTitle", "Anagnórisis & Autopsy Vault"), cls: "stoch-wide-modal", opener: opener });
    var body = mdl.body; body.innerHTML = "";
    var tabs = S.makeEl("div", "stoch-tabs", { role: "tablist" });
    var pProbes = S.makeEl("div", "stoch-panel"), pAut = S.makeEl("div", "stoch-panel");
    pAut.hidden = tab !== "autopsy"; pProbes.hidden = tab === "autopsy";
    var b1 = S.makeEl("button", "stoch-tab", { type: "button", role: "tab", "aria-selected": !pProbes.hidden ? "true" : "false" }, "5 Equation Probes");
    var b2 = S.makeEl("button", "stoch-tab", { type: "button", role: "tab", "aria-selected": !pAut.hidden ? "true" : "false" }, "Autopsy & SHA-256 Vault");
    b1.addEventListener("click", function () { b1.setAttribute("aria-selected", "true"); b2.setAttribute("aria-selected", "false"); pProbes.hidden = false; pAut.hidden = true; });
    b2.addEventListener("click", function () { b2.setAttribute("aria-selected", "true"); b1.setAttribute("aria-selected", "false"); pAut.hidden = false; pProbes.hidden = true; });
    tabs.appendChild(b1); tabs.appendChild(b2);
    body.appendChild(tabs); body.appendChild(pProbes); body.appendChild(pAut);
    buildProbes(pProbes); buildAutopsyStudio(pAut);
    mdl.open(opener);
  }

  S.registerFeature("anagnorisis", { openAnagnorisis: openAnagnorisis, sha256Hex: sha256Hex });
})();
