# Deciding Without Knowing

<figure class="stoch-figure stoch-logo-figure">
  <svg xmlns="http://www.w3.org/2000/svg" width="800" height="132" viewBox="0 0 800 132" fill="none" role="img" aria-label="Stochology CH01 · STÓKHOS — Deciding Without Knowing">
  <defs>
    <!-- Divider Progression: Vital Emerald -> Epistemic Sapphire -> Stókhos Gold -> Institutional Crimson -->
    <linearGradient id="ch01-ring" x1="2" y1="78" x2="386" y2="78" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="var(--logo-green, #10b981)"/>
      <stop offset="38%" stop-color="var(--logo-blue, #2563eb)"/>
      <stop offset="68%" stop-color="var(--logo-gold, #f59e0b)"/>
      <stop offset="100%" stop-color="var(--logo-crimson, #e11d48)"/>
    </linearGradient>
    <!-- Atmospheric Glow -->
    <radialGradient id="ch01-glow" cx="52%" cy="52%" r="50%">
      <stop offset="0%" stop-color="#fbbf24" stop-opacity="0.24"/>
      <stop offset="48%" stop-color="#38bdf8" stop-opacity="0.14"/>
      <stop offset="80%" stop-color="#e11d48" stop-opacity="0.08"/>
      <stop offset="100%" stop-color="#090e1a" stop-opacity="0"/>
    </radialGradient>
    <!-- Composite Recurve Bow Gradient: Vital Emerald Physical Tension -->
    <linearGradient id="ch01-bow-grad" x1="32" y1="24" x2="32" y2="108" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#34d399"/>
      <stop offset="50%" stop-color="var(--logo-green, #10b981)"/>
      <stop offset="100%" stop-color="#047857"/>
    </linearGradient>
    <!-- Stókhos Arrow Trajectory: Sapphire Nock to Solar Gold Tip -->
    <linearGradient id="ch01-arrow-grad" x1="20" y1="66" x2="88" y2="66" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="var(--logo-blue, #2563eb)"/>
      <stop offset="60%" stop-color="var(--logo-gold, #f59e0b)"/>
      <stop offset="100%" stop-color="#ffffff"/>
    </linearGradient>
    <!-- Turbulent Crosswinds: Epistemic Upper & Governance Lower Streamlines -->
    <linearGradient id="ch01-wind-epi" x1="38" y1="38" x2="88" y2="38" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#38bdf8" stop-opacity="0.9"/>
      <stop offset="60%" stop-color="var(--logo-blue, #2563eb)" stop-opacity="0.7"/>
      <stop offset="100%" stop-color="#1e3a8a" stop-opacity="0.2"/>
    </linearGradient>
    <linearGradient id="ch01-wind-gov" x1="48" y1="92" x2="90" y2="92" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#fb7185" stop-opacity="0.9"/>
      <stop offset="60%" stop-color="var(--logo-crimson, #e11d48)" stop-opacity="0.7"/>
      <stop offset="100%" stop-color="#881337" stop-opacity="0.2"/>
    </linearGradient>
    <!-- 3D Spherical Node Gradients -->
    <radialGradient id="ch01-node-well" cx="38%" cy="35%" r="65%">
      <stop offset="0%" stop-color="var(--logo-well-hi, var(--elevated-bg, #ffffff))"/>
      <stop offset="100%" stop-color="var(--logo-node-bg, #e2e8f0)"/>
    </radialGradient>
    <linearGradient id="ch01-ring-epi" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#7dd3fc"/>
      <stop offset="50%" stop-color="#2563eb"/>
      <stop offset="100%" stop-color="#1e3a8a"/>
    </linearGradient>
    <radialGradient id="ch01-core-epi" cx="35%" cy="35%" r="65%">
      <stop offset="0%" stop-color="#bae6fd"/>
      <stop offset="45%" stop-color="#3b82f6"/>
      <stop offset="100%" stop-color="#1d4ed8"/>
    </radialGradient>
    <!-- Golden Stókhos Reticle Gradients -->
    <radialGradient id="ch01-pupil" cx="45%" cy="42%" r="58%">
      <stop offset="0%" stop-color="#020617"/>
      <stop offset="68%" stop-color="#0f172a"/>
      <stop offset="100%" stop-color="#451a03"/>
    </radialGradient>
    <linearGradient id="ch01-gold-mira" x1="54" y1="48" x2="84" y2="82" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#fef08a"/>
      <stop offset="45%" stop-color="#fbbf24"/>
      <stop offset="100%" stop-color="#d97706"/>
    </linearGradient>
    <radialGradient id="ch01-gold-core" cx="38%" cy="35%" r="65%">
      <stop offset="0%" stop-color="#ffffff"/>
      <stop offset="35%" stop-color="#fde047"/>
      <stop offset="100%" stop-color="#d97706"/>
    </radialGradient>
  </defs>
  <g>
    <!-- Atmospheric Glow & Reference Coordinate Horizon -->
    <circle cx="64" cy="66" r="48" fill="url(#ch01-glow)"/>
    <circle cx="64" cy="66" r="42" stroke="var(--logo-ticks, #64748b)" stroke-width="1.2" stroke-dasharray="3 3" stroke-opacity="0.45"/>
    <!-- Composite Recurve Bow (Vital Margin S_vital Tension) -->
    <path d="M 32 24 C 44 42, 48 54, 42 66 C 48 78, 44 90, 32 108" stroke="url(#ch01-bow-grad)" stroke-width="4.0" stroke-linecap="round"/>
    <circle cx="32" cy="24" r="2.2" fill="#047857"/>
    <circle cx="32" cy="108" r="2.2" fill="#047857"/>
    <!-- Drawn Bowstring under Tension -->
    <path d="M 32 24 L 20 66 L 32 108" stroke="var(--logo-ticks, #64748b)" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/>
    <!-- Arrow Vector (Stókhos Aim Shaft & Barbed Point) -->
    <line x1="20" y1="66" x2="83" y2="66" stroke="url(#ch01-arrow-grad)" stroke-width="3.0" stroke-linecap="round"/>
    <path d="M 77 60 L 85 66 L 77 72 Z" fill="url(#ch01-gold-mira)" stroke="url(#ch01-gold-mira)" stroke-width="1.6" stroke-linejoin="round"/>
    <line x1="27" y1="66" x2="23" y2="61" stroke="var(--logo-gold, #f59e0b)" stroke-width="1.6" stroke-linecap="round"/>
    <line x1="27" y1="66" x2="23" y2="71" stroke="var(--logo-gold, #f59e0b)" stroke-width="1.6" stroke-linecap="round"/>
    <line x1="24" y1="66" x2="20" y2="62" stroke="var(--logo-gold, #f59e0b)" stroke-width="1.5" stroke-linecap="round"/>
    <line x1="24" y1="66" x2="20" y2="70" stroke="var(--logo-gold, #f59e0b)" stroke-width="1.5" stroke-linecap="round"/>
    <!-- Turbulent Crosswinds (Epistemic Upper Streamline & Governance Lower Streamline) -->
    <path d="M 46 38 C 58 34, 72 44, 88 38" stroke="url(#ch01-wind-epi)" stroke-width="2.2" stroke-dasharray="4 2.5" stroke-linecap="round"/>
    <path d="M 38 48 C 52 44, 62 50, 74 46" stroke="url(#ch01-wind-epi)" stroke-width="1.6" stroke-dasharray="3 2" stroke-linecap="round" stroke-opacity="0.65"/>
    <path d="M 48 94 C 60 90, 74 98, 90 92" stroke="url(#ch01-wind-gov)" stroke-width="2.2" stroke-dasharray="4 2.5" stroke-linecap="round"/>
    <!-- Archer's Nock Node (3D Epistemic Sphere at Release Point) -->
    <circle cx="20" cy="66" r="8.5" fill="url(#ch01-node-well)" stroke="url(#ch01-ring-epi)" stroke-width="3.2"/>
    <circle cx="20" cy="66" r="3.8" fill="url(#ch01-core-epi)"/>
    <!-- Cost-Loss Decision Threshold Reticle at Target (94, 66) -->
    <g id="ch01-reticle">
      <circle cx="94" cy="66" r="7.4" fill="var(--logo-node-bg, #e2e8f0)"/>
      <circle cx="94" cy="66" r="6.4" fill="url(#ch01-pupil)" stroke="url(#ch01-gold-mira)" stroke-width="2.4"/>
      <line x1="84.4" y1="66" x2="89.8" y2="66" stroke="url(#ch01-gold-mira)" stroke-width="2.4" stroke-linecap="round"/>
      <line x1="98.2" y1="66" x2="103.6" y2="66" stroke="url(#ch01-gold-mira)" stroke-width="2.4" stroke-linecap="round"/>
      <line x1="94" y1="56.4" x2="94" y2="61.8" stroke="url(#ch01-gold-mira)" stroke-width="2.4" stroke-linecap="round"/>
      <line x1="94" y1="70.2" x2="94" y2="75.6" stroke="url(#ch01-gold-mira)" stroke-width="2.4" stroke-linecap="round"/>
      <circle cx="94" cy="66" r="2.2" fill="url(#ch01-gold-core)"/>
    </g>
  </g>
  <g transform="translate(148, 0)">
    <text x="2" y="27" fill="var(--logo-sub, #1d4ed8)" font-family="ui-monospace, 'Cascadia Code', monospace" font-size="10.5" font-weight="700" letter-spacing="1.2">PART I · THINKING UNDER UNCERTAINTY</text>
    <text x="498" y="27" text-anchor="end" fill="var(--logo-meta, #475569)" font-family="ui-monospace, 'Cascadia Code', monospace" font-size="10.5" font-weight="700" letter-spacing="1.0">CH01 · STÓKHOS</text>
    <text x="0" y="59" fill="var(--logo-ink, #0f172a)" font-family="system-ui, -apple-system, 'Segoe UI', Roboto, sans-serif" font-size="22.0" font-weight="800" letter-spacing="0.70">DECIDING WITHOUT KNOWING</text>
    <line x1="2" y1="78" x2="384" y2="78" stroke="url(#ch01-ring)" stroke-width="1.6" stroke-opacity="0.82"/>
    <circle cx="400" cy="78" r="6.2" stroke="var(--logo-gold, #f59e0b)" stroke-width="1.5" stroke-dasharray="2.2 1.6"/>
    <circle cx="400" cy="78" r="4.0" fill="var(--logo-node-bg, #e2e8f0)" stroke="var(--logo-blue, #2563eb)" stroke-width="2.2"/>
    <circle cx="400" cy="78" r="1.8" fill="var(--logo-gold, #f59e0b)"/>
    <circle cx="415" cy="78" r="2.0" fill="var(--logo-ticks, #64748b)" fill-opacity="0.42"/>
    <circle cx="430" cy="78" r="2.0" fill="var(--logo-ticks, #64748b)" fill-opacity="0.42"/>
    <circle cx="445" cy="78" r="3.8" fill="var(--logo-node-bg, #e2e8f0)" stroke="var(--logo-green, #10b981)" stroke-width="2.0"/>
    <circle cx="445" cy="78" r="1.6" fill="var(--logo-green, #10b981)"/>
    <circle cx="460" cy="78" r="2.0" fill="var(--logo-ticks, #64748b)" fill-opacity="0.42"/>
    <circle cx="475" cy="78" r="2.0" fill="var(--logo-ticks, #64748b)" fill-opacity="0.42"/>
    <circle cx="490" cy="78" r="3.8" fill="var(--logo-node-bg, #e2e8f0)" stroke="var(--logo-crimson, #e11d48)" stroke-width="2.0"/>
    <circle cx="490" cy="78" r="1.6" fill="var(--logo-crimson, #e11d48)"/>
    <text x="2" y="104" fill="var(--logo-meta, #475569)" font-family="ui-monospace, 'Cascadia Code', monospace" font-size="10.8" font-weight="600" letter-spacing="0.65">ACTION BEFORE OUTCOME · COST–LOSS THRESHOLD · IRREVERSIBLE STAKES</text>
  </g>
  </svg>
