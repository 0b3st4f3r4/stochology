# Underdetermination, Partial Identification, and Severe Testing

<figure class="stoch-figure stoch-logo-figure">
  <svg xmlns="http://www.w3.org/2000/svg" width="800" height="132" viewBox="0 0 800 132" fill="none" role="img" aria-label="Stochology CH44 · EPISTEMIC — Underdetermination, Partial Identification, and Severe Testing">
  <defs>
    <linearGradient id="ch44-ring" x1="2" y1="78" x2="386" y2="78" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="var(--logo-green, #10b981)"/>
      <stop offset="38%" stop-color="var(--logo-blue, #2563eb)"/>
      <stop offset="68%" stop-color="var(--logo-gold, #f59e0b)"/>
      <stop offset="100%" stop-color="var(--logo-crimson, #e11d48)"/>
    </linearGradient>
    <radialGradient id="ch44-glow" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#38bdf8" stop-opacity="0.24"/>
      <stop offset="48%" stop-color="#2563eb" stop-opacity="0.14"/>
      <stop offset="80%" stop-color="#e11d48" stop-opacity="0.08"/>
      <stop offset="100%" stop-color="#090e1a" stop-opacity="0"/>
    </radialGradient>
    <linearGradient id="ch44-triad-stroke" x1="18" y1="24" x2="110" y2="104" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="var(--logo-blue, #2563eb)" stop-opacity="0.85"/>
      <stop offset="50%" stop-color="var(--logo-gold, #f59e0b)" stop-opacity="0.90"/>
      <stop offset="100%" stop-color="var(--logo-crimson, #e11d48)" stop-opacity="0.85"/>
    </linearGradient>
    <linearGradient id="ch44-fill" x1="22" y1="30" x2="106" y2="98" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="var(--logo-green, #10b981)" stop-opacity="0.26"/>
      <stop offset="48%" stop-color="var(--logo-blue, #2563eb)" stop-opacity="0.28"/>
      <stop offset="100%" stop-color="var(--logo-crimson, #e11d48)" stop-opacity="0.26"/>
    </linearGradient>
    <linearGradient id="ch44-ink-curve" x1="20" y1="66" x2="108" y2="66" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="var(--logo-ink, #0f172a)"/>
      <stop offset="50%" stop-color="var(--logo-sub, #1d4ed8)"/>
      <stop offset="100%" stop-color="var(--logo-ink, #0f172a)"/>
    </linearGradient>
    <radialGradient id="ch44-pupil" cx="45%" cy="42%" r="58%">
      <stop offset="0%" stop-color="#020617"/>
      <stop offset="68%" stop-color="#0f172a"/>
      <stop offset="100%" stop-color="#475569"/>
    </radialGradient>
    <linearGradient id="ch44-gold-mira" x1="54" y1="48" x2="84" y2="82" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#ffffff"/>
      <stop offset="45%" stop-color="#cbd5e1"/>
      <stop offset="100%" stop-color="#94a3b8"/>
    </linearGradient>
    <radialGradient id="ch44-gold-core" cx="38%" cy="35%" r="65%">
      <stop offset="0%" stop-color="#ffffff"/>
      <stop offset="35%" stop-color="#e2e8f0"/>
      <stop offset="100%" stop-color="#94a3b8"/>
    </radialGradient>
    <radialGradient id="ch44-node-well" cx="38%" cy="35%" r="65%">
      <stop offset="0%" stop-color="var(--logo-well-hi, var(--elevated-bg, #ffffff))"/>
      <stop offset="100%" stop-color="var(--logo-node-bg, #e2e8f0)"/>
    </radialGradient>
    <linearGradient id="ch44-ring-epi" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#7dd3fc"/>
      <stop offset="50%" stop-color="#2563eb"/>
      <stop offset="100%" stop-color="#1e3a8a"/>
    </linearGradient>
    <radialGradient id="ch44-core-epi" cx="35%" cy="35%" r="65%">
      <stop offset="0%" stop-color="#bae6fd"/>
      <stop offset="45%" stop-color="#3b82f6"/>
      <stop offset="100%" stop-color="#1d4ed8"/>
    </radialGradient>
    <linearGradient id="ch44-ring-vital" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#6ee7b7"/>
      <stop offset="50%" stop-color="#10b981"/>
      <stop offset="100%" stop-color="#065f46"/>
    </linearGradient>
    <radialGradient id="ch44-core-vital" cx="35%" cy="35%" r="65%">
      <stop offset="0%" stop-color="#a7f3d0"/>
      <stop offset="45%" stop-color="#10b981"/>
      <stop offset="100%" stop-color="#047857"/>
    </radialGradient>
    <linearGradient id="ch44-ring-gov" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#fda4af"/>
      <stop offset="50%" stop-color="#e11d48"/>
      <stop offset="100%" stop-color="#881337"/>
    </linearGradient>
    <radialGradient id="ch44-core-gov" cx="35%" cy="35%" r="65%">
      <stop offset="0%" stop-color="#fecdd3"/>
      <stop offset="45%" stop-color="#f43f5e"/>
      <stop offset="100%" stop-color="#be123c"/>
    </radialGradient>
  </defs>
  <g>
    <circle cx="64" cy="66" r="48" fill="url(#ch44-glow)"/>
    <circle cx="64" cy="66" r="42" stroke="var(--logo-ticks, #64748b)" stroke-width="1.2" stroke-dasharray="3 3" stroke-opacity="0.45"/>
    <rect x="20" y="52" width="88" height="28" rx="4" fill="var(--logo-blue, #2563eb)" fill-opacity="0.16" stroke="var(--logo-blue, #2563eb)" stroke-width="2.0" stroke-dasharray="4 2.5"/>
    <rect x="40" y="46" width="48" height="40" rx="4" fill="var(--logo-green, #10b981)" fill-opacity="0.22" stroke="var(--logo-green, #10b981)" stroke-width="2.6"/>
    <circle cx="20" cy="66" r="6.6" fill="url(#ch44-node-well)" stroke="url(#ch44-ring-epi)" stroke-width="2.4"/>
    <circle cx="20" cy="66" r="2.8" fill="url(#ch44-core-epi)"/>
    <circle cx="108" cy="66" r="6.6" fill="url(#ch44-node-well)" stroke="url(#ch44-ring-gov)" stroke-width="2.4"/>
    <circle cx="108" cy="66" r="2.8" fill="url(#ch44-core-gov)"/>
    <g>
      <circle cx="64.00" cy="66.00" r="6.90" fill="url(#ch44-gold-core)"/>
      <circle cx="64.00" cy="66.00" r="3.84" fill="url(#ch44-gold-mira)" stroke="#334155" stroke-width="0.96"/>
      <circle cx="64.00" cy="66.00" r="2.10" fill="url(#ch44-pupil)"/>
      <circle cx="62.80" cy="64.80" r="0.96" fill="#ffffff"/>
      <circle cx="65.14" cy="67.14" r="0.42" fill="#ffffff" fill-opacity="0.72"/>
    </g>
  </g>
  <g transform="translate(148, 0)">
    <text x="2" y="27" fill="var(--logo-sub, #1d4ed8)" font-family="ui-monospace, 'Cascadia Code', monospace" font-size="10.5" font-weight="700" letter-spacing="1.2">PART IV · THE FRAMEWORK</text>
    <text x="498" y="27" text-anchor="end" fill="var(--logo-meta, #475569)" font-family="ui-monospace, 'Cascadia Code', monospace" font-size="10.5" font-weight="700" letter-spacing="1.0">CH44 · EPISTEMIC</text>
    <text x="0" y="59" fill="var(--logo-ink, #0f172a)" font-family="system-ui, -apple-system, 'Segoe UI', Roboto, sans-serif" font-size="16.1" font-weight="800" letter-spacing="0.70">UNDERDETERMINATION, PARTIAL IDENTIFICATION, AND SEVERE TESTING</text>
    <line x1="2" y1="78" x2="384" y2="78" stroke="url(#ch44-ring)" stroke-width="1.6" stroke-opacity="0.82"/>
    <circle cx="400" cy="78" r="3.8" fill="var(--logo-node-bg, #e2e8f0)" stroke="var(--logo-blue, #2563eb)" stroke-width="2.0"/>
    <circle cx="400" cy="78" r="1.6" fill="var(--logo-blue, #2563eb)"/>
    <circle cx="415" cy="78" r="6.2" stroke="var(--logo-gold, #f59e0b)" stroke-width="1.5" stroke-dasharray="2.2 1.6"/>
    <circle cx="415" cy="78" r="4.0" fill="var(--logo-node-bg, #e2e8f0)" stroke="var(--logo-blue, #2563eb)" stroke-width="2.2"/>
    <circle cx="415" cy="78" r="1.8" fill="var(--logo-gold, #f59e0b)"/>
    <circle cx="430" cy="78" r="3.8" fill="var(--logo-node-bg, #e2e8f0)" stroke="var(--logo-blue, #2563eb)" stroke-width="2.0"/>
    <circle cx="430" cy="78" r="1.6" fill="var(--logo-blue, #2563eb)"/>
    <circle cx="445" cy="78" r="2.0" fill="var(--logo-ticks, #64748b)" fill-opacity="0.42"/>
    <circle cx="460" cy="78" r="2.0" fill="var(--logo-ticks, #64748b)" fill-opacity="0.42"/>
    <circle cx="475" cy="78" r="2.0" fill="var(--logo-ticks, #64748b)" fill-opacity="0.42"/>
    <circle cx="490" cy="78" r="2.0" fill="var(--logo-ticks, #64748b)" fill-opacity="0.42"/>
    <text x="2" y="104" fill="var(--logo-meta, #475569)" font-family="ui-monospace, 'Cascadia Code', monospace" font-size="10.8" font-weight="600" letter-spacing="0.65">LALONDE BENCHMARK · MANSKI AND LEE ATE BOUNDS · PETERSON AND VILLE E-PROCESS</text>
  </g>
  </svg>
</figure>

