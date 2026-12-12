# Review Report -- Chapter 46 Corrections, Mathematical Pass

- **Specialist:** `logic-systems`
- **Date (UTC/Local):** `2026-12-12 22:52 UTC`
- **Target File(s):** `book-src/46-non-identical-asymmetry-heavy-tails.md`
- **Leontief Verdict:** `CLEAN`

## Audited Central Thesis

The twelve chapter 46 corrections keep the heavy-tail apparatus inside premises it can actually carry: ordinal sums are demoted to coding-dependent decision rules with pre-registered codes, weights and cutoffs, CRPS pointwise finiteness is conditioned on two-sided pure-power Pareto tails, the four moment regimes are separated at `\alpha = 1, 2, 4` with finite kurtosis at `\alpha > 4` disjoined from the `\alpha > 2` CLT boundary, Hill/Rényi equalities are exact only for i.i.d. Pareto data and become working-model approximations under clustering, McNeil's Danish fits are reported as threshold-sensitive estimates, the Jensen gap is stated for integrable demand and convex nondecreasing penalty, and Fréchet--Hoeffding endpoint bounds are restricted to supermodular or submodular functionals. The review was executed by the coordinating agent under the owner's written authorization of 2026-12-12, with no independent reviewer available or participating.

## Findings

No verified defects within this specialist's scope; none found in the corrected passages.

## Verification & Counterexamples

