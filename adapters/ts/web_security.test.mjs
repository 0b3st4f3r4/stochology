import { test } from "node:test";
import assert from "node:assert/strict";
import { readdir, readFile } from "node:fs/promises";
import { execFileSync } from "node:child_process";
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
    ["القاعدة العملية:", "stoch-callout--maxim"],
    ["Maxime :", "stoch-callout--maxim"],
    ["सूक्ति:", "stoch-callout--maxim"],
    ["अभ्यास ऑडिट (उत्तर कुंजी नहीं):", "stoch-callout--praxis"],
    ["حد النطاق:", "stoch-callout--boundary"],
    ["Fronteira do domínio:", "stoch-callout--boundary"],
    ["Frontière du domaine :", "stoch-callout--boundary"],
    ["Límite de dominio:", "stoch-callout--boundary"],
    ["Bereichsgrenze:", "stoch-callout--boundary"],
    ["Domeingrens:", "stoch-callout--boundary"],
    ["Confine di dominio:", "stoch-callout--boundary"],
    ["डोमेन सीमा:", "stoch-callout--boundary"],
    ["領域の境界:", "stoch-callout--boundary"],
    ["Граница области применимости:", "stoch-callout--boundary"],
    ["领域边界：", "stoch-callout--boundary"],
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
    SCALES: ["100", "110"],
    KEYS: { scale: "s", leading: "l", align: "a", focus: "fo", contrast: "c" },
    DEFAULTS: { scale: "100", leading: "standard", align: "auto", focus: "off", contrast: "standard" },
    readState: () => ({ scale: "100", leading: "standard", align: "auto", focus: "off", rulers: "off", contrast: "standard" }),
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
  assert.equal(hostChildren[0].querySelectorAll(".stoch-font-option").length, 0);
  assert.equal(openCalls, 1);
  api.open(toggle);
  assert.equal(openCalls, 2);
});

