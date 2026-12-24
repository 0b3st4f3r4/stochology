# Artificial Intelligence, Alignment, and Automated Performativity

<figure class="stoch-figure stoch-logo-figure">
  <svg xmlns="http://www.w3.org/2000/svg" width="800" height="132" viewBox="0 0 800 132" fill="none" role="img" aria-label="Stochology BOOK VI · CH47 · Artificial Intelligence, Alignment, and Automated Performativity">
  <defs>
    <linearGradient id="bk6-ch47-bar" x1="2" y1="78" x2="498" y2="78" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#825b00"/>
      <stop offset="52%" stop-color="#f2cb4b"/>
      <stop offset="100%" stop-color="#825b00" stop-opacity="0.28"/>
    </linearGradient>
    <radialGradient id="bk6-ch47-glow" cx="50%" cy="50%" r="52%">
      <stop offset="0%" stop-color="#f2cb4b" stop-opacity="0.44"/>
      <stop offset="55%" stop-color="#f5efd8" stop-opacity="0.34"/>
      <stop offset="100%" stop-color="#825b00" stop-opacity="0"/>
    </radialGradient>
    <linearGradient id="bk6-ch47-ring" x1="22" y1="26" x2="106" y2="106" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#825b00"/>
      <stop offset="52%" stop-color="#f2cb4b"/>
      <stop offset="100%" stop-color="#825b00"/>
    </linearGradient>
    <radialGradient id="bk6-ch47-well" cx="38%" cy="35%" r="65%">
      <stop offset="0%" stop-color="#f5efd8"/>
      <stop offset="100%" stop-color="#f2cb4b"/>
    </radialGradient>
  </defs>
  <g>
    <circle cx="64" cy="66" r="50" fill="url(#bk6-ch47-glow)"/>
    <circle cx="64" cy="66" r="42" stroke="#825b00" stroke-width="1.2" stroke-dasharray="3 3" stroke-opacity="0.48"/>
    <line x1="24" y1="66" x2="104" y2="66" stroke="#825b00" stroke-width="1" stroke-dasharray="4 3" stroke-opacity="0.42"/>
    <line x1="64" y1="26" x2="64" y2="106" stroke="#825b00" stroke-width="1" stroke-dasharray="4 3" stroke-opacity="0.42"/>
    <circle cx="64" cy="66" r="32" stroke="url(#bk6-ch47-ring)" stroke-width="1.8" stroke-opacity="0.9"/>
    <circle cx="71" cy="60" r="22" stroke="#f2cb4b" stroke-width="1.7" stroke-opacity="0.88"/>
    <circle cx="77" cy="55" r="13" stroke="#825b00" stroke-width="1.6" stroke-opacity="0.85"/>
    <path d="M 64 66 L 81 51" stroke="#825b00" stroke-width="1.5" stroke-dasharray="2.5 2"/>
    <circle cx="64" cy="66" r="4.6" fill="#f5efd8" stroke="#825b00" stroke-width="1.8"/>
    <circle cx="64" cy="66" r="1.8" fill="#825b00"/>
    <circle cx="81" cy="51" r="5.2" fill="url(#bk6-ch47-well)" stroke="#825b00" stroke-width="2"/>
    <circle cx="81" cy="51" r="2" fill="#825b00"/>
    <circle cx="38" cy="86" r="3.4" fill="#f5efd8" stroke="#825b00" stroke-width="1.4"/>
  </g>
  <g transform="translate(148, 0)">
    <text x="2" y="27" fill="#825b00" font-family="ui-monospace, 'Cascadia Code', monospace" font-size="10.5" font-weight="700" letter-spacing="1.2">BOOK VI · GREAT ARENAS</text>
    <text x="498" y="27" text-anchor="end" fill="var(--logo-meta, #475569)" font-family="ui-monospace, 'Cascadia Code', monospace" font-size="10.5" font-weight="700" letter-spacing="1.0">CH47 · AI &amp; ALIGNMENT</text>
    <text x="0" y="59" fill="var(--logo-ink, #0f172a)" font-family="system-ui, -apple-system, 'Segoe UI', Roboto, sans-serif" font-size="13.2" font-weight="800" letter-spacing="0.25">ARTIFICIAL INTELLIGENCE, ALIGNMENT, AND AUTOMATED PERFORMATIVITY</text>
    <line x1="2" y1="78" x2="392" y2="78" stroke="url(#bk6-ch47-bar)" stroke-width="1.8"/>
    <circle cx="408" cy="78" r="6.2" stroke="#f2cb4b" stroke-width="1.6" stroke-dasharray="2.2 1.6"/>
    <circle cx="408" cy="78" r="3.8" fill="#f5efd8" stroke="#825b00" stroke-width="2.1"/>
    <circle cx="426" cy="78" r="2.2" fill="#f2cb4b"/>
    <circle cx="442" cy="78" r="2.2" fill="#f2cb4b"/>
    <circle cx="458" cy="78" r="3.8" fill="#f5efd8" stroke="#825b00" stroke-width="1.8"/>
    <circle cx="476" cy="78" r="2.2" fill="#f2cb4b"/>
    <circle cx="492" cy="78" r="3.8" fill="#825b00"/>
    <text x="2" y="104" fill="var(--logo-meta, #475569)" font-family="ui-monospace, 'Cascadia Code', monospace" font-size="9.8" font-weight="600" letter-spacing="0.45">MODEL COLLAPSE · DETECTION BOUNDS · PERFORMATIVE DRIFT · AUTHORITY LAUNDERING</text>
  </g>
  </svg>
</figure>

> Automated judgment never merely describes the world it scores. It harvests uneven human archives, compresses disputed norms into smooth predictions, redirects the behavior of living populations who learn its rules, and hands powerful organizations a plausible screen behind which human discretion hides. Treating scaled computation as a neutral oracle turns statistical fluency into institutional capture before a single failure triggers an alarm.

Put three scenes side by side. In the first, Alan Turing sits behind a teletype proposition in a British journal, replacing the metaphysical riddle of whether machines can think with an operational parlor game judged solely through typed answers (Turing 1950). Five years later, John McCarthy, Marvin Minsky, Nathaniel Rochester, and Claude Shannon draft a summer research proposal asserting as a conjecture that every aspect of learning and intelligence can in principle be described precisely enough for a machine to simulate (McCarthy, Minsky, Rochester, & Shannon 1955). Early optimism treats intelligence as a formal problem waiting for enough speed and symbols.

In the second scene, Marvin Minsky and Seymour Papert open *Perceptrons* and draw simple black-and-white figures across a grid (Minsky & Papert 1969). A single-layer threshold unit can detect local blobs cleanly, yet global properties such as whether a pattern is connected or carries an odd number of active cells slip past any finite local receptive view. Scaling the count of local sensors without altering the architecture leaves the blind spot untouched. Capability ceilings belong to geometry and representation, not just enthusiasm.

