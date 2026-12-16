# Numbers, Order, and Bounds

<figure class="stoch-figure stoch-logo-figure">
  <svg xmlns="http://www.w3.org/2000/svg" width="800" height="132" viewBox="0 0 800 132" fill="none" role="img" aria-label="Stochology CH10 · BOUNDS — Numbers, Order, and Bounds">
  <defs>
    <!-- Canonical Ring Gradient -->
    <linearGradient id="ch10-ring" x1="2" y1="78" x2="386" y2="78" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="var(--logo-green, #10b981)"/>
      <stop offset="38%" stop-color="var(--logo-blue, #2563eb)"/>
      <stop offset="68%" stop-color="var(--logo-gold, #f59e0b)"/>
      <stop offset="100%" stop-color="var(--logo-crimson, #e11d48)"/>
    </linearGradient>
    <!-- 1. Atmospheric Cosmic Field -->
    <radialGradient id="ch10-glow" cx="52%" cy="52%" r="50%">
      <stop offset="0%" stop-color="#fbbf24" stop-opacity="0.24"/>
      <stop offset="48%" stop-color="#38bdf8" stop-opacity="0.14"/>
      <stop offset="80%" stop-color="#e11d48" stop-opacity="0.08"/>
      <stop offset="100%" stop-color="#090e1a" stop-opacity="0"/>
    </radialGradient>
    <!-- 3D Spherical Node Gradients -->
    <radialGradient id="ch10-node-well" cx="38%" cy="35%" r="65%">
      <stop offset="0%" stop-color="var(--logo-well-hi, var(--elevated-bg, #ffffff))"/>
      <stop offset="100%" stop-color="var(--logo-node-bg, #e2e8f0)"/>
    </radialGradient>
    <linearGradient id="ch10-ring-epi" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#7dd3fc"/>
      <stop offset="50%" stop-color="#2563eb"/>
      <stop offset="100%" stop-color="#1e3a8a"/>
    </linearGradient>
    <radialGradient id="ch10-core-epi" cx="35%" cy="35%" r="65%">
      <stop offset="0%" stop-color="#bae6fd"/>
      <stop offset="45%" stop-color="#3b82f6"/>
      <stop offset="100%" stop-color="#1d4ed8"/>
    </radialGradient>
    <linearGradient id="ch10-ring-vital" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#6ee7b7"/>
      <stop offset="50%" stop-color="#10b981"/>
      <stop offset="100%" stop-color="#065f46"/>
    </linearGradient>
    <radialGradient id="ch10-core-vital" cx="35%" cy="35%" r="65%">
      <stop offset="0%" stop-color="#a7f3d0"/>
      <stop offset="45%" stop-color="#10b981"/>
      <stop offset="100%" stop-color="#047857"/>
    </radialGradient>
    <linearGradient id="ch10-ring-gov" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#fda4af"/>
      <stop offset="50%" stop-color="#e11d48"/>
      <stop offset="100%" stop-color="#881337"/>
    </linearGradient>
    <radialGradient id="ch10-core-gov" cx="35%" cy="35%" r="65%">
      <stop offset="0%" stop-color="#fecdd3"/>
      <stop offset="45%" stop-color="#f43f5e"/>
      <stop offset="100%" stop-color="#be123c"/>
    </radialGradient>
    <!-- Stókhos Reticle Gradients -->
    <radialGradient id="ch10-pupil" cx="45%" cy="42%" r="58%">
      <stop offset="0%" stop-color="#020617"/>
      <stop offset="68%" stop-color="#0f172a"/>
      <stop offset="100%" stop-color="#451a03"/>
    </radialGradient>
    <linearGradient id="ch10-gold-mira" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#fef08a"/>
      <stop offset="45%" stop-color="#fbbf24"/>
      <stop offset="100%" stop-color="#d97706"/>
    </linearGradient>
    <radialGradient id="ch10-gold-core" cx="38%" cy="35%" r="65%">
      <stop offset="0%" stop-color="#ffffff"/>
      <stop offset="35%" stop-color="#fde047"/>
      <stop offset="100%" stop-color="#d97706"/>
    </radialGradient>
    <!-- Ink curve gradient -->
    <linearGradient id="ch10-ink-curve" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="var(--logo-ink, #0f172a)"/>
      <stop offset="50%" stop-color="var(--logo-sub, #1d4ed8)"/>
      <stop offset="100%" stop-color="var(--logo-ink, #0f172a)"/>
    </linearGradient>
    <linearGradient id="ch10-lattice-fill" x1="64" y1="26" x2="64" y2="106" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#e11d48" stop-opacity="0.25"/>
      <stop offset="50%" stop-color="#10b981" stop-opacity="0.28"/>
      <stop offset="100%" stop-color="#2563eb" stop-opacity="0.25"/>
    </linearGradient>
    <linearGradient id="ch10-bound-sup" x1="24" y1="26" x2="104" y2="26" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#fda4af"/>
      <stop offset="50%" stop-color="#e11d48"/>
      <stop offset="100%" stop-color="#881337"/>
    </linearGradient>
    <linearGradient id="ch10-bound-inf" x1="24" y1="106" x2="104" y2="106" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#7dd3fc"/>
      <stop offset="50%" stop-color="#2563eb"/>
      <stop offset="100%" stop-color="#1e3a8a"/>
    </linearGradient>
    <linearGradient id="ch10-hasse-edge" x1="64" y1="106" x2="64" y2="26" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#38bdf8"/>
      <stop offset="50%" stop-color="#fbbf24"/>
      <stop offset="100%" stop-color="#f43f5e"/>
    </linearGradient>
  </defs>
  <g>
    <circle cx="64" cy="66" r="48" fill="url(#ch10-glow)"/>
    <line x1="24" y1="26" x2="104" y2="26" stroke="url(#ch10-bound-sup)" stroke-width="3.2" stroke-linecap="round"/>
    <line x1="24" y1="21" x2="24" y2="31" stroke="url(#ch10-bound-sup)" stroke-width="2.4" stroke-linecap="round"/>
    <line x1="104" y1="21" x2="104" y2="31" stroke="url(#ch10-bound-sup)" stroke-width="2.4" stroke-linecap="round"/>
    <line x1="24" y1="106" x2="104" y2="106" stroke="url(#ch10-bound-inf)" stroke-width="3.2" stroke-linecap="round"/>
    <line x1="24" y1="101" x2="24" y2="111" stroke="url(#ch10-bound-inf)" stroke-width="2.4" stroke-linecap="round"/>
    <line x1="104" y1="101" x2="104" y2="111" stroke="url(#ch10-bound-inf)" stroke-width="2.4" stroke-linecap="round"/>
    <polygon points="64,26 98,66 64,106 30,66" fill="url(#ch10-lattice-fill)" stroke="url(#ch10-ink-curve)" stroke-width="2.8" stroke-linejoin="round"/>
    <line x1="64" y1="106" x2="64" y2="26" stroke="url(#ch10-hasse-edge)" stroke-width="1.8" stroke-dasharray="3 3"/>
    <circle cx="30" cy="66" r="8.5" fill="url(#ch10-node-well)" stroke="url(#ch10-ring-vital)" stroke-width="3.0"/>
    <circle cx="30" cy="66" r="3.8" fill="url(#ch10-core-vital)"/>
    <circle cx="98" cy="66" r="8.5" fill="url(#ch10-node-well)" stroke="url(#ch10-ring-gov)" stroke-width="3.0"/>
    <circle cx="98" cy="66" r="3.8" fill="url(#ch10-core-gov)"/>
    <circle cx="64" cy="106" r="8.5" fill="url(#ch10-node-well)" stroke="url(#ch10-ring-epi)" stroke-width="3.0"/>
    <circle cx="64" cy="106" r="3.8" fill="url(#ch10-core-epi)"/>
    <g>
      <circle cx="64" cy="26" r="7.4" fill="var(--logo-node-bg, #e2e8f0)"/>
      <circle cx="64" cy="26" r="6.4" fill="url(#ch10-pupil)" stroke="url(#ch10-gold-mira)" stroke-width="2.4"/>
      <line x1="54.40" y1="26.00" x2="59.80" y2="26.00" stroke="url(#ch10-gold-mira)" stroke-width="2.4" stroke-linecap="round"/>
      <line x1="68.20" y1="26.00" x2="73.60" y2="26.00" stroke="url(#ch10-gold-mira)" stroke-width="2.4" stroke-linecap="round"/>
      <line x1="64.00" y1="16.40" x2="64.00" y2="21.80" stroke="url(#ch10-gold-mira)" stroke-width="2.4" stroke-linecap="round"/>
      <line x1="64.00" y1="30.20" x2="64.00" y2="35.60" stroke="url(#ch10-gold-mira)" stroke-width="2.4" stroke-linecap="round"/>
      <circle cx="64" cy="26" r="2.2" fill="url(#ch10-gold-core)"/>
    </g>
  </g>
  <g transform="translate(148, 0)">
    <text x="2" y="27" fill="var(--logo-sub, #1d4ed8)" font-family="ui-monospace, 'Cascadia Code', monospace" font-size="10.5" font-weight="700" letter-spacing="1.2">PART II · THE BASES · MATHEMATICS</text>
    <text x="498" y="27" text-anchor="end" fill="var(--logo-meta, #475569)" font-family="ui-monospace, 'Cascadia Code', monospace" font-size="10.5" font-weight="700" letter-spacing="1.0">CH10 · BOUNDS</text>
    <text x="0" y="59" fill="var(--logo-ink, #0f172a)" font-family="system-ui, -apple-system, 'Segoe UI', Roboto, sans-serif" font-size="22.0" font-weight="800" letter-spacing="0.70">NUMBERS, ORDER, AND BOUNDS</text>
    <line x1="2" y1="78" x2="384" y2="78" stroke="url(#ch10-ring)" stroke-width="1.6" stroke-opacity="0.82"/>
    <circle cx="400" cy="78" r="6.2" stroke="var(--logo-gold, #f59e0b)" stroke-width="1.5" stroke-dasharray="2.2 1.6"/>
    <circle cx="400" cy="78" r="4.0" fill="var(--logo-node-bg, #e2e8f0)" stroke="var(--logo-blue, #2563eb)" stroke-width="2.2"/>
    <circle cx="400" cy="78" r="1.8" fill="var(--logo-gold, #f59e0b)"/>
    <circle cx="415" cy="78" r="3.8" fill="var(--logo-node-bg, #e2e8f0)" stroke="var(--logo-blue, #2563eb)" stroke-width="2.0"/>
    <circle cx="415" cy="78" r="1.6" fill="var(--logo-blue, #2563eb)"/>
    <circle cx="430" cy="78" r="2.0" fill="var(--logo-ticks, #64748b)" fill-opacity="0.42"/>
    <circle cx="445" cy="78" r="3.8" fill="var(--logo-node-bg, #e2e8f0)" stroke="var(--logo-green, #10b981)" stroke-width="2.0"/>
    <circle cx="445" cy="78" r="1.6" fill="var(--logo-green, #10b981)"/>
    <circle cx="460" cy="78" r="2.0" fill="var(--logo-ticks, #64748b)" fill-opacity="0.42"/>
    <circle cx="475" cy="78" r="2.0" fill="var(--logo-ticks, #64748b)" fill-opacity="0.42"/>
    <circle cx="490" cy="78" r="2.0" fill="var(--logo-ticks, #64748b)" fill-opacity="0.42"/>
    <text x="2" y="104" fill="var(--logo-meta, #475569)" font-family="ui-monospace, 'Cascadia Code', monospace" font-size="10.8" font-weight="600" letter-spacing="0.65">PARTIAL ORDERS · COMPLETENESS AXIOM · WORST-CASE INTERVAL ENVELOPES</text>
  </g>
