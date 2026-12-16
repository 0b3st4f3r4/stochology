// One test per divergence point of the archived design document (`02-arquitetura.md` §8.2).
//
// Each test is written so that it FAILS when its point is violated: the assertion is
// the property, not the name of the property. Run with `node --test`.

import { test } from "node:test";
import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import { readFile } from "node:fs/promises";

import {
  ABI_VERSION,
  AXIS_MASK_EPI,
  AXIS_MASK_GOV,
  AXIS_MASK_VITAL,
  AbiError,
  type Core,
  MAX_ABS,
  MAX_STEPS,
  actionSet,
  arenaBase,
  arenaBytes,
  assertBase,
  bindingSetWithin,
  decodeRegime,
  decodeVerdict,
  open,
  readDataEnd,
  toSafeNumber,
} from "./adapter.ts";
import { assertAbiError, fixturePath, loadWasmBytes, state } from "./test_support.ts";

const bytes = await loadWasmBytes();

let cachedCore: Core | null = null;
const getCore = (): Core => (cachedCore ??= open(bytes));

test("D1 — i64 crosses as bigint, and the one declared conversion refuses 2**53", () => {
  const core = getCore();
  assert.equal(typeof core.version, "bigint");
  assert.equal(core.version, ABI_VERSION);
  assert.equal(toSafeNumber(9007199254740991n), 9007199254740991);
  assertAbiError(() => toSafeNumber(9007199254740992n), "E_BIGINT_PRECISION");
  // A number is refused at the write door, not silently truncated.
  assertAbiError(() => core.step(state({ l: 0 as unknown as bigint })), "E_BIGINT_REQUIRED");
  // A fraction of 999999 millionths is a bigint end to end.
  const regime = core.step(state({ l: 0n, u: 1_000_000_000n, c: 1n }));
  assert.equal(regime.tag, 1);
  assert.equal(regime.fraction, 999_999n);
});

test("D2 — the fraction comes from the module, truncating: 714285", () => {
  const core = getCore();
  const regime = core.step(state({ l: 0n, u: 1400n, c: 400n }));
  assert.equal(regime.tag, 1);
  assert.equal(regime.fraction, 714_285n);
  assert.equal(Number(regime.fraction), 714_285); // the division is not re-done in JS
});

test("D3 — the record is little-endian; a big-endian read would answer differently", () => {
  const core = getCore();
  const regime = core.step(state({ l: 1n, u: 3n, c: 2n }));
  assert.equal(regime.tag, 1);
  assert.equal(regime.fraction, 500_000n);
  // The same eight bytes, read the other way, are 2**56 — and would fail scale check (-5).
  const view = new DataView(new ArrayBuffer(8));
  view.setBigInt64(0, 1n, true);
  assert.equal(view.getBigInt64(0, false), 72057594037927936n);
  // A big-endian reader would hand the core 2**56 as `l` and be refused for scale.
  assertAbiError(
    () => core.step(state({ l: 72057594037927936n, u: 216172782113783808n, c: 2n })),
    "E_CORE",
    -5,
  );
});

test("D4 — -1 is Missing on the wire, and it is not zero", () => {
  const core = getCore();
  const missing = [(-1n), (-1n), (-1n), (-1n), (-1n), (-1n), (-1n)];
  const verdict = core.accept(state({ guard: missing }));
  assert.equal(verdict.tag, 3, "no readings is unparsable, not interior");
  const one = core.accept(state({ guard: [500_000n, -1n, -1n, -1n, -1n, -1n, -1n] }));
  assert.equal(one.tag, 3, "two empty axes are still unparsable");
  const diagnosis = core.diagnose([
    { sEpi: 500_000n, sVital: -1n, sGov: 600_000n, thetaBasin: 250_000n, absorbed: 0, reserve: 0 },
  ]);
  assert.equal(diagnosis.sVital, -1n, "an absent reading stays -1 on the way out");
  assert.notEqual(diagnosis.sVital, 0n);
  assert.equal(diagnosis.thetaBasin, 250_000n);
});

