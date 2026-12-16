import { test } from "node:test";
import assert from "node:assert/strict";
import { readdir, readFile } from "node:fs/promises";
import { join } from "node:path";
import vm from "node:vm";
import { webcrypto } from "node:crypto";

import { ABI_VERSION, open, readDataEnd } from "./adapter.ts";
import { assertAbiError, loadWasmBytes, root, state } from "./test_support.ts";

const wasmBytes = await loadWasmBytes();

function uleb(n) {
  const out = [];
  let v = n >>> 0;
  do {
    let b = v & 0x7f;
    v >>>= 7;
    if (v !== 0) b |= 0x80;
    out.push(b);
  } while (v !== 0);
  return out;
}

function sleb32(n) {
  const out = [];
  let v = n | 0;
  for (;;) {
    const b = v & 0x7f;
    v >>= 7;
    const done = (v === 0 && (b & 0x40) === 0) || (v === -1 && (b & 0x40) !== 0);
    out.push(done ? b : b | 0x80);
    if (done) break;
  }
  return out;
}

function buildWasmWithDataSegments(segments) {
  const body = [...uleb(segments.length), ...segments.flat()];
  return new Uint8Array([
    0x00, 0x61, 0x73, 0x6d, 0x01, 0x00, 0x00, 0x00,
    11,
    ...uleb(body.length),
    ...body,
  ]);
}

// ---------------------------------------------------------------------------
// 1. Adapter / Core boundary & binary hardening tests
// ---------------------------------------------------------------------------

test("adapter enforces signed i64 bounds [-2^63, 2^63 - 1]", () => {
  const core = open(wasmBytes, ABI_VERSION);
  try {
    const minI64 = -(1n << 63n);
    const maxI64 = (1n << 63n) - 1n;
    assertAbiError(() => core.step(state({ l: minI64 - 1n })), "E_BIGINT_PRECISION");
    assertAbiError(() => core.step(state({ u: maxI64 + 1n })), "E_BIGINT_PRECISION");
    assertAbiError(
      () => core.diagnose([{ sEpi: maxI64 + 1n, sVital: 0n, sGov: 0n, thetaBasin: 0n, absorbed: 0, reserve: 0 }]),
      "E_BIGINT_PRECISION",
    );
  } finally {
    core.close();
  }
});

test("adapter enforces signed i32 integer bounds before setInt32", () => {
  const core = open(wasmBytes, ABI_VERSION);
  try {
    for (const bad of [1.5, Number.NaN, Number.POSITIVE_INFINITY, 2147483648, -2147483649]) {
      assertAbiError(() => core.step(state({ site: bad })), "E_INT32_RANGE");
    }
    assertAbiError(
      () => core.diagnose([{ sEpi: 0n, sVital: 0n, sGov: 0n, thetaBasin: 0n, absorbed: 0, reserve: 2147483648 }]),
      "E_INT32_RANGE",
    );
  } finally {
    core.close();
  }
});

test("close() marks instance closed and guards all operations against use-after-close", () => {
  const core = open(wasmBytes, ABI_VERSION);
  core.close();
  for (const fn of [
    () => core.reserve(1),
    () => core.step(state()),
    () => core.accept(state()),
    () => core.diagnose([]),
    () => core.digest(),
    () => core.digestHex(),
    () => core.memoryBytes(),
    () => core.exportNames(),
  ]) {
    assertAbiError(fn, "E_CLOSED");
  }
});

test("readDataEnd handles signed LEB128, passive segments, end opcode, and truncation", () => {
  // Active segment at offset 1024 (2-byte signed LEB128) length 10 -> 1034 -> align8 = 1040
  // Plus a passive segment (flag = 1) of length 5000 which must be skipped!
  const activeSeg = [0, 0x41, ...sleb32(1024), 0x0b, ...uleb(10), ...new Array(10).fill(0xaa)];
  const passiveSeg = [1, ...uleb(5000), ...new Array(5000).fill(0xbb)];
  const wasm = buildWasmWithDataSegments([activeSeg, passiveSeg]);
  assert.equal(readDataEnd(wasm), 1040);

  // Negative active offset via signed LEB128 (-1 = 0x7f) must be refused
  const negSeg = [0, 0x41, ...sleb32(-1), 0x0b, ...uleb(4), 1, 2, 3, 4];
  assertAbiError(() => readDataEnd(buildWasmWithDataSegments([negSeg])), "E_ARENA_BASE");

  // Missing trailing 0x0b end opcode must be refused
  const missingEnd = [0, 0x41, ...sleb32(16), 0x00, ...uleb(4), 1, 2, 3, 4];
  assertAbiError(() => readDataEnd(buildWasmWithDataSegments([missingEnd])), "E_ARENA_BASE");

  // Truncated binary must throw E_ARENA_BASE
  assertAbiError(() => readDataEnd(wasm.slice(0, 12)), "E_ARENA_BASE");
  assertAbiError(() => readDataEnd(new Uint8Array([0, 1, 2])), "E_ARENA_BASE");
});

// ---------------------------------------------------------------------------
// 2. Browser module security & regression tests
// ---------------------------------------------------------------------------

function makeShellSandbox(extraWindow = {}) {
  const features = {};
  const noop = () => {};
  const makeNode = (tag = "div", initAttrs = {}, onRemove = noop) => {
    const attrs = new Map(Object.entries(initAttrs));
    return {
      tagName: tag.toUpperCase(),
      nodeType: 1,
      children: [],
      childNodes: [],
      style: {},
      classList: { add: noop, remove: noop, toggle: noop, contains: () => false },
      get attributes() {
        return [...attrs.entries()].map(([name, value]) => ({ name, value }));
      },
      setAttribute(k, v) { attrs.set(k, String(v)); },
      getAttribute: (k) => attrs.get(k) ?? null,
      removeAttribute: (k) => attrs.delete(k),
      remove: () => onRemove(tag),
      appendChild(c) {
        this.children.push(c);
        this.childNodes.push(c);
        return c;
      },
      addEventListener: noop,
      querySelectorAll: () => [],
      querySelector: () => null,
      closest: () => null,
      cloneNode() { return makeNode(tag); },
    };
  };
  const doc = {
    documentElement: { getAttribute: () => "ltr" },
    body: makeNode("body"),
    querySelector: () => null,
    querySelectorAll: () => [],
    getElementById: () => null,
    addEventListener: noop,
    createElement: (t) => makeNode(t),
    createTextNode: (t) => ({ nodeType: 3, nodeValue: t }),
    createRange: () => ({
      startNode: null,
      startOffset: 0,
      endNode: null,
      endOffset: 0,
      setStart(n, o) { this.startNode = n; this.startOffset = o; },
      setEnd(n, o) { this.endNode = n; this.endOffset = o; },
    }),
    createTreeWalker: () => ({ nextNode: () => null }),
  };
  const shell = {
    getCurrentLang: () => "en",
    getCurrentPageFile: () => "01-decisions.html",
    getSiteRoot: () => "/book/",
    mt: (_k, fb) => fb,
    makeEl: (t) => makeNode(t),
    svgEl: (t) => makeNode(t),
    bytesToHex: (buf) => Buffer.from(buf).toString("hex"),
    isEditableTarget: () => false,
    isAnyDialogOpen: () => false,
    closeAllMenus: noop,
    announceStatus: noop,
    onMathReady: noop,
    getMathItems: () => [],
    fetchJson: () => Promise.resolve({}),
    registerFeature(name, api) {
      features[name] = api;
    },
  };
  const win = {
    __stochShell: shell,
    localStorage: { getItem: () => null, setItem: noop, removeItem: noop },
    addEventListener: noop,
    location: { protocol: "https:", origin: "https://stochology.org", pathname: "/01-decisions.html" },
    ...extraWindow,
  };
  const ctx = vm.createContext({
    window: win,
    document: doc,
    navigator: {},
    NodeFilter: { SHOW_TEXT: 4, FILTER_ACCEPT: 1, FILTER_REJECT: 2 },
    URL,
    Promise,
    JSON,
    TextEncoder,
    TextDecoder,
    btoa,
    atob,
    setTimeout: () => 0,
    clearTimeout: () => {},
  });
  return { ctx, doc, features, makeNode };
}

async function loadModule(relPath, featureName, extraWindow = {}, setupDoc = null) {
  const code = await readFile(join(root, relPath), "utf8");
  const { ctx, doc, features, makeNode } = makeShellSandbox(extraWindow);
  if (setupDoc) setupDoc(doc, makeNode);
  vm.runInContext(code, ctx);
  const api = features[featureName];
  assert.ok(api, `missing registered feature ${featureName}`);
  return { api, code, doc, makeNode };
}

test("quote-bookmarks.js rejects unsafe import records and URLs and maps full UTF-16 ranges", async () => {
  // Provide a multi-node <main> with messy whitespace and > 120-char quote for locateQuoteRangeInMain
  const t1 = { nodeType: 3, nodeValue: "  Alpha   beta\n\tgamma ", parentElement: { closest: () => null, tagName: "P" } };
  const longTail = "delta epsilon zeta eta theta iota kappa lambda mu nu xi omicron pi rho sigma tau upsilon phi chi psi omega end.";
  const t2 = { nodeType: 3, nodeValue: longTail, parentElement: { closest: () => null, tagName: "P" } };
  const mainMock = { tagName: "MAIN" };
  t1.parentElement.parentElement = mainMock;
  t2.parentElement.parentElement = mainMock;
  const nodes = [t1, t2];
  let cursor = 0;
  const { api: qb } = await loadModule("theme/modules/quote-bookmarks.js", "quote-bookmarks", {}, (doc) => {
    doc.querySelector = (sel) => (sel === "main" ? mainMock : null);
    doc.createTreeWalker = () => ({ nextNode: () => nodes[cursor++] ?? null });
  });

  const { sanitizeImportedRecord, bmHref, locateQuoteRangeInMain } = qb;

  assert.equal(sanitizeImportedRecord({ id: "1", type: "page", lang: "en", pageFile: "01-x.html", fragment: "#s1" }, "bm")?.pageFile, "01-x.html");
  assert.equal(sanitizeImportedRecord({ id: "1", type: "page", lang: "xx", pageFile: "01-x.html" }, "bm"), null);
  assert.equal(sanitizeImportedRecord({ id: "1", type: "page", lang: "toString", pageFile: "01-x.html" }, "bm"), null);
  assert.equal(sanitizeImportedRecord({ id: "1", type: "page", lang: "en", pageFile: "javascript:alert(1)" }, "bm"), null);
  assert.equal(sanitizeImportedRecord({ id: "1", type: "page", lang: "en", pageFile: "//evil.com/a.html" }, "bm"), null);
  assert.equal(sanitizeImportedRecord({ id: "1", type: "page", lang: "en", pageFile: "01-x.html", fragment: "javascript:alert(1)" }, "bm"), null);
  assert.equal(sanitizeImportedRecord({ id: "1", type: "page", lang: "en", pageFile: "01-x.html", fragment: "#bad<script>" }, "bm"), null);
  assert.ok(sanitizeImportedRecord({ id: "1", type: "quote", lang: "pt-BR", pageFile: "01-x.html", fragment: "#:~:text=alpha,omega" }, "bm"));

  assert.equal(sanitizeImportedRecord({ id: "a1", title: "T", sites: ["T1"], sha256: "a".repeat(64), anchors: ["x"] }, "autopsy")?.id, "a1");
  assert.equal(sanitizeImportedRecord({ id: "a1", title: "T", sha256: "a".repeat(64) }, "autopsy"), null);
  assert.equal(sanitizeImportedRecord({ id: "a1", title: "T", sites: ["T1"], sha256: "not-hex" }, "autopsy"), null);
  assert.equal(sanitizeImportedRecord({ id: "a1", title: "T", sites: ["T1"], sha256: "", anchors: [123] }, "autopsy"), null);
  assert.equal(sanitizeImportedRecord({ id: "a1", title: "T", sites: ["T1"], sha256: "", room: "constructor" }, "autopsy"), null);
  assert.equal(sanitizeImportedRecord({ id: "a1", title: "T", sites: ["T1"], sha256: "", falsifiers: ["toString"] }, "autopsy"), null);
  assert.equal(sanitizeImportedRecord({ id: "a1", title: "T", sites: ["T1"], sha256: "", refusals: ["valueOf"] }, "autopsy"), null);

  assert.equal(bmHref({ lang: "bad", pageFile: "javascript:alert(1)", fragment: "//evil" }), "/book/index.html");
  assert.equal(bmHref({ lang: "pt-BR", pageFile: "41-triad.html", fragment: "#sec-1" }), "/book/pt-BR/41-triad.html#sec-1");

  const fullQuote = "Alpha beta gamma " + longTail;
  const rng = locateQuoteRangeInMain(fullQuote);
  assert.ok(rng, "must locate full >120 char quote without 96-char cap");
  assert.equal(rng.startNode, t1);
  assert.equal(rng.startOffset, 2); // skips leading two spaces in raw UTF-16!
  assert.equal(rng.endNode, t2);
  assert.equal(rng.endOffset, longTail.length);
});

test("anagnorisis.js returns null from sha256Hex when WebCrypto is unavailable", async () => {
  const { api: anag, code } = await loadModule("theme/modules/anagnorisis.js", "anagnorisis", { crypto: undefined });
  const hash = await anag.sha256Hex("test-payload");
  assert.equal(hash, null);
  assert.match(code, /Unverifiable \(WebCrypto unavailable\)/);
});