</figure>

> Action precedes certainty: cost–loss thresholds, irreversible clocks, and why outcomes alone cannot judge an aim.

## By the end of this chapter you can

1. **Recognize in the world:** Separate a factual question about what is true from a time-bound choice about what to do before a storm arrives, and explain why waiting for certainty fails when delay seals irreversible harm.
2. **Audit the record:** Weigh the costs of acting and waiting on both sides, derive the tipping point for partial protection from action cost, potential loss, and protection share, and check whether hindsight is confusing hitting an external target (*skopós*) by luck with pre-release aim (*télos*).
3. **Declare the institutional limit:** Pinpoint where split ledgers separate who pays the precaution cost from who suffers the downstream loss, and explain when all-or-nothing thresholds give way to small, reversible tests.

## 1. Two kinds of question

Some questions ask what is true. *How tall is that bridge? How many students are sitting in this room?*

Questions like those have fixed factual answers. You can measure the bridge or count the chairs, and if two people disagree, at least one of them misread the world.

Other questions ask what to do before the facts finish arriving. *Should I carry an umbrella this morning? Should we close the road ahead of the rain? Should the community clinic send the emergency team now or wait for another test?*

Action questions work differently from measurement questions. Two people can look up at the exact same grey sky, disagree about bringing an umbrella, and both make complete sense inside their own situations, because they are not asking only about the clouds. One person has a long uncovered walk ahead; the other steps straight into sheltered transit.

