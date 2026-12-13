(function () {
  "use strict";
  var S = window.__stochShell;
  if (!S) return;

  var helpModalState = null;

  function ensureHelpDialog() {
    if (helpModalState) return helpModalState;

    var tabModal = S.createTabbedModal({
      id: "stoch-help-dialog",
      cls: "stoch-help-dialog",
      closedby: "any",
      headerCls: "stoch-help-header",
      titleTag: "h2",
      titleCls: "stoch-help-title",
      titleId: "stoch-help-title",
      closeCls: "stoch-help-close",
      closeAria: S.mt("helpCloseAria", "Close reader guide"),
      bodyCls: "stoch-help-body",
      title: S.mt("helpDialogTitle", "Stochology Reader Guide"),
      tabsCls: "stoch-help-tabs",
      tabCls: "stoch-help-tab",
      panelCls: "stoch-help-panel",
      panelTag: "section",
      tabIdPrefix: "stoch-help",
      tabsOutsideBody: true,
      arrowNav: true,
      noAutoFocusClose: true,
      restoreFocusFallback: function () { return document.getElementById("stoch-help-toggle"); },
      tabs: [
        ["guide", S.mt("helpTabGuide", "Guide")],
        ["controls", S.mt("helpTabControls", "Controls")],
        ["shortcuts", S.mt("helpTabShortcuts", "Shortcuts")]
      ]
    });

    var pGuide = tabModal.panels.guide;
    pGuide.appendChild(S.makeEl("h4", null, null, S.mt("helpTriadHeading", "Nuclear Triad Planes")));
    var triadGrid = S.makeEl("div", "stoch-help-triad-grid");
    [
      ["e", "helpPlaneETitle", "Epistemic Margin (E)", "helpPlaneEDesc", "Archive, missingness, design effects, and identification bounds."],
      ["v", "helpPlaneVTitle", "Vital Margin (V)", "helpPlaneVDesc", "World survival time, physical buffers, and recovery capacity before ruin."],
      ["g", "helpPlaneGTitle", "Institutional Governance (G)", "helpPlaneGDesc", "Institution, capture resistance, reflexive brakes, and non-discounted testimony."]
    ].forEach(function (pl) {
      var card = S.makeEl("div", "stoch-help-triad-card", { "data-plane": pl[0] });
      card.appendChild(S.makeEl("strong", null, null, S.mt(pl[1], pl[2])));
      card.appendChild(S.makeEl("p", null, null, S.mt(pl[3], pl[4])));
      triadGrid.appendChild(card);
    });
    pGuide.appendChild(triadGrid);
    pGuide.appendChild(S.makeEl("h4", null, null, S.mt("helpArchHeading", "Book Architecture")));
    var archList = S.makeEl("ul");
    [
      ["helpArchPrologue", "Prologue 00 — Aim Among Mirrors: historical ground and the weakest link."],
      ["helpArchParts", "Parts I–VII (Chapters 01–99) — Intuitive entry, mathematical/philosophical/natural bases, foundations, running framework, 35-order multilayer architecture, laminar trajectory, and superposed aim."],
      ["helpArchApp", "Appendices A–G — Quantitative derivations, grammar & Table B.1, primary sources, claim ledger, lexicon, audit map, and glossary."]
    ].forEach(function (ak) { archList.appendChild(S.makeEl("li", null, null, S.mt(ak[0], ak[1]))); });
    pGuide.appendChild(archList);
    pGuide.appendChild(S.makeEl("h4", null, null, S.mt("helpLayerHeading", "Part V Quotient Tag Decoder")));
    pGuide.appendChild(S.makeEl("p", null, null, S.mt("helpLayerDesc", "Each Part V header (S1R1–S7R5) projects a stratum S1–S7 and Vandermonde exposure regime R1–R5 over guard triples from sites T1–T7 and functional signature (E, V, G).")));

    var pControls = tabModal.panels.controls;
    var ctrlList = S.makeEl("div", "stoch-help-controls-list");
    [
      ["helpCtrlPalette", "Appearance & Light Spectrum: Switch between Auto, Light, and Dark polarity, tune the continuous spectral gradient from Ultraviolet (360 nm) to Red (700 nm), or jump to the T1–T7 rainbow guard presets."],
      ["helpCtrlStudio", "Aa Reading & Accessibility Studio: Adjust text scale (85%–130%), 7 reading typefaces, line spacing, alignment, focus mode, and high contrast."],
      ["helpCtrlOutline", "On This Page: Jump between section headings (h2, h3) and track current reading position."],
      ["helpCtrlSearch", "Search (/): Full-text book search across chapters and headings."],
      ["helpCtrlEditions", "Language & PDF Editions: Switch web translation or download standalone PDF editions."],
      ["helpCtrlZoom", "Plate & Diagram Zoom: Inspect editorial plates and SVG/Mermaid diagrams at 50%–250% scale."],
      ["helpCtrlQuoteShare", "Quote Sharing, Image Cards & Bookmarks: Select any sentence or paragraph to save a local bookmark, copy a deep link, share to social networks, or export a palette-matched PNG quote card."]
    ].forEach(function (ck) {
      var full = S.mt(ck[0], ck[1]);
      var colonIdx = full.indexOf(":");
      var cItem = S.makeEl("div", "stoch-help-control-item");
      if (colonIdx > 0) {
        cItem.appendChild(S.makeEl("strong", null, null, full.slice(0, colonIdx).trim()));
        cItem.appendChild(S.makeEl("span", null, null, full.slice(colonIdx + 1).trim()));
      } else {
        cItem.textContent = full;
      }
      ctrlList.appendChild(cItem);
    });
    pControls.appendChild(ctrlList);

    var pShortcuts = tabModal.panels.shortcuts;
    var scGrid = S.makeEl("div", "stoch-help-shortcuts-grid");
    [
      [["←", "→"], "helpShortcutNav", "Previous / Next chapter"], [["/", "S"], "helpShortcutSearch", "Toggle search bar"],
      [["?"], "helpShortcutHelp", "Toggle this reader guide"], [["F"], "helpShortcutFocus", "Toggle Focus Mode"],
      [["B"], "helpShortcutBookmarks", "Open local bookmarks"], [["G"], "atlasTitle", "35-Quotient Dual Atlas"],
      [["⌘/Ctrl+K"], "cmdPalette", "Command Palette"], [["Esc"], "helpShortcutEsc", "Close active dialog, menu, or search"]
    ].forEach(function (sc) {
      var row = S.makeEl("div", "stoch-help-shortcut-row");
      var keyWrap = S.makeEl("span", "stoch-help-shortcut-keys");
      for (var ki = 0; ki < sc[0].length; ki++) {
        if (ki > 0) keyWrap.appendChild(document.createTextNode(" / "));
        keyWrap.appendChild(S.makeEl("kbd", null, null, sc[0][ki]));
      }
      row.appendChild(keyWrap);
      row.appendChild(S.makeEl("span", "stoch-help-shortcut-desc", null, S.mt(sc[1], sc[2])));
      scGrid.appendChild(row);
    });
    pShortcuts.appendChild(scGrid);

    helpModalState = tabModal;
    return tabModal;
  }

  function toggle(opener) {
    var h = ensureHelpDialog();
    if (h.mdl.isOpen()) {
      h.mdl.close();
      return;
    }
    h.mdl.open(opener || document.activeElement || document.getElementById("stoch-help-toggle"));
    var activeTab = h.mdl.el.querySelector('.stoch-help-tab[aria-selected="true"]');
    if (activeTab) activeTab.focus();
  }

  S.registerFeature("help-dialog", { toggle: toggle });
})();
