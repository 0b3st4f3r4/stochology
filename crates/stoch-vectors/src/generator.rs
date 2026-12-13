//! The coverage corpus: the vectors the fixture must not lose.
//!
//! `01-funcionalidades.md` §6.3 states the minimum coverage of the normative
//! fixture: every regime, every verdict, every quarantine slot, one collapse per
//! guard site, the four binding-axis outcomes, the licensed equality boundaries
//! (`L == C < U`, `L < C == U`), the equality of the two latencies, absorption, the
//! truncating probe and its underflow. This module *generates* a corpus that
//! declares those cases, and then *verifies* the corpus by running it and
//! reading the census off the answers — not off the declarations.
//!
//! That split is the point. A generator whose coverage claim is read from its own
//! labels proves nothing; here the census is computed from the canonical lines
//! the core returned, so a case that drifts into another branch shows up as a
//! missing item and the test fails.

use crate::fixture;
use crate::schema::{self, Row, C_ABSORBED, C_BASIN, C_BASIN_UNVERIFIED, C_C, C_EPI, C_EXPECT_BINDING, C_EXPECT_CAUSE,
    C_EXPECT_CONSTRAINT, C_EXPECT_ERROR, C_EXPECT_FRACTION, C_EXPECT_REASON, C_EXPECT_VARIANT,
    C_EXPECT_VERDICT, C_FN, C_GOV, C_GOV_CORRUPT, C_GOV_FLOOR, C_INSTRUMENT, C_L,
    C_LETHAL_OMISSION, C_M_EPI, C_M_GOV, C_M_VITAL,
    C_MISSING_SLOT, C_PROPOSITION, C_R, C_REOPEN_SEALED, C_REVERSIBLE, C_SITE, C_STEP_INDEX,
    C_TAPE, C_TTR, C_TTS, C_U, C_VITAL, C_VITAL_FLOOR, FN_ACCEPT, FN_DIAGNOSE, FN_SEAL,
    FN_STEP};

/// A generated case: the row, and the §6.3 item it exists to discharge.
#[derive(Clone, Debug)]
pub struct Case {
    pub id: &'static str,
    pub covers: &'static str,
    pub row: Row,
}

#[derive(Clone, Copy)]
enum RowKind {
    Step(i64, i64, i64),
    Seal(i64, i64, i64),
    Accept {
        epi: i64,
        vital: i64,
        gov: i64,
        margin: i64,
        site: i64,
        proposition: i64,
        step_index: i64,
    },
    Diagnose {
        epi: i64,
        vital: i64,
        gov: i64,
        absorbed: bool,
        r: i64,
    },
}

struct CaseSpec {
    id: &'static str,
    covers: &'static str,
    kind: RowKind,
    overrides: &'static [(usize, i64)],
}

