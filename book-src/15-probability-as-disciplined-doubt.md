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

In the first room, a clinic deploys a screening test for a rare, severe disease. Validation panels promised high sensitivity and very few false alarms, yet within weeks the triage desk floods with positive flags that turn out healthy on confirmation. Clinicians blame the software and managers blame fatigue, while nobody counts the crowd of healthy arrivals beside the scarce few who are actually sick.

In the second room, an oversight board watches a live safety trial. Rather than picking one reading date in advance, members check a fixed-horizon chart every week, ready to stop the moment a curve crosses a flattering line. Every row in the log is honest. Yet repeated peeking destroys the chart's claimed error control and dresses random drift in the crown of discovery (Howard et al. 2021; Ramdas et al. 2023).

Book II mapped the physical walls that punish naive plans: bounds, curvature, heavy tails, entropy, absorbing barriers, cascades, finite buffers, and coevolution. Now Book III turns from terrain to the observer standing inside fog. Before framing the right question, auditing noise, bounding missing records, or exposing deception, we need a disciplined grammar of doubt. That grammar is probability.

Its roots are ancient and planetary. Writing in Basel, Jacob Bernoulli named his craft *ars conjectandi sive Stochastice*, adapting Plato's split between exact proof and conjectural aim to incomplete knowledge (Bernoulli 1713; Plato *c.* 360 BCE). Centuries earlier, al-Kindī built cryptanalysis on stable letter counts across long texts (Mrayati, Meer Alam & at-Tayyan 2003). In South Asia, Jaina *syādvāda* tied every claim to an explicit standpoint instead of forcing partial clues into absolutes (Matilal 1981). Why do all three refuse both fake certainty and passive despair? Because honest judgment must price what it does not yet know.

## 1. Probability as a Language of Incomplete Knowledge

Think of "the probability" of an event as a pebble hidden inside an envelope, and every disagreement turns into a charge of bias. Treat probability as a **language** instead, and the room clears at once. Two honest observers can quote different numbers while obeying every rule of the grammar, simply because they condition on different archives, model different mechanisms, or refuse fake precision where clues run thin.

Three legitimate dialects share that grammar:

1. **Physical frequency or propensity:** rooted in repeatable mechanisms or stable reference classes. Across independent trials under a steady chance mechanism, observed shares converge in probability toward the true chance, as Bernoulli's weak law proved (Bernoulli 1713). Coins and al-Kindī's letter counts live here, though long-run frequency stays mute on unique historical bets (Mrayati, Meer Alam & at-Tayyan 2003).
2. **Coherent subjective credence:** fair two-sided betting prices capturing degrees of belief about repeatable or one-off claims, constrained against guaranteed loss (Ramsey 1931 [1926]; de Finetti 1937; Savage 1954).
3. **Imprecise credal intervals:** lower and upper bounds $[\underline{P}(A), \overline{P}(A)]$ spanning admissible laws whenever one sharp decimal fakes precision (Keynes 1921; Ellsberg 1961; Walley 1991). An urn with known equal shares of red and black balls differs structurally from an urn with an undisclosed color split (Ellsberg 1961).

| Dialect | Primary Anchor | Strength | Where It Breaks |
| :--- | :--- | :--- | :--- |
| Physical frequency / propensity | Repeatable trials (Bernoulli 1713) | Links directly to long-run counts | Silent on unique events and shifting regimes |
| Coherent subjective credence | Fair betting prices (Ramsey 1931 [1926]; de Finetti 1937) | Covers unique events consistently | Guarantees coherence, never truth |
| Imprecise credal intervals | Interval $[\underline{P}(A), \overline{P}(A)]$ (Walley 1991) | Refuses false precision (Ellsberg 1961) | Indeterminate without loss rules |

Every dialect still needs a sturdy house, which Andrey Kolmogorov built from three parts (Kolmogorov 1933). First comes a **sample space** $\Omega$ of atomic outcomes, paired with an **event algebra** $\mathcal{F}$, a $\sigma$-algebra listing the yes-or-no questions the archive can answer. Last comes a **probability measure** $\mathbb{P}$ assigning non-negative weights that sum to one on $\Omega$ and add up across countable unions of disjoint events. If a transformer log omits manual overrides, that event sits outside $\mathcal{F}$. No formula can pull its odds out of thin air.

