# Underdetermination, Partial Identification, and Severe Tests

<figure class="stoch-figure stoch-logo-figure">
  <svg xmlns="http://www.w3.org/2000/svg" width="800" height="132" viewBox="0 0 800 132" fill="none" role="img" aria-label="Stochology BOOK III · CH19 · Underdetermination, Partial Identification, and Severe Tests">
  <defs>
    <linearGradient id="bk3-ch19-bar" x1="2" y1="78" x2="498" y2="78" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#03669c"/>
      <stop offset="52%" stop-color="#4cc9ff"/>
      <stop offset="100%" stop-color="#03669c" stop-opacity="0.28"/>
    </linearGradient>
    <radialGradient id="bk3-ch19-glow" cx="50%" cy="50%" r="52%">
      <stop offset="0%" stop-color="#4cc9ff" stop-opacity="0.42"/>
      <stop offset="55%" stop-color="#e0eef7" stop-opacity="0.34"/>
      <stop offset="100%" stop-color="#03669c" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="bk3-ch19-well" cx="38%" cy="35%" r="65%">
      <stop offset="0%" stop-color="#e0eef7"/>
      <stop offset="100%" stop-color="#4cc9ff"/>
    </radialGradient>
  </defs>
  <g>
    <circle cx="64" cy="66" r="50" fill="url(#bk3-ch19-glow)"/>
    <circle cx="64" cy="66" r="42" stroke="#03669c" stroke-width="1.2" stroke-dasharray="3 3" stroke-opacity="0.48"/>
    <rect x="18" y="48" width="92" height="36" rx="5" fill="#e0eef7" fill-opacity="0.68" stroke="#03669c" stroke-width="1.6" stroke-dasharray="4 2.5"/>
    <rect x="38" y="54" width="52" height="24" rx="3" fill="#4cc9ff" fill-opacity="0.28" stroke="#03669c" stroke-width="2.2"/>
    <line x1="64" y1="24" x2="64" y2="108" stroke="#03669c" stroke-width="1.5" stroke-dasharray="4 3" stroke-opacity="0.72"/>
    <circle cx="18" cy="66" r="5.6" fill="url(#bk3-ch19-well)" stroke="#03669c" stroke-width="1.8"/>
    <circle cx="18" cy="66" r="2.2" fill="#03669c"/>
    <circle cx="110" cy="66" r="5.6" fill="url(#bk3-ch19-well)" stroke="#03669c" stroke-width="1.8"/>
    <circle cx="110" cy="66" r="2.2" fill="#03669c"/>
    <circle cx="64" cy="66" r="7.2" fill="#e0eef7" stroke="#03669c" stroke-width="2.4"/>
    <circle cx="64" cy="66" r="3.1" fill="#4cc9ff" stroke="#03669c" stroke-width="1.1"/>
  </g>
  <g transform="translate(148, 0)">
    <text x="2" y="27" fill="#03669c" font-family="ui-monospace, 'Cascadia Code', monospace" font-size="10.5" font-weight="700" letter-spacing="1.2">BOOK III · FOG &amp; ARCHIVE</text>
    <text x="498" y="27" text-anchor="end" fill="var(--logo-meta, #475569)" font-family="ui-monospace, 'Cascadia Code', monospace" font-size="10.5" font-weight="700" letter-spacing="1.0">CH19 · SEVERE TESTS</text>
    <text x="0" y="59" fill="var(--logo-ink, #0f172a)" font-family="system-ui, -apple-system, 'Segoe UI', Roboto, sans-serif" font-size="16.8" font-weight="800" letter-spacing="0.45">UNDERDETERMINATION, PARTIAL IDENTIFICATION, AND SEVERE TESTS</text>
    <line x1="2" y1="78" x2="392" y2="78" stroke="url(#bk3-ch19-bar)" stroke-width="1.8"/>
    <circle cx="408" cy="78" r="6.2" stroke="#4cc9ff" stroke-width="1.6" stroke-dasharray="2.2 1.6"/>
    <circle cx="408" cy="78" r="3.8" fill="#e0eef7" stroke="#03669c" stroke-width="1.8"/>
    <circle cx="426" cy="78" r="2.2" fill="#4cc9ff"/>
    <circle cx="442" cy="78" r="2.2" fill="#4cc9ff"/>
    <circle cx="458" cy="78" r="3.8" fill="#e0eef7" stroke="#03669c" stroke-width="1.8"/>
    <circle cx="476" cy="78" r="2.2" fill="#4cc9ff"/>
    <circle cx="492" cy="78" r="3.8" fill="#03669c"/>
    <text x="2" y="104" fill="var(--logo-meta, #475569)" font-family="ui-monospace, 'Cascadia Code', monospace" font-size="10.4" font-weight="600" letter-spacing="0.5">DUHEM–QUINE · MANSKI &amp; LEE BOUNDS · MAYO SEVERITY · E-BH · CONFOUNDING E-VALUE</text>
  </g>
  </svg>
</figure>

> An archive rarely lies with a single fabricated digit; it misleads more quietly by omitting the records that would separate competing explanations, then tempting anxious actors to plug convenient guesses into the silence. Honest inquiry measures the exact width of what the record refuses to settle and subjects every remaining claim to tests built to expose it failing.

## 1. The Web of Belief and the Rescue Excuse

Picture a bank risk committee meeting on a Monday morning after a thin-tailed loss model breaches its monthly limit three times in four weeks. The bell-curve core remains mounted on the dashboard. No one retires it. Instead, the risk officer attributes breach one to a delayed vendor price feed, breach two to an awkward holiday calendar, and breach three to a temporary dealer withdrawal. By noon, every observed failure sits inside a local repair story, and the central theory survives untouched without making a single risky prediction about Tuesday.

That scene is not a quirk of finance; it exposes a structural vulnerability inside every empirical inquiry. No observation arrives bare. A liquid thermometer reading presupposes thermal expansion; a hospital severity score presupposes billing codes; a household survey definition quietly determines whether displaced families enter the denominator. Philosophers call this the **theory-ladenness of observation**, and it prevents raw data from ever acting as an unmediated oracle.

Independent intellectual traditions spotted that danger long before modern European philosophy formalized it. In the Pāli *Kālāma Sutta*, listeners are urged not to accept claims merely from report, lineage, tradition, or the prestige of a teacher, but to examine directly in practice, checked among the wise, what leads to benefit versus harm (Bodhi 2012). In eleventh-century Cairo, Ibn al-Haytham wrote *Al-Shukūk ʿalā Baṭlamyūs* (*Doubts Concerning Ptolemy*), refusing blind deference to classical masters and demanding logical proof paired with observable demonstration (Sabra & Shehaby 1971). In *Kitāb al-Manāẓir* (*The Optics*), he refined controlled experimental variation (*iʿtibār*) into a public, repeatable test capable of separating rival hypotheses under scrutiny by any critic (Sabra 1989).

