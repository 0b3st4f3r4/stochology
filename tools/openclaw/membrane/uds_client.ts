// Zero-dependency UDS (0600) JSON-RPC 2.0 client matching `stoch-membrane-daemon` 1:1.
import { createHash } from "node:crypto";
import net from "node:net";
import { decodeRegime, decodeVerdict, type StepTriple, type Verdict } from "../../../adapters/ts/adapter.ts";
import type { HostCustodyClient, MembraneHookContext, StochEnvelopeV1 } from "./types.ts";

export class SidecarError extends Error {
  readonly code: "E_FAIL_CLOSED_SIDECAR_DOWN" | "E_SIDECAR_RPC";
  readonly rpcCode: number | null;
  constructor(code: "E_FAIL_CLOSED_SIDECAR_DOWN" | "E_SIDECAR_RPC", message: string, rpcCode: number | null = null) {
    super(`${code}: ${message}`);
    this.name = "SidecarError";
    this.code = code;
    this.rpcCode = rpcCode;
  }
}

export interface UdsClientOptions {
  readonly socketPath: string;
  readonly authTokenHex: string;
  readonly timeoutMs?: number;
}

const bigintReplacer = (_key: string, value: unknown): unknown => (typeof value === "bigint" ? value.toString() : value);

function envelopeStatePayload(env: StochEnvelopeV1): Record<string, unknown> {
  const u = env.control_tape_u;
  return {
    l: u.bounds.l, u: u.bounds.u, n_eff: u.bounds.n_eff, defect: u.bounds.defect,
    c: u.capacity.c, b: u.capacity.b, r: u.capacity.r, tts: u.clocks.tts, ttr_eff: u.clocks.ttr_eff,
    accept_threshold: u.thresholds.accept_threshold, band_width: u.thresholds.band_width,
    instrument_sealed: env.world_p1.instrument_sealed, missing_slot: env.world_p1.missing_slot, guards: env.world_p1.guards,
    reversible: u.flags.reversible, vital_floor_breached: u.flags.vital_floor_breached,
    gov_floor_breached: u.flags.gov_floor_breached, gov_corrupt: u.flags.gov_corrupt,
    lethal_omission: u.flags.lethal_omission, reopen_sealed: u.flags.reopen_sealed,
    clocks_missing: u.clocks.clocks_missing, basin_unverified: u.flags.basin_unverified,
    ...(u.flags.divisible !== undefined ? { divisible: u.flags.divisible } : {}),
    ...(u.flags.linear !== undefined ? { linear: u.flags.linear } : {}),
    ...(u.flags.externally_verified_reversible !== undefined ? { externally_verified_reversible: u.flags.externally_verified_reversible } : {}),
  };
}

function envelopeSentencePayload(env: StochEnvelopeV1): Record<string, unknown> {
  const u = env.control_tape_u;
  return {
    l: u.bounds.l, u: u.bounds.u, n_eff: u.bounds.n_eff, defect: u.bounds.defect,
    c: u.capacity.c, b: u.capacity.b, r: u.capacity.r, guards: env.world_p1.guards,
    accept_threshold: u.thresholds.accept_threshold, band_width: u.thresholds.band_width,
    budget: u.budget.limit, elapsed: u.budget.elapsed, proposition: u.declared.proposition,
    site: u.declared.site, step_index: u.declared.step_index, reopen_sealed: u.flags.reopen_sealed,
  };
}

function encodeEnvelopeStepParams(env: StochEnvelopeV1, controlSigHex: string, canonicalUHex: string, envelopeDigestHex: string) {
  const u = env.control_tape_u;
  return {
    cert: env.institution_p3.transport_delegation_cert, control_sig: controlSigHex, canonical_u_hex: canonicalUHex,
    ucan_cid: env.institution_p3.capability_id, envelope_digest: envelopeDigestHex,
    valid_ts: u.valid_ts, tx_ts: u.tx_ts,
    sandbox_intent: env.institution_p3.sandbox_intent,
    claim: {
      fde_state: env.archive_p2.fde_state,
      local_consistency: env.archive_p2.local_consistency,
      codd_status: env.world_p1.codd_status[0] ?? "Known",
      ...((env.world_p1.codd_status[0] ?? "Known") === "Known" ? { codd_value: "1" } : {}),
    },
  };
}

