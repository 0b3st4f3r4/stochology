# The Average Is Not the Story

<figure class="stoch-figure stoch-logo-figure">
  <svg xmlns="http://www.w3.org/2000/svg" width="800" height="132" viewBox="0 0 800 132" fill="none" role="img" aria-label="Stochology CH02 · CONVEXITY — The Average Is Not the Story">
  <defs>
    <!-- Divider Progression: Vital Emerald -> Epistemic Sapphire -> Stókhos Gold -> Institutional Crimson -->
    <linearGradient id="ch02-ring" x1="2" y1="78" x2="386" y2="78" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="var(--logo-green, #10b981)"/>
      <stop offset="38%" stop-color="var(--logo-blue, #2563eb)"/>
      <stop offset="68%" stop-color="var(--logo-gold, #f59e0b)"/>
      <stop offset="100%" stop-color="var(--logo-crimson, #e11d48)"/>
    </linearGradient>
    <!-- Multi-spectral Atmospheric Glow -->
    <radialGradient id="ch02-glow" cx="52%" cy="52%" r="50%">
      <stop offset="0%" stop-color="#34d399" stop-opacity="0.25"/>
      <stop offset="48%" stop-color="#2563eb" stop-opacity="0.14"/>
      <stop offset="80%" stop-color="#fbbf24" stop-opacity="0.08"/>
      <stop offset="100%" stop-color="#090e1a" stop-opacity="0"/>
    </radialGradient>
    <!-- Convex Basin Volumetric Shading -->
    <linearGradient id="ch02-convex-fill" x1="24" y1="34" x2="104" y2="96" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#10b981" stop-opacity="0.28"/>
      <stop offset="50%" stop-color="#2563eb" stop-opacity="0.32"/>
      <stop offset="100%" stop-color="#e11d48" stop-opacity="0.24"/>
    </linearGradient>
    <!-- Convex Payoff Curve Ink Stroke -->
    <linearGradient id="ch02-ink-curve" x1="24" y1="66" x2="104" y2="66" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="var(--logo-ink, #0f172a)"/>
      <stop offset="50%" stop-color="var(--logo-sub, #1d4ed8)"/>
      <stop offset="100%" stop-color="var(--logo-ink, #0f172a)"/>
    </linearGradient>
    <!-- Secant Chord Gradient: Sapphire-to-Crimson -->
    <linearGradient id="ch02-secant-grad" x1="28" y1="84" x2="100" y2="40" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="var(--logo-blue, #2563eb)"/>
      <stop offset="52%" stop-color="#a855f7"/>
      <stop offset="100%" stop-color="var(--logo-crimson, #e11d48)"/>
    </linearGradient>
    <!-- Jensen Gap Caliper Ruler: Golden Luminous -->
    <linearGradient id="ch02-gap-ruler" x1="64" y1="62" x2="64" y2="85" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#fde047"/>
      <stop offset="50%" stop-color="#f59e0b"/>
      <stop offset="100%" stop-color="#d97706"/>
    </linearGradient>
    <!-- 3D Spherical Node Gradients -->
    <radialGradient id="ch02-node-well" cx="38%" cy="35%" r="65%">
      <stop offset="0%" stop-color="var(--logo-well-hi, var(--elevated-bg, #ffffff))"/>
      <stop offset="100%" stop-color="var(--logo-node-bg, #e2e8f0)"/>
    </radialGradient>
    <linearGradient id="ch02-ring-vital" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#6ee7b7"/>
      <stop offset="50%" stop-color="#10b981"/>
      <stop offset="100%" stop-color="#065f46"/>
    </linearGradient>
    <radialGradient id="ch02-core-vital" cx="35%" cy="35%" r="65%">
      <stop offset="0%" stop-color="#a7f3d0"/>
      <stop offset="45%" stop-color="#10b981"/>
      <stop offset="100%" stop-color="#047857"/>
    </radialGradient>
    <linearGradient id="ch02-ring-gov" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#fda4af"/>
      <stop offset="50%" stop-color="#e11d48"/>
      <stop offset="100%" stop-color="#881337"/>
    </linearGradient>
    <radialGradient id="ch02-core-gov" cx="35%" cy="35%" r="65%">
      <stop offset="0%" stop-color="#fecdd3"/>
      <stop offset="45%" stop-color="#f43f5e"/>
      <stop offset="100%" stop-color="#be123c"/>
    </radialGradient>
    <!-- Golden Stókhos Reticle Gradients -->
    <radialGradient id="ch02-pupil" cx="45%" cy="42%" r="58%">
      <stop offset="0%" stop-color="#020617"/>
      <stop offset="68%" stop-color="#0f172a"/>
      <stop offset="100%" stop-color="#475569"/>
    </radialGradient>
    <linearGradient id="ch02-gold-mira" x1="54" y1="48" x2="84" y2="82" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#ffffff"/>
      <stop offset="45%" stop-color="#cbd5e1"/>
      <stop offset="100%" stop-color="#94a3b8"/>
    </linearGradient>
    <radialGradient id="ch02-gold-core" cx="38%" cy="35%" r="65%">
      <stop offset="0%" stop-color="#ffffff"/>
      <stop offset="35%" stop-color="#e2e8f0"/>
      <stop offset="100%" stop-color="#94a3b8"/>
    </radialGradient>
  </defs>
  <g>
    <!-- Atmospheric Glow & Reference Coordinate Horizon -->
    <circle cx="64" cy="66" r="48" fill="url(#ch02-glow)"/>
    <circle cx="64" cy="66" r="42" stroke="var(--logo-ticks, #64748b)" stroke-width="1.2" stroke-dasharray="3 3" stroke-opacity="0.45"/>
    <!-- Volumetric Convex Basin Shading & Floor Axis -->
    <path d="M 24 88 Q 64 104 104 34 L 104 96 L 24 96 Z" fill="url(#ch02-convex-fill)"/>
    <line x1="20" y1="96" x2="108" y2="96" stroke="var(--logo-ticks, #64748b)" stroke-width="1.4" stroke-dasharray="3 3" stroke-opacity="0.5"/>
    <!-- Strictly Convex Payoff Curve f(x) -->
    <path d="M 24 88 Q 64 104 104 34" stroke="url(#ch02-ink-curve)" stroke-width="3.4" stroke-linecap="round"/>
    <!-- Secant Chord Connecting Points A and B -->
    <line x1="28" y1="84" x2="100" y2="40" stroke="url(#ch02-secant-grad)" stroke-width="2.6" stroke-dasharray="4 3" stroke-linecap="round"/>
    <!-- Jensen's Gap Caliper: E[f(x)] >= f(E[x]) -->
    <line x1="64" y1="62" x2="64" y2="85" stroke="url(#ch02-gap-ruler)" stroke-width="2.8" stroke-linecap="round"/>
    <line x1="59" y1="62" x2="69" y2="62" stroke="url(#ch02-gold-mira)" stroke-width="2.2" stroke-linecap="round"/>
    <line x1="59" y1="85" x2="69" y2="85" stroke="url(#ch02-gold-mira)" stroke-width="2.2" stroke-linecap="round"/>
    <!-- 3D Spherical Nodes at Secant Anchors -->
    <!-- Point A (Vital Margin Reserve) at (28, 84) -->
    <circle cx="28" cy="84" r="8.5" fill="url(#ch02-node-well)" stroke="url(#ch02-ring-vital)" stroke-width="3.2"/>
    <circle cx="28" cy="84" r="3.8" fill="url(#ch02-core-vital)"/>
    <!-- Point B (Governance Threshold) at (100, 40) -->
    <circle cx="100" cy="40" r="8.5" fill="url(#ch02-node-well)" stroke="url(#ch02-ring-gov)" stroke-width="3.2"/>
    <circle cx="100" cy="40" r="3.8" fill="url(#ch02-core-gov)"/>
    <!-- Expectation Point Stókhos Reticle at Secant Center (64, 62) -->
    <g id="ch02-reticle">
      <circle cx="64.00" cy="62.00" r="7.36" fill="url(#ch02-gold-core)"/>
      <circle cx="64.00" cy="62.00" r="4.10" fill="url(#ch02-gold-mira)" stroke="#334155" stroke-width="1.02"/>
      <circle cx="64.00" cy="62.00" r="2.24" fill="url(#ch02-pupil)"/>
      <circle cx="62.72" cy="60.72" r="1.02" fill="#ffffff"/>
      <circle cx="65.22" cy="63.22" r="0.45" fill="#ffffff" fill-opacity="0.72"/>
    </g>
  </g>
  <g transform="translate(148, 0)">
    <text x="2" y="27" fill="var(--logo-sub, #1d4ed8)" font-family="ui-monospace, 'Cascadia Code', monospace" font-size="10.5" font-weight="700" letter-spacing="1.2">PART I · THINKING UNDER UNCERTAINTY</text>
    <text x="498" y="27" text-anchor="end" fill="var(--logo-meta, #475569)" font-family="ui-monospace, 'Cascadia Code', monospace" font-size="10.5" font-weight="700" letter-spacing="1.0">CH02 · CONVEXITY</text>
    <text x="0" y="59" fill="var(--logo-ink, #0f172a)" font-family="system-ui, -apple-system, 'Segoe UI', Roboto, sans-serif" font-size="22.0" font-weight="800" letter-spacing="0.70">THE AVERAGE IS NOT THE STORY</text>
    <line x1="2" y1="78" x2="384" y2="78" stroke="url(#ch02-ring)" stroke-width="1.6" stroke-opacity="0.82"/>
    <circle cx="400" cy="78" r="2.0" fill="var(--logo-ticks, #64748b)" fill-opacity="0.42"/>
    <circle cx="415" cy="78" r="2.0" fill="var(--logo-ticks, #64748b)" fill-opacity="0.42"/>
    <circle cx="430" cy="78" r="3.8" fill="var(--logo-node-bg, #e2e8f0)" stroke="var(--logo-blue, #2563eb)" stroke-width="2.0"/>
    <circle cx="430" cy="78" r="1.6" fill="var(--logo-blue, #2563eb)"/>
    <circle cx="445" cy="78" r="6.2" stroke="var(--logo-gold, #f59e0b)" stroke-width="1.5" stroke-dasharray="2.2 1.6"/>
    <circle cx="445" cy="78" r="4.0" fill="var(--logo-node-bg, #e2e8f0)" stroke="var(--logo-green, #10b981)" stroke-width="2.2"/>
    <circle cx="445" cy="78" r="1.8" fill="var(--logo-gold, #f59e0b)"/>
    <circle cx="460" cy="78" r="3.8" fill="var(--logo-node-bg, #e2e8f0)" stroke="var(--logo-green, #10b981)" stroke-width="2.0"/>
    <circle cx="460" cy="78" r="1.6" fill="var(--logo-green, #10b981)"/>
    <circle cx="475" cy="78" r="2.0" fill="var(--logo-ticks, #64748b)" fill-opacity="0.42"/>
    <circle cx="490" cy="78" r="2.0" fill="var(--logo-ticks, #64748b)" fill-opacity="0.42"/>
    <text x="2" y="104" fill="var(--logo-meta, #475569)" font-family="ui-monospace, 'Cascadia Code', monospace" font-size="10.8" font-weight="600" letter-spacing="0.65">NONLINEAR PAYOFFS · BIMODAL BASINS · CONVEXITY DIVERGENCE</text>
  </g>
  </svg>
