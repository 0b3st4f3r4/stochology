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

Step inside two world-class labs where razor-sharp precision missed the truth in plain sight.

In the first, technicians polished the Hubble Space Telescope's $2.4\text{ m}$ primary mirror to stunning smoothness, yet stars blurred into fuzzy halos the instant orbit opened the shutter. That $2.4\text{ m}$ mirror had passed inspection while carrying a $0.4\text{-wave rms}$ error at $632.8\text{ nm}$, ten times over tolerance (NASA 1990). Why? Builders figured it against a reflective null corrector whose field lens sat $1.3$ millimetres off its specified spacing (NASA 1990). Nothing failed in the polishing: the mirror matched the wrong ruler while warning checks sat brushed aside until launch.

In the second, physicists beneath Gran Sasso timed neutrinos fired from CERN along a $730\text{ km}$ path. Their first preprint claimed neutrinos beat light speed $c$ by $60.7 \pm 6.9\text{ (stat.)} \pm 7.4\text{ (sys.) ns}$ (Adam et al. 2012). Repeat runs echoed that early arrival with tiny scatter. Then a hardware hunt uncovered two opposite faults in the clock chain: a loose GPS fiber connector adding roughly $73\text{ ns}$ of delay, plus a fast $10\text{ MHz}$ oscillator shifting roughly $15\text{ ns}$ the other way (Adam et al. 2012). Once fixed, the gap collapsed to $(6.5 \pm 7.4\text{ (stat.) } {}^{+8.3}\_{-8.0}\text{ (sys.)})\text{ ns}$, or $(v - c)/c = (2.7 \pm 3.1\text{ (stat.) } {}^{+3.4}\_{-3.3}\text{ (sys.)}) \times 10^{-6}$ (Adam et al. 2012).

Even basic label slips wreck trajectories silently. Approaching Mars, NASA's Climate Orbiter ground software swapped impulse figures with mismatched metric and imperial units, staying crisp right until the probe vanished off course (NASA 1999). Displaced lenses, loose fibers, and unlabeled units all share one signature: **zero noisy scatter.** Every screen prints serene, repeatable digits until nature rejects the archive.

Before asking *who got left off the table*, Book III asks a prior question. **What does one cell measure, what math does its scale allow, how much jitter hides inside, and how long will the digit stay put?**

## 1. Resolution, Repeatability, Accuracy, and Drifting Standards

Every number in a briefing passes through an instrument: an interferometer, lab assay, survey, or ledger. Everyday talk lumps their virtues together, whereas metrology separates them cleanly through the *International Vocabulary of Metrology*, VIM, and the *Guide to the Expression of Uncertainty in Measurement*, GUM (BIPM et al. 2008/2012).

**Resolution** is the smallest real shift that moves an indication, while **display resolution** is just the smallest tick between printed digits (BIPM et al. 2008/2012). Extra decimal places sharpen neither sensitivity nor truth. **Measurement precision**, measuring how closely repeat readings cluster, splits into three tiers (BIPM et al. 2008/2012):

- **Repeatability:** replicates using one method, operator, device, and setting over a short window.
- **Intermediate precision:** replicates at one site across longer spans with rotating operators or recalibrations.
- **Reproducibility:** replicates across separate sites, teams, and measuring setups.

Only beyond precision sits **accuracy**: closeness to the true quantity value, never merely to a house reference (BIPM et al. 2008/2012). **Metrological traceability** chains working gauges back up to higher standards with logged error budgets. Still, a clean chain cannot fix an offset baked into the top standard itself (NASA 1990).

Picture a clinic thermometer dropped on a tile floor. It reads to tenths of a degree and gives the exact same fever five times straight. High display resolution calms the nurse, while tight repeatability shows the sensor stopped jittering; neither proves the patient has a fever. Testing accuracy means stepping outside the gadget's own loop to check against an independent benchmark across its full working range.

### Type A, Type B, and the Illusion of Fixed Artifacts

Does the GUM split between **Type A** and **Type B** map to "random" versus "systematic" error? No (BIPM et al. 2008/2012). Type A gauges uncertainty statistically from a series of readings. Type B uses other reasoned grounds: calibration certificates, drift bands, or definition limits. Known systematic offsets belong in the measurement model as corrections, with each correction's own uncertainty folded into the total budget (BIPM et al. 2008/2012; JCGM 2008/2011).

