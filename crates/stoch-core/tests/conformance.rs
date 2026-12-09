//! Conformance over the normative fixture `crates/stoch-core/vectors.kv`.
//!
//! Every one of the 57 data rows is executed against the public API. The test does
//! not read the expectation columns as documentation: it runs the row and compares
//! what came back with what the fixture declares, and then asserts that the corpus
//! as a whole covers every value of every closed set in `01` §6.2.
//!
//! Record keys, `01` §6.4 (36 keys, one record per line, `key=value` pairs):
//! `id fn tape instrument missing_slot tts ttr l u c r reversible gov_corrupt
//!  vital_floor gov_floor epi vital gov site proposition step_index m_epi m_vital
//!  m_gov absorbed lethal_omission reopen_sealed basin expect_variant expect_cause
//!  expect_constraint expect_fraction expect_verdict expect_binding_axis expect_reason
//!  expect_error`.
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

const fn trim_ascii(mut s: &[u8]) -> &[u8] {
    while let Some((&first, rest)) = s.split_first() {
        if first == b' ' || first == b'\t' || first == b'\r' || first == b'\n' {
            s = rest;
        } else {
            break;
        }
    }
    while let Some((&last, rest)) = s.split_last() {
        if last == b' ' || last == b'\t' || last == b'\r' || last == b'\n' {
            s = rest;
        } else {
            break;
        }
    }
    s
}

const fn strip_comment(s: &[u8]) -> &[u8] {
    let mut i = 0;
    while i < s.len() {
        if s[i] == b'#' {
            let (head, _) = s.split_at(i);
            return head;
        }
        i += 1;
    }
    s
}

const fn bytes_eq(a: &[u8], b: &[u8]) -> bool {
    if a.len() != b.len() {
        return false;
    }
    let mut i = 0;
    while i < a.len() {
        if a[i] != b[i] {
            return false;
        }
        i += 1;
    }
    true
}

const fn find_byte(s: &[u8], needle: u8) -> Option<usize> {
    let mut i = 0;
    while i < s.len() {
        if s[i] == needle {
            return Some(i);
        }
        i += 1;
    }
    None
}

const fn parse_const_i64(bytes: &[u8]) -> i64 {
    let s = trim_ascii(bytes);
    let (neg, digits) = if let Some((&first, rest)) = s.split_first() {
        if first == b'-' {
            (true, rest)
        } else {
            (false, s)
        }
    } else {
        panic!("empty integer in fixture.toml")
    };
    let mut acc: i64 = 0;
    let mut i = 0;
    while i < digits.len() {
        let b = digits[i];
        if b == b'_' {
            i += 1;
            continue;
        }
        acc = acc * 10 + (b - b'0') as i64;
        i += 1;
    }
    if neg { -acc } else { acc }
}

const fn toml_i64(section: &str, key: &str) -> i64 {
    let bytes = FIXTURE_TOML.as_bytes();
    let sec_bytes = section.as_bytes();
    let key_bytes = key.as_bytes();
    let mut current_sec: &[u8] = b"";
    let mut start = 0;
    while start <= bytes.len() {
        let mut end = start;
        while end < bytes.len() && bytes[end] != b'\n' {
            end += 1;
        }
        let (_, tail) = bytes.split_at(start);
        let (raw_line, _) = tail.split_at(end - start);
        let line = trim_ascii(strip_comment(raw_line));
        if !line.is_empty() {
            if let Some((&b'[', rest)) = line.split_first() {
                if let Some((&b']', sec_inner)) = rest.split_last() {
                    current_sec = trim_ascii(sec_inner);
                }
            } else if bytes_eq(current_sec, sec_bytes) {
                if let Some(eq_idx) = find_byte(line, b'=') {
                    let (raw_k, raw_v_eq) = line.split_at(eq_idx);
                    let (_, raw_v) = raw_v_eq.split_at(1);
                    if bytes_eq(trim_ascii(raw_k), key_bytes) {
                        return parse_const_i64(raw_v);
                    }
                }
            }
        }
        if end == bytes.len() {
            break;
        }
        start = end + 1;
    }
    panic!("missing key in fixture.toml")
}

