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

## 1. Two Water Companies in Soho: Seeing Versus Intervening

In the summer of 1854, two competing water companies ran wooden and iron pipes down the very same south London streets (Snow 1855). One firm, the Southwark and Vauxhall Company, drew its water from the lower Thames tainted with city sewage. Its rival, the Lambeth Company, had recently shifted its intake upstream to Thames Ditton, far above the worst pollution. Neighboring row houses often shared the same air, elevation, climate, occupation, and income, differing solely in which company's stopcock fed the kitchen cistern. In his *On the Mode of Communication of Cholera*, John Snow (1855) realized that this commercial rivalry had accidentally constructed an experiment on a scale no physician could ethically stage.

Snow went door to door verifying which company supplied each stricken household rather than trusting parish averages alone. His Table IX (p. 86) reports mortality during the first seven weeks of the 1854 epidemic, from 8 July to 26 August 1854 (Snow 1855):

| Water Supply Group (8 July to 26 August 1854) | Houses Supplied | Cholera Deaths | Deaths per 10,000 Houses (printed verbatim) |
| :--- | :---: | :---: | :---: |
| Southwark and Vauxhall Company | 40,046 | 1,263 | 315 |
| Lambeth Company | 26,107 | 98 | 37 |
| Rest of London | 256,423 | 1,422 | 59 |

Those figures are reproduced verbatim as printed in Table IX (p. 86) of Snow (1855); direct division of the printed counts is flagged for primary-scan check, especially the Rest of London entry. Even with that archival note in full view, the structural contrast across interlaced streets delivered an unmistakable blow to the prevailing miasma doctrine. People breathing identical London air died at starkly different rates according to the pipe entering their basement.

Nearly a century before Snow carried his notebook through south London, David Hume (1739/1748) exposed the philosophical gap that makes causal inference indispensable. Constant conjunction tells us that event $A$ has repeatedly preceded event $B$ in past experience; it never lets the eye witness a hidden physical necessity binding the two together. Morning cock-crows precede sunrise; barometers fall before storms; umbrellas open alongside rainstorms. Yet silencing the rooster leaves the sun unmoved, pinning a barometer needle fails to calm a gale, and folding every umbrella keeps no street dry.

In modern clinical and operational dashboards, Hume's problem arrives dressed in far subtler clothes. Historical intensive-care charts routinely show that patients receiving a potent vasopressor drug die at higher rates than patients who never receive it. Physicians prescribed the drug selectively to arrivals already sliding into the deepest shock. An algorithm trained purely on passive association sees "drug given" alongside "death occurred" and whispers that withholding the drug would save lives. That advice reads the archive backward because it confuses seeing an action performed under confounding with deliberately changing the rule tomorrow.

Controlled randomization solves that confusion by physically severing the link between baseline frailty and treatment choice (Fisher 1935; Neyman 1923/1990). Snow (1855) exploited a natural substitute: street-by-street interlacing broke the usual entanglement between neighborhood wealth, fouled air, and water source. Whenever an analyst holds neither a coin flip nor a clean pipe swap, causal inference demands explicit structural assumptions stating which arrows connect the world, which hidden paths confound the record, and how missing entries disappear from view.

## 2. Pearl's Three-Rung Ladder and Missingness Graphs

Judea Pearl (2009) organized causal reasoning into three sharply distinct rungs, each asking a question the rung below cannot answer without extra structural assumptions:

![Pearl causal ladder](figures/fig-39-pearl-causal-ladder.svg)