Watch a sneaky algebra trap when subtracting two readings from one device. Taking a difference cancels any shared constant zero offset. It never cancels independent random noise, whose variances *add*, and it leaves gain tilt on real changes untouched. Likewise, root-sum-of-squares pooling works only under zero covariance. When one common bias shoves both readings the same way, uncertainties add straight across instead of canceling.

Even sovereign standards creep silently. For over a century, the kilogram lived inside a platinum-iridium cylinder near Paris, the International Prototype of the Kilogram, or IPK. Test a bar solely against itself and drift looks zero by fiat. Only decades of cross-checks caught the creep. Between the third periodic check of 1988–1992 and the 2014 BIPM campaign, the working mass scale shifted by roughly $35\ \mu\text{g}$ relative to the IPK (Stock, Davis, de Mirandés, & Milton 2019). That drift pushed the 2019 SI redefinition tying base units to fixed constants of nature (BIPM 2019; Stock, Davis, de Mirandés, & Milton 2019).

Yet fixed constants never wipe out hidden lab offsets. Independent measures of Newton's constant $G$ scatter with a Birge ratio near $5$, far past claimed error bars. CODATA 2014 recommended $6.67408 \times 10^{-11}\text{ m}^3\text{ kg}^{-1}\text{ s}^{-2}$, with relative standard uncertainty $4.7 \times 10^{-5}$, or $47\text{ ppm}$ (Rothleitner & Schlamminger 2017). A Birge ratio that high warns that teams are not just drawing unlucky samples around one truth. Unmodeled physics lurks outside somebody's error bar.

Training leaves analysts even less ready for nonlinear error. A survey of $43$ European uncertainty courses found linear propagation ruling across overlapping categories in Table 1 (Klauenberg et al. 2024). It appeared in $13$ of $15$ national metrology institute courses, $23$ of $24$ lab courses, $6$ of $6$ legal metrology courses, and $15$ of $16$ university courses. Monte Carlo propagation lagged at $7$ of $15$, $8$ of $24$, $1$ of $6$, and $9$ of $16$. Multivariate modeling fell below $10\\%$ in labs: $2$ of $24$ lab courses, $3$ of $15$ NMI, $0$ of $6$ legal, and $2$ of $16$ university (Klauenberg et al. 2024).

Even after calibration holds, a second trap waits in the spreadsheet column: **treating every printed number like ordinary arithmetic.**

## 2. Scales, Permissible Operations, and the Politics of Commensuration

In 1946, psychologist S. S. Stevens drew a line that reshaped empirical work (Stevens 1946). Measurement assigns numerals to things by rules. The *group of permissible transforms* that keep a rule true decides which stats stay meaningful. Krantz, Luce, Suppes, and Tversky later built that claim into full axiomatic theory, spelling out when order and joining actually earn addition or ratios (Krantz, Luce, Suppes, & Tversky 1971).

Four scale types sort every archive column cleanly (Stevens 1946):

| Scale | Empirical Relation Preserved | Permissible Transformations | Meaningful Summaries | Forbidden Arithmetic |
| :--- | :--- | :--- | :--- | :--- |
| **Nominal** | Equivalence ($A = B$) | Any bijection (relabeling) | Counts, proportions, mode | Medians, means, differences, ratios |
| **Ordinal** | Strict order ($A \prec B$) | Any strictly increasing monotone map $\psi$ | Order-position quantiles, rank correlations, pairwise dominance | Arithmetic means, standard deviations, difference ratios |
| **Interval** | Equality of intervals | Positive affine maps $x \mapsto ax + b$ ($a > 0$) | Means, standard deviations, differences, ratios of differences, Pearson correlation | Ratios of raw readings ($x\_2 / x\_1$) |
| **Ratio** | Equality of ratios and true physical zero | Positive dilations $x \mapsto ax$ ($a > 0$) | Ratios, geometric means (positive domain), coefficients of variation | Treating arbitrary offsets as zero |

Frederic M. Lord teased rigid scale cops with football jersey numbers (Lord 1953). Sure, software happily averages locker tags or kilograms alike. The real test is simpler: does your *verdict* survive valid recodings (Stevens 1946; Krantz, Luce, Suppes, & Tversky 1971)?

