//! Part V combinatorial topology and Table B.1 parity for Quotient 1.
//!
//! Reads the 35-quotient Table B.1 (`S1R1`–`S7R5`) and the seven stratum
//! anchors directly from the manuscript, builds the orthogonal product
//! `S × C(T, 3)` (`7 × 35 = 245` configurations), and reconciles every row,
//! fiber count, endogenous/exogenous split, and product-graph invariant.

use std::collections::{BTreeMap, BTreeSet};
use std::fmt::Write as _;

/// Triadic plane of a guard site: 3 epistemic (`T1..T3`), 2 vital (`T4..T5`), 2 governance (`T6..T7`).
pub fn axis_of(site: u8) -> &'static str {
    match site {
        1..=3 => "epistemic",
        4 | 5 => "vital",
        6 | 7 => "governance",
        _ => panic!("no guard site T{site}"),
    }
}

/// Exact binomial coefficient.
pub fn binom(n: usize, k: usize) -> usize {
    if k > n {
        return 0;
    }
    let k = k.min(n - k);
    let mut num = 1usize;
    for i in 0..k {
        num = num * (n - i) / (i + 1);
    }
    num
}

/// Canonical lexicographic list of all 35 guard triples `[a, b, c]`.
pub fn all_triples() -> Vec<[u8; 3]> {
    let mut out = Vec::with_capacity(35);
    for a in 1..=7 {
        for b in (a + 1)..=7 {
            for c in (b + 1)..=7 {
                out.push([a, b, c]);
            }
        }
    }
    out
}

/// Triad signature `(k_E, k_V, k_G)` of a triple, summing to 3.
pub fn signature(triple: [u8; 3]) -> (u8, u8, u8) {
    let mut counts = (0u8, 0u8, 0u8);
    for site in triple {
        match axis_of(site) {
            "epistemic" => counts.0 += 1,
            "vital" => counts.1 += 1,
            "governance" => counts.2 += 1,
            _ => unreachable!(),
        }
    }
    counts
}

/// Vandermonde decomposition `binom(3,e) * binom(2,v) * binom(2,g)` across the 5 exposure regimes.
pub fn vandermonde() -> [(&'static str, usize); 5] {
    let b = |e, v, g| binom(3, e) * binom(2, v) * binom(2, g);
    [
        ("Trans-Triadic Keystone", b(1, 1, 1)),
        ("Governance Axial Exposure", b(2, 1, 0) + b(1, 2, 0)),
        ("Vital Axial Exposure", b(2, 0, 1) + b(1, 0, 2)),
        ("Epistemic Axial Exposure", b(0, 2, 1) + b(0, 1, 2)),
        ("Pure Epistemic Concentration", b(3, 0, 0)),
    ]
}

/// Exposure regime determined by `(k_E, k_V, k_G)`.
pub fn exposure_of(sig: (u8, u8, u8)) -> &'static str {
    match sig {
        (1, 1, 1) => "Trans-Triadic Keystone",
        (3, 0, 0) => "Pure Epistemic Concentration",
        (_, _, 0) => "Governance Axial Exposure",
        (_, 0, _) => "Vital Axial Exposure",
        (0, _, _) => "Epistemic Axial Exposure",
        _ => panic!("signature {sig:?} cannot come from a triple of T1..T7"),
    }
}

/// All `(e, v, g)` signatures belonging to a named exposure regime.
pub fn signatures_of_regime(regime: &str) -> Vec<(u8, u8, u8)> {
    match regime {
        "Trans-Triadic Keystone" => vec![(1, 1, 1)],
        "Governance Axial Exposure" => vec![(1, 2, 0), (2, 1, 0)],
        "Vital Axial Exposure" => vec![(1, 0, 2), (2, 0, 1)],
        "Epistemic Axial Exposure" => vec![(0, 1, 2), (0, 2, 1)],
        "Pure Epistemic Concentration" => vec![(3, 0, 0)],
        _ => Vec::new(),
    }
}

/// Undirected edge count of `J(7, 3)` (`35 * 12 / 2 = 210`).
pub fn j73_edge_count(triples: &[[u8; 3]]) -> usize {
    let mut masks = [0u8; 35];
    if triples.len() <= masks.len() {
        for (i, t) in triples.iter().enumerate() {
            masks[i] = (1u8 << t[0]) | (1u8 << t[1]) | (1u8 << t[2]);
        }
        let mut count = 0usize;
        for i in 0..triples.len() {
            let mi = masks[i];
            for &mj in &masks[(i + 1)..triples.len()] {
                if (mi & mj).count_ones() == 2 {
                    count += 1;
                }
            }
        }
        return count;
    }
    let vec_masks: Vec<u8> = triples
        .iter()
        .map(|t| (1u8 << t[0]) | (1u8 << t[1]) | (1u8 << t[2]))
        .collect();
    let mut count = 0usize;
    for (i, &mi) in vec_masks.iter().enumerate() {
        for &mj in &vec_masks[(i + 1)..] {
            if (mi & mj).count_ones() == 2 {
                count += 1;
            }
        }
    }
    count
}

