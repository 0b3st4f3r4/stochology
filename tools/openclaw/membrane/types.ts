// TypeScript contracts mirroring RFC-STOCH-ACP-001 (`StochEnvelopeV1`) & `adapter.ts` (ABI v3).
import type { Core, DiagnosisOut, Regime, StateRecord, StepTriple, Verdict } from "../../../adapters/ts/adapter.ts";

export type MembraneHookPoint =
  | "before_sessions_send"
  | "before_sessions_spawn"
  | "before_tool_call"
  | "before_a2a_inbound"
  | "before_a2a_outbound"
  | "before_acp_dispatch"
  | "before_node_invoke";

export type I64Wire = string | number;
export type FixedMarginOrMissing = string | number;
export type CoddStatus = "Known" | "ApplicableUnknown" | "Inapplicable" | "NotAskable";
export type FdePolarity = "Neither" | "True" | "False" | "Both";
export type WarrantClass = "Literature" | "Derivation";

export interface StochMetadataCarrier {
  readonly "io.stochology/v1": StochEnvelopeV1;
}

export interface StochEnvelopeV1 {
  readonly profile: "v1";
  readonly abi_version: "1" | "2" | "3";
  readonly vectors_sha256: string;
  readonly step_seq: string;
  readonly control_tape_u: {
    readonly attested: boolean;
    readonly tape_seal_hash: string;
    readonly prev_seq: string;
    readonly prev_hash: string;
    readonly valid_ts: string;
    readonly tx_ts: string;
    readonly bounds: { readonly l: I64Wire; readonly u: I64Wire; readonly n_eff: I64Wire; readonly defect: I64Wire };
    readonly capacity: { readonly c: I64Wire; readonly b: I64Wire; readonly r: I64Wire };
    readonly thresholds: { readonly accept_threshold: FixedMarginOrMissing; readonly band_width: I64Wire };
    readonly budget: { readonly limit: I64Wire; readonly elapsed: I64Wire };
    readonly clocks: { readonly tts: I64Wire; readonly ttr_eff: I64Wire; readonly clocks_missing: boolean };
    readonly flags: {
      readonly reversible: boolean;
      readonly gov_corrupt: boolean;
      readonly vital_floor_breached: boolean;
      readonly gov_floor_breached: boolean;
      readonly lethal_omission: boolean;
      readonly reopen_sealed: boolean;
      readonly basin_unverified: boolean;
      readonly divisible?: boolean;
      readonly linear?: boolean;
      readonly externally_verified_reversible?: boolean;
    };
    readonly declared: { readonly proposition: 0 | 1 | 2 | 3; readonly site: 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7; readonly step_index: number };
  };
  /** Contingency tape (skopos): strictly opaque online. */
  readonly contingency_tape_w: { readonly opaque: true; readonly seal: string; readonly outcome_digest?: string };
  readonly world_p1: {
    readonly instrument_sealed: boolean;
    readonly missing_slot: 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7;
    readonly guards: readonly FixedMarginOrMissing[];
    readonly codd_status: readonly CoddStatus[];
    readonly g_basin_attestation: {
      readonly status: "verified" | "unverified";
      readonly perimeter_id: string;
      readonly theta_basin_pre: FixedMarginOrMissing;
      readonly receiver_attestation_sig?: string;
      readonly receiver_pk?: string;
    };
  };
  readonly archive_p2: {
    readonly warrant_class: WarrantClass;
    readonly citation_ref?: string;
    readonly derivation_ref?: string;
    readonly provenance_dag_parents: readonly string[];
    readonly lfi_quarantine_flag: boolean;
    readonly fde_state: FdePolarity;
    readonly local_consistency: "Consistent" | "Contested";
    readonly claim_payload_hash: string;
  };
  readonly institution_p3: {
    readonly capability_id: string;
    readonly sandbox_intent: "Vital" | "Witness" | "Fraud" | "Edge" | "R2Attestation";
    readonly transport_delegation_cert: {
      readonly sovereign_pk: string;
      readonly transport_pk: string;
      readonly custodian_pk: string;
      readonly capability_mask: number;
      readonly delegation_seq: string;
      readonly issued_at: string;
      readonly ttl_secs: number;
      readonly sovereign_sig: string;
      readonly transport_pop_sig: string;
    };
    readonly level1_cue: {
      readonly packed_byte: number;
      readonly cues_per_sec: 0 | 1;
      readonly regime_tag: 0 | 1 | 2 | 3 | 4 | 5;
      readonly binding_axis_tag: 0 | 1 | 2 | 3;
      readonly algedonic: boolean;
      readonly codd_status_tag: 0 | 1 | 2 | 3;
    };
    readonly reopen_request?: {
      readonly prior_control_seq: string;
      readonly prior_control_hash: string;
      readonly r_same_seal: number;
      readonly escrow_deposit: string;
      readonly rationale: string;
      readonly external_forum_pk: string;
      readonly external_counter_sig: string;
    };
  };
}

