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

Picture two ledgers resting side by side on a hospital boardroom table. Both describe the same clinic reserve facing the same sequence of annual swings: healthy winters expand the reserve by a generous proportion, while harsh winters cut it by a steep proportion, and the arithmetic average change across all possible outcomes sits comfortably above zero.

Ledger A computes an **ensemble average**: it imagines a fleet of identical, independent sister clinics facing one round of winter risk at the exact same instant, sums their year-end balances, and divides by fleet size. Lucky streaks pull that fleet average sharply upward, tempting a board to approve leaner reserves, heavier borrowing, and faster expansion.

Ledger B computes a **time average**: it follows **one clinic** step after step along its unbroken history. This winter's loss shrinks the base next spring's recovery must multiply; no parallel clone wires cash across dimensions to cover the shortfall. Worse, crossing below a debt covenant or oxygen floor does not record a temporary dip awaiting rebound. It ends operation permanently. What prospers across parallel worlds can quietly extinguish nearly every individual path that lives through it.

That gap between cross-sectional expectation and lived trajectory sits at the core of survival, ruin, and endurance. Whenever consequences multiply rather than add inside irreversible floors, naive averages stop describing the terrain an actor actually inhabits.

## 1. Two Averages: Ensemble Expectation Versus Unbroken History

The classical origin reaches back to Daniel Bernoulli's St. Petersburg problem (Bernoulli 1738/1954). A fair coin doubles a payout on every consecutive head until the first tail ends the round. Because payouts double while probabilities halve, each branch adds an equal slice to the arithmetic expectation, pushing expected monetary value to infinity, yet prudent merchants refuse to stake an estate on one ticket. Bernoulli answered psychologically, replacing raw wealth with logarithmic utility because marginal coins matter more to a pauper than to a magnate (Bernoulli 1738/1954).

Statistical physics reframed that paradox dynamically (Peters & Gell-Mann 2016; Peters 2019). A system is **ergodic** when one long path visits the state space in exact proportion to the invariant law, so averaging along one trajectory reproduces the ensemble average across parallel copies. Standard decision models routinely assume that equivalence, substituting cross-sectional expectation for a lone actor's time average (Peters 2019).

Compare two elementary accumulation laws without inventing a single numeric simulation:

1. **Additive accumulation.** Each round adds or subtracts an independent, identically distributed increment of finite variance against a fixed base. An early loss never shrinks tomorrow's gain; absent fatal floors, parallel pooling resembles sequential play.
2. **Multiplicative accumulation.** Each round scales surviving wealth by a random factor. Suppose a symmetric coin multiplies wealth by $(1 + g)$ on a gain and $(1 - g)$ on a loss ($0 < g < 1$). Arithmetic average return is zero, yet one gain and one loss yield $(1 + g)(1 - g) = 1 - g^2 < 1$, eroding wealth steadily in either order.

Sharper still is the asymmetric case: factors $(1 + u)$ and $(1 - d)$ with $u > d > 0$ at equal probability. Arithmetic mean return $(u - d)/2$ stays strictly positive, sending ensemble expectation upward without bound, yet one gain and one loss yield $(1 + u)(1 - d) = 1 + (u - d - ud)$. Whenever $u - d < ud$, the paired factor drops below unity. The ensemble climbs while the lived trajectory decays toward zero.

That divergence needs no loss aversion or psychology; it springs straight from compounding dynamics (Peters & Gell-Mann 2016) inside irreversible entropic time (Georgescu-Roegen 1971). Treating an ensemble mean as a proxy for one timeline requires **stationarity** (an unchanging shock law), **ergodicity** (single-path exploration matching invariant weights), and a **sufficient horizon** (long enough for transients to settle). Compounding, regime drift, and absorbing floors break all three routinely.

Equally important, avoid replacing one dogma with another. Critics properly warn that maximizing long-run logarithmic growth does not dominate every coherent finite-horizon preference under serial dependence or non-logarithmic utility (Samuelson 1971; Ford & Kay 2023; Ford & Kay 2024; Hulme et al. 2023). For genuinely pooled, bounded, independent risks backed by ample reserves, ensemble expectation remains sound (Ford & Kay 2023; Hulme et al. 2023). Ergodicity economics exposes the hidden pooling premise smuggled into naive expectation maximization (Peters 2019); Stochology applies it strictly as a **vital survival constraint** for unpooled trajectories, leaving choices inside the safe corridor open to community judgment.

