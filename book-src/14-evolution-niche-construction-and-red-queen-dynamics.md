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

Step inside three arenas that look unrelated until you listen to the clock running underneath them. In an acute hospital ward, a physician administers a broad-spectrum antibiotic to clear a dangerous bacterial infection. The fever drops and the culture plate clears, yet inside the patient's gut and across the ward floor, rare mutant bacteria carrying protective traits suddenly inherit empty real estate freed of competing microbes. Drug treatment did not merely remove a threat; it rewrote the selection environment on the spot.

Move outward into a forest or a coral reef. Predators evolve keener eyes, sharper claws, and faster ambush strikes; prey evolve cryptic coats, toxic skins, and hair-trigger escape reflexes (Dawkins & Krebs 1979). Across fossil lineages stretching over millions of years, paleontological survivorship curves show roughly constant extinction hazard with lineage age rather than steady climbing safety (Van Valen 1973). Every improvement achieved by one species acts as a deterioration in the biotic world experienced by the species depending on or fighting it.

Now walk into a ministry, trading desk, or military staff room. A playbook forged during last season's victory becomes mandatory doctrine, promoted by annual scorecards and copied across every branch (Clausewitz 1976 [1832]; Boyd 2018 [1976, 1986]). Yet rivals read the same playbook, exploit its predictable hinges, and steer around its fixed assumptions. Worse, internal units rewarded for matching calm-period targets quietly discard spare capacity, dissenting specialists, and slow field verification until the entire organization stands optimized for an environment that already evaporated.

Book II opened with bounds, curvature, heavy tails, entropy, non-ergodicity, cascading networks, and buffers. This closing chapter adds the final layer of physical reality: **evolutionary feedback**. In an inert terrain, learning improves your odds because the mountain holds still while you map it. On a living terrain, every intervention alters the population distribution, reshapes selective pressures, and generates novel counter-strategies.

## 1. Selection, Variance, and Neutral Drift: Sorting Without a Designer

Charles Darwin (1859) established that purposeful-looking adaptation requires neither conscious foresight nor an external blueprint. Selection operates as an automatic filter whenever three conditions hold simultaneously:

1. **Variation:** units within a population differ in traits, structures, or habits.
2. **Differential fitness:** variants leave different numbers of surviving descendants in their shared environment.
3. **Heritability:** traits pass forward from parent to descendant through genetics, imitation, teaching, or operating manuals.

Wherever those three ingredients meet, population composition shifts mechanically, whether the units are microbes in a petri dish, crops in a terraced valley, or regional clinics ranked on an annual league table.

George Price (1970) compressed the exact bookkeeping of one generational step into a clean covariance identity. Any shift in a population's mean trait splits into exactly two pieces: **selection** (the covariance between trait values and reproductive weights, pulling the average toward traits paired with higher weight) and **transmission** (the weight-averaged difference between descendants and their own parents, capturing mutation, imperfect copying, regression to the mean, or environmental shift). Verify that intuition on a tiny symmetric table of four units copied with zero error ($\Delta z\_i = 0$):

| Unit $i$ | Trait $z\_i$ | Weight $w\_i$ | Copying Shift $\Delta z\_i$ | Weighted Offspring Trait $w\_i z\_i'$ |
| :---: | :---: | :---: | :---: | :---: |
| 1 | $\bar{z} - \delta\_z$ | $\bar{w} - \delta\_w$ | $0$ | $(\bar{w} - \delta\_w)(\bar{z} - \delta\_z)$ |
| 2 | $\bar{z} - \delta\_z$ | $\bar{w} - \delta\_w$ | $0$ | $(\bar{w} - \delta\_w)(\bar{z} - \delta\_z)$ |
| 3 | $\bar{z} + \delta\_z$ | $\bar{w} + \delta\_w$ | $0$ | $(\bar{w} + \delta\_w)(\bar{z} + \delta\_z)$ |
| 4 | $\bar{z} + \delta\_z$ | $\bar{w} + \delta\_w$ | $0$ | $(\bar{w} + \delta\_w)(\bar{z} + \delta\_z)$ |

Here every unit below average on trait also sits below average on weight, while units above average pair high trait with high weight. Averaging across offspring moves the mean strictly upward by $\delta\_w \delta\_z / \bar{w}$, exactly matching covariance divided by mean weight (Price 1970). When a trait has zero spread across the population, or zero covariance with reproductive weights, first-moment selection stalls completely no matter how fierce the stakes look.