</figure>

> Mean outcomes erase dispersion and upward-curving harm: why Jensen's gap separates average exposure from expected loss.

## By the end of this chapter you can

1. **Recognize in the world:** Spot situations where steady daily averages conceal wide swings and upward-curving overload damage, and construct matched-mean ledgers with sharply different tail exposure.
2. **Audit the archive:** Compare the sample mean, the median, the standard deviation, the top-slice concentration share, and Jensen's convexity gap, and verify whether a growing spreadsheet merely repeats a skewed intake door.
3. **Declare the institutional limit:** Explain why averages fail as reserve targets even when every assumption looks calm, identify who sets contractual caps and who bears unpaid overflow, and apply enforceable diagnostic checks that give exposed communities standing to audit records, contest caps and thresholds, trigger a halt onto pre-committed physical survival floors, and enforce pre-funded redress.

## 1. One number for many cases

[Chapter 01](01-deciding-without-knowing.md) weighed acting early against waiting when potential loss $L$ stood still as a single benchmark number. In real communities, however, losses rarely hold still at one fixed sum: a week of quiet days can sit in the same ledger as a sudden flood, surge, or grid overload.

Staffing a neighborhood clinic or municipal bus corridor strictly to its average daily load looks tidy on paper. Most Tuesday afternoons run smoothly, yet winter flu spikes or bus bunching leave patients waiting in packed hallways and commuters stranded at rain-soaked stops while monthly averages look calm on an administrative dashboard.

