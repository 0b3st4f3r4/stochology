//! The fixture schema: one record per line, spelled `key=value`, its parser and
//! its renderer.
//!
//! This module knows the *shape* of a vector and nothing about its meaning. The
//! key names and their indices are the only vocabulary the harness shares with
//! the fixture, and they are declared once, here, so a key that moves is a compile
//! error rather than a silent mis-reading.
//!
//! The grammar, which is the whole of it:
//!
//! * a line whose first non-blank character is `#` is a comment; a blank line is
//!   ignored; every other line is exactly one record;
//! * a record is a sequence of `key=value` pairs separated by exactly one space,
//!   with no leading or trailing space, no tab and no carriage return;
//! * the keys are the names in [`HEADER`]; a key that is not one of them, a key
//!   that appears twice on a line, a field without `=` and a value that is not an
//!   integer are all errors, each naming its line and its key;
//! * a key that does not appear is absent, and absence reads as [`Row::ABSENT`]
//!   while `present: [bool; COLUMNS]` tracks explicit key presence so an explicit
//!   `-1` round-trips distinctly from an omitted key;
//! * the canonical order of [`HEADER`] is how the file is written, so a human can
//!   read it in columns, but the parser does not depend on it: a record whose keys
//!   are shuffled parses to the same row.
//!
//! A record must carry the keys its function always carries — see
//! [`required_keys`] and the crate README. Without that rule a key dropped by
//! accident would read as absence and the row would be judged on a value it never
//! declared, which is the one failure the fixture exists to prevent.

pub(crate) const FIXTURE_TOML: &str = include_str!("../fixture.toml");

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
    let mut saw_digit = false;
    let mut i = 0;
    while i < digits.len() {
        let b = digits[i];
        if b == b'_' {
            assert!(saw_digit, "leading underscore in fixture.toml");
            i += 1;
            continue;
        }
        assert!(b >= b'0' && b <= b'9', "invalid digit in fixture.toml");
        saw_digit = true;
        acc = acc * 10 + (b - b'0') as i64;
        i += 1;
    }
    assert!(saw_digit, "no digits in fixture.toml");
    if neg { -acc } else { acc }
}