One quiet trap hides beneath additivity. Betting coherence and preference coherence guarantee only **finite additivity** (de Finetti 1937; Savage 1954). Extending additivity to infinite sequences demands Kolmogorov's separate Continuity Axiom, forcing shrinking events with an empty limit to carry vanishing probability (Kolmogorov 1933). Worse for perfectionists, Joseph Halpern built finite Boolean counterexamples showing that Richard Cox's plausibility axioms fail without extra density or infinite-domain rules (Halpern 1999; Cox 1946). Even probability's own foundations invite a skeptical look.

## 2. Dutch Books, Coherence, and the Price of Contradiction

Bruno de Finetti and Frank Ramsey turned those axioms into a sharp bench test (de Finetti 1937; Ramsey 1931 [1926]). **Price your belief, then let an opponent choose either side.**

Suppose a desk quotes two-sided unit-stake ticket prices: $q(A)$ on event $A$ and $q(\neg A)$ on its negation $\neg A$. Because either $A$ happens or $\neg A$ happens, holding both tickets pays exactly one unit in every state of the world. Price the pair below one, and a trader buys both for a risk-free gain. Price it above one, and the trader sells both to the desk, pocketing more than one upfront while paying back exactly one at settlement.

That guaranteed-loss trap is a **Dutch book** (Ramsey 1931 [1926]; de Finetti 1937). Closing it forces coherence: non-negative prices, unit price on $\Omega$, complementarity $q(A) + q(\neg A) = 1$, and additivity across disjoint events, all proved in the Formal Note.

Keep what coherence buys separate from what it cannot touch:

- **Coherence buys internal hygiene.** Call a major flood "nearly impossible," a levee breach "moderate," and a breach without flooding "zero," and you open a Dutch book against your own budget.
- **Coherence never buys accuracy.** Bet calmly and heavily on a falsehood, lightly on its negation, and no bookmaker can arbitrage you. You still march straight into ruin.

How do institutions tie coherent beliefs to unfolding reality? They turn to **strictly proper scoring rules**, under which a forecaster maximizes expected points solely by reporting her true predictive distribution (Brier 1950; Gneiting & Raftery 2007). Bravado loses, and timid hedging loses too. Coherence polices consistency at one instant, while proper scoring polices honesty across repeated forecasts. Still, even honestly scored desks trip over one stubborn inversion.

## 3. Turning Rates Around: Bayes' Theorem and Natural Frequencies

Most dramatic probability blunders flip a single arrow: confusing the odds of seeing a clue *given* a threat with the odds of the threat *given* the clue. A smoke alarm almost always rings during a kitchen fire. Does a ringing alarm prove your house is burning? That depends overwhelmingly on how often burnt toast sets it off compared with real flames.

Reversing that arrow is the core work of **Bayes' theorem** and **Bayesian updating**, which proceeds in three plain steps. Begin with how common a hypothesis is *before* the clue arrives: its **prior**. Weight each rival by how likely the clue looks under that story: its **likelihood**. Then rescale those weights so the updated **posterior** odds sum back to one. That final rescaling step vanishes the instant a flashy sensitivity dazzles a tired room.

Set algebra aside for a moment and picture a cohort of $N$ screened units as a **natural-frequency diagnostic tree**.

![Natural-frequency diagnostic tree](figures/fig-00-gigerenzer-tree.svg)

Read the diagram top to bottom as plain headcounts, not slippery percentages. At the root stand $N$ screened units, where true crises hold a tiny base-rate share $\pi$ while the safe complement $1 - \pi$ fills almost the entire room.