const CASE_SPECS: &[CaseSpec] = &[
    // ---- step: the six regimes ----
    CaseSpec {
        id: "g01",
        covers: "BufferedAction",
        kind: RowKind::Step(200, 400, 120),
        overrides: &[(C_EXPECT_VARIANT, 0)],
    },
    // Truncating probe: 2 * SCALE / 3 floors to 666_666.
    CaseSpec {
        id: "g02",
        covers: "ReversibleFractionalProbe, truncation",
        kind: RowKind::Step(0, 3, 1),
        overrides: &[(C_EXPECT_VARIANT, 1), (C_EXPECT_FRACTION, 666_666)],
    },
    // Exact division at a quarter of the interval: 250_000.
    CaseSpec {
        id: "g03",
        covers: "ReversibleFractionalProbe, exact division",
        kind: RowKind::Step(100, 500, 400),
        overrides: &[(C_EXPECT_VARIANT, 1), (C_EXPECT_FRACTION, 250_000)],
    },
    CaseSpec {
        id: "g04",
        covers: "BufferedAction below the interval",
        kind: RowKind::Step(700, 900, 600),
        overrides: &[(C_EXPECT_VARIANT, 0)],
    },
    CaseSpec {
        id: "g05",
        covers: "InwardAction/VitalFloor",
        kind: RowKind::Step(200, 400, 120),
        overrides: &[(C_VITAL_FLOOR, 1), (C_EXPECT_VARIANT, 2), (C_EXPECT_CONSTRAINT, 0)],
    },
    CaseSpec {
        id: "g06",
        covers: "InwardAction/GovernanceFloor",
        kind: RowKind::Step(200, 400, 120),
        overrides: &[(C_GOV_FLOOR, 1), (C_EXPECT_VARIANT, 2), (C_EXPECT_CONSTRAINT, 1)],
    },
    // ---- step: quarantine, one case per slot ----
    CaseSpec { id: "g07", covers: "Quarantine, one per guard site", kind: RowKind::Step(200, 400, 120), overrides: &[(C_INSTRUMENT, 1), (C_MISSING_SLOT, 1), (C_EXPECT_VARIANT, 3)] },
    CaseSpec { id: "g08", covers: "Quarantine, one per guard site", kind: RowKind::Step(200, 400, 120), overrides: &[(C_INSTRUMENT, 1), (C_MISSING_SLOT, 2), (C_EXPECT_VARIANT, 3)] },
    CaseSpec { id: "g09", covers: "Quarantine, one per guard site", kind: RowKind::Step(200, 400, 120), overrides: &[(C_INSTRUMENT, 1), (C_MISSING_SLOT, 3), (C_EXPECT_VARIANT, 3)] },
    CaseSpec { id: "g10", covers: "Quarantine, one per guard site", kind: RowKind::Step(200, 400, 120), overrides: &[(C_INSTRUMENT, 1), (C_MISSING_SLOT, 4), (C_EXPECT_VARIANT, 3)] },
    CaseSpec { id: "g11", covers: "Quarantine, one per guard site", kind: RowKind::Step(200, 400, 120), overrides: &[(C_INSTRUMENT, 1), (C_MISSING_SLOT, 5), (C_EXPECT_VARIANT, 3)] },
    CaseSpec { id: "g12", covers: "Quarantine, one per guard site", kind: RowKind::Step(200, 400, 120), overrides: &[(C_INSTRUMENT, 1), (C_MISSING_SLOT, 6), (C_EXPECT_VARIANT, 3)] },
    CaseSpec { id: "g13", covers: "Quarantine, one per guard site", kind: RowKind::Step(200, 400, 120), overrides: &[(C_INSTRUMENT, 1), (C_MISSING_SLOT, 7), (C_EXPECT_VARIANT, 3)] },
    // ---- step: the halts (survival, channel, refused probe, joint survival+channel, lethal omission) and no-action ----
    CaseSpec {
        id: "g14",
        covers: "AlgedonicHalt/SurvivalLatency",
        kind: RowKind::Step(300, 500, 120),
        overrides: &[(C_TTS, 5), (C_TTR, 10), (C_EXPECT_VARIANT, 4), (C_EXPECT_CAUSE, 0)],
    },
    CaseSpec {
        id: "g15",
        covers: "AlgedonicHalt/GovernanceChannel",
        kind: RowKind::Step(200, 400, 120),
        overrides: &[(C_GOV_CORRUPT, 1), (C_EXPECT_VARIANT, 4), (C_EXPECT_CAUSE, 1)],
    },
    CaseSpec {
        id: "g16",
        covers: "AlgedonicHalt/IrreversibleProbeRefused",
        kind: RowKind::Step(200, 400, 300),
        overrides: &[(C_REVERSIBLE, 0), (C_EXPECT_VARIANT, 4), (C_EXPECT_CAUSE, 2)],
    },
    CaseSpec {
        id: "g49",
        covers: "AlgedonicHalt/SurvivalAndGovernance",
        kind: RowKind::Step(200, 400, 120),
        overrides: &[(C_TTS, 5), (C_TTR, 10), (C_GOV_CORRUPT, 1), (C_EXPECT_VARIANT, 4), (C_EXPECT_CAUSE, 3)],
    },
    CaseSpec {
        id: "g50",
        covers: "AlgedonicHalt/LethalOmissionImpasse",
        kind: RowKind::Step(200, 400, 300),
        overrides: &[(C_REVERSIBLE, 0), (C_LETHAL_OMISSION, 1), (C_EXPECT_VARIANT, 4), (C_EXPECT_CAUSE, 4)],
    },
    CaseSpec {
        id: "g17",
        covers: "NoAction (U < C)",
        kind: RowKind::Step(50, 100, 200),
        overrides: &[(C_EXPECT_VARIANT, 5)],
    },
    // ---- step: the ordering questions and the licensed equality boundaries ----
    CaseSpec {
        id: "g18",
        covers: "question order: survival latency before quarantine",
        kind: RowKind::Step(300, 500, 120),
        overrides: &[(C_INSTRUMENT, 1), (C_MISSING_SLOT, 2), (C_TTS, 5), (C_TTR, 10), (C_EXPECT_VARIANT, 4), (C_EXPECT_CAUSE, 0)],
    },
    CaseSpec {
        id: "g19",
        covers: "question order: corruption before floors",
        kind: RowKind::Step(200, 400, 120),
        overrides: &[(C_GOV_CORRUPT, 1), (C_VITAL_FLOOR, 1), (C_EXPECT_VARIANT, 4), (C_EXPECT_CAUSE, 1)],
    },
    CaseSpec {
        id: "g20",
        covers: "TTS == TTR halts with SurvivalLatency",
        kind: RowKind::Step(200, 400, 120),
        overrides: &[(C_TTS, 10), (C_TTR, 10), (C_EXPECT_VARIANT, 4), (C_EXPECT_CAUSE, 0)],
    },
    CaseSpec {
        id: "g53",
        covers: "basin_unverified quarantines at T7 before cost test",
        kind: RowKind::Step(200, 400, 120),
        overrides: &[(C_MISSING_SLOT, 7), (C_BASIN_UNVERIFIED, 1), (C_EXPECT_VARIANT, 3)],
    },
    CaseSpec {
        id: "g54",
        covers: "lethal_omission escalates unconditionally with U < C",
        kind: RowKind::Step(50, 100, 200),
        overrides: &[(C_LETHAL_OMISSION, 1), (C_EXPECT_VARIANT, 4), (C_EXPECT_CAUSE, 4)],
    },
    CaseSpec {
        id: "g21",
        covers: "L == C < U licenses BufferedAction",
        kind: RowKind::Step(200, 400, 200),
        overrides: &[(C_EXPECT_VARIANT, 0)],
    },
    CaseSpec {
        id: "g22",
        covers: "L < C == U licenses NoAction",
        kind: RowKind::Step(200, 400, 400),
        overrides: &[(C_EXPECT_VARIANT, 5)],
    },
    CaseSpec {
        id: "g23",
        covers: "probe underflow",
        kind: RowKind::Step(0, 1_000_000_000, 999_999_999),
        overrides: &[(C_EXPECT_ERROR, -9)],
    },
    // ---- seal: the skeleton refusals reachable from the fixture's domain ----
    CaseSpec { id: "g24", covers: "seal accepts", kind: RowKind::Seal(200, 400, 120), overrides: &[] },
    CaseSpec { id: "g25", covers: "seal/Uattested tape", kind: RowKind::Seal(200, 400, 120), overrides: &[(C_TAPE, 0), (C_EXPECT_ERROR, -7)] },
    CaseSpec { id: "g26", covers: "seal/missing extent", kind: RowKind::Seal(200, 400, 120), overrides: &[(C_L, -1), (C_EXPECT_ERROR, -6)] },
    CaseSpec { id: "g27", covers: "seal/negative reserve", kind: RowKind::Seal(200, 400, 120), overrides: &[(C_R, -2), (C_EXPECT_ERROR, -4)] },
    CaseSpec { id: "g28", covers: "seal/inverted bounds", kind: RowKind::Seal(400, 200, 120), overrides: &[(C_EXPECT_ERROR, -2)] },
    CaseSpec { id: "g29", covers: "seal/non-positive capacity", kind: RowKind::Seal(200, 400, 0), overrides: &[(C_EXPECT_ERROR, -3)] },
    // ---- accept: the four verdicts ----
    CaseSpec {
        id: "g30",
        covers: "Verdict/Interior",
        kind: RowKind::Accept { epi: 1, vital: 1, gov: 1, margin: 500_000, site: 0, proposition: -1, step_index: -1 },
        overrides: &[(C_EXPECT_VERDICT, 0)],
    },
    CaseSpec {
        id: "g31",
        covers: "Verdict/Boundary",
        kind: RowKind::Accept { epi: 1, vital: 1, gov: 1, margin: 101_000, site: 4, proposition: -1, step_index: -1 },
        overrides: &[(C_EXPECT_VERDICT, 1)],
    },
    CaseSpec { id: "g32", covers: "Verdict/Collapse, one per guard site", kind: RowKind::Accept { epi: 1, vital: 1, gov: 1, margin: 50_000, site: 1, proposition: 1, step_index: 3 }, overrides: &[(C_EXPECT_VERDICT, 2)] },
    CaseSpec { id: "g33", covers: "Verdict/Collapse, one per guard site", kind: RowKind::Accept { epi: 1, vital: 1, gov: 1, margin: 50_000, site: 2, proposition: 1, step_index: 3 }, overrides: &[(C_EXPECT_VERDICT, 2)] },
    CaseSpec { id: "g34", covers: "Verdict/Collapse, one per guard site", kind: RowKind::Accept { epi: 1, vital: 1, gov: 1, margin: 50_000, site: 3, proposition: 1, step_index: 3 }, overrides: &[(C_EXPECT_VERDICT, 2)] },
    CaseSpec { id: "g35", covers: "Verdict/Collapse, one per guard site", kind: RowKind::Accept { epi: 1, vital: 1, gov: 1, margin: 50_000, site: 4, proposition: 2, step_index: 3 }, overrides: &[(C_EXPECT_VERDICT, 2)] },
    CaseSpec { id: "g36", covers: "Verdict/Collapse, one per guard site", kind: RowKind::Accept { epi: 1, vital: 1, gov: 1, margin: 50_000, site: 5, proposition: 2, step_index: 3 }, overrides: &[(C_EXPECT_VERDICT, 2)] },
    CaseSpec { id: "g37", covers: "Verdict/Collapse, one per guard site", kind: RowKind::Accept { epi: 1, vital: 1, gov: 1, margin: 50_000, site: 6, proposition: 3, step_index: 3 }, overrides: &[(C_EXPECT_VERDICT, 2)] },
    CaseSpec { id: "g38", covers: "Verdict/Collapse, one per guard site", kind: RowKind::Accept { epi: 1, vital: 1, gov: 1, margin: 50_000, site: 7, proposition: 3, step_index: 3 }, overrides: &[(C_EXPECT_VERDICT, 2)] },
    CaseSpec {
        id: "g39",
        covers: "Verdict/Unparsable, missing margin",
        kind: RowKind::Accept { epi: 1, vital: 1, gov: 1, margin: -1, site: 1, proposition: 1, step_index: 3 },
        overrides: &[(C_EXPECT_VERDICT, 3), (C_EXPECT_REASON, 3)],
    },
    CaseSpec {
        id: "g40",
        covers: "Verdict/Unparsable, axial coverage",
        kind: RowKind::Accept { epi: 0, vital: 1, gov: 1, margin: 500_000, site: 0, proposition: -1, step_index: -1 },
        overrides: &[(C_EXPECT_VERDICT, 3), (C_EXPECT_REASON, 2)],
    },
    CaseSpec {
        id: "g41",
        covers: "Verdict/Unparsable, skeleton",
        kind: RowKind::Accept { epi: 1, vital: 1, gov: 1, margin: 500_000, site: 0, proposition: -1, step_index: -1 },
        overrides: &[(C_TAPE, 0), (C_EXPECT_VERDICT, 3), (C_EXPECT_REASON, 1)],
    },
    CaseSpec {
        id: "g42",
        covers: "Verdict/Unparsable, unnamed collapse",
        kind: RowKind::Accept { epi: 1, vital: 1, gov: 1, margin: 50_000, site: 3, proposition: -1, step_index: 5 },
        overrides: &[(C_EXPECT_VERDICT, 3), (C_EXPECT_REASON, 1)],
    },
    CaseSpec {
        id: "g51",
        covers: "Verdict/Unparsable, counter-inductive reopen",
        kind: RowKind::Accept { epi: 1, vital: 1, gov: 1, margin: 500_000, site: 0, proposition: -1, step_index: -1 },
        overrides: &[(C_REOPEN_SEALED, 1), (C_EXPECT_VERDICT, 3), (C_EXPECT_REASON, 5)],
    },
    CaseSpec {
        id: "g43",
        covers: "site/proposition mismatch",
        kind: RowKind::Accept { epi: 1, vital: 1, gov: 1, margin: 50_000, site: 4, proposition: 1, step_index: 3 },
        overrides: &[(C_EXPECT_ERROR, -11)],
    },
    // ---- diagnose: the four binding outcomes + co-diagnostic basin ----
    CaseSpec { id: "g44", covers: "binding/Epistemic", kind: RowKind::Diagnose { epi: 500_000, vital: 600_000, gov: 700_000, absorbed: false, r: 0 }, overrides: &[(C_EXPECT_BINDING, 1)] },
    CaseSpec { id: "g45", covers: "binding/Vital", kind: RowKind::Diagnose { epi: 700_000, vital: 400_000, gov: 600_000, absorbed: false, r: 0 }, overrides: &[(C_EXPECT_BINDING, 2)] },
    CaseSpec { id: "g46", covers: "binding/Governance", kind: RowKind::Diagnose { epi: 600_000, vital: 700_000, gov: 300_000, absorbed: false, r: 0 }, overrides: &[(C_EXPECT_BINDING, 3)] },
    CaseSpec { id: "g47", covers: "binding/none, missing score", kind: RowKind::Diagnose { epi: 500_000, vital: -1, gov: 600_000, absorbed: false, r: 0 }, overrides: &[(C_EXPECT_BINDING, 0)] },
    CaseSpec { id: "g48", covers: "absorption at step 0 omits binding_axis", kind: RowKind::Diagnose { epi: 400_000, vital: -1, gov: 600_000, absorbed: true, r: 0 }, overrides: &[(C_EXPECT_BINDING, 0)] },
    CaseSpec { id: "g52", covers: "co-diagnostic basin", kind: RowKind::Diagnose { epi: 800_000, vital: 900_000, gov: 950_000, absorbed: false, r: 100 }, overrides: &[(C_BASIN, 50_000), (C_EXPECT_BINDING, 1)] },
];

