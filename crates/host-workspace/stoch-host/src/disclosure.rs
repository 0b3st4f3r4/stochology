//! Two-level disclosure interface keeping synchronous operator cues strictly within 10 bits/s
//! while relegating forensic ledger drilldowns to off-shift inspection.

use std::collections::{BTreeMap, BTreeSet, VecDeque};

use ed25519_dalek::{Signature, VerifyingKey};
use stoch_core::{Axis, Regime, SCALE};
use stoch_crdt::{BundlePriority, CrdtError, PriorityBundle, StoreCarryQueue};
use stoch_custody::{CustodyHeads, CustodyLedger};
use stoch_math::CoddValue;

use crate::emergency::AlgedonicHaltLatch;
use crate::metrics::{LockFreeMetrics, MetricsSnapshot};
use crate::{HostError, RetrospectiveAudit};

const DOMAIN_S3STAR_QUARANTINE: &[u8] = b"stoch-host/s3star-quarantine/v1";
const DOMAIN_S3STAR_QUARANTINE_CLEAR: &[u8] = b"stoch-host/s3star-quarantine-clear/v2";
const DOMAIN_S3STAR_QUARANTINE_CLEAR_V1: &[u8] = b"stoch-host/s3star-quarantine-clear/v1";
const DOMAIN_IMMINENT_OVERFLOW: &[u8] = b"stoch-host/imminent-overflow/v2";
const DOMAIN_IMMINENT_OVERFLOW_INSPECTED: &[u8] = b"stoch-host/imminent-overflow-inspected/v2";
const DOMAIN_IMMINENT_OVERFLOW_INSPECTED_V1: &[u8] =
    b"stoch-host/imminent-overflow-inspected/v1";
const DOMAIN_IMMINENT_OVERFLOW_CLEAR: &[u8] = b"stoch-host/imminent-overflow-clear/v2";
const DOMAIN_IMMINENT_OVERFLOW_CLEAR_V1: &[u8] = b"stoch-host/imminent-overflow-clear/v1";
const DOMAIN_DISCRETIONARY_OVERFLOW: &[u8] = b"stoch-host/discretionary-overflow/v2";
const DOMAIN_DISCRETIONARY_OVERFLOW_INSPECTED: &[u8] =
    b"stoch-host/discretionary-overflow-inspected/v2";
const DOMAIN_DISCRETIONARY_OVERFLOW_INSPECTED_V1: &[u8] =
    b"stoch-host/discretionary-overflow-inspected/v1";
const DOMAIN_DISCRETIONARY_OVERFLOW_CLEAR: &[u8] = b"stoch-host/discretionary-overflow-clear/v2";
const DOMAIN_DISCRETIONARY_OVERFLOW_CLEAR_V1: &[u8] =
    b"stoch-host/discretionary-overflow-clear/v1";
const DOMAIN_WATCHDOG_OVERFLOW: &[u8] = b"stoch-host/watchdog-overflow/v1";
const DOMAIN_NOVELTY_ADMIT: &[u8] = b"stoch-host/novelty-admit/v1";
const DOMAIN_NOVELTY_CONSUMED: &[u8] = b"stoch-host/novelty-consumed/v2";
const DOMAIN_NOVELTY_CONSUMED_V1: &[u8] = b"stoch-host/novelty-consumed/v1";
const DOMAIN_NOVELTY_KEY_ERA_V1: &[u8] = b"stoch-host/novelty-key-era/v1";
const DOMAIN_NOVELTY_DISCRETIONARY_SIG: &[u8] = b"stoch-host/novelty-discretionary-sig/v1";
const DOMAIN_NOVELTY_IMMINENT_SIG: &[u8] = b"stoch-host/novelty-imminent-sig/v1";
const DOMAIN_NOVELTY_WATCHDOG_SIG: &[u8] = b"stoch-host/novelty-watchdog-sig/v1";
const DOMAIN_DTN_SUBMIT_V1: &[u8] = b"stoch-host/dtn-submit-sig/v1";
const DOMAIN_DTN_MIXTURE_V1: &[u8] = b"stoch-host/dtn-mixture-sig/v1";
const MAX_SEALED_OVERFLOW_PAYLOAD_BYTES: usize = 4096;
const MAX_SEEN_DTN_DIGESTS: usize = 4096;
const MAX_TRACKED_CUE_SECS: usize = 4096;
const DEFAULT_MAX_FUTURE_SKEW_SECS: u64 = 60;
const MAX_CONFIGURABLE_FUTURE_SKEW_SECS: u64 = 2048;

type RehydratedNoveltyRecord = (u64, [u8; 32], [u8; 32], Vec<u8>);

/// Explicit structural outcome returned by [`AlgedonicDispatcher::submit_authenticated_detailed`]
/// and [`AlgedonicDispatcher::submit_mixture_authenticated_detailed`] separating human cue emission,
/// `StoreCarryQueue` admission/eviction, sequential detector updates, and total state mutation (`F2`).
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub struct DtnSubmissionOutcome {
    /// Whether a synchronous Level-1 human cue was emitted inside `calibrated_bits_per_sec`.
    pub cued: bool,
    /// Whether a bundle was admitted into `StoreCarryQueue` (including evicting lower priority).
    pub enqueued: bool,
    /// Whether `FixedECusum` or `FixedMixtureEProcess` state updated (including trigger+reset).
    pub detector_mutated: bool,
    /// Whether ANY dispatcher state (queue, detector, token bucket, or sentinel clock) mutated.
    pub state_mutated: bool,
}

/// Compact 3-bit regime discriminant matching `stoch_core::Regime::tag()`.
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
#[repr(u8)]
pub enum RegimeTag {
    /// Regime I buffered action (`0`).
    BufferedAction = 0,
    /// Regime II fractional probe (`1`).
    ReversibleFractionalProbe = 1,
    /// Inward margin-recovery action (`2`).
    InwardAction = 2,
    /// Quarantine on missing reading (`3`).
    Quarantine = 3,
    /// Regime III-B algedonic halt (`4`).
    AlgedonicHalt = 4,
    /// No action (`5`).
    NoAction = 5,
}

impl RegimeTag {
    /// Maps a live [`stoch_core::Regime`] to its 3-bit display tag.
    #[must_use]
    pub const fn from_regime(regime: &Regime) -> Self {
        match regime {
            Regime::BufferedAction => Self::BufferedAction,
            Regime::ReversibleFractionalProbe { .. } => Self::ReversibleFractionalProbe,
            Regime::InwardAction { .. } => Self::InwardAction,
            Regime::Quarantine { .. } => Self::Quarantine,
            Regime::AlgedonicHalt { .. } => Self::AlgedonicHalt,
            Regime::NoAction => Self::NoAction,
        }
    }

    fn from_bits(bits: u8) -> Result<Self, HostError> {
        match bits {
            0 => Ok(Self::BufferedAction),
            1 => Ok(Self::ReversibleFractionalProbe),
            2 => Ok(Self::InwardAction),
            3 => Ok(Self::Quarantine),
            4 => Ok(Self::AlgedonicHalt),
            5 => Ok(Self::NoAction),
            _ => Err(HostError::InvalidCueEncoding("invalid 3-bit regime tag")),
        }
    }
}

/// Compact 2-bit axis discriminant (`0..=3`).
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
#[repr(u8)]
pub enum BindingAxisTag {
    /// No axis currently named (`0`).
    None = 0,
    /// Epistemic margin (`1`).
    Epistemic = 1,
    /// Vital margin (`2`).
    Vital = 2,
    /// Institutional governance margin (`3`).
    Governance = 3,
}

impl BindingAxisTag {
    /// Encodes an optional `stoch_core::Axis`.
    #[must_use]
    pub const fn from_option(axis: Option<Axis>) -> Self {
        match axis {
            None => Self::None,
            Some(Axis::Epistemic) => Self::Epistemic,
            Some(Axis::Vital) => Self::Vital,
            Some(Axis::Governance) => Self::Governance,
        }
    }

    fn from_bits(bits: u8) -> Result<Self, HostError> {
        match bits {
            0 => Ok(Self::None),
            1 => Ok(Self::Epistemic),
            2 => Ok(Self::Vital),
            3 => Ok(Self::Governance),
            _ => Err(HostError::InvalidCueEncoding("invalid 2-bit binding axis")),
        }
    }
}

/// Compact 2-bit Codd relational intake discriminant (`0..=3`).
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
#[repr(u8)]
pub enum CoddStatusTag {
    /// Known scalar observation (`0`).
    Known = 0,
    /// Applicable yet unobserved / unpowered `A-mark` (`1`).
    ApplicableUnknown = 1,
    /// Inapplicable `I-mark` (`2`).
    Inapplicable = 2,
    /// Pre-schema excluded (`3`).
    NotAskable = 3,
}

impl CoddStatusTag {
    /// Classifies a [`CoddValue`] into its 2-bit tag.
    #[must_use]
    pub const fn from_codd(val: CoddValue) -> Self {
        match val {
            CoddValue::Known(_) => Self::Known,
            CoddValue::ApplicableUnknown => Self::ApplicableUnknown,
            CoddValue::Inapplicable => Self::Inapplicable,
            CoddValue::NotAskable => Self::NotAskable,
        }
    }

    fn from_bits(bits: u8) -> Result<Self, HostError> {
        match bits {
            0 => Ok(Self::Known),
            1 => Ok(Self::ApplicableUnknown),
            2 => Ok(Self::Inapplicable),
            3 => Ok(Self::NotAskable),
            _ => Err(HostError::InvalidCueEncoding("invalid 2-bit Codd status")),
        }
    }
}

/// Level 1 synchronous operator cue packed into 1 byte (`8 bits/cue`, strictly within
/// the `10 bits/s` deliberate-attention ceiling at cue rates `<= 1 cue/s`).
///
/// Bit layout (`LSB -> MSB`):
/// - bits `0..=2`: `regime` (3 bits)
/// - bits `3..=4`: `binding_axis` (2 bits)
/// - bit  `5`:     `algedonic` flag (1 bit)
/// - bits `6..=7`: `codd_status` (2 bits)
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub struct Level1Cue {
    /// Step regime tag.
    pub regime: RegimeTag,
    /// Binding / stressed axis indicator.
    pub binding_axis: BindingAxisTag,
    /// High-priority algedonic bypass indicator.
    pub algedonic: bool,
    /// Intake telemetry null-semantics indicator.
    pub codd_status: CoddStatusTag,
}

impl Level1Cue {
    /// Returns `true` iff emitting one 8-bit cue at `cues_per_sec` stays within
    /// the nominal `10 bits/s` synchronous human deliberation context (`8 * cues_per_sec <= 10`).
    #[must_use]
    pub const fn within_throughput_ceiling(cues_per_sec: u32) -> bool {
        Self::within_calibrated_ceiling(cues_per_sec, 10)
    }

    /// Returns `true` iff emitting cues at `cues_per_sec` (`8` bits per cue) stays within the
    /// locally calibrated human deliberation capacity `calibrated_bits_per_sec > 0`.
    #[must_use]
    pub const fn within_calibrated_ceiling(
        cues_per_sec: u32,
        calibrated_bits_per_sec: u32,
    ) -> bool {
        calibrated_bits_per_sec > 0
            && (cues_per_sec as u64).saturating_mul(8) <= (calibrated_bits_per_sec as u64)
    }

    /// Packs the cue into exactly 8 bits (`1` byte), well within the `10 bits/s` ceiling at `<= 1 cue/s`.
    #[must_use]
    pub const fn pack(self) -> u8 {
        (self.regime as u8 & 0b111)
            | (((self.binding_axis as u8) & 0b11) << 3)
            | (if self.algedonic { 1 << 5 } else { 0 })
            | (((self.codd_status as u8) & 0b11) << 6)
    }

    /// Decodes an 8-bit packed cue back into validated enums.
    pub fn unpack(byte: u8) -> Result<Self, HostError> {
        let regime = RegimeTag::from_bits(byte & 0b111)?;
        let binding_axis = BindingAxisTag::from_bits((byte >> 3) & 0b11)?;
        let algedonic = ((byte >> 5) & 0b1) == 1;
        let codd_status = CoddStatusTag::from_bits((byte >> 6) & 0b11)?;
        Ok(Self {
            regime,
            binding_axis,
            algedonic,
            codd_status,
        })
    }
}

/// Level 2 off-shift diagnostic drilldown strictly separated from synchronous live triage.
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub struct Level2AuditDrilldown {
    /// Authenticated custody tape head summary.
    pub custody_heads: CustodyHeads,
    /// Retrospective ex-post triad/basin audit view.
    pub retrospective_audit: RetrospectiveAudit,
    /// Lock-free host metrics snapshot.
    pub metrics: MetricsSnapshot,
}

const DEFAULT_MAX_ISSUERS: usize = 1024;

/// Integer-only per-sender token bucket bounding discretionary alerts inside the
/// `10 bits/s` (`8 bits/cue`) synchronous human deliberation ceiling (`Ch. 95`, `Frente E`),
/// with bounded issuer cardinality (`max_issuers`) and optional attested issuer registry against
/// Sybil key growth.
#[derive(Clone, Debug)]
pub struct IssuerTokenBucket {
    burst_cap_bits: u64,
    refill_bits_per_sec: u64,
    max_issuers: usize,
    allowed_issuers: Option<BTreeSet<[u8; 32]>>,
    buckets: BTreeMap<[u8; 32], (u64, u64)>,
}

impl IssuerTokenBucket {
    /// Creates a token bucket with `burst_cap_bits >= 8` and integer `refill_bits_per_sec <= 10`.
    pub fn new(burst_cap_bits: u64, refill_bits_per_sec: u64) -> Result<Self, HostError> {
        if burst_cap_bits < 8 || refill_bits_per_sec == 0 || refill_bits_per_sec > 10 {
            return Err(HostError::InvalidConfiguration(
                "IssuerTokenBucket requires burst_cap_bits >= 8 and 1 <= refill_bits_per_sec <= 10",
            ));
        }
        Ok(Self {
            burst_cap_bits,
            refill_bits_per_sec,
            max_issuers: DEFAULT_MAX_ISSUERS,
            allowed_issuers: None,
            buckets: BTreeMap::new(),
        })
    }

    /// Creates a token bucket pre-populated and capacity-sized for an attested registry
    /// (`max_issuers == issuers.len()`), guaranteeing one unpinnable slot per worker.
    pub fn new_attested(
        burst_cap_bits: u64,
        refill_bits_per_sec: u64,
        issuers: BTreeSet<[u8; 32]>,
    ) -> Result<Self, HostError> {
        if issuers.is_empty() {
            return Err(HostError::InvalidConfiguration(
                "IssuerTokenBucket::new_attested requires non-empty issuer registry",
            ));
        }
        let cap = issuers.len();
        Ok(Self::new(burst_cap_bits, refill_bits_per_sec)?
            .with_max_issuers(cap)?
            .with_attested_registry(issuers))
    }

    /// Configures a strict cardinality bound `max_issuers >= 1` (and `>= allowed_issuers.len()`
    /// when attested) preventing unbounded Sybil map growth or colluding-key starvation.
    pub fn with_max_issuers(mut self, max_issuers: usize) -> Result<Self, HostError> {
        if max_issuers == 0
            || self
                .allowed_issuers
                .as_ref()
                .is_some_and(|allowed| max_issuers < allowed.len())
        {
            return Err(HostError::InvalidConfiguration(
                "IssuerTokenBucket requires max_issuers >= 1 and >= attested registry size",
            ));
        }
        self.max_issuers = max_issuers;
        Ok(self)
    }

    /// Binds admission strictly to a pre-attested set of credential public keys / identifiers,
    /// sizing `max_issuers` to accommodate every attested member without slot pinning.
    #[must_use]
    pub fn with_attested_registry(mut self, issuers: BTreeSet<[u8; 32]>) -> Self {
        self.max_issuers = self.max_issuers.max(issuers.len().max(1));
        self.allowed_issuers = Some(issuers);
        self
    }

    /// Maximum distinct issuers tracked concurrently by this bucket.
    #[must_use]
    pub const fn max_issuers(&self) -> usize {
        self.max_issuers
    }

    /// Number of currently tracked issuer entries.
    #[must_use]
    pub fn tracked_issuers(&self) -> usize {
        self.buckets.len()
    }

    /// Returns `true` when `issuer` is permitted under any configured attested registry.
    #[must_use]
    pub fn is_attested(&self, issuer: &[u8; 32]) -> bool {
        self.allowed_issuers
            .as_ref()
            .is_none_or(|allowed| allowed.contains(issuer))
    }

    /// Returns `true` if `issuer` currently holds an active bucket entry.
    #[must_use]
    pub fn contains(&self, issuer: &[u8; 32]) -> bool {
        self.buckets.contains_key(issuer)
    }

    /// Consumes `cost_bits` (typically `8` for one [`Level1Cue`]) for `issuer` at `now_secs`.
    /// Returns `true` if admitted and `false` if unattested, bucket-saturated, or rate-shed.
    pub fn try_consume(&mut self, issuer: [u8; 32], cost_bits: u64, now_secs: u64) -> bool {
        self.try_consume_preserving_active(issuer, cost_bits, now_secs, |_| false)
    }

    /// Consumes `cost_bits` for `issuer` at `now_secs`, never evicting any tracked key for which
    /// `preserve(&key)` returns `true` when recycling idle slots under `max_issuers` saturation.
    pub fn try_consume_preserving_active<F>(
        &mut self,
        issuer: [u8; 32],
        cost_bits: u64,
        now_secs: u64,
        preserve: F,
    ) -> bool
    where
        F: Fn(&[u8; 32]) -> bool,
    {
        if !self.is_attested(&issuer) {
            return false;
        }
        if !self.buckets.contains_key(&issuer) && self.buckets.len() >= self.max_issuers {
            let idle_key = self.buckets.iter().find_map(|(&k, &(tokens, last_ts))| {
                if preserve(&k) {
                    return None;
                }
                if now_secs >= last_ts {
                    let elapsed = now_secs - last_ts;
                    let refilled = tokens
                        .saturating_add(elapsed.saturating_mul(self.refill_bits_per_sec))
                        .min(self.burst_cap_bits);
                    if refilled >= self.burst_cap_bits {
                        return Some(k);
                    }
                }
                None
            });
            if let Some(evict) = idle_key {
                self.buckets.remove(&evict);
            } else {
                return false;
            }
        }
        let entry = self
            .buckets
            .entry(issuer)
            .or_insert((self.burst_cap_bits, now_secs));
        let (tokens, last_ts) = *entry;
        let elapsed = now_secs.saturating_sub(last_ts);
        let refilled = tokens
            .saturating_add(elapsed.saturating_mul(self.refill_bits_per_sec))
            .min(self.burst_cap_bits);
        if refilled < cost_bits {
            *entry = (refilled, now_secs.max(last_ts));
            return false;
        }
        *entry = (refilled - cost_bits, now_secs.max(last_ts));
        true
    }
}

/// Integer-only fixed-point `e`-CUSUM sequential detector (`SCALE = 1_000_000`, zero floats).
///
/// Updates `S_t = max(SCALE, floor((S_{t-1} * e_t) / SCALE))` in checked `i128` arithmetic
/// with zero status discounting (`delta_status == 0`) across discretionary alerts.
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub struct FixedECusum {
    stat_millionths: i64,
    threshold_millionths: i64,
}

impl FixedECusum {
    /// Creates a new `e`-CUSUM accumulator with strict trigger `threshold_millionths > SCALE`.
    pub fn new(threshold_millionths: i64) -> Result<Self, HostError> {
        if threshold_millionths <= SCALE {
            return Err(HostError::InvalidConfiguration(
                "FixedECusum requires threshold_millionths > SCALE",
            ));
        }
        Ok(Self {
            stat_millionths: SCALE,
            threshold_millionths,
        })
    }

    /// Current `e`-CUSUM statistic in millionths (`>= SCALE`).
    #[must_use]
    pub const fn statistic(&self) -> i64 {
        self.stat_millionths
    }

    /// Updates the sequential statistic with strictly positive evidence multiplier `e_t_millionths`
    /// (`SCALE = 1_000_000` is neutral) under Cromwell's rule and returns `true` when `S_t >= threshold`.
    pub fn update(&mut self, e_t_millionths: i64) -> Result<bool, HostError> {
        if e_t_millionths <= 0 {
            return Err(HostError::InvalidConfiguration(
                "FixedECusum requires strictly positive e_t_millionths (Cromwell bound)",
            ));
        }
        let prod = (i128::from(self.stat_millionths) * i128::from(e_t_millionths)) / i128::from(SCALE);
        let next = i64::try_from(prod).unwrap_or(i64::MAX).max(SCALE);
        self.stat_millionths = next;
        Ok(next >= self.threshold_millionths)
    }

    /// Resets `S_t` back to the neutral floor `SCALE`.
    pub fn reset(&mut self) {
        self.stat_millionths = SCALE;
    }
}

#[derive(Clone, PartialEq, Eq, Debug)]
enum MixtureHorizonMode {
    SingleTrajectory(Vec<(u64, i32)>),
    StartHorizon {
        h_mix: usize,
        step_count: usize,
        trajectories: Vec<Vec<(u64, i32)>>,
    },
    UnboundedPrior {
        step_count: usize,
        accumulators: Vec<(u64, i32)>,
    },
}

/// Integer-only fixed-point anytime-valid mixture *e*-process across `K >= 1` alternative components
/// represented in exact binary mantissa-exponent form `(mantissa, exp2)` (`SCALE <= mantissa < 2 * SCALE`
/// down to extreme underflow) with zero upward rounding and zero floating-point arithmetic,
/// preserving $\mathbb{E}_{H_0}[E_t] \le 1$ and Ville's inequality across any step count and
/// supporting both `Appendix A §A.3 (19)` start-time horizon mixtures and $O(1)$-memory
/// $w_k = 1 / (k(k+1))$ changepoint priors.
#[derive(Clone, PartialEq, Eq, Debug)]
pub struct FixedMixtureEProcess {
    mode: MixtureHorizonMode,
    num_components: usize,
    threshold_millionths: i64,
}

impl FixedMixtureEProcess {
    const fn scale_u64() -> u64 {
        if SCALE > 0 {
            SCALE as u64
        } else {
            1_000_000
        }
    }

    fn mul_floor(mantissa: u64, mut exp2: i32, ev_u64: u64) -> (u64, i32) {
        if mantissa == 0 || ev_u64 == 0 {
            return (0, 0);
        }
        let scale = u128::from(Self::scale_u64());
        let mut prod = u128::from(mantissa) * u128::from(ev_u64);
        while prod < scale * scale && exp2 > i32::MIN + 64 {
            prod <<= 1;
            exp2 -= 1;
        }
        let mut q = prod / scale;
        while q >= 2 * scale {
            q >>= 1;
            exp2 = exp2.saturating_add(1);
        }
        (u64::try_from(q).unwrap_or(u64::MAX), exp2)
    }

    fn add_floor(a: (u64, i32), b: (u64, i32)) -> (u64, i32) {
        if a.0 == 0 {
            return b;
        }
        if b.0 == 0 {
            return a;
        }
        let ((hi_m, mut hi_e), (lo_m, lo_e)) = if a.1 >= b.1 { (a, b) } else { (b, a) };
        let diff = hi_e.saturating_sub(lo_e);
        if diff >= 64 {
            return (hi_m, hi_e);
        }
        let shift = u32::try_from(diff).unwrap_or(63);
        let scale = u128::from(Self::scale_u64());
        let mut sum = u128::from(hi_m) + (u128::from(lo_m) >> shift);
        while sum >= 2 * scale {
            sum >>= 1;
            hi_e = hi_e.saturating_add(1);
        }
        (u64::try_from(sum).unwrap_or(u64::MAX), hi_e)
    }

    fn unit_weight_pair(k: usize) -> (u64, i32) {
        let ku = u128::try_from(k).unwrap_or(1);
        let denom = ku.saturating_mul(ku.saturating_add(1)).max(1);
        let scale = u128::from(Self::scale_u64());
        let mut exp2 = 0_i32;
        let mut numer = scale;
        while numer < scale.saturating_mul(denom) && exp2 > i32::MIN + 64 {
            numer <<= 1;
            exp2 -= 1;
        }
        let mut q = numer / denom;
        while q >= 2 * scale {
            q >>= 1;
            exp2 = exp2.saturating_add(1);
        }
        (u64::try_from(q).unwrap_or(0), exp2)
    }

    fn pair_to_millionths(m: u64, e: i32) -> u128 {
        if m == 0 {
            return 0;
        }
        let max_u128 = u128::from(u64::try_from(i64::MAX).unwrap_or(u64::MAX));
        if e >= 0 {
            let shift = u32::try_from(e).unwrap_or(u32::MAX);
            if shift >= 64 {
                max_u128
            } else {
                (u128::from(m) << shift).min(max_u128)
            }
        } else {
            let neg = e.unsigned_abs();
            if neg >= 64 {
                0_u128
            } else {
                u128::from(m >> neg)
            }
        }
    }

    /// Creates an anytime-valid mixture *e*-process over `num_components >= 1` priors (`H_mix = 1`,
    /// `w_1 = 1`) with strict alert threshold `threshold_millionths > SCALE`.
    pub fn new(num_components: usize, threshold_millionths: i64) -> Result<Self, HostError> {
        if num_components == 0 || threshold_millionths <= SCALE {
            return Err(HostError::InvalidConfiguration(
                "FixedMixtureEProcess requires num_components >= 1 and threshold_millionths > SCALE",
            ));
        }
        let scale_u64 = Self::scale_u64();
        Ok(Self {
            mode: MixtureHorizonMode::SingleTrajectory(vec![(scale_u64, 0); num_components]),
            num_components,
            threshold_millionths,
        })
    }

    /// Creates an `Appendix A §A.3 (19)` start-time horizon mixture *e*-process over
    /// `num_components >= 1` priors and uniform start-time weights `w_k = 1 / h_mix` (`1 <= k <= h_mix`).
    pub fn with_start_horizon(
        num_components: usize,
        h_mix: usize,
        threshold_millionths: i64,
    ) -> Result<Self, HostError> {
        if num_components == 0 || h_mix == 0 || threshold_millionths <= SCALE {
            return Err(HostError::InvalidConfiguration(
                "FixedMixtureEProcess::with_start_horizon requires num_components >= 1, h_mix >= 1, and threshold_millionths > SCALE",
            ));
        }
        Ok(Self {
            mode: MixtureHorizonMode::StartHorizon {
                h_mix,
                step_count: 0,
                trajectories: vec![Vec::new(); num_components],
            },
            num_components,
            threshold_millionths,
        })
    }