In the third scene, a contemporary academic committee, lending officer, or hospital administrator sits beneath a glowing compliance screen. An essay written by a conscientious second-language student arrives stamped with an automated probability of synthetic origin. A triage dashboard emits a continuous stream of risk flags faster than a human staffer can inspect a single chart. A scoring algorithm ranks applicants, applicants reshape their resumes to chase the score, and yesterday's outputs pour back onto the open web to become tomorrow's training corpus. When challenged, the office reaches for the most comfortable sentence in modern bureaucracy: the model recommended it.

The model recommends it, and nobody owns the verdict. [Computing, Cryptography, and Adversarial Protocol Design](46-computing-cryptography-and-adversarial-protocol-design.md) showed how formal protocols defend integrity under hostile faults when trusted boundaries stay crisp. Automated learning dissolves that boundary: inputs are contested human archives, internal weights encode correlation without causal liability, and outputs reshape the populations scored. Earlier chapters introduced isolated pieces: alert fatigue in [Chapter 4](04-the-missing-voices-at-the-table.md) (Wong et al. 2021), expenditure proxies in [Chapter 5](05-when-the-scoreboard-eats-the-mission.md) (Obermeyer et al. 2019), and strategic feedback in [Chapter 31](31-performative-worlds-and-adversarial-adaptation.md) (Perdomo et al. 2020). This chapter reads the whole arena across World, Archive, and Institution when automation starts reshaping collective judgment.

## 1. From the Imitation Game to Stochastic Parrots

The modern ambition to automate judgment rests on a subtle slide from *behavior* to *understanding*, and from *understanding* to *authority*. Turing framed the imitation game deliberately as a substitution of questions (Turing 1950). Rather than debating consciousness inside silicon or nerves, he asked whether an interrogator exchanging written messages could reliably separate a machine from a human respondent. Even in that foundational essay, Turing flagged an engineering surprise that later commentators often ignored: a deterministic machine need not behave predictably to its designer, because small internal state differences cascade beyond casual inspection (Turing 1950).

The Dartmouth summer research proposal sharpened that ambition into a programmatic manifesto (McCarthy, Minsky, Rochester, & Shannon 1955), casting learning and intelligence as tractable tracks of formal description. That framing encouraged builders to separate symbolic processing from the messy institutional and physical worlds where human reasoning earns its stakes. Formal rules operate inside closed games with crisp winning conditions; civic, clinical, and legal judgment unfolds inside open worlds where missing observations, shifting meanings, and irreversible harms refuse closure.

Minsky and Papert provided the first famous mathematical cold shower for naive scaling optimism (Minsky & Papert 1969). Studying linear threshold machines rigorously, they proved that exact geometric predicates such as connectedness and parity cannot be computed by perceptrons constrained to bounded local input patches, regardless of how cleverly weights are tuned. The deeper lesson outlasted the specific architecture they analyzed. Whenever an evaluation benchmark asks only about surface features inside a narrow window, an architecture appears astonishingly capable; the moment deployment asks for global coherence, causal invariance, or accountability across excluded cases, structural limits reappear abruptly.

Modern large language models invert that historical sequence without escaping the structural trap. Rather than hand-coding logic gates, contemporary generative models fit staggering statistical distributions over vast digitized text collections. Emily Bender, Timnit Gebru, Angelina McMillan-Major, and Shmargaret Shmitchell captured the resulting gap with a sharp phrase: **stochastic parrots** (Bender, Gebru, McMillan-Major, & Shmitchell 2021). A language model stitches together word forms according to statistical patterns mined from training text without anchoring those forms to lived perception, communicative intent, or testable reference in the physical world. Fluency is real; comprehension is a projection supplied by human readers evolved to interpret coherent sentences as evidence of a thinking interlocutor (Bender, Gebru, McMillan-Major, & Shmitchell 2021).

Viewing scaled models through the three-plane circuit exposes three coupled risks that fluency hides simultaneously:

1. **Physical and ecological cost (World):** Training and running ever-larger neural architectures consume electricity, water, mineral extraction, and specialized silicon whose environmental burdens fall disproportionately on regions far removed from the laboratories capturing commercial returns (Bender, Gebru, McMillan-Major, & Shmitchell 2021). Digital abstraction conceals thermodynamics.
2. **Representational skew and archive fossilization (Archive):** Because internet scrapes overrepresent wealthy, connected, anglophone, and institutionally vocal populations while omitting undocumented oral traditions and offline dissent, scaling dataset size by vacuuming more of the web freezes present inequalities into seemingly neutral baseline syntax (Bender, Gebru, McMillan-Major, & Shmitchell 2021). Unfiltered scale amplifies whatever speaks loudest online.
3. **Automation deference and accountability confusion (Institution):** When fluent prose sounds balanced and authoritative, busy reviewers mistake syntactic polish for factual grounding and stop checking primary sources. Human meaning-making fills the gap left empty by conditional token probabilities (Bender, Gebru, McMillan-Major, & Shmitchell 2021).

Notice that none of these failures requires a rogue intelligence harboring hostile goals. Ordinary statistical optimization over skewed archives inside competitive institutions suffices to produce systemic distortion. Before speculating about distant scenarios, accountable strategy confronts a concrete feedback loop already operating across live networks: machines eating their own output.

## 2. Recursive Training, Model Collapse, and Synthetic Archive Poisoning

Every archive depends on an external anchor in the physical world. When census takers record actual households, astronomers collect photons, or field biologists measure living trees, new noise enters alongside signal, yet the sample stays tethered to reality. Once generative models saturate the public web with cheap synthetic prose, images, and code, the next generation of scrapers can no longer distinguish attested human observation from statistical echo. Training becomes recursive.

Ilia Shumailov and colleagues analyzed this self-consuming loop mathematically and empirically, naming the degeneration **model collapse** (Shumailov et al. 2024). Two distinct mechanisms drive collapse in tandem. First, **functional approximation error** and **finite-sample estimation error** cause each generation trained on the previous model's samples to lose information from the low-probability tails of the original distribution. Rare events, atypical phrasings, minority idioms, and edge-case anomalies disappear earliest because a finite draw from a fitted model rarely hits low-density regions. Second, as successive generations re-estimate parameters from shrunk draws, variance contracts and the fitted center drifts away from the original population, eventually locking the system onto narrow, repetitive, or degraded modes bearing little resemblance to the human source (Shumailov et al. 2024).