Karl Popper (1959 [1934]) sharpened that skeptical discipline into a logical asymmetry: no finite heap of confirmations proves a universal law true, yet a single genuine counterexample refutes it deductively. Empirical content grows with what a hypothesis explicitly forbids. An elastic slogan that calls yesterday's rally "liquidity confidence" and tomorrow's crash "endogenous sentiment shift" forbids nothing, risks nothing, and teaches nothing. To count as empirical science, a claim must stake out a non-empty **forbidden set** of observations capable of proving it wrong.

Yet the Monday morning risk committee reveals why pure falsificationism breaks on contact with messy archives. Pierre Duhem (1906) showed that a core hypothesis never confronts nature alone; it rides lashed to an entire bundle of auxiliary assumptions governing instruments, calibrations, boundaries, and recording channels. If the bundle implies observation $O$ and the archive delivers $\neg O$, deductive logic proves only that *something* in the bundle failed. Logic alone never points a finger at the guilty clause. Duhem (1906) held that physics meets reality as an experimental whole (*tout un ensemble*), leaving investigators to localize the fault through disciplined judgment (*bon sens*) rather than mechanical deduction.

Willard Van Orman Quine (1951) extended that holism across the entire web of belief: by executing drastic revisions to background assumptions, almost any favored statement can be held true despite contrary evidence. Thomas Kuhn (1962) added a historical fracture: rival paradigms do not merely adjust parameter numbers inside one shared frame; they can reshape taxonomic categories, instrument standards, and the very list of legitimate puzzles. P. Kyle Stanford (2006) widened the challenge further through the **problem of unconceived alternatives**: even when investigators test every hypothesis on the table, history repeatedly shows that the strongest rival explanation had not yet been imagined by anyone in the room.

When logic refuses to pinpoint the broken clause automatically, how do disciplined institutions distinguish legitimate repair from endless evasion? Imre Lakatos (1970) proposed evaluating sequences of theories rather than isolated snapshots. Around an inner **hard core** shielded from instant abandonment sits a malleable **protective belt** of auxiliary clauses. A research programme is **theoretically progressive** when belt modifications predict novel, unexpected facts rather than merely patching yesterday's miss. It is **empirically progressive** only when some of those novel predictions actually survive confrontation with fresh observations. Otherwise, the programme is **degenerating**: a workshop busy inventing ad-hoc excuses that polish past fit while forecasting nothing new.

Paul Feyerabend (1970) pressed the indispensable counter-warning against turning Lakatos into a premature guillotine. Young theories routinely look clumsier than entrenched incumbents because their measuring instruments and auxiliary mathematics remain immature. Killing every challenger that trails on today's scoreboard smothers **counter-induction**, the exploration of bold hypotheses clashing with consensus before new observational tools mature (Feyerabend 1970). Notice the delicate equilibrium: limitless patience breeds untestable rescue excuses, whereas hair-trigger rejection crushes discovery. Navigating both perils requires pre-declared hypothesis budgets and severe tests built to catch error.

## 2. Severe Testing Against Selective Reporting

Walk from the bank committee room into a medical journal office where a randomized clinical trial boasts a tidy, statistically significant benefit on its featured endpoint. Buried in an ethics-committee archive across town sits its original protocol, listing a different primary endpoint and a cluster of adverse-event outcomes that never reached print.

What happens between protocol and print is not speculative folklore. Auditing a cohort of 102 randomized trials (122 journal articles, 3,736 outcomes) approved in Copenhagen and Frederiksberg between 1994 and 1995, Chan et al. (2004) compared original protocols directly against published articles. They found that 62% of trials changed, introduced, or omitted at least one primary outcome; on average, 50% of efficacy outcomes and 65% of harm outcomes per trial were incompletely reported. Selective silence tilted sharply toward flattering findings: statistically significant outcomes carried far higher odds of full reporting than non-significant ones, with a pooled odds ratio of 2.4 (95% CI 1.4–4.0) for efficacy and 4.7 (95% CI 1.8–12.0) for harm (Chan et al. 2004).

Statutory registries alone did not erase selective silence. Under the Food and Drug Administration Amendments Act (FDAAA) of 2007 Final Rule, DeVito, Bacon, and Goldacre (2020) audited 4,209 applicable clinical trials due to post results on ClinicalTrials.gov: only 1,722 (40.9%, 95% CI 39.4–42.2) reported results within the mandated 1-year deadline, and 2,686 (63.8%, 95% CI 62.4–65.3) submitted results at any time. In a prospective audit of 67 trials across five leading medical journals (*NEJM*, *The Lancet*, *JAMA*, *BMJ*, and *Annals of Internal Medicine*), the COMPare project found only 9 reported without discrepancies; 58 (87%) had outcome discrepancies (354 pre-specified outcomes omitted and 357 new outcomes silently added), only 29 (43%) had a publicly available protocol, and only 23 of 58 (40%) generated published correction letters, with a median delay of 99 days (Goldacre et al. 2019).

Silent outcome switching destroys the meaning of nominal error rates. John P. A. Ioannidis (2005) argued that when a field chases many weak hypotheses with low pre-study odds, small samples, and flexible analytical choices, most published significant findings are more likely to be false than true. His sweeping claim provoked sharp methodological pushback: Steven N. Goodman and Sander Greenland (2007) objected that Ioannidis (2005) applied harsh bias parameters across heterogeneous fields as though they formed a single uniform pool, warning that reliability must be evaluated study by study rather than dismissed by blanket cynicism. Holding both arguments together keeps audit honest: Ioannidis (2005) rightly exposes how low power plus reporting flexibility inflate false discoveries, while Goodman and Greenland (2007) rightly reject abandoning careful design appraisal.

Empirical replication initiatives put real shape on that tension. The Open Science Collaboration (2015) conducted 100 replications of studies from three psychology journals: 97% of original studies reported significant results (93 with $p < .05$ and four borderline up to $p = 0.0567$) compared with 36% of replications (35 of 97 positive originals, 36% overall), and mean effect size across 99 pairs fell from $r = 0.403$ in the originals to $r = 0.197$ in the replications. Reviewing institutional incentives, Smaldino and McElreath (2016) analyzed 44 reviews of social and behavioral science studies published between 1960 and 2011 and found mean statistical power for small effects ($d = 0.2$ at $\alpha = 0.05$) stuck at 0.24 with no detectable increase over time ($R^2 = 0.00097$); in their evolutionary model rewarding publication count, selection drove methodological effort downward and raised false discovery rates even when replication rates sat as high as 50%.

