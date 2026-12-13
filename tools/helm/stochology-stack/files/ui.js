(() => {
  const THEME_ICONS = {
    auto: '<svg viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.4" aria-hidden="true"><circle cx="8" cy="8" r="5.5"/><path d="M8 2.5a5.5 5.5 0 0 1 0 11V2.5z" fill="currentColor" stroke="none"/></svg>',
    light: '<svg viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.4" stroke-linecap="round" aria-hidden="true"><circle cx="8" cy="8" r="3.2"/><path d="M8 1.5v1.6M8 12.9v1.6M1.5 8h1.6M12.9 8h1.6M3.4 3.4l1.1 1.1M11.5 11.5l1.1 1.1M12.6 3.4l-1.1 1.1M4.5 11.5l-1.1 1.1"/></svg>',
    dark: '<svg viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.4" stroke-linejoin="round" aria-hidden="true"><path d="M13.2 10.2A5.5 5.5 0 0 1 5.8 2.8a5.5 5.5 0 1 0 7.4 7.4z"/></svg>'
  };
  const THEME_LABELS = { auto: 'Auto', light: 'Claro', dark: 'Escuro' };
  const THEME_ORDER = ['auto', 'light', 'dark'];
  const ESC_MAP = { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' };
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
      localStorage.setItem('stochology-hub-theme', m);
      localStorage.removeItem('stochology-hub-polarity');
    } catch (_) {}
    const btn = $('themeBtn');
    if (btn) {
      const lbl = THEME_LABELS[m] || 'Auto';
      btn.innerHTML = THEME_ICONS[m] || THEME_ICONS.auto;
      btn.setAttribute('aria-label', 'Tema: ' + lbl);
      btn.title = 'Tema: ' + lbl + ' [t]';
    }
    document.querySelectorAll('#themeMenu .theme-opt').forEach((opt) => {
      opt.setAttribute('aria-checked', opt.dataset.themeChoice === m ? 'true' : 'false');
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
      const saved = localStorage.getItem('stochology-hub-theme');
      if (saved === 'auto' || saved === 'light' || saved === 'dark') return saved;
      const legacy = localStorage.getItem('stochology-hub-polarity');
      if (legacy === 'dark' || legacy === 'light') return legacy;
    } catch (_) {}
    return 'auto';
  }

  // Apply immediately in <head> before body paint to avoid theme flash.
  applyThemeMode(readSavedTheme());

  function mountThemePicker() {
    const host = $('themePicker');
    if (!host) return;
    host.innerHTML =
      '<button type="button" id="themeBtn" class="theme-icon-btn" aria-haspopup="menu" aria-expanded="false" aria-controls="themeMenu"></button>' +
      '<div id="themeMenu" class="theme-menu" role="menu" aria-label="Tema" hidden>' +
        THEME_ORDER.map((choice) =>
          '<button type="button" class="theme-opt" role="menuitemradio" data-theme-choice="' + choice + '">' +
            THEME_ICONS[choice] + '<span>' + THEME_LABELS[choice] + '</span>' +
          '</button>'
        ).join('') +
      '</div>';
    applyThemeMode(document.documentElement.getAttribute('data-theme-mode') || readSavedTheme());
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

  function initShell({ searchInputId, onEscape, onKey } = {}) {
    mountThemePicker();
    if (window.matchMedia) {
      const mq = window.matchMedia('(prefers-color-scheme: dark)');
      const onChange = () => {
        if ((document.documentElement.getAttribute('data-theme-mode') || 'auto') === 'auto') applyThemeMode('auto');
      };
      if (typeof mq.addEventListener === 'function') mq.addEventListener('change', onChange);
      else if (typeof mq.addListener === 'function') mq.addListener(onChange);
    }
    window.addEventListener('storage', (ev) => {
      if (ev.key === 'stochology-hub-theme') applyThemeMode(ev.newValue || 'auto');
    });
    document.addEventListener('keydown', (ev) => {
      const tag = (document.activeElement && document.activeElement.tagName) || '';
      const typing = tag === 'INPUT' || tag === 'TEXTAREA' || tag === 'SELECT';
      if (ev.key === '/' && !typing && searchInputId) {
        ev.preventDefault();
        const el = $(searchInputId);
        if (el) el.focus();
      } else if (ev.key === 'Escape') {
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

  window.StochUI = { $, esc, fetchJson, renderTable, initShell };
})();