    /// Creates an $O(1)$-memory anytime-valid changepoint mixture *e*-process using normalized
    /// prior weights `w_k = 1 / (k * (k + 1))` ($\sum_{k=1}^\infty w_k = 1$), remaining sensitive
    /// to abrupt hazards after arbitrarily long calm periods without losing Ville's inequality.
    pub fn with_unbounded_changepoint_prior(
        num_components: usize,
        threshold_millionths: i64,
    ) -> Result<Self, HostError> {
        if num_components == 0 || threshold_millionths <= SCALE {
            return Err(HostError::InvalidConfiguration(
                "FixedMixtureEProcess requires num_components >= 1 and threshold_millionths > SCALE",
            ));
        }
        Ok(Self {
            mode: MixtureHorizonMode::UnboundedPrior {
                step_count: 0,
                accumulators: vec![(0, 0); num_components],
            },
            num_components,
            threshold_millionths,
        })
    }

    /// Current integer mixture statistic `floor(sum_j E_t^{(j)} / K)` in millionths.
    #[must_use]
    pub fn statistic(&self) -> i64 {
        let count = u128::try_from(self.num_components).unwrap_or(1);
        let sum: u128 = match &self.mode {
            MixtureHorizonMode::SingleTrajectory(comps) => comps
                .iter()
                .map(|&(m, e)| Self::pair_to_millionths(m, e))
                .sum(),
            MixtureHorizonMode::StartHorizon {
                h_mix,
                step_count,
                trajectories,
            } => {
                if *step_count == 0 {
                    return SCALE;
                }
                let h_u128 = u128::try_from(*h_mix).unwrap_or(1);
                trajectories
                    .iter()
                    .map(|comp| {
                        let comp_sum: u128 = comp
                            .iter()
                            .map(|&(m, e)| Self::pair_to_millionths(m, e))
                            .sum();
                        comp_sum / h_u128
                    })
                    .sum()
            }
            MixtureHorizonMode::UnboundedPrior {
                step_count,
                accumulators,
            } => {
                if *step_count == 0 {
                    return SCALE;
                }
                accumulators
                    .iter()
                    .map(|&(m, e)| Self::pair_to_millionths(m, e))
                    .sum()
            }
        };
        i64::try_from(sum / count).unwrap_or(i64::MAX)
    }

    /// Updates each mixture component multiplicatively with strictly positive per-step *e*-values
    /// using binary mantissa-exponent normalization and strict floor division (never rounding up),
    /// returning `true` when the anytime-valid mixture meets `threshold_millionths`.
    pub fn update(&mut self, e_components_millionths: &[i64]) -> Result<bool, HostError> {
        if e_components_millionths.len() != self.num_components
            || e_components_millionths.iter().any(|&v| v <= 0)
        {
            return Err(HostError::InvalidConfiguration(
                "FixedMixtureEProcess requires matching length and strictly positive component e-values (Cromwell bound)",
            ));
        }
        let scale_u64 = Self::scale_u64();
        match &mut self.mode {
            MixtureHorizonMode::SingleTrajectory(comps) => {
                for ((mantissa, exp2), &ev) in comps.iter_mut().zip(e_components_millionths.iter())
                {
                    let ev_u64 = u64::try_from(ev).map_err(|_| {
                        HostError::InvalidConfiguration(
                            "e-value conversion overflow in FixedMixtureEProcess",
                        )
                    })?;
                    (*mantissa, *exp2) = Self::mul_floor(*mantissa, *exp2, ev_u64);
                }
            }
            MixtureHorizonMode::StartHorizon {
                h_mix,
                step_count,
                trajectories,
            } => {
                *step_count = step_count.saturating_add(1);
                for (comp, &ev) in trajectories.iter_mut().zip(e_components_millionths.iter()) {
                    let ev_u64 = u64::try_from(ev).map_err(|_| {
                        HostError::InvalidConfiguration(
                            "e-value conversion overflow in FixedMixtureEProcess",
                        )
                    })?;
                    if *step_count <= *h_mix {
                        comp.push((scale_u64, 0));
                    }
                    for pair in comp.iter_mut() {
                        *pair = Self::mul_floor(pair.0, pair.1, ev_u64);
                    }
                }
            }
            MixtureHorizonMode::UnboundedPrior {
                step_count,
                accumulators,
            } => {
                *step_count = step_count.saturating_add(1);
                let wt = Self::unit_weight_pair(*step_count);
                for (acc, &ev) in accumulators.iter_mut().zip(e_components_millionths.iter()) {
                    let ev_u64 = u64::try_from(ev).map_err(|_| {
                        HostError::InvalidConfiguration(
                            "e-value conversion overflow in FixedMixtureEProcess",
                        )
                    })?;
                    let combined = Self::add_floor(*acc, wt);
                    *acc = Self::mul_floor(combined.0, combined.1, ev_u64);
                }
            }
        }
        Ok(self.statistic() >= self.threshold_millionths)
    }

    /// Returns `true` when all active mixture components remain strictly positive (`> 0`).
    #[must_use]
    pub fn is_strictly_positive(&self) -> bool {
        match &self.mode {
            MixtureHorizonMode::SingleTrajectory(comps) => comps.iter().all(|&(m, _)| m > 0),
            MixtureHorizonMode::StartHorizon {
                step_count,
                trajectories,
                ..
            } => *step_count == 0 || trajectories.iter().all(|c| c.iter().all(|&(m, _)| m > 0)),
            MixtureHorizonMode::UnboundedPrior {
                step_count,
                accumulators,
            } => *step_count == 0 || accumulators.iter().all(|&(m, _)| m > 0),
        }
    }

    /// Returns `true` strictly when accumulated evidence rises above neutral capital (`statistic() > SCALE`),
    /// preventing sub-neutral `E_t <= 1` noise from pinning open `IssuerTokenBucket` slots.
    #[must_use]
    pub fn has_non_neutral_evidence(&self) -> bool {
        self.statistic() > SCALE
    }

    /// Returns `true` when the mixture either holds super-neutral capital (`statistic() > SCALE`)
    /// OR tracks active `StartHorizon` / `UnboundedPrior` step history (`step_count > 0`) that must
    /// remain preserved across `IssuerTokenBucket` eviction.
    #[must_use]
    pub fn has_active_history(&self) -> bool {
        if self.has_non_neutral_evidence() {
            return true;
        }
        match &self.mode {
            MixtureHorizonMode::SingleTrajectory(_) => false,
            MixtureHorizonMode::StartHorizon { step_count, .. }
            | MixtureHorizonMode::UnboundedPrior { step_count, .. } => *step_count > 0,
        }
    }

    /// Resets all mixture components back to the neutral starting capital `SCALE`.
    pub fn reset(&mut self) {
        let scale_u64 = Self::scale_u64();
        match &mut self.mode {
            MixtureHorizonMode::SingleTrajectory(comps) => comps.fill((scale_u64, 0)),
            MixtureHorizonMode::StartHorizon {
                step_count,
                trajectories,
                ..
            } => {
                *step_count = 0;
                for comp in trajectories.iter_mut() {
                    comp.clear();
                }
            }
            MixtureHorizonMode::UnboundedPrior {
                step_count,
                accumulators,
            } => {
                *step_count = 0;
                accumulators.fill((0, 0));
            }
        }
    }
}

/// Admission outcome for unmodeled novelty (`Omega_unspec`) hazard claims (`Ch. 40`, `Ch. 85`).
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum NoveltyAdmission {
    /// Admitted to the bounded off-console independent screening buffer.
    AdmittedOffConsole,
    /// Escalated immediately to the independent external/union imminence relay or halt triage.
    ImmediateImminenceRelay,
    /// Rejected by per-credential rate-limiting or unattested key rejection.
    RateLimited,
    /// Quarantined strictly at the saturated issuer credential (`Regime III-A` per-credential
    /// isolation triggering `S3*` inspection without locking out other workers or hardware).
    CredentialQuarantined,
    /// Suppressed as an exact duplicate unmodeled report on the imminence relay.
    DuplicateSuppressed,
    /// Novelty capacity cap saturated; trips fail-closed `Regime III-A` overflow quarantine.
    OverflowQuarantine,
}

/// Per-credential rate-limited, cryptographically deduplicated, and fail-closed intake gate
/// separating attested watchdog survival-clock escalations from worker-credential `Omega_unspec`
/// reports (`Ch. 40`, `Ch. 85`).
pub struct NoveltyIntakeGate<T> {
    bucket: IssuerTokenBucket,
    imminent_bucket: IssuerTokenBucket,
    watchdog_bucket: IssuerTokenBucket,
    custodian_pk: [u8; 32],
    s3_star_auditor_pk: [u8; 32],
    max_pending: usize,
    max_per_issuer_pending: usize,
    max_immediate: usize,
    max_clock_alerts: usize,
    max_per_issuer_immediate: usize,
    max_per_watchdog_clock: usize,
    max_overflow_spill: usize,
    s3_star_quarantine_events: usize,
    imminent_overflow_events: usize,
    discretionary_overflow_events: usize,
    watchdog_overflow_events: usize,
    overflow_escalation_seq: u64,
    overflow_last_sec: u64,
    overflow_s3_star_escalation: bool,
    discretionary_overflow_throttle: bool,
    discretionary_overflow_seq: u64,
    discretionary_overflow_last_sec: u64,
    hydrated: bool,
    pending: VecDeque<(u64, [u8; 32], [u8; 32], T)>,
    pending_by_issuer: BTreeMap<[u8; 32], usize>,
    discretionary_overflow_by_issuer: BTreeMap<[u8; 32], usize>,
    active_pending_fingerprints: BTreeSet<[u8; 32]>,
    discretionary_overflow_fingerprints: BTreeSet<[u8; 32]>,
    immediate_relay: VecDeque<(u64, [u8; 32], [u8; 32], T)>,
    overflow_spill: VecDeque<(u64, [u8; 32], [u8; 32], T)>,
    immediate_by_issuer: BTreeMap<[u8; 32], usize>,
    overflow_by_issuer: BTreeMap<[u8; 32], usize>,
    quarantined_issuers: BTreeSet<[u8; 32]>,
    quarantine_seq: BTreeMap<[u8; 32], u64>,
    quarantine_last_sec: BTreeMap<[u8; 32], u64>,
    clock_alerts: VecDeque<(u64, [u8; 32], [u8; 32], T)>,
    clock_by_watchdog: BTreeMap<[u8; 32], usize>,
    active_clock_fingerprints: BTreeSet<[u8; 32]>,
    watchdog_overflow_fingerprints: BTreeSet<[u8; 32]>,
    active_imminent_fingerprints: BTreeSet<[u8; 32]>,
    overflow_fingerprints: BTreeSet<[u8; 32]>,
    imminent_corroborators: BTreeMap<[u8; 32], BTreeSet<[u8; 32]>>,
    uninspected_imminent_ledger_seqs: VecDeque<(u64, [u8; 32], [u8; 32])>,
    uninspected_discretionary_ledger_seqs: VecDeque<(u64, [u8; 32], [u8; 32])>,
    rehydrated_imminent_overflow: VecDeque<RehydratedNoveltyRecord>,
    rehydrated_discretionary_overflow: VecDeque<RehydratedNoveltyRecord>,
    rehydrated_clock_alerts: VecDeque<RehydratedNoveltyRecord>,
    rehydrated_immediate: VecDeque<RehydratedNoveltyRecord>,
    rehydrated_pending: VecDeque<RehydratedNoveltyRecord>,
    issuer_last_sec: BTreeMap<[u8; 32], u64>,
    watchdog_last_sec: BTreeMap<[u8; 32], u64>,
    allowed_watchdogs: Option<BTreeSet<[u8; 32]>>,
    key_era_seq: u64,
    historical_workers: BTreeSet<[u8; 32]>,
    historical_watchdogs: BTreeSet<[u8; 32]>,
}

impl<T> NoveltyIntakeGate<T> {
    fn new(
        max_pending: usize,
        burst_cap_bits: u64,
        refill_bits_per_sec: u64,
        custodian_pk: [u8; 32],
        s3_star_auditor_pk: [u8; 32],
    ) -> Result<Self, HostError> {
        if max_pending == 0 {
            return Err(HostError::InvalidConfiguration(
                "NoveltyIntakeGate requires max_pending >= 1",
            ));
        }
        if custodian_pk == s3_star_auditor_pk {
            return Err(HostError::LeaseViolation(
                "NoveltyIntakeGate requires s3_star_auditor_pk distinct from custodian_pk",
            ));
        }
        if VerifyingKey::from_bytes(&s3_star_auditor_pk).is_err() {
            return Err(HostError::MalformedSignature);
        }
        let default_per_issuer_imm = usize::try_from((burst_cap_bits / 8).max(1))
            .unwrap_or(1)
            .min(max_pending);
        Ok(Self {
            bucket: IssuerTokenBucket::new(burst_cap_bits, refill_bits_per_sec)?,
            imminent_bucket: IssuerTokenBucket::new(burst_cap_bits, refill_bits_per_sec)?,
            watchdog_bucket: IssuerTokenBucket::new(burst_cap_bits, refill_bits_per_sec)?,
            custodian_pk,
            s3_star_auditor_pk,
            max_pending,
            max_per_issuer_pending: 1,
            max_immediate: max_pending,
            max_clock_alerts: max_pending,
            max_per_issuer_immediate: default_per_issuer_imm,
            max_per_watchdog_clock: 1,
            max_overflow_spill: max_pending,
            s3_star_quarantine_events: 0,
            imminent_overflow_events: 0,
            discretionary_overflow_events: 0,
            watchdog_overflow_events: 0,
            overflow_escalation_seq: 0,
            overflow_last_sec: 0,
            overflow_s3_star_escalation: false,
            discretionary_overflow_throttle: false,
            discretionary_overflow_seq: 0,
            discretionary_overflow_last_sec: 0,
            hydrated: false,
            pending: VecDeque::with_capacity(max_pending),
            pending_by_issuer: BTreeMap::new(),
            discretionary_overflow_by_issuer: BTreeMap::new(),
            active_pending_fingerprints: BTreeSet::new(),
            discretionary_overflow_fingerprints: BTreeSet::new(),
            immediate_relay: VecDeque::with_capacity(max_pending),
            overflow_spill: VecDeque::with_capacity(max_pending),
            immediate_by_issuer: BTreeMap::new(),
            overflow_by_issuer: BTreeMap::new(),
            quarantined_issuers: BTreeSet::new(),
            quarantine_seq: BTreeMap::new(),
            quarantine_last_sec: BTreeMap::new(),
            clock_alerts: VecDeque::with_capacity(max_pending),
            clock_by_watchdog: BTreeMap::new(),
            active_clock_fingerprints: BTreeSet::new(),
            watchdog_overflow_fingerprints: BTreeSet::new(),
            active_imminent_fingerprints: BTreeSet::new(),
            overflow_fingerprints: BTreeSet::new(),
            imminent_corroborators: BTreeMap::new(),
            uninspected_imminent_ledger_seqs: VecDeque::new(),
            uninspected_discretionary_ledger_seqs: VecDeque::new(),
            rehydrated_imminent_overflow: VecDeque::new(),
            rehydrated_discretionary_overflow: VecDeque::new(),
            rehydrated_clock_alerts: VecDeque::new(),
            rehydrated_immediate: VecDeque::new(),
            rehydrated_pending: VecDeque::new(),
            issuer_last_sec: BTreeMap::new(),
            watchdog_last_sec: BTreeMap::new(),
            allowed_watchdogs: None,
            key_era_seq: 0,
            historical_workers: BTreeSet::new(),
            historical_watchdogs: BTreeSet::new(),
        })
    }

    #[allow(clippy::too_many_arguments)]
    fn new_attested(
        max_pending: usize,
        burst_cap_bits: u64,
        refill_bits_per_sec: u64,
        custodian_pk: [u8; 32],
        s3_star_auditor_pk: [u8; 32],
        attested_workers: BTreeSet<[u8; 32]>,
        attested_watchdogs: BTreeSet<[u8; 32]>,
    ) -> Result<Self, HostError> {
        if attested_workers.is_empty() || attested_watchdogs.is_empty() {
            return Err(HostError::InvalidConfiguration(
                "NoveltyIntakeGate::new_attested requires non-empty worker and watchdog registries",
            ));
        }
        if attested_workers.contains(&custodian_pk)
            || attested_workers.contains(&s3_star_auditor_pk)
        {
            return Err(HostError::LeaseViolation(
                "NoveltyIntakeGate workers must remain disjoint from custodian_pk and s3_star_auditor_pk",
            ));
        }
        if attested_watchdogs.contains(&custodian_pk)
            || attested_watchdogs.contains(&s3_star_auditor_pk)
            || !attested_watchdogs.is_disjoint(&attested_workers)
        {
            return Err(HostError::LeaseViolation(
                "NoveltyIntakeGate watchdogs must remain disjoint from custodian_pk, s3_star_auditor_pk, and attested_workers",
            ));
        }
        Ok(Self::new(
            max_pending,
            burst_cap_bits,
            refill_bits_per_sec,
            custodian_pk,
            s3_star_auditor_pk,
        )?
        .with_attested_registry(attested_workers)
        .with_watchdog_registry(attested_watchdogs))
    }

    /// Constructs an attested novelty intake gate and hydrates persisted `S3*` credential
    /// quarantines, clearances, and imminent-relay overflow escalations from `CustodyLedger`.
    #[allow(clippy::too_many_arguments)]
    pub fn from_ledger(
        max_pending: usize,
        burst_cap_bits: u64,
        refill_bits_per_sec: u64,
        custodian_pk: [u8; 32],
        s3_star_auditor_pk: [u8; 32],
        attested_workers: BTreeSet<[u8; 32]>,
        attested_watchdogs: BTreeSet<[u8; 32]>,
        ledger: &CustodyLedger,
    ) -> Result<Self, HostError> {
        let mut instance = Self::new_attested(
            max_pending,
            burst_cap_bits,
            refill_bits_per_sec,
            custodian_pk,
            s3_star_auditor_pk,
            attested_workers,
            attested_watchdogs,
        )?;
        let _ = instance.hydrate_from_ledger(ledger)?;
        Ok(instance)
    }

    /// Configures dedicated bounded capacity and reserved per-credential burst/refill limits
    /// for `worker_imminent` escalation claims.
    pub fn with_imminent_limits(
        mut self,
        max_immediate: usize,
        burst_cap_bits: u64,
        refill_bits_per_sec: u64,
    ) -> Result<Self, HostError> {
        if max_immediate == 0 {
            return Err(HostError::InvalidConfiguration(
                "NoveltyIntakeGate requires max_immediate >= 1",
            ));
        }
        self.max_immediate = max_immediate;
        self.max_overflow_spill = max_immediate.max(self.max_pending);
        let existing_max = self.imminent_bucket.max_issuers();
        let existing_reg = self.imminent_bucket.allowed_issuers.clone();
        let mut bucket = IssuerTokenBucket::new(burst_cap_bits, refill_bits_per_sec)?;
        if let Some(reg) = existing_reg {
            bucket = bucket.with_attested_registry(reg);
        }
        let next_max = existing_max.max(bucket.max_issuers());
        bucket = bucket.with_max_issuers(next_max)?;
        self.imminent_bucket = bucket;
        Ok(self)
    }

    /// Configures `max_issuers` cardinality cap across discretionary and worker-imminent intake.
    pub fn with_max_issuers(mut self, max_issuers: usize) -> Result<Self, HostError> {
        self.bucket = self.bucket.with_max_issuers(max_issuers)?;
        self.imminent_bucket = self.imminent_bucket.with_max_issuers(max_issuers)?;
        Ok(self)
    }

    /// Restricts discretionary and worker-imminent admission strictly to attested credentials.
    #[must_use]
    pub fn with_attested_registry(mut self, issuers: BTreeSet<[u8; 32]>) -> Self {
        self.bucket = self.bucket.with_attested_registry(issuers.clone());
        self.imminent_bucket = self.imminent_bucket.with_attested_registry(issuers);
        self
    }

    /// Caps queued immediate-relay claims attributable to any single credential (`>= 1`).
    pub fn with_max_per_issuer_immediate(
        mut self,
        max_per_issuer_immediate: usize,
    ) -> Result<Self, HostError> {
        if max_per_issuer_immediate == 0 {
            return Err(HostError::InvalidConfiguration(
                "NoveltyIntakeGate requires max_per_issuer_immediate >= 1",
            ));
        }
        self.max_per_issuer_immediate = max_per_issuer_immediate;
        Ok(self)
    }

    /// Caps queued off-console discretionary `pending` claims attributable to any single
    /// credential (`>= 1`, default `1`).
    pub fn with_max_per_issuer_pending(
        mut self,
        max_per_issuer_pending: usize,
    ) -> Result<Self, HostError> {
        if max_per_issuer_pending == 0 {
            return Err(HostError::InvalidConfiguration(
                "NoveltyIntakeGate requires max_per_issuer_pending >= 1",
            ));
        }
        self.max_per_issuer_pending = max_per_issuer_pending;
        Ok(self)
    }

    /// Count of discretionary off-console `pending` saturation events sealed onto `CONTINGENCY_TAPE`.
    #[must_use]
    pub const fn discretionary_overflow_events(&self) -> usize {
        self.discretionary_overflow_events
    }

    /// Count of attested watchdog survival-clock overflow events sealed onto `CONTINGENCY_TAPE`.
    #[must_use]
    pub const fn watchdog_overflow_events(&self) -> usize {
        self.watchdog_overflow_events
    }

    /// Returns `true` while routine discretionary intake remains in persisted `Regime III-A`
    /// overflow throttling pending `S3*` backlog drain and signed clearance.
    #[must_use]
    pub const fn discretionary_overflow_throttle_active(&self) -> bool {
        self.discretionary_overflow_throttle
    }

    /// Monotonic sequence counter of persisted discretionary-overflow `S3*` escalations.
    #[must_use]
    pub const fn discretionary_overflow_seq(&self) -> u64 {
        self.discretionary_overflow_seq
    }

    /// Canonical domain-separated payload signed by `s3_star_auditor_pk` to clear a persisted
    /// discretionary-overflow `Regime III-A` throttle (`custodian_pk || s3_star_auditor_pk || discretionary_seq || now_secs || audit_digest`).
    #[must_use]
    pub fn discretionary_overflow_clearance_message(
        &self,
        discretionary_seq: u64,
        audit_digest: &[u8; 32],
        now_secs: u64,
    ) -> Vec<u8> {
        let mut msg = Vec::with_capacity(DOMAIN_DISCRETIONARY_OVERFLOW_CLEAR.len() + 112);
        msg.extend_from_slice(DOMAIN_DISCRETIONARY_OVERFLOW_CLEAR);
        msg.extend_from_slice(&self.custodian_pk);
        msg.extend_from_slice(&self.s3_star_auditor_pk);
        msg.extend_from_slice(&discretionary_seq.to_le_bytes());
        msg.extend_from_slice(&now_secs.to_le_bytes());
        msg.extend_from_slice(audit_digest);
        msg
    }

    /// Canonical domain-separated signing payload for [`Self::submit_discretionary`] (`custodian_pk || issuer || now_secs || blake3(payload)`).
    #[must_use]
    pub fn discretionary_signing_payload(
        custodian_pk: &[u8; 32],
        issuer: &[u8; 32],
        now_secs: u64,
        payload: &[u8],
    ) -> Vec<u8> {
        let fp = *blake3::hash(payload).as_bytes();
        let mut msg = Vec::with_capacity(DOMAIN_NOVELTY_DISCRETIONARY_SIG.len() + 104);
        msg.extend_from_slice(DOMAIN_NOVELTY_DISCRETIONARY_SIG);
        msg.extend_from_slice(custodian_pk);
        msg.extend_from_slice(issuer);
        msg.extend_from_slice(&now_secs.to_le_bytes());
        msg.extend_from_slice(&fp);
        msg
    }

    /// Canonical domain-separated signing payload for [`Self::submit_worker_imminent`] (`custodian_pk || issuer || now_secs || blake3(payload)`).
    #[must_use]
    pub fn worker_imminent_signing_payload(
        custodian_pk: &[u8; 32],
        issuer: &[u8; 32],
        now_secs: u64,
        payload: &[u8],
    ) -> Vec<u8> {
        let fp = *blake3::hash(payload).as_bytes();
        let mut msg = Vec::with_capacity(DOMAIN_NOVELTY_IMMINENT_SIG.len() + 104);
        msg.extend_from_slice(DOMAIN_NOVELTY_IMMINENT_SIG);
        msg.extend_from_slice(custodian_pk);
        msg.extend_from_slice(issuer);
        msg.extend_from_slice(&now_secs.to_le_bytes());
        msg.extend_from_slice(&fp);
        msg
    }

    /// Canonical domain-separated signing payload for [`Self::submit_watchdog_clock_alert`] (`custodian_pk || watchdog_id || now_secs || blake3(payload)`).
    #[must_use]
    pub fn watchdog_clock_signing_payload(
        custodian_pk: &[u8; 32],
        watchdog_id: &[u8; 32],
        now_secs: u64,
        payload: &[u8],
    ) -> Vec<u8> {
        let fp = *blake3::hash(payload).as_bytes();
        let mut msg = Vec::with_capacity(DOMAIN_NOVELTY_WATCHDOG_SIG.len() + 104);
        msg.extend_from_slice(DOMAIN_NOVELTY_WATCHDOG_SIG);
        msg.extend_from_slice(custodian_pk);
        msg.extend_from_slice(watchdog_id);
        msg.extend_from_slice(&now_secs.to_le_bytes());
        msg.extend_from_slice(&fp);
        msg
    }

    fn require_hydrated(&self) -> Result<(), HostError> {
        if !self.hydrated {
            return Err(HostError::LeaseViolation(
                "NoveltyIntakeGate must be hydrated from CustodyLedger",
            ));
        }
        Ok(())
    }

