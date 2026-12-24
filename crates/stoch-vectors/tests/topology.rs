//! Integration tests for Quotient 1 Part V combinatorial topology: 7 sites, 35 triples,
//! `7 × 35 = 245` configurations, `12 + 9 + 9 + 4 + 1 = 35` Vandermonde partition,
//! `105 + 140 = 245` endo/exo split, and Table B.1 reconciled row by row.

use std::collections::BTreeSet;
use stoch_vectors::topology;

fn sources() -> (String, String) {
    let table = std::fs::read_to_string(stoch_vectors::appendix_b_path())
        .expect("Appendix B must be readable");
    let preface = std::fs::read_to_string(stoch_vectors::part_v_intro_path())
        .expect("Part V introduction must be readable");
    (table, preface)
}

#[test]
fn the_table_reconciles_with_the_book() {
    let (table, preface) = sources();
    let parity = topology::reconcile(&table, &preface).unwrap_or_else(|errors| {
        panic!("topology parity failed:\n{}", errors.join("\n"));
    });
    assert_eq!(parity.quotients, 35);
    assert_eq!(parity.configurations, 245);
    assert_eq!(parity.endo_total, 105);
    assert_eq!(parity.exo_total, 140);
    assert_eq!(parity.j73_edges, 210);
    assert_eq!(parity.p7_j73_edges, 1680);
    assert_eq!(parity.k7_j73_edges, 2205);
    assert_eq!(parity.strata.len(), 7);
    println!("{}", topology::render(&parity));
}

#[test]
fn vandermonde_counts_to_thirty_five() {
    let classes = topology::vandermonde();
    let total: usize = classes.iter().map(|&(_, n)| n).sum();
    assert_eq!(topology::binom(7, 3), 35);
    assert_eq!(total, topology::binom(7, 3));
    assert_eq!(
        classes.iter().map(|&(_, n)| n).collect::<Vec<_>>(),
        vec![12, 9, 9, 4, 1]
    );
}

#[test]
fn every_row_computes_its_fiber_and_signatures() {
    let (table, _) = sources();
    let rows = topology::parse_table(&table).expect("the table parses");
    let triples = topology::all_triples();
    assert_eq!(rows.len(), 35);
    for row in &rows {
        let fiber: Vec<[u8; 3]> = triples
            .iter()
            .copied()
            .filter(|t| topology::exposure_of(topology::signature(*t)) == row.regime)
            .collect();
        assert_eq!(row.fiber_size, fiber.len(), "{} fiber", row.quotient);
        let endo = fiber.iter().filter(|t| t.contains(&row.anchor)).count();
        assert_eq!(row.endo_count, endo, "{} endo", row.quotient);
        assert_eq!(row.exo_count, fiber.len() - endo, "{} exo", row.quotient);
        let sigs: BTreeSet<(u8, u8, u8)> =
            fiber.iter().map(|t| topology::signature(*t)).collect();
        let row_sigs: BTreeSet<(u8, u8, u8)> = row.signatures.iter().copied().collect();
        assert_eq!(sigs, row_sigs, "{} sigs", row.quotient);
    }
}

#[test]
fn every_triple_is_formed_from_valid_sites() {
    let triples = topology::all_triples();
    for triple in &triples {
        for site in triple {
            assert!((1..=7).contains(site), "T{site} is not a guard site");
        }
        assert!(triple[0] < triple[1] && triple[1] < triple[2], "{triple:?} is sorted");
    }
    let mut unique = triples;
    unique.sort_unstable();
    unique.dedup();
    assert_eq!(unique.len(), 35, "the enumeration has no duplicate");
}

#[test]
fn a_perturbed_table_is_refused() {
    let (table, preface) = sources();
    let mut lines: Vec<String> = table.lines().map(str::to_string).collect();
    let first = lines
        .iter()
        .position(|line| line.starts_with("| `S1R1`"))
        .expect("S1R1 is in the table");
    let second = lines
        .iter()
        .position(|line| line.starts_with("| `S1R2`"))
        .expect("S1R2 is in the table");
    let borrowed = topology::parse_table(&format!("{}\n", lines[second]))
        .expect("S1R2 parses")
        .remove(0);
    let original = topology::parse_table(&format!("{}\n", lines[first]))
        .expect("S1R1 parses")
        .remove(0);
    assert_ne!(borrowed.regime, original.regime);

    lines[first] = lines[first].replacen(&original.regime, &borrowed.regime, 1);
    let perturbed = lines.join("\n") + "\n";

    let errors = topology::reconcile(&perturbed, &preface).expect_err("a mismatched regime diverges");
    assert!(!errors.is_empty());
    assert!(
        errors.iter().any(|e| e.contains("S1R1") || e.contains("signatures") || e.contains("fiber")),
        "the divergence names S1R1 or regime/fiber mismatch: {errors:?}"
    );
}

#[test]
fn table_b0a_reconciles_dual_stratum_zero() {
    let (table, _) = sources();
    let meta = topology::reconcile_meta(&table).unwrap_or_else(|errors| {
        panic!("Stratum 0 meta parity failed:\n{}", errors.join("\n"));
    });
    assert_eq!(meta.meta_quotients, 5);
    assert_eq!(meta.meta_configurations, 35);
    assert_eq!(meta.total_part_v, 280);
    assert_eq!(meta.j_s73_edges, 210);
    assert_eq!(meta.span_palindrome, [5, 8, 9, 8, 5]);
    assert_eq!(meta.participation_per_stratum, [15; 7]);
}

#[test]
fn a_perturbed_table_b0a_is_refused() {
    let (table, _) = sources();
    let perturbed = table.replacen(
        "| `S0R1` | 51 | `S0` | `Δ` | Trans-Triadic Keystone | `(1, 1, 1)` | `12` |",
        "| `S0R1` | 51 | `S0` | `Δ` | Trans-Triadic Keystone | `(1, 1, 1)` | `11` |",
        1,
    );
    assert_ne!(perturbed, table, "perturbation pattern must match Table B.0a");
    let errors = topology::reconcile_meta(&perturbed).expect_err("perturbed S0R1 fiber must fail");
    assert!(errors.iter().any(|e| e.contains("S0R1") && e.contains("fiber")));
}