A flood director or an emergency triage nurse faces this second kind of question as a storm closes in, moving across the three arenas introduced in the Prologue:

1. In the **World**, the river is rising and the hazard has not finished unfolding.
2. In the **Archive**, field logs arrive late and omit people who already turned away before being counted.
3. In the **Institution**, which is the concrete arena where the **Governance** safeguard operates, deciding how much proof counts as "enough" already depends on how grave each kind of mistake will be (Rudner 1953; Douglas 2000), and the official pulling the lever is rarely the household downstream whose floors flood first.

Because those three arenas feed forward into one another along an irreversible **spiral funnel**, acting under unresolved stakes is not a simpler or sloppier version of measuring facts. It is a distinct problem with rules of its own.

To make those rules concrete without losing clarity, let us strip away complex machinery and examine the simplest decision before certainty arrives: carrying an umbrella under a threatening sky.

## 2. The umbrella problem

Imagine stepping out your front door on a grey morning. Your bus leaves long before the weather radar settles whether a squall will hit your neighborhood on the walk home. Do you carry the umbrella or leave it in the stand?

Start with what the two possible mistakes feel like in ordinary life. If you take the umbrella and the day stays dry, you pay a small, certain nuisance cost: carrying extra weight all day for nothing. If you leave it behind and rain pours down, you suffer a much larger loss: arriving soaked, chilled, or with damaged work gear.

