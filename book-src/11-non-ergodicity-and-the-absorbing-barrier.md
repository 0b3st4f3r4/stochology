# Non-Ergodicity and the Absorbing Barrier

<figure class="stoch-figure stoch-logo-figure">
  <svg xmlns="http://www.w3.org/2000/svg" width="800" height="132" viewBox="0 0 800 132" fill="none" role="img" aria-label="Stochology BOOK II · CH11 · Non-Ergodicity and the Absorbing Barrier">
  <defs>
    <linearGradient id="bk2-ch11-rule" x1="2" y1="78" x2="612" y2="78" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#3730a3"/>
      <stop offset="56%" stop-color="#96adff"/>
      <stop offset="100%" stop-color="#3730a3" stop-opacity="0.28"/>
    </linearGradient>
    <radialGradient id="bk2-ch11-glow" cx="50%" cy="50%" r="52%">
      <stop offset="0%" stop-color="#96adff" stop-opacity="0.42"/>
      <stop offset="55%" stop-color="#e7e6f7" stop-opacity="0.28"/>
      <stop offset="100%" stop-color="#3730a3" stop-opacity="0"/>
    </radialGradient>
    <linearGradient id="bk2-ch11-path" x1="20" y1="72" x2="106" y2="96" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#3730a3"/>
      <stop offset="65%" stop-color="#4f46e5"/>
      <stop offset="100%" stop-color="#1e1b4b"/>
    </linearGradient>
  </defs>
  <rect x="0" y="0" width="800" height="132" rx="10" fill="#e7e6f7" fill-opacity="0.58"/>
  <g>
    <circle cx="64" cy="66" r="48" fill="url(#bk2-ch11-glow)"/>
    <line x1="18" y1="96" x2="110" y2="96" stroke="#be123c" stroke-width="2.2" stroke-dasharray="4 3" stroke-linecap="round"/>
    <path d="M 20 72 C 42 54, 68 38, 106 24" stroke="#96adff" stroke-width="2.4" stroke-dasharray="5 3" stroke-linecap="round"/>
    <path d="M 20 72 C 34 62, 46 80, 60 66 C 72 54, 82 88, 96 96 L 108 96" stroke="url(#bk2-ch11-path)" stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round"/>
    <circle cx="20" cy="72" r="4.8" fill="#e7e6f7" stroke="#3730a3" stroke-width="2.2"/>
    <circle cx="20" cy="72" r="1.9" fill="#3730a3"/>
    <circle cx="106" cy="24" r="4.2" fill="#e7e6f7" stroke="#96adff" stroke-width="2.1"/>
    <circle cx="96" cy="96" r="5.2" fill="#ffe4e6" stroke="#be123c" stroke-width="2.2"/>
    <circle cx="96" cy="96" r="2.1" fill="#be123c"/>
  </g>
  <g transform="translate(148, 0)">
    <text x="2" y="28" fill="#3730a3" font-family="ui-monospace, 'Cascadia Code', monospace" font-size="10.8" font-weight="700" letter-spacing="1.2">BOOK II · TERRAIN &amp; RUIN</text>
    <text x="614" y="28" text-anchor="end" fill="#3730a3" font-family="ui-monospace, 'Cascadia Code', monospace" font-size="10.8" font-weight="700" letter-spacing="1.1">CH11</text>
    <text x="0" y="60" fill="#1e1b4b" font-family="system-ui, -apple-system, 'Segoe UI', Roboto, sans-serif" font-size="19.5" font-weight="800" letter-spacing="0.45">NON-ERGODICITY AND THE ABSORBING BARRIER</text>
    <line x1="2" y1="78" x2="612" y2="78" stroke="url(#bk2-ch11-rule)" stroke-width="1.8"/>
    <circle cx="520" cy="78" r="3.2" fill="#3730a3"/>
    <circle cx="536" cy="78" r="3.2" fill="#e7e6f7" stroke="#3730a3" stroke-width="1.8"/>
    <circle cx="552" cy="78" r="3.2" fill="#96adff"/>
    <circle cx="568" cy="78" r="3.2" fill="#e7e6f7" stroke="#3730a3" stroke-width="1.8"/>
    <circle cx="584" cy="78" r="3.2" fill="#96adff"/>
    <circle cx="600" cy="78" r="3.2" fill="#3730a3"/>
    <circle cx="614" cy="78" r="4.4" fill="#ffe4e6" stroke="#be123c" stroke-width="1.9"/>
    <text x="2" y="105" fill="#312e81" font-family="ui-monospace, 'Cascadia Code', monospace" font-size="10.4" font-weight="600" letter-spacing="0.58">TIME VS. ENSEMBLE · VARIANCE DRAG · FRACTIONAL KELLY · INFO-GAP LOCALITY</text>
  </g>
  </svg>
</figure>

> An average taken across a fleet of parallel copies can rise without bound while every single ship in the fleet eventually goes under. In irreversible time, a decision-maker does not own the fleet; it owns one hull, one balance sheet, and one unbroken calendar where touching the floor once ends the voyage for every future step.

Picture two ledgers side by side on a hospital boardroom table. Both describe the same clinic reserve facing the same annual swings: good winters grow the reserve by a generous share, harsh winters cut it steeply, and the arithmetic mean sits comfortably above zero.

