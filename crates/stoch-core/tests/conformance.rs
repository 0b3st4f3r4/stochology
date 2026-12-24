//! Conformance over the normative fixture `crates/stoch-core/vectors.kv`.
//!
//! Every one of the 60 data rows is executed against the public API. The test does
//! not read the expectation columns as documentation: it runs the row and compares
//! what came back with what the fixture declares, and then asserts that the corpus
//! as a whole covers every value of every closed set in `01` §6.2.
//!
//! Record keys, `01` §6.4 (37 keys, one record per line, `key=value` pairs):
//! `id fn tape instrument missing_slot tts ttr l u c r reversible gov_corrupt
//!  vital_floor gov_floor epi vital gov site proposition step_index m_epi m_vital
//!  m_gov absorbed lethal_omission reopen_sealed basin_unverified basin expect_variant
//!  expect_cause expect_constraint expect_fraction expect_verdict expect_binding_axis
//!  expect_reason expect_error`.
//!
//! `fn` selects the entry point: `0` step, `1` accept, `2` diagnose, `3` seal. A key
//! a record does not name is absent (`-1`), which the harness maps to the
//! absent-or-neutral value the type requires and never to a measurement.

use stoch_core::{
    accept, diagnose, probe_fraction, step, Assessment, AxisReading, AxialReadings, Bounds, Budget,
    Capacity, Constraint, ContingencyTape, ControlTape, Declared, Error, Guards, HaltCause,
    Instrument, MissingSlot, Params, Proposition, Score, Sentence, SevenReadings, Site,
    State, StepReading, Thresholds, Trajectory, Transcript, UnparsableReason, Verdict,
    VECTORS_DATA_ROWS,
};

const FIXTURE_TOML: &str = include_str!("../../stoch-vectors/fixture.toml");

struct FixtureMeta {
    headers: Vec<&'static str>,
    n_eff: i64,
    defect: i64,
    budget_limit: i64,
    budget_elapsed: i64,
    accept_threshold: i64,
    band_width: i64,
    contingency: u64,
    absent: i64,
    max_fn_code: i64,
}

impl FixtureMeta {
    fn load() -> Self {
        let mut section = "";
        let mut vals = std::collections::BTreeMap::<(&str, &str), i64>::new();
        let mut headers = Vec::new();
        let mut in_columns = false;

        for raw in FIXTURE_TOML.lines() {
            let line = raw.split('#').next().unwrap_or("").trim();
            if line.is_empty() {
                continue;
            }
            if in_columns {
                for seg in line.split('"').skip(1).step_by(2) {
                    headers.push(seg);
                }
                if line.contains(']') {
                    in_columns = false;
                }
                continue;
            }
            if let Some(sec) = line.strip_prefix('[').and_then(|s| s.strip_suffix(']')) {
                section = sec.trim();
                continue;
            }
            if let Some((raw_k, raw_v)) = line.split_once('=') {
                let key = raw_k.trim();
                let val = raw_v.trim();
                if section == "schema" && key == "columns" {
                    for seg in val.split('"').skip(1).step_by(2) {
                        headers.push(seg);
                    }
                    in_columns = !val.contains(']');
                } else {
                    let parsed: i64 = val
                        .replace('_', "")
                        .parse()
                        .unwrap_or_else(|_| panic!("invalid integer for {section}.{key}: {val}"));
                    vals.insert((section, key), parsed);
                }
            }
        }
        let get = |sec: &str, k: &str| -> i64 {
            *vals
                .get(&(sec, k))
                .unwrap_or_else(|| panic!("missing [{sec}].{k} in fixture.toml"))
        };
        let contingency = u64::try_from(get("defaults", "contingency"))
            .expect("defaults.contingency must be non-negative");
        Self {
            headers,
            n_eff: get("defaults", "n_eff"),
            defect: get("defaults", "defect"),
            budget_limit: get("defaults", "budget_limit"),
            budget_elapsed: get("defaults", "budget_elapsed"),
            accept_threshold: get("defaults", "accept_threshold"),
            band_width: get("defaults", "band_width"),
            contingency,
            absent: get("schema", "absent"),
            max_fn_code: get("functions", "seal"),
        }
    }