That test bites hardest on **ordinal ratings**. On labels like *none*, *mild*, *moderate*, *severe*, and *critical*, *severe* beats *moderate*, yet nothing spaces the rungs evenly. Summation by parts exposes the catch: comparing means under any rising coding weights each cumulative gap by step width $\Delta \psi\_k$. When cumulative curves cross, **stretching the top gap crowns one group, while stretching the bottom gap crowns the other without moving a single patient** (proof in Formal Note §4).

How often do real journals fall for that? Liddell and Kruschke audited $2016$ issues of *JPSP*, *Psychological Science*, and *JEP:G* that used Likert scales: $38$, $20$, and $20$ articles respectively (Liddell & Kruschke 2018). Out of $78$ found, $10$ were excluded, and all $68$ eligible papers, $100\\%$, ran metric models instead of ordinal ones.

Testing Amazon *Drama* ratings across $36$ movies yielded stark flips. Those movies spanned $502$ to $111{,}232$ reviews in prose, with Figure 6 printing Case 18 at $N = 501$. Cases 5 and 6, at $N = 1{,}201$ and $N = 13{,}897$, reversed sign: metric mode $-0.416$ with $95\\%$ HDI $[-0.503, -0.329]$, against ordered-probit mode $1.24$ with $95\\%$ HDI $[0.818, 1.79]$. Power also eroded at nearly matched sample SDs in Cases 29 versus 35, both near $1.2$ (Liddell & Kruschke 2018).

Clinical rubrics deserve the same cool eye. Virginia Apgar summed five newborn signs scored $0$, $1$, or $2$ onto a $0$ to $10$ scale for fast bedside triage (Apgar 1953). Practical, yes; a verified equal-interval ruler that travels untouched across clinics, no.

### Commensuration: When Numbers Rewrite What Counts

Why do bureaucracies keep flattening unlike qualities onto one number? Espeland and Stevens called it **commensuration** (Espeland & Stevens 1998). Prices equate forest land, grain, and human hours. Star ratings blend surgical survival with parking ease and cafeteria warmth. Rankings fuse library books, grant cash, and graduate debt. Standardization buys portability so strangers can inspect distant sites without local craft (Porter 1995; Daston 1995). Yet every metric acts like a sieve. It delivers portable, impersonal summaries, with or without accuracy, by dumping nuances that refuse one ruler (Daston 1995).

Conversion weights are never purely technical. They are political, because they decide which losses can trade against which gains (Espeland & Stevens 1998). Drop wetlands, schools, or grief onto one column, and arithmetic invites **substitution**. Cheap wins quietly buy excuses for irreversible collapse. That exact illusion is what the non-compensatory Leontief minimum refuses to allow.

Two validity tests tighten the check further. Borsboom, Mellenbergh, and van Heerden insisted a test is valid only if the target trait truly *exists* and shifts in it *causally* move the score (Borsboom, Mellenbergh, & van Heerden 2004). Samuel Messick widened the frame to three failure modes: **construct underrepresentation** (leaving out what matters), **construct-irrelevant variance** (letting clutter drive scores), and **consequential validity**, meaning the harm triggered once money or liberty tracks flawed cutoffs (Messick 1995).

In living biology, Georges Canguilhem argued that vital norms shift with context rather than floating as timeless constants (Canguilhem 1943/1966). Clinical, legal, and plant thresholds need local re-checks whenever populations change. Messick's third channel also points ahead to metric gaming in Book V (Espeland & Sauder 2007). Even before incentives bend a dial, though, a quieter flaw spoils honest readings: **judges disagreeing on the very same file.**

## 3. Bias Versus Noise: Level, Pattern, and Occasion

When decisions bounce around, managers hunt reflexively for **bias** and ignore half the error. Daniel Kahneman, Olivier Sibony, and Cass R. Sunstein paired bias with **noise**, unwanted scatter among judgments that *ought* to match (Kahneman, Sibony, & Sunstein 2021). Two shooters clustered tightly high-right show bias, while shots ringing the bullseye evenly average to zero bias yet scream noise. Annual averages smooth noise away nicely, while real people absorb wild luck and unfair swings.

