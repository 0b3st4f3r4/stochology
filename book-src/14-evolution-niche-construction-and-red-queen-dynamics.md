# Evolution, Niche Construction, and Red Queen Dynamics

<figure class="stoch-figure stoch-logo-figure">
  <svg xmlns="http://www.w3.org/2000/svg" width="800" height="132" viewBox="0 0 800 132" fill="none" role="img" aria-label="Stochology BOOK II · CH14 · Evolution, Niche Construction, and Red Queen Dynamics">
  <defs>
    <linearGradient id="bk2-ch14-bar" x1="2" y1="78" x2="498" y2="78" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#3730a3"/>
      <stop offset="52%" stop-color="#96adff"/>
      <stop offset="100%" stop-color="#3730a3" stop-opacity="0.28"/>
    </linearGradient>
    <radialGradient id="bk2-ch14-glow" cx="50%" cy="50%" r="52%">
      <stop offset="0%" stop-color="#96adff" stop-opacity="0.46"/>
      <stop offset="55%" stop-color="#e7e6f7" stop-opacity="0.34"/>
      <stop offset="100%" stop-color="#3730a3" stop-opacity="0"/>
    </radialGradient>
    <linearGradient id="bk2-ch14-ridge" x1="18" y1="92" x2="110" y2="34" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#e7e6f7" stop-opacity="0.9"/>
      <stop offset="52%" stop-color="#96adff" stop-opacity="0.55"/>
      <stop offset="100%" stop-color="#3730a3" stop-opacity="0.26"/>
    </linearGradient>
    <radialGradient id="bk2-ch14-core" cx="38%" cy="35%" r="65%">
      <stop offset="0%" stop-color="#e7e6f7"/>
      <stop offset="100%" stop-color="#96adff"/>
    </radialGradient>
  </defs>
  <g>
    <circle cx="64" cy="66" r="50" fill="url(#bk2-ch14-glow)"/>
    <circle cx="64" cy="66" r="42" stroke="#3730a3" stroke-width="1.2" stroke-dasharray="3 3" stroke-opacity="0.44"/>
    <path d="M 18 90 C 28 90, 32 52, 44 52 C 55 52, 57 76, 65 76 C 74 76, 78 36, 90 36 C 99 36, 104 90, 110 90 Z" fill="url(#bk2-ch14-ridge)" stroke="#3730a3" stroke-width="1.8" stroke-linejoin="round"/>
    <path d="M 38 40 A 28 24 0 0 1 88 38" stroke="#3730a3" stroke-width="1.7" stroke-linecap="round" fill="none"/>
    <path d="M 83 32.5 L 91 38 L 83 41.5" stroke="#3730a3" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" fill="none"/>
    <path d="M 90 88 A 28 20 0 0 1 38 86" stroke="#96adff" stroke-width="1.7" stroke-linecap="round" fill="none"/>
    <path d="M 43 92 L 35 86 L 43 82.5" stroke="#96adff" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" fill="none"/>
    <path d="M 44 52 C 52 54, 58 68, 65 76 C 72 68, 78 46, 90 36" stroke="#3730a3" stroke-width="1.4" stroke-dasharray="3 2.5" fill="none"/>
    <circle cx="44" cy="52" r="5.2" fill="#e7e6f7" stroke="#3730a3" stroke-width="1.8"/>
    <circle cx="44" cy="52" r="1.9" fill="#3730a3"/>
    <circle cx="65" cy="76" r="4.8" fill="#96adff" stroke="#3730a3" stroke-width="1.6"/>
    <circle cx="90" cy="36" r="6.4" fill="url(#bk2-ch14-core)" stroke="#3730a3" stroke-width="2.2"/>
    <circle cx="90" cy="36" r="2.3" fill="#3730a3"/>
  </g>
  <g transform="translate(148, 0)">
    <text x="2" y="27" fill="#3730a3" font-family="ui-monospace, 'Cascadia Code', monospace" font-size="10.5" font-weight="700" letter-spacing="1.2">BOOK II · TERRAIN &amp; RUIN</text>
    <text x="498" y="27" text-anchor="end" fill="var(--logo-meta, #475569)" font-family="ui-monospace, 'Cascadia Code', monospace" font-size="10.5" font-weight="700" letter-spacing="1.0">CH14 · EVOLUTION</text>
    <text x="0" y="59" fill="var(--logo-ink, #0f172a)" font-family="system-ui, -apple-system, 'Segoe UI', Roboto, sans-serif" font-size="18.1" font-weight="800" letter-spacing="0.4">EVOLUTION, NICHE CONSTRUCTION, AND RED QUEEN DYNAMICS</text>
    <line x1="2" y1="78" x2="392" y2="78" stroke="url(#bk2-ch14-bar)" stroke-width="1.8"/>
    <circle cx="408" cy="78" r="6.2" stroke="#96adff" stroke-width="1.6" stroke-dasharray="2.2 1.6"/>
    <circle cx="408" cy="78" r="3.8" fill="#e7e6f7" stroke="#3730a3" stroke-width="1.8"/>
    <circle cx="426" cy="78" r="2.2" fill="#96adff"/>
    <circle cx="442" cy="78" r="2.2" fill="#96adff"/>
    <circle cx="458" cy="78" r="3.8" fill="#e7e6f7" stroke="#3730a3" stroke-width="1.8"/>
    <circle cx="476" cy="78" r="2.2" fill="#96adff"/>
    <circle cx="492" cy="78" r="3.8" fill="#3730a3"/>
    <text x="2" y="104" fill="var(--logo-meta, #475569)" font-family="ui-monospace, 'Cascadia Code', monospace" font-size="10.3" font-weight="600" letter-spacing="0.5">DARWIN &amp; FISHER · VAN VALEN · DAWKINS &amp; KREBS · WADDINGTON &amp; TURING</text>
  </g>
  </svg>
