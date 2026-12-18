# Reactive Worlds: Causal Invariance, Performativity, and Goodhart's Law

<figure class="stoch-figure stoch-logo-figure">
  <svg xmlns="http://www.w3.org/2000/svg" width="800" height="132" viewBox="0 0 800 132" fill="none" role="img" aria-label="Stochology CH48 · GOVERNANCE — Reactive Worlds: Causal Invariance, Performativity, and Goodhart's Law">
  <defs>
    <linearGradient id="ch48-ring" x1="2" y1="78" x2="386" y2="78" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="var(--logo-green, #10b981)"/>
      <stop offset="38%" stop-color="var(--logo-blue, #2563eb)"/>
      <stop offset="68%" stop-color="var(--logo-gold, #f59e0b)"/>
      <stop offset="100%" stop-color="var(--logo-crimson, #e11d48)"/>
    </linearGradient>
    <radialGradient id="ch48-glow" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#f43f5e" stop-opacity="0.24"/>
      <stop offset="48%" stop-color="#fbbf24" stop-opacity="0.14"/>
      <stop offset="80%" stop-color="#38bdf8" stop-opacity="0.08"/>
      <stop offset="100%" stop-color="#090e1a" stop-opacity="0"/>
    </radialGradient>
    <linearGradient id="ch48-triad-stroke" x1="18" y1="24" x2="110" y2="104" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="var(--logo-blue, #2563eb)" stop-opacity="0.85"/>
      <stop offset="50%" stop-color="var(--logo-gold, #f59e0b)" stop-opacity="0.90"/>
      <stop offset="100%" stop-color="var(--logo-crimson, #e11d48)" stop-opacity="0.85"/>
    </linearGradient>
    <linearGradient id="ch48-fill" x1="22" y1="30" x2="106" y2="98" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="var(--logo-green, #10b981)" stop-opacity="0.26"/>
      <stop offset="48%" stop-color="var(--logo-blue, #2563eb)" stop-opacity="0.28"/>
      <stop offset="100%" stop-color="var(--logo-crimson, #e11d48)" stop-opacity="0.26"/>
    </linearGradient>
    <linearGradient id="ch48-ink-curve" x1="20" y1="66" x2="108" y2="66" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="var(--logo-ink, #0f172a)"/>
      <stop offset="50%" stop-color="var(--logo-sub, #1d4ed8)"/>
      <stop offset="100%" stop-color="var(--logo-ink, #0f172a)"/>
    </linearGradient>
    <radialGradient id="ch48-pupil" cx="45%" cy="42%" r="58%">
      <stop offset="0%" stop-color="#020617"/>
      <stop offset="68%" stop-color="#0f172a"/>
      <stop offset="100%" stop-color="#475569"/>
    </radialGradient>
    <linearGradient id="ch48-gold-mira" x1="54" y1="48" x2="84" y2="82" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#ffffff"/>
      <stop offset="45%" stop-color="#cbd5e1"/>
      <stop offset="100%" stop-color="#94a3b8"/>
    </linearGradient>
    <radialGradient id="ch48-gold-core" cx="38%" cy="35%" r="65%">
      <stop offset="0%" stop-color="#ffffff"/>
      <stop offset="35%" stop-color="#e2e8f0"/>
      <stop offset="100%" stop-color="#94a3b8"/>
    </radialGradient>
    <radialGradient id="ch48-node-well" cx="38%" cy="35%" r="65%">
      <stop offset="0%" stop-color="var(--logo-well-hi, var(--elevated-bg, #ffffff))"/>
      <stop offset="100%" stop-color="var(--logo-node-bg, #e2e8f0)"/>
    </radialGradient>
    <linearGradient id="ch48-ring-epi" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#7dd3fc"/>
      <stop offset="50%" stop-color="#2563eb"/>
      <stop offset="100%" stop-color="#1e3a8a"/>
    </linearGradient>
    <radialGradient id="ch48-core-epi" cx="35%" cy="35%" r="65%">
      <stop offset="0%" stop-color="#bae6fd"/>
      <stop offset="45%" stop-color="#3b82f6"/>
      <stop offset="100%" stop-color="#1d4ed8"/>
    </radialGradient>
    <linearGradient id="ch48-ring-vital" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#6ee7b7"/>
      <stop offset="50%" stop-color="#10b981"/>
      <stop offset="100%" stop-color="#065f46"/>
    </linearGradient>
    <radialGradient id="ch48-core-vital" cx="35%" cy="35%" r="65%">
      <stop offset="0%" stop-color="#a7f3d0"/>
      <stop offset="45%" stop-color="#10b981"/>
      <stop offset="100%" stop-color="#047857"/>
    </radialGradient>
    <linearGradient id="ch48-ring-gov" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#fda4af"/>
      <stop offset="50%" stop-color="#e11d48"/>
      <stop offset="100%" stop-color="#881337"/>
    </linearGradient>
    <radialGradient id="ch48-core-gov" cx="35%" cy="35%" r="65%">
      <stop offset="0%" stop-color="#fecdd3"/>
      <stop offset="45%" stop-color="#f43f5e"/>
      <stop offset="100%" stop-color="#be123c"/>
    </radialGradient>
  </defs>
  <g>
    <circle cx="64" cy="66" r="48" fill="url(#ch48-glow)"/>
    <circle cx="64" cy="66" r="42" stroke="var(--logo-ticks, #64748b)" stroke-width="1.2" stroke-dasharray="3 3" stroke-opacity="0.45"/>
    <line x1="24" y1="96" x2="104" y2="28" stroke="var(--logo-blue, #2563eb)" stroke-width="2.8" stroke-linecap="round"/>
    <line x1="24" y1="76" x2="104" y2="50" stroke="var(--logo-green, #10b981)" stroke-width="2.4" stroke-linecap="round"/>
    <path d="M 24 88 C 52 94, 72 32, 104 36" stroke="var(--logo-crimson, #e11d48)" stroke-width="2.6" stroke-dasharray="4 2.5" stroke-linecap="round"/>
    <circle cx="24" cy="88" r="6.6" fill="url(#ch48-node-well)" stroke="url(#ch48-ring-epi)" stroke-width="2.4"/>
    <circle cx="24" cy="88" r="2.8" fill="url(#ch48-core-epi)"/>
    <circle cx="104" cy="36" r="6.6" fill="url(#ch48-node-well)" stroke="url(#ch48-ring-gov)" stroke-width="2.4"/>
    <circle cx="104" cy="36" r="2.8" fill="url(#ch48-core-gov)"/>
    <g>
      <circle cx="64.00" cy="62.00" r="6.90" fill="url(#ch48-gold-core)"/>
      <circle cx="64.00" cy="62.00" r="3.84" fill="url(#ch48-gold-mira)" stroke="#334155" stroke-width="0.96"/>
      <circle cx="64.00" cy="62.00" r="2.10" fill="url(#ch48-pupil)"/>
      <circle cx="62.80" cy="60.80" r="0.96" fill="#ffffff"/>
      <circle cx="65.14" cy="63.14" r="0.42" fill="#ffffff" fill-opacity="0.72"/>
    </g>
  </g>
  <g transform="translate(148, 0)">
    <text x="2" y="27" fill="var(--logo-sub, #1d4ed8)" font-family="ui-monospace, 'Cascadia Code', monospace" font-size="10.5" font-weight="700" letter-spacing="1.2">PART IV · THE FRAMEWORK</text>
    <text x="498" y="27" text-anchor="end" fill="var(--logo-meta, #475569)" font-family="ui-monospace, 'Cascadia Code', monospace" font-size="10.5" font-weight="700" letter-spacing="1.0">CH48 · GOVERNANCE</text>
    <text x="0" y="59" fill="var(--logo-ink, #0f172a)" font-family="system-ui, -apple-system, 'Segoe UI', Roboto, sans-serif" font-size="14.5" font-weight="800" letter-spacing="0.55">REACTIVE WORLDS: CAUSAL INVARIANCE, PERFORMATIVITY, AND GOODHART'S LAW</text>
    <line x1="2" y1="78" x2="384" y2="78" stroke="url(#ch48-ring)" stroke-width="1.6" stroke-opacity="0.82"/>
    <circle cx="400" cy="78" r="2.0" fill="var(--logo-ticks, #64748b)" fill-opacity="0.42"/>
    <circle cx="415" cy="78" r="3.8" fill="var(--logo-node-bg, #e2e8f0)" stroke="var(--logo-blue, #2563eb)" stroke-width="2.0"/>
    <circle cx="415" cy="78" r="1.6" fill="var(--logo-blue, #2563eb)"/>
    <circle cx="430" cy="78" r="2.0" fill="var(--logo-ticks, #64748b)" fill-opacity="0.42"/>
    <circle cx="445" cy="78" r="2.0" fill="var(--logo-ticks, #64748b)" fill-opacity="0.42"/>
    <circle cx="460" cy="78" r="2.0" fill="var(--logo-ticks, #64748b)" fill-opacity="0.42"/>
    <circle cx="475" cy="78" r="6.2" stroke="var(--logo-gold, #f59e0b)" stroke-width="1.5" stroke-dasharray="2.2 1.6"/>
    <circle cx="475" cy="78" r="4.0" fill="var(--logo-node-bg, #e2e8f0)" stroke="var(--logo-crimson, #e11d48)" stroke-width="2.2"/>
    <circle cx="475" cy="78" r="1.8" fill="var(--logo-gold, #f59e0b)"/>
    <circle cx="490" cy="78" r="3.8" fill="var(--logo-node-bg, #e2e8f0)" stroke="var(--logo-crimson, #e11d48)" stroke-width="2.0"/>
    <circle cx="490" cy="78" r="1.6" fill="var(--logo-crimson, #e11d48)"/>
    <text x="2" y="104" fill="var(--logo-meta, #475569)" font-family="ui-monospace, 'Cascadia Code', monospace" font-size="10.8" font-weight="600" letter-spacing="0.65">STORM CORP-PAV BRIER · INVARIANT CAUSAL PREDICTION · PERDOMO AND GOODHART</text>
  </g>
  </svg>