Setting the trait equal to fitness itself illuminates Ronald Fisher's (1930) **Fundamental Theorem of Natural Selection**. Read carelessly, Fisher is often misquoted as proving that populations grow steadily better in every respect forever. Fisher argued something far sharper and more conditional. Decompose individual fitness variation into three components: copyable additive genetic value, non-additive interactions among genes, and transient environmental luck. Holding the environment constant, **only the copyable additive variance in fitness** converts into durable evolutionary gain across generations (Fisher 1930). Suppose two surgical teams run identical checklists while one happens to draw easier cases during a lucky quarter. Ranking them crowns the lucky team, yet when trainees copy its routines without inheriting the lucky weather, the apparent jump washes out through negative transmission bias.

Jay Lush (1937) brought the same partitioning into breeding practice via the **breeder's equation**: next-generation trait gain equals narrow-sense heritability multiplied by the parental selection differential. Crucial fragility hides inside sustained selection. Pushing one chosen trait aggressively consumes useful additive variance; as heritable spread drains away while environmental noise persists, heritability slides toward zero and generational progress stalls (Lush 1937). Linear forecasts that extrapolate an early burst of selection gain indefinitely routinely collide with exhausted variance.

Change over time also misleads observers in the opposite direction: **drift masquerades as adaptation**. Motoo Kimura's (1968) neutral theory demonstrated that at the molecular level, many mutations confer neither advantage nor penalty. In finite populations, random sampling from generation to generation causes neutral variants either to vanish or to drift by pure luck into permanent **fixation**. Two distinct denominators govern neutral drift and must never be blurred: a single newly minted neutral variant in a diploid population of census size $N$ begins with one copy among $2N$ total copies and reaches fixation with probability $1/(2N)$. Multiply that probability by the inflow of new neutral mutations per generation ($2N$ copies times mutation rate $\mu$), and population size cancels identically, yielding a neutral substitution pace equal to the mutation rate itself (Kimura 1968). By contrast, the magnitude of random frequency swings from one generation to the next is controlled by **variance effective population size** $N\_e$, which shrinks whenever bottlenecks or skewed reproduction concentrate ancestry into a few lineages. Inside small organizations or tight-knit committees, routine turnover generates the institutional cousin of Kimura drift: arbitrary slogans, quirks, and defensive habits lock into place purely through sampling luck, then get revered by newcomers as hard-won strategic wisdom.

## 2. Rugged Landscapes, Bet-Hedging, and Developmental Canalization

Selecting one trait at a time sounds straightforward until you map fitness across interacting traits. Sewall Wright (1932) pictured populations moving across rugged **fitness landscapes** marked by multiple peaks separated by deep valleys. Blind local hill-climbing suffers two structural traps. First, **local-optimum entrapment**: a population perched atop a modest hill cannot cross a lower-fitness valley to reach a much higher ridge nearby, because selection punishes every intermediate step downward. Second, **pleiotropic trade-offs**: single genes or routines affect multiple traits simultaneously, so pushing peak output on one visible dimension quietly degrades immunity, repair, or lifespan along another hidden dimension (Wright 1932).

Time compounds those trade-offs whenever environments swing. As explored in [Non-Ergodicity and the Absorbing Barrier](11-non-ergodicity-and-the-absorbing-barrier.md), survival across consecutive seasons multiplies year-by-year factors rather than averaging them (Peters 2019). A boom-bust routine that gains a fixed fraction in calm years and loses the same fraction in harsh years achieves a flat arithmetic average of unity, yet multiplying both halves shrinks the lineage every single cycle. Worse, a single zero-survival wipeout ends the lineage permanently regardless of how spectacular previous calm years looked.

Evolution answers multiplicative tail risk with **bet-hedging** (Seger & Brockmann 1987). Desert annual plants illustrate the logic vividly: rather than germinating every seed after the first promising rainfall, they leave a fraction dormant in the soil. Holding seeds back sacrifices peak growth in generous wet years, reducing variance across generations so one false-start drought cannot extinguish the entire lineage (Seger & Brockmann 1987). Notice the direct parallel to Chapter 13's physical buffers: sacrificing peak calm-weather arithmetic yield buys multiplicative endurance across an uncooperative horizon.

Within a single lifetime, living systems add a third layer of stability between raw genetic variation and lethal environmental noise. Conrad Waddington (1957) coined **canalization** for the developmental buffering that channels growing embryos toward reliable forms despite minor genetic quirks or temperature bumps. Waddington drew his famous **epigenetic landscape** as a marble rolling down forked valleys toward distinct cellular fates, while explicitly cautioning readers that the landscape is a conceptual diagram rather than a literal physical energy surface (Waddington 1957). Steep valley walls absorb routine jolts without changing the genome: variation stays buffered inside a lifetime, while heritable selection reshapes the underlying valleys slowly across generations.