1. **Rung 1 (Association: seeing and predicting):** Passive probability laws extracted from the archive, written $P(Y \mid X = x)$. Rung 1 answers forecast queries ("given that a patient arrived on a vasopressor, what is their mortality risk?"). Strong Rung-1 accuracy never certifies what happens when you push a lever. Worse, naive conditioning on a common effect invents phantom relationships called **collider bias**. Imagine an urgent-care clinic that admits every resident with *either* a high fever *or* a broken wrist, where both events occur independently across town. Inside that waiting room, discovering that a patient does *not* have a broken wrist raises the probability of high fever sharply, manufacturing an artificial negative link purely because the intake door filtered on an "OR" rule (Pearl 2009).
2. **Rung 2 (Intervention: doing and changing):** Active graph surgery written with Pearl's operator $P(Y \mid \mathrm{do}(X = x))$ (Pearl 2009; 2019). Enforcing a uniform policy across the population erases all incoming arrows into $X$ (such as physician guesswork driven by shock severity) while leaving downstream physiological mechanisms untouched. Because $\mathrm{do}(X = x)$ operates on the structural mechanism rather than on passive counts, $P(Y \mid \mathrm{do}(X = x))$ generally differs from $P(Y \mid X = x)$.
3. **Rung 3 (Counterfactuals: asking "what if" for a specific history):** Comparing two mutually exclusive versions of the *same* unit, such as asking whether a particular patient who received treatment and failed to recover by discharge would have recovered had treatment been withheld (Pearl 2009). Potential-outcomes notation expresses the same contrast through unit-level counterfactual responses $(Y(1), Y(0))$, only one of which ever enters reality (Neyman 1923/1990; Rubin 1974; Imbens & Rubin 2015).

Confusing Rung 1 with Rung 2 triggers **Simpson's reversal** whenever an unadjusted aggregate flips the exact opposite direction of every stratum inside it. Suppose a medicine helps both mild patients and severely ill patients individually, yet doctors give it mostly to severe patients whose baseline survival odds are bleak. Pooling both groups blends treated severe cases against untreated mild cases; once the composition gap overwhelms the true biological benefit, the aggregate rate turns negative even though every subgroup benefits.

To recover a Rung-2 effect from passive archive logs via **back-door adjustment**, four requirements must hold simultaneously (Pearl 2009; Imbens & Rubin 2015):

- **Blocked back-door paths without collider damage:** Conditioning on a set $Z$ of pre-treatment confounders must sever every spurious shortcut connecting treatment and outcome without opening a collider or stripping away part of a true causal mediator downstream of treatment.
- **Positivity (overlap):** Every relevant subgroup $Z = z$ must actually experience both treated and untreated histories with non-zero probability; where one option never occurred, no chart can estimate what it would do.
- **Consistency and no interference (SUTVA):** Donald B. Rubin's (1974) and Guido W. Imbens and Donald B. Rubin's (2015) Stable Unit Treatment Value Assumption requires that received treatment correspond to one well-defined version matching the counterfactual label, and that treating one patient or household does not alter the outcome of neighbors (for instance, by draining a finite pool of ward nurses or hospital beds).
- **Archive adjustment is not social action:** Stratifying yesterday's spreadsheet only reweights recorded rows; physical change arrives only when staff alter the live protocol on the floor.

One more structural hazard hides silently across all three rungs: **missing data**. Early statistical taxonomies separated missing completely at random, missing at random, and missing not at random purely by algebraic conditional independence (Rubin 1976). Karthika Mohan, Judea Pearl, and Jin Tian (2013) proved that placing missingness indicators $R\_X, R\_Y$ directly inside causal directed acyclic graphs (**missingness DAGs**, or m-DAGs) exposes what conventional assumptions disguise. When a variable causes its own disappearance from the log (for example, the most severe patients expire before intake paperwork completes, creating an arrow $Y \to R\_Y$), or when an unmeasured confounder drives both dropout and outcome, standard complete-case deletion and naive imputation both fail to recover true causal distributions. Checking recoverability on the m-DAG tells the analyst *before* fitting a single model whether the joint law can be reconstructed from observed rows at all, or whether the archive requires partial-identification bounds instead (Mohan, Pearl, & Tian 2013).

## 3. Transportability, Compound Treatments, and Invariant Causal Prediction

Even a spotless randomized trial leaves an urgent strategic question open: *will the effect measured in last year's trial hold inside next year's city?* A hospital administrator who copies a trial outcome from one health system directly onto a neighborhood with different age structure, bacterial resistance, or nurse staffing commits a quiet leap of faith.

