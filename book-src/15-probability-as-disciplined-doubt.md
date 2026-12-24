# Probability as Disciplined Doubt

<figure class="stoch-figure stoch-logo-figure">
  <svg xmlns="http://www.w3.org/2000/svg" width="800" height="132" viewBox="0 0 800 132" fill="none" role="img" aria-label="Stochology BOOK III · CH15 · Probability as Disciplined Doubt">
  <defs>
    <linearGradient id="bk3-ch15-bar" x1="2" y1="78" x2="498" y2="78" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#03669c"/>
      <stop offset="52%" stop-color="#4cc9ff"/>
      <stop offset="100%" stop-color="#03669c" stop-opacity="0.28"/>
    </linearGradient>
    <radialGradient id="bk3-ch15-glow" cx="50%" cy="50%" r="52%">
      <stop offset="0%" stop-color="#4cc9ff" stop-opacity="0.44"/>
      <stop offset="55%" stop-color="#e0eef7" stop-opacity="0.34"/>
      <stop offset="100%" stop-color="#03669c" stop-opacity="0"/>
    </radialGradient>
    <linearGradient id="bk3-ch15-branch" x1="28" y1="96" x2="100" y2="30" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#03669c"/>
      <stop offset="55%" stop-color="#4cc9ff"/>
      <stop offset="100%" stop-color="#03669c"/>
    </linearGradient>
    <radialGradient id="bk3-ch15-node" cx="38%" cy="35%" r="65%">
      <stop offset="0%" stop-color="#e0eef7"/>
      <stop offset="100%" stop-color="#4cc9ff"/>
    </radialGradient>
  </defs>
  <g>
    <circle cx="64" cy="66" r="50" fill="url(#bk3-ch15-glow)"/>
    <circle cx="64" cy="66" r="42" stroke="#03669c" stroke-width="1.2" stroke-dasharray="3 3" stroke-opacity="0.45"/>
    <line x1="26" y1="32" x2="102" y2="32" stroke="#03669c" stroke-width="1.4" stroke-dasharray="4 3" stroke-opacity="0.7"/>
    <path d="M 64 26 L 44 54 L 30 88" stroke="#03669c" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/>
    <path d="M 44 54 L 54 88" stroke="#4cc9ff" stroke-width="1.6" stroke-linecap="round"/>
    <path d="M 64 26 L 84 54 L 74 88" stroke="#4cc9ff" stroke-width="1.6" stroke-linecap="round"/>
    <path d="M 84 54 L 98 88" stroke="#03669c" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/>
    <path d="M 30 98 C 46 88, 62 72, 94 36" stroke="url(#bk3-ch15-branch)" stroke-width="2.2" stroke-linecap="round" fill="none"/>
    <circle cx="64" cy="26" r="5.4" fill="url(#bk3-ch15-node)" stroke="#03669c" stroke-width="2"/>
    <circle cx="64" cy="26" r="2.1" fill="#03669c"/>
    <circle cx="44" cy="54" r="4.2" fill="#e0eef7" stroke="#03669c" stroke-width="1.8"/>
    <circle cx="84" cy="54" r="4.2" fill="#e0eef7" stroke="#03669c" stroke-width="1.8"/>
    <circle cx="30" cy="88" r="3.6" fill="#4cc9ff" stroke="#03669c" stroke-width="1.4"/>
    <circle cx="54" cy="88" r="3.4" fill="#e0eef7" stroke="#03669c" stroke-width="1.4"/>
    <circle cx="74" cy="88" r="3.4" fill="#e0eef7" stroke="#03669c" stroke-width="1.4"/>
    <circle cx="98" cy="88" r="3.6" fill="#03669c"/>
    <circle cx="94" cy="36" r="4.4" fill="#e0eef7" stroke="#03669c" stroke-width="1.8"/>
    <circle cx="94" cy="36" r="1.8" fill="#4cc9ff"/>
  </g>
  <g transform="translate(148, 0)">
    <text x="2" y="27" fill="#03669c" font-family="ui-monospace, 'Cascadia Code', monospace" font-size="10.5" font-weight="700" letter-spacing="1.2">BOOK III · FOG &amp; ARCHIVE</text>
    <text x="498" y="27" text-anchor="end" fill="var(--logo-meta, #475569)" font-family="ui-monospace, 'Cascadia Code', monospace" font-size="10.5" font-weight="700" letter-spacing="1.0">CH15 · DOUBT</text>
    <text x="0" y="59" fill="var(--logo-ink, #0f172a)" font-family="system-ui, -apple-system, 'Segoe UI', Roboto, sans-serif" font-size="22" font-weight="800" letter-spacing="0.55">PROBABILITY AS DISCIPLINED DOUBT</text>
    <line x1="2" y1="78" x2="392" y2="78" stroke="url(#bk3-ch15-bar)" stroke-width="1.8"/>
    <circle cx="408" cy="78" r="6.2" stroke="#4cc9ff" stroke-width="1.6" stroke-dasharray="2.2 1.6"/>
    <circle cx="408" cy="78" r="3.8" fill="#e0eef7" stroke="#03669c" stroke-width="2"/>
    <circle cx="426" cy="78" r="2.2" fill="#4cc9ff"/>
    <circle cx="442" cy="78" r="2.2" fill="#4cc9ff"/>
    <circle cx="458" cy="78" r="3.8" fill="#e0eef7" stroke="#03669c" stroke-width="1.8"/>
    <circle cx="476" cy="78" r="2.2" fill="#4cc9ff"/>
    <circle cx="492" cy="78" r="3.8" fill="#03669c"/>
    <text x="2" y="104" fill="var(--logo-meta, #475569)" font-family="ui-monospace, 'Cascadia Code', monospace" font-size="10.3" font-weight="600" letter-spacing="0.5">BERNOULLI &amp; DE FINETTI · DECIBANS · NATURAL FREQUENCIES · VILLE &amp; E-VALUES</text>
  </g>
  </svg>
