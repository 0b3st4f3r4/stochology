(function () {
  "use strict";
  var S = window.__stochShell;
  if (!S) return;

  var SURFACES = {
    sienna: { canvas: "#ffffff", surface: "#f6f7f9", ink: "#11151c", muted: "#4e5866", border: "#bcc4cf", hairline: "#dde2e8", accent: "#a22d00", planeE: "#494cb6", planeV: "#006e41", planeG: "#a22d00" },
    ember: { canvas: "#000000", surface: "#0f1216", ink: "#e6eaf0", muted: "#9aa4b2", border: "#323b48", hairline: "#212731", accent: "#ff906f", planeE: "#9fabff", planeV: "#48cf8a", planeG: "#ff906f" },
    porcelain: { canvas: "#f6f7f9", surface: "#ffffff", ink: "#11151c", muted: "#475569", border: "#bcc4cf", hairline: "#dde2e8", accent: "#006e41", planeE: "#494cb6", planeV: "#006e41", planeG: "#a22d00" },
    malachite: { canvas: "#0f1216", surface: "#181d24", ink: "#e6eaf0", muted: "#9aa4b2", border: "#323b48", hairline: "#212731", accent: "#9fabff", planeE: "#9fabff", planeV: "#48cf8a", planeG: "#ff906f" }
  };

  var FORMATS = {
    square: { w: 1080, h: 1080, label: "1:1" },
    wide: { w: 1200, h: 675, label: "16:9" },
    story: { w: 1080, h: 1920, label: "9:16" }
  };

  var state = {
    dialogEl: null, canvasEl: null, clippedEl: null, dialogBmBtn: null,
    activeQuote: null, format: "square", surface: "current", seq: 0, observer: null, bridge: null
  };

  function icon(kind) {
    return state.bridge && state.bridge.svgIcon ? state.bridge.svgIcon(kind) : S.makeEl("span");
  }

  function syncDialogBmBtn() {
    var b = state.bridge, btn = state.dialogBmBtn;
    if (b && b.syncBmBtn && btn) {
      b.syncBmBtn(btn, !!(b.isBookmarked && b.isBookmarked(state.activeQuote)), true);
    }
  }

  // --- Academic Citations (BibTeX, RIS, ABNT, APA 7, Chicago) ---
  function formatAcademicCitation(style, snap, bridge) {
    var b = bridge || state.bridge || {};
    var brand = S.mt("brandTitle", "Stochology");
    var meta = snap ? snap.meta : (b.pageMeta ? b.pageMeta() : { chapterTitle: brand });
    var url = snap ? snap.url : (b.deepUrl ? b.deepUrl("") : "https://stochology.org/");
    var year = String(new Date().getFullYear());
    var ch = meta.chapterTitle || brand;
    var bookTitle = S.mt("brandBookTitle", "Stochology: Theory and Ethics of Strategy Under Uncertainty");
    var avail = S.mt("citeAvailableAt", "Available at:");
    var slug = S.getCurrentPageFile().replace(/\.html$/i, "").replace(/[^a-z0-9]+/gi, "_");
    var byStyle = {
      bibtex: "@incollection{neto_" + slug + ",\n  author    = {Neto, Silvano},\n  title     = {" + ch + "},\n  booktitle = {" + bookTitle + "},\n  year      = {" + year + "},\n  url       = {" + url + "}\n}",
      ris: "TY  - CHAP\nAU  - Neto, Silvano\nTI  - " + ch + "\nT2  - " + bookTitle + "\nPY  - " + year + "\nUR  - " + url + "\nER  -",
      abnt: "NETO, Silvano. " + ch + ". In: " + bookTitle + ". " + avail + " <" + url + ">.",
      chicago: "Neto, Silvano. \"" + ch + ".\" In " + bookTitle + ". " + url + "."
    };
    return byStyle[style] || ("Neto, S. " + ch + ". In " + bookTitle + ". " + url);
  }

  function openCiteDialog(snap, opener, bridge) {
    if (bridge) state.bridge = bridge;
    var dlg = S.createModal({ id: "stoch-cite-dialog", title: S.mt("citeTitle", "Academic Citation"), cls: "stoch-quote-dialog", opener: opener });
    var body = dlg.body;
    body.innerHTML = "";
    var pre = S.makeEl("pre", "stoch-cite-pre");
    pre.textContent = formatAcademicCitation("bibtex", snap, bridge);
    var seg = S.makeSegRow({
      items: [["bibtex", "BibTeX"], ["ris", "RIS"], ["abnt", "ABNT"], ["apa", "APA 7"], ["chicago", "Chicago"]],
      activeId: "bibtex",
      onSelect: function (id) { pre.textContent = formatAcademicCitation(id, snap, bridge); }
    });
    var copyBtn = S.makeEl("button", "stoch-quote-action-btn is-primary", { type: "button" }, S.mt("copyQuote", "Copy"));
    copyBtn.addEventListener("click", function () {
      S.copyText(pre.textContent).then(function () {
        copyBtn.textContent = S.mt("copied", "Copied");
        S.announceStatus(S.mt("copied", "Copied"));
      }).catch(function () {});
    });
    body.appendChild(seg.el);
    body.appendChild(pre);
    body.appendChild(copyBtn);
    dlg.open();
  }

  // --- Canvas Quote Card Rendering ---
  function resolvePalette(id) {
    if (id && id !== "current" && SURFACES[id]) return SURFACES[id];
    return S.readCssTokens({
      canvas: ["--canvas", "#ffffff"], surface: ["--surface", "#f6f7f9"],
      ink: ["--ink", "#11151c"], muted: ["--muted", "#4e5866"],
      border: ["--border", "#bcc4cf"], hairline: ["--hairline", "#dde2e8"],
      accent: ["--accent", "#a22d00"], planeE: ["--plane-e", "#494cb6"],
      planeV: ["--plane-v", "#006e41"], planeG: ["--plane-g", "#a22d00"]
    });
  }

  var FONT_MAP = {
    ar: ['"Noto Naskh Arabic", "Noto Sans Arabic", serif', '400 44px "Noto Naskh Arabic"'],
    hi: ['"Noto Serif Devanagari", serif', '400 44px "Noto Serif Devanagari"'],
    "zh-CN": ['"Noto Serif CJK SC", "Songti SC", serif', ""],
    ja: ['"Noto Serif CJK JP", "Hiragino Mincho ProN", serif', ""]
  };

  function fontStacks(lang) {
    var f = FONT_MAP[lang] || ['"Literata", "Charter", Georgia, serif', '400 44px "Literata"'];
    return { body: f[0], label: '"Skopos Stochs Spectral", "JetBrains Mono", monospace', load: f[1] };
  }

  function wrapLines(ctx, text, maxW) {
    var paras = String(text || "").split(/\n+/), lines = [];
    for (var p = 0; p < paras.length; p++) {
      var para = paras[p].trim();
      if (!para) continue;
      if (p > 0 && lines.length) lines.push("");
      var hasSp = /\s/.test(para), toks = hasSp ? para.split(/\s+/) : Array.from(para), sep = hasSp ? " " : "", cur = "";
      for (var i = 0; i < toks.length; i++) {
        var cand = cur ? cur + sep + toks[i] : toks[i];
        if (ctx.measureText(cand).width <= maxW) { cur = cand; }
        else {
          if (cur) lines.push(cur);
          if (ctx.measureText(toks[i]).width <= maxW) cur = toks[i];
          else {
            var chs = Array.from(toks[i]), ch = "";
            for (var ci = 0; ci < chs.length; ci++) {
              if (ctx.measureText(ch + chs[ci]).width <= maxW) ch += chs[ci];
              else { if (ch) lines.push(ch); ch = chs[ci]; }
            }
            cur = ch;
          }
        }
      }
      if (cur) lines.push(cur);
    }
    return lines;
  }

  function renderCard() {
    var canvas = state.canvasEl, snap = state.activeQuote;
    if (!canvas || !snap) return;
    var seq = ++state.seq;
    var fmt = FORMATS[state.format] || FORMATS.square, pal = resolvePalette(state.surface), fs = fontStacks(snap.meta.lang);
    var ready = (document.fonts && document.fonts.load)
      ? Promise.race([Promise.all([document.fonts.ready, fs.load ? document.fonts.load(fs.load) : Promise.resolve()]).catch(function () {}), new Promise(function (r) { setTimeout(r, 320); })])
      : Promise.resolve();
    ready.then(function () {
      if (seq !== state.seq) return;
      var W = fmt.w, H = fmt.h, isW = state.format === "wide", isS = state.format === "story", rtl = snap.meta.dir === "rtl";
      canvas.width = W; canvas.height = H;
      var ctx = canvas.getContext("2d"); if (!ctx) return;
      var padO = isW ? 36 : 48, fx = padO, fy = padO, fw = W - padO * 2, fh = H - padO * 2, padI = isW ? 48 : 64;
      ctx.fillStyle = pal.canvas; ctx.fillRect(0, 0, W, H);
      ctx.fillStyle = pal.surface; ctx.fillRect(fx, fy, fw, fh);
      ctx.strokeStyle = pal.border; ctx.lineWidth = 2; ctx.strokeRect(fx + 1, fy + 1, fw - 2, fh - 2);

      var segW = (fw - 2) / 3;
      ctx.fillStyle = pal.planeE; ctx.fillRect(fx + 1, fy + 1, segW, 5);
      ctx.fillStyle = pal.planeV; ctx.fillRect(fx + 1 + segW, fy + 1, segW, 5);
      ctx.fillStyle = pal.planeG; ctx.fillRect(fx + 1 + segW * 2, fy + 1, segW + 0.5, 5);

      var hy = fy + (isW ? 46 : 60), iStart = rtl ? fx + fw - padI : fx + padI, iEnd = rtl ? fx + padI : fx + fw - padI;
      var cx = rtl ? iStart - 16 : iStart + 16, r = 16;
      ctx.save();
      ctx.strokeStyle = pal.border; ctx.lineWidth = 2; ctx.setLineDash([4, 4]);
      ctx.beginPath(); ctx.moveTo(cx, hy + 2 - r); ctx.lineTo(cx - r * 0.866, hy + 2 + r * 0.55); ctx.lineTo(cx + r * 0.866, hy + 2 + r * 0.55); ctx.closePath(); ctx.stroke();
      ctx.setLineDash([]);
      var pts = [[cx, hy + 2 - r, pal.planeE], [cx - r * 0.866, hy + 2 + r * 0.55, pal.planeV], [cx + r * 0.866, hy + 2 + r * 0.55, pal.planeG]];
      for (var pi = 0; pi < 3; pi++) {
        ctx.fillStyle = pal.surface; ctx.beginPath(); ctx.arc(pts[pi][0], pts[pi][1], 4, 0, Math.PI * 2); ctx.fill();
        ctx.strokeStyle = pts[pi][2]; ctx.lineWidth = 2.6; ctx.stroke();
      }
      var brandUpper = S.mt("brandUpper", "STOCHOLOGY");
      var nonLatinBrand = snap.meta.lang === "zh-CN" || snap.meta.lang === "ja" || snap.meta.lang === "ar" || snap.meta.lang === "hi";
      ctx.fillStyle = pal.ink; ctx.font = "700 22px " + (nonLatinBrand ? fs.body : fs.label); ctx.textBaseline = "middle"; ctx.direction = rtl ? "rtl" : "ltr"; ctx.textAlign = rtl ? "right" : "left";
      ctx.fillText(brandUpper, rtl ? iStart - 46 : iStart + 46, hy + 3);
      if (snap.meta.orderTag) {
        ctx.fillStyle = pal.muted; ctx.font = "600 18px " + fs.label; ctx.textAlign = rtl ? "left" : "right";
        ctx.fillText(snap.meta.orderTag.slice(0, 36), iEnd, hy + 3);
      }
      ctx.restore();

      var hrY = hy + (isW ? 34 : 44), frY = fy + fh - padI - (isW ? 112 : isS ? 176 : 138);
      ctx.strokeStyle = pal.hairline; ctx.lineWidth = 1.5;
      ctx.beginPath(); ctx.moveTo(fx + padI, hrY); ctx.lineTo(fx + fw - padI, hrY); ctx.moveTo(fx + padI, frY); ctx.lineTo(fx + fw - padI, frY); ctx.stroke();

      ctx.save();
      ctx.direction = rtl ? "rtl" : "ltr"; ctx.textAlign = rtl ? "right" : "left"; ctx.textBaseline = "top";
      ctx.fillStyle = pal.ink; var chSize = isW ? 24 : 28; ctx.font = "600 " + chSize + "px " + fs.body;
      var chLines = wrapLines(ctx, snap.meta.chapterTitle, fw - padI * 2).slice(0, 2);
      for (var li = 0; li < chLines.length; li++) ctx.fillText(chLines[li], iStart, frY + (isW ? 22 : 28) + li * Math.round(chSize * 1.32));
      ctx.fillStyle = pal.muted; ctx.font = "600 " + (isW ? 18 : 20) + "px " + fs.label;
      ctx.fillText("Silvano Neto · " + snap.meta.siteLabel, iStart, fy + fh - padI - 24);
      ctx.restore();

      var qTop = hrY + (isW ? 36 : isS ? 72 : 48), qH = Math.max(120, frY - (isW ? 30 : isS ? 60 : 44) - qTop);
      var tStart = rtl ? iStart - 26 : iStart + 26, tW = fw - padI * 2 - 26;
      var maxF = isW ? 42 : isS ? 54 : 48, minF = isW ? 22 : 24, chosen = minF, lines = [], lh = 34;
      for (var s = maxF; s >= minF; s -= 2) {
        ctx.font = "400 " + s + "px " + fs.body;
        lh = Math.round(s * 1.44);
        var wrapped = wrapLines(ctx, snap.cardText, tW);
        if (wrapped.length * lh <= qH) { chosen = s; lines = wrapped; break; }
        if (s === minF) {
          var maxL = Math.max(2, Math.floor(qH / lh));
          lines = wrapped.slice(0, maxL);
          if (wrapped.length > maxL && lines.length) lines[lines.length - 1] = lines[lines.length - 1].slice(0, -2) + "…";
        }
      }
      var bh = lines.length * lh, sy = qTop + Math.max(0, Math.floor((qH - bh) * 0.45));
      ctx.fillStyle = pal.accent; ctx.fillRect(rtl ? iStart - 5 : iStart, sy + 4, 5, Math.max(40, bh - 8));
      ctx.save();
      ctx.fillStyle = pal.ink; ctx.font = "400 " + chosen + "px " + fs.body; ctx.direction = rtl ? "rtl" : "ltr"; ctx.textAlign = rtl ? "right" : "left"; ctx.textBaseline = "top";
      for (var qi = 0; qi < lines.length; qi++) if (lines[qi]) ctx.fillText(lines[qi], tStart, sy + qi * lh);
      ctx.restore();
    });
  }

  function toBlob(canvas) {
    return new Promise(function (resolve, reject) {
      if (canvas.toBlob) canvas.toBlob(function (b) { b ? resolve(b) : reject(new Error("blob")); }, "image/png");
      else reject(new Error("unsupported"));
    });
  }

  function ensureCardDialog() {
    if (state.dialogEl) return state.dialogEl;
    var mdl = S.createModal({
      id: "stoch-quote-dialog",
      title: S.mt("quoteCard", "Quote Card"),
      cls: "stoch-quote-dialog",
      onClose: function () {
        if (state.observer) { state.observer.disconnect(); state.observer = null; }
      }
    });
    var body = mdl.body;
    var stage = S.makeEl("div", "stoch-quote-preview-stage");
    var canvas = S.makeEl("canvas", "stoch-quote-canvas", { "aria-label": S.mt("quoteCard", "Quote Card") });
    stage.appendChild(canvas);
    var clipped = S.makeEl("p", "stoch-quote-clipped-note", { hidden: "hidden" }, S.mt("quoteClipped", "Condensed for card; full text preserved for copy & links."));

    var ctrls = S.makeEl("div", "stoch-quote-controls");
    var fmtG = S.makeEl("div", "stoch-quote-ctrl-group");
    fmtG.appendChild(S.makeEl("span", "stoch-quote-ctrl-label", null, S.mt("formatLabel", "Format")));
    var fmtSeg = S.makeSegRow({
      items: ["square", "wide", "story"].map(function (fk) { return [fk, FORMATS[fk].label, { "data-format": fk }]; }),
      activeId: state.format,
      onSelect: function (fk) { state.format = fk; renderCard(); }
    });
    fmtG.appendChild(fmtSeg.el);

    var surfG = S.makeEl("div", "stoch-quote-ctrl-group");
    surfG.appendChild(S.makeEl("span", "stoch-quote-ctrl-label", null, S.mt("surfaceLabel", "Surface")));
    var surfDefs = [["current", S.mt("surfCurrent", "Current"), null], ["sienna", S.mt("surfPaper", "Paper T7"), "#f6f7f9/#a22d00"], ["ember", S.mt("surfObsidian", "Obsidian T7"), "#0f1216/#ff906f"], ["porcelain", S.mt("surfTeal", "Silver Teal"), "#ffffff/#006e41"], ["malachite", S.mt("surfViolet", "Slate Violet"), "#181d24/#9fabff"]];
    var surfSeg = S.makeSegRow({
      btnCls: "stoch-quote-seg-btn stoch-quote-surf-btn",
      items: surfDefs.map(function (sp) { return [sp[0], null, { "data-surface": sp[0] }]; }),
      activeId: state.surface,
      onSelect: function (id) { state.surface = id; renderCard(); }
    });
    surfDefs.forEach(function (sp) {
      var b = surfSeg.btns[sp[0]], dot = S.makeEl("span", "stoch-quote-swatch", { "aria-hidden": "true" });
      if (sp[2]) { var ps = sp[2].split("/"); dot.style.background = "linear-gradient(135deg," + ps[0] + " 50%," + ps[1] + " 50%)"; }
      b.appendChild(dot); b.appendChild(S.makeEl("span", null, null, sp[1]));
    });
    surfG.appendChild(surfSeg.el);
    ctrls.appendChild(fmtG); ctrls.appendChild(surfG);

    var pRow = S.makeEl("div", "stoch-quote-actions-primary");
    var dl = S.makeEl("button", "stoch-quote-action-btn is-primary", { type: "button" });
    dl.appendChild(icon("download")); dl.appendChild(S.makeEl("span", "stoch-quote-btn-label", null, S.mt("downloadPng", "Download PNG")));
    dl.addEventListener("click", function () {
      toBlob(canvas).then(function (b) {
        S.dlBlob(b, "stochology-" + S.getCurrentPageFile().replace(/\.html$/i, "") + "-" + state.format + ".png");
      }).catch(function () {
        S.announceStatus(S.mt("imgFallback", "Image clipboard unavailable; PNG downloaded"));
      });
    });
    pRow.appendChild(dl);

    var cpImg = S.makeEl("button", "stoch-quote-action-btn", { type: "button" });
    cpImg.appendChild(icon("copy")); cpImg.appendChild(S.makeEl("span", "stoch-quote-btn-label", null, S.mt("copyImg", "Copy image")));
    cpImg.addEventListener("click", function () {
      toBlob(canvas).then(function (b) {
        if (navigator.clipboard && navigator.clipboard.write && window.ClipboardItem) {
          return navigator.clipboard.write([new window.ClipboardItem({ "image/png": b })]).then(function () { S.announceStatus(S.mt("imgCopied", "Image copied")); });
        }
        S.dlBlob(b, "stochology-quote-" + state.format + ".png");
        S.announceStatus(S.mt("imgFallback", "Image clipboard unavailable; PNG downloaded"));
      }).catch(function () {
        S.announceStatus(S.mt("imgFallback", "Image clipboard unavailable; PNG downloaded"));
      });
    });
    pRow.appendChild(cpImg);

    if (navigator.share) {
      var shBtn = S.makeEl("button", "stoch-quote-action-btn", { type: "button" });
      shBtn.appendChild(icon("share")); shBtn.appendChild(S.makeEl("span", "stoch-quote-btn-label", null, S.mt("shareImg", "Share card")));
      shBtn.addEventListener("click", function () {
        var snap = state.activeQuote; if (!snap) return;
        toBlob(canvas).then(function (b) {
          var f = new File([b], "stochology-quote.png", { type: "image/png" });
          var cap = state.bridge && state.bridge.shareCaption ? state.bridge.shareCaption(snap, 260) : snap.cardText;
          var p = { title: snap.meta.chapterTitle, text: cap, url: snap.url };
          return navigator.share(navigator.canShare && navigator.canShare({ files: [f] }) ? { title: p.title, text: p.text, url: p.url, files: [f] } : p);
        }).catch(function () {});
      });
      pRow.appendChild(shBtn);
    }

    var sRow = S.makeEl("div", "stoch-quote-actions-social");
    sRow.appendChild(S.makeEl("span", "stoch-quote-social-label", null, S.mt("socialRow", "Share")));
    var dBm = S.makeEl("button", "stoch-quote-social-btn stoch-quote-bm-btn", { type: "button" });
    dBm.appendChild(icon("bookmark")); dBm.appendChild(S.makeEl("span", "stoch-quote-btn-label", null, S.mt("saveBm", "Bookmark")));
    dBm.addEventListener("click", function () {
      if (state.bridge && state.bridge.toggleBookmark) state.bridge.toggleBookmark(state.activeQuote);
      syncDialogBmBtn();
    });
    sRow.appendChild(dBm); state.dialogBmBtn = dBm;

    var citeBtn = S.makeEl("button", "stoch-quote-social-btn", { type: "button" });
    citeBtn.appendChild(icon("cite")); citeBtn.appendChild(S.makeEl("span", null, null, S.mt("cite", "Cite")));
    citeBtn.addEventListener("click", function () { openCiteDialog(state.activeQuote, citeBtn, state.bridge); });
    sRow.appendChild(citeBtn);

    ((state.bridge && state.bridge.socialChannels) || []).forEach(function (ch) {
      var sb = S.makeEl("button", "stoch-quote-social-btn", { type: "button", "aria-label": ch[1] });
      sb.appendChild(icon(ch[0])); sb.appendChild(S.makeEl("span", null, null, ch[1]));
      sb.addEventListener("click", function () {
        if (state.bridge && state.bridge.openSocial) state.bridge.openSocial(ch[0], state.activeQuote);
      });
      sRow.appendChild(sb);
    });

    body.appendChild(stage); body.appendChild(clipped); body.appendChild(ctrls); body.appendChild(pRow); body.appendChild(sRow);
    state.dialogEl = mdl; state.canvasEl = canvas; state.clippedEl = clipped;
    return mdl;
  }

  function openCard(snap, opener, bridge) {
    if (!snap) return;
    S.closeAllMenus();
    state.bridge = bridge || state.bridge || {};
    state.activeQuote = snap;
    var mdl = ensureCardDialog();
    state.clippedEl.hidden = !snap.clipped;
    syncDialogBmBtn();
    mdl.open(opener);
    if (!state.observer) {
      state.observer = S.onThemeChange(null, function () { if (state.surface === "current") renderCard(); });
    }
    renderCard();
  }

  S.registerFeature("quote-card", {
    openCard: openCard,
    openCite: openCiteDialog
  });
})();
