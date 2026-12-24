//! Pre-decisional Filter I paraconsistent conflict and gap containers (`#![no_std]`).
//!
//! Models Belnap--Dunn four-valued epistemic status ([`FdeState`]), Logics of Formal
//! Inconsistency local-consistency markers ([`LocalConsistency`]), pre-decisional archive
//! reconciliation ([`Filter1Claim`]), and two-coordinate annotated evidence
//! ([`AnnotatedEvidence`]). These structures live strictly ahead of sealing and never
//! alter or replace the live linear acceptance predicate.
//!
//! ```
//! use stoch_math::paraconsistent::{AnnotatedEvidence, FdeState, Filter1Claim, LocalConsistency};
//! use stoch_math::{CoddValue, UNIT};
//!
//! let official = Filter1Claim::new(CoddValue::Known(700_000), FdeState::True, LocalConsistency::Consistent);
//! let community = Filter1Claim::new(CoddValue::Known(450_000), FdeState::False, LocalConsistency::Consistent);
//! let merged = official.merge_claim(community);
//! assert_eq!(merged.fde, FdeState::Both);
//! assert_eq!(merged.consistency, LocalConsistency::Contested);
//! assert!(!merged.can_seal());
//!
//! let ev = AnnotatedEvidence::new(800_000, 600_000).unwrap();
//! assert_eq!(ev.certainty_degree(), 200_000);
//! assert_eq!(ev.contradiction_degree(), 400_000);
//! ```

use crate::{CoddValue, MathError, UNIT};

/// Belnap--Dunn four-valued epistemic state (`FDE`) separating information gaps from gluts.
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum FdeState {
    /// Neither asserted nor denied (information gap / paracomplete).
    Neither,
    /// Asserted without contradiction.
    True,
    /// Denied without contradiction.
    False,
    /// Simultaneously asserted and denied by distinct sources (information glut).
    Both,
}

impl FdeState {
    /// Information-order join (`<=_k`), forming an associative, commutative, idempotent semilattice
    /// with bottom [`FdeState::Neither`] and top [`FdeState::Both`].
    #[must_use]
    pub const fn info_join(self, other: Self) -> Self {
        match (self, other) {
            (Self::Neither, x) | (x, Self::Neither) => x,
            (Self::True, Self::True) => Self::True,
            (Self::False, Self::False) => Self::False,
            _ => Self::Both,
        }
    }

    /// Truth-order meet (`<=_t`): `False < {Neither, Both} < True` (`Neither /\ Both = False`).
    #[must_use]
    pub const fn truth_meet(self, other: Self) -> Self {
        match (self, other) {
            (Self::False, _) | (_, Self::False) => Self::False,
            (Self::True, x) | (x, Self::True) => x,
            (Self::Neither, Self::Neither) => Self::Neither,
            (Self::Both, Self::Both) => Self::Both,
            (Self::Neither, Self::Both) | (Self::Both, Self::Neither) => Self::False,
        }
    }

    /// Truth-order join (`<=_t`): `False < {Neither, Both} < True` (`Neither \/ Both = True`).
    #[must_use]
    pub const fn truth_join(self, other: Self) -> Self {
        match (self, other) {
            (Self::True, _) | (_, Self::True) => Self::True,
            (Self::False, x) | (x, Self::False) => x,
            (Self::Neither, Self::Neither) => Self::Neither,
            (Self::Both, Self::Both) => Self::Both,
            (Self::Neither, Self::Both) | (Self::Both, Self::Neither) => Self::True,
        }
    }

    /// De Morgan negation preserving fixed points [`FdeState::Neither`] and [`FdeState::Both`].
    #[must_use]
    pub const fn negate(self) -> Self {
        match self {
            Self::Neither => Self::Neither,
            Self::True => Self::False,
            Self::False => Self::True,
            Self::Both => Self::Both,
        }
    }

    /// Returns `true` iff this entry is an unpopulated gap ([`FdeState::Neither`]).
    #[must_use]
    pub const fn is_gap(self) -> bool {
        matches!(self, Self::Neither)
    }

    /// Returns `true` iff this entry holds conflicting testimony ([`FdeState::Both`]).
    #[must_use]
    pub const fn is_glut(self) -> bool {
        matches!(self, Self::Both)
    }
}

/// LFI primitive consistency marker (`circ A` vs. open contestation).
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum LocalConsistency {
    /// Claimed observation satisfies local consistency (`circ A`).
    Consistent,
    /// Claimed observation sits under active inter-source contestation.
    Contested,
}

/// Pre-decisional Filter I record pairing Codd missingness with Belnap--Dunn conflict tracking.
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub struct Filter1Claim {
    /// Four-state Codd relational observation status.
    pub value: CoddValue,
    /// Four-valued Belnap--Dunn epistemic state.
    pub fde: FdeState,
    /// Local consistency attestation (`circ A`).
    pub consistency: LocalConsistency,
}

impl Filter1Claim {
    /// Constructs a pre-decisional [`Filter1Claim`].
    #[must_use]
    pub const fn new(
        value: CoddValue,
        fde: FdeState,
        consistency: LocalConsistency,
    ) -> Self {
        Self {
            value,
            fde,
            consistency,
        }
    }

