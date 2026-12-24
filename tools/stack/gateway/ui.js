(() => {
  const I18N = window.StochHubI18n || {
    DEFAULT_LANG: 'en',
    LANGS: [{ code: 'en', short: 'EN', name: 'English', dir: 'ltr' }],
    SHELL: { en: { themes: { auto: 'Auto', light: 'Light', dark: 'Dark' }, groups: {}, items: {} } },
    isSupported: (c) => c === 'en',
    getMeta: () => ({ code: 'en', short: 'EN', name: 'English', dir: 'ltr' }),
    fmt: (tpl, ...args) => String(tpl ?? '').replace(/\{(\d+)\}/g, (_, i) => (args[i] !== undefined ? String(args[i]) : '')),
    getPack: (name, lang) => ((window.StochHubI18n && window.StochHubI18n[name] && window.StochHubI18n[name][lang]) || {})
  };

  const THEME_ICONS = {
    auto: '<svg viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.4" aria-hidden="true"><circle cx="8" cy="8" r="5.5"/><path d="M8 2.5a5.5 5.5 0 0 1 0 11V2.5z" fill="currentColor" stroke="none"/></svg>',
    light: '<svg viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.4" stroke-linecap="round" aria-hidden="true"><circle cx="8" cy="8" r="3.2"/><path d="M8 1.5v1.6M8 12.9v1.6M1.5 8h1.6M12.9 8h1.6M3.4 3.4l1.1 1.1M11.5 11.5l1.1 1.1M12.6 3.4l-1.1 1.1M4.5 11.5l-1.1 1.1"/></svg>',
    dark: '<svg viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.4" stroke-linejoin="round" aria-hidden="true"><path d="M13.2 10.2A5.5 5.5 0 0 1 5.8 2.8a5.5 5.5 0 1 0 7.4 7.4z"/></svg>'
  };
  const THEME_ORDER = ['auto', 'light', 'dark'];
  const ESC_MAP = { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' };
  const STORAGE_THEME = 'stochology-hub-theme';
  const STORAGE_LANG = 'stochology-hub-lang';
  const STORAGE_SPECTRUM = 'stochology-spectrum';

  const $ = (id) => document.getElementById(id);

  function esc(s) {
    return String(s ?? '').replace(/[&<>"']/g, (c) => ESC_MAP[c]);
  }

  function safeUrl(raw) {
    if (typeof raw !== 'string') return null;
    const s = raw.trim();
    if (!s || /[\u0000-\u001f\u007f]/.test(s)) return null;
    if (/^[\\/]{2}/.test(s)) return null;
    if (s.startsWith('/')) return s;
    try {
      const u = new URL(s, window.location.origin);
      if (u.protocol === 'http:' || u.protocol === 'https:') return u.href;
    } catch (_) {}
    return null;
  }

  async function fetchJson(url, opts) {
    const resp = await fetch(url, opts);
    const text = await resp.text();
    let data = null;
    let parseErr = null;
    if (text.trim() !== '') {
      try {
        data = JSON.parse(text);
      } catch (e) {
        parseErr = e;
      }
    }
    if (!resp.ok) {
      const cleanTxt = text.trim();
      const msg = (data && typeof data === 'object' && typeof data.error === 'string' && data.error)
        ? data.error
        : (data && typeof data === 'object' ? JSON.stringify(data, null, 2) : ((cleanTxt && cleanTxt !== 'null' ? cleanTxt.slice(0, 400) : '') || ('HTTP ' + resp.status)));
      const err = new Error(msg);
      err.status = resp.status;
      throw err;
    }
    if (parseErr) {
      const err = new Error('Invalid JSON response: ' + (parseErr.message || String(parseErr)));
      err.status = resp.status;
      throw err;
    }
    return data;
  }

  function renderTable(headers, rowsHtml, wrapStyle) {
    const style = wrapStyle ? ' style="' + esc(wrapStyle) + '"' : '';
    return '<div class="table-wrap"' + style + '><table><thead><tr>' +
      headers.map((h) => '<th scope="col">' + esc(h) + '</th>').join('') +
      '</tr></thead><tbody>' + rowsHtml + '</tbody></table></div>';
  }

  const MODAL_BACKDROP_IDS = ['cmdkBackdrop', 'vaultModalBackdrop', 'datasetDrawerBackdrop', 'serviceDrawerBackdrop'];

  function hasOpenModalBackdrop() {
    for (const id of MODAL_BACKDROP_IDS) {
      const el = $(id);
      if (el && !el.hidden) return true;
    }
    return false;
  }

  function setSheetInert(isInert) {
    const sheet = document.querySelector('.sheet');
    if (!sheet) return;
    sheet.inert = Boolean(isInert) || hasOpenModalBackdrop();
  }

  function trapFocusIn(container, ev) {
    if (!container || ev.key !== 'Tab') return;
    const focusables = [...container.querySelectorAll('a[href], button:not([disabled]), input:not([disabled]), select:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex="-1"])')]
      .filter((el) => el.offsetParent !== null || el === document.activeElement);
    if (!focusables.length) return;
    const first = focusables[0];
    const last = focusables[focusables.length - 1];
    if (ev.shiftKey) {
      if (document.activeElement === first || !container.contains(document.activeElement)) {
        ev.preventDefault();
        last.focus();
      }
    } else if (document.activeElement === last || !container.contains(document.activeElement)) {
      ev.preventDefault();
      first.focus();
    }
  }

  function wireTablistKeyboard(tablistEl, itemSelector, onActivate) {
    if (!tablistEl || tablistEl.dataset.kbWired === '1') return;
    tablistEl.dataset.kbWired = '1';
    const syncRoving = () => {
      const tabs = [...tablistEl.querySelectorAll(itemSelector)];
      let hasSelected = false;
      tabs.forEach((tab) => {
        const sel = tab.getAttribute('aria-selected') === 'true';
        if (sel) hasSelected = true;
        tab.tabIndex = sel ? 0 : -1;
      });
      if (!hasSelected && tabs[0]) tabs[0].tabIndex = 0;
    };
    syncRoving();
    tablistEl._syncRoving = syncRoving;
    tablistEl.addEventListener('keydown', (ev) => {
      const tabs = [...tablistEl.querySelectorAll(itemSelector)];
      if (!tabs.length) return;
      const idx = tabs.indexOf(document.activeElement);
      if (idx < 0) return;
      const rtl = document.documentElement.dir === 'rtl';
      let next = null;
      if (ev.key === 'ArrowRight') next = (idx + (rtl ? -1 : 1) + tabs.length) % tabs.length;
      else if (ev.key === 'ArrowLeft') next = (idx + (rtl ? 1 : -1) + tabs.length) % tabs.length;
      else if (ev.key === 'Home') next = 0;
      else if (ev.key === 'End') next = tabs.length - 1;
      if (next === null) return;
      ev.preventDefault();
      ev.stopPropagation();
      const target = tabs[next];
      target.focus();
      if (typeof onActivate === 'function') onActivate(target);
      else target.click();
      syncRoving();
    });
  }

  function wireMenuKeyboard(triggerEl, menuEl, itemSelector, setOpenFn) {
    if (!triggerEl || !menuEl || menuEl.dataset.kbWired === '1') return;
    menuEl.dataset.kbWired = '1';
    const getItems = () => [...menuEl.querySelectorAll(itemSelector)].filter((el) => !el.disabled);
    triggerEl.addEventListener('keydown', (ev) => {
      if (ev.key === 'ArrowDown' || ev.key === 'ArrowUp') {
        ev.preventDefault();
        setOpenFn(true);
        const items = getItems();
        if (items.length) (ev.key === 'ArrowUp' ? items[items.length - 1] : items[0]).focus();
      }
    });
    menuEl.addEventListener('keydown', (ev) => {
      const items = getItems();
      if (!items.length) return;
      const idx = items.indexOf(document.activeElement);
      let next = null;
      if (ev.key === 'ArrowDown') next = (idx + 1 + items.length) % items.length;
      else if (ev.key === 'ArrowUp') next = (idx - 1 + items.length) % items.length;
      else if (ev.key === 'Home') next = 0;
      else if (ev.key === 'End') next = items.length - 1;
      else if (ev.key === 'Escape') {
        ev.preventDefault();
        ev.stopPropagation();
        setOpenFn(false);
        triggerEl.focus();
        return;
      }
      if (next === null) return;
      ev.preventDefault();
      ev.stopPropagation();
      items[next].focus();
    });
  }

  function readSavedLang() {
    try {
      const saved = localStorage.getItem(STORAGE_LANG);
      if (saved && I18N.isSupported(saved)) return saved;
    } catch (_) {}
    return I18N.DEFAULT_LANG;
  }

  let currentLang = readSavedLang();
  let langCallback = null;
  let extraPaletteProvider = null;

  function getLang() {
    return currentLang;
  }

  function str() {
    return I18N.getPack('SHELL', currentLang);
  }

  function applyLangMeta(code) {
    const meta = I18N.getMeta(code);
    document.documentElement.lang = meta.code;
    document.documentElement.dir = meta.dir || 'ltr';
  }

  function applySpectrum() {
    let spec = 'T7';
    try {
      const saved = localStorage.getItem(STORAGE_SPECTRUM);
      if (/^T[1-7]$/.test(saved || '')) spec = saved;
    } catch (_) {}
    document.documentElement.setAttribute('data-stoch-spectrum', spec);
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
    try { localStorage.setItem(STORAGE_THEME, m); } catch (_) {}

    const dict = str();
    const btn = $('themeBtn');
    if (btn) {
      btn.innerHTML = THEME_ICONS[m];
      const lbl = dict.themeLabel + ': ' + (dict.themes && dict.themes[m] ? dict.themes[m] : m) + ' [t]';
      btn.title = lbl;
      btn.setAttribute('aria-label', lbl);
    }
    const menu = $('themeMenu');
    if (menu) {
      menu.querySelectorAll('.theme-opt').forEach((opt) => {
        const choice = opt.dataset.themeChoice;
        opt.setAttribute('aria-checked', choice === m ? 'true' : 'false');
        const sp = opt.querySelector('span');
        if (sp && dict.themes && dict.themes[choice]) sp.textContent = dict.themes[choice];
      });
    }
  }

  function openThemeMenu(open) {
    const btn = $('themeBtn');
    const menu = $('themeMenu');
    if (!btn || !menu) return;
    menu.hidden = !open;
    btn.setAttribute('aria-expanded', open ? 'true' : 'false');
    if (open) openLangMenu(false);
  }

  function openLangMenu(open) {
    const btn = $('langBtn');
    const menu = $('langMenu');
    if (!btn || !menu) return;
    menu.hidden = !open;
    btn.setAttribute('aria-expanded', open ? 'true' : 'false');
    if (open) {
      const tbtn = $('themeBtn');
      const tmenu = $('themeMenu');
      if (tmenu) tmenu.hidden = true;
      if (tbtn) tbtn.setAttribute('aria-expanded', 'false');
    }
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
    const next = I18N.isSupported(lang) ? lang : I18N.DEFAULT_LANG;
    currentLang = next;
    applyLangMeta(next);
    try { localStorage.setItem(STORAGE_LANG, next); } catch (_) {}
    refreshShellChrome();
    if (typeof langCallback === 'function') langCallback(next);
    window.dispatchEvent(new CustomEvent('stoch-lang-change', { detail: { lang: next } }));
  }

  function nextLanguage() {
    const idx = I18N.LANGS.findIndex((l) => l.code === currentLang);
    const next = I18N.LANGS[(idx + 1) % I18N.LANGS.length];
    setLang(next.code);
  }

  function announce(msg) {
    const notice = $('clipboardNotice') || $('stochLiveRegion');
    if (notice) {
      notice.dataset.notice = '1';
      notice.textContent = msg;
    }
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
  applyLangMeta(currentLang);
  applySpectrum();
  applyThemeMode(readSavedTheme());
  document.documentElement.removeAttribute('data-stoch-focus');
  try { localStorage.removeItem('stochology-hub-focus'); } catch (_) {}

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
      { label: dict.items.openclaw, meta: ':18789 ↗', href: 'http://127.0.0.1:18789/', external: true },
      { label: dict.items.book, meta: 'stochology.org ↗', href: 'https://stochology.org/', external: true }
    ];
    stack.forEach((it) => items.push({ group: dict.groups.stack, ...it }));

    const nextIdx = (I18N.LANGS.findIndex((l) => l.code === currentLang) + 1) % I18N.LANGS.length;
    const nextMeta = I18N.LANGS[nextIdx];
    const prefs = [
      { label: dict.items.cycleTheme, meta: '[t]', action: () => cycleThemeMode() },
      { label: I18N.fmt(dict.items.nextLang, nextMeta.name), meta: nextMeta.short, action: () => setLang(nextMeta.code) }
    ];
    I18N.LANGS.forEach((l) => {
      prefs.push({
        label: l.name + ' (' + l.code + ')',
        meta: l.code === currentLang ? '✓' : l.short,
        action: () => setLang(l.code)
      });
    });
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
    backdrop.addEventListener('keydown', (ev) => trapFocusIn(backdrop, ev));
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
    if (countEl) {
      const tpl = paletteItems.length === 1 ? dict.cmdkCountOne : dict.cmdkCountMany;
      countEl.textContent = I18N.fmt(tpl, paletteItems.length);
    }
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
      const safe = safeUrl(item.href);
      if (!safe) return;
      if (item.external) window.open(safe, '_blank', 'noopener,noreferrer');
      else window.location.assign(safe);
    }
  }

  function openPalette() {
    ensurePaletteMounted();
    const backdrop = $('cmdkBackdrop');
    if (!backdrop) return;
    if (backdrop.hidden) palettePrevFocus = document.activeElement;
    backdrop.hidden = false;
    setSheetInert(true);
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
    setSheetInert(false);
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
        '<div id="langPicker" class="lang-picker">' +
          '<button type="button" id="langBtn" class="ctrl-pill lang-btn" aria-haspopup="menu" aria-expanded="false" aria-controls="langMenu"></button>' +
          '<div id="langMenu" class="lang-menu" role="menu" hidden>' +
            I18N.LANGS.map((l) =>
              '<button type="button" class="lang-opt" role="menuitemradio" data-lang-choice="' + esc(l.code) + '">' +
                '<span class="lang-badge">' + esc(l.short) + '</span>' +
                '<span class="lang-name">' + esc(l.name) + '</span>' +
              '</button>'
            ).join('') +
          '</div>' +
        '</div>';
      $('cmdkTriggerBtn').addEventListener('click', openPalette);
      $('langBtn').addEventListener('click', (ev) => {
        ev.stopPropagation();
        const menu = $('langMenu');
        openLangMenu(menu ? menu.hidden : false);
      });
      $('langMenu').addEventListener('click', (ev) => {
        const opt = ev.target.closest('.lang-opt');
        if (!opt) return;
        setLang(opt.dataset.langChoice || I18N.DEFAULT_LANG);
        openLangMenu(false);
        $('langBtn').focus();
      });
      wireMenuKeyboard($('langBtn'), $('langMenu'), '.lang-opt', openLangMenu);
      document.addEventListener('click', (ev) => {
        if (!ev.target.closest('#langPicker')) openLangMenu(false);
      });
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
      wireMenuKeyboard($('themeBtn'), $('themeMenu'), '.theme-opt', openThemeMenu);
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
    const meta = I18N.getMeta(currentLang);
    const kTrigger = $('cmdkTriggerBtn');
    if (kTrigger) {
      const span = kTrigger.querySelector('span');
      if (span) span.textContent = dict.cmdkBtn;
    }
    const langBtn = $('langBtn');
    if (langBtn) {
      langBtn.textContent = meta.short + ' ▾';
      langBtn.title = dict.langTitle;
      langBtn.setAttribute('aria-label', dict.langTitle + ' · ' + meta.name);
    }
    const langMenu = $('langMenu');
    if (langMenu) {
      langMenu.querySelectorAll('.lang-opt').forEach((opt) => {
        opt.setAttribute('aria-checked', opt.dataset.langChoice === currentLang ? 'true' : 'false');
      });
    }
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
      if (ev.key === null) {
        applyThemeMode(readSavedTheme());
        setLang(readSavedLang());
        applySpectrum();
      } else if (ev.key === STORAGE_THEME) {
        applyThemeMode(ev.newValue || 'auto');
      } else if (ev.key === STORAGE_LANG) {
        setLang(ev.newValue || I18N.DEFAULT_LANG);
      } else if (ev.key === STORAGE_SPECTRUM) {
        applySpectrum();
      }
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
        const lmenu = $('langMenu');
        if (lmenu && !lmenu.hidden) {
          openLangMenu(false);
          $('langBtn').focus();
          return;
        }
        const menu = $('themeMenu');
        if (menu && !menu.hidden) {
          openThemeMenu(false);
          $('themeBtn').focus();
          return;
        }
        if (onEscape) onEscape();
      } else if (!typing && !ev.ctrlKey && !ev.metaKey && !ev.altKey) {
        if (ev.key === 't' || ev.key === 'T') cycleThemeMode();
        else if (onKey) onKey(ev);
      }
    });
  }

  window.StochUI = {
    $,
    esc,
    safeUrl,
    fmt: I18N.fmt,
    fetchJson,
    renderTable,
    setSheetInert,
    trapFocusIn,
    wireTablistKeyboard,
    wireMenuKeyboard,
    initShell,
    copyText,
    getLang,
    setLang,
    nextLanguage,
    openPalette,
    closePalette,
    announce
  };
})();