/// The generated corpus, in the order it is declared.
pub fn cases() -> Vec<Case> {
    CASE_SPECS
        .iter()
        .map(|spec| {
            let mut row = match spec.kind {
                RowKind::Step(l, u, c) => step_row(spec.id, l, u, c),
                RowKind::Seal(l, u, c) => seal_row(spec.id, l, u, c),
                RowKind::Accept {
                    epi,
                    vital,
                    gov,
                    margin,
                    site,
                    proposition,
                    step_index,
                } => accept_row(spec.id, epi, vital, gov, margin, site, proposition, step_index),
                RowKind::Diagnose {
                    epi,
                    vital,
                    gov,
                    absorbed,
                    r,
                } => diagnose_row(spec.id, epi, vital, gov, absorbed, r),
            };
            for &(col, val) in spec.overrides {
                row.set(col, val);
            }
            Case {
                id: spec.id,
                covers: spec.covers,
                row,
            }
        })
        .collect()
}

fn step_row(id: &str, l: i64, u: i64, c: i64) -> Row {
    let mut row = Row::new(id);
    row.set(C_FN, FN_STEP)
        .set(C_TAPE, 1)
        .set(C_INSTRUMENT, 0)
        .set(C_MISSING_SLOT, 0)
        .set(C_TTS, 11)
        .set(C_TTR, 10)
        .set(C_L, l)
        .set(C_U, u)
        .set(C_C, c)
        .set(C_R, 0)
        .set(C_REVERSIBLE, 1)
        .set(C_GOV_CORRUPT, 0)
        .set(C_VITAL_FLOOR, 0)
        .set(C_GOV_FLOOR, 0)
        .set(C_M_EPI, 500_000)
        .set(C_M_VITAL, 500_000)
        .set(C_M_GOV, 500_000)
        .set(C_EXPECT_ERROR, 0);
    row
}

