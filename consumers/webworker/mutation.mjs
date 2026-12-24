// 24-point divergence mutation harness (`D1`–`D24`) for the WebWorker ABI v3 consumer.
//
// For each divergence point, applies one targeted violation to a temporary copy of
// `worker.mjs` inside a disk-backed temp dir (`TMPDIR` or `$XDG_CACHE_HOME/stoch-tmp`),
// runs that point's test across the `worker_threads` boundary against both the unmutated
// control and the mutated copy using `--test-reporter=tap`, and requires control pass >= 1
// and mutant fail >= 1.
//
// Run: node consumers/webworker/mutation.mjs

import { spawnSync } from "node:child_process";
import { mkdirSync, rmSync } from "node:fs";
import { mkdtemp, readFile, writeFile } from "node:fs/promises";
import { homedir } from "node:os";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const here = dirname(fileURLToPath(import.meta.url));
const root = join(here, "..", "..");
const workerPath = join(here, "worker.mjs");
const abiTomlPath = process.env.STOCH_ABI_PATH || join(root, "crates/stoch-abi/abi.toml");
const wasmPath =
  process.env.STOCH_WASM_PATH ||
  join(root, "target/wasm32-unknown-unknown/release/stoch_abi.wasm");
const fixturePath =
  process.env.STOCH_FIXTURE_PATH || join(root, "crates/stoch-core/vectors.kv");

