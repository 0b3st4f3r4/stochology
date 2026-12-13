# Review Report -- Editorial Minors Batch 2, Chapters 87, 92 and 95 Mathematical Pass

- **Specialist:** `logic-systems`
- **Date (UTC/Local):** `2026-12-13 07:30 UTC`
- **Target File(s):** `book-src/87-aiming-against-counterfactual-winds.md`, `book-src/92-sealed-bow-and-uncommuted-verdict.md`, `book-src/95-collision-at-ten-bits-per-second.md`
- **Leontief Verdict:** `CLEAN`

## Audited Central Thesis

The corrected passages keep every quantitative claim inside its stated assumptions. Chapter 87 marks the Gettier ratio as scale-invariant with counts rather than shares, moves the interval calibration to the asymptotic regime, and presents the DRO collapse as an explicit counterexample with the light-exponential-tail and [0, 100] support conditions visible. Chapter 92 preserves the tape invariance and adds the bounded-coordinate correction to IUT level. Chapter 95 keeps Kingman, the 36.79 percent baseline and the power bound under their finite-moment conditions. The review was executed by the coordinating agent under the owner's authorization, with no independent reviewer participating.

## Findings

No verified defects within the mathematical scope of the corrected passages; none found.

## Verification & Counterexamples

- **Commands / Checks Run:**
  - `book-src/87-aiming-against-counterfactual-winds.md:72`: checked the scale-invariant G(p,c), the count convention and the p-value distinction.
  - `book-src/87-aiming-against-counterfactual-winds.md:88`: checked the asymptotic interval conditions and the conservative sufficient z choice.
  - `book-src/87-aiming-against-counterfactual-winds.md:96`: checked the explicit-counterexample framing.
  - `book-src/87-aiming-against-counterfactual-winds.md:98`: checked the light-exponential-tail assumption and the finite dimension m.
  - `book-src/87-aiming-against-counterfactual-winds.md:100`: checked the [0, 100] counterexample with f = 0.80 and true mean 28.
  - `book-src/92-sealed-bow-and-uncommuted-verdict.md:97`: checked the w_t invariance and the stage-permutation consequences.
  - `book-src/92-sealed-bow-and-uncommuted-verdict.md:119`: checked the symmetric-tie bias formula and the positive variance sum.
  - `book-src/92-sealed-bow-and-uncommuted-verdict.md:125`: checked the offline ex-post band and the IUT multiplicity wording.
  - `book-src/92-sealed-bow-and-uncommuted-verdict.md:135`: checked the bounded-coordinate IUT level and the allocation-drift diagnostics.
  - `book-src/92-sealed-bow-and-uncommuted-verdict.md:139`: checked the HMAC pre-seal truncation and the sequential allocation drift.
  - `book-src/95-collision-at-ten-bits-per-second.md:35`: checked the finite second moments and sub-unit utilization.
  - `book-src/95-collision-at-ten-bits-per-second.md:37`: checked the stationary M/M/1 sojourn law and the 36.79 percent breach.
  - `book-src/95-collision-at-ten-bits-per-second.md:47`: checked the Power_surf bound and the tail-index distinction.
  - `book-src/95-collision-at-ten-bits-per-second.md:53`: checked the cognitive bit budget and the baseline recovery.
  - `book-src/95-collision-at-ten-bits-per-second.md:77`: checked the stationary-benchmark derivation.
  - `python3 .agents/scripts/check_style_and_citations.py` -> exit `0`.
  - `python3 .github/checks/structure.py` -> exit `0` (`all structural gates pass`).
  - `python3 .agents/scripts/check_notation.py --markdown` -> exit `0`.
  - `python3 .agents/scripts/check_symbolic_math.py` -> exit `0` (`PASS`, all proofs passed).
- **Adversarial Inspection:**
  - `book-src/87-aiming-against-counterfactual-winds.md:88`: checked the asymptotic scope of the coverage claim.
  - `book-src/92-sealed-bow-and-uncommuted-verdict.md:135`: checked the level-alpha marginal premise.

## Reviewer Independence Disclosure

The review was executed by the coordinating agent under the owner's authorization of 2026-12-12. No independent human reviewer was available; the owner authorized use of his name as the Tier-1 signoff in development mode. This artifact records work by the agent only and credits no other reviewing party.