</svg>
</figure>

> Completeness, finite-precision interval enclosures, and why a bound outlives a point estimate.

## By the end of this chapter you can

1. **Recognize in practice (World):** Explain why Dedekind completeness separates the gapless real line $\mathbb{R}$ from rational pinholes and finite floating-point grids (`FP64` through `FP8`), and recognize when heavy-tailed extremes break finite ceilings.
2. **Audit the record (Archive):** Compute suprema, infima, and interval bounds under addition and subtraction, check IEEE-754 outward rounding and `FTZ`/`DAZ` subnormal traps, and derive Manski partial-identification intervals $[L\_1 - U\_0, U\_1 - L\_0]$.
3. **Declare the boundary (Institution):** Separate severe empirical testing ($L > \tau$) from cost–loss action dominance ($L > C$) and straddling ambiguity ($L < C < U$), and specify the four regimes where static $[L, U]$ bounds fail to settle a decision.

## 1. The Tower and Dedekind Completeness

A boiler inspector raises hydraulic pressure in fixed fractional increments on a digital test gauge to locate the exact threshold where a steel vessel fractures. Every gauge step lands on a clean fraction, yet the vessel ruptures between two adjacent clicks: the true limit sits in a pinhole that the dial's fractions cannot name.

Formally, suppose a safety test steps through rational loads $q\_1, q\_2, \dots$ toward a fracture threshold at $\sqrt{2}$ units of load. Rising stress jumps from safe ($q^2 < 2$) straight into failure ($q^2 > 2$) without ever touching a boundary value inside the rational numbers. **Completeness** fills every such pinhole on the number line so every bounded threshold sits at a genuine number.