/// The seal entry point shares the step's row shape: same bounds, capacity,
/// guards and parameters, a flat margin across the seven readings.
fn seal_row(id: &str, l: i64, u: i64, c: i64) -> Row {
    let mut row = step_row(id, l, u, c);
    row.set(C_FN, FN_SEAL);
    row
}

#[allow(clippy::too_many_arguments)]
fn accept_row(
    id: &str,
    epi: i64,
    vital: i64,
    gov: i64,
    margin: i64,
    site: i64,
    proposition: i64,
    step_index: i64,
) -> Row {
    let mut row = Row::new(id);
    row.set(C_FN, FN_ACCEPT)
        .set(C_TAPE, 1)
        .set(C_L, 200)
        .set(C_U, 400)
        .set(C_C, 120)
        .set(C_R, 0)
        .set(C_EPI, epi)
        .set(C_VITAL, vital)
        .set(C_GOV, gov)
        .set(C_M_EPI, margin)
        .set(C_M_VITAL, margin)
        .set(C_M_GOV, margin)
        .set(C_SITE, site)
        .set(C_PROPOSITION, proposition)
        .set(C_STEP_INDEX, step_index)
        .set(C_EXPECT_ERROR, 0);
    row
}

fn diagnose_row(id: &str, epi: i64, vital: i64, gov: i64, absorbed: bool, r: i64) -> Row {
    let mut row = Row::new(id);
    row.set(C_FN, FN_DIAGNOSE)
        .set(C_EPI, epi)
        .set(C_VITAL, vital)
        .set(C_GOV, gov)
        .set(C_ABSORBED, absorbed as i64)
        .set(C_R, r)
        .set(C_EXPECT_ERROR, 0);
    row
}