    /// Verifies `s3_star_auditor_pk` signature AFTER draining `pending`, rehydrated active pending
    /// items, rehydrated discretionary overflow records, AND in-session sealed discretionary
    /// overflow records (`pop_sealed_discretionary_overflow`), seals the Ed25519-signed clearance
    /// record onto `CONTINGENCY_TAPE`, and clears persistent discretionary `Regime III-A` throttling.
    pub fn clear_discretionary_overflow_throttle_persisted(
        &mut self,
        audit_digest: &[u8; 32],
        now_secs: u64,
        s3_star_sig: &[u8; 64],
        ledger: &CustodyLedger,
    ) -> Result<bool, HostError> {
        self.require_hydrated()?;
        if !self.discretionary_overflow_throttle {
            return Ok(false);
        }
        if !self.pending.is_empty()
            || !self.rehydrated_pending.is_empty()
            || !self.rehydrated_discretionary_overflow.is_empty()
            || !self.uninspected_discretionary_ledger_seqs.is_empty()
        {
            return Err(HostError::LeaseViolation(
                "drain pending, rehydrated pending, and all sealed discretionary overflow backlogs before clearing S3* throttle",
            ));
        }
        if now_secs < self.discretionary_overflow_last_sec {
            return Err(HostError::InvalidConfiguration(
                "S3* discretionary overflow clearance now_secs cannot precede overflow timestamp",
            ));
        }
        let s3_vk = VerifyingKey::from_bytes(&self.s3_star_auditor_pk)
            .map_err(|_| HostError::MalformedSignature)?;
        let msg = self.discretionary_overflow_clearance_message(
            self.discretionary_overflow_seq,
            audit_digest,
            now_secs,
        );
        s3_vk
            .verify_strict(&msg, &Signature::from_bytes(s3_star_sig))
            .map_err(|_| HostError::MalformedSignature)?;

        let mut payload = Vec::with_capacity(msg.len() + 64);
        payload.extend_from_slice(&msg);
        payload.extend_from_slice(s3_star_sig);
        ledger.append_contingency(now_secs, now_secs, &payload)?;
        self.discretionary_overflow_throttle = false;
        self.discretionary_overflow_last_sec =
            self.discretionary_overflow_last_sec.max(now_secs);
        self.discretionary_overflow_fingerprints.clear();
        self.discretionary_overflow_by_issuer.clear();
        Ok(true)
    }

    /// Caps queued watchdog `clock_alerts` attributable to any single attested watchdog (`>= 1`).
    pub fn with_max_per_watchdog_clock(
        mut self,
        max_per_watchdog_clock: usize,
    ) -> Result<Self, HostError> {
        if max_per_watchdog_clock == 0 {
            return Err(HostError::InvalidConfiguration(
                "NoveltyIntakeGate requires max_per_watchdog_clock >= 1",
            ));
        }
        self.max_per_watchdog_clock = max_per_watchdog_clock;
        Ok(self)
    }

    /// Configures dedicated bounded capacity for attested watchdog survival-clock alerts.
    pub fn with_clock_alert_cap(mut self, max_clock_alerts: usize) -> Result<Self, HostError> {
        self.set_clock_alert_cap(max_clock_alerts)?;
        Ok(self)
    }

    /// Updates dedicated bounded capacity for attested watchdog survival-clock alerts in place.
    pub fn set_clock_alert_cap(&mut self, max_clock_alerts: usize) -> Result<(), HostError> {
        if max_clock_alerts == 0 {
            return Err(HostError::InvalidConfiguration(
                "NoveltyIntakeGate requires max_clock_alerts >= 1",
            ));
        }
        self.max_clock_alerts = max_clock_alerts;
        Ok(())
    }

    /// Restricts watchdog clock-uncalibrated escalation strictly to attested hardware/watchdog IDs.
    #[must_use]
    pub fn with_watchdog_registry(mut self, watchdogs: BTreeSet<[u8; 32]>) -> Self {
        self.watchdog_bucket = self.watchdog_bucket.with_attested_registry(watchdogs.clone());
        self.allowed_watchdogs = Some(watchdogs);
        self
    }

    /// Monotonic custody-certified key-era rotation sequence (`0` at genesis).
    #[must_use]
    pub const fn key_era_seq(&self) -> u64 {
        self.key_era_seq
    }

    /// Configured active discretionary/imminent worker allowlist, if attested.
    #[must_use]
    pub const fn active_workers(&self) -> Option<&BTreeSet<[u8; 32]>> {
        self.bucket.allowed_issuers.as_ref()
    }

    /// Configured active physical sentinel watchdog allowlist, if attested.
    #[must_use]
    pub const fn active_watchdogs(&self) -> Option<&BTreeSet<[u8; 32]>> {
        self.allowed_watchdogs.as_ref()
    }

    /// Historical worker keys certified across `DOMAIN_NOVELTY_KEY_ERA_V1` manifests (`CONTINGENCY_TAPE`).
    #[must_use]
    pub const fn historical_workers(&self) -> &BTreeSet<[u8; 32]> {
        &self.historical_workers
    }

    /// Historical watchdog keys certified across `DOMAIN_NOVELTY_KEY_ERA_V1` manifests (`CONTINGENCY_TAPE`).
    #[must_use]
    pub const fn historical_watchdogs(&self) -> &BTreeSet<[u8; 32]> {
        &self.historical_watchdogs
    }

    /// Canonical domain-separated payload signed by `s3_star_auditor_pk` authorizing key-era
    /// rotation so retired keys are barred from live intake without bricking immutable ledger
    /// rehydration (`F3`).
    #[allow(clippy::too_many_arguments)]
    #[must_use]
    pub fn key_era_message(
        custodian_pk: &[u8; 32],
        s3_star_auditor_pk: &[u8; 32],
        era_seq: u64,
        active_workers: &BTreeSet<[u8; 32]>,
        active_watchdogs: &BTreeSet<[u8; 32]>,
        retired_workers: &BTreeSet<[u8; 32]>,
        retired_watchdogs: &BTreeSet<[u8; 32]>,
        now_secs: u64,
    ) -> Vec<u8> {
        let mut msg = Vec::with_capacity(
            DOMAIN_NOVELTY_KEY_ERA_V1.len()
                + 96
                + (active_workers.len()
                    + active_watchdogs.len()
                    + retired_workers.len()
                    + retired_watchdogs.len())
                    * 32,
        );
        msg.extend_from_slice(DOMAIN_NOVELTY_KEY_ERA_V1);
        msg.extend_from_slice(custodian_pk);
        msg.extend_from_slice(s3_star_auditor_pk);
        msg.extend_from_slice(&era_seq.to_le_bytes());
        msg.extend_from_slice(&now_secs.to_le_bytes());
        for set in [active_workers, active_watchdogs, retired_workers, retired_watchdogs] {
            let count = u32::try_from(set.len()).unwrap_or(u32::MAX);
            msg.extend_from_slice(&count.to_le_bytes());
            for pk in set {
                msg.extend_from_slice(pk);
            }
        }
        msg
    }

    fn validate_key_era_sets(
        custodian_pk: &[u8; 32],
        s3_star_auditor_pk: &[u8; 32],
        active_workers: &BTreeSet<[u8; 32]>,
        active_watchdogs: &BTreeSet<[u8; 32]>,
        retired_workers: &BTreeSet<[u8; 32]>,
        retired_watchdogs: &BTreeSet<[u8; 32]>,
    ) -> Result<(), HostError> {
        if active_workers.is_empty() || active_watchdogs.is_empty() {
            return Err(HostError::InvalidConfiguration(
                "NoveltyIntakeGate key era requires non-empty active worker and watchdog sets",
            ));
        }
        for set in [active_workers, active_watchdogs, retired_workers, retired_watchdogs] {
            if set.contains(custodian_pk) || set.contains(s3_star_auditor_pk) {
                return Err(HostError::LeaseViolation(
                    "NoveltyIntakeGate key era must remain disjoint from custodian_pk and s3_star_auditor_pk",
                ));
            }
        }
        if !active_workers.is_disjoint(retired_workers)
            || !active_watchdogs.is_disjoint(retired_watchdogs)
        {
            return Err(HostError::LeaseViolation(
                "NoveltyIntakeGate active and retired key sets must be disjoint within each role",
            ));
        }
        let all_workers: BTreeSet<[u8; 32]> =
            active_workers.union(retired_workers).copied().collect();
        let all_watchdogs: BTreeSet<[u8; 32]> =
            active_watchdogs.union(retired_watchdogs).copied().collect();
        if !all_workers.is_disjoint(&all_watchdogs) {
            return Err(HostError::LeaseViolation(
                "NoveltyIntakeGate worker and watchdog roles must remain pairwise disjoint across eras",
            ));
        }
        Ok(())
    }

    /// Verifies an `S3*`-signed key-era rotation manifest (`era_seq == key_era_seq + 1`),
    /// persists it onto `CONTINGENCY_TAPE`, updates live allowlists to `(active_workers, active_watchdogs)`,
    /// and retains historical attestations so existing unconsumed ledger alerts still rehydrate (`F3`).
    #[allow(clippy::too_many_arguments)]
    pub fn rotate_keys_persisted(
        &mut self,
        era_seq: u64,
        active_workers: BTreeSet<[u8; 32]>,
        active_watchdogs: BTreeSet<[u8; 32]>,
        retired_workers: BTreeSet<[u8; 32]>,
        retired_watchdogs: BTreeSet<[u8; 32]>,
        now_secs: u64,
        s3_star_sig: &[u8; 64],
        ledger: &CustodyLedger,
    ) -> Result<(), HostError> {
        self.require_hydrated()?;
        if era_seq == 0 || era_seq != self.key_era_seq.saturating_add(1) {
            return Err(HostError::LeaseViolation(
                "NoveltyIntakeGate key era must advance sequentially by 1",
            ));
        }
        Self::validate_key_era_sets(
            &self.custodian_pk,
            &self.s3_star_auditor_pk,
            &active_workers,
            &active_watchdogs,
            &retired_workers,
            &retired_watchdogs,
        )?;
        if let Some(ref cur_w) = self.imminent_bucket.allowed_issuers {
            if cur_w.iter().any(|k| !active_workers.contains(k) && !retired_workers.contains(k)) {
                return Err(HostError::LeaseViolation(
                    "retired_workers must include every outgoing worker key being rotated out",
                ));
            }
        }
        if let Some(ref cur_wd) = self.allowed_watchdogs {
            if cur_wd
                .iter()
                .any(|k| !active_watchdogs.contains(k) && !retired_watchdogs.contains(k))
            {
                return Err(HostError::LeaseViolation(
                    "retired_watchdogs must include every outgoing watchdog key being rotated out",
                ));
            }
        }
        let s3_vk = VerifyingKey::from_bytes(&self.s3_star_auditor_pk)
            .map_err(|_| HostError::MalformedSignature)?;
        let msg = Self::key_era_message(
            &self.custodian_pk,
            &self.s3_star_auditor_pk,
            era_seq,
            &active_workers,
            &active_watchdogs,
            &retired_workers,
            &retired_watchdogs,
            now_secs,
        );
        s3_vk
            .verify_strict(&msg, &Signature::from_bytes(s3_star_sig))
            .map_err(|_| HostError::MalformedSignature)?;

        let mut payload = Vec::with_capacity(msg.len() + 64);
        payload.extend_from_slice(&msg);
        payload.extend_from_slice(s3_star_sig);
        ledger.append_contingency(now_secs, now_secs, &payload)?;

        if let Some(ref cur_w) = self.imminent_bucket.allowed_issuers {
            self.historical_workers.extend(cur_w.iter().copied());
        }
        if let Some(ref cur_wd) = self.allowed_watchdogs {
            self.historical_watchdogs.extend(cur_wd.iter().copied());
        }
        self.historical_workers.extend(active_workers.iter().copied());
        self.historical_workers.extend(retired_workers.iter().copied());
        self.historical_watchdogs
            .extend(active_watchdogs.iter().copied());
        self.historical_watchdogs
            .extend(retired_watchdogs.iter().copied());

        self.bucket = self.bucket.clone().with_attested_registry(active_workers.clone());
        self.imminent_bucket = self
            .imminent_bucket
            .clone()
            .with_attested_registry(active_workers);
        self.watchdog_bucket = self
            .watchdog_bucket
            .clone()
            .with_attested_registry(active_watchdogs.clone());
        self.allowed_watchdogs = Some(active_watchdogs);
        self.key_era_seq = era_seq;
        Ok(())
    }

    /// Returns `true` when `issuer` is currently isolated under per-credential `S3*` quarantine.
    #[must_use]
    pub fn is_issuer_quarantined(&self, issuer: &[u8; 32]) -> bool {
        self.quarantined_issuers.contains(issuer)
    }

    /// Current monotonic quarantine sequence for `issuer` (starts at `0`).
    #[must_use]
    pub fn quarantine_seq(&self, issuer: &[u8; 32]) -> u64 {
        self.quarantine_seq.get(issuer).copied().unwrap_or(0)
    }

    /// Count of `S3*` operational-review escalations triggered by credential quarantine.
    #[must_use]
    pub const fn s3_star_quarantine_events(&self) -> usize {
        self.s3_star_quarantine_events
    }

    /// Count of imminent-relay saturation events escalated into `S3*` custody overflow.
    #[must_use]
    pub const fn imminent_overflow_events(&self) -> usize {
        self.imminent_overflow_events
    }

    /// `true` once worker-imminent saturation has escalated to `S3*` review.
    #[must_use]
    pub const fn overflow_escalation_active(&self) -> bool {
        self.overflow_s3_star_escalation
    }

    /// Monotonic sequence counter of persisted imminent-relay `S3*` overflow escalations.
    #[must_use]
    pub const fn overflow_escalation_seq(&self) -> u64 {
        self.overflow_escalation_seq
    }

    /// Number of distinct attested credentials corroborating an active or overflow-spilled
    /// imminent claim matching `BLAKE3(payload)`.
    #[must_use]
    pub fn corroborating_witness_count(&self, payload: &[u8]) -> usize {
        let fp = *blake3::hash(payload).as_bytes();
        self.imminent_corroborators.get(&fp).map_or(0, BTreeSet::len)
    }

    /// Canonical domain-separated payload signed by `s3_star_auditor_pk` to clear a persisted
    /// imminent-overflow escalation (`custodian_pk || s3_star_auditor_pk || escalation_seq || now_secs || audit_digest`).
    #[must_use]
    pub fn overflow_clearance_message(
        &self,
        escalation_seq: u64,
        audit_digest: &[u8; 32],
        now_secs: u64,
    ) -> Vec<u8> {
        let mut msg = Vec::with_capacity(DOMAIN_IMMINENT_OVERFLOW_CLEAR.len() + 112);
        msg.extend_from_slice(DOMAIN_IMMINENT_OVERFLOW_CLEAR);
        msg.extend_from_slice(&self.custodian_pk);
        msg.extend_from_slice(&self.s3_star_auditor_pk);
        msg.extend_from_slice(&escalation_seq.to_le_bytes());
        msg.extend_from_slice(&now_secs.to_le_bytes());
        msg.extend_from_slice(audit_digest);
        msg
    }

    /// Verifies `s3_star_auditor_pk` signature AFTER draining in-memory `overflow_spill`,
    /// rehydrated `rehydrated_imminent_overflow` records, AND any in-session sealed
    /// imminent overflow records (`pop_sealed_imminent_overflow`), seals the Ed25519-signed
    /// clearance record onto `CONTINGENCY_TAPE`, and clears active `Regime III-A` overflow escalation.
    pub fn clear_overflow_escalation_persisted(
        &mut self,
        audit_digest: &[u8; 32],
        now_secs: u64,
        s3_star_sig: &[u8; 64],
        ledger: &CustodyLedger,
    ) -> Result<bool, HostError> {
        self.require_hydrated()?;
        if !self.overflow_s3_star_escalation {
            return Ok(false);
        }
        if !self.overflow_spill.is_empty()
            || !self.rehydrated_imminent_overflow.is_empty()
            || !self.uninspected_imminent_ledger_seqs.is_empty()
        {
            return Err(HostError::LeaseViolation(
                "drain overflow_spill, rehydrated_imminent_overflow, and all sealed imminent overflow records before clearing S3* overflow escalation",
            ));
        }
        if now_secs < self.overflow_last_sec {
            return Err(HostError::InvalidConfiguration(
                "S3* overflow clearance now_secs cannot precede overflow timestamp",
            ));
        }
        let s3_vk = VerifyingKey::from_bytes(&self.s3_star_auditor_pk)
            .map_err(|_| HostError::MalformedSignature)?;
        let msg = self.overflow_clearance_message(
            self.overflow_escalation_seq,
            audit_digest,
            now_secs,
        );
        s3_vk
            .verify_strict(&msg, &Signature::from_bytes(s3_star_sig))
            .map_err(|_| HostError::MalformedSignature)?;

        let mut payload = Vec::with_capacity(msg.len() + 64);
        payload.extend_from_slice(&msg);
        payload.extend_from_slice(s3_star_sig);
        ledger.append_contingency(now_secs, now_secs, &payload)?;
        self.overflow_s3_star_escalation = false;
        self.overflow_last_sec = self.overflow_last_sec.max(now_secs);
        self.overflow_by_issuer.clear();
        for fp in std::mem::take(&mut self.overflow_fingerprints) {
            if !self.active_imminent_fingerprints.contains(&fp) {
                self.imminent_corroborators.remove(&fp);
            }
        }
        Ok(true)
    }

    /// Number of in-session sealed imminent overflow payloads waiting on `CONTINGENCY_TAPE`
    /// beyond `overflow_spill` capacity for `S3*` inspection.
    #[must_use]
    pub fn sealed_imminent_overflow_len(&self) -> usize {
        self.uninspected_imminent_ledger_seqs.len()
    }

    /// Number of in-session sealed discretionary overflow payloads waiting on `CONTINGENCY_TAPE`
    /// for `S3*` inspection.
    #[must_use]
    pub fn sealed_discretionary_overflow_len(&self) -> usize {
        self.uninspected_discretionary_ledger_seqs.len()
    }

    /// Configured independent `S3*` auditor verifying key.
    #[must_use]
    pub const fn s3_star_auditor_pk(&self) -> [u8; 32] {
        self.s3_star_auditor_pk
    }

    /// Next queued watchdog survival-clock sequence number (`rehydrated_clock_alerts`, else
    /// `clock_alerts`).
    #[must_use]
    pub fn next_clock_alert_seq(&self) -> Option<u64> {
        self.rehydrated_clock_alerts
            .front()
            .map(|(seq, _, _, _)| *seq)
            .or_else(|| self.clock_alerts.front().map(|(seq, _, _, _)| *seq))
    }

    /// Next queued `(track, admit_seq)` for `immediate` pop (`0` clock alert, else `1` worker
    /// immediate).
    #[must_use]
    pub fn next_immediate_track_and_seq(&self) -> Option<(u8, u64)> {
        if let Some(seq) = self.next_clock_alert_seq() {
            Some((0, seq))
        } else {
            self.rehydrated_immediate
                .front()
                .map(|(seq, _, _, _)| (1, *seq))
                .or_else(|| self.immediate_relay.front().map(|(seq, _, _, _)| (1, *seq)))
        }
    }

    /// Next queued `admit_seq` for `immediate` pop (clock alert prioritized ahead of worker relay).
    #[must_use]
    pub fn next_immediate_seq(&self) -> Option<u64> {
        self.next_immediate_track_and_seq().map(|(_, seq)| seq)
    }

    /// Next queued discretionary `pending` sequence number (`rehydrated_pending`, else `pending`).
    #[must_use]
    pub fn next_pending_seq(&self) -> Option<u64> {
        self.rehydrated_pending
            .front()
            .map(|(seq, _, _, _)| *seq)
            .or_else(|| self.pending.front().map(|(seq, _, _, _)| *seq))
    }

    /// Canonical domain-separated payload signed by `s3_star_auditor_pk` to authorize consuming
    /// a queued item (`DOMAIN_NOVELTY_CONSUMED || custodian_pk || s3_star_auditor_pk || track || admit_seq || now_secs`).
    #[must_use]
    pub fn novelty_consume_message(&self, track: u8, admit_seq: u64, now_secs: u64) -> Vec<u8> {
        let mut msg = Vec::with_capacity(DOMAIN_NOVELTY_CONSUMED.len() + 81);
        msg.extend_from_slice(DOMAIN_NOVELTY_CONSUMED);
        msg.extend_from_slice(&self.custodian_pk);
        msg.extend_from_slice(&self.s3_star_auditor_pk);
        msg.push(track);
        msg.extend_from_slice(&admit_seq.to_le_bytes());
        msg.extend_from_slice(&now_secs.to_le_bytes());
        msg
    }

    /// Verifies `s3_star_sig` strictly against `s3_star_auditor_pk` over
    /// [`Self::novelty_consume_message`], returning the signed message bytes.
    pub fn verify_novelty_consume_sig(
        &self,
        track: u8,
        admit_seq: u64,
        now_secs: u64,
        s3_star_sig: &[u8; 64],
    ) -> Result<Vec<u8>, HostError> {
        let s3_vk = VerifyingKey::from_bytes(&self.s3_star_auditor_pk)
            .map_err(|_| HostError::MalformedSignature)?;
        let msg = self.novelty_consume_message(track, admit_seq, now_secs);
        s3_vk
            .verify_strict(&msg, &Signature::from_bytes(s3_star_sig))
            .map_err(|_| HostError::MalformedSignature)?;
        Ok(msg)
    }

    /// Next queued imminent overflow sequence number (`rehydrated_imminent_overflow`, else
    /// `overflow_spill`, else `uninspected_imminent_ledger_seqs`) requiring `S3*` inspection.
    #[must_use]
    pub fn next_imminent_overflow_seq(&self) -> Option<u64> {
        self.rehydrated_imminent_overflow
            .front()
            .map(|(seq, _, _, _)| *seq)
            .or_else(|| self.overflow_spill.front().map(|(seq, _, _, _)| *seq))
            .or_else(|| {
                self.uninspected_imminent_ledger_seqs
                    .front()
                    .map(|(seq, _, _)| *seq)
            })
    }

    /// Next queued in-session sealed imminent overflow sequence number beyond `overflow_spill`.
    #[must_use]
    pub fn next_sealed_imminent_overflow_seq(&self) -> Option<u64> {
        self.uninspected_imminent_ledger_seqs
            .front()
            .map(|(seq, _, _)| *seq)
    }

    /// Next queued discretionary overflow sequence number (`rehydrated_discretionary_overflow`,
    /// else `uninspected_discretionary_ledger_seqs`) requiring `S3*` inspection.
    #[must_use]
    pub fn next_discretionary_overflow_seq(&self) -> Option<u64> {
        self.rehydrated_discretionary_overflow
            .front()
            .map(|(seq, _, _, _)| *seq)
            .or_else(|| {
                self.uninspected_discretionary_ledger_seqs
                    .front()
                    .map(|(seq, _, _)| *seq)
            })
    }

    /// Canonical domain-separated payload signed by `s3_star_auditor_pk` to authorize inspecting
    /// and popping an imminent overflow record (`DOMAIN_IMMINENT_OVERFLOW_INSPECTED || custodian_pk || s3_star_auditor_pk || target_seq || now_secs`).
    #[must_use]
    pub fn imminent_overflow_inspect_message(&self, target_seq: u64, now_secs: u64) -> Vec<u8> {
        let mut msg = Vec::with_capacity(DOMAIN_IMMINENT_OVERFLOW_INSPECTED.len() + 80);
        msg.extend_from_slice(DOMAIN_IMMINENT_OVERFLOW_INSPECTED);
        msg.extend_from_slice(&self.custodian_pk);
        msg.extend_from_slice(&self.s3_star_auditor_pk);
        msg.extend_from_slice(&target_seq.to_le_bytes());
        msg.extend_from_slice(&now_secs.to_le_bytes());
        msg
    }

    /// Canonical domain-separated payload signed by `s3_star_auditor_pk` to authorize inspecting
    /// and popping a discretionary overflow record (`DOMAIN_DISCRETIONARY_OVERFLOW_INSPECTED || custodian_pk || s3_star_auditor_pk || target_seq || now_secs`).
    #[must_use]
    pub fn discretionary_overflow_inspect_message(
        &self,
        target_seq: u64,
        now_secs: u64,
    ) -> Vec<u8> {
        let mut msg = Vec::with_capacity(DOMAIN_DISCRETIONARY_OVERFLOW_INSPECTED.len() + 80);
        msg.extend_from_slice(DOMAIN_DISCRETIONARY_OVERFLOW_INSPECTED);
        msg.extend_from_slice(&self.custodian_pk);
        msg.extend_from_slice(&self.s3_star_auditor_pk);
        msg.extend_from_slice(&target_seq.to_le_bytes());
        msg.extend_from_slice(&now_secs.to_le_bytes());
        msg
    }

    /// Verifies `s3_star_sig` over [`Self::imminent_overflow_inspect_message`] (`imminent == true`)
    /// or [`Self::discretionary_overflow_inspect_message`] (`imminent == false`).
    pub fn verify_overflow_inspect_sig(
        &self,
        imminent: bool,
        target_seq: u64,
        now_secs: u64,
        s3_star_sig: &[u8; 64],
    ) -> Result<Vec<u8>, HostError> {
        let s3_vk = VerifyingKey::from_bytes(&self.s3_star_auditor_pk)
            .map_err(|_| HostError::MalformedSignature)?;
        let msg = if imminent {
            self.imminent_overflow_inspect_message(target_seq, now_secs)
        } else {
            self.discretionary_overflow_inspect_message(target_seq, now_secs)
        };
        s3_vk
            .verify_strict(&msg, &Signature::from_bytes(s3_star_sig))
            .map_err(|_| HostError::MalformedSignature)?;
        Ok(msg)
    }

    fn append_overflow_inspected(
        &self,
        imminent: bool,
        target_seq: u64,
        now_secs: u64,
        s3_star_sig: &[u8; 64],
        ledger: &CustodyLedger,
    ) -> Result<(), HostError> {
        let msg = self.verify_overflow_inspect_sig(imminent, target_seq, now_secs, s3_star_sig)?;
        let mut mark = Vec::with_capacity(msg.len() + 64);
        mark.extend_from_slice(&msg);
        mark.extend_from_slice(s3_star_sig);
        ledger.append_contingency(now_secs, now_secs, &mark)?;
        Ok(())
    }