Number systems grow step by step to mend what earlier layers could not express:

- The **natural numbers** $\mathbb{N} = \lbrace 0, 1, 2, \dots \rbrace$ count whole items along the positive side of the number line.
- The **integers** $\mathbb{Z} = \lbrace \dots, -2, -1, 0, 1, 2, \dots \rbrace$ extend the line leftward so subtraction never gets stuck below zero.
- The **rational numbers** $\mathbb{Q} = \lbrace p/q : p \in \mathbb{Z}, q \in \mathbb{N} \setminus \lbrace 0 \rbrace \rbrace$ place fractions between integers so division by non-zero counts always produces a point.

That climb was already planetary before modern European axiomatization. In seventh-century India, Brahmagupta's *Brāhmasphuṭasiddhānta* codified explicit arithmetic rules for zero and negative numbers read as fortunes and debts (Plofker 2009). Two centuries later, al-Khwārizmī's treatise on *al-jabr wa-l-muqābala* established systematic algebraic balancing (Rashed 2009).

Even though the rationals $\mathbb{Q}$ are dense (their midpoint $(q\_1 + q\_2)/2$ sits strictly between any two fractions $q\_1 < q\_2$), the rational line still contains pinholes. Check this by hand near $\sqrt{2}$: $1.4^2 = 1.96 < 2$, while $1.5^2 = 2.25 > 2$. Refining further gives $1.41^2 = 1.9881 < 2 < 1.42^2 = 2.0164$, yet no integer fraction $p/q$ can ever satisfy $(p/q)^2 = 2$.

