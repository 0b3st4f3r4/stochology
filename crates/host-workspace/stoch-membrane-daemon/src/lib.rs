//! Local Unix Domain Socket (UDS) JSON-RPC 2.0 sidecar daemon (`membrane.*`)
//! bridging OpenClaw Gateway hooks with `stoch-host`, `stoch-custody`, `stoch-crdt`,
//! and `stoch-core` without adding external runtime or serialization dependencies.

#![deny(unsafe_code)]
#![deny(missing_docs)]
#![deny(clippy::float_arithmetic)]
#![forbid(clippy::cast_possible_truncation)]

use std::collections::BTreeMap;
use std::fs;
use std::io::{BufRead, BufReader, Read, Write};
use std::os::unix::fs::PermissionsExt;
use std::os::unix::net::{UnixListener, UnixStream};
use std::path::Path;
use std::sync::atomic::{AtomicUsize, Ordering};
use std::sync::Mutex;
use std::time::Duration;

use stoch_core::{
    accept_sentence, step, Assessment, AxialReadings, AxisReading, Bounds, Budget, Capacity,
    ContingencyTape, ControlTape, Declared, DiagnosisFold, Guards, Instrument, MissingSlot,
    Params, Proposition, Regime, Score, Sentence, SevenReadings, Site, StepReading, Thresholds,
    Verdict, SCALE,
};
use stoch_crdt::{
    BundlePriority, EpochTransitionCert, LeontiefEpochState, RehabLattice, SignedWitness,
    SpentCapabilities,
};
use stoch_custody::{BasinAttestationInput, ContestationLogInput, CustodyLedger};
use stoch_host::config::OcapPolicyConfig;
use stoch_host::disclosure::{
    AlgedonicDispatcher, BindingAxisTag, CoddStatusTag, Level1Cue, RegimeTag,
};
use stoch_host::epoch_gate::advance_epoch_verified;
use stoch_host::governance::ContestationRecord;
use stoch_host::metrics::LockFreeMetrics;
use stoch_host::ocap::TransportDelegationCert;
use stoch_host::paraconsistent::{accept_tx_with_claim, step_with_claim, ParaconsistentVerdict};
use stoch_host::verified_state::{StateInputs, VerifiedControlEnvelope, VerifiedStateBuilder};
use stoch_host::witness_gate::{reconcile_verified_witnesses, AuthenticatedWitnessEnvelope};
use stoch_host::{HostError, RetrospectiveAudit};
use stoch_math::paraconsistent::{FdeState, Filter1Claim, LocalConsistency};
use stoch_math::CoddValue;

/// All ten unified JSON-RPC `membrane.*` methods supported by the sidecar.
pub const MEMBRANE_METHODS: [&str; 10] = [
    "membrane.seal_and_step",
    "membrane.accept_sentence",
    "membrane.epoch_advance",
    "membrane.reconcile_witness",
    "membrane.dtn_enqueue",
    "membrane.dtn_pop",
    "membrane.record_basin_receipt",
    "membrane.submit_contestation",
    "membrane.pack_level1_cue",
    "membrane.diagnose_off_path",
];

/// Stateful sidecar service orchestrating custody, OCap, CRDT gossip, and core gating.
pub struct MembraneDaemonState {
    /// Durable bitemporal `redb` ledger (`CONTROL_TAPE`, `SPENT_UCANS`, `BASIN_RECEIPTS`, ...).
    pub ledger: CustodyLedger,
    /// Replicated CRDT set of spent single-use 32-byte capabilities.
    pub spent_caps: SpentCapabilities,
    /// OCap policy bounds (e.g. `max_transport_deleg_ttl_secs`).
    pub policy: OcapPolicyConfig,
    /// Two-track algedonic dispatcher (`10 bits/s` + `FixedECusum` + `PhysicalSentinel` reserve).
    pub dispatcher: AlgedonicDispatcher<Vec<u8>>,
    /// Authenticated per-peer rehabilitation registry.
    pub rehab_registry: BTreeMap<[u8; 32], RehabLattice>,
    /// Current certified CRDT epoch summary.
    pub epoch_state: LeontiefEpochState,
    /// Lock-free operational metrics.
    pub metrics: LockFreeMetrics,
    /// Active group / quorum verifying key for epoch certificates.
    pub group_vk: [u8; 32],
    /// Local custodian verifying key (`issuer_pk != custodian_pk` enforced on external receipts).
    pub custodian_pk: [u8; 32],
    /// Constant-time checked 32-byte IPC session token.
    session_token: [u8; 32],
}

impl MembraneDaemonState {
    /// Initializes daemon state over an opened [`CustodyLedger`].
    pub fn new(
        ledger: CustodyLedger,
        policy: OcapPolicyConfig,
        group_vk: [u8; 32],
        custodian_pk: [u8; 32],
        session_token: [u8; 32],
    ) -> Result<Self, HostError> {
        policy.validate()?;
        Ok(Self {
            ledger,
            spent_caps: SpentCapabilities::new(),
            policy,
            dispatcher: AlgedonicDispatcher::new(64, 32, 8, 16, 1, 2_000_000)?,
            rehab_registry: BTreeMap::new(),
            epoch_state: LeontiefEpochState::new(0, SCALE, SCALE, SCALE),
            metrics: LockFreeMetrics::new(),
            group_vk,
            custodian_pk,
            session_token,
        })
    }

    fn verify_token(&self, token_hex: &str) -> bool {
        let Ok(provided) = decode_hex::<32>(token_hex) else {
            return false;
        };
        let mut diff = 0_u8;
        for i in 0..32 {
            diff |= provided[i] ^ self.session_token[i];
        }
        diff == 0
    }

    /// Dispatches one single-line JSON-RPC 2.0 request and returns a compact JSON-RPC response line.
    pub fn dispatch_json_rpc_line(&mut self, line: &str) -> String {
        let Ok(root) = parse_json(line) else {
            return json_err("null", -32700, "Parse error");
        };
        let JsonVal::Object(ref obj) = root else {
            return json_err("null", -32600, "Invalid Request");
        };
        let id_raw = obj
            .get("id")
            .map_or_else(|| "null".to_string(), JsonVal::to_json_string);
        let Some(JsonVal::Str(method)) = obj.get("method") else {
            return json_err(&id_raw, -32600, "Missing method");
        };
        let Some(JsonVal::Object(params)) = obj.get("params") else {
            return json_err(&id_raw, -32602, "Params must be a JSON object");
        };
        let Some(JsonVal::Str(token_hex)) = params.get("auth_token") else {
            return json_err(&id_raw, -32001, "Missing auth_token");
        };
        if !self.verify_token(token_hex) {
            return json_err(&id_raw, -32001, "Unauthorized auth_token");
        }

        match self.dispatch_method(method, params) {
            Ok(result_json) => format!("{{\"jsonrpc\":\"2.0\",\"id\":{id_raw},\"result\":{result_json}}}"),
            Err((code, msg)) => json_err(&id_raw, code, &msg),
        }
    }

    fn dispatch_method(
        &mut self,
        method: &str,
        params: &BTreeMap<String, JsonVal>,
    ) -> Result<String, (i32, String)> {
        match method {
            "membrane.seal_and_step" => self.handle_seal_and_step(params),
            "membrane.accept_sentence" => self.handle_accept_sentence(params),
            "membrane.epoch_advance" => self.handle_epoch_advance(params),
            "membrane.reconcile_witness" => self.handle_reconcile_witness(params),
            "membrane.dtn_enqueue" => self.handle_dtn_enqueue(params),
            "membrane.dtn_pop" => self.handle_dtn_pop(params),
            "membrane.record_basin_receipt" => self.handle_record_basin_receipt(params),
            "membrane.submit_contestation" => self.handle_submit_contestation(params),
            "membrane.pack_level1_cue" => self.handle_pack_level1_cue(params),
            "membrane.diagnose_off_path" => self.handle_diagnose_off_path(params),
            _ => Err((-32601, format!("Method not found: {method}"))),
        }
    }

