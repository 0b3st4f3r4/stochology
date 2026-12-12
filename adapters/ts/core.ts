// Pure runtime-agnostic ABI core for the Stochology WASM boundary.
//
// Zero `node:*` imports: callers pass an `AbiConfig` descriptor parsed from
// `crates/stoch-abi/abi.toml` (or supplied by the host environment).
//
// Every 64-bit value crosses this file as a `bigint`. There is exactly one declared
// conversion, `toSafeNumber`, and it refuses anything a `number` cannot hold exactly.

export interface AbiConfig {
  abi_version: number;
  e_caller_contract: number;
  state_rec_bytes: number;
  regime_out_bytes: number;
  verdict_out_bytes: number;
  step_triple_bytes: number;
  diagnosis_out_bytes: number;
  digest_bytes: number;
  arena_step_bytes: number;
  arena_header_bytes: number;
  max_steps: number;
}

export function validateAbiConfig(cfg: AbiConfig): AbiConfig {
  const keys: (keyof AbiConfig)[] = [
    "abi_version",
    "e_caller_contract",
    "state_rec_bytes",
    "regime_out_bytes",
    "verdict_out_bytes",
    "step_triple_bytes",
    "diagnosis_out_bytes",
    "digest_bytes",
    "arena_step_bytes",
    "arena_header_bytes",
    "max_steps",
  ];
  for (const key of keys) {
    if (!Number.isInteger(cfg[key])) {
      throw new Error(`abi config: invalid integer for ${key}`);
    }
  }
  const minHeader =
    cfg.state_rec_bytes +
    cfg.regime_out_bytes +
    cfg.verdict_out_bytes +
    cfg.diagnosis_out_bytes +
    cfg.digest_bytes;
  if (cfg.digest_bytes <= 0 || cfg.arena_header_bytes < minHeader || cfg.max_steps < 0) {
    throw new Error("abi config: inconsistent layout dimensions");
  }
  return cfg;
}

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