A three-line check proves why. Suppose $p/q$ is reduced to lowest terms (so $p$ and $q$ share no common factor) and $p^2 = 2q^2$. Then $p^2$ is even, which forces $p = 2k$ to be even; substituting $p = 2k$ gives $4k^2 = 2q^2$, so $q^2 = 2k^2$ and $q$ must also be even, contradicting lowest terms. Therefore the set $S = \lbrace q \in \mathbb{Q} : q^2 < 2 \rbrace$ is non-empty and bounded above (for instance by $3/2$), yet has no tightest upper ceiling inside $\mathbb{Q}$.

The **real numbers** $\mathbb{R}$ close every pinhole through the **least upper bound property** (Dedekind completeness): every non-empty subset of $\mathbb{R}$ that is bounded above possesses a tightest ceiling in $\mathbb{R}$. Intuitively, a **Dedekind cut** slices the rational line into two non-empty piles $(A, B)$ with every $a \in A$ strictly left of every $b \in B$ ($a < b$) and no largest fraction in $A$, naming the exact boundary point sitting between them.

Ordering cuts by subset inclusion makes $A^\ast = \bigcup\_i A\_i$ and $B^\ast = \mathbb{Q} \setminus A^\ast$ the tightest upper ceiling of any non-empty family of cuts bounded above. Limits, suprema, integrals, and asymptotic bounds rely on this gapless real line, whereas maxima require further conditions such as attainment or compactness. Once the number line has no pinholes, we can pin down exact ceilings and floors even for sets that never touch their own boundary.

## 2. Order, Intervals, and Bounds

A power-grid manual instructs operators to keep line utilization $\rho$ strictly below saturation inside $(0, 1)$. No normal hour ever logs $\rho = 1.0$ before a cascading blackout. Still, that excluded ceiling governs every reserve calculation. **Supremum** and **infimum** explain how a boundary outside a set constrains every point inside it.

The total order on the real line $\mathbb{R}$ defines **intervals** for any endpoints $a \le b$. A **closed interval** includes its endpoints, whereas an **open interval** leaves them out:

$$[a, b] = \lbrace x \in \mathbb{R} : a \le x \le b \rbrace, \qquad (a, b) = \lbrace x \in \mathbb{R} : a < x < b \rbrace.$$

In plain words, square brackets lock both boundary endpoints inside the interval, whereas parentheses exclude the exact endpoints. For instance, $[2, 5]$ contains both $2$ and $5$, whereas $(2, 5)$ contains $2.001$ and $4.999$ while excluding $2$ and $5$ themselves. Half-open intervals such as $[a, b)$ include $a$ and exclude $b$ when $a < b$, and are empty when $a = b$.

Now contrast four boundary concepts that beginners often confuse: **maximum ($\max$)**, **minimum ($\min$)**, **supremum ($\sup$)**, and **infimum ($\inf$)**. Let $S \subset \mathbb{R}$ be a non-empty set of real numbers:

- A number $M \in \mathbb{R}$ is an **upper bound** of $S$ if $x \le M$ holds for every $x \in S$.
- When $S$ has an upper bound, its **supremum** ($\sup S$, or least upper bound) is the smallest upper bound: $x \le \sup S$ for all $x \in S$, and every tiny step $\epsilon > 0$ below it admits some $s \in S$ with $s > \sup S - \epsilon$.
- Symmetrically, its **infimum** ($\inf S$, or greatest lower bound) is the largest number sitting on or below every element of $S$.
- A **maximum** ($\max S$) exists only when $\sup S$ actually belongs to $S$; a **minimum** ($\min S$) exists only when $\inf S$ belongs to $S$.

Check two small examples side by side. On the finite set $S = \lbrace 1, 3, 5 \rbrace$, the bounds sit inside the set, so $\max S = \sup S = 5$ and $\min S = \inf S = 1$. On the open interval $(0, 1)$, however, neither a maximum nor a minimum exists: pick any $x \in (0, 1)$ and the midpoint $(x + 1)/2$ is still in $(0, 1)$ and strictly larger, while $x/2$ also lies in $(0, 1)$ and is strictly smaller. Yet $1$ is the tightest ceiling ($\sup(0, 1) = 1 \notin (0, 1)$) and $0$ is the tightest floor ($\inf(0, 1) = 0 \notin (0, 1)$).

