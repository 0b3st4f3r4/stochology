# Review Report -- Chapter 93 Fracturing the Frame Before the Seal, Mathematical Pass

- **Specialist:** `logic-systems`
- **Date (UTC/Local):** `2026-12-13 06:30 UTC`
- **Target File(s):** `book-src/93-fracturing-the-frame-before-the-seal.md`
- **Leontief Verdict:** `CLEAN`

## Audited Central Thesis

The corrected passages now keep the capture-recapture assumptions attached to the estimator that needs them: `Chao1` rests on single-stream multinomial singleton and doubleton counts while `Chao2` rests on multi-list symmetric incidence and non-negative list dependence, and the mixture *e*-process expectation is conditioned on the filtration $\mathcal{G}\_{s-1}$ rather than on the inquiry frame $\mathcal{F}\_t$. The review was executed by the coordinating agent under the owner's written authorization of 2026-12-12, with no independent reviewer available or participating.

## Findings

No verified defects within the mathematical scope of the corrected passages; none found.

## Verification & Counterexamples

- **Commands / Checks Run:**
  - `book-src/93-fracturing-the-frame-before-the-seal.md:47`: checked that `Chao1` is stated with its single-stream multinomial singleton and doubleton counts, that `Chao2` is stated with multi-list symmetric incidence and non-negative list dependence, and that the zero-singleton floor and the list-asymmetry bound failure stay attached to the estimator that can exhibit them.
  - `book-src/93-fracturing-the-frame-before-the-seal.md:53`: checked symbolically that the mixture *e*-process inequality conditions the expectation on the filtration $\mathcal{G}\_{s-1}$, so the Ville bound holds for the adaptive sequence while $\mathcal{F}\_t$ keeps its separate role as the inquiry frame.
  - `python3 .agents/scripts/check_symbolic_math.py` -> exit `0` (`PASS`, all proofs passed).
  - `python3 .agents/scripts/check_notation.py --markdown` -> exit `0`.
  - `python3 .agents/scripts/check_style_and_citations.py` -> exit `0`.
- **Adversarial Inspection:**
  - `book-src/93-fracturing-the-frame-before-the-seal.md:47`: checked that the corrected sentence adds no claim that `Chao1` tolerates list asymmetry or that `Chao2` tolerates negative dependence, so the estimator domains stay disjoint as printed.
  - `book-src/93-fracturing-the-frame-before-the-seal.md:53`: checked that naming the conditioning filtration leaves the null and the stopping rule unchanged, so the Ville level bound is not weakened by the notation split.

## Reviewer Independence Disclosure

The review was executed by the coordinating agent under the owner's authorization of 2026-12-12. No independent human reviewer was available; the owner authorized use of his name as the Tier-1 signoff in development mode. This artifact records work by the agent only and credits no other reviewing party.
