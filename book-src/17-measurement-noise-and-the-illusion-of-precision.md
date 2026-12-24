# Measurement, Noise, and the Illusion of Precision

<figure class="stoch-figure stoch-logo-figure">
  <svg xmlns="http://www.w3.org/2000/svg" width="800" height="132" viewBox="0 0 800 132" fill="none" role="img" aria-label="Stochology BOOK III · CH17 · Measurement, Noise, and the Illusion of Precision">
  <defs>
    <linearGradient id="bk3-ch17-bar" x1="2" y1="78" x2="498" y2="78" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#03669c"/>
      <stop offset="52%" stop-color="#4cc9ff"/>
      <stop offset="100%" stop-color="#03669c" stop-opacity="0.28"/>
    </linearGradient>
    <radialGradient id="bk3-ch17-glow" cx="50%" cy="50%" r="52%">
      <stop offset="0%" stop-color="#4cc9ff" stop-opacity="0.42"/>
      <stop offset="55%" stop-color="#e0eef7" stop-opacity="0.58"/>
      <stop offset="100%" stop-color="#03669c" stop-opacity="0"/>
    </radialGradient>
    <linearGradient id="bk3-ch17-arc" x1="22" y1="26" x2="106" y2="106" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#4cc9ff"/>
      <stop offset="58%" stop-color="#03669c"/>
      <stop offset="100%" stop-color="#03669c" stop-opacity="0.45"/>
    </linearGradient>
    <radialGradient id="bk3-ch17-well" cx="38%" cy="35%" r="65%">
      <stop offset="0%" stop-color="#e0eef7"/>
      <stop offset="100%" stop-color="#4cc9ff"/>
    </radialGradient>
  </defs>
  <g>
    <circle cx="64" cy="66" r="50" fill="url(#bk3-ch17-glow)"/>
    <circle cx="64" cy="66" r="42" stroke="#03669c" stroke-width="1.2" stroke-dasharray="3 3" stroke-opacity="0.46"/>
    <circle cx="64" cy="66" r="30" fill="#e0eef7" fill-opacity="0.48" stroke="#03669c" stroke-width="1.6" stroke-opacity="0.82"/>
    <circle cx="64" cy="66" r="18" stroke="#4cc9ff" stroke-width="1.5" stroke-dasharray="4 2.5"/>
    <line x1="22" y1="66" x2="106" y2="66" stroke="#03669c" stroke-width="1.1" stroke-dasharray="3.5 3" stroke-opacity="0.42"/>
    <line x1="64" y1="22" x2="64" y2="110" stroke="#03669c" stroke-width="1.1" stroke-dasharray="3.5 3" stroke-opacity="0.42"/>
    <path d="M 32 92 A 42 42 0 0 1 94 34" stroke="url(#bk3-ch17-arc)" stroke-width="2.6" stroke-linecap="round" fill="none"/>
    <line x1="64" y1="66" x2="83" y2="47" stroke="#03669c" stroke-width="2.2" stroke-linecap="round"/>
    <circle cx="64" cy="66" r="5.4" fill="#e0eef7" stroke="#03669c" stroke-width="1.8"/>
    <circle cx="64" cy="66" r="2.2" fill="#03669c"/>
    <circle cx="83" cy="47" r="9.5" fill="#4cc9ff" fill-opacity="0.26" stroke="#03669c" stroke-width="1.4" stroke-dasharray="2.4 2"/>
    <circle cx="80" cy="45" r="2.6" fill="url(#bk3-ch17-well)" stroke="#03669c" stroke-width="1.4"/>
    <circle cx="86" cy="46" r="2.6" fill="url(#bk3-ch17-well)" stroke="#03669c" stroke-width="1.4"/>
    <circle cx="82" cy="50" r="2.6" fill="url(#bk3-ch17-well)" stroke="#03669c" stroke-width="1.4"/>
    <circle cx="85" cy="49" r="2.4" fill="#03669c"/>
  </g>
  <g transform="translate(148, 0)">
    <text x="2" y="27" fill="#03669c" font-family="ui-monospace, 'Cascadia Code', monospace" font-size="10.5" font-weight="700" letter-spacing="1.2">BOOK III · FOG &amp; ARCHIVE</text>
    <text x="498" y="27" text-anchor="end" fill="var(--logo-meta, #475569)" font-family="ui-monospace, 'Cascadia Code', monospace" font-size="10.5" font-weight="700" letter-spacing="1.0">CH17 · MEASUREMENT</text>
    <text x="0" y="59" fill="var(--logo-ink, #0f172a)" font-family="system-ui, -apple-system, 'Segoe UI', Roboto, sans-serif" font-size="17.2" font-weight="800" letter-spacing="0.45">MEASUREMENT, NOISE, AND THE ILLUSION OF PRECISION</text>
    <line x1="2" y1="78" x2="392" y2="78" stroke="url(#bk3-ch17-bar)" stroke-width="1.8"/>
    <circle cx="408" cy="78" r="6.2" stroke="#4cc9ff" stroke-width="1.6" stroke-dasharray="2.2 1.6"/>
    <circle cx="408" cy="78" r="3.8" fill="#e0eef7" stroke="#03669c" stroke-width="1.8"/>
    <circle cx="426" cy="78" r="2.2" fill="#4cc9ff"/>
    <circle cx="442" cy="78" r="2.2" fill="#4cc9ff"/>
    <circle cx="458" cy="78" r="3.8" fill="#e0eef7" stroke="#03669c" stroke-width="1.8"/>
    <circle cx="476" cy="78" r="2.2" fill="#4cc9ff"/>
    <circle cx="492" cy="78" r="3.8" fill="#03669c"/>
    <text x="2" y="104" fill="var(--logo-meta, #475569)" font-family="ui-monospace, 'Cascadia Code', monospace" font-size="10.3" font-weight="600" letter-spacing="0.5">SCALES · COMMENSURATION · BIAS VS. NOISE · ATTENUATION · VINTAGES</text>
  </g>
  </svg>
