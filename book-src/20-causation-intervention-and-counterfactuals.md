# Causation, Intervention, and Counterfactuals

<figure class="stoch-figure stoch-logo-figure">
  <svg xmlns="http://www.w3.org/2000/svg" width="800" height="132" viewBox="0 0 800 132" fill="none" role="img" aria-label="Stochology BOOK III · CH20 · Causation, Intervention, and Counterfactuals">
  <defs>
    <linearGradient id="bk3-ch20-bar" x1="2" y1="78" x2="498" y2="78" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#03669c"/>
      <stop offset="52%" stop-color="#4cc9ff"/>
      <stop offset="100%" stop-color="#03669c" stop-opacity="0.28"/>
    </linearGradient>
    <radialGradient id="bk3-ch20-glow" cx="50%" cy="50%" r="52%">
      <stop offset="0%" stop-color="#4cc9ff" stop-opacity="0.42"/>
      <stop offset="55%" stop-color="#e0eef7" stop-opacity="0.34"/>
      <stop offset="100%" stop-color="#03669c" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="bk3-ch20-well" cx="38%" cy="35%" r="65%">
      <stop offset="0%" stop-color="#e0eef7"/>
      <stop offset="100%" stop-color="#4cc9ff"/>
    </radialGradient>
  </defs>
  <g>
    <circle cx="64" cy="66" r="50" fill="url(#bk3-ch20-glow)"/>
    <circle cx="64" cy="66" r="42" stroke="#03669c" stroke-width="1.2" stroke-dasharray="3 3" stroke-opacity="0.48"/>
    <path d="M 64 28 L 29 88" stroke="#03669c" stroke-width="1.8" stroke-dasharray="3.5 2.5" stroke-opacity="0.58"/>
    <line x1="35" y1="49" x2="55" y2="63" stroke="#03669c" stroke-width="2.6" stroke-linecap="round"/>
    <line x1="43" y1="48" x2="47" y2="62" stroke="#4cc9ff" stroke-width="2.2" stroke-linecap="round"/>
    <path d="M 64 28 L 99 88" stroke="#03669c" stroke-width="2.2" stroke-linecap="round"/>
    <path d="M 29 88 L 99 88" stroke="#03669c" stroke-width="2.8" stroke-linecap="round"/>
    <circle cx="64" cy="28" r="6.2" fill="url(#bk3-ch20-well)" stroke="#03669c" stroke-width="2.2"/>
    <circle cx="64" cy="28" r="2.6" fill="#03669c"/>
    <circle cx="29" cy="88" r="6.2" fill="#e0eef7" stroke="#03669c" stroke-width="2.2"/>
    <circle cx="29" cy="88" r="2.6" fill="#4cc9ff" stroke="#03669c" stroke-width="1"/>
    <circle cx="99" cy="88" r="6.8" fill="#e0eef7" stroke="#03669c" stroke-width="2.4"/>
    <circle cx="99" cy="88" r="2.9" fill="#03669c"/>
  </g>
  <g transform="translate(148, 0)">
    <text x="2" y="27" fill="#03669c" font-family="ui-monospace, 'Cascadia Code', monospace" font-size="10.5" font-weight="700" letter-spacing="1.2">BOOK III · FOG &amp; ARCHIVE</text>
    <text x="498" y="27" text-anchor="end" fill="var(--logo-meta, #475569)" font-family="ui-monospace, 'Cascadia Code', monospace" font-size="10.5" font-weight="700" letter-spacing="1.0">CH20 · CAUSATION</text>
    <text x="0" y="59" fill="var(--logo-ink, #0f172a)" font-family="system-ui, -apple-system, 'Segoe UI', Roboto, sans-serif" font-size="18.5" font-weight="800" letter-spacing="0.55">CAUSATION, INTERVENTION, AND COUNTERFACTUALS</text>
    <line x1="2" y1="78" x2="392" y2="78" stroke="url(#bk3-ch20-bar)" stroke-width="1.8"/>
    <circle cx="408" cy="78" r="6.2" stroke="#4cc9ff" stroke-width="1.6" stroke-dasharray="2.2 1.6"/>
    <circle cx="408" cy="78" r="3.8" fill="#e0eef7" stroke="#03669c" stroke-width="1.8"/>
    <circle cx="426" cy="78" r="2.2" fill="#4cc9ff"/>
    <circle cx="442" cy="78" r="2.2" fill="#4cc9ff"/>
    <circle cx="458" cy="78" r="3.8" fill="#e0eef7" stroke="#03669c" stroke-width="1.8"/>
    <circle cx="476" cy="78" r="2.2" fill="#4cc9ff"/>
    <circle cx="492" cy="78" r="3.8" fill="#03669c"/>
    <text x="2" y="104" fill="var(--logo-meta, #475569)" font-family="ui-monospace, 'Cascadia Code', monospace" font-size="10.4" font-weight="600" letter-spacing="0.5">SNOW 1854 · DO-CALCULUS · MISSINGNESS DAGS · ICP · CHOULDECHOVA PARITY</text>
  </g>
  </svg>
</figure>

