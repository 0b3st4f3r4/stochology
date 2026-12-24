// OpenClaw Gateway plugin (`stochology-membrane`): WASM pre-flight + Rust UDS custody + <= 10 bits/s throttle.
import { types } from "node:util";
import { ABI_VERSION, AbiError, actionSet, open, type DiagnosisOut, type Regime, type StateRecord, type StepTriple, type Verdict } from "../../../adapters/ts/adapter.ts";
import { SidecarError } from "./uds_client.ts";
import type { CognitiveThrottleGate, HostCustodyClient, MembraneConfig, MembraneDecision, MembraneHookContext, MembraneHookPoint, StochEnvelopeV1, WasmStepGate } from "./types.ts";

export { SidecarError, createUdsHostCustodyClient } from "./uds_client.ts";
export type * from "./types.ts";

export const BLIND_ORACLE_AGENTS: ReadonlySet<string> = new Set([
  "formal-auditor", "redteam-auditor", "citation-auditor", "ai-pattern-auditor", "system-1", "system-2",
]);
export const EXTERNAL_MUTATING_TOOLS: readonly string[] = [
  "exec", "write", "edit", "apply_patch", "browser", "sessions_send", "node.invoke", "knowledge_capture", "knowledge_source_ingest",
];

const QUARANTINE_REGIME: Regime = Object.freeze({ tag: 3, name: "Quarantine", fraction: null, cause: null, constraint: null, missing: 2 });
const HALT_REGIME: Regime = Object.freeze({ tag: 4, name: "AlgedonicHalt", fraction: null, cause: 0, constraint: null, missing: null });
const EX_POST_DIAGNOSES = new WeakSet<object>();
const EX_POST_ONLY_NORMALIZED: ReadonlySet<string> = new Set([
  "bindingaxis", "bindingmask", "ruinstep", "terminalreserve", "thetabasin", "mleontief",
  "sepi", "svital", "sgov", "expost", "expostonly",
]);
const JSON_KEY_RE = /"([A-Za-z0-9_-]{4,})"\s*:/g;
const MAX_LEAK_SCAN_DEPTH = 16;
const MAX_JSON_STRING_LEN = 262_144;
const normalizeExPostKey = (key: string): string => key.replace(/[_-]/g, "").toLowerCase();

export function createWasmStepGate(wasmBytes: Uint8Array, expectedVersion: 1n | 2n | 3n = ABI_VERSION === 1n ? 1n : ABI_VERSION === 2n ? 2n : 3n): WasmStepGate {
  const core = open(wasmBytes, expectedVersion);
  return {
    core,
    abiVersion: expectedVersion,
    preflightStep(state: StateRecord) {
      // Transcript verdict is evaluated strictly unattested (`tape: 0`) on JS side;
      // only the Rust daemon may commit `ControlTape::Attested`.
      const stepVerdict = core.accept({ ...state, tape: 0 });
      const regime = core.step(state);
      return { regime, actionSet: actionSet(regime.tag), stepVerdict };
    },
    ...(expectedVersion >= 2n
      ? { preflightSentence(states: readonly StateRecord[]): Verdict { return core.acceptSentence(states.map((s) => ({ ...s, tape: 0 }))); } }
      : {}),
    foldExPostAudit(triples: StepTriple[]): DiagnosisOut {
      const diag = Object.freeze(core.diagnose(triples));
      EX_POST_DIAGNOSES.add(diag);
      return diag;
    },
  };
}

