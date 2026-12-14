# Attested Wave 3 Blind Re-Audit — Chapter 01 Anti-Cherry-Picking Fixes

- **Date:** `2026-12-14 09:49 -03` (`12:49 UTC`)
- **Manuscript Commit:** `6431ba5e` (`fix(manuscript): resolve Ch01 anti-cherry-picking citation defects`, `Custody-Tier: tier1-invariant-core`)
- **Target Scope:** `book-src/01-deciding-without-knowing.md` (`:136`, `:258`, `:271`, `:273`, `:277`, `:281`, `:283`, `:302`)
- **Prior Baseline Report:** [rodada1-citations-20261214-0924.md](file:///home/silvano-neto/Documents/stochology/reports/reviews/ch01/rodada1-citations-20261214-0924.md)

## Leontief Consolidated Verdict: `CLEAN`

| Oracle / Gate | Session / Runner | Model / Node | Verdict | Key Verified Evidence |
| :--- | :--- | :--- | :--- | :--- |
| Layer-0 Deterministic Suite + Build | Host gauntlet (`python3` 3.13.7 + `mdbook`) | `Nitro-ANV15-41` | `PASS` | `structure.py`, `check_graphs.py`, `check_notation.py`, `check_symbolic_math.py`, `check_style_and_citations.py` (`0` blocking, `0` advisory, `203` DOIs / `94` arXiv), `check_crossrefs.py --full-report`, `check_custody_provenance.py`, `check_egm_drift.py` (`0` drift), `mdbook build`, `surface.py book` (`35 quotient pages`), `0` prose em-dashes (`>=130`) |
| `ci-custody` (blind) | `rodada1-retro-w3c-20261214-ci` | `google/gemini-4-hydrogen` (`Nitro-ANV15-41`) | `CLEAN` | `7/7` Layer-0 gates exit `0`; `1` `## Bridge` (`L341`), `3` numbered outcomes (`L133+`), `0` `## Exercises`, `0` prohibited apparatus tokens, `0` prose em-dashes |
| `citation-auditor` (blind) | `rodada1-retro-w3d-20261214-citations` | `google/gemini-4-neon` | `CLEAN` | `11/11` cited rows `CLEAN` (`01:136`, `:153`, `:238`, `:240–244`, `:258`, `:271`, `:273`, `:277`, `:281–283`, `:285`, `:302`), full Appendix C/D parity, `0` Level 1/Level 2 defects |
| `main` (Leontief fold) | `rodada1-retro-w3-20261214-main` | `google/gemini-4-hydrogen` | `CLEAN` | Non-compensatory fold via `stochology_harness_rollup_verdict` (`count=2`, `sectionVerdict=CLEAN`) |
