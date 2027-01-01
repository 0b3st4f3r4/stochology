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

Walk across three ordinary workplaces where planners budgeted strictly for the average day. The first is an intensive care unit. Across calm months, admissions bob steadily around a gentle mean, tempting administrators to trim spare staffed beds as idle waste. Then a seasonal respiratory wave arrives. Quiet nights save a modest bit of nursing paperwork, while stormy nights pack post-operative patients into recovery halls, divert ambulances across town, and push exhausted staff into double shifts. On paper, the two-day arrival mean stayed mild. In the corridor, the damage refused to cancel.

The second is a coastal container port. Consultants plot berth occupancy during ordinary weeks and see extra vessel calls barely budge turnaround times. Wanting crisper crane productivity, management cuts standby crews and narrows yard buffer lanes. Soon a light fog bank bunches arriving ships while a single gantry fault slows unloading. Vessels drop anchor beyond the breakwater, yard stacks bury export boxes behind newer arrivals, and trucks stall outside shut gates. Weekly volume shifts only modestly, yet the queue stretches past the horizon.

The third is a leveraged balance sheet. Year after year, underlying assets drift gently around positive returns, so management borrows heavily to shrink equity and lift return on capital. Executives praise low average funding costs while leaving a razor-thin equity wedge atop large fixed debt. When a mild downturn trims a small slice from the asset portfolio, equity eats the entire drop alone. The instant equity hits zero, creditors, insurers, or public backstops catch whatever remains.

All three scenes commit the same mathematical error: they substitute the **response at the average** for the **average of the response**. Chapter 07 mapped sets, orders, bounds, and coupled matrices. Now we bend those lines. Slopes measure local sensitivity, second derivatives expose global curvature, integrals stack flows into draining stocks, and Jensen's inequality prices volatility's hidden tax. Kingman's hyperbola shows why running near full load turns waits vertical, and limited liability reveals who harvests the swing while others pay for the crash.

## 1. Local Slopes, Bending Curves, and Hidden Kinks

In calm weather, nearly every dangerous curve looks reassuringly straight. Stand in our hospital ward during an ordinary week and nudge arrival volume slightly higher. The extra wait you see measures the **first derivative**, the tangent slope touching the curve right at today's operating point. Local slope answers one narrow question: *what shifts under a tiny nudge right here?*

Why does a tiny nudge at rest tell you so little? A flat slope marks a stationary spot: a valley floor, a hilltop peak, or a brief shelf. Yet even inside a smooth valley where a push rolls the ball back home, slope alone never tells you how wide the valley runs. Picture a marble resting in a shallow dimple carved beside a cliff rim. Nudge it gently and it returns to center. Nudge it slightly harder and it clears the rim into open air. Knowing the restoring slope at rest tells you nothing about the distance to the drop.

How do you tell whether opposite swings cancel or pile up into damage? Measure how fast the *slope itself* bends. That bending rate is the **second derivative**, or **curvature**:

- **Convex curves bend upward like a bowl.** Every step right steepens the slope, so a mild surge hurts more than an equal drop helps.
- **Concave curves bend downward like a dome.** Every step right flattens the slope, tapering gains while making losses bite harder.
- **Affine lines stay completely flat.** Equal swings up and down cancel cleanly, leaving zero bend anywhere.

Watch out for curves that reverse bend halfway across the domain. A tilted wave can cup upward beside your foot while arching downward across the valley. Judging curvature from one local snapshot confuses a fleeting dip with global shape.

For real institutions, **sharp kinks** matter even more than smooth bowls. A flood levee, reserve floor, budget cap, or debt contract lies flat below a threshold and jumps onto a steep linear slope the moment that threshold breaks. Damage stays silent beneath the crest, then climbs unit for unit above it. Both flanks look straight, yet the hinge bends upward as a **convex function**. Flip the geometry over: taking the smallest of several straight lines bends downward like a tent roof. That tent shape explains why Book I's Leontief minimum across non-substitutable safeguards is **concave**. Polishing a strong axis never lifts the roof, while dragging down the weakest axis pulls the whole minimum straight down.