> Observing two events walk together through ten thousand ledgers never proves that breaking the first will stop the second. Only separating passive sight from active intervention, and active intervention from retrospective counterfactuals, turns an archive into an instrument for action rather than an engine for backward rules.

## 1. Two Water Companies in South London: Seeing Versus Intervening

In the summer of 1854, two rival firms ran water pipes down the very same south London streets (Snow 1855). Southwark and Vauxhall pumped lower Thames water thick with sewage, while Lambeth had just shifted its intake upstream to Thames Ditton. Next-door houses shared identical air, hills, jobs, and pay; only the kitchen stopcock differed. In *On the Mode of Communication of Cholera*, John Snow saw that corporate rivalry had staged an experiment no doctor could ethically run (Snow 1855).

Snow walked door to door verifying which pipe fed every stricken home rather than trusting parish averages. His Table IX, on page 86, logs deaths during the epidemic's first seven weeks, from 8 July to 26 August 1854 (Snow 1855):

| Water Supply Group (8 July to 26 August 1854) | Houses Supplied | Cholera Deaths | Deaths per 10,000 Houses (printed verbatim) |
| :--- | :---: | :---: | :---: |
| Southwark and Vauxhall Company | 40,046 | 1,263 | 315 |
| Lambeth Company | 26,107 | 98 | 37 |
| Rest of London | 256,423 | 1,422 | 59 |

Those figures match Table IX (p. 86) verbatim (Snow 1855). Direct arithmetic division of the printed counts yields about 315.39 per 10,000 for Southwark and Vauxhall and 37.54 for Lambeth. For the Rest of London, it yields 55.46, below the printed 59 (retained here verbatim from Snow 1855). Even with that discrepancy noted, the gap across interlaced streets tore right through miasma theory. Neighbors breathing identical air died at wildly different rates based on the pipe beneath their floor.

A century earlier, David Hume pinned down the gap behind Snow's notebook (Hume 1739/1748). Seeing event $A$ walk ahead of event $B$ never lets our eyes spot a hidden bond forcing the second to follow. Roosters crow before dawn, barometers dip before storms, and umbrellas open when streets turn wet. Yet hush the rooster and the sun still climbs; pin the needle and gales still blow; fold every umbrella and rain keeps pouring.

Modern dashboards dress Hume's riddle in sleeker coats. Intensive-care charts often show higher death rates among patients given a strong vasopressor drug. Why? Doctors gave it mainly to arrivals already plunging into deep shock. A naive passive model sees "drug given" beside "death" and whispers: pull the drug to save lives. That advice reads history backward, confusing watching a doctor react to danger with flipping a policy tomorrow.

Randomization cuts that knot by severing frailty from treatment choice (Fisher 1935; Neyman 1923/1990). Snow used nature's substitute, letting tangled pipes break the usual tie between wealth, foul air, and water source (Snow 1855). Lacking both a coin flip and a pipe swap, you need explicit structural claims showing which arrows link the world, which hidden paths tangle the sheet, and how missing rows vanish.

## 2. Pearl's Three-Rung Ladder and Missingness Graphs

Judea Pearl sorted causal thinking into three sharp rungs (Pearl 2009). Each rung asks a question the rung below cannot answer without extra structural claims:

![Pearl causal ladder](figures/fig-39-pearl-causal-ladder.svg)

1. **Rung 1, Association:** Passive odds pulled from records, written $P(Y \mid X = x)$, answer forecast questions cleanly. They never tell you what happens when you push a lever. Worse, conditioning on a common effect breeds **collider bias**. Imagine a clinic admitting anyone with *either* a high fever *or* a broken wrist, two unrelated events across town. Inside that waiting room, discovering a patient lacks a broken wrist sends fever odds straight up. That "OR" intake door just forged a fake negative link (Pearl 2009).
2. **Rung 2, Intervention:** Active graph surgery written $P(Y \mid \mathrm{do}(X = x))$ (Pearl 2009; 2019). Enforcing a uniform rule erases every arrow entering $X$ while keeping downstream biology intact. Because $\mathrm{do}(X = x)$ rewires the mechanism instead of re-sorting counts, $P(Y \mid \mathrm{do}(X = x))$ rarely matches $P(Y \mid X = x)$.
3. **Rung 3, Counterfactuals:** Pit two rival fates of the *same* unit against each other. Would this patient, treated and lost, have lived without the drug (Pearl 2009)? Potential-outcomes notation writes both twins $(Y(1), Y(0))$, though only one ever happens (Neyman 1923/1990; Rubin 1974; Imbens & Rubin 2015).

Mix Rung 1 with Rung 2 and you walk straight into **Simpson's reversal**. Imagine a drug that helps mild and severe cases alike, yet doctors give it mostly to severe patients with bleak baseline odds. Pooling both groups stacks sick treated cases against healthy untreated ones, letting composition swamp real healing until the aggregate flips negative.

When does **back-door adjustment** rescue Rung 2 from passive logs? Four demands must hold together (Pearl 2009; Imbens & Rubin 2015):

