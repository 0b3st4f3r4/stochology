# The Curvature of the Flight Path

<figure class="stoch-figure stoch-logo-figure">
  <svg xmlns="http://www.w3.org/2000/svg" width="800" height="132" viewBox="0 0 800 132" fill="none" role="img" aria-label="Stochology BOOK VII · CH54 · The Curvature of the Flight Path">
  <defs>
    <linearGradient id="bk7-ch54-bar" x1="2" y1="78" x2="498" y2="78" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#b54008"/>
      <stop offset="52%" stop-color="#ffa14d"/>
      <stop offset="100%" stop-color="#b54008" stop-opacity="0.28"/>
    </linearGradient>
    <radialGradient id="bk7-ch54-glow" cx="50%" cy="50%" r="52%">
      <stop offset="0%" stop-color="#ffa14d" stop-opacity="0.42"/>
      <stop offset="55%" stop-color="#f9ebe2" stop-opacity="0.34"/>
      <stop offset="100%" stop-color="#b54008" stop-opacity="0"/>
    </radialGradient>
    <linearGradient id="bk7-ch54-fill" x1="22" y1="30" x2="106" y2="98" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#f9ebe2" stop-opacity="0.85"/>
      <stop offset="100%" stop-color="#ffa14d" stop-opacity="0.32"/>
    </linearGradient>
    <linearGradient id="bk7-ch54-curve" x1="22" y1="96" x2="106" y2="28" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#b54008"/>
      <stop offset="60%" stop-color="#ffa14d"/>
      <stop offset="100%" stop-color="#b54008"/>
    </linearGradient>
  </defs>
  <g>
    <circle cx="64" cy="66" r="50" fill="url(#bk7-ch54-glow)"/>
    <circle cx="64" cy="66" r="42" stroke="#b54008" stroke-width="1.2" stroke-dasharray="3 3" stroke-opacity="0.48"/>
    <path d="M 22 96 Q 66 86 106 28 L 106 58 Z" fill="url(#bk7-ch54-fill)"/>
    <line x1="22" y1="96" x2="106" y2="58" stroke="#b54008" stroke-width="1.8" stroke-dasharray="4 2.5" stroke-linecap="round"/>
    <path d="M 22 96 Q 66 86 106 28" stroke="url(#bk7-ch54-curve)" stroke-width="2.8" fill="none" stroke-linecap="round"/>
    <line x1="22" y1="96" x2="106" y2="96" stroke="#b54008" stroke-width="1.2" stroke-opacity="0.55"/>
    <circle cx="22" cy="96" r="5.2" fill="#f9ebe2" stroke="#b54008" stroke-width="2.2"/>
    <circle cx="22" cy="96" r="2.2" fill="#b54008"/>
    <circle cx="106" cy="28" r="5.2" fill="#f9ebe2" stroke="#b54008" stroke-width="2.2"/>
    <circle cx="106" cy="28" r="2.2" fill="#ffa14d"/>
    <circle cx="72" cy="68" r="6.2" fill="#f9ebe2" stroke="#b54008" stroke-width="2.2"/>
    <circle cx="72" cy="68" r="2.4" fill="#b54008"/>
  </g>
  <g transform="translate(148, 0)">
    <text x="2" y="27" fill="#b54008" font-family="ui-monospace, 'Cascadia Code', monospace" font-size="10.5" font-weight="700" letter-spacing="1.2">BOOK VII · TRAJECTORY</text>
    <text x="498" y="27" text-anchor="end" fill="#b54008" font-family="ui-monospace, 'Cascadia Code', monospace" font-size="10.5" font-weight="700" letter-spacing="1">CH54 · T4 · P2→P3</text>
    <text x="0" y="59" fill="var(--logo-ink, #0f172a)" font-family="system-ui, -apple-system, 'Segoe UI', Roboto, sans-serif" font-size="18.2" font-weight="800" letter-spacing="0.65">THE CURVATURE OF THE FLIGHT PATH</text>
    <line x1="2" y1="78" x2="392" y2="78" stroke="url(#bk7-ch54-bar)" stroke-width="1.8"/>
    <circle cx="408" cy="78" r="3.6" fill="#f9ebe2" stroke="#b54008" stroke-width="1.8"/>
    <circle cx="426" cy="78" r="2.2" fill="#ffa14d"/>
    <circle cx="442" cy="78" r="3.6" fill="#f9ebe2" stroke="#b54008" stroke-width="1.6"/>
    <circle cx="458" cy="78" r="6.1" stroke="#ffa14d" stroke-width="1.6" stroke-dasharray="2.2 1.6"/>
    <circle cx="458" cy="78" r="3.8" fill="#f9ebe2" stroke="#b54008" stroke-width="1.9"/>
    <circle cx="458" cy="78" r="1.6" fill="#b54008"/>
    <circle cx="476" cy="78" r="2.2" fill="#ffa14d"/>
    <circle cx="492" cy="78" r="2.4" fill="#b54008"/>
    <text x="2" y="104" fill="var(--logo-meta, #475569)" font-family="ui-monospace, 'Cascadia Code', monospace" font-size="10" font-weight="600" letter-spacing="0.46">BOUNDED CONVEXITY · ELICITABILITY · COHERENT CVAR · OLC INVARIANCE</text>
  </g>
  </svg>
</figure>

> Curvature governs both triumph and ruin. Strategic initiative bends payoffs upward behind capped downside and indirect leverage; fragile administration compresses skewed catastrophe into flat averages, uncalibrated scores, and warped rulers that rotate the weakest axis on paper without moving a single physical buffer.

Put two decisions on one coastal drafting table during a rainy autumn. On the left, a budget board boils three ward triage notes down to one ordinal mean, sizing a levee strictly to "average annual flood loss." Neither number tracks the upward bend of real harm. An overwhelmed ward loses patients steeply, and half a meter past the dike floods plants, clinics, and substations at once.

On the right, a coastal engineer declines pouring irreversible concrete into a permanent east culvert. She leases mobile pumps instead while upriver gauges watch another wave of rain (Dixit & Pindyck 1994). Downside stops at the lease fee, while upside stays open to scale, turn, or drop once crests arrive (Pauker & Kassirer 1980).

