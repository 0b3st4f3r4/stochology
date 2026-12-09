module

public import StochologyMathlib.StochasticEBH
public import StochologyMathlib.StochasticIUT
public import StochologyMathlib.StochasticTracking
public import StochologyMathlib.StochasticPinsker
public import StochologyMathlib.StochasticVille
public import StochologyMathlib.StochasticCRPS
public import StochologyMathlib.StochasticCVaR
public import StochologyMathlib.StochasticKingman
public import StochologyMathlib.WirtingerRCC

/-!
# Stochastic, Information-Theoretic, and Decision-Theoretic Foundations

Umbrella module for stochastic, decision-theoretic, and delay-stability formalizations
in `StochologyMathlib.Stochastic`:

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
* `StochologyMathlib.StochasticVille` — Ville's maximal inequality for nonnegative
  supermartingales over finite and countable horizons (Appendix A.1 item 4).
* `StochologyMathlib.StochasticCRPS` — CRPS strict propriety on finite-support laws and
  Pareto tail integrability thresholds `α > 1/2` vs `α ≤ 1` (Appendix A.2 item 12).
* `StochologyMathlib.StochasticCVaR` — Rockafellar–Uryasev variational `CVaR_p` coherence
  (monotonicity, translation equivariance, positive homogeneity, subadditivity; Appendix A.2 item 12).
* `StochologyMathlib.StochasticKingman` — Lindley recursion identities and Kingman's
  `GI/G/1` stationary mean waiting-time bound (Appendix A.2 item 15).
* `StochologyMathlib.WirtingerRCC` — Seuret–Gouaisbaut refined Wirtinger inequality and
  coupled Wirtinger–RCC Lyapunov–Krasovskii delay–jitter ceiling (Appendix A.2 item 15a).
-/

@[expose] public section

namespace StochologyMathlib.Stochastic

end StochologyMathlib.Stochastic