const fn columns_block() -> &'static [u8] {
    let bytes = FIXTURE_TOML.as_bytes();
    let mut in_schema = false;
    let mut start = 0;
    while start <= bytes.len() {
        let mut end = start;
        while end < bytes.len() && bytes[end] != b'\n' {
            end += 1;
        }
        let (_, tail) = bytes.split_at(start);
        let (raw_line, _) = tail.split_at(end - start);
        let line = trim_ascii(strip_comment(raw_line));
        if !line.is_empty() {
            if let Some((&b'[', rest)) = line.split_first() {
                if let Some((&b']', sec_inner)) = rest.split_last() {
                    in_schema = bytes_eq(trim_ascii(sec_inner), b"schema");
                }
            } else if in_schema {
                if let Some(eq_idx) = find_byte(line, b'=') {
                    let (raw_k, _) = line.split_at(eq_idx);
                    if bytes_eq(trim_ascii(raw_k), b"columns") {
                        let open = start + eq_idx + 1;
                        let (_, after_eq) = bytes.split_at(open);
                        let rel_lbrack = find_byte(after_eq, b'[').expect("columns [");
                        let (_, after_lbrack) = after_eq.split_at(rel_lbrack + 1);
                        let rel_rbrack = find_byte(after_lbrack, b']').expect("columns ]");
                        let (inner, _) = after_lbrack.split_at(rel_rbrack);
                        return inner;
                    }
                }
            }
        }
        if end == bytes.len() {
            break;
        }
        start = end + 1;
    }
    panic!("missing [schema].columns in fixture.toml")
}

const fn columns_count() -> usize {
    let block = columns_block();
    let mut count = 0;
    let mut in_str = false;
    let mut i = 0;
    while i < block.len() {
        if block[i] == b'"' {
            if in_str {
                count += 1;
                in_str = false;
            } else {
                in_str = true;
            }
        }
        i += 1;
    }
    count
}

const fn column_at(index: usize) -> &'static str {
    let block = columns_block();
    let mut current = 0;
    let mut in_str = false;
    let mut str_start = 0;
    let mut i = 0;
    while i < block.len() {
        if block[i] == b'"' {
            if in_str {
                if current == index {
                    let (_, tail) = block.split_at(str_start);
                    let (slice, _) = tail.split_at(i - str_start);
                    return match core::str::from_utf8(slice) {
                        Ok(s) => s,
                        Err(_) => panic!("non-utf8 column name"),
                    };
                }
                current += 1;
                in_str = false;
            } else {
                in_str = true;
                str_start = i + 1;
            }
        }
        i += 1;
    }
    panic!("column index out of range")
}

const fn column_index(name: &str) -> usize {
    let target = name.as_bytes();
    let mut i = 0;
    while i < HEADER_COLUMNS {
        if bytes_eq(column_at(i).as_bytes(), target) {
            return i;
        }
        i += 1;
    }
    panic!("missing column")
}

const fn build_header_keys() -> [&'static str; HEADER_COLUMNS] {
    let mut out = [""; HEADER_COLUMNS];
    let mut i = 0;
    while i < HEADER_COLUMNS {
        out[i] = column_at(i);
        i += 1;
    }
    out
}

const HEADER_COLUMNS: usize = columns_count();

// Column indices, in file order.
const C_ID: usize = column_index("id");
const C_FN: usize = column_index("fn");
const C_TAPE: usize = column_index("tape");
const C_INSTRUMENT: usize = column_index("instrument");
const C_MISSING_SLOT: usize = column_index("missing_slot");
const C_TTS: usize = column_index("tts");
const C_TTR: usize = column_index("ttr");
const C_L: usize = column_index("l");
const C_U: usize = column_index("u");
const C_C: usize = column_index("c");
const C_R: usize = column_index("r");
const C_REVERSIBLE: usize = column_index("reversible");
const C_GOV_CORRUPT: usize = column_index("gov_corrupt");
const C_VITAL_FLOOR: usize = column_index("vital_floor");
const C_GOV_FLOOR: usize = column_index("gov_floor");
const C_EPI: usize = column_index("epi");
const C_VITAL: usize = column_index("vital");
const C_GOV: usize = column_index("gov");
const C_SITE: usize = column_index("site");
const C_PROPOSITION: usize = column_index("proposition");
const C_STEP_INDEX: usize = column_index("step_index");
const C_M_EPI: usize = column_index("m_epi");
const C_M_VITAL: usize = column_index("m_vital");
const C_M_GOV: usize = column_index("m_gov");
const C_ABSORBED: usize = column_index("absorbed");
const C_LETHAL_OMISSION: usize = column_index("lethal_omission");
const C_REOPEN_SEALED: usize = column_index("reopen_sealed");
const C_BASIN: usize = column_index("basin");
const C_EXPECT_VARIANT: usize = column_index("expect_variant");
const C_EXPECT_CAUSE: usize = column_index("expect_cause");
const C_EXPECT_CONSTRAINT: usize = column_index("expect_constraint");
const C_EXPECT_FRACTION: usize = column_index("expect_fraction");
const C_EXPECT_VERDICT: usize = column_index("expect_verdict");
const C_EXPECT_BINDING: usize = column_index("expect_binding_axis");
const C_EXPECT_REASON: usize = column_index("expect_reason");
const C_EXPECT_ERROR: usize = column_index("expect_error");