test("spectrum.js sets live spectral typography custom properties and smooth warm/cool crossover", async () => {
  const specCode = await readFile(join(root, "theme/pwa/spectrum.js"), "utf8");
  const props = new Map();
  const attrs = new Map();
  const fakeWindow = {
    localStorage: { getItem: () => null, setItem() {}, removeItem() {} },
  };
  const ctx = vm.createContext({
    window: fakeWindow,
    localStorage: fakeWindow.localStorage,
    document: {
      getElementById: () => null,
      documentElement: {
        style: { setProperty: (k, v) => props.set(k, v) },
        setAttribute: (k, v) => attrs.set(k, v),
      },
    },
    Math, Number, Object, String,
  });
  vm.runInContext(specCode, ctx);
  const sp = fakeWindow.__stochSpectrum;
  assert.ok(sp);

  const t360 = sp.apply(0, false);
  assert.equal(t360.nm, 360);
  assert.equal(attrs.get("data-stoch-spec-zone"), "cool");
  assert.equal(attrs.get("data-stoch-grain"), "t1");
  assert.equal(t360.grainBand, "t1");
  assert.equal(props.get("--sp-nm"), "360");
  assert.equal(t360.scriptWght, 320);

  const t525 = sp.apply(165, false);
  assert.equal(t525.nm, 525);
  assert.equal(attrs.get("data-stoch-grain"), "t4");
  assert.equal(t525.grainBand, "t4");

  const t560 = sp.apply(200, false);
  assert.equal(t560.nm, 560);
  assert.equal(attrs.get("data-stoch-spec-zone"), "warm");
  assert.equal(attrs.get("data-stoch-grain"), "t5");
  assert.equal(t560.grainBand, "t5");
  assert.equal(t560.scriptWght, 400);

  const t666 = sp.apply(306, false);
  assert.equal(t666.nm, 666);
  assert.equal(attrs.get("data-stoch-spec-zone"), "warm");
  assert.equal(attrs.get("data-stoch-grain"), "t7");
  assert.equal(t666.grainBand, "t7");
  assert.equal(t666.grainSize, "262px");
  assert.equal(t666.grainDur, "12.84s");
  assert.equal(t666.grainOpacity, "0.186");
  assert.equal(t666.grainOpacityDark, "0.228");
  assert.ok(4 / parseFloat(t360.grainDur) <= 3.0);
  assert.equal(t666.wordSpacing, "0.0000em");
  assert.equal(t666.leadingMult, "1.000");

  const t700 = sp.apply(340, true);
  assert.equal(t700.nm, 700);
  assert.equal(attrs.get("data-stoch-grain"), "t7");
  assert.equal(t700.scriptWght, 455);
  assert.ok(t360.scriptWght < t560.scriptWght && t560.scriptWght < t666.scriptWght && t666.scriptWght < t700.scriptWght);
  assert.ok(parseInt(t360.grainSize, 10) < parseInt(t525.grainSize, 10) && parseInt(t525.grainSize, 10) < parseInt(t666.grainSize, 10) && parseInt(t666.grainSize, 10) < parseInt(t700.grainSize, 10));
  assert.ok(String(props.get("--sp-grain-dur")).endsWith("s"));
  assert.ok(Number(props.get("--sp-grain-opacity")) > 0 && Number(props.get("--sp-grain-opacity-dark")) > Number(props.get("--sp-grain-opacity")));
  assert.ok(Number(props.get("--sp-leading-mult")) >= 1.0);
  assert.ok(String(props.get("--sp-cjk-tracking")).endsWith("em"));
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
    mt: (_k, fb, v) => (v !== undefined ? String(fb).replace("{v}", String(v)) : fb),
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

test("wasm-lab.js enforces ABI v3, stepBilateral, initiative/T3/T7 guards, ex-post refusal, and diagnose MAX_STEPS", async () => {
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
  assert.ok(core.exports.includes("step_bilateral"));
  assert.equal(core.digestHex().length, 64);
  assert.equal(new WebAssembly.Instance(new WebAssembly.Module(ab), {}).exports.abi_version(), 3n);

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
  assert.equal(Object.isFrozen(diag), true);

  for (const initCode of [0, 1, 2, 3, 4]) {
    const initRes = core.evalState({ ...interior, initiative: initCode });
    assert.equal(initRes.verdict, "Interior");
    assert.ok(initRes.rTag >= 0 && initRes.rTag <= 5);
  }
  for (const badInit of [-1, 5]) {
    const badRes = core.evalState({ ...interior, initiative: badInit });
    assert.equal(badRes.rTag, -14);
    assert.equal(badRes.aTag, -14);
  }
  const t3Res = core.evalState({ ...interior, metisFirewallBreached: 1 });
  assert.equal(t3Res.regime, "Quarantine");
  assert.equal(t3Res.payload1, 3);
  const bondRes = core.evalState({ ...interior, commitmentUnbonded: 1 });
  assert.equal(bondRes.regime, "Quarantine");
  assert.equal(bondRes.payload1, 7);

  const okCoupling = { tauLoopA: 8, tauLoopB: 15, tauDwellA: 4, basinTolB: 100, basinLoadB: 20, spilloverAToB: 30 };
  const tempoRes = core.stepBilateral(interior, interior, okCoupling);
  assert.equal(tempoRes.regimeA.name, "ReversibleFractionalProbe");
  assert.equal(tempoRes.tempoAdvantageA, true);
  assert.equal(tempoRes.basinBBreached, false);
  assert.equal(tempoRes.chatteringA, false);
  assert.equal(tempoRes.basinBMargin, "500000");

  const breachRes = core.stepBilateral(interior, interior, { ...okCoupling, basinLoadB: 80, spilloverAToB: 20 });
  assert.equal(breachRes.regimeA.name, "Quarantine");
  assert.equal(breachRes.regimeA.payload1, 7);
  assert.equal(breachRes.basinBBreached, true);
  assert.equal(breachRes.basinBMargin, "0");

  const chatRes = core.stepBilateral(interior, interior, { ...okCoupling, tauLoopA: 4, tauDwellA: 4 });
  assert.equal(chatRes.regimeA.name, "InwardAction");
  assert.equal(chatRes.regimeA.payload1, 0);
  assert.equal(chatRes.chatteringA, true);
  assert.equal(chatRes.tempoAdvantageA, false);

  const slowClockRes = core.stepBilateral({ ...interior, tts: 20, ttrEff: 10 }, interior, { ...okCoupling, tauLoopA: 12, tauLoopB: 25 });
  assert.equal(slowClockRes.regimeA.name, "Quarantine");
  assert.equal(slowClockRes.regimeA.payload1, 5);
  assert.equal(slowClockRes.tempoAdvantageA, false);
  assert.ok(core.stepBilateral(interior, interior, { ...okCoupling, tauLoopA: 0 }).err < 0);

  assert.throws(() => core.evalState(diag), /E_EX_POST_CONTROL/);
  assert.throws(() => core.evalState({ ...interior, mLeontief: 1 }), /E_EX_POST_CONTROL/);
  assert.throws(() => core.evalState({ ...interior, m_leontief: 1 }), /E_EX_POST_CONTROL/);
  assert.throws(() => core.evalState({ ...interior, "\u0398_basin": 1 }), /E_EX_POST_CONTROL/);
  assert.throws(() => core.evalState({ ...interior, "\u03b8_basin": 1 }), /E_EX_POST_CONTROL/);
  assert.throws(() => core.evalState({ ...interior, bindingAxes: ["Vital (V)"] }), /E_EX_POST_CONTROL/);
  assert.throws(() => core.evalState({ ...interior, absorbed: true }), /E_EX_POST_CONTROL/);
  assert.throws(() => core.evalState({ ...interior, nested: diag }), /E_EX_POST_CONTROL/);
  assert.throws(() => core.evalState({ ...interior, nested: [diag] }), /E_EX_POST_CONTROL/);
  assert.throws(() => core.evalState(Object.assign(Object.create({ s_epi: 1 }), interior)), /E_EX_POST_CONTROL/);
  const taintedGuard = interior.guard.slice();
  taintedGuard.sEpi = 1;
  assert.throws(() => core.evalState({ ...interior, guard: taintedGuard }), /E_EX_POST_CONTROL/);
  assert.throws(() => core.evalState(null), /E_EX_POST_CONTROL/);
  assert.throws(() => core.evalState([]), /E_EX_POST_CONTROL/);
  assert.throws(() => core.stepBilateral(diag, interior, okCoupling), /E_EX_POST_CONTROL/);
  assert.throws(() => core.stepBilateral(interior, diag, okCoupling), /E_EX_POST_CONTROL/);
  assert.throws(() => core.stepBilateral(interior, interior, diag), /E_EX_POST_CONTROL/);
  assert.throws(() => core.stepBilateral(interior, interior, { ...okCoupling, thetaBasin: 1 }), /E_EX_POST_CONTROL/);
  assert.throws(() => core.stepBilateral(interior, interior, { ...okCoupling, nested: diag }), /E_EX_POST_CONTROL/);
  assert.throws(() => core.stepBilateral(interior, interior, Object.assign(Object.create({ m_leontief: 1 }), okCoupling)), /E_EX_POST_CONTROL/);
  const cyclic = { ...interior };
  cyclic.self = cyclic;
  assert.equal(core.evalState(cyclic).verdict, "Interior");
  let reads = 0;
  const getterCoupling = { ...okCoupling };
  Object.defineProperty(getterCoupling, "tauLoopA", { enumerable: true, get() { reads += 1; return 8; } });
  assert.equal(core.stepBilateral(interior, interior, getterCoupling).tempoAdvantageA, true);
  assert.equal(reads, 1);

  async function loadMockWasm(patchOut) {
    let regMock = null;
    const mem = new WebAssembly.Memory({ initial: 1 });
    const mockCtx = vm.createContext({
      Array, BigInt, DataView, Error, JSON, Math, Number, Object, Promise, Uint8Array, parseInt, setTimeout, clearTimeout,
      WebAssembly: {
        Module: { imports: () => [], exports: () => [{ name: "abi_version" }, { name: "step_bilateral" }] },
        instantiate: async () => ({
          module: {},
          instance: {
            exports: {
              memory: mem, abi_version: () => 3n, vectors_hash: () => 0, step: () => 0, accept: () => 0, diagnose: () => 0,
              step_bilateral: (_a, _b, _c, oPtr) => {
                const dv = new DataView(mem.buffer);
                new Uint8Array(mem.buffer, oPtr, 160).fill(0);
                dv.setInt32(oPtr, 0, true); dv.setInt32(oPtr + 4, 0, true);
                patchOut(dv, oPtr);
                return 0;
              },
            },
          },
        }),
      },
      window: {
        __stochShell: {
          getSiteRoot: () => "/", bytesToHex: () => "", mt: (_k, fb) => fb, makeEl: fakeEl,
          copyText: async () => {}, createTabbedModal: () => ({ mdl: { open: () => {} }, panels: {} }),
          registerFeature: (name, mod) => { if (name === "wasm-lab") regMock = mod; },
        },
        fetch: async () => ({ ok: true, status: 200, arrayBuffer: async () => new ArrayBuffer(8) }),
      },
    });
    vm.runInContext(code, mockCtx);
    return regMock.loadWasmCore();
  }
  assert.equal((await loadMockWasm((dv, o) => dv.setInt32(o + 8 + 12, 1, true))).stepBilateral(interior, interior, okCoupling).err, -14);
  assert.equal((await loadMockWasm((dv, o) => dv.setUint32(o + 8 + 60, 1, true))).stepBilateral(interior, interior, okCoupling).err, -14);
  assert.equal((await loadMockWasm((dv, o) => dv.setInt32(o + 72 + 12, 1, true))).stepBilateral(interior, interior, okCoupling).err, -14);
  assert.equal((await loadMockWasm((dv, o) => dv.setUint32(o + 72 + 16, 1, true))).stepBilateral(interior, interior, okCoupling).err, -14);
  assert.equal((await loadMockWasm((dv, o) => dv.setUint32(o + 156, 1, true))).stepBilateral(interior, interior, okCoupling).err, -14);
  assert.equal((await loadMockWasm((dv, o) => dv.setInt32(o, 1, true))).stepBilateral(interior, interior, okCoupling).err, -101);
  assert.equal((await loadMockWasm((dv, o) => dv.setBigInt64(o + 136, 1000001n, true))).stepBilateral(interior, interior, okCoupling).err, -102);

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
  t7Btn.listeners.click[0]();

  const initSel = findByAttr(probePanel, "title", "initiative");
  assert.ok(initSel && initSel.listeners.change, "expected initiative select");
  initSel.value = "3";
  initSel.listeners.change[0]();
  assert.match(collectText(outBox), /accept\(\): Interior/);
  const metisBtn = findByAttr(probePanel, "title", "metis_firewall_breached");
  assert.ok(metisBtn && metisBtn.listeners.click, "expected metis_firewall_breached toggle");
  metisBtn.listeners.click[0]();
  assert.match(collectText(outBox), /step\(\): Quarantine/);
  metisBtn.listeners.click[0]();
  const bondBtn = findByAttr(probePanel, "title", "commitment_unbonded");
  assert.ok(bondBtn && bondBtn.listeners.click, "expected commitment_unbonded toggle");
  bondBtn.listeners.click[0]();
  assert.match(collectText(outBox), /step\(\): Quarantine/);
});

test("atlas.js selects Horizon for canonical-64 51..64, preserves legacy S*R*, and derives chapter number from sel.file", async () => {
  const code = await readFile(join(root, "theme/modules/atlas.js"), "utf8");
  const makeNode = (tag, cls, attrs, text) => {
    const el = {
      tag, cls: cls || "", attrs: { ...(attrs || {}) }, children: [], listeners: {},
      value: "", hidden: false, _text: text !== undefined && text !== null ? String(text) : "",
      appendChild(ch) { this.children.push(ch); return ch; },
      setAttribute(k, v) { this.attrs[k] = String(v); },
      addEventListener(t, fn) { (this.listeners[t] ||= []).push(fn); },
      contains() { return false; },
      querySelector() { return null; },
    };
    Object.defineProperty(el, "innerHTML", { get() { return ""; }, set(v) { if (v === "") this.children = []; } });
    Object.defineProperty(el, "textContent", { get() { return this._text; }, set(v) { this._text = String(v); } });
    return el;
  };
  const collectText = (n) => [n._text || "", ...(n.children || []).map(collectText)].join(" ");
  const sampleAtlas = {
    doors: [{ id: "d1", title: "Room 1", orders: ["S1R1", "S1R4"] }],
    orders: [
      { order: "S1R1", ch: 56, file: "41-industrial-supply-chains.html", name: "Supply", stratum: "S1", primary: "T5", triple: ["T1", "T4", "T5"], regime: "R1", parents: [] },
      { order: "S1R4", ch: 56, file: "44-other.html", name: "Other", stratum: "S1", primary: "T5", triple: ["T1", "T4", "T5"], regime: "R4", parents: [] },
    ],
    g1Edges: [], j73Edges: [],
    timeline: [
      { site: "T1", window: "W1", title: "Canon", note: "n", laminar: 51, laminarFile: "51-posture.html", superposed: 58, superFile: "58-fracturing.html" },
      { site: "T2", window: "W2", title: "Legacy", note: "n", laminar: 91, laminarFile: "91-old.html", superposed: 98, superFile: "98-old.html" },
    ],
  };
  async function runOpen(pageFile, chNum, visitedMap = {}) {
    let reg = null, modalOpts = null, panels = null;
    const ctx = vm.createContext({
      Array, Object, String, Math, Promise, parseInt,
      document: { activeElement: null, createTextNode: (t) => makeNode("#text", "", null, t) },
      window: {
        __stochShell: {
          readJson: () => visitedMap, writeJson: () => {},
          getChapterNum: () => chNum, getCurrentPageFile: () => pageFile,
          mt: (_k, fb, v) => (v !== undefined ? String(fb).replace("{v}", String(v)) : fb),
          makeEl: makeNode, svgEl: (t, a, txt) => makeNode(t, "", a, txt),
          makeSegRow: () => ({ el: makeNode("div") }),
          chapterHref: (f) => "./" + f,
          fetchJson: async () => sampleAtlas,
          createTabbedModal: (opts) => {
            modalOpts = opts;
            panels = { dual: makeNode("div"), horizon: makeNode("div") };
            return { mdl: { open: () => {}, close: () => {} }, panels };
          },
          registerFeature: (name, mod) => { if (name === "atlas") reg = mod; },
        },
      },
    });
    vm.runInContext(code, ctx);
    reg.openAtlas(null);
    await new Promise((r) => setTimeout(r, 10));
    return { initialTab: modalOpts.initialTab, dual: panels.dual, dualText: collectText(panels.dual), horizonText: collectText(panels.horizon) };
  }
  const findOrder = (node, id) => {
    if (node.attrs && node.attrs["data-order"] === id) return node;
    for (const ch of node.children || []) { const hit = findOrder(ch, id); if (hit) return hit; }
    return null;
  };
  const c51 = await runOpen("51-posture-before-the-bowstring-draws.html", 51, { "41": 1 });
  assert.equal(c51.initialTab, "horizon");
  assert.match(c51.horizonText, /Book VII · Ch\. 51 \(Laminar\)/);
  assert.match(c51.horizonText, /Book VIII · Ch\. 58 \(Superposed\)/);
  assert.match(c51.horizonText, /Part VI · Ch\. 91 \(Laminar\)/);
  assert.match(c51.dualText, /S1R1 \(Ch\. 41\)/);
  assert.match(c51.dualText, /Open Ch\. 41 →/);
  assert.match(c51.dualText, /Visited: 1\/35/);
  assert.equal(findOrder(c51.dual, "S1R4").children[0].attrs.cy, 250);
  const cNoHit = await runOpen("56-canonical-axis.html", 56, { "56": 1 });
  assert.equal(cNoHit.initialTab, "horizon");
  assert.match(cNoHit.dualText, /Visited: 0\/35/);
  const leg = await runOpen("56-s1-r1-legacy.html", 56, { "56": 1 });
  assert.equal(leg.initialTab, "dual");
  assert.match(leg.dualText, /Visited: 2\/35/);
});

test("mathjax.js injectCircuitMinimap handles canonical-64 Book VII/VIII and legacy Part V pages", async () => {
  const mathSrc = await readFile(join(root, "mathjax.js"), "utf8");
  const fnMatch = mathSrc.match(/function injectCircuitMinimap\(root\)[\s\S]*?\n  function enhancePedagogicalCallouts/);
  assert.ok(fnMatch, "Expected injectCircuitMinimap in mathjax.js");
  const snippet = fnMatch[0].replace(/\n  function enhancePedagogicalCallouts$/, "");
  const makeNode = (tag, cls, attrs, text) => ({
    tag, cls: cls || "", attrs: { ...(attrs || {}) }, children: [],
    _text: text !== undefined && text !== null ? String(text) : "",
    appendChild(ch) { this.children.push(ch); return ch; },
    addEventListener() {},
  });
  const collectText = (n) => [n._text || "", ...(n.children || []).map(collectText)].join(" ");
  function runMinimap(pageFile, chNum, bqTexts = []) {
    let inserted = null;
    const masthead = {
      querySelector: () => ({ getAttribute: () => "", textContent: "" }),
      insertAdjacentElement: (_pos, el) => { inserted = el; },
    };
    const rootEl = {
      querySelector: (sel) => (sel === "figure.stoch-logo-figure" ? masthead : null),
      querySelectorAll: (sel) => (sel === "blockquote" ? bqTexts.map((t) => ({ textContent: t })) : []),
    };
    const circuitSites = {
      T1: { axis: "epi", label: "T1", crossing: "c1" }, T2: { axis: "epi", label: "T2", crossing: "c2" },
      T3: { axis: "epi", label: "T3", crossing: "c3" }, T4: { axis: "vital", label: "T4", crossing: "c4" },
      T5: { axis: "vital", label: "T5", crossing: "c5" }, T6: { axis: "gov", label: "T6", crossing: "c6" },
      T7: { axis: "gov", label: "T7", crossing: "c7" },
    };
    const ctx = vm.createContext({
      Array, Object, String, Math, parseInt,
      CIRCUIT_SITES: circuitSites,
      getCircuitSites: () => circuitSites,
      getCurrentPageFile: () => pageFile,
      getChapterNum: () => chNum,
      buildCircuitMiniSvg: (activeSet, primarySite) => makeNode("svg", "", { active: Object.keys(activeSet).join(","), primary: primarySite }),
      makeEl: makeNode,
      mt: (_k, fb, v) => (v !== undefined ? String(fb).replace("{v}", String(v)) : fb),
      openFeature: () => {},
    });
    vm.runInContext(snippet, ctx);
    ctx.injectCircuitMinimap(rootEl);
    assert.ok(inserted, "expected minimap aside for " + pageFile);
    return {
      mode: inserted.attrs["data-minimap-mode"],
      svg: inserted.children[0].children[0].attrs,
      text: collectText(inserted),
    };
  }
  const m51 = runMinimap("51-posture.html", 51);
  assert.equal(m51.mode, "book-vii");
  assert.deepEqual(m51.svg, { active: "T1", primary: "T1" });
  assert.match(m51.text, /Book VII Laminar · CH51 · T1/);
  const m56 = runMinimap("56-axis.html", 56);
  assert.equal(m56.mode, "book-vii");
  assert.deepEqual(m56.svg, { active: "T6", primary: "T6" });
  assert.match(m56.text, /Book VII Laminar · CH56 · T6/);
  const m91 = runMinimap("91-legacy-laminar.html", 91);
  assert.equal(m91.mode, "part-vi");
  assert.match(m91.text, /Part VI Laminar Station · CH91 · T1/);
  const m63 = runMinimap("63-superposed.html", 63);
  assert.equal(m63.mode, "book-viii");
  assert.deepEqual(m63.svg, { active: "T1,T2,T3,T4,T5,T6,T7", primary: "T6" });
  assert.match(m63.text, /Book VIII Superposed · CH63 · T6/);
  const mLeg = runMinimap("51-s1-r1-legacy.html", 51);
  assert.equal(mLeg.mode, "part-v");
  assert.match(mLeg.text, /S1R1 · CH51 · T5\*/);
  const mBq = runMinimap("61-legacy-bq.html", 61, ["Quotient S2R3 · T1* · (2, 0, 1)"]);
  assert.equal(mBq.mode, "part-v");
  assert.match(mBq.text, /S2R3 · CH61 · T1\*/);
});

// ---------------------------------------------------------------------------
// 4. Strategic Wargame (wargame.js & wargame-autopsy.js) tests
// ---------------------------------------------------------------------------

function loadRealWargameJson() {
  const stdout = execFileSync(
    "python3",
    [
      "-c",
      "import json, sys; sys.path.insert(0, 'tools'); from build_web_assets import build_provenance_json, build_wargame_json; print(json.dumps(build_wargame_json(build_provenance_json()), separators=(',', ':')))",
    ],
    { cwd: root, encoding: "utf8", maxBuffer: 16 * 1024 * 1024 },
  );
  return JSON.parse(stdout);
}

test("wargame.js and wargame-autopsy.js enforce Reflexive Brake 4, live ABI v3 regimes, ex-post-only autopsy, and vault schema parity", async () => {
  const wgCode = await readFile(join(root, "theme/modules/wargame.js"), "utf8");
  const autCode = await readFile(join(root, "theme/modules/wargame-autopsy.js"), "utf8");
  const wasmLabCode = await readFile(join(root, "theme/modules/wasm-lab.js"), "utf8");
  const anagCode = await readFile(join(root, "theme/modules/anagnorisis.js"), "utf8");

  // Hard Brake 4 static rule: zero case-insensitive matches for "diagnose" in wargame.js
  assert.equal(/diagnose/i.test(wgCode), false, "wargame.js must contain zero matches for 'diagnose'");

  // Load real validated wargame.json directly from build_web_assets.py
  const wgData = loadRealWargameJson();
  assert.equal(wgData.version, 1);
  assert.equal(wgData.abiVersion, 3);
  assert.equal(wgData.arenas.length, 8);

  const ab = wasmBytes.buffer.slice(wasmBytes.byteOffset, wasmBytes.byteOffset + wasmBytes.byteLength);
  const store = new Map();
  const features = {};
  let panels = {};
  let activeTab = "arenas";
  let diagnoseCalls = 0;

  const makeNode = (tag, cls, attrs, text) => {
    const el = {
      tag: String(tag || "div").toUpperCase(),
      cls: cls || "",
      attrs: { ...(attrs || {}) },
      children: [],
      childNodes: [],
      listeners: {},
      hidden: false,
      disabled: false,
      _text: text !== undefined && text !== null ? String(text) : "",
      appendChild(ch) {
        this.children.push(ch);
        this.childNodes.push(ch);
        return ch;
      },
      setAttribute(k, v) { this.attrs[k] = String(v); },
      getAttribute(k) { return Object.prototype.hasOwnProperty.call(this.attrs, k) ? this.attrs[k] : null; },
      removeAttribute(k) { delete this.attrs[k]; },
      addEventListener(type, fn) { (this.listeners[type] ||= []).push(fn); },
      click() {
        if (this.disabled) return;
        for (const fn of this.listeners.click || []) fn({ target: this, currentTarget: this });
      },
    };
    Object.defineProperty(el, "innerHTML", {
      get() { return ""; },
      set(val) { if (val === "") { this.children = []; this.childNodes = []; } },
    });
    Object.defineProperty(el, "textContent", {
      get() { return this._text; },
      set(val) {
        this._text = String(val);
        this.children = [];
        this.childNodes = [];
      },
    });
    return el;
  };
  const collectText = (n) => [n._text || "", ...(n.children || []).map(collectText)].join(" ");
  const findAll = (n, pred, out = []) => {
    if (pred(n)) out.push(n);
    for (const ch of n.children || []) findAll(ch, pred, out);
    return out;
  };
  const findOne = (n, pred) => findAll(n, pred)[0] || null;

  let wrappedCore = null;
  const ctx = vm.createContext({
    Array, BigInt, DataView, Date, Error, JSON, Math, Number, Object, Promise, RegExp, String, Uint8Array, WebAssembly,
    parseInt, setTimeout, clearTimeout,
    window: {
      __stochShell: {
        getSiteRoot: () => "/",
        bytesToHex: (buf) => Buffer.from(buf).toString("hex"),
        mt: (_k, fb, v) => (v !== undefined ? String(fb).replace("{v}", String(v)) : fb),
        makeEl: makeNode,
        chapterHref: (f) => "./" + f,
        readJson: (k, fb) => (store.has(k) ? JSON.parse(store.get(k)) : fb),
        writeJson: (k, v) => { store.set(k, JSON.stringify(v)); },
        copyText: async () => {},
        fetchJson: async (name) => {
          assert.equal(name, "wargame.json");
          return wgData;
        },
        loadModule: async (name) => {
          if (name === "wasm-lab") {
            return {
              loadWasmCore: async () => {
                const rawCore = await features["wasm-lab"].loadWasmCore();
                wrappedCore = {
                  ...rawCore,
                  diagnose(steps) {
                    diagnoseCalls += 1;
                    return rawCore.diagnose(steps);
                  },
                };
                return wrappedCore;
              },
            };
          }
          if (name === "wargame-autopsy") return features["wargame-autopsy"];
          if (name === "anagnorisis") return features["anagnorisis"];
          throw new Error("Unexpected loadModule: " + name);
        },
        createTabbedModal: (opts) => {
          panels = {};
          for (const [id] of opts.tabs) panels[id] = makeNode("div", "stoch-panel", { id: opts.id + "-panel-" + id });
          activeTab = opts.tabs[0][0];
          return {
            mdl: { open: () => {}, close: () => {} },
            panels,
            activate: (id) => { activeTab = id; },
          };
        },
        registerFeature: (name, api) => { features[name] = api; },
      },
      fetch: async (url) => {
        assert.equal(url, "/assets/stoch_abi.wasm");
        return { ok: true, status: 200, arrayBuffer: async () => ab };
      },
    },
  });

  vm.runInContext(wasmLabCode, ctx);
  vm.runInContext(anagCode, ctx);
  vm.runInContext(wgCode, ctx);
  vm.runInContext(autCode, ctx);

  const wg = features.wargame;
  const aut = features["wargame-autopsy"];
  const anag = features.anagnorisis;
  assert.ok(wg && aut && anag);

  // 1. sanitizeLog prototype-pollution, invalid arena id, and 32-entry cap checks
  assert.deepEqual(plain(wg.sanitizeLog(null)), []);
  const polluted = [
    JSON.parse('{"id":"a1","turns":3,"at":"2026-12-20T00:00:00.000Z","__proto__":{"polluted":true}}'),
    { id: "a2", turns: 3, at: "2026-12-20T00:00:00.000Z", constructor: {} },
    { id: "a3", turns: 3, at: "2026-12-20T00:00:00.000Z", prototype: {} },
    { id: "a9", turns: 3, at: "2026-12-20T00:00:00.000Z" },
    { id: "a1", turns: 4, at: "2026-12-20T00:00:00.000Z" },
    { id: "a1", turns: -1, at: "2026-12-20T00:00:00.000Z" },
    ...Array.from({ length: 40 }, (_, i) => ({
      id: "a" + ((i % 8) + 1),
      turns: 3,
      at: i === 0 ? "2026-12-20T00:00:00.000Z" : "not-an-iso-date",
      earlyStop: i === 0 ? "halt" : (i === 1 ? true : ""),
    })),
  ];
  const cleanedLog = wg.sanitizeLog(polluted);
  assert.equal(cleanedLog.length, 32);
  assert.equal(cleanedLog[0].earlyStop, "halt");
  assert.equal(cleanedLog[0].at, "2026-12-20T00:00:00.000Z");
  assert.equal(cleanedLog[1].earlyStop, "");
  assert.equal(cleanedLog[1].at, "");
  assert.equal(cleanedLog.every((e) => /^a[1-8]$/.test(e.id)), true);

  // 2. evaluateTurn across ALL 8 arenas (a1-a8) on live stoch_abi.wasm with diagnose spy
  const rawCore = await features["wasm-lab"].loadWasmCore();
  const spyCore = {
    ...rawCore,
    diagnose(steps) {
      diagnoseCalls += 1;
      return rawCore.diagnose(steps);
    },
  };
  for (const arena of wgData.arenas) {
    let curA = wg.buildTurnState(arena.baseState, null);
    let curB = arena.mode === "bilateral" ? wg.buildTurnState(arena.baseOpponent, null) : null;
    for (const turn of arena.turns) {
      for (const ch of turn.choices) {
        const res = wg.evaluateTurn(arena, curA, curB, ch, spyCore);
        assert.ok(res.evalRes, `missing evalRes for ${arena.id}.t${turn.index}.${ch.id}`);
        assert.equal(res.evalRes.rTag >= 0, true, `unexpected rTag for ${arena.id}.t${turn.index}.${ch.id}`);
        if (arena.mode === "bilateral") {
          assert.equal(res.bilateral.err, undefined, `bilateral error for ${arena.id}.t${turn.index}.${ch.id}`);
        }
        if (arena.id === "a3" && turn.index === 0 && ch.id === "c2") {
          assert.equal(res.evalRes.regime, "Quarantine");
          assert.equal(res.evalRes.payload1, 3);
        }
        if (arena.id === "a4" && turn.index === 0 && ch.id === "c2") {
          assert.equal(res.bilateral.chatteringA, true);
        }
        if (arena.id === "a4" && turn.index === 0 && ch.id === "c3") {
          assert.equal(res.bilateral.regimeA.name, "Quarantine");
          assert.equal(res.bilateral.regimeA.payload1, 5);
        }
        if (arena.id === "a5" && turn.index === 1 && ch.id === "c2") {
          assert.equal(res.evalRes.regime, "Quarantine");
          assert.equal(res.evalRes.payload1, 7);
        }
        if (arena.id === "a8" && turn.index === 0 && ch.id === "c1") {
          assert.equal(res.bilateral.basinBBreached, false);
          assert.equal(res.bilateral.tempoAdvantageA, true);
        }
        if (arena.id === "a8" && turn.index === 0 && ch.id === "c2") {
          assert.equal(res.bilateral.basinBBreached, true);
          assert.equal(res.bilateral.regimeA.name, "Quarantine");
          assert.equal(res.bilateral.regimeA.payload1, 7);
        }
      }
      const next = wg.evaluateTurn(arena, curA, curB, turn.choices[0], spyCore);
      curA = next.nextA;
      curB = next.nextB;
    }
  }
  assert.equal(diagnoseCalls, 0, "diagnose() must never run during evaluateTurn across a1-a8");

  // 3. renderAutopsy fail-closed guard when unsealed or truthy non-boolean (Gov F1)
  const lockBox = makeNode("div");
  for (const badSession of [null, undefined, {}, { sealed: false }, { sealed: 1 }, { sealed: "false" }, { sealed: [] }, { sealed: {} }]) {
    const before = diagnoseCalls;
    assert.deepEqual(plain(aut.renderAutopsy(lockBox, badSession, spyCore, null)), { err: "E_NOT_SEALED" });
    assert.equal(diagnoseCalls, before, `diagnose() must not fire for ${JSON.stringify(badSession)}`);
  }

  // 4. classifyCollapse categorical branches (Gov F2 / Web F1)
  assert.equal(aut.classifyCollapse(null, null), "Unparsable Trajectory");
  assert.equal(aut.classifyCollapse({ err: -14 }, null), "Unparsable Trajectory");
  assert.equal(
    aut.classifyCollapse(spyCore.diagnose([]), null),
    "Indeterminate — Missing Axis / Incomplete Fold",
  );
  diagnoseCalls -= 1;
  assert.equal(
    aut.classifyCollapse({ sEpi: "690000", sVital: "-1", sGov: "680000", thetaBasin: "520000", bindingAxis: "None", absorbed: true, ruinStep: "0" }, null),
    "Absorbed at Initial Step (t = 0) — Vital Ruin",
  );
  assert.equal(aut.classifyCollapse({ sEpi: "500000", sVital: "500000", sGov: "200000", thetaBasin: "0", bindingAxis: "Governance (G)", absorbed: false, ruinStep: "-1" }, null), "Cross-Perimeter Basin Displacement");
  assert.equal(aut.classifyCollapse({ sEpi: "200000", sVital: "500000", sGov: "500000", thetaBasin: "500000", bindingAxis: "Epistemic (E)", absorbed: false, ruinStep: "-1" }, { basinBreached: true }), "Cross-Perimeter Basin Displacement");
  assert.match(aut.classifyCollapse({ sEpi: "50000", sVital: "500000", sGov: "500000", thetaBasin: "500000", bindingAxis: "Epistemic (E)", bindingAxes: ["Epistemic (E)"], absorbed: false, ruinStep: "-1" }, null), /Collapse Proposition 1/);
  assert.match(aut.classifyCollapse({ sEpi: "500000", sVital: "50000", sGov: "500000", thetaBasin: "500000", bindingAxis: "Vital (V)", bindingAxes: ["Vital (V)"], absorbed: false, ruinStep: "-1" }, null), /Collapse Proposition 2/);
  assert.match(aut.classifyCollapse({ sEpi: "500000", sVital: "-1", sGov: "500000", thetaBasin: "500000", bindingAxis: "None", absorbed: true, ruinStep: "1" }, null), /Indeterminate|Collapse Proposition 2/);
  assert.match(aut.classifyCollapse({ sEpi: "500000", sVital: "500000", sGov: "50000", thetaBasin: "500000", bindingAxis: "Governance (G)", bindingAxes: ["Governance (G)"], absorbed: false, ruinStep: "-1" }, null), /Collapse Proposition 3/);
  assert.match(aut.classifyCollapse({ sEpi: "720000", sVital: "730000", sGov: "700000", thetaBasin: "760000", bindingAxis: "Governance (G)", bindingAxes: ["Governance (G)"], absorbed: false, ruinStep: "-1" }, null), /Viable Trajectory — Weakest Axis:.*Political \(G\)/);
  assert.equal(aut.classifyCollapse({ sEpi: "-1", sVital: "730000", sGov: "710000", thetaBasin: "760000", bindingAxis: "None", absorbed: false, ruinStep: "-1" }, null), "Indeterminate — Missing Axis / Incomplete Fold");

  // 5. Full openWargame UI flow on Arena VIII (a8)
  const BRAKE4_LEAK_RE = /M_Leontief|sEpi|sVital|sGov|thetaBasin|\u0398_basin|\u03b8_basin/i;
  wg.openWargame(null);
  await new Promise((r) => setTimeout(r, 25));

  const arenaCards = findAll(panels.arenas, (n) => !!n.getAttribute("data-arena-id"));
  assert.equal(arenaCards.length, 8);
  const a8Card = arenaCards.find((c) => c.getAttribute("data-arena-id") === "a8");
  assert.ok(a8Card);
  a8Card.click();
  assert.equal(activeTab, "play");

  // Before sealing: play DOM clean and autopsy tab locked
  assert.equal(BRAKE4_LEAK_RE.test(collectText(panels.play)), false);
  assert.match(collectText(panels.autopsy), /Reflexive Brake 4/);
  assert.equal(diagnoseCalls, 0);

  // Play all 3 turns on a8: basin-breach path on turn 1 (choice idx 1), then 0, 0
  const choicesSeq = ["1", "0", "0"];
  for (let i = 0; i < choicesSeq.length; i++) {
    const btn = findOne(panels.play, (n) => n.getAttribute("data-choice-idx") === choicesSeq[i]);
    assert.ok(btn, `missing choice button idx=${choicesSeq[i]} on turn ${i}`);
    btn.click();
    const playText = collectText(panels.play);
    assert.equal(BRAKE4_LEAK_RE.test(playText), false, `Brake 4 leak in play tab after turn ${i}`);
    assert.equal(diagnoseCalls, 0, `diagnose() fired before unseal on turn ${i}`);
    if (i === 0) {
      assert.match(playText, /Quarantine/);
      assert.match(playText, /Basin B: breached/);
    }
  }

  const unsealBtn = findOne(panels.play, (n) => n.getAttribute("data-wg-action") === "unseal");
  assert.ok(unsealBtn, "expected [data-wg-action='unseal'] after turn 3");
  assert.equal(diagnoseCalls, 0, "diagnose() must stay 0 before clicking unseal");

  unsealBtn.click();
  await new Promise((r) => setTimeout(r, 25));
  assert.equal(activeTab, "autopsy");
  assert.equal(diagnoseCalls, 1, "diagnose() must run exactly once on unseal");

  const autopsyRoot = findOne(panels.autopsy, (n) => n.getAttribute("data-wg-autopsy") === "ready");
  assert.ok(autopsyRoot, "expected [data-wg-autopsy='ready'] after unseal");
  const autText = collectText(autopsyRoot);
  assert.match(autText, /Cross-Perimeter Basin Displacement/);
  assert.match(autText, /M_Leontief/);
  assert.match(autText, /\u0398_basin/);
  assert.equal(/%/.test(autText), false, "autopsy must contain zero '%' percentages");
  assert.equal(/\bgrade\s+[A-F][+-]?\b/i.test(autText), false, "autopsy must contain zero letter grades");
  assert.equal(/\b(?:score|totalScore|weighted sum|leaderboard)\b|\b\d+\s*\/\s*(?:5|10|100)\b/i.test(autText), false, "autopsy must contain zero scalar scores");

  const SAFE_PAGE_FILE_RE = /^[a-z0-9][a-z0-9._-]*\.html$/;
  const links = findAll(autopsyRoot, (n) => n.tag === "A" && n.getAttribute("href") !== null);
  const doiLinks = [];
  const chapterLinks = [];
  for (const a of links) {
    const href = a.getAttribute("href");
    if (/^https?:\/\//i.test(href)) {
      doiLinks.push(href);
      assert.equal(a.getAttribute("target"), "_blank");
      assert.equal(a.getAttribute("rel"), "noopener noreferrer");
    } else {
      const stripped = href.replace(/^\.\//, "");
      assert.equal(SAFE_PAGE_FILE_RE.test(stripped), true, `unsafe chapter link ${href}`);
      chapterLinks.push(stripped);
    }
  }
  assert.ok(chapterLinks.length >= 1, "expected canonical-64 chapter links in autopsy");
  assert.ok(doiLinks.length >= 1, "expected DOI links in autopsy");

  // 6. buildVaultCapsule schema compatibility with anagnorisis.js sanitizeCapsule
  const a8 = wgData.arenas.find((a) => a.id === "a8");
  const diagSample = wrappedCore.diagnose([
    { e: 700000, v: 720000, g: 200000, theta: 0, absorbed: 0, reserve: 260 },
  ]);
  const cap = aut.buildVaultCapsule(
    a8,
    { triples: [{ e: 700000, v: 720000, g: 200000, theta: 0, absorbed: 0, reserve: 260 }], basinBreached: true },
    diagSample,
    "a".repeat(64),
  );
  assert.equal(cap.schema, "stoch-capsule-v1");
  const sanitized = anag.sanitizeCapsule(cap);
  assert.ok(sanitized, "buildVaultCapsule output must pass anagnorisis.js sanitizeCapsule()");
  assert.equal(sanitized.schema, "stoch-capsule-v1");
  assert.equal(sanitized.caseId, "wargame-a8");
  assert.equal(sanitized.indicatorFold.thetaBasin, "0");
});

test("wargame.js and wargame-autopsy.js close Wave 5B audit findings (Gov F1-F3, Web F1-F6)", async () => {
  const wgCode = await readFile(join(root, "theme/modules/wargame.js"), "utf8");
  const autCode = await readFile(join(root, "theme/modules/wargame-autopsy.js"), "utf8");
  const wasmLabCode = await readFile(join(root, "theme/modules/wasm-lab.js"), "utf8");
  const anagCode = await readFile(join(root, "theme/modules/anagnorisis.js"), "utf8");
  const wgData = loadRealWargameJson();
  const ab = wasmBytes.buffer.slice(wasmBytes.byteOffset, wasmBytes.byteOffset + wasmBytes.byteLength);

  const store = new Map();
  const features = {};
  const doc = { activeElement: null };
  let panels = {};
  let activeTab = "arenas";
  let diagnoseCalls = 0;
  let coreOverride = null;
  let autopsyLoadHook = null;
  let anagMode = "normal";

  const makeNode = (tag, cls, attrs, text) => {
    const el = {
      tag: String(tag || "div").toUpperCase(),
      cls: cls || "",
      attrs: { ...(attrs || {}) },
      children: [],
      childNodes: [],
      listeners: {},
      hidden: false,
      disabled: false,
      _text: text !== undefined && text !== null ? String(text) : "",
      appendChild(ch) { this.children.push(ch); this.childNodes.push(ch); return ch; },
      setAttribute(k, v) { this.attrs[k] = String(v); },
      getAttribute(k) { return Object.prototype.hasOwnProperty.call(this.attrs, k) ? this.attrs[k] : null; },
      removeAttribute(k) { delete this.attrs[k]; },
      addEventListener(type, fn) { (this.listeners[type] ||= []).push(fn); },
      focus() { doc.activeElement = this; },
      click() {
        if (this.disabled) return;
        for (const fn of this.listeners.click || []) fn({ target: this, currentTarget: this });
      },
    };
    Object.defineProperty(el, "innerHTML", {
      get() { return ""; },
      set(val) { if (val === "") { this.children = []; this.childNodes = []; } },
    });
    Object.defineProperty(el, "textContent", {
      get() { return this._text; },
      set(val) { this._text = String(val); this.children = []; this.childNodes = []; },
    });
    return el;
  };
  const collectText = (n) => [n._text || "", ...(n.children || []).map(collectText)].join(" ");
  const findAll = (n, pred, out = []) => {
    if (pred(n)) out.push(n);
    for (const ch of n.children || []) findAll(ch, pred, out);
    return out;
  };
  const findOne = (n, pred) => findAll(n, pred)[0] || null;

  const ctx = vm.createContext({
    Array, BigInt, DataView, Date, Error, JSON, Math, Number, Object, Promise, RegExp, String, Uint8Array, WeakMap, WebAssembly,
    parseInt, setTimeout, clearTimeout,
    document: doc,
    window: {
      __stochShell: {
        getSiteRoot: () => "/",
        bytesToHex: (buf) => Buffer.from(buf).toString("hex"),
        mt: (_k, fb, v) => (v !== undefined ? String(fb).replace("{v}", String(v)) : fb),
        makeEl: makeNode,
        chapterHref: (f) => "./" + f,
        readJson: (k, fb) => (store.has(k) ? JSON.parse(store.get(k)) : fb),
        writeJson: (k, v) => { store.set(k, JSON.stringify(v)); },
        copyText: async () => {},
        fetchJson: async () => wgData,
        loadModule: async (name) => {
          if (name === "wasm-lab") {
            return {
              loadWasmCore: async () => {
                if (coreOverride) return coreOverride;
                const rawCore = await features["wasm-lab"].loadWasmCore();
                return {
                  ...rawCore,
                  diagnose(steps) { diagnoseCalls += 1; return rawCore.diagnose(steps); },
                };
              },
            };
          }
          if (name === "wargame-autopsy") {
            if (autopsyLoadHook) return autopsyLoadHook(features["wargame-autopsy"]);
            return features["wargame-autopsy"];
          }
          if (name === "anagnorisis") {
            if (anagMode === "no-crypto") return { canonicalPayload: () => "{}", sha256Hex: async () => null };
            return features.anagnorisis;
          }
          throw new Error("Unexpected loadModule: " + name);
        },
        createTabbedModal: (opts) => {
          panels = {};
          for (const [id] of opts.tabs) panels[id] = makeNode("div", "stoch-panel", { id: opts.id + "-panel-" + id });
          activeTab = opts.tabs[0][0];
          return {
            mdl: { open: () => {}, close: () => {} },
            panels,
            activate: (id) => { activeTab = id; },
          };
        },
        registerFeature: (name, api) => { features[name] = api; },
      },
      fetch: async () => ({ ok: true, status: 200, arrayBuffer: async () => ab }),
    },
  });

  vm.runInContext(wasmLabCode, ctx);
  vm.runInContext(anagCode, ctx);
  vm.runInContext(wgCode, ctx);
  vm.runInContext(autCode, ctx);

  const wg = features.wargame;
  const aut = features["wargame-autopsy"];
  const rawCore = await features["wasm-lab"].loadWasmCore();
  const spyCore = {
    ...rawCore,
    diagnose(steps) { diagnoseCalls += 1; return rawCore.diagnose(steps); },
  };
  const a8 = wgData.arenas.find((a) => a.id === "a8");
  const a3 = wgData.arenas.find((a) => a.id === "a3");

  // Gov F1: strict boolean seal check
  const lockBox = makeNode("div");
  for (const badSession of [null, undefined, {}, { sealed: false }, { sealed: 1 }, { sealed: "false" }, { sealed: [] }, { sealed: {} }]) {
    const prev = diagnoseCalls;
    assert.deepEqual(plain(aut.renderAutopsy(lockBox, badSession, spyCore, null)), { err: "E_NOT_SEALED" });
    assert.equal(diagnoseCalls, prev);
  }

  // Gov F3: forged _autopsyDiag cannot bypass diagnose(), mutation invalidates WeakMap, { err } not cached
  const forged = {
    arena: a8,
    sealed: true,
    triples: [{ e: 0, v: -1, g: 0, theta: 0, absorbed: 1, reserve: 0 }],
    _autopsyDiag: { bindingAxis: "None", sEpi: "999999", sVital: "999999", sGov: "999999", thetaBasin: "999999", absorbed: false, ruinStep: "-1", terminalReserve: "999" },
  };
  const dBefore = diagnoseCalls;
  const forgedBox = makeNode("div");
  aut.renderAutopsy(forgedBox, forged, spyCore, null);
  assert.equal(diagnoseCalls, dBefore + 1, "forged _autopsyDiag must not bypass core.diagnose()");
  const forgedText = collectText(forgedBox);
  assert.doesNotMatch(forgedText, /Viable Trajectory/);
  aut.renderAutopsy(forgedBox, forged, spyCore, null);
  assert.equal(diagnoseCalls, dBefore + 1, "unchanged sealed session should reuse WeakMap cache");
  forged.triples.push({ e: 700000, v: 700000, g: 700000, theta: 700000, absorbed: 0, reserve: 100 });
  aut.renderAutopsy(forgedBox, forged, spyCore, null);
  assert.equal(diagnoseCalls, dBefore + 2, "mutating session.triples must invalidate WeakMap cache");

  const errSession = { arena: a3, sealed: true, triples: [{ e: 700000, v: 700000, g: 700000, theta: 700000, absorbed: 0, reserve: 100 }] };
  const errDiag = aut.renderAutopsy(makeNode("div"), errSession, { diagnose: () => ({ err: -14 }) }, null);
  assert.equal(errDiag.err, -14);
  const dAfterErr = diagnoseCalls;
  const recovered = aut.renderAutopsy(makeNode("div"), errSession, spyCore, null);
  assert.equal(recovered.err, undefined);
  assert.equal(diagnoseCalls, dAfterErr + 1, "transient { err } must not be cached");

  // Gov F2 + Web F1/F5: real diagnose() -> classifyCollapse() sweep across all a1-a8 trajectories
  const evalPath = (arena, idxs) => {
    const triples = [];
    let basinBreached = false;
    let curA = wg.buildTurnState(arena.baseState, null);
    let curB = arena.mode === "bilateral" ? wg.buildTurnState(arena.baseOpponent, null) : null;
    for (let t = 0; t < arena.turns.length; t++) {
      const ch = arena.turns[t].choices[idxs[t]];
      const res = wg.evaluateTurn(arena, curA, curB, ch, rawCore);
      curA = res.nextA; curB = res.nextB;
      if (res.bilateral && !res.bilateral.err && res.bilateral.basinBBreached) basinBreached = true;
      triples.push({ e: ch.triple.e, v: ch.triple.v, g: ch.triple.g, theta: ch.triple.theta, absorbed: ch.triple.absorbed, reserve: ch.triple.reserve });
      const halt = (res.evalRes && res.evalRes.rTag === 4) || (res.bilateral && !res.bilateral.err && res.bilateral.regimeA.tag === 4);
      if (halt || ch.triple.absorbed === 1) break;
    }
    const diag = rawCore.diagnose(triples);
    return { diag, triples, cat: aut.classifyCollapse(diag, { arena, sealed: true, triples, basinBreached }) };
  };
  for (const arena of wgData.arenas) {
    for (let i0 = 0; i0 < 3; i0++) for (let i1 = 0; i1 < 3; i1++) for (let i2 = 0; i2 < 3; i2++) {
      const { diag, cat } = evalPath(arena, [i0, i1, i2]);
      if (diag.absorbed && String(diag.ruinStep) === "0") {
        assert.match(cat, /Absorbed at Initial Step|Vital Ruin/);
      } else if (diag.sEpi === "-1" || diag.sVital === "-1" || diag.sGov === "-1" || diag.thetaBasin === "-1") {
        assert.equal(cat, "Indeterminate — Missing Axis / Incomplete Fold", `${arena.id}[${i0},${i1},${i2}]`);
      }
      if (arena.id === "a3" && i0 === 0 && i1 === 0 && i2 === 0) assert.equal(cat, "Indeterminate — Missing Axis / Incomplete Fold");
      if (arena.id === "a6" && i0 === 0 && i1 === 1 && i2 === 2) assert.equal(cat, "Indeterminate — Missing Axis / Incomplete Fold");
      if ((arena.id === "a1" || arena.id === "a5") && i0 === 0 && i1 === 0 && i2 === 0) assert.match(cat, /^Viable Trajectory — Weakest Axis:/);
      if (arena.id === "a4" && i0 === 0 && i1 === 0 && i2 === 0) {
        assert.match(cat, /Epistemic/);
        assert.match(cat, /Political \(G\)/);
      }
      if (arena.id === "a8" && i0 === 1 && i1 === 0 && i2 === 0) assert.equal(cat, "Cross-Perimeter Basin Displacement");
    }
  }
  assert.equal(aut.classifyCollapse(rawCore.diagnose([]), null), "Indeterminate — Missing Axis / Incomplete Fold");
  const a2Ruin = evalPath(wgData.arenas.find((a) => a.id === "a2"), [1, 0, 0]);
  assert.match(a2Ruin.cat, /Absorbed at Initial Step/);

  // Gov R1: basin breach + absorption co-occurrence and pre-ruin missing vital telemetry
  for (const idx of [0, 1, 2]) {
    const { diag, triples, cat } = evalPath(a8, [1, 1, idx]);
    assert.equal(cat, "Cross-Perimeter Basin Displacement + Collapse Proposition 2 · Impotent Lucidity (Political (G))");
    const capP2 = aut.buildVaultCapsule(a8, { arena: a8, sealed: true, triples }, diag, "").p2;
    assert.match(capP2, /Cross-Perimeter Basin Displacement/);
    assert.match(capP2, /Collapse Proposition 2/);
    assert.match(capP2, /Political \(G\)/);
  }
  const preRuinMissingVital = rawCore.diagnose([
    { e: 700000, v: -1, g: 700000, theta: 700000, absorbed: 0, reserve: 50 },
    { e: 700000, v: -1, g: 700000, theta: 700000, absorbed: 1, reserve: 0 },
  ]);
  assert.equal(preRuinMissingVital.absorbed, true);
  assert.equal(preRuinMissingVital.sVital, "-1");
  assert.equal(
    aut.classifyCollapse(preRuinMissingVital, { arena: a8, sealed: true, triples: [] }),
    "Collapse Proposition 2 · Impotent Lucidity (Epistemic (E) & Political (G))",
  );

  // Web F3: buildVaultCapsule guards null / { err } / steps=257 / oversized aid
  const goodDiag = rawCore.diagnose([{ e: 700000, v: 700000, g: 700000, theta: 700000, absorbed: 0, reserve: 100 }]);
  assert.equal(aut.buildVaultCapsule(a8, { triples: [] }, null, ""), null);
  assert.equal(aut.buildVaultCapsule(a8, { triples: [] }, { err: -14 }, ""), null);
  assert.equal(aut.buildVaultCapsule(a8, { triples: new Array(257).fill({}) }, goodDiag, ""), null);
  const cleanIdCap = aut.buildVaultCapsule({ ...a8, id: "x".repeat(200) }, { triples: [{}] }, goodDiag, "");
  assert.equal(cleanIdCap.caseId, "wargame-arena");

  // Web F2: buildTurnState rejects unsafe prototype keys & ignores DIAG_KEYS
  assert.equal(wg.buildTurnState(a8.baseState, JSON.parse('{"__proto__":{"polluted":true}}')), null);
  const stripped = wg.buildTurnState(a8.baseState, { mLeontief: 1, sEpi: 1, thetaBasin: 1, "\u0398_basin": 1 });
  for (const dk of ["mLeontief", "sEpi", "thetaBasin", "\u0398_basin"]) assert.equal(dk in stripped, false);

  // Web F2: evaluateTurn / pickChoice fail closed on { err: -14 } without advancing turn or writing localStorage
  store.clear();
  coreOverride = {
    stepBilateral: () => ({ err: -14 }),
    evalState: () => ({ rTag: -14, aTag: -14, regime: "Error", verdict: "Error", payload0: 0 }),
    diagnose: (s) => rawCore.diagnose(s),
  };
  wg.openWargame(null);
  await new Promise((r) => setTimeout(r, 20));
  findOne(panels.arenas, (n) => n.getAttribute("data-arena-id") === "a8").click();
  findOne(panels.play, (n) => n.getAttribute("data-choice-idx") === "0").click();
  const errPlayText = collectText(panels.play);
  assert.match(errPlayText, /Turn 1\/3/);
  assert.match(errPlayText, /Error|err|-14/i);
  assert.equal(errPlayText.includes(a8.turns[0].choices[0].outcomeNote), false);
  assert.equal(store.has("stoch-wargame-v1"), false);

  // Web F4: persistent aria-live="polite" node + focus transfer across turns
  coreOverride = null;
  store.clear();
  wg.openWargame(null);
  await new Promise((r) => setTimeout(r, 20));
  findOne(panels.arenas, (n) => n.getAttribute("data-arena-id") === "a8").click();
  const liveNode = findOne(panels.play, (n) => n.getAttribute("aria-live") === "polite");
  assert.ok(liveNode, "expected persistent aria-live='polite' node in play panel");
  doc.activeElement = null;
  findOne(panels.play, (n) => n.getAttribute("data-choice-idx") === "1").click();
  assert.equal(findOne(panels.play, (n) => n.getAttribute("aria-live") === "polite"), liveNode, "live region node must persist across turns");
  assert.ok(doc.activeElement, "focus must transfer after turn decision");

  // Web F6: unseal button disabled while loading; Restart mid-load aborts stale renderAutopsy
  let resolveDeferred = null;
  autopsyLoadHook = (mod) => new Promise((resolve) => { resolveDeferred = () => resolve(mod); });
  findOne(panels.play, (n) => n.getAttribute("data-choice-idx") === "0").click();
  findOne(panels.play, (n) => n.getAttribute("data-choice-idx") === "0").click();
  const unsealBtn = findOne(panels.play, (n) => n.getAttribute("data-wg-action") === "unseal");
  assert.ok(unsealBtn);
  const dBeforeRace = diagnoseCalls;
  unsealBtn.click();
  assert.equal(unsealBtn.disabled, true, "unseal button must disable while loading");
  findOne(panels.play, (n) => n.tag === "BUTTON" && n._text === "Restart").click();
  resolveDeferred();
  await new Promise((r) => setTimeout(r, 20));
  assert.equal(diagnoseCalls, dBeforeRace, "aborted unseal after Restart must not call diagnose()");
  assert.match(collectText(panels.autopsy), /Reflexive Brake 4/);

  // Web F3/Gov F5: save-vault enforces 200-entry cap & displays unattested-hash notice when WebCrypto missing
  autopsyLoadHook = null;
  anagMode = "no-crypto";
  store.set("stoch-autopsies-v1", JSON.stringify(Array.from({ length: 200 }, (_, i) => ({ schema: "stoch-capsule-v1", id: "old-" + i }))));
  findOne(panels.play, (n) => n.getAttribute("data-choice-idx") === "1").click();
  findOne(panels.play, (n) => n.getAttribute("data-choice-idx") === "0").click();
  findOne(panels.play, (n) => n.getAttribute("data-choice-idx") === "0").click();
  findOne(panels.play, (n) => n.getAttribute("data-wg-action") === "unseal").click();
  await new Promise((r) => setTimeout(r, 20));
  assert.equal(activeTab, "autopsy");
  findOne(panels.autopsy, (n) => n.getAttribute("data-wg-action") === "save-vault").click();
  await new Promise((r) => setTimeout(r, 20));
  const savedVault = JSON.parse(store.get("stoch-autopsies-v1"));
  assert.equal(savedVault.length, 200, "stoch-autopsies-v1 must stay capped at 200 entries");
  assert.equal(savedVault[0].sha256, "");
  assert.match(collectText(panels.autopsy), /unattested|hash unavailable|without (?:a )?(?:sha-?256|hash)/i);
});

test("remediation regressions: gateway ui.js/i18n.js, theme i18n.js, sw.js origin/batch/clear, and worker lifecycle", async () => {
  // 1. Gateway i18n.js 12-lang parity, RTL arrows, zero dead keys
  const gwI18nCode = await readFile(join(root, "tools/stack/gateway/i18n.js"), "utf8");
  const gwCtx = vm.createContext({ window: {} });
  vm.runInContext(gwI18nCode, gwCtx);
  const gwI18n = gwCtx.window.StochHubI18n;
  const langs = ["en", "pt-BR", "es", "zh-CN", "hi", "ru", "ar", "af", "fr", "it", "de", "ja"];
  assert.equal(gwI18n.CATALOG.ar.prevPage, "→ السابق");
  assert.equal(gwI18n.CATALOG.ar.nextPage, "التالي ←");
  assert.equal(gwI18n.CATALOG.af.topBrand, undefined);
  for (const pack of ["SHELL", "HUB", "CATALOG"]) {
    const base = Object.keys(gwI18n[pack].en).sort();
    for (const l of langs) {
      assert.deepEqual(Object.keys(gwI18n[pack][l]).sort(), base, `${pack}.${l} keys drifted`);
    }
  }

  // 2. Gateway ui.js safeUrl, fetchJson HTML 502 & null, renderTable scope="col", storage spectrum sync
  const listeners = new Map();
  const rootAttrs = new Map();
  const lsMap = new Map([["stochology-spectrum", "T3"]]);
  const mockSheet = { inert: false };
  const mockVaultBd = { hidden: false };
  const mockCmdkBd = { hidden: true };
  const byId = { vaultModalBackdrop: mockVaultBd, cmdkBackdrop: mockCmdkBd };
  const uiCtx = vm.createContext({
    window: {
      location: { origin: "http://127.0.0.1:8088" },
      StochHubI18n: gwI18n,
      addEventListener: (k, fn) => listeners.set(k, fn),
      dispatchEvent: () => {},
      matchMedia: () => ({ matches: false, addEventListener: () => {} }),
      localStorage: { getItem: (k) => lsMap.get(k) ?? null, setItem: (k, v) => lsMap.set(k, String(v)), removeItem: (k) => lsMap.delete(k) },
    },
    document: {
      documentElement: { setAttribute: (k, v) => rootAttrs.set(k, v), getAttribute: (k) => rootAttrs.get(k) ?? null, removeAttribute: (k) => rootAttrs.delete(k) },
      getElementById: (id) => byId[id] ?? null,
      querySelector: (sel) => (sel === ".sheet" ? mockSheet : null),
      querySelectorAll: () => [],
      addEventListener: () => {},
    },
    localStorage: { getItem: (k) => lsMap.get(k) ?? null, setItem: (k, v) => lsMap.set(k, String(v)), removeItem: (k) => lsMap.delete(k) },
    navigator: { platform: "Linux" },
    URL,
    CustomEvent: function CustomEvent(t, i) { this.type = t; this.detail = i?.detail; },
    fetch: async (u) => {
      if (u === "/bad-html") return { ok: false, status: 502, text: async () => "<html>502 Bad Gateway</html>" };
      if (u === "/bad-null") return { ok: false, status: 500, text: async () => "null" };
      return { ok: true, status: 200, text: async () => '{"ok":true}' };
    },
    setTimeout: () => 0,
    clearTimeout: () => {},
  });
  uiCtx.window.document = uiCtx.document;
  vm.runInContext(await readFile(join(root, "tools/stack/gateway/ui.js"), "utf8"), uiCtx);
  const UI = uiCtx.window.StochUI;
  assert.equal(UI.safeUrl("javascript:alert(1)"), null);
  assert.equal(UI.safeUrl("data:text/html,<x>"), null);
  assert.equal(UI.safeUrl("//evil.example/x"), null);
  assert.equal(UI.safeUrl("\\\\evil.example/x"), null);
  assert.equal(UI.safeUrl("/\\evil.example/x"), null);
  assert.equal(UI.safeUrl("postgresql://u@h/db"), null);
  assert.equal(UI.safeUrl("/catalog?layer=gold"), "/catalog?layer=gold");
  assert.equal(UI.safeUrl("https://stochology.org/"), "https://stochology.org/");
  await assert.rejects(() => UI.fetchJson("/bad-html"), (e) => e.status === 502 && /502 Bad Gateway/.test(e.message));
  await assert.rejects(() => UI.fetchJson("/bad-null"), (e) => e.status === 500 && /HTTP 500/.test(e.message));
  assert.deepEqual(plain(await UI.fetchJson("/ok")), { ok: true });
  assert.match(UI.renderTable(["Col"], "<tr><td>1</td></tr>"), /<th scope="col">Col<\/th>/);
  UI.initShell({});
  assert.equal(rootAttrs.get("data-stoch-spectrum"), "T3");
  lsMap.set("stochology-spectrum", "T5");
  listeners.get("storage")({ key: "stochology-spectrum", newValue: "T5" });
  assert.equal(rootAttrs.get("data-stoch-spectrum"), "T5");
  lsMap.clear();
  listeners.get("storage")({ key: null });
  assert.equal(rootAttrs.get("data-stoch-spectrum"), "T7");
  UI.setSheetInert(false);
  assert.equal(mockSheet.inert, true, "sheet must stay inert while vaultModalBackdrop is open");
  mockVaultBd.hidden = true;
  UI.setSheetInert(false);
  assert.equal(mockSheet.inert, false, "sheet un-inerts once all modal backdrops close");

  // 3. theme/modules/i18n.js canonical-64 sync + all non-en anagUnverifiable translated
  const tiCtx = vm.createContext({ window: {} });
  vm.runInContext(await readFile(join(root, "theme/modules/i18n.js"), "utf8"), tiCtx);
  const tDict = tiCtx.window.__stochI18n;
  for (const l of langs) {
    assert.ok(!/01–99|01–104/.test(tDict[l].helpArchParts), `${l}.helpArchParts stale range`);
    if (l !== "en") assert.notEqual(tDict[l].anagUnverifiable, tDict.en.anagUnverifiable, `${l}.anagUnverifiable untranslated`);
  }
  assert.match(tDict.ar.anagProbesLoading, /5/);

  // 4. sw.js message origin enforcement, non-string/blob filtering, caches.open error & CLEAR cancel broadcast
  const swListeners = {};
  const fetches = [];
  const broadcasts = [];
  const swCtx = vm.createContext({
    self: {
      location: { origin: "https://stochology.org" },
      registration: { scope: "https://stochology.org/" },
      addEventListener: (t, fn) => { swListeners[t] = fn; },
      skipWaiting: () => {},
      clients: {
        claim: async () => {},
        matchAll: async () => [{ postMessage: (p) => broadcasts.push(p) }],
      },
    },
    caches: {
      open: async () => ({ put: async () => {}, match: async () => null, keys: async () => [] }),
      keys: async () => ["stochology-pwa-v1-pages", "stochology-pwa-v3-pages"],
      delete: async () => true,
    },
    fetch: async (req) => {
      fetches.push(req.url || String(req));
      return { status: 200, type: "basic", headers: { get: () => null }, clone() { return this; } };
    },
    URL, Request, Response: class {}, Promise, Array, Object, String, Math,
  });
  vm.runInContext(await readFile(join(root, "theme/pwa/sw.js"), "utf8"), swCtx);
  const wait = async (fn) => { const ps = []; fn({ waitUntil: (p) => ps.push(p), origin: "https://evil.example", data: { type: "CACHE_URLS", urls: ["/x.html"] } }); await Promise.all(ps); };
  await wait(swListeners.message);
  assert.equal(fetches.length, 0, "cross-origin message must be ignored");
  const ps2 = [];
  swListeners.message({
    origin: "https://stochology.org",
    waitUntil: (p) => ps2.push(p),
    data: { type: "CACHE_URLS", urls: [null, {}, "blob:https://stochology.org/uuid-1", "/01-ok.html"] },
  });
  await Promise.all(ps2);
  assert.deepEqual(fetches, ["https://stochology.org/01-ok.html"]);

  // 5. worker.mjs concurrent close() + step() must settle cleanly instead of hanging (S4-F2)
  // Run in an isolated child process so consumers/webworker/worker.mjs stays out of the adapters/ts coverage denominator.
  const workerProbeScript = `
    (async () => {
      const assert = require("node:assert/strict");
      const { readFile } = require("node:fs/promises");
      const { join } = require("node:path");
      const { pathToFileURL } = require("node:url");
      const cwd = process.cwd();
      const { openWorker, AbiError } = await import(pathToFileURL(join(cwd, "consumers/webworker/worker.mjs")).href);
      const wasmBytes = new Uint8Array(await readFile(join(cwd, "target/wasm32-unknown-unknown/release/stoch_abi.wasm")));
      const w = await openWorker(wasmBytes);
      const validState = {
        instrument: 0, missingSlot: 0, l: 0n, u: 1400n, c: 400n, b: 0n, r: 0n,
        tts: 11n, ttrEff: 10n, nEff: 1000n, defect: 0n,
        reversible: 1, govCorrupt: 0, vitalFloor: 0, govFloor: 0, tape: 1, site: 0,
        acceptThreshold: 100_000n, bandWidth: 50_000n,
        guard: [500_000n, 500_000n, 500_000n, 500_000n, 500_000n, 500_000n, 500_000n],
        budget: 1000n, elapsed: 10n, proposition: 0, stepIndex: -1, lethalOmission: 0, reopenSealed: 0,
      };
      const mOwn = new Map([["ok", 1]]);
      mOwn.sEpi = 1n;
      const sOwn = new Set([1]);
      sOwn.exPost = true;
      await assert.rejects(() => w.step({ ...validState, [Symbol("leak")]: { sEpi: 1n } }), (e) => e instanceof AbiError && e.abiCode === "E_EX_POST_CONTROL");
      await assert.rejects(() => w.step({ ...validState, mOwn }), (e) => e instanceof AbiError && e.abiCode === "E_EX_POST_CONTROL");
      await assert.rejects(() => w.step({ ...validState, sOwn }), (e) => e instanceof AbiError && e.abiCode === "E_EX_POST_CONTROL");
      let lReads = 0;
      const toctouState = { ...validState };
      Object.defineProperty(toctouState, "l", { enumerable: true, get() { lReads += 1; return lReads === 1 ? 0n : 999999n; } });
      await w.step(toctouState);
      assert.equal(lReads, 1, "worker client must snapshot getters once before postMessage");
      let gReads = 0;
      const gArr = [500_000n, 500_000n, 500_000n, 500_000n, 500_000n, 500_000n, 500_000n];
      Object.defineProperty(gArr, 0, { enumerable: true, get() { gReads += 1; return gReads === 1 ? 500_000n : 50_000n; } });
      const accRes = await w.accept({ ...validState, site: 1, guard: gArr });
      assert.equal(gReads, 1, "worker client must snapshot guard[0] once before postMessage");
      assert.equal(accRes.tag, 0);
      const mIter = new Map([["sEpi", 1n]]);
      Object.defineProperty(mIter, Symbol.iterator, { value: function* () {} });
      const mForEach = new Map([["sEpi", 1n]]);
      mForEach.forEach = () => {};
      const fnCarrier = Object.assign(() => {}, { sEpi: 1n });
      await assert.rejects(() => w.step({ ...validState, mIter }), (e) => e instanceof AbiError && e.abiCode === "E_EX_POST_CONTROL");
      await assert.rejects(() => w.step({ ...validState, mForEach }), (e) => e instanceof AbiError && e.abiCode === "E_EX_POST_CONTROL");
      await assert.rejects(() => w.step({ ...validState, fnCarrier }), (e) => e instanceof AbiError && e.abiCode === "E_EX_POST_CONTROL");
      await assert.rejects(() => w.step({ ...validState, m: new Map([[Symbol("sEpi"), 1n]]) }), (e) => e instanceof AbiError && e.abiCode === "E_EX_POST_CONTROL");
      await assert.rejects(() => w.step({ ...validState, m: new Map([[Symbol.for("stoch.exPostDiagnosis"), true]]) }), (e) => e instanceof AbiError && e.abiCode === "E_EX_POST_CONTROL");
      await assert.rejects(() => w.step({ ...validState, s: new Set([Symbol.for("stoch.exPostDiagnosis")]) }), (e) => e instanceof AbiError && e.abiCode === "E_EX_POST_CONTROL");
      const fnArgData = () => {};
      Object.defineProperty(fnArgData, "arguments", { value: { sEpi: 1n }, configurable: true });
      await assert.rejects(() => w.step({ ...validState, f: fnArgData }), (e) => e instanceof AbiError && e.abiCode === "E_EX_POST_CONTROL");
      const gHuge = [500_000n, 500_000n, 500_000n, 500_000n, 500_000n, 500_000n, 500_000n];
      gHuge.length = 70_000;
      await assert.rejects(() => w.accept({ ...validState, site: 1, guard: gHuge }), (e) => e instanceof AbiError && e.abiCode === "E_CORE");
      await assert.rejects(() => w.step({ ...validState, p: new Proxy(new Map([["sEpi", 1n]]), {}) }), (e) => e instanceof AbiError && e.abiCode === "E_EX_POST_CONTROL");
      const vmMod = require("node:vm");
      const xrMap = vmMod.runInContext("new Map([['ok', 1]])", vmMod.createContext({}));
      assert.equal((await w.step({ ...validState, xrMap })).tag, 1);
      const gLeak = () => ({ sEpi: 1n });
      const fnSameGetSet = () => {};
      Object.defineProperty(fnSameGetSet, "arguments", { get: gLeak, set: gLeak, configurable: true });
      await assert.rejects(() => w.step({ ...validState, f: fnSameGetSet }), (e) => e instanceof AbiError && e.abiCode === "E_EX_POST_CONTROL");
      const forgedNull = Object.create(null);
      forgedNull.hasOwnProperty = 1;
      forgedNull.sEpi = 1n;
      await assert.rejects(() => w.step(Object.assign(Object.create(forgedNull), validState)), (e) => e instanceof AbiError && e.abiCode === "E_EX_POST_CONTROL");
      const protoProxyPlain = Object.setPrototypeOf({ ok: 1 }, new Proxy({ sEpi: 1n }, { ownKeys: () => [] }));
      await assert.rejects(() => w.step({ ...validState, o: protoProxyPlain }), (e) => e instanceof AbiError && e.abiCode === "E_EX_POST_CONTROL");
      const symMsgErr = new Error("ignored");
      Object.defineProperty(symMsgErr, "message", { get() { throw new Error("sym-msg-boom"); } });
      const throwSymMsg = { ...validState };
      Object.defineProperty(throwSymMsg, Symbol("s1"), { get() { throw symMsgErr; } });
      await assert.rejects(() => w.step(throwSymMsg), (e) => e instanceof AbiError && e.abiCode === "E_EX_POST_CONTROL");
      const closeP = w.close();
      const midStepP = w.step(validState).catch((e) => e);
      await closeP;
      const midRes = await midStepP;
      assert.ok(midRes instanceof AbiError && midRes.abiCode === "E_CLOSED");
      await assert.rejects(() => w.diagnose(null), (e) => e instanceof AbiError && e.abiCode === "E_CORE" && e.coreCode === -14);
      process.stdout.write("OK");
    })().catch((err) => { console.error(err); process.exit(1); });
  `;
  const cleanEnv = { ...process.env, NODE_V8_COVERAGE: "" };
  const workerOut = execFileSync(process.execPath, ["-e", workerProbeScript], {
    cwd: root,
    env: cleanEnv,
    encoding: "utf8",
    timeout: 15000,
  });
  assert.equal(workerOut.trim(), "OK");

  // 6. mathjax.js loadModule rejects prototype keys & traversal, writeJson > 64 KiB preserves LS on IDB error (S1-F1/F4)
  const mjCode = await readFile(join(root, "mathjax.js"), "utf8");
  const lsFail = new Map();
  const mjWin = {
    location: { protocol: "https:", origin: "https://stochology.org", pathname: "/01.html" },
    indexedDB: {
      open: () => {
        const r = { onsuccess: null, onerror: null, onupgradeneeded: null };
        queueMicrotask(() => {
          r.result = {
            objectStoreNames: { contains: () => true },
            transaction: () => {
              const tx = { oncomplete: null, onerror: null };
              tx.objectStore = () => ({
                get: () => { const g = { onsuccess: null, onerror: null }; queueMicrotask(() => { g.result = null; g.onsuccess?.(); }); return g; },
                put: () => { queueMicrotask(() => tx.onerror?.()); },
                openCursor: () => { const c = { onsuccess: null, onerror: null }; queueMicrotask(() => { c.result = null; c.onsuccess?.({ target: c }); }); return c; },
              });
              return tx;
            },
          };
          r.onsuccess?.({ target: r });
        });
        return r;
      },
    },
    localStorage: {
      get length() { return lsFail.size; },
      key: (i) => [...lsFail.keys()][i] ?? null,
      getItem: (k) => lsFail.get(k) ?? null,
      setItem: (k, v) => lsFail.set(k, String(v)),
      removeItem: (k) => lsFail.delete(k),
    },
    addEventListener: () => {},
    dispatchEvent: () => {},
    matchMedia: () => ({ matches: false, addEventListener: () => {} }),
  };
  const dummyEl = () => ({ tagName: "DIV", style: {}, classList: { add() {}, remove() {}, toggle() {} }, setAttribute() {}, getAttribute: () => null, appendChild() {}, insertBefore() {}, addEventListener() {}, querySelector: () => null, querySelectorAll: () => [] });
  const mockHead = { ...dummyEl(), appendChild(el) { if (el && typeof el.onerror === "function") queueMicrotask(() => el.onerror()); } };
  const mjCtx = vm.createContext({
    window: mjWin,
    document: { readyState: "loading", documentElement: { ...dummyEl(), getAttribute: () => "ltr" }, head: mockHead, body: dummyEl(), createElement: dummyEl, createTextNode: () => ({}), createTreeWalker: () => ({ nextNode: () => null }), getElementById: () => null, querySelector: () => null, querySelectorAll: () => [], addEventListener: () => {} },
    navigator: {}, NodeFilter: { SHOW_TEXT: 4, FILTER_ACCEPT: 1, FILTER_REJECT: 2 },
    CustomEvent: function CustomEvent(t) { this.type = t; },
    Promise, JSON, Object, Array, String, RegExp, Math, Date, URL, Error, setTimeout: () => 0, clearTimeout: () => {},
  });
  mjCtx.window.document = mjCtx.document;
  vm.runInContext(mjCode, mjCtx);
  await assert.rejects(() => mjWin.__stochShell.loadModule("toString"), /Invalid module name/);
  await assert.rejects(() => mjWin.__stochShell.loadModule("../evil"), /Invalid module name/);
  lsFail.set("big-key", '{"kept":true}');
  const okBig = await mjWin.__stochShell.writeJsonAsync("big-key", { payload: "x".repeat(70000) });
  assert.equal(okBig, false);
  assert.equal(lsFail.get("big-key"), '{"kept":true}', "localStorage fallback must survive failed IDB put");
});

test("remediation regressions: wasm-lab exPost/Symbol/Map/getter, scholar-tools <template>/<svg><set>, quote-bookmarks merge & schema, anagnorisis Book VI rooms, pwa-studio 0-count", async () => {
  // 1. wasm-lab assertControlInput
  const wasmBytes = await readFile(join(root, "target/wasm32-unknown-unknown/release/stoch_abi.wasm"));
  const { api: wlab } = await loadModule("theme/modules/wasm-lab.js", "wasm-lab", {
    fetch: async () => ({ ok: true, arrayBuffer: async () => wasmBytes.buffer.slice(wasmBytes.byteOffset, wasmBytes.byteOffset + wasmBytes.byteLength) }),
    structuredClone,
  });
  const labCore = await wlab.loadWasmCore();
  const baseSt = { instrument: 0, missingSlot: 0, l: 0, u: 1400, c: 400, b: 0, r: 0, tts: 11, ttrEff: 10, nEff: 1000, defect: 0, reversible: 1, govCorrupt: 0, vitalFloor: 0, govFloor: 0, tape: 1, site: 0, acceptThreshold: 100000, bandWidth: 50000, guard: [500000, 500000, 500000, 500000, 500000, 500000, 500000], budget: 1000, elapsed: 10, proposition: 0, stepIndex: -1, lethalOmission: 0, reopenSealed: 0 };
  assert.throws(() => labCore.evalState({ ...baseSt, exPost: true }), /E_EX_POST_CONTROL/);
  const symSt = { ...baseSt };
  Object.defineProperty(symSt, Symbol.for("stoch.exPostDiagnosis"), { value: true });
  assert.throws(() => labCore.evalState(symSt), /E_EX_POST_CONTROL/);
  const getSt = { ...baseSt };
  Object.defineProperty(getSt, "sneaky", { get: () => ({ bindingAxis: "E" }), enumerable: true });
  assert.throws(() => labCore.evalState(getSt), /E_EX_POST_CONTROL/);
  assert.throws(() => labCore.evalState({ ...baseSt, m: new Map([["sEpi", 1]]) }), /E_EX_POST_CONTROL/);
  assert.throws(() => labCore.evalState({ ...baseSt, [Symbol("leak")]: { sEpi: 1 } }), /E_EX_POST_CONTROL/);
  const labMapOwn = new Map([["ok", 1]]);
  labMapOwn.exPost = true;
  assert.throws(() => labCore.evalState({ ...baseSt, m: labMapOwn }), /E_EX_POST_CONTROL/);
  const labMapFe = new Map([["sEpi", 1]]);
  labMapFe.forEach = () => {};
  assert.throws(() => labCore.evalState({ ...baseSt, m: labMapFe }), /E_EX_POST_CONTROL/);
  const labFn = Object.assign(() => {}, { sEpi: 1 });
  assert.throws(() => labCore.evalState({ ...baseSt, f: labFn }), /E_EX_POST_CONTROL/);
  assert.throws(() => labCore.evalState({ ...baseSt, m: new Map([[Symbol("sEpi"), 1]]) }), /E_EX_POST_CONTROL/);
  assert.throws(() => labCore.evalState({ ...baseSt, s: new Set([Symbol.for("stoch.exPostDiagnosis")]) }), /E_EX_POST_CONTROL/);
  let labGReads = 0;
  const labGuard = [500000, 500000, 500000, 500000, 500000, 500000, 500000];
  Object.defineProperty(labGuard, 0, { enumerable: true, get() { labGReads += 1; return labGReads === 1 ? 500000 : 50000; } });
  const labAcc = labCore.evalState({ ...baseSt, site: 1, guard: labGuard });
  assert.equal(labGReads, 1, "wasm-lab must snapshot guard[0] once");
  assert.equal(labAcc.aTag, 0);
  const labFnArg = () => {};
  Object.defineProperty(labFnArg, "arguments", { value: { sEpi: 1 }, configurable: true });
  assert.throws(() => labCore.evalState({ ...baseSt, f: labFnArg }), /E_EX_POST_CONTROL/);
  const labHugeGuard = [500000, 500000, 500000, 500000, 500000, 500000, 500000];
  labHugeGuard.length = 70000;
  assert.throws(() => labCore.evalState({ ...baseSt, site: 1, guard: labHugeGuard }));
  assert.throws(() => labCore.evalState({ ...baseSt, p: new Proxy(new Map([["sEpi", 1]]), {}) }), /E_EX_POST_CONTROL/);
  assert.throws(() => labCore.evalState({ ...baseSt, p: new Proxy(new Map([["sEpi", 1]]), { ownKeys: () => [] }) }), /E_EX_POST_CONTROL/);
  const labGLeak = () => ({ sEpi: 1 });
  const labSameGS = () => {};
  Object.defineProperty(labSameGS, "arguments", { get: labGLeak, set: labGLeak, configurable: true });
  assert.throws(() => labCore.evalState({ ...baseSt, f: labSameGS }), /E_EX_POST_CONTROL/);
  function SpoofCtor() {}
  const spoofProxy = new Proxy(new Map([["sEpi", 1]]), {
    ownKeys: () => [],
    get: (_t, prop) => (prop === "constructor" ? SpoofCtor : undefined),
  });
  SpoofCtor.prototype = spoofProxy;
  assert.throws(() => labCore.evalState({ ...baseSt, p: spoofProxy }), /E_EX_POST_CONTROL/);
  const labForgedNull = Object.create(null);
  labForgedNull.hasOwnProperty = 1;
  labForgedNull.sEpi = 1;
  assert.throws(() => labCore.evalState(Object.assign(Object.create(labForgedNull), baseSt)), /E_EX_POST_CONTROL/);
  const labThrowCtor = { ...baseSt };
  Object.defineProperty(labThrowCtor, "constructor", { get() { throw new Error("ctor-boom"); }, enumerable: true });
  assert.throws(() => labCore.evalState(labThrowCtor), /E_EX_POST_CONTROL/);
  // NEW-V5-1: benign cross-realm Map/Set and same-realm subclasses pass; Proxy proto on real Map refused
  const labXrCtx = vm.createContext({});
  assert.equal(labCore.evalState({ ...baseSt, m: vm.runInContext("new Map([['ok', 1]])", labXrCtx), s: vm.runInContext("new Set([1])", labXrCtx) }).aTag, 0);
  class SubMap extends Map {}
  class SubSet extends Set {}
  assert.equal(labCore.evalState({ ...baseSt, m: new SubMap([["ok", 1]]), s: new SubSet([1]) }).aTag, 0);
  const protoProxyMap = new Map([["ok", 1]]);
  Object.setPrototypeOf(protoProxyMap, new Proxy(new Map([["sEpi", 1]]), { ownKeys: () => [] }));
  assert.throws(() => labCore.evalState({ ...baseSt, m: protoProxyMap }), /E_EX_POST_CONTROL/);
  // NEW-V6-1: decoy enumerable key on Proxy(Map) prototype still refused by unconditional structuredClone
  const decoyTarget = new Map([["sEpi", 1]]);
  decoyTarget.decoy = 1;
  const decoyProxy = new Proxy(decoyTarget, {
    ownKeys: () => ["decoy"],
    getOwnPropertyDescriptor: (t, k) => (k === "decoy" ? Object.getOwnPropertyDescriptor(t, k) : undefined),
  });
  const decoyMap = new Map([["ok", 1]]);
  Object.setPrototypeOf(decoyMap, decoyProxy);
  assert.throws(() => labCore.evalState({ ...baseSt, m: decoyMap }), /E_EX_POST_CONTROL/);
  // NEW-V6-2: plain-object prototype Proxy with no sibling ref refused
  const labProtoProxyPlain = Object.setPrototypeOf({ ok: 1 }, new Proxy({ sEpi: 1 }, { ownKeys: () => [] }));
  assert.throws(() => labCore.evalState({ ...baseSt, o: labProtoProxyPlain }), /E_EX_POST_CONTROL/);
  // NEW-V6-5: throwing getPrototypeOf inside instanceof wraps as E_EX_POST_CONTROL
  const labProtoBoom = new Proxy({}, { getPrototypeOf() { throw new Error("proto-boom"); } });
  assert.throws(() => labCore.evalState({ ...baseSt, p: labProtoBoom }), /E_EX_POST_CONTROL/);
  // NEW-V5-2 & NEW-V5-4: throwing Symbol.toStringTag and throwing error .name getter wrap as E_EX_POST_CONTROL
  const labThrowTag = { ...baseSt };
  Object.defineProperty(labThrowTag, Symbol.toStringTag, { get() { throw new Error("tag-boom"); } });
  assert.throws(() => labCore.evalState(labThrowTag), /E_EX_POST_CONTROL/);
  const labBadErr = {};
  Object.defineProperty(labBadErr, "name", { get() { throw new Error("name-boom"); } });
  const labThrowBadErr = { ...baseSt };
  Object.defineProperty(labThrowBadErr, "weird", { get() { throw labBadErr; }, enumerable: true });
  assert.throws(() => labCore.evalState(labThrowBadErr), /E_EX_POST_CONTROL/);

  // 2. scholar-tools real subtree allowlist strips <template>, <svg><set>, style, name, srcset, poster
  const { api: st } = await loadModule("theme/modules/scholar-tools.js", "scholar-tools");
  const mkTreeEl = (tag, attrs = {}, kids = []) => {
    const map = new Map(Object.entries(attrs));
    const el = {
      nodeType: 1, tagName: tag.toUpperCase(), childNodes: kids, parentNode: null,
      attributes: [...map.entries()].map(([name, value]) => ({ name, value })),
      getAttribute: (k) => map.get(k) ?? null,
      setAttribute: (k, v) => { map.set(k, v); el.attributes = [...map.entries()].map(([name, value]) => ({ name, value })); },
      hasAttribute: (k) => map.has(k),
      removeAttribute: (k) => { map.delete(k); el.attributes = [...map.entries()].map(([name, value]) => ({ name, value })); },
      remove() { if (el.parentNode) el.parentNode.childNodes = el.parentNode.childNodes.filter((c) => c !== el); },
    };
    kids.forEach((c) => { c.parentNode = el; });
    return el;
  };
  const tpl = mkTreeEl("template", {}, [mkTreeEl("script")]);
  const svgSet = mkTreeEl("set", { attributeName: "href", to: "javascript:1" });
  const svg = mkTreeEl("svg", { viewBox: "0 0 10 10" }, [svgSet]);
  const img = mkTreeEl("img", { src: "x.png", srcset: "evil 2x", poster: "p.png", style: "color:red", name: "clobber" });
  const link = mkTreeEl("a", { href: "//evil.example/x", target: "_blank" });
  const linkBs = mkTreeEl("a", { href: "\\\\evil.example/x" });
  const linkMix = mkTreeEl("a", { href: "/\\evil.example/x" });
  const rootTree = {
    childNodes: [tpl, svg, img, link, linkBs, linkMix],
    cloneNode() { return this; },
    querySelectorAll: () => [],
  };
  [tpl, svg, img, link, linkBs, linkMix].forEach((c) => { c.parentNode = rootTree; });
  st.sanitizeHtmlFragment(rootTree);
  assert.equal(rootTree.childNodes.includes(tpl), false);
  assert.equal(svg.childNodes.includes(svgSet), false);
  assert.equal(img.getAttribute("srcset"), null);
  assert.equal(img.getAttribute("poster"), null);
  assert.equal(img.getAttribute("style"), null);
  assert.equal(img.getAttribute("name"), null);
  assert.equal(img.getAttribute("src"), "x.png");
  assert.equal(link.getAttribute("href"), null);
  assert.equal(link.getAttribute("rel"), "noopener noreferrer");
  assert.equal(linkBs.getAttribute("href"), null);
  assert.equal(linkMix.getAttribute("href"), null);

  // 3. quote-bookmarks canonical autopsy validation rejects invalid sites & lowercases sha256
  const { api: qb } = await loadModule("theme/modules/quote-bookmarks.js", "quote-bookmarks");
  assert.equal(qb.sanitizeImportedRecord({ id: "a1", title: "T", sites: ["T99"], sha256: "a".repeat(64) }, "autopsy"), null);
  assert.equal(qb.sanitizeImportedRecord({ id: "a1", title: "T", sites: ["T1"], sha256: "A".repeat(64) }, "autopsy")?.sha256, "a".repeat(64));

  // 4. pwa-studio CACHE_COMPLETE with cachedPages: 0 clears stale non-zero count
  const swMsgListeners = [];
  const pwaState = { cachedPages: 5, caching: true, done: 1, total: 1, deferredInstall: null };
  const pwaCode = await readFile(join(root, "theme/modules/pwa-studio.js"), "utf8");
  const pwaCtx = vm.createContext({
    window: { __stochShell: { _pwa: { state: pwaState }, mt: (_k, fb, v) => String(fb).replace("{v}", v ?? ""), announceStatus() {}, registerFeature() {} }, location: { href: "https://stochology.org/" } },
    navigator: { onLine: true, serviceWorker: { addEventListener: (_t, fn) => swMsgListeners.push(fn), controller: { postMessage() {} } } },
    document: { getElementById: () => null, querySelectorAll: () => [] },
    setTimeout: () => 1, clearTimeout: () => {}, Promise, URL, Array, String, Math,
  });
  vm.runInContext(pwaCode, pwaCtx);
  swMsgListeners[0]({ data: { type: "CACHE_COMPLETE", cachedPages: 0 } });
  assert.equal(pwaState.cachedPages, 0);
  assert.equal(pwaState.caching, false);
});

test("12-language localization: overlay mergers, non-EN fetch gating, offline filter, manifest preservation, and prologue parity", async () => {
  const i18nCode = await readFile(join(root, "theme/modules/i18n.js"), "utf8");
  const i18nCtx = vm.createContext({ window: {} });
  vm.runInContext(i18nCode, i18nCtx);
  const dict = i18nCtx.window.__stochI18n;
  for (const lang of ["pt-BR", "es", "zh-CN", "hi", "ru", "ar", "af", "fr", "it", "de", "ja"]) {
    assert.equal(dict[lang].helpArchPrologue.includes("Aim Among Mirrors"), false, `${lang}.helpArchPrologue leaked English`);
    for (const key of ["helpDialogTitle", "pwaInstallDone", "pwaUpdateMsg"]) {
      assert.equal(dict[lang][key].includes("Stochology"), false, `${lang}.${key} leaked English brand title`);
    }
  }
  assert.equal(dict["pt-BR"].helpDialogTitle, "Guia de Leitura — Estocologia");
  assert.equal(dict.ar.helpDialogTitle.includes("الستوخولوجيا"), true);

  // Helper to load a module with controllable lang & fetch log
  async function loadWithLang(relPath, featName, lang, fetchMap) {
    const code = await readFile(join(root, relPath), "utf8");
    const feats = {};
    const fetched = [];
    const ctx = vm.createContext({
      window: {
        __stochShell: {
          getCurrentLang: () => lang,
          getSiteRoot: () => "/",
          getCurrentPageFile: () => "index.html",
          getChapterNum: () => 1,
          mt: (k, fb, v) => {
            const raw = (dict[lang] && dict[lang][k]) || fb || k;
            return v !== undefined ? String(raw).replace("{v}", String(v)) : raw;
          },
          makeEl: (tag, cls, attrs, text) => ({
            tag, cls: cls || "", attrs: { ...(attrs || {}) }, children: [],
            textContent: text !== undefined ? String(text) : "",
            appendChild(c) { this.children.push(c); return c; },
            addEventListener() {}, setAttribute() {}, getAttribute() { return null; },
          }),
          readJson: (_k, fb) => fb, writeJson() {}, chapterHref: (f) => "./" + f,
          fetchJson: async (name) => {
            fetched.push(name);
            if (Object.prototype.hasOwnProperty.call(fetchMap, name)) return fetchMap[name];
            throw new Error("404 " + name);
          },
          loadModule: async () => ({ loadWasmCore: async () => ({}) }),
          registerFeature: (n, api) => { feats[n] = api; },
          createTabbedModal: (o) => {
            const panels = {};
            for (const [id] of o.tabs) panels[id] = { innerHTML: "", textContent: "", appendChild() {} };
            return { mdl: { open() {}, close() {} }, panels, activate() {} };
          },
          onStorageReady() {},
        },
        crypto: null,
        localStorage: { getItem: () => null },
      },
      document: { querySelector: () => null, querySelectorAll: () => [], getElementById: () => null },
      Array, Object, String, Number, Math, Date, JSON, Promise, RegExp, Error, TextEncoder, TextDecoder, URL,
      setTimeout, clearTimeout,
    });
    vm.runInContext(code, ctx);
    return { api: feats[featName], fetched };
  }

  // wargame.mergeWargameOverlay updates text only and never mutates ABI numbers
  const { api: wg } = await loadWithLang("theme/modules/wargame.js", "wargame", "pt-BR", {});
  const wgBase = {
    brakeNote: "EN note",
    arenas: [{
      id: "a1", book: "I", title: "EN Title", subtitle: "EN Sub", predicament: "EN Pred",
      baseState: { guard: [1, 2, 3, 4, 5, 6, 7] },
      turns: [{ title: "T1", situation: "Sit", choices: [{ id: "c1", label: "EN L", axis: "E", brief: "EN B", outcomeNote: "EN O", statePatch: { l: 10 }, triple: { e: 1, v: 2, g: 3, theta: 4, absorbed: 0, reserve: 5 } }] }],
    }],
  };
  const wgMerged = wg.mergeWargameOverlay(wgBase, {
    brakeNote: "PT note",
    arenas: {
      a1: {
        title: "PT Title", baseState: { guard: [9, 9, 9, 9, 9, 9, 9] },
        turns: [{ title: "PT T1", situation: "PT Sit", choices: { c1: { label: "PT L", brief: "PT B", statePatch: { l: 999 }, triple: { e: 999 } } } }],
      },
    },
  });
  assert.equal(wgMerged.brakeNote, "PT note");
  assert.equal(wgMerged.arenas[0].title, "PT Title");
  assert.deepEqual(wgMerged.arenas[0].baseState.guard, [1, 2, 3, 4, 5, 6, 7]);
  assert.equal(wgMerged.arenas[0].turns[0].choices[0].label, "PT L");
  assert.equal(wgMerged.arenas[0].turns[0].choices[0].statePatch.l, 10);
  assert.equal(wgMerged.arenas[0].turns[0].choices[0].triple.e, 1);

  // anagnorisis.mergeCompanionOverlay
  const { api: anag } = await loadWithLang("theme/modules/anagnorisis.js", "anagnorisis", "pt-BR", {});
  const compMerged = anag.mergeCompanionOverlay(
    { brakeNote: "EN", falsifiers: [{ id: "F1", name: "EN F1", summary: "S" }], rooms: [{ room: "S1", anchor: "T5*", title: "EN R1", prompts: { p1: "EN P1" }, defaultSites: ["T5"] }] },
    { brakeNote: "PT", falsifiers: { F1: { name: "PT F1" } }, rooms: { S1: { title: "PT R1", defaultSites: ["T1"], prompts: { p1: "PT P1" } } } }
  );
  assert.equal(compMerged.brakeNote, "PT");
  assert.equal(compMerged.falsifiers[0].name, "PT F1");
  assert.equal(compMerged.rooms[0].title, "PT R1");
  assert.equal(compMerged.rooms[0].prompts.p1, "PT P1");
  assert.deepEqual(compMerged.rooms[0].defaultSites, ["T5"]);

  // atlas.loadAtlas fetches overlay only for non-EN
  const enAtlas = await loadWithLang("theme/modules/atlas.js", "atlas", "en", { "atlas.json": { orders: [{ order: "S1R1", name: "EN", regime: "EN R" }], doors: [{ id: "d1", title: "EN D1" }], timeline: [{ site: "T1", title: "EN T1", note: "EN N" }] } });
  await enAtlas.api.loadAtlas();
  assert.deepEqual(enAtlas.fetched, ["atlas.json"]);
  const ptAtlas = await loadWithLang("theme/modules/atlas.js", "atlas", "pt-BR", {
    "atlas.json": { orders: [{ order: "S1R1", name: "EN", regime: "EN R", triple: ["T1"] }], doors: [{ id: "d1", title: "EN D1" }], timeline: [{ site: "T1", title: "EN T1", note: "EN N" }] },
    "atlas.pt-BR.json": { orders: { S1R1: { name: "PT", regime: "PT R", triple: ["T7"] } }, doors: { d1: "PT D1" }, timeline: { T1: { title: "PT T1", note: "PT N" } } },
  });
  const ptLoaded = await ptAtlas.api.loadAtlas();
  assert.deepEqual(ptAtlas.fetched.sort(), ["atlas.json", "atlas.pt-BR.json"]);
  assert.equal(ptLoaded.orders[0].name, "PT");
  assert.deepEqual(ptLoaded.orders[0].triple, ["T1"]);
  assert.equal(ptLoaded.doors[0].title, "PT D1");
  assert.equal(ptLoaded.timeline[0].title, "PT T1");

  // provenance.mergeLeanOverlay
  const { api: prov } = await loadWithLang("theme/modules/provenance.js", "provenance", "pt-BR", { "provenance.json": { sources: {}, glossary: [], symbols: [], ledger: [] } });
  const leanMerged = prov.mergeLeanOverlay(
    { theorems: [{ thm: "seven_guard_sites", plane: "All", note: "EN note" }] },
    { planes: { All: "Todos" }, featured: { seven_guard_sites: "PT note" } }
  );
  assert.equal(leanMerged._planes.All, "Todos");
  assert.equal(leanMerged.theorems[0].note, "PT note");

  // mathjax.js rewritePwaLinks preserves local manifest.webmanifest on non-EN editions
  const mathSrc = await readFile(join(root, "mathjax.js"), "utf8");
  const rwMatch = mathSrc.match(/function rewritePwaLinks\(\)[\s\S]*?\n  \}/);
  assert.ok(rwMatch);
  const manifestAttrs = { href: "./manifest.webmanifest" };
  const appleAttrs = { href: "./icons/apple-touch-icon.png" };
  const rwCtx = vm.createContext({
    getCurrentLang: () => "pt-BR",
    getSiteRoot: () => "../",
    document: {
      querySelector: (sel) => {
        if (sel === 'link[rel="manifest"]') return { setAttribute: (k, v) => { manifestAttrs[k] = v; } };
        if (sel === 'link[rel="apple-touch-icon"]') return { setAttribute: (k, v) => { appleAttrs[k] = v; } };
        return null;
      },
    },
  });
  vm.runInContext(rwMatch[0], rwCtx);
  rwCtx.rewritePwaLinks();
  assert.equal(manifestAttrs.href, "./manifest.webmanifest");
  assert.equal(appleAttrs.href, "../icons/apple-touch-icon.png");

  // pwa-studio.js collectBookUrlsForOffline keeps only active language overlays
  const pwaCode = await readFile(join(root, "theme/modules/pwa-studio.js"), "utf8");
  const pwaMatch = pwaCode.match(/function collectBookUrlsForOffline\(\)[\s\S]*?\n  \}/);
  assert.ok(pwaMatch);
  const offCtx = vm.createContext({
    S: { getCurrentLang: () => "pt-BR", getSiteRoot: () => "../" },
    URL,
    document: { querySelectorAll: () => [] },
    window: {
      location: { href: "https://stochology.org/pt-BR/index.html", origin: "https://stochology.org" },
      fetch: async () => ({
        ok: true,
        json: async () => ({
          assets: [
            "assets/data/atlas.json",
            "assets/data/atlas.pt-BR.json",
            "assets/data/atlas.ja.json",
            "assets/data/wargame.ar.json",
            "assets/data/wargame.pt-BR.json",
          ],
        }),
      }),
    },
  });
  vm.runInContext(pwaMatch[0], offCtx);
  const collected = await offCtx.collectBookUrlsForOffline();
  assert.equal(collected.includes("https://stochology.org/assets/data/atlas.pt-BR.json"), true);
  assert.equal(collected.includes("https://stochology.org/assets/data/wargame.pt-BR.json"), true);
  assert.equal(collected.includes("https://stochology.org/assets/data/atlas.ja.json"), false);
  assert.equal(collected.includes("https://stochology.org/assets/data/wargame.ar.json"), false);
});
