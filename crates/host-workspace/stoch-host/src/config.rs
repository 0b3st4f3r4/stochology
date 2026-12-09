//! Runtime TOML configuration for `stoch-host` policy and physical watchdog bounds.
//!
//! Embedded defaults live in `host.toml` so there is a single canonical source of
//! operational thresholds, while deployments can override them via [`HostConfig::from_toml_file`]
//! or [`HostConfig::from_toml_str`].

use std::fs;
use std::path::Path;

use crate::solar::SolarWatchdogConfig;
use crate::HostError;

/// Canonical embedded default configuration from `host.toml`.
pub const DEFAULT_HOST_TOML: &str = include_str!("../host.toml");

/// Object-capability transport delegation policy parameters.
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub struct OcapPolicyConfig {
    /// Maximum allowed TTL in seconds for ephemeral Level-2 transport keys (`>= 1`).
    pub max_transport_deleg_ttl_secs: u64,
}

impl OcapPolicyConfig {
    /// Calibrated default OCap policy loaded at compile time from `host.toml`.
    #[must_use]
    pub const fn default_calibrated() -> Self {
        Self {
            max_transport_deleg_ttl_secs: const_toml_u64(
                DEFAULT_HOST_TOML,
                "ocap",
                "max_transport_deleg_ttl_secs",
            ),
        }
    }

    /// Validates OCap policy invariants.
    pub fn validate(self) -> Result<(), HostError> {
        if self.max_transport_deleg_ttl_secs == 0 {
            return Err(HostError::InvalidConfiguration(
                "ocap.max_transport_deleg_ttl_secs must be positive",
            ));
        }
        Ok(())
    }
}

/// Top-level validated `stoch-host` runtime policy configuration.
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub struct HostConfig {
    /// Level-2 transport delegation limits.
    pub ocap: OcapPolicyConfig,
    /// Energetic vital margin EMA and Schmitt-trigger thresholds.
    pub solar: SolarWatchdogConfig,
}

impl HostConfig {
    /// Parses and validates the embedded `host.toml` configuration.
    pub fn default_embedded() -> Result<Self, HostError> {
        Self::from_toml_str(DEFAULT_HOST_TOML)
    }

    /// Reads, parses, and validates a TOML configuration file from `path`.
    pub fn from_toml_file(path: impl AsRef<Path>) -> Result<Self, HostError> {
        let text = fs::read_to_string(path.as_ref()).map_err(|_| {
            HostError::InvalidConfiguration("failed reading host TOML configuration file")
        })?;
        Self::from_toml_str(&text)
    }