/// The corpus as fixture text, so it can be re-parsed and run through the same
/// harness as the normative fixture.
pub fn corpus() -> String {
    let rows: Vec<Row> = cases().into_iter().map(|case| case.row).collect();
    schema::render(&rows)
}

/// What the answers actually contain. Every field is counted from a canonical
/// line produced by `stoch-core`, never from a case label.
#[derive(Clone, Debug, Default)]
pub struct Census {
    pub rows: usize,
    pub regimes: [usize; 6],
    pub verdicts: [usize; 4],
    pub collapse_sites: [usize; 8],
    pub quarantine_slots: [usize; 8],
    pub bindings: [usize; 4],
    pub errors: Vec<i64>,
    pub saw_l_equals_c: bool,
    pub saw_u_equals_c: bool,
    pub saw_tts_equals_ttr: bool,
    pub saw_absorption: bool,
    pub saw_truncation: bool,
    pub saw_underflow: bool,
    pub saw_irreversible_probe: bool,
    pub saw_survival_and_governance: bool,
    pub saw_lethal_omission: bool,
    pub saw_counter_inductive_reopen: bool,
    pub saw_basin_present: bool,
    pub saw_missing_score: bool,
    pub saw_survival_before_quarantine: bool,
    pub saw_q2_before_q3: bool,
    pub saw_extent_below_capacity: bool,
    pub saw_unnamed_collapse: bool,
    pub saw_mismatch: bool,
}