Physical engineering exposes curvature most sharply in **brittle fracture**. Pull evenly on an intact sheet of glass or steel plate and the whole cross-section shares the load smoothly. Scratch one tiny sharp notch or hairline crack, and force lines kink violently around the tip, packing extreme local tension far above the average pull.

In 1921, A. A. Griffith framed brittle crack growth as a stark energy balance (Griffith 1921). Released elastic strain energy fights the surface energy needed to pry open fresh crack faces. Past a critical crack size, contained rest flips into unstoppable tearing, and a modest average bulk tension snaps the solid instantaneously. Waloddi Weibull captured the statistical twin of that geometry: a brittle chain fails at its weakest flaw, never at its average link (Weibull 1939). Fuselage and pressure-vessel inspectors therefore ignore mean wall thickness. They hunt sharp notches, weld seams, and corrosion pits where kinks concentrate stress.

Compare how differently ductile copper and brittle glass behave under strain. Ductile metal stretches visibly and spreads load across a wider zone, warning inspectors in time to intervene. Brittle glass conceals nearly all strain behind a stiff face until one flaw crosses Griffith's threshold and snaps without warning (Griffith 1921). Organizations stripped of slack act far more like brittle glass than ductile copper. Every dashboard glows green right up to the fracture line.

## 2. Integral Accumulation, Lag Stocks, and Depletion Clocks

Slopes track how fast something moves at one instant. Survival depends on how much has *accumulated* across time. **Integration** reverses differentiation, adding tiny instantaneous rates over a window to recover total net change. That balance appears already in remainder-bounded series of India's Kerala school, and modern measure theory anchors it rigorously (Plofker 2009; Kolmogorov 1933).

Treat every physical buffer, whether an ICU ward, container yard, municipal reservoir, or liquid bank reserve, as a **stock governed by coupled flows**. A humble bathtub law breaks planning myths cleanly: when inflow outpaces outflow, the stock swells, and when outflow outpaces inflow, the stock drains. Matching *average* inflow to *average* outflow never ensures safety when timing lags enter.

Follow a storm wave entering our port yard or hospital ward. Arrivals surge above capacity for a stretch, then drop cleanly back to normal. A manager glancing only at today's arrival ticker announces the crisis over. Yet the **backlog stock** equals the *integral* of excess arrivals built up while the wave lasted. Until outflow stays strictly *above* normal inflow long enough to erase that whole area, lines stay packed, beds stay blocked, and cranes stay buried. Worse, heavy backlogs drag effective service speed downward as nurses tire out, yard cranes shuffle stacks twice to reach buried boxes, and stressed crews skip repairs. Outflow drops precisely when the integral demands extra speed.

Check a survival buffer holding opening reserve $R\_0$ against nonnegative drawdown rate $D(s)$ over recovery duration $T\_{\mathrm{rec}}$. Remaining reserve stays positive only when cumulative drawdown stays strictly below the starting stock (exact integral in Formal Note §5). That integral sharpens the live race between **time to survive** and **time to recover** (Simchi-Levi, Schmidt & Wei 2014; Simchi-Levi 2015). If rescue arrives after the integral has already emptied the tank, the plan rescues a corpse.

Can stock-flow math still flatter an agency that hides leaks off its sheet? Easily. János Kornai's **soft budget constraint** explains how firms or public agencies keep running past real exhaustion when bailouts, skipped upkeep, or unpriced spills refill the ledger silently (Kornai 1986). Conversely, hoarding unlimited buffers hits opportunity-cost ceilings and starves other needs (Scarf 1960). Honest accumulation counts every drain, whether inside the gate, delayed in maintenance, or spilled downstream.