- **Blocked back-door paths:** Pre-treatment set $Z$ cuts every spurious shortcut between treatment and outcome without opening colliders or stripping downstream mediators.
- **Positivity:** Every relevant subgroup $Z = z$ actually sees both treated and untreated cases, because no table predicts an option that never occurred.
- **Consistency and no interference:** Donald B. Rubin's Stable Unit Treatment Value Assumption, or SUTVA, requires one clear treatment version per label (Rubin 1974; Imbens & Rubin 2015). Treating one family must not change its neighbor's fate by draining a shared ward.
- **Adjustment is not action:** Reweighting yesterday's sheet only edits math; physical change arrives only when staff alter the live rule.

One silent saboteur stalks all three rungs: **missing data**. Early taxonomies sorted missingness into completely at random, at random, and not at random by bare algebra (Rubin 1976). Karthika Mohan, Judea Pearl, and Jin Tian put missingness flags $R\_X, R\_Y$ right inside causal graphs, creating **missingness DAGs**, or m-DAGs (Mohan, Pearl, & Tian 2013). Suppose the sickest patients expire before intake forms finish, creating $Y \to R\_Y$, or one hidden driver pushes both dropout and death. Complete-case drops fail, and naive imputation fails too. Checking the m-DAG tells you *up front* whether you can rebuild the joint law at all or must fall back on partial bounds (Mohan, Pearl, & Tian 2013).

## 3. Transportability, Compound Treatments, and Invariant Causal Prediction

Even a spotless trial leaves one nagging question: *will last year's win hold in next year's city?* Copy a result onto a town with older lungs, tougher microbes, or thinner staffing, and you take a silent leap of faith.

Elias Bareinboim and Judea Pearl met that leap with **selection diagrams** for **data fusion and transportability** (Bareinboim & Pearl 2016). Stop relegating external validity to a vague closing disclaimer. Add square selection nodes pointing straight at every mechanism (comorbidity, access, pathogen strain) that shifts between source $\Pi$ and target $\Pi^\ast$. Clear rules tell you whether combining a source trial with target passive logs pins down the new effect, or whether site gaps block transfer outright (Bareinboim & Pearl 2016). Snow got lucky the same way: water pipes cut across London streets with far less site drift than comparing distant boroughs (Snow 1855).

Fuzzy policy verbs hide a second snare. "Hire a better teacher," "clean the air," or "cut blood pressure" names a bundle of recipes with clashing side effects. Work on **compound treatments** and **treatment-version irrelevance** insists on pinning down actor, target group, exact version or dose, timing, horizon, and spillover fence (Hernán & VanderWeele 2011). Want to intervene on birthplace or identity? Pearl warns that $\mathrm{do}(x)$ must name which concrete, changeable lever moves downstream instead of blurring separate questions together (Pearl 2019).

What if trials are impossible and passive adjustment feels shaky? Can differences across sites expose true causes automatically? Jonas Peters, Peter Bühlmann, and Nicolai Meinshausen built **Invariant Causal Prediction (ICP)** to try (Peters, Bühlmann, & Meinshausen 2016). Picture two emergency wards. Ward North hits a tally button whenever lobby noise spikes. Ward South tore that button out. A scorecard trained up North leans heavily on the button, then crashes down South. Arterial oxygen, though, drives organ injury by shared physiology in *both* wards. Its link holds steady as local habits shift.

ICP flips standard feature picking on its head. Test every subset of clues across environments $e \in \mathcal{E}$ that tweak predictors without touching the target rule or hidden confounders. Keep every subset passing invariance. Return their **intersection** $\hat{S}^\ast$ (Peters, Bühlmann, & Meinshausen 2016). Because intersections shrink fast, read **four outcomes** apart:

1. **Empty surviving family (refusal sentinel):** No subset passes invariance. Claims stop cold. Why did it break? Maybe a hidden direct cause, a direct poke at the outcome, shifting noise, or rare Type I luck.
2. **Only the empty set survives:** If the true non-empty set was tested under valid invariance, its rejection is a **Type I error** (chance noise falsely knocking out the true set). Low power, weak site shifts, and flat outcomes explain something different: failing to reject *incorrect* subsets so they shrink the intersection instead of falsely discarding the true set.
3. **Multiple survivors, empty intersection:** Collinear clues swap seats across sites, leaving zero common variable. Calling that empty overlap "zero harm" creates an **agnotological trap**: turning doubt into license to sit still.
4. **Non-empty intersection:** Every survivor holds these leads, giving strong causal candidates under valid invariance (Peters, Bühlmann, & Meinshausen 2016).

Keep the guardrail tight. Clean randomized trials need zero help from ICP. Neither refusal nor empty overlap excuses ignoring plain harm while waiting for prettier data.

## 4. Counterfactual Attribution, Individual Blame, and Proxy Scorecards

Once a crisis passes and a board convenes, the question climbs from Rung 2 ("did the drug help on average?") to Rung 3 ("did it save *this* patient, or kill *that* one?"). Two binary queries anchor blame and credit: **Help Necessity** (among treated survivors, how many needed the drug to live?) and **Harm Necessity** (among treated losses, how many would have lived without it?).