Pairing Kahneman, Sibony, and Sunstein with generalizability theory splits **system noise** into three pieces with distinct fixes (Kahneman, Sibony, & Sunstein 2021; Cronbach, Rajaratnam, & Gleser 1963):

1. **Level noise:** average harshness or leniency gaps across judges or labs.
2. **Pattern noise:** steady judge-by-case quirks left after stripping average leniency, such as Judge $A$ tough on offense one and soft on two while Judge $B$ flips. Splitting this stable clash from transient swings refines the broad pattern-noise label for repeat audits (Cronbach, Rajaratnam, & Gleser 1963).
3. **Occasion noise:** scatter when the *same judge* reads the *same file* twice, swayed by fatigue, hour, mood, or case order.

### What Empirical Noise Audits Actually Find

Trained experts rarely march in step. Elmore and colleagues had $115$ pathologists, $91\\%$ of eligible consenting, read $60$ breast biopsies each across $240$ cases for $6{,}900$ readings against a three-expert reference (Elmore et al. 2015). Overall match hit $75.3\\%$ with $95\\%$ CI $73.4\\%$ to $77.0\\%$, or $5{,}194$ of $6{,}900$. Invasive cancer hit $96\\%$ ($95\\%$ CI, $94\\%$ to $97\\%$). Ductal carcinoma in situ reached $84\\%$ ($95\\%$ CI, $82\\%$ to $86\\%$). Benign without atypia hit $87\\%$ ($95\\%$ CI, $85\\%$ to $89\\%$; $13\\%$ overinterpretation). Then came borderline atypia, where agreement crashed to **$48\\%$**, with $95\\%$ CI $44\\%$ to $52\\%$, $17\\%$ overinterpretation, and $35\\%$ underinterpretation (Elmore et al. 2015).

Re-reading the exact same glass slides at least $8$ months later exposes **occasion noise** raw. Across $187$ pathologists logging $4{,}342$ reads of $116$ melanoma cases, including $118$ repeat readers, shifting from AJCC 7th to 8th edition rules moved every score modestly (Elmore et al. 2018). For T1a cases, intraobserver reproducibility rose from $59\\%$ ($95\\%$ CI, $56\\%$ to $63\\%$) to $64\\%$ ($95\\%$ CI, $62\\%$ to $67\\%$). Pairwise agreement moved from $41\\%$ ($95\\%$ CI, $39\\%$ to $44\\%$) to $51\\%$ ($95\\%$ CI, $48\\%$ to $53\\%$). Reference match climbed from $44\\%$ ($95\\%$ CI, $41\\%$ to $48\\%$) to $54\\%$ ($95\\%$ CI, $51\\%$ to $57\\%$). T1b or higher rose from $72\\%$ ($95\\%$ CI, $69\\%$ to $75\\%$) to $78\\%$ ($95\\%$ CI, $75\\%$ to $80\\%$; Elmore et al. 2018).

Surely a mandatory second opinion fixes that? Piepkorn's team tested it across $187$ pathologists: $113$ general and $74$ dermatopathologists, totaling $8{,}976$ initial reads and $11{,}603{,}808$ ordered triples (Piepkorn et al. 2019). Single-read error barely budged, slipping from $47.9\\%$ ($95\\%$ CI, $46.7\\%$–$49.1\\%$) to $44.8\\%$ ($95\\%$ CI, $42.5\\%$–$47.1\\%$; $P < .001$). Overinterpretation fell from $6.3\\%$ to $3.1\\%$. Yet **underinterpretation stood still** at $41.6\\%$ versus $41.7\\%$, with $95\\%$ CI $40.3\\%$–$43.0\\%$ and $95\\%$ CI $39.2\\%$–$44.2\\%$. Pairwise agreement rose from $54.8\\%$ to $64.3\\%$ and $\kappa$ from $0.42$ to $0.55$ (Piepkorn et al. 2019). Pooling correlated readers trims scatter slightly while shared bias walks right through.