Deferred maintenance wears the slickest disguise on a quarterly sheet. Skip valve replacements, dredging cycles, nurse training, or transformer checks, and *current* cash outflow drops right away. Secretly, wear piles onto an unrecorded liability stock. Calm seasons reward lean budgets with applause, until the integrated bill lands all at once when the depleted asset snaps under ordinary stress (Kornai 1986).

Integration also transforms how we read chance. **Riemann integration** slices the horizontal time axis into thin strips. Henri Lebesgue sliced the vertical *outcome* axis by shock size instead, grouping matching severities and weighting each slice by its probability (Kolmogorov 1933). For any nonnegative loss, that vertical view yields the **tail-integral identity**: expected loss equals the total area underneath the survival curve $\mathbb{P}(X > t)$.

That area explains why thin tails stay polite while heavy tails explode. If tail odds drop swiftly like a bell curve, the far tail holds negligible area and sample averages settle cleanly. If survival decays slowly like a power law, the area beyond far thresholds can refuse to close altogether (Mandelbrot 1963; Embrechts, Klüppelberg & Mikosch 1997). The same area separates a **quantile curtain** like Value-at-Risk from **Expected Shortfall**. A quantile stops where trouble begins, whereas a coherent shortfall measure integrates the full accumulated wreck past that curtain (Artzner et al. 1999; Acerbi & Tasche 2002). A hospital, reinsurer, or watershed cannot pay a curtain. It must pay the whole flooded area behind it.

## 3. Jensen's Inequality and the Hidden Tax of Volatility

Now combine uncertainty with curvature. In 1906, Danish mathematician Johan Jensen proved an inequality short enough for a postcard yet sweeping enough to govern risky life (Jensen 1906). Feed a fluctuating load with finite mean into any globally **convex** cost curve, smooth like a congestion wall or kinked like a levee hinge. The **average cost always equals or exceeds the cost evaluated at the average load**:

$$\mathbb{E}\bigl[f(X)\bigr] \ge f\bigl(\mathbb{E}[X]\bigr).$$

Flip the bowl upside down into a **concave** dome, like diminishing returns or the weakest-link minimum across vital safeguards. The inequality reverses cleanly: average outcome falls at or *below* the outcome at average inputs. Only on a ruler-straight affine line does the mean of outputs equal the output of the mean.

The vertical gap between those two points is the **Jensen gap**, the expected cost minus the cost at the average load (Formal Note §1). Picture a straight chord bridging two loads on a convex bowl. Because the bowl sags beneath its chord, any probability-weighted mix lands on the chord *above* the curve at the mean. Nor does Jensen need smoothness. At any interior spot, a convex curve rests on a flat **supporting line**, even right at a razor-sharp V-shaped corner. Taking expectations across that linear floor wipes out mean-centered wobble and leaves expected cost strictly higher.

When a curve keeps a strictly positive curvature floor across its domain, a second-order Taylor bound pins down the size of this tax. The Jensen gap grows at least as large as **half the curvature floor times the variance of fluctuations**. Volatility is never neutral on bent terrain. Double demand swing amplitude and the variance tax quadruples. Hold variance fixed while sharpening the bend through fewer beds, narrower lanes, or heavier debt, and the bill climbs right beside it.

The mirror-image trap strikes **plug-in estimates of weakest links**. Estimate three independent safety margins from noisy samples and report the smallest. Because the multivariate minimum is concave, its expected value sits systematically *below* the minimum of the true means (Jensen 1906). Fluctuation drags weakest links downward in expectation even when every individual gauge is unbiased.

Still, plugging blindly into the quadratic formula springs three nasty traps:

1. **Non-global curvature.** A tilted wave looks bowl-shaped at the mean yet plunges downhill elsewhere. Judging the gap from local curvature at one spot alone can flip its very sign.
2. **Flat centers and skew.** Inside a wide flat trough where local bend vanishes, higher-order terms still push the gap upward whenever swings reach the walls. When rare towering spikes balance many calm days, cubic skewness can swamp the quadratic term and make symmetric guesswork dangerously rosy.
3. **Diverging tails.** Give a load finite mean yet infinite variance, or a loss power steeper than tail decay allows. The naive variance estimate stays silent or undefined while the real Jensen gap diverges without bound.