Every person sits in one of four hidden strata of paired outcomes $(Y(1), Y(0))$. Some always live and some die either way; others live **only if treated** (the **Probability of Necessity and Sufficiency**, PNS) or die **only if treated**. A clean trial reveals only two averages, survival with treatment and survival without, which cannot solve four unknowns and lock PNS inside **sharp bounds** (Tian & Pearl 2000).

Jin Tian and Judea Pearl highlighted two stark facts (Tian & Pearl 2000). First, trial-only PNS bounds collapse to a point *only* at the certainty corners where one arm hits zero or full survival. In real interiors, opposite worlds match the exact same average effect: one where treatment helps many and harms many, another where it barely touches anyone. Second, fusing a trial with **compatible passive logs** from the same group trims those bounds without assuming treatment never harms. If trial and passive logs break compatibility inequalities, the archive itself exposes a cracked assumption (Tian & Pearl 2000).

That group-to-person cliff enters courtrooms too. Recall L. Jonathan Cohen's **Gatecrasher Paradox** (Cohen 1977): 1,000 fans sit in a rodeo arena that sold 499 tickets. Bare odds say a random fan snuck in. Yet no court may hold one named spectator liable on that ratio alone. The file carries **zero individualized weight** linking *that* person to the fence (Keynes 1921). Far below criminal standards echoed in William Blackstone's maxim on sparing ten guilty over convicting one innocent, even civil courts reject blind group-rate blame (Blackstone 1765–1769).

Modern dashboards repeat that exact Rung-1 slip. Teams read **SHAP** or **LIME** bars as if the tallest bar names the causal lever to pull (Lundberg & Lee 2017; Ribeiro, Singh, & Guestrin 2016). No. Those bars explain *why a model spit out a score*, not what shifts reality when you push. Dominik Janzing, Lenon Minorics, and Patrick Blöbaum proved attribution is a **causal job** (Janzing, Minorics, & Blöbaum 2020). Under confounding or proxy links, **conditional Shapley** leaks credit onto inert proxies the model never even used. **Marginal Shapley** warps credit when proxies stand in for hidden levers. Cool down the thermometer, and the fever keeps burning.

## 5. Unequal Base Rates and the Fairness Impossibility Wall

Picture two neighborhoods fed into one hospital or courtroom alert tool with unequal baseline risk. Neighborhood A carries heavier pollution, shaky housing, or denser policing. Neighborhood B faces lower base risk. To grade the alert as "fair," auditors check three simple rates:

- **Positive predictive value, PPV:** among flagged cases, what share actually suffers the event?
- **False positive rate, FPR:** among safe cases, what share gets flagged by mistake?
- **False negative rate, FNR:** among true events, what share slips past unnoticed?

Many assume uneven rates reveal sloppy code or hidden malice inside the formula. Alexandra Chouldechova proved a harder wall straight from Bayes' rule (Chouldechova 2017). Give two groups unequal base rates, $p\_{\mathrm{base},A} \ne p\_{\mathrm{base},B}$, and an imperfect alert firing some flags, some false alarms, and some misses. **No algorithm on earth can equalize PPV, FPR, and FNR all at once** (Chouldechova 2017).

ProPublica's audit of COMPAS in Broward County, Florida blew that wall onto front pages (Larson, Mattu, Kirchner, & Angwin 2016). Among defendants who did not reoffend in two years, 44.85% of Black defendants versus 23.45% of white defendants drew higher-risk labels. Among those who *did* reoffend, 47.72% of white defendants versus 27.99% of Black defendants drew lower-risk labels. Lock predictive precision equal across groups with different observed base rates, and math shoves the gap straight into false alarms, missed cases, or both (Chouldechova 2017).

Two details keep both sides honest. First, the impossibility applies strictly to the interior ($0 < \mathrm{PPV} < 1$ and $\mathrm{TPR} > 0$ with positive alert denominators). One crisp **boundary exception** sits outside it. An alert with **zero false alarms** (keeping positive alert denominators) and **equal FNR across both groups** reaches perfect precision ($\mathrm{PPV} = 1$) in both groups. Despite unequal base rates, all three rates align at once. Second, **calibration solves nothing here**. Match predicted scores to true odds inside each group, and a binary cutoff triggering jail, denial, or aid still slams into unequal base rates (Chouldechova 2017).

Blindly chasing one parity ratio can even *hurt* the vulnerable group you meant to shield (Corbett-Davies et al. 2017). Ethics flip between aid (housing, screening, where misses hurt badly) and punishment (pretrial jail, where false alarms cost liberty). Guided by Georges Canguilhem's **vital normativity**, judge tools by lived human health, not bare chart symmetry (Canguilhem 1943/1966). Do not tweak cutoffs chasing an impossible identity. Challenge tainted labels like arrests posing as crime, publish error costs openly, and fix the unequal physical terrain **upstream** that built the base-rate gap first.

## 6. Governance of Causal Claims: Waiver Drift, Voice, and Aptness

Crisp causal math still dies inside offices built to mute bad news or dump blame downward. Before *Challenger* broke apart on 28 January 1986, Diane Vaughan traced how scorched O-rings bred **normalization of deviance** (Vaughan 1996). Surviving an odd anomaly shrank fear instead of raising slack. By launch eve, engineers got asked to prove flight was unsafe, flipping the burden upside down (Presidential Commission on the Space Shuttle Challenger Accident 1986).

