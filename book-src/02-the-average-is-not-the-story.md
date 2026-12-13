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
      <stop offset="100%" stop-color="#451a03"/>
    </radialGradient>
    <linearGradient id="ch02-gold-mira" x1="54" y1="48" x2="84" y2="82" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#fef08a"/>
      <stop offset="45%" stop-color="#fbbf24"/>
      <stop offset="100%" stop-color="#d97706"/>
    </linearGradient>
    <radialGradient id="ch02-gold-core" cx="38%" cy="35%" r="65%">
      <stop offset="0%" stop-color="#ffffff"/>
      <stop offset="35%" stop-color="#fde047"/>
      <stop offset="100%" stop-color="#d97706"/>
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
      <circle cx="64" cy="62" r="7.4" fill="var(--logo-node-bg, #e2e8f0)"/>
      <circle cx="64" cy="62" r="6.4" fill="url(#ch02-pupil)" stroke="url(#ch02-gold-mira)" stroke-width="2.4"/>
      <line x1="54.4" y1="62" x2="59.8" y2="62" stroke="url(#ch02-gold-mira)" stroke-width="2.4" stroke-linecap="round"/>
      <line x1="68.2" y1="62" x2="73.6" y2="62" stroke="url(#ch02-gold-mira)" stroke-width="2.4" stroke-linecap="round"/>
      <line x1="64" y1="52.4" x2="64" y2="57.8" stroke="url(#ch02-gold-mira)" stroke-width="2.4" stroke-linecap="round"/>
      <line x1="64" y1="66.2" x2="64" y2="71.6" stroke="url(#ch02-gold-mira)" stroke-width="2.4" stroke-linecap="round"/>
      <circle cx="64" cy="62" r="2.2" fill="url(#ch02-gold-core)"/>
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

1. **Recognize in the world:** Spot situations where steady averages conceal wild swings and upward-curving damage, and construct two datasets with identical means but radically different tail risks.
2. **Audit the record:** Compute the sample mean, median, standard deviation, top-$k$ concentration share $C\_k$, and Jensen's convexity gap $\Delta\_J$, and verify whether a huge spreadsheet merely repeats a skewed intake door.
3. **Declare the institutional limit:** Explain why planning reserves around mean loss underfunds volatile or heavy-tailed systems, and name the four conditions required before an average becomes safe to use.

## 1. One number for many cases

A reinsurance manager prices industrial fire cover for the coming year. She looks back at historical
fire claims, computes the arithmetic average severity per claim, sets the per-claim reserve buffer
around that average, and reports a balanced ledger. Months later an industrial complex burns for a sum
the buffer cannot cover. The reserve is gone in an afternoon.

Ordinary arithmetic shows why. A football team scores $2$, $0$, $3$, $1$, and $4$ goals in five matches; add them up ($10$) and divide by $5$, and the average is $2$. As a summary that is honest. As a forecast it says nothing, because two teams can both average $2$ and be nothing alike. One scores $2$ every week. The other scores $0$, $0$, $0$, $0$, and $10$.

Now line each team's scores up from smallest to largest and point at the middle one. That middle value is the **median**. For the steady team ($2, 2, 2, 2, 2$), both the average and the median are $2$. For the feast-or-famine team ($0, 0, 0, 0, 10$), the average is $2$ while the median is $0$. If that single $10$-goal explosion turns into $100$, the average jumps to $20$ while the middle score stays $0$.

Let us write that simple contrast down in symbols. For $n \ge 1$ observations $X\_1, \dots, X\_n$, the arithmetic **mean** (average) $\bar{X}$ adds them up and divides by the count $n$:

$$\bar{X} = \frac{1}{n}\sum\_{i=1}^n X\_i$$