</figure>

> A crisp cluster of readings stamped with extra decimals can still miss the target cleanly whenever the reference ruler sits off center, the scale forbids the arithmetic performed upon it, or later releases rewrite yesterday's number. Disciplined intelligence separates tight scatter from honest aim, and treats every recorded digit as the output of a physical, social, and temporal apparatus that must be audited before it informs action.

Step inside two world-class laboratories where extraordinary precision missed the truth in plain sight.

In the first, optical technicians polished the Hubble Space Telescope $2.4\text{ m}$ primary mirror to astonishing smoothness, yet stars blurred into hazy halos once orbit opened the shutter. The optical systems investigation reported that the $2.4\text{ m}$ primary mirror passed certification while suffering a $0.4\text{-wave rms}$ error at $632.8\text{ nm}$ (ten times tolerance) because it was figured against a reflective null corrector whose field lens sat $1.3$ millimetres from its specified spacing (NASA 1990). Nothing was sloppy about the polishing; the mirror matched the wrong ruler, while discordant checks sat aside until launch.

In the second, physicists beneath Gran Sasso timed neutrinos fired from CERN along a roughly $730\text{ km}$ baseline. Their initial preprint announced neutrinos arriving $60.7 \pm 6.9\text{ (stat.)} \pm 7.4\text{ (sys.) ns}$ early relative to the speed of light $c$ (Adam et al. 2012). Repeated runs reproduced the early arrival with tiny scatter. Only a hardware audit exposed two opposing faults inside the timing chain: a loose GPS optical-fiber connector introducing roughly $73\text{ ns}$ of delay, and a fast $10\text{ MHz}$ oscillator contributing roughly $15\text{ ns}$ of opposite shift (Adam et al. 2012). Repaired, the revised result settled at $(6.5 \pm 7.4\text{ (stat.) } {}^{+8.3}\_{-8.0}\text{ (sys.)})\text{ ns}$, or $(v - c)/c = (2.7 \pm 3.1\text{ (stat.) } {}^{+3.4}\_{-3.3}\text{ (sys.)}) \times 10^{-6}$ (Adam et al. 2012).

Simple interface slips fail the same silent way. During NASA's Mars Climate Orbiter approach, ground navigation software exchanged impulse calculations without matching metric and imperial unit labels, diverting an accurately tracked spacecraft fatally off course (NASA 1999). Displaced lenses, loose optical fibers, and unlabeled units share one signature: **zero noisy scatter.** Each prints serene, repeatable digits until physical reality rejects the archive.

Before asking *who was left out of the table*, Book III must ask an earlier question: **what does a single cell measure, what arithmetic does its scale permit, how much noise hides inside it, and how long will the printed number stay still?**

## 1. Resolution, Repeatability, Accuracy, and Drifting Standards

Every number entering a strategic briefing passes through an instrument, whether an interferometer, a lab analyzer, a survey, or a ledger. The *International Vocabulary of Metrology* (VIM) and *Guide to the Expression of Uncertainty in Measurement* (GUM) separate concepts everyday speech merges (BIPM et al. 2008/2012).

**Resolution** is the smallest change in the measured quantity producing a perceptible shift in indication; **display resolution** is merely the smallest step between printed digits (BIPM et al. 2008/2012). Extra decimals sharpen neither physical sensitivity nor truthfulness. **Measurement precision**, describing closeness among repeated indications, spans three regimes (BIPM et al. 2008/2012):

- **Repeatability:** replicates under identical procedure, operator, device, conditions, and short interval.
- **Intermediate precision:** replicates at one site over extended spans with stated shifts such as rotating operators or recalibrations.
- **Reproducibility:** replicates across distinct sites, operators, and measuring systems.

Only beyond precision comes **accuracy**: closeness to a true quantity value, kept distinct from an institutional reference value (BIPM et al. 2008/2012). **Metrological traceability** links working gauges upward through uncertainty-bearing comparisons, yet cannot cure an offset embedded inside the top reference itself (NASA 1990). Picture a clinic thermometer that prints tenths of a degree and gives identical readings five times running on the same patient, yet its internal thermistor sits uncalibrated high after a drop on tile floor. High display resolution reassures the nurse; tight repeatability confirms the sensor is not jittering; neither proves the fever is real. Checking accuracy requires walking outside the instrument's own feedback loop toward an independent reference benchmark calibrated across the entire operating range, not merely at room temperature.

### Type A, Type B, and the Illusion of Fixed Artifacts

The GUM split between **Type A** and **Type B** is *not* a physical divide between "random" and "systematic" errors (BIPM et al. 2008/2012). Type A evaluates uncertainty statistically from observation series; Type B evaluates it by other reasoned means, including calibration certificates, manufacturer drift envelopes, or definitional uncertainty. Recognized significant systematic effects must be corrected in the measurement model, with estimation uncertainty of each correction carried into the combined budget (BIPM et al. 2008/2012; JCGM 2008/2011).

Note one quiet algebraic trap that haunts operational monitoring when subtracting two readings on the *same* device. Taking a difference cancels any shared constant additive zero offset, yet fails to cancel independent random noise (whose variances add rather than cancel) and leaves multiplicative gain distortion untouched on true differences. Equally, combining two standard uncertainties by square-root sum of squares holds strictly under zero covariance; when shared common-cause biases push both readings in the same direction, their uncertainties add directly rather than partially canceling.

Even supreme physical artifacts drift silently. For over a century, the global kilogram rested on a platinum-iridium cylinder near Paris, the International Prototype of the Kilogram (IPK). Comparing a physical standard strictly to itself can never detect creep, because the yardstick defines zero shift by fiat. Only cross-comparing physical prototypes over decades revealed relative drift: between the third periodic verification (1988–1992) and the BIPM 2014 extraordinary calibration campaign, the BIPM working mass scale shifted by approximately $35\ \mu\text{g}$ relative to the IPK (Stock, Davis, de Mirandés, & Milton 2019). That drift drove the 2019 SI redefinition anchoring base units to invariant physical constants (BIPM 2019; Stock, Davis, de Mirandés, & Milton 2019).