The empirical findings are stark and directly verifiable against the published record (Shumailov et al. 2024). In experiments with OPT-125m trained recursively across five epochs without retaining original human data, perplexity degrades by 20 to 28 points, exhibiting irreversible early tail loss followed by late distribution collapse; conversely, preserving 10% of original training data across ten epochs mitigates collapse (Shumailov et al. 2024). Parallel theoretical analysis by Sina Alemohammad and colleagues generalized this dynamic as Model Autophagy Disorder, demonstrating that even when an unbiased estimator preserves expected covariance across generations as a martingale, finite-sample negative drift on log-variance still forces almost-sure variance collapse without fresh real-world data injection whenever generation sample sizes stay uniformly bounded, or more generally satisfy $\sum\_{k=1}^\infty 1/M\_k = \infty$ (Alemohammad et al. 2023/2024).

In institutional life, model collapse is **synthetic archive poisoning**, striking social margins before headline averages degrade:

- **Tail erasure hits minorities first.** Rare medical cases, low-resource languages, dissenting arguments, and unindexed local histories occupy the clipped tails (Shumailov et al. 2024), disappearing even while common phrases stay fluent.
- **Drift mimics stability.** Pure recursive resampling transfers dispersion from within-generation diversity into unrecognized center displacement; internal checks look neat while drifting away from reality.
- **Harvesting creates a commons tragedy.** Vendors capture scale while polluting the shared web, leaving even conscientious builders dependent on pre-flood attested records.

Defending against synthetic archive poisoning requires **adversarial anti-capture archive architecture**, never hopeful model-hygiene slogans:

| Safeguard Layer | Threat Addressed | Institutional Requirement | Verification Test |
| :--- | :--- | :--- | :--- |
| **Signed non-synthetic reserves** | Unattributed web pollution entering training sets | Air-gapped, time-stamped primary corpora signed at creation (Haber & Stornetta 1991) and segregated from generated streams | Verify seal continuity before admitting any batch |
| **Original-data retention floors** | Irreversible tail loss across recursive epochs | Retain non-synthetic anchor shares across retraining cycles (Shumailov et al. 2024) | Audit exact batch ratios of unmediated primary records |
| **Tail-sensitive minority audits** | Averages hiding erased rare cases | Evaluate drift on low-frequency dialects, rare phenotypes, and dissenting corpora | Track dispersion decay inside pre-registered tail strata |
| **Bitemporal vintage quarantine** | Derivative outputs laundered into ground truth | Tag generator lineage; block synthetic cycles from primary reference sets | Verify ancestor DAG contains zero synthetic loops into gold tests |

Remember the cryptographic boundary from [Computing, Cryptography, and Adversarial Protocol Design](46-computing-cryptography-and-adversarial-protocol-design.md): sealing protects provenance *from sealing forward* (Haber & Stornetta 1991) and cannot verify whether text was copied from a generator before signing. Even so, sealed non-synthetic reserves raise forgery costs sharply above anonymous web scraping.

## 3. The Detection Mirage, Paraphrasing Attacks, and Disparate False Positives

When schools, editors, and regulators discover synthetic text flooding their inboxes, their first reflex is rarely structural provenance. It is to buy a detector: a software classifier promising to stare at an unlabeled essay or memo and announce whether a human or machine wrote it. Unfortunately, statistical detection hits both a hard mathematical ceiling and a devastating social bias.

Start with the best-case cooperative setting. John Kirchenbauer and colleagues designed a statistical watermarking scheme that biases token sampling toward a secret pseudorandom green vocabulary list during generation, enabling verification without holding proprietary model weights (Kirchenbauer et al. 2023). Under cooperative deployment where a model provider embeds the key honestly and users paste raw output unchanged, green-list bias yields detectable signal. Yet real adversaries are neither cooperative nor static.

Vinu Sadasivan and colleagues stress-tested both post-hoc detectors and watermarking schemes against realistic evasion and spoofing threats and established a fundamental impossibility boundary (Sadasivan et al. 2025). The optimal detector's area under the receiver operating characteristic curve (AUROC) is tightly capped by the **total-variation distance** between machine and human text distributions: as generative models improve and total-variation distance shrinks toward zero, even a computationally unbounded optimal detector degrades toward random chance ($1/2$). The Formal Note reproduces the exact sharp integration of that concave envelope. Beyond the static bound, empirical stress tests showed that recursive paraphrasing defeats both post-hoc detectors and watermarks with only modest degradation in text quality, while **spoofing attacks** let adversaries learn enough about watermark behavior to inject machine-like marks into genuine human prose, framing innocent authors as automated cheaters (Sadasivan et al. 2025).

The human damage arrives before models even reach zero total-variation distance. Because commercial detectors rely heavily on surface cues such as perplexity and predictability, they systematically penalize writers whose vocabulary, sentence rhythm, or syntactic range happens to be simpler or more standardized. Weixin Liang and colleagues tested 7 GPT detectors on 91 human-written TOEFL essays and 88 U.S. eighth-grade native essays (Liang et al. 2023). The disparity was staggering: detectors falsely flagged a mean of 61.22% of non-native essays as AI-generated, with at least one of the 7 detectors flagging 89 of 91 (97.80%) and all 7 unanimously misclassifying 18 of 91 (19.78%), while accurately classifying over 90% of native student essays as human-written (Liang et al. 2023).

Hold the impossibility bound and the bias test side by side against the **Arrow Test** introduced in the [Prologue](00-preface.md). Ask *which way* the institutional burden of proof travels:

- Powerful generative vendors emit vast unattributed streams without mandatory cryptographic origin commitments at publication, externalizing authentication onto underfunded teachers, editors, and courts.
- Fragile post-hoc detectors cannot defeat paraphrasing adversaries who hold compute, yet they land hardest on multilingual students, non-native scholars, and writers working outside dominant prestige registers (Liang et al. 2023; Sadasivan et al. 2025).
- Uncritical reliance on a detector score reverses the presumption of good faith: instead of the accuser proving synthetic deception, the flagged non-native author faces an impossible demand to prove a negative against a proprietary black box.

Equating a probabilistic detector output with proof of misconduct violates both mathematical validity and epistemic justice. In high-stakes academic, legal, or journalistic proceedings, **zero punitive sanction should rest solely on a post-hoc synthetic-text detector score**. Authentication must flow forward from attested processes, signed drafting histories, oral or live contestation, and cryptographically anchored publication commitments, rather than backward from brittle stylistic guesses that punish linguistic difference.

## 4. Performative Prediction, Strategic Gaming, and Feedback Homogenization

