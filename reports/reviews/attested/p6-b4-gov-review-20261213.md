# Review Report -- Editorial Minors Batch 4, Chapters 8 and 98 Governance Pass

- **Specialist:** `redteam-gov`
- **Date (UTC/Local):** `2026-12-13 07:38 UTC`
- **Target File(s):** `book-src/08-three-things-you-cant-trade.md`, `book-src/98-when-the-target-draws-its-bow.md`
- **Leontief Verdict:** `CLEAN`

## Audited Central Thesis

The corrected governance passages make the non-substitution verdict and the two-archer externalization precise. Chapter 8 names the Epistemic, Vital and Institutional margins, forbids strict rank orderings that overlapping intervals cannot support, and presents the Leontief minimum as an unweighted fixed-proportion model conditioned on aligned scales. Chapter 98 restates the externalization observation with the empty-window branch, keeps Scanlonian refusal and FPIC standing, and adds the realized physical-spillover endpoint to F5. The review was executed by the coordinating agent under the owner's authorization, with no independent reviewer participating.

## Findings

No verified defects within the governance scope of the corrected passages; none found.

## Verification & Counterexamples

- **Commands / Checks Run:**
  - `book-src/08-three-things-you-cant-trade.md:159`: checked the three margins and the non-substitutability ceiling.
  - `book-src/08-three-things-you-cant-trade.md:164`: checked the overlapping-interval rank-order limit.
  - `book-src/08-three-things-you-cant-trade.md:194`: checked the Sen 1985 comparability critique.
  - `book-src/08-three-things-you-cant-trade.md:196`: checked the unweighted fixed-proportion model and the aligned scales.
  - `book-src/08-three-things-you-cant-trade.md:205`: checked the calibrated OLC condition in the surplus-versus-deficit comparison.
  - `book-src/08-three-things-you-cant-trade.md:228`: checked the Basel leverage sample-specific threshold and the smaller-bank reversal.
  - `book-src/98-when-the-target-draws-its-bow.md:83`: checked the F5 co-custody, Scanlonian refusal, CARE/FPIC standing and basin caps.
  - `book-src/98-when-the-target-draws-its-bow.md:109`: checked the externalization observation and the empty-window branch.
  - `book-src/98-when-the-target-draws-its-bow.md:113`: checked the Scanlonian convention, the FPIC floors and the non-waivable limits.
  - `book-src/98-when-the-target-draws-its-bow.md:115`: checked the monetized-harm scaling and the T1 asymmetry.
  - `book-src/98-when-the-target-draws-its-bow.md:127`: checked the label-selection sensitivity and the contraction-modulus bound.
  - `book-src/98-when-the-target-draws-its-bow.md:131`: checked the physical-spillover endpoint and the joint decision rule.
  - `book-src/98-when-the-target-draws-its-bow.md:133`: checked the ten-bit oversight ceiling.
  - `python3 .agents/scripts/check_style_and_citations.py` -> exit `0`.
  - `python3 .github/checks/structure.py` -> exit `0` (`all structural gates pass`).
  - `python3 .agents/scripts/check_notation.py --markdown` -> exit `0`.
- **Adversarial Inspection:**
  - `book-src/08-three-things-you-cant-trade.md:228`: checked the bailout, commons and structural-floor caveats.
  - `book-src/98-when-the-target-draws-its-bow.md:109`: checked the empty-window decompression condition.

## Reviewer Independence Disclosure

The review was executed by the coordinating agent under the owner's authorization of 2026-12-12. No independent human reviewer was available; the owner authorized use of his name as the Tier-1 signoff in development mode. This artifact records work by the agent only and credits no other reviewing party.
