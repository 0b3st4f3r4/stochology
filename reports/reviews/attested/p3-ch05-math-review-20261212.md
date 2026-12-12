# Review Report -- Chapter 5 What a Number Doesn't Say, Mathematical Pass

- **Specialist:** `logic-systems`
- **Date (UTC/Local):** `2026-12-12 23:40 UTC`
- **Target File(s):** `book-src/05-what-a-number-doesnt-say.md`
- **Leontief Verdict:** `CLEAN`

## Audited Central Thesis

The corrected passages keep every quantitative claim inside the definitions printed beside it: sensitivity is bounded above by one hundred percent while the false-alarm rate is not, the three intake questions name prevalence, sensitivity and false-alarm rate separately, and the emergency guidance now treats pre-verified bounds as conditional on the time available. The review was executed by the coordinating agent under the owner's written authorization of 2026-12-12, with no independent reviewer available or participating.

## Findings

No verified defects within this specialist's scope; none found in the corrected passages.

## Verification & Counterexamples

- **Commands / Checks Run:**
  - `book-src/05-what-a-number-doesnt-say.md:193`: recomputed the positive predictive value with `sympy` at a low prevalence of one percent for the two comparisons the sentence makes; moving the false-alarm rate from five percent to one percent multiplies predictive value by roughly five, while moving sensitivity from ninety-five to ninety-nine percent changes it by about four percent, so the quoted ranking holds and the sensitivity ceiling argument supports it.
  - `book-src/05-what-a-number-doesnt-say.md:193`: checked the claim that the false-alarm rate can shrink below prevalence while sensitivity cannot exceed one hundred percent; a symbolic substitution confirms the false-alarm term may be made arbitrarily small and is not bounded by the prevalence, whereas the sensitivity term saturates at one.
  - `book-src/05-what-a-number-doesnt-say.md:210`: checked the three intake questions; the denominators are now prevalence, sensitivity among cases and false-alarm rate among non-cases, which is exactly the partition used by the predictive-value formula, so the audit questions interrogate the formula's own inputs.
  - `book-src/05-what-a-number-doesnt-say.md:213`: checked the revised sentence; a high false-positive rate, or a failure to risk refutation of a stated claim, now defeats the test, and the text no longer claims that pings bury catches in every such system.
  - `python3 .agents/scripts/check_symbolic_math.py` -> exit `0` (`PASS`, all proofs passed).
  - `python3 .github/checks/structure.py` -> exit `0` (`all structural gates pass`).
  - `python3 .agents/scripts/check_notation.py --markdown` -> exit `0`.
  - `python3 .agents/scripts/check_style_and_citations.py` -> exit `0`.
- **Adversarial Inspection:**
  - `book-src/05-what-a-number-doesnt-say.md:193`: checked that the comparison of a fivefold predictive-value gain against a four percent sensitivity gain is not reversed at any prevalence between zero and one, since the false-alarm term enters the denominator additively while sensitivity enters the numerator.
  - `book-src/05-what-a-number-doesnt-say.md:217`: checked that acting on pre-verified bounds is conditioned on emergency time limits, so the passage does not claim that prior verification removes the need to act under irreversible ruin.

## Reviewer Independence Disclosure

The review was executed by the coordinating agent under the owner's authorization of 2026-12-12. No independent human reviewer was available; the owner authorized use of his name as the Tier-1 signoff in development mode. This artifact records work by the agent only and credits no other reviewing party.