    fn release_imminent_overflow_accounting(&mut self, issuer: [u8; 32], fingerprint: [u8; 32]) {
        let still_present = self
            .overflow_spill
            .iter()
            .any(|(_, _, fp, _)| *fp == fingerprint)
            || self
                .rehydrated_imminent_overflow
                .iter()
                .any(|(_, _, fp, _)| *fp == fingerprint)
            || self
                .uninspected_imminent_ledger_seqs
                .iter()
                .any(|(_, _, fp)| *fp == fingerprint);
        if !still_present {
            self.overflow_fingerprints.remove(&fingerprint);
            if !self.active_imminent_fingerprints.contains(&fingerprint) {
                self.imminent_corroborators.remove(&fingerprint);
            }
        }
        if let Some(count) = self.overflow_by_issuer.get_mut(&issuer) {
            if *count <= 1 {
                self.overflow_by_issuer.remove(&issuer);
            } else {
                *count -= 1;
            }
        }
    }

    fn release_discretionary_overflow_accounting(
        &mut self,
        issuer: [u8; 32],
        fingerprint: [u8; 32],
    ) {
        let still_present = self
            .rehydrated_discretionary_overflow
            .iter()
            .any(|(_, _, fp, _)| *fp == fingerprint)
            || self
                .uninspected_discretionary_ledger_seqs
                .iter()
                .any(|(_, _, fp)| *fp == fingerprint);
        if !still_present {
            self.discretionary_overflow_fingerprints.remove(&fingerprint);
        }
        if let Some(count) = self.discretionary_overflow_by_issuer.get_mut(&issuer) {
            if *count <= 1 {
                self.discretionary_overflow_by_issuer.remove(&issuer);
            } else {
                *count -= 1;
            }
        }
    }

    /// Reads and marks `S3*`-inspected on `CONTINGENCY_TAPE` the next in-session sealed imminent
    /// overflow payload `(issuer, fingerprint, bytes)` beyond `overflow_spill` capacity.
    #[allow(clippy::type_complexity)]
    pub fn pop_sealed_imminent_overflow(
        &mut self,
        now_secs: u64,
        s3_star_sig: &[u8; 64],
        ledger: &CustodyLedger,
    ) -> Result<Option<([u8; 32], [u8; 32], Vec<u8>)>, HostError> {
        self.require_hydrated()?;
        let Some(&(seq, _, _)) = self.uninspected_imminent_ledger_seqs.front() else {
            return Ok(None);
        };
        let rec = ledger.read_contingency(seq)?;
        let min_ovf_len = DOMAIN_IMMINENT_OVERFLOW.len() + 116;
        if rec.payload.len() < min_ovf_len || !rec.payload.starts_with(DOMAIN_IMMINENT_OVERFLOW) {
            return Err(HostError::InvalidConfiguration(
                "corrupt sealed imminent overflow record on inspection",
            ));
        }
        let off = DOMAIN_IMMINENT_OVERFLOW.len();
        let sealed_len_u32 = u32::from_le_bytes(
            rec.payload[off + 112..off + 116]
                .try_into()
                .map_err(|_| HostError::InvalidConfiguration("corrupt overflow payload len"))?,
        );
        let sealed_len = usize::try_from(sealed_len_u32)
            .map_err(|_| HostError::InvalidConfiguration("corrupt overflow len cast"))?;
        if sealed_len > MAX_SEALED_OVERFLOW_PAYLOAD_BYTES
            || rec.payload.len() != min_ovf_len + sealed_len
        {
            return Err(HostError::InvalidConfiguration("corrupt overflow payload bounds"));
        }
        self.append_overflow_inspected(true, seq, now_secs, s3_star_sig, ledger)?;
        let (_, issuer, fingerprint) = self
            .uninspected_imminent_ledger_seqs
            .pop_front()
            .ok_or(HostError::InvalidConfiguration("missing uninspected imminent overflow"))?;
        self.release_imminent_overflow_accounting(issuer, fingerprint);
        Ok(Some((
            issuer,
            fingerprint,
            rec.payload[min_ovf_len..min_ovf_len + sealed_len].to_vec(),
        )))
    }

    /// Reads and marks `S3*`-inspected on `CONTINGENCY_TAPE` the next in-session sealed discretionary
    /// overflow payload `(issuer, fingerprint, bytes)`.
    #[allow(clippy::type_complexity)]
    pub fn pop_sealed_discretionary_overflow(
        &mut self,
        now_secs: u64,
        s3_star_sig: &[u8; 64],
        ledger: &CustodyLedger,
    ) -> Result<Option<([u8; 32], [u8; 32], Vec<u8>)>, HostError> {
        self.require_hydrated()?;
        let Some(&(seq, _, _)) = self.uninspected_discretionary_ledger_seqs.front() else {
            return Ok(None);
        };
        let rec = ledger.read_contingency(seq)?;
        let min_disc_ovf_len = DOMAIN_DISCRETIONARY_OVERFLOW.len() + 116;
        if rec.payload.len() < min_disc_ovf_len
            || !rec.payload.starts_with(DOMAIN_DISCRETIONARY_OVERFLOW)
        {
            return Err(HostError::InvalidConfiguration(
                "corrupt sealed discretionary overflow record on inspection",
            ));
        }
        let off = DOMAIN_DISCRETIONARY_OVERFLOW.len();
        let sealed_len_u32 = u32::from_le_bytes(
            rec.payload[off + 112..off + 116]
                .try_into()
                .map_err(|_| HostError::InvalidConfiguration("corrupt disc overflow len"))?,
        );
        let sealed_len = usize::try_from(sealed_len_u32)
            .map_err(|_| HostError::InvalidConfiguration("corrupt disc overflow len cast"))?;
        if sealed_len > MAX_SEALED_OVERFLOW_PAYLOAD_BYTES
            || rec.payload.len() != min_disc_ovf_len + sealed_len
        {
            return Err(HostError::InvalidConfiguration("corrupt disc overflow bounds"));
        }
        self.append_overflow_inspected(false, seq, now_secs, s3_star_sig, ledger)?;
        let (_, issuer, fingerprint) = self
            .uninspected_discretionary_ledger_seqs
            .pop_front()
            .ok_or(HostError::InvalidConfiguration(
                "missing uninspected discretionary overflow",
            ))?;
        self.release_discretionary_overflow_accounting(issuer, fingerprint);
        Ok(Some((
            issuer,
            fingerprint,
            rec.payload[min_disc_ovf_len..min_disc_ovf_len + sealed_len].to_vec(),
        )))
    }

    /// Number of overflowed imminent claims held in bounded auxiliary `S3*` spill storage.
    #[must_use]
    pub fn overflow_spill_len(&self) -> usize {
        self.overflow_spill.len()
    }

    /// Number of rehydrated un-cleared imminent overflow payloads reconstructed from `CONTINGENCY_TAPE`.
    #[must_use]
    pub fn rehydrated_imminent_overflow_len(&self) -> usize {
        self.rehydrated_imminent_overflow.len()
    }

    /// Verifies `s3_star_sig`, marks `DOMAIN_IMMINENT_OVERFLOW_INSPECTED` on `CONTINGENCY_TAPE`,
    /// and pops the next rehydrated un-cleared imminent overflow payload `(issuer, fingerprint, bytes)`.
    #[allow(clippy::type_complexity)]
    pub fn pop_rehydrated_imminent_overflow(
        &mut self,
        now_secs: u64,
        s3_star_sig: &[u8; 64],
        ledger: &CustodyLedger,
    ) -> Result<Option<([u8; 32], [u8; 32], Vec<u8>)>, HostError> {
        self.require_hydrated()?;
        let Some(&(seq, _, _, _)) = self.rehydrated_imminent_overflow.front() else {
            return Ok(None);
        };
        self.append_overflow_inspected(true, seq, now_secs, s3_star_sig, ledger)?;
        let (_, issuer, fingerprint, payload) = self
            .rehydrated_imminent_overflow
            .pop_front()
            .ok_or(HostError::InvalidConfiguration("missing rehydrated imminent overflow"))?;
        self.release_imminent_overflow_accounting(issuer, fingerprint);
        Ok(Some((issuer, fingerprint, payload)))
    }

    /// Number of rehydrated un-cleared discretionary overflow payloads reconstructed from `CONTINGENCY_TAPE`.
    #[must_use]
    pub fn rehydrated_discretionary_overflow_len(&self) -> usize {
        self.rehydrated_discretionary_overflow.len()
    }

    /// Verifies `s3_star_sig`, marks `DOMAIN_DISCRETIONARY_OVERFLOW_INSPECTED` on
    /// `CONTINGENCY_TAPE`, and pops the next rehydrated un-cleared discretionary overflow payload
    /// `(issuer, fingerprint, bytes)`.
    #[allow(clippy::type_complexity)]
    pub fn pop_rehydrated_discretionary_overflow(
        &mut self,
        now_secs: u64,
        s3_star_sig: &[u8; 64],
        ledger: &CustodyLedger,
    ) -> Result<Option<([u8; 32], [u8; 32], Vec<u8>)>, HostError> {
        self.require_hydrated()?;
        let Some(&(seq, _, _, _)) = self.rehydrated_discretionary_overflow.front() else {
            return Ok(None);
        };
        self.append_overflow_inspected(false, seq, now_secs, s3_star_sig, ledger)?;
        let (_, issuer, fingerprint, payload) = self
            .rehydrated_discretionary_overflow
            .pop_front()
            .ok_or(HostError::InvalidConfiguration(
                "missing rehydrated discretionary overflow",
            ))?;
        self.release_discretionary_overflow_accounting(issuer, fingerprint);
        Ok(Some((issuer, fingerprint, payload)))
    }

    /// Verifies `s3_star_sig`, marks `DOMAIN_IMMINENT_OVERFLOW_INSPECTED` on `CONTINGENCY_TAPE`,
    /// and pops the next overflowed imminent claim held for `S3*` forensic inspection without loss.
    pub fn pop_overflow_spill(
        &mut self,
        now_secs: u64,
        s3_star_sig: &[u8; 64],
        ledger: &CustodyLedger,
    ) -> Result<Option<T>, HostError> {
        self.require_hydrated()?;
        let Some(&(seq, _, _, _)) = self.overflow_spill.front() else {
            return Ok(None);
        };
        self.append_overflow_inspected(true, seq, now_secs, s3_star_sig, ledger)?;
        let (_, issuer, fingerprint, payload) = self
            .overflow_spill
            .pop_front()
            .ok_or(HostError::InvalidConfiguration("missing overflow spill"))?;
        self.release_imminent_overflow_accounting(issuer, fingerprint);
        Ok(Some(payload))
    }

    /// Canonical domain-separated payload signed by `s3_star_auditor_pk` to clear a persisted
    /// credential quarantine (`custodian_pk || s3_star_auditor_pk || issuer || quarantine_seq || now_secs || audit_digest`).
    #[must_use]
    pub fn quarantine_clearance_message(
        &self,
        issuer: &[u8; 32],
        quarantine_seq: u64,
        audit_digest: &[u8; 32],
        now_secs: u64,
    ) -> Vec<u8> {
        let mut msg = Vec::with_capacity(DOMAIN_S3STAR_QUARANTINE_CLEAR.len() + 144);
        msg.extend_from_slice(DOMAIN_S3STAR_QUARANTINE_CLEAR);
        msg.extend_from_slice(&self.custodian_pk);
        msg.extend_from_slice(&self.s3_star_auditor_pk);
        msg.extend_from_slice(issuer);
        msg.extend_from_slice(&quarantine_seq.to_le_bytes());
        msg.extend_from_slice(&now_secs.to_le_bytes());
        msg.extend_from_slice(audit_digest);
        msg
    }

    /// Verifies `s3_star_auditor_pk` signature, persists an Ed25519-signed immutable clearance seal
    /// onto `CONTINGENCY_TAPE`, and clears `issuer` quarantine across future restarts.
    pub fn clear_issuer_quarantine_persisted(
        &mut self,
        issuer: &[u8; 32],
        audit_digest: &[u8; 32],
        now_secs: u64,
        s3_star_sig: &[u8; 64],
        ledger: &CustodyLedger,
    ) -> Result<bool, HostError> {
        self.require_hydrated()?;
        if !self.quarantined_issuers.contains(issuer) {
            return Ok(false);
        }
        let min_sec = self.quarantine_last_sec.get(issuer).copied().unwrap_or(0);
        if now_secs < min_sec {
            return Err(HostError::InvalidConfiguration(
                "S3* quarantine clearance now_secs cannot precede quarantine timestamp",
            ));
        }
        let current_seq = self.quarantine_seq(issuer);
        let s3_vk = VerifyingKey::from_bytes(&self.s3_star_auditor_pk)
            .map_err(|_| HostError::MalformedSignature)?;
        let msg = self.quarantine_clearance_message(issuer, current_seq, audit_digest, now_secs);
        s3_vk
            .verify_strict(&msg, &Signature::from_bytes(s3_star_sig))
            .map_err(|_| HostError::MalformedSignature)?;

        let mut payload = Vec::with_capacity(msg.len() + 64);
        payload.extend_from_slice(&msg);
        payload.extend_from_slice(s3_star_sig);
        ledger.append_contingency(now_secs, now_secs, &payload)?;

        self.quarantined_issuers.remove(issuer);
        self.quarantine_last_sec.insert(*issuer, now_secs);
        Ok(true)
    }