</figure>

> Probability is neither a badge of omniscience nor a polite shrug before the unknown. It is the ledger by which fallible observers price uncertainty honestly, update belief without slamming doors shut, and refuse to let repeated glances turn silence into proof.

Walk into two rooms that run on numbers yet fail in opposite ways.

In the first room, a regional clinic deploys a screening assay for a rare, severe infection. The assay delivers strong sensitivity and a low false-alarm rate on validation panels. Yet within weeks the triage desk floods with positive flags, most turning out uninfected on confirmation. Clinicians blame the software, administrators blame fatigue, and nobody writes out the plain headcount of healthy people arriving relative to the scarce handful carrying the disease.

In the second room, an oversight board monitors a live safety trial. Rather than committing to one reading date in advance, members inspect a fixed-horizon chart every week, ready to halt the trial the instant a plot crosses a flattering line. Every row is honest, yet repeated looks shatter the chart's claimed error control and turn random drift into premature triumph (Howard et al. 2021; Ramdas et al. 2023).

Book II mapped physical walls that punish naive plans: bounds, curvature, heavy tails, entropy, absorbing barriers, cascades, finite-band buffers, and coevolution. Book III turns from terrain to the observer inside fog. Before asking the right question, auditing noise, bounding missing records, or exposing deception, we need a disciplined grammar of doubt: probability.

Its roots are ancient and planetary. Writing *Ars Conjectandi* in Basel (Bernoulli 1713), Jacob Bernoulli named the craft *ars conjectandi sive Stochastice*, adapting Plato's distinction between exact demonstration and conjectural aim (*Philebus*; Plato *c.* 360 BCE) to incomplete knowledge. Centuries earlier, al-Kindī grounded cryptanalysis in stable empirical letter frequencies across long texts (Mrayati, Meer Alam & at-Tayyan 2003), while Jaina *syādvāda* indexed claims to explicit standpoints rather than forcing partial evidence into absolutes (Matilal 1981). Each refuses both fake certainty and passive despair.

## 1. Probability as a Language of Incomplete Knowledge

Treating "the probability" of an event as a physical mass hiding inside an envelope turns every disagreement into an accusation of bias. Treating probability as a **language** changes the conversation: two honest observers can report different probabilities while obeying every grammatical rule, simply because they condition on different archives, model different mechanisms, or refuse false precision where evidence runs thin.

Three legitimate dialects coexist under that grammar:

1. **Physical frequency or propensity:** tied to repeatable mechanisms or stable reference classes. Bernoulli's weak law of large numbers (Bernoulli 1713) shows that across independent trials under a stable chance mechanism, observed proportions converge in probability toward the underlying chance. Coins and al-Kindī's letter counts (Mrayati, Meer Alam & at-Tayyan 2003) live here, though long-run frequency stays silent on unique historical commitments.
2. **Coherent subjective credence:** fair two-sided betting prices reflecting degrees of belief about repeatable or unique propositions, constrained against guaranteed loss (Ramsey 1931 [1926]; de Finetti 1937; Savage 1954).
3. **Imprecise credal intervals:** lower and upper bounds $[\underline{P}(A), \overline{P}(A)]$ spanning admissible probability laws whenever one exact decimal counterfeits precision (Keynes 1921; Ellsberg 1961; Walley 1991). An urn with known equal shares of red and black balls differs structurally from an urn with an undisclosed color split (Ellsberg 1961).

| Dialect | Primary Anchor | Strength | Where It Breaks |
| :--- | :--- | :--- | :--- |
| Physical frequency / propensity | Repeatable trials (Bernoulli 1713) | Links directly to long-run counts | Silent on unique events and shifting regimes |
| Coherent subjective credence | Fair betting prices (Ramsey 1931 [1926]; de Finetti 1937) | Covers unique events consistently | Guarantees coherence, never truth |
| Imprecise credal intervals | Interval $[\underline{P}(A), \overline{P}(A)]$ (Walley 1991) | Refuses false precision (Ellsberg 1961) | Indeterminate without loss rules |

Every dialect needs an explicit structural home. Andrey Kolmogorov (1933) builds it from a **sample space** $\Omega$ of atomic outcomes, an **event algebra** ($\sigma$-algebra) $\mathcal{F}$ of yes-or-no questions the archive can answer, and a **probability measure** $\mathbb{P}$ assigning non-negative weights summing to one on $\Omega$ and additively across countable unions of disjoint events. If a transformer log omits a field for manual override, "manual override occurred" sits outside $\mathcal{F}$, and no formula can conjure its probability from unlogged rows.

Notice one crucial subtlety beneath additivity. Betting coherence (de Finetti 1937) and preference coherence (Savage 1954) yield **finite additivity**, not automatically countable additivity across infinite sequences; the latter demands Kolmogorov's separate Continuity Axiom requiring shrinking empty-limit events to carry vanishing probability (Kolmogorov 1933). Likewise, Joseph Halpern (1999) constructed finite Boolean counterexamples proving that Richard Cox's plausibility axioms (Cox 1946) fail without extra density or infinite-domain conditions. Probability is a disciplined human instrument whose own foundations invite scrutiny.

