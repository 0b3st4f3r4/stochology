(function () {
  "use strict";
  var S = window.__stochShell;
  if (!S) return;

  var REGIMES = ["BufferedAction", "ReversibleFractionalProbe", "InwardAction", "Quarantine", "AlgedonicHalt", "NoAction"];
  var VERDICTS = ["Interior", "Boundary", "Collapse", "Unparsable"];
  var REASONS = ["—", "1: Skeleton", "2: AxialCoverage", "3: MarginMissing", "4: BudgetExceeded", "5: CounterInductiveReopen"];
  var AXES = ["None", "Epistemic (E)", "Vital (V)", "Governance (G)"];

  var PRESETS = {
    interior: { label: "Interior", instrument: 0, missingSlot: 0, l: 0, u: 1400, c: 400, b: 0, r: 0, tts: 11, ttrEff: 10, nEff: 1000, defect: 0, reversible: 1, govCorrupt: 0, vitalFloor: 0, govFloor: 0, tape: 1, site: 0, acceptThreshold: 100000, bandWidth: 50000, guard: [500000, 500000, 500000, 500000, 500000, 500000, 500000], budget: 1000, elapsed: 10, proposition: 0, stepIndex: -1, lethalOmission: 0, reopenSealed: 0, clocksMissing: 0, basinUnverified: 0 },
    boundary: { label: "Boundary", site: 1, guard: [120000, 500000, 500000, 500000, 500000, 500000, 500000] },
    collapse: { label: "Collapse", proposition: 1, site: 1, stepIndex: 0, guard: [50000, 500000, 500000, 500000, 500000, 500000, 500000] },
    unparsableMissing: { label: "Missing Axis (-1)", instrument: 1, missingSlot: 1, guard: [-1, -1, -1, 500000, 500000, 500000, 500000] },
    unparsableReopen: { label: "Reopen Sealed", reopenSealed: 1 },
    unparsableTape: { label: "Unattested Tape", tape: 0 }
  };

  var WIRE_FIELDS = [
    ["0..3", "instrument (i32)", "0 sealed | 1 incomplete"],
    ["4..7", "missing_slot (i32)", "0 or 1..7"],
    ["8..79", "l, u, c, b, r, tts, ttr_eff, n_eff, defect (9×i64)", "Bounds & physical clocks"],
    ["80..103", "reversible, gov_corrupt, vital_floor, gov_floor, tape, site (6×i32)", "ControlTape + discrete flags"],
    ["104..119", "accept_threshold, band_width (2×i64)", "Stages 4 & 5 frontier"],
    ["120..175", "guard[0..6] (7×i64)", "Sites T1..T7 (-1 = Missing)"],
    ["176..211", "budget, elapsed, proposition, step_index, lethal_omission, reopen_sealed, clocks_missing", "Grammar guards & attestation"],
    ["212..215", "basin_unverified (i32)", "T7 pre-outcome basin attestation (1 = unverified)"],
    ["216..255", "reserved1 (40×u8)", "Zero-filled reserved tail"],
    ["— (none)", "ContingencyTape (skopós)", "ARCHITECTURALLY ABSENT — ContingencyTape::new(0) in accept()"]
  ];

  var I64_MIN = typeof BigInt === "function" ? -(BigInt(1) << BigInt(63)) : null;
  var I64_MAX = typeof BigInt === "function" ? (BigInt(1) << BigInt(63)) - BigInt(1) : null;

  function toI64(val) {
    if (typeof val === "bigint") {
      if (val < I64_MIN || val > I64_MAX) throw new Error("Invalid integer for i64: " + val);
      return val;
    }
    if (typeof val !== "number" || !Number.isSafeInteger(val)) {
      throw new Error("Invalid integer for i64: " + val);
    }
    return BigInt(val);
  }

  function toI32(val) {
    if (typeof val !== "number" || !Number.isInteger(val) || val < -2147483648 || val > 2147483647) {
      throw new Error("Invalid integer for i32: " + val);
    }
    return val;
  }

  function toFlagI32(val, optional) {
    if (optional && val === undefined) return 0;
    if (typeof val === "boolean") return val ? 1 : 0;
    return toI32(val);
  }

  var corePromise = null;
  function loadWasmCore() {
    if (corePromise) return corePromise;
    if (typeof BigInt !== "function" || typeof WebAssembly !== "object") {
      return Promise.reject(new Error("WebAssembly/BigInt unavailable in this browser"));
    }
    corePromise = window.fetch(S.getSiteRoot() + "assets/stoch_abi.wasm", { credentials: "same-origin" })
      .then(function (resp) {
        if (!resp.ok) throw new Error("WASM HTTP " + resp.status);
        return resp.arrayBuffer();
      })
      .then(function (buf) {
        var bytes = new Uint8Array(buf);
        return WebAssembly.instantiate(bytes, {}).then(function (inst) {
          var ex = inst.instance.exports;
          if (WebAssembly.Module.imports(inst.module).length !== 0) throw new Error("Unexpected imports");
          if (ex.abi_version() !== BigInt(2)) throw new Error("ABI != 2");
          var view = new DataView(ex.memory.buffer);
          var floor = ex.memory.buffer.byteLength;
          function refresh() {
            if (ex.memory.buffer !== view.buffer) view = new DataView(ex.memory.buffer);
            return view;
          }
          function ensure(steps) {
            var bytesNeed = 472 + steps * 320;
            var need = floor + bytesNeed;
            var mb = ex.memory.buffer.byteLength;
            if (need > mb) ex.memory.grow(Math.ceil((need - mb) / 65536));
            refresh();
            var m = ex.memory.buffer.byteLength;
            return m - bytesNeed - ((m - bytesNeed) % 8);
          }
          var REC_I32 = [[0, "instrument"], [4, "missingSlot"], [100, "site"], [192, "proposition"], [196, "stepIndex"]];
          var REC_B32 = [
            [80, "reversible", false], [84, "govCorrupt", false], [88, "vitalFloor", false],
            [92, "govFloor", false], [96, "tape", false], [200, "lethalOmission", false],
            [204, "reopenSealed", false], [208, "clocksMissing", true], [212, "basinUnverified", true]
          ];
          var REC_I64 = [[8, "l"], [16, "u"], [24, "c"], [32, "b"], [40, "r"], [48, "tts"], [56, "ttrEff"], [64, "nEff"], [72, "defect"], [104, "acceptThreshold"], [112, "bandWidth"], [176, "budget"], [184, "elapsed"]];
          function writeRec(at, st) {
            if (!st || typeof st !== "object" || !Array.isArray(st.guard) || st.guard.length !== 7) {
              throw new Error("Invalid StateRec");
            }
            var v = refresh(), k;
            for (k = 0; k < REC_I32.length; k++) v.setInt32(at + REC_I32[k][0], toI32(st[REC_I32[k][1]]), true);
            for (k = 0; k < REC_B32.length; k++) v.setInt32(at + REC_B32[k][0], toFlagI32(st[REC_B32[k][1]], REC_B32[k][2]), true);
            for (k = 0; k < REC_I64.length; k++) v.setBigInt64(at + REC_I64[k][0], toI64(st[REC_I64[k][1]]), true);
            for (k = 0; k < 7; k++) v.setBigInt64(at + 120 + k * 8, toI64(st.guard[k]), true);
            for (var p = 216; p < 256; p += 8) v.setBigInt64(at + p, BigInt(0), true);
          }
          return {
            sizeBytes: bytes.length,
            exports: WebAssembly.Module.exports(inst.module).map(function (x) { return x.name; }),
            digestHex: function () {
              var at = ensure(1) + 440;
              var rc = ex.vectors_hash(at);
              if (rc !== 0) return "ERR(" + rc + ")";
              return S.bytesToHex(refresh().buffer.slice(at, at + 32));
            },
            evalState: function (st) {
              var at = ensure(1);
              writeRec(at, st);
              var rTag = ex.step(at, at + 256);
              var aTag = ex.accept(at, at + 320);
              var v = refresh();
              return {
                rTag: rTag, regime: rTag >= 0 ? (REGIMES[rTag] || ("Tag " + rTag)) : ("Err " + rTag),
                payload0: rTag >= 0 ? v.getBigInt64(at + 256, true).toString() : "—",
                payload1: rTag >= 0 ? v.getInt32(at + 264, true) : 0,
                aTag: aTag, verdict: aTag >= 0 ? (VERDICTS[aTag] || ("Tag " + aTag)) : ("Err " + aTag),
                prop: aTag >= 0 ? v.getInt32(at + 320, true) : 0,
                site: aTag >= 0 ? v.getInt32(at + 324, true) : 0,
                margin: aTag >= 0 ? v.getBigInt64(at + 328, true).toString() : "—",
                reason: aTag >= 0 ? v.getInt32(at + 344, true) : 0
              };
            },
            diagnose: function (triples) {
              if (!Array.isArray(triples) || triples.length > 1024) return { err: -14 };
              for (var i = 0; i < triples.length; i++) {
                if (!(i in triples) || !triples[i] || typeof triples[i] !== "object") {
                  return { err: -14 };
                }
              }
              var at = ensure(triples.length), out = at + 384, stride = at + 472, v = refresh();
              for (var j = 0; j < triples.length; j++) {
                var tr = triples[j], off = stride + j * 40;
                v.setBigInt64(off + 0, toI64(tr.e), true); v.setBigInt64(off + 8, toI64(tr.v), true);
                v.setBigInt64(off + 16, toI64(tr.g), true); v.setBigInt64(off + 24, toI64(tr.theta), true);
                v.setInt32(off + 32, toFlagI32(tr.absorbed, false), true); v.setInt32(off + 36, toI32(tr.reserve), true);
              }
              var rc = ex.diagnose(stride, triples.length, out);
              v = refresh();
              if (rc !== 0) return { err: rc };
              var rawAxis = v.getInt32(out, true);
              var absFlag = v.getInt32(out + 4, true) === 1;
              var sEpi = v.getBigInt64(out + 8, true);
              var sVital = v.getBigInt64(out + 16, true);
              var sGov = v.getBigInt64(out + 24, true);
              var activePairs = absFlag
                ? [[AXES[1], sEpi], [AXES[3], sGov]]
                : [[AXES[1], sEpi], [AXES[2], sVital], [AXES[3], sGov]];
              var bindingAxes = [];
              if (rawAxis !== 0 && !activePairs.some(function (p) { return p[1] < 0n; })) {
                var minVal = activePairs.reduce(function (m, p) { return p[1] < m ? p[1] : m; }, activePairs[0][1]);
                for (var ai = 0; ai < activePairs.length; ai++) {
                  if (activePairs[ai][1] === minVal) bindingAxes.push(activePairs[ai][0]);
                }
              }
              return {
                bindingAxis: AXES[rawAxis] || String(rawAxis),
                bindingAxes: bindingAxes,
                absorbed: absFlag,
                sEpi: sEpi.toString(), sVital: sVital.toString(),
                sGov: sGov.toString(), ruinStep: v.getBigInt64(out + 32, true).toString(),
                terminalReserve: v.getBigInt64(out + 40, true).toString(), thetaBasin: v.getBigInt64(out + 48, true).toString()
              };
            }
          };
        });
      }).catch(function (err) { corePromise = null; throw err; });
    return corePromise;
  }

  function cloneState(patch) {
    var base = JSON.parse(JSON.stringify(PRESETS.interior));
    if (patch) for (var k in patch) if (k !== "label") base[k] = Array.isArray(patch[k]) ? patch[k].slice() : patch[k];
    return base;
  }

  function makeMetricTile(lbl, val, modCls) {
    var tile = S.makeEl("div", "stoch-wasm-metric" + (modCls ? " " + modCls : ""));
    tile.appendChild(S.makeEl("span", "stoch-wasm-metric-k", null, lbl));
    tile.appendChild(S.makeEl("strong", "stoch-wasm-metric-v", null, String(val)));
    return tile;
  }

  function openWasmLab(opener) {
    var DEFAULT_TRIPLES = [
      { e: 520000, v: 410000, g: 600000, theta: 450000, absorbed: 0, reserve: 120 },
      { e: 480000, v: 260000, g: 590000, theta: 180000, absorbed: 0, reserve: 95 }
    ];
    var curState = cloneState(PRESETS.interior);
    var activePreset = "interior";
    var triples = DEFAULT_TRIPLES.map(function (x) { return Object.assign({}, x); });
    var tm = S.createTabbedModal({
      id: "stoch-wasm-dialog", title: S.mt("wasmTitle", "WASM Triad & Grammar Lab"), cls: "stoch-wide-modal", opener: opener,
      tabs: [
        ["probe", S.mt("wasmTabProbe", "1. 5-Stage Probe")],
        ["wire", S.mt("wasmTabWire", "2. Telos/Skopos ABI Map")],
        ["fold", S.mt("wasmTabFold", "3. Ex-Post Diagnose()")],
        ["seal", S.mt("wasmTabSeal", "4. Fixture SHA-256")]
      ]
    });
    var mdl = tm.mdl, pProbe = tm.panels.probe, pWire = tm.panels.wire, pFold = tm.panels.fold, pSeal = tm.panels.seal;

    var outBox = S.makeEl("div", "stoch-wasm-out");
    var presetRow = S.makeEl("div", "stoch-quote-seg-row"), presetBtns = {};
    var presetLabels = {
      interior: S.mt("wasmPresetInterior", "Interior"),
      boundary: S.mt("wasmPresetBoundary", "Boundary"),
      collapse: S.mt("wasmPresetCollapse", "Collapse"),
      unparsableMissing: S.mt("wasmPresetMissing", "Missing Axis (-1)"),
      unparsableReopen: S.mt("wasmPresetReopen", "Reopen Sealed"),
      unparsableTape: S.mt("wasmPresetTape", "Unattested Tape")
    };
    Object.keys(PRESETS).forEach(function (pk2) {
      var pb = S.makeEl("button", "stoch-quote-seg-btn", { type: "button", "aria-pressed": pk2 === activePreset ? "true" : "false" }, presetLabels[pk2] || PRESETS[pk2].label);
      pb.addEventListener("click", function () { curState = cloneState(PRESETS[pk2]); activePreset = pk2; refreshProbe(); });
      presetBtns[pk2] = pb;
      presetRow.appendChild(pb);
    });
    var resetProbeBtn = S.makeEl("button", "stoch-bm-mini-btn", { type: "button" }, S.mt("wasmReset", "Reset"));
    resetProbeBtn.addEventListener("click", function () { curState = cloneState(PRESETS.interior); activePreset = "interior"; refreshProbe(); });
    presetRow.appendChild(resetProbeBtn);

    function syncPresetBtns() {
      Object.keys(presetBtns).forEach(function (k) {
        presetBtns[k].setAttribute("aria-pressed", k === activePreset ? "true" : "false");
      });
    }

    var grid = S.makeEl("div", "stoch-wasm-grid");
    var guardInputs = [];
    [
      S.mt("wasmSiteT1", "T1 Frame"), S.mt("wasmSiteT2", "T2 Severity"), S.mt("wasmSiteT3", "T3 Archive"),
      S.mt("wasmSiteT4", "T4 Form."), S.mt("wasmSiteT5", "T5 Clock"), S.mt("wasmSiteT6", "T6 Perf."), S.mt("wasmSiteT7", "T7 Liab.")
    ].forEach(function (lbl, idx) {
      var wrap = S.makeEl("label", "stoch-wasm-field", { "data-site": "T" + (idx + 1) });
      wrap.appendChild(S.makeEl("span", null, null, lbl));
      var inp = S.makeEl("input", null, { type: "number", step: "50000", value: String(curState.guard[idx]) });
      inp.addEventListener("change", function () {
        var parsed = parseInt(inp.value, 10);
        curState.guard[idx] = Number.isSafeInteger(parsed) ? parsed : -1;
        inp.value = String(curState.guard[idx]);
        activePreset = ""; syncPresetBtns();
        runProbe();
      });
      var missB = S.makeEl("button", "stoch-bm-mini-btn", { type: "button" }, S.mt("wasmMissingBtn", "Missing (-1)"));
      missB.addEventListener("click", function () {
        curState.instrument = 1; curState.missingSlot = idx + 1; curState.guard[idx] = -1; inp.value = "-1";
        activePreset = ""; syncPresetBtns();
        runProbe();
      });
      wrap.appendChild(inp); wrap.appendChild(missB); grid.appendChild(wrap);
      guardInputs.push(inp);
    });

    var flagsRow = S.makeEl("div", "stoch-quote-seg-row"), flagBtns = [];
    [
      ["reopenSealed", "reopen_sealed", S.mt("wasmFlagReopen", "Reopen sealed")],
      ["clocksMissing", "clocks_missing", S.mt("wasmFlagClocks", "Clocks missing")],
      ["govCorrupt", "gov_corrupt", S.mt("wasmFlagGov", "Governance corrupt")],
      ["vitalFloor", "vital_floor", S.mt("wasmFlagVital", "Vital floor breach")],
      ["basinUnverified", "basin_unverified", S.mt("wasmSiteT7", "T7 Liab.") + " · basin_unverified"]
    ].forEach(function (fl) {
      var cb = S.makeEl("button", "stoch-quote-seg-btn", { type: "button", "aria-pressed": "false", title: fl[1] }, fl[2]);
      cb.addEventListener("click", function () {
        curState[fl[0]] = curState[fl[0]] ? 0 : 1;
        cb.setAttribute("aria-pressed", curState[fl[0]] ? "true" : "false");
        activePreset = ""; syncPresetBtns();
        runProbe();
      });
      flagBtns.push([fl[0], cb]);
      flagsRow.appendChild(cb);
    });

    pProbe.appendChild(presetRow); pProbe.appendChild(flagsRow); pProbe.appendChild(grid); pProbe.appendChild(outBox);

    var tblWrap = S.makeEl("div", "stoch-wasm-table-wrap");
    var tbl = S.makeEl("table", "stoch-wasm-table");
    var thead = S.makeEl("thead"), thr = S.makeEl("tr");
    [S.mt("wasmThBytes", "Bytes"), S.mt("wasmThField", "Field"), S.mt("wasmThRole", "Role")].forEach(function (h) { thr.appendChild(S.makeEl("th", null, null, h)); });
    thead.appendChild(thr); tbl.appendChild(thead);
    var tbody = S.makeEl("tbody");
    WIRE_FIELDS.forEach(function (wf, wfIdx) {
      var tr = S.makeEl("tr");
      wf.forEach(function (c, cIdx) {
        var txt = (wfIdx === WIRE_FIELDS.length - 1 && cIdx === 2) ? S.mt("wasmWireAbsent", "ARCHITECTURALLY ABSENT — ContingencyTape::new(0) in accept()") : c;
        tr.appendChild(S.makeEl("td", null, null, txt));
      });
      tbody.appendChild(tr);
    });
    tbl.appendChild(tbody);
    tblWrap.appendChild(tbl);
    pWire.appendChild(S.makeEl("p", "stoch-bm-local-note", null, S.mt("wasmWireNote", "Fixed 256-byte StateRec wire layout. accept() passes ContingencyTape::new(0) so outcome invariance holds by omission.")));
    pWire.appendChild(tblWrap);

    var foldNote = S.makeEl("p", "stoch-bm-local-note", null, S.mt("wasmFoldNote", "Isolated Ex-Post Trajectory Fold (DiagnosisOut ≠ StateRec — cannot feed back into step())."));
    var foldOut = S.makeEl("div", "stoch-wasm-out");
    var foldList = S.makeEl("div", "stoch-bm-list");
    var foldBtns = S.makeEl("div", "stoch-quote-seg-row");
    [[S.mt("wasmAddStep", "+ Add StepTriple"), { e: 550000, v: 190000, g: 510000, theta: 120000, absorbed: 0, reserve: 40 }], [S.mt("wasmAddAbsorbed", "+ Add Absorbed Step"), { e: 500000, v: -1, g: 500000, theta: 0, absorbed: 1, reserve: 0 }]].forEach(function (sp) {
      var b = S.makeEl("button", "stoch-quote-seg-btn", { type: "button" }, sp[0]);
      b.addEventListener("click", function () { triples.push(Object.assign({}, sp[1])); renderFold(); });
      foldBtns.appendChild(b);
    });
    var resetFoldBtn = S.makeEl("button", "stoch-bm-mini-btn", { type: "button" }, S.mt("wasmReset", "Reset"));
    resetFoldBtn.addEventListener("click", function () {
      triples = DEFAULT_TRIPLES.map(function (x) { return Object.assign({}, x); });
      renderFold();
    });
    foldBtns.appendChild(resetFoldBtn);
    pFold.appendChild(foldNote); pFold.appendChild(foldBtns); pFold.appendChild(foldList); pFold.appendChild(foldOut);

    var coreRef = null;
    function verdictBadgeCls(v) {
      if (v === "Interior") return "is-ok";
      if (v === "Boundary") return "is-warn";
      return "is-err";
    }
    function runProbe() {
      if (!coreRef) return;
      var res = coreRef.evalState(curState);
      outBox.innerHTML = "";
      outBox.setAttribute("data-verdict", res.verdict.toLowerCase());
      var vRow = S.makeEl("div", "stoch-wasm-verdict-row");
      vRow.appendChild(S.makeEl("span", "stoch-comp-badge " + verdictBadgeCls(res.verdict), null, "accept(): " + res.verdict + " (#" + res.aTag + ")"));
      vRow.appendChild(S.makeEl("span", "stoch-comp-badge", null, "step(): " + res.regime));
      var mGrid = S.makeEl("div", "stoch-wasm-metrics");
      mGrid.appendChild(makeMetricTile(S.mt("wasmMetricVerdict", "accept() verdict"), res.verdict + " (tag=" + res.aTag + ")"));
      mGrid.appendChild(makeMetricTile(S.mt("wasmMetricReason", "Reason"), REASONS[res.reason] || res.reason));
      mGrid.appendChild(makeMetricTile(S.mt("wasmMetricSite", "Site"), res.site === 0 ? "0" : ("T" + res.site)));
      mGrid.appendChild(makeMetricTile(S.mt("wasmMetricMargin", "Margin"), res.margin));
      mGrid.appendChild(makeMetricTile(S.mt("wasmMetricRegime", "step() regime"), res.regime));
      mGrid.appendChild(makeMetricTile(S.mt("wasmMetricPayload", "Payload"), res.payload0));
      outBox.appendChild(vRow);
      outBox.appendChild(mGrid);
    }
    function refreshProbe() {
      syncPresetBtns();
      guardInputs.forEach(function (inp, i) { inp.value = String(curState.guard[i]); });
      flagBtns.forEach(function (fb) { fb[1].setAttribute("aria-pressed", curState[fb[0]] ? "true" : "false"); });
      runProbe();
    }
    function renderFold() {
      foldList.innerHTML = "";
      triples.forEach(function (tr, idx) {
        var r = S.makeEl("div", "stoch-bm-item stoch-comp-row");
        var txt = S.mt("wasmStepLbl", "Step") + " " + idx + ": E=" + tr.e + " V=" + tr.v + " G=" + tr.g + " Θ=" + tr.theta + (tr.absorbed ? " " + S.mt("wasmAbsorbedTag", "[ABSORBED]") : "") + " reserve=" + tr.reserve;
        r.appendChild(S.makeEl("span", "stoch-bm-local-note", null, txt));
        var remBtn = S.makeEl("button", "stoch-bm-mini-btn stoch-bm-del-btn", {
          type: "button",
          "aria-label": S.mt("wasmRemoveStep", "Remove step"),
          title: S.mt("wasmRemoveStep", "Remove step")
        }, "✕");
        remBtn.disabled = triples.length <= 1;
        remBtn.addEventListener("click", function () {
          if (triples.length <= 1) return;
          triples.splice(idx, 1);
          renderFold();
        });
        r.appendChild(remBtn);
        foldList.appendChild(r);
      });
      if (coreRef) {
        var d = coreRef.diagnose(triples);
        foldOut.innerHTML = "";
        if (d.err) {
          foldOut.textContent = S.mt("wasmErr", "WASM error: {v}", d.err);
          return;
        }
        var mGrid = S.makeEl("div", "stoch-wasm-metrics");
        mGrid.appendChild(makeMetricTile(S.mt("wasmMetricBinding", "Binding axis"), d.bindingAxis));
        mGrid.appendChild(makeMetricTile("S_epi", d.sEpi));
        mGrid.appendChild(makeMetricTile("S_vital", d.sVital));
        mGrid.appendChild(makeMetricTile("S_gov", d.sGov));
        mGrid.appendChild(makeMetricTile("Θ_basin", d.thetaBasin));
        mGrid.appendChild(makeMetricTile(S.mt("wasmMetricAbsorbed", "Absorbed"), String(d.absorbed)));
        mGrid.appendChild(makeMetricTile(S.mt("wasmMetricRuin", "Ruin step"), d.ruinStep));
        foldOut.appendChild(mGrid);
      }
    }

    mdl.open(opener);
    outBox.textContent = S.mt("wasmLoading", "Loading stoch_abi.wasm...");
    loadWasmCore().then(function (core) {
      coreRef = core;
      refreshProbe();
      renderFold();
      pSeal.innerHTML = "";
      pSeal.appendChild(S.makeEl("p", null, null, S.mt("wasmBinSummary", "Binary size: {v} bytes (budget <= 16,384 B) · Zero imports", core.sizeBytes)));
      pSeal.appendChild(S.makeEl("p", null, null, S.mt("wasmExports", "Exports: {v}", core.exports.join(", "))));
      var shaHex = core.digestHex();
      var shaHead = S.makeEl("div", "stoch-comp-row");
      shaHead.appendChild(S.makeEl("strong", "stoch-bm-local-note", null, "vectors_hash() SHA-256"));
      var copyShaBtn = S.makeEl("button", "stoch-bm-mini-btn", { type: "button" }, S.mt("wasmCopySha", "Copy SHA-256"));
      copyShaBtn.addEventListener("click", function () {
        S.copyText(shaHex).then(function () {
          copyShaBtn.textContent = "✓";
          setTimeout(function () { copyShaBtn.textContent = S.mt("wasmCopySha", "Copy SHA-256"); }, 1200);
        }).catch(function () {});
      });
      shaHead.appendChild(copyShaBtn);
      pSeal.appendChild(shaHead);
      pSeal.appendChild(S.makeEl("pre", "stoch-cite-pre", null, shaHex));
    }).catch(function (err) {
      outBox.textContent = S.mt("wasmErr", "WASM error: {v}", String(err && err.message || err));
    });
  }

  S.registerFeature("wasm-lab", { openWasmLab: openWasmLab, loadWasmCore: loadWasmCore });
})();