1. **First split (reality before the test):** The cohort divides into $N \cdot \pi$ true crises on the left and $N \cdot (1 - \pi)$ non-crises on the right. Because the threat is rare, the right pool towers over the left.
2. **Second split (test results inside each pool):** Among those $N \cdot \pi$ true crises, sensitivity $\mathrm{TPR}$ catches the true alarms ($\mathrm{TP} = N \cdot \pi \cdot \mathrm{TPR}$) and misses the rest ($\mathrm{FN} = N \cdot \pi \cdot (1 - \mathrm{TPR})$). Among the vast healthy pool, the false-positive rate $\mathrm{FPR}$ triggers false alarms ($\mathrm{FP} = N \cdot (1 - \pi) \cdot \mathrm{FPR}$) while clearing the rest ($\mathrm{TN} = N \cdot (1 - \pi) \cdot (1 - \mathrm{FPR})$).
3. **Convergence (what one alarm means):** At the triage desk, you never see which branch fired. You see only the merged heap of positives, $\mathrm{TP} + \mathrm{FP}$, so the **positive predictive value**, $\mathrm{PPV}$, is simply the share arriving from the left branch: $\mathrm{TP} / (\mathrm{TP} + \mathrm{FP})$.

Watch $N$ cancel straight out of the ratio, leaving only base rate $\pi$, sensitivity $\mathrm{TPR}$, and false-positive rate $\mathrm{FPR}$. When $\pi$ is tiny, $(1 - \pi)$ hugs one, so even a modest $\mathrm{FPR}$ multiplies across nearly the *whole* healthy crowd while $\mathrm{TPR}$ touches only the scarce sick few. No software glitch is needed. False alarms outnumber true alarms whenever prior odds $\pi / (1 - \pi)$ sit below $\mathrm{FPR} / \mathrm{TPR}$.

Do plain counts actually clear the fog in human minds? Gerd Gigerenzer and Ulrich Hoffrage tested the question directly in Study 1 of their classic experiments (Gigerenzer & Hoffrage 1995). Putting numbers in a **natural-frequency format** over one reference tree lifted untrained Bayesian solutions from 16% to 46% against the standard conditional format. Against the short probability format, which gives joint plus marginal odds, scores climbed from 28% to 50%.

Keep the caveat right beside that gain. Even in Study 1's frequency-format tasks, a large share of untrained answers still fell short of full Bayesian reasoning once judged by both process and outcome (Gigerenzer & Hoffrage 1995). Natural frequencies knock down one major bottleneck. They never replace formal checks.

History turns merciless when courts forget base rates and independence. In the English criminal appeal *R v Clark* [2003] EWCA Crim 1020, an expert cited a single infant-death probability of 1 in 8,543, from judgment paragraph 112. Squaring it produced a 1 in 73 million claim for two unexplained deaths in one family. The Royal Statistical Society warned publicly about two elementary errors inside that number (Royal Statistical Society 2001). First, squaring assumed sibling deaths were independent despite shared genes and environment. Second, quoting that rarity without prior odds invited the jury to read a tiny coincidence as proof of guilt without weighing the competing explanation.

Civil law meets the mirror trap in L. Jonathan Cohen's Gatecrasher Paradox (Cohen 1977). Suppose 1,000 spectators sit inside a stadium where only 499 tickets were sold. Pick a seat at random, and bare class odds exceed one-half that the occupant never paid. Yet holding that random person liable solely on crowd prevalence violates basic standards of proof because case-specific weight is absent (Cohen 1977). Base rates calibrate diagnostic updating; they never substitute for individual evidence against a named person.

Science publishing faces the exact same base-rate squeeze, unpacked further in [Chapter 19](19-underdetermination-partial-identification-and-severe-tests.md) (Ioannidis 2005). Low pre-study odds plus flexible testing flood journals with bright false positives.

## 4. Weight of Evidence, Decibans, and Cromwell's Rule

Once an archive collects *several* clues over time, raw Bayes fractions turn sticky. Multiplying ratios hides whether a new report nudged belief an inch or flipped it across ten orders of magnitude. It also obscures how hard the evidence pushes *against* a pet story.

During wartime codebreaking, Alan Turing and I. J. Good cracked that arithmetic snag by switching from multiplication to addition (Good 1950; Good 1979). Each clue $D$ comparing $H\_1$ against rival $H\_0$ carries a **likelihood ratio** measuring how much more likely the clue looks under $H\_1$ than under $H\_0$. Take its logarithm, and Bayes' rule becomes a running sum:

$$\text{posterior log-odds} = \text{prior log-odds} + \text{weight of evidence}.$$

Good named the base-10 version the **deciban**: ten times the base-10 log of the likelihood ratio (Good 1950). It equals one-tenth of a "ban," honoring the Banbury sheets Turing's team used at Bletchley Park (Good 1979). Because base-10 logs count factors of ten, you can read them in your head:

- **Zero decibans** ($\mathrm{LR} = 1$) moves the odds nowhere, however dramatic the memo sounds.
- **Plus ten decibans** ($\mathrm{LR} = 10$) multiplies odds for $H\_1$ tenfold. **Plus twenty** ($\mathrm{LR} = 100$) multiplies them hundredfold.
- **Minus ten decibans** ($\mathrm{LR} = 1/10$) divides odds by ten toward $H\_0$.

When is adding decibans actually legal? Strictly under **conditional independence**: given $H\_1$, and separately given $H\_0$, seeing $D\_1$ must not shift the odds of $D\_2$. Break that rule and arithmetic turns toxic. Three frantic posts copied from one anonymous rumor act like one witness wearing three coats, fabricating certainty out of echoes. That exact independence failure drove the squaring flaw in *R v Clark* [2003] EWCA Crim 1020 (Royal Statistical Society 2001).

Even independent decibans jam when a prior starts welded shut. Dennis Lindley named the safeguard **Cromwell's rule**, after Oliver Cromwell's plea urging an assembly to think it possible they might be mistaken (Lindley 1985). Stamp exact zero or one on a contingent fact, and updating dies on the spot. Zero times any finite stack of decibans stays zero, and one stays one. Cromwell's rule spares tautologies and contradictions, insisting only that revisable empirical claims live strictly inside $(0, 1)$, above a positive floor (Lindley 1985).

Still, Cromwell-safe decibans leave out **evidential weight** (Keynes 1921). Even odds after two coin flips and even odds after ten thousand audited observations print the same bare percentage, yet only one stands firm against surprise.

| Mechanism | Mathematical Form / Scale | What It Protects | How It Fails in Practice |
| :--- | :--- | :--- | :--- |
| Natural-frequency tree | Plain counts $N\pi$, $N(1-\pi)$ (Gigerenzer & Hoffrage 1995) | Exposes false-alarm volume under low base rates | Substantial non-Bayesian errors still persist |
| Weight of evidence (decibans) | $10\log\_{10}(\mathrm{LR})$ (Good 1950; Good 1979) | Turns multiplied evidence into additive steps | Double-counts echoed or correlated clues |
| Cromwell's rule | $P(H) \in (0, 1)$ for contingent hypotheses (Lindley 1985) | Prevents permanent lock at zero or one | Cannot add hypotheses absent from $\mathcal{F}$ |
| Keynesian evidential weight | Depth and volume of relevant evidence (Keynes 1921) | Separates flimsy guesses from tested odds | Hidden when briefs print bare percentages |

## 5. Continuous Peeking, Martingales, and Sequential $e$-Values

Suppose you keep every rule so far: coherent prices, natural-frequency trees, echo-proof decibans, and Cromwell-safe priors. What everyday habit can still wreck your archive overnight? **Peeking until the chart smiles.**

Fixed-horizon tests buy error control through a stiff bargain: pick sample size up front, wait until the final row lands, test *once*, and accept the verdict. Real institutions almost never wait like monks. Safety boards inspect patient charts weekly, engineers watch live sensors, health agencies track outbreaks daily, and product teams stop tests the afternoon a metric ticks green. Every extra look hands random noise another roll of the dice to cross a fixed line and pose as discovery (Howard et al. 2021; Ramdas et al. 2023).

Jean Ville cracked this problem with a deceptively simple metaphor swap (Ville 1939). **Trade passive tail areas for a fair betting game.**

Picture a skeptical auditor testing null hypothesis $H\_0$ with one unit of wealth, $e\_0 = 1$. Before each new datum lands, she places a non-negative bet using only past rows, never peeking ahead and never risking more than her current stake. Under $H\_0$, fair or stingy odds keep her expected wealth from climbing, forming a **nonnegative supermartingale**.