Read our opening ICU through Jensen's lens. Even when average daily admissions sit comfortably inside design limits, daily swings impose a one-way tax. Quiet Tuesdays cannot bank unused trauma minutes for stormy Fridays, while surge days force ambulance diversions and hall boarding. Budgeting strictly for the *average* load automatically underfunds expected harm by the Jensen gap.

Can regional pooling soften that bill? When local shocks strike independently across separated towns, pooling trims per-unit variance for real. When one winter virus, heat dome, or blackout hits every facility together, correlation snaps pooled variance straight back up, leaving Jensen's volatility tax almost intact across the whole network.

## 4. Kingman's Heavy-Traffic Hyperbola: Why Utilization Near One Breaks

Nowhere in institutional life does the tyranny of averages strike harder than inside **queues**. Every service system, whether an ICU ward, shipping berth, runway, court docket, or review desk, links arrival flow, service capacity, and waiting backlog.

Begin with the cleanest conservation law in operations research, proved by John Little (Little 1961). Across any stable system where arrivals eventually depart, average count inside equals average arrival rate times average stay: $L = \lambda W$. Little's Law asks for no exponential assumptions and no independence between arrivals. Yet that identity never predicts how tall the queue shoots once slack tightens. For that, you need curvature.

Consider a single line serving random arrivals whose gaps and service times wobble independently with finite variances. Define **queue utilization** $\rho\_q$ as arrival rate divided by service rate, kept strictly below one, leaving **residual slack** $s = 1 - \rho\_q$. John Kingman derived the landmark heavy-traffic approximation and exact upper bound for general $GI/G/1$ queues (Kingman 1961, 1962). Mean queue wait grows as the product of three clear factors:

1. **Utilization factor $\rho\_q / (1 - \rho\_q)$:** a pure convex hyperbola starting at zero when empty and shooting straight up into a vertical wall near full load.
2. **Variability factor $(c\_a^2 + c\_s^2)/2$:** half the sum of squared variation for inter-arrival gaps $c\_a^2$ and service times $c\_s^2$. If *both* ran with clockwork perfection, zero variability would keep the deterministic queue empty right up to saturation. Variability creates the line, and utilization amplifies it.
3. **Service-time scale $\tau\_s$:** mean time required to serve one unit, setting the native clock unit of waiting.

![Kingman heavy-traffic hyperbola](figures/fig-38-kingman-hyperbola.svg)

*Figure 1: Dimensionless Kingman congestion factor $\rho\_q / (1 - \rho\_q)$ plotted against traffic utilization $\rho\_q$ (shown on the horizontal axis as $\rho$ inside the graphic). Below moderate load, the curve slopes gently and stays near the deterministic zero-wait baseline. Past the midpoint, remaining slack $s = 1 - \rho\_q$ contracts rapidly and both delay and marginal sensitivity explode toward the vertical asymptote at full saturation.*

Read Figure 1 like a structural engineer inspecting a load-bearing arch. How harmless does that calm left-hand valley look? Inch load upward across moderate slack, and delays barely nudge higher, tempting efficiency consultants to dismiss spare capacity as "waste." Turn the corner into the congestion wall, and the hyperbola flips upright.

Differentiating that curve exposes *why* tight systems blindside managers. Its **marginal slope** climbs as $(1 - \rho\_q)^{-2}$, while its **curvature** explodes as $2(1 - \rho\_q)^{-3}$. Cut remaining slack in half near the wall, and waiting time roughly doubles, sensitivity to each tiny arrival bump quadruples, and upward bend multiplies eightfold. Worse still, proportional wait-to-load elasticity equals the reciprocal of remaining slack. The tighter you run the system, the harder a hair-thin creep in traffic slams the queue.

