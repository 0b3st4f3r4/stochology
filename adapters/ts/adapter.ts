// Node.js ABI adapter loader: reads `crates/stoch-abi/abi.toml` and delegates
// all runtime-agnostic ABI logic to `./core.ts`.

import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";

import {
  type AbiConfig,
  type Core,
  arenaBase as coreArenaBase,
  arenaBytes as coreArenaBytes,
  open as coreOpen,
  validateAbiConfig,
} from "./core.ts";

export {
  type AbiCode,
  type AbiConfig,
  AbiError,
  type Core,
  type DiagnosisOut,
  type Regime,
  type StateRecord,
  type StepTriple,
  type Verdict,
  type VerdictOutWire,
  actionSet,
  assertBase,
  decodeRegime,
  decodeVerdict,
  readDataEnd,
  toSafeNumber,
  validateAbiConfig,
} from "./core.ts";

const REQUIRED_ABI_KEYS: readonly (keyof AbiConfig)[] = [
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

function loadAbiConfig(): AbiConfig {
  const path =
    process.env.STOCH_ABI_PATH ||
    fileURLToPath(new URL("../../crates/stoch-abi/abi.toml", import.meta.url));
  const text = readFileSync(path, "utf8");
  const out: Record<string, number> = {};
  let inAbi = false;
  for (const raw of text.split(/\r?\n/)) {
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
  for (const key of REQUIRED_ABI_KEYS) {
    if (out[key] === undefined) {
      throw new Error(`abi.toml: missing required key [abi].${key}`);
    }
  }
  return validateAbiConfig(out as unknown as AbiConfig);
}

export const ABI_CFG: AbiConfig = loadAbiConfig();

export const ABI_VERSION: bigint = BigInt(ABI_CFG.abi_version);
export const E_CALLER_CONTRACT = ABI_CFG.e_caller_contract;
export const STATE_REC_BYTES = ABI_CFG.state_rec_bytes;
export const REGIME_OUT_BYTES = ABI_CFG.regime_out_bytes;
export const VERDICT_OUT_BYTES = ABI_CFG.verdict_out_bytes;
export const STEP_TRIPLE_BYTES = ABI_CFG.step_triple_bytes;
export const DIAGNOSIS_OUT_BYTES = ABI_CFG.diagnosis_out_bytes;
export const DIGEST_BYTES = ABI_CFG.digest_bytes;
export const ARENA_STEP_BYTES = ABI_CFG.arena_step_bytes;
export const ARENA_HEADER_BYTES = ABI_CFG.arena_header_bytes;
export const MAX_STEPS = ABI_CFG.max_steps;

export function arenaBytes(steps: number): number {
  return coreArenaBytes(steps, ABI_CFG);
}

export function arenaBase(memoryBytes: number, steps: number): number {
  return coreArenaBase(memoryBytes, steps, ABI_CFG);
}

export function open(
  bytes: Uint8Array,
  expectedVersion: bigint = ABI_VERSION,
): Core {
  return coreOpen(bytes, ABI_CFG, expectedVersion);
}
