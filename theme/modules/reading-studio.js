(function () {
  "use strict";
  var S = window.__stochShell;
  if (!S || !S._studio) return;

  var st = S._studio;
  var built = false;
  var panel = null;
  var pm = null;
  var syncUIRef = null;

  function buildPanel(toggle) {
    if (built) return;
    built = true;
    var host = toggle.parentNode;
    if (!host) return;

    panel = S.makeEl("div", "theme-popup stoch-font-popup stoch-reading-popup", {
      id: "stoch-font-list",
      role: "dialog",
      "aria-label": S.mt("studioAria", "Reading and accessibility studio")
    });

    var studioHead = S.makeEl("div", "stoch-studio-section stoch-studio-head");
    studioHead.style.cssText = "display:flex;align-items:center;justify-content:space-between;gap:8px;";
    studioHead.appendChild(S.makeEl("span", "stoch-studio-label", null, S.mt("studioAria", "Reading and accessibility studio")));
    var closeBtn = S.makeEl("button", "stoch-quote-dialog-close", {
      type: "button",
      "aria-label": S.mt("close", "Close")
    }, "✕");
    closeBtn.addEventListener("click", function () {
      if (pm && typeof pm.close === "function") pm.close();
      if (toggle && typeof toggle.focus === "function") toggle.focus();
    });
    studioHead.appendChild(closeBtn);
    panel.appendChild(studioHead);

    function addSection(labelKey, labelFb, labelId) {
      var sec = S.makeEl("div", "stoch-studio-section");
      if (labelKey) sec.appendChild(S.makeEl("span", "stoch-studio-label", labelId ? { id: labelId } : null, S.mt(labelKey, labelFb)));
      panel.appendChild(sec);
      return sec;
    }

    var secScale = addSection("textSize", "Text size");
    var scaleRow = S.makeEl("div", "stoch-studio-scale-row");
    var btnScaleDec = S.makeEl("button", "stoch-studio-step-btn", { type: "button", "data-scale-dir": "-1", "aria-label": S.mt("decreaseText", "Decrease text size") }, "−");
    var scaleBadge = S.makeEl("span", "stoch-studio-scale-badge");
    var btnScaleInc = S.makeEl("button", "stoch-studio-step-btn", { type: "button", "data-scale-dir": "1", "aria-label": S.mt("increaseText", "Increase text size") }, "+");
    scaleRow.appendChild(btnScaleDec);
    scaleRow.appendChild(scaleBadge);
    scaleRow.appendChild(btnScaleInc);
    secScale.appendChild(scaleRow);

    function buildSegGroup(labelKey, labelFb, labelId, attr, specs) {
      var sec = addSection(labelKey, labelFb, labelId);
      var group = S.makeEl("div", "stoch-studio-segmented", { role: "radiogroup", "aria-labelledby": labelId });
      for (var k = 0; k < specs.length; k++) {
        var attrs = { type: "button", role: "radio", "aria-checked": "false" };
        attrs[attr] = specs[k][1];
        group.appendChild(S.makeEl("button", "stoch-studio-seg-btn", attrs, S.mt(specs[k][0], specs[k][2])));
      }
      sec.appendChild(group);
      return group;
    }

    var segLeading = buildSegGroup("lineSpacing", "Line spacing", "stoch-studio-leading-lbl", "data-leading", [
      ["spacingCompact", "compact", "Compact"], ["spacingStandard", "standard", "Standard"], ["spacingRelaxed", "relaxed", "Relaxed"]
    ]);
    var segAlign = buildSegGroup("alignment", "Alignment", "stoch-studio-align-lbl", "data-align", [
      ["alignAuto", "auto", "Auto"], ["alignLeft", "left", "Left"], ["alignJustify", "justify", "Justify"]
    ]);

    var secSwitches = S.makeEl("div", "stoch-studio-section stoch-studio-switches");
    function buildSwitch(id, labelKey, labelFb, attrName) {
      var sw = S.makeEl("button", "stoch-studio-switch", { type: "button", id: id, role: "switch", "aria-checked": "false", "data-switch": attrName });
      sw.appendChild(S.makeEl("span", "stoch-studio-switch-label", null, S.mt(labelKey, labelFb)));
      var track = S.makeEl("span", "stoch-studio-switch-track", { "aria-hidden": "true" });
      track.appendChild(S.makeEl("span", "stoch-studio-switch-thumb"));
      sw.appendChild(track);
      return sw;
    }
    var focusSwitch = buildSwitch("stoch-focus-switch", "focusMode", "Focus mode", "focus");
    var rulersSwitch = buildSwitch("stoch-rulers-switch", "marginRulers", "Margin rulers", "rulers");
    var contrastSwitch = buildSwitch("stoch-contrast-switch", "highContrast", "High contrast", "contrast");
    secSwitches.appendChild(focusSwitch);
    secSwitches.appendChild(rulersSwitch);
    secSwitches.appendChild(contrastSwitch);
    panel.appendChild(secSwitches);

    var secPwa = addSection("pwaOfflineSection", "Offline & App");
    secPwa.className = "stoch-studio-section stoch-studio-pwa-section";
    var pwaStatus = S.makeEl("div", "stoch-studio-pwa-status", { id: "stoch-pwa-status" });
    var pwaProgress = S.makeEl("progress", "stoch-studio-pwa-progress", { id: "stoch-pwa-progress", max: "100", value: "0", hidden: "hidden" });
    pwaProgress.style.display = "none";
    var pwaActions = S.makeEl("div", "stoch-studio-pwa-actions");
    var pwaCacheBtn = S.makeEl("button", "stoch-studio-pwa-btn", { type: "button", id: "stoch-pwa-cache-btn" }, S.mt("pwaSaveOffline", "Save book offline"));
    var pwaInstallBtn = S.makeEl("button", "stoch-studio-pwa-btn", { type: "button", id: "stoch-pwa-install-btn", hidden: "hidden" }, S.mt("pwaInstallApp", "Install app"));
    pwaInstallBtn.style.display = "none";
    pwaActions.appendChild(pwaCacheBtn);
    pwaActions.appendChild(pwaInstallBtn);
    secPwa.appendChild(pwaStatus);
    secPwa.appendChild(pwaProgress);
    secPwa.appendChild(pwaActions);

    var secReset = addSection();
    var resetBtn = S.makeEl("button", "stoch-studio-reset", { type: "button" }, S.mt("resetDefaults", "Reset defaults"));
    secReset.appendChild(resetBtn);

    host.insertBefore(panel, toggle.nextSibling);

    function syncRadioGroup(selector, attr, val) {
      var btns = panel.querySelectorAll(selector);
      for (var k = 0; k < btns.length; k++) {
        var on = btns[k].getAttribute(attr) === val;
        btns[k].classList.toggle("theme-selected", on);
        btns[k].setAttribute("aria-checked", on ? "true" : "false");
      }
    }

    function syncUI() {
      var cur = st.readState();
      st.applyState(cur);
      scaleBadge.textContent = cur.scale + "%";
      var scaleIdx = st.SCALES.indexOf(cur.scale);
      btnScaleDec.setAttribute("aria-disabled", scaleIdx <= 0 ? "true" : "false");
      btnScaleInc.setAttribute("aria-disabled", scaleIdx >= st.SCALES.length - 1 ? "true" : "false");
      syncRadioGroup("[data-leading]", "data-leading", cur.leading);
      syncRadioGroup("[data-align]", "data-align", cur.align);
      focusSwitch.setAttribute("aria-checked", cur.focus === "on" ? "true" : "false");
      rulersSwitch.setAttribute("aria-checked", cur.rulers === "on" ? "true" : "false");
      contrastSwitch.setAttribute("aria-checked", cur.contrast === "high" ? "true" : "false");
    }

    syncUIRef = syncUI;
    syncUI();

    function stepScale(dir) {
      var idx = st.SCALES.indexOf(st.readOption(st.KEYS.scale, st.SCALES, st.DEFAULTS.scale)) + dir;
      if (idx < 0 || idx >= st.SCALES.length) return;
      var next = st.SCALES[idx];
      st.writeOption(st.KEYS.scale, next);
      syncUI();
      S.announceStatus(S.mt("announceScale", "Text size {v}%", next));
    }
    btnScaleDec.addEventListener("click", function () { stepScale(-1); });
    btnScaleInc.addEventListener("click", function () { stepScale(1); });

    function wireRadioGroup(group, selector, attr, storageKey, announceKey, announceFb) {
      group.addEventListener("click", function (event) {
        var btn = event.target.closest(selector);
        if (!btn) return;
        st.writeOption(storageKey, btn.getAttribute(attr));
        syncUI();
        S.announceStatus(S.mt(announceKey, announceFb, btn.textContent.trim()));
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
    wireRadioGroup(segLeading, "[data-leading]", "data-leading", st.KEYS.leading, "announceLeading", "Line spacing: {v}");
    wireRadioGroup(segAlign, "[data-align]", "data-align", st.KEYS.align, "announceAlign", "Alignment: {v}");

    focusSwitch.addEventListener("click", function () {
      S.setFocusModeActive(document.documentElement.getAttribute("data-stoch-focus") !== "on");
    });

    rulersSwitch.addEventListener("click", function () {
      if (S.setRulersVisible) {
        S.setRulersVisible(document.documentElement.getAttribute("data-stoch-rulers") !== "on");
      }
    });

    contrastSwitch.addEventListener("click", function () {
      var next = document.documentElement.getAttribute("data-stoch-contrast") === "high" ? "standard" : "high";
      st.writeOption(st.KEYS.contrast, next);
      syncUI();
      S.announceStatus(S.mt(next === "high" ? "announceContrastOn" : "announceContrastOff", next === "high" ? "High contrast enabled" : "High contrast disabled"));
    });

    resetBtn.addEventListener("click", function () {
      var wasFocusOn = document.documentElement.getAttribute("data-stoch-focus") === "on";
      st.writeOption(st.KEYS.scale, st.DEFAULTS.scale);
      st.writeOption(st.KEYS.leading, st.DEFAULTS.leading);
      st.writeOption(st.KEYS.align, st.DEFAULTS.align);
      st.writeOption(st.KEYS.focus, st.DEFAULTS.focus);
      if (st.KEYS.rulers) st.writeOption(st.KEYS.rulers, st.DEFAULTS.rulers || "off");
      st.writeOption(st.KEYS.contrast, st.DEFAULTS.contrast);
      syncUI();
      if (wasFocusOn) st.syncFocusSidebar(false);
      S.announceStatus(S.mt("announceReset", "Reading settings reset to defaults"));
    });

    function attachPwa() {
      S.loadModule("pwa-studio")
        .then(function (mod) {
          if (mod && typeof mod.attach === "function") mod.attach(secPwa);
        })
        .catch(function () {
          if (pwaStatus && !pwaStatus.textContent) {
            pwaStatus.textContent = S.mt("pwaSwUnavailable", "Offline cache unavailable");
          }
        });
    }

    function onStudioOpen() {
      syncUI();
      attachPwa();
      var firstBtn = panel.querySelector("button:not(:disabled)");
      if (firstBtn) firstBtn.focus();
    }

    attachPwa();
    pm = st.wirePopoverMenu(toggle, panel, onStudioOpen);
  }

  function warm(toggle) {
    if (toggle) buildPanel(toggle);
  }

  function open(toggle) {
    if (!toggle) return;
    buildPanel(toggle);
    if (pm) pm.open();
  }

  function syncUI() {
    if (syncUIRef) syncUIRef();
  }

  S.registerFeature("reading-studio", { warm: warm, open: open, syncUI: syncUI });
})();