test("scholar-tools.js sanitizeHtmlFragment strips scripts, iframes, on* attrs, javascript: URLs, and id", async () => {
  const { api: st, code, makeNode } = await loadModule("theme/modules/scholar-tools.js", "scholar-tools");

  const removed = [];
  const onRemove = (tag) => removed.push(tag);
  const badScript = makeNode("script", {}, onRemove);
  const badIframe = makeNode("iframe", {}, onRemove);
  const badStyle = makeNode("style", {}, onRemove);
  const badLink = makeNode("a", { id: "dup", href: "java\tscript:alert(1)", onclick: "evil()" });
  const badDataHtml = makeNode("a", { href: "data:text/html,<script>alert(1)</script>" });
  const badDataB64 = makeNode("iframe", { src: "data:text/html;base64,PHNjcmlwdD4=" });
  const badDataSvg = makeNode("img", { src: "data:image/svg+xml,<svg onload=alert(1)/>" });
  const goodImg = makeNode("img", { src: "data:image/png;base64,iVBORw0KGgo=" });
  const goodLink = makeNode("a", { id: "sec", href: "https://stochology.org", onerror: "x()" });
  const rootNode = {
    cloneNode: () => ({
      querySelectorAll: (sel) =>
        sel.indexOf("script") !== -1 ? [badScript, badIframe, badStyle] : [badLink, badDataHtml, badDataB64, badDataSvg, goodImg, goodLink],
    }),
  };

  st.sanitizeHtmlFragment(rootNode);
  assert.equal(removed.length, 3);
  assert.equal(badLink.getAttribute("href"), null);
  assert.equal(badLink.getAttribute("onclick"), null);
  assert.equal(badLink.getAttribute("id"), null);
  assert.equal(badDataHtml.getAttribute("href"), null);
  assert.equal(badDataB64.getAttribute("src"), null);
  assert.equal(badDataSvg.getAttribute("src"), null);
  assert.equal(goodImg.getAttribute("src"), "data:image/png;base64,iVBORw0KGgo=");
  assert.equal(goodLink.getAttribute("href"), "https://stochology.org");
  assert.equal(goodLink.getAttribute("onerror"), null);
  assert.equal(goodLink.getAttribute("id"), null);
  assert.equal(code.includes("127.0.0.1:8088"), false);
  assert.equal(code.includes("Cockpit Hub"), false);
});

test("scholar-tools.js openVoice pause/resume cancels and resumes from boundary offset without relying on speechSynthesis.pause", async () => {
  const code = await readFile(join(root, "theme/modules/scholar-tools.js"), "utf8");
  const features = {};
  const listeners = new Map();
  const makeNode = (tag, cls = "", attrs = {}, text = "") => {
    const attrMap = new Map(Object.entries(attrs || {}));
    const classes = new Set(cls ? cls.split(/\s+/) : []);
    const evs = new Map();
    const node = {
      tagName: tag.toUpperCase(),
      className: cls || "",
      textContent: text || "",
      hidden: false,
      disabled: false,
      style: {},
      value: "",
      children: [],
      classList: {
        add: (c) => classes.add(c),
        remove: (c) => classes.delete(c),
      },
      _classes: classes,
      setAttribute: (k, v) => attrMap.set(k, String(v)),
      getAttribute: (k) => attrMap.get(k) ?? null,
      appendChild: (c) => {
        node.children.push(c);
        return c;
      },
      addEventListener: (t, fn) => evs.set(t, fn),
      _fire: (t) => evs.get(t)(),
      querySelectorAll: () => [],
      querySelector: () => null,
    };
    return node;
  };
  const p1 = makeNode("p", "", {}, "First paragraph for reading test.");
  const p2 = makeNode("p", "", {}, "Second paragraph follows.");
  const paras = [p1, p2];
  const body = makeNode("body");
  const spoken = [];
  let cancelCount = 0;
  let resumeCount = 0;
  const speechMock = {
    paused: false,
    pending: true,
    speaking: false,
    cancel() { cancelCount++; },
    resume() { resumeCount++; speechMock.paused = false; },
    speak(u) { spoken.push(u); },
  };
  class MockUtterance {
    constructor(text) {
      this.text = text;
      this.lang = "";
      this.rate = 1;
    }
  }
  const win = {
    __stochShell: {
      getCurrentLang: () => "en",
      getCurrentPageFile: () => "01-decisions.html",
      mt: (_k, fb) => fb,
      makeEl: makeNode,
      normalizeMathText: (s) => s,
      extractRenderedText: (el) => el.textContent,
      onMathReady: () => {},
      registerFeature(name, api) { features[name] = api; },
    },
    speechSynthesis: speechMock,
    SpeechSynthesisUtterance: MockUtterance,
    localStorage: { getItem: () => null },
    addEventListener: (t, fn) => listeners.set(t, fn),
    location: { pathname: "/01-decisions.html" },
  };
  const ctx = vm.createContext({
    window: win,
    document: {
      body,
      querySelector: (sel) => (sel === "main" ? { querySelectorAll: () => paras } : null),
      querySelectorAll: (sel) => (sel.includes("stoch-voice-active") ? paras.filter((n) => n._classes.has("stoch-voice-active")) : []),
      addEventListener: () => {},
    },
    SpeechSynthesisUtterance: MockUtterance,
    Promise,
    RegExp,
    Array,
    parseFloat,
  });
  vm.runInContext(code, ctx);
  features["scholar-tools"].openVoice();

  const dock = body.children[0];
  const [controlsRow, progressBar] = dock.children;
  const [statusEl, prevBtn, playBtn, nextBtn, spdSel, stopBtn] = controlsRow.children;
  const fillEl = progressBar.children[0];
  assert.equal(spoken.length, 1);
  assert.equal(spoken[0].text, "First paragraph for reading test.");
  assert.equal(statusEl.textContent, "1/2");
  assert.equal(prevBtn.disabled, true);
  assert.equal(nextBtn.disabled, false);
  assert.equal(fillEl.style.inlineSize, "50%");
  assert.equal(playBtn.textContent, "Pause");
  assert.equal(playBtn.getAttribute("aria-pressed"), "false");
  assert.equal(p1._classes.has("stoch-voice-active"), true);

  // Simulate word boundary at offset 15 (" for reading test."), then click Pause while pending=true & speaking=false
  spoken[0].onboundary({ charIndex: 15 });
  playBtn._fire("click");
  assert.equal(cancelCount, 2);
  assert.equal(playBtn.textContent, "Resume");
  assert.equal(playBtn.getAttribute("aria-pressed"), "true");
  assert.equal(dock.hidden, false);
  assert.equal(p1._classes.has("stoch-voice-active"), true);

  // Stale async error/end from the canceled utterance while paused must not advance queue
  spoken[0].onerror({ error: "canceled" });
  spoken[0].onend();
  assert.equal(spoken.length, 1);

  // Changing speed while paused must NOT auto-resume playback
  spdSel.value = "1.45";
  spdSel._fire("change");
  assert.equal(spoken.length, 1);

  // Resume (with wedged native speechMock.paused=true) clears paused state and slices leading whitespace -> offset 16
  speechMock.paused = true;
  playBtn._fire("click");
  assert.equal(resumeCount, 1);
  assert.equal(playBtn.textContent, "Pause");
  assert.equal(playBtn.getAttribute("aria-pressed"), "false");
  assert.equal(spoken.length, 2);
  assert.equal(spoken[1].text, "for reading test.");
  assert.equal(spoken[1].rate, 1.45);

  // Boundary + speed change while playing continues from offset 16 + 4 = 20 ("reading test.")
  spoken[1].onboundary({ charIndex: 4 });
  spdSel.value = "1.2";
  spdSel._fire("change");
  assert.equal(spoken.length, 3);
  assert.equal(spoken[2].text, "reading test.");
  assert.equal(spoken[2].rate, 1.2);

  // Natural completion advances to second paragraph cleanly
  spoken[2].onend();
  assert.equal(spoken.length, 4);
  assert.equal(spoken[3].text, "Second paragraph follows.");
  assert.equal(statusEl.textContent, "2/2");
  assert.equal(p1._classes.has("stoch-voice-active"), false);
  assert.equal(p2._classes.has("stoch-voice-active"), true);

  // Autoplay / fatal / undefined synthesis errors pause cleanly without burning through queue
  spoken[3].onerror({ error: "not-allowed" });
  assert.equal(spoken.length, 4);
  assert.equal(dock.hidden, false);
  assert.equal(playBtn.textContent, "Resume");
  assert.equal(playBtn.getAttribute("aria-pressed"), "true");
  assert.equal(statusEl.textContent, "2/2");

  // Resume then Gecko-style undefined error event also pauses cleanly
  playBtn._fire("click");
  assert.equal(spoken.length, 5);
  spoken[4].onerror({});
  assert.equal(spoken.length, 5);
  assert.equal(dock.hidden, false);
  assert.equal(playBtn.textContent, "Resume");
  assert.equal(playBtn.getAttribute("aria-pressed"), "true");
  assert.equal(statusEl.textContent, "2/2");
  assert.equal(fillEl.style.inlineSize, "100%");
  assert.equal(prevBtn.disabled, false);
  assert.equal(nextBtn.disabled, true);

  // Prev while paused moves back to paragraph 1 without auto-playing, then Next resumes cleanly when unpaused
  prevBtn._fire("click");
  assert.equal(statusEl.textContent, "1/2");
  assert.equal(fillEl.style.inlineSize, "50%");
  assert.equal(prevBtn.disabled, true);
  assert.equal(nextBtn.disabled, false);
  assert.equal(spoken.length, 5);
  playBtn._fire("click");
  assert.equal(spoken.length, 6);
  assert.equal(spoken[5].text, "First paragraph for reading test.");
  nextBtn._fire("click");
  assert.equal(spoken.length, 7);
  assert.equal(spoken[6].text, "Second paragraph follows.");
  assert.equal(statusEl.textContent, "2/2");

  // Stop cancels speech, hides dock, clears highlight, and resets button state
  stopBtn._fire("click");
  assert.equal(dock.hidden, true);
  assert.equal(p2._classes.has("stoch-voice-active"), false);
  assert.equal(playBtn.textContent, "Pause");
  assert.equal(playBtn.getAttribute("aria-pressed"), "false");
  assert.equal(typeof listeners.get("pagehide"), "function");
});