    fn handle_seal_and_step(
        &mut self,
        params: &BTreeMap<String, JsonVal>,
    ) -> Result<String, (i32, String)> {
        let cert = parse_cert(params.get("cert"))?;
        let control_sig = req_hex::<64>(params, "control_sig")?;
        let canonical_u_hex = req_str(params, "canonical_u_hex")?;
        let canonical_u_bytes = decode_hex_vec(canonical_u_hex)?;
        let ucan_cid = req_hex::<32>(params, "ucan_cid")?;
        let envelope_digest = req_hex::<32>(params, "envelope_digest")?;
        let valid_ts = req_u64(params, "valid_ts")?;
        let tx_ts = req_u64(params, "tx_ts")?;
        let now_secs = req_u64(params, "now_secs")?;
        let state_obj = req_obj(params, "state")?;
        let (bounds, capacity, guards, state_params) = parse_state_parts(state_obj)?;
        let claim = parse_claim(params.get("claim"))?;

        let env = VerifiedControlEnvelope {
            cert: &cert,
            control_sig: &control_sig,
            canonical_u_bytes: &canonical_u_bytes,
            ucan_cid,
            envelope_digest,
            valid_ts,
            tx_ts,
            now_secs,
        };
        let inputs = StateInputs {
            bounds,
            capacity,
            guards,
            params: state_params,
        };
        let (state, seal_hash) = VerifiedStateBuilder::seal_verified_state(
            &self.ledger,
            &mut self.spent_caps,
            self.policy,
            &env,
            inputs,
            &self.metrics,
        )
        .map_err(|e| (-32003, e.to_string()))?;

        let regime = if let Some(c) = claim {
            step_with_claim(&state, c)
        } else {
            step(&state)
        }
        .map_err(|e| (e.code(), e.to_string()))?;

        let action_set = match regime {
            Regime::BufferedAction | Regime::ReversibleFractionalProbe { .. } => 0_u8,
            Regime::InwardAction { .. }
            | Regime::Quarantine { .. }
            | Regime::AlgedonicHalt { .. } => 1_u8,
            Regime::NoAction => 2_u8,
        };
        let (payload_0, payload_1) = match regime {
            Regime::ReversibleFractionalProbe { fraction } => (fraction, 0_i32),
            Regime::InwardAction { breached } => (0, i32::from(breached.code())),
            Regime::Quarantine { missing } => (0, i32::from(missing.get())),
            Regime::AlgedonicHalt { cause } => (0, i32::from(cause.code())),
            Regime::BufferedAction | Regime::NoAction => (0, 0),
        };
        let effective_fde = match claim {
            Some(c) => match c.fde {
                FdeState::Both => "Both",
                FdeState::Neither => "Neither",
                FdeState::True | FdeState::False if !c.can_seal() => "Both",
                FdeState::False => "False",
                FdeState::True => "True",
            },
            None => "True",
        };
        let cue = Level1Cue {
            regime: RegimeTag::from_regime(&regime),
            binding_axis: BindingAxisTag::None,
            algedonic: matches!(regime, Regime::AlgedonicHalt { .. }),
            codd_status: claim.map_or(CoddStatusTag::Known, |c| CoddStatusTag::from_codd(c.value)),
        }
        .pack();

        Ok(format!(
            "{{\"regime_tag\":{},\"payload_0\":\"{payload_0}\",\"payload_1\":{payload_1},\"effective_fde\":\"{effective_fde}\",\"action_set\":{action_set},\"level1_cue_byte\":{cue},\"seal_hash\":\"{}\"}}",
            regime.tag(),
            encode_hex(&seal_hash)
        ))
    }

    fn handle_accept_sentence(
        &mut self,
        params: &BTreeMap<String, JsonVal>,
    ) -> Result<String, (i32, String)> {
        let top_claim = parse_claim(params.get("claim"))?;
        let steps_arr = req_arr(params, "steps")?;
        let mut transcripts = Vec::with_capacity(steps_arr.len());
        let mut step_claims = Vec::with_capacity(steps_arr.len());
        let mut seal_hashes = Vec::with_capacity(steps_arr.len());
        for item in steps_arr {
            let JsonVal::Object(step_obj) = item else {
                return Err((-32602, "step entry must be an object".to_string()));
            };
            let cert = parse_cert(step_obj.get("cert"))?;
            let control_sig = req_hex::<64>(step_obj, "control_sig")?;
            let canonical_u_bytes = decode_hex_vec(req_str(step_obj, "canonical_u_hex")?)?;
            let ucan_cid = req_hex::<32>(step_obj, "ucan_cid")?;
            let envelope_digest = req_hex::<32>(step_obj, "envelope_digest")?;
            let valid_ts = req_u64(step_obj, "valid_ts")?;
            let tx_ts = req_u64(step_obj, "tx_ts")?;
            let now_secs = req_u64(step_obj, "now_secs")?;
            let sentence = parse_sentence(req_obj(step_obj, "sentence")?)?;
            let step_claim = parse_claim(step_obj.get("claim"))?.or(top_claim);
            let env = VerifiedControlEnvelope {
                cert: &cert,
                control_sig: &control_sig,
                canonical_u_bytes: &canonical_u_bytes,
                ucan_cid,
                envelope_digest,
                valid_ts,
                tx_ts,
                now_secs,
            };
            let (tx, seal_hash) = VerifiedStateBuilder::seal_verified_transcript(
                &self.ledger,
                &mut self.spent_caps,
                self.policy,
                &env,
                sentence,
                &self.metrics,
            )
            .map_err(|e| (-32003, e.to_string()))?;
            transcripts.push(tx);
            step_claims.push(step_claim);
            seal_hashes.push(format!("\"{}\"", encode_hex(&seal_hash)));
        }

        let verdict = accept_sentence(&transcripts).map_err(|e| (e.code(), e.to_string()))?;
        let core_tag = verdict.tag();
        let (proposition, site, margin, at_step, reason): (i64, i32, i64, i64, i32) = match verdict {
            Verdict::Interior => (0, 0, 0, -1, 0),
            Verdict::Boundary { site, margin } => (0, i32::from(site.code()), margin, -1, 0),
            Verdict::Collapse {
                proposition,
                site,
                step,
            } => (
                proposition.code(),
                i32::from(site.code()),
                0,
                i64::from(step),
                0,
            ),
            Verdict::Unparsable { reason } => (0, 0, 0, -1, i32::from(reason.code())),
        };

        let mut worst_rank = 0_u8;
        let mut claim_status = "Classical";
        for (tx, maybe_claim) in transcripts.iter().zip(step_claims.iter()) {
            if let Some(c) = maybe_claim {
                let (rank, label) = match accept_tx_with_claim(tx, *c) {
                    ParaconsistentVerdict::Classical(_) => (0, "Classical"),
                    ParaconsistentVerdict::ClassicalNegative(_) => (1, "ClassicalNegative"),
                    ParaconsistentVerdict::QuarantineContested => (2, "QuarantineContested"),
                    ParaconsistentVerdict::QuarantineGap => (3, "QuarantineGap"),
                    ParaconsistentVerdict::QuarantineGlut => (4, "QuarantineGlut"),
                };
                if rank > worst_rank {
                    worst_rank = rank;
                    claim_status = label;
                }
            }
        }

        let paraconsistent_quarantined = worst_rank >= 2;
        let effective_verdict_tag = if paraconsistent_quarantined { 3 } else { core_tag };
        let admissible = !paraconsistent_quarantined && core_tag == 0;

        Ok(format!(
            "{{\"verdict_tag\":{effective_verdict_tag},\"core_verdict_tag\":{core_tag},\"admissible\":{admissible},\"proposition\":{proposition},\"site\":{site},\"margin\":{margin},\"at_step\":{at_step},\"reason\":{reason},\"paraconsistent\":\"{claim_status}\",\"seal_hashes\":[{}]}}",
            seal_hashes.join(",")
        ))
    }

    fn handle_epoch_advance(
        &mut self,
        params: &BTreeMap<String, JsonVal>,
    ) -> Result<String, (i32, String)> {
        let incoming_epoch = req_u64(params, "epoch")?;
        let min_epi = req_i64(params, "min_s_epi")?;
        let min_vital = req_i64(params, "min_s_vital")?;
        let min_gov = req_i64(params, "min_s_gov")?;
        let incoming = LeontiefEpochState::new(incoming_epoch, min_epi, min_vital, min_gov);
        let cert = if let Some(JsonVal::Object(cobj)) = params.get("cert") {
            Some(EpochTransitionCert {
                from_epoch: req_u64(cobj, "from_epoch")?,
                to_epoch: req_u64(cobj, "to_epoch")?,
                group_vk_digest: req_hex::<32>(cobj, "group_vk_digest")?,
                tx_ts: req_u64(cobj, "tx_ts")?,
                quorum_sig: req_hex::<64>(cobj, "quorum_sig")?,
            })
        } else {
            None
        };
        advance_epoch_verified(&mut self.epoch_state, &incoming, cert.as_ref(), &self.group_vk)
            .map_err(|e| (-32003, e.to_string()))?;
        Ok(format!(
            "{{\"accepted_epoch\":\"{}\",\"leontief_floor\":{}}}",
            self.epoch_state.epoch,
            self.epoch_state.leontief_floor()
        ))
    }