    /// Returns `true` strictly when the value is known, neither a gap nor a glut, and locally consistent.
    #[must_use]
    pub const fn can_seal(self) -> bool {
        self.value.is_known()
            && !self.fde.is_gap()
            && !self.fde.is_glut()
            && matches!(self.consistency, LocalConsistency::Consistent)
    }

    const fn eq_const(self, other: Self) -> bool {
        let same_value = match (self.value, other.value) {
            (CoddValue::Known(a), CoddValue::Known(b)) => a == b,
            (CoddValue::ApplicableUnknown, CoddValue::ApplicableUnknown)
            | (CoddValue::Inapplicable, CoddValue::Inapplicable)
            | (CoddValue::NotAskable, CoddValue::NotAskable) => true,
            _ => false,
        };
        let same_fde = matches!(
            (self.fde, other.fde),
            (FdeState::Neither, FdeState::Neither)
                | (FdeState::True, FdeState::True)
                | (FdeState::False, FdeState::False)
                | (FdeState::Both, FdeState::Both)
        );
        let same_consistency = matches!(
            (self.consistency, other.consistency),
            (LocalConsistency::Consistent, LocalConsistency::Consistent)
                | (LocalConsistency::Contested, LocalConsistency::Contested)
        );
        same_value && same_fde && same_consistency
    }

    const fn canonicalize(self) -> Self {
        match (self.value, self.fde) {
            (CoddValue::NotAskable, FdeState::Neither) => Self {
                value: CoddValue::NotAskable,
                fde: FdeState::Neither,
                consistency: self.consistency,
            },
            (CoddValue::NotAskable, _) => Self {
                value: CoddValue::NotAskable,
                fde: FdeState::Both,
                consistency: LocalConsistency::Contested,
            },
            (_, FdeState::Both) => Self {
                value: CoddValue::ApplicableUnknown,
                fde: FdeState::Both,
                consistency: LocalConsistency::Contested,
            },
            (CoddValue::Known(_), FdeState::Neither) => Self {
                value: self.value,
                fde: FdeState::Neither,
                consistency: LocalConsistency::Contested,
            },
            (CoddValue::ApplicableUnknown, FdeState::True | FdeState::False) => Self {
                value: CoddValue::ApplicableUnknown,
                fde: self.fde,
                consistency: LocalConsistency::Contested,
            },
            _ => self,
        }
    }

    /// Merges two legitimate archive claims conservatively inside Filter I quarantine.
    ///
    /// Forms a globally associative, commutative, idempotent join semilattice across all
    /// `Filter1Claim` values (including non-canonical inputs): identical operands preserve
    /// `self` for universal idempotence, distinct operands canonicalize under `1A-tight`
    /// (never fabricating sealability from unsealable inputs), preserve `NotAskable` as top
    /// of `CoddValue` while retaining `Both + Contested` whenever any glut or non-gap
    /// reading accompanies it, treat `ApplicableUnknown` as the `CoddValue` join identity
    /// (`Known(x) U ApplicableUnknown = Known(x)`), and elevate any discrepant known readings,
    /// FDE oppositions, or mismatched Codd statuses to `(ApplicableUnknown, Both, Contested)`.
    #[must_use]
    pub const fn merge_claim(self, other: Self) -> Self {
        if self.eq_const(other) {
            return self;
        }
        let a = self.canonicalize();
        let b = other.canonicalize();
        let consistency = match (a.consistency, b.consistency) {
            (LocalConsistency::Consistent, LocalConsistency::Consistent) => {
                LocalConsistency::Consistent
            }
            _ => LocalConsistency::Contested,
        };

        if matches!(a.value, CoddValue::NotAskable)
            || matches!(b.value, CoddValue::NotAskable)
        {
            let other_v = if matches!(a.value, CoddValue::NotAskable) {
                b.value
            } else {
                a.value
            };
            if !a.fde.is_gap()
                || !b.fde.is_gap()
                || !matches!(
                    other_v,
                    CoddValue::NotAskable | CoddValue::ApplicableUnknown
                )
            {
                return Self {
                    value: CoddValue::NotAskable,
                    fde: FdeState::Both,
                    consistency: LocalConsistency::Contested,
                };
            }
            return Self {
                value: CoddValue::NotAskable,
                fde: FdeState::Neither,
                consistency,
            };
        }

        let fde = a.fde.info_join(b.fde);
        if fde.is_glut() {
            return Self {
                value: CoddValue::ApplicableUnknown,
                fde: FdeState::Both,
                consistency: LocalConsistency::Contested,
            };
        }

        let value = match (a.value, b.value) {
            (CoddValue::ApplicableUnknown, v) | (v, CoddValue::ApplicableUnknown) => v,
            (CoddValue::Inapplicable, CoddValue::Inapplicable) => CoddValue::Inapplicable,
            (CoddValue::Known(x), CoddValue::Known(y)) if x == y => CoddValue::Known(x),
            _ => {
                return Self {
                    value: CoddValue::ApplicableUnknown,
                    fde: FdeState::Both,
                    consistency: LocalConsistency::Contested,
                };
            }
        };

        Self {
            value,
            fde,
            consistency,
        }
    }
}

