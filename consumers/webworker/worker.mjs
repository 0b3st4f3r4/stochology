// Isolated Node.js `worker_threads` / WebWorker-style ABI v3 reference consumer
// for `crates/stoch-abi` (`stoch_abi.wasm`).
//
// `stoch_abi.wasm` is instantiated strictly inside the worker thread
// (`!isMainThread`). Only structured-clone messages cross the boundary; linear
// memory (`WebAssembly.Memory` / `ArrayBuffer`) is never exposed outside the worker.

import { readFileSync } from "node:fs";
import { fileURLToPath, pathToFileURL } from "node:url";
import { types } from "node:util";
import { Worker, isMainThread, parentPort } from "node:worker_threads";

const ABI_KEYS = [
  "abi_version",
  "e_caller_contract",
  "state_rec_bytes",
  "regime_out_bytes",
  "verdict_out_bytes",
  "step_triple_bytes",
  "diagnosis_out_bytes",
  "bilateral_coupling_bytes",
  "bilateral_out_bytes",
  "digest_bytes",
  "arena_step_bytes",
  "arena_header_bytes",
  "max_steps",
];

function loadAbiConfig() {
  const path =
    process.env.STOCH_ABI_PATH ||
    fileURLToPath(new URL("../../crates/stoch-abi/abi.toml", import.meta.url));
  const out = {};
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
  const bilateralTotal =
    2 * out.state_rec_bytes + out.bilateral_coupling_bytes + out.bilateral_out_bytes;
  if (
    out.digest_bytes <= 0 ||
    out.bilateral_coupling_bytes <= 0 ||
    out.bilateral_out_bytes <= 0 ||
    out.arena_header_bytes < minHeader ||
    out.arena_header_bytes + out.arena_step_bytes < bilateralTotal ||
    out.max_steps < 0
  ) {
    throw new Error("abi config: inconsistent layout dimensions");
  }
  return out;
}

const cfg = loadAbiConfig();
export const ABI_VERSION = BigInt(cfg.abi_version);
export const STATE_REC_BYTES = cfg.state_rec_bytes;
export const REGIME_OUT_BYTES = cfg.regime_out_bytes;
export const VERDICT_OUT_BYTES = cfg.verdict_out_bytes;
export const STEP_TRIPLE_BYTES = cfg.step_triple_bytes;
export const DIAGNOSIS_OUT_BYTES = cfg.diagnosis_out_bytes;
export const BILATERAL_COUPLING_BYTES = cfg.bilateral_coupling_bytes;
export const BILATERAL_OUT_BYTES = cfg.bilateral_out_bytes;
export const DIGEST_BYTES = cfg.digest_bytes;
export const ARENA_STEP_BYTES = cfg.arena_step_bytes;
export const ARENA_HEADER_BYTES = cfg.arena_header_bytes;
export const MAX_STEPS = cfg.max_steps;

if (ABI_VERSION !== 3n) {
  throw new Error(`ABI_VERSION must equal 3n, got ${ABI_VERSION}`);
}

export class AbiError extends Error {
  constructor(abiCode, message, coreCode = null) {
    super(`${abiCode}: ${message}`);
    this.name = "AbiError";
    this.abiCode = abiCode;
    this.coreCode = coreCode;
  }
}

// ---------------------------------------------------------------------------
// 64-bit strictness (D1), 32-bit wire bounds, and AxisMask constants.
// ---------------------------------------------------------------------------

const I64_MIN = -(1n << 63n);
const I64_MAX = (1n << 63n) - 1n;
const I32_MIN = -2147483648;
const I32_MAX = 2147483647;
export const MAX_ABS = 1_000_000_000n;
export const AXIS_MASK_EPI = 1;
export const AXIS_MASK_VITAL = 2;
export const AXIS_MASK_GOV = 4;
export const AxisMask = Object.freeze({
  EPI: AXIS_MASK_EPI,
  VITAL: AXIS_MASK_VITAL,
  GOV: AXIS_MASK_GOV,
});

export function toSafeNumber(value) {
  if (typeof value !== "bigint") {
    throw new AbiError(
      "E_BIGINT_REQUIRED",
      `toSafeNumber requires a bigint, got ${typeof value}`,
    );
  }
  const limit = 9007199254740991n; // Number.MAX_SAFE_INTEGER
  if (value > limit || value < -limit) {
    throw new AbiError(
      "E_BIGINT_PRECISION",
      `${value} does not fit a number exactly; keep it a bigint`,
    );
  }
  return Number(value);
}