test("i18n.js provides complete non-empty 12-language parity for every S.mt() key used across theme/modules/*.js", async () => {
  const modDir = join(root, "theme/modules");
  const i18nCode = await readFile(join(modDir, "i18n.js"), "utf8");
  const ctx = vm.createContext({ window: {} });
  vm.runInContext(i18nCode, ctx);
  const dict = ctx.window.__stochI18n;
  const expectedLangs = ["en", "pt-BR", "es", "zh-CN", "hi", "ru", "ar", "af", "fr", "it", "de", "ja"];
  assert.deepEqual(Object.keys(dict).sort(), [...expectedLangs].sort());

  const enKeys = Object.keys(dict.en).sort();
  for (const lang of expectedLangs) {
    assert.deepEqual(Object.keys(dict[lang]).sort(), enKeys, `key set mismatch for ${lang}`);
    for (const k of enKeys) {
      assert.equal(typeof dict[lang][k], "string", `${lang}.${k} must be a string`);
      assert.ok(dict[lang][k].trim().length > 0, `${lang}.${k} must be non-empty`);
    }
  }

  const jsFiles = (await readdir(modDir)).filter((f) => f.endsWith(".js"));
  const usedKeys = new Set();
  for (const file of jsFiles) {
    const src = await readFile(join(modDir, file), "utf8");
    for (const m of src.matchAll(/\bS\.mt\(\s*["']([A-Za-z0-9_]+)["']/g)) {
      usedKeys.add(m[1]);
    }
  }
  assert.ok(usedKeys.size >= 250, `expected >= 250 S.mt keys, found ${usedKeys.size}`);
  for (const k of usedKeys) {
    for (const lang of expectedLangs) {
      assert.ok(dict[lang][k] && dict[lang][k].trim().length > 0, `missing i18n key ${lang}.${k}`);
    }
  }

  for (const k of ["atlasAllSites", "wasmTabProbe", "provTabLean", "anagSealBtn", "colExportMd", "voicePause"]) {
    assert.notEqual(dict["pt-BR"][k], dict.en[k], `expected pt-BR translation for ${k}`);
  }
});

test("sw.js routes /assets/stoch_abi.wasm via MUTABLE_ASSET_RE and returns 503 when offline.html missing", async () => {
  const swCode = await readFile(join(root, "theme/pwa/sw.js"), "utf8");
  const listeners = {};
  const ctx = vm.createContext({
    self: {
      location: { origin: "https://stochology.org" },
      registration: { scope: "https://stochology.org/" },
      addEventListener: (type, fn) => { listeners[type] = fn; },
      clients: { matchAll: async () => [], claim: async () => {} },
    },
    caches: {
      open: async () => ({
        match: async () => undefined,
        put: async () => {},
        keys: async () => [],
      }),
      keys: async () => [],
      delete: async () => true,
    },
    fetch: () => Promise.reject(new Error("offline")),
    Response: class MockResponse {
      constructor(body, init = {}) {
        this.body = body;
        this.status = init.status ?? 200;
      }
    },
    Request: class MockRequest {
      constructor(url) { this.url = url; }
    },
    URL,
    Promise,
    RegExp,
  });
  vm.runInContext(swCode, ctx);

  const mutableRe = vm.runInContext("MUTABLE_ASSET_RE", ctx);
  assert.equal(mutableRe.test("/assets/stoch_abi.wasm"), true);
  assert.equal(mutableRe.test("/pt-BR/assets/stoch_abi.wasm"), true);
  assert.equal(mutableRe.test("/assets/modules/atlas.js"), true);

  let responded = null;
  listeners.fetch({
    request: {
      method: "GET",
      mode: "navigate",
      url: "https://stochology.org/01-chapter.html",
      headers: { has: () => false, get: () => "text/html" },
    },
    respondWith(p) { responded = p; },
    waitUntil: () => {},
  });
  const res = await responded;
  assert.equal(res.status, 503);
});

// ---------------------------------------------------------------------------
// 3. Interactive Companion (anagnorisis.js & quote-bookmarks.js capsule) tests
// ---------------------------------------------------------------------------

const plain = (v) => JSON.parse(JSON.stringify(v));
const sampleCapsule = (patch = {}) => ({
  schema: "stoch-capsule-v1",
  id: "aut-42",
  room: "S4",
  caseId: "SEPSIS-2021",
  alias: "Clinician A — Δ",
  title: "Early alert frame",
  p1: "Bedside margin",
  p2: "Alert fatigue & prevalence",
  p3: "Escalation governance",
  sites: ["T2", "T3", "T6"],
  falsifiers: ["F1", "F3"],
  refusals: ["R1", "CARE"],
  indicatorFold: {
    csvSha256: "A".repeat(64),
    steps: 3,
    bindingAxis: "S_vital",
    absorbed: false,
    sEpi: 650000,
    sVital: "180000",
    sGov: "700000",
    thetaBasin: "320000",
    ruinStep: "-1",
    terminalReserve: "22",
  },
  sealedAt: "2026-12-13T00:00:00.000Z",
  sha256: "B".repeat(64),
  reopenings: [{ at: "2026-12-13T01:00:00.000Z", note: "New trace", sha256: "C".repeat(64) }],
  ...patch,
});

test("anagnorisis.js parseIndicatorCsv scales decimals, preserves millionths, maps missing to -1, and enforces bounds/caps", async () => {
  const { api: anag } = await loadModule("theme/modules/anagnorisis.js", "anagnorisis");
  const { parseIndicatorCsv } = anag;

  // CSV with decimals, integer millionths, missing variants, absorbed/reserve, BOM
  const csv =
    "\uFEFFStep,Label,S_EPI,s_vital,S_GOV,theta_basin,absorbed,reserve\n" +
    "0,nominal,0.75,500000,1.0,0.625,0,120\n" +
    "1,\"offload, step\",,NA,-1,null,true,-5\n" +
    "2,zero_ok,0,0.0,1e-3,n/a,no,NA\n";
  const res = parseIndicatorCsv(csv);
  assert.equal(res.ok, true);
  assert.equal(res.triples.length, 3);
  assert.deepEqual(plain(res.triples[0]), { e: 750000, v: 500000, g: 1000000, theta: 625000, absorbed: 0, reserve: 120 });
  assert.deepEqual(plain(res.triples[1]), { e: -1, v: -1, g: -1, theta: -1, absorbed: 1, reserve: -5 });
  assert.deepEqual(plain(res.triples[2]), { e: 0, v: 0, g: 1000, theta: -1, absorbed: 0, reserve: 0 });
  assert.match(res.normalizedCsv, /"offload, step"/);

  // TSV support
  const tsv = "step\tlabel\ts_epi\ts_vital\ts_gov\ttheta_basin\tabsorbed\treserve\n0\ttsv_row\t0.5\t0.6\t0.7\t0.8\t0\t10\n";
  const tsvRes = parseIndicatorCsv(tsv);
  assert.equal(tsvRes.ok, true);
  assert.deepEqual(plain(tsvRes.triples[0]), { e: 500000, v: 600000, g: 700000, theta: 800000, absorbed: 0, reserve: 10 });

  // NaN / non-numeric / out-of-range / invalid absorbed / reserve rejections
  for (const badCsv of [
    "s_epi,s_vital,s_gov,theta_basin\nNaN,0.5,0.5,0.5",
    "s_epi,s_vital,s_gov,theta_basin\nInfinity,0.5,0.5,0.5",
    "s_epi,s_vital,s_gov,theta_basin\n1.01,0.5,0.5,0.5",
    "s_epi,s_vital,s_gov,theta_basin\n-0.01,0.5,0.5,0.5",
    "s_epi,s_vital,s_gov,theta_basin\n-2,0.5,0.5,0.5",
    "s_epi,s_vital,s_gov,theta_basin\n1000001,0.5,0.5,0.5",
    "s_epi,s_vital,s_gov,theta_basin,absorbed\n0.5,0.5,0.5,0.5,maybe",
    "s_epi,s_vital,s_gov,theta_basin,reserve\n0.5,0.5,0.5,0.5,1.5",
    "s_epi,s_vital,s_gov\n0.5,0.5,0.5",
  ]) {
    assert.equal(parseIndicatorCsv(badCsv).ok, false);
  }

  // Row cap: 256 accepted, 257 rejected
  const hdr = "s_epi,s_vital,s_gov,theta_basin\n";
  const row = "0.5,0.5,0.5,0.5\n";
  assert.equal(parseIndicatorCsv(hdr + row.repeat(256)).ok, true);
  const tooManyRows = parseIndicatorCsv(hdr + row.repeat(257));
  assert.equal(tooManyRows.ok, false);
  assert.match(tooManyRows.error, /256/);

  // Size cap: > 128 KiB rejected
  const big = parseIndicatorCsv(hdr + "0.5,0.5,0.5,0.5\n".padEnd(128 * 1024 + 50, " "));
  assert.equal(big.ok, false);
  assert.match(big.error, /128 KiB/);
});

test("anagnorisis.js sanitizeCapsule & decodeShareCode validate schemas, enums, sha256, size caps, and prototype keys", async () => {
  const { api: anag } = await loadModule("theme/modules/anagnorisis.js", "anagnorisis");
  const { sanitizeCapsule, encodeShareCode, decodeShareCode } = anag;

  const validCap = sampleCapsule();
  const clean = sanitizeCapsule(validCap);
  assert.ok(clean);
  assert.equal(clean.sha256, "b".repeat(64));
  assert.equal(clean.indicatorFold.csvSha256, "a".repeat(64));
  assert.equal(clean.indicatorFold.sEpi, "650000");

  // Share code round-trip with UTF-8
  const code = encodeShareCode(validCap);
  assert.ok(code && code.startsWith("STOCH1:"));
  const decoded = decodeShareCode(code);
  assert.deepEqual(decoded, clean);

  // Enum & format rejections
  for (const patch of [
    { room: "S9" },
    { sites: ["T9"] },
    { falsifiers: ["F9"] },
    { refusals: ["R9"] },
    { refusals: ["toString"] },
    { sha256: "z".repeat(64) },
    { schema: "evil-v99" },
    { indicatorFold: { ...validCap.indicatorFold, steps: 257 } },
  ]) {
    assert.equal(sanitizeCapsule({ ...validCap, ...patch }), null);
  }

  // Prototype pollution key rejection (top-level, fold, reopenings, and inside share code)
  const protoTop = JSON.parse('{"schema":"stoch-capsule-v1","id":"x","title":"t","sites":["T1"],"sha256":"","__proto__":{"polluted":true}}');
  assert.equal(sanitizeCapsule(protoTop), null);
  assert.equal(sanitizeCapsule({ ...validCap, constructor: {} }), null);
  assert.equal(sanitizeCapsule({ ...validCap, prototype: {} }), null);
  const protoFold = JSON.parse('{"csvSha256":"","steps":1,"bindingAxis":"S_epi","absorbed":false,"sEpi":1,"sVital":1,"sGov":1,"thetaBasin":1,"ruinStep":-1,"terminalReserve":0,"__proto__":{}}');
  assert.equal(sanitizeCapsule({ ...validCap, indicatorFold: protoFold }), null);
  const protoReopen = JSON.parse('{"at":"2026-01-01","note":"n","constructor":{}}');
  assert.equal(sanitizeCapsule({ ...validCap, reopenings: [protoReopen] }), null);

  const b64Proto = Buffer.from(JSON.stringify(protoTop), "utf8").toString("base64url");
  assert.equal(decodeShareCode("STOCH1:" + b64Proto), null);

  // Share code size cap (> 32 KiB) & malformed inputs
  for (const bad of ["STOCH1:" + "A".repeat(32 * 1024), "BADPREFIX:e30", "STOCH1:!!!invalid!!!", 12345]) {
    assert.equal(decodeShareCode(bad), null);
  }
});

test("anagnorisis.js analyzeCollectiveRoom partitions sites, preserves minority dissent & shelters, with zero scalar scores", async () => {
  const { api: anag } = await loadModule("theme/modules/anagnorisis.js", "anagnorisis");
  const { analyzeCollectiveRoom } = anag;

  const capsules = [
    { schema: "stoch-capsule-v1", id: "c1", alias: "Nurse A", sites: ["T1", "T2", "T3"], falsifiers: ["F1", "F3"], refusals: ["R1"] },
    { schema: "stoch-capsule-v1", id: "c2", alias: "Engineer B", sites: ["T1", "T3"], falsifiers: ["F1"], refusals: ["R2"] },
    { schema: "stoch-capsule-v1", id: "c3", alias: "Elder C", sites: ["T1", "T4"], falsifiers: ["F2", "F3"], refusals: ["CARE", "FPIC"] },
    // Unrevealed commit must be excluded from capsule analysis
    { schema: "stoch-commit-v1", id: "c4", alias: "Pending D", sha256: "d".repeat(64) },
  ];

  const out = plain(analyzeCollectiveRoom(capsules));
  assert.equal(out.count, 3);
  assert.deepEqual(out.shared, ["T1"]);
  assert.deepEqual(out.blindSpots, ["T5", "T6", "T7"]);

  const bySite = Object.fromEntries(out.contested.map((c) => [c.site, c]));
  assert.deepEqual(bySite.T2.minority, ["Nurse A"]);
  assert.deepEqual(bySite.T3.minority, ["Elder C"]);
  assert.deepEqual(bySite.T4.minority, ["Elder C"]);

  assert.deepEqual(out.falsifierCounts, { F1: 2, F2: 1, F3: 2, F4: 0, F5: 0 });
  assert.deepEqual(out.refusalAlerts, [
    { code: "CARE", participants: ["Elder C"] },
    { code: "FPIC", participants: ["Elder C"] },
    { code: "R1", participants: ["Nurse A"] },
  ]);

  // Zero scalar scores / aggregate ratings
  for (const forbidden of ["score", "average", "mean", "rating", "rank", "grade", "totalScore"]) {
    assert.equal(forbidden in out, false);
  }
});

test("anagnorisis.js canonicalPayload + WebCrypto SHA-256 commit-reveal verification & legacy v1 compatibility", async () => {
  const { api: anag } = await loadModule("theme/modules/anagnorisis.js", "anagnorisis", { crypto: webcrypto, TextEncoder });
  const { canonicalPayload, sha256Hex, sanitizeCapsule, encodeShareCode, decodeShareCode } = anag;

  // Legacy v1 compatibility: ignores unrelated fields and keeps exact 6-key canonical JSON
  const legacy = {
    id: "leg-1",
    title: "Legacy Frame",
    p1: "World",
    p2: "Archive",
    p3: "Institution",
    sites: ["T1", "T5"],
    sealedAt: "2026-01-01T00:00:00Z",
    extraIgnored: "x",
  };
  assert.equal(
    canonicalPayload(legacy),
    JSON.stringify({ title: "Legacy Frame", p1: "World", p2: "Archive", p3: "Institution", sites: ["T1", "T5"], sealedAt: "2026-01-01T00:00:00Z" }),
  );
  const legacyHash = await sha256Hex(canonicalPayload(legacy));
  assert.match(legacyHash, /^[0-9a-f]{64}$/);

  // stoch-capsule-v1 blind commit -> reveal -> tamper detection
  const capsule = sampleCapsule({
    id: "aut-99",
    room: "S1",
    caseId: "DWH-2010",
    alias: "Rig Medic",
    title: "Kick warning ignored",
    p1: "Negative pressure test failed",
    p2: "Omitted failed readings",
    p3: "Schedule pressure override",
    sites: ["T1", "T3", "T5"],
    falsifiers: ["F2", "F4"],
    refusals: ["R1"],
    indicatorFold: null,
    sealedAt: "2026-12-13T05:00:00Z",
    sha256: "",
    reopenings: [],
  });
  const commitHash = await sha256Hex(canonicalPayload(capsule));
  assert.match(commitHash, /^[0-9a-f]{64}$/);
  capsule.sha256 = commitHash;

  const blindCommit = sanitizeCapsule({
    schema: "stoch-commit-v1",
    id: capsule.id,
    room: capsule.room,
    caseId: capsule.caseId,
    alias: capsule.alias,
    sealedAt: capsule.sealedAt,
    sha256: commitHash,
  });
  assert.ok(blindCommit);
  assert.equal("p1" in blindCommit, false);

  const revealed = decodeShareCode(encodeShareCode(capsule));
  assert.ok(revealed);
  const recomputed = await sha256Hex(canonicalPayload(revealed));
  assert.equal(recomputed, blindCommit.sha256);

  const tampered = { ...revealed, p1: "Altered post-hoc narrative" };
  const tamperedHash = await sha256Hex(canonicalPayload(tampered));
  assert.notEqual(tamperedHash, blindCommit.sha256);
});

test("quote-bookmarks.js sanitizeImportedRecord('autopsy') validates extended stoch-capsule-v1 fields and rejects unsafe objects", async () => {
  const { api: qb } = await loadModule("theme/modules/quote-bookmarks.js", "quote-bookmarks");
  const { sanitizeImportedRecord } = qb;

  const cap = sampleCapsule({
    id: "aut-7",
    room: "S5",
    caseId: "OFQUAL-2020",
    alias: "Archivist",
    title: "Centre-assessed downgrade",
    p1: "Cohort tail truncated",
    p2: "Small-cohort fallback bias",
    p3: "Non-appealable model override",
    sites: ["T3", "T4", "T6"],
    refusals: ["CARE", "FPIC"],
    indicatorFold: {
      csvSha256: "F".repeat(64),
      steps: 2,
      bindingAxis: "S_epi",
      absorbed: false,
      sEpi: 400000,
      sVital: 700000,
      sGov: 650000,
      thetaBasin: 500000,
      ruinStep: -1,
      terminalReserve: 80,
    },
    sealedAt: "2026-12-13T05:10:00Z",
    sha256: "e".repeat(64),
    reopenings: [{ at: "2026-12-13T06:00:00Z", note: "Reopened", sha256: "d".repeat(64) }],
  });

  const clean = sanitizeImportedRecord(cap, "autopsy");
  assert.ok(clean);
  assert.equal(clean.schema, "stoch-capsule-v1");
  assert.equal(clean.room, "S5");
  assert.equal(clean.caseId, "OFQUAL-2020");
  assert.deepEqual(plain(clean.falsifiers), ["F1", "F3"]);
  assert.deepEqual(plain(clean.refusals), ["CARE", "FPIC"]);
  assert.equal(clean.indicatorFold.csvSha256, "f".repeat(64));
  assert.equal(clean.indicatorFold.sEpi, "400000");
  assert.equal(clean.reopenings[0].sha256, "d".repeat(64));

  for (const patch of [
    { room: "S8" },
    { falsifiers: ["F9"] },
    { refusals: ["BAD"] },
    { indicatorFold: { ...cap.indicatorFold, steps: 999 } },
    { reopenings: [{ at: "t", note: "n", sha256: "bad" }] },
  ]) {
    assert.equal(sanitizeImportedRecord({ ...cap, ...patch }, "autopsy"), null);
  }
  assert.equal(sanitizeImportedRecord(JSON.parse('{"schema":"stoch-capsule-v1","id":"a","title":"t","sites":["T1"],"sha256":"","__proto__":{}}'), "autopsy"), null);
});

test("mathjax.js __stochShell IndexedDB write-through stores large payloads beyond localStorage quota", async () => {
  const code = await readFile(join(root, "mathjax.js"), "utf8");
  const idbBacking = new Map();
  const lsBacking = new Map();

  function makeReq(executor) {
    const req = { result: undefined, onsuccess: null, onerror: null, onupgradeneeded: null };
    queueMicrotask(() => executor(req));
    return req;
  }

  const fakeDb = {
    objectStoreNames: { contains: () => true },
    createObjectStore: () => {},
    transaction() {
      const tx = { oncomplete: null, onerror: null };
      const store = {
        get(k) {
          return makeReq((req) => {
            req.result = idbBacking.get(k);
            if (req.onsuccess) req.onsuccess({ target: req });
          });
        },
        put(v, k) {
          idbBacking.set(k, v);
          queueMicrotask(() => { if (tx.oncomplete) tx.oncomplete(); });
        },
        openCursor() {
          const entries = [...idbBacking.entries()];
          let idx = 0;
          return makeReq((req) => {
            const step = () => {
              if (idx >= entries.length) {
                req.result = null;
                if (req.onsuccess) req.onsuccess({ target: req });
                return;
              }
              const [key, value] = entries[idx++];
              req.result = { key, value, continue: () => queueMicrotask(step) };
              if (req.onsuccess) req.onsuccess({ target: req });
            };
            step();
          });
        },
      };
      tx.objectStore = () => store;
      return tx;
    },
  };

  const fakeWindow = {
    location: { protocol: "https:", origin: "https://stochology.org", pathname: "/01-decisions.html" },
    indexedDB: {
      open() {
        return makeReq((req) => {
          req.result = fakeDb;
          if (req.onupgradeneeded) req.onupgradeneeded({ target: req });
          if (req.onsuccess) req.onsuccess({ target: req });
        });
      },
    },
    localStorage: {
      get length() { return lsBacking.size; },
      key: (i) => [...lsBacking.keys()][i] ?? null,
      getItem: (k) => (lsBacking.has(k) ? lsBacking.get(k) : null),
      setItem: (k, v) => {
        if (String(v).length > 65536) throw new Error("QuotaExceededError");
        lsBacking.set(k, String(v));
      },
      removeItem: (k) => lsBacking.delete(k),
    },
    addEventListener: () => {},
    dispatchEvent: () => {},
    matchMedia: () => ({ matches: false, addEventListener: () => {} }),
  };

  const makeEl = () => ({
    tagName: "DIV",
    style: {},
    classList: { add: () => {}, remove: () => {}, toggle: () => {} },
    setAttribute: () => {},
    getAttribute: () => null,
    appendChild: () => {},
    insertBefore: () => {},
    addEventListener: () => {},
    querySelector: () => null,
    querySelectorAll: () => [],
  });

  const ctx = vm.createContext({
    window: fakeWindow,
    document: {
      readyState: "loading",
      documentElement: {
        classList: { add: () => {}, remove: () => {} },
        setAttribute: () => {},
        getAttribute: () => "ltr",
        style: { setProperty: () => {} },
      },
      head: makeEl(),
      body: makeEl(),
      createElement: makeEl,
      createTextNode: () => ({}),
      createTreeWalker: () => ({ nextNode: () => null }),
      getElementById: () => null,
      querySelector: () => null,
      querySelectorAll: () => [],
      addEventListener: () => {},
    },
    navigator: {},
    NodeFilter: { SHOW_TEXT: 4, FILTER_ACCEPT: 1, FILTER_REJECT: 2 },
    CustomEvent: function CustomEvent(t) { this.type = t; },
    Promise,
    JSON,
    Object,
    Array,
    String,
    RegExp,
    Math,
    Date,
    URL,
    setTimeout: () => 0,
    clearTimeout: () => {},
  });
  ctx.window.document = ctx.document;
  vm.runInContext(code, ctx);

  const shell = fakeWindow.__stochShell;
  assert.ok(shell);
  assert.equal(shell.storageBackend(), "indexeddb");

  await shell.writeJsonAsync("stoch-small", { ok: true });
  assert.deepEqual(plain(shell.readJson("stoch-small", null)), { ok: true });
  assert.ok(lsBacking.has("stoch-small"));
  assert.ok(idbBacking.has("stoch-small"));

  const bigVal = { payload: "x".repeat(80000) };
  const ok = await shell.writeJsonAsync("stoch-big", bigVal);
  assert.equal(ok, true);
  assert.equal(lsBacking.has("stoch-big"), false);
  assert.ok(idbBacking.has("stoch-big"));
  assert.equal((await shell.readJsonAsync("stoch-big", null)).payload.length, 80000);
  assert.equal(shell.readJson("stoch-big", null).payload.length, 80000);
});

test("mathjax.js touch gesture classifier maps mobile gestures and rejects pinch/edge noise", async () => {
  const code = await readFile(join(root, "mathjax.js"), "utf8");
  const makeEl = () => ({
    tagName: "DIV",
    style: {},
    classList: { add: () => {}, remove: () => {}, toggle: () => {} },
    setAttribute: () => {},
    getAttribute: () => null,
    appendChild: () => {},
    insertBefore: () => {},
    addEventListener: () => {},
    querySelector: () => null,
    querySelectorAll: () => [],
  });
  const fakeWindow = {
    location: { protocol: "https:", origin: "https://stochology.org", pathname: "/01-decisions.html" },
    innerWidth: 390,
    localStorage: { getItem: () => null, setItem: () => {}, removeItem: () => {}, key: () => null, length: 0 },
    addEventListener: () => {},
    dispatchEvent: () => {},
    matchMedia: (q) => ({ matches: q.includes("pointer: coarse"), addEventListener: () => {} }),
  };
  const ctx = vm.createContext({
    window: fakeWindow,
    document: {
      readyState: "loading",
      documentElement: {
        classList: { add: () => {}, remove: () => {} },
        setAttribute: () => {},
        getAttribute: () => "ltr",
        style: { setProperty: () => {} },
      },
      head: makeEl(),
      body: makeEl(),
      createElement: makeEl,
      createTextNode: () => ({}),
      createTreeWalker: () => ({ nextNode: () => null }),
      getElementById: () => null,
      querySelector: () => null,
      querySelectorAll: () => [],
      addEventListener: () => {},
    },
    navigator: { maxTouchPoints: 5 },
    NodeFilter: { SHOW_TEXT: 4, FILTER_ACCEPT: 1, FILTER_REJECT: 2 },
    CustomEvent: function CustomEvent(t) { this.type = t; },
    Promise,
    JSON,
    Object,
    Array,
    String,
    RegExp,
    Math,
    Date,
    URL,
    setTimeout: () => 0,
    clearTimeout: () => {},
  });
  ctx.window.document = ctx.document;
  vm.runInContext(code, ctx);

  const shell = fakeWindow.__stochShell;
  assert.equal(shell.isTouchUI(), true);
  const g = shell.classifyTouchGesture;

  // 1-finger chapter swipe (LTR + RTL)
  assert.equal(g({ maxTouches: 1, dt: 220, vw: 390, isRtl: false, allowSingleSwipe: true, points: [{ sx: 260, sy: 300, ex: 120, ey: 310 }] }), "next-chapter");
  assert.equal(g({ maxTouches: 1, dt: 220, vw: 390, isRtl: false, allowSingleSwipe: true, points: [{ sx: 120, sy: 300, ex: 260, ey: 310 }] }), "prev-chapter");
  assert.equal(g({ maxTouches: 1, dt: 220, vw: 390, isRtl: true, allowSingleSwipe: true, points: [{ sx: 260, sy: 300, ex: 120, ey: 310 }] }), "prev-chapter");
  assert.equal(g({ maxTouches: 1, dt: 220, vw: 390, isRtl: true, allowSingleSwipe: true, points: [{ sx: 120, sy: 300, ex: 260, ey: 310 }] }), "next-chapter");

  // 1-finger safety guards: OS edge back-swipe, vertical scroll, overlay/table block, slow drag
  assert.equal(g({ maxTouches: 1, dt: 200, vw: 390, isRtl: false, allowSingleSwipe: true, points: [{ sx: 16, sy: 300, ex: 200, ey: 300 }] }), null);
  assert.equal(g({ maxTouches: 1, dt: 200, vw: 390, isRtl: false, allowSingleSwipe: true, points: [{ sx: 375, sy: 300, ex: 180, ey: 300 }] }), null);
  assert.equal(g({ maxTouches: 1, dt: 200, vw: 390, isRtl: false, allowSingleSwipe: true, points: [{ sx: 200, sy: 400, ex: 220, ey: 200 }] }), null);
  assert.equal(g({ maxTouches: 1, dt: 200, vw: 390, isRtl: false, allowSingleSwipe: false, points: [{ sx: 260, sy: 300, ex: 120, ey: 310 }] }), null);
  assert.equal(g({ maxTouches: 1, dt: 750, vw: 390, isRtl: false, allowSingleSwipe: true, points: [{ sx: 260, sy: 300, ex: 120, ey: 310 }] }), null);

  // 2-finger tap -> Focus Mode; 2-finger parallel swipes -> Command Palette / Bookmarks / Atlas / Search
  assert.equal(g({ maxTouches: 2, dt: 140, vw: 390, isRtl: false, points: [{ sx: 150, sy: 300, ex: 152, ey: 302 }, { sx: 230, sy: 300, ex: 232, ey: 301 }] }), "focus");
  assert.equal(g({ maxTouches: 2, dt: 260, vw: 390, isRtl: false, points: [{ sx: 140, sy: 200, ex: 145, ey: 310 }, { sx: 220, sy: 200, ex: 224, ey: 312 }] }), "command-palette");
  assert.equal(g({ maxTouches: 2, dt: 260, vw: 390, isRtl: false, points: [{ sx: 140, sy: 320, ex: 145, ey: 200 }, { sx: 220, sy: 320, ex: 224, ey: 202 }] }), "bookmarks");
  assert.equal(g({ maxTouches: 2, dt: 260, vw: 390, isRtl: false, points: [{ sx: 260, sy: 250, ex: 140, ey: 255 }, { sx: 260, sy: 310, ex: 142, ey: 314 }] }), "atlas");
  assert.equal(g({ maxTouches: 2, dt: 260, vw: 390, isRtl: false, points: [{ sx: 140, sy: 250, ex: 260, ey: 255 }, { sx: 142, sy: 310, ex: 262, ey: 314 }] }), "search");
  assert.equal(g({ maxTouches: 2, dt: 260, vw: 390, isRtl: true, points: [{ sx: 260, sy: 250, ex: 140, ey: 255 }, { sx: 260, sy: 310, ex: 142, ey: 314 }] }), "search");
  assert.equal(g({ maxTouches: 2, dt: 260, vw: 390, isRtl: true, points: [{ sx: 140, sy: 250, ex: 260, ey: 255 }, { sx: 142, sy: 310, ex: 262, ey: 314 }] }), "atlas");

  // Pinch-zoom rejection (diverging fingers)
  assert.equal(g({ maxTouches: 2, dt: 260, vw: 390, isRtl: false, points: [{ sx: 180, sy: 300, ex: 100, ey: 300 }, { sx: 210, sy: 300, ex: 290, ey: 300 }] }), null);

  // 3-finger tap -> Help dialog
  assert.equal(g({ maxTouches: 3, dt: 180, vw: 390, isRtl: false, points: [{ sx: 120, sy: 300, ex: 122, ey: 301 }, { sx: 190, sy: 300, ex: 192, ey: 301 }, { sx: 260, sy: 300, ex: 262, ey: 301 }] }), "help");
  assert.equal(g({ maxTouches: 3, dt: 450, vw: 390, isRtl: false, points: [{ sx: 120, sy: 300, ex: 120, ey: 300 }, { sx: 190, sy: 300, ex: 190, ey: 300 }, { sx: 260, sy: 300, ex: 260, ey: 300 }] }), null);
});

test("mathjax.js preserves newer localStorage over stale IDB, recovers loadModule after failure, and classifies multilingual callouts", async () => {
  const code = await readFile(join(root, "mathjax.js"), "utf8");
  const lsBacking = new Map([
    ["stoch-bookmarks-v1", JSON.stringify([{ id: "new", lang: "en" }])],
    ["stoch-storage-ts-v1", JSON.stringify({ "stoch-bookmarks-v1": 2000 })],
  ]);
  const idbBacking = new Map([
    ["stoch-bookmarks-v1", JSON.stringify([{ id: "stale", lang: "pt-BR" }])],
    ["stoch-storage-ts-v1", JSON.stringify({ "stoch-bookmarks-v1": 1000 })],
  ]);
  const fakeIdb = {
    open() {
      const req = {
        result: {
          objectStoreNames: { contains: () => true },
          transaction() {
            return {
              oncomplete: null,
              objectStore() {
                return {
                  get(k) { const r = { result: idbBacking.get(k) }; queueMicrotask(() => r.onsuccess && r.onsuccess()); return r; },
                  put(v, k) { idbBacking.set(k, v); queueMicrotask(() => this.oncomplete && this.oncomplete()); },
                  openCursor() {
                    const entries = [...idbBacking.entries()];
                    let i = 0;
                    const cr = { result: null };
                    const step = () => {
                      cr.result = i < entries.length ? { key: entries[i][0], value: entries[i][1], continue: () => { i++; step(); } } : null;
                      cr.onsuccess && cr.onsuccess({ target: cr });
                    };
                    queueMicrotask(step);
                    return cr;
                  },
                };
              },
            };
          },
        },
      };
      queueMicrotask(() => req.onsuccess && req.onsuccess());
      return req;
    },
  };
  let shouldFailLoad = true;
  const loadedSrcs = [];
  const makeEl = (tag) => {
    const classes = new Set();
    const el = {
      tagName: (tag || "DIV").toUpperCase(),
      style: {},
      classList: {
        add(...xs) { xs.forEach((x) => classes.add(x)); },
        contains(x) { return classes.has(x); },
        remove(...xs) { xs.forEach((x) => classes.delete(x)); },
        toggle() {},
      },
      setAttribute() {}, getAttribute: () => null,
      appendChild(c) {
        c.parentNode = el;
        if (c.tagName === "SCRIPT" && c.src) {
          loadedSrcs.push(c.src);
          queueMicrotask(() => {
            if (shouldFailLoad) {
              c.onerror && c.onerror(new Error("fail"));
            } else {
              if (fakeWindow.__stochShell && c.src.includes("pwa-studio")) {
                fakeWindow.__stochShell.registerFeature("pwa-studio", { attach: () => {} });
              }
              c.onload && c.onload();
            }
          });
        }
        return c;
      },
      removeChild() {}, insertBefore() {}, addEventListener() {},
      querySelector: () => null, querySelectorAll: () => [],
    };
    return el;
  };
  const fakeWindow = {
    path_to_root: "",
    location: { protocol: "https:", origin: "https://stochology.org", pathname: "/pt-BR/01.html" },
    innerWidth: 1280,
    indexedDB: fakeIdb,
    localStorage: {
      getItem: (k) => (lsBacking.has(k) ? lsBacking.get(k) : null),
      setItem: (k, v) => lsBacking.set(k, String(v)),
      removeItem: (k) => lsBacking.delete(k),
      key: (i) => [...lsBacking.keys()][i] ?? null,
      get length() { return lsBacking.size; },
    },
    addEventListener() {}, dispatchEvent() {},
    matchMedia: () => ({ matches: false, addEventListener() {} }),
  };
  const ctx = vm.createContext({
    window: fakeWindow,
    document: {
      readyState: "complete",
      documentElement: Object.assign(makeEl("html"), { getAttribute: (k) => (k === "lang" ? "pt-BR" : "ltr") }),
      head: makeEl("head"),
      body: makeEl("body"),
      createElement: makeEl,
      createTextNode: () => ({}),
      createTreeWalker: () => ({ nextNode: () => null }),
      getElementById: () => null,
      querySelector: () => null,
      querySelectorAll: () => [],
      addEventListener() {},
    },
    navigator: {},
    NodeFilter: { SHOW_TEXT: 4, FILTER_ACCEPT: 1, FILTER_REJECT: 2 },
    CustomEvent: function CustomEvent(t) { this.type = t; },
    Promise, JSON, Object, Array, String, RegExp, Math, Date, URL, Error,
    setTimeout: () => 0, clearTimeout: () => {},
  });
  ctx.window.document = ctx.document;
  vm.runInContext(code, ctx);
  const shell = fakeWindow.__stochShell;

  // Wait for IDB cursor hydration microtasks to finish, then confirm newer localStorage won over stale IDB.
  await new Promise((r) => setTimeout === undefined ? r() : queueMicrotask(() => queueMicrotask(() => queueMicrotask(r))));
  assert.deepEqual(plain(shell.readJson("stoch-bookmarks-v1", [])), [{ id: "new", lang: "en" }]);

  // Failed loadModule (both primary & fallback) clears cache so subsequent retry succeeds.
  await assert.rejects(() => shell.loadModule("pwa-studio"));
  shouldFailLoad = false;
  const mod = await shell.loadModule("pwa-studio");
  assert.equal(typeof mod.attach, "function");
  assert.ok(loadedSrcs.some((s) => s.includes("pwa-studio.js")));

  // Multilingual callouts across previously missed variants are classified properly.
  const leads = [
    ["Onde o modelo falha na prática (Fronteira de domínio):", "stoch-callout--boundary"],
    ["Auditoria prática (sem gabarito):", "stoch-callout--praxis"],
    ["أين ينكسر النموذج في الممارسة (حدّ النطاق):", "stoch-callout--boundary"],
    ["تدقيق عملي (بلا مفتاح إجابة):", "stoch-callout--praxis"],
    ["モデルが実践で破綻する地点（領域境界）：", "stoch-callout--boundary"],
    ["Praktyk-oudit (geen antwoordsleutel):", "stoch-callout--praxis"],
    ["Audit pratico (senza chiave di risposta):", "stoch-callout--praxis"],
    ["Практический аудит (без готового ответа):", "stoch-callout--praxis"],
    ["Auditoría práctica (sin clave de respuestas):", "stoch-callout--praxis"],
  ];
  const mockQuotes = leads.map(([lead]) => {
    const classes = new Set();
    return {
      textContent: lead + " x",
      classList: { add(...xs) { xs.forEach((x) => classes.add(x)); }, contains: (x) => classes.has(x) },
      querySelector: () => ({ textContent: lead }),
    };
  });
  shell.enhancePedagogicalCallouts({ querySelectorAll: () => mockQuotes });
  leads.forEach(([, cls], idx) => {
    assert.equal(mockQuotes[idx].classList.contains("stoch-callout"), true);
    assert.equal(mockQuotes[idx].classList.contains(cls), true);
  });
});

test("quote-bookmarks.js routes page bookmarks in active language and preserves quote language", async () => {
  const code = await readFile(join(root, "theme/modules/quote-bookmarks.js"), "utf8");
  const { ctx, features } = makeShellSandbox();
  const shell = ctx.window.__stochShell;
  shell.getCurrentLang = () => "pt-BR";
  shell.getCurrentPageFile = () => "01-deciding-without-knowing.html";
  shell.getSiteRoot = () => "../";
  shell.chapterHref = (file, lang) => "../" + ((lang || "pt-BR") === "en" ? "" : (lang || "pt-BR") + "/") + file;
  vm.runInContext(code, ctx);
  const api = features["quote-bookmarks"];
  assert.equal(api.bmHref({ type: "page", lang: "en", pageFile: "41-the-triad-and-the-minimum.html", fragment: "#sec" }), "../pt-BR/41-the-triad-and-the-minimum.html");
  assert.equal(api.bmHref({ type: "quote", lang: "en", pageFile: "41-the-triad-and-the-minimum.html", fragment: "#sec" }), "../41-the-triad-and-the-minimum.html#sec");
});

test("reading-studio.js opens panel even when warm(toggle) ran before open(toggle)", async () => {
  const code = await readFile(join(root, "theme/modules/reading-studio.js"), "utf8");
  const { ctx, features } = makeShellSandbox();
  const shell = ctx.window.__stochShell;
  let openCalls = 0;
  const hostChildren = [];
  const toggle = {
    parentNode: {
      insertBefore(node) { hostChildren.push(node); return node; },
    },
    nextSibling: null,
  };
  shell.loadModule = () => Promise.resolve({ attach() {} });
  shell._studio = {
    TYPEFACES: [{ id: "sans", label: "Sans" }],
    SCALES: ["100", "110"],
    KEYS: { font: "f", scale: "s", leading: "l", align: "a", focus: "fo", contrast: "c" },
    DEFAULTS: { font: "sans", scale: "100", leading: "standard", align: "auto", focus: "off", contrast: "standard" },
    readState: () => ({ font: "sans", scale: "100", leading: "standard", align: "auto", focus: "off", rulers: "off", contrast: "standard" }),
    applyState: () => {},
    readOption: () => "100",
    writeOption: () => {},
    syncFocusSidebar: () => {},
    wirePopoverMenu: () => ({ open: () => { openCalls += 1; } }),
  };
  vm.runInContext(code, ctx);
  const api = features["reading-studio"];
  api.warm(toggle);
  api.open(toggle);
  assert.equal(hostChildren.length, 1);
  assert.equal(openCalls, 1);
  api.open(toggle);
  assert.equal(openCalls, 2);
});

test("mathjax.js loadModule retries cache-busted URL after empty onload and warmStudio stays silent on error", async () => {
  const code = await readFile(join(root, "mathjax.js"), "utf8");
  const byId = new Map();
  const loadedSrcs = [];
  let failAllLoads = true;
  let emptyFirstLoad = true;
  const makeEl = (tag) => {
    const classes = new Set();
    const listeners = {};
    const attrs = {};
    const el = {
      tagName: (tag || "DIV").toUpperCase(),
      style: {},
      children: [],
      parentNode: null,
      listeners,
      classList: {
        add(...xs) { xs.forEach((x) => classes.add(x)); },
        contains(x) { return classes.has(x); },
        remove(...xs) { xs.forEach((x) => classes.delete(x)); },
        toggle() {},
      },
      setAttribute(k, v) { attrs[k] = String(v); if (k === "id") byId.set(String(v), el); },
      getAttribute: (k) => (Object.prototype.hasOwnProperty.call(attrs, k) ? attrs[k] : null),
      hasAttribute: (k) => Object.prototype.hasOwnProperty.call(attrs, k),
      addEventListener(t, fn) { (listeners[t] ||= []).push(fn); },
      dispatchEvent(ev) { (listeners[ev.type] || []).forEach((fn) => fn(ev)); },
      appendChild(c) {
        c.parentNode = el;
        el.children.push(c);
        if (c.tagName === "SCRIPT" && c.src) {
          loadedSrcs.push(c.src);
          queueMicrotask(() => {
            if (failAllLoads) {
              c.onerror && c.onerror(new Error("net"));
            } else if (emptyFirstLoad && !c.src.includes("?r=")) {
              c.onload && c.onload();
            } else {
              fakeWindow.__stochShell.registerFeature("reading-studio", { warm() {}, open() {}, syncUI() {} });
              c.onload && c.onload();
            }
          });
        }
        return c;
      },
      insertBefore(c) { el.children.push(c); return c; },
      removeChild() {},
      querySelector: () => null,
      querySelectorAll: () => [],
    };
    return el;
  };
  const rightBtns = makeEl("div");
  const fakeWindow = {
    path_to_root: "",
    location: { protocol: "https:", origin: "https://stochology.org", pathname: "/pt-BR/01.html" },
    innerWidth: 1280,
    localStorage: { getItem: () => null, setItem() {}, removeItem() {}, key: () => null, length: 0 },
    addEventListener() {},
    dispatchEvent() {},
    matchMedia: () => ({ matches: false, addEventListener() {} }),
  };
  const ctx = vm.createContext({
    window: fakeWindow,
    document: {
      readyState: "complete",
      documentElement: Object.assign(makeEl("html"), { getAttribute: (k) => (k === "lang" ? "pt-BR" : "ltr") }),
      head: makeEl("head"),
      body: makeEl("body"),
      createElement: makeEl,
      createTextNode: () => ({}),
      createTreeWalker: () => ({ nextNode: () => null }),
      getElementById: (id) => byId.get(id) || null,
      querySelector: (s) => (s === "#mdbook-menu-bar .right-buttons" ? rightBtns : null),
      querySelectorAll: () => [],
      addEventListener() {},
    },
    navigator: {},
    NodeFilter: { SHOW_TEXT: 4, FILTER_ACCEPT: 1, FILTER_REJECT: 2 },
    CustomEvent: function CustomEvent(t) { this.type = t; },
    Promise, JSON, Object, Array, String, RegExp, Math, Date, URL, Error,
    setTimeout: () => 0,
    clearTimeout: () => {},
  });
  ctx.window.document = ctx.document;
  vm.runInContext(code, ctx);

  // Trigger passive warm (pointerenter) while network fails -> must NOT render status toast.
  const toggle = byId.get("stoch-font-toggle");
  assert.ok(toggle);
  toggle.dispatchEvent({ type: "pointerenter", preventDefault() {} });
  await new Promise((r) => setImmediate(r));
  assert.equal(byId.get("stoch-status-toast"), undefined);

  // Now simulate 0-byte cached primary script firing onload without registering -> retries ?r= and succeeds.
  failAllLoads = false;
  const mod = await fakeWindow.__stochShell.loadModule("reading-studio");
  assert.equal(typeof mod.open, "function");
  assert.ok(loadedSrcs.some((s) => s.includes("reading-studio.js?r=")));
});

test("sw.js v3 rejects 0-byte or HTML code responses and serves modules network-first with cache fallback", async () => {
  const swCode = await readFile(join(root, "theme/pwa/sw.js"), "utf8");
  const listeners = {};
  const cacheStore = new Map();
  let nextNetworkRes = null;
  const makeResp = ({ status = 200, type = "basic", body = "ok", contentLength = "2", contentType = "application/javascript" } = {}) => ({
    status,
    type,
    body,
    headers: {
      get(k) {
        const key = String(k).toLowerCase();
        if (key === "content-length") return contentLength;
        if (key === "content-type") return contentType;
        return null;
      },
    },
    clone() { return makeResp({ status, type, body, contentLength, contentType }); },
  });
  const ctx = vm.createContext({
    self: {
      location: { origin: "https://stochology.org" },
      registration: { scope: "https://stochology.org/" },
      addEventListener: (t, fn) => { listeners[t] = fn; },
      clients: { matchAll: async () => [], claim: async () => {} },
    },
    caches: {
      open: async (name) => ({
        match: async (url) => cacheStore.get(name + "::" + url),
        put: async (url, res) => { cacheStore.set(name + "::" + url, res); },
        keys: async () => [],
      }),
      keys: async () => [],
      delete: async () => true,
    },
    fetch: async () => nextNetworkRes,
    Response: class MockResponse {
      constructor(body, init = {}) { this.body = body; this.status = init.status ?? 200; }
    },
    Request: class MockRequest { constructor(url) { this.url = url; } },
    URL, Promise, RegExp, String,
  });
  vm.runInContext(swCode, ctx);

  assert.equal(vm.runInContext("ASSETS_CACHE", ctx), "stochology-pwa-v3-assets");
  assert.equal(vm.runInContext('isCacheableBasic(makeResp({ contentLength: "0" }), "https://stochology.org/assets/modules/reading-studio.js")', Object.assign(ctx, { makeResp })), false);
  assert.equal(vm.runInContext('isCacheableBasic(makeResp({ contentType: "text/html; charset=utf-8" }), "https://stochology.org/assets/modules/reading-studio.js")', ctx), false);
  assert.equal(vm.runInContext('MODULE_ASSET_RE.test("/assets/modules/reading-studio.js")', ctx), true);

  const req = {
    method: "GET",
    mode: "no-cors",
    url: "https://stochology.org/assets/modules/reading-studio.js",
    headers: { has: () => false, get: () => "*/*" },
  };
  nextNetworkRes = makeResp({ body: "valid-v3", contentLength: "8" });
  let resP = null;
  listeners.fetch({ request: req, respondWith(p) { resP = p; }, waitUntil() {} });
  assert.equal((await resP).body, "valid-v3");

  // Network transiently returns 0-byte response -> falls back to valid cached v3 module.
  nextNetworkRes = makeResp({ body: "", contentLength: "0" });
  listeners.fetch({ request: req, respondWith(p) { resP = p; }, waitUntil() {} });
  assert.equal((await resP).body, "valid-v3");
});

test("mathjax.js createModal reopen updates onClose callback and createTabbedModal enables ARIA tabs & arrows by default", async () => {
  const mathSrc = await readFile(join(root, "mathjax.js"), "utf8");
  const m1 = mathSrc.match(/function createModal\(opts\) \{[\s\S]*?return handle;\n  \}/);
  const m2 = mathSrc.match(/function createTabbedModal\(opts\) \{[\s\S]*?return \{ mdl: mdl, tabs: tabsEl, panels: panels, tabBtns: tabBtns, activate: activate \};\n  \}/);
  assert.ok(m1 && m2, "Expected createModal and createTabbedModal in mathjax.js");

  const ids = new Map();
  const makeNode = (tag, cls, attrs, text) => {
    const el = {
      tagName: tag.toUpperCase(),
      className: cls || "",
      _attrs: new Map(Object.entries(attrs || {})),
      _listeners: new Map(),
      children: [],
      textContent: text || "",
      hidden: false,
      open: false,
      style: {},
      classList: {
        _set: new Set(String(cls || "").split(/\s+/).filter(Boolean)),
        add(c) { this._set.add(c); },
        remove(c) { this._set.delete(c); },
        contains(c) { return this._set.has(c); },
      },
      setAttribute(k, v) { this._attrs.set(k, String(v)); if (k === "id") ids.set(String(v), this); },
      getAttribute(k) { return this._attrs.has(k) ? this._attrs.get(k) : null; },
      hasAttribute(k) { return this._attrs.has(k); },
      removeAttribute(k) { this._attrs.delete(k); },
      appendChild(c) { this.children.push(c); return c; },
      insertBefore(c, ref) {
        const i = this.children.indexOf(ref);
        if (i === -1) this.children.push(c);
        else this.children.splice(i, 0, c);
        return c;
      },
      addEventListener(t, fn) {
        if (!this._listeners.has(t)) this._listeners.set(t, []);
        this._listeners.get(t).push(fn);
      },
      dispatch(t, ev = {}) {
        for (const fn of this._listeners.get(t) || []) fn(ev);
      },
      showModal() { this.open = true; this.setAttribute("open", "open"); },
      close() { this.open = false; this.removeAttribute("open"); this.dispatch("close"); },
      focus() { doc.activeElement = this; },
    };
    if (attrs && attrs.id) ids.set(String(attrs.id), el);
    return el;
  };
  const doc = {
    body: makeNode("body"),
    documentElement: { dir: "ltr" },
    activeElement: null,
    getElementById: (id) => ids.get(id) || null,
    contains: (el) => !!el,
  };
  const ctx = vm.createContext({
    document: doc,
    window: { document: doc },
    Math, Date, String, Array, Object, Boolean,
    modalStack: [],
    ensureModalEscListener: () => {},
    closeAllMenus: () => {},
    mt: (_k, fb) => fb,
    makeEl: makeNode,
  });
  vm.runInContext(m1[0] + "\n" + m2[0], ctx);

  let closed = [], activated = [];
  const t1 = ctx.createTabbedModal({
    id: "stoch-test-modal",
    title: "First",
    onClose: () => closed.push("first"),
    onActivate: (id) => activated.push(id),
    tabs: [["a", "Tab A"], ["b", "Tab B"]],
  });
  assert.equal(t1.panels.a.getAttribute("role"), "tabpanel");
  assert.equal(t1.tabBtns.a.getAttribute("aria-controls"), "stoch-test-modal-panel-a");
  t1.tabBtns.a.focus();
  t1.tabs.dispatch("keydown", { key: "ArrowRight", preventDefault() {}, stopPropagation() {} });
  assert.equal(t1.tabBtns.b.getAttribute("aria-selected"), "true");
  assert.equal(t1.panels.a.hidden, true);
  assert.equal(t1.panels.b.hidden, false);
  assert.deepEqual(activated, ["b"]);

  const t2 = ctx.createTabbedModal({
    id: "stoch-test-modal",
    title: "Second",
    onClose: () => closed.push("second"),
    tabs: [["a", "Tab A"], ["b", "Tab B"]],
  });
  assert.equal(t2.mdl.titleEl.textContent, "Second");
  t2.mdl.open();
  t2.mdl.close();
  assert.deepEqual(closed, ["second"]);
});

test("mathjax.js typesetMath serializes concurrent MathJax.typesetPromise passes via queue", async () => {
  const mathSrc = await readFile(join(root, "mathjax.js"), "utf8");
  const mQueue = mathSrc.match(/var mathJaxLoadingPromise = null;[\s\S]*?function injectMathJaxScript/);
  const mTypeset = mathSrc.match(/function typesetMath\(elements\) \{[\s\S]*?\n  \}/);
  assert.ok(mQueue && mTypeset, "Expected enqueueMathTypeset and typesetMath in mathjax.js");

  const snippet = mQueue[0].replace(/function injectMathJaxScript$/, "") + "\n" + mTypeset[0];
  let inFlight = 0, maxInFlight = 0, cleared = 0;
  const fakeMj = {
    typesetClear: () => { cleared++; },
    typesetPromise: () => {
      inFlight++;
      if (inFlight > maxInFlight) maxInFlight = inFlight;
      return new Promise((r) => setTimeout(() => { inFlight--; r(); }, 8));
    },
  };
  const ctx = vm.createContext({
    Promise, Array,
    window: { MathJax: fakeMj },
    injectMathJaxScript: () => Promise.resolve(fakeMj),
    finishMathPass: () => {},
    collectMathCandidates: () => [],
    hasMathDelimiters: () => false,
    scheduleIdle: (fn) => setTimeout(fn, 0),
    getSiteRoot: () => "/",
    domPreparedPromise: Promise.resolve(),
    document: { querySelector: () => null, getElementById: () => null, body: {} },
  });
  vm.runInContext(snippet, ctx);
  const el1 = { isConnected: true }, el2 = { isConnected: true }, el3 = { isConnected: true };
  await Promise.all([ctx.typesetMath([el1]), ctx.typesetMath([el2]), ctx.typesetMath([el3])]);
  assert.equal(cleared, 3);
  assert.equal(maxInFlight, 1);
});

test("mathjax.js priority queue puts urgent typesetMath ahead of background chunks and injectMathJaxScript(false) does not block on page pass", async () => {
  const mathSrc = await readFile(join(root, "mathjax.js"), "utf8");
  const mBlock = mathSrc.match(/var mathJaxLoadingPromise = null;[\s\S]*?function bootMathJaxIfNeeded/);
  assert.ok(mBlock, "Expected MathJax queue, injectMathJaxScript, and typesetMath in mathjax.js");
  const snippet = mBlock[0].replace(/function bootMathJaxIfNeeded$/, "");

  const order = [];
  let inFlight = 0, maxInFlight = 0;
  let pagePassStarted = false;
  let releaseOffscreen;
  const offscreenGate = new Promise((r) => { releaseOffscreen = r; });

  const fakeMj = {
    typesetClear: () => {},
    typesetPromise: (els) => {
      inFlight++;
      if (inFlight > maxInFlight) maxInFlight = inFlight;
      const tag = els && els[0] && els[0]._tag ? els[0]._tag : "page";
      order.push(tag);
      return new Promise((r) => setTimeout(() => { inFlight--; r(); }, 5));
    },
    startup: {
      defaultPageReady: () => Promise.resolve(),
      promise: Promise.resolve(),
    },
  };
  const ctx = vm.createContext({
    Promise, Array,
    window: { MathJax: fakeMj },
    finishMathPass: () => {},
    collectMathCandidates: () => [],
    hasMathDelimiters: () => false,
    scheduleIdle: (fn) => setTimeout(fn, 0),
    getSiteRoot: () => "/",
    domPreparedPromise: Promise.resolve(),
    document: {
      querySelector: () => ({ id: "main" }),
      getElementById: () => null,
      createElement: () => ({}),
      head: { appendChild: () => {} },
      body: {},
    },
  });
  vm.runInContext(snippet, ctx);

  // Simulate pending page typeset (normally set by bootMathJaxIfNeeded) without blocking injectMathJaxScript(false)
  ctx.runPageTypesetPass = () => {
    pagePassStarted = true;
    return offscreenGate;
  };
  vm.runInContext("pendingPageTypeset = true; pageTypesetStarted = false;", ctx);
  const mjResolved = await Promise.race([
    ctx.injectMathJaxScript(false),
    new Promise((_, rej) => setTimeout(() => rej(new Error("injectMathJaxScript(false) blocked on page pass")), 50)),
  ]);
  assert.equal(mjResolved, fakeMj);
  assert.equal(pagePassStarted, false);
  releaseOffscreen();

  // Verify urgent typesetMath runs ahead of queued background normal chunks while maxInFlight === 1
  const bg1 = ctx.enqueueMathTypeset(() => fakeMj.typesetPromise([{ _tag: "bg1" }]), false);
  const bg2 = ctx.enqueueMathTypeset(() => fakeMj.typesetPromise([{ _tag: "bg2" }]), false);
  const urgent = ctx.typesetMath([{ isConnected: true, _tag: "urgent-modal" }]);
  await Promise.all([bg1, bg2, urgent]);
  assert.equal(maxInFlight, 1);
  assert.deepEqual(order, ["bg1", "urgent-modal", "bg2"]);
});

test("mathjax.js fetchJson evicts failed promise from cache so retries succeed", async () => {
  const mathSrc = await readFile(join(root, "mathjax.js"), "utf8");
  const mFetch = mathSrc.match(/function fetchJson\(relPath\) \{[\s\S]*?\n  \}/);
  assert.ok(mFetch, "Expected fetchJson in mathjax.js");

  let calls = 0;
  const ctx = vm.createContext({
    jsonPromises: {},
    getSiteRoot: () => "/",
    window: {
      fetch: async () => {
        calls++;
        if (calls === 1) return { ok: false, status: 503 };
        return { ok: true, status: 200, json: async () => ({ ok: true, calls }) };
      },
    },
  });
  vm.runInContext(mFetch[0], ctx);
  await assert.rejects(() => ctx.fetchJson("provenance.json"), /HTTP 503/);
  const second = await ctx.fetchJson("provenance.json");
  assert.deepEqual(second, { ok: true, calls: 2 });
  const third = await ctx.fetchJson("provenance.json");
  assert.deepEqual(third, { ok: true, calls: 2 });
  assert.equal(calls, 2);
});

test("anagnorisis-tabs.js verifyItems uses prototype-safe maps for imported IDs like toString and constructor", async () => {
  const { ctx, features, makeNode } = makeShellSandbox({ crypto: webcrypto });
  let store = { items: [], reopenings: [] };
  ctx.window.__stochShell.makeFileButton = () => ({ button: makeNode("button"), input: makeNode("input") });
  ctx.window.__stochShell.readJson = (k, fb) => (k === "stoch-collective-v1" ? store : fb);
  ctx.window.__stochShell.writeJson = () => {};
  ctx.window.__stochShell.dlBlob = () => {};
  ctx.window.__stochShell.copyText = () => Promise.resolve();
  vm.runInContext(await readFile(join(root, "theme/modules/anagnorisis.js"), "utf8"), ctx);
  vm.runInContext(await readFile(join(root, "theme/modules/anagnorisis-tabs.js"), "utf8"), ctx);
  const anag = features.anagnorisis, tabs = features["anagnorisis-tabs"];
  const cap = { schema: "stoch-capsule-v1", id: "toString", room: "S1", title: "V", sites: ["T1"], reopenings: [] };
  const sha = await anag.sha256Hex(anag.canonicalPayload(cap));
  store = { items: [{ ...cap, sha256: sha }, { schema: "stoch-commit-v1", id: "constructor", sha256: "b".repeat(64) }], reopenings: [] };
  const texts = [];
  const track = (t, c, a, txt) => {
    const n = makeNode(t, a || {});
    n.className = c || ""; n.textContent = txt || "";
    const origAppend = n.appendChild.bind(n);
    n.appendChild = (ch) => { if (ch.className && ch.className.includes("stoch-comp-badge")) texts.push([ch.className, ch.textContent]); return origAppend(ch); };
    return n;
  };
  ctx.window.__stochShell.makeEl = track;
  tabs.buildCollectiveTab(makeNode("div"), { ...anag, readVault: () => [], formatMarkdownCapsule: () => "" });
  await new Promise((r) => setTimeout(r, 30));
  assert.ok(texts.some(([c, t]) => c === "stoch-comp-badge is-ok" && t === "Capsule Verified"), JSON.stringify(texts));
  assert.ok(texts.some(([c, t]) => c === "stoch-comp-badge is-warn" && t === "Sealed Commit Awaiting Reveal"), JSON.stringify(texts));
});

test("mathjax.js enhanceResponsiveMath marks overflowing display/inline math, skips tables, and updates scroll edges", async () => {
  const mathSrc = await readFile(join(root, "mathjax.js"), "utf8");
  const mMath = mathSrc.match(/function updateMathScrollState\(el\) \{[\s\S]*?function enhanceResponsiveMath\(root\) \{[\s\S]*?\n  \}/);
  const mTypeset = mathSrc.match(/function typesetMath\(elements\) \{[\s\S]*?\n  \}/);
  assert.ok(mMath, "Expected enhanceResponsiveMath in mathjax.js");
  assert.ok(mTypeset, "Expected typesetMath in mathjax.js");

  function makeFakeEl(tag, opts = {}) {
    const attrs = new Map(Object.entries(opts.attrs || {}));
    const classes = new Set();
    const listeners = {};
    const node = {
      tagName: tag.toUpperCase(),
      clientWidth: opts.clientWidth ?? 0,
      scrollWidth: opts.scrollWidth ?? 0,
      scrollLeft: opts.scrollLeft ?? 0,
      _rectWidth: opts.rectWidth ?? 0,
      _closest: opts.closest || {},
      _children: opts.children || {},
      _listeners: listeners,
      classList: {
        add(c) { classes.add(c); },
        remove(c) { classes.delete(c); },
        contains(c) { return classes.has(c); },
        toggle(c, force) {
          if (force === undefined) {
            if (classes.has(c)) { classes.delete(c); return false; }
            classes.add(c); return true;
          }
          if (force) classes.add(c);
          else classes.delete(c);
          return Boolean(force);
        },
      },
      getAttribute(k) { return attrs.has(k) ? attrs.get(k) : null; },
      setAttribute(k, v) { attrs.set(k, String(v)); },
      removeAttribute(k) { attrs.delete(k); },
      hasAttribute(k) { return attrs.has(k); },
      closest(sel) {
        for (const key of Object.keys(node._closest)) {
          if (sel.split(",").map((s) => s.trim()).some((part) => key === part || part.includes(key))) {
            return node._closest[key];
          }
        }
        return null;
      },
      querySelector(sel) { return node._children[sel] || null; },
      addEventListener(ev, fn) { (listeners[ev] ||= []).push(fn); },
      getBoundingClientRect() { return { width: node._rectWidth }; },
    };
    return node;
  }

  const hostP = makeFakeEl("p", { clientWidth: 320 });
  const dispEl = makeFakeEl("mjx-container", {
    attrs: { jax: "CHTML", display: "true" },
    clientWidth: 300,
    scrollWidth: 460,
    scrollLeft: 0,
  });
  const inlineInner = makeFakeEl("mjx-math", { rectWidth: 420 });
  const inlineEl = makeFakeEl("mjx-container", {
    attrs: { jax: "CHTML" },
    scrollWidth: 420,
    closest: { p: hostP },
    children: { "mjx-math": inlineInner },
  });
  const tableEl = makeFakeEl("table", { clientWidth: 280 });
  const tableInlineEl = makeFakeEl("mjx-container", {
    attrs: { jax: "CHTML" },
    closest: { table: tableEl, p: hostP },
    children: { "mjx-math": makeFakeEl("mjx-math", { rectWidth: 400 }) },
  });
  tableInlineEl.classList.add("stoch-math-inline-scroll");

  const rootNode = {
    isConnected: true,
    clientWidth: 320,
    querySelectorAll: () => [dispEl, inlineEl, tableInlineEl],
  };

  let enhanceCalls = 0;
  const ctx = vm.createContext({
    window: {
      getComputedStyle: (el) => (el === hostP ? { paddingLeft: "10px", paddingRight: "10px" } : null),
    },
    injectMathJaxScript: () => Promise.resolve({ typesetPromise: async () => {} }),
    enqueueMathTypeset: (fn) => fn(),
  });
  vm.runInContext(mMath[0] + "\n" + mTypeset[0], ctx);

  ctx.enhanceResponsiveMath(rootNode);
  assert.equal(dispEl.classList.contains("stoch-math-overflow"), true);
  assert.equal(dispEl.getAttribute("tabindex"), "0");
  assert.equal(dispEl.getAttribute("role"), "region");
  assert.equal(dispEl.getAttribute("aria-label"), "Scrollable equation");
  assert.equal(dispEl.getAttribute("data-scroll-right"), "true");
  assert.equal(dispEl.getAttribute("data-scroll-left"), null);

  // Scroll midpoint and end state
  dispEl.scrollLeft = 80;
  dispEl._listeners.scroll[0]();
  assert.equal(dispEl.getAttribute("data-scroll-left"), "true");
  assert.equal(dispEl.getAttribute("data-scroll-right"), "true");
  dispEl.scrollLeft = 160;
  dispEl._listeners.scroll[0]();
  assert.equal(dispEl.getAttribute("data-scroll-left"), "true");
  assert.equal(dispEl.getAttribute("data-scroll-right"), null);

  // Inline wide outside table vs inside table
  assert.equal(inlineEl.classList.contains("stoch-math-inline-scroll"), true);
  assert.equal(inlineEl.getAttribute("tabindex"), "0");
  assert.equal(tableInlineEl.classList.contains("stoch-math-inline-scroll"), false);

  // Widen viewport and verify cleanup
  dispEl.clientWidth = 500;
  dispEl.scrollWidth = 500;
  hostP.clientWidth = 600;
  ctx.enhanceResponsiveMath(rootNode);
  assert.equal(dispEl.classList.contains("stoch-math-overflow"), false);
  assert.equal(dispEl.getAttribute("tabindex"), null);
  assert.equal(dispEl.getAttribute("role"), null);
  assert.equal(inlineEl.classList.contains("stoch-math-inline-scroll"), false);
  assert.equal(inlineEl.getAttribute("tabindex"), null);

  // Verify typesetMath calls enhanceResponsiveMath cleanly
  const origEnhance = ctx.enhanceResponsiveMath;
  ctx.enhanceResponsiveMath = (el) => { enhanceCalls++; return origEnhance(el); };
  await ctx.typesetMath([rootNode]);
  assert.equal(enhanceCalls, 1);
});

test("quote-bookmarks.js selection bar renders icon-only card button and positions responsively across mobile, stale-left, bottom-bar, and pinch-zoom viewports", async () => {
  const code = await readFile(join(root, "theme/modules/quote-bookmarks.js"), "utf8");
  const { ctx, doc } = makeShellSandbox();
  const shell = ctx.window.__stochShell;
  shell.normalizeMathText = (s) => String(s || "");
  shell.extractRenderedText = (el) => String((el && el.textContent) || "");

  const docListeners = {};
  const vvListeners = {};
  const measuredLefts = [];
  let selRect = { left: 100, right: 260, top: 260, bottom: 280, width: 160, height: 20 };
  let bottomBarRect = { top: 610, height: 50 };
  const visualViewport = { width: 375, height: 667, offsetLeft: 0, offsetTop: 0 };

  function makeRichEl(tag, cls = "", attrs = {}) {
    const attrMap = new Map(Object.entries(attrs || {}));
    const el = {
      tagName: String(tag || "div").toUpperCase(),
      nodeType: 1,
      className: cls || "",
      id: attrs && attrs.id ? String(attrs.id) : "",
      title: attrs && attrs.title ? String(attrs.title) : "",
      hidden: Boolean(attrs && Object.prototype.hasOwnProperty.call(attrs, "hidden")),
      textContent: "",
      children: [],
      childNodes: [],
      firstChild: null,
      nextSibling: null,
      parentNode: null,
      parentElement: null,
      style: {
        setProperty(k, v) { this[k] = String(v); },
      },
      classList: {
        add(c) { if (!el.className.split(/\s+/).includes(c)) el.className = (el.className ? el.className + " " : "") + c; },
        remove(c) { el.className = el.className.split(/\s+/).filter((x) => x && x !== c).join(" "); },
        toggle(c, force) {
          const has = el.className.split(/\s+/).includes(c);
          const next = force === undefined ? !has : Boolean(force);
          if (next) this.add(c);
          else this.remove(c);
          return next;
        },
        contains(c) { return el.className.split(/\s+/).includes(c); },
      },
      setAttribute(k, v) { attrMap.set(k, String(v)); if (k === "title") this.title = String(v); },
      getAttribute(k) { return attrMap.has(k) ? attrMap.get(k) : null; },
      removeAttribute(k) { attrMap.delete(k); if (k === "title") this.title = ""; },
      appendChild(c) {
        if (this.children.length) this.children[this.children.length - 1].nextSibling = c;
        else this.firstChild = c;
        c.parentNode = this;
        c.parentElement = this;
        c.nextSibling = null;
        this.children.push(c);
        this.childNodes.push(c);
        return c;
      },
      replaceChild(nextChild, oldChild) {
        const idx = this.children.indexOf(oldChild);
        if (idx === -1) return oldChild;
        nextChild.parentNode = this;
        nextChild.parentElement = this;
        nextChild.nextSibling = oldChild.nextSibling || null;
        if (idx === 0) this.firstChild = nextChild;
        else this.children[idx - 1].nextSibling = nextChild;
        this.children[idx] = nextChild;
        this.childNodes[idx] = nextChild;
        return oldChild;
      },
      contains(target) {
        if (!target) return false;
        if (target === this) return true;
        for (const ch of this.children) {
          if (ch.nodeType === 1 && ch.contains && ch.contains(target)) return true;
        }
        return false;
      },
      closest() { return null; },
      querySelector(sel) {
        if (sel === "svg") return this.children.find((c) => c.tagName === "SVG") || null;
        return null;
      },
      querySelectorAll() { return []; },
      addEventListener() {},
      getBoundingClientRect() {
        if (this.id === "stoch-quote-bar") {
          measuredLefts.push(this.style.left || "");
          if (parseFloat(this.style.left || "0") > 0) return { width: 120, height: 220 };
          return { width: Math.min(260, parseFloat(this.style.maxInlineSize) || 260), height: 84 };
        }
        return { width: 0, height: 0, top: 0, bottom: 0, left: 0, right: 0 };
      },
    };
    return el;
  }

  shell.makeEl = (tag, cls, attrs) => makeRichEl(tag, cls, attrs);
  shell.svgEl = (tag, attrs) => makeRichEl(tag, "", attrs);

  const mainEl = makeRichEl("main");
  const pEl = makeRichEl("p");
  const textNode = {
    nodeType: 3,
    nodeValue: "Epistemic and vital margins must stay intact under uncertainty.",
    parentElement: pEl,
    parentNode: pEl,
  };
  pEl.appendChild(textNode);
  mainEl.appendChild(pEl);

  doc.createElement = (t) => makeRichEl(t);
  doc.querySelector = (sel) => (sel === "main" ? mainEl : null);
  doc.getElementById = (id) => {
    if (id === "mdbook-menu-bar") return { getBoundingClientRect: () => ({ bottom: 52 }) };
    if (id === "stoch-bottom-bar") return { getBoundingClientRect: () => bottomBarRect };
    return null;
  };
  doc.addEventListener = (ev, fn) => {
    (docListeners[ev] = docListeners[ev] || []).push(fn);
  };
  ctx.window.document = doc;
  ctx.window.getSelection = () => ({
    isCollapsed: false,
    rangeCount: 1,
    getRangeAt: () => ({
      startContainer: textNode,
      endContainer: textNode,
      getBoundingClientRect: () => selRect,
      getClientRects: () => [selRect],
      cloneContents: () => {
        const frag = makeRichEl("span");
        frag.appendChild({ nodeType: 3, nodeValue: textNode.nodeValue, parentElement: frag, parentNode: frag });
        return frag;
      },
    }),
  });
  ctx.window.visualViewport = {
    get width() { return visualViewport.width; },
    get height() { return visualViewport.height; },
    get offsetLeft() { return visualViewport.offsetLeft; },
    get offsetTop() { return visualViewport.offsetTop; },
    addEventListener(ev, fn) {
      (vvListeners[ev] = vvListeners[ev] || []).push(fn);
    },
  };
  ctx.setTimeout = (fn) => { fn(); return 1; };

  vm.runInContext(code, ctx);

  assert.ok(docListeners.mouseup && docListeners.mouseup.length > 0);
  docListeners.mouseup[0]({ target: pEl });

  const bar = doc.body.children.find((el) => el.id === "stoch-quote-bar");
  assert.ok(bar, "#stoch-quote-bar must be mounted in document.body");
  assert.equal(bar.hidden, false);

  const cardBtn = bar.children.find((el) => el.className.includes("is-primary"));
  assert.ok(cardBtn, "primary quote card button must exist");
  assert.equal(cardBtn.title, "Quote Card");
  assert.equal(cardBtn.getAttribute("aria-label"), "Quote Card");
  assert.ok(cardBtn.children.some((c) => c.tagName === "SVG"));
  assert.equal(cardBtn.children.some((c) => c.className.includes("stoch-quote-btn-label")), false);

  assert.equal(bar.getAttribute("data-placement"), "bottom");
  assert.equal(parseInt(bar.style.top, 10), 292);
  const leftVal = parseInt(bar.style.left, 10);
  assert.ok(leftVal >= 8 && leftVal <= 375 - 260 - 8);

  // Stale left must be reset before getBoundingClientRect() so shrink-to-fit does not inflate height
  bar.style.left = "240px";
  vvListeners.resize[0]();
  assert.equal(measuredLefts[measuredLefts.length - 1], "0px");
  assert.equal(bar.getAttribute("data-placement"), "bottom");
  assert.equal(parseInt(bar.style.top, 10), 292);

  // Clamped fallback hides caret (data-placement="none") and clears #stoch-bottom-bar
  selRect = { left: 40, right: 320, top: 48, bottom: 592, width: 280, height: 544 };
  bottomBarRect = { top: 600, height: 50 };
  vvListeners.resize[0]();
  assert.equal(bar.getAttribute("data-placement"), "none");
  const clampedTop = parseInt(bar.style.top, 10);
  assert.ok(clampedTop >= 60 && clampedTop + 84 <= 592);

  // Pinch-zoom uses visualViewport offsetLeft / offsetTop and shrinks maxInlineSize
  visualViewport.width = 220;
  visualViewport.height = 320;
  visualViewport.offsetLeft = 100;
  visualViewport.offsetTop = 80;
  selRect = { left: 160, right: 240, top: 150, bottom: 170, width: 80, height: 20 };
  bottomBarRect = { top: 610, height: 50 };
  vvListeners.scroll[0]();
  assert.equal(bar.style.maxInlineSize, "204px");
  const zoomLeft = parseInt(bar.style.left, 10);
  const zoomTop = parseInt(bar.style.top, 10);
  assert.ok(zoomLeft >= 108 && zoomLeft + 204 <= 312);
  assert.ok(zoomTop >= 88 && zoomTop + 84 <= 392);
});

test("mathjax.js ensureMathJaxConfig preloads unicode/boldsymbol and pageReady resolves injectMathJaxScript without s.onload", async () => {
  const mathSrc = await readFile(join(root, "mathjax.js"), "utf8");
  const mBlock = mathSrc.match(/var mathJaxLoadingPromise = null;[\s\S]*?function bootMathJaxIfNeeded/);
  assert.ok(mBlock, "Expected MathJax loader block in mathjax.js");
  const snippet = mBlock[0].replace(/function bootMathJaxIfNeeded$/, "");

  const appended = [];
  const ctx = vm.createContext({
    Promise, Array, Error, setTimeout, clearTimeout,
    window: {},
    finishMathPass: () => {},
    collectMathCandidates: () => [],
    hasMathDelimiters: () => false,
    runPageTypesetPass: () => Promise.resolve(),
    getSiteRoot: () => "/sub/",
    domPreparedPromise: Promise.resolve(),
    document: {
      querySelector: () => ({ id: "main" }),
      getElementById: () => null,
      createElement: () => ({}),
      head: { appendChild: (el) => { appended.push(el); } },
      body: {},
    },
  });
  vm.runInContext(snippet, ctx);

  // Trigger injectMathJaxScript(false) without firing s.onload
  const mjPromise = ctx.injectMathJaxScript(false);
  assert.equal(appended.length, 1);
  assert.equal(appended[0].src, "/sub/mathjax/tex-chtml.js");
  assert.equal(ctx.window.MathJax.loader.paths.mathjax, "/sub/mathjax");
  assert.deepEqual(Array.from(ctx.window.MathJax.loader.load), ["[tex]/unicode", "[tex]/boldsymbol"]);
  assert.deepEqual(Array.from(ctx.window.MathJax.tex.packages["[+]"]), ["unicode", "boldsymbol"]);

  // Simulate MathJax startup defining typesetPromise + defaultPageReady and invoking pageReady() directly
  ctx.window.MathJax.typesetPromise = () => Promise.resolve();
  ctx.window.MathJax.typesetClear = () => {};
  ctx.window.MathJax.startup.defaultPageReady = () => Promise.resolve();
  await ctx.window.MathJax.startup.pageReady();

  const resolvedMj = await Promise.race([
    mjPromise,
    new Promise((_, rej) => setTimeout(() => rej(new Error("injectMathJaxScript did not settle via pageReady")), 50)),
  ]);
  assert.equal(resolvedMj, ctx.window.MathJax);
});

test("mathjax.js drainMathTypesetQueue watchdog unlocks stalled background job so urgent modal typesetMath finishes", async () => {
  const mathSrc = await readFile(join(root, "mathjax.js"), "utf8");
  const mBlock = mathSrc.match(/var mathJaxLoadingPromise = null;[\s\S]*?function bootMathJaxIfNeeded/);
  assert.ok(mBlock, "Expected MathJax queue block in mathjax.js");
  const snippet = mBlock[0].replace(/function bootMathJaxIfNeeded$/, "");

  const executed = [];
  const fakeMj = {
    typesetClear: () => {},
    typesetPromise: (els) => {
      const tag = els && els[0] && els[0]._tag ? els[0]._tag : "unknown";
      executed.push(tag);
      if (tag === "stalled") return new Promise(() => {}); // Never settles
      return Promise.resolve();
    },
  };
  const ctx = vm.createContext({
    Promise, Array, Error, setTimeout, clearTimeout,
    window: { MathJax: fakeMj },
    finishMathPass: () => {},
    collectMathCandidates: () => [],
    hasMathDelimiters: () => false,
    runPageTypesetPass: () => Promise.resolve(),
    getSiteRoot: () => "/",
    domPreparedPromise: Promise.resolve(),
    document: {
      querySelector: () => ({ id: "main" }),
      getElementById: () => null,
      createElement: () => ({}),
      head: { appendChild: () => {} },
      body: {},
    },
  });
  vm.runInContext(snippet, ctx);
  vm.runInContext("mathJaxJobTimeoutMs = 25;", ctx);

  const stalledJob = ctx.enqueueMathTypeset(
    () => fakeMj.typesetPromise([{ _tag: "stalled" }]),
    false,
  );
  const urgentJob = ctx.typesetMath([{ isConnected: true, _tag: "urgent-prov" }]);

  await assert.rejects(stalledJob, /MathJax typeset timeout/);
  await Promise.race([
    urgentJob,
    new Promise((_, rej) => setTimeout(() => rej(new Error("urgent typesetMath remained blocked after timeout")), 100)),
  ]);
  assert.deepEqual(executed, ["stalled", "urgent-prov"]);
});

test("wasm-lab.js enforces ABI v2, basin_unverified (T7), i32 bounds, and diagnose MAX_STEPS", async () => {
  const code = await readFile(join(root, "theme/modules/wasm-lab.js"), "utf8");
  const ab = wasmBytes.buffer.slice(wasmBytes.byteOffset, wasmBytes.byteOffset + wasmBytes.byteLength);
  let registered = null;
  const fakeEl = (tag, cls, attrs, text) => {
    const el = {
      tag,
      cls: cls || "",
      attrs: { ...(attrs || {}) },
      children: [],
      listeners: {},
      value: attrs && attrs.value !== undefined ? String(attrs.value) : "",
      disabled: false,
      _text: text !== undefined && text !== null ? String(text) : "",
      appendChild(child) {
        this.children.push(child);
        return child;
      },
      setAttribute(k, v) {
        this.attrs[k] = String(v);
      },
      addEventListener(type, fn) {
        (this.listeners[type] ||= []).push(fn);
      },
    };
    Object.defineProperty(el, "innerHTML", {
      get() { return ""; },
      set(val) { if (val === "") this.children = []; },
    });
    Object.defineProperty(el, "textContent", {
      get() { return this._text; },
      set(val) { this._text = String(val); },
    });
    return el;
  };
  let probePanel = null;
  const ctx = vm.createContext({
    Array,
    BigInt,
    DataView,
    Error,
    JSON,
    Math,
    Number,
    Object,
    Promise,
    Uint8Array,
    WebAssembly,
    parseInt,
    setTimeout,
    clearTimeout,
    window: {
      __stochShell: {
        getSiteRoot: () => "/",
        bytesToHex: (buf) => Buffer.from(buf).toString("hex"),
        mt: (_k, fallback, v) => (v !== undefined ? String(fallback).replace("{v}", String(v)) : fallback),
        makeEl: fakeEl,
        copyText: async () => {},
        createTabbedModal: (opts) => {
          const panels = {};
          for (const [id] of opts.tabs) panels[id] = fakeEl("div");
          probePanel = panels.probe;
          return { mdl: { open: () => {} }, panels };
        },
        registerFeature: (name, mod) => {
          if (name === "wasm-lab") registered = mod;
        },
      },
      fetch: async (url) => {
        assert.equal(url, "/assets/stoch_abi.wasm");
        return { ok: true, status: 200, arrayBuffer: async () => ab };
      },
    },
  });
  vm.runInContext(code, ctx);
  assert.ok(registered && typeof registered.loadWasmCore === "function");

  const core = await registered.loadWasmCore();
  assert.ok(core.sizeBytes > 0 && core.sizeBytes <= 16384);
  assert.ok(core.exports.includes("accept_sentence"));
  assert.equal(core.digestHex().length, 64);

  const interior = {
    instrument: 0,
    missingSlot: 0,
    l: 0,
    u: 1400,
    c: 400,
    b: 0,
    r: 0,
    tts: 11,
    ttrEff: 10,
    nEff: 1000,
    defect: 0,
    reversible: 1,
    govCorrupt: 0,
    vitalFloor: 0,
    govFloor: 0,
    tape: 1,
    site: 0,
    acceptThreshold: 100000,
    bandWidth: 50000,
    guard: [500000, 500000, 500000, 500000, 500000, 500000, 500000],
    budget: 1000,
    elapsed: 10,
    proposition: 0,
    stepIndex: -1,
    lethalOmission: 0,
    reopenSealed: 0,
    clocksMissing: 0,
    basinUnverified: 0,
  };
  const okRes = core.evalState(interior);
  assert.equal(okRes.verdict, "Interior");
  assert.equal(okRes.regime, "ReversibleFractionalProbe");

  const { basinUnverified: _omitted, ...legacyState } = interior;
  const legacyRes = core.evalState(legacyState);
  assert.equal(legacyRes.verdict, "Interior");
  assert.equal(legacyRes.regime, "ReversibleFractionalProbe");

  const t7Res = core.evalState({ ...interior, basinUnverified: 1 });
  assert.equal(t7Res.regime, "Quarantine");
  assert.equal(t7Res.payload1, 7);

  const invalidFlagRes = core.evalState({ ...interior, basinUnverified: 2 });
  assert.equal(invalidFlagRes.rTag, -14);
  assert.equal(invalidFlagRes.aTag, -14);

  assert.throws(() => core.evalState({ ...interior, site: 2147483648 }), /Invalid integer for i32/);
  assert.throws(() => core.evalState({ ...interior, tape: "0" }), /Invalid integer for i32/);
  assert.throws(() => core.evalState({ ...interior, site: null }), /Invalid integer for i32/);
  assert.throws(
    () => core.diagnose([{ e: (1n << 64n) + 520000n, v: 410000, g: 600000, theta: 450000, absorbed: 0, reserve: 120 }]),
    /Invalid integer for i64/,
  );
  assert.throws(
    () => core.diagnose([{ e: "", v: 410000, g: 600000, theta: 450000, absorbed: 0, reserve: 120 }]),
    /Invalid integer for i64/,
  );
  assert.throws(
    () => core.diagnose([{ e: 520000, v: 410000, g: 600000, theta: 450000, absorbed: 0, reserve: 4294967297 }]),
    /Invalid integer for i32/,
  );

  const validStep = { e: 520000, v: 410000, g: 600000, theta: 450000, absorbed: 0, reserve: 120 };
  assert.equal(core.diagnose(new Array(2)).err, -14);
  assert.equal(core.diagnose([validStep, ,]).err, -14);
  assert.equal(core.diagnose(new Array(1025)).err, -14);
  assert.equal(
    core.diagnose([{ e: 520000, v: 410000, g: 600000, theta: 450000, absorbed: 2, reserve: 120 }]).err,
    -14,
  );

  const diag = core.diagnose([
    validStep,
    { e: 480000, v: 260000, g: 590000, theta: 180000, absorbed: 0, reserve: 95 },
  ]);
  assert.equal(diag.bindingAxis, "Vital (V)");

  registered.openWasmLab(null);
  await new Promise((r) => setTimeout(r, 15));
  const collectText = (node) => [
    node._text || "",
    ...(node.children || []).map(collectText),
  ].join(" ");
  const findByAttr = (node, k, v) => {
    if (node.attrs && node.attrs[k] === v) return node;
    for (const ch of node.children || []) {
      const hit = findByAttr(ch, k, v);
      if (hit) return hit;
    }
    return null;
  };
  const outBox = probePanel.children.find((ch) => ch.cls === "stoch-wasm-out");
  assert.ok(outBox, "expected stoch-wasm-out in probe panel");
  assert.equal(outBox.attrs["data-verdict"], "interior");
  const initialText = collectText(outBox);
  assert.match(initialText, /accept\(\): Interior/);
  assert.match(initialText, /step\(\): ReversibleFractionalProbe/);

  const t7Btn = findByAttr(probePanel, "title", "basin_unverified");
  assert.ok(t7Btn && t7Btn.listeners.click, "expected basin_unverified toggle button");
  t7Btn.listeners.click[0]();
  const toggledText = collectText(outBox);
  assert.match(toggledText, /step\(\): Quarantine/);
});