Bengt Holmström anchored accountability sharply: repeating an already-seen cue adds zero incentive power, while missing independent sight leaves moral hazard unpriced (Holmström 1979). Three pillars must travel with every causal rule: **observability** through unpruned outcome and dissent logs, **authority** letting frontline staff pause without sponsor sign-off, and **consequence** forcing leaders to absorb loss instead of dumping harm outside. Safety waivers need outside review and hard sunsets so dead exemptions never linger.

Who gets believed when an alarm rings at three in the morning? Miranda Fricker named **testimonial injustice**, discounting a witness over rank or identity, and **hermeneutical injustice**, lacking shared words so harm stays unloggable (Fricker 2007). Later she tied both to organizational **inferential inertia** (Fricker 2020). Wire that warning straight to Stafford Beer's **algedonic channel**, a direct pain line carrying floor alerts past stalling middle layers to top review (Beer 1972).

Last, Ernest Sosa's virtue epistemology blocks outcome worship (Sosa 2007; 2015). Split **accuracy**, hitting the mark, from **adroitness**, real skill, and **aptness**, hitting *because* of skill rather than sheer luck (Gettier 1963). Ignore confounding, ride a lucky tailwind, and brag of success: you earned accuracy without aptness. Causal science builds adroitness. Governance keeps luck from passing as skill.

| Causal Instrument | Ladder Rung | Structural Assumption Required | Key Blind Spot |
| :--- | :---: | :--- | :--- |
| Regression / SHAP / LIME (Lundberg & Lee 2017; Ribeiro et al. 2016) | Rung 1 | Stationary predictive distribution | Proxy leakage under confounding; zero interventional authority |
| Back-door adjustment (Pearl 2009) | Rung 2 | Blocked back-door set, positivity, SUTVA, no collider conditioning | Unmeasured confounding; unmodeled cross-unit spillovers |
| Missingness DAGs (Mohan, Pearl, & Tian 2013) | Rungs 1–2 | Correctly specified missingness arrows | Unmodeled self-censoring ($Y \to R\_Y$) or hidden shared drivers |
| Selection diagrams / transportability (Bareinboim & Pearl 2016) | Rung 2 | Valid cross-site difference nodes | Unrecorded biological, cultural, or version shifts across sites |
| Compound-treatment protocol (Hernán & VanderWeele 2011) | Rung 2 | Explicit actor, dose/version, timing, horizon, spillover limit | Vague policy labels masking incompatible active versions |
| Invariant Causal Prediction (Peters, Bühlmann, & Meinshausen 2016) | Rung 2 | Stable mechanism and noise across shifted environments | Direct target intervention; empty intersection read as "zero harm" |
| Principal-strata & necessity bounds (Tian & Pearl 2000) | Rung 3 | Consistent outcomes; compatible trial + observational logs | Wide interior intervals; never certifies one lone individual |
| Fairness parity identity (Chouldechova 2017) | Rung 1 (decision) | Measured binary labels and known group base rates | Biased outcome labels; ignores supportive vs. punitive stakes |

## Formal Note

*Symbolic derivations of back-door adjustment, collider bias, and causal transportability aligned with [Appendix A](appendix-a-mathematics.md) and [Appendix E](appendix-e-lexicon.md).*

### 1. Back-Door Adjustment, Confounding Bias Decomposition, and OR-Collider Distortion

Consider a structural causal model over discrete variables with treatment $X \in \lbrace 0, 1 \rbrace$, outcome $Y \in \lbrace 0, 1 \rbrace$, and pre-treatment confounder $Z \in \lbrace 0, 1 \rbrace$ satisfying the back-door criterion (no descendant of $X$ lies in $Z$, and $Z$ blocks every back-door path between $X$ and $Y$; Pearl 2009). The observational joint distribution factorizes as $P(x, y, z) = P(z) P(x \mid z) P(y \mid x, z)$. Performing intervention $\mathrm{do}(X = x)$ replaces the structural equation for $X$ with the constant $x$, deleting factor $P(x \mid z)$ while preserving $P(z)$ and $P(y \mid x, z)$. Marginalizing over $Z$ yields the **back-door adjustment formula**:

$$P(Y = y \mid \mathrm{do}(X = x)) = \sum\_{z} P(Y = y \mid X = x, Z = z)\\, P(Z = z),$$

requiring positivity $P(X = x \mid Z = z) > 0$ for every $z$ with $P(Z = z) > 0$. By contrast, naive conditioning weights stratum risks by the *conditional* confounder shares $P(Z = z \mid X = x)$ rather than the marginal population share $P(Z = z)$:

$$P(Y = y \mid X = x) = \sum\_{z} P(Y = y \mid X = x, Z = z)\\, P(Z = z \mid X = x).$$

