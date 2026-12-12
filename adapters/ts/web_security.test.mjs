import { test } from "node:test";
import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import vm from "node:vm";

import {
  ABI_VERSION,
  AbiError,
  open,
  readDataEnd,
} from "./adapter.ts";

const here = dirname(fileURLToPath(import.meta.url));
const root = join(here, "..", "..");
const wasmPath =
  process.env.STOCH_WASM_PATH ||
  join(root, "target/wasm32-unknown-unknown/release/stoch_abi.wasm");
const wasmBytes = new Uint8Array(await readFile(wasmPath));

const BASE_STATE = {
  instrument: 0,
  missingSlot: 0,
  l: 0n,
  u: 1400n,
  c: 400n,
  b: 0n,
  r: 0n,
  tts: 10n,
  ttrEff: 10n,
  nEff: 1000n,
  defect: 0n,
  reversible: 1,
  govCorrupt: 0,
  vitalFloor: 0,
  govFloor: 0,
  tape: 1,
  site: 0,
  acceptThreshold: 100_000n,
  bandWidth: 50_000n,
  guard: [500_000n, 500_000n, 500_000n, 500_000n, 500_000n, 500_000n, 500_000n],
  budget: 1000n,
  elapsed: 10n,
  proposition: 0,
  stepIndex: -1,
  lethalOmission: 0,
  reopenSealed: 0,
};

const state = (patch = {}) => ({ ...BASE_STATE, ...patch });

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
    assert.throws(
      () => core.step(state({ l: minI64 - 1n })),
      (e) => e instanceof AbiError && e.abiCode === "E_BIGINT_PRECISION",
    );
    assert.throws(
      () => core.step(state({ u: maxI64 + 1n })),
      (e) => e instanceof AbiError && e.abiCode === "E_BIGINT_PRECISION",
    );
    assert.throws(
      () => core.diagnose([{ sEpi: maxI64 + 1n, sVital: 0n, sGov: 0n, thetaBasin: 0n, absorbed: 0, reserve: 0 }]),
      (e) => e instanceof AbiError && e.abiCode === "E_BIGINT_PRECISION",
    );
  } finally {
    core.close();
  }
});