Ledger A computes an **ensemble average**. It imagines a fleet of identical, independent sister clinics facing one winter roll at the exact same instant, sums their year-end balances, and divides by fleet size. Lucky streaks drag that fleet average upward, tempting boards to trim reserves, borrow harder, and grow faster.

Ledger B computes a **time average**, following **one clinic** step after step through unbroken history. Can a parallel clone wire cash across dimensions after a bad winter? No. This year's loss shrinks the base next spring must multiply. Worse, dipping beneath a debt covenant or oxygen floor never logs a gentle setback awaiting rebound. It shuts the doors for good. What prospers across parallel worlds can quietly extinguish nearly every single path living through it.

That gulf between fleet expectation and lived trajectory sits at the heart of survival and ruin. Whenever stakes multiply instead of add beside irreversible floors, plain averages stop describing the ground you actually walk on.

## 1. Two Averages: Ensemble Expectation Versus Unbroken History

The puzzle goes back to Daniel Bernoulli's St. Petersburg game (Bernoulli 1738/1954). A fair coin doubles a payout on every head until the first tail stops the round. Payouts double while odds halve, so every branch adds an equal slice and expected money explodes to infinity. Yet would any sane merchant bet an estate on one ticket? Never. Bernoulli answered psychologically, swapping raw coins for logarithmic utility because extra money matters far more when pockets sit empty (Bernoulli 1738/1954).

Statistical physics reframed that paradox through motion in time (Peters & Gell-Mann 2016; Peters 2019). A system is **ergodic** when one long trajectory visits states in exact match with the invariant law, making time averages equal ensemble averages. Textbook decision models quietly assume that swap holds everywhere (Peters 2019).

Compare two bare growth rules, no fake simulation needed:

1. **Additive steps.** Each round adds or subtracts an independent, finite-variance bump from a fixed base. An early hit never shrinks tomorrow's gain. Absent fatal floors, parallel pooling mimics sequential play.
2. **Multiplicative steps.** Each round scales surviving wealth by a random factor. Flip a fair coin that multiplies by $(1 + g)$ on heads and $(1 - g)$ on tails, with $0 < g < 1$. Mean return reads zero, yet one win plus one loss leaves $(1 + g)(1 - g) = 1 - g^2 < 1$. Either order quietly bleeds you dry.

Now tilt the coin upward: independent, identically distributed factors $(1 + u)$ and $(1 - d)$ with $0 < d < 1$ and $u > d$ at equal odds. Mean return $(u - d)/2$ stays strictly positive, sending the fleet average skyward without bound. Yet one win plus one loss yields $(1 + u)(1 - d) = 1 + (u - d - ud)$. Whenever $u - d < ud$, that pair drops below one. The fleet climbs while almost every lone hull sinks toward zero.

That gap needs zero fear, greed, or psychology. It falls straight out of compounding inside irreversible entropic time (Peters & Gell-Mann 2016; Georgescu-Roegen 1971). Swapping an ensemble mean for one timeline demands **stationarity**, **ergodicity**, and a **long horizon**. Compounding, regime drift, and absorbing floors shatter all three routinely.

Still, do not swap one dogma for another. Critics rightly warn that maximizing long-run log growth fails to dominate every sensible finite-horizon choice under serial links or non-log preferences (Samuelson 1971; Ford & Kay 2023; Ford & Kay 2024; Hulme et al. 2023). When risks truly pool across independent bounded units backed by deep cushions, ensemble expectation works cleanly (Ford & Kay 2023; Hulme et al. 2023). Ergodicity economics exposes a hidden pooling premise (Peters 2019). Stochology treats it strictly as a **vital survival fence** for unpooled lives, leaving choices inside the safe corridor open to public judgment.

| Property | Ensemble Average | Time Average |
| :--- | :--- | :--- |
| **What it averages** | Many parallel, independent copies at one moment | One unbroken trajectory across sequential steps |
| **Implicit institutional premise** | Losses and gains pool seamlessly across copies | Each surviving step becomes the base for the next |
| **Behavior under symmetric multiplicative swings** | Arithmetic mean equals zero, predicting flat wealth | Compounding factor $1 - g^2 < 1$ decays steadily |
| **Behavior under fatal floors** | Dead copies dilute the mean modestly while lucky tails dominate | First contact ends the trajectory permanently |
| **When it guides action reliably** | Pooled, repeatable, bounded, independent, non-absorbing trials | Single balance sheets, ecosystems, bodies, and sovereign reserves |

## 2. Absorbing Barriers, Gambler's Ruin, and the Missing Dead

Multiplicative drag erodes a ledger slowly. An **absorbing barrier** slams the gate shut in one step. In Markov chains and ruin theory, an absorbing state leaves zero odds of escape once entered (Asmussen & Albrecher 2010). Hit zero cash with credit cut, drop a species below viable breeding, breach a dam, or stop a heart past resuscitation, and tomorrow's lucky coin flip never arrives.

Take classic **gambler's ruin** (Asmussen & Albrecher 2010). A player starts with finite cash between zero and an upper goal, stepping up or down one unit per independent round. First, even in a **fair** game against a far richer foe, ruin odds march straight toward certainty as the foe's stack grows. Second, even in a **favorable** game with positive edge, a thin starting stack keeps strictly positive odds of hitting zero before long-run edge kicks in. Favorable odds never erase short-run extinction risk (exact recurrence in Formal Note §4).