## 2. Dutch Books, Coherence, and the Price of Contradiction

Bruno de Finetti (1937) and Frank Ramsey (1931 [1926]) turned probability axioms into an operational bench test: **price your belief and let an opponent pick either side.**

Suppose a desk quotes two-sided unit-stake ticket prices $q(A)$ on event $A$ and $q(\neg A)$ on its negation $\neg A$. Because either $A$ or $\neg A$ occurs, holding both tickets pays exactly one unit in every state. Quote prices summing below one and a counterparty buys both tickets for guaranteed profit. Quote prices summing above one and the counterparty sells both tickets to the desk, collecting more than one upfront and paying exactly one at settlement. That guaranteed-loss trap is a **Dutch book** (Ramsey 1931 [1926]; de Finetti 1937). Closing it forces coherence: non-negative prices, unit price on $\Omega$, complementarity $q(A) + q(\neg A) = 1$, and additivity across disjoint events (proved in the Formal Note).

Keep what coherence accomplishes separate from what it cannot touch:

- **Coherence buys internal hygiene.** An official calling a major flood "nearly impossible," a levee breach "moderate," and a breach without flooding "zero" runs an internal Dutch book against the public budget.
- **Coherence never buys accuracy.** Calmly betting heavily on a falsehood and lightly on its negation stays immune to arbitrage while marching straight into ruin.

To connect coherent beliefs to unfolding reality, institutions rely on **strictly proper scoring rules** (Brier 1950; Gneiting & Raftery 2007), under which forecasters optimize expected score uniquely by reporting their true predictive distribution rather than exaggerating certainty or hedging timidly. Coherence polices consistency at one instant; proper scoring polices honesty across repeated forecasts. Yet even coherent, honestly scored desks trip over the inversion required to update belief from new evidence.

## 3. Turning Rates Around: Bayes' Theorem and Natural Frequencies

Most catastrophic misreadings of probability stem from a single inversion mistake: confusing the probability of seeing a clue *given* a threat with the probability of the threat *given* the clue. A smoke alarm ringing during a kitchen blaze is almost guaranteed; a ringing alarm implying the house is ablaze depends overwhelmingly on how often burnt toast occurs relative to real fires.

Reversing that conditional arrow is the core work of **Bayes' theorem** and **Bayesian updating**. Conceptually, updating proceeds in three plain steps: begin with how common a hypothesis is *before* the new clue arrives (its **prior** probability); weight each rival hypothesis by how probable the observed clue would be if that hypothesis were true (its **likelihood**); and rescale the weighted hypotheses so the updated **posterior** probabilities sum back to one. That rescaling step is what people forget when a flashy diagnostic sensitivity dazzles them.

Instead of memorizing symbols first, look directly at a population cohort of $N$ screened units structured as a **natural-frequency diagnostic tree**.

![Natural-frequency diagnostic tree](figures/fig-00-gigerenzer-tree.svg)

Read the diagram from top to bottom as plain counts, not abstract percentages. Start at the root with $N$ screened units drawn from a setting where true crises represent a small base-rate share $\pi$, far smaller than the safe complement $1 - \pi$.

1. **First split (reality before the test):** The cohort divides into $N \cdot \pi$ true crises on the left and $N \cdot (1 - \pi)$ non-crises on the right. Because the threat is rare, the right-hand pool towers over the left.
2. **Second split (how the test behaves inside each pool):** Among the $N \cdot \pi$ true crises, a test with true-positive rate (sensitivity) $\mathrm{TPR}$ catches $\mathrm{TP} = N \cdot \pi \cdot \mathrm{TPR}$ true alarms and misses $\mathrm{FN} = N \cdot \pi \cdot (1 - \mathrm{TPR})$ false negatives. Among the much larger $N \cdot (1 - \pi)$ non-crises, the same test with false-positive rate $\mathrm{FPR}$ triggers $\mathrm{FP} = N \cdot (1 - \pi) \cdot \mathrm{FPR}$ false alarms and clears $\mathrm{TN} = N \cdot (1 - \pi) \cdot (1 - \mathrm{FPR})$ true negatives.
3. **Convergence (what a positive alarm actually means):** Standing at the alarm desk, you do not know which side of the tree sent the alert. You see only the merged pool of total positive alarms, $\mathrm{TP} + \mathrm{FP}$. The **positive predictive value** ($\mathrm{PPV}$), the posterior probability that an alerted unit is truly a crisis, is simply the fraction of that merged pile coming from the left branch: $\mathrm{TP} / (\mathrm{TP} + \mathrm{FP})$.

Notice why the common size $N$ cancels immediately in the ratio, leaving the algebraic law determined by base rate $\pi$, sensitivity $\mathrm{TPR}$, and false-positive rate $\mathrm{FPR}$. Whenever base rate $\pi$ is tiny, the factor $(1 - \pi)$ is close to one, so even a small $\mathrm{FPR}$ multiplies against almost the *entire* safe population. Meanwhile $\mathrm{TPR}$ multiplies only against the rare true crises. The result is structural, not a glitch in the machine: false alarms outnumber true alarms whenever prior odds $\pi / (1 - \pi)$ sit below the inverse likelihood ratio $\mathrm{FPR} / \mathrm{TPR}$.