Even if a model trained on a clean, unpoisoned archive avoided synthetic collapse entirely, deploying it inside automated pipelines activates the **performative prediction**, **strategic classification**, and **unequal social-burden** mechanics developed in [Chapter 31](31-performative-worlds-and-adversarial-adaptation.md) and [Chapter 56](56-when-the-target-reads-the-archer.md) (Perdomo et al. 2020; Hardt, Megiddo, Papadimitriou, & Wootters 2016; Kleinberg & Raghavan 2020; Milli et al. 2019). In automated credit, hiring, pretrial, and recommender loops, "continuous online retraining" can oscillate whenever 1-Wasserstein distribution sensitivity exceeds loss curvature bounds, mistaking a self-induced stable fixed point for optimal accuracy while imposing steeper adaptation costs on disadvantaged applicants.

Two further failure modes break the myth of neutral optimization:

1. **Algorithmic confounding:** Allison Chaney, Brandon Stewart, and Barbara Engelhardt showed via simulation that recommenders retrained on prior-recommendation interactions homogenize user behavior without utility gains, masked by standard held-out offline evaluation (Chaney, Stewart, & Engelhardt 2018).
2. **Proxy divergence:** Smitha Milli, Luca Belli, and Moritz Hardt formalized how engagement proxies (clicks, dwell time) diverge structurally from genuine user value (Milli, Belli, & Hardt 2021), extending Goodhart's target law (Goodhart 1975) and Strathern's audit warning (Strathern 1997).

Overlay group fairness constraints onto those imperfect scores and a hard algebraic wall appears. Alexandra Chouldechova proved that under unequal base-rate prevalence across demographic groups, demanding predictive parity (equal positive predictive value in the non-degenerate interior) makes equal false-positive rates and equal false-negative rates **mathematically incompatible across groups** (Chouldechova 2017). That incompatibility is a theorem about the statistical instrument itself, never a coding glitch awaiting a smarter loss function or a slightly larger neural network. Any institution that markets an automated decision system as simultaneously "equally accurate, equally calibrated, and equally error-balanced" across unequal populations is selling either mathematical ignorance or deliberate public-relations fiction.

Real accountability demands abandoning the illusion of a frictionless fair score. Instead, decision-makers must disclose *which* error burden they chose to equalize, *who* pays the residual disparity, *how* applicants can contest automated feature proxies with real-world evidence, and whether the rule measures causal merit or cheaply gamed artifacts.

## 5. Calibrated Trust, Explanation Limits, and Authority Laundering

When mathematical bounds, model collapse, and strategic gaming expose the fragility of automated systems, defenders almost always offer one soothing phrase: **"human in the loop."** Put a qualified clerk, physician, or judge in front of the screen, display a colorful feature-attribution chart beside the score, and human wisdom will catch every error. In operational reality, placing an overworked person downstream of an opaque high-volume recommender rarely creates reliable oversight. More often, it manufactures **authority laundering**.

Start with human-factors engineering. Raja Parasuraman, Thomas Sheridan, and Christopher Wickens classified automation into four distinct functional stages: information acquisition, information analysis, decision selection, and action implementation (Parasuraman, Sheridan, & Wickens 2000). Automating late stages while hiding raw cues from early stages strips operators of the situational awareness needed to verify whether recommendations fit the physical world. Lisanne Bainbridge identified the companion **ironies of automation** decades earlier: automating routine operations leaves human beings with rare, abrupt, high-stress transients, precisely while depriving them of daily practice needed to handle them skillfully (Bainbridge 1983).

John Lee and Katrina See defined appropriate reliance precisely as **trust calibration**: aligning operator trust to the system's *actual* capability rather than its vendor reputation or polish (Lee & See 2004). Good calibration depends on two properties: *resolution* (how sharply trust tracks changing capability across contexts) and *specificity* (how cleanly trust distinguishes one reliable sub-function from an unreliable neighbor). When organizations wrap systems in blanket reliability badges, both properties collapse, driving two symmetric failures:

- **Misuse (over-reliance):** Trusting the score outside its valid domain, clicking "approve" without inspecting primary records, or blaming the unexpected world when the model fails.
- **Disuse (under-reliance):** Shutting off or ignoring valid alerts after enduring streams of false alarms, losing genuine protective value when a real crisis finally arrives (Lee & See 2004).

Attention capacity makes calibrated reliance brittle under alert overload (deliberate-attention context near $10\text{ bits/s}$, full empirical scope stated once in [Collision at Ten Bits per Second](60-collision-at-ten-bits-per-second.md); Zheng & Meister 2025). That gap clarifies why flooding reviewers collapses careful inspection into reflex, echoing low-prevalence sepsis alert fatigue in [Chapter 4](04-the-missing-voices-at-the-table.md) (Wong et al. 2021) and expenditure proxies in [Chapter 5](05-when-the-scoreboard-eats-the-mission.md) (Obermeyer et al. 2019). As the Formal Note proves algebraically, once arrivals saturate deliberate audit bandwidth, adding a "human approve" checkbox drives the probability of rubber-stamping an error toward certainty.

Can post-hoc "explainability" rescue the exhausted reviewer? Scott Lundberg and Su-In Lee introduced a unified additive feature-attribution framework grounded in cooperative game theory's Shapley values, cleanly satisfying local accuracy, missingness, and consistency for explaining a model's output relative to a baseline (Lundberg & Lee 2017). Yet clarity about *how the model algebra moved* is fundamentally different from causal truth about *how the world works*. When input features correlate heavily with unobserved confounders, protected attributes, or process artifacts, local Shapley bars paint neat, persuasive stories over fragile correlational shortcuts. Worse, sleek bar charts can increase unwarranted human confidence without improving error detection: a clerk gazing at green and red bars feels informed even when the decisive real-world fact never entered the spreadsheet.

Now watch all three breakdowns fuse into **authority laundering**, the defining institutional pathology of automated governance. Authority laundering occurs when executives, boards, or state agencies make value-laden choices about cost thresholds, excluded populations, training shortcuts, and vendor contracts, yet route the resulting harm through an opaque statistical score so responsibility dissolves upon contact with affected citizens. Mark Bovens analyzed accountability as a strict social relationship binding an *actor* to an *accountability forum* with power to inform, interrogate, and impose consequences (Bovens 2007). Authority laundering breaks that loop in two directions simultaneously:

1. **Upward insulation:** Decision-makers deflect judicial or public scrutiny by pointing at proprietary software, statistical complexity, or trade-secret weights, echoing the presumption of computer-evidence dependability examined in the British Post Office Horizon litigation (Christie 2020). As that record showed, treating machine output as presumptively reliable can punish the very people trying to report software faults.
2. **Downward blame absorption:** Madeleine Clare Elish named the human operator stationed beneath imperfect automation a **moral crumple zone** (Elish 2019). Just as a car's front bumper absorbs collision energy to shield the passenger cabin, the nurse, loan clerk, or safety driver who possessed neither design control nor ample audit time absorbs disciplinary firing or public blame when the system fails, preserving executive immunity and vendor sales intact.

