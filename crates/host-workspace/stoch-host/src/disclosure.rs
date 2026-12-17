//! Two-level disclosure interface keeping synchronous operator cues strictly within 10 bits/s
//! while relegating forensic ledger drilldowns to off-shift inspection.

use std::collections::BTreeMap;

use stoch_core::{Axis, Regime, SCALE};
use stoch_crdt::{BundlePriority, CrdtError, PriorityBundle, StoreCarryQueue};
use stoch_custody::CustodyHeads;
use stoch_math::CoddValue;

use crate::metrics::MetricsSnapshot;
use crate::{HostError, RetrospectiveAudit};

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
    /// the `10 bits/s` synchronous human deliberation ceiling (`8 * cues_per_sec <= 10`).
    #[must_use]
    pub const fn within_throughput_ceiling(cues_per_sec: u32) -> bool {
        cues_per_sec.saturating_mul(8) <= 10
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

/// Integer-only per-sender token bucket bounding discretionary alerts inside the
/// `10 bits/s` (`8 bits/cue`) synchronous human deliberation ceiling (`Ch. 95`, `Frente E`).
#[derive(Clone, Debug)]
pub struct IssuerTokenBucket {
    burst_cap_bits: u64,
    refill_bits_per_sec: u64,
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
            buckets: BTreeMap::new(),
        })
    }

    /// Consumes `cost_bits` (typically `8` for one [`Level1Cue`]) for `issuer` at `now_secs`.
    /// Returns `true` if admitted and `false` if rate-shed.
    pub fn try_consume(&mut self, issuer: [u8; 32], cost_bits: u64, now_secs: u64) -> bool {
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

    /// Updates the sequential statistic with non-negative evidence multiplier `e_t_millionths`
    /// (`SCALE = 1_000_000` is neutral) and returns `true` when `S_t >= threshold`.
    pub fn update(&mut self, e_t_millionths: i64) -> Result<bool, HostError> {
        if e_t_millionths < 0 {
            return Err(HostError::InvalidConfiguration(
                "FixedECusum requires non-negative e_t_millionths",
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

/// Two-track algedonic dispatcher pairing [`IssuerTokenBucket`] + [`FixedECusum`] for
/// discretionary alerts with direct non-preemptible bypass for [`BundlePriority::PhysicalSentinel`].
pub struct AlgedonicDispatcher<T> {
    bucket: IssuerTokenBucket,
    ecusum: FixedECusum,
    queue: StoreCarryQueue<T>,
    last_human_cue_sec: Option<u64>,
}

impl<T> AlgedonicDispatcher<T> {
    /// Constructs a dispatcher with a bounded [`StoreCarryQueue`] reserving `sentinel_reserve`
    /// slots exclusively for physical sentinels (`TTS <= TTR_eff`).
    pub fn new(
        capacity: usize,
        shed_threshold: usize,
        sentinel_reserve: usize,
        burst_cap_bits: u64,
        refill_bits_per_sec: u64,
        ecusum_threshold_millionths: i64,
    ) -> Result<Self, HostError> {
        Ok(Self {
            bucket: IssuerTokenBucket::new(burst_cap_bits, refill_bits_per_sec)?,
            ecusum: FixedECusum::new(ecusum_threshold_millionths)?,
            queue: StoreCarryQueue::new_with_reserve(capacity, shed_threshold, sentinel_reserve)?,
            last_human_cue_sec: None,
        })
    }

    /// Submits a signal along the bifurcated two-track intake:
    /// - [`BundlePriority::PhysicalSentinel`] bypasses bucket and `e`-CUSUM directly into the
    ///   non-preemptible reserve.
    /// - [`BundlePriority::DiscretionaryUrgent`] must pass [`IssuerTokenBucket`] and accumulate
    ///   [`FixedECusum`] >= threshold before entering urgent custody.
    /// - [`BundlePriority::Routine`] enters below `shed_threshold` without operator cueing.
    pub fn submit(
        &mut self,
        issuer: [u8; 32],
        priority: BundlePriority,
        e_t_millionths: i64,
        payload: T,
        expiry_epoch: u64,
        now_secs: u64,
    ) -> Result<bool, HostError> {
        match priority {
            BundlePriority::PhysicalSentinel => {
                self.queue.enqueue_priority(
                    PriorityBundle {
                        payload,
                        expiry_epoch,
                        priority,
                    },
                    now_secs,
                )?;
                self.last_human_cue_sec = Some(now_secs);
                Ok(true)
            }
            BundlePriority::DiscretionaryUrgent => {
                if !self.bucket.try_consume(issuer, 8, now_secs) {
                    return Ok(false);
                }
                if !self.ecusum.update(e_t_millionths)? {
                    return Ok(false);
                }
                if self.last_human_cue_sec == Some(now_secs)
                    && !Level1Cue::within_throughput_ceiling(2)
                {
                    return Ok(false);
                }
                self.queue.enqueue_priority(
                    PriorityBundle {
                        payload,
                        expiry_epoch,
                        priority,
                    },
                    now_secs,
                )?;
                self.last_human_cue_sec = Some(now_secs);
                Ok(true)
            }
            BundlePriority::Routine => {
                self.queue.enqueue_priority(
                    PriorityBundle {
                        payload,
                        expiry_epoch,
                        priority,
                    },
                    now_secs,
                )?;
                Ok(false)
            }
        }
    }

    /// Pops the next ready custody bundle, always prioritizing [`BundlePriority::PhysicalSentinel`].
    pub fn pop_ready(&mut self, now_secs: u64) -> Option<PriorityBundle<T>> {
        self.queue.pop_ready_priority(now_secs)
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

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn algedonic_dispatcher_throttles_discretionary_bursts_while_preserving_physical_sentinel() {
        let mut disp = AlgedonicDispatcher::<u8>::new(4, 2, 1, 8, 1, 2_000_000)
            .expect("valid dispatcher");
        let sender = [0x44; 32];

        // Sub-threshold discretionary evidence (e_t = 1_500_000 -> S_t = 1_500_000 < 2_000_000)
        // does not escalate yet.
        assert!(!disp
            .submit(
                sender,
                BundlePriority::DiscretionaryUrgent,
                1_500_000,
                1,
                50,
                10,
            )
            .expect("sub-threshold ok"));
        // Same-second second burst is shed by IssuerTokenBucket (burst=8 bits, 1 bit/s refill).
        assert!(!disp
            .submit(
                sender,
                BundlePriority::DiscretionaryUrgent,
                2_000_000,
                2,
                50,
                10,
            )
            .expect("rate-shed ok"));
        // 8 seconds later bucket refilled; S_t = floor(1.5 * 2.0) = 3.0 >= 2.0 -> escalates!
        assert!(disp
            .submit(
                sender,
                BundlePriority::DiscretionaryUrgent,
                2_000_000,
                3,
                50,
                18,
            )
            .expect("escalates ok"));

        // Even inside the exact same second (now_secs=18), a PhysicalSentinel bypasses rate limit
        // and e-CUSUM directly into the non-preemptible reserve!
        assert!(disp
            .submit(
                [0x99; 32],
                BundlePriority::PhysicalSentinel,
                1_000_000,
                255,
                50,
                18,
            )
            .expect("sentinel bypasses"));
        assert_eq!(disp.pop_ready(18).map(|b| b.payload), Some(255));
        assert_eq!(disp.pop_ready(18).map(|b| b.payload), Some(3));
        assert!(AlgedonicDispatcher::<u8>::within_human_ceiling(1));
        assert!(!AlgedonicDispatcher::<u8>::within_human_ceiling(2));
    }

    #[test]
    fn fixed_ecusum_rejects_threshold_at_or_below_scale() {
        assert!(FixedECusum::new(SCALE).is_err());
        assert!(FixedECusum::new(SCALE - 1).is_err());
        let mut detector = FixedECusum::new(SCALE + 1).expect("strictly above SCALE is valid");
        assert!(!detector.update(0).expect("zero multiplier is valid"));
        assert_eq!(detector.statistic(), SCALE);
    }
}