Inequalities let bounds travel safely through arithmetic. Adding any constant $c$ preserves order ($a \le b \implies a + c \le b + c$), and multiplying by a positive factor $k > 0$ keeps direction ($ka \le kb$). Multiplying by a negative number $k < 0$ flips the direction ($ka \ge kb$, for example $2 \le 5$ flips to $-2 \ge -5$ after multiplying by $-1$), and bounding two variables below $M\_1$ and $M\_2$ bounds their sum by $M\_1 + M\_2$.

Comparing non-substitutable safeguards against thresholds relies on calibrating each onto this ordered scale $[0, 1]$, though a common scale does not make safeguards substitutable. The next question is what happens to those floors and ceilings when we add or subtract two quantities that are both uncertain.

## 3. Interval Arithmetic and Partial Identification

A labor ministry runs a job-training program in which many participants drop out before follow-up. Deleting missing rows and treating the respondents' average as the overall participant average implicitly assumes dropouts fared just as well as people who answered. **Interval arithmetic** refuses to guess; it propagates the full range consistent with what missing cases could have been.

To see how intervals combine, start with concrete bounds $X \in [2, 5]$ and $Y \in [1, 3]$. The smallest possible sum $X + Y$ pairs the two lows ($2 + 1 = 3$), and the largest pairs the two highs ($5 + 3 = 8$), giving $[3, 8]$. Now subtract $Y$ from $X$: the smallest possible difference $X - Y$ pairs the lowest $X$ with the *highest* $Y$ ($2 - 3 = -1$), while the largest difference pairs the highest $X$ with the *lowest* $Y$ ($5 - 1 = 4$), giving $[-1, 4]$. Notice the widths: $X$ had width $3$ and $Y$ had width $2$, and $X - Y$ widened to $4 - (-1) = 5$.

In general, for any unknown quantities $X$ bounded in $[L\_X, U\_X]$ and $Y$ bounded in $[L\_Y, U\_Y]$, addition and subtraction obey:

$$[L\_X, U\_X] + [L\_Y, U\_Y] = [L\_X + L\_Y,\mkern4mu U\_X + U\_Y],$$

$$[L\_X, U\_X] - [L\_Y, U\_Y] = [L\_X - U\_Y,\mkern4mu U\_X - L\_Y].$$

In plain words, adding two intervals adds their lower bounds and adds their upper bounds. Subtracting two intervals crosses extremes by subtracting the second interval's upper bound from your lower bound and its lower bound from your upper bound, so uncertainty widens under subtraction instead of canceling out. These equations give the exact range when $X$ and $Y$ vary freely, and provide a conservative outer enclosure whenever $X$ and $Y$ are coupled (for example, $X - X = 0$ even when $[L\_X, U\_X]$ has positive width).

> **Base-2 scientific notation in five seconds:** Just as base-$10$ scientific notation writes $250 = 2.5 \times 10^2$ (counting tenfolds), computers write numbers in base $2$ (counting doublings and halvings): $1.5 = 1 + 1/2 = (1.1)\_2 \times 2^0$ and $6 = 1.5 \times 4 = (1.1)\_2 \times 2^2$. A floating-point word stores $1$ sign bit ($\pm$), $w$ **exponent** bits (the doubling power $2^e$, shifted by $\mathrm{bias} = 2^{w-1} - 1$ so negative powers store cleanly as non-negative codes), and $m$ **mantissa** bits (the binary digits after the implicit leading $1.$).

Digital computers give a second, hardware-level reason to keep intervals explicit. Unlike the gapless real line $\mathbb{R}$, digital memory stores numbers on a finite grid. Standard binary IEEE-754 formats (`FP64`, `FP32`, `FP16`) and machine-learning formats (`BF16`, `FP8` `E5M2`/`E4M3`, where `E4M3` omits $\pm\infty$ and saturates or emits `NaN` beyond $\pm 448$) pack each number into $1$ sign bit, $w \ge 1$ biased exponent bits, and $m \ge 1$ explicit mantissa bits.

Inside that bit layout, the exponent bias is $\mathrm{bias} = 2^{w-1} - 1$, giving minimum normal exponent $e\_{\min} = 1 - \mathrm{bias}$ and smallest positive normal number $x\_{\min,\mathrm{norm}} = 2^{e\_{\min}}$. Together, the implicit leading bit and stored mantissa give effective precision $p = 1 + m$. Across normal exponents $e\_{\min} \le e \le e\_{\max}$ ($2^e \le |z| < 2^{e+1}$), adjacent grid points sit $\mathrm{ulp}(z) = 2^{e-(p-1)}$ apart, while subnormals below $x\_{\min,\mathrm{norm}}$ keep constant spacing $2^{e\_{\min}-(p-1)}$.