One geometric property unites both halves of that table: **curvature**. At `T4`, the fourth transit of one shot, the path crosses from **Archive**, $P\_2$, to **Institution**, $P\_3$, carrying `T1` through `T3` bounds including any $\mathrm{CVaR}\_{p,U} = +\infty$. Here the **Initiative Pole of Dual Axis 4** deploys **asymmetric optionality**, **bounded-loss convexity**, and **indirect leverage**. Its twin, **Guard Pole** `T4`, shields **Vital Margin**, $S\_{\mathrm{vital}}$, from **Collapse Proposition 2, *Impotent Lucidity Before Ruin***, blocking ordinal means, mean-only budgets, unelicitable rankings, incoherent tail cutoffs, and warped dashboard rulers.

---

## 1. The Penumbra, Ordinal Distortion, and the Non-Identical Remainder

Before tail equations run, formalizing at $P\_2 \to P\_3$ squeezes qualitative distress into crisp boxes. Theodor W. Adorno warned in *Negative Dialectics* that forcing unlike concrete cases under one neat label always leaves **the non-identical** behind (Adorno 1966). Gilles Deleuze framed a twin critique around pure difference, yet determinate negation stays vital because institutional failure is dated: a breached dike, a denied bed, or an erased livelihood (Deleuze 1968).

Nicholas Georgescu-Roegen separated crisp **arithmomorphic** concepts from **dialectical** concepts whose meaning blurs across a **penumbra** (Georgescu-Roegen 1971). Although he resisted turning dialectical blur into rigid geometry, this treatise adopts an explicit sensitivity band, $[c\_L, c\_U)$, as a modest working gauge. When a thick penumbra mass crowds a binary cliff, tiny `T3` noise flips people across eligibility with zero change in the physical world. Publishing that border mass exposes the cliff without granting backroom favors.

Worse distortions enter once offices stamp digits onto ranks and average them. S. S. Stevens classified scales by which recodings preserve legitimate claims, a framework later axiomatized by measurement theory (Stevens 1946; Krantz et al. 1971). Pain tiers, survey stars, and risk matrices sit on **ordinal scales**: digits preserve order, not equal step widths. Averaging ordinal grades across clinics reverses which ward looks worse off whenever distributions cross (Liddell & Kruschke 2018). Frederic M. Lord warned that "numbers do not remember where they came from" (Lord 1953). Counting raw tags can audit coding habits, and ordering patients inside one queue survives every monotone swap. Averaging rank codes *across* groups as if each step carried equal severity fails.

How should `T4` compare two ordinal queues without faking equal intervals? Replace raw means with quantiles or the Mann–Whitney probability, the chance that a draw from queue $A$ outranks one from queue $B$ while counting ties as half a win. That readout stays untouched by any shared strictly rising recode, yet one warning applies: it is **non-transitive**. Queue $A$ can beat $B$, $B$ beat $C$, and $C$ beat $A$, blocking one universal ladder, as the Formal Note demonstrates.

Why, then, does Virginia Apgar's newborn screen work by summing five 0-1-2 signs (Apgar 1953)? Because Apgar tied locked integer codes to **prospective calibration against hard survival outcomes**, backing a rapid triage cutoff without claiming equal intervals across nurseries. Even that warrant expires once background physiology or gaming shifts (Canguilhem 1943/1966).

---

## 2. Two Faces of Convexity: Asymmetric Optionality Versus Unbounded Ruin

Johan Jensen compressed curvature into one line: for convex $\phi$ and integrable $X$ with finite expected penalty, $\Delta\_J(\phi, X) = \mathbb{E}[\phi(X)] - \phi(\mathbb{E}[X]) \ge 0$ (Jensen 1906). That single sign splits strategic **initiative** from systemic **fragility** along Dual Axis 4.

### Bounded-Loss Convexity and Indirect Leverage (The Initiative Pole)

The **Initiative Pole** bends curvature *toward survival* ([Strategic Ambiguity, Optionality, and Reversible Probes](28-strategic-ambiguity-optionality-and-reversible-probes.md), [The Indirect Approach, Leverage, and Structural Choke Points](25-the-indirect-approach-leverage-and-structural-choke-points.md)):

- **Diagnostic bands:** Pauker and Kassirer isolate a contested middle band suited to cheap **reversible probes**, between low refusal floors and high action ceilings (Pauker & Kassirer 1975, 1980).

- **Option to wait:** Building on Black and Scholes 1973, Dixit and Pindyck prove sunk outlays destroy the option to wait, lifting exercise triggers via volatility (Dixit & Pindyck 1994). Strategic ambiguity likewise shields bargaining maneuver from early capture (Schelling 1960).

- **Indirect leverage:** Liddell Hart paired the *line of least expectation* with *least resistance* (Liddell Hart 1967 [1954]). Sunzi paired pinning force, *zhèng*, with surprise motion, *qí*, echoing Boyd's focus on disrupting rigid rivals (Griffith 1963; Boyd 2018 [1976, 1986]).

- **Fractional sizing:** With finite variance and open headroom, Kelly derived log-optimal leverage (Kelly 1956). Around the optimum, parameter error from an unbiased drift estimate imposes a locally symmetric quadratic expected log-growth penalty, separate from the asymmetric drawdown and absorbing-barrier ruin risk incurred by overshooting above the Kelly fraction. Baker and McHale therefore apply signal-to-noise shrinkage (Baker & McHale 2013).

### Unbounded Convex Harm and Heavy-Tailed Fragility (The Guard Pole)

Now flip Jensen's exact inequality onto the **Guard Pole**. Swap a capped option ticket for a low dike, an over-leveraged grid, or a full ward facing demand $S\_t$ on capacity $C\_t$. Under overload loss $\phi(s) = (s - C\_t)\_+$ or accelerating quadratic harm $(s - C\_t)\_+^2$, even average demand sitting cleanly at capacity, $\mathbb{E}[S\_t] = C\_t$, breeds positive expected shortage once demand swings above $C\_t$. Logging only delivered rations, $S\_t \wedge C\_t$, clips the shortfall kink off before `T4` ever sees it.

