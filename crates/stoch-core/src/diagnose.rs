//! The diagnostic fold over a finished trajectory, `01` §4.4 and `42` §1.4.
//!
//! # What this function is
//!
//! `diagnose` folds the whole trajectory and reports **which plane failed**. It is
//! not a control law and it is not an input to any action: [`Diagnosis`] has private
//! fields, no public constructor, no `Debug`, no `Deref`, no `Into<State>`, and
//! neither [`crate::step`] nor [`crate::accept`] accepts it. Its only observation is
//! [`Diagnosis::observe`], which hands back plain numbers in a copy.
//!
//! # Missing propagates, it does not average away
//!
//! A reading that is absent poisons the fold of its axis and of the binding axis, and
//! an absent binding axis is reported as "none" rather than as the smallest surviving
//! axis. Averaging over the survivors would be the aggregate the triad forbids, at the
//! diagnostic level.
//!
//! # The absorbed trajectory
//!
//! `42` §1.1.2 defines the vital coordinate as a barrier, not as a number: after
//! absorption the effective capacity is zero for every remaining shift. The absorbed
//! step therefore carries no vital value at all, and inventing a large one — or a
//! zero — would be fabricating data. The trajectory records `absorbed`, the ruin step
//! and the terminal reserve; the reader branches on `absorbed` before touching the
//! vital coordinate, and the vital fold skips absorbed steps instead of reading a
//! number they do not have. An absorbed trajectory is complete, not truncated: the
//! loss is the remainder of the horizon (`42` §1.4, line 231).

use crate::{Axis, Error, Score, MAX_ABS};

/// Bitmask over the three axes of the Nuclear Triad (`1 = Epistemic`, `2 = Vital`, `4 = Governance`).
///
/// Represents either an exact tied bottleneck set (`binding_mask`) or a simultaneous
/// FWER/Tukey-HSD near-tie bottleneck set (`binding_set_within`).
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub struct AxisMask(u8);

impl AxisMask {
    /// Bit flag for [`Axis::Epistemic`].
    pub const EPI: u8 = 1;
    /// Bit flag for [`Axis::Vital`].
    pub const VITAL: u8 = 2;
    /// Bit flag for [`Axis::Governance`].
    pub const GOV: u8 = 4;

    /// Returns an empty mask with no axes marked.
    pub const fn empty() -> Self {
        Self(0)
    }

    /// Constructs a mask from raw bits, masking out any bits above the three triad axes (`& 0b111`).
    pub const fn from_bits(bits: u8) -> Self {
        Self(bits & (Self::EPI | Self::VITAL | Self::GOV))
    }

    /// Returns the raw bit representation (`0 ..= 7`).
    pub const fn bits(self) -> u8 {
        self.0
    }

    /// Returns `true` if `axis` is marked in this mask.
    pub const fn contains(self, axis: Axis) -> bool {
        let bit = match axis {
            Axis::Epistemic => Self::EPI,
            Axis::Vital => Self::VITAL,
            Axis::Governance => Self::GOV,
        };
        (self.0 & bit) != 0
    }

    /// Returns the number of axes marked in this mask (`0 ..= 3`).
    pub const fn count(self) -> u8 {
        (self.0 & Self::EPI) + ((self.0 & Self::VITAL) >> 1) + ((self.0 & Self::GOV) >> 2)
    }

    /// Returns `true` when no axis is marked.
    pub const fn is_empty(self) -> bool {
        self.0 == 0
    }

    /// Returns `true` when two or more axes are marked.
    pub const fn is_tied(self) -> bool {
        self.count() > 1
    }
}

/// One step of a finished trajectory: the three axis readings, the reception-basin margin, the absorption flag, and the reserve.
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub struct StepReading {
    /// The epistemic reading at this step.
    pub s_epi: Score,
    /// The vital reading at this step, absent when the step is absorbed.
    pub s_vital: Score,
    /// The governance reading at this step.
    pub s_gov: Score,
    /// The reception-side basin margin at this step (`Appendix A` §A.7).
    pub theta_basin: Score,
    /// Whether the absorbing barrier was crossed at this step.
    pub absorbed: bool,
    /// The reserve at the end of this step.
    pub reserve: i64,
}