/// One Quotient 1 row of Appendix B's Table B.1.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct TableRow {
    pub quotient: String,
    pub stratum: u8,
    pub regime_idx: u8,
    pub chapter: u8,
    pub anchor: u8,
    pub regime: String,
    pub signatures: Vec<(u8, u8, u8)>,
    pub fiber_size: usize,
    pub endo_count: usize,
    pub exo_count: usize,
    pub line: usize,
}

/// One anchor declaration from Part V's introduction.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Anchor {
    pub stratum: u8,
    pub anchor: u8,
    pub line: usize,
}

/// Parse Quotient 1 Table B.1 rows from Appendix B (`| \`S1R1\` | 56 | \`S1\` | \`T5\` | ...`).
pub fn parse_table(text: &str) -> Result<Vec<TableRow>, String> {
    let mut rows = Vec::new();
    for (idx, line) in text.lines().enumerate() {
        let line_no = idx + 1;
        let trimmed = line.trim();
        if !trimmed.starts_with("| `S") || trimmed.starts_with("| `S0") {
            continue;
        }
        let cells: Vec<&str> = trimmed
            .trim_matches('|')
            .split('|')
            .map(str::trim)
            .collect();
        if cells.len() < 7 {
            return Err(format!("line {line_no}: expected >= 7 columns, found {}", cells.len()));
        }
        let qid = cells[0].trim_matches('`');
        let (q_s, q_r) = parse_quotient_code(qid)
            .ok_or_else(|| format!("line {line_no}: malformed quotient code {:?}", cells[0]))?;
        let chapter: u8 = cells[1]
            .parse()
            .map_err(|_| format!("line {line_no}: malformed chapter {:?}", cells[1]))?;
        let stratum = parse_site_or_stratum(cells[2], 'S')
            .ok_or_else(|| format!("line {line_no}: malformed stratum {:?}", cells[2]))?;
        if stratum != q_s {
            return Err(format!(
                "line {line_no}: quotient {qid} stratum S{q_s} disagrees with column S{stratum}"
            ));
        }
        let anchor = parse_site_or_stratum(cells[3], 'T')
            .ok_or_else(|| format!("line {line_no}: malformed anchor {:?}", cells[3]))?;
        let regime = cells[4].to_string();
        let signatures = parse_signatures_list(cells[5])
            .ok_or_else(|| format!("line {line_no}: malformed signatures {:?}", cells[5]))?;
        let (fiber_size, endo_count, exo_count) = parse_fiber_counts(cells[6])
            .ok_or_else(|| format!("line {line_no}: malformed fiber counts {:?}", cells[6]))?;
        rows.push(TableRow {
            quotient: qid.to_string(),
            stratum,
            regime_idx: q_r,
            chapter,
            anchor,
            regime,
            signatures,
            fiber_size,
            endo_count,
            exo_count,
            line: line_no,
        });
    }
    Ok(rows)
}

fn is_anchor_row(trimmed: &str) -> bool {
    let Some(rest) = trimmed.strip_prefix('|') else {
        return false;
    };
    let b = rest.trim_start().trim_start_matches('`').as_bytes();
    b.len() >= 2 && b[0] == b'S' && b[1].is_ascii_digit() && b[1] != b'0'
}

