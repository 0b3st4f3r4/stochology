# Review Report -- Chapter 44 Mathematical Corrections Under Partial Identification

- **Specialist:** `logic-systems`
- **Date (UTC/Local):** `2026-12-12 22:20 UTC`
- **Target File(s):** `book-src/44-underdetermination-partial-identification.md`
- **Leontief Verdict:** `CLEAN`

## Audited Central Thesis

The chapter 44 corrections are mathematically sound: the anytime-valid bound is now stated per candidate parameter and inverted from Ville's inequality rather than asserted, the pre-specified refinement budget becomes an equal-weight mixture of conditionally valid branch processes, identification width is claimed constant only under fixed positive missingness, Lee trimming is scoped to the always-observed stratum, the Fréchet-Hoeffding survival bracket is separated from the all-cause censoring bracket, and the Imbens-Manski critical value is given its defining equation. The review was executed by the coordinating agent under the owner's written authorization of 2026-12-12, with no independent reviewer available or participating.

## Findings

No verified defects within this specialist's scope; none found in the corrected passages.

## Verification & Counterexamples

- **Commands / Checks Run:**
  - `book-src/44-underdetermination-partial-identification.md:143`: checked that the multiplier and null family are indexed by the candidate parameter, so the supermartingale bound applies per hypothesis.
  - `book-src/44-underdetermination-partial-identification.md:147`: recomputed the branch-mixture identity with `sympy`; the weights 1/(1 + K_max) are nonnegative and sum to one, so the mixture expectation is at most one under any null.
  - `book-src/44-underdetermination-partial-identification.md:149`: checked that the comparison against 1/alpha follows from Ville's inequality for the mixture and for each diluted branch.
  - `book-src/44-underdetermination-partial-identification.md:151`: checked the harmonic sum, H_{K+1} = sum_{k=0}^{K} (k+1)^{-1} > 1 for every K >= 1, so the mixture weights are not summable to one.
  - `book-src/44-underdetermination-partial-identification.md:176`: checked that the width identity is constant in n under fixed positive missingness.
  - `book-src/44-underdetermination-partial-identification.md:182`: checked that weighting by conditional control retention keeps the Lee target on the always-observed stratum.
  - `book-src/44-underdetermination-partial-identification.md:191`: checked that the Fréchet-Hoeffding bracket is stated for cause-specific latent survival and that the censoring bracket is an all-cause statement.
  - `book-src/44-underdetermination-partial-identification.md:202`: checked that the critical value is defined by the equation Phi(c_alpha + sqrt(n_eff) Delta_id / sigma_max) - Phi(-c_alpha) = 1 - alpha.
  - `book-src/44-underdetermination-partial-identification.md:225`: checked that ex-ante population, capacity and lag anchors are required to bound aggregate loss in units of C.
  - `book-src/44-underdetermination-partial-identification.md:228`: checked that unbounded support and heavy-tail moments are separated, with alpha <= 2 attached to variance-based intervals.
  - `book-src/44-underdetermination-partial-identification.md:266`: checked that Buffered Action requires non-lethality and a strict boundary in U_t.
  - `book-src/44-underdetermination-partial-identification.md:267`: checked that Safe Abstention is stated as weak net-loss dominance and that lethal cases route to Regime III.
  - `book-src/44-underdetermination-partial-identification.md:274`: checked that Lee trimming requires finite moments, and that the payer cap is separate from the physical limit and the hypothesis budget.
  - `book-src/44-underdetermination-partial-identification.md:276`: checked that refutable restrictions are described with empty identified sets for incompatible distributions, and that local violations are admitted as observationally compatible.
  - `python3 .agents/scripts/check_symbolic_math.py` -> exit `0` (`PASS`).
  - `python3 .github/checks/structure.py` -> exit `0` (`all structural gates pass`).
- **Adversarial Inspection:**
  - `book-src/44-underdetermination-partial-identification.md:147`: checked that the branch weights alone are not presented as establishing Lakatosian progressiveness.
  - `book-src/44-underdetermination-partial-identification.md:176`: checked that zero reporting gives 2(y_max - y_min) and complete reporting gives zero width.
  - `book-src/44-underdetermination-partial-identification.md:191`: checked that the Kaplan-Meier remark is presented as requiring independent censoring.

## Reviewer Independence Disclosure

The review was executed by the coordinating agent under the owner's authorization of 2026-12-12. No independent human reviewer was available; the owner authorized use of his name as the Tier-1 signoff in development mode. This artifact records work by the agent only and credits no other reviewing party.