test("D5 — a tag outside 0..=5 is refused, never coerced", () => {
  assertAbiError(() => decodeRegime(6, 0n, 0), "E_UNKNOWN_TAG");
  assert.throws(() => decodeRegime(-1, 0n, 0), /E_UNKNOWN_TAG/);
  assert.throws(() => decodeRegime(5.5, 0n, 0), /E_UNKNOWN_TAG/);
});

test("D6 — after memory grows the view is rebuilt and the next call still works", () => {
  const core = getCore();
  const before = core.memoryBytes();
  const pages = core.reserve(1024);
  assert.ok(core.memoryBytes() > before, "the arena for 1024 steps needs more memory");
  assert.equal(pages, core.memoryBytes() / 65536);
  const regime = core.step(state({ l: 0n, u: 1400n, c: 400n }));
  assert.equal(regime.fraction, 714_285n, "a detached buffer would have thrown here");
});

test("D7 — the arena sits at the top of memory, above the module's image", () => {
  const core = getCore();
  const bytes1 = arenaBytes(1);
  assert.equal(core.base % 8, 0, "the base is 8-aligned");
  assert.ok(
    core.base + bytes1 <= core.memoryBytes(),
    "the whole arena fits inside the memory",
  );
  assert.ok(
    core.base >= core.memoryBytes() - bytes1 - 7,
    "the arena is the top region, not a floor-adjacent one",
  );
  // The ABI's static fold buffer is MAX_STEPS readings of 80 bytes starting at
  // align8(__data_end); the arena must begin above it, and that is arithmetic,
  // not a measured address the adapter depends on.
  const storeEnd = readDataEnd(bytes) + MAX_STEPS * 80;
  assert.ok(core.base >= storeEnd, `base ${core.base} is above the store end ${storeEnd}`);
  assert.equal(arenaBase(core.memoryBytes(), 1) <= core.base + 7, true);
  assertAbiError(() => assertBase(storeEnd, storeEnd + 8), "E_ARENA_BASE");
  assert.throws(() => assertBase(16, 1024), /below the floor/);
  assert.throws(() => arenaBytes(MAX_STEPS + 1), /outside 0\.\.=/);
});

test("D8 — negative return throws with core code; Ch. 41 boundaries answer tags", () => {
  const core = getCore();
  assert.equal(core.step(state({ l: 5n, u: 10n, c: 5n })).tag, 0);
  assert.equal(core.step(state({ l: 1n, u: 5n, c: 5n })).tag, 5);
  assert.equal(core.step(state({ l: 5n, u: 5n, c: 5n })).tag, 5);
  assertAbiError(
    () => core.step(state({ l: 0n, u: 1_000_000_000n, c: 999_999_999n })),
    "E_CORE",
    -9,
  );
  assertAbiError(() => core.step(state({ l: 10n, u: 5n, c: 5n })), "E_CORE", -2);
});

test("D9 — survival latency and channel corruption pre-empt quarantine; intact channel quarantines incomplete slot", () => {
  const core = getCore();
  const halt = core.step(state({ instrument: 1, missingSlot: 3, tts: 5n, ttrEff: 10n }));
  assert.equal(halt.tag, 4, "AlgedonicHalt pre-empts Quarantine");
  assert.equal(halt.cause, 0);
  const joint = core.step(state({ instrument: 1, missingSlot: 3, tts: 5n, ttrEff: 10n, govCorrupt: 1 }));
  assert.equal(joint.tag, 4);
  assert.equal(joint.cause, 3, "SurvivalAndGovernance co-reports both");
  const corrupt = core.step(state({ instrument: 1, missingSlot: 3, tts: 11n, ttrEff: 10n, govCorrupt: 1 }));
  assert.equal(corrupt.tag, 4, "GovernanceChannel corruption pre-empts Quarantine");
  assert.equal(corrupt.cause, 1);
  const quarantine = core.step(state({ instrument: 1, missingSlot: 3, tts: 11n, ttrEff: 10n, govCorrupt: 0 }));
  assert.equal(quarantine.tag, 3, "Intact channel quarantines incomplete instrument");
  assert.equal(quarantine.missing, 3);
  const boundaryLatency = core.step(state({ tts: 10n, ttrEff: 10n }));
  assert.equal(boundaryLatency.tag, 4, "TTS == TTR_eff halts under strict clearance");
  assert.equal(boundaryLatency.cause, 0);
});