pub(crate) const fn toml_i64(toml: &str, section: &str, key: &str) -> i64 {
    let bytes = toml.as_bytes();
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

const fn columns_block(toml: &str) -> &[u8] {
    let bytes = toml.as_bytes();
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

const fn toml_columns_count(toml: &str) -> usize {
    let block = columns_block(toml);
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
    assert!(!in_str, "unterminated string in fixture.toml columns");
    count
}

const fn toml_column_at(toml: &str, index: usize) -> &str {
    let block = columns_block(toml);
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
                        Err(_) => panic!("non-utf8 column name in fixture.toml"),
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
    panic!("column index out of range in fixture.toml")
}

const fn toml_column_index(toml: &str, name: &str) -> usize {
    let target = name.as_bytes();
    let count = toml_columns_count(toml);
    let mut i = 0;
    while i < count {
        if bytes_eq(toml_column_at(toml, i).as_bytes(), target) {
            return i;
        }
        i += 1;
    }
    panic!("missing column in fixture.toml")
}

const fn build_header() -> [&'static str; COLUMNS] {
    let mut out = [""; COLUMNS];
    let mut i = 0;
    while i < COLUMNS {
        out[i] = toml_column_at(FIXTURE_TOML, i);
        i += 1;
    }
    out
}

/// Total number of columns, `id` included.
pub const COLUMNS: usize = toml_columns_count(FIXTURE_TOML);

pub const C_ID: usize = toml_column_index(FIXTURE_TOML, "id");
pub const C_FN: usize = toml_column_index(FIXTURE_TOML, "fn");
pub const C_TAPE: usize = toml_column_index(FIXTURE_TOML, "tape");
pub const C_INSTRUMENT: usize = toml_column_index(FIXTURE_TOML, "instrument");
pub const C_MISSING_SLOT: usize = toml_column_index(FIXTURE_TOML, "missing_slot");
pub const C_TTS: usize = toml_column_index(FIXTURE_TOML, "tts");
pub const C_TTR: usize = toml_column_index(FIXTURE_TOML, "ttr");
pub const C_L: usize = toml_column_index(FIXTURE_TOML, "l");
pub const C_U: usize = toml_column_index(FIXTURE_TOML, "u");
pub const C_C: usize = toml_column_index(FIXTURE_TOML, "c");
pub const C_R: usize = toml_column_index(FIXTURE_TOML, "r");
pub const C_REVERSIBLE: usize = toml_column_index(FIXTURE_TOML, "reversible");
pub const C_GOV_CORRUPT: usize = toml_column_index(FIXTURE_TOML, "gov_corrupt");
pub const C_VITAL_FLOOR: usize = toml_column_index(FIXTURE_TOML, "vital_floor");
pub const C_GOV_FLOOR: usize = toml_column_index(FIXTURE_TOML, "gov_floor");
pub const C_EPI: usize = toml_column_index(FIXTURE_TOML, "epi");
pub const C_VITAL: usize = toml_column_index(FIXTURE_TOML, "vital");
pub const C_GOV: usize = toml_column_index(FIXTURE_TOML, "gov");
pub const C_SITE: usize = toml_column_index(FIXTURE_TOML, "site");
pub const C_PROPOSITION: usize = toml_column_index(FIXTURE_TOML, "proposition");
pub const C_STEP_INDEX: usize = toml_column_index(FIXTURE_TOML, "step_index");
/// The three per-axis weakest readings of an accept row. Absence is Missing; the
/// Leontief fold is the minimum of the three, so a fixture that repeated one cell
/// on all three axes could never discriminate it.
pub const C_M_EPI: usize = toml_column_index(FIXTURE_TOML, "m_epi");
pub const C_M_VITAL: usize = toml_column_index(FIXTURE_TOML, "m_vital");
pub const C_M_GOV: usize = toml_column_index(FIXTURE_TOML, "m_gov");
pub const C_ABSORBED: usize = toml_column_index(FIXTURE_TOML, "absorbed");
pub const C_LETHAL_OMISSION: usize = toml_column_index(FIXTURE_TOML, "lethal_omission");
pub const C_REOPEN_SEALED: usize = toml_column_index(FIXTURE_TOML, "reopen_sealed");
pub const C_BASIN_UNVERIFIED: usize = toml_column_index(FIXTURE_TOML, "basin_unverified");
pub const C_BASIN: usize = toml_column_index(FIXTURE_TOML, "basin");
pub const C_EXPECT_VARIANT: usize = toml_column_index(FIXTURE_TOML, "expect_variant");
pub const C_EXPECT_CAUSE: usize = toml_column_index(FIXTURE_TOML, "expect_cause");
pub const C_EXPECT_CONSTRAINT: usize = toml_column_index(FIXTURE_TOML, "expect_constraint");
pub const C_EXPECT_FRACTION: usize = toml_column_index(FIXTURE_TOML, "expect_fraction");
pub const C_EXPECT_VERDICT: usize = toml_column_index(FIXTURE_TOML, "expect_verdict");
pub const C_EXPECT_BINDING: usize = toml_column_index(FIXTURE_TOML, "expect_binding_axis");
pub const C_EXPECT_REASON: usize = toml_column_index(FIXTURE_TOML, "expect_reason");
pub const C_EXPECT_ERROR: usize = toml_column_index(FIXTURE_TOML, "expect_error");

/// The four entry points the fixture drives. The numbering is the fixture's.
pub const FN_STEP: i64 = toml_i64(FIXTURE_TOML, "functions", "step");
pub const FN_ACCEPT: i64 = toml_i64(FIXTURE_TOML, "functions", "accept");
pub const FN_DIAGNOSE: i64 = toml_i64(FIXTURE_TOML, "functions", "diagnose");
pub const FN_SEAL: i64 = toml_i64(FIXTURE_TOML, "functions", "seal");

/// The keys, in the order the file writes them.
pub const HEADER: [&str; COLUMNS] = build_header();

/// The keys a `step` record always carries: the sentence the entry point reads.
const REQUIRED_STEP: &[&str] = &[
    "fn",
    "tape",
    "instrument",
    "missing_slot",
    "tts",
    "ttr",
    "l",
    "u",
    "c",
    "r",
    "reversible",
];

/// The keys an `accept` record always carries. The tape column is absent in these
/// rows — an accept sentence is attested by construction — so demanding it would
/// invent a field the entry point does not take from the fixture.
const REQUIRED_ACCEPT: &[&str] = &["fn", "l", "u", "c", "epi", "vital", "gov", "site"];

/// The keys a `diagnose` record always carries.
const REQUIRED_DIAGNOSE: &[&str] = &["fn", "absorbed", "expect_binding_axis", "expect_error"];

/// The keys a `seal` record always carries.
const REQUIRED_SEAL: &[&str] = &[
    "fn",
    "tape",
    "instrument",
    "missing_slot",
    "tts",
    "ttr",
    "u",
    "c",
    "r",
    "reversible",
];

/// The key every record carries whatever its function: the entry point. It is not
/// in the per-function sets because no record can be judged without it.
///
/// `expect_error` is required of `diagnose` only, and only because that entry
/// point has no other expectation column to fall back on; a step, accept or seal
/// record whose expectation is a success states it through `expect_variant`,
/// `expect_verdict` and the entry point itself.
const REQUIRED_ALWAYS: &[&str] = &["fn"];

/// The keys a record of function `function` must carry besides `id`.
///
/// The set is the intersection of what the harness dereferences for that entry
/// point and what every row of that function in the corpus states. Everything
/// else is genuinely optional — a `step` row that never probes has no
/// `expect_fraction`, and its absence is the honest spelling of that — so the
/// rule refuses an omission only where the omission would silently change the
/// judgement.
pub fn required_keys(function: i64) -> &'static [&'static str] {
    match function {
        FN_STEP => REQUIRED_STEP,
        FN_ACCEPT => REQUIRED_ACCEPT,
        FN_DIAGNOSE => REQUIRED_DIAGNOSE,
        FN_SEAL => REQUIRED_SEAL,
        _ => &["fn"],
    }
}

/// The key a boundary verdict reads its margin from: the axis the declared site
/// sits on. A boundary names one site and reads that site's own axis, so the
/// margin a `verdict=1` record must carry depends on its `site`.
pub fn axis_margin_key(site: i64) -> Option<&'static str> {
    match site {
        1..=3 => Some("m_epi"),
        4..=5 => Some("m_vital"),
        6..=7 => Some("m_gov"),
        _ => None,
    }
}