## By the end of this chapter you can

1. **Recognize in practice ($P\_1$):** Separate structural underdetermination (attrition, competing-risks censoring, and *Not askable* exclusions in *The Community and the Reserve*) from finite-sample noise so missing households are never averaged away as missing completely at random (`MCAR`).
2. **Audit the record ($P\_2$):** Derive Manski worst-case bounds $[\Delta\_L, \Delta\_U]$, Lee trimming bounds ($q$), and Peterson survival bounds, pair Imbens-Manski parameter intervals $[L\_{\mathrm{IM}}, U\_{\mathrm{IM}}]$ with Mayo's severity ($L\_{\mathrm{IM}} > \mu\_0 + \delta\_{\min}$), and verify anytime-valid *e*-processes ($E\_t^{\mathrm{adj}}$ and $R\_{\mathrm{Lakatos}}$) under pre-declared budget $K\_{\max}$.
3. **Declare the boundary ($P\_3$):** Route avoidable-loss bounds $[L\_t, U\_t]$ across Regimes I to III, distinguish physical limits $[y\_{\min}, y\_{\max}]$ from contractual payer caps ($X \wedge K$), and initiate attested counter-inductive reopening ($\mathcal{F}\_t \subsetneq \mathcal{F}\_{t+1}^\ast$) when non-refutable premises rest on unverified assumptions or unbounded tails destroy finite informativeness (producing valid unbounded identified sets rather than malformed intervals).

After a flood shift in *The Community and the Reserve* ($P\_1$), relief crews return with peripheral households missing from the log: families evacuated uncounted, and the hardest-hit ward stopped reporting mid-week. Can a steward safely treat the missing households as a mirror of the observed roster, or how should Guard Site $T\_2$ bound what the archive leaves underdetermined?

**Underdetermination** means the recorded numbers allow multiple competing world stories without contradicting a single observation. Inside **Mediating Filter I · Axis 1 ($S\_{\mathrm{epi}}$: Epistemic Margin)**, **Guard Site $T\_2$** (*Test for severity*, Archive $P\_2 \to$ World $P\_1$) follows pre-draw framing at $T\_1$ ([Chapter 43](43-inquiry-openness-multiverse.md)). Here **Tension 2** pairs underdetermination, auxiliary hypotheses, and unconceived alternatives (Duhem, 1906; Quine, 1951; Stanford, 2006) with severe sequential testing and partial identification (Ville, 1939; Popper, 1959; Lakatos, 1970; Peterson, 1976; Manski, 1990, 2003; Imbens & Manski, 2004; Lee, 2009; Mayo, 2018; Ramdas et al., 2023).

Treating unrecorded households as **missing completely at random** (`MCAR`) and plugging in the raw observed mean $\bar{O}\_t$ triggers **Collapse Proposition 1 (*Blind Undersizing*; [Chapter 41](41-the-triad-and-the-minimum.md) §3; [Chapter 42](42-sequential-loop-naive-agent.md))**. **Canonical Operator I** rejects unverified point guesses and quarantines broken intervals ($L\_t > U\_t$ or non-finite values) as `Unparsable`, applying Manski's **Law of Decreasing Credibility** ([Chapter 35](35-inference-and-evidence.md) §4). **Reflexive Brake 1** pairs $T\_2$ with pre-committed rejection rules sized for bounded human attention ([Chapter 50](50-methodological-families-reflexivity.md) §9.3), while $M\_{\mathrm{Leontief}}$ and $\mathcal{D}\_{\mathrm{diag}}$ stay strictly ex-post diagnostics.

*Notation cue:* High-risk symbol collisions ($R$/$R\_t$/$R\_{\mathrm{Lakatos}}$, $K$/$K\_{\max}$, $\alpha\_{\mathrm{test}}$/$\alpha$, $\tau$/$\tau\_{\mathrm{dec}}$, $n$/$N$, $T\_{\mathrm{fail}}$/$T\_1 \dots T\_7$, and $\eta\_{\mathrm{mit}}$/$\eta\_{\mathrm{enf}}$) are glossed inline and tabulated in the Symbol concordance table below.

---

## 3.1 Anytime-Valid Betting Martingales ($e$-Processes) and Lakatos's Shift Ratio

Standard fixed-horizon $p$-values break down as soon as teams peek at incoming data or stop an audit early. Anytime-valid *e*-processes fix that flaw by framing statistical testing as a fair sequential bet against a null model (Ville, 1939; Shafer, 2021; Ramdas et al., 2023; Grünwald et al., 2024).

An audit log unfolds as a sequence of shifts. At each shift $i$, for each candidate parameter $\theta$ with null family $\mathcal{P}\_0(\theta)$, an analyst stakes current evidence wealth on a non-negative multiplier $e\_i(\theta) \ge 0$. Under any law $P \in \mathcal{P}\_0(\theta)$ in the null story, given the past history $\mathcal{F}\_{i-1}$, that multiplier cannot grow in expectation: $\sup\_{P \in \mathcal{P}\_0(\theta)}\mathbb{E}\_P[e\_i(\theta) \mid \mathcal{F}\_{i-1}] \le 1$. Cumulative evidence wealth $E\_t(\theta) = \prod\_{i=1}^t e\_i(\theta)$ starts at $E\_0(\theta) = 1$ and forms a **test supermartingale**, which simply means a fair-or-unfavorable betting account that tends to shrink or stay flat whenever the null model is right. Because the game is never stacked in your favor under the null, **Ville's Inequality** guarantees $\sup\_{P \in \mathcal{P}\_0(\theta)} P(\sup\_{t \ge 0} E\_t(\theta) \ge 1/\alpha\_{\mathrm{test}}) \le \alpha\_{\mathrm{test}}$ at every **stopping time** $\tau$ (any rule for deciding when to pause or stop based solely on information already recorded up to shift $\tau$, never peeking at future shifts, yielding $\sup\_{P \in \mathcal{P}\_0(\theta)}\mathbb{E}\_P[E\_\tau(\theta)] \le 1$). Inverting that bar builds the **time-uniform confidence sequence** $\lbrace \theta : E\_t(\theta) < 1/\alpha\_{\mathrm{test}} \rbrace$ at error tolerance $\alpha\_{\mathrm{test}} \in (0, 1)$, so you may look at every shift without cheating (Howard et al., 2021). Symbolically across shifts:

| Shift $t$ | $0$ | $1$ | $2$ | $3$ |
| :--- | :---: | :---: | :---: | :---: |
| Multiplier $e\_t$ | start | $e\_1$ | $e\_2$ | $e\_3$ |
| Cumulative Wealth $E\_t$ | $1$ | $e\_1$ | $e\_1 e\_2$ | $E\_3 = e\_1 e\_2 e\_3 \ge 1/\alpha\_{\mathrm{test}}$ (Stop & reject) |

How should sequential hypothesis testing budget pre-specified refinements without inviting *post-hoc* rescue tricks? Imre Lakatos (1970) separated **progressive** research programs from **degenerating** ones by checking whether auxiliary patches predict novel, **independently corroborated** facts rather than inventing content-decreasing linguistic reinterpretations. The statistical multiplicity guard stays distinct from that semantic criterion. It caps auxiliary refinements at a finite budget $K\_{\max} \in \mathbb{N}\_0$ declared at $t = 0$, indexes branch-specific wealth processes $E\_t^{(j)}$ ($j = 0, \dots, K\_{\max}$) adapted to a **common information filtration** $(\mathcal{F}\_t)$ and conditionally valid under each branch's null $H\_{0,j}$, and splits initial wealth $E\_0 = 1$ uniformly across the baseline ($j = 0$) and its $K\_{\max}$ pre-listed variants:

$$E\_t^{\mathrm{adj}} = \frac{1}{1 + K\_{\max}} \sum\_{j=0}^{K\_{\max}} E\_t^{(j)}, \qquad R\_{\mathrm{Lakatos}}\bigl(E\_t^{(j)}, K\_{\max}\bigr) = \frac{E\_t^{(j)}}{1 + K\_{\max}}$$

Keep those two diluted objects cleanly apart:

