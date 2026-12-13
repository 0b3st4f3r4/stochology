# Review Report -- Editorial Minors Batch 2, Chapters 92 and 95 Governance Pass

- **Specialist:** `redteam-gov`
- **Date (UTC/Local):** `2026-12-13 07:28 UTC`
- **Target File(s):** `book-src/92-sealed-bow-and-uncommuted-verdict.md`, `book-src/95-collision-at-ten-bits-per-second.md`
- **Leontief Verdict:** `CLEAN`

## Audited Central Thesis

The corrected governance passages keep the seal, the liability arithmetic and the attention budget in place. Chapter 92 now counts seven transits as six crossings plus the closing return, keeps Innes 1990 as the limited-liability warrant, and states clawback escrow as satisfying q >= c rather than as a nominal shell penalty. Chapter 95 qualifies the leverage reversal by bank size, states Compliance DoS as raising the probability of exceeding survival time, and preserves the lexicographic floors and the ten-bit-per-second ceiling. The review was executed by the coordinating agent under the owner's authorization, with no independent reviewer participating.

## Findings

No verified defects within the governance scope of the corrected passages; none found.

## Verification & Counterexamples

- **Commands / Checks Run:**
  - `book-src/92-sealed-bow-and-uncommuted-verdict.md:63`: checked the seven-transit count as six crossings plus the closing return, and the telos/skopos attribution.
  - `book-src/92-sealed-bow-and-uncommuted-verdict.md:67`: checked the Innes 1990 liability warrant and the bankruptcy-remote escrow arithmetic.
  - `book-src/92-sealed-bow-and-uncommuted-verdict.md:75`: checked the care-impact appraisal wording and the Walters, da Silva and Morley citations.
  - `book-src/92-sealed-bow-and-uncommuted-verdict.md:77`: checked the ten-bit warning load, sub-critical utilization and the alarm-fatigue merge.
  - `book-src/95-collision-at-ten-bits-per-second.md:19`: checked the leverage reversal across large and smaller banks.
  - `book-src/95-collision-at-ten-bits-per-second.md:45`: checked the Audit-DoS probability wording.
  - `book-src/95-collision-at-ten-bits-per-second.md:69`: checked the within-budget reallocation qualifier and the lexicographic floors.
  - `book-src/95-collision-at-ten-bits-per-second.md:77`: checked the stationary M/M/1 benchmark deadline.
  - `book-src/95-collision-at-ten-bits-per-second.md:87`: checked the non-renewable-resource assumption and the collapse-equilibrium branch.
  - `book-src/95-collision-at-ten-bits-per-second.md:91`: checked the eroding-vital-normativity reading and the caregiver-strain units.
  - `python3 .agents/scripts/check_style_and_citations.py` -> exit `0`.
  - `python3 .github/checks/structure.py` -> exit `0` (`all structural gates pass`).
  - `python3 .agents/scripts/check_notation.py --markdown` -> exit `0`.
- **Adversarial Inspection:**
  - `book-src/92-sealed-bow-and-uncommuted-verdict.md:139`: checked the three T7 limits and the Part VII deferral.
  - `book-src/95-collision-at-ten-bits-per-second.md:47`: checked the tail-index and test-level distinction and the power bound.

## Reviewer Independence Disclosure

The review was executed by the coordinating agent under the owner's authorization of 2026-12-12. No independent human reviewer was available; the owner authorized use of his name as the Tier-1 signoff in development mode. This artifact records work by the agent only and credits no other reviewing party.