In plain words, sum all $n$ observations indexed by $i$ from $1$ to $n$, and share that total equally across all $n$ rows. Sort the same numbers from smallest $X\_{(1)}$ to largest $X\_{(n)}$, and the **median** $M$ sits at the middle position (or halfway between the two middle values $X\_{(n/2)}$ and $X\_{(n/2+1)}$ when $n$ is even). For $n \ge 3$, raise any observation whose rank sits strictly past the middle position(s), meaning past $X\_{((n+1)/2)}$ when $n$ is odd or past $X\_{(n/2+1)}$ when $n$ is even, and $\bar{X}$ climbs immediately while $M$ stays put. The mean tells you total divided by count, not a typical day. In a skewed ledger, **the median captures a typical single event while hiding the rare blowups that drive total damage, whereas the mean scales the total while hiding spread and volatility.**

## 2. A hundred numbers and the convexity trap

Here is an example small enough to check by hand. Ninety-nine measurements equal $1$, one equals
$1{,}001$, and the average is $11$:

$$\bar{X} = \frac{99 \times 1 + 1 \times 1001}{100} = \frac{1100}{100} = 11$$

In plain words, $99$ ones plus one $1{,}001$ makes $1{,}100$ in total, which divided by $100$ items gives an average of $11$. Almost every value is $1$ and one is a thousand times bigger. Plan on $11$ and you are wrong ninety-nine times out of a hundred, and catastrophically wrong once. Since $n = 100$ is even, the median $M$ averages the fiftieth and fifty-first sorted entries, both equal to $1$, so $M = 1$.

Now notice why averages betray plans even faster when real damage bends upward. Imagine a power grid or hospital ward: running slightly below capacity causes minor delay, whereas running well above capacity triggers blackouts or jammed hallways. When each extra step of overload hurts *more* than the previous step (so the penalty curve bends upward like a bowl), we call the penalty **convex**.

Check a two-day toy example with quadratic harm $\phi(x) = x^2$. Suppose over two steady days your overload is $2$ and $2$: the average overload is $2$, the harm each day is $2^2 = 4$, and the average harm is $4$. Now suppose over two bumpy days your overload is $0$ and $4$: the average overload is *still* $(0 + 4)/2 = 2$, yet the harms are $0^2 = 0$ and $4^2 = 16$, making the average harm $(0 + 16)/2 = 8$, twice as high. Harm evaluated at the average ($2^2 = 4$) understates the true average harm ($8$). Evaluating a decision's loss $L$ at an average severity repeats the exact same trap whenever real harm curves upward.

Johan Jensen proved this general rule in 1906 (Jensen 1906). Write $X$ for a random outcome with finite mean ($\mathbb{E}[|X|] < \infty$), $\mathbb{E}$ for expectation, and $\phi$ for any strictly upward-curving (strictly convex) finite-valued harm function across outcomes that actually vary:

$$\mathbb{E}[\phi(X)] > \phi(\mathbb{E}[X])$$

In plain words, **the average of a curved-upward harm is strictly greater than the harm of the average.** Whenever expected harm is also finite ($\mathbb{E}[|\phi(X)|] < \infty$), plugging an average forecast into a curved cost curve leaves your budget short by the finite **convexity gap** $\Delta\_J = \mathbb{E}[\phi(X)] - \phi(\mathbb{E}[X])$.

On our ninety-nine ones and single $1{,}001$ under quadratic harm $\phi(x) = x^2$, plugging in the average gives $\phi(\bar{X}) = 11^2 = 121$, while averaging the actual squared harms gives $\mathbb{E}[X^2] = \frac{99 \times 1^2 + 1 \times 1001^2}{100} = 10{,}021$. The hidden budget hole is $\Delta\_J = 10{,}021 - 121 = 9{,}900$, over eighty times the naive estimate.

Two simple boundaries govern that gap:

1. **Flat marginal costs or zero wobble ($\Delta\_J = 0$):** If costs climb along a straight line (constant marginal cost per unit of overload, $\phi(x) = a + bx$) or every day looks identical, there is no convexity gap (while concave costs bend downward and make harm at the average an upper bound rather than an understatement).
2. **Exploding extreme shocks:** When huge outliers dominate so severely that expected curved damage diverges (or the underlying mean or variance itself fails to exist), sample averages jump unpredictably from one shock to the next. Instead of trusting a sample average, analysts inspect how fast extreme values thin out across high cutoffs (Hill 1975) and verify whether finite moments exist at all.

## 3. Spread and shape

Spread is the second thing an average erases, and lopsided concentration is the third.

Two classes average $70$ on the same test. One class scores $68, 69, 70, 71, 72$; the other scores $40, 55, 70, 85, 100$. In the first, everyone is in roughly the same place; in the second, half the room is lost and half is bored. To measure how wide values scatter around their mean $\bar{X}$, take each value's gap from the mean ($X\_i - \bar{X}$), square it so positives and negatives do not cancel out, average those squared gaps over $n - 1$ (for a sample of $n \ge 2$ rows), and take the square root to return to the original units. That gives the **sample standard deviation** $s$:

$$s = \sqrt{\frac{1}{n - 1}\sum\_{i=1}^n (X\_i - \bar{X})^2}$$

In plain words, standard deviation squares each gap from the mean, averages over $n - 1$, and takes the square root to bring spread back to the original units. Check the two classes by hand: for $68, 69, 70, 71, 72$, the gaps are $-2, -1, 0, +1, +2$, their squares add to $4 + 1 + 0 + 1 + 4 = 10$, and $s = \sqrt{10/4} = \sqrt{2.5} \approx 1.58$. For $40, 55, 70, 85, 100$, the gaps are $-30, -15, 0, +15, +30$, their squares add to $900 + 225 + 0 + 225 + 900 = 2{,}250$, and $s = \sqrt{2250/4} = \sqrt{562.5} \approx 23.72$, fifteen times wider on the exact same average.

Yet spread alone still treats upward and downward surprises symmetrically. When non-negative losses ($X\_i \ge 0$, summing to a positive total) lean heavily to one side, we also ask how much of the entire damage comes from just the worst $k$ cases out of $n$ (for $1 \le k \le n$). Using the sorted values $X\_{(1)}, \dots, X\_{(n)}$, the **top-$k$ concentration share** $C\_k$ is:

$$C\_k = \frac{\sum\_{i=n-k+1}^{n} X\_{(i)}}{\sum\_{i=1}^{n} X\_i} \qquad \left(X\_i \ge 0,\mkern5mu \sum\_{i=1}^{n} X\_i > 0,\mkern5mu 1 \le k \le n\right)$$

In plain words, add up the $k$ biggest values in the sorted list and divide by the sum of all $n$ values to see how much of the whole burden sits in the top slice. Two quick checks bracket it. If everyone is identical, the top $k$ rows hold exactly $k/n$ of the total: the top $1\unicode{x25}$ holds $1\unicode{x25}$. In our ninety-nine ones plus one $1{,}001$, the single largest row ($k = 1$, just $1\unicode{x25}$ of rows) holds $C\_1 = 1001 / 1100 = 91.0\unicode{x25}$ of the entire sum. Real failures live in spread and concentration, not in the average.

## 4. Why plans break: Big data and the illusion of certainty

Planning around an average bets that the unusual day will not arrive while the plan runs. A hospital staffed for average arrivals jams during a flu surge; a bridge built for average wind snaps in a gale, reflecting Georges Canguilhem's (1943/1966) observation that living health depends on flexible margins rather than clinging to a static norm.

Piling up huge amounts of data does not fix a blind average either. If an app survey misses older residents or a program follow-up tracks only graduates who stayed in touch, Xiao-Li Meng (2018) proved with the **Big Data Paradox** that adding a million more rows through the same skewed intake door shrinks error bars around the wrong center instead of curing bias.