export function createCognitiveThrottleGate(opts?: { readonly eCusumThresholdFixed?: bigint; readonly wearThreshold?: number }): CognitiveThrottleGate {
  const eThreshold = opts?.eCusumThresholdFixed ?? 5_000_000n;
  const wearThreshold = opts?.wearThreshold ?? 5;
  const cueTimestampsMs: number[] = [];
  let eCusum = 0n;
  let consecutiveBurstCount = 0;

  return {
    withinThroughputCeiling(cuesPerSec: number): boolean {
      return Number.isInteger(cuesPerSec) && cuesPerSec >= 0 && cuesPerSec * 8 <= 10;
    },
    admitOperatorEscalation(params) {
      if (params.isPhysicalAlgedonicHalt) {
        return { admitImmediate: true, cueRatePerSec: 1, eCusumTriggered: false, shedReason: "OK" };
      }
      const nowMs = Number(params.nowEpochMs);
      while (cueTimestampsMs.length > 0 && nowMs - cueTimestampsMs[0] >= 1000) cueTimestampsMs.shift();
      const proposedRate = cueTimestampsMs.length + 1;
      const nextCusum = eCusum + params.logLikelihoodIncrementFixed;
      eCusum = nextCusum > 0n ? nextCusum : 0n;
      const eTriggered = eCusum >= eThreshold;
      if (proposedRate * 8 > 10 || eTriggered) {
        consecutiveBurstCount += 1;
        return {
          admitImmediate: false, cueRatePerSec: proposedRate, eCusumTriggered: eTriggered,
          shedReason: consecutiveBurstCount >= wearThreshold ? "ALLOSTATIC_HYSTERESIS_LOCK" : "RATE_CEILING_10BPS",
        };
      }
      cueTimestampsMs.push(nowMs);
      consecutiveBurstCount = Math.max(0, consecutiveBurstCount - 1);
      return { admitImmediate: true, cueRatePerSec: proposedRate, eCusumTriggered: false, shedReason: "OK" };
    },
  };
}

export function validatePolicyBootConfig(policyJsonc: string): Record<string, unknown> {
  const parsed = JSON.parse(policyJsonc.replace(/^\s*\/\/.*$/gm, "")) as Record<string, unknown>;
  const membrane = (parsed.membrane ?? {}) as Record<string, unknown>;
  if (membrane.enabled === true) {
    const gw = (parsed.gateway ?? {}) as Record<string, unknown>;
    const exposure = (gw.exposure ?? {}) as Record<string, unknown>;
    const auth = (gw.auth ?? {}) as Record<string, unknown>;
    const ui = (gw.controlUi ?? {}) as Record<string, unknown>;
    if (exposure.allowNonLoopbackBind === true) throw new Error("E_POLICY_FAIL_CLOSED: allowNonLoopbackBind cannot be true with membrane active");
    if (ui.allowInsecure === true) throw new Error("E_POLICY_FAIL_CLOSED: controlUi.allowInsecure cannot be true with membrane active");
    if (auth.requireAuth !== true) throw new Error("E_POLICY_FAIL_CLOSED: gateway.auth.requireAuth must be true");
  }
  return parsed;
}

function isHexDigit(code: number): boolean {
  return (
    (code >= 48 && code <= 57) ||
    (code >= 65 && code <= 70) ||
    (code >= 97 && code <= 102)
  );
}

function unescapeJsonString(input: string): string {
  if (!input.includes("\\")) return input;
  let out = "";
  let i = 0;
  const len = input.length;
  while (i < len) {
    if (input.charCodeAt(i) === 92 /* '\\' */) {
      let j = i + 1;
      while (j < len && input.charCodeAt(j) === 92) j++;
      if (j < len && input.charCodeAt(j) === 34 /* '"' */) {
        out += '"';
        i = j + 1;
      } else if (
        j + 4 < len &&
        input.charCodeAt(j) === 117 /* 'u' */ &&
        isHexDigit(input.charCodeAt(j + 1)) &&
        isHexDigit(input.charCodeAt(j + 2)) &&
        isHexDigit(input.charCodeAt(j + 3)) &&
        isHexDigit(input.charCodeAt(j + 4))
      ) {
        out += String.fromCharCode(parseInt(input.slice(j + 1, j + 5), 16));
        i = j + 5;
      } else {
        out += input.slice(i, j);
        i = j;
      }
    } else {
      const nextSlash = input.indexOf("\\", i);
      if (nextSlash === -1) {
        out += input.slice(i);
        break;
      }
      out += input.slice(i, nextSlash);
      i = nextSlash;
    }
  }
  return out;
}