Does showing people plain counts over a reference tree genuinely help? Gerd Gigerenzer and Ulrich Hoffrage (1995) tested this directly in their classic Study 1 Bayesian diagnostic tasks. Presenting problems in **natural-frequency format** (plain counts structured over a single reference tree as if from natural sampling, rather than asking participants to gather samples) lifted untrained Bayesian solutions from 16% to 46% compared with the standard probability format (base rate plus conditional probabilities) and from 28% to 50% compared with the short probability format (joint probability plus marginal probability, rather than conditional percentages). Read the accompanying caveat just as carefully as the gain: a substantial share of untrained answers (classified by both reasoning process and outcome) in Study 1's frequency-format conditions still did not qualify as Bayesian solutions (Gigerenzer & Hoffrage 1995). Natural frequencies clear away a major cognitive bottleneck; they do not eliminate reasoning errors or replace formal auditing.

History shows what happens when base rates and independence assumptions disappear inside high-stakes institutions.

In the English criminal trial *R v Clark* [2003] EWCA Crim 1020, an expert witness cited a single-death probability estimate of 1 in 8,543 (judgment paragraph 112) and squared it to claim a joint chance of 1 in 73 million for two unexplained infant deaths in the same family. The Royal Statistical Society (2001) issued a formal public warning explaining two elementary violations inside that dramatic figure: squaring the single-death probability assumed sibling deaths were statistically independent despite shared genetic and environmental factors, and presenting the joint rarity without prior odds invited the jury to treat a tiny likelihood under one hypothesis as proof of guilt without weighing the rarity of the competing hypothesis.

Civil law faces a parallel trap from the opposite direction. In L. Jonathan Cohen's Gatecrasher Paradox (Cohen 1977), suppose 1,000 spectators sit in a stadium where only 499 tickets were sold. Picking a spectator at random yields a naked class probability above one-half that the person entered without paying. Yet holding that random spectator civilly liable strictly on class prevalence offends basic standards of proof because individualized, case-specific weight is absent (Cohen 1977). Class-level base rates calibrate diagnostic updating; they never automatically substitute for case-specific evidence against a named individual.

Scientific publishing suffers the exact same base-rate compression (Ioannidis 2005; unpacked in [Chapter 19](19-underdetermination-partial-identification-and-severe-tests.md)), letting nominal significance inflate false positives whenever pre-study odds stay low and testing grows flexible.

## 4. Weight of Evidence, Decibans, and Cromwell's Rule

Once an archive begins collecting *multiple* clues over time, raw Bayes formulas grow clumsy fast. Multiplying fractions by fractions conceals whether the latest report nudged belief gently or swung it across orders of magnitude, and it hides how much evidence stands *against* an appealing story.

During wartime cryptanalysis, Alan Turing and I. J. Good solved that bookkeeping problem by shifting from multiplication to addition (Good 1950; Good 1979). Every observed clue $D$ comparing hypothesis $H\_1$ against rival $H\_0$ carries a **likelihood ratio** measuring how much more probable the clue is under $H\_1$ than under $H\_0$. Taking its logarithm turns Bayes' rule into plain addition:

$$\text{posterior log-odds} = \text{prior log-odds} + \text{weight of evidence}.$$

I. J. Good (1950) named the base-10 scaled version the **deciban**, ten times the base-10 logarithm of the likelihood ratio, representing a tenth of a "ban" honoring the Banbury sheets used during wartime decipherment recounted by Good (1979). Because base-10 logarithms count factors of ten, the intuition is immediate:

- **Zero decibans** ($\mathrm{LR} = 1$) leaves odds unchanged, however dramatic the phrasing sounds.
- **Plus ten decibans** ($\mathrm{LR} = 10$) multiplies odds in favor of $H\_1$ tenfold; **plus twenty** ($\mathrm{LR} = 100$) multiplies them hundredfold.
- **Minus ten decibans** ($\mathrm{LR} = 1/10$) divides odds by ten toward $H\_0$.

Adding decibans across clues works cleanly strictly under **conditional independence**: given $H\_1$ (and separately given $H\_0$), seeing $D\_1$ must not shift the chance of $D\_2$. Break that condition and arithmetic turns toxic: three alarming posts copied from one anonymous source act like one witness wearing three coats, fabricating certainty out of an echo chamber. The same independence failure drove the squaring flaw exposed by the Royal Statistical Society (2001) in *R v Clark* [2003] EWCA Crim 1020.

Even independent decibans stall when a prior starts completely locked. Dennis Lindley (1985) named the safeguard **Cromwell's rule**, recalling Oliver Cromwell's seventeenth-century plea urging an assembly to think it possible they might be mistaken. Assigning prior probability exactly zero or one to a contingent empirical hypothesis freezes Bayesian updating forever: zero times any finite number of decibans stays zero, and one stays one. Cromwell's rule excludes neither mathematical contradictions nor tautologies (Lindley 1985); it insists only that revisable empirical hypotheses stay strictly inside $(0, 1)$ above a positive interior floor.

Yet even Cromwell-safe decibans omit **evidential weight** (Keynes 1921). Balanced odds after two observations and balanced odds after rich, repeated evidence display the exact same point probability while differing starkly in resilience against surprise.