That developmental cushion conceals cryptic diversity until severe stress arrives. In laboratory *Drosophila* experiments, impairing the molecular chaperone Hsp90 released hidden morphological variants across diverse genetic lines in a single generation, acting like an evolutionary capacitor that stores silent potential during calm eras and unveils it under disruption (Rutherford & Lindquist 1998). What looks like rigid uniformity inside a well-canalized lineage may actually hide deep latent variation waiting for an extreme shock or broken buffer to reveal it.

One further puzzle closes the developmental picture: how does intricate structure emerge from flat uniformity without a central architect drafting every cell? Alan Turing (1952) proved mathematically that simple local chemical interactions can break symmetry spontaneously. Pair a short-range **activator** (which amplifies itself locally) with a faster-diffusing **inhibitor** (which spreads outward to restrain neighboring surges). Even when the well-mixed homogeneous state is completely stable against uniform nudges, unequal diffusion destabilizes specific spatial wavelengths, carving stripes, spots, clusters, and specialized zones purely from local rules (Turing 1952). Spatial heterogeneity and ecological patchiness do not require a top-down master plan; differential spreading rates manufacture terrain out of symmetry itself.

## 3. Niche Construction, the Red Queen, and Asymmetric Arms Races

Classical evolutionary sketches often treat the environment as a passive stage set: climate shifts, mountains rise, and organisms simply conform to whatever box nature hands them. Yet selection operates within tangled **conditions of life** shaped by living neighbors as much as by weather or stone (Darwin 1859), and any adaptive shift in one lineage alters the biotic environment confronting the lineages tied to it (Van Valen 1973). Speaking qualitatively of **niche construction** names this reciprocal feedback: living populations do not merely endure fixed surroundings, they continually modify habitats, resource flows, and competitive pressures that act back on subsequent generations.

Human institutions execute niche construction at planetary scale, for good or for ruin. Recall Chapter 13's agro-ecological reserves: Balinese *subak* water temples actively sculpted volcanic slopes into synchronized terraced watersheds that starved rice pests through shared fallow timing (Lansing 2007 [1991]), while Andean communities engineered multi-altitude production corridors paired with ventilated *qollqa* stone granaries to decouple survival from single-slope climate swings (Murra 1975). Conversely, careless monoculture, over-extraction, or indiscriminate antibiotic dumping constructs a degraded niche that invites blight, collapse, and resistant pathogens.

Once interacting species reshape each other's environments simultaneously, Fisher's fixed-backdrop promise breaks down. Leigh Van Valen (1973) synthesized paleontological survivorship data into the law of constant extinction and proposed the **Red Queen hypothesis**, borrowing the queen's remark from Lewis Carroll that it takes all the running you can do to keep in the same place. Why does millennia of relentless natural selection fail to drive extinction risk steadily toward zero? Because every adaptive breakthrough in a predator, parasite, competitor, or host deteriorates the biotic environment of the lineages linked to it (Van Valen 1973). Natural selection keeps increasing fitness relative to *yesterday's* backdrop, yet coevolution shifts the backdrop downward at the same pace, canceling net progress in absolute survival standing.

Richard Dawkins and John Krebs (1979) dissected the mechanics of these **evolutionary arms races**, highlighting a decisive structural asymmetry they termed the **life-dinner principle**. When a fox chases a rabbit, both sides pay physiological costs for speed, agility, and alertness, yet their stakes diverge brutally. If the fox fails, it loses one dinner and trots off hungry to hunt again tomorrow. If the rabbit fails, it loses its life and every future offspring it would ever have produced (Dawkins & Krebs 1979). Selection pressure therefore pushes harder on the party facing existential ruin than on the party facing a temporary setback, tilting adaptation investment and equilibrium capture margins systematically toward survival-imperiled defenders.

Ecological asymmetries bend human conflicts far beyond nominal weapon parity as well. J. R. McNeill (2010) showed how yellow fever carried by *Aedes aegypti* reshaped imperial warfare across the Greater Caribbean, striking non-immune European expeditionary forces far more severely than acclimatized local defenders and turning tropical ecology itself into a decisive strategic force. Where a naive ledger counts only cannons or treasury size, living disease ecology and asymmetric stakes rewrite who can stay in the field.

