(function () {
  "use strict";
  var S = window.__stochShell;
  if (!S) return;

  var REGIMES = ["BufferedAction", "ReversibleFractionalProbe", "InwardAction", "Quarantine", "AlgedonicHalt", "NoAction"];
  var VERDICTS = ["Interior", "Boundary", "Collapse", "Unparsable"];
  var REASONS = ["—", "1: Skeleton", "2: AxialCoverage", "3: MarginMissing", "4: BudgetExceeded", "5: CounterInductiveReopen"];
  var AXES = ["None", "Epistemic (E)", "Vital (V)", "Governance (G)"];

  var PRESETS = {
    interior: { label: "Interior", instrument: 0, missingSlot: 0, l: 0, u: 1400, c: 400, b: 0, r: 0, tts: 10, ttrEff: 10, nEff: 1000, defect: 0, reversible: 1, govCorrupt: 0, vitalFloor: 0, govFloor: 0, tape: 1, site: 0, acceptThreshold: 100000, bandWidth: 50000, guard: [500000, 500000, 500000, 500000, 500000, 500000, 500000], budget: 1000, elapsed: 10, proposition: 0, stepIndex: -1, lethalOmission: 0, reopenSealed: 0, clocksMissing: 0 },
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
    ["— (none)", "ContingencyTape (skopós)", "ARCHITECTURALLY ABSENT — ContingencyTape::new(0) in accept()"]
  ];

  function toI64(val) {
    if (typeof val === "bigint") return val;
    var n = Number(val);
    if (!Number.isSafeInteger(n)) throw new Error("Invalid integer for i64: " + val);
    return BigInt(n);
  }

  var corePromise = null;
  function loadWasmCore() {
    if (corePromise) return corePromise;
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
          if (ex.abi_version() !== 1n) throw new Error("ABI != 1");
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
          function writeRec(at, st) {
            var v = refresh();
            v.setInt32(at + 0, st.instrument | 0, true); v.setInt32(at + 4, st.missingSlot | 0, true);
            v.setBigInt64(at + 8, toI64(st.l), true); v.setBigInt64(at + 16, toI64(st.u), true);
            v.setBigInt64(at + 24, toI64(st.c), true); v.setBigInt64(at + 32, toI64(st.b), true);
            v.setBigInt64(at + 40, toI64(st.r), true); v.setBigInt64(at + 48, toI64(st.tts), true);
            v.setBigInt64(at + 56, toI64(st.ttrEff), true); v.setBigInt64(at + 64, toI64(st.nEff), true);
            v.setBigInt64(at + 72, toI64(st.defect), true);
            v.setInt32(at + 80, st.reversible ? 1 : 0, true); v.setInt32(at + 84, st.govCorrupt ? 1 : 0, true);
            v.setInt32(at + 88, st.vitalFloor ? 1 : 0, true); v.setInt32(at + 92, st.govFloor ? 1 : 0, true);
            v.setInt32(at + 96, st.tape ? 1 : 0, true); v.setInt32(at + 100, st.site | 0, true);
            v.setBigInt64(at + 104, toI64(st.acceptThreshold), true); v.setBigInt64(at + 112, toI64(st.bandWidth), true);
            for (var k = 0; k < 7; k++) v.setBigInt64(at + 120 + k * 8, toI64(st.guard[k]), true);
            v.setBigInt64(at + 176, toI64(st.budget), true); v.setBigInt64(at + 184, toI64(st.elapsed), true);
            v.setInt32(at + 192, st.proposition | 0, true); v.setInt32(at + 196, st.stepIndex | 0, true);
            v.setInt32(at + 200, st.lethalOmission ? 1 : 0, true); v.setInt32(at + 204, st.reopenSealed ? 1 : 0, true);
            v.setInt32(at + 208, st.clocksMissing ? 1 : 0, true); v.setInt32(at + 212, 0, true);
            for (var p = 216; p < 256; p += 8) v.setBigInt64(at + p, 0n, true);
          }
          return {
            sizeBytes: bytes.length,
            exports: WebAssembly.Module.exports(inst.module).map(function (x) { return x.name; }),
            digestHex: function () {
              var at = ensure(1) + 440;
              var rc = ex.vectors_hash(at);
              if (rc !== 0) return "ERR(" + rc + ")";
              return Array.from(new Uint8Array(refresh().buffer, at, 32)).map(function (b) { return b.toString(16).padStart(2, "0"); }).join("");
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
              var at = ensure(triples.length), out = at + 384, stride = at + 472, v = refresh();
              triples.forEach(function (tr, i) {
                var off = stride + i * 40;
                v.setBigInt64(off + 0, toI64(tr.e), true); v.setBigInt64(off + 8, toI64(tr.v), true);
                v.setBigInt64(off + 16, toI64(tr.g), true); v.setBigInt64(off + 24, toI64(tr.theta), true);
                v.setInt32(off + 32, tr.absorbed ? 1 : 0, true); v.setInt32(off + 36, tr.reserve | 0, true);
              });
              var rc = ex.diagnose(stride, triples.length, out);
              v = refresh();
              if (rc !== 0) return { err: rc };
              return {
                bindingAxis: AXES[v.getInt32(out, true)] || String(v.getInt32(out, true)),
                absorbed: v.getInt32(out + 4, true) === 1,
                sEpi: v.getBigInt64(out + 8, true).toString(), sVital: v.getBigInt64(out + 16, true).toString(),
                sGov: v.getBigInt64(out + 24, true).toString(), ruinStep: v.getBigInt64(out + 32, true).toString(),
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

  function openWasmLab(opener) {
    var mdl = S.createModal({ id: "stoch-wasm-dialog", title: S.mt("wasmTitle", "WASM Triad & Grammar Lab"), cls: "stoch-wide-modal", opener: opener });
    var body = mdl.body;
    body.innerHTML = "";
    var tabs = S.makeEl("div", "stoch-tabs", { role: "tablist" });
    var panels = {}, curState = cloneState(PRESETS.interior);
    var triples = [
      { e: 520000, v: 410000, g: 600000, theta: 450000, absorbed: 0, reserve: 120 },
      { e: 480000, v: 260000, g: 590000, theta: 180000, absorbed: 0, reserve: 95 }
    ];

    function makeTab(id, lbl, active) {
      var b = S.makeEl("button", "stoch-tab", { type: "button", role: "tab", "aria-selected": active ? "true" : "false" }, lbl);
      var p = S.makeEl("div", "stoch-panel"); p.hidden = !active;
      b.addEventListener("click", function () {
        Array.from(tabs.children).forEach(function (x) { x.setAttribute("aria-selected", x === b ? "true" : "false"); });
        for (var k in panels) panels[k].hidden = k !== id;
      });
      tabs.appendChild(b); panels[id] = p; return p;
    }

    var pProbe = makeTab("probe", "1. 5-Stage Probe", true);
    var pWire = makeTab("wire", "2. Telos/Skopos ABI Map", false);
    var pFold = makeTab("fold", "3. Ex-Post Diagnose()", false);
    var pSeal = makeTab("seal", "4. Fixture SHA-256", false);
    body.appendChild(tabs);
    for (var pk in panels) body.appendChild(panels[pk]);

    var outBox = S.makeEl("div", "stoch-wasm-out");
    var presetRow = S.makeEl("div", "stoch-quote-seg-row");
    Object.keys(PRESETS).forEach(function (pk2) {
      var pb = S.makeEl("button", "stoch-quote-seg-btn", { type: "button" }, PRESETS[pk2].label);
      pb.addEventListener("click", function () { curState = cloneState(PRESETS[pk2]); refreshProbe(); });
      presetRow.appendChild(pb);
    });

    var grid = S.makeEl("div", "stoch-wasm-grid");
    var guardInputs = [];
    ["T1 Frame", "T2 Severity", "T3 Archive", "T4 Form.", "T5 Clock", "T6 Perf.", "T7 Liab."].forEach(function (lbl, idx) {
      var wrap = S.makeEl("label", "stoch-wasm-field", { "data-site": "T" + (idx + 1) });
      wrap.appendChild(S.makeEl("span", null, null, lbl));
      var inp = S.makeEl("input", null, { type: "number", step: "50000", value: String(curState.guard[idx]) });
      inp.addEventListener("change", function () {
        var parsed = parseInt(inp.value, 10);
        curState.guard[idx] = Number.isSafeInteger(parsed) ? parsed : -1;
        inp.value = String(curState.guard[idx]);
        runProbe();
      });
      var missB = S.makeEl("button", "stoch-bm-mini-btn", { type: "button" }, "Missing (-1)");
      missB.addEventListener("click", function () { curState.instrument = 1; curState.missingSlot = idx + 1; curState.guard[idx] = -1; inp.value = "-1"; runProbe(); });
      wrap.appendChild(inp); wrap.appendChild(missB); grid.appendChild(wrap);
      guardInputs.push(inp);
    });

    var flagsRow = S.makeEl("div", "stoch-quote-seg-row"), flagBtns = [];
    [["reopenSealed", "reopen_sealed"], ["clocksMissing", "clocks_missing"], ["govCorrupt", "gov_corrupt"], ["vitalFloor", "vital_floor"]].forEach(function (fl) {
      var cb = S.makeEl("button", "stoch-quote-seg-btn", { type: "button", "aria-pressed": "false" }, fl[1]);
      cb.addEventListener("click", function () { curState[fl[0]] = curState[fl[0]] ? 0 : 1; cb.setAttribute("aria-pressed", curState[fl[0]] ? "true" : "false"); runProbe(); });
      flagBtns.push([fl[0], cb]);
      flagsRow.appendChild(cb);
    });

    pProbe.appendChild(presetRow); pProbe.appendChild(flagsRow); pProbe.appendChild(grid); pProbe.appendChild(outBox);

    var tbl = S.makeEl("table", "stoch-wasm-table");
    WIRE_FIELDS.forEach(function (wf) {
      var tr = S.makeEl("tr");
      tr.appendChild(S.makeEl("td", null, null, wf[0]));
      tr.appendChild(S.makeEl("td", null, null, wf[1]));
      tr.appendChild(S.makeEl("td", null, null, wf[2]));
      tbl.appendChild(tr);
    });
    pWire.appendChild(S.makeEl("p", "stoch-bm-local-note", null, "Fixed 256-byte StateRec wire layout. accept() passes ContingencyTape::new(0) so outcome invariance holds by omission."));
    pWire.appendChild(tbl);

    var foldNote = S.makeEl("p", "stoch-bm-local-note", null, "Isolated Ex-Post Trajectory Fold (DiagnosisOut ≠ StateRec — cannot feed back into step()).");
    var foldOut = S.makeEl("div", "stoch-wasm-out");
    var foldList = S.makeEl("div", "stoch-bm-list");
    var addStepBtn = S.makeEl("button", "stoch-quote-seg-btn", { type: "button" }, "+ Add StepTriple");
    var absorbBtn = S.makeEl("button", "stoch-quote-seg-btn", { type: "button" }, "+ Add Absorbed Step");
    var foldBtns = S.makeEl("div", "stoch-quote-seg-row"); foldBtns.appendChild(addStepBtn); foldBtns.appendChild(absorbBtn);
    pFold.appendChild(foldNote); pFold.appendChild(foldBtns); pFold.appendChild(foldList); pFold.appendChild(foldOut);

    var coreRef = null;
    function runProbe() {
      if (!coreRef) return;
      var res = coreRef.evalState(curState);
      outBox.textContent = "accept(): " + res.verdict + " (tag=" + res.aTag + ", reason=" + (REASONS[res.reason] || res.reason) + ", site=" + res.site + ", margin=" + res.margin + ")  |  step(): " + res.regime + " (payload0=" + res.payload0 + ")";
      outBox.setAttribute("data-verdict", res.verdict.toLowerCase());
    }
    function refreshProbe() {
      guardInputs.forEach(function (inp, i) { inp.value = String(curState.guard[i]); });
      flagBtns.forEach(function (fb) { fb[1].setAttribute("aria-pressed", curState[fb[0]] ? "true" : "false"); });
      runProbe();
    }
    function renderFold() {
      foldList.innerHTML = "";
      triples.forEach(function (tr, idx) {
        var r = S.makeEl("div", "stoch-bm-item");
        r.textContent = "Step " + idx + ": E=" + tr.e + " V=" + tr.v + " G=" + tr.g + " Θ=" + tr.theta + (tr.absorbed ? " [ABSORBED]" : "") + " reserve=" + tr.reserve;
        foldList.appendChild(r);
      });
      if (coreRef) {
        var d = coreRef.diagnose(triples);
        foldOut.textContent = d.err ? ("Error " + d.err) : ("diagnose(): binding=" + d.bindingAxis + " · S_epi=" + d.sEpi + " · S_vital=" + d.sVital + " · S_gov=" + d.sGov + " · Θ_basin=" + d.thetaBasin + " · absorbed=" + d.absorbed + " · ruin_step=" + d.ruinStep);
      }
    }
    addStepBtn.addEventListener("click", function () { triples.push({ e: 550000, v: 190000, g: 510000, theta: 120000, absorbed: 0, reserve: 40 }); renderFold(); });
    absorbBtn.addEventListener("click", function () { triples.push({ e: 500000, v: -1, g: 500000, theta: 0, absorbed: 1, reserve: 0 }); renderFold(); });

    mdl.open(opener);
    outBox.textContent = "Loading stoch_abi.wasm...";
    loadWasmCore().then(function (core) {
      coreRef = core;
      refreshProbe();
      renderFold();
      pSeal.innerHTML = "";
      pSeal.appendChild(S.makeEl("p", null, null, "Binary size: " + core.sizeBytes + " bytes (budget <= 16,384 B) · Zero imports"));
      pSeal.appendChild(S.makeEl("p", null, null, "Exports: " + core.exports.join(", ")));
      pSeal.appendChild(S.makeEl("pre", "stoch-cite-pre", null, "vectors_hash() SHA-256:\n" + core.digestHex()));
    }).catch(function (err) {
      outBox.textContent = "WASM error: " + String(err && err.message || err);
    });
  }

  S.registerFeature("wasm-lab", { openWasmLab: openWasmLab });
})();