/// Parse the seven stratum anchor declarations (`S1..S7`) from Part V's introduction
/// (legacy-105) or Appendix B's stratum registry headings (canonical-64).
pub fn parse_anchors(text: &str) -> Result<Vec<Anchor>, String> {
    if text.contains("### Table B.1") {
        let mut anchors = Vec::new();
        for (idx, line) in text.lines().enumerate() {
            let line_no = idx + 1;
            let trimmed = line.trim();
            if !trimmed.starts_with("#### Stratum ") {
                continue;
            }
            let Some(open) = trimmed.rfind('(') else {
                continue;
            };
            let Some(close_rel) = trimmed[open + 1..].find(')') else {
                continue;
            };
            let inner = &trimmed[open + 1..open + 1 + close_rel];
            let parts: Vec<&str> = inner.split('·').map(str::trim).collect();
            if parts.len() < 2 {
                continue;
            }
            let stratum = parse_site_or_stratum(parts[0], 'S')
                .ok_or_else(|| format!("line {line_no}: malformed stratum {:?}", parts[0]))?;
            let anchor_raw = parts[1].strip_prefix("Anchor").unwrap_or(parts[1]).trim();
            let anchor = parse_site_or_stratum(anchor_raw, 'T')
                .ok_or_else(|| format!("line {line_no}: malformed anchor site {:?}", parts[1]))?;
            anchors.push(Anchor {
                stratum,
                anchor,
                line: line_no,
            });
        }
        return Ok(anchors);
    }
    let mut anchors = Vec::new();
    for (idx, line) in text.lines().enumerate() {
        let line_no = idx + 1;
        let trimmed = line.trim();
        if !is_anchor_row(trimmed) {
            continue;
        }
        let cells: Vec<&str> = trimmed
            .trim_matches('|')
            .split('|')
            .map(str::trim)
            .collect();
        if cells.len() < 2 {
            return Err(format!(
                "line {line_no}: expected >= 2 columns, found {}",
                cells.len()
            ));
        }
        let stratum = parse_leading_stratum(cells[0])
            .ok_or_else(|| format!("line {line_no}: malformed stratum {:?}", cells[0]))?;
        let anchor = parse_site_or_stratum(cells[1], 'T')
            .ok_or_else(|| format!("line {line_no}: malformed anchor site {:?}", cells[1]))?;
        anchors.push(Anchor {
            stratum,
            anchor,
            line: line_no,
        });
    }
    Ok(anchors)
}

fn parse_leading_stratum(cell: &str) -> Option<u8> {
    let head = cell.split('·').next()?.trim();
    let token = head.split_whitespace().next()?;
    parse_site_or_stratum(token, 'S')
}

fn parse_site_or_stratum(cell: &str, prefix: char) -> Option<u8> {
    let mut cleaned = String::new();
    for ch in cell.trim().chars() {
        if matches!(ch, '`' | '$' | '\\' | '_' | '{' | '}' | '*') || ch.is_whitespace() {
            continue;
        }
        cleaned.push(ch);
    }
    let bytes = cleaned.as_bytes();
    if bytes.len() != 2 || bytes[0] != prefix as u8 {
        return None;
    }
    let d = (bytes[1] as char).to_digit(10)? as u8;
    if (1..=7).contains(&d) {
        Some(d)
    } else {
        None
    }
}

fn parse_quotient_code(cell: &str) -> Option<(u8, u8)> {
    let b = cell.as_bytes();
    if b.len() == 4 && b[0] == b'S' && b[2] == b'R' {
        let s = (b[1] as char).to_digit(10)? as u8;
        let r = (b[3] as char).to_digit(10)? as u8;
        if (1..=7).contains(&s) && (1..=5).contains(&r) {
            return Some((s, r));
        }
    }
    None
}

fn parse_signatures_list(cell: &str) -> Option<Vec<(u8, u8, u8)>> {
    let bare = cell.trim().trim_matches('`');
    let mut out = Vec::new();
    let mut rest = bare;
    while let Some(open) = rest.find('(') {
        let after = &rest[open + 1..];
        let close = after.find(')')?;
        let inner = &after[..close];
        let parts: Vec<&str> = inner.split(',').map(str::trim).collect();
        if parts.len() != 3 {
            return None;
        }
        let e: u8 = parts[0].parse().ok()?;
        let v: u8 = parts[1].parse().ok()?;
        let g: u8 = parts[2].parse().ok()?;
        if e + v + g != 3 {
            return None;
        }
        out.push((e, v, g));
        rest = &after[close + 1..];
    }
    if out.is_empty() {
        None
    } else {
        Some(out)
    }
}

fn parse_fiber_counts(cell: &str) -> Option<(usize, usize, usize)> {
    let bare = cell.trim().trim_matches('`').trim();
    let open = bare.find('(')?;
    let close = bare.rfind(')')?;
    let total: usize = bare[..open].trim().parse().ok()?;
    let inner = &bare[open + 1..close];
    let parts: Vec<&str> = inner.split('/').map(str::trim).collect();
    if parts.len() != 2 {
        return None;
    }
    let endo: usize = parts[0].parse().ok()?;
    let exo: usize = parts[1].parse().ok()?;
    Some((total, endo, exo))
}

/// Summary of one stratum's quotient rows (`15` endo + `20` exo = `35`).
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct StratumReport {
    pub stratum: u8,
    pub anchor: u8,
    pub endo_total: usize,
    pub exo_total: usize,
}

