(function () {
  "use strict";
  var S = window.__stochShell;
  if (!S) return;

  var STORAGE_KEY = "stoch-wargame-v1", MAX_LOG = 32, ARENA_ID_RE = /^a[1-8]$/;
  var ISO_RE = /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{1,3})?Z$/;
  var STATE_KEYS = ["instrument", "missingSlot", "l", "u", "c", "b", "r", "tts", "ttrEff", "nEff", "defect", "reversible", "govCorrupt", "vitalFloor", "govFloor", "tape", "site", "acceptThreshold", "bandWidth", "guard", "budget", "elapsed", "proposition", "stepIndex", "lethalOmission", "reopenSealed", "clocksMissing", "basinUnverified", "initiative", "metisFirewallBreached", "commitmentUnbonded"];
  var COUPLING_KEYS = ["tauLoopA", "tauLoopB", "tauDwellA", "basinTolB", "basinLoadB", "spilloverAToB"];
  var LOCKED_MSG = "Ex-post autopsy unlocks only after the trajectory is sealed — Reflexive Brake 4 forbids live Leontief scoring.";

  function hasUnsafeProtoKey(obj) {
    return !!obj && typeof obj === "object" && (Object.prototype.hasOwnProperty.call(obj, "__proto__") || Object.prototype.hasOwnProperty.call(obj, "constructor") || Object.prototype.hasOwnProperty.call(obj, "prototype"));
  }

  function sanitizeLog(raw) {
    if (!Array.isArray(raw)) return [];
    var out = [];
    for (var i = 0; i < raw.length && out.length < MAX_LOG; i++) {
      var e = raw[i];
      if (!e || typeof e !== "object" || Array.isArray(e) || hasUnsafeProtoKey(e)) continue;
      if (typeof e.id !== "string" || !ARENA_ID_RE.test(e.id)) continue;
      if (!Number.isInteger(e.turns) || e.turns < 0 || e.turns > 3) continue;
      var stop = e.earlyStop === "halt" || e.earlyStop === "absorbed" ? e.earlyStop : "";
      var at = typeof e.at === "string" && ISO_RE.test(e.at) ? e.at : "";
      out.push({ id: e.id, at: at, turns: e.turns, earlyStop: stop });
    }
    return out;
  }

  function readLog() { return sanitizeLog(S.readJson(STORAGE_KEY, [])); }
  function recordCompletion(entry) { var next = sanitizeLog([entry].concat(readLog())); S.writeJson(STORAGE_KEY, next); return next; }
  function isSafeInt(v) { return typeof v === "number" && Number.isSafeInteger(v); }
  function chip(text, cls) { return S.makeEl("span", "stoch-wg-chip" + (cls ? " " + cls : ""), null, text); }
  function toneForRegime(tag) { return tag === 0 ? "is-ok" : ((tag < 0 || tag === 4) ? "is-err" : "is-warn"); }
  function lockedMsg() { return S.mt("wgLockedMsg", LOCKED_MSG); }
  function renderLockedAutopsy(panel) { panel.innerHTML = ""; panel.appendChild(S.makeEl("p", "stoch-wg-brief", null, lockedMsg())); }
  function focusEl(el) { if (el && typeof el.focus === "function") el.focus(); }

  function mergeWargameOverlay(base, overlay) {
    if (!base || !overlay || typeof overlay !== "object" || Array.isArray(overlay) || hasUnsafeProtoKey(overlay)) return base;
    var out = Object.assign({}, base);
    if (typeof overlay.brakeNote === "string" && overlay.brakeNote.trim()) out.brakeNote = overlay.brakeNote;
    if (Array.isArray(base.arenas) && overlay.arenas && typeof overlay.arenas === "object" && !Array.isArray(overlay.arenas) && !hasUnsafeProtoKey(overlay.arenas)) {
      out.arenas = base.arenas.map(function (arena) {
        if (!arena || typeof arena !== "object") return arena;
        var ovA = Object.prototype.hasOwnProperty.call(overlay.arenas, arena.id) ? overlay.arenas[arena.id] : null;
        if (!ovA || typeof ovA !== "object" || Array.isArray(ovA) || hasUnsafeProtoKey(ovA)) return arena;
        var na = Object.assign({}, arena);
        ["title", "subtitle", "predicament"].forEach(function (fk) {
          if (typeof ovA[fk] === "string" && ovA[fk].trim()) na[fk] = ovA[fk];
        });
        if (Array.isArray(ovA.chapters) && ovA.chapters.length) na.chapters = ovA.chapters;
        if (Array.isArray(ovA.evidence) && ovA.evidence.length) na.evidence = ovA.evidence;
        if (Array.isArray(arena.turns) && Array.isArray(ovA.turns)) {
          na.turns = arena.turns.map(function (turn, tIdx) {
            var ovT = ovA.turns[tIdx];
            if (!ovT || typeof ovT !== "object" || Array.isArray(ovT) || hasUnsafeProtoKey(ovT)) return turn;
            var nt = Object.assign({}, turn);
            if (typeof ovT.title === "string" && ovT.title.trim()) nt.title = ovT.title;
            if (typeof ovT.situation === "string" && ovT.situation.trim()) nt.situation = ovT.situation;
            if (Array.isArray(turn.choices) && ovT.choices && typeof ovT.choices === "object" && !Array.isArray(ovT.choices) && !hasUnsafeProtoKey(ovT.choices)) {
              nt.choices = turn.choices.map(function (ch) {
                var ovC = ch && Object.prototype.hasOwnProperty.call(ovT.choices, ch.id) ? ovT.choices[ch.id] : null;
                if (!ovC || typeof ovC !== "object" || Array.isArray(ovC) || hasUnsafeProtoKey(ovC)) return ch;
                var nc = Object.assign({}, ch);
                ["label", "axis", "brief", "outcomeNote"].forEach(function (ck) {
                  if (typeof ovC[ck] === "string" && ovC[ck].trim()) nc[ck] = ovC[ck];
                });
                return nc;
              });
            }
            return nt;
          });
        }
        return na;
      });
    }
    return out;
  }

  function applyStateKeys(target, src) {
    if (!src || typeof src !== "object" || Array.isArray(src)) return true;
    if (hasUnsafeProtoKey(src)) return false;
    for (var i = 0; i < STATE_KEYS.length; i++) {
      var k = STATE_KEYS[i];
      if (!Object.prototype.hasOwnProperty.call(src, k)) continue;
      if (k === "guard") {
        if (Array.isArray(src.guard) && src.guard.length === 7 && src.guard.every(isSafeInt)) target.guard = src.guard.slice();
      } else if (isSafeInt(src[k])) target[k] = src[k];
    }
    return true;
  }

  function buildTurnState(base, patch) {
    var out = { guard: [0, 0, 0, 0, 0, 0, 0] };
    if (!applyStateKeys(out, base) || !applyStateKeys(out, patch)) return null;
    return out;
  }

  function buildCoupling(src) {
    if (!src || typeof src !== "object" || Array.isArray(src) || hasUnsafeProtoKey(src)) return null;
    var out = {};
    for (var i = 0; i < COUPLING_KEYS.length; i++) {
      var k = COUPLING_KEYS[i];
      if (!Object.prototype.hasOwnProperty.call(src, k) || !isSafeInt(src[k])) return null;
      out[k] = src[k];
    }
    return out;
  }

  function evaluateTurn(arena, curA, curB, choice, core) {
    if (!choice || typeof choice !== "object") return { err: "E_INVALID_CHOICE" };
    var nextA = buildTurnState(curA, choice.statePatch);
    if (!nextA) return { err: "E_UNSAFE_STATE" };
    try {
      if (arena && arena.mode === "bilateral") {
        var nextB = buildTurnState(curB || arena.baseOpponent, choice.opponentPatch);
        var coupling = buildCoupling(choice.coupling);
        if (!nextB || !coupling) return { err: "E_UNSAFE_STATE" };
        var bi = core.stepBilateral(nextA, nextB, coupling);
        if (!bi || bi.err !== undefined) return { nextA: nextA, nextB: nextB, mode: "bilateral", bilateral: bi || { err: -14 }, evalRes: null };
        return { nextA: nextA, nextB: nextB, mode: "bilateral", bilateral: bi, evalRes: core.evalState(nextA) };
      }
      return { nextA: nextA, nextB: null, mode: "single", bilateral: null, evalRes: core.evalState(nextA) };
    } catch (err) { return { err: (err && err.message) ? err.message : "E_CORE_THROW" }; }
  }

  function openWargame(opener) {
    var tm = S.createTabbedModal({
      id: "stoch-wargame-dialog", title: S.mt("wargameTitle", "Strategic Wargame · 8 Arenas"), cls: "stoch-wide-modal", opener: opener,
      tabs: [["arenas", S.mt("wgTabArenas", "1. Arenas (I–VIII)")], ["play", S.mt("wgTabPlay", "2. Play")], ["autopsy", S.mt("wgTabAutopsy", "3. Ex-Post Autopsy")]]
    });
    var mdl = tm.mdl, pArenas = tm.panels.arenas, pPlay = tm.panels.play, pAutopsy = tm.panels.autopsy;
    var playHead = S.makeEl("div", "stoch-wg-strip"), playBody = S.makeEl("div", "stoch-wg-choices");
    var liveEl = S.makeEl("div", "stoch-wg-brief stoch-wg-live", { role: "status", "aria-live": "polite" });
    var playAct = S.makeEl("div", "stoch-wg-strip");
    playBody.appendChild(S.makeEl("p", "stoch-wg-brief", null, S.mt("wgSelectArena", "Select an arena in tab 1 to begin.")));
    pPlay.appendChild(playHead); pPlay.appendChild(playBody); pPlay.appendChild(liveEl); pPlay.appendChild(playAct);
    var data = null, core = null, session = null;
    pArenas.textContent = S.mt("wgLoading", "Loading arenas and core...");
    renderLockedAutopsy(pAutopsy); mdl.open(opener);

    function renderArenas() {
      pArenas.innerHTML = "";
      if (!data || !Array.isArray(data.arenas)) return;
      if (data.brakeNote) pArenas.appendChild(S.makeEl("p", "stoch-comp-note", null, data.brakeNote));
      var doneMap = {}, grid = S.makeEl("div", "stoch-wg-grid");
      readLog().forEach(function (e) { doneMap[e.id] = (doneMap[e.id] || 0) + 1; });
      data.arenas.forEach(function (arena) {
        var card = S.makeEl("button", "stoch-wg-card", { type: "button", "data-arena-id": arena.id });
        var head = S.makeEl("div", "stoch-wg-strip");
        head.appendChild(S.makeEl("span", "stoch-wg-badge", null, S.mt("wgBookPrefix", "Book {v}", arena.book)));
        head.appendChild(S.makeEl("span", "stoch-wg-badge", null, arena.mode === "bilateral" ? S.mt("wgModeBilateral", "Bilateral A⊗B") : S.mt("wgModeSingle", "Single-Shot")));
        if (doneMap[arena.id]) head.appendChild(S.makeEl("span", "stoch-wg-badge is-sealed", null, S.mt("wgSealedCount", "Sealed ×{v}", doneMap[arena.id])));
        card.appendChild(head); card.appendChild(S.makeEl("strong", null, null, arena.title));
        card.appendChild(S.makeEl("span", "stoch-bm-local-note", null, arena.subtitle));
        card.appendChild(S.makeEl("span", null, null, arena.predicament));
        card.addEventListener("click", function () { startArena(arena); }); grid.appendChild(card);
      });
      pArenas.appendChild(grid);
    }

    function startArena(arena) {
      var baseA = buildTurnState(arena.baseState, null);
      var baseB = arena.mode === "bilateral" ? buildTurnState(arena.baseOpponent, null) : null;
      if (!baseA || (arena.mode === "bilateral" && !baseB)) return;
      session = { arena: arena, curA: baseA, curB: baseB, turnIdx: 0, triples: [], sealed: false, earlyStop: "", basinBreached: false, lastRes: null, lastNote: "", lastErr: null };
      renderLockedAutopsy(pAutopsy); renderPlay(true); tm.activate("play", true);
    }

    function renderLive() {
      liveEl.innerHTML = "";
      if (session.lastErr !== null) {
        liveEl.appendChild(chip(S.mt("wgErrPrefix", "Error {v}", session.lastErr), "is-err")); liveEl.appendChild(S.makeEl("p", "stoch-bm-local-note", null, S.mt("wgTurnNotAdv", "Turn not advanced. Review choice or restart."))); return;
      }
      if (!session.lastRes) { liveEl.appendChild(S.makeEl("span", "stoch-bm-local-note", null, S.mt("wgAwaitingDecision", "Awaiting turn decision. Live output shows only the per-step operator and accept verdict."))); return; }
      var res = session.lastRes, strip = S.makeEl("div", "stoch-wg-strip");
      if (res.mode === "bilateral" && res.bilateral) {
        var bi = res.bilateral;
        strip.appendChild(chip("stepBilateral(): " + bi.regimeA.name + " (" + bi.regimeA.payload0 + ")", toneForRegime(bi.regimeA.tag)));
        strip.appendChild(chip(S.mt("wgTempoA", "Tempo A: {v}", bi.tempoAdvantageA ? S.mt("wgTempoAdv", "advantage") : S.mt("wgTempoLag", "parity/lag")), bi.tempoAdvantageA ? "is-ok" : "is-warn"));
        strip.appendChild(chip(S.mt("wgChatterA", "Chatter A: {v}", bi.chatteringA ? S.mt("wgYes", "yes") : S.mt("wgNo", "no")), bi.chatteringA ? "is-err" : "is-ok"));
        strip.appendChild(chip(S.mt("wgBasinB", "Basin B: {v}", bi.basinBBreached ? S.mt("wgBasinBreached", "breached") : S.mt("wgBasinIntact", "intact")), bi.basinBBreached ? "is-err" : "is-ok"));
        strip.appendChild(chip(S.mt("wgOpponent", "Opponent: {v}", bi.regimeB.name), toneForRegime(bi.regimeB.tag)));
      } else if (res.evalRes) strip.appendChild(chip("step(): " + res.evalRes.regime + " (" + res.evalRes.payload0 + ")", toneForRegime(res.evalRes.rTag)));
      if (res.evalRes) strip.appendChild(chip("accept(): " + res.evalRes.verdict, res.evalRes.aTag === 0 ? "is-ok" : (res.evalRes.aTag === 1 ? "is-warn" : "is-err")));
      liveEl.appendChild(strip); if (session.lastNote) liveEl.appendChild(S.makeEl("p", "stoch-wg-brief", null, session.lastNote));
    }

    function renderPlay(moveFocus) {
      playHead.innerHTML = ""; playBody.innerHTML = ""; playAct.innerHTML = "";
      var arena = session.arena, total = arena.turns.length, shownTurn = Math.min(session.turnIdx + 1, total);
      playHead.appendChild(S.makeEl("strong", null, null, arena.title));
      playHead.appendChild(S.makeEl("span", "stoch-wg-badge" + (session.sealed ? " is-sealed" : ""), null, session.sealed ? S.mt("wgSealedProgress", "Sealed · {v}", session.triples.length + "/" + total) : S.mt("wgTurnProgress", "Turn {v}", shownTurn + "/" + total)));
      var restart = S.makeEl("button", "stoch-bm-mini-btn", { type: "button" }, S.mt("wgRestart", "Restart"));
      restart.addEventListener("click", function () { startArena(arena); }); playHead.appendChild(restart);
      var turn = arena.turns[Math.min(session.turnIdx, total - 1)];
      var turnHead = S.makeEl("p", "stoch-wg-brief", { tabindex: "-1" }, turn.title + " — " + turn.situation);
      playBody.appendChild(turnHead);
      turn.choices.forEach(function (ch, idx) {
        var btn = S.makeEl("button", "stoch-wg-choice", { type: "button", "data-choice-idx": String(idx) });
        if (session.sealed) btn.disabled = true;
        btn.appendChild(S.makeEl("strong", null, null, ch.label + " · " + ch.axis));
        btn.appendChild(S.makeEl("span", "stoch-bm-local-note", null, ch.brief));
        btn.addEventListener("click", function () { pickChoice(ch); }); playBody.appendChild(btn);
      });
      renderLive();
      var unseal = null;
      if (session.sealed) {
        var lbl = session.earlyStop === "halt" ? S.mt("wgEarlyHalt", "Early seal: AlgedonicHalt") : (session.earlyStop === "absorbed" ? S.mt("wgEarlyAbsorbed", "Early seal: Absorption") : S.mt("wgTrajComplete", "Trajectory complete"));
        playAct.appendChild(S.makeEl("span", "stoch-wg-badge is-sealed", null, lbl));
        unseal = S.makeEl("button", "stoch-quote-action-btn is-primary", { type: "button", "data-wg-action": "unseal" }, S.mt("wgUnsealBtn", "Unseal Ex-Post Autopsy"));
        unseal.addEventListener("click", function () {
          if (unseal.disabled) return;
          unseal.disabled = true; var reqSession = session; tm.activate("autopsy", true); pAutopsy.textContent = S.mt("wgLoadingAutopsy", "Loading autopsy...");
          S.loadModule("wargame-autopsy").then(function (mod) { if (session === reqSession) mod.renderAutopsy(pAutopsy, reqSession, core, mdl); })
            .catch(function () { if (session === reqSession) { unseal.disabled = false; pAutopsy.textContent = S.mt("wgAutopsyLoadErr", "Failed to load autopsy module."); } });
        });
        playAct.appendChild(unseal);
      }
      if (moveFocus) focusEl(session.sealed && unseal ? unseal : turnHead);
    }

    function pickChoice(ch) {
      if (!session || session.sealed || !core) return;
      var res = evaluateTurn(session.arena, session.curA, session.curB, ch, core);
      var bad = !ch || !ch.triple || !res || res.err !== undefined || (res.bilateral && res.bilateral.err !== undefined) || (res.evalRes && (res.evalRes.rTag < 0 || res.evalRes.aTag < 0));
      if (bad) {
        session.lastErr = (res && res.err !== undefined) ? res.err : ((res && res.bilateral && res.bilateral.err !== undefined) ? res.bilateral.err : ((res && res.evalRes && res.evalRes.rTag < 0) ? res.evalRes.rTag : ((res && res.evalRes && res.evalRes.aTag < 0) ? res.evalRes.aTag : "E_INVALID_CHOICE")));
        renderLive(); return;
      }
      session.lastErr = null; session.curA = res.nextA; session.curB = res.nextB; session.lastRes = res; session.lastNote = ch.outcomeNote || "";
      if (res.bilateral && res.bilateral.basinBBreached) session.basinBreached = true;
      session.triples.push({ e: ch.triple.e, v: ch.triple.v, g: ch.triple.g, theta: ch.triple.theta, absorbed: ch.triple.absorbed, reserve: ch.triple.reserve });
      session.turnIdx += 1;
      var isHalt = (res.evalRes && res.evalRes.rTag === 4) || (res.bilateral && res.bilateral.regimeA.tag === 4);
      var isAbs = ch.triple.absorbed === 1;
      if (session.turnIdx >= session.arena.turns.length || isHalt || isAbs) {
        session.sealed = true; session.earlyStop = isHalt ? "halt" : (isAbs ? "absorbed" : "");
        recordCompletion({ id: session.arena.id, at: new Date().toISOString(), turns: session.triples.length, earlyStop: session.earlyStop });
        renderArenas();
      }
      renderPlay(true);
    }

    var wgLang = typeof S.getCurrentLang === "function" ? S.getCurrentLang() : "en";
    var wgOverlayP = (wgLang && wgLang !== "en") ? S.fetchJson("wargame." + wgLang + ".json").catch(function () { return null; }) : Promise.resolve(null);
    Promise.all([S.fetchJson("wargame.json"), wgOverlayP, S.loadModule("wasm-lab").then(function (m) { return m.loadWasmCore(); })])
      .then(function (pair) { data = mergeWargameOverlay(pair[0], pair[1]); core = pair[2]; renderArenas(); })
      .catch(function (err) { pArenas.textContent = S.mt("wgLoadErr", "Unable to load Strategic Wargame: {v}", err && err.message ? err.message : "offline"); });
  }

  S.registerFeature("wargame", { openWargame: openWargame, buildTurnState: buildTurnState, evaluateTurn: evaluateTurn, sanitizeLog: sanitizeLog, mergeWargameOverlay: mergeWargameOverlay });
})();