Unlike sampling noise, Jensen gaps refuse to shrink with sample size under **regularly varying tails**, decaying as $L(x) x^{-\alpha}$ with exponent $\alpha > 0$ and slowly varying $L(x)$. Bruce M. Hill's estimator probes upper order statistics across four regimes (Hill 1975). For **$\alpha < 1$**, mean, expectiles, and finite $\mathrm{CVaR}\_p$ diverge. For **$1 < \alpha < 2$**, mean and $\mathrm{CVaR}\_p$ stay finite while variance breaks bell intervals and Kelly sizing. For **$2 < \alpha < 4$**, mean, $\mathrm{CVaR}\_p$, variance, and the CLT hold while fourth moments diverge; for **$\alpha > 4$**, fourth moments exist under second-order bias (Hall 1982).

The boundary exponents separate sharply. Under a **pure Pareto** tail where $L(x)$ is constant, every boundary moment at $\alpha = 1, 2, 4$ diverges too. Under general slowly varying $L(x)$, each exact boundary depends on whether $L(x)/x$ is integrable in the upper tail.

Extreme-value theory models threshold exceedances with a Generalized Pareto Distribution, shape $\xi = 1/\alpha$, via the **Pickands–Balkema–de Haan theorem** (Balkema & de Haan 1974; Pickands 1975). Positive $\xi > 0$ flags unbounded heavy tails, $\xi \to 0$ exponential decay, and $\xi < 0$ bounded ceilings where Hill fails.

Test that on real fire loss. Alexander McNeil studied 2,492 Danish fire claims from 1980 to 1990 in 1985 values, focusing on the 2,156 claims exceeding 1 million DKK (McNeil 1997). Table I fits at $u \in \lbrace 3, 4, 5, 10, 20 \rbrace$ million DKK returned $\hat{\xi} = 0.67, 0.72, 0.63, 0.50, 0.68$, and all retained claims gave $\hat{\xi} = 0.60$ with $\mathrm{SE} = 0.04$.

At $u = 10$ million DKK, Table I lists $\hat{\xi} = 0.50$ with $\mathrm{SE} = 0.14$, while Figures 6 and 7 print 0.497. Dropping the 263 million DKK peak lowers the fit to $\hat{\xi} = 0.39$ with $\mathrm{SE} = 0.13$, while adding a hypothetical 350 million DKK claim lifts it to $\hat{\xi} = 0.60$ (McNeil 1997). Fits hug $\xi = 0.50$, or $\alpha = 2$, without proving infinite variance from point fits alone (Embrechts, Klüppelberg, & Mikosch 1997; Hall 1982).

Here the **Arrow Test** catches convexity's sharpest abuse. Limited liability bends unobservable-effort deals into free call options (Innes 1990). Taleb names the ethical counterpart **skin in the game**: genuine bounded-loss initiative keeps downside capped internally instead of exporting ruin (Taleb 2018). Replacing physical loss $X$ with payer cap $X \wedge K$ destroys regular variation, fakes private convexity, and dumps unpaid excess $(X - K)\_+$ into $\Theta\_{\mathrm{basin}}$. Remember George Box's enduring warning: simplified models stay useful only while their failure modes stay visible (Box 1976, 1979).

---

## 3. Elicitability, Expectiles, and Coherent Expected Shortfall

Ban ordinal means and flag heavy tails. Still, how does `T4` grade risk summaries honestly? For full distributions, the negatively oriented **Continuous Ranked Probability Score**, `CRPS`, integrates binary Brier scores across thresholds $t \in \mathbb{R}$ (Hersbach 2000). Negating the reward sign of Gneiting & Raftery 2007, it stays strictly proper for $\alpha > 1$ without finite variance, paired with **CORP** calibration checks (Dimitriadis, Gneiting, & Jordan 2021).

Building on risk coherence and elicitability from [Chapter 40](40-macro-finance-actuarial-ruin-and-systemic-contagion.md), three scoring results fix `T4` (Artzner et al. 1999; Acerbi & Tasche 2002; Gneiting 2011):

1. **Expectiles:** No non-expectation spectral measure, including $\mathrm{CVaR}\_p$, is elicitable alone on rich classes. Under mild terms, **expectiles** $e\_\beta$ for $\beta \ge 1/2$ are the sole coherent, law-invariant, elicitable risk measures (Ziegel 2016). Finite first moment holds for $\alpha > 1$ and finite squared loss for $\alpha > 2$; exact boundaries $\alpha = 1, 2$ hinge on $L(x)/x$ integrability, diverging under pure Pareto tails (Newey & Powell 1987).

2. **Joint $(\mathrm{VaR}\_p, \mathrm{CVaR}\_p)$ elicitability:** Standalone $\mathrm{CVaR}\_p$ fails convex level sets, jumping from $6$ to $7.2$ when mixing two laws at $\mathrm{CVaR}\_{0.50} = 6$ in the Formal Note. Yet the **pair** $(\mathrm{VaR}\_p, \mathrm{CVaR}\_p)$ is jointly elicitable for $\alpha > 1$ with a unique $p$-quantile (Fissler & Ziegel 2016).

3. **Intervals and validation:** Equal-tailed and modal intervals are elicitable, whereas **shortest** intervals are not (Brehmer & Gneiting 2021). Non-elicitability limits comparative **model selection**, never **backtesting** one fixed model (Acerbi & Székely 2014).

Rockafellar and Uryasev's variational identity explains both facts cleanly: Expected Shortfall equals the lowest possible sum of a threshold plus the rescaled average excess loss above it (Rockafellar & Uryasev 2002). Hinge subadditivity secures coherence without finite variance, while taking an infimum over affine functionals of $F$ makes $\mathrm{CVaR}\_p$ concave across mixtures.

---

## 4. Ordinal Level Comparability and the Bottleneck Rotation