export function createUdsHostCustodyClient(options: UdsClientOptions): HostCustodyClient {
  const timeoutMs = options.timeoutMs ?? 5000;
  let nextId = 1;

  const callRpc = async <T>(method: string, params: Record<string, unknown>): Promise<T> => {
    const line = JSON.stringify({ jsonrpc: "2.0", id: nextId++, method, params: { auth_token: options.authTokenHex, ...params } }, bigintReplacer);
    return await new Promise<T>((resolve, reject) => {
      let settled = false;
      const sock = net.createConnection({ path: options.socketPath });
      const chunks: Buffer[] = [];
      const timer = setTimeout(() => {
        if (!settled) { settled = true; sock.destroy(); reject(new SidecarError("E_FAIL_CLOSED_SIDECAR_DOWN", `UDS timeout after ${timeoutMs}ms on ${method}`)); }
      }, timeoutMs);
      sock.on("connect", () => { sock.end(`${line}\n`); });
      sock.on("data", (buf) => { chunks.push(buf); });
      sock.on("error", (err) => {
        if (!settled) { settled = true; clearTimeout(timer); sock.destroy(); reject(new SidecarError("E_FAIL_CLOSED_SIDECAR_DOWN", err.message)); }
      });
      sock.on("end", () => {
        if (settled) return;
        settled = true;
        clearTimeout(timer);
        const text = Buffer.concat(chunks).toString("utf8").trim();
        if (!text) { reject(new SidecarError("E_FAIL_CLOSED_SIDECAR_DOWN", "empty UDS response")); return; }
        let parsed: { result?: T; error?: { code?: number; message?: string } };
        try { parsed = JSON.parse(text); } catch (err) { reject(new SidecarError("E_FAIL_CLOSED_SIDECAR_DOWN", `invalid JSON: ${String(err)}`)); return; }
        if (parsed.error) { reject(new SidecarError("E_SIDECAR_RPC", parsed.error.message ?? "sidecar JSON-RPC error", parsed.error.code ?? -32000)); return; }
        resolve(parsed.result as T);
      });
    });
  };

  const resolveEnvCrypto = (env: StochEnvelopeV1, extra?: { controlSigHex?: string; canonicalUHex?: string; envelopeDigestHex?: string }) => {
    const canonicalUHex = extra?.canonicalUHex ?? Buffer.from(JSON.stringify(env.control_tape_u)).toString("hex");
    const controlSigHex = extra?.controlSigHex ?? "00".repeat(64);
    const envelopeDigestHex = extra?.envelopeDigestHex ?? createHash("sha256").update(Buffer.from(canonicalUHex, "hex")).digest("hex");
    return { canonicalUHex, controlSigHex, envelopeDigestHex };
  };

  return {
    async sealAndStep(ctx: MembraneHookContext) {
      if (!ctx.envelope) throw new SidecarError("E_SIDECAR_RPC", "sealAndStep requires ctx.envelope", -32602);
      const { canonicalUHex, controlSigHex, envelopeDigestHex } = resolveEnvCrypto(ctx.envelope, ctx);
      const res = await callRpc<{
        regime_tag: number;
        payload_0: string | number;
        payload_1: number;
        effective_fde: "Neither" | "True" | "False" | "Both";
        action_set: 0 | 1 | 2;
        level1_cue_byte: number;
        seal_hash: string;
      }>(
        "membrane.seal_and_step",
        {
          ...encodeEnvelopeStepParams(ctx.envelope, controlSigHex, canonicalUHex, envelopeDigestHex),
          state: envelopeStatePayload(ctx.envelope),
          ...(ctx.reversibilityAttestation ? { reversibility_attestation: ctx.reversibilityAttestation } : {}),
        },
      );
      return {
        regime: decodeRegime(res.regime_tag, BigInt(res.payload_0), res.payload_1),
        actionSet: res.action_set, level1CueByte: res.level1_cue_byte, effectiveFde: res.effective_fde,
        capabilityConsumed: true, controlSealHashHex: res.seal_hash,
      };
    },
    async acceptSentence(envelopes, _nowSecs = 0n): Promise<Verdict> {
      const steps = envelopes.map((env) => {
        const { canonicalUHex, controlSigHex, envelopeDigestHex } = resolveEnvCrypto(env, env);
        return { ...encodeEnvelopeStepParams(env, controlSigHex, canonicalUHex, envelopeDigestHex), sentence: envelopeSentencePayload(env) };
      });
      const res = await callRpc<{ verdict_tag: number; proposition: number; site: number; margin: string | number; at_step: string | number; reason: number }>(
        "membrane.accept_sentence",
        { steps },
      );
      return decodeVerdict(res.verdict_tag, {
        proposition: res.proposition, site: res.site, margin: BigInt(res.margin), atStep: BigInt(res.at_step),
        reason:
          res.verdict_tag === 3 && (res.reason === 0 || res.reason === 7 || res.reason === 8 || res.reason === 9)
            ? 1
            : res.reason,
      });
    },
    async epochAdvance(certJson) {
      const res = await callRpc<{ accepted_epoch: string }>("membrane.epoch_advance", certJson);
      return { acceptedEpoch: String(res.accepted_epoch) };
    },
    async reconcileWitness(subjectHex, epoch, envelopes, custodyEpoch = epoch, maxByzantine = 0) {
      const res = await callRpc<{ conflicted: boolean; discards_count: number }>("membrane.reconcile_witness", { subject: subjectHex, epoch, custody_epoch: custodyEpoch, max_byzantine: maxByzantine, envelopes });
      return { conflicted: res.conflicted, equivocationCerts: [] };
    },
    async dtnEnqueue(bundle) {
      return { accepted: (await callRpc<{ accepted: boolean }>("membrane.dtn_enqueue", bundle)).accepted };
    },
    async dtnPop(nowEpoch) {
      return await callRpc<Record<string, unknown> | null>("membrane.dtn_pop", { now_secs: nowEpoch });
    },
    async recordBasinReceipt(receipt) {
      return { receiptIdHex: (await callRpc<{ receipt_id: string }>("membrane.record_basin_receipt", receipt)).receipt_id };
    },
    async submitContestation(targetSealHex, statementUtf8, signatureHex, meta) {
      if (!meta) throw new SidecarError("E_SIDECAR_RPC", "submitContestation requires issuerPkHex & epoch", -32602);
      return await callRpc<{ verified: boolean; seq: number; seal_hash: string }>("membrane.submit_contestation", {
        issuer_pk: meta.issuerPkHex, epoch: meta.epoch, target_seal_hash: targetSealHex,
        delta_status_zero: meta.deltaStatusZero ?? true, statement: statementUtf8, signature: signatureHex,
      });
    },
    async packLevel1Cue(regimeTag, bindingAxis, algedonic, coddStatus, cuesPerSec = 1) {
      return (await callRpc<{ packed_byte: number }>("membrane.pack_level1_cue", { cues_per_sec: cuesPerSec, regime_tag: regimeTag, binding_axis_tag: bindingAxis, algedonic, codd_status_tag: coddStatus })).packed_byte;
    },
    async diagnoseOffPath(triples: readonly StepTriple[]) {
      const res = await callRpc<{ binding_axis: number; absorbed: boolean; theta_basin: string | number }>("membrane.diagnose_off_path", {
        triples: triples.map((t) => ({ s_epi: t.sEpi, s_vital: t.sVital, s_gov: t.sGov, theta_basin: t.thetaBasin, absorbed: t.absorbed !== 0, reserve: t.reserve })),
      });
      return Object.freeze({ bindingAxis: res.binding_axis, bindingMask: 0, absorbed: res.absorbed ? 1 : 0, sEpi: -1n, sVital: -1n, sGov: -1n, ruinStep: -1n, terminalReserve: -1n, thetaBasin: BigInt(res.theta_basin) });
    },
  };
}
