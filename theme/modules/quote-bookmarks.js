(function () {
  "use strict";
  var S = window.__stochShell;
  if (!S) return;

  var BM_KEY = "stoch-bookmarks-v1";
  var HL_KEY = "stoch-highlights-v1";
  var AUTOPSY_KEY = "stoch-autopsies-v1";
  var MAX_ITEMS = 200;
  var ALLOWED_LANGS = (function () {
    var m = Object.create(null), list = S.langs || window.__stochLangs || ["en", "pt-BR", "es", "zh-CN", "hi", "ru", "ar", "af", "fr", "it", "de", "ja"];
    for (var i = 0; i < list.length; i++) m[Array.isArray(list[i]) ? list[i][0] : list[i]] = 1;
    return m;
  })();
  var SAFE_PAGE_FILE_RE = /^[a-z0-9][a-z0-9._-]*\.html$/i;
  var SAFE_FRAGMENT_RE = /^#(?:[a-zA-Z0-9._:-]+|:~:text=[a-zA-Z0-9%._,~()'!*+-]+)$/;

  function sanitizeFragment(frag) {
    if (frag === undefined || frag === null || frag === "") return "";
    if (typeof frag !== "string") return null;
    if (/javascript:|\/\//i.test(frag)) return null;
    return SAFE_FRAGMENT_RE.test(frag) ? frag : null;
  }

  function hasUnsafeProtoKey(obj) {
    if (!obj || typeof obj !== "object") return false;
    return Object.prototype.hasOwnProperty.call(obj, "__proto__") ||
      Object.prototype.hasOwnProperty.call(obj, "constructor") ||
      Object.prototype.hasOwnProperty.call(obj, "prototype");
  }

  var AUTOPSY_ROOMS = Object.assign(Object.create(null), { "": 1, general: 1, S1: 1, S2: 1, S3: 1, S4: 1, S5: 1, S6: 1, S7: 1 });
  var AUTOPSY_SITES = Object.assign(Object.create(null), { T1: 1, T2: 1, T3: 1, T4: 1, T5: 1, T6: 1, T7: 1 });
  var AUTOPSY_FALSIFIERS = Object.assign(Object.create(null), { F1: 1, F2: 1, F3: 1, F4: 1, F5: 1 });
  var AUTOPSY_REFUSALS = Object.assign(Object.create(null), { R1: 1, R2: 1, R3: 1, CARE: 1, FPIC: 1, "CARE/FPIC": 1 });
  var SHA256_RE = /^[0-9a-f]{64}$/i;

  function sanitizeFoldSnapshot(raw) {
    if (raw === null) return null;
    if (!raw || typeof raw !== "object" || Array.isArray(raw) || hasUnsafeProtoKey(raw)) return undefined;
    var csvSha = raw.csvSha256 === undefined ? "" : raw.csvSha256;
    if (typeof csvSha !== "string" || (csvSha !== "" && !SHA256_RE.test(csvSha))) return undefined;
    if (!Number.isSafeInteger(raw.steps) || raw.steps < 0 || raw.steps > 256) return undefined;
    if (typeof raw.bindingAxis !== "string" || raw.bindingAxis.length > 64) return undefined;
    if (typeof raw.absorbed !== "boolean") return undefined;
    var numStrFields = ["sEpi", "sVital", "sGov", "thetaBasin", "ruinStep", "terminalReserve"];
    var out = {
      csvSha256: csvSha.toLowerCase(),
      steps: raw.steps,
      bindingAxis: raw.bindingAxis,
      absorbed: raw.absorbed
    };
    for (var fi = 0; fi < numStrFields.length; fi++) {
      var fk = numStrFields[fi], fv = raw[fk];
      if (typeof fv === "number") {
        if (!Number.isSafeInteger(fv)) return undefined;
        out[fk] = String(fv);
      } else if (typeof fv === "string" && /^-?\d{1,20}$/.test(fv)) {
        out[fk] = fv;
      } else {
        return undefined;
      }
    }
    return out;
  }

  function sanitizeImportedRecord(raw, kind) {
    if (!raw || typeof raw !== "object" || Array.isArray(raw) || hasUnsafeProtoKey(raw)) return null;
    if (typeof raw.id !== "string" || !raw.id || raw.id.length > 128) return null;
    if (kind === "autopsy") {
      if (raw.schema === "stoch-commit-v1") {
        if (typeof raw.sha256 !== "string" || !SHA256_RE.test(raw.sha256)) return null;
        if (raw.room !== undefined && (typeof raw.room !== "string" || !AUTOPSY_ROOMS[raw.room])) return null;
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
      if (!Array.isArray(raw.sites) || raw.sites.length > 16 || !raw.sites.every(function (s) { return typeof s === "string" && !!AUTOPSY_SITES[s]; })) return null;
      if (typeof raw.sha256 !== "string" || (raw.sha256 !== "" && !SHA256_RE.test(raw.sha256))) return null;
      for (var pi = 0; pi < 3; pi++) {
        var pk = "p" + (pi + 1);
        if (raw[pk] !== undefined && (typeof raw[pk] !== "string" || raw[pk].length > 4000)) return null;
      }
      if (raw.sealedAt !== undefined && (typeof raw.sealedAt !== "string" || raw.sealedAt.length > 64)) return null;
      if (raw.anchors !== undefined && (!Array.isArray(raw.anchors) || raw.anchors.length > 32 || !raw.anchors.every(function (a) { return typeof a === "string" && a.length <= 64; }))) return null;
      if (raw.room !== undefined && (typeof raw.room !== "string" || !AUTOPSY_ROOMS[raw.room])) return null;
      if (raw.caseId !== undefined && (typeof raw.caseId !== "string" || raw.caseId.length > 128)) return null;
      if (raw.alias !== undefined && (typeof raw.alias !== "string" || raw.alias.length > 128)) return null;
      if (raw.falsifiers !== undefined && (!Array.isArray(raw.falsifiers) || raw.falsifiers.length > 10 || !raw.falsifiers.every(function (f) { return typeof f === "string" && !!AUTOPSY_FALSIFIERS[f]; }))) return null;
      if (raw.refusals !== undefined && (!Array.isArray(raw.refusals) || raw.refusals.length > 10 || !raw.refusals.every(function (r) { return typeof r === "string" && !!AUTOPSY_REFUSALS[r]; }))) return null;
      var foldSnap;
      if (raw.indicatorFold !== undefined) {
        foldSnap = sanitizeFoldSnapshot(raw.indicatorFold);
        if (foldSnap === undefined) return null;
      }
      var reopenings = [];
      if (raw.reopenings !== undefined) {
        if (!Array.isArray(raw.reopenings) || raw.reopenings.length > 64) return null;
        for (var ri = 0; ri < raw.reopenings.length; ri++) {
          var rp = raw.reopenings[ri];
          if (!rp || typeof rp !== "object" || Array.isArray(rp) || hasUnsafeProtoKey(rp) || typeof rp.at !== "string" || rp.at.length > 64 || typeof rp.note !== "string" || rp.note.length > 2000) return null;
          if (rp.sha256 !== undefined && (typeof rp.sha256 !== "string" || (rp.sha256 !== "" && !SHA256_RE.test(rp.sha256)))) return null;
          var rpOut = { at: rp.at, note: rp.note };
          if (rp.sha256 !== undefined) rpOut.sha256 = rp.sha256.toLowerCase();
          reopenings.push(rpOut);
        }
      }
      var recOut = {
        id: raw.id,
        title: raw.title,
        p1: typeof raw.p1 === "string" ? raw.p1 : "",
        p2: typeof raw.p2 === "string" ? raw.p2 : "",
        p3: typeof raw.p3 === "string" ? raw.p3 : "",
        sites: raw.sites.slice(),
        sealedAt: typeof raw.sealedAt === "string" ? raw.sealedAt : "",
        sha256: raw.sha256.toLowerCase(),
        reopenings: reopenings
      };
      if (raw.schema !== undefined) recOut.schema = raw.schema;
      if (raw.room !== undefined) recOut.room = raw.room;
      if (raw.caseId !== undefined) recOut.caseId = raw.caseId;
      if (raw.alias !== undefined) recOut.alias = raw.alias;
      if (raw.falsifiers !== undefined) recOut.falsifiers = raw.falsifiers.slice();
      if (raw.refusals !== undefined) recOut.refusals = raw.refusals.slice();
      if (raw.indicatorFold !== undefined) recOut.indicatorFold = foldSnap;
      if (raw.anchors !== undefined) recOut.anchors = raw.anchors.slice();
      return recOut;
    }
    if (typeof raw.lang !== "string" || !ALLOWED_LANGS[raw.lang]) return null;
    if (typeof raw.pageFile !== "string" || !SAFE_PAGE_FILE_RE.test(raw.pageFile)) return null;
    var frag = sanitizeFragment(raw.fragment);
    if (frag === null) return null;
    if (kind === "bm" && raw.type !== "page" && raw.type !== "quote") return null;
    var optStr = ["chapterTitle", "orderTag", "quote", "note", "createdAt"];
    for (var si = 0; si < optStr.length; si++) {
      if (raw[optStr[si]] !== undefined && typeof raw[optStr[si]] !== "string") return null;
    }
    var clean = {
      id: raw.id,
      lang: raw.lang,
      pageFile: raw.pageFile,
      fragment: frag,
      chapterTitle: raw.chapterTitle || "",
      quote: raw.quote || "",
      createdAt: raw.createdAt || ""
    };
    if (kind === "bm") {
      clean.type = raw.type;
      clean.orderTag = raw.orderTag || "";
    } else {
      clean.note = raw.note || "";
    }
    return clean;
  }

  var SOCIAL_CHANNELS = [["x", "X"], ["linkedin", "LinkedIn"], ["whatsapp", "WhatsApp"], ["bluesky", "Bluesky"]];
  var BM_FILTERS = {
    all: ["bmFilterAll", "All"],
    quotes: ["filterQuotes", "Excerpts"],
    pages: ["filterPages", "Chapters"],
    hl: ["filterHl", "Highlights"]
  };

  var state = {
    barEl: null, barBmBtn: null, activeQuote: null,
    bmDlg: null, bmListEl: null, bmPageBtn: null, bmCountEl: null, bmFilter: "all"
  };

  function svgIcon(kind) {
    var s = S.svgEl("svg", { viewBox: "0 0 24 24", width: "16", height: "16", fill: "none", stroke: "currentColor", "stroke-width": "1.9", "stroke-linecap": "round", "stroke-linejoin": "round", "aria-hidden": "true" });
    var paths = {
      card: [S.svgEl("rect", { x: "3", y: "4", width: "18", height: "16", rx: "2" }), S.svgEl("path", { d: "M7 9h10M7 13h7M7 16.5h4" })],
      copy: [S.svgEl("rect", { x: "9", y: "9", width: "11", height: "11", rx: "2" }), S.svgEl("path", { d: "M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1" })],
      check: [S.svgEl("path", { d: "M5 12.5l4.5 4.5L19 7.5", "stroke-width": "2.2" })],
      bookmark: [S.svgEl("path", { d: "M6 3h12a1 1 0 0 1 1 1v17l-7-4.2L5 21V4a1 1 0 0 1 1-1z" })],
      bookmarkFilled: [S.svgEl("path", { d: "M6 3h12a1 1 0 0 1 1 1v17l-7-4.2L5 21V4a1 1 0 0 1 1-1z", fill: "currentColor" })],
      hl: [S.svgEl("path", { d: "M15 4l5 5-9.5 9.5H5.5v-5L15 4zM4 20h16" })],
      cite: [S.svgEl("path", { d: "M7 7h4v5H8a3 3 0 0 1-3 3M15 7h4v5h-3a3 3 0 0 1-3 3" })],
      download: [S.svgEl("path", { d: "M12 4v11m0 0l-4-4m4 4l4-4M4 19h16" })],
      share: [S.svgEl("circle", { cx: "18", cy: "5", r: "2.5" }), S.svgEl("circle", { cx: "6", cy: "12", r: "2.5" }), S.svgEl("circle", { cx: "18", cy: "19", r: "2.5" }), S.svgEl("path", { d: "M8.2 10.9l7.6-4.4M8.2 13.1l7.6 4.4" })]
    };
    if (kind === "x" || kind === "linkedin" || kind === "bluesky") {
      s.setAttribute("fill", "currentColor");
      s.setAttribute("stroke", "none");
      var dMap = {
        x: "M18.24 3H21l-6.52 7.45L22 21h-5.9l-4.62-6.05L6.2 21H3.43l6.97-7.97L2 3h6.05l4.18 5.53L18.24 3zm-1.04 16.2h1.64L7.1 4.7H5.35L17.2 19.2z",
        linkedin: "M5.5 3.5a2 2 0 1 1 0 4 2 2 0 0 1 0-4zM3.8 9h3.4v11H3.8V9zm5.8 0h3.2v1.5h.05c.45-.85 1.54-1.75 3.18-1.75 3.4 0 4.02 2.24 4.02 5.15V20h-3.4v-5.3c0-1.26-.02-2.88-1.76-2.88-1.76 0-2.03 1.37-2.03 2.79V20H9.6V9z",
        bluesky: "M12 10.9c-1.1-2.1-3.9-6-6.6-7.8C3 1.5 2 2 2 3.7c0 1.4.8 6.4 1.3 7.5 1.7 3.9 5.5 4.8 7.5 4.4-2.5.4-5.7 1.4-3.7 5.2 2.2 3.8 4.2-.8 4.9-2.8.7 2 2.7 6.6 4.9 2.8 2-3.8-1.2-4.8-3.7-5.2 2 .4 5.8-.5 7.5-4.4.5-1.1 1.3-6.1 1.3-7.5 0-1.7-1-2.2-3.4-.6-2.7 1.8-5.5 5.7-6.6 7.8z"
      };
      s.appendChild(S.svgEl("path", { d: dMap[kind] }));
    } else if (kind === "whatsapp") {
      s.appendChild(S.svgEl("path", { d: "M12 3a9 9 0 0 0-7.82 13.45L3 21l4.68-1.15A9 9 0 1 0 12 3z" }));
      s.appendChild(S.svgEl("path", { d: "M9.3 8.8c-.2-.4-.4-.4-.6-.4h-.5c-.2 0-.5.1-.7.4-.2.3-.9.9-.9 2.2s.9 2.6 1 2.7c.1.2 1.8 2.8 4.4 3.8 2.1.8 2.6.7 3 .6.5-.1 1.5-.6 1.7-1.2.2-.6.2-1.1.1-1.2-.1-.1-.2-.2-.5-.3l-1.5-.7c-.2-.1-.4-.1-.6.1-.2.3-.7.8-.8.9-.1.2-.3.2-.6.1-.3-.1-1.2-.4-2.3-1.4-.8-.7-1.4-1.6-1.6-1.9-.2-.3 0-.4.1-.6.1-.1.3-.3.4-.5.1-.1.2-.3.2-.5.1-.1 0-.3 0-.5l-.7-1.6z" }));
    } else if (paths[kind]) {
      for (var i = 0; i < paths[kind].length; i++) s.appendChild(paths[kind][i]);
    }
    return s;
  }

  function isSelectable(node, mainEl) {
    if (!node || !mainEl) return false;
    var el = node.nodeType === 3 ? node.parentElement : node;
    if (!el || !mainEl.contains(el) || S.isEditableTarget(el)) return false;
    return !(el.closest && el.closest("button, a.clip-button, .clip-button, .stoch-svg-zoom-btn, .stoch-plate-zoom-btn, .stoch-quote-bar, .stoch-eq-tools, dialog, nav, pre, code, svg, script, style, #mdbook-menu-bar, #mdbook-sidebar"));
  }

  function flattenClone(rootNode) {
    var blocks = { P: 1, BLOCKQUOTE: 1, LI: 1, H1: 1, H2: 1, H3: 1, H4: 1, H5: 1, H6: 1, DT: 1, DD: 1, FIGCAPTION: 1, DIV: 1, TR: 1 };
    var out = [];
    (function walk(node) {
      if (!node) return;
      if (node.nodeType === 3) { out.push(node.nodeValue || ""); return; }
      if (node.nodeType !== 1) return;
      var tag = (node.tagName || "").toUpperCase();
      if (tag === "BR") { out.push("\n"); return; }
      if (tag === "MJX-CONTAINER") {
        var mml = node.querySelector("mjx-assistive-mml");
        out.push(mml ? (mml.textContent || "") : (node.textContent || ""));
        return;
      }
      if (blocks[tag] && out.length) out.push("\n\n");
      for (var c = node.firstChild; c; c = c.nextSibling) walk(c);
      if (blocks[tag] && out.length) out.push("\n\n");
    })(rootNode);
    var lines = out.join("").split(/\r?\n/), clean = [];
    for (var i = 0; i < lines.length; i++) {
      var ln = lines[i].replace(/\s+/g, " ").trim();
      if (ln) clean.push(ln);
      else if (clean.length && clean[clean.length - 1] !== "") clean.push("");
    }
    while (clean.length && clean[clean.length - 1] === "") clean.pop();
    return clean.join("\n").replace(/\n{3,}/g, "\n\n").trim();
  }

  function trimAtWord(text, limit) {
    if (!text || text.length <= limit) return { text: text || "", clipped: false };
    var slice = text.slice(0, limit);
    var br = Math.max(slice.lastIndexOf(" "), slice.lastIndexOf("\n"));
    if (br > Math.floor(limit * 0.55)) slice = slice.slice(0, br);
    return { text: slice.replace(/[,;:\-\s]+$/g, "") + "…", clipped: true };
  }

  function extractQuote(sel, mainEl) {
    if (!sel || sel.isCollapsed || !sel.rangeCount || !mainEl) return null;
    var range = sel.getRangeAt(0);
    if (!range || !isSelectable(range.startContainer, mainEl) || !isSelectable(range.endContainer, mainEl)) return null;
    var box = document.createElement("div");
    box.appendChild(range.cloneContents());
    var drop = box.querySelectorAll("button, .clip-button, .stoch-svg-zoom-btn, .stoch-plate-zoom-btn, .stoch-eq-tools, script, style, svg");
    for (var i = 0; i < drop.length; i++) if (drop[i].parentNode) drop[i].parentNode.removeChild(drop[i]);
    var text = flattenClone(box);
    var lang = S.getCurrentLang();
    var minChars = (lang === "zh-CN" || lang === "ja") ? 6 : 12;
    if (text.replace(/\s+/g, "").length < minChars) return null;
    var full = trimAtWord(text, 1200);
    var card = trimAtWord(full.text, 520);
    return { fullText: full.text, cardText: card.text, clipped: card.clipped };
  }

  function pageMeta(mainEl) {
    var brand = S.mt("brandTitle", "Stochology");
    var h1 = (mainEl || document).querySelector("h1") || document.querySelector("main h1");
    var title = h1 ? S.normalizeMathText(S.extractRenderedText(h1)).replace(/\s+/g, " ").trim() : (document.title || brand).replace(/\s*-\s*(?:Stochology|Estocologia|Estocología|矢的学|स्तोकोलॉजी|Стохология|الستوخولوجيا|Stogologie|Stochologie|Stocologia|ストコロジー).*$/i, "").trim();
    var orderTag = "";
    var bqs = (mainEl || document).querySelectorAll("blockquote");
    for (var i = 0; i < bqs.length; i++) {
      var bqTxt = (bqs[i].textContent || "").replace(/\s+/g, " ");
      var m = bqTxt.match(/\b(S[1-7]R[1-5])\b/i);
      if (m && (/(?:Quotient\s+|T[1-7]\*|\(\s*[0-3]\s*,\s*[0-3]\s*,\s*[0-3]\s*\))/i.test(bqTxt))) {
        var sigM = bqTxt.match(/\(\s*[0-3]\s*,\s*[0-3]\s*,\s*[0-3]\s*\)/g);
        orderTag = m[1].toUpperCase() + (sigM ? " · " + sigM.join(", ") : "");
        break;
      }
    }
    var lang = S.getCurrentLang();
    return {
      chapterTitle: title || brand,
      orderTag: orderTag,
      lang: lang,
      dir: document.documentElement.getAttribute("dir") === "rtl" ? "rtl" : "ltr",
      siteLabel: lang === "en" ? "stochology.org" : "stochology.org/" + lang
    };
  }

  function publicUrl(lang, pageFile, frag) {
    return "https://stochology.org/" + (lang === "en" ? "" : lang + "/") + pageFile + (frag || "");
  }

  function deepUrl(quoteText) {
    var base = (window.location && (window.location.protocol === "http:" || window.location.protocol === "https:"))
      ? (window.location.origin + window.location.pathname)
      : publicUrl(S.getCurrentLang(), S.getCurrentPageFile());
    var s = String(quoteText || "").trim();
    if (!s || s.indexOf("\n") !== -1) return base;
    var w = s.split(/\s+/);
    if (w.length >= 6) {
      var h = w.slice(0, 4).join(" "), tail = w.slice(-4).join(" ");
      if (!/[$\u2026]/.test(h + tail)) {
        var enc = function (x) { return encodeURIComponent(x).replace(/-/g, "%2D"); };
        return base + "#:~:text=" + enc(h) + "," + enc(tail);
      }
    }
    return base;
  }

  function shareCaption(snap, maxLen) {
    var body = trimAtWord(snap.fullText.replace(/\s*\n+\s*/g, " "), maxLen || 220).text;
    return "“" + body + "” — " + snap.meta.chapterTitle + " · " + S.mt("brandTitle", "Stochology");
  }

  function socialUrls(snap) {
    var u = encodeURIComponent(snap.url);
    return {
      x: "https://x.com/intent/tweet?text=" + encodeURIComponent(shareCaption(snap, 210)) + "&url=" + u,
      linkedin: "https://www.linkedin.com/sharing/share-offsite/?url=" + u,
      whatsapp: "https://wa.me/?text=" + encodeURIComponent(shareCaption(snap, 380) + "\n" + snap.url),
      bluesky: "https://bsky.app/intent/compose?text=" + encodeURIComponent(shareCaption(snap, 220) + "\n" + snap.url)
    };
  }

  // --- Local Storage: Bookmarks + CSS Custom Highlights ---
  function readStore(key) {
    var p = S.readJson ? S.readJson(key, []) : [];
    return Array.isArray(p) ? p : [];
  }

  function writeStore(key, list) {
    var capped = (list || []).slice(0, MAX_ITEMS);
    if (S.writeJson) S.writeJson(key, capped);
    else try { if (window.localStorage) window.localStorage.setItem(key, JSON.stringify(capped)); } catch (e) {}
    syncBmIndicators();
    return capped;
  }

  function readBookmarks() { return readStore(BM_KEY); }
  function readHighlights() { return readStore(HL_KEY); }

  function findHeadingIdBefore(range) {
    var el = range && range.startContainer ? (range.startContainer.nodeType === 3 ? range.startContainer.parentElement : range.startContainer) : null;
    var headings = document.querySelectorAll("main h2[id], main h3[id]");
    var best = "";
    for (var i = 0; i < headings.length; i++) {
      if (el && (headings[i].compareDocumentPosition(el) & 4)) best = headings[i].id;
    }
    return best;
  }

  function locateQuoteRangeInMain(quoteText) {
    var mainEl = document.querySelector("main");
    if (!mainEl || !quoteText) return null;
    var needle = String(quoteText).replace(/\s+/g, " ").trim();
    if (needle.length < 8) return null;
    var BLOCK_RE = /^(?:P|BLOCKQUOTE|LI|H[1-6]|DT|DD|FIGCAPTION|DIV|TR|SECTION|ARTICLE)$/;
    function blockOf(node) {
      var el = node && node.parentElement;
      while (el && el !== mainEl) {
        if (BLOCK_RE.test(el.tagName || "")) return el;
        el = el.parentElement;
      }
      return mainEl;
    }
    var SKIP_SEL = "button, .clip-button, .stoch-svg-zoom-btn, .stoch-plate-zoom-btn, .stoch-eq-tools, script, style, svg";
    var normStr = "";
    var posNode = [], posStart = [], posEnd = [];
    var prevWasSpace = false, prevBlock = null;
    function pushChars(txt, node, startFn, endFn, blk) {
      if (!txt) return;
      if (prevBlock && blk !== prevBlock && normStr.length > 0 && !prevWasSpace) {
        normStr += " ";
        posNode.push(node); posStart.push(startFn(0)); posEnd.push(endFn(0));
        prevWasSpace = true;
      }
      prevBlock = blk;
      for (var j = 0; j < txt.length; j++) {
        var ch = txt.charAt(j);
        if (/\s/.test(ch)) {
          if (normStr.length > 0) {
            if (!prevWasSpace) {
              normStr += " ";
              posNode.push(node); posStart.push(startFn(j)); posEnd.push(endFn(j));
              prevWasSpace = true;
            } else if (posNode[posNode.length - 1] === node && typeof endFn(j) === "number") {
              posEnd[posEnd.length - 1] = endFn(j);
            }
          }
        } else {
          normStr += ch;
          posNode.push(node); posStart.push(startFn(j)); posEnd.push(endFn(j));
          prevWasSpace = false;
        }
      }
    }
    function walk(node) {
      if (!node) return;
      if (node.nodeType === 3) {
        var p = node.parentElement;
        if (p && p.closest && p.closest(SKIP_SEL)) return;
        pushChars(node.nodeValue || "", node, function (j) { return j; }, function (j) { return j + 1; }, blockOf(node));
        return;
      }
      if (node.nodeType !== 1) return;
      var tag = (node.tagName || "").toUpperCase();
      if (node.matches && node.matches(SKIP_SEL)) return;
      if (tag === "MJX-CONTAINER" && node.parentNode && node.parentNode.childNodes) {
        var mml = node.querySelector ? node.querySelector("mjx-assistive-mml") : null;
        var mTxt = mml ? (mml.textContent || "") : (node.textContent || "");
        var cIdx = Array.prototype.indexOf.call(node.parentNode.childNodes, node);
        if (cIdx >= 0 && mTxt) {
          pushChars(mTxt, node.parentNode, function () { return cIdx; }, function () { return cIdx + 1; }, blockOf(node));
        }
        return;
      }
      for (var c = node.firstChild; c; c = c.nextSibling) walk(c);
    }
    if (mainEl.firstChild !== undefined) {
      walk(mainEl);
    } else if (typeof document.createTreeWalker === "function") {
      var walker = document.createTreeWalker(mainEl, NodeFilter.SHOW_TEXT, {
        acceptNode: function (n) {
          if (!n.nodeValue) return NodeFilter.FILTER_REJECT;
          if (n.parentElement && n.parentElement.closest && n.parentElement.closest("mjx-container, " + SKIP_SEL)) return NodeFilter.FILTER_REJECT;
          return NodeFilter.FILTER_ACCEPT;
        }
      });
      var wn;
      while ((wn = walker.nextNode())) {
        pushChars(wn.nodeValue, wn, function (j) { return j; }, function (j) { return j + 1; }, blockOf(wn));
      }
    }
    var idx = normStr.indexOf(needle);
    if (idx === -1) return null;
    var endIdx = idx + needle.length - 1;
    if (endIdx >= posNode.length) return null;
    try {
      var r = document.createRange();
      r.setStart(posNode[idx], posStart[idx]);
      r.setEnd(posNode[endIdx], posEnd[endIdx]);
      return r;
    } catch (e) { return null; }
  }

  function applyPageHighlights() {
    if (typeof window.Highlight !== "function" || !window.CSS || !window.CSS.highlights) return;
    var list = readHighlights();
    var lang = S.getCurrentLang(), page = S.getCurrentPageFile();
    var ranges = [];
    for (var i = 0; i < list.length; i++) {
      if (list[i].lang === lang && list[i].pageFile === page) {
        var r = locateQuoteRangeInMain(list[i].quote);
        if (r) ranges.push(r);
      }
    }
    if (ranges.length) {
      var hl = new window.Highlight();
      for (var k = 0; k < ranges.length; k++) hl.add(ranges[k]);
      window.CSS.highlights.set("stoch-hl", hl);
    } else {
      window.CSS.highlights.delete("stoch-hl");
    }
  }

  function toggleStoreItem(storeKey, matchFn, buildItem, savedMsg, removedMsg, afterFn) {
    var list = readStore(storeKey);
    var idx = list.findIndex(matchFn);
    var added = idx === -1;
    if (added) list.unshift(buildItem());
    else list.splice(idx, 1);
    writeStore(storeKey, list);
    if (afterFn) afterFn();
    S.announceStatus(S.mt.apply(null, added ? savedMsg : removedMsg));
    return added;
  }

  function isPageBm(list, _lang, page) {
    return list.some(function (x) { return x.type === "page" && x.pageFile === page; });
  }

  function isQuoteBm(list, lang, page, q) {
    return list.some(function (x) { return x.type === "quote" && x.lang === lang && x.pageFile === page && x.quote === q; });
  }

  function addHighlightFromSelection(snap) {
    if (!snap || !snap.fullText) return;
    var lang = S.getCurrentLang(), page = S.getCurrentPageFile();
    return toggleStoreItem(
      HL_KEY,
      function (x) { return x.lang === lang && x.pageFile === page && x.quote === snap.fullText; },
      function () {
        var sel = window.getSelection ? window.getSelection() : null;
        var hid = sel && sel.rangeCount ? findHeadingIdBefore(sel.getRangeAt(0)) : "";
        var frag = deepUrl(snap.fullText).split("#")[1];
        return {
          id: "hl-" + Date.now() + "-" + Math.random().toString(36).slice(2, 6),
          lang: lang, pageFile: page, fragment: frag ? ("#" + frag) : (hid ? "#" + hid : ""),
          chapterTitle: snap.meta ? snap.meta.chapterTitle : S.mt("brandTitle", "Stochology"),
          quote: snap.fullText, note: "", createdAt: new Date().toISOString()
        };
      },
      ["savedBm", "Saved"], ["removedBm", "Removed"], applyPageHighlights
    );
  }

  function togglePageBookmark() {
    var lang = S.getCurrentLang(), page = S.getCurrentPageFile();
    return toggleStoreItem(
      BM_KEY,
      function (x) { return x.type === "page" && x.pageFile === page; },
      function () {
        var meta = pageMeta(), headings = document.querySelectorAll("main h2[id], main h3[id]"), frag = "";
        for (var i = 0; i < headings.length; i++) {
          if (headings[i].getBoundingClientRect().top <= 140) frag = "#" + headings[i].id;
          else break;
        }
        return { id: "bm-" + Date.now(), type: "page", lang: lang, pageFile: page, fragment: frag, chapterTitle: meta.chapterTitle, orderTag: meta.orderTag, quote: "", createdAt: new Date().toISOString() };
      },
      ["chapterSaved", "Chapter bookmarked"], ["removedBm", "Bookmark removed"], renderBmList
    );
  }

  function toggleQuoteBookmark(snap) {
    if (!snap || !snap.fullText) return false;
    var lang = (snap.meta && snap.meta.lang) || S.getCurrentLang(), page = S.getCurrentPageFile();
    return toggleStoreItem(
      BM_KEY,
      function (x) { return x.type === "quote" && x.lang === lang && x.pageFile === page && x.quote === snap.fullText; },
      function () {
        var hash = snap.url.indexOf("#") !== -1 ? snap.url.slice(snap.url.indexOf("#")) : "";
        return { id: "bm-" + Date.now(), type: "quote", lang: lang, pageFile: page, fragment: hash, chapterTitle: snap.meta.chapterTitle, orderTag: snap.meta.orderTag, quote: snap.fullText, createdAt: new Date().toISOString() };
      },
      ["savedBm", "Bookmarked"], ["removedBm", "Bookmark removed"], renderBmList
    );
  }

  function syncBmBtn(btn, saved, withLabel, keys) {
    if (!btn) return;
    var k = keys || ["savedBm", "saveBm", "Bookmarked", "Bookmark"];
    btn.classList.toggle("is-bookmarked", !!saved);
    btn.setAttribute("aria-pressed", saved ? "true" : "false");
    var tip = S.mt(saved ? k[0] : k[1], saved ? k[2] : k[3]);
    btn.title = tip;
    btn.setAttribute("aria-label", tip);
    var oldSvg = btn.querySelector("svg");
    var nextSvg = svgIcon(saved ? "bookmarkFilled" : "bookmark");
    if (oldSvg && oldSvg.parentNode) oldSvg.parentNode.replaceChild(nextSvg, oldSvg);
    if (withLabel) {
      var lbl = btn.querySelector(".stoch-quote-btn-label");
      if (lbl) lbl.textContent = tip;
    }
  }

  function syncBmIndicators() {
    var bms = readBookmarks(), hls = readHighlights();
    var total = bms.length + hls.length;
    var pageSaved = isPageBm(bms, S.getCurrentLang(), S.getCurrentPageFile());
    var badge = document.querySelector("#stoch-bookmarks-toggle .stoch-bm-badge");
    var tgl = document.getElementById("stoch-bookmarks-toggle");
    if (badge) { badge.hidden = total === 0; badge.textContent = total > 99 ? "99+" : String(total); }
    if (tgl) tgl.classList.toggle("is-page-saved", pageSaved);
    if (state.bmCountEl) state.bmCountEl.textContent = String(total);
    syncBmBtn(state.bmPageBtn, pageSaved, true, ["chapterSaved", "saveChapter", "Chapter bookmarked", "Bookmark chapter"]);
    var snap = state.activeQuote;
    var qSaved = !!(snap && isQuoteBm(bms, snap.meta.lang, S.getCurrentPageFile(), snap.fullText));
    syncBmBtn(state.barBmBtn, qSaved, false);
  }

  function openSocial(ch, snap) {
    if (!snap) return;
    var u = socialUrls(snap)[ch];
    if (!u) return;
    if (ch === "linkedin") { S.copyText(shareCaption(snap, 380) + "\n" + snap.url).catch(function () {}); S.announceStatus(S.mt("linkedinNote", "Quote copied — paste in your LinkedIn post.")); }
    window.open(u, "_blank", "noopener,noreferrer");
  }

  var cardBridge = {
    svgIcon: svgIcon,
    socialChannels: SOCIAL_CHANNELS,
    pageMeta: pageMeta,
    deepUrl: deepUrl,
    shareCaption: shareCaption,
    openSocial: openSocial,
    isBookmarked: function (snap) {
      return !!(snap && isQuoteBm(readBookmarks(), (snap.meta && snap.meta.lang) || S.getCurrentLang(), S.getCurrentPageFile(), snap.fullText));
    },
    toggleBookmark: toggleQuoteBookmark,
    syncBmBtn: syncBmBtn
  };

  function launchCard(method, snap, opener) {
    if (!S.loadModule) return;
    S.loadModule("quote-card").then(function (qc) {
      if (qc && typeof qc[method] === "function") qc[method](snap, opener, cardBridge);
    }).catch(function () {});
  }

  // --- Bookmarks & Highlights Dialog ---
  function bmHref(it) {
    if (!it || typeof it !== "object") return S.getSiteRoot() + "index.html";
    var lang = it.type === "page"
      ? S.getCurrentLang()
      : (typeof it.lang === "string" && ALLOWED_LANGS[it.lang] ? it.lang : "en");
    var page = typeof it.pageFile === "string" && SAFE_PAGE_FILE_RE.test(it.pageFile) ? it.pageFile : "index.html";
    var frag = it.type === "page" ? "" : sanitizeFragment(it.fragment);
    var base = S.chapterHref ? S.chapterHref(page, lang) : (S.getSiteRoot() + (lang !== "en" ? lang + "/" : "") + page);
    return base + (frag || "");
  }

  function renderBmList() {
    var el = state.bmListEl; if (!el) return;
    el.innerHTML = "";
    var bms = readBookmarks().map(function (x) { return { kind: x.type, raw: x, store: "bm" }; });
    var hls = readHighlights().map(function (x) { return { kind: "hl", raw: x, store: "hl" }; });
    var all = bms.concat(hls).sort(function (a, b) { return String(b.raw.createdAt || "").localeCompare(String(a.raw.createdAt || "")); });
    var rows = all.filter(function (x) {
      if (state.bmFilter === "quotes") return x.kind === "quote";
      if (state.bmFilter === "pages") return x.kind === "page";
      if (state.bmFilter === "hl") return x.kind === "hl";
      return true;
    });
    if (!rows.length) { el.appendChild(S.makeEl("p", "stoch-bm-empty", null, S.mt("emptyBm", "No local bookmarks or highlights yet. Select any passage or save this chapter."))); syncBmIndicators(); return; }

    rows.forEach(function (rowObj) {
      var it = rowObj.raw, card = S.makeEl("article", "stoch-bm-item");
      var head = S.makeEl("div", "stoch-bm-item-head"), meta = S.makeEl("div", "stoch-bm-meta");
      var fSpec = BM_FILTERS[rowObj.kind === "hl" ? "hl" : rowObj.kind === "quote" ? "quotes" : "pages"];
      meta.appendChild(S.makeEl("span", "stoch-bm-type", null, S.mt(fSpec[0], fSpec[1])));
      if (it.type !== "page" && it.lang && it.lang !== S.getCurrentLang()) meta.appendChild(S.makeEl("span", "stoch-bm-lang", null, it.lang));
      var a = S.makeEl("a", "stoch-bm-link", { href: bmHref(it) }, it.chapterTitle || it.pageFile);
      a.addEventListener("click", function () { if (it.pageFile === S.getCurrentPageFile() && (it.type === "page" || it.lang === S.getCurrentLang()) && state.bmDlg) state.bmDlg.close(); });
      meta.appendChild(a); head.appendChild(meta);

      var acts = S.makeEl("div", "stoch-bm-item-actions");
      if (it.quote) {
        var cBtn = S.makeEl("button", "stoch-bm-mini-btn", { type: "button" }, S.mt("cardBtn", "Card"));
        cBtn.addEventListener("click", function () {
          if (state.bmDlg) state.bmDlg.close();
          launchCard("openCard", { fullText: it.quote, cardText: trimAtWord(it.quote, 520).text, clipped: it.quote.length > 520, url: publicUrl(it.lang, it.pageFile, it.fragment), meta: { chapterTitle: it.chapterTitle || "Stochology", orderTag: it.orderTag || "", lang: it.lang || S.getCurrentLang(), dir: it.lang === "ar" ? "rtl" : "ltr", siteLabel: "stochology.org" } }, document.getElementById("stoch-bookmarks-toggle"));
        });
        acts.appendChild(cBtn);
      }
      if (rowObj.store === "hl") {
        var npLabel = S.mt("notePrompt", "Add / edit margin note:");
        var nBtn = S.makeEl("button", "stoch-bm-mini-btn", { type: "button", title: npLabel }, "✎");
        nBtn.addEventListener("click", function () {
          S.createInlineNoteEditor(card, {
            value: it.note || "",
            placeholder: npLabel,
            onSave: function (val) {
              var cur = readHighlights();
              for (var k = 0; k < cur.length; k++) if (cur[k].id === it.id) cur[k].note = val;
              writeStore(HL_KEY, cur); renderBmList();
            }
          });
        });
        acts.appendChild(nBtn);
      }
      var del = S.makeEl("button", "stoch-bm-mini-btn stoch-bm-del-btn", { type: "button", "aria-label": S.mt("bmRemove", "Remove") }, "✕");
      del.addEventListener("click", function () {
        var sk = rowObj.store === "hl" ? HL_KEY : BM_KEY;
        writeStore(sk, readStore(sk).filter(function (x) { return x.id !== it.id; }));
        if (rowObj.store === "hl") applyPageHighlights();
        S.announceStatus(S.mt("removedBm", "Removed"));
        renderBmList();
      });
      acts.appendChild(del); head.appendChild(acts); card.appendChild(head);
      if (it.quote) card.appendChild(S.makeEl("blockquote", "stoch-bm-quote", null, "“" + it.quote + "”"));
      if (it.note) card.appendChild(S.makeEl("p", "stoch-bm-note", null, it.note));
      el.appendChild(card);
    });
    syncBmIndicators();
  }

  function ensureBmDialog() {
    if (state.bmDlg) return state.bmDlg;
    var mdl = S.createModal({ id: "stoch-bookmarks-dialog", title: S.mt("bookmarks", "Bookmarks"), cls: "stoch-bookmarks-dialog" });
    var countPill = S.makeEl("span", "stoch-bm-count-pill", null, "0");
    mdl.titleEl.appendChild(document.createTextNode(" ")); mdl.titleEl.appendChild(countPill);

    var tb = S.makeEl("div", "stoch-bm-toolbar");
    var pageBtn = S.makeEl("button", "stoch-bm-page-btn", { type: "button", "aria-pressed": "false" });
    pageBtn.appendChild(svgIcon("bookmark")); pageBtn.appendChild(S.makeEl("span", "stoch-quote-btn-label", null, S.mt("saveChapter", "Bookmark chapter")));
    pageBtn.addEventListener("click", togglePageBookmark);
    tb.appendChild(pageBtn);

    var flt = S.makeSegRow({
      cls: "stoch-bm-filters",
      items: Object.keys(BM_FILTERS).map(function (fk) { var sp = BM_FILTERS[fk]; return [fk, S.mt(sp[0], sp[1])]; }),
      activeId: state.bmFilter,
      onSelect: function (fk) { state.bmFilter = fk; renderBmList(); }
    });
    tb.appendChild(flt.el);

    var listEl = S.makeEl("div", "stoch-bm-list");
    var foot = S.makeEl("div", "stoch-bm-footer");
    foot.appendChild(S.makeEl("span", "stoch-bm-local-note", null, S.mt("localNote", "Stored locally in this browser.")));
    var fBtnsRow = S.makeEl("div", "stoch-bm-footer-btns");

    var mdBtn = S.makeEl("button", "stoch-bm-mini-btn", { type: "button" }, S.mt("copyMd", "Copy Markdown"));
    mdBtn.addEventListener("click", function () {
      var lines = readBookmarks().concat(readHighlights()).map(function (it) {
        var u = publicUrl(it.lang, it.pageFile, it.fragment);
        return "- **[" + (it.chapterTitle || it.pageFile) + "](" + u + ")**" + (it.quote ? ": “" + it.quote + "”" : "") + (it.note ? " — *" + it.note + "*" : "");
      });
      if (lines.length) S.copyText(lines.join("\n")).then(function () { S.announceStatus(S.mt("copied", "Copied")); });
    });

    var expBtn = S.makeEl("button", "stoch-bm-mini-btn", { type: "button" }, S.mt("exportVault", "Export JSON"));
    expBtn.addEventListener("click", function () {
      var payload = { exportedAt: new Date().toISOString(), bookmarks: readBookmarks(), highlights: readHighlights(), autopsies: readStore(AUTOPSY_KEY) };
      S.dlBlob(new Blob([JSON.stringify(payload, null, 2)], { type: "application/json" }), "stochology-vault.json");
    });

    function mergeById(existing, incoming, preserveExisting) {
      var byId = Object.create(null);
      var out = [];
      for (var i = 0; i < existing.length; i++) {
        var cur = existing[i];
        if (cur && typeof cur.id === "string" && !byId[cur.id]) {
          byId[cur.id] = cur;
          out.push(cur);
        }
      }
      var added = [];
      for (var j = 0; j < incoming.length; j++) {
        var inc = incoming[j];
        if (!inc || typeof inc.id !== "string") continue;
        if (byId[inc.id]) {
          if (preserveExisting) continue;
          var idx = out.indexOf(byId[inc.id]);
          if (idx !== -1) out[idx] = inc;
          else {
            var aIdx = added.indexOf(byId[inc.id]);
            if (aIdx !== -1) added[aIdx] = inc;
          }
          byId[inc.id] = inc;
        } else {
          byId[inc.id] = inc;
          added.push(inc);
        }
      }
      return preserveExisting ? out.concat(added).slice(0, MAX_ITEMS) : added.concat(out).slice(0, MAX_ITEMS);
    }

    var impPicker = S.makeFileButton({
      label: S.mt("importVault", "Import JSON"),
      accept: "application/json",
      onText: function (txt) {
        try {
          var p = JSON.parse(txt || "{}");
          if (Array.isArray(p.bookmarks)) {
            var bmIn = p.bookmarks.map(function (r) { return sanitizeImportedRecord(r, "bm"); }).filter(Boolean);
            writeStore(BM_KEY, mergeById(readBookmarks(), bmIn, false));
          }
          if (Array.isArray(p.highlights)) {
            var hlIn = p.highlights.map(function (r) { return sanitizeImportedRecord(r, "hl"); }).filter(Boolean);
            writeStore(HL_KEY, mergeById(readHighlights(), hlIn, false));
            applyPageHighlights();
          }
          if (Array.isArray(p.autopsies)) {
            var auIn = p.autopsies.map(function (r) { return sanitizeImportedRecord(r, "autopsy"); }).filter(Boolean);
            writeStore(AUTOPSY_KEY, mergeById(readStore(AUTOPSY_KEY), auIn, true));
          }
          renderBmList();
        } catch (e) {}
      }
    });

    var armed = false, armT = null;
    var clrBtn = S.makeEl("button", "stoch-bm-mini-btn stoch-bm-clear-btn", { type: "button" }, S.mt("clearAll", "Clear all"));
    clrBtn.addEventListener("click", function () {
      if (!armed) {
        armed = true; clrBtn.classList.add("is-armed"); clrBtn.textContent = S.mt("confirm", "Confirm?");
        armT = setTimeout(function () { armed = false; clrBtn.classList.remove("is-armed"); clrBtn.textContent = S.mt("clearAll", "Clear all"); }, 3000);
        return;
      }
      clearTimeout(armT); armed = false; clrBtn.classList.remove("is-armed"); clrBtn.textContent = S.mt("clearAll", "Clear all");
      writeStore(BM_KEY, []); writeStore(HL_KEY, []); applyPageHighlights(); renderBmList();
    });

    fBtnsRow.appendChild(mdBtn); fBtnsRow.appendChild(expBtn); fBtnsRow.appendChild(impPicker.button); fBtnsRow.appendChild(impPicker.input); fBtnsRow.appendChild(clrBtn);
    foot.appendChild(fBtnsRow);
    mdl.body.className = "stoch-bm-dialog-body";
    mdl.body.appendChild(tb); mdl.body.appendChild(listEl); mdl.body.appendChild(foot);
    state.bmDlg = mdl; state.bmListEl = listEl; state.bmPageBtn = pageBtn; state.bmCountEl = countPill;
    return mdl;
  }

  function toggleBmDialog(opener) {
    var dlg = ensureBmDialog();
    if (dlg.isOpen()) { dlg.close(); return; }
    S.closeAllMenus(); hideBar(); renderBmList(); dlg.open(opener || document.getElementById("stoch-bookmarks-toggle"));
  }

  // --- Selection Bar ---
  function ensureBar() {
    if (state.barEl) return state.barEl;
    var bar = S.makeEl("div", "stoch-quote-bar", { id: "stoch-quote-bar", role: "toolbar", "aria-label": S.mt("barAria", "Share selected excerpt"), hidden: "hidden" });
    bar.addEventListener("mousedown", function (e) { e.preventDefault(); });

    var cardBtn = S.makeEl("button", "stoch-quote-btn is-primary", { type: "button", title: S.mt("quoteCard", "Quote Card"), "aria-label": S.mt("quoteCard", "Quote Card") });
    cardBtn.appendChild(svgIcon("card"));
    cardBtn.addEventListener("click", function () { var s = state.activeQuote; hideBar(); launchCard("openCard", s, cardBtn); });
    bar.appendChild(cardBtn); bar.appendChild(S.makeEl("span", "stoch-quote-sep", { "aria-hidden": "true" }));

    var copyBtn = S.makeEl("button", "stoch-quote-btn", { type: "button", title: S.mt("copyQuote", "Copy quote"), "aria-label": S.mt("copyQuote", "Copy quote") });
    copyBtn.appendChild(svgIcon("copy"));
    copyBtn.addEventListener("click", function () {
      var s = state.activeQuote; if (!s) return;
      S.copyText(shareCaption(s, 500) + "\n" + s.url).then(function () {
        copyBtn.innerHTML = ""; copyBtn.appendChild(svgIcon("check")); copyBtn.classList.add("is-done");
        S.announceStatus(S.mt("copied", "Copied"));
        setTimeout(function () { copyBtn.innerHTML = ""; copyBtn.appendChild(svgIcon("copy")); copyBtn.classList.remove("is-done"); }, 1400);
      }).catch(function () {});
    });
    bar.appendChild(copyBtn);

    var bmBtn = S.makeEl("button", "stoch-quote-btn stoch-quote-bm-btn", { type: "button", title: S.mt("saveBm", "Bookmark"), "aria-label": S.mt("saveBm", "Bookmark") });
    bmBtn.appendChild(svgIcon("bookmark"));
    bmBtn.addEventListener("click", function () { toggleQuoteBookmark(state.activeQuote); syncBmIndicators(); });
    bar.appendChild(bmBtn); state.barBmBtn = bmBtn;

    var hlLabel = S.mt("hlBtn", "Highlight");
    var hlBtn = S.makeEl("button", "stoch-quote-btn", { type: "button", title: hlLabel, "aria-label": hlLabel });
    hlBtn.appendChild(svgIcon("hl"));
    hlBtn.addEventListener("click", function () { addHighlightFromSelection(state.activeQuote); });
    bar.appendChild(hlBtn);

    var citeBtn = S.makeEl("button", "stoch-quote-btn", { type: "button", title: S.mt("cite", "Cite"), "aria-label": S.mt("cite", "Cite") });
    citeBtn.appendChild(svgIcon("cite"));
    citeBtn.addEventListener("click", function () { var s = state.activeQuote; hideBar(); launchCard("openCite", s, citeBtn); });
    bar.appendChild(citeBtn);

    SOCIAL_CHANNELS.forEach(function (ch) {
      var b = S.makeEl("button", "stoch-quote-btn", { type: "button", title: ch[1], "aria-label": ch[1] });
      b.appendChild(svgIcon(ch[0])); b.addEventListener("click", function () { openSocial(ch[0], state.activeQuote); });
      bar.appendChild(b);
    });

    if (navigator.share) {
      var nb = S.makeEl("button", "stoch-quote-btn", { type: "button", "aria-label": S.mt("socialRow", "Share") });
      nb.appendChild(svgIcon("share"));
      nb.addEventListener("click", function () {
        var s = state.activeQuote; if (!s) return;
        Promise.resolve(navigator.share({ title: s.meta.chapterTitle, text: shareCaption(s, 300), url: s.url })).catch(function () {});
      });
      bar.appendChild(nb);
    }
    document.body.appendChild(bar);
    state.barEl = bar;
    return bar;
  }

  function hideBar() { if (state.barEl) { state.barEl.hidden = true; state.barEl.classList.remove("is-open"); } }

  function posBar() {
    var bar = state.barEl; if (!bar || bar.hidden) return;
    var sel = window.getSelection ? window.getSelection() : null;
    if (!sel || sel.isCollapsed || !sel.rangeCount) { hideBar(); return; }
    var r = sel.getRangeAt(0).getBoundingClientRect();
    if (!r || (!r.width && !r.height)) { var rs = sel.getRangeAt(0).getClientRects(); r = rs && rs[0]; }
    if (!r || (!r.width && !r.height)) { hideBar(); return; }
    var vv = window.visualViewport;
    var ox = Math.round(vv && vv.offsetLeft ? vv.offsetLeft : 0);
    var oy = Math.round(vv && vv.offsetTop ? vv.offsetTop : 0);
    var vw = Math.round(vv && vv.width ? vv.width : (document.documentElement.clientWidth || window.innerWidth));
    var vh = Math.round(vv && vv.height ? vv.height : (window.innerHeight || document.documentElement.clientHeight));
    var vBottom = oy + vh;
    var mb = document.getElementById("mdbook-menu-bar");
    var minT = Math.max(oy + 8, (mb ? Math.max(52, Math.round(mb.getBoundingClientRect().bottom)) : 52) + 8);
    var bb = document.getElementById("stoch-bottom-bar"), bbR = bb ? bb.getBoundingClientRect() : null;
    var maxB = (bbR && bbR.height > 0 && bbR.top > minT + 48 && bbR.top < vBottom) ? Math.round(bbR.top) - 8 : vBottom - 8;
    if (r.bottom < minT - 24 || r.top > vBottom - 12) { hideBar(); return; }
    bar.style.left = "0px";
    bar.style.maxInlineSize = Math.max(120, vw - 16) + "px";
    var rect = bar.getBoundingClientRect();
    var bw = Math.ceil(rect.width) || bar.offsetWidth || 280, bh = Math.ceil(rect.height) || bar.offsetHeight || 42, cx = r.left + r.width / 2;
    var minL = ox + 8, maxL = Math.max(minL, ox + vw - bw - 8);
    var left = Math.max(minL, Math.min(maxL, Math.round(cx - bw / 2)));
    var pl, top;
    if (vw <= 640) {
      pl = "bottom"; top = Math.round(r.bottom + 12);
      if (top + bh > maxB) { pl = "top"; top = Math.round(r.top - bh - 10); }
    } else {
      pl = "top"; top = Math.round(r.top - bh - 10);
      if (top < minT) { pl = "bottom"; top = Math.round(r.bottom + 10); }
    }
    if (top < minT || top + bh > maxB) {
      pl = "none";
      top = Math.max(minT, Math.min(Math.max(minT, maxB - bh), top));
    }
    bar.setAttribute("data-placement", pl);
    bar.style.left = left + "px"; bar.style.top = top + "px";
    bar.style.setProperty("--stoch-caret-x", Math.max(14, Math.min(Math.max(14, bw - 14), Math.round(cx - left))) + "px");
  }

  function init() {
    var mainEl = document.querySelector("main"), evalT = null, raf = false;
    function evaluate() {
      if (S.isAnyDialogOpen() || S.isEditableTarget(document.activeElement)) { hideBar(); return; }
      var ex = extractQuote(window.getSelection ? window.getSelection() : null, mainEl);
      if (!ex) { hideBar(); return; }
      state.activeQuote = { fullText: ex.fullText, cardText: ex.cardText, clipped: ex.clipped, url: deepUrl(ex.fullText), meta: pageMeta(mainEl) };
      var bar = ensureBar(); bar.hidden = false; bar.classList.add("is-open"); syncBmIndicators(); posBar();
    }
    function sched(d) { clearTimeout(evalT); evalT = setTimeout(evaluate, d); }
    document.addEventListener("mouseup", function (e) { if (!state.barEl || !state.barEl.contains(e.target)) sched(16); });
    document.addEventListener("touchend", function (e) { if (!state.barEl || !state.barEl.contains(e.target)) sched(90); }, { passive: true });
    document.addEventListener("keyup", function (e) { if (e.shiftKey || /^Arrow/.test(e.key)) sched(40); });
    document.addEventListener("selectionchange", function () { var sel = window.getSelection(); if (!sel || sel.isCollapsed) hideBar(); else sched(110); });
    document.addEventListener("pointerdown", function (e) { if (state.barEl && !state.barEl.hidden && !state.barEl.contains(e.target)) hideBar(); }, true);
    document.addEventListener("keydown", function (e) { if (e.key === "Escape" && !S.isAnyDialogOpen() && state.barEl && !state.barEl.hidden) hideBar(); }, true);
    window.addEventListener("scroll", function () { if (!raf && state.barEl && !state.barEl.hidden) { raf = true; requestAnimationFrame(function () { raf = false; posBar(); }); } }, { passive: true });
    window.addEventListener("resize", function () { posBar(); }, { passive: true });
    if (window.visualViewport) {
      window.visualViewport.addEventListener("resize", posBar, { passive: true });
      window.visualViewport.addEventListener("scroll", posBar, { passive: true });
    }
    applyPageHighlights();
    syncBmIndicators();
  }

  S.registerFeature("quote-bookmarks", {
    init: init,
    toggleBookmarks: toggleBmDialog,
    getTotalCount: function () { return readBookmarks().length + readHighlights().length; },
    refreshHighlights: applyPageHighlights,
    sanitizeImportedRecord: sanitizeImportedRecord,
    bmHref: bmHref,
    locateQuoteRangeInMain: locateQuoteRangeInMain
  });
  init();
  if (S.onStorageReady) {
    S.onStorageReady(function () {
      applyPageHighlights();
      syncBmIndicators();
    });
  }
})();