Deborah Mayo (1996; 2018) constructed **error-statistical severe testing** to defeat both weak false safety and post-hoc outcome fishing at once. Under Mayo's **Severity Principle**, data $\mathbf{x}\_0$ genuinely corroborate hypothesis $H$ only when $\mathbf{x}\_0$ fits $H$ *and* the test procedure would, with high probability, have produced an outcome *more discordant* with $H$ had $H$ actually been false (Mayo 2018). A tiny, noisy probe where serious danger slips easily inside a wide confidence band delivers "bad evidence, no test": its quiet non-rejection proves only dull instruments, never safe terrain. Conversely, exploring dozens of subgroups, exclusions, and endpoints until one crosses a nominal bar strips the procedure of severity because false nulls routinely survive that sieve. Andrew Gelman and Eric Loken (2014) named that branching hazard the "garden of forking paths": even absent deliberate fraud, data-dependent analytical forks turn noise into nominal significance.

Notice the mandatory prerequisite before any severity score holds weight: **statistical adequacy** (Spanos 2021). Auditors must run misspecification checks verifying that observations satisfy the test's probabilistic assumptions, including independence across units, tail shape, and parameter stability over time. If clustered hospital weeks masquerade as independent draws, nominal *p*-values claim rigor the archive never earned. To expose hidden specification forks instead of pretending one pipeline was inevitable, Sara Steegen et al. (2016) introduced **multiverse analysis**, while Uri Simonsohn, Joseph P. Simmons, and Leif D. Nelson (2020) developed **specification curve analysis** to display effect estimates across every defensible modeling choice.

Yet even flawless pre-registration and infinite sample size hit a harder barrier whenever the sampling design leaves counterfactual outcomes or dropped rows unobserved. That barrier hands the inquiry to partial identification.

## 3. Partial Identification: The Width Is the Finding

Classical textbook recipes reward forcing every missing observation under a convenient assumption until the algebra collapses onto a single crisp point. Charles Manski (1989; 1990; 2003) drew a permanent line between **sampling uncertainty** and **identification uncertainty**. Sampling uncertainty shrinks as you gather more independent draws from a fixed mechanism. Identification uncertainty refuses to vanish even if the archive grows to infinity, because the missing values belong to counterfactual states or vanished rows the design never recorded.

Consider an evaluation measuring a bounded physical outcome $Y \in [y\_{\min}, y\_{\max}]$. In a randomized relief trial with treatment $D = 1$ and control $D = 0$, suppose a fraction of households disappears before follow-up ($R = 0$). Treating missing households as identical on average to observed ones quietly invents a **missing completely at random** assumption the archive cannot test. Instead, Manski (1989; 1990; 2003) asks what the recorded data guarantee with zero missingness guesses: plug the worst physically possible value $y\_{\min}$ into every missing treated row and the best value $y\_{\max}$ into every missing control row for the sharp lower bound on the average treatment effect, then swap extremes for the sharp upper bound.

The resulting interval width equals the outcome range $(y\_{\max} - y\_{\min})$ multiplied by the sum of both arms' missingness fractions, staying completely frozen as sample size $n$ climbs. In a non-randomized observational study with complete outcome reporting, every unit still hides its opposite counterfactual: treated units conceal their untreated response and untreated units conceal their treated response. Cross-subtracting worst-case imputations locks the sharp no-assumption width at $y\_{\max} - y\_{\min}$ regardless of sample size or how closely baseline tables seem to match (Manski 1990; 2003).

**The width is the finding.** Manski (2003) stated the **Law of Decreasing Credibility**: stronger assumptions narrow identification intervals solely by spending credibility. Francesca Molinari (2020) sharpened the distinction between **non-refutable assumptions** (such as conditional ignorability without overidentifying exclusions, which shrink bounds to a point without ever risking contradiction against sample data) and **refutable assumptions** (such as instrumental-variable exclusions or monotonicity, which expose themselves to contradiction by producing an empty identified set when violated globally). When selection responds to private gain, parametric shortcuts become especially hazardous. James J. Heckman (1977) proved that without assumptions on latent error structure, even the *sign* of selection bias remains unidentified; classical two-stage corrections extrapolate unseen tails using bivariate normality and the inverse Mills ratio. In Roy (1951) self-selection models, where people choose whichever sector rewards their comparative advantage above a personal cutoff, even mild stochastic-dominance restrictions break down readily.

LaLonde's (1986) NSW job-training benchmark, detailed with exact figures in [Chapter 18](18-the-world-and-the-archive-selection-and-silence.md), illustrates that fragility sharply: swapping the randomized controls for CPS-1 reversed the estimated earnings effect, and propensity matching approached the experimental figure only by invoking non-refutable conditional ignorability alongside empirically checkable common support (Dehejia & Wahba 1999).

Two transparent partial-identification refinements tighten worst-case bounds without inventing Gaussian tails:

- **Differential attrition with monotone retention (Lee 2009):** In a randomized trial where more treated units stay observed than control units ($p\_{\mathrm{obs},1} \ge p\_{\mathrm{obs},0} > 0$), assume treatment never pushes out a unit that would have stayed observed under control ($R(1) \ge R(0)$). Trimming the excess retention share $q = 1 - p\_{\mathrm{obs},0}/p\_{\mathrm{obs},1}$ from the top tail and then the bottom tail of continuous treated outcomes delivers sharp bounds without requiring bounded support $[y\_{\min}, y\_{\max}]$ (Lee 2009). The exact price is estimand scope: Lee bounds describe *only* the always-observed core subgroup, never the whole population, and fail if monotonicity reverses.
- **Competing risks and right-censoring (Peterson 1976):** In clinical or engineering survival logs, records end when a rival failure cause strikes first or observation ceases. Standard **Kaplan-Meier** curves (Kaplan & Meier 1958) reweight remaining survivors assuming dropouts face the same future hazard as active units, a premise an archive cannot verify. Arthur V. Peterson Jr. (1976) replaced that silent premise with sharp worst-case bounds bracketing cause-$j$ latent net survival between crude all-cause survival below and one minus cumulative cause-$j$ incidence above (plus analogous cohort censoring bounds when early dropouts are treated alternately as immediate failures or full survivors).

When finite-sample noise overlays identification width, Guido W. Imbens and Charles F. Manski (2004) prevented an easy mistake. Imagine a marble guaranteed to lie inside a wide wooden plank: sampling jitter can push it off the left edge or the right edge, rarely both simultaneously. Fixed two-sided intervals pad both edges equally to achieve asymptotic coverage of the **entire identified set**. When the target is **pointwise coverage of the single true parameter**, Imbens and Manski (2004) calibrated an adaptive cutoff that narrows smoothly from a two-sided normal quantile (as width approaches zero) toward a one-sided quantile (as width dwarfs sampling noise), with ordering refinements and never-empty intervals added by Jörg Stoye (2009; 2021). Paired with Mayo (2018), a directional claim clears a substantive threshold only when the adaptive lower edge clears that threshold under verified statistical adequacy, complete frames, and honest physical limits.