/// The keys the record's own expectation cannot be read without, beyond the ones
/// its function always carries.
///
/// A record whose `expect_error` is not `0` declares only the code it expects and
/// needs nothing more. A `step` record that expects success names the regime it
/// expects. An `accept` record names its verdict, and then, by verdict, the site's
/// own margin (1), the proposition and its step (2) or the reason (3).
fn conditional_keys(row: &Row) -> Vec<&'static str> {
    let mut keys: Vec<&'static str> = Vec::new();
    if row.is_present(C_EXPECT_ERROR) && row.at(C_EXPECT_ERROR) != 0 {
        return keys;
    }
    match row.function() {
        FN_STEP => keys.push("expect_variant"),
        FN_ACCEPT => {
            match row.at(C_EXPECT_VERDICT) {
                1 => {
                    if let Some(key) = axis_margin_key(row.at(C_SITE)) {
                        keys.push(key);
                    }
                }
                2 => {
                    keys.push("proposition");
                    keys.push("step_index");
                }
                3 => keys.push("expect_reason"),
                _ => {}
            }
            keys.push("expect_verdict");
        }
        _ => {}
    }
    keys
}

/// The column a key names, if the key is one of the declared ones.
pub fn column_of(key: &str) -> Option<usize> {
    HEADER.iter().position(|name| *name == key)
}

/// One fixture record. `values[column]` is the column's integer; `present[column]`
/// tracks explicit presence so `-1` values never collide with `Row::ABSENT`; `id` is
/// the record's name, which is a label and not a number.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Row {
    pub id: String,
    pub values: [i64; COLUMNS],
    pub present: [bool; COLUMNS],
}

impl Row {
    /// The marker of an absent field, written by the parser and never by the
    /// fixture: a record says nothing about a field by not naming its key.
    ///
    /// The value is the one `stoch-core` already uses for a missing reading, so
    /// absence has one spelling in the whole harness.
    pub const ABSENT: i64 = toml_i64(FIXTURE_TOML, "schema", "absent");

    /// A row with every field absent.
    pub fn new(id: &str) -> Row {
        Row {
            id: id.to_string(),
            values: [Row::ABSENT; COLUMNS],
            present: [false; COLUMNS],
        }
    }