To quantify the gap exactly, write $p\_{xz} := P(Y = 1 \mid X = x, Z = z)$, $q\_x := P(Z = 1 \mid X = x)$, and $r := P(Z = 1)$. Subtracting the interventional average treatment effect $\mathrm{ATE}\_{\mathrm{do}} := P(Y = 1 \mid \mathrm{do}(X = 1)) - P(Y = 1 \mid \mathrm{do}(X = 0))$ from the naive observational risk difference $\mathrm{RD}\_{\mathrm{obs}} := P(Y = 1 \mid X = 1) - P(Y = 1 \mid X = 0)$ yields the exact identity:

$$\mathrm{RD}\_{\mathrm{obs}} - \mathrm{ATE}\_{\mathrm{do}} = (q\_1 - r)(p\_{11} - p\_{10}) - (q\_0 - r)(p\_{01} - p\_{00}).$$

Equivalently, introducing stratum-specific causal effects $\tau\_1 := p\_{11} - p\_{01}$, $\tau\_0 := p\_{10} - p\_{00}$, and baseline confounder risk gap $\delta := p\_{01} - p\_{00}$ separates total bias into two distinct components:

$$\mathrm{RD}\_{\mathrm{obs}} - \mathrm{ATE}\_{\mathrm{do}} = \underbrace{(q\_1 - r)(\tau\_1 - \tau\_0)}\_{\text{effect-modification weighting gap}} + \underbrace{(q\_1 - q\_0)\\,\delta}\_{\text{baseline confounding imbalance}}.$$

Both terms vanish when $Z$ is balanced across treatment ($q\_1 = q\_0 = r$, as in ideal randomization). When treatment effect is homogeneous across strata ($\tau\_1 = \tau\_0 = \tau$), $\mathrm{ATE}\_{\mathrm{do}} = \tau$ and the bias collapses strictly to $(q\_1 - q\_0)\delta$.

*OR-collider distortion:* Let two independent binary causes $A, B \in \lbrace 0, 1 \rbrace$ occur with marginal probabilities $P(A = 1) = a \in (0, 1)$ and $P(B = 1) = b \in (0, 1)$, and let admission node $S := \mathbf{1}\lbrace A = 1 \lor B = 1 \rbrace$ fire on their logical union. Then $P(S = 1) = a + b - ab$, so $P(A = 1 \mid S = 1) = \frac{a}{a + b - ab}$, whereas conditioning further on $B = 0$ forces $P(A = 1 \mid S = 1, B = 0) = 1$. The spurious shift equals:

$$P(A = 1 \mid S = 1, B = 0) - P(A = 1 \mid S = 1) = 1 - \frac{a}{a + b - ab} = \frac{b(1 - a)}{a + b - ab} > 0,$$

strictly positive for every interior $(a, b) \in (0, 1)^2$, confirming that conditioning on a shared OR-collider induces negative dependence between unconditionally independent causes.

### 2. Algebraic Simpson's Reversal Inequalities

Using the exact notation above, keep every quantity purely symbolic. First suppose the treatment exerts a strictly positive effect in **both** strata ($\tau\_1 > 0$ and $\tau\_0 > 0$). Then the true causal effect is unambiguously positive: $\mathrm{ATE}\_{\mathrm{do}} = r\tau\_1 + (1 - r)\tau\_0 > 0$ for every $r \in [0, 1]$. Yet the naive observational risk difference equals:

$$\mathrm{RD}\_{\mathrm{obs}} = q\_1 \tau\_1 + (1 - q\_1)\tau\_0 + (q\_1 - q\_0)\delta.$$

Simpson's reversal ($\mathrm{RD}\_{\mathrm{obs}} < 0$ while $\tau\_1 > 0$ and $\tau\_0 > 0$) occurs **if and only if**:

$$(q\_1 - q\_0)\\,\delta < -\bigl[q\_1 \tau\_1 + (1 - q\_1)\tau\_0\bigr].$$

In particular, under homogeneous benefit ($\tau\_1 = \tau\_0 = \tau > 0$), reversal holds if and only if $(q\_1 - q\_0)\delta < -\tau$. This requires two simultaneous conditions: (i) the baseline risk shift $\delta$ and exposure imbalance $(q\_1 - q\_0)$ carry opposite signs (for example, $Z = 1$ raises untreated mortality/failure risk $\delta < 0$ on survival while treatment flows disproportionately to $Z = 1$ units, $q\_1 > q\_0$), and (ii) the absolute confounding product $\lvert (q\_1 - q\_0)\delta \rvert$ strictly exceeds the true benefit $\tau$. Symmetrically, when $\tau\_1 < 0$ and $\tau\_0 < 0$ (treatment harms both strata), $\mathrm{RD}\_{\mathrm{obs}} > 0$ flips falsely positive if and only if $(q\_1 - q\_0)\delta > -\bigl[q\_1 \tau\_1 + (1 - q\_1)\tau\_0\bigr]$. Balanced composition ($q\_1 = q\_0$) or zero baseline confounder effect ($\delta = 0$) makes reversal algebraically impossible.

### 3. Chouldechova's (2017) Exact Fairness Parity Identity

