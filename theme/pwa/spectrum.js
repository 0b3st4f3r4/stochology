(function () {
  "use strict";
  try {
    ["mdbook-theme", "mdbook-sidebar"].forEach(function (k) {
      var v = localStorage.getItem(k);
      if (v && v.startsWith('"') && v.endsWith('"')) localStorage.setItem(k, v.slice(1, -1));
    });
  } catch (e) {}

  var MIN = 0;
  var MAX = 340;
  var DEFAULT_POS = 306;
  var STORAGE_KEY = "stoch-spectrum";
  var STOPS = [
    [0, 312], [25, 294], [50, 276], [85, 256], [125, 198],
    [165, 148], [205, 98], [235, 74], [280, 46], [340, 25]
  ];
  var LEGACY = {
    claret: { mode: "light", pos: 340 },
    carmine: { mode: "dark", pos: 340 },
    sienna: { mode: "light", pos: 235 },
    ember: { mode: "dark", pos: 235 },
    verdigris: { mode: "light", pos: 162 },
    malachite: { mode: "dark", pos: 162 },
    celadon: { mode: "light", pos: 128 },
    kyanite: { mode: "dark", pos: 128 },
    porcelain: { mode: "light", pos: 85 },
    lapis: { mode: "dark", pos: 85 },
    amethyst: { mode: "light", pos: 8 },
    porphyry: { mode: "dark", pos: 8 }
  };

  function clampPos(pos) {
    var n = Math.round(Number(pos));
    if (!Number.isFinite(n)) return DEFAULT_POS;
    return Math.max(MIN, Math.min(MAX, n));
  }

  function posToNm(pos) {
    return 360 + clampPos(pos);
  }

  function interpStops(stops, pos) {
    var p = clampPos(pos);
    for (var i = 0; i < stops.length - 1; i++) {
      var p0 = stops[i][0], v0 = stops[i][1];
      var p1 = stops[i + 1][0], v1 = stops[i + 1][1];
      if (p <= p1) {
        var t = (p - p0) / (p1 - p0);
        return v0 + t * (v1 - v0);
      }
    }
    return stops[stops.length - 1][1];
  }

  function posToHue(pos) {
    return interpStops(STOPS, pos);
  }

  function oklchToLinear(L, C, Hdeg) {
    var h = (Hdeg * Math.PI) / 180;
    var a = C * Math.cos(h);
    var b = C * Math.sin(h);
    var l_ = L + 0.3963377774 * a + 0.2158037573 * b;
    var m_ = L - 0.1055613458 * a - 0.0638541728 * b;
    var s_ = L - 0.0894841775 * a - 1.2914855480 * b;
    var l = l_ * l_ * l_;
    var m = m_ * m_ * m_;
    var s = s_ * s_ * s_;
    return [
      +4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s,
      -1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s,
      -0.0041960863 * l - 0.7034186147 * m + 1.7076147010 * s
    ];
  }

  function inGamut(rgb) {
    var eps = 1e-6;
    return rgb[0] >= -eps && rgb[0] <= 1 + eps &&
           rgb[1] >= -eps && rgb[1] <= 1 + eps &&
           rgb[2] >= -eps && rgb[2] <= 1 + eps;
  }

  function linToSrgb01(linear) {
    var x = Math.max(0, Math.min(1, linear));
    return x <= 0.0031308 ? 12.92 * x : 1.055 * Math.pow(x, 1 / 2.4) - 0.055;
  }

  function oklchSrgb(L, C, H) {
    var rgb = oklchToLinear(L, C, H);
    if (!inGamut(rgb)) {
      var lo = 0, hi = C;
      for (var i = 0; i < 18; i++) {
        var mid = (lo + hi) * 0.5;
        var cand = oklchToLinear(L, mid, H);
        if (inGamut(cand)) { lo = mid; rgb = cand; }
        else hi = mid;
      }
      rgb = oklchToLinear(L, lo, H);
    }
    return [linToSrgb01(rgb[0]), linToSrgb01(rgb[1]), linToSrgb01(rgb[2])];
  }

  function toHexByte(srgb) {
    var b = Math.round(Math.max(0, Math.min(1, srgb)) * 255);
    return (b < 16 ? "0" : "") + b.toString(16);
  }

  function oklchHex(L, C, H) {
    var rgb = oklchSrgb(L, C, H);
    return "#" + toHexByte(rgb[0]) + toHexByte(rgb[1]) + toHexByte(rgb[2]);
  }

  var LUMA = [0.2126, 0.7152, 0.0722];
  var U_NORM = (function () {
    var sum = 0;
    for (var i = 0; i < 3; i++) {
      var sq = 0;
      for (var j = 0; j < 3; j++) {
        var d = (i === j ? 1 : 0) - LUMA[i];
        sq += d * d;
      }
      sum += Math.sqrt(sq);
    }
    return sum / 3;
  })();
  var PLATE_GROUPS = [
    ["stoch-pm-triad", 0, null],
    ["stoch-pm-triad-brass", 36, null],
    ["stoch-pm-p1", 36, 312.0],
    ["stoch-pm-p2", 215, 273.1],
    ["stoch-pm-p3", 140, 241.5],
    ["stoch-pm-p4", 140, 148.0],
    ["stoch-pm-b4", 140, 185.0],
    ["stoch-pm-p5", 36, 90.0],
    ["stoch-pm-p6", 36, 49.1],
    ["stoch-pm-p7", 12, 25.0]
  ];
  var B_PRISM = [
    [0.377131, -0.360475, -0.016656],
    [-0.330583, 0.739876, -0.409293],
    [-0.263301, -0.676658, 0.939959]
  ];

  function w3cHueMatrix(deg) {
    var rad = (deg * Math.PI) / 180;
    var c = Math.cos(rad);
    var s = Math.sin(rad);
    return [
      [0.213 + c * 0.787 - s * 0.213, 0.715 - c * 0.715 - s * 0.715, 0.072 - c * 0.072 + s * 0.928],
      [0.213 - c * 0.213 + s * 0.143, 0.715 + c * 0.285 + s * 0.140, 0.072 - c * 0.072 - s * 0.283],
      [0.213 - c * 0.213 - s * 0.787, 0.715 - c * 0.715 + s * 0.715, 0.072 + c * 0.928 + s * 0.072]
    ];
  }

  function mul3(A, B) {
    var out = [[0, 0, 0], [0, 0, 0], [0, 0, 0]];
    for (var i = 0; i < 3; i++) {
      for (var j = 0; j < 3; j++) {
        out[i][j] = A[i][0] * B[0][j] + A[i][1] * B[1][j] + A[i][2] * B[2][j];
      }
    }
    return out;
  }

  function formatPlateFeMatrix(M, isDark) {
    var nums = [];
    if (isDark) {
      var k = 0.93;
      for (var r = 0; r < 3; r++) {
        for (var c = 0; c < 3; c++) {
          nums.push((k * (M[r][c] - 2 * LUMA[c])).toFixed(5));
        }
        nums.push("0", k.toFixed(5));
      }
    } else {
      for (var r2 = 0; r2 < 3; r2++) {
        nums.push(M[r2][0].toFixed(5), M[r2][1].toFixed(5), M[r2][2].toFixed(5), "0", "0");
      }
    }
    nums.push("0", "0", "0", "1", "0");
    return nums.join(" ");
  }

  function buildPrismTriadMatrixStr(H, isDark) {
    var sat = isDark ? 1.18 : 1.05;
    var vs = [
      oklchSrgb(0.475, 0.165, H),
      oklchSrgb(0.475, 0.165, (H + 120) % 360),
      oklchSrgb(0.475, 0.165, (H + 240) % 360)
    ];
    var Tu = [[0, 0, 0], [0, 0, 0], [0, 0, 0]];
    for (var k = 0; k < 3; k++) {
      var dot = vs[k][0] * LUMA[0] + vs[k][1] * LUMA[1] + vs[k][2] * LUMA[2];
      var c0 = vs[k][0] - dot;
      var c1 = vs[k][1] - dot;
      var c2 = vs[k][2] - dot;
      var norm = Math.sqrt(c0 * c0 + c1 * c1 + c2 * c2) || 1;
      Tu[0][k] = c0 / norm;
      Tu[1][k] = c1 / norm;
      Tu[2][k] = c2 / norm;
    }
    var Mc = mul3(Tu, B_PRISM);
    var M = [[0, 0, 0], [0, 0, 0], [0, 0, 0]];
    for (var r = 0; r < 3; r++) {
      for (var c = 0; c < 3; c++) {
        M[r][c] = LUMA[c] + sat * Mc[r][c];
      }
    }
    return formatPlateFeMatrix(M, isDark);
  }

  function buildPlateMatrixStr(H, preRot, isDark) {
    var sat = isDark ? 1.24 : 1.12;
    var vs = [
      oklchSrgb(0.58, 0.18, H),
      oklchSrgb(0.58, 0.18, (H + 120) % 360),
      oklchSrgb(0.58, 0.18, (H + 240) % 360)
    ];
    var mean = [
      (vs[0][0] + vs[1][0] + vs[2][0]) / 3,
      (vs[0][1] + vs[1][1] + vs[2][1]) / 3,
      (vs[0][2] + vs[1][2] + vs[2][2]) / 3
    ];
    var dsIso = [];
    var normSum = 0;
    for (var k = 0; k < 3; k++) {
      var d0 = vs[k][0] - mean[0];
      var d1 = vs[k][1] - mean[1];
      var d2 = vs[k][2] - mean[2];
      var dot = d0 * LUMA[0] + d1 * LUMA[1] + d2 * LUMA[2];
      var iso = [d0 - dot, d1 - dot, d2 - dot];
      dsIso.push(iso);
      normSum += Math.sqrt(iso[0] * iso[0] + iso[1] * iso[1] + iso[2] * iso[2]);
    }
    var avgNorm = normSum / 3;
    var scale = (U_NORM / (avgNorm || 1)) * sat;
    var M = [[0, 0, 0], [0, 0, 0], [0, 0, 0]];
    for (var r = 0; r < 3; r++) {
      for (var c = 0; c < 3; c++) {
        M[r][c] = LUMA[c] + scale * dsIso[c][r];
      }
    }
    if (preRot !== 0) {
      M = mul3(M, w3cHueMatrix(-preRot));
    }
    return formatPlateFeMatrix(M, isDark);
  }

  function syncPlateFilters(H, isDark) {
    if (typeof document === "undefined") return;
    var specFilter = document.getElementById("stoch-plate-spectrum");
    var defs = specFilter && specFilter.parentNode;
    if (defs) {
      for (var n = 1; n <= 7; n++) {
        if (!document.getElementById("stoch-plate-p" + n)) {
          var cl = specFilter.cloneNode(true);
          cl.id = "stoch-plate-p" + n;
          var cm = cl.querySelector("feColorMatrix");
          if (cm) cm.id = "stoch-pm-p" + n;
          defs.appendChild(cl);
        }
      }
      if (!document.getElementById("stoch-plate-b4")) {
        var clB4 = specFilter.cloneNode(true);
        clB4.id = "stoch-plate-b4";
        var cmB4 = clB4.querySelector("feColorMatrix");
        if (cmB4) cmB4.id = "stoch-pm-b4";
        defs.appendChild(clB4);
      }
    }
    var specEl = document.getElementById("stoch-pm-spectrum");
    if (specEl) {
      specEl.setAttribute("values", formatPlateFeMatrix([[1, 0, 0], [0, 1, 0], [0, 0, 1]], isDark));
    }
    var cache = {};
    for (var i = 0; i < PLATE_GROUPS.length; i++) {
      var id = PLATE_GROUPS[i][0];
      var preRot = PLATE_GROUPS[i][1];
      var fixedHue = PLATE_GROUPS[i][2];
      var targetH = fixedHue === null ? H : fixedHue;
      var el = document.getElementById(id);
      if (el) {
        var key = preRot + ":" + targetH;
        if (!Object.prototype.hasOwnProperty.call(cache, key)) {
          cache[key] = preRot === 0
            ? buildPrismTriadMatrixStr(targetH, isDark)
            : buildPlateMatrixStr(targetH, preRot, isDark);
        }
        el.setAttribute("values", cache[key]);
      }
    }
  }

  function readPos() {
    try {
      var raw = localStorage.getItem(STORAGE_KEY);
      if (raw === null || raw === "") return DEFAULT_POS;
      return clampPos(raw);
    } catch (e) {
      return DEFAULT_POS;
    }
  }

  function writePos(pos) {
    var p = clampPos(pos);
    try { localStorage.setItem(STORAGE_KEY, String(p)); } catch (e) {}
    return p;
  }

  function clearPos() {
    try { localStorage.removeItem(STORAGE_KEY); } catch (e) {}
    return DEFAULT_POS;
  }

  function grainSpecForNm(nm, u) {
    var band, dur;
    if (nm >= 645) {
      band = "t7";
      dur = 11.5 + ((nm - 645) / 55) * 3.5;
    } else if (nm >= 605) {
      band = "t6";
      dur = 7.2 + ((nm - 605) / 39) * 2.2;
    } else if (nm >= 555) {
      band = "t5";
      dur = 6.0 + ((nm - 555) / 49) * 1.8;
    } else if (nm >= 490) {
      band = "t4";
      dur = 2.8 + ((nm - 490) / 64) * 0.8;
    } else if (nm >= 435) {
      band = "t3";
      dur = 3.8 + ((nm - 435) / 54) * 1.2;
    } else if (nm >= 390) {
      band = "t2";
      dur = 2.1 + ((nm - 390) / 44) * 0.6;
    } else {
      band = "t1";
      dur = 1.6 + ((nm - 360) / 29) * 0.4;
    }
    return {
      band: band,
      size: Math.round(132 + u * 144) + "px",
      dur: dur.toFixed(2) + "s",
      opacity: (0.24 - u * 0.06).toFixed(3),
      opacityDark: (0.30 - u * 0.08).toFixed(3)
    };
  }

  function compute(pos, isDark) {
    var p = clampPos(pos);
    var nm = 360 + p;
    var u = p / MAX;
    var grain = grainSpecForNm(nm, u);
    var specZone = nm >= 560 ? "warm" : "cool";
    var scriptWght = nm >= 560
      ? Math.round(400 + ((nm - 560) / 140) * 55)
      : Math.round(320 + ((nm - 360) / 200) * 80);
    var scriptWghtBold = Math.round(580 + u * 120);
    var leadingMult = Math.max(0.95, Math.min(1.03, 0.95 + ((nm - 360) / 306) * 0.05)).toFixed(3);
    var wordSpacing = ((nm - 666) * 0.00012).toFixed(4) + "em";
    var cjkTracking = (((nm - 560) / MAX) * 0.055).toFixed(4) + "em";
    var H = posToHue(p);
    var H2 = (H + 120) % 360;
    var H3 = (H + 240) % 360;
    if (isDark) {
      var v1 = oklchHex(0.765, 0.155, H);
      var v2 = oklchHex(0.765, 0.155, H2);
      var v3 = oklchHex(0.765, 0.155, H3);
      return {
        pos: p, nm: nm, hue: H,
        grainBand: grain.band,
        grainSize: grain.size,
        grainDur: grain.dur,
        grainOpacity: grain.opacity,
        grainOpacityDark: grain.opacityDark,
        specZone: specZone,
        scriptWght: scriptWght,
        scriptWghtBold: scriptWghtBold,
        leadingMult: leadingMult,
        wordSpacing: wordSpacing,
        cjkTracking: cjkTracking,
        canvas: "#000000",
        surface: "#0f1216",
        elevated: "#181d24",
        ink: "#e6eaf0",
        muted: "#9aa5b4",
        border: "#323b48",
        hairline: "#1f252e",
        accent: v1,
        accent2: v2,
        accent3: v3,
        onAccent: oklchHex(0.160, 0.025, H),
        codeBg: "#11151b",
        codeBorder: "#2e3744",
        codeInk: "#dce3ec",
        scrollThumb: "#64748b"
      };
    }
    var l1 = oklchHex(0.475, 0.165, H);
    var l2 = oklchHex(0.475, 0.165, H2);
    var l3 = oklchHex(0.475, 0.165, H3);
    return {
      pos: p, nm: nm, hue: H,
      grainBand: grain.band,
      grainSize: grain.size,
      grainDur: grain.dur,
      grainOpacity: grain.opacity,
      grainOpacityDark: grain.opacityDark,
      specZone: specZone,
      scriptWght: scriptWght,
      scriptWghtBold: scriptWghtBold,
      leadingMult: leadingMult,
      wordSpacing: wordSpacing,
      cjkTracking: cjkTracking,
      canvas: "#ffffff",
      surface: "#f6f7f9",
      elevated: "#eceff3",
      ink: "#11151c",
      muted: "#4e5866",
      border: "#bcc4cf",
      hairline: "#dde2e8",
      accent: l1,
      accent2: l2,
      accent3: l3,
      onAccent: oklchHex(0.990, 0.005, H),
      codeBg: "#f2f4f7",
      codeBorder: "#c5ccd6",
      codeInk: "#161c26",
      scrollThumb: "#94a3b8"
    };
  }

  function apply(pos, isDark) {
    var tok = compute(pos, isDark);
    var style = document.documentElement.style;
    style.setProperty("--sp-nm", String(tok.nm));
    style.setProperty("--sp-grain-size", tok.grainSize);
    style.setProperty("--sp-grain-dur", tok.grainDur);
    style.setProperty("--sp-grain-opacity", tok.grainOpacity);
    style.setProperty("--sp-grain-opacity-dark", tok.grainOpacityDark);
    style.setProperty("--sp-script-wght", String(tok.scriptWght));
    style.setProperty("--sp-script-wght-bold", String(tok.scriptWghtBold));
    style.setProperty("--sp-leading-mult", tok.leadingMult);
    style.setProperty("--sp-word-spacing", tok.wordSpacing);
    style.setProperty("--sp-cjk-tracking", tok.cjkTracking);
    style.setProperty("--sp-canvas", tok.canvas);
    style.setProperty("--sp-surface", tok.surface);
    style.setProperty("--sp-elevated", tok.elevated);
    style.setProperty("--sp-ink", tok.ink);
    style.setProperty("--sp-muted", tok.muted);
    style.setProperty("--sp-border", tok.border);
    style.setProperty("--sp-hairline", tok.hairline);
    style.setProperty("--sp-accent", tok.accent);
    style.setProperty("--sp-accent-2", tok.accent2);
    style.setProperty("--sp-accent-3", tok.accent3);
    style.setProperty("--sp-on-accent", tok.onAccent);
    style.setProperty("--sp-code-bg", tok.codeBg);
    style.setProperty("--sp-code-border", tok.codeBorder);
    style.setProperty("--sp-code-ink", tok.codeInk);
    style.setProperty("--sp-scroll-thumb", tok.scrollThumb);
    syncPlateFilters(tok.hue, isDark);
    document.documentElement.setAttribute("data-stoch-spectrum", String(tok.nm));
    document.documentElement.setAttribute("data-stoch-spec-zone", tok.specZone);
    document.documentElement.setAttribute("data-stoch-grain", tok.grainBand);
    return tok;
  }

  window.__stochSpectrum = {
    MIN: MIN,
    MAX: MAX,
    DEFAULT_POS: DEFAULT_POS,
    STORAGE_KEY: STORAGE_KEY,
    posToNm: posToNm,
    posToHue: posToHue,
    oklchHex: oklchHex,
    syncPlateFilters: syncPlateFilters,
    readPos: readPos,
    writePos: writePos,
    clearPos: clearPos,
    compute: compute,
    apply: apply
  };

  try {
    var oldTheme = localStorage.getItem("mdbook-theme");
    if (oldTheme && Object.prototype.hasOwnProperty.call(LEGACY, oldTheme)) {
      var mapped = LEGACY[oldTheme];
      localStorage.setItem("mdbook-theme", mapped.mode);
      if (localStorage.getItem(STORAGE_KEY) === null) {
        localStorage.setItem(STORAGE_KEY, String(mapped.pos));
      }
    }
  } catch (e) {}
})();