</figure>

> Strategy never walks across fixed marble; it walks across a living membrane that pushes back, breeds counter-moves, and forgets yesterday's summit the moment an actor reaches it. Whenever organisms, pathogens, or rival organizations sort variants against each other, adaptation ceases to guarantee progress: fierce selection can spend vast effort merely to avoid losing ground, while rewarding a narrow proxy silently strips the buffers that keep the lineage alive.

Step into three worlds that seem unrelated until you listen to the clock ticking beneath them. In a hospital ward, a doctor gives a broad antibiotic to wipe out a dangerous infection. The fever drops and the plate clears. Inside the patient's gut and across the ward floor, rare mutant bacteria carrying protective traits suddenly inherit empty space freed of rivals. Treatment did more than clear a germ. It rewrote the rules of survival on the spot.

Move outward into a forest or coral reef. Predators evolve keener eyes, sharper claws, and faster strikes. Prey evolve mottled coats, toxic skins, and hair-trigger escapes (Dawkins & Krebs 1979). Across fossil records spanning millions of years, lineage death rates stay oddly flat with age instead of climbing gently toward safety (Van Valen 1973). Every win by one species makes life harder for the species eating it, hosting it, or competing beside it.

Now walk into a ministry, trading floor, or military staff room. A playbook forged in last season's victory hardens into rigid doctrine, backed by annual scores and copied across every branch (Clausewitz 1976 [1832]; Boyd 2018 [1976, 1986]). Rivals read that same playbook, exploit its stiff joints, and step around its bets. Worse, units paid to hit calm-year numbers quietly trim spare capacity, dissenting scouts, and slow field checks until the whole agency fits a world that already vanished.

Book II covered bounds, curvature, heavy tails, entropy, non-ergodic ruin, coupled cascades, and buffers. This closing chapter adds the last layer of physics: **evolutionary feedback**. Does your forecast model sit on calm marble, or on living ground? Across dead marble, mapping helps because the hill holds still. On living ground, every move shifts the mix of players, tilts selective pressure, and breeds fresh counter-moves.

## 1. Selection, Variance, and Neutral Drift: Sorting Without a Designer

Charles Darwin showed that sharp design needs no planner and no blueprint (Darwin 1859). Selection acts like an automatic sieve whenever three facts hold together:

1. **Variation.** Units in a crowd differ in traits, builds, or habits.
2. **Differential fitness.** Variants leave unequal counts of surviving heirs in their shared world.
3. **Heritability.** Traits pass from parent to heir via genes, coaching, habit, or manuals.

Wherever all three meet, the crowd shifts on its own. That holds for microbes in a dish, crops on a terrace, and clinics ranked on a league chart.

George Price packed one full generation of math into a tiny covariance rule (Price 1970). Any shift in mean trait splits cleanly in two. **Selection** tracks covariance between trait and reproductive weight, pulling the average toward favored traits. **Transmission** averages how far heirs drift from parents through mutation, sloppy copying, regression to the mean, or shifting weather. Check four symmetric units copied with zero error ($\Delta z\_i = 0$):

| Unit $i$ | Trait $z\_i$ | Weight $w\_i$ | Copying Shift $\Delta z\_i$ | Weighted Offspring Trait $w\_i z\_i'$ |
| :---: | :---: | :---: | :---: | :---: |
| 1 | $\bar{z} - \delta\_z$ | $\bar{w} - \delta\_w$ | $0$ | $(\bar{w} - \delta\_w)(\bar{z} - \delta\_z)$ |
| 2 | $\bar{z} - \delta\_z$ | $\bar{w} - \delta\_w$ | $0$ | $(\bar{w} - \delta\_w)(\bar{z} - \delta\_z)$ |
| 3 | $\bar{z} + \delta\_z$ | $\bar{w} + \delta\_w$ | $0$ | $(\bar{w} + \delta\_w)(\bar{z} + \delta\_z)$ |
| 4 | $\bar{z} + \delta\_z$ | $\bar{w} + \delta\_w$ | $0$ | $(\bar{w} + \delta\_w)(\bar{z} + \delta\_z)$ |

Low trait pairs with low weight, and high trait pairs with high weight. After one round, the mean climbs by $\delta\_w \delta\_z / \bar{w}$, matching covariance over mean weight (Price 1970). Strip out spread or link to weight, and first-moment selection stops dead, no matter how fierce the contest feels.