impl Census {
    /// Which §6.3 items the corpus does not in fact reach.
    pub fn missing(&self) -> Vec<String> {
        let mut missing = Vec::new();
        for (tag, count) in self.regimes.iter().enumerate() {
            if *count == 0 {
                missing.push(format!("regime {tag}"));
            }
        }
        for (tag, count) in self.verdicts.iter().enumerate() {
            if *count == 0 {
                missing.push(format!("verdict {tag}"));
            }
        }
        for site in 1..=7 {
            if self.collapse_sites[site] == 0 {
                missing.push(format!("collapse at site {site}"));
            }
            if self.quarantine_slots[site] == 0 {
                missing.push(format!("quarantine slot {site}"));
            }
        }
        for (axis, &count) in self.bindings.iter().enumerate().skip(1) {
            if count == 0 {
                missing.push(format!("binding axis {axis}"));
            }
        }
        if self.bindings[0] == 0 {
            missing.push("binding absent".to_string());
        }
        for code in [-2i64, -3, -4, -6, -7, -9, -11] {
            if !self.errors.contains(&code) {
                missing.push(format!("error {code}"));
            }
        }
        let flags = [
            ("L == C", self.saw_l_equals_c),
            ("U == C", self.saw_u_equals_c),
            ("TTS == TTR", self.saw_tts_equals_ttr),
            ("absorption", self.saw_absorption),
            ("truncation", self.saw_truncation),
            ("probe underflow", self.saw_underflow),
            ("irreversible probe", self.saw_irreversible_probe),
            ("survival and governance", self.saw_survival_and_governance),
            ("lethal omission impasse", self.saw_lethal_omission),
            ("counter-inductive reopen", self.saw_counter_inductive_reopen),
            ("co-diagnostic basin", self.saw_basin_present),
            ("missing score", self.saw_missing_score),
            ("survival before quarantine", self.saw_survival_before_quarantine),
            ("Q2 before Q3", self.saw_q2_before_q3),
            ("U < C", self.saw_extent_below_capacity),
            ("unnamed collapse", self.saw_unnamed_collapse),
            ("site/proposition mismatch", self.saw_mismatch),
        ];
        for (name, present) in flags {
            if !present {
                missing.push(name.to_string());
            }
        }
        missing
    }
}

