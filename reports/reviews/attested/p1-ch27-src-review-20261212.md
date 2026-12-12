# Review Report -- Chapter 27 Source and Attribution Custody

- **Specialist:** `philosophy-sources`
- **Date (UTC/Local):** `2026-12-12 22:10 UTC`
- **Target File(s):** `book-src/27-what-judging-is.md`
- **Leontief Verdict:** `CLEAN`

## Audited Central Thesis

The chapter 27 corrections keep every source attribution inside the claim it can carry: the telos and skopos distinction retains its Antipater, Cicero, Stobaeus and Plutarch lineage while scoping the internal end to aiming well rather than to outcome luck; the Frechet-Manski and design-effect clauses state their support, target-regime and covariance conditions; the tragedy readings separate institutional capture from constrained agency without adding sources; and the necessity claim now combines by conjunction or a non-compensatory minimum. The review was executed by the coordinating agent under the owner's written authorization of 2026-12-12, with no independent reviewer available or participating.

## Findings

No verified defects within this specialist's scope; none found in the eleven corrected passages.

## Verification & Counterexamples

- **Commands / Checks Run:**
  - `book-src/27-what-judging-is.md:128`: checked that the boundary rule now names the internal end of aiming well and the external target, and that the three refusals are described as binding judgment rather than as topics inquiry may not study.
  - `book-src/27-what-judging-is.md:180`: checked that the Frechet-Manski interval is scoped to bounded outcome support and a fixed target regime, and that the population identification width is separated from finite-sample confidence regions; the Manski (2003) and Imbens and Manski (2004) attributions remain the correct owners of the bound.
  - `book-src/27-what-judging-is.md:181`: checked that the additive design-effect composition is stated as an asymptotic approximation under one-way intracluster covariance, equal cluster sizes and weights independent of clusters, and that n_eff is presented as this work's operationalization rather than as Keynes's own quantity; the Meng (2018), Moulton (1986) and Kish (1965) attributions are unchanged and correctly attached.
  - `book-src/27-what-judging-is.md:188`: checked that the Antipater and Cicero passage still carries the internal-craft and external-hit split and that the added clause requires an evidentially defensible link to the aim before commitment without attributing that requirement to the cited authors.
  - `book-src/27-what-judging-is.md:190`: checked that the hit-only selection claim is conditioned on the reward rule observing only hits and leaving tail or externalized losses uncounted, so the inference is confined to that rule class.
  - `book-src/27-what-judging-is.md:196`: checked that Cynical Capture is now limited to the Cassandra and Creon material and no longer absorbs the Neoptolemus case, which the cited Aeschylus and Sophocles passages support.
  - `book-src/27-what-judging-is.md:198`: checked that constrained agency is stated as a distinct failure mode with the binary bind made explicit, and that the Aristotle Poetics attribution stays attached to the recognition reading rather than to the contestation claim.
  - `book-src/27-what-judging-is.md:200`: checked that necessity is stated as an all-required conjunction or, when scored on a common ordered adequacy scale, a non-compensatory minimum, so the bottleneck claim follows from necessity rather than from an averaging assumption.
  - `book-src/27-what-judging-is.md:226`: checked that the six mixed corners are distinguished from the transition out of the all-present corner and that the stop rule is presented as the direct consequence of exhausted survival reserves.
  - `python3 .agents/scripts/check_style_and_citations.py` -> exit `0`.
  - `python3 .agents/scripts/check_notation.py` -> exit `0`.
  - `python3 .github/checks/structure.py` -> exit `0`.
- **Adversarial Inspection:**
  - `book-src/27-what-judging-is.md:180`: checked that the bounded-support condition stays in force in the LaLonde sentence, so the benchmark illustration cannot be read as an unbounded identification claim.
  - `book-src/27-what-judging-is.md:181`: checked that the mean-squared-error equivalence criterion is named as the condition for the equivalent sample count, so the deflation is not presented as assumption-free.
  - `book-src/27-what-judging-is.md:188`: checked that a single lucky or unlucky result is distinguished from feedback patterns that justify revising the procedure, so the passage does not license outcome-based revision after one draw.
  - `book-src/27-what-judging-is.md:200`: checked that the non-compensatory minimum is confined to the retrospective reading and is not converted into an online optimization target.

## Reviewer Independence Disclosure

The review was executed by the coordinating agent under the owner's authorization of 2026-12-12. No independent human reviewer was available; the owner authorized use of his name as the Tier-1 signoff in development mode. This artifact records work by the agent only and credits no other reviewing party.