test("D10 — the band is half-open: threshold+width is interior, one below is boundary", () => {
  const core = getCore();
  const atUpper = core.accept(
    state({ guard: [150_000n, 150_000n, 150_000n, 150_000n, 150_000n, 150_000n, 150_000n], site: 1 }),
  );
  assert.equal(atUpper.tag, 0, "fold == threshold + width is not inside the band");
  const below = core.accept(
    state({ guard: [149_999n, 149_999n, 149_999n, 149_999n, 149_999n, 149_999n, 149_999n], site: 1 }),
  );
  assert.equal(below.tag, 1);
  assert.equal(below.margin, 149_999n);
  assert.equal(below.site, 1);
});

test("D11 — the module declares no import, and instantiates against {}", () => {
  const module = new WebAssembly.Module(bytes);
  assert.deepEqual(WebAssembly.Module.imports(module), []);
  const core = open(bytes);
  const names = core.exportNames();
  for (const name of ["memory", "abi_version", "vectors_hash", "step", "accept", "accept_sentence", "diagnose"]) {
    assert.ok(names.includes(name), `missing export ${name}`);
  }
  assert.equal(names.length, 7);
  core.close();
});

test("D12 — the digest the module carries is the digest of the fixture on disk", async () => {
  const core = getCore();
  const fixture = await readFile(fixturePath);
  const expected = createHash("sha256").update(fixture).digest("hex");
  assert.equal(core.digestHex(), expected);
  assert.equal(core.digest().length, 32);
});

test("D13 — ActionSet is derived on this side and only tag 5 is None", () => {
  const table = [0, 1, 2, 3, 4, 5].map((tag) => actionSet(tag));
  assert.deepEqual(table, [0, 0, 1, 1, 1, 2]);
  assertAbiError(() => actionSet(6), "E_UNKNOWN_TAG");
});

test("D14 — an unknown payload is refused, never defaulted to the first case", () => {
  assert.equal(decodeRegime(4, 0n, 3).cause, 3);
  assert.equal(decodeRegime(4, 0n, 4).cause, 4);
  assertAbiError(() => decodeRegime(4, 0n, 5), "E_UNKNOWN_PAYLOAD");
  assert.throws(() => decodeRegime(2, 0n, 2), /E_UNKNOWN_PAYLOAD/);
  assert.throws(() => decodeRegime(3, 0n, 0), /E_UNKNOWN_PAYLOAD/);
});

test("ESC-03 wire extensions: lethal_omission, reopen_sealed, and theta_basin", () => {
  const core = getCore();
  const impasse = core.step(state({ l: 200n, u: 400n, c: 300n, reversible: 0, lethalOmission: 1 }));
  assert.equal(impasse.tag, 4);
  assert.equal(impasse.cause, 4);

  const reopened = core.accept(state({ c: 120n, r: 1000n, reopenSealed: 1 }));
  assert.equal(reopened.tag, 3);
  assert.equal(reopened.reason, 5);

  const stepReopen = core.step(state({ reopenSealed: 1 }));
  assert.equal(stepReopen.tag, 3);
  assert.equal(stepReopen.missing, 1);

  const stepClocks = core.step(state({ clocksMissing: 1 }));
  assert.equal(stepClocks.tag, 3);
  assert.equal(stepClocks.missing, 5);

  const stepUnverified = core.step(state({ l: 50n, u: 100n, c: 200n, basinUnverified: 1, lethalOmission: 1 }));
  assert.equal(stepUnverified.tag, 3);
  assert.equal(stepUnverified.missing, 7);

  const stepLethalUnderCost = core.step(state({ l: 50n, u: 100n, c: 200n, lethalOmission: 1 }));
  assert.equal(stepLethalUnderCost.tag, 4);
  assert.equal(stepLethalUnderCost.cause, 4);

  const step0Absorbed = core.diagnose([
    { sEpi: 400_000n, sVital: -1n, sGov: 600_000n, thetaBasin: -1n, absorbed: 1, reserve: 0 },
  ]);
  assert.equal(step0Absorbed.ruinStep, 0n);
  assert.equal(step0Absorbed.bindingAxis, 0);
  assert.equal(step0Absorbed.bindingMask, 0);
  assert.equal(bindingSetWithin(step0Absorbed, 100_000n), 0);

  const zeroBand = core.accept(state({ bandWidth: 0n }));
  assert.equal(zeroBand.tag, 3);
  assert.equal(zeroBand.reason, 1);

  const fold = core.diagnose([
    { sEpi: 800_000n, sVital: 900_000n, sGov: 950_000n, thetaBasin: 50_000n, absorbed: 0, reserve: 10 },
  ]);
  assert.equal(fold.bindingAxis, 1);
  assert.equal(fold.bindingMask, AXIS_MASK_EPI);
  assert.equal(fold.thetaBasin, 50_000n);
});