| Evolutionary Regime | Environment Assumption | Primary Failure Mechanism | Strategic Analogy |
| :--- | :--- | :--- | :--- |
| Static selection (Darwin 1859; Fisher 1930) | Fixed external fitness surface | Local-optimum entrapment; depleted additive variance (Lush 1937) | Optimizing a static process until variance runs dry and disruption hits |
| Neutral drift (Kimura 1968) | Zero selective gap across variants | Random fixation of arbitrary quirks via small effective size | Committee turnover locking arbitrary rituals into sacred doctrine |
| Red Queen coevolution (Van Valen 1973) | Moving biotic target deteriorating continuously | Running at full throttle merely to avoid declining viability | Competing firms or states spending rising budgets just to hold share |
| Asymmetric arms race (Dawkins & Krebs 1979) | Unequal stakes and coupled counter-adaptation | Existential defender out-adapting casual or overextended attacker | Asymmetric conflict where survival stakes eclipse expeditionary goals |

## 4. Antimicrobial Resistance, Immune Evasion, and Living Battlefields

Few arenas expose niche construction, Red Queen selection, and life-dinner asymmetry more starkly than clinical infection. An antibiotic acts simultaneously as a lifesaving therapy for one patient and as an intense selective sieve across an entire microbial ecosystem.

Picture a diverse bacterial population inhabiting a wound, airway, or hospital sink. Most cells are susceptible to a given antimicrobial compound, while rare variants carry mutations or acquired traits conferring partial or strong resistance, often at a modest metabolic upkeep cost during drug-free periods. Introducing the drug wipes out susceptible competitors rapidly, freeing nutrients, surface space, and host resources. Differential fitness swings sharply toward resistant lineages. Whenever dosing falls short of clearing surviving subpopulations, courses stop prematurely, broad-spectrum agents sweep unrelated flora unnecessarily, or environmental release spreads sub-inhibitory concentrations across soil and water, human activity constructs an ideal incubator selecting directly for resistant pathogens. Stopping treatment restores no magic rewind button if resistant clones have already displaced susceptible neighbors and fixed inside the local niche.

Host-pathogen coevolution runs the same treadmill across both short-term epidemics and long evolutionary eras. Viral phylodynamics demonstrates how pathogen genetic evolution and epidemiological transmission ecology occur on the **same clock**, coupling mutation, selection, immune history, and contact networks directly into observable branching histories (Volz, Koelle, & Bedford 2013). As host populations acquire immunity against dominant viral variants, selective pressure flips toward antigenic changes that evade prior recognition. Neither side settles onto a permanent throne; yesterday's protective antibody landscape becomes the exact selective sieve sculpting tomorrow's escape variant.

Inside a single vertebrate body, the adaptive immune system stages an extraordinary daily balancing act between sensitivity and restraint. Across cell surfaces, rare foreign peptide fragments mingle among vast crowds of look-alike self ligands. John Hopfield (1974) and Jacques Ninio (1975) discovered **kinetic proofreading**, explaining how cells pay free energy to run bound ligands through irreversible sequential checkpoints that amplify modest binding-time differences into stark discrimination. Timothy McKeithan (1995) mapped that multi-step filter onto T-cell receptors, and Grégoire Altan-Bonnet and Ronald Germain (2005) showed how feedback loops tune sensitivity amid dense self-ligand crowds.

Yet aggressive surveillance creates its own existential danger: autoimmunity. Suppressing every pathogen with reckless hair-trigger zeal risks destroying the host's own organs. Living immunity therefore pairs sharp discrimination with constitutive self-tolerance. Shimon Sakaguchi and colleagues (1995) demonstrated that specialized regulatory T cells exist constitutively in unimmunized hosts and must be present *early* to prevent destructive autoimmune disease; waiting until inflammatory tissue injury erupts before restoring restraint fails to halt pathology. Meanwhile, thymic self-representation remains stochastic and incomplete, forcing negative selection and regulatory diversion to manage unavoidable residues (Malchow et al. 2016). Read alongside Canguilhem (1943/1966), immunity exemplifies living normativity in miniature: defense succeeds only inside a tight vital band bounded on one flank by unchecked pathogen invasion and on the opposite flank by self-inflicted autoimmune ruin.

Notice how antimicrobial stewardship and immune balance mirror the buffer discipline of Chapter 13. Exhausting narrow therapeutic tools by treating every uncertain cough with maximum-broad-spectrum force mimics fishing at maximum yield with flat quotas: short-run clinical calm consumes the long-run ecological buffer protecting future patients. Preserving susceptibility requires treating microbial ecology as a shared commons governed with disciplined restraint, narrow targeting, diagnostics ahead of escalation, and multi-layered infection barriers rather than relying on one silver bullet forever.

## 5. When Selection Eats the Mission: Strategic Doctrine Drift and Reactive Landscapes