For any group with untreated event base rate $p\_{\mathrm{base}} := P(Y = 1) \in (0, 1)$, let $\hat{Y} \in \lbrace 0, 1 \rbrace$ be a binary alert with positive predictive value $\mathrm{PPV} := P(Y = 1 \mid \hat{Y} = 1)$, false positive rate $\mathrm{FPR} := P(\hat{Y} = 1 \mid Y = 0)$, false negative rate $\mathrm{FNR} := P(\hat{Y} = 0 \mid Y = 1)$, and true positive rate $\mathrm{TPR} = 1 - \mathrm{FNR}$. Whenever $P(\hat{Y} = 1) > 0$, Bayes' rule gives:

$$\mathrm{PPV} = \frac{p\_{\mathrm{base}}\\,(1 - \mathrm{FNR})}{p\_{\mathrm{base}}\\,(1 - \mathrm{FNR}) + (1 - p\_{\mathrm{base}})\\,\mathrm{FPR}}.$$

For $\mathrm{PPV} \in (0, 1]$, clearing the denominator yields $(1 - p\_{\mathrm{base}})\\,\mathrm{FPR}\\,\mathrm{PPV} = p\_{\mathrm{base}}\\,(1 - \mathrm{PPV})(1 - \mathrm{FNR})$, and solving for $\mathrm{FPR}$ delivers Chouldechova's (2017) exact identity:

$$\mathrm{FPR} = \frac{p\_{\mathrm{base}}}{1 - p\_{\mathrm{base}}} \cdot \frac{1 - \mathrm{PPV}}{\mathrm{PPV}} \cdot (1 - \mathrm{FNR}).$$

*Proof of impossibility under unequal base rates:* Consider two groups $A$ and $B$ with base rates $p\_{\mathrm{base},A}, p\_{\mathrm{base},B} \in (0, 1)$ such that $p\_{\mathrm{base},A} \ne p\_{\mathrm{base},B}$. Suppose predictive parity holds in the imperfect interior ($\mathrm{PPV}\_A = \mathrm{PPV}\_B = v \in (0, 1)$) together with equal false negative rates ($\mathrm{FNR}\_A = \mathrm{FNR}\_B = f < 1$). Then the common positive factor $c := \frac{1 - v}{v}(1 - f) > 0$ cancels cleanly, yielding:

$$\frac{\mathrm{FPR}\_A}{\mathrm{FPR}\_B} = \frac{p\_{\mathrm{base},A} / (1 - p\_{\mathrm{base},A})}{p\_{\mathrm{base},B} / (1 - p\_{\mathrm{base},B})}, \qquad \mathrm{FPR}\_A - \mathrm{FPR}\_B = c\\,\frac{p\_{\mathrm{base},A} - p\_{\mathrm{base},B}}{(1 - p\_{\mathrm{base},A})(1 - p\_{\mathrm{base},B})} \ne 0.$$

Hence $\mathrm{FPR}\_A \ne \mathrm{FPR}\_B$ strictly. Equalizing $\mathrm{PPV}$, $\mathrm{FPR}$, and $\mathrm{FNR}$ simultaneously is therefore mathematically impossible whenever $p\_{\mathrm{base},A} \ne p\_{\mathrm{base},B}$, $0 < \mathrm{PPV} < 1$, and $\mathrm{FNR} < 1$. Notice the exact boundary exception: at $\mathrm{PPV} = 1$, $c = 0$, allowing $\mathrm{FPR}\_A = \mathrm{FPR}\_B = 0$ even when base rates differ and $\mathrm{FNR} > 0$ (zero false alarms with some missed positives).

### 4. Principal Strata and Tian and Pearl (2000) Counterfactual Bounds

For binary treatment $X \in \lbrace 0, 1 \rbrace$ and binary outcome $Y \in \lbrace 0, 1 \rbrace$ under consistency, partition the population into four mutually exclusive principal strata $(Y(1), Y(0))$:

$$s\_{11} := P(Y(1) = 1, Y(0) = 1), \quad s\_{10} := P(Y(1) = 1, Y(0) = 0) = \mathrm{PNS},$$
$$s\_{01} := P(Y(1) = 0, Y(0) = 1), \quad s\_{00} := P(Y(1) = 0, Y(0) = 0),$$

with $s\_{ij} \ge 0$ and $s\_{11} + s\_{10} + s\_{01} + s\_{00} = 1$. Randomized trial marginals fix $p\_1 := P(Y(1) = 1) = s\_{11} + s\_{10}$ and $p\_0 := P(Y(0) = 1) = s\_{11} + s\_{01}$, leaving the causal effect equal to $p\_1 - p\_0 = s\_{10} - s\_{01}$. Non-negativity of $s\_{01}$, $s\_{11}$, and $s\_{00}$ immediately yields the sharp Fréchet-Hoeffding / Tian & Pearl (2000) trial-only interval for $\mathrm{PNS} = s\_{10}$:

$$\max(0,\\; p\_1 - p\_0) \le \mathrm{PNS} \le \min(p\_1,\\; 1 - p\_0).$$

