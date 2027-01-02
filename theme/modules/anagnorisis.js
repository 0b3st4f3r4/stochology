(function () {
  "use strict";
  var S = window.__stochShell;
  if (!S) return;

  var VAULT_KEY = "stoch-autopsies-v1";
  var DOOR_KEY = "stoch-active-door-v1";
  var SHARE_PREFIX = "STOCH1:";
  var SHARE_MAX_LEN = 32 * 1024;
  var CSV_MAX_BYTES = 128 * 1024;
  var CSV_MAX_ROWS = 256;

  var SITES = ["T1", "T2", "T3", "T4", "T5", "T6", "T7"];
  var FALSIFIERS = ["F1", "F2", "F3", "F4", "F5"];
  var REFUSALS = ["R1", "R2", "R3", "CARE", "FPIC"];
  var ROOMS = ["S1", "S2", "S3", "S4", "S5", "S6", "S7"];

  var REFUSAL_SET = Object.assign(Object.create(null), { R1: 1, R2: 1, R3: 1, CARE: 1, FPIC: 1, "CARE/FPIC": 1 });
  var SHA256_RE = /^[0-9a-f]{64}$/i;
  function isRoom(r) { return r === "" || r === "general" || ROOMS.indexOf(r) !== -1; }

  var CSV_STARTERS = [
    {
      id: "offload",
      label: "Pattern: Cross-Perimeter Offloading",
      csv: "step,label,s_epi,s_vital,s_gov,theta_basin,absorbed,reserve\n0,baseline,0.78,0.72,0.80,0.74,0,120\n1,perimeter_shift,0.76,0.71,0.79,0.42,0,115\n2,externalized,0.75,0.70,0.78,0.14,0,110\n"
    },
    {
      id: "missing",
      label: "Pattern: Missing-Axis Poisoning",
      csv: "step,label,s_epi,s_vital,s_gov,theta_basin,absorbed,reserve\n0,nominal,0.68,0.62,0.74,0.60,0,90\n1,audit_blind,0.65,0.60,NA,0.58,0,85\n2,unverified,0.64,0.59,-1,0.55,0,80\n"
    },
    {
      id: "ruin",
      label: "Pattern: Pre-Absorption Ruin Horizon",
      csv: "step,label,s_epi,s_vital,s_gov,theta_basin,absorbed,reserve\n0,buffer_ok,0.70,0.45,0.72,0.50,0,80\n1,drawdown,0.68,0.18,0.70,0.32,0,22\n2,ruin_hit,0.66,NA,0.69,0.10,1,0\n"
    }
  ];

  function hasUnsafeProtoKey(obj) {
    if (!obj || typeof obj !== "object") return false;
    return Object.prototype.hasOwnProperty.call(obj, "__proto__") ||
      Object.prototype.hasOwnProperty.call(obj, "constructor") ||
      Object.prototype.hasOwnProperty.call(obj, "prototype");
  }

  function readVault() {
    var v = S.readJson(VAULT_KEY, []);
    return Array.isArray(v) ? v : [];
  }

  function writeVault(v) {
    S.writeJson(VAULT_KEY, (Array.isArray(v) ? v : []).slice(0, 200));
  }

  function sha256Hex(str) {
    if (window.crypto && window.crypto.subtle) {
      return window.crypto.subtle.digest("SHA-256", new TextEncoder().encode(String(str))).then(S.bytesToHex);
    }
    return Promise.resolve(null);
  }

  function canonicalPayload(rec) {
    if (!rec || rec.schema !== "stoch-capsule-v1") {
      return JSON.stringify({
        title: rec && rec.title || "",
        p1: rec && rec.p1 || "",
        p2: rec && rec.p2 || "",
        p3: rec && rec.p3 || "",
        sites: rec && Array.isArray(rec.sites) ? rec.sites : [],
        sealedAt: rec && rec.sealedAt || ""
      });
    }
    return JSON.stringify({
      schema: "stoch-capsule-v1",
      id: rec.id || "",
      room: rec.room || "general",
      caseId: rec.caseId || "",
      alias: rec.alias || "",
      title: rec.title || "",
      p1: rec.p1 || "",
      p2: rec.p2 || "",
      p3: rec.p3 || "",
      sites: Array.isArray(rec.sites) ? rec.sites.slice() : [],
      falsifiers: Array.isArray(rec.falsifiers) ? rec.falsifiers.slice() : [],
      refusals: Array.isArray(rec.refusals) ? rec.refusals.slice() : [],
      indicatorFold: rec.indicatorFold || null,
      sealedAt: rec.sealedAt || ""
    });
  }

  function sanitizeFoldSnapshot(raw) {
    if (raw === null) return null;
    if (!raw || typeof raw !== "object" || Array.isArray(raw) || hasUnsafeProtoKey(raw)) return undefined;
    var csvSha = raw.csvSha256 === undefined ? "" : raw.csvSha256;
    if (typeof csvSha !== "string" || (csvSha !== "" && !SHA256_RE.test(csvSha))) return undefined;
    if (!Number.isSafeInteger(raw.steps) || raw.steps < 0 || raw.steps > CSV_MAX_ROWS) return undefined;
    if (typeof raw.bindingAxis !== "string" || raw.bindingAxis.length > 64) return undefined;
    if (typeof raw.absorbed !== "boolean") return undefined;
    var out = { csvSha256: csvSha.toLowerCase(), steps: raw.steps, bindingAxis: raw.bindingAxis, absorbed: raw.absorbed };
    var keys = ["sEpi", "sVital", "sGov", "thetaBasin", "ruinStep", "terminalReserve"];
    for (var i = 0; i < keys.length; i++) {
      var k = keys[i], v = raw[k];
      if (typeof v === "number") {
        if (!Number.isSafeInteger(v)) return undefined;
        out[k] = String(v);
      } else if (typeof v === "string" && /^-?\d{1,20}$/.test(v)) {
        out[k] = v;
      } else {
        return undefined;
      }
    }
    return out;
  }

  function sanitizeCapsule(raw) {
    if (!raw || typeof raw !== "object" || Array.isArray(raw) || hasUnsafeProtoKey(raw)) return null;
    if (typeof raw.id !== "string" || !raw.id || raw.id.length > 128) return null;
    if (raw.schema === "stoch-commit-v1") {
      if (typeof raw.sha256 !== "string" || !SHA256_RE.test(raw.sha256)) return null;
      if (raw.room !== undefined && (typeof raw.room !== "string" || !isRoom(raw.room))) return null;
      if (raw.caseId !== undefined && (typeof raw.caseId !== "string" || raw.caseId.length > 128)) return null;
      if (raw.alias !== undefined && (typeof raw.alias !== "string" || raw.alias.length > 128)) return null;
      if (raw.sealedAt !== undefined && (typeof raw.sealedAt !== "string" || raw.sealedAt.length > 64)) return null;
      return {
        schema: "stoch-commit-v1",
        id: raw.id,
        room: raw.room || "general",
        caseId: raw.caseId || "",
        alias: raw.alias || "",
        sealedAt: raw.sealedAt || "",
        sha256: raw.sha256.toLowerCase()
      };
    }
    if (raw.schema !== undefined && raw.schema !== "stoch-capsule-v1") return null;
    if (typeof raw.title !== "string" || !raw.title || raw.title.length > 300) return null;
    if (!Array.isArray(raw.sites) || raw.sites.length > 16 || !raw.sites.every(function (s) { return typeof s === "string" && SITES.indexOf(s) !== -1; })) return null;
    if (typeof raw.sha256 !== "string" || (raw.sha256 !== "" && !SHA256_RE.test(raw.sha256))) return null;
    for (var pi = 0; pi < 3; pi++) {
      var pk = "p" + (pi + 1);
      if (raw[pk] !== undefined && (typeof raw[pk] !== "string" || raw[pk].length > 4000)) return null;
    }
    if (raw.sealedAt !== undefined && (typeof raw.sealedAt !== "string" || raw.sealedAt.length > 64)) return null;
    var reopenings = [];
    if (raw.reopenings !== undefined) {
      if (!Array.isArray(raw.reopenings) || raw.reopenings.length > 64) return null;
      for (var ri = 0; ri < raw.reopenings.length; ri++) {
        var rp = raw.reopenings[ri];
        if (!rp || typeof rp !== "object" || Array.isArray(rp) || hasUnsafeProtoKey(rp) || typeof rp.at !== "string" || rp.at.length > 64 || typeof rp.note !== "string" || rp.note.length > 2000) return null;
        if (rp.sha256 !== undefined && (typeof rp.sha256 !== "string" || (rp.sha256 !== "" && !SHA256_RE.test(rp.sha256)))) return null;
        var rOut = { at: rp.at, note: rp.note };
        if (rp.sha256 !== undefined) rOut.sha256 = rp.sha256.toLowerCase();
        reopenings.push(rOut);
      }
    }
    if (raw.schema === "stoch-capsule-v1") {
      if (raw.room !== undefined && (typeof raw.room !== "string" || !isRoom(raw.room))) return null;
      if (raw.caseId !== undefined && (typeof raw.caseId !== "string" || raw.caseId.length > 128)) return null;
      if (raw.alias !== undefined && (typeof raw.alias !== "string" || raw.alias.length > 128)) return null;
      if (raw.falsifiers !== undefined && (!Array.isArray(raw.falsifiers) || raw.falsifiers.length > 10 || !raw.falsifiers.every(function (f) { return typeof f === "string" && FALSIFIERS.indexOf(f) !== -1; }))) return null;
      if (raw.refusals !== undefined && (!Array.isArray(raw.refusals) || raw.refusals.length > 10 || !raw.refusals.every(function (r) { return typeof r === "string" && !!REFUSAL_SET[r]; }))) return null;
      var fold = null;
      if (raw.indicatorFold !== undefined) {
        fold = sanitizeFoldSnapshot(raw.indicatorFold);
        if (fold === undefined) return null;
      }
      return {
        schema: "stoch-capsule-v1",
        id: raw.id,
        room: raw.room || "general",
        caseId: raw.caseId || "",
        alias: raw.alias || "",
        title: raw.title,
        p1: raw.p1 || "",
        p2: raw.p2 || "",
        p3: raw.p3 || "",
        sites: raw.sites.slice(),
        falsifiers: raw.falsifiers ? raw.falsifiers.slice() : [],
        refusals: raw.refusals ? raw.refusals.slice() : [],
        indicatorFold: fold,
        sealedAt: raw.sealedAt || "",
        sha256: raw.sha256.toLowerCase(),
        reopenings: reopenings
      };
    }
    if (raw.anchors !== undefined && (!Array.isArray(raw.anchors) || raw.anchors.length > 32 || !raw.anchors.every(function (a) { return typeof a === "string" && a.length <= 64; }))) return null;
    var leg = {
      id: raw.id,
      title: raw.title,
      p1: raw.p1 || "",
      p2: raw.p2 || "",
      p3: raw.p3 || "",
      sites: raw.sites.slice(),
      sealedAt: raw.sealedAt || "",
      sha256: raw.sha256.toLowerCase(),
      reopenings: reopenings
    };
    if (raw.anchors !== undefined) leg.anchors = raw.anchors.slice();
    return leg;
  }

  function encodeShareCode(obj) {
    var clean = sanitizeCapsule(obj);
    if (!clean) return null;
    var bytes = new TextEncoder().encode(JSON.stringify(clean)), bin = "";
    for (var i = 0; i < bytes.length; i++) bin += String.fromCharCode(bytes[i]);
    var code = SHARE_PREFIX + btoa(bin).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
    return code.length <= SHARE_MAX_LEN ? code : null;
  }

  function decodeShareCode(str) {
    if (typeof str !== "string") return null;
    var s = str.trim();
    if (!s || s.length > SHARE_MAX_LEN || s.indexOf(SHARE_PREFIX) !== 0) return null;
    var p = s.slice(SHARE_PREFIX.length);
    if (!/^[A-Za-z0-9\-_]+$/.test(p) || p.length % 4 === 1) return null;
    try {
      var bin = atob(p.replace(/-/g, "+").replace(/_/g, "/") + "===".slice((p.length + 3) % 4));
      var bytes = new Uint8Array(bin.length);
      for (var i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
      return sanitizeCapsule(JSON.parse(new TextDecoder("utf-8", { fatal: true }).decode(bytes)));
    } catch (e) {
      return null;
    }
  }

  function splitDelimitedLine(line, sep) {
    if (sep === "\t") return line.split("\t");
    var cells = [], cur = "", inQ = false;
    for (var i = 0; i < line.length; i++) {
      var ch = line[i];
      if (inQ) {
        if (ch === '"' && line[i + 1] === '"') { cur += '"'; i++; }
        else if (ch === '"') inQ = false;
        else cur += ch;
      } else {
        if (ch === '"') inQ = true;
        else if (ch === ",") { cells.push(cur); cur = ""; }
        else cur += ch;
      }
    }
    if (inQ) return null;
    cells.push(cur);
    return cells;
  }

  function csvEscape(val) {
    var s = String(val === undefined || val === null ? "" : val);
    return /[",\n\r]/.test(s) ? '"' + s.replace(/"/g, '""') + '"' : s;
  }

  function mergeCompanionOverlay(base, overlay) {
    if (!base || !overlay || typeof overlay !== "object" || Array.isArray(overlay) || hasUnsafeProtoKey(overlay)) return base;
    var out = Object.assign({}, base);
    if (typeof overlay.brakeNote === "string" && overlay.brakeNote.trim()) out.brakeNote = overlay.brakeNote;
    ["falsifiers", "refusals", "brakes"].forEach(function (ck) {
      if (!Array.isArray(base[ck]) || !overlay[ck] || typeof overlay[ck] !== "object" || Array.isArray(overlay[ck]) || hasUnsafeProtoKey(overlay[ck])) return;
      out[ck] = base[ck].map(function (item) {
        var ov = item && Object.prototype.hasOwnProperty.call(overlay[ck], item.id) ? overlay[ck][item.id] : null;
        if (!ov || typeof ov !== "object" || Array.isArray(ov) || hasUnsafeProtoKey(ov)) return item;
        var ni = Object.assign({}, item);
        if (typeof ov.name === "string" && ov.name.trim()) ni.name = ov.name;
        if (typeof ov.summary === "string" && ov.summary.trim()) ni.summary = ov.summary;
        return ni;
      });
    });
    if (Array.isArray(base.rooms) && overlay.rooms && typeof overlay.rooms === "object" && !Array.isArray(overlay.rooms)) {
      out.rooms = base.rooms.map(function (rm) {
        var ovR = rm && !hasUnsafeProtoKey(overlay.rooms) && Object.prototype.hasOwnProperty.call(overlay.rooms, rm.room) ? overlay.rooms[rm.room] : null;
        if (!ovR || typeof ovR !== "object" || Array.isArray(ovR) || hasUnsafeProtoKey(ovR)) return rm;
        var nr = Object.assign({}, rm);
        ["title", "caseTitle", "indicatorTrap"].forEach(function (fk) {
          if (typeof ovR[fk] === "string" && ovR[fk].trim()) nr[fk] = ovR[fk];
        });
        if (ovR.prompts && typeof ovR.prompts === "object" && !Array.isArray(ovR.prompts) && !hasUnsafeProtoKey(ovR.prompts)) {
          var np = Object.assign({}, rm.prompts);
          ["p1", "p2", "p3", "collective"].forEach(function (pk) {
            if (typeof ovR.prompts[pk] === "string" && ovR.prompts[pk].trim()) np[pk] = ovR.prompts[pk];
          });
          nr.prompts = np;
        }
        if (Array.isArray(ovR.chapters) && ovR.chapters.length) nr.chapters = ovR.chapters;
        if (Array.isArray(ovR.evidence) && ovR.evidence.length) nr.evidence = ovR.evidence;
        return nr;
      });
    }
    return out;
  }

  function parseIndicatorCsv(text) {
    if (typeof text !== "string") return { ok: false, error: S.mt("csvErrText", "CSV input must be text.") };
    var byteLen = new TextEncoder().encode(text.slice(0, CSV_MAX_BYTES + 1)).length;
    if (text.length > CSV_MAX_BYTES || byteLen > CSV_MAX_BYTES) {
      return { ok: false, error: S.mt("csvErrSize", "Input exceeds 128 KiB limit.") };
    }
    var src = text.charCodeAt(0) === 0xfeff ? text.slice(1) : text;
    var rawLines = src.split(/\r?\n/);
    var nonEmpty = [];
    for (var li = 0; li < rawLines.length; li++) {
      if (rawLines[li].trim()) nonEmpty.push({ lineNo: li + 1, raw: rawLines[li] });
    }
    if (nonEmpty.length < 2) return { ok: false, error: S.mt("csvErrMinRows", "Need header and at least 1 data row.") };
    if (nonEmpty.length - 1 > CSV_MAX_ROWS) return { ok: false, error: S.mt("csvErrMaxRows", "Exceeds max 256 data rows.") };

    var sep = nonEmpty[0].raw.indexOf("\t") !== -1 ? "\t" : ",";
    var hdrCells = splitDelimitedLine(nonEmpty[0].raw, sep);
    if (!hdrCells) return { ok: false, error: S.mt("csvErrHdrQuotes", "Malformed header quotes: {v}", nonEmpty[0].lineNo) };
    var colIdx = Object.create(null);
    for (var hi = 0; hi < hdrCells.length; hi++) {
      var cname = hdrCells[hi].trim().toLowerCase();
      if (cname && colIdx[cname] === undefined) colIdx[cname] = hi;
    }
    var reqCols = ["s_epi", "s_vital", "s_gov", "theta_basin"];
    for (var rc = 0; rc < reqCols.length; rc++) {
      if (colIdx[reqCols[rc]] === undefined) return { ok: false, error: S.mt("csvErrMissingCol", "Missing required column: {v}", reqCols[rc]) };
    }

    function parseMargin(tok, lineNo, colName) {
      var t = String(tok === undefined ? "" : tok).trim();
      var tl = t.toLowerCase();
      if (tl === "" || tl === "na" || tl === "n/a" || tl === "null" || tl === "-1") return { ok: true, val: -1 };
      if (!/^[+-]?(?:\d+\.?\d*|\.\d+)(?:e[+-]?\d+)?$/i.test(t)) {
        return { ok: false, error: S.mt("csvErrNonNum", "Non-numeric value: {v}", lineNo + " " + colName + " (" + t + ")") };
      }
      var num = Number(t);
      if (!Number.isFinite(num)) return { ok: false, error: S.mt("csvErrNonFinite", "Non-finite value: {v}", lineNo + " " + colName) };
      if (t.indexOf(".") === -1 && !/e/i.test(t) && Number.isInteger(num) && num >= 0 && num <= 1000000) {
        return { ok: true, val: num };
      }
      if (num >= 0 && num <= 1) return { ok: true, val: Math.round(num * 1000000) };
      return { ok: false, error: S.mt("csvErrRange", "Out-of-range value: {v}", lineNo + " " + colName + " (" + t + ")") };
    }

    var rows = [], triples = [], normLines = ["step,label,s_epi,s_vital,s_gov,theta_basin,absorbed,reserve"];
    for (var ri = 1; ri < nonEmpty.length; ri++) {
      var ln = nonEmpty[ri].lineNo;
      var parts = splitDelimitedLine(nonEmpty[ri].raw, sep);
      if (!parts) return { ok: false, error: S.mt("csvErrUnclosedQuotes", "Unclosed quotes: {v}", ln) };
      function cell(name) { var idx = colIdx[name]; return idx !== undefined && idx < parts.length ? parts[idx] : ""; }
      var pe = parseMargin(cell("s_epi"), ln, "s_epi"); if (!pe.ok) return pe;
      var pv = parseMargin(cell("s_vital"), ln, "s_vital"); if (!pv.ok) return pv;
      var pg = parseMargin(cell("s_gov"), ln, "s_gov"); if (!pg.ok) return pg;
      var pt = parseMargin(cell("theta_basin"), ln, "theta_basin"); if (!pt.ok) return pt;

      var absTok = String(cell("absorbed")).trim().toLowerCase();
      var absorbed = (absTok === "" || absTok === "0" || absTok === "false" || absTok === "no") ? 0
        : (absTok === "1" || absTok === "true" || absTok === "yes") ? 1 : -1;
      if (absorbed === -1) return { ok: false, error: S.mt("csvErrAbsorbed", "Invalid absorbed flag: {v}", ln + " (" + absTok + ")") };

      var resTok = String(cell("reserve")).trim(), resLow = resTok.toLowerCase(), reserve = 0;
      if (resTok !== "" && resLow !== "na" && resLow !== "n/a" && resLow !== "null") {
        if (!/^[+-]?\d+$/.test(resTok)) return { ok: false, error: S.mt("csvErrReserveInt", "Invalid integer reserve: {v}", ln + " (" + resTok + ")") };
        reserve = Number(resTok);
        if (!Number.isSafeInteger(reserve) || reserve < -2147483648 || reserve > 2147483647) {
          return { ok: false, error: S.mt("csvErrReserveRange", "Out-of-range reserve: {v}", ln + " (" + resTok + ")") };
        }
      }
      var stepTok = String(cell("step")).trim();
      var stepVal = stepTok === "" ? (ri - 1) : stepTok.slice(0, 32);
      var labelVal = String(cell("label")).trim().slice(0, 120);
      rows.push({ step: stepVal, label: labelVal, e: pe.val, v: pv.val, g: pg.val, theta: pt.val, absorbed: absorbed, reserve: reserve });
      triples.push({ e: pe.val, v: pv.val, g: pg.val, theta: pt.val, absorbed: absorbed, reserve: reserve });
      normLines.push([csvEscape(stepVal), csvEscape(labelVal), pe.val, pv.val, pg.val, pt.val, absorbed, reserve].join(","));
    }
    return { ok: true, rows: rows, triples: triples, normalizedCsv: normLines.join("\n") };
  }

  function analyzeCollectiveRoom(capsules) {
    var list = (Array.isArray(capsules) ? capsules : []).filter(function (c) {
      return c && typeof c === "object" && c.schema !== "stoch-commit-v1" && Array.isArray(c.sites);
    });
    var shared = [], contested = [], blindSpots = [];
    var falsifierCounts = Object.assign(Object.create(null), { F1: 0, F2: 0, F3: 0, F4: 0, F5: 0 });
    var shelterMap = Object.create(null);
    var labels = list.map(function (c, idx) {
      return (typeof c.alias === "string" && c.alias.trim()) ? c.alias.trim() : (S.mt("anagAnonPrefix", "Anonymous") + "-" + (idx + 1) + " (" + String(c.id || "").slice(0, 8) + ")");
    });

    for (var si = 0; si < SITES.length; si++) {
      var ts = SITES[si], present = [], absent = [];
      for (var ci = 0; ci < list.length; ci++) {
        if (list[ci].sites.indexOf(ts) !== -1) present.push(labels[ci]);
        else absent.push(labels[ci]);
      }
      if (present.length === 0) blindSpots.push(ts);
      else if (present.length === list.length) shared.push(ts);
      else contested.push({
        site: ts,
        present: present,
        absent: absent,
        minority: present.length <= absent.length ? present : absent
      });
    }

    for (var k = 0; k < list.length; k++) {
      var cap = list[k];
      if (Array.isArray(cap.falsifiers)) {
        for (var fi = 0; fi < cap.falsifiers.length; fi++) {
          var fc = cap.falsifiers[fi];
          if (FALSIFIERS.indexOf(fc) !== -1) falsifierCounts[fc]++;
        }
      }
      if (Array.isArray(cap.refusals)) {
        for (var rfi = 0; rfi < cap.refusals.length; rfi++) {
          var rc = cap.refusals[rfi];
          if (rc === "R1" || rc === "CARE" || rc === "FPIC" || rc === "CARE/FPIC") {
            if (!shelterMap[rc]) shelterMap[rc] = [];
            if (shelterMap[rc].indexOf(labels[k]) === -1) shelterMap[rc].push(labels[k]);
          }
        }
      }
    }
    var refusalAlerts = Object.keys(shelterMap).sort().map(function (code) {
      return { code: code, participants: shelterMap[code] };
    });
    return {
      count: list.length,
      shared: shared,
      contested: contested,
      blindSpots: blindSpots,
      falsifierCounts: falsifierCounts,
      refusalAlerts: refusalAlerts
    };
  }

  var CANON_BOOK_VI_ROOM = {
    39: "S6", 40: "S6", 41: "S1", 42: "S4", 43: "S4", 44: "S3",
    45: "S1", 46: "S2", 47: "S2", 48: "S5", 49: "S7", 50: "S7"
  };

  function resolveInitialRoom(explicitRoom) {
    if (typeof explicitRoom === "string" && /^S[1-7]$/i.test(explicitRoom)) return explicitRoom.toUpperCase();
    var pageFile = S.getCurrentPageFile() || "";
    var isLegacyQuotient = /-s[1-7]-r[1-5]-/i.test(pageFile);
    var n = S.getChapterNum();
    if (isLegacyQuotient && n >= 56 && n <= 90) return "S" + (Math.floor((n - 56) / 5) + 1);
    if (!isLegacyQuotient && CANON_BOOK_VI_ROOM[n]) return CANON_BOOK_VI_ROOM[n];
    try {
      var door = window.localStorage ? window.localStorage.getItem(DOOR_KEY) : null;
      var dm = door && door.match(/^d([1-7])$/i);
      if (dm) return "S" + dm[1];
    } catch (e) {}
    return "S1";
  }

  function buildRoomsTab(container, opts, actions) {
    container.innerHTML = "";
    var brakeP = S.makeEl("p", "stoch-comp-note", null, S.mt("anagBrakeBody", "Situated working rooms: zero numerical scores, zero answer keys, zero compliance rubrics. D_diag = (M_Leontief, Θ_basin) acts strictly ex post."));
    container.appendChild(brakeP);

    var curRoom = resolveInitialRoom(opts.room);
    var roomSeg = S.makeSegRow({
      cls: "stoch-quote-seg-row stoch-seg-scroll",
      items: ROOMS.map(function (r) { return [r, r]; }),
      activeId: curRoom,
      onSelect: function (rId) { curRoom = rId; renderRoom(); }
    });
    container.appendChild(roomSeg.el);

    var stage = S.makeEl("div", "stoch-bm-list");
    stage.textContent = S.mt("anagLoadingComp", "Loading companion.json...");
    container.appendChild(stage);

    var compData = null;
    function renderRoom() {
      stage.innerHTML = "";
      if (!compData || !Array.isArray(compData.rooms)) return;
      var rm = compData.rooms.filter(function (x) { return x.room === curRoom; })[0] || compData.rooms[0];
      if (!rm) return;
      var stratumAttr = rm.room ? rm.room.toLowerCase() : "s1";

      var caseCard = S.makeEl("section", "stoch-comp-case", { "data-stratum": stratumAttr });
      caseCard.appendChild(S.makeEl("h3", null, null, rm.room + " · " + rm.anchor + " · " + rm.title));
      caseCard.appendChild(S.makeEl("p", null, null, S.mt("anagCaseLbl", "Case") + " [" + rm.caseId + "]: " + rm.caseTitle));
      caseCard.appendChild(S.makeEl("p", null, null, S.mt("anagTrapLbl", "Indicator Trap") + ": " + rm.indicatorTrap));

      var tagRow = S.makeEl("div", "stoch-comp-row");
      var leftTags = S.makeEl("div", "stoch-quote-seg-row");
      (rm.defaultSites || []).forEach(function (s) {
        leftTags.appendChild(S.makeEl("span", "stoch-comp-badge", { "data-site": s }, s));
      });
      (rm.defaultFalsifiers || []).forEach(function (f) {
        var fMeta = (compData.falsifiers || []).filter(function (x) { return x.id === f; })[0];
        leftTags.appendChild(S.makeEl("span", "stoch-comp-badge is-warn", fMeta ? { title: fMeta.name + ": " + fMeta.summary } : null, f));
      });
      tagRow.appendChild(leftTags);

      var shelters = S.makeEl("div", "stoch-quote-seg-row");
      (rm.scopeShelters || []).forEach(function (sh) {
        shelters.appendChild(S.makeEl("span", "stoch-comp-shelter", { "data-stratum": stratumAttr }, S.mt("anagShelterLbl", "Shelter") + ": " + sh));
      });
      tagRow.appendChild(shelters);
      caseCard.appendChild(tagRow);

      var actRow = S.makeEl("div", "stoch-comp-row");
      var draftBtn = S.makeEl("button", "stoch-quote-action-btn is-primary", { type: "button" }, S.mt("anagDraftBtn", "Draft Ex-Ante Frame for This Case →"));
      draftBtn.addEventListener("click", function () {
        var refs = [];
        (rm.scopeShelters || []).forEach(function (sh) {
          if (sh === "CARE/FPIC") { refs.push("CARE", "FPIC"); }
          else if (REFUSAL_SET[sh]) { refs.push(sh); }
        });
        actions.draftForCase({
          room: rm.room,
          caseId: rm.caseId,
          sites: (rm.defaultSites || []).slice(),
          falsifiers: (rm.defaultFalsifiers || []).slice(),
          refusals: refs,
          clearProse: true
        });
      });
      var probeBtn = S.makeEl("button", "stoch-quote-seg-btn", { type: "button" }, S.mt("anagProbeBtn", "Open Related Probe ({v})", rm.probeId || "leontief"));
      probeBtn.addEventListener("click", function () { actions.openProbe(rm.probeId || "leontief"); });
      actRow.appendChild(draftBtn); actRow.appendChild(probeBtn);
      caseCard.appendChild(actRow);
      stage.appendChild(caseCard);

      if (Array.isArray(rm.evidence) && rm.evidence.length) {
        var evDisc = S.makeEl("details", "stoch-disclosure");
        evDisc.appendChild(S.makeEl("summary", null, null, S.mt("anagEvHdr", "Appendix C / D Verbatim Evidence") + " (" + rm.evidence.length + ")"));
        var evBox = S.makeEl("section", "stoch-disclosure-body stoch-comp-evidence", { "data-stratum": stratumAttr });
        rm.evidence.forEach(function (ev) {
          var row = S.makeEl("div", "stoch-bm-item");
          row.appendChild(S.makeEl("strong", null, null, (ev.source || "") + " — " + (ev.claim || "")));
          row.appendChild(S.makeEl("p", "stoch-bm-local-note", null, ev.report || ""));
          row.appendChild(S.makeEl("p", "stoch-bm-local-note", null, ev.entry || ""));
          if (ev.doi && /^https?:\/\//i.test(String(ev.doi))) {
            row.appendChild(S.makeEl("a", "stoch-bm-mini-btn", { href: ev.doi, target: "_blank", rel: "noopener noreferrer" }, "DOI ↗"));
          }
          evBox.appendChild(row);
        });
        evDisc.appendChild(evBox);
        stage.appendChild(evDisc);
      }

      if (rm.prompts) {
        var prDisc = S.makeEl("details", "stoch-disclosure");
        prDisc.appendChild(S.makeEl("summary", null, null, S.mt("anagPromptsHdr", "Open Dialogical Prompts (No Answer Key)")));
        var prBox = S.makeEl("section", "stoch-disclosure-body stoch-comp-prompts");
        var ul = S.makeEl("ul");
        [[S.mt("anagP1", "P1 World"), rm.prompts.p1], [S.mt("anagP2", "P2 Archive"), rm.prompts.p2], [S.mt("anagP3", "P3 Institution"), rm.prompts.p3], [S.mt("anagCollectiveLbl", "Collective"), rm.prompts.collective]].forEach(function (p) {
          if (p[1]) {
            var li = S.makeEl("li");
            li.appendChild(S.makeEl("strong", null, null, p[0] + ": "));
            li.appendChild(document.createTextNode(p[1]));
            ul.appendChild(li);
          }
        });
        prBox.appendChild(ul);
        prDisc.appendChild(prBox);
        stage.appendChild(prDisc);
      }

      if (Array.isArray(rm.chapters) && rm.chapters.length) {
        var chBox = S.makeEl("div", "stoch-comp-row");
        rm.chapters.forEach(function (ch) {
          if (typeof ch.file === "string" && /^[a-z0-9][a-z0-9._-]*\.html(?:#[a-zA-Z0-9._:-]+)?$/i.test(ch.file)) {
            chBox.appendChild(S.makeEl("a", "stoch-bm-mini-btn", { href: S.chapterHref(ch.file) }, ch.label || ch.file));
          }
        });
        stage.appendChild(chBox);
      }
    }

    var compLang = typeof S.getCurrentLang === "function" ? S.getCurrentLang() : "en";
    var compOvP = (compLang && compLang !== "en")
      ? S.fetchJson("companion." + compLang + ".json").catch(function () { return null; })
      : Promise.resolve(null);
    Promise.all([S.fetchJson("companion.json"), compOvP]).then(function (pair) {
      var data = mergeCompanionOverlay(pair[0], pair[1]);
      compData = data;
      if (data && data.brakeNote && (compLang === "en" || pair[1])) brakeP.textContent = data.brakeNote;
      if (opts.caseId && !opts.room && Array.isArray(data.rooms)) {
        var hit = data.rooms.filter(function (x) { return x.caseId === opts.caseId; })[0];
        if (hit && hit.room) {
          curRoom = hit.room;
          roomSeg.setActive(curRoom);
        }
      }
      renderRoom();
    }).catch(function () {
      stage.textContent = S.mt("anagCompErr", "Companion room data (companion.json) unavailable in this build.");
    });
  }

  function buildWorkbenchTab(container, initialSubMode, initialProbe, onAttachFold) {
    container.innerHTML = "";
    var pCsv = S.makeEl("div", "stoch-panel"), pProbes = S.makeEl("div", "stoch-panel");
    var subMode = initialSubMode === "probes" ? "probes" : "csv";
    var probesLoaded = false;
    function loadProbes(probeId) {
      if (probesLoaded && !probeId) return;
      pProbes.textContent = S.mt("anagProbesLoading", "Loading 5 Equation Probes...");
      S.loadModule("anagnorisis-tabs").then(function (tabs) {
        if (!tabs || typeof tabs.renderProbes !== "function") throw new Error("unavailable");
        probesLoaded = true;
        tabs.renderProbes(pProbes, probeId || initialProbe || "leontief");
      }).catch(function () { pProbes.textContent = S.mt("anagProbesErr", "Equation probes unavailable offline."); });
    }
    function setSub(mode, probeId) {
      pCsv.hidden = mode !== "csv"; pProbes.hidden = mode !== "probes";
      if (mode === "probes") loadProbes(probeId);
    }
    setSub(subMode, initialProbe);
    var subSeg = S.makeSegRow({
      items: [["csv", S.mt("anagSubCsv", "BYO Real-Indicator Autopsy (CSV/TSV → WASM)")], ["probes", S.mt("anagSubProbes", "5 Equation Probes")]],
      activeId: subMode,
      onSelect: function (m) { setSub(m); }
    });
    container.appendChild(subSeg.el); container.appendChild(pCsv); container.appendChild(pProbes);

    var brake = S.makeEl("p", "stoch-comp-note", null, S.mt("anagWbBrakeBody", "D_diag = (M_Leontief, Θ_basin) is strictly an ex-post retrospective fold from finished trajectories; it cannot feed back into step() or drive action. Illustrative starters below are algebraic patterns, not empirical findings."));
    pCsv.appendChild(brake);

    var starterRow = S.makeEl("div", "stoch-quote-seg-row stoch-seg-scroll"), starterBtns = [];
    var csvWrap = S.makeEl("div", "stoch-comp-csv");
    var csvArea = S.makeEl("textarea", null, { "aria-label": S.mt("anagCsvAria", "CSV or TSV trajectory indicators"), spellcheck: "false" });
    csvArea.value = CSV_STARTERS[0].csv;
    csvWrap.appendChild(csvArea);

    function syncStarters(activeId) {
      starterBtns.forEach(function (pair) { pair[1].setAttribute("aria-pressed", pair[0] === activeId ? "true" : "false"); });
    }
    csvArea.addEventListener("input", function () { syncStarters(""); });

    var starterLabels = {
      offload: S.mt("anagStarterOffload", "Pattern: Cross-Perimeter Offloading"),
      missing: S.mt("anagStarterMissing", "Pattern: Missing-Axis Poisoning"),
      ruin: S.mt("anagStarterRuin", "Pattern: Pre-Absorption Ruin Horizon")
    };
    CSV_STARTERS.forEach(function (st, sIdx) {
      var sb = S.makeEl("button", "stoch-quote-seg-btn", { type: "button", "aria-pressed": sIdx === 0 ? "true" : "false" }, starterLabels[st.id] || st.label);
      sb.addEventListener("click", function () { csvArea.value = st.csv; syncStarters(st.id); runWasmFold(); });
      starterBtns.push([st.id, sb]);
      starterRow.appendChild(sb);
    });
    var tmplBtn = S.makeEl("button", "stoch-bm-mini-btn", { type: "button" }, S.mt("anagCsvTemplate", "Download Blank CSV Template"));
    tmplBtn.addEventListener("click", function () {
      var tpl = "step,label,s_epi,s_vital,s_gov,theta_basin,absorbed,reserve\n0,baseline,0.75,0.65,0.80,0.70,0,100\n";
      S.dlBlob(new Blob([tpl], { type: "text/csv" }), "stochology-indicator-template.csv");
    });
    var csvPicker = S.makeFileButton({
      label: S.mt("anagCsvUpload", "Upload CSV / TSV"),
      accept: ".csv,.tsv,text/csv,text/tab-separated-values",
      onFiles: function (files) {
        var f = files[0];
        if (f.size > CSV_MAX_BYTES) { outBox.textContent = S.mt("anagCsvSizeErr", "Error: File exceeds 128 KiB limit."); return; }
        var rd = new FileReader();
        rd.onload = function () { csvArea.value = String(rd.result || ""); syncStarters(""); runWasmFold(); };
        rd.readAsText(f);
      }
    });

    var ctrlRow = S.makeEl("div", "stoch-comp-row");
    var runBtn = S.makeEl("button", "stoch-quote-action-btn is-primary", { type: "button" }, S.mt("anagRunDiagnose", "Run Ex-Post Diagnose (WASM)"));
    var attachBtn = S.makeEl("button", "stoch-quote-seg-btn", { type: "button" }, S.mt("anagAttachFold", "Attach Fold Snapshot to Autopsy →"));
    attachBtn.disabled = true;
    ctrlRow.appendChild(runBtn); ctrlRow.appendChild(attachBtn);

    var csvDisc = S.makeEl("details", "stoch-disclosure");
    csvDisc.appendChild(S.makeEl("summary", null, null, S.mt("anagCsvAria", "CSV or TSV trajectory indicators")));
    var csvDiscBody = S.makeEl("div", "stoch-disclosure-body");
    var csvTools = S.makeEl("div", "stoch-comp-row");
    csvTools.appendChild(csvPicker.button); csvTools.appendChild(csvPicker.input); csvTools.appendChild(tmplBtn);
    csvDiscBody.appendChild(csvWrap); csvDiscBody.appendChild(csvTools);
    csvDisc.appendChild(csvDiscBody);

    var outBox = S.makeEl("div", "stoch-wasm-out", null, S.mt("anagWbReady", "Ready. Click Run Ex-Post Diagnose (WASM) or select an algebraic starter."));
    var cvs = S.makeEl("canvas", "stoch-probe-canvas", { width: "640", height: "220" });
    pCsv.appendChild(starterRow); pCsv.appendChild(ctrlRow); pCsv.appendChild(outBox); pCsv.appendChild(cvs); pCsv.appendChild(csvDisc);

    var lastSnapshot = null;
    var lastRows = null;
    function drawPlot(rows) {
      lastRows = rows;
      var ctx = cvs.getContext("2d");
      if (!ctx) return;
      var W = 640, H = 220, padL = 44, padR = 16, padT = 22, padB = 28;
      var pw = W - padL - padR, ph = H - padT - padB;
      var c = S.readCssTokens({ grid: ["--hairline", "#dde2e8"], mean: ["--silver", "#64748b"], theta: ["--plane-v", "#006e41"], leo: ["--accent", "#a22d00"], miss: ["--plane-e", "#494cb6"], ink: ["--ink", "#11151c"] });
      ctx.clearRect(0, 0, W, H);
      ctx.strokeStyle = c.grid; ctx.lineWidth = 1;
      for (var gy = 0; gy <= 4; gy++) {
        var yy = padT + (ph * gy) / 4;
        ctx.beginPath(); ctx.moveTo(padL, yy); ctx.lineTo(W - padR, yy); ctx.stroke();
      }
      var n = rows.length, xAt = function (i) { return n <= 1 ? padL + pw / 2 : padL + (pw * i) / (n - 1); };
      var yAt = function (m) { return padT + ph * (1 - Math.max(0, Math.min(1000000, m)) / 1000000); };

      // Dashed arithmetic mean trap
      ctx.save(); ctx.setLineDash([5, 4]); ctx.strokeStyle = c.mean; ctx.lineWidth = 1.6;
      ctx.beginPath();
      var startedMean = false;
      for (var i = 0; i < n; i++) {
        var r = rows[i], vals = [r.e, r.v, r.g].filter(function (x) { return x >= 0; });
        if (!vals.length) continue;
        var mean = vals.reduce(function (a, b) { return a + b; }, 0) / vals.length;
        if (!startedMean) { ctx.moveTo(xAt(i), yAt(mean)); startedMean = true; } else ctx.lineTo(xAt(i), yAt(mean));
      }
      ctx.stroke(); ctx.restore();

      // Theta_basin trajectory
      ctx.strokeStyle = c.theta; ctx.lineWidth = 2.2; ctx.beginPath();
      var startedTh = false;
      for (var ti = 0; ti < n; ti++) {
        if (rows[ti].theta < 0) continue;
        if (!startedTh) { ctx.moveTo(xAt(ti), yAt(rows[ti].theta)); startedTh = true; } else ctx.lineTo(xAt(ti), yAt(rows[ti].theta));
      }
      ctx.stroke();

      // M_Leontief per-step
      ctx.strokeStyle = c.leo; ctx.lineWidth = 2.5; ctx.beginPath();
      var startedL = false;
      for (var li = 0; li < n; li++) {
        var rr = rows[li];
        if (rr.e < 0 || rr.v < 0 || rr.g < 0) {
          ctx.fillStyle = c.miss;
          ctx.fillRect(xAt(li) - 4, padT + ph - 8, 8, 8);
          startedL = false;
          continue;
        }
        var ml = Math.min(rr.e, rr.v, rr.g);
        if (!startedL) { ctx.moveTo(xAt(li), yAt(ml)); startedL = true; } else ctx.lineTo(xAt(li), yAt(ml));
      }
      ctx.stroke();

      ctx.fillStyle = c.ink;
      ctx.font = "11px monospace";
      ctx.fillText("1.0", 8, padT + 4); ctx.fillText("0.5", 8, padT + ph / 2 + 4); ctx.fillText("0.0", 8, padT + ph + 4);
      ctx.fillStyle = c.leo; ctx.fillText("— M_Leontief", padL, 14);
      ctx.fillStyle = c.theta; ctx.fillText("— Θ_basin", padL + 110, 14);
      ctx.fillStyle = c.mean; ctx.fillText(S.mt("anagMeanTrap", "-- Mean trap"), padL + 200, 14);
    }
    S.onThemeChange(pCsv, function () { if (lastRows) drawPlot(lastRows); });

    function fmtAxis(v) { return v === "-1" ? S.mt("wasmMissingBtn", "Missing (-1)") : v; }

    function addTile(grid, k, v) {
      var t = S.makeEl("div", "stoch-wasm-metric");
      t.appendChild(S.makeEl("span", "stoch-wasm-metric-k", null, k));
      t.appendChild(S.makeEl("strong", "stoch-wasm-metric-v", null, String(v)));
      grid.appendChild(t);
    }

    function runWasmFold() {
      var parsed = parseIndicatorCsv(csvArea.value);
      if (!parsed.ok) {
        outBox.textContent = S.mt("anagCsvErr", "CSV/TSV Error: {v}", parsed.error);
        lastSnapshot = null; attachBtn.disabled = true;
        return;
      }
      drawPlot(parsed.rows);
      outBox.textContent = S.mt("anagWasmLoading", "Loading Pure-TCB WASM diagnose()...");
      S.loadModule("wasm-lab").then(function (wl) {
        if (!wl || typeof wl.loadWasmCore !== "function") throw new Error("wasm-lab core unavailable");
        return wl.loadWasmCore();
      }).then(function (core) {
        var d = core.diagnose(parsed.triples);
        if (d.err) { outBox.textContent = S.mt("wasmErr", "WASM error: {v}", d.err); lastSnapshot = null; attachBtn.disabled = true; return; }
        var sEpiInt = parseInt(d.sEpi, 10), sVitalInt = parseInt(d.sVital, 10), sGovInt = parseInt(d.sGov, 10);
        var isFirstStepRuin = d.absorbed && String(d.ruinStep) === "0";
        var activeAxes = d.absorbed ? [sEpiInt, sGovInt] : [sEpiInt, sVitalInt, sGovInt];
        var mLeo = isFirstStepRuin
          ? "—"
          : (activeAxes.some(function (x) { return x < 0; })
            ? S.mt("wasmMissingBtn", "Missing (-1)")
            : String(Math.min.apply(null, activeAxes)));
        var bindingDisplay = isFirstStepRuin
          ? d.bindingAxis
          : ((Array.isArray(d.bindingAxes) && d.bindingAxes.length > 0)
            ? d.bindingAxes.join(" = ")
            : d.bindingAxis);
        outBox.innerHTML = "";
        var mGrid = S.makeEl("div", "stoch-wasm-metrics");
        addTile(mGrid, "M_Leontief", mLeo);
        addTile(mGrid, "Θ_basin", fmtAxis(d.thetaBasin));
        addTile(mGrid, S.mt("wasmMetricBinding", "Binding axis"), bindingDisplay);
        addTile(mGrid, "S_epi", fmtAxis(d.sEpi));
        addTile(mGrid, "S_vital", fmtAxis(d.sVital));
        addTile(mGrid, "S_gov", fmtAxis(d.sGov));
        addTile(mGrid, S.mt("wasmMetricAbsorbed", "Absorbed"), String(d.absorbed));
        addTile(mGrid, S.mt("wasmMetricRuin", "Ruin step"), d.ruinStep);
        outBox.appendChild(mGrid);
        return sha256Hex(parsed.normalizedCsv).then(function (csvHash) {
          lastSnapshot = {
            csvSha256: csvHash || "",
            steps: parsed.triples.length,
            bindingAxis: d.bindingAxis,
            absorbed: !!d.absorbed,
            sEpi: d.sEpi,
            sVital: d.sVital,
            sGov: d.sGov,
            thetaBasin: d.thetaBasin,
            ruinStep: d.ruinStep,
            terminalReserve: d.terminalReserve
          };
          attachBtn.disabled = false;
        });
      }).catch(function (err) {
        outBox.textContent = S.mt("wasmErr", "WASM error: {v}", String(err && err.message || err));
        lastSnapshot = null; attachBtn.disabled = true;
      });
    }

    runBtn.addEventListener("click", runWasmFold);
    attachBtn.addEventListener("click", function () {
      if (lastSnapshot) onAttachFold(lastSnapshot);
    });

    drawPlot(parseIndicatorCsv(csvArea.value).rows || []);

    return {
      selectProbe: function (probeId) {
        subSeg.setActive("probes");
        setSub("probes", probeId);
      }
    };
  }

  function formatMarkdownCapsule(it, heading) {
    var lines = [
      heading || ("### " + (it.title || S.mt("anagUntitled", "Untitled"))),
      "- **" + S.mt("anagCapRoomCase", "Room / Case:") + "** " + (it.room || "general") + (it.caseId ? " · " + it.caseId : "") + (it.alias ? " · " + it.alias : ""),
      "- **" + S.mt("anagCapSealed", "Sealed:") + "** " + (it.sealedAt || "—") + " · **SHA-256:** `" + (it.sha256 || "unavailable") + "`",
      "- **" + S.mt("anagCapSites", "Sites:") + "** " + ((it.sites || []).join(", ") || "—") + (it.falsifiers && it.falsifiers.length ? " · **" + S.mt("anagFalsifiers", "Falsifiers") + ":** " + it.falsifiers.join(", ") : "") + (it.refusals && it.refusals.length ? " · **" + S.mt("anagRefusals", "Refusals") + ":** " + it.refusals.join(", ") : ""),
      "- **" + S.mt("anagP1", "P1 World") + ":** " + (it.p1 || ""),
      "- **" + S.mt("anagP2", "P2 Archive") + ":** " + (it.p2 || ""),
      "- **" + S.mt("anagP3", "P3 Institution") + ":** " + (it.p3 || "")
    ];
    if (it.indicatorFold) lines.push("- **" + S.mt("anagCapExPostFold", "Ex-Post Fold:") + "** binding=" + it.indicatorFold.bindingAxis + ", S_epi=" + it.indicatorFold.sEpi + ", S_vital=" + it.indicatorFold.sVital + ", S_gov=" + it.indicatorFold.sGov + ", Θ_basin=" + it.indicatorFold.thetaBasin);
    (it.reopenings || []).forEach(function (rp) { lines.push("> [" + S.mt("anagReopened", "Reopened") + " " + rp.at + (rp.sha256 ? " · " + rp.sha256.slice(0, 12) : "") + "] " + rp.note); });
    return lines.join("\n");
  }

  function armConfirmButton(btn, defaultLabel, onConfirm) {
    var timer = null;
    btn.addEventListener("click", function () {
      if (btn.classList.contains("is-armed")) {
        if (timer) { clearTimeout(timer); timer = null; }
        btn.classList.remove("is-armed");
        btn.textContent = defaultLabel;
        onConfirm();
        return;
      }
      btn.classList.add("is-armed");
      btn.textContent = S.mt("anagConfirmDel", "Confirm?");
      timer = setTimeout(function () {
        btn.classList.remove("is-armed");
        btn.textContent = defaultLabel;
        timer = null;
      }, 3500);
    });
  }

  function flashCopy(btn, label) {
    btn.textContent = "✓";
    setTimeout(function () { btn.textContent = label; }, 1200);
  }

  function wrapField(lbl, control) {
    var g = S.makeEl("label", "stoch-field-group");
    g.appendChild(S.makeEl("span", "stoch-field-label", null, lbl));
    g.appendChild(control);
    return g;
  }

  function buildAutopsyTab(container, draftState) {
    container.innerHTML = "";
    container.appendChild(S.makeEl("p", "stoch-bm-local-note", null, S.mt("anagVaultIntro", "Qualitative Pre-Registration & Autopsy (Reflexive Brake 4: zero numerical scores). Sealed offline with WebCrypto SHA-256.")));

    var metaRow = S.makeEl("div", "stoch-comp-row");
    var roomSel = S.makeEl("select", "stoch-atlas-select", { "aria-label": S.mt("anagRoomAria", "Room") });
    roomSel.appendChild(S.makeEl("option", null, { value: "general" }, S.mt("anagGeneralFrame", "General Frame")));
    ROOMS.forEach(function (r) { roomSel.appendChild(S.makeEl("option", null, { value: r }, S.mt("anagRoomN", "Room {v}", r))); });
    var caseI = S.makeEl("input", "stoch-filter-input", { type: "text", placeholder: S.mt("anagCasePh", "Optional Case ID (e.g. DWH-2010)") });
    var aliasI = S.makeEl("input", "stoch-filter-input", { type: "text", placeholder: S.mt("anagAliasPh", "Optional Alias / Role (never required per R1)") });
    metaRow.appendChild(roomSel); metaRow.appendChild(caseI); metaRow.appendChild(aliasI);

    var titleI = S.makeEl("input", "stoch-filter-input", { type: "text", placeholder: S.mt("anagTitlePh", "Case / Decision Frame Title (ex-ante t < t_disp)") });
    var p1I = S.makeEl("textarea", "stoch-filter-input stoch-textarea", { rows: "2", placeholder: S.mt("anagP1Ph", "P1 World: Vital floor / physical buffer / TTS vs TTR") });
    var p2I = S.makeEl("textarea", "stoch-filter-input stoch-textarea", { rows: "2", placeholder: S.mt("anagP2Ph", "P2 Archive: Missingness / selection / falsifiers F1–F5") });
    var p3I = S.makeEl("textarea", "stoch-filter-input stoch-textarea", { rows: "2", placeholder: S.mt("anagP3Ph", "P3 Institution: Arrow Test / Refusals R1–R3 / liability closure") });
    var gP1 = wrapField(S.mt("anagP1", "P1 World"), p1I);
    var gP2 = wrapField(S.mt("anagP2", "P2 Archive"), p2I);
    var gP3 = wrapField(S.mt("anagP3", "P3 Institution"), p3I);

    function makeToggleGroup(labelText, items, extraCls) {
      var group = S.makeEl("div", "stoch-field-group");
      group.appendChild(S.makeEl("span", "stoch-field-label", null, labelText));
      var row = S.makeEl("div", "stoch-quote-seg-row"), stateMap = {}, btns = {};
      items.forEach(function (code) {
        var attrs = { type: "button", "aria-pressed": "false" };
        if (extraCls) attrs["data-site"] = code;
        var b = S.makeEl("button", "stoch-quote-seg-btn" + (extraCls ? " " + extraCls : ""), attrs, code);
        b.addEventListener("click", function () {
          stateMap[code] = !stateMap[code];
          b.setAttribute("aria-pressed", stateMap[code] ? "true" : "false");
        });
        btns[code] = b; row.appendChild(b);
      });
      group.appendChild(row);
      return {
        row: group,
        get: function () { return items.filter(function (x) { return !!stateMap[x]; }); },
        set: function (arr) {
          var set = {}; (arr || []).forEach(function (x) { set[x] = true; });
          items.forEach(function (x) { stateMap[x] = !!set[x]; btns[x].setAttribute("aria-pressed", stateMap[x] ? "true" : "false"); });
        }
      };
    }

    var tgSites = makeToggleGroup(S.mt("anagSitesLbl", "Guard sites (T1–T7)"), SITES, "stoch-site-toggle");
    var tgFals = makeToggleGroup(S.mt("anagFalsLbl", "Falsifiers (F1–F5)"), FALSIFIERS, "");
    var tgRefs = makeToggleGroup(S.mt("anagRefsLbl", "Refusals & shelters"), REFUSALS, "");

    var foldBar = S.makeEl("div", "stoch-comp-row");
    var foldBadge = S.makeEl("span", "stoch-comp-badge is-ok");
    var foldClear = S.makeEl("button", "stoch-bm-mini-btn", { type: "button" }, S.mt("anagClearFold", "Clear Fold"));
    foldClear.addEventListener("click", function () { draftState.indicatorFold = null; syncFoldUi(); });
    foldBar.appendChild(foldBadge); foldBar.appendChild(foldClear);

    function syncFoldUi() {
      var f = draftState.indicatorFold;
      foldBar.hidden = !f;
      if (f) foldBadge.textContent = S.mt("anagFoldAttached", "Fold Attached") + " · steps=" + f.steps + " · binding=" + f.bindingAxis + " · Θ_basin=" + f.thetaBasin;
    }

    function applyDraft(d) {
      if (!d) return;
      if (d.clearProse) titleI.value = p1I.value = p2I.value = p3I.value = "";
      if (d.room && isRoom(d.room)) roomSel.value = d.room;
      if (typeof d.caseId === "string") caseI.value = d.caseId;
      if (d.sites) tgSites.set(d.sites);
      if (d.falsifiers) tgFals.set(d.falsifiers);
      if (d.refusals) tgRefs.set(d.refusals);
      if (d.indicatorFold !== undefined) draftState.indicatorFold = d.indicatorFold;
      syncFoldUi();
    }

    var sealBtn = S.makeEl("button", "stoch-quote-action-btn is-primary", { type: "button" }, S.mt("anagSealBtn", "Seal Ex-Ante Frame (SHA-256)"));
    var listEl = S.makeEl("div", "stoch-bm-list");

    function renderVault() {
      listEl.innerHTML = "";
      var items = readVault();
      if (!items.length) { listEl.appendChild(S.makeEl("p", "stoch-bm-empty", null, S.mt("anagVaultEmpty", "No sealed pre-registrations stored yet."))); return; }
      items.forEach(function (it) {
        var card = S.makeEl("article", "stoch-bm-item");
        var sites = Array.isArray(it.sites) ? it.sites : [];
        var shaLabel = typeof it.sha256 === "string" && it.sha256 ? it.sha256.slice(0, 24) + "…" : "unavailable";
        var hdr = (it.room && it.room !== "general" ? "[" + it.room + "] " : "") + (it.title || S.mt("anagUntitled", "Untitled")) + (sites.length ? " · {" + sites.join(",") + "}" : "");
        card.appendChild(S.makeEl("strong", null, null, hdr));
        card.appendChild(S.makeEl("p", "stoch-bm-local-note", null, S.mt("anagSealed", "Sealed") + " " + (it.sealedAt || "—") + (it.alias ? " · Alias: " + it.alias : "") + " · SHA-256: " + shaLabel));
        if (it.falsifiers && it.falsifiers.length || it.refusals && it.refusals.length) {
          card.appendChild(S.makeEl("p", "stoch-bm-local-note", null,
            (it.falsifiers && it.falsifiers.length ? S.mt("anagFalsifiers", "Falsifiers") + ": " + it.falsifiers.join(", ") + "  " : "") +
            (it.refusals && it.refusals.length ? S.mt("anagRefusals", "Refusals") + ": " + it.refusals.join(", ") : "")));
        }
        if (it.indicatorFold) {
          card.appendChild(S.makeEl("span", "stoch-comp-badge is-ok", null, "Fold: " + it.indicatorFold.bindingAxis + " · Θ=" + it.indicatorFold.thetaBasin));
        }
        card.appendChild(S.makeEl("p", "stoch-bm-local-note", null, "P1: " + (it.p1 || "") + " | P2: " + (it.p2 || "") + " | P3: " + (it.p3 || "")));
        if (Array.isArray(it.reopenings) && it.reopenings.length) {
          it.reopenings.forEach(function (rp) {
            card.appendChild(S.makeEl("blockquote", "stoch-bm-quote", null, "[" + S.mt("anagReopened", "Reopened") + " " + rp.at + (rp.sha256 ? " · " + rp.sha256.slice(0, 12) : "") + "] " + rp.note));
          });
        }
        var row = S.makeEl("div", "stoch-bm-item-actions");
        var secRow = S.makeEl("div", "stoch-bm-item-actions");
        var shareDisc = S.makeEl("details", "stoch-disclosure stoch-disclosure--inline");
        shareDisc.appendChild(S.makeEl("summary", null, null, S.mt("anagExportToggle", "Share & export")));
        var shareBody = S.makeEl("div", "stoch-disclosure-body");
        shareBody.appendChild(secRow);
        shareDisc.appendChild(shareBody);
        [
          [true, S.mt("anagVerifySha", "Verify SHA"), function (btn) {
            sha256Hex(canonicalPayload(it)).then(function (h) {
              if (h === null) btn.textContent = "⚠ " + S.mt("anagUnverifiable", "Unverifiable (WebCrypto unavailable)");
              else btn.textContent = (typeof it.sha256 === "string" && it.sha256 && h === it.sha256) ? S.mt("anagValid", "✓ Valid") : S.mt("anagTampered", "✕ Tampered");
            });
          }],
          [false, S.mt("anagCopyCommit", "Copy Blind Commit"), function (btn, origLbl) {
            var cmt = { schema: "stoch-commit-v1", id: it.id, room: it.room || "general", caseId: it.caseId || "", alias: it.alias || "", sealedAt: it.sealedAt || "", sha256: it.sha256 || "" };
            S.copyText(JSON.stringify(cmt)).then(function () { flashCopy(btn, origLbl); S.announceStatus(S.mt("anagCommitCopied", "Blind commit copied")); }).catch(function () {});
          }],
          [false, S.mt("anagExportCap", "Export Capsule JSON"), function () {
            S.dlBlob(new Blob([JSON.stringify(it, null, 2)], { type: "application/json" }), "capsule-" + it.id + ".json");
          }],
          [false, S.mt("anagCopyShare", "Copy Share Code"), function (btn, origLbl) {
            var code = encodeShareCode(it);
            if (!code) { S.announceStatus(S.mt("anagShareErr", "Capsule exceeds share code limit or invalid")); return; }
            S.copyText(code).then(function () { flashCopy(btn, origLbl); S.announceStatus(S.mt("anagShareCopied", "Share code copied")); }).catch(function () {});
          }],
          [false, S.mt("copyMd", "Copy Markdown"), function (btn, origLbl) {
            S.copyText(formatMarkdownCapsule(it)).then(function () { flashCopy(btn, origLbl); S.announceStatus(S.mt("anagMdCopied", "Markdown copied")); }).catch(function () {});
          }],
          [true, S.mt("anagAppendReopen", "+ Append Reopening"), function () {
            S.createInlineNoteEditor(card, {
              placeholder: S.mt("anagReopenPh", "Counter-inductive reopening record (append-only)..."),
              saveLabel: S.mt("anagSealReopen", "Seal Reopening"),
              onSave: function (note) {
                var cappedNote = String(note || "").slice(0, 2000);
                if (!cappedNote) return;
                var all = readVault(), target = all.filter(function (x) { return x.id === it.id; })[0];
                if (!target) return;
                target.reopenings = target.reopenings || [];
                if (target.reopenings.length >= 64) {
                  S.announceStatus(S.mt("anagReopenCap", "Maximum 64 reopening entries reached."));
                  return;
                }
                var prevSha = target.reopenings.length ? (target.reopenings[target.reopenings.length - 1].sha256 || "") : "";
                var at = new Date().toISOString();
                sha256Hex(JSON.stringify({ parentSha256: target.sha256 || "", prevReopenSha256: prevSha, at: at, note: cappedNote })).then(function (rh) {
                  target.reopenings.push({ at: at, note: cappedNote, sha256: rh ? rh.toLowerCase() : "" });
                  var cleanTarget = sanitizeCapsule(target);
                  if (cleanTarget) {
                    var idx = all.indexOf(target);
                    if (idx !== -1) all[idx] = cleanTarget;
                    writeVault(all);
                  }
                  renderVault();
                });
              }
            });
          }]
        ].forEach(function (sp) {
          var b = S.makeEl("button", "stoch-bm-mini-btn", { type: "button" }, sp[1]);
          b.addEventListener("click", function () { sp[2](b, sp[1]); });
          (sp[0] ? row : secRow).appendChild(b);
        });
        var delBtn = S.makeEl("button", "stoch-bm-mini-btn stoch-bm-del-btn", { type: "button", "aria-label": S.mt("bmRemove", "Remove") }, "✕");
        armConfirmButton(delBtn, "✕", function () {
          writeVault(readVault().filter(function (x) { return x.id !== it.id; }));
          renderVault();
        });
        row.appendChild(delBtn);
        card.appendChild(row);
        card.appendChild(shareDisc);
        listEl.appendChild(card);
      });
    }

    sealBtn.addEventListener("click", function () {
      var ttl = (titleI.value || "").trim().slice(0, 300);
      if (!ttl) { titleI.focus(); return; }
      var rec = {
        schema: "stoch-capsule-v1",
        id: "aut-" + Date.now(),
        room: roomSel.value || "general",
        caseId: caseI.value.trim().slice(0, 128),
        alias: aliasI.value.trim().slice(0, 128),
        title: ttl,
        p1: p1I.value.trim().slice(0, 4000),
        p2: p2I.value.trim().slice(0, 4000),
        p3: p3I.value.trim().slice(0, 4000),
        sites: tgSites.get(),
        falsifiers: tgFals.get(),
        refusals: tgRefs.get(),
        indicatorFold: draftState.indicatorFold || null,
        sealedAt: new Date().toISOString(),
        sha256: "",
        reopenings: []
      };
      sha256Hex(canonicalPayload(rec)).then(function (h) {
        rec.sha256 = h ? h.toLowerCase() : "";
        var cleanRec = sanitizeCapsule(rec);
        if (cleanRec) {
          var all = readVault(); all.unshift(cleanRec); writeVault(all);
        }
        titleI.value = p1I.value = p2I.value = p3I.value = "";
        draftState.indicatorFold = null; syncFoldUi();
        renderVault();
      });
    });

    var metaDisc = S.makeEl("details", "stoch-disclosure");
    metaDisc.appendChild(S.makeEl("summary", null, null, S.mt("anagMetaToggle", "Optional metadata & tags (Room, Case, Falsifiers, Refusals)")));
    var metaBody = S.makeEl("div", "stoch-disclosure-body");
    [metaRow, tgFals.row, tgRefs.row].forEach(function (el) { metaBody.appendChild(el); });
    metaDisc.appendChild(metaBody);

    [titleI, gP1, gP2, gP3, tgSites.row, metaDisc, foldBar, sealBtn, listEl].forEach(function (el) { container.appendChild(el); });
    syncFoldUi();
    renderVault();
    if (S.onStorageReady) S.onStorageReady(function () { if (listEl.parentNode) renderVault(); });
    return { applyDraft: applyDraft, syncFoldUi: syncFoldUi };
  }

  function openAnagnorisis(opener, tabOrOpts) {
    var opts = typeof tabOrOpts === "string" ? { tab: tabOrOpts } : (tabOrOpts && typeof tabOrOpts === "object" ? tabOrOpts : {});
    var initialTab = opts.tab === "probes" ? "workbench" : (opts.tab || "rooms");
    if (["rooms", "workbench", "autopsy", "collective"].indexOf(initialTab) === -1) initialTab = "rooms";
    var initialSub = (opts.tab === "probes" || opts.probe) ? "probes" : "csv";

    var draftState = { indicatorFold: null };
    var collectiveLoaded = false, collectiveLoading = false, ensureCollectiveFn = null;
    var tm = S.createTabbedModal({
      id: "stoch-anag-dialog",
      title: S.mt("autopsyTitle", "Anagnórisis & Autopsy Vault"),
      cls: "stoch-wide-modal",
      opener: opener,
      initialTab: initialTab,
      onActivate: function (id) {
        if (id === "collective" && typeof ensureCollectiveFn === "function") ensureCollectiveFn();
      },
      tabs: [
        ["rooms", S.mt("tabRooms", "Working Rooms")],
        ["workbench", S.mt("tabWorkbench", "Real-Indicator Workbench")],
        ["autopsy", S.mt("tabVault", "Ex-Ante Seal & Vault")],
        ["collective", S.mt("tabCollective", "Collective Anagnórisis")]
      ]
    });
    var mdl = tm.mdl, panels = tm.panels, activateTab = tm.activate;

    var autApi = buildAutopsyTab(panels.autopsy, draftState);
    var wbApi = buildWorkbenchTab(panels.workbench, initialSub, opts.probe, function (fold) {
      autApi.applyDraft({ indicatorFold: fold });
      activateTab("autopsy");
    });
    buildRoomsTab(panels.rooms, opts, {
      draftForCase: function (d) { autApi.applyDraft(d); activateTab("autopsy"); },
      openProbe: function (probeId) { wbApi.selectProbe(probeId); activateTab("workbench"); }
    });
    function ensureCollective() {
      if (collectiveLoaded || collectiveLoading) return;
      collectiveLoading = true;
      panels.collective.textContent = S.mt("anagColLoading", "Loading Collective Anagnórisis...");
      S.loadModule("anagnorisis-tabs").then(function (tabs) {
        if (!tabs || typeof tabs.buildCollectiveTab !== "function") throw new Error("unavailable");
        collectiveLoaded = true;
        collectiveLoading = false;
        tabs.buildCollectiveTab(panels.collective, {
          sanitizeCapsule: sanitizeCapsule,
          decodeShareCode: decodeShareCode,
          sha256Hex: sha256Hex,
          canonicalPayload: canonicalPayload,
          analyzeCollectiveRoom: analyzeCollectiveRoom,
          readVault: readVault,
          formatMarkdownCapsule: formatMarkdownCapsule
        });
      }).catch(function () {
        collectiveLoading = false;
        panels.collective.textContent = S.mt("anagColErr", "Collective Anagnórisis unavailable offline.");
      });
    }
    ensureCollectiveFn = ensureCollective;
    if (initialTab === "collective") ensureCollective();
    mdl.open(opener);
  }

  S.registerFeature("anagnorisis", {
    openAnagnorisis: openAnagnorisis,
    sha256Hex: sha256Hex,
    canonicalPayload: canonicalPayload,
    parseIndicatorCsv: parseIndicatorCsv,
    sanitizeCapsule: sanitizeCapsule,
    encodeShareCode: encodeShareCode,
    decodeShareCode: decodeShareCode,
    analyzeCollectiveRoom: analyzeCollectiveRoom,
    mergeCompanionOverlay: mergeCompanionOverlay
  });
})();