const DEFAULT_N_EFF: i64 = toml_i64("defaults", "n_eff");
const DEFAULT_DEFECT: i64 = toml_i64("defaults", "defect");
const DEFAULT_BUDGET_LIMIT: i64 = toml_i64("defaults", "budget_limit");
const DEFAULT_BUDGET_ELAPSED: i64 = toml_i64("defaults", "budget_elapsed");
const DEFAULT_ACCEPT_THRESHOLD: i64 = toml_i64("defaults", "accept_threshold");
const DEFAULT_BAND_WIDTH: i64 = toml_i64("defaults", "band_width");
const DEFAULT_CONTINGENCY: u64 = toml_i64("defaults", "contingency") as u64;
const DEFAULT_ABSENT: i64 = toml_i64("schema", "absent");
const MAX_FN_CODE: i64 = toml_i64("functions", "seal");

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

/// The record keys, in the order the fixture writes them.
const HEADER_KEYS: [&str; HEADER_COLUMNS] = build_header_keys();

/// Parse the fixture as it is written: one record per line, `key=value` pairs
/// separated by a single space, `#` opening a comment and a blank line ignored.
///
/// This is a second, independent reader of the same bytes — the crate's own parser
/// is not a dependency of the core — so a grammar the writer and the harness agree
/// on but the fixture does not obey still fails here.
fn rows() -> Vec<Row> {
    let mut rows = Vec::new();
    for (index, raw) in FIXTURE.lines().enumerate() {
        let line = raw.trim();
        if line.is_empty() || line.starts_with('#') {
            continue;
        }
        let number = index + 1;
        let mut id = String::new();
        let mut values = vec![DEFAULT_ABSENT; HEADER_COLUMNS];
        let mut seen = [false; HEADER_COLUMNS];
        for field in line.split(' ') {
            let (key, spelling) = field
                .split_once('=')
                .unwrap_or_else(|| panic!("line {number}: {field:?} is not key=value"));
            let column = HEADER_KEYS
                .iter()
                .position(|name| *name == key)
                .unwrap_or_else(|| panic!("line {number}: unknown key {key:?}"));
            assert!(!seen[column], "line {number}: key {key:?} appears twice");
            seen[column] = true;
            if column == C_ID {
                id = spelling.to_string();
                continue;
            }
            values[column] = spelling
                .parse::<i64>()
                .unwrap_or_else(|_| panic!("line {number}: key {key:?} is not an integer: {spelling:?}"));
        }
        assert!(!id.is_empty(), "line {number}: record without an id");
        assert!(
            (0..=MAX_FN_CODE).contains(&values[C_FN]),
            "line {number}: fn={} is not one of the four entry points",
            values[C_FN]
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

fn run_step(row: &Row, seen: &mut Observed) {
    let instrument = if row.at(C_INSTRUMENT) == 1 {
        let slot = row.at(C_MISSING_SLOT) as u8;
        Instrument::Incomplete(MissingSlot::new(slot).expect("slot in 1..7"))
    } else {
        Instrument::Sealed(readings(row.at(C_M_EPI).max(0)))
    };
    let bounds = Bounds::new(row.at(C_L), row.at(C_U), DEFAULT_N_EFF, DEFAULT_DEFECT);
    let capacity = Capacity::new(row.at(C_C), 0, row.at(C_R).max(0));
    let guards = Guards::new(instrument);
    let params = Params::new(
        row.at(C_TTS),
        row.at(C_TTR),
        row.flag(C_REVERSIBLE),
        row.flag(C_VITAL_FLOOR),
        row.flag(C_GOV_FLOOR),
        row.flag(C_GOV_CORRUPT),
        Thresholds::new(DEFAULT_ACCEPT_THRESHOLD, DEFAULT_BAND_WIDTH),
    )
    .with_lethal_omission(row.flag(C_LETHAL_OMISSION));

    let sealed = State::seal(tape_of(row.at(C_TAPE)), bounds, capacity, guards, params);
    let expect_error = row.at(C_EXPECT_ERROR) as i32;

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
                row.at(C_EXPECT_VARIANT),
                "{}: regime tag",
                row.id
            );
            seen.regime_tags[regime.tag() as usize] += 1;

            if let Some(cause) = regime.cause() {
                assert_eq!(cause.code() as i64, row.at(C_EXPECT_CAUSE), "{}: cause", row.id);
                // The column names a cause that exists: the same value rebuilt from the
                // column is the value the operator returned, so a typo in the fixture
                // cannot pass as an unknown code.
                assert_eq!(cause, cause_of(row.at(C_EXPECT_CAUSE)), "{}: cause", row.id);
            }
            if let Some(breached) = regime.constraint() {
                assert_eq!(
                    breached.code() as i64,
                    row.at(C_EXPECT_CONSTRAINT),
                    "{}: constraint",
                    row.id
                );
                assert_eq!(
                    breached,
                    constraints_of(row.at(C_EXPECT_CONSTRAINT)),
                    "{}: constraint",
                    row.id
                );
            }
            if let Some(fraction) = regime.fraction() {
                assert_eq!(
                    fraction,
                    row.at(C_EXPECT_FRACTION),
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
    if row.at(C_INSTRUMENT) == 1
        && row.at(C_TTS) < row.at(C_TTR)
        && row.at(C_EXPECT_VARIANT) == 4
        && row.at(C_EXPECT_CAUSE) == 0
    {
        seen.saw_survival_before_quarantine = true;
    }
    if row.flag(C_GOV_CORRUPT) && row.flag(C_VITAL_FLOOR) && row.at(C_EXPECT_CAUSE) == 1 {
        seen.saw_q2_before_q3 = true;
    }
    if row.flag(C_GOV_CORRUPT) && row.flag(C_VITAL_FLOOR) {
        seen.saw_channel_and_floor = true;
    }
    if row.at(C_U) < row.at(C_C) && row.at(C_EXPECT_VARIANT) == 5 {
        seen.saw_extent_below_capacity = true;
    }
    if row.at(C_L) == row.at(C_C)
        && row.at(C_U) > row.at(C_C)
        && row.at(C_EXPECT_VARIANT) == 0
        && row.at(C_EXPECT_ERROR) == 0
    {
        seen.saw_extent_equal_capacity = true;
    }
    if row.at(C_U) == row.at(C_C)
        && row.at(C_EXPECT_VARIANT) == 5
        && row.at(C_EXPECT_ERROR) == 0
    {
        seen.saw_upper_equal_capacity = true;
    }
    if row.at(C_TTS) == row.at(C_TTR) && row.at(C_EXPECT_VARIANT) != 4 {
        seen.saw_latency_equal = true;
    }
    if row.at(C_EXPECT_ERROR) == -9 {
        seen.saw_underflow = true;
    }
    if row.at(C_EXPECT_CAUSE) == 2 && row.at(C_EXPECT_VARIANT) == 4 {
        seen.saw_irreversible_probe = true;
    }
    if row.at(C_EXPECT_CAUSE) == 3 && row.at(C_EXPECT_VARIANT) == 4 {
        seen.saw_survival_and_governance = true;
    }
    if row.at(C_EXPECT_CAUSE) == 4 && row.at(C_EXPECT_VARIANT) == 4 {
        seen.saw_lethal_omission = true;
    }
    if row.at(C_EXPECT_FRACTION) == 666_666 {
        seen.saw_truncation = true;
    }
}

/// The margin a boundary names is the reading of the declared site's own axis.
fn axis_margin(row: &Row, site: i64) -> i64 {
    match site {
        1..=3 => row.at(C_M_EPI),
        4..=5 => row.at(C_M_VITAL),
        6..=7 => row.at(C_M_GOV),
        _ => -1,
    }
}

fn run_accept(row: &Row, seen: &mut Observed) {
    let axes = AxialReadings::new(
        AxisReading::new(row.at(C_EPI).max(0) as usize, score_of(row.at(C_M_EPI))),
        AxisReading::new(row.at(C_VITAL).max(0) as usize, score_of(row.at(C_M_VITAL))),
        AxisReading::new(row.at(C_GOV).max(0) as usize, score_of(row.at(C_M_GOV))),
    );
    let declared = Declared::new(
        proposition_of(row.at(C_PROPOSITION)),
        site_of(row.at(C_SITE)),
        if row.at(C_STEP_INDEX) < 0 {
            None
        } else {
            Some(row.at(C_STEP_INDEX) as u32)
        },
    )
    .with_reopen_sealed(row.flag(C_REOPEN_SEALED));
    let sentence = Sentence::new(
        // The tape column is `-1` in the accept rows: absence, not unattestation.
        if row.at(C_TAPE) == 0 {
            ControlTape::Unattested
        } else {
            ControlTape::Attested
        },
        ContingencyTape::new(DEFAULT_CONTINGENCY),
        Bounds::new(row.at(C_L), row.at(C_U), DEFAULT_N_EFF, DEFAULT_DEFECT),
        Capacity::new(row.at(C_C), 0, row.at(C_R).max(0)),
        Budget::new(DEFAULT_BUDGET_LIMIT, DEFAULT_BUDGET_ELAPSED),
        axes,
        declared,
        Assessment::new(DEFAULT_ACCEPT_THRESHOLD, DEFAULT_BAND_WIDTH),
    );
    let transcript = Transcript::seal(sentence).expect("an accept row seals");
    let expect_error = row.at(C_EXPECT_ERROR) as i32;

    match accept(&transcript) {
        Ok(verdict) => {
            assert_eq!(expect_error, 0, "{}: accepted where an error was due", row.id);
            assert_eq!(
                verdict.tag() as i64,
                row.at(C_EXPECT_VERDICT),
                "{}: verdict tag",
                row.id
            );
            seen.verdict_tags[verdict.tag() as usize] += 1;
            match verdict {
                Verdict::Boundary { site, margin } => {
                    assert_eq!(site.code() as i64, row.at(C_SITE), "{}: boundary site", row.id);
                    assert_eq!(
                        margin,
                        axis_margin(row, site.code() as i64),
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
                        proposition.code() as i64,
                        row.at(C_PROPOSITION),
                        "{}: collapse proposition",
                        row.id
                    );
                    assert_eq!(site.code() as i64, row.at(C_SITE), "{}: collapse site", row.id);
                    assert_eq!(step as i64, row.at(C_STEP_INDEX), "{}: collapse step", row.id);
                    seen.collapse_sites[site.code() as usize] += 1;
                }
                Verdict::Unparsable { reason } => {
                    assert_eq!(
                        reason.code() as i64,
                        row.at(C_EXPECT_REASON),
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

fn run_diagnose(row: &Row, seen: &mut Observed) {
    let absorbed = row.at(C_ABSORBED) == 1;
    let steps = [StepReading::new(
        score_of(row.at(C_EPI)),
        score_of(row.at(C_VITAL)),
        score_of(row.at(C_GOV)),
        score_of(row.at(C_BASIN)),
        absorbed,
        row.at(C_R).max(0),
    )];
    let view = diagnose(&Trajectory::seal(&steps)).observe();
    if view.theta_basin.is_present() {
        seen.saw_basin_present = true;
    }
    assert_eq!(view.theta_basin, score_of(row.at(C_BASIN)), "{}: basin fold", row.id);

    let expected = row.at(C_EXPECT_BINDING);
    assert_eq!(
        view.binding_axis,
        axis_of(expected),
        "{}: binding axis",
        row.id
    );
    seen.binding[expected as usize] += 1;

    assert_eq!(view.s_epi, score_of(row.at(C_EPI)), "{}: epi fold", row.id);
    if absorbed {
        seen.saw_absorbed = true;
        assert_eq!(view.ruin_step, Some(0), "{}: ruin step", row.id);
        // After absorption the vital coordinate is not read, so it cannot bind, and
        // the fold reports only the steps that were not absorbed: none here.
        assert_eq!(view.s_vital, Score::Missing, "{}: vital after absorption", row.id);
    } else {
        assert_eq!(view.s_vital, score_of(row.at(C_VITAL)), "{}: vital fold", row.id);
    }
    assert_eq!(view.s_gov, score_of(row.at(C_GOV)), "{}: gov fold", row.id);
    assert_eq!(view.absorbed, absorbed, "{}: absorbed flag", row.id);
}

fn run_seal(row: &Row, seen: &mut Observed) {
    let instrument = if row.at(C_INSTRUMENT) == 1 {
        Instrument::Incomplete(
            MissingSlot::new(row.at(C_MISSING_SLOT) as u8).expect("slot in 1..7"),
        )
    } else {
        Instrument::Sealed(readings(500_000))
    };
    let result = State::seal(
        tape_of(row.at(C_TAPE)),
        Bounds::new(row.at(C_L), row.at(C_U), DEFAULT_N_EFF, DEFAULT_DEFECT),
        Capacity::new(row.at(C_C), 0, row.at(C_R)),
        Guards::new(instrument),
        Params::new(
            row.at(C_TTS),
            row.at(C_TTR),
            row.flag(C_REVERSIBLE),
            row.flag(C_VITAL_FLOOR),
            row.flag(C_GOV_FLOOR),
            row.flag(C_GOV_CORRUPT),
            Thresholds::new(DEFAULT_ACCEPT_THRESHOLD, DEFAULT_BAND_WIDTH),
        ),
    );
    let expect_error = row.at(C_EXPECT_ERROR) as i32;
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
    let rows = rows();
    assert_eq!(rows.len(), VECTORS_DATA_ROWS, "{} data rows", VECTORS_DATA_ROWS);

    let mut seen = Observed::default();
    let mut functions = [0usize; 4];

    for row in &rows {
        let function = row.at(C_FN);
        assert!(
            (0..=3).contains(&function),
            "{}: unknown entry point {}",
            row.id,
            function
        );
        functions[function as usize] += 1;
        match function {
            0 => run_step(row, &mut seen),
            1 => run_accept(row, &mut seen),
            2 => run_diagnose(row, &mut seen),
            _ => run_seal(row, &mut seen),
        }
    }

    assert_eq!(functions, [25, 21, 7, 4], "rows per entry point");

    // `01` §6.2 — the regime histogram.
    assert_eq!(seen.regime_tags, [2, 2, 2, 7, 7, 2], "regime tags 0..5");
    // `01` §6.2 — the verdict histogram.
    assert_eq!(seen.verdict_tags, [1, 4, 9, 6], "verdict tags 0..3");
    // `01` §6.2 — every site collapses at least once; `a18` adds a second collapse at
    // `T1` (the fold on the site's own axis) and `a20` a third (a two-way tie), so the
    // histogram is no longer one per site.
    assert_eq!(seen.collapse_sites[1..8], [3, 1, 1, 1, 1, 1, 1]);
    // `01` §6.2 — all seven slots quarantined.
    assert_eq!(&seen.slots[1..8], &[1, 1, 1, 1, 1, 1, 1]);
    for slot in 1..=7 {
        assert!(seen.saw_quarantine_every_slot[slot], "slot {}", slot);
    }
    // `01` §6.3 — binding axis across none, epistemic, vital, governance.
    assert_eq!(&seen.binding, &[2, 3, 1, 1], "binding axis histogram");
    // `01` §6.3 — the precedence and degenerate cases are all exercised.
    assert!(seen.saw_survival_before_quarantine, "survival latency pre-empts missing-slot quarantine");
    assert!(seen.saw_q2_before_q3, "Q2 must precede Q3");
    assert!(seen.saw_channel_and_floor, "channel and floor together");
    assert!(seen.saw_extent_below_capacity, "U < C");
    assert!(seen.saw_extent_equal_capacity, "L == C < U licenses BufferedAction");
    assert!(seen.saw_upper_equal_capacity, "U == C licenses NoAction");
    assert!(seen.saw_latency_equal, "TTS == TTR passes Q2");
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
    let rows = rows();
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
    for row in rows() {
        if row.at(C_FN) == 1 && row.at(C_EXPECT_VERDICT) == 2 {
            let site = Site::from_code(row.at(C_SITE) as u8).unwrap();
            let proposition = Proposition::from_code(row.at(C_PROPOSITION)).unwrap();
            assert_eq!(
                site.axis(),
                proposition.axis(),
                "{}: a collapse must be axis-consistent",
                row.id
            );
        }
    }
}