    fn handle_reconcile_witness(
        &mut self,
        params: &BTreeMap<String, JsonVal>,
    ) -> Result<String, (i32, String)> {
        let subject = req_hex::<32>(params, "subject")?;
        let epoch = req_u64(params, "epoch")?;
        let max_byzantine = usize::try_from(req_u64(params, "max_byzantine")?)
            .map_err(|_| (-32602, "max_byzantine overflow".to_string()))?;
        let custody_epoch = req_u64(params, "custody_epoch")?;
        let arr = req_arr(params, "envelopes")?;
        let mut envelopes = Vec::with_capacity(arr.len());
        for item in arr {
            let JsonVal::Object(o) = item else {
                return Err((-32602, "witness envelope must be object".to_string()));
            };
            envelopes.push(AuthenticatedWitnessEnvelope {
                witness: SignedWitness {
                    issuer: req_hex::<32>(o, "issuer")?,
                    subject: req_hex::<32>(o, "subject")?,
                    epoch: req_u64(o, "epoch")?,
                    conductance_millionths: req_i64(o, "conductance_millionths")?,
                    digest: req_hex::<32>(o, "digest")?,
                },
                issuer_sig: req_hex::<64>(o, "issuer_sig")?,
            });
        }
        let report = reconcile_verified_witnesses(
            &subject,
            epoch,
            max_byzantine,
            &envelopes,
            &self.rehab_registry,
            custody_epoch,
        )
        .map_err(|e| (-32003, e.to_string()))?;
        let conflicted = matches!(
            report.outcome,
            Ok(stoch_crdt::WitnessOutcome::Conflicted { .. })
        );
        Ok(format!(
            "{{\"conflicted\":{conflicted},\"discards_count\":{}}}",
            report.discards.len()
        ))
    }

    fn handle_dtn_enqueue(
        &mut self,
        params: &BTreeMap<String, JsonVal>,
    ) -> Result<String, (i32, String)> {
        let issuer = req_hex::<32>(params, "issuer")?;
        let priority = match req_str(params, "priority")? {
            "Routine" => BundlePriority::Routine,
            "DiscretionaryUrgent" => BundlePriority::DiscretionaryUrgent,
            "PhysicalSentinel" => BundlePriority::PhysicalSentinel,
            other => return Err((-32602, format!("unknown priority {other}"))),
        };
        let e_t = req_i64(params, "e_t_millionths")?;
        let payload = req_str(params, "payload_utf8")?.as_bytes().to_vec();
        let expiry_epoch = req_u64(params, "expiry_epoch")?;
        let now_secs = req_u64(params, "now_secs")?;
        let accepted = self
            .dispatcher
            .submit(issuer, priority, e_t, payload, expiry_epoch, now_secs)
            .map_err(|e| (-32012, e.to_string()))?;
        Ok(format!(
            "{{\"accepted\":{accepted},\"queue_len\":{}}}",
            self.dispatcher.queue_len()
        ))
    }

    fn handle_dtn_pop(
        &mut self,
        params: &BTreeMap<String, JsonVal>,
    ) -> Result<String, (i32, String)> {
        let now_secs = req_u64(params, "now_secs")?;
        match self.dispatcher.pop_ready(now_secs) {
            Some(bundle) => {
                let p = match bundle.priority {
                    BundlePriority::Routine => "Routine",
                    BundlePriority::DiscretionaryUrgent => "DiscretionaryUrgent",
                    BundlePriority::PhysicalSentinel => "PhysicalSentinel",
                };
                Ok(format!(
                    "{{\"priority\":\"{p}\",\"payload_hex\":\"{}\",\"expiry_epoch\":\"{}\"}}",
                    encode_hex(&bundle.payload),
                    bundle.expiry_epoch
                ))
            }
            None => Ok("null".to_string()),
        }
    }

    fn handle_record_basin_receipt(
        &mut self,
        params: &BTreeMap<String, JsonVal>,
    ) -> Result<String, (i32, String)> {
        let input = BasinAttestationInput {
            receipt_id: req_hex::<32>(params, "receipt_id")?,
            step_seq: req_u64(params, "step_seq")?,
            issuer_pk: req_hex::<32>(params, "issuer_pk")?,
            fpic_granted: req_bool(params, "fpic_granted")?,
            delta_status_zero: req_bool(params, "delta_status_zero")?,
            envelope_digest: req_hex::<32>(params, "envelope_digest")?,
            valid_ts: req_u64(params, "valid_ts")?,
            tx_ts: req_u64(params, "tx_ts")?,
            expires_at_ts: req_u64(params, "expires_at_ts")?,
            theta_basin_millionths: req_i64(params, "theta_basin_millionths")?,
            issuer_sig: req_hex::<64>(params, "issuer_sig")?,
        };
        let rec = VerifiedStateBuilder::verify_and_record_basin_receipt(
            &self.ledger,
            &self.custodian_pk,
            &input,
        )
        .map_err(|e| (-32003, e.to_string()))?;
        Ok(format!(
            "{{\"receipt_id\":\"{}\",\"seal_hash\":\"{}\"}}",
            encode_hex(&rec.receipt_id),
            encode_hex(&rec.seal_hash)
        ))
    }

    fn handle_submit_contestation(
        &mut self,
        params: &BTreeMap<String, JsonVal>,
    ) -> Result<String, (i32, String)> {
        let rec = ContestationRecord {
            issuer_pk: req_hex::<32>(params, "issuer_pk")?,
            epoch: req_u64(params, "epoch")?,
            target_seal_hash: req_hex::<32>(params, "target_seal_hash")?,
            delta_status_zero: req_bool(params, "delta_status_zero")?,
            statement: req_str(params, "statement")?.as_bytes().to_vec(),
            signature: req_hex::<64>(params, "signature")?,
        };
        rec.verify().map_err(|e| (-32003, e.to_string()))?;
        let persisted = self
            .ledger
            .append_contestation(&ContestationLogInput {
                issuer_pk: rec.issuer_pk,
                epoch: rec.epoch,
                target_seal_hash: rec.target_seal_hash,
                delta_status_zero: rec.delta_status_zero,
                statement: rec.statement,
                signature: rec.signature,
            })
            .map_err(|e| (-32003, e.to_string()))?;
        Ok(format!(
            "{{\"verified\":true,\"delta_status_zero\":true,\"seq\":{},\"seal_hash\":\"{}\"}}",
            persisted.seq,
            encode_hex(&persisted.seal_hash)
        ))
    }

    fn handle_pack_level1_cue(
        &mut self,
        params: &BTreeMap<String, JsonVal>,
    ) -> Result<String, (i32, String)> {
        let cues_per_sec = u32::try_from(req_u64(params, "cues_per_sec")?)
            .map_err(|_| (-32602, "cues_per_sec overflow".to_string()))?;
        if !Level1Cue::within_throughput_ceiling(cues_per_sec) {
            return Err((-32012, "exceeds 10 bits/s human deliberation ceiling".to_string()));
        }
        let regime = match req_u64(params, "regime_tag")? {
            0 => RegimeTag::BufferedAction,
            1 => RegimeTag::ReversibleFractionalProbe,
            2 => RegimeTag::InwardAction,
            3 => RegimeTag::Quarantine,
            4 => RegimeTag::AlgedonicHalt,
            5 => RegimeTag::NoAction,
            _ => return Err((-32602, "regime_tag must be 0..=5".to_string())),
        };
        let binding_axis = match req_u64(params, "binding_axis_tag")? {
            0 => BindingAxisTag::None,
            1 => BindingAxisTag::Epistemic,
            2 => BindingAxisTag::Vital,
            3 => BindingAxisTag::Governance,
            _ => return Err((-32602, "binding_axis_tag must be 0..=3".to_string())),
        };
        let codd_status = match req_u64(params, "codd_status_tag")? {
            0 => CoddStatusTag::Known,
            1 => CoddStatusTag::ApplicableUnknown,
            2 => CoddStatusTag::Inapplicable,
            3 => CoddStatusTag::NotAskable,
            _ => return Err((-32602, "codd_status_tag must be 0..=3".to_string())),
        };
        let packed = Level1Cue {
            regime,
            binding_axis,
            algedonic: req_bool(params, "algedonic")?,
            codd_status,
        }
        .pack();
        Ok(format!("{{\"packed_byte\":{packed}}}"))
    }