</figure>

## By the end of this chapter you can

1. **Recognize in practice ($P\_1$):** Spot when publishing scores or quotas in *The Community and the Reserve* pushes behavior away from a passive Camera baseline into MacKenzie's performative modes, exclusionary silencing, treatment interference, or Goodhart proxy gaming.
2. **Audit the record ($P\_2$):** Separate miscalibration ($\mathrm{REL}\_{\mathrm{CORP}}^{\mathrm{debiased}}$) from out-of-fold resolution ($\mathrm{RES}\_{\mathrm{CORP}}^{\mathrm{debiased}}$) via tie-pooled CORP-PAV, screen causal invariance with Bonferroni-adjusted Chow $F\_S$ tests (ICP), bound simulator error via anchored Kennedy and O'Hagan discrepancy and Tian and Pearl counterfactuals, and audit $\theta\_{\mathrm{PS}}$, $\theta\_{\mathrm{PO}}$, and contraction modulus $\kappa\_{\mathrm{RRM}} = |\varepsilon|/(1 + \lambda)$.
3. **Declare the boundary ($P\_3$):** Block unanchored optimization inside latent-space Extremal Goodhart zones, keep audits separate from high-powered targets, verify whose power shapes the institutional goal $G$, and replace divergent or stalled retraining with a sunsetted rule freeze or externally verifiable physical guardrail under Gate 1 and Gate 2 circuit-breakers.

> **Plain-reading guide (Two-Track layout).** Track 1 (§7.1 to §7.7) teaches every idea in plain words using everyday stories first: a rain-forecast app, a room heater, a flight simulator, a traffic-navigation app, a school test audit, and a video-game bot exploiting a glitch. Heavy proofs, Chow degrees-of-freedom formulas, closed-form boundary conditions, governance custody clauses, and the full symbol concordance sit cleanly at the end in **Technical boundary reference** so you can read the main argument straight through without losing momentum.

An agent can build an honest **Epistemic Margin** ($S\_{\mathrm{epi}}$) and protect its **Vital Margin** ($S\_{\mathrm{vital}}$). Then it has to act in public. As soon as the stewardship council of *The Community and the Reserve* ($P\_1$) publishes allocation quotas and scorecards under proxy gaming pressure ($\beta\_{\mathrm{proxy}}$) and status discounting of frontline warnings ($\delta\_{\mathrm{status}}$), the world stops behaving like a passive jar of marbles. Institutions and people react to the published rule. How can a community tell genuine improvement from cosmetic gaming or quiet exclusion once publishing a score reshapes the very world it measures?