Yet constant-based definitions do not erase hidden systematics across labs. Precision determinations of the Newtonian constant $G$ scatter with a Birge ratio of about $5$ far beyond individual claimed budgets; CODATA 2014 recommended $6.67408 \times 10^{-11}\text{ m}^3\text{ kg}^{-1}\text{ s}^{-2}$ with relative standard uncertainty $4.7 \times 10^{-5}$, or $47\text{ ppm}$ (Rothleitner & Schlamminger 2017). A Birge ratio well above unity warns that independent teams are not merely suffering unlucky draws around one shared value; unmodeled physical effects sit outside at least some claimed error bars. Meanwhile, training leaves practitioners ill-equipped for nonlinear errors: a survey of $43$ European uncertainty courses found linear propagation dominating across overlapping categories (Table 1) for national metrology institutes ($13$ of $15$), laboratories ($23$ of $24$), legal metrology ($6$ of $6$), and universities ($15$ of $16$), while Monte Carlo propagation fell to $7$ of $15$, $8$ of $24$, $1$ of $6$, and $9$ of $16$, and multivariate modeling dropped below $10\\%$ in laboratory courses ($2$ of $24$; $3$ of $15$ NMI, $0$ of $6$ legal, $2$ of $16$ university) (Klauenberg et al. 2024).

Once calibration holds, a second trap waits inside the spreadsheet column: **assuming every printed number permits ordinary arithmetic.**

## 2. Scales, Permissible Operations, and the Politics of Commensuration

In a classic paper that reshaped empirical science, psychologist S. S. Stevens (1946) argued that measurement is the assignment of numerals to objects or events according to rules, and that the *group of permissible transformations* leaving a rule's truth intact determines which statistics remain meaningful. Krantz, Luce, Suppes, and Tversky (1971) deepened that insight into axiomatic representational measurement theory, showing exactly when empirical relations of order and concatenation warrant numerical addition, subtraction, or ratios.

Four scale levels divide every archival table cleanly (Stevens 1946):

| Scale | Empirical Relation Preserved | Permissible Transformations | Meaningful Summaries | Forbidden Arithmetic |
| :--- | :--- | :--- | :--- | :--- |
| **Nominal** | Equivalence ($A = B$) | Any bijection (relabeling) | Counts, proportions, mode | Medians, means, differences, ratios |
| **Ordinal** | Strict order ($A \prec B$) | Any strictly increasing monotone map $\psi$ | Order-position quantiles, rank correlations, pairwise dominance | Arithmetic means, standard deviations, difference ratios |
| **Interval** | Equality of intervals | Positive affine maps $x \mapsto ax + b$ ($a > 0$) | Means, standard deviations, differences, ratios of differences, Pearson correlation | Ratios of raw readings ($x\_2 / x\_1$) |
| **Ratio** | Equality of ratios and true physical zero | Positive dilations $x \mapsto ax$ ($a > 0$) | Ratios, geometric means (positive domain), coefficients of variation | Treating arbitrary offsets as zero |

Frederic M. Lord (1953) teased careless scale policing with football jersey numbers: arithmetic executes blindly without asking whether digits are locker tags or kilograms. The real test is whether a *conclusion* survives permissible recodings (Stevens 1946; Krantz, Luce, Suppes, & Tversky 1971).

That violation bites hardest on **ordinal ratings**. On ordered severity cards (*none*, *mild*, *moderate*, *severe*, *critical*), *severe* outranks *moderate*, yet nothing equates adjacent step widths. By summation by parts (Formal Note, Section 4), comparing group means under any strictly increasing coding weights the cumulative-distribution gap at each rung by step width $\Delta \psi\_k$. When cumulative curves cross, **stretching the top gap crowns one group while stretching the bottom gap crowns the other, moving zero patients.**

Auditing $2016$ issues of *JPSP* ($38$), *Psychological Science* ($20$), and *JEP:G* ($20$) mentioning Likert items ($78$ found, $10$ excluded), Liddell and Kruschke (2018) found all $68$ eligible ordinal-outcome articles ($100\\%$) used metric models instead of ordinal models. On real Amazon *Drama* movie ratings ($36$ movies; $502$ to $111{,}232$ reviews in prose, Figure 6 printing Case 18 at $N = 501$), Cases 5 and 6 ($N = 1{,}201$ and $N = 13{,}897$) flipped direction outright: metric mode $-0.416$ ($95\\%$ HDI $[-0.503, -0.329]$) versus ordered-probit mode $1.24$ ($95\\%$ HDI $[0.818, 1.79]$), alongside power loss at nearly equal sample SDs (Cases 29 versus 35, both nearly $1.2$) (Liddell & Kruschke 2018). Clinical checklists require the same distinction: Virginia Apgar (1953) summed five physiological signs coded $0$, $1$, or $2$ onto $0$ to $10$ for rapid newborn triage, a practical bedside rubric that still supplies neither verified interval steps nor automatic cross-site cutoff transport.

### Commensuration: When Numbers Rewrite What Counts

Why do bureaucracies keep collapsing incompatible qualities onto single scores? Espeland and Stevens (1998) named this **commensuration**: translating distinct qualities into a common metric. Prices commensurate forest land, grain, and human labor hours; hospital star ratings commensurate surgical survival, parking ease, and cafeteria warmth; university rankings commensurate library stacks, grant income, and graduate debt. Like quantitative standardization, commensuration buys portability across distance so strangers can audit faraway sites without sharing thick local craft knowledge (Porter 1995; Daston 1995). Yet quantification acts necessarily as a sieve, delivering communicability and impersonality with or without accuracy by stripping out contextual nuance that resists conversion onto one ruler (Daston 1995).