Elias Bareinboim and Judea Pearl (2016) generalized causal identification into **data fusion and transportability** using **selection diagrams**. Rather than treating external validity as a vague warning at the end of a paper, a selection diagram augments the causal graph with explicit square selection nodes pointing at whichever mechanisms (such as baseline comorbidity distribution, healthcare access, or pathogen strain) differ between source population $\Pi$ and target population $\Pi^\ast$. Formal rules determine whether combining a source experiment with target-site passive observations identifies the target interventional effect, or whether unblocked differences across environments bar transfer outright (Bareinboim & Pearl 2016). Notice how directly that discipline mirrors Snow's (1855) caution: South London's interlaced pipes worked because neighborhood selection differed far less across water companies than across distant boroughs.

A second conceptual snare hides inside vague policy verbs. Saying "hire a better teacher," "improve air quality," or "lower blood pressure" leaves the actual intervention ambiguous when dozens of distinct physical recipes produce the same label with different side effects. Formal accounts of **compound treatments** and **treatment-version irrelevance** establish that a causal contrast stays well-defined only when the protocol specifies the actor, target population, exact version or dose, timing, outcome horizon, and spillover limits (Hernán & VanderWeele 2011). Where an analyst proposes intervening on an immutable attribute such as birthplace or historical identity, Pearl (2019) emphasized that $\mathrm{do}(x)$ requires clarifying which downstream manipulable mechanism is actually changed rather than conflating distinct causal questions under one label.

When randomized trials remain impossible or unethical and passive adjustment feels fragile, can variation across distinct environments expose true causal parents automatically? Jonas Peters, Peter Bühlmann, and Nicolai Meinshausen (2016) introduced **Invariant Causal Prediction (ICP)**. Return to two emergency wards running different local habits. In Ward North, nurses press a bedside tally whenever waiting-room noise spikes; in Ward South, remodeling removed that button. A predictive scorecard built in Ward North treats the tally as a strong clue to deterioration, then breaks in Ward South the moment local workflow shifts. Meanwhile, arterial oxygen saturation drives organ injury through stable human physiology across *both* wards, so its conditional link to injury holds steady whenever hospital habits change without directly tampering with the outcome equation.

ICP flips the predictive instinct upside down. Instead of hunting the single feature set with the highest correlation inside one pooled file, ICP tests every candidate subset across multiple environments $e \in \mathcal{E}$ whose interventions shift predictors without altering the target mechanism or hidden confounders, keeps all subsets passing an invariance hypothesis test, and returns their **intersection** $\hat{S}^\ast$ (Peters, Bühlmann, & Meinshausen 2016). Because an intersection shrinks cautiously, reading ICP cleanly requires distinguishing **four separate outcomes**:

1. **Empty surviving family (refusal sentinel):** No candidate subset passes invariance testing. This stops causal claims cold without diagnosing *why* invariance broke: possible culprits include an unmeasured direct cause, direct intervention on the outcome itself, shifting noise variance, or a rare Type I error.
2. **Only the empty set survives:** If the true non-empty causal set was tested under valid assumptions, seeing only the blank set survive implies the true set was rejected too, reflecting low power, weak environmental shifts, constant marginal outcomes, or chance finite-sample rejection.
3. **Multiple surviving sets with empty total intersection:** Competing collinear clues trade places across look-alike environments, leaving zero single variable common to every accepted model. Waving that empty intersection as proof of "zero harm" creates an **agnotological trap** that converts analytical ambiguity into license for neglect.
4. **Non-empty surviving intersection:** Every accepted model contains these candidate direct causes, giving high-confidence causal leads under valid invariance assumptions (Peters, Bühlmann, & Meinshausen 2016).

Keep the boundary equally sharp: a clean randomized trial identifies its causal effect without needing ICP, and neither refusal nor empty intersection ever excuses ignoring visible harm while waiting for cleaner multi-site variation.

## 4. Counterfactual Attribution, Individual Blame, and Proxy Scorecards

After an emergency rule finishes running and a review board convenes, attention shifts from Rung 2 ("does the drug work on average?") to Rung 3 ("did this drug save *this* survivor, or kill *this* patient?"). Two questions anchor legal, medical, and operational accountability on a binary treatment and binary recovery endpoint: **Help Necessity** (among those treated who recovered, what share would have failed to recover without treatment?) and **Harm Necessity** (among those treated who failed to recover, what share would have recovered had treatment been withheld?).

