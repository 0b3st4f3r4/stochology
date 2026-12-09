module

public import StochologyMathlib.StochasticEBH
public import StochologyMathlib.StochasticIUT
public import StochologyMathlib.StochasticTracking
public import StochologyMathlib.StochasticPinsker

/-!
# Stochastic, Information-Theoretic, and Decision-Theoretic Foundations

Umbrella module for Wave 4.1B stochastic formalizations in `StochologyMathlib.Stochastic`:

* `StochologyMathlib.StochasticEBH` — `e-BH` sample-path FDP bound (`ebh_fdp_le`) and
  expected `FDR ≤ α` under arbitrary dependence (`ebh_fdr_le`, Appendix A.1 item 3).
* `StochologyMathlib.StochasticIUT` — Intersection-Union Test Type-I error validity
  (`iut_validity`, `iut_iSup_validity`, `iut_validity_real`), confidence-rectangle
  minimum band (`conf_rect_min_band`), and negative bias of minimum estimators
  (`min_estimator_bias_nonpos`, `min_estimator_bias_eq_neg_excess`, Appendix A.6 item 25).
* `StochologyMathlib.StochasticTracking` — finite-sum and probability-measure Jensen gap
  `Δ_J ≥ 0` (`jensenGapFinset_nonneg`, `jensenGap_nonneg`, Appendix A.2 item 12),
  coordinate-minimum 1-Lipschitz continuity (`coordinateMin_one_lipschitz`), and the
  hybrid RFDE–CRDT delayed-state tracking bound (`rfde_crdt_tracking_bound`,
  `rfde_crdt_min_tracking_bound`, Appendix A.6 item 26a).
* `StochologyMathlib.StochasticPinsker` — Pinsker's inequality `2 * TV(p, q)^2 ≤ KL(p || q)`
  over finite discrete probability distributions (`finite_pinsker`, `pmf_pinsker`).

## Phase 2B Research-Grade Measure-Theory Backlog (Unformalized — Zero `sorry`)

The following Appendix A results require deeper continuous-time / stochastic-process /
functional-analytic infrastructure deferred to Phase 2B:

1. **Ville's Test Martingale Maximal Inequality (Appendix A.1 item 4, Ville 1939):**
   `ℙ_{H₀}(sup_{t ≥ 1} E_t ≥ 1 / α) ≤ α` for `E_t = ∏_{i=1}^t L_i` with `E_0 = 1`,
   `L_i ≥ 0`, and `𝔼_{H₀}[L_i | ℱ_{i-1}] ≤ 1` (requires optional stopping / maximal
   supermartingale inequality on nonnegative supermartingales over general filtrations).
2. **`CVaR_p` Coherence Across Continuous and Discrete Laws (Appendix A.2 item 12,
   Artzner et al. 1999; Acerbi & Tasche 2002):**
   Coherence (monotonicity, translation equivariance, positive homogeneity, subadditivity)
   of `CVaR_p(X) = (1 / (1 - p)) ∫_p^1 VaR_u(X) du` on `L¹` loss random variables
   via the Rockafellar–Uryasev variational representation.
3. **CRPS Integrability Threshold `𝒫_1` vs. Pareto `α ≤ 1` (Appendix A.2 item 12,
   Hersbach 2000; Gneiting & Raftery 2007):**
   Pointwise convergence of `∫ (F(t) - 1_{y ≤ t})^2 dt` for `α > 1/2`, asymptotic
   `CRPS(F, y) ~ y` and expected score divergence for `α ∈ (1/2, 1]`, and strict
   propriety + kernel identity `𝔼|X - y| - (1/2) 𝔼|X - X'|` on `𝒫_1` (`α > 1`).
4. **Kingman's `GI/G/1` Mean Waiting-Time Bound (Appendix A.2 item 15, Kingman 1961/1962):**
   `𝔼[W_q] ≤ ((c_a^2 / ρ^2 + c_s^2) / 2) * (ρ / (1 - ρ)) * τ_s` for stationary
   renewal queues with `ρ = λ τ_s ∈ (0, 1)` via Lindley recursion and Kingman's
   moment identity on `(W_n + S_n - A_{n+1})_+`.
5. **Wirtinger–RCC Delay–Jitter Lyapunov–Krasovskii Ceiling (Appendix A.2 item 15a,
   Seuret & Gouaisbaut 2013; Park, Ko, & Jeong 2011):**
   Global asymptotic / exponential stability under `τ̄ < H_Thm3(μ_+, μ_-, ρ_sec) / (η̄ Γ λ_max(L_G))`
   via Hilbert-space Wirtinger integral inequalities and Seuret–Gouaisbaut augmented
   Lyapunov–Krasovskii functionals on coupled delay graphs.
-/

@[expose] public section

namespace StochologyMathlib.Stochastic

end StochologyMathlib.Stochastic