    fn handle_diagnose_off_path(
        &mut self,
        params: &BTreeMap<String, JsonVal>,
    ) -> Result<String, (i32, String)> {
        let triples = req_arr(params, "triples")?;
        if triples.len() > 1024 {
            return Err((-32602, "triples exceeds 1024".to_string()));
        }
        let mut fold = DiagnosisFold::new();
        for item in triples {
            let JsonVal::Object(o) = item else {
                return Err((-32602, "triple must be object".to_string()));
            };
            let absorbed = req_bool(o, "absorbed")?;
            let reading = StepReading {
                s_epi: to_score(req_i64(o, "s_epi")?)?,
                s_vital: to_score(req_i64(o, "s_vital")?)?,
                s_gov: to_score(req_i64(o, "s_gov")?)?,
                theta_basin: to_score(req_i64(o, "theta_basin")?)?,
                absorbed,
                reserve: req_i64(o, "reserve")?,
            };
            fold.push(reading);
        }
        let diag = fold.finish();
        let audit = RetrospectiveAudit::from_diagnosis(&diag);
        let axis_code = match audit.binding_axis() {
            None => 0_u8,
            Some(stoch_core::Axis::Epistemic) => 1_u8,
            Some(stoch_core::Axis::Vital) => 2_u8,
            Some(stoch_core::Axis::Governance) => 3_u8,
        };
        let theta_wire = match audit.theta_basin() {
            Score::Present(v) => v,
            Score::Missing => -1,
        };
        Ok(format!(
            "{{\"binding_axis\":{axis_code},\"absorbed\":{},\"theta_basin\":{theta_wire},\"ex_post_only\":true}}",
            audit.is_absorbed()
        ))
    }
}

const MAX_CONCURRENT_CONNS: usize = 32;
const MAX_LINE_BYTES: u64 = 262_144;
const IO_TIMEOUT: Duration = Duration::from_secs(5);

struct ActiveConnGuard<'a>(&'a AtomicUsize);

impl Drop for ActiveConnGuard<'_> {
    fn drop(&mut self) {
        self.0.fetch_sub(1, Ordering::AcqRel);
    }
}

/// Verifies via `SO_PEERCRED` (Linux) that the UDS client runs under the same effective UID.
pub fn verify_peer_same_uid(stream: &UnixStream) -> std::io::Result<()> {
    #[cfg(target_os = "linux")]
    {
        let cred = rustix::net::sockopt::socket_peercred(stream).map_err(std::io::Error::from)?;
        if cred.uid != rustix::process::geteuid() {
            return Err(std::io::Error::new(
                std::io::ErrorKind::PermissionDenied,
                "UDS peer UID does not match daemon effective UID",
            ));
        }
    }
    #[cfg(not(target_os = "linux"))]
    let _ = stream;
    Ok(())
}

fn handle_uds_stream_locked(
    stream: UnixStream,
    state: &Mutex<&mut MembraneDaemonState>,
) -> std::io::Result<()> {
    verify_peer_same_uid(&stream)?;
    stream.set_read_timeout(Some(IO_TIMEOUT))?;
    stream.set_write_timeout(Some(IO_TIMEOUT))?;
    let reader_stream = stream.try_clone()?;
    let mut reader = BufReader::new(reader_stream);
    let mut writer = stream;
    let mut line = String::new();
    loop {
        line.clear();
        let n = (&mut reader).take(MAX_LINE_BYTES + 1).read_line(&mut line)?;
        if n == 0 {
            break;
        }
        if u64::try_from(line.len()).unwrap_or(u64::MAX) > MAX_LINE_BYTES {
            let err_resp =
                "{\"jsonrpc\":\"2.0\",\"id\":null,\"error\":{\"code\":-32600,\"message\":\"Request exceeds 256 KiB line limit\"}}";
            writer.write_all(err_resp.as_bytes())?;
            writer.write_all(b"\n")?;
            writer.flush()?;
            break;
        }
        let trimmed = line.trim();
        if trimmed.is_empty() {
            continue;
        }
        let resp = {
            let mut guard = state
                .lock()
                .map_err(|_| std::io::Error::other("membrane daemon state lock poisoned"))?;
            guard.dispatch_json_rpc_line(trimmed)
        };
        writer.write_all(resp.as_bytes())?;
        writer.write_all(b"\n")?;
        writer.flush()?;
    }
    Ok(())
}

/// Handles one single UDS client stream connection (line-delimited JSON-RPC 2.0).
pub fn handle_uds_stream(
    stream: UnixStream,
    state: &mut MembraneDaemonState,
) -> std::io::Result<()> {
    let mutex = Mutex::new(state);
    handle_uds_stream_locked(stream, &mutex)
}

/// Binds a `0o600` Unix Domain Socket inside a `0o700` directory and serves concurrent
/// same-UID clients with bounded timeouts and short-held dispatch locking.
pub fn serve_uds(
    socket_path: &Path,
    state: &mut MembraneDaemonState,
    max_connections: Option<usize>,
) -> std::io::Result<()> {
    if let Some(parent) = socket_path.parent() {
        fs::create_dir_all(parent)?;
        fs::set_permissions(parent, fs::Permissions::from_mode(0o700))?;
    }
    if socket_path.exists() {
        fs::remove_file(socket_path)?;
    }
    let listener = UnixListener::bind(socket_path)?;
    fs::set_permissions(socket_path, fs::Permissions::from_mode(0o600))?;

    let state_mutex = Mutex::new(state);
    let active = AtomicUsize::new(0);
    let state_ref = &state_mutex;
    let active_ref = &active;

    std::thread::scope(|scope| {
        for (count, conn) in listener.incoming().enumerate() {
            let stream = conn?;
            if verify_peer_same_uid(&stream).is_ok() {
                let prev = active_ref.fetch_add(1, Ordering::AcqRel);
                if prev < MAX_CONCURRENT_CONNS {
                    scope.spawn(move || {
                        let _guard = ActiveConnGuard(active_ref);
                        let _ = handle_uds_stream_locked(stream, state_ref);
                    });
                } else {
                    active_ref.fetch_sub(1, Ordering::AcqRel);
                }
            }
            if let Some(limit) = max_connections {
                if count + 1 >= limit {
                    break;
                }
            }
        }
        Ok(())
    })
}

// ---------------------------------------------------------------------------
// Compact zero-dependency JSON parser and helpers (pure safe Rust)
// ---------------------------------------------------------------------------

#[derive(Clone, Debug)]
enum JsonVal {
    Null,
    Bool(bool),
    Num(i64),
    Str(String),
    Array(Vec<JsonVal>),
    Object(BTreeMap<String, JsonVal>),
}

impl JsonVal {
    fn to_json_string(&self) -> String {
        match self {
            Self::Null => "null".to_string(),
            Self::Bool(b) => b.to_string(),
            Self::Num(n) => n.to_string(),
            Self::Str(s) => format!("\"{}\"", escape_json(s)),
            Self::Array(_) | Self::Object(_) => "null".to_string(),
        }
    }
}

fn escape_json(s: &str) -> String {
    let mut out = String::with_capacity(s.len());
    for ch in s.chars() {
        match ch {
            '"' => out.push_str("\\\""),
            '\\' => out.push_str("\\\\"),
            '\n' => out.push_str("\\n"),
            '\r' => out.push_str("\\r"),
            '\t' => out.push_str("\\t"),
            c => out.push(c),
        }
    }
    out
}

fn json_err(id_raw: &str, code: i32, msg: &str) -> String {
    format!(
        "{{\"jsonrpc\":\"2.0\",\"id\":{id_raw},\"error\":{{\"code\":{code},\"message\":\"{}\"}}}}",
        escape_json(msg)
    )
}

fn parse_json(input: &str) -> Result<JsonVal, ()> {
    let bytes = input.as_bytes();
    let mut pos = 0_usize;
    let val = parse_val(bytes, &mut pos, 0)?;
    skip_ws(bytes, &mut pos);
    if pos == bytes.len() {
        Ok(val)
    } else {
        Err(())
    }
}