/// Full Quotient 1 topology reconciliation result.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Parity {
    pub quotients: usize,
    pub configurations: usize,
    pub endo_total: usize,
    pub exo_total: usize,
    pub j73_edges: usize,
    pub p7_j73_edges: usize,
    pub k7_j73_edges: usize,
    pub vandermonde: [(&'static str, usize); 5],
    pub strata: Vec<StratumReport>,
}

/// Reconcile Table B.1, Part V stratum anchors, and the `7 × 35 = 245` combinatorial product.
pub fn reconcile(table_text: &str, preface_text: &str) -> Result<Parity, Vec<String>> {
    let mut errors = Vec::new();
    let rows = match parse_table(table_text) {
        Ok(r) => r,
        Err(e) => return Err(vec![e]),
    };
    let anchors = match parse_anchors(preface_text) {
        Ok(a) => a,
        Err(e) => return Err(vec![e]),
    };

    if rows.len() != 35 {
        errors.push(format!("table B.1 has {} quotient rows, expected 35", rows.len()));
    }
    if anchors.len() != 7 {
        errors.push(format!("part V intro has {} anchors, expected 7", anchors.len()));
    }

    let mut anchor_by_stratum = BTreeMap::new();
    let mut seen_anchor_sites = BTreeSet::new();
    for a in &anchors {
        if !(1..=7).contains(&a.stratum) || anchor_by_stratum.insert(a.stratum, a.anchor).is_some() {
            errors.push(format!("line {}: duplicate or out-of-range stratum S{}", a.line, a.stratum));
        }
        if !(1..=7).contains(&a.anchor) || !seen_anchor_sites.insert(a.anchor) {
            errors.push(format!("line {}: duplicate or invalid anchor site T{}", a.line, a.anchor));
        }
    }

    let triples = all_triples();
    let mut by_regime: BTreeMap<String, Vec<[u8; 3]>> = BTreeMap::new();
    for t in &triples {
        let reg = exposure_of(signature(*t)).to_string();
        by_regime.entry(reg).or_default().push(*t);
    }

    let mut seen_quotients = BTreeSet::new();
    let mut total_fiber = 0usize;
    let mut total_endo = 0usize;
    let mut total_exo = 0usize;
    let mut stratum_endo: BTreeMap<u8, usize> = BTreeMap::new();
    let mut stratum_exo: BTreeMap<u8, usize> = BTreeMap::new();

    for (idx, row) in rows.iter().enumerate() {
        let expected_q = format!("S{}R{}", idx / 5 + 1, idx % 5 + 1);
        if row.quotient != expected_q {
            errors.push(format!(
                "row {} (line {}): expected quotient {}, found {}",
                idx + 1, row.line, expected_q, row.quotient
            ));
        }
        let expected_ch = (56 + idx) as u8;
        if row.chapter != expected_ch {
            errors.push(format!(
                "{} (line {}): expected chapter {}, found {}",
                row.quotient, row.line, expected_ch, row.chapter
            ));
        }
        if !seen_quotients.insert(row.quotient.clone()) {
            errors.push(format!("{}: duplicate quotient row", row.quotient));
        }
        if let Some(&intro_anchor) = anchor_by_stratum.get(&row.stratum) {
            if intro_anchor != row.anchor {
                errors.push(format!(
                    "{}: anchor T{} disagrees with Part V intro T{}",
                    row.quotient, row.anchor, intro_anchor
                ));
            }
        }

        let mut expected_sigs = signatures_of_regime(&row.regime);
        expected_sigs.sort_unstable();
        let mut row_sigs = row.signatures.clone();
        row_sigs.sort_unstable();
        if expected_sigs.is_empty() || row_sigs != expected_sigs {
            errors.push(format!(
                "{}: signatures {:?} disagree with regime {:?}",
                row.quotient, row.signatures, row.regime
            ));
        }

        match by_regime.get(&row.regime) {
            None => errors.push(format!("{}: unknown exposure regime {:?}", row.quotient, row.regime)),
            Some(fiber) => {
                if row.fiber_size != fiber.len() {
                    errors.push(format!(
                        "{}: fiber {} != Vandermonde size {} for {}",
                        row.quotient, row.fiber_size, fiber.len(), row.regime
                    ));
                }
                let endo = fiber.iter().filter(|t| t.contains(&row.anchor)).count();
                let exo = fiber.len() - endo;
                if row.endo_count != endo || row.exo_count != exo {
                    errors.push(format!(
                        "{}: split ({}/{}) != computed ({}/{}) for anchor T{}",
                        row.quotient, row.endo_count, row.exo_count, endo, exo, row.anchor
                    ));
                }
            }
        }
        if row.endo_count + row.exo_count != row.fiber_size {
            errors.push(format!(
                "{}: {} + {} != fiber {}",
                row.quotient, row.endo_count, row.exo_count, row.fiber_size
            ));
        }
        total_fiber += row.fiber_size;
        total_endo += row.endo_count;
        total_exo += row.exo_count;
        *stratum_endo.entry(row.stratum).or_default() += row.endo_count;
        *stratum_exo.entry(row.stratum).or_default() += row.exo_count;
    }

    if total_fiber != 245 || total_endo != 105 || total_exo != 140 {
        errors.push(format!(
            "global bipartition mismatch: fiber={total_fiber} (expected 245), endo={total_endo} (105), exo={total_exo} (140)"
        ));
    }

    let mut strata = Vec::with_capacity(7);
    for s in 1..=7u8 {
        let endo = *stratum_endo.get(&s).unwrap_or(&0);
        let exo = *stratum_exo.get(&s).unwrap_or(&0);
        if endo != 15 || exo != 20 {
            errors.push(format!("S{s}: endo={endo}/exo={exo}, expected 15/20"));
        }
        let anchor = *anchor_by_stratum.get(&s).unwrap_or(&0);
        strata.push(StratumReport {
            stratum: s,
            anchor,
            endo_total: endo,
            exo_total: exo,
        });
    }

    let j73_edges = j73_edge_count(&triples);
    if j73_edges != 210 {
        errors.push(format!("J(7,3) has {j73_edges} edges, expected 210"));
    }
    let p7_j73_edges = 7 * j73_edges + 6 * triples.len();
    let k7_j73_edges = (245 * (12 + 6)) / 2;

    if errors.is_empty() {
        Ok(Parity {
            quotients: rows.len(),
            configurations: total_fiber,
            endo_total: total_endo,
            exo_total: total_exo,
            j73_edges,
            p7_j73_edges,
            k7_j73_edges,
            vandermonde: vandermonde(),
            strata,
        })
    } else {
        Err(errors)
    }
}

/// One Stratum 0 meta-quotient row of Appendix B Table B.0a (`S0R1`–`S0R5`, Ch. 51–55).
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct MetaRow {
    pub quotient: String,
    pub chapter: u8,
    pub regime: String,
    pub signatures: Vec<(u8, u8, u8)>,
    pub fiber_size: usize,
    pub span_profile: [usize; 5],
    pub e2e_count: usize,
    pub contig_count: usize,
    pub line: usize,
}

/// Summary of dual Stratum 0 topology verification.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct MetaParity {
    pub meta_quotients: usize,
    pub meta_configurations: usize,
    pub total_part_v: usize,
    pub j_s73_edges: usize,
    pub span_palindrome: [usize; 5],
    pub participation_per_stratum: [usize; 7],
}