The same distortion hits shared hazard pools and industrial fire cover. When an underwriting desk or mutual reserve sets per-incident buffers around historical average claim severity, the sheet balances on paper until one complex plant burns for more than the entire pool holds, harming workers, surrounding households, and supply chains well beyond the payer's ledger.

### What the mean measures, and what the median holds still

An arithmetic **mean** adds every recorded value and divides the total evenly across the count of entries. Write $n \ge 1$ for the number of rows in a ledger and $X\_1, \dots, X\_n$ for the recorded outcomes, where each subscript indexes one entry:

$$\bar{X} = \frac{1}{n}\sum\_{i=1}^n X\_i$$

In direct terms, $\bar{X}$ equals total load divided by row count. A mean can forecast total expected expenditure across many rounds when the underlying conditions stay stable and well observed, yet it says nothing on its own about how evenly burden falls or what happens on a surge day.

Compare two ledgers of $n \ge 3$ shifts sharing the exact same positive average $m > 0$. On the first corridor, every shift carries the steady load $m$, so the mean is $\bar{X} = \frac{nm}{n} = m$. On the second corridor, $(n - 1)$ shifts carry zero waiting burden while one disrupted shift absorbs the entire cumulative load $nm$, so $\bar{X} = \frac{(n - 1)\cdot 0 + nm}{n} = m$ as well.

Now sort any list of observations from smallest to largest before reading its center. Parentheses around a subscript mark **sorted rank position** rather than original order in time: $X\_{(1)} \le X\_{(2)} \le \dots \le X\_{(n)}$ places the minimum at rank $1$ and the maximum at rank $n$.

The **median** $M$ sits at the central rank of that sorted line. When $n$ is odd, there is a unique middle entry at rank $(n + 1)/2$, so $M = X\_{((n+1)/2)}$. When $n$ is even, $M$ takes the halfway point between the two middle ranks, $\frac{1}{2}\bigl(X\_{(n/2)} + X\_{(n/2+1)}\bigr)$, which can land strictly between any actually observed days when outcomes cluster at opposite extremes. On our steady corridor every sorted rank equals $m$, giving $M = m$; on our single-spike corridor ($n \ge 3$), every rank up through $X\_{(n-1)}$ equals $0$, leaving $M = 0$ even as the spike grows without limit.

### How raising the top moves the average without touching the middle

Once $n \ge 3$, sort the entries and increase any observation whose **sorted position** sits strictly past the middle rank(s) (meaning past rank $(n + 1)/2$ when $n$ is odd, or past rank $n/2 + 1$ when $n$ is even) by some positive amount $d > 0$ while holding all other entries fixed. Because adding $d > 0$ cannot move that entry downward into or below the middle ranks, every entry up through the middle stays intact even if some entries tie at the same value, so $M$ does not budge while the total climbs by $d$ and the mean increases immediately by $d/n$.

The reverse movements also hold: raising a middle entry itself can push $M$ upward, and lowering a high entry below the middle rank can pull $M$ downward. Nor is the median immune to manipulation, because managers graded strictly on median wait times can keep the typical case tidy while piling severe delays onto the upper tail just past the middle rank. The mean tracks total divided by count, whereas the median tracks central rank, and neither number on its own captures upward-curving damage when load spikes arrive.

## 2. One spike and the convexity trap

To watch a single outlier pull the mean away from everyday experience, build a general **one-spike ledger** of $n \ge 3$ days. Let $(n - 1)$ ordinary days each experience baseline burden $b \ge 0$, and let one disrupted surge day carry baseline plus an extra batch $n\delta$ (with $\delta > 0$), reaching $b + n\delta$:

$$\bar{X} = \frac{(n - 1)b + (b + n\delta)}{n} = \frac{nb + n\delta}{n} = b + \delta$$

Since $n \ge 3$, the middle rank sits at $(n - 1)$ or below, so the median equals the quiet-day level $M = b$. Sizing staffing or reserves at $\bar{X} = b + \delta$ overshoots all $(n - 1)$ ordinary days by $\delta$, while still leaving the surge day short by $(n - 1)\delta$.

### Why curved overload hurts more than its average

Planning around an average breaks even more sharply once physical damage bends upward with overload. Across varying load $x$, three distinct cost curves separate the cases:

1. **Straight-line (linear) harm ($\phi(x) = a + cx$):** each extra rider, patient, or kilowatt above baseline adds the exact same extra harm $c$.
2. **Downward-curving (concave) harm:** each added unit of shock meets built-in slack or saturation that softens marginal injury.
3. **Upward-curving (convex) harm:** each additional step of load adds at least as much extra harm as the step before it (and strictly more whenever the curve bends strictly upward, like a hospital ward out of stretchers, a transmission cable overheating quadratically with current, or a floodwall overtopped above its crest).