    /// Replays all matching quarantine, Ed25519-verified `S3*` clearances, active novelty queue items,
    /// consumed markers, and imminent/discretionary/watchdog overflow records from `CONTINGENCY_TAPE`.
    pub fn hydrate_from_ledger(&mut self, ledger: &CustodyLedger) -> Result<usize, HostError> {
        self.hydrated = false;
        self.quarantined_issuers.clear();
        self.quarantine_seq.clear();
        self.quarantine_last_sec.clear();
        self.s3_star_quarantine_events = 0;
        self.imminent_overflow_events = 0;
        self.discretionary_overflow_events = 0;
        self.watchdog_overflow_events = 0;
        self.overflow_escalation_seq = 0;
        self.overflow_last_sec = 0;
        self.overflow_s3_star_escalation = false;
        self.discretionary_overflow_throttle = false;
        self.discretionary_overflow_seq = 0;
        self.discretionary_overflow_last_sec = 0;
        self.discretionary_overflow_by_issuer.clear();
        self.discretionary_overflow_fingerprints.clear();
        self.watchdog_overflow_fingerprints.clear();
        self.overflow_by_issuer.clear();
        self.overflow_fingerprints.clear();
        self.imminent_corroborators.clear();
        self.uninspected_imminent_ledger_seqs.clear();
        self.uninspected_discretionary_ledger_seqs.clear();
        self.rehydrated_imminent_overflow.clear();
        self.rehydrated_discretionary_overflow.clear();
        self.rehydrated_clock_alerts.clear();
        self.rehydrated_immediate.clear();
        self.rehydrated_pending.clear();
        self.pending_by_issuer.clear();
        self.immediate_by_issuer.clear();
        self.clock_by_watchdog.clear();
        self.active_pending_fingerprints.clear();
        self.active_imminent_fingerprints.clear();
        self.active_clock_fingerprints.clear();
        self.issuer_last_sec.clear();
        self.watchdog_last_sec.clear();
        self.key_era_seq = 0;
        self.historical_workers.clear();
        self.historical_watchdogs.clear();

        let q_len = DOMAIN_S3STAR_QUARANTINE.len() + 80;
        let clr_v1_len = DOMAIN_S3STAR_QUARANTINE_CLEAR_V1.len() + 112;
        let clr_len = DOMAIN_S3STAR_QUARANTINE_CLEAR.len() + 144 + 64;
        let min_ovf_len = DOMAIN_IMMINENT_OVERFLOW.len() + 116;
        let ovf_insp_v1_len = DOMAIN_IMMINENT_OVERFLOW_INSPECTED_V1.len() + 40;
        let ovf_insp_len = DOMAIN_IMMINENT_OVERFLOW_INSPECTED.len() + 80 + 64;
        let clr_ovf_v1_len = DOMAIN_IMMINENT_OVERFLOW_CLEAR_V1.len() + 112;
        let clr_ovf_len = DOMAIN_IMMINENT_OVERFLOW_CLEAR.len() + 112 + 64;
        let min_disc_ovf_len = DOMAIN_DISCRETIONARY_OVERFLOW.len() + 116;
        let disc_insp_v1_len = DOMAIN_DISCRETIONARY_OVERFLOW_INSPECTED_V1.len() + 40;
        let disc_insp_len = DOMAIN_DISCRETIONARY_OVERFLOW_INSPECTED.len() + 80 + 64;
        let clr_disc_v1_len = DOMAIN_DISCRETIONARY_OVERFLOW_CLEAR_V1.len() + 112;
        let clr_disc_len = DOMAIN_DISCRETIONARY_OVERFLOW_CLEAR.len() + 112 + 64;
        let min_wd_ovf_len = DOMAIN_WATCHDOG_OVERFLOW.len() + 108;
        let min_admit_len = DOMAIN_NOVELTY_ADMIT.len() + 109 + 64;
        let consumed_v1_len = DOMAIN_NOVELTY_CONSUMED_V1.len() + 41;
        let consumed_len = DOMAIN_NOVELTY_CONSUMED.len() + 81 + 64;
        let min_key_era_len = DOMAIN_NOVELTY_KEY_ERA_V1.len() + 96 + 64;
        let total = ledger.heads()?.contingency_total_sealed;
        let mut replayed = 0_usize;
        let mut latest_worker_era: Option<BTreeSet<[u8; 32]>> = None;
        let mut latest_watchdog_era: Option<BTreeSet<[u8; 32]>> = None;

        // Pass 1: Replay S3*-signed key-era rotation manifests so previously attested keys remain
        // valid for historical immutable admit records while staying barred from live intake (`F3`).
        for seq in 1..=total {
            let rec = ledger.read_contingency(seq)?;
            if rec.payload.len() >= min_key_era_len
                && rec.payload.starts_with(DOMAIN_NOVELTY_KEY_ERA_V1)
            {
                let off = DOMAIN_NOVELTY_KEY_ERA_V1.len();
                let rec_cust: [u8; 32] = rec.payload[off..off + 32]
                    .try_into()
                    .map_err(|_| HostError::InvalidConfiguration("corrupt key era custodian"))?;
                let rec_aud: [u8; 32] = rec.payload[off + 32..off + 64]
                    .try_into()
                    .map_err(|_| HostError::InvalidConfiguration("corrupt key era auditor"))?;
                if rec_cust != self.custodian_pk || rec_aud != self.s3_star_auditor_pk {
                    continue;
                }
                let era_seq = u64::from_le_bytes(
                    rec.payload[off + 64..off + 72]
                        .try_into()
                        .map_err(|_| HostError::InvalidConfiguration("corrupt key era seq"))?,
                );
                let _rec_sec = u64::from_le_bytes(
                    rec.payload[off + 72..off + 80]
                        .try_into()
                        .map_err(|_| HostError::InvalidConfiguration("corrupt key era sec"))?,
                );
                if era_seq == 0 || era_seq != self.key_era_seq.saturating_add(1) {
                    return Err(HostError::LeaseViolation(
                        "non-sequential key era record in CONTINGENCY_TAPE",
                    ));
                }
                let sig_start = rec.payload.len() - 64;
                let s3_sig: [u8; 64] = rec.payload[sig_start..]
                    .try_into()
                    .map_err(|_| HostError::InvalidConfiguration("corrupt key era sig"))?;
                let s3_vk = VerifyingKey::from_bytes(&self.s3_star_auditor_pk)
                    .map_err(|_| HostError::MalformedSignature)?;
                s3_vk
                    .verify_strict(&rec.payload[..sig_start], &Signature::from_bytes(&s3_sig))
                    .map_err(|_| HostError::MalformedSignature)?;

                let mut cursor = off + 80;
                let mut sets: [BTreeSet<[u8; 32]>; 4] = [
                    BTreeSet::new(),
                    BTreeSet::new(),
                    BTreeSet::new(),
                    BTreeSet::new(),
                ];
                for set in &mut sets {
                    if cursor + 4 > sig_start {
                        return Err(HostError::InvalidConfiguration("truncated key era set header"));
                    }
                    let count = usize::try_from(u32::from_le_bytes(
                        rec.payload[cursor..cursor + 4]
                            .try_into()
                            .map_err(|_| HostError::InvalidConfiguration("corrupt key era count"))?,
                    ))
                    .map_err(|_| HostError::InvalidConfiguration("key era count cast"))?;
                    cursor += 4;
                    let bytes_needed = count.saturating_mul(32);
                    if cursor.saturating_add(bytes_needed) > sig_start {
                        return Err(HostError::InvalidConfiguration("truncated key era keys"));
                    }
                    for _ in 0..count {
                        let pk: [u8; 32] = rec.payload[cursor..cursor + 32]
                            .try_into()
                            .map_err(|_| HostError::InvalidConfiguration("corrupt key era pk"))?;
                        set.insert(pk);
                        cursor += 32;
                    }
                }
                if cursor != sig_start {
                    return Err(HostError::InvalidConfiguration("trailing bytes in key era record"));
                }
                let [active_w, active_wd, retired_w, retired_wd] = sets;
                Self::validate_key_era_sets(
                    &self.custodian_pk,
                    &self.s3_star_auditor_pk,
                    &active_w,
                    &active_wd,
                    &retired_w,
                    &retired_wd,
                )?;
                self.historical_workers.extend(active_w.iter().copied());
                self.historical_workers.extend(retired_w);
                self.historical_watchdogs.extend(active_wd.iter().copied());
                self.historical_watchdogs.extend(retired_wd);
                self.key_era_seq = era_seq;
                latest_worker_era = Some(active_w);
                latest_watchdog_era = Some(active_wd);
                replayed = replayed.saturating_add(1);
            }
        }
        if let (Some(latest_w), Some(latest_wd)) = (latest_worker_era, latest_watchdog_era) {
            if self.bucket.allowed_issuers.as_ref() != Some(&latest_w)
                || self.allowed_watchdogs.as_ref() != Some(&latest_wd)
            {
                return Err(HostError::LeaseViolation(
                    "startup worker/watchdog allowlist contradicts latest S3*-signed key era",
                ));
            }
        }

        for seq in 1..=total {
            let rec = ledger.read_contingency(seq)?;
            if rec.payload.len() == q_len && rec.payload.starts_with(DOMAIN_S3STAR_QUARANTINE) {
                let off = DOMAIN_S3STAR_QUARANTINE.len();
                let rec_custodian: [u8; 32] = rec.payload[off..off + 32]
                    .try_into()
                    .map_err(|_| HostError::InvalidConfiguration("corrupt quarantine custodian"))?;
                if rec_custodian != self.custodian_pk {
                    continue;
                }
                let issuer: [u8; 32] = rec.payload[off + 32..off + 64]
                    .try_into()
                    .map_err(|_| HostError::InvalidConfiguration("corrupt quarantine issuer"))?;
                let q_seq = u64::from_le_bytes(
                    rec.payload[off + 64..off + 72]
                        .try_into()
                        .map_err(|_| HostError::InvalidConfiguration("corrupt quarantine seq"))?,
                );
                let rec_sec = u64::from_le_bytes(
                    rec.payload[off + 72..off + 80]
                        .try_into()
                        .map_err(|_| HostError::InvalidConfiguration("corrupt quarantine sec"))?,
                );
                let prev_seq = self.quarantine_seq.get(&issuer).copied().unwrap_or(0);
                if q_seq >= prev_seq {
                    self.quarantine_seq.insert(issuer, q_seq);
                    self.quarantined_issuers.insert(issuer);
                }
                let prev_sec = self.quarantine_last_sec.get(&issuer).copied().unwrap_or(0);
                self.quarantine_last_sec.insert(issuer, prev_sec.max(rec_sec));
                self.s3_star_quarantine_events = self.s3_star_quarantine_events.saturating_add(1);
                replayed = replayed.saturating_add(1);
            } else if rec.payload.len() == clr_v1_len
                && rec.payload.starts_with(DOMAIN_S3STAR_QUARANTINE_CLEAR_V1)
            {
                let off = DOMAIN_S3STAR_QUARANTINE_CLEAR_V1.len();
                let rec_custodian: [u8; 32] = rec.payload[off..off + 32]
                    .try_into()
                    .map_err(|_| HostError::InvalidConfiguration("corrupt v1 clear custodian"))?;
                if rec_custodian == self.custodian_pk {
                    return Err(HostError::MalformedSignature);
                }
            } else if rec.payload.len() == clr_len
                && rec.payload.starts_with(DOMAIN_S3STAR_QUARANTINE_CLEAR)
            {
                let off = DOMAIN_S3STAR_QUARANTINE_CLEAR.len();
                let rec_custodian: [u8; 32] = rec.payload[off..off + 32]
                    .try_into()
                    .map_err(|_| HostError::InvalidConfiguration("corrupt clear custodian"))?;
                let rec_auditor: [u8; 32] = rec.payload[off + 32..off + 64]
                    .try_into()
                    .map_err(|_| HostError::InvalidConfiguration("corrupt clear auditor"))?;
                if rec_custodian != self.custodian_pk || rec_auditor != self.s3_star_auditor_pk {
                    continue;
                }
                let issuer: [u8; 32] = rec.payload[off + 64..off + 96]
                    .try_into()
                    .map_err(|_| HostError::InvalidConfiguration("corrupt clear issuer"))?;
                let q_seq = u64::from_le_bytes(
                    rec.payload[off + 96..off + 104]
                        .try_into()
                        .map_err(|_| HostError::InvalidConfiguration("corrupt clear seq"))?,
                );
                let rec_sec = u64::from_le_bytes(
                    rec.payload[off + 104..off + 112]
                        .try_into()
                        .map_err(|_| HostError::InvalidConfiguration("corrupt clear sec"))?,
                );
                let audit_digest: [u8; 32] = rec.payload[off + 112..off + 144]
                    .try_into()
                    .map_err(|_| HostError::InvalidConfiguration("corrupt clear digest"))?;
                let s3_sig: [u8; 64] = rec.payload[off + 144..off + 208]
                    .try_into()
                    .map_err(|_| HostError::InvalidConfiguration("corrupt clear sig"))?;
                let expected_msg =
                    self.quarantine_clearance_message(&issuer, q_seq, &audit_digest, rec_sec);
                let s3_vk = VerifyingKey::from_bytes(&self.s3_star_auditor_pk)
                    .map_err(|_| HostError::MalformedSignature)?;
                s3_vk
                    .verify_strict(&expected_msg, &Signature::from_bytes(&s3_sig))
                    .map_err(|_| HostError::MalformedSignature)?;
                let cur_seq = self.quarantine_seq.get(&issuer).copied().unwrap_or(0);
                if q_seq >= cur_seq {
                    self.quarantine_seq.insert(issuer, q_seq);
                    self.quarantined_issuers.remove(&issuer);
                }
                let prev_sec = self.quarantine_last_sec.get(&issuer).copied().unwrap_or(0);
                self.quarantine_last_sec.insert(issuer, prev_sec.max(rec_sec));
                replayed = replayed.saturating_add(1);
            } else if rec.payload.len() >= min_ovf_len
                && rec.payload.starts_with(DOMAIN_IMMINENT_OVERFLOW)
            {
                let off = DOMAIN_IMMINENT_OVERFLOW.len();
                let rec_custodian: [u8; 32] = rec.payload[off..off + 32]
                    .try_into()
                    .map_err(|_| HostError::InvalidConfiguration("corrupt overflow custodian"))?;
                if rec_custodian != self.custodian_pk {
                    continue;
                }
                let issuer: [u8; 32] = rec.payload[off + 32..off + 64]
                    .try_into()
                    .map_err(|_| HostError::InvalidConfiguration("corrupt overflow issuer"))?;
                let fp: [u8; 32] = rec.payload[off + 64..off + 96]
                    .try_into()
                    .map_err(|_| HostError::InvalidConfiguration("corrupt overflow fp"))?;
                let ovf_seq = u64::from_le_bytes(
                    rec.payload[off + 96..off + 104]
                        .try_into()
                        .map_err(|_| HostError::InvalidConfiguration("corrupt overflow seq"))?,
                );
                let rec_sec = u64::from_le_bytes(
                    rec.payload[off + 104..off + 112]
                        .try_into()
                        .map_err(|_| HostError::InvalidConfiguration("corrupt overflow sec"))?,
                );
                let sealed_len_u32 = u32::from_le_bytes(
                    rec.payload[off + 112..off + 116]
                        .try_into()
                        .map_err(|_| HostError::InvalidConfiguration("corrupt overflow payload len"))?,
                );
                let sealed_len = usize::try_from(sealed_len_u32)
                    .map_err(|_| HostError::InvalidConfiguration("corrupt overflow len cast"))?;
                if sealed_len > MAX_SEALED_OVERFLOW_PAYLOAD_BYTES
                    || rec.payload.len() != min_ovf_len + sealed_len
                {
                    return Err(HostError::InvalidConfiguration("corrupt overflow payload bounds"));
                }
                self.imminent_overflow_events = self.imminent_overflow_events.saturating_add(1);
                self.overflow_escalation_seq = self.overflow_escalation_seq.max(ovf_seq);
                self.overflow_last_sec = self.overflow_last_sec.max(rec_sec);
                self.overflow_s3_star_escalation = true;
                self.overflow_fingerprints.insert(fp);
                let cur = self.overflow_by_issuer.get(&issuer).copied().unwrap_or(0);
                self.overflow_by_issuer.insert(issuer, cur.saturating_add(1));
                self.imminent_corroborators.entry(fp).or_default().insert(issuer);
                self.rehydrated_imminent_overflow.push_back((
                    seq,
                    issuer,
                    fp,
                    rec.payload[min_ovf_len..min_ovf_len + sealed_len].to_vec(),
                ));
                let prev_sec = self.issuer_last_sec.get(&issuer).copied().unwrap_or(0);
                self.issuer_last_sec.insert(issuer, prev_sec.max(rec_sec));
                replayed = replayed.saturating_add(1);
            } else if rec.payload.len() == ovf_insp_v1_len
                && rec.payload.starts_with(DOMAIN_IMMINENT_OVERFLOW_INSPECTED_V1)
            {
                let off = DOMAIN_IMMINENT_OVERFLOW_INSPECTED_V1.len();
                let rec_custodian: [u8; 32] = rec.payload[off..off + 32]
                    .try_into()
                    .map_err(|_| HostError::InvalidConfiguration("corrupt v1 ovf insp custodian"))?;
                if rec_custodian == self.custodian_pk {
                    return Err(HostError::MalformedSignature);
                }
            } else if rec.payload.len() == ovf_insp_len
                && rec.payload.starts_with(DOMAIN_IMMINENT_OVERFLOW_INSPECTED)
            {
                let off = DOMAIN_IMMINENT_OVERFLOW_INSPECTED.len();
                let rec_custodian: [u8; 32] = rec.payload[off..off + 32]
                    .try_into()
                    .map_err(|_| HostError::InvalidConfiguration("corrupt ovf insp custodian"))?;
                let rec_auditor: [u8; 32] = rec.payload[off + 32..off + 64]
                    .try_into()
                    .map_err(|_| HostError::InvalidConfiguration("corrupt ovf insp auditor"))?;
                if rec_custodian != self.custodian_pk || rec_auditor != self.s3_star_auditor_pk {
                    continue;
                }
                let target_seq = u64::from_le_bytes(
                    rec.payload[off + 64..off + 72]
                        .try_into()
                        .map_err(|_| HostError::InvalidConfiguration("corrupt ovf insp seq"))?,
                );
                let rec_sec = u64::from_le_bytes(
                    rec.payload[off + 72..off + 80]
                        .try_into()
                        .map_err(|_| HostError::InvalidConfiguration("corrupt ovf insp sec"))?,
                );
                let s3_sig: [u8; 64] = rec.payload[off + 80..off + 144]
                    .try_into()
                    .map_err(|_| HostError::InvalidConfiguration("corrupt ovf insp sig"))?;
                self.verify_overflow_inspect_sig(true, target_seq, rec_sec, &s3_sig)?;
                if let Some(pos) = self
                    .rehydrated_imminent_overflow
                    .iter()
                    .position(|(s, _, _, _)| *s == target_seq)
                {
                    if let Some((_, issuer, fp, _)) =
                        self.rehydrated_imminent_overflow.remove(pos)
                    {
                        self.release_imminent_overflow_accounting(issuer, fp);
                    }
                }
                replayed = replayed.saturating_add(1);
            } else if rec.payload.len() == clr_ovf_v1_len
                && rec.payload.starts_with(DOMAIN_IMMINENT_OVERFLOW_CLEAR_V1)
            {
                let off = DOMAIN_IMMINENT_OVERFLOW_CLEAR_V1.len();
                let rec_custodian: [u8; 32] = rec.payload[off..off + 32]
                    .try_into()
                    .map_err(|_| HostError::InvalidConfiguration("corrupt v1 ovf clr custodian"))?;
                let rec_auditor: [u8; 32] = rec.payload[off + 32..off + 64]
                    .try_into()
                    .map_err(|_| HostError::InvalidConfiguration("corrupt v1 ovf clr auditor"))?;
                if rec_custodian == self.custodian_pk && rec_auditor == self.s3_star_auditor_pk {
                    return Err(HostError::MalformedSignature);
                }
            } else if rec.payload.len() == clr_ovf_len
                && rec.payload.starts_with(DOMAIN_IMMINENT_OVERFLOW_CLEAR)
            {
                let off = DOMAIN_IMMINENT_OVERFLOW_CLEAR.len();
                let rec_custodian: [u8; 32] = rec.payload[off..off + 32]
                    .try_into()
                    .map_err(|_| HostError::InvalidConfiguration("corrupt overflow clear custodian"))?;
                let rec_auditor: [u8; 32] = rec.payload[off + 32..off + 64]
                    .try_into()
                    .map_err(|_| HostError::InvalidConfiguration("corrupt overflow clear auditor"))?;
                if rec_custodian != self.custodian_pk || rec_auditor != self.s3_star_auditor_pk {
                    continue;
                }
                let clr_seq = u64::from_le_bytes(
                    rec.payload[off + 64..off + 72]
                        .try_into()
                        .map_err(|_| HostError::InvalidConfiguration("corrupt overflow clear seq"))?,
                );
                let rec_sec = u64::from_le_bytes(
                    rec.payload[off + 72..off + 80]
                        .try_into()
                        .map_err(|_| HostError::InvalidConfiguration("corrupt overflow clear sec"))?,
                );
                let audit_digest: [u8; 32] = rec.payload[off + 80..off + 112]
                    .try_into()
                    .map_err(|_| HostError::InvalidConfiguration("corrupt overflow clear digest"))?;
                let s3_sig: [u8; 64] = rec.payload[off + 112..off + 176]
                    .try_into()
                    .map_err(|_| HostError::InvalidConfiguration("corrupt overflow clear sig"))?;
                let expected_msg =
                    self.overflow_clearance_message(clr_seq, &audit_digest, rec_sec);
                let s3_vk = VerifyingKey::from_bytes(&self.s3_star_auditor_pk)
                    .map_err(|_| HostError::MalformedSignature)?;
                s3_vk
                    .verify_strict(&expected_msg, &Signature::from_bytes(&s3_sig))
                    .map_err(|_| HostError::MalformedSignature)?;
                self.overflow_last_sec = self.overflow_last_sec.max(rec_sec);
                if clr_seq >= self.overflow_escalation_seq {
                    self.overflow_escalation_seq = clr_seq;
                    self.overflow_s3_star_escalation = false;
                    self.rehydrated_imminent_overflow.clear();
                    self.overflow_by_issuer.clear();
                    for fp in std::mem::take(&mut self.overflow_fingerprints) {
                        if !self.active_imminent_fingerprints.contains(&fp) {
                            self.imminent_corroborators.remove(&fp);
                        }
                    }
                }
                replayed = replayed.saturating_add(1);
            } else if rec.payload.len() >= min_disc_ovf_len
                && rec.payload.starts_with(DOMAIN_DISCRETIONARY_OVERFLOW)
            {
                let off = DOMAIN_DISCRETIONARY_OVERFLOW.len();
                let rec_custodian: [u8; 32] = rec.payload[off..off + 32]
                    .try_into()
                    .map_err(|_| HostError::InvalidConfiguration("corrupt disc overflow custodian"))?;
                if rec_custodian != self.custodian_pk {
                    continue;
                }
                let issuer: [u8; 32] = rec.payload[off + 32..off + 64]
                    .try_into()
                    .map_err(|_| HostError::InvalidConfiguration("corrupt disc overflow issuer"))?;
                let fp: [u8; 32] = rec.payload[off + 64..off + 96]
                    .try_into()
                    .map_err(|_| HostError::InvalidConfiguration("corrupt disc overflow fp"))?;
                let disc_seq = u64::from_le_bytes(
                    rec.payload[off + 96..off + 104]
                        .try_into()
                        .map_err(|_| HostError::InvalidConfiguration("corrupt disc overflow seq"))?,
                );
                let rec_sec = u64::from_le_bytes(
                    rec.payload[off + 104..off + 112]
                        .try_into()
                        .map_err(|_| HostError::InvalidConfiguration("corrupt disc overflow sec"))?,
                );
                let sealed_len_u32 = u32::from_le_bytes(
                    rec.payload[off + 112..off + 116]
                        .try_into()
                        .map_err(|_| HostError::InvalidConfiguration("corrupt disc overflow len"))?,
                );
                let sealed_len = usize::try_from(sealed_len_u32)
                    .map_err(|_| HostError::InvalidConfiguration("corrupt disc overflow len cast"))?;
                if sealed_len > MAX_SEALED_OVERFLOW_PAYLOAD_BYTES
                    || rec.payload.len() != min_disc_ovf_len + sealed_len
                {
                    return Err(HostError::InvalidConfiguration("corrupt disc overflow bounds"));
                }
                self.discretionary_overflow_events =
                    self.discretionary_overflow_events.saturating_add(1);
                self.discretionary_overflow_seq = self.discretionary_overflow_seq.max(disc_seq);
                self.discretionary_overflow_last_sec =
                    self.discretionary_overflow_last_sec.max(rec_sec);
                self.discretionary_overflow_throttle = true;
                self.discretionary_overflow_fingerprints.insert(fp);
                let cur = self
                    .discretionary_overflow_by_issuer
                    .get(&issuer)
                    .copied()
                    .unwrap_or(0);
                self.discretionary_overflow_by_issuer
                    .insert(issuer, cur.saturating_add(1));
                self.rehydrated_discretionary_overflow.push_back((
                    seq,
                    issuer,
                    fp,
                    rec.payload[min_disc_ovf_len..min_disc_ovf_len + sealed_len].to_vec(),
                ));
                let prev_sec = self.issuer_last_sec.get(&issuer).copied().unwrap_or(0);
                self.issuer_last_sec.insert(issuer, prev_sec.max(rec_sec));
                replayed = replayed.saturating_add(1);
            } else if rec.payload.len() == disc_insp_v1_len
                && rec.payload.starts_with(DOMAIN_DISCRETIONARY_OVERFLOW_INSPECTED_V1)
            {
                let off = DOMAIN_DISCRETIONARY_OVERFLOW_INSPECTED_V1.len();
                let rec_custodian: [u8; 32] = rec.payload[off..off + 32]
                    .try_into()
                    .map_err(|_| {
                        HostError::InvalidConfiguration("corrupt v1 disc insp custodian")
                    })?;
                if rec_custodian == self.custodian_pk {
                    return Err(HostError::MalformedSignature);
                }
            } else if rec.payload.len() == disc_insp_len
                && rec.payload.starts_with(DOMAIN_DISCRETIONARY_OVERFLOW_INSPECTED)
            {
                let off = DOMAIN_DISCRETIONARY_OVERFLOW_INSPECTED.len();
                let rec_custodian: [u8; 32] = rec.payload[off..off + 32]
                    .try_into()
                    .map_err(|_| HostError::InvalidConfiguration("corrupt disc insp custodian"))?;
                let rec_auditor: [u8; 32] = rec.payload[off + 32..off + 64]
                    .try_into()
                    .map_err(|_| HostError::InvalidConfiguration("corrupt disc insp auditor"))?;
                if rec_custodian != self.custodian_pk || rec_auditor != self.s3_star_auditor_pk {
                    continue;
                }
                let target_seq = u64::from_le_bytes(
                    rec.payload[off + 64..off + 72]
                        .try_into()
                        .map_err(|_| HostError::InvalidConfiguration("corrupt disc insp seq"))?,
                );
                let rec_sec = u64::from_le_bytes(
                    rec.payload[off + 72..off + 80]
                        .try_into()
                        .map_err(|_| HostError::InvalidConfiguration("corrupt disc insp sec"))?,
                );
                let s3_sig: [u8; 64] = rec.payload[off + 80..off + 144]
                    .try_into()
                    .map_err(|_| HostError::InvalidConfiguration("corrupt disc insp sig"))?;
                self.verify_overflow_inspect_sig(false, target_seq, rec_sec, &s3_sig)?;
                if let Some(pos) = self
                    .rehydrated_discretionary_overflow
                    .iter()
                    .position(|(s, _, _, _)| *s == target_seq)
                {
                    if let Some((_, issuer, fp, _)) =
                        self.rehydrated_discretionary_overflow.remove(pos)
                    {
                        self.release_discretionary_overflow_accounting(issuer, fp);
                    }
                }
                replayed = replayed.saturating_add(1);
            } else if rec.payload.len() == clr_disc_v1_len
                && rec.payload.starts_with(DOMAIN_DISCRETIONARY_OVERFLOW_CLEAR_V1)
            {
                let off = DOMAIN_DISCRETIONARY_OVERFLOW_CLEAR_V1.len();
                let rec_custodian: [u8; 32] = rec.payload[off..off + 32]
                    .try_into()
                    .map_err(|_| HostError::InvalidConfiguration("corrupt v1 disc clr custodian"))?;
                let rec_auditor: [u8; 32] = rec.payload[off + 32..off + 64]
                    .try_into()
                    .map_err(|_| HostError::InvalidConfiguration("corrupt v1 disc clr auditor"))?;
                if rec_custodian == self.custodian_pk && rec_auditor == self.s3_star_auditor_pk {
                    return Err(HostError::MalformedSignature);
                }
            } else if rec.payload.len() == clr_disc_len
                && rec.payload.starts_with(DOMAIN_DISCRETIONARY_OVERFLOW_CLEAR)
            {
                let off = DOMAIN_DISCRETIONARY_OVERFLOW_CLEAR.len();
                let rec_custodian: [u8; 32] = rec.payload[off..off + 32]
                    .try_into()
                    .map_err(|_| HostError::InvalidConfiguration("corrupt disc clear custodian"))?;
                let rec_auditor: [u8; 32] = rec.payload[off + 32..off + 64]
                    .try_into()
                    .map_err(|_| HostError::InvalidConfiguration("corrupt disc clear auditor"))?;
                if rec_custodian != self.custodian_pk || rec_auditor != self.s3_star_auditor_pk {
                    continue;
                }
                let clr_seq = u64::from_le_bytes(
                    rec.payload[off + 64..off + 72]
                        .try_into()
                        .map_err(|_| HostError::InvalidConfiguration("corrupt disc clear seq"))?,
                );
                let rec_sec = u64::from_le_bytes(
                    rec.payload[off + 72..off + 80]
                        .try_into()
                        .map_err(|_| HostError::InvalidConfiguration("corrupt disc clear sec"))?,
                );
                let audit_digest: [u8; 32] = rec.payload[off + 80..off + 112]
                    .try_into()
                    .map_err(|_| HostError::InvalidConfiguration("corrupt disc clear digest"))?;
                let s3_sig: [u8; 64] = rec.payload[off + 112..off + 176]
                    .try_into()
                    .map_err(|_| HostError::InvalidConfiguration("corrupt disc clear sig"))?;
                let expected_msg = self.discretionary_overflow_clearance_message(
                    clr_seq,
                    &audit_digest,
                    rec_sec,
                );
                let s3_vk = VerifyingKey::from_bytes(&self.s3_star_auditor_pk)
                    .map_err(|_| HostError::MalformedSignature)?;
                s3_vk
                    .verify_strict(&expected_msg, &Signature::from_bytes(&s3_sig))
                    .map_err(|_| HostError::MalformedSignature)?;
                self.discretionary_overflow_last_sec =
                    self.discretionary_overflow_last_sec.max(rec_sec);
                if clr_seq >= self.discretionary_overflow_seq {
                    self.discretionary_overflow_seq = clr_seq;
                    self.discretionary_overflow_throttle = false;
                    self.discretionary_overflow_fingerprints.clear();
                    self.discretionary_overflow_by_issuer.clear();
                    self.rehydrated_discretionary_overflow.clear();
                }
                replayed = replayed.saturating_add(1);
            } else if rec.payload.len() >= min_wd_ovf_len
                && rec.payload.starts_with(DOMAIN_WATCHDOG_OVERFLOW)
            {
                let off = DOMAIN_WATCHDOG_OVERFLOW.len();
                let rec_custodian: [u8; 32] = rec.payload[off..off + 32]
                    .try_into()
                    .map_err(|_| HostError::InvalidConfiguration("corrupt wd overflow custodian"))?;
                if rec_custodian != self.custodian_pk {
                    continue;
                }
                let fp: [u8; 32] = rec.payload[off + 64..off + 96]
                    .try_into()
                    .map_err(|_| HostError::InvalidConfiguration("corrupt wd overflow fp"))?;
                let sealed_len_u32 = u32::from_le_bytes(
                    rec.payload[off + 104..off + 108]
                        .try_into()
                        .map_err(|_| HostError::InvalidConfiguration("corrupt wd overflow len"))?,
                );
                let sealed_len = usize::try_from(sealed_len_u32)
                    .map_err(|_| HostError::InvalidConfiguration("corrupt wd overflow len cast"))?;
                if sealed_len > MAX_SEALED_OVERFLOW_PAYLOAD_BYTES
                    || rec.payload.len() != min_wd_ovf_len + sealed_len
                {
                    return Err(HostError::InvalidConfiguration("corrupt wd overflow bounds"));
                }
                self.watchdog_overflow_events = self.watchdog_overflow_events.saturating_add(1);
                self.watchdog_overflow_fingerprints.insert(fp);
                replayed = replayed.saturating_add(1);
            } else if rec.payload.len() >= min_admit_len
                && rec.payload.starts_with(DOMAIN_NOVELTY_ADMIT)
            {
                let off = DOMAIN_NOVELTY_ADMIT.len();
                let rec_custodian: [u8; 32] = rec.payload[off..off + 32]
                    .try_into()
                    .map_err(|_| HostError::InvalidConfiguration("corrupt admit custodian"))?;
                if rec_custodian != self.custodian_pk {
                    continue;
                }
                let track = rec.payload[off + 32];
                let signer_pk: [u8; 32] = rec.payload[off + 33..off + 65]
                    .try_into()
                    .map_err(|_| HostError::InvalidConfiguration("corrupt admit signer"))?;
                let fp: [u8; 32] = rec.payload[off + 65..off + 97]
                    .try_into()
                    .map_err(|_| HostError::InvalidConfiguration("corrupt admit fp"))?;
                let rec_sec = u64::from_le_bytes(
                    rec.payload[off + 97..off + 105]
                        .try_into()
                        .map_err(|_| HostError::InvalidConfiguration("corrupt admit sec"))?,
                );
                let raw_len_u32 = u32::from_le_bytes(
                    rec.payload[off + 105..off + 109]
                        .try_into()
                        .map_err(|_| HostError::InvalidConfiguration("corrupt admit len"))?,
                );
                let raw_len = usize::try_from(raw_len_u32)
                    .map_err(|_| HostError::InvalidConfiguration("corrupt admit len cast"))?;
                if raw_len > MAX_SEALED_OVERFLOW_PAYLOAD_BYTES
                    || rec.payload.len() != min_admit_len + raw_len
                {
                    return Err(HostError::InvalidConfiguration("corrupt admit bounds"));
                }
                let raw_bytes = &rec.payload[off + 109..off + 109 + raw_len];
                if *blake3::hash(raw_bytes).as_bytes() != fp {
                    return Err(HostError::InvalidConfiguration("corrupt admit blake3 digest"));
                }
                let sig: [u8; 64] = rec.payload[off + 109 + raw_len..off + 109 + raw_len + 64]
                    .try_into()
                    .map_err(|_| HostError::InvalidConfiguration("corrupt admit sig"))?;
                let sig_msg = match track {
                    0 => {
                        let allowed_cur = self
                            .allowed_watchdogs
                            .as_ref()
                            .is_some_and(|w| w.contains(&signer_pk));
                        if !allowed_cur && !self.historical_watchdogs.contains(&signer_pk) {
                            return Err(HostError::LeaseViolation(
                                "unattested watchdog admit record in CONTINGENCY_TAPE",
                            ));
                        }
                        Self::watchdog_clock_signing_payload(
                            &self.custodian_pk,
                            &signer_pk,
                            rec_sec,
                            raw_bytes,
                        )
                    }
                    1 => {
                        if !self.imminent_bucket.is_attested(&signer_pk)
                            && !self.historical_workers.contains(&signer_pk)
                        {
                            return Err(HostError::LeaseViolation(
                                "unattested worker admit record in CONTINGENCY_TAPE",
                            ));
                        }
                        Self::worker_imminent_signing_payload(
                            &self.custodian_pk,
                            &signer_pk,
                            rec_sec,
                            raw_bytes,
                        )
                    }
                    2 => {
                        if !self.bucket.is_attested(&signer_pk)
                            && !self.historical_workers.contains(&signer_pk)
                        {
                            return Err(HostError::LeaseViolation(
                                "unattested discretionary admit record in CONTINGENCY_TAPE",
                            ));
                        }
                        Self::discretionary_signing_payload(
                            &self.custodian_pk,
                            &signer_pk,
                            rec_sec,
                            raw_bytes,
                        )
                    }
                    _ => {
                        return Err(HostError::InvalidConfiguration("unknown admit track tag"));
                    }
                };
                let vk = VerifyingKey::from_bytes(&signer_pk)
                    .map_err(|_| HostError::MalformedSignature)?;
                vk.verify_strict(&sig_msg, &Signature::from_bytes(&sig))
                    .map_err(|_| HostError::MalformedSignature)?;
                match track {
                    0 => {
                        let cur = self.clock_by_watchdog.get(&signer_pk).copied().unwrap_or(0);
                        self.clock_by_watchdog.insert(signer_pk, cur.saturating_add(1));
                        self.active_clock_fingerprints.insert(fp);
                        self.rehydrated_clock_alerts.push_back((
                            seq,
                            signer_pk,
                            fp,
                            raw_bytes.to_vec(),
                        ));
                        let prev = self.watchdog_last_sec.get(&signer_pk).copied().unwrap_or(0);
                        self.watchdog_last_sec.insert(signer_pk, prev.max(rec_sec));
                    }
                    1 => {
                        let cur = self.immediate_by_issuer.get(&signer_pk).copied().unwrap_or(0);
                        self.immediate_by_issuer.insert(signer_pk, cur.saturating_add(1));
                        self.active_imminent_fingerprints.insert(fp);
                        self.imminent_corroborators.entry(fp).or_default().insert(signer_pk);
                        self.rehydrated_immediate.push_back((
                            seq,
                            signer_pk,
                            fp,
                            raw_bytes.to_vec(),
                        ));
                        let prev = self.issuer_last_sec.get(&signer_pk).copied().unwrap_or(0);
                        self.issuer_last_sec.insert(signer_pk, prev.max(rec_sec));
                    }
                    _ => {
                        let cur = self.pending_by_issuer.get(&signer_pk).copied().unwrap_or(0);
                        self.pending_by_issuer.insert(signer_pk, cur.saturating_add(1));
                        self.active_pending_fingerprints.insert(fp);
                        self.rehydrated_pending.push_back((
                            seq,
                            signer_pk,
                            fp,
                            raw_bytes.to_vec(),
                        ));
                        let prev = self.issuer_last_sec.get(&signer_pk).copied().unwrap_or(0);
                        self.issuer_last_sec.insert(signer_pk, prev.max(rec_sec));
                    }
                }
                replayed = replayed.saturating_add(1);
            } else if rec.payload.len() == consumed_v1_len
                && rec.payload.starts_with(DOMAIN_NOVELTY_CONSUMED_V1)
            {
                let off = DOMAIN_NOVELTY_CONSUMED_V1.len();
                let rec_custodian: [u8; 32] = rec.payload[off..off + 32]
                    .try_into()
                    .map_err(|_| HostError::InvalidConfiguration("corrupt v1 consumed custodian"))?;
                if rec_custodian == self.custodian_pk {
                    return Err(HostError::MalformedSignature);
                }
            } else if rec.payload.len() == consumed_len
                && rec.payload.starts_with(DOMAIN_NOVELTY_CONSUMED)
            {
                let off = DOMAIN_NOVELTY_CONSUMED.len();
                let rec_custodian: [u8; 32] = rec.payload[off..off + 32]
                    .try_into()
                    .map_err(|_| HostError::InvalidConfiguration("corrupt consumed custodian"))?;
                let rec_auditor: [u8; 32] = rec.payload[off + 32..off + 64]
                    .try_into()
                    .map_err(|_| HostError::InvalidConfiguration("corrupt consumed auditor"))?;
                if rec_custodian != self.custodian_pk || rec_auditor != self.s3_star_auditor_pk {
                    continue;
                }
                let track = rec.payload[off + 64];
                let admit_seq = u64::from_le_bytes(
                    rec.payload[off + 65..off + 73]
                        .try_into()
                        .map_err(|_| HostError::InvalidConfiguration("corrupt consumed seq"))?,
                );
                let rec_sec = u64::from_le_bytes(
                    rec.payload[off + 73..off + 81]
                        .try_into()
                        .map_err(|_| HostError::InvalidConfiguration("corrupt consumed sec"))?,
                );
                let s3_sig: [u8; 64] = rec.payload[off + 81..off + 145]
                    .try_into()
                    .map_err(|_| HostError::InvalidConfiguration("corrupt consumed sig"))?;
                self.verify_novelty_consume_sig(track, admit_seq, rec_sec, &s3_sig)?;
                match track {
                    0 => {
                        if let Some(pos) = self
                            .rehydrated_clock_alerts
                            .iter()
                            .position(|(s, _, _, _)| *s == admit_seq)
                        {
                            if let Some((_, wd, fp, _)) = self.rehydrated_clock_alerts.remove(pos) {
                                self.active_clock_fingerprints.remove(&fp);
                                if let Some(c) = self.clock_by_watchdog.get_mut(&wd) {
                                    if *c <= 1 {
                                        self.clock_by_watchdog.remove(&wd);
                                    } else {
                                        *c -= 1;
                                    }
                                }
                            }
                        }
                    }
                    1 => {
                        if let Some(pos) = self
                            .rehydrated_immediate
                            .iter()
                            .position(|(s, _, _, _)| *s == admit_seq)
                        {
                            if let Some((_, iss, fp, _)) = self.rehydrated_immediate.remove(pos) {
                                self.active_imminent_fingerprints.remove(&fp);
                                if !self.overflow_fingerprints.contains(&fp) {
                                    self.imminent_corroborators.remove(&fp);
                                }
                                if let Some(c) = self.immediate_by_issuer.get_mut(&iss) {
                                    if *c <= 1 {
                                        self.immediate_by_issuer.remove(&iss);
                                    } else {
                                        *c -= 1;
                                    }
                                }
                            }
                        }
                    }
                    2 => {
                        if let Some(pos) = self
                            .rehydrated_pending
                            .iter()
                            .position(|(s, _, _, _)| *s == admit_seq)
                        {
                            if let Some((_, iss, fp, _)) = self.rehydrated_pending.remove(pos) {
                                self.active_pending_fingerprints.remove(&fp);
                                if let Some(c) = self.pending_by_issuer.get_mut(&iss) {
                                    if *c <= 1 {
                                        self.pending_by_issuer.remove(&iss);
                                    } else {
                                        *c -= 1;
                                    }
                                }
                            }
                        }
                    }
                    _ => {}
                }
                replayed = replayed.saturating_add(1);
            }
        }
        self.hydrated = true;
        Ok(replayed)
    }