| Property | Ensemble Average | Time Average |
| :--- | :--- | :--- |
| **What it averages** | Many parallel, independent copies at one moment | One unbroken trajectory across sequential steps |
| **Implicit institutional premise** | Losses and gains pool seamlessly across copies | Each surviving step becomes the base for the next |
| **Behavior under symmetric multiplicative swings** | Arithmetic mean equals zero, predicting flat wealth | Compounding factor $1 - g^2 < 1$ decays steadily |
| **Behavior under fatal floors** | Dead copies dilute the mean modestly while lucky tails dominate | First contact ends the trajectory permanently |
| **When it guides action reliably** | Pooled, repeatable, bounded, independent, non-absorbing trials | Single balance sheets, ecosystems, bodies, and sovereign reserves |

## 2. Absorbing Barriers, Gambler's Ruin, and the Missing Dead

Multiplicative erosion pulls a balance sheet downward gradually. An **absorbing barrier** snaps the game shut abruptly. In Markov chain theory and risk analysis, an absorbing state is a boundary state whose probability of leaving once entered equals zero (Asmussen & Albrecher 2010). Once reserves hit zero cash with credit revoked, once a biological population drops below viable reproduction, once a dam breaches or a heart stops beyond resuscitation, the system does not draw tomorrow's coin flip hoping for a favorable streak to average things out. Tomorrow never arrives for that trajectory.

Consider the classic **gambler's ruin** problem formalized across actuarial and applied probability (Asmussen & Albrecher 2010). An actor starts with discrete capital sitting between a ruin barrier at zero and a target threshold above, stepping up or down by one unit per round under independent trials. Two structural lessons jump out immediately from the exact algebra developed in the Formal Note below. First, even in a perfectly **fair** contest where upward and downward steps carry identical probabilities, a finite actor playing against an adversary with far deeper pockets faces ruin probability approaching certainty as the adversary's capital grows without bound. Second, even in a **favorable** contest where upward steps strictly outweigh downward steps, starting with a thin cushion leaves a strictly positive probability of hitting the absorbing floor before favorable drift ever saves the path. Long-run edge never cancels short-run extinction risk.

Actuarial science extended this cliff to continuous surplus via Cramér–Lundberg theory (Lundberg 1903; Cramér 1930; Asmussen & Albrecher 2010): reserves grow from steady inflow while random lump-sum claims arrive. When inflow exceeds mean outflow *and* claim tails decay exponentially, ruin probability falls exponentially with initial headroom. Two traps hide inside that theorem:

1. **Thin slack collapses protection nonlinearly.** Pushing inflow toward mean outflow drives the adjustment coefficient toward zero, sending required buffers toward infinity.
2. **Heavy tails erase the exponential bound.** Under power-law claims, the moment-generating function diverges everywhere positive (Mandelbrot 1963; Asmussen & Albrecher 2010); no positive adjustment coefficient exists, and one severe claim leaps straight past ordinary reserves.

Note a subtle mathematical irony: a Markov chain with a reachable absorbing barrier still possesses a stationary, trivially ergodic distribution, namely a point mass parked on ruin. Convergence to extinction is still convergence; what fails is misreading positive active-state means as proof of safe ongoing life.

Absorbing barriers also blind the **Archive** because dead units stop reporting. Examining bullet holes solely on returning wartime bombers, Abraham Wald saw riddled wings and spotless engines (Wald 1943; Mangel & Samaniego 1984). Missing hits marked where aircraft fell into the sea before tallying. Studying only surviving clinics, funds, or firms commits identical **survivorship bias**, censoring absorbed failures and flattening apparent risk. Only **intake denominators** tracking every entrant from day one keep casualties inside the record.

Institutional rescues obscure absorption rather than abolishing it. Under János Kornai's **soft budget constraint**, threatened agencies expect bailouts from a central treasury (Kornai 1986). Rescue halts local closure momentarily, yet real losses never evaporate; they migrate onto taxpayers, neighboring balance sheets, or future cohorts that never consented to bear them.

## 3. Variance Drag and the Arithmetic of Compounding Erosion

