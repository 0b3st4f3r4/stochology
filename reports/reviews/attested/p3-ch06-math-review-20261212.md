# Review Report -- Chapter 6 Who Is Missing from the Table, Mathematical Pass

- **Specialist:** `logic-systems`
- **Date (UTC/Local):** `2026-12-12 23:42 UTC`
- **Target File(s):** `book-src/06-who-is-missing-from-the-table.md`
- **Leontief Verdict:** `CLEAN`

## Audited Central Thesis

The corrected passages keep each estimator inside its stated design: the selection bound now refers to the expected design-level correlation rather than an unseen empirical quantity, the complete-census limit separates finite-roster variance from superpopulation variance, missingness without assumptions yields interval bounds rather than point repair, and the capture-recapture lower bound is limited to detectable units. The review was executed by the coordinating agent under the owner's written authorization of 2026-12-12, with no independent reviewer available or participating.

## Findings

No verified defects within this specialist's scope; none found in the corrected passages.

## Verification & Counterexamples

- **Commands / Checks Run:**
  - `book-src/06-who-is-missing-from-the-table.md:188`: recomputed the effective-sample-size law with `sympy`; setting the design-level selection correlation bound to zero reduces the bias term to zero and leaves the variance-effective count, while the bias term scales with the square of the bound, so unbiased designs combine variance and zero bias cleanly as stated.
  - `book-src/06-who-is-missing-from-the-table.md:197`: checked the complete-roster limit; as the sampling fraction reaches one the bias factor vanishes, and the symbolic limit leaves only the variance-effective count, so the residual cluster term belongs to a superpopulation parameter and not to the finite-roster mean.
  - `book-src/06-who-is-missing-from-the-table.md:206`: recomputed the worst-case interval width; at a missing share of one half and an outcome range of one the Manski bound is one half, and the width grows linearly with the missing share, confirming the stated dependence.
  - `book-src/06-who-is-missing-from-the-table.md:212`: checked the one-list versus two-list bound; under individual detection heterogeneity the two-list incidence cannot fall below one-list incidence for detectable units, so the difference is a non-negative lower bound and zero-capture units drop out of it.
  - `python3 .agents/scripts/check_symbolic_math.py` -> exit `0` (`PASS`, all proofs passed).
  - `python3 .github/checks/structure.py` -> exit `0` (`all structural gates pass`).
  - `python3 .agents/scripts/check_notation.py --markdown` -> exit `0`.
  - `python3 .agents/scripts/check_style_and_citations.py` -> exit `0`.
- **Adversarial Inspection:**
  - `book-src/06-who-is-missing-from-the-table.md:188`: checked that the bound is placed on the expectation of the selection correlation rather than on its realized value, since a realized value can be undefined at a full census whereas the design-level expectation remains defined.
  - `book-src/06-who-is-missing-from-the-table.md:197`: checked that vanishing finite-roster variance is confined to an error-free complete census, since measurement error would reintroduce variance and the passage names that condition.

## Reviewer Independence Disclosure

The review was executed by the coordinating agent under the owner's authorization of 2026-12-12. No independent human reviewer was available; the owner authorized use of his name as the Tier-1 signoff in development mode. This artifact records work by the agent only and credits no other reviewing party.
