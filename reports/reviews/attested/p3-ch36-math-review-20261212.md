# Review Report -- Chapter 36 Decision Loss Threshold, Mathematical Pass

- **Specialist:** `logic-systems`
- **Date (UTC/Local):** `2026-12-12 23:55 UTC`
- **Target File(s):** `book-src/36-decision-loss-threshold.md`
- **Leontief Verdict:** `CLEAN`

## Audited Central Thesis

The corrected passages replace uncorrelatedness with statistical independence as the condition for zero expected value of sample information, soften the causal reading of the Epic Sepsis validation into a contribution claim, qualify the Kingman warning as a possible rather than guaranteed overrun, and separate the robust statement about subjective intervals from the policy recommendation. The review was executed by the coordinating agent under the owner's written authorization of 2026-12-12, with no independent reviewer available or participating.

## Findings

No verified defects within this specialist's scope; none found in the corrected passages.

## Verification & Counterexamples

- **Commands / Checks Run:**
  - `book-src/36-decision-loss-threshold.md:219`: checked with `sympy` that a data variable independent of the payoff state leaves the conditional expected loss equal to the prior expected loss for every realization, so the expected value of sample information is zero, whereas mere zero correlation does not in general imply that equality for nonlinear loss functions, so the corrected condition is the sufficient one the claim needs.
  - `book-src/36-decision-loss-threshold.md:228`: checked the sepsis figures; with sensitivity 0.33 and predictive value 0.12 the printed complement 0.88 matches one minus the predictive value, and the revised wording marks alert fatigue as a possible consequence of that measured false-alarm share rather than as a proven causal effect of the model.
  - `book-src/36-decision-loss-threshold.md:232`: checked the queueing sentence; as cognitive utilization approaches one from below the Kingman expression grows without bound, but whether the resulting wait exceeds a given survival time depends on the arrival and service variability and on the horizon, so the modal wording is the correct one.
  - `book-src/36-decision-loss-threshold.md:260`: checked the King interval remark; a stated ninety percent subjective interval that covers the true value about half the time is a calibration failure, and the corrected sentence keeps that observation while offering coarse pre-committed ribbons as a safeguard rather than asserting that they strictly dominate point triggers.
  - `python3 .agents/scripts/check_symbolic_math.py` -> exit `0` (`PASS`, all proofs passed).
  - `python3 .github/checks/structure.py` -> exit `0` (`all structural gates pass`).
  - `python3 .agents/scripts/check_notation.py --markdown` -> exit `0`.
  - `python3 .agents/scripts/check_style_and_citations.py` -> exit `0`.
- **Adversarial Inspection:**
  - `book-src/36-decision-loss-threshold.md:219`: checked that independence is used only as a sufficient boundary for the zero-value result, so the passage does not claim that dependent data always carry positive value.
  - `book-src/36-decision-loss-threshold.md:260`: checked that the softened recommendation does not abandon the pre-commitment argument developed earlier in the chapter.

## Reviewer Independence Disclosure

The review was executed by the coordinating agent under the owner's authorization of 2026-12-12. No independent human reviewer was available; the owner authorized use of his name as the Tier-1 signoff in development mode. This artifact records work by the agent only and credits no other reviewing party.