Set the trait equal to fitness itself, and Ronald Fisher's **Fundamental Theorem of Natural Selection** snaps into focus (Fisher 1930). People misquote Fisher as promising endless upward march. He proved something tighter. Split fitness variance into copyable additive genes, gene-interaction quirks, and lucky weather. With the world held steady, **only copyable additive variance in fitness** converts into lasting gain across generations (Fisher 1930). Give two surgical teams identical checklists while one draws mild cases in a lucky quarter. Crown the lucky team and teach its habits without its luck, and the promised jump washes straight out.

Jay Lush turned that split into the farm **breeder's equation**: next-round gain equals narrow-sense heritability times the parent selection gap (Lush 1937). A trap hides inside hard selection. Chase one trait too long and you burn up additive spread while noise stays flat. Heritability slides toward zero, and progress stalls (Lush 1937). Forecasts that draw a straight line upward off early wins slam into exhausted variance every time.

Evolution fools observers the opposite way too: **drift wears adaptation's coat**. Motoo Kimura's neutral theory showed that many DNA shifts neither help nor hurt (Kimura 1968). Inside finite crowds, luck pushes neutral variants either to extinction or to total **fixation**. Keep two denominators strictly apart. One new neutral gene in a diploid group of size $N$ starts as one copy among $2N$ and fixes with odds $1/(2N)$. Multiply by fresh mutations per round, $2N$ copies times mutation rate $\mu$, and population size cancels cleanly: neutral swaps tick along at rate $\mu$ itself (Kimura 1968).

Swing size from round to round, by contrast, obeys **variance effective size** $N\_e$. Bottlenecks or lopsided reproduction shrink $N\_e$ sharply. Inside small boards or tight offices, turnover breeds Kimura drift's cousin. Random slogans, odd rituals, and defensive habits lock in by pure chance, then newcomers revere them as ancient wisdom.

## 2. Rugged Landscapes, Bet-Hedging, and Developmental Canalization

Picking one trait looks simple until traits pull on each other. Sewall Wright drew fitness as a **rugged landscape** of peaks split by deep valleys (Wright 1932). Blind uphill steps spring two traps. First comes **local-optimum entrapment**: parked on a small hill, selection punishes every step down needed to cross toward a higher ridge. Second come **pleiotropic trade-offs**: one gene or habit tweaks several traits at once, so boosting one visible metric quietly weakens repair, immunity, or lifespan elsewhere (Wright 1932).

Swinging weather sharpens those trade-offs. As [Non-Ergodicity and the Absorbing Barrier](11-non-ergodicity-and-the-absorbing-barrier.md) proved, long-run survival multiplies season by season instead of averaging (Peters 2019). Gain a set share in fat years and drop that same share in lean years, and mean factor reads flat while every cycle shrinks your lineage. Worse, one zero-survival year ends the line forever.

How does life answer multiplicative ruin? With **bet-hedging** (Seger & Brockmann 1987). Desert annuals hold back part of each seed crop instead of sprouting every seed after one tempting rain. Dormant seeds lower peak yield in lush wet years. In return, they cut variance across generations so one false-start drought cannot wipe out the whole line (Seger & Brockmann 1987). Like Chapter 13's physical buffers, trimming calm-year peak buys endurance across rough clocks.

Inside one lifetime, bodies add a cushion between genes and shocks. Conrad Waddington named it **canalization**: developmental buffering that steers embryos toward steady form despite minor gene glitches or heat bumps (Waddington 1957). His famous **epigenetic landscape** pictured a marble rolling down forked valleys into cell fates, though he warned readers it was a diagram, not a real energy hill (Waddington 1957). Steep walls soak up routine jolts inside a lifetime while selection reshapes the valley floors slowly over ages.

That cushion hides cryptic variation until big shocks break it open. In lab fruit flies, damping the chaperone protein Hsp90 suddenly released hidden body forms in a single round. It works like a hidden capacitor, storing diversity during calm spells and revealing it under stress (Rutherford & Lindquist 1998). What looks utterly uniform inside a buffered group may pack deep hidden variants waiting for one cracked guard.

One more riddle completes the sketch: how do stripes, spots, and zones spring from flat soup with no central draftsman? In 1952, Alan Turing proved simple chemistry breaks symmetry on its own (Turing 1952). Pair a short-range **activator** that feeds itself with a faster **inhibitor** that spreads out to hold neighbors back. Even when the mixed state resists uniform bumps, uneven diffusion excites fixed wave lengths and paints stripes, spots, and patches straight from local rules (Turing 1952). Patchy terrain needs no master plan. Unequal spreading speeds build it from scratch.

## 3. Niche Construction, the Red Queen, and Asymmetric Arms Races

Schoolbook charts often paint nature as a fixed stage: rain falls, hills stand still, and creatures simply fit. Darwin knew better. Selection works inside tangled **conditions of life** built by neighbors as much as by stone or frost. Any shift in one lineage alters the world facing its partners (Darwin 1859; Van Valen 1973). That two-way loop is **niche construction**. Living groups rebuild habitats, flows, and rivals that push right back on their own heirs.