Actuarial science lifted that cliff into continuous time through Cramér-Lundberg theory (Lundberg 1903; Cramér 1930; Asmussen & Albrecher 2010). Surplus climbs steadily while lump-sum claims land at random. When inflow beats mean outflow *and* claims decay exponentially, ruin odds fall exponentially with opening buffer. Yet two traps hide inside that promise:

1. **Thin slack kills protection fast.** Pushing inflow down near mean outflow drags the adjustment coefficient toward zero, sending required buffers toward infinity.
2. **Heavy tails erase the exponential shield.** Power-law claims blow up the moment-generating function everywhere positive (Mandelbrot 1963; Asmussen & Albrecher 2010). No positive adjustment coefficient exists, and one monster claim vaults straight past ordinary reserves.

One dry irony seals the point. A chain with a reachable ruin wall still holds a stationary, ergodic end state: a dead dot parked at zero. Reaching extinction counts as convergence! The error lies in reading healthy active-state means as proof of safe survival.

Absorbing walls also blind the **Archive**, because the dead stop filing reports. In Abraham Wald's classic aircraft-armor study, he used an illustrative hypothetical example of bullet holes on returning wartime bombers to demonstrate his estimation method, not an empirical tally of combat hits (Wald 1943; Mangel & Samaniego 1984). That example divides the aircraft into engines, fuselage, fuel system, and the rest of the plane; reading sparser engine damage as engine lethality requires explicit external premises about where incoming fire actually struck, because survivor counts alone cannot rule out unequal exposure across zones. Auditing only surviving clinics, funds, or firms commits the same **survivorship bias**, clipping absorbed failures out of sight. Only **intake denominators** tracking every starter from day one keep casualties on the ledger.

Do bailouts erase absorption, or only move it? They hide it. Under János Kornai's **soft budget constraint**, threatened agencies count on central rescues (Kornai 1986). A bailout pauses local closure today, yet real losses never vanish. They migrate onto taxpayers, neighbors, or later cohorts who never signed up for them.

## 3. Variance Drag and the Arithmetic of Compounding Erosion

Stay on one bailout-free path and ask a crisp question: even *above* the ruin floor, how hard does volatility tax compounding?

In continuous time, Kiyosi Itô's stochastic calculus uncovers a term missing from plain deterministic math (Itô 1951). Suppose wealth compounds with expected return rate, or drift, and random volatility spreading shocks per square root of time. Intuition expects log wealth to climb at the drift rate itself, yet it falls short. Because the logarithm bends downward, equal percentage drops cut deeper than equal percentage jumps lift. Itô's rule pulls out a downward drag equal to **half the instantaneous variance rate** (Itô 1951; Peters 2019).

That gap is **Itô variance drag**, splitting two growth rates that flat thinking blurs:

- The **ensemble-average growth rate** across parallel copies equals bare drift. Volatility vanishes from the fleet average completely.
- The **time-average growth rate** along almost every lone path equals drift *minus* half the variance rate. Volatility bills compounding growth directly.

Track the crossover line. Whenever drift stays positive yet variance exceeds **twice** drift, fleet mean and cross-sectional spread both explode upward, hoisted by a vanishing sliver of lucky winners. Meanwhile, almost every lone path posts negative time-average growth and slides toward zero (Peters 2019).

Pairing idle cash beside risky exposure exposes a sharp structural split. With **fixed idle cash** untouched during symmetric risky swings, fractional loss scales **linearly** with risky share times squared swing. With **active rebalancing** resetting a fixed risky share after each step, loss scales with the **square** of risky share times squared swing. Inside $(0, 1)$, rebalancing trims drag strictly tighter.

Even smooth diffusions understate danger once discontinuous **Lévy-like jumps** arrive (Mandelbrot 1963). Stop-loss orders cannot fill at quoted lines when liquidity leaps cleanly past triggers, and gentle rising-variance gauges stay silent before sudden cliffs. Variance drag sets only the mild-weather floor. Jump risk stacks right on top.

## 4. Optimal Growth, Overbetting, and Fractional Kelly Under Uncertainty

Once variance drag sits out in the open, a natural question follows: how much exposure maximizes long-run compounding without tipping into self-destruction?

In 1956, John L. Kelly, Jr. solved that puzzle inside information theory, linking optimal wagers over noisy wires straight to Shannon's channel capacity (Kelly 1956). On a multiplicative bet with known odds and positive edge, maximizing expected log growth sets the fastest exponential compounding pace for a lone trajectory (Kelly 1956; Breiman 1961). In continuous diffusion with fixed drift, volatility, and risk-free rate, that yields the **Kelly fraction**: excess return divided by return variance (Kelly 1956; Merton 1969). Robert C. Merton hit the exact same ratio from lifetime portfolio math under log utility (Merton 1969).

Read the **time-average growth parabola** over stake size. It crests cleanly at Kelly, delivering three ruthless rules:

1. **Overbetting buys zero extra growth.** Inside the geometric Brownian motion model, any stake past Kelly matches the long-run growth of its mirror stake below Kelly while carrying strictly higher log-variance. For $f^\ast < f \le 2f^\ast$, it also brings strictly higher odds of hitting any lower discounted floor than its non-negative mirror stake. Past $2f^\ast$, both the overbet and its negative mirror hit any lower discounted floor almost surely. In the growth-drawdown plane, overbetting loses cleanly.
2. **Double Kelly erases all edge.** Inside geometric Brownian motion, twice Kelly drops excess compounding growth to zero. That turns log-relative, or log-discounted, wealth into a driftless Brownian motion touching every lower discounted floor almost surely. Step past twice Kelly, and excess growth turns strictly negative.
3. **Flat peak, steep variance.** Halving down to **half-Kelly** forfeits just **one quarter** of peak excess growth while cutting log-variance to **one quarter**, slashing drawdowns sharply (MacLean, Thorp, & Ziemba 2010). Under zero carrying rate in geometric Brownian motion, full Kelly leaves floor-hitting odds linear in floor-to-capital ratio. Half-Kelly **cubes** that ratio, and double Kelly sends ruin odds to one.

Real actors never know true drift, so they estimate it noisily from short logs. Plugging raw sample estimates straight into Kelly triggers an **overbetting trap**, because upward noise tips stakes asymmetrically over the negative-growth cliff (Baker & McHale 2013). Parameter doubt demands **epistemic shrinkage**, dialing leverage down as effective samples shrink or noise swamps signal. Even unit-period predictive-variance shrinkage is only a floor. Faint signal-to-noise ratios demand sharper cuts (Baker & McHale 2013).

Leverage also collides with thin markets. Losses spark simultaneous collateral calls and redemptions, forcing fire sales that slam prices lower and trigger the exact **margin-liquidity spiral** that sank Long-Term Capital Management (Lowenstein 2000; Brunnermeier & Pedersen 2009). Fractional Kelly caps both soften variance drag and keep exits open before forced unwinds bite. Still, Kelly works strictly as a **survival ceiling**, never a universal moral goal under short horizons, fat tails, or serial links (Samuelson 1971; Mandelbrot 1963; MacLean, Thorp, & Ziemba 2010; Ford & Kay 2023; Hulme et al. 2023).

## 5. Info-Gap Robustness and the Locality Trap

Every tool so far assumed you held at least a rough probability law. What happens under **deep uncertainty**, Knight's world where no honest probability distribution fits at all (Knight 1921; Keynes 1921)?

Yakov Ben-Haim built **info-gap decision theory** for precisely such sparse settings (Ben-Haim 2006). Rather than assigning odds across rival futures, info-gap starts from one **nominal best guess** and inflates nested uncertainty balls outward by a dimensionless radius. A policy's **robustness radius** is the supremum, or least upper bound, of horizons over which it clears a minimal survival bar across every state inside the ball; that upper bound need not be attained as a largest safe radius. Instead of chasing peak reward at the best guess, info-gap urges you to **satisfice**: pick the plan surviving the widest wiggle around that guess (Ben-Haim 2006).

That sounds deeply pragmatic at first glance. Who objects to widening a safety radius? Yet Moshe Sniedovich proved a devastating catch (Sniedovich 2007; Sniedovich 2012). Info-gap is not a brand-new alternative to robust optimization. Mathematically, it reduces to **local maximin sensitivity** bolted to one nominal point. By stopping the search the instant an option hits the survival bar, it stays blind to whatever cliffs wait **just past** that horizon.

![Info-gap robustness and Sniedovich locality critique](figures/fig-02-infogap-sniedovich.svg)

*Figure 1: Info-gap local robustness horizon versus global Wald maximin floor, illustrating Sniedovich's critique (Sniedovich 2012). Option A, the dashed rose curve, wins a wider local radius above the survival bar near the nominal guess, yet plunges into ruin inside uninspected No-Man's Land beyond its crossing point. Option B, the solid emerald curve, accepts a narrower local radius while staying safely above the global floor across the full admissible domain.*

Trace both curves in Figure 1 moving rightward as reality drifts farther from your best guess:

- **Option A, the fragile local winner,** shines as the dashed rose curve near the nominal guess. It holds above the survival bar across a wider local radius than Option B, winning on local robustness alone.
- **Option B, robust satisficing,** accepts a slightly tighter local radius before dipping below the bar. That solid emerald curve then levels out safely **above** the global floor across the full admissible domain.
- **Sniedovich's "No-Man's Land"** opens the instant uncertainty steps past Option A's crossing point. Info-gap quits looking right there. Just beyond view, Option A drops off a cliff into ruin while Option B absorbs the blow intact (Sniedovich 2012).

Comparing Option A against Option B settles only that pair. Neither local robustness nor global maximin selects an overall winner from the full feasible set without searching all candidate options.

Real agencies stroll into No-Man's Land every week. Infrastructure planners anchor designs to one smooth forecast of rainfall, inflation, or traffic, pick the layout enduring the widest *local* bump around it, and ignore regime breaks lurking outside the ball. Fund managers tune hedges against *local* shifts in recent correlations, blind to credit freezes that flip correlations upside down. Anchoring robustness to a wrong nominal guess delivers **local confidence wearing global armor** (Sniedovich 2012).

To cure that tunnel vision, pair **partial identification** with **Abraham Wald's global maximin rule** (Wald 1945; Sniedovich 2012). Wald tested every option against the worst plausible state across the entire admissible domain, not one pet estimate (Wald 1945). Wild fantasy worlds paralyze choice, while single-point info-gap hides distant cliffs. Running Wald maximin over the scientifically admissible set keeps real regime breaks in sight without freezing judgment. When even the best option cracks the global floor, honesty demands pausing irreversible bets and widening physical buffers instead of shrinking the uncertainty ball.

