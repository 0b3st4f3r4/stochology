# Review Report -- Bibliographic Hygiene, Attribution Fidelity, and Empirical Domain Provenance

- **Specialist:** `philosophy-sources`
- **Date (UTC/Local):** `2026-12-13 20:02 UTC`
- **Target File(s):** `book-src/65-s3-r5-living-pure-epistemic.md`, `book-src/68-s4-r3-clinical-vital-exposure.md`, `book-src/70-s4-r5-clinical-pure-epistemic.md`, `book-src/appendix-c-sources.md`, `book-src/appendix-d-claim-ledger.md`
- **Leontief Verdict:** `CLEAN`

## Audited Central Thesis

Across branch `swarm-prose-patcher-fafb1566` (`0a313a35ef80cca560f5a830c0093558905a43a3`, `3aa9281ff1e3753fc59138e8b62b71b95d386e66`), all repaired DOIs, added peer-reviewed entries in `Appendix C`, cross-references in `Appendix D` (preserving every quoted source numeral verbatim), post-2007 rosiglitazone regulatory history, `Gupta et al. (2024)` archive attribution, `Goodman & Greenland (2007)` / `Gilbert et al. (2016)` methodological counter-critiques, `Meehl (1957)` broken-leg attribution, and `VUS` / Mendelian ascertainment boundaries match primary literature verified via `search_web` and comply with `AGENTS.md` §III-§IV.

## Findings

No verified defects within this specialist's scope; none found.

## Verification & Counterexamples

- **Source & Attribution Target Coverage:**
  - `book-src/appendix-c-sources.md:447`, `book-src/appendix-c-sources.md:467`, `book-src/appendix-c-sources.md:594`, `book-src/appendix-c-sources.md:665`, `book-src/appendix-c-sources.md:697`, `book-src/appendix-c-sources.md:704`, `book-src/appendix-c-sources.md:740`, `book-src/appendix-c-sources.md:749`, `book-src/appendix-c-sources.md:799`, `book-src/appendix-c-sources.md:935`, `book-src/appendix-c-sources.md:972`: verified corrected DOIs for `Sniedovich (2012)` (`10.1111/j.1475-3995.2011.00790.x`) and `Maluf et al. (2022)` (`10.1590/1980-549720220013.supl.2.1`), Elsevier DOI for `Liddell & Kruschke (2018)` (`10.1016/j.jesp.2018.08.009`), published note for `Miao et al. (2019/2024)` (*ACM / IMS Journal of Data Science*, `10.1145/3592389`), and seven added entries (`Gilbert et al. 2016`, `Goodman & Greenland 2007`, `Kestemont et al. 2022`, `Mahaffey et al. 2013`, `Meehl 1957`, `Nissen & Wolski 2010`, `Schymanski et al. 2014`).
  - `book-src/appendix-d-claim-ledger.md:301`, `book-src/appendix-d-claim-ledger.md:310`, `book-src/appendix-d-claim-ledger.md:312`: verified published cross-references (*JESP* 2018, *Science* 2022 `10.1126/science.abl7655`, *AER* 2026 `10.1257/aer.20241087`) with zero altered or rescaled empirical numerals.
  - `book-src/68-s4-r3-clinical-vital-exposure.md:27`, `book-src/68-s4-r3-clinical-vital-exposure.md:33`, `book-src/68-s4-r3-clinical-vital-exposure.md:37`, `book-src/68-s4-r3-clinical-vital-exposure.md:41`: verified post-2007 rosiglitazone evidence (`Nissen & Wolski 2010`; `Mahaffey et al. 2013` RECORD; FDA REMS 2013-2015), accurate `Gupta et al. (2024)` phrasing (15 articles collectively mentioned across 3,666 documents), and published critiques by `Goodman & Greenland (2007)` and `Gilbert, King, Pettigrew, & Wilson (2016)`.
  - `book-src/70-s4-r5-clinical-pure-epistemic.md:36`: verified `Meehl (1957)` attribution for the broken-leg exception beside `Meehl (1954)`.
  - `book-src/65-s3-r5-living-pure-epistemic.md:38`: verified Mendelian winner's-curse immunity restricted to locus detection while preserving ascertainment bias (`rho_{R,Y} != 0`), `VUS` exclusions, and `T3Archive` custody duties.
- **Commands & External Checks Run:**
  - `search_web` DOI/metadata lookups -> `VERIFIED-EXTERNAL` for all 12 audited DOIs (`10.1111/j.1475-3995.2011.00790.x`, `10.1590/1980-549720220013.supl.2.1`, `10.1016/j.jesp.2018.08.009`, `10.1145/3592389`, `10.1021/es5002105`, `10.1126/science.abl7655`, `10.1126/science.aad7243`, `10.1371/journal.pmed.0040168`, `10.1016/j.ahj.2013.05.004`, `10.1001/archinternmed.2010.207`, `10.1037/h0047554`, `10.1257/aer.20241087`).
  - `python3 .agents/scripts/check_style_and_citations.py` -> exit `0` (`146` files scanned, `0` blocking, `0` advisory, `203` DOIs / `94` arXiv checked, zero running-prose em-dashes).
  - `python3 .agents/scripts/check_crossrefs.py`, `python3 .github/checks/structure.py`, `python3 .agents/scripts/check_notation.py` -> exit `0`.