Return to a single continuous trajectory free of bailouts and ask a precise question: even *before* hitting a fatal floor, how hard does volatility punish compounding growth?

In continuous time, Kiyosi Itô's stochastic calculus revealed a term absent from ordinary deterministic rules (Itô 1951). When a quantity evolves under multiplicative shocks with instantaneous expected return rate (drift) and instantaneous volatility (standard deviation of shocks per square root of time), ordinary intuition predicts that the logarithm of wealth should climb at the drift rate itself. It does not. Because the logarithm function is strictly concave, positive shocks and negative shocks of equal percentage magnitude do not cancel symmetrically around a straight line; the downside bites deeper than the upside lifts. Applying Itô's formula pulls out an exact downward correction equal to **half the instantaneous variance rate** (Itô 1951; Peters 2019).

That subtraction is **Itô variance drag** (also called volatility drain). It cleanly separates the two growth rates that linear thinking conflates:

- The **ensemble-average growth rate** of expected wealth across parallel copies equals the bare drift rate. Volatility disappears from the cross-sectional average completely.
- The **time-average growth rate** along almost every individual compounding path equals the drift rate *minus* half the variance rate. Volatility directly taxes realized compounding growth.

Trace the variance-to-drift boundary. Whenever drift stays strictly positive yet instantaneous variance exceeds **twice** drift, the ensemble mean explodes exponentially and cross-sectional wealth variance explodes faster still, lifted by an ever-thinner sliver of lucky trajectories. Meanwhile, almost every lone path experiences negative time-average growth and decays toward zero (Peters 2019).

Holding cash beside risky exposure exposes a sharp mechanical contrast. With **fixed idle cash** untouched during symmetric percentage swings on the risky sleeve alone, fractional portfolio loss scales **linearly** with the risky share times the squared swing. With **active rebalancing** restoring a constant target risky share of total wealth after each step, fractional loss scales with the **square** of the risky share times the squared swing, compressing compounding drag strictly inside $(0, 1)$.

Smooth diffusion formulas still understate danger whenever shocks arrive as discontinuous **Lévy-like jumps** (Mandelbrot 1963). Stop-loss orders cannot fill at quoted levels when illiquidity leaps straight past triggers, and smooth rising-variance warnings stay mute ahead of sudden cliffs. Variance drag sets only the gentle-volatility floor; jump risk stacks directly above it.

## 4. Optimal Growth, Overbetting, and Fractional Kelly Under Uncertainty

Once variance drag appears in plain sight, an unavoidable strategic question follows: if zero exposure leaves an institution stagnant and full leverage lets variance drag devour it, how much exposure maximizes long-run compounding without crossing into self-destruction?

John L. Kelly, Jr. solved that question inside information theory rather than finance, linking optimal betting across noisy communication channels directly to Shannon's channel capacity (Kelly 1956). For a multiplicative wager with positive edge and known shock law, Kelly showed that maximizing the asymptotic expected logarithmic growth rate maximizes the exponential pace at which a lone trajectory compounds over time (Kelly 1956; Breiman 1961). In continuous-time diffusion with constant drift, constant volatility, and a risk-free carrying rate, the same optimization yields the famous **Kelly fraction**: excess expected return divided by return variance (Kelly 1956; Merton 1969). Note how Robert C. Merton arrived at the identical ratio as the logarithmic special case of continuous-time lifetime portfolio selection under constant relative risk aversion (Merton 1969).

Look at the **time-average growth parabola** over leverage fraction: a symmetric curve peaking at Kelly. Three ruthless consequences follow:

1. **Overbetting buys zero extra growth.** Any stake above Kelly matches the asymptotic growth of its mirror stake below Kelly, yet endures strictly higher log-variance and higher ruin odds. In the growth–drawdown plane, stakes past Kelly are strictly dominated.
2. **Double Kelly erases all edge.** Twice the Kelly fraction pushes excess compounding growth to zero (a driftless relative random walk hitting every lower floor almost surely); going past twice Kelly flips excess growth strictly negative.
3. **Flat summit, steep variance.** Stepping down to **half-Kelly** forfeits only **one quarter** of peak excess growth while cutting log-variance to **one quarter**, sharply reducing drawdown severity (MacLean, Thorp, & Ziemba 2010). Under zero carrying rate in geometric Brownian motion, full Kelly leaves floor-hitting odds linear in floor-to-capital ratio, half-Kelly **cubes** it, and double Kelly drives it to unity.