Its width vanishes if and only if $p\_1 \in \lbrace 0, 1 \rbrace$ or $p\_0 \in \lbrace 0, 1 \rbrace$ (the four outer certainty faces). When compatible observational data $(P(X = x, Y = y))$ from the same population are available without assuming monotonicity ($s\_{01} = 0$), Tian and Pearl (2000) sharpen those bounds using the observed joint probabilities: for example, defining Help Necessity (probability of necessity among treated recovered units) $\mathrm{PN} := P(Y(0) = 0 \mid X = 1, Y = 1) = \frac{P(Y(1) = 1, Y(0) = 0, X = 1)}{P(X = 1, Y = 1)}$ yields sharp identification bounds whenever $P(X = 1, Y = 1) > 0$, without ever certifying certainty for a single individual inside the interior.

### 5. Invariant Causal Prediction Guarantee and Missingness-DAG Recoverability

Under Invariant Causal Prediction (Peters, Bühlmann, & Meinshausen 2016), let $\mathcal{E}$ index distinct environments in which an invariant target mechanism holds: for the true direct-cause set $S^\ast := \mathbf{PA}(Y)$, the conditional distribution $Y^{(e)} \mid X\_{S^\ast}^{(e)}$ (and its error law) remains identical across all $e \in \mathcal{E}$ (no direct intervention on $Y$, no shifting hidden confounders of $Y$). For each candidate subset $S$, let a valid level-$\alpha\_{\mathrm{test}}$ test reject the invariance null $H\_{0,S}$ with $\sup\_{e} \mathbb{P}\_{H\_{0,S}}(\text{reject } S) \le \alpha\_{\mathrm{test}}$, and let $\mathcal{A}$ collect all non-rejected subsets. Define $\hat{S}^\ast := \bigcap\_{S \in \mathcal{A}} S$ (treating $\mathcal{A} = \emptyset$ explicitly as a refusal sentinel rather than vacuous intersection). Whenever $S^\ast$ is tested under valid invariance, the event $\hat{S}^\ast \not\subseteq S^\ast$ can happen only if $S^\ast$ itself was falsely rejected ($S^\ast \notin \mathcal{A}$), yielding the exact coverage guarantee:

$$\mathbb{P}\bigl(\hat{S}^\ast \subseteq S^\ast \\;\text{ or }\\; \mathcal{A} = \emptyset\bigr) \ge \mathbb{P}(S^\ast \in \mathcal{A}) \ge 1 - \alpha\_{\mathrm{test}}.$$

Notice what the guarantee does *not* claim: it never forces $\hat{S}^\ast = S^\ast$ (low power yields $\hat{S}^\ast = \emptyset$), and $\mathcal{A} = \emptyset$ refuses causal attribution rather than diagnosing which invariance premise failed.

Similarly, in a missingness DAG (Mohan, Pearl, & Tian 2013) where $V\_o$ denotes always-observed variables, $V\_m$ denotes partially missing variables with binary indicators $R\_m$, and $V\_m^\ast$ denotes the observed proxy version (taking value `NA` when $R\_m = 0$), recovering the target joint law $P(V\_o, V\_m)$ reduces to eliminating missingness indicators by conditional independence. In the simplest **m-MAR** sufficient case where the indicator vector $R$ (collecting the $R\_m$) is jointly independent of the missing variables $V\_m$ given always-observed variables $V\_o$ ($R \perp V\_m \mid V\_o$), recovering the full *joint* distribution $P(V\_o, V\_m) = P(V\_o)\\,P(V\_m^\ast \mid V\_o, R = \mathbf{1})$ (assuming positivity $P(R = \mathbf{1} \mid V\_o) > 0$) requires that joint independence beyond the marginal per-variable equality $P(V\_j \mid V\_o) = P(V\_j^\ast \mid V\_o, R\_j = 1)$ (which follows for each $j$ from $R \perp V\_m \mid V\_o$, whereas marginal per-variable equalities alone do not guarantee joint recoverability across multiple missing variables). Whenever a variable causes its own missingness ($V\_j \to R\_j$, self-masking), or an unmeasured common cause joins $V\_j$ and $R\_j$ without auxiliary shadow variables, the target law is **not recoverable** as a point distribution from observed counts alone, handing control cleanly back to the partial-identification bounds of the preceding chapter.

*Declared limits:* Every identification formula above presupposes that the causal graph, treatment version specification, and missingness arrows reflect real-world physical and institutional structure; algebra amplifies honest premises and faithfully propagates silent omissions alike.

## Bridge

We have traced how honest inquiry measures underdetermination, disciplines tests against peeking and selective reporting, separates seeing from intervening, exposes fairness trade-offs under unequal base rates, and refuses to manufacture individual blame from aggregate ratios. Yet real archives in fog and conflict rarely stop at missing data or hidden confounding: rival sensors, field witnesses, and intelligence desks often deliver *flatly contradictory* sworn claims at the very same instant. Classical logic explodes the moment $A$ and $\neg A$ enter the same file, licensing either arbitrary deletion of the awkward report or anything-goes chaos. [Paraconsistent Quarantines and Conflicting Intelligence](21-paraconsistent-quarantines-and-conflicting-intelligence.md) builds the logical quarantine chamber that lets an institution hold incompatible reports open, audit them independently, and resist premature closure without collapsing into triviality.