| Format | $1+w+m$ | $p$ | $x\_{\min,\mathrm{norm}}$ | $\mathbf{u}=2^{-p}$ |
| :--- | :---: | :---: | :---: | :---: |
| `FP64` | $1+11+52$ | $53$ | $2^{-1022}$ | $2^{-53}$ |
| `FP32` | $1+8+23$ | $24$ | $2^{-126}$ | $2^{-24}$ |
| `BF16` | $1+8+7$ | $8$ | $2^{-126}$ | $2^{-8}$ |
| `FP16` | $1+5+10$ | $11$ | $2^{-14}$ | $2^{-11}$ |
| `FP8` (`E5M2`) | $1+5+2$ | $3$ | $2^{-14}$ | $2^{-3}$ |
| `FP8` (`E4M3`) | $1+4+3$ | $4$ | $2^{-6}$ | $2^{-4}$ |

To read the table, look at **machine epsilon** $\varepsilon\_{\mathrm{mach}} := \mathrm{ulp}(1) = 2^{-(p-1)}$ and **unit roundoff** $\mathbf{u} := 2^{-p}$ (Higham 2002; cf. Goldberg 1991, who calls $2^{-p}$ machine epsilon). On `BF16`, $p = 8$, so $\varepsilon\_{\mathrm{mach}} = 2^{-7} = 1/128$: adjacent representable points sit $1/128$ apart in $[1, 2)$ and $1/256$ apart in $[1/2, 1)$. Any upward step above $1$ smaller than $1/256$ (and any downward step smaller than $1/512$) collapses onto $1$ under round-to-nearest-even, so adding $1 + 0.001$ drops $0.001$ completely under round-to-nearest-even or rounding toward $-\infty$, whereas outward rounding toward $+\infty$ pushes it up to $1 + 1/128$.

More generally, for any nonzero result inside the normalized exponent range (absent overflow or underflow to subnormals), every arithmetic operation $z = a \circ b$ ($\circ \in \lbrace +, -, \times, / \rbrace$, $b \ne 0$) suffers relative rounding error $\mathrm{fl}(a \circ b) = z(1 + \delta)$. Here $|\delta| \le \mathbf{u}$ under round-to-nearest-even, and $|\delta| < 2\mathbf{u} = \varepsilon\_{\mathrm{mach}}$ under directed rounding toward $\pm\infty$.

That finite grid creates two traps. First, rounding breaks associativity: $(a \oplus b) \oplus c \ne a \oplus (b \oplus c)$ for $a \oplus b := \mathrm{fl}(a + b)$, causing parallel matrix sums to drift across hardware schedules. Second, subtracting two nearly equal numbers $a \approx b$ wipes out shared leading digits and leaves prior rounding noise dominant: Goldberg's (1991) **catastrophic cancellation**.

Separating stored mantissa bits $m$ from precision $p = 1 + m$ also reveals range limits. While `BF16` keeps `FP32`'s $8$-bit exponent ($e\_{\min} = -126$), `FP16` and `FP8` shrink $w$ to $5$ or $4$, triggering early overflow and underflow. Near zero, gradual underflow fills the gap below $x\_{\min,\mathrm{norm}}$ with subnormals spaced by $x\_{\min,\mathrm{sub}} = 2^{e\_{\min}-(p-1)}$, keeping $\mathrm{fl}(x - y) = 0 \iff x = y$ (Goldberg 1991).

Hardware modes called **flush-to-zero (`FTZ`)** and **denormals-are-zero (`DAZ`)** disable that safeguard by clamping subnormal *outputs* (`FTZ`) or subnormal *inputs* (`DAZ`) in $0 < |z| < x\_{\min,\mathrm{norm}}$ to $0$. For $x = x\_{\min,\mathrm{norm}}(1 + 2^{-(p-1)}) > y = x\_{\min,\mathrm{norm}}$, the strictly positive difference $x - y = x\_{\min,\mathrm{sub}}$ snaps falsely under `FTZ` to $\mathrm{fl}(x - y) = 0$.

Reliable machine intervals therefore require IEEE-754 **outward-directed rounding** (lower bounds toward $-\infty$, upper bounds toward $+\infty$) with gradual underflow active, while saturating finite-only formats such as `E4M3` require overflow trapping or promotion to preserve enclosure. Without gradual underflow, **every intermediate or final** underflowing operation, and any subnormal input entering under `DAZ`, must widen outward to $[0, +x\_{\min,\mathrm{norm}}]$ or $[-x\_{\min,\mathrm{norm}}, 0]$. Otherwise, flushing an intermediate positive term $w \in (0, x\_{\min,\mathrm{norm}})$ to $0$ makes $1 - w$ round upward to $1$, letting true states slip outside the enclosure.

The same interval logic governs missing records in social and clinical data. Suppose a verified target group has observed share $f\_{\mathrm{obs}} \in (0, 1]$ with observed mean $\bar{y}\_{\mathrm{obs}}$, while every outcome lies inside a known bounded range $[y\_{\min}, y\_{\max}]$ ($y\_{\min} \le y\_{\max}$). Putting all missing cases at the lowest or highest possible outcome yields an enclosing interval $[L, U]$:

