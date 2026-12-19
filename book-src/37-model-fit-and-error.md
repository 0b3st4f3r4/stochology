# Model, Fit, and Error

<figure class="stoch-figure stoch-logo-figure">
  <svg xmlns="http://www.w3.org/2000/svg" width="800" height="132" viewBox="0 0 800 132" fill="none" role="img" aria-label="Stochology CH37 · DISCREPANCY — Model, Fit, and Error">
  <defs>
    <linearGradient id="ch37-ring" x1="2" y1="78" x2="386" y2="78" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="var(--logo-green, #10b981)"/>
      <stop offset="38%" stop-color="var(--logo-blue, #2563eb)"/>
      <stop offset="68%" stop-color="var(--logo-gold, #f59e0b)"/>
      <stop offset="100%" stop-color="var(--logo-crimson, #e11d48)"/>
    </linearGradient>
    <radialGradient id="ch37-glow" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#38bdf8" stop-opacity="0.24"/>
      <stop offset="48%" stop-color="#2563eb" stop-opacity="0.14"/>
      <stop offset="80%" stop-color="#e11d48" stop-opacity="0.08"/>
      <stop offset="100%" stop-color="#090e1a" stop-opacity="0"/>
    </radialGradient>
    <linearGradient id="ch37-triad-stroke" x1="18" y1="24" x2="110" y2="104" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="var(--logo-blue, #2563eb)" stop-opacity="0.85"/>
      <stop offset="50%" stop-color="var(--logo-gold, #f59e0b)" stop-opacity="0.90"/>
      <stop offset="100%" stop-color="var(--logo-crimson, #e11d48)" stop-opacity="0.85"/>
    </linearGradient>
    <linearGradient id="ch37-fill" x1="22" y1="30" x2="106" y2="98" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="var(--logo-green, #10b981)" stop-opacity="0.26"/>
      <stop offset="48%" stop-color="var(--logo-blue, #2563eb)" stop-opacity="0.28"/>
      <stop offset="100%" stop-color="var(--logo-crimson, #e11d48)" stop-opacity="0.26"/>
    </linearGradient>
    <linearGradient id="ch37-ink-curve" x1="20" y1="66" x2="108" y2="66" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="var(--logo-ink, #0f172a)"/>
      <stop offset="50%" stop-color="var(--logo-sub, #1d4ed8)"/>
      <stop offset="100%" stop-color="var(--logo-ink, #0f172a)"/>
    </linearGradient>
    <radialGradient id="ch37-pupil" cx="45%" cy="42%" r="58%">
      <stop offset="0%" stop-color="#020617"/>
      <stop offset="68%" stop-color="#0f172a"/>
      <stop offset="100%" stop-color="#475569"/>
    </radialGradient>
    <linearGradient id="ch37-gold-mira" x1="54" y1="48" x2="84" y2="82" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#ffffff"/>
      <stop offset="45%" stop-color="#cbd5e1"/>
      <stop offset="100%" stop-color="#94a3b8"/>
    </linearGradient>
    <radialGradient id="ch37-gold-core" cx="38%" cy="35%" r="65%">
      <stop offset="0%" stop-color="#ffffff"/>
      <stop offset="35%" stop-color="#e2e8f0"/>
      <stop offset="100%" stop-color="#94a3b8"/>
    </radialGradient>
    <radialGradient id="ch37-node-well" cx="38%" cy="35%" r="65%">
      <stop offset="0%" stop-color="var(--logo-well-hi, var(--elevated-bg, #ffffff))"/>
      <stop offset="100%" stop-color="var(--logo-node-bg, #e2e8f0)"/>
    </radialGradient>
    <linearGradient id="ch37-ring-epi" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#7dd3fc"/>
      <stop offset="50%" stop-color="#2563eb"/>
      <stop offset="100%" stop-color="#1e3a8a"/>
    </linearGradient>
    <radialGradient id="ch37-core-epi" cx="35%" cy="35%" r="65%">
      <stop offset="0%" stop-color="#bae6fd"/>
      <stop offset="45%" stop-color="#3b82f6"/>
      <stop offset="100%" stop-color="#1d4ed8"/>
    </radialGradient>
    <linearGradient id="ch37-ring-vital" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#6ee7b7"/>
      <stop offset="50%" stop-color="#10b981"/>
      <stop offset="100%" stop-color="#065f46"/>
    </linearGradient>
    <radialGradient id="ch37-core-vital" cx="35%" cy="35%" r="65%">
      <stop offset="0%" stop-color="#a7f3d0"/>
      <stop offset="45%" stop-color="#10b981"/>
      <stop offset="100%" stop-color="#047857"/>
    </radialGradient>
    <linearGradient id="ch37-ring-gov" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#fda4af"/>
      <stop offset="50%" stop-color="#e11d48"/>
      <stop offset="100%" stop-color="#881337"/>
    </linearGradient>
    <radialGradient id="ch37-core-gov" cx="35%" cy="35%" r="65%">
      <stop offset="0%" stop-color="#fecdd3"/>
      <stop offset="45%" stop-color="#f43f5e"/>
      <stop offset="100%" stop-color="#be123c"/>
    </radialGradient>
  </defs>
  <g>
    <circle cx="64" cy="66" r="48" fill="url(#ch37-glow)"/>
    <polygon points="68,58 106,28 106,88" fill="url(#ch37-fill)"/>
    <path d="M 22 34 C 36 82, 54 82, 68 58 C 80 42, 94 34, 106 28" stroke="var(--logo-blue, #2563eb)" stroke-width="2.8" stroke-linecap="round"/>
    <path d="M 68 58 C 82 68, 94 80, 106 88" stroke="var(--logo-crimson, #e11d48)" stroke-width="2.4" stroke-dasharray="3.5 2.5" stroke-linecap="round"/>
    <circle cx="22" cy="34" r="6.6" fill="url(#ch37-node-well)" stroke="url(#ch37-ring-epi)" stroke-width="2.4"/>
    <circle cx="22" cy="34" r="2.8" fill="url(#ch37-core-epi)"/>
    <circle cx="48" cy="74" r="6.6" fill="url(#ch37-node-well)" stroke="url(#ch37-ring-vital)" stroke-width="2.4"/>
    <circle cx="48" cy="74" r="2.8" fill="url(#ch37-core-vital)"/>
    <g>
      <circle cx="68.00" cy="58.00" r="6.90" fill="url(#ch37-gold-core)"/>
      <circle cx="68.00" cy="58.00" r="3.84" fill="url(#ch37-gold-mira)" stroke="#334155" stroke-width="0.96"/>
      <circle cx="68.00" cy="58.00" r="2.10" fill="url(#ch37-pupil)"/>
      <circle cx="66.80" cy="56.80" r="0.96" fill="#ffffff"/>
      <circle cx="69.14" cy="59.14" r="0.42" fill="#ffffff" fill-opacity="0.72"/>
    </g>
  </g>
  <g transform="translate(148, 0)">
    <text x="2" y="27" fill="var(--logo-sub, #1d4ed8)" font-family="ui-monospace, 'Cascadia Code', monospace" font-size="10.5" font-weight="700" letter-spacing="1.2">PART III · FOUNDATIONS OF JUDGMENT</text>
    <text x="498" y="27" text-anchor="end" fill="var(--logo-meta, #475569)" font-family="ui-monospace, 'Cascadia Code', monospace" font-size="10.5" font-weight="700" letter-spacing="1.0">CH37 · DISCREPANCY</text>
    <text x="0" y="59" fill="var(--logo-ink, #0f172a)" font-family="system-ui, -apple-system, 'Segoe UI', Roboto, sans-serif" font-size="18.5" font-weight="800" letter-spacing="0.95">MODEL, FIT, AND ERROR</text>
    <line x1="2" y1="78" x2="384" y2="78" stroke="url(#ch37-ring)" stroke-width="1.6" stroke-opacity="0.82"/>
    <circle cx="400" cy="78" r="2.0" fill="var(--logo-ticks, #64748b)" fill-opacity="0.42"/>
    <circle cx="415" cy="78" r="6.2" stroke="var(--logo-gold, #f59e0b)" stroke-width="1.5" stroke-dasharray="2.2 1.6"/>
    <circle cx="415" cy="78" r="4.0" fill="var(--logo-node-bg, #e2e8f0)" stroke="var(--logo-blue, #2563eb)" stroke-width="2.2"/>
    <circle cx="415" cy="78" r="1.8" fill="var(--logo-gold, #f59e0b)"/>
    <circle cx="430" cy="78" r="2.0" fill="var(--logo-ticks, #64748b)" fill-opacity="0.42"/>
    <circle cx="445" cy="78" r="3.8" fill="var(--logo-node-bg, #e2e8f0)" stroke="var(--logo-green, #10b981)" stroke-width="2.0"/>
    <circle cx="445" cy="78" r="1.6" fill="var(--logo-green, #10b981)"/>
    <circle cx="460" cy="78" r="2.0" fill="var(--logo-ticks, #64748b)" fill-opacity="0.42"/>
    <circle cx="475" cy="78" r="3.8" fill="var(--logo-node-bg, #e2e8f0)" stroke="var(--logo-crimson, #e11d48)" stroke-width="2.0"/>
    <circle cx="475" cy="78" r="1.6" fill="var(--logo-crimson, #e11d48)"/>
    <circle cx="490" cy="78" r="2.0" fill="var(--logo-ticks, #64748b)" fill-opacity="0.42"/>
    <text x="2" y="104" fill="var(--logo-meta, #475569)" font-family="ui-monospace, 'Cascadia Code', monospace" font-size="10.8" font-weight="600" letter-spacing="0.65">OVERFITTING PENALTY · KENNEDY–O'HAGAN STRUCTURAL DEFICIT · REGIME SHIFT</text>
  </g>
  </svg>