    pub fn set(&mut self, column: usize, value: i64) -> &mut Row {
        assert!(column < COLUMNS, "column {column} out of range");
        self.values[column] = value;
        self.present[column] = true;
        self
    }

    pub fn at(&self, column: usize) -> i64 {
        assert!(column < COLUMNS, "column {column} out of range");
        self.values[column]
    }

    /// The fixture writes `1` for a set flag and says nothing for an unset one;
    /// only `1` is true.
    pub fn flag(&self, column: usize) -> bool {
        self.at(column) == 1
    }

    pub fn function(&self) -> i64 {
        self.at(C_FN)
    }

    /// Whether the record states this field at all.
    pub fn is_present(&self, column: usize) -> bool {
        assert!(column < COLUMNS, "column {column} out of range");
        self.present[column]
    }
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct ParseError {
    pub line: usize,
    pub message: String,
}

impl ParseError {
    fn new(line: usize, message: impl Into<String>) -> ParseError {
        ParseError {
            line,
            message: message.into(),
        }
    }
}

impl core::fmt::Display for ParseError {
    fn fmt(&self, f: &mut core::fmt::Formatter<'_>) -> core::fmt::Result {
        write!(f, "vectors line {}: {}", self.line, self.message)
    }
}

/// Parse the fixture. Comments and blank lines are skipped; any other deviation
/// is an error carrying its line number and, where there is one, the key's name.
pub fn parse(text: &str) -> Result<Vec<Row>, ParseError> {
    let mut rows = Vec::new();
    for (index, raw) in text.split('\n').enumerate() {
        let line_number = index + 1;
        if raw.contains('\r') {
            return Err(ParseError::new(
                line_number,
                "carriage return: the fixture is spelled with LF only",
            ));
        }
        let line = raw.trim();
        if line.is_empty() || line.starts_with('#') {
            continue;
        }
        if line != raw {
            return Err(ParseError::new(
                line_number,
                "leading or trailing whitespace: pairs are separated by exactly one space",
            ));
        }
        if raw.contains('\t') {
            return Err(ParseError::new(
                line_number,
                "tab: pairs are separated by exactly one space",
            ));
        }
        if raw.contains(',') {
            return Err(ParseError::new(
                line_number,
                "comma: a record is key=value pairs, not CSV",
            ));
        }
        rows.push(parse_record(raw, line_number)?);
    }
    Ok(rows)
}

fn parse_record(line: &str, line_number: usize) -> Result<Row, ParseError> {
    let mut seen = [false; COLUMNS];
    let mut row = Row::new("");
    let mut function: Option<i64> = None;

    for field in line.split(' ') {
        if field.is_empty() {
            return Err(ParseError::new(
                line_number,
                "two spaces: pairs are separated by exactly one space",
            ));
        }
        let Some((key, spelling)) = field.split_once('=') else {
            return Err(ParseError::new(
                line_number,
                format!("field {field:?} is not key=value"),
            ));
        };
        let Some(column) = column_of(key) else {
            return Err(ParseError::new(
                line_number,
                format!("unknown key {key:?}; the keys are the declared schema"),
            ));
        };
        if seen[column] {
            return Err(ParseError::new(
                line_number,
                format!("key {key:?} appears twice on the same record"),
            ));
        }
        seen[column] = true;
        if column == C_ID {
            if spelling.is_empty() {
                return Err(ParseError::new(line_number, "empty id"));
            }
            row.id = spelling.to_string();
            continue;
        }
        let value: i64 = spelling.parse().map_err(|_| {
            ParseError::new(
                line_number,
                format!("key {key:?} is not an integer: {spelling:?}"),
            )
        })?;
        row.set(column, value);
        if column == C_FN {
            function = Some(value);
        }
    }

    if row.id.is_empty() {
        return Err(ParseError::new(line_number, "record without an id"));
    }
    let Some(function) = function else {
        return Err(ParseError::new(
            line_number,
            format!("record {} names no function", row.id),
        ));
    };
    if !matches!(function, FN_STEP | FN_ACCEPT | FN_DIAGNOSE | FN_SEAL) {
        return Err(ParseError::new(
            line_number,
            format!("record {}: fn={function} is not one of the four entry points", row.id),
        ));
    }
    for key in REQUIRED_ALWAYS.iter().chain(required_keys(function)) {
        let column = column_of(key).expect("a required key is a declared key");
        if !seen[column] {
            return Err(ParseError::new(
                line_number,
                format!(
                    "record {} is missing key {key:?}, which every fn={function} record carries",
                    row.id
                ),
            ));
        }
    }
    for key in conditional_keys(&row) {
        let column = column_of(key).expect("a required key is a declared key");
        if !seen[column] {
            return Err(ParseError::new(
                line_number,
                format!(
                    "record {} is missing key {key:?}, which its declared expectation reads",
                    row.id
                ),
            ));
        }
    }
    Ok(row)
}

/// Render records back to the fixture's own spelling: one record per line, keys in
/// the canonical order, absent fields omitted.
///
/// `parse(render(rows))` is the identity on rows the parser accepts, which is what
/// lets the corruption test mutate a real file rather than a synthetic one. The
/// three comment lines the shipped fixture opens with are not data and are not
/// written here, so the generated corpus does not claim to be the normative file.
pub fn render(rows: &[Row]) -> String {
    let mut out = String::new();
    for row in rows {
        out.push_str("id=");
        out.push_str(&row.id);
        for (column, header) in HEADER.iter().enumerate().take(COLUMNS).skip(1) {
            if !row.is_present(column) {
                continue;
            }
            let value = row.at(column);
            out.push(' ');
            out.push_str(header);
            out.push('=');
            out.push_str(&value.to_string());
        }
        out.push('\n');
    }
    out
}

/// The column a row's expectation actually reads, so a corruption test can pick
/// a cell whose change must be visible. Returns `None` for a row whose only
/// expectation is that it succeeds.
pub fn expectation_column(row: &Row) -> Option<usize> {
    if row.at(C_EXPECT_ERROR) != 0 {
        return Some(C_EXPECT_ERROR);
    }
    match row.function() {
        FN_STEP => Some(C_EXPECT_VARIANT),
        FN_ACCEPT => Some(C_EXPECT_VERDICT),
        FN_DIAGNOSE => Some(C_EXPECT_BINDING),
        FN_SEAL => Some(C_EXPECT_ERROR),
        _ => None,
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    /// One `accept` record in the canonical order: a boundary at `T2`, which reads
    /// `m_epi` and therefore states it.
    const RECORD: &str = "id=r01 fn=1 l=200 u=400 c=120 epi=1 vital=1 gov=1 site=2 m_epi=101000 expect_verdict=1 expect_error=0";

    fn one(text: &str) -> Row {
        let mut rows = parse(text).expect("the record parses");
        assert_eq!(rows.len(), 1);
        rows.pop().expect("one record")
    }

    #[test]
    fn the_key_order_carries_no_meaning() {
        let canonical = one(&format!("{RECORD}\n"));
        let fields: Vec<&str> = RECORD.split(' ').collect();

        let mut reversed = fields.clone();
        reversed.reverse();
        let mut rotated = fields.clone();
        rotated.rotate_left(4);
        let mut swapped = fields.clone();
        swapped.swap(1, 9);

        for order in [reversed, rotated, swapped] {
            let text = format!("{}\n", order.join(" "));
            assert_eq!(one(&text), canonical, "{text}");
        }
        // And the rendering comes back in the canonical order whatever came in.
        assert_eq!(render(&[canonical]), format!("{RECORD}\n"));
    }

    #[test]
    fn an_absent_key_is_absent_and_is_not_written() {
        let row = one("id=r02 fn=3 tape=1 instrument=0 missing_slot=0 tts=10 ttr=10 u=400 c=120 r=0 reversible=1 expect_error=0\n");
        assert_eq!(row.at(C_L), Row::ABSENT, "a key the record omits is absent");
        assert!(!row.is_present(C_L));
        let text = render(std::slice::from_ref(&row));
        assert!(!text.contains(" l="), "{text}");
        assert!(!text.contains("=-1"), "no absence is written as a value: {text}");
        assert_eq!(one(&text), row, "render drops it and parse restores it");
    }

    #[test]
    fn comments_and_blank_lines_carry_no_record() {
        let text = "# a comment\n\n   \n  # an indented comment\nid=r03 fn=2 absorbed=1 expect_binding_axis=2 expect_error=0\n";
        let rows = parse(text).expect("parses");
        assert_eq!(rows.len(), 1);
        assert_eq!(rows[0].id, "r03");
    }

    #[test]
    fn a_required_key_that_was_dropped_is_an_error() {
        let error = parse("id=r04 fn=1 l=200 u=400 c=120 epi=1 vital=1 gov=1 expect_error=0\n")
            .expect_err("a boundary record without its site cannot be judged");
        assert_eq!(error.line, 1);
        assert!(error.message.contains("missing key \"site\""), "{error}");
        assert!(error.message.contains("fn=1"), "{error}");

    }

    #[test]
    fn a_conditional_key_that_was_dropped_is_an_error() {
        let error = parse("id=r06 fn=1 l=200 u=400 c=120 epi=1 vital=1 gov=1 site=1 m_epi=101000 expect_error=0\n")
            .expect_err("a verdict record without its verdict cannot be declared");
        assert!(error.message.contains("missing key \"expect_verdict\""), "{error}");

        let error = parse("id=r07 fn=1 l=200 u=400 c=120 epi=1 vital=1 gov=1 site=1 expect_verdict=1 expect_error=0\n")
            .expect_err("a boundary names the margin of its own axis");
        assert!(error.message.contains("missing key \"m_epi\""), "{error}");

        let error = parse("id=r08 fn=1 l=200 u=400 c=120 epi=1 vital=1 gov=1 site=1 expect_verdict=2 expect_error=0\n")
            .expect_err("a collapse names the proposition it collapses at");
        assert!(error.message.contains("proposition"), "{error}");

        let error = parse("id=r09 fn=1 l=200 u=400 c=120 epi=1 vital=1 gov=1 site=1 expect_verdict=3 expect_error=0\n")
            .expect_err("an unparsable record names its reason");
        assert!(error.message.contains("expect_reason"), "{error}");

        let error = parse("id=r10 fn=0 tape=1 instrument=0 missing_slot=0 tts=10 ttr=10 l=200 u=400 c=120 r=0 reversible=1 expect_error=0\n")
            .expect_err("a step record that is not an error names its regime");
        assert!(error.message.contains("expect_variant"), "{error}");
    }

    #[test]
    fn an_unknown_key_names_the_key_and_the_line() {
        let error = parse("id=r11 fn=2 absorbed=1 expect_binding_axis=2 expect_error=0\nid=r12 fn=2 absorbed=1 expect_binding_axis=2 expect_error=0 verdict=1\n")
            .expect_err("an unknown key is not ignored");
        assert_eq!(error.line, 2);
        assert!(error.message.contains("unknown key \"verdict\""), "{error}");
    }

    #[test]
    fn the_deviations_are_each_an_error_on_their_line() {
        let base = "id=r13 fn=2 absorbed=1 expect_binding_axis=2 expect_error=0";
        for (text, needle) in [
            (format!("{base} id=r14\n"), "appears twice"),
            (format!("{base} extra\n"), "is not key=value"),
            (format!("{base}  absorbed=0\n"), "two spaces"),
            (format!("{base} \n"), "leading or trailing whitespace"),
            ("id=r15 fn=2 absorbed=1 expect_binding_axis=2 expect_error=zero\n".to_string(), "not an integer"),
            ("id=r16 fn=2 absorbed=1,expect_binding_axis=2 expect_error=0\n".to_string(), "not CSV"),
            ("id=r17\tfn=2 absorbed=1 expect_binding_axis=2 expect_error=0\n".to_string(), "tab"),
            (format!("{base}\r\n"), "carriage return"),
            ("id=r18 fn=9 absorbed=1 expect_binding_axis=2 expect_error=0\n".to_string(), "four entry points"),
            ("absorbed=1 expect_binding_axis=2 expect_error=0\n".to_string(), "without an id"),
        ] {
            let error = parse(&text).expect_err(&text);
            assert!(error.message.contains(needle), "{text}: {error}");
        }
    }

    #[test]
    fn a_rendered_corpus_round_trips() {
        let mut step = Row::new("r19");
        step.set(C_FN, FN_STEP)
            .set(C_TAPE, 1)
            .set(C_INSTRUMENT, 0)
            .set(C_MISSING_SLOT, 0)
            .set(C_TTS, 10)
            .set(C_TTR, 10)
            .set(C_L, 200)
            .set(C_U, 400)
            .set(C_C, 300)
            .set(C_R, 0)
            .set(C_REVERSIBLE, 1)
            .set(C_EXPECT_VARIANT, 1)
            .set(C_EXPECT_ERROR, 0);
        let mut diagnose = Row::new("r20");
        diagnose
            .set(C_FN, FN_DIAGNOSE)
            .set(C_ABSORBED, 1)
            .set(C_EXPECT_BINDING, 2)
            .set(C_EXPECT_ERROR, 0);
        let rows = vec![step, diagnose];
        assert_eq!(parse(&render(&rows)).expect("round trip"), rows);
    }

    #[test]
    fn toml_const_helpers_and_edge_errors_are_covered() {
        assert_eq!(trim_ascii(b" \t\r\nx\n\r\t "), b"x");
        assert_eq!(trim_ascii(b"   "), b"");
        assert_eq!(strip_comment(b"a = 1 # comment"), b"a = 1 ");
        assert_eq!(strip_comment(b"plain"), b"plain");
        assert!(bytes_eq(b"id", b"id"));
        assert!(!bytes_eq(b"id", b"fn"));
        assert!(!bytes_eq(b"id", b"ids"));
        assert_eq!(find_byte(b"a=b", b'='), Some(1));
        assert_eq!(find_byte(b"abc", b'='), None);
        assert_eq!(parse_const_i64(b" 1_000 "), 1000);
        assert_eq!(parse_const_i64(b" -7 "), -7);
        assert_eq!(toml_i64(FIXTURE_TOML, "functions", "step"), FN_STEP);
        assert!(!columns_block(FIXTURE_TOML).is_empty());
        assert_eq!(toml_columns_count(FIXTURE_TOML), COLUMNS);
        assert_eq!(toml_column_at(FIXTURE_TOML, 0), "id");
        assert_eq!(toml_column_index(FIXTURE_TOML, "id"), 0);
        assert_eq!(build_header(), HEADER);

        assert_eq!(required_keys(99), &["fn"]);
        assert_eq!(axis_margin_key(6), Some("m_gov"));
        assert_eq!(axis_margin_key(0), None);
        let gov_boundary = one("id=r21 fn=1 l=200 u=400 c=120 epi=1 vital=1 gov=1 site=6 m_gov=100 expect_verdict=1 expect_error=0\n");
        assert_eq!(expectation_column(&gov_boundary), Some(C_EXPECT_VERDICT));

        let empty_id = parse("id= fn=2 absorbed=1 expect_binding_axis=2 expect_error=0\n").unwrap_err();
        assert!(empty_id.message.contains("empty id"), "{empty_id}");
        let no_fn = parse("id=r22 absorbed=1 expect_binding_axis=2 expect_error=0\n").unwrap_err();
        assert!(no_fn.message.contains("names no function"), "{no_fn}");

        let mut unknown_fn = Row::new("r23");
        unknown_fn.set(C_FN, 99).set(C_EXPECT_ERROR, 0);
        assert_eq!(expectation_column(&unknown_fn), None);
    }

    #[test]
    fn omitted_expect_error_enforces_conditional_keys_and_minus_one_round_trips() {
        let err = parse("id=r24 fn=0 tape=1 instrument=0 missing_slot=0 tts=10 ttr=10 l=200 u=400 c=120 r=0 reversible=1\n")
            .expect_err("omitted expect_error on step must still require expect_variant");
        assert!(err.message.contains("missing key \"expect_variant\""), "{err}");

        let err_accept = parse("id=r25 fn=1 l=200 u=400 c=120 epi=1 vital=1 gov=1 site=1 m_epi=101000\n")
            .expect_err("omitted expect_error on accept must still require expect_verdict");
        assert!(err_accept.message.contains("missing key \"expect_verdict\""), "{err_accept}");

        let diag_err = one("id=r26 fn=2 absorbed=1 expect_binding_axis=2 expect_error=-1\n");
        assert!(diag_err.is_present(C_EXPECT_ERROR));
        assert_eq!(diag_err.at(C_EXPECT_ERROR), -1);
        let rendered = render(std::slice::from_ref(&diag_err));
        assert!(rendered.contains("expect_error=-1"), "{rendered}");
        assert_eq!(one(&rendered), diag_err);
    }
}