Choosing conversion weights is therefore never merely technical; it is social and political because it decides which losses may trade against which gains and which realities disappear as incommensurable (Espeland & Stevens 1998). Once school quality, wetland biodiversity, or clinical grief lands on one numerical axis, arithmetic invites **substitution**: high scores on cheap, visible dimensions quietly buy forgiveness for collapse on costly, irreversible ones. In this treatise's architecture, that exact illusion of universal substitutability is what the non-compensatory Leontief minimum refuses to permit.

Measurement theorists complement that sociological lens with two rigorous validity audits. Borsboom, Mellenbergh, and van Heerden (2004) insisted that validity is not merely a correlation among test columns; a test is valid only if the target attribute genuinely *exists* and variations in that attribute *causally* produce variations in measurement outcomes. Samuel Messick (1995) widened the audit around three failure channels: **construct underrepresentation** (vital dimensions omitted from the score), **construct-irrelevant variance** (extraneous clutter driving the score), and **consequential validity** (foreseeable social harm once budgets, liberty, or medical care attach to imperfect cutoffs). As Georges Canguilhem (1943/1966) argued in biology, vital norms adapt to living contexts rather than floating as timeless universal constants; operational thresholds in clinics, courts, and engineering plants demand local re-validation whenever populations shift. Messick's (1995) third channel anticipates institutional reactivity (Espeland & Sauder 2007), taken up in Book V. Before incentives even bend a metric, however, a quieter defect degrades judgment on honest scales: **unwanted scatter among judges reading identical files.**

## 3. Bias Versus Noise: Level, Pattern, and Occasion

Managers confronting erratic decisions reflexively hunt for **bias**, leaving half the squared error untouched. Daniel Kahneman, Olivier Sibony, and Cass R. Sunstein (2021) paired bias with **noise**: unwanted variability in judgments that *should* agree. Two marksmen missing tightly high-right display bias; shots ringing the bullseye evenly average to zero bias yet suffer heavy noise (Kahneman, Sibony, & Sunstein 2021). Averages hide noise cleanly on annual dashboards while individual clients absorb arbitrary windfalls and penalties.

Combining Kahneman, Sibony, and Sunstein (2021) with generalizability theory (Cronbach, Rajaratnam, & Gleser 1963) separates **system noise** into three components demanding different remedies:

1. **Level noise:** between-rater shifts in average harshness or leniency across judges or labs.
2. **Pattern noise:** stable idiosyncratic rater-by-case interactions remaining after stripping average leniency (Judge $A$ lenient on one offense type and harsh on another, Judge $B$ inverted). Separating this stable interaction from transient occasion fluctuation extends Kahneman, Sibony, and Sunstein's (2021) broad pattern-noise umbrella cleanly for replicated audits (Cronbach, Rajaratnam, & Gleser 1963).
3. **Occasion noise:** within-rater scatter when the *same judge* reviews the *same file* twice across fatigue, time of day, mood, or ordering context.

### What Empirical Noise Audits Actually Find

Trained experts rarely converge quietly. Elmore et al. (2015) had $115$ pathologists ($91\\%$ of eligible consenting) interpret $60$ breast biopsies each ($240$ cases, $6{,}900$ interpretations) against a three-expert consensus reference. Overall concordance hit $75.3\\%$ ($95\\%$ CI, $73.4\\%$ to $77.0\\%$; $5{,}194$ of $6{,}900$): $96\\%$ ($95\\%$ CI, $94\\%$ to $97\\%$) on invasive cancer, $84\\%$ ($95\\%$ CI, $82\\%$ to $86\\%$) on ductal carcinoma in situ, and $87\\%$ ($95\\%$ CI, $85\\%$ to $89\\%$; $13\\%$ overinterpretation) on benign without atypia, yet collapsed to **$48\\%$ ($95\\%$ CI, $44\\%$ to $52\\%$; $17\\%$ overinterpretation, $35\\%$ underinterpretation)** on borderline atypia (Elmore et al. 2015).

Re-reading identical glass slides at least $8$ months later isolates **occasion noise** directly. Across $187$ pathologists completing $4{,}342$ interpretations of $116$ invasive melanoma cases ($118$ completing repeat reads), shifting from AJCC 7th to 8th edition criteria moved T1a intraobserver reproducibility from $59\\%$ ($95\\%$ CI, $56\\%$ to $63\\%$) to $64\\%$ ($95\\%$ CI, $62\\%$ to $67\\%$), pairwise interobserver agreement from $41\\%$ ($95\\%$ CI, $39\\%$ to $44\\%$) to $51\\%$ ($95\\%$ CI, $48\\%$ to $53\\%$), and reference concordance from $44\\%$ ($95\\%$ CI, $41\\%$ to $48\\%$) to $54\\%$ ($95\\%$ CI, $51\\%$ to $57\\%$), while T1b or greater moved from $72\\%$ ($95\\%$ CI, $69\\%$ to $75\\%$) to $78\\%$ ($95\\%$ CI, $75\\%$ to $80\\%$) (Elmore et al. 2018).

Does a mandatory second opinion erase the problem? Across $187$ pathologists ($113$ general, $74$ dermatopathologists; $8{,}976$ initial reads, $11{,}603{,}808$ ordered triples), universal second opinions nudged single-read misclassification only from $47.9\\%$ ($95\\%$ CI, $46.7\\%$ to $49.1\\%$) to $44.8\\%$ ($95\\%$ CI, $42.5\\%$ to $47.1\\%$; $P < .001$), cutting overinterpretation ($6.3\\%$ to $3.1\\%$) while leaving **underinterpretation unchanged** at $41.6\\%$ ($95\\%$ CI, $40.3\\%$ to $43.0\\%$) versus $41.7\\%$ ($95\\%$ CI, $39.2\\%$ to $44.2\\%$) as pairwise agreement rose from $54.8\\%$ to $64.3\\%$ and $\kappa$ from $0.42$ to $0.55$ (Piepkorn et al. 2019). Pooling correlated readers trims scatter slightly while leaving shared bias intact.