Humans run niche construction at planetary scale, for good or ruin. Remember Chapter 13's farms and stores. Bali's *subak* temples shaped volcanic slopes into terraced basins whose shared fallow timing starved rice pests (Lansing 2007 [1991]). Andean towns linked multi-altitude plots to breezy *qollqa* stone granaries so one frost never wiped out a region (Murra 1975). Flip that coin: monoculture, over-pumping, and sloppy drug dumps build degraded niches ripe for blight and resistant germs.

Once partners bend each other's terrain together, Fisher's fixed-backdrop gain collapses. Leigh Van Valen read fossil death curves as a law of constant extinction. He named it the **Red Queen hypothesis**, after Lewis Carroll's queen running flat out just to stay put (Van Valen 1973). Why don't millions of years of sharp selection drive extinction toward zero? Because every upgrade in a predator, germ, or rival lowers the ground beneath everyone tied to it (Van Valen 1973). Selection lifts fitness against *yesterday's* world, while rivals pull that world down at matching speed.

Richard Dawkins and John Krebs mapped these **arms races** and pinned down their sharp tilt: the **life-dinner principle** (Dawkins & Krebs 1979). When a fox chases a rabbit, both spend energy on speed and nerves. Yet stakes split brutally. Miss, and the fox loses one meal. Miss, and the rabbit loses its life and every heir to come (Dawkins & Krebs 1979). Selection pushes far harder on existential defense than on casual attack, tilting effort and capture odds toward the cornered party.

Disease ecology bends human wars far past raw cannon counts. J. R. McNeill traced how yellow fever carried by *Aedes aegypti* flipped imperial fights in the Greater Caribbean, cutting down non-immune European armies while sparing acclimated local defenders (McNeill 2010). Count guns and gold alone, and you miss the living battlefield writing the verdict.

| Evolutionary Regime | Environment Assumption | Primary Failure Mechanism | Strategic Analogy |
| :--- | :--- | :--- | :--- |
| Static selection (Darwin 1859; Fisher 1930) | Fixed external fitness surface | Local-optimum entrapment; depleted additive variance (Lush 1937) | Optimizing a static process until variance runs dry and disruption hits |
| Neutral drift (Kimura 1968) | Zero selective gap across variants | Random fixation of arbitrary quirks via small effective size | Committee turnover locking arbitrary rituals into sacred doctrine |
| Red Queen coevolution (Van Valen 1973) | Moving biotic target deteriorating continuously | Running at full throttle merely to avoid declining viability | Competing firms or states spending rising budgets just to hold share |
| Asymmetric arms race (Dawkins & Krebs 1979) | Unequal stakes and coupled counter-adaptation | Existential defender out-adapting casual or overextended attacker | Asymmetric conflict where survival stakes eclipse expeditionary goals |

## 4. Antimicrobial Resistance, Immune Evasion, and Living Battlefields

Nowhere do niche construction, Red Queen races, and life-dinner stakes show sharper teeth than in a sick ward. An antibiotic cures one patient while acting as a fierce sieve across an entire microbial ecosystem.

Picture a mixed crowd of bacteria coating a wound, lung, or sink drain. Most cells fall to the drug. Rare mutants carry shields, often at a slight upkeep cost in calm times. Drop the drug in, and soft rivals vanish, clearing food and room. Fitness swings straight toward the shielded few. Cut a course short, flood broad drugs onto vague coughs, or spill sub-lethal traces into drains and farms, and we build an incubator tuned to breed resistant germs. Stop the drug later, and no magic rewind turns back the clock once resistant clones own the niche.

Viruses and hosts run that chase on the exact **same clock**. Viral phylodynamics ties gene mutation straight into outbreak spread, stamping immunity, contact webs, and selection into branching viral trees (Volz, Koelle, & Bedford 2013). As crowds build antibodies against today's dominant strain, odds swing toward variants wearing a fresh mask. Nobody keeps the throne for long. Yesterday's shield sculpts tomorrow's escape.

Inside one body, immune cells walk a razor wire between keen sight and calm restraint. Rare foreign scraps hide among vast crowds of look-alike self pieces. John Hopfield and Jacques Ninio uncovered **kinetic proofreading**: spending free energy to run ligands through one-way checkpoints turns tiny binding gaps into crisp calls (Hopfield 1974; Ninio 1975). Timothy McKeithan traced that filter inside T-cell receptors. Grégoire Altan-Bonnet and Ronald Germain then showed how feedback loops tune its dial inside crowded self tissue (McKeithan 1995; Altan-Bonnet & Germain 2005).

Yet trigger-happy defense breeds its own fatal trap in autoimmunity, because killing too eagerly chews up your own organs. Healthy immunity therefore pairs sharp spotting with built-in self-tolerance. Shimon Sakaguchi and colleagues proved regulatory T cells exist from the start and must stand on guard *early* to block autoimmune wreck (Sakaguchi et al. 1995). Waiting until tissue burns fails. Thymic self-display stays patchy and random too, forcing deletion and braking loops to catch leftovers (Malchow et al. 2016). Read beside Canguilhem, immunity lives normativity in miniature: health survives inside one narrow lane between unchecked germs and self-inflicted war (Canguilhem 1943/1966).