impl StepReading {
    /// A reading from its six quantities.
    pub const fn new(
        s_epi: Score,
        s_vital: Score,
        s_gov: Score,
        theta_basin: Score,
        absorbed: bool,
        reserve: i64,
    ) -> StepReading {
        StepReading {
            s_epi,
            s_vital,
            s_gov,
            theta_basin,
            absorbed,
            reserve,
        }
    }
}

/// A finished trajectory: a borrowed slice of readings, sealed as one object.
///
/// Borrowing rather than owning keeps the fold allocation-free, which is what lets the
/// same code run in the core and on the wire; the lifetime is the caller's and the
/// trajectory cannot outlive the slice it was sealed from.
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub struct Trajectory<'a> {
    steps: &'a [StepReading],
}

impl<'a> Trajectory<'a> {
    /// Seal a slice of readings as a trajectory. Cannot fail: a trajectory is a record.
    pub const fn seal(steps: &'a [StepReading]) -> Trajectory<'a> {
        Trajectory { steps }
    }

    /// The number of steps.
    pub const fn len(&self) -> usize {
        self.steps.len()
    }

    /// Whether the trajectory has no step.
    pub const fn is_empty(&self) -> bool {
        self.steps.is_empty()
    }
}

/// The diagnostic fold. Opaque on purpose.
///
/// There is no public constructor and no field access. `Diagnosis` is deliberately
/// not `Copy`-observable through a field, not `Debug`, not `Serialize`, and not
/// convertible into [`crate::State`]: the separation between the diagnostic verdict
/// and the action is a property of the type, checked by the compiler, not a
/// convention of the caller.
///
/// It holds no method that returns a [`crate::Regime`] and no method that returns a
/// [`crate::ActionSet`], so no path from this object to an action exists at all.
#[derive(Clone, Copy)]
pub struct Diagnosis {
    binding_axis: Option<Axis>,
    binding_mask: AxisMask,
    absorbed: bool,
    ruin_step: Option<u32>,
    terminal_reserve: Score,
    s_epi: Score,
    s_vital: Score,
    s_gov: Score,
    theta_basin: Score,
}

/// A copy of what a diagnosis reports, in plain numbers.
///
/// The only way out of a [`Diagnosis`]. Every field is a value, no reference, no
/// handle back into the trajectory, and nothing here is accepted by [`crate::step`].
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub struct DiagnosisView {
    /// The axis the minimum names, or `None` when an axis that must be read is absent.
    pub binding_axis: Option<Axis>,
    /// Bitmask of all active triad axes attaining the minimum score (or empty when `binding_axis` is `None`).
    pub binding_mask: AxisMask,
    /// Whether the trajectory crossed the absorbing barrier.
    pub absorbed: bool,
    /// The step at which the barrier was crossed, if it was.
    pub ruin_step: Option<u32>,
    /// The reserve at the end of the trajectory, absent for an empty one.
    pub terminal_reserve: Score,
    /// The epistemic coordinate of the fold.
    pub s_epi: Score,
    /// The vital coordinate of the fold.
    pub s_vital: Score,
    /// The governance coordinate of the fold.
    pub s_gov: Score,
    /// The co-diagnostic reception-basin fold (`Appendix A` §A.7), never entering `binding_axis`.
    pub theta_basin: Score,
}

impl DiagnosisView {
    /// Returns the bitmask of active axes whose folded score lies within `fwer_band` of the minimum.
    ///
    /// Rejects `fwer_band < 0 || fwer_band > MAX_ABS` with [`Error::ScaleOverflow`].
    /// Returns [`AxisMask::empty()`] when `binding_axis` is `None` (empty trajectory,
    /// missing active axis, or step-0 absorption). When `absorbed` is `true`, [`Axis::Vital`]
    /// is never marked.
    pub fn binding_set_within(&self, fwer_band: i64) -> Result<AxisMask, Error> {
        if !(0..=MAX_ABS).contains(&fwer_band) {
            return Err(Error::ScaleOverflow);
        }
        let Some(ax) = self.binding_axis else {
            return Ok(AxisMask::empty());
        };
        let Some(min_val) = axis_score(ax, self.s_epi, self.s_vital, self.s_gov) else {
            return Ok(AxisMask::empty());
        };
        let threshold = min_val.checked_add(fwer_band).ok_or(Error::ScaleOverflow)?;
        Ok(mask_within(
            self.absorbed,
            self.s_epi,
            self.s_vital,
            self.s_gov,
            threshold,
        ))
    }
}

impl Diagnosis {
    /// The observable content of this diagnosis.
    pub fn observe(&self) -> DiagnosisView {
        DiagnosisView {
            binding_axis: self.binding_axis,
            binding_mask: self.binding_mask,
            absorbed: self.absorbed,
            ruin_step: self.ruin_step,
            terminal_reserve: self.terminal_reserve,
            s_epi: self.s_epi,
            s_vital: self.s_vital,
            s_gov: self.s_gov,
            theta_basin: self.theta_basin,
        }
    }
}

/// Single-axis fold accumulator: empty until a step arrives, poisoned by any `Missing`.
#[derive(Clone, Copy)]
enum AxisFold {
    Empty,
    Present(i64),
    Poisoned,
}

impl AxisFold {
    const fn new() -> Self {
        Self::Empty
    }