That single hyperbola drives both our ICU and our port, echoing steep nonlinear delays found in busy call centers (Brown et al. 2005). Watch the ICU spiral unfold. Crashes, strokes, and respiratory waves bunch arrivals and push $c\_a^2$ upward, while complex recoveries and scarce step-down beds widen discharge variance $c\_s^2$. As bed slack thins, patients board inside emergency rooms and recovery halls. Split focus breeds handoff errors, tired nurses turn rooms slower, and both mean stay $\tau\_s$ and jitter $c\_s^2$ swell. Diverting ambulances pushes overflow straight onto neighboring emergency rooms, eating *their* slack until the whole metropolitan web jams.

Follow the twin spiral at our container port. Storms or canal delays bunch ships outside the fairway, hiking $c\_a^2$, while mixed manifests, customs holds, and gantry faults widen turnaround jitter $c\_s^2$. Once berth occupancy hugs the asymptote, anchored vessels burn fuel offshore and miss rail connections. Yard stacks pack past smooth density so cranes lift and restack burying boxes repeatedly just to free one export container. Each unproductive extra move lengthens effective service time $\tau\_s$ and pushes $c\_s^2$ higher, while idling trucks spill exhaust onto town streets.

In both systems, crowding drags service speed down at the exact instant load spikes up. That pulls the vertical wall inward far earlier than any stationary textbook chart predicts.

Mind the fence beneath Kingman's math: finite variance. Drop one heavy-tailed outage or extreme cluster onto the line, and second moments diverge while waits burst skyward well before average load looks threatening. Nor does any dashboard repeal the pole at $\rho\_q = 1$. Only physical slack, smoother jitter, intake buffering, or parallel lanes keep a living service system on the survivable side of the wall.

## 5. Leverage, Limited Liability, and Hidden Payoff Asymmetry

Queueing curvature arises from physics. Financial and legal **leverage** manufactures curvature by contract.

Compare two organizations holding identical assets, whether ships, power plants, or mortgages, financed in opposite ways. The first uses pure equity, so every dip in asset value shrinks owner wealth one-for-one along a flat line. The second finances most of the purchase with fixed debt, leaving a thin wedge of equity sitting above the debt floor.

Algebraically, thin equity bends that flat line into a **sharp convex kink**. Above the debt obligation, every unit gain flows to equity holders magnified by the **leverage ratio** of total assets over equity. Below the debt line, equity drops to zero and *stops falling*, shielded by corporate **limited liability**. Fischer Black and Myron Scholes saw that levered equity is mathematically a **call option** on firm assets, struck at the face value of debt (Black & Scholes 1973).

Now drop Jensen's inequality straight onto that hinge. Because a call option bends strictly upward, **raising asset volatility strictly increases the expected value of levered equity**, even when average asset returns never improve by a cent! Michael Jensen and William Meckling named the resulting conflict **risk shifting** (Jensen & Meckling 1976). Once debt enters the sheet, equity holders gain by swapping steady projects for volatile gambles, harvesting the upward branch while capping personal loss at zero.

Who absorbs the downward branch? Creditors, depositors, pensioners, injured workers, insured homeowners, taxpayers, and surrounding communities. Their contractual stake is the mirror image: a **concave payoff** collecting a capped fixed coupon during calm years while soaking up the full shortfall below the debt floor.

Why do leveraged insiders underfund margins? Nassim Nicholas Taleb traced the tilt to **hidden asymmetry**, the absence of **skin in the game** (Taleb 2018). When insiders hold convex upside through bonuses, fees, equity, and boom acclaim while offloading concave ruin onto bystanders via bailouts, unpaid cleanups, and broken pensions, volatility stops being a shared enemy. It becomes a covert wealth transfer. Insiders rationally *underfund* vital margins, strip spare capacity to polish utilization ratios, and celebrate calm streaks as genius, knowing someone else's ledger eats the crash.

