# Curvature, Leverage, and the Tyranny of Averages

<figure class="stoch-figure stoch-logo-figure">
  <svg xmlns="http://www.w3.org/2000/svg" width="800" height="132" viewBox="0 0 800 132" fill="none" role="img" aria-label="Stochology BOOK II · CH08 · Curvature, Leverage, and the Tyranny of Averages">
  <defs>
    <linearGradient id="bk2-ch08-rule" x1="2" y1="78" x2="612" y2="78" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#3730a3"/>
      <stop offset="58%" stop-color="#96adff"/>
      <stop offset="100%" stop-color="#e7e6f7"/>
    </linearGradient>
    <radialGradient id="bk2-ch08-glow" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#96adff" stop-opacity="0.36"/>
      <stop offset="58%" stop-color="#e7e6f7" stop-opacity="0.28"/>
      <stop offset="100%" stop-color="#e7e6f7" stop-opacity="0"/>
    </radialGradient>
    <linearGradient id="bk2-ch08-bowl" x1="24" y1="96" x2="104" y2="30" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#3730a3" stop-opacity="0.24"/>
      <stop offset="55%" stop-color="#96adff" stop-opacity="0.26"/>
      <stop offset="100%" stop-color="#e7e6f7" stop-opacity="0.38"/>
    </linearGradient>
  </defs>
  <rect x="0" y="0" width="800" height="132" rx="10" fill="#e7e6f7" fill-opacity="0.62"/>
  <g>
    <circle cx="64" cy="66" r="48" fill="url(#bk2-ch08-glow)"/>
    <line x1="94" y1="22" x2="94" y2="108" stroke="#96adff" stroke-width="1.6" stroke-dasharray="4 3"/>
    <path d="M 22 96 Q 62 94 88 26 L 88 96 Z" fill="url(#bk2-ch08-bowl)"/>
    <path d="M 22 96 Q 62 94 88 26" fill="none" stroke="#3730a3" stroke-width="2.4" stroke-linecap="round"/>
    <line x1="30" y1="94" x2="82" y2="44" stroke="#3730a3" stroke-width="1.6" stroke-dasharray="4 3"/>
    <line x1="56" y1="69" x2="56" y2="85" stroke="#96adff" stroke-width="2.2" stroke-linecap="round"/>
    <circle cx="30" cy="94" r="4.6" fill="#e7e6f7" stroke="#3730a3" stroke-width="1.8"/>
    <circle cx="82" cy="44" r="4.6" fill="#e7e6f7" stroke="#3730a3" stroke-width="1.8"/>
    <circle cx="56" cy="69" r="3.6" fill="#96adff" stroke="#3730a3" stroke-width="1.6"/>
    <circle cx="56" cy="85" r="4.2" fill="#3730a3" stroke="#e7e6f7" stroke-width="1.6"/>
  </g>
  <g transform="translate(148, 0)">
    <text x="2" y="28" fill="#3730a3" font-family="ui-monospace, 'Cascadia Code', monospace" font-size="10.8" font-weight="700" letter-spacing="1.2">BOOK II · TERRAIN &amp; RUIN</text>
    <text x="614" y="28" text-anchor="end" fill="#3730a3" font-family="ui-monospace, 'Cascadia Code', monospace" font-size="10.8" font-weight="700" letter-spacing="1.1">CH08</text>
    <text x="0" y="60" fill="#3730a3" font-family="system-ui, -apple-system, 'Segoe UI', Roboto, sans-serif" font-size="17.8" font-weight="800" letter-spacing="0.22">CURVATURE, LEVERAGE, AND THE TYRANNY OF AVERAGES</text>
    <line x1="2" y1="78" x2="612" y2="78" stroke="url(#bk2-ch08-rule)" stroke-width="1.8"/>
    <circle cx="518" cy="78" r="3.4" fill="#3730a3"/>
    <circle cx="534" cy="78" r="3.4" fill="#e7e6f7" stroke="#3730a3" stroke-width="1.8"/>
    <circle cx="550" cy="78" r="3.4" fill="#96adff" stroke="#3730a3" stroke-width="1.8"/>
    <circle cx="566" cy="78" r="3.4" fill="#e7e6f7" stroke="#3730a3" stroke-width="1.8"/>
    <circle cx="582" cy="78" r="3.4" fill="#3730a3"/>
    <circle cx="598" cy="78" r="3.4" fill="#96adff" stroke="#3730a3" stroke-width="1.8"/>
    <circle cx="614" cy="78" r="4.6" fill="#e7e6f7" stroke="#3730a3" stroke-width="2"/>
    <text x="2" y="105" fill="#3730a3" font-family="ui-monospace, 'Cascadia Code', monospace" font-size="10.6" font-weight="600" letter-spacing="0.65">JENSEN GAP · KINGMAN HYPERBOLA · ACCUMULATION · PAYOFF ASYMMETRY</text>
  </g>
  </svg>
</figure>

> Averages tell the truth only inside a flat world. The moment outcomes bend upward like a bowl, hinge at a debt floor, or pile up behind a fixed door, equal swings fail to cancel: quiet days never repay stormy nights, thin slack turns into vertical delay, and volatility taxes the exposed while rewarding anyone who keeps the upside and sheds the fall.

Walk across three ordinary workplaces where planners budgeted strictly for the average day. The first is an intensive care unit. Across a calm stretch of the year, admissions rise and fall symmetrically around a steady mean. Administrators trim spare staffed beds, reasoning that empty beds during quiet nights prove excess capacity. Then a seasonal respiratory wave arrives. Quiet nights save a modest amount of nurse paperwork; stormy nights force post-operative boarding in recovery halls, ambulance diversions to distant hospitals, exhausted double shifts, and delayed emergency interventions. On paper, the two-day arrival average stayed mild. In the corridor, the damage refused to cancel.

The second is a coastal container port. Consultants plot berth occupancy during ordinary weeks and note that adding extra vessel calls barely moves turnaround times. Eager to raise crane productivity, management trims standby gangs and tightens yard buffer lanes. Soon after, a minor fog bank bunches arriving ships while a single gantry fault slows unloading. Vessels drop anchor beyond the breakwater; yard stacks lock containers behind newer arrivals; truckers queue outside closed gates; export cold chains miss sailings. Average weekly throughput changes modestly, yet the queue stretches past the horizon.