test("FWER bindingMask and bindingSetWithin handle exact ties, bands, absorption, and bounds", () => {
  const core = getCore();
  const tied = core.diagnose([
    { sEpi: 400_000n, sVital: 400_000n, sGov: 450_000n, thetaBasin: 500_000n, absorbed: 0, reserve: 10 },
  ]);
  assert.equal(tied.bindingAxis, 1);
  assert.equal(tied.bindingMask, AXIS_MASK_EPI | AXIS_MASK_VITAL);
  assert.equal(bindingSetWithin(tied, 0n), tied.bindingMask);
  assert.equal(bindingSetWithin(tied, 49_999n), AXIS_MASK_EPI | AXIS_MASK_VITAL);
  assert.equal(bindingSetWithin(tied, 50_000n), AXIS_MASK_EPI | AXIS_MASK_VITAL | AXIS_MASK_GOV);

  const allTied = core.diagnose([
    { sEpi: 300_000n, sVital: 300_000n, sGov: 300_000n, thetaBasin: 500_000n, absorbed: 0, reserve: 10 },
  ]);
  assert.equal(allTied.bindingMask, AXIS_MASK_EPI | AXIS_MASK_VITAL | AXIS_MASK_GOV);

  const delayedAbs = core.diagnose([
    { sEpi: 400_000n, sVital: 200_000n, sGov: 450_000n, thetaBasin: 500_000n, absorbed: 0, reserve: 20 },
    { sEpi: 400_000n, sVital: -1n, sGov: 450_000n, thetaBasin: 500_000n, absorbed: 1, reserve: 0 },
  ]);
  assert.equal(delayedAbs.bindingAxis, 1);
  assert.equal(delayedAbs.bindingMask, AXIS_MASK_EPI);
  assert.equal(bindingSetWithin(delayedAbs, 50_000n), AXIS_MASK_EPI | AXIS_MASK_GOV);
  assert.equal(bindingSetWithin(delayedAbs, MAX_ABS), AXIS_MASK_EPI | AXIS_MASK_GOV);

  const empty = core.diagnose([]);
  assert.equal(empty.bindingAxis, 0);
  assert.equal(empty.bindingMask, 0);
  assert.equal(bindingSetWithin(empty, 0n), 0);

  const govBound = core.diagnose([
    { sEpi: 700_000n, sVital: 600_000n, sGov: 300_000n, thetaBasin: 500_000n, absorbed: 0, reserve: 10 },
  ]);
  assert.equal(govBound.bindingAxis, 3);
  assert.equal(govBound.bindingMask, AXIS_MASK_GOV);

  const vitalBound = core.diagnose([
    { sEpi: 700_000n, sVital: 300_000n, sGov: 600_000n, thetaBasin: 500_000n, absorbed: 0, reserve: 10 },
  ]);
  assert.equal(vitalBound.bindingAxis, 2);
  assert.equal(vitalBound.bindingMask, AXIS_MASK_VITAL);

  assertAbiError(() => bindingSetWithin(tied, 0 as unknown as bigint), "E_BIGINT_REQUIRED");
  assertAbiError(() => bindingSetWithin(tied, -1n), "E_CORE", -5);
  assertAbiError(() => bindingSetWithin(tied, MAX_ABS + 1n), "E_CORE", -5);
  assertAbiError(() => bindingSetWithin({ ...tied, bindingAxis: 4 }, 0n), "E_UNKNOWN_TAG");
  assert.equal(bindingSetWithin({ ...tied, sEpi: -1n }, 0n), 0);
});