## 6. Strategic Discipline: Living Inside Irreversible Time

Gather all four threads into one clear frame across **World**, **Archive**, and **Institution**.

In the **World**, compounding taxes volatility through variance drag, single timelines cannot wire rescues from parallel clones, and absorbing floors turn brief shortfalls into permanent exits. Heavy-tailed jumps skip smooth stop triggers, and thin slack pushes ruin odds skyward. Knowing the right average offers zero armor beside an absorbing cliff.

In the **Archive**, survivorship bias erases every path that hit zero before analysts began tallying (Wald 1943; Mangel & Samaniego 1984). Intake denominators keep the dead inside the record. Splitting estimated drift from true drift keeps plug-in Kelly from betting on noise, and scanning the *full admissible set* prevents nominal guesses from concealing No-Man's Land (Baker & McHale 2013; Sniedovich 2012).

In the **Institution**, living normativity means keeping buffers wide enough to adapt when surroundings shift, rather than tuning strictly to yesterday's mean (Canguilhem 1943/1966; Holling 1973). Hard budget rules stop losses from migrating onto neighbors through soft-budget rescues (Kornai 1986). Here **the minimum is not a weighted sum**. Crisp forecasts atop zero reserve still end in impotent lucidity before ruin, while deep reserves paired with censored logs or captured rules still undersize risk or invite looting.

Where *do* ensemble averages genuinely earn trust? Not every human choice hugs an absorbing cliff. Cross-sectional expectation shines whenever risks truly **pool** across independent units with binding transfers and bounded single losses far above survival. It also needs steady finite-variance shock laws and transparent logging of failed trials. Cooperative insurance, randomized field plots, and reversible micro-trials inside capped budgets work precisely because they *build* ergodicity and keep absorption away. Strategy comes down to knowing **which ground lies under your feet** before picking a tool. Never treat one human life, watershed, clinic, or republic as a tray of disposable coins tossed beside an infinite treasury.

> **Domain boundary:** Geometric Brownian motion formulas for variance drag, Kelly leverage, and barrier odds assume constant drift, constant finite volatility, continuous paths, and frictionless execution. Whenever shocks carry infinite-variance heavy tails with tail exponent at or below two, arrive as jumps, shift regimes, or trigger fire-sale feedback, Gaussian Kelly formulas cease to certify safety. Tail-aware stress bounds, structural caps, and physical reserve floors must take over.

## Formal Note

This note collects the symbolic derivations, limit checks, and boundary conditions underpinning the chapter, aligned with [Appendix A](appendix-a-mathematics.md) and the collision-free symbol registry in [Appendix E](appendix-e-lexicon.md). All results remain strictly symbolic; zero empirical parameter instantiations are invented.

To keep symbols separate across domains in line with [Appendix E](appendix-e-lexicon.md), $r$ denotes the constant risk-free carrying rate strictly within Section 2 below, not the exponential transform argument $s$ in Cramér–Lundberg ruin theory; $R\_{\mathrm{L}} > 0$ denotes the Lundberg adjustment coefficient, not physical reserve stock $B$ or binary recording indicator $R$; $\phi\_K$ denotes the fractional Kelly multiplier, not queue congestion factor $\phi(\rho)$; $\alpha\_{\mathrm{IG}}$ denotes the info-gap uncertainty radius, not Pareto tail exponent $\alpha$ or network overload tolerance $\alpha\_{\mathrm{tol}}$; and $W\_t$ denotes wealth along a single compounding trajectory, not calendar window or allostatic wear.

### 1. Discrete Multiplicative Asymmetry and Cash-Sleeve Scaling

Consider an independent, identically distributed (i.i.d.) discrete two-state multiplicative factor taking values $(1 + u)$ and $(1 - d)$ with equal probability, where $0 < d < 1$ and $u > d$. The single-step arithmetic expectation exceeds unity:

$$\mathbb{E}[M\_1] = \frac{(1 + u) + (1 - d)}{2} = 1 + \frac{u - d}{2} > 1.$$

Along one timeline experiencing one favorable step and one unfavorable step (in either order), wealth multiplies by:

$$(1 + u)(1 - d) = 1 + u - d - ud.$$

Hence the two-step multiplicative factor satisfies $(1 + u)(1 - d) < 1$ if and only if $u - d < ud$, even while $\mathbb{E}[M\_1] > 1$. In the symmetric special case $u = d = g \in (0, 1)$, arithmetic mean return vanishes identically while $(1 + g)(1 - g) = 1 - g^2 < 1$.

Now introduce an unexposed cash sleeve of initial share $1 - w$ alongside risky share $w \in (0, 1)$ under symmetric step size $g \in (0, 1)$:

1. **Unrebalanced (fixed idle cash):** Cash remains $1 - w$ while the risky sleeve undergoes both factors, yielding terminal wealth $(1 - w) + w(1 + g)(1 - g) = 1 - w g^2$ (fractional shrinkage linear in $w$).
2. **Actively rebalanced (constant risky share $w$):** Each step applies factor $(1 \pm wg)$ to total wealth, yielding terminal wealth $(1 + wg)(1 - wg) = 1 - w^2 g^2$ (fractional shrinkage quadratic in $w$, strictly smaller loss than $1 - wg^2$ for all $w \in (0, 1)$).

