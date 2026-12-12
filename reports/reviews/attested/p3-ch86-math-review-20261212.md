# Review Report -- Chapter 86 Posture Before Bowstring Draws, Mathematical Pass

- **Specialist:** `logic-systems`
- **Date (UTC/Local):** `2026-12-13 00:10 UTC`
- **Target File(s):** `book-src/86-posture-before-bowstring-draws.md`
- **Leontief Verdict:** `CLEAN`

## Audited Central Thesis

The corrected passages keep the cost-loss and clinical regret cutoffs on their stated arguments, state the limited-liability asymmetry as a modeling premise instead of an empirical finding, add the null expectation condition and the pre-data commitment that make the e-value family valid, and restate the five empirical studies as rater scatter, risk mismatch and diagnostic ambiguity without claiming shared door bias. The review was executed by the coordinating agent under the owner's written authorization of 2026-12-12, with no independent reviewer available or participating.

## Findings

No verified defects within this specialist's scope; none found in the corrected passages.

## Verification & Counterexamples

- **Commands / Checks Run:**
  - `book-src/86-posture-before-bowstring-draws.md:91`: checked the cost-loss paragraph; both thresholds stay inside the printed interval for positive outlay, mitigated harm and non-negative liability, and the liability asymmetry is now a modeling premise, so the disclosure requirement follows from the stated premises rather than from an empirical claim about institutions.
  - `book-src/86-posture-before-bowstring-draws.md:95`: checked symbolically that the averaging e-value is the arithmetic mean of the specification e-values, so appending a branch with a value above the mean raises the mean and appending one below lowers it, and that the step-up rejection rule is monotone in the sorted e-values at a fixed level.
  - `book-src/86-posture-before-bowstring-draws.md:95`: checked that the family validity statement is conditioned on each null expectation bounded by one and on pre-data commitment of the specification family and decision rule, so the guarantee is attached to the full family rather than to a selected branch.
  - `book-src/86-posture-before-bowstring-draws.md:125`: checked that the archive sentence now counts five studies in four settings, matching the two pretrial and three pathology studies enumerated below it.
  - `book-src/86-posture-before-bowstring-draws.md:129`: checked the New York City figures; the top percentile risk, the released share, and the observed non-appearance and rearrest rates among the released subset are reported as a pooled mismatch, so no individual-level causal claim is added.
  - `book-src/86-posture-before-bowstring-draws.md:135`: checked symbolically that a positive covariance bound alone leaves the shared door bias unidentified, so the sentence correctly separates what the studies expose from what they cannot measure.
  - `book-src/86-posture-before-bowstring-draws.md:139`: checked the domain boundary; a branch above the mean inflates the average and can raise the rejection count, a branch below the mean deflates the average and reduces it, and post-hoc family growth weakens the envelope, so the direction of each distortion follows from the printed rule.
  - `python3 .agents/scripts/check_symbolic_math.py` -> exit `0` (`PASS`, all proofs passed).
  - `python3 .github/checks/structure.py` -> exit `0` (`all structural gates pass`).
  - `python3 .agents/scripts/check_notation.py --markdown` -> exit `0`.
  - `python3 .agents/scripts/check_style_and_citations.py` -> exit `0`.
- **Adversarial Inspection:**
  - `book-src/86-posture-before-bowstring-draws.md:95`: checked that the e-value conditions add no claim of exact family-wise error control beyond the intersection test and the step-up screening that the cited procedure supports.
  - `book-src/86-posture-before-bowstring-draws.md:135`: checked that the correlation remark stays a consistency statement and does not assert a point-identified rater covariance.

## Reviewer Independence Disclosure

The review was executed by the coordinating agent under the owner's authorization of 2026-12-12. No independent human reviewer was available; the owner authorized use of his name as the Tier-1 signoff in development mode. This artifact records work by the agent only and credits no other reviewing party.