Even when you carry an umbrella, windblown rain rarely leaves you completely dry. An honest model therefore admits partial cover: the umbrella prevents *most* of the soaking rather than promising total safety.

### Putting clear names on the trade-off

Before writing symbols, pause for a guardrail about what letters on a page can and cannot claim. Assigning letters to costs and losses is only a magnifying glass for comparing material stakes clearly; it is never a license to price human dignity, excuse underfunded public safety, or reduce community danger to a private market bet.

With that boundary in view, give each piece of the morning choice a clean symbol:

1. Write $C > 0$ for the fixed **cost of acting**, paid every time you bring the umbrella whether it rains or stays dry.
2. Write $L \ge 0$ for the **unbuffered loss** you suffer if you wait without cover and the storm hits.
3. Write $\eta$ (the Greek letter *eta*, a share between $0$ and $1$) for the **protection share**, meaning the fraction of the soaking $L$ the umbrella prevents. That leaves $(1 - \eta)$ as the leftover share that still leaks through in sideways wind.
4. Write $p$ (a number between $0$ and $1$) for your assessed **chance of rain**.
5. Write $\mathbb{E}[\text{Cost}(\cdot)]$ for **expected cost**, meaning the probability-weighted average cost across rainy and dry futures.

One measurement rule must hold before any arithmetic begins. Both $C$ and $L$ must be measured on the **exact same scale with a genuine zero point**, such as lost repair hours or comparable recovery burden. If $C$ counts trivial inconvenience while $L$ hides ruined housing or injury, any ratio built from them pretends incomparable things are made of the same stuff.

### Step-by-step balance between acting and waiting

Now follow both choices across rain and dry weather without skipping any step.

If you **act** (carry the umbrella), two outcomes can happen. With chance $p$ it rains, so you pay the carrying cost $C$ plus the unblocked part of the soaking, $(1 - \eta)L$. With the remaining chance $(1 - p)$ it stays dry, so you pay only $C$:

$$\mathbb{E}[\text{Cost}(\text{Act})] = p\bigl(C + (1 - \eta)L\bigr) + (1 - p)C$$

Expand the brackets and gather the terms with $C$:

$$\mathbb{E}[\text{Cost}(\text{Act})] = pC + (1 - \eta)pL + C - pC = C + (1 - \eta)pL$$

Notice how $pC$ and $-pC$ cancel out, because you pay the carrying cost $C$ in both weather states. Acting therefore averages $C$ up front plus the leftover unblocked harm $(1 - \eta)pL$.

If you **wait** (leave the umbrella behind), you pay the full loss $L$ with chance $p$, and zero if it stays dry:

$$\mathbb{E}[\text{Cost}(\text{Wait})] = pL + (1 - p)\cdot 0 = pL$$

When does carrying the umbrella strictly beat leaving it behind? Whenever acting has the lower expected cost:

$$C + (1 - \eta)pL < pL$$