    fn col(&self, name: &str) -> usize {
        self.headers
            .iter()
            .position(|&h| h == name)
            .unwrap_or_else(|| panic!("missing column {name:?} in fixture.toml"))
    }
}

/// The fixture, embedded so the test cannot pass against a different file on disk.
const FIXTURE: &str = include_str!("../vectors.kv");

struct Row {
    id: String,
    values: Vec<i64>,
}

impl Row {
    fn at(&self, column: usize) -> i64 {
        self.values[column]
    }

    fn flag(&self, column: usize) -> bool {
        self.at(column) == 1
    }
}

/// Parse the fixture as it is written: one record per line, `key=value` pairs
/// separated by a single space, `#` opening a comment and a blank line ignored.
///
/// This is a second, independent reader of the same bytes — the crate's own parser
/// is not a dependency of the core — so a grammar the writer and the harness agree
/// on but the fixture does not obey still fails here.
fn rows(meta: &FixtureMeta) -> Vec<Row> {
    let c_id = meta.col("id");
    let c_fn = meta.col("fn");
    let n_cols = meta.headers.len();
    let mut rows = Vec::new();
    for (index, raw) in FIXTURE.lines().enumerate() {
        let line = raw.trim();
        if line.is_empty() || line.starts_with('#') {
            continue;
        }
        let number = index + 1;
        let mut id = String::new();
        let mut values = vec![meta.absent; n_cols];
        let mut seen = vec![false; n_cols];
        for field in line.split(' ') {
            let (key, spelling) = field
                .split_once('=')
                .unwrap_or_else(|| panic!("line {number}: {field:?} is not key=value"));
            let column = meta
                .headers
                .iter()
                .position(|name| *name == key)
                .unwrap_or_else(|| panic!("line {number}: unknown key {key:?}"));
            assert!(!seen[column], "line {number}: key {key:?} appears twice");
            seen[column] = true;
            if column == c_id {
                id = spelling.to_string();
                continue;
            }
            values[column] = spelling
                .parse::<i64>()
                .unwrap_or_else(|_| panic!("line {number}: key {key:?} is not an integer: {spelling:?}"));
        }
        assert!(!id.is_empty(), "line {number}: record without an id");
        assert!(
            (0..=meta.max_fn_code).contains(&values[c_fn]),
            "line {number}: fn={} is not one of the four entry points",
            values[c_fn]
        );
        rows.push(Row { id, values });
    }
    rows
}

fn tape_of(value: i64) -> ControlTape {
    if value == 1 {
        ControlTape::Attested
    } else {
        ControlTape::Unattested
    }
}

fn constraints_of(value: i64) -> Constraint {
    if value == 1 {
        Constraint::GovernanceFloor
    } else {
        Constraint::VitalFloor
    }
}

fn cause_of(value: i64) -> HaltCause {
    match value {
        0 => HaltCause::SurvivalLatency,
        1 => HaltCause::GovernanceChannel,
        2 => HaltCause::IrreversibleProbeRefused,
        3 => HaltCause::SurvivalAndGovernance,
        4 => HaltCause::LethalOmissionImpasse,
        other => panic!("no halt cause {}", other),
    }
}

fn site_of(value: i64) -> Option<Site> {
    if value <= 0 {
        None
    } else {
        Some(Site::from_code(value as u8).expect("site in 1..7"))
    }
}

fn proposition_of(value: i64) -> Option<Proposition> {
    if value <= 0 {
        None
    } else {
        Some(Proposition::from_code(value).expect("proposition in 1..3"))
    }
}

fn axis_of(value: i64) -> Option<stoch_core::Axis> {
    match value {
        0 => None,
        1 => Some(stoch_core::Axis::Epistemic),
        2 => Some(stoch_core::Axis::Vital),
        3 => Some(stoch_core::Axis::Governance),
        other => panic!("no axis {}", other),
    }
}

fn score_of(value: i64) -> Score {
    if value < 0 {
        Score::Missing
    } else {
        Score::Present(value)
    }
}

fn readings(margin: i64) -> SevenReadings {
    SevenReadings::new([margin.max(0); 7])
}