/// Recorded stratum-to-anchor designation (`S1->T5, S2->T1, S3->T4, S4->T2, S5->T3, S6->T6, S7->T7`).
pub fn stratum_anchor(stratum: u8) -> u8 {
    match stratum {
        1 => 5,
        2 => 1,
        3 => 4,
        4 => 2,
        5 => 3,
        6 => 6,
        7 => 7,
        _ => panic!("no stratum S{stratum}"),
    }
}

/// Canonical lexicographic list of all 35 unordered stratum-triples `{Sx, Sy, Sz}` (`1 <= x < y < z <= 7`).
pub fn all_stratum_triples() -> Vec<[u8; 3]> {
    all_triples()
}

/// Vertical emergence span `w_span({Sx, Sy, Sz}) = z - x` in `2..=6`.
pub fn stratum_triple_span(triple: [u8; 3]) -> usize {
    (triple[2] - triple[0]) as usize
}

/// Induced triad signature `(k_E, k_V, k_G)` of a stratum-triple under recorded anchor designations.
pub fn meta_signature(triple: [u8; 3]) -> (u8, u8, u8) {
    signature([
        stratum_anchor(triple[0]),
        stratum_anchor(triple[1]),
        stratum_anchor(triple[2]),
    ])
}

/// Parse Table B.0a meta-quotient rows (`| \`S0R1\` | 51 | \`S0\` | \`Δ\` | ...`).
pub fn parse_meta_table(text: &str) -> Result<Vec<MetaRow>, String> {
    let mut rows = Vec::new();
    for (idx, line) in text.lines().enumerate() {
        let line_no = idx + 1;
        let trimmed = line.trim();
        if !trimmed.starts_with("| `S0R") {
            continue;
        }
        let cells: Vec<&str> = trimmed
            .trim_matches('|')
            .split('|')
            .map(str::trim)
            .collect();
        if cells.len() < 9 {
            return Err(format!("line {line_no}: expected >= 9 columns in Table B.0a, found {}", cells.len()));
        }
        let qid = cells[0].trim_matches('`');
        let chapter: u8 = cells[1]
            .parse()
            .map_err(|_| format!("line {line_no}: malformed chapter {:?}", cells[1]))?;
        let regime = cells[4].to_string();
        let signatures = parse_signatures_list(cells[5])
            .ok_or_else(|| format!("line {line_no}: malformed signatures {:?}", cells[5]))?;
        let fiber_size: usize = cells[6]
            .trim_matches('`')
            .trim()
            .parse()
            .map_err(|_| format!("line {line_no}: malformed fiber {:?}", cells[6]))?;
        let span_inner = cells[7]
            .trim_matches('`')
            .trim()
            .trim_start_matches('(')
            .trim_end_matches(')');
        let sp_parts: Vec<&str> = span_inner.split(',').map(str::trim).collect();
        if sp_parts.len() != 5 {
            return Err(format!("line {line_no}: expected 5-tuple span profile, found {:?}", cells[7]));
        }
        let mut span_profile = [0usize; 5];
        for (i, tok) in sp_parts.iter().enumerate() {
            span_profile[i] = tok
                .parse()
                .map_err(|_| format!("line {line_no}: malformed span count {tok:?}"))?;
        }
        let e2e_ctg: Vec<&str> = cells[8].trim_matches('`').split('/').map(str::trim).collect();
        if e2e_ctg.len() != 2 {
            return Err(format!("line {line_no}: malformed E2E/Contig {:?}", cells[8]));
        }
        let e2e_count: usize = e2e_ctg[0]
            .parse()
            .map_err(|_| format!("line {line_no}: malformed E2E {:?}", e2e_ctg[0]))?;
        let contig_count: usize = e2e_ctg[1]
            .parse()
            .map_err(|_| format!("line {line_no}: malformed Contig {:?}", e2e_ctg[1]))?;
        rows.push(MetaRow {
            quotient: qid.to_string(),
            chapter,
            regime,
            signatures,
            fiber_size,
            span_profile,
            e2e_count,
            contig_count,
            line: line_no,
        });
    }
    Ok(rows)
}