Drug stewardship echoes Chapter 13's buffers to the letter. Firing top-gun broad antibiotics at every uncertain fever mirrors fishing a peak stock on flat quotas. Short-term calm burns the ecological buffer guarding future patients. Keeping drugs sharp treats microbial sensitivity as a shared commons: narrow targets, fast tests before escalation, and multi-layer hygiene instead of praying one silver bullet lasts forever.

## 5. When Selection Eats the Mission: Strategic Doctrine Drift and Reactive Landscapes

Everything inside microbes and fossil beds steps straight into boardrooms, courts, and armies across Books III through V. Human institutions are not bystanders to sorting. They *are* selection arenas driven by budgets, promotions, grants, votes, and survival.

What happens when an agency pays people for one neat proxy while leaving deep safety unpriced? Sorting eats the mission alive. Charles Goodhart warned that a measure breaks once turned into a target (Goodhart 1975). Donald Campbell tracked how high-stakes scores warp the very work they gauge (Campbell 1979). Marilyn Strathern boiled audit culture down to one line: once a measure becomes a target, it stops being a good measure (Strathern 1997). Steven Kerr cataloged bosses rewarding one behavior while begging for another (Kerr 1975). Price's covariance rule hands you the cold gear. Whenever unpriced slack covaries negatively with pay weights without offsetting training, mean resilience falls every round automatically, even among good-hearted staff (Price 1970).

Metascience catches that drift in broad daylight. Paul Smaldino and Richard McElreath logged stubbornly weak statistical power, examined in detail in [Chapter 19](19-underdetermination-partial-identification-and-severe-tests.md). Their evolutionary model showed that rewarding paper count steadily erodes rigor even with high replication rates (Smaldino & McElreath 2016). Extra checks alone never stop decay while winners still get paid for volume over care.

Calm-year competition strips physical buffers by the exact same replicator math. Suppose careful outfits pay upkeep for spare reserves, cross-trained crews, and local variety, while thin rivals skip upkeep and bet on clear skies or bailouts (Ashby 1956, 1958; Kornai 1986). Without a real, non-refundable surcharge erasing that upkeep gap, thin rivals grow faster every quiet year. Careful share shrinks exponentially in log-odds, dropping below safety floors *before* the first rare storm even lands. Private virtue alone cannot win that calm-year race. In Elinor Ostrom's layered institutional frame, collective and constitutional rules above the contenders must change the payoff (Ostrom 1990, 2010).

Reactive rivals finish the bridge into Books III through V via **doctrine drift**. Under daily deadline heat, agencies edge past written safety walls, what Jens Rasmussen mapped as drift toward the danger edge (Rasmussen 1997). Diane Vaughan traced that same slide inside NASA as **normalization of deviance**. Minor anomalies that stay quiet get relabeled as fine background noise until warning signs look normal inside agency files (Vaughan 1996). Meanwhile, public forecasts, credit scores, and battle plans act as **performative moves** that bend the very crowd they try to read, turning frozen calibration blind (Perdomo et al. 2020).

Classical strategists all state one law for Red Queen ground: Sunzi urged shaping like water, and Clausewitz stressed that war meets a living rival who pushes back (Griffith 1963; Clausewitz 1976 [1832]). John Boyd traced the same spiral of tearing down and rebuilding frames (Boyd 2018 [1976, 1986]). Freeze yesterday's winning script into stone, and rivals will carve it apart once they map your beat.

### Domain Boundary: Evolution Supplies Zero Moral Warrant

Before Book II closes, nail one firm ethical boundary to the wall. Seeing sorting at work in firms, germs, and scripts lends **zero moral license** to cruelty, neglect, or raw market Darwinism. Georges Canguilhem warned that biological norms never reduce justice or public duty to survival of the strongest (Canguilhem 1943/1966). Letting thinly buffered towns fall under slogans of "natural efficiency" commits a plain blunder. It treats blind sorting under bad rules as a moral reason to ditch the rules.

Speedy adaptation never rescues missing truth or empty tanks either. Under Stochology's rule, **the minimum is not a weighted sum** (Leontief 1941). Nimble pivoting without an honest archive merely speeds confident error. Fierce rivalry without physical reserves sprints straight into ruin. Clever tactics without accountable rules slide straight into capture. Nature hands strategy zero promise of progress: only bent ground, one-way clocks, finite cushions, and living pushback waiting in every book ahead.

## Formal Note

*Symbolic derivations of replicator dynamics, simplex invariance, and discrete Fisher identities; notation matches [Appendix A](appendix-a-mathematics.md) and [Appendix E](appendix-e-lexicon.md).*

### 1. Replicator Equation, Simplex Invariance, and Discrete Fisher Identity