    fn push(&mut self, score: Score) {
        *self = match (*self, score) {
            (Self::Poisoned, _) | (_, Score::Missing) => Self::Poisoned,
            (Self::Empty, Score::Present(v)) => Self::Present(v),
            (Self::Present(current), Score::Present(v)) => {
                Self::Present(if current <= v { current } else { v })
            }
        };
    }

    const fn finish(self) -> Score {
        match self {
            Self::Empty | Self::Poisoned => Score::Missing,
            Self::Present(v) => Score::Present(v),
        }
    }
}

/// Stack-allocated single-pass streaming accumulator for the diagnostic fold.
///
/// Produces the exact same [`Diagnosis`] as [`diagnose`] without materializing a
/// `&[StepReading]` slice in memory, keeping the fold allocation-free and
/// stateless across calls on the wire boundary.
#[derive(Clone, Copy)]
pub struct DiagnosisFold {
    step_index: usize,
    absorbed: bool,
    ruin_step: Option<u32>,
    terminal_reserve: Score,
    s_epi: AxisFold,
    s_vital: AxisFold,
    s_gov: AxisFold,
    theta_basin: AxisFold,
}

impl Default for DiagnosisFold {
    fn default() -> Self {
        Self::new()
    }
}

impl DiagnosisFold {
    /// Starts an empty streaming diagnostic fold.
    pub const fn new() -> Self {
        Self {
            step_index: 0,
            absorbed: false,
            ruin_step: None,
            terminal_reserve: Score::Missing,
            s_epi: AxisFold::new(),
            s_vital: AxisFold::new(),
            s_gov: AxisFold::new(),
            theta_basin: AxisFold::new(),
        }
    }

    /// Incorporates one trajectory step into the fold.
    pub fn push(&mut self, step: StepReading) {
        if step.absorbed && !self.absorbed {
            self.absorbed = true;
            // The record's step index is a `u32`; a trajectory longer than that
            // saturates rather than wrapping, because a wrapped index would name the
            // wrong step and a saturating one names the last representable step.
            self.ruin_step = Some(u32::try_from(self.step_index).unwrap_or(u32::MAX));
        }
        self.step_index = self.step_index.saturating_add(1);
        self.terminal_reserve = Score::Present(step.reserve);

        self.s_epi.push(step.s_epi);
        self.s_gov.push(step.s_gov);
        // The vital coordinate of an absorbed step is a barrier, not a number: skipping
        // those steps keeps the fold free of a value that does not exist.
        if !step.absorbed {
            self.s_vital.push(step.s_vital);
        }
        self.theta_basin.push(step.theta_basin);
    }