/// Fine-grained `LPA2v` projection outcome sitting strictly above [`FdeState`],
/// separating sub-threshold overdetermination, saturated ties, bilateral underdetermination,
/// and pure gaps without expanding the four-valued Belnap--Dunn bilattice.
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum Lpa2vProjection {
    /// Positive net certainty (`G_c >= c_th`, `G_c > 0`) without positive contradiction (`G_ct <= 0`).
    True,
    /// Negative net certainty (`G_c <= -c_th`, `G_c < 0`) without positive contradiction (`G_ct <= 0`).
    False,
    /// Contradiction exceeds or meets the positive contradiction threshold (`G_ct >= ct_th && G_ct > 0`).
    Both,
    /// Positive contradiction (`0 < G_ct < ct_th`) stays unsealable even when net certainty is large.
    SubThresholdOverdetermined,
    /// Fully saturated equal opposing evidence `(UNIT/2, UNIT/2)` (`G_c == 0 && G_ct == 0`).
    SaturatedTie,
    /// Sub-saturated bilateral evidence (`mu > 0 && lambda > 0`, `G_ct < 0`) failing certainty threshold.
    BilateralUnderdetermined,
    /// Zero-sided information gap (`G_ct <= 0`, `mu == 0 || lambda == 0`) failing certainty threshold.
    PureGap,
}

impl Lpa2vProjection {
    /// Conservative forgetful projection into `(FdeState, LocalConsistency)`.
    ///
    /// Preserves `Both + Contested` whenever `G_ct > 0`, maps `SaturatedTie` and
    /// `BilateralUnderdetermined` to `(Neither, Contested)`, and maps `PureGap` to
    /// `(Neither, Consistent)`.
    #[must_use]
    pub const fn to_fde_pair(self) -> (FdeState, LocalConsistency) {
        match self {
            Self::True => (FdeState::True, LocalConsistency::Consistent),
            Self::False => (FdeState::False, LocalConsistency::Consistent),
            Self::Both | Self::SubThresholdOverdetermined => {
                (FdeState::Both, LocalConsistency::Contested)
            }
            Self::SaturatedTie | Self::BilateralUnderdetermined => {
                (FdeState::Neither, LocalConsistency::Contested)
            }
            Self::PureGap => (FdeState::Neither, LocalConsistency::Consistent),
        }
    }
}

/// Paraconsistent annotated evidence (`LPA2v`, Chs. `33` & `45`) in fixed-point millionths.
///
/// Tracks favorable evidence `mu in [0, UNIT]` separately from unfavorable evidence
/// `lambda in [0, UNIT]` so inter-source contradiction is never collapsed into a single average.
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub struct AnnotatedEvidence {
    mu: i64,
    lambda: i64,
}

impl AnnotatedEvidence {
    /// Validates favorable (`mu`) and unfavorable (`lambda`) annotations inside `[0, UNIT]`.
    pub const fn new(mu: i64, lambda: i64) -> Result<Self, MathError> {
        if mu < 0 || mu > UNIT || lambda < 0 || lambda > UNIT {
            return Err(MathError::InvalidDomain(
                "LPA2v evidence coordinates must lie in [0, UNIT]",
            ));
        }
        Ok(Self { mu, lambda })
    }

    /// Favorable evidence degree `mu in [0, UNIT]`.
    #[must_use]
    pub const fn mu(self) -> i64 {
        self.mu
    }

    /// Unfavorable evidence degree `lambda in [0, UNIT]`.
    #[must_use]
    pub const fn lambda(self) -> i64 {
        self.lambda
    }

    /// Certainty coordinate `G_c = mu - lambda` in `[-UNIT, UNIT]`.
    #[must_use]
    pub const fn certainty_degree(self) -> i64 {
        self.mu - self.lambda
    }

    /// Contradiction coordinate `G_ct = mu + lambda - UNIT` in `[-UNIT, UNIT]`.
    #[must_use]
    pub const fn contradiction_degree(self) -> i64 {
        self.mu + self.lambda - UNIT
    }

    /// Returns `true` iff contradiction exceeds zero (`mu + lambda > UNIT`).
    #[must_use]
    pub const fn is_overdetermined(self) -> bool {
        self.contradiction_degree() > 0
    }

    /// Returns `true` iff total evidence stays below saturation (`mu + lambda < UNIT`).
    #[must_use]
    pub const fn is_underdetermined(self) -> bool {
        self.contradiction_degree() < 0
    }