/// Count the coverage of a row set by running it.
pub fn census(rows: &[Row]) -> Census {
    let report = fixture::run_rows(rows);
    let mut census = Census {
        rows: rows.len(),
        ..Census::default()
    };
    for (row, outcome) in rows.iter().zip(report.outcomes.iter()) {
        let line = outcome.actual.as_str();
        if let Some(error) = number(line, "err") {
            census.errors.push(error);
            if error == -9 {
                census.saw_underflow = true;
                census.saw_truncation = true;
            }
            if error == -11 {
                census.saw_mismatch = true;
            }
        }
        match row.function() {
            FN_STEP => {
                if let Some(regime) = number(line, "regime") {
                    if (0..6).contains(&regime) {
                        census.regimes[regime as usize] += 1;
                    }
                    match regime {
                        0 => {}
                        1 => {
                            if let Some(fraction) = number(line, "fraction") {
                                if fraction == 666_666 || fraction == 714_285 {
                                    census.saw_truncation = true;
                                }
                            }
                        }
                        3 => {
                            if let Some(slot) = number(line, "missing") {
                                if (1..=7).contains(&slot) {
                                    census.quarantine_slots[slot as usize] += 1;
                                }
                            }
                        }
                        4 => match number(line, "cause") {
                            Some(0) => {}
                            Some(1) => {}
                            Some(2) => census.saw_irreversible_probe = true,
                            Some(3) => census.saw_survival_and_governance = true,
                            Some(4) => census.saw_lethal_omission = true,
                            _ => {}
                        },
                        5 if row.at(C_U) < row.at(C_C) => {
                            census.saw_extent_below_capacity = true;
                        }
                        5 => {}
                        _ => {}
                    }
                }
                if row.at(C_L) == row.at(C_C)
                    && row.at(C_U) > row.at(C_C)
                    && number(line, "regime") == Some(0)
                {
                    census.saw_l_equals_c = true;
                }
                if row.at(C_U) == row.at(C_C) && number(line, "regime") == Some(5) {
                    census.saw_u_equals_c = true;
                }
                if row.at(C_TTS) == row.at(C_TTR)
                    && row.at(C_INSTRUMENT) == 0
                    && number(line, "regime") == Some(4)
                    && number(line, "cause") == Some(0)
                {
                    census.saw_tts_equals_ttr = true;
                }
                if row.at(C_INSTRUMENT) == 1
                    && row.at(C_TTS) < row.at(C_TTR)
                    && number(line, "regime") == Some(4)
                    && number(line, "cause") == Some(0)
                {
                    census.saw_survival_before_quarantine = true;
                }
                if row.at(C_GOV_CORRUPT) == 1
                    && row.at(C_VITAL_FLOOR) == 1
                    && number(line, "cause") == Some(1)
                {
                    census.saw_q2_before_q3 = true;
                }
            }
            FN_ACCEPT => {
                if let Some(verdict) = number(line, "verdict") {
                    if (0..4).contains(&verdict) {
                        census.verdicts[verdict as usize] += 1;
                    }
                    if verdict == 2 {
                        if let Some(site) = number(line, "site") {
                            if (1..=7).contains(&site) {
                                census.collapse_sites[site as usize] += 1;
                            }
                        }
                    }
                    if verdict == 3 && number(line, "reason") == Some(1) {
                        census.saw_unnamed_collapse = true;
                    }
                    if verdict == 3 && number(line, "reason") == Some(5) {
                        census.saw_counter_inductive_reopen = true;
                    }
                }
            }
            FN_DIAGNOSE => {
                match cell(line, "binding") {
                    Some("-") => census.bindings[0] += 1,
                    Some(value) => {
                        if let Ok(axis) = value.parse::<usize>() {
                            if axis < 4 {
                                census.bindings[axis] += 1;
                            }
                        }
                    }
                    None => {}
                }
                if number(line, "absorbed") == Some(1) {
                    census.saw_absorption = true;
                    if line.contains(" vital=-") {
                        census.saw_missing_score = true;
                    }
                }
                for key in ["epi", "vital", "gov"] {
                    if cell(line, key) == Some("-") {
                        census.saw_missing_score = true;
                    }
                }
                if number(line, "basin").is_some() {
                    census.saw_basin_present = true;
                }
            }
            FN_SEAL => {}
            _ => {}
        }
    }
    census
}

/// Read the raw cell `key=<value>` out of a canonical line.
fn cell<'a>(line: &'a str, key: &str) -> Option<&'a str> {
    let prefix = format!("{key}=");
    line.split(' ')
        .find_map(|token| token.strip_prefix(&prefix))
}

/// Read `key=<int>`; `None` both for an absent key and for the `-` placeholder.
fn number(line: &str, key: &str) -> Option<i64> {
    cell(line, key).and_then(|value| value.parse().ok())
}