    /// Finalizes the accumulated trajectory into an opaque [`Diagnosis`].
    pub fn finish(self) -> Diagnosis {
        let s_epi = self.s_epi.finish();
        let s_vital = self.s_vital.finish();
        let s_gov = self.s_gov.finish();
        let theta_basin = self.theta_basin.finish();
        let binding = if self.ruin_step == Some(0) {
            None
        } else {
            binding_axis(self.absorbed, s_epi, s_vital, s_gov)
        };
        let binding_mask = match binding {
            None => AxisMask::empty(),
            Some(ax) => match axis_score(ax, s_epi, s_vital, s_gov) {
                None => AxisMask::empty(),
                Some(min_val) => mask_within(self.absorbed, s_epi, s_vital, s_gov, min_val),
            },
        };

        Diagnosis {
            binding_axis: binding,
            binding_mask,
            absorbed: self.absorbed,
            ruin_step: self.ruin_step,
            terminal_reserve: self.terminal_reserve,
            s_epi,
            s_vital,
            s_gov,
            theta_basin,
        }
    }
}

/// The binding axis: the minimum of the axes that must be read, ties to the earlier.
///
/// The order of the axes is the order of the fold — epistemic, vital, governance — and
/// a tie goes to the earlier one, which is a declared convention and not a derivation
/// from the book. After absorption the vital coordinate is not read at all, because the
/// barrier has no value to compare (`01` §4.4, L4).
fn binding_axis(absorbed: bool, s_epi: Score, s_vital: Score, s_gov: Score) -> Option<Axis> {
    let read: &[(Axis, Score)] = if absorbed {
        &[(Axis::Epistemic, s_epi), (Axis::Governance, s_gov)]
    } else {
        &[
            (Axis::Epistemic, s_epi),
            (Axis::Vital, s_vital),
            (Axis::Governance, s_gov),
        ]
    };
    let mut best: Option<(Axis, i64)> = None;
    for (axis, score) in read {
        match score {
            Score::Missing => return None,
            Score::Present(v) => match best {
                Some((_, current)) if current <= *v => {}
                _ => best = Some((*axis, *v)),
            },
        }
    }
    best.map(|(axis, _)| axis)
}

const fn axis_score(axis: Axis, s_epi: Score, s_vital: Score, s_gov: Score) -> Option<i64> {
    match axis {
        Axis::Epistemic => s_epi.value(),
        Axis::Vital => s_vital.value(),
        Axis::Governance => s_gov.value(),
    }
}

fn mask_within(
    absorbed: bool,
    s_epi: Score,
    s_vital: Score,
    s_gov: Score,
    threshold: i64,
) -> AxisMask {
    let mut bits = 0u8;
    if let Score::Present(v) = s_epi {
        if v <= threshold {
            bits |= AxisMask::EPI;
        }
    }
    if !absorbed {
        if let Score::Present(v) = s_vital {
            if v <= threshold {
                bits |= AxisMask::VITAL;
            }
        }
    }
    if let Score::Present(v) = s_gov {
        if v <= threshold {
            bits |= AxisMask::GOV;
        }
    }
    AxisMask::from_bits(bits)
}

/// The diagnostic fold: `Trajectory -> Diagnosis`, total, never fails.
///
/// ```
/// use stoch_core::{diagnose, Axis, Score, StepReading, Trajectory};
///
/// let steps = [
///     StepReading::new(
///         Score::Present(500_000),
///         Score::Present(600_000),
///         Score::Present(700_000),
///         Score::Present(800_000),
///         false,
///         1_000,
///     ),
/// ];
/// let view = diagnose(&Trajectory::seal(&steps)).observe();
/// assert_eq!(view.binding_axis, Some(Axis::Epistemic));
/// assert_eq!(view.s_epi, Score::Present(500_000));
/// assert_eq!(view.theta_basin, Score::Present(800_000));
/// assert_eq!(view.terminal_reserve, Score::Present(1_000));
/// assert!(!view.absorbed);
/// ```
///
/// An absorbed run reports the ruin step and the terminal reserve, and reads no vital
/// value:
///
/// ```
/// use stoch_core::{diagnose, Axis, Score, StepReading, Trajectory};
///
/// let steps = [
///     StepReading::new(Score::Present(400_000), Score::Present(300_000), Score::Present(600_000), Score::Present(500_000), false, 900),
///     StepReading::new(Score::Present(400_000), Score::Missing, Score::Present(600_000), Score::Present(200_000), true, 0),
///     StepReading::new(Score::Present(400_000), Score::Missing, Score::Present(600_000), Score::Present(150_000), true, 0),
/// ];
/// let view = diagnose(&Trajectory::seal(&steps)).observe();
/// assert!(view.absorbed);
/// assert_eq!(view.ruin_step, Some(1));
/// // The two absorbed steps contribute no vital value at all — not a zero.
/// assert_eq!(view.s_vital, Score::Present(300_000));
/// // The vital axis is not read after absorption, so it cannot bind.
/// assert_eq!(view.binding_axis, Some(Axis::Epistemic));
/// assert_eq!(view.theta_basin, Score::Present(150_000));
/// assert_eq!(view.terminal_reserve, Score::Present(0));
/// ```
pub fn diagnose(trajectory: &Trajectory<'_>) -> Diagnosis {
    let mut fold = DiagnosisFold::new();
    for &step in trajectory.steps {
        fold.push(step);
    }
    fold.finish()
}

#[cfg(test)]
mod tests {
    use super::*;