fn skip_ws(b: &[u8], pos: &mut usize) {
    while *pos < b.len() && matches!(b[*pos], b' ' | b'\t' | b'\r' | b'\n') {
        *pos += 1;
    }
}

fn parse_val(b: &[u8], pos: &mut usize, depth: usize) -> Result<JsonVal, ()> {
    if depth > 32 {
        return Err(());
    }
    skip_ws(b, pos);
    if *pos >= b.len() {
        return Err(());
    }
    match b[*pos] {
        b'n' => {
            if b[*pos..].starts_with(b"null") {
                *pos += 4;
                Ok(JsonVal::Null)
            } else {
                Err(())
            }
        }
        b't' => {
            if b[*pos..].starts_with(b"true") {
                *pos += 4;
                Ok(JsonVal::Bool(true))
            } else {
                Err(())
            }
        }
        b'f' => {
            if b[*pos..].starts_with(b"false") {
                *pos += 5;
                Ok(JsonVal::Bool(false))
            } else {
                Err(())
            }
        }
        b'"' => parse_str(b, pos).map(JsonVal::Str),
        b'[' => {
            *pos += 1;
            let mut items = Vec::new();
            skip_ws(b, pos);
            if *pos < b.len() && b[*pos] == b']' {
                *pos += 1;
                return Ok(JsonVal::Array(items));
            }
            loop {
                items.push(parse_val(b, pos, depth + 1)?);
                skip_ws(b, pos);
                if *pos >= b.len() {
                    return Err(());
                }
                if b[*pos] == b']' {
                    *pos += 1;
                    break;
                }
                if b[*pos] != b',' {
                    return Err(());
                }
                *pos += 1;
            }
            Ok(JsonVal::Array(items))
        }
        b'{' => {
            *pos += 1;
            let mut map = BTreeMap::new();
            skip_ws(b, pos);
            if *pos < b.len() && b[*pos] == b'}' {
                *pos += 1;
                return Ok(JsonVal::Object(map));
            }
            loop {
                skip_ws(b, pos);
                let key = parse_str(b, pos)?;
                skip_ws(b, pos);
                if *pos >= b.len() || b[*pos] != b':' {
                    return Err(());
                }
                *pos += 1;
                let val = parse_val(b, pos, depth + 1)?;
                map.insert(key, val);
                skip_ws(b, pos);
                if *pos >= b.len() {
                    return Err(());
                }
                if b[*pos] == b'}' {
                    *pos += 1;
                    break;
                }
                if b[*pos] != b',' {
                    return Err(());
                }
                *pos += 1;
            }
            Ok(JsonVal::Object(map))
        }
        b'-' | b'0'..=b'9' => parse_int(b, pos).map(JsonVal::Num),
        _ => Err(()),
    }
}

fn parse_str(b: &[u8], pos: &mut usize) -> Result<String, ()> {
    if *pos >= b.len() || b[*pos] != b'"' {
        return Err(());
    }
    *pos += 1;
    let mut out = String::new();
    while *pos < b.len() {
        let ch = b[*pos];
        *pos += 1;
        if ch == b'"' {
            return Ok(out);
        }
        if ch == b'\\' {
            if *pos >= b.len() {
                return Err(());
            }
            let esc = b[*pos];
            *pos += 1;
            match esc {
                b'"' => out.push('"'),
                b'\\' => out.push('\\'),
                b'/' => out.push('/'),
                b'n' => out.push('\n'),
                b'r' => out.push('\r'),
                b't' => out.push('\t'),
                _ => return Err(()),
            }
        } else if ch < 0x20 {
            return Err(());
        } else {
            let start = *pos - 1;
            if ch < 0x80 {
                out.push(char::from(ch));
            } else {
                let s = std::str::from_utf8(&b[start..]).map_err(|_| ())?;
                let c = s.chars().next().ok_or(())?;
                out.push(c);
                *pos = start + c.len_utf8();
            }
        }
    }
    Err(())
}

fn parse_int(b: &[u8], pos: &mut usize) -> Result<i64, ()> {
    let start = *pos;
    if b[*pos] == b'-' {
        *pos += 1;
    }
    let digits_start = *pos;
    while *pos < b.len() && b[*pos].is_ascii_digit() {
        *pos += 1;
    }
    if *pos == digits_start {
        return Err(());
    }
    if *pos < b.len() && (b[*pos] == b'.' || b[*pos] == b'e' || b[*pos] == b'E') {
        return Err(());
    }
    let s = std::str::from_utf8(&b[start..*pos]).map_err(|_| ())?;
    s.parse::<i64>().map_err(|_| ())
}

fn req_str<'a>(m: &'a BTreeMap<String, JsonVal>, k: &str) -> Result<&'a str, (i32, String)> {
    match m.get(k) {
        Some(JsonVal::Str(s)) => Ok(s.as_str()),
        _ => Err((-32602, format!("missing or non-string field {k}"))),
    }
}

fn req_bool(m: &BTreeMap<String, JsonVal>, k: &str) -> Result<bool, (i32, String)> {
    match m.get(k) {
        Some(JsonVal::Bool(b)) => Ok(*b),
        _ => Err((-32602, format!("missing or non-bool field {k}"))),
    }
}

fn req_i64(m: &BTreeMap<String, JsonVal>, k: &str) -> Result<i64, (i32, String)> {
    match m.get(k) {
        Some(JsonVal::Num(n)) => Ok(*n),
        Some(JsonVal::Str(s)) => s
            .parse::<i64>()
            .map_err(|_| (-32602, format!("invalid i64 string {k}"))),
        _ => Err((-32602, format!("missing i64 field {k}"))),
    }
}

fn req_u64(m: &BTreeMap<String, JsonVal>, k: &str) -> Result<u64, (i32, String)> {
    match m.get(k) {
        Some(JsonVal::Num(n)) if *n >= 0 => Ok(n.unsigned_abs()),
        Some(JsonVal::Str(s)) => s
            .parse::<u64>()
            .map_err(|_| (-32602, format!("invalid u64 string {k}"))),
        _ => Err((-32602, format!("missing u64 field {k}"))),
    }
}

fn req_obj<'a>(
    m: &'a BTreeMap<String, JsonVal>,
    k: &str,
) -> Result<&'a BTreeMap<String, JsonVal>, (i32, String)> {
    match m.get(k) {
        Some(JsonVal::Object(o)) => Ok(o),
        _ => Err((-32602, format!("missing object field {k}"))),
    }
}

fn req_arr<'a>(
    m: &'a BTreeMap<String, JsonVal>,
    k: &str,
) -> Result<&'a [JsonVal], (i32, String)> {
    match m.get(k) {
        Some(JsonVal::Array(a)) => Ok(a.as_slice()),
        _ => Err((-32602, format!("missing array field {k}"))),
    }
}

fn req_hex<const N: usize>(
    m: &BTreeMap<String, JsonVal>,
    k: &str,
) -> Result<[u8; N], (i32, String)> {
    decode_hex::<N>(req_str(m, k)?)
}

fn decode_hex<const N: usize>(s: &str) -> Result<[u8; N], (i32, String)> {
    let bytes = decode_hex_vec(s)?;
    if bytes.len() != N {
        return Err((-32602, format!("expected {N} bytes hex, got {}", bytes.len())));
    }
    let mut out = [0_u8; N];
    out.copy_from_slice(&bytes);
    Ok(out)
}

fn decode_hex_vec(s: &str) -> Result<Vec<u8>, (i32, String)> {
    if !s.len().is_multiple_of(2) {
        return Err((-32602, "odd hex length".to_string()));
    }
    let raw = s.as_bytes();
    let mut out = Vec::with_capacity(raw.len() / 2);
    for &[hi_b, lo_b] in raw.as_chunks::<2>().0 {
        let hi = hex_nibble(hi_b).ok_or((-32602, "invalid hex char".to_string()))?;
        let lo = hex_nibble(lo_b).ok_or((-32602, "invalid hex char".to_string()))?;
        out.push((hi << 4) | lo);
    }
    Ok(out)
}

/// Decodes a hex string into a fixed `N`-byte array for daemon initialization.
pub fn decode_hex_bytes<const N: usize>(s: &str) -> Result<[u8; N], &'static str> {
    decode_hex::<N>(s).map_err(|_| "invalid fixed hex length or digit")
}