export interface MembraneHookContext {
  readonly hook: MembraneHookPoint;
  readonly agentId: string;
  readonly sessionKey: string;
  readonly targetAgentId?: string;
  readonly targetSessionKey?: string;
  readonly workboardId?: string;
  readonly toolName?: string;
  readonly toolArgs?: Readonly<Record<string, unknown>>;
  readonly agentDenyList: readonly string[];
  readonly envelope?: StochEnvelopeV1;
  readonly controlSigHex?: string;
  readonly canonicalUHex?: string;
  readonly envelopeDigestHex?: string;
  readonly reversibilityAttestation?: { readonly verifier_pk: string; readonly verifier_sig: string };
  readonly nowEpochMs: bigint;
}

export type MembraneDenyCode =
  | "E_CORE_ALGEDONIC_HALT"
  | "E_CORE_QUARANTINE"
  | "E_PARACONSISTENT_QUARANTINE"
  | "E_ORACLE_EDIT_DENIED"
  | "E_OCAP_REPLAY_OR_EXPIRED"
  | "E_UNVERIFIED_TAPE_SPOOF"
  | "E_COGNITIVE_BUDGET_THROTTLED"
  | "E_FAIL_CLOSED_SIDECAR_DOWN";

export interface MembraneDecision {
  readonly allow: boolean;
  readonly actionSet: 0 | 1 | 2;
  readonly regime: Regime;
  readonly verdict?: Verdict;
  readonly maskedTools: readonly string[];
  readonly maxFractionalProbeMillionths: bigint | null;
  readonly forceReplySignal?: "REPLY_SKIP" | "ANNOUNCE_SKIP" | null;
  readonly level1CueByte: number;
  readonly denyReasonCode?: MembraneDenyCode;
}

export interface MembraneConfig {
  readonly abiVersion?: 1 | 2 | 3;
  readonly supportedAbiVersions?: readonly (1 | 2 | 3)[];
  readonly wasmPath?: string;
  readonly abiTomlPath?: string;
  readonly sidecarSocket: string;
  readonly authTokenHex?: string;
  readonly failClosed?: boolean;
  readonly maxCognitiveBitsPerSec?: number;
  readonly enforceTwoTapeIsolation?: boolean;
  readonly enforceBlindOracleReadOnly?: boolean;
}

export interface WasmStepGate {
  readonly core: Core;
  readonly abiVersion: 1n | 2n | 3n;
  preflightStep(state: StateRecord): { readonly regime: Regime; readonly actionSet: 0 | 1 | 2; readonly stepVerdict: Verdict };
  preflightSentence?(states: readonly StateRecord[]): Verdict;
  foldExPostAudit(triples: StepTriple[]): DiagnosisOut;
}

export interface HostCustodyClient {
  sealAndStep(ctx: MembraneHookContext): Promise<{
    readonly regime: Regime;
    readonly actionSet: 0 | 1 | 2;
    readonly level1CueByte: number;
    readonly effectiveFde: FdePolarity;
    readonly capabilityConsumed: boolean;
    readonly controlSealHashHex: string;
  }>;
  acceptSentence(
    envelopes: readonly (StochEnvelopeV1 & { readonly controlSigHex?: string; readonly canonicalUHex?: string; readonly envelopeDigestHex?: string })[],
    nowSecs?: bigint,
  ): Promise<Verdict>;
  epochAdvance(certJson: Readonly<Record<string, unknown>>): Promise<{ readonly acceptedEpoch: string }>;
  reconcileWitness(subjectHex: string, epoch: string, envelopes: readonly Record<string, unknown>[], custodyEpoch?: string, maxByzantine?: number): Promise<{ readonly conflicted: boolean; readonly equivocationCerts: readonly unknown[] }>;
  dtnEnqueue(bundle: Readonly<Record<string, unknown>>): Promise<{ readonly accepted: boolean }>;
  dtnPop(nowEpoch: string): Promise<Record<string, unknown> | null>;
  recordBasinReceipt(receipt: Readonly<Record<string, unknown>>): Promise<{ readonly receiptIdHex: string }>;
  submitContestation(targetSealHex: string, statementUtf8: string, signatureHex: string, meta?: { readonly issuerPkHex: string; readonly epoch: string | number; readonly deltaStatusZero?: boolean }): Promise<{ readonly verified: boolean; readonly seq?: number; readonly sealHashHex?: string }>;
  packLevel1Cue(regimeTag: number, bindingAxis: number, algedonic: boolean, coddStatus: number, cuesPerSec?: number): Promise<number>;
  diagnoseOffPath(triples: readonly StepTriple[]): Promise<DiagnosisOut>;
}

export interface CognitiveThrottleGate {
  withinThroughputCeiling(cuesPerSec: number): boolean;
  admitOperatorEscalation(params: {
    readonly senderAgentId: string;
    readonly isPhysicalAlgedonicHalt: boolean;
    readonly logLikelihoodIncrementFixed: bigint;
    readonly nowEpochMs: bigint;
  }): { readonly admitImmediate: boolean; readonly cueRatePerSec: number; readonly eCusumTriggered: boolean; readonly shedReason: "OK" | "RATE_CEILING_10BPS" | "ALLOSTATIC_HYSTERESIS_LOCK" };
}
