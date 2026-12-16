// Node.js TypeScript duplex adapter for the Stochology WASM ABI (`crates/stoch-abi`).
//
// Reads `crates/stoch-abi/abi.toml` on import. Every 64-bit value crosses this
// boundary as a `bigint`; `toSafeNumber` is the sole declared narrowing helper.

import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";

const ABI_KEYS = [
  "abi_version", "e_caller_contract", "state_rec_bytes", "regime_out_bytes",
  "verdict_out_bytes", "step_triple_bytes", "diagnosis_out_bytes",
  "digest_bytes", "arena_step_bytes", "arena_header_bytes", "max_steps",
] as const;

function loadAbiConfig(): Record<(typeof ABI_KEYS)[number], number> {
  const path =
    process.env.STOCH_ABI_PATH ||
    fileURLToPath(new URL("../../crates/stoch-abi/abi.toml", import.meta.url));
  const out: Record<string, number> = {};
  let inAbi = false;
  for (const raw of readFileSync(path, "utf8").split(/\r?\n/)) {
    const line = raw.replace(/#.*$/, "").trim();
    if (!line) continue;
    if (line.startsWith("[") && line.endsWith("]")) {
      inAbi = line.slice(1, -1).trim() === "abi";
      continue;
    }
    if (!inAbi) continue;
    const eq = line.indexOf("=");
    if (eq < 0) continue;
    const key = line.slice(0, eq).trim();
    const val = Number(line.slice(eq + 1).trim().replace(/_/g, ""));
    if (!Number.isInteger(val)) throw new Error(`abi.toml: invalid integer for ${key}`);
    out[key] = val;
  }
  for (const key of ABI_KEYS) {
    if (out[key] === undefined) throw new Error(`abi.toml: missing required key [abi].${key}`);
  }
  const minHeader =
    out.state_rec_bytes +
    out.regime_out_bytes +
    out.verdict_out_bytes +
    out.diagnosis_out_bytes +
    out.digest_bytes;
  if (out.digest_bytes <= 0 || out.arena_header_bytes < minHeader || out.max_steps < 0) {
    throw new Error("abi config: inconsistent layout dimensions");
  }
  return out as Record<(typeof ABI_KEYS)[number], number>;
}

const cfg = loadAbiConfig();
export const ABI_VERSION: bigint = BigInt(cfg.abi_version);
export const STATE_REC_BYTES = cfg.state_rec_bytes;
export const REGIME_OUT_BYTES = cfg.regime_out_bytes;
export const VERDICT_OUT_BYTES = cfg.verdict_out_bytes;
export const STEP_TRIPLE_BYTES = cfg.step_triple_bytes;
export const DIAGNOSIS_OUT_BYTES = cfg.diagnosis_out_bytes;
export const DIGEST_BYTES = cfg.digest_bytes;
export const ARENA_STEP_BYTES = cfg.arena_step_bytes;
export const ARENA_HEADER_BYTES = cfg.arena_header_bytes;
export const MAX_STEPS = cfg.max_steps;

/** Named refusals of the adapter. A code, not a stack trace, is what a caller tests. */
export type AbiCode =
  | "E_ABI_VERSION"
  | "E_IMPORTS_PRESENT"
  | "E_MISSING_EXPORT"
  | "E_ARENA_BASE"
  | "E_ARENA_OVERFLOW"
  | "E_BIGINT_REQUIRED"
  | "E_BIGINT_PRECISION"
  | "E_INT32_RANGE"
  | "E_CLOSED"
  | "E_UNKNOWN_TAG"
  | "E_UNKNOWN_PAYLOAD"
  | "E_CORE";

export class AbiError extends Error {
  readonly abiCode: AbiCode;
  /** The core's numeric code when `abiCode` is `E_CORE`, otherwise `null`. */
  readonly coreCode: number | null;

  constructor(abiCode: AbiCode, message: string, coreCode: number | null = null) {
    super(`${abiCode}: ${message}`);
    this.name = "AbiError";
    this.abiCode = abiCode;
    this.coreCode = coreCode;
  }
}

// ---------------------------------------------------------------------------
// 64-bit strictness (D1) and 32-bit wire integer bounds.
// ---------------------------------------------------------------------------

const I64_MIN = -(1n << 63n);
const I64_MAX = (1n << 63n) - 1n;
const I32_MIN = -2147483648;
const I32_MAX = 2147483647;
export const MAX_ABS = 1_000_000_000n;
export const AXIS_MASK_EPI = 1;
export const AXIS_MASK_VITAL = 2;
export const AXIS_MASK_GOV = 4;

/** The declared `bigint` → `number` conversion, and its whole domain. */
export function toSafeNumber(value: bigint): number {
  const limit = 9007199254740991n; // Number.MAX_SAFE_INTEGER
  if (value > limit || value < -limit) {
    throw new AbiError(
      "E_BIGINT_PRECISION",
      `${value} does not fit a number exactly; keep it a bigint`,
    );
  }
  return Number(value);
}

function i64(value: bigint | number, field: string): bigint {
  if (typeof value !== "bigint") {
    throw new AbiError(
      "E_BIGINT_REQUIRED",
      `${field} must be a bigint; a number cannot carry an i64 exactly`,
    );
  }
  if (value < I64_MIN || value > I64_MAX) {
    throw new AbiError(
      "E_BIGINT_PRECISION",
      `${field} value ${value} is outside signed i64 bounds`,
    );
  }
  return value;
}

function i32(value: number, field: string): number {
  if (!Number.isInteger(value) || value < I32_MIN || value > I32_MAX) {
    throw new AbiError(
      "E_INT32_RANGE",
      `${field} must be a signed 32-bit integer, got ${String(value)}`,
    );
  }
  return value;
}

// ---------------------------------------------------------------------------
// The arena (D7).
// ---------------------------------------------------------------------------

/** `align8(__data_end)` of a module, from its data section. */
export function readDataEnd(bytes: Uint8Array): number {
  if (bytes.length < 8) {
    throw new AbiError("E_ARENA_BASE", "wasm binary shorter than 8-byte header");
  }
  let i = 8;
  let end = 0;

  const readByte = (): number => {
    if (i >= bytes.length) {
      throw new AbiError("E_ARENA_BASE", "unexpected end of wasm binary");
    }
    return bytes[i++];
  };

  const readLeb = (signed = false): number => {
    let result = 0;
    for (let n = 0, shift = 0; n < 5; n += 1, shift += 7) {
      const byte = readByte();
      if (n === 4) {
        if ((byte & 0x80) !== 0) throw new AbiError("E_ARENA_BASE", "unterminated LEB128");
        const over = signed ? (byte & 0x78) !== 0 && (byte & 0x78) !== 0x78 : (byte & 0xf0) !== 0;
        if (over) throw new AbiError("E_ARENA_BASE", "LEB128 overflow");
      }
      result |= (byte & 0x7f) << shift;
      if ((byte & 0x80) === 0) {
        if (signed && shift + 7 < 32 && (byte & 0x40) !== 0) result |= ~0 << (shift + 7);
        return signed ? result | 0 : result >>> 0;
      }
    }
    throw new AbiError("E_ARENA_BASE", "unterminated LEB128");
  };

  while (i < bytes.length) {
    const id = readByte();
    const size = readLeb();
    const sectionEnd = i + size;
    if (sectionEnd > bytes.length) {
      throw new AbiError("E_ARENA_BASE", `wasm section ${id} truncated`);
    }
    if (id === 11) {
      const count = readLeb();
      for (let k = 0; k < count; k += 1) {
        const flag = readLeb();
        if (flag === 2) throw new AbiError("E_ARENA_BASE", `data segment ${k} is memory-indexed`);
        if (flag > 2) throw new AbiError("E_ARENA_BASE", `data segment ${k} has unknown flag ${flag}`);
        let offset = -1;
        if (flag === 0) {
          if (readByte() !== 0x41) {
            throw new AbiError("E_ARENA_BASE", `data segment ${k} has no i32 offset`);
          }
          offset = readLeb(true);
          if (offset < 0) {
            throw new AbiError("E_ARENA_BASE", `data segment ${k} has negative offset ${offset}`);
          }
          if (readByte() !== 0x0b) {
            throw new AbiError("E_ARENA_BASE", `data segment ${k} offset missing end opcode`);
          }
        }
        const length = readLeb();
        if (i + length > sectionEnd) {
          throw new AbiError("E_ARENA_BASE", `data segment ${k} length exceeds section`);
        }
        if (flag === 0 && offset + length > end) end = offset + length;
        i += length;
      }
      if (i !== sectionEnd) {
        throw new AbiError("E_ARENA_BASE", "data section size mismatch");
      }
    }
    i = sectionEnd;
  }
  return (end + 7) & ~7;
}

/** Refuse a base below `floor` (D7) or unaligned. */
export function assertBase(base: number, floor: number): number {
  if (base < floor) {
    throw new AbiError("E_ARENA_BASE", `base ${base} is below the floor ${floor}`);
  }
  if (base % 8 !== 0) {
    throw new AbiError("E_ARENA_BASE", `base ${base} is not 8-aligned`);
  }
  return base;
}

/** The bytes one arena occupies: the fixed header plus one stride per record. */
export function arenaBytes(steps: number): number {
  if (!Number.isInteger(steps) || steps < 0 || steps > MAX_STEPS) {
    throw new AbiError("E_ARENA_OVERFLOW", `${steps} steps is outside 0..=${MAX_STEPS}`);
  }
  return ARENA_HEADER_BYTES + steps * ARENA_STEP_BYTES;
}

/** The arena at the top of memory: `memoryBytes - arenaBytes(steps)`, rounded down to 8. */
export function arenaBase(memoryBytes: number, steps: number): number {
  const bytes = arenaBytes(steps);
  const base = memoryBytes - bytes - ((memoryBytes - bytes) % 8);
  if (base <= 0) {
    throw new AbiError(
      "E_ARENA_OVERFLOW",
      `an arena of ${bytes} bytes does not fit in ${memoryBytes} bytes`,
    );
  }
  return base;
}

// ---------------------------------------------------------------------------
// Wire record types & decoders.
// ---------------------------------------------------------------------------

export interface StateRecord {
  instrument: number;
  missingSlot: number;
  l: bigint;
  u: bigint;
  c: bigint;
  b: bigint;
  r: bigint;
  tts: bigint;
  ttrEff: bigint;
  nEff: bigint;
  defect: bigint;
  reversible: 0 | 1;
  govCorrupt: 0 | 1;
  vitalFloor: 0 | 1;
  govFloor: 0 | 1;
  tape: 0 | 1;
  site: number;
  acceptThreshold: bigint;
  bandWidth: bigint;
  guard: bigint[];
  budget: bigint;
  elapsed: bigint;
  proposition: number;
  stepIndex: number;
  lethalOmission: 0 | 1;
  reopenSealed: 0 | 1;
  clocksMissing?: 0 | 1;
  basinUnverified?: 0 | 1;
}

export interface StepTriple {
  sEpi: bigint;
  sVital: bigint;
  sGov: bigint;
  thetaBasin: bigint;
  absorbed: 0 | 1;
  reserve: number;
}

export interface Regime {
  tag: number;
  name: string;
  fraction: bigint | null;
  cause: number | null;
  constraint: number | null;
  missing: number | null;
}

export interface Verdict {
  tag: number;
  name: string;
  proposition: number;
  site: number;
  margin: bigint;
  atStep: bigint;
  reason: number;
}

export interface DiagnosisOut {
  bindingAxis: number;
  bindingMask: number;
  absorbed: number;
  sEpi: bigint;
  sVital: bigint;
  sGov: bigint;
  ruinStep: bigint;
  terminalReserve: bigint;
  thetaBasin: bigint;
}

export interface VerdictOutWire {
  proposition: number;
  site: number;
  margin: bigint;
  atStep: bigint;
  reason: number;
}

const REGIME_NAMES = [
  "BufferedAction",
  "ReversibleFractionalProbe",
  "InwardAction",
  "Quarantine",
  "AlgedonicHalt",
  "NoAction",
] as const;

const VERDICT_NAMES = ["Interior", "Boundary", "Collapse", "Unparsable"] as const;

/** The five-site-to-axis derivation is the module's; here only the table of §8.2 D13. */
export function actionSet(tag: number): 0 | 1 | 2 {
  if (!Number.isInteger(tag) || tag < 0 || tag > 5) {
    throw new AbiError("E_UNKNOWN_TAG", `regime tag ${tag} is outside 0..=5`);
  }
  if (tag === 5) return 2; // ActionSet::None
  if (tag === 2 || tag === 3 || tag === 4) return 1; // InwardOnly
  return 0; // External
}

/** Decode a regime out of the tag and its payload, or refuse (D5, D14). */
export function decodeRegime(tag: number, payload0: bigint, payload1: number): Regime {
  if (!Number.isInteger(tag) || tag < 0 || tag > 5) {
    throw new AbiError("E_UNKNOWN_TAG", `regime tag ${tag} is outside 0..=5`);
  }
  const name = REGIME_NAMES[tag];
  const base: Regime = { tag, name, fraction: null, cause: null, constraint: null, missing: null };
  if (tag === 1) {
    return {
      ...base,
      fraction: payload0,
    };
  }
  if (tag === 2) {
    if (payload1 < 0 || payload1 > 1) {
      throw new AbiError("E_UNKNOWN_PAYLOAD", `constraint ${payload1} is outside 0..=1`);
    }
    return { ...base, constraint: payload1 };
  }
  if (tag === 3) {
    if (payload1 < 1 || payload1 > 7) {
      throw new AbiError("E_UNKNOWN_PAYLOAD", `missing slot ${payload1} is outside 1..=7`);
    }
    return { ...base, missing: payload1 };
  }
  if (tag === 4) {
    if (payload1 < 0 || payload1 > 4) {
      throw new AbiError("E_UNKNOWN_PAYLOAD", `halt cause ${payload1} is outside 0..=4`);
    }
    return { ...base, cause: payload1 };
  }
  return base;
}

/** Bitmask of active axes (`1=epi, 2=vital, 4=gov`) within `fwerBand` of the minimum. */
export function bindingSetWithin(d: DiagnosisOut, fwerBand: bigint): number {
  i64(fwerBand, "fwer_band");
  if (fwerBand < 0n || fwerBand > MAX_ABS) {
    throw new AbiError("E_CORE", `fwerBand ${fwerBand} is outside 0..=${MAX_ABS}`, -5);
  }
  if (d.bindingAxis === 0 || d.ruinStep === 0n) {
    return 0;
  }
  let mMin: bigint;
  if (d.bindingAxis === 1) {
    mMin = d.sEpi;
  } else if (d.bindingAxis === 2) {
    mMin = d.sVital;
  } else if (d.bindingAxis === 3) {
    mMin = d.sGov;
  } else {
    throw new AbiError("E_UNKNOWN_TAG", `bindingAxis ${d.bindingAxis} is outside 0..=3`);
  }
  if (mMin < 0n) {
    return 0;
  }
  const threshold = mMin + fwerBand;
  let mask = 0;
  if (d.sEpi >= 0n && d.sEpi <= threshold) mask |= AXIS_MASK_EPI;
  if (d.absorbed === 0 && d.sVital >= 0n && d.sVital <= threshold) mask |= AXIS_MASK_VITAL;
  if (d.sGov >= 0n && d.sGov <= threshold) mask |= AXIS_MASK_GOV;
  return mask;
}

/** Decode a verdict out of the tag and its payload. */
export function decodeVerdict(tag: number, out: VerdictOutWire): Verdict {
  if (!Number.isInteger(tag) || tag < 0 || tag > 3) {
    throw new AbiError("E_UNKNOWN_TAG", `verdict tag ${tag} is outside 0..=3`);
  }
  if (tag === 3) {
    if (out.reason < 1 || out.reason > 5) {
      throw new AbiError("E_UNKNOWN_PAYLOAD", `unparsable reason ${out.reason} is outside 1..=5`);
    }
  } else if (out.reason !== 0) {
    throw new AbiError(
      "E_UNKNOWN_PAYLOAD",
      `non-unparsable verdict ${tag} carried reason ${out.reason}`,
    );
  }
  return { tag, name: VERDICT_NAMES[tag], ...out };
}

// ---------------------------------------------------------------------------
// The live module.
// ---------------------------------------------------------------------------

type Exports = {
  memory: WebAssembly.Memory;
  abi_version: () => bigint;
  vectors_hash: (out: number) => number;
  step: (rec: number, out: number) => number;
  accept: (rec: number, out: number) => number;
  accept_sentence: (recs: number, len: number, out: number) => number;
  diagnose: (triples: number, len: number, out: number) => number;
};

export interface Core {
  readonly version: bigint;
  /** The module's own `align8(__data_end)`, reported for diagnostics only. */
  readonly dataEnd: number;
  /** The base of the last arena placed; the arena moves with the memory. */
  readonly base: number;
  digest(): Uint8Array;
  digestHex(): string;
  step(state: StateRecord): Regime;
  accept(state: StateRecord): Verdict;
  acceptSentence(states: readonly StateRecord[]): Verdict;
  diagnose(triples: StepTriple[]): DiagnosisOut;
  /** Grows the module's memory so `steps` strides fit, and returns the new page count. */
  reserve(steps: number): number;
  memoryBytes(): number;
  exportNames(): string[];
  close(): void;
}

const REQUIRED_EXPORTS = [
  "memory",
  "abi_version",
  "vectors_hash",
  "step",
  "accept",
  "accept_sentence",
  "diagnose",
] as const;

const REGIME_OUT_AT = STATE_REC_BYTES;
const VERDICT_OUT_AT = REGIME_OUT_AT + REGIME_OUT_BYTES;
const DIAGNOSIS_AT = VERDICT_OUT_AT + VERDICT_OUT_BYTES;
const DIGEST_AT = DIAGNOSIS_AT + DIAGNOSIS_OUT_BYTES;

const STATE_FIELDS: readonly [number, 0 | 1, Exclude<keyof StateRecord, "guard">, string][] = [
  [0, 0, "instrument", "instrument"], [4, 0, "missingSlot", "missing_slot"],
  [8, 1, "l", "l"], [16, 1, "u", "u"], [24, 1, "c", "c"], [32, 1, "b", "b"], [40, 1, "r", "r"],
  [48, 1, "tts", "tts"], [56, 1, "ttrEff", "ttr_eff"], [64, 1, "nEff", "n_eff"], [72, 1, "defect", "defect"],
  [80, 0, "reversible", "reversible"], [84, 0, "govCorrupt", "gov_corrupt"],
  [88, 0, "vitalFloor", "vital_floor"], [92, 0, "govFloor", "gov_floor"],
  [96, 0, "tape", "tape"], [100, 0, "site", "site"],
  [104, 1, "acceptThreshold", "accept_threshold"], [112, 1, "bandWidth", "band_width"],
  [176, 1, "budget", "budget"], [184, 1, "elapsed", "elapsed"],
  [192, 0, "proposition", "proposition"], [196, 0, "stepIndex", "step_index"],
  [200, 0, "lethalOmission", "lethal_omission"], [204, 0, "reopenSealed", "reopen_sealed"],
  [208, 0, "clocksMissing", "clocks_missing"],
  [212, 0, "basinUnverified", "basin_unverified"],
];

/** Open the module, handshake the version, and pin the arena base. */
export function open(
  bytes: Uint8Array,
  expectedVersion: bigint = ABI_VERSION,
): Core {

  const module = new WebAssembly.Module(bytes);
  const imports = WebAssembly.Module.imports(module);
  if (imports.length !== 0) {
    throw new AbiError(
      "E_IMPORTS_PRESENT",
      `the module declares ${imports.length} import(s): ${imports.map((imp) => imp.name).join(", ")}`,
    );
  }
  const instance = new WebAssembly.Instance(module, {});
  const exports = instance.exports as unknown as Partial<Exports>;
  for (const name of REQUIRED_EXPORTS) {
    if (exports[name] === undefined) {
      throw new AbiError("E_MISSING_EXPORT", `the module does not export ${name}`);
    }
  }
  const live = exports as Exports;

  const version = live.abi_version();
  if (typeof version !== "bigint") {
    throw new AbiError(
      "E_ABI_VERSION",
      `abi_version must be an i64 and therefore a bigint, got ${typeof version}`,
    );
  }
  if (version !== expectedVersion) {
    throw new AbiError(
      "E_ABI_VERSION",
      `module speaks ABI ${version}, this adapter speaks ${expectedVersion}`,
    );
  }

  const dataEnd = readDataEnd(bytes);
  let view = new DataView(live.memory.buffer);
  const floor = live.memory.buffer.byteLength;
  let base = 0;
  let closed = false;

  const assertOpen = (): void => {
    if (closed) {
      throw new AbiError("E_CLOSED", "core instance has been closed");
    }
  };

  const refresh = (): DataView => {
    // D6: a grown memory detaches the old ArrayBuffer; the view must be rebuilt.
    if (live.memory.buffer !== view.buffer) {
      view = new DataView(live.memory.buffer);
    }
    return view;
  };

  const ensure = (steps: number): number => {
    const neededBytes = arenaBytes(steps);
    const need = floor + neededBytes;
    const memoryBytes = live.memory.buffer.byteLength;
    if (need > memoryBytes) {
      const pages = Math.ceil((need - memoryBytes) / 65536);
      try {
        live.memory.grow(pages);
      } catch (err) {
        throw new AbiError(
          "E_ARENA_OVERFLOW",
          `memory.grow(${pages}) failed: ${err instanceof Error ? err.message : String(err)}`,
        );
      }
    }
    refresh();
    base = assertBase(arenaBase(live.memory.buffer.byteLength, steps), floor);
    return base;
  };

  const writeStateAt = (offset: number, state: StateRecord): void => {
    for (const [at, is64, key, wire] of STATE_FIELDS) {
      const val = state[key] ?? 0;
      if (is64) view.setBigInt64(offset + at, i64(val, wire), true);
      else view.setInt32(offset + at, i32(val as number, wire), true);
    }
    if (state.guard.length !== 7) {
      throw new AbiError("E_CORE", `guard has ${state.guard.length} readings, not 7`);
    }
    for (let k = 0; k < 7; k += 1) {
      view.setBigInt64(offset + 120 + k * 8, i64(state.guard[k], `guard[${k}]`), true);
    }
    new Uint8Array(view.buffer, offset + 216, STATE_REC_BYTES - 216).fill(0);
  };

  const write = (state: StateRecord): number => {
    const offset = ensure(1);
    writeStateAt(offset, state);
    return offset;
  };

  const readVerdictAt = (tag: number, out: number): Verdict =>
    decodeVerdict(tag, {
      proposition: view.getInt32(out, true),
      site: view.getInt32(out + 4, true),
      margin: view.getBigInt64(out + 8, true),
      atStep: view.getBigInt64(out + 16, true),
      reason: view.getInt32(out + 24, true),
    });

  ensure(1);

  const core = (code: number, what: string): never => {
    throw new AbiError("E_CORE", `${what} refused with core code ${code}`, code);
  };

  const api: Core = {
    version,
    dataEnd,
    get base() {
      return base;
    },
    digest(): Uint8Array {
      assertOpen();
      const at = ensure(1) + DIGEST_AT;
      const status = live.vectors_hash(at);
      if (status !== 0) core(status, "vectors_hash");
      const current = refresh();
      return new Uint8Array(current.buffer, at, DIGEST_BYTES).slice();
    },
    digestHex(): string {
      return [...api.digest()].map((b) => b.toString(16).padStart(2, "0")).join("");
    },
    step(state: StateRecord): Regime {
      assertOpen();
      const at = write(state);
      const out = at + REGIME_OUT_AT;
      const tag = live.step(at, out);
      if (tag < 0) core(tag, "step");
      refresh();
      return decodeRegime(tag, view.getBigInt64(out, true), view.getInt32(out + 8, true));
    },
    accept(state: StateRecord): Verdict {
      assertOpen();
      const at = write(state);
      const out = at + VERDICT_OUT_AT;
      const tag = live.accept(at, out);
      if (tag < 0) core(tag, "accept");
      refresh();
      return readVerdictAt(tag, out);
    },
    acceptSentence(states: readonly StateRecord[]): Verdict {
      assertOpen();
      if (states.length > MAX_STEPS) {
        throw new AbiError("E_ARENA_OVERFLOW", `${states.length} steps exceeds ${MAX_STEPS}`);
      }
      const at = ensure(states.length);
      const out = at + VERDICT_OUT_AT;
      const stride = at + ARENA_HEADER_BYTES;
      for (let i = 0; i < states.length; i += 1) {
        writeStateAt(stride + i * STATE_REC_BYTES, states[i]);
      }
      const tag = live.accept_sentence(stride, states.length, out);
      if (tag < 0) core(tag, "accept_sentence");
      refresh();
      return readVerdictAt(tag, out);
    },
    diagnose(triples: StepTriple[]): DiagnosisOut {
      assertOpen();
      if (triples.length > MAX_STEPS) {
        throw new AbiError("E_ARENA_OVERFLOW", `${triples.length} steps exceeds ${MAX_STEPS}`);
      }
      const at = ensure(triples.length);
      const out = at + DIAGNOSIS_AT;
      const stride = at + ARENA_HEADER_BYTES;
      triples.forEach((triple, index) => {
        const offset = stride + index * STEP_TRIPLE_BYTES;
        view.setBigInt64(offset + 0, i64(triple.sEpi, "s_epi"), true);
        view.setBigInt64(offset + 8, i64(triple.sVital, "s_vital"), true);
        view.setBigInt64(offset + 16, i64(triple.sGov, "s_gov"), true);
        view.setBigInt64(offset + 24, i64(triple.thetaBasin, "theta_basin"), true);
        view.setInt32(offset + 32, i32(triple.absorbed, "absorbed"), true);
        view.setInt32(offset + 36, i32(triple.reserve, "reserve"), true);
      });
      const status = live.diagnose(stride, triples.length, out);
      if (status !== 0) core(status, "diagnose");
      refresh();
      const result: DiagnosisOut = {
        bindingAxis: view.getInt32(out, true),
        bindingMask: 0,
        absorbed: view.getInt32(out + 4, true),
        sEpi: view.getBigInt64(out + 8, true),
        sVital: view.getBigInt64(out + 16, true),
        sGov: view.getBigInt64(out + 24, true),
        ruinStep: view.getBigInt64(out + 32, true),
        terminalReserve: view.getBigInt64(out + 40, true),
        thetaBasin: view.getBigInt64(out + 48, true),
      };
      result.bindingMask = bindingSetWithin(result, 0n);
      return result;
    },
    reserve(steps: number): number {
      assertOpen();
      ensure(steps);
      return live.memory.buffer.byteLength / 65536;
    },
    memoryBytes(): number {
      assertOpen();
      return live.memory.buffer.byteLength;
    },
    exportNames(): string[] {
      assertOpen();
      return WebAssembly.Module.exports(module).map((entry) => entry.name);
    },
    close(): void {
      closed = true;
      base = 0;
    },
  };
  return api;
}