// `toolArgs` must be plain JSON-compatible data (non-plain JS objects, binary views, proxies, accessors,
// functions, symbols, `toJSON`, and oversized JSON strings fail closed as `E_UNVERIFIED_TAPE_SPOOF`),
// serving as defense-in-depth alongside Rust host-side type separation (`uds_client.ts` never forwards `toolArgs` to `sealAndStep`).
function containsExPostLeak(value: unknown, seen = new WeakSet<object>(), depth = 0): boolean {
  if (depth > MAX_LEAK_SCAN_DEPTH) return true;
  if (value === undefined || value === null || typeof value === "boolean" || typeof value === "number" || typeof value === "bigint") {
    return false;
  }
  if (typeof value === "function" || typeof value === "symbol") return true;
  if (typeof value === "string") {
    const trimmed = value.trim();
    const isJsonShaped = trimmed.startsWith("{") || trimmed.startsWith("[") || trimmed.startsWith('"');
    if (trimmed.length > MAX_JSON_STRING_LEN && isJsonShaped) return true;
    const unescaped = unescapeJsonString(value);
    for (const m of unescaped.matchAll(JSON_KEY_RE)) {
      if (EX_POST_ONLY_NORMALIZED.has(normalizeExPostKey(m[1]))) return true;
    }
    if (isJsonShaped) {
      try {
        return containsExPostLeak(JSON.parse(trimmed), seen, depth + 1);
      } catch {
        return false;
      }
    }
    return false;
  }
  if (EX_POST_DIAGNOSES.has(value) || types.isProxy(value)) return true;
  if (seen.has(value)) return false;
  seen.add(value);
  if (Array.isArray(value)) {
    if (Object.getPrototypeOf(value) !== Array.prototype) return true;
    for (const key of Reflect.ownKeys(value)) {
      if (key === "length") continue;
      if (typeof key === "symbol" || key === "toJSON") return true;
      if (EX_POST_ONLY_NORMALIZED.has(normalizeExPostKey(key))) return true;
      const desc = Object.getOwnPropertyDescriptor(value, key);
      if (!desc || !Object.prototype.hasOwnProperty.call(desc, "value")) return true;
      if (containsExPostLeak(desc.value, seen, depth + 1)) return true;
    }
    return false;
  }
  const proto = Object.getPrototypeOf(value);
  if (proto !== Object.prototype && proto !== null) return true;
  for (const key of Reflect.ownKeys(value)) {
    if (typeof key === "symbol" || key === "toJSON") return true;
    if (EX_POST_ONLY_NORMALIZED.has(normalizeExPostKey(key))) return true;
    const desc = Object.getOwnPropertyDescriptor(value, key);
    if (!desc || !Object.prototype.hasOwnProperty.call(desc, "value")) return true;
    if (containsExPostLeak(desc.value, seen, depth + 1)) return true;
  }
  return false;
}

function envelopeToWasmState(env: StochEnvelopeV1): StateRecord {
  const u = env.control_tape_u;
  return {
    instrument: env.world_p1.instrument_sealed ? 0 : 1, missingSlot: env.world_p1.missing_slot,
    l: BigInt(u.bounds.l), u: BigInt(u.bounds.u), c: BigInt(u.capacity.c), b: BigInt(u.capacity.b), r: BigInt(u.capacity.r),
    tts: BigInt(u.clocks.tts), ttrEff: BigInt(u.clocks.ttr_eff), nEff: BigInt(u.bounds.n_eff), defect: BigInt(u.bounds.defect),
    reversible: u.flags.reversible ? 1 : 0, govCorrupt: u.flags.gov_corrupt ? 1 : 0,
    vitalFloor: u.flags.vital_floor_breached ? 1 : 0, govFloor: u.flags.gov_floor_breached ? 1 : 0,
    tape: u.attested ? 1 : 0, site: u.declared.site, acceptThreshold: BigInt(u.thresholds.accept_threshold), bandWidth: BigInt(u.thresholds.band_width),
    guard: env.world_p1.guards.map((g) => BigInt(g)), budget: BigInt(u.budget.limit), elapsed: BigInt(u.budget.elapsed),
    proposition: u.declared.proposition, stepIndex: u.declared.step_index,
    lethalOmission: u.flags.lethal_omission ? 1 : 0, reopenSealed: u.flags.reopen_sealed ? 1 : 0,
    clocksMissing: u.clocks.clocks_missing ? 1 : 0, basinUnverified: u.flags.basin_unverified ? 1 : 0,
  };
}