### 2. Geometric Brownian Motion: Ensemble Versus Time-Average Growth

Let wealth $W\_t > 0$ evolve from $W\_0 > 0$ under constant-coefficient geometric Brownian motion (Itô 1951; Peters 2019):

$$\frac{dW\_t}{W\_t} = \mu\mkern2mu dt + \sigma\mkern2mu dB\_t^{\mathrm{BM}}, \qquad \mu \in \mathbb{R},\quad \sigma > 0,$$

where $B\_t^{\mathrm{BM}}$ is standard Brownian motion. Applying Itô's lemma to $\ln W\_t$ gives the exact pathwise solution:

$$W\_t = W\_0 \exp\\!\left[\left(\mu - \frac{1}{2}\sigma^2\right)t + \sigma B\_t^{\mathrm{BM}}\right].$$

Using $\mathbb{E}[e^{\sigma B\_t^{\mathrm{BM}}}] = e^{\sigma^2 t / 2}$ and $\mathrm{Var}(e^{\sigma B\_t^{\mathrm{BM}}}) = e^{\sigma^2 t}(e^{\sigma^2 t} - 1)$ yields the first two moments:

$$\mathbb{E}[W\_t] = W\_0 e^{\mu t}, \qquad \mathrm{Var}\\!\left(\frac{W\_t}{W\_0}\right) = e^{2\mu t}\bigl(e^{\sigma^2 t} - 1\bigr).$$

Comparing exponential growth rates exposes the variance-drag gap $\frac{1}{2}\sigma^2$:

$$\bar{g}\_{\mathrm{ens}} := \frac{1}{t}\ln\frac{\mathbb{E}[W\_t]}{W\_0} = \mu, \qquad \bar{g}\_{\mathrm{time}} := \lim\_{t \to \infty}\frac{1}{t}\ln\frac{W\_t}{W\_0} = \mu - \frac{1}{2}\sigma^2 \quad \text{(a.s.)},$$

since $B\_t^{\mathrm{BM}} / t \to 0$ almost surely as $t \to \infty$. Therefore $\bar{g}\_{\mathrm{ens}} - \bar{g}\_{\mathrm{time}} = \frac{1}{2}\sigma^2 > 0$. Whenever $0 < \mu < \frac{1}{2}\sigma^2$, the ensemble mean diverges ($\mathbb{E}[W\_t] \to +\infty$) and wealth variance diverges ($\mathrm{Var}(W\_t) \to +\infty$, since $2\mu + \sigma^2 > 0$), yet $\bar{g}\_{\mathrm{time}} < 0$ implies $\lim\_{t\to\infty} W\_t = 0$ almost surely.

### 3. Kelly Optimum, Overbetting Penalty, Fractional Scaling, and Shrinkage

Allocate fraction $f \in \mathbb{R}$ to the risky diffusion and $(1 - f)$ to a constant risk-free rate $r$, yielding $dW\_t / W\_t = \bigl(r + f(\mu - r)\bigr)\mkern2mu dt + f\sigma\mkern2mu dB\_t^{\mathrm{BM}}$ (Kelly 1956; Merton 1969). The pathwise time-average growth rate is:

$$\bar{g}\_{\mathrm{time}}(f) = r + f(\mu - r) - \frac{1}{2}f^2\sigma^2.$$

Differentiating gives $\bar{g}\_{\mathrm{time}}'(f) = (\mu - r) - f\sigma^2$ and $\bar{g}\_{\mathrm{time}}''(f) = -\sigma^2 < 0$, establishing strict concavity with unique global maximizer (the Kelly fraction):

$$f^\ast = \frac{\mu - r}{\sigma^2}.$$

Writing any leverage displacement as $f = f^\ast + \Delta\_f$ ($\Delta\_f \in \mathbb{R}$) yields the exact symmetric quadratic penalty:

$$\bar{g}\_{\mathrm{time}}(f^\ast + \Delta\_f) = \bar{g}\_{\mathrm{time}}(f^\ast) - \frac{1}{2}\sigma^2 \Delta\_f^2, \qquad \bar{g}\_{\mathrm{time}}(f^\ast) = r + \frac{(\mu - r)^2}{2\sigma^2}.$$

Factoring the excess time-average growth rate over $r$:

$$\bar{g}\_{\mathrm{time}}(f) - r = f(\mu - r) - \frac{1}{2}f^2\sigma^2 = \frac{1}{2}\sigma^2 f(2f^\ast - f).$$

For favorable excess drift ($\mu > r$, hence $f^\ast > 0$), $\bar{g}\_{\mathrm{time}}(f) - r$ vanishes at $f = 0$ and $f = 2f^\ast$, stays strictly positive on $(0, 2f^\ast)$, and turns **strictly negative for all $f > 2f^\ast$** (and all $f < 0$). At $f = 2f^\ast$, $\ln(W\_t e^{-rt}/W\_0) = 2f^\ast\sigma B\_t^{\mathrm{BM}}$ is a driftless Brownian motion, hitting every lower relative threshold almost surely by one-dimensional recurrence.