Across $758{,}027$ New York City pretrial observations ($554{,}689$ working cases; $203{,}338$-case lock-box), judges released $48.5\\%$ of defendants in the predicted riskiest $1\\%$ bin ($62.6\\%$ predicted crime risk; $56.3\\%$ failure to appear, $62.7\\%$ rearrest, $4.8\\%$ serious violent crimes), and second-leniency-quintile judges drew only $33.2\\%$ of additional jailings from the riskiest $12.0\\%$ (Kleinberg et al. 2017/2018). Extending the foundational comparison introduced by Meehl (1954), a meta-analysis of $136$ empirical studies found mechanical rules prevailing in $33\\%$ to $47\\%$ versus $6\\%$ to $16\\%$ and averaging roughly $10\\%$ higher accuracy (Grove et al. 2000), primarily because deterministic rules eliminate occasion and level noise, even while faithfully reproducing any bias baked into their weights.

What practices lower judgment noise *without* handing discretionary authority over to opaque black boxes? Kahneman, Sibony, and Sunstein (2021) group practical defenses under **decision hygiene**, paralleling preventive handwashing: you cannot see which exact case carries a noise spike in advance, so you reshape the procedure itself. Four structural habits cut scatter sharply (Kahneman, Sibony, & Sunstein 2021; Kahneman & Klein 2009):

- **Decompose before concluding:** Score independent factual dimensions separately before combining into an overall verdict, blocking early halo impressions from coloring every downstream box.
- **Collect independent judgments prior to discussion:** Have evaluators record private initial estimates before anyone speaks in the room; open debate otherwise induces cascading conformity around whoever speaks first or holds highest rank, turning independent probes into a single echoed voice.
- **Anchor on calibrated cases and relative scales:** Compare cases against concrete shared benchmark dossiers rather than vague verbal labels (*high*, *moderate*, *likely*), curbing level drift across sites.
- **Audit noise directly rather than waiting for outcomes:** Run blind duplicate-case reviews across raters and across time; remember that genuine intuitive skill arises only inside high-validity environments backed by rapid, unequivocal feedback (Kahneman & Klein 2009), conditions absent from long-horizon strategic judgment.

## 4. When Noise Corrodes Relationships: Classical Attenuation Versus Berkson Design

Measurement error grows subtler inside regressions linking exposures to outcomes. Add independent zero-mean noise to an *outcome* $Y$, and the point cloud spreads vertically, widening error bars while leaving the slope centered on $\beta$. Add that exact same independent zero-mean noise to a **predictor** $X$ (noisy rooftop soot monitors standing in for street exposure), and extremes scatter inward toward the wrong x-coordinates: low true exposures reading artificially high flatten the upper right downward, high true exposures reading low lift the lower left upward. **Classical errors-in-variables attenuates the slope toward zero** by the reliability ratio $\kappa\_{\mathrm{rel}} = \sigma\_X^2 / (\sigma\_X^2 + \sigma\_u^2) < 1$ (Formal Note, Section 2), quietly understating real hazards as "weak." First-differencing panel data cancels fixed zero offsets yet worsens attenuation whenever true exposure persists more strongly across periods than transient sensor jitter.

Flip the design to see **Berkson error** (Berkson 1946). When a laboratory sets an oven dial to fixed positions $X^\ast$ and true chamber heat $X$ wanders around each setting with zero conditional mean error, wobble folds into the residual disturbance rather than distorting $X^\ast$, leaving the population regression slope unattenuated (Berkson 1946). Reading nature noisily (*classical*) differs fundamentally from targeting doses noisily (*Berkson*).

Finally, never delete extreme raw traces automatically. Ground-based Dobson measurements at Halley Bay revealed steep springtime Antarctic ozone losses (Farman, Gardiner, & Shanklin 1985), while Nimbus-7 TOMS automated quality control flagged extraordinarily low column readings against prior climatology and withheld them from routine maps; preserving raw radiances allowed reprocessing to confirm continental-scale depletion rapidly (Stolarski et al. 1986). Treat automated cleaning as a *flag* layer sitting above immutable raw observations, never as a shredder.

Notice too the subtle boundary between **non-differential** error (independent of the true outcome residual) and **differential** error (correlated with the outcome or treatment group). When a clinic records blood pressure more carelessly for stressed patients or an industrial plant monitors emissions less diligently during peak-output shifts, error ceases to pull slopes neatly toward zero; differential measurement error can exaggerate, flatten, or completely invert the sign of an estimated link. Whenever noise tracks what matters, statistical attenuation formulas stop serving as safe lower bounds and demand external validation measurements on a calibrated audit subsample.

## 5. Moving Targets: Real-Time Vintages and Data Revisions

Even calibrated ratio-scale records drift after publication. First economic or epidemiological releases get revised as late surveys arrive, adjustments refit, and benchmark weights change. Evaluating past decisions against revised hindsight tables commits **look-ahead leakage**.

Croushore and Stark (1999; 2001) built the Philadelphia Fed real-time dataset to seal successive publication **vintages** without overwriting earlier releases. In Working Paper No. 99-4 (Section IV, Fig. IV.2), pairwise comparisons across three selected snapshots (February 1986, November 1993, and February 1998) over quarters from $1947\text{ Q2}$ through $1985\text{ Q4}$ for annualized single-quarter real consumption growth exposed shifts of nearly $5$ percentage points for the same quarter, with differences exceeding $2$ percentage points not uncommon (Croushore & Stark 1999). Initial U.S. macroeconomic releases are not efficient pure-**"news"** forecasts of later vintages: revisions carry nonzero means, loom large relative to the series, and remain predictable from release-time information (Aruoba 2008). In operational crises, that distinction matters immediately. Treating a preliminary report as final news lures leadership into over-steering on early release noise; ignoring delayed upward revisions under-prepares vital buffers while late-arriving cases climb behind the curtain.