/// Reconcile Table B.0a against `C(S, 3)` Vandermonde, Johnson duality, span palindrome, and `15/20` participation.
pub fn reconcile_meta(table_text: &str) -> Result<MetaParity, Vec<String>> {
    let mut errors = Vec::new();
    let rows = match parse_meta_table(table_text) {
        Ok(r) => r,
        Err(e) => return Err(vec![e]),
    };
    if rows.len() != 5 {
        errors.push(format!("table B.0a has {} rows, expected 5", rows.len()));
    }
    let triples = all_stratum_triples();
    let mut by_regime: BTreeMap<String, Vec<[u8; 3]>> = BTreeMap::new();
    let mut span_palindrome = [0usize; 5];
    let mut participation = [0usize; 7];
    for t in &triples {
        let reg = exposure_of(meta_signature(*t)).to_string();
        by_regime.entry(reg).or_default().push(*t);
        span_palindrome[stratum_triple_span(*t) - 2] += 1;
        for &s in t {
            participation[(s - 1) as usize] += 1;
        }
    }
    if span_palindrome != [5, 8, 9, 8, 5] {
        errors.push(format!("span palindrome {span_palindrome:?} != [5, 8, 9, 8, 5]"));
    }
    if participation.iter().any(|&c| c != 15) {
        errors.push(format!("stratum participation {participation:?} != [15; 7]"));
    }

    let mut total_meta = 0usize;
    for (idx, row) in rows.iter().enumerate() {
        let expected_q = format!("S0R{}", idx + 1);
        let expected_ch = (51 + idx) as u8;
        if row.quotient != expected_q {
            errors.push(format!("row {}: expected {}, found {}", idx + 1, expected_q, row.quotient));
        }
        if row.chapter != expected_ch {
            errors.push(format!("{}: expected chapter {}, found {}", row.quotient, expected_ch, row.chapter));
        }
        let mut expected_sigs = signatures_of_regime(&row.regime);
        expected_sigs.sort_unstable();
        let mut row_sigs = row.signatures.clone();
        row_sigs.sort_unstable();
        if expected_sigs.is_empty() || row_sigs != expected_sigs {
            errors.push(format!("{}: signatures {:?} disagree with regime {:?}", row.quotient, row.signatures, row.regime));
        }
        if let Some(fiber) = by_regime.get(&row.regime) {
            if row.fiber_size != fiber.len() {
                errors.push(format!("{}: fiber {} != {}", row.quotient, row.fiber_size, fiber.len()));
            }
            let mut sp = [0usize; 5];
            for t in fiber {
                sp[stratum_triple_span(*t) - 2] += 1;
            }
            if row.span_profile != sp {
                errors.push(format!("{}: span profile {:?} != {:?}", row.quotient, row.span_profile, sp));
            }
            if row.e2e_count != sp[4] || row.contig_count != sp[0] {
                errors.push(format!("{}: e2e/contig {}/{} != {}/{}", row.quotient, row.e2e_count, row.contig_count, sp[4], sp[0]));
            }
        } else {
            errors.push(format!("{}: unknown regime {:?}", row.quotient, row.regime));
        }
        total_meta += row.fiber_size;
    }
    if total_meta != 35 {
        errors.push(format!("table B.0a fiber total {total_meta} != 35"));
    }
    let j_s73_edges = j73_edge_count(&triples);
    if j_s73_edges != 210 {
        errors.push(format!("J_S(7,3) edges {j_s73_edges} != 210"));
    }
    if errors.is_empty() {
        Ok(MetaParity {
            meta_quotients: rows.len(),
            meta_configurations: total_meta,
            total_part_v: total_meta + 245,
            j_s73_edges,
            span_palindrome,
            participation_per_stratum: participation,
        })
    } else {
        Err(errors)
    }
}