Blocking authority laundering requires structural **anti-capture governance**, not voluntary pledges:

- **Non-delegable named principal:** Every consequential automated deployment names a natural person legally answering for false-positive, false-negative, and drift harms; "the algorithm decided" is inadmissible (Bovens 2007).
- **Pre-deployment evidence dossier:** Disclose training provenance, non-synthetic share, base rates, chosen Chouldechova error-rate trade-off (Chouldechova 2017), known out-of-distribution limits, and financially independent external validation.
- **Hard bandwidth budgeting:** Size alert volume to realistic review capacity; approaching saturation triggers narrower scope or pause rather than rubber-stamp queues (Lee & See 2004; Elish 2019).
- **Contestable appeal and raw-fact access:** Affected persons inspect the underlying *raw facts*, not just feature bars (Lundberg & Lee 2017), with empowered human override.
- **Manual competence reserves:** Unassisted drills preserve non-automated fallback skill against deskilling (Bainbridge 1983).
- **Zero detector-only sanctions:** No punitive ruling rests solely on post-hoc detector probabilities (Sadasivan et al. 2025; Liang et al. 2023).

## 6. Domain Boundaries: Where Automated Models Stop Helping

Strategic clarity also requires stating plainly where scaled prediction *genuinely helps* and where it crosses out of its envelope. Automated models deliver durable value inside well-bounded, stationary, low-irreversibility domains equipped with dense ground truth, cheap fast verification, and harmless failure modes: protein folding verified in wet laboratories, spell-checking and rough drafts reviewed by accountable authors, anomaly sorting in high-volume sensor telemetry backed by independent physical interlocks, and formal proof checking where a small independent mathematical kernel rejects invalid steps regardless of how fluently they read.

They cease helping, and actively amplify ruin, wherever five conditions dominate:

- **Synthetic closure:** Public corpora turn recursively self-referential without cryptographically separated primary reserves (Shumailov et al. 2024).
- **Adversarial adaptation without ground-truth separation:** Strategic players paraphrase past detectors or game proxy metrics faster than retraining cycles converge (Sadasivan et al. 2025; Perdomo et al. 2020; Hardt, Megiddo, Papadimitriou, & Wootters 2016).
- **Non-stationary structural breaks:** Rare crises violate every historical correlation encoded in training weights, exposing local pattern-matching ceilings reminiscent of classic geometric limitations (Minsky & Papert 1969).
- **Moral and redistributive trade-offs:** Competing fairness criteria cannot hold simultaneously across unequal prevalences (Chouldechova 2017); hiding a political value choice inside a scalar score suppresses democratic contestation.
- **Irreversible coercive stakes:** Depriving liberty, clinical care, asylum, or livelihood solely on correlational scores without raw-record contestation and named liability turns error into institutional violence (Bovens 2007; Christie 2020; Liang et al. 2023).

| Plane | Characteristic Failure Mode | Anti-Capture Safeguard | Falsifiable Breakdown Signal |
| :--- | :--- | :--- | :--- |
| **World** | Physical energy/water extraction displaced; deskilled operators confronting rare sudden transients | Ecological compute accounting; manual fallback competence drills; bounded operating envelopes | Unassisted recovery time exceeds physical hazard horizon during blind simulation |
| **Archive** | Synthetic archive poisoning; tail erasure of minority corpora; performative confounding in test splits | Provenance-signed non-synthetic reserves; stratified tail-dispersion audits; bitemporal vintage quarantine | Dispersion inside registered minority strata drops or synthetic lineages re-enter reference sets |
| **Institution** | Authority laundering; moral crumple zones; disparate post-hoc detector punishment | Named principal liability; bandwidth-capped review queues; raw-fact appeal; ban on detector-only sanctions | Staff override rates collapse under rising alert volume while vendor liability stays capped |

Notice how cleanly every row rejects compensation across planes. An institution cannot trade lower energy cost for erased minority archives, sharper surface fluency for saturated clerk attention, or dazzling Shapley visualizations for zero appeal rights.

## Formal Note

*Notation disambiguation (aligned with [Appendix E](appendix-e-lexicon.md)):* In this note, $M\_k \ge 2$ denotes generation sample size during recursive resampling (disjoint from $M\_{\mathrm{Leontief}}$ and from the machine-output distribution $P\_{\mathrm{gen}}$ used in detection bounds). Population variance $\sigma\_0^2 > 0$ and anchor fraction $\pi\_{\mathrm{real}} \in [0, 1]$ are disjoint from base-rate prevalence $\pi \in (0, 1)$ and group prevalence $\pi\_g$. Total-variation distance $\mathrm{TV} \in [0, 1]$ and Kullback–Leibler divergence $D\_{\mathrm{KL}}(P\_{\mathrm{gen}} \parallel P\_{\mathrm{hum}})$ use explicit probability subscripts. Alert arrival rate $\lambda\_{\mathrm{alert}} > 0$ is disjoint from the linear-quadratic performative regularization parameter $\lambda$. Deliberate audit throughput $C\_{\mathrm{human}} > 0$ and cognitive audit utilization $\rho\_{\mathrm{cog}}$ stay disjoint from data-defect correlation $\rho\_{R,Y}$. All derivations below are purely symbolic identities from stated assumptions, carrying zero invented numeric parameter instantiations. See [Appendix A](appendix-a-mathematics.md) for companion definitions.

### 1. Recursive Resampling, Variance Collapse, and Non-Synthetic Anchor Fixed Points

Following the Gaussian recursive-resampling analysis of model collapse (Shumailov et al. 2024), let the true source population be $\mathcal{N}(\mu\_0, \sigma\_0^2)$ with $\sigma\_0^2 > 0$. Initialize $(\hat{\mu}\_0, \hat{\sigma}\_0^2) = (\mu\_0, \sigma\_0^2)$. At each generation $k \ge 1$, draw an independent sample $X\_{k,1}, \dots, X\_{k,M\_k}$ of size $M\_k \ge 2$ conditionally i.i.d. from $\mathcal{N}(\hat{\mu}\_{k-1}, \hat{\sigma}\_{k-1}^2)$, and compute the sample mean $\hat{\mu}\_k := \frac{1}{M\_k}\sum\_{j=1}^{M\_k} X\_{k,j}$.