    /// Classifies `LPA2v` coordinates `(mu, lambda)` into [`Lpa2vProjection`] under thresholds in
    /// `[0, UNIT]`, enforcing `g_ct >= contradiction_threshold && g_ct > 0` for `Both` and never
    /// letting any `g_ct > 0` state resolve as `True`, `False`, or `PureGap`.
    pub const fn project_lpa2v(
        self,
        certainty_threshold: i64,
        contradiction_threshold: i64,
    ) -> Result<Lpa2vProjection, MathError> {
        if certainty_threshold < 0
            || certainty_threshold > UNIT
            || contradiction_threshold < 0
            || contradiction_threshold > UNIT
        {
            return Err(MathError::InvalidDomain(
                "LPA2v projection thresholds must lie in [0, UNIT]",
            ));
        }

        let g_ct = self.contradiction_degree();
        let g_c = self.certainty_degree();

        if g_ct >= contradiction_threshold && g_ct > 0 {
            Ok(Lpa2vProjection::Both)
        } else if g_ct > 0 {
            Ok(Lpa2vProjection::SubThresholdOverdetermined)
        } else if g_c >= certainty_threshold && g_c > 0 {
            Ok(Lpa2vProjection::True)
        } else if g_c <= -certainty_threshold && g_c < 0 {
            Ok(Lpa2vProjection::False)
        } else if g_c == 0 && g_ct == 0 {
            Ok(Lpa2vProjection::SaturatedTie)
        } else if self.mu > 0 && self.lambda > 0 {
            Ok(Lpa2vProjection::BilateralUnderdetermined)
        } else {
            Ok(Lpa2vProjection::PureGap)
        }
    }

    /// Projects `LPA2v` coordinates onto `(FdeState, LocalConsistency)` via [`Self::project_lpa2v`].
    pub const fn project_fde(
        self,
        certainty_threshold: i64,
        contradiction_threshold: i64,
    ) -> Result<(FdeState, LocalConsistency), MathError> {
        match self.project_lpa2v(certainty_threshold, contradiction_threshold) {
            Ok(proj) => Ok(proj.to_fde_pair()),
            Err(err) => Err(err),
        }
    }

    /// Projects `LPA2v` coordinates into a pre-decisional [`Filter1Claim`] with explicit polarity:
    /// `True` seals `Known(affirmative_value)`, `False` seals `Known(neg)` only when `negative_value`
    /// is explicitly supplied (otherwise quarantine `ApplicableUnknown` + `Contested`), and all
    /// overdetermined, tied, or gap states remain unsealable.
    pub const fn to_filter1_claim_polarized(
        self,
        affirmative_value: i64,
        negative_value: Option<i64>,
        certainty_threshold: i64,
        contradiction_threshold: i64,
    ) -> Result<Filter1Claim, MathError> {
        let proj = match self.project_lpa2v(certainty_threshold, contradiction_threshold) {
            Ok(proj) => proj,
            Err(err) => return Err(err),
        };
        let claim = match proj {
            Lpa2vProjection::True => Filter1Claim::new(
                CoddValue::Known(affirmative_value),
                FdeState::True,
                LocalConsistency::Consistent,
            ),
            Lpa2vProjection::False => match negative_value {
                Some(neg) => Filter1Claim::new(
                    CoddValue::Known(neg),
                    FdeState::False,
                    LocalConsistency::Consistent,
                ),
                None => Filter1Claim::new(
                    CoddValue::ApplicableUnknown,
                    FdeState::False,
                    LocalConsistency::Contested,
                ),
            },
            Lpa2vProjection::Both | Lpa2vProjection::SubThresholdOverdetermined => Filter1Claim::new(
                CoddValue::ApplicableUnknown,
                FdeState::Both,
                LocalConsistency::Contested,
            ),
            Lpa2vProjection::SaturatedTie | Lpa2vProjection::BilateralUnderdetermined => {
                Filter1Claim::new(
                    CoddValue::ApplicableUnknown,
                    FdeState::Neither,
                    LocalConsistency::Contested,
                )
            }
            Lpa2vProjection::PureGap => Filter1Claim::new(
                CoddValue::ApplicableUnknown,
                FdeState::Neither,
                LocalConsistency::Consistent,
            ),
        };
        Ok(claim)
    }