function i64(value, field) {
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

function i32(value, field) {
  if (!Number.isInteger(value) || value < I32_MIN || value > I32_MAX) {
    throw new AbiError(
      "E_INT32_RANGE",
      `${field} must be a signed 32-bit integer, got ${String(value)}`,
    );
  }
  return value;
}

// ---------------------------------------------------------------------------
// Strict ex-post diagnostic-vs-control separation.
// ---------------------------------------------------------------------------

const EX_POST_BRAND = Symbol.for("stoch.exPostDiagnosis");
const DIAGNOSIS_VIEWS = new WeakSet();
const DIAGNOSTIC_KEYS = new Set([
  "bindingaxis",
  "bindingaxes",
  "bindingmask",
  "sepi",
  "svital",
  "sgov",
  "ruinstep",
  "terminalreserve",
  "thetabasin",
  "mleontief",
  "absorbed",
  "expost",
]);
const MAP_FOR_EACH = Map.prototype.forEach;
const SET_FOR_EACH = Set.prototype.forEach;
const THROW_TYPE_ERROR = Object.getOwnPropertyDescriptor(Function.prototype, "caller")?.get;
const MAP_SIZE = Object.getOwnPropertyDescriptor(Map.prototype, "size")?.get;
const SET_SIZE = Object.getOwnPropertyDescriptor(Set.prototype, "size")?.get;
const isRealMap = (x) => {
  if (!MAP_SIZE || x === null || typeof x !== "object") return false;
  try {
    MAP_SIZE.call(x);
    return true;
  } catch {
    return false;
  }
};
const isRealSet = (x) => {
  if (!SET_SIZE || x === null || typeof x !== "object") return false;
  try {
    SET_SIZE.call(x);
    return true;
  } catch {
    return false;
  }
};
const STOP_PROTOS = new Set([
  null,
  Object.prototype,
  Array.prototype,
  Function.prototype,
  Map.prototype,
  Set.prototype,
]);

function normalizeDiagKey(key) {
  return key.replace(/[\u0398\u03b8]/g, "theta").replace(/[_-]/g, "").toLowerCase();
}

function safeErrText(err) {
  try {
    return err instanceof Error ? String(err.message) : String(err);
  } catch {
    return "unprintable error";
  }
}

export function freezeDiagnosisView(raw) {
  const view = {
    bindingAxis: raw.bindingAxis,
    bindingMask: raw.bindingMask,
    absorbed: raw.absorbed,
    sEpi: raw.sEpi,
    sVital: raw.sVital,
    sGov: raw.sGov,
    ruinStep: raw.ruinStep,
    terminalReserve: raw.terminalReserve,
    thetaBasin: raw.thetaBasin,
  };
  Object.defineProperty(view, EX_POST_BRAND, {
    value: true,
    enumerable: false,
    writable: false,
    configurable: false,
  });
  DIAGNOSIS_VIEWS.add(view);
  return Object.freeze(view);
}

export function isFrozenDiagnosis(value) {
  return (
    value !== null &&
    typeof value === "object" &&
    Object.isFrozen(value) &&
    (DIAGNOSIS_VIEWS.has(value) || value[EX_POST_BRAND] === true)
  );
}

function assertControlInput(state, fnName) {
  if (state === null || typeof state !== "object" || Array.isArray(state)) {
    throw new AbiError("E_EX_POST_CONTROL", `${fnName} requires a StateRecord object`);
  }
  const seen = new WeakMap();
  const scan = (node, isTop) => {
    if (typeof node === "symbol") {
      if (
        node === EX_POST_BRAND ||
        (typeof node.description === "string" && DIAGNOSTIC_KEYS.has(normalizeDiagKey(node.description)))
      ) {
        throw new AbiError("E_EX_POST_CONTROL", `${fnName} refuses ex-post diagnostic symbol`);
      }
      return node;
    }
    if (node === null || (typeof node !== "object" && typeof node !== "function")) return node;
    if (types.isProxy(node)) {
      throw new AbiError("E_EX_POST_CONTROL", `${fnName} refuses opaque Proxy in control input`);
    }
    if (DIAGNOSIS_VIEWS.has(node)) {
      throw new AbiError(
        "E_EX_POST_CONTROL",
        `${fnName} refuses ex-post DiagnosisOut view; diagnostic folds cannot drive control`,
      );
    }
    if (seen.has(node)) return seen.get(node);
    const snap = isTop ? Object.create(null) : null;
    const isArr = !isTop && Array.isArray(node);
    const arrSnap = isArr ? [] : null;
    const arrLen = isArr ? node.length : 0;
    seen.set(node, snap ?? arrSnap ?? node);
    if (isRealMap(node)) {
      MAP_FOR_EACH.call(node, (mv, mk) => {
        if (typeof mk === "string" && DIAGNOSTIC_KEYS.has(normalizeDiagKey(mk))) {
          throw new AbiError(
            "E_EX_POST_CONTROL",
            `${fnName} refuses control input carrying ex-post diagnostic field "${mk}"`,
          );
        }
        scan(mk, false);
        scan(mv, false);
      });
    }
    if (isRealSet(node)) {
      SET_FOR_EACH.call(node, (sv) => {
        scan(sv, false);
      });
    }
    const visitedNames = new Set();
    const visitedSyms = new Set();
    let cur = node;
    while (cur !== null && !STOP_PROTOS.has(cur)) {
      if (cur !== node && types.isProxy(cur)) {
        throw new AbiError("E_EX_POST_CONTROL", `${fnName} refuses opaque Proxy in prototype chain`);
      }
      const syms = Object.getOwnPropertySymbols(cur);
      for (const sym of syms) {
        if (typeof sym.description === "string" && DIAGNOSTIC_KEYS.has(normalizeDiagKey(sym.description))) {
          throw new AbiError(
            "E_EX_POST_CONTROL",
            `${fnName} refuses control input carrying ex-post diagnostic symbol "${sym.description}"`,
          );
        }
        if (visitedSyms.has(sym)) continue;
        visitedSyms.add(sym);
        const sdesc = Object.getOwnPropertyDescriptor(cur, sym);
        if (!sdesc) continue;
        let sval;
        if ("value" in sdesc) {
          sval = sdesc.value;
        } else if (typeof sdesc.get === "function") {
          try {
            sval = sdesc.get.call(node);
          } catch (err) {
            throw new AbiError(
              "E_EX_POST_CONTROL",
              `${fnName} refuses control input whose symbol getter threw: ${safeErrText(err)}`,
            );
          }
        }
        if (sym === EX_POST_BRAND && sval === true) {
          throw new AbiError(
            "E_EX_POST_CONTROL",
            `${fnName} refuses ex-post DiagnosisOut view; diagnostic folds cannot drive control`,
          );
        }
        scan(sval, false);
      }
      const names = Object.getOwnPropertyNames(cur);
      for (const key of names) {
        const norm = normalizeDiagKey(key);
        if (DIAGNOSTIC_KEYS.has(norm)) {
          throw new AbiError(
            "E_EX_POST_CONTROL",
            `${fnName} refuses control input carrying ex-post diagnostic field "${key}"`,
          );
        }
        if (visitedNames.has(key)) continue;
        visitedNames.add(key);
        const desc = Object.getOwnPropertyDescriptor(cur, key);
        if (!desc) continue;
        if (
          typeof THROW_TYPE_ERROR === "function" &&
          !("value" in desc) &&
          desc.get === THROW_TYPE_ERROR
        ) {
          continue;
        }
        let val;
        if ("value" in desc) {
          val = desc.value;
        } else if (typeof desc.get === "function") {
          try {
            val = desc.get.call(node);
          } catch (err) {
            let errName = "";
            let errMsg = "";
            try {
              if (err && typeof err === "object") {
                errName = err.name;
                errMsg = String(err.message ?? "");
              }
            } catch {
              // Keep safe defaults when error getters throw.
            }
            if (errName === "TypeError") {
              if (
                typeof node === "function" &&
                (key === "arguments" || key === "caller" || key === "callee")
              ) {
                continue;
              }
              if (key === "size" && /incompatible receiver/.test(errMsg)) {
                continue;
              }
            }
            throw new AbiError(
              "E_EX_POST_CONTROL",
              `${fnName} refuses control input whose getter "${key}" threw: ${safeErrText(err)}`,
            );
          }
        } else {
          continue;
        }
        const childSnap = scan(val, false);
        if (snap) {
          snap[key] = childSnap;
        } else if (arrSnap) {
          const idx = Number(key);
          if (Number.isInteger(idx) && idx >= 0 && idx < arrLen && String(idx) === key) {
            arrSnap[idx] = childSnap;
          }
        }
      }
      cur = Object.getPrototypeOf(cur);
    }
    if (arrSnap && arrSnap.length < arrLen) {
      arrSnap.length = arrLen;
    }
    return snap ?? arrSnap ?? node;
  };
  return scan(state, true);
}

function assertRegimeTailZero(view, off, what) {
  if (view.getInt32(off + 12, true) !== 0) {
    throw new AbiError("E_UNKNOWN_PAYLOAD", `${what} payload_2 is non-zero`);
  }
  for (let p = 16; p < 64; p += 4) {
    if (view.getUint32(off + p, true) !== 0) {
      throw new AbiError("E_UNKNOWN_PAYLOAD", `${what} reserved bytes are non-zero`);
    }
  }
}

// ---------------------------------------------------------------------------
// Arena arithmetic (D7).
// ---------------------------------------------------------------------------

export function readDataEnd(bytes) {
  if (bytes.length < 8) {
    throw new AbiError("E_ARENA_BASE", "wasm binary shorter than 8-byte header");
  }
  let i = 8;
  let end = 0;

  const readByte = () => {
    if (i >= bytes.length) {
      throw new AbiError("E_ARENA_BASE", "unexpected end of wasm binary");
    }
    return bytes[i++];
  };

  const readLeb = (signed = false) => {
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
        if (flag === 0) {
          if (offset + length > 0x7ffffff8) {
            throw new AbiError(
              "E_ARENA_BASE",
              `data segment ${k} end ${offset + length} exceeds 32-bit alignment limit`,
            );
          }
          if (offset + length > end) end = offset + length;
        }
        i += length;
      }
      if (i !== sectionEnd) {
        throw new AbiError("E_ARENA_BASE", "data section size mismatch");
      }
    }
    i = sectionEnd;
  }
  return Math.ceil(end / 8) * 8;
}