/**
 * `align8(__data_end)` of a module, from its data section.
 */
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

  const readUleb = (): number => {
    let result = 0;
    let shift = 0;
    for (let n = 0; n < 5; n += 1) {
      const byte = readByte();
      if (n === 4 && (byte & 0xf0) !== 0) {
        throw new AbiError("E_ARENA_BASE", "u32 LEB128 overflow");
      }
      result |= (byte & 0x7f) << shift;
      if ((byte & 0x80) === 0) return result >>> 0;
      shift += 7;
    }
    throw new AbiError("E_ARENA_BASE", "unterminated u32 LEB128");
  };

  const readSleb32 = (): number => {
    let result = 0;
    let shift = 0;
    for (let n = 0; n < 5; n += 1) {
      const byte = readByte();
      if (n === 4) {
        if ((byte & 0x80) !== 0) {
          throw new AbiError("E_ARENA_BASE", "unterminated s32 LEB128");
        }
        const top = byte & 0x78;
        if (top !== 0 && top !== 0x78) {
          throw new AbiError("E_ARENA_BASE", "s32 LEB128 overflow");
        }
      }
      result |= (byte & 0x7f) << shift;
      shift += 7;
      if ((byte & 0x80) === 0) {
        if (shift < 32 && (byte & 0x40) !== 0) {
          result |= ~0 << shift;
        }
        return result | 0;
      }
    }
    throw new AbiError("E_ARENA_BASE", "unterminated s32 LEB128");
  };

  while (i < bytes.length) {
    const id = readByte();
    const size = readUleb();
    const sectionEnd = i + size;
    if (sectionEnd > bytes.length) {
      throw new AbiError("E_ARENA_BASE", `wasm section ${id} truncated`);
    }
    if (id === 11) {
      const count = readUleb();
      for (let k = 0; k < count; k += 1) {
        const flag = readUleb();
        if (flag === 0) {
          const opcode = readByte();
          if (opcode !== 0x41) {
            throw new AbiError("E_ARENA_BASE", `data segment ${k} has no i32 offset`);
          }
          const offset = readSleb32();
          if (offset < 0) {
            throw new AbiError("E_ARENA_BASE", `data segment ${k} has negative offset ${offset}`);
          }
          const endOpcode = readByte();
          if (endOpcode !== 0x0b) {
            throw new AbiError("E_ARENA_BASE", `data segment ${k} offset missing end opcode`);
          }
          const length = readUleb();
          if (i + length > sectionEnd) {
            throw new AbiError("E_ARENA_BASE", `data segment ${k} length exceeds section`);
          }
          const segmentEnd = offset + length;
          if (segmentEnd > end) end = segmentEnd;
          i += length;
        } else if (flag === 1) {
          // Passive segment: not placed in linear memory at startup.
          const length = readUleb();
          if (i + length > sectionEnd) {
            throw new AbiError("E_ARENA_BASE", `passive data segment ${k} length exceeds section`);
          }
          i += length;
        } else if (flag === 2) {
          throw new AbiError("E_ARENA_BASE", `data segment ${k} is memory-indexed`);
        } else {
          throw new AbiError("E_ARENA_BASE", `data segment ${k} has unknown flag ${flag}`);
        }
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
export function arenaBytes(steps: number, cfg: AbiConfig): number {
  if (!Number.isInteger(steps) || steps < 0 || steps > cfg.max_steps) {
    throw new AbiError("E_ARENA_OVERFLOW", `${steps} steps is outside 0..=${cfg.max_steps}`);
  }
  return cfg.arena_header_bytes + steps * cfg.arena_step_bytes;
}

/** The arena at the top of memory: `memoryBytes - arenaBytes(steps, cfg)`, rounded down to 8. */
export function arenaBase(memoryBytes: number, steps: number, cfg: AbiConfig): number {
  const bytes = arenaBytes(steps, cfg);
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
  if (tag === 1) {
    return {
      tag,
      name,
      fraction: payload0,
      cause: null,
      constraint: null,
      missing: null,
    };
  }
  if (tag === 2) {
    if (payload1 < 0 || payload1 > 1) {
      throw new AbiError("E_UNKNOWN_PAYLOAD", `constraint ${payload1} is outside 0..=1`);
    }
    return { tag, name, fraction: null, cause: null, constraint: payload1, missing: null };
  }
  if (tag === 3) {
    if (payload1 < 1 || payload1 > 7) {
      throw new AbiError("E_UNKNOWN_PAYLOAD", `missing slot ${payload1} is outside 1..=7`);
    }
    return { tag, name, fraction: null, cause: null, constraint: null, missing: payload1 };
  }
  if (tag === 4) {
    if (payload1 < 0 || payload1 > 4) {
      throw new AbiError("E_UNKNOWN_PAYLOAD", `halt cause ${payload1} is outside 0..=4`);
    }
    return { tag, name, fraction: null, cause: payload1, constraint: null, missing: null };
  }
  return { tag, name, fraction: null, cause: null, constraint: null, missing: null };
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
  return {
    tag,
    name: VERDICT_NAMES[tag],
    proposition: out.proposition,
    site: out.site,
    margin: out.margin,
    atStep: out.atStep,
    reason: out.reason,
  };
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
  "diagnose",
] as const;

/** Open the module, handshake the version, and pin the arena base. */
export function open(
  bytes: Uint8Array,
  cfg: AbiConfig,
  expectedVersion: bigint = BigInt(cfg.abi_version),
): Core {
  validateAbiConfig(cfg);
  const regimeOutAt = cfg.state_rec_bytes;
  const verdictOutAt = regimeOutAt + cfg.regime_out_bytes;
  const diagnosisAt = verdictOutAt + cfg.verdict_out_bytes;
  const digestAt = diagnosisAt + cfg.diagnosis_out_bytes;
  const triplesAt = cfg.arena_header_bytes;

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
    const neededBytes = arenaBytes(steps, cfg);
    const need = floor + neededBytes;
    const memoryBytes = live.memory.buffer.byteLength;
    if (need > memoryBytes) {
      const pages = Math.ceil((need - memoryBytes) / 65536);
      try {
        const prev = live.memory.grow(pages);
        if (prev < 0) {
          throw new AbiError("E_ARENA_OVERFLOW", `memory.grow(${pages}) failed`);
        }
      } catch (err) {
        if (err instanceof AbiError) throw err;
        throw new AbiError(
          "E_ARENA_OVERFLOW",
          `memory.grow(${pages}) failed: ${err instanceof Error ? err.message : String(err)}`,
        );
      }
    }
    refresh();
    base = assertBase(arenaBase(live.memory.buffer.byteLength, steps, cfg), floor);
    return base;
  };

  const write = (state: StateRecord): number => {
    const offset = ensure(1);
    view.setInt32(offset + 0, i32(state.instrument, "instrument"), true);
    view.setInt32(offset + 4, i32(state.missingSlot, "missing_slot"), true);
    view.setBigInt64(offset + 8, i64(state.l, "l"), true);
    view.setBigInt64(offset + 16, i64(state.u, "u"), true);
    view.setBigInt64(offset + 24, i64(state.c, "c"), true);
    view.setBigInt64(offset + 32, i64(state.b, "b"), true);
    view.setBigInt64(offset + 40, i64(state.r, "r"), true);
    view.setBigInt64(offset + 48, i64(state.tts, "tts"), true);
    view.setBigInt64(offset + 56, i64(state.ttrEff, "ttr_eff"), true);
    view.setBigInt64(offset + 64, i64(state.nEff, "n_eff"), true);
    view.setBigInt64(offset + 72, i64(state.defect, "defect"), true);
    view.setInt32(offset + 80, i32(state.reversible, "reversible"), true);
    view.setInt32(offset + 84, i32(state.govCorrupt, "gov_corrupt"), true);
    view.setInt32(offset + 88, i32(state.vitalFloor, "vital_floor"), true);
    view.setInt32(offset + 92, i32(state.govFloor, "gov_floor"), true);
    view.setInt32(offset + 96, i32(state.tape, "tape"), true);
    view.setInt32(offset + 100, i32(state.site, "site"), true);
    view.setBigInt64(offset + 104, i64(state.acceptThreshold, "accept_threshold"), true);
    view.setBigInt64(offset + 112, i64(state.bandWidth, "band_width"), true);
    if (state.guard.length !== 7) {
      throw new AbiError("E_CORE", `guard has ${state.guard.length} readings, not 7`);
    }
    for (let k = 0; k < 7; k += 1) {
      view.setBigInt64(offset + 120 + k * 8, i64(state.guard[k], `guard[${k}]`), true);
    }
    view.setBigInt64(offset + 176, i64(state.budget, "budget"), true);
    view.setBigInt64(offset + 184, i64(state.elapsed, "elapsed"), true);
    view.setInt32(offset + 192, i32(state.proposition, "proposition"), true);
    view.setInt32(offset + 196, i32(state.stepIndex, "step_index"), true);
    view.setInt32(offset + 200, i32(state.lethalOmission, "lethal_omission"), true);
    view.setInt32(offset + 204, i32(state.reopenSealed, "reopen_sealed"), true);
    view.setInt32(offset + 208, i32(state.clocksMissing ?? 0, "clocks_missing"), true);
    view.setInt32(offset + 212, 0, true);
    for (let k = 216; k < cfg.state_rec_bytes; k += 8) {
      view.setBigInt64(offset + k, 0n, true);
    }
    return offset;
  };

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
      const at = ensure(1) + digestAt;
      const status = live.vectors_hash(at);
      if (status !== 0) core(status, "vectors_hash");
      const current = refresh();
      return new Uint8Array(current.buffer, at, cfg.digest_bytes).slice();
    },
    digestHex(): string {
      return [...api.digest()].map((b) => b.toString(16).padStart(2, "0")).join("");
    },
    step(state: StateRecord): Regime {
      assertOpen();
      const at = write(state);
      const out = at + regimeOutAt;
      const tag = live.step(at, out);
      if (tag < 0) core(tag, "step");
      refresh();
      return decodeRegime(tag, view.getBigInt64(out, true), view.getInt32(out + 8, true));
    },
    accept(state: StateRecord): Verdict {
      assertOpen();
      const at = write(state);
      const out = at + verdictOutAt;
      const tag = live.accept(at, out);
      if (tag < 0) core(tag, "accept");
      refresh();
      return decodeVerdict(tag, {
        proposition: view.getInt32(out, true),
        site: view.getInt32(out + 4, true),
        margin: view.getBigInt64(out + 8, true),
        atStep: view.getBigInt64(out + 16, true),
        reason: view.getInt32(out + 24, true),
      });
    },
    diagnose(triples: StepTriple[]): DiagnosisOut {
      assertOpen();
      if (triples.length > cfg.max_steps) {
        throw new AbiError("E_ARENA_OVERFLOW", `${triples.length} steps exceeds ${cfg.max_steps}`);
      }
      const at = ensure(triples.length);
      const out = at + diagnosisAt;
      const stride = at + triplesAt;
      triples.forEach((triple, index) => {
        const offset = stride + index * cfg.step_triple_bytes;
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
      return {
        bindingAxis: view.getInt32(out, true),
        absorbed: view.getInt32(out + 4, true),
        sEpi: view.getBigInt64(out + 8, true),
        sVital: view.getBigInt64(out + 16, true),
        sGov: view.getBigInt64(out + 24, true),
        ruinStep: view.getBigInt64(out + 32, true),
        terminalReserve: view.getBigInt64(out + 40, true),
        thetaBasin: view.getBigInt64(out + 48, true),
      };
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