Subtract $(1 - \eta)pL$ from both sides. Since taking away $(1 - \eta)pL$ from $pL$ leaves the prevented share $\eta pL$, the inequality turns cleanly into:

$$C < \eta pL$$

Read that sentence aloud: acting beats waiting whenever the sure upfront cost $C$ is smaller than the expected harm your precaution actually prevents, $\eta pL$.

### Checking the domain before dividing

Before dividing both sides by $\eta L$ to isolate the rain chance $p$, check what could go wrong if the denominator were zero. Dividing by zero is undefined in arithmetic, and in real life it marks a distinct situation.

Suppose $\eta L = 0$ while the action cost stays positive ($C > 0$), either because the umbrella frame is broken and blocks nothing ($\eta = 0$) or because the forecast rain causes no harm at all ($L = 0$). Then $\eta pL$ is always zero while $C > 0$, so $C < \eta pL$ can never hold: acting spends $C$ while preventing zero damage, which means waiting strictly wins at every probability $p$.

Whenever protection actually blocks a positive loss ($\eta > 0$ and $L > 0$, so $\eta L > 0$), dividing both sides of $C < \eta pL$ by the positive quantity $\eta L$ preserves the direction of the inequality:

$$p > \frac{C}{\eta L}$$

Since a probability $p$ cannot rise above $1$ (certainty), clamp the cutoff at $1$ to get the partial-protection threshold:

$$p^\ast = \min\left(1,\mkern3mu \frac{C}{\eta L}\right)$$

Declare the decision rule with explicit tie-breaking: **act whenever your assessed chance of rain satisfies $p > p^\ast$, and wait whenever $p \le p^\ast$**. At exact equality $p = p^\ast$ (when $p^\ast < 1$), acting and waiting carry the exact same expected cost, so the strict inequality resolves ties by waiting until evidence pushes above the cutoff.

Read the fraction $C / (\eta L)$ out loud to see why it makes physical sense. Cost $C$ sits in the numerator because you pay it every single time you act, rain or shine. Protection $\eta$ and loss $L$ sit together in the denominator because the umbrella only shields you from the fraction $\eta$ of the storm's damage $L$.

### Watching the boundaries without invented numbers

Check how that cutoff behaves at its boundaries using pure symbols alone:

1. **Low precaution cost:** If carrying cost $C$ shrinks toward zero while prevented harm $\eta L$ remains large, the fraction $C / (\eta L)$ drops toward zero too. Even a slight warning of storm damage warrants acting immediately.
2. **Half-and-half tipping point:** Suppose the damage your umbrella prevents equals twice its carrying cost ($\eta L = 2C$). Then $p^\ast = C / (2C) = 1/2$, meaning acting beats waiting once rain becomes strictly more likely than staying dry.
3. **Exact break-even ceiling:** Suppose the prevented harm merely equals the carrying cost ($\eta L = C$). Then $p^\ast = C / C = 1$. For any probability $p < 1$, waiting strictly costs less; even under complete certainty ($p = 1$), acting and waiting tie ($\mathbb{E}[\text{Cost}(\text{Act})] = \mathbb{E}[\text{Cost}(\text{Wait})] = L$), so acting never strictly pays.
4. **Net waste:** Suppose the carrying cost strictly exceeds the harm prevented ($\eta L < C$). Then $C / (\eta L) > 1$, so clamping fixes $p^\ast = 1$ and waiting strictly wins for every possible probability, including certainty. You do not pay more for shelter than the damage the shelter prevents.

### How weather forecasters and physicians use the same rule

Meteorologists and clinicians built practical decision rules around this exact balance. J. C. Thompson and Glenn Brier (1955) derived the weather-warning cutoff $p^\ast = \min(1, C / L)$ to decide when a forecast warrants protective action, and David Richardson (2000) used cost-to-loss ratios to evaluate the relative economic value of ensemble forecasts across users facing different action costs.

In clinical medicine, Stephen Pauker and Jerome Kassirer (1975) constructed the sister threshold for deciding when to treat a patient before diagnosis is settled. They weigh the harm of treating someone without disease against the combined harms of unnecessary treatment and missed illness.

With one crucial bookkeeping step expressed in the symbols of this book, whenever treatment prevents more harm than it costs ($\eta L > C$, so $L\_{\mathrm{FN}} = \eta L - C > 0$), the missed-illness penalty $L\_{\mathrm{FN}}$ represents **net** regret (avoided harm minus treatment cost) rather than raw untreated harm $L$. Because it measures positive net regret, their clinical formula $C / (C + L\_{\mathrm{FN}})$ matches $C / (\eta L)$ identically.