*Case A: Fixed-variance or unbiased-variance mean drift.* Suppose the variance stays fixed at $\sigma\_0^2$ (or is estimated via the unbiased estimator $s\_k^2 := \frac{1}{M\_k - 1}\sum\_{j=1}^{M\_k}(X\_{k,j} - \hat{\mu}\_k)^2$ initialized at $s\_0^2 = \sigma\_0^2$, which satisfies $\mathbb{E}[s\_k^2 \mid \mathcal{F}\_{k-1}] = s\_{k-1}^2$ and hence $\mathbb{E}[s\_k^2] = \sigma\_0^2$ by induction). Because increments $\hat{\mu}\_k - \hat{\mu}\_{k-1}$ are conditionally mean zero with conditional variance $s\_{k-1}^2 / M\_k$ and are uncorrelated across generations, the law of total variance gives:

$$\mathrm{Var}(\hat{\mu}\_n) = \sigma\_0^2 \sum\_{k=1}^{n} \frac{1}{M\_k}.$$

Whenever sample sizes stay uniformly bounded ($2 \le M\_k \le M\_{\max}$, giving $\mathrm{Var}(\hat{\mu}\_n) \ge n\sigma\_0^2 / M\_{\max}$, with equality $n\sigma\_0^2 / M$ under constant $M\_k = M$), or more generally whenever $\sum\_{k=1}^\infty 1/M\_k = \infty$, we obtain $\mathrm{Var}(\hat{\mu}\_n) \to \infty$ as $n \to \infty$: the fitted center executes an unbounded random walk. Even for the unbiased variance estimator $s\_k^2$ whose expectation stays constant as a martingale, $\frac{(M\_k - 1)s\_k^2}{s\_{k-1}^2} \mid \mathcal{F}\_{k-1} \sim \chi^2\_{M\_k - 1}$ makes the log-increments $Y\_k := \ln(s\_k^2 / s\_{k-1}^2)$ mutually independent with exact negative logarithmic drift:

$$\mathbb{E}\\!\left[\ln\frac{s\_k^2}{s\_{k-1}^2} \\;\middle|\\; \mathcal{F}\_{k-1}\right] = \psi\\!\left(\frac{M\_k - 1}{2}\right) - \ln\\!\left(\frac{M\_k - 1}{2}\right) < 0,$$

and exact variance $\mathrm{Var}(Y\_k) = \psi\_1\\!\left(\frac{M\_k - 1}{2}\right)$, where $\psi$ and $\psi\_1$ are the digamma and trigamma functions and strict negativity holds by Jensen's inequality on the strictly concave logarithm. Because both $-\mathbb{E}[Y\_k]$ and $\mathrm{Var}(Y\_k)$ scale as $\Theta(1/M\_k)$ uniformly over $M\_k \ge 2$, almost-sure variance collapse ($s\_n^2 \to 0$ a.s.) holds if and only if $\sum\_{k=1}^\infty 1/M\_k = \infty$ (guaranteed for uniformly bounded $M\_k \le M\_{\max}$, since the cumulative negative drift diverges faster than the centered sum's standard deviation; compare Alemohammad et al. 2023/2024). By contrast, if $M\_k$ grows fast enough that $\sum\_{k=1}^\infty 1/M\_k < \infty$, both the drift series and the increment-variance series converge, so $\mathrm{Var}(\hat{\mu}\_n)$ remains bounded and $s\_n^2$ converges almost surely to a strictly positive finite limit.

*Case B: Maximum-likelihood variance shrinkage and second-moment conservation.* Now fit the maximum-likelihood variance $\hat{\sigma}\_k^2 := \frac{1}{M\_k}\sum\_{j=1}^{M\_k}(X\_{k,j} - \hat{\mu}\_k)^2$. Since $\frac{M\_k \hat{\sigma}\_k^2}{\hat{\sigma}\_{k-1}^2} \mid \mathcal{F}\_{k-1} \sim \chi^2\_{M\_k - 1}$, taking iterated expectations gives geometric within-generation variance shrinkage:

$$\mathbb{E}[\hat{\sigma}\_n^2] = \sigma\_0^2 \prod\_{k=1}^{n}\left(1 - \frac{1}{M\_k}\right).$$

Because $1 - 1/M\_k \in [1/2, 1)$ for all $M\_k \ge 2$, this product vanishes as $n \to \infty$ if and only if $\sum\_{k=1}^\infty 1/M\_k = \infty$ (guaranteed whenever $M\_k \le M\_{\max}$; if $\sum\_{k=1}^\infty 1/M\_k < \infty$, $\mathbb{E}[\hat{\sigma}\_n^2]$ converges to a strictly positive limit).

Simultaneously, mean increments have unconditional variance $\mathbb{E}[\hat{\sigma}\_{k-1}^2] / M\_k$, yielding a telescoping sum:

$$\mathrm{Var}(\hat{\mu}\_n) = \sigma\_0^2 \sum\_{k=1}^{n} \frac{1}{M\_k}\prod\_{j=1}^{k-1}\left(1 - \frac{1}{M\_j}\right) = \sigma\_0^2\left[1 - \prod\_{k=1}^{n}\left(1 - \frac{1}{M\_k}\right)\right].$$

Adding the two identities gives exact conservation of total expected second central moment around $\mu\_0$:

$$\mathbb{E}[\hat{\sigma}\_n^2] + \mathrm{Var}(\hat{\mu}\_n) = \sigma\_0^2 \qquad \forall n \ge 0.$$

Under constant $M\_k = M$, within-generation dispersion $\mathbb{E}[\hat{\sigma}\_n^2] = \sigma\_0^2(1 - 1/M)^n \to 0$ collapses geometrically while total dispersion migrates irreversibly into between-run mean displacement $\mathrm{Var}(\hat{\mu}\_n) \to \sigma\_0^2$ (the same asymptotic limits hold whenever $\sum\_{k=1}^\infty 1/M\_k = \infty$).

*Tail erasure.* Even if a run happens to stay centered ($\hat{\mu}\_n = \mu\_0$), once variance contracts to $\hat{\sigma}\_n^2 < \sigma\_0^2$, the probability mass beyond any fixed threshold $z\sigma\_0$ ($z > 0$) decays super-exponentially by the Gaussian Mills ratio bound:

$$\mathbb{P}\\!\left(|X\_n - \mu\_0| > z\sigma\_0 \mid \hat{\mu}\_n = \mu\_0, \hat{\sigma}\_n\right) = 2\Phi\\!\left(-\frac{z\sigma\_0}{\hat{\sigma}\_n}\right) \le \frac{2\hat{\sigma}\_n}{z\sigma\_0\sqrt{2\pi}}\exp\\!\left(-\frac{z^2\sigma\_0^2}{2\hat{\sigma}\_n^2}\right),$$

vanishing vastly faster than $\hat{\sigma}\_n$ itself and explaining why rare tails disappear abruptly before bulk mean shifts draw attention.