Watch three boundaries that still break careless Manski bounds. First, **contractual caps versus physical ceilings**: mistaking an insurer's payout limit or reporting cap for the true physical maximum hides the unpaid tail and fabricates narrow intervals. Second, **unbounded tails**: without a finite physical ceiling, worst-case bounds stay infinite regardless of tail exponent. Third, ***Not askable* frame exclusions**: groups excluded before a roster opens leave zero missing rows behind. Ancient epigraphers facing broken stone carved the right standard: under the Leiden Convention (van Groningen 1932), editors place conjectured restorations in square brackets, mark missing spans with dots or dashes, and keep warning daggers (*crux desperationis*) for hopeless gaps instead of forging smooth limestone. Partial identification brings the Leiden Convention to quantitative archives.

## 4. Sequential Betting, Arbitrary Dependence, and Multiple Hypotheses

Move from a static archive into a live surveillance desk checking incoming alerts every week across dozens of correlated sites. Classical fixed-horizon *p*-values fracture under two routine realities: **optional stopping** (peeking repeatedly and halting the first week luck crosses a cutoff) and **arbitrary dependence** (overlapping patients, shared sensors, common macroeconomic regimes, or reused baselines).

Anytime-valid inference eliminates the peeking loophole by recasting hypothesis testing as a fair sequential game against the null model (Ville 1939; Shafer 2021; Howard et al. 2021; Ramdas et al. 2023; Grünwald, de Heide, & Koolen 2024). At each step $i$, an analyst stakes current wealth on a non-negative sequential ***e*-value**, $e\_i \ge 0$, constrained so that under every null law compatible with history $\mathcal{F}\_{i-1}$, expected next-step wealth never grows ($\mathbb{E}\_{H\_0}[e\_i \mid \mathcal{F}\_{i-1}] \le 1$). Multiplying consecutive bets creates a cumulative test supermartingale starting from unit wealth. By Jean Ville's (1939) inequality, no fair game systematically inflates wealth: the probability that cumulative wealth *ever* reaches $1/\alpha\_{\mathrm{test}}$ at *any* data-dependent stopping time never exceeds $\alpha\_{\mathrm{test}}$ (Ville 1939; Howard et al. 2021).

This betting discipline also disciplines Duhem-Quine belt refinements without killing discovery. Pre-registering a finite budget $K\_{\max}$ of auxiliary variants *before* data arrive splits unit wealth across $1 + K\_{\max}$ branches on a common filtration. The average process stays valid under the intersection null, and deflating every winning branch by $1/(1 + K\_{\max})$ controls family-wise error across the entire menu (Ramdas et al. 2023). By contrast, inventing post-hoc patches after misses and weighting them $(1 + j)^{-1}$ produces a harmonic sum exceeding one that diverges as patches accumulate, shattering Ville's bound. When reality genuinely refutes a frame's hard core, honest custody preserves every prior miss inside the permanent log, reopens the event algebra counter-inductively, and begins a fresh out-of-sample *e*-process on newly sealed observations.

Now scale from one test to a portfolio of $K$ hypotheses evaluated simultaneously across wards, markets, or genes. Yoav Benjamini and Yosef Hochberg (1995) introduced **false discovery rate** (FDR) control, capping the expected share of false alarms among all rejected hypotheses. Yet raw BH relies on independence or restrictive positive dependence among *p*-values; under unknown, negative, or adversarial dependence, raw BH can lose control unless heavily penalized.

Vladimir Vovk and Ruodu Wang (2021) established the algebra of sequential *e*-values: unlike *p*-values, whose average generally fails validity under arbitrary correlation, **any arithmetic average of valid *e*-values stays valid under arbitrary dependence** simply by linearity of expectation. Building directly on that insight, Ruodu Wang and Aaditya Ramdas (2022) constructed the ***e*-BH procedure**. Sort the $K$ sequential *e*-values descending ($e\_{(1)} \ge \dots \ge e\_{(K)}$) and reject the top $k^\ast$ hypotheses, where $k^\ast$ is the largest index satisfying $k^\ast e\_{(k^\ast)} / K \ge 1/\alpha\_{\mathrm{FDR}}$. The guarantee is strikingly clean: *e*-BH controls FDR at or below $\alpha\_{\mathrm{FDR}}$ under **arbitrary dependence**, shared datasets, and data-dependent stopping times (Wang & Ramdas 2022). Its cost is modest conservatism relative to finely tuned fixed-horizon *p*-values when ideal assumptions hold, purchasing durable immunity against peeking and undocumented correlation (Grünwald, de Heide, & Koolen 2024).

## 5. Confounding Sensitivity, Doubt Manufacture, and Vital Precaution

Draw a bright conceptual firewall here. Lowercase sequential ***e*-values** (Vovk & Wang 2021; Wang & Ramdas 2022) are forward betting multipliers against a null hypothesis. The uppercase **confounding *E*-value** (Ding & VanderWeele 2016; VanderWeele & Ding 2017) is an entirely unrelated retrospective sensitivity metric asking how strongly an unmeasured confounder must associate with *both* exposure and outcome simultaneously to explain away an observed risk ratio. Mixing sequential *e*-values with confounding *E*-values (VanderWeele & Ding 2017) conflates two separate mathematical scales.

The historical roots of confounding *E*-values (VanderWeele & Ding 2017) run straight through twentieth-century epidemiology. In their landmark lung-carcinoma case-control study, Richard Doll and Austin Bradford Hill (1950) carefully evaluated selection bias, interviewer effects, recording errors, and reverse causation before concluding that smoking is an important factor in producing lung carcinoma, candidly noting that observational records cannot automatically eliminate every unmeasured common cause. Critics promptly appealed to hypothetical hidden genetic factors. The Advisory Committee to the Surgeon General of the Public Health Service (1964) countered with Jerome Cornfield's minimum-strength argument: an unmeasured confounder can erase a strong observed association only if its link to exposure and its link to disease *both* clear a demanding floor, which no plausible mid-century rival matched against the heavy-smoking gradient.

A sharp confounding bounding factor removed parametric assumptions from Cornfield's logic (Ding & VanderWeele 2016), and a follow-up paper packaged that minimum symmetric strength as the confounding *E*-value (VanderWeele & Ding 2017). Notice how directly confounding *E*-values (VanderWeele & Ding 2017) disarm a recurring political tactic documented by Naomi Oreskes and Erik M. Conway (2010): **agnotology**, or manufacturing public doubt across tobacco smoke, acid rain, ozone depletion, chemical hazards, and climate change by demanding proof of zero conceivable residual confounding before acting. Quantifying the exact dual-link strength required forces vague skepticism onto a concrete, refutable hypothesis.