| Mechanism | Mathematical Form / Scale | What It Protects | How It Fails in Practice |
| :--- | :--- | :--- | :--- |
| Natural-frequency tree | Plain counts $N\pi$, $N(1-\pi)$ (Gigerenzer & Hoffrage 1995) | Exposes false-alarm volume under low base rates | Substantial non-Bayesian errors still persist |
| Weight of evidence (decibans) | $10\log\_{10}(\mathrm{LR})$ (Good 1950; Good 1979) | Turns multiplied evidence into additive steps | Double-counts echoed or correlated clues |
| Cromwell's rule | $P(H) \in (0, 1)$ for contingent hypotheses (Lindley 1985) | Prevents permanent lock at zero or one | Cannot add hypotheses absent from $\mathcal{F}$ |
| Keynesian evidential weight | Depth and volume of relevant evidence (Keynes 1921) | Separates flimsy guesses from tested odds | Hidden when briefs print bare percentages |

## 5. Continuous Peeking, Martingales, and Sequential $e$-Values

Suppose you obey every rule so far: coherent betting prices, natural-frequency trees, decibans guarded against echoed clues, and Cromwell-safe priors. One everyday habit can still wreck your archive overnight: **peeking until the chart looks good.**

Textbook fixed-horizon hypothesis tests buy their error control with a rigid contract. You choose the sample size in advance, wait patiently until every observation arrives, run the test *once*, and live with the verdict. Real institutions almost never operate that way. Safety boards review patient charts every week; engineers watch sensor streams continuously; public-health agencies inspect outbreak counts daily; product teams halt experiments the afternoon a metric ticks green. Every extra look gives random noise another roll of the dice to cross a fixed cutoff and masquerade as discovery (Howard et al. 2021; Ramdas et al. 2023).

Jean Ville (1939) cracked this problem with a deceptively simple shift in metaphor: **replace passive tail areas with a fair betting game.**

Picture a skeptical auditor starting with one unit of non-negative wealth, $e\_0 = 1$, testing a null hypothesis $H\_0$. Before each observation arrives, the auditor picks a non-negative bet using only past data, never peeking ahead and never risking more than current wealth. Under $H\_0$, fair or unfavorable odds keep expected wealth at or below its prior value: a **nonnegative supermartingale**.

Ville's maximal inequality (Ville 1939) delivers a sweeping guarantee: for any $\alpha \in (0, 1)$, the chance that wealth **ever** reaches $1/\alpha$ under *any* data-dependent stopping or peeking rule stays at most $\alpha$ (Shafer 2021).

Modern game-theoretic statistics extends this wealth into **sequential $e$-values** and **$e$-processes** (Vovk & Wang 2021; Ramdas et al. 2023; Grünwald, de Heide & Koolen 2024):

- An **$e$-value** is a nonnegative variable averaging at most one under every null distribution (Vovk & Wang 2021); arbitrary dependent $e$-values can be averaged safely, while conditionally valid ones multiply sequentially.
- An **$e$-process** keeps expected evidence at most one at every stopping time across composite null families (Ramdas et al. 2023).
- Across many correlated hypotheses, **`e-BH`** controls the false discovery rate directly from $e$-values under arbitrary dependence (Wang & Ramdas 2022).

Guard one notorious symbol collision strictly: lowercase **$e$-value** denotes sequential betting evidence (Vovk & Wang 2021; Ramdas et al. 2023), whereas uppercase **$E$-value** measures unmeasured confounding strength needed to explain away an observational association (Ding & VanderWeele 2016; VanderWeele & Ding 2017). Confusing them mixes optional-stopping validity with confounding sensitivity.

| Concept | Core Guarantee | Valid Under Optional Stopping? | Primary Failure / Confusion |
| :--- | :--- | :--- | :--- |
| Fixed-horizon $p$-value | Single-look tail probability under $H\_0$ | No; peeking inflates false alarms (Howard et al. 2021) | Treating weekly looks as one test |
| Sequential $e$-value / $e$-process | $\mathbb{E}\_{H\_0}[e\_\tau] \le 1$, Ville bar $1/\alpha$ (Ville 1939; Ramdas et al. 2023) | Yes, under past-only stopping rules | Confusing with confounding $E$-value |
| Confounding $E$-value (VanderWeele & Ding 2017) | Minimum confounding strength nullifying an association | Not a sequential test statistic | Mistaking confounding for betting evidence |

Anytime validity carries an honest **width price**: time-uniform confidence sequences are strictly wider at every finite horizon than single-look intervals (Howard et al. 2021; Ramdas et al. 2023). A fixed single-batch test pays needless width if it buys stopping flexibility it never uses, whereas live dashboards claiming fixed-horizon narrowness advertise precision they already forfeited.

## 6. Operational Discipline: Where Probability Stops

Step back from the theorems and inspect a live probability figure in any clinic, trading room, court, or municipal desk. Three concrete checks keep doubt disciplined rather than decorative:

- **In the World:** Does the number come from a repeatable physical mechanism, a coherent betting judgment on a unique event, or an interval over ambiguous mechanisms? When stakes attach to the score itself, remember that evaluated actors adapt behavior around published metrics, turning passive distributions into shifting, performative targets where yesterday's stable calibration no longer holds (Perdomo et al. 2020).
- **In the Archive:** Write diagnostic checks as natural-frequency cohort trees alongside any headline percentage (Gigerenzer & Hoffrage 1995); log correlations so echoed reports never stack as independent decibans (Good 1950); clamp contingent priors strictly away from zero and one (Lindley 1985); separate sequential $e$-values (Vovk & Wang 2021) from confounding $E$-values (VanderWeele & Ding 2017); and flag whether repeated peeking requires Ville-protected $e$-processes instead of fixed-horizon claims (Ville 1939; Ramdas et al. 2023).
- **In the Institution:** Recognize that probability governs uncertainty strictly *inside* a declared question and event algebra $\mathcal{F}$. When reality mutates in ways the logbook never anticipated (*infidélité du milieu*; Canguilhem 1943/1966), no formula inside $\mathcal{F}$ computes the missing cause. The archive must quarantine the unlogged mismatch and expand the event space explicitly rather than laundering silence into zero probability. Under sparse, shifting records where fine-tuned priors overfit noise, simple transparent heuristics can even outperform ornate Bayesian machinery (Brighton & Gigerenzer 2012).