- **Global mixture $E\_t^{\mathrm{adj}}$:** Remains a valid anytime $e$-process under the **intersection null** $H\_0 = \bigcap\_{j=0}^{K\_{\max}} H\_{0,j}$ whenever all pre-funded branches $E\_t^{(j)}$ share that common filtration $(\mathcal{F}\_t)$ and are valid under that same true null distribution $P$ (requiring Spanos 2021 statistical adequacy or assumption-lean validity across all branches, because misspecifying even one branch can invalidate the mixture).
- **Per-branch diluted ratio $R\_{\mathrm{Lakatos}}(E\_t^{(j)}, K\_{\max})$:** Comparing each $E\_t^{(j)}/(1 + K\_{\max})$ against $1/\alpha\_{\mathrm{test}}$ ([Appendix A](appendix-a-mathematics.md) #4) enforces a uniform union bound that controls anytime **family-wise error rate** ($\mathrm{FWER} \le \alpha\_{\mathrm{test}}$, the chance of triggering even one false alarm across all $1 + K\_{\max}$ pre-listed branches) across potentially distinct branch nulls $H\_{0,j}$. Notice their common limit: dividing by $1 + K\_{\max}$ never establishes Lakatosian empirical progressiveness (which still requires excess empirical content and independent corroboration) and never prevents **event-algebra contraction** (silently dropping outcomes or subpopulations from $\mathcal{F}\_t$ so inconvenient cases vanish from the ledger) on its own. Monotone information custody ($\mathcal{F}\_t \subseteq \mathcal{F}\_{t+1}$) must be paired with locking pre-specified event definitions and inclusion rules so subpopulations cannot be silently narrowed without reopening.

By contrast, inventing adaptive tweaks along the way after peeking (say, assigning dynamic weights $(1 + j)^{-1}$ across steps $j = 0, \dots, K\_{\mathrm{tweak}}$) produces a harmonic sum $H\_{K\_{\mathrm{tweak}}+1} = \sum\_{j=0}^{K\_{\mathrm{tweak}}} (1 + j)^{-1} > 1$, breaking Ville's bound for every finite $K\_{\mathrm{tweak}} \ge 1$. Preserving Ville's bound requires non-negative weights summing to at most one ($\sum\_{j \ge 0} w\_j \le 1$) that are **fixed upfront before seeing data** ($\mathcal{F}\_0$-measurable, since steering weights after peeking breaks validity even if weights sum to $1$) and requires each budgeted refinement to be conditionally valid forward on post-launch observations. When a core premise truly fails, **attested counter-inductive reopening** ($\mathcal{F}\_t \subsetneq \mathcal{F}\_{t+1}^\ast$; Lakatos, 1970; Feyerabend, 1970; *anagnórisis*, the open recognition that a framing premise broke) retires the falsified premise openly under `CounterInductiveReopen` quarantine ([Appendix B.1](appendix-b-architecture-verification.md#b1-the-grammar-of-aim--syntax-layer-and-acceptance-predicate)) while keeping full diagnostic memory, and initiates a **fresh out-of-sample *e*-process** from $E\_0^{\mathrm{new}} = 1$ on newly sealed data with multipliers conditionally valid given the reopening history; such an unbudgeted reset controls Type I error per reopened epoch rather than across repeated epochs.

---

## 3.2 Non-Parametric Partial Identification: Manski, Imbens-Manski, Lee, and Peterson

Instead of fabricating missingness assumptions to force a crisp point estimate, **Canonical Operator I** computes **sharp non-parametric bounds**. Each estimator below isolates what the archive proves on its own from what hinges on untestable guesses.

### Manski (1990, 2003) Two-Arm ATE Bounds Under Attrition vs. Observational Selection

Rather than inventing missingness assumptions for an Average Treatment Effect ($\mathrm{ATE} = \mathbb{E}[Y(1)] - \mathbb{E}[Y(0)]$), Manski bounds unknown missing outcomes using known physical support limits $[y\_{\min}, y\_{\max}]$ ($y\_{\min} \le y\_{\max}$).

Assume **marginal randomized or unconfounded treatment assignment** $D \in \lbrace 0, 1 \rbrace$ ($D \perp (Y(1), Y(0))$, meaning receiving help or control is statistically unrelated to a household's potential outcome, just like a fair coin flip) with **overlap** $0 < \mathbb{P}(D = 1) < 1$ (every group has a positive chance of entering either arm). When assignment is unconfounded only inside covariate groups ($D \perp (Y(1), Y(0)) \mid X\_{\mathrm{cov}}$ with conditional positivity $0 < \mathbb{P}(D = 1 \mid X\_{\mathrm{cov}}) < 1$), compute the arm bounds inside each covariate stratum $X\_{\mathrm{cov}} = x\_{\mathrm{cov}}$ first and integrate over $\mathbb{P}(X\_{\mathrm{cov}})$ rather than pooling confounded groups directly. Let $R \in \lbrace 0, 1 \rbrace$ record whether a household is observed (distinct from physical reserve $R\_t$), with arm retention share $p\_{\mathrm{obs}, d} = \mathbb{P}(R = 1 \mid D = d) \in [0, 1]$ and **population** observed-arm mean $\bar{Y}\_{\mathrm{obs}, d} := \mathbb{E}[Y \mid R = 1, D = d]$ for $p\_{\mathrm{obs}, d} > 0$ (using convention $p\_{\mathrm{obs}, d}\bar{Y}\_{\mathrm{obs}, d} := \mathbb{E}[R\mkern1mu Y \mid D = d] = 0$ at $p\_{\mathrm{obs}, d} = 0$, distinct from finite-sample estimates $[\hat{\theta}\_L, \hat{\theta}\_U]$ below). Assuming **causal consistency (`SUTVA`)**, so each recorded household outcome matches the potential outcome of its own assigned arm ($Y = Y(D)$ whenever $R = 1$, with no unmodeled cross-household interference), conditioning on assigned arm $D = d$ via independence and the Law of Total Expectation splits each arm's true mean into an observed part and a missing part:
$$\mathbb{E}[Y(d)] = \mathbb{E}[Y(d) \mid D = d] = \mathbb{E}[R\mkern1mu Y \mid D = d] + \mathbb{E}[(1 - R)\mkern1mu Y(d) \mid D = d],$$
which for interior retention $p\_{\mathrm{obs}, d} \in (0, 1)$ equals $p\_{\mathrm{obs}, d}\mkern3mu\bar{Y}\_{\mathrm{obs}, d} + (1 - p\_{\mathrm{obs}, d})\mkern3mu\mathbb{E}[Y(d) \mid R = 0, D = d]$ (avoiding probability-zero conditioning at $p\_{\mathrm{obs}, d} \in \lbrace 0, 1 \rbrace$).

Read directly, the true arm average equals the observed average weighted by the fraction recorded, plus whatever the unseen fraction averaged weighted by the missing share $1 - p\_{\mathrm{obs}, d}$. Substituting the physical minimum $y\_{\min}$ and maximum $y\_{\max}$ in for the unseen outcomes inside $\mathbb{E}[(1 - R)Y(d) \mid D = d]$ gives Manski's sharp single-arm bounds $L\_{\mathrm{M}}(d)$ and $U\_{\mathrm{M}}(d)$:
$$\begin{aligned}
L\_{\mathrm{M}}(d) &= p\_{\mathrm{obs}, d}\mkern3mu\bar{Y}\_{\mathrm{obs}, d} + (1 - p\_{\mathrm{obs}, d})\mkern3mu y\_{\min}, \\\\
U\_{\mathrm{M}}(d) &= p\_{\mathrm{obs}, d}\mkern3mu\bar{Y}\_{\mathrm{obs}, d} + (1 - p\_{\mathrm{obs}, d})\mkern3mu y\_{\max}
\end{aligned}$$

To bound $\mathrm{ATE} = \mathbb{E}[Y(1)] - \mathbb{E}[Y(0)]$, cross-subtract opposite extremes across arms to build $[\Delta\_L, \Delta\_U]$:
$$\Delta\_L = L\_{\mathrm{M}}(1) - U\_{\mathrm{M}}(0), \qquad \Delta\_U = U\_{\mathrm{M}}(1) - L\_{\mathrm{M}}(0)$$

The worst-case lower bound pairs the lowest plausible treated outcome with the highest plausible control outcome, and the upper bound flips the pair. Subtracting $\Delta\_L$ from $\Delta\_U$ yields the **identification width** $\Delta\_{\mathrm{id}}$:
$$\Delta\_{\mathrm{id}} = \Delta\_U - \Delta\_L = (y\_{\max} - y\_{\min})\bigl[(1 - p\_{\mathrm{obs}, 1}) + (1 - p\_{\mathrm{obs}, 0})\bigr]$$

Because $\Delta\_{\mathrm{id}}$ measures **structural underdetermination**, under fixed positive missingness ($p\_{\mathrm{obs}, 1} < 1$ or $p\_{\mathrm{obs}, 0} < 1$) it stays constant as sample count $n \to \infty$ rather than shrinking with larger surveys. Separately, in an observational study without randomization or unconfoundedness, even complete reporting ($R \equiv 1$) with treated share $p = \mathbb{P}(D = 1) \in (0, 1)$ leaves counterfactual share $1 - p$ unobserved for $Y(1)$ and share $p$ unobserved for $Y(0)$, fixing Manski's (1990) no-assumption ATE width at $\bigl[(1 - p) + p\bigr](y\_{\max} - y\_{\min}) = y\_{\max} - y\_{\min}$. Notice also an essential operational scope rule ([Appendix A](appendix-a-mathematics.md) #5): because $[\Delta\_L, \Delta\_U]$ bounds a pooled population $\mathrm{ATE}$, it cannot certify site-specific physical floor clearance or substitute for per-site counterfactual bounds.

### David S. Lee's (2009) Sharp Trimming Bounds Under Differential Attrition

When treatment keeps more households in a relief registry than control, can we narrow wide worst-case bounds without parametric guesses? Lee's (2009) bounds do so by targeting only the *always-observed* core subgroup $\lbrace R(1) = R(0) = 1 \rbrace$ and trimming the excess survivors off the larger arm's highest or lowest tails.

Assume unconfounded assignment ($D \perp (Y(1), Y(0), R(1), R(0))$) with causal consistency (`SUTVA`, $R = R(D)$ and $Y = Y(D)$ when $R = 1$) and overlap $0 < \mathbb{P}(D = 1) < 1$ (or conditionally within strata $X\_{\mathrm{cov}} = x\_{\mathrm{cov}}$ with $0 < \mathbb{P}(D = 1 \mid X\_{\mathrm{cov}}) < 1$, integrating stratum-specific Lee bounds over $\mathbb{P}(X\_{\mathrm{cov}} \mid R(1) = R(0) = 1)$ by weighting $\mathbb{P}(X\_{\mathrm{cov}})$ proportionally to conditional control retention $p\_{\mathrm{obs}, 0}(X\_{\mathrm{cov}})$ across strata with $p\_{\mathrm{obs}, 0}(X\_{\mathrm{cov}}) > 0$) and **monotone retention** ($R(1) \ge R(0)$ almost surely, so aid never pushes out a household that would have reported under control). Require **strictly positive retention in both arms** ($p\_{\mathrm{obs}, 1} \ge p\_{\mathrm{obs}, 0} > 0$), a continuous treated outcome distribution (preventing discrete quantile-boundary ties, with positive density at trimming quantiles $y\_q, y\_{1-q}$ for standard asymptotic normal variance), and finite conditional means ($\mathbb{E}[\lvert Y(d)\rvert \mid R(d) = 1] < \infty$, corresponding to Pareto $\alpha > 1$, with $\alpha > 2$ needed for finite variance).

How does Lee's trimming formula follow in two steps? Because $R(1) \ge R(0)$ almost surely, every household that reports under control also reports under treatment ($\lbrace R(0) = 1 \rbrace = \lbrace R(1) = R(0) = 1 \rbrace$), so the *always-observed* core accounts for fraction $1 - q = \mathbb{P}(R(0) = 1)/\mathbb{P}(R(1) = 1) = p\_{\mathrm{obs}, 0}/p\_{\mathrm{obs}, 1}$ of all reporting treated households, leaving excess treated retention share:
$$q = 1 - \frac{p\_{\mathrm{obs}, 0}}{p\_{\mathrm{obs}, 1}} = \frac{p\_{\mathrm{obs}, 1} - p\_{\mathrm{obs}, 0}}{p\_{\mathrm{obs}, 1}} \in [0, 1).$$
Letting $y\_q$ and $y\_{1-q}$ denote the $q$-th and $(1 - q)$-th quantiles of observed treated outcomes ($Y \mid D = 1, R = 1$), dropping the **highest** $q$-share leaves the worst-case lower treated mean, and dropping the **lowest** $q$-share leaves the best-case upper treated mean. Subtracting the observed control mean yields sharp bounds $[L\_{\mathrm{Lee}}, U\_{\mathrm{Lee}}]$ for the average effect on the *always-observed* subgroup $\lbrace R(1) = R(0) = 1 \rbrace$ (Lee, 2009):
$$L\_{\mathrm{Lee}} = \mathbb{E}[Y \mid D = 1, R = 1, Y \le y\_{1-q}] - \mathbb{E}[Y \mid D = 0, R = 1], \qquad U\_{\mathrm{Lee}} = \mathbb{E}[Y \mid D = 1, R = 1, Y \ge y\_q] - \mathbb{E}[Y \mid D = 0, R = 1].$$

Unlike Manski bounds, Lee bounds require no bounded support $[y\_{\min}, y\_{\max}]$. When retention matches across arms ($q = 0$, $p\_{\mathrm{obs}, 1} = p\_{\mathrm{obs}, 0} = p\_{\mathrm{obs}} > 0$), Lee bounds collapse to a point on the always-observed group, whereas Manski's population bounds on non-degenerate support ($y\_{\max} > y\_{\min}$) keep positive width $2(1 - p\_{\mathrm{obs}})(y\_{\max} - y\_{\min}) > 0$ whenever $p\_{\mathrm{obs}} < 1$ because Manski covers unrecorded households too; narrowing the estimand to Lee's core subgroup cannot clear a whole-population safety threshold ([Appendix A](appendix-a-mathematics.md) #5).

### Arthur V. Peterson Jr.'s (1976) Competing-Risks Net-Survival and Censoring Bounds

In clinic or infrastructure logs, records end early for two distinct reasons: **competing risks** (a different failure cause strikes first and hides whether cause $j$ would have happened later) and **right-censoring** (monitoring ends before any failure is observed). Treating either dropout group as identical to active survivors relies on independent censoring, a premise no archive can verify on its own.

Under complete follow-up with competing risks, **continuous failure times (no simultaneous ties and no rival-cause exact-time point-mass atoms at $t$)** make **Peterson's (1976)** bounds **sharp** for bracketing cause-$j$ latent net survival $S\_j(t)$ from observable crude all-cause survival $S(t)$ (surviving every cause up to $t$) and observable cumulative cause-$j$ incidence $P\_j^\ast(t)$ (failing specifically from cause $j$ first by $t$). Surviving every cause automatically requires surviving cause $j$, so $S(t) \le S\_j(t)$; meanwhile failing first from cause $j$ by $t$ implies not surviving cause $j$ to $t$, so $P\_j^\ast(t) \le 1 - S\_j(t)$. Together they lock:
$$S(t) \le S\_j(t) \le 1 - P\_j^\ast(t),$$
whereas whenever rival causes can put a discrete point-mass atom at exact time $t$ or causes can tie simultaneously, exact sharpness over $K\_{\mathrm{causes}} \ge 2$ competing causes with latent failure times $\tilde{T}\_r$, earliest failure time $T\_{\mathrm{fail}} := \min\_r \tilde{T}\_r$ (written $T$ in [Appendix A](appendix-a-mathematics.md) #31, distinct from Guard Sites $T\_1, \dots, T\_7$), failing cause set $J := \lbrace r : \tilde{T}\_r = T\_{\mathrm{fail}} \rbrace$, sole cause-$j$ incidence $P\_j^\ast(t) := \mathbb{P}(T\_{\mathrm{fail}} \le t, J = \lbrace j \rbrace)$, and cause-$j$ simultaneous-tie incidence $H\_j(t) := \mathbb{P}(T\_{\mathrm{fail}} \le t, j \in J, \lvert J \rvert \ge 2)$ (distinct from $H\_0, H\_{0,j}, H\_{K\_{\mathrm{tweak}}+1}$) tightens to:
$$S(t) + \mathbb{P}(T\_{\mathrm{fail}} = t,\ j \notin J) \le S\_j(t) \le 1 - P\_j^\ast(t) - H\_j(t) = 1 - \mathbb{P}(T\_{\mathrm{fail}} \le t,\ j \in J),$$
leaving an unidentified band of width $\mathbb{P}(T\_{\mathrm{fail}} < t,\ j \notin J)$, and specializing in the two-cause case ($K\_{\mathrm{causes}} = 2$, single rival $\ell \ne j$) to $S(t) + \mathbb{P}(T\_{\mathrm{fail}} = t,\ J = \lbrace \ell \rbrace) \le S\_j(t) \le 1 - P\_j^\ast(t) - H(t)$ with $H(t) := \mathbb{P}(T\_{\mathrm{fail}} \le t,\ J = \lbrace 1, 2 \rbrace)$ per [Appendix A](appendix-a-mathematics.md) #31. Going in the **reverse direction** for **two competing causes ($K\_{\mathrm{causes}} = 2$)** when marginals $S\_1(t)$ and $S\_2(t)$ are specified, the two-cause **Fréchet-Hoeffding** bounds bracket all-cause survival as $\max(0, S\_1(t) + S\_2(t) - 1) \le S(t) \le \min(S\_1(t), S\_2(t))$ ([Appendix A](appendix-a-mathematics.md) #7). Separately, for all-cause survival under right-censoring in a finite cohort of $n \ge 1$ units tracked up to horizon $t$, with $d(t) \ge 0$ observed failures by $t$ (distinct from treatment arm index $d$) and $c(t) \ge 0$ units **right-censored on or before $t$** ($d(t) + c(t) \le n$; units censored strictly after $t$ are already known to survive past $t$), non-parametric survival bounds $S\_{\mathrm{lower}}(t)$ and $S\_{\mathrm{upper}}(t)$ are:
$$S\_{\mathrm{lower}}(t) = 1 - \frac{d(t) + c(t)}{n}, \qquad S\_{\mathrm{upper}}(t) = 1 - \frac{d(t)}{n}$$

The lower curve assumes every early-censored unit failed immediately, while the upper curve assumes every early-censored unit survived past horizon $t$. Any routine point curve (such as naive **Kaplan-Meier estimation**, the standard product-limit survival curve that reweights remaining survivors after each dropout by assuming censored units face the same future risk as units still monitored) leans on an unverifiable independent-censoring premise.

### Imbens-Manski Interval Coverage and the Mayo-Manski Severe Boundary Bridge

Real archives combine **identification width** (missingness) with **sampling noise** (finite sample size $n$). Let $[\hat{\theta}\_L, \hat{\theta}\_U]$ estimate the population identified interval $[\theta\_L, \theta\_U]$ with estimated width $\hat{\Delta}\_{\mathrm{id}} = \hat{\theta}\_U - \hat{\theta}\_L \ge 0$ and positive **estimated endpoint standard deviations** $\hat{\sigma}\_L, \hat{\sigma}\_U > 0$ (kept distinct from standard errors $\hat{\sigma}/\sqrt{n\_{\mathrm{eff}}^{\mathrm{var}}}$), setting $\hat{\sigma}\_{\max} = \max(\hat{\sigma}\_L, \hat{\sigma}\_U) > 0$, where $n\_{\mathrm{eff}}^{\mathrm{var}} > 0$ is the design-adjusted variance-effective sample size (matching raw $n$ only under unclustered independent draws).

At error level $\alpha\_{\mathrm{test}} \in (0, 1/2)$ (distinct from Pareto tail exponent $\alpha > 0$), **Imbens & Manski (2004)** build the adaptive interval $L\_{\mathrm{IM}} = \hat{\theta}\_L - c\_{\alpha\_{\mathrm{test}}}\hat{\sigma}\_L/\sqrt{n\_{\mathrm{eff}}^{\mathrm{var}}}$ and $U\_{\mathrm{IM}} = \hat{\theta}\_U + c\_{\alpha\_{\mathrm{test}}}\hat{\sigma}\_U/\sqrt{n\_{\mathrm{eff}}^{\mathrm{var}}}$. With scaled width $\kappa\_{\mathrm{IM}} := \sqrt{n\_{\mathrm{eff}}^{\mathrm{var}}}\mkern3mu\hat{\Delta}\_{\mathrm{id}}/\hat{\sigma}\_{\max} \ge 0$, the critical cutoff $c\_{\alpha\_{\mathrm{test}}}$ solves:
$$\Phi(c\_{\alpha\_{\mathrm{test}}} + \kappa\_{\mathrm{IM}}) - \Phi(-c\_{\alpha\_{\mathrm{test}}}) = 1 - \alpha\_{\mathrm{test}}.$$
Why does one unique positive cutoff $c\_{\alpha\_{\mathrm{test}}} \in (z\_{1-\alpha\_{\mathrm{test}}}, z\_{1-\alpha\_{\mathrm{test}}/2}]$ always exist? Define $g(c) = \Phi(c + \kappa\_{\mathrm{IM}}) - \Phi(-c)$, which is continuous and strictly increasing in $c$. At the lower end $c = z\_{1-\alpha\_{\mathrm{test}}}$, $g(z\_{1-\alpha\_{\mathrm{test}}}) = \Phi(z\_{1-\alpha\_{\mathrm{test}}} + \kappa\_{\mathrm{IM}}) - \alpha\_{\mathrm{test}} < 1 - \alpha\_{\mathrm{test}}$ for every finite $\kappa\_{\mathrm{IM}} \ge 0$ (approaching $1 - \alpha\_{\mathrm{test}}$ only as $\kappa\_{\mathrm{IM}} \to \infty$); at the upper end $c = z\_{1-\alpha\_{\mathrm{test}}/2}$, $g(z\_{1-\alpha\_{\mathrm{test}}/2}) = \Phi(z\_{1-\alpha\_{\mathrm{test}}/2} + \kappa\_{\mathrm{IM}}) - \alpha\_{\mathrm{test}}/2 \ge 1 - \alpha\_{\mathrm{test}}$ (with equality iff $\kappa\_{\mathrm{IM}} = 0$). By the Intermediate Value Theorem, there is a unique root $c\_{\alpha\_{\mathrm{test}}} \in (z\_{1-\alpha\_{\mathrm{test}}}, z\_{1-\alpha\_{\mathrm{test}}/2}]$ (strictly positive since $\alpha\_{\mathrm{test}} \in (0, 1/2)$).

That adaptive cutoff delivers **pointwise asymptotic coverage of the true parameter** $\theta\_0 \in [\theta\_L, \theta\_U]$ at level $1 - \alpha\_{\mathrm{test}}$ under uniform asymptotic normality and **superefficiency regularity conditions** (requiring the estimated interval width $\hat{\Delta}\_{\mathrm{id}}$ to settle smoothly at the $\sqrt{n}$ rate without jumping discontinuously at zero). Keep that distinct from **uniform coverage of the entire identified set** $[\theta\_L, \theta\_U]$, which uses the fixed two-sided endpoints $z\_{1-\alpha\_{\mathrm{test}}/2}$. In two-arm Manski attrition on $y\_{\max} > y\_{\min}$ with positive endpoint variance, $\Delta\_{\mathrm{id}} = 0$ happens only at complete retention ($p\_{\mathrm{obs},1} = p\_{\mathrm{obs},0} = 1$), whereas general near-overlapping bounds require pre-tested intervals (Stoye, 2009) or never-empty constructions such as Stoye's (2021) $\mathrm{CI}^{\mathrm{MA}}$.

This interval bridges partial identification straight to Deborah Mayo's (2018) severe testing. Once the sampling design clears **statistical adequacy** (Spanos, 2021) at level $\alpha\_{\mathrm{test}}$ and $n\_{\mathrm{eff}}^{\mathrm{var}}$ against a pre-registered substantive harm threshold $\delta\_{\min} > 0$, a directional claim $\mu > \mu\_0$ clears the margin with severity when $L\_{\mathrm{IM}} > \mu\_0 + \delta\_{\min}$ (blocking trivial large-$n$ discrepancies near $\mu\_0$). Crucially, under valid randomization/unconfoundedness and true physical limits $[y\_{\min}, y\_{\max}]$, **internal MNAR sample attrition** ($\rho\_{R,Y} \ne 0$ among recorded vs. unrecorded eligible subjects) stays validly bracketed inside Manski's sharp bounds; what breaks severity even at high $L\_{\mathrm{IM}}$ is **unaccounted frame exclusion** (*Not askable* strata $\pi\_i \equiv 0$), unadjusted confounding, understated support ceilings $[y\_{\min}, y\_{\max}]$, or statistical model inadequacy.

### Parametric Selection Assumptions vs. the Law of Decreasing Credibility

Classical sample-selection econometrics trades wide non-parametric bounds for sharp point numbers by guessing the missing tail's shape. Framing selection as **omitted-variable bias** (distortion caused by leaving out an unobserved driver tied to both selection and outcome), Heckman (1977) proved that without assumptions on the latent outcome error $U\_1$, even the *sign* of selection bias cannot be identified. Heckman's two-stage correction obtains a point estimate by assuming unobserved errors follow a joint bivariate normal bell curve and extrapolating unobserved outcomes from that assumed tail via the **inverse Mills ratio** (a ratio calculated from the selection probability under an assumed Gaussian curve). Similarly, Ho and Rosen (2015/2016) illustrate Manski's Law of Decreasing Credibility: stronger identifying axioms erode credibility, and even mild **stochastic-dominance** assumptions (assuming one group's outcome curve sits systematically above another's at every quantile) break in **Roy (1951)** selection models (where individuals self-select into whichever sector pays more than their personal reservation threshold).

Between worst-case Manski bounds and Gaussian normality sit **distributionally robust optimization** ($\mathrm{DRO}$) ambiguity sets (Rahimian & Mehrotra, 2019). An empirical distribution $\hat{P}\_n$ from $n$ clinic records acts like a pile of logbook entries: Wasserstein sets shift small weights slightly across nearby outcomes (nudging entries within transport budget $\varepsilon\_n$), whereas $f$-divergence sets reweight only outcomes already present inside the logbook $\hat{P}\_n$ without creating unrecorded patients. Both solve $\inf\_{x \in \mathcal{X}} \sup\_{P \in \mathcal{P}} \mathbb{E}\_P[h(x, \tilde{\xi})]$ over a neighborhood around $\hat{P}\_n$ for uncertain outcome vector $\tilde{\xi} \in \Xi \subseteq \mathbb{R}^m$ (dimension $m \in \mathbb{N}$):

- **$1$-Wasserstein balls:** On closed convex support $\Xi \subseteq \mathbb{R}^m$ ($m \ne 2$), $\mathcal{B}\_{\varepsilon\_n}(\hat{P}\_n) = \lbrace Q : d\_{W\_1}(Q, \hat{P}\_n) \le \varepsilon\_n \rbrace$ (order $p = 1$ under ground norm $\Vert\cdot\Vert$) yields **tractable convex reductions** (worst-case optimization simplifying into efficiently solvable bowl-shaped problems) for losses convex in decision vector $x$ and pointwise maxima of finitely many concave or affine functions in $\tilde{\xi}$. Under super-exponential light tails ($\mathbb{E}\_P[\exp(\Vert\tilde{\xi}\Vert^a)] < \infty$ for some $a > 1$), unknown distribution-dependent constants $c\_1 \ge 1, c\_2 > 0$, confidence $1 - \beta$ with $\beta \in (0, \min(1, c\_1))$, and sample count $n \ge \log(c\_1/\beta)/c\_2$, the radius satisfies $\varepsilon\_n(\beta) = \bigl(\log(c\_1/\beta)/(c\_2 n)\bigr)^{1/\max\lbrace m, 2 \rbrace} \le 1$ (Mohajerin Esfahani & Kuhn, 2018); because $c\_1, c\_2$ are unknown, empirical Wasserstein DRO never supplies an assumption-free radius.
- **$f$-divergence balls:** $\lbrace Q \ll \hat{P}\_n : D\_f(Q \parallel \hat{P}\_n) \le \rho\_{\mathrm{div}} \rbrace$ at fixed divergence radius $\rho\_{\mathrm{div}} > 0$ with polynomial growth $f(t) \asymp t^k$ as $t \to \infty$ ($k \in (1, \infty)$, **dual exponent** $k\_\ast = k/(k - 1)$ matching the conjugate tail penalty) attain **minimax rates** (worst-case estimation error decay speed) $n^{-1/(k\_\ast \vee 2)}$ up to logarithmic factors under **bounded losses** (where $k\_\ast \vee 2 := \max(k\_\ast, 2)$; Duchi & Namkoong, 2021). Unbounded heavy-tail losses can break that guarantee (for instance, under $\chi^2$ divergence $k = 2$ and Pareto $\alpha \le 2$ losses, the population DRO objective can blow up to $+\infty$ while the empirical plug-in stays finite), and **absolute continuity** ($Q \ll \hat{P}\_n$) forces zero probability onto any outcome absent from $\hat{P}\_n$.

Empirical $\mathrm{DRO}$ leaves three structural gaps that Operators I to III must cover. First, when non-random recording shifts $\hat{P}\_n$ away from reality ($\rho\_{R,Y} \ne 0$), concentration balls around $\hat{P}\_n$ center on the wrong distribution. Second, $f$-divergence balls ($Q \ll \hat{P}\_n$) place zero weight on unrecorded groups or heavy-tail shocks outside observed records. Third, performative feedback shifts the distribution once policy deploys.

---

## 3.3 Equipping the Agent with the Epistemic Margin

In ***The Community and the Reserve***, **Canonical Operator I** translates observed clusters and known unrecorded households into avoidable-loss bounds $[L\_t, U\_t]$ in units of protective cost $C$, keeping parameter intervals $[L\_{\mathrm{IM}}, U\_{\mathrm{IM}}]$ separate for scientific claims.

Three structural regimes defeat roster attrition bounds alone and require ex-ante population denominators, physical capacity ceilings, and reporting-lag anchors to keep aggregate loss bounded in units of $C$ (otherwise $U\_t = \infty$ quarantines as `Unparsable`, forcing reopening):

1. **Not askable strata ($\pi\_i \equiv 0$):** Groups erased by eligibility rules leave zero missing-unit count on any roster and spill unrecorded harm across neighbors' reception perimeters ($\Theta\_{\mathrm{basin}}$, audited strictly ex post in $\mathcal{D}\_{\mathrm{diag}}$).
2. **Unbounded upper support vs. heavy-tail moments ($\alpha > 0$, infinite variance $\alpha \le 2$):** Unbounded upper physical support breaks Manski worst-case bounds at *every* tail exponent $\alpha > 0$, whereas infinite variance ($\alpha \le 2$, and infinite mean at $\alpha \le 1$) breaks variance-based intervals.
3. **Bitemporal right-truncation ($t\_{\mathrm{ev}} \le \tau\_{\mathrm{dec}} < t\_{\mathrm{disp}}$):** An event already occurred by decision clock $\tau\_{\mathrm{dec}}$ ($t\_{\mathrm{ev}} \le \tau\_{\mathrm{dec}}$) yet does not appear in the administrative ledger until a later availability time ($t\_{\mathrm{disp}} > \tau\_{\mathrm{dec}}$), hiding recent distress behind apparently calm current logs.

---

## 3.4 The LaLonde Benchmark and the Bounds It Supports

Robert LaLonde's (1986) evaluation of the National Supported Work (`NSW`) job-training experiment remains the classic stress test of causal identification. Comparing randomized trainees against randomized controls shows a positive earnings gain, whereas pairing those exact same treated trainees against non-experimental `CPS-1` comparison extracts flips the unadjusted difference-in-means estimate negative and sends covariate-adjusted estimates positive again. Reanalyzing those extracts, Dehejia and Wahba (1999) showed that **propensity-score** matching (estimating each worker's probability of entering training from prior history) recovered the experimental benchmark only by relying on **non-refutable conditional ignorability** (assuming trainees and comparison workers with matching recorded histories share identical counterfactual earnings) paired with **common support** (requiring overlapping background histories present in both groups, which is empirically checkable), without proving those conditions necessary.

Econometrics separates two sharply different selection settings:

- **Observational comparison frames:** `NSW` logs already record zero earnings for unemployed workers ($R \equiv 1$). For the average treatment effect on the treated ($\mathrm{ATT}$), the treated mean is directly observed while the untreated counterfactual is missing; without an untestable unconfoundedness premise, counterfactual earnings remain only partially identified with worst-case width $y\_{\max} - y\_{\min}$ under an explicit, defended finite upper bound $y\_{\max}$.
- **Randomized trials with missing outcomes:** **Lee's (2009)** trimming covers randomized trials with positive retention selection (such as wages observed only among employed *Job Corps* workers under $R(1) \ge R(0)$ and $p\_{\mathrm{obs}, 1} \ge p\_{\mathrm{obs}, 0} > 0$), bounding only the *always-employed* core subgroup. Two-arm **Manski bounds**, by contrast, cover randomized-arm attrition across $[y\_{\min}, y\_{\max}]$ for the full randomized cohort.

Dehejia and Wahba (1999) report the LaLonde/`NSW` estimates directly, while *Job Corps* figures sit in Lee (2009). Pooling mismatched observational extracts never manufactures randomized identification without an explicit, defended causal premise.

### The width is the result

Refusing unverified point guesses turns the interval $[L\_t, U\_t]$ together with its generating premise into an honest unit of account that prices ignorance instead of erasing it.

### When the bound is the decision

Under asymmetric stakes, intervals route directly through the cost-loss cutoff and the three-regime operator, logging both the threshold and the bound or minimax-regret share governing choice.

### One discipline, three instruments

Stronger assumptions shrink width while looser selection or stopping rules widen it, keeping width an auditable quantity across every filter.

---

## 3.5 The width at both ends, and the rule that arrives after the harm

### Two limits of the identification width

Under marginal randomized or unconfounded assignment ($0 < \mathbb{P}(D = 1) < 1$) on non-degenerate physical support ($y\_{\max} > y\_{\min}$), Manski width $\Delta\_{\mathrm{id}} = (y\_{\max} - y\_{\min})\bigl[(1 - p\_{\mathrm{obs},1}) + (1 - p\_{\mathrm{obs},0})\bigr]$ spans two extremes. It hits zero (point identification) only under complete reporting ($p\_{\mathrm{obs},1} = p\_{\mathrm{obs},0} = 1$) and stretches to $2(y\_{\max} - y\_{\min})$ when zero units report, scaling linearly with missing arm shares rather than sample size $n$. Meanwhile, the Imbens-Manski critical cutoff $c\_{\alpha\_{\mathrm{test}}}$ for pointwise parameter coverage slides smoothly inside $(z\_{1-\alpha\_{\mathrm{test}}}, z\_{1-\alpha\_{\mathrm{test}}/2}]$ as $\kappa\_{\mathrm{IM}} = \sqrt{n\_{\mathrm{eff}}^{\mathrm{var}}}\mkern2mu\hat{\Delta}\_{\mathrm{id}} / \hat{\sigma}\_{\max}$ grows (whereas uniform whole-set coverage of $[\theta\_L, \theta\_U]$ remains anchored at $z\_{1-\alpha\_{\mathrm{test}}/2}$).

### A rule that arrives after the harm

Keep scientific claim validation strictly separate from live operational commitment. The Mayo-Manski bridge validates an **empirical claim** when $L\_{\mathrm{IM}} > \mu\_0 + \delta\_{\min}$ under verified statistical adequacy and frame completeness. **Operational actions**, by contrast, pass the avoidable-loss interval $[L\_t, U\_t]$ ($C > 0$ total outlay) through **[Chapter 41](41-the-triad-and-the-minimum.md) §5's lexicographic per-step operator** in four strict steps.

**Steps 1 and 2 (Clocks, Emergency Precedence, Slots, and Floors):** Any active halt latch holds first (while flagging binary lethal-omission escalation in parallel). Under Step 1, independent clock tampering, active alarm corruption, or fresh calibrated clocks failing $\mathrm{TTS}\_{\mathrm{survival}} \le \mathrm{TTR}\_{\mathrm{eff}}(\mathcal{I}\_t)$ fire immediate **Regime III-B (Algedonic Halt)**; absent any `III-B` trigger, missing, expired, uncalibrated, negative, or non-finite clocks quarantine under **Regime III-A**. Inside the fenced fast-path window $\tau\_{\mathrm{fast}} < \mathrm{TTS}\_{\mathrm{survival}} < \tau\_{\mathrm{bureaucratic}}$ verified by an independent clock monitor ([Chapter 50](50-methodological-families-reflexivity.md) §9.3.3), Brake 3 evaluates $\mathrm{TTR}\_{\mathrm{eff}}^{\mathrm{fast}}(\mathcal{I}\_t)$ strictly for pre-authorized defensive buffer releases (or one-way halt latches, which never launch `Regime II`) inside active non-renewable sunset and hysteresis ($\Delta\tau\_{\mathrm{hyst}} > 0$) locks. Step 2 confirms no active alarm corruption (`III-B`), sealed guard slots, no open $T\_1$ reopening (`III-A`), and intact vital and governance floors (routing any breached vital or governance floor strictly to inward buffer restoration without harm export).

**Steps 3a and 3b (Domain Validation and Non-Authorizing Candidate Naming):** Before any interval arithmetic runs, **Step 3a** verifies $0 \le p\_{L,t} \le p\_{U,t} \le 1$, finite $C > 0$, finite $L > 0$, and $\eta\_{\mathrm{mit}} \in [0, 1]$ (with $\eta\_{\mathrm{mit}} = 0$ setting $[L\_t, U\_t] = [0, 0]$ without division; any missing, non-finite, or out-of-domain input quarantines into **Regime III-A**). Next, **Step 3b** compares $[L\_t, U\_t]$ against $C$ strictly to name a candidate branch (carrying **zero launch authority** on its own):

- **`Regime I-A` candidate (Buffered Full Commitment):** When $L\_t > C$ (or lower boundary $L\_t = C < U\_t$), protection pays across the entire interval ($a = 1$). Neither lethality nor $D\_{\mathrm{rev}}$ ever vetoes `Regime I-A`: dominated full commitment advances to Step 4 sealing even on lethal threats instead of stalling in delay.
- **`Regime I-B` candidate (Safe Abstention):** **Non-lethal** $U\_t \le C$ (including $L\_t < C = U\_t$ and exact point tie $L\_t = U\_t = C$) establishes weak net-loss dominance for waiting ($a = 0$, cost-effective rather than harmless). **Lethal** $U\_t \le C$ (a binary lethal-omission impasse) is barred from `I-B` and exits straight to **Regime III (refusal or impasse)** alongside parallel affected-party standpoint escalation across relevant exits.
- **`Regime II` candidate (Ambiguity Straddle) vs. Unconstrained Binary Benchmark:** When $L\_t < C < U\_t$ far from ruin, **Canonical Operator I** names the minimax-regret fractional probe $a^\ast\_{\mathrm{MMR}} = (U\_t - C)/(U\_t - L\_t) \in (0, 1)$ (like sending half a mobile relief team that can safely pull back, rather than an all-or-nothing bridge closure) **only** when $D\_{\mathrm{rev}}$ holds (divisible, linear, reversible, excluding `VUS`, certain irreversible harm $\pi\_{\mathrm{irrev}, i} = 1$, Belnap-Dunn `Both`, stagnant straddles, and unconfirmed *in silico* states), quantized $a^\ast\_{\mathrm{MMR}} > 0$ does not underflow to $0$, and active sunset and cumulative probe caps hold. Any straddle lacking $D\_{\mathrm{rev}}$ (indivisible, nonlinear, or irreversible), underflowing to $0$, or hitting sunset or probe-cap exhaustion exits cleanly to **unilateral probe refusal (`Regime III-A`)** (plus parallel standpoint escalation whenever a binary **lethal-omission impasse** exists). Contrast that guarded rule with the **unconstrained decision-theoretic benchmark** far from ruin for an *indivisible reversible* binary act ($a \in \lbrace 0, 1 \rbrace$, harm probability $\pi \in [\pi\_{\min}, \pi\_{\max}]$, outlay $C > 0$, mitigation efficacy $\eta\_{\mathrm{mit}} \in (0, 1]$, reversible loss $L > 0$, yielding $L\_t = \pi\_{\min}\eta\_{\mathrm{mit}} L$ and $U\_t = \pi\_{\max}\eta\_{\mathrm{mit}} L$): under $0 < C \le \eta\_{\mathrm{mit}} L$, Manski (2026) shows its worst-case regret flips at the midpoint rule comparing $(\pi\_{\min} + \pi\_{\max})/2$ against $p^\ast\_{\mathrm{CL}} = C/(\eta\_{\mathrm{mit}} L)$ (equivalently $(L\_t + U\_t)/2$ against $C$) strictly as minimax regret, never as an expected-loss dominance theorem (whereas once $C > \eta\_{\mathrm{mit}} L$, $U\_t \le \eta\_{\mathrm{mit}} L < C$ so inaction $a = 0$ dominates strictly with zero tie).

**Step 4 (Exact Candidate-Branch Non-Export Seal and Authorization):** Before **any** named Step 3b candidate executes, whether **`I-A` full commitment, `I-B` safe abstention, OR `II` exact fractional probe (or certified probe envelope)**, Step 4 verifies a fresh externally attested non-export seal $\mathcal{G}\_{\mathrm{basin}}(t) = \mathrm{attested}$ bound to that exact named branch; any missing, expired, mismatched, or wrong-branch seal quarantines cleanly into **Regime III-A (Seal Quarantine)** (or **III-B** on tampering).

Distinct from **Regime III-B (Algedonic Halt)** when survival time runs out ($\mathrm{TTS}\_{\mathrm{survival}} \le \mathrm{TTR}\_{\mathrm{eff}}$), the British bovine-spongiform-encephalopathy crisis prior to March 1996 (Phillips et al., 2000) shows the human cost of flipping proof standards backward: cheap reversible precautions waited for lower-bound certainty while irreversible harm had already spilled across reception perimeters ($\Theta\_{\mathrm{basin}}$).

### Where sharpness stops

Worst-case Manski bounds require bounded physical outcome support $[y\_{\min}, y\_{\max}]$. By contrast, Lee's (2009) trimming bounds the always-reporting subgroup $\lbrace R(1) = R(0) = 1 \rbrace$ under independent assignment ($D \perp (Y(1), Y(0), R(1), R(0))$), monotone retention ($R(1) \ge R(0)$), continuous treated outcomes, $p\_{\mathrm{obs}, 0} > 0$, and overlap $0 < \mathbb{P}(D = 1) < 1$ without requiring bounded support, requiring finite conditional expectations instead (Pareto $\alpha > 1$, and $\alpha > 2$ with positive quantile density at $y\_q, y\_{1-q}$ for variance-based normal intervals). Unbounded physical support breaks Manski worst-case bounds even with thin tails, whereas broken monotonicity invalidates trimming. Setting $[y\_{\min}, y\_{\max}]$ solely from calm past peaks creates an **anti-Gettier trap** ahead of heavy-tail ruin. Worse, mistaking a **contractual or payer cap** ($X \wedge K$, with cap limit $K > 0$ distinct from hypothesis budget $K\_{\max}$) for a physical ceiling hides the unpaid tail $(X - K)\_+$, which disappears from the archive while draining across neighbors' reception perimeters ($\Theta\_{\mathrm{basin}}$). Honest sharp bounds therefore demand declared physical ceilings above historical calm, alongside explicit width sensitivity $\partial \Delta\_{\mathrm{id}} / \partial y\_{\max} = (1 - p\_{\mathrm{obs}, 1}) + (1 - p\_{\mathrm{obs}, 0})$.

Conversely, narrow intervals do not prove truth. Following Francesca Molinari's (2020) taxonomy, **non-refutable restrictions**, such as conditional missing-at-random or conditional ignorability without **overidentifying exclusions** (extra external shocks assumed to shift treatment without directly hitting the outcome, providing testable equations sample data could contradict), can shrink an identified set to a single point without ever contradicting sample data. By contrast, **refutable restrictions** (such as **instrumental-variable exclusions**, relying on an outside push whose only path to the outcome goes through treatment) can yield an **empty identified set** when data distributions violate them globally, even while small local departures stay disguised inside a nonempty misspecified interval (separating global misspecification from finite-sample coverage breakdown under small local departures; Molinari, 2020). Pre-declared $t = 0$ variant lists pay the $(1 + K\_{\max})^{-1}$ multiplicity dilution, whereas unannounced *post-hoc* tightenings destroy anytime Type I validity. Genuine structural ***anagnórisis*** logs the refuted premise, reopens the schema counter-inductively ($\mathcal{F}\_t \subsetneq \mathcal{F}\_{t+1}^\ast$), initiates a fresh out-of-sample *e*-process on newly sealed observations, and validates the widened frame out of sample.

> **Where the model breaks in practice (Domain boundary):** Sharp Manski bounds break when physical outcome support $[y\_{\min}, y\_{\max}]$ is unbounded (even with thin tails), while heavy-tail moment failures break mean-based Lee bounds at $\alpha \le 1$ and variance-based normal intervals at $\alpha \le 2$; bounds also fail whenever payer caps ($X \wedge K$) masquerade as physical limits, or when monotone retention ($R(1) \ge R(0)$) fails for Lee trimming; meanwhile, *Not askable* strata ($\pi\_i \equiv 0$) and bitemporal right-truncation ($t\_{\mathrm{ev}} \le \tau\_{\mathrm{dec}} < t\_{\mathrm{disp}}$) leave list-attrition intervals blind to unrecorded harm spilling into $\Theta\_{\mathrm{basin}}$, while empirical DRO cannot repair selection correlation $\rho\_{R,Y} \ne 0$, off-support shocks under $Q \ll \hat{P}\_n$, unbounded heavy-tail losses in polynomial $f$-DRO, or performative feedback.

Try tracing those attrition gaps on an evaluation file you already know:

> **Practice audit (no answer key):** Take a longitudinal dataset or program evaluation with dropouts ($P\_1$): compute Manski's worst-case width $\Delta\_{\mathrm{id}}$ without imputing missing rows ($P\_2$), verify whether any stated ceiling $y\_{\max}$ is a true physical limit or an administrative cap $X \wedge K$, and log which observed failure would force a fresh out-of-sample *e*-process under attested reopening ($P\_3$).

### Technical boundary reference

*Readers following the main intuitive track can skip directly to the Bridge below; the symbol concordance and technical references here document exact model assumptions, derivations, and proof boundaries.*

#### Symbol concordance across Sections 3.1 to 3.5

| Symbol | Role in chapter | Boundary / distinction |
| :--- | :--- | :--- |
| $e\_i(\theta), E\_t(\theta), E\_t^{\mathrm{adj}}, R\_{\mathrm{Lakatos}}, K\_{\max}, K\_{\mathrm{tweak}}, \tau$ | Shift multiplier, wealth $e$-process, uniform mixture, per-branch wealth, $t=0$ budget, adaptive tweaks, stopping time (§3.1, §3.5) | $E\_t^{\mathrm{adj}}$ needs common filtration $(\mathcal{F}\_t)$ & joint adequacy on $\bigcap H\_{0,j}$; $R\_{\mathrm{Lakatos}} = E\_t^{(j)}/(1+K\_{\max})$ controls anytime $\mathrm{FWER}$; $K\_{\max} \ne$ cap $K$; $R\_{\mathrm{Lakatos}} \ne R, R\_t$; stopping $\tau \ne$ clock $\tau\_{\mathrm{dec}}$ |
| $Y(d), D, R, X\_{\mathrm{cov}}, p\_{\mathrm{obs}, d}, \bar{Y}\_{\mathrm{obs}, d}, y\_{\min}, y\_{\max}$ | Potential outcomes, arm $d \in \lbrace 0,1\rbrace$, observation indicator, covariates, arm retention, pop. obs. mean, physical limits (§3.2, §3.5) | Requires SUTVA ($R=R(D)$ for Lee and $Y=Y(D)$ under $R=1$); $p\_{\mathrm{obs}, d}\bar{Y}\_{\mathrm{obs}, d} = \mathbb{E}[R Y \mid D=d]$; $d \ne d(t)$; $X\_{\mathrm{cov}} \ne$ uncapped loss $X$ or DRO $x$; $[y\_{\min}, y\_{\max}] \ne X \wedge K$ |
| $[\Delta\_L, \Delta\_U], \Delta\_{\mathrm{id}}, q, y\_q, y\_{1-q}, [L\_{\mathrm{Lee}}, U\_{\mathrm{Lee}}]$ | Population Manski ATE bounds, width, Lee trimming share, trimming quantiles, always-observed bounds (§3.2, §3.4) | Population $\mathrm{ATE}$ bounds cannot clear per-site floors or swap estimand to Lee's stratum (App. A #5); Lee assumes $R(1)\ge R(0)$, continuity, positive quantile density, $\mathbb{E}[\lvert Y(d)\rvert \mid R(d)=1] < \infty$, $q \ne Q$ |
| $S(t), S\_j(t), P\_j^\ast(t), T\_{\mathrm{fail}}, J, H\_j(t), H(t), K\_{\mathrm{causes}}, S\_{\mathrm{lower}}(t), S\_{\mathrm{upper}}(t), d(t), c(t)$ | Crude survival, cause-$j$ net survival, sole incidence, earliest failure, cause set, tie incidences, cause count, censoring bounds, failures & $\le t$ censored (§3.2) | General $K\_{\mathrm{causes}} \ge 2$ sharp bound: $S(t) + \mathbb{P}(T\_{\mathrm{fail}}=t, j \notin J) \le S\_j(t) \le 1 - P\_j^\ast(t) - H\_j(t)$ (two-cause specialization App. A #31); Fréchet-Hoeffding is $K\_{\mathrm{causes}}=2$ reverse bound; $T\_{\mathrm{fail}} \ne T\_1 \dots T\_7$; $H\_j, H \ne H\_0, H\_{K\_{\mathrm{tweak}}+1}$; $c(t)$ counts $\le t$ censoring; $S\_j \ne S\_a$ |
| $[\hat{\theta}\_L, \hat{\theta}\_U], [L\_{\mathrm{IM}}, U\_{\mathrm{IM}}], c\_{\alpha\_{\mathrm{test}}}, \kappa\_{\mathrm{IM}}, \alpha\_{\mathrm{test}}, \alpha, n\_{\mathrm{eff}}^{\mathrm{var}}$ | Estimated set, Imbens-Manski interval, adaptive cutoff, scaled width, test level, Pareto tail, effective count (§3.2, §3.5) | $\hat{\sigma}\_L, \hat{\sigma}\_U$ are endpoint SDs (not SEs); $\alpha\_{\mathrm{test}} \in (0,1)$ (Ville) vs. $(0,1/2)$ (IM); $c\_{\alpha\_{\mathrm{test}}} \in (z\_{1-\alpha\_{\mathrm{test}}}, z\_{1-\alpha\_{\mathrm{test}}/2}]$ covers $\theta\_0$ pointwise (set uses $z\_{1-\alpha\_{\mathrm{test}}/2}$); $\kappa\_{\mathrm{IM}} \ne \kappa$; $\alpha > 0 \ne \alpha\_{\mathrm{test}}$ |
| $\varepsilon\_n, n, \Xi, m, c\_1, c\_2, D\_f, k, k\_\ast, Q, \hat{P}\_n, x$ | Wasserstein radius, DRO sample size, support, $\mathbb{R}^m$ dimension, tail constants, $f$-div, growth/dual, laws, decision (§3.2) | Convex $\Xi$, $a>1$ light tails, $c\_1 \ge 1, \beta \in (0, \min(1,c\_1))$; $f$-DRO needs bounded loss & fixed $\rho\_{\mathrm{div}}>0$; $Q \ll \hat{P}\_n$; $n \ne$ population $N$; $x \ne X, X\_{\mathrm{cov}}$; $m \ne$ Ch. 43 count |
| $[L\_t, U\_t], a^\ast\_{\mathrm{MMR}}, D\_{\mathrm{rev}}, \eta\_{\mathrm{mit}}, X \wedge K, \pi, \pi\_i, \pi\_{\mathrm{irrev}, i}, \tau\_{\mathrm{dec}}, \Theta\_{\mathrm{basin}}$ | Avoidable-loss bounds, probe, predicate, efficacy, payer cap, prior prob., inclusion vs. harm, clock, perimeter (§3.3, §3.5) | Ch. 41 §5 Steps 1 to 4 ($\mathcal{G}\_{\mathrm{basin}}(t)=\mathrm{attested}$ across `I-A`/`I-B`/`II`; lethal blocks `I-B`/`II`, never `I-A`); $\eta\_{\mathrm{mit}} \ne \eta\_{\mathrm{enf}}$; benchmark $\pi \ne \pi\_i, \pi\_{\mathrm{irrev}, i}$; $X \ne X\_{\mathrm{cov}}$; $\tau\_{\mathrm{dec}} \ne \tau$ |

#### Reference A. Sequential $e$-processes, hypothesis budgets, and attested reopening (§3.1)

- **Ville's inequality & stopping invariance (`Ville 1939`; `Shafer 2021`; `Howard et al. 2021`; `Ramdas et al. 2023`; `Grünwald et al. 2024`; [Ch. 30](30-probability-as-language.md) §4; [Ch. 35](35-inference-and-evidence.md) §3; [App. A](appendix-a-mathematics.md) #4):** Conditional supermartingale increments on $(\mathcal{F}\_t)$ deliver anytime Type I control at level $\alpha\_{\mathrm{test}} \in (0, 1)$ across arbitrary stopping times $\tau$ (formulas in §3.1 and App. A #4).
- **Pre-funded budgets vs. adaptive peeking (`Lakatos 1970`; `Feyerabend 1970`; [App. A](appendix-a-mathematics.md) #4):** Fixed $\mathcal{F}\_0$-measurable weights ($\sum\_{j \ge 0} w\_j \le 1$) over a common filtration preserve Ville's bound ($E\_t^{\mathrm{adj}}$ needs joint adequacy on $\bigcap H\_{0,j}$; $R\_{\mathrm{Lakatos}}$ controls anytime $\mathrm{FWER} \le \alpha\_{\mathrm{test}}$), whereas adaptive harmonic weights diverge ($H\_{K\_{\mathrm{tweak}}+1} > 1$). Attested reopening ($\mathcal{F}\_t \subsetneq \mathcal{F}\_{t+1}^\ast$) quarantines as `CounterInductiveReopen` ([Appendix B.1](appendix-b-architecture-verification.md#b1-the-grammar-of-aim--syntax-layer-and-acceptance-predicate)) and restarts $E\_0^{\mathrm{new}} = 1$, controlling Type I error per epoch.

#### Reference B. Non-parametric bounds, Imbens-Manski coverage, and DRO limits (§3.2 to §3.4)

- **Manski, Lee & Peterson (`Manski 1990, 2003`; `Lee 2009`; `Peterson 1976`; [Ch. 31](31-distribution-and-moment.md) §6; [Ch. 35](35-inference-and-evidence.md) §4; [App. A](appendix-a-mathematics.md) #5 to #7, §A.8 #31):** Closed-form bounds appear in §3.2 and App. A #5 to #7. Key boundaries: Manski requires SUTVA, $[y\_{\min}, y\_{\max}]$, and unconfounded assignment (else observational width $y\_{\max} - y\_{\min}$ at $R \equiv 1$; strict width $> 0$ at $p\_{\mathrm{obs}} < 1$ requires $y\_{\max} > y\_{\min}$). Lee requires $R(1) \ge R(0)$, continuous $Y(1)$ with positive density at $y\_q, y\_{1-q}$, and $\mathbb{E}[\lvert Y(d)\rvert \mid R(d)=1] < \infty$, bounding only $\lbrace R(1)=R(0)=1\rbrace$ and never substituting for population Manski bounds. Peterson's $K\_{\mathrm{causes}} \ge 2$ exact atom/tie extension and two-cause Fréchet-Hoeffding / censoring bounds appear in §3.2 and App. A #7, §A.8 #31.
- **Imbens-Manski, Mayo-Manski & DRO (`Imbens & Manski 2004`; `Stoye 2009, 2021`; `Mayo 2018`; `Spanos 2021`; `Mohajerin Esfahani & Kuhn 2018`; `Duchi & Namkoong 2021`):** On $\alpha\_{\mathrm{test}} \in (0, 1/2)$, $c\_{\alpha\_{\mathrm{test}}} \in (z\_{1-\alpha\_{\mathrm{test}}}, z\_{1-\alpha\_{\mathrm{test}}/2}]$ yields pointwise $\theta\_0$ coverage under uniform regularity (set coverage uses $z\_{1-\alpha\_{\mathrm{test}}/2}$); $L\_{\mathrm{IM}} > \mu\_0 + \delta\_{\min}$ verifies severity under adequacy and frame completeness. $1$-Wasserstein DRO (closed convex $\Xi \subseteq \mathbb{R}^m$, $m \ne 2$, $a > 1$ light tails, $c\_1 \ge 1, c\_2 > 0$, $\beta \in (0, \min(1, c\_1))$, $n \ge \log(c\_1/\beta)/c\_2$) and polynomial $f$-DRO (bounded loss, fixed $\rho\_{\mathrm{div}} > 0$, rate $n^{-1/(k\_\ast \vee 2)}$, $Q \ll \hat{P}\_n$) remain blind to $\rho\_{R,Y} \ne 0$, off-support shocks, unbounded heavy tails, and performative shifts.

#### Reference C. Guarded Regime I to III routing, support vs. payer caps, and refutability (§3.5)

- **Ch. 41 §5 routing vs. unconstrained benchmark (`Manski 2026`; `Molinari 2020`; `Phillips et al. 2000`; [Ch. 41](41-the-triad-and-the-minimum.md) §5; [Ch. 50](50-methodological-families-reflexivity.md) §9.3.3):** Full lexicographic Steps 1 to 4 appear in Ch. 41 §5 and §3.5: active halt latches hold first; `III-B` emergency halts outrank `III-A` quarantine; Brake 3 fast-path acts require independent clock monitoring, non-renewable sunset, and $\Delta\tau\_{\mathrm{hyst}} > 0$; `I-A` is never vetoed by lethality/$D\_{\mathrm{rev}}$, `I-B` admits non-lethal $U\_t \le C$ only, `II` requires $D\_{\mathrm{rev}}$ and non-underflowing $a^\ast\_{\mathrm{MMR}}$; and **Step 4 requires fresh exact-candidate $\mathcal{G}\_{\mathrm{basin}}(t) = \mathrm{attested}$ across `I-A`, `I-B`, and `II`**. Unconstrained reversible binary minimax regret compares $(\pi\_{\min}+\pi\_{\max})/2$ against $p^\ast\_{\mathrm{CL}} = C/(\eta\_{\mathrm{mit}} L)$ strictly on $0 < C \le \eta\_{\mathrm{mit}} L$ (`Manski 2026`). Contractual cap $X \wedge K$ ($K > 0$) hides $(X - K)\_+$ onto $\Theta\_{\mathrm{basin}}$; $\partial\Delta\_{\mathrm{id}}/\partial y\_{\max} = (1 - p\_{\mathrm{obs},1}) + (1 - p\_{\mathrm{obs},0})$; refutable exclusions yield $\emptyset$ under global violation (`Molinari 2020`).

## Bridge

Guard Site $T\_2$ replaces fabricated point certainty with operational intervals $[L\_t, U\_t]$, Imbens-Manski bands $[L\_{\mathrm{IM}}, U\_{\mathrm{IM}}]$, and anytime-valid *e*-processes $(E\_t)$. Yet those tools still presume that arm retention rates $p\_{\mathrm{obs}, d}$, unclustered precision, and the true population denominator $N$ can be read accurately off the archive. [From World to Archive: Evidential Weight, Big Data Paradox, and the Uncounted](45-world-to-archive-big-data-paradox.md) confronts that premise at Guard Site $T\_3$: it prices cluster design effects ($\mathrm{DEFF}$) via $n\_{\mathrm{eff}}^{\mathrm{var}}$ and selection sensitivity ($\rho\_{R,Y}$) via $n\_{\mathrm{eff}}(\bar{\rho})$, while separately bounding or quarantining `Not askable` exclusions ($\pi\_i \equiv 0$) and tracking delayed data vintages to complete Mediating Filter I.