Digital storage repeats the same vulnerability across three layers: **bitemporal custody** separates physical event time from archive availability time in append-only logs so analysts can reconstruct exactly what a committee knew at voting time (Snodgrass 2000); **schema evolution** shifts column meanings across software updates ($171$ distinct MediaWiki schemas over $4$ years and $7$ months from April 2003 to November 2007, spanning $17$ to $34$ tables; Curino, Moon, Tanca, & Zaniolo 2008); and **physical bit drift** hits real disks (more than $400{,}000$ checksum mismatches across $1.53\text{ million}$ NetApp drives over $41$ months, clustered in space and time; Bairavasundaram et al. 2008). Sealing vintage snapshots with versioned schemas and checksum verification is not bureaucratic ceremony; it is the minimum physical scaffolding required to keep past numbers honest.

## 6. Domain Boundary: Where Better Instruments Cannot Save You

Sharper gauges hit five hard walls:

1. **Precision never fixes a wrong reference or target.** Polishing Hubble's mirror smoother against a displaced null corrector only perfected an error (NASA 1990), just as low-noise scoring of healthcare spending misallocates care away from clinical need (Obermeyer et al. 2019; Messick 1995).
2. **Commensuration cannot dissolve incommensurable values.** Flattening distinct harms onto one ruler hides non-substitutable trade-offs (Espeland & Stevens 1998): **the minimum is not a weighted sum** (Leontief 1941).
3. **Pooling correlated judges never removes shared bias.** Mandatory second opinions leave shared underinterpretation intact (Piepkorn et al. 2019; Elmore et al. 2018).
4. **Linear uncertainty bars fail under nonlinearity and heavy tails.** Routine training omits Monte Carlo and multivariate propagation (Klauenberg et al. 2024), leaving nonlinear risks mispriced.
5. **A spotless ruler measures only what crosses the scale.** Zero-noise calibration never sees people, ships, or records barred from the archive entirely; that doorway belongs to the next chapter.

> **Maxim:** Treat every printed digit as a claim about three things at once: the physical standard behind it, the transformations its scale allows, and the vintage clock when it was sealed. Never mistake tight scatter for true aim, never average ordered rungs without testing whether stretching the gaps flips the verdict, and never throw away the raw trace that looks too strange to fit last year's map.

## Formal Note

This note supplies the exact symbolic derivations, regularity conditions, and boundary caveats supporting Sections 2 through 5, harmonized with [Appendix A](appendix-a-mathematics.md) and the collision-free symbol registry in [Appendix E](appendix-e-lexicon.md). Every expression remains strictly symbolic; no parameter receives an ungrounded numeric instantiation.

*Symbol disambiguation.* Inside this chapter: $\sigma\_{\mathrm{level}}^2$, $\sigma\_{\mathrm{pattern}}^2$, and $\sigma\_{\mathrm{occasion}}^2$ denote orthogonal judgment-error variance components; $\kappa\_{\mathrm{rel}} \in (0, 1)$ denotes the classical errors-in-variables reliability ratio (distinct from performative contraction modulus $\kappa\_{\mathrm{RRM}}$ and spectral condition number $\kappa\_2$); $u$ denotes predictor measurement error (distinct from trajectory control tape $\mathbf{u}\_t$); $r\_{t\mid t,T}$ denotes a macroeconomic vintage revision (distinct from selection indicator $R \in \lbrace 0, 1 \rbrace$ and physical vital reserve $R\_{\mathrm{res}}$); and $\rho\_{R,Y}$ (data-defect correlation), $\rho\_{\mathrm{ICC}}$ (intra-cluster correlation), and $\rho\_q$ (queue utilization) remain strictly disjoint throughout.

### 1. Orthogonal Bias–Noise Decomposition

Consider a measurement or judgment $Y\_{i,j,k}$ assigned to case $i$ by rater or instrument $j$ on occasion $k$, targeting true scalar quantity $\theta\_i$ with finite second moments. Decompose the total error $e\_{i,j,k} := Y\_{i,j,k} - \theta\_i$ additively as:

$$e\_{i,j,k} = b + \alpha\_j + \gamma\_{i,j} + \varepsilon\_{i,j,k},$$

where $b := \mathbb{E}[e\_{i,j,k}]$ is systematic bias, $\alpha\_j$ is rater-specific level shift ($\mathbb{E}[\alpha\_j] = 0$, $\mathrm{Var}(\alpha\_j) = \sigma\_{\mathrm{level}}^2$), $\gamma\_{i,j}$ is stable case-by-rater pattern interaction ($\mathbb{E}[\gamma\_{i,j} \mid j] = 0$, $\mathbb{E}[\gamma\_{i,j} \mid i] = 0$, $\mathrm{Var}(\gamma\_{i,j}) = \sigma\_{\mathrm{pattern}}^2$), and $\varepsilon\_{i,j,k}$ is transient occasion fluctuation ($\mathbb{E}[\varepsilon\_{i,j,k} \mid i, j] = 0$, $\mathrm{Var}(\varepsilon\_{i,j,k}) = \sigma\_{\mathrm{occasion}}^2$). Under mutual orthogonality (zero pairwise covariances across $\alpha\_j$, $\gamma\_{i,j}$, and $\varepsilon\_{i,j,k}$), expanding $\mathbb{E}[e\_{i,j,k}^2]$ eliminates every cross-term:

$$\mathrm{MSE} = \mathbb{E}\bigl[(Y\_{i,j,k} - \theta\_i)^2\bigr] = \mathrm{Bias}^2 + \sigma\_{\mathrm{level}}^2 + \sigma\_{\mathrm{pattern}}^2 + \sigma\_{\mathrm{occasion}}^2, \qquad \mathrm{Bias} := b.$$

Grouping $\sigma\_{\mathrm{pattern, total}}^2 := \sigma\_{\mathrm{pattern}}^2 + \sigma\_{\mathrm{occasion}}^2$ recovers $\mathrm{MSE} = \mathrm{Bias}^2 + \mathrm{Noise}^2$ with $\mathrm{Noise}^2 = \sigma\_{\mathrm{level}}^2 + \sigma\_{\mathrm{pattern, total}}^2$ (Kahneman, Sibony, & Sunstein 2021; Cronbach, Rajaratnam, & Gleser 1963).