const MUTATIONS = [
  {
    point: "D1",
    pattern: "D1 ",
    why: "the safe-integer limit moves past 2^53, so a lost bit is accepted",
    from: "const limit = 9007199254740991n; // Number.MAX_SAFE_INTEGER",
    to: "const limit = 9007199254740994n; // Number.MAX_SAFE_INTEGER",
  },
  {
    point: "D2",
    pattern: "D2 ",
    why: "the probe fraction is adjusted on the host side instead of crossing as decided",
    from: "      fraction: payload0,",
    to: "      fraction: payload0 + 1n,",
  },
  {
    point: "D3",
    pattern: "D3 ",
    why: "the low word is written big-endian",
    from: "      if (is64) view.setBigInt64(offset + at, i64(val, wire), true);",
    to: '      if (is64) view.setBigInt64(offset + at, i64(val, wire), key !== "l");',
  },
  {
    point: "D4",
    pattern: "D4 ",
    why: "the Missing sentinel is coerced to a present zero",
    from: "        sVital: view.getBigInt64(out + 16, true),",
    to: "        sVital: view.getBigInt64(out + 16, true) < 0n ? 0n : view.getBigInt64(out + 16, true),",
  },
  {
    point: "D5",
    pattern: "D5 ",
    why: "the tag range widens to 0..=6, so an unknown tag decodes as a regime",
    from: `  if (!Number.isInteger(tag) || tag < 0 || tag > 5) {
    throw new AbiError("E_UNKNOWN_TAG", \`regime tag \${tag} is outside 0..=5\`);
  }
  const name = REGIME_NAMES[tag];`,
    to: `  if (!Number.isInteger(tag) || tag < 0 || tag > 6) {
    throw new AbiError("E_UNKNOWN_TAG", \`regime tag \${tag} is outside 0..=5\`);
  }
  const name = REGIME_NAMES[tag];`,
  },
  {
    point: "D6",
    pattern: "D6 ",
    why: "the view is not rebuilt after a grow, so the next call reads a detached buffer",
    from: "    if (live.memory.buffer !== view.buffer) {",
    to: "    if (false) {",
  },
  {
    point: "D7",
    pattern: "D7 ",
    why: "a base below the floor is accepted, so the arena can land inside the module store",
    from: "  if (base < floor) {",
    to: "  if (false) {",
  },
  {
    point: "D8",
    pattern: "D8 ",
    why: "a negative return is not treated as a refusal, so a code reads as a tag",
    from: '      if (tag < 0) core(tag, "step");',
    to: '      if (tag < -100) core(tag, "step");',
  },
  {
    point: "D9",
    pattern: "D9 ",
    why: "the instrument field is dropped, so a quarantined row reaches the channel check",
    from: '[0, 0, "instrument", "instrument"],',
    to: '[0, 0, "govFloor", "instrument"],',
  },
  {
    point: "D10",
    pattern: "D10 ",
    why: "the acceptance threshold moves by one, so the band edge lands on the wrong side",
    from: "      const val = state[key] ?? 0;",
    to: '      const val = key === "acceptThreshold" ? state[key] + 1n : (state[key] ?? 0);',
  },
  {
    point: "D11",
    pattern: "D11 ",
    why: "the worker demands an export the module does not declare",
    from: '  "diagnose",\n];',
    to: '  "diagnose",\n  "diagnose_v2",\n];',
  },
  {
    point: "D12",
    pattern: "D12 ",
    why: "the digest is read one byte off, so it no longer matches the fixture",
    from: "      const status = live.vectors_hash(at);",
    to: "      const status = live.vectors_hash(at + 1);",
  },
  {
    point: "D13",
    pattern: "D13 ",
    why: "NoAction is reported as an inward action, so the derived table is wrong",
    from: "  if (tag === 5) return 2; // ActionSet::None",
    to: "  if (tag === 5) return 1; // ActionSet::None",
  },
  {
    point: "D14",
    pattern: "D14 ",
    why: "an unknown constraint payload is defaulted instead of refused",
    from: "    if (payload1 < 0 || payload1 > 1) {",
    to: "    if (false) {",
  },
  {
    point: "D15",
    pattern: "D15 ",
    why: "acceptSentence writes every step at stride+0, allowing later valid steps to overwrite earlier Unparsable steps",
    from: "        writeStateAt(stride + i * STATE_REC_BYTES, safeStates[i]);",
    to: "        writeStateAt(stride, safeStates[i]);",
  },
  {
    point: "D16",
    pattern: "D16 ",
    why: "acceptSentence drops negative return codes instead of throwing E_CORE",
    from: '      if (tag < 0) core(tag, "accept_sentence");',
    to: '      if (tag < -100) core(tag, "accept_sentence");',
  },
  {
    point: "D17",
    pattern: "D17 ",
    why: "initiative field is dropped from STATE_FIELDS, breaking ABI v3 posture gating",
    from: '  [216, 0, "initiative", "initiative"],',
    to: '  [216, 0, "lethalOmission", "initiative"],',
  },
  {
    point: "D18",
    pattern: "D18 ",
    why: "stepBilateral drops negative return codes instead of throwing E_CORE",
    from: '      if (tag < 0) core(tag, "step_bilateral");',
    to: '      if (tag < -100) core(tag, "step_bilateral");',
  },
  {
    point: "D19",
    pattern: "D19 ",
    why: "stepBilateral aliases recBOff onto recAOff instead of keeping both records disjoint",
    from: "      const recBOff = stride + STATE_REC_BYTES;",
    to: "      const recBOff = recAOff;",
  },
  {
    point: "D20",
    pattern: "D20 ",
    why: "assertControlInput skips diagnostic-only key checks, allowing cloned/spread DiagnosisOut into control",
    from: "        if (DIAGNOSTIC_KEYS.has(norm)) {",
    to: "        if (false) {",
  },
  {
    point: "D21",
    pattern: "D21 ",
    why: "stepBilateral readFlag coerces non-0/1 integers to true instead of refusing E_UNKNOWN_PAYLOAD",
    from: "        if (val === 1) return true;",
    to: "        if (val !== 0) return true;",
  },
  {
    point: "D22",
    pattern: "D22 ",
    hits: 2,
    why: "stepBilateral skips ex-post control separation check on stateB (client + worker)",
    from: '      const safeB = assertControlInput(stateB, "stepBilateral");',
    to: "      const safeB = stateB;",
  },
  {
    point: "D23",
    pattern: "D23 ",
    hits: 2,
    why: "stepBilateral skips ex-post control separation check on coupling (client + worker)",
    from: '      const safeC = assertControlInput(coupling, "coupling");',
    to: "      const safeC = coupling;",
  },
  {
    point: "D24",
    pattern: "D24 ",
    why: "stepBilateral widens basin_b_margin upper bound past 1_000_000n",
    from: "      if (basinBMargin < 0n || basinBMargin > 1_000_000n) {",
    to: "      if (basinBMargin < 0n || basinBMargin > 2_000_000n) {",
  },
];

