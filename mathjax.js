(function () {
  "use strict";

  var REPO_URL = "https://github.com/0b3st4f3r4/stochology";

  function getPathToRoot() {
    if (typeof window !== "undefined" && typeof window.path_to_root === "string") {
      return window.path_to_root;
    }
    if (typeof path_to_root === "string") {
      return path_to_root;
    }
    return "";
  }

  var TRANSLATED_LANGS = ["pt-BR", "es", "zh-CN", "hi", "ru", "ar", "af", "fr", "it", "de", "ja"];

  function matchTranslatedLang(candidate) {
    if (!candidate) return null;
    var norm = String(candidate).trim().toLowerCase();
    for (var i = 0; i < TRANSLATED_LANGS.length; i++) {
      if (TRANSLATED_LANGS[i].toLowerCase() === norm) return TRANSLATED_LANGS[i];
    }
    return null;
  }

  function getCurrentLang() {
    if (typeof document !== "undefined" && document.documentElement) {
      var htmlLang = matchTranslatedLang(document.documentElement.getAttribute("lang"));
      if (htmlLang) return htmlLang;
    }
    if (typeof window !== "undefined" && window.location && typeof window.location.pathname === "string") {
      var parts = window.location.pathname.split("/");
      var dirs = parts.slice(0, -1);
      for (var i = dirs.length - 1; i >= 0; i--) {
        var hit = matchTranslatedLang(dirs[i]);
        if (hit) return hit;
      }
    }
    return "en";
  }

  function getSiteRoot() {
    var root = getPathToRoot();
    return getCurrentLang() === "en" ? root : root + "../";
  }

  function getCurrentPageFile() {
    if (typeof window === "undefined" || !window.location || typeof window.location.pathname !== "string") {
      return "index.html";
    }
    var path = window.location.pathname;
    if (!path || path.charAt(path.length - 1) === "/") return "index.html";
    var seg = path.slice(path.lastIndexOf("/") + 1);
    if (!seg || matchTranslatedLang(seg)) return "index.html";
    return seg;
  }

  var UI_TEXT = {
    scrollToTop: ["Scroll to top", "Voltar ao topo"],
    readingStudioTitle: ["Reading & accessibility studio", "Estúdio de leitura e acessibilidade"],
    studioAria: ["Reading and accessibility studio", "Estúdio de leitura e acessibilidade"],
    textSize: ["Text size", "Tamanho do texto"],
    decreaseText: ["Decrease text size", "Diminuir tamanho do texto"],
    increaseText: ["Increase text size", "Aumentar tamanho do texto"],
    typeface: ["Typeface", "Tipografia"],
    lineSpacing: ["Line spacing", "Entrelinha"],
    spacingCompact: ["Compact", "Compacta"],
    spacingStandard: ["Standard", "Padrão"],
    spacingRelaxed: ["Relaxed", "Ampla"],
    alignment: ["Alignment", "Alinhamento"],
    alignAuto: ["Auto", "Auto"],
    alignLeft: ["Left", "Esquerda"],
    alignJustify: ["Justify", "Justificado"],
    focusMode: ["Focus mode", "Modo foco"],
    highContrast: ["High contrast", "Alto contraste"],
    resetDefaults: ["Reset defaults", "Restaurar padrão"],
    outlineTitle: ["On this page", "Nesta página"],
    outlineHeader: ["On This Page", "Nesta página"],
    languageTitle: ["Switch language", "Alternar idioma"],
    pdfTitle: ["Download PDF editions", "Baixar edições em PDF"],
    helpTitle: ["Guide, controls & shortcuts (?)", "Guia, controles e atalhos (?)"],
    moreTitle: ["More tools", "Mais opções"],
    moreOutline: ["On This Page", "Nesta página"],
    moreLanguage: ["Language", "Idioma"],
    morePdf: ["PDF Editions", "Edições em PDF"],
    moreRepo: ["GitHub Repository", "Repositório GitHub"],
    plateZoomBtn: ["⤢ Zoom Plate", "⤢ Ampliar prancha"],
    plateZoomAria: ["Open plate in full-screen zoom modal", "Abrir prancha em modo ampliado"],
    plateFallbackTitle: ["Editorial Plate", "Prancha editorial"],
    svgZoomBtn: ["⤢ Zoom SVG", "⤢ Ampliar SVG"],
    svgZoomAria: ["Open SVG diagram in full-screen zoom modal", "Abrir diagrama SVG em modo ampliado"],
    svgFallbackTitle: ["SVG Architectural Diagram", "Diagrama arquitetural SVG"],
    zoomOut: ["Zoom out", "Reduzir zoom"],
    zoomReset: ["Reset zoom to 100%", "Restaurar zoom para 100%"],
    zoomIn: ["Zoom in", "Aumentar zoom"],
    zoomClose: ["✕ Close", "✕ Fechar"],
    zoomCloseAria: ["Close zoom modal", "Fechar janela de ampliação"],
    announcePalette: ["Palette: {v}", "Paleta: {v}"],
    announceScale: ["Text size {v}%", "Tamanho do texto {v}%"],
    announceFont: ["Typeface: {v}", "Tipografia: {v}"],
    announceLeading: ["Line spacing: {v}", "Entrelinha: {v}"],
    announceAlign: ["Alignment: {v}", "Alinhamento: {v}"],
    announceFocusOn: ["Focus mode enabled", "Modo foco ativado"],
    announceFocusOff: ["Focus mode disabled", "Modo foco desativado"],
    announceContrastOn: ["High contrast enabled", "Alto contraste ativado"],
    announceContrastOff: ["High contrast disabled", "Alto contraste desativado"],
    announceReset: ["Reading settings reset to defaults", "Configurações de leitura restauradas"],
    helpDialogTitle: ["Stochology Reader Guide", "Guia de Leitura — Stochology"],
    helpCloseAria: ["Close reader guide", "Fechar guia de leitura"],
    helpTabGuide: ["Guide", "Guia"],
    helpTabControls: ["Controls", "Controles"],
    helpTabShortcuts: ["Shortcuts", "Atalhos"],
    helpTriadHeading: ["Nuclear Triad Planes", "Planos da Tríade Nuclear"],
    helpPlaneETitle: ["Epistemic Margin (E)", "Margem Epistêmica (E)"],
    helpPlaneEDesc: ["Archive, missingness, design effects, and identification bounds.", "Arquivo, dados faltantes, efeitos de desenho e limites de identificação."],
    helpPlaneVTitle: ["Vital Margin (V)", "Margem Vital (V)"],
    helpPlaneVDesc: ["World survival time, physical buffers, and recovery capacity before ruin.", "Tempo de sobrevivência no mundo, reservas físicas e capacidade de recuperação antes da ruína."],
    helpPlaneGTitle: ["Institutional Governance (G)", "Governança Institucional (G)"],
    helpPlaneGDesc: ["Institution, capture resistance, reflexive brakes, and non-discounted testimony.", "Instituição, resistência à captura, freios reflexivos e testemunho não descontado."],
    helpArchHeading: ["Book Architecture", "Arquitetura do Livro"],
    helpArchPrologue: ["Prologue 00 — Aim Among Mirrors: historical ground and the weakest link.", "Prólogo 00 — Aim Among Mirrors: fundamento histórico e o elo mais fraco."],
    helpArchParts: ["Parts I–VII (Chapters 01–99) — Intuitive entry, mathematical/philosophical/natural bases, foundations, running framework, 35-order multilayer architecture, laminar trajectory, and superposed aim.", "Partes I–VII (Capítulos 01–99) — Entrada intuitiva, bases matemáticas/filosóficas/naturais, fundamentos, arcabouço, arquitetura em 35 ordens, trajetória laminar e mira superposta."],
    helpArchApp: ["Appendices A–G — Quantitative derivations, grammar & Table B.1, primary sources, claim ledger, lexicon, audit map, and glossary.", "Apêndices A–G — Derivações quantitativas, gramática e Tabela B.1, fontes primárias, registro de alegações, léxico, mapa de auditoria e glossário."],
    helpLayerHeading: ["Part V Layer Tag Decoder", "Decodificador da Parte V"],
    helpLayerDesc: ["Each Part V header (L01–L35) pairs a unique guard triple from sites T1–T7 with an (E, V, G) functional signature across strata S1–S7.", "Cada cabeçalho da Parte V (L01–L35) combina uma trinca única de sítios de guarda T1–T7 com uma assinatura funcional (E, V, G) nos estratos S1–S7."],
    helpCtrlPalette: ["Palettes (12 + Auto): Switch across 6 light and 6 dark mineral/pigment surfaces or follow OS preference.", "Paletas (12 + Auto): Alterne entre 6 superfícies claras e 6 escuras ou siga a preferência do sistema."],
    helpCtrlStudio: ["Aa Reading & Accessibility Studio: Adjust text scale (85%–130%), 7 reading typefaces, line spacing, alignment, focus mode, and high contrast.", "Aa Estúdio de Leitura e Acessibilidade: Ajuste escala (85%–130%), 7 tipografias, entrelinha, alinhamento, modo foco e alto contraste."],
    helpCtrlOutline: ["On This Page: Jump between section headings (h2, h3) and track current reading position.", "Nesta página: Navegue entre seções (h2, h3) e acompanhe a posição atual de leitura."],
    helpCtrlSearch: ["Search (/): Full-text book search across chapters and headings.", "Busca (/): Pesquisa textual em todos os capítulos e cabeçalhos."],
    helpCtrlEditions: ["Language & PDF Editions: Switch web translation or download standalone PDF editions.", "Idioma e Edições em PDF: Alterne a tradução web ou baixe as edições independentes em PDF."],
    helpCtrlZoom: ["Plate & Diagram Zoom: Inspect editorial plates and SVG/Mermaid diagrams at 50%–250% scale.", "Ampliação de Pranchas e Diagramas: Inspecione pranchas editoriais e diagramas SVG/Mermaid de 50% a 250%."],
    helpShortcutNav: ["Previous / Next chapter", "Capítulo anterior / seguinte"],
    helpShortcutSearch: ["Toggle search bar", "Abrir ou fechar busca"],
    helpShortcutHelp: ["Toggle this reader guide", "Abrir ou fechar este guia"],
    helpShortcutFocus: ["Toggle Focus Mode", "Alternar Modo Foco"],
    helpShortcutEsc: ["Close active dialog, menu, or search", "Fechar diálogo, menu ou busca"],
    pwaOfflineSection: ["Offline & App", "Offline e App"],
    pwaOnline: ["Online", "Online"],
    pwaOffline: ["Offline", "Offline"],
    pwaCachedPages: ["{v} cached pages", "{v} páginas em cache"],
    pwaSaveOffline: ["Save book offline", "Salvar livro offline"],
    pwaCachingProgress: ["Saving {v}…", "Salvando {v}…"],
    pwaSavedDone: ["Saved {v} pages for offline reading", "{v} páginas salvas para leitura offline"],
    pwaInstallApp: ["Install app", "Instalar app"],
    pwaInstallDone: ["Stochology installed as app", "Stochology instalado como app"],
    pwaIosHint: ["iOS Safari: Share → Add to Home Screen", "iOS Safari: Compartilhar → Tela de Início"],
    pwaUpdateMsg: ["A new edition of Stochology is ready.", "Uma nova edição de Stochology está pronta."],
    pwaReload: ["Reload", "Recarregar"],
    pwaDismiss: ["Dismiss update notice", "Dispensar aviso"],
    pwaOfflinePill: ["Offline — cached copy", "Offline — cópia em cache"],
    minimapAria: ["Mediation circuit mini-map", "Minimapa do circuito de mediação"],
    minimapKickerV: ["Part V Circuit Map · Order {v}", "Mapa do Circuito · Ordem {v}"],
    minimapKickerVI: ["Part VI Laminar Station · {v}", "Estação Laminar · {v}"],
    minimapActiveGuards: ["Active guards", "Guardas ativos"],
    minimapSignature: ["Signature (E, V, G)", "Assinatura (E, V, G)"],
    minimapKeystone: ["(1, 1, 1) Trans-triadic keystone · all 3 axes guarded locally", "Pedra-chave (1, 1, 1) · os 3 eixos guardados localmente"],
    minimapExpE: ["k₁ = 0 · Epistemic exposed locally (covered via Cone)", "k₁ = 0 · Epistêmico exposto localmente (coberto via Cone)"],
    minimapExpV: ["k₂ = 0 · Vital exposed locally (covered via Cone)", "k₂ = 0 · Vital exposto localmente (coberto via Cone)"],
    minimapExpG: ["k₃ = 0 · Governance exposed locally (covered via Cone)", "k₃ = 0 · Governança exposta localmente (coberto via Cone)"],
    minimapLaminar: ["Isolated single-site transit along laminar shot", "Trânsito isolado de sítio único no disparo laminar"]
  };

  function t(key, value) {
    var entry = UI_TEXT[key];
    var msg = entry ? (getCurrentLang() === "pt-BR" ? entry[1] : entry[0]) : key;
    return value !== undefined ? msg.replace("{v}", String(value)) : msg;
  }

  function makeEl(tag, cls, attrs, text) {
    var node = document.createElement(tag);
    if (cls) node.className = cls;
    if (attrs) {
      for (var k in attrs) {
        if (Object.prototype.hasOwnProperty.call(attrs, k) && attrs[k] !== null && attrs[k] !== undefined) {
          node.setAttribute(k, attrs[k]);
        }
      }
    }
    if (text !== undefined && text !== null) node.textContent = text;
    return node;
  }

  function isEditableTarget(el) {
    if (!el || !el.tagName) return false;
    if (el.isContentEditable) return true;
    var tag = el.tagName.toUpperCase();
    return tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT";
  }

  function isAnyDialogOpen() {
    if (typeof document === "undefined") return false;
    return !!document.querySelector("dialog[open]");
  }

  function ensureA11yAnnouncer() {
    if (typeof document === "undefined" || !document.body) return null;
    var el = document.getElementById("stoch-a11y-announcer");
    if (el) return el;
    el = document.createElement("div");
    el.id = "stoch-a11y-announcer";
    el.className = "sr-only stoch-sr-only";
    el.setAttribute("role", "status");
    el.setAttribute("aria-live", "polite");
    el.setAttribute("aria-atomic", "true");
    document.body.appendChild(el);
    return el;
  }

  var announceTimer = null;
  function announceStatus(message) {
    if (!message) return;
    var el = ensureA11yAnnouncer();
    if (!el) return;
    if (announceTimer) clearTimeout(announceTimer);
    el.textContent = "";
    announceTimer = setTimeout(function () {
      el.textContent = message;
    }, 20);
  }

  var MATH_SEGMENT_RE = /\\[\s\S]|(\$\$(?:\\[\s\S]|[^\\$]|\$(?!\$))*\$\$|\$(?:\\[\s\S]|[^\\$])+\$)/g;

  function normalizeMathText(text) {
    if (text.indexOf("$") === -1) return text;
    return text.replace(MATH_SEGMENT_RE, function (m, seg) {
      if (!seg) return m;
      return seg
        .replace(/[‘’]/g, "'")
        .replace(/(\\[\s\S])|%/g, function (pm, esc) {
          return esc ? esc : "\\%";
        });
    });
  }

  function injectSkipLink() {
    if (typeof document === "undefined" || !document.body) return;
    if (document.querySelector(".stoch-skip-link, .lab-skip-link")) return;
    var mainEl = document.getElementById("mdbook-content") || document.querySelector("main");
    if (!mainEl) return;
    if (!mainEl.id) {
      mainEl.id = "mdbook-content";
    }
    if (!mainEl.hasAttribute("tabindex")) {
      mainEl.setAttribute("tabindex", "-1");
    }
    var skip = document.createElement("a");
    skip.className = "stoch-skip-link";
    skip.href = "#" + mainEl.id;
    skip.textContent = "Skip to main content";
    document.body.insertBefore(skip, document.body.firstChild);
  }

  var PDF_EDITIONS = [
    { code: "en", label: "English", file: "stochology.pdf" },
    { code: "pt-BR", label: "Português (Brasil)" },
    { code: "es", label: "Español" },
    { code: "zh-CN", label: "中文（简体）" },
    { code: "hi", label: "हिन्दी" },
    { code: "ru", label: "Русский" },
    { code: "ar", label: "العربية", rtl: true },
    { code: "af", label: "Afrikaans" },
    { code: "fr", label: "Français" },
    { code: "it", label: "Italiano" },
    { code: "de", label: "Deutsch" },
    { code: "ja", label: "日本語" }
  ];

  var SITE_LANGUAGES = PDF_EDITIONS;

  function buildEditionLabel(edition) {
    var labelSpan = document.createElement("span");
    if (edition.rtl) {
      var bdi = document.createElement("bdi");
      bdi.setAttribute("dir", "rtl");
      bdi.textContent = edition.label;
      labelSpan.appendChild(bdi);
    } else {
      labelSpan.textContent = edition.label;
    }
    return labelSpan;
  }

  function wireActionMenu(toggle, list, optionSelector, onBeforeOpen, getDefaultFocusIndex, optionsCfg) {
    optionsCfg = optionsCfg || {};

    function getOptions() {
      return list.querySelectorAll(optionSelector);
    }

    function focusOption(index) {
      var options = getOptions();
      if (!options.length) return;
      var wrapped = ((index % options.length) + options.length) % options.length;
      options[wrapped].focus();
    }

    var pendingFocusIndex = null;
    function onOpen() {
      if (onBeforeOpen) onBeforeOpen();
      if (pendingFocusIndex !== null) {
        focusOption(pendingFocusIndex);
        pendingFocusIndex = null;
        return;
      }
      var idx = getDefaultFocusIndex ? getDefaultFocusIndex(getOptions()) : 0;
      focusOption(idx >= 0 ? idx : 0);
    }

    var useNative = setupNativeMenu(toggle, list, onOpen);
    var closeFallback = null;
    var openFallback = null;

    if (!useNative) {
      list.style.display = "none";

      closeFallback = function () {
        hideMenu(list);
        toggle.setAttribute("aria-expanded", "false");
      };

      openFallback = function () {
        closeOtherMenus(list);
        showMenu(list);
        pinMenuUnderButton(toggle, list);
        toggle.setAttribute("aria-expanded", "true");
        onOpen();
      };

      registerMenuEntry(toggle, list, closeFallback);

      toggle.addEventListener("click", function (event) {
        event.preventDefault();
        if (isMenuOpen(list)) {
          closeFallback();
          focusVisibleToggle(toggle);
        } else {
          openFallback();
        }
      });

      document.addEventListener("click", function (event) {
        if (!isMenuOpen(list)) return;
        if (toggle.contains(event.target) || list.contains(event.target)) return;
        closeFallback();
      });

      document.addEventListener(
        "keydown",
        function (event) {
          if (event.key !== "Escape" || isAnyDialogOpen() || !isMenuOpen(list)) return;
          event.preventDefault();
          event.stopPropagation();
          closeFallback();
          focusVisibleToggle(toggle);
        },
        true
      );

      window.addEventListener("resize", function () {
        if (isMenuOpen(list)) pinMenuUnderButton(toggle, list);
      });
    }

    toggle.addEventListener("keydown", function (event) {
      if (event.key === "ArrowDown" || event.key === "Home") {
        event.preventDefault();
        pendingFocusIndex = 0;
        if (isMenuOpen(list)) focusOption(0);
        else if (useNative) showMenu(list);
        else if (openFallback) openFallback();
      } else if (event.key === "ArrowUp" || event.key === "End") {
        event.preventDefault();
        pendingFocusIndex = -1;
        if (isMenuOpen(list)) focusOption(-1);
        else if (useNative) showMenu(list);
        else if (openFallback) openFallback();
      }
    });

    list.addEventListener("keydown", function (event) {
      var options = getOptions();
      if (!options.length) return;
      var active = document.activeElement && document.activeElement.closest
        ? document.activeElement.closest(optionSelector)
        : null;
      var idx = -1;
      for (var k = 0; k < options.length; k++) {
        if (options[k] === active) {
          idx = k;
          break;
        }
      }
      if (event.key === "ArrowDown") {
        event.preventDefault();
        focusOption(idx < 0 ? 0 : idx + 1);
      } else if (event.key === "ArrowUp") {
        event.preventDefault();
        focusOption(idx < 0 ? options.length - 1 : idx - 1);
      } else if (event.key === "Home") {
        event.preventDefault();
        focusOption(0);
      } else if (event.key === "End") {
        event.preventDefault();
        focusOption(options.length - 1);
      }
    });

    list.addEventListener("click", function (event) {
      var option = event.target.closest(optionSelector);
      if (!option) return;
      if (optionsCfg.onOptionClick && optionsCfg.onOptionClick(option, event) === true) {
        return;
      }
      if (optionsCfg.keepOpenOnClick) return;
      if (useNative) hideMenu(list);
      else if (closeFallback) closeFallback();
      focusVisibleToggle(toggle);
    });
  }

  function injectPdfDownloadButton() {
    if (typeof document === "undefined" || document.getElementById("stoch-pdf-download")) return;
    var rightButtons = document.querySelector("#mdbook-menu-bar .right-buttons");
    if (!rightButtons) return;

    var toggle = document.createElement("button");
    toggle.type = "button";
    toggle.id = "stoch-pdf-download";
    toggle.className = "icon-button stoch-pdf-download stoch-bar-overflow-item";
    toggle.title = t("pdfTitle");
    toggle.setAttribute("aria-label", t("pdfTitle"));
    toggle.setAttribute("aria-haspopup", "true");
    toggle.setAttribute("aria-expanded", "false");
    toggle.setAttribute("aria-controls", "stoch-pdf-list");
    toggle.innerHTML =
      '<span class="fa-svg">' +
      '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512" aria-hidden="true" focusable="false">' +
      '<path d="M232 48C232 34.7 242.7 24 256 24C269.3 24 280 34.7 280 48L280 262.1L359 183C368.4 173.6 383.6 173.6 393 183C402.4 192.4 402.4 207.6 393 217L273 337C263.6 346.4 248.4 346.4 239 337L119 217C109.6 207.6 109.6 192.4 119 183C128.4 173.6 143.6 173.6 153 183L232 262.1L232 48Z"/>' +
      '<path d="M72 344C85.3 344 96 354.7 96 368L96 408C96 416.8 103.2 424 112 424L400 424C408.8 424 416 416.8 416 408L416 368C416 354.7 426.7 344 440 344C453.3 344 464 354.7 464 368L464 408C464 443.3 435.3 472 400 472L112 472C76.7 472 48 443.3 48 408L48 368C48 354.7 58.7 344 72 344Z"/>' +
      "</svg>" +
      "</span>";

    var siteRoot = getSiteRoot();
    var list = document.createElement("ul");
    list.id = "stoch-pdf-list";
    list.className = "theme-popup stoch-pdf-popup";
    list.setAttribute("role", "menu");
    list.setAttribute("aria-label", t("pdfTitle"));

    for (var i = 0; i < PDF_EDITIONS.length; i++) {
      var edition = PDF_EDITIONS[i];
      var item = document.createElement("li");
      item.setAttribute("role", "none");

      var option = document.createElement("a");
      option.className = "theme stoch-pdf-option";
      option.setAttribute("role", "menuitem");
      var pdfFile = edition.file || ("stochology-" + edition.code + ".pdf");
      option.href = siteRoot + pdfFile;
      option.setAttribute("download", pdfFile);
      option.setAttribute("lang", edition.code);

      var labelSpan = buildEditionLabel(edition);
      labelSpan.className = "stoch-pdf-label";

      var codeSpan = document.createElement("span");
      codeSpan.className = "stoch-pdf-code";
      codeSpan.textContent = edition.code;

      option.appendChild(labelSpan);
      option.appendChild(codeSpan);
      item.appendChild(option);
      list.appendChild(item);
    }

    var anchor =
      document.getElementById("stoch-help-toggle") ||
      rightButtons.querySelector(".stoch-repo-link, a[href*='github.com']") ||
      document.getElementById("stoch-more-toggle") ||
      rightButtons.firstChild;
    rightButtons.insertBefore(toggle, anchor);
    rightButtons.insertBefore(list, anchor);

    wireActionMenu(toggle, list, ".stoch-pdf-option");
  }

  function injectLanguageSwitcher() {
    if (typeof document === "undefined" || document.getElementById("stoch-lang-toggle")) return;
    var rightButtons = document.querySelector("#mdbook-menu-bar .right-buttons");
    if (!rightButtons) return;

    var toggle = document.createElement("button");
    toggle.type = "button";
    toggle.id = "stoch-lang-toggle";
    toggle.className = "icon-button stoch-lang-toggle stoch-bar-overflow-item";
    toggle.title = t("languageTitle");
    toggle.setAttribute("aria-label", t("languageTitle"));
    toggle.setAttribute("aria-haspopup", "true");
    toggle.setAttribute("aria-expanded", "false");
    toggle.setAttribute("aria-controls", "stoch-lang-list");
    toggle.innerHTML =
      '<span class="fa-svg">' +
      '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" aria-hidden="true" focusable="false">' +
      '<circle cx="12" cy="12" r="9.25" fill="none" stroke="currentColor" stroke-width="1.8"/>' +
      '<ellipse cx="12" cy="12" rx="4.2" ry="9.25" fill="none" stroke="currentColor" stroke-width="1.6"/>' +
      '<path d="M3.2 9.2h17.6M3.2 14.8h17.6" fill="none" stroke="currentColor" stroke-width="1.6"/>' +
      "</svg>" +
      "</span>";

    var list = document.createElement("ul");
    list.id = "stoch-lang-list";
    list.className = "theme-popup stoch-lang-popup";
    list.setAttribute("role", "menu");
    list.setAttribute("aria-label", t("languageTitle"));

    for (var i = 0; i < SITE_LANGUAGES.length; i++) {
      var lang = SITE_LANGUAGES[i];
      var item = document.createElement("li");
      item.setAttribute("role", "none");

      var option = document.createElement("a");
      option.className = "theme stoch-lang-option";
      option.setAttribute("role", "menuitemradio");
      option.setAttribute("aria-checked", "false");
      option.setAttribute("data-lang", lang.code);
      option.setAttribute("lang", lang.code);

      var labelSpan = buildEditionLabel(lang);
      labelSpan.className = "stoch-lang-label";

      var codeSpan = document.createElement("span");
      codeSpan.className = "stoch-lang-code";
      codeSpan.textContent = lang.code;

      option.appendChild(labelSpan);
      option.appendChild(codeSpan);
      item.appendChild(option);
      list.appendChild(item);
    }

    function syncLanguageOptions() {
      var activeLang = getCurrentLang();
      var siteRoot = getSiteRoot();
      var pageFile = getCurrentPageFile();
      var hash = typeof window !== "undefined" && window.location && window.location.hash ? window.location.hash : "";
      var options = list.querySelectorAll(".stoch-lang-option");
      for (var j = 0; j < options.length; j++) {
        var opt = options[j];
        var code = opt.getAttribute("data-lang");
        var isSelected = code === activeLang;
        opt.href = (code === "en" ? siteRoot : siteRoot + code + "/") + pageFile + hash;
        opt.classList.toggle("theme-selected", isSelected);
        opt.setAttribute("aria-checked", isSelected ? "true" : "false");
      }
    }

    syncLanguageOptions();

    var anchor =
      document.getElementById("stoch-font-toggle") ||
      document.getElementById("stoch-pdf-download") ||
      rightButtons.firstChild;
    rightButtons.insertBefore(toggle, anchor);
    rightButtons.insertBefore(list, anchor);

    wireActionMenu(toggle, list, ".stoch-lang-option", syncLanguageOptions, function (options) {
      for (var idx = 0; idx < options.length; idx++) {
        if (options[idx].classList.contains("theme-selected")) return idx;
      }
      return 0;
    });
  }

  function dismissPageLoader() {
    var loader = document.getElementById("stoch-page-loader");
    if (!loader || loader.getAttribute("data-dismissed") === "true") return;
    loader.setAttribute("data-dismissed", "true");

    setTimeout(function () {
      loader.classList.add("stoch-loader-hidden");
      setTimeout(function () {
        if (loader && loader.parentNode) {
          loader.parentNode.removeChild(loader);
        }
      }, 400);
    }, 150);
  }

  function extractRenderedText(el) {
    if (!el) return "";
    if (!el.querySelector || !el.querySelector("mjx-container")) {
      return (el.textContent || "").trim();
    }
    var clone = el.cloneNode(true);
    var mjxHidden = clone.querySelectorAll("mjx-math");
    for (var i = 0; i < mjxHidden.length; i++) {
      if (mjxHidden[i].parentNode) {
        mjxHidden[i].parentNode.removeChild(mjxHidden[i]);
      }
    }
    return (clone.textContent || "").trim();
  }

  function enhanceResponsiveTables(root, refreshLabels) {
    var wrappers = root.querySelectorAll(".table-wrapper");
    for (var j = 0; j < wrappers.length; j++) {
      var wrapper = wrappers[j];
      if (!wrapper.hasAttribute("tabindex")) {
        wrapper.setAttribute("tabindex", "0");
      }
      if (!wrapper.hasAttribute("role")) {
        wrapper.setAttribute("role", "region");
      }
      if (
        (!wrapper.hasAttribute("aria-label") ||
          (refreshLabels && wrapper.getAttribute("data-stoch-auto-label") === "true")) &&
        !wrapper.hasAttribute("aria-labelledby")
      ) {
        var prev = wrapper.previousElementSibling;
        while (prev && !/^H[1-6]$/.test(prev.tagName)) {
          prev = prev.previousElementSibling;
        }
        var label = prev ? extractRenderedText(prev) : "Specification table";
        wrapper.setAttribute("aria-label", label);
        wrapper.setAttribute("data-stoch-auto-label", "true");
      }

      var table = wrapper.querySelector("table");
      if (!table) continue;
      var ths = table.querySelectorAll("thead th");
      if (ths.length >= 3) {
        table.setAttribute("data-responsive-stacked", "true");
        var colLabels = [];
        for (var h = 0; h < ths.length; h++) {
          if (!ths[h].hasAttribute("scope")) {
            ths[h].setAttribute("scope", "col");
          }
          var txt = extractRenderedText(ths[h]);
          colLabels.push(txt);
        }
        var rows = table.querySelectorAll("tbody tr");
        for (var r = 0; r < rows.length; r++) {
          var tds = rows[r].querySelectorAll("td");
          for (var c = 0; c < tds.length; c++) {
            if (
              colLabels[c] &&
              (!tds[c].hasAttribute("data-col-label") ||
                (refreshLabels && tds[c].getAttribute("data-stoch-auto-col-label") === "true"))
            ) {
              tds[c].setAttribute("data-col-label", colLabels[c]);
              tds[c].setAttribute("data-stoch-auto-col-label", "true");
            }
          }
        }
      }
    }
  }

  function enhanceScrollablePreBlocks(root) {
    var pres = root.querySelectorAll("pre");
    for (var i = 0; i < pres.length; i++) {
      var pre = pres[i];
      if (pre.querySelector("code.language-mermaid")) continue;
      if (!pre.hasAttribute("tabindex")) {
        pre.setAttribute("tabindex", "0");
      }
    }
  }

  var svgZoomDialogState = null;
  var lastZoomTrigger = null;

  function ensureSvgZoomDialog() {
    if (svgZoomDialogState) return svgZoomDialogState;

    var dialog = document.createElement("dialog");
    dialog.id = "stoch-svg-zoom-dialog";
    dialog.className = "stoch-svg-zoom-dialog";
    dialog.setAttribute("closedby", "any");
    dialog.setAttribute("aria-labelledby", "stoch-svg-zoom-title");

    var header = document.createElement("div");
    header.className = "stoch-svg-zoom-header";

    var titleEl = document.createElement("h3");
    titleEl.id = "stoch-svg-zoom-title";
    titleEl.className = "stoch-svg-zoom-title";
    titleEl.textContent = t("svgFallbackTitle");
    header.appendChild(titleEl);

    var controls = document.createElement("div");
    controls.className = "stoch-svg-zoom-controls";

    var btnOut = document.createElement("button");
    btnOut.type = "button";
    btnOut.className = "stoch-svg-zoom-btn";
    btnOut.textContent = "−";
    btnOut.setAttribute("aria-label", t("zoomOut"));

    var btnReset = document.createElement("button");
    btnReset.type = "button";
    btnReset.className = "stoch-svg-zoom-btn";
    btnReset.textContent = "100%";
    btnReset.setAttribute("aria-label", t("zoomReset"));

    var btnIn = document.createElement("button");
    btnIn.type = "button";
    btnIn.className = "stoch-svg-zoom-btn";
    btnIn.textContent = "+";
    btnIn.setAttribute("aria-label", t("zoomIn"));

    var btnClose = document.createElement("button");
    btnClose.type = "button";
    btnClose.className = "stoch-svg-zoom-btn stoch-svg-zoom-close-btn";
    btnClose.textContent = t("zoomClose");
    btnClose.setAttribute("aria-label", t("zoomCloseAria"));

    controls.appendChild(btnOut);
    controls.appendChild(btnReset);
    controls.appendChild(btnIn);
    controls.appendChild(btnClose);
    header.appendChild(controls);

    var viewport = document.createElement("div");
    viewport.className = "stoch-svg-zoom-viewport";
    var stage = document.createElement("div");
    stage.className = "stoch-svg-zoom-stage";
    viewport.appendChild(stage);

    var captionEl = document.createElement("div");
    captionEl.className = "stoch-svg-zoom-caption";

    dialog.appendChild(header);
    dialog.appendChild(viewport);
    dialog.appendChild(captionEl);
    document.body.appendChild(dialog);

    var zoomPct = 100;
    var baseWidthPx = 0;

    function computeBaseWidth() {
      var vw = viewport.clientWidth;
      if (vw && vw > 60) {
        return vw - 44;
      }
      return Math.max(320, Math.min(window.innerWidth || 960, 1340) - 80);
    }

    function setZoomPct(nextPct) {
      zoomPct = Math.max(50, Math.min(250, nextPct));
      if (!baseWidthPx || baseWidthPx < 100) {
        baseWidthPx = computeBaseWidth();
      }
      var targetPx = Math.round((baseWidthPx * zoomPct) / 100);
      stage.style.width = targetPx + "px";
      stage.style.inlineSize = targetPx + "px";
      var child = stage.firstElementChild;
      if (child && child.style) {
        child.style.width = targetPx + "px";
        child.style.inlineSize = targetPx + "px";
        child.style.maxWidth = "none";
        child.style.maxInlineSize = "none";
        child.style.height = "auto";
        child.style.blockSize = "auto";
      }
      btnReset.textContent = zoomPct + "%";
      btnOut.disabled = zoomPct <= 50;
      btnIn.disabled = zoomPct >= 250;
    }

    function restoreZoomFocus() {
      if (lastZoomTrigger && typeof lastZoomTrigger.focus === "function" && document.contains(lastZoomTrigger)) {
        lastZoomTrigger.focus();
      }
      lastZoomTrigger = null;
    }

    function closeDialog() {
      if (typeof dialog.close === "function") {
        try {
          if (dialog.open) {
            dialog.close();
          }
        } catch (_) {}
      }
      dialog.removeAttribute("open");
      restoreZoomFocus();
    }

    dialog.addEventListener("close", function () {
      restoreZoomFocus();
    });

    btnOut.addEventListener("click", function (event) {
      event.preventDefault();
      event.stopPropagation();
      setZoomPct(zoomPct - 25);
    });
    btnIn.addEventListener("click", function (event) {
      event.preventDefault();
      event.stopPropagation();
      setZoomPct(zoomPct + 25);
    });
    btnReset.addEventListener("click", function (event) {
      event.preventDefault();
      event.stopPropagation();
      baseWidthPx = computeBaseWidth();
      setZoomPct(100);
    });
    btnClose.addEventListener("click", function (event) {
      event.preventDefault();
      event.stopPropagation();
      closeDialog();
    });

    dialog.addEventListener("click", function (event) {
      if (event.target === dialog) closeDialog();
    });
    dialog.addEventListener("keydown", function (event) {
      if (event.key === "ArrowLeft" || event.key === "ArrowRight") event.stopPropagation();
    });

    document.addEventListener(
      "keydown",
      function (event) {
        if (event.key === "Escape" && (dialog.open || dialog.hasAttribute("open"))) {
          event.preventDefault();
          event.stopPropagation();
          closeDialog();
        }
      },
      true
    );

    svgZoomDialogState = {
      dialog: dialog,
      titleEl: titleEl,
      viewport: viewport,
      stage: stage,
      captionEl: captionEl,
      resetBaseWidth: function () {
        baseWidthPx = computeBaseWidth();
      },
      setZoomPct: setZoomPct,
      closeDialog: closeDialog
    };
    return svgZoomDialogState;
  }

  function openSvgZoomModal(targetEl, titleText, captionText, triggerEl) {
    if (!targetEl) return;
    closeAllMenus();
    lastZoomTrigger = triggerEl || document.activeElement || null;
    var modal = ensureSvgZoomDialog();
    var isImg = targetEl.tagName && targetEl.tagName.toLowerCase() === "img";
    modal.titleEl.textContent = titleText || (isImg ? t("plateFallbackTitle") : t("svgFallbackTitle"));
    modal.captionEl.textContent = captionText || "";
    modal.stage.innerHTML = "";

    var clone = targetEl.cloneNode(true);
    clone.removeAttribute("width");
    clone.removeAttribute("height");
    clone.style.objectFit = "";
    clone.style.filter = "";
    modal.stage.appendChild(clone);

    if (typeof modal.dialog.showModal === "function") {
      if (!modal.dialog.open) {
        try {
          modal.dialog.showModal();
        } catch (_) {
          modal.dialog.setAttribute("open", "open");
        }
      }
    } else {
      modal.dialog.setAttribute("open", "open");
    }

    modal.resetBaseWidth();
    modal.setZoomPct(100);
  }

  function setupPlateZoomModals(root) {
    var plates = root.querySelectorAll("figure.stoch-art-plate");
    for (var i = 0; i < plates.length; i++) {
      (function (plate) {
        if (plate.getAttribute("data-plate-zoom-ready") === "true") return;
        var media = plate.querySelector(".stoch-art-plate-media");
        var img = media ? media.querySelector("img") : null;
        if (!media || !img) return;
        plate.setAttribute("data-plate-zoom-ready", "true");

        function resolvePlateMeta() {
          var titleNode = plate.querySelector(".stoch-art-plate-title");
          var kickerNode = plate.querySelector(".stoch-art-plate-kicker");
          var deckNode = plate.querySelector(".stoch-art-plate-deck");
          var titleText = titleNode
            ? titleNode.textContent.trim()
            : kickerNode
              ? kickerNode.textContent.trim()
              : t("plateFallbackTitle");
          var deckText = deckNode ? deckNode.textContent.trim() : "";
          var altText = (img.getAttribute("alt") || "").trim();
          var captionText = deckText && altText && deckText !== altText
            ? deckText + " — " + altText
            : deckText || altText;
          return { titleText: titleText, captionText: captionText };
        }

        var btn = document.createElement("button");
        btn.type = "button";
        btn.className = "stoch-plate-zoom-btn";
        btn.textContent = t("plateZoomBtn");
        btn.setAttribute("aria-label", t("plateZoomAria") + ": " + resolvePlateMeta().titleText);
        btn.addEventListener("click", function (event) {
          event.preventDefault();
          event.stopPropagation();
          var meta = resolvePlateMeta();
          openSvgZoomModal(img, meta.titleText, meta.captionText, btn);
        });
        media.appendChild(btn);

        img.style.cursor = "zoom-in";
        img.addEventListener("click", function (event) {
          event.preventDefault();
          var meta = resolvePlateMeta();
          openSvgZoomModal(img, meta.titleText, meta.captionText, btn);
        });
      })(plates[i]);
    }
  }

  function setupSvgZoomModals(root) {
    setupPlateZoomModals(root);

    var figures = root.querySelectorAll("figure.stoch-figure:not(.stoch-logo-figure)");
    for (var i = 0; i < figures.length; i++) {
      (function (fig) {
        if (fig.getAttribute("data-svg-zoom-ready") === "true") return;
        fig.setAttribute("data-svg-zoom-ready", "true");

        function resolveFigureTargetAndMeta() {
          var target =
            fig.querySelector("svg") ||
            fig.querySelector('img[src$=".svg"]');
          var cap = fig.querySelector("figcaption");
          var strong = cap ? cap.querySelector("strong") : null;
          var titleText = strong
            ? strong.textContent.trim()
            : fig.getAttribute("aria-label") ||
              (target && target.getAttribute("aria-label")) ||
              t("svgFallbackTitle");
          var captionText = cap ? cap.textContent.trim() : "";
          return { target: target, titleText: titleText, captionText: captionText };
        }

        var actionsBar = document.createElement("div");
        actionsBar.className = "stoch-figure-actions";

        var zoomBtn = document.createElement("button");
        zoomBtn.type = "button";
        zoomBtn.className = "stoch-svg-zoom-trigger";
        zoomBtn.textContent = t("svgZoomBtn");
        zoomBtn.setAttribute("aria-label", t("svgZoomAria"));
        zoomBtn.addEventListener("click", function () {
          var info = resolveFigureTargetAndMeta();
          if (info.target) {
            openSvgZoomModal(info.target, info.titleText, info.captionText, zoomBtn);
          }
        });
        actionsBar.appendChild(zoomBtn);
        fig.insertBefore(actionsBar, fig.firstChild);

        fig.addEventListener("click", function (ev) {
          if (ev.target.closest("button, a, input, select, textarea, figcaption")) {
            return;
          }
          if (ev.target.closest("svg") || ev.target.closest('img[src$=".svg"]')) {
            var info = resolveFigureTargetAndMeta();
            if (info.target) {
              openSvgZoomModal(info.target, info.titleText, info.captionText, zoomBtn);
            }
          }
        });
      })(figures[i]);
    }
  }

  // A link climbing one level above the site root points at a repository file outside the book
  // (crates/, data/, AGENTS.md, README.md). Send it to GitHub; mdBook renamed ".md" to ".html".
  function rewriteRepositoryLinks(root) {
    var depth = (getPathToRoot().match(/\.\.\//g) || []).length;
    var links = root.querySelectorAll('a[href^="../"]');
    for (var i = 0; i < links.length; i++) {
      var m = links[i].getAttribute("href").match(/^((?:\.\.\/)+)([^#]*)(#.*)?$/);
      if (!m || m[1].length / 3 !== depth + 1) continue;
      var path = m[2].replace(/\.html$/, ".md");
      var kind = path === "" || path.charAt(path.length - 1) === "/" ? "tree" : "blob";
      links[i].setAttribute("href", REPO_URL + "/" + kind + "/main/" + path + (m[3] || ""));
    }
  }

  // theme/index.hbs ships all twelve Stochology palettes directly in #mdbook-theme-list.
  // mdBook's built-in book.js manages persistence, class swapping, and Auto polarity, while
  // this file keeps highlight.js stylesheets, native popover placement, aria-checked, and
  // meta[name="theme-color"] aligned with each palette's polarity.
  var DARK_PALETTES = {
    malachite: true,
    lapis: true,
    carmine: true,
    kyanite: true,
    porphyry: true,
    ember: true
  };
  var LIGHT_PALETTES = {
    verdigris: true,
    porcelain: true,
    claret: true,
    celadon: true,
    amethyst: true,
    sienna: true
  };

  // Native menu plumbing. Both menus are popovers, which puts them in the top layer (the
  // stacking order costs no z-index), hands light dismissal and Escape to the browser, and
  // lets theme/book.css place each one under its own toggle with CSS anchor positioning.
  // A browser without the popover API keeps the imperative `display` toggle, and a browser
  // with popover but without anchor positioning keeps the measured offset from
  // pinMenuUnderButton, so nothing regresses where the primitives are missing.
  var MENU_HAS_POPOVER =
    typeof window.HTMLElement === "function" &&
    typeof HTMLElement.prototype.showPopover === "function" &&
    typeof HTMLElement.prototype.hidePopover === "function";
  var MENU_HAS_ANCHOR =
    typeof window.CSS === "object" &&
    typeof CSS.supports === "function" &&
    CSS.supports("anchor-name: --stoch-menu");

  var registeredMenus = [];

  function registerMenuEntry(toggle, menu, closeFn) {
    for (var i = 0; i < registeredMenus.length; i++) {
      if (registeredMenus[i].menu === menu) return;
    }
    registeredMenus.push({ toggle: toggle, menu: menu, close: closeFn });
  }

  function closeOtherMenus(exceptMenu) {
    for (var i = 0; i < registeredMenus.length; i++) {
      var entry = registeredMenus[i];
      if (!entry || !entry.menu || entry.menu === exceptMenu) continue;
      if (isMenuOpen(entry.menu)) {
        entry.close();
      }
    }
  }

  function closeAllMenus() {
    closeOtherMenus(null);
  }

  function isMenuOpen(menu) {
    if (!menu) return false;
    return MENU_HAS_POPOVER ? menu.matches(":popover-open") : menu.style.display === "block";
  }

  function showMenu(menu) {
    if (!menu) return;
    closeOtherMenus(menu);
    menu.style.display = "";
    if (!MENU_HAS_POPOVER) {
      menu.style.display = "block";
      return;
    }
    if (isMenuOpen(menu)) return;
    try {
      menu.showPopover();
    } catch (e) {
      menu.style.display = "block";
    }
  }

  function hideMenu(menu) {
    if (!menu) return;
    if (!MENU_HAS_POPOVER) {
      menu.style.display = "none";
      return;
    }
    if (!isMenuOpen(menu)) return;
    try {
      menu.hidePopover();
    } catch (e) {
      menu.style.display = "none";
    }
  }

  function getMenuAnchorButton(button) {
    if (!button) return null;
    var rect = button.getBoundingClientRect();
    if (rect.width > 0 && rect.height > 0) return button;
    var moreToggle = document.getElementById("stoch-more-toggle");
    if (moreToggle) {
      var mRect = moreToggle.getBoundingClientRect();
      if (mRect.width > 0 && mRect.height > 0) return moreToggle;
    }
    return button;
  }

  function focusVisibleToggle(toggle) {
    var target = getMenuAnchorButton(toggle);
    if (target && typeof target.focus === "function") {
      target.focus();
    }
  }

  function isMobileBar() {
    return typeof window !== "undefined" && window.innerWidth <= 640;
  }

  // Keep the measured fallback alive where anchor positioning is missing, or when
  // an overflow menu opens from another anchor.
  function positionMenu(button, menu) {
    if (!button || !menu || !isMenuOpen(menu)) return;
    var anchor = getMenuAnchorButton(button);
    if (!MENU_HAS_ANCHOR || (!isMobileBar() && anchor !== button)) {
      pinMenuUnderButton(anchor, menu);
    } else {
      menu.style.positionArea = "";
      menu.style.justifySelf = "";
      menu.style.left = "";
      menu.style.right = "";
      menu.style.top = "";
      menu.style.maxWidth = "";
    }
  }

  // Wire one toggle/menu pair to the native path. Returns false when the popover API is
  // missing, so the caller can install the imperative fallback unchanged.
  function setupNativeMenu(toggle, menu, onOpen) {
    if (!toggle || !menu || !MENU_HAS_POPOVER) return false;
    menu.setAttribute("popover", "auto");
    registerMenuEntry(toggle, menu, function () {
      hideMenu(menu);
      toggle.setAttribute("aria-expanded", "false");
    });
    if (toggle.tagName === "BUTTON") {
      // Declarative trigger on button controls.
      toggle.setAttribute("popovertarget", menu.id);
      toggle.setAttribute("popovertargetaction", "toggle");
    } else {
      var dismissedAtPointerDown = false;
      toggle.addEventListener("pointerdown", function () {
        dismissedAtPointerDown = isMenuOpen(menu);
      });
      toggle.addEventListener("click", function (event) {
        event.preventDefault();
        if (dismissedAtPointerDown) {
          dismissedAtPointerDown = false;
          return;
        }
        if (isMenuOpen(menu)) hideMenu(menu);
        else showMenu(menu);
      });
    }
    menu.addEventListener("beforetoggle", function (event) {
      if (event.newState === "open") {
        closeOtherMenus(menu);
        menu.style.display = "";
      }
    });
    menu.addEventListener("toggle", function (event) {
      var open = event.newState === "open";
      toggle.setAttribute("aria-expanded", open ? "true" : "false");
      if (!open) return;
      if (onOpen) onOpen();
      positionMenu(toggle, menu);
    });
    window.addEventListener("resize", function () {
      if (isMenuOpen(menu)) positionMenu(toggle, menu);
    });
    // Close topmost popover on Escape before mdBook's searcher can intercept it.
    document.addEventListener(
      "keydown",
      function (event) {
        if (event.key !== "Escape" || isAnyDialogOpen() || !isMenuOpen(menu)) return;
        event.preventDefault();
        event.stopPropagation();
        hideMenu(menu);
        focusVisibleToggle(toggle);
      },
      true
    );
    return true;
  }

  // mdBook persists the palette id under `mdbook-theme`; no key means Auto (`default_theme`).
  function paletteActiveSlot() {
    var saved = null;
    try {
      saved = localStorage.getItem("mdbook-theme");
    } catch (e) {
      saved = null;
    }
    return saved || "default_theme";
  }

  function isDarkOS() {
    return !!(window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches);
  }

  function syncPaletteMenuState(list) {
    var active = paletteActiveSlot();
    var buttons = list.querySelectorAll("button.theme");
    for (var i = 0; i < buttons.length; i++) {
      var slot = buttons[i].id.replace(/^mdbook-theme-/, "");
      var on = slot === active;
      buttons[i].setAttribute("aria-checked", on ? "true" : "false");
      buttons[i].classList.toggle("theme-selected", on);
    }
  }

  function applyPaletteHighlight(dark) {
    var lightSheet = document.getElementById("mdbook-highlight-css");
    var darkSheet = document.getElementById("mdbook-ayu-highlight-css");
    var tomorrowSheet = document.getElementById("mdbook-tomorrow-night-css");
    if (!lightSheet || !darkSheet) return;
    lightSheet.disabled = !!dark;
    darkSheet.disabled = !dark;
    if (tomorrowSheet) tomorrowSheet.disabled = true;
  }

  function refreshThemeColorMeta() {
    var meta = document.querySelector('meta[name="theme-color"]');
    if (!meta) return;
    setTimeout(function () {
      meta.setAttribute("content", getComputedStyle(document.documentElement).backgroundColor);
    }, 1);
  }

  function syncActivePaletteChrome(list) {
    applyPaletteHighlight(isDarkThemeActive());
    if (list) syncPaletteMenuState(list);
    refreshThemeColorMeta();
  }

  function initThemeLabels() {
    var list = document.getElementById("mdbook-theme-list");
    if (!list) return;
    var toggle = document.getElementById("mdbook-theme-toggle");
    if (!toggle) return;
    toggle.title = "Change palette";
    toggle.setAttribute("aria-label", "Change palette");
    var nativeMenu = setupNativeMenu(toggle, list, function () {
      syncPaletteMenuState(list);
      var selected = list.querySelector(".theme-selected");
      if (selected) selected.focus();
    });
    syncActivePaletteChrome(list);
    if (window.matchMedia) {
      var scheme = window.matchMedia("(prefers-color-scheme: dark)");
      var onSchemeChange = function () {
        syncActivePaletteChrome(list);
      };
      if (typeof scheme.addEventListener === "function") scheme.addEventListener("change", onSchemeChange);
      else if (typeof scheme.addListener === "function") scheme.addListener(onSchemeChange);
    }
    list.addEventListener("click", function (event) {
      var button = event.target.closest(".theme");
      if (!button) return;
      syncActivePaletteChrome(list);
      renderMermaidDiagrams(false);
      announceStatus(t("announcePalette", button.textContent.trim()));
      hideMenu(list);
      toggle.setAttribute("aria-expanded", "false");
      toggle.focus();
    });
    if (!nativeMenu) {
      registerMenuEntry(toggle, list, function () {
        list.style.display = "none";
        toggle.setAttribute("aria-expanded", "false");
      });
      toggle.addEventListener("click", function () {
        closeOtherMenus(list);
        pinMenuUnderButton(toggle, list);
      });
      return;
    }
    document.addEventListener(
      "click",
      function (event) {
        var target = event.target;
        if (!target || !target.closest) return;
        if (target.closest("#mdbook-theme-toggle")) event.stopPropagation();
      },
      true
    );
  }

  // Reading & Accessibility Studio: persisted reading settings on <html>.
  var TYPEFACE_KEY = "stoch-typeface";
  var SCALE_KEY = "stoch-font-scale";
  var LEADING_KEY = "stoch-leading";
  var ALIGN_KEY = "stoch-align";
  var FOCUS_KEY = "stoch-focus";
  var CONTRAST_KEY = "stoch-contrast";

  var TYPEFACES = [
    { id: "sans", label: "Sans" },
    { id: "literata", label: "Literata" },
    { id: "narrow", label: "Narrow" },
    { id: "serif", label: "Serif" },
    { id: "slab", label: "Slab" },
    { id: "mono", label: "Mono" },
    { id: "typewriter", label: "Typewriter" }
  ];
  var STUDIO_SCALES = ["85", "95", "100", "110", "120", "130"];
  var STUDIO_LEADINGS = ["compact", "standard", "relaxed"];
  var STUDIO_ALIGNS = ["auto", "left", "justify"];
  var STUDIO_FOCUS_STATES = ["off", "on"];
  var STUDIO_CONTRASTS = ["standard", "high"];
  var STUDIO_DEFAULTS = {
    font: "sans",
    scale: "100",
    leading: "standard",
    align: "auto",
    focus: "off",
    contrast: "standard"
  };

  function readStudioOption(key, allowed, fallback) {
    try {
      var saved = localStorage.getItem(key);
      for (var i = 0; i < allowed.length; i++) {
        if (allowed[i] === saved) return saved;
      }
    } catch (e) {}
    return fallback;
  }

  function writeStudioOption(key, value) {
    try {
      localStorage.setItem(key, value);
    } catch (e) {}
  }

  function readTypeface() {
    var ids = [];
    for (var i = 0; i < TYPEFACES.length; i++) ids.push(TYPEFACES[i].id);
    return readStudioOption(TYPEFACE_KEY, ids, STUDIO_DEFAULTS.font);
  }

  function readReadingStudioState() {
    return {
      font: readTypeface(),
      scale: readStudioOption(SCALE_KEY, STUDIO_SCALES, STUDIO_DEFAULTS.scale),
      leading: readStudioOption(LEADING_KEY, STUDIO_LEADINGS, STUDIO_DEFAULTS.leading),
      align: readStudioOption(ALIGN_KEY, STUDIO_ALIGNS, STUDIO_DEFAULTS.align),
      focus: readStudioOption(FOCUS_KEY, STUDIO_FOCUS_STATES, STUDIO_DEFAULTS.focus),
      contrast: readStudioOption(CONTRAST_KEY, STUDIO_CONTRASTS, STUDIO_DEFAULTS.contrast)
    };
  }

  function applyTypeface(id) {
    if (!document.documentElement) return;
    document.documentElement.setAttribute("data-stoch-font", id);
  }

  function applyReadingStudioState(state) {
    if (!document.documentElement || !state) return;
    var root = document.documentElement;
    root.setAttribute("data-stoch-font", state.font);
    root.setAttribute("data-stoch-scale", state.scale);
    root.setAttribute("data-stoch-leading", state.leading);
    root.setAttribute("data-stoch-align", state.align);
    root.setAttribute("data-stoch-focus", state.focus);
    root.setAttribute("data-stoch-contrast", state.contrast);
  }

  var focusCollapsedSidebar = false;
  function syncFocusSidebar(isOn) {
    var cb = document.getElementById("mdbook-sidebar-toggle-anchor");
    var btn = document.getElementById("mdbook-sidebar-toggle");
    if (!cb || !btn) return;
    var wide = window.innerWidth >= 1080;
    if (isOn) {
      if (wide && cb.checked) {
        focusCollapsedSidebar = true;
        btn.click();
      }
    } else if (focusCollapsedSidebar && wide && !cb.checked) {
      focusCollapsedSidebar = false;
      btn.click();
    } else {
      focusCollapsedSidebar = false;
    }
  }

  function pinMenuUnderButton(button, menu) {
    if (!button || !menu || !isMenuOpen(menu)) return;
    var anchor = getMenuAnchorButton(button);
    if (!anchor) return;
    var rect = anchor.getBoundingClientRect();
    var rtl =
      document.documentElement &&
      typeof getComputedStyle === "function" &&
      getComputedStyle(document.documentElement).direction === "rtl";
    menu.style.positionArea = "none";
    menu.style.justifySelf = "auto";
    menu.style.left = "0px";
    menu.style.right = "auto";
    var origin = menu.getBoundingClientRect().left;
    var vw = window.innerWidth || document.documentElement.clientWidth || 375;
    var maxW = Math.max(160, vw - 16);
    menu.style.maxWidth = maxW + "px";
    var width = Math.min(menu.offsetWidth || menu.getBoundingClientRect().width || 150, maxW);
    var rawLeft = rtl ? rect.left - origin : rect.right - origin - width;
    var minLeft = 8 - origin;
    var maxLeft = vw - origin - width - 8;
    var clampedLeft = Math.max(minLeft, Math.min(rawLeft, maxLeft));
    menu.style.left = clampedLeft + "px";
    menu.style.right = "auto";

    var bar = document.getElementById("mdbook-menu-bar");
    var anchorBottom = rect.height > 0 ? rect.bottom : (bar ? bar.getBoundingClientRect().bottom : 52);
    menu.style.top = "0px";
    var topOrigin = menu.getBoundingClientRect().top;
    menu.style.top = Math.max(4, anchorBottom - topOrigin + 4) + "px";
  }

  var syncReadingStudioUI = null;

  function setFocusModeActive(nextOn) {
    var val = nextOn ? "on" : "off";
    writeStudioOption(FOCUS_KEY, val);
    document.documentElement.setAttribute("data-stoch-focus", val);
    syncFocusSidebar(nextOn);
    if (syncReadingStudioUI) syncReadingStudioUI();
    announceStatus(t(nextOn ? "announceFocusOn" : "announceFocusOff"));
  }

  function injectReadingStudio() {
    if (document.getElementById("stoch-font-toggle")) return;
    var host = document.querySelector("#mdbook-menu-bar .right-buttons");
    if (!host) return;
    var anchor =
      document.getElementById("stoch-pdf-download") ||
      document.getElementById("stoch-help-toggle") ||
      host.querySelector(".stoch-repo-link, a[href*='github.com']") ||
      document.getElementById("stoch-more-toggle") ||
      host.firstChild;

    var toggle = makeEl("button", "icon-button stoch-font-toggle", {
      type: "button",
      id: "stoch-font-toggle",
      title: t("readingStudioTitle"),
      "aria-label": t("readingStudioTitle"),
      "aria-haspopup": "true",
      "aria-expanded": "false",
      "aria-controls": "stoch-font-list"
    });
    toggle.appendChild(makeEl("span", "stoch-bar-glyph", { "aria-hidden": "true" }, "Aa"));

    var panel = makeEl("div", "theme-popup stoch-font-popup stoch-reading-popup", {
      id: "stoch-font-list",
      role: "dialog",
      "aria-label": t("studioAria")
    });

    function addSection(labelKey, labelId) {
      var sec = makeEl("div", "stoch-studio-section");
      if (labelKey) sec.appendChild(makeEl("span", "stoch-studio-label", labelId ? { id: labelId } : null, t(labelKey)));
      panel.appendChild(sec);
      return sec;
    }

    var secScale = addSection("textSize");
    var scaleRow = makeEl("div", "stoch-studio-scale-row");
    var btnScaleDec = makeEl("button", "stoch-studio-step-btn", { type: "button", "data-scale-dir": "-1", "aria-label": t("decreaseText") }, "−");
    var scaleBadge = makeEl("span", "stoch-studio-scale-badge");
    var btnScaleInc = makeEl("button", "stoch-studio-step-btn", { type: "button", "data-scale-dir": "1", "aria-label": t("increaseText") }, "+");
    scaleRow.appendChild(btnScaleDec);
    scaleRow.appendChild(scaleBadge);
    scaleRow.appendChild(btnScaleInc);
    secScale.appendChild(scaleRow);

    var secFont = addSection("typeface", "stoch-studio-font-lbl");
    var fontGrid = makeEl("div", "stoch-studio-font-grid", { role: "radiogroup", "aria-labelledby": "stoch-studio-font-lbl" });
    for (var i = 0; i < TYPEFACES.length; i++) {
      fontGrid.appendChild(makeEl("button", "theme stoch-font-option", { type: "button", role: "radio", "aria-checked": "false", "data-font": TYPEFACES[i].id }, TYPEFACES[i].label));
    }
    secFont.appendChild(fontGrid);

    function buildSegGroup(labelKey, labelId, attr, specs) {
      var sec = addSection(labelKey, labelId);
      var group = makeEl("div", "stoch-studio-segmented", { role: "radiogroup", "aria-labelledby": labelId });
      for (var k = 0; k < specs.length; k++) {
        var attrs = { type: "button", role: "radio", "aria-checked": "false" };
        attrs[attr] = specs[k][1];
        group.appendChild(makeEl("button", "stoch-studio-seg-btn", attrs, t(specs[k][0])));
      }
      sec.appendChild(group);
      return group;
    }

    var segLeading = buildSegGroup("lineSpacing", "stoch-studio-leading-lbl", "data-leading", [
      ["spacingCompact", "compact"], ["spacingStandard", "standard"], ["spacingRelaxed", "relaxed"]
    ]);
    var segAlign = buildSegGroup("alignment", "stoch-studio-align-lbl", "data-align", [
      ["alignAuto", "auto"], ["alignLeft", "left"], ["alignJustify", "justify"]
    ]);

    var secSwitches = makeEl("div", "stoch-studio-section stoch-studio-switches");
    function buildSwitch(id, labelKey, attrName) {
      var sw = makeEl("button", "stoch-studio-switch", { type: "button", id: id, role: "switch", "aria-checked": "false", "data-switch": attrName });
      sw.appendChild(makeEl("span", "stoch-studio-switch-label", null, t(labelKey)));
      var track = makeEl("span", "stoch-studio-switch-track", { "aria-hidden": "true" });
      track.appendChild(makeEl("span", "stoch-studio-switch-thumb"));
      sw.appendChild(track);
      return sw;
    }
    var focusSwitch = buildSwitch("stoch-focus-switch", "focusMode", "focus");
    var contrastSwitch = buildSwitch("stoch-contrast-switch", "highContrast", "contrast");
    secSwitches.appendChild(focusSwitch);
    secSwitches.appendChild(contrastSwitch);
    panel.appendChild(secSwitches);

    var secPwa = addSection("pwaOfflineSection");
    secPwa.className = "stoch-studio-section stoch-studio-pwa-section";
    var pwaStatus = makeEl("div", "stoch-studio-pwa-status", { id: "stoch-pwa-status" });
    var pwaProgress = makeEl("progress", "stoch-studio-pwa-progress", { id: "stoch-pwa-progress", max: "100", value: "0", hidden: "hidden" });
    pwaProgress.style.display = "none";
    var pwaActions = makeEl("div", "stoch-studio-pwa-actions");
    var pwaCacheBtn = makeEl("button", "stoch-studio-pwa-btn", { type: "button", id: "stoch-pwa-cache-btn" }, t("pwaSaveOffline"));
    var pwaInstallBtn = makeEl("button", "stoch-studio-pwa-btn", { type: "button", id: "stoch-pwa-install-btn", hidden: "hidden" }, t("pwaInstallApp"));
    pwaInstallBtn.style.display = "none";
    pwaActions.appendChild(pwaCacheBtn);
    pwaActions.appendChild(pwaInstallBtn);
    secPwa.appendChild(pwaStatus);
    secPwa.appendChild(pwaProgress);
    secPwa.appendChild(pwaActions);
    if (isIosSafariNonStandalone()) {
      secPwa.appendChild(makeEl("p", "stoch-studio-pwa-hint", null, t("pwaIosHint")));
    }

    var secReset = addSection();
    var resetBtn = makeEl("button", "stoch-studio-reset", { type: "button" }, t("resetDefaults"));
    secReset.appendChild(resetBtn);

    host.insertBefore(toggle, anchor);
    host.insertBefore(panel, anchor);

    function syncRadioGroup(selector, attr, val) {
      var btns = panel.querySelectorAll(selector);
      for (var k = 0; k < btns.length; k++) {
        var on = btns[k].getAttribute(attr) === val;
        btns[k].classList.toggle("theme-selected", on);
        btns[k].setAttribute("aria-checked", on ? "true" : "false");
      }
    }

    function syncUI() {
      var st = readReadingStudioState();
      applyReadingStudioState(st);
      scaleBadge.textContent = st.scale + "%";
      var scaleIdx = STUDIO_SCALES.indexOf(st.scale);
      btnScaleDec.disabled = scaleIdx <= 0;
      btnScaleInc.disabled = scaleIdx >= STUDIO_SCALES.length - 1;
      syncRadioGroup(".stoch-font-option", "data-font", st.font);
      syncRadioGroup("[data-leading]", "data-leading", st.leading);
      syncRadioGroup("[data-align]", "data-align", st.align);
      focusSwitch.setAttribute("aria-checked", st.focus === "on" ? "true" : "false");
      contrastSwitch.setAttribute("aria-checked", st.contrast === "high" ? "true" : "false");
    }

    syncReadingStudioUI = syncUI;
    syncUI();

    function stepScale(dir) {
      var idx = STUDIO_SCALES.indexOf(readStudioOption(SCALE_KEY, STUDIO_SCALES, STUDIO_DEFAULTS.scale)) + dir;
      if (idx < 0 || idx >= STUDIO_SCALES.length) return;
      var next = STUDIO_SCALES[idx];
      writeStudioOption(SCALE_KEY, next);
      syncUI();
      announceStatus(t("announceScale", next));
    }
    btnScaleDec.addEventListener("click", function () { stepScale(-1); });
    btnScaleInc.addEventListener("click", function () { stepScale(1); });

    function wireRadioGroup(group, selector, attr, storageKey, announceKey) {
      group.addEventListener("click", function (event) {
        var btn = event.target.closest(selector);
        if (!btn) return;
        writeStudioOption(storageKey, btn.getAttribute(attr));
        syncUI();
        announceStatus(t(announceKey, btn.textContent.trim()));
      });
      group.addEventListener("keydown", function (event) {
        if (event.key !== "ArrowLeft" && event.key !== "ArrowRight" && event.key !== "ArrowUp" && event.key !== "ArrowDown") return;
        var btns = [].slice.call(group.querySelectorAll(selector));
        var idx = btns.indexOf(document.activeElement);
        if (idx < 0) return;
        event.preventDefault();
        event.stopPropagation();
        var delta = (event.key === "ArrowRight" || event.key === "ArrowDown") ? 1 : -1;
        var nextBtn = btns[(idx + delta + btns.length) % btns.length];
        nextBtn.focus();
        nextBtn.click();
      });
    }
    wireRadioGroup(fontGrid, ".stoch-font-option", "data-font", TYPEFACE_KEY, "announceFont");
    wireRadioGroup(segLeading, "[data-leading]", "data-leading", LEADING_KEY, "announceLeading");
    wireRadioGroup(segAlign, "[data-align]", "data-align", ALIGN_KEY, "announceAlign");

    focusSwitch.addEventListener("click", function () {
      setFocusModeActive(document.documentElement.getAttribute("data-stoch-focus") !== "on");
    });

    contrastSwitch.addEventListener("click", function () {
      var next = document.documentElement.getAttribute("data-stoch-contrast") === "high" ? "standard" : "high";
      writeStudioOption(CONTRAST_KEY, next);
      syncUI();
      renderMermaidDiagrams(true);
      announceStatus(t(next === "high" ? "announceContrastOn" : "announceContrastOff"));
    });

    resetBtn.addEventListener("click", function () {
      var wasFocusOn = document.documentElement.getAttribute("data-stoch-focus") === "on";
      writeStudioOption(TYPEFACE_KEY, STUDIO_DEFAULTS.font);
      writeStudioOption(SCALE_KEY, STUDIO_DEFAULTS.scale);
      writeStudioOption(LEADING_KEY, STUDIO_DEFAULTS.leading);
      writeStudioOption(ALIGN_KEY, STUDIO_DEFAULTS.align);
      writeStudioOption(FOCUS_KEY, STUDIO_DEFAULTS.focus);
      writeStudioOption(CONTRAST_KEY, STUDIO_DEFAULTS.contrast);
      syncUI();
      if (wasFocusOn) syncFocusSidebar(false);
      renderMermaidDiagrams(true);
      announceStatus(t("announceReset"));
    });

    function onStudioOpen() {
      syncUI();
      refreshPwaStudioUI();
      requestOfflineStatus();
      var firstBtn = panel.querySelector("button:not(:disabled)");
      if (firstBtn) firstBtn.focus();
    }

    pwaCacheBtn.addEventListener("click", function () {
      startOfflineBookCache();
    });
    pwaInstallBtn.addEventListener("click", function () {
      triggerPwaInstall();
    });
    refreshPwaStudioUI();

    if (setupNativeMenu(toggle, panel, onStudioOpen)) return;

    panel.style.display = "none";
    function closeStudio() {
      hideMenu(panel);
      toggle.setAttribute("aria-expanded", "false");
    }
    function openStudio() {
      closeOtherMenus(panel);
      showMenu(panel);
      pinMenuUnderButton(toggle, panel);
      toggle.setAttribute("aria-expanded", "true");
      onStudioOpen();
    }
    registerMenuEntry(toggle, panel, closeStudio);

    toggle.addEventListener("click", function (event) {
      event.preventDefault();
      if (isMenuOpen(panel)) { closeStudio(); toggle.focus(); }
      else openStudio();
    });
    document.addEventListener("click", function (event) {
      if (isMenuOpen(panel) && !toggle.contains(event.target) && !panel.contains(event.target)) closeStudio();
    });
    document.addEventListener("keydown", function (event) {
      if (event.key !== "Escape" || isAnyDialogOpen() || !isMenuOpen(panel)) return;
      event.preventDefault();
      event.stopPropagation();
      closeStudio();
      toggle.focus();
    }, true);
    window.addEventListener("resize", function () {
      if (isMenuOpen(panel)) pinMenuUnderButton(toggle, panel);
    });
  }

  function injectTypefacePicker() {
    injectReadingStudio();
  }

  var outlineItems = [];

  function collectOutlineHeadings(root) {
    if (!root) return [];
    var raw = root.querySelectorAll("h2, h3");
    var items = [];
    for (var i = 0; i < raw.length; i++) {
      var h = raw[i];
      if (
        h.classList.contains("mdbook-help-title") ||
        h.classList.contains("stoch-sr-only") ||
        h.hasAttribute("hidden") ||
        h.getAttribute("aria-hidden") === "true"
      ) {
        continue;
      }
      var id = h.getAttribute("id");
      if (!id) {
        var anchor = h.querySelector('a.header[href^="#"]');
        if (anchor) {
          id = anchor.getAttribute("href").slice(1);
          if (id) h.id = id;
        }
      }
      if (!id) {
        id = "stoch-sec-" + (i + 1);
        h.id = id;
      }
      var text = normalizeMathText(extractRenderedText(h)).replace(/\s+/g, " ").trim();
      if (!text) continue;
      items.push({
        el: h,
        id: id,
        level: h.tagName === "H3" ? "3" : "2",
        text: text
      });
    }
    return items;
  }

  function injectOutlineMenu(root) {
    if (typeof document === "undefined" || document.getElementById("stoch-outline-toggle")) return;
    var rightButtons = document.querySelector("#mdbook-menu-bar .right-buttons");
    if (!rightButtons) return;

    outlineItems = collectOutlineHeadings(root || document.querySelector("main"));

    var toggle = document.createElement("button");
    toggle.type = "button";
    toggle.id = "stoch-outline-toggle";
    toggle.className = "icon-button stoch-outline-toggle stoch-bar-overflow-item";
    toggle.title = t("outlineTitle");
    toggle.setAttribute("aria-label", t("outlineTitle"));
    toggle.setAttribute("aria-haspopup", "true");
    toggle.setAttribute("aria-expanded", "false");
    toggle.setAttribute("aria-controls", "stoch-outline-list");
    toggle.innerHTML =
      '<span class="fa-svg">' +
      '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" aria-hidden="true" focusable="false">' +
      '<path d="M4 6h16M8 12h12M8 18h9" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round"/>' +
      '<circle cx="4.5" cy="12" r="1.25" fill="currentColor"/>' +
      '<circle cx="4.5" cy="18" r="1.25" fill="currentColor"/>' +
      "</svg>" +
      "</span>";

    var list = document.createElement("div");
    list.id = "stoch-outline-list";
    list.className = "theme-popup stoch-outline-popup";
    list.setAttribute("role", "menu");
    list.setAttribute("aria-label", t("outlineHeader"));

    var anchor =
      document.getElementById("stoch-lang-toggle") ||
      document.getElementById("stoch-font-toggle") ||
      document.getElementById("stoch-pdf-download") ||
      rightButtons.firstChild;
    rightButtons.insertBefore(toggle, anchor);
    rightButtons.insertBefore(list, anchor);

    if (outlineItems.length < 2) {
      toggle.hidden = true;
      toggle.style.display = "none";
      toggle.setAttribute("aria-hidden", "true");
      return;
    }

    var header = document.createElement("div");
    header.className = "stoch-outline-header";
    header.textContent = t("outlineHeader");
    list.appendChild(header);

    var ul = document.createElement("ul");
    ul.className = "stoch-outline-items";
    ul.setAttribute("role", "none");
    for (var i = 0; i < outlineItems.length; i++) {
      var item = outlineItems[i];
      var li = document.createElement("li");
      li.setAttribute("role", "none");
      var link = document.createElement("a");
      link.className = "theme stoch-outline-link";
      link.setAttribute("role", "menuitem");
      link.setAttribute("data-level", item.level);
      link.setAttribute("data-target-id", item.id);
      link.href = "#" + item.id;
      link.textContent = item.text;
      li.appendChild(link);
      ul.appendChild(li);
    }
    list.appendChild(ul);

    function syncOutlineActive() {
      if (!outlineItems.length) return;
      var activeId = outlineItems[0].id;
      for (var k = 0; k < outlineItems.length; k++) {
        var rect = outlineItems[k].el.getBoundingClientRect();
        if (rect.top <= 120) {
          activeId = outlineItems[k].id;
        } else {
          break;
        }
      }
      var links = list.querySelectorAll(".stoch-outline-link");
      for (var m = 0; m < links.length; m++) {
        var on = links[m].getAttribute("data-target-id") === activeId;
        links[m].classList.toggle("is-active", on);
        if (on) links[m].setAttribute("aria-current", "location");
        else links[m].removeAttribute("aria-current");
      }
    }

    if (typeof window.IntersectionObserver === "function") {
      var obs = new window.IntersectionObserver(
        function () {
          syncOutlineActive();
        },
        { rootMargin: "-64px 0px -65% 0px", threshold: 0 }
      );
      for (var o = 0; o < outlineItems.length; o++) {
        obs.observe(outlineItems[o].el);
      }
    }

    wireActionMenu(
      toggle,
      list,
      ".stoch-outline-link",
      syncOutlineActive,
      function (options) {
        for (var idx = 0; idx < options.length; idx++) {
          if (options[idx].classList.contains("is-active")) return idx;
        }
        return 0;
      },
      {
        onOptionClick: function (option, event) {
          var targetId = option.getAttribute("data-target-id");
          var targetEl = targetId ? document.getElementById(targetId) : null;
          if (!targetEl) return false;
          event.preventDefault();
          hideMenu(list);
          toggle.setAttribute("aria-expanded", "false");
          var reduced =
            window.matchMedia &&
            window.matchMedia("(prefers-reduced-motion: reduce)").matches;
          targetEl.scrollIntoView({
            behavior: reduced ? "auto" : "smooth",
            block: "start"
          });
          if (window.history && typeof window.history.replaceState === "function") {
            try {
              window.history.replaceState(null, "", "#" + targetId);
            } catch (e) {}
          }
          syncOutlineActive();
          return true;
        }
      }
    );
  }

  var helpDialogEl = null;
  var lastHelpOpener = null;

  function ensureHelpDialog() {
    if (helpDialogEl) return helpDialogEl;
    var existing = document.getElementById("stoch-help-dialog");
    if (existing) {
      helpDialogEl = existing;
      return existing;
    }

    var dialog = makeEl("dialog", "stoch-help-dialog", { id: "stoch-help-dialog", closedby: "any", "aria-labelledby": "stoch-help-title" });
    var header = makeEl("div", "stoch-help-header");
    header.appendChild(makeEl("h2", "stoch-help-title", { id: "stoch-help-title" }, t("helpDialogTitle")));
    var closeBtn = makeEl("button", "stoch-help-close", { type: "button", "aria-label": t("helpCloseAria") }, "✕");
    header.appendChild(closeBtn);
    dialog.appendChild(header);

    var tablist = makeEl("div", "stoch-help-tabs", { role: "tablist" });
    var tabDefs = [["guide", "helpTabGuide"], ["controls", "helpTabControls"], ["shortcuts", "helpTabShortcuts"]];
    var tabBtns = [];
    for (var i = 0; i < tabDefs.length; i++) {
      var tb = makeEl("button", "stoch-help-tab", {
        type: "button",
        id: "stoch-help-tab-" + tabDefs[i][0],
        role: "tab",
        "data-help-tab": tabDefs[i][0],
        "aria-controls": "stoch-help-panel-" + tabDefs[i][0],
        "aria-selected": i === 0 ? "true" : "false",
        tabindex: i === 0 ? "0" : "-1"
      }, t(tabDefs[i][1]));
      tablist.appendChild(tb);
      tabBtns.push(tb);
    }
    dialog.appendChild(tablist);

    var body = makeEl("div", "stoch-help-body");
    function makePanel(id, hidden) {
      var sec = makeEl("section", "stoch-help-panel", { id: "stoch-help-panel-" + id, role: "tabpanel", "aria-labelledby": "stoch-help-tab-" + id, tabindex: "0" });
      if (hidden) sec.hidden = true;
      body.appendChild(sec);
      return sec;
    }

    var pGuide = makePanel("guide", false);
    pGuide.appendChild(makeEl("h4", null, null, t("helpTriadHeading")));
    var triadGrid = makeEl("div", "stoch-help-triad-grid");
    var planes = [["e", "helpPlaneETitle", "helpPlaneEDesc"], ["v", "helpPlaneVTitle", "helpPlaneVDesc"], ["g", "helpPlaneGTitle", "helpPlaneGDesc"]];
    for (var p = 0; p < planes.length; p++) {
      var card = makeEl("div", "stoch-help-triad-card", { "data-plane": planes[p][0] });
      card.appendChild(makeEl("strong", null, null, t(planes[p][1])));
      card.appendChild(makeEl("p", null, null, t(planes[p][2])));
      triadGrid.appendChild(card);
    }
    pGuide.appendChild(triadGrid);
    pGuide.appendChild(makeEl("h4", null, null, t("helpArchHeading")));
    var archList = makeEl("ul");
    var archKeys = ["helpArchPrologue", "helpArchParts", "helpArchApp"];
    for (var ai = 0; ai < archKeys.length; ai++) archList.appendChild(makeEl("li", null, null, t(archKeys[ai])));
    pGuide.appendChild(archList);
    pGuide.appendChild(makeEl("h4", null, null, t("helpLayerHeading")));
    pGuide.appendChild(makeEl("p", null, null, t("helpLayerDesc")));

    var pControls = makePanel("controls", true);
    var ctrlList = makeEl("div", "stoch-help-controls-list");
    var ctrlKeys = ["helpCtrlPalette", "helpCtrlStudio", "helpCtrlOutline", "helpCtrlSearch", "helpCtrlEditions", "helpCtrlZoom"];
    for (var ci = 0; ci < ctrlKeys.length; ci++) {
      var full = t(ctrlKeys[ci]);
      var colonIdx = full.indexOf(":");
      var cItem = makeEl("div", "stoch-help-control-item");
      if (colonIdx > 0) {
        cItem.appendChild(makeEl("strong", null, null, full.slice(0, colonIdx).trim()));
        cItem.appendChild(makeEl("span", null, null, full.slice(colonIdx + 1).trim()));
      } else {
        cItem.textContent = full;
      }
      ctrlList.appendChild(cItem);
    }
    pControls.appendChild(ctrlList);

    var pShortcuts = makePanel("shortcuts", true);
    var scGrid = makeEl("div", "stoch-help-shortcuts-grid");
    var scDefs = [
      [["←", "→"], "helpShortcutNav"], [["/", "S"], "helpShortcutSearch"],
      [["?"], "helpShortcutHelp"], [["F"], "helpShortcutFocus"], [["Esc"], "helpShortcutEsc"]
    ];
    for (var si = 0; si < scDefs.length; si++) {
      var row = makeEl("div", "stoch-help-shortcut-row");
      var keyWrap = makeEl("span", "stoch-help-shortcut-keys");
      for (var ki = 0; ki < scDefs[si][0].length; ki++) {
        if (ki > 0) keyWrap.appendChild(document.createTextNode(" / "));
        keyWrap.appendChild(makeEl("kbd", null, null, scDefs[si][0][ki]));
      }
      row.appendChild(keyWrap);
      row.appendChild(makeEl("span", "stoch-help-shortcut-desc", null, t(scDefs[si][1])));
      scGrid.appendChild(row);
    }
    pShortcuts.appendChild(scGrid);

    dialog.appendChild(body);
    document.body.appendChild(dialog);

    var panels = [pGuide, pControls, pShortcuts];

    function activateTab(index, moveFocus) {
      var wrapped = ((index % tabBtns.length) + tabBtns.length) % tabBtns.length;
      for (var j = 0; j < tabBtns.length; j++) {
        var active = j === wrapped;
        tabBtns[j].setAttribute("aria-selected", active ? "true" : "false");
        tabBtns[j].tabIndex = active ? 0 : -1;
        panels[j].hidden = !active;
      }
      if (moveFocus) tabBtns[wrapped].focus();
    }

    tablist.addEventListener("click", function (event) {
      var btn = event.target.closest(".stoch-help-tab");
      if (!btn) return;
      var idx = tabBtns.indexOf(btn);
      if (idx >= 0) activateTab(idx, true);
    });

    tablist.addEventListener("keydown", function (event) {
      var activeBtn = document.activeElement && document.activeElement.closest
        ? document.activeElement.closest(".stoch-help-tab")
        : null;
      var idx = tabBtns.indexOf(activeBtn);
      if (idx < 0) idx = 0;
      var rtl = document.documentElement.dir === "rtl";
      if (event.key === "ArrowRight") {
        event.preventDefault();
        event.stopPropagation();
        activateTab(idx + (rtl ? -1 : 1), true);
      } else if (event.key === "ArrowLeft") {
        event.preventDefault();
        event.stopPropagation();
        activateTab(idx + (rtl ? 1 : -1), true);
      } else if (event.key === "Home") {
        event.preventDefault();
        event.stopPropagation();
        activateTab(0, true);
      } else if (event.key === "End") {
        event.preventDefault();
        event.stopPropagation();
        activateTab(tabBtns.length - 1, true);
      }
    });

    function restoreHelpFocus() {
      var target = lastHelpOpener;
      if (!target || !document.contains(target) || typeof target.focus !== "function") {
        target = document.getElementById("stoch-help-toggle");
      }
      if (target && typeof target.focus === "function") target.focus();
      lastHelpOpener = null;
    }

    function closeHelp() {
      if (typeof dialog.close === "function") {
        try { if (dialog.open) dialog.close(); } catch (_) {}
      }
      dialog.removeAttribute("open");
      restoreHelpFocus();
    }

    dialog.addEventListener("close", restoreHelpFocus);
    closeBtn.addEventListener("click", function (event) { event.preventDefault(); closeHelp(); });
    dialog.addEventListener("click", function (event) { if (event.target === dialog) closeHelp(); });
    dialog.addEventListener("keydown", function (event) {
      if (event.key === "ArrowLeft" || event.key === "ArrowRight") event.stopPropagation();
    });
    document.addEventListener("keydown", function (event) {
      if (event.key === "Escape" && (dialog.open || dialog.hasAttribute("open"))) {
        event.preventDefault();
        event.stopPropagation();
        closeHelp();
      }
    }, true);

    helpDialogEl = dialog;
    return dialog;
  }

  function toggleHelpDialog(opener) {
    var dialog = ensureHelpDialog();
    var isOpen = !!(dialog.open || dialog.hasAttribute("open"));
    if (isOpen) {
      if (typeof dialog.close === "function") {
        try {
          dialog.close();
        } catch (_) {}
      }
      dialog.removeAttribute("open");
      var target = lastHelpOpener;
      if (!target || !document.contains(target) || typeof target.focus !== "function") {
        target = document.getElementById("stoch-help-toggle");
      }
      if (target && typeof target.focus === "function") {
        target.focus();
      }
      lastHelpOpener = null;
      return;
    }
    closeAllMenus();
    lastHelpOpener = opener || document.activeElement || document.getElementById("stoch-help-toggle");
    if (typeof dialog.showModal === "function") {
      try {
        dialog.showModal();
      } catch (_) {
        dialog.setAttribute("open", "open");
      }
    } else {
      dialog.setAttribute("open", "open");
    }
    var activeTab = dialog.querySelector('.stoch-help-tab[aria-selected="true"]');
    if (activeTab) activeTab.focus();
  }

  var globalShortcutsInstalled = false;
  function installGlobalShortcuts() {
    if (globalShortcutsInstalled || typeof document === "undefined") return;
    globalShortcutsInstalled = true;
    document.addEventListener(
      "keydown",
      function (event) {
        if (event.ctrlKey || event.metaKey || event.altKey) return;
        if (isEditableTarget(event.target)) return;
        if (event.key === "?") {
          event.preventDefault();
          event.stopImmediatePropagation();
          toggleHelpDialog(document.activeElement);
          return;
        }
        if (!event.shiftKey && (event.key === "f" || event.key === "F") && !isAnyDialogOpen()) {
          event.preventDefault();
          var isOn = document.documentElement.getAttribute("data-stoch-focus") === "on";
          setFocusModeActive(!isOn);
        }
      },
      true
    );
  }

  function injectHelpButton() {
    if (typeof document === "undefined") return;
    document.documentElement.classList.add("stoch-help-ready");
    installGlobalShortcuts();
    ensureHelpDialog();
    if (document.getElementById("stoch-help-toggle")) return;
    var rightButtons = document.querySelector("#mdbook-menu-bar .right-buttons");
    if (!rightButtons) return;

    var toggle = document.createElement("button");
    toggle.type = "button";
    toggle.id = "stoch-help-toggle";
    toggle.className = "icon-button stoch-help-toggle";
    toggle.title = t("helpTitle");
    toggle.setAttribute("aria-label", t("helpTitle"));
    toggle.setAttribute("aria-haspopup", "dialog");
    toggle.setAttribute("aria-controls", "stoch-help-dialog");
    toggle.innerHTML =
      '<span class="fa-svg">' +
      '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" aria-hidden="true" focusable="false">' +
      '<circle cx="12" cy="12" r="9.25" fill="none" stroke="currentColor" stroke-width="1.8"/>' +
      '<path d="M9.6 9.4a2.6 2.6 0 0 1 4.9 1.1c0 1.6-2.5 2.1-2.5 3.6" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/>' +
      '<circle cx="12" cy="17.2" r="1.1" fill="currentColor"/>' +
      "</svg>" +
      "</span>";

    toggle.addEventListener("click", function (event) {
      event.preventDefault();
      toggleHelpDialog(toggle);
    });

    var pdfList = document.getElementById("stoch-pdf-list");
    var pdfToggle = document.getElementById("stoch-pdf-download");
    var repoLink = rightButtons.querySelector(".stoch-repo-link, a[href*='github.com']");
    var moreToggle = document.getElementById("stoch-more-toggle");
    var anchor =
      (pdfList && pdfList.nextSibling) ||
      (pdfToggle && pdfToggle.nextSibling) ||
      repoLink ||
      moreToggle ||
      null;
    rightButtons.insertBefore(toggle, anchor);
  }

  function injectMoreMenu() {
    if (typeof document === "undefined" || document.getElementById("stoch-more-toggle")) return;
    var rightButtons = document.querySelector("#mdbook-menu-bar .right-buttons");
    if (!rightButtons) return;

    var toggle = document.createElement("button");
    toggle.type = "button";
    toggle.id = "stoch-more-toggle";
    toggle.className = "icon-button stoch-more-toggle";
    toggle.title = t("moreTitle");
    toggle.setAttribute("aria-label", t("moreTitle"));
    toggle.setAttribute("aria-haspopup", "true");
    toggle.setAttribute("aria-expanded", "false");
    toggle.setAttribute("aria-controls", "stoch-more-list");
    toggle.innerHTML =
      '<span class="fa-svg">' +
      '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" aria-hidden="true" focusable="false">' +
      '<circle cx="5.5" cy="12" r="1.75" fill="currentColor"/>' +
      '<circle cx="12" cy="12" r="1.75" fill="currentColor"/>' +
      '<circle cx="18.5" cy="12" r="1.75" fill="currentColor"/>' +
      "</svg>" +
      "</span>";

    var list = document.createElement("ul");
    list.id = "stoch-more-list";
    list.className = "theme-popup stoch-more-popup";
    list.setAttribute("role", "menu");
    list.setAttribute("aria-label", t("moreTitle"));

    rightButtons.appendChild(toggle);
    rightButtons.appendChild(list);

    function createMoreItem(tag, iconText, labelText, badgeText) {
      var li = document.createElement("li");
      li.setAttribute("role", "none");
      var el = document.createElement(tag);
      if (tag === "button") el.type = "button";
      el.className = "theme stoch-more-item";
      el.setAttribute("role", "menuitem");

      var icon = document.createElement("span");
      icon.className = "stoch-more-icon";
      icon.setAttribute("aria-hidden", "true");
      icon.textContent = iconText;
      var label = document.createElement("span");
      label.className = "stoch-more-label";
      label.textContent = labelText;

      el.appendChild(icon);
      el.appendChild(label);
      if (badgeText) {
        var badge = document.createElement("span");
        badge.className = "stoch-more-badge";
        badge.textContent = badgeText;
        el.appendChild(badge);
      }
      li.appendChild(el);
      list.appendChild(li);
      return el;
    }

    function populateMoreMenu() {
      list.innerHTML = "";
      var outlineToggle = document.getElementById("stoch-outline-toggle");
      if (outlineItems.length >= 2 && outlineToggle && !outlineToggle.hidden) {
        var outlineItem = createMoreItem("button", "≡", t("moreOutline"), null);
        outlineItem.setAttribute("data-more-action", "outline");
      }
      var langItem = createMoreItem("button", "⊕", t("moreLanguage"), getCurrentLang());
      langItem.setAttribute("data-more-action", "lang");
      var pdfItem = createMoreItem("button", "↓", t("morePdf"), null);
      pdfItem.setAttribute("data-more-action", "pdf");

      var repoLink = rightButtons.querySelector(".stoch-repo-link, a[href*='github.com']");
      if (repoLink && repoLink.getAttribute("href")) {
        var repoItem = createMoreItem("a", "↗", t("moreRepo"), null);
        repoItem.href = repoLink.getAttribute("href");
      }
      if (deferredInstallPrompt) {
        var installItem = createMoreItem("button", "⬇", t("pwaInstallApp"), null);
        installItem.setAttribute("data-more-action", "install");
      }
    }

    populateMoreMenu();

    wireActionMenu(toggle, list, ".stoch-more-item", populateMoreMenu, null, {
      onOptionClick: function (option, event) {
        var action = option.getAttribute("data-more-action");
        if (!action) return false;
        event.preventDefault();
        event.stopPropagation();
        hideMenu(list);
        toggle.setAttribute("aria-expanded", "false");
        if (action === "install") {
          triggerPwaInstall();
          return true;
        }

        var map = {
          outline: ["stoch-outline-toggle", "stoch-outline-list"],
          lang: ["stoch-lang-toggle", "stoch-lang-list"],
          pdf: ["stoch-pdf-download", "stoch-pdf-list"]
        };
        var pair = map[action];
        if (!pair) return true;
        var targetToggle = document.getElementById(pair[0]);
        var targetList = document.getElementById(pair[1]);
        if (!targetToggle || !targetList) return true;
        if (MENU_HAS_POPOVER) {
          showMenu(targetList);
        } else {
          targetToggle.click();
        }
        return true;
      }
    });
  }

  function refreshBarTitleText() {
    var btn = document.getElementById("stoch-bar-title");
    var h1 = document.querySelector("main h1");
    if (!btn || !h1) return;
    var cleanTitle = normalizeMathText(extractRenderedText(h1)).replace(/\s+/g, " ").trim();
    btn.textContent = cleanTitle;
    btn.title = cleanTitle;
  }

  function setupBarTitle() {
    var btn = document.getElementById("stoch-bar-title");
    var h1 = document.querySelector("main h1");
    if (!btn || !h1) return;

    btn.setAttribute("aria-label", t("scrollToTop"));
    refreshBarTitleText();

    function updateVisibility() {
      var bar = document.getElementById("mdbook-menu-bar");
      var barBottom = bar ? bar.getBoundingClientRect().bottom : 52;
      var rect = h1.getBoundingClientRect();
      btn.classList.toggle("is-visible", rect.bottom <= barBottom + 2);
    }

    updateVisibility();

    if (typeof window.IntersectionObserver === "function") {
      var bar = document.getElementById("mdbook-menu-bar");
      var barHeight = bar ? Math.round(bar.getBoundingClientRect().height || 52) : 52;
      var obs = new window.IntersectionObserver(
        function () {
          updateVisibility();
        },
        { rootMargin: "-" + barHeight + "px 0px 0px 0px", threshold: [0, 1] }
      );
      obs.observe(h1);
    } else {
      window.addEventListener("scroll", updateVisibility, { passive: true });
    }

    if (btn.getAttribute("data-bar-title-wired") !== "true") {
      btn.setAttribute("data-bar-title-wired", "true");
      btn.addEventListener("click", function () {
        var reduced =
          window.matchMedia &&
          window.matchMedia("(prefers-reduced-motion: reduce)").matches;
        window.scrollTo({
          top: 0,
          behavior: reduced ? "auto" : "smooth"
        });
      });
    }
  }

  // Exercise self-checks (B1 grammar, B2 enhancer). mdBook renders a ```check fence as
  // <pre><code class="language-check id=43.3 kind=value accept=0.95|0.20 tol=0.005">, so the
  // whole attribute grammar arrives as space-separated class tokens. This turns the block
  // into a native <details>/<summary> whose reveal is the authored body, and keeps the
  // reader's state in localStorage under one key per exercise. Without JavaScript the
  // authored <pre> stays exactly as authored: nothing is locked behind script.
  // Styling is not done here: the widget ships unstyled and theme/book.css owns every
  // colour, spacing and typography decision through the classes published below.
  var CHECK_KEY_PREFIX = "stoch-check:v1:";
  var CHECK_EMPTY_VERDICT = "—";
  var CHECK_DERIVE_VERDICT = "sem gabarito: a resposta confere com a sua própria leitura";
  var checkWidgets = [];
  var checkResetRegistered = false;

  function checkStore() {
    try {
      return window.localStorage || null;
    } catch (e) {
      return null;
    }
  }

  function readCheckState(id) {
    var store = checkStore();
    if (!store) return null;
    try {
      var raw = store.getItem(CHECK_KEY_PREFIX + id);
      if (!raw) return null;
      var parsed = JSON.parse(raw);
      if (!parsed || typeof parsed !== "object" || parsed.v !== 1) return null;
      var criteria = [];
      if (Object.prototype.toString.call(parsed.criteria) === "[object Array]") {
        for (var i = 0; i < parsed.criteria.length; i++) criteria.push(parsed.criteria[i] === true);
      }
      return {
        v: 1,
        attempt: typeof parsed.attempt === "string" ? parsed.attempt : "",
        revealed: parsed.revealed === true,
        criteria: criteria,
        verdict: typeof parsed.verdict === "string" ? parsed.verdict : "",
        ts: typeof parsed.ts === "number" ? parsed.ts : 0
      };
    } catch (e) {
      return null;
    }
  }

  function writeCheckState(id, state) {
    var store = checkStore();
    if (!store) return;
    try {
      store.setItem(
        CHECK_KEY_PREFIX + id,
        JSON.stringify({
          v: 1,
          attempt: state.attempt,
          revealed: state.revealed,
          criteria: state.criteria,
          verdict: state.verdict,
          ts: Date.now()
        })
      );
    } catch (e) {
      /* private mode or a full quota: the check degrades to session-only. */
    }
  }

  function deleteCheckState(id) {
    var store = checkStore();
    if (!store) return;
    try {
      store.removeItem(CHECK_KEY_PREFIX + id);
    } catch (e) {
      /* non-fatal: the entry simply survives. */
    }
  }

  function clearAllCheckState() {
    var store = checkStore();
    if (!store) return;
    try {
      var doomed = [];
      for (var i = 0; i < store.length; i++) {
        var key = store.key(i);
        if (key && key.indexOf(CHECK_KEY_PREFIX) === 0) doomed.push(key);
      }
      for (var d = 0; d < doomed.length; d++) store.removeItem(doomed[d]);
    } catch (e) {
      /* non-fatal: a partial clear is still a clear. */
    }
  }

  // class="language-check id=43.3 kind=value accept=0.95|0.20 tol=0.005"
  function parseCheckBlock(codeEl) {
    var tokens = [];
    for (var c = 0; c < codeEl.classList.length; c++) {
      var token = codeEl.classList[c];
      if (token !== "language-check") tokens.push(token);
    }
    var attrs = {};
    for (var t = 0; t < tokens.length; t++) {
      var eq = tokens[t].indexOf("=");
      if (eq <= 0) continue;
      var key = tokens[t].slice(0, eq);
      if (!/^[A-Za-z_][A-Za-z0-9_]*$/.test(key)) continue;
      attrs[key] = tokens[t].slice(eq + 1);
    }
    var id = attrs.id || "";
    var kind = attrs.kind || "";
    if (!/^\d+\.\d+$/.test(id)) return null;
    if (kind !== "value" && kind !== "derive" && kind !== "rubric") return null;
    var accept = attrs.accept ? attrs.accept.split("|") : [];
    var values = [];
    for (var a = 0; a < accept.length; a++) {
      if (accept[a]) values.push(accept[a]);
    }
    if (kind === "value" && !values.length) return null;
    var tol = parseFloat(attrs.tol);
    if (!isFinite(tol) || tol < 0) tol = 0;
    return { id: id, chapter: id.split(".")[0], ordinal: parseInt(id.split(".")[1], 10), kind: kind, accept: values, tol: tol };
  }

  // Body protocol: `* ` lines are rubric criteria, blank lines separate paragraphs and every
  // other line is reveal text that wraps, so a run of non-blank lines becomes one <p>.
  function splitCheckBody(text) {
    var criteria = [];
    var paragraphs = [];
    var buffer = [];
    var lines = String(text || "").replace(/\r\n?/g, "\n").split("\n");
    var flush = function () {
      if (!buffer.length) return;
      var joined = buffer.join(" ").replace(/\s+/g, " ").trim();
      if (joined) paragraphs.push(joined);
      buffer = [];
    };
    for (var i = 0; i < lines.length; i++) {
      var line = lines[i].replace(/\s+$/, "");
      if (/^[ \t]*\* /.test(line)) {
        flush();
        var criterion = line.replace(/^[ \t]*\* /, "").trim();
        if (criterion) criteria.push(criterion);
        continue;
      }
      if (!line.trim()) {
        flush();
        continue;
      }
      buffer.push(line.trim());
    }
    flush();
    return { criteria: criteria, paragraphs: paragraphs };
  }

  // Normalisation order from the B1 contract: trim, unwrap $…$, drop $, drop thousands
  // separators, drop a trailing %, collapse whitespace, then split on , ; and whitespace.
  function normalizeCheckToken(text) {
    var value = String(text == null ? "" : text).trim();
    var wrapped = value.match(/^\$([\s\S]*)\$$/);
    if (wrapped) value = wrapped[1];
    value = value.replace(/\$/g, "");
    value = value.replace(/(\d),(?=\d{3}(?!\d))/g, "$1");
    value = value.replace(/\s*%\s*$/, "");
    return value.replace(/\s+/g, " ").trim();
  }

  function splitCheckTokens(text) {
    var normalized = normalizeCheckToken(text);
    if (!normalized) return [];
    var parts = normalized.split(/[,;\s]+/);
    var out = [];
    for (var i = 0; i < parts.length; i++) {
      if (parts[i]) out.push(parts[i]);
    }
    return out;
  }

  function checkTokenMatches(attempt, expected, tol) {
    var left = parseFloat(attempt);
    var right = parseFloat(expected);
    if (isFinite(left) && isFinite(right)) return Math.abs(left - right) <= tol + 1e-12;
    return attempt.toLowerCase() === expected.toLowerCase();
  }

  function valueVerdict(attemptText, spec) {
    var tokens = splitCheckTokens(attemptText);
    if (!tokens.length) return CHECK_EMPTY_VERDICT;
    var unmatched = 0;
    for (var i = 0; i < tokens.length; i++) {
      var hit = false;
      for (var j = 0; j < spec.accept.length; j++) {
        if (checkTokenMatches(tokens[i], spec.accept[j], spec.tol)) {
          hit = true;
          break;
        }
      }
      if (!hit) unmatched += 1;
    }
    if (unmatched > 0) return "não fecha";
    var covered = 0;
    for (var k = 0; k < spec.accept.length; k++) {
      for (var m = 0; m < tokens.length; m++) {
        if (checkTokenMatches(spec.accept[k], tokens[m], spec.tol)) {
          covered += 1;
          break;
        }
      }
    }
    return covered === spec.accept.length ? "confere" : "faltam valores";
  }

  function checkVerdictTone(verdict) {
    if (verdict === "confere" || verdict === "completo" || verdict === "marcado: consegui") return "ok";
    if (verdict === "faltam valores" || verdict === "marcado: rever") return "warn";
    if (verdict === "não fecha") return "bad";
    return "idle";
  }

  function nodeFollows(earlier, later) {
    if (!earlier || !later) return false;
    if (earlier === later) return false;
    return (earlier.compareDocumentPosition(later) & 4) === 4;
  }

  function exercisesHeadingBefore(root, node) {
    var headings = root.querySelectorAll("h2");
    var found = null;
    for (var i = 0; i < headings.length; i++) {
      if (!nodeFollows(headings[i], node)) continue;
      found = headings[i];
    }
    if (!found) return null;
    return /^exercises$/i.test((found.textContent || "").trim()) ? found : null;
  }

  function precedingListItem(pre) {
    var node = pre.previousElementSibling;
    while (node) {
      if (node.tagName === "OL" || node.tagName === "UL") {
        var items = node.querySelectorAll("li");
        return items.length ? items[items.length - 1] : null;
      }
      node = node.previousElementSibling;
    }
    return null;
  }

  function listItemOrdinal(item) {
    var list = item.parentElement;
    if (!list) return 0;
    var index = 1;
    for (var i = 0; i < list.children.length; i++) {
      if (list.children[i] === item) {
        index = i + 1;
        break;
      }
    }
    var start = parseInt(list.getAttribute("start"), 10);
    if (!isFinite(start)) start = 1;
    return start + index - 1;
  }

  function itemLeadText(item) {
    if (!item) return "";
    var strong = item.querySelector("strong");
    var text = strong ? strong.textContent : item.textContent;
    return String(text || "").replace(/\s+/g, " ").replace(/:\s*$/, "").trim();
  }

  function createCheckButton(label, className) {
    var button = document.createElement("button");
    button.type = "button";
    button.className = "stoch-check-btn" + (className ? " " + className : "");
    button.textContent = label;
    return button;
  }

  // The reset control sits in its own row right after the Exercises heading, never inside
  // it: the heading's text is the section name, and mdBook's TOC, search snippets and
  // every "is this the Exercises section" test read it.
  function registerCheckReset(heading) {
    if (!heading || checkResetRegistered) return;
    checkResetRegistered = true;
    var row = document.createElement("div");
    row.className = "stoch-check-reset-row";
    row.setAttribute("data-stoch-check-reset-row", "true");
    var button = createCheckButton("Limpar respostas", "stoch-check-reset");
    button.setAttribute("data-stoch-check-reset", "true");
    button.addEventListener("click", function () {
      clearAllCheckState();
      for (var i = 0; i < checkWidgets.length; i++) checkWidgets[i]();
    });
    row.appendChild(button);
    if (heading.parentNode) heading.parentNode.insertBefore(row, heading.nextSibling);
  }

  function hydrateExerciseCheck(root, codeEl) {
    var pre = codeEl.parentElement;
    if (!pre || pre.tagName !== "PRE") return;
    if (codeEl.getAttribute("data-stoch-check") === "hydrated") return;
    var spec = parseCheckBlock(codeEl);
    if (!spec) return;
    var body = splitCheckBody(codeEl.textContent);
    if (!body.paragraphs.length && !body.criteria.length) return;
    if (spec.kind === "rubric" && !body.criteria.length) return;

    var heading = exercisesHeadingBefore(root, pre);
    var item = null;
    if (heading) {
      var candidate = precedingListItem(pre);
      if (candidate && nodeFollows(heading, candidate) && listItemOrdinal(candidate) === spec.ordinal) item = candidate;
    }

    var state = readCheckState(spec.id) || {
      v: 1,
      attempt: "",
      revealed: false,
      criteria: [],
      verdict: "",
      ts: 0
    };
    var hydrating = true;

    // The widget is a div around the disclosure, not the <details> itself: the attempt
    // field, Conferir and the verdict have to stay reachable while the answer is still
    // collapsed, otherwise the only route to the check would be to reveal the answer
    // first. The disclosure keeps the native <details>/<summary> pair inside.
    var widget = document.createElement("div");
    widget.className = "stoch-check";
    widget.setAttribute("data-check-id", spec.id);
    widget.setAttribute("data-kind", spec.kind);
    widget.setAttribute("data-revealed", "false");

    var details = document.createElement("details");
    details.className = "stoch-check-disclosure";
    widget.appendChild(details);

    var summary = document.createElement("summary");
    summary.className = "stoch-check-summary";
    summary.id = "stoch-check-" + spec.id + "-summary";
    var lead = itemLeadText(item);
    summary.textContent = "Exercício " + spec.ordinal + (lead ? " — " + lead : "");
    details.appendChild(summary);

    var bodyEl = document.createElement("div");
    bodyEl.className = "stoch-check-body";
    bodyEl.id = "stoch-check-" + spec.id + "-body";
    for (var p = 0; p < body.paragraphs.length; p++) {
      var para = document.createElement("p");
      para.textContent = normalizeMathText(body.paragraphs[p]);
      bodyEl.appendChild(para);
    }
    details.appendChild(bodyEl);

    var controls = document.createElement("form");
    controls.className = "stoch-check-controls";
    controls.setAttribute("novalidate", "");
    controls.addEventListener("submit", function (event) {
      event.preventDefault();
      if (verify) verify();
    });
    widget.appendChild(controls);

    var verdictEl = document.createElement("p");
    verdictEl.className = "stoch-check-verdict";
    verdictEl.id = "stoch-check-" + spec.id + "-verdict";
    verdictEl.setAttribute("role", "status");
    verdictEl.setAttribute("aria-live", "polite");
    verdictEl.setAttribute("aria-atomic", "true");
    widget.appendChild(verdictEl);

    var input = null;
    var rubricInputs = [];
    var verify = null;
    var saveTimer = null;
    var suppressToggleSave = false;

    function save(immediate) {
      if (saveTimer) {
        clearTimeout(saveTimer);
        saveTimer = null;
      }
      if (immediate) {
        writeCheckState(spec.id, state);
        return;
      }
      saveTimer = setTimeout(function () {
        saveTimer = null;
        writeCheckState(spec.id, state);
      }, 200);
    }

    function criteriaChecked() {
      var count = 0;
      for (var i = 0; i < rubricInputs.length; i++) {
        if (rubricInputs[i].checked) count += 1;
      }
      return count;
    }

    function renderVerdict() {
      var text = state.verdict;
      if (!text) {
        if (spec.kind === "derive") text = CHECK_DERIVE_VERDICT;
        else if (spec.kind === "rubric") text = criteriaChecked() + " de " + rubricInputs.length + " critérios";
        else text = CHECK_EMPTY_VERDICT;
      }
      verdictEl.textContent = text;
      verdictEl.setAttribute("data-tone", checkVerdictTone(state.verdict));
    }

    function setVerdict(text, immediate) {
      state.verdict = text || "";
      renderVerdict();
      save(immediate !== false);
    }

    function reveal() {
      if (details.open) return;
      details.open = true;
    }

    var showBtn = createCheckButton("Mostrar resposta", "stoch-check-reveal");
    controls.appendChild(showBtn);
    showBtn.addEventListener("click", reveal);

    var clearBtn = createCheckButton("Limpar", "stoch-check-clear");
    controls.appendChild(clearBtn);

    if (spec.kind === "value") {
      var field = document.createElement("span");
      field.className = "stoch-check-field";
      var label = document.createElement("label");
      label.className = "stoch-check-label";
      label.setAttribute("for", "stoch-check-" + spec.id + "-attempt");
      label.textContent = "Sua resposta";
      input = document.createElement("input");
      input.type = "text";
      input.id = "stoch-check-" + spec.id + "-attempt";
      input.className = "stoch-check-input";
      input.setAttribute("inputmode", "decimal");
      input.setAttribute("autocomplete", "off");
      input.setAttribute("aria-describedby", verdictEl.id);
      field.appendChild(label);
      field.appendChild(input);
      controls.insertBefore(field, showBtn);
      input.addEventListener("input", function () {
        state.attempt = input.value;
        if (state.verdict && state.verdict !== CHECK_EMPTY_VERDICT) {
          state.verdict = "";
          renderVerdict();
        }
        save(false);
      });
      var checkBtn = createCheckButton("Conferir", "stoch-check-verify");
      controls.insertBefore(checkBtn, showBtn);
      verify = function () {
        state.attempt = input.value;
        setVerdict(valueVerdict(state.attempt, spec), true);
      };
      checkBtn.addEventListener("click", verify);
    }

    if (spec.kind === "derive") {
      var doneBtn = createCheckButton("Consegui", "stoch-check-done");
      var reviewBtn = createCheckButton("Rever", "stoch-check-review");
      controls.insertBefore(doneBtn, showBtn);
      controls.insertBefore(reviewBtn, clearBtn);
      doneBtn.addEventListener("click", function () {
        setVerdict("marcado: consegui", true);
      });
      reviewBtn.addEventListener("click", function () {
        setVerdict("marcado: rever", true);
      });
    }

    if (spec.kind === "rubric") {
      var fieldset = document.createElement("fieldset");
      fieldset.className = "stoch-check-criteria";
      var legend = document.createElement("legend");
      legend.className = "stoch-check-legend";
      legend.textContent = "Critérios (" + body.criteria.length + ")";
      fieldset.appendChild(legend);
      for (var c = 0; c < body.criteria.length; c++) {
        var criterionId = "stoch-check-" + spec.id + "-criterion-" + (c + 1);
        var row = document.createElement("div");
        row.className = "stoch-check-criterion";
        var box = document.createElement("input");
        box.type = "checkbox";
        box.id = criterionId;
        box.className = "stoch-check-box";
        box.value = String(c + 1);
        var boxLabel = document.createElement("label");
        boxLabel.setAttribute("for", criterionId);
        boxLabel.className = "stoch-check-criterion-label";
        boxLabel.textContent = normalizeMathText(body.criteria[c]);
        row.appendChild(box);
        row.appendChild(boxLabel);
        fieldset.appendChild(row);
        rubricInputs.push(box);
      }
      widget.insertBefore(fieldset, controls);
      rubricInputs.forEach(function (box, index) {
        box.addEventListener("change", function () {
          state.criteria = [];
          for (var i = 0; i < rubricInputs.length; i++) state.criteria.push(rubricInputs[i].checked);
          var count = criteriaChecked();
          state.verdict = count === rubricInputs.length ? "completo" : count + " de " + rubricInputs.length + " critérios";
          renderVerdict();
          save(true);
        });
        if (state.criteria[index] === true) box.checked = true;
      });
    }

    // `open` lives on the disclosure; `data-revealed` mirrors it on the widget so a
    // stylesheet never has to reach across the wrapper to know the state.
    details.addEventListener("toggle", function () {
      state.revealed = details.open === true;
      widget.setAttribute("data-revealed", state.revealed ? "true" : "false");
      if (hydrating) return;
      if (suppressToggleSave) {
        suppressToggleSave = false;
        return;
      }
      save(true);
    });

    // Space toggles a <summary> natively; Enter does not in current Chrome, and the
    // accessibility contract asks for both, so Enter is wired here and nothing else is.
    summary.addEventListener("keydown", function (event) {
      if (event.key !== "Enter" && event.key !== "Spacebar") return;
      if (event.key === "Spacebar") return;
      event.preventDefault();
      details.open = !details.open;
    });

    widget.addEventListener("keydown", function (event) {
      if (event.key !== "Escape" || !details.open) return;
      event.preventDefault();
      details.open = false;
      summary.focus();
    });

    // `persist` is false only for the page-wide reset, which already wiped every key.
    function resetWidget(persist) {
      if (saveTimer) {
        clearTimeout(saveTimer);
        saveTimer = null;
      }
      if (persist) deleteCheckState(spec.id);
      state = { v: 1, attempt: "", revealed: false, criteria: [], verdict: "", ts: 0 };
      if (details.open) {
        suppressToggleSave = true;
        details.open = false;
      }
      widget.setAttribute("data-revealed", "false");
      if (input) input.value = "";
      for (var i = 0; i < rubricInputs.length; i++) rubricInputs[i].checked = false;
      renderVerdict();
    }

    clearBtn.addEventListener("click", function () {
      resetWidget(true);
      summary.focus();
    });

    if (input) input.value = state.attempt || "";
    if (state.revealed) details.open = true;
    widget.setAttribute("data-revealed", details.open ? "true" : "false");
    renderVerdict();
    hydrating = false;

    // A printed chapter carries its solutions: the answer opens for the print job and the
    // reader's own state is neither written nor changed.
    var printOpened = false;
    window.addEventListener("beforeprint", function () {
      if (details.open) return;
      printOpened = true;
      suppressToggleSave = true;
      details.open = true;
    });
    window.addEventListener("afterprint", function () {
      if (!printOpened) return;
      printOpened = false;
      suppressToggleSave = true;
      details.open = false;
    });

    codeEl.setAttribute("data-stoch-check", "hydrated");
    if (item) {
      item.appendChild(widget);
      if (pre.parentNode) pre.parentNode.removeChild(pre);
    } else {
      pre.parentNode.replaceChild(widget, pre);
    }
    if (heading) registerCheckReset(heading);
    checkWidgets.push(function () {
      resetWidget(false);
    });
  }

  function setupExerciseChecks(root) {
    var blocks = root.querySelectorAll("pre > code.language-check");
    if (!blocks.length) return;
    checkWidgets = [];
    checkResetRegistered = false;
    for (var i = 0; i < blocks.length; i++) {
      try {
        hydrateExerciseCheck(root, blocks[i]);
      } catch (e) {
        /* a block that cannot be parsed stays an authored <pre>; never throw out of the loop. */
      }
    }
  }

  var domPrepared = false;
  var resolveDomPrepared = null;
  var domPreparedPromise =
    typeof Promise === "function"
      ? new Promise(function (resolve) {
          resolveDomPrepared = resolve;
        })
      : null;

  function findHtmlTagEnd(html, start) {
    var quote = "";
    for (var i = start + 1; i < html.length; i++) {
      var ch = html.charAt(i);
      if (quote) {
        if (ch === quote) quote = "";
      } else if (ch === '"' || ch === "'") {
        quote = ch;
      } else if (ch === ">") {
        return i;
      }
    }
    return -1;
  }

  function parseHtmlTagHead(html, lt) {
    var n = html.length;
    var p = lt + 1;
    var isClose = false;
    if (p < n && html.charAt(p) === "/") {
      isClose = true;
      p += 1;
    }
    if (p >= n) return null;
    var c0 = html.charCodeAt(p);
    if (!((c0 >= 65 && c0 <= 90) || (c0 >= 97 && c0 <= 122))) return null;
    var nameStart = p;
    p += 1;
    while (p < n) {
      var ch = html.charCodeAt(p);
      if (
        (ch >= 65 && ch <= 90) ||
        (ch >= 97 && ch <= 122) ||
        (ch >= 48 && ch <= 57) ||
        ch === 45 ||
        ch === 95 ||
        ch === 58
      ) {
        p += 1;
      } else {
        break;
      }
    }
    if (p >= n) return null;
    var next = html.charAt(p);
    if (next !== " " && next !== "\t" && next !== "\n" && next !== "\r" && next !== "\f" && next !== "/" && next !== ">") {
      return null;
    }
    return {
      isClose: isClose,
      tagName: html.slice(nameStart, p).toLowerCase(),
      afterName: p
    };
  }

  function isSelfClosingHtmlTag(html, lt, tagEnd) {
    var j = tagEnd - 1;
    while (j > lt) {
      var ch = html.charAt(j);
      if (ch === " " || ch === "\t" || ch === "\n" || ch === "\r" || ch === "\f") {
        j -= 1;
      } else {
        return ch === "/";
      }
    }
    return false;
  }

  function maskProtectedSubtrees(html, codeSlots) {
    var out = [];
    var cursor = 0;
    var i = 0;
    var n = html.length;
    var lastGt = html.lastIndexOf(">");
    var activeTag = "";
    var depth = 0;
    var blockStart = 0;
    var missCount = 0;

    while (i < n) {
      var lt = html.indexOf("<", i);
      if (lt === -1 || lt > lastGt) break;

      if (html.slice(lt, lt + 4) === "<!--") {
        var commentEnd = html.indexOf("-->", lt + 4);
        if (commentEnd === -1) break;
        i = commentEnd + 3;
        continue;
      }

      var head = parseHtmlTagHead(html, lt);
      if (!head) {
        i = lt + 1;
        continue;
      }

      var tagEnd = findHtmlTagEnd(html, lt);
      if (tagEnd === -1) {
        missCount += 1;
        if (missCount > 16) break;
        i = lt + 1;
        continue;
      }

      var isSelfClosing = !head.isClose && isSelfClosingHtmlTag(html, lt, tagEnd);

      if (depth === 0) {
        if (!head.isClose && (head.tagName === "code" || head.tagName === "pre" || head.tagName === "svg")) {
          if (lt > cursor) out.push(html.slice(cursor, lt));
          if (isSelfClosing) {
            codeSlots.push(html.slice(lt, tagEnd + 1));
            out.push("\x00CODE_SLOT_" + (codeSlots.length - 1) + "\x00");
            cursor = tagEnd + 1;
          } else {
            activeTag = head.tagName;
            depth = 1;
            blockStart = lt;
          }
        }
      } else if (head.tagName === activeTag) {
        if (head.isClose) {
          depth -= 1;
          if (depth === 0) {
            codeSlots.push(html.slice(blockStart, tagEnd + 1));
            out.push("\x00CODE_SLOT_" + (codeSlots.length - 1) + "\x00");
            cursor = tagEnd + 1;
            activeTag = "";
          }
        } else if (!isSelfClosing) {
          depth += 1;
        }
      }

      i = tagEnd + 1;
    }

    if (depth > 0) {
      out.push(html.slice(blockStart));
    } else if (cursor < n) {
      out.push(html.slice(cursor));
    }
    return out.join("");
  }

  function maskNonEmTagsAndComments(html, codeSlots) {
    var out = [];
    var cursor = 0;
    var i = 0;
    var n = html.length;
    var lastGt = html.lastIndexOf(">");
    var missCount = 0;

    while (i < n) {
      var lt = html.indexOf("<", i);
      if (lt === -1 || lt > lastGt) break;

      if (html.slice(lt, lt + 4) === "<!--") {
        var commentEnd = html.indexOf("-->", lt + 4);
        if (commentEnd === -1) break;
        if (lt > cursor) out.push(html.slice(cursor, lt));
        codeSlots.push(html.slice(lt, commentEnd + 3));
        out.push("\x00CODE_SLOT_" + (codeSlots.length - 1) + "\x00");
        cursor = commentEnd + 3;
        i = commentEnd + 3;
        continue;
      }

      var head = parseHtmlTagHead(html, lt);
      if (!head) {
        i = lt + 1;
        continue;
      }

      var tagEnd = findHtmlTagEnd(html, lt);
      if (tagEnd === -1) {
        missCount += 1;
        if (missCount > 16) break;
        i = lt + 1;
        continue;
      }

      var keepUnmasked =
        (head.tagName === "em" &&
          html.slice(head.afterName, tagEnd).trim() === "") ||
        (head.tagName === "mark" &&
          html.slice(lt, tagEnd + 1).indexOf("$") === -1);

      if (!keepUnmasked) {
        if (lt > cursor) out.push(html.slice(cursor, lt));
        codeSlots.push(html.slice(lt, tagEnd + 1));
        out.push("\x00CODE_SLOT_" + (codeSlots.length - 1) + "\x00");
        cursor = tagEnd + 1;
      }

      i = tagEnd + 1;
    }

    if (cursor < n) {
      out.push(html.slice(cursor));
    }
    return out.join("");
  }

  function restoreEmphasisInMath(container, selector) {
    if (!container) return;
    var mathContainers = container.querySelectorAll(selector);
    for (var mc = 0; mc < mathContainers.length; mc++) {
      var el = mathContainers[mc];
      var html = el.innerHTML;
      if (html.indexOf("$") === -1) continue;
      var lowerHtml = html.toLowerCase();
      if (lowerHtml.indexOf("<em>") === -1 && lowerHtml.indexOf("<mark") === -1) continue;
      var codeSlots = [];
      var maskedHtml = maskProtectedSubtrees(html, codeSlots);
      maskedHtml = maskNonEmTagsAndComments(maskedHtml, codeSlots);
      var fixedHtml = maskedHtml.replace(MATH_SEGMENT_RE, function (m, seg) {
        if (!seg) return m;
        return seg
          .replace(/<\/?em>/gi, "_")
          .replace(/<\/?mark(?:\s+(?:"[^"]*"|'[^']*'|[^>"'])*)?\s*>/gi, "");
      });
      if (fixedHtml !== maskedHtml) {
        fixedHtml = fixedHtml.replace(/\x00CODE_SLOT_(\d+)\x00/g, function (slotMatch, idx) {
          var slotIndex = parseInt(idx, 10);
          return slotIndex >= 0 && slotIndex < codeSlots.length ? codeSlots[slotIndex] : slotMatch;
        });
        el.innerHTML = fixedHtml;
      }
    }
  }

  function normalizeMathTextNodes(container) {
    if (!container) return;
    var walker = document.createTreeWalker(container, NodeFilter.SHOW_TEXT, {
      acceptNode: function (node) {
        var parent = node.parentElement;
        if (!parent) return NodeFilter.FILTER_REJECT;
        if (parent.closest && parent.closest("code, pre, script, style, svg, mjx-container")) {
          return NodeFilter.FILTER_REJECT;
        }
        return node.nodeValue && node.nodeValue.indexOf("$") !== -1
          ? NodeFilter.FILTER_ACCEPT
          : NodeFilter.FILTER_SKIP;
      }
    });

    var nodes = [];
    while (walker.nextNode()) {
      nodes.push(walker.currentNode);
    }
    for (var i = 0; i < nodes.length; i++) {
      nodes[i].nodeValue = normalizeMathText(nodes[i].nodeValue);
    }
  }

  function prepareDocumentForMathAndTables() {
    if (domPrepared) return;
    domPrepared = true;
    try {
      document.documentElement.classList.add("stoch-help-ready");
      injectSkipLink();
      ensureA11yAnnouncer();
      injectPdfDownloadButton();
      initThemeLabels();
      injectReadingStudio();
      injectLanguageSwitcher();

      var root = document.querySelector("main") || document.body;
      if (!root) {
        injectHelpButton();
        injectMoreMenu();
        return;
      }

      rewriteRepositoryLinks(root);

      restoreEmphasisInMath(root, "p, li, td, th, h1, h2, h3, h4, h5, h6, figcaption");
      normalizeMathTextNodes(root);

      injectOutlineMenu(document.querySelector("main") || root);
      injectHelpButton();
      injectMoreMenu();
      setupBarTitle();
      initPwaController();

      var sidebar = document.getElementById("mdbook-sidebar");
      if (sidebar && sidebar !== root && !root.contains(sidebar)) {
        restoreEmphasisInMath(
          sidebar,
          "li.part-title, a.header-in-summary, li.chapter-item > .chapter-link-wrapper > a"
        );
        normalizeMathTextNodes(sidebar);
      }

      // The self-checks are hydrated after the two passes above: the math repair rewrites the
      // innerHTML of an exercise item that mixes `$…$` with <em>, which would rebuild the
      // widget and drop every listener. Hydrating last keeps the nodes we wire up.
      setupExerciseChecks(root);

      enhanceResponsiveTables(root);
      enhanceScrollablePreBlocks(root);
      injectCircuitMinimap(root);
      enhancePedagogicalCallouts(root);

      var svgImgs = root.querySelectorAll('p > img[src*="figures/"][src$=".svg"]');
      for (var k = 0; k < svgImgs.length; k++) {
        (function (img) {
          var parentP = img.parentElement;
          if (!parentP || parentP.children.length !== 1) return;
          var altText = (img.getAttribute("alt") || "").trim();
          var srcAttr = img.getAttribute("src") || "";
          var fig = document.createElement("figure");
          fig.className = "stoch-figure";
          parentP.parentNode.replaceChild(fig, parentP);
          fig.appendChild(img);
          if (altText) {
            var cap = document.createElement("figcaption");
            var strong = document.createElement("strong");
            strong.textContent = normalizeMathText(altText);
            cap.appendChild(strong);
            fig.appendChild(cap);
          }
          if (typeof window.fetch === "function" && typeof window.DOMParser === "function" && srcAttr) {
            window
              .fetch(srcAttr)
              .then(function (resp) {
                return resp.ok ? resp.text() : Promise.reject();
              })
              .then(function (svgMarkup) {
                var doc = new window.DOMParser().parseFromString(svgMarkup, "image/svg+xml");
                var svgEl = doc && doc.documentElement;
                if (svgEl && svgEl.tagName && svgEl.tagName.toLowerCase() === "svg" && img.parentNode === fig) {
                  var imported = document.importNode(svgEl, true);
                  if (altText && !imported.getAttribute("aria-label")) {
                    imported.setAttribute("aria-label", altText);
                  }
                  fig.replaceChild(imported, img);
                }
              })
              .catch(function () {});
          }
        })(svgImgs[k]);
      }

      setupMermaidDiagrams(root);
      setupSvgZoomModals(root);
      setupEmblemSettle(root);
      initEpigraphCarousels(root);
      dismissPageLoader();
    } finally {
      if (resolveDomPrepared) resolveDomPrepared();
    }
  }

  var CIRCUIT_SITES = {
    T1: { label: "T1 Framing", crossing: "P₃→P₂", axis: "epi", color: "var(--plane-e)" },
    T2: { label: "T2 Severity", crossing: "P₂→P₁", axis: "epi", color: "var(--plane-e)" },
    T3: { label: "T3 Archive", crossing: "P₁→P₂", axis: "epi", color: "var(--plane-e)" },
    T4: { label: "T4 Formalization", crossing: "P₂→P₃", axis: "vital", color: "var(--plane-v)" },
    T5: { label: "T5 Temporal", crossing: "P₁→P₃", axis: "vital", color: "var(--plane-v)" },
    T6: { label: "T6 Performative", crossing: "P₃→P₁", axis: "gov", color: "var(--plane-g)" },
    T7: { label: "T7 Liability", crossing: "Closure", axis: "gov", color: "var(--plane-g)" }
  };

  function svgEl(tag, attrs, text) {
    var el = document.createElementNS("http://www.w3.org/2000/svg", tag);
    if (attrs) {
      for (var k in attrs) {
        if (Object.prototype.hasOwnProperty.call(attrs, k) && attrs[k] !== null && attrs[k] !== undefined) {
          el.setAttribute(k, String(attrs[k]));
        }
      }
    }
    if (text !== undefined && text !== null) el.textContent = String(text);
    return el;
  }

  function buildCircuitMiniSvg(activeSet, primarySite) {
    var svg = svgEl("svg", {
      viewBox: "0 0 240 164",
      width: "240",
      height: "164",
      fill: "none",
      role: "img",
      "aria-label": t("minimapAria")
    });
    var defs = svgEl("defs");
    var marker = svgEl("marker", {
      id: "stoch-mm-arr",
      viewBox: "0 0 8 8",
      refX: "6.5",
      refY: "4",
      markerWidth: "4.5",
      markerHeight: "4.5",
      orient: "auto"
    });
    marker.appendChild(svgEl("path", { d: "M 1 1.2 L 7 4 L 1 6.8 z", fill: "currentColor" }));
    defs.appendChild(marker);
    svg.appendChild(defs);

    var edges = [
      { id: "T3", d: "M 54 122 Q 70 68 106 34", lx: 66, ly: 66, dashed: false },
      { id: "T2", d: "M 114 40 Q 86 80 62 126", lx: 92, ly: 88, dashed: true },
      { id: "T4", d: "M 134 34 Q 170 68 186 122", lx: 174, ly: 66, dashed: false },
      { id: "T1", d: "M 178 126 Q 154 80 126 40", lx: 148, ly: 88, dashed: true },
      { id: "T6", d: "M 178 140 Q 120 156 62 140", lx: 120, ly: 155, dashed: false },
      { id: "T5", d: "M 64 132 Q 120 120 176 132", lx: 120, ly: 118, dashed: true }
    ];

    for (var i = 0; i < edges.length; i++) {
      var e = edges[i];
      var isOn = !!activeSet[e.id];
      var isPrim = primarySite === e.id;
      var meta = CIRCUIT_SITES[e.id];
      var strokeColor = isOn ? meta.color : "var(--muted)";
      var pathAttrs = {
        d: e.d,
        stroke: strokeColor,
        "stroke-width": isPrim ? "2.4" : isOn ? "1.9" : "1.0",
        "stroke-opacity": isOn ? "0.95" : "0.24",
        "marker-end": "url(#stoch-mm-arr)",
        style: "color:" + strokeColor
      };
      if (e.dashed) pathAttrs["stroke-dasharray"] = "3.5 2.2";
      svg.appendChild(svgEl("path", pathAttrs));

      var pill = svgEl("g", { opacity: isOn ? "1" : "0.38" });
      pill.appendChild(
        svgEl("rect", {
          x: e.lx - 11,
          y: e.ly - 8,
          width: 22,
          height: 15,
          rx: 2,
          fill: isOn ? "var(--surface)" : "var(--canvas)",
          stroke: isOn ? meta.color : "var(--border)",
          "stroke-width": isPrim ? "1.6" : "1"
        })
      );
      pill.appendChild(
        svgEl(
          "text",
          {
            x: e.lx,
            y: e.ly + 3,
            "text-anchor": "middle",
            fill: isOn ? meta.color : "var(--muted)",
            "font-family": "var(--mono-font)",
            "font-size": "8.5",
            "font-weight": isOn ? "700" : "600"
          },
          e.id + (isPrim ? "*" : "")
        )
      );
      svg.appendChild(pill);
    }

    var t7On = !!activeSet.T7;
    var t7Prim = primarySite === "T7";
    var spokes = [
      [120, 42, 120, 82],
      [58, 128, 108, 100],
      [182, 128, 132, 100]
    ];
    for (var s = 0; s < spokes.length; s++) {
      svg.appendChild(
        svgEl("line", {
          x1: spokes[s][0],
          y1: spokes[s][1],
          x2: spokes[s][2],
          y2: spokes[s][3],
          stroke: t7On ? "var(--plane-g)" : "var(--muted)",
          "stroke-width": t7On ? "1.3" : "0.9",
          "stroke-opacity": t7On ? "0.8" : "0.2"
        })
      );
    }
    svg.appendChild(
      svgEl("circle", {
        cx: 120,
        cy: 95,
        r: t7On ? 13 : 10,
        fill: "var(--surface)",
        stroke: t7On ? "var(--plane-g)" : "var(--border)",
        "stroke-width": t7Prim ? "2.1" : t7On ? "1.6" : "1"
      })
    );
    svg.appendChild(
      svgEl(
        "text",
        {
          x: 120,
          y: 98.5,
          "text-anchor": "middle",
          fill: t7On ? "var(--plane-g)" : "var(--muted)",
          "font-family": "var(--mono-font)",
          "font-size": "9",
          "font-weight": t7On ? "700" : "600"
        },
        "T7" + (t7Prim ? "*" : "")
      )
    );

    var planes = [
      { cx: 120, cy: 26, label: "P₂ Archive", color: "var(--plane-e)", ty: 11 },
      { cx: 46, cy: 134, label: "P₁ World", color: "var(--plane-v)", ty: 154 },
      { cx: 194, cy: 134, label: "P₃ Inst.", color: "var(--plane-g)", ty: 154 }
    ];
    for (var p = 0; p < planes.length; p++) {
      var pl = planes[p];
      svg.appendChild(
        svgEl("circle", {
          cx: pl.cx,
          cy: pl.cy,
          r: 6.5,
          fill: "var(--surface)",
          stroke: pl.color,
          "stroke-width": "2"
        })
      );
      svg.appendChild(svgEl("circle", { cx: pl.cx, cy: pl.cy, r: 2.4, fill: pl.color }));
      svg.appendChild(
        svgEl(
          "text",
          {
            x: pl.cx,
            y: pl.ty,
            "text-anchor": "middle",
            fill: pl.color,
            "font-family": "var(--mono-font)",
            "font-size": "8.5",
            "font-weight": "700"
          },
          pl.label
        )
      );
    }
    return svg;
  }

  function injectCircuitMinimap(root) {
    if (!root || root.querySelector(".stoch-circuit-minimap")) return;
    var masthead = root.querySelector("figure.stoch-logo-figure");
    if (!masthead) return;
    var svg = masthead.querySelector("svg");
    if (!svg) return;

    var aria = svg.getAttribute("aria-label") || "";
    var visibleText = (svg.textContent || "").replace(/\s+/g, " ");
    var combinedMeta = aria + " " + visibleText;
    var pageFile = getCurrentPageFile();
    var chFileMatch = pageFile.match(/^(\d{2})-/);
    var chNum = chFileMatch ? parseInt(chFileMatch[1], 10) : NaN;

    var mode = null;
    var orderCode = "";
    var chapterCode = "";
    var primarySite = "";
    var activeList = [];
    var sig = null;

    if (!isNaN(chNum) && chNum >= 51 && chNum <= 85) {
      mode = "part-v";
      var orderIdx = chNum - 50;
      orderCode = "L" + (orderIdx < 10 ? "0" + orderIdx : String(orderIdx));
      chapterCode = "CH" + String(chNum);
      var pm5 = combinedMeta.match(/(T[1-7])\*/i);
      if (pm5) primarySite = pm5[1].toUpperCase();
      var gm5 = combinedMeta.match(/\{([^}]+)\}/);
      if (gm5) activeList = gm5[1].match(/T[1-7]/g) || [];
      if (!activeList.length) {
        var bqs = root.querySelectorAll("blockquote");
        for (var b = 0; b < bqs.length; b++) {
          var bqM = (bqs[b].textContent || "").match(/\{(T[1-7][^}]*)\}/);
          if (bqM) {
            activeList = bqM[1].match(/T[1-7]/g) || [];
            if (!primarySite && activeList.length) primarySite = activeList[0];
            break;
          }
        }
      }
      if (!primarySite && activeList.length) primarySite = activeList[0];
    } else if (!isNaN(chNum) && chNum >= 86 && chNum <= 92) {
      mode = "part-vi";
      chapterCode = "CH" + String(chNum);
      primarySite = "T" + String(chNum - 85);
      activeList = [primarySite];
    }

    if (!activeList.length) {
      var partVM = aria.match(/Order\s+(L\d{2})\s+\(CH(\d{2})\s+·\s+(T[1-7])\*\s+·\s+\{([^}]+)\}\)/i) ||
        visibleText.match(/ORDER\s+(L\d{2}).*?CH(\d{2})\s+·\s+(T[1-7])\*\s+·\s+\{([^}]+)\}/i);
      if (partVM) {
        mode = "part-v";
        orderCode = partVM[1].toUpperCase();
        chapterCode = "CH" + partVM[2];
        primarySite = partVM[3].toUpperCase();
        activeList = partVM[4].match(/T[1-7]/g) || [];
      } else {
        var partVIM = aria.match(/CH(8[6-9]|9[0-2])\s+·\s+(T[1-7])\b/i) ||
          visibleText.match(/CH(8[6-9]|9[0-2])\s+·\s+(T[1-7])\b/i);
        if (partVIM) {
          mode = "part-vi";
          chapterCode = "CH" + partVIM[1];
          primarySite = partVIM[2].toUpperCase();
          activeList = [primarySite];
        }
      }
    }

    if (mode === "part-v" && activeList.length) {
      var counts = { epi: 0, vital: 0, gov: 0 };
      for (var i = 0; i < activeList.length; i++) {
        var meta = CIRCUIT_SITES[activeList[i]];
        if (meta) counts[meta.axis] += 1;
      }
      sig = [counts.epi, counts.vital, counts.gov];
    }

    if (!mode || !activeList.length) return;

    var activeSet = {};
    for (var a = 0; a < activeList.length; a++) {
      activeSet[activeList[a]] = true;
    }

    var aside = makeEl("aside", "stoch-circuit-minimap", {
      role: "region",
      "aria-label": t("minimapAria"),
      "data-minimap-mode": mode
    });

    var diagramBox = makeEl("div", "stoch-circuit-minimap-diagram");
    diagramBox.appendChild(buildCircuitMiniSvg(activeSet, primarySite));
    aside.appendChild(diagramBox);

    var infoBox = makeEl("div", "stoch-circuit-minimap-meta");
    var kickerText = mode === "part-v"
      ? t("minimapKickerV", orderCode + " · " + chapterCode)
      : t("minimapKickerVI", chapterCode + " · " + primarySite);
    infoBox.appendChild(makeEl("p", "stoch-circuit-minimap-kicker", null, kickerText));

    var guardRow = makeEl("div", "stoch-circuit-minimap-guards");
    guardRow.appendChild(makeEl("span", "stoch-circuit-minimap-label", null, t("minimapActiveGuards")));
    for (var g = 0; g < activeList.length; g++) {
      var siteId = activeList[g];
      var sMeta = CIRCUIT_SITES[siteId];
      if (!sMeta) continue;
      var chip = makeEl(
        "span",
        "stoch-mm-chip stoch-mm-chip--" + sMeta.axis + (siteId === primarySite ? " is-primary" : ""),
        null,
        sMeta.label + " (" + sMeta.crossing + ")"
      );
      guardRow.appendChild(chip);
    }
    infoBox.appendChild(guardRow);

    if (mode === "part-v" && sig) {
      var sigRow = makeEl("div", "stoch-circuit-minimap-sig");
      sigRow.appendChild(makeEl("span", "stoch-circuit-minimap-label", null, t("minimapSignature")));
      sigRow.appendChild(makeEl("code", "stoch-mm-sig-code", null, "(" + sig[0] + ", " + sig[1] + ", " + sig[2] + ")"));
      var expMsgs = [];
      if (sig[0] === 0) expMsgs.push(t("minimapExpE"));
      if (sig[1] === 0) expMsgs.push(t("minimapExpV"));
      if (sig[2] === 0) expMsgs.push(t("minimapExpG"));
      if (!expMsgs.length) expMsgs.push(t("minimapKeystone"));
      for (var m = 0; m < expMsgs.length; m++) {
        var expCls = sig[0] === 0 || sig[1] === 0 || sig[2] === 0
          ? "stoch-mm-exposure is-exposed"
          : "stoch-mm-exposure is-keystone";
        sigRow.appendChild(makeEl("span", expCls, null, expMsgs[m]));
      }
      infoBox.appendChild(sigRow);
    } else if (mode === "part-vi") {
      infoBox.appendChild(makeEl("p", "stoch-mm-exposure is-laminar", null, t("minimapLaminar")));
    }

    aside.appendChild(infoBox);
    masthead.insertAdjacentElement("afterend", aside);
  }

  function enhancePedagogicalCallouts(root) {
    if (!root) return;
    var boundaryRe = /^(?:Where the model breaks in practice|Domain(?: failure)? boundary|Onde o modelo quebra na prática|Dónde se rompe el modelo en la práctica|Où le modèle échoue en pratique|Dove il modello si spezza nella pratica|Wo das Modell in der Praxis bricht|Waar die model in die praktyk breek|أين ينكسر النموذج عمليًا|模型在实践中失效之处|व्यावहारिक रूप से मॉडल कहाँ टूटता है|Где модель ломается на практике|実践においてモデルが破綻する境界)/i;
    var praxisRe = /^(?:Practice audit|Auditoria de prática|Auditoría de práctica|Audit de pratique|Audit di pratica|Praxisaudit|Praktykoudit|تدقيق الممارسة|实践审计|व्यावहारिक ऑडिट|Аудит практики|実践監査)/i;
    var quotes = root.querySelectorAll("blockquote");
    for (var i = 0; i < quotes.length; i++) {
      var bq = quotes[i];
      if (bq.classList.contains("stoch-callout")) continue;
      var raw = (bq.textContent || "").trim();
      if (/^Layer\s+\d+\s+of\s+Part\s+V\b/i.test(raw) || /\{T[1-7][A-Za-z]*\s*,/.test(raw)) continue;
      var firstStrong = bq.querySelector("p:first-child > strong:first-child");
      if (!firstStrong) continue;
      var lead = (firstStrong.textContent || "").trim();
      if (boundaryRe.test(lead)) {
        bq.classList.add("stoch-callout", "stoch-callout--boundary");
      } else if (praxisRe.test(lead)) {
        bq.classList.add("stoch-callout", "stoch-callout--praxis");
      }
    }
  }

  function initEpigraphCarousels(root) {
    var carousels = root.querySelectorAll(".stoch-home-epigraph");
    if (!carousels.length) return;

    for (var c = 0; c < carousels.length; c++) {
      (function (carousel) {
        if (carousel.getAttribute("data-epigraph-ready") === "1") return;
        carousel.setAttribute("data-epigraph-ready", "1");

        var track = carousel.querySelector(".stoch-epigraph-track");
        var prevBtn = carousel.querySelector('[data-direction="previous"]');
        var nextBtn = carousel.querySelector('[data-direction="next"]');
        var markersNav = carousel.querySelector(".stoch-epigraph-markers");
        var statusEl = carousel.querySelector("[data-epigraph-status]");
        var counterEl = carousel.querySelector(".stoch-epigraph-counter");
        if (!track) return;

        var slides = [].slice.call(track.querySelectorAll(".stoch-epigraph-slide"));
        var n = slides.length;
        if (!n) return;

        var currentIdx = 0;
        var markers = [];

        function showSlide(index, announce) {
          currentIdx = ((index % n) + n) % n;
          for (var i = 0; i < n; i++) {
            var active = i === currentIdx;
            if (active) {
              slides[i].setAttribute("data-active", "true");
              slides[i].setAttribute("aria-hidden", "false");
            } else {
              slides[i].removeAttribute("data-active");
              slides[i].setAttribute("aria-hidden", "true");
            }
          }
          if (counterEl) {
            counterEl.textContent = currentIdx + 1 + " / " + n;
          }
          for (var k = 0; k < markers.length; k++) {
            if (k === currentIdx) {
              markers[k].setAttribute("aria-current", "true");
            } else {
              markers[k].removeAttribute("aria-current");
            }
          }
          if (announce && statusEl) {
            statusEl.textContent = currentIdx + 1 + " / " + n;
          }
        }

        if (markersNav) {
          markersNav.innerHTML = "";
          for (var i = 0; i < n; i++) {
            var btn = document.createElement("button");
            btn.type = "button";
            btn.className = "stoch-epigraph-marker";
            btn.setAttribute(
              "aria-label",
              slides[i].getAttribute("data-marker-name") || String(i + 1)
            );
            (function (idx) {
              btn.addEventListener("click", function () {
                showSlide(idx, true);
              });
            })(i);
            markersNav.appendChild(btn);
            markers.push(btn);
          }
        }

        if (prevBtn) {
          prevBtn.addEventListener("click", function () {
            showSlide(currentIdx - 1, true);
          });
        }
        if (nextBtn) {
          nextBtn.addEventListener("click", function () {
            showSlide(currentIdx + 1, true);
          });
        }

        track.addEventListener("keydown", function (event) {
          var isRtl = document.documentElement.dir === "rtl";
          if (event.key === "ArrowRight") {
            event.preventDefault();
            showSlide(currentIdx + (isRtl ? -1 : 1), true);
          } else if (event.key === "ArrowLeft") {
            event.preventDefault();
            showSlide(currentIdx + (isRtl ? 1 : -1), true);
          } else if (event.key === "Home") {
            event.preventDefault();
            showSlide(0, true);
          } else if (event.key === "End") {
            event.preventDefault();
            showSlide(n - 1, true);
          }
        });

        var touchStartX = null;
        var touchStartY = null;
        track.addEventListener(
          "touchstart",
          function (event) {
            if (event.touches && event.touches.length === 1) {
              touchStartX = event.touches[0].clientX;
              touchStartY = event.touches[0].clientY;
            } else {
              touchStartX = null;
              touchStartY = null;
            }
          },
          { passive: true }
        );
        track.addEventListener(
          "touchend",
          function (event) {
            if (touchStartX === null || !event.changedTouches || !event.changedTouches.length) return;
            var dx = event.changedTouches[0].clientX - touchStartX;
            var dy = event.changedTouches[0].clientY - touchStartY;
            touchStartX = null;
            touchStartY = null;
            if (Math.abs(dx) >= 40 && Math.abs(dx) > Math.abs(dy)) {
              var isRtl = document.documentElement.dir === "rtl";
              var forward = isRtl ? dx > 0 : dx < 0;
              showSlide(currentIdx + (forward ? 1 : -1), true);
            }
          },
          { passive: true }
        );

        showSlide(0, false);
      })(carousels[c]);
    }
  }

  /* Chapter emblem motion. Only the seal moves. Every chapter carries its mark as inline SVG,
     so the page can number its parts directly: the emblem's groups are walked in document
     order and each child gets an index, which the stylesheet turns into a stagger. The mark
     settles once when it enters the viewport and stops there — motion here is a calibration
     pass, not a loop. Data figures are left alone: an instrument's plate reports a
     measurement, and a report does not perform.

     `js-plates` is added only after the indices are written, before anything is hidden, so a
     script that dies earlier leaves the emblem fully drawn instead of blank. */
  function setupEmblemSettle(root) {
    var figures = root.querySelectorAll(".stoch-logo-figure");
    if (!figures.length) {
      return;
    }

    var emblems = [];
    for (var f = 0; f < figures.length; f++) {
      var svg = figures[f].querySelector("svg");
      if (!svg) continue;
      var n = 0;
      for (var g = 0; g < svg.children.length; g++) {
        var group = svg.children[g];
        if (group.tagName.toLowerCase() !== "g") continue;
        for (var k = 0; k < group.children.length; k++) {
          /* Capped so a dense emblem does not spend a second arriving; the cap is also what
             keeps the last label from landing well after the reader has started reading. */
          group.children[k].style.setProperty("--i", String(Math.min(n, 24)));
          n += 1;
        }
      }
      emblems.push(figures[f]);
    }

    if (!emblems.length) {
      return;
    }

    var settle = function (figure) {
      figure.classList.add("is-settled");
    };

    document.documentElement.classList.add("js-plates");

    if (typeof window.IntersectionObserver !== "function") {
      for (var r = 0; r < emblems.length; r++) settle(emblems[r]);
      return;
    }

    var observer = new window.IntersectionObserver(
      function (entries) {
        for (var e = 0; e < entries.length; e++) {
          if (!entries[e].isIntersecting) continue;
          settle(entries[e].target);
          observer.unobserve(entries[e].target);
        }
      },
      { rootMargin: "0px 0px -6% 0px", threshold: 0.05 }
    );

    for (var o = 0; o < emblems.length; o++) {
      observer.observe(emblems[o]);
    }

    /* An emblem that never intersects — a page opened at an anchor below it, a viewport the
       observer never reports, a tab kept hidden — must not stay invisible. */
    window.setTimeout(function () {
      for (var t = 0; t < emblems.length; t++) {
        settle(emblems[t]);
      }
    }, 1400);
  }

  function isDarkThemeActive() {
    var cl = document.documentElement.classList;
    for (var darkId in DARK_PALETTES) {
      if (Object.prototype.hasOwnProperty.call(DARK_PALETTES, darkId) && cl.contains(darkId)) {
        return true;
      }
    }
    for (var lightId in LIGHT_PALETTES) {
      if (Object.prototype.hasOwnProperty.call(LIGHT_PALETTES, lightId) && cl.contains(lightId)) {
        return false;
      }
    }
    return isDarkOS();
  }

  function getActivePaletteKey() {
    var cl = document.documentElement.classList;
    for (var darkId in DARK_PALETTES) {
      if (Object.prototype.hasOwnProperty.call(DARK_PALETTES, darkId) && cl.contains(darkId)) {
        return "dark:" + darkId + ":" + (document.documentElement.getAttribute("data-stoch-contrast") || "standard");
      }
    }
    for (var lightId in LIGHT_PALETTES) {
      if (Object.prototype.hasOwnProperty.call(LIGHT_PALETTES, lightId) && cl.contains(lightId)) {
        return "light:" + lightId + ":" + (document.documentElement.getAttribute("data-stoch-contrast") || "standard");
      }
    }
    return "auto:" + (isDarkOS() ? "dark" : "light") + ":" + (document.documentElement.getAttribute("data-stoch-contrast") || "standard");
  }

  function readCssToken(style, name, fallback) {
    if (!style) return fallback;
    var val = style.getPropertyValue(name);
    return val && val.trim() ? val.trim() : fallback;
  }

  function getMermaidConfig(dark) {
    var cs =
      typeof getComputedStyle === "function" && document.documentElement
        ? getComputedStyle(document.documentElement)
        : null;
    var canvas = readCssToken(cs, "--canvas", dark ? "#0f1626" : "#ffffff");
    var surface = readCssToken(cs, "--surface", dark ? "#162036" : "#f1f5f9");
    var elevated = readCssToken(cs, "--elevated", dark ? "#1e293b" : "#e2e8f0");
    var ink = readCssToken(cs, "--ink", dark ? "#e2e8f0" : "#0f172a");
    var muted = readCssToken(cs, "--muted", dark ? "#94a3b8" : "#475569");
    var border = readCssToken(cs, "--border", dark ? "#334155" : "#cbd5e1");
    var accent = readCssToken(cs, "--accent", dark ? "#38bdf8" : "#0284c7");
    var accent2 = readCssToken(cs, "--accent-2", dark ? "#a78bfa" : "#6d28d9");
    var planeE = readCssToken(cs, "--plane-e", accent);
    var planeV = readCssToken(cs, "--plane-v", dark ? "#34d399" : "#059669");
    var planeG = readCssToken(cs, "--plane-g", accent2);

    return {
      startOnLoad: false,
      securityLevel: "strict",
      theme: "base",
      fontFamily: '"Inter", "Open Sans", system-ui, -apple-system, "Segoe UI", Roboto, sans-serif',
      flowchart: {
        htmlLabels: false,
        curve: "basis",
        padding: 16,
        nodeSpacing: 36,
        rankSpacing: 46
      },
      state: {
        dividerMargin: 10,
        sizeUnit: 5,
        padding: 12
      },
      themeVariables: {
        darkMode: !!dark,
        background: canvas,
        primaryColor: surface,
        primaryTextColor: ink,
        primaryBorderColor: planeE,
        secondaryColor: elevated,
        secondaryTextColor: ink,
        secondaryBorderColor: planeV,
        tertiaryColor: canvas,
        tertiaryTextColor: ink,
        tertiaryBorderColor: planeG,
        lineColor: muted,
        textColor: ink,
        mainBkg: surface,
        nodeBorder: accent,
        clusterBkg: elevated,
        clusterBorder: border,
        titleColor: ink,
        edgeLabelBackground: surface,
        actorBkg: surface,
        actorBorder: accent,
        actorTextColor: ink,
        signalColor: ink,
        signalTextColor: ink,
        labelBoxBkgColor: surface,
        labelBoxBorderColor: border,
        noteBkgColor: elevated,
        noteBorderColor: accent2,
        noteTextColor: ink
      }
    };
  }

  var lastMermaidThemeKey = null;

  function renderMermaidDiagrams(force) {
    if (!window.mermaid) return;
    var themeKey = getActivePaletteKey();
    if (!force && lastMermaidThemeKey === themeKey) return;
    lastMermaidThemeKey = themeKey;
    var dark = isDarkThemeActive();

    window.mermaid.initialize(getMermaidConfig(dark));
    var containers = document.querySelectorAll(".mermaid[data-mermaid-src]");
    for (var i = 0; i < containers.length; i++) {
      var el = containers[i];
      el.removeAttribute("data-processed");
      el.textContent = el.getAttribute("data-mermaid-src");
    }
    if (containers.length > 0 && typeof window.mermaid.run === "function") {
      window.mermaid.run({ querySelector: ".mermaid" });
    }
  }

  function setupMermaidDiagrams(root) {
    var codeBlocks = root.querySelectorAll("pre > code.language-mermaid");
    if (!codeBlocks.length) return;

    for (var i = 0; i < codeBlocks.length; i++) {
      var code = codeBlocks[i];
      var pre = code.parentElement;
      if (!pre) continue;
      var src = (code.textContent || "").trim();
      var fig = document.createElement("figure");
      fig.className = "stoch-figure stoch-mermaid-figure";
      fig.setAttribute("role", "group");

      var prev = pre.previousElementSibling;
      while (prev && !/^H[1-6]$/.test(prev.tagName)) {
        prev = prev.previousElementSibling;
      }
      fig.setAttribute(
        "aria-label",
        prev ? prev.textContent.trim() + " — Diagram" : "Stochology Diagram"
      );

      var div = document.createElement("div");
      div.className = "mermaid";
      div.setAttribute("data-mermaid-src", src);
      div.textContent = src;
      fig.appendChild(div);
      pre.parentNode.replaceChild(fig, pre);
    }

    var mScript = document.createElement("script");
    mScript.src = "https://cdn.jsdelivr.net/npm/mermaid@11/dist/mermaid.min.js";
    mScript.async = true;
    mScript.onload = function () {
      renderMermaidDiagrams(true);
      if (typeof MutationObserver !== "undefined") {
        var obs = new MutationObserver(function () {
          renderMermaidDiagrams(false);
        });
        obs.observe(document.documentElement, {
          attributes: true,
          attributeFilter: ["class", "data-stoch-contrast"]
        });
      }
      if (window.matchMedia) {
        var mq = window.matchMedia("(prefers-color-scheme: dark)");
        var onSchemeChange = function () {
          renderMermaidDiagrams(false);
        };
        if (typeof mq.addEventListener === "function") mq.addEventListener("change", onSchemeChange);
        else if (typeof mq.addListener === "function") mq.addListener(onSchemeChange);
      }
    };
    document.head.appendChild(mScript);
  }

  var deferredInstallPrompt = null;
  var pwaState = { cachedPages: 0, caching: false, done: 0, total: 0, swReady: false };

  function isIosSafariNonStandalone() {
    if (typeof navigator === "undefined" || typeof window === "undefined") return false;
    var ua = navigator.userAgent || "";
    var isIos = /iPad|iPhone|iPod/.test(ua) || (navigator.platform === "MacIntel" && navigator.maxTouchPoints > 1);
    var isStandalone =
      (window.matchMedia && window.matchMedia("(display-mode: standalone)").matches) ||
      navigator.standalone === true;
    return isIos && !isStandalone && /Safari/.test(ua) && !/CriOS|FxiOS|EdgiOS/.test(ua);
  }

  function rewritePwaLinks() {
    if (typeof document === "undefined" || getCurrentLang() === "en") return;
    var siteRoot = getSiteRoot();
    var manifestLink = document.querySelector('link[rel="manifest"]');
    if (manifestLink) manifestLink.setAttribute("href", siteRoot + "manifest.webmanifest");
    var appleLink = document.querySelector('link[rel="apple-touch-icon"]');
    if (appleLink) appleLink.setAttribute("href", siteRoot + "icons/apple-touch-icon.png");
  }

  function getActiveSwTarget() {
    if (typeof navigator === "undefined" || !("serviceWorker" in navigator)) return Promise.resolve(null);
    if (navigator.serviceWorker.controller) return Promise.resolve(navigator.serviceWorker.controller);
    return navigator.serviceWorker.ready
      .then(function (reg) {
        return navigator.serviceWorker.controller || (reg && reg.active) || null;
      })
      .catch(function () { return null; });
  }

  function requestOfflineStatus() {
    getActiveSwTarget().then(function (sw) {
      if (sw) sw.postMessage({ type: "GET_OFFLINE_STATUS" });
    });
  }

  function refreshPwaStudioUI() {
    var statusEl = document.getElementById("stoch-pwa-status");
    var progressEl = document.getElementById("stoch-pwa-progress");
    var cacheBtn = document.getElementById("stoch-pwa-cache-btn");
    var installBtn = document.getElementById("stoch-pwa-install-btn");
    var online = typeof navigator === "undefined" || navigator.onLine !== false;

    if (statusEl) {
      if (pwaState.caching && pwaState.total > 0) {
        statusEl.textContent = t("pwaCachingProgress", pwaState.done + "/" + pwaState.total);
      } else {
        var netLabel = t(online ? "pwaOnline" : "pwaOffline");
        statusEl.textContent = netLabel + " · " + t("pwaCachedPages", pwaState.cachedPages);
      }
    }
    if (progressEl) {
      if (pwaState.caching && pwaState.total > 0) {
        var pct = Math.min(100, Math.round((pwaState.done / pwaState.total) * 100));
        progressEl.hidden = false;
        progressEl.style.display = "";
        progressEl.value = pct;
        progressEl.style.setProperty("--pwa-progress", pct + "%");
      } else {
        progressEl.hidden = true;
        progressEl.style.display = "none";
      }
    }
    if (cacheBtn) {
      cacheBtn.disabled = !online || pwaState.caching;
    }
    if (installBtn) {
      var showInstall = !!deferredInstallPrompt;
      installBtn.hidden = !showInstall;
      installBtn.style.display = showInstall ? "" : "none";
    }
  }

  function triggerPwaInstall() {
    if (!deferredInstallPrompt) return;
    var promptEvent = deferredInstallPrompt;
    deferredInstallPrompt = null;
    refreshPwaStudioUI();
    try {
      promptEvent.prompt();
      if (promptEvent.userChoice && typeof promptEvent.userChoice.then === "function") {
        promptEvent.userChoice.then(function () {
          refreshPwaStudioUI();
        }).catch(function () {});
      }
    } catch (e) {}
  }

  function collectBookUrlsForOffline() {
    var seen = {};
    var urls = [];
    function addUrl(raw) {
      if (!raw) return;
      try {
        var u = new URL(raw, window.location.href);
        if (u.origin !== window.location.origin) return;
        if (u.pathname.toLowerCase().endsWith(".pdf")) return;
        u.hash = "";
        if (!seen[u.href]) {
          seen[u.href] = true;
          urls.push(u.href);
        }
      } catch (e) {}
    }
    addUrl(window.location.href);
    var links = document.querySelectorAll("#mdbook-sidebar a[href]");
    for (var i = 0; i < links.length; i++) {
      addUrl(links[i].getAttribute("href"));
    }
    return urls;
  }

  function startOfflineBookCache() {
    if (pwaState.caching) return;
    var urls = collectBookUrlsForOffline();
    if (!urls.length) return;
    getActiveSwTarget().then(function (sw) {
      if (!sw) return;
      pwaState.caching = true;
      pwaState.done = 0;
      pwaState.total = urls.length;
      refreshPwaStudioUI();
      sw.postMessage({ type: "CACHE_URLS", urls: urls });
    });
  }

  function showPwaUpdateToast(waitingWorker) {
    if (!waitingWorker || typeof document === "undefined" || !document.body) return;
    var existing = document.querySelector(".stoch-pwa-toast");
    if (existing && existing.parentNode) existing.parentNode.removeChild(existing);

    var toast = makeEl("div", "stoch-pwa-toast", { role: "status", "aria-live": "polite" });
    toast.appendChild(makeEl("span", "stoch-pwa-toast-msg", null, t("pwaUpdateMsg")));
    var reloadBtn = makeEl("button", "stoch-pwa-toast-btn", { type: "button" }, t("pwaReload"));
    var dismissBtn = makeEl("button", "stoch-pwa-toast-dismiss", { type: "button", "aria-label": t("pwaDismiss") }, "✕");
    toast.appendChild(reloadBtn);
    toast.appendChild(dismissBtn);
    document.body.appendChild(toast);

    var reloading = false;
    reloadBtn.addEventListener("click", function () {
      if (reloading) return;
      reloading = true;
      navigator.serviceWorker.addEventListener("controllerchange", function () {
        window.location.reload();
      });
      waitingWorker.postMessage({ type: "SKIP_WAITING" });
    });
    dismissBtn.addEventListener("click", function () {
      if (toast.parentNode) toast.parentNode.removeChild(toast);
    });
  }

  function syncOfflinePill(announceChange) {
    if (typeof document === "undefined") return;
    var online = typeof navigator === "undefined" || navigator.onLine !== false;
    var pill = document.getElementById("stoch-pwa-offline-pill");
    if (!pill) {
      var bar = document.getElementById("mdbook-menu-bar");
      pill = makeEl("div", "stoch-pwa-offline-pill", { id: "stoch-pwa-offline-pill", role: "status" }, t("pwaOfflinePill"));
      if (bar && bar.parentNode) {
        bar.parentNode.insertBefore(pill, bar.nextSibling);
      } else if (document.body) {
        document.body.appendChild(pill);
      } else {
        return;
      }
    }
    pill.hidden = online;
    pill.style.display = online ? "none" : "";
    refreshPwaStudioUI();
    if (announceChange) {
      announceStatus(t(online ? "pwaOnline" : "pwaOfflinePill"));
    }
  }

  var pwaInitialized = false;
  function initPwaController() {
    if (pwaInitialized || typeof window === "undefined") return;
    pwaInitialized = true;
    rewritePwaLinks();
    syncOfflinePill(false);

    window.addEventListener("online", function () { syncOfflinePill(true); });
    window.addEventListener("offline", function () { syncOfflinePill(true); });

    window.addEventListener("beforeinstallprompt", function (event) {
      event.preventDefault();
      deferredInstallPrompt = event;
      refreshPwaStudioUI();
    });
    window.addEventListener("appinstalled", function () {
      deferredInstallPrompt = null;
      refreshPwaStudioUI();
      announceStatus(t("pwaInstallDone"));
    });

    if (
      !("serviceWorker" in navigator) ||
      !window.location ||
      (window.location.protocol !== "http:" && window.location.protocol !== "https:")
    ) {
      return;
    }

    navigator.serviceWorker.addEventListener("message", function (event) {
      var data = event.data;
      if (!data || typeof data.type !== "string") return;
      if (data.type === "OFFLINE_STATUS") {
        pwaState.cachedPages = data.cachedPages || 0;
        refreshPwaStudioUI();
      } else if (data.type === "CACHE_PROGRESS") {
        pwaState.caching = true;
        pwaState.done = data.done || 0;
        pwaState.total = data.total || pwaState.total;
        refreshPwaStudioUI();
      } else if (data.type === "CACHE_COMPLETE") {
        pwaState.caching = false;
        pwaState.cachedPages = data.cachedPages || pwaState.cachedPages;
        refreshPwaStudioUI();
        announceStatus(t("pwaSavedDone", pwaState.cachedPages));
      }
    });

    function registerSw() {
      var swScope = getSiteRoot() || "./";
      navigator.serviceWorker
        .register(swScope + "sw.js", { scope: swScope })
        .then(function (reg) {
          pwaState.swReady = true;
          if (reg.waiting && navigator.serviceWorker.controller) {
            showPwaUpdateToast(reg.waiting);
          }
          reg.addEventListener("updatefound", function () {
            var nw = reg.installing;
            if (!nw) return;
            nw.addEventListener("statechange", function () {
              if (nw.state === "installed" && navigator.serviceWorker.controller) {
                showPwaUpdateToast(nw);
              }
            });
          });
          requestOfflineStatus();
        })
        .catch(function () {});
    }

    if (document.readyState === "complete") {
      registerSw();
    } else {
      window.addEventListener("load", registerSw);
    }
  }

  // Paint with saved reading studio settings before controls are wired up.
  document.documentElement.classList.add("stoch-help-ready");
  applyReadingStudioState(readReadingStudioState());
  rewritePwaLinks();
  injectPdfDownloadButton();

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", prepareDocumentForMathAndTables);
  } else {
    prepareDocumentForMathAndTables();
  }

  // Safety fallback: dismiss loader under any condition within 1.2s so content is never blocked
  setTimeout(dismissPageLoader, 1200);
  if (typeof window !== "undefined") {
    window.addEventListener("load", dismissPageLoader);
  }

  window.MathJax = {
    tex: {
      inlineMath: [["$", "$"], ["\\(", "\\)"]],
      displayMath: [["$$", "$$"], ["\\[", "\\]"]],
      processEscapes: true
    },
    options: {
      skipHtmlTags: ["script", "noscript", "style", "textarea", "pre", "code", "svg"]
    },
    startup: {
      pageReady: function () {
        var readyPromise;
        if (domPreparedPromise) {
          readyPromise = domPreparedPromise.then(function () {
            return window.MathJax.startup.defaultPageReady();
          });
        } else {
          prepareDocumentForMathAndTables();
          readyPromise = window.MathJax.startup.defaultPageReady();
        }
        return readyPromise.then(function () {
          var root = document.querySelector("main") || document.body;
          if (root) enhanceResponsiveTables(root, true);
          refreshBarTitleText();
        });
      }
    }
  };

  // MathJax is vendored beside the theme, fonts included, so the algebra on the page does not
  // depend on a third party answering at read time. The CDN stays only as a fallback for a
  // partial deploy, where the theme directory was published without its payload.
  var s = document.createElement("script");
  s.src = getSiteRoot() + "mathjax/tex-chtml.js";
  s.async = true;
  s.onerror = function () {
    var fallback = document.createElement("script");
    fallback.src = "https://cdn.jsdelivr.net/npm/mathjax@3.2.2/es5/tex-chtml.js";
    fallback.async = true;
    document.head.appendChild(fallback);
  };
  document.head.appendChild(s);
})();