Check a two-day comparison under simple quadratic overload harm $\phi(x) = x^2$ around any positive shared average load $m > 0$. Across two steady days with loads $(m, m)$, each day inflicts harm $m^2$, so average harm equals $m^2$. Across two uneven days with non-negative loads $(m - d, m + d)$ for any wobble $0 < d \le m$, the average load remains $\frac{(m - d) + (m + d)}{2} = m$, yet the two harms become $(m - d)^2$ and $(m + d)^2$:

$$\begin{aligned}
\frac{(m - d)^2 + (m + d)^2}{2} &= \frac{(m^2 - 2md + d^2) + (m^2 + 2md + d^2)}{2} \\\\
&= m^2 + d^2
\end{aligned}$$

The cross terms $-2md$ and $+2md$ cancel out, leaving true average harm equal to $m^2 + d^2$: evaluating overload damage at the mean load ($m^2$) misses the extra term $d^2 > 0$ created purely by oscillation.

### Jensen's inequality and the convexity gap

Before stating the general law, separate two related symbols carefully. Write $\bar{X}$ for the **sample average** computed from a finite recorded ledger, and recall $\mathbb{E}[X]$ from [Chapter 01](01-deciding-without-knowing.md) for the **expected value** (probability-weighted average) over a system's outcomes. To ensure that an expected value settles rather than blowing up to infinity, require finite absolute expectation $\mathbb{E}[\lvert X\rvert] < \infty$, meaning the positive and negative parts of $X$ do not grow without bound in average size.

Johan Jensen proved the fundamental convex comparison in 1906 across weighted sums and integrals (Jensen 1906), and probability theory extends the exact same inequality to expectation. Whenever a random outcome $X$ lies with certainty ($\mathbb{P}(X \in I) = 1$) inside a convex interval $I$, satisfies $\mathbb{E}[\lvert X\rvert] < \infty$, and faces a finite-valued convex harm function $\phi$ on $I$, expected harm sits at or above harm evaluated at the mean:

$$\mathbb{E}[\phi(X)] \ge \phi(\mathbb{E}[X])$$

Whenever $\phi$ is **strictly convex** (curving strictly upward everywhere on $I$) and $X$ actually varies ($\mathbb{P}(X = \mathbb{E}[X]) < 1$), strict inequality holds: $\mathbb{E}[\phi(X)] > \phi(\mathbb{E}[X])$. A finite-valued convex function $\phi$ on $I$ with $\mathbb{E}[\lvert X\rvert] < \infty$ already establishes the extended inequality $\mathbb{E}[\phi(X)] \ge \phi(\mathbb{E}[X])$ (allowing $\mathbb{E}[\phi(X)] = +\infty$), whereas defining the finite **convexity gap** (and the analogous finite reverse gap for concave harm) additionally requires finite expected harm ($\mathbb{E}[\lvert\phi(X)\rvert] < \infty$):

$$\Delta\_J = \mathbb{E}[\phi(X)] - \phi(\mathbb{E}[X])$$

Jensen's inequality compares two expected-cost calculations: if an institution prices or staffs a system by plugging average load into a convex cost curve ($\phi(\mathbb{E}[X])$), expected real damage is at least as large as that plugged-in budget (higher by $\Delta\_J \ge 0$, and strictly higher whenever strict convexity holds across varying load). Check that gap directly on the equally weighted one-spike ledger under $\phi(x) = x^2$ (using the ledger weight $1/n$ per entry):

$$\begin{aligned}
\mathbb{E}[\phi(X)] &= \frac{(n - 1)b^2 + (b + n\delta)^2}{n} \\\\
&= \frac{nb^2 + 2nb\delta + n^2\delta^2}{n} \\\\
&= (b + \delta)^2 + (n - 1)\delta^2
\end{aligned}$$

Since $\phi(\bar{X}) = (b + \delta)^2$, subtracting leaves $\Delta\_J = (n - 1)\delta^2$, growing linearly with every additional quiet day $n - 1$ and quadratically with the surge step $\delta$.

### Where the gap vanishes, reverses, or blows up

Three structural boundaries mark what Jensen's gap can and cannot tell you:

1. **Flat active segments, non-strict hinges, and mixed curvature ($\Delta\_J \le 0$ vs. $\Delta\_J > 0$):** Equality $\Delta\_J = 0$ does not require $X$ to be constant or $\phi$ to be globally straight; it holds whenever $\phi$ traces a straight line across the range $X$ actually visits. Conversely, strict convexity is **sufficient, not necessary**, for $\Delta\_J > 0$: a threshold penalty $\phi(x) = \max(0, x - t)$ is flat below $t$ and linear above $t$, yet creates $\Delta\_J > 0$ once loads cross both sides of $t$. Purely concave functions reverse the inequality, making harm at the average an upper bound rather than an understatement.
2. **Tails and moments:** Outcomes whose extreme probabilities decay rapidly have a **light tail** (or stay **bounded** inside fixed limits), whereas systems where extreme surges remain non-negligible far from the middle have a **heavy tail**. A **moment** averages powers of outcomes: the first moment is the mean ($\mathbb{E}[X]$), the second moment averages squared outcomes ($\mathbb{E}[X^2]$), and variance measures squared deviations from the mean.
3. **Three divergence regimes and tail-index limits:** Consider a non-negative **Pareto survival tail** whose probability of exceeding a large load $x \ge x\_0 > 0$ drops like $x^{-\alpha}$ ($\alpha > 0$), where smaller $\alpha$ means slower decay and heavier extremes. Splitting large loads into doubling bands $(2^j, 2^{j+1}]$ pairs rarer bands (probability shrinking by $2^{-\alpha}$) with larger moment powers $x^r$ (growing by $2^r$), multiplying each band's contribution by $2^{r - \alpha}$. That geometric ratio fixes three regimes (developed formally in [Distribution and Moment](31-distribution-and-moment.md) and [Appendix A](appendix-a-mathematics.md)):
   - For $\alpha > 2$, both population mean ($r = 1$) and variance ($r = 2$) stay finite, keeping quadratic $\Delta\_J$ finite.
   - For $1 < \alpha \le 2$, population mean remains finite while population variance explodes (unless damped by logarithmic boundary factors at $\alpha = 2$), driving quadratic $\Delta\_J = +\infty$.
   - For $\alpha \le 1$, even the mean $\mathbb{E}[\lvert X\rvert]$ diverges, so $\phi(\mathbb{E}[X])$ ceases to exist.

   Keep three claims strictly separate: a finite spreadsheet, a fitted tail index, and a finite population variance. Every finite ledger has finite sample spread, and finite-sample tail estimates such as Bruce Hill's (1975) upper log-spacing estimator $\hat{\xi}\_{\mathrm{Hill}}(k) = \frac{1}{k}\sum\_{i=1}^k \log\bigl(X\_{(n-i+1)} / X\_{(n-k)}\bigr)$ ($\hat{\alpha}\_{k,n} = 1/\hat{\xi}\_{\mathrm{Hill}}(k)$) can neither prove finite population moments nor extrapolate reliably if $k$ reaches outside the power-law tail (making precautionary cutoffs around $\hat{\alpha} \le 2$ essential).