Yet by Manski's (2003) Law of Decreasing Credibility, even a massive confounding *E*-value (VanderWeele & Ding 2017) audits **only unmeasured confounding** on the stated risk-ratio scale. It confers zero immunity against outcome mismeasurement, selective reporting of harm endpoints (Chan et al. 2004), fabricated archives, or *Not askable* populations dropped completely outside the frame. Reporting a confounding *E*-value (VanderWeele & Ding 2017) on a point estimate alone while hiding a confidence limit near unity exaggerates robustness just as severely.

Finally, scientific proof standards and vital precaution obey different error costs. Under **inductive risk** (Rudner 1953; Douglas 2000), the gravity of potential error informs how strong evidence must be before certifying safety, without corrupting the evidence itself. Before March 1996, Britain's bovine spongiform encephalopathy inquiry exposed the price of flipping proof rules backward: inexpensive reversible precautions waited for near-certain causal confirmation while irreversible exposure unfolded across the public (Phillips et al. 2000). Honoring Georges Canguilhem's (1943/1966) living normativity and Wassily Leontief's (1941) non-compensatory discipline, **the minimum is not a weighted sum**: tight precision on one spreadsheet never compensates for missing voices or irreversible harm outside the perimeter.

## 6. Strategic Reading Rules Across Fog and Archive

Each instrument in this chapter seals one specific fracture between World and Archive; none substitutes for another.

| Instrument | Core Question Answered | Assumption Spent | Failure Mode That Destroys It |
| :--- | :--- | :--- | :--- |
| Duhem-Quine & Lakatos (Duhem 1906; Lakatos 1970) | Novel corroborated prediction or rescue excuse? | Pre-declared core, $K\_{\max}$, append-only log | Post-hoc patches or deleted misses |
| Severity & adequacy (Mayo 2018; Spanos 2021) | Could this test catch discrepancy $\delta\_{\min}$? | Statistical adequacy; unscreened reporting | Low power; outcome switching (Chan et al. 2004) |
| Manski bounds (Manski 1990; 2003) | What holds with zero missingness guesses? | Physical limits $[y\_{\min}, y\_{\max}]$; full frame | Contractual caps; *Not askable* omissions |
| Lee trimming (Lee 2009) | Effect on always-observed core? | Randomization; monotone retention; continuity | Reversed monotonicity; over-extrapolation |
| Peterson survival bounds (Peterson 1976) | Latent net survival under competing risks? | Observed crude survival and cause incidence | Unmodeled ties; naive independent censoring |
| Imbens-Manski (Imbens & Manski 2004) | Parameter noise around partial bounds? | Uniform normality; endpoint regularity | Confusing parameter vs. whole-set coverage |
| *e*-process & *e*-BH (Ville 1939; Wang & Ramdas 2022) | Alarms under peeking and arbitrary dependence? | Valid null *e*-values ($\mathbb{E}\_{H\_{0,k}}[e\_k] \le 1$) | Misspecified null; unbudgeted resets |
| Confounding *E*-value (VanderWeele & Ding 2017) | Confounder strength needed to erase RR? | Accurate measurement; complete frame; RR scale | Conflation with *e*-values; mismeasurement |

Controlling false discoveries via *e*-BH never cures non-randomized selection bias. Wide Manski bounds never uncover suppressed trial endpoints (Chan et al. 2004; Goldacre et al. 2019). And a large confounding *E*-value (VanderWeele & Ding 2017) still leaves causal intervention design and counterfactual accountability completely open.

## Formal Note

*Symbolic derivations of severe testing, sharp bounds, and confounding $E$-values aligned with [Appendix A](appendix-a-mathematics.md) and [Appendix E](appendix-e-lexicon.md). Sequential *e*-values ($e\_i, e\_k$) and cumulative wealth ($E\_t^{(j)}$) stay strictly distinct from the retrospective confounding $E$-value ($E\_{\mathrm{conf}}$, VanderWeele & Ding 2017).*

### 1. Duhem-Quine Negation and Pre-Registered Variant Dilution

Suppose core hypothesis $H$ together with auxiliary premises $A\_1, \dots, A\_k$ deductively entails observation $O$:

$$H \land A\_1 \land \cdots \land A\_k \implies O.$$

Observing $\neg O$ yields exclusively the disjunctive refutation $\neg H \lor \neg A\_1 \lor \cdots \lor \neg A\_k$, isolating failure to the conjunction rather than to $H$ alone (Duhem 1906; Quine 1951). For $1 + K\_{\max}$ sequential variants pre-declared at $t = 0$ on a common filtration $(\mathcal{F}\_t)$ with $\mathbb{E}\_{H\_{0,j}}[E\_\tau^{(j)}] \le 1$ at every stopping time $\tau$:

$$E\_t^{\mathrm{adj}} = \frac{1}{1 + K\_{\max}} \sum\_{j=0}^{K\_{\max}} E\_t^{(j)}, \qquad R\_{\mathrm{Lakatos}}\bigl(E\_t^{(j)}, K\_{\max}\bigr) = \frac{E\_t^{(j)}}{1 + K\_{\max}}.$$

Under the intersection null $H\_0 = \bigcap\_{j=0}^{K\_{\max}} H\_{0,j}$ with common valid law $P$, linearity gives $\mathbb{E}\_P[E\_\tau^{\mathrm{adj}}] \le 1$, so Ville's (1939) inequality guarantees $\mathbb{P}\_P(\sup\_{t \ge 1} E\_t^{\mathrm{adj}} \ge 1/\alpha\_{\mathrm{test}}) \le \alpha\_{\mathrm{test}}$. Across distinct branch nulls $H\_{0,j}$, the union bound gives:

$$\mathbb{P}\\!\left(\exists j : \sup\_{t \ge 1} R\_{\mathrm{Lakatos}}\bigl(E\_t^{(j)}, K\_{\max}\bigr) \ge \frac{1}{\alpha\_{\mathrm{test}}}\right) \le \sum\_{j=0}^{K\_{\max}} \mathbb{P}\_{H\_{0,j}}\\!\left(\sup\_{t \ge 1} E\_t^{(j)} \ge \frac{1 + K\_{\max}}{\alpha\_{\mathrm{test}}}\right) \le \alpha\_{\mathrm{test}}.$$

Unbudgeted post-hoc weights $(1 + j)^{-1}$ produce the harmonic sum $H\_{K\_{\mathrm{tweak}}+1} = \sum\_{j=0}^{K\_{\mathrm{tweak}}}(1 + j)^{-1} > 1$ for every $K\_{\mathrm{tweak}} \ge 1$, violating the unit initial-wealth ceiling and breaking Ville's guarantee. Uniform deflation enforces multiplicity control only; it never proves Lakatosian novel corroboration or blocks opportunistic contraction of $\mathcal{F}\_t$ (Lakatos 1970).

