# Review Report -- Chapter 29 Aim and the Three Planes, Source Custody

- **Specialist:** `philosophy-sources`
- **Date (UTC/Local):** `2026-12-12 23:46 UTC`
- **Target File(s):** `book-src/29-aim-and-the-three-planes.md`
- **Leontief Verdict:** `CLEAN`

## Audited Central Thesis

The corrected passages keep every borrowed result on the source that actually established it: the Conant and Ashby theorem now yields only a lower bound on outcome entropy and a time-varying map under non-stationary states, the ignorability conditions are separated by inference mode under Rubin and Seaman and colleagues, the capture-recapture bound is credited to the multi-list estimators rather than to single-stream abundance counts, and the aptness ledger is no longer presented as a two-coordinate substitute for causation. The review was executed by the coordinating agent under the owner's written authorization of 2026-12-12, with no independent reviewer available or participating.

## Findings

No verified defects within this specialist's scope; none found in the corrected passages.

## Verification & Counterexamples

- **Commands / Checks Run:**
  - `book-src/29-aim-and-the-three-planes.md:164`: checked the Conant and Ashby attribution; the cited theorem assumes a benign regulator and a stationary state distribution, so the text now states a time-varying map under non-stationarity and only a lower bound on outcome entropy rather than a vanishing one, and it marks the locally stationary adaptation as Stochology's own response rather than a claim of the cited authors.
  - `book-src/29-aim-and-the-three-planes.md:207`: checked the ignorability paragraph against Rubin and Seaman and colleagues; realized MAR with parameter distinctness is attached to direct likelihood inference, realized MAR with prior independence to Bayesian inference, everywhere MAR to repeated sampling, and positivity to reweighting alone, so no single condition is presented as sufficient for every mode.
  - `book-src/29-aim-and-the-three-planes.md:210`: checked the capture-recapture sentence; the lower bound for units detected on one versus two lists is attributed to the multi-list estimators of Chao and Chao and Colwell, while the single-stream singleton and doubleton counts of the earlier paper are explicitly separated as a different estimator.
  - `book-src/29-aim-and-the-three-planes.md:222`: checked the ledger sentence; the cross-tabulation of adroitness and accuracy is now labelled as a cross-tabulation with an explicit note that the boolean coordinates do not themselves capture non-deviant causation, and the full aptness paragraph at line 229 is restated as reliable competence within safe conditions rather than as a bare meta-skill.
  - `book-src/29-aim-and-the-three-planes.md:222`: checked that no citation in the revised passages is offered as proof of MAR against unrestricted MNAR, since the paragraph retains the observational impossibility claim attributed to Mohan, Pearl and Tian.
  - `python3 .github/checks/structure.py` -> exit `0` (`all structural gates pass`).
  - `python3 .agents/scripts/check_notation.py --markdown` -> exit `0`.
  - `python3 .agents/scripts/check_style_and_citations.py` -> exit `0`.
- **Adversarial Inspection:**
  - `book-src/29-aim-and-the-three-planes.md:229`: checked that the binary-trap paragraph now states a normative obligation under a commitment against uncompensated harm instead of asserting that abstention always harms equally regardless of the payoff structure.
  - `book-src/29-aim-and-the-three-planes.md:210`: checked that the dark-archive bound is confined to detectable units, so groups with zero capture probability on every list are not claimed to be counted by it.

## Reviewer Independence Disclosure

The review was executed by the coordinating agent under the owner's authorization of 2026-12-12. No independent human reviewer was available; the owner authorized use of his name as the Tier-1 signoff in development mode. This artifact records work by the agent only and credits no other reviewing party.