Probability is a disciplined tool for weighing doubt *once* the event space and the question are already on the table. Knowing whether you put the *right* question on the table before fitting a single distribution is a prior, harder craft.

## Formal Note

*Symbolic derivations of Dutch-book coherence, sequential likelihood ratios, and anytime-valid *e*-processes; notation matches [Appendix A](appendix-a-mathematics.md) and [Appendix E](appendix-e-lexicon.md).*

### 1. Dutch-Book Coherence and Finite Additivity

Let $\mathcal{F}$ be a finite algebra of events over sample space $\Omega$, and suppose an agent posts two-sided unit-stake ticket prices $q : \mathcal{F} \to \mathbb{R}$, meaning a counterparty may buy or sell any finite combination of contracts where contract $A \in \mathcal{F}$ pays the indicator $\mathbf{1}\_A(\omega) \in \lbrace 0, 1 \rbrace$ at realized state $\omega \in \Omega$ in exchange for price $q(A)$. A **Dutch book** exists if some finite portfolio yields strictly positive net payoff to the counterparty at *every* $\omega \in \Omega$ (strictly negative to the agent). Absence of a Dutch book (**coherence**; Ramsey 1931 [1926]; de Finetti 1937) implies the finite-additivity axioms:

1. **Non-negativity ($q(A) \ge 0$):** If $q(A) < 0$, buying one ticket on $A$ yields payoff $\mathbf{1}\_A(\omega) - q(A) \ge -q(A) > 0$ for every $\omega \in \Omega$.
2. **Normalization ($q(\Omega) = 1$):** For $\Omega$, $\mathbf{1}\_\Omega(\omega) \equiv 1$. Buying one ticket yields $1 - q(\Omega)$ (strictly positive if $q(\Omega) < 1$); selling one ticket yields $q(\Omega) - 1$ (strictly positive if $q(\Omega) > 1$).
3. **Complementarity ($q(A) + q(\neg A) = 1$):** Since $\mathbf{1}\_A(\omega) + \mathbf{1}\_{\neg A}(\omega) \equiv 1$, buying both tickets yields constant payoff $1 - \bigl(q(A) + q(\neg A)\bigr)$ on all $\omega \in \Omega$, while selling both yields $\bigl(q(A) + q(\neg A)\bigr) - 1$. Setting $q(A) + q(\neg A) = 1 - \delta$ ($\delta > 0$) yields guaranteed trader profit $\delta$ by buying both; setting $q(A) + q(\neg A) = 1 + \delta$ ($\delta > 0$) yields guaranteed profit $\delta$ by selling both.
4. **Finite additivity ($q(A \cup B) = q(A) + q(B)$ for disjoint $A \cap B = \emptyset$):** On disjoint $A, B$, $\mathbf{1}\_A(\omega) + \mathbf{1}\_B(\omega) - \mathbf{1}\_{A \cup B}(\omega) \equiv 0$ identically across all three partition cells $A$, $B$, and $(A \cup B)^c$. Buying $A$ and $B$ while selling $A \cup B$ yields constant net payoff $q(A \cup B) - q(A) - q(B)$; reversing the portfolio negates it. Coherence forces $q(A \cup B) = q(A) + q(B)$.

*Scope note:* Dutch-book coherence establishes finite additivity alone; Kolmogorov's (1933) countable additivity on infinite disjoint sequences requires the separate Continuity Axiom ($B\_m \downarrow \emptyset \implies \mathbb{P}(B\_m) \to 0$).

### 2. Bayes' Theorem, Log-Odds, Weight of Evidence, and Decibans

Consider mutually exclusive, exhaustive hypotheses $H\_1, H\_0$ with strictly positive priors $P(H\_1), P(H\_0) \in (0, 1)$, $P(H\_1) + P(H\_0) = 1$, and an observed datum $D \in \mathcal{F}$ carrying strictly positive finite likelihoods $P(D \mid H\_1) > 0$ and $P(D \mid H\_0) > 0$, so $P(D) = P(H\_1)P(D \mid H\_1) + P(H\_0)P(D \mid H\_0) > 0$. By definition of conditional probability,

$$P(H\_1 \mid D) = \frac{P(H\_1)\\,P(D \mid H\_1)}{P(D)}, \qquad P(H\_0 \mid D) = \frac{P(H\_0)\\,P(D \mid H\_0)}{P(D)}.$$

Dividing cancels $P(D)$ and yields **odds form**:

$$\frac{P(H\_1 \mid D)}{P(H\_0 \mid D)} = \frac{P(H\_1)}{P(H\_0)} \cdot \frac{P(D \mid H\_1)}{P(D \mid H\_0)}.$$

Defining the **likelihood ratio** $\mathrm{LR}(D) := P(D \mid H\_1) / P(D \mid H\_0) > 0$, taking natural logarithms yields the additive **weight of evidence** (Good 1950):