const TEST_HARNESS_SOURCE = `import { after, test } from "node:test";
import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import { readFile } from "node:fs/promises";
import { pathToFileURL } from "node:url";

const workerMod = await import(pathToFileURL(process.env.STOCH_WORKER_PATH).href);
const {
  ABI_VERSION,
  AbiError,
  MAX_STEPS,
  actionSet,
  arenaBase,
  arenaBytes,
  assertBase,
  decodeRegime,
  openWorker,
  readDataEnd,
  toSafeNumber,
} = workerMod;

const wasmPath = process.env.STOCH_WASM_PATH;
const fixturePath = process.env.STOCH_FIXTURE_PATH;
const bytes = new Uint8Array(await readFile(wasmPath));

const BASE_STATE = {
  instrument: 0,
  missingSlot: 0,
  l: 0n,
  u: 1400n,
  c: 400n,
  b: 0n,
  r: 0n,
  tts: 11n,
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
  clocksMissing: 0,
  basinUnverified: 0,
};

const state = (patch = {}) => ({ ...BASE_STATE, ...patch });

function assertAbiErrorSync(fn, abiCode, coreCode) {
  assert.throws(
    fn,
    (err) =>
      err instanceof AbiError &&
      err.abiCode === abiCode &&
      (coreCode === undefined || err.coreCode === coreCode),
  );
}

async function assertAbiErrorAsync(fn, abiCode, coreCode) {
  await assert.rejects(
    fn,
    (err) =>
      err instanceof AbiError &&
      err.abiCode === abiCode &&
      (coreCode === undefined || err.coreCode === coreCode),
  );
}

let cachedWorker = null;
const getWorker = async () => (cachedWorker ??= await openWorker(bytes));

after(async () => {
  if (cachedWorker !== null) {
    await cachedWorker.close();
    cachedWorker = null;
  }
});

test("D1 — i64 crosses worker as bigint, and toSafeNumber refuses 2**53", async () => {
  const worker = await getWorker();
  assert.equal(typeof worker.version, "bigint");
  assert.equal(worker.version, ABI_VERSION);
  assert.equal(toSafeNumber(9007199254740991n), 9007199254740991);
  assertAbiErrorSync(() => toSafeNumber(9007199254740992n), "E_BIGINT_PRECISION");
  await assertAbiErrorAsync(() => worker.step(state({ l: 0 })), "E_BIGINT_REQUIRED");
  const regime = await worker.step(state({ l: 0n, u: 1_000_000_000n, c: 1n }));
  assert.equal(regime.tag, 1);
  assert.equal(regime.fraction, 999_999n);
});

test("D2 — probe fraction comes from worker module, truncating: 714285", async () => {
  const worker = await getWorker();
  const regime = await worker.step(state({ l: 0n, u: 1400n, c: 400n }));
  assert.equal(regime.tag, 1);
  assert.equal(regime.fraction, 714_285n);
});

test("D3 — record is little-endian across worker boundary", async () => {
  const worker = await getWorker();
  const regime = await worker.step(state({ l: 1n, u: 3n, c: 2n }));
  assert.equal(regime.tag, 1);
  assert.equal(regime.fraction, 500_000n);
  await assertAbiErrorAsync(
    () => worker.step(state({ l: 72057594037927936n, u: 216172782113783808n, c: 2n })),
    "E_CORE",
    -5,
  );
});

test("D4 — -1n is Missing on the wire and not coerced to 0n", async () => {
  const worker = await getWorker();
  const missing = [-1n, -1n, -1n, -1n, -1n, -1n, -1n];
  const verdict = await worker.accept(state({ guard: missing }));
  assert.equal(verdict.tag, 3);
  const diagnosis = await worker.diagnose([
    { sEpi: 500_000n, sVital: -1n, sGov: 600_000n, thetaBasin: 250_000n, absorbed: 0, reserve: 0 },
  ]);
  assert.equal(diagnosis.sVital, -1n);
  assert.notEqual(diagnosis.sVital, 0n);
  assert.equal(diagnosis.thetaBasin, 250_000n);
});

test("D5 — tag outside 0..=5 is refused, never coerced", () => {
  assertAbiErrorSync(() => decodeRegime(6, 0n, 0), "E_UNKNOWN_TAG");
  assertAbiErrorSync(() => decodeRegime(-1, 0n, 0), "E_UNKNOWN_TAG");
});

test("D6 — after worker memory grows, view is rebuilt and next call still works", async () => {
  const worker = await getWorker();
  const before = (await worker.info()).memoryBytes;
  const pages = await worker.reserve(1024);
  const afterInfo = await worker.info();
  assert.ok(afterInfo.memoryBytes > before);
  assert.equal(pages, afterInfo.memoryBytes / 65536);
  const regime = await worker.step(state({ l: 0n, u: 1400n, c: 400n }));
  assert.equal(regime.fraction, 714_285n);
});

test("D7 — arena sits at top of memory above store end", async () => {
  const worker = await getWorker();
  const info = await worker.info();
  const bytes1 = arenaBytes(1);
  assert.equal(info.base % 8, 0);
  assert.ok(info.base + bytes1 <= info.memoryBytes);
  const storeEnd = readDataEnd(bytes) + MAX_STEPS * 80;
  assert.ok(info.base >= storeEnd);
  assert.equal(arenaBase(info.memoryBytes, 1) <= info.base + 7, true);
  assertAbiErrorSync(() => assertBase(storeEnd, storeEnd + 8), "E_ARENA_BASE");
});

test("D8 — negative return throws E_CORE; boundaries answer tags", async () => {
  const worker = await getWorker();
  assert.equal((await worker.step(state({ l: 5n, u: 10n, c: 5n }))).tag, 0);
  assert.equal((await worker.step(state({ l: 1n, u: 5n, c: 5n }))).tag, 5);
  await assertAbiErrorAsync(
    () => worker.step(state({ l: 0n, u: 1_000_000_000n, c: 999_999_999n })),
    "E_CORE",
    -9,
  );
  await assertAbiErrorAsync(() => worker.step(state({ l: 10n, u: 5n, c: 5n })), "E_CORE", -2);
});

test("D9 — instrument field crosses worker intact and intact channel quarantines incomplete slot", async () => {
  const worker = await getWorker();
  const halt = await worker.step(state({ instrument: 1, missingSlot: 3, tts: 5n, ttrEff: 10n }));
  assert.equal(halt.tag, 4);
  assert.equal(halt.cause, 0);
  const quarantine = await worker.step(
    state({ instrument: 1, missingSlot: 3, tts: 11n, ttrEff: 10n, govCorrupt: 0 }),
  );
  assert.equal(quarantine.tag, 3);
  assert.equal(quarantine.missing, 3);
});

test("D10 — acceptance band is half-open: threshold+width is interior, one below is boundary", async () => {
  const worker = await getWorker();
  const atUpper = await worker.accept(
    state({ guard: [150_000n, 150_000n, 150_000n, 150_000n, 150_000n, 150_000n, 150_000n], site: 1 }),
  );
  assert.equal(atUpper.tag, 0);
  const below = await worker.accept(
    state({ guard: [149_999n, 149_999n, 149_999n, 149_999n, 149_999n, 149_999n, 149_999n], site: 1 }),
  );
  assert.equal(below.tag, 1);
  assert.equal(below.margin, 149_999n);
});

test("D11 — module declares no imports and exports exact 8 ABI symbols", async () => {
  const module = new WebAssembly.Module(bytes);
  assert.deepEqual(WebAssembly.Module.imports(module), []);
  const worker = await openWorker(bytes);
  try {
    for (const name of ["memory", "abi_version", "vectors_hash", "step", "step_bilateral", "accept", "accept_sentence", "diagnose"]) {
      assert.ok(worker.exportNames.includes(name));
    }
    assert.equal(worker.exportNames.length, 8);
  } finally {
    await worker.close();
  }
});

test("D12 — worker digest matches SHA-256 of fixture on disk", async () => {
  const worker = await getWorker();
  const fixture = await readFile(fixturePath);
  const expected = createHash("sha256").update(fixture).digest("hex");
  assert.equal(await worker.digestHex(), expected);
  assert.equal((await worker.digest()).length, 32);
});

test("D13 — actionSet is derived on host side and only tag 5 is None", () => {
  const table = [0, 1, 2, 3, 4, 5].map((tag) => actionSet(tag));
  assert.deepEqual(table, [0, 0, 1, 1, 1, 2]);
  assertAbiErrorSync(() => actionSet(6), "E_UNKNOWN_TAG");
});

test("D14 — unknown payload is refused, never defaulted", () => {
  assert.equal(decodeRegime(4, 0n, 3).cause, 3);
  assert.equal(decodeRegime(4, 0n, 4).cause, 4);
  assertAbiErrorSync(() => decodeRegime(4, 0n, 5), "E_UNKNOWN_PAYLOAD");
  assertAbiErrorSync(() => decodeRegime(2, 0n, 2), "E_UNKNOWN_PAYLOAD");
  assertAbiErrorSync(() => decodeRegime(3, 0n, 0), "E_UNKNOWN_PAYLOAD");
});

const COUPLING_ZERO = {
  tauLoopA: 10n,
  tauLoopB: 20n,
  tauDwellA: 5n,
  basinTolB: 100n,
  basinLoadB: 0n,
  spilloverAToB: 0n,
};

function makeSyntheticBilateralWasm({ tempoFlag = 0, basinMargin = 1_000_000 } = {}) {
  const lebU = (n) => {
    const out = [];
    let v = n >>> 0;
    do {
      let b = v & 0x7f;
      v >>>= 7;
      if (v) b |= 0x80;
      out.push(b);
    } while (v);
    return out;
  };
  const lebS = (n) => {
    const out = [];
    let v = BigInt(n);
    while (true) {
      let b = Number(v & 0x7fn);
      v >>= 7n;
      const done = (v === 0n && (b & 0x40) === 0) || (v === -1n && (b & 0x40) !== 0);
      if (!done) b |= 0x80;
      out.push(b);
      if (done) break;
    }
    return out;
  };
  const str = (s) => {
    const b = [...Buffer.from(s, "utf8")];
    return [...lebU(b.length), ...b];
  };
  const sec = (id, body) => [id, ...lebU(body.length), ...body];
  const I32 = 0x7f, I64 = 0x7e;
  const types = [
    [0x60, 0, 1, I64],
    [0x60, 1, I32, 1, I32],
    [0x60, 2, I32, I32, 1, I32],
    [0x60, 3, I32, I32, I32, 1, I32],
    [0x60, 4, I32, I32, I32, I32, 1, I32],
  ];
  const typeSec = sec(1, [...lebU(types.length), ...types.flat()]);
  const funcIdxs = [0, 1, 2, 4, 2, 3, 3];
  const funcSec = sec(3, [...lebU(funcIdxs.length), ...funcIdxs]);
  const memSec = sec(5, [1, 0, 1]);
  const expEntries = [
    ["memory", 2, 0], ["abi_version", 0, 0], ["vectors_hash", 0, 1],
    ["step", 0, 2], ["step_bilateral", 0, 3], ["accept", 0, 4],
    ["accept_sentence", 0, 5], ["diagnose", 0, 6],
  ];
  const expSec = sec(7, [...lebU(expEntries.length), ...expEntries.flatMap(([n, k, i]) => [...str(n), k, i])]);
  const fnBody = (ops) => {
    const b = [0, ...ops, 0x0b];
    return [...lebU(b.length), ...b];
  };
  const biOps = [
    0x20, 3, 0x41, ...lebS(136), 0x6a, 0x42, ...lebS(basinMargin), 0x37, 0x03, 0x00,
    0x20, 3, 0x41, ...lebS(144), 0x6a, 0x41, ...lebS(tempoFlag), 0x36, 0x02, 0x00,
    0x41, 0x00,
  ];
  const bodies = [
    fnBody([0x42, ...lebS(3)]),
    fnBody([0x41, 0]),
    fnBody([0x41, 0]),
    fnBody(biOps),
    fnBody([0x41, 0]),
    fnBody([0x41, 0]),
    fnBody([0x41, 0]),
  ];
  const codeSec = sec(10, [...lebU(bodies.length), ...bodies.flat()]);
  return new Uint8Array([0x00, 0x61, 0x73, 0x6d, 0x01, 0x00, 0x00, 0x00, ...typeSec, ...funcSec, ...memSec, ...expSec, ...codeSec]);
}

test("D15 — acceptSentence enforces Pass 1 preemption across multi-step strides", async () => {
  const worker = await getWorker();
  const sValid = state({ l: 200n, u: 400n, c: 120n, tts: 20n, ttrEff: 10n, site: 1, stepIndex: 0 });
  const sMissing = state({
    l: 200n, u: 400n, c: 120n, tts: 20n, ttrEff: 10n, site: 1, stepIndex: 1,
    guard: [-1n, -1n, -1n, 500_000n, 500_000n, 500_000n, 500_000n],
  });
  const res = await worker.acceptSentence([sMissing, sValid]);
  assert.equal(res.tag, 3);
  assert.equal(res.reason, 2);
});

test("D16 — acceptSentence refuses > MAX_STEPS and surfaces negative core refusals", async () => {
  const worker = await getWorker();
  const overMaxStates = new Array(MAX_STEPS + 1).fill(state());
  await assertAbiErrorAsync(() => worker.acceptSentence(overMaxStates), "E_ARENA_OVERFLOW");
  await assertAbiErrorAsync(
    () => worker.acceptSentence([state({ site: 1, proposition: 2 })]),
    "E_CORE",
    -11,
  );
});

test("D17 — ABI v3 initiative posture field crosses worker and gates T3/T7", async () => {
  const worker = await getWorker();
  const buffered = state({ l: 200n, u: 400n, c: 120n });
  const unbonded = await worker.step(state({ ...buffered, initiative: 4, commitmentUnbonded: 1 }));
  assert.equal(unbonded.tag, 3);
  assert.equal(unbonded.missing, 7);
  const breached = await worker.step(state({ ...buffered, initiative: 3, metisFirewallBreached: 1 }));
  assert.equal(breached.tag, 3);
  assert.equal(breached.missing, 3);
  await assertAbiErrorAsync(
    () => worker.step(state({ ...buffered, initiative: 5 })),
    "E_CORE",
    -14,
  );
});

test("D18 — stepBilateral surfaces negative core refusals", async () => {
  const worker = await getWorker();
  const valid = state({ l: 200n, u: 400n, c: 120n });
  await assertAbiErrorAsync(
    () => worker.stepBilateral(valid, valid, { ...COUPLING_ZERO, basinLoadB: -1n }),
    "E_CORE",
    -5,
  );
});

test("D19 — stepBilateral keeps stateA and stateB distinct across the wire", async () => {
  const worker = await getWorker();
  const sA = state({ l: 0n, u: 1400n, c: 400n, tts: 20n, ttrEff: 10n });
  const sB = state({ l: 1n, u: 5n, c: 5n, tts: 20n, ttrEff: 10n });
  const res = await worker.stepBilateral(sA, sB, COUPLING_ZERO);
  assert.notEqual(res.regimeA.tag, res.regimeB.tag);
});

test("D20 — ex-post DiagnosisOut and spread diagnostic keys cannot re-enter control", async () => {
  const worker = await getWorker();
  const diag = await worker.diagnose([
    { sEpi: 400_000n, sVital: 500_000n, sGov: 600_000n, thetaBasin: 700_000n, absorbed: 0, reserve: 10 },
  ]);
  await assertAbiErrorAsync(() => worker.step({ ...state(), sEpi: diag.sEpi }), "E_EX_POST_CONTROL");
  await assertAbiErrorAsync(() => worker.step({ ...state(), nested: { s_vital: 1n } }), "E_EX_POST_CONTROL");
});

test("D21 — stepBilateral refuses invalid boolean flag (> 1) with E_UNKNOWN_PAYLOAD", async () => {
  const syn = await openWorker(makeSyntheticBilateralWasm({ tempoFlag: 2, basinMargin: 500_000 }));
  try {
    const valid = state({ l: 200n, u: 400n, c: 120n });
    await assertAbiErrorAsync(() => syn.stepBilateral(valid, valid, COUPLING_ZERO), "E_UNKNOWN_PAYLOAD");
  } finally {
    await syn.close();
  }
});

test("D22 — stepBilateral refuses ex-post DiagnosisOut passed as stateB specifically", async () => {
  const worker = await getWorker();
  const diag = await worker.diagnose([
    { sEpi: 400_000n, sVital: 500_000n, sGov: 600_000n, thetaBasin: 700_000n, absorbed: 0, reserve: 10 },
  ]);
  const valid = state({ l: 200n, u: 400n, c: 120n });
  await assertAbiErrorAsync(() => worker.stepBilateral(valid, diag, COUPLING_ZERO), "E_EX_POST_CONTROL");
});

test("D23 — stepBilateral refuses ex-post DiagnosisOut and null in coupling", async () => {
  const worker = await getWorker();
  const diag = await worker.diagnose([
    { sEpi: 400_000n, sVital: 500_000n, sGov: 600_000n, thetaBasin: 700_000n, absorbed: 0, reserve: 10 },
  ]);
  const valid = state({ l: 200n, u: 400n, c: 120n });
  await assertAbiErrorAsync(() => worker.stepBilateral(valid, valid, diag), "E_EX_POST_CONTROL");
  await assertAbiErrorAsync(() => worker.stepBilateral(valid, valid, null), "E_EX_POST_CONTROL");
});

test("D24 — stepBilateral enforces basin_b_margin upper bound 1_000_000n", async () => {
  const syn = await openWorker(makeSyntheticBilateralWasm({ tempoFlag: 0, basinMargin: 1_000_001 }));
  try {
    const valid = state({ l: 200n, u: 400n, c: 120n });
    await assertAbiErrorAsync(() => syn.stepBilateral(valid, valid, COUPLING_ZERO), "E_UNKNOWN_PAYLOAD");
  } finally {
    await syn.close();
  }
});
`;