    /// Reference batch fold over an iterator; absence poisons the fold.
    fn fold_readings<I>(readings: I) -> Score
    where
        I: Iterator<Item = Score>,
    {
        let mut best: Option<i64> = None;
        for score in readings {
            match score {
                Score::Missing => return Score::Missing,
                Score::Present(v) => {
                    best = Some(match best {
                        Some(current) if current <= v => current,
                        _ => v,
                    });
                }
            }
        }
        best.map_or(Score::Missing, Score::Present)
    }

    fn one(epi: Score, vital: Score, gov: Score, absorbed: bool) -> [StepReading; 1] {
        [StepReading::new(epi, vital, gov, Score::Present(500_000), absorbed, 10)]
    }

    #[test]
    fn the_binding_axis_is_the_minimum() {
        let steps = one(
            Score::Present(500_000),
            Score::Present(600_000),
            Score::Present(700_000),
            false,
        );
        let view = diagnose(&Trajectory::seal(&steps)).observe();
        assert_eq!(view.binding_axis, Some(Axis::Epistemic));

        let steps = one(
            Score::Present(700_000),
            Score::Present(400_000),
            Score::Present(600_000),
            false,
        );
        assert_eq!(
            diagnose(&Trajectory::seal(&steps)).observe().binding_axis,
            Some(Axis::Vital)
        );

        let steps = one(
            Score::Present(600_000),
            Score::Present(700_000),
            Score::Present(300_000),
            false,
        );
        assert_eq!(
            diagnose(&Trajectory::seal(&steps)).observe().binding_axis,
            Some(Axis::Governance)
        );
    }

    #[test]
    fn a_tie_goes_to_the_earlier_axis() {
        let steps = one(
            Score::Present(400_000),
            Score::Present(400_000),
            Score::Present(900_000),
            false,
        );
        assert_eq!(
            diagnose(&Trajectory::seal(&steps)).observe().binding_axis,
            Some(Axis::Epistemic)
        );
    }