test("adapter enforces signed i32 integer bounds before setInt32", () => {
  const core = open(wasmBytes, ABI_VERSION);
  try {
    for (const bad of [1.5, Number.NaN, Number.POSITIVE_INFINITY, 2147483648, -2147483649]) {
      assert.throws(
        () => core.step(state({ site: bad })),
        (e) => e instanceof AbiError && e.abiCode === "E_INT32_RANGE",
      );
    }
    assert.throws(
      () => core.diagnose([{ sEpi: 0n, sVital: 0n, sGov: 0n, thetaBasin: 0n, absorbed: 0, reserve: 2147483648 }]),
      (e) => e instanceof AbiError && e.abiCode === "E_INT32_RANGE",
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
    assert.throws(fn, (e) => e instanceof AbiError && e.abiCode === "E_CLOSED");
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
  assert.throws(
    () => readDataEnd(buildWasmWithDataSegments([negSeg])),
    (e) => e instanceof AbiError && e.abiCode === "E_ARENA_BASE",
  );

  // Missing trailing 0x0b end opcode must be refused
  const missingEnd = [0, 0x41, ...sleb32(16), 0x00, ...uleb(4), 1, 2, 3, 4];
  assert.throws(
    () => readDataEnd(buildWasmWithDataSegments([missingEnd])),
    (e) => e instanceof AbiError && e.abiCode === "E_ARENA_BASE",
  );

  // Truncated binary must throw E_ARENA_BASE
  assert.throws(
    () => readDataEnd(wasm.slice(0, 12)),
    (e) => e instanceof AbiError && e.abiCode === "E_ARENA_BASE",
  );
  assert.throws(
    () => readDataEnd(new Uint8Array([0, 1, 2])),
    (e) => e instanceof AbiError && e.abiCode === "E_ARENA_BASE",
  );
});

// ---------------------------------------------------------------------------
// 2. Browser module security & regression tests
// ---------------------------------------------------------------------------

function makeShellSandbox(extraWindow = {}) {
  const features = {};
  const noop = () => {};
  const makeNode = (tag = "div") => {
    const attrs = new Map();
    const el = {
      tagName: tag.toUpperCase(),
      nodeType: 1,
      children: [],
      childNodes: [],
      attributes: [],
      style: {},
      classList: { add: noop, remove: noop, toggle: noop, contains: () => false },
      setAttribute(k, v) {
        attrs.set(k, String(v));
        this.attributes = [...attrs.entries()].map(([name, value]) => ({ name, value }));
      },
      getAttribute(k) {
        return attrs.get(k) ?? null;
      },
      removeAttribute(k) {
        attrs.delete(k);
        this.attributes = [...attrs.entries()].map(([name, value]) => ({ name, value }));
      },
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
    return el;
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
    Array,
    Object,
    String,
    RegExp,
    Math,
    Date,
    setTimeout,
    clearTimeout,
  });
  return { ctx, doc, features };
}

test("quote-bookmarks.js rejects unsafe import records and URLs and maps full UTF-16 ranges", async () => {
  const code = await readFile(join(root, "theme/modules/quote-bookmarks.js"), "utf8");
  const { ctx, doc, features } = makeShellSandbox();

  // Provide a multi-node <main> with messy whitespace and > 120-char quote for locateQuoteRangeInMain
  const t1 = { nodeType: 3, nodeValue: "  Alpha   beta\n\tgamma ", parentElement: { closest: () => null, tagName: "P" } };
  const longTail = "delta epsilon zeta eta theta iota kappa lambda mu nu xi omicron pi rho sigma tau upsilon phi chi psi omega end.";
  const t2 = { nodeType: 3, nodeValue: longTail, parentElement: { closest: () => null, tagName: "P" } };
  const mainMock = { tagName: "MAIN" };
  t1.parentElement.parentElement = mainMock;
  t2.parentElement.parentElement = mainMock;
  const nodes = [t1, t2];
  let cursor = 0;
  doc.querySelector = (sel) => (sel === "main" ? mainMock : null);
  doc.createTreeWalker = () => ({ nextNode: () => nodes[cursor++] ?? null });

  vm.runInContext(code, ctx);
  const qb = features["quote-bookmarks"];
  assert.ok(qb);

  const { sanitizeImportedRecord, bmHref, locateQuoteRangeInMain } = qb;

  assert.equal(sanitizeImportedRecord({ id: "1", type: "page", lang: "en", pageFile: "01-x.html", fragment: "#s1" }, "bm")?.pageFile, "01-x.html");
  assert.equal(sanitizeImportedRecord({ id: "1", type: "page", lang: "xx", pageFile: "01-x.html" }, "bm"), null);
  assert.equal(sanitizeImportedRecord({ id: "1", type: "page", lang: "en", pageFile: "javascript:alert(1)" }, "bm"), null);
  assert.equal(sanitizeImportedRecord({ id: "1", type: "page", lang: "en", pageFile: "//evil.com/a.html" }, "bm"), null);
  assert.equal(sanitizeImportedRecord({ id: "1", type: "page", lang: "en", pageFile: "01-x.html", fragment: "javascript:alert(1)" }, "bm"), null);
  assert.equal(sanitizeImportedRecord({ id: "1", type: "page", lang: "en", pageFile: "01-x.html", fragment: "#bad<script>" }, "bm"), null);
  assert.ok(sanitizeImportedRecord({ id: "1", type: "quote", lang: "pt-BR", pageFile: "01-x.html", fragment: "#:~:text=alpha,omega" }, "bm"));

  assert.equal(sanitizeImportedRecord({ id: "a1", title: "T", sites: ["T1"], sha256: "a".repeat(64), anchors: ["x"] }, "autopsy")?.id, "a1");
  assert.equal(sanitizeImportedRecord({ id: "a1", title: "T", sha256: "a".repeat(64) }, "autopsy"), null);
  assert.equal(sanitizeImportedRecord({ id: "a1", title: "T", sites: ["T1"], sha256: "not-hex" }, "autopsy"), null);
  assert.equal(sanitizeImportedRecord({ id: "a1", title: "T", sites: ["T1"], sha256: "", anchors: [123] }, "autopsy"), null);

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
  const code = await readFile(join(root, "theme/modules/anagnorisis.js"), "utf8");
  const { ctx, features } = makeShellSandbox({ crypto: undefined });
  vm.runInContext(code, ctx);
  const anag = features["anagnorisis"];
  assert.ok(anag);
  const hash = await anag.sha256Hex("test-payload");
  assert.equal(hash, null);
  assert.match(code, /Unverifiable \(WebCrypto unavailable\)/);
});

test("scholar-tools.js sanitizeHtmlFragment strips scripts, iframes, on* attrs, javascript: URLs, and id", async () => {
  const code = await readFile(join(root, "theme/modules/scholar-tools.js"), "utf8");
  const { ctx, features } = makeShellSandbox();
  vm.runInContext(code, ctx);
  const st = features["scholar-tools"];
  assert.ok(st);

  const removed = [];
  const makeRichEl = (tag, initAttrs = {}) => {
    const attrMap = new Map(Object.entries(initAttrs));
    return {
      tagName: tag.toUpperCase(),
      get attributes() {
        return [...attrMap.entries()].map(([name, value]) => ({ name, value }));
      },
      getAttribute: (k) => attrMap.get(k) ?? null,
      removeAttribute: (k) => attrMap.delete(k),
      remove: () => removed.push(tag),
    };
  };
  const badScript = makeRichEl("script");
  const badIframe = makeRichEl("iframe");
  const badStyle = makeRichEl("style");
  const badLink = makeRichEl("a", { id: "dup", href: "java\tscript:alert(1)", onclick: "evil()" });
  const goodLink = makeRichEl("a", { id: "sec", href: "https://stochology.org", onerror: "x()" });
  const rootNode = {
    cloneNode() {
      return {
        querySelectorAll(sel) {
          if (sel.indexOf("script") !== -1) return [badScript, badIframe, badStyle];
          return [badLink, goodLink];
        },
      };
    },
  };

  st.sanitizeHtmlFragment(rootNode);
  assert.equal(removed.length, 3);
  assert.equal(badLink.getAttribute("href"), null);
  assert.equal(badLink.getAttribute("onclick"), null);
  assert.equal(badLink.getAttribute("id"), null);
  assert.equal(goodLink.getAttribute("href"), "https://stochology.org");
  assert.equal(goodLink.getAttribute("onerror"), null);
  assert.equal(goodLink.getAttribute("id"), null);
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
