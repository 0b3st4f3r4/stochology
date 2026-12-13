(function () {
  "use strict";
  var S = window.__stochShell;
  if (!S) return;

  var svgZoomDialogState = null;

  function ensureSvgZoomDialog() {
    if (svgZoomDialogState) return svgZoomDialogState;

    var mdl = S.createModal({
      id: "stoch-svg-zoom-dialog",
      cls: "stoch-svg-zoom-dialog",
      closedby: "any",
      headerCls: "stoch-svg-zoom-header",
      titleCls: "stoch-svg-zoom-title",
      titleId: "stoch-svg-zoom-title",
      closeCls: "stoch-svg-zoom-btn stoch-svg-zoom-close-btn",
      closeText: S.mt("zoomClose", "✕ Close"),
      closeAria: S.mt("zoomCloseAria", "Close zoom modal"),
      title: S.mt("svgFallbackTitle", "SVG Architectural Diagram"),
      noBody: true,
      noAutoFocusClose: true
    });

    var controls = S.makeEl("div", "stoch-svg-zoom-controls");
    var btnOut = S.makeEl("button", "stoch-svg-zoom-btn", { type: "button", "aria-label": S.mt("zoomOut", "Zoom out") }, "−");
    var btnReset = S.makeEl("button", "stoch-svg-zoom-btn", { type: "button", "aria-label": S.mt("zoomReset", "Reset zoom to 100%") }, "100%");
    var btnIn = S.makeEl("button", "stoch-svg-zoom-btn", { type: "button", "aria-label": S.mt("zoomIn", "Zoom in") }, "+");
    controls.appendChild(btnOut);
    controls.appendChild(btnReset);
    controls.appendChild(btnIn);
    controls.appendChild(mdl.closeBtn);
    mdl.headerEl.appendChild(controls);

    var viewport = S.makeEl("div", "stoch-svg-zoom-viewport");
    var stage = S.makeEl("div", "stoch-svg-zoom-stage");
    viewport.appendChild(stage);
    var captionEl = S.makeEl("div", "stoch-svg-zoom-caption");
    mdl.el.appendChild(viewport);
    mdl.el.appendChild(captionEl);

    var zoomPct = 100;
    var baseWidthPx = 0;

    function computeBaseWidth() {
      var vw = viewport.clientWidth;
      if (vw && vw > 60) return vw - 44;
      return Math.max(320, Math.min(window.innerWidth || 960, 1340) - 80);
    }

    function setZoomPct(nextPct) {
      zoomPct = Math.max(50, Math.min(250, nextPct));
      if (!baseWidthPx || baseWidthPx < 100) baseWidthPx = computeBaseWidth();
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

    btnOut.addEventListener("click", function (e) { e.preventDefault(); e.stopPropagation(); setZoomPct(zoomPct - 25); });
    btnIn.addEventListener("click", function (e) { e.preventDefault(); e.stopPropagation(); setZoomPct(zoomPct + 25); });
    btnReset.addEventListener("click", function (e) { e.preventDefault(); e.stopPropagation(); baseWidthPx = computeBaseWidth(); setZoomPct(100); });

    svgZoomDialogState = {
      mdl: mdl,
      titleEl: mdl.titleEl,
      stage: stage,
      captionEl: captionEl,
      resetBaseWidth: function () { baseWidthPx = computeBaseWidth(); },
      setZoomPct: setZoomPct
    };
    return svgZoomDialogState;
  }

  function open(opener, opts) {
    opts = opts || {};
    var targetEl = opts.target;
    if (!targetEl) return;
    var modal = ensureSvgZoomDialog();
    var isImg = targetEl.tagName && targetEl.tagName.toLowerCase() === "img";
    modal.titleEl.textContent = opts.title || (isImg ? S.mt("plateFallbackTitle", "Editorial Plate") : S.mt("svgFallbackTitle", "SVG Architectural Diagram"));
    modal.captionEl.textContent = opts.caption || "";
    modal.stage.innerHTML = "";

    var clone = targetEl.cloneNode(true);
    clone.removeAttribute("width");
    clone.removeAttribute("height");
    clone.style.objectFit = "";
    clone.style.filter = "";
    modal.stage.appendChild(clone);

    modal.mdl.open(opener || document.activeElement || null);
    modal.resetBaseWidth();
    modal.setZoomPct(100);
  }

  S.registerFeature("svg-zoom", { open: open });
})();