    /// Strictly parses and validates `HostConfig` from TOML text.
    ///
    /// Rejects unknown sections/keys, duplicate keys, missing required keys,
    /// malformed integer literals, and invalid threshold orderings.
    pub fn from_toml_str(input: &str) -> Result<Self, HostError> {
        #[derive(Clone, Copy, PartialEq, Eq)]
        enum Section {
            None,
            Ocap,
            Solar,
            SolarKappa,
        }

        let mut section = Section::None;

        let mut max_ttl: Option<u64> = None;
        let mut alpha_num: Option<i64> = None;
        let mut alpha_den: Option<i64> = None;
        let mut lvd_enter: Option<i64> = None;
        let mut lvd_recover: Option<i64> = None;
        let mut conserve_enter: Option<i64> = None;
        let mut conserve_recover: Option<i64> = None;
        let mut caution_enter: Option<i64> = None;
        let mut caution_recover: Option<i64> = None;
        let mut kappa_nominal: Option<i64> = None;
        let mut kappa_caution: Option<i64> = None;
        let mut kappa_conserve: Option<i64> = None;
        let mut kappa_pre_lvd_shutdown: Option<i64> = None;

        for raw_line in input.lines() {
            let line = strip_toml_comment(raw_line).trim();
            if line.is_empty() {
                continue;
            }
            if let Some(inner) = line.strip_prefix('[') {
                let header = inner
                    .strip_suffix(']')
                    .ok_or(HostError::InvalidConfiguration("unclosed TOML section header"))?
                    .trim();
                section = match header {
                    "ocap" => Section::Ocap,
                    "solar" => Section::Solar,
                    "solar.kappa_scale_millionths" => Section::SolarKappa,
                    _ => return Err(HostError::InvalidConfiguration("unknown TOML section")),
                };
                continue;
            }

            let (raw_key, raw_val) = line
                .split_once('=')
                .ok_or(HostError::InvalidConfiguration("expected key = value line"))?;
            let key = raw_key.trim();
            let val = raw_val.trim();

            match section {
                Section::None => {
                    return Err(HostError::InvalidConfiguration(
                        "key-value outside TOML section",
                    ))
                }
                Section::Ocap => match key {
                    "max_transport_deleg_ttl_secs" => {
                        set_unique(&mut max_ttl, parse_toml_u64(val)?)?;
                    }
                    _ => return Err(HostError::InvalidConfiguration("unknown [ocap] key")),
                },
                Section::Solar => match key {
                    "alpha_num" => set_unique(&mut alpha_num, parse_toml_i64(val)?)?,
                    "alpha_den" => set_unique(&mut alpha_den, parse_toml_i64(val)?)?,
                    "lvd_enter" => set_unique(&mut lvd_enter, parse_toml_i64(val)?)?,
                    "lvd_recover" => set_unique(&mut lvd_recover, parse_toml_i64(val)?)?,
                    "conserve_enter" => set_unique(&mut conserve_enter, parse_toml_i64(val)?)?,
                    "conserve_recover" => set_unique(&mut conserve_recover, parse_toml_i64(val)?)?,
                    "caution_enter" => set_unique(&mut caution_enter, parse_toml_i64(val)?)?,
                    "caution_recover" => set_unique(&mut caution_recover, parse_toml_i64(val)?)?,
                    _ => return Err(HostError::InvalidConfiguration("unknown [solar] key")),
                },
                Section::SolarKappa => match key {
                    "nominal" => set_unique(&mut kappa_nominal, parse_toml_i64(val)?)?,
                    "caution" => set_unique(&mut kappa_caution, parse_toml_i64(val)?)?,
                    "conserve" => set_unique(&mut kappa_conserve, parse_toml_i64(val)?)?,
                    "pre_lvd_shutdown" => {
                        set_unique(&mut kappa_pre_lvd_shutdown, parse_toml_i64(val)?)?;
                    }
                    _ => {
                        return Err(HostError::InvalidConfiguration(
                            "unknown [solar.kappa_scale_millionths] key",
                        ))
                    }
                },
            }
        }

        let ocap = OcapPolicyConfig {
            max_transport_deleg_ttl_secs: max_ttl
                .ok_or(HostError::InvalidConfiguration("missing ocap.max_transport_deleg_ttl_secs"))?,
        };
        let solar = SolarWatchdogConfig {
            alpha_num: alpha_num.ok_or(HostError::InvalidConfiguration("missing solar.alpha_num"))?,
            alpha_den: alpha_den.ok_or(HostError::InvalidConfiguration("missing solar.alpha_den"))?,
            lvd_enter: lvd_enter.ok_or(HostError::InvalidConfiguration("missing solar.lvd_enter"))?,
            lvd_recover: lvd_recover
                .ok_or(HostError::InvalidConfiguration("missing solar.lvd_recover"))?,
            conserve_enter: conserve_enter
                .ok_or(HostError::InvalidConfiguration("missing solar.conserve_enter"))?,
            conserve_recover: conserve_recover
                .ok_or(HostError::InvalidConfiguration("missing solar.conserve_recover"))?,
            caution_enter: caution_enter
                .ok_or(HostError::InvalidConfiguration("missing solar.caution_enter"))?,
            caution_recover: caution_recover
                .ok_or(HostError::InvalidConfiguration("missing solar.caution_recover"))?,
            kappa_nominal: kappa_nominal
                .ok_or(HostError::InvalidConfiguration("missing solar.kappa_scale_millionths.nominal"))?,
            kappa_caution: kappa_caution
                .ok_or(HostError::InvalidConfiguration("missing solar.kappa_scale_millionths.caution"))?,
            kappa_conserve: kappa_conserve
                .ok_or(HostError::InvalidConfiguration("missing solar.kappa_scale_millionths.conserve"))?,
            kappa_pre_lvd_shutdown: kappa_pre_lvd_shutdown.ok_or(HostError::InvalidConfiguration(
                "missing solar.kappa_scale_millionths.pre_lvd_shutdown",
            ))?,
        };

        ocap.validate()?;
        solar.validate()?;
        Ok(Self { ocap, solar })
    }
}

fn set_unique<T>(slot: &mut Option<T>, value: T) -> Result<(), HostError> {
    if slot.is_some() {
        return Err(HostError::InvalidConfiguration("duplicate TOML key"));
    }
    *slot = Some(value);
    Ok(())
}

fn strip_toml_comment(line: &str) -> &str {
    match line.find('#') {
        Some(idx) => &line[..idx],
        None => line,
    }
}

fn parse_toml_u64(raw: &str) -> Result<u64, HostError> {
    let cleaned = clean_toml_digits(raw)?;
    if cleaned.starts_with('-') || cleaned.starts_with('+') {
        return Err(HostError::InvalidConfiguration("expected unsigned integer"));
    }
    cleaned
        .parse::<u64>()
        .map_err(|_| HostError::InvalidConfiguration("invalid u64 integer in TOML"))
}

fn parse_toml_i64(raw: &str) -> Result<i64, HostError> {
    let cleaned = clean_toml_digits(raw)?;
    cleaned
        .parse::<i64>()
        .map_err(|_| HostError::InvalidConfiguration("invalid i64 integer in TOML"))
}

