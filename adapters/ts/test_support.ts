import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

import { type AbiCode, AbiError, type StateRecord } from "./adapter.ts";

export const root = join(dirname(fileURLToPath(import.meta.url)), "..", "..");
export const wasmPath =
  process.env.STOCH_WASM_PATH ||
  join(root, "target/wasm32-unknown-unknown/release/stoch_abi.wasm");
export const fixturePath =
  process.env.STOCH_FIXTURE_PATH || join(root, "crates/stoch-core/vectors.kv");
export const loadWasmBytes = async (): Promise<Uint8Array> =>
  new Uint8Array(await readFile(wasmPath));

export const BASE_STATE: StateRecord = {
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

export const state = (patch: Partial<StateRecord> = {}): StateRecord => ({
  ...BASE_STATE,
  ...patch,
});

export function assertAbiError(
  fn: () => unknown,
  abiCode: AbiCode,
  coreCode?: number,
): void {
  assert.throws(
    fn,
    (error: unknown) =>
      error instanceof AbiError &&
      error.abiCode === abiCode &&
      (coreCode === undefined || error.coreCode === coreCode),
  );
}