export function createStochologyMembrane(
  config: MembraneConfig,
  deps: { readonly wasmGate?: WasmStepGate; readonly hostClient: HostCustodyClient; readonly throttleGate?: CognitiveThrottleGate },
) {
  const failClosed = config.failClosed !== false;
  const enforceOracleReadOnly = config.enforceBlindOracleReadOnly !== false;
  const throttle = deps.throttleGate ?? createCognitiveThrottleGate();

  async function evaluateHook(ctx: MembraneHookContext): Promise<MembraneDecision> {
    if (ctx.toolName === "stochology_harness_rollup_verdict" || containsExPostLeak(ctx.toolArgs)) {
      return { allow: false, actionSet: 1, regime: QUARANTINE_REGIME, maskedTools: EXTERNAL_MUTATING_TOOLS, maxFractionalProbeMillionths: null, level1CueByte: 0, denyReasonCode: "E_UNVERIFIED_TAPE_SPOOF" };
    }
    const isBlindOracle =
      BLIND_ORACLE_AGENTS.has(ctx.agentId) ||
      (ctx.hook === "before_sessions_spawn" && ctx.targetAgentId !== undefined && BLIND_ORACLE_AGENTS.has(ctx.targetAgentId)) ||
      ctx.agentDenyList.includes("edit") ||
      ctx.agentDenyList.includes("apply_patch") ||
      ctx.agentDenyList.includes("write");
    if (
      enforceOracleReadOnly && isBlindOracle &&
      (ctx.toolName === "edit" || ctx.toolName === "apply_patch" || ctx.toolName === "write" ||
        ((ctx.hook === "before_tool_call" || ctx.hook === "before_sessions_spawn") &&
          Array.isArray(ctx.toolArgs?.grantTools) &&
          ctx.toolArgs.grantTools.some((t) => t === "edit" || t === "apply_patch" || t === "write")))
    ) {
      return { allow: false, actionSet: 1, regime: QUARANTINE_REGIME, maskedTools: ["edit", "apply_patch", "write"], maxFractionalProbeMillionths: null, level1CueByte: 0, denyReasonCode: "E_ORACLE_EDIT_DENIED" };
    }
    if (!ctx.envelope) {
      return { allow: false, actionSet: 1, regime: QUARANTINE_REGIME, maskedTools: EXTERNAL_MUTATING_TOOLS, maxFractionalProbeMillionths: null, forceReplySignal: "REPLY_SKIP", level1CueByte: 0, denyReasonCode: "E_PARACONSISTENT_QUARANTINE" };
    }
    if (deps.wasmGate && config.enforceTwoTapeIsolation !== false) {
      try {
        deps.wasmGate.preflightStep(envelopeToWasmState(ctx.envelope));
      } catch (err) {
        if (!failClosed && !(err instanceof AbiError)) throw err;
        if (failClosed) {
          return { allow: false, actionSet: 1, regime: QUARANTINE_REGIME, maskedTools: EXTERNAL_MUTATING_TOOLS, maxFractionalProbeMillionths: null, level1CueByte: 0, denyReasonCode: "E_UNVERIFIED_TAPE_SPOOF" };
        }
        throw err;
      }
    }

    let hostRes;
    try {
      hostRes = await deps.hostClient.sealAndStep(ctx);
    } catch (err) {
      if (!failClosed) throw err;
      const isOcap = err instanceof SidecarError && err.code === "E_SIDECAR_RPC" && err.rpcCode === -32003;
      return {
        allow: false, actionSet: 1, regime: isOcap ? QUARANTINE_REGIME : HALT_REGIME, maskedTools: EXTERNAL_MUTATING_TOOLS,
        maxFractionalProbeMillionths: null, forceReplySignal: "REPLY_SKIP", level1CueByte: 0,
        denyReasonCode: isOcap ? "E_OCAP_REPLAY_OR_EXPIRED" : "E_FAIL_CLOSED_SIDECAR_DOWN",
      };
    }
    if (hostRes.regime.tag === 4 || (hostRes.regime.tag === 3 && hostRes.regime.missing === 5)) {
      return {
        allow: false, actionSet: 1, regime: hostRes.regime, maskedTools: EXTERNAL_MUTATING_TOOLS,
        maxFractionalProbeMillionths: null, forceReplySignal: "REPLY_SKIP", level1CueByte: hostRes.level1CueByte,
        denyReasonCode: hostRes.regime.tag === 4 ? "E_CORE_ALGEDONIC_HALT" : "E_CORE_QUARANTINE",
      };
    }
    if (hostRes.effectiveFde === "Both" || hostRes.effectiveFde === "Neither") {
      return { allow: false, actionSet: 1, regime: QUARANTINE_REGIME, maskedTools: EXTERNAL_MUTATING_TOOLS, maxFractionalProbeMillionths: null, forceReplySignal: "REPLY_SKIP", level1CueByte: hostRes.level1CueByte, denyReasonCode: "E_PARACONSISTENT_QUARANTINE" };
    }
    if (hostRes.actionSet === 2) {
      return { allow: false, actionSet: 2, regime: hostRes.regime, maskedTools: EXTERNAL_MUTATING_TOOLS, maxFractionalProbeMillionths: null, forceReplySignal: ctx.hook === "before_sessions_spawn" ? "ANNOUNCE_SKIP" : "REPLY_SKIP", level1CueByte: hostRes.level1CueByte };
    }
    if (hostRes.actionSet === 1) {
      return { allow: false, actionSet: 1, regime: hostRes.regime, maskedTools: EXTERNAL_MUTATING_TOOLS, maxFractionalProbeMillionths: null, forceReplySignal: "REPLY_SKIP", level1CueByte: hostRes.level1CueByte, denyReasonCode: hostRes.regime.tag === 4 ? "E_CORE_ALGEDONIC_HALT" : "E_CORE_QUARANTINE" };
    }
    if (hostRes.regime.tag === 1 && !ctx.envelope.control_tape_u.flags.reversible) {
      return { allow: false, actionSet: 1, regime: QUARANTINE_REGIME, maskedTools: EXTERNAL_MUTATING_TOOLS, maxFractionalProbeMillionths: null, level1CueByte: hostRes.level1CueByte, denyReasonCode: "E_CORE_QUARANTINE" };
    }
    return {
      allow: true, actionSet: 0, regime: hostRes.regime, maskedTools: isBlindOracle ? ["edit", "apply_patch"] : [],
      maxFractionalProbeMillionths: hostRes.regime.tag === 1 ? hostRes.regime.fraction : null, forceReplySignal: null, level1CueByte: hostRes.level1CueByte,
    };
  }

  return {
    config,
    throttle,
    evaluateHook,
    register(api: { on?: (hook: MembraneHookPoint, fn: (ctx: MembraneHookContext) => Promise<MembraneDecision>) => void }) {
      const hooks: readonly MembraneHookPoint[] = [
        "before_sessions_send", "before_sessions_spawn", "before_tool_call", "before_a2a_inbound", "before_a2a_outbound", "before_acp_dispatch", "before_node_invoke",
      ];
      for (const h of hooks) api.on?.(h, evaluateHook);
    },
  };
}

export default { id: "stochology-membrane", createStochologyMembrane, createWasmStepGate, createCognitiveThrottleGate, validatePolicyBootConfig };