fn hex_nibble(b: u8) -> Option<u8> {
    match b {
        b'0'..=b'9' => Some(b - b'0'),
        b'a'..=b'f' => Some(b - b'a' + 10),
        b'A'..=b'F' => Some(b - b'A' + 10),
        _ => None,
    }
}

fn encode_hex(bytes: &[u8]) -> String {
    const HEX: &[u8; 16] = b"0123456789abcdef";
    let mut out = String::with_capacity(bytes.len() * 2);
    for &b in bytes {
        out.push(char::from(HEX[usize::from(b >> 4)]));
        out.push(char::from(HEX[usize::from(b & 0x0F)]));
    }
    out
}

fn parse_cert(val: Option<&JsonVal>) -> Result<TransportDelegationCert, (i32, String)> {
    let Some(JsonVal::Object(o)) = val else {
        return Err((-32602, "missing cert object".to_string()));
    };
    Ok(TransportDelegationCert {
        sovereign_pk: req_hex::<32>(o, "sovereign_pk")?,
        transport_pk: req_hex::<32>(o, "transport_pk")?,
        delegation_seq: req_u64(o, "delegation_seq")?,
        issued_at: req_u64(o, "issued_at")?,
        ttl_secs: req_u64(o, "ttl_secs")?,
        sovereign_sig: req_hex::<64>(o, "sovereign_sig")?,
        transport_pop_sig: req_hex::<64>(o, "transport_pop_sig")?,
    })
}

fn to_score(v: i64) -> Result<Score, (i32, String)> {
    if v == -1 {
        Ok(Score::Missing)
    } else if (0..=SCALE).contains(&v) {
        Ok(Score::Present(v))
    } else {
        Err((-5, format!("score {v} outside -1..=SCALE")))
    }
}

fn parse_guards(arr: &[JsonVal]) -> Result<[Score; 7], (i32, String)> {
    if arr.len() != 7 {
        return Err((-32602, "guards must have length 7".to_string()));
    }
    let mut out = [Score::Missing; 7];
    for (i, v) in arr.iter().enumerate() {
        let n = match v {
            JsonVal::Num(n) => *n,
            JsonVal::Str(s) => s
                .parse::<i64>()
                .map_err(|_| (-32602, "invalid guard string".to_string()))?,
            _ => return Err((-32602, "guard element must be integer".to_string())),
        };
        out[i] = to_score(n)?;
    }
    Ok(out)
}

fn parse_state_parts(
    o: &BTreeMap<String, JsonVal>,
) -> Result<(Bounds, Capacity, Guards, Params), (i32, String)> {
    let bounds = Bounds::new(
        req_i64(o, "l")?,
        req_i64(o, "u")?,
        req_i64(o, "n_eff")?,
        req_i64(o, "defect")?,
    );
    let capacity = Capacity::new(req_i64(o, "c")?, req_i64(o, "b")?, req_i64(o, "r")?);
    let instrument_sealed = req_bool(o, "instrument_sealed")?;
    let guards_arr = parse_guards(req_arr(o, "guards")?)?;
    let instrument = if instrument_sealed {
        Instrument::Sealed(SevenReadings::new([
            unwrap_present(guards_arr[0])?,
            unwrap_present(guards_arr[1])?,
            unwrap_present(guards_arr[2])?,
            unwrap_present(guards_arr[3])?,
            unwrap_present(guards_arr[4])?,
            unwrap_present(guards_arr[5])?,
            unwrap_present(guards_arr[6])?,
        ]))
    } else {
        let slot_u8 = u8::try_from(req_u64(o, "missing_slot")?)
            .map_err(|_| (-32602, "missing_slot overflow".to_string()))?;
        let slot = MissingSlot::new(slot_u8)
            .ok_or((-32602, "missing_slot must be 1..=7".to_string()))?;
        Instrument::Incomplete(slot)
    };
    let guards = Guards::new(instrument);
    let thresholds = Thresholds::new(req_i64(o, "accept_threshold")?, req_i64(o, "band_width")?);
    let mut params = Params::new(
        req_i64(o, "tts")?,
        req_i64(o, "ttr_eff")?,
        req_bool(o, "reversible")?,
        req_bool(o, "vital_floor_breached")?,
        req_bool(o, "gov_floor_breached")?,
        req_bool(o, "gov_corrupt")?,
        thresholds,
    )
    .with_lethal_omission(req_bool(o, "lethal_omission")?)
    .with_reopen_sealed(req_bool(o, "reopen_sealed")?)
    .with_clocks_missing(req_bool(o, "clocks_missing")?)
    .with_basin_unverified(req_bool(o, "basin_unverified")?);
    let _ = &mut params;
    Ok((bounds, capacity, guards, params))
}

fn unwrap_present(s: Score) -> Result<i64, (i32, String)> {
    match s {
        Score::Present(v) => Ok(v),
        Score::Missing => Err((-5, "sealed instrument requires present readings".to_string())),
    }
}

fn parse_sentence(o: &BTreeMap<String, JsonVal>) -> Result<Sentence, (i32, String)> {
    let guards_arr = parse_guards(req_arr(o, "guards")?)?;
    let axes = AxialReadings::new(
        axis_from_slice(&guards_arr[0..3]),
        axis_from_slice(&guards_arr[3..5]),
        axis_from_slice(&guards_arr[5..7]),
    );
    let prop = match req_u64(o, "proposition")? {
        0 => None,
        1 => Some(Proposition::P1Epistemic),
        2 => Some(Proposition::P2Vital),
        3 => Some(Proposition::P3Governance),
        _ => return Err((-32602, "proposition must be 0..=3".to_string())),
    };
    let site = match req_u64(o, "site")? {
        0 => None,
        1 => Some(Site::T1),
        2 => Some(Site::T2),
        3 => Some(Site::T3),
        4 => Some(Site::T4),
        5 => Some(Site::T5),
        6 => Some(Site::T6),
        7 => Some(Site::T7),
        _ => return Err((-32602, "site must be 0..=7".to_string())),
    };
    let step_idx_raw = req_i64(o, "step_index")?;
    let step_idx = if step_idx_raw == -1 {
        None
    } else {
        Some(
            u32::try_from(step_idx_raw)
                .map_err(|_| (-32602, "step_index negative/overflow".to_string()))?,
        )
    };
    Ok(Sentence::new(
        ControlTape::Attested,
        ContingencyTape::new(0),
        Bounds::new(
            req_i64(o, "l")?,
            req_i64(o, "u")?,
            req_i64(o, "n_eff")?,
            req_i64(o, "defect")?,
        ),
        Capacity::new(req_i64(o, "c")?, req_i64(o, "b")?, req_i64(o, "r")?),
        Budget::new(req_i64(o, "budget")?, req_i64(o, "elapsed")?),
        axes,
        Declared::new(prop, site, step_idx).with_reopen_sealed(req_bool(o, "reopen_sealed")?),
        Assessment::new(req_i64(o, "accept_threshold")?, req_i64(o, "band_width")?),
    ))
}

fn axis_from_slice(slice: &[Score]) -> AxisReading {
    let mut count = 0_usize;
    let mut weakest: Option<i64> = None;
    for s in slice {
        if let Score::Present(v) = *s {
            count += 1;
            weakest = Some(match weakest {
                Some(cur) if cur <= v => cur,
                _ => v,
            });
        }
    }
    AxisReading::new(
        count,
        match weakest {
            Some(v) => Score::Present(v),
            None => Score::Missing,
        },
    )
}

fn parse_claim(val: Option<&JsonVal>) -> Result<Option<Filter1Claim>, (i32, String)> {
    let Some(v) = val else {
        return Ok(None);
    };
    if matches!(v, JsonVal::Null) {
        return Ok(None);
    }
    let JsonVal::Object(o) = v else {
        return Err((-32602, "claim must be object".to_string()));
    };
    let fde = match req_str(o, "fde_state")? {
        "Neither" => FdeState::Neither,
        "True" => FdeState::True,
        "False" => FdeState::False,
        "Both" => FdeState::Both,
        other => return Err((-32602, format!("unknown fde_state {other}"))),
    };
    let consistency = match req_str(o, "local_consistency")? {
        "Consistent" => LocalConsistency::Consistent,
        "Contested" => LocalConsistency::Contested,
        other => return Err((-32602, format!("unknown local_consistency {other}"))),
    };
    Ok(Some(Filter1Claim::new(
        CoddValue::Known(0),
        fde,
        consistency,
    )))
}

