# Review Report -- Chapter 23 Statistical Physics and Time, Mathematical Pass

- **Specialist:** `logic-systems`
- **Date (UTC/Local):** `2026-12-12 23:40 UTC`
- **Target File(s):** `book-src/23-statistical-physics-and-time.md`
- **Leontief Verdict:** `CLEAN`

## Audited Central Thesis

The corrected passages keep the ensemble and time-average contrast inside the log-growth definition, restrict the ergodicity equality to its stated hypotheses, move the variance-drain and finite-horizon claim from a universal growth penalty to a possible divergence between expected utility and growth-rate optimality, and drop the redundant citation where the linear-stake condition is already named. The review was executed by the coordinating agent under the owner's written authorization of 2026-12-12, with no independent reviewer available or participating.

## Findings

No verified defects within this specialist's scope; none found in the corrected passages.

## Verification & Counterexamples

- **Commands / Checks Run:**
  - `book-src/23-statistical-physics-and-time.md:151`: recomputed the coin-toss game with `sympy`; one head and one tail give the product 0.9, so the geometric factor is the square root of 0.9, which is below one, and the mean log-growth rate is half the logarithm of 0.9, which is negative, so the single-path drain follows from the stated arithmetic rather than from an added assumption.
  - `book-src/23-statistical-physics-and-time.md:151`: checked that the ensemble statement is the arithmetic mean of 1.5 and 0.6, equal to 1.05, which differs from the geometric mean that governs one unpooled path, so the passage no longer conflates the two averages.
  - `book-src/23-statistical-physics-and-time.md:157`: checked the rewritten ergodicity sentence; the equality is now asserted only under the invariant measure and ergodicity hypotheses printed above it, and the qualifier that specific observables can still coincide is consistent with the definition, so the claim is no longer an unrestricted universal.
  - `book-src/23-statistical-physics-and-time.md:162`: checked the finite-horizon clause; a utility maximizer and a growth-rate maximizer can rank the same pair of lotteries differently once the horizon is finite, so the revised sentence states a possible divergence rather than a general depression of growth, matching the cited finite-horizon literature.
  - `book-src/23-statistical-physics-and-time.md:221`: checked that the linear-stake condition and its attribution now appear once, in the same sentence, and that the domain-boundary blockquote at line 223 repeats the condition without a second citation, so no reference is silently lost.
  - `python3 .agents/scripts/check_symbolic_math.py` -> exit `0` (`PASS`, all proofs passed).
  - `python3 .github/checks/structure.py` -> exit `0` (`all structural gates pass`).
  - `python3 .agents/scripts/check_notation.py --markdown` -> exit `0`.
  - `python3 .agents/scripts/check_style_and_citations.py` -> exit `0`.
- **Adversarial Inspection:**
  - `book-src/23-statistical-physics-and-time.md:151`: checked that the log-growth expression is introduced as the time average and not as a second ensemble statistic, so the two averages remain distinct objects.
  - `book-src/23-statistical-physics-and-time.md:157`: checked that the qualifier leaves the earlier non-ergodic examples intact, since those violate a stated hypothesis rather than the equality itself.

## Reviewer Independence Disclosure

The review was executed by the coordinating agent under the owner's authorization of 2026-12-12. No independent human reviewer was available; the owner authorized use of his name as the Tier-1 signoff in development mode. This artifact records work by the agent only and credits no other reviewing party.