test("the handshake refuses another ABI version by name", () => {
  const wrongVersion = ABI_VERSION + 1n;
  assert.throws(
    () => open(bytes, wrongVersion),
    (error: unknown) =>
      error instanceof AbiError &&
      error.abiCode === "E_ABI_VERSION" &&
      error.message.includes(`module speaks ABI ${ABI_VERSION}`) &&
      error.message.includes(`speaks ${wrongVersion}`),
  );
});

function wasmUleb(n: number): number[] {
  const out: number[] = [];
  let v = n >>> 0;
  do {
    let b = v & 0x7f;
    v >>>= 7;
    if (v !== 0) b |= 0x80;
    out.push(b);
  } while (v !== 0);
  return out;
}

function wasmSection(id: number, payload: number[]): number[] {
  return [id, ...wasmUleb(payload.length), ...payload];
}

function wasmStr(s: string): number[] {
  const encoded = [...new TextEncoder().encode(s)];
  return [...wasmUleb(encoded.length), ...encoded];
}

test("readDataEnd, arena helpers, decodeRegime, and decodeVerdict reject malformed inputs", () => {
  // Unexpected EOF while reading section size
  assertAbiError(() => readDataEnd(new Uint8Array([0x00, 0x61, 0x73, 0x6d, 0x01, 0x00, 0x00, 0x00, 11])), "E_ARENA_BASE");
  // Unterminated 5-byte LEB128 (bit 7 set on byte 5)
  assertAbiError(
    () => readDataEnd(new Uint8Array([0x00, 0x61, 0x73, 0x6d, 0x01, 0x00, 0x00, 0x00, 11, 0x80, 0x80, 0x80, 0x80, 0x80])),
    "E_ARENA_BASE",
  );
  // Unsigned 5-byte LEB128 overflow
  assertAbiError(
    () => readDataEnd(new Uint8Array([0x00, 0x61, 0x73, 0x6d, 0x01, 0x00, 0x00, 0x00, 11, 0x80, 0x80, 0x80, 0x80, 0x10])),
    "E_ARENA_BASE",
  );
  // Signed 5-byte LEB128 overflow in active segment i32.const offset
  const badSlebBody = [1, 0, 0x41, 0x80, 0x80, 0x80, 0x80, 0x20, 0x0b, 1, 0xaa];
  assertAbiError(
    () => readDataEnd(new Uint8Array([0x00, 0x61, 0x73, 0x6d, 0x01, 0x00, 0x00, 0x00, ...wasmSection(11, badSlebBody)])),
    "E_ARENA_BASE",
  );
  // Memory-indexed segment (flag=2) and unknown flag (flag=3)
  assertAbiError(
    () => readDataEnd(new Uint8Array([0x00, 0x61, 0x73, 0x6d, 0x01, 0x00, 0x00, 0x00, ...wasmSection(11, [1, 2, 0])])),
    "E_ARENA_BASE",
  );
  assertAbiError(
    () => readDataEnd(new Uint8Array([0x00, 0x61, 0x73, 0x6d, 0x01, 0x00, 0x00, 0x00, ...wasmSection(11, [1, 3])])),
    "E_ARENA_BASE",
  );
  // Active segment missing 0x41 (i32.const) opcode
  assertAbiError(
    () => readDataEnd(new Uint8Array([0x00, 0x61, 0x73, 0x6d, 0x01, 0x00, 0x00, 0x00, ...wasmSection(11, [1, 0, 0x42, 0x00, 0x0b, 0])])),
    "E_ARENA_BASE",
  );
  // Data segment length exceeds section
  assertAbiError(
    () => readDataEnd(new Uint8Array([0x00, 0x61, 0x73, 0x6d, 0x01, 0x00, 0x00, 0x00, ...wasmSection(11, [1, 1, 10, 0xaa])])),
    "E_ARENA_BASE",
  );
  // Data section trailing byte mismatch
  assertAbiError(
    () => readDataEnd(new Uint8Array([0x00, 0x61, 0x73, 0x6d, 0x01, 0x00, 0x00, 0x00, ...wasmSection(11, [1, 1, 1, 0xaa, 0xff])])),
    "E_ARENA_BASE",
  );

  // Alignment and arena bounds
  assertAbiError(() => assertBase(1028, 1024), "E_ARENA_BASE");
  assertAbiError(() => arenaBytes(-1), "E_ARENA_OVERFLOW");
  assertAbiError(() => arenaBase(64, 1), "E_ARENA_OVERFLOW");

  // Regime tag 2 (InwardAction) valid decode
  const inward = decodeRegime(2, 0n, 1);
  assert.equal(inward.tag, 2);
  assert.equal(inward.constraint, 1);

  // Verdict decode valid and error paths
  const okVerdict = decodeVerdict(0, { proposition: 1, site: 1, margin: 0n, atStep: 0n, reason: 0 });
  assert.equal(okVerdict.name, "Interior");
  assertAbiError(() => decodeVerdict(4, { proposition: 1, site: 1, margin: 0n, atStep: 0n, reason: 0 }), "E_UNKNOWN_TAG");
  assertAbiError(() => decodeVerdict(-1, { proposition: 1, site: 1, margin: 0n, atStep: 0n, reason: 0 }), "E_UNKNOWN_TAG");
  assertAbiError(() => decodeVerdict(3, { proposition: 1, site: 1, margin: 0n, atStep: 0n, reason: 0 }), "E_UNKNOWN_PAYLOAD");
  assertAbiError(() => decodeVerdict(3, { proposition: 1, site: 1, margin: 0n, atStep: 0n, reason: 6 }), "E_UNKNOWN_PAYLOAD");
  assertAbiError(() => decodeVerdict(0, { proposition: 1, site: 1, margin: 0n, atStep: 0n, reason: 1 }), "E_UNKNOWN_PAYLOAD");
});