When stakes are high, analysts therefore look beyond the mean to upper percentiles (cutoff ranks called **quantiles**, marking the boundary below which a chosen share of outcomes sits) and to **Expected Shortfall** (the average loss inside the worst slice of outcomes above that cutoff), a coherent tail measure analyzed by Carlo Acerbi and Dirk Tasche (Acerbi & Tasche 2002), while keeping simple structural floors in reserve, because simple rules often beat fragile models fitted to short or shifting records (Neth & Gigerenzer 2015; Haldane & Madouros 2012).

### What the average hides, and what bounds it

An archive often exposes its own mean: when the mean sits far above the median, skewness and extreme cases are already pulling the ledger apart. Nor can an arithmetic average combine incompatible units or ordered grades as if they were interchangeable money or meters.

Nor does a contractual ceiling or payout cap make the average safe. Suppose an insurer caps non-negative claims $X \ge 0$ at some limit $K > 0$ (distinct from the top-$k$ count $k$ above, so no payout on its books exceeds $\min(X, K)$). That cap truncates the *payer's bill*, never the real physical fire or flood damage. Curved harm on the capped payout $\min(X, K)$ still leaves expected convex payout cost at or above cost at the capped average ($\mathbb{E}[\phi(\min(X, K))] \ge \phi(\mathbb{E}[\min(X, K)])$, strictly above whenever capped values vary under strictly convex $\phi$, while on right-skewed losses a high cap can still leave the capped mean above the median whereas a cap below the median piles all upper outcomes onto the ceiling), and every dollar of damage above $K$ spills silently onto uninsured households and neighbors absent from the insurer's ledger. Extreme-value specialists therefore inspect how tail estimates behave across multiple high cutoffs, together with their uncertainty bands, rather than trusting a single average or a single threshold (McNeil 1997; Embrechts, Klüppelberg & Mikosch 1997).

### When the average is the right instrument

Planning by the average works safely against shortfall when four conditions hold together:

- Harms do not curve upward (straight-line or concave costs), so there is no positive convexity gap understating average damage.
- Losses are genuinely bounded or light-tailed enough to pool without a cap dumping overflow onto outsiders.
- Many small, independent events pool smoothly with sufficient reserves so no single catastrophic shock wipes out the buffer.
- The collection door is unbiased and watched long enough to catch rare extremes.

> **Where the model breaks in practice (Domain boundary):** Mean-based planning breaks whenever harms curve upward ($\Delta\_J > 0$), payout caps $K$ hide overflow spilled onto uninsured neighbors, heavy tails violate finite moments (under infinite variance with a finite mean, worst-slice tail averages such as Expected Shortfall remain finite; under an infinite mean, Expected Shortfall diverges and only cutoff-rank quantiles or structural floors stay finite), or biased intake doors shrink real evidence regardless of row count (Meng 2018). When short or unstable histories break estimation, simple structural safety floors govern instead (Neth & Gigerenzer 2015; Haldane & Madouros 2012); otherwise, inspect upper percentiles, worst-slice tail averages (Acerbi & Tasche 2002), and stability checks across high cutoffs (McNeil 1997; Embrechts, Klüppelberg & Mikosch 1997).

> **Practice audit (no answer key):** Pick one service queue, budget, or claim ledger that your organization staffs to the mean (**World**). How far apart sit its mean and median or top-$k$ share in the logbook, and how was its sample door filtered (**Record**)? When an extreme spike hits upward-curving overload costs, who absorbs the unbudgeted shortfall (**Institution**)?

## Bridge

Dispersion and convex harm show why planning around an average understates damage even when every extreme event stays finite. When shocks arrive from heavy-tailed distributions whose variance or mean breaks down altogether, a single extreme draw can dominate the entire ledger and exhaust reserves overnight. [The Biggest Number in the Room](03-the-biggest-number-in-the-room.md) turns to those extreme shocks and the survival buffers required to withstand them.