Five years later, Pauker and Kassirer (1980) expanded that single cutoff into a three-zone rule (withhold, test, or treat immediately) whenever a diagnostic test separates sick from healthy patients better than a coin flip (meaning its sensitivity, or rate of catching true illness, plus its specificity, or rate of clearing healthy patients, adds up to more than $1$) and the test's own cost and risk are small enough to justify running it.

### Unequal shelter under the exact same sky

Now compare two workers standing beneath the exact same clouds, looking at the exact same rain probability $p$.

One commuter steps out of a covered building straight into sheltered transit or an enclosed car, facing almost zero soaking loss ($L \approx 0$). Under that material buffer, waiting costs almost nothing and leaving the umbrella behind makes complete sense for that person.

Another worker walks an exposed route carrying uninsured tools, school notebooks, or clothes needed for the next shift, facing steep preventable loss ($\eta L \gg C$). For that exposed worker, $p^\ast$ sits very low under the exact same forecast. That difference does not measure smarter forecasting or personal bravery; it tracks **unequal material vulnerability** across sheltered and exposed lives.

### Four hidden assumptions that break the rule

Before treating $p^\ast$ as a settled formula, surface four boundaries baked silently into $\mathbb{E}[\text{Cost}]$:

1. **Whose harm gets counted:** There is no neutral, view-from-nowhere objectivity (Harding 1991); applied to a cost–loss rule, the cutoff $p^\ast$ depends completely on whose losses $L$ are entered onto the ledger. Arguing over storm warnings without asking who bears the damage is talking past each other.
2. **Risk neutrality versus ruin barriers:** Expected-cost averages treat two moderate setbacks as interchangeable with one shock twice as big. That linearity fails completely whenever a single unbuffered storm pushes a household, clinic, or ecosystem across an absorbing **ruin barrier** (bankruptcy, organ failure, or permanent habitat collapse) from which no recovery happens. Near ruin, prudent survival acts far earlier than the linear cutoff predicts.
3. **Curved harm and crowded attention:** When damage climbs faster and faster as storms worsen, linear averages underestimate danger; and when too many false alarms arrive at once, human attention clogs even when each individual false alarm looks cheap on paper.
4. **Hindsight confusion:** After the day ends, you only observe whether rain fell, never whether your stated chance $p$ matched hidden odds.

Mistaking a single outcome for the quality of a pre-outcome decision brings us directly to the second core insight: why real stakes close the clock before full evidence arrives.

## 3. Why you cannot wait

"Why not just wait until the radar settles?" Because the bus pulls away before the radar clears. The window to act shuts while uncertainty is still open.

Nearly every consequential choice carries that asymmetric clock. Students sit an exam before seeing which study habits actually built understanding; an emergency clinician cannot wait days for a slow lab culture while a severe infection threatens organ damage.

Across cultures, careful observers named that closing window long before modern statistics existed. Over a millennium before classical Greece, surgical triage along the Nile sorted trauma cases into three actionability verdicts: an ailment to treat, an ailment with which to contend, and an ailment not to be treated (Breasted 1930).

Later, Hippocratic physicians called that narrow opening **καιρός** (*kairós*), the decisive moment that refuses to wait for complete proof (Hippocrates c. 400 BCE, *Aphorisms* I.1), already recalled in the Prologue. Across the Atlantic, Nahuatl moral philosophy pictured earthly life (**tlalticpac**, "on the summit of the earth") as slippery footing where a careless step carries lasting consequences (Anderson & Dibble 1969; Burkhart 1989).

When waiting lets irreversible ruin close in, demanding perfect proof before acting guarantees destruction by the very hazard you waited to confirm. Better forecasts arriving tomorrow arrive too late for today's flood.

The opposite mistake also harms people: mistaking a small, reversible step for a permanent lock-in, or solving the wrong problem with impressive precision. Alongside Type I errors (raising a false alarm) and Type II errors (missing a real hazard), Allyn Kimball (1957) identified an **error of the third kind**: giving the right answer to the wrong problem, which in institutions can let a technically neat calculation proceed while wider downstream damage unfolds unnoticed.

A hard all-or-nothing cutoff should govern the move only under strict conditions: when delay risks irreversible ruin, acting reliably keeps things safe, and protection cannot yet be divided into small reversible steps.