Consider $n \ge 2$ replicating types with frequency vector $x = (x\_1, \dots, x\_n)$ on the probability simplex $\Delta^{n-1} = \lbrace x \in \mathbb{R}\_{\ge 0}^n : \sum\_{i=1}^n x\_i = 1 \rbrace$ and continuous per-capita growth payoffs (Malthusian fitnesses) $f\_i(x, t)$. Population mean payoff is $\bar{f}(x, t) := \sum\_{i=1}^n x\_i f\_i(x, t)$, and the **replicator equation** reads:

$$\dot{x}\_i = x\_i \bigl(f\_i(x, t) - \bar{f}(x, t)\bigr), \qquad i = 1, \dots, n.$$

Summing across all types verifies **simplex invariance** (total share stays conserved at unity):

$$\sum\_{i=1}^n \dot{x}\_i = \sum\_{i=1}^n x\_i f\_i(x, t) - \bar{f}(x, t)\sum\_{i=1}^n x\_i = \bar{f}(x, t) - \bar{f}(x, t) = 0,$$

while every boundary face $x\_i = 0$ is invariant because $\dot{x}\_i = 0$ whenever $x\_i = 0$.

In **discrete generations** with exact clonal copying ($\Delta z\_i = 0$), positive fitness weights $w\_i > 0$, and mean weight $\bar{w} = \sum\_i x\_i w\_i > 0$, selection updates frequencies by $x\_i' = x\_i w\_i / \bar{w}$. Mean fitness changes by:

$$\bar{w}' - \bar{w} = \sum\_{i=1}^n \frac{x\_i w\_i^2}{\bar{w}} - \bar{w} = \frac{1}{\bar{w}}\sum\_{i=1}^n x\_i (w\_i - \bar{w})^2 = \frac{\mathrm{Var}\_x(w)}{\bar{w}} \ge 0.$$

This recovers Price's (1970) covariance equation $\Delta \bar{z} = \frac{1}{\bar{w}}\mathrm{Cov}(w, z) + \frac{1}{\bar{w}}\mathbb{E}[w \Delta z]$ specialized to $z = w$ with zero copying bias ($\mathbb{E}[w \Delta w] = 0$). Under diploid sexual reproduction with non-additive interactions and environmental noise, only the additive genetic variance component $V\_A(w)$ yields durable generational gain when the environment remains fixed (Fisher 1930).

### 2. Fisher's Mean-Fitness Derivative Versus Red Queen Drag

Return to continuous time and write $w\_i(t)$ for Malthusian type fitness with mean $\bar{w}(t) = \sum\_{i=1}^n x\_i(t) w\_i(t)$ under $\dot{x}\_i = x\_i(w\_i - \bar{w})$. Differentiating $\bar{w}(t)$ directly yields:

$$\frac{d\bar{w}}{dt} = \sum\_{i=1}^n \dot{x}\_i w\_i + \sum\_{i=1}^n x\_i \frac{\partial w\_i}{\partial t} = \sum\_{i=1}^n x\_i (w\_i - \bar{w}) w\_i + \overline{\frac{\partial w}{\partial t}}.$$

Because $\sum\_i x\_i (w\_i - \bar{w}) \bar{w} = 0$, the first sum equals population fitness variance exactly:

$$\frac{d\bar{w}}{dt} = \mathrm{Var}\_x(w) + \overline{\frac{\partial w}{\partial t}}.$$

Two regimes separate immediately:

- **Fixed payoffs ($\partial w\_i / \partial t = 0$):** $\frac{d\bar{w}}{dt} = \mathrm{Var}\_x(w) \ge 0$, reproducing the continuous-time Fisher-style ascent, vanishing only when all surviving types share equal fitness.
- **Red Queen deterioration ($\overline{\partial w / \partial t} < 0$):** Whenever biotic or environmental deterioration matches or outpaces selection variance ($\overline{\partial w / \partial t} \le -\mathrm{Var}\_x(w)$), mean fitness stagnates or declines *despite* relentless positive variance and intense selection (Van Valen 1973).

When payoffs depend endogenously on population state $f\_i(x, t)$, the chain rule expands the environmental term into $\overline{\partial f / \partial t} + \mathbb{E}\_x[\nabla\_x f \cdot \dot{x}]$. For linear matrix games $f(x) = A x$:

$$\frac{d\bar{f}}{dt} = \mathrm{Var}\_x(f) + x^\top A \dot{x},$$

which doubles to $2\\,\mathrm{Var}\_x(f)$ when $A = A^\top$ is symmetric, yet vanishes *identically* ($\frac{d\bar{f}}{dt} = 0$) in any two-type zero-sum antisymmetric game ($a\_{11} = a\_{22} = 0$, $a\_{21} = -a\_{12}$) even while $\mathrm{Var}\_x(f) > 0$.

A classic two-population host-parasite **matching-alleles** model exhibits eternal Red Queen cycling without convergence. Let $p\_h \in (0, 1)$ denote host allele frequency, $q\_p \in (0, 1)$ parasite allele frequency, and $s\_h, s\_p > 0$ positive selection strengths:

$$\dot{p}\_h = -2 s\_h\\, p\_h(1 - p\_h)(2 q\_p - 1), \qquad \dot{q}\_p = 2 s\_p\\, q\_p(1 - q\_p)(2 p\_h - 1).$$

Direct differentiation verifies that $\mathcal{C}\_{\mathrm{RQ}}(p\_h, q\_p) := s\_p \ln\bigl[p\_h(1 - p\_h)\bigr] + s\_h \ln\bigl[q\_p(1 - q\_p)\bigr]$ is an **exact conserved quantity** ($\dot{\mathcal{C}}\_{\mathrm{RQ}} = 0$, written $\mathcal{C}\_{\mathrm{RQ}}$ to stay distinct from Shannon entropy $H(\cdot)$ and mechanical Hamiltonian $H$). Linearizing around the interior equilibrium $(p\_h, q\_p) = (1/2, 1/2)$ produces Jacobian:

$$J\_{\mathrm{RQ}} = \begin{pmatrix} 0 & -s\_h \\\\ s\_p & 0 \end{pmatrix},$$

with purely imaginary eigenvalues $\pm i\sqrt{s\_h s\_p}$. Because purely imaginary eigenvalues alone do not guarantee closed orbits in a nonlinear flow, nonlinear orbital closure is certified by the exact conserved integral $\mathcal{C}\_{\mathrm{RQ}}$, which attains its strict global maximum at $(1/2, 1/2)$ with strictly negative-definite Hessian $\mathrm{diag}(-8 s\_p, -8 s\_h)$ (and diverges to $-\infty$ on the boundary of $(0, 1)^2$): every non-equilibrium level set forms a compact closed coevolutionary orbit, yielding perpetual chase with zero net progress.

### 3. Life-Dinner Asymmetric Selection-Pressure Ratio

To formalize Dawkins and Krebs's (1979) life-dinner asymmetry in minimal closed form, let prey invest adaptation effort $u \ge 0$ and predator invest $v \ge 0$ at common convex quadratic adaptation cost $\frac{1}{2}\kappa\_{\mathrm{inv}} u^2$ and $\frac{1}{2}\kappa\_{\mathrm{inv}} v^2$ ($\kappa\_{\mathrm{inv}} > 0$). Let capture probability respond locally linearly around baseline $p\_0 \in (0, 1)$ with sensitivity $a\_{\mathrm{cap}} > 0$: $P\_{\mathrm{cap}}(u, v) = p\_0 + a\_{\mathrm{cap}}(v - u)$. Denote the prey's existential loss (remaining lifetime reproductive value) by $\Pi\_{\mathrm{life}} > 0$ and the predator's single-meal gain by $\Pi\_{\mathrm{dinner}} > 0$, with $\Pi\_{\mathrm{life}} > \Pi\_{\mathrm{dinner}}$:

$$W\_{\mathrm{prey}}(u, v) = -\Pi\_{\mathrm{life}} P\_{\mathrm{cap}}(u, v) - \frac{1}{2}\kappa\_{\mathrm{inv}} u^2, \qquad W\_{\mathrm{pred}}(u, v) = \Pi\_{\mathrm{dinner}} P\_{\mathrm{cap}}(u, v) - \frac{1}{2}\kappa\_{\mathrm{inv}} v^2.$$

Second derivatives equal $-\kappa\_{\mathrm{inv}} < 0$ strictly, yielding the unique interior Nash equilibrium in dominant strategies:

$$u^\ast = \frac{a\_{\mathrm{cap}} \Pi\_{\mathrm{life}}}{\kappa\_{\mathrm{inv}}}, \qquad v^\ast = \frac{a\_{\mathrm{cap}} \Pi\_{\mathrm{dinner}}}{\kappa\_{\mathrm{inv}}}, \qquad \frac{u^\ast}{v^\ast} = \frac{\Pi\_{\mathrm{life}}}{\Pi\_{\mathrm{dinner}}} > 1.$$

This dominant-strategy equilibrium holds strictly on the interior linear domain $0 < p\_0 + a\_{\mathrm{cap}}(v - u) < 1$ (rather than solely at the equilibrium point itself, so that the marginal trade-off $a\_{\mathrm{cap}}$ remains active against deviations; outside this strip, probability clips at zero or one). Evaluated there, the asymmetric stakes shift capture probability strictly downward by $\Delta P\_{\mathrm{cap}} = a\_{\mathrm{cap}}(v^\ast - u^\ast) = -a\_{\mathrm{cap}}^2(\Pi\_{\mathrm{life}} - \Pi\_{\mathrm{dinner}})/\kappa\_{\mathrm{inv}} < 0$ (requiring $0 < p\_0 + \Delta P\_{\mathrm{cap}} < 1$). *Declared limit:* this static symmetric-cost model isolates stakes asymmetry; real arms races also reflect unequal encounter rates, population sizes, generation times, and pleiotropic genetic constraints (Dawkins & Krebs 1979).

### 4. Calm-Divestment Replicator Drift