Real actors never know exact drift; they estimate it noisily from finite archives. Plugging sample estimates straight into Kelly creates an **overbetting trap** because upward errors cross asymmetrically into the negative-growth cliff (Baker & McHale 2013). Parameter uncertainty therefore forces **epistemic shrinkage**, pulling leverage downward as effective sample size falls or volatility swamps signal. Even unit-period predictive-variance shrinkage is only a floor; low signal-to-noise ratios demand sharper signal-to-noise shrinkage (Baker & McHale 2013).

Leverage also interacts with thin markets. Losses trigger simultaneous collateral calls and withdrawals, forcing fire sales that depress prices further, feeding the exact **margin-liquidity spiral** exposed by Long-Term Capital Management (Lowenstein 2000; Brunnermeier & Pedersen 2009). Fractional Kelly caps soften variance drag *and* keep exits open before forced unwinds bite. Still, Kelly remains a **survival ceiling**, never a universal moral target under short horizons, heavy tails, or serial dependence (Samuelson 1971; Mandelbrot 1963; MacLean, Thorp, & Ziemba 2010; Ford & Kay 2023; Hulme et al. 2023).

## 5. Info-Gap Robustness and the Locality Trap

So far our tools assumed that the analyst possessed at least a rough probability law for shocks, even if its drift was estimated noisily or its tails ran heavy. What happens under **deep** or **severe** uncertainty, the Knightian realm where no credible probability distribution can be written down at all (Knight 1921; Keynes 1921)?

Yakov Ben-Haim proposed **info-gap decision theory** precisely for problems where information looks too sparse for probabilities (Ben-Haim 2006). Rather than assigning likelihoods across competing futures, info-gap anchors itself to one **nominal best-guess model** and grows a nested family of uncertainty sets radiating outward from that guess by a dimensionless horizon radius. For any candidate policy, its **robustness radius** is the largest uncertainty horizon over which the policy still satisfies a minimal survival or performance threshold across every scenario inside the ball. Rather than chasing the highest hoped-for reward at the nominal guess, info-gap urges the decision-maker to **satisfice**: choose the option whose acceptable performance survives the widest deviation radius around the best estimate (Ben-Haim 2006).

On first encounter, that idea sounds wonderfully pragmatic. Who could object to abandoning fragile optimization in favor of widening a safety radius? Yet Moshe Sniedovich proved a devastating structural critique (Sniedovich 2007; Sniedovich 2012). Info-gap decision theory is not a revolutionary alternative to classical robust optimization; mathematically, it is an instance of **local maximin sensitivity** tethered tightly to a single nominal point estimate. Because the method maximizes how far outward from the nominal guess an option can walk before breaching the critical threshold, it remains blind to whatever horrors lurk **just past** that horizon.

![Info-gap robustness and Sniedovich locality critique](figures/fig-02-infogap-sniedovich.svg)

*Figure 1: Info-gap local robustness horizon versus global Wald maximin floor, illustrating Sniedovich's critique (Sniedovich 2012). Option A (dashed rose curve) achieves a wider local robustness radius above the critical survival threshold near the nominal estimate, yet collapses into ruin inside the uninspected No-Man's Land beyond its crossing point; Option B (solid emerald curve) accepts a narrower local radius while remaining safely above the global floor across the full admissible domain.*

Study the diagram above carefully, for it crystallizes one of the deepest traps in decision theory under severe uncertainty. Trace both curves moving rightward as the true state drifts farther from the nominal estimate:

- **Option A (Fragile Local Optimum, dashed rose curve)** shines brightly near the nominal guess and holds itself above the critical survival threshold across a wider local radius than Option B. Evaluated strictly by Ben-Haim's local robustness score, Option A wins outright.
- **Option B (Robust Satisficing, solid emerald curve)** accepts a slightly narrower local radius before dipping below the critical threshold, yet flattens gently and stays permanently **above** the global safety floor across the entire admissible domain.
- **Sniedovich's "No-Man's Land"** begins the very instant the uncertainty horizon steps past Option A's crossing point. Info-gap stops inspecting once Option A hits the threshold line. Inside that uninspected territory, Option A plunges off a cliff into catastrophic ruin, whereas Option B absorbs the shock intact (Sniedovich 2012).