Even when a sound decision is made in time, bad luck can still spoil the result. To protect honest effort from unfair hindsight without excusing careless habits, recall the classical split introduced in the Prologue between internal aim, **τέλος** (*télos*), and the external target, **σκοπός** (*skopós*).

Ancient Stoic debates preserved this contrast carefully. Antipater defined internal aim (*télos*) as doing everything within one's power continuously and unswervingly toward obtaining things preferred according to nature (Stobaeus 1884, *Ecl.* II.76.11–15; cf. the Stoic distinction between *télos* and the external target *skopós* at *Ecl.* II.76.16–77.5). Cicero illustrated the same contrast with a marksman aiming a spear or arrow straight at a mark: doing everything within one's power to aim well is the ultimate end, whereas actually striking the mark is merely to be selected (*De Finibus* III.22; Cicero 45 BCE). That separation (as when wind deflects a shot after release) was later challenged by Plutarch as paradoxical (*De comm. not.* 1070f–1071e; Plutarch c. 100 CE).

Separating preparation before release from wind afterward solves two everyday problems at once. First, it shields a careful decision from unfair hindsight when unpredicted weather blows a well-aimed move off course. Second, it stops lucky outcomes from hiding sloppy preparation, so shared craft improves across repeated attempts, connecting reasoned medical judgment (*stokhasmós tekhnikós*, Galen c. 200 CE; cf. the conjectural arts *stokhastikaì tékhnai* in the Pseudo-Galenic *Introductio*) with Jacob Bernoulli's *ars conjectandi* (Bernoulli 1713).

The exact same boundary governs public warning. Speaking honestly from the evidence in hand is within your reach; whether authorities heed that warning lies downstream.

Pause here for a vital guardrail against turning *télos* into individualist mythology. Morality and sound judgment are **not** private "superpowers" exercised by lone heroic archers rising above broken institutions, nor does distinguishing aim from outcome excuse resigning passively to rigged conditions. Reliable aim is formal and collective: it grows out of recognizing concrete material vulnerabilities, pooling honest records, and building shared safeguards that protect everyone in the storm's path.

Once we see that time closes before proof arrives and that aim must be separated from outcome luck, the next step is gathering all three arenas of this predicament into one coherent map.

## 4. Aiming before certainty

Aiming before certainty means learning to handle action questions reliably: deciding before full knowledge exists, and giving an honest account afterward of what you risked, what evidence you used, and who stood in harm's way.

This craft can be taught and shared. Some of it uses straightforward arithmetic, while the rest demands institutional honesty. Even at the starting line, the whole terrain rests on recognizing three ordinary obstacles: physical time runs out while leaders deliberate, records leave things out, and organizations split who pays for precaution from who absorbs the crash.

Those three obstacles map directly onto the irreversible **spiral funnel** across **World**, **Archive**, and **Institution** (where the **Governance** safeguard lives). Each arena carries a non-substitutable protection that cannot be purchased with the other two:

1. **World and physical survival slack:** Physical time closes while committees meet (*kairós*), and severe harm compounds faster than calm averages suggest. Surviving the spiral funnel requires real physical buffers, floodwalls, medicine stocks, and recovery capacity rather than betting lives on a quiet Tuesday.
2. **Archive and honest evidence:** Records are finite, clustered, and filtered before anyone sees them. Even when every loss is counted honestly, $p^\ast = \min\bigl(1, C / (\eta L)\bigr)$ works only as a straight-line benchmark: it breaks down when extreme storms multiply damage sharply, and it cannot repair missing populations hidden outside the table. As Xiao-Li Meng (2018) proved, a huge dataset gathered through one skewed doorway can hold *less* true evidence than a small unbiased sample, because systematic selection bias does not shrink merely because raw sample size grows within a large population short of a full census, leaving a non-vanishing error floor while naive error bars tighten around the wrong answer and overconfidence scales with population size.
3. **Institution and shared accountability:** Budgets routinely separate the official deciding whether to spend public money $C$ from the neighborhood suffering unbuffered loss $L$. Hindsight also mistakes lucky *skopós* hits for careful *télos* craft, while poorly tuned alarms drown human attention. Institutional governance must therefore bind decision power to the real downstream exposure it imposes and keep frontline warnings open before the clock runs out.

Nothing reveals why those three safeguards cannot replace one another more vividly than watching two people read the exact same weather map and arrive at opposite decisions.

### The same forecast, two different losers