**Mediating Filter III** (**Axis 3, $S\_{\mathrm{gov}}$: Institutional Governance**) guards that return path from decision back into a reactive social world. Its core **Tension 6** pits passive curve-fitting and self-reinforcing stability against four institutional safeguards. First is honest isotonic calibration via CORP-PAV decomposition (Dimitriadis, Gneiting & Jordan, 2021; Kennedy & O'Hagan, 2001). Second is causal invariance across environments and counterfactual attribution (Tian & Pearl, 2000; Hudgens & Halloran, 2008; Peters, Bühlmann & Meinshausen, 2016). Third is performative optimality under strategic feedback (Lucas, 1976; MacKenzie, 2006; Espeland & Sauder, 2007; Milli et al., 2019; Perdomo et al., 2020). Fourth is Goodhart's Law under proxy pressure and metric gaming (Goodhart, 1975; Strathern, 1997; Manheim & Garrabrant, 2018; Kleinberg & Raghavan, 2020).

**Gate 1 (Ex-Ante Calibration, Causal Invariance & Performative Audit)**, written $g\_{\text{ex-ante}, t}$, opens **Canonical Operator III**. It joins real-time timely intervention (*kairós*, $g\_{\mathrm{kairos}, t}$) and ex-post attribution ($g\_{\text{ex-post}, t}$) to form the per-step governance minimum $\mathcal{O}\_{\mathrm{gov}}(\pi\_t, \mathcal{I}\_t)$, whose trajectory infimum folds into $S\_{\mathrm{gov}}$ alongside external reception-basin integrity $\Theta\_{\mathrm{basin}}$. Heavy archive audits, ICP screens, and contraction checks run **offline** between deployment cycles so live operations need only fast stop-triggers. Intra-cycle volatility, subgroup shift, and runaway drift circuit-breakers wire directly into Gate 2 so fast feedback loops cannot outrun survival time within a cycle.

---

## 7.1 Isotonic CORP-Murphy Brier Score Decomposition via PAV

Imagine a rain-forecast app on your phone. Before you trust it enough to cancel a trip, you should ask two separate questions. **Honest calibration:** when the app says there is a $30\unicode{x25}$ chance of rain, does it actually rain roughly three times out of ten? **Useful resolution:** does the app actually tell stormy days apart from dry days?

A lazy app could cheat the first test. Suppose it rains on average three days out of ten in your city, and the app simply shouts $30\unicode{x25}$ every single morning of the year. Its calibration looks spotless, yet it never warns you when a storm is coming.

Replacing hand-picked histogram bins (Murphy, 1973) with the **Consistent, Optimal, Reproducible, PAV-based (CORP)** decomposition of the Brier Score (Brier, 1950; Dimitriadis, Gneiting & Jordan, 2021) separates calibration from resolution without arbitrary bin edges. Given forecasts $p\_1, \dots, p\_n \in [0, 1]$, binary outcomes $y\_1, \dots, y\_n \in \lbrace{}0, 1\rbrace$, and sample base rate $\bar{y} = \frac{1}{n}\sum\_{i=1}^n y\_i$, the Brier Score measures average squared error:

$$\mathrm{BS}(p) = \frac{1}{n}\sum\_{i=1}^n (p\_i - y\_i)^2 = \mathrm{REL}\_{\mathrm{CORP}} - \mathrm{RES}\_{\mathrm{CORP}} + \mathrm{UNC}\_0.$$

Tie-pooled **Pool-Adjacent-Violators (PAV)** finds the unique monotone recalibrated curve $\hat{\pi}\_i = \hat{\pi}(p\_i) \in [0, 1]$ such that the residuals $y - \hat{\pi}$ are orthogonal to $\hat{\pi} - \bar{y}\mathbf{1}$. Its three pieces are:

$$\begin{aligned}
\mathrm{REL}\_{\mathrm{CORP}} &= \mathrm{BS}(p) - \mathrm{BS}(\hat{\pi}) = \frac{1}{n}\sum\_{i=1}^n (p\_i - \hat{\pi}\_i)^2 + \frac{2}{n}\sum\_{i=1}^n (p\_i - \hat{\pi}\_i)(\hat{\pi}\_i - y\_i) \ge 0, \\\\
\mathrm{RES}\_{\mathrm{CORP}} &= \frac{1}{n}\sum\_{i=1}^n (\hat{\pi}\_i - \bar{y})^2 \ge 0, \qquad \mathrm{UNC}\_0 = \bar{y}(1 - \bar{y}) \ge 0.
\end{aligned}$$

The cross-term in $\mathrm{REL}\_{\mathrm{CORP}}$ stays non-negative (and strictly positive whenever PAV merges adjacent violating blocks with distinct forecast values beyond mere tie-pooling). Notice what happens to the lazy constant forecast $p\_i \equiv \bar{y}$: it scores $\mathrm{REL}\_{\mathrm{CORP}} = 0$ (perfect calibration) yet $\mathrm{RES}\_{\mathrm{CORP}} = 0$ (zero skill). Good calibration alone never certifies a useful forecast.

### 7.1.1 In-Sample PAV Bias and Out-of-Fold Debiasing

Checking a curve on the very same storm days used to draw it creates a classic illusion. Because PAV bends slightly to chase random noise in the training data, its in-sample Brier loss $\mathrm{BS}(\hat{\pi})$ looks too low. That artificially inflates $\mathrm{RES}\_{\mathrm{CORP}}$ and pushes in-sample $\mathrm{REL}\_{\mathrm{CORP}} = \mathrm{BS}(p) - \mathrm{BS}(\hat{\pi})$ **upward**.

To keep future trends from leaking backward, Gate 1 validates with **chronological forward chaining**. Each test block is predicted strictly from earlier blocks, pre-registered as disjoint contiguous periods (such as separate storm events or time windows) under **external custody** so teams cannot cherry-pick easy splits after seeing results. Interleaved rows or shuffled splits hide autocorrelation and leak the future. Unseen forecast values between training knots need an explicit monotone extension rule (details in **Reference B**).

From those folds, Gate 1 computes the clamped empirical gap $\hat{b}\_{\mathrm{PAV}}^{\mathrm{CV}} := \max\bigl(0,\mkern2mu \mathrm{BS}\_{\mathrm{OOF}}(\hat{\pi}\_{\mathrm{train}}) - \overline{\mathrm{BS}}\_{\mathrm{in}}(\hat{\pi}\_{\mathrm{train}})\bigr)$ (out-of-fold minus mean training-fold isotonic Brier loss, clamped at zero under negative block shift), yielding the finite-sample gap-adjusted diagnostics:

$$\begin{aligned}
\mathrm{REL}\_{\mathrm{CORP}}^{\mathrm{debiased}} &= \max\bigl(0,\mkern3mu \mathrm{REL}\_{\mathrm{CORP}} - \hat{b}\_{\mathrm{PAV}}^{\mathrm{CV}}\bigr), \\\\
\mathrm{RES}\_{\mathrm{CORP}}^{\mathrm{debiased}} &:= \mathrm{RES}\_{\mathrm{CORP}} - \hat{b}\_{\mathrm{PAV}}^{\mathrm{CV}}.
\end{aligned}$$

Two sharp limits apply. First, $\hat{b}\_{\mathrm{PAV}}^{\mathrm{CV}}$ reflects both finite-sample overfitting and real regime shift between earlier and later blocks; it is an empirical gap adjustment, not a distribution-free statistical unbiasedness theorem. Second, comparing raw out-of-fold Brier loss $\mathrm{BS}\_{\mathrm{CV}}(p)$ against the realized full-sample variance $\mathrm{UNC}\_0$ is strictly a *hindsight descriptive check* (since $\mathrm{UNC}\_0$ uses all outcomes, including later folds, and can reject an exact Bayes oracle under forward-chaining base-rate shift). For prospective skill across stationary or shifting periods, Gate 1 compares held-out predictions against a **training-frozen or pre-specified reference baseline** $\mathrm{BS}\_{\mathrm{OOF}}(p\_{\mathrm{ref}})$ on identically weighted folds (**Reference B**). Under **Reflexive Brake 1**, Gate 1 **rejects certification** whenever $\mathrm{BS}\_{\mathrm{OOF}}(p) \ge \mathrm{BS}\_{\mathrm{OOF}}(p\_{\mathrm{ref}})$, whenever $\mathrm{RES}\_{\mathrm{CORP}}^{\mathrm{debiased}} \le 0$, or whenever $\hat{b}\_{\mathrm{PAV}}^{\mathrm{CV}}$ breaks a pre-registered ceiling.

### 7.1.2 Continuous Ranked Probability Score (CRPS) Decomposition

When outcomes are continuous rather than yes-or-no (such as rainfall depth in millimeters), take a predictive cumulative distribution $F$ with finite first moment ($\mathbb{E}\_F[|Y|] < \infty$) against a realized scalar $y \in \mathbb{R}$. Hersbach (2000) defined the **Continuous Ranked Probability Score (CRPS)** by running a binary Brier check at every possible cutoff $\tau$ and integrating:

$$\mathrm{CRPS}(F, y) = \int\_{-\infty}^\infty \mathrm{BS}\bigl(F(\tau),\mkern3mu \mathbf{1}\lbrace{}y \le \tau\rbrace\bigr)\mkern3mu d\tau, \qquad \overline{\mathrm{CRPS}} = \frac{1}{n}\sum\_{i=1}^n \mathrm{CRPS}(F\_i, y\_i).$$

Applying tie-pooled CORP-PAV threshold by threshold on a fine cutoff grid splits average $\overline{\mathrm{CRPS}}$ into integrated calibration loss, resolution, and irreducible spread (up to grid error). Keep two caveats in view: marginal calibration at each cutoff $\tau$ does not certify joint multivariate calibration across time steps, and recalibrating each cutoff independently can produce non-monotone **quantile crossing** unless joint monotone constraints are enforced.

---

## 7.2 Invariant Causal Prediction (ICP), Kennedy and O'Hagan Discrepancy, and Tian and Pearl Bounds

Imagine a wall thermometer next to a room heater. On calm days, reading the thermometer tells you how warm the room is. Now suppose you cool the thermometer directly with an ice pack: the reading plummets, yet the room stays warm! A correlation that works passively can collapse the instant an institution intervenes with $\mathrm{do}(X = x)$.

Judea Pearl (2009) organized this boundary as a **three-level causal hierarchy**. Rung 1 (passive observation, $\mathbb{P}(Y \mid X = x)$) tangles genuine causes together with shifting proxies, hidden confounders, and selection colliders.

![Confounder versus Berkson Collider in Causal Graphs](figures/fig-03-causal-dags.svg)

In the left diagram, an unmeasured confounder $C$ opens a non-causal back-door path between predictor $X$ and outcome $Y$. In the right diagram, conditioning on a downstream Berkson collider $B$ creates a fake link between otherwise independent causes. Across diverse environments $e \in \mathcal{E}$ that shift $X$ or upstream drivers without altering $Y$ directly, models built on confounders or colliders shift slope from one environment to the next. Three tools anchor Gate 1 across all three rungs of causation.

### 7.2.1 Invariant Causal Prediction (ICP) Across Heterogeneous Environments

Jonas Peters, Peter Bühlmann, and Nicolai Meinshausen (2016) formalized **Invariant Causal Prediction (ICP)**. Suppose there is **no hidden confounding** between candidate predictors $X$ and outcome $Y$, and **no environment $e \in \mathcal{E}$ intervenes directly on $Y$** (which blocks reactive certification up front whenever performativity $\varepsilon \ne 0$ or policy shifts act directly on $Y$). Then the conditional law $Y^{(e)} \mid X\_{\mathbf{PA}(Y)}^{(e)}$ given $Y$'s true causal parents $\mathbf{PA}(Y)$ stays invariant across all regimes $e \in \mathcal{E}$, whereas proxy regressions shift in intercept, slope, or noise spread.

To locate true causal drivers, Gate 1 tests candidate predictor index subsets $S \subseteq \lbrace{}0, \dots, d-1\rbrace$ (distinct from Triad axis scores $S\_{\mathrm{epi}}, S\_{\mathrm{vital}}, S\_{\mathrm{gov}}$). For each subset $S$, it compares a pooled linear fit across regimes against separate per-environment fits via a Chow variance-ratio test $F\_S$, paired with tests for equal residual means and variances across environments (exact degrees-of-freedom formulas sit in **Reference A**). Crucially, running multiple tests at the full level $\alpha\_{\mathrm{test}}$ would inflate false rejections of the true causal set! To preserve the family-wise coverage guarantee $\mathbb{P}(\hat{S}^\ast \subseteq \mathbf{PA}(Y)) \ge 1 - \alpha\_{\mathrm{test}}$, Gate 1 splits its error budget across the $m$ invariance sub-tests (for example, **Bonferroni allocation** $\alpha\_{\mathrm{test}}/m$ per sub-test, alongside full residual distribution checks when non-Gaussian behavior matters). Classical Chow $F\_S$ tests further assume **independent, homoskedastic, Gaussian linear residuals**; autocorrelated series such as six-hourly storm tracks violate i.i.d. assumptions and require dependence-robust or block-level invariance tests.

#### The Agnotological Low-Power Guard

Two opposite empty results must never be confused. Getting an **empty accepted family** ($\mathcal{A} = \emptyset$) falsifies the invariance premises (pointing to latent confounding, missing causes, or direct intervention on $Y$). By contrast, having the **empty set itself pass** ($\emptyset \in \mathcal{A}$) because data are sparse, noisy, or collinear silently collapses the intersection to $\hat{S}^\ast = \emptyset$. Gate 1 flags underpowered non-rejection and buffers at its Filter I upper uncertainty bound $U\_t$ (the conservative reserve margin covering unverified parameters) rather than mistaking a weak test for proof of zero cause.

### 7.2.2 Kennedy and O'Hagan's (2001) Anchored Gaussian Process Discrepancy

Think of a flight simulator. Around speeds and angles that engineers have already flight-tested, the simulator is tight and trustworthy. Push far beyond tested territory, and its errors grow like a widening **trumpet horn of ignorance**.

Marc C. Kennedy and Anthony O'Hagan (2001) express observations as $y(x) = f\_\theta(x) + \delta(x) + \epsilon\_{\mathrm{obs}}$, where $f\_\theta(x)$ is the simulator, $\epsilon\_{\mathrm{obs}} \sim \mathcal{N}(0, \sigma\_{\mathrm{noise}}^2)$ is measurement noise, and $\delta(x) \sim \mathcal{GP}(0, k(x, x'))$ is unknown structural discrepancy. For multivariate inputs $x, x' \in \mathbb{R}^q$ with output scale $s > 0$ and correlation length $\ell > 0$ (distinct from loss function $\ell(\cdot)$), the isotropic squared-exponential kernel is:

$$k(x, x') = s^2 \exp\left(-\frac{\lVert x - x'\rVert^2}{2\ell^2}\right).$$