test("open(), step(), and diagnose() enforce WASM contract, memory limits, and array bounds", () => {
  // 1. Module with an import -> E_IMPORTS_PRESENT
  const withImport = new Uint8Array([
    0x00, 0x61, 0x73, 0x6d, 0x01, 0x00, 0x00, 0x00,
    ...wasmSection(1, [1, 0x60, 0, 0]),
    ...wasmSection(2, [1, ...wasmStr("env"), ...wasmStr("f"), 0x00, 0]),
  ]);
  assertAbiError(() => open(withImport), "E_IMPORTS_PRESENT");

  // 2. Module missing required exports -> E_MISSING_EXPORT
  const missingExports = new Uint8Array([0x00, 0x61, 0x73, 0x6d, 0x01, 0x00, 0x00, 0x00]);
  assertAbiError(() => open(missingExports), "E_MISSING_EXPORT");

  // 3. Module whose abi_version returns i32 (not bigint) -> E_ABI_VERSION
  // Types: (0) () -> i32; (1) (i32) -> i32; (2) (i32, i32) -> i32; (3) (i32, i32, i32) -> i32
  const buildSyntheticModule = (abiReturnsI64: boolean, maxPages: number): Uint8Array => {
    const abiRet = abiReturnsI64 ? 0x7e : 0x7f;
    const abiBody = abiReturnsI64 ? [0x42, Number(ABI_VERSION), 0x0b] : [0x41, Number(ABI_VERSION), 0x0b];
    const zeroBody = [0x41, 0x00, 0x0b];
    const types = [
      4,
      0x60, 0, 1, abiRet,
      0x60, 1, 0x7f, 1, 0x7f,
      0x60, 2, 0x7f, 0x7f, 1, 0x7f,
      0x60, 3, 0x7f, 0x7f, 0x7f, 1, 0x7f,
    ];
    const funcs = [6, 0, 1, 2, 2, 3, 3];
    const mem = [1, 0x01, ...wasmUleb(1), ...wasmUleb(maxPages)];
    const exports = [
      7,
      ...wasmStr("memory"), 0x02, 0,
      ...wasmStr("abi_version"), 0x00, 0,
      ...wasmStr("vectors_hash"), 0x00, 1,
      ...wasmStr("step"), 0x00, 2,
      ...wasmStr("accept"), 0x00, 2,
      ...wasmStr("accept_sentence"), 0x00, 3,
      ...wasmStr("diagnose"), 0x00, 4,
    ];
    const bodies = [
      6,
      ...wasmUleb(abiBody.length + 1), 0, ...abiBody,
      ...wasmUleb(zeroBody.length + 1), 0, ...zeroBody,
      ...wasmUleb(zeroBody.length + 1), 0, ...zeroBody,
      ...wasmUleb(zeroBody.length + 1), 0, ...zeroBody,
      ...wasmUleb(zeroBody.length + 1), 0, ...zeroBody,
      ...wasmUleb(zeroBody.length + 1), 0, ...zeroBody,
    ];
    return new Uint8Array([
      0x00, 0x61, 0x73, 0x6d, 0x01, 0x00, 0x00, 0x00,
      ...wasmSection(1, types),
      ...wasmSection(3, funcs),
      ...wasmSection(5, mem),
      ...wasmSection(7, exports),
      ...wasmSection(10, bodies),
    ]);
  };

  assertAbiError(() => open(buildSyntheticModule(false, 2)), "E_ABI_VERSION");

  // 4. Module with max memory = 1 page -> ensure(1) during open() hits memory.grow failure -> E_ARENA_OVERFLOW
  assertAbiError(() => open(buildSyntheticModule(true, 1)), "E_ARENA_OVERFLOW");

  // 5. Invalid guard length and diagnose > MAX_STEPS
  const core = getCore();
  assertAbiError(() => core.step(state({ guard: [0n, 1n] })), "E_CORE");
  const overMax = new Array(MAX_STEPS + 1).fill({
    sEpi: 0n,
    sVital: 0n,
    sGov: 0n,
    thetaBasin: 0n,
    absorbed: 0 as const,
    reserve: 0,
  });
  assertAbiError(() => core.diagnose(overMax), "E_ARENA_OVERFLOW");
});