$$\ln\\!\frac{P(H\_1 \mid D)}{P(H\_0 \mid D)} = \ln\\!\frac{P(H\_1)}{P(H\_0)} + \mathrm{WoE}(D), \qquad \mathrm{WoE}(D) := \ln\\!\frac{P(D \mid H\_1)}{P(D \mid H\_0)}.$$

Rescaling to base-10 logarithms and multiplying by $10$ defines **decibans** (Good 1950; Good 1979):

$$W(D) := 10\log\_{10}\\!\frac{P(D \mid H\_1)}{P(D \mid H\_0)} = \frac{10}{\ln 10}\\,\mathrm{WoE}(D).$$

Thus $\mathrm{LR} = 10$ gives $W = 10$ decibans, $\mathrm{LR} = 100$ gives $W = 20$ decibans, and $\mathrm{LR} = 1$ gives $W = 0$ decibans. For a sequence $D\_1, \dots, D\_k$ that is **conditionally independent** under both $H\_1$ and $H\_0$, joint likelihood ratios factor as $\prod\_{j=1}^k \mathrm{LR}(D\_j)$, so total weight of evidence sums cleanly: $W(D\_1, \dots, D\_k) = \sum\_{j=1}^k W(D\_j)$. Failure of conditional independence invalidates naive addition and requires computing the full joint likelihood ratio $P(D\_1, \dots, D\_k \mid H\_1) / P(D\_1, \dots, D\_k \mid H\_0)$.

For binary diagnostic screening over a cohort of size $N > 0$ with prevalence $\pi \in (0, 1)$, sensitivity $\mathrm{TPR} = P(+ \mid H\_1) \in (0, 1]$, and false-positive rate $\mathrm{FPR} = P(+ \mid H\_0) \in (0, 1)$, the natural-frequency counts $\mathrm{TP} = N\pi\cdot\mathrm{TPR}$ and $\mathrm{FP} = N(1 - \pi)\cdot\mathrm{FPR}$ yield:

$$\mathrm{PPV} = \frac{\mathrm{TP}}{\mathrm{TP} + \mathrm{FP}} = \frac{\pi\cdot\mathrm{TPR}}{\pi\cdot\mathrm{TPR} + (1 - \pi)\cdot\mathrm{FPR}} = \left(1 + \frac{\mathrm{FPR}}{\mathrm{TPR}}\cdot\frac{1 - \pi}{\pi}\right)^{-1}.$$

Consequently, $\mathrm{PPV} < 1/2$ holds strictly whenever $\pi / (1 - \pi) < \mathrm{FPR} / \mathrm{TPR}$.

### 3. Cromwell's Rule Positivity and Simplex Interior Clamping

Maintain hypotheses $H\_0$ and $H\_1 = \neg H\_0$ with finite likelihoods $P(D \mid H\_0), P(D \mid H\_1) \in [0, \infty)$ such that $P(D) = P(H\_0)P(D \mid H\_0) + \bigl(1 - P(H\_0)\bigr)P(D \mid H\_1) > 0$. Evaluating Bayes' rule directly at dogmatic boundaries proves **irreversibility** (Lindley 1985):

- If $P(H\_0) = 0$ (so $P(H\_1) = 1$ and $P(D \mid H\_1) > 0$), then $P(H\_0 \mid D) = \frac{0 \cdot P(D \mid H\_0)}{0 + 1 \cdot P(D \mid H\_1)} = 0$ for every finite likelihood $P(D \mid H\_0)$.
- If $P(H\_0) = 1$ (so $P(H\_1) = 0$ and $P(D \mid H\_0) > 0$), then $P(H\_0 \mid D) = \frac{1 \cdot P(D \mid H\_0)}{1 \cdot P(D \mid H\_0) + 0} = 1$ for every finite likelihood $P(D \mid H\_1)$.

To preserve revisability across $m \ge 2$ mutually exclusive, empirically contingent hypotheses with raw prior vector $q = (q\_1, \dots, q\_m)$ ($q\_j \ge 0$, $\sum\_{j=1}^m q\_j = 1$), choose an interior floor $0 < \varepsilon\_{\mathrm{floor}} < 1/m$ and apply exact affine convex-mixture shrinkage:

$$p\_j' = (1 - m\varepsilon\_{\mathrm{floor}})\\,q\_j + \varepsilon\_{\mathrm{floor}}, \qquad j = 1, \dots, m.$$

Summing yields $\sum\_{j=1}^m p\_j' = (1 - m\varepsilon\_{\mathrm{floor}})\sum\_{j=1}^m q\_j + m\varepsilon\_{\mathrm{floor}} = 1$. Since $0 \le q\_j \le 1$ and $1 - m\varepsilon\_{\mathrm{floor}} > 0$, every updated coordinate satisfies $p\_j' \in [\varepsilon\_{\mathrm{floor}},\mkern3mu 1 - (m - 1)\varepsilon\_{\mathrm{floor}}] \subset (0, 1)$, preventing boundary lock while preserving normalization (reducing to $[\varepsilon\_{\mathrm{floor}}, 1 - \varepsilon\_{\mathrm{floor}}]$ when $m = 2$). Note that naive elementwise clipping followed by division violates the floor whenever any coordinate is lifted upward.

### 4. Ville's Maximal Inequality and Sequential $e$-Values vs. Confounding $E$-Values