Restoring symmetry takes institutional design, not sermons. Unlevered equity cushions, joint-liability partnerships, escrowed deferred pay tied to tail horizons, and rules preventing control-holders from dodging foreseeable loss all flatten the hinge. Strip those restraints away, and an institution does not merely tolerate leverage. It subsidizes fragility by letting insiders monetize variance while outsiders underwrite the tail.

Leverage also links separate balance sheets into a shared **convex contagion loop**. An unlevered owner waits calmly through a downturn for income to recover. A heavily levered owner approaching its debt floor faces margin calls forcing immediate liquidation into a thin market. Forced selling depresses asset prices for every rival holding comparable collateral, dragging neighboring sheets toward their own kinks. One firm's option bend turns into synchronized price collapse across the whole terrain (Black & Scholes 1973; Taleb 2018). Private leverage always carries a public externality.

Multiplicative compounding springs a second trap with zero lawyers needed. Ride alternating equal percentage swings up and down. An unlevered portfolio multiplies by $(1 + r)(1 - r) = 1 - r^2$, strictly below one, previewing the non-ergodic drain waiting in Chapter 11 (Peters 2019). Scale those swings by leverage $\ell$, and the round-trip factor drops to $1 - \ell^2 r^2$. Volatility drag does *not* climb linearly with leverage. It explodes **quadratically** with the square of leverage while pulling the wipeout line inward as the reciprocal of leverage.

Set that contractual brittleness beside **living normativity**. Physician-philosopher Georges Canguilhem argued that biological health is never a razor-thin optimal number pinned to a wall (Canguilhem 1943/1966). Health is the *margin of tolerance* letting an organism invent new norms when surroundings turn hostile. What a lean sheet dismisses as "idle equity," "empty ICU beds," or "unused berths" is the physiological slack keeping curvature shallow. It preserves recovery time and pays Jensen's volatility tax far from the wall.

## 6. Domain Boundaries: When Smooth Curvature Gives Way to Extremes

Smooth curvature never holds everywhere. Five boundaries mark where it gives way to extremes:

1. **Infinite variance and heavy tails.** Both Kingman's queue formula and the quadratic Jensen bound assume finite second moments. Once shocks follow power laws lacking finite variance or mean, smooth Taylor terms stay falsely calm while real exposure explodes (Mandelbrot 1963; Embrechts, Klüppelberg & Mikosch 1997).
2. **Endogenous crowding feedback.** Classic queueing formulas freeze service times while load varies. Whenever crowding fatigues staff, clogs yards, or delays maintenance, rising load degrades capacity simultaneously, pulling the vertical pole inward ahead of textbook predictions.
3. **Coupled multi-node cascades.** Networks of queues sharing power, funding, or beds can lock into gridlock across corridors even while each isolated node appears safely below saturation, turning Chapter 07's Leontief matrix dynamic.
4. **Threshold gaming and reactive actors.** Drop a hard contractual kink, bonus threshold, or utilization target into a human room, and actors camp beside the notch or shove unmeasured spillover past the cap (Goodhart 1975; Strathern 1997; Kornai 1986).
5. **Irreversible absorbing barriers.** Jensen's expectation averages across parallel hypothetical realizations. Hit zero equity once, snap one brittle crack across a vessel, or lose patients before surge beds open, and that trajectory leaves the game for good. It never visits the calm days waiting inside the average.

Honoring Book I's discipline, curvature tools guide physical buffers, symmetric loss-bearing, and bounded load margins. They never collapse epistemic honesty, vital slack, and accountable governance into one weighted score. After an episode ends, the diagnostic pair $\mathcal{D}\_{\mathrm{diag}}$ records whether curvature overload crushed vital slack or pushed congestion beyond the perimeter, never trading live physical brakes for a target mean.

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