Everything encountered in microbial wards and fossil strata carries straight into the strategic, institutional, and adversarial arenas of Books III, IV, and V. Human organizations do not stand above evolutionary sorting; they *are* selection environments running on budgets, promotions, citations, elections, and survival.

Whenever authority rewards a narrow measurable proxy while leaving deeper safeguards unpriced, Darwinian selection turns against the mission itself. Charles Goodhart (1975) warned that a statistical measure collapses once turned into a control target; Donald Campbell (1979) documented how high-stakes quantitative indicators corrupt the social processes they monitor; Marilyn Strathern (1997) distilled the audit-society ratchet into a single maxim: once a measure becomes a target, it ceases to be a good measure. Steven Kerr (1975) cataloged organizations routinely falling into the folly of rewarding one behavior while publicly hoping for another. Price's (1970) covariance equation supplies the bare mechanism: if unmeasured resilience, slack, or honest verification covaries negatively with actual funding weights without offsetting training or transmission, average resilience slides downward every evaluation cycle automatically, even when every manager intends well.

Empirical metascience makes that drift unmistakable: Smaldino and McElreath (2016) (detailed quantitatively in [Chapter 19](19-underdetermination-partial-identification-and-severe-tests.md)) document persistently low statistical power alongside an evolutionary model in which rewarding publication count steadily erodes methodological rigor even under high replication rates. Replication alone cannot halt proxy-driven degradation when the underlying selection rule keeps paying winners for volume over care.

Quiet-period competition strips physical buffers through the exact same replicator logic. Suppose prudent institutions pay a continuous upkeep cost to maintain unencumbered reserves, cross-trained crews, and local decision variety (Ashby 1956; 1958), while unbuffered rivals omit that upkeep and gamble on calm skies or anticipated bailouts (Kornai 1986). Unless an overarching rule offsets the upkeep gap with real, non-rebatable differential liability, unbuffered rivals grow faster during every quiet season. Over long calm intervals, prudent share declines exponentially in log-odds, dropping below warning floors *before* the first rare shock even arrives. Under Elinor Ostrom's (1990; 2010) layered institutional analysis, operational actors trapped inside that race cannot fix it through private virtue alone; collective-choice and constitutional tiers must alter the payoff rules above competing units.

Reactive environments complete the bridge to Books III, IV, and V through **strategic doctrine drift**. Organizations slowly slide away from written safety limits under routine production pressure, a dynamic Jens Rasmussen (1997) mapped as migration toward the boundary of acceptable performance and Diane Vaughan (1996) reconstructed inside NASA's launch culture as **normalization of deviance**: repeated minor anomalies that fail to explode get reclassified as tolerable background noise until the warning inside the agency's own data has already been priced as normal. Simultaneously, public forecasts, credit scores, policing maps, and strategic doctrines act as **performative interventions** (Perdomo et al. 2020): deploying a model shifts the very population distribution it tries to predict, turning fixed calibration into stale blind spots.

Sunzi's classical counsel to flow like water without fixed shape (Griffith 1963), Carl von Clausewitz's insistence that war confronts a living opposing will that reacts against every scheme (Clausewitz 1976 [1832]), and John Boyd's conceptual spiral of alternating destruction and creation (Boyd 2018 [1976, 1986]) all articulate the same strategic imperative on a Red Queen landscape. Any doctrine frozen onto yesterday's victory invites rapid obsolescence the moment adversaries map its cadence.

### Domain Boundary: Evolution Supplies Zero Moral Warrant

Before Book II closes, one sharp ethical boundary must stand etched in stone. Recognizing that selection operates across firms, pathogens, and doctrines carries **zero moral warrant** for social cruelty, neglect of vulnerable people, or unchecked market Darwinism. Georges Canguilhem (1943/1966) insisted that biological normativity never reduces social justice or political obligation to survival of the fittest. Letting weak-buffered communities collapse under the pretext of "natural efficiency" commits a category error: it mistakes a description of blind sorting under poorly designed rules for an ethical justification of abandoning the rules altogether.

Similarly, fast selection cannot rescue an organization missing truth or missing margins. Under Stochology's non-compensatory discipline (Leontief 1941), **the minimum is not a weighted sum**. High evolutionary agility without an honest archive merely accelerates confident error; fierce competitive intensity without physical reserves races straight into absorbing ruin; clever adaptive tactics without accountable governance devolve into cynical capture. The physical world equips strategy with no automatic progress guarantee, only shifting curvature, irreversible clocks, finite buffers, and living resistance that every subsequent book must confront directly.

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