    fn record_quarantine(
        &mut self,
        issuer: [u8; 32],
        now_secs: u64,
        ledger: &CustodyLedger,
    ) -> Result<(), HostError> {
        let next_seq = self
            .quarantine_seq
            .get(&issuer)
            .copied()
            .unwrap_or(0)
            .saturating_add(1);
        let next_last = self
            .quarantine_last_sec
            .get(&issuer)
            .copied()
            .unwrap_or(0)
            .max(now_secs);
        let mut msg = Vec::with_capacity(DOMAIN_S3STAR_QUARANTINE.len() + 80);
        msg.extend_from_slice(DOMAIN_S3STAR_QUARANTINE);
        msg.extend_from_slice(&self.custodian_pk);
        msg.extend_from_slice(&issuer);
        msg.extend_from_slice(&next_seq.to_le_bytes());
        msg.extend_from_slice(&now_secs.to_le_bytes());
        ledger.append_contingency(now_secs, now_secs, &msg)?;

        self.quarantined_issuers.insert(issuer);
        self.quarantine_seq.insert(issuer, next_seq);
        self.quarantine_last_sec.insert(issuer, next_last);
        self.s3_star_quarantine_events = self.s3_star_quarantine_events.saturating_add(1);
        Ok(())
    }

    #[allow(clippy::too_many_arguments)]
    fn append_admit_record(
        &self,
        track: u8,
        signer_pk: &[u8; 32],
        fingerprint: &[u8; 32],
        now_secs: u64,
        raw_bytes: &[u8],
        sig: &[u8; 64],
        ledger: &CustodyLedger,
    ) -> Result<u64, HostError> {
        let raw_len_u32 = u32::try_from(raw_bytes.len()).unwrap_or(u32::MAX);
        let mut msg = Vec::with_capacity(DOMAIN_NOVELTY_ADMIT.len() + 109 + raw_bytes.len() + 64);
        msg.extend_from_slice(DOMAIN_NOVELTY_ADMIT);
        msg.extend_from_slice(&self.custodian_pk);
        msg.push(track);
        msg.extend_from_slice(signer_pk);
        msg.extend_from_slice(fingerprint);
        msg.extend_from_slice(&now_secs.to_le_bytes());
        msg.extend_from_slice(&raw_len_u32.to_le_bytes());
        msg.extend_from_slice(raw_bytes);
        msg.extend_from_slice(sig);
        let rec = ledger.append_contingency(now_secs, now_secs, &msg)?;
        Ok(rec.seq)
    }

    fn append_consumed_record(
        &self,
        track: u8,
        admit_seq: u64,
        now_secs: u64,
        s3_star_sig: &[u8; 64],
        ledger: &CustodyLedger,
    ) -> Result<(), HostError> {
        let msg = self.verify_novelty_consume_sig(track, admit_seq, now_secs, s3_star_sig)?;
        let mut rec = Vec::with_capacity(msg.len() + 64);
        rec.extend_from_slice(&msg);
        rec.extend_from_slice(s3_star_sig);
        ledger.append_contingency(now_secs, now_secs, &rec)?;
        Ok(())
    }

    /// Pops the next isolated watchdog survival-clock alert, releasing its deduplication
    /// fingerprint and per-watchdog queued slot (in-memory convenience variant).
    pub fn pop_clock_alert(&mut self) -> Option<T> {
        if let Some((_, wd, fp, alert)) = self.clock_alerts.pop_front() {
            self.active_clock_fingerprints.remove(&fp);
            if let Some(count) = self.clock_by_watchdog.get_mut(&wd) {
                if *count <= 1 {
                    self.clock_by_watchdog.remove(&wd);
                } else {
                    *count -= 1;
                }
            }
            return Some(alert);
        }
        None
    }

    /// Verifies `s3_star_sig` (`s3_star_auditor_pk`), seals `v2` `DOMAIN_NOVELTY_CONSUMED` onto
    /// `CONTINGENCY_TAPE`, and pops the next isolated watchdog survival-clock alert.
    pub fn pop_clock_alert_persisted(
        &mut self,
        now_secs: u64,
        s3_star_sig: &[u8; 64],
        ledger: &CustodyLedger,
    ) -> Result<Option<T>, HostError> {
        self.require_hydrated()?;
        let Some(&(admit_seq, _, _, _)) = self.clock_alerts.front() else {
            return Ok(None);
        };
        self.append_consumed_record(0, admit_seq, now_secs, s3_star_sig, ledger)?;
        let (_, wd, fp, alert) = self
            .clock_alerts
            .pop_front()
            .ok_or(HostError::InvalidConfiguration("missing clock alert on pop"))?;
        self.active_clock_fingerprints.remove(&fp);
        if let Some(count) = self.clock_by_watchdog.get_mut(&wd) {
            if *count <= 1 {
                self.clock_by_watchdog.remove(&wd);
            } else {
                *count -= 1;
            }
        }
        Ok(Some(alert))
    }

    /// Number of queued watchdog survival-clock alerts (live + rehydrated).
    #[must_use]
    pub fn clock_alert_len(&self) -> usize {
        self.clock_alerts
            .len()
            .saturating_add(self.rehydrated_clock_alerts.len())
    }

    /// Number of rehydrated unconsumed watchdog survival-clock alerts.
    #[must_use]
    pub fn rehydrated_clock_alerts_len(&self) -> usize {
        self.rehydrated_clock_alerts.len()
    }

    /// Verifies `s3_star_sig`, seals `v2` `DOMAIN_NOVELTY_CONSUMED` on `CONTINGENCY_TAPE`, and
    /// pops the next rehydrated watchdog clock alert.
    #[allow(clippy::type_complexity)]
    pub fn pop_rehydrated_clock_alert_persisted(
        &mut self,
        now_secs: u64,
        s3_star_sig: &[u8; 64],
        ledger: &CustodyLedger,
    ) -> Result<Option<([u8; 32], [u8; 32], Vec<u8>)>, HostError> {
        self.require_hydrated()?;
        let Some(&(admit_seq, _, _, _)) = self.rehydrated_clock_alerts.front() else {
            return Ok(None);
        };
        self.append_consumed_record(0, admit_seq, now_secs, s3_star_sig, ledger)?;
        let (_, wd, fp, bytes) = self
            .rehydrated_clock_alerts
            .pop_front()
            .ok_or(HostError::InvalidConfiguration("missing rehydrated clock alert"))?;
        self.active_clock_fingerprints.remove(&fp);
        if let Some(count) = self.clock_by_watchdog.get_mut(&wd) {
            if *count <= 1 {
                self.clock_by_watchdog.remove(&wd);
            } else {
                *count -= 1;
            }
        }
        Ok(Some((wd, fp, bytes)))
    }

    /// Pops the next immediate alert, always draining isolated watchdog `clock_alerts` ahead of
    /// worker-flagged `immediate_relay` claims and releasing popped content fingerprints.
    pub fn pop_immediate(&mut self) -> Option<T> {
        if let Some(alert) = self.pop_clock_alert() {
            return Some(alert);
        }
        if let Some((_, issuer, fingerprint, payload)) = self.immediate_relay.pop_front() {
            self.active_imminent_fingerprints.remove(&fingerprint);
            if !self.overflow_fingerprints.contains(&fingerprint) {
                self.imminent_corroborators.remove(&fingerprint);
            }
            if let Some(count) = self.immediate_by_issuer.get_mut(&issuer) {
                if *count <= 1 {
                    self.immediate_by_issuer.remove(&issuer);
                } else {
                    *count -= 1;
                }
            }
            return Some(payload);
        }
        None
    }

    /// Verifies `s3_star_sig`, seals `v2` `DOMAIN_NOVELTY_CONSUMED` onto `CONTINGENCY_TAPE`, and
    /// pops the next immediate alert (watchdog `clock_alerts` ahead of worker `immediate_relay`).
    pub fn pop_immediate_persisted(
        &mut self,
        now_secs: u64,
        s3_star_sig: &[u8; 64],
        ledger: &CustodyLedger,
    ) -> Result<Option<T>, HostError> {
        self.require_hydrated()?;
        if let Some(alert) = self.pop_clock_alert_persisted(now_secs, s3_star_sig, ledger)? {
            return Ok(Some(alert));
        }
        let Some(&(admit_seq, _, _, _)) = self.immediate_relay.front() else {
            return Ok(None);
        };
        self.append_consumed_record(1, admit_seq, now_secs, s3_star_sig, ledger)?;
        let (_, issuer, fingerprint, payload) = self
            .immediate_relay
            .pop_front()
            .ok_or(HostError::InvalidConfiguration("missing immediate relay alert"))?;
        self.active_imminent_fingerprints.remove(&fingerprint);
        if !self.overflow_fingerprints.contains(&fingerprint) {
            self.imminent_corroborators.remove(&fingerprint);
        }
        if let Some(count) = self.immediate_by_issuer.get_mut(&issuer) {
            if *count <= 1 {
                self.immediate_by_issuer.remove(&issuer);
            } else {
                *count -= 1;
            }
        }
        Ok(Some(payload))
    }

    /// Number of queued immediate-relay `Omega_unspec` claims (live + rehydrated).
    #[must_use]
    pub fn immediate_len(&self) -> usize {
        self.immediate_relay
            .len()
            .saturating_add(self.rehydrated_immediate.len())
    }

    /// Number of rehydrated unconsumed worker-imminent claims.
    #[must_use]
    pub fn rehydrated_immediate_len(&self) -> usize {
        self.rehydrated_immediate.len()
    }

    /// Verifies `s3_star_sig`, seals `v2` `DOMAIN_NOVELTY_CONSUMED` on `CONTINGENCY_TAPE`, and
    /// pops the next rehydrated worker-imminent claim.
    #[allow(clippy::type_complexity)]
    pub fn pop_rehydrated_immediate_persisted(
        &mut self,
        now_secs: u64,
        s3_star_sig: &[u8; 64],
        ledger: &CustodyLedger,
    ) -> Result<Option<([u8; 32], [u8; 32], Vec<u8>)>, HostError> {
        self.require_hydrated()?;
        let Some(&(admit_seq, _, _, _)) = self.rehydrated_immediate.front() else {
            return Ok(None);
        };
        self.append_consumed_record(1, admit_seq, now_secs, s3_star_sig, ledger)?;
        let (_, issuer, fp, bytes) = self
            .rehydrated_immediate
            .pop_front()
            .ok_or(HostError::InvalidConfiguration("missing rehydrated immediate"))?;
        self.active_imminent_fingerprints.remove(&fp);
        if !self.overflow_fingerprints.contains(&fp) {
            self.imminent_corroborators.remove(&fp);
        }
        if let Some(count) = self.immediate_by_issuer.get_mut(&issuer) {
            if *count <= 1 {
                self.immediate_by_issuer.remove(&issuer);
            } else {
                *count -= 1;
            }
        }
        Ok(Some((issuer, fp, bytes)))
    }

    /// Pops the next queued unmodeled claim for off-console screening and `S3*` review,
    /// releasing its `BLAKE3` deduplication fingerprint and per-issuer pending slot.
    pub fn pop_next(&mut self) -> Option<T> {
        if let Some((_, issuer, fingerprint, payload)) = self.pending.pop_front() {
            self.active_pending_fingerprints.remove(&fingerprint);
            if let Some(count) = self.pending_by_issuer.get_mut(&issuer) {
                if *count <= 1 {
                    self.pending_by_issuer.remove(&issuer);
                } else {
                    *count -= 1;
                }
            }
            return Some(payload);
        }
        None
    }

    /// Verifies `s3_star_sig`, seals `v2` `DOMAIN_NOVELTY_CONSUMED` onto `CONTINGENCY_TAPE`, and
    /// pops the next queued off-console discretionary claim.
    pub fn pop_next_persisted(
        &mut self,
        now_secs: u64,
        s3_star_sig: &[u8; 64],
        ledger: &CustodyLedger,
    ) -> Result<Option<T>, HostError> {
        self.require_hydrated()?;
        let Some(&(admit_seq, _, _, _)) = self.pending.front() else {
            return Ok(None);
        };
        self.append_consumed_record(2, admit_seq, now_secs, s3_star_sig, ledger)?;
        let (_, issuer, fingerprint, payload) = self
            .pending
            .pop_front()
            .ok_or(HostError::InvalidConfiguration("missing pending claim"))?;
        self.active_pending_fingerprints.remove(&fingerprint);
        if let Some(count) = self.pending_by_issuer.get_mut(&issuer) {
            if *count <= 1 {
                self.pending_by_issuer.remove(&issuer);
            } else {
                *count -= 1;
            }
        }
        Ok(Some(payload))
    }

    /// Number of currently queued off-console `Omega_unspec` claims (live + rehydrated).
    #[must_use]
    pub fn pending_len(&self) -> usize {
        self.pending.len().saturating_add(self.rehydrated_pending.len())
    }

    /// Number of rehydrated unconsumed off-console discretionary claims.
    #[must_use]
    pub fn rehydrated_pending_len(&self) -> usize {
        self.rehydrated_pending.len()
    }

    /// Verifies `s3_star_sig`, seals `v2` `DOMAIN_NOVELTY_CONSUMED` on `CONTINGENCY_TAPE`, and
    /// pops the next rehydrated off-console claim.
    #[allow(clippy::type_complexity)]
    pub fn pop_rehydrated_pending_persisted(
        &mut self,
        now_secs: u64,
        s3_star_sig: &[u8; 64],
        ledger: &CustodyLedger,
    ) -> Result<Option<([u8; 32], [u8; 32], Vec<u8>)>, HostError> {
        self.require_hydrated()?;
        let Some(&(admit_seq, _, _, _)) = self.rehydrated_pending.front() else {
            return Ok(None);
        };
        self.append_consumed_record(2, admit_seq, now_secs, s3_star_sig, ledger)?;
        let (_, issuer, fp, bytes) = self
            .rehydrated_pending
            .pop_front()
            .ok_or(HostError::InvalidConfiguration("missing rehydrated pending"))?;
        self.active_pending_fingerprints.remove(&fp);
        if let Some(count) = self.pending_by_issuer.get_mut(&issuer) {
            if *count <= 1 {
                self.pending_by_issuer.remove(&issuer);
            } else {
                *count -= 1;
            }
        }
        Ok(Some((issuer, fp, bytes)))
    }
}

/// Returns `true` when a persisted `CONTINGENCY_TAPE` payload belongs to `NoveltyIntakeGate`
/// for `custodian_pk` (`F4`).
#[must_use]
pub fn is_novelty_record_for(custodian_pk: &[u8; 32], payload: &[u8]) -> bool {
    const PREFIXES: [&[u8]; 18] = [
        DOMAIN_S3STAR_QUARANTINE,
        DOMAIN_S3STAR_QUARANTINE_CLEAR,
        DOMAIN_S3STAR_QUARANTINE_CLEAR_V1,
        DOMAIN_IMMINENT_OVERFLOW,
        DOMAIN_IMMINENT_OVERFLOW_INSPECTED,
        DOMAIN_IMMINENT_OVERFLOW_INSPECTED_V1,
        DOMAIN_IMMINENT_OVERFLOW_CLEAR,
        DOMAIN_IMMINENT_OVERFLOW_CLEAR_V1,
        DOMAIN_DISCRETIONARY_OVERFLOW,
        DOMAIN_DISCRETIONARY_OVERFLOW_INSPECTED,
        DOMAIN_DISCRETIONARY_OVERFLOW_INSPECTED_V1,
        DOMAIN_DISCRETIONARY_OVERFLOW_CLEAR,
        DOMAIN_DISCRETIONARY_OVERFLOW_CLEAR_V1,
        DOMAIN_WATCHDOG_OVERFLOW,
        DOMAIN_NOVELTY_ADMIT,
        DOMAIN_NOVELTY_CONSUMED,
        DOMAIN_NOVELTY_CONSUMED_V1,
        DOMAIN_NOVELTY_KEY_ERA_V1,
    ];
    PREFIXES.iter().any(|prefix| {
        payload.len() >= prefix.len() + 32
            && payload.starts_with(prefix)
            && &payload[prefix.len()..prefix.len() + 32] == custodian_pk
    })
}

impl<T: AsRef<[u8]>> NoveltyIntakeGate<T> {
    /// Routes a signature-authenticated non-imminent discretionary `Omega_unspec` claim through
    /// attested-registry, `S3*` quarantine, Ed25519 caller verification, monotonic `now_secs`,
    /// content-bound `BLAKE3` deduplication (across active and overflowed payloads), per-issuer
    /// `pending` plus overflow quotas (triggering persisted `S3*` quarantine on exhaustion), token
    /// bucket rate limits, and persisted `Regime III-A` overflow throttling sealing payloads onto
    /// `CONTINGENCY_TAPE` until `S3*` drains and clears the backlog.
    pub fn submit_discretionary(
        &mut self,
        issuer: [u8; 32],
        payload: T,
        now_secs: u64,
        issuer_sig: &[u8; 64],
        ledger: &CustodyLedger,
    ) -> Result<NoveltyAdmission, HostError> {
        self.require_hydrated()?;
        if payload.as_ref().len() > MAX_SEALED_OVERFLOW_PAYLOAD_BYTES {
            return Err(HostError::InvalidConfiguration(
                "NoveltyIntakeGate payload exceeds 4096-byte custody limit",
            ));
        }
        if !self.bucket.is_attested(&issuer) {
            return Ok(NoveltyAdmission::RateLimited);
        }
        if self.quarantined_issuers.contains(&issuer) {
            return Ok(NoveltyAdmission::CredentialQuarantined);
        }
        let issuer_vk = VerifyingKey::from_bytes(&issuer).map_err(|_| HostError::MalformedSignature)?;
        let sig_msg =
            Self::discretionary_signing_payload(&self.custodian_pk, &issuer, now_secs, payload.as_ref());
        issuer_vk
            .verify_strict(&sig_msg, &Signature::from_bytes(issuer_sig))
            .map_err(|_| HostError::MalformedSignature)?;
        if let Some(&prev) = self.issuer_last_sec.get(&issuer) {
            if now_secs < prev {
                return Err(HostError::InvalidConfiguration(
                    "non-monotonic now_secs on NoveltyIntakeGate discretionary intake",
                ));
            }
        }
        self.issuer_last_sec.insert(issuer, now_secs);
        let fingerprint = *blake3::hash(payload.as_ref()).as_bytes();
        if self.active_pending_fingerprints.contains(&fingerprint)
            || self.discretionary_overflow_fingerprints.contains(&fingerprint)
        {
            return Ok(NoveltyAdmission::DuplicateSuppressed);
        }
        let pending_for_issuer = self.pending_by_issuer.get(&issuer).copied().unwrap_or(0);
        let overflow_for_issuer = self
            .discretionary_overflow_by_issuer
            .get(&issuer)
            .copied()
            .unwrap_or(0);
        if pending_for_issuer.saturating_add(overflow_for_issuer) >= self.max_per_issuer_pending {
            self.record_quarantine(issuer, now_secs, ledger)?;
            return Ok(NoveltyAdmission::CredentialQuarantined);
        }
        if !self.bucket.try_consume(issuer, 8, now_secs) {
            return Ok(NoveltyAdmission::RateLimited);
        }
        if self.pending.len().saturating_add(self.rehydrated_pending.len()) >= self.max_pending
            || self.discretionary_overflow_throttle
        {
            let next_disc_seq = self.discretionary_overflow_seq.saturating_add(1);
            let raw_bytes = payload.as_ref();
            let sealed_len = raw_bytes.len().min(MAX_SEALED_OVERFLOW_PAYLOAD_BYTES);
            let sealed_len_u32 = u32::try_from(sealed_len).unwrap_or(u32::MAX);
            let mut ovf_msg =
                Vec::with_capacity(DOMAIN_DISCRETIONARY_OVERFLOW.len() + 116 + sealed_len);
            ovf_msg.extend_from_slice(DOMAIN_DISCRETIONARY_OVERFLOW);
            ovf_msg.extend_from_slice(&self.custodian_pk);
            ovf_msg.extend_from_slice(&issuer);
            ovf_msg.extend_from_slice(&fingerprint);
            ovf_msg.extend_from_slice(&next_disc_seq.to_le_bytes());
            ovf_msg.extend_from_slice(&now_secs.to_le_bytes());
            ovf_msg.extend_from_slice(&sealed_len_u32.to_le_bytes());
            ovf_msg.extend_from_slice(&raw_bytes[..sealed_len]);
            let rec = ledger.append_contingency(now_secs, now_secs, &ovf_msg)?;
            self.uninspected_discretionary_ledger_seqs
                .push_back((rec.seq, issuer, fingerprint));
            self.discretionary_overflow_seq = next_disc_seq;
            self.discretionary_overflow_last_sec =
                self.discretionary_overflow_last_sec.max(now_secs);
            self.discretionary_overflow_events =
                self.discretionary_overflow_events.saturating_add(1);
            self.discretionary_overflow_throttle = true;
            self.discretionary_overflow_fingerprints.insert(fingerprint);
            self.discretionary_overflow_by_issuer
                .insert(issuer, overflow_for_issuer.saturating_add(1));
            return Ok(NoveltyAdmission::OverflowQuarantine);
        }
        let admit_seq = self.append_admit_record(
            2,
            &issuer,
            &fingerprint,
            now_secs,
            payload.as_ref(),
            issuer_sig,
            ledger,
        )?;
        self.active_pending_fingerprints.insert(fingerprint);
        self.pending_by_issuer
            .insert(issuer, pending_for_issuer.saturating_add(1));
        self.pending
            .push_back((admit_seq, issuer, fingerprint, payload));
        Ok(NoveltyAdmission::AdmittedOffConsole)
    }
    /// Routes a signature-authenticated attested hardware or watchdog uncalibrated-clock escalation
    /// into its own isolated `clock_alerts` queue ahead of worker intake with Ed25519 verification,
    /// content-bound `BLAKE3` deduplication, per-watchdog active cap (`max_per_watchdog_clock`),
    /// and per-watchdog token bucket rate limits; if `clock_alerts` saturates, seals the overflowing
    /// alert (up to 4096 bytes) onto `CONTINGENCY_TAPE` and latches `AlgedonicHaltLatch` (`Regime III-B`)
    /// fail-closed.
    #[allow(clippy::too_many_arguments)]
    pub fn submit_watchdog_clock_alert(
        &mut self,
        watchdog_id: [u8; 32],
        payload: T,
        now_secs: u64,
        watchdog_sig: &[u8; 64],
        ledger: &CustodyLedger,
        halt_latch: &mut AlgedonicHaltLatch,
        metrics: &LockFreeMetrics,
    ) -> Result<NoveltyAdmission, HostError> {
        self.require_hydrated()?;
        if payload.as_ref().len() > MAX_SEALED_OVERFLOW_PAYLOAD_BYTES {
            return Err(HostError::InvalidConfiguration(
                "NoveltyIntakeGate payload exceeds 4096-byte custody limit",
            ));
        }
        if halt_latch.custodian_pk() != self.custodian_pk {
            return Err(HostError::LeaseViolation(
                "NoveltyIntakeGate halt_latch custodian_pk mismatch",
            ));
        }
        if let Some(ref allowed) = self.allowed_watchdogs {
            if !allowed.contains(&watchdog_id) {
                return Ok(NoveltyAdmission::RateLimited);
            }
        }
        let wd_vk =
            VerifyingKey::from_bytes(&watchdog_id).map_err(|_| HostError::MalformedSignature)?;
        let sig_msg = Self::watchdog_clock_signing_payload(
            &self.custodian_pk,
            &watchdog_id,
            now_secs,
            payload.as_ref(),
        );
        wd_vk
            .verify_strict(&sig_msg, &Signature::from_bytes(watchdog_sig))
            .map_err(|_| HostError::MalformedSignature)?;
        if let Some(&prev) = self.watchdog_last_sec.get(&watchdog_id) {
            if now_secs < prev {
                return Err(HostError::InvalidConfiguration(
                    "non-monotonic now_secs on NoveltyIntakeGate watchdog intake",
                ));
            }
        }
        self.watchdog_last_sec.insert(watchdog_id, now_secs);
        let fingerprint = *blake3::hash(payload.as_ref()).as_bytes();
        if self.active_clock_fingerprints.contains(&fingerprint)
            || self.watchdog_overflow_fingerprints.contains(&fingerprint)
        {
            return Ok(NoveltyAdmission::DuplicateSuppressed);
        }
        let wd_count = self.allowed_watchdogs.as_ref().map_or(0, BTreeSet::len);
        let effective_clock_cap = if wd_count <= 1 {
            self.max_clock_alerts.min(self.max_per_watchdog_clock)
        } else {
            self.max_clock_alerts.min(
                wd_count
                    .saturating_sub(1)
                    .saturating_mul(self.max_per_watchdog_clock),
            )
        };
        let queued_for_wd = self.clock_by_watchdog.get(&watchdog_id).copied().unwrap_or(0);
        let total_clock_alerts = self
            .clock_alerts
            .len()
            .saturating_add(self.rehydrated_clock_alerts.len());
        if (wd_count <= 1 && queued_for_wd >= self.max_per_watchdog_clock)
            || (queued_for_wd < self.max_per_watchdog_clock
                && total_clock_alerts >= effective_clock_cap)
        {
            if !halt_latch.is_latched() || self.watchdog_bucket.try_consume(watchdog_id, 8, now_secs)
            {
                let raw_bytes = payload.as_ref();
                let sealed_len = raw_bytes.len().min(MAX_SEALED_OVERFLOW_PAYLOAD_BYTES);
                let sealed_len_u32 = u32::try_from(sealed_len).unwrap_or(u32::MAX);
                let mut ovf_msg =
                    Vec::with_capacity(DOMAIN_WATCHDOG_OVERFLOW.len() + 108 + sealed_len);
                ovf_msg.extend_from_slice(DOMAIN_WATCHDOG_OVERFLOW);
                ovf_msg.extend_from_slice(&self.custodian_pk);
                ovf_msg.extend_from_slice(&watchdog_id);
                ovf_msg.extend_from_slice(&fingerprint);
                ovf_msg.extend_from_slice(&now_secs.to_le_bytes());
                ovf_msg.extend_from_slice(&sealed_len_u32.to_le_bytes());
                ovf_msg.extend_from_slice(&raw_bytes[..sealed_len]);
                ledger.append_contingency(now_secs, now_secs, &ovf_msg)?;
                halt_latch.latch_governance_halt_persisted(now_secs, ledger, metrics)?;
                self.watchdog_overflow_events = self.watchdog_overflow_events.saturating_add(1);
                self.watchdog_overflow_fingerprints.insert(fingerprint);
                return Ok(NoveltyAdmission::OverflowQuarantine);
            }
            return Ok(NoveltyAdmission::RateLimited);
        }
        if queued_for_wd >= self.max_per_watchdog_clock {
            return Ok(NoveltyAdmission::RateLimited);
        }
        if !self.watchdog_bucket.try_consume(watchdog_id, 8, now_secs) {
            return Ok(NoveltyAdmission::RateLimited);
        }
        let admit_seq = self.append_admit_record(
            0,
            &watchdog_id,
            &fingerprint,
            now_secs,
            payload.as_ref(),
            watchdog_sig,
            ledger,
        )?;
        self.active_clock_fingerprints.insert(fingerprint);
        self.clock_by_watchdog
            .insert(watchdog_id, queued_for_wd.saturating_add(1));
        self.clock_alerts
            .push_back((admit_seq, watchdog_id, fingerprint, payload));
        Ok(NoveltyAdmission::ImmediateImminenceRelay)
    }