/// Human-readable parity summary report.
pub fn render(p: &Parity) -> String {
    let mut out = String::new();
    let _ = writeln!(
        out,
        "Quotient 1 topology parity: OK ({} quotients, {} configs = {} endo + {} exo)",
        p.quotients, p.configurations, p.endo_total, p.exo_total
    );
    let _ = writeln!(
        out,
        "Graphs: J(7,3)={} edges (12-reg), P7□J(7,3)={} edges, K7□J(7,3)={} edges (18-reg)",
        p.j73_edges, p.p7_j73_edges, p.k7_j73_edges
    );
    for s in &p.strata {
        let _ = writeln!(
            out,
            "  S{} (anchor T{}*): 35 triples = {} endo + {} exo",
            s.stratum, s.anchor, s.endo_total, s.exo_total
        );
    }
    out
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    #[should_panic(expected = "no guard site")]
    fn axis_of_panics_on_unknown_site() {
        let _ = axis_of(8);
    }

    #[test]
    #[should_panic(expected = "cannot come from a triple")]
    fn exposure_of_panics_on_impossible_signature() {
        let _ = exposure_of((2, 2, 2));
    }

    #[test]
    fn helpers_and_parsers_reject_malformed_inputs() {
        assert_eq!(binom(3, 5), 0);
        assert!(signatures_of_regime("Unknown").is_empty());

        assert_eq!(parse_site_or_stratum("S12", 'S'), None);
        assert_eq!(parse_site_or_stratum("S8", 'S'), None);
        assert_eq!(parse_site_or_stratum("S1R1", 'S'), None);
        assert_eq!(parse_site_or_stratum("S1foo", 'S'), None);
        assert_eq!(parse_site_or_stratum("T5bar", 'T'), None);
        assert_eq!(parse_site_or_stratum("$T\\_5$", 'T'), Some(5));
        assert_eq!(parse_site_or_stratum("`T7*`", 'T'), Some(7));
        assert_eq!(parse_leading_stratum("`S1` · [*Substrate*](x.md)"), Some(1));
        assert_eq!(parse_leading_stratum("`S1R1` · [*Bad*](x.md)"), None);
        assert_eq!(parse_quotient_code("S8R1"), None);
        assert_eq!(parse_quotient_code("S1R6"), None);
        assert_eq!(parse_quotient_code("bad"), None);

        assert_eq!(parse_signatures_list("none"), None);
        assert_eq!(parse_signatures_list("(1,1)"), None);
        assert_eq!(parse_signatures_list("(1,1,2)"), None);

        assert_eq!(parse_fiber_counts("12"), None);
        assert_eq!(parse_fiber_counts("12 (5)"), None);

        assert!(parse_table("| `S1R1` | 51 | `S1` |\n").is_err());
        assert!(parse_table("| `S9R1` | 51 | `S1` | `T5` | Trans-Triadic Keystone | `(1,1,1)` | `12 (5/7)` |\n").is_err());
        assert!(parse_table("| `S1R1` | xx | `S1` | `T5` | Trans-Triadic Keystone | `(1,1,1)` | `12 (5/7)` |\n").is_err());
        assert!(parse_table("| `S1R1` | 51 | `S2` | `T5` | Trans-Triadic Keystone | `(1,1,1)` | `12 (5/7)` |\n").is_err());
        assert!(parse_table("| `S1R1` | 51 | `S1` | `T9` | Trans-Triadic Keystone | `(1,1,1)` | `12 (5/7)` |\n").is_err());
        assert!(parse_table("| `S1R1` | 51 | `S1` | `T5` | Trans-Triadic Keystone | `(bad)` | `12 (5/7)` |\n").is_err());
        assert!(parse_table("| `S1R1` | 51 | `S1` | `T5` | Trans-Triadic Keystone | `(1,1,1)` | `bad` |\n").is_err());

        assert!(parse_anchors("| `S1` |\n").is_err());
        assert!(parse_anchors("| `S1R1` · [*Bad*](x.md) | `T5` |\n").is_err());
        assert!(parse_anchors("| `S9` | `T5` |\n").is_err());
        assert!(parse_anchors("| `S1` | `T9` |\n").is_err());
        assert_eq!(
            parse_anchors(
                "| Stratum & Opening | Anchor |\n| :--- | :---: |\n| S1 · [*Substrate*](x.md) | $T\\_5$ |\n"
            )
            .unwrap(),
            vec![Anchor {
                stratum: 1,
                anchor: 5,
                line: 3,
            }]
        );
        assert!(parse_anchors("| S9 | `T5` |\n").is_err());
    }

    #[test]
    fn reconcile_reports_structural_and_count_mismatches() {
        let bad_table = "| `S1R1` | xx | `S1` | `T5` | R | `(1,1,1)` | `12 (5/7)` |\n";
        assert!(reconcile(bad_table, "").is_err());

        let bad_anchors = "| `S9` | `T5` |\n";
        assert!(reconcile("", bad_anchors).is_err());

        // Valid single row + duplicate/mismatch anchors triggers every reconcile error branch cleanly.
        let one_row = "| `S1R2` | 57 | `S1` | `T5` | Unknown Regime | `(1,1,1)` | `12 (5/6)` |\n";
        let dup_anchors = "| `S1` | `T4` |\n| `S1` | `T4` |\n";
        let errs = reconcile(one_row, dup_anchors).unwrap_err();
        assert!(errs.iter().any(|e| e.contains("expected 35")));
        assert!(errs.iter().any(|e| e.contains("expected 7")));
        assert!(errs.iter().any(|e| e.contains("duplicate or out-of-range stratum")));
        assert!(errs.iter().any(|e| e.contains("duplicate or invalid anchor site")));
        assert!(errs.iter().any(|e| e.contains("expected quotient S1R1")));
        assert!(errs.iter().any(|e| e.contains("expected chapter 56")));
        assert!(errs.iter().any(|e| e.contains("disagrees with Part V intro")));
        assert!(errs.iter().any(|e| e.contains("disagree with regime")));
        assert!(errs.iter().any(|e| e.contains("unknown exposure regime")));
        assert!(errs.iter().any(|e| e.contains("5 + 6 != fiber 12")));
        assert!(errs.iter().any(|e| e.contains("global bipartition mismatch")));
        assert!(errs.iter().any(|e| e.contains("expected 15/20")));
    }

    #[test]
    fn canonical_appendix_b_heading_anchors_validate_and_reject_malformed() {
        let valid = concat!(
            "### Table B.1\n",
            "#### Stratum I — Phys (`S1` · Anchor `T5*` · `001`–`035`)\n",
            "#### Stratum II — Formal (`S2` · Anchor `T1*` · `036`–`070`)\n",
            "#### Stratum III — Living (`S3` · Anchor `T4*` · `071`–`105`)\n",
            "#### Stratum IV — Clinical (`S4` · Anchor `T2*` · `106`–`140`)\n",
            "#### Stratum V — Archival (`S5` · Anchor `T3*` · `141`–`175`)\n",
            "#### Stratum VI — Strategic (`S6` · Anchor `T6*` · `176`–`210`)\n",
            "#### Stratum VII — Legal (`S7` · Anchor `T7*` · `211`–`245`)\n",
        );
        let parsed = parse_anchors(valid).expect("valid canonical headings");
        assert_eq!(parsed.len(), 7);
        assert_eq!(
            parsed.iter().map(|a| (a.stratum, a.anchor)).collect::<Vec<_>>(),
            vec![(1, 5), (2, 1), (3, 4), (4, 2), (5, 3), (6, 6), (7, 7)]
        );

        let bad_stratum = "### Table B.1\n#### Stratum X (`S9` · Anchor `T5*` · `001`–`035`)\n";
        assert!(parse_anchors(bad_stratum).unwrap_err().contains("malformed stratum"));

        let bad_anchor = "### Table B.1\n#### Stratum I (`S1` · Anchor `T9*` · `001`–`035`)\n";
        assert!(parse_anchors(bad_anchor).unwrap_err().contains("malformed anchor site"));

        let short = "### Table B.1\n#### Stratum I (`S1` · Anchor `T5*` · `001`–`035`)\n";
        assert!(reconcile("", short).unwrap_err().iter().any(|e| e.contains("expected 7")));
    }
}