test("D15 — acceptSentence enforces Pass 1 preemption across multi-step strides and empty skeleton", () => {
  const core = getCore();
  const empty = core.acceptSentence([]);
  assert.equal(empty.tag, 3);
  assert.equal(empty.reason, 1);

  const boundaryFirst = state({
    stepIndex: 0,
    site: 1,
    guard: [149_999n, 500_000n, 500_000n, 500_000n, 500_000n, 500_000n, 500_000n],
  });
  const missingSecond = state({
    stepIndex: 1,
    site: 1,
    guard: [-1n, -1n, -1n, 500_000n, 500_000n, 500_000n, 500_000n],
  });
  const preemptedLater = core.acceptSentence([boundaryFirst, missingSecond]);
  assert.equal(preemptedLater.tag, 3);
  assert.equal(preemptedLater.reason, 2);

  const missingFirst = state({
    stepIndex: 0,
    site: 1,
    guard: [-1n, -1n, -1n, 500_000n, 500_000n, 500_000n, 500_000n],
  });
  const interiorSecond = state({
    stepIndex: 1,
    site: 1,
    guard: [500_000n, 500_000n, 500_000n, 500_000n, 500_000n, 500_000n, 500_000n],
  });
  const preemptedEarlier = core.acceptSentence([missingFirst, interiorSecond]);
  assert.equal(preemptedEarlier.tag, 3);
  assert.equal(preemptedEarlier.reason, 2);
});

test("D16 — acceptSentence refuses > MAX_STEPS and surfaces negative core refusals", () => {
  const core = getCore();
  const overMaxStates = new Array(MAX_STEPS + 1).fill(state());
  assertAbiError(() => core.acceptSentence(overMaxStates), "E_ARENA_OVERFLOW");
  assertAbiError(() => core.acceptSentence([state({ site: 1, proposition: 2 })]), "E_CORE", -11);
});