*Non-synthetic anchor mixture.* Suppose each generation of constant size $M \ge 2$ draws i.i.d. samples from a mixture assigning weight $\pi\_{\mathrm{real}} \in [0, 1]$ to the attested original law (mean $\mu\_0$, variance $\sigma\_0^2$) and $1 - \pi\_{\mathrm{real}}$ to the previous fitted law (mean $\hat{\mu}\_{k-1}$, variance $\hat{\sigma}\_{k-1}^2$), then fits the sample mean $\hat{\mu}\_k$ and MLE variance $\hat{\sigma}\_k^2$. Writing $d\_k := \hat{\mu}\_k - \mu\_0$, linearity of expectation (requiring no Gaussianity on the mixture itself) gives mixture mean $\mu\_{\mathrm{mix}} = \mu\_0 + (1 - \pi\_{\mathrm{real}})d\_{k-1}$ and mixture variance $\sigma\_{\mathrm{mix}}^2 = \pi\_{\mathrm{real}}\sigma\_0^2 + (1 - \pi\_{\mathrm{real}})\hat{\sigma}\_{k-1}^2 + \pi\_{\mathrm{real}}(1 - \pi\_{\mathrm{real}})d\_{k-1}^2$. Hence:

$$\mathbb{E}[\hat{\sigma}\_k^2 \mid \mathcal{F}\_{k-1}] = \frac{M - 1}{M}\sigma\_{\mathrm{mix}}^2, \qquad \mathbb{E}[d\_k^2 \mid \mathcal{F}\_{k-1}] = (1 - \pi\_{\mathrm{real}})^2 d\_{k-1}^2 + \frac{1}{M}\sigma\_{\mathrm{mix}}^2.$$

Notice the sum contracts directly to $\mathbb{E}[\hat{\sigma}\_k^2 + d\_k^2 \mid \mathcal{F}\_{k-1}] = \pi\_{\mathrm{real}}\sigma\_0^2 + (1 - \pi\_{\mathrm{real}})(\hat{\sigma}\_{k-1}^2 + d\_{k-1}^2)$. Solving the linear fixed-point system yields the unique stationary dispersion and displacement floor for $\pi\_{\mathrm{real}} \in (0, 1]$, and at $\pi\_{\mathrm{real}} = 0$ conditional on the initialized invariant sum $\hat{\sigma}\_0^2 + d\_0^2 = \sigma\_0^2$:

$$\mathbb{E}[\hat{\sigma}\_\star^2] = \frac{(M - 1)\pi\_{\mathrm{real}}(2 - \pi\_{\mathrm{real}})}{1 + (M - 1)\pi\_{\mathrm{real}}(2 - \pi\_{\mathrm{real}})}\sigma\_0^2, \qquad \mathbb{E}[d\_\star^2] = \frac{1}{1 + (M - 1)\pi\_{\mathrm{real}}(2 - \pi\_{\mathrm{real}})}\sigma\_0^2.$$

Checking boundary limits confirms $\mathbb{E}[\hat{\sigma}\_\star^2] + \mathbb{E}[d\_\star^2] = \sigma\_0^2$ identically: at $\pi\_{\mathrm{real}} = 0$, variance vanishes completely ($\mathbb{E}[\hat{\sigma}\_\star^2] = 0$, $\mathbb{E}[d\_\star^2] = \sigma\_0^2$); at $\pi\_{\mathrm{real}} = 1$, standard single-sample MLE is recovered ($\frac{M-1}{M}\sigma\_0^2$ and $\frac{1}{M}\sigma\_0^2$); and any strictly positive non-synthetic anchor $\pi\_{\mathrm{real}} > 0$ prevents expected variance collapse.

### 2. Total-Variation AUROC Detection Upper Bound

Following Sadasivan et al. (2025), let $P\_{\mathrm{gen}}$ (machine text) and $P\_{\mathrm{hum}}$ (human text) be two probability distributions on a measurable space $\mathcal{X}$ with total-variation distance:

$$\mathrm{TV} := \mathrm{TV}(P\_{\mathrm{gen}}, P\_{\mathrm{hum}}) = \sup\_{A \in \mathcal{F}} \bigl\lvert P\_{\mathrm{gen}}(A) - P\_{\mathrm{hum}}(A) \bigr\rvert \in [0, 1].$$

For any (possibly randomized) detector $D$ with rejection regions $D\_t$ indexed by threshold $t$, let $\mathrm{FPR}(t) := P\_{\mathrm{hum}}(D\_t) \in [0, 1]$ and $\mathrm{TPR}(t) := P\_{\mathrm{gen}}(D\_t) \in [0, 1]$. By definition of total variation, $\mathrm{TPR}(t) - \mathrm{FPR}(t) \le \mathrm{TV}$ and $\mathrm{TPR}(t) \le 1$ hold simultaneously at every threshold $t$. Therefore the ROC curve lies weakly below the piecewise-linear concave envelope $g(x) := \min(1,\\; x + \mathrm{TV})$ on $x \in [0, 1]$. Integrating yields the exact impossibility bound:

$$\mathrm{AUROC}(D) \le \int\_0^{1 - \mathrm{TV}} (x + \mathrm{TV})\\,dx + \int\_{1 - \mathrm{TV}}^1 1\\,dx = \frac{1}{2} + \mathrm{TV} - \frac{1}{2}\mathrm{TV}^2.$$

*Tightness and limits.* At $\mathrm{TV} = 0$, the bound equals $1/2$ (no better than random coin flips); at $\mathrm{TV} = 1$, it equals $1$. The bound is strictly increasing in $\mathrm{TV}$ on $[0, 1]$ (derivative $1 - \mathrm{TV} \ge 0$) and is **sharp**: for disjoint atoms $a \ne b$ and shared law $Q$, the mixture pair $P\_{\mathrm{gen}} = \mathrm{TV}\\,\delta\_a + (1 - \mathrm{TV})Q$ and $P\_{\mathrm{hum}} = \mathrm{TV}\\,\delta\_b + (1 - \mathrm{TV})Q$ attains equality exactly. Combining this bound with Pinsker's inequality $\mathrm{TV} \le \min\\!\bigl(1, \sqrt{\frac{1}{2}D\_{\mathrm{KL}}(P\_{\mathrm{gen}} \parallel P\_{\mathrm{hum}})}\bigr)$ gives, for $D\_{\mathrm{KL}} \le 2$:

$$\mathrm{AUROC}(D) \le \frac{1}{2} + \sqrt{\frac{1}{2}D\_{\mathrm{KL}}(P\_{\mathrm{gen}} \parallel P\_{\mathrm{hum}})} - \frac{1}{4}D\_{\mathrm{KL}}(P\_{\mathrm{gen}} \parallel P\_{\mathrm{hum}}),$$