Setting fractional Kelly $f = \phi\_K f^\ast$ ($\phi\_K > 0$) and defining excess peak growth $g\_{\max}^{\mathrm{ex}} := (\mu - r)^2/(2\sigma^2)$ and log-variance rate $v\_{\ln}(f) := f^2\sigma^2$ yields:

$$\frac{\bar{g}\_{\mathrm{time}}(\phi\_K f^\ast) - r}{g\_{\max}^{\mathrm{ex}}} = \phi\_K(2 - \phi\_K), \qquad \frac{v\_{\ln}(\phi\_K f^\ast)}{v\_{\ln}(f^\ast)} = \phi\_K^2.$$

At half-Kelly ($\phi\_K = \frac{1}{2}$), excess growth retains $\frac{3}{4}$ of its optimum while log-variance drops to $\frac{1}{4}$ (MacLean, Thorp, & Ziemba 2010). For the discounted wealth process $\tilde{W}\_t = W\_t e^{-rt}$ starting at $W\_0 > 0$ and any operable floor $b \in (0, W\_0)$, the martingale $\tilde{W}\_t^{\theta}$ satisfies $\theta(\mu - r)f + \frac{1}{2}\theta(\theta - 1)f^2\sigma^2 = 0$, giving nonzero root $\theta = 1 - \frac{2f(\mu - r)}{f^2\sigma^2} = 1 - \frac{2}{\phi\_K}$. Optional stopping for $\phi\_K \in (0, 2)$ ($\theta < 0$) yields the exact barrier-hitting probability:

$$\mathbb{P}\\!\left(\inf\_{t \ge 0} \tilde{W}\_t \le b\right) = \left(\frac{b}{W\_0}\right)^{2/\phi\_K - 1},$$

which equals $b/W\_0$ at $\phi\_K = 1$, $(b/W\_0)^3$ at $\phi\_K = \frac{1}{2}$, and approaches $1$ as $\phi\_K \to 2^-$.

Under finite-sample estimation of $\mu$ with variance-effective count $n\_{\mathrm{eff}}^{\mathrm{var}} > 0$ and known $\sigma^2 > 0$, unit-period predictive-variance replacement yields the baseline floor $k(n\_{\mathrm{eff}}^{\mathrm{var}}) = \bigl(1 + 1/n\_{\mathrm{eff}}^{\mathrm{var}}\bigr)^{-1} \in (0, 1)$, whereas Baker & McHale's (2013) signal-to-noise shrinkage is:

$$k\_{\mathrm{SNR}} = \left(1 + \frac{\sigma^2}{n\_{\mathrm{eff}}^{\mathrm{var}}(\mu - r)^2}\right)^{-1} \in (0, 1),$$

which applies strictly stronger shrinkage than $k(n\_{\mathrm{eff}}^{\mathrm{var}})$ whenever $|\mu - r| < \sigma$ (note that replacing $\mu$ by a noisy estimate $\hat{\mu}$ requires further adjustment when $\sigma^2$ itself is unknown or return tails satisfy $\alpha \le 2$).

### 4. Classic Gambler's Ruin and Cramér–Lundberg Ruin Bound

Consider a discrete random walk starting at integer capital $i \in \lbrace 0, 1, \dots, N \rbrace$ with absorbing barriers at $0$ (ruin) and $N$ (upper target), stepping $+1$ with probability $p \in (0, 1)$ and $-1$ with $q = 1 - p$ (Asmussen & Albrecher 2010). Ruin probability $P\_{\mathrm{ruin}}(i)$ obeys the linear recurrence $P\_{\mathrm{ruin}}(i) = p P\_{\mathrm{ruin}}(i + 1) + q P\_{\mathrm{ruin}}(i - 1)$ with boundary conditions $P\_{\mathrm{ruin}}(0) = 1$ and $P\_{\mathrm{ruin}}(N) = 0$. Defining $\gamma\_{\mathrm{gr}} := q/p$ yields:

$$P\_{\mathrm{ruin}}(i) = \begin{cases} \dfrac{\gamma\_{\mathrm{gr}}^i - \gamma\_{\mathrm{gr}}^N}{1 - \gamma\_{\mathrm{gr}}^N}, & p \ne \frac{1}{2}, \\\\[10pt] \dfrac{N - i}{N}, & p = \frac{1}{2}, \end{cases}$$

where the fair-game case follows smoothly via $\lim\_{\gamma\_{\mathrm{gr}} \to 1} (\gamma\_{\mathrm{gr}}^i - \gamma\_{\mathrm{gr}}^N)/(1 - \gamma\_{\mathrm{gr}}^N) = (N - i)/N$ by L'Hôpital's rule. Letting $N \to \infty$ gives $P\_{\mathrm{ruin}}(i) = 1$ for $p \le \frac{1}{2}$, and $P\_{\mathrm{ruin}}(i) = (q/p)^i > 0$ even when the game favors the player ($p > \frac{1}{2}$).