### 2. Manski Worst-Case Bounds, Lee Trimming Share, and Peterson Bounds

Let outcome $Y$ satisfy known finite physical limits $y\_{\min} \le Y \le y\_{\max}$ with $y\_{\min} < y\_{\max}$. For a single population with missingness fraction $p\_{\mathrm{miss}} := \mathbb{P}(R = 0) \in [0, 1]$ and observed mean $\bar{Y}\_{\mathrm{obs}} := \mathbb{E}[Y \mid R = 1]$ (convention $(1 - p\_{\mathrm{miss}})\bar{Y}\_{\mathrm{obs}} := \mathbb{E}[RY]$ at $p\_{\mathrm{miss}} = 1$), the Law of Total Expectation gives $\mathbb{E}[Y] = (1 - p\_{\mathrm{miss}})\bar{Y}\_{\mathrm{obs}} + p\_{\mathrm{miss}}\mathbb{E}[Y \mid R = 0]$, producing sharp single-arm bounds:

$$L^{\mathrm{M}} = (1 - p\_{\mathrm{miss}})\bar{Y}\_{\mathrm{obs}} + p\_{\mathrm{miss}} y\_{\min}, \qquad U^{\mathrm{M}} = (1 - p\_{\mathrm{miss}})\bar{Y}\_{\mathrm{obs}} + p\_{\mathrm{miss}} y\_{\max},$$

whose width is identically $U^{\mathrm{M}} - L^{\mathrm{M}} = p\_{\mathrm{miss}}(y\_{\max} - y\_{\min})$, independent of sample count $n$.

For a two-arm randomized or unconfounded trial with $D \in \lbrace 0, 1 \rbrace$, $D \perp (Y(1), Y(0))$, overlap $0 < \mathbb{P}(D = 1) < 1$, consistency ($Y = Y(D)$ when $R = 1$), and retention $p\_{\mathrm{obs}, d} := \mathbb{P}(R = 1 \mid D = d) \in [0, 1]$, write arm bounds $L\_d^{\mathrm{M}} = p\_{\mathrm{obs}, d}\bar{Y}\_{\mathrm{obs}, d} + (1 - p\_{\mathrm{obs}, d}) y\_{\min}$ and $U\_d^{\mathrm{M}} = p\_{\mathrm{obs}, d}\bar{Y}\_{\mathrm{obs}, d} + (1 - p\_{\mathrm{obs}, d}) y\_{\max}$. Cross-subtracting yields sharp bounds on $\mathrm{ATE} = \mathbb{E}[Y(1)] - \mathbb{E}[Y(0)]$ (Manski 1990; 2003):

$$\Delta\_L = L\_1^{\mathrm{M}} - U\_0^{\mathrm{M}}, \qquad \Delta\_U = U\_1^{\mathrm{M}} - L\_0^{\mathrm{M}}, \qquad \Delta\_{\mathrm{id}} = (y\_{\max} - y\_{\min})\bigl[(1 - p\_{\mathrm{obs},1}) + (1 - p\_{\mathrm{obs},0})\bigr].$$

Notice $\Delta\_{\mathrm{id}} = 0$ iff $p\_{\mathrm{obs},1} = p\_{\mathrm{obs},0} = 1$, $\Delta\_{\mathrm{id}} = 2(y\_{\max} - y\_{\min})$ when both arms vanish, and ceiling sensitivity $\partial \Delta\_{\mathrm{id}} / \partial y\_{\max} = (1 - p\_{\mathrm{obs},1}) + (1 - p\_{\mathrm{obs},0})$. In an **observational** study without unconfoundedness and with complete reporting ($R \equiv 1$) and treated share $p = \mathbb{P}(D = 1) \in (0, 1)$, missing counterfactual shares $1 - p$ and $p$ lock the sharp no-assumption width at $\bigl((1 - p) + p\bigr)(y\_{\max} - y\_{\min}) = y\_{\max} - y\_{\min}$.

Under Lee's (2009) assumptions of unconfoundedness $D \perp (Y(1), Y(0), R(1), R(0))$, consistency, overlap, monotone retention $R(1) \ge R(0)$ almost surely, strictly positive retention $p\_{\mathrm{obs},1} \ge p\_{\mathrm{obs},0} > 0$, continuous treated outcomes with positive density at trimming quantiles $y\_q, y\_{1-q}$, and finite conditional means, the excess treated retention share is $q = 1 - p\_{\mathrm{obs},0}/p\_{\mathrm{obs},1} = (p\_{\mathrm{obs},1} - p\_{\mathrm{obs},0})/p\_{\mathrm{obs},1} \in [0, 1)$, yielding sharp bounds on $\mathbb{E}[Y(1) - Y(0) \mid R(1) = R(0) = 1]$:

$$L\_{\mathrm{Lee}} = \mathbb{E}[Y \mid D = 1, R = 1, Y \le y\_{1-q}] - \mathbb{E}[Y \mid D = 0, R = 1], \qquad U\_{\mathrm{Lee}} = \mathbb{E}[Y \mid D = 1, R = 1, Y \ge y\_q] - \mathbb{E}[Y \mid D = 0, R = 1].$$

For competing risks with continuous failure times (no simultaneous ties), Peterson's (1976) sharp bounds bracket cause-$j$ latent net survival $S\_j(t)$ using crude all-cause survival $S(t)$ and cumulative cause-$j$ incidence $P\_j^\ast(t)$ as $S(t) \le S\_j(t) \le 1 - P\_j^\ast(t)$. Separately, in a cohort of size $n \ge 1$ tracked to horizon $t$ with $d(t)$ failures and $c(t)$ units right-censored on or before $t$ ($d(t) + c(t) \le n$), non-parametric all-cause survival bounds satisfy $1 - \frac{d(t) + c(t)}{n} \le S(t) \le 1 - \frac{d(t)}{n}$.

### 3. Imbens-Manski Adaptive Coverage and Uniqueness of the Cutoff

Let $[\hat{\theta}\_L, \hat{\theta}\_U]$ estimate $[\theta\_L, \theta\_U]$ with width $\hat{\Delta}\_{\mathrm{id}} = \hat{\theta}\_U - \hat{\theta}\_L \ge 0$, endpoint standard deviations $\hat{\sigma}\_L, \hat{\sigma}\_U > 0$, $\hat{\sigma}\_{\max} = \max(\hat{\sigma}\_L, \hat{\sigma}\_U)$, variance-effective sample size $n\_{\mathrm{eff}}^{\mathrm{var}} > 0$, level $\alpha\_{\mathrm{test}} \in (0, 1/2)$, and scaled width $\kappa\_{\mathrm{IM}} := \sqrt{n\_{\mathrm{eff}}^{\mathrm{var}}}\mkern2mu\hat{\Delta}\_{\mathrm{id}} / \hat{\sigma}\_{\max} \ge 0$. The Imbens and Manski (2004) interval is:

$$\left[\hat{\theta}\_L - c\_{\alpha\_{\mathrm{test}}}\frac{\hat{\sigma}\_L}{\sqrt{n\_{\mathrm{eff}}^{\mathrm{var}}}},\quad \hat{\theta}\_U + c\_{\alpha\_{\mathrm{test}}}\frac{\hat{\sigma}\_U}{\sqrt{n\_{\mathrm{eff}}^{\mathrm{var}}}}\right],$$

where $c\_{\alpha\_{\mathrm{test}}}$ solves $g(c) := \Phi(c + \kappa\_{\mathrm{IM}}) - \Phi(-c) = 1 - \alpha\_{\mathrm{test}}$. Since $g'(c) = \phi(c + \kappa\_{\mathrm{IM}}) + \phi(-c) > 0$ everywhere on $\mathbb{R}$, $g$ is continuous and strictly increasing. At $c = z\_{1-\alpha\_{\mathrm{test}}}$, $g(z\_{1-\alpha\_{\mathrm{test}}}) = \Phi(z\_{1-\alpha\_{\mathrm{test}}} + \kappa\_{\mathrm{IM}}) - \alpha\_{\mathrm{test}} < 1 - \alpha\_{\mathrm{test}}$ for all finite $\kappa\_{\mathrm{IM}} \ge 0$; at $c = z\_{1-\alpha\_{\mathrm{test}}/2}$, $g(z\_{1-\alpha\_{\mathrm{test}}/2}) = \Phi(z\_{1-\alpha\_{\mathrm{test}}/2} + \kappa\_{\mathrm{IM}}) - \alpha\_{\mathrm{test}}/2 \ge 1 - \alpha\_{\mathrm{test}}$ (with equality iff $\kappa\_{\mathrm{IM}} = 0$). By the Intermediate Value Theorem, there is a unique root $c\_{\alpha\_{\mathrm{test}}} \in (z\_{1-\alpha\_{\mathrm{test}}}, z\_{1-\alpha\_{\mathrm{test}}/2}]$.

This adaptive cutoff provides asymptotic coverage $1 - \alpha\_{\mathrm{test}}$ for the **single true parameter** $\theta\_0 \in [\theta\_L, \theta\_U]$ under uniform asymptotic normality and width-estimator regularity (Imbens & Manski 2004; Stoye 2009; 2021). Covering the **entire identified set** $[\theta\_L, \theta\_U]$ simultaneously instead requires the fixed two-sided quantile $z\_{1-\alpha\_{\mathrm{test}}/2}$ at both ends. Under verified statistical adequacy (Spanos 2021) and complete frames, a directional harm claim $\mu > \mu\_0$ clears threshold $\delta\_{\min} > 0$ with Mayo (2018) severity when $L\_{\mathrm{IM}} > \mu\_0 + \delta\_{\min}$.

### 4. Confounding *E*-Value Derivation (Ding & VanderWeele 2016; VanderWeele & Ding 2017)

Let $\mathrm{RR} \ge 1$ be an observed risk ratio conditional on measured covariates $C$ (if $\mathrm{RR} < 1$, replace $\mathrm{RR}$ with $\mathrm{RR}^\ast = 1/\mathrm{RR}$). After collapsing possibly multivariate unmeasured confounder $U$ to worst-case extrema (Ding & VanderWeele 2016), define risk ratios $\mathrm{RR}\_{EU} \ge 1$ and $\mathrm{RR}\_{UY} \ge 1$. Then $\mathrm{RR}\_{\mathrm{true}} \ge \mathrm{RR} / B$, where the confounding bounding factor is:

$$B(\mathrm{RR}\_{EU}, \mathrm{RR}\_{UY}) := \frac{\mathrm{RR}\_{EU}\\,\mathrm{RR}\_{UY}}{\mathrm{RR}\_{EU} + \mathrm{RR}\_{UY} - 1}.$$

Four algebraic identities hold for this confounding bounding factor (VanderWeele & Ding 2017):

1. *Symmetry:* $B(\mathrm{RR}\_{EU}, \mathrm{RR}\_{UY}) = B(\mathrm{RR}\_{UY}, \mathrm{RR}\_{EU})$.
2. *Range:* $B - 1 = \frac{(\mathrm{RR}\_{EU} - 1)(\mathrm{RR}\_{UY} - 1)}{\mathrm{RR}\_{EU} + \mathrm{RR}\_{UY} - 1} \ge 0$ and $\mathrm{RR}\_{EU} - B = \frac{\mathrm{RR}\_{EU}(\mathrm{RR}\_{EU} - 1)}{\mathrm{RR}\_{EU} + \mathrm{RR}\_{UY} - 1} \ge 0$, hence $1 \le B \le \min(\mathrm{RR}\_{EU}, \mathrm{RR}\_{UY})$.
3. *Monotonicity:* $\frac{\partial B}{\partial \mathrm{RR}\_{EU}} = \frac{\mathrm{RR}\_{UY}(\mathrm{RR}\_{UY} - 1)}{(\mathrm{RR}\_{EU} + \mathrm{RR}\_{UY} - 1)^2} \ge 0$ (strictly positive when $\mathrm{RR}\_{UY} > 1$), and symmetrically for $\mathrm{RR}\_{UY}$.
4. *Asymmetric frontier:* Nullifying $\mathrm{RR}$ ($B = \mathrm{RR}$) given $\mathrm{RR}\_{EU} > \mathrm{RR}$ requires $\mathrm{RR}\_{UY} \ge \frac{\mathrm{RR}(\mathrm{RR}\_{EU} - 1)}{\mathrm{RR}\_{EU} - \mathrm{RR}}$.

Setting $\mathrm{RR}\_{EU} = \mathrm{RR}\_{UY} = E\_{\mathrm{conf}} \ge 1$ in $B = \mathrm{RR}$ yields the confounding *E*-value quadratic (VanderWeele & Ding 2017):

$$\frac{E\_{\mathrm{conf}}^2}{2 E\_{\mathrm{conf}} - 1} = \mathrm{RR} \iff E\_{\mathrm{conf}}^2 - 2\\,\mathrm{RR}\\,E\_{\mathrm{conf}} + \mathrm{RR} = 0 \qquad (\text{confounding } E\text{-value}).$$

