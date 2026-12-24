// E2E verification of `stochology-membrane`: E2E-1..E2E-4, policy fail-closed,
// and E2E-5 against live `stoch_abi.wasm` (ABI v3) + live `stoch-membrane-daemon`.
import assert from "node:assert/strict";
import { spawn } from "node:child_process";
import { createHash, generateKeyPairSync, randomBytes, sign } from "node:crypto";
import { existsSync, mkdtempSync, readFileSync, rmSync, statSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { fileURLToPath } from "node:url";
import { test } from "node:test";
import { createCognitiveThrottleGate, createStochologyMembrane, createUdsHostCustodyClient, createWasmStepGate, validatePolicyBootConfig, type StochEnvelopeV1 } from "./index.ts";

const repoRoot = fileURLToPath(new URL("../../..", import.meta.url));
const wasmPath = join(repoRoot, "target/wasm32-unknown-unknown/release/stoch_abi.wasm");
const policyPath = join(repoRoot, "tools/openclaw/templates/policy.jsonc");
const daemonBin =
  [join(repoRoot, "target/host-workspace/debug/stoch-membrane-daemon"), join(repoRoot, "crates/host-workspace/target/debug/stoch-membrane-daemon")].find(existsSync) ??
  join(repoRoot, "target/host-workspace/debug/stoch-membrane-daemon");

const rawEd25519Pk = (derSpki: Buffer): Buffer => derSpki.subarray(derSpki.length - 32);
const u64Le = (v: bigint): Buffer => { const b = Buffer.alloc(8); b.writeBigUInt64LE(v, 0); return b; };
const i64Le = (v: bigint): Buffer => { const b = Buffer.alloc(8); b.writeBigInt64LE(v, 0); return b; };

function buildDelegCert(
  sovPriv: ReturnType<typeof generateKeyPairSync>["privateKey"], sovPk: Buffer,
  trnPriv: ReturnType<typeof generateKeyPairSync>["privateKey"], trnPk: Buffer,
  custPk: Buffer, capabilityMask: number,
  seq: bigint, issuedAt: bigint, ttlSecs: number,
) {
  const payload = Buffer.concat([
    Buffer.from("STOCH_TRANSPORT_DELEG_V02", "ascii"),
    sovPk,
    trnPk,
    custPk,
    Buffer.from([capabilityMask]),
    u64Le(seq),
    u64Le(issuedAt),
    u64Le(BigInt(ttlSecs)),
  ]);
  return {
    sovereign_pk: sovPk.toString("hex"), transport_pk: trnPk.toString("hex"),
    custodian_pk: custPk.toString("hex"), capability_mask: capabilityMask,
    delegation_seq: seq.toString(), issued_at: issuedAt.toString(), ttl_secs: ttlSecs,
    sovereign_sig: sign(null, payload, sovPriv).toString("hex"),
    transport_pop_sig: sign(null, Buffer.concat([Buffer.from("STOCH_TRANSPORT_POP_V02", "ascii"), payload]), trnPriv).toString("hex"),
  };
}

function signControlV2(
  trnPriv: ReturnType<typeof generateKeyPairSync>["privateKey"],
  custPk: Buffer,
  ucanHex: string,
  validTs: bigint,
  txTs: bigint,
  uBytes: Buffer,
): string {
  const msg = Buffer.concat([
    Buffer.from("STOCH_CONTROL_TAPE_V2", "ascii"),
    custPk,
    Buffer.from(ucanHex, "hex"),
    u64Le(validTs),
    u64Le(txTs),
    uBytes,
  ]);
  return sign(null, msg, trnPriv).toString("hex");
}

function buildEnvelope(
  cert: StochEnvelopeV1["institution_p3"]["transport_delegation_cert"],
  ucanHex: string,
  fde: "True" | "Both" = "True",
  ts: { readonly validTs?: bigint; readonly txTs?: bigint } = {},
): StochEnvelopeV1 {
  const validTsStr = (ts.validTs ?? 100n).toString();
  const txTsStr = (ts.txTs ?? 100n).toString();
  return {
    profile: "v1", abi_version: "3", vectors_sha256: "00".repeat(32), step_seq: "1",
    control_tape_u: {
      attested: true, tape_seal_hash: "00".repeat(32), prev_seq: "0", prev_hash: "00".repeat(32), valid_ts: validTsStr, tx_ts: txTsStr,
      bounds: { l: "200", u: "400", n_eff: "1000", defect: "0" }, capacity: { c: "120", b: "0", r: "1000" },
      thresholds: { accept_threshold: "100000", band_width: "50000" }, budget: { limit: "1000", elapsed: "10" },
      clocks: { tts: "101", ttr_eff: "100", clocks_missing: false },
      flags: { reversible: true, gov_corrupt: false, vital_floor_breached: false, gov_floor_breached: false, lethal_omission: false, reopen_sealed: false, basin_unverified: false },
      declared: { proposition: 0, site: 0, step_index: -1 },
    },
    contingency_tape_w: { opaque: true, seal: "1" },
    world_p1: {
      instrument_sealed: true, missing_slot: 0,
      guards: ["900000", "900000", "900000", "900000", "900000", "900000", "900000"],
      codd_status: ["Known", "Known", "Known", "Known", "Known", "Known", "Known"],
      g_basin_attestation: { status: "verified", perimeter_id: "p0", theta_basin_pre: "-1" },
    },
    archive_p2: { warrant_class: "Derivation", derivation_ref: "Ch.41", provenance_dag_parents: [], lfi_quarantine_flag: false, fde_state: fde, local_consistency: "Consistent", claim_payload_hash: "00".repeat(32) },
    institution_p3: {
      capability_id: ucanHex, sandbox_intent: "Vital", transport_delegation_cert: cert,
      level1_cue: { packed_byte: 0, cues_per_sec: 1, regime_tag: 0, binding_axis_tag: 0, algedonic: false, codd_status_tag: 0 },
    },
  };
}

test("E2E-1..E2E-4 & policy fail-closed checks", async () => {
  const policyText = readFileSync(policyPath, "utf8");
  assert.equal((validatePolicyBootConfig(policyText).membrane as { enabled: boolean }).enabled, true);
  assert.throws(() => validatePolicyBootConfig(policyText.replace('"allowNonLoopbackBind": false', '"allowNonLoopbackBind": true')), /E_POLICY_FAIL_CLOSED/);
  assert.throws(() => validatePolicyBootConfig('{"membrane":{"enabled":true}}'), /E_POLICY_FAIL_CLOSED/);

  const downClient = createUdsHostCustodyClient({ socketPath: join(tmpdir(), `missing-membrane-${process.pid}.sock`), authTokenHex: "aa".repeat(32), timeoutMs: 300 });
  const membrane = createStochologyMembrane({ sidecarSocket: "/tmp/unused.sock", failClosed: true }, { hostClient: downClient });

  const e1 = await membrane.evaluateHook({ hook: "before_sessions_send", agentId: "main", sessionKey: "r1-main", agentDenyList: [], nowEpochMs: 150_000n });
  assert.equal(e1.allow, false);
  assert.equal(e1.actionSet, 1);
  assert.equal(e1.denyReasonCode, "E_PARACONSISTENT_QUARANTINE");
  assert.ok(e1.maskedTools.includes("exec") && e1.maskedTools.includes("edit"));

  for (const agentId of ["formal-auditor", "redteam-auditor", "system-1"]) {
    const e2 = await membrane.evaluateHook({ hook: "before_tool_call", agentId, sessionKey: `r1-${agentId}`, toolName: "edit", agentDenyList: ["edit", "apply_patch"], nowEpochMs: 150_000n });
    assert.equal(e2.allow, false);
    assert.equal(e2.denyReasonCode, "E_ORACLE_EDIT_DENIED");
  }

  const sov = generateKeyPairSync("ed25519");
  const trn = generateKeyPairSync("ed25519");
  const sovPk = rawEd25519Pk(sov.publicKey.export({ format: "der", type: "spki" }));
  const cert = buildDelegCert(sov.privateKey, sovPk, trn.privateKey, rawEd25519Pk(trn.publicKey.export({ format: "der", type: "spki" })), sovPk, 0x1f, 1n, 100n, 600);
  const e3 = await membrane.evaluateHook({ hook: "before_tool_call", agentId: "rust-core", sessionKey: "r1-rust", toolName: "exec", agentDenyList: [], envelope: buildEnvelope(cert, "11".repeat(32)), nowEpochMs: 150_000n });
  assert.equal(e3.allow, false);
  assert.equal(e3.denyReasonCode, "E_FAIL_CLOSED_SIDECAR_DOWN");

  const throttle = createCognitiveThrottleGate();
  assert.equal(throttle.withinThroughputCeiling(1), true);
  assert.equal(throttle.withinThroughputCeiling(2), false);
  assert.equal(throttle.admitOperatorEscalation({ senderAgentId: "system-1", isPhysicalAlgedonicHalt: false, logLikelihoodIncrementFixed: 200_000n, nowEpochMs: 1_000n }).admitImmediate, true);
  const flooded = throttle.admitOperatorEscalation({ senderAgentId: "system-1", isPhysicalAlgedonicHalt: false, logLikelihoodIncrementFixed: 200_000n, nowEpochMs: 1_100n });
  assert.equal(flooded.admitImmediate, false);
  assert.equal(flooded.shedReason, "RATE_CEILING_10BPS");
  assert.equal(throttle.admitOperatorEscalation({ senderAgentId: "ci-custody", isPhysicalAlgedonicHalt: true, logLikelihoodIncrementFixed: 0n, nowEpochMs: 1_100n }).admitImmediate, true);

  for (const leakedArgs of [
    { sEpi: "500000" },
    { nested: { s_epi: "500000" } },
    { sVital: "100000", sGov: "200000" },
    { s_vital: "100000", s_gov: "200000" },
    { exPost: true },
    { mLeontief: "100000" },
    { m_leontief: "100000" },
    { binding_mask: 2 },
    { ruin_step: 1 },
    { terminal_reserve: 40 },
    { ex_post: true },
    { SEpi: "500000" },
    { s_EPI: "500000" },
    { note: '{"s_epi":"500000","binding_axis":2}' },
    { note: JSON.stringify(JSON.stringify({ mLeontief: "100000" })) },
    Object.create({ nested: { sEpi: "500000" } }),
    { bag: new Map([["k", { sGov: "1" }]]) },
    Object.defineProperty({}, "hidden", { value: { sEpi: "1" }, enumerable: false }),
    Object.defineProperty({}, "payload", { get: () => ({ sEpi: "500000" }), enumerable: true }),
    new (class { get diag() { return { sEpi: "500000" }; } })(),
    { ok: 1, toJSON() { return { sEpi: "500000" }; } },
    { raw: Buffer.from('{"s_epi":"500000"}') },
    { raw: new Uint8Array([123]) },
    { raw: new ArrayBuffer(8) },
    { note: '{"\\u0073_epi":"500000","p":"' + "a".repeat(262_200) + '"}' },
    { note: 'log: {"\\u0073_epi":"500000"}' },
    { note: 'log: {"' + "_".repeat(30) + 's_epi":"500000"}' },
    { note: 'log: {\\"s_epi\\":\\"500000\\"}' },
    { note: "log: {" + "\\".repeat(64) + '"s_epi":"500000"}' },
    { note: "log: {" + '"' + "\\".repeat(64) + 'u0073_epi":"500000"}' },
    { items: Object.assign([1, 2], { sEpi: "500000" }) },
    { p: new Proxy({}, { ownKeys: () => [] }) },
  ]) {
    const blocked = await membrane.evaluateHook({ hook: "before_tool_call", agentId: "main", sessionKey: "r1-main", toolName: "exec", toolArgs: leakedArgs, agentDenyList: [], nowEpochMs: 150_000n });
    assert.equal(blocked.allow, false);
    assert.equal(blocked.denyReasonCode, "E_UNVERIFIED_TAPE_SPOOF");
  }
  const benign = await membrane.evaluateHook({ hook: "before_tool_call", agentId: "main", sessionKey: "r1-main", toolName: "exec", toolArgs: { command: "echo ok", note: "ordinary payload", slashes: "\\".repeat(20_000) + "a", items: [1, "two"], nullProto: Object.assign(Object.create(null), { ok: true }) }, agentDenyList: [], nowEpochMs: 150_000n });
  assert.equal(benign.denyReasonCode, "E_PARACONSISTENT_QUARANTINE");
});

function canonicalStateBytes(env: StochEnvelopeV1): Buffer {
  const u = env.control_tape_u;
  return Buffer.from(JSON.stringify({
    state: {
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
    },
    claim: {
      fde_state: env.archive_p2.fde_state,
      local_consistency: env.archive_p2.local_consistency,
      codd_status: env.world_p1.codd_status[0] ?? "Known",
      ...((env.world_p1.codd_status[0] ?? "Known") === "Known" ? { codd_value: "1" } : {}),
    },
  }));
}

function canonicalSentenceBytes(env: StochEnvelopeV1): Buffer {
  const u = env.control_tape_u;
  return Buffer.from(JSON.stringify({
    sentence: {
      l: u.bounds.l, u: u.bounds.u, n_eff: u.bounds.n_eff, defect: u.bounds.defect,
      c: u.capacity.c, b: u.capacity.b, r: u.capacity.r, guards: env.world_p1.guards,
      accept_threshold: u.thresholds.accept_threshold, band_width: u.thresholds.band_width,
      budget: u.budget.limit, elapsed: u.budget.elapsed, proposition: u.declared.proposition,
      site: u.declared.site, step_index: u.declared.step_index, reopen_sealed: u.flags.reopen_sealed,
    },
    claim: {
      fde_state: env.archive_p2.fde_state,
      local_consistency: env.archive_p2.local_consistency,
      codd_status: env.world_p1.codd_status[0] ?? "Known",
      ...((env.world_p1.codd_status[0] ?? "Known") === "Known" ? { codd_value: "1" } : {}),
    },
  }));
}

function signReversibilityV1(
  techPriv: ReturnType<typeof generateKeyPairSync>["privateKey"],
  custPk: Buffer,
  techPk: Buffer,
  envDigest: Buffer,
  validTs: bigint,
  txTs: bigint,
): string {
  const msg = Buffer.concat([
    Buffer.from("STOCH_REVERSIBILITY_ATTEST_V1", "ascii"),
    custPk,
    techPk,
    envDigest,
    u64Le(validTs),
    u64Le(txTs),
  ]);
  return sign(null, msg, techPriv).toString("hex");
}

test("E2E-5: Live WASM ABI v3 preflight + Live Rust stoch-membrane-daemon over 0600 UDS", async () => {
  const dir = mkdtempSync(join(tmpdir(), "stoch-oc-e2e-"));
  const sockPath = join(dir, "run/stoch-membrane.sock");
  const tokenHex = randomBytes(32).toString("hex");
  const [grp, cust, sov, trn, rec, tech, coll] = [0, 1, 2, 3, 4, 5, 6].map(() => generateKeyPairSync("ed25519"));
  const [grpPk, custPk, sovPk, trnPk, recPk, techPk, collPk] = [grp, cust, sov, trn, rec, tech, coll].map((k) => rawEd25519Pk(k.publicKey.export({ format: "der", type: "spki" })));

  const daemon = spawn(daemonBin, [], {
    env: {
      ...process.env,
      STOCH_MEMBRANE_DB: join(dir, "custody.redb"),
      STOCH_MEMBRANE_SOCK: sockPath,
      STOCH_MEMBRANE_MAC_KEY_HEX: randomBytes(32).toString("hex"),
      STOCH_MEMBRANE_TOKEN_HEX: tokenHex,
      STOCH_MEMBRANE_GROUP_VK_HEX: grpPk.toString("hex"),
      STOCH_MEMBRANE_CUSTODIAN_PK_HEX: custPk.toString("hex"),
      STOCH_MEMBRANE_TECH_VERIFIER_PK_HEX: techPk.toString("hex"),
      STOCH_MEMBRANE_COLL_CERTIFIER_PK_HEX: collPk.toString("hex"),
      STOCH_MEMBRANE_ATTESTED_SOVEREIGNS_HEX: sovPk.toString("hex"),
      STOCH_MEMBRANE_COMMUNITY_ISSUERS_HEX: recPk.toString("hex"),
    },
    stdio: ["ignore", "ignore", "pipe"],
  });

  const wasmGate = createWasmStepGate(new Uint8Array(readFileSync(wasmPath)), 3n);
  const hostClient = createUdsHostCustodyClient({ socketPath: sockPath, authTokenHex: tokenHex, timeoutMs: 5000 });
  const membrane = createStochologyMembrane({ sidecarSocket: sockPath, abiVersion: 3, failClosed: true }, { wasmGate, hostClient });

  try {
    for (let i = 0; i < 100 && !existsSync(sockPath); i += 1) await new Promise((r) => setTimeout(r, 25));
    assert.equal(statSync(sockPath).mode & 0o777, 0o600);

    const nowSec = BigInt(Math.floor(Date.now() / 1000));
    const validTs = nowSec - 20n;
    const txTs = nowSec - 10n;
    const expiresAt = nowSec + 600n;
    const issuedAt = nowSec - 30n;
    const nowEpochMs = nowSec * 1000n;
    const tsOpts = { validTs, txTs };

    const recordValidBasin = async (envDigest: Buffer, stepSeq: bigint) => {
      const receiptId = randomBytes(32);
      const baseReceipt = {
        receipt_id: receiptId.toString("hex"), step_seq: stepSeq.toString(), issuer_pk: recPk.toString("hex"),
        fpic_granted: true, delta_status_zero: true, envelope_digest: envDigest.toString("hex"),
        valid_ts: validTs.toString(), tx_ts: txTs.toString(), expires_at_ts: expiresAt.toString(), theta_basin_millionths: 500_000,
      };
      if (stepSeq === 1n) {
        await assert.rejects(() => hostClient.recordBasinReceipt({ ...baseReceipt, issuer_sig: "11".repeat(64) }), /E_SIDECAR_RPC/);
      }
      const basinPreimage = Buffer.concat([Buffer.from("stoch-custody/basin-receipt/v2", "ascii"), custPk, receiptId, u64Le(stepSeq), recPk, Buffer.from([1, 1]), envDigest, u64Le(validTs), u64Le(txTs), u64Le(expiresAt), i64Le(500_000n)]);
      const recRes = await hostClient.recordBasinReceipt({ ...baseReceipt, issuer_sig: sign(null, basinPreimage, rec.privateKey).toString("hex") });
      assert.equal(recRes.receiptIdHex, receiptId.toString("hex"));
    };

    const cert1 = buildDelegCert(sov.privateKey, sovPk, trn.privateKey, trnPk, custPk, 0x1f, 1n, issuedAt, 600);
    const okEnv = buildEnvelope(cert1, "a1".repeat(32), "True", tsOpts);
    const okUBytes = canonicalStateBytes(okEnv);
    const okDigest = createHash("sha256").update(okUBytes).digest();
    await recordValidBasin(okDigest, 1n);

    const ok = await membrane.evaluateHook({ hook: "before_tool_call", agentId: "rust-core", sessionKey: "r1-rust", toolName: "exec", agentDenyList: [], envelope: okEnv, controlSigHex: signControlV2(trn.privateKey, custPk, "a1".repeat(32), validTs, txTs, okUBytes), canonicalUHex: okUBytes.toString("hex"), envelopeDigestHex: okDigest.toString("hex"), nowEpochMs });
    assert.equal(ok.allow, true, JSON.stringify(ok, (_, v) => (typeof v === "bigint" ? v.toString() : v)));
    assert.equal(ok.actionSet, 0);

    const cert2 = buildDelegCert(sov.privateKey, sovPk, trn.privateKey, trnPk, custPk, 0x1f, 2n, issuedAt, 600);
    const replayEnv = buildEnvelope(cert2, "a1".repeat(32), "True", tsOpts);
    const replay = await membrane.evaluateHook({ hook: "before_tool_call", agentId: "rust-core", sessionKey: "r1-rust", toolName: "exec", agentDenyList: [], envelope: replayEnv, controlSigHex: signControlV2(trn.privateKey, custPk, "a1".repeat(32), validTs, txTs, okUBytes), canonicalUHex: okUBytes.toString("hex"), envelopeDigestHex: okDigest.toString("hex"), nowEpochMs });
    assert.equal(replay.allow, false);
    assert.equal(replay.denyReasonCode, "E_OCAP_REPLAY_OR_EXPIRED");

    const cert3 = buildDelegCert(sov.privateKey, sovPk, trn.privateKey, trnPk, custPk, 0x1f, 3n, issuedAt, 600);
    const cert4 = buildDelegCert(sov.privateKey, sovPk, trn.privateKey, trnPk, custPk, 0x1f, 4n, issuedAt, 600);
    const sEnv1 = buildEnvelope(cert3, "a3".repeat(32), "True", tsOpts);
    const sBytes1 = canonicalSentenceBytes(sEnv1);
    const sDig1 = createHash("sha256").update(sBytes1).digest();
    await recordValidBasin(sDig1, 2n);
    const sEnv2 = buildEnvelope(cert4, "a4".repeat(32), "Both", tsOpts);
    const sBytes2 = canonicalSentenceBytes(sEnv2);
    const sDig2 = createHash("sha256").update(sBytes2).digest();
    await recordValidBasin(sDig2, 3n);
    const sVerdict = await hostClient.acceptSentence([
      { ...sEnv1, controlSigHex: signControlV2(trn.privateKey, custPk, "a3".repeat(32), validTs, txTs, sBytes1), canonicalUHex: sBytes1.toString("hex"), envelopeDigestHex: sDig1.toString("hex") },
      { ...sEnv2, controlSigHex: signControlV2(trn.privateKey, custPk, "a4".repeat(32), validTs, txTs, sBytes2), canonicalUHex: sBytes2.toString("hex"), envelopeDigestHex: sDig2.toString("hex") },
    ], nowSec);
    assert.equal(sVerdict.tag, 3);

    const cSeal = randomBytes(32);
    const cStmt = "frontline contestation";
    const cSig = sign(null, Buffer.concat([Buffer.from("stoch-host/contestation/v2", "ascii"), custPk, recPk, u64Le(2n), cSeal, Buffer.from([1]), Buffer.from(cStmt)]), rec.privateKey);
    const cRes = await hostClient.submitContestation(cSeal.toString("hex"), cStmt, cSig.toString("hex"), { issuerPkHex: recPk.toString("hex"), epoch: 2 });
    assert.equal(cRes.verified, true);
    assert.equal(cRes.seq, 1);

    assert.equal(await hostClient.packLevel1Cue(4, 2, true, 0, 1) > 0, true);
    await assert.rejects(() => hostClient.packLevel1Cue(0, 0, false, 0, 2), /E_SIDECAR_RPC/);

    const diag = wasmGate.foldExPostAudit([{ sEpi: 800_000n, sVital: 600_000n, sGov: 700_000n, thetaBasin: 500_000n, absorbed: 0, reserve: 10 }]);
    const leaked = await membrane.evaluateHook({ hook: "before_tool_call", agentId: "main", sessionKey: "r1-main", toolName: "exec", toolArgs: { diag }, agentDenyList: [], nowEpochMs });
    assert.equal(leaked.denyReasonCode, "E_UNVERIFIED_TAPE_SPOOF");
    assert.equal((await membrane.evaluateHook({ hook: "before_sessions_spawn", agentId: "main", targetAgentId: "formal-auditor", sessionKey: "r1-main", toolArgs: { grantTools: ["write"] }, agentDenyList: ["write"], nowEpochMs })).denyReasonCode, "E_ORACLE_EDIT_DENIED");
    assert.equal((await membrane.evaluateHook({ hook: "before_tool_call", agentId: "main", sessionKey: "r1-main", toolName: "exec", toolArgs: { raw: { binding_axis: 1 } }, agentDenyList: [], nowEpochMs })).denyReasonCode, "E_UNVERIFIED_TAPE_SPOOF");

    const badEnv = buildEnvelope(cert1, "a9".repeat(32), "True", tsOpts);
    (badEnv.control_tape_u.bounds as { l: string }).l = "not_int";
    assert.equal((await membrane.evaluateHook({ hook: "before_tool_call", agentId: "rust-core", sessionKey: "r1-rust", toolName: "exec", agentDenyList: [], envelope: badEnv, nowEpochMs })).denyReasonCode, "E_UNVERIFIED_TAPE_SPOOF");

    const cert5 = buildDelegCert(sov.privateKey, sovPk, trn.privateKey, trnPk, custPk, 0x1f, 5n, issuedAt, 600);
    const probeEnv = buildEnvelope(cert5, "a5".repeat(32), "True", tsOpts);
    (probeEnv.control_tape_u.bounds as { l: string }).l = "0";
    (probeEnv.control_tape_u.bounds as { u: string }).u = "1400";
    (probeEnv.control_tape_u.capacity as { c: string }).c = "400";
    (probeEnv.control_tape_u.flags as { divisible?: boolean; linear?: boolean; externally_verified_reversible?: boolean }).divisible = true;
    (probeEnv.control_tape_u.flags as { divisible?: boolean; linear?: boolean; externally_verified_reversible?: boolean }).linear = true;
    (probeEnv.control_tape_u.flags as { divisible?: boolean; linear?: boolean; externally_verified_reversible?: boolean }).externally_verified_reversible = true;
    const probeUBytes = canonicalStateBytes(probeEnv);
    const probeDig = createHash("sha256").update(probeUBytes).digest();
    await recordValidBasin(probeDig, 4n);
    const probeDecision = await membrane.evaluateHook({
      hook: "before_tool_call", agentId: "rust-core", sessionKey: "r1-rust", toolName: "exec", agentDenyList: [],
      envelope: probeEnv,
      controlSigHex: signControlV2(trn.privateKey, custPk, "a5".repeat(32), validTs, txTs, probeUBytes),
      canonicalUHex: probeUBytes.toString("hex"),
      envelopeDigestHex: probeDig.toString("hex"),
      reversibilityAttestation: { verifier_pk: techPk.toString("hex"), verifier_sig: signReversibilityV1(tech.privateKey, custPk, techPk, probeDig, validTs, txTs) },
      nowEpochMs,
    });
    assert.equal(probeDecision.allow, true);
    assert.equal(probeDecision.maxFractionalProbeMillionths, 714_285n);

    const cert6 = buildDelegCert(sov.privateKey, sovPk, trn.privateKey, trnPk, custPk, 0x1f, 6n, issuedAt, 600);
    const haltGlutEnv = buildEnvelope(cert6, "a6".repeat(32), "Both", tsOpts);
    (haltGlutEnv.control_tape_u.clocks as { tts: string }).tts = "100";
    const haltUBytes = canonicalStateBytes(haltGlutEnv);
    const haltDig = createHash("sha256").update(haltUBytes).digest();
    await recordValidBasin(haltDig, 5n);
    const haltGlutDecision = await membrane.evaluateHook({ hook: "before_tool_call", agentId: "rust-core", sessionKey: "r1-rust", toolName: "exec", agentDenyList: [], envelope: haltGlutEnv, controlSigHex: signControlV2(trn.privateKey, custPk, "a6".repeat(32), validTs, txTs, haltUBytes), canonicalUHex: haltUBytes.toString("hex"), envelopeDigestHex: haltDig.toString("hex"), nowEpochMs });
    assert.equal(haltGlutDecision.denyReasonCode, "E_CORE_ALGEDONIC_HALT");

    const offDiag = await hostClient.diagnoseOffPath([{ sEpi: 800_000n, sVital: 600_000n, sGov: 700_000n, thetaBasin: 500_000n, absorbed: 0, reserve: 10 }]);
    assert.equal(offDiag.bindingAxis, 2);
  } finally {
    wasmGate.core.close();
    if (daemon.exitCode === null && daemon.signalCode === null) {
      const closed = new Promise((resolve) => daemon.once("close", resolve));
      daemon.kill("SIGTERM");
      await closed;
    }
    rmSync(dir, { recursive: true, force: true });
  }
});
