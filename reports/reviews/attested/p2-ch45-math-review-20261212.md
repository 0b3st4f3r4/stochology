# Review Report -- Chapter 45 Mathematical Corrections on Archive Inference

- **Specialist:** `logic-systems`
- **Date (UTC/Local):** `2026-12-12 22:22 UTC`
- **Target File(s):** `book-src/45-world-to-archive-big-data-paradox.md`
- **Leontief Verdict:** `CLEAN`

## Audited Central Thesis

The chapter 45 corrections are mathematically sound: Moulton's design effect now states the sign of the dispersion correction, the Horvitz-Thompson estimator is tied to inverse inclusion probabilities while Hájek keeps generic positive weights, approximate differential privacy states the composition requirement, record-level noise is represented as a population-wide perturbation with the observed-share rescaling made explicit, Meng's harmonic limit is scoped to fixed correlation and population variance, and the MNAR quantile envelope is separated from its unbounded-support behaviour. The review was executed by the coordinating agent under the owner's written authorization of 2026-12-12, with no independent reviewer available or participating.

## Findings

No verified defects within this specialist's scope; none found in the corrected passages.

## Verification & Counterexamples

- **Commands / Checks Run:**
  - `book-src/45-world-to-archive-big-data-paradox.md:192`: recomputed the effective cluster size with `sympy`; `\tilde{m} = \bar{m}(1 + \mathrm{CV}^2(m)) = \sum_c m_c^2/n` holds, so the dispersion term vanishes at `\mathrm{CV}(m) = 0` and the sign of the correction follows the sign of `\rho_I`.
  - `book-src/45-world-to-archive-big-data-paradox.md:192`: checked that the negative-correlation branch stays inside the positive-semidefinite condition `1 + (m_{\max} - 1)\rho_I > 0`, so the reported `(0, 1)` range is not asserted outside that domain.
  - `book-src/45-world-to-archive-big-data-paradox.md:202`: checked that `w_i = 1/\pi_i` is asserted only for the design-based estimator and that pairwise positivity is carried by the variance clause.
  - `book-src/45-world-to-archive-big-data-paradox.md:265`: checked that `\delta \ll 1/n` is justified by worst-case disclosure and that composition over repeated releases is stated as an additional requirement.
  - `book-src/45-world-to-archive-big-data-paradox.md:271`: checked the rescaling; a perturbation applied only to observed rows has variance `f\sigma_Z^2`, and dividing out `f` recovers the population-wide `\sigma_Z^2` used in the identity.
  - `book-src/45-world-to-archive-big-data-paradox.md:275`: checked that the reliability-ratio attenuation `|\rho_{R, Y+Z}| = |\rho_{R,Y}|\sigma_Y/\sqrt{\sigma_Y^2 + \sigma_Z^2}` holds, so the inflation of `n_{\mathrm{Meng}}` follows without reducing bias.
  - `book-src/45-world-to-archive-big-data-paradox.md:306`: checked the edge limits; `f \to 1^-` sends `n_{\mathrm{Meng}} \to \infty`, and fixed `f`, `\rho_{R,Y}` and `\sigma_Y^2` leave it invariant in `n`.
  - `book-src/45-world-to-archive-big-data-paradox.md:315`: checked that the mean and quantile standard errors target distinct functionals, and that vanishing density inflates the quantile error rather than the mean error.
  - `book-src/45-world-to-archive-big-data-paradox.md:317`: checked the CDF envelope `F_Y(y) \in [f F_{\mathrm{obs}}(y), f F_{\mathrm{obs}}(y) + 1 - f]`; inversion gives the stated piecewise quantile branches, and `f = 1` collapses them to `F_{\mathrm{obs}}^{-1}(p)`.
  - `book-src/45-world-to-archive-big-data-paradox.md:321`: checked that under unbounded support only the outer branches diverge, while interior bounds for `p \in (1 - f, f)` remain finite.
  - `python3 .agents/scripts/check_symbolic_math.py` -> exit `0` (`PASS`).
  - `python3 .github/checks/structure.py` -> exit `0` (`all structural gates pass`).
- **Adversarial Inspection:**
  - `book-src/45-world-to-archive-big-data-paradox.md:192`: checked that the additive composition claim is confined to the large-`C` limit with unit weights and shock independence.
  - `book-src/45-world-to-archive-big-data-paradox.md:275`: checked that the text does not claim the noise removes selection bias, only that it hides it behind a milder correlation.
  - `book-src/45-world-to-archive-big-data-paradox.md:317`: checked that the envelope requires bounded physical support and that no point identification is claimed at `f < 1`.
  - `book-src/45-world-to-archive-big-data-paradox.md:325`: checked that the fixed-denominator premise is attributed to inverse-probability weighting and not extended to the correlation-bound sensitivity count.

## Reviewer Independence Disclosure

The review was executed by the coordinating agent under the owner's authorization of 2026-12-12. No independent human reviewer was available; the owner authorized use of his name as the Tier-1 signoff in development mode. This artifact records work by the agent only and credits no other reviewing party.