During live shifts, `T4` logs only its native vital-tail margin. Retrospective review normalizes the three margins inside $\mathcal{D}\_{\mathrm{diag}} = (M\_{\mathrm{Leontief}}, \Theta\_{\mathrm{basin}})$, keeping dashboards off live wheels under **Reflexive Brake 4** ([Reflexive Brakes and the Five Canonical Falsifiers](38-reflexive-brakes-and-the-five-canonical-falsifiers.md)). Meanwhile, chronic hoarding faces an *ex-post* upper ceiling audit at or above the survival floor $R\_{\mathrm{floor}}$ under Brake 2. For pure Pareto tails, $1 < \alpha \le 2$ leaves variance infinite while $\mathrm{CVaR}\_p$ stays finite, and $\alpha \le 1$ destroys finite $\mathrm{CVaR}\_p$ *without* disabling $R\_{\mathrm{floor}}$. Under general slowly varying $L(x)$, the boundary exponents $\alpha = 1, 2$ depend on whether $L(x)/x$ is integrable, whereas $\alpha > 2$ always admits finite $\mathrm{CVaR}\_p$ and variance.

Now ask the blunt governance question. **When an executive slide crowns one axis "the weakest link," is that a fact about reality, or did someone bend the chart?**

Weighted sums such as Saaty's Analytic Hierarchy Process trade shortfalls across non-substitutable safeguards and smash hard floors (Saaty 1980). **The minimum is not a weighted sum.** Yet even the bare minimum hides a chart trap whenever analysts rescale axes independently.

Consider smooth rising maps $\psi(S) = (\psi\_1(S\_1), \psi\_2(S\_2), \psi\_3(S\_3))$ mapping $[0, 1]$ onto $[0, 1]$ while fixing $1$ and keeping $\psi\_a(0) \ge 0$. Checking one viability box survives separate stretches cleanly. **Cross-axis bottleneck ranking does not.**

Apply **Observation 2**, computed in the Formal Note:

- **Common-map stability:** Under *one shared* rising ruler across all three axes, the lowest axis stays frozen regardless of curve shape.

- **Asymmetric bottleneck rotation:** Under *distinct* curves, concave on epistemic, flat on vital, convex on political, you can rotate **every single axis** into the apparent minimum without moving one sandbag, nurse, or rule! Zero physical safety changed; only the ink bent.