export function assertBase(base, floor) {
  if (base < floor) {
    throw new AbiError("E_ARENA_BASE", `base ${base} is below the floor ${floor}`);
  }
  if (base % 8 !== 0) {
    throw new AbiError("E_ARENA_BASE", `base ${base} is not 8-aligned`);
  }
  return base;
}

export function arenaBytes(steps) {
  if (!Number.isInteger(steps) || steps < 0 || steps > MAX_STEPS) {
    throw new AbiError("E_ARENA_OVERFLOW", `${steps} steps is outside 0..=${MAX_STEPS}`);
  }
  return ARENA_HEADER_BYTES + steps * ARENA_STEP_BYTES;
}

export function arenaBase(memoryBytes, steps) {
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
// Wire decoders & AxisMask FWER fold.
// ---------------------------------------------------------------------------

const REGIME_NAMES = [
  "BufferedAction",
  "ReversibleFractionalProbe",
  "InwardAction",
  "Quarantine",
  "AlgedonicHalt",
  "NoAction",
];

const VERDICT_NAMES = ["Interior", "Boundary", "Collapse", "Unparsable"];

export function actionSet(tag) {
  if (!Number.isInteger(tag) || tag < 0 || tag > 5) {
    throw new AbiError("E_UNKNOWN_TAG", `regime tag ${tag} is outside 0..=5`);
  }
  if (tag === 5) return 2; // ActionSet::None
  if (tag === 2 || tag === 3 || tag === 4) return 1; // InwardOnly
  return 0; // External
}

export function decodeRegime(tag, payload0, payload1) {
  if (!Number.isInteger(tag) || tag < 0 || tag > 5) {
    throw new AbiError("E_UNKNOWN_TAG", `regime tag ${tag} is outside 0..=5`);
  }
  const name = REGIME_NAMES[tag];
  const base = { tag, name, fraction: null, cause: null, constraint: null, missing: null };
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

export function bindingSetWithin(d, fwerBand) {
  i64(fwerBand, "fwer_band");
  if (fwerBand < 0n || fwerBand > MAX_ABS) {
    throw new AbiError("E_CORE", `fwerBand ${fwerBand} is outside 0..=${MAX_ABS}`, -5);
  }
  if (d.bindingAxis === 0 || d.ruinStep === 0n) {
    return 0;
  }
  let mMin;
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

export function decodeVerdict(tag, out) {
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
// Isolated worker-side WASM instantiation & linear-memory containment.
// ---------------------------------------------------------------------------

const REQUIRED_EXPORTS = [
  "memory",
  "abi_version",
  "vectors_hash",
  "step",
  "step_bilateral",
  "accept",
  "accept_sentence",
  "diagnose",
];

const REGIME_OUT_AT = STATE_REC_BYTES;
const VERDICT_OUT_AT = REGIME_OUT_AT + REGIME_OUT_BYTES;
const DIAGNOSIS_AT = VERDICT_OUT_AT + VERDICT_OUT_BYTES;
const DIGEST_AT = DIAGNOSIS_AT + DIAGNOSIS_OUT_BYTES;

const STATE_FIELDS = [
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
  [216, 0, "initiative", "initiative"],
  [220, 0, "metisFirewallBreached", "metis_firewall_breached"],
  [224, 0, "commitmentUnbonded", "commitment_unbonded"],
];

function openInWorker(bytes, expectedVersion = ABI_VERSION) {
  const module = new WebAssembly.Module(bytes);
  const imports = WebAssembly.Module.imports(module);
  if (imports.length !== 0) {
    throw new AbiError(
      "E_IMPORTS_PRESENT",
      `the module declares ${imports.length} import(s): ${imports.map((imp) => imp.name).join(", ")}`,
    );
  }
  const instance = new WebAssembly.Instance(module, {});
  const live = instance.exports;
  for (const name of REQUIRED_EXPORTS) {
    if (live[name] === undefined) {
      throw new AbiError("E_MISSING_EXPORT", `the module does not export ${name}`);
    }
  }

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
      `module speaks ABI ${version}, this consumer speaks ${expectedVersion}`,
    );
  }

  const dataEnd = readDataEnd(bytes);
  let view = new DataView(live.memory.buffer);
  const floor = live.memory.buffer.byteLength;
  let base = 0;
  let closed = false;

  const assertOpen = () => {
    if (closed) {
      throw new AbiError("E_CLOSED", "core instance has been closed");
    }
  };

  const refresh = () => {
    if (live.memory.buffer !== view.buffer) {
      view = new DataView(live.memory.buffer);
    }
    return view;
  };

  const ensure = (steps) => {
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

  const writeStateAt = (offset, state) => {
    for (const [at, is64, key, wire] of STATE_FIELDS) {
      const val = state[key] ?? 0;
      if (is64) view.setBigInt64(offset + at, i64(val, wire), true);
      else view.setInt32(offset + at, i32(val, wire), true);
    }
    if (!Array.isArray(state.guard) || state.guard.length !== 7) {
      throw new AbiError("E_CORE", `guard has ${state.guard?.length ?? 0} readings, not 7`);
    }
    for (let k = 0; k < 7; k += 1) {
      view.setBigInt64(offset + 120 + k * 8, i64(state.guard[k], `guard[${k}]`), true);
    }
    new Uint8Array(view.buffer, offset + 228, STATE_REC_BYTES - 228).fill(0);
  };

  const write = (state) => {
    const offset = ensure(1);
    writeStateAt(offset, state);
    return offset;
  };

  const readVerdictAt = (tag, out) =>
    decodeVerdict(tag, {
      proposition: view.getInt32(out, true),
      site: view.getInt32(out + 4, true),
      margin: view.getBigInt64(out + 8, true),
      atStep: view.getBigInt64(out + 16, true),
      reason: view.getInt32(out + 24, true),
    });

  ensure(1);

  const core = (code, what) => {
    throw new AbiError("E_CORE", `${what} refused with core code ${code}`, code);
  };

  return {
    version,
    dataEnd,
    get base() {
      return base;
    },
    digest() {
      assertOpen();
      const at = ensure(1) + DIGEST_AT;
      const status = live.vectors_hash(at);
      if (status !== 0) core(status, "vectors_hash");
      const current = refresh();
      return new Uint8Array(current.buffer, at, DIGEST_BYTES).slice();
    },
    digestHex() {
      return [...this.digest()].map((b) => b.toString(16).padStart(2, "0")).join("");
    },
    step(state) {
      assertOpen();
      const safeState = assertControlInput(state, "step");
      const at = write(safeState);
      const out = at + REGIME_OUT_AT;
      const tag = live.step(at, out);
      if (tag < 0) core(tag, "step");
      refresh();
      assertRegimeTailZero(view, out, "step");
      return decodeRegime(tag, view.getBigInt64(out, true), view.getInt32(out + 8, true));
    },
    stepBilateral(stateA, stateB, coupling) {
      assertOpen();
      const safeA = assertControlInput(stateA, "stepBilateral");
      const safeB = assertControlInput(stateB, "stepBilateral");
      const safeC = assertControlInput(coupling, "coupling");
      const at = ensure(3);
      const stride = at + ARENA_HEADER_BYTES;
      const recAOff = stride;
      const recBOff = stride + STATE_REC_BYTES;
      const couplingOff = recBOff + STATE_REC_BYTES;
      const outOff = couplingOff + BILATERAL_COUPLING_BYTES;
      writeStateAt(recAOff, safeA);
      writeStateAt(recBOff, safeB);
      view.setBigInt64(couplingOff + 0, i64(safeC.tauLoopA, "tau_loop_a"), true);
      view.setBigInt64(couplingOff + 8, i64(safeC.tauLoopB, "tau_loop_b"), true);
      view.setBigInt64(couplingOff + 16, i64(safeC.tauDwellA, "tau_dwell_a"), true);
      view.setBigInt64(couplingOff + 24, i64(safeC.basinTolB, "basin_tol_b"), true);
      view.setBigInt64(couplingOff + 32, i64(safeC.basinLoadB, "basin_load_b"), true);
      view.setBigInt64(couplingOff + 40, i64(safeC.spilloverAToB, "spillover_a_to_b"), true);
      const tag = live.step_bilateral(recAOff, recBOff, couplingOff, outOff);
      if (tag < 0) core(tag, "step_bilateral");
      refresh();
      for (let k = 0; k < 4; k += 1) {
        if (view.getUint8(outOff + 156 + k) !== 0) {
          throw new AbiError("E_UNKNOWN_PAYLOAD", "BilateralOut reserved padding is non-zero");
        }
      }
      assertRegimeTailZero(view, outOff + 8, "step_bilateral.regimeA");
      assertRegimeTailZero(view, outOff + 72, "step_bilateral.regimeB");
      const regimeATag = view.getInt32(outOff, true);
      const regimeBTag = view.getInt32(outOff + 4, true);
      if (regimeATag !== tag) {
        throw new AbiError(
          "E_UNKNOWN_PAYLOAD",
          `BilateralOut regime_a_tag ${regimeATag} disagrees with return tag ${tag}`,
        );
      }
      const readFlag = (off, field) => {
        const val = view.getInt32(off, true);
        if (val === 0) return false;
        if (val === 1) return true;
        throw new AbiError("E_UNKNOWN_PAYLOAD", `${field} flag ${val} is outside 0..=1`);
      };
      const basinBMargin = view.getBigInt64(outOff + 136, true);
      if (basinBMargin < 0n || basinBMargin > 1_000_000n) {
        throw new AbiError(
          "E_UNKNOWN_PAYLOAD",
          `basin_b_margin ${basinBMargin} is outside 0..=1000000`,
        );
      }
      return {
        regimeA: decodeRegime(
          regimeATag,
          view.getBigInt64(outOff + 8, true),
          view.getInt32(outOff + 16, true),
        ),
        regimeB: decodeRegime(
          regimeBTag,
          view.getBigInt64(outOff + 72, true),
          view.getInt32(outOff + 80, true),
        ),
        basinBMargin,
        tempoAdvantageA: readFlag(outOff + 144, "tempo_advantage_a"),
        basinBBreached: readFlag(outOff + 148, "basin_b_breached"),
        chatteringA: readFlag(outOff + 152, "chattering_a"),
      };
    },
    accept(state) {
      assertOpen();
      const safeState = assertControlInput(state, "accept");
      const at = write(safeState);
      const out = at + VERDICT_OUT_AT;
      const tag = live.accept(at, out);
      if (tag < 0) core(tag, "accept");
      refresh();
      return readVerdictAt(tag, out);
    },
    acceptSentence(states) {
      assertOpen();
      if (!Array.isArray(states)) {
        throw new AbiError("E_CORE", "acceptSentence requires an array of StateRecord", -14);
      }
      if (states.length > MAX_STEPS) {
        throw new AbiError("E_ARENA_OVERFLOW", `${states.length} steps exceeds ${MAX_STEPS}`);
      }
      const safeStates = new Array(states.length);
      for (let i = 0; i < states.length; i += 1) {
        if (!(i in states)) {
          throw new AbiError("E_CORE", `acceptSentence states[${i}] is missing`, -14);
        }
        safeStates[i] = assertControlInput(states[i], "acceptSentence");
      }
      const at = ensure(safeStates.length);
      const out = at + VERDICT_OUT_AT;
      const stride = at + ARENA_HEADER_BYTES;
      for (let i = 0; i < safeStates.length; i += 1) {
        writeStateAt(stride + i * STATE_REC_BYTES, safeStates[i]);
      }
      const tag = live.accept_sentence(stride, safeStates.length, out);
      if (tag < 0) core(tag, "accept_sentence");
      refresh();
      return readVerdictAt(tag, out);
    },
    diagnose(triples) {
      assertOpen();
      if (!Array.isArray(triples)) {
        throw new AbiError("E_CORE", "diagnose requires an array of StepTriple", -14);
      }
      if (triples.length > MAX_STEPS) {
        throw new AbiError("E_ARENA_OVERFLOW", `${triples.length} steps exceeds ${MAX_STEPS}`);
      }
      for (let index = 0; index < triples.length; index += 1) {
        const triple = triples[index];
        if (!(index in triples) || triple === null || typeof triple !== "object" || Array.isArray(triple)) {
          throw new AbiError("E_CORE", `diagnose triple[${index}] is missing or invalid`, -14);
        }
      }
      const at = ensure(triples.length);
      const out = at + DIAGNOSIS_AT;
      const stride = at + ARENA_HEADER_BYTES;
      for (let index = 0; index < triples.length; index += 1) {
        const triple = triples[index];
        const offset = stride + index * STEP_TRIPLE_BYTES;
        view.setBigInt64(offset + 0, i64(triple.sEpi, "s_epi"), true);
        view.setBigInt64(offset + 8, i64(triple.sVital, "s_vital"), true);
        view.setBigInt64(offset + 16, i64(triple.sGov, "s_gov"), true);
        view.setBigInt64(offset + 24, i64(triple.thetaBasin, "theta_basin"), true);
        view.setInt32(offset + 32, i32(triple.absorbed, "absorbed"), true);
        view.setInt32(offset + 36, i32(triple.reserve, "reserve"), true);
      }
      const status = live.diagnose(stride, triples.length, out);
      if (status !== 0) core(status, "diagnose");
      refresh();
      const result = {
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
    reserve(steps) {
      assertOpen();
      ensure(steps);
      return live.memory.buffer.byteLength / 65536;
    },
    memoryBytes() {
      assertOpen();
      return live.memory.buffer.byteLength;
    },
    exportNames() {
      assertOpen();
      return WebAssembly.Module.exports(module).map((entry) => entry.name);
    },
    close() {
      closed = true;
      base = 0;
    },
  };
}

// ---------------------------------------------------------------------------
// Worker thread message loop (`!isMainThread`).
// ---------------------------------------------------------------------------

function serializeError(err) {
  if (err instanceof AbiError) {
    return {
      name: "AbiError",
      message: err.message,
      abiCode: err.abiCode,
      coreCode: err.coreCode,
    };
  }
  return {
    name: err instanceof Error ? err.name : "Error",
    message: err instanceof Error ? err.message : String(err),
    abiCode: null,
    coreCode: null,
  };
}

if (!isMainThread && parentPort) {
  let core = null;
  const assertInitialized = () => {
    if (core === null) {
      throw new AbiError("E_CLOSED", "worker core has not been initialized or was closed");
    }
    return core;
  };

  parentPort.on("messageerror", (err) => {
    parentPort.postMessage({ id: null, ok: false, error: serializeError(err) });
  });

  parentPort.on("message", (msg) => {
    const id = msg && typeof msg === "object" ? msg.id : undefined;
    try {
      if (!msg || typeof msg !== "object" || typeof msg.op !== "string") {
        throw new AbiError("E_UNKNOWN_TAG", "malformed worker message");
      }
      const { op, payload } = msg;
      let result;
      if (op === "init") {
        if (core !== null) core.close();
        const bytes =
          payload.wasmBytes instanceof Uint8Array
            ? payload.wasmBytes
            : new Uint8Array(payload.wasmBytes);
        const opened = openInWorker(bytes, payload.expectedVersion ?? ABI_VERSION);
        const digestHex = opened.digestHex();
        if (payload.expectedDigest !== undefined && digestHex !== payload.expectedDigest) {
          opened.close();
          throw new AbiError(
            "E_DIGEST_MISMATCH",
            `fixture digest diverges: module ${digestHex}, expected ${payload.expectedDigest}`,
          );
        }
        core = opened;
        result = {
          version: opened.version,
          dataEnd: opened.dataEnd,
          base: opened.base,
          memoryBytes: opened.memoryBytes(),
          exportNames: opened.exportNames(),
          digestHex,
        };
      } else if (op === "digest") {
        result = assertInitialized().digest();
      } else if (op === "digestHex") {
        result = assertInitialized().digestHex();
      } else if (op === "step") {
        result = assertInitialized().step(payload.state);
      } else if (op === "stepBilateral") {
        result = assertInitialized().stepBilateral(payload.stateA, payload.stateB, payload.coupling);
      } else if (op === "accept") {
        result = assertInitialized().accept(payload.state);
      } else if (op === "acceptSentence") {
        result = assertInitialized().acceptSentence(payload.states);
      } else if (op === "diagnose") {
        result = assertInitialized().diagnose(payload.triples);
      } else if (op === "bindingSetWithin") {
        assertInitialized();
        result = bindingSetWithin(payload.diagnosis, payload.fwerBand);
      } else if (op === "reserve") {
        result = assertInitialized().reserve(payload.steps);
      } else if (op === "info") {
        const c = assertInitialized();
        result = {
          version: c.version,
          dataEnd: c.dataEnd,
          base: c.base,
          memoryBytes: c.memoryBytes(),
          exportNames: c.exportNames(),
        };
      } else if (op === "close") {
        if (core !== null) {
          core.close();
          core = null;
        }
        parentPort.postMessage({ id, ok: true, result: null });
        parentPort.close();
        return;
      } else {
        throw new AbiError("E_UNKNOWN_TAG", `unknown worker operation: ${String(op)}`);
      }
      parentPort.postMessage({ id, ok: true, result });
    } catch (err) {
      parentPort.postMessage({ id, ok: false, error: serializeError(err) });
    }
  });
}

// ---------------------------------------------------------------------------
// Main-thread client over structured-clone `worker_threads` RPC.
// ---------------------------------------------------------------------------

function deserializeError(err) {
  if (err && err.abiCode) {
    const rawMsg = String(err.message ?? "");
    const prefix = `${err.abiCode}: `;
    const cleanMsg = rawMsg.startsWith(prefix) ? rawMsg.slice(prefix.length) : rawMsg;
    return new AbiError(err.abiCode, cleanMsg, err.coreCode ?? null);
  }
  const out = new Error(err?.message ?? "worker error");
  if (err?.name) out.name = err.name;
  return out;
}

export async function openWorker(wasmBytes, options = {}) {
  const { expectedVersion = ABI_VERSION, expectedDigest } = options;
  const workerUrl = pathToFileURL(fileURLToPath(import.meta.url));
  const worker = new Worker(workerUrl, { env: process.env });

  let nextId = 1;
  let closed = false;
  let closing = false;
  let closePromise = null;
  const pending = new Map();

  const rejectAll = (err) => {
    for (const [, entry] of pending) {
      entry.reject(err);
    }
    pending.clear();
  };

  worker.on("message", (msg) => {
    if (!msg || typeof msg !== "object") return;
    const entry = pending.get(msg.id);
    if (!entry) return;
    pending.delete(msg.id);
    if (msg.ok) {
      entry.resolve(msg.result);
    } else {
      entry.reject(deserializeError(msg.error));
    }
  });

  worker.on("messageerror", (err) => {
    closed = true;
    closing = true;
    rejectAll(err);
  });

  worker.on("error", (err) => {
    closed = true;
    closing = true;
    rejectAll(err);
  });

  worker.on("exit", (code) => {
    const wasClosed = closed || closing;
    closed = true;
    closing = true;
    rejectAll(
      new AbiError(
        "E_CLOSED",
        wasClosed ? "worker consumer has been closed" : `worker exited unexpectedly with code ${code}`,
      ),
    );
  });

  const sendRaw = (op, payload) => {
    const id = nextId++;
    return new Promise((resolve, reject) => {
      pending.set(id, { resolve, reject });
      worker.postMessage({ id, op, payload });
    });
  };

  const call = (op, payload) => {
    if (closed || closing) {
      return Promise.reject(new AbiError("E_CLOSED", "worker consumer has been closed"));
    }
    return sendRaw(op, payload);
  };

  const clonedBytes =
    wasmBytes instanceof Uint8Array ? wasmBytes.slice() : new Uint8Array(wasmBytes);

  let initInfo;
  try {
    initInfo = await call("init", {
      wasmBytes: clonedBytes,
      expectedVersion,
      expectedDigest,
    });
  } catch (err) {
    closed = true;
    await worker.terminate();
    throw err;
  }

  const client = {
    version: initInfo.version,
    dataEnd: initInfo.dataEnd,
    exportNames: Object.freeze([...initInfo.exportNames]),
    actionSet(tag) {
      if (closed) {
        throw new AbiError("E_CLOSED", "worker consumer has been closed");
      }
      return actionSet(tag);
    },
    async digest() {
      return await call("digest", {});
    },
    async digestHex() {
      return await call("digestHex", {});
    },
    async step(state) {
      const safeState = assertControlInput(state, "step");
      return await call("step", { state: safeState });
    },
    async stepBilateral(stateA, stateB, coupling) {
      const safeA = assertControlInput(stateA, "stepBilateral");
      const safeB = assertControlInput(stateB, "stepBilateral");
      const safeC = assertControlInput(coupling, "coupling");
      return await call("stepBilateral", { stateA: safeA, stateB: safeB, coupling: safeC });
    },
    async accept(state) {
      const safeState = assertControlInput(state, "accept");
      return await call("accept", { state: safeState });
    },
    async acceptSentence(states) {
      if (!Array.isArray(states)) {
        throw new AbiError("E_CORE", "acceptSentence requires an array of StateRecord", -14);
      }
      const safeStates = new Array(states.length);
      for (let i = 0; i < states.length; i += 1) {
        if (!(i in states)) {
          throw new AbiError("E_CORE", `acceptSentence states[${i}] is missing`, -14);
        }
        safeStates[i] = assertControlInput(states[i], "acceptSentence");
      }
      return await call("acceptSentence", { states: safeStates });
    },
    async diagnose(triples) {
      if (!Array.isArray(triples)) {
        throw new AbiError("E_CORE", "diagnose requires an array of StepTriple", -14);
      }
      for (let i = 0; i < triples.length; i += 1) {
        if (!(i in triples) || triples[i] === null || typeof triples[i] !== "object" || Array.isArray(triples[i])) {
          throw new AbiError("E_CORE", `diagnose triple[${i}] is missing or invalid`, -14);
        }
      }
      const raw = await call("diagnose", { triples });
      return freezeDiagnosisView(raw);
    },
    async bindingSetWithin(diagnosis, fwerBand) {
      const workerMask = await call("bindingSetWithin", { diagnosis, fwerBand });
      const localMask = bindingSetWithin(diagnosis, fwerBand);
      if (workerMask !== localMask) {
        throw new AbiError(
          "E_CORE",
          `AxisMask parity mismatch: worker=${workerMask}, host=${localMask}`,
        );
      }
      return workerMask;
    },
    async reserve(steps) {
      return await call("reserve", { steps });
    },
    async info() {
      return Object.freeze(await call("info", {}));
    },
    async close() {
      if (closed) return;
      if (closePromise) return closePromise;
      closing = true;
      closePromise = (async () => {
        try {
          await sendRaw("close", {});
        } catch {
          // Worker may already have exited; terminate below finishes cleanup.
        } finally {
          closed = true;
          rejectAll(new AbiError("E_CLOSED", "worker consumer has been closed"));
          await worker.terminate();
        }
      })();
      return closePromise;
    },
  };

  return Object.freeze(client);
}
