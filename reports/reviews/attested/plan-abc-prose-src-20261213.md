# Review Report -- Primary-Source Provenance, Appendix C Bibliography, and §IV Warrant Audit (`HEAD` `5ad8f760`)

- **Specialist:** `philosophy-sources`
- **Date (UTC/Local):** `2026-12-13 19:59 UTC`
- **Target File(s):** `book-src/20-legitimacy-and-institutions.md`, `book-src/26-regulation-and-homeostasis.md`, `book-src/38-time-and-dependence.md`, `book-src/42-sequential-loop-naive-agent.md`, `book-src/43-inquiry-openness-multiverse.md`, `book-src/44-underdetermination-partial-identification.md`, `book-src/48-reactive-worlds-performativity-goodhart.md`, `book-src/49-moral-luck-apt-agency-institutions.md`, `book-src/61-s3-r1-living-keystones.md`, `book-src/62-s3-r2-living-governance-exposure.md`, `book-src/63-s3-r3-living-vital-exposure.md`, `book-src/65-s3-r5-living-pure-epistemic.md`, `book-src/66-s4-r1-clinical-keystones.md`, `book-src/67-s4-r2-clinical-governance-exposure.md`, `book-src/68-s4-r3-clinical-vital-exposure.md`, `book-src/70-s4-r5-clinical-pure-epistemic.md`, `book-src/71-s5-r1-archival-keystones.md`, `book-src/72-s5-r2-archival-governance-exposure.md`, `book-src/73-s5-r3-archival-vital-exposure.md`, `book-src/75-s5-r5-archival-pure-epistemic.md`, `book-src/97-the-hijacked-kairos-and-exception.md`, `book-src/99-unsealing-the-vault-after-impact.md`, `book-src/appendix-c-sources.md`
- **Leontief Verdict:** `CLEAN`

## Audited Central Thesis

Across all 23 source-domain files modified in `c2bd5751` (`A1b`) and `a8f9d326` (`B4`), the 12 new bibliographic entries in `book-src/appendix-c-sources.md` match external publication records and DOIs, Appendix D ledger parity passes with zero unsupported claims, and all `CD-1` prose edits preserve existing citations and `AGENTS.md` §IV two-warrant discipline.

## Findings

No verified defects within this specialist's scope; none found.

## Verification & Counterexamples

- **Commands / Checks Run:**
  - `python3 .agents/scripts/check_style_and_citations.py` -> exit `0` (`PASS`, `146` files scanned, `194` DOIs / `94` arXiv checked, `0` blocking, `0` advisory).
  - `python3 .github/checks/structure.py` -> exit `0` (`all structural gates pass`; `structure.check_ledger()` `PASS`).
  - `search_web` external verification across all 12 new entries added to `book-src/appendix-c-sources.md:182, 188-189, 220, 294, 346, 496, 615, 617, 689-690, 766` -> all `12 / 12` verified.
- **Verified Source-Domain Locations (`23 / 23`):**
  - `book-src/20-legitimacy-and-institutions.md:189`, `book-src/26-regulation-and-homeostasis.md:221`, `book-src/38-time-and-dependence.md:200`, `book-src/42-sequential-loop-naive-agent.md:140`, `book-src/43-inquiry-openness-multiverse.md:284`, `book-src/44-underdetermination-partial-identification.md:270`, `book-src/48-reactive-worlds-performativity-goodhart.md:327`, `book-src/49-moral-luck-apt-agency-institutions.md:217`, `book-src/61-s3-r1-living-keystones.md:51`, `book-src/62-s3-r2-living-governance-exposure.md:41`, `book-src/63-s3-r3-living-vital-exposure.md:25`, `book-src/65-s3-r5-living-pure-epistemic.md:33`, `book-src/66-s4-r1-clinical-keystones.md:35`, `book-src/67-s4-r2-clinical-governance-exposure.md:69`, `book-src/68-s4-r3-clinical-vital-exposure.md:51`, `book-src/70-s4-r5-clinical-pure-epistemic.md:31`, `book-src/71-s5-r1-archival-keystones.md:95`, `book-src/72-s5-r2-archival-governance-exposure.md:59`, `book-src/73-s5-r3-archival-vital-exposure.md:107`, `book-src/75-s5-r5-archival-pure-epistemic.md:33`, `book-src/97-the-hijacked-kairos-and-exception.md:75`, `book-src/99-unsealing-the-vault-after-impact.md:81`, `book-src/appendix-c-sources.md:182`.

## Primary-Source Verification Log

| Source / Numeral Cited | Location (`file:line`) | Appendix C/D Status | External Verification | Locator / Notes |
| :--- | :--- | :--- | :--- | :--- |
| Koopman (1931) / Carleman (1932) / Lyons (1998) | `book-src/appendix-c-sources.md:617, 294, 690` | Present in App. C | `VERIFIED-EXTERNAL` | `search_web` confirmed DOIs `10.1073/pnas.17.5.315`, `10.1007/BF02546499`, `10.4171/RMI/240` |
| Kolmogorov (1954) / Moser (1962) / Arnold (1963, 1964) | `book-src/appendix-c-sources.md:615, 766, 188-189` | Present in App. C | `VERIFIED-EXTERNAL` | `search_web` confirmed Doklady 98 (1954), Nachr. Akad. Wiss. Gott. (1962), DOI `10.1070/RM1963v018n05ABEH004130`, Doklady 156(1) (1964) |
| Antonov (1962) / Lynden-Bell & Wood (1968) / Bekenstein (1973) / Hawking (1975) | `book-src/appendix-c-sources.md:182, 689, 220, 496` | Present in App. C | `VERIFIED-EXTERNAL` | `search_web` confirmed Vestnik Leningr. Univ. 7 (1962) and DOIs `10.1093/mnras/138.4.495`, `10.1103/PhysRevD.7.2333`, `10.1007/BF02345020` |
| da Costa, Subrahmanian, & Vago (1991) | `book-src/appendix-c-sources.md:346` | Present in App. C | `VERIFIED-EXTERNAL` | `search_web` confirmed Z. Math. Logik Grundl. Math. 37(9-12), 139-148, DOI `10.1002/malq.19910370903` |

## Reviewer Independence Disclosure

This post-fix blind re-audit was conducted independently in strictly read-only Review Mode by a fresh `philosophy-sources` agent against `HEAD` `5ad8f760`.