The third is a leveraged financial balance sheet. Year after year, underlying asset holdings drift gently around calm positive returns. Management borrows aggressively to shrink equity funding and boost return on capital. Executives praise low average funding costs while holding a thin cushion beneath large fixed debt obligations. When a modest downturn erases only a fraction of the asset portfolio, equity capital absorbs the entire drop without mercy. Once equity hits zero, creditors, insurers, or public backstops catch the remainder.

All three scenes commit the same mathematical error: they substitute the **response at the average** for the **average of the response**. Chapter 07 fixed the geometry of sets, orders, bounds, and coupled matrices. This chapter bends those lines. Derivatives reveal local slope; second derivatives and supporting lines expose global curvature; integrals accumulate flows into draining stocks; Jensen's inequality prices the hidden tax of fluctuation; Kingman's queue hyperbola shows why pushing average load toward saturation triggers explosive delay; and limited-liability leverage exposes how payoff curvature separates those who harvest variance from those who bleed from it.

## 1. Local Slopes, Bending Curves, and Hidden Kinks

In calm weather, almost every dangerous curve looks reassuringly straight. Stand at the middle of an ordinary week inside our hospital ward and nudge arrival volume slightly higher. The resulting increase in average wait measures the **first derivative**, the slope of the tangent line touching the curve right at today's operating point. Local sensitivity answers a narrow question: *what changes under an arbitrarily small nudge right here?*

A flat slope marks a stationary point: a valley floor, a hilltop peak, or a momentary shelf. Even inside a smooth valley where a slight push pulls the state back toward rest, local slope alone cannot tell you how wide the valley is. Picture a marble resting in a shallow dimple carved near the edge of a steep cliff. Nudge it gently inside the dimple and it rolls back to the center; nudge it slightly harder and it clears the rim and plunges into ruin. Knowing the restoring slope at equilibrium tells you nothing about the distance to the cliff edge.

To see whether opposite swings cancel or accumulate into damage, you have to measure how fast the *slope itself* is changing. That rate of bending is the **second derivative**, or **curvature**:

- **Convex curves bend upward like a bowl.** Every step right makes the slope steeper than the step before. A mild increase hurts more than an equal-sized decrease helps.
- **Concave curves bend downward like a dome.** Every step right flattens the slope. Gains taper off into diminishing returns, while losses accelerate steeply on the downside.
- **Affine lines stay completely flat.** Equal steps up and down cancel identically, leaving zero bending everywhere.

Beware single points where bending flips sign. A curve shaped like a tilted wave can look comfortably convex in one neighborhood while arching downward across the full domain; judging curvature from one local snapshot confuses a fleeting bend with global geometry.

Still more important for real institutions are **sharp kinks** where no smooth second derivative exists at all. A flood levee, a capital reserve floor, a budget ceiling, or a debt contract operates flatly below a threshold and jumps onto a steep linear slope the instant the threshold breaks. Damage stays silent beneath the crest, then rises unit for unit above it. Even though the line is flat on both sides of the corner, the entire hinge bends upward as a **convex function**. Conversely, taking the smallest of several straight lines bends downward like a tent roof. That exact tent geometry explains why Book I's non-compensatory Leontief minimum across non-substitutable safeguards is **concave**: improving a strong axis never lifts the roof, while dragging down the weakest axis pulls the entire minimum straight downward.

Physical engineering reveals curvature in its sharpest material form: **stress concentration** and **brittle fracture**. Pull evenly on an intact glass sheet or steel plate and the bulk cross-section shares the load smoothly. Introduce a tiny sharp notch or microscopic surface crack, and the stress field can no longer flow straight; lines of force bend violently around the crack tip, concentrating extreme local tension far above the average applied stress. In his foundational study of rupture and flow in solids, A. A. Griffith (1921) showed that brittle crack growth turns into an energy balance between released elastic strain energy and the surface energy required to carve open fresh crack faces. Beyond a critical crack size, the curve flips from contained rest to unstoppable propagation: a modest average bulk tension snaps a structure instantaneously. Waloddi Weibull (1939) later captured the statistical twin of that crack geometry in the strength of materials: a brittle chain fails at its weakest flaw, never at its average link. Aircraft fuselage inspectors and pressure-vessel engineers therefore refuse to judge safety by mean wall thickness across a broad panel; they hunt sharp notches, weld seams, and corrosion pits where curvature concentrates stress locally. Notice also the contrast between ductile yielding and brittle fracture. A ductile metal warns observers by stretching visibly before breaking, spreading strain across a wider zone so inspection can intervene in time. A brittle solid hides almost all strain behind a stiff linear surface until a microscopic flaw passes the critical energy threshold (Griffith 1921), snapping without warning. Organizational systems stripped of slack behave far more like brittle glass than ductile copper: dashboards stay green right up to the fracture line. Just as a smooth average stress hides a razor-sharp crack tip, a gentle average demand hides the kinked corner waiting inside an overloaded system.

## 2. Integral Accumulation, Lag Stocks, and Depletion Clocks

Slopes measure how fast something is moving at one instant. Survival depends on how much has *accumulated* across time. Reversing differentiation into **integration** adds tiny instantaneous rates across a duration to recover total net change, a balance already visible in classical remainder-bounded series of the Kerala school (Plofker 2009) and rigorously anchored in modern measure theory (Kolmogorov 1933).