- **Commands / Checks Run:**
  - `book-src/46-non-identical-asymmetry-heavy-tails.md:155`: checked that `\Delta\_{\mathrm{MW}}(A, B) = \mathbb{P}(A > B) + \frac{1}{2}\mathbb{P}(A = B) \in [0, 1]` stays invariant under any shared strictly increasing recoding `\psi`, and that the ordinal sum is now admitted only as a coding-dependent decision rule whose fixed codes, weights and cutoff are pre-registered and validated against external survival outcomes rather than claimed as an invariance-preserving estimator.
  - `book-src/46-non-identical-asymmetry-heavy-tails.md:171`: checked that the pointwise finiteness claim `\int (F(t) - \mathbf{1}\lbrace y \le t\rbrace)^2 dt < \infty` for `\alpha > 1/2` follows from the two-sided pure-power premise `\mathbb{P}(|X| > x) \sim c x^{-\alpha}`: the upper and lower tails each contribute `O(t^{-2\alpha})`, so the integral converges exactly when `2\alpha > 1`; the expected score diverges for `\alpha \le 1` while the kernel form `\mathbb{E}\_F|X - y| - \frac{1}{2}\mathbb{E}\_F|X - X^\prime|` is finite on `\mathcal{P}\_1` (`\alpha > 1`).
  - `book-src/46-non-identical-asymmetry-heavy-tails.md:181` and `book-src/46-non-identical-asymmetry-heavy-tails.md:186`: recomputed the Pareto moment boundary with `sympy`; `\int_1^\infty x^{p-\alpha-1} dx = 1/(\alpha - p)` is finite exactly for `p < \alpha`, so mean/variance existence switches at `\alpha = 1` and `\alpha = 2`, third and fourth moments at `\alpha = 3` and `\alpha = 4`, and finite kurtosis is confined to `\alpha > 4` while the Gaussian `\sqrt{n}` domain already begins at `\alpha > 2`.
  - `book-src/46-non-identical-asymmetry-heavy-tails.md:192`: verified with `sympy` that the i.i.d. Pareto log-spacing identities `\mathbb{E}[\hat{\xi}] = \xi`, `\mathrm{Var}(\hat{\xi}) = \xi^2/k` and `\mathbb{E}[\hat{\alpha}] = \frac{k}{k - 1}\alpha` are exact for the Gamma-spacing law, that the clustering step replaces them with approximations indexed by `k\_{\mathrm{eff}} = k/\mathrm{DEFF}\_{\mathrm{tail}}`, and that the bias identity `\alpha R'(\alpha) + \frac{1}{2}\alpha^2 R''(\alpha) = \frac{1}{2}\xi^2 \tilde{R}''(\xi)` with `\tilde{R}(\xi) = R(1/\xi)` has zero residual.
  - `book-src/46-non-identical-asymmetry-heavy-tails.md:206`: checked that the Danish fire claims are reported as fitted tail-shape estimates `\hat{\xi} \ge 0.50` with the `\hat{\xi} = 0.50` boundary at threshold `10`, together with threshold sensitivity and a finite fitted variance only after dropping the single largest claim; the passage scopes the number as a fitted estimate rather than a population value.
  - `book-src/46-non-identical-asymmetry-heavy-tails.md:208`: checked the overload inequality `\mathbb{E}[\phi((S\_t - C\_t)\_+)] \ge \phi((\mathbb{E}[S\_t - C\_t])\_+)` for integrable `S\_t` (`\alpha > 1`), convex nondecreasing `\phi` with `\phi(0) = 0`; because `(x)\_+` carries a kink at zero, the ordering is an equality only on the degenerate event `\mathbb{P}(S\_t > C\_t) = 0`.
  - `book-src/46-non-identical-asymmetry-heavy-tails.md:212`: checked that cancellation selection is expressed on the latent counterfactual delay with indicator `R`, that dropping cancelled flights removes upper-tail outcomes, and that tail thinning of the observed record raises `\hat{\alpha}` accordingly; the notation keeps the recording indicator distinct from rupture probability `R(\alpha)`.
  - `book-src/46-non-identical-asymmetry-heavy-tails.md:225`: checked that regime membership is decided per archive by comparing its confidence interval against the fixed cutoffs `1, 2, 4` rather than by interval overlap across archives, which removes the overlap case where membership is left undecided, without asserting a point estimate.
  - `book-src/46-non-identical-asymmetry-heavy-tails.md:248`: checked that the Apgar and checklist defence is stated as fixed integer sign codes summed against a clinical threshold with prospective outcome calibration on a stable population, and that empirical calibration is kept separate from any grant of ordinal scale invariance.
  - `book-src/46-non-identical-asymmetry-heavy-tails.md:260`: checked that Fréchet--Hoeffding endpoint bounds are restricted to expectations of supermodular or submodular functionals (including positive ratio powers), and that non-monotone functionals such as `\mathrm{VaR}\_p(X + Y)` are routed to functional-specific extremal coupling bounds such as Makarov bounds rather than to the comonotonic endpoint.
  - `python3 .github/checks/structure.py` -> exit `0` (`all structural gates pass`).
  - `python3 .agents/scripts/check_notation.py --markdown` -> exit `0`.
  - `python3 .agents/scripts/check_style_and_citations.py` -> exit `0`.
  - Ran `python3 .agents/scripts/check_symbolic_math.py` with `PYTHONPATH=/home/node/.pylibs`; exit `0` (`PASS`).
- **Adversarial Inspection:**
  - `book-src/46-non-identical-asymmetry-heavy-tails.md:171`: checked that no claim is made at `\alpha = 1/2` exactly, where the tail integral `\int t^{-2\alpha} dt` is not finite, and that the divergent expectations are not silently replaced by the finite kernel form.
  - `book-src/46-non-identical-asymmetry-heavy-tails.md:192`: checked that `k\_{\mathrm{eff}} > 2` is retained as the condition for finite Hill variance, which confines the approximate inverse-gamma law to the region where its variance exists.
  - `book-src/46-non-identical-asymmetry-heavy-tails.md:208`: checked that integrability `\alpha > 1` is stated as a premise of the overload comparison, which confines the inequality to the finite-mean regime.
  - `book-src/46-non-identical-asymmetry-heavy-tails.md:260`: checked that the Makarov redirection does not assert a closed form for `\mathrm{VaR}\_p` extremes and that the two-endpoint language is kept only for the functionals where it is valid.

## Reviewer Independence Disclosure

The review was executed by the coordinating agent under the owner's authorization of 2026-12-12. No independent human reviewer was available; the owner authorized use of his name as the Tier-1 signoff in development mode. This artifact records work by the agent only and credits no other reviewing party.