function runTest(pattern, testFile, targetWorkerPath) {
  const result = spawnSync(
    process.execPath,
    ["--test", "--test-reporter=tap", "--test-name-pattern", pattern, testFile],
    {
      encoding: "utf8",
      env: {
        ...process.env,
        STOCH_ABI_PATH: abiTomlPath,
        STOCH_WASM_PATH: wasmPath,
        STOCH_FIXTURE_PATH: fixturePath,
        STOCH_WORKER_PATH: targetWorkerPath,
      },
    },
  );
  const output = `${result.stdout ?? ""}${result.stderr ?? ""}`;
  const pass = Number(output.match(/^# pass (\d+)/m)?.[1] ?? "-1");
  const fail = Number(output.match(/^# fail (\d+)/m)?.[1] ?? "-1");
  return { status: result.status, pass, fail, output };
}

const workerSource = await readFile(workerPath, "utf8");
const tmpBase =
  (process.env.TMPDIR && process.env.TMPDIR.trim()) ||
  join(process.env.XDG_CACHE_HOME || join(homedir(), ".cache"), "stoch-tmp");
mkdirSync(tmpBase, { recursive: true });
const workDir = await mkdtemp(join(tmpBase, "stoch-webworker-mutation-"));
const tmpWorker = join(workDir, "worker.mjs");
const tmpTests = join(workDir, "harness.test.mjs");

let cleaned = false;
function cleanupSync() {
  if (cleaned) return;
  cleaned = true;
  rmSync(workDir, { recursive: true, force: true });
}

process.on("SIGINT", () => {
  cleanupSync();
  process.exit(130);
});
process.on("SIGTERM", () => {
  cleanupSync();
  process.exit(143);
});

const rows = [];
let clean = true;

try {
  await writeFile(tmpTests, TEST_HARNESS_SOURCE);

  for (const mutation of MUTATIONS) {
    const expectedHits = mutation.hits ?? 1;
    const totalHits = workerSource.split(mutation.from).length - 1;
    if (totalHits !== expectedHits) {
      rows.push({ ...mutation, verdict: `the mutation point occurs ${totalHits} times (expected ${expectedHits})` });
      clean = false;
      continue;
    }

    await writeFile(
      tmpWorker,
      expectedHits === 1
        ? workerSource.replace(mutation.from, mutation.to)
        : workerSource.replaceAll(mutation.from, mutation.to),
    );

    const control = runTest(mutation.pattern, tmpTests, workerPath);
    const mutated = runTest(mutation.pattern, tmpTests, tmpWorker);
    const caught =
      control.status === 0 &&
      control.fail === 0 &&
      control.pass >= 1 &&
      mutated.status !== 0 &&
      mutated.fail >= 1;
    if (!caught) clean = false;
    rows.push({
      ...mutation,
      verdict: caught
        ? `caught (control ${control.pass} pass, mutant ${mutated.fail} fail)`
        : `NOT CAUGHT (control ${control.status}/${control.pass} pass/${control.fail} fail, mutant ${mutated.status}/${mutated.fail} fail)`,
    });
  }
} finally {
  cleanupSync();
}

for (const row of rows) {
  console.log(`${row.point}  ${row.verdict}`);
  console.log(`     violation: ${row.why}`);
}
console.log(
  `\n${rows.filter((row) => row.verdict.startsWith("caught")).length} of ${MUTATIONS.length} points are caught by their own test`,
);
process.exit(clean ? 0 : 1);