In continuous time, for a compound Poisson surplus $U(t) = B + ct - \sum\_{j=1}^{N(t)} X\_j$ with arrival intensity $\lambda > 0$, positive claim mean $\mu\_{\mathrm{shock}} = \mathbb{E}[X\_j] > 0$, net positive safety loading $c > \lambda \mu\_{\mathrm{shock}}$, and light-tailed moment-generating function $M\_X(s) = \mathbb{E}[e^{sX}]$ satisfying $\lim\_{s \uparrow s\_{\max}} M\_X(s) = +\infty$, the Cramér–Lundberg inequality bounds infinite-horizon ruin probability by $\psi(B) \le e^{-R\_{\mathrm{L}} B}$, where $R\_{\mathrm{L}} > 0$ is the unique positive root of $\lambda(M\_X(R\_{\mathrm{L}}) - 1) = c R\_{\mathrm{L}}$ (Lundberg 1903; Cramér 1930; Asmussen & Albrecher 2010). Under heavy-tailed shocks with $M\_X(s) = +\infty$ for every $s > 0$, no positive root $R\_{\mathrm{L}}$ exists and the exponential certificate collapses entirely.

### 5. Info-Gap Robustness Horizon and Sniedovich Equivalence

Let $Q$ denote the set of feasible decisions, $\tilde{u}$ a nominal point estimate of the uncertain parameter $u$, and $\lbrace \mathcal{U}(\alpha\_{\mathrm{IG}}, \tilde{u}) : \alpha\_{\mathrm{IG}} \ge 0 \rbrace$ a nested family of uncertainty sets expanding with horizon $\alpha\_{\mathrm{IG}} \ge 0$ (so $0 \le \alpha\_1 \le \alpha\_2 \implies \mathcal{U}(\alpha\_1, \tilde{u}) \subseteq \mathcal{U}(\alpha\_2, \tilde{u})$ and $\mathcal{U}(0, \tilde{u}) = \lbrace \tilde{u} \rbrace$). Given reward function $\mathcal{R}(q, u)$ and critical satisficing floor $r\_c$, Ben-Haim's (2006) info-gap robustness function is:

$$\hat{\alpha}\_{\mathrm{IG}}(q, r\_c) := \sup\\!\left\lbrace \alpha\_{\mathrm{IG}} \ge 0 : \inf\_{u \in \mathcal{U}(\alpha\_{\mathrm{IG}}, \tilde{u})} \mathcal{R}(q, u) \ge r\_c \right\rbrace,$$

adopting the convention $\hat{\alpha}\_{\mathrm{IG}}(q, r\_c) = 0$ when the feasible set is empty. As Sniedovich (2007; 2012) demonstrates, maximizing $\hat{\alpha}\_{\mathrm{IG}}(q, r\_c)$ over $q \in Q$ reduces directly to the nested local Wald maximin problem anchored at $\tilde{u}$: evaluating the supremum $\sup\\!\left\lbrace \alpha\_{\mathrm{IG}} \ge 0 : \sup\_{q \in Q} \inf\_{u \in \mathcal{U}(\alpha\_{\mathrm{IG}}, \tilde{u})} \mathcal{R}(q, u) \ge r\_c \right\rbrace$ (convention $0$ when empty), provided the outer supremum over $q \in Q$ is attained so the equivalence holds over effectively feasible decision sets rather than assuming a largest $\alpha\_{\mathrm{IG}}$ or maximizing $q^\ast$ exists.

**No-Man's-Land reversal:** Assuming $\hat{\alpha}\_{\mathrm{IG}}(A, r\_c) < \infty$ is attained, let $U \supseteq \mathcal{U}(\hat{\alpha}\_{\mathrm{IG}}(A, r\_c), \tilde{u})$ be the full admissible uncertainty set and let $r\_{\mathrm{Wald}} \le r\_c$ be a global survival floor. Whenever two decisions $A, B \in Q$ satisfy $\hat{\alpha}\_{\mathrm{IG}}(A, r\_c) > \hat{\alpha}\_{\mathrm{IG}}(B, r\_c)$ yet there exists $u\_\dagger \in U \setminus \mathcal{U}(\hat{\alpha}\_{\mathrm{IG}}(A, r\_c), \tilde{u})$ with:

$$\mathcal{R}(A, u\_\dagger) < r\_{\mathrm{Wald}} \le \inf\_{u \in U} \mathcal{R}(B, u),$$

in the pairwise comparison over $\lbrace A, B \rbrace$, info-gap prefers the fragile option $A$ while global Wald maximin over $U$ (Wald 1945) prefers $B$; neither ranking implies global selection over $Q$ without searching the full feasible set.

*Co-diagnostic scope:* Evaluating a finished trajectory via $\mathcal{D}\_{\mathrm{diag}} = (M\_{\mathrm{Leontief}}, \Theta\_{\mathrm{basin}})$ with $M\_{\mathrm{Leontief}} = \min(S\_{\mathrm{epi}}, S\_{\mathrm{vital}}, S\_{\mathrm{gov}})$ remains strictly retrospective, never a live control rule.

## Bridge

Tracing one fragile ledger across irreversible time exposes how variance drag erodes growth, how overbetting invites absorption, and how local robustness misses ruin beyond its neighborhood. Yet institutions rarely stand alone: grids, food webs, and financial markets couple tightly, letting tiny initial errors outrun sensors and dumping one failed link's load straight onto its neighbors. [Chaos, Coupling, and Cascading Networks](12-chaos-coupling-and-cascading-networks.md) steps into coupled systems, anchoring deterministic unpredictability and cascading collapse in the August 2003 Northeast Blackout (U.S.–Canada Power System Outage Task Force 2004).