Courts show the same jagged spread across $758{,}027$ New York City pretrial cases: $554{,}689$ working and $203{,}338$ lock-box (Kleinberg et al. 2017/2018). Judges released $48.5\\%$ of defendants in the predicted riskiest $1\\%$ bin, which carried $62.6\\%$ predicted crime risk, $56.3\\%$ failure to appear, $62.7\\%$ rearrest, and $4.8\\%$ serious violent crimes. Second-leniency-quintile judges drew just $33.2\\%$ of extra jailings from the riskiest $12.0\\%$ (Kleinberg et al. 2017/2018).

No wonder simple mechanical rules often beat experts, backing Paul Meehl's classic claim (Meehl 1954). Across $136$ studies, mechanical rules won $33\\%$ to $47\\%$ of comparisons versus $6\\%$ to $16\\%$ for human judges, averaging roughly $10\\%$ better accuracy (Grove et al. 2000). Deterministic rules kill occasion and level noise dead, yet still replay any bias baked into their weights.

Can teams cut noise *without* handing judgment to a black box? Yes, through **decision hygiene** (Kahneman, Sibony, & Sunstein 2021). Like handwashing, you fix the workflow because you cannot spot which case will catch a noise spike:

- **Break facts apart first:** Score separate factual cues before reaching an overall verdict. Early halo impressions lose their grip.
- **Record private calls before talk:** Collect independent estimates before debate starts. Open discussion triggers herd drift toward the loudest voice or highest badge.
- **Anchor on real cases:** Compare files to shared reference dossiers, not fuzzy words like *high*, *moderate*, or *likely*. Level drift shrinks.
- **Audit noise directly:** Run blind duplicate reads across raters and months. Remember true intuition grows only in high-validity arenas with fast, clear feedback, rarely in long-horizon strategy (Kahneman & Klein 2009).

## 4. When Noise Corrodes Relationships: Classical Attenuation Versus Berkson Design

Noise plays an even trickier game inside regressions. Add independent zero-mean noise to an *outcome* $Y$, and dots just spread vertically. Error bars widen, while the slope stays centered on $\beta$.

Now add that exact same noise to a **predictor** $X$, like a jittery rooftop soot gauge standing in for street air. Extremes scatter inward along the horizontal axis. Low true values read high and drag the curve up on the left. High true values read low and pull it down on the right. **Classical errors-in-variables flattens the slope toward zero** by the reliability ratio $\kappa\_{\mathrm{rel}} = \sigma\_X^2 / (\sigma\_X^2 + \sigma\_u^2) < 1$ (Formal Note, Section 2). Real dangers get misread as "weak." Difference a panel to cancel fixed offsets, and you often make attenuation worse whenever true exposure shifts slower than sensor jitter.

Flip the setup to meet **Berkson error** (Berkson 1946). Set an oven dial cleanly to fixed targets $X^\ast$, and let true chamber heat $X$ wobble around each setting with zero conditional mean error. That wobble lands in the residual, not in $X^\ast$. The population slope stays unattenuated (Berkson 1946). Reading nature noisily (*classical*) is a different animal from targeting doses noisily (*Berkson*).

And never let software auto-delete wild raw spikes. Ground Dobson meters at Halley Bay spotted steep springtime Antarctic ozone loss (Farman, Gardiner, & Shanklin 1985). Meanwhile, Nimbus-7 TOMS quality filters flagged those astonishingly low readings against old climatology and hid them from routine maps. Because raw radiances stayed intact, reprocessing confirmed the continental hole fast (Stolarski et al. 1986). Auto-cleaning belongs in a *flag* layer above locked raw traces, never in a shredder.

Mind one last divide: **non-differential** noise (independent of the true outcome residual) versus **differential** noise (tied to outcome or treatment). Measure blood pressure sloppier for stressed patients, or track smoke less carefully on peak shifts, and attenuation stops bounding the truth. Differential error can inflate, flatten, or even flip a slope's sign. That calls for direct calibration on an audit subsample.

## 5. Moving Targets: Real-Time Vintages and Data Revisions

Even crisp ratio-scale numbers shift after publication. Early economic and health releases get revised as late surveys arrive, seasonal fits update, and base weights change. Judging yesterday's choice with today's revised table commits **look-ahead leakage**.