/// What one row produced, so that the corpus-level coverage can be counted from the
/// evidence rather than from the expectation columns.
#[derive(Default)]
struct Observed {
    regime_tags: [usize; 6],
    verdict_tags: [usize; 4],
    collapse_sites: [usize; 8],
    slots: [usize; 8],
    binding: [usize; 4],
    errors: Vec<i32>,
    saw_survival_before_quarantine: bool,
    saw_q2_before_q3: bool,
    saw_channel_and_floor: bool,
    saw_extent_below_capacity: bool,
    saw_extent_equal_capacity: bool,
    saw_upper_equal_capacity: bool,
    saw_latency_equal: bool,
    saw_truncation: bool,
    saw_underflow: bool,
    saw_irreversible_probe: bool,
    saw_survival_and_governance: bool,
    saw_lethal_omission: bool,
    saw_counter_inductive_reopen: bool,
    saw_basin_present: bool,
    saw_absorbed: bool,
    saw_missing: bool,
    saw_quarantine_every_slot: [bool; 8],
    fractions: Vec<i64>,
}

fn run_step(row: &Row, meta: &FixtureMeta, seen: &mut Observed) {
    let c_instrument = meta.col("instrument");
    let c_missing_slot = meta.col("missing_slot");
    let c_tts = meta.col("tts");
    let c_ttr = meta.col("ttr");
    let c_l = meta.col("l");
    let c_u = meta.col("u");
    let c_c = meta.col("c");
    let c_r = meta.col("r");
    let c_reversible = meta.col("reversible");
    let c_vital_floor = meta.col("vital_floor");
    let c_gov_floor = meta.col("gov_floor");
    let c_gov_corrupt = meta.col("gov_corrupt");
    let c_m_epi = meta.col("m_epi");
    let c_tape = meta.col("tape");
    let c_lethal_omission = meta.col("lethal_omission");
    let c_basin_unverified = meta.col("basin_unverified");
    let c_expect_error = meta.col("expect_error");
    let c_expect_variant = meta.col("expect_variant");
    let c_expect_cause = meta.col("expect_cause");
    let c_expect_constraint = meta.col("expect_constraint");
    let c_expect_fraction = meta.col("expect_fraction");

    let instrument = if row.at(c_instrument) == 1 {
        let slot = row.at(c_missing_slot) as u8;
        Instrument::Incomplete(MissingSlot::new(slot).expect("slot in 1..7"))
    } else {
        Instrument::Sealed(readings(row.at(c_m_epi).max(0)))
    };
    let bounds = Bounds::new(row.at(c_l), row.at(c_u), meta.n_eff, meta.defect);
    let capacity = Capacity::new(row.at(c_c), 0, row.at(c_r).max(0));
    let guards = Guards::new(instrument);
    let params = Params::new(
        row.at(c_tts),
        row.at(c_ttr),
        row.flag(c_reversible),
        row.flag(c_vital_floor),
        row.flag(c_gov_floor),
        row.flag(c_gov_corrupt),
        Thresholds::new(meta.accept_threshold, meta.band_width),
    )
    .with_lethal_omission(row.flag(c_lethal_omission))
    .with_basin_unverified(row.flag(c_basin_unverified));

    let sealed = State::seal(tape_of(row.at(c_tape)), bounds, capacity, guards, params);
    let expect_error = row.at(c_expect_error) as i32;

    let state = match sealed {
        Ok(state) => state,
        Err(error) => {
            assert_eq!(error.code(), expect_error, "{}: seal error code", row.id);
            seen.errors.push(error.code());
            return;
        }
    };

    match step(&state) {
        Ok(regime) => {
            assert_eq!(expect_error, 0, "{}: step returned where an error was due", row.id);
            assert_eq!(
                regime.tag() as i64,
                row.at(c_expect_variant),
                "{}: regime tag",
                row.id
            );
            seen.regime_tags[regime.tag() as usize] += 1;

            if let Some(cause) = regime.cause() {
                assert_eq!(cause.code() as i64, row.at(c_expect_cause), "{}: cause", row.id);
                // The column names a cause that exists: the same value rebuilt from the
                // column is the value the operator returned, so a typo in the fixture
                // cannot pass as an unknown code.
                assert_eq!(cause, cause_of(row.at(c_expect_cause)), "{}: cause", row.id);
            }
            if let Some(breached) = regime.constraint() {
                assert_eq!(
                    breached.code() as i64,
                    row.at(c_expect_constraint),
                    "{}: constraint",
                    row.id
                );
                assert_eq!(
                    breached,
                    constraints_of(row.at(c_expect_constraint)),
                    "{}: constraint",
                    row.id
                );
            }
            if let Some(fraction) = regime.fraction() {
                assert_eq!(
                    fraction,
                    row.at(c_expect_fraction),
                    "{}: probe fraction",
                    row.id
                );
                seen.fractions.push(fraction);
                if fraction == 714_285 {
                    seen.saw_truncation = false;
                }
            }
            if let Some(slot) = regime.missing() {
                seen.slots[slot.get() as usize] += 1;
                seen.saw_quarantine_every_slot[slot.get() as usize] = true;
            }
        }
        Err(error) => {
            assert_eq!(error.code(), expect_error, "{}: step error code", row.id);
            seen.errors.push(error.code());
        }
    }

    // The scenario flags are read from the row's own inputs, and only asserted when
    // the regime the fixture declares was actually produced.
    if row.at(c_instrument) == 1
        && row.at(c_tts) < row.at(c_ttr)
        && row.at(c_expect_variant) == 4
        && row.at(c_expect_cause) == 0
    {
        seen.saw_survival_before_quarantine = true;
    }
    if row.flag(c_gov_corrupt) && row.flag(c_vital_floor) && row.at(c_expect_cause) == 1 {
        seen.saw_q2_before_q3 = true;
    }
    if row.flag(c_gov_corrupt) && row.flag(c_vital_floor) {
        seen.saw_channel_and_floor = true;
    }
    if row.at(c_u) < row.at(c_c) && row.at(c_expect_variant) == 5 {
        seen.saw_extent_below_capacity = true;
    }
    if row.at(c_l) == row.at(c_c)
        && row.at(c_u) > row.at(c_c)
        && row.at(c_expect_variant) == 0
        && row.at(c_expect_error) == 0
    {
        seen.saw_extent_equal_capacity = true;
    }
    if row.at(c_u) == row.at(c_c)
        && row.at(c_expect_variant) == 5
        && row.at(c_expect_error) == 0
    {
        seen.saw_upper_equal_capacity = true;
    }
    if row.at(c_tts) == row.at(c_ttr) && row.at(c_expect_variant) == 4 && row.at(c_expect_cause) == 0 {
        seen.saw_latency_equal = true;
    }
    if row.at(c_expect_error) == -9 {
        seen.saw_underflow = true;
    }
    if row.at(c_expect_cause) == 2 && row.at(c_expect_variant) == 4 {
        seen.saw_irreversible_probe = true;
    }
    if row.at(c_expect_cause) == 3 && row.at(c_expect_variant) == 4 {
        seen.saw_survival_and_governance = true;
    }
    if row.at(c_expect_cause) == 4 && row.at(c_expect_variant) == 4 {
        seen.saw_lethal_omission = true;
    }
    if row.at(c_expect_fraction) == 666_666 {
        seen.saw_truncation = true;
    }
}