#[cfg(test)]
mod tests {
    use super::*;
    use ed25519_dalek::{Signer, SigningKey};
    use std::path::PathBuf;
    use std::sync::atomic::{AtomicU64, Ordering};
    use stoch_custody::canonical_basin_signing_payload;
    use stoch_host::verified_state::DOMAIN_CONTROL_TAPE_V1;
    use stoch_host::witness_gate::DOMAIN_WITNESS_V1;

    static TEST_SEQ: AtomicU64 = AtomicU64::new(0);

    fn temp_paths(label: &str) -> (PathBuf, PathBuf, PathBuf) {
        let id = TEST_SEQ.fetch_add(1, Ordering::Relaxed);
        let dir = std::env::temp_dir().join(format!(
            "stoch-membrane-{label}-{}-{id}",
            std::process::id()
        ));
        fs::create_dir_all(&dir).expect("mkdir");
        let db = dir.join("custody.redb");
        let sock = dir.join("run/membrane.sock");
        (dir, db, sock)
    }

    #[test]
    fn daemon_routes_all_ten_membrane_methods_and_serves_uds() {
        let (dir, db_path, sock_path) = temp_paths("all");
        let ledger = CustodyLedger::open_with_key(&db_path, [0x12; 32]).expect("open ledger");
        let group_sk = SigningKey::from_bytes(&[0x31; 32]);
        let sov_sk = SigningKey::from_bytes(&[0x32; 32]);
        let trn_sk = SigningKey::from_bytes(&[0x33; 32]);
        let rec_sk = SigningKey::from_bytes(&[0x34; 32]);
        let token = [0xAA; 32];
        let token_hex = encode_hex(&token);

        let mut state = MembraneDaemonState::new(
            ledger,
            OcapPolicyConfig::default_calibrated(),
            group_sk.verifying_key().to_bytes(),
            sov_sk.verifying_key().to_bytes(),
            token,
        )
        .expect("daemon init");

        // Register one active witness peer.
        let w_pk = rec_sk.verifying_key().to_bytes();
        state.rehab_registry.insert(w_pk, RehabLattice::new_active_for(w_pk));

        // 0. Unauthorized request fails closed.
        let unauth = format!(
            "{{\"jsonrpc\":\"2.0\",\"id\":0,\"method\":\"membrane.pack_level1_cue\",\"params\":{{\"auth_token\":\"{}\"}}}}",
            encode_hex(&[0x00; 32])
        );
        assert!(state.dispatch_json_rpc_line(&unauth).contains("-32001"));

        // 1. pack_level1_cue inside 10 bits/s succeeds, 2 cues/s fails.
        let cue_ok = format!(
            "{{\"jsonrpc\":\"2.0\",\"id\":1,\"method\":\"membrane.pack_level1_cue\",\"params\":{{\"auth_token\":\"{token_hex}\",\"cues_per_sec\":1,\"regime_tag\":4,\"binding_axis_tag\":2,\"algedonic\":true,\"codd_status_tag\":0}}}}"
        );
        assert!(state.dispatch_json_rpc_line(&cue_ok).contains("\"packed_byte\":"));
        let cue_flood = format!(
            "{{\"jsonrpc\":\"2.0\",\"id\":2,\"method\":\"membrane.pack_level1_cue\",\"params\":{{\"auth_token\":\"{token_hex}\",\"cues_per_sec\":2,\"regime_tag\":0,\"binding_axis_tag\":0,\"algedonic\":false,\"codd_status_tag\":0}}}}"
        );
        assert!(state.dispatch_json_rpc_line(&cue_flood).contains("-32012"));

        // 2. record_basin_receipt rejects forged Ed25519 signature, accepts real one + seal_and_step.
        let env_digest = [0x77; 32];
        let env_hex = encode_hex(&env_digest);
        let receipt_id = [0x88; 32];
        let receipt_hex = encode_hex(&receipt_id);
        let rec_pk = w_pk;
        let rec_pk_hex = encode_hex(&rec_pk);
        let forged_sig_hex = encode_hex(&[0x11; 64]);
        let forged_basin_req = format!(
            "{{\"jsonrpc\":\"2.0\",\"id\":30,\"method\":\"membrane.record_basin_receipt\",\"params\":{{\"auth_token\":\"{token_hex}\",\"receipt_id\":\"{receipt_hex}\",\"step_seq\":\"1\",\"issuer_pk\":\"{rec_pk_hex}\",\"fpic_granted\":true,\"delta_status_zero\":true,\"envelope_digest\":\"{env_hex}\",\"valid_ts\":\"100\",\"tx_ts\":\"100\",\"expires_at_ts\":\"500\",\"theta_basin_millionths\":-1,\"issuer_sig\":\"{forged_sig_hex}\"}}}}"
        );
        assert!(state.dispatch_json_rpc_line(&forged_basin_req).contains("-32003"));
        assert!(!state.ledger.is_basin_attested(&env_digest, 100).expect("unrecorded"));

        let basin_input = BasinAttestationInput {
            receipt_id,
            step_seq: 1,
            issuer_pk: rec_pk,
            fpic_granted: true,
            delta_status_zero: true,
            envelope_digest: env_digest,
            valid_ts: 100,
            tx_ts: 100,
            expires_at_ts: 500,
            theta_basin_millionths: -1,
            issuer_sig: [0; 64],
        };
        let real_basin_sig = rec_sk.sign(&canonical_basin_signing_payload(&basin_input)).to_bytes();
        let sig_hex = encode_hex(&real_basin_sig);
        let basin_req = format!(
            "{{\"jsonrpc\":\"2.0\",\"id\":3,\"method\":\"membrane.record_basin_receipt\",\"params\":{{\"auth_token\":\"{token_hex}\",\"receipt_id\":\"{receipt_hex}\",\"step_seq\":\"1\",\"issuer_pk\":\"{rec_pk_hex}\",\"fpic_granted\":true,\"delta_status_zero\":true,\"envelope_digest\":\"{env_hex}\",\"valid_ts\":\"100\",\"tx_ts\":\"100\",\"expires_at_ts\":\"500\",\"theta_basin_millionths\":-1,\"issuer_sig\":\"{sig_hex}\"}}}}"
        );
        assert!(state.dispatch_json_rpc_line(&basin_req).contains("\"receipt_id\":"));

        // Build signed TransportDelegationCert + u_t signature for seal_and_step.
        let mut cert = TransportDelegationCert {
            sovereign_pk: sov_sk.verifying_key().to_bytes(),
            transport_pk: trn_sk.verifying_key().to_bytes(),
            delegation_seq: 1,
            issued_at: 100,
            ttl_secs: 600,
            sovereign_sig: [0; 64],
            transport_pop_sig: [0; 64],
        };
        cert.sovereign_sig = sov_sk.sign(&cert.canonical_payload()).to_bytes();
        cert.transport_pop_sig = trn_sk.sign(&cert.pop_message()).to_bytes();
        let u_bytes = b"u_t";
        let mut u_msg = Vec::from(DOMAIN_CONTROL_TAPE_V1);
        u_msg.extend_from_slice(u_bytes);
        let u_sig = trn_sk.sign(&u_msg).to_bytes();

        let cert_json = format!(
            "{{\"sovereign_pk\":\"{}\",\"transport_pk\":\"{}\",\"delegation_seq\":\"1\",\"issued_at\":\"100\",\"ttl_secs\":600,\"sovereign_sig\":\"{}\",\"transport_pop_sig\":\"{}\"}}",
            encode_hex(&cert.sovereign_pk),
            encode_hex(&cert.transport_pk),
            encode_hex(&cert.sovereign_sig),
            encode_hex(&cert.transport_pop_sig),
        );
        let step_req = format!(
            "{{\"jsonrpc\":\"2.0\",\"id\":4,\"method\":\"membrane.seal_and_step\",\"params\":{{\"auth_token\":\"{token_hex}\",\"cert\":{cert_json},\"control_sig\":\"{}\",\"canonical_u_hex\":\"{}\",\"ucan_cid\":\"{}\",\"envelope_digest\":\"{env_hex}\",\"valid_ts\":\"100\",\"tx_ts\":\"100\",\"now_secs\":\"150\",\"state\":{{\"l\":200,\"u\":400,\"c\":120,\"b\":0,\"r\":1000,\"n_eff\":1000,\"defect\":0,\"tts\":101,\"ttr_eff\":100,\"accept_threshold\":100000,\"band_width\":50000,\"instrument_sealed\":true,\"guards\":[900000,900000,900000,900000,900000,900000,900000],\"reversible\":true,\"vital_floor_breached\":false,\"gov_floor_breached\":false,\"gov_corrupt\":false,\"lethal_omission\":false,\"reopen_sealed\":false,\"clocks_missing\":false,\"basin_unverified\":false}}}}}}",
            encode_hex(&u_sig),
            encode_hex(u_bytes),
            encode_hex(&[0x55; 32]),
        );
        let step_resp = state.dispatch_json_rpc_line(&step_req);
        assert!(step_resp.contains("\"regime_tag\":0") && step_resp.contains("\"action_set\":0"));

        // 3. Reconcile witness + epoch_advance + dtn + contestation + diagnose_off_path.
        let witness = SignedWitness {
            issuer: w_pk,
            subject: [0xEE; 32],
            epoch: 0,
            conductance_millionths: 800_000,
            digest: [0x66; 32],
        };
        let mut w_msg = [0_u8; 16 + stoch_crdt::WITNESS_PAYLOAD_LEN];
        w_msg[0..16].copy_from_slice(DOMAIN_WITNESS_V1);
        w_msg[16..].copy_from_slice(&witness.canonical_payload());
        let w_sig = rec_sk.sign(&w_msg).to_bytes();
        let wit_req = format!(
            "{{\"jsonrpc\":\"2.0\",\"id\":5,\"method\":\"membrane.reconcile_witness\",\"params\":{{\"auth_token\":\"{token_hex}\",\"subject\":\"{}\",\"epoch\":0,\"max_byzantine\":0,\"custody_epoch\":0,\"envelopes\":[{{\"issuer\":\"{rec_pk_hex}\",\"subject\":\"{}\",\"epoch\":0,\"conductance_millionths\":800000,\"digest\":\"{}\",\"issuer_sig\":\"{}\"}}]}}}}"
            ,
            encode_hex(&[0xEE; 32]),
            encode_hex(&[0xEE; 32]),
            encode_hex(&[0x66; 32]),
            encode_hex(&w_sig),
        );
        assert!(state.dispatch_json_rpc_line(&wit_req).contains("\"conflicted\":false"));

        // 4. submit_contestation persists durably into CONTESTATIONS.
        let c_seal = [0x91; 32];
        let c_stmt = "observed metric gaming";
        let c_payload = ContestationRecord::signing_payload(2, &c_seal, true, c_stmt.as_bytes());
        let c_sig = rec_sk.sign(&c_payload).to_bytes();
        let contest_req = format!(
            "{{\"jsonrpc\":\"2.0\",\"id\":6,\"method\":\"membrane.submit_contestation\",\"params\":{{\"auth_token\":\"{token_hex}\",\"issuer_pk\":\"{rec_pk_hex}\",\"epoch\":2,\"target_seal_hash\":\"{}\",\"delta_status_zero\":true,\"statement\":\"{c_stmt}\",\"signature\":\"{}\"}}}}",
            encode_hex(&c_seal),
            encode_hex(&c_sig),
        );
        let contest_resp = state.dispatch_json_rpc_line(&contest_req);
        assert!(contest_resp.contains("\"seq\":1") && contest_resp.contains("\"verified\":true"));
        assert_eq!(
            state.ledger.read_contestation(1).expect("persisted").statement,
            c_stmt.as_bytes()
        );

        // 5. accept_sentence returns full Verdict fields and quarantines on a step-2 paraconsistent glut.
        let mk_cert_json = |seq: u64| {
            let mut c = TransportDelegationCert {
                sovereign_pk: sov_sk.verifying_key().to_bytes(),
                transport_pk: trn_sk.verifying_key().to_bytes(),
                delegation_seq: seq,
                issued_at: 100,
                ttl_secs: 600,
                sovereign_sig: [0; 64],
                transport_pop_sig: [0; 64],
            };
            c.sovereign_sig = sov_sk.sign(&c.canonical_payload()).to_bytes();
            c.transport_pop_sig = trn_sk.sign(&c.pop_message()).to_bytes();
            format!(
                "{{\"sovereign_pk\":\"{}\",\"transport_pk\":\"{}\",\"delegation_seq\":\"{seq}\",\"issued_at\":\"100\",\"ttl_secs\":600,\"sovereign_sig\":\"{}\",\"transport_pop_sig\":\"{}\"}}",
                encode_hex(&c.sovereign_pk),
                encode_hex(&c.transport_pk),
                encode_hex(&c.sovereign_sig),
                encode_hex(&c.transport_pop_sig),
            )
        };
        let cert2_json = mk_cert_json(2);
        let cert3_json = mk_cert_json(3);
        let sent_step = "{\"l\":200,\"u\":400,\"c\":120,\"b\":0,\"r\":1000,\"n_eff\":1000,\"defect\":0,\"guards\":[500000,500000,500000,500000,500000,500000,500000],\"accept_threshold\":100000,\"band_width\":50000,\"budget\":1000,\"elapsed\":10,\"proposition\":0,\"site\":0,\"step_index\":-1,\"reopen_sealed\":false}";
        let glut_claim = "{\"fde_state\":\"Both\",\"local_consistency\":\"Consistent\"}";
        let sent_u = encode_hex(u_bytes);
        let sent_sig = encode_hex(&u_sig);
        let sent_req = format!(
            "{{\"jsonrpc\":\"2.0\",\"id\":7,\"method\":\"membrane.accept_sentence\",\"params\":{{\"auth_token\":\"{token_hex}\",\"steps\":[{{\"cert\":{cert2_json},\"control_sig\":\"{sent_sig}\",\"canonical_u_hex\":\"{sent_u}\",\"ucan_cid\":\"{}\",\"envelope_digest\":\"{env_hex}\",\"valid_ts\":\"100\",\"tx_ts\":\"100\",\"now_secs\":\"150\",\"sentence\":{sent_step}}},{{\"cert\":{cert3_json},\"control_sig\":\"{sent_sig}\",\"canonical_u_hex\":\"{sent_u}\",\"ucan_cid\":\"{}\",\"envelope_digest\":\"{env_hex}\",\"valid_ts\":\"100\",\"tx_ts\":\"100\",\"now_secs\":\"150\",\"sentence\":{sent_step},\"claim\":{glut_claim}}}]}}}}",
            encode_hex(&[0x56; 32]),
            encode_hex(&[0x57; 32]),
        );
        let sent_resp = state.dispatch_json_rpc_line(&sent_req);
        assert!(
            sent_resp.contains("\"verdict_tag\":3")
                && sent_resp.contains("\"core_verdict_tag\":0")
                && sent_resp.contains("\"admissible\":false")
                && sent_resp.contains("\"paraconsistent\":\"QuarantineGlut\"")
                && sent_resp.contains("\"margin\":0")
                && sent_resp.contains("\"at_step\":-1"),
            "unexpected sent_resp: {sent_resp}"
        );

        // Concurrent UDS listener test: idle client 1 MUST NOT block client 2 (with SO_PEERCRED).
        let handle = std::thread::spawn(move || {
            serve_uds(&sock_path, &mut state, Some(2)).expect("serve uds");
        });
        while !dir.join("run/membrane.sock").exists() {
            std::thread::sleep(std::time::Duration::from_millis(5));
        }
        let idle_client = UnixStream::connect(dir.join("run/membrane.sock")).expect("connect idle");
        verify_peer_same_uid(&idle_client).expect("same UID peercred");

        let mut fast_client = UnixStream::connect(dir.join("run/membrane.sock")).expect("connect fast");
        let diag_req = format!(
            "{{\"jsonrpc\":\"2.0\",\"id\":10,\"method\":\"membrane.diagnose_off_path\",\"params\":{{\"auth_token\":\"{token_hex}\",\"triples\":[{{\"s_epi\":800000,\"s_vital\":600000,\"s_gov\":700000,\"theta_basin\":500000,\"absorbed\":false,\"reserve\":100}}]}}}}\n"
        );
        fast_client.write_all(diag_req.as_bytes()).expect("write");
        fast_client.flush().expect("flush");
        drop(fast_client.shutdown(std::net::Shutdown::Write));
        let mut resp = String::new();
        BufReader::new(fast_client).read_line(&mut resp).expect("read");
        assert!(resp.contains("\"binding_axis\":2") && resp.contains("\"ex_post_only\":true"));
        drop(idle_client);
        handle.join().expect("join server");

        let _ = fs::remove_dir_all(&dir);
    }
}