The smaller root $\mathrm{RR} - \sqrt{\mathrm{RR}(\mathrm{RR} - 1)} \le 1$ is inadmissible for $\mathrm{RR} > 1$, leaving the unique confounding *E*-value (VanderWeele & Ding 2017):

$$E\_{\mathrm{conf}} = \mathrm{RR} + \sqrt{\mathrm{RR}(\mathrm{RR} - 1)} \qquad (\mathrm{RR} \ge 1,\\;\text{confounding } E\text{-value}).$$

This confounding *E*-value equals $1$ at $\mathrm{RR} = 1$, increases strictly for $\mathrm{RR} > 1$ because $\frac{dE\_{\mathrm{conf}}}{d\mathrm{RR}} = 1 + \frac{2\mathrm{RR} - 1}{2\sqrt{\mathrm{RR}(\mathrm{RR} - 1)}} > 0$ (VanderWeele & Ding 2017), and remains blind to measurement error, selection bias, and missing frame strata.

### 5. *e*-BH FDR Validity Under Arbitrary Dependence and Ioannidis's PPV Identity

Consider $K \ge 1$ hypotheses with true-null set $\mathcal{H}\_0 \subseteq \lbrace 1, \dots, K \rbrace$ ($K\_0 := \lvert \mathcal{H}\_0 \rvert \le K$) and non-negative sequential *e*-values $e\_1, \dots, e\_K \ge 0$ satisfying $\sum\_{k \in \mathcal{H}\_0} \mathbb{E}[e\_k] \le K$ (implied whenever $\mathbb{E}\_{H\_{0,k}}[e\_k] \le 1$ for every $k \in \mathcal{H}\_0$; Vovk & Wang 2021; Wang & Ramdas 2022). Order $e\_{(1)} \ge \dots \ge e\_{(K)} \ge 0$, fix $\alpha\_{\mathrm{FDR}} \in (0, 1)$, and set:

$$k^\ast := \max\left\lbrace k \in \lbrace 1, \dots, K \rbrace : \frac{k\\,e\_{(k)}}{K} \ge \frac{1}{\alpha\_{\mathrm{FDR}}} \right\rbrace$$

(with $k^\ast = 0$ if empty). Reject the set $\mathcal{S}$ of the top $k^\ast$ hypotheses ($\lvert \mathcal{S} \rvert = k^\ast$).

*Proof of arbitrary-dependence FDR control (Wang & Ramdas 2022):* For every realization and every $k \in \mathcal{H}\_0$:

- If $k \notin \mathcal{S}$, then $\frac{\mathbf{1}\lbrace k \in \mathcal{S} \rbrace}{\max(\lvert \mathcal{S} \rvert, 1)} = 0 \le \frac{\alpha\_{\mathrm{FDR}}}{K}\\,e\_k$ since $e\_k \ge 0$.
- If $k \in \mathcal{S}$, then $k^\ast = \lvert \mathcal{S} \rvert \ge 1$ and $e\_k \ge e\_{(k^\ast)} \ge \frac{K}{\alpha\_{\mathrm{FDR}}\\,k^\ast}$, rearranging directly to $\frac{1}{k^\ast} \le \frac{\alpha\_{\mathrm{FDR}}}{K}\\,e\_k$.

Summing over $k \in \mathcal{H}\_0$ and taking expectations without *any* independence or correlation assumption yields:

$$\mathrm{FDR} = \mathbb{E}\\!\left[\frac{\lvert \mathcal{S} \cap \mathcal{H}\_0 \rvert}{\max(\lvert \mathcal{S} \rvert, 1)}\right] \le \frac{\alpha\_{\mathrm{FDR}}}{K}\sum\_{k \in \mathcal{H}\_0}\mathbb{E}[e\_k] \le \frac{K\_0}{K}\\,\alpha\_{\mathrm{FDR}} \le \alpha\_{\mathrm{FDR}}.$$

Finally, note the Bayes-odds benchmark of Ioannidis (2005). For pre-study odds $R\_{\mathrm{odds}} > 0$, Type I error $\alpha\_{\mathrm{err}} \in (0, 1)$, and Type II error $\beta\_{\mathrm{err}} \in (0, 1)$:

$$\mathrm{PPV}\_{\mathrm{unbiased}} = \frac{(1 - \beta\_{\mathrm{err}})R\_{\mathrm{odds}}}{(1 - \beta\_{\mathrm{err}})R\_{\mathrm{odds}} + \alpha\_{\mathrm{err}}}.$$

Subtracting $1/2$ gives $\mathrm{PPV}\_{\mathrm{unbiased}} - \frac{1}{2} = \frac{(1 - \beta\_{\mathrm{err}})R\_{\mathrm{odds}} - \alpha\_{\mathrm{err}}}{2\bigl((1 - \beta\_{\mathrm{err}})R\_{\mathrm{odds}} + \alpha\_{\mathrm{err}}\bigr)}$, so more than half of unbiased nominal discoveries are true iff $(1 - \beta\_{\mathrm{err}})R\_{\mathrm{odds}} > \alpha\_{\mathrm{err}}$. With bias share $u \in [0, 1)$ converting otherwise negative probed findings into apparent positives (recovering $\mathrm{PPV}\_{\mathrm{unbiased}}$ at $u = 0$):

$$\mathrm{PPV}\_{\mathrm{biased}} = \frac{(1 - \beta\_{\mathrm{err}})R\_{\mathrm{odds}} + u\beta\_{\mathrm{err}}R\_{\mathrm{odds}}}{R\_{\mathrm{odds}} + \alpha\_{\mathrm{err}} - \beta\_{\mathrm{err}}R\_{\mathrm{odds}} + u - u\alpha\_{\mathrm{err}} + u\beta\_{\mathrm{err}}R\_{\mathrm{odds}}}.$$

*Declared limits:* This single-threshold odds expression treats diverse disciplines as one homogeneous pool and presupposes the bias share $u$ (Goodman & Greenland 2007); it warns against low-power, high-flexibility pipelines rather than replacing study-level audit.

## Bridge

Partial identification bounds, severe error-statistical tests, *e*-BH control under arbitrary dependence, and confounding *E*-value (VanderWeele & Ding 2017) sensitivity audits establish exactly how much uncertainty survives inside an observational archive before we call a pattern real. Yet confirming a pattern is non-spurious never reveals whether changing an institutional rule *causes* the world to move, or whether passive correlation is masquerading as a lever. [Causation, Intervention, and Counterfactuals](20-causation-intervention-and-counterfactuals.md) climbs from observational archives onto Pearl's three-rung ladder, anchoring causal surgery in John Snow's 1854 London cholera natural experiment (Snow 1855) and tracing how unequal base rates, proxy scorecards, and hidden missingness graphs bend every claim of "what works" and "who is responsible."
