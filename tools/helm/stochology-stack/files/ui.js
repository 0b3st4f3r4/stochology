(() => {
  const THEME_ICONS = {
    auto: '<svg viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.4" aria-hidden="true"><circle cx="8" cy="8" r="5.5"/><path d="M8 2.5a5.5 5.5 0 0 1 0 11V2.5z" fill="currentColor" stroke="none"/></svg>',
    light: '<svg viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.4" stroke-linecap="round" aria-hidden="true"><circle cx="8" cy="8" r="3.2"/><path d="M8 1.5v1.6M8 12.9v1.6M1.5 8h1.6M12.9 8h1.6M3.4 3.4l1.1 1.1M11.5 11.5l1.1 1.1M12.6 3.4l-1.1 1.1M4.5 11.5l-1.1 1.1"/></svg>',
    dark: '<svg viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.4" stroke-linejoin="round" aria-hidden="true"><path d="M13.2 10.2A5.5 5.5 0 0 1 5.8 2.8a5.5 5.5 0 1 0 7.4 7.4z"/></svg>'
  };
  const THEME_ORDER = ['auto', 'light', 'dark'];
  const ESC_MAP = { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' };
  const STORAGE_THEME = 'stochology-hub-theme';
  const STORAGE_LANG = 'stochology-hub-lang';
  const STORAGE_FOCUS = 'stochology-hub-focus';
  const STORAGE_SPECTRUM = 'stochology-spectrum';

  const SHELL_I18N = {
    'pt-BR': {
      themeLabel: 'Tema',
      themes: { auto: 'Auto', light: 'Claro', dark: 'Escuro' },
      focusLabel: 'Foco',
      focusTitle: 'Alternar Modo Foco [f]',
      langTitle: 'Alternar idioma (pt-BR / en)',
      cmdkBtn: 'Comandos',
      cmdkPlaceholder: 'Ir para serviço, camada do catálogo, painel ou ação…',
      cmdkEmpty: 'Nenhum comando encontrado.',
      cmdkFooter: '↑↓ navegar · Enter abrir · Esc fechar',
      cmdkCount: (n) => n + (n === 1 ? ' item' : ' itens'),
      copied: 'Copiado',
      copiedNotice: 'COPIADO: ',
      copyFailed: 'Falhou',
      copyFailedNotice: 'FALHA AO COPIAR — selecione manualmente',
      groups: {
        page: 'Nesta página',
        nav: 'Navegação & Camadas',
        stack: 'Ecossistema & Painéis',
        prefs: 'Preferências do Cockpit'
      },
      items: {
        hub: 'Central de Serviços (/)',
        catalog: 'Catálogo de Dados & SQL (/catalog)',
        layerGold: 'Camada Gold · Marts Leontief',
        layerSilver: 'Camada Silver · Ordens & Fontes',
        layerBronze: 'Camada Bronze · Extrações Brutas',
        layerGraph: 'Camada Graph · Cones G1 & J(7,3)',
        layerOps: 'Camada Ops · Agentes OpenClaw',
        layerReview: 'Camada Review · Blackboard',
        grafanaLake: 'Grafana · Lakehouse Overview',
        grafanaOps: 'Grafana · OpenClaw Ops',
        grafanaK3s: 'Grafana · k3s & Host',
        vmui: 'VictoriaMetrics · PromQL (vmui)',
        openclaw: 'OpenClaw · Control UI',
        book: 'Livro Stochology (stochology.org)',
        toggleFocus: 'Alternar Modo Foco [f]',
        cycleTheme: 'Alternar Tema (Auto / Claro / Escuro) [t]',
        toggleLang: 'Mudar idioma para English (en)'
      }
    },
    en: {
      themeLabel: 'Theme',
      themes: { auto: 'Auto', light: 'Light', dark: 'Dark' },
      focusLabel: 'Focus',
      focusTitle: 'Toggle Focus Mode [f]',
      langTitle: 'Switch language (pt-BR / en)',
      cmdkBtn: 'Commands',
      cmdkPlaceholder: 'Jump to service, catalog layer, dashboard, or action…',
      cmdkEmpty: 'No matching commands.',
      cmdkFooter: '↑↓ navigate · Enter open · Esc close',
      cmdkCount: (n) => n + (n === 1 ? ' item' : ' items'),
      copied: 'Copied',
      copiedNotice: 'COPIED: ',
      copyFailed: 'Failed',
      copyFailedNotice: 'COPY FAILED — copy manually',
      groups: {
        page: 'On This Page',
        nav: 'Navigation & Layers',
        stack: 'Ecosystem & Dashboards',
        prefs: 'Cockpit Preferences'
      },
      items: {
        hub: 'Services Hub (/)',
        catalog: 'Data Catalog & SQL (/catalog)',
        layerGold: 'Gold Layer · Leontief Marts',
        layerSilver: 'Silver Layer · Orders & Sources',
        layerBronze: 'Bronze Layer · Raw Extracts',
        layerGraph: 'Graph Layer · G1 Cones & J(7,3)',
        layerOps: 'Ops Layer · OpenClaw Agents',
        layerReview: 'Review Layer · Blackboard',
        grafanaLake: 'Grafana · Lakehouse Overview',
        grafanaOps: 'Grafana · OpenClaw Ops',
        grafanaK3s: 'Grafana · k3s & Host',
        vmui: 'VictoriaMetrics · PromQL (vmui)',
        openclaw: 'OpenClaw · Control UI',
        book: 'Stochology Book (stochology.org)',
        toggleFocus: 'Toggle Focus Mode [f]',
        cycleTheme: 'Cycle Theme (Auto / Light / Dark) [t]',
        toggleLang: 'Switch language to Português (pt-BR)'
      }
    }
  };

  const $ = (id) => document.getElementById(id);

  function esc(s) {
    return String(s ?? '').replace(/[&<>"']/g, (c) => ESC_MAP[c]);
  }

  async function fetchJson(url, opts) {
    const resp = await fetch(url, opts);
    const data = await resp.json();
    if (!resp.ok) {
      const err = new Error(data.error || JSON.stringify(data, null, 2));
      err.status = resp.status;
      throw err;
    }
    return data;
  }

  function renderTable(headers, rowsHtml, wrapStyle) {
    const style = wrapStyle ? ' style="' + esc(wrapStyle) + '"' : '';
    return '<div class="table-wrap"' + style + '><table><thead><tr>' +
      headers.map((h) => '<th>' + esc(h) + '</th>').join('') +
      '</tr></thead><tbody>' + rowsHtml + '</tbody></table></div>';
  }

  function readSavedLang() {
    try {
      const saved = localStorage.getItem(STORAGE_LANG);
      if (saved === 'en' || saved === 'pt-BR') return saved;
    } catch (_) {}
    return 'pt-BR';
  }

  let currentLang = readSavedLang();
  let langCallback = null;
  let extraPaletteProvider = null;

  function getLang() {
    return currentLang;
  }

  function str() {
    return SHELL_I18N[currentLang] || SHELL_I18N['pt-BR'];
  }

  function applySpectrum() {
    let spec = 'T5';
    try {
      const saved = localStorage.getItem(STORAGE_SPECTRUM);
      if (/^T[1-7]$/.test(saved || '')) spec = saved;
    } catch (_) {}
    document.documentElement.setAttribute('data-stoch-spectrum', spec);
  }

  function readSavedFocus() {
    try {
      return localStorage.getItem(STORAGE_FOCUS) === 'on';
    } catch (_) {}
    return false;
  }

  function applyFocusMode(on) {
    const active = Boolean(on);
    document.documentElement.setAttribute('data-stoch-focus', active ? 'on' : 'off');
    try { localStorage.setItem(STORAGE_FOCUS, active ? 'on' : 'off'); } catch (_) {}
    const btn = $('focusBtn');
    if (btn) {
      btn.setAttribute('aria-pressed', active ? 'true' : 'false');
      btn.textContent = str().focusLabel + (active ? ' · ON' : '');
      btn.title = str().focusTitle;
    }
  }

  function toggleFocus() {
    const on = document.documentElement.getAttribute('data-stoch-focus') !== 'on';
    applyFocusMode(on);
    return on;
  }

  function resolveTheme(mode) {
    if (mode === 'light' || mode === 'dark') return mode;
    const sysDark = window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches;
    return sysDark ? 'dark' : 'light';
  }

  function applyThemeMode(mode) {
    const m = (mode === 'light' || mode === 'dark') ? mode : 'auto';
    document.documentElement.setAttribute('data-theme', resolveTheme(m));
    document.documentElement.setAttribute('data-theme-mode', m);
    try {
      localStorage.setItem(STORAGE_THEME, m);
      localStorage.removeItem('stochology-hub-polarity');
    } catch (_) {}
    const dict = str();
    const lbl = dict.themes[m] || dict.themes.auto;
    const btn = $('themeBtn');
    if (btn) {
      btn.innerHTML = THEME_ICONS[m] || THEME_ICONS.auto;
      btn.setAttribute('aria-label', dict.themeLabel + ': ' + lbl);
      btn.title = dict.themeLabel + ': ' + lbl + ' [t]';
    }
    const menu = $('themeMenu');
    if (menu) menu.setAttribute('aria-label', dict.themeLabel);
    document.querySelectorAll('#themeMenu .theme-opt').forEach((opt) => {
      const choice = opt.dataset.themeChoice || 'auto';
      opt.setAttribute('aria-checked', choice === m ? 'true' : 'false');
      const span = opt.querySelector('span');
      if (span) span.textContent = dict.themes[choice] || choice;
    });
  }

  function openThemeMenu(open) {
    const btn = $('themeBtn');
    const menu = $('themeMenu');
    if (!btn || !menu) return;
    menu.hidden = !open;
    btn.setAttribute('aria-expanded', open ? 'true' : 'false');
  }

  function cycleThemeMode() {
    const cur = document.documentElement.getAttribute('data-theme-mode') || 'auto';
    const next = THEME_ORDER[(THEME_ORDER.indexOf(cur) + 1) % THEME_ORDER.length];
    applyThemeMode(next);
  }

  function readSavedTheme() {
    try {
      const saved = localStorage.getItem(STORAGE_THEME);
      if (saved === 'auto' || saved === 'light' || saved === 'dark') return saved;
      const legacy = localStorage.getItem('stochology-hub-polarity');
      if (legacy === 'dark' || legacy === 'light') return legacy;
    } catch (_) {}
    return 'auto';
  }

  function setLang(lang) {
    const next = lang === 'en' ? 'en' : 'pt-BR';
    currentLang = next;
    document.documentElement.lang = next;
    try { localStorage.setItem(STORAGE_LANG, next); } catch (_) {}
    refreshShellChrome();
    if (typeof langCallback === 'function') langCallback(next);
    window.dispatchEvent(new CustomEvent('stoch-lang-change', { detail: { lang: next } }));
  }

  function toggleLang() {
    setLang(currentLang === 'pt-BR' ? 'en' : 'pt-BR');
  }

  function announce(msg) {
    const notice = $('clipboardNotice') || $('stochLiveRegion');
    if (notice) notice.textContent = msg;
  }

  async function copyText(text, btn) {
    let ok = false;
    try {
      if (navigator.clipboard && window.isSecureContext && typeof navigator.clipboard.writeText === 'function') {
        await navigator.clipboard.writeText(String(text));
        ok = true;
      } else {
        const ta = document.createElement('textarea');
        ta.value = String(text);
        ta.setAttribute('readonly', '');
        ta.style.position = 'fixed';
        ta.style.opacity = '0';
        ta.style.left = '-9999px';
        document.body.appendChild(ta);
        ta.focus();
        ta.select();
        ok = Boolean(document.execCommand && document.execCommand('copy'));
        document.body.removeChild(ta);
      }
    } catch (_) {
      ok = false;
    }

    const dict = str();
    if (btn) {
      const prev = btn.dataset.prevLabel || btn.textContent;
      btn.dataset.prevLabel = prev;
      btn.textContent = ok ? dict.copied : dict.copyFailed;
      setTimeout(() => {
        btn.textContent = btn.dataset.prevLabel || prev;
      }, 1400);
    }
    announce(ok ? (dict.copiedNotice + text) : dict.copyFailedNotice);
    return ok;
  }

  // Apply immediately in <head> before paint
  document.documentElement.lang = currentLang;
  applySpectrum();
  applyThemeMode(readSavedTheme());
  applyFocusMode(readSavedFocus());

  // --- Command Palette (Cmd/Ctrl+K) ---
  let paletteMounted = false;
  let paletteItems = [];
  let paletteActiveIdx = 0;
  let palettePrevFocus = null;

  function buildPaletteCatalog() {
    const dict = str();
    const isMac = /Mac|iPhone|iPad/.test(navigator.platform || '');
    const items = [];
    if (typeof extraPaletteProvider === 'function') {
      (extraPaletteProvider(currentLang) || []).forEach((it) => {
        items.push({ group: dict.groups.page, ...it });
      });
    }
    const nav = [
      { label: dict.items.hub, meta: ':8088/', href: '/' },
      { label: dict.items.catalog, meta: ':8088/catalog', href: '/catalog' },
      { label: dict.items.layerGold, meta: 'gold', href: '/catalog?layer=gold' },
      { label: dict.items.layerSilver, meta: 'silver', href: '/catalog?layer=silver' },
      { label: dict.items.layerBronze, meta: 'bronze', href: '/catalog?layer=bronze' },
      { label: dict.items.layerGraph, meta: 'graph', href: '/catalog?layer=graph' },
      { label: dict.items.layerOps, meta: 'ops', href: '/catalog?layer=ops' },
      { label: dict.items.layerReview, meta: 'review', href: '/catalog?layer=review' }
    ];
    nav.forEach((it) => items.push({ group: dict.groups.nav, ...it }));

    const stack = [
      { label: dict.items.grafanaLake, meta: ':3000 ↗', href: 'http://127.0.0.1:3000/d/stochology-lakehouse', external: true },
      { label: dict.items.grafanaOps, meta: ':3000 ↗', href: 'http://127.0.0.1:3000/d/stochology-openclaw-ops', external: true },
      { label: dict.items.grafanaK3s, meta: ':3000 ↗', href: 'http://127.0.0.1:3000/d/k3s-host-optimization', external: true },
      { label: dict.items.vmui, meta: ':9090 ↗', href: 'http://127.0.0.1:9090/vmui/', external: true },
      { label: dict.items.openclaw, meta: ':18789 ↗', href: 'http://127.0.0.1:18789/', external: true },
      { label: dict.items.book, meta: 'stochology.org ↗', href: 'https://stochology.org/', external: true }
    ];
    stack.forEach((it) => items.push({ group: dict.groups.stack, ...it }));

    const prefs = [
      { label: dict.items.toggleFocus, meta: '[f]', action: () => toggleFocus() },
      { label: dict.items.cycleTheme, meta: '[t]', action: () => cycleThemeMode() },
      { label: dict.items.toggleLang, meta: currentLang === 'pt-BR' ? 'EN' : 'PT', action: () => toggleLang() }
    ];
    prefs.forEach((it) => items.push({ group: dict.groups.prefs, ...it }));

    const hintEl = $('cmdkKeyHint');
    if (hintEl) hintEl.textContent = isMac ? '⌘K' : 'Ctrl+K';
    return items;
  }

  function ensurePaletteMounted() {
    if (paletteMounted) return;
    paletteMounted = true;
    const backdrop = document.createElement('div');
    backdrop.id = 'cmdkBackdrop';
    backdrop.className = 'cmdk-backdrop';
    backdrop.hidden = true;
    backdrop.innerHTML =
      '<div class="cmdk-dialog" role="dialog" aria-modal="true" aria-labelledby="cmdkInput">' +
        '<div class="cmdk-head">' +
          '<input type="search" id="cmdkInput" class="cmdk-input" autocomplete="off" spellcheck="false">' +
          '<span id="cmdkCount" class="cmdk-count" aria-live="polite"></span>' +
          '<span class="keycap">Esc</span>' +
        '</div>' +
        '<div id="cmdkList" class="cmdk-list" role="listbox"></div>' +
        '<div id="cmdkFoot" class="cmdk-foot"></div>' +
      '</div>';
    document.body.appendChild(backdrop);

    backdrop.addEventListener('click', (ev) => {
      if (ev.target === backdrop) closePalette();
    });
    const inp = $('cmdkInput');
    inp.addEventListener('input', () => {
      paletteActiveIdx = 0;
      renderPaletteList();
    });
    inp.addEventListener('keydown', (ev) => {
      if (ev.key === 'ArrowDown') {
        ev.preventDefault();
        if (paletteItems.length) {
          paletteActiveIdx = (paletteActiveIdx + 1) % paletteItems.length;
          renderPaletteSelection();
        }
      } else if (ev.key === 'ArrowUp') {
        ev.preventDefault();
        if (paletteItems.length) {
          paletteActiveIdx = (paletteActiveIdx - 1 + paletteItems.length) % paletteItems.length;
          renderPaletteSelection();
        }
      } else if (ev.key === 'Enter') {
        ev.preventDefault();
        executePaletteIndex(paletteActiveIdx);
      }
    });
    $('cmdkList').addEventListener('click', (ev) => {
      const btn = ev.target.closest('.cmdk-item');
      if (!btn) return;
      executePaletteIndex(Number(btn.dataset.idx));
    });
  }

  function renderPaletteSelection() {
    const list = $('cmdkList');
    if (!list) return;
    const nodes = list.querySelectorAll('.cmdk-item');
    nodes.forEach((el, idx) => {
      const selected = idx === paletteActiveIdx;
      el.setAttribute('aria-selected', selected ? 'true' : 'false');
      if (selected) el.scrollIntoView({ block: 'nearest' });
    });
  }

  function renderPaletteList() {
    const dict = str();
    const inp = $('cmdkInput');
    const q = (inp ? inp.value : '').trim().toLowerCase();
    const all = buildPaletteCatalog();
    paletteItems = q
      ? all.filter((it) => (it.label + ' ' + (it.meta || '') + ' ' + (it.group || '')).toLowerCase().includes(q))
      : all;
    if (paletteActiveIdx >= paletteItems.length) paletteActiveIdx = 0;

    const countEl = $('cmdkCount');
    if (countEl) countEl.textContent = dict.cmdkCount(paletteItems.length);
    const foot = $('cmdkFoot');
    if (foot) foot.textContent = dict.cmdkFooter;
    if (inp) {
      inp.placeholder = dict.cmdkPlaceholder;
      inp.setAttribute('aria-label', dict.cmdkPlaceholder);
    }

    const list = $('cmdkList');
    if (!list) return;
    if (!paletteItems.length) {
      list.innerHTML = '<div class="cmdk-empty">' + esc(dict.cmdkEmpty) + '</div>';
      return;
    }

    let lastGroup = '';
    const html = [];
    paletteItems.forEach((it, idx) => {
      if (it.group && it.group !== lastGroup) {
        lastGroup = it.group;
        html.push('<div class="cmdk-group">' + esc(lastGroup) + '</div>');
      }
      const sel = idx === paletteActiveIdx ? 'true' : 'false';
      html.push(
        '<button type="button" class="cmdk-item" role="option" data-idx="' + idx + '" aria-selected="' + sel + '">' +
          '<span>' + esc(it.label) + '</span>' +
          '<span class="cmdk-item-meta">' + esc(it.meta || '') + '</span>' +
        '</button>'
      );
    });
    list.innerHTML = html.join('');
  }

  function executePaletteIndex(idx) {
    const item = paletteItems[idx];
    if (!item) return;
    closePalette();
    if (typeof item.action === 'function') {
      item.action();
    } else if (item.href) {
      if (item.external) window.open(item.href, '_blank', 'noopener,noreferrer');
      else window.location.assign(item.href);
    }
  }

  function openPalette() {
    ensurePaletteMounted();
    const backdrop = $('cmdkBackdrop');
    if (!backdrop) return;
    if (backdrop.hidden) palettePrevFocus = document.activeElement;
    backdrop.hidden = false;
    paletteActiveIdx = 0;
    const inp = $('cmdkInput');
    if (inp) inp.value = '';
    renderPaletteList();
    if (inp) inp.focus();
  }

  function closePalette() {
    const backdrop = $('cmdkBackdrop');
    if (!backdrop || backdrop.hidden) return false;
    backdrop.hidden = true;
    if (palettePrevFocus && typeof palettePrevFocus.focus === 'function') {
      palettePrevFocus.focus();
    }
    palettePrevFocus = null;
    return true;
  }

  function mountShellControls() {
    const dict = str();
    const isMac = /Mac|iPhone|iPad/.test(navigator.platform || '');
    const controlsHost = $('shellControls');
    if (controlsHost && !controlsHost.dataset.mounted) {
      controlsHost.dataset.mounted = '1';
      controlsHost.innerHTML =
        '<button type="button" id="cmdkTriggerBtn" class="ctrl-pill cmdk-trigger"></button>' +
        '<button type="button" id="focusBtn" class="ctrl-pill focus-btn" aria-pressed="false"></button>' +
        '<button type="button" id="langBtn" class="ctrl-pill lang-btn"></button>';
      $('cmdkTriggerBtn').addEventListener('click', openPalette);
      $('focusBtn').addEventListener('click', toggleFocus);
      $('langBtn').addEventListener('click', toggleLang);
    }

    const themeHost = $('themePicker');
    if (themeHost && !themeHost.dataset.mounted) {
      themeHost.dataset.mounted = '1';
      themeHost.innerHTML =
        '<button type="button" id="themeBtn" class="theme-icon-btn" aria-haspopup="menu" aria-expanded="false" aria-controls="themeMenu"></button>' +
        '<div id="themeMenu" class="theme-menu" role="menu" hidden>' +
          THEME_ORDER.map((choice) =>
            '<button type="button" class="theme-opt" role="menuitemradio" data-theme-choice="' + choice + '">' +
              THEME_ICONS[choice] + '<span>' + esc(dict.themes[choice]) + '</span>' +
            '</button>'
          ).join('') +
        '</div>';
      $('themeBtn').addEventListener('click', (ev) => {
        ev.stopPropagation();
        const menu = $('themeMenu');
        openThemeMenu(menu ? menu.hidden : false);
      });
      $('themeMenu').addEventListener('click', (ev) => {
        const opt = ev.target.closest('.theme-opt');
        if (!opt) return;
        applyThemeMode(opt.dataset.themeChoice || 'auto');
        openThemeMenu(false);
        $('themeBtn').focus();
      });
      document.addEventListener('click', (ev) => {
        if (!ev.target.closest('.theme-picker')) openThemeMenu(false);
      });
    }

    refreshShellChrome();
    const kTrigger = $('cmdkTriggerBtn');
    if (kTrigger) {
      kTrigger.innerHTML = '<span>' + esc(dict.cmdkBtn) + '</span><span class="keycap" id="cmdkKeyHint">' + (isMac ? '⌘K' : 'Ctrl+K') + '</span>';
    }
  }

  function refreshShellChrome() {
    const dict = str();
    const kTrigger = $('cmdkTriggerBtn');
    if (kTrigger) {
      const span = kTrigger.querySelector('span');
      if (span) span.textContent = dict.cmdkBtn;
    }
    const langBtn = $('langBtn');
    if (langBtn) {
      langBtn.textContent = currentLang === 'pt-BR' ? 'PT' : 'EN';
      langBtn.title = dict.langTitle;
      langBtn.setAttribute('aria-label', dict.langTitle);
    }
    applyFocusMode(document.documentElement.getAttribute('data-stoch-focus') === 'on');
    applyThemeMode(document.documentElement.getAttribute('data-theme-mode') || readSavedTheme());
    const backdrop = $('cmdkBackdrop');
    if (backdrop && !backdrop.hidden) renderPaletteList();
  }

  function initShell({ searchInputId, onEscape, onKey, onLangChange, getPaletteItems } = {}) {
    if (typeof onLangChange === 'function') langCallback = onLangChange;
    if (typeof getPaletteItems === 'function') extraPaletteProvider = getPaletteItems;
    mountShellControls();

    if (window.matchMedia) {
      const mq = window.matchMedia('(prefers-color-scheme: dark)');
      const onChange = () => {
        if ((document.documentElement.getAttribute('data-theme-mode') || 'auto') === 'auto') applyThemeMode('auto');
      };
      if (typeof mq.addEventListener === 'function') mq.addEventListener('change', onChange);
      else if (typeof mq.addListener === 'function') mq.addListener(onChange);
    }

    window.addEventListener('storage', (ev) => {
      if (ev.key === STORAGE_THEME) applyThemeMode(ev.newValue || 'auto');
      else if (ev.key === STORAGE_FOCUS) applyFocusMode(ev.newValue === 'on');
      else if (ev.key === STORAGE_LANG) setLang(ev.newValue || 'pt-BR');
    });

    document.addEventListener('keydown', (ev) => {
      if ((ev.metaKey || ev.ctrlKey) && ev.key.toLowerCase() === 'k') {
        ev.preventDefault();
        const bd = $('cmdkBackdrop');
        if (bd && !bd.hidden) closePalette();
        else openPalette();
        return;
      }

      const tag = (document.activeElement && document.activeElement.tagName) || '';
      const typing = tag === 'INPUT' || tag === 'TEXTAREA' || tag === 'SELECT';

      if (ev.key === '/' && !typing && searchInputId) {
        ev.preventDefault();
        const el = $(searchInputId);
        if (el) el.focus();
      } else if (ev.key === 'Escape') {
        if (closePalette()) return;
        const menu = $('themeMenu');
        if (menu && !menu.hidden) {
          openThemeMenu(false);
          $('themeBtn').focus();
          return;
        }
        if (onEscape) onEscape();
      } else if (!typing && !ev.ctrlKey && !ev.metaKey && !ev.altKey) {
        if (ev.key === 't' || ev.key === 'T') cycleThemeMode();
        else if (ev.key === 'f' || ev.key === 'F') toggleFocus();
        else if (onKey) onKey(ev);
      }
    });
  }

  window.StochUI = {
    $,
    esc,
    fetchJson,
    renderTable,
    initShell,
    copyText,
    getLang,
    setLang,
    toggleFocus,
    openPalette,
    closePalette,
    announce
  };
})();
