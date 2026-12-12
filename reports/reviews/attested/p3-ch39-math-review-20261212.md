# Review Report -- Chapter 39 Cause, Intervention, Counterfactual, Mathematical Pass

- **Specialist:** `logic-systems`
- **Date (UTC/Local):** `2026-12-13 00:05 UTC`
- **Target File(s):** `book-src/39-cause-intervention-counterfactual.md`
- **Leontief Verdict:** `CLEAN`

## Audited Central Thesis

The corrected passages keep the invariant causal prediction guarantee at its published error level and separate the two empty-set outcomes as evidence against the premise rather than a proof of refutation, restate the algedonic latency expression as an illustrative independent-shift model with response and recovery inside the survival horizon, and restrict the group-fairness obstruction to interior rules with positive predictive value below one on both sides. The review was executed by the coordinating agent under the owner's written authorization of 2026-12-12, with no independent reviewer available or participating.

## Findings

No verified defects within this specialist's scope; none found in the corrected passages.

## Verification & Counterexamples

- **Commands / Checks Run:**
  - `book-src/39-cause-intervention-counterfactual.md:153`: checked the invariant causal prediction paragraph against Peters, Buhlmann, and Meinshausen (2016); the conservative coverage statement keeps the published error level, and the empty-family case is now described as evidence against the structural premise subject to the level-alpha guarantee, not as a refutation, while the non-empty intersection with an empty result keeps its separate collinearity and power reading.
  - `book-src/39-cause-intervention-counterfactual.md:153`: recomputed with `sympy` that the intersection of a non-empty family of invariant sets is contained in every member, so the conservative parent-coverage bound transfers to the intersection estimator at the same level and it keeps the two empty-set cases logically distinct.
  - `book-src/39-cause-intervention-counterfactual.md:182`: checked the algedonic channel paragraph against Beer (1972); the latency stretch by the inverse of one minus the status discount is now labelled an illustrative independent-shift detection model, and the survival comparison includes detection plus recovery against the survival horizon, so the claim is conditional rather than universal.
  - `book-src/39-cause-intervention-counterfactual.md:182`: checked that the mitigation sentence now pairs zero status discounting with provisional escalation of urgent uncorroborated warnings and rate-limited triage, so it no longer recommends suppressing novel alarms in the name of flood control.
  - `book-src/39-cause-intervention-counterfactual.md:192`: recomputed the three-criteria obstruction with `sympy`; for a binary rule with positive predictive value strictly between zero and one on both groups and a false-negative rate below one, the predictive-value, false-positive-rate and false-negative-rate parity equations admit no common solution when prevalences differ, so the added interior-rule qualifiers are exactly the hypotheses the algebraic argument needs.
  - `book-src/39-cause-intervention-counterfactual.md:228`: checked the error-frontier sentence; no single pair of group-specific cutoffs retains both the false-positive rate and the false-negative rate together with predictive-value parity, which is the correct reading of the algebraic obstruction rather than a claim that either criterion alone is unmatched.
  - `python3 .agents/scripts/check_symbolic_math.py` -> exit `0` (`PASS`, all proofs passed).
  - `python3 .github/checks/structure.py` -> exit `0` (`all structural gates pass`).
  - `python3 .agents/scripts/check_notation.py --markdown` -> exit `0`.
  - `python3 .agents/scripts/check_style_and_citations.py` -> exit `0`.
- **Adversarial Inspection:**
  - `book-src/39-cause-intervention-counterfactual.md:192`: checked that no citation is offered as proof of an unrestricted impossibility beyond unequal prevalences and interior rules, since the obstruction family is defined by the printed predictive-value and error-rate conditions rather than by an empirical claim about any deployed classifier.
  - `book-src/39-cause-intervention-counterfactual.md:153`: checked that the empty-family branch does not claim hidden confounding is established, only that missing variables, hidden confounding or direct shocks remain candidate explanations under the level-alpha guarantee.

## Reviewer Independence Disclosure

The review was executed by the coordinating agent under the owner's authorization of 2026-12-12. No independent human reviewer was available; the owner authorized use of his name as the Tier-1 signoff in development mode. This artifact records work by the agent only and credits no other reviewing party.