When overload harm bends upward, oscillation around the mean yields a non-negative convexity gap ($\Delta\_J \ge 0$), turning strictly positive whenever loads span a **strictly convex region of $\phi$**. Moving from **World** harm to **Archive** measurement, the next section traces how wide individual rows swing and how total harm concentrates in the worst tail.

## 3. Spread and shape

Spread is the second feature an average erases, and one-sided concentration is the third.

Compare two municipal bus routes sharing the exact same scheduled average wait time $m > 0$. On Route A, observed wait times hover closely around their average $\bar{X} = m$, with every row satisfying $X\_i \ge m(1 - 1/c)$. On Route B, buses bunch in traffic so every deviation $(X\_i - m)$ is stretched by a constant scale factor $c > 1$, guaranteeing non-negative wait times $Y\_i = m + c(X\_i - m) \ge 0$ with the identical average $\bar{Y} = m$. Averaged over all riders, the timetable claims equal performance, even though Route B leaves riders stranded for long stretches.

### Measuring deviations and choosing the right denominator

Why not simply average the raw deviations $(X\_i - \bar{X})$? Because positive delays above the mean and negative surprises below the mean always cancel out identically: $\sum\_{i=1}^n (X\_i - \bar{X}) = 0$.

Squaring each signed **deviation** $(X\_i - \bar{X})^2$ makes every departure from the center non-negative and weights big departures heavily; dividing by a row count gives the average squared gap (variance), and taking the square root brings the spread back to the original units (minutes, meters, or work hours).

Before dividing, name your measurement target, because two denominators answer different questions:

- Divide by $n$ when you want the exact descriptive spread of a complete, closed ledger itself (which matches the $1/n$ empirical weighting used in Section 2's $\Delta\_J = (n - 1)\delta^2$).
- Divide by $n - 1$ (for $n \ge 2$) when treating your ledger as an independent sample from the same target population to estimate its variance. Because the $n$ deviations from the sample average always sum to zero ($\sum\_{i=1}^n (X\_i - \bar{X}) = 0$), once any $n - 1$ deviations are chosen the last one is fixed automatically, leaving $n - 1$ **free residual coordinates** (though those centered deviations correlate with one another rather than acting as statistically independent random variables). Separately, centering on the sample mean $\bar{X}$ rather than the unknown population mean pulls the sum of squared sample deviations slightly downward on average; dividing by $n - 1$ cancels that shrinkage factor exactly and makes the **sample variance** $s^2$ unbiased under independent, finite-variance draws from that population (though its square root $s$ remains slightly biased downward in small samples, and dividing by $n - 1$ never fixes correlated or repeated shocks).

With that target fixed, the **sample standard deviation** $s$ is:

$$s = \sqrt{\frac{1}{n - 1}\sum\_{i=1}^n (X\_i - \bar{X})^2}$$

Stretching every deviation on Route B by $c > 1$ multiplies each squared term by $c^2$, so the standard deviation becomes $s\_Y = c\mkern3mu s\_X$ without shifting the mean at all. On the one-spike ledger of $(n - 1)$ entries at $b$ and one spike at $b + n\delta$ (mean $b + \delta$), the $(n - 1)$ baseline deviations equal $-\delta$ while the single spike deviation equals $(n - 1)\delta$:

$$\begin{aligned}
\sum\_{i=1}^n (X\_i - \bar{X})^2 &= (n - 1)\delta^2 + (n - 1)^2\delta^2 \\\\
&= n(n - 1)\delta^2
\end{aligned}$$

Dividing by $n - 1$ yields sample variance $n\delta^2$ and $s = \delta\sqrt{n}$ (while dividing by $n$ yields exact descriptive variance $(n - 1)\delta^2 = \Delta\_J$).

### Top-slice concentration and reporting discipline

Standard deviation still treats upside and downside deviations alike. Whenever non-negative losses ($X\_i \ge 0$, summing to $\sum\_{i=1}^n X\_i > 0$) lean heavily toward the upper end, ask what share of total recorded harm comes strictly from the worst $k$ rows out of $n$ ($1 \le k \le n$). Using the sorted list $X\_{(1)} \le \dots \le X\_{(n)}$, define the **top-$k$ concentration share** $C\_k$:

$$\begin{aligned}
C\_k &= \frac{\sum\_{i=n-k+1}^{n} X\_{(i)}}{\sum\_{i=1}^{n} X\_i} \\\\
&\quad \left(X\_i \ge 0,\mkern5mu \sum\_{i=1}^{n} X\_i > 0,\mkern5mu 1 \le k \le n\right)
\end{aligned}$$

Requiring $X\_i \ge 0$ and a positive sum prevents negative gains and positive losses from netting near zero and blowing up the ratio above $1$. Across valid non-negative ledgers, $C\_k$ always satisfies the bounds $k/n \le C\_k \le 1$: equality at $k/n$ holds when all rows match, meaning the top $k$ rows carry at least the share $k/n$ of total burden (if boundary rows tie, choosing which equal row gets listed does not change the sum). On the one-spike ledger ($b \ge 0, \delta > 0$), the single worst day ($k = 1$) carries share:

$$C\_1 = \frac{b + n\delta}{n(b + \delta)}$$

When baseline burden $b$ is tiny compared to the per-period excess increment $\delta$ (so total baseline $(n - 1)b$ stays negligible beside the excess surge $n\delta$), that single row drives $C\_1$ arbitrarily close to $1$.

Yet concentration ratios carry three manipulation hazards inside institutions:

1. **Scale blindness:** Multiplying every loss in the archive by any positive factor $c > 0$ leaves $C\_k$ unchanged while multiplying total recorded burden (and nonlinear physical ruin can accelerate even faster); always report total cumulative burden and the row fraction $k/n$ alongside $C\_k$.
2. **Case splitting and reclassifying:** Whoever logs incidents defines what counts as "one row," so slicing a major disaster into fragmented sub-tickets **can** lower $C\_1$ on paper (whenever the unique largest incident is divided into smaller pieces without changing total harm), **can** push individual sub-tickets beneath a per-event contractual cap $K$, and **can** distort row-based quantiles $q\_p$ and Expected Shortfall without reducing physical harm, just as merging or reclassifying distinct shocks can skew period totals in the opposite direction. Reporting must therefore lock an **ex-ante physical incident criterion** together with an **aggregate period exposure ledger** carrying a **pre-registered period window and cluster-grouping rule**, with rule-setting and compliance auditing assigned to **separate, independently appointed public or community-oversight bodies** (never the capped payer).
3. **Cherry-picking summaries:** Never allow an administrative report to present mean, median, $s$, or $C\_k$ alone; hiding dispersion or total burden behind a favorable single indicator obscures the real risk profile.

Once steady averages conceal wide spread and top-slice concentration inside the **Archive**, that distortion travels into the **Institution** whenever budgets, intake doors, and liability caps treat the summary as complete.

## 4. Why plans break: Skewed archives, caps, and collective limits

Staffing a clinic, electrical grid, or flood barrier strictly to calm averages treats shared infrastructure like a private profit ledger rather than a collective survival margin. Across the **spiral funnel** connecting **World**, **Archive**, and **Institution**, trimming staff or reserves down to average demand strips physical tolerance and shifts surge injuries onto frontline workers and exposed neighbors.

Georges Canguilhem (1943/1966) showed that biological health rests on physiological slack to absorb unexpected environmental shifts rather than clinging to a rigid statistical average. Borrowing that idea strictly as an **analogy** (and honoring Canguilhem's explicit distinction between living organisms and social or technical institutions), shared infrastructure likewise endures only by holding physical reserves above typical load.

### Why bigger biased tables still miss the mark

Adding more rows to an institutional database does not by itself rescue a skewed intake door. Define a target wait population of $N$ verified arrivals at a neighborhood clinic door, with $R\_i \in \{0, 1\}$ marking whether arrival $i$ reached the clinic register ($n = \sum\_{i=1}^N R\_i$, recorded coverage $f = n/N \in (0, 1)$). Whenever recording tracks the outcome, Xiao-Li Meng (2018) proved through the **Big Data Paradox** that mean estimation error factorizes into three pieces: the population correlation $\rho\_{R,X}$ between recording and wait time, the dropout factor $\sqrt{(1 - f)/f}$, and the population spread $\sigma\_X$ (derived in full in [Who Is Missing From the Table](06-who-is-missing-from-the-table.md)). Whenever recurring selective omission (such as long-wait walkouts) keeps that error product bounded away from zero, estimation error persists as $N$ grows while naive error bars shrink around the biased mean. Post-hoc weights $W\_i \ge 0$ cannot cure selection either when weighted inclusion $\tilde{R}\_i = W\_i R\_i$ still tracks $X\_i$, and uneven weights add Kish's (1965) weight-dispersion inflation $1 + \mathrm{CV}\_W^2$ (reducing effective coverage to $f\_w = f/(1 + \mathrm{CV}\_W^2)$). Bounding error requires independent external frames and outcome checks rather than trusting raw table size.

### Quantiles, coherent tail averages, and gaming warnings

When worst-case harm threatens irreversible damage, analysts look beyond the mean to cutoff values and upper tail slices. Choose a cutoff level $p \in (0, 1)$ targeting the worst-tail share $(1 - p)$ above the line. A **quantile** $q\_p$ is the leftmost point on the loss scale where cumulative probability first reaches or exceeds $p$. To measure average damage across that worst $(1 - p)$ slice, Carlo Acerbi and Dirk Tasche (2002) defined **Expected Shortfall** ($\mathrm{ES}\_p$), a coherent, subadditive tail risk measure (requiring $\mathbb{E}[X^+] < \infty$, where $X^+ = \max(0, X)$) that properly blends mass strictly above $q\_p$ with any remaining tail share tied right at $q\_p$: for four equally likely shifts $\{0, 4, 4, 8\}$ at $p = 1/2$, $q\_{1/2} = 4$ and $\mathrm{ES}\_{1/2} = (8 + 4)/2 = 6$, rather than $8$.

Even coherent tail metrics can be gamed if used carelessly:

- **Below-cutoff piling:** Reporting a quantile alone gives managers an incentive to cram losses just below $q\_p$ where the cutoff fails to see them.
- **Lack of standalone elicitability:** Tilmann Gneiting (2011) proved that Expected Shortfall is not **elicitable** (able to be graded honestly by a single-target scoring rule) across rich distribution classes. Tobias Fissler and Johanna Ziegel (2016) proved that scoring the pair $(q\_p, \mathrm{ES}\_p)$ jointly makes them elicitable under finite first moment and unique $q\_p$. An independent oversight body must pre-register one strictly consistent Fissler-Ziegel score beforehand, reverting to physical survival floors whenever tail data fall short or backtests fail.
- **Cap and door blindness:** Even a pre-sealed joint score turns blind when fed capped payouts $\min(X, K)$ or filtered intake counts instead of independently measured uncapped physical harm $X$.

Under sparse, shifting records where parameter-estimation variance overwhelms model fits, **estimation-free heuristics** often outperform fragile fitted models (Neth & Gigerenzer 2015). Andrew Haldane and Vasileios Madouros (2012) documented an analogous empirical contrast for **simple unweighted regulatory backstops** in banking: unweighted leverage ratios outperformed complex Basel risk-weighted capital models across large complex global banks, whereas the empirical ranking **reversed among smaller, simpler US banks**. Simple physical survival floors serve here strictly as mandatory governance backstops backed by independent physical adequacy evidence.

### What the archive exposes and what contractual caps hide

Before trusting external reports, check internal clues already visible inside the archive:

- A large gap separating $\bar{X}$ far above $M$ already warns that upper extremes are pulling the average away from ordinary days.
- Arithmetic averages cannot merge incompatible scales or ordinal triage ranks as though equal intervals existed (and ratios further require a ratio scale with a genuine zero point).

Beware especially of contractual ceilings and limited-liability caps. Write $X \ge 0$ strictly for **total physical harm per audited incident** (defined by the independent physical incident boundary, whether formally claimed or missed at a skewed intake door). An insurer, contractor, or municipal agency sets its contractual payment limit $K > 0$, while an independent standards body defines the **ex-ante unit conversion** placing physical harm $X$ and monetary payout on the same shared physical or replacement-cost scale (never downgraded or reclassified post-shock to shrink protection, while always permitting prospective upward safety revisions), so the payer books only the **capped ledger amount** $\min(X, K)$ on its own balance sheet. The payout identity below separates each event's values only when the **contractual occurrence definition matches that independent physical incident criterion** (making documented contract-to-incident reconciliation and the aggregate period ledger indispensable whenever contracts partition occurrences differently):

$$X = \min(X, K) + \max(0, X - K)$$

Even when occurrence definitions match, actual cash paid $P$ by the fixed payment cutoff date can fall strictly below both nominal cap $\min(X, K)$ and **reconciled contractual obligation due** $D \ge 0$ (the sum owed under the contract after verified deductibles or exclusions, satisfying $D \le \min(X, K)$ on a matched single-occurrence cap). Tracking contractual obligation $D$ alongside actual cash paid $P$ on that calibrated scale separates total physical shortfall into above-cap overflow, uncovered deductible or exclusion gap, and **unpaid contractual obligation** owed by the payer:

$$\begin{aligned}
X - P &= \max(0, X - K) + \bigl[\min(X, K) - D\bigr] \\\\
&\quad + (D - P)
\end{aligned}$$

Whenever contracts split or merge physical incidents or share aggregate limits, multiple claims from one event can exceed a single contract limit $K$ and turn naive subtraction $\min(X, K) - D$ negative. Independent monitoring therefore reconciles contract claims to physical incidents on a fixed payment cutoff date, separating uncovered deductibles ($\min(X, K) - D$) from unpaid contractual obligations ($D - P$) and barring cross-incident or cross-claimant netting ($\sum\_{i,c} \max(0, D\_{i,c} - P\_{i,c})$). Any unverified allocation stays **unresolved**, keeping physical survival floors locked rather than defaulting to zero.

That cap $K$ limits only the **payer's bill**, never the physical fire, flood, outage, or untreated clinic harm in the World, while unsubmitted damage excluded at the door and unpaid overflow $\max(0, X - K)$ vanish from corporate ledgers unless tracked together with $D$ and $P$. Under any convex harm function $\phi$, Jensen's inequality still holds over capped amounts ($\mathbb{E}[\phi(\min(X, K))] \ge \phi(\mathbb{E}[\min(X, K)])$), and whenever $\phi$ is non-decreasing convex on $[0, \infty)$ with finite $\mathbb{E}[X]$ and $\mathbb{E}[\phi(X)]$ over the exact same incident population, capping shrinks the apparent convexity gap ($\Delta\_J(\min(X, K)) \le \Delta\_J(X)$) without reducing physical harm. Identical capped payouts $\min(X, K)$ can hide arbitrarily different physical overflow $\max(0, X - K)$, so bounding overflow requires independent physical damage measurements rather than extrapolation from capped ledgers. Caps also twist summary statistics: a cap below the population median piles the entire upper half of probability at $K$, hiding real severity behind an apparently orderly average.

When a cap $K$ stabilizes $\mathbb{E}[\min(X, K)]$, **who sets and amends standards**, **who absorbs overflow $\max(0, X - K)$, exclusions $\min(X, K) - D$, and unpaid obligations $D - P$**, and **how much harm stays uncompensated** vanish unless audited alongside $K$. Otherwise uncompensated harm lands on uninsured workers, households, public clinics, or ecosystem sinks, repeating Chapter 01's **asymmetric risk externalization** and failing the Prologue's **Arrow Test** (asking whether exposed people hold real power to reopen the frame while institutions absorb adjustment costs instead of pushing failure downward).

Keeping that ledger honest requires four foundational fail-closed institutional anchors (developed in full institutional mechanics in [Institution, Incentive, Metric](40-institution-incentive-metric.md) and [The Triad and the Minimum](41-the-triad-and-the-minimum.md)):

1. **Three-part-independent oversight:** Monitors, standards bodies, and arbiters cannot be funded, staffed, or renewed by the operators they audit. They require insulated public or judicial funding, strict conflict barriers separating record auditing from dispute judgment, and an open versioned registry where rules and survival floors can only be amended via **strictly prospective**, publicly reasoned steps.
2. **Pre-funded redress and funded community standing:** Exposed residents and workers inside or near a hazard border hold funded standing to contest records, caps, and borders. Upfront redress draws from a ring-fenced, bankruptcy-protected first-loss reserve sized to independently certified upper-tail stress bounds on uncovered shortfall ($X - D$) rather than averages, backed by anti-pass-through rules so costs cannot quietly be shifted back onto wages, prices, or maintenance.
3. **Fail-closed physical survival floors:** Missing disclosures, failed tail backtests, unverified allocations, or arbiter silence never lift protective limits; operations remain locked onto pre-committed **physical survival floors** set under precautionary precedence until independent verification restores eligibility.
4. **Tail stability checks across thresholds:** Where records suffice to inspect extremes, specialists test tail stability across multiple high thresholds with uncertainty bands instead of anchoring on one cap (McNeil 1997; Embrechts, Klüppelberg & Mikosch 1997).

### Four diagnostic tests before trusting an average

Before an institution relies on an average to size a reserve or schedule, four intuitive checks (**H1–H4**) determine whether mean-based sizing is even coherent. Passing them never certifies an average-sized buffer as safe against extreme shocks; failing any check, or leaving it **unresolved** for lack of independent evidence, disqualifies mean-based sizing and locks operations onto pre-committed **physical survival floors**:

1. **H1 (Curvature and shock accumulation):** Check whether overload harm $\phi$ stays affine or concave across the entire justified operating range (not merely on calm past observations) and whether consecutive shocks add cleanly rather than compounding through carryover queues or depletion. Any upward hinge $\max(0, x - t)$ or cascading backlog fails H1.
2. **H2 (Reconciled accounting and governed redress):** Reconcile uncapped physical harm $X$, contractual obligation $D$, and actual cash paid $P$ per physical incident and claimant without cross-claimant netting, and verify that funded community standing, tail-sized first-loss reserves, and anti-pass-through enforcement protect exposed third parties.
3. **H3 (Tail decay, clustering, and feasible dispatch):** Test tail stability ($\hat{\alpha} \le 2$ or multi-threshold disagreement fails or locks unresolved), check for temporal clustering and regime breaks (since clustered losses defeat single-period marginals), and verify one jointly feasible physical dispatch plan across simultaneous demand checkpoints.
4. **H4 (External frame and matching units):** Verify that target count $N$ and recorded count $n$ match the exact same physical units against an independent external frame, and bound weighted mean error via Meng's identity within pre-registered tolerance.

> **Where the model breaks in practice (Domain boundary):** Sizing reserves strictly to the mean breaks down whenever harm curves bend or hinge upward inside the operating range, shocks compound across consecutive periods, or contractual caps $K$ hide overflow $\max(0, X - K)$, exclusions $\min(X, K) - D$, and unpaid obligations $D - P$ while shrinking the ledger gap $\Delta\_J(\min(X, K)) \le \Delta\_J(X)$. Heavy tails break mean sizing when moments diverge or clustering holds: under non-negative exact Pareto decay, finite mean with infinite variance ($1 < \alpha \le 2$) keeps Expected Shortfall finite while sample squared spread diverges in the limit, whereas infinite mean ($\alpha \le 1$) makes Expected Shortfall diverge too (even when quantiles and capped means stay finite). Biased intake doors keep weighted error persistent as row counts grow whenever Meng's product of correlation $\rho\_{\tilde{R},X}$, effective dropout $\sqrt{(1 - f\_w)/f\_w}$, and spread $\sigma\_X$ stays bounded away from zero (Meng 2018).
>
> When short or unstable histories break estimation, **estimation-free heuristics often outperform fragile parameter fits** whenever parameter-estimation variance dominates (Neth & Gigerenzer 2015), and simple unweighted regulatory backstops outperformed complex Basel risk-weighted models among large global banks while reversing across smaller, simpler US banks (Haldane & Madouros 2012). When records do suffice ($\mathbb{E}[\lvert X\rvert] < \infty$ and unique $q\_p$), oversight pre-registers one strictly consistent Fissler-Ziegel score to audit $(q\_p, \mathrm{ES}\_p)$ jointly on uncapped $X$ (Gneiting 2011; Fissler & Ziegel 2016; Acerbi & Tasche 2002) alongside multi-threshold tail checks (McNeil 1997; Embrechts, Klüppelberg & Mikosch 1997), reverting automatically to physical survival floors whenever checks fail or stay unresolved.
>
> **Institutional brake:** Failing or leaving unresolved any **H1–H4** check, losing tail backtest eligibility, or missing a verified disclosure deadline stops mean-based sizing immediately and activates physical survival floors backed by **three-part-independent oversight**, **pre-funded redress**, **funded community standing**, and **strictly prospective** attested reopening ([Institution, Incentive, Metric](40-institution-incentive-metric.md); [The Triad and the Minimum](41-the-triad-and-the-minimum.md)).

> **Practice audit (no answer key):** First, trace one omitted clinic arrival ($R\_i = 0$), one unreached resident, or one unpaid obligation ($P < D \le \min(X, K) \le X$) in a schedule or ledger affecting you (**World**). Second, inspect the archive's mean-to-median gap, top-$k$ share, and reconciled obligations, marking any unverified record as **unresolved** rather than zero (**Archive**). Third, check whether oversight is genuinely independent, whether exposed communities have standing to contest caps and borders, and whether physical survival floors activate automatically when evidence is missing (**Institution**).

Sizing a reserve against variable losses therefore turns on three separable questions rather than one summary number: *What is expected on average? What can exhaust the physical buffer before recovery? Who absorbs what the archive omits or caps?*

## Bridge

Evaluating damage at mean exposure understates expected harm whenever exposure varies across states with strictly convex overload costs, even when every single shock stays finite. Even when both mean and variance remain finite, one severe extreme shock can still exhaust a finite physical buffer before repairs restore capacity, so moment divergence acts as an even sharper alarm rather than a prerequisite for ruin; when hazards stem from heavy-tailed distributions whose variance or mean breaks down altogether, a single extreme draw can dominate an entire archive overnight. [The Biggest Number in the Room](03-the-biggest-number-in-the-room.md) examines those extreme tail shocks and the physical survival buffers required to outlast repair and recovery clocks.