Ville's maximal inequality then hands us a sweeping guarantee (Ville 1939). For any $\alpha \in (0, 1)$, the chance that wealth **ever** hits $1/\alpha$ under *any* data-dependent peeking or stopping rule stays at most $\alpha$ (Shafer 2021).

Modern game-theoretic statistics turns that betting wealth into **sequential $e$-values** and **$e$-processes** (Vovk & Wang 2021; Ramdas et al. 2023; Grünwald, de Heide & Koolen 2024):

- An **$e$-value** is a nonnegative variable that averages at most one under every null law (Vovk & Wang 2021). Dependent $e$-values average safely, while conditionally valid ones multiply across time.
- An **$e$-process** keeps expected evidence at most one at every stopping time across composite null families (Ramdas et al. 2023).
- Across many correlated tests, **`e-BH`** controls the false discovery rate directly from $e$-values under arbitrary dependence (Wang & Ramdas 2022).

Watch out for one infamous symbol clash. Lowercase **$e$-value** means sequential betting evidence (Vovk & Wang 2021; Ramdas et al. 2023). Uppercase **$E$-value** measures how strongly an unmeasured confounder must tie to both exposure and outcome to explain away an observational link (Ding & VanderWeele 2016; VanderWeele & Ding 2017). Swap them, and you confuse peeking safety with confounding resistance.

| Concept | Core Guarantee | Valid Under Optional Stopping? | Primary Failure / Confusion |
| :--- | :--- | :--- | :--- |
| Fixed-horizon $p$-value | Single-look tail probability under $H\_0$ | No; peeking inflates false alarms (Howard et al. 2021) | Treating weekly looks as one test |
| Sequential $e$-value / $e$-process | $\mathbb{E}\_{H\_0}[e\_\tau] \le 1$, Ville bar $1/\alpha$ (Ville 1939; Ramdas et al. 2023) | Yes, under past-only stopping rules | Confusing with confounding $E$-value |
| Confounding $E$-value (VanderWeele & Ding 2017) | Minimum confounding strength nullifying an association | Not a sequential test statistic | Mistaking confounding for betting evidence |

Does anytime validity come free? Never. It charges an honest **width price**: time-uniform confidence sequences stay wider at every finite step than single-look intervals (Howard et al. 2021; Ramdas et al. 2023). A fixed single-batch study pays extra width if it buys peeking flexibility it never uses. Conversely, a live dashboard claiming fixed-horizon narrowness sells precision it already spent.

## 6. Operational Discipline: Where Probability Stops

Step back from the theorems. Inspect any live probability printed in a clinic, trading room, court, or city hall. Three crisp checks keep doubt useful rather than ornamental:

- **In the World:** Does this figure reflect a repeatable mechanism, a coherent bet on a unique event, or an interval over ambiguous models? When rewards attach to the score, evaluated actors adapt around it, turning passive distributions into shifting performative targets where yesterday's neat calibration stops holding (Perdomo et al. 2020).
- **In the Archive:** Pair headline rates with natural-frequency cohort trees (Gigerenzer & Hoffrage 1995), and track correlations so echoes never stack as fresh decibans (Good 1950). Keep contingent priors strictly inside zero and one (Lindley 1985). Separate sequential $e$-values from confounding $E$-values, and swap fixed-horizon claims for Ville-protected $e$-processes whenever teams peek continuously (Vovk & Wang 2021; VanderWeele & Ding 2017; Ville 1939; Ramdas et al. 2023).
- **In the Institution:** Remember that probability works strictly *inside* a declared question and event space $\mathcal{F}$. When reality mutates beyond the logbook, what Georges Canguilhem called *infidélité du milieu*, no formula inside $\mathcal{F}$ computes the missing cause (Canguilhem 1943/1966). Quarantine the unlogged mismatch and widen the event space instead of laundering silence into zero probability. In sparse, shifting records where ornate priors overfit noise, simple transparent heuristics can even beat fancy Bayesian rigs (Brighton & Gigerenzer 2012).

Probability weighs doubt cleanly *once* the right question sits on the table. Putting the right question there first is a harder craft, and it begins before a single row is fitted.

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