Let $(\Omega, \mathcal{F}, (\mathcal{F}\_t)\_{t \ge 0}, \mathbb{P})$ be a filtered probability space and let $(e\_t)\_{t \ge 0}$ be an adapted, integrable, **nonnegative supermartingale**: $e\_t \ge 0$ a.s., $e\_0 = 1$ (more generally $\mathbb{E}[e\_0] \le 1$), and $\mathbb{E}[e\_{t+1} \mid \mathcal{F}\_t] \le e\_t$ a.s. for all $t \ge 0$. Fix any $\alpha \in (0, 1)$ and define the hitting stopping time $\tau := \inf\lbrace t \ge 0 : e\_t \ge 1/\alpha \rbrace$ (with $\inf \emptyset := +\infty$).

**Theorem (Ville 1939).** *For every $\alpha \in (0, 1)$,*

$$\mathbb{P}\\!\left(\exists t \ge 0 : e\_t \ge \frac{1}{\alpha}\right) \le \alpha.$$

*Proof.* For any finite integer horizon $T \ge 0$, define the bounded stopping time $\tau\_T := \min(\tau, T)$. Observe that for every $t \ge 0$, the event $\lbrace \tau > t \rbrace$ belongs to $\mathcal{F}\_t$, and $e\_{\tau\_{t+1}} - e\_{\tau\_t} = \mathbf{1}\_{\lbrace \tau > t \rbrace}(e\_{t+1} - e\_t)$. Taking expectations and conditioning on $\mathcal{F}\_t$ gives:

$$\mathbb{E}[e\_{\tau\_{t+1}} - e\_{\tau\_t}] = \mathbb{E}\\!\left[\mathbf{1}\_{\lbrace \tau > t \rbrace}\\,\mathbb{E}[e\_{t+1} - e\_t \mid \mathcal{F}\_t]\right] \le 0.$$

Telescoping from $t = 0$ to $T - 1$ yields $\mathbb{E}[e\_{\tau\_T}] \le \mathbb{E}[e\_0] \le 1$. On the event $\lbrace \tau \le T \rbrace$, nonnegativity and the definition of $\tau$ imply $e\_{\tau\_T} = e\_\tau \ge 1/\alpha$. Applying Markov's inequality to the nonnegative random variable $e\_{\tau\_T}$ gives:

$$\mathbb{P}(\tau \le T) \le \mathbb{P}\\!\left(e\_{\tau\_T} \ge \frac{1}{\alpha}\right) \le \alpha\\,\mathbb{E}[e\_{\tau\_T}] \le \alpha.$$

Because the nested events $\lbrace \tau \le T \rbrace$ increase monotonically to $\lbrace \tau < \infty \rbrace = \lbrace \exists t \ge 0 : e\_t \ge 1/\alpha \rbrace$ as $T \to \infty$, continuity of probability from below yields $\mathbb{P}(\exists t \ge 0 : e\_t \ge 1/\alpha) = \lim\_{T \to \infty} \mathbb{P}(\tau \le T) \le \alpha$. $\square$

*Sequential $e$-values:* A nonnegative random variable $e$ is a valid **$e$-value** for composite null family $\mathcal{P}\_0$ if $\sup\_{P \in \mathcal{P}\_0} \mathbb{E}\_P[e] \le 1$ (Vovk & Wang 2021). Given sequentially valid increments satisfying $\mathbb{E}\_P[e\_s \mid \mathcal{F}\_{s-1}] \le 1$ for all $P \in \mathcal{P}\_0$, the running product $E\_t = \prod\_{s=1}^t e\_s$ ($E\_0 = 1$) forms a nonnegative supermartingale under every $P \in \mathcal{P}\_0$, inheriting Ville's $1/\alpha$ boundary across stopping times (Ramdas et al. 2023). Arbitrary dependent $e$-values lacking conditional validity cannot be multiplied safely; instead, convex mixtures $\sum\_{k=1}^K w\_k e\_k$ ($w\_k \ge 0$, $\sum w\_k = 1$) preserve $\mathbb{E}\_P[\cdot] \le 1$ unconditionally (Vovk & Wang 2021). (See Section 6 above and [Chapter 19](19-underdetermination-partial-identification-and-severe-tests.md) Formal Note §4 for disambiguation from the confounding $E$-value; Ding & VanderWeele 2016; VanderWeele & Ding 2017.)

*Declared limits:* Ville's inequality bounds Type I error under optional stopping only when the null family $\mathcal{P}\_0$ actually contains the true data-generating process and betting weights remain $\mathcal{F}\_{t-1}$-predictable. Heavy-tailed shocks violating null moment bounds, unlogged events outside $\mathcal{F}\_t$, and reactive feedback shifting the distribution as stakes rise (Perdomo et al. 2020) all fall outside passive probability guarantees.

## Bridge

Disciplined doubt gives an observer a coherent betting grammar, natural-frequency trees that expose false-alarm volume, additive decibans guarded against echoed clues, Cromwell positivity against dogmatic certainty, and Ville-protected sequential $e$-values safe against continuous peeking. Every single one of those instruments shares a quiet premise: it operates *inside* a sample space and a question that someone already chose. If that opening question omits exposed populations, hides external harm, or locks onto the wrong threat script before the first record arrives, infinite data and flawless Bayesian arithmetic only polish the mistake. [Asking the Right Question Before the Data](16-asking-the-right-question-before-the-data.md) steps upstream of probability and estimation to examine abduction, Type III error, Stirling's incertitude matrix, and intelligence framing failures.