Specialize the two-type replicator equation to competing prudent institutions (share $x \in (0, 1)$, paying continuous upkeep rate $c > 0$ plus fee $a\_R \ge 0$) against unbuffered rivals (share $1 - x$, paying fee $a\_T \ge 0$) sharing a common calm-period baseline growth rate $b\_0$. Their Malthusian payoffs are $f\_{\mathrm{prud}} = b\_0 - c - a\_R$ and $f\_{\mathrm{unbuf}} = b\_0 - a\_T$, giving payoff difference $f\_{\mathrm{prud}} - f\_{\mathrm{unbuf}} = (a\_T - a\_R) - c$. Writing net surcharge offset $q\_{\mathrm{net}} := a\_T - a\_R$ and net calm divestment temptation $\gamma\_{\mathrm{select}} := c - q\_{\mathrm{net}}$, the two-type replicator $\dot{x} = x(1 - x)(f\_{\mathrm{prud}} - f\_{\mathrm{unbuf}})$ turns curved share drift into a constant slope in log-odds:

$$\frac{d}{dt}\ln\\!\left(\frac{x}{1 - x}\right) = \frac{\dot{x}}{x(1 - x)} = f\_{\mathrm{prud}} - f\_{\mathrm{unbuf}} = q\_{\mathrm{net}} - c = -\gamma\_{\mathrm{select}}.$$

Whenever $\gamma\_{\mathrm{select}} > 0$ (calm upkeep exceeds net differential surcharge), prudent share crosses downward from initial $x\_0$ to warning floor $x\_1 \in (0, x\_0)$ in finite quiet time $t^\ast = \frac{1}{\gamma\_{\mathrm{select}}}\ln\\!\bigl(\frac{x\_0(1 - x\_1)}{x\_1(1 - x\_0)}\bigr)$, stripping institutional resilience before any crisis hits. Neutralizing calm erosion requires $q\_{\mathrm{net}} = c$; reversing it requires strictly $q\_{\mathrm{net}} > c$.

### 5. Turing Diffusion-Driven Instability

Finally, consider a two-species reaction-diffusion system $\partial\_t u = g\_1(u, v) + D\_1 \nabla^2 u$, $\partial\_t v = g\_2(u, v) + D\_2 \nabla^2 v$ with positive diffusivities $D\_1, D\_2 > 0$ around a homogeneous steady state whose reaction Jacobian is $A\_0 = \begin{pmatrix} a\_{11} & a\_{12} \\\\ a\_{21} & a\_{22} \end{pmatrix}$. Assume the well-mixed system is locally stable: $\mathrm{tr}(A\_0) = a\_{11} + a\_{22} < 0$ and $\det(A\_0) = a\_{11} a\_{22} - a\_{12} a\_{21} > 0$.

For a spatial Fourier mode with squared wavenumber $k^2 > 0$, the linearized Jacobian is $A(k^2) = A\_0 - k^2 \mathrm{diag}(D\_1, D\_2)$. Its trace $\mathrm{tr}\\,A(k^2) = \mathrm{tr}(A\_0) - (D\_1 + D\_2)k^2 < 0$ stays strictly negative everywhere, so diffusion can destabilize the uniform state *only* if $\det A(k^2) = D\_1 D\_2 (k^2)^2 - (D\_2 a\_{11} + D\_1 a\_{22})k^2 + \det(A\_0)$ dips below zero for some $k^2 > 0$. Minimizing over $k^2$ identifies the critical squared wavenumber:

$$k\_c^2 = \frac{D\_2 a\_{11} + D\_1 a\_{22}}{2 D\_1 D\_2}, \qquad \det A(k\_c^2) = \det(A\_0) - \frac{(D\_2 a\_{11} + D\_1 a\_{22})^2}{4 D\_1 D\_2}.$$

Turing (1952) pattern formation therefore requires both $D\_2 a\_{11} + D\_1 a\_{22} > 0$ (implying opposite signs of $a\_{11}$ and $a\_{22}$ and unequal diffusion rates, classically local self-activation $a\_{11} > 0$ paired with faster-diffusing inhibition $D\_2 > D\_1$) and the strict threshold:

$$D\_2 a\_{11} + D\_1 a\_{22} > 2\sqrt{D\_1 D\_2 \det(A\_0)}.$$

*Declared limit:* linear instability predicts which spatial wavelength begins to grow from small noise; final pattern amplitude and stability require nonlinear reaction saturation and domain boundary geometry. Across all models in this chapter, replicator, Red Queen, life-dinner, and Turing equations clarify dynamics rather than serving as ethical prescriptions or live decision dials.

## Bridge

We have completed the tour across the physical and mathematical terrain of uncertainty: possibility bounds, convexity and leverage, heavy tails, entropic maintenance bills, non-ergodic ruin, coupled cascades, finite-band buffers with living normativity, and coevolutionary landscapes that reshape themselves under pressure. Before stepping into the discipline of intelligence, evidence, and severe testing in Book III, [Book II: Conclusion](book-ii-conclusion.md) gathers all eight chapters of physical constraint into one coherent map showing why no amount of clever forecasting can override hard curvature, irreversible clocks, or living pushback.