Think of every physical buffer (an intensive care ward, a port container yard, a municipal water reservoir, or a bank's liquid reserve) as a **stock governed by coupled flows**. When inflow runs faster than outflow, the accumulated stock swells; when outflow runs faster than inflow, the stock drains. That seemingly simple bathtub identity breaks a ubiquitous planning fallacy: matching *average* inflow to *average* outflow never guarantees safety when timing lags exist.

Follow a storm wave entering our port yard or our hospital ward. Arrivals surge above service capacity for a stretch, then drop cleanly back down to normal. A manager inspecting only the instantaneous arrival rate announces that the crisis has passed. Yet the **backlog stock** equals the *integral* of excess arrivals accumulated while the surge lasted. Until outflow stays strictly *above* normal inflow long enough to erase that entire integrated area, the queue stays packed, beds stay blocked, and cranes remain buried beneath delayed containers. Even worse, if high backlog lowers effective service speed (nurses tiring out, yard cranes shuffling stacks twice to reach buried boxes, or stressed equipment skipping preventive repair), outflow drops precisely when the integral demands surplus capacity.

Write the exact stock check around a survival buffer holding initial reserve $R\_0$ against a nonnegative net drawdown rate $D(s)$ over recovery duration $T\_{\mathrm{rec}}$: remaining reserve stays above zero throughout recovery only when the accumulated integral of drawdown stays strictly smaller than the opening stock, $\int\_0^{T\_{\mathrm{rec}}} D(s)\\,ds < R\_0$. That integral inequality sharpens the operational race between **time to survive** and **time to recover** (Simchi-Levi, Schmidt & Wei 2014; Simchi-Levi 2015). If a recovery program arrives after the integrated drain already emptied the reserve, the plan rescues a corpse.

Yet stock-flow arithmetic by itself can still flatter an institution that hides leaks outside its balance sheet. János Kornai's (1986) **soft budget constraint** warns how firms or public agencies keep operating past physical or fiscal exhaustion when bailouts, deferred maintenance, or unpriced external spillovers refill the ledger silently. Conversely, stockpiling unlimited buffers hits real opportunity-cost ceilings and wastes resources needed elsewhere (Scarf 1960). Honest accumulation accounts for every drain (inside the wall, delayed in maintenance, or spilled downstream) without pretending a quiet outflow rate today erases yesterday's backlog. Deferred maintenance deserves special scrutiny because it disguises depletion as savings. Skipping valve replacements, dredging cycles, nurse training, or transformer inspections cuts *current* cash outflow immediately while secretly adding an unrecorded liability to the physical wear stock. Across tranquil seasons, managers who skip upkeep collect praise for lean budgets; the integrated bill arrives all at once when the depleted asset finally ruptures under ordinary stress (Kornai 1986).

The same integral idea transforms how we read uncertainty. Classical **Riemann integration** slices the horizontal time axis into thin strips. Henri Lebesgue's deeper shift slices the vertical *outcome* axis by magnitude, grouping all possible scenarios sharing the same severity level and weighting each slice by its probability (Kolmogorov 1933). For any nonnegative loss, that vertical slice view yields the **tail-integral identity**: expected loss equals the total area underneath the survival curve $\mathbb{P}(X > t)$.

That area explains immediately why thin-tailed averages behave politely while heavy-tailed losses blow up. If the probability of extreme shocks decays swiftly, like a bell curve or exponential tail, the far tail carries negligible area and sample averages settle nicely. If the survival curve decays slowly like a power law, the area beyond distant thresholds can refuse to close altogether (Mandelbrot 1963; Embrechts, Klüppelberg & Mikosch 1997). That exact area also separates a **quantile curtain** such as Value-at-Risk from **Expected Shortfall**: a quantile stops at the threshold where trouble begins, whereas a coherent shortfall measure integrates the entire accumulated severity beyond that curtain (Artzner et al. 1999; Acerbi & Tasche 2002). A hospital, reinsurer, or watershed cannot pay a curtain; it must pay the accumulated area past it.

## 3. Jensen's Inequality and the Hidden Tax of Volatility

Now combine uncertainty with curvature. In 1906, Danish mathematician Johan Jensen (1906) proved an inequality so brief that it fits on a postcard and so sweeping that it governs almost every operational failure under uncertainty. Take any globally **convex** cost function (smooth like a steep congestion curve or kinked like a levee overflow hinge) and feed it a fluctuating load whose average is finite. Then the **average cost always equals or exceeds the cost evaluated at the average load**:

$$\mathbb{E}\bigl[f(X)\bigr] \ge f\bigl(\mathbb{E}[X]\bigr).$$

Flip the bowl upside down into a **concave** curve (like diminishing returns to a single input, or the weakest-link minimum across non-substitutable safeguards), and the inequality reverses cleanly: the average outcome falls at or *below* the outcome evaluated at the average inputs. Only on a completely straight affine line does the average of the outputs match the output of the average.

The vertical distance separating those two quantities is the **Jensen gap**, $\Delta\_J(f, X) = \mathbb{E}[f(X)] - f(\mathbb{E}[X])$. Geometrically, picture a straight chord bridging two possible loads on a convex bowl. Because the bowl sags beneath its chord, any probability-weighted average lands on the chord *above* the curve evaluated at the mean load. And Jensen's proof needs no differentiability at all: at any interior point, a convex curve rests on top of a flat **supporting line**, even at a razor-sharp hinge corner where a fan of supporting slopes fits beneath the V-shape. Taking expectations across that linear floor wipes out the mean-centered deviation and leaves the convex cost strictly higher than its mean-load value.

When a cost curve bends smoothly with strictly positive minimum curvature across its whole domain, a classic second-order Taylor bound pins down the size of this hidden tax: the Jensen gap grows at least as large as **half the curvature floor multiplied by the variance of the fluctuations**. Volatility is never neutral on curved terrain. Double the swing amplitude of demand and you quadruple the variance tax demanded by a convex cost curve. Keep variance steady while bending the cost curve steeper (by trimming spare beds, shrinking warehouse lanes, or piling on leverage), and the convexity bill climbs right alongside it.

The mirror-image warning strikes **plug-in estimation of minima**. Suppose an audit team estimates three independent safeguard margins from noisy samples and reports the smallest estimated value. Because the multivariate minimum is concave, its expected value sits systematically *below* the minimum of the true means (Jensen 1906). Fluctuation drags weakest links downward in expectation even when every individual gauge is completely unbiased.

Still, smooth second-order approximations carry three sharp traps that punish blind formula-plugging:

1. **Non-global curvature:** A curve shaped like a tilted wave can look bowl-shaped right at the mean yet plunge downward elsewhere. Judging the sign of the Jensen gap from local second derivative at one point alone can flip the sign completely wrong.
2. **Flat centers and dominant skewness:** At the bottom of a wide flat-bottomed trough where local curvature vanishes, higher-order terms still push the gap strictly positive whenever fluctuations visit the steep walls. And when shocks skew sharply upward (rare towering surges balanced by many calm days), the cubic skewness term can overwhelm the quadratic variance term and turn symmetric guesswork dangerously optimistic.
3. **Diverging tails:** When a random load carries a finite average yet infinite variance, or worse, a convex loss power steeper than the tail decay allows, the naive quadratic estimate stays quiet or undefined while the true Jensen gap shoots to $+\infty$.

Read our opening hospital ward through Jensen's lens. Even when average daily admissions sit safely inside design limits, daily swings above and below that average generate an asymmetric tax: quiet days cannot bank unused trauma minutes for stormy nights, while peak days force ambulance diversions and cascading boarding. A budget sized strictly to the *average* load underfunds expected harm automatically by the Jensen gap. Planners often try to soften that gap by pooling regional wards or shared reserve fleets together. Pooling reduces per-unit variance genuinely when local shocks occur independently across separated neighborhoods. When a single winter pathogen, heat dome, or regional blackout strikes every facility simultaneously, correlation drives pooled variance back upward, leaving Jensen's volatility tax almost intact across the entire network.

## 4. Kingman's Heavy-Traffic Hyperbola: Why Utilization Near One Breaks

Nowhere in organizational life does the tyranny of averages strike harder than in **queues**. Every service system (an ICU ward, a shipping berth, an air-traffic runway, a judicial docket, or a regulatory review desk) links arrival flow, service capacity, and waiting backlog.

Begin with the cleanest conservation law in operations research: John Little's (1961) theorem. Across any stable system where arriving items eventually depart, the long-run average number of items inside the system equals the average arrival rate multiplied by the average time each item spends there ($L = \lambda W$). Little's Law demands no exponential assumptions and no independence between arrivals; it acts like a double-entry bookkeeping identity. Yet bookkeeping never predicts how tall the queue will grow when capacity tightens. For that, you need curvature.

Consider a single-line service system serving random arrivals whose inter-arrival gaps and service durations fluctuate independently around stable means with finite variances. Define **queue utilization** $\rho\_q = \lambda / \mu \in [0, 1)$ as the ratio of average arrival rate to average service capacity, leaving **residual slack** $s = 1 - \rho\_q$. In 1961 and 1962, British mathematician John Kingman (1961, 1962) derived the landmark heavy-traffic approximation and exact upper bound for general $GI/G/1$ queues. Mean waiting time in queue grows as the product of three clean factors:

1. **Utilization factor $\rho\_q / (1 - \rho\_q)$:** A pure convex hyperbola anchored at zero when empty and shooting straight upward toward a vertical wall as utilization approaches saturation.
2. **Variability factor $(c\_a^2 + c\_s^2)/2$:** Half the sum of squared coefficients of variation for inter-arrival gaps ($c\_a^2$) and service durations ($c\_s^2$). Notice the crucial multiplier: if *both* arrivals and service ran with clockwork perfection ($c\_a^2 = c\_s^2 = 0$), a deterministic queue would carry zero waiting line right up to full load. Variability creates the queue; utilization amplifies it.
3. **Service-time scale $\tau\_s$:** The mean duration required to serve one unit, setting the native clock unit of waiting.

![Kingman heavy-traffic hyperbola](figures/fig-38-kingman-hyperbola.svg)

*Figure 1: Dimensionless Kingman congestion factor $\rho\_q / (1 - \rho\_q)$ plotted against traffic utilization $\rho\_q$ (shown on the horizontal axis as $\rho$ inside the graphic). Below moderate load, the curve slopes gently and stays near the deterministic zero-wait baseline. Past the midpoint, remaining slack $s = 1 - \rho\_q$ contracts rapidly and both delay and marginal sensitivity explode toward the vertical asymptote at full saturation.*

Study the geometry of Figure 1 like a structural engineer examining a load-bearing arch. Notice how deceptive the calm left-hand valley looks. As utilization crawls gradually across the moderate-slack zone, adding extra traffic nudges the curve only modestly higher, explaining why efficiency consultants routinely point at historical data and declare spare capacity "waste." Turn the corner into the congestion wall, and the hyperbola flips upright.

Differentiating the congestion factor exposes *why* tight systems surprise everyone managing them. Its **marginal slope** climbs as the inverse square of remaining slack, $(1 - \rho\_q)^{-2}$, while its **second-derivative curvature** explodes as twice the inverse cube of remaining slack, $2(1 - \rho\_q)^{-3}$. Squeeze remaining slack in half near the wall and you roughly double the waiting time, quadruple the sensitivity to each tiny arrival bump, and multiply the upward curvature eightfold. Worse still, the proportional elasticity of waiting time to load equals the reciprocal of remaining slack: the tighter you run the system, the more violently a tiny percentage creep in arrivals inflates the line.

That single hyperbola illuminates both our ICU ward and our container port, echoing empirical service-system findings on severe nonlinearity and staffing-induced volatility in congested call centers (Brown et al. 2005). Follow the spiral inside an intensive care unit step by step. Admissions arrive in correlated bursts: multi-vehicle crashes, stroke clusters, and seasonal respiratory surges drive arrival variability $c\_a^2$ high. Meanwhile, complex multi-organ recoveries and scarce step-down beds stretch discharge delays, raising service-duration variability $c\_s^2$. As remaining bed slack thins, incoming patients board inside emergency rooms and post-anesthesia recovery halls. Clinicians split focus across scattered locations, handoff errors climb, and tired nurses turn rooms over more slowly, inflating both average length of stay $\tau\_s$ and variability $c\_s^2$. Diverting ambulances shifts the overflow directly onto neighboring emergency departments, eating their remaining slack and spreading the congestion wave across the entire metropolitan health system.

Follow the twin spiral at a congested container port. Storm cells or canal delays bunch arriving vessels outside the fairway ($c\_a^2$), while mixed freight manifests, customs holds, and gantry faults widen turnaround variance ($c\_s^2$). Once berth occupancy creeps toward the asymptote, anchored ships wait offshore burning fuel and missing downstream rail departures. Worse, yard stacks fill past smooth operating density: cranes must lift and relocate burying boxes repeatedly just to retrieve one buried export container. Each unproductive extra move lengthens effective service time $\tau\_s$ and pushes variability $c\_s^2$ higher, while truckers idling outside jammed gates spill diesel exhaust and queue delays onto municipal streets. Notice the structural parallel: in both the hospital and the port, crowding bends service speed downward at the exact instant utilization spikes upward, pulling the vertical wall inward toward lower apparent load than any stationary textbook chart predicts.

And remember the strict domain boundary beneath Kingman's derivation: finite variances. If heavy-tailed disruptions occasionally drop an enormous service outage or extreme cluster onto the queue, second moments diverge and waiting times burst upward well before steady-state utilization looks threatening. Nor does adding an executive dashboard cure the asymptote. No software optimization can abolish the pole at $\rho\_q = 1$; only physical slack, variance damping, admission buffering, or decoupled parallel routes keep a living service system on the survivable side of the wall.

## 5. Leverage, Limited Liability, and Hidden Payoff Asymmetry

Queueing curvature strikes systems through physics. Financial and institutional **leverage** manufactures curvature by contract.

Compare two organizations holding identical productive assets (a shipping fleet, a power utility, or a portfolio of mortgages) funded in two different ways. The first finances everything with equity capital; every dip in asset value shrinks owner wealth one-for-one on a flat line. The second finances most of the purchase with fixed debt obligations, leaving a thin wedge of equity sitting above the debt threshold.

Algebraically, thin equity transforms a flat line into a **sharp convex kink**. Above the debt obligation, every unit gain in asset value flows straight to equity holders, magnified proportionally by the **leverage ratio** (total assets divided by equity). Beneath the debt obligation, equity drops to zero and *stops falling* because corporate **limited liability** shields owners from negative net worth. In their landmark option-pricing framework, Fischer Black and Myron Scholes (1973) recognized that levered corporate equity is mathematically indistinguishable from a **call option** written on the firm's underlying assets with strike price equal to the face value of debt.

Now apply Jensen's inequality straight to that option kink. Because a call option is globally convex, **raising asset volatility strictly increases the expected value of levered equity** even when average asset returns never improve by a cent! Michael Jensen and William Meckling (1976) identified the resulting agency clash as **risk shifting**: once debt sits on the balance sheet, equity holders gain by swapping steady, safe projects for volatile gambles, harvesting the upward convex branch while capping their personal downside at zero.

Who pays for the downward branch? Creditors, depositors, pension beneficiaries, injured workers, insured homeowners, taxpayers, and surrounding communities. Their contractual position is the exact upside-down mirror: a **concave payoff** that earns a capped fixed coupon during calm years and absorbs the full unbounded shortfall whenever asset value plunges past the debt floor.

Nassim Nicholas Taleb (2018) framed this structural split as **hidden asymmetry**, the absence of **skin in the game**. Whenever an institution lets decision-makers hold a convex claim (bonuses, fees, equity upside, reputational acclaim during booms) while offloading the concave tail onto unconsenting third parties (bailouts, unfunded cleanups, deferred pensions, community health damage), volatility ceases to be a shared enemy. It turns into a covert wealth transfer. Decision-makers who capture convex upside rationally *underfund* vital margins, strip spare capacity to tighten apparent utilization, and celebrate calm streaks as proof of brilliance, knowing that a severe rupture lands on someone else's balance sheet.

Restoring curvature symmetry requires institutional design rather than moral lecturing. Unlevered equity cushions, mutualized joint-liability partnerships, escrowed deferred payouts tied to tail horizons, and strict prohibitions against shielding control-holders from foreseeable downside all flatten the artificial hinge separating private gain from public ruin. Whenever an institution strips away those symmetrical restraints, it does not merely tolerate excessive leverage; it actively subsidizes fragility by letting insiders monetize variance while outsiders underwrite the tail.

Leverage also couples separate balance sheets into a shared **convex contagion loop**. When an unlevered holder encounters a downturn, it can wait calmly for asset income to recover. When a heavily levered holder drops toward its debt floor, margin clauses force immediate liquidation into a thin market. Forced selling depresses asset prices for every other institution holding comparable collateral, pushing neighboring balance sheets down toward their own liquidation kinks. What began as isolated option-like curvature on one firm's ledger converts into synchronized price collapse across the whole financial terrain (Black & Scholes 1973; Taleb 2018), proving why private balance-sheet leverage always carries a public systemic externality.

Multiplicative compounding adds a second, relentless curvature trap even without legal asymmetry. Suppose a levered position rides alternating equal-sized percentage swings up and down. On an unlevered portfolio, equal opposite fractional swings multiply to $(1 + r)(1 - r) = 1 - r^2$, strictly below unity, previewing the non-ergodic variance drain examined closely in Chapter 11 (Peters 2019). Scale both swings by leverage $\ell$: the round-trip factor plunges to $1 - \ell^2 r^2$. Volatility drag does *not* grow linearly with leverage; it explodes **quadratically** with the square of leverage, while shrinking the ruin threshold inward as the reciprocal of leverage.

Set that contractual brittleness beside **living normativity**. Philosopher and physician Georges Canguilhem (1943/1966) argued that biological health is never a razor-thin optimal number nailed to a wall; it is the *margin of tolerance* allowing a living organism to invent new norms when its environment turns hostile. What a lean spreadsheet labels "idle equity," "empty ICU beds," or "unused port berths" is the physiological slack keeping curvature shallow, preserving time to recover, and absorbing Jensen's volatility tax without pushing the system onto a vertical asymptote or an absorbing ruin boundary.

## 6. Domain Boundaries: When Smooth Curvature Gives Way to Extremes

Clear mathematics names its own horizon. Every curvature tool in this chapter breaks cleanly outside five operational boundaries:

1. **Infinite variance and heavy tails:** Both Kingman's heavy-traffic formula and the quadratic Jensen approximation assume finite second moments. When extreme shocks follow power laws lacking finite variance or mean, smooth Taylor terms stay falsely calm while real exposure diverges (Mandelbrot 1963; Embrechts, Klüppelberg & Mikosch 1997).
2. **Endogenous crowding feedback:** Classic queueing formulas hold service-time distributions fixed while load varies. Whenever crowding fatigues staff, clogs yards, or delays maintenance, rising utilization degrades capacity simultaneously, pulling the vertical pole inward ahead of theoretical predictions.
3. **Coupled multi-node cascades:** A network of queues sharing power, funding, or beds can lock into gridlock across corridors even while each isolated node appears safely below saturation (extending Chapter 07's Leontief matrix into dynamic congestion).
4. **Threshold gaming and reactive actors:** Placing a hard contractual kink, regulatory bonus, or utilization target into a human institution invites actors to camp right beside the kink or shove unmeasured spillover past the reporting cap (Goodhart 1975; Strathern 1997; Kornai 1986).
5. **Irreversible absorbing barriers:** Jensen's expectation averages across parallel hypothetical realizations. If a single levered drawdown hits zero equity, or a single brittle crack snaps a vessel, or a single blocked ward loses patients before surge beds open, the organization leaves the game permanently and never visits the calm days waiting inside the average.

Honoring Book I's structural discipline, curvature measures inform operational design of physical buffers, unlevered loss-bearing symmetry, and bounded utilization margins; they never collapse epistemic honesty, vital survival slack, and accountable governance into one weighted score. In retrospective review, the co-diagnostic pair $\mathcal{D}\_{\mathrm{diag}} = (M\_{\mathrm{Leontief}}, \Theta\_{\mathrm{basin}})$ records whether curvature overload crushed vital slack or dumped congestion onto an external perimeter; it never replaces live physical brakes with a mean-value target.

## Formal Note

This section records the symbolic derivations, exact inequalities, and symbol disambiguations supporting the chapter, aligned with [Appendix A](appendix-a-mathematics.md) (§A.2 and §A.8) and [Appendix E](appendix-e-lexicon.md) (§E.5). Every statement is symbolic; no parameter receives an invented numeric instantiation.

**Symbol disambiguation:** Consistent with [Appendix E](appendix-e-lexicon.md) (§E.5), queue traffic utilization is written $\rho\_q := \lambda / \mu \in [0, 1)$, kept strictly distinct from data-defect selection correlation $\rho\_{R,Y}$, intra-cluster correlation $\rho\_I$, and spectral radius $\rho\_{\mathrm{spec}}(A)$ (Chapter 07). Queue waiting time is $W\_q$, distinct from limited-liability equity $W\_{\mathrm{eq}}$, wealth $W\_t$, horizon $W$, and caregiver allostatic wear $W\_{\mathrm{allostatic}, t}$. Arrival rate $\lambda$ is distinct from matrix eigenvalues $\lambda\_i$. Face-value debt is $D$, distinct from net drawdown rate $D(s)$ in the reserve integral. Strong-convexity curvature floor $m > 0$ is distinct from recording map $m$ (Chapter 07). In the fracture criterion, Young's modulus is $E\_{\mathrm{mod}}$, distinct from expectation operator $\mathbb{E}$ and *e*-values. All inline underscores are escaped.

### 1. Jensen's Inequality and the Strong-Convexity Lower Bound

Let $I \subseteq \mathbb{R}$ be an interval, let $f : I \to \mathbb{R}$ be convex, and let $X$ take values in $I$ with finite expectation $\bar{x} := \mathbb{E}[X]$. At any interior point $\bar{x} \in \mathrm{int}(I)$, the subdifferential $\partial f(\bar{x}) = [f'\_-(\bar{x}), f'\_+(\bar{x})]$ is nonempty; choosing any $g \in \partial f(\bar{x})$ gives $f(x) \ge f(\bar{x}) + g(x - \bar{x})$ for all $x \in I$. Taking expectations eliminates $g\\,\mathbb{E}[X - \bar{x}] = 0$, proving Jensen's (1906) inequality:

$$\Delta\_J(f, X) := \mathbb{E}[f(X)] - f(\mathbb{E}[X]) \ge 0.$$

(For degenerate $X = \bar{x}$ almost surely, equality holds trivially.) Now suppose further that $f \in C^2(I)$ is strongly convex with uniform lower curvature bound $f''(x) \ge m > 0$ across $I$, and that $\mathrm{Var}(X) = \mathbb{E}[(X - \bar{x})^2] < \infty$. By Taylor's theorem with Lagrange remainder, for every $x \in I$ there exists $\xi\_x$ between $\bar{x}$ and $x$ (hence $\xi\_x \in I$) such that:

$$f(x) = f(\bar{x}) + f'(\bar{x})(x - \bar{x}) + \frac{1}{2} f''(\xi\_x)(x - \bar{x})^2 \ge f(\bar{x}) + f'(\bar{x})(x - \bar{x}) + \frac{1}{2} m (x - \bar{x})^2.$$

Taking expectations yields the exact global lower bound:

$$\mathbb{E}[f(X)] - f(\mathbb{E}[X]) \ge \frac{1}{2} m\\,\mathrm{Var}(X).$$

Symmetrically, if $f''(x) \le M$ everywhere on $I$, then $\Delta\_J(f, X) \le \frac{1}{2} M\\,\mathrm{Var}(X)$, with equality whenever $f$ is purely quadratic (for instance, $f(x) = x^2$ gives $\Delta\_J = \mathrm{Var}(X)$ identically whenever $\mathrm{Var}(X) < \infty$). For a piecewise-linear convex hinge $h\_c(x) := (x - c)\_+ = \max(0, x - c)$ (subdifferential $\partial h\_c(c) = [0, 1]$), $\Delta\_J(h\_c, X) > 0$ holds whenever $X$ assigns strictly positive probability to both $(-\infty, c)$ and $(c, \infty)$, and equals zero if $X$ stays entirely on one branch. For the concave multivariate minimum over integrable coordinates $\hat{\theta}\_1, \dots, \hat{\theta}\_k$, $\min\_j \hat{\theta}\_j \le \hat{\theta}\_r$ for every $r$ implies $\mathbb{E}[\min\_j \hat{\theta}\_j] \le \min\_r \mathbb{E}[\hat{\theta}\_r]$.

### 2. Skewness Threshold and Non-Global Curvature Counterexample

Assuming $f \in C^3$ near $\bar{x}$ with $f''(\bar{x}) \ne 0$, $f'''(\bar{x}) \ne 0$, positive standard deviation $\sigma > 0$, and $\mathbb{E}[|X|^3] < \infty$, write skewness $\gamma\_1 := \mathbb{E}[(X - \bar{x})^3]/\sigma^3$. The formal cubic Taylor term $\frac{1}{6}f'''(\bar{x})\gamma\_1\sigma^3$ strictly exceeds the quadratic term $\frac{1}{2}f''(\bar{x})\sigma^2$ in magnitude whenever:

$$|\gamma\_1|\\,\sigma > \frac{3\\,|f''(\bar{x})|}{|f'''(\bar{x})|}.$$

(This compares leading formal terms; actual approximation failure also requires controlling higher-order remainders.)

To verify that *local* convexity never fixes the sign of $\Delta\_J$, consider $f(x) = -x^3$ (so $f''(x) = -6x$, positive on $x < 0$ and negative on $x > 0$) evaluated on the two-point random variable $X = -2$ with probability $\frac{5}{6}$ and $X = 4$ with probability $\frac{1}{6}$:

$$\mathbb{E}[X] = \frac{5}{6}(-2) + \frac{1}{6}(4) = -1, \qquad f''(-1) = 6 > 0, \qquad f(\mathbb{E}[X]) = -(-1)^3 = 1,$$

$$\mathbb{E}[f(X)] = \frac{5}{6}\bigl(-(-2)^3\bigr) + \frac{1}{6}\bigl(-(4)^3\bigr) = \frac{40 - 64}{6} = -4, \qquad \Delta\_J(f, X) = -4 - 1 = -5 < 0.$$

### 3. Kingman's Heavy-Traffic Approximation, Derivatives, and Slack Scaling

Consider a stationary $GI/G/1$ queue with arrival rate $\lambda > 0$, mean service time $\tau\_s = 1/\mu > 0$, traffic utilization $\rho\_q := \lambda / \mu = \lambda \tau\_s \in [0, 1)$, inter-arrival squared coefficient of variation $c\_a^2 := \sigma\_a^2 / \tau\_a^2 < \infty$ (where $\tau\_a = 1/\lambda$), and service squared coefficient of variation $c\_s^2 := \sigma\_s^2 / \tau\_s^2 < \infty$. Writing $\phi(\rho\_q) := \rho\_q / (1 - \rho\_q)$ and $C\_v := \frac{1}{2}(c\_a^2 + c\_s^2) \tau\_s$, Kingman's (1961, 1962) heavy-traffic approximation (and exact $M/M/1$ identity at $c\_a^2 = c\_s^2 = 1$) reads:

$$\mathbb{E}[W\_q] \approx \left(\frac{\rho\_q}{1 - \rho\_q}\right)\left(\frac{c\_a^2 + c\_s^2}{2}\right)\tau\_s = C\_v\\,\phi(\rho\_q).$$

Note that Kingman (1962) also proved the general (non-strict) $GI/G/1$ upper bound $\mathbb{E}[W\_q] \le \frac{\lambda(\sigma\_a^2 + \sigma\_s^2)}{2(1 - \rho\_q)}$, which shares the exact $(1 - \rho\_q)^{-1}$ pole and differs from the approximation above by the factor $\rho\_q^2$ multiplying $\sigma\_a^2$ (converging asymptotically as $\rho\_q \to 1^-$). By Little's (1961) Law, mean queue length satisfies $L\_q = \lambda\\,\mathbb{E}[W\_q]$.

Differentiating $\phi(\rho\_q) = (1 - \rho\_q)^{-1} - 1$ on $[0, 1)$ gives:

$$\phi'(\rho\_q) = \frac{1}{(1 - \rho\_q)^2}, \qquad \phi''(\rho\_q) = \frac{2}{(1 - \rho\_q)^3},$$

and therefore:

$$\frac{\partial \mathbb{E}[W\_q]}{\partial \rho\_q} \approx \frac{C\_v}{(1 - \rho\_q)^2}, \qquad \frac{\partial^2 \mathbb{E}[W\_q]}{\partial \rho\_q^2} \approx \frac{2 C\_v}{(1 - \rho\_q)^3}.$$

In terms of residual slack $s := 1 - \rho\_q \in (0, 1)$, compressing slack by any factor $\kappa > 1$ ($s \mapsto s/\kappa$) scales $\phi$ by:

$$\frac{\phi(1 - s/\kappa)}{\phi(1 - s)} = \frac{\kappa/s - 1}{1/s - 1} = \frac{\kappa - s}{1 - s} \xrightarrow{s \to 0^+} \kappa,$$

scales the marginal slope $\phi' = s^{-2}$ *identically* by $\kappa^2$, and scales curvature $\phi'' = 2s^{-3}$ *identically* by $\kappa^3$. On $\rho\_q \in (0, 1)$, the utilization elasticity simplifies identically to:

$$\frac{\rho\_q}{\phi(\rho\_q)}\\,\phi'(\rho\_q) = (1 - \rho\_q)\cdot\frac{1}{(1 - \rho\_q)^2} = \frac{1}{1 - \rho\_q} = 1 + \phi(\rho\_q),$$

exceeding $2$ for all $\rho\_q > \tfrac{1}{2}$ and diverging as $\rho\_q \to 1^-$.

### 4. Levered Equity Curvature, Vega, and Quadratic Variance Drag

Let terminal asset value be $V\_T \ge 0$ funded by face-value debt $D > 0$ and initial equity $E\_0 = V\_0 - D > 0$, with gross leverage $\ell := V\_0 / E\_0 = (1 - D/V\_0)^{-1} > 1$ and asset return $r\_V := (V\_T - V\_0)/V\_0$. Limited-liability equity (Black & Scholes 1973; Jensen & Meckling 1976) is the convex hinge:

$$W\_{\mathrm{eq}}(V\_T) = \max(0,\\; V\_T - D) = E\_0\\,\max(0,\\; 1 + \ell\\, r\_V).$$

Normalized equity return $e\_T := W\_{\mathrm{eq}}(V\_T)/E\_0$ has slope $\partial e\_T / \partial r\_V = \ell$ on $r\_V > -1/\ell$, slope $0$ on $r\_V < -1/\ell$, and subdifferential $[0, \ell]$ at the ruin kink $r\_V = -1/\ell$; the wipeout cushion $|{-1/\ell}| = 1 - D/V\_0$ shrinks linearly to zero as debt approaches asset value.

Now model $V\_T = \mu\_V + \sigma Z$ ($\sigma > 0$), where $Z$ has zero mean, finite variance, and continuous strictly positive density $p\_Z$ on $\mathbb{R}$ symmetric about zero (so $\mathbb{E}[Z] = 0$, and $\int\_a^\infty z\\,p\_Z(z)\\,dz = \int\_{|a|}^\infty z\\,p\_Z(z)\\,dz > 0$ for every finite threshold $a \in \mathbb{R}$). Differentiating under the expectation (justified by dominated convergence with dominating integrable bound $|Z|$) gives the exact variance sensitivity of equity:

$$\frac{\partial}{\partial \sigma}\mathbb{E}\bigl[W\_{\mathrm{eq}}(\mu\_V + \sigma Z)\bigr] = \mathbb{E}\bigl[Z\\,\mathbf{1}\lbrace \mu\_V + \sigma Z > D \rbrace\bigr] = \int\_{(D - \mu\_V)/\sigma}^\infty z\\,p\_Z(z)\\,dz > 0.$$

Because limited-liability payoff identity $V\_T = W\_{\mathrm{eq}}(V\_T) + \bigl(D - \max(0, D - V\_T)\bigr)$ keeps $\mathbb{E}[V\_T] = \mu\_V$ independent of $\sigma$, the creditor/public shortfall claim $S\_{\mathrm{debt}}(\sigma) := -\mathbb{E}[\max(0, D - V\_T)]$ satisfies:

$$\frac{\partial S\_{\mathrm{debt}}}{\partial \sigma} = -\frac{\partial}{\partial \sigma}\mathbb{E}\bigl[W\_{\mathrm{eq}}(\mu\_V + \sigma Z)\bigr] < 0.$$

Higher volatility strictly transfers expected value from the concave debt/public side onto convex equity (Jensen & Meckling 1976; Taleb 2018). For alternating multiplicative shocks of relative size $\pm r$ ($0 < \ell r < 1$), unlevered wealth multiplies by $(1 + r)(1 - r) = 1 - r^2$ while levered equity multiplies by $(1 + \ell r)(1 - \ell r) = 1 - \ell^2 r^2$: round-trip variance drag grows quadratically in leverage $\ell$.

### 5. Stock–Flow Accumulation, Tail Integrals, and Fracture Scaling

Given initial reserve $R\_0 > 0$, inflow rate $I(s)$, and outflow rate $O(s)$ integrable on compact windows, stock balance evolves as:

$$R\_{\mathrm{res}}(t) = R\_0 + \int\_0^t \bigl(I(s) - O(s)\bigr)\\,ds.$$

Defining net drawdown $D(s) := (O(s) - I(s))\_+$, avoiding depletion across recovery horizon $T\_{\mathrm{rec}} > 0$ requires $\int\_0^{T\_{\mathrm{rec}}} D(s)\\,ds < R\_0$. For nonnegative random loss $X \ge 0$, Tonelli's theorem gives the tail-integral identity $\mathbb{E}[X] = \int\_0^\infty \mathbb{P}(X > t)\\,dt$. For power-law decay $t^{-\alpha}$ ($a > 0, \alpha \ne 1$):

$$\int\_a^b t^{-\alpha}\\,dt = \frac{b^{1-\alpha} - a^{1-\alpha}}{1 - \alpha},$$

which converges to $a^{1-\alpha}/(\alpha - 1)$ as $b \to \infty$ if and only if $\alpha > 1$ (diverging for $\alpha \le 1$, including the logarithmic case $\alpha = 1$).

Finally, in brittle continuum fracture (Griffith 1921), balancing released elastic energy against surface-creation energy for a through-crack of half-length $c > 0$ yields critical fracture stress scaling $\sigma\_f = \kappa\_f \sqrt{E\_{\mathrm{mod}}\gamma\_s / c}$ (with Young's modulus $E\_{\mathrm{mod}}$, surface energy $\gamma\_s$, and dimensionless geometry constant $\kappa\_f > 0$). Differentiating gives:

$$\frac{\partial \sigma\_f}{\partial c} = -\frac{\kappa\_f}{2}\sqrt{E\_{\mathrm{mod}}\gamma\_s}\\,c^{-3/2} = -\frac{\sigma\_f}{2c} < 0,$$

showing unbounded sensitivity to flaw geometry within continuum elasticity (breaking down at atomic lattice spacing where continuum assumptions cease to apply).

## Bridge

Derivatives, Jensen's curvature gap, Kingman's heavy-traffic hyperbola, accumulated drawdown stocks, and the convex asymmetry of leverage all expose why planning at the average fails whenever curves bend or slack thins. Yet both the quadratic Jensen estimate and Kingman's queue formula still quietly leaned on one comforting pillar: finite variance. Remove that pillar, stepping into worlds where a single shock swamps every prior period combined and sample averages refuse to settle, and curvature turns catastrophic. [Heavy Tails, Extremistan, and the Failure of Thin Models](09-heavy-tails-extremistan-and-the-failure-of-thin-models.md) crosses from smooth bending into power-law extremes, domain-of-attraction limits, and why quantile curtains hide ruin.