Consider how routinely real institutions walk straight into Sniedovich's No-Man's Land. An infrastructure planner anchors design assumptions to a smooth nominal forecast of rainfall, inflation, or network demand, picks the engineering architecture that withstands the widest *local* perturbation around that forecast while staying cheaply profitable, and ignores what happens under a regime break sitting outside the perturbation ball. A portfolio manager tunes a hedging rule to stay above minimum return across broad *local* swings around recent historical correlations, oblivious to the possibility that a global credit freeze flips correlations entirely into No-Man's Land. Anchoring robustness to a wrong nominal guess delivers **local confidence wearing global armor** (Sniedovich 2012).

The antidote pairs **partial identification** with **Abraham Wald's global maximin principle** (Wald 1945; Sniedovich 2012). Wald evaluated candidates against the worst state across the entire admissible domain rather than one pet estimate (Wald 1945). Unrestricted fantasy universes paralyze action; single-point info-gap blinds actors to distant cliffs. Running global Wald maximin over the scientifically admissible partial-identification set keeps plausible regime breaks in sight without surrendering judgment. When even the best option breaches the global floor, honesty demands halting irreversible commitment and widening physical buffers rather than shrinking the uncertainty radius.

## 6. Strategic Discipline: Living Inside Irreversible Time

Step back and gather the four threads of this chapter into one disciplined view across Stochology's three coupled planes of **World**, **Archive**, and **Institution**.

In the **World**, multiplicative dynamics tax volatility directly through variance drag, single timelines cannot pool losses across parallel clones, and absorbing barriers convert temporary shortfalls into permanent exits. Heavy-tailed jumps skip gently computed stop triggers, and near-zero slack pushes ruin probabilities sharply upward. Knowing the exact mean return provides zero shield against ruin when the operating path faces an absorbing cliff.

In the **Archive**, survivorship bias silently erases every path that hit the floor before analysts began tallying outcomes (Wald 1943; Mangel & Samaniego 1984). Retaining intake denominators from day one keeps the dead inside the record. Equally vital, separating estimated drift from true drift prevents plug-in Kelly formulas from mistaking sampling noise for durable edge (Baker & McHale 2013), and auditing uncertainty across the *full admissible set* prevents nominal point guesses from hiding Sniedovich's No-Man's Land (Sniedovich 2012).

In the **Institution**, living normativity means holding physical buffers and slack wide enough to adapt when surroundings shift unexpectedly, rather than tuning operations strictly to yesterday's average (Canguilhem 1943/1966; Holling 1973). Hard budget integrity and honest liability rules keep losses from migrating onto unconsenting neighbors through soft-budget rescues (Kornai 1986). Here **the minimum is not a weighted sum**: spotless epistemic forecasts paired with zero physical margin still collapse through impotent lucidity before ruin, and lavish reserves paired with censored failure logs or captured incentives still undersize risk or invite pillaging.

Equally crucial to intellectual honesty is naming plainly **where ensemble averages genuinely suffice**. Not every human choice sits beside an absorbing cliff. Where risks are genuinely **pooled** across many independent units with binding transfer mechanisms, where individual downside is strictly bounded far above institutional survival, where shock distributions stay stationary with finite variance, and where failed trials remain transparently recorded inside the archive, cross-sectional expectation provides a powerful, legitimate compass. Modern cooperative insurance, randomized agricultural field trials across decoupled plots, and reversible micro-experiments inside protected test budgets thrive precisely because they *engineer* conditions approximating ergodicity and non-absorption. The art of strategy lies in knowing **which terrain you are standing on** before borrowing the tools of the wrong world: never treat an unpooled life, watershed, clinic, or republic as though it were a portfolio of disposable coins tossed inside an infinite treasury.

> **Domain boundary:** Multiplicative geometric Brownian motion formulas for variance drag, Kelly leverage, and barrier-hitting probability assume constant drift, constant finite volatility, continuous sample paths, and frictionless execution. Whenever shocks carry heavy tails with infinite variance ($\alpha \le 2$), arrive as discontinuous jumps, exhibit shifting regimes, or trigger endogenous fire-sale feedback during liquidation, Gaussian Kelly formulas cease to certify safety and must yield to tail-aware stress bounds, structural caps, and physical reserve floors.