    #[test]
    fn an_absent_vital_reading_removes_the_binding_axis() {
        let steps = one(
            Score::Present(500_000),
            Score::Missing,
            Score::Present(600_000),
            false,
        );
        let view = diagnose(&Trajectory::seal(&steps)).observe();
        assert_eq!(view.binding_axis, None);
        assert_eq!(view.s_vital, Score::Missing);
    }

    #[test]
    fn an_absorbed_run_reads_no_vital_value_and_omits_binding_at_step0() {
        let steps = one(
            Score::Present(400_000),
            Score::Missing,
            Score::Present(600_000),
            true,
        );
        let view = diagnose(&Trajectory::seal(&steps)).observe();
        assert!(view.absorbed);
        assert_eq!(view.ruin_step, Some(0));
        assert_eq!(view.binding_axis, None);
        assert_eq!(view.s_vital, Score::Missing);

        // When absorption occurs after at least one pre-absorption step, `epi`/`gov` still bind.
        let delayed = [
            StepReading::new(
                Score::Present(400_000),
                Score::Present(500_000),
                Score::Present(600_000),
                Score::Present(500_000),
                false,
                20,
            ),
            StepReading::new(
                Score::Present(400_000),
                Score::Missing,
                Score::Present(600_000),
                Score::Present(500_000),
                true,
                0,
            ),
        ];
        let delayed_view = diagnose(&Trajectory::seal(&delayed)).observe();
        assert!(delayed_view.absorbed);
        assert_eq!(delayed_view.ruin_step, Some(1));
        assert_eq!(delayed_view.binding_axis, Some(Axis::Epistemic));
    }

    #[test]
    fn an_absent_everything_binds_nothing() {
        let steps = one(Score::Missing, Score::Missing, Score::Missing, true);
        let view = diagnose(&Trajectory::seal(&steps)).observe();
        assert_eq!(view.binding_axis, None);
        assert_eq!(view.s_epi, Score::Missing);
        assert_eq!(view.s_gov, Score::Missing);
    }

    #[test]
    fn an_empty_trajectory_is_not_a_zero() {
        let view = diagnose(&Trajectory::seal(&[])).observe();
        assert_eq!(view.binding_axis, None);
        assert!(!view.absorbed);
        assert_eq!(view.ruin_step, None);
        assert_eq!(view.terminal_reserve, Score::Missing);
        assert_eq!(view.s_epi, Score::Missing);
    }

    #[test]
    fn the_first_absorbed_step_is_the_ruin_step() {
        let steps = [
            StepReading::new(
                Score::Present(1),
                Score::Present(1),
                Score::Present(1),
                Score::Present(500_000),
                false,
                30,
            ),
            StepReading::new(
                Score::Present(1),
                Score::Missing,
                Score::Present(1),
                Score::Present(500_000),
                true,
                20,
            ),
            StepReading::new(
                Score::Present(1),
                Score::Missing,
                Score::Present(1),
                Score::Present(500_000),
                true,
                0,
            ),
        ];
        let view = diagnose(&Trajectory::seal(&steps)).observe();
        assert_eq!(view.ruin_step, Some(1));
        assert_eq!(view.terminal_reserve, Score::Present(0));
    }

    #[test]
    fn missing_poisons_rather_than_averages() {
        let steps = [
            StepReading::new(
                Score::Present(900_000),
                Score::Present(900_000),
                Score::Present(900_000),
                Score::Present(900_000),
                false,
                10,
            ),
            StepReading::new(
                Score::Missing,
                Score::Present(900_000),
                Score::Present(900_000),
                Score::Present(900_000),
                false,
                10,
            ),
        ];
        let view = diagnose(&Trajectory::seal(&steps)).observe();
        assert_eq!(view.s_epi, Score::Missing);
        assert_eq!(view.binding_axis, None);
        assert_eq!(view.s_vital, Score::Present(900_000));
    }