fn clean_toml_digits(raw: &str) -> Result<String, HostError> {
    let trimmed = raw.trim();
    if trimmed.is_empty() {
        return Err(HostError::InvalidConfiguration("empty integer value"));
    }
    let mut out = String::with_capacity(trimmed.len());
    let mut prev_underscore = false;
    for (idx, ch) in trimmed.char_indices() {
        if ch == '_' {
            if idx == 0 || prev_underscore {
                return Err(HostError::InvalidConfiguration("malformed underscore in integer"));
            }
            prev_underscore = true;
            continue;
        }
        prev_underscore = false;
        out.push(ch);
    }
    if prev_underscore {
        return Err(HostError::InvalidConfiguration("trailing underscore in integer"));
    }
    Ok(out)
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

const fn trim_ascii(mut s: &[u8]) -> &[u8] {
    while let Some((&first, rest)) = s.split_first() {
        if first == b' ' || first == b'\t' || first == b'\r' {
            s = rest;
        } else {
            break;
        }
    }
    while let Some((&last, rest)) = s.split_last() {
        if last == b' ' || last == b'\t' || last == b'\r' {
            s = rest;
        } else {
            break;
        }
    }
    s
}

const fn strip_comment_bytes(s: &[u8]) -> &[u8] {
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

const fn digit_value(b: u8) -> i64 {
    match b {
        b'0' => 0,
        b'1' => 1,
        b'2' => 2,
        b'3' => 3,
        b'4' => 4,
        b'5' => 5,
        b'6' => 6,
        b'7' => 7,
        b'8' => 8,
        b'9' => 9,
        _ => panic!("invalid digit in TOML constant"),
    }
}

const fn parse_const_i64(bytes: &[u8]) -> i64 {
    let s = trim_ascii(bytes);
    let (neg, digits) = if let Some((&first, rest)) = s.split_first() {
        if first == b'-' {
            (true, rest)
        } else if first == b'+' {
            (false, rest)
        } else {
            (false, s)
        }
    } else {
        panic!("empty TOML integer")
    };

    let mut acc: i64 = 0;
    let mut saw_digit = false;
    let mut i = 0;
    while i < digits.len() {
        let b = digits[i];
        if b == b'_' {
            assert!(saw_digit, "leading underscore in TOML integer");
            i += 1;
            continue;
        }
        saw_digit = true;
        let d = digit_value(b);
        acc = acc * 10 + d;
        i += 1;
    }
    assert!(saw_digit, "no digits in TOML integer");
    if neg { -acc } else { acc }
}

const fn parse_const_u64(bytes: &[u8]) -> u64 {
    let s = trim_ascii(bytes);
    let mut acc: u64 = 0;
    let mut saw_digit = false;
    let mut i = 0;
    while i < s.len() {
        let b = s[i];
        if b == b'_' {
            assert!(saw_digit, "leading underscore in TOML u64");
            i += 1;
            continue;
        }
        saw_digit = true;
        let d = match b {
            b'0' => 0_u64,
            b'1' => 1_u64,
            b'2' => 2_u64,
            b'3' => 3_u64,
            b'4' => 4_u64,
            b'5' => 5_u64,
            b'6' => 6_u64,
            b'7' => 7_u64,
            b'8' => 8_u64,
            b'9' => 9_u64,
            _ => panic!("invalid digit in TOML u64 constant"),
        };
        acc = acc * 10 + d;
        i += 1;
    }
    assert!(saw_digit, "no digits in TOML u64");
    acc
}

const fn find_toml_value<'a>(toml: &'a str, target_section: &str, target_key: &str) -> &'a [u8] {
    let bytes = toml.as_bytes();
    let sec_bytes = target_section.as_bytes();
    let key_bytes = target_key.as_bytes();
    let mut current_sec: &[u8] = b"";
    let mut start = 0;

    while start <= bytes.len() {
        let mut end = start;
        while end < bytes.len() && bytes[end] != b'\n' {
            end += 1;
        }
        let (_, tail) = bytes.split_at(start);
        let (raw_line, _) = tail.split_at(end - start);
        let line = trim_ascii(strip_comment_bytes(raw_line));
        if !line.is_empty() {
            if let Some((&b'[', rest)) = line.split_first() {
                if let Some((&b']', sec_inner)) = rest.split_last() {
                    current_sec = trim_ascii(sec_inner);
                }
            } else if bytes_eq(current_sec, sec_bytes) {
                if let Some(eq_idx) = find_byte(line, b'=') {
                    let (raw_k, raw_v_with_eq) = line.split_at(eq_idx);
                    let (_, raw_v) = raw_v_with_eq.split_at(1);
                    if bytes_eq(trim_ascii(raw_k), key_bytes) {
                        return trim_ascii(raw_v);
                    }
                }
            }
        }
        if end == bytes.len() {
            break;
        }
        start = end + 1;
    }
    panic!("missing key in host.toml")
}

/// Compile-time lookup of an `i64` key inside a TOML `[section]`.
#[must_use]
pub(crate) const fn const_toml_i64(toml: &str, section: &str, key: &str) -> i64 {
    parse_const_i64(find_toml_value(toml, section, key))
}

/// Compile-time lookup of a `u64` key inside a TOML `[section]`.
#[must_use]
pub(crate) const fn const_toml_u64(toml: &str, section: &str, key: &str) -> u64 {
    parse_const_u64(find_toml_value(toml, section, key))
}
