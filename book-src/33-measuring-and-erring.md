# Measuring and Erring

<figure class="stoch-figure stoch-logo-figure">
  <svg xmlns="http://www.w3.org/2000/svg" width="800" height="132" viewBox="0 0 800 132" fill="none" role="img" aria-label="Stochology CH33 · METROLOGY — Measuring and Erring">
  <defs>
    <linearGradient id="ch33-ring" x1="2" y1="78" x2="386" y2="78" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="var(--logo-green, #10b981)"/>
      <stop offset="38%" stop-color="var(--logo-blue, #2563eb)"/>
      <stop offset="68%" stop-color="var(--logo-gold, #f59e0b)"/>
      <stop offset="100%" stop-color="var(--logo-crimson, #e11d48)"/>
    </linearGradient>
    <radialGradient id="ch33-glow" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#38bdf8" stop-opacity="0.24"/>
      <stop offset="48%" stop-color="#2563eb" stop-opacity="0.14"/>
      <stop offset="80%" stop-color="#e11d48" stop-opacity="0.08"/>
      <stop offset="100%" stop-color="#090e1a" stop-opacity="0"/>
    </radialGradient>
    <linearGradient id="ch33-triad-stroke" x1="18" y1="24" x2="110" y2="104" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="var(--logo-blue, #2563eb)" stop-opacity="0.85"/>
      <stop offset="50%" stop-color="var(--logo-gold, #f59e0b)" stop-opacity="0.90"/>
      <stop offset="100%" stop-color="var(--logo-crimson, #e11d48)" stop-opacity="0.85"/>
    </linearGradient>
    <linearGradient id="ch33-fill" x1="22" y1="30" x2="106" y2="98" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="var(--logo-green, #10b981)" stop-opacity="0.26"/>
      <stop offset="48%" stop-color="var(--logo-blue, #2563eb)" stop-opacity="0.28"/>
      <stop offset="100%" stop-color="var(--logo-crimson, #e11d48)" stop-opacity="0.26"/>
    </linearGradient>
    <linearGradient id="ch33-ink-curve" x1="20" y1="66" x2="108" y2="66" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="var(--logo-ink, #0f172a)"/>
      <stop offset="50%" stop-color="var(--logo-sub, #1d4ed8)"/>
      <stop offset="100%" stop-color="var(--logo-ink, #0f172a)"/>
    </linearGradient>
    <radialGradient id="ch33-pupil" cx="45%" cy="42%" r="58%">
      <stop offset="0%" stop-color="#020617"/>
      <stop offset="68%" stop-color="#0f172a"/>
      <stop offset="100%" stop-color="#475569"/>
    </radialGradient>
    <linearGradient id="ch33-gold-mira" x1="54" y1="48" x2="84" y2="82" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#ffffff"/>
      <stop offset="45%" stop-color="#cbd5e1"/>
      <stop offset="100%" stop-color="#94a3b8"/>
    </linearGradient>
    <radialGradient id="ch33-gold-core" cx="38%" cy="35%" r="65%">
      <stop offset="0%" stop-color="#ffffff"/>
      <stop offset="35%" stop-color="#e2e8f0"/>
      <stop offset="100%" stop-color="#94a3b8"/>
    </radialGradient>
    <radialGradient id="ch33-node-well" cx="38%" cy="35%" r="65%">
      <stop offset="0%" stop-color="var(--logo-well-hi, var(--elevated-bg, #ffffff))"/>
      <stop offset="100%" stop-color="var(--logo-node-bg, #e2e8f0)"/>
    </radialGradient>
    <linearGradient id="ch33-ring-epi" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#7dd3fc"/>
      <stop offset="50%" stop-color="#2563eb"/>
      <stop offset="100%" stop-color="#1e3a8a"/>
    </linearGradient>
    <radialGradient id="ch33-core-epi" cx="35%" cy="35%" r="65%">
      <stop offset="0%" stop-color="#bae6fd"/>
      <stop offset="45%" stop-color="#3b82f6"/>
      <stop offset="100%" stop-color="#1d4ed8"/>
    </radialGradient>
    <linearGradient id="ch33-ring-vital" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#6ee7b7"/>
      <stop offset="50%" stop-color="#10b981"/>
      <stop offset="100%" stop-color="#065f46"/>
    </linearGradient>
    <radialGradient id="ch33-core-vital" cx="35%" cy="35%" r="65%">
      <stop offset="0%" stop-color="#a7f3d0"/>
      <stop offset="45%" stop-color="#10b981"/>
      <stop offset="100%" stop-color="#047857"/>
    </radialGradient>
    <linearGradient id="ch33-ring-gov" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#fda4af"/>
      <stop offset="50%" stop-color="#e11d48"/>
      <stop offset="100%" stop-color="#881337"/>
    </linearGradient>
    <radialGradient id="ch33-core-gov" cx="35%" cy="35%" r="65%">
      <stop offset="0%" stop-color="#fecdd3"/>
      <stop offset="45%" stop-color="#f43f5e"/>
      <stop offset="100%" stop-color="#be123c"/>
    </radialGradient>
  </defs>
  <g>
    <circle cx="64" cy="66" r="48" fill="url(#ch33-glow)"/>
    <circle cx="64" cy="66" r="42" stroke="var(--logo-ticks, #64748b)" stroke-width="1.6" stroke-dasharray="3 3"/>
    <circle cx="64" cy="66" r="24" fill="url(#ch33-fill)" stroke="var(--logo-blue, #2563eb)" stroke-width="2.0" stroke-dasharray="3.5 2.5"/>
    <line x1="50" y1="78" x2="86" y2="46" stroke="var(--logo-crimson, #e11d48)" stroke-width="2.6" stroke-linecap="round"/>
    <circle cx="82" cy="42" r="6.6" fill="url(#ch33-node-well)" stroke="url(#ch33-ring-gov)" stroke-width="2.4"/>
    <circle cx="82" cy="42" r="2.8" fill="url(#ch33-core-gov)"/>
    <circle cx="90" cy="50" r="6.6" fill="url(#ch33-node-well)" stroke="url(#ch33-ring-gov)" stroke-width="2.4"/>
    <circle cx="90" cy="50" r="2.8" fill="url(#ch33-core-gov)"/>
    <g>
      <circle cx="64.00" cy="66.00" r="6.90" fill="url(#ch33-gold-core)"/>
      <circle cx="64.00" cy="66.00" r="3.84" fill="url(#ch33-gold-mira)" stroke="#334155" stroke-width="0.96"/>
      <circle cx="64.00" cy="66.00" r="2.10" fill="url(#ch33-pupil)"/>
      <circle cx="62.80" cy="64.80" r="0.96" fill="#ffffff"/>
      <circle cx="65.14" cy="67.14" r="0.42" fill="#ffffff" fill-opacity="0.72"/>
    </g>
  </g>
  <g transform="translate(148, 0)">
    <text x="2" y="27" fill="var(--logo-sub, #1d4ed8)" font-family="ui-monospace, 'Cascadia Code', monospace" font-size="10.5" font-weight="700" letter-spacing="1.2">PART III · FOUNDATIONS OF JUDGMENT</text>
    <text x="498" y="27" text-anchor="end" fill="var(--logo-meta, #475569)" font-family="ui-monospace, 'Cascadia Code', monospace" font-size="10.5" font-weight="700" letter-spacing="1.0">CH33 · METROLOGY</text>
    <text x="0" y="59" fill="var(--logo-ink, #0f172a)" font-family="system-ui, -apple-system, 'Segoe UI', Roboto, sans-serif" font-size="20.2" font-weight="800" letter-spacing="1.15">MEASURING AND ERRING</text>
    <line x1="2" y1="78" x2="384" y2="78" stroke="url(#ch33-ring)" stroke-width="1.6" stroke-opacity="0.82"/>
    <circle cx="400" cy="78" r="2.0" fill="var(--logo-ticks, #64748b)" fill-opacity="0.42"/>
    <circle cx="415" cy="78" r="3.8" fill="var(--logo-node-bg, #e2e8f0)" stroke="var(--logo-blue, #2563eb)" stroke-width="2.0"/>
    <circle cx="415" cy="78" r="1.6" fill="var(--logo-blue, #2563eb)"/>
    <circle cx="430" cy="78" r="6.2" stroke="var(--logo-gold, #f59e0b)" stroke-width="1.5" stroke-dasharray="2.2 1.6"/>
    <circle cx="430" cy="78" r="4.0" fill="var(--logo-node-bg, #e2e8f0)" stroke="var(--logo-blue, #2563eb)" stroke-width="2.2"/>
    <circle cx="430" cy="78" r="1.8" fill="var(--logo-gold, #f59e0b)"/>
    <circle cx="445" cy="78" r="3.8" fill="var(--logo-node-bg, #e2e8f0)" stroke="var(--logo-green, #10b981)" stroke-width="2.0"/>
    <circle cx="445" cy="78" r="1.6" fill="var(--logo-green, #10b981)"/>
    <circle cx="460" cy="78" r="2.0" fill="var(--logo-ticks, #64748b)" fill-opacity="0.42"/>
    <circle cx="475" cy="78" r="2.0" fill="var(--logo-ticks, #64748b)" fill-opacity="0.42"/>
    <circle cx="490" cy="78" r="2.0" fill="var(--logo-ticks, #64748b)" fill-opacity="0.42"/>
    <text x="2" y="104" fill="var(--logo-meta, #475569)" font-family="ui-monospace, 'Cascadia Code', monospace" font-size="10.8" font-weight="600" letter-spacing="0.65">RANDOM SCATTER VS. SYSTEMATIC BIAS · INSTRUMENT DRIFT · GUM BOUNDS</text>
  </g>
  </svg>