    #[test]
    fn theta_basin_co_diagnoses_without_entering_binding_axis() {
        let steps = [
            StepReading::new(
                Score::Present(800_000),
                Score::Present(900_000),
                Score::Present(950_000),
                Score::Present(50_000),
                false,
                100,
            ),
            StepReading::new(
                Score::Present(850_000),
                Score::Present(920_000),
                Score::Present(960_000),
                Score::Present(120_000),
                false,
                100,
            ),
        ];
        let view = diagnose(&Trajectory::seal(&steps)).observe();
        assert_eq!(view.binding_axis, Some(Axis::Epistemic));
        assert_eq!(view.theta_basin, Score::Present(50_000));

        // Even when the triad axes are all healthy and high, missing or zero basin surfaces in theta_basin.
        let poisoned = [StepReading::new(
            Score::Present(900_000),
            Score::Present(900_000),
            Score::Present(900_000),
            Score::Missing,
            false,
            100,
        )];
        let view_poisoned = diagnose(&Trajectory::seal(&poisoned)).observe();
        assert_eq!(view_poisoned.binding_axis, Some(Axis::Epistemic));
        assert_eq!(view_poisoned.theta_basin, Score::Missing);
    }

    #[test]
    fn streaming_fold_matches_reference_batch_fold() {
        let cases: &[&[StepReading]] = &[
            &[],
            &[StepReading::new(
                Score::Present(500_000),
                Score::Present(600_000),
                Score::Present(700_000),
                Score::Present(800_000),
                false,
                42,
            )],
            &[
                StepReading::new(
                    Score::Present(400_000),
                    Score::Present(300_000),
                    Score::Present(600_000),
                    Score::Present(500_000),
                    false,
                    900,
                ),
                StepReading::new(
                    Score::Present(400_000),
                    Score::Missing,
                    Score::Present(600_000),
                    Score::Present(200_000),
                    true,
                    0,
                ),
                StepReading::new(
                    Score::Missing,
                    Score::Present(100_000),
                    Score::Present(50_000),
                    Score::Present(150_000),
                    false,
                    10,
                ),
            ],
        ];
        for steps in cases {
            let view = diagnose(&Trajectory::seal(steps)).observe();
            assert_eq!(view.s_epi, fold_readings(steps.iter().map(|s| s.s_epi)));
            assert_eq!(view.s_gov, fold_readings(steps.iter().map(|s| s.s_gov)));
            assert_eq!(
                view.s_vital,
                fold_readings(steps.iter().filter(|s| !s.absorbed).map(|s| s.s_vital))
            );
            assert_eq!(
                view.theta_basin,
                fold_readings(steps.iter().map(|s| s.theta_basin))
            );
        }
    }

    #[test]
    fn axis_mask_constructors_and_queries_work() {
        let empty = AxisMask::empty();
        assert_eq!(empty.bits(), 0);
        assert_eq!(empty.count(), 0);
        assert!(empty.is_empty());
        assert!(!empty.is_tied());
        assert!(!empty.contains(Axis::Epistemic));
        assert!(!empty.contains(Axis::Vital));
        assert!(!empty.contains(Axis::Governance));

        let masked = AxisMask::from_bits(0b1111_1101);
        assert_eq!(masked.bits(), AxisMask::EPI | AxisMask::GOV);
        assert_eq!(masked.count(), 2);
        assert!(!masked.is_empty());
        assert!(masked.is_tied());
        assert!(masked.contains(Axis::Epistemic));
        assert!(!masked.contains(Axis::Vital));
        assert!(masked.contains(Axis::Governance));

        let all = AxisMask::from_bits(AxisMask::EPI | AxisMask::VITAL | AxisMask::GOV);
        assert_eq!(all.count(), 3);
        assert!(all.is_tied());

        let single = AxisMask::from_bits(AxisMask::VITAL);
        assert_eq!(single.count(), 1);
        assert!(!single.is_tied());
    }