Naming a single weakest link therefore requires **Ordinal Level Comparability (`OLC`)**: invariance under one common rising map fixing both endpoints (Arrow 1950; Sen 1970). Unequal per-axis bends stay strictly barred without requiring equal cardinal units, paralleling invariance checks across varied environments (d'Aspremont & Gevers 1977; Roberts 1980; Peters, Bühlmann, & Meinshausen 2016).

Watch one statistical caution beside coordinate invariance: **concave plug-in downward bias**. Because `min` is concave, taking the lowest of three noisy margins bends downward on average. Rather than fabricating one scapegoat from noise, `T4` prints the **tied bottleneck set** $\hat{\mathcal{B}}(\delta\_{\mathrm{FWER}})$ inside a declared simultaneous `FWER` or Tukey-HSD band $\delta\_{\mathrm{FWER}} \ge 0$. Note that nonlinear `OLC` maps do *not* preserve additive $\delta\_{\mathrm{FWER}}$ bands! When `OLC` fails across native units, reject bare unit-cube checkboxes and print **all three native values right beside each axis's native failure threshold** ([Three Planes, Seven Axes, and the Non-Substitutable Minimum](06-three-planes-seven-axes-and-the-non-substitutable-minimum.md)).

---

## 5. Domain Boundaries, Ex-Post Discipline, and the Non-Compensatory Floor

Both initiative and Guard Pole `T4` break cleanly outside six explicit edges:

1. **Infinite-mean heavy tails ($\alpha < 1$, or $\alpha = 1$ with non-integrable $L(x)/x$, including pure Pareto $\alpha \le 1$):** Linear expected utility and unbounded utilities lacking the required integrability (bounded utilities remain integrable), finite Jensen gaps, expectiles, `CRPS` propriety, and finite $\mathrm{CVaR}\_p$ break down; revert to physical floors $R\_{\mathrm{floor}}$, redundancy, and exposure caps.

2. **Flat CDF plateaus:** Joint elicitability of $(\mathrm{VaR}\_p, \mathrm{CVaR}\_p)$ requires a unique $p$-quantile and finite mean; step plateaus demand explicit endpoint checks (Fissler & Ziegel 2016).

3. **Contract caps and shell splits:** Payout caps $X \wedge K$ fake bounded convexity while pushing $(X - K)\_+$ onto bystanders in $\Theta\_{\mathrm{basin}}$ (Innes 1990; Taleb 2018).

4. **Dependence beyond two margins:** Fréchet–Hoeffding comonotonic and countermonotonic bounds bracket bivariate *supermodular or submodular* terms like $(X/Y)^q$, *not* arbitrary sums for $d \ge 3$ where no general countermonotonic copula exists.

5. **Missing `OLC` across native scales:** Without one common rising map fixing both endpoints, the lowest-ranked axis spins arbitrarily under chart curvature; display native values beside native failure thresholds.

6. **Nonlinear distortion of additive bands:** Even when `OLC` locks the lowest axis, a nonlinear shared map warps additive `FWER` intervals; transform the band right beside the scale.

Throughout every edge, `T4` outputs and $\mathcal{D}\_{\mathrm{diag}}$ stay strictly **diagnostic descriptions**, never automated switches or bonus targets. Bounded-loss optionality earns room only while keeping ruin inside the fence. Where hidden curvature turns averages into ruin traps, no slick chart saves the vessel: **the minimum is not a weighted sum**.

> **Maxim:** Bend your own stakes so small reversible probes capture upside while capping loss, and never trust an average where harm bends upward. Unless every axis sits on one common ruler, naming the "weakest link" measures the curve of your chart rather than the strength of your shield.

---

## Formal Note

This note presents complete, self-contained derivations and synthetic verification witnesses supporting Sections 1 through 5, harmonized with [Appendix A](appendix-a-mathematics.md), [Appendix B](appendix-b-architecture-verification.md), and [Appendix E](appendix-e-lexicon.md). Keep these symbol separations strict: tail exponent $\alpha > 0$ stays separate from test significance level $\alpha\_{\mathrm{test}}$; quantile level $p \in (0, 1)$ stays separate from harm power $q\_{\mathrm{mom}} \ge 1$; payout cap $K$ stays separate from Hill order count $k$; demand load $S\_t$ stays separate from Triad axes $S\_a \in [0, 1]$; and simultaneous band $\delta\_{\mathrm{FWER}}$ stays separate from status discount $\delta\_{\mathrm{status}}$. Every numeric illustration below is explicitly a **synthetic analytical illustration**, never empirical evidence.

### 1. Gneiting Convex Level Sets, Standalone $\mathrm{CVaR}\_p$ Obstruction, Expectiles, and Fissler–Ziegel Joint Elicitability

Let $\mathcal{F}$ be a convex class of probability laws on $\mathbb{R}$, and let $T : \mathcal{F} \to 2^{\mathbb{R}}$ be a (possibly set-valued) functional. $T$ is **elicitable** on $\mathcal{F}$ if there exists a scoring function $\ell : \mathbb{R} \times \mathbb{R} \to \mathbb{R}$ such that for every $F \in \mathcal{F}$, $\mathbb{E}\_{Y \sim F}[|\ell(x, Y)|] < \infty$ (or $\in (-\infty, +\infty]$) and:

$$T(F) = \arg\min\_{x \in \mathbb{R}} \mathbb{E}\_{Y \sim F}\bigl[\ell(x, Y)\bigr].$$

*Proposition (Convex level sets; Gneiting 2011).* If $T$ is elicitable on $\mathcal{F}$, then for any $F\_0, F\_1 \in \mathcal{F}$, any $t \in T(F\_0) \cap T(F\_1)$, and any mixture weight $\gamma \in (0, 1)$ with $F\_\gamma := (1 - \gamma) F\_0 + \gamma F\_1 \in \mathcal{F}$, we have $t \in T(F\_\gamma)$.

*Proof.* For every $x \in \mathbb{R}$, linearity of expectation gives:

$$\mathbb{E}\_{F\_\gamma}[\ell(t, Y)] = (1 - \gamma)\mathbb{E}\_{F\_0}[\ell(t, Y)] + \gamma\mathbb{E}\_{F\_1}[\ell(t, Y)] \le (1 - \gamma)\mathbb{E}\_{F\_0}[\ell(x, Y)] + \gamma\mathbb{E}\_{F\_1}[\ell(x, Y)] = \mathbb{E}\_{F\_\gamma}[\ell(x, Y)],$$

so $t$ minimizes $\mathbb{E}\_{F\_\gamma}[\ell(\cdot, Y)]$ and hence $t \in T(F\_\gamma)$. $\square$

*Synthetic counterexample for standalone $\mathrm{CVaR}\_{0.50}$.* Let $p = 0.50$, $F\_0 = 0.7\\,\delta\_0 + 0.3\\,\delta\_{10}$, and $F\_1 = \delta\_6$. Under $F\_0$, $\mathrm{VaR}\_{0.50}(F\_0) = 0$ and $\mathrm{CVaR}\_{0.50}(F\_0) = (0.2 \cdot 0 + 0.3 \cdot 10)/0.5 = 6$. Under $F\_1$, $\mathrm{VaR}\_{0.50}(F\_1) = 6$ and $\mathrm{CVaR}\_{0.50}(F\_1) = 6$. Forming $F\_{1/2} = 0.35\\,\delta\_0 + 0.50\\,\delta\_6 + 0.15\\,\delta\_{10}$ gives $\mathrm{VaR}\_{0.50}(F\_{1/2}) = 6$ and upper-$0.50$ tail comprising mass $0.35$ at $6$ and $0.15$ at $10$:

$$\mathrm{CVaR}\_{0.50}(F\_{1/2}) = \frac{0.35 \cdot 6 + 0.15 \cdot 10}{0.50} = \frac{2.1 + 1.5}{0.50} = 7.2 \ne 6.$$

Thus $\mathrm{CVaR}\_{0.50}$ violates convex level sets and is **not elicitable** alone on classes containing discrete mixtures (more generally, Ziegel 2016 proves no non-expectation law-invariant spectral risk measure is elicitable on rich classes).

*Expectiles (Newey & Powell 1987; Ziegel 2016).* For $\beta \in (0, 1)$ (loss convention $\beta \ge 1/2$ for risk aversion) and $\mathbb{E}[|X|] < \infty$ ($\alpha > 1$), the $\beta$-expectile $e\_\beta(X)$ uniquely solves:

$$\beta\\,\mathbb{E}\bigl[(X - e\_\beta)\_+\bigr] = (1 - \beta)\\,\mathbb{E}\bigl[(e\_\beta - X)\_+\bigr],$$

recovering $\mathbb{E}[X]$ at $\beta = 1/2$. Its strictly consistent asymmetric squared-error loss $\ell\_\beta(x, y) = |\beta - \mathbf{1}\lbrace y \le x \rbrace|(x - y)^2$ has finite expectation iff $\mathbb{E}[X^2] < \infty$ (guaranteed for $\alpha > 2$; at boundary $\alpha = 2$ depending on the integrability of $L(x)/x$, diverging under pure Pareto tails). Under mild regularity, expectiles with $\beta \ge 1/2$ are the unique law-invariant, coherent, elicitable risk measures (Ziegel 2016).

*Joint $(\mathrm{VaR}\_p, \mathrm{CVaR}\_p)$ elicitability (Fissler & Ziegel 2016).* Fix $p \in (0, 1)$ and consider laws $F$ with finite first moment ($\alpha > 1$) and a **unique** $p$-quantile $v^\ast = \mathrm{VaR}\_p(F)$, with $e^\ast = \mathrm{CVaR}\_p(F)$. Write the Rockafellar–Uryasev functional $\mathrm{RU}\_F(v) := v + \frac{1}{1 - p}\mathbb{E}\_F[(Y - v)\_+]$. Let $G\_1$ be non-decreasing with $\mathbb{E}\_F[|G\_1(Y)|] < \infty$, and let $G\_2 : \mathbb{R} \to (-\infty, 0)$ be strictly increasing and differentiable with antiderivative $\mathcal{G}\_2$ satisfying $\mathcal{G}\_2' = G\_2$ (so $\mathcal{G}\_2$ is strictly decreasing and strictly convex; a concrete admissible choice requiring only $\mathbb{E}\_F[|Y|] < \infty$ is $G\_1(z) = z$, $G\_2(z) = -e^{-z}$, $\mathcal{G}\_2(z) = e^{-z}$). Consider the canonical negatively oriented joint score:

$$S\_{\mathrm{FZ}}(v, e; y) = \bigl(\mathbf{1}\lbrace y \le v \rbrace - p\bigr)\bigl(G\_1(v) - G\_1(y)\bigr) + G\_2(e)\\!\left(e - v - \frac{(y - v)\_+}{1 - p}\right) - \mathcal{G}\_2(e).$$

Taking expectation under $F$ separates the second block cleanly via the Bregman divergence $D\_{\mathcal{G}\_2}(r, e) := \mathcal{G}\_2(r) - \mathcal{G}\_2(e) - G\_2(e)(r - e) \ge 0$ of strictly convex $\mathcal{G}\_2$:

$$\mathbb{E}\_F\\!\left[G\_2(e)\\!\left(e - v - \frac{(Y - v)\_+}{1 - p}\right) - \mathcal{G}\_2(e)\right] = -\mathcal{G}\_2\bigl(\mathrm{RU}\_F(v)\bigr) + D\_{\mathcal{G}\_2}\bigl(\mathrm{RU}\_F(v),\\, e\bigr).$$

Because $\mathcal{G}\_2$ is strictly convex, $D\_{\mathcal{G}\_2}(\mathrm{RU}\_F(v), e) \ge 0$ with equality **if and only if** $e = \mathrm{RU}\_F(v)$. Because $-\mathcal{G}\_2$ is strictly increasing (since $-G\_2 > 0$) and $\mathrm{RU}\_F(v)$ attains its unique global minimum at $v = v^\ast$ (when $v^\ast$ is unique, with minimum value $e^\ast = \mathrm{CVaR}\_p(F)$), we obtain $-\mathcal{G}\_2(\mathrm{RU}\_F(v)) \ge -\mathcal{G}\_2(e^\ast)$ with equality **if and only if** $v = v^\ast$. Since the first block $\mathbb{E}\_F[(\mathbf{1}\lbrace Y \le v \rbrace - p)(G\_1(v) - G\_1(Y))]$ is likewise minimized at $v = v^\ast$ for any non-decreasing $G\_1$, $(v^\ast, e^\ast)$ is the **unique global minimizer** of $\mathbb{E}\_F[S\_{\mathrm{FZ}}(v, e; Y)]$. (Notice how sharing a unique $p$-quantile $\zeta$ preserves $F\_\gamma(\zeta - \varepsilon) < p \le F\_\gamma(\zeta)$ for every $\varepsilon > 0$ across mixtures, restoring convex level sets for the pair while $\alpha > 1$ suffices without finite variance!)

### 2. Coherent Expected Shortfall and the Rockafellar–Uryasev Variational Identity

Under the loss convention for any finite-mean random variable $X$ ($\mathbb{E}[|X|] < \infty$, $\alpha > 1$) and $p \in (0, 1)$, Rockafellar and Uryasev (2002) establish:

$$\mathrm{CVaR}\_p(X) = \inf\_{\zeta \in \mathbb{R}} \Phi\_p(X, \zeta), \qquad \Phi\_p(X, \zeta) := \zeta + \frac{1}{1 - p}\\,\mathbb{E}\bigl[(X - \zeta)\_+\bigr],$$

with the infimum attained at $\zeta = \mathrm{VaR}\_p(X) := \inf\lbrace x \in \mathbb{R} : F\_X(x) \ge p \rbrace$. (The right and left directional derivatives of $\Phi\_p(X, \zeta)$ equal $\frac{1}{1 - p}(F\_X(\zeta) - p)$ and $\frac{1}{1 - p}(F\_X(\zeta^-) - p)$ respectively, switching sign from $\le 0$ to $\ge 0$ precisely at the $p$-quantile set.)

From this single variational identity, all four coherence axioms of Artzner et al. (1999) follow directly (in loss sign convention; Acerbi & Tasche 2002):

1. **Monotonicity:** If $X \le Y$ almost surely, $(X - \zeta)\_+ \le (Y - \zeta)\_+$ pointwise, so $\Phi\_p(X, \zeta) \le \Phi\_p(Y, \zeta)$ for all $\zeta$ and hence $\mathrm{CVaR}\_p(X) \le \mathrm{CVaR}\_p(Y)$.
2. **Translation invariance:** For any constant $c \in \mathbb{R}$, setting $\tilde{\zeta} = \zeta + c$ gives $\Phi\_p(X + c, \tilde{\zeta}) = \zeta + c + \frac{1}{1 - p}\mathbb{E}[(X - \zeta)\_+] = \Phi\_p(X, \zeta) + c$, so $\mathrm{CVaR}\_p(X + c) = \mathrm{CVaR}\_p(X) + c$.
3. **Positive homogeneity:** For $\lambda > 0$, substituting $\tilde{\zeta} = \lambda \zeta$ yields $\Phi\_p(\lambda X, \lambda \zeta) = \lambda \Phi\_p(X, \zeta)$, so $\mathrm{CVaR}\_p(\lambda X) = \lambda \mathrm{CVaR}\_p(X)$ (and $\mathrm{CVaR}\_p(0) = 0$).
4. **Subadditivity:** For any finite-mean losses $X, Y$ and any thresholds $\zeta\_X, \zeta\_Y \in \mathbb{R}$, the pointwise hinge inequality $\bigl(a + b\bigr)\_+ \le a\_+ + b\_+$ applied to $a = X - \zeta\_X$ and $b = Y - \zeta\_Y$ yields:
   $$\bigl(X + Y - (\zeta\_X + \zeta\_Y)\bigr)\_+ \le (X - \zeta\_X)\_+ + (Y - \zeta\_Y)\_+.$$
   Taking expectations, dividing by $1 - p > 0$, and adding $\zeta\_X + \zeta\_Y$ gives:
   $$\mathrm{CVaR}\_p(X + Y) \le \Phi\_p(X + Y, \zeta\_X + \zeta\_Y) \le \Phi\_p(X, \zeta\_X) + \Phi\_p(Y, \zeta\_Y).$$
   Taking infima independently over $\zeta\_X, \zeta\_Y \in \mathbb{R}$ yields $\mathrm{CVaR}\_p(X + Y) \le \mathrm{CVaR}\_p(X) + \mathrm{CVaR}\_p(Y)$ without requiring finite variance!

*Mixture concavity:* For any mixture $F\_\gamma = (1 - \gamma) F\_0 + \gamma F\_1$ ($\gamma \in (0, 1)$), $\Phi\_p(F\_\gamma, \zeta) = (1 - \gamma)\Phi\_p(F\_0, \zeta) + \gamma\Phi\_p(F\_1, \zeta)$ is affine in $F$. Taking the pointwise infimum over $\zeta$ yields a **concave** functional of $F$:

$$\mathrm{CVaR}\_p(F\_\gamma) = \inf\_\zeta \bigl[(1 - \gamma)\Phi\_p(F\_0, \zeta) + \gamma\Phi\_p(F\_1, \zeta)\bigr] \ge (1 - \gamma)\mathrm{CVaR}\_p(F\_0) + \gamma\\,\mathrm{CVaR}\_p(F\_1),$$

with strict inequality whenever the optimal $p$-quantile sets of $F\_0$ and $F\_1$ are disjoint (as in the $7.2 > 6$ witness above).

### 3. Ordinal Level Comparability (`OLC`), Observation 2, and Bottleneck Rotation

Let $S = (S\_1, S\_2, S\_3) \in [0, 1]^3$ denote the ex-post normalized Nuclear Triad margins inside $\mathcal{D}\_{\mathrm{diag}}$ (distinct from raw demand $S\_t$). Let coordinate-wise recoding $\psi(S) := (\psi\_1(S\_1), \psi\_2(S\_2), \psi\_3(S\_3))$ apply smooth maps $\psi\_a \in C^1([0, 1], [0, 1])$ with $\psi\_a' > 0$, $\psi\_a(0) \ge 0$, and $\psi\_a(1) = 1$, having strictly positive Jacobian determinant $\det J\_\psi(S) = \prod\_{a=1}^3 \psi\_a'(S\_a) > 0$.

- *Box-membership invariance:* For any threshold vector $\tau = (\tau\_1, \tau\_2, \tau\_3)$, $S\_a \ge \tau\_a \iff \psi\_a(S\_a) \ge \psi\_a(\tau\_a)$ holds independently per axis under *arbitrary* distinct strictly increasing $\psi\_a$.
- *Observation 2 (Common-map stability vs. asymmetric rotation):* Under one common strictly increasing homeomorphism $\psi\_0 \in \mathrm{Homeo}^+([0, 1], \lbrace 0, 1 \rbrace)$ acting diagonally via $\Delta(\mathrm{Homeo}^+([0, 1], \lbrace 0, 1 \rbrace))$, for all $a, b \in \lbrace 1, 2, 3 \rbrace$:
  $$\psi\_0(S\_a) \le \psi\_0(S\_b) \iff S\_a \le S\_b, \qquad \text{so} \quad \arg\min\_a \psi\_0(S\_a) = \arg\min\_a S\_a.$$
  *(By contrast, product level sets $S\_1 S\_2 S\_3 = c$ fail invariance even under common nonlinear $\psi\_0$.)* Under *distinct* $\psi\_a$, cross-axis $\arg\min$ breaks completely.

*Synthetic analytical illustration (not empirical data):* Set $S = (0.30, 0.45, 0.60)$, concave $\psi\_1(x) = (1 - e^{-4x})/(1 - e^{-4})$, identity $\psi\_2(x) = x$, and convex $\psi\_3(x) = (e^{2x} - 1)/(e^2 - 1)$ on $[0, 1]$ (all strictly increasing, fixing $0$ and $1$):

1. Unscaled: $(0.30, 0.45, 0.60) \implies \arg\min = 1$ (*epistemic margin*).
2. Apply $\psi\_1$ to axis 1 only: $\psi\_1(0.30) = (1 - e^{-1.2})/(1 - e^{-4}) \approx 0.711844$, yielding $(0.711844, 0.45, 0.60) \implies \arg\min = 2$ (*vital margin*).
3. Also apply $\psi\_3$ to axis 3: $\psi\_3(0.60) = (e^{1.2} - 1)/(e^2 - 1) \approx 0.363139$, yielding $(0.711844, 0.45, 0.363139) \implies \arg\min = 3$ (*political margin*).

Without moving any physical reserve, all three axes rotate through $\arg\min$.

*Finite-sample concave plug-in bias and tied bottleneck set:* For unbiased noisy estimates $\hat{S}\_a$ with $\mathbb{E}[\hat{S}\_a] = S\_a$, concavity of $\min$ implies via Jensen's inequality $b\_{\min}(\hat{\theta}) := \mathbb{E}[\min\_a \hat{S}\_a] - \min\_a S\_a \le 0$. Under a declared simultaneous `FWER` or Tukey-HSD band $\delta\_{\mathrm{FWER}} \ge 0$ across active evaluated axes $\mathcal{A}\_{\mathrm{eval}}$, audits report the **tied bottleneck set**:

$$\hat{\mathcal{B}}(\delta\_{\mathrm{FWER}}) = \bigl\lbrace a \in \mathcal{A}\_{\mathrm{eval}} : \hat{S}\_a \le \hat{M}\_{\mathrm{Leontief}} + \delta\_{\mathrm{FWER}} \bigr\rbrace,$$

noting explicitly that additive margins $\hat{S}\_a - \hat{M}\_{\mathrm{Leontief}} \le \delta\_{\mathrm{FWER}}$ are **not preserved** under nonlinear shared maps $\psi\_0 \in \Delta(\mathrm{Homeo}^+([0, 1], \lbrace 0, 1 \rbrace))$. Without `OLC`, omit bare unit-cube rankings and report all three native-unit values alongside each axis's native failure threshold (guarding against zero-threshold division).

### 4. Bounded-Loss Convexity, Ordinal Flip Witnesses, and Truncated-Liability Spillover

*Convexity contrast (Jensen 1906).* Consider a bounded-loss reversible probe yielding net payoff $g(X) = -C\_{\mathrm{probe}} + \eta\_{\mathrm{up}}(X - K\_{\mathrm{opt}})\_+$ ($C\_{\mathrm{probe}} > 0$, $\eta\_{\mathrm{up}} > 0$, strike $K\_{\mathrm{opt}}$) versus an unbuffered physical exposure suffering convex harm $\phi(S\_t) = (S\_t - C\_t)\_+^q$ ($q \ge 1$). Both $g$ and $\phi$ are convex, so for any integrable mean-preserving spread:

$$\mathbb{E}[g(X)] \ge g(\mathbb{E}[X]), \qquad \mathbb{E}[\phi(S\_t)] \ge \phi(\mathbb{E}[S\_t]).$$

For the reversible probe with fixed $C\_{\mathrm{probe}}$, a mean-preserving spread weakly increases expected upside, with strict gain only when positive mass crosses the strike $K\_{\mathrm{opt}}$ (putting the kink inside the spread's support), while max loss stops at $-C\_{\mathrm{probe}}$ (provided survival floor holds). For unbuffered exposure with demand $S\_t \in \lbrace C\_t - \delta\_S, C\_t + \delta\_S \rbrace$ equally likely ($\delta\_S > 0$, mean $C\_t$), harm evaluated at the mean reads $\phi(C\_t) = 0$, whereas true expected harm equals $\Delta\_J = \delta\_S/2$ ($q = 1$) or $\delta\_S^2/2$ ($q = 2$). Under a contractual liability cap $K$, the identity $X = (X \wedge K) + (X - K)\_+$ splits total harm cleanly: payer liability truncates at $X \wedge K$ (creating illusory private convexity; Innes 1990), while unpaid excess $(X - K)\_+$ spills directly onto external reception perimeters ($\Theta\_{\mathrm{basin}}$).

*Ordinal flip and non-transitivity witnesses (synthetic analytical illustrations; Stevens 1946).* Define the Mann–Whitney probability $\Delta\_{\mathrm{MW}}(A, B) := \mathbb{P}(A > B) + \frac{1}{2}\mathbb{P}(A = B) \in [0, 1]$. On rungs $1 < 2 < 3 < 4 < 5$, let uniform wards carry $X\_1 = \lbrace 1, 3, 4 \rbrace$ (raw mean $8/3 \approx 2.67$) and $X\_2 = \lbrace 2, 2, 5 \rbrace$ (raw mean $3$). Applying strictly increasing $\psi(1)=1, \psi(2)=2, \psi(3)=10, \psi(4)=11, \psi(5)=12$ reverses coded means to $22/3 \approx 7.33$ versus $16/3 \approx 5.33$, while leaving $\Delta\_{\mathrm{MW}}(X\_1, X\_2) = 4/9$ invariant. Independently, uniform sets $Y\_A = \lbrace 2, 4, 9 \rbrace$, $Y\_B = \lbrace 1, 6, 8 \rbrace$, and $Y\_C = \lbrace 3, 5, 7 \rbrace$ share mean $5$ yet cycle strictly: $\Delta\_{\mathrm{MW}}(Y\_A, Y\_B) = \Delta\_{\mathrm{MW}}(Y\_B, Y\_C) = \Delta\_{\mathrm{MW}}(Y\_C, Y\_A) = 5/9 > 1/2$.

*Hill pure-Pareto bias reminder (Hill 1975).* For i.i.d. pure Pareto upper order statistics ($1 \le k < n$, $\xi = 1/\alpha$), $\hat{\xi}\_{k,n} = k^{-1}\sum\_{i=1}^k \ln(X\_{(n-i+1)}/X\_{(n-k)})$ is unbiased with variance $\xi^2/k$, while its reciprocal $\hat{\alpha}\_{k,n} = 1/\hat{\xi}\_{k,n}$ follows an inverse-gamma law with $\mathbb{E}[\hat{\alpha}\_{k,n}] = \frac{k}{k - 1}\alpha$ ($k > 1$; infinite mean at $k = 1$; infinite variance at $k = 2$). Under second-order curvature bias (Hall 1982), thresholds pulled too low distort $\hat{\alpha}\_{k,n}$, so `T4` always inspects the full Hill plateau alongside GPD confidence intervals.

### 5. Transit `T4` Syntax Contract and Cross-References

In the formal trajectory grammar of [Appendix B](appendix-b-architecture-verification.md) and the mathematical reference of [Appendix A](appendix-a-mathematics.md), transit `T4` crosses from Archive ($P\_2$) to Institution ($P\_3$) along **Filter II**, protecting Vital Margin ($S\_{\mathrm{vital}}$) and recording native vital-tail margin $m\_{4,t}$ of $\mathbf{m}\_t$ on step tuple $\sigma\_t = (\mathbf{u}\_t, \mathbf{w}\_t, \mathbf{m}\_t)$. All normalized coordinates, `OLC` checks, tied bottleneck sets $\hat{\mathcal{B}}(\delta\_{\mathrm{FWER}})$, and $\mathcal{D}\_{\mathrm{diag}} = (M\_{\mathrm{Leontief}}, \Theta\_{\mathrm{basin}})$ operate strictly *ex post* under Reflexive Brake 4.

## Bridge

Guard site `T4` pins down the static geometry of curvature across $P\_2 \to P\_3$: bounded-loss optionality contrasted against convex ruin, ordinal scale discipline, elicitability paired with coherent Expected Shortfall ($\alpha > 1$), and Ordinal Level Comparability (`OLC`) stopping unequal chart bends from rotating the bottleneck on paper. Yet static curvature still lacks a clock: even a well-scored vessel founders when irreversible drain outruns recovery time. [The Crosswind Clock and the Vessel](55-the-crosswind-clock-and-the-vessel.md) steps straight into irreversible time at guard site `T5`, uniting strategic tempo and *kairós* against Itô–Kelly variance drain, Kingman queue blow-ups, early-warning slowing, and heavy-tailed ruin.