Sort every individual in a population into four hidden principal strata according to their paired potential outcomes $(Y(1), Y(0))$: those who always recover either way, those **helped only by treatment** (whose population share is the **Probability of Necessity and Sufficiency**, or PNS), those **harmed only by treatment**, and those who never recover either way. A clean randomized trial reveals only two marginal averages: the recovery share under treatment and the recovery share under control. Those two numbers cannot pin four hidden shares uniquely; instead, they lock PNS inside **sharp bounds** (Tian & Pearl 2000).

Two structural facts govern Jin Tian and Judea Pearl's (2000) counterfactual bounds. First, trial-only PNS width shrinks to zero *only* along the outer certainty faces where either arm attains zero or complete recovery; across the interior of real trials, two opposite worlds (one where treatment helps many and harms many, another where it helps few and harms few) yield the exact same average treatment effect while disagreeing starkly on who was helped or harmed. Second, fusing a randomized trial with **compatible observational records** from the same population narrows those necessity bounds without requiring the untestable assumption that treatment never harms anyone. Whenever trial and observational data fail compatibility inequalities, the archive itself exposes a hidden violation of shared population or model structure (Tian & Pearl 2000).

That individual-versus-group chasm carries straight into courtroom proof. L. Jonathan Cohen (1977) posed the **Gatecrasher Paradox**: if a rodeo stadium holds 1,000 occupied seats while only 499 paid tickets were sold, 501 spectators entered without paying, clearing a bare majority share. Yet no court may convict a randomly selected spectator on that naked ratio alone, because the archive holds **zero individualized weight of argument** (Keynes 1921) tying *that* person to jumping the turnstile. Far below criminal standards echoed qualitatively in William Blackstone's (1765–1769) maxim preferring to spare ten guilty persons rather than convict one innocent, even civil liability rejects pure group-rate attribution without case-specific proof.

The exact same Rung-1 confusion powers a popular habit in modern automated decision-making: reading feature-explanation bars such as **SHAP** (Lundberg & Lee 2017) or **LIME** (Ribeiro, Singh, & Guestrin 2016) as if the tallest bar on the dashboard named the causal lever to pull in reality. Both tools explain *why an archive predictor produced its score*, not what changes the physical world when you intervene on a variable. Dominik Janzing, Lenon Minorics, and Patrick Blöbaum (2020) proved that feature relevance attribution is inherently a **causal problem**: under confounding or tight proxy correlation, **conditional Shapley** values leak attribution weight onto inert correlated proxies even when the predictor ignores those proxies, while **marginal Shapley** scores distort credit whenever proxies substitute for obscured levers. Pulling on a thermometer proxy lowers the dashboard alert while leaving the patient's fever burning untouched.

## 5. Unequal Base Rates and the Fairness Impossibility Wall

Consider two neighborhoods arriving at the same hospital or courtroom screening system under starkly unequal untreated baseline risk. Neighborhood A bears concentrated pollution, precarious housing, or harsher policing history, driving a higher baseline event rate; Neighborhood B enjoys lower baseline risk. Before certifying any binary risk alert as "fair," auditors commonly check three plain error rates:

- **Positive predictive value (PPV, predictive precision):** among individuals flagged positive by the alert, what fraction truly experiences the adverse event?
- **False positive rate (FPR):** among individuals who do *not* experience the adverse event, what fraction gets mistakenly flagged?
- **False negative rate (FNR):** among individuals who *do* experience the adverse event, what fraction gets silently missed?

Public debate frequently assumes that any disparity across these three rates reflects sloppy engineering or hidden malice inside the scoring formula. Alexandra Chouldechova (2017) proved a much harder mathematical truth directly from Bayes' rule: whenever two groups have unequal base rates ($p\_{\mathrm{base},A} \ne p\_{\mathrm{base},B}$) and the screening rule operates in the imperfect interior (firing positive alerts in both groups, producing some false alarms, and missing some true events), **no algorithm on earth can equalize PPV, FPR, and FNR simultaneously** (Chouldechova 2017).