</figure>

## By the end of this chapter you can

1. Separate structural blind spots inside a model family from finite-sample fitting wobble and physical simulator mismatch, explaining why more rows alone cannot mend an incomplete model shape (`P1`).
2. Audit training pipelines against all four leakage pathways using two-clock release checks and unit-plus-time blocking, and evaluate probability calibration versus sharpness and resolution out of fold without arbitrary buckets (`P2`).
3. Enforce unfamiliar-input quarantine, distribution-shift alarms, and reactivity stability checks whenever deployed scores steer human behavior rather than observing a fixed world (`P3`).

*Reading paths:* Read Sections 1 to 5 straight through to [Worked chapter synthesis](#worked-chapter-synthesis) and the [Bridge](#bridge). That entire first pass stays in ordinary language with zero algebraic equations or symbol tables. Turn to [Technical boundary reference](#technical-boundary-reference) (`A`–`E`) afterward whenever you want the symbol concordance, exact squared-error and degrees-of-freedom identities, leakage rules, performative contraction equations, Bregman and CORP-PAV derivations, CRPS tail boundaries, or training-audit conditions, and then jump back to the [Bridge](#bridge).

## 1. Two errors: approximation and estimation

A coastal reinsurance underwriter faces landfall with a reserve commitment due and a regression model fitted on years of satellite storm tracks. Forcing that model to draw only straight lines relating pressure drop to storm surge ignores how real surge curves sharply once wind speed climbs over a warm ocean eddy. That built-in gap between the best possible straight line and the curved ocean physics is **approximation error** (structural bias): collecting decades of additional calm-season tracks will never bend a straight line into a curve. Meanwhile, because she has only a finite number of stormy seasons in the archive, random season-to-season noise pulls her fitted straight line slightly away from that best theoretical straight line; that sample-driven wobble is **estimation error**. And if her computer hits a runtime cap or stops optimizing early before reaching the lowest in-sample line error, the leftover distance to that in-sample best fit adds a third **optimization error** component (**Bottou & Bousquet 2008**).

All predictive modeling starts with this compromise: restricting predictions to a manageable family of shapes guarantees something is left out, echoing **George Box's (1976; 1979)** warning that every model simplifies reality alongside **Leo Breiman's (2001)** contrast between parametric data models and algorithmic predictors. Even above unavoidable background noise in the world, total prediction error splits cleanly into those parts for a fixed target law and chosen model family (**Bottou & Bousquet 2008**):

1. **Approximation error (structural bias):** the mismatch between real-world behavior and the very best curve possible inside your chosen model family. Adding more training rows never shrinks structural bias; only changing the family or adding missing physics moves it.
2. **Estimation error (fitting wobble):** the extra gap between the specific curve fitted on one finite sample and that best theoretical curve inside the family. When the relationship and model family stay fixed, consistent fitting shrinks estimation error as genuinely fresh non-redundant rows accumulate, yet climbs rapidly whenever independent model flexibility grows faster than spare sample information.
3. **Optimization error (incomplete search):** when finite compute or early stopping halts training before reaching the exact in-sample optimum, training-fold error remains at or above that fold's best fit (within numerical solver tolerance), whereas the resulting signed difference in fresh-sample error can turn negative whenever stopping early curbs overfitting.

Pushing model flexibility close to storm count behaves very differently on archived storms versus on fresh storms. Duplicating an exact weather column leaves what a fixed-sample straight line fits and its prediction variance unchanged on those same training points, whereas two columns coinciding only on archived storms can still alter out-of-sample coefficient allocation under minimum-size selection. Adding genuinely distinct predictors lets a curve chase random weather bumps inside old storms while missing new storms, and once adjustable weights outnumber historical storms, many distinct curves match the old archive equally well and leave fresh predictions sensitive to whichever curve the solver picks (Reference A prints the exact fixed, identifiable random-design, underdetermined, and misspecified linear variance formulas). Across competing model specifications, **Steegen, Tuerlinckx, Gelman, and Vanpaemel (2016)** show through **multiverse analysis** how analytical choices across model families create spread hidden inside any single fitted error bar. That choice of model family fixes the framing guard (`T1`), where institutional preferences shape what counts as a valid curve before a single row is fitted: forcing straight lines onto warm-eddy surge physics locks in structural omission that no downstream sample size can argue away.

## 2. Four leakage pathways

Information leaks backward from an analysis's future into its training past through four distinct paths, inflating validation scores artificially and making offline accuracy fragile once the hidden shortcut vanishes in deployment:

1. **Target leakage through a feature:** an input records facts created downstream of the outcome, such as feeding post-shock ward assignment into a model meant to warn before shock begins. *Remedy:* trace variable creation timelines explicitly and strip every downstream column or derived proxy created after outcome onset.
2. **Temporal leakage:** measurements or data revisions recorded or released *after* the moment of decision enter training rows, giving the retrospective fit knowledge frontline operators never held when choosing. *Remedy:* enforce explicit two-clock timing rules corroborated by contemporaneous desk release logs and sequence identifiers on tied timestamps so every entry is verified as physically valid and desk-accessible before decision time, pulling historical revisions strictly as published on that date.
3. **Group and cluster leakage:** repeated episodes from one patient, ship, storm, or neighborhood get scattered randomly across training and test splits, allowing models to memorize local unit signatures instead of generalizable patterns. *Remedy:* enforce joint blocking by unit/storm identity and forward chronological order so one storm or patient never spans training and test folds.
4. **Preprocessing leakage:** scaling, quantile normalization, missing-value imputation, or variable screening runs once across the full table before splitting, smuggling test-split structure back into training. *Remedy:* fit every scaler, imputer, quantile transformer, and feature selector exclusively inside each training fold before transforming held-out validation rows.

A sharp drop in accuracy from offline testing to live operation (or a rise in live error) warrants investigation, though live changes do not diagnose leakage on their own: an uncorrupted model can stumble when real weather shifts, while a leaky backup column might linger in live logs without showing immediate loss. No loss metric spots leakage automatically; only combining release-clock checks corroborated by desk delivery logs and sequence records, causal feature lineage, joint cluster-plus-time splits, and in-fold preprocessing verifies what the fitting pipeline legitimately knew. As a simple preprocessing check, filling missing wind readings using an archive-wide average computed before splitting lets late-season storms change training rows even when release timestamps and storm-ID blocking both pass.

**Croushore and Stark (2001)** built a real-time macroeconomic dataset of successive releases to study data revisions across time; earlier, in Federal Reserve Bank of Philadelphia Working Paper No. 99-4 (**Croushore & Stark 1999**), pairwise comparisons across three selected historical snapshots showed annualized quarterly real consumption growth shifting by nearly five percentage points for the same historical quarter alongside benchmark methodology changes and data updates. Feeding revised historical definitions backward into training creates quiet temporal leakage. Likewise, timed storm-track observations cluster heavily inside named cyclones: shuffling rows randomly across splits leaks the cyclone's own pressure path unless validation blocks jointly by whole storm identity and chronology. Each of the four leakage pathways breaks the archive guard (`T3`) between living events and the documentary record: when revised definitions, post-outcome columns, cross-fold preprocessing, or echoed cyclone tracks cross that seam undetected, apparent sample volume masks corrupted evidential weight.

## 3. Goodhart's law and performative prediction

Once a deployed score steers warnings, prices, or staffing, the model stops reading a passive landscape. On a hospital ward deploying an early deterioration score, aggressive nurse intervention whenever the alert crosses a cutoff prevents patients from crashing under that score, altering the observed relationship between admission vitals and later ICU transfer. Publishing the deployed rule reshapes the very outcomes you forecast, which **Perdomo, Zrnic, Mendler-Dünner, and Hardt (2020)** formalize as **performative prediction**. This transition activates the performative guard (`T6`), where a published policy rule ceases to read a passive world and begins rewriting the social field it tries to score. Behavior can pull reality closer to model assumptions (self-fulfilling **Barnesian performativity**) or tear patterns apart as actors react (**counter-performativity**; **MacKenzie 2006**) across the four distinct failure modes of **Goodhart's Law** cataloged by **Manheim and Garrabrant (2018)**: regressional selection noise (picking top-scoring cases captures lucky measurement noise alongside skill, audited on clean holdouts), extreme-tail extrapolation (pushing a proxy past historical operating bounds snaps smooth links, audited via input-range screens), causal proxy breaking (forcing a score directly severs the mechanism tying proxy to outcome, audited via intervention checks), and adversarial gaming (actors manipulate measured inputs for reward without raising real performance, audited via incentive checks).

This marks a crisp boundary between statistical resampling and institutional governance. Purely exogenous shifts from outside the decision rule benefit from stricter chronological validation splits, whereas endogenous feedback loops require tracking **contraction conditions** during off-shift audits. Update two slightly different alert thresholds once in response to patient reactions: if each retraining round shrinks the distance between competing rules by a steady factor, updates settle toward one fixed rule; if differences grow or hold steady, the rules need not settle to the same threshold: updates may drift away steadily, bounce back and forth, or stay stuck at different starting thresholds. Even when actor reactivity stays mild enough to settle at a unique **performatively stable** rule, mathematical stability only means the retraining loop stops shifting on its chosen objective; it still generally differs from the best performative risk rule, does not imply social benefit, and grants no consent from communities absorbing shifted strain. That gap opens directly onto the accountability closure guard (`T7`): a retraining rule that settles peacefully on paper still owes an explicit answer to whoever bears the redirected ward workload or uninsured coastal loss.

## 4. Kennedy-O'Hagan model discrepancy and isotonic calibration

Even leak-free splits leave physical and social approximations incomplete. **Kennedy and O'Hagan (2001)** write actual physical behavior as simulator prediction plus **structural discrepancy** plus observation noise. Discrepancy is systematic missing physics or institutional mechanism, not harmless random noise. Returning to the cyclone desk, suppose an engineer leaves warm ocean-eddy physics out of a pressure-drop simulator and instead tunes wind-drag constants upward until calm historical seasons look accurate: parameter tuning hides the missing physics on past data, destroys the physical meaning of the drag knob, and causes sudden misses whenever an eddy intensifies a real storm. On internal calibration records alone, parameter values and structural discrepancy trade off unidentifiably unless outside experimental probes or justified structure constrain discrepancy directly.

Proper scoring theory connects convex statistical geometry (**Čencov 1972/1982**; **Bregman 1967**) with calibrated probability verification (**Gneiting & Raftery 2007**): expected **strictly proper scoring rules** minimize expected penalty uniquely when forecasters report genuine predictive distributions over the full outcome range. For numerical surge levels, check at every possible surge cutoff what probability the forecast gives of staying below that level versus whether actual storm surge stayed below it, and sum those squared gaps across all thresholds to measure continuous predictive error (**Continuous Ranked Probability Score**, or **CRPS**; **Hersbach 2000**; **Gneiting & Raftery 2007**). Crucially for storms, infinite outcome variance alone still permits finite, strictly proper full-law CRPS scores (finite average surge size is the domain limit, not finite variance), whereas capping CRPS inside a fixed height window scores the trimmed target properly while losing strict distinction across surge laws differing outside that window (Reference D gives exact Bregman geometry and elementary Pareto tail limits). Treating a clipped summary score or a re-tuned drag parameter as the whole phenomenon violates the formalization guard (`T4`): tidy formal outputs erase both unmodeled discrepancy and tail behavior outside the chosen scoring window.

How can an analyst tell whether a probability model is calibrated and informative without picking arbitrary histogram bins? Start directly from predicted chance paired with binary outcomes: sort forecasts from lowest to highest, pool identical predictions first to compute their shared observed rate, and whenever a higher forecast block shows a lower observed rate than its lower neighbor, merge those backward neighbors (**Pool Adjacent Violators**, or **PAV**) until observed rates never step downward. Extending **Murphy's (1973)** probability partition, **Dimitriadis, Gneiting, and Jordan (2021)** decompose squared probability error (**Brier score**) via this **CORP** (**consistent, optimally binned, and reproducible**) alignment into three clean pieces (keeping **sharpness**, how tightly concentrated each predictive distribution sits near certainty versus spread over mid-range doubt, strictly distinct from genuine resolution):

1. **Miscalibration (reliability):** how much squared probability error is eliminated when raw forecasts are aligned to those monotonically ordered observed frequencies via PAV.
2. **Resolution (discrimination):** how strongly those recalibrated frequencies separate high-risk groups from low-risk groups away from the flat overall base rate (an identical near-certain prediction for every storm is sharp with zero resolution, while arbitrary forecasts independent of outcomes carry zero population resolution despite chance sample scatter).
3. **Uncertainty:** the irreducible spread of binary outcomes around the overall base rate.

Same-sample PAV describes only the evaluated sample: fitting PAV directly on scored outcomes exaggerates apparent skill and is never evidence of fresh-case accuracy. Reliable audits follow strict nested fold ownership: run inner splits inside outer training so that every calibration case and its future storm group stay excluded from preprocessing, hyperparameter tuning, and model fitting when producing its **inner held-out calibration forecast**; fit PAV strictly on those inner held-out predictions paired with their own realized outcomes, clamp outer forecasts below the minimum or above the maximum fitted PAV point to the nearest fitted PAV endpoint (using monotone piecewise-linear interpolation between interior blocks), freeze the refitted pipeline, clamped PAV curve, and training baseline (such as training base-rate prevalence or a frozen incumbent forecast), and score identical untouched outer cases and weights once under joint time and group isolation without promising that held-out differences narrow automatically with extra rows.

## 5. The tabular zoo, read through approximation and estimation error

Nonlinear machine-learning families sit along the exact same approximation–estimation frontier even though clean linear orthogonality breaks outside subspaces:

1. **Trees, bagging, and gradient boosting:** Deep single trees memorize intricate splits with high sample wobble. Averaging identical clones of one deterministic tree changes nothing, whereas random forests and Extra Trees (**Geurts, Ernst & Wehenkel 2006**) introduce deliberate randomness across subsamples and candidate splits so equal-variance trees with lower mutual correlation cut prediction wobble. Gradient boosting sequentially stacks shallow corrections onto remaining residuals to trim structural bias inside what recorded features can express (**XGBoost**, **Chen & Guestrin 2016**; histogram binning and asymmetric sampling in **LightGBM**, **Ke et al. 2017**; ordered target encoding to curb prediction shift in **CatBoost**, **Prokhorenkova et al. 2018**), yet still fails when crucial physical causes sit unmeasured.
2. **Kernel and margin classifiers:** Support-vector machines (**Cortes & Vapnik 1995**) balance wide boundary margins against misclassification slack penalties on smooth feature mappings; tuning regularization too tight overfits noise while over-smoothing underfits curved thresholds.
3. **Dimension reduction and manifold maps:** Choosing only the widest spread directions can silently discard a small predictor carrying the real storm signal, while keeping nearby records clustered together on a flat map does not preserve long-range distances. Principal components (**Hotelling 1933**) align with maximum raw variance and drop narrow orthogonal axes even when quiet directions drive outcomes; neighbor-graph layouts (**UMAP**, **McInnes, Healy & Melville 2018**) serve as local exploratory heuristics without preserving global metric geometry.
4. **Hyperparameter search optimism:** Tuning model knobs repeatedly over distinct candidate settings against one validation fold can capture lucky noise (**regressional Goodhart** bias; **Manheim & Garrabrant 2018**; identical duplicates add no selection bias), eroding the severe-testing guard (`T2`) by turning held-out validation into accommodating selection and requiring inner tuning splits separated from an untouched outer evaluation fold.

Algorithmic predictors thrive on clean stationary tasks (**Breiman 2001**) yet fail sharply under non-random missingness, retrospective vintage leaks (**Croushore & Stark 1999; 2001**), performative feedback, or shifting environments (**Canguilhem 1943/1966**'s *infidélité du milieu*). Because deployed forecasts run inside irreversible time along the trajectory guard (`T5`), historical calm-season averages cannot rewind a mistimed reserve shortfall once landfall arrives; heavy verification therefore runs offline off-shift, while live operations enforce automatic support quarantine: flagging incoming cases outside observed training combinations, halting automated outputs, and routing exceptions to a named duty reviewer.

### What a larger archive would buy

More leak-free training rows shrink finite-sample estimation wobble under consistent fitting and adequate effective sample size for a fixed target law and model class, yet leave structural bias, missing predictors, shifting ground mechanisms, and frozen miscalibrated rules intact. Always evaluate frozen predictors once on untouched outer splits against baseline uncertainty rather than trusting unpartitioned raw aggregates.

### When more data is enough

> **Where the model breaks in practice (Domain boundary):** Passing seven conservative static-use checks flags common data-scaling failure modes, though clearing them neither guarantees model consistency without matched capacity nor establishes external transport to live deployment or adequate effective sample size, nor makes every condition strictly necessary across unrelated tasks: a declared estimand (such as conditional expected storm surge given pre-landfall features at decision time) and simulator physics hold across training and declared supported evaluation regions without missing discrepancy, live inputs stay inside declared training support (with out-of-support exceptions quarantined to a named human review desk), outcome noise has finite variance (specializing to Pareto tail limits only under power-law noise), key causal mechanisms are captured for the estimand, all four leakage pathways are closed, missingness stays conditionally ignorable with non-zero reporting positivity across supported covariates, and publishing predictions does not alter outcomes. Under leakage, bigger models memorize future shortcuts faster; under omitted causes, larger samples merely sharpen a biased curve.

### Worked chapter synthesis

*Walk one predictive cyclone-reserve model through Sections 1 to 5 to decide whether to pause or release automated surge weights before landfall:*

1. **Separate structural reach from sample wobble (Section 1):** Check whether missing sea-surface eddy physics degrades the best achievable risk inside the declared model class or widens parameter-specific simulator discrepancy (distinct concepts even when eddy physics drives both; **Bottou & Bousquet 2008**); compare rival model families across splits rather than trusting a single straight-line fit (**Box 1979; Breiman 2001; Steegen et al. 2016**).
2. **Trace feature lineage, release clocks, and clean all four leakage paths (Sections 2, 4):** Strip post-outcome columns, corroborate decision-time desk accessibility via release clocks and delivery logs (**Croushore & Stark 1999; 2001**), block splits jointly by whole storm ID and chronological order, run all scaling, imputation, tuning, and fitting strictly inside nested training folds, verify whether parameter tuning hides structural discrepancy (**Kennedy & O'Hagan 2001**), and evaluate **CORP** partitions plus frozen out-of-fold Brier contrasts and **CRPS** finite-first-moment domain limits (**Dimitriadis, Gneiting & Jordan 2021; Hersbach 2000; Gneiting & Raftery 2007**).
3. **Quarantine support gaps and issue a release verdict (Sections 3, 5):** Guard tuning against single-fold Goodhart optimism via nested outer holdouts (**Manheim & Garrabrant 2018**), check performative contraction stability before automated weight updates (**Perdomo et al. 2020; MacKenzie 2006**), and test non-stationary drift (**Canguilhem 1943/1966**). Because warm-eddy physics remain unmodeled and incoming cyclone pressure trajectories leave historical calm-season support, the verdict here is to **pause automated reserve scaling, keep human emergency reserve floors active under the duty underwriting desk, and block live release** until missing eddy physics enter the model and out-of-fold plus support screens pass.

> **Practice audit (no answer key):** Take either a workplace clinic triage alert or this self-contained bus-dispatch case: a transit schedule model pulls final depot arrival delay recorded after the route ends, misses winter ice feedback when dispatchers reroute buses, and shuffles Tuesday trips into both training and test splits. On the world plane (`P1`), separate built-in model blindness (such as missing ocean-eddy or road-ice physics) from simulator tuning masks (`Box` and `Kennedy-O'Hagan`). On the archive plane (`P2`), catch the post-dispatch outcome field, corroborate decision-time desk release logs, block jointly by route/storm ID and date, fit imputers and tune strictly inside nested training folds, train the recalibration curve solely on inner held-out predictions with an explicit endpoint-clamping rule, and evaluate frozen recalibration maps once against a frozen training baseline on untouched held-out cases. On the institutional plane (`P3`), match each risk to its distinct check instead of calling everything gaming: noisy candidate selection on single splits, out-of-range extrapolation, severed intervention proxies, and strategic input manipulation.

### Technical boundary reference

#### Symbol concordance (Sections 1–5)

| Symbol | Role | Distinct From |
| :--- | :--- | :--- |
| $\mathcal{F},f^\star,f\_{\mathcal{F}}^\star$ | Hypothesis class, Bayes target, class optimum (Ref A) | Finite fits $\hat{f}\_n,\tilde{f}\_n$ |
| $B\_{\mathcal{F}}^2,\mathcal{E}\_{\mathrm{est}},\mathcal{E}\_{\mathrm{opt}}$ | Approximation bias, estimation and optimization error (Ref A) | Discrepancy $\delta(x)$ (Ref D) |
| $r,d,n$ | Design rank, covariate dimension, sample rows (Ref A) | $\mathcal{P}\_1,\mathrm{UNC}\_0$ |
| $\theta,\theta\_{\mathrm{PS}},\theta\_{\mathrm{PO}},\kappa\_{\mathrm{RRM}}$ | Parameter, stable/optimal points, RRM modulus (Ref C) | Shift slope $\varepsilon$, penalty $\lambda$ |
| $\delta(x),\epsilon$ | Kennedy–O'Hagan discrepancy vs. noise (Ref D) | Slope $\varepsilon$, sensitivity $\varepsilon\_W$ |
| $\mathrm{REL}\_{\mathrm{CORP}},\mathrm{RES}\_{\mathrm{CORP}},\mathrm{UNC}\_0$ | PAV miscalibration, resolution, base uncertainty (Ref D) | $\hat{b}\_{\mathrm{PAV}}^{\mathrm{CV}}$, OOF contrast |
| $D\_\phi(x\parallel y),\mathrm{CRPS}(F,y)$ | Bregman divergence, ranked probability score (Ref D) | Binary Brier score $\mathrm{BS}(p)$ |

#### A. Tripartite risk and linear degrees of freedom (Section 1)

- **Tripartite excess risk (Bottou & Bousquet 2008):** For nonempty $\mathcal{F}\subset L^2(P\_X)$, independent test draw $(X,Y)$ with $\mathbb{E}[Y^2]<\infty$, $Y=f^\star(X)+\varepsilon$, $\mathbb{E}[\varepsilon\mid X]=0$, $\mathrm{Var}(\varepsilon)=\sigma\_\varepsilon^2<\infty$, and excess risk $R(f):=\mathbb{E}[(f^\star(X)-f(X))^2\mid D\_n]=\mathbb{E}[(Y-f(X))^2\mid D\_n]-\sigma\_\varepsilon^2<\infty$, fix a measurable $\delta\_{\mathrm{tol}}$-approximate ERM $\hat{f}\_n\in\mathcal{F}$ ($\hat{R}\_n(\hat{f}\_n)\le\inf\_{f\in\mathcal{F}}\hat{R}\_n(f)+\delta\_{\mathrm{tol}}$, $\delta\_{\mathrm{tol}}\ge 0$, zero at exact ERM) and finite-budget fit $\tilde{f}\_n\in\mathcal{F}$. Conditional on $D\_n$:
  $$R(\hat{f}\_n) = \underbrace{\inf\_{f \in \mathcal{F}} R(f)}\_{B\_{\mathcal{F}}^2 \ge 0} + \underbrace{\bigl(R(\hat{f}\_n) - \inf\_{f \in \mathcal{F}} R(f)\bigr)}\_{\mathcal{E}\_{\mathrm{est}}(\mathcal{F}) \ge 0}, \qquad R(\tilde{f}\_n) = B\_{\mathcal{F}}^2 + \mathcal{E}\_{\mathrm{est}}(\mathcal{F}) + \underbrace{\bigl(R(\tilde{f}\_n) - R(\hat{f}\_n)\bigr)}\_{\mathcal{E}\_{\mathrm{opt}}(\mathcal{F})}.$$
  When $f\_{\mathcal{F}}^\star\in\arg\min\_{f\in\mathcal{F}}R(f)$ is attained (guaranteed on closed convex classes), $\mathcal{E}\_{\mathrm{est}}(\mathcal{F})=V\_n(\mathcal{F})+2\mkern2mu\mathbb{E}[(f^\star-f\_{\mathcal{F}}^\star)(f\_{\mathcal{F}}^\star-\hat{f}\_n)\mid D\_n]$ with $V\_n(\mathcal{F}):=\mathbb{E}[(f\_{\mathcal{F}}^\star-\hat{f}\_n)^2\mid D\_n]$; by first-order optimality, the cross-term vanishes on closed linear subspaces ($f^\star-f\_{\mathcal{F}}^\star\perp\mathcal{F}$), stays $\ge 0$ on closed convex classes, and can turn negative across non-convex families. Under $\mathbb{E}\_{D\_n}[R(\hat{f}\_n)]<\infty$ and $\bar{f}\_n=\mathbb{E}\_{D\_n}[\hat{f}\_n]$, expected MSE decomposes into squared bias, variance, and noise: $\mathbb{E}\_X[(f^\star-\bar{f}\_n)^2]+\mathbb{E}\_{D\_n,X}[(\bar{f}\_n-\hat{f}\_n)^2]+\sigma\_\varepsilon^2$. Empirical gap $\hat{R}\_n(\tilde{f}\_n)-\hat{R}\_n(\hat{f}\_n)\ge -\delta\_{\mathrm{tol}}$ (strictly $\ge 0$ when $\delta\_{\mathrm{tol}}=0$) differs from signed population $\mathcal{E}\_{\mathrm{opt}}(\mathcal{F})$, which turns negative when early stopping regularizes while $R(\tilde{f}\_n)\ge B\_{\mathcal{F}}^2$. Across competing classes $\{\mathcal{F}\_1,\dots,\mathcal{F}\_K\}$, multiverse analysis (**Steegen et al. 2016**) exposes cross-specification spread unseen inside a single-class error bar.
- **OLS degrees of freedom:** Under fixed $X\in\mathbb{R}^{n\times d}$ (rank $r\le d$, projection $P\_X$, independent noise covariance $\Omega$) and $B\_{\mathcal{F}}^2=0$, fresh-$Y$ excess risk is $\operatorname{tr}(P\_X\Omega)/n$ (homoscedastic: $\sigma\_\varepsilon^2 r/n$, MSE $\sigma\_\varepsilon^2(1+r/n)$, reaching $2\sigma\_\varepsilon^2$ at $r=n$). Under well-specified zero-intercept i.i.d. Gaussian design ($X\_i\sim\mathcal{N}(0,\Sigma)$, $\Sigma\succ 0$, $d\ge 1$), $\sigma\_\varepsilon^2>0$ yields inverse-Wishart excess risk $\sigma\_\varepsilon^2 d/(n-d-1)$ and MSE $\sigma\_\varepsilon^2(n-1)/(n-d-1)$ for $n>d+1$, $+\infty$ at $n\in\lbrace d,d+1\rbrace$, and exact recovery for $n\ge d$ when $\sigma\_\varepsilon^2=0$. For $n<d$, the isotropic minimum-$\ell\_2$ interpolator ($X\_i\sim\mathcal{N}(0,I\_d)$, $d>n+1$, signal $\beta^\star$) gives excess $\sigma\_\varepsilon^2 n/(d-n-1)+(1-n/d)\|\beta^\star\|\_2^2$. Under misspecified fixed-$d$ OLS ($B\_{\mathcal{F}}^2>0$, $A=\mathbb{E}[XX^\top]\succ 0$, $u=Y-X^\top\beta^\star$, $S=\mathbb{E}[u^2XX^\top]$), linearization scales in distribution with $\operatorname{tr}(A^{-1}S)/n$; upgrading to $O(\operatorname{tr}(A^{-1}S)/n)$ expected excess additionally requires uniform integrability of $n(\hat{\beta}\_n-\beta^\star)^\top A(\hat{\beta}\_n-\beta^\star)$, floored at $B\_{\mathcal{F}}^2+\sigma\_\varepsilon^2$.

#### B. Bitemporal leakage gates (Section 2)

- **Timing & historical revisions (Croushore & Stark 1999; 2001):** Separate validity time $t\_{\mathrm{valid}}$, write time $t\_{\mathrm{tx}}$, and desk release time $t\_{\mathrm{release}}$. Require $\max(t\_{\mathrm{valid}},t\_{\mathrm{release}})\le t\_{\mathrm{dec}}$, an observable total ordering on tied clocks via delivery logs and sequence IDs (else strict $<t\_{\mathrm{dec}}$), and the active as-of vintage visible at $t\_{\mathrm{dec}}$, alongside stripping causal descendants, joint cluster-plus-time splits, in-fold preprocessing, and an untouched holdout. Distinct from **Croushore & Stark (2001)**'s real-time dataset, Working Paper No. 99-4 (**Croushore & Stark 1999**, Section IV, Fig. IV.2) compares `February 1986`, `November 1993`, and `February 1998` snapshots (`1947 Q2`–`1985 Q4`): annualized quarterly real consumption growth shifts nearly `5` percentage points (over `2` not uncommon) alongside benchmark updates and data revisions.

#### C. Performative contraction and equilibria (Section 3)

- **Stability vs. optimality (Perdomo et al. 2020; MacKenzie 2006; Manheim & Garrabrant 2018):** On $\theta\in\mathbb{R}$ under the $\ell\_1$-product norm $\|(x,y)\|\_1=\|x\|\_2+\|y\|\_2$ (**Perdomo et al. 2020**, Assumption A1; distinct from Euclidean $\sqrt{(1+\lambda)^2+1}$), $\ell(y;\theta)=\frac{1}{2}(y-\theta)^2+\frac{\lambda}{2}\theta^2$ ($\lambda>0$) satisfies smoothness and strong convexity $\beta=\gamma=1+\lambda$ with data gradient sensitivity $L\_y=1$. With $\mathbb{E}\_{Y\sim\mathcal{D}(\theta)}[Y]=\mu\_0+\varepsilon\theta$ and $\theta$-invariant variance $\sigma^2<\infty$, the repeated risk minimization (RRM) map $T(\theta)$ and contraction modulus $\kappa\_{\mathrm{RRM}}$ satisfy:
  $$T(\theta) = \frac{\mu\_0 + \varepsilon\theta}{1 + \lambda}, \qquad \kappa\_{\mathrm{RRM}} := \frac{|\varepsilon| L\_y}{\gamma} = \frac{|\varepsilon|}{1 + \lambda}.$$
  Global Banach contraction holds for $\kappa\_{\mathrm{RRM}}<1$ ($|\varepsilon|<1+\lambda$; the general $1$-Wasserstein bound $\varepsilon\_W<\gamma/\beta=1$ requires $|\varepsilon|<1$ under pure location shift). Stable ($\theta\_{\mathrm{PS}}$) and optimal ($\theta\_{\mathrm{PO}}$) points:
  $$\theta\_{\mathrm{PS}} = \frac{\mu\_0}{1 + \lambda - \varepsilon} \quad (\varepsilon \ne 1 + \lambda), \qquad \theta\_{\mathrm{PO}} = \frac{(1 - \varepsilon)\mu\_0}{(1 - \varepsilon)^2 + \lambda}.$$
  At $\varepsilon=1+\lambda$, no fixed point exists for $\mu\_0\ne 0$ (every $\theta$ is fixed if $\mu\_0=0$). At $\varepsilon=-(1+\lambda)$, $T^2(\theta)=\theta$ yields non-attracting period-2 cycles for every $\theta\ne\theta\_{\mathrm{PS}}=\mu\_0/(2(1+\lambda))$. Even under contraction, $\theta\_{\mathrm{PS}}\ne\theta\_{\mathrm{PO}}$ when $\varepsilon,\lambda,\mu\_0\ne 0$, and neither implies consent or bounded spillover.

#### D. Discrepancy $\delta(x)$, Bregman, CRPS, and CORP-PAV (Section 4)

- **Discrepancy & Bregman propriety (Kennedy & O'Hagan 2001; Čencov 1972/1982; Bregman 1967; Gneiting & Raftery 2007):** In $y(x)=\eta(x,\theta)+\delta(x)+\epsilon$, shifting $(\theta,\delta)\mapsto(\theta',\delta+\eta(\cdot,\theta)-\eta(\cdot,\theta'))$ stays indistinguishable while admissible (centered $\mathbb{E}[\delta(X)]=0$ with $\eta=\theta$ identifies $\theta=\mathbb{E}[Y]$; unvalidated priors do not). For strictly convex differentiable $\phi:\Omega\to\mathbb{R}$ ($\operatorname{int}(\Omega)\ne\emptyset$), $\mathbb{E}[X]=\mu\in\operatorname{int}(\Omega)$, and finite $\mathbb{E}[\phi(X)]$, $\mathbb{E}[D\_\phi(X\parallel y)]-\mathbb{E}[D\_\phi(X\parallel\mu)]=D\_\phi(\mu\parallel y)>0$ ($y\ne\mu$) elicits the mean $\mu$ (binary probability on $\{0,1\}$), not the full law; $\partial\Omega$ means require extending $\phi$ and its subgradient.
- **CRPS tails (Hersbach 2000; Gneiting & Raftery 2007 §4.2):** With independent copy $X^\prime\sim F$ and indicator $\mathbf{1}$:
  $$\mathrm{CRPS}(F, y) = \int\_{-\infty}^{\infty}\bigl(F(t) - \mathbf{1}\lbrace y \le t\rbrace\bigr)^2 dt \stackrel{\mathcal{P}\_1}{=} \mathbb{E}\_F|X - y| - \frac{1}{2}\mathbb{E}\_F|X - X^\prime|.$$
  On Pareto($\alpha$) tails, unconditional finite strict propriety and the kernel identity require $\mathcal{P}\_1$ ($\mathbb{E}\_F|X|<\infty$, $\alpha>1$): $1<\alpha\le 2$ stays finite despite infinite variance; $\alpha\le 1/2$ diverges pointwise; $1/2<\alpha\le 1$ gives $\mathbb{E}\_F[\mathrm{CRPS}(F,X)]=+\infty$ ($\infty-\infty$ kernel). Bounded windows score the censored target properly but forfeit strict distinction outside the window.
- **CORP-PAV & OOF protocol (Murphy 1973; Dimitriadis, Gneiting & Jordan 2021):** For $p\_1,\dots,p\_N\in[0,1]$, $y\_1,\dots,y\_N\in\{0,1\}$, $\bar{y}=\frac{1}{N}\sum\_{i=1}^N y\_i$, and tie-pooled PAV $\pi\_i=\hat{\pi}(p\_i)$ with $(y-\pi)\perp(\pi-\bar{y}\mathbf{1})$, Brier score ($\mathrm{BS}$) splits into $\mathrm{REL}\_{\mathrm{CORP}}$, $\mathrm{RES}\_{\mathrm{CORP}}=\frac{1}{N}\sum\_{i=1}^N(\pi\_i-\bar{y})^2$, and $\mathrm{UNC}\_0=\bar{y}(1-\bar{y})$:
  $$\mathrm{BS}(p) = \mathrm{REL}\_{\mathrm{CORP}} - \mathrm{RES}\_{\mathrm{CORP}} + \mathrm{UNC}\_0, \qquad \mathrm{REL}\_{\mathrm{CORP}} = \mathrm{BS}(p) - \mathrm{BS}(\pi) = \frac{1}{N}\sum\_{i=1}^N (p\_i - \pi\_i)^2 + \frac{2}{N}\sum\_{i=1}^N (p\_i - \pi\_i)(\pi\_i - y\_i) \ge 0.$$
  For strictly distinct $0\le p\_a<p\_b<p\_c<p\_d\le 1$ with outcomes $(0,1,0,1)$ (endpoint ties change pooling: $p\_a=p\_b<p\_c<p\_d$ pools the first two tied predictions first, collapsing the first three to $1/3$ instead), PAV merges only the middle violating pair to $1/2$, producing $\pi=(0,1/2,1/2,1)$ and strictly positive cross-term $(p\_c-p\_b)/4>0$:
  $$\mathrm{REL}\_{\mathrm{CORP}} = \frac{1}{4}\bigl[p\_a^2 + \bigl(p\_b - \tfrac{1}{2}\bigr)^2 + \bigl(p\_c - \tfrac{1}{2}\bigr)^2 + (1 - p\_d)^2\bigr] + \frac{p\_c - p\_b}{4}.$$
  Across $\ge 2$ joint time/group splits, run inner cross-validation inside outer training so every calibration case (with its cluster and future time) is excluded from preprocessing, tuning, and fitting; fit PAV $\hat{\pi}\_{\mathrm{train}}$ strictly on those inner held-out predictions and realized outcomes, clamp outer values below $\min(p)$ or above $\max(p)$ to the nearest fitted endpoint (monotone piecewise-linear inside), freeze the refitted pipeline, clamped map, and training baseline $p\_{\mathrm{ref}}$, and score untouched outer cases once via out-of-fold ($\mathrm{OOF}$) contrasts outside CORP (outer labels never modify fitted objects):
  $$\mathrm{BS}\_{\mathrm{OOF}}(p) - \mathrm{BS}\_{\mathrm{OOF}}(p\_{\mathrm{ref}}) = \bigl[\mathrm{BS}\_{\mathrm{OOF}}(p) - \mathrm{BS}\_{\mathrm{OOF}}(\hat{\pi}\_{\mathrm{train}})\bigr] + \bigl[\mathrm{BS}\_{\mathrm{OOF}}(\hat{\pi}\_{\mathrm{train}}) - \mathrm{BS}\_{\mathrm{OOF}}(p\_{\mathrm{ref}})\bigr],$$
  alongside diagnostic $\hat{b}\_{\mathrm{PAV}}^{\mathrm{CV}}:=\max(0,\mathrm{BS}\_{\mathrm{OOF}}(\hat{\pi}\_{\mathrm{train}})-\overline{\mathrm{BS}}\_{\mathrm{in}}(\hat{\pi}\_{\mathrm{train}}))$.

#### E. Model-family invariants and static-use screen (Section 5)

- **Families & static-use screen (Geurts et al. 2006; Chen & Guestrin 2016; Ke et al. 2017; Prokhorenkova et al. 2018; Cortes & Vapnik 1995; Hotelling 1933; McInnes, Healy & Melville 2018; Manheim & Garrabrant 2018; Breiman 2001; Box 1976; 1979; Canguilhem 1943/1966):** By $\mathrm{Var}((T\_1+T\_2)/2)=(\mathrm{Var}(T\_1)+\mathrm{Var}(T\_2)+2\operatorname{Cov}(T\_1,T\_2))/4$, identical clones cut zero variance while equal-variance randomized trees ($\operatorname{Cov}<\mathrm{Var}$) cut it strictly (overall gain over a single reference tree still requires bias/variance comparison); boosting (`XGBoost`/`LightGBM`/`CatBoost`) preserves fixed-class $B\_{\mathcal{F}}^2$ unless adding depth/bases; soft-margin SVMs trade hinge-loss slack against kernel capacity without universal guarantees; 1D PCA on independent $(U,V)$ with $\operatorname{Var}(U)>\operatorname{Var}(V)>0$ drops $Y=V$ wholly (no nonlinear function of PC1 recovers $V$), and on equiprobable symmetric $U\in\{-a,0,a\}$ ($a^2>1/3$), $V=\mathbf{1}\{U=0\}$ ($\operatorname{Cov}(U,V)=0$) drops centered $V-1/3$ linearly though $V$ stays nonlinearly recoverable from $U$; UMAP optimizes a local neighbor heuristic; tuning distinct candidates on one fold drives regressional Goodhart optimism. Static-use screen: estimand $\mathbb{E}[Y\mid X]$ on declared support $\mathcal{X}\_{\mathrm{supp}}$; $\delta(x)=0$ across training and $\mathcal{X}\_{\mathrm{supp}}$; live inputs inside $\mathcal{X}\_{\mathrm{supp}}$ (quarantining exceptions to a named reviewer); $\mathbb{E}[Y^2]<\infty$ (Pareto $\alpha>2$ as a special case); sufficient causal coverage; zero four-path leakage; conditional ignorability $R\perp Y\mid X$ plus positivity $P(R=1\mid X)>0$ (equiprobable $Y\in\{-y\_0,0,y\_0\}$, $y\_0>0$, $R=\mathbf{1}\{Y\ne 0\}$ has $\rho\_{R,Y}=0$ yet breaks ignorability with $P(R=1\mid Y=0)=0$; together these identify only the archive mean on $\mathcal{X}\_{\mathrm{supp}}$, not deployment transport without independent evidence); and stationarity $\mathcal{D}(\theta)\equiv\mathcal{D}\_0$. See the [Bridge](#bridge) next.

## Bridge

Separating built-in model gaps from fitting wobble, verifying release-time access and four-path leakage controls, matching predicted probabilities against grouped event rates without relying on same-sample scores, and pausing automated storm weights whenever inputs step outside historical support protect static decisions. Yet even well-calibrated storm warnings cannot tell whether back-to-back cyclones exhaust one reserve pool before replenishment arrives, or how fast waiting lines stall when rare extreme storms overload service capacity. [Time and Dependence](38-time-and-dependence.md) traces path survival along one unbroken timeline, showing when depleted buffers cross no-return thresholds and how service-time tails choke recovery.