## Formal Note

This note collects the symbolic derivations, limit checks, and boundary conditions underpinning the chapter, aligned with [Appendix A](appendix-a-mathematics.md) and the collision-free symbol registry in [Appendix E](appendix-e-lexicon.md). All results remain strictly symbolic; zero empirical parameter instantiations are invented.

To keep symbols distinct across domains in line with [Appendix E](appendix-e-lexicon.md), $r$ denotes the constant risk-free carrying rate strictly within Section 2 below (distinct from the exponential transform argument $s$ in Cramér–Lundberg ruin theory); $R\_{\mathrm{L}} > 0$ denotes the Lundberg adjustment coefficient (distinct from physical reserve stock $B$ and binary recording indicator $R$); $\phi\_K$ denotes the fractional Kelly multiplier (distinct from queue congestion factor $\phi(\rho)$); $\alpha\_{\mathrm{IG}}$ denotes the info-gap uncertainty radius (distinct from Pareto tail exponent $\alpha$ and network overload tolerance $\alpha\_{\mathrm{tol}}$); and $W\_t$ denotes wealth along a single compounding trajectory (distinct from calendar window or allostatic wear).

### 1. Discrete Multiplicative Asymmetry and Cash-Sleeve Scaling

Consider a discrete two-state multiplicative factor taking values $(1 + u)$ and $(1 - d)$ with equal probability, where $u > d > 0$. The single-step arithmetic expectation exceeds unity:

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

adopting the convention $\hat{\alpha}\_{\mathrm{IG}}(q, r\_c) = 0$ when the feasible set is empty. As Sniedovich (2007; 2012) demonstrates, maximizing $\hat{\alpha}\_{\mathrm{IG}}(q, r\_c)$ over $q \in Q$ reduces directly to the nested local Wald maximin problem anchored at $\tilde{u}$: finding the largest $\alpha\_{\mathrm{IG}} \ge 0$ for which $\sup\_{q \in Q} \inf\_{u \in \mathcal{U}(\alpha\_{\mathrm{IG}}, \tilde{u})} \mathcal{R}(q, u) \ge r\_c$.

**No-Man's-Land reversal:** Let $U \supseteq \mathcal{U}(\hat{\alpha}\_{\mathrm{IG}}(A, r\_c), \tilde{u})$ be the full admissible uncertainty set and let $r\_{\mathrm{Wald}} \le r\_c$ be a global survival floor. Whenever two decisions $A, B \in Q$ satisfy $\hat{\alpha}\_{\mathrm{IG}}(A, r\_c) > \hat{\alpha}\_{\mathrm{IG}}(B, r\_c)$ yet there exists $u\_\dagger \in U \setminus \mathcal{U}(\hat{\alpha}\_{\mathrm{IG}}(A, r\_c), \tilde{u})$ with:

$$\mathcal{R}(A, u\_\dagger) < r\_{\mathrm{Wald}} \le \inf\_{u \in U} \mathcal{R}(B, u),$$

info-gap selects the fragile option $A$ while global Wald maximin over $U$ (Wald 1945) selects $B$.

*Co-diagnostic scope:* Evaluating a finished trajectory via $\mathcal{D}\_{\mathrm{diag}} = (M\_{\mathrm{Leontief}}, \Theta\_{\mathrm{basin}})$ with $M\_{\mathrm{Leontief}} = \min(S\_{\mathrm{epi}}, S\_{\mathrm{vital}}, S\_{\mathrm{gov}})$ remains strictly retrospective, never a live control rule.

## Bridge

Tracing one fragile ledger across irreversible time exposes how variance drag erodes growth, how overbetting invites absorption, and how local robustness misses ruin beyond its neighborhood. Yet institutions rarely stand alone: grids, food webs, and financial markets couple tightly, letting tiny initial errors outrun sensors and dumping one failed link's load straight onto its neighbors. [Chaos, Coupling, and Cascading Networks](12-chaos-coupling-and-cascading-networks.md) steps into coupled systems, anchoring deterministic unpredictability and cascading collapse in the August 2003 Northeast Blackout (U.S.–Canada Power System Outage Task Force 2004).
