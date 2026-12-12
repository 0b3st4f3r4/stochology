(function () {
  "use strict";
  var S = window.__stochShell;
  if (!S) return;

  var BM_KEY = "stoch-bookmarks-v1";
  var HL_KEY = "stoch-highlights-v1";
  var AUTOPSY_KEY = "stoch-autopsies-v1";
  var MAX_ITEMS = 200;
  var ALLOWED_LANGS = { en: 1, "pt-BR": 1, es: 1, "zh-CN": 1, hi: 1, ru: 1, ar: 1, af: 1, fr: 1, it: 1, de: 1, ja: 1 };
  var SAFE_PAGE_FILE_RE = /^[a-z0-9][a-z0-9._-]*\.html$/i;
  var SAFE_FRAGMENT_RE = /^#(?:[a-zA-Z0-9._:-]+|:~:text=[a-zA-Z0-9%._,~()'!*+-]+)$/;

  function sanitizeFragment(frag) {
    if (frag === undefined || frag === null || frag === "") return "";
    if (typeof frag !== "string") return null;
    if (/javascript:|\/\//i.test(frag)) return null;
    return SAFE_FRAGMENT_RE.test(frag) ? frag : null;
  }

  function sanitizeImportedRecord(raw, kind) {
    if (!raw || typeof raw !== "object" || Array.isArray(raw)) return null;
    if (typeof raw.id !== "string" || !raw.id || raw.id.length > 128) return null;
    if (kind === "autopsy") {
      if (typeof raw.title !== "string" || !raw.title) return null;
      if (!Array.isArray(raw.sites) || !raw.sites.every(function (s) { return typeof s === "string"; })) return null;
      if (typeof raw.sha256 !== "string" || (raw.sha256 !== "" && !/^[0-9a-f]{64}$/i.test(raw.sha256))) return null;
      if (raw.anchors !== undefined && (!Array.isArray(raw.anchors) || !raw.anchors.every(function (a) { return typeof a === "string"; }))) return null;
      var reopenings = [];
      if (raw.reopenings !== undefined) {
        if (!Array.isArray(raw.reopenings)) return null;
        for (var ri = 0; ri < raw.reopenings.length; ri++) {
          var rp = raw.reopenings[ri];
          if (!rp || typeof rp !== "object" || typeof rp.at !== "string" || typeof rp.note !== "string") return null;
          reopenings.push({ at: rp.at, note: rp.note });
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
        sha256: raw.sha256,
        reopenings: reopenings
      };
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

  var CARD_TEXT = {
    en: { barAria: "Share selected excerpt", cardBtn: "Card", dialogTitle: "Quote Card", formatLabel: "Format", surfaceLabel: "Surface", surfCurrent: "Current", downloadPng: "Download PNG", copyImg: "Copy image", imgCopied: "Image copied", imgFallback: "Image clipboard unavailable; PNG downloaded", shareImg: "Share card", socialRow: "Share", quoteClipped: "Condensed for card; full text preserved for copy & links.", linkedinNote: "Quote copied — paste in your LinkedIn post.", emptyBm: "No local bookmarks or highlights yet. Select any passage or save this chapter.", filterAll: "All", filterQuotes: "Excerpts", filterPages: "Chapters", filterHl: "Highlights", hlBtn: "Highlight", notePrompt: "Add / edit margin note:", citeTitle: "Academic Citation", localNote: "Stored locally in this browser." },
    "pt-BR": { barAria: "Compartilhar trecho selecionado", cardBtn: "Cartão", dialogTitle: "Cartão de Citação", formatLabel: "Formato", surfaceLabel: "Superfície", surfCurrent: "Atual", downloadPng: "Baixar PNG", copyImg: "Copiar imagem", imgCopied: "Imagem copiada", imgFallback: "Sem suporte a imagem no clipboard; PNG baixado", shareImg: "Compartilhar cartão", socialRow: "Compartilhar", quoteClipped: "Trecho condensado no cartão; texto completo mantido na cópia.", linkedinNote: "Citação copiada; cole na sua publicação do LinkedIn.", emptyBm: "Sem marcadores ou destaques ainda. Selecione um trecho ou salve este capítulo.", filterAll: "Todos", filterQuotes: "Trechos", filterPages: "Capítulos", filterHl: "Destaques", hlBtn: "Destacar", notePrompt: "Adicionar ou editar nota de margem:", citeTitle: "Citação Acadêmica", localNote: "Armazenado localmente neste navegador." },
    es: { barAria: "Compartir fragmento", cardBtn: "Tarjeta", dialogTitle: "Tarjeta de Cita", formatLabel: "Formato", surfaceLabel: "Superficie", surfCurrent: "Actual", downloadPng: "Descargar PNG", copyImg: "Copiar imagen", imgCopied: "Imagen copiada", imgFallback: "PNG descargado", shareImg: "Compartir tarjeta", socialRow: "Compartir", quoteClipped: "Resumido para la tarjeta.", linkedinNote: "Cita copiada para LinkedIn.", emptyBm: "Aún no hay marcadores ni resaltados.", filterAll: "Todos", filterQuotes: "Citas", filterPages: "Capítulos", filterHl: "Resaltados", hlBtn: "Resaltar", notePrompt: "Nota al margen:", citeTitle: "Cita Académica", localNote: "Guardado localmente." },
    "zh-CN": { barAria: "分享选段", cardBtn: "卡片", dialogTitle: "引文卡片", formatLabel: "画幅", surfaceLabel: "配色", surfCurrent: "当前", downloadPng: "下载 PNG", copyImg: "复制图片", imgCopied: "已复制", imgFallback: "已下载 PNG", shareImg: "分享卡片", socialRow: "分享", quoteClipped: "卡片版面已适度精简。", linkedinNote: "已复制引文。", emptyBm: "暂无本地书签或高亮。", filterAll: "全部", filterQuotes: "摘录", filterPages: "章节", filterHl: "高亮", hlBtn: "高亮", notePrompt: "边注内容：", citeTitle: "学术引用", localNote: "仅保存在本地。" },
    hi: { barAria: "चयन साझा करें", cardBtn: "कार्ड", dialogTitle: "उद्धरण कार्ड", formatLabel: "आकार", surfaceLabel: "रंग", surfCurrent: "वर्तमान", downloadPng: "PNG सहेजें", copyImg: "छवि कॉपी", imgCopied: "कॉपी हो गया", imgFallback: "PNG डाउनलोड हुआ", shareImg: "कार्ड साझा करें", socialRow: "साझा करें", quoteClipped: "कार्ड के लिए संक्षिप्त।", linkedinNote: "उद्धरण कॉपी हुआ।", emptyBm: "अभी कोई बुकमार्क नहीं है।", filterAll: "सभी", filterQuotes: "अंश", filterPages: "अध्याय", filterHl: "हाइलाइट", hlBtn: "हाइलाइट", notePrompt: "टिप्पणी जोड़ें:", citeTitle: "शैक्षणिक उद्धरण", localNote: "ब्राउज़र में स्थानीय रूप से सहेजा गया।" },
    ru: { barAria: "Поделиться фрагментом", cardBtn: "Карточка", dialogTitle: "Карточка цитаты", formatLabel: "Формат", surfaceLabel: "Палитра", surfCurrent: "Текущая", downloadPng: "Скачать PNG", copyImg: "Копировать", imgCopied: "Скопировано", imgFallback: "PNG скачан", shareImg: "Отправить", socialRow: "Поделиться", quoteClipped: "Сокращено для карточки.", linkedinNote: "Скопировано для LinkedIn.", emptyBm: "Пока нет закладок и выделений.", filterAll: "Все", filterQuotes: "Цитаты", filterPages: "Главы", filterHl: "Выделения", hlBtn: "Выделить", notePrompt: "Заметка на полях:", citeTitle: "Академическая ссылка", localNote: "Хранится локально." },
    ar: { barAria: "مشاركة المقتطف", cardBtn: "بطاقة", dialogTitle: "بطاقة اقتباس", formatLabel: "المقاس", surfaceLabel: "اللوحة", surfCurrent: "الحالية", downloadPng: "تنزيل PNG", copyImg: "نسخ الصورة", imgCopied: "تم النسخ", imgFallback: "تم تنزيل PNG", shareImg: "مشاركة", socialRow: "مشاركة", quoteClipped: "مختصر للبطاقة.", linkedinNote: "تم النسخ لـ LinkedIn.", emptyBm: "لا توجد إشارات بعد.", filterAll: "الكل", filterQuotes: "مقتطفات", filterPages: "فصول", filterHl: "تمييزات", hlBtn: "تمييز", notePrompt: "ملاحظة هامشية:", citeTitle: "استشهاد أكاديمي", localNote: "محفوظ محلياً." },
    af: { barAria: "Deel uittreksel", cardBtn: "Kaart", dialogTitle: "Aanhalingkaart", formatLabel: "Formaat", surfaceLabel: "Palet", surfCurrent: "Huidig", downloadPng: "Laai PNG", copyImg: "Kopieer", imgCopied: "Gekopieer", imgFallback: "PNG afgelaai", shareImg: "Deel", socialRow: "Deel", quoteClipped: "Verkort vir die kaart.", linkedinNote: "Gekopieer vir LinkedIn.", emptyBm: "Geen boekmerke of verligtings nie.", filterAll: "Almal", filterQuotes: "Aanhalings", filterPages: "Hoofstukke", filterHl: "Verligtings", hlBtn: "Verlig", notePrompt: "Kantaantekening:", citeTitle: "Akademiese verwysing", localNote: "Plaaslik gestoor." },
    fr: { barAria: "Partager l’extrait", cardBtn: "Carte", dialogTitle: "Carte de Citation", formatLabel: "Format", surfaceLabel: "Surface", surfCurrent: "Actuelle", downloadPng: "Télécharger PNG", copyImg: "Copier l’image", imgCopied: "Copié", imgFallback: "PNG téléchargé", shareImg: "Partager", socialRow: "Partager", quoteClipped: "Condensé pour la carte.", linkedinNote: "Extrait copié pour LinkedIn.", emptyBm: "Aucun signet ni surlignage.", filterAll: "Tous", filterQuotes: "Extraits", filterPages: "Chapitres", filterHl: "Surlignages", hlBtn: "Surligner", notePrompt: "Note en marge :", citeTitle: "Citation Académique", localNote: "Stocké localement." },
    it: { barAria: "Condividi brano", cardBtn: "Scheda", dialogTitle: "Scheda Citazione", formatLabel: "Formato", surfaceLabel: "Superficie", surfCurrent: "Attuale", downloadPng: "Scarica PNG", copyImg: "Copia", imgCopied: "Copiato", imgFallback: "PNG scaricato", shareImg: "Condividi", socialRow: "Condividi", quoteClipped: "Condensato per la scheda.", linkedinNote: "Copiato per LinkedIn.", emptyBm: "Nessun segnalibro o evidenziazione.", filterAll: "Tutti", filterQuotes: "Brani", filterPages: "Capitoli", filterHl: "Evidenziazioni", hlBtn: "Evidenzia", notePrompt: "Nota a margine:", citeTitle: "Citazione Accademica", localNote: "Salvato localmente." },
    de: { barAria: "Auszug teilen", cardBtn: "Karte", dialogTitle: "Zitatkarte", formatLabel: "Format", surfaceLabel: "Oberfläche", surfCurrent: "Aktuell", downloadPng: "PNG laden", copyImg: "Kopieren", imgCopied: "Kopiert", imgFallback: "PNG geladen", shareImg: "Teilen", socialRow: "Teilen", quoteClipped: "Für die Karte gekürzt.", linkedinNote: "Für LinkedIn kopiert.", emptyBm: "Noch keine Lesezeichen.", filterAll: "Alle", filterQuotes: "Auszüge", filterPages: "Kapitel", filterHl: "Markierungen", hlBtn: "Markieren", notePrompt: "Randnotiz:", citeTitle: "Zitierformat", localNote: "Lokal gespeichert." },
    ja: { barAria: "引用を共有", cardBtn: "カード", dialogTitle: "引用カード", formatLabel: "比率", surfaceLabel: "配色", surfCurrent: "現在", downloadPng: "PNG 保存", copyImg: "コピー", imgCopied: "コピー完了", imgFallback: "PNG を保存しました", shareImg: "共有", socialRow: "共有", quoteClipped: "カード用に要約。", linkedinNote: "LinkedIn 用にコピーしました。", emptyBm: "保存された項目はまだありません。", filterAll: "すべて", filterQuotes: "引用", filterPages: "章", filterHl: "ハイライト", hlBtn: "ハイライト", notePrompt: "余白メモ:", citeTitle: "学術引用", localNote: "ブラウザにローカル保存。" }
  };

  function ctext(key) {
    var lang = S.getCurrentLang();
    var dict = CARD_TEXT[lang] || CARD_TEXT.en;
    return dict[key] || CARD_TEXT.en[key] || key;
  }

  var SURFACES = {
    sienna: { canvas: "#f4efe4", surface: "#fbf7ee", ink: "#16120d", muted: "#584c3e", border: "#cdbfa6", hairline: "#e3d9c7", accent: "#aa752a", planeE: "#1d4ed8", planeV: "#0f6236", planeG: "#a81238" },
    ember: { canvas: "#14110c", surface: "#1c1811", ink: "#f0e7d6", muted: "#b6a992", border: "#3d3427", hairline: "#2a2318", accent: "#e9a13b", planeE: "#7fb2ff", planeV: "#5fd6a4", planeG: "#ff8fa1" },
    porcelain: { canvas: "#f3f5f8", surface: "#ffffff", ink: "#0a1020", muted: "#465569", border: "#b5c0cd", hairline: "#dde4ec", accent: "#0a3f9e", planeE: "#6f4c0a", planeV: "#a12362", planeG: "#075033" },
    malachite: { canvas: "#070a0f", surface: "#0e151e", ink: "#e7eef6", muted: "#a3b1bf", border: "#2b3947", hairline: "#1b2632", accent: "#35e0a1", planeE: "#f898ac", planeV: "#d7acfa", planeG: "#68d34e" }
  };

  var FORMATS = {
    square: { w: 1080, h: 1080, label: "1:1" },
    wide: { w: 1200, h: 675, label: "16:9" },
    story: { w: 1080, h: 1920, label: "9:16" }
  };

  var state = {
    barEl: null, barBmBtn: null, dialogEl: null, canvasEl: null, clippedEl: null,
    dialogBmBtn: null, activeQuote: null, lastOpener: null, format: "square", surface: "current",
    seq: 0, observer: null, bmDlg: null, bmListEl: null, bmPageBtn: null, bmCountEl: null, bmFilter: "all",
    bmOpener: null, hlNoteDialog: null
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
    var h1 = (mainEl || document).querySelector("h1") || document.querySelector("main h1");
    var title = h1 ? S.normalizeMathText(S.extractRenderedText(h1)).replace(/\s+/g, " ").trim() : (document.title || "Stochology").replace(/\s*-\s*Stochology.*$/i, "").trim();
    var orderTag = "";
    var bqs = (mainEl || document).querySelectorAll("blockquote");
    for (var i = 0; i < bqs.length; i++) {
      var m = (bqs[i].textContent || "").replace(/\s+/g, " ").match(/Layer\s+(\d{2})\s+of\s+Part\s+V[\s\S]*?\{([^}]+)\}/i);
      if (m) { orderTag = "L" + m[1] + " · {" + m[2].trim() + "}"; break; }
    }
    var lang = S.getCurrentLang();
    return {
      chapterTitle: title || "Stochology",
      orderTag: orderTag,
      lang: lang,
      dir: document.documentElement.getAttribute("dir") === "rtl" ? "rtl" : "ltr",
      siteLabel: lang === "en" ? "stochology.org" : "stochology.org/" + lang
    };
  }

  function deepUrl(quoteText) {
    var base = (window.location && (window.location.protocol === "http:" || window.location.protocol === "https:"))
      ? (window.location.origin + window.location.pathname)
      : ("https://stochology.org/" + (S.getCurrentLang() === "en" ? "" : S.getCurrentLang() + "/") + S.getCurrentPageFile());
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
    return "“" + body + "” — " + snap.meta.chapterTitle + " · Stochology";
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

  // --- Academic Citations (BibTeX, RIS, ABNT, APA 7, Chicago) ---
  function formatAcademicCitation(style, snap) {
    var meta = snap ? snap.meta : pageMeta();
    var url = snap ? snap.url : deepUrl("");
    var year = String(new Date().getFullYear());
    var ch = meta.chapterTitle || "Stochology";
    var bookTitle = "Stochology: The Theory and Ethics of Aim under Uncertainty";
    var slug = S.getCurrentPageFile().replace(/\.html$/i, "").replace(/[^a-z0-9]+/gi, "_");
    if (style === "bibtex") {
      return "@incollection{neto_" + slug + ",\n  author    = {Neto, Silvano},\n  title     = {" + ch + "},\n  booktitle = {" + bookTitle + "},\n  year      = {" + year + "},\n  url       = {" + url + "}\n}";
    }
    if (style === "ris") {
      return "TY  - CHAP\nAU  - Neto, Silvano\nTI  - " + ch + "\nT2  - " + bookTitle + "\nPY  - " + year + "\nUR  - " + url + "\nER  -";
    }
    if (style === "abnt") {
      return "NETO, Silvano. " + ch + ". In: " + bookTitle + ". Disponível em: <" + url + ">.";
    }
    if (style === "chicago") {
      return "Neto, Silvano. \"" + ch + ".\" In " + bookTitle + ". " + url + ".";
    }
    return "Neto, S. " + ch + ". In " + bookTitle + ". " + url;
  }

  function openCiteDialog(snap, opener) {
    var dlg = S.createModal({ id: "stoch-cite-dialog", title: ctext("citeTitle"), cls: "stoch-quote-dialog", opener: opener });
    var body = dlg.body;
    body.innerHTML = "";
    var styles = [["bibtex", "BibTeX"], ["ris", "RIS"], ["abnt", "ABNT"], ["apa", "APA 7"], ["chicago", "Chicago"]];
    var cur = "bibtex";
    var row = S.makeEl("div", "stoch-quote-seg-row");
    var pre = S.makeEl("pre", "stoch-cite-pre");
    pre.textContent = formatAcademicCitation(cur, snap);
    var btns = [];
    for (var i = 0; i < styles.length; i++) {
      (function (st) {
        var b = S.makeEl("button", "stoch-quote-seg-btn", { type: "button", "aria-pressed": st[0] === cur ? "true" : "false" }, st[1]);
        b.addEventListener("click", function () {
          cur = st[0];
          for (var j = 0; j < btns.length; j++) btns[j].setAttribute("aria-pressed", btns[j] === b ? "true" : "false");
          pre.textContent = formatAcademicCitation(cur, snap);
        });
        btns.push(b);
        row.appendChild(b);
      })(styles[i]);
    }
    var copyBtn = S.makeEl("button", "stoch-quote-action-btn is-primary", { type: "button" }, S.mt("copyQuote", "Copy"));
    copyBtn.addEventListener("click", function () {
      S.copyText(pre.textContent).then(function () {
        copyBtn.textContent = S.mt("copied", "Copied");
        S.announceStatus(S.mt("copied", "Copied"));
      }).catch(function () {});
    });
    body.appendChild(row);
    body.appendChild(pre);
    body.appendChild(copyBtn);
    dlg.open();
  }

  // --- Local Storage: Bookmarks + CSS Custom Highlights ---
  function readStore(key) {
    try {
      var r = window.localStorage ? window.localStorage.getItem(key) : null;
      var p = r ? JSON.parse(r) : [];
      return Array.isArray(p) ? p : [];
    } catch (e) { return []; }
  }

  function writeStore(key, list) {
    var capped = (list || []).slice(0, MAX_ITEMS);
    try { if (window.localStorage) window.localStorage.setItem(key, JSON.stringify(capped)); } catch (e) {}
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
    var walker = document.createTreeWalker(mainEl, NodeFilter.SHOW_TEXT, {
      acceptNode: function (n) {
        if (!n.nodeValue) return NodeFilter.FILTER_REJECT;
        if (n.parentElement && n.parentElement.closest("mjx-container, script, style, svg")) return NodeFilter.FILTER_REJECT;
        return NodeFilter.FILTER_ACCEPT;
      }
    });
    var normStr = "";
    var posNode = [], posStart = [], posEnd = [];
    var prevWasSpace = false, prevBlock = null, node;
    while ((node = walker.nextNode())) {
      var txt = node.nodeValue;
      var blk = blockOf(node);
      if (prevBlock && blk !== prevBlock && normStr.length > 0 && !prevWasSpace) {
        normStr += " ";
        posNode.push(node); posStart.push(0); posEnd.push(0);
        prevWasSpace = true;
      }
      prevBlock = blk;
      for (var j = 0; j < txt.length; j++) {
        var ch = txt.charAt(j);
        if (/\s/.test(ch)) {
          if (normStr.length > 0) {
            if (!prevWasSpace) {
              normStr += " ";
              posNode.push(node); posStart.push(j); posEnd.push(j + 1);
              prevWasSpace = true;
            } else if (posNode[posNode.length - 1] === node) {
              posEnd[posEnd.length - 1] = j + 1;
            }
          }
        } else {
          normStr += ch;
          posNode.push(node); posStart.push(j); posEnd.push(j + 1);
          prevWasSpace = false;
        }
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

  function addHighlightFromSelection(snap) {
    if (!snap || !snap.fullText) return;
    var list = readHighlights();
    var lang = S.getCurrentLang(), page = S.getCurrentPageFile();
    var exists = -1;
    for (var i = 0; i < list.length; i++) {
      if (list[i].lang === lang && list[i].pageFile === page && list[i].quote === snap.fullText) { exists = i; break; }
    }
    if (exists !== -1) {
      list.splice(exists, 1);
      writeStore(HL_KEY, list);
      applyPageHighlights();
      S.announceStatus(S.mt("removedBm", "Removed"));
      return false;
    }
    var sel = window.getSelection ? window.getSelection() : null;
    var hid = sel && sel.rangeCount ? findHeadingIdBefore(sel.getRangeAt(0)) : "";
    list.unshift({
      id: "hl-" + Date.now() + "-" + Math.random().toString(36).slice(2, 6),
      lang: lang,
      pageFile: page,
      fragment: deepUrl(snap.fullText).split("#")[1] ? ("#" + deepUrl(snap.fullText).split("#")[1]) : (hid ? "#" + hid : ""),
      chapterTitle: snap.meta ? snap.meta.chapterTitle : "Stochology",
      quote: snap.fullText,
      note: "",
      createdAt: new Date().toISOString()
    });
    writeStore(HL_KEY, list);
    applyPageHighlights();
    S.announceStatus(S.mt("savedBm", "Saved"));
    return true;
  }

  function findPageBmIdx(list, lang, page) {
    for (var i = 0; i < list.length; i++) if (list[i].type === "page" && list[i].lang === lang && list[i].pageFile === page) return i;
    return -1;
  }

  function findQuoteBmIdx(list, lang, page, q) {
    for (var i = 0; i < list.length; i++) if (list[i].type === "quote" && list[i].lang === lang && list[i].pageFile === page && list[i].quote === q) return i;
    return -1;
  }

  function togglePageBookmark() {
    var list = readBookmarks();
    var lang = S.getCurrentLang(), page = S.getCurrentPageFile();
    var idx = findPageBmIdx(list, lang, page);
    if (idx !== -1) {
      list.splice(idx, 1);
      writeStore(BM_KEY, list);
      S.announceStatus(S.mt("removedBm", "Bookmark removed"));
      renderBmList();
      return false;
    }
    var meta = pageMeta();
    var headings = document.querySelectorAll("main h2[id], main h3[id]"), frag = "";
    for (var i = 0; i < headings.length; i++) {
      if (headings[i].getBoundingClientRect().top <= 140) frag = "#" + headings[i].id;
      else break;
    }
    list.unshift({ id: "bm-" + Date.now(), type: "page", lang: lang, pageFile: page, fragment: frag, chapterTitle: meta.chapterTitle, orderTag: meta.orderTag, quote: "", createdAt: new Date().toISOString() });
    writeStore(BM_KEY, list);
    S.announceStatus(S.mt("chapterSaved", "Chapter bookmarked"));
    renderBmList();
    return true;
  }

  function toggleQuoteBookmark(snap) {
    if (!snap || !snap.fullText) return false;
    var list = readBookmarks();
    var lang = (snap.meta && snap.meta.lang) || S.getCurrentLang(), page = S.getCurrentPageFile();
    var idx = findQuoteBmIdx(list, lang, page, snap.fullText);
    if (idx !== -1) {
      list.splice(idx, 1);
      writeStore(BM_KEY, list);
      S.announceStatus(S.mt("removedBm", "Bookmark removed"));
      renderBmList();
      return false;
    }
    var hash = snap.url.indexOf("#") !== -1 ? snap.url.slice(snap.url.indexOf("#")) : "";
    list.unshift({ id: "bm-" + Date.now(), type: "quote", lang: lang, pageFile: page, fragment: hash, chapterTitle: snap.meta.chapterTitle, orderTag: snap.meta.orderTag, quote: snap.fullText, createdAt: new Date().toISOString() });
    writeStore(BM_KEY, list);
    S.announceStatus(S.mt("savedBm", "Bookmarked"));
    renderBmList();
    return true;
  }

  function syncBmBtn(btn, saved, withLabel) {
    if (!btn) return;
    btn.classList.toggle("is-bookmarked", !!saved);
    btn.setAttribute("aria-pressed", saved ? "true" : "false");
    var tip = S.mt(saved ? "savedBm" : "saveBm", saved ? "Bookmarked" : "Bookmark");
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
    var pageSaved = findPageBmIdx(bms, S.getCurrentLang(), S.getCurrentPageFile()) !== -1;
    var badge = document.querySelector("#stoch-bookmarks-toggle .stoch-bm-badge");
    var tgl = document.getElementById("stoch-bookmarks-toggle");
    if (badge) { badge.hidden = total === 0; badge.textContent = total > 99 ? "99+" : String(total); }
    if (tgl) tgl.classList.toggle("is-page-saved", pageSaved);
    if (state.bmCountEl) state.bmCountEl.textContent = String(total);
    if (state.bmPageBtn) {
      state.bmPageBtn.setAttribute("aria-pressed", pageSaved ? "true" : "false");
      var lbl = state.bmPageBtn.querySelector(".stoch-quote-btn-label");
      if (lbl) lbl.textContent = S.mt(pageSaved ? "chapterSaved" : "saveChapter", pageSaved ? "Chapter bookmarked" : "Bookmark chapter");
      var os = state.bmPageBtn.querySelector("svg");
      if (os && os.parentNode) os.parentNode.replaceChild(svgIcon(pageSaved ? "bookmarkFilled" : "bookmark"), os);
    }
    var snap = state.activeQuote;
    var qSaved = !!(snap && findQuoteBmIdx(bms, snap.meta.lang, S.getCurrentPageFile(), snap.fullText) !== -1);
    syncBmBtn(state.barBmBtn, qSaved, false);
    syncBmBtn(state.dialogBmBtn, qSaved, true);
  }

  // --- Canvas Quote Card Rendering ---
  function readTok(styles, k, fb) {
    var v = styles ? styles.getPropertyValue(k) : "";
    return v && v.trim() ? v.trim() : fb;
  }

  function resolvePalette(id) {
    if (id && id !== "current" && SURFACES[id]) return SURFACES[id];
    var st = window.getComputedStyle(document.documentElement);
    return {
      canvas: readTok(st, "--canvas", "#ffffff"), surface: readTok(st, "--surface", "#f9f8f3"),
      ink: readTok(st, "--ink", "#161209"), muted: readTok(st, "--muted", "#534e40"),
      border: readTok(st, "--border", "#c0baaa"), hairline: readTok(st, "--hairline", "#ddd9ce"),
      accent: readTok(st, "--accent", "#715900"), planeE: readTok(st, "--plane-e", "#8c2e87"),
      planeV: readTok(st, "--plane-v", "#006876"), planeG: readTok(st, "--plane-g", "#715900")
    };
  }

  function fontStacks(lang) {
    var body = '"Literata", "Charter", Georgia, serif', load = '400 44px "Literata"';
    if (lang === "ar") { body = '"Noto Naskh Arabic", "Noto Sans Arabic", serif'; load = '400 44px "Noto Naskh Arabic"'; }
    else if (lang === "hi") { body = '"Noto Serif Devanagari", serif'; load = '400 44px "Noto Serif Devanagari"'; }
    else if (lang === "zh-CN") { body = '"Noto Serif CJK SC", "Songti SC", serif'; load = ""; }
    else if (lang === "ja") { body = '"Noto Serif CJK JP", "Hiragino Mincho ProN", serif'; load = ""; }
    return { body: body, label: '"Courier Prime", "Archivo Narrow", monospace', load: load };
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
      ? Promise.race([Promise.all([document.fonts.ready, fs.load ? document.fonts.load(fs.load) : Promise.resolve(), document.fonts.load('400 22px "Courier Prime"')]).catch(function () {}), new Promise(function (r) { setTimeout(r, 320); })])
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
      var pts = [[cx - r * 0.866, hy + 2 + r * 0.55, pal.planeE], [cx, hy + 2 - r, pal.planeV], [cx + r * 0.866, hy + 2 + r * 0.55, pal.planeG]];
      for (var pi = 0; pi < 3; pi++) {
        ctx.fillStyle = pal.surface; ctx.beginPath(); ctx.arc(pts[pi][0], pts[pi][1], 4, 0, Math.PI * 2); ctx.fill();
        ctx.strokeStyle = pts[pi][2]; ctx.lineWidth = 2.6; ctx.stroke();
      }
      ctx.fillStyle = pal.ink; ctx.font = "700 22px " + fs.label; ctx.textBaseline = "middle"; ctx.direction = rtl ? "rtl" : "ltr"; ctx.textAlign = rtl ? "right" : "left";
      ctx.fillText("STOCHOLOGY", rtl ? iStart - 46 : iStart + 46, hy + 3);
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

  function dlBlob(blob, filename) {
    var u = URL.createObjectURL(blob), a = document.createElement("a");
    a.href = u; a.download = filename; document.body.appendChild(a); a.click(); document.body.removeChild(a);
    setTimeout(function () { URL.revokeObjectURL(u); }, 1500);
  }

  function openSocial(ch, snap) {
    if (!snap) return;
    var u = socialUrls(snap)[ch];
    if (!u) return;
    if (ch === "linkedin") { S.copyText(shareCaption(snap, 380) + "\n" + snap.url).catch(function () {}); S.announceStatus(ctext("linkedinNote")); }
    window.open(u, "_blank", "noopener,noreferrer");
  }

  function ensureCardDialog() {
    if (state.dialogEl) return state.dialogEl;
    var mdl = S.createModal({
      id: "stoch-quote-dialog",
      title: ctext("dialogTitle"),
      cls: "stoch-quote-dialog",
      onClose: function () {
        if (state.observer) { state.observer.disconnect(); state.observer = null; }
      }
    });
    var body = mdl.body;
    var stage = S.makeEl("div", "stoch-quote-preview-stage");
    var canvas = S.makeEl("canvas", "stoch-quote-canvas", { "aria-label": ctext("dialogTitle") });
    stage.appendChild(canvas);
    var clipped = S.makeEl("p", "stoch-quote-clipped-note", { hidden: "hidden" }, ctext("quoteClipped"));

    var ctrls = S.makeEl("div", "stoch-quote-controls");
    var fmtG = S.makeEl("div", "stoch-quote-ctrl-group");
    fmtG.appendChild(S.makeEl("span", "stoch-quote-ctrl-label", null, ctext("formatLabel")));
    var fmtRow = S.makeEl("div", "stoch-quote-seg-row"), fmtBtns = [];
    ["square", "wide", "story"].forEach(function (fk) {
      var b = S.makeEl("button", "stoch-quote-seg-btn", { type: "button", "data-format": fk, "aria-pressed": state.format === fk ? "true" : "false" }, FORMATS[fk].label);
      b.addEventListener("click", function () {
        state.format = fk;
        fmtBtns.forEach(function (x) { x.setAttribute("aria-pressed", x === b ? "true" : "false"); });
        renderCard();
      });
      fmtBtns.push(b); fmtRow.appendChild(b);
    });
    fmtG.appendChild(fmtRow);

    var surfG = S.makeEl("div", "stoch-quote-ctrl-group");
    surfG.appendChild(S.makeEl("span", "stoch-quote-ctrl-label", null, ctext("surfaceLabel")));
    var surfRow = S.makeEl("div", "stoch-quote-seg-row"), surfBtns = [];
    [["current", ctext("surfCurrent"), null], ["sienna", "Sienna", "#fbf7ee/#aa752a"], ["ember", "Ember", "#1c1811/#e9a13b"], ["porcelain", "Porcelain", "#ffffff/#0a3f9e"], ["malachite", "Malachite", "#0e151e/#35e0a1"]].forEach(function (sp) {
      var b = S.makeEl("button", "stoch-quote-seg-btn stoch-quote-surf-btn", { type: "button", "data-surface": sp[0], "aria-pressed": state.surface === sp[0] ? "true" : "false" });
      var dot = S.makeEl("span", "stoch-quote-swatch", { "aria-hidden": "true" });
      if (sp[2]) { var ps = sp[2].split("/"); dot.style.background = "linear-gradient(135deg," + ps[0] + " 50%," + ps[1] + " 50%)"; }
      b.appendChild(dot); b.appendChild(S.makeEl("span", null, null, sp[1]));
      b.addEventListener("click", function () {
        state.surface = sp[0];
        surfBtns.forEach(function (x) { x.setAttribute("aria-pressed", x === b ? "true" : "false"); });
        renderCard();
      });
      surfBtns.push(b); surfRow.appendChild(b);
    });
    surfG.appendChild(surfRow);
    ctrls.appendChild(fmtG); ctrls.appendChild(surfG);

    var pRow = S.makeEl("div", "stoch-quote-actions-primary");
    var dl = S.makeEl("button", "stoch-quote-action-btn is-primary", { type: "button" });
    dl.appendChild(svgIcon("download")); dl.appendChild(S.makeEl("span", "stoch-quote-btn-label", null, ctext("downloadPng")));
    dl.addEventListener("click", function () {
      toBlob(canvas).then(function (b) { dlBlob(b, "stochology-" + S.getCurrentPageFile().replace(/\.html$/i, "") + "-" + state.format + ".png"); }).catch(function () {});
    });
    pRow.appendChild(dl);

    var cpImg = S.makeEl("button", "stoch-quote-action-btn", { type: "button" });
    cpImg.appendChild(svgIcon("copy")); cpImg.appendChild(S.makeEl("span", "stoch-quote-btn-label", null, ctext("copyImg")));
    cpImg.addEventListener("click", function () {
      toBlob(canvas).then(function (b) {
        if (navigator.clipboard && navigator.clipboard.write && window.ClipboardItem) {
          return navigator.clipboard.write([new window.ClipboardItem({ "image/png": b })]).then(function () { S.announceStatus(ctext("imgCopied")); });
        }
        dlBlob(b, "stochology-quote-" + state.format + ".png");
        S.announceStatus(ctext("imgFallback"));
      }).catch(function () {});
    });
    pRow.appendChild(cpImg);

    if (navigator.share) {
      var shBtn = S.makeEl("button", "stoch-quote-action-btn", { type: "button" });
      shBtn.appendChild(svgIcon("share")); shBtn.appendChild(S.makeEl("span", "stoch-quote-btn-label", null, ctext("shareImg")));
      shBtn.addEventListener("click", function () {
        var snap = state.activeQuote; if (!snap) return;
        toBlob(canvas).then(function (b) {
          var f = new File([b], "stochology-quote.png", { type: "image/png" });
          var p = { title: snap.meta.chapterTitle, text: shareCaption(snap, 260), url: snap.url };
          return navigator.share(navigator.canShare && navigator.canShare({ files: [f] }) ? { title: p.title, text: p.text, url: p.url, files: [f] } : p);
        }).catch(function () {});
      });
      pRow.appendChild(shBtn);
    }

    var sRow = S.makeEl("div", "stoch-quote-actions-social");
    sRow.appendChild(S.makeEl("span", "stoch-quote-social-label", null, ctext("socialRow")));
    var dBm = S.makeEl("button", "stoch-quote-social-btn stoch-quote-bm-btn", { type: "button" });
    dBm.appendChild(svgIcon("bookmark")); dBm.appendChild(S.makeEl("span", "stoch-quote-btn-label", null, S.mt("saveBm", "Bookmark")));
    dBm.addEventListener("click", function () { toggleQuoteBookmark(state.activeQuote); syncBmIndicators(); });
    sRow.appendChild(dBm); state.dialogBmBtn = dBm;

    var citeBtn = S.makeEl("button", "stoch-quote-social-btn", { type: "button" });
    citeBtn.appendChild(svgIcon("cite")); citeBtn.appendChild(S.makeEl("span", null, null, S.mt("cite", "Cite")));
    citeBtn.addEventListener("click", function () { openCiteDialog(state.activeQuote, citeBtn); });
    sRow.appendChild(citeBtn);

    [["x", "X"], ["linkedin", "LinkedIn"], ["whatsapp", "WhatsApp"], ["bluesky", "Bluesky"]].forEach(function (ch) {
      var sb = S.makeEl("button", "stoch-quote-social-btn", { type: "button", "aria-label": ch[1] });
      sb.appendChild(svgIcon(ch[0])); sb.appendChild(S.makeEl("span", null, null, ch[1]));
      sb.addEventListener("click", function () { openSocial(ch[0], state.activeQuote); });
      sRow.appendChild(sb);
    });

    body.appendChild(stage); body.appendChild(clipped); body.appendChild(ctrls); body.appendChild(pRow); body.appendChild(sRow);
    state.dialogEl = mdl; state.canvasEl = canvas; state.clippedEl = clipped;
    return mdl;
  }

  function openCard(snap, opener) {
    if (!snap) return;
    S.closeAllMenus();
    state.activeQuote = snap;
    var mdl = ensureCardDialog();
    state.clippedEl.hidden = !snap.clipped;
    syncBmIndicators();
    mdl.open(opener);
    if (window.MutationObserver && !state.observer) {
      state.observer = new window.MutationObserver(function () { if (state.surface === "current") renderCard(); });
      state.observer.observe(document.documentElement, { attributes: true, attributeFilter: ["class", "style", "data-stoch-spectrum"] });
    }
    renderCard();
  }

  // --- Bookmarks & Highlights Dialog ---
  function bmHref(it) {
    if (!it || typeof it !== "object") return S.getSiteRoot() + "index.html";
    var lang = typeof it.lang === "string" && ALLOWED_LANGS[it.lang] ? it.lang : "en";
    var page = typeof it.pageFile === "string" && SAFE_PAGE_FILE_RE.test(it.pageFile) ? it.pageFile : "index.html";
    var frag = sanitizeFragment(it.fragment);
    return S.getSiteRoot() + (lang !== "en" ? lang + "/" : "") + page + (frag || "");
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
    if (!rows.length) { el.appendChild(S.makeEl("p", "stoch-bm-empty", null, ctext("emptyBm"))); syncBmIndicators(); return; }

    rows.forEach(function (rowObj) {
      var it = rowObj.raw, card = S.makeEl("article", "stoch-bm-item");
      var head = S.makeEl("div", "stoch-bm-item-head"), meta = S.makeEl("div", "stoch-bm-meta");
      var badgeKey = rowObj.kind === "hl" ? "filterHl" : rowObj.kind === "quote" ? "filterQuotes" : "filterPages";
      meta.appendChild(S.makeEl("span", "stoch-bm-type", null, ctext(badgeKey)));
      if (it.lang && it.lang !== S.getCurrentLang()) meta.appendChild(S.makeEl("span", "stoch-bm-lang", null, it.lang));
      var a = S.makeEl("a", "stoch-bm-link", { href: bmHref(it) }, it.chapterTitle || it.pageFile);
      a.addEventListener("click", function () { if (it.pageFile === S.getCurrentPageFile() && it.lang === S.getCurrentLang() && state.bmDlg) state.bmDlg.close(); });
      meta.appendChild(a); head.appendChild(meta);

      var acts = S.makeEl("div", "stoch-bm-item-actions");
      if (it.quote) {
        var cBtn = S.makeEl("button", "stoch-bm-mini-btn", { type: "button" }, ctext("openCard"));
        cBtn.addEventListener("click", function () {
          if (state.bmDlg) state.bmDlg.close();
          openCard({ fullText: it.quote, cardText: trimAtWord(it.quote, 520).text, clipped: it.quote.length > 520, url: "https://stochology.org/" + (it.lang === "en" ? "" : it.lang + "/") + it.pageFile + (it.fragment || ""), meta: { chapterTitle: it.chapterTitle || "Stochology", orderTag: it.orderTag || "", lang: it.lang || S.getCurrentLang(), dir: it.lang === "ar" ? "rtl" : "ltr", siteLabel: "stochology.org" } }, document.getElementById("stoch-bookmarks-toggle"));
        });
        acts.appendChild(cBtn);
      }
      if (rowObj.store === "hl") {
        var nBtn = S.makeEl("button", "stoch-bm-mini-btn", { type: "button", title: ctext("notePrompt") }, "✎");
        nBtn.addEventListener("click", function () {
          var box = card.querySelector(".stoch-bm-note-edit");
          if (box) { box.hidden = !box.hidden; return; }
          box = S.makeEl("div", "stoch-bm-note-edit");
          var inp = S.makeEl("input", "stoch-bm-note-input", { type: "text", value: it.note || "", placeholder: ctext("notePrompt") });
          var sv = S.makeEl("button", "stoch-bm-mini-btn", { type: "button" }, "✓");
          sv.addEventListener("click", function () {
            var cur = readHighlights();
            for (var k = 0; k < cur.length; k++) if (cur[k].id === it.id) cur[k].note = inp.value.trim();
            writeStore(HL_KEY, cur); renderBmList();
          });
          box.appendChild(inp); box.appendChild(sv); card.appendChild(box); inp.focus();
        });
        acts.appendChild(nBtn);
      }
      var del = S.makeEl("button", "stoch-bm-mini-btn stoch-bm-del-btn", { type: "button", "aria-label": "Remove" }, "✕");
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

    var flt = S.makeEl("div", "stoch-bm-filters"), fBtns = [];
    [["all", "filterAll"], ["quotes", "filterQuotes"], ["pages", "filterPages"], ["hl", "filterHl"]].forEach(function (sp) {
      var b = S.makeEl("button", "stoch-quote-seg-btn", { type: "button", "aria-pressed": state.bmFilter === sp[0] ? "true" : "false" }, ctext(sp[1]));
      b.addEventListener("click", function () {
        state.bmFilter = sp[0];
        fBtns.forEach(function (x) { x.setAttribute("aria-pressed", x === b ? "true" : "false"); });
        renderBmList();
      });
      fBtns.push(b); flt.appendChild(b);
    });
    tb.appendChild(flt);

    var listEl = S.makeEl("div", "stoch-bm-list");
    var foot = S.makeEl("div", "stoch-bm-footer");
    foot.appendChild(S.makeEl("span", "stoch-bm-local-note", null, ctext("localNote")));
    var fBtnsRow = S.makeEl("div", "stoch-bm-footer-btns");

    var mdBtn = S.makeEl("button", "stoch-bm-mini-btn", { type: "button" }, S.mt("copyMd", "Copy Markdown"));
    mdBtn.addEventListener("click", function () {
      var lines = readBookmarks().concat(readHighlights()).map(function (it) {
        var u = "https://stochology.org/" + (it.lang === "en" ? "" : it.lang + "/") + it.pageFile + (it.fragment || "");
        return "- **[" + (it.chapterTitle || it.pageFile) + "](" + u + ")**" + (it.quote ? ": “" + it.quote + "”" : "") + (it.note ? " — *" + it.note + "*" : "");
      });
      if (lines.length) S.copyText(lines.join("\n")).then(function () { S.announceStatus(S.mt("copied", "Copied")); });
    });

    var expBtn = S.makeEl("button", "stoch-bm-mini-btn", { type: "button" }, S.mt("exportVault", "Export JSON"));
    expBtn.addEventListener("click", function () {
      var payload = { exportedAt: new Date().toISOString(), bookmarks: readBookmarks(), highlights: readHighlights(), autopsies: readStore(AUTOPSY_KEY) };
      dlBlob(new Blob([JSON.stringify(payload, null, 2)], { type: "application/json" }), "stochology-vault.json");
    });

    var impInp = S.makeEl("input", "sr-only", { type: "file", accept: "application/json" });
    var impBtn = S.makeEl("button", "stoch-bm-mini-btn", { type: "button" }, S.mt("importVault", "Import JSON"));
    impBtn.addEventListener("click", function () { impInp.click(); });
    impInp.addEventListener("change", function () {
      var f = impInp.files && impInp.files[0]; if (!f) return;
      var reader = new FileReader();
      reader.onload = function () {
        try {
          var p = JSON.parse(String(reader.result || "{}"));
          if (Array.isArray(p.bookmarks)) {
            writeStore(BM_KEY, p.bookmarks.map(function (r) { return sanitizeImportedRecord(r, "bm"); }).filter(Boolean));
          }
          if (Array.isArray(p.highlights)) {
            writeStore(HL_KEY, p.highlights.map(function (r) { return sanitizeImportedRecord(r, "hl"); }).filter(Boolean));
            applyPageHighlights();
          }
          if (Array.isArray(p.autopsies)) {
            writeStore(AUTOPSY_KEY, p.autopsies.map(function (r) { return sanitizeImportedRecord(r, "autopsy"); }).filter(Boolean));
          }
          renderBmList();
        } catch (e) {}
      };
      reader.readAsText(f); impInp.value = "";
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

    fBtnsRow.appendChild(mdBtn); fBtnsRow.appendChild(expBtn); fBtnsRow.appendChild(impBtn); fBtnsRow.appendChild(impInp); fBtnsRow.appendChild(clrBtn);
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
    var bar = S.makeEl("div", "stoch-quote-bar", { id: "stoch-quote-bar", role: "toolbar", "aria-label": ctext("barAria"), hidden: "hidden" });
    bar.addEventListener("mousedown", function (e) { e.preventDefault(); });

    var cardBtn = S.makeEl("button", "stoch-quote-btn is-primary", { type: "button", title: S.mt("quoteCard", "Card"), "aria-label": S.mt("quoteCard", "Card") });
    cardBtn.appendChild(svgIcon("card")); cardBtn.appendChild(S.makeEl("span", "stoch-quote-btn-label", null, ctext("cardBtn")));
    cardBtn.addEventListener("click", function () { var s = state.activeQuote; hideBar(); openCard(s, cardBtn); });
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

    var hlBtn = S.makeEl("button", "stoch-quote-btn", { type: "button", title: ctext("hlBtn"), "aria-label": ctext("hlBtn") });
    hlBtn.appendChild(svgIcon("hl"));
    hlBtn.addEventListener("click", function () { addHighlightFromSelection(state.activeQuote); });
    bar.appendChild(hlBtn);

    var citeBtn = S.makeEl("button", "stoch-quote-btn", { type: "button", title: S.mt("cite", "Cite"), "aria-label": S.mt("cite", "Cite") });
    citeBtn.appendChild(svgIcon("cite"));
    citeBtn.addEventListener("click", function () { var s = state.activeQuote; hideBar(); openCiteDialog(s, citeBtn); });
    bar.appendChild(citeBtn);

    [["x", "X"], ["linkedin", "LinkedIn"], ["whatsapp", "WhatsApp"], ["bluesky", "Bluesky"]].forEach(function (ch) {
      var b = S.makeEl("button", "stoch-quote-btn", { type: "button", title: ch[1], "aria-label": ch[1] });
      b.appendChild(svgIcon(ch[0])); b.addEventListener("click", function () { openSocial(ch[0], state.activeQuote); });
      bar.appendChild(b);
    });

    if (navigator.share) {
      var nb = S.makeEl("button", "stoch-quote-btn", { type: "button", "aria-label": "Share" });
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
    var vw = document.documentElement.clientWidth || window.innerWidth, vh = window.innerHeight || document.documentElement.clientHeight;
    var mb = document.getElementById("mdbook-menu-bar"), minT = (mb ? Math.max(52, mb.getBoundingClientRect().bottom) : 52) + 8;
    if (r.bottom < minT - 24 || r.top > vh - 12) { hideBar(); return; }
    var bw = bar.offsetWidth || 320, bh = bar.offsetHeight || 42, cx = r.left + r.width / 2;
    var left = Math.max(8, Math.min(vw - bw - 8, Math.round(cx - bw / 2)));
    var pl = "top", top = Math.round(r.top - bh - 10);
    if (top < minT) { pl = "bottom"; top = Math.min(vh - bh - 8, Math.round(r.bottom + 10)); }
    bar.setAttribute("data-placement", pl);
    bar.style.left = left + "px"; bar.style.top = top + "px";
    bar.style.setProperty("--stoch-caret-x", Math.max(16, Math.min(bw - 16, Math.round(cx - left))) + "px");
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
})();