</figure>

## By the end of this chapter you can

1. Separate instrument precision, accuracy, additive bias adjustments, and error-in-variables distortion before trusting statistical formulas.
2. Tell nominal, ordinal, interval, and ratio measurements apart so ordered ratings are never averaged or rescaled into false conclusions.
3. Keep missing, ineligible, and clashing records apart under clear provenance rules, count genuinely usable independent observations, and choose when further measurement no longer pays its delay and cost.

*Reading paths:* Follow Sections 1 to 4 and the plain-language tables straight through to the closing chapter synthesis before the Bridge, skipping [Technical boundary reference](#technical-boundary-reference) (`A`–`E`) on a first pass. Sections `A`–`E` collect formal moment bounds, regression hypotheses, SQL validation rules, study numbers, and halting inequalities for reference or audit.

## 1. Precision, accuracy, units, and metrological traceability

Picture an iron reference block sitting beside a bench scale in a workshop. Before trusting a single kilogram on the display, an apprentice learns to test distinct habits of the device and its operating setup:

- **Does the readout detect small changes?** Under the International Vocabulary of Metrology (VIM; BIPM et al. 2008/2012), *resolution* (VIM 4.14) is the smallest change in the measured quantity that yields a perceptible change in indication, whereas *resolution of a displaying device* (VIM 4.15) is the smallest difference between displayed readings that can be distinguished. Fine screen digits guarantee neither honesty nor stability.
- **How well do repeated weighings agree across condition regimes?** **Measurement precision** (VIM 2.15; BIPM et al. 2008/2012) spans three distinct condition regimes: **repeatability** (VIM 2.20–2.21) tests replicate readings under the *same* procedure, operators, measuring system, operating conditions, location, and short interval; **intermediate precision** (VIM 2.22–2.23) tracks replicates at the same location over an extended period with stated changes such as different operators or recalibrations; and **reproducibility** (VIM 2.24–2.25) tests replicates across changed locations, operators, and measuring systems (not merely changing an operator on one bench).
- **Do those readings sit near a true quantity value?** Closeness between a measured quantity value and a true quantity value is **accuracy** (VIM 2.13), keeping the *true* quantity value distinct from an institutional *reference* quantity value used for calibration. A scale with a bent zero stop can print tight, repeatable digits while missing the block's true mass every single time.

The *Guide to the Expression of Uncertainty in Measurement* (GUM; BIPM et al. 2008/2012) divides uncertainty evaluation into **Type A** (statistical analysis of series of observations; GUM §2.3.2, §§3.3.3–3.3.4) and **Type B** (by means *other* than statistical analysis of a series of observations, such as calibration certificates, sensor resolution, drift models, or **definitional uncertainty** $u\_{\mathrm{def}}$ when evaluated by Type B means, VIM 2.27, GUM D.3.4; GUM §2.3.3). Under **metrological traceability** (VIM 2.41–2.42; VIM 2.35 for expanded uncertainty), each *measurement result* connects through an unbroken uncertainty-bearing calibration chain to a reference standard, yet cannot cure an uncalibrated offset inside its own reference loop. Notice two common traps. First, Type A and Type B describe **methods of evaluating uncertainty**, not two physical species of error ("random" vs. "systematic"), and Type B still employs rational probability modeling rather than zero statistics. Second, under GUM §3.2.4, recognized significant systematic effects must be compensated according to the measurement model; subtracting a known constant zero offset is one important additive case. Whenever an analyst applies an estimated correction, uncertainty in *estimating* that correction enters the combined budget alongside measurement scatter (carrying a negative covariance adjustment if correction error covaries positively with raw scatter; Reference A).

Three everyday counting traps appear even before fitting trend lines:

1. **Grouped and heavy-tailed disturbances break naive averaging.** Simply repeating a weighing on a shifted scale leaves its shared bias untouched, however often you repeat the weighing. Even without systematic bias, zero pairwise covariance combined with uniformly bounded individual spreads **suffices** to guarantee an inverse-count upper cap on average variance (tightening to exact inverse-count scaling under equal finite variances); when clustered readings move together instead, a design-effect factor above `1` ($\mathrm{DEFF} > 1$) inflates variance relative to an unclustered check of the same size (Reference A). Worse, under heavy-tailed disturbances such as Pareto Type I noise with tail exponent $\alpha\_{\mathrm{tail}} \le 2$, the second moment diverges (and at $\alpha\_{\mathrm{tail}} \le 1$ even the mean fails to exist), so variance-shrinkage laws collapse altogether.
2. **Contrasts cancel shared constant offsets, not gain mismatches.** Subtracting an earlier reading from a later reading on the *same* instrument algebraically cancels any common constant additive offset (even if a multiplicative gain error exists, provided both readings use the exact same correction or none at all). Yet subtraction does not cancel independent random noise: holding the two true quantities fixed, the variance of the error in their difference equals the sum of the two individual error variances under independence and finite variances. Subtraction also fails to erase separately estimated corrections unless they match, and it leaves multiplicative slope distortion on true differences.
3. **Panel judgments and weakest-link checks (`min`) pull differently from averages.** Asking one inspector to re-check a barrier probes repeatability, not bias between inspectors; averaging a panel of independent inspectors cuts uncorrelated noise. Taking the weakest link ($\min\_k \hat{S}\_k$ across a finite non-empty panel with finite expected scores) behaves asymmetrically: because `min` is concave, noisy downward readings pull the average minimum downward ($\mathbb{E}[\min\_k \hat{S}\_k] \le \min\_k \mathbb{E}[\hat{S}\_k]$ by Jensen's inequality; strictness rules sit in Reference A).

What happens when noisy readings enter a trend line rather than a single average? Think about long-run slope patterns before reading the moment formulas in Reference A:

- **Shaky handheld thermometer (Classical error):** Your thermometer adds jitter independent of both true room heat and unrelated growth drivers, while true temperature itself is unrelated to those residual growth drivers. In large samples of a linear relationship with finite moments, the **probability limit** of the fitted ordinary least squares (OLS) slope shrinks toward zero relative to the true slope (attenuation), even though an individual small sample need not always shrink.
- **Controlled oven dial (Berkson error):** You run a **fixed, well-spread** set of oven dial positions, while real chamber heat wanders around each setting so the **combined disturbance** (slope-scaled chamber wobble plus residual noise) would average to zero at **each chosen setting** in the fixed design if the experiment were repeated (not merely pooled across different settings). Merely picking unequal random settings is not enough: if two random dial settings happen to land almost on top of each other, single-sample slopes can swing wildly and fail to average safely even when the design has full rank. Because dial scatter enters inside the disturbance rather than corrupting the dial regressor itself, conditional regression slopes remain centered on the true slope. Does chamber wobble always widen residual variance? No: strict widening holds when slope is non-zero, fluctuation variance is positive, and the slope-scaled wobble works alongside (or does not oppose) residual noise; whenever residual noise opposes slope-scaled chamber scatter strongly enough, total disturbance variance can stay flat or even fall (Reference A).

Combining two non-negative standard uncertainties $u\_1, u\_2 \ge 0$ satisfies quadrature ($\sqrt{u\_1^2 + u\_2^2}$) when their covariance is zero; across all valid dependencies, the combined standard uncertainty stays non-negative inside $[|u\_1 - u\_2|, u\_1 + u\_2]$. Notice also that a Type B standard uncertainty $u\_B$ never acts as a universal constant boundary: it holds only conditional on a declared measurand, measurement protocol, and operating horizon.

Spaceflight engineering illustrates how invisible bias survives tight repeatability. The Hubble Space Telescope's `2.4 m` primary mirror passed certification while suffering a `0.4-wave rms` wavefront error at `632.8 nm` (ten times tolerance) because it was figured against a reflective null corrector whose field lens sat `1.3 mm` from its specified spacing, despite earlier optical checks flagging discrepancies before subsequent investigation traced the mis-spacing (NASA 1990).

Even after calibrating bias and noise, numbers still depend on the kind of ruler behind them.

## 2. Stevens's scale taxonomy and permissible transformations

Before computing an average or ratio on calibrated measurements from §1, test four plain-language scale questions grounded in Stevens's (1946) taxonomy of scales and permissible transformations and Krantz, Luce, Suppes, and Tversky's (1971) axiomatic representation and uniqueness framework (expanded in this chapter's Reference B):

1. **Are the numbers purely labels? (`Nominal`)** Route numbers or zone IDs separate groups. Counts and mode track label permutations cleanly, whereas averages, differences, ratios, and order quantiles have no meaning.
2. **Do the numbers only sort items from lowest to highest? (`Ordinal`)** Picture pain cards carrying abstract ordered labels $r\_1 < r\_2 < r\_3 < r\_4 < r\_5$. We know $r\_3$ sits above $r\_2$, yet nothing specifies whether the jump from $r\_1$ to $r\_2$ equals the jump from $r\_4$ to $r\_5$. Any strictly increasing stretching $\psi$ keeps rank positions unchanged and transforms order-position quantiles consistently (avoiding arithmetic midpoint interpolation on even-sized samples), whereas arithmetic means and differences are not generally preserved when step gaps stretch.
3. **Do equal numerical intervals mean equal physical steps without a true zero? (`Interval`)** Thermometer scales with an arbitrary zero keep ratios of differences and Pearson correlation invariant (for non-constant variables with finite second moments); linear unit rescalings transform differences and means predictably (*equivariance*), yet **raw ratios** ($\theta\_2 / \theta\_1$) fail whenever zero shifts ($b \neq 0$) unless two readings are trivially equal on non-zero denominators.
4. **Does zero represent true physical absence? (`Ratio`)** Kelvin kinetic temperature, kilogram mass, and elapsed duration vanish only when the physical quantity vanishes. Positive rescaling preserves ratios and coefficients of variation (under positive non-zero mean) and scales geometric means predictably (on positive domains), whereas subjective warmth numbers never become ratio scales merely by printing positive digits.

To see *before* any formula why averaging ordinal ranks hides reversals, picture sorting pain cards from two patient groups side by side across ordered severity rungs $r\_1 < \dots < r\_K$. Follow two steps without inventing card numbers:

1. **Walk up the ladder threshold by threshold.** At each cutoff rung $k$ separating $k$ from $k+1$, first **count the share of each group sitting at or below this rung** ($F\_A(k)$ for Group $A$ and $F\_B(k)$ for Group $B$). The share climbing past rung $k$ in Group $A$ (`1 - F_A(k)`) minus Group $B$'s share (`1 - F_B(k)`) equals $F\_B(k) - F\_A(k)$.
2. **See how numeric step gaps weight each threshold.** Assigning any strictly increasing score set $\psi(r\_1) < \dots < \psi(r\_K)$ assigns step weight $\Delta \psi\_k = \psi(r\_{k+1}) - \psi(r\_k) > 0$. Because every card above rung $k$ picks up $\Delta \psi\_k$ (and baseline $\psi(r\_1)$ cancels), telescoping yields exact summation by parts (Reference B):
   $$\bar{\psi}\_A - \bar{\psi}\_B = \sum\_{k=1}^{K-1} \Delta\psi\_k \bigl(F\_B(k) - F\_A(k)\bigr).$$

Three exhaustive outcomes cover every ordinal comparison cleanly:

- **Uniform strict dominance:** If one group matches or leads the other at *every* threshold and leads strictly on at least one rung, every summand shares the same weak sign (non-negative, or non-positive in the reverse direction, allowing zero terms at tied steps) with at least one strictly non-zero term, so *no* strictly increasing recoding $\psi$ can reverse the mean ordering.
- **Exact tie across all thresholds:** If both groups match at every threshold ($F\_A = F\_B$ everywhere), every term vanishes so $\bar{\psi}\_A = \bar{\psi}\_B$ ties under **every** strictly increasing recoding.
- **Crossing curves:** If Group $A$ spreads arbitrary non-zero weight across bottom and top extreme cards while Group $B$ sits on middle cards, the two cumulative curves **cross** (opposite leaders at different thresholds, not merely an equal tie). Stretching the top step $\Delta\psi\_{K-1}$ pushes Group $A$'s mean above $B$'s, whereas stretching the bottom step $\Delta\psi\_1$ pushes Group $B$'s mean above $A$'s, without moving a single card!

Seeing why ordinal averages invert under harmless stretchings prepares us to spot how journals and scoring rubrics break across contexts.

## 3. The invariance test and non-parametric dominance

Saying that an ordinal summary keeps **scale invariance** across recodings is a *universal* guarantee (`T4`): the comparison holds under **every** admissible strictly increasing $\psi$. Producing *one* strictly increasing $\psi$ that reverses the mean conclusion is enough to expose a metric fallacy (`T4` failure).

Can we compare two ordered groups without inventing rung widths? Pick one independent observation $Y\_A$ at random from population $A$ and one independent observation $Y\_B$ at random from population $B$, score a win for $A$ as $+1$, a loss as $-1$, and a **tie as $0$**, and take the net superiority balance:

$$\Delta\_{\mathrm{MW}} = \Pr(Y\_A > Y\_B) - \Pr(Y\_A < Y\_B).$$

Notice three clear properties (Reference B): (i) any common strictly increasing recoding leaves every win, loss, and tie (`0`) intact; (ii) because ties carry score `0`, the pairwise indicator is three-valued rather than binary Bernoulli, and in finite $m \times n$ sample pairs built from two independent i.i.d. samples, pairs sharing an observation are **generally dependent** (while disjoint pairs are independent), so naive $m n$ binomial formulas **can understate** standard errors; and (iii) pairwise superiority differs from uniform cumulative dominance and can **cycle** across three or more policies ($A \succ B \succ C \succ A$) in Condorcet fashion.

Published research can fall into ordinal averaging traps even in prominent empirical venues. Searching `2016` issues of *JPSP*, *Psychological Science*, and *JEP:G* for "Likert," Liddell & Kruschke (2018) found `78` articles, excluded `10`, and reported that `68` of `68` (`100%`) eligible ordinal-outcome articles analyzed scores using metric models rather than ordinal models; in simulated illustrations and Amazon *Drama* movie reviews, fitting metric coded means versus ordered-probit latent models can flip estimated signs on the same data (Liddell & Kruschke 2018; detailed case figures and HDIs sit in Reference B). Separately, Huber (1964) introduced robust location estimation against distributional contamination, which Stochology applies to ratio-scale archives where arithmetic means become fragile under outliers, though neither ordinal dominance nor robust centers replaces heavy-tail risk modeling.

Checklist rubrics require careful distinction between clinical practice and scale licensing (`T6`). Virginia **Apgar (1953)** created a practical clinical newborn assessment assigning codes `0, 1, 2` across five physiological signs summed onto `0–10` against a clinical threshold; Stochology separates Apgar's clinical newborn rubric from the formal measurement caveat that unweighted ordinal summing supplies neither interval spacing nor automatic cross-site cutoff transport. **Canguilhem (1943/1966)** characterized biological normativity as an organism's vital capacity to institute new norms when its environment changes, distinguishing vital norms from fixed universal constants; by analogy in Stochology, institutional operational cutoffs depend on local workflow and case mix rather than floating invariant across crises. Synthesizing **Messick (1995)**'s unified construct-and-consequence validity framework alongside its own structural concerns, Stochology guards against three channels in this chapter's triad: missing core parts of the construct (**construct underrepresentation**), extraneous gaming or clutter (**construct-irrelevant variance**), and unexamined downstream triage harm (**value-consequence blindness**).

> **Validity guardrail:** Before trusting any composite score or checklist, test whether rankings survive strictly increasing step stretchings (`T4`), audit missing or cluttered construct facets, and check whether cutoffs still fit the active operating environment (`T6`).

Yet even a calibrated gauge on an honest scale collapses if an office mixes silent stations, decommissioned sites, and clashing reports into a single average.

## 4. Missing is not zero

Follow the governance rules of a morning flood ledger at a municipal drainage office. Every incoming row belongs to one of four strictly distinct operational states:

1. **Eligible, missing packet (`A-mark`):** An active ward station inside the coverage frame failed to deliver a reading. A blank entry is **not** a dry-street `0`.
2. **Measured valid reading (`O` status, including `0`):** An eligible, calibrated station delivered a domain-valid numeric observation (such as genuine numeric zero depth for dry pavement), entering both valid count and numerator cleanly.
3. **Ineligible (`I-mark`):** A decommissioned or out-of-district site sits **outside** the eligible frame $n\_{\mathrm{elig}}$ altogether.
4. **Schema-breaking (`T1` fault) or mismatched record:** A malformed packet (text in a numeric depth field, or an `O` row with `NULL` payload, or an `A` row carrying numeric payload) must be quarantined before any SQL count or average runs.

Database theorist **E. F. Codd (1979; 1986; 1987)** pioneered missing-data semantics in relational databases: `RM/T` introduced an `unknown` mark under three-valued logic (`TRUE`, `FALSE`, `UNKNOWN`, Codd 1979); Codd (1986) separated *missing-but-applicable* (`A-marks`) from *inapplicable* (`I-marks`) while printing three-valued tables and explicitly deferring four-valued tables; and Codd (1987) formalized four-valued truth tables (`t, f, a, i`) while still recommending three-valued deployment in databases pending wider adoption. Building Stochology's `O/A/I` quarantine and SQL validation rules on top of Codd's historical distinction exposes three **different** numerical distortions when record states blur (derived in Reference C): (i) **zero-filling** `A-marks` inside a non-empty eligible frame lowers the mean whenever missing depths carry positive water (`M > 0`, even under completely random missingness and zero response–value correlation); (ii) **leaking `I-marks`** into the denominator alters the total divider to $n\_{\mathrm{elig}} + n\_I$ even when no reading is missing; and (iii) taking a **complete-case average** departs from the eligible mean whenever observed and unobserved eligible averages differ. Note also that zero correlation between response indicator and outcome never proves missingness is unrelated to the underlying world state.

What happens when active sensors **contradict** each other rather than falling silent? Before consulting logical axioms in Reference C, sort single-corner storm evidence into a **two-bit inspection table** (`FOR flood`, `AGAINST flood`):

| Evidence FOR flood | Evidence AGAINST flood | FDE Status (Dunn / Belnap) | What the two-bit ledger shows |
| :--- | :--- | :--- | :--- |
| Absent | Absent | **Neither** ($\bot$) | Silence: no evidence recorded yet (not proof no one checked). |
| Present | Absent | **True** ($\mathrm{T}$) | Favorable report only; still requires provenance check before irreversible action. |
| Absent | Present | **False** ($\mathrm{F}$) | Contrary report only; check calibration and coverage. |
| Present | Present | **Both** ($\top$) | Conflict: opposing reports held explicitly without silent overwrite. |

Notice two sharp lessons (**FDE**, Dunn 1976; Belnap 1977; **paraconsistent calculi $C\_n$ and non-alethic logics**, da Costa 1974; 1989):

1. **Inference, provenance, and storage do different jobs:** In `FDE`, *designated values* (values accepted as true enough to pass an inference rule) are **True** ($\mathrm{T}$) and **Both** ($\top$), and paraconsistent systems block *logical explosion* (one local clash $A \land \neg A$ does not force an unrelated falsehood $B$). Yet `FDE` alone cannot verify sensor credibility (`True` from one uncorroborated sensor never authorizes irreversible action by itself) and never replaces database engineering policies prohibiting silent *last-write-wins* overwrites.
2. **Binary bits already separate silence from clash, yet graded $\mathrm{LPA2v}$ adds intensity:** Notice the `FDE` table already keeps `Neither` ($\bot$) distinct from `Both` ($\top$). What blurs silence with clash is compressing a two-part assessment into **one scalar net certainty** (`favorable minus contrary`), where zero net balance matches both zero evidence and deadlocked clash! Likewise, binary `FDE` cannot tell a faint rumor from a fierce disagreement within `Both`. **Annotated two-valued paraconsistent logic ($\mathrm{LPA2v}$; following Blair & Subrahmanian 1989; Abe, Akama, & Nakamatsu 2015)** pairs continuous **favorable evidence** $\mu \in [0, 1]$ with **contrary evidence** $\lambda \in [0, 1]$, yielding **net certainty** $G\_c = \mu - \lambda$ and **evidence-sum coordinate** $G\_{ct} = \mu + \lambda - 1$. At zero balance ($G\_c = 0$), empty silence $(\mu, \lambda) = (0, 0)$ gives $G\_{ct} = -1$, whereas maximal clash $(\mu, \lambda) = (1, 1)$ gives $G\_{ct} = +1$ (and weak vs. strong conflict separate continuously in between). Remember two algebraic rules (Reference C): `(G_c, G_ct)` lies **in or on the boundary of** the closed diamond $|G\_c| + |G\_{ct}| \le 1$ (including boundary corners such as `(0, -1)` and `(0, +1)`, never the whole square $[-1, 1]^2$), `G_ct < 0` only reports $\mu + \lambda < 1$ (strong one-sided support with $\lambda = 0$ still sits below $0$), and neither derived axis replaces $(\mu, \lambda)$ or bypasses Stochology's Leontief minimum.

### From the flood ledger to usable sample adequacy

Suppose the drainage clerk wants to test whether the share of eligible streets above a declared water cutoff rises meaningfully past baseline $p^\ast$. Before touching formulas, notice the human trade-off on the same set of gauges: relaxing a warning threshold on the same family of rules never increases missed-surge risk ($\beta$) and never reduces false-alarm risk ($\alpha$): warning on thinner evidence can catch more real surges, yet it can also trigger more false alarms when streets are safe (changing false-alarm risk $\alpha$ strictly only if newly flagged readings have positive probability under the safe scenario, and changing missed-surge risk $\beta$ strictly only if they have positive probability under the surge scenario). Fixing both tolerances ($\alpha$ and $\beta$) below one-half gives two positive design targets for detecting a rise $p\_1 > p^\ast$. Walk through four steps straight from the flood ledger (normal formulas in Reference D):

1. **Quarantine faults and count valid observed eligible streets ($n\_{\mathrm{obs}}$):** Accept only validated `O` records (eligible, calibrated, and domain-valid, including `0`), holding `A-marks` separately and keeping `I-marks` out. An archive packed with missing `A-marks` carries **zero** usable observations ($n\_{\mathrm{obs}} = 0$). Report validated eligible frame size $n\_{\mathrm{elig}}$, observed usable count $n\_{\mathrm{obs}}$, and missing share side by side (noting the missing fraction is undefined if $n\_{\mathrm{elig}} = 0$).
2. **Discount clustering into equivalent independent information ($n\_{\mathrm{eff}} = n\_{\mathrm{obs}} / \mathrm{DEFF}$):** Gauges along the same street block often repeat the same local signal; positive $\mathrm{DEFF} > 1$ discounts correlated rows into equivalent independent information (Reference A).
3. **Set a target detection benchmark ($n\_0$):** Fixing baseline $p^\ast$, meaningful exceedance target $p\_1 = p^\ast(1 + \varepsilon\_{\mathrm{rel}}) < 1$, and tolerances $\alpha, \beta \in (0, 1/2)$ gives the large-sample normal hypothesis-detection benchmark $n\_0$ (an asymptotic screen needing integer rounding, not a confidence-interval width rule).
4. **Compare usable evidence against the benchmark ($V = n\_{\mathrm{eff}} / n\_0$):** An archive passes the declared adequacy screen only when $V \ge 1$ *and* coverage/missingness checks hold. Two positive designs compare via cross-multiplication ($n\_{\mathrm{eff},1} n\_{0,2} > n\_{\mathrm{eff},2} n\_{0,1}$): shrinking $n\_0$ alone never improves adequacy if $n\_{\mathrm{eff}}$ falls faster, and neither $n\_0$ nor $V$ orders unlike study designs universally, distinct from **Keynes (1921)**'s logical concept of evidential *weight*: Keynes (1921) argued that evidential weight measures the balance of relevant evidence against relevant ignorance for a fixed proposition (which grows when genuinely relevant evidence is added even if probability shifts, yet need not even permit a qualitative greater-or-less comparison across arbitrary disjoint or non-nested evidence bundles).

### Weight saturates, sample does not

Repeating measurements under fixed conditions never removes a shared uncompensated offset or a common-cause Type B uncertainty component (whereas anti-correlated components evaluated by Type B means can partially cancel in an average). Conversely, adding static physical buffers or redundant hardware without collecting fresh independent readings leaves $n\_{\mathrm{eff}}$ unchanged; under fixed system boundaries, passive structural weight saturates without adding world information.

### When precision should stop

Every extra survey step consumes budget and burns reaction time against a survival barrier. Apply **survival and institutional authorization safety gates first**, never allow cost arithmetic to overrule human life or legitimacy safeguards. Among remaining feasible options in the protocol menu $\mathcal{M}\_{\mathrm{feas}}$ (single checks, re-calibrations, and staged sequential plans), measure expected decision improvement over the best immediate action available now in common loss units, subtracting delay cost and direct measurement cost once per option. **Halt and act now whenever the menu is empty or no feasible option offers strictly positive net expected gain** (Reference E; exact zero-gain ties stop). Notice that an unshrinkable Type B floor on one gauge never forces stopping if switching sensors or re-calibrating still yields strictly positive net value.

### Technical boundary reference

*Notation key across Sections 1–4 and `A`–`E`:* $\alpha\_{\mathrm{tail}}$ is the Pareto tail exponent, $\alpha\_{\mathrm{OLS}} / \beta\_{\mathrm{reg}}$ are regression intercept and slope, $\alpha / \beta$ are Type I and Type II test tolerances, $\lambda\_{\mathrm{rel}} \in (0, 1)$ is classical reliability, and $\lambda \in [0, 1]$ is $\mathrm{LPA2v}$ contrary evidence.

#### A. Metrology, moments, OLS/Berkson, and `min` envelopes

- **VIM & GUM model (derived from GUM §§2.3.2–2.3.3, §§3.2.4, 3.3.3–3.3.4, D.3.4 & VIM 2.13, 2.15, 2.20–2.25, 2.27, 2.35, 2.41–2.42, 4.14–4.15; BIPM et al. 2008/2012):** For $Y\_{\mathrm{raw}} = \mu + c + \eta$ (separating true value $\mu$ from reference value and evaluating definitional uncertainty $u\_{\mathrm{def}}$ by Type B means where applicable), compensating systematic $c$ by $\hat{c}$ leaves residual $\eta - (\hat{c} - c)$ with variance $\mathrm{Var}(\eta) + \mathrm{Var}(\hat{c} - c) - 2\mathrm{Cov}(\eta, \hat{c} - c)$ under Type A/B uncertainty evaluation given the declared measurand, protocol, and horizon. Subtracting two readings on one meter cancels common constant $c$ algebraically under identical corrections, while leaving multiplicative gain distortion intact.
- **Moments, clustering, & heavy tails:** Exactly $\mathrm{Var}(\bar{X}) = n^{-2}\sum\_i \mathrm{Var}(X\_i) + n^{-2}\sum\_{i\neq j}\mathrm{Cov}(X\_i, X\_j)$. Zero pairwise covariance gives $\mathrm{Var}(\bar{X}) \le \bar{\sigma}^2 / n = O(1/n)$ under uniformly bounded heterogeneous variances $\mathrm{Var}(X\_i) \le \bar{\sigma}^2 < \infty$, tightening to $\sigma^2/n$ under homoscedasticity. For equal independent clusters of size $m$ with $\rho\_{\mathrm{ICC}} \in [0, 1]$, $\mathrm{DEFF} = 1 + (m-1)\rho\_{\mathrm{ICC}} \ge 1$ and $\mathrm{Var}(\bar{X}) = \frac{\sigma^2}{n}\mathrm{DEFF}$. Under Pareto Type I tails ($\bar{F}(x) = (x\_m/x)^{\alpha\_{\mathrm{tail}}}$, $x \ge x\_m > 0$), $\mathbb{E}[X^2] < \infty$ holds strictly for $\alpha\_{\mathrm{tail}} > 2$ (the first moment itself diverges for $\alpha\_{\mathrm{tail}} \le 1$). Combining non-negative uncertainties $u\_1, u\_2 \ge 0$ gives $u\_c = \sqrt{u\_1^2 + u\_2^2 + 2\mathrm{Cov}(E\_1, E\_2)} \in [|u\_1 - u\_2|, u\_1 + u\_2]$, reducing to quadrature when uncorrelated.
- **Classical vs. Berkson regression:** For $Y = \alpha\_{\mathrm{OLS}} + \beta\_{\mathrm{reg}} X + \varepsilon$ with $\mathrm{Var}(X) = \sigma\_X^2 \in (0, \infty)$: under *classical error* ($X\_{\mathrm{obs}} = X + u$, $u \perp (X, \varepsilon)$, $\mathrm{Var}(u) = \sigma\_u^2 \in (0, \infty)$, i.i.d. weak LLN), the probability limit ($\mathrm{plim}$) attenuates:
  $$\mathrm{plim}\ \hat{\beta}\_{\mathrm{OLS}} = \beta\_{\mathrm{reg}} \cdot \lambda\_{\mathrm{rel}}, \qquad \lambda\_{\mathrm{rel}} = \frac{\sigma\_X^2}{\sigma\_X^2 + \sigma\_u^2} \in (0, 1).$$
  Under *Berkson error* ($X = X\_{\mathrm{obs}} + w$), $Y = \alpha\_{\mathrm{OLS}} + \beta\_{\mathrm{reg}} X\_{\mathrm{obs}} + (\beta\_{\mathrm{reg}} w + \varepsilon)$: given full-column-rank $\mathbf{X}\_{\mathrm{obs}}$ and $\mathbb{E}[\beta\_{\mathrm{reg}} w + \varepsilon \mid \mathbf{X}\_{\mathrm{obs}}] = 0$, $\mathbb{E}[\hat{\beta}\_{\mathrm{OLS}} \mid \mathbf{X}\_{\mathrm{obs}}] = \beta\_{\mathrm{reg}}$ (unconditional unbiasedness requires fixed or a.s. full-rank design and finite integrability). Disturbance variance shifts by $\Delta V = \beta\_{\mathrm{reg}}^2\mathrm{Var}(w) + 2\beta\_{\mathrm{reg}}\mathrm{Cov}(w, \varepsilon)$, rising iff $\Delta V > 0$, remaining flat at $\beta\_{\mathrm{reg}}\mathrm{Cov}(w, \varepsilon) = -\frac{1}{2}\beta\_{\mathrm{reg}}^2\mathrm{Var}(w)$, and falling strictly below.
- **Concave minimum / Jensen criterion:** For integrable $\{\hat{S}\_k\}$, $\mathbb{E}[\min\_k \hat{S}\_k] \le \min\_k \mathbb{E}[\hat{S}\_k]$, strict iff $\Pr\bigl(\hat{S}\_j > \min\_k \hat{S}\_k\bigr) > 0$ for a minimizer $j \in \arg\min\_k \mathbb{E}[\hat{S}\_k]$.

#### B. Scale automorphisms, summation by parts, and empirical studies

- **Stevens scales (generalizing Stevens 1946 and Krantz, Luce, Suppes, & Tversky 1971):**

| Scale | Admissible Transform Group | Equivariant Summaries | Strictly Invariant Summaries | Operations That Fail |
| :--- | :--- | :--- | :--- | :--- |
| **Nominal** | Arbitrary bijections on labels | Mode, class counts | Contingency $\chi^2$, distinctness | Averages, quantiles, differences, ratios |
| **Ordinal** | Strictly increasing $\psi$ | Order-category quantiles | Ranks, pairwise signs, $\Delta\_{\mathrm{MW}}$ | Differences, means, variances |
| **Interval** | Positive affine $x \mapsto a x + b$ ($a > 0$) | Differences ($\cdot a$), mean ($a\mu+b$), variance ($\cdot a^2$) | Ratios of differences, Pearson $r$ ($\sigma > 0$, finite $2$nd moments) | Raw quotients $x\_2/x\_1$ ($b \neq 0$, $x\_1 \neq x\_2$) |
| **Ratio** | Positive scaling $x \mapsto a x$ ($a > 0$) | Scaled values, geometric mean ($>0$) | Ratios $x\_2/x\_1$ ($x\_1 \neq 0$), CV ($\mu \neq 0$, finite SD) | Arbitrary shifts $x + b$ ($b \neq 0$) |

- **Summation by parts & shift test:** With $F\_A(k) = \sum\_{j=1}^k p\_j$, $F\_B(k) = \sum\_{j=1}^k q\_j$, and $\Delta\psi\_j > 0$, $\bar{\psi}\_A - \bar{\psi}\_B = \sum\_{k=1}^{K-1} \Delta\psi\_k (F\_B(k) - F\_A(k))$, invariant to $\psi(r\_1)$. Non-crossing strict dominance locks mean ordering across all increasing $\psi$; identical CDFs enforce ties; crossing curves invert orderings under suitable $\Delta\psi\_k$. For an interval shift $T\_1 = T\_0 + b\_0$ ($b\_0 \neq 0$), $\frac{T\_{0,2} + b\_0}{T\_{0,1} + b\_0} - \frac{T\_{0,2}}{T\_{0,1}} = \frac{b\_0(T\_{0,1} - T\_{0,2})}{T\_{0,1}(T\_{0,1} + b\_0)}$ vanishes iff $T\_{0,1} = T\_{0,2}$.
- **Mann–Whitney & literature:** $\Delta\_{\mathrm{MW}} = \Pr(Y\_A > Y\_B) - \Pr(Y\_A < Y\_B)$ scores ties as `0` (paired indicators in $\{-1, 0, +1\}$); sample pairs sharing an observation are dependent and admit Condorcet cycles ($A \succ B \succ C \succ A$). Liddell & Kruschke (2018) found `68` of `68` (`100%`) eligible `2016` *JPSP* (`38`), *Psychological Science* (`20`), and *JEP:G* (`20`) Likert-scale articles (`78` found, `10` excluded) used metric rather than ordinal models, and across `36` Amazon *Drama* movies (`502`–`111,232` reviews; Case 18 `N = 501` in Fig. 6), contrasting Case `5` (`N = 1,201`) vs. Case `6` (`N = 13,897`) in Fig. 8 flips the metric posterior mode `-0.416` (`95%` HDI `[-0.503, -0.329]`) to an ordered-probit mode `1.24` (`95%` HDI `[0.818, 1.79]`). Apgar (1953) defines a five-sign `0, 1, 2` clinical newborn threshold (`0–10`, separate from blind interval transport); Huber (1964) anchors robust location under contamination; Canguilhem (1943/1966) defines vital normativity as instituting norms under change; Messick (1995) informs Stochology's three validity guardrails.

#### C. Separate missingness, SQL rules, and `FDE` / `LPA2v`

- **Accounting errors ($N = n\_{\mathrm{obs}} + n\_{\mathrm{mis}} > 0$, $\bar{Y}\_{\mathrm{elig}} = (O + M)/N$):** (1) Zero-filling `A-marks` returns $O/N$ with signed error $-M/N$ (even under MCAR when $\rho\_{R,Y} = 0$); (2) leaking $n\_I > 0$ `I-marks` into $O/(N + n\_I)$ shifts the mean iff $O \neq 0$ while still corrupting the frame; (3) complete-case averaging yields $O/n\_{\mathrm{obs}} - (O+M)/N = \frac{n\_{\mathrm{mis}}}{N}(\bar{Y}\_{\mathrm{obs}} - \bar{Y}\_{\mathrm{mis}})$.
- **Operational SQL separation (motivated by Codd 1979; 1986; 1987):** Codd (1979) introduced `unknown` in 3VL, Codd (1986) split `A-marks` and `I-marks`, and Codd (1987) formalized four-valued `t, f, a, i` (while recommending 3VL for immediate DBMS use); the ledger rules here are Stochology's operational discipline. Quarantine schema/status mismatches first, require non-NULL domain-valid payloads (including `0`) on `status = 'O'`, `NULL` on `status = 'A'`, exclude `I-marks` prior to `WHERE status IN ('O', 'A')`, test missingness via `IS NULL` (since `x <= c` and `x > c` both return `UNKNOWN` on `NULL`, and `AVG()` drops `NULL` while `COUNT(*)` counts surviving rows), and leave missingness undefined when $n\_{\mathrm{elig}} = 0$.
- **FDE vs. $\mathrm{LPA2v}$ diamond:** In Dunn–Belnap `FDE` (`\{\bot, \mathrm{T}, \mathrm{F}, \top\}` with designated $\{\mathrm{T}, \top\}$), $A = \top, B = \mathrm{F}$ validates $A$ and $\neg A$ without entailing $B$ (blocking explosion alongside da Costa 1974/1989). In $\mathrm{LPA2v}$ (Blair & Subrahmanian 1989; Abe, Akama, & Nakamatsu 2015), $(\mu, \lambda) \in [0, 1]^2$ maps bijectively via $G\_c = \mu - \lambda$ and $G\_{ct} = \mu + \lambda - 1$ onto $|G\_c| + |G\_{ct}| \le 1$ with inverse $\mu = (1 + G\_c + G\_{ct})/2$, $\lambda = (1 - G\_c + G\_{ct})/2$. Retain $(\mu, \lambda)$ explicitly: $G\_{ct} < 0$ marks $\mu + \lambda < 1$, and neither scalar overrides the Leontief minimum.

#### D. Valid-observation sample adequacy and normal detection screen

- Compute $n\_{\mathrm{eff}} = n\_{\mathrm{obs}} / \mathrm{DEFF}$ ($\mathrm{DEFF} > 0$) solely from validated observed eligible rows, reporting $n\_{\mathrm{mis}}/n\_{\mathrm{elig}}$ beside $V = n\_{\mathrm{eff}} / n\_0$. Testing $H\_0: p \le p^\ast$ vs. $H\_1: p = p\_1 = p^\ast(1 + \varepsilon\_{\mathrm{rel}})$ ($0 < p^\ast < p\_1 < 1$, $\alpha, \beta \in (0, 1/2)$) gives strictly positive $z\_{1-\alpha}, z\_{1-\beta}$ and asymptotic detection screen:
  $$n\_0 = \frac{\bigl(z\_{1-\alpha}\sqrt{p^\ast(1 - p^\ast)} + z\_{1-\beta}\sqrt{p\_1(1 - p\_1)}\bigr)^2}{(p\_1 - p^\ast)^2}.$$
  This $n\_0$ is a detection screen (not a precision-width bound), excludes clustering (handled in $n\_{\mathrm{eff}} \to n\_{\mathrm{obs}}/m$ as $\rho\_{\mathrm{ICC}} \to 1$), and requires integer rounding plus finite-sample checks near thresholds. Compatible designs order on this screen by $n\_{\mathrm{eff},1} n\_{0,2} > n\_{\mathrm{eff},2} n\_{0,1}$, which neither reproduces nor replaces Keynes (1921)'s logical weight of evidence.

#### E. Protocol-aware halting boundary

- Impose survival and governance gates *prior* to cost comparison. Across declared feasible options $m \in \mathcal{M}\_{\mathrm{feas}}$ (single, re-calibration, or staged protocols), halt and act immediately iff $\mathcal{M}\_{\mathrm{feas}}$ is empty or no feasible option yields strictly positive net expected gain, comparing the expected value of sample information ($\mathrm{EVSI}(m)$) against delay cost $c\_\tau(\Delta \tau\_{\mathrm{cog}}(m))$ and direct cost $\Delta C\_{\mathrm{meas}}(m)$:
  $$\forall m \in \mathcal{M}\_{\mathrm{feas}}, \qquad \mathrm{EVSI}(m) - c\_\tau(\Delta \tau\_{\mathrm{cog}}(m)) - \Delta C\_{\mathrm{meas}}(m) \le 0.$$

> **Worked chapter synthesis (interactive exercises live in the companion):** Four rules summarize Sections 1–4 without opening References `A`–`E`:
>
> 1. **Device separation:** Repeatability misses true mass whenever an uncompensated zero offset shifts readings; subtracting two readings cancels a common constant shift while adding independent noise variances and leaving gain slope error intact.
> 2. **Ordinal thresholds:** On two ordinal groups, non-crossing cumulative curves lock average ordering across all increasing scores; crossing curves allow step-stretching reversals or divergent ties.
> 3. **Ledger separation:** Separate validated `O` observations (including genuine `0`), `A-marks`, `I-marks`, quarantined mismatches, and graded (`FOR`, `AGAINST`) conflict before computing any ratio.
> 4. **Gate-first stopping:** Survival and authorization gates filter unsafe protocols first; feasible data gathering proceeds only when net expected decision value after delay and direct cost is strictly positive, halting on empty menus or zero-gain ties.

> **Practice audit (no answer key):** Take one operational metric, safety threshold, or survey composite from your own field. (1) Separate what is repeatable from what is calibrated against an external zero and slope standard, and check whether your sample size or standard error assumes finite variance ($\alpha\_{\mathrm{tail}} > 2$) and unclustered observations ($\mathrm{DEFF} = 1$). (2) List every transformation your measurement scale preserves (bijection, monotone map, affine shift, or positive rescaling) and test whether your summary (mean, variance, ratio, or regression slope) survives every admissible transform. (3) Audit one recent denominator to verify that `A-marks` (eligible but missing) and `I-marks` (outside the eligible frame) are neither zero-filled nor silently excluded without reporting missingness alongside $n\_{\mathrm{eff}}$.

## Bridge

Starting from the flood-monitoring ledger (where valid gauges cover only observed eligible streets, `A-marks` remain silent, `I-marks` sit outside the ward, and clashing reports stay tagged rather than overwritten), ask what those partial reports can legitimately tell us about **all** eligible streets (including silent ones) and what the institutional archive itself preserves or loses in [Sample, Population, Archive](34-sample-population-archive.md).
