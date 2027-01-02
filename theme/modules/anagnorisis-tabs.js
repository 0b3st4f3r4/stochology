(function () {
  "use strict";
  var S = window.__stochShell;
  if (!S) return;

  var COLLECTIVE_KEY = "stoch-collective-v1";
  var SHARE_PREFIX = "STOCH1:";
  var SITES = ["T1", "T2", "T3", "T4", "T5", "T6", "T7"];
  var FALSIFIERS = ["F1", "F2", "F3", "F4", "F5"];

  function readCollective() {
    var d = S.readJson(COLLECTIVE_KEY, null);
    if (!d || typeof d !== "object" || Array.isArray(d)) return { items: [], reopenings: [] };
    return {
      items: Array.isArray(d.items) ? d.items : [],
      reopenings: Array.isArray(d.reopenings) ? d.reopenings : []
    };
  }

  function writeCollective(d) {
    S.writeJson(COLLECTIVE_KEY, {
      items: (d && Array.isArray(d.items) ? d.items : []).slice(0, 100),
      reopenings: (d && Array.isArray(d.reopenings) ? d.reopenings : []).slice(0, 100)
    });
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

  function renderProbes(container, initialProbe) {
    container.innerHTML = "";
    var stage = S.makeEl("div", "stoch-probe-stage");
    var activeRedraw = null;
    if (container._stochProbeObs && typeof container._stochProbeObs.disconnect === "function") {
      container._stochProbeObs.disconnect();
    }
    container._stochProbeObs = S.onThemeChange(container, function () { if (activeRedraw) activeRedraw(); });

    function mountProbe(st, sliders, canvasSize, renderFn) {
      stage.innerHTML = "";
      var cvs = canvasSize ? S.makeEl("canvas", "stoch-probe-canvas", { width: String(canvasSize[0]), height: String(canvasSize[1]) }) : null;
      var out = S.makeEl("div", "stoch-wasm-out");
      function upd() { renderFn(st, out, cvs ? cvs.getContext("2d") : null); }
      activeRedraw = cvs ? upd : null;
      sliders.forEach(function (sp) {
        stage.appendChild(makeSlider(sp[0], sp[1], sp[2], sp[3], st[sp[4]], function (v) { st[sp[4]] = v; upd(); }));
      });
      if (cvs) stage.appendChild(cvs);
      stage.appendChild(out);
      upd();
    }

    function drawLeontief() {
      mountProbe({ E: 0.72, V: 0.14, G: 0.85, tau: 0.25 },
        [["S_epi", 0, 1, 0.01, "E"], ["S_vital", 0, 1, 0.01, "V"], ["S_gov", 0, 1, 0.01, "G"], [S.mt("probeThreshold", "Threshold τ"), 0.05, 0.6, 0.01, "tau"]],
        [640, 200],
        function (st, info, ctx) {
          var leo = Math.min(st.E, st.V, st.G), mean = (st.E + st.V + st.G) / 3, geom = Math.pow(st.E * st.V * st.G, 1 / 3), vol = Math.pow(1 - st.tau, 3);
          var c = S.readCssTokens({ E: ["--plane-e", "#494cb6"], V: ["--plane-v", "#006e41"], G: ["--plane-g", "#a22d00"], acc: ["--accent", "#a22d00"], track: ["--hairline", "#dde2e8"], ink: ["--ink", "#11151c"] });
          ctx.clearRect(0, 0, 640, 200);
          [["S_epi", st.E, c.E, 22], ["S_vital", st.V, c.V, 62], ["S_gov", st.G, c.G, 102], ["M_Leontief", leo, c.acc, 150]].forEach(function (b) {
            ctx.fillStyle = c.track; ctx.fillRect(110, b[3], 420, 24);
            ctx.fillStyle = b[2]; ctx.fillRect(110, b[3], Math.round(b[1] * 420), 24);
            ctx.fillStyle = c.ink; ctx.font = "13px monospace";
            ctx.fillText(b[0], 10, b[3] + 17); ctx.fillText(b[1].toFixed(2), 542, b[3] + 17);
          });
          ctx.save(); ctx.strokeStyle = c.ink; ctx.lineWidth = 2; ctx.setLineDash([4, 3]);
          var tx = 110 + Math.round(st.tau * 420);
          ctx.beginPath(); ctx.moveTo(tx, 10); ctx.lineTo(tx, 186); ctx.stroke(); ctx.restore();
          info.textContent = "M_Leontief=" + leo.toFixed(3) + " (" + (leo < st.tau ? S.mt("probeBelowTau", "BELOW τ") : S.mt("probeOk", "OK")) + ") · " + S.mt("probeMeanTrap", "Arithmetic Mean={v} (hides collapse!)", mean.toFixed(3)) + " · " + S.mt("probeGeom", "Geom") + "=" + geom.toFixed(3) + " · " + S.mt("probeHidesCollapse", "Orthant Vol (1-τ)³") + "=" + vol.toFixed(3);
        });
    }

    function drawMeng() {
      mountProbe({ logN: 7, rho: 0.05, f: 0.02, deff: 3.0 },
        [[S.mt("probePopLog", "log10(Population N)"), 3, 9, 0.5, "logN"], [S.mt("probeDefect", "Data-defect ρ_R,Y"), 0.005, 0.25, 0.005, "rho"], [S.mt("probeSampleF", "Sampling fraction f"), 0.001, 0.2, 0.005, "f"], ["Cluster DEFF", 1, 12, 0.5, "deff"]],
        null,
        function (st, out) {
          var N = Math.pow(10, st.logN), nEff = ((1 - st.f) / Math.max(1e-6, st.f)) / Math.max(1e-9, st.rho * st.rho) / st.deff;
          var naiveN = N * st.f / st.deff, sqrtRatio = Math.sqrt(Math.max(1, naiveN) / Math.max(1, nEff));
          out.textContent = "N=" + N.toExponential(0) + " · (f*N/DEFF)=" + Math.round(naiveN).toLocaleString() + " → Meng–Kish n_eff ≈ " + Math.round(nEff).toLocaleString() + " (×" + sqrtRatio.toFixed(1) + ")";
        });
    }

    function drawKingman() {
      mountProbe({ rho: 0.88, c2: 2.0, Ts: 1.0, loadBits: 12, tts: 18 },
        [[S.mt("probeUtil", "Utilization ρ"), 0.2, 0.98, 0.01, "rho"], [S.mt("probeVar", "Variability (ca²+cs²)"), 0.5, 6, 0.25, "c2"], [S.mt("probeBitLoad", "Deliberate bit load (bits/s)"), 2, 24, 1, "loadBits"], ["TTS_survival", 4, 40, 1, "tts"]],
        null,
        function (st, out) {
          var wq = (st.rho / Math.max(0.01, 1 - st.rho)) * (st.c2 / 2) * st.Ts;
          var rhoCog = st.loadBits / 10.0;
          out.textContent = "E[W_q] ≈ " + wq.toFixed(2) + " (TTR_eff=" + (wq + st.Ts).toFixed(2) + " vs TTS_survival=" + st.tts + ") · ρ_cog = " + st.loadBits + "/10 bits/s = " + rhoCog.toFixed(2) + (rhoCog >= 1 ? " [" + S.mt("probeComplianceDos", "COMPLIANCE-DoS >= 10 bits/s") + "]" : " [" + S.mt("probeOk", "OK") + "]");
        });
    }

    function drawGigerenzer() {
      mountProbe({ prev: 0.07, sens: 0.33, fpRate: 0.169 },
        [[S.mt("probePrevalence", "Prevalence"), 0.01, 0.30, 0.01, "prev"], [S.mt("probeSensitivity", "Sensitivity"), 0.10, 0.99, 0.01, "sens"], [S.mt("probeFpr", "False Positive Rate"), 0.01, 0.40, 0.01, "fpRate"]],
        [500, 210],
        function (st, out, ctx) {
          var sick = Math.round(1000 * st.prev), tp = Math.round(sick * st.sens), fn = sick - tp;
          var healthy = 1000 - sick, fp = Math.round(healthy * st.fpRate), alerts = tp + fp;
          var ppv = alerts ? (100 * tp / alerts) : 0;
          var c = S.readCssTokens({ tp: ["--plane-v", "#006e41"], fn: ["--accent", "#a22d00"], fp: ["--plane-e", "#494cb6"], tn: ["--hairline", "#dde2e8"] });
          ctx.clearRect(0, 0, 500, 210);
          for (var i = 0; i < 1000; i++) {
            var col = i % 50, row = Math.floor(i / 50);
            ctx.fillStyle = i < tp ? c.tp : (i < sick ? c.fn : (i < sick + fp ? c.fp : c.tn));
            ctx.fillRect(4 + col * 9.8, 4 + row * 9.8, 7, 7);
          }
          out.textContent = "1,000 (Wong et al. 2021): " + S.mt("probeSick", "Sick") + "=" + sick + " (TP=" + tp + ", FN=" + fn + ") · FP=" + fp + " · PPV = " + tp + "/" + alerts + " = " + ppv.toFixed(1) + "%";
        });
    }

    function drawFde() {
      activeRedraw = null;
      stage.innerHTML = "";
      var aVal = "B", bVal = "N";
      var out = S.makeEl("div", "stoch-wasm-out");
      var ORDER = { F: [0, 1], N: [0, 0], B: [1, 1], T: [1, 0] };
      var BY_PAIR = { "0,1": "F", "0,0": S.mt("probeFdeNMark", "N (Codd A-mark)"), "1,1": S.mt("probeFdeBQuar", "B (Quarantined!)"), "1,0": "T" };
      function upd() {
        var pa = ORDER[aVal], pb = ORDER[bVal];
        var andP = [(pa[0] & pb[0]), (pa[1] | pb[1])], orP = [(pa[0] | pb[0]), (pa[1] & pb[1])];
        out.textContent = "A=" + aVal + ", B=" + bVal + "  ⇒  A ∧_FDE B = " + BY_PAIR[andP.join(",")] + "  |  A ∨_FDE B = " + BY_PAIR[orP.join(",")] + " · " + S.mt("probeFdeEfqBlocked", "Ex falso quodlibet blocked");
      }
      [["A", aVal, function (v) { aVal = v; upd(); }], ["B", bVal, function (v) { bVal = v; upd(); }]].forEach(function (cfg) {
        var wrap = S.makeEl("div", "stoch-comp-row");
        wrap.appendChild(S.makeEl("span", "stoch-quote-ctrl-label", null, cfg[0] + ":"));
        var seg = S.makeSegRow({
          items: [["T", "T"], ["F", "F"], ["N", "N"], ["B", "B"]],
          activeId: cfg[1],
          onSelect: function (val) { cfg[2](val); }
        });
        wrap.appendChild(seg.el);
        stage.appendChild(wrap);
      });
      stage.appendChild(S.makeEl("p", "stoch-bm-local-note", null, S.mt("anagFdeLegend", "T true · F false · N missing (Codd) · B conflict (quarantined)")));
      stage.appendChild(out); upd();
    }

    var PROBES = [
      ["leontief", S.mt("probeLeontief", "Leontief (Ch.06)"), drawLeontief],
      ["meng", S.mt("probeMeng", "Meng/Manski (Ch.18–19)"), drawMeng],
      ["kingman", S.mt("probeKingman", "Kingman (Ch.55) / 10bps (Ch.60)"), drawKingman],
      ["sepsis", S.mt("probeSepsis", "Sepsis Grid (Ch.43)"), drawGigerenzer],
      ["fde", S.mt("probeFde", "FDE/Codd Null (S2R2)"), drawFde]
    ];
    var byId = {}, activeId = PROBES[0][0];
    PROBES.forEach(function (pr) { byId[pr[0]] = pr[2]; if (pr[0] === initialProbe) activeId = pr[0]; });
    var pSeg = S.makeSegRow({
      cls: "stoch-quote-seg-row stoch-seg-scroll",
      items: PROBES.map(function (pr) { return [pr[0], pr[1]]; }),
      activeId: activeId,
      onSelect: function (id) { byId[id](); }
    });
    container.appendChild(pSeg.el); container.appendChild(stage);
    byId[activeId]();
  }

  function buildCollectiveTab(container, ctx) {
    container.innerHTML = "";
    container.appendChild(S.makeEl("p", "stoch-comp-note", null, S.mt("colBanner", "Collective Anagnórisis: local-first blind commit-reveal verification & structural dissent matrix. Zero scalar scores.")));

    var intakeRow = S.makeEl("div", "stoch-comp-row");
    var impVaultBtn = S.makeEl("button", "stoch-quote-seg-btn", { type: "button" }, S.mt("colImportVault", "Import from Local Vault"));
    var statusNote = S.makeEl("span", "stoch-bm-local-note");
    var colPicker = S.makeFileButton({
      label: S.mt("colImportFiles", "Import JSON File(s)"), cls: "stoch-quote-seg-btn", accept: "application/json", multiple: true,
      onFiles: function (files) {
        Promise.all(Array.from(files).map(function (f) {
          return new Promise(function (resolve) {
            var rd = new FileReader();
            rd.onload = function () { try { resolve(ingestParsedJson(JSON.parse(String(rd.result || "{}")))); } catch (e) { resolve(0); } };
            rd.onerror = function () { resolve(0); };
            rd.readAsText(f);
          });
        })).then(function (counts) {
          statusNote.textContent = S.mt("colImportedFiles", "Imported {v} record(s) from file(s).", counts.reduce(function (a, b) { return a + b; }, 0));
          renderCollective();
        });
      }
    });
    intakeRow.appendChild(impVaultBtn); intakeRow.appendChild(colPicker.button); intakeRow.appendChild(colPicker.input); intakeRow.appendChild(statusNote);

    var pasteBox = S.makeEl("div", "stoch-comp-csv");
    var pasteArea = S.makeEl("textarea", null, { placeholder: S.mt("colPastePh", "Paste STOCH1:... share code or capsule/commit JSON..."), "aria-label": S.mt("colPastePh", "Paste STOCH1:... share code or capsule/commit JSON...") });
    pasteBox.appendChild(pasteArea);
    var addPasteBtn = S.makeEl("button", "stoch-quote-action-btn is-primary", { type: "button" }, S.mt("colAddPaste", "Add Share Code / JSON"));

    var pasteDisc = S.makeEl("details", "stoch-disclosure");
    pasteDisc.appendChild(S.makeEl("summary", null, null, S.mt("colAddPaste", "Add Share Code / JSON")));
    var pasteBody = S.makeEl("div", "stoch-disclosure-body");
    pasteBody.appendChild(pasteBox); pasteBody.appendChild(addPasteBtn);
    pasteDisc.appendChild(pasteBody);

    var stage = S.makeEl("div", "stoch-bm-list");
    container.appendChild(intakeRow); container.appendChild(pasteDisc); container.appendChild(stage);

    function upsertItem(raw) {
      var clean = ctx.sanitizeCapsule(raw);
      if (!clean) return false;
      var sess = readCollective();
      var idx = -1;
      for (var i = 0; i < sess.items.length; i++) {
        if (sess.items[i].id === clean.id && (sess.items[i].schema === clean.schema || clean.schema !== "stoch-commit-v1")) {
          if (sess.items[i].schema !== "stoch-commit-v1" || clean.schema === "stoch-commit-v1") { idx = i; break; }
        }
      }
      if (idx !== -1) sess.items[idx] = clean;
      else sess.items.push(clean);
      writeCollective(sess);
      return true;
    }

    function ingestParsedJson(val) {
      var count = 0;
      if (Array.isArray(val)) val.forEach(function (x) { if (upsertItem(x)) count++; });
      else if (val && typeof val === "object" && (Array.isArray(val.items) || Array.isArray(val.capsules) || Array.isArray(val.commits))) {
        (val.items || []).concat(val.capsules || [], val.commits || []).forEach(function (x) { if (upsertItem(x)) count++; });
      } else if (upsertItem(val)) count++;
      return count;
    }

    impVaultBtn.addEventListener("click", function () {
      var v = ctx.readVault(), n = 0;
      v.forEach(function (x) { if (upsertItem(x)) n++; });
      statusNote.textContent = n ? S.mt("colImportedVault", "Imported {v} capsule(s) from vault.", n) : S.mt("colNoVaultCaps", "No valid vault capsules found.");
      renderCollective();
    });

    addPasteBtn.addEventListener("click", function () {
      var txt = (pasteArea.value || "").trim();
      if (!txt) return;
      var added = 0;
      if (txt.indexOf(SHARE_PREFIX) === 0) {
        var dec = ctx.decodeShareCode(txt);
        if (dec && upsertItem(dec)) added = 1;
      } else {
        try { added = ingestParsedJson(JSON.parse(txt)); } catch (e) {}
      }
      statusNote.textContent = added ? S.mt("colAddedItems", "Added {v} item(s).", added) : S.mt("colInvalidPaste", "Invalid share code or JSON.");
      if (added) { pasteArea.value = ""; renderCollective(); }
    });

    function verifyItems(items) {
      var commits = items.filter(function (x) { return x.schema === "stoch-commit-v1"; });
      var capsules = items.filter(function (x) { return x.schema !== "stoch-commit-v1"; });
      var commitById = Object.create(null), commitBySha = Object.create(null);
      commits.forEach(function (cm) { commitById[cm.id] = cm; commitBySha[cm.sha256] = cm; });

      return Promise.all(capsules.map(function (cap) {
        var matchedCommit = commitById[cap.id] || (cap.sha256 ? commitBySha[cap.sha256] : null);
        return ctx.sha256Hex(ctx.canonicalPayload(cap)).then(function (h) {
          var badgeText, cls;
          if (h === null) { badgeText = S.mt("anagUnverifiable", "Unverifiable (WebCrypto unavailable)"); cls = "is-warn"; }
          else if (!cap.sha256 || h !== cap.sha256) { badgeText = S.mt("colHashMismatch", "Hash Mismatch / Tampered"); cls = "is-err"; }
          else if (matchedCommit && matchedCommit.sha256 !== h) { badgeText = S.mt("colHashMismatch", "Hash Mismatch / Tampered"); cls = "is-err"; }
          else if (matchedCommit) { badgeText = S.mt("colCommitMatched", "Commit Matched & Verified"); cls = "is-ok"; }
          else { badgeText = S.mt("colCapVerified", "Capsule Verified"); cls = "is-ok"; }
          return { kind: "capsule", item: cap, status: badgeText, cls: cls, computedSha: h };
        });
      })).then(function (capResults) {
        var capIds = Object.create(null), capShas = Object.create(null);
        capsules.forEach(function (c) { capIds[c.id] = true; if (c.sha256) capShas[c.sha256] = true; });
        var pending = commits.filter(function (cm) { return !capIds[cm.id] && !capShas[cm.sha256]; }).map(function (cm) {
          return { kind: "commit", item: cm, status: S.mt("colCommitPending", "Sealed Commit Awaiting Reveal"), cls: "is-warn", computedSha: null };
        });
        return { capResults: capResults, pendingCommits: pending };
      });
    }

    var colSeq = 0;
    function renderCollective() {
      var seq = ++colSeq;
      stage.innerHTML = "";
      var sess = readCollective();
      if (!sess.items.length) {
        stage.appendChild(S.makeEl("p", "stoch-bm-empty", null, S.mt("colEmpty", "No commits or capsules loaded in this collective session yet.")));
        return;
      }
      verifyItems(sess.items).then(function (res) {
        if (seq !== colSeq) return;
        stage.innerHTML = "";
        var capsules = res.capResults.map(function (r) { return r.item; });
        var analysis = ctx.analyzeCollectiveRoom(capsules);

        if (analysis.refusalAlerts.length) {
          var shBox = S.makeEl("div", "stoch-comp-shelter");
          shBox.appendChild(S.makeEl("strong", null, null, S.mt("colRefusalHdr", "Non-Overridable Refusal & Shelter Alerts")));
          analysis.refusalAlerts.forEach(function (al) {
            shBox.appendChild(S.makeEl("p", null, null, al.code + " " + S.mt("colInvokedBy", "invoked by") + ": " + al.participants.join(", ")));
          });
          stage.appendChild(shBox);
        }

        if (analysis.count > 0) {
          var thSite = S.mt("colThSite", "Site");
          var thCov = S.mt("colThCoverage", "Coverage Status");
          var thPres = S.mt("colThPresent", "Present");
          var thDis = S.mt("colThDissent", "Dissent / Absent");
          var matWrap = S.makeEl("div", "stoch-comp-matrix", { tabindex: "0", role: "region", "aria-label": thCov });
          var tbl = S.makeEl("table");
          var thead = S.makeEl("thead"), hr = S.makeEl("tr");
          [thSite, thCov, thPres, thDis].forEach(function (h) { hr.appendChild(S.makeEl("th", null, null, h)); });
          thead.appendChild(hr); tbl.appendChild(thead);
          var tb = S.makeEl("tbody");
          SITES.forEach(function (ts) {
            var tr = S.makeEl("tr");
            tr.appendChild(S.makeEl("td", null, { "data-label": thSite }, ts));
            if (analysis.blindSpots.indexOf(ts) !== -1) {
              var tdB = S.makeEl("td", null, { "data-label": thCov }); tdB.appendChild(S.makeEl("span", "stoch-comp-badge is-blind", null, S.mt("colBlindSpot", "Blind Spot (0)")));
              tr.appendChild(tdB); tr.appendChild(S.makeEl("td", null, { "data-label": thPres }, "—")); tr.appendChild(S.makeEl("td", null, { "data-label": thDis }, S.mt("colAllOmitted", "All omitted")));
            } else if (analysis.shared.indexOf(ts) !== -1) {
              var tdS = S.makeEl("td", null, { "data-label": thCov }); tdS.appendChild(S.makeEl("span", "stoch-comp-badge is-ok", null, S.mt("colShared", "Shared")));
              tr.appendChild(tdS); tr.appendChild(S.makeEl("td", null, { "data-label": thPres }, S.mt("colAllN", "All ({v})", analysis.count))); tr.appendChild(S.makeEl("td", null, { "data-label": thDis }, "—"));
            } else {
              var ct = analysis.contested.filter(function (c) { return c.site === ts; })[0];
              var tdC = S.makeEl("td", null, { "data-label": thCov }); tdC.appendChild(S.makeEl("span", "stoch-comp-badge is-dissent", null, S.mt("colContested", "Contested")));
              tr.appendChild(tdC);
              tr.appendChild(S.makeEl("td", null, { "data-label": thPres }, ct.present.join(", ")));
              tr.appendChild(S.makeEl("td", null, { "data-label": thDis }, S.mt("colMinorityDissent", "Minority dissent") + ": " + ct.minority.join(", ")));
            }
            tb.appendChild(tr);
          });
          tbl.appendChild(tb); matWrap.appendChild(tbl);
          stage.appendChild(matWrap);

          if (analysis.contested.length) {
            var disBox = S.makeEl("div", "stoch-comp-dissent");
            disBox.appendChild(S.makeEl("strong", null, null, S.mt("colPreservedDissent", "Preserved Minority Dissent")));
            analysis.contested.forEach(function (ct) {
              disBox.appendChild(S.makeEl("p", null, null, ct.site + " — " + S.mt("colThPresent", "Present") + ": [" + ct.present.join(", ") + "] vs " + S.mt("colThDissent", "Dissent / Absent") + ": [" + ct.absent.join(", ") + "]"));
            });
            stage.appendChild(disBox);
          }

          var fCounts = FALSIFIERS.map(function (f) { return f + ": " + analysis.falsifierCounts[f]; }).join(" · ");
          stage.appendChild(S.makeEl("p", "stoch-bm-local-note", null, S.mt("colFalsifierCov", "Falsifier Coverage") + ": " + fCounts));
        }

        function removeSessionItem(id, schema) {
          var cur = readCollective();
          cur.items = cur.items.filter(function (x) { return !(x.id === id && x.schema === schema); });
          writeCollective(cur);
          renderCollective();
        }

        if (res.pendingCommits.length) {
          res.pendingCommits.forEach(function (pc) {
            var cm = pc.item, cCard = S.makeEl("div", "stoch-bm-item");
            var row = S.makeEl("div", "stoch-comp-row");
            row.appendChild(S.makeEl("strong", null, null, (cm.alias || cm.id) + " [" + cm.room + "]"));
            var rightGrp = S.makeEl("div", "stoch-quote-seg-row");
            rightGrp.appendChild(S.makeEl("span", "stoch-comp-badge " + pc.cls, null, pc.status));
            var rBtn = S.makeEl("button", "stoch-bm-mini-btn stoch-bm-del-btn", { type: "button", "aria-label": S.mt("colRemoveItem", "Remove item") }, "✕");
            rBtn.addEventListener("click", function () { removeSessionItem(cm.id, cm.schema); });
            rightGrp.appendChild(rBtn);
            row.appendChild(rightGrp);
            cCard.appendChild(row);
            cCard.appendChild(S.makeEl("p", "stoch-bm-local-note", null, S.mt("colCommitSha", "Commit SHA-256") + ": " + cm.sha256.slice(0, 24) + "…"));
            stage.appendChild(cCard);
          });
        }

        var cmpGrid = S.makeEl("div", "stoch-comp-compare");
        res.capResults.forEach(function (cr) {
          var c = cr.item, card = S.makeEl("article", "stoch-bm-item");
          var hdr = S.makeEl("div", "stoch-comp-row");
          hdr.appendChild(S.makeEl("strong", null, null, (c.alias ? c.alias + " — " : "") + c.title));
          var rightGrp = S.makeEl("div", "stoch-quote-seg-row");
          rightGrp.appendChild(S.makeEl("span", "stoch-comp-badge " + cr.cls, null, cr.status));
          var rBtn = S.makeEl("button", "stoch-bm-mini-btn stoch-bm-del-btn", { type: "button", "aria-label": S.mt("colRemoveItem", "Remove item") }, "✕");
          rBtn.addEventListener("click", function () { removeSessionItem(c.id, c.schema); });
          rightGrp.appendChild(rBtn);
          hdr.appendChild(rightGrp);
          card.appendChild(hdr);
          card.appendChild(S.makeEl("p", "stoch-bm-local-note", null, S.mt("colSitesLbl", "Sites") + ": {" + c.sites.join(",") + "}" + (c.falsifiers && c.falsifiers.length ? " · " + S.mt("anagFalsifiers", "Falsifiers") + ": " + c.falsifiers.join(",") : "") + (c.refusals && c.refusals.length ? " · " + S.mt("anagRefusals", "Refusals") + ": " + c.refusals.join(",") : "")));
          card.appendChild(S.makeEl("p", null, null, "P1: " + (c.p1 || "—")));
          card.appendChild(S.makeEl("p", null, null, "P2: " + (c.p2 || "—")));
          card.appendChild(S.makeEl("p", null, null, "P3: " + (c.p3 || "—")));
          if (c.indicatorFold) card.appendChild(S.makeEl("span", "stoch-comp-badge is-ok", null, S.mt("colFoldLbl", "Fold") + ": " + c.indicatorFold.bindingAxis + " · Θ=" + c.indicatorFold.thetaBasin));
          cmpGrid.appendChild(card);
        });
        if (res.capResults.length) stage.appendChild(cmpGrid);

        var reForm = S.makeEl("section", "stoch-comp-case");
        reForm.appendChild(S.makeEl("h4", null, null, S.mt("colReopenHdr", "Collective Counter-Inductive Reopening")));
        var premI = S.makeEl("textarea", "stoch-filter-input", { placeholder: S.mt("colReopenPremPh", "Shared reopened premise (what evidence forced reopening?)") });
        var dissI = S.makeEl("textarea", "stoch-filter-input", { placeholder: S.mt("colReopenDissPh", "Preserved minority dissents (never averaged out)") });
        var sealColBtn = S.makeEl("button", "stoch-quote-action-btn is-primary", { type: "button" }, S.mt("colSealReopen", "Seal Collective Reopening (SHA-256)"));
        sealColBtn.addEventListener("click", function () {
          var prem = premI.value.trim(), diss = dissI.value.trim();
          if (!prem) { premI.focus(); return; }
          var sortedHashes = capsules.map(function (c) { return c.sha256 || ""; }).filter(Boolean).sort();
          var at = new Date().toISOString();
          ctx.sha256Hex(JSON.stringify({ capsuleHashes: sortedHashes, premise: prem, dissents: diss, at: at })).then(function (rh) {
            var cur = readCollective();
            cur.reopenings.push({ at: at, premise: prem, dissents: diss, capsuleHashes: sortedHashes, sha256: rh || "" });
            writeCollective(cur);
            renderCollective();
          });
        });
        reForm.appendChild(premI); reForm.appendChild(dissI); reForm.appendChild(sealColBtn);
        (sess.reopenings || []).forEach(function (rp) {
          reForm.appendChild(S.makeEl("blockquote", "stoch-bm-quote", null, "[" + S.mt("colReopenHdr", "Collective Counter-Inductive Reopening") + " " + rp.at + (rp.sha256 ? " · " + rp.sha256.slice(0, 12) : "") + "] " + rp.premise + (rp.dissents ? " | " + S.mt("colMinorityDissent", "Minority dissent") + ": " + rp.dissents : "")));
        });
        stage.appendChild(reForm);

        var expRow = S.makeEl("div", "stoch-comp-row");
        var mdBtn = S.makeEl("button", "stoch-bm-mini-btn", { type: "button" }, S.mt("colExportMd", "Export Markdown Dossier"));
        mdBtn.addEventListener("click", function () {
          var lines = ["# " + S.mt("colDossierTitle", "Collective Anagnórisis Dossier"), ""];
          res.capResults.forEach(function (cr) {
            var c = cr.item;
            lines.push(ctx.formatMarkdownCapsule(c, "## " + (c.alias || c.id) + " — " + c.title + " [" + cr.status + "]"), "");
          });
          if (analysis.contested.length) {
            lines.push("## " + S.mt("colDossierContested", "Contested Sites & Minority Dissent"));
            analysis.contested.forEach(function (ct) { lines.push("- " + ct.site + ": " + S.mt("colThPresent", "Present") + " [" + ct.present.join(", ") + "] vs " + S.mt("colThDissent", "Dissent / Absent") + " [" + ct.absent.join(", ") + "]"); });
          }
          if (analysis.blindSpots.length) lines.push("- " + S.mt("colDossierBlindSpots", "Blind Spots (0 coverage)") + ": " + analysis.blindSpots.join(", "));
          (sess.reopenings || []).forEach(function (rp) { lines.push("", "> " + S.mt("colDossierReopening", "Collective Reopening") + " (" + rp.at + "): " + rp.premise + (rp.dissents ? " | " + S.mt("colDossierDissent", "Dissent") + ": " + rp.dissents : "")); });
          S.dlBlob(new Blob([lines.join("\n")], { type: "text/markdown" }), "collective-anagnorisis-dossier.md");
        });
        var jsonBtn = S.makeEl("button", "stoch-bm-mini-btn", { type: "button" }, S.mt("colExportJson", "Export Session JSON"));
        jsonBtn.addEventListener("click", function () {
          S.dlBlob(new Blob([JSON.stringify(sess, null, 2)], { type: "application/json" }), "stochology-collective-session.json");
        });
        var clrLabel = S.mt("colClearSession", "Clear Session");
        var clrBtn = S.makeEl("button", "stoch-bm-mini-btn stoch-bm-del-btn", { type: "button" }, clrLabel);
        var clrTimer = null;
        clrBtn.addEventListener("click", function () {
          if (clrBtn.classList.contains("is-armed")) {
            if (clrTimer) { clearTimeout(clrTimer); clrTimer = null; }
            clrBtn.classList.remove("is-armed");
            clrBtn.textContent = clrLabel;
            writeCollective({ items: [], reopenings: [] });
            renderCollective();
            return;
          }
          clrBtn.classList.add("is-armed");
          clrBtn.textContent = S.mt("anagConfirmDel", "Confirm?");
          clrTimer = setTimeout(function () {
            clrBtn.classList.remove("is-armed");
            clrBtn.textContent = clrLabel;
            clrTimer = null;
          }, 3500);
        });
        expRow.appendChild(mdBtn); expRow.appendChild(jsonBtn); expRow.appendChild(clrBtn);
        stage.appendChild(expRow);
      });
    }

    renderCollective();
    if (S.onStorageReady) S.onStorageReady(function () { if (stage.parentNode) renderCollective(); });
  }

  S.registerFeature("anagnorisis-tabs", {
    renderProbes: renderProbes,
    buildCollectiveTab: buildCollectiveTab
  });
})();
