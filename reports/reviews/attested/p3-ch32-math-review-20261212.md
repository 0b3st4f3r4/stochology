# Review Report -- Chapter 32 The Question Before the Data, Mathematical Pass

- **Specialist:** `logic-systems`
- **Date (UTC/Local):** `2026-12-12 23:45 UTC`
- **Target File(s):** `book-src/32-the-question-before-the-data.md`
- **Leontief Verdict:** `CLEAN`

## Audited Central Thesis

The corrected domain boundary keeps the disclosure obligation while making it conditional on what the notation can represent: the instance-versus-affected gap is demanded only where the cost-loss cutoff is defined, and incommensurable harms trigger a qualitative account instead of a scalar comparison. The review was executed by the coordinating agent under the owner's written authorization of 2026-12-12, with no independent reviewer available or participating.

## Findings

No verified defects within this specialist's scope; none found in the corrected passages.

## Verification & Counterexamples

- **Commands / Checks Run:**
  - recomputed with `sympy` that the instance cutoff ratio is scale-free only when the numerator and denominator carry the same unit, so a harm term without monetary scale removes the cutoff.
  - `book-src/32-the-question-before-the-data.md:224`: checked the revised boundary sentence against the cost-loss definition used earlier in the chapter; the instance cutoff is a ratio of loss terms that share money as their common unit, so the defined case is exactly the one where both cutoffs exist and their gap can be printed.
  - `book-src/32-the-question-before-the-data.md:224`: checked that the replacement obligation carries content; it names the affected harms and states the reason for the qualitative treatment, so a reader can still see which communities bear the spillover in the incommensurable case.
  - `book-src/32-the-question-before-the-data.md:224`: checked that mandatory publication of the prior-informed ratio is retained unconditionally, so the conditional clause narrows only the gap requirement and leaves the disclosure duty intact.
  - `python3 .agents/scripts/check_symbolic_math.py` -> exit `0` (`PASS`, all proofs passed).
  - `python3 .github/checks/structure.py` -> exit `0` (`all structural gates pass`).
  - `python3 .agents/scripts/check_notation.py --markdown` -> exit `0`.
  - `python3 .agents/scripts/check_style_and_citations.py` -> exit `0`.
- **Adversarial Inspection:**
  - `book-src/32-the-question-before-the-data.md:224`: checked that the qualitative branch cannot be used to skip disclosure entirely, because the antecedent is incommensurability of harms and not analyst inconvenience.
  - `book-src/32-the-question-before-the-data.md:224`: checked that the clause is consistent with the earlier multiverse statement, which already treats an unenumerable specification set as a boundary rather than as a licence to suppress the question.

## Reviewer Independence Disclosure

The review was executed by the coordinating agent under the owner's authorization of 2026-12-12. No independent human reviewer was available; the owner authorized use of his name as the Tier-1 signoff in development mode. This artifact records work by the agent only and credits no other reviewing party.