Suppose a municipal flood authority and a low-lying neighborhood household look at the exact same storm forecast and disagree over whether to reinforce the levee now. Do not call that stalemate "mutual rationality inside separate ledgers." Name what it actually is: **asymmetric risk externalization** across incomparable stakes, where an agency shields its budget by leaving residents' homes exposed.

Compare the agency's internal ledger against a public-welfare ledger under the same intervention cost $C > 0$ and positive protection share $\eta$ (greater than $0$ and at most $1$). Both ledgers price the identical physical barrier, yet they enter sharply unequal losses into the cutoff:

$$p^\ast = \min\left(1,\mkern3mu \frac{C}{\eta\mkern3mu L}\right)$$

Write $L\_{\mathrm{affected}}$ for the household's real exposure (damaged housing, lost tools, health shock, and displacement) and $L\_{\mathrm{inst}}$ for the agency's capped bureaucratic or political penalty. Suppose precaution helps the household ($\eta L\_{\mathrm{affected}} > C$) while the agency faces a strictly smaller capped loss than the residents it governs ($0 < L\_{\mathrm{inst}} < L\_{\mathrm{affected}}$). Because a smaller loss sits in the denominator of $C / (\eta L)$, the agency's threshold sits strictly higher than the household's threshold:

$$p^\ast\_{\mathrm{affected}} = \frac{C}{\eta L\_{\mathrm{affected}}} < \min\left(1,\mkern3mu \frac{C}{\eta L\_{\mathrm{inst}}}\right) = p^\ast\_{\mathrm{inst}}$$

Look at the three probability zones created by that split without needing any invented numbers:

1. Below $p^\ast\_{\mathrm{affected}}$, even a ledger counting full household harm stays below the cutoff, so both wait.
2. Above $p^\ast\_{\mathrm{inst}}$ (whenever $p^\ast\_{\mathrm{inst}} < 1$), storm odds exceed even the agency's higher bar, so both act.
3. Inside the gap between $p^\ast\_{\mathrm{affected}}$ and $p^\ast\_{\mathrm{inst}}$, residents rightly demand protection while the agency stalls. Worse still, whenever institutional liability is capped so low that $\eta L\_{\mathrm{inst}} \le C$, the agency's cutoff clamps flat at $p^\ast\_{\mathrm{inst}} = 1$, meaning the institution *never* triggers preventive action under uncertainty at all.

Nothing in that deadlock reflects disagreement about rainfall physics. Improving weather satellites does not move $L\_{\mathrm{inst}}$ an inch, and $L\_{\mathrm{inst}}$ is no desk knob an official turns politely out of goodwill. Wherever institutional immunity shields planners from downstream ruin, systematic under-protection persists until collective governance closes the gap through binding accountability, contestation and veto power for affected communities, and protected frontline warning channels that bypass budget bottlenecks (principles grounded formally in [Chapter 20](20-legitimacy-and-institutions.md) and [Chapter 40](40-institution-incentive-metric.md)).

Seeing when an institution stalls under split ledgers still leaves one crucial check before we finish: knowing where even an honest cost–loss cutoff stops being the right tool.

### When the thesis stops holding

> **Where the model breaks in practice (Domain boundary):** "You cannot wait" governs all-or-nothing, irreversible stakes. When a choice works like a refundable ticket (most of the cost comes back if the storm misses), acting pays sooner and waiting makes sense only at lower probabilities than for a permanent bet.
>
> When you can test the waters with a small, reversible step while uncertainty spans the threshold, taking a partial precaution beats both locking in everything and waiting passively.
>
> Conversely, when acting *itself* locks in irreversible harm or freezes a bad rule against incoming facts, holding back or revising the rule beats rushing ahead unless standing still guarantees ruin.

> **Practice audit (no answer key):** Recall a time-sensitive precaution your team or community took or delayed before full facts arrived (**World**). What incomplete or delayed evidence shaped your assessed likelihood (**Archive**), and did the authority deciding whether to spend $C$ face the same exposure $L$ as the people standing downstream (**Institution**)?

This chapter's opening benchmark kept things deliberately calm by treating potential loss $L$ as a single fixed number known ahead of time. Real hazards refuse to stay that tidy, which leads straight to our next test.

## Bridge

Once a storm arrives, harm rarely lands at a polite, predictable number. Instead, two forces pull plans apart: **dispersion** (how widely outcomes scatter around the middle instead of clustering neatly near it) and **convexity** (harm that curves sharply upward, turning a double hit into far more than double the damage). [The Average Is Not the Story](02-the-average-is-not-the-story.md) unpacks how spread and upward-curving losses break decisions built around tidy mean outcomes.