Two identifiability traps sit inside this model. First is **primary $(\theta, \delta)$ structural non-identifiability**: the simulator's physical knob $\theta$ and the flexible discrepancy ribbon $\delta(x)$ can trade off against each other and fit the exact same history differently. Second, hyperparameters $(s, \ell)$ are weakly identifiable inside discrepancy fits. Gate 1 therefore locks simulator priors externally, pins $(s, \ell)$ via **pre-registered out-of-sample block validation**, and adds **hard geometric distance caps in input space independent of $\ell$**, preventing analysts from stretching $\ell$ or shrinking $s \to 0^+$ to pass unanchored states. Conditioning on anchor residuals defines two regimes:

- **In-Support Regime:** Strictly near **dense** anchor observations within validated correlation length $\ell$ and hard geometric caps (where local anchor density grows large, $n\_{\mathrm{local}} \to \infty$, especially when $\sigma\_{\mathrm{noise}} \ll s$), posterior standard deviation $\sigma\_{\mathrm{post}}(x^\ast)$ shrinks toward observation noise $\sigma\_{\mathrm{noise}}$, isolating structural simulator bias. Low noise alone does *not* keep an unanchored point safe.
- **Extrapolation Regime:** Outside anchored history ($\lVert x^\ast - x\_{\mathrm{train}}\rVert \gg \ell$ or outside geometric caps, entering unobserved directions in the null space $\ker(P)$), kernel correlation vanishes ($\mathbf{k}\_\ast \to \mathbf{0}$) and $\sigma\_{\mathrm{post}}(x^\ast)$ reverts to the prior ceiling $\sqrt{s^2 + \sigma\_{\mathrm{noise}}^2}$, pricing ignorance and forcing physical buffers.

### 7.2.3 Jin Tian and Judea Pearl's (2000) Sharp Counterfactual Bounds

After an accident, people ask a Rung 3 hindsight question: *if a patient took a pill ($X = 1$) and stayed sick ($Y = 1$), would they have recovered without it?* Because we never observe the same person taking and not taking the pill at once, exact answers are hidden unless extra assumptions hold.

For binary intervention $X \in \lbrace{}0, 1\rbrace$ and binary outcome $Y \in \lbrace{}0, 1\rbrace$, combining experimental rates ($p\_{y\_1} = \mathbb{P}(Y\_{x\_1}=1)$, $p\_{y\_0} = \mathbb{P}(Y\_{x\_0}=1)$) with observational joint shares ($p\_{xy} = \mathbb{P}(X=x, Y=y)$) requires three explicit premises: **causal consistency** ($X=1$ implies $Y\_{x\_1}=Y$ and $X=0$ implies $Y\_{x\_0}=Y$), **SUTVA / no treatment interference** across units (contrasting with Hudgens and Halloran interference in §7.3), and **same-population transportability** between the experimental and observational sources. First check compatibility: $p\_{11} \le p\_{y\_1} \le 1 - p\_{10}$ and $p\_{01} \le p\_{y\_0} \le 1 - p\_{00}$. Violating either inequality refutes compatibility between the two sources (Tian & Pearl, 2000).

When compatible, Jin Tian and Judea Pearl (2000) proved sharp distribution-free bounds on three attribution probabilities (which collapse to point values only under the extra assumption of **monotonicity**, meaning no unit can be harmed by treatment in the reverse direction):

- **Probability of Necessity ($\mathrm{PN}$):** Chance that treated harm ($Y=1$) would not have occurred without $X=1$ (defined when $p\_{11} > 0$; else $[0, 1]$):
  $$\begin{aligned}
  \mathrm{PN} &\ge \max\left(0,\mkern3mu \frac{\mathbb{P}(Y=1) - \mathbb{P}(Y\_{x\_0}=1)}{\mathbb{P}(X=1, Y=1)}\right), \\\\
  \mathrm{PN} &\le \min\left(1,\mkern3mu \frac{\mathbb{P}(Y\_{x\_0}=0) - \mathbb{P}(X=0, Y=0)}{\mathbb{P}(X=1, Y=1)}\right).
  \end{aligned}$$
- **Probability of Sufficiency ($\mathrm{PS}$):** Chance that treating an untreated non-case ($X=0, Y=0$) would have flipped the outcome to $Y=1$ (defined when $p\_{00} > 0$; else $[0, 1]$):
  $$\begin{aligned}
  \mathrm{PS} &\ge \max\left(0,\mkern3mu \frac{\mathbb{P}(Y\_{x\_1}=1) - \mathbb{P}(Y=1)}{\mathbb{P}(X=0, Y=0)}\right), \\\\
  \mathrm{PS} &\le \min\left(1,\mkern3mu \frac{\mathbb{P}(Y\_{x\_1}=1) - \mathbb{P}(X=1, Y=1)}{\mathbb{P}(X=0, Y=0)}\right).
  \end{aligned}$$
- **Probability of Necessity and Sufficiency ($\mathrm{PNS}$):** Chance that treatment flips the outcome both ways ($Y\_{x\_1}=1 \land Y\_{x\_0}=0$), linked by $\mathrm{PNS} = p\_{11}\mkern2mu\mathrm{PN} + p\_{00}\mkern2mu\mathrm{PS}$ inside the Tian and Pearl envelope.

---

## 7.3 Performative Prediction ($\theta\_{\mathrm{PS}}$ vs. $\theta\_{\mathrm{PO}}$), MacKenzie's Regimes, and Goodhart's Four Variants

Picture a traffic-navigation app announcing that a side highway is completely empty. Five minutes later, thousands of drivers take that exact highway and jam it solid. The prediction didn't fail by accident; *publishing* it changed the traffic. Juan Perdomo, Tijana Zrnic, Celestine Mendler-Dünner, and Moritz Hardt (2020) called that feedback loop **performative prediction**.

### 7.3.1 Performative Stability, Performative Optimality, and Failure of Offline Robustness

Write $\theta \in \Theta$ for the published model rule and $\mathcal{D}(\theta)$ for the population distribution that emerges once actors react to $\theta$. In macroeconomics this is the **Lucas critique** (Lucas, 1976): old historical links bend as soon as actors adjust expectations to a new policy. When decisions on one neighborhood spill onto another, **treatment interference** (Hudgens & Halloran, 2008) links cohorts together.

Four definitions separate passive retraining from true optimal design:

- **Decoupled Loss:** $\mathcal{L}(\theta; \theta') = \mathbb{E}\_{Z \sim \mathcal{D}(\theta')}[\ell(Z; \theta)]$ scores rule $\theta$ on the world induced by rule $\theta'$.
- **Repeated Risk Minimization (RRM):** Standard iterative retraining sets $\theta\_{t+1} = \arg\min\_\theta \mathcal{L}(\theta; \theta\_t)$.
- **Performative Stability ($\theta\_{\mathrm{PS}}$):** A fixed point $\theta\_{\mathrm{PS}} = \arg\min\_\theta \mathcal{L}(\theta; \theta\_{\mathrm{PS}})$ looks best on the very data stream its own rule produces.
- **Performative Optimality ($\theta\_{\mathrm{PO}}$):** A planner minimizes true performative risk $\mathrm{PR}(\theta) = \mathcal{L}(\theta; \theta)$, choosing $\theta\_{\mathrm{PO}} = \arg\min\_\theta \mathrm{PR}(\theta)$ (remembering that $\mathrm{PR}(\theta)$ is generally **non-convex**, so $\theta\_{\mathrm{PO}}$ need not be unique!).

Why do stability and optimality split? Differentiating performative risk $\mathrm{PR}(\theta)$ splits total slope into two terms:

$$\nabla \mathrm{PR}(\theta) = \underbrace{\left.\nabla\_\theta \mathcal{L}(\theta; \theta')\right|\_{\theta'=\theta}}\_{\text{Standard Training Gradient}} + \underbrace{\left.\nabla\_{\theta'} \mathcal{L}(\theta; \theta')\right|\_{\theta'=\theta}}\_{\text{Performative Distribution Gradient}}.$$

At a stable fixed point $\theta\_{\mathrm{PS}}$, the standard training gradient hits zero while the distribution-shift gradient remains nonzero. Retraining settles where the rule agrees with its own echo, not where true risk is lowest.

A one-dimensional quadratic model makes that gap exact. Let outcomes shift linearly in mean with $\theta$-invariant conditional variance ($\partial\_\theta \mathrm{Var}(Y \mid \theta) = 0$), e.g., $Y \sim \mathcal{N}(\mu\_0 + \varepsilon\theta, \sigma^2)$ under loss $\ell(y; \theta) = \frac{1}{2}(y - \theta)^2 + \frac{\lambda}{2}\theta^2$ with externally pre-registered regularization penalty $\lambda > 0$ ($\varepsilon \ne 1 + \lambda$). Then:

$$\theta\_{\mathrm{PS}} = \frac{\mu\_0}{1 + \lambda - \varepsilon}, \qquad \theta\_{\mathrm{PO}} = \frac{(1 - \varepsilon)\mu\_0}{(1 - \varepsilon)^2 + \lambda}, \qquad \theta\_{\mathrm{PS}} - \theta\_{\mathrm{PO}} = \frac{\varepsilon\lambda\mu\_0}{(1 + \lambda - \varepsilon)\bigl((1 - \varepsilon)^2 + \lambda\bigr)}.$$

The exact linear retraining step is $\theta\_{t+1} = (\mu\_0 + \varepsilon\theta\_t)/(1 + \lambda)$, giving the symbolic closed-form path from any starting point $\theta\_0$:

$$\theta\_t = \theta\_{\mathrm{PS}} + \left(\frac{\varepsilon}{1 + \lambda}\right)^t (\theta\_0 - \theta\_{\mathrm{PS}}), \qquad \kappa\_{\mathrm{RRM}} := \frac{|\varepsilon|}{1 + \lambda}.$$

Read that formula directly without guessing numbers. Whenever $\kappa\_{\mathrm{RRM}} < 1$ (that is, $|\varepsilon| < 1 + \lambda$), the error $(\theta\_0 - \theta\_{\mathrm{PS}})$ shrinks geometrically toward $\theta\_{\mathrm{PS}}$, while still missing $\theta\_{\mathrm{PO}}$ whenever $\mu\_0 \ne 0$ and $\varepsilon \ne 0$. Notice also an important distinction from **Appendix A #17**: Perdomo et al.'s (2020, Assumption A1) general sufficient contraction bound requires **1-Wasserstein distribution sensitivity** $\varepsilon\_W < \gamma / \beta\_{\mathrm{joint}}$ (where $\gamma = 1 + \lambda$ and $\ell\_1$-product joint Lipschitz constant $\beta\_{\mathrm{joint}} = \max(1 + \lambda, 1) = 1 + \lambda$, giving $\varepsilon\_W < 1$). Mean-shift slope $\varepsilon$ collapses to $\varepsilon\_W$ only under a **location-family shift** $Y \stackrel{d}{=} \mu\_0 + \varepsilon\theta + Z$ (with $\theta$-invariant noise $Z$); mean shift alone never bounds $\varepsilon\_W$ when variance or tails shift too! Full convergence limits sit in **Reference C**.

Passive **distributionally robust optimization (DRO)** fails under this endogenous feedback. Under a location-family shift, moving from $\theta\_0$ to $\theta$ pushes the world by $W\_1(\mathcal{D}(\theta), \mathcal{D}(\theta\_0)) = |\varepsilon(\theta - \theta\_0)|$ straight outside any fixed offline ball $\rho\_W$ or historical $f$-divergence ball. Worse, even a Stackelberg optimum $\theta\_{\mathrm{PO}}$ ignores cross-boundary harm when institutional cost-cutting dumps risk or exclusion onto outside communities whose external reception perimeters ($\Theta\_{\mathrm{basin}}$) saturate beyond $\mathcal{L}$.

### 7.3.2 Donald MacKenzie's (2006) Performativity Taxonomy

Donald MacKenzie, in *An Engine, Not a Camera* (2006), built on Michel Callon's (1998) sociology of market devices, echoed in public administration by Wendy Espeland and Michael Sauder's (2007) study of U.S. law school rankings, where published scores reshaped admissions and budgets. MacKenzie contrasted a passive **camera baseline** ($\varepsilon = 0$, the model mirrors an unmoved world) with four performative modes:

1. **Generic Performativity:** Actors consult the model or score routinely without necessarily steering outcomes toward its forecasts.
2. **Effective Performativity:** Using the model causally changes institutional behavior relative to a world without it (a causal shift, not automatically a gain).
3. **Barnesian Performativity:** Deployment reshapes practices so realized outcomes match the model's assumptions more closely (Barnes, 1983). Two warnings prevent confusion here. First, in the regularized linear model ($\lambda > 0$, $\mu\_0 \ne 0$, $|\varepsilon| < 1 + \lambda$), RRM's mean bias $|\mu(\theta\_{\mathrm{PS}}) - \theta\_{\mathrm{PS}}| = \lambda|\mu\_0|/|1 + \lambda - \varepsilon|$ *grows* as $\varepsilon \in [0, 1 + \lambda)$ rises toward $1 + \lambda$, so convergence never implies zero-error alignment. Second, watch for **exclusionary or silencing Barnesianism**: $\theta\_{\mathrm{PS}}$ can look mathematically stable solely because non-compliant groups, failing cases, or frontline warnings ($\delta\_{\mathrm{status}}$) are dropped from the measured archive $\mathcal{D}\_{\mathrm{obs}}(\theta)$! Stability must therefore be audited with external multi-list coverage (T3), not only internal model logs (**Reference D**).
4. **Counterperformativity:** Deployment triggers feedback that *breaks* the model's assumptions, as when portfolio-insurance dynamic hedging amplified the October 1987 market crash and created a lasting options volatility skew contradicting constant-volatility Black-Scholes pricing (MacKenzie, 2006).

These four modes describe the qualitative *direction* of world-to-model feedback, separate from contraction modulus $\kappa\_{\mathrm{RRM}}$ and optimization gap $|\theta\_{\mathrm{PS}} - \theta\_{\mathrm{PO}}|$.

### 7.3.3 Power Asymmetry, Adaptation Burden, and Goodhart's Four Variants

When an institution ties rewards or punishments to a proxy score $M$ for a goal $G$, behavior shifts. Never confuse *who holds the power to write the rule* with *who pays the cost to survive it*. A powerful manager or firm rewriting definitions to extract bonuses exploits metric design; a frontline worker, patient, or low-income household adapting around a rigid, coercive quota is often engaging in **defensive survival adaptation**. Moreover, the institutional goal $G$ itself is contestable under public scrutiny, never automatically benign.

Jon Kleinberg and Manish Raghavan (2020) formalize the distinction between productive effort toward $G$ (**causal improvement effort**, $x\_{\mathrm{real}}$) and cheap proxy movement (**cosmetic gaming**, $x\_{\mathrm{game}}$), while leaving open who chose $G$ and who bears the cost. Smitha Milli et al. (2019) prove that optimizing a strategic classifier creates a **social burden** $B^+(f)$ on **qualified individuals** ($Y = 1$) who must pay adaptation costs just to clear a shifted cutoff, falling heaviest on disadvantaged groups facing steeper costs and straining community margins even when headline accuracy looks stable. (Note that this framework tracks cross-perimeter spillover on $\Theta\_{\mathrm{basin}}$ as an additional structural check beyond Milli et al.'s classifier burden.)

David Manheim and Scott Garrabrant (2018) classify **four distinct ways** a proxy $M$ breaks away from goal $G$ once pushed by optimization:

1. **Regressional Goodhart:** Selecting the highest noisy proxy scores picks lucky spikes whose true value $G$ falls back toward average. (Think of hiring whoever got the luckiest single-day sales spike.)
2. **Extremal Goodhart:** Pushing optimization far beyond the region where $M$ and $G$ were measured together breaks their relationship completely. (We zoom in on this in §7.6.)
3. **Causal Goodhart:** Intervening on a non-causal shortcut breaks the old correlation, just like holding an ice pack to a thermometer to try to cool a room.
4. **Adversarial Goodhart:** Strategic actors intentionally raise $M$ more cheaply than improving $G$, exploiting loopholes or reclassifying records once high-powered incentives attach to $M$.

---

## 7.4 Invariant Causal Prediction on a Toy System

Walking through ICP in symbols shows how Gate 1 separates a real cause from a fair-weather proxy. Predict $Y$ from a direct cause $X\_1$ and a sibling proxy $X\_2$ across calm ($e = 1$) and storm ($e = 2$) regimes:

- **Ground Truth:** $Y^{(e)} = \beta X\_1^{(e)} + \epsilon\_Y^{(e)}$ ($\beta \ne 0$) with invariant noise $\epsilon\_Y^{(e)} \sim \mathcal{N}(0, \sigma\_Y^2)$ independent of $(X\_1^{(e)}, X\_2^{(e)})$, while the causal driver shifts variance across regimes, $\sigma\_{1,e}^2 = \mathrm{Var}(X\_1^{(e)})$ with $\sigma\_{1,2}^2 \ne \sigma\_{1,1}^2$ (or shifts its mean).
- **Proxy Coupling:** $X\_2^{(e)} = \kappa\_e X\_1^{(e)} + \eta\_e$ with independent proxy noise $\mathrm{Var}(\eta\_e) = \sigma\_{\eta,e}^2 > 0$, $\kappa\_2 \ne \kappa\_1$, and **constant proxy-noise variance** $\sigma\_{\eta,e}^2 = \sigma\_\eta^2$ (non-degeneracy guard: if $\sigma\_{\eta,e}^2$ is allowed to vary freely, a crafted shift can accidentally match both slope and residual variance!). Under constant $\sigma\_\eta^2$, the attenuated slope and residual variance are:
  $$b\_e = \frac{\beta\kappa\_e\sigma\_{1,e}^2}{\kappa\_e^2\sigma\_{1,e}^2 + \sigma\_\eta^2}, \qquad v\_e = \sigma\_Y^2 + \frac{\beta^2\sigma\_{1,e}^2\sigma\_\eta^2}{\kappa\_e^2\sigma\_{1,e}^2 + \sigma\_\eta^2}.$$
  Notice their ratio $b\_e / (v\_e - \sigma\_Y^2) = \kappa\_e / (\beta\sigma\_\eta^2)$: whenever $\kappa\_2 \ne \kappa\_1$, at least one of $b\_e$ or $v\_e$ *must* shift across regimes!

In this population-level oracle walkthrough (remembering finite-sample tests control false rejection at level $\alpha\_{\mathrm{test}}$ rather than guaranteeing exact recovery):

1. **$S = \lbrace{}X\_1\rbrace$:** Intercept $0$, slope $\beta$, and noise variance $\sigma\_Y^2$ stay invariant across both regimes; **accepted**.
2. **$S = \lbrace{}X\_2\rbrace$:** At least one of attenuated slope/intercept or residual variance shifts between regimes; **rejected**.
3. **$S = \emptyset$:** Because cause variance $\sigma\_{1,e}^2$ (or mean) shifts, the marginal law of $Y^{(e)}$ shifts; **rejected**.
4. **$S = \lbrace{}X\_1, X\_2\rbrace$:** Conditioning on $X\_1$ blocks the proxy link, keeping conditional intercept $0$, slope $(\beta, 0)$, and residual law invariant; **accepted**.

Intersecting accepted subsets returns $\hat{S}^\ast = \lbrace{}X\_1\rbrace \cap \lbrace{}X\_1, X\_2\rbrace = \lbrace{}X\_1\rbrace$. ICP isolates the direct cause while rejecting the empty set only because shifting environments moved the distribution of $Y$.

---

## 7.5 The Gate on a Storm Archive and the Reactive Reserve

Our physical benchmark is a tropical-storm track archive recorded fix by fix at a constant lead time along same-storm paths, pairing each probability forecast $p$ with a binary event (such as threshold exceedance). Because weather forecasts cannot steer cyclones, this track archive sits cleanly on the passive **Camera** baseline ($\varepsilon = 0$).

Partition the archive strictly along **pre-registered storm-grouped folds or buffered chronological blocks** keeping each storm intact, never shuffled rows across six-hourly dependencies. Apply tie-pooled CORP-PAV (Murphy, 1973; Dimitriadis, Gneiting & Jordan, 2021) and compare held-out Brier loss prospectively against a **training-frozen reference baseline** $\mathrm{BS}\_{\mathrm{OOF}}(p\_{\mathrm{ref}})$ (treating $\mathrm{BS}\_{\mathrm{CV}}(p) < \mathrm{UNC}\_0$ strictly as a hindsight check, **Reference B**). Across seasonal regimes $e \in \mathcal{E}$, ICP tests a physical driver such as pressure deficit against a season-tied proxy such as latitude (Peters, Bühlmann & Meinshausen, 2016) using **dependence-robust or block-level invariance checks** because six-hourly fixes violate naive i.i.d. Chow $F\_S$ assumptions. Kennedy and O'Hagan discrepancy models out-of-support margins under stated smoothness priors, and Tian and Pearl bounds partially identify retrospective counterfactuals.

In *The Community and the Reserve*, that passive baseline ends. Once stewardship councils and management tie reserve releases, inspection quotas, or bonuses to published proxy scores ($\beta\_{\mathrm{proxy}}$), **decision-makers** alter targeting and enforcement while **workers, households, and communities** face pressure to adapt defensively to survive shifting rules ($\varepsilon \ne 0$). Decisions also ripple across neighboring cohorts through treatment interference (Hudgens & Halloran, 2008). Performative divergence ($\theta\_{\mathrm{PS}} \ne \theta\_{\mathrm{PO}}$) and cross-perimeter spillover ($\Theta\_{\mathrm{basin}}$) quickly dwarf passive statistical error.

### Stability is not merit

Converging under RRM certifies only a fixed point on the world that rule itself generates (or silences), never validity or welfare optimality (Perdomo et al., 2020). A rule drifting away from its validated anchor $\theta\_0$ leaves tested support behind, where discrepancy grows with $\lVert\theta\_{\mathrm{PS}} - \theta\_0\rVert$ even while recalibration looks tidy. Honest offline audits track three pairs together: debiased calibration beside gap-adjusted resolution ($\mathrm{REL}\_{\mathrm{CORP}}^{\mathrm{debiased}}, \mathrm{RES}\_{\mathrm{CORP}}^{\mathrm{debiased}}$ beside $\mathrm{BS}\_{\mathrm{OOF}}(p) < \mathrm{BS}\_{\mathrm{OOF}}(p\_{\mathrm{ref}})$), performative risk beside $\lVert\theta - \theta\_0\rVert$, and internal risk beside external perimeter load ($\Theta\_{\mathrm{basin}}$) and independent coverage checks (T3).

### When reactivity is negligible

Defenders cannot wave away feedback by running a short, pooled check. Reactivity counts as negligible **only** when all four checks clear simultaneously: (i) disaggregated subgroup, quantile, and Wasserstein shifts remain below pre-registered caps across *every* stratum (never just a pooled average hiding minority burden $B^+(f)$); (ii) observation spans **multiple policy cycles** long enough to expose delayed Lucas expectation shifts or hysteresis; (iii) a two-stage **cluster-saturation interference design** (Hudgens & Halloran, 2008) verifies cross-cluster isolation so hidden spillover cannot cancel out inside treated clusters; and (iv) external multi-list coverage (T3) confirms no cohort exited the measured archive silently. If any check crosses threshold or trips a Gate 2 intra-cycle breaker, passive Camera checks stop binding immediately.

---

## 7.6 Optimizing Inside the Dream: Extremal Goodhart in Latent Space

Picture a self-driving video-game bot trained on a normal racetrack. If you let it maximize its internal reward score without limits, it discovers a hidden wall glitch far outside the training map where the game engine hands out infinite points while the car actually tumbles into a void.

That glitch is **Extremal Goodhart** (Manheim & Garrabrant, 2018). Writing the true goal as $G(z) = \hat{M}(z) + \delta(z)$ (net of observation noise), the surrogate score equals $\hat{M}(z) = G(z) - \delta(z)$. Aim a greedy optimizer at $\hat{M}(z)$ alone and it hunts for unanchored regions where $\delta(z) \ll 0$ (massive surrogate overprediction!), including unmonitored directions in the empirical null space $\ker(P)$ (directions flattened to zero by the measurement projection $P$ so the dashboard cannot see them). Imagine $\hat{M}$ trained inside latent radius $R$ (distinct from physical reserve $R\_t$) while an absorbing ruin cliff hides just past $R$. A greedy optimizer drives $\lVert z\rVert \gg R$, trading real ruin for endlessly rising dreamed scores while Kennedy and O'Hagan uncertainty quietly reverts to its prior scale $s$.

Teams often try replacing greedy selection with a finite-temperature Boltzmann (softmax) policy. Keep two distinct penalties separate: plain **Shannon entropy regularization** merely smooths probabilities over the current action set without pulling the policy back to tested data, whereas **support-anchored KL regularization** $D\_{\mathrm{KL}}(\pi \mkern3mu\|\mkern3mu \pi\_0)$ penalizes straying from an observed reference policy $\pi\_0$. Even KL penalties are **not** distributionally robust optimization against unmodeled cliffs just past the support edge whenever surrogate optimism outpaces the penalty weight.

The real safeguard splits tuning from gating. **Gate 1** bounds $\delta(z)$ inside anchored support under validated $(s, \ell)$ and hard geometric distance caps independent of $\ell$, reverts to prior scale $s$ outside, and blocks unconstrained optimization at the support edge. Inside **Regime II**, an institution with intact vital slack may run reversible fractional minimax-regret probes ($a^\ast\_{\mathrm{MMR}}$, a cautious bounded test action) **strictly inside interference-shielded, non-hysteretic pilots** so probing does not lock in irreversible expectation shifts. Under **Regime III** irreversibility, hysteresis, or a lethal-omission impasse, Gate 1 blocks unanchored action upfront (**Reflexive Brake 2**).

---

## 7.7 The Arithmetic of the Loop, and Where It Stops Closing

### 7.7.1 Two limits of the fixed point

The exact closed-form recurrence $\theta\_t = \theta\_{\mathrm{PS}} + (\varepsilon/(1+\lambda))^t(\theta\_0 - \theta\_{\mathrm{PS}})$ exposes two clean limits in the one-dimensional linear-quadratic model.

First, hold reactivity strictly inside the contracting interior $|\varepsilon| < 1$ (so $1 - \varepsilon > 0$) and let regularization vanish ($\lambda \to 0^+$). Both $\theta\_{\mathrm{PS}}$ and $\theta\_{\mathrm{PO}}$ converge smoothly to $\mu\_0/(1 - \varepsilon)$: without shrinkage cost, retraining finds the Stackelberg optimum. For $|\varepsilon| > 1$, shrinking $\lambda \to 0^+$ crosses the wall $|\varepsilon| = 1 + \lambda$ and destroys convergence; at $|\varepsilon| = 1$, $\kappa\_{\mathrm{RRM}} < 1$ for all $\lambda > 0$ and approaches $1$ as $\lambda \to 0^+$. Under non-quadratic losses, stability and optimality diverge even without regularization.

Second, fix externally pre-registered $\lambda > 0$ and raise $\varepsilon$ from unit shift ($\varepsilon = 1$) toward the resonance pole $\varepsilon = 1 + \lambda$ (with $\mu\_0 \ne 0$). At $\varepsilon = 1$, $\theta\_{\mathrm{PO}} = 0$ while $\theta\_{\mathrm{PS}} = \mu\_0/\lambda$. As $\varepsilon \to 1 + \lambda$, $\theta\_{\mathrm{PO}}$ stays finite at $-\mu\_0/(1 + \lambda)$, whereas $|\theta\_{\mathrm{PS}}| \to \infty$ as $\kappa\_{\mathrm{RRM}} \uparrow 1^-$. Worse, reporting a tiny gap $|\theta\_{\mathrm{PS}} - \theta\_{\mathrm{PO}}|$ never proves zero reactivity when heavy $\lambda$ squashes both policies toward zero, and reporting $\varepsilon$ without externally locked $\lambda$ hides the stability denominator.

### 7.7.2 When the audit becomes the target

Why not just invent an outside audit score and push schools, hospitals, or agencies to raise *that* score? The 1990s Texas Assessment of Academic Skills (TAAS) cycle shows why turning an audit into a high-stakes target destroys the audit. High-stakes Texas TAAS scores rose sharply across the 1990s, yet independent checks against low-stakes **Texas NAEP** results by Stephen P. Klein et al. (2000) found far smaller gains overall (noting stark divergence across tested grades and subjects, rather than assuming uniform national parity), pointing to teaching narrowed to the high-stakes test and warning against trusting high-stakes series alone. Turning an audit check into the next binding incentive moves gaming straight onto the audit.

When cheap proxy movement ($x\_{\mathrm{game}}$) costs less per point than real improvement ($x\_{\mathrm{real}}$), escaping Goodhart drift requires both **low-powered incentives** (Holmström & Milgrom, 1991) and strict separation of audit from target. Public accountability still demands that scoring rules, cutoffs, and eligibility principles stay open and contestable. What stays sealed until ex-post unsealing are only the specific probe draws, paired externally with **non-disclosed multi-list capture-recapture (T3)** reaching outside the internal sampling frame so operators cannot defeat public checks or push harm onto *Not askable* groups.

Sealed audits still face a sharp **pre-registration limit**: cryptographic seals protect integrity only **from write time ($t\_{\mathrm{disp}}$) onward**. Anything omitted, reframed, or silenced *before* $t\_{\mathrm{disp}}$ locks escapes the seal! Reliable seals therefore depend upstream on the **Premise Rigging Index ($\mathrm{PRI}$)** (measuring pre-seal framing bias, omitted alternatives, and selective scope exclusion) and an unblocked frontline alarm channel active before $t\_{\mathrm{disp}}$.

### 7.7.3 When the loop has no fixed point (or stalls before ruin)

Repeated retraining converges only inside contractivity: sufficiently when $\varepsilon\_W < \gamma / \beta\_{\mathrm{joint}}$, and exactly when $|\varepsilon| < 1 + \lambda$ in the linear-quadratic mean-shift model. Outside that boundary, the loop fails cleanly:

- **Pole ($\varepsilon = 1 + \lambda$):** With $\mu\_0 \ne 0$, fixed point $\theta\_{\mathrm{PS}}$ vanishes while retraining escapes linearly; with $\mu\_0 = 0$, every $\theta$ is a fixed point (a **continuum of equilibria**) and instability hides from the gap.
- **Period-2 oscillation ($\varepsilon = -(1 + \lambda)$):** From any $\theta\_0 \ne \theta\_{\mathrm{PS}}$, iterates flip back and forth in a bounded two-step cycle indefinitely (reflecting the real-world reclassification chase seen in British monetary targeting; Goodhart, 1975, 1984).
- **Explosive divergence ($|\varepsilon| > 1 + \lambda$):** From any $\theta\_0 \ne \theta\_{\mathrm{PS}}$, $\theta\_{\mathrm{PS}}$ acts as an unstable repulsor and iterates blow up.
- **Finite-time stalling ($\kappa\_{\mathrm{RRM}} \uparrow 1^-$):** Even inside $|\varepsilon| < 1 + \lambda$, slow convergence cannot be used as an excuse to wait out harm! Gate 1 enforces a **finite-time convergence ceiling** ($t\_{\mathrm{conv}} \cdot \Delta t\_{\mathrm{cycle}} < \mathrm{TTS}\_{\mathrm{survival}} - \mathrm{TTR}\_{\mathrm{eff}}$): if predicted settling time exceeds survival headroom, retraining halts immediately rather than pleading "still converging."

Offline Gate 1 checks $\varepsilon$, $\lambda$, and $t\_{\mathrm{conv}}$ between cycles, while live **Gate 2** circuit-breakers fire strictly from **pre-sealed physical-clock thresholds and independent external register drift** (never from self-reported reactive proxies or ex-post margin aggregates!). Remember **Reflexive Brake 4**: the co-diagnostic pair $\mathcal{D}\_{\mathrm{diag}} = \bigl(M\_{\mathrm{Leontief}}, \Theta\_{\mathrm{basin}}\bigr)$ folds strictly **ex post** over completed runs and never serves as a live control law. When a Gate 1 or Gate 2 breaker trips, two disciplined moves follow:

1. **Subordinated Rule Freeze:** Pause retraining across a pre-registered window to observe unchased behavior. This pause stays permitted **only** while physical margins hold ($\mathrm{TTS}\_{\mathrm{survival}} > \mathrm{TTR}\_{\mathrm{eff}}$) and pre-sealed **independent external custody outside management command (T3/T7)** monitors harm displacement onto outsiders (audited retrospectively via $\Theta\_{\mathrm{basin}}$). It requires **funded independent liability parity** ($q \ge c$), an automatic non-self-extending **sunset** blocking perpetual freezes (**Reflexive Brake 3**), a ban on consecutive freezes or cosmetic re-anchoring loops without independent external ratification and mandatory cooldown, and attested reopening (T1) if fresh hazards appear.
2. **Objective Re-anchoring:** Whenever vital margins cannot wait out a freeze or reclassification persists, replace the gamed proxy target with an **externally verifiable physical guardrail** outside unilateral control, paired strictly with **low-powered incentives** (Holmström & Milgrom, 1991) and $q \ge c$ liability parity so the guardrail stays a safety boundary rather than a new KPI that restarts Goodhart gaming.

> **Where the model breaks in practice (Domain boundary):** Passive calibration (CORP-PAV), offline DRO balls, and ICP break once deployment directly shifts $Y$ ($\varepsilon \ne 0$) or induces interference; Chow $F\_S$ fails on autocorrelated residuals; RRM loses contractivity at $|\varepsilon| \ge 1 + \lambda$ and stalls fatally when $t\_{\mathrm{conv}} \cdot \Delta t\_{\mathrm{cycle}}$ exceeds survival headroom; plain softmax or unanchored KL fails against unmodeled cliffs; and cryptographic seals miss pre-seal framing bias ($\mathrm{PRI}$) and $\Theta\_{\mathrm{basin}}$ spillover.

> **Practice audit (no answer key):** Pick one score or metric guiding real decisions ($P\_1$). Check whether out-of-fold skill beats a training-frozen baseline across contiguous blocks, note who designed the rule versus who pays adaptation costs ($B^+(f)$), name two distinct Goodhart variants at risk ($P\_2$), and state the physical guardrail plus sunset ceiling needed if reactivity breaks contractivity ($P\_3$).

---

### Technical boundary reference

*Symbol concordance (intra-chapter disambiguation):*

| Symbol family | Role in Chapter 48 | Mandatory boundary / distinction |
| :--- | :--- | :--- |
| $\kappa\_{\mathrm{RRM}}, \kappa\_e, \kappa\_{\mathrm{prec}}$ | RRM modulus, ICP proxy coupling (§7.4), precision | Keep all three distinct |
| $\ell, \ell(y; \theta)$ | GP correlation length (§7.2.2), loss function (§7.3.1) | Separate length scale from loss |
| $\beta, \beta\_{\mathrm{joint}}, \beta\_{\mathrm{proxy}}$ | ICP causal slope, A1 Lipschitz const., proxy pressure | $\beta\_{\mathrm{joint}} = \max(1+\lambda, 1)$ in 1D quad. |
| $\theta, \theta\_0, \theta\_{\mathrm{PS}}, \theta\_{\mathrm{PO}}, \Theta\_{\mathrm{basin}}$ | Rule, anchor, stable pt., optimal pt., reception basin | $\theta$ (model) $\ne \theta$ (simulator) $\ne \Theta\_{\mathrm{basin}}$ |
| $\varepsilon, \varepsilon\_W, \epsilon\_{\mathrm{obs}}, \epsilon\_Y^{(e)}$ | Mean-shift slope, 1-Wasserstein sensitivity, obs./ICP noise | $\varepsilon \ne \varepsilon\_W$ outside location families |
| $f\_\theta, f, f\text{-div.}$ | Simulator, classifier/leverage, divergence | Distinguish from observed rate $f\_{\mathrm{obs}}$ |
| $M, \hat{M}, M\_{\mathrm{Leontief}}$ | Proxy target, latent surrogate, Triad min. | $\hat{M} = G - \delta$ (net of noise) |
| $B, B^+(f), B\_t$ | Berkson collider, qualified burden ($Y=1$), reserve | Keep all three distinct |
| $P, \mathbb{P}, P\_1/P\_2/P\_3$ | Measurement projection, probability, practice outcomes | $\ker(P)$ = unmonitored null space |
| $R, R\_t, \rho\_W, \alpha\_{\mathrm{test}}$ | Latent radius, reserve stock, DRO radius, ICP test level | $\alpha\_{\mathrm{test}} \ne$ Pareto tail $\alpha$ |
| $U\_t, \mathrm{PRI}, \delta(x), \delta\_{\mathrm{status}}$ | Upper bound reserve, Premise Rigging Index, GP disc., discount | Keep $\delta(x) \ne \delta\_{\mathrm{status}}$ |
| $\tau, \tau\_{\mathrm{tol}}, t\_{\mathrm{conv}}, \Delta t\_{\mathrm{cycle}}$ | CRPS cutoff (§7.1.2), settling tol., step count, cycle duration | $t\_{\mathrm{conv}} \cdot \Delta t\_{\mathrm{cycle}}$ has units of time |
| $S, S\_{\mathrm{epi}}/S\_{\mathrm{vital}}/S\_{\mathrm{gov}}, E, \mathcal{E}$ | ICP subset, Triad axes, env. count, env. family | $E = |\mathcal{E}|$ distinct from expectation $\mathbb{E}$ |

#### Reference A. Chow $F\_S$ invariance test, Bonferroni split, and $U\_t$ (§7.2.1)

- For candidate subset $S \subseteq \lbrace{}0, \dots, d-1\rbrace$ of cardinality $k = |S|$ (with intercept, $p\_S = k + 1$ parameters) across $E = |\mathcal{E}| \ge 2$ disjoint environments totaling $N = \sum\_{e=1}^E n\_e > E\mkern2mu p\_S$ observations: let $\mathrm{RSS}\_{\mathrm{pool}}$ be the pooled OLS residual sum of squares and $\mathrm{RSS}\_{\mathrm{sep}} = \sum\_{e=1}^E \mathrm{RSS}\_e$ the sum across separate per-environment regressions. Under i.i.d. homoskedastic Gaussian linear residuals, the exact Chow statistic is:
  $$F\_S = \frac{(\mathrm{RSS}\_{\mathrm{pool}} - \mathrm{RSS}\_{\mathrm{sep}}) / \bigl((E - 1)p\_S\bigr)}{\mathrm{RSS}\_{\mathrm{sep}} / (N - E\mkern2mu p\_S)} \sim F\bigl((E - 1)p\_S,\mkern3mu N - E\mkern2mu p\_S\bigr).$$
- Testing $F\_S$ together with $(m - 1)$ auxiliary residual mean/variance/distribution checks at level $\alpha\_{\mathrm{test}}$ each breaks coverage (for two independent checks, rejection rises to $2\alpha - \alpha^2$). Use **Bonferroni splitting** $\alpha\_{\mathrm{test}}/m$ (or valid joint permutation/union-intersection adjustment) to maintain $\mathbb{P}(\hat{S}^\ast \subseteq \mathbf{PA}(Y)) \ge 1 - \alpha\_{\mathrm{test}}$.
- When $\emptyset \in \mathcal{A}$ due to low power or collinearity, Gate 1 buffers at $U\_t$ (Filter I's upper-bound uncertainty margin from admissible parameter intervals) rather than asserting zero causal effect.

#### Reference B. CORP-PAV protocol and prospective baseline (App. A #16, §7.1)

- Forward-chaining validation requires $\ge 2$ non-empty contiguous blocks, excluding any initial warm-up block lacking prior training data and specifying an explicit monotone interpolation/clamping extension for unseen forecast values.
- $\mathrm{BS}\_{\mathrm{CV}}(p) < \mathrm{UNC}\_0$ is strictly a descriptive hindsight check against realized full-sample variance; prospective skill across stationary and shifted strata compares matched identically weighted held-out folds against training-frozen $\mathrm{BS}\_{\mathrm{OOF}}(p\_{\mathrm{ref}})$. Gap adjustment $\hat{b}\_{\mathrm{PAV}}^{\mathrm{CV}}$ conflates finite-sample overfitting with regime shift and is not an exact algebraic identity when the $\mathrm{REL}$ clamp binds.

#### Reference C. Perdomo et al. (2020) limits and Kennedy and O'Hagan scaling (App. A #17, §7.2.2, §7.3.1, §7.7)

- **1-Wasserstein vs. mean shift:** Assumption A1 requires $\varepsilon\_W < \gamma / \beta\_{\mathrm{joint}}$; for squared loss with $\lambda > 0$, $\gamma = 1 + \lambda$ and $\ell\_1$-product $\beta\_{\mathrm{joint}} = \max(1 + \lambda, 1) = 1 + \lambda$ give $\varepsilon\_W < 1$. This reduces to $|\varepsilon| < 1$ only under a location-family shift $Y \stackrel{d}{=} \mu\_0 + \varepsilon\theta + Z$; exact linear-quadratic RRM modulus $\kappa\_{\mathrm{RRM}} = |\varepsilon| L\_y / \gamma = |\varepsilon|/(1 + \lambda)$ holds via $L\_y = |\partial\_y\partial\_\theta \ell| = 1$ independent of location-family assumptions.
- **Equilibria & finite-time ceiling:** Exact recurrence $\theta\_t = \theta\_{\mathrm{PS}} + (\varepsilon/(1+\lambda))^t(\theta\_0 - \theta\_{\mathrm{PS}})$ gives geometric convergence iff $|\varepsilon| < 1 + \lambda$; linear escape at $\varepsilon = 1 + \lambda$ ($\mu\_0 \ne 0$) or equilibrium continuum ($\mu\_0 = 0$); period-2 cycle at $\varepsilon = -(1+\lambda)$ for $\theta\_0 \ne \theta\_{\mathrm{PS}}$; divergence for $|\varepsilon| > 1 + \lambda$. For externally pre-registered tolerance $\tau\_{\mathrm{tol}} > 0$ with $|\theta\_0 - \theta\_{\mathrm{PS}}| > \tau\_{\mathrm{tol}}$, steps to settle satisfy $t\_{\mathrm{conv}} = 1$ at $\kappa\_{\mathrm{RRM}} = 0$ and $t\_{\mathrm{conv}} = \lceil \ln(\tau\_{\mathrm{tol}}/|\theta\_0 - \theta\_{\mathrm{PS}}|) / \ln \kappa\_{\mathrm{RRM}} \rceil$ for $0 < \kappa\_{\mathrm{RRM}} < 1$, halting immediately if $t\_{\mathrm{conv}} \cdot \Delta t\_{\mathrm{cycle}} \ge \mathrm{TTS}\_{\mathrm{survival}} - \mathrm{TTR}\_{\mathrm{eff}}$.
- **GP density:** $\sigma\_{\mathrm{post}}(x^\ast) \to \sigma\_{\mathrm{noise}}$ requires both in-support proximity ($\lVert x^\ast - x\_{\mathrm{train}}\rVert \ll \ell$ inside hard geometric caps) *and* growing local anchor density $n\_{\mathrm{local}} \to \infty$ (low $\sigma\_{\mathrm{noise}} \ll s$ alone never rescues an unanchored point).

#### Reference D. Governance custody, Brake 1 to 4 separation, and falsifier links (§7.3.2, §7.7)

- **Custody anchors (T1, T3, T7):** T1 = attested counter-inductive reopening under fresh hazard; T3 = independent non-disclosed multi-list capture-recapture outside internal sampling logs (wired directly into $\theta\_{\mathrm{PS}}$ stability checks to catch exclusionary Barnesian silencing); T7 = independent external custody outside management command enforcing funded liability parity ($q \ge c$).
- **Reflexive Brakes & Falsifiers:** Brake 1 rejects unvalidated/overfit calibration (§7.1.1); Brake 2 blocks unanchored Regime III action upfront (§7.6); Brake 3 enforces non-self-extending sunsets and blocks cosmetic re-anchoring loops (§7.7.3); Brake 4 confines $\mathcal{D}\_{\mathrm{diag}}$ strictly to **ex-post** diagnosis while live Gate 2 interrupts fire on physical clocks/external registers. Across this chapter, **F1 to F5** remain non-dodgeable: claims of "negligible reactivity" or "still converging" cannot override multi-cycle strata shifts, T3 dropouts, or the finite-time ceiling $t\_{\mathrm{conv}} \cdot \Delta t\_{\mathrm{cycle}}$.

## Bridge

Gate 1 ($g\_{\text{ex-ante}, t}$) secures offline institutional auditing through tie-pooled CORP calibration and resolution, Bonferroni-adjusted invariant causal prediction, anchored Kennedy and O'Hagan discrepancy margins, Tian and Pearl counterfactual bounds, performative contractivity ceilings, and external coverage checks against exclusionary stability. Yet ex-ante auditing alone leaves live frontline warnings and post-event accountability unprotected. [Moral Luck, Apt Agency, and Institutional Design](49-moral-luck-apt-agency-institutions.md) completes Canonical Operator III by adding Gate 2 ($g\_{\mathrm{kairos}, t}$) for an undiscounted real-time alarm channel protecting frontline testimony and Gate 3 ($g\_{\text{ex-post}, t}$) for single-opening bitemporal vaults separating Ernest Sosa's (2007, 2015) apt agency from moral luck.