which converges toward $1/2$ as generative imitation narrows distributional divergence. No post-hoc classifier architecture escapes this ceiling.

### 3. Fairness Incompatibility and Rubber-Stamp Degradation Under Alert Fatigue

*Error-rate incompatibility (Chouldechova 2017).* For any demographic group $g$ with positive base-rate prevalence $\pi\_g \in (0, 1)$, false-positive rate $\mathrm{FPR}\_g$, false-negative rate $\mathrm{FNR}\_g < 1$, and positive predictive value $\mathrm{PPV}\_g \in (0, 1)$, Bayes's rule yields:

$$\mathrm{PPV}\_g = \frac{\pi\_g(1 - \mathrm{FNR}\_g)}{\pi\_g(1 - \mathrm{FNR}\_g) + (1 - \pi\_g)\mathrm{FPR}\_g} \iff \mathrm{FPR}\_g = \frac{\pi\_g}{1 - \pi\_g}\cdot\frac{1 - \mathrm{PPV}\_g}{\mathrm{PPV}\_g}\cdot(1 - \mathrm{FNR}\_g).$$

Under predictive parity ($\mathrm{PPV}\_a = \mathrm{PPV}\_b = p^\ast \in (0, 1)$), demanding simultaneously $\mathrm{FPR}\_a = \mathrm{FPR}\_b$ and $\mathrm{FNR}\_a = \mathrm{FNR}\_b$ forces $\frac{\pi\_a}{1 - \pi\_a} = \frac{\pi\_b}{1 - \pi\_b}$, hence $\pi\_a = \pi\_b$. Whenever group prevalences differ, equal calibration/predictive parity cannot coexist with equal false-positive and equal false-negative rates (Chouldechova 2017).

*Attention-saturated rubber-stamping.* Consider an automated screening tool forwarding cases with true prevalence $\pi \in (0, 1)$, false-positive rate $\alpha\_{\mathrm{fp}} > 0$, and false-negative rate $\beta\_{\mathrm{fn}} \in [0, 1)$ at case rate $N\_{\mathrm{cases}} > 0$. Alert arrival rate is $\lambda\_{\mathrm{alert}} = N\_{\mathrm{cases}}\bigl(\pi(1 - \beta\_{\mathrm{fn}}) + (1 - \pi)\alpha\_{\mathrm{fp}}\bigr)$. If verifying each alert deliberately requires mean information processing $b\_{\mathrm{audit}} > 0$ bits against finite reviewer throughput $C\_{\mathrm{human}} > 0$ (contextualized qualitatively by Zheng & Meister 2025 with the caveat stated in Section 5), cognitive audit utilization is $\rho\_{\mathrm{cog}} := \lambda\_{\mathrm{alert}} b\_{\mathrm{audit}} / C\_{\mathrm{human}}$. Under capacity conservation, at most fraction $f\_{\mathrm{insp}} := \min(1, 1/\rho\_{\mathrm{cog}})$ of alerts receives genuine deliberate inspection.

If uninspected alerts default to automated acceptance (**misuse**; Lee & See 2004) while an inspected erroneous recommendation is caught and overridden with probability $r\_{\mathrm{ov}} \in (0, 1]$, the probability that a latent model error escapes human oversight is:

$$P\_{\mathrm{escape}} = (1 - f\_{\mathrm{insp}}) + f\_{\mathrm{insp}}(1 - r\_{\mathrm{ov}}) = 1 - r\_{\mathrm{ov}}\min\\!\left(1,\\; \frac{C\_{\mathrm{human}}}{\lambda\_{\mathrm{alert}} b\_{\mathrm{audit}}}\right).$$

Above saturation ($\rho\_{\mathrm{cog}} > 1$), its partial derivative with respect to alert arrival rate is strictly positive:

$$\frac{\partial P\_{\mathrm{escape}}}{\partial \lambda\_{\mathrm{alert}}} = \frac{r\_{\mathrm{ov}} C\_{\mathrm{human}}}{b\_{\mathrm{audit}}\lambda\_{\mathrm{alert}}^2} > 0, \qquad \lim\_{\lambda\_{\mathrm{alert}} \to \infty} P\_{\mathrm{escape}} = 1.$$

Symmetrically, if collapsed precision ($\mathrm{PPV} \to 0$ as $\pi \to 0^+$) triggers default dismissal of uninspected alerts (**disuse**; Lee & See 2004), genuine-hazard miss probability follows the identical saturation limit.

*Declared limits:* The fluid throughput bound ignores queueing bursts, reviewer fatigue drift over long shifts, alert triage prioritization, and collaborative team checking, making $P\_{\mathrm{escape}}$ a structural lower bound on residual failure risk under unbuffered rubber-stamp sign-off rather than a calibrated workplace prediction.

### 4. Non-Compensatory *Ex-Post* Evaluation

Once an automated deployment episode $t \in \lbrace 1, \dots, T \rbrace$ closes, retrospective audit folds the co-diagnostic pair:

$$\mathcal{D}\_{\mathrm{diag}} := \bigl(M\_{\mathrm{Leontief}},\mkern4mu \Theta\_{\mathrm{basin}}\bigr), \qquad M\_{\mathrm{Leontief}} := \min\bigl(S\_{\mathrm{epi}},\mkern3mu S\_{\mathrm{vital}},\mkern3mu S\_{\mathrm{gov}}\bigr), \qquad \Theta\_{\mathrm{basin}} := \inf\_{1 \le t \le T} \Theta\_{\mathrm{basin}, t}.$$

The minimum is not a weighted sum: benchmark accuracy never offsets saturated clerk bandwidth or absent appeal rights, and $\Theta\_{\mathrm{basin}}$ keeps harms displaced onto non-native writers, minority tail populations, or uncompensated communities visible outside local vendor dashboards. Strictly *ex post*, neither coordinate of $\mathcal{D}\_{\mathrm{diag}}$ ever operates as a live training loss, reward signal, or automated gating cutoff.

## Bridge

Automated systems do not stop at shaping individual scores or classroom essays. The moment synthetic text, laundered citations, engagement-optimized feeds, and collapsed summaries enter the public record, they collide with the oldest battlefield of collective judgment: deciding which witnesses survive, which copies merely echo one hidden root, and who owns the power to name the past. Turning from the predictive engine to the memory system surrounding it, [Archives, Media Ecology, and Narrative Warfare](48-archives-media-ecology-and-narrative-warfare.md) traces authentication from al-Kindī, Valla, and Mabillon through Trouillot's silences, media bias, plural Andean and spatial frameworks, and provenance defenses against narrative flooding.