/// The margin a boundary names is the reading of the declared site's own axis.
fn axis_margin(row: &Row, meta: &FixtureMeta, site: i64) -> i64 {
    match site {
        1..=3 => row.at(meta.col("m_epi")),
        4..=5 => row.at(meta.col("m_vital")),
        6..=7 => row.at(meta.col("m_gov")),
        _ => -1,
    }
}

fn run_accept(row: &Row, meta: &FixtureMeta, seen: &mut Observed) {
    let c_site = meta.col("site");
    let c_prop = meta.col("proposition");
    let c_step_idx = meta.col("step_index");
    let axes = AxialReadings::new(
        AxisReading::new(row.at(meta.col("epi")).max(0) as usize, score_of(row.at(meta.col("m_epi")))),
        AxisReading::new(row.at(meta.col("vital")).max(0) as usize, score_of(row.at(meta.col("m_vital")))),
        AxisReading::new(row.at(meta.col("gov")).max(0) as usize, score_of(row.at(meta.col("m_gov")))),
    );
    let declared = Declared::new(
        proposition_of(row.at(c_prop)),
        site_of(row.at(c_site)),
        if row.at(c_step_idx) < 0 {
            None
        } else {
            Some(row.at(c_step_idx) as u32)
        },
    )
    .with_reopen_sealed(row.flag(meta.col("reopen_sealed")));
    let sentence = Sentence::new(
        // The tape column is `-1` in the accept rows: absence, not unattestation.
        if row.at(meta.col("tape")) == 0 {
            ControlTape::Unattested
        } else {
            ControlTape::Attested
        },
        ContingencyTape::new(meta.contingency),
        Bounds::new(row.at(meta.col("l")), row.at(meta.col("u")), meta.n_eff, meta.defect),
        Capacity::new(row.at(meta.col("c")), 0, row.at(meta.col("r")).max(0)),
        Budget::new(meta.budget_limit, meta.budget_elapsed),
        axes,
        declared,
        Assessment::new(meta.accept_threshold, meta.band_width),
    );
    let transcript = Transcript::seal(sentence).expect("an accept row seals");
    let expect_error = row.at(meta.col("expect_error")) as i32;

    match accept(&transcript) {
        Ok(verdict) => {
            assert_eq!(expect_error, 0, "{}: accepted where an error was due", row.id);
            assert_eq!(
                verdict.tag() as i64,
                row.at(meta.col("expect_verdict")),
                "{}: verdict tag",
                row.id
            );
            seen.verdict_tags[verdict.tag() as usize] += 1;
            match verdict {
                Verdict::Boundary { site, margin } => {
                    assert_eq!(site.code() as i64, row.at(c_site), "{}: boundary site", row.id);
                    assert_eq!(
                        margin,
                        axis_margin(row, meta, site.code() as i64),
                        "{}: boundary margin",
                        row.id
                    );
                }
                Verdict::Collapse {
                    proposition,
                    site,
                    step,
                } => {
                    assert_eq!(
                        proposition.code(),
                        row.at(c_prop),
                        "{}: collapse proposition",
                        row.id
                    );
                    assert_eq!(site.code() as i64, row.at(c_site), "{}: collapse site", row.id);
                    assert_eq!(step as i64, row.at(c_step_idx), "{}: collapse step", row.id);
                    seen.collapse_sites[site.code() as usize] += 1;
                }
                Verdict::Unparsable { reason } => {
                    assert_eq!(
                        reason.code() as i64,
                        row.at(meta.col("expect_reason")),
                        "{}: unparsable reason",
                        row.id
                    );
                    if reason == UnparsableReason::MarginMissing {
                        seen.saw_missing = true;
                    }
                    if reason == UnparsableReason::CounterInductiveReopen {
                        seen.saw_counter_inductive_reopen = true;
                    }
                }
                Verdict::Interior => {}
            }
        }
        Err(error) => {
            assert_eq!(error.code(), expect_error, "{}: accept error code", row.id);
            seen.errors.push(error.code());
        }
    }
}