    /// Routes a signature-authenticated worker-flagged imminent `Omega_unspec` claim computing its
    /// content-bound `BLAKE3` fingerprint directly from `payload.as_ref()`, tracking
    /// distinct-credential corroboration counts across deduplicated duplicates, checking per-issuer
    /// immediate plus overflow caps and debiting `imminent_bucket` BEFORE overflow handling, sealing
    /// overflowing payloads (up to 4096 bytes) onto `CONTINGENCY_TAPE`, and latching persisted
    /// `Regime III-A` `overflow_s3_star_escalation` (without letting compromised worker keys
    /// unilaterally trigger unit-wide physical `III-B` lockout) if both `immediate_relay` and
    /// bounded `overflow_spill` saturate.
    pub fn submit_worker_imminent(
        &mut self,
        issuer: [u8; 32],
        payload: T,
        now_secs: u64,
        issuer_sig: &[u8; 64],
        ledger: &CustodyLedger,
    ) -> Result<NoveltyAdmission, HostError> {
        self.require_hydrated()?;
        if payload.as_ref().len() > MAX_SEALED_OVERFLOW_PAYLOAD_BYTES {
            return Err(HostError::InvalidConfiguration(
                "NoveltyIntakeGate payload exceeds 4096-byte custody limit",
            ));
        }
        if !self.imminent_bucket.is_attested(&issuer) {
            return Ok(NoveltyAdmission::RateLimited);
        }
        if self.quarantined_issuers.contains(&issuer) {
            return Ok(NoveltyAdmission::CredentialQuarantined);
        }
        let issuer_vk = VerifyingKey::from_bytes(&issuer).map_err(|_| HostError::MalformedSignature)?;
        let sig_msg = Self::worker_imminent_signing_payload(
            &self.custodian_pk,
            &issuer,
            now_secs,
            payload.as_ref(),
        );
        issuer_vk
            .verify_strict(&sig_msg, &Signature::from_bytes(issuer_sig))
            .map_err(|_| HostError::MalformedSignature)?;
        if let Some(&prev) = self.issuer_last_sec.get(&issuer) {
            if now_secs < prev {
                return Err(HostError::InvalidConfiguration(
                    "non-monotonic now_secs on NoveltyIntakeGate worker imminent intake",
                ));
            }
        }
        self.issuer_last_sec.insert(issuer, now_secs);
        let fingerprint = *blake3::hash(payload.as_ref()).as_bytes();
        if self.active_imminent_fingerprints.contains(&fingerprint)
            || self.overflow_fingerprints.contains(&fingerprint)
        {
            self.imminent_corroborators
                .entry(fingerprint)
                .or_default()
                .insert(issuer);
            return Ok(NoveltyAdmission::DuplicateSuppressed);
        }
        let count_for_issuer = self.immediate_by_issuer.get(&issuer).copied().unwrap_or(0);
        let overflow_for_issuer = self.overflow_by_issuer.get(&issuer).copied().unwrap_or(0);
        if overflow_for_issuer >= self.max_per_issuer_immediate {
            self.record_quarantine(issuer, now_secs, ledger)?;
            return Ok(NoveltyAdmission::CredentialQuarantined);
        }
        let already_tracked = self.imminent_bucket.contains(&issuer);
        if !self.imminent_bucket.try_consume(issuer, 8, now_secs) {
            if already_tracked {
                self.record_quarantine(issuer, now_secs, ledger)?;
                return Ok(NoveltyAdmission::CredentialQuarantined);
            }
            return Ok(NoveltyAdmission::RateLimited);
        }
        if count_for_issuer >= self.max_per_issuer_immediate
            || self
                .immediate_relay
                .len()
                .saturating_add(self.rehydrated_immediate.len())
                >= self.max_immediate
        {
            let next_ovf_seq = self.overflow_escalation_seq.saturating_add(1);
            let raw_bytes = payload.as_ref();
            let sealed_len = raw_bytes.len().min(MAX_SEALED_OVERFLOW_PAYLOAD_BYTES);
            let sealed_len_u32 = u32::try_from(sealed_len).unwrap_or(u32::MAX);
            let mut ovf_msg = Vec::with_capacity(DOMAIN_IMMINENT_OVERFLOW.len() + 116 + sealed_len);
            ovf_msg.extend_from_slice(DOMAIN_IMMINENT_OVERFLOW);
            ovf_msg.extend_from_slice(&self.custodian_pk);
            ovf_msg.extend_from_slice(&issuer);
            ovf_msg.extend_from_slice(&fingerprint);
            ovf_msg.extend_from_slice(&next_ovf_seq.to_le_bytes());
            ovf_msg.extend_from_slice(&now_secs.to_le_bytes());
            ovf_msg.extend_from_slice(&sealed_len_u32.to_le_bytes());
            ovf_msg.extend_from_slice(&raw_bytes[..sealed_len]);
            let rec = ledger.append_contingency(now_secs, now_secs, &ovf_msg)?;

            let spill_full = self.overflow_spill.len() >= self.max_overflow_spill;

            self.overflow_escalation_seq = next_ovf_seq;
            self.overflow_last_sec = self.overflow_last_sec.max(now_secs);
            self.imminent_overflow_events = self.imminent_overflow_events.saturating_add(1);
            self.overflow_s3_star_escalation = true;
            self.overflow_fingerprints.insert(fingerprint);
            self.overflow_by_issuer
                .insert(issuer, overflow_for_issuer.saturating_add(1));
            self.imminent_corroborators
                .entry(fingerprint)
                .or_default()
                .insert(issuer);
            if spill_full {
                self.uninspected_imminent_ledger_seqs
                    .push_back((rec.seq, issuer, fingerprint));
            } else {
                self.overflow_spill
                    .push_back((rec.seq, issuer, fingerprint, payload));
            }
            return Ok(NoveltyAdmission::OverflowQuarantine);
        }
        let admit_seq = self.append_admit_record(
            1,
            &issuer,
            &fingerprint,
            now_secs,
            payload.as_ref(),
            issuer_sig,
            ledger,
        )?;
        self.active_imminent_fingerprints.insert(fingerprint);
        self.imminent_corroborators
            .entry(fingerprint)
            .or_default()
            .insert(issuer);
        self.immediate_by_issuer
            .insert(issuer, count_for_issuer.saturating_add(1));
        self.immediate_relay
            .push_back((admit_seq, issuer, fingerprint, payload));
        Ok(NoveltyAdmission::ImmediateImminenceRelay)
    }
}

/// Two-track algedonic dispatcher pairing [`IssuerTokenBucket`] + per-issuer isolated
/// [`FixedECusum`] / [`FixedMixtureEProcess`] detectors (auto-resetting on trigger), per-issuer
/// monotonic clock/queue caps, and calibrated `C_human` for discretionary alerts with direct
/// non-preemptible bypass for [`BundlePriority::PhysicalSentinel`].
pub struct AlgedonicDispatcher<T> {
    bucket: IssuerTokenBucket,
    ecusum_template: FixedECusum,
    ecusums: BTreeMap<[u8; 32], FixedECusum>,
    mixture_template: Option<FixedMixtureEProcess>,
    mixtures: BTreeMap<[u8; 32], FixedMixtureEProcess>,
    calibrated_bits_per_sec: u32,
    max_per_issuer_queued: usize,
    max_per_watchdog_sentinels: usize,
    queue_capacity: usize,
    queue_shed_threshold: usize,
    queue_sentinel_reserve: usize,
    queue: StoreCarryQueue<(Option<[u8; 32]>, T)>,
    queue_meta: VecDeque<(BundlePriority, Option<[u8; 32]>, u64)>,
    sentinel_last_sec: Option<u64>,
    trusted_clock_sec: u64,
    max_future_skew_secs: u64,
    issuer_last_sec: BTreeMap<[u8; 32], u64>,
    allowed_watchdogs: BTreeSet<[u8; 32]>,
    cue_counts_by_sec: BTreeMap<u64, u32>,
    cue_evicted_before_sec: u64,
    latest_cue_sec: u64,
    seen_auth_digests: BTreeSet<[u8; 32]>,
    seen_auth_order: VecDeque<[u8; 32]>,
}

impl<T> AlgedonicDispatcher<T> {
    /// Constructs a fail-closed dispatcher with an empty attested issuer registry and empty
    /// attested watchdog registry (`PhysicalSentinel` and discretionary intake require explicit
    /// `.with_attested_registry(...)` / `.with_watchdog_registry(...)`), reserving
    /// `sentinel_reserve` slots exclusively for physical sentinels (`TTS <= TTR_eff`),
    /// defaulting `C_human = 10 bits/s`, per-issuer discretionary queue cap
    /// `max(1, (capacity - sentinel_reserve) / 2)`, and per-watchdog sentinel cap `max(1, sentinel_reserve)`.
    pub fn new(
        capacity: usize,
        shed_threshold: usize,
        sentinel_reserve: usize,
        burst_cap_bits: u64,
        refill_bits_per_sec: u64,
        ecusum_threshold_millionths: i64,
    ) -> Result<Self, HostError> {
        let non_sentinel = capacity.saturating_sub(sentinel_reserve);
        let default_per_issuer = (non_sentinel / 2).max(1);
        let default_per_watchdog = sentinel_reserve.max(1);
        Ok(Self {
            bucket: IssuerTokenBucket::new(burst_cap_bits, refill_bits_per_sec)?
                .with_attested_registry(BTreeSet::new()),
            ecusum_template: FixedECusum::new(ecusum_threshold_millionths)?,
            ecusums: BTreeMap::new(),
            mixture_template: None,
            mixtures: BTreeMap::new(),
            calibrated_bits_per_sec: 10,
            max_per_issuer_queued: default_per_issuer,
            max_per_watchdog_sentinels: default_per_watchdog,
            queue_capacity: capacity,
            queue_shed_threshold: shed_threshold,
            queue_sentinel_reserve: sentinel_reserve,
            queue: StoreCarryQueue::new_with_reserve(capacity, shed_threshold, sentinel_reserve)?,
            queue_meta: VecDeque::with_capacity(capacity),
            sentinel_last_sec: None,
            trusted_clock_sec: 0,
            max_future_skew_secs: DEFAULT_MAX_FUTURE_SKEW_SECS,
            issuer_last_sec: BTreeMap::new(),
            allowed_watchdogs: BTreeSet::new(),
            cue_counts_by_sec: BTreeMap::new(),
            cue_evicted_before_sec: 0,
            latest_cue_sec: 0,
            seen_auth_digests: BTreeSet::new(),
            seen_auth_order: VecDeque::new(),
        })
    }

    /// Test-only helper allowing unpinned open-bucket slot-eviction stress tests under tiny `max_issuers`.
    #[cfg(test)]
    fn with_open_issuers_for_test(mut self) -> Self {
        self.bucket.allowed_issuers = None;
        self
    }

    /// Configures `max_issuers` cardinality bound across bucket and per-issuer sequential detectors.
    pub fn with_max_issuers(mut self, max_issuers: usize) -> Result<Self, HostError> {
        self.bucket = self.bucket.with_max_issuers(max_issuers)?;
        Ok(self)
    }

    /// Restricts discretionary intake strictly to an attested issuer registry.
    #[must_use]
    pub fn with_attested_registry(mut self, issuers: BTreeSet<[u8; 32]>) -> Self {
        self.bucket = self.bucket.with_attested_registry(issuers);
        self
    }

    /// Restricts [`BundlePriority::PhysicalSentinel`] intake strictly to an attested watchdog registry.
    #[must_use]
    pub fn with_watchdog_registry(mut self, watchdogs: BTreeSet<[u8; 32]>) -> Self {
        self.allowed_watchdogs = watchdogs;
        self
    }

    /// Configures the maximum number of live queued discretionary bundles attributable to any
    /// single issuer (`>= 1`).
    pub fn with_max_per_issuer_queued(
        mut self,
        max_per_issuer_queued: usize,
    ) -> Result<Self, HostError> {
        if max_per_issuer_queued == 0 {
            return Err(HostError::InvalidConfiguration(
                "AlgedonicDispatcher requires max_per_issuer_queued >= 1",
            ));
        }
        self.max_per_issuer_queued = max_per_issuer_queued;
        Ok(self)
    }

    /// Configures the maximum number of live queued `PhysicalSentinel` bundles attributable to any
    /// single attested watchdog (`>= 1`).
    pub fn with_max_per_watchdog_sentinels(
        mut self,
        max_per_watchdog_sentinels: usize,
    ) -> Result<Self, HostError> {
        if max_per_watchdog_sentinels == 0 {
            return Err(HostError::InvalidConfiguration(
                "AlgedonicDispatcher requires max_per_watchdog_sentinels >= 1",
            ));
        }
        self.max_per_watchdog_sentinels = max_per_watchdog_sentinels;
        Ok(self)
    }

    /// Returns current sequential `e`-CUSUM statistic for `issuer` (`SCALE` if uninitialized/reset).
    #[must_use]
    pub fn ecusum_statistic(&self, issuer: &[u8; 32]) -> i64 {
        self.ecusums.get(issuer).map_or(SCALE, FixedECusum::statistic)
    }

    /// Configured maximum allowed future clock skew (`seconds`, capped at `2048`) relative to
    /// `trusted_clock_sec` (`default = 60`).
    #[must_use]
    pub const fn max_future_skew_secs(&self) -> u64 {
        self.max_future_skew_secs
    }

    /// Configures maximum allowed future clock skew above `trusted_clock_sec` (`<= 2048` seconds).
    pub fn with_max_future_skew_secs(
        mut self,
        max_future_skew_secs: u64,
    ) -> Result<Self, HostError> {
        if max_future_skew_secs > MAX_CONFIGURABLE_FUTURE_SKEW_SECS {
            return Err(HostError::InvalidConfiguration(
                "AlgedonicDispatcher requires max_future_skew_secs <= 2048",
            ));
        }
        self.max_future_skew_secs = max_future_skew_secs;
        Ok(self)
    }

    /// Seeds the initial monotonic trusted clock floor (without purging queue items) for
    /// deployments or tests anchored at non-zero UNIX wall-clock epochs.
    #[must_use]
    pub fn with_initial_trusted_clock(mut self, start_secs: u64) -> Self {
        self.trusted_clock_sec = self.trusted_clock_sec.max(start_secs);
        self
    }

    fn prune_future_cues(&mut self, trusted_ts: u64) {
        let max_allowed = trusted_ts.saturating_add(self.max_future_skew_secs);
        self.cue_counts_by_sec.retain(|&k, _| k <= max_allowed);
    }

    fn cues_if_emitted(&self, now_secs: u64) -> u32 {
        if now_secs < self.cue_evicted_before_sec {
            return u32::MAX;
        }
        if let Some(&count) = self.cue_counts_by_sec.get(&now_secs) {
            return count.saturating_add(1);
        }
        if self.cue_counts_by_sec.len() >= MAX_TRACKED_CUE_SECS
            && !self
                .cue_counts_by_sec
                .keys()
                .next()
                .is_some_and(|&k| k < now_secs)
        {
            return u32::MAX;
        }
        1
    }

    fn record_human_cue(&mut self, now_secs: u64) {
        self.latest_cue_sec = self.latest_cue_sec.max(now_secs);
        if let Some(count) = self.cue_counts_by_sec.get_mut(&now_secs) {
            *count = count.saturating_add(1);
            return;
        }
        if self.cue_counts_by_sec.len() >= MAX_TRACKED_CUE_SECS {
            if let Some(&k_min) = self.cue_counts_by_sec.keys().next() {
                if k_min < now_secs {
                    self.cue_counts_by_sec.remove(&k_min);
                    self.cue_evicted_before_sec =
                        self.cue_evicted_before_sec.max(k_min.saturating_add(1));
                } else {
                    return;
                }
            }
        }
        self.cue_counts_by_sec.insert(now_secs, 1);
    }

    fn meta_purge_expired(&mut self, now_secs: u64) {
        self.queue_meta.retain(|&(_, _, exp)| exp >= now_secs);
    }

    fn queued_for_issuer(&self, issuer: &[u8; 32]) -> usize {
        self.queue_meta
            .iter()
            .filter(|&&(p, iss, _)| p == BundlePriority::DiscretionaryUrgent && iss == Some(*issuer))
            .count()
    }

    fn meta_enqueue(
        &mut self,
        priority: BundlePriority,
        issuer: Option<[u8; 32]>,
        expiry_epoch: u64,
        purge_ts: u64,
    ) {
        self.meta_purge_expired(purge_ts);
        let non_sentinel_cap = self.queue_capacity - self.queue_sentinel_reserve;
        let non_sentinel_count = self
            .queue_meta
            .iter()
            .filter(|&&(p, _, _)| p != BundlePriority::PhysicalSentinel)
            .count();
        match priority {
            BundlePriority::Routine => {}
            BundlePriority::DiscretionaryUrgent => {
                if non_sentinel_count >= non_sentinel_cap || self.queue_meta.len() >= self.queue_capacity
                {
                    if let Some(idx) = self
                        .queue_meta
                        .iter()
                        .position(|&(p, _, _)| p == BundlePriority::Routine)
                    {
                        let _ = self.queue_meta.remove(idx);
                    }
                }
            }
            BundlePriority::PhysicalSentinel => {
                if self.queue_meta.len() >= self.queue_capacity {
                    if let Some(idx) = self
                        .queue_meta
                        .iter()
                        .position(|&(p, _, _)| p == BundlePriority::Routine)
                        .or_else(|| {
                            self.queue_meta
                                .iter()
                                .position(|&(p, _, _)| p == BundlePriority::DiscretionaryUrgent)
                        })
                    {
                        let _ = self.queue_meta.remove(idx);
                    }
                }
            }
        }
        self.queue_meta.push_back((priority, issuer, expiry_epoch));
        debug_assert_eq!(self.queue_meta.len(), self.queue.len());
    }

    /// Configures a task-calibrated deliberate human review capacity `C_human` (`bits/s > 0`).
    pub fn with_calibrated_ceiling(
        mut self,
        calibrated_bits_per_sec: u32,
    ) -> Result<Self, HostError> {
        if calibrated_bits_per_sec == 0 {
            return Err(HostError::InvalidConfiguration(
                "calibrated_bits_per_sec must be positive",
            ));
        }
        self.calibrated_bits_per_sec = calibrated_bits_per_sec;
        Ok(self)
    }

    /// Configures an anytime-valid Track-2 [`FixedMixtureEProcess`] template cloned per issuer.
    #[must_use]
    pub fn with_mixture_eprocess(mut self, mixture: FixedMixtureEProcess) -> Self {
        self.mixture_template = Some(mixture);
        self.mixtures.clear();
        self
    }

    fn is_issuer_active(
        ecusums: &BTreeMap<[u8; 32], FixedECusum>,
        mixtures: &BTreeMap<[u8; 32], FixedMixtureEProcess>,
        issuer: &[u8; 32],
    ) -> bool {
        ecusums.get(issuer).is_some_and(|d| d.statistic() > SCALE)
            || mixtures
                .get(issuer)
                .is_some_and(FixedMixtureEProcess::has_active_history)
    }

    fn prune_evicted_detectors(&mut self) {
        let tracked = &self.bucket.buckets;
        self.ecusums.retain(|k, _| tracked.contains_key(k));
        self.mixtures.retain(|k, _| tracked.contains_key(k));
        // Retain `issuer_last_sec` permanently so monotonic per-issuer clocks survive bucket eviction.
    }

    /// Configured deliberate human review capacity `C_human` (`bits/s`).
    #[must_use]
    pub const fn calibrated_bits_per_sec(&self) -> u32 {
        self.calibrated_bits_per_sec
    }

    /// Current monotonic trusted clock floor used for deterministic expiry reclamation.
    #[must_use]
    pub const fn trusted_clock_sec(&self) -> u64 {
        self.trusted_clock_sec
    }

    /// Advances the monotonic trusted host clock and purges expired discretionary/routine
    /// entries even when no [`BundlePriority::PhysicalSentinel`] traffic or `pop_ready` call
    /// occurs, returning the count of reclaimed queue items.
    pub fn advance_trusted_clock(&mut self, now_secs: u64) -> usize {
        let ts = self
            .trusted_clock_sec
            .max(now_secs)
            .max(self.sentinel_last_sec.unwrap_or(0));
        self.trusted_clock_sec = ts;
        self.prune_future_cues(ts);
        let purged = self.queue.purge_expired(ts);
        self.meta_purge_expired(ts);
        debug_assert_eq!(self.queue_meta.len(), self.queue.len());
        purged
    }