    #[test]
    fn exact_ties_populate_binding_mask_without_changing_binding_axis() {
        let two_tied = one(
            Score::Present(400_000),
            Score::Present(400_000),
            Score::Present(700_000),
            false,
        );
        let view2 = diagnose(&Trajectory::seal(&two_tied)).observe();
        assert_eq!(view2.binding_axis, Some(Axis::Epistemic));
        assert_eq!(view2.binding_mask.bits(), AxisMask::EPI | AxisMask::VITAL);
        assert!(view2.binding_mask.is_tied());
        assert_eq!(view2.binding_mask.count(), 2);

        let three_tied = one(
            Score::Present(250_000),
            Score::Present(250_000),
            Score::Present(250_000),
            false,
        );
        let view3 = diagnose(&Trajectory::seal(&three_tied)).observe();
        assert_eq!(view3.binding_axis, Some(Axis::Epistemic));
        assert_eq!(
            view3.binding_mask.bits(),
            AxisMask::EPI | AxisMask::VITAL | AxisMask::GOV
        );
        assert_eq!(view3.binding_mask.count(), 3);
    }

    #[test]
    fn binding_set_within_handles_fwer_band_absorption_and_bounds() {
        let steps = one(
            Score::Present(400_000),
            Score::Present(430_000),
            Score::Present(500_000),
            false,
        );
        let view = diagnose(&Trajectory::seal(&steps)).observe();
        assert_eq!(view.binding_set_within(0), Ok(view.binding_mask));
        assert_eq!(view.binding_set_within(29_999), Ok(AxisMask::from_bits(AxisMask::EPI)));
        assert_eq!(
            view.binding_set_within(30_000),
            Ok(AxisMask::from_bits(AxisMask::EPI | AxisMask::VITAL))
        );
        assert_eq!(
            view.binding_set_within(100_000),
            Ok(AxisMask::from_bits(AxisMask::EPI | AxisMask::VITAL | AxisMask::GOV))
        );
        assert_eq!(view.binding_set_within(-1), Err(Error::ScaleOverflow));
        assert_eq!(view.binding_set_within(MAX_ABS + 1), Err(Error::ScaleOverflow));
        assert_eq!(
            view.binding_set_within(MAX_ABS),
            Ok(AxisMask::from_bits(AxisMask::EPI | AxisMask::VITAL | AxisMask::GOV))
        );

        // Delayed absorption skips Vital even if pre-absorption s_vital is below threshold.
        let delayed = [
            StepReading::new(
                Score::Present(400_000),
                Score::Present(200_000),
                Score::Present(450_000),
                Score::Present(500_000),
                false,
                20,
            ),
            StepReading::new(
                Score::Present(400_000),
                Score::Missing,
                Score::Present(450_000),
                Score::Present(500_000),
                true,
                0,
            ),
        ];
        let delayed_view = diagnose(&Trajectory::seal(&delayed)).observe();
        assert_eq!(delayed_view.binding_mask, AxisMask::from_bits(AxisMask::EPI));
        assert_eq!(
            delayed_view.binding_set_within(50_000),
            Ok(AxisMask::from_bits(AxisMask::EPI | AxisMask::GOV))
        );
        assert!(!delayed_view.binding_set_within(MAX_ABS).unwrap().contains(Axis::Vital));

        // Step-0 absorption and empty trajectory yield empty masks.
        let step0 = one(
            Score::Present(400_000),
            Score::Missing,
            Score::Present(400_000),
            true,
        );
        let step0_view = diagnose(&Trajectory::seal(&step0)).observe();
        assert!(step0_view.binding_mask.is_empty());
        assert_eq!(step0_view.binding_set_within(100_000), Ok(AxisMask::empty()));

        let empty_view = diagnose(&Trajectory::seal(&[])).observe();
        assert!(empty_view.binding_mask.is_empty());
        assert_eq!(empty_view.binding_set_within(0), Ok(AxisMask::empty()));
    }
}