    /// Projects `LPA2v` coordinates into a pre-decisional [`Filter1Claim`], sealing
    /// `Known(affirmative_value)` strictly on [`Lpa2vProjection::True`] (refutations without an
    /// explicit negative witness remain quarantined rather than wrapping an affirmative payload).
    pub const fn to_filter1_claim(
        self,
        affirmative_value: i64,
        certainty_threshold: i64,
        contradiction_threshold: i64,
    ) -> Result<Filter1Claim, MathError> {
        self.to_filter1_claim_polarized(
            affirmative_value,
            None,
            certainty_threshold,
            contradiction_threshold,
        )
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn fde_info_join_forms_lattice_and_preserves_not_askable() {
        assert_eq!(FdeState::True.info_join(FdeState::False), FdeState::Both);
        assert_eq!(FdeState::Neither.info_join(FdeState::True), FdeState::True);
        assert_eq!(FdeState::Both.negate(), FdeState::Both);
        assert_eq!(FdeState::Neither.negate(), FdeState::Neither);
        assert_eq!(FdeState::True.truth_meet(FdeState::False), FdeState::False);
        assert_eq!(FdeState::Neither.truth_join(FdeState::Both), FdeState::True);

        let excluded = Filter1Claim::new(
            CoddValue::NotAskable,
            FdeState::Neither,
            LocalConsistency::Consistent,
        );
        let measured = Filter1Claim::new(
            CoddValue::Known(500_000),
            FdeState::True,
            LocalConsistency::Consistent,
        );
        let merged_excluded = excluded.merge_claim(measured);
        assert_eq!(merged_excluded.value, CoddValue::NotAskable);
        assert_eq!(merged_excluded.fde, FdeState::Both);
        assert_eq!(merged_excluded.consistency, LocalConsistency::Contested);
        assert!(!merged_excluded.can_seal());

        // C1-a: Known(100, True, Consistent) U (ApplicableUnknown, Neither, Consistent) preserves Known(100)
        let c1_a = Filter1Claim::new(
            CoddValue::Known(100),
            FdeState::True,
            LocalConsistency::Consistent,
        )
        .merge_claim(Filter1Claim::new(
            CoddValue::ApplicableUnknown,
            FdeState::Neither,
            LocalConsistency::Consistent,
        ));
        assert_eq!(
            c1_a,
            Filter1Claim::new(
                CoddValue::Known(100),
                FdeState::True,
                LocalConsistency::Consistent
            )
        );
        assert!(c1_a.can_seal());

        // C1-b: NotAskable + (ApplicableUnknown, Both, Contested) retains Both + Contested (1A-tight)
        let c1_b = excluded.merge_claim(Filter1Claim::new(
            CoddValue::ApplicableUnknown,
            FdeState::Both,
            LocalConsistency::Contested,
        ));
        assert_eq!(
            c1_b,
            Filter1Claim::new(
                CoddValue::NotAskable,
                FdeState::Both,
                LocalConsistency::Contested
            )
        );
        assert!(!c1_b.can_seal());
    }

    #[test]
    fn filter1_claim_blocks_gaps_gluts_and_discrepant_knowns() {
        let a = Filter1Claim::new(
            CoddValue::Known(700_000),
            FdeState::True,
            LocalConsistency::Consistent,
        );
        let a_same = Filter1Claim::new(
            CoddValue::Known(700_000),
            FdeState::True,
            LocalConsistency::Consistent,
        );
        assert!(a.merge_claim(a_same).can_seal());

        let b_diff = Filter1Claim::new(
            CoddValue::Known(500_000),
            FdeState::True,
            LocalConsistency::Consistent,
        );
        let conflict = a.merge_claim(b_diff);
        assert_eq!(conflict.fde, FdeState::Both);
        assert_eq!(conflict.consistency, LocalConsistency::Contested);
        assert!(!conflict.can_seal());

        let gap = Filter1Claim::new(
            CoddValue::ApplicableUnknown,
            FdeState::Neither,
            LocalConsistency::Consistent,
        );
        assert!(!gap.can_seal());

        let sample = [
            Filter1Claim::new(
                CoddValue::NotAskable,
                FdeState::Neither,
                LocalConsistency::Consistent,
            ),
            a,
            b_diff,
            gap,
            Filter1Claim::new(
                CoddValue::Inapplicable,
                FdeState::False,
                LocalConsistency::Contested,
            ),
        ];
        for &x in &sample {
            assert_eq!(x.merge_claim(x).value, x.value);
            for &y in &sample {
                assert_eq!(x.merge_claim(y), y.merge_claim(x));
                for &z in &sample {
                    assert_eq!(
                        x.merge_claim(y).merge_claim(z),
                        x.merge_claim(y.merge_claim(z))
                    );
                }
            }
        }
    }

    #[test]
    fn lpa2v_coordinates_stay_bounded_and_separate_certainty_from_contradiction() {
        let conflict = AnnotatedEvidence::new(900_000, 800_000).expect("valid");
        assert_eq!(conflict.certainty_degree(), 100_000);
        assert_eq!(conflict.contradiction_degree(), 700_000);
        assert!(conflict.is_overdetermined());
        assert!(!conflict.is_underdetermined());

        let gap = AnnotatedEvidence::new(200_000, 100_000).expect("valid");
        assert_eq!(gap.certainty_degree(), 100_000);
        assert_eq!(gap.contradiction_degree(), -700_000);
        assert!(gap.is_underdetermined());

        assert!(matches!(
            AnnotatedEvidence::new(UNIT + 1, 0),
            Err(MathError::InvalidDomain(_))
        ));
        assert!(matches!(
            AnnotatedEvidence::new(0, -1),
            Err(MathError::InvalidDomain(_))
        ));
    }

    #[test]
    fn filter1_claim_global_aci_including_non_canonical_glut_and_not_askable() {
        let non_canonical_glut = Filter1Claim::new(
            CoddValue::Known(100),
            FdeState::Both,
            LocalConsistency::Consistent,
        );
        assert_eq!(non_canonical_glut.merge_claim(non_canonical_glut), non_canonical_glut);
        assert!(!non_canonical_glut.can_seal());

        let non_canonical_excluded = Filter1Claim::new(
            CoddValue::NotAskable,
            FdeState::True,
            LocalConsistency::Contested,
        );
        assert_eq!(
            non_canonical_excluded.merge_claim(non_canonical_excluded),
            non_canonical_excluded
        );
        assert!(!non_canonical_excluded.can_seal());

        let values = [
            CoddValue::Known(100),
            CoddValue::Known(200),
            CoddValue::ApplicableUnknown,
            CoddValue::Inapplicable,
            CoddValue::NotAskable,
        ];
        let fdes = [
            FdeState::Neither,
            FdeState::True,
            FdeState::False,
            FdeState::Both,
        ];
        let consistencies = [LocalConsistency::Consistent, LocalConsistency::Contested];

        let mut universe = [Filter1Claim::new(
            CoddValue::NotAskable,
            FdeState::Neither,
            LocalConsistency::Consistent,
        ); 40];
        let mut idx = 0;
        for &v in &values {
            for &f in &fdes {
                for &c in &consistencies {
                    universe[idx] = Filter1Claim::new(v, f, c);
                    idx += 1;
                }
            }
        }

        for &x in &universe {
            assert_eq!(x.merge_claim(x), x);
            for &y in &universe {
                let merged = x.merge_claim(y);
                assert_eq!(merged, y.merge_claim(x));
                if !x.can_seal() && !y.can_seal() {
                    assert!(
                        !merged.can_seal(),
                        "merge fabricated sealability from unsealable inputs: {:?} U {:?} -> {:?}",
                        x,
                        y,
                        merged
                    );
                }
                for &z in &universe {
                    assert_eq!(
                        merged.merge_claim(z),
                        x.merge_claim(y.merge_claim(z))
                    );
                }
            }
        }
    }

    #[test]
    fn lpa2v_projection_covers_all_four_quadrants_and_filter1_sealing() {
        let c_thresh = 300_000;
        let ct_thresh = 200_000;

        // Quadrant 1: True (G_c = 700_000 >= 300_000, G_ct = -100_000 <= 200_000)
        let ev_true = AnnotatedEvidence::new(800_000, 100_000).expect("valid");
        assert_eq!(
            ev_true.project_lpa2v(c_thresh, ct_thresh),
            Ok(Lpa2vProjection::True)
        );
        assert_eq!(
            ev_true.project_fde(c_thresh, ct_thresh),
            Ok((FdeState::True, LocalConsistency::Consistent))
        );
        let claim_true = ev_true.to_filter1_claim(42, c_thresh, ct_thresh).expect("valid");
        assert_eq!(
            claim_true,
            Filter1Claim::new(
                CoddValue::Known(42),
                FdeState::True,
                LocalConsistency::Consistent
            )
        );
        assert!(claim_true.can_seal());

        // Quadrant 2: False (G_c = -700_000 <= -300_000, G_ct = -100_000 <= 200_000)
        // Without explicit negative witness, `to_filter1_claim` does NOT wrap affirmative payload 42.
        let ev_false = AnnotatedEvidence::new(100_000, 800_000).expect("valid");
        assert_eq!(
            ev_false.project_lpa2v(c_thresh, ct_thresh),
            Ok(Lpa2vProjection::False)
        );
        assert_eq!(
            ev_false.project_fde(c_thresh, ct_thresh),
            Ok((FdeState::False, LocalConsistency::Consistent))
        );
        let claim_false_unpolarized = ev_false.to_filter1_claim(42, c_thresh, ct_thresh).expect("valid");
        assert_eq!(
            claim_false_unpolarized,
            Filter1Claim::new(
                CoddValue::ApplicableUnknown,
                FdeState::False,
                LocalConsistency::Contested
            )
        );
        assert!(!claim_false_unpolarized.can_seal());

        let claim_false_polarized = ev_false
            .to_filter1_claim_polarized(42, Some(-42), c_thresh, ct_thresh)
            .expect("valid");
        assert_eq!(
            claim_false_polarized,
            Filter1Claim::new(
                CoddValue::Known(-42),
                FdeState::False,
                LocalConsistency::Consistent
            )
        );
        assert!(claim_false_polarized.can_seal());

        // Quadrant 3: Both / glut (G_ct = 500_000 >= 200_000, even when G_c = 500_000 >= 300_000)
        let ev_both_pos = AnnotatedEvidence::new(1_000_000, 500_000).expect("valid");
        assert_eq!(
            ev_both_pos.project_lpa2v(c_thresh, ct_thresh),
            Ok(Lpa2vProjection::Both)
        );
        assert_eq!(
            ev_both_pos.project_fde(c_thresh, ct_thresh),
            Ok((FdeState::Both, LocalConsistency::Contested))
        );
        let claim_both_pos = ev_both_pos
            .to_filter1_claim(42, c_thresh, ct_thresh)
            .expect("valid");
        assert_eq!(
            claim_both_pos,
            Filter1Claim::new(
                CoddValue::ApplicableUnknown,
                FdeState::Both,
                LocalConsistency::Contested
            )
        );
        assert!(!claim_both_pos.can_seal());

        // Sub-threshold overdetermined (0 < G_ct = 100_000 < 200_000): unsealable & distinct
        let ev_sub = AnnotatedEvidence::new(550_000, 550_000).expect("valid");
        assert_eq!(
            ev_sub.project_lpa2v(c_thresh, ct_thresh),
            Ok(Lpa2vProjection::SubThresholdOverdetermined)
        );
        assert_eq!(
            ev_sub.project_fde(c_thresh, ct_thresh),
            Ok((FdeState::Both, LocalConsistency::Contested))
        );
        assert!(!ev_sub
            .to_filter1_claim(42, c_thresh, ct_thresh)
            .expect("valid")
            .can_seal());

        // Quadrant 4a: Bilateral underdetermined (mu = 200_000 > 0, lam = 100_000 > 0)
        let ev_bilat = AnnotatedEvidence::new(200_000, 100_000).expect("valid");
        assert_eq!(
            ev_bilat.project_lpa2v(c_thresh, ct_thresh),
            Ok(Lpa2vProjection::BilateralUnderdetermined)
        );
        assert_eq!(
            ev_bilat.project_fde(c_thresh, ct_thresh),
            Ok((FdeState::Neither, LocalConsistency::Contested))
        );
        assert!(!ev_bilat
            .to_filter1_claim(42, c_thresh, ct_thresh)
            .expect("valid")
            .can_seal());

        // Quadrant 4b: Pure gap (mu = 200_000, lam = 0 -> (Neither, Consistent), !can_seal())
        let ev_pure = AnnotatedEvidence::new(200_000, 0).expect("valid");
        assert_eq!(
            ev_pure.project_lpa2v(c_thresh, ct_thresh),
            Ok(Lpa2vProjection::PureGap)
        );
        assert_eq!(
            ev_pure.project_fde(c_thresh, ct_thresh),
            Ok((FdeState::Neither, LocalConsistency::Consistent))
        );
        assert!(!ev_pure
            .to_filter1_claim(42, c_thresh, ct_thresh)
            .expect("valid")
            .can_seal());
    }

    #[test]
    fn lpa2v_projection_validates_thresholds_and_boundary_invariants() {
        let ev = AnnotatedEvidence::new(600_000, 200_000).expect("valid");
        for (c, ct) in [
            (-1, 0),
            (UNIT + 1, 0),
            (0, -1),
            (0, UNIT + 1),
        ] {
            assert!(matches!(
                ev.project_lpa2v(c, ct),
                Err(MathError::InvalidDomain(_))
            ));
            assert!(matches!(
                ev.project_fde(c, ct),
                Err(MathError::InvalidDomain(_))
            ));
            assert!(matches!(
                ev.to_filter1_claim(10, c, ct),
                Err(MathError::InvalidDomain(_))
            ));
            assert!(matches!(
                ev.to_filter1_claim_polarized(10, Some(-10), c, ct),
                Err(MathError::InvalidDomain(_))
            ));
        }

        // 5B separation at G_c = 0: PureGap vs BilateralUnderdetermined vs SaturatedTie
        let zero_zero = AnnotatedEvidence::new(0, 0).expect("valid");
        assert_eq!(zero_zero.project_lpa2v(0, 0), Ok(Lpa2vProjection::PureGap));
        assert_eq!(
            zero_zero.project_fde(0, 0),
            Ok((FdeState::Neither, LocalConsistency::Consistent))
        );
        assert!(!zero_zero.to_filter1_claim(7, 0, 0).expect("valid").can_seal());

        let bilat_tie = AnnotatedEvidence::new(200_000, 200_000).expect("valid");
        assert_eq!(
            bilat_tie.project_lpa2v(0, 0),
            Ok(Lpa2vProjection::BilateralUnderdetermined)
        );
        assert_eq!(
            bilat_tie.project_fde(0, 0),
            Ok((FdeState::Neither, LocalConsistency::Contested))
        );
        assert!(!bilat_tie.to_filter1_claim(7, 0, 0).expect("valid").can_seal());

        let sat_tie = AnnotatedEvidence::new(500_000, 500_000).expect("valid");
        assert_eq!(sat_tie.project_lpa2v(0, 0), Ok(Lpa2vProjection::SaturatedTie));
        assert_eq!(
            sat_tie.project_fde(0, 0),
            Ok((FdeState::Neither, LocalConsistency::Contested))
        );
        assert!(!sat_tie.to_filter1_claim(7, 0, 0).expect("valid").can_seal());

        // 3A boundary: Both is reachable at contradiction_threshold = UNIT, while (UNIT, 0) at ct = 0 stays True
        let max_glut = AnnotatedEvidence::new(UNIT, UNIT).expect("valid");
        assert_eq!(max_glut.project_lpa2v(0, UNIT), Ok(Lpa2vProjection::Both));
        let pure_pos = AnnotatedEvidence::new(UNIT, 0).expect("valid");
        assert_eq!(pure_pos.project_lpa2v(UNIT, 0), Ok(Lpa2vProjection::True));

        // 2B-ii + 3A: (500_001, 500_000) has G_ct = 1 > 0 -> Both at ct=1, SubThresholdOverdetermined at ct=2
        let pos_over = AnnotatedEvidence::new(500_001, 500_000).expect("valid");
        assert_eq!(pos_over.project_lpa2v(0, 1), Ok(Lpa2vProjection::Both));
        assert_eq!(
            pos_over.project_lpa2v(0, 2),
            Ok(Lpa2vProjection::SubThresholdOverdetermined)
        );
        assert!(!pos_over.to_filter1_claim(7, 0, 2).expect("valid").can_seal());

        // Strictly consistent sub-saturated asymmetry (G_ct = -1 <= 0) resolves cleanly
        let pos_clean = AnnotatedEvidence::new(500_000, 499_999).expect("valid");
        assert_eq!(pos_clean.project_lpa2v(0, 1), Ok(Lpa2vProjection::True));
        let neg_clean = AnnotatedEvidence::new(499_999, 500_000).expect("valid");
        assert_eq!(neg_clean.project_lpa2v(0, 1), Ok(Lpa2vProjection::False));

        // Exhaustive grid check: any G_ct > 0 never seals and routes to Both / SubThresholdOverdetermined
        for mu in [0, 300_000, 500_000, 550_000, 700_000, UNIT] {
            for lam in [0, 300_000, 500_000, 550_000, 700_000, UNIT] {
                let sample = AnnotatedEvidence::new(mu, lam).expect("valid");
                for ct in [0, 200_000, 500_000, UNIT] {
                    for c in [0, 200_000, UNIT] {
                        let proj = sample.project_lpa2v(c, ct).expect("valid");
                        let claim = sample.to_filter1_claim(99, c, ct).expect("valid");
                        let pol = sample
                            .to_filter1_claim_polarized(99, Some(-99), c, ct)
                            .expect("valid");
                        if sample.contradiction_degree() >= ct && sample.contradiction_degree() > 0 {
                            assert_eq!(proj, Lpa2vProjection::Both);
                        } else if sample.contradiction_degree() > 0 {
                            assert_eq!(proj, Lpa2vProjection::SubThresholdOverdetermined);
                        }
                        if sample.contradiction_degree() > 0 {
                            assert_eq!(claim.fde, FdeState::Both);
                            assert_eq!(claim.consistency, LocalConsistency::Contested);
                            assert_eq!(claim.value, CoddValue::ApplicableUnknown);
                            assert!(!claim.can_seal());
                            assert!(!pol.can_seal());
                        }
                    }
                }
            }
        }
    }

    #[test]
    fn fde_gap_canonicalization_and_lpa2v_boundaries() {
        assert!(FdeState::Neither.is_gap());
        assert!(!FdeState::True.is_gap());
        assert!(!FdeState::False.is_gap());
        assert!(!FdeState::Both.is_gap());

        let na_gap = Filter1Claim::new(
            CoddValue::NotAskable,
            FdeState::Neither,
            LocalConsistency::Consistent,
        );
        assert_eq!(na_gap.canonicalize(), na_gap);

        let na_true = Filter1Claim::new(
            CoddValue::NotAskable,
            FdeState::True,
            LocalConsistency::Consistent,
        );
        assert_eq!(
            na_true.canonicalize(),
            Filter1Claim::new(
                CoddValue::NotAskable,
                FdeState::Both,
                LocalConsistency::Contested
            )
        );

        let known_both = Filter1Claim::new(
            CoddValue::Known(7),
            FdeState::Both,
            LocalConsistency::Consistent,
        );
        assert_eq!(
            known_both.canonicalize(),
            Filter1Claim::new(
                CoddValue::ApplicableUnknown,
                FdeState::Both,
                LocalConsistency::Contested
            )
        );

        let known_gap = Filter1Claim::new(
            CoddValue::Known(7),
            FdeState::Neither,
            LocalConsistency::Consistent,
        );
        let known_true = Filter1Claim::new(
            CoddValue::Known(7),
            FdeState::True,
            LocalConsistency::Consistent,
        );
        assert_eq!(
            known_gap.canonicalize(),
            Filter1Claim::new(
                CoddValue::Known(7),
                FdeState::Neither,
                LocalConsistency::Contested
            )
        );
        assert!(!known_gap.merge_claim(known_true).can_seal());

        let app_true = Filter1Claim::new(
            CoddValue::ApplicableUnknown,
            FdeState::True,
            LocalConsistency::Consistent,
        );
        let app_false = Filter1Claim::new(
            CoddValue::ApplicableUnknown,
            FdeState::False,
            LocalConsistency::Consistent,
        );
        assert_eq!(
            app_true.canonicalize(),
            Filter1Claim::new(
                CoddValue::ApplicableUnknown,
                FdeState::True,
                LocalConsistency::Contested
            )
        );
        assert_eq!(
            app_false.canonicalize(),
            Filter1Claim::new(
                CoddValue::ApplicableUnknown,
                FdeState::False,
                LocalConsistency::Contested
            )
        );
        assert!(!app_true.merge_claim(known_true).can_seal());

        let ev = AnnotatedEvidence::new(600_000, 200_000).expect("valid");
        assert_eq!(ev.mu(), 600_000);
        assert_eq!(ev.lambda(), 200_000);

        let sat = AnnotatedEvidence::new(500_000, 500_000).expect("valid");
        assert_eq!(sat.contradiction_degree(), 0);
        assert!(!sat.is_overdetermined());
        assert!(!sat.is_underdetermined());

        let sub_neg = AnnotatedEvidence::new(100_000, 200_000).expect("valid");
        assert_eq!(
            sub_neg.project_lpa2v(500_000, 500_000),
            Ok(Lpa2vProjection::BilateralUnderdetermined)
        );

        let pure_gap = AnnotatedEvidence::new(0, 100_000).expect("valid");
        assert_eq!(
            pure_gap.project_lpa2v(500_000, 500_000),
            Ok(Lpa2vProjection::PureGap)
        );
    }
}