The real-world stakes burst into public view during ProPublica's audit of the COMPAS recidivism risk instrument in Broward County, Florida (Larson, Mattu, Kirchner, & Angwin 2016). Among defendants who did not reoffend within two years, 44.85% of Black defendants versus 23.45% of white defendants had been labeled higher risk; conversely, among defendants who did reoffend, 47.72% of white defendants versus 27.99% of Black defendants had been labeled lower risk (Larson, Mattu, Kirchner, & Angwin 2016). Holding predictive precision equal across groups with different observed base rates mechanically pushes the discrepancy into false positives, false negatives, or both (Chouldechova 2017).

Notice two crucial subtleties that keep both defenders and critics honest. First, the **exact boundary exception**: an alert that misses some true crises yet commits **zero false alarms** attains perfect predictive precision ($\mathrm{PPV} = 1$) in both groups and can satisfy all three parity rates simultaneously despite unequal base rates. Second, **calibration does not dissolve the dilemma**: ensuring that a predicted risk score matches actual event frequency inside every group still leaves threshold parity colliding straight into unequal base rates once a binary cutoff triggers detention, denial, or aid (Chouldechova 2017).

Sam Corbett-Davies et al. (2017) added the institutional consequence: blindly enforcing one mechanical parity constraint can *harm* the very vulnerable group it purports to protect, and the ethics flip completely between supportive interventions (such as housing aid or preventive clinic visits, where missing someone hurts badly) and punitive holds (such as pretrial detention, where a false alarm destroys liberty). Guided by Georges Canguilhem's (1943/1966) concept of **vital normativity**, evaluating institutions by the lived health of persons rather than bare statistical equilibrium, the honest strategic response is never to tweak a cutoff chasing an impossible algebraic identity. It is to contest biased outcome labels (such as arrest counts masquerading as crime), publish error-cost weights openly, and invest **upstream** in the unequal physical conditions that created the base-rate chasm in the first place.

## 6. Governance of Causal Claims: Waiver Drift, Voice, and Aptness

Causal clarity still collapses inside institutions structured to silence bad news or outsource consequence. Before the *Challenger* space shuttle broke apart on 28 January 1986, sociologist Diane Vaughan (1996) traced how repeated flights with scorched O-ring seals hardened into the **normalization of deviance**: surviving an unmodeled anomaly lowered fear rather than raising margin, until engineers faced an inverted demand on the eve of launch to prove flight was unsafe rather than prove it was safe (Presidential Commission on the Space Shuttle Challenger Accident 1986; Vaughan 1996).

Bengt Holmström (1979) established an economic anchor behind institutional accountability: adding redundant copies of an already-observed signal supplies zero extra incentive information, whereas missing independent observability leaves moral hazard unpriced. To prevent causal warnings from rotting inside silent hierarchies, three pillars must travel together alongside every causal rule: **observability** (truthful, unpruned logs of outcomes and dissent), **authority** (frontline power to pause deployment without needing permission from the sponsor), and **consequence** (decision-makers absorbing liability instead of pushing spillover harm outside the perimeter). Temporary safety waivers require independent review and automatic sunsets so expired exemptions cannot renew themselves by inertia.

Who gets believed when an anomaly hits a hospital ward at three in the morning? Miranda Fricker (2007) identified **testimonial injustice** (discounting a witness because of rank, status, or identity) and **hermeneutical injustice** (lacking shared institutional categories so harms remain unnameable inside official logs), later linking both to organizational **inferential inertia** (Fricker 2020). Pairing Fricker's warning with Stafford Beer's (1972) **algedonic channel**, a direct rapid-escalation wire carrying pain or anomaly signals straight from operational floors past stalling middle layers to top oversight, protects causal discovery from dying in transit.

Finally, Ernest Sosa's (2007; 2015) virtue epistemology keeps causal judgment from collapsing into outcome worship. Sosa distinguishes **accuracy** (hitting the target), **adroitness** (manifesting reliable competence), and **aptness** (hitting the target *because* of competence rather than lucky coincidence, as exposed by Gettier 1963). A reckless commander who ignores confounding, gets bailed out by an unexpected tailwind, and celebrates a successful launch displays accuracy without aptness. Causal science builds adroitness; governance ensures no one mistakes lucky survival for mastery.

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