## Primary-Source Verification Log

| Source / Numeral Cited | Location (`file:line`) | Appendix C/D Status | External Verification (`VERIFIED-EXTERNAL` / `MISMATCH` / `UNVERIFIABLE-EXTERNAL`) | Locator / Query & Notes |
| :--- | :--- | :--- | :--- | :--- |
| Sniedovich (2012) `10.1111/j.1475-3995.2011.00790.x` | `book-src/appendix-c-sources.md:972` | Present in App. C | `VERIFIED-EXTERNAL` | `search_web` confirmed *Int. Trans. Oper. Res.* 19(1-2), 253-281. |
| Maluf et al. (2022) `10.1590/1980-549720220013.supl.2.1` | `book-src/appendix-c-sources.md:704` | Present in App. C | `VERIFIED-EXTERNAL` | `search_web` confirmed *Rev. Bras. Epidemiol.* 25(Supl. 2). |
| Liddell & Kruschke (2018) `10.1016/j.jesp.2018.08.009` | `book-src/appendix-c-sources.md:665`, `book-src/appendix-d-claim-ledger.md:301` | Present in App. C & D | `VERIFIED-EXTERNAL` | `search_web` confirmed *J. Exp. Soc. Psychol.* 79, 328-348. |
| Miao et al. (2019/2024) `10.1145/3592389` | `book-src/appendix-c-sources.md:749` | Present in App. C | `VERIFIED-EXTERNAL` | `search_web` confirmed *ACM / IMS J. Data Sci.* 1(2), 1-23 (2024). |
| Gilbert et al. (2016) `10.1126/science.aad7243` | `book-src/appendix-c-sources.md:447`, `book-src/68-s4-r3-clinical-vital-exposure.md:41` | Added to App. C | `VERIFIED-EXTERNAL` | `search_web` confirmed *Science* 351(6277), 1037. |
| Goodman & Greenland (2007) `10.1371/journal.pmed.0040168` | `book-src/appendix-c-sources.md:467`, `book-src/68-s4-r3-clinical-vital-exposure.md:37` | Added to App. C | `VERIFIED-EXTERNAL` | `search_web` confirmed *PLoS Med.* 4(4), e168. |
| Kestemont et al. (2022) `10.1126/science.abl7655` | `book-src/appendix-c-sources.md:594`, `book-src/appendix-d-claim-ledger.md:310` | Added to App. C, linked App. D | `VERIFIED-EXTERNAL` | `search_web` confirmed *Science* 375(6582), 765-769. |
| Mahaffey et al. (2013) `10.1016/j.ahj.2013.05.004` | `book-src/appendix-c-sources.md:697`, `book-src/68-s4-r3-clinical-vital-exposure.md:27` | Added to App. C | `VERIFIED-EXTERNAL` | `search_web` confirmed *Am. Heart J.* 166(2), 240-249.e1. |
| Nissen & Wolski (2010) `10.1001/archinternmed.2010.207` | `book-src/appendix-c-sources.md:799`, `book-src/68-s4-r3-clinical-vital-exposure.md:27` | Added to App. C | `VERIFIED-EXTERNAL` | `search_web` confirmed *Arch. Intern. Med.* 170(14), 1191-1201. |
| Meehl (1957) `10.1037/h0047554` | `book-src/appendix-c-sources.md:740`, `book-src/70-s4-r5-clinical-pure-epistemic.md:36` | Added to App. C | `VERIFIED-EXTERNAL` | `search_web` confirmed *J. Couns. Psychol.* 4(4), 268-273. |
| Schymanski et al. (2014) `10.1021/es5002105` | `book-src/appendix-c-sources.md:935` | Added to App. C | `VERIFIED-EXTERNAL` | `search_web` confirmed *Environ. Sci. Technol.* 48(4), 2097-2098. |
| Bjorkegren et al. (2020/2026) `10.1257/aer.20241087` | `book-src/appendix-d-claim-ledger.md:312` | Present in App. C & D | `VERIFIED-EXTERNAL` | `search_web` confirmed *Am. Econ. Rev.* 116(9), 3263-3293 (2026). |

## Reviewer Independence Disclosure

This review was conducted independently in strictly read-only Review Mode by `rigor-verifier` on isolated worktree commits `0a313a35ef80cca560f5a830c0093558905a43a3` and `3aa9281ff1e3753fc59138e8b62b71b95d386e66` without modifying any manuscript or repository source files.