    /// Submits a signal along the bifurcated two-track intake with transactional rollback on any
    /// error (`Err` leaves buckets, detectors, clocks, and `queue_meta` unchanged) and returns an
    /// explicit [`DtnSubmissionOutcome`] (`F2`):
    /// - [`BundlePriority::PhysicalSentinel`] bypasses bucket, issuer clocks, and `e`-CUSUM
    ///   directly into the non-preemptible reserve and cues immediately.
    /// - [`BundlePriority::DiscretionaryUrgent`] enforces per-issuer monotonic `now_secs`, non-expired
    ///   `expiry_epoch >= now_secs`, [`IssuerTokenBucket`], [`FixedECusum`], and `max_per_issuer_queued`
    ///   without polluting sentinel expiry pruning or other issuers' clocks.
    /// - [`BundlePriority::Routine`] enters below `shed_threshold` (`expiry_epoch >= now_secs`)
    ///   without operator cueing or mutating sentinel/other-issuer clocks.
    fn submit_detailed(
        &mut self,
        issuer: [u8; 32],
        priority: BundlePriority,
        e_t_millionths: i64,
        payload: T,
        expiry_epoch: u64,
        now_secs: u64,
    ) -> Result<DtnSubmissionOutcome, HostError> {
        match priority {
            BundlePriority::PhysicalSentinel => {
                let clock_floor = self.sentinel_last_sec.unwrap_or(0).max(self.trusted_clock_sec);
                if now_secs > clock_floor.saturating_add(self.max_future_skew_secs) {
                    return Err(HostError::InvalidConfiguration(
                        "PhysicalSentinel now_secs exceeds trusted_clock_sec future skew bound",
                    ));
                }
                let effective_sec = now_secs.max(clock_floor);
                let prev_queue_meta = self.queue_meta.clone();
                self.meta_purge_expired(effective_sec);
                let live_for_wd = self
                    .queue_meta
                    .iter()
                    .filter(|&&(p, owner, exp)| {
                        matches!(p, BundlePriority::PhysicalSentinel)
                            && owner == Some(issuer)
                            && exp >= effective_sec
                    })
                    .count();
                if live_for_wd >= self.max_per_watchdog_sentinels {
                    self.queue_meta = prev_queue_meta;
                    return Err(HostError::LeaseViolation(
                        "per-watchdog PhysicalSentinel queue cap reached",
                    ));
                }
                if let Err(err) = self.queue.enqueue_priority(
                    PriorityBundle {
                        payload: (Some(issuer), payload),
                        expiry_epoch,
                        priority,
                    },
                    effective_sec,
                ) {
                    self.queue_meta = prev_queue_meta;
                    return Err(err.into());
                }
                self.sentinel_last_sec = Some(effective_sec);
                self.trusted_clock_sec = effective_sec;
                self.prune_future_cues(effective_sec);
                self.meta_enqueue(
                    BundlePriority::PhysicalSentinel,
                    Some(issuer),
                    expiry_epoch,
                    effective_sec,
                );
                self.record_human_cue(effective_sec);
                Ok(DtnSubmissionOutcome {
                    cued: true,
                    enqueued: true,
                    detector_mutated: false,
                    state_mutated: true,
                })
            }
            BundlePriority::DiscretionaryUrgent => {
                if let Some(&prev) = self.issuer_last_sec.get(&issuer) {
                    if now_secs < prev {
                        return Err(HostError::InvalidConfiguration(
                            "non-monotonic now_secs on algedonic dispatcher",
                        ));
                    }
                }
                let clock_floor = self.sentinel_last_sec.unwrap_or(0).max(self.trusted_clock_sec);
                if now_secs > clock_floor.saturating_add(self.max_future_skew_secs) {
                    return Err(HostError::InvalidConfiguration(
                        "now_secs exceeds trusted_clock_sec future skew bound",
                    ));
                }
                let effective_floor = now_secs.max(clock_floor);
                if expiry_epoch < effective_floor {
                    return Err(HostError::Crdt(CrdtError::InvalidDomain(
                        "bundle already expired",
                    )));
                }
                let prev_bucket = self.bucket.clone();
                let prev_last_sec = self.issuer_last_sec.clone();
                let prev_ecusums = self.ecusums.clone();
                let prev_mixtures = self.mixtures.clone();
                let prev_queue_meta = self.queue_meta.clone();

                let ecusums_ref = &self.ecusums;
                let mixtures_ref = &self.mixtures;
                if !self.bucket.try_consume_preserving_active(
                    issuer,
                    8,
                    now_secs,
                    |k| Self::is_issuer_active(ecusums_ref, mixtures_ref, k),
                ) {
                    return Ok(DtnSubmissionOutcome {
                        cued: false,
                        enqueued: false,
                        detector_mutated: false,
                        state_mutated: false,
                    });
                }
                self.issuer_last_sec.insert(issuer, now_secs);
                self.prune_evicted_detectors();
                let template = self.ecusum_template;
                let triggered = {
                    let det = self.ecusums.entry(issuer).or_insert(template);
                    match det.update(e_t_millionths) {
                        Ok(t) => t,
                        Err(err) => {
                            self.bucket = prev_bucket;
                            self.issuer_last_sec = prev_last_sec;
                            self.ecusums = prev_ecusums;
                            self.mixtures = prev_mixtures;
                            self.queue_meta = prev_queue_meta;
                            return Err(err);
                        }
                    }
                };
                if !triggered {
                    return Ok(DtnSubmissionOutcome {
                        cued: false,
                        enqueued: false,
                        detector_mutated: true,
                        state_mutated: true,
                    });
                }
                let safe_purge_ts = self.sentinel_last_sec.unwrap_or(0).max(self.trusted_clock_sec);
                self.meta_purge_expired(safe_purge_ts);
                if self.queued_for_issuer(&issuer) >= self.max_per_issuer_queued {
                    self.bucket = prev_bucket;
                    self.issuer_last_sec = prev_last_sec;
                    self.ecusums = prev_ecusums;
                    self.mixtures = prev_mixtures;
                    self.queue_meta = prev_queue_meta;
                    return Err(HostError::LeaseViolation(
                        "per-issuer discretionary queue cap reached",
                    ));
                }
                if let Err(err) = self.queue.enqueue_priority(
                    PriorityBundle {
                        payload: (Some(issuer), payload),
                        expiry_epoch,
                        priority,
                    },
                    safe_purge_ts,
                ) {
                    self.bucket = prev_bucket;
                    self.issuer_last_sec = prev_last_sec;
                    self.ecusums = prev_ecusums;
                    self.mixtures = prev_mixtures;
                    self.queue_meta = prev_queue_meta;
                    return Err(err.into());
                }
                self.meta_enqueue(priority, Some(issuer), expiry_epoch, safe_purge_ts);
                if let Some(det) = self.ecusums.get_mut(&issuer) {
                    det.reset();
                }
                let next_cues = self.cues_if_emitted(now_secs);
                let cued = if Level1Cue::within_calibrated_ceiling(next_cues, self.calibrated_bits_per_sec) {
                    self.record_human_cue(now_secs);
                    true
                } else {
                    false
                };
                Ok(DtnSubmissionOutcome {
                    cued,
                    enqueued: true,
                    detector_mutated: true,
                    state_mutated: true,
                })
            }
            BundlePriority::Routine => {
                if let Some(&prev) = self.issuer_last_sec.get(&issuer) {
                    if now_secs < prev {
                        return Err(HostError::InvalidConfiguration(
                            "non-monotonic now_secs on routine intake",
                        ));
                    }
                }
                let clock_floor = self.sentinel_last_sec.unwrap_or(0).max(self.trusted_clock_sec);
                if now_secs > clock_floor.saturating_add(self.max_future_skew_secs) {
                    return Err(HostError::InvalidConfiguration(
                        "now_secs exceeds trusted_clock_sec future skew bound",
                    ));
                }
                let effective_floor = now_secs.max(clock_floor);
                if expiry_epoch < effective_floor {
                    return Err(HostError::Crdt(CrdtError::InvalidDomain(
                        "bundle already expired",
                    )));
                }
                let prev_bucket = self.bucket.clone();
                let prev_last_sec = self.issuer_last_sec.clone();
                let prev_ecusums = self.ecusums.clone();
                let prev_mixtures = self.mixtures.clone();
                let prev_queue_meta = self.queue_meta.clone();

                let ecusums_ref = &self.ecusums;
                let mixtures_ref = &self.mixtures;
                if !self.bucket.try_consume_preserving_active(issuer, 8, now_secs, |k| {
                    Self::is_issuer_active(ecusums_ref, mixtures_ref, k)
                }) {
                    return Ok(DtnSubmissionOutcome {
                        cued: false,
                        enqueued: false,
                        detector_mutated: false,
                        state_mutated: false,
                    });
                }
                self.issuer_last_sec.insert(issuer, now_secs);
                self.prune_evicted_detectors();
                let safe_purge_ts = self.sentinel_last_sec.unwrap_or(0).max(self.trusted_clock_sec);
                self.meta_purge_expired(safe_purge_ts);
                if let Err(err) = self.queue.enqueue_priority(
                    PriorityBundle {
                        payload: (None, payload),
                        expiry_epoch,
                        priority,
                    },
                    safe_purge_ts,
                ) {
                    self.bucket = prev_bucket;
                    self.issuer_last_sec = prev_last_sec;
                    self.ecusums = prev_ecusums;
                    self.mixtures = prev_mixtures;
                    self.queue_meta = prev_queue_meta;
                    return Err(err.into());
                }
                self.meta_enqueue(BundlePriority::Routine, None, expiry_epoch, safe_purge_ts);
                Ok(DtnSubmissionOutcome {
                    cued: false,
                    enqueued: true,
                    detector_mutated: false,
                    state_mutated: true,
                })
            }
        }
    }

    /// Submits a Track-2 discretionary signal evaluated via [`FixedMixtureEProcess`] when
    /// configured (or [`FixedECusum`] over component `0` otherwise) with full transactional
    /// rollback on error, returning [`DtnSubmissionOutcome`] (`F2`).
    fn submit_mixture_detailed(
        &mut self,
        issuer: [u8; 32],
        e_components_millionths: &[i64],
        payload: T,
        expiry_epoch: u64,
        now_secs: u64,
    ) -> Result<DtnSubmissionOutcome, HostError> {
        if let Some(&prev) = self.issuer_last_sec.get(&issuer) {
            if now_secs < prev {
                return Err(HostError::InvalidConfiguration(
                    "non-monotonic now_secs on algedonic dispatcher",
                ));
            }
        }
        let clock_floor = self.sentinel_last_sec.unwrap_or(0).max(self.trusted_clock_sec);
        if now_secs > clock_floor.saturating_add(self.max_future_skew_secs) {
            return Err(HostError::InvalidConfiguration(
                "now_secs exceeds trusted_clock_sec future skew bound",
            ));
        }
        let effective_floor = now_secs.max(clock_floor);
        if expiry_epoch < effective_floor {
            return Err(HostError::Crdt(CrdtError::InvalidDomain(
                "bundle already expired",
            )));
        }
        let prev_bucket = self.bucket.clone();
        let prev_last_sec = self.issuer_last_sec.clone();
        let prev_ecusums = self.ecusums.clone();
        let prev_mixtures = self.mixtures.clone();
        let prev_queue_meta = self.queue_meta.clone();

        let ecusums_ref = &self.ecusums;
        let mixtures_ref = &self.mixtures;
        if !self.bucket.try_consume_preserving_active(issuer, 8, now_secs, |k| {
            Self::is_issuer_active(ecusums_ref, mixtures_ref, k)
        }) {
            return Ok(DtnSubmissionOutcome {
                cued: false,
                enqueued: false,
                detector_mutated: false,
                state_mutated: false,
            });
        }
        self.issuer_last_sec.insert(issuer, now_secs);
        self.prune_evicted_detectors();
        let update_res = if let Some(ref template) = self.mixture_template {
            let det = self
                .mixtures
                .entry(issuer)
                .or_insert_with(|| template.clone());
            det.update(e_components_millionths)
        } else if let Some(&e0) = e_components_millionths.first() {
            let template = self.ecusum_template;
            let det = self.ecusums.entry(issuer).or_insert(template);
            det.update(e0)
        } else {
            Err(HostError::InvalidConfiguration(
                "empty e-value vector for Track-2 corroboration",
            ))
        };
        let triggered = match update_res {
            Ok(t) => t,
            Err(err) => {
                self.bucket = prev_bucket;
                self.issuer_last_sec = prev_last_sec;
                self.ecusums = prev_ecusums;
                self.mixtures = prev_mixtures;
                self.queue_meta = prev_queue_meta;
                return Err(err);
            }
        };
        if !triggered {
            return Ok(DtnSubmissionOutcome {
                cued: false,
                enqueued: false,
                detector_mutated: true,
                state_mutated: true,
            });
        }
        let safe_purge_ts = self.sentinel_last_sec.unwrap_or(0).max(self.trusted_clock_sec);
        self.meta_purge_expired(safe_purge_ts);
        if self.queued_for_issuer(&issuer) >= self.max_per_issuer_queued {
            self.bucket = prev_bucket;
            self.issuer_last_sec = prev_last_sec;
            self.ecusums = prev_ecusums;
            self.mixtures = prev_mixtures;
            self.queue_meta = prev_queue_meta;
            return Err(HostError::LeaseViolation(
                "per-issuer discretionary queue cap reached",
            ));
        }
        if let Err(err) = self.queue.enqueue_priority(
            PriorityBundle {
                payload: (Some(issuer), payload),
                expiry_epoch,
                priority: BundlePriority::DiscretionaryUrgent,
            },
            safe_purge_ts,
        ) {
            self.bucket = prev_bucket;
            self.issuer_last_sec = prev_last_sec;
            self.ecusums = prev_ecusums;
            self.mixtures = prev_mixtures;
            self.queue_meta = prev_queue_meta;
            return Err(err.into());
        }
        self.meta_enqueue(
            BundlePriority::DiscretionaryUrgent,
            Some(issuer),
            expiry_epoch,
            safe_purge_ts,
        );
        if self.mixture_template.is_some() {
            if let Some(det) = self.mixtures.get_mut(&issuer) {
                det.reset();
            }
        } else if let Some(det) = self.ecusums.get_mut(&issuer) {
            det.reset();
        }
        let next_cues = self.cues_if_emitted(now_secs);
        let cued = if Level1Cue::within_calibrated_ceiling(next_cues, self.calibrated_bits_per_sec) {
            self.record_human_cue(now_secs);
            true
        } else {
            false
        };
        Ok(DtnSubmissionOutcome {
            cued,
            enqueued: true,
            detector_mutated: true,
            state_mutated: true,
        })
    }

    #[cfg(test)]
    fn submit(
        &mut self,
        issuer: [u8; 32],
        priority: BundlePriority,
        e_t_millionths: i64,
        payload: T,
        expiry_epoch: u64,
        now_secs: u64,
    ) -> Result<bool, HostError> {
        Ok(self
            .submit_detailed(
                issuer,
                priority,
                e_t_millionths,
                payload,
                expiry_epoch,
                now_secs,
            )?
            .cued)
    }

    #[cfg(test)]
    fn submit_mixture(
        &mut self,
        issuer: [u8; 32],
        e_components_millionths: &[i64],
        payload: T,
        expiry_epoch: u64,
        now_secs: u64,
    ) -> Result<bool, HostError> {
        Ok(self
            .submit_mixture_detailed(
                issuer,
                e_components_millionths,
                payload,
                expiry_epoch,
                now_secs,
            )?
            .cued)
    }
}

impl<T: AsRef<[u8]>> AlgedonicDispatcher<T> {
    /// Canonical domain-separated signing payload for [`Self::submit_authenticated`].
    #[must_use]
    pub fn submit_signing_payload(
        custodian_pk: &[u8; 32],
        issuer: &[u8; 32],
        priority: BundlePriority,
        e_t_millionths: i64,
        expiry_epoch: u64,
        now_secs: u64,
        payload_bytes: &[u8],
    ) -> Vec<u8> {
        let p_tag: u8 = match priority {
            BundlePriority::Routine => 0,
            BundlePriority::DiscretionaryUrgent => 1,
            BundlePriority::PhysicalSentinel => 2,
        };
        let fp = *blake3::hash(payload_bytes).as_bytes();
        let mut msg = Vec::with_capacity(DOMAIN_DTN_SUBMIT_V1.len() + 121);
        msg.extend_from_slice(DOMAIN_DTN_SUBMIT_V1);
        msg.extend_from_slice(custodian_pk);
        msg.extend_from_slice(issuer);
        msg.push(p_tag);
        msg.extend_from_slice(&e_t_millionths.to_le_bytes());
        msg.extend_from_slice(&expiry_epoch.to_le_bytes());
        msg.extend_from_slice(&now_secs.to_le_bytes());
        msg.extend_from_slice(&fp);
        msg
    }

    /// Canonical domain-separated signing payload for [`Self::submit_mixture_authenticated`].
    #[must_use]
    pub fn mixture_signing_payload(
        custodian_pk: &[u8; 32],
        issuer: &[u8; 32],
        e_components_millionths: &[i64],
        expiry_epoch: u64,
        now_secs: u64,
        payload_bytes: &[u8],
    ) -> Vec<u8> {
        let fp = *blake3::hash(payload_bytes).as_bytes();
        let comp_len = u64::try_from(e_components_millionths.len()).unwrap_or(u64::MAX);
        let mut msg = Vec::with_capacity(
            DOMAIN_DTN_MIXTURE_V1.len() + 120 + e_components_millionths.len() * 8,
        );
        msg.extend_from_slice(DOMAIN_DTN_MIXTURE_V1);
        msg.extend_from_slice(custodian_pk);
        msg.extend_from_slice(issuer);
        msg.extend_from_slice(&comp_len.to_le_bytes());
        for &e in e_components_millionths {
            msg.extend_from_slice(&e.to_le_bytes());
        }
        msg.extend_from_slice(&expiry_epoch.to_le_bytes());
        msg.extend_from_slice(&now_secs.to_le_bytes());
        msg.extend_from_slice(&fp);
        msg
    }

    fn record_seen_auth_digest(&mut self, digest: [u8; 32]) {
        if self.seen_auth_digests.contains(&digest) {
            return;
        }
        if self.seen_auth_order.len() >= MAX_SEEN_DTN_DIGESTS {
            if let Some(evicted) = self.seen_auth_order.pop_front() {
                self.seen_auth_digests.remove(&evicted);
            }
        }
        self.seen_auth_digests.insert(digest);
        self.seen_auth_order.push_back(digest);
    }

    /// Cryptographically verifies `issuer != custodian_pk`, attested watchdog/issuer registry
    /// membership, replay uniqueness, and Ed25519 `issuer_sig` BEFORE touching buckets,
    /// detectors, clocks, or queues, returning explicit [`DtnSubmissionOutcome`] (`F2`).
    #[allow(clippy::too_many_arguments)]
    pub fn submit_authenticated_detailed(
        &mut self,
        custodian_pk: &[u8; 32],
        issuer: [u8; 32],
        priority: BundlePriority,
        e_t_millionths: i64,
        payload: T,
        expiry_epoch: u64,
        now_secs: u64,
        issuer_sig: &[u8; 64],
    ) -> Result<DtnSubmissionOutcome, HostError> {
        if issuer == *custodian_pk {
            return Err(HostError::LeaseViolation(
                "custodian_pk cannot self-issue algedonic dispatcher bundles",
            ));
        }
        if matches!(priority, BundlePriority::PhysicalSentinel) {
            if !self.allowed_watchdogs.contains(&issuer) {
                return Err(HostError::LeaseViolation(
                    "unregistered watchdog issuer rejected for PhysicalSentinel",
                ));
            }
        } else if !self.bucket.is_attested(&issuer) {
            return Err(HostError::LeaseViolation(
                "unregistered issuer rejected by AlgedonicDispatcher",
            ));
        }
        let vk = VerifyingKey::from_bytes(&issuer).map_err(|_| HostError::MalformedSignature)?;
        let msg = Self::submit_signing_payload(
            custodian_pk,
            &issuer,
            priority,
            e_t_millionths,
            expiry_epoch,
            now_secs,
            payload.as_ref(),
        );
        vk.verify_strict(&msg, &Signature::from_bytes(issuer_sig))
            .map_err(|_| HostError::MalformedSignature)?;
        let req_digest = *blake3::hash(&msg).as_bytes();
        if self.seen_auth_digests.contains(&req_digest) {
            return Err(HostError::LeaseViolation(
                "duplicate replayed algedonic dispatcher bundle rejected",
            ));
        }
        let outcome =
            self.submit_detailed(issuer, priority, e_t_millionths, payload, expiry_epoch, now_secs)?;
        if outcome.state_mutated {
            self.record_seen_auth_digest(req_digest);
        }
        Ok(outcome)
    }

    /// Cryptographically verifies `issuer != custodian_pk`, attested watchdog/issuer registry
    /// membership, replay uniqueness, and Ed25519 `issuer_sig` BEFORE touching buckets,
    /// detectors, clocks, or queues, returning `true` when queued and cued within `C_human`.
    #[allow(clippy::too_many_arguments)]
    pub fn submit_authenticated(
        &mut self,
        custodian_pk: &[u8; 32],
        issuer: [u8; 32],
        priority: BundlePriority,
        e_t_millionths: i64,
        payload: T,
        expiry_epoch: u64,
        now_secs: u64,
        issuer_sig: &[u8; 64],
    ) -> Result<bool, HostError> {
        Ok(self
            .submit_authenticated_detailed(
                custodian_pk,
                issuer,
                priority,
                e_t_millionths,
                payload,
                expiry_epoch,
                now_secs,
                issuer_sig,
            )?
            .cued)
    }

    /// Cryptographically verifies `issuer != custodian_pk`, attested issuer registry membership,
    /// replay uniqueness, and Ed25519 `issuer_sig` BEFORE touching buckets, mixture detectors, or
    /// queues, returning explicit [`DtnSubmissionOutcome`] (`F2`).
    #[allow(clippy::too_many_arguments)]
    pub fn submit_mixture_authenticated_detailed(
        &mut self,
        custodian_pk: &[u8; 32],
        issuer: [u8; 32],
        e_components_millionths: &[i64],
        payload: T,
        expiry_epoch: u64,
        now_secs: u64,
        issuer_sig: &[u8; 64],
    ) -> Result<DtnSubmissionOutcome, HostError> {
        if issuer == *custodian_pk {
            return Err(HostError::LeaseViolation(
                "custodian_pk cannot self-issue algedonic dispatcher bundles",
            ));
        }
        if !self.bucket.is_attested(&issuer) {
            return Err(HostError::LeaseViolation(
                "unregistered issuer rejected by AlgedonicDispatcher",
            ));
        }
        let vk = VerifyingKey::from_bytes(&issuer).map_err(|_| HostError::MalformedSignature)?;
        let msg = Self::mixture_signing_payload(
            custodian_pk,
            &issuer,
            e_components_millionths,
            expiry_epoch,
            now_secs,
            payload.as_ref(),
        );
        vk.verify_strict(&msg, &Signature::from_bytes(issuer_sig))
            .map_err(|_| HostError::MalformedSignature)?;
        let req_digest = *blake3::hash(&msg).as_bytes();
        if self.seen_auth_digests.contains(&req_digest) {
            return Err(HostError::LeaseViolation(
                "duplicate replayed algedonic mixture bundle rejected",
            ));
        }
        let outcome = self.submit_mixture_detailed(
            issuer,
            e_components_millionths,
            payload,
            expiry_epoch,
            now_secs,
        )?;
        if outcome.state_mutated {
            self.record_seen_auth_digest(req_digest);
        }
        Ok(outcome)
    }

    /// Cryptographically verifies `issuer != custodian_pk`, attested issuer registry membership,
    /// replay uniqueness, and Ed25519 `issuer_sig` BEFORE touching buckets, mixture detectors, or queues.
    #[allow(clippy::too_many_arguments)]
    pub fn submit_mixture_authenticated(
        &mut self,
        custodian_pk: &[u8; 32],
        issuer: [u8; 32],
        e_components_millionths: &[i64],
        payload: T,
        expiry_epoch: u64,
        now_secs: u64,
        issuer_sig: &[u8; 64],
    ) -> Result<bool, HostError> {
        Ok(self
            .submit_mixture_authenticated_detailed(
                custodian_pk,
                issuer,
                e_components_millionths,
                payload,
                expiry_epoch,
                now_secs,
                issuer_sig,
            )?
            .cued)
    }
}

impl<T> AlgedonicDispatcher<T> {
    /// Pops the next ready custody bundle, always prioritizing [`BundlePriority::PhysicalSentinel`].
    pub fn pop_ready(&mut self, now_secs: u64) -> Option<PriorityBundle<T>> {
        let effective_ts = self.trusted_clock_sec.max(now_secs);
        self.trusted_clock_sec = effective_ts;
        self.prune_future_cues(effective_ts);
        let popped = self.queue.pop_ready_priority(effective_ts);
        self.meta_purge_expired(effective_ts);
        if popped.is_some() {
            let idx = if let Some(idx) = self
                .queue_meta
                .iter()
                .position(|&(p, _, _)| p == BundlePriority::PhysicalSentinel)
            {
                Some(idx)
            } else if self.queue_meta.len() >= self.queue_shed_threshold {
                self.queue_meta
                    .iter()
                    .position(|&(p, _, _)| p == BundlePriority::DiscretionaryUrgent)
                    .or_else(|| (!self.queue_meta.is_empty()).then_some(0))
            } else {
                (!self.queue_meta.is_empty()).then_some(0)
            };
            if let Some(i) = idx {
                let _ = self.queue_meta.remove(i);
            }
        }
        debug_assert_eq!(self.queue_meta.len(), self.queue.len());
        popped.map(|b| PriorityBundle {
            payload: b.payload.1,
            expiry_epoch: b.expiry_epoch,
            priority: b.priority,
        })
    }

    /// Returns queue error directly if needed for testing capacity/reserve state.
    pub fn queue_len(&self) -> usize {
        self.queue.len()
    }

    /// Returns `true` when `cues_per_sec` respects `8 * cues_per_sec <= 10`.
    #[must_use]
    pub const fn within_human_ceiling(cues_per_sec: u32) -> bool {
        Level1Cue::within_throughput_ceiling(cues_per_sec)
    }
}

/// Maps a [`CrdtError`] explicitly when callers inspect queue backpressure.
#[allow(dead_code)]
fn _ensure_crdt_error_mapped(e: CrdtError) -> HostError {
    HostError::Crdt(e)
}