$$L = f\_{\mathrm{obs}}\bar{y}\_{\mathrm{obs}} + (1 - f\_{\mathrm{obs}})y\_{\min}, \qquad U = f\_{\mathrm{obs}}\bar{y}\_{\mathrm{obs}} + (1 - f\_{\mathrm{obs}})y\_{\max}, \qquad U - L = (1 - f\_{\mathrm{obs}})(y\_{\max} - y\_{\min}).$$

Look closely at that width formula. Whenever both the missing share $1 - f\_{\mathrm{obs}}$ and the support span $y\_{\max} - y\_{\min}$ stay positive, collecting larger samples $n$ cannot shrink $(1 - f\_{\mathrm{obs}})(y\_{\max} - y\_{\min})$ without extra assumptions (and each endpoint is sharp only when feasible under any further admissibility constraints on the missing cases).

Charles Manski (1990) applied interval subtraction to these missing-counterfactual bounds. Subtracting a control outcome in $[L\_0, U\_0]$ from a treated outcome in $[L\_1, U\_1]$ over a shared target population yields the **partial identification interval** $[L\_1 - U\_0,\mkern5mu U\_1 - L\_0]$, collapsing to a point only when the lower and upper bounds coincide. On the National Supported Work benchmark (LaLonde 1986; Dehejia & Wahba 1999), non-random comparison arms exhibit selection bias that can even reverse the sign of estimated effects (as in the CPS-1 comparison), showing why non-experimental comparison-group mean differences can diverge sharply from randomized controls. Yet Manski's width formula assumes a finite ceiling $y\_{\max}$; next we examine what happens when extreme events have no finite cap at all.

## 4. Heavy Tails, Extremes, and Order Collapse

A property reinsurer prices catastrophe insurance assuming extreme storms decay rapidly like a bell curve, making one giant storm negligible. Under a **heavy-tailed** power law, however, a single extreme year can dwarf all earlier years combined and prevent averages from settling.

Formally, for a magnitude $|X|$ (matching $X \ge 0$ for non-negative loss variables), a heavy power-law tail decays proportional to $x^{-\alpha}$, or more generally $L(x)x^{-\alpha}$ with tail index $\alpha > 0$ and a slowly varying factor $L(x)$ such as a constant or log-power (Embrechts, Klüppelberg & Mikosch 1997). That probability decays far slower than any exponential curve $e^{-cx}$ ($c > 0$). In plain words, power-law probabilities shrink so slowly that below $\alpha = 2$ spread explodes and below $\alpha = 1$ even the average fails to settle.

Specifically, strictly inside $\alpha < 2$ (or for pure Pareto tails $L(x) \equiv c\_0 > 0$ at $\alpha \le 2$), variance diverges without bound. Strictly inside $\alpha < 1$ (or pure Pareto $\alpha \le 1$), even the long-run average diverges or fails to settle, so running averages jump wildly with every new record.

As a forward roadmap for Part II, classifying the exact boundary integers $\alpha \in \lbrace 1, 2 \rbrace$ under general slowly varying multipliers $L(x)$ (such as $(\ln x)^{-2}$, where logarithms count continuous growth steps) relies on improper tail integrals and moment expectations developed once limits, integrals, and probability measures are built in [Chapter 11](11-sequences-limits-continuity.md), [Chapter 13](13-integrals-and-accumulation.md), and [Chapter 15](15-probability-as-a-measure.md).

Studying cotton price records, Benoît B. Mandelbrot (1963) showed that cotton price changes follow infinite-variance stable laws. He warned against censoring rapid-change intervals as "outliers," because removing the largest moves deletes the defining behavior of the series. Once we know both how intervals propagate finite uncertainty and where heavy tails break finite ceilings, we can state honestly what an institution is allowed to claim or decide from $[L, U]$.

## 5. Intervals as Honest Answers

A parliamentary committee reviewing the job-training evidence accepts an identification interval straddling zero and rejects a smoothed point number inside it. Replacing a point estimate with $[L, U]$ relative to a claim threshold $\tau$ or an operational cost cutoff $C$ changes what an institution is allowed to assert or do:

1. **Vacuous bounds:** if $[L, U]$ covers every feasible value, the archive lacks identifying evidence, an honest finding about the data rather than a failure of math.
2. **Dominance across the interval:** if every value in $[L, U]$ sits on the same side of a threshold, no further narrowing is needed. Keep **empirical claim testing** separate from **cost–loss action dominance**. For a strict directional claim $\theta > \tau$ under stated assumptions, the interval clears the threshold only when $L > \tau$ (while $U \le \tau$ fails to clear it), distinct from Mayo's severity assessment of a test's capacity to expose error. Under cost–loss decision dominance over avoidable-loss bounds $[L, U]$ against cost $C$, full action holds whenever $L > C$ or at boundary $L = C < U$, abstention holds when $U \le C$, and strictly interior straddling is $L < C < U$.
3. **Bounded worst-case sizing:** when $U < \infty$ bounds total relevant losses over a defined survival horizon under stated reserve assumptions, sizing survival reserves against $U$ protects against ruin without turning $U$ into a rigid per-step maximin rule. Such rigidity invites the decision paralysis criticized by Harsanyi (1975) and cannot justify wasteful hoarding past opportunity-cost limits (Scarf 1960; Samuelson 1971). Under unbounded tails ($U = +\infty$), reserve sizing turns to tail-index diagnostics.

An empirical claim $\theta > \tau$ survives severe testing only when its entire lower bound clears $L > \tau$ under verified background assumptions (Mayo 2018), so $L \le \tau < U$ blocks rubber-stamping a point assertion. For operational actions, when strictly interior avoidable-loss bounds $L < C < U$ **straddle** cost $C$ in irreversible time, freezing all protection until certainty arrives turns unresolved width into manufactured delay (Proctor & Schiebinger 2008). When uncertainty spans tolerance width $\Delta\_{\mathrm{tol}} > 0$, institutions weigh divisible reversible probes against protective escalation.

Preventing an interested office from secretly picking a convenient number inside a straddling interval does not depend on one heroic auditor. It requires a collective institutional rule: any public decision touching a safety or cost threshold must publish the full interval $[L, U]$, the missing-observation share $1 - f\_{\mathrm{obs}}$, and the underlying assumptions together so affected workers, residents, and independent monitors can audit the clearance.

Whenever $L \le \tau < U$ or $L < C < U$, $[L, U]$ alongside $\tau$ or $C$ is the only numeric expression of the effect, loss, or action anywhere in that decision (lead, body, caption, table, or appendix). No substitute point, range, interval, index, or score computed from a point inside $[L, U]$ or used to judge $\tau$ or $C$ may appear under any name, model, or source; renaming the quantity never frees the number.

In the same straddling case, that decision may not claim in words or labels, or enact by order, that $\tau$ is cleared, that full action is warranted, or that protection can be lifted as if $U \le C$. It states the straddling interval; keeping protection already in force is not a clearance claim. A divisible probe may add a reversible measurement, but it may not cut, delay, or narrow protection already in force; any such reduction or delay is the banned lift, whatever label it carries. Detailed safeguards against incentive capture, moral hazard across institutions, and broken reflexivity belong to [Chapter 40](40-institution-incentive-metric.md), [Chapter 49](49-moral-luck-apt-agency-institutions.md), and [Chapter 50](50-methodological-families-reflexivity.md).

### What an interval buys

On the National Supported Work benchmark, publishing Manski's (1990) partial bounds instead of picking one point figure keeps missing-data width and causal assumptions visible side by side.

### When the interval replaces the score

> **Where the model breaks in practice (Domain boundary):** Static $[L, U]$ intervals fail in four regimes. First, on **unbounded support** ($U = +\infty$ or $L = -\infty$), an unbounded endpoint blocks finite worst-case sizing in that direction, even when the finite endpoint still allows threshold comparisons. Second, under **capped or truncated logs** ($X \wedge K$), an interval narrower than tolerance $\Delta\_{\mathrm{tol}}$ hides excess damage $(X - K)\_+$ spilled onto external reception perimeters or hidden inside non-randomly missing subgroups.
>
> Third, **manufactured doubt** can stretch $[L, U]$ past $\Delta\_{\mathrm{tol}}$ to stall protective action (Proctor & Schiebinger 2008). Fourth, **regime shifts** require institutions to revise thresholds openly rather than obey outdated bounds. Whenever $L \le \tau < U$ (or $L < C < U$) with width $U - L > \Delta\_{\mathrm{tol}}$, the interval records that unresolved gap faithfully instead of faking a point estimate.

### Practice audit

> **Practice audit (no answer key):** Locate a program evaluation or safety threshold in your field where missing follow-ups or reduced-precision arithmetic (`BF16`/`FP8` or `FTZ`) could hide boundary cases (**World**). When you subtract the worst-case missing-data bounds without imputing silent dropouts, does $[L, U]$ sit cleanly on one side of $\tau$ or $C$ or straddle across it (**Archive**)? If it straddles, what rule stops actors from picking a convenient point inside the interval (**Institution**)?

## Bridge

Dedekind completeness, supremum and infimum bounds, outward-rounded machine intervals, and partial-identification brackets (which widen those enclosures across missing counterfactuals) define the static geometry of numerical guarantees. Yet bounds and estimators must also behave reliably as observations accumulate over time or as trajectories unfold step by step. [Sequences, Limits, and Continuity](11-sequences-limits-continuity.md) examines convergence, uniform stability, and why single sample paths can diverge from ensemble averages.