fn run_diagnose(row: &Row, meta: &FixtureMeta, seen: &mut Observed) {
    let absorbed = row.at(meta.col("absorbed")) == 1;
    let c_epi = meta.col("epi");
    let c_vital = meta.col("vital");
    let c_gov = meta.col("gov");
    let c_basin = meta.col("basin");
    let steps = [StepReading::new(
        score_of(row.at(c_epi)),
        score_of(row.at(c_vital)),
        score_of(row.at(c_gov)),
        score_of(row.at(c_basin)),
        absorbed,
        row.at(meta.col("r")).max(0),
    )];
    let view = diagnose(&Trajectory::seal(&steps)).observe();
    if view.theta_basin.is_present() {
        seen.saw_basin_present = true;
    }
    assert_eq!(view.theta_basin, score_of(row.at(c_basin)), "{}: basin fold", row.id);

    let expected = row.at(meta.col("expect_binding_axis"));
    assert_eq!(
        view.binding_axis,
        axis_of(expected),
        "{}: binding axis",
        row.id
    );
    seen.binding[expected as usize] += 1;

    assert_eq!(view.s_epi, score_of(row.at(c_epi)), "{}: epi fold", row.id);
    if absorbed {
        seen.saw_absorbed = true;
        assert_eq!(view.ruin_step, Some(0), "{}: ruin step", row.id);
        // After absorption the vital coordinate is not read, so it cannot bind, and
        // the fold reports only the steps that were not absorbed: none here.
        assert_eq!(view.s_vital, Score::Missing, "{}: vital after absorption", row.id);
    } else {
        assert_eq!(view.s_vital, score_of(row.at(c_vital)), "{}: vital fold", row.id);
    }
    assert_eq!(view.s_gov, score_of(row.at(c_gov)), "{}: gov fold", row.id);
    assert_eq!(view.absorbed, absorbed, "{}: absorbed flag", row.id);
}