Dean Croushore and Tom Stark built the Philadelphia Fed real-time dataset to freeze each release **vintage** intact (Croushore & Stark 1999; 2001). In Working Paper No. 99-4 (Section IV, Fig. IV.2), comparing three snapshots (February 1986, November 1993, and February 1998) over $1947\text{ Q2}$ through $1985\text{ Q4}$ exposed swings of nearly $5$ percentage points for the same quarter's annualized real consumption growth. Gaps above $2$ points were routine (Croushore & Stark 1999).

Early U.S. macro releases are not pure-**"news"** forecasts of later values. Revisions show nonzero means, loom large next to the base series, and stay predictable from release-time data (Aruoba 2008). In a crisis, that hurts twice. Treat a first print as final truth and you over-steer on early noise; ignore upward drift and buffers starve behind closed doors.

Digital storage leaks in three matching ways:

- **Bitemporal custody:** Separate event time from archive arrival time in append-only logs so reviewers see what voters actually saw (Snodgrass 2000).
- **Schema evolution:** Software updates quietly rewrite column meanings. MediaWiki cycled through $171$ distinct schemas across $4$ years and $7$ months, April 2003 to November 2007, stretching from $17$ to $34$ tables (Curino, Moon, Tanca, & Zaniolo 2008).
- **Physical bit drift:** Disks rot silently. Over $41$ months, $1.53\text{ million}$ NetApp drives logged more than $400{,}000$ checksum mismatches, clustered in space and time (Bairavasundaram et al. 2008).

Frozen vintage snapshots, versioned schemas, and checksum logs are not red tape. They are the bare floor for keeping yesterday's numbers honest.

## 6. Domain Boundary: Where Better Instruments Cannot Save You

Better gauges still slam into five solid walls:

1. **Precision never fixes a wrong reference or target.** Polishing Hubble's mirror against a slipped lens only perfected a flaw (NASA 1990). Low-noise healthcare spending scores still steer care away from clinical need (Obermeyer et al. 2019; Messick 1995).
2. **Commensuration never erases unlike values.** Collapsing separate harms onto one scale hides hard limits (Espeland & Stevens 1998): **the minimum is not a weighted sum** (Leontief 1941).
3. **Pooling correlated judges never cures shared bias.** Mandatory second reads left shared underinterpretation right where it stood (Piepkorn et al. 2019; Elmore et al. 2018).
4. **Linear error bars break under curves and fat tails.** Routine training skips Monte Carlo and multivariate work (Klauenberg et al. 2024), leaving nonlinear risk mispriced.
5. **A spotless ruler reads only what crosses the scale.** Zero-noise gauges stay blind to every person, ship, or record barred from the room. That doorway waits in the next chapter.

> **Maxim:** Treat every printed digit as a claim about three things at once: the physical standard behind it, the transformations its scale allows, and the vintage clock when it was sealed. Never mistake tight scatter for true aim, never average ordered rungs without testing whether stretching the gaps flips the verdict, and never throw away the raw trace that looks too strange to fit last year's map.

## Formal Note

This note supplies the exact symbolic derivations, regularity conditions, and boundary caveats supporting Sections 2 through 5, harmonized with [Appendix A](appendix-a-mathematics.md) and the collision-free symbol registry in [Appendix E](appendix-e-lexicon.md). Every expression remains strictly symbolic; no parameter receives an ungrounded numeric instantiation.

*Symbol disambiguation.* Inside this chapter: $\sigma\_{\mathrm{level}}^2$, $\sigma\_{\mathrm{pattern}}^2$, and $\sigma\_{\mathrm{occasion}}^2$ denote orthogonal judgment-error variance components; $\kappa\_{\mathrm{rel}} \in (0, 1)$ denotes the classical errors-in-variables reliability ratio (separate from performative contraction modulus $\kappa\_{\mathrm{RRM}}$ and spectral condition number $\kappa\_2$); $u$ denotes predictor measurement error (separate from trajectory control tape $\mathbf{u}\_t$); $r\_{t\mid t,T}$ denotes a macroeconomic vintage revision (separate from selection indicator $R \in \lbrace 0, 1 \rbrace$ and physical vital reserve $R\_{\mathrm{res}}$); and $\rho\_{R,Y}$ (data-defect correlation), $\rho\_{\mathrm{ICC}}$ (intra-cluster correlation), and $\rho\_q$ (queue utilization) remain strictly disjoint throughout.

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