*Averaging limits.* Averaging $M \ge 1$ independent occasions from the same rater $j$ on case $i$ yields:

$$\mathrm{MSE}\_{1,M} = \mathrm{Bias}^2 + \sigma\_{\mathrm{level}}^2 + \sigma\_{\mathrm{pattern}}^2 + \frac{\sigma\_{\mathrm{occasion}}^2}{M},$$

leaving bias, level noise, and stable pattern noise completely untouched. Averaging across $J \ge 1$ independent raters (each taking $M$ independent occasions) yields:

$$\mathrm{MSE}\_{J,M} = \mathrm{Bias}^2 + \frac{\sigma\_{\mathrm{level}}^2 + \sigma\_{\mathrm{pattern}}^2 + \sigma\_{\mathrm{occasion}}^2 / M}{J},$$

leaving $\mathrm{Bias}^2$ strictly invariant as $J \to \infty$. If distinct raters share common training or institutional norms generating uniform positive covariance $\mathrm{Cov}(\alpha\_j, \alpha\_{j'}) = \rho\_{\mathrm{rater}}\\,\sigma\_{\mathrm{level}}^2$ ($j \ne j'$, $\rho\_{\mathrm{rater}} \in (0, 1]$), then $\mathrm{Var}(\bar{\alpha}\_J) = \sigma\_{\mathrm{level}}^2 \bigl[\rho\_{\mathrm{rater}} + (1 - \rho\_{\mathrm{rater}})/J\bigr]$, which floors strictly above zero at $\rho\_{\mathrm{rater}}\\,\sigma\_{\mathrm{level}}^2$ regardless of panel size, as seen in multi-reader pathology audits (Piepkorn et al. 2019).

### 2. Classical Errors-in-Variables Attenuation Versus Berkson Design

Let the true structural linear relation be $Y = \alpha + \beta X + \eta$, with finite second moments, $\mathbb{E}[\eta] = 0$, $\mathrm{Cov}(X, \eta) = 0$, and $\sigma\_X^2 := \mathrm{Var}(X) > 0$.

*Classical measurement error.* Suppose the analyst observes $X^\ast = X + u$, where $\mathbb{E}[u] = 0$, $\sigma\_u^2 := \mathrm{Var}(u) > 0$, $\mathrm{Cov}(X, u) = 0$, and $\mathrm{Cov}(u, \eta) = 0$ (non-differential error). Then:

$$\mathrm{Cov}(X^\ast, Y) = \mathrm{Cov}(X + u,\\; \alpha + \beta X + \eta) = \beta \sigma\_X^2, \qquad \mathrm{Var}(X^\ast) = \sigma\_X^2 + \sigma\_u^2.$$

Hence the population OLS slope (probability limit under i.i.d. sampling with finite second moments) is:

$$\beta\_{\mathrm{att}} := \frac{\mathrm{Cov}(X^\ast, Y)}{\mathrm{Var}(X^\ast)} = \beta\\,\frac{\sigma\_X^2}{\sigma\_X^2 + \sigma\_u^2} = \kappa\_{\mathrm{rel}}\\,\beta, \qquad \kappa\_{\mathrm{rel}} := \frac{\sigma\_X^2}{\sigma\_X^2 + \sigma\_u^2} \in (0, 1).$$

*Sign condition.* For all $\beta \ne 0$ and $\sigma\_u^2 > 0$, $|\beta\_{\mathrm{att}}| < |\beta|$ strictly (attenuation toward zero). Specifically, when $\beta > 0$ we obtain $0 < \beta\_{\mathrm{att}} < \beta$; when $\beta < 0$ we obtain $\beta < \beta\_{\mathrm{att}} < 0$. By contrast, adding classical zero-mean error $v$ (orthogonal to $X$ and $\eta$) solely to the *outcome* $Y^\ast = Y + v$ preserves $\mathrm{Cov}(X, Y^\ast) / \mathrm{Var}(X) = \beta$ while inflating residual variance by $\sigma\_v^2$.

*Differencing amplification.* In a two-period panel with stationary variances, first-order signal autocorrelation $\rho\_{X,1} \in [0, 1)$, and error autocorrelation $\rho\_{u,1} \in [0, 1)$, we have $\mathrm{Var}(\Delta X) = 2\sigma\_X^2(1 - \rho\_{X,1})$ and $\mathrm{Var}(\Delta u) = 2\sigma\_u^2(1 - \rho\_{u,1})$. Therefore:

$$\kappa\_{\mathrm{rel}}^{\Delta} = \frac{\sigma\_X^2(1 - \rho\_{X,1})}{\sigma\_X^2(1 - \rho\_{X,1}) + \sigma\_u^2(1 - \rho\_{u,1})} < \kappa\_{\mathrm{rel}} \iff \rho\_{X,1} > \rho\_{u,1}.$$

Whenever true exposure persists more strongly across periods than transient sensor jitter, first differencing worsens attenuation strictly.

*Berkson error (Berkson 1946).* Now let fixed or controlled design setting $X^\ast$ satisfy $X = X^\ast + u$ with $\mathbb{E}[u \mid X^\ast] = 0$ and $\mathbb{E}[\eta \mid X^\ast] = 0$ (non-degenerate $\mathrm{Var}(X^\ast) > 0$). Substituting into the structural equation yields $Y = \alpha + \beta X^\ast + (\beta u + \eta)$, so $\mathrm{Cov}(X^\ast, Y) = \beta\\,\mathrm{Var}(X^\ast)$ and therefore $\beta\_{\mathrm{Berkson}} = \beta$ identically. Total disturbance variance equals $\beta^2\sigma\_u^2 + \sigma\_\eta^2 + 2\beta\\,\mathrm{Cov}(u, \eta)$, which expands strictly when $2\beta\\,\mathrm{Cov}(u, \eta) + \beta^2\sigma\_u^2 > 0$ but can stay constant or decrease if $\mathrm{Cov}(u, \eta)$ strongly opposes $\beta u$.

*Boundary caveat.* If measurement error $u$ is *differential* ($\mathrm{Cov}(u, \eta) \ne 0$) or correlated with true $X$ ($\mathrm{Cov}(X, u) \ne 0$), the simple reliability ratio fails and bias can overshoot or reverse the sign of $\beta$.

### 3. Vintage-Revision Identity and News-Versus-Noise Test

Let $y\_t$ be the true latent quantity at event time $t$, and let $\hat{y}\_{t\mid s}$ be the archive's published estimate of $y\_t$ at availability (vintage) time $s \ge t$ (Croushore & Stark 1999; 2001). For any two vintages $T > t$, define the revision $r\_{t\mid t,T} := \hat{y}\_{t\mid T} - \hat{y}\_{t\mid t}$. Adding and subtracting $y\_t$ yields the exact vintage-revision identity:

$$\hat{y}\_{t\mid T} - \hat{y}\_{t\mid t} = \bigl(\hat{y}\_{t\mid T} - y\_t\bigr) - \bigl(\hat{y}\_{t\mid t} - y\_t\bigr).$$

Assume finite second moments and compare two benchmark hypotheses (Aruoba 2008):

1. **Pure news hypothesis:** The initial release is a rational expectation of the later vintage given release-time information $\mathcal{F}\_t$, so $\hat{y}\_{t\mid t} = \mathbb{E}[\hat{y}\_{t\mid T} \mid \mathcal{F}\_t]$ and $\mathbb{E}[r\_{t\mid t,T} \mid \mathcal{F}\_t] = 0$. Consequently, $\mathrm{Cov}(r\_{t\mid t,T}, \hat{y}\_{t\mid t}) = 0$, $\mathbb{E}[r\_{t\mid t,T}] = 0$, and variance strictly cannot fall across revisions:
   $$\mathrm{Var}(\hat{y}\_{t\mid T}) = \mathrm{Var}(\hat{y}\_{t\mid t}) + \mathrm{Var}(r\_{t\mid t,T}) \ge \mathrm{Var}(\hat{y}\_{t\mid t}).$$
2. **Pure noise hypothesis:** The initial release equals the later vintage corrupted by zero-mean measurement noise $\nu\_t$ orthogonal to $\hat{y}\_{t\mid T}$, i.e., $\hat{y}\_{t\mid t} = \hat{y}\_{t\mid T} + \nu\_t$ with $\mathrm{Cov}(\hat{y}\_{t\mid T}, \nu\_t) = 0$. Then $r\_{t\mid t,T} = -\nu\_t$, yielding $\mathrm{Cov}(r\_{t\mid t,T}, \hat{y}\_{t\mid T}) = 0$, $\mathrm{Cov}(r\_{t\mid t,T}, \hat{y}\_{t\mid t}) = -\mathrm{Var}(\nu\_t) \le 0$, and variance strictly cannot rise across revisions:
   $$\mathrm{Var}(\hat{y}\_{t\mid t}) = \mathrm{Var}(\hat{y}\_{t\mid T}) + \mathrm{Var}(\nu\_t) \ge \mathrm{Var}(\hat{y}\_{t\mid T}).$$

Whenever $\mathbb{E}[r\_{t\mid t,T}] \ne 0$ or $r\_{t\mid t,T}$ is predictable from variables in $\mathcal{F}\_t$, the pure news hypothesis fails directly (Aruoba 2008).

### 4. Ordinal Mean-Reversal Telescoping Identity

Consider two distributions $A$ and $B$ over $K \ge 2$ strictly ordered rungs $r\_1 < r\_2 < \dots < r\_K$, with probability masses $p\_A(k), p\_B(k)$ and cumulative distributions $F\_A(k) = \sum\_{j=1}^k p\_A(j)$, $F\_B(k) = \sum\_{j=1}^k p\_B(j)$ (setting $F\_A(0) = F\_B(0) = 0$ and $F\_A(K) = F\_B(K) = 1$). Assign any strictly increasing numeric coding $\psi(r\_1) < \psi(r\_2) < \dots < \psi(r\_K)$ with positive step widths $\Delta \psi\_k := \psi(r\_{k+1}) - \psi(r\_k) > 0$. Writing $p\_A(k) - p\_B(k) = [F\_A(k) - F\_B(k)] - [F\_A(k - 1) - F\_B(k - 1)]$ and summing by parts gives:

$$\bar{\psi}\_A - \bar{\psi}\_B = \sum\_{k=1}^{K} \psi(r\_k)\bigl[p\_A(k) - p\_B(k)\bigr] = \sum\_{k=1}^{K-1} \Delta\psi\_k \bigl[F\_B(k) - F\_A(k)\bigr].$$

This invariance dichotomy characterizes ordinal scale safety (Stevens 1946): if $F\_B(k) - F\_A(k) \ge 0$ for all $k$ (with strict inequality at some $k$), then $\bar{\psi}\_A > \bar{\psi}\_B$ holds for *every* strictly increasing $\psi$; if $F\_B(k) - F\_A(k)$ changes sign between rungs $k\_1$ and $k\_2$, choosing $\Delta\psi\_{k\_1}$ large relative to all other steps forces $\bar{\psi}\_A - \bar{\psi}\_B$ to take the sign of $F\_B(k\_1) - F\_A(k\_1)$, while inflating $\Delta\psi\_{k\_2}$ reverses it without altering a single observation (Liddell & Kruschke 2018).

## Bridge

Auditing instruments, permissible scales, judgment noise, predictor attenuation, and data vintages ensures that the rows *inside* a table mean what they claim to mean at the moment they were sealed. Yet even a flawless instrument reading on a ratio scale with zero occasion noise remains silent about every person, vessel, manuscript, or failure that never walked onto the scale in the first place. [The World and the Archive: Selection and Silence](18-the-world-and-the-archive-selection-and-silence.md) steps outside the ledger to confront how selection bias, echoing clusters, lost survivors, and institutional silencing bend massive databases away from reality.