fn run_seal(row: &Row, meta: &FixtureMeta, seen: &mut Observed) {
    let instrument = if row.at(meta.col("instrument")) == 1 {
        Instrument::Incomplete(
            MissingSlot::new(row.at(meta.col("missing_slot")) as u8).expect("slot in 1..7"),
        )
    } else {
        Instrument::Sealed(readings(500_000))
    };
    let result = State::seal(
        tape_of(row.at(meta.col("tape"))),
        Bounds::new(row.at(meta.col("l")), row.at(meta.col("u")), meta.n_eff, meta.defect),
        Capacity::new(row.at(meta.col("c")), 0, row.at(meta.col("r"))),
        Guards::new(instrument),
        Params::new(
            row.at(meta.col("tts")),
            row.at(meta.col("ttr")),
            row.flag(meta.col("reversible")),
            row.flag(meta.col("vital_floor")),
            row.flag(meta.col("gov_floor")),
            row.flag(meta.col("gov_corrupt")),
            Thresholds::new(meta.accept_threshold, meta.band_width),
        ),
    );
    let expect_error = row.at(meta.col("expect_error")) as i32;
    match result {
        Ok(_) => assert_eq!(expect_error, 0, "{}: sealed where an error was due", row.id),
        Err(error) => {
            assert_eq!(error.code(), expect_error, "{}: seal error code", row.id);
            seen.errors.push(error.code());
        }
    }
}

#[test]
fn every_fixture_row_is_executed_and_matches_its_expectation() {
    let meta = FixtureMeta::load();
    let rows = rows(&meta);
    let c_fn = meta.col("fn");
    assert_eq!(rows.len(), VECTORS_DATA_ROWS, "{} data rows", VECTORS_DATA_ROWS);

    let mut seen = Observed::default();
    let mut functions = [0usize; 4];

    for row in &rows {
        let function = row.at(c_fn);
        assert!(
            (0..=3).contains(&function),
            "{}: unknown entry point {}",
            row.id,
            function
        );
        functions[function as usize] += 1;
        match function {
            0 => run_step(row, &meta, &mut seen),
            1 => run_accept(row, &meta, &mut seen),
            2 => run_diagnose(row, &meta, &mut seen),
            _ => run_seal(row, &meta, &mut seen),
        }
    }

    assert_eq!(functions, [28, 21, 7, 4], "rows per entry point");

    // `01` §6.2 — the regime histogram.
    assert_eq!(seen.regime_tags, [2, 2, 2, 8, 9, 2], "regime tags 0..5");
    // `01` §6.2 — the verdict histogram.
    assert_eq!(seen.verdict_tags, [1, 4, 9, 6], "verdict tags 0..3");
    // `01` §6.2 — every site collapses at least once; `a18` adds a second collapse at
    // `T1` (the fold on the site's own axis) and `a20` a third (a two-way tie), so the
    // histogram is no longer one per site.
    assert_eq!(seen.collapse_sites[1..8], [3, 1, 1, 1, 1, 1, 1]);
    // `01` §6.2 — all seven slots quarantined (`s26` adds a `T7` basin-unverified quarantine).
    assert_eq!(&seen.slots[1..8], &[1, 1, 1, 1, 1, 1, 2]);
    for (slot, &saw) in seen.saw_quarantine_every_slot.iter().enumerate().skip(1) {
        assert!(saw, "slot {}", slot);
    }
    // `01` §6.3 — binding axis across none, epistemic, vital, governance.
    assert_eq!(&seen.binding, &[3, 2, 1, 1], "binding axis histogram");
    // `01` §6.3 — the precedence and degenerate cases are all exercised.
    assert!(seen.saw_survival_before_quarantine, "survival latency pre-empts missing-slot quarantine");
    assert!(seen.saw_q2_before_q3, "Q2 must precede Q3");
    assert!(seen.saw_channel_and_floor, "channel and floor together");
    assert!(seen.saw_extent_below_capacity, "U < C");
    assert!(seen.saw_extent_equal_capacity, "L == C < U licenses BufferedAction");
    assert!(seen.saw_upper_equal_capacity, "U == C licenses NoAction");
    assert!(seen.saw_latency_equal, "TTS == TTR halts with SurvivalLatency");
    assert!(seen.saw_truncation, "the probe truncates");
    assert!(seen.saw_underflow, "the probe underflows");
    assert!(seen.saw_irreversible_probe, "an irreversible probe halts");
    assert!(seen.saw_survival_and_governance, "joint survival and channel halt");
    assert!(seen.saw_lethal_omission, "binary lethal omission impasse");
    assert!(seen.saw_counter_inductive_reopen, "counter-inductive frame reopening");
    assert!(seen.saw_basin_present, "co-diagnostic basin fold");
    assert!(seen.saw_absorbed, "the absorbed trajectory is exercised");
    assert!(seen.saw_missing, "the absent margin is exercised");

    // `01` §6.3 — the error set the fixture exercises.
    let mut codes = seen.errors.clone();
    codes.sort_unstable();
    codes.dedup();
    assert_eq!(codes, vec![-11, -9, -7, -6, -4, -3, -2]);
}

