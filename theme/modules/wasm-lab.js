(function () {
  "use strict";
  var S = window.__stochShell;
  if (!S) return;

  var REGIMES = ["BufferedAction", "ReversibleFractionalProbe", "InwardAction", "Quarantine", "AlgedonicHalt", "NoAction"];
  var VERDICTS = ["Interior", "Boundary", "Collapse", "Unparsable"];
  var REASONS = ["—", "1: Skeleton", "2: AxialCoverage", "3: MarginMissing", "4: BudgetExceeded", "5: CounterInductiveReopen"];
  var AXES = ["None", "Epistemic (E)", "Vital (V)", "Political (G)"];

  var PRESETS = {
    interior: { label: "Interior", instrument: 0, missingSlot: 0, l: 0, u: 1400, c: 400, b: 0, r: 0, tts: 11, ttrEff: 10, nEff: 1000, defect: 0, reversible: 1, govCorrupt: 0, vitalFloor: 0, govFloor: 0, tape: 1, site: 0, acceptThreshold: 100000, bandWidth: 50000, guard: [500000, 500000, 500000, 500000, 500000, 500000, 500000], budget: 1000, elapsed: 10, proposition: 0, stepIndex: -1, lethalOmission: 0, reopenSealed: 0, clocksMissing: 0, basinUnverified: 0, initiative: 0, metisFirewallBreached: 0, commitmentUnbonded: 0 },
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
    ["216..227", "initiative (0..=4), metis_firewall_breached, commitment_unbonded (3×i32)", "Initiative posture & guards"],
    ["228..255", "reserved1 (28×u8)", "Zero-filled reserved tail"],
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

  var EX_POST_BRAND = Symbol.for("stoch.exPostDiagnosis");
  var EX_POST_DIAGNOSES = new WeakSet();
  var MAP_FOR_EACH = typeof Map === "function" ? Map.prototype.forEach : null;
  var SET_FOR_EACH = typeof Set === "function" ? Set.prototype.forEach : null;
  var THROW_TYPE_ERROR = Object.getOwnPropertyDescriptor(Function.prototype, "caller") ? Object.getOwnPropertyDescriptor(Function.prototype, "caller").get : null;
  var MAP_SIZE = typeof Map === "function" && Object.getOwnPropertyDescriptor(Map.prototype, "size") ? Object.getOwnPropertyDescriptor(Map.prototype, "size").get : null;
  var SET_SIZE = typeof Set === "function" && Object.getOwnPropertyDescriptor(Set.prototype, "size") ? Object.getOwnPropertyDescriptor(Set.prototype, "size").get : null;
  function isRealMap(x) {
    if (!MAP_SIZE || x === null || typeof x !== "object") return false;
    try { MAP_SIZE.call(x); return true; } catch (e) { return false; }
  }
  function isRealSet(x) {
    if (!SET_SIZE || x === null || typeof x !== "object") return false;
    try { SET_SIZE.call(x); return true; } catch (e) { return false; }
  }
  var DIAG_KEYS = ["bindingaxis", "bindingaxes", "bindingmask", "sepi", "svital", "sgov", "ruinstep", "terminalreserve", "thetabasin", "mleontief", "absorbed", "expost"];

  function normDiagKey(k) {
    return String(k).replace(/[\u0398\u03b8]/g, "theta").replace(/[_-]/g, "").toLowerCase();
  }

  function assertControlInput(obj, fnName) {
    if (obj === null || typeof obj !== "object" || Array.isArray(obj)) {
      throw new Error("E_EX_POST_CONTROL: " + fnName + " requires a control input object");
    }
    var seen = new WeakMap();
    var verifiedCollectionProtos = new WeakSet();
    var cloneFn = typeof structuredClone === "function" ? structuredClone : (typeof window !== "undefined" && typeof window.structuredClone === "function" ? window.structuredClone : null);
    function recordRealCollectionProtos(col) {
      var p;
      try { p = Object.getPrototypeOf(col); }
      catch (e) { throw new Error("E_EX_POST_CONTROL: " + fnName + " refuses throwing getPrototypeOf"); }
      while (p && p !== Object.prototype && p !== Map.prototype && p !== Set.prototype) {
        if (!cloneFn) {
          throw new Error("E_EX_POST_CONTROL: " + fnName + " refuses unverifiable collection prototype without structuredClone");
        }
        try { cloneFn(p); }
        catch (e) { throw new Error("E_EX_POST_CONTROL: " + fnName + " refuses opaque Map/Set prototype proxy in control input"); }
        verifiedCollectionProtos.add(p);
        try { p = Object.getPrototypeOf(p); }
        catch (e) { throw new Error("E_EX_POST_CONTROL: " + fnName + " refuses throwing getPrototypeOf"); }
      }
    }
    function scan(node, isTop) {
      if (typeof node === "symbol") {
        if (node === EX_POST_BRAND || (typeof node.description === "string" && DIAG_KEYS.indexOf(normDiagKey(node.description)) !== -1)) {
          throw new Error("E_EX_POST_CONTROL: " + fnName + " refuses ex-post diagnostic symbol");
        }
        return node;
      }
      if (node === null || (typeof node !== "object" && typeof node !== "function")) return node;
      if (EX_POST_DIAGNOSES.has(node)) throw new Error("E_EX_POST_CONTROL: " + fnName + " refuses ex-post DiagnosisOut view");
      if (seen.has(node)) return seen.get(node);
      var snap = isTop ? Object.create(null) : null;
      var isArr = !isTop && Array.isArray(node);
      var arrSnap = isArr ? [] : null;
      var arrLen = isArr ? node.length : 0;
      seen.set(node, snap || arrSnap || node);
      var realMap = isRealMap(node);
      var realSet = isRealSet(node);
      if (realMap) {
        recordRealCollectionProtos(node);
        if (MAP_FOR_EACH) {
          MAP_FOR_EACH.call(node, function (mv, mk) {
            if (typeof mk === "string" && DIAG_KEYS.indexOf(normDiagKey(mk)) !== -1) {
              throw new Error("E_EX_POST_CONTROL: " + fnName + " refuses diagnostic field " + mk);
            }
            scan(mk, false);
            scan(mv, false);
          });
        }
      }
      if (realSet) {
        recordRealCollectionProtos(node);
        if (SET_FOR_EACH) {
          SET_FOR_EACH.call(node, function (sv) { scan(sv, false); });
        }
      }
      // Browser JS cannot detect arbitrary plain-object Proxy traps without node:util.types.isProxy
      // (WASM marshalling still reads only allowlisted scalar fields); refuse opaque Map/Set proxies here.
      if (!realMap && !realSet) {
        var isIntrinsicCollectionProto =
          (typeof Map === "function" && node === Map.prototype) ||
          (typeof Set === "function" && node === Set.prototype);
        var looksLikeCollection = false;
        try {
          var tagStr = Object.prototype.toString.call(node);
          looksLikeCollection =
            (typeof Map === "function" && node instanceof Map) || tagStr === "[object Map]" ||
            (typeof Set === "function" && node instanceof Set) || tagStr === "[object Set]";
        } catch (e) {
          throw new Error("E_EX_POST_CONTROL: " + fnName + " refuses throwing Symbol.toStringTag or getPrototypeOf");
        }
        if (looksLikeCollection && !isIntrinsicCollectionProto && !verifiedCollectionProtos.has(node)) {
          throw new Error("E_EX_POST_CONTROL: " + fnName + " refuses opaque Map/Set proxy in control input");
        }
      }
      var visitedNames = Object.create(null);
      var visitedSyms = typeof Set === "function" ? new Set() : null;
      var cur = node;
      while (cur && cur !== Object.prototype && cur !== Array.prototype && cur !== Function.prototype && (typeof Map !== "function" || cur !== Map.prototype) && (typeof Set !== "function" || cur !== Set.prototype)) {
        var syms = typeof Object.getOwnPropertySymbols === "function" ? Object.getOwnPropertySymbols(cur) : [];
        for (var si = 0; si < syms.length; si++) {
          var sym = syms[si];
          if (sym && typeof sym.description === "string" && DIAG_KEYS.indexOf(normDiagKey(sym.description)) !== -1) {
            throw new Error("E_EX_POST_CONTROL: " + fnName + " refuses diagnostic symbol " + sym.description);
          }
          if (visitedSyms) {
            if (visitedSyms.has(sym)) continue;
            visitedSyms.add(sym);
          }
          var sd = Object.getOwnPropertyDescriptor(cur, sym);
          if (!sd) continue;
          var sv;
          if ("value" in sd) sv = sd.value;
          else if (typeof sd.get === "function") {
            try { sv = sd.get.call(node); }
            catch (e) { throw new Error("E_EX_POST_CONTROL: " + fnName + " refuses throwing symbol getter"); }
          }
          if (sym === EX_POST_BRAND && sv === true) {
            throw new Error("E_EX_POST_CONTROL: " + fnName + " refuses ex-post DiagnosisOut view");
          }
          scan(sv, false);
        }
        var names = Object.getOwnPropertyNames(cur);
        var curCloneSafe = cur !== node && typeof cur === "object" && !Array.isArray(cur);
        for (var i = 0; i < names.length; i++) {
          var k = names[i];
          if (DIAG_KEYS.indexOf(normDiagKey(k)) !== -1) {
            throw new Error("E_EX_POST_CONTROL: " + fnName + " refuses diagnostic field " + k);
          }
          if (visitedNames[k]) continue;
          visitedNames[k] = true;
          var d = Object.getOwnPropertyDescriptor(cur, k);
          if (!d) continue;
          if (d.enumerable && (!("value" in d) || (d.value !== null && (typeof d.value === "object" || typeof d.value === "function" || typeof d.value === "symbol")))) {
            curCloneSafe = false;
          }
          if (typeof THROW_TYPE_ERROR === "function" && !("value" in d) && d.get === THROW_TYPE_ERROR) continue;
          var val;
          if ("value" in d) val = d.value;
          else if (typeof d.get === "function") {
            try { val = d.get.call(node); }
            catch (e) {
              var eName = "", eMsg = "";
              try {
                if (e && typeof e === "object") {
                  eName = e.name;
                  eMsg = String(e.message || "");
                }
              } catch (_e2) {}
              if (eName === "TypeError") {
                if (typeof node === "function" && (k === "arguments" || k === "caller" || k === "callee")) continue;
                if (k === "size" && /incompatible receiver/.test(eMsg)) continue;
              }
              throw new Error("E_EX_POST_CONTROL: " + fnName + " refuses throwing getter " + k);
            }
          } else continue;
          var childSnap = scan(val, false);
          if (snap) snap[k] = childSnap;
          else if (arrSnap) {
            var idx = Number(k);
            if (Number.isInteger(idx) && idx >= 0 && idx < arrLen && String(idx) === k) arrSnap[idx] = childSnap;
          }
        }
        if (curCloneSafe && cloneFn) {
          try { cloneFn(cur); }
          catch (e) { throw new Error("E_EX_POST_CONTROL: " + fnName + " refuses opaque Proxy in prototype chain"); }
        }
        try { cur = Object.getPrototypeOf(cur); }
        catch (e) { throw new Error("E_EX_POST_CONTROL: " + fnName + " refuses throwing getPrototypeOf"); }
      }
      if (arrSnap && arrSnap.length < arrLen) arrSnap.length = arrLen;
      return snap || arrSnap || node;
    }
    return scan(obj, true);
  }

  var corePromise = null;
  function loadWasmCore() {
    if (corePromise) return corePromise;
    if (typeof BigInt !== "function" || typeof WebAssembly !== "object") {
      return Promise.reject(new Error(S.mt("wasmUnavailable", "WebAssembly/BigInt unavailable in this browser")));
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
          if (ex.abi_version() !== BigInt(3)) throw new Error("ABI != 3");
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
            [204, "reopenSealed", false], [208, "clocksMissing", true], [212, "basinUnverified", true],
            [220, "metisFirewallBreached", true], [224, "commitmentUnbonded", true]
          ];
          var REC_I64 = [[8, "l"], [16, "u"], [24, "c"], [32, "b"], [40, "r"], [48, "tts"], [56, "ttrEff"], [64, "nEff"], [72, "defect"], [104, "acceptThreshold"], [112, "bandWidth"], [176, "budget"], [184, "elapsed"]];
          function writeRec(at, st) {
            if (!st || typeof st !== "object" || !Array.isArray(st.guard) || st.guard.length !== 7) {
              throw new Error("Invalid StateRec");
            }
            var v = refresh(), k;
            for (k = 0; k < REC_I32.length; k++) v.setInt32(at + REC_I32[k][0], toI32(st[REC_I32[k][1]]), true);
            for (k = 0; k < REC_B32.length; k++) v.setInt32(at + REC_B32[k][0], toFlagI32(st[REC_B32[k][1]], REC_B32[k][2]), true);
            v.setInt32(at + 216, st.initiative === undefined ? 0 : toI32(st.initiative), true);
            for (k = 0; k < REC_I64.length; k++) v.setBigInt64(at + REC_I64[k][0], toI64(st[REC_I64[k][1]]), true);
            for (k = 0; k < 7; k++) v.setBigInt64(at + 120 + k * 8, toI64(st.guard[k]), true);
            for (var p = 228; p < 256; p += 4) v.setUint32(at + p, 0, true);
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
              var safeSt = assertControlInput(st, "evalState");
              var at = ensure(1);
              writeRec(at, safeSt);
              var rTag = ex.step(at, at + 256);
              var aTag = ex.accept(at, at + 320);
              var v = refresh();
              var p0 = "—", p1 = 0, prop = 0, site = 0, margin = "—", reason = 0;
              if (rTag >= 0) {
                var rTailBad = rTag > 5 || v.getInt32(at + 268, true) !== 0;
                for (var rp = 272; !rTailBad && rp < 320; rp += 4) {
                  if (v.getUint32(at + rp, true) !== 0) rTailBad = true;
                }
                if (rTailBad) {
                  rTag = -101;
                } else {
                  p0 = v.getBigInt64(at + 256, true).toString();
                  p1 = v.getInt32(at + 264, true);
                  if ((rTag === 2 && (p1 < 0 || p1 > 1)) ||
                      (rTag === 3 && (p1 < 1 || p1 > 7)) ||
                      (rTag === 4 && (p1 < 0 || p1 > 4))) {
                    rTag = -14; p0 = "—"; p1 = 0;
                  }
                }
              }
              if (aTag >= 0) {
                var vTailBad = aTag > 3;
                for (var vp = 348; !vTailBad && vp < 384; vp += 4) {
                  if (v.getUint32(at + vp, true) !== 0) vTailBad = true;
                }
                if (vTailBad) {
                  aTag = -101;
                } else {
                  prop = v.getInt32(at + 320, true);
                  site = v.getInt32(at + 324, true);
                  margin = v.getBigInt64(at + 328, true).toString();
                  reason = v.getInt32(at + 344, true);
                  if ((aTag === 3 && (reason < 1 || reason > 5)) ||
                      (aTag !== 3 && reason !== 0)) {
                    aTag = -14; prop = 0; site = 0; margin = "—"; reason = 0;
                  }
                }
              }
              return {
                rTag: rTag, regime: rTag >= 0 ? (REGIMES[rTag] || ("Tag " + rTag)) : ("Err " + rTag),
                payload0: p0,
                payload1: p1,
                aTag: aTag, verdict: aTag >= 0 ? (VERDICTS[aTag] || ("Tag " + aTag)) : ("Err " + aTag),
                prop: prop,
                site: site,
                margin: margin,
                reason: reason
              };
            },
            stepBilateral: function (recA, recB, coupling) {
              var safeA = assertControlInput(recA, "stepBilateral");
              var safeB = assertControlInput(recB, "stepBilateral");
              var safeC = assertControlInput(coupling, "stepBilateral");
              var cKeys = ["tauLoopA", "tauLoopB", "tauDwellA", "basinTolB", "basinLoadB", "spilloverAToB"];
              var cVals = [];
              for (var ci = 0; ci < cKeys.length; ci++) cVals.push(toI64(safeC[cKeys[ci]]));
              var at = ensure(2), aPtr = at, bPtr = at + 256, cPtr = at + 512, oPtr = at + 560;
              writeRec(aPtr, safeA);
              writeRec(bPtr, safeB);
              var v = refresh();
              for (ci = 0; ci < 6; ci++) v.setBigInt64(cPtr + ci * 8, cVals[ci], true);
              var tag = ex.step_bilateral(aPtr, bPtr, cPtr, oPtr);
              v = refresh();
              if (tag < 0) return { err: tag };
              var regimeATag = v.getInt32(oPtr, true), regimeBTag = v.getInt32(oPtr + 4, true);
              var basinBMargin = v.getBigInt64(oPtr + 136, true);
              var tempoAdv = v.getInt32(oPtr + 144, true), basinBreach = v.getInt32(oPtr + 148, true), chattering = v.getInt32(oPtr + 152, true);
              if (v.getUint32(oPtr + 156, true) !== 0 || (tempoAdv !== 0 && tempoAdv !== 1) || (basinBreach !== 0 && basinBreach !== 1) || (chattering !== 0 && chattering !== 1)) return { err: -14 };
              if (regimeATag !== tag || regimeATag < 0 || regimeATag > 5 || regimeBTag < 0 || regimeBTag > 5) return { err: -101 };
              if (basinBMargin < 0n || basinBMargin > 1000000n) return { err: -102 };
              function readReg(rt, off) {
                if (v.getInt32(off + 12, true) !== 0) return null;
                for (var rp = 16; rp < 64; rp += 4) if (v.getUint32(off + rp, true) !== 0) return null;
                return { tag: rt, name: REGIMES[rt], payload0: v.getBigInt64(off, true).toString(), payload1: v.getInt32(off + 8, true) };
              }
              var regA = readReg(regimeATag, oPtr + 8), regB = readReg(regimeBTag, oPtr + 72);
              if (!regA || !regB) return { err: -14 };
              return { tag: tag, regimeA: regA, regimeB: regB, basinBMargin: basinBMargin.toString(), tempoAdvantageA: tempoAdv === 1, basinBBreached: basinBreach === 1, chatteringA: chattering === 1 };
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
              var diagOut = {
                bindingAxis: AXES[rawAxis] || String(rawAxis),
                bindingAxes: Object.freeze(bindingAxes),
                absorbed: absFlag,
                sEpi: sEpi.toString(), sVital: sVital.toString(),
                sGov: sGov.toString(), ruinStep: v.getBigInt64(out + 32, true).toString(),
                terminalReserve: v.getBigInt64(out + 40, true).toString(), thetaBasin: v.getBigInt64(out + 48, true).toString()
              };
              Object.defineProperty(diagOut, EX_POST_BRAND, {
                value: true,
                enumerable: false,
                writable: false,
                configurable: false
              });
              EX_POST_DIAGNOSES.add(diagOut);
              return Object.freeze(diagOut);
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
    var presetRow = S.makeEl("div", "stoch-quote-seg-row stoch-seg-scroll"), presetBtns = {};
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
      ["basinUnverified", "basin_unverified", S.mt("wasmFlagBasin", "T7 · Unverified basin")],
      ["metisFirewallBreached", "metis_firewall_breached", S.mt("wasmFlagMetis", "T3 · Firewall breached")],
      ["commitmentUnbonded", "commitment_unbonded", S.mt("wasmFlagCommit", "T7 · Unbonded commitment")]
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

    var initWrap = S.makeEl("label", "stoch-wasm-field");
    initWrap.appendChild(S.makeEl("span", null, null, S.mt("wasmInitiativeLbl", "Initiative (0..=4)")));
    var initSel = S.makeEl("select", null, { title: "initiative", "aria-label": S.mt("wasmInitiativeAria", "Initiative posture") });
    [
      ["0", S.mt("wasmInit0", "0 · None")],
      ["1", S.mt("wasmInit1", "1 · ReversibleProbe")],
      ["2", S.mt("wasmInit2", "2 · TempoManeuver")],
      ["3", S.mt("wasmInit3", "3 · MetisIsolation")],
      ["4", S.mt("wasmInit4", "4 · CredibleCommitment")]
    ].forEach(function (opt) {
      initSel.appendChild(S.makeEl("option", null, { value: opt[0] }, opt[1]));
    });
    initSel.value = String(curState.initiative || 0);
    initSel.addEventListener("change", function () {
      curState.initiative = parseInt(initSel.value, 10) || 0;
      activePreset = ""; syncPresetBtns();
      runProbe();
    });
    initWrap.appendChild(initSel);
    flagsRow.appendChild(initWrap);

    var ctrlDisc = S.makeEl("details", "stoch-disclosure");
    ctrlDisc.appendChild(S.makeEl("summary", null, null, S.mt("wasmControlsToggle", "Fine-tune guard sites (T1–T7), flags & initiative")));
    var ctrlBody = S.makeEl("div", "stoch-disclosure-body");
    ctrlBody.appendChild(flagsRow); ctrlBody.appendChild(grid);
    ctrlDisc.appendChild(ctrlBody);

    pProbe.appendChild(presetRow); pProbe.appendChild(outBox); pProbe.appendChild(ctrlDisc);

    var tblWrap = S.makeEl("div", "stoch-wasm-table-wrap");
    var tbl = S.makeEl("table", "stoch-wasm-table");
    var thead = S.makeEl("thead"), thr = S.makeEl("tr");
    [S.mt("wasmThBytes", "Bytes"), S.mt("wasmThField", "Field"), S.mt("wasmThRole", "Role")].forEach(function (h) { thr.appendChild(S.makeEl("th", null, null, h)); });
    thead.appendChild(thr); tbl.appendChild(thead);
    var tbody = S.makeEl("tbody");
    var WIRE_ROLE_KEYS = ["wasmWireRole0", "wasmWireRole1", "wasmWireRole2", "wasmWireRole3", "wasmWireRole4", "wasmWireRole5", "wasmWireRole6", "wasmWireRole7", "wasmWireRole8", "wasmWireRole9"];
    var REG_KEYS = ["wasmReg0", "wasmReg1", "wasmReg2", "wasmReg3", "wasmReg4", "wasmReg5"];
    var VERD_KEYS = ["wasmVerd0", "wasmVerd1", "wasmVerd2", "wasmVerd3"];
    var REAS_KEYS = [null, "wasmReas1", "wasmReas2", "wasmReas3", "wasmReas4", "wasmReas5"];
    var AXIS_KEYS = ["wasmAxis0", "wasmAxis1", "wasmAxis2", "wasmAxis3"];
    WIRE_FIELDS.forEach(function (wf, wfIdx) {
      var tr = S.makeEl("tr");
      wf.forEach(function (c, cIdx) {
        var txt = c;
        if (cIdx === 2) {
          txt = wfIdx === WIRE_FIELDS.length - 1
            ? S.mt("wasmWireAbsent", "ARCHITECTURALLY ABSENT — ContingencyTape::new(0) in accept()")
            : (WIRE_ROLE_KEYS[wfIdx] ? S.mt(WIRE_ROLE_KEYS[wfIdx], c) : c);
        }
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
    function dispRegime(tag, raw) { return tag >= 0 && tag <= 5 ? S.mt(REG_KEYS[tag], REGIMES[tag]) : raw; }
    function dispVerdict(tag, raw) { return tag >= 0 && tag <= 3 ? S.mt(VERD_KEYS[tag], VERDICTS[tag]) : raw; }
    function dispReason(idx) { return idx >= 1 && idx <= 5 ? S.mt(REAS_KEYS[idx], REASONS[idx]) : (REASONS[idx] || idx); }
    function dispAxis(raw) {
      var idx = AXES.indexOf(raw);
      return idx >= 0 ? S.mt(AXIS_KEYS[idx], raw) : raw;
    }
    function runProbe() {
      if (!coreRef) return;
      var res = coreRef.evalState(curState);
      outBox.innerHTML = "";
      outBox.setAttribute("data-verdict", res.verdict.toLowerCase());
      var vLbl = dispVerdict(res.aTag, res.verdict), rLbl = dispRegime(res.rTag, res.regime);
      var vRow = S.makeEl("div", "stoch-wasm-verdict-row");
      vRow.appendChild(S.makeEl("span", "stoch-comp-badge " + verdictBadgeCls(res.verdict), null, "accept(): " + vLbl + " (#" + res.aTag + ")"));
      vRow.appendChild(S.makeEl("span", "stoch-comp-badge", null, "step(): " + rLbl));
      var mGrid = S.makeEl("div", "stoch-wasm-metrics");
      mGrid.appendChild(makeMetricTile(S.mt("wasmMetricVerdict", "accept() verdict"), vLbl + " (tag=" + res.aTag + ")"));
      mGrid.appendChild(makeMetricTile(S.mt("wasmMetricReason", "Reason"), dispReason(res.reason)));
      mGrid.appendChild(makeMetricTile(S.mt("wasmMetricSite", "Site"), res.site === 0 ? "0" : ("T" + res.site)));
      mGrid.appendChild(makeMetricTile(S.mt("wasmMetricMargin", "Margin"), res.margin));
      mGrid.appendChild(makeMetricTile(S.mt("wasmMetricRegime", "step() regime"), rLbl));
      mGrid.appendChild(makeMetricTile(S.mt("wasmMetricPayload", "Payload"), res.payload0));
      outBox.appendChild(vRow);
      outBox.appendChild(mGrid);
    }
    function refreshProbe() {
      syncPresetBtns();
      guardInputs.forEach(function (inp, i) { inp.value = String(curState.guard[i]); });
      flagBtns.forEach(function (fb) { fb[1].setAttribute("aria-pressed", curState[fb[0]] ? "true" : "false"); });
      initSel.value = String(curState.initiative || 0);
      runProbe();
    }
    function renderFold() {
      foldList.innerHTML = "";
      triples.forEach(function (tr, idx) {
        var r = S.makeEl("div", "stoch-bm-item stoch-comp-row");
        var txt = S.mt("wasmStepLbl", "Step") + " " + idx + ": E=" + tr.e + " V=" + tr.v + " G=" + tr.g + " Θ=" + tr.theta + (tr.absorbed ? " " + S.mt("wasmAbsorbedTag", "[ABSORBED]") : "") + " " + S.mt("wasmReserveLbl", "reserve=") + tr.reserve;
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
        mGrid.appendChild(makeMetricTile(S.mt("wasmMetricBinding", "Binding axis"), dispAxis(d.bindingAxis)));
        mGrid.appendChild(makeMetricTile("S_epi", d.sEpi));
        mGrid.appendChild(makeMetricTile("S_vital", d.sVital));
        mGrid.appendChild(makeMetricTile("S_gov", d.sGov));
        mGrid.appendChild(makeMetricTile("Θ_basin", d.thetaBasin));
        mGrid.appendChild(makeMetricTile(S.mt("wasmMetricAbsorbed", "Absorbed"), d.absorbed ? S.mt("wgYes", "yes") : S.mt("wgNo", "no")));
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