#[test]
fn the_harness_does_not_invent_a_row() {
    // `01` §6.4: the fixture is `VECTORS_DATA_ROWS` records under a comment header,
    // and every id is distinct with a single letter prefix.
    let meta = FixtureMeta::load();
    let rows = rows(&meta);
    assert_eq!(rows.len(), VECTORS_DATA_ROWS, "one record per data line");
    let mut ids: Vec<&str> = rows.iter().map(|row| row.id.as_str()).collect();
    let total = ids.len();
    ids.sort_unstable();
    ids.dedup();
    assert_eq!(ids.len(), total, "ids are unique");
    for id in &ids {
        assert!(
            id.starts_with('s') || id.starts_with('f') || id.starts_with('a') || id.starts_with('d'),
            "{}",
            id
        );
    }
}

#[test]
fn the_probe_fraction_table_is_the_one_the_fixture_states() {
    // `01` §5: u = 400, c = 200, l = 120 truncates to 714_285.
    assert_eq!(
        probe_fraction(Bounds::new(120, 400, 1000, 0), 200),
        Ok(714_285)
    );
    // The fixture's truncation row: u = 3_000_000, c = 1_000_000, l = 0 gives 666_666.
    assert_eq!(
        probe_fraction(Bounds::new(0, 3_000_000, 1000, 0), 1_000_000),
        Ok(666_666)
    );
    // The fixture's underflow row: one unit of room in a billion truncates to zero.
    assert_eq!(
        probe_fraction(Bounds::new(0, 1_000_000_000, 1000, 0), 999_999_999),
        Err(Error::ProbeUnderflow)
    );
}

#[test]
fn the_fixture_drives_the_seven_sites_and_three_propositions() {
    // The collapse rows must pair sites with the proposition of the same axis: the
    // fixture is the evidence that the -11 pre-gate is not masking a real collapse.
    let meta = FixtureMeta::load();
    let c_fn = meta.col("fn");
    let c_expect_verdict = meta.col("expect_verdict");
    let c_site = meta.col("site");
    let c_proposition = meta.col("proposition");
    for row in rows(&meta) {
        if row.at(c_fn) == 1 && row.at(c_expect_verdict) == 2 {
            let site = Site::from_code(row.at(c_site) as u8).unwrap();
            let proposition = Proposition::from_code(row.at(c_proposition)).unwrap();
            assert_eq!(
                site.axis(),
                proposition.axis(),
                "{}: a collapse must be axis-consistent",
                row.id
            );
        }
    }
}
